#!/usr/bin/env python3
"""
Parametric generator for OmaStoic Desk Personal Editions (#001 DHH, #002 Elon).
Reads exact CAD envelope from cad/out/cad_metrics.json and emits:
  - 1:1 Atomstack A40 Max LightBurn SVG + R12 DXF laser files (baseplate & 3 mm MDF gift box)
  - LightBurn power/speed guide (laser-settings-a40-max.md)
  - Minimalist A6 gift insert card (gift-card.svg + gift-card.pdf via rsvg-convert)
  - High-resolution visual preview PNGs (previews/*.png via rsvg-convert)
"""
import json
import math
import pathlib
import subprocess
import xml.sax.saxutils as sax

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAD_METRICS = json.loads((ROOT / "cad/out/cad_metrics.json").read_text(encoding="utf-8"))

# Exact Real CAD Dimensions (mm) from cad/build_enclosure.py & cad/out/cad_metrics.json
W_BODY, H_BODY, D_BASE = CAD_METRICS["outer_envelope_mm"]  # 124.0, 82.0, 32.0
FELT_RECESS_W, FELT_RECESS_D, FELT_RECESS_R = 118.0, 26.0, 2.0
BODY_FILLET_R = 1.5
FOOT_DIA = 8.0
FOOT_CENTERS = [
    (10.0, 7.0),
    (W_BODY - 10.0, 7.0),
    (10.0, D_BASE - 7.0),
    (W_BODY - 10.0, D_BASE - 7.0),
]

# Parametric 3 mm MDF Finger-Jointed Presentation Gift Box (mm)
T = 3.0            # 3 mm MDF / birch plywood
KERF = 0.15        # Atomstack A40 Max 3 mm MDF kerf compensation
HK = KERF / 2.0    # 0.075 mm per mating edge
INT_X = 176.0      # Fits 136 mm monolith bay + 3 mm divider + 37 mm USB-C cable bay; fits A6 card (148 mm)
INT_Y = 114.0      # Fits 83.2 mm monolith + generous foam/felt cradle; fits A6 card (105 mm)
INT_Z = 42.0       # Fits 32.0 mm monolith + 4 mm base felt + 3 mm lid liner + A6 card
OUT_X = INT_X + 2 * T   # 182.0 mm
OUT_Y = INT_Y + 2 * T   # 120.0 mm
WALL_H = INT_Z + T      # 45.0 mm (open-top box wall height; total outer Z with 3 mm lid = 48.0 mm)
OUT_Z = WALL_H + T      # 48.0 mm
DIVIDER_X_INT = 136.0   # Left bay = 136.0 mm (monolith), divider = 3.0 mm, right bay = 37.0 mm (USB-C cable)
DIVIDER_H = 38.0        # Slightly below 42 mm internal height so A6 card rests flat above divider

EDITIONS = [
    {
        "slug": "dhh-001",
        "number": "#001",
        "recipient": "DHH",
        "subtitle": "EDITION #001 · CRAFTED IN DENMARK FOR DHH",
        "quote_line1": "“The impediment to action advances action.”",
        "quote_line2": "— Marcus Aurelius · Meditations V.20 · 2026",
        "boot_edition_line": "#001 — CRAFTED IN DENMARK",
        "boot_footer": "MEDITATIONS · LETTERS · DISCOURSES",
        "boot_mark": "monolith",
        "card_quote": "“The impediment to action advances action.” — Marcus Aurelius",
        "render_box_preview": True,
    },
    {
        "slug": "elon-002",
        "number": "#002",
        "recipient": "ELON",
        "subtitle": "EDITION #002 · CRAFTED IN DENMARK FOR ELON",
        "quote_line1": "“Non est ad astra mollis e terris via.”",
        "quote_line2": "There is no easy way from the earth to the stars. — Seneca · 2026",
        "boot_edition_line": "#002 — CRAFTED IN DENMARK",
        "boot_footer": "NON EST AD ASTRA MOLLIS E TERRIS VIA",
        "boot_mark": "star_horizon",
        "card_quote": "“Non est ad astra mollis e terris via.” — Seneca",
        "render_box_preview": False,
    },
]


# =============================================================================
# Minimal Clean R12 DXF Writer (LightBurn-native: layers CUT, ENGRAVE, REFERENCE_KEEPOUT)
# =============================================================================
class DxfDoc:
    def __init__(self):
        self.entities = []

    def add_line(self, x1, y1, x2, y2, layer="CUT", color=1):
        self.entities.append(
            f"0\nLINE\n8\n{layer}\n62\n{color}\n"
            f"10\n{x1:.4f}\n20\n{y1:.4f}\n30\n0.0\n"
            f"11\n{x2:.4f}\n21\n{y2:.4f}\n31\n0.0\n"
        )

    def add_polyline(self, pts, closed=True, layer="CUT", color=1):
        n = len(pts)
        for i in range(n - (0 if closed else 1)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if abs(x2 - x1) > 1e-6 or abs(y2 - y1) > 1e-6:
                self.add_line(x1, y1, x2, y2, layer=layer, color=color)

    def add_circle(self, cx, cy, r, layer="REFERENCE_KEEPOUT", color=5):
        self.entities.append(
            f"0\nCIRCLE\n8\n{layer}\n62\n{color}\n"
            f"10\n{cx:.4f}\n20\n{cy:.4f}\n30\n0.0\n40\n{r:.4f}\n"
        )

    def add_rounded_rect(self, x, y, w, h, r, layer="CUT", color=1, segs=8):
        r = min(r, w / 2.0, h / 2.0)
        pts = []
        corners = [
            (x + w - r, y + r, -math.pi / 2, 0.0),
            (x + w - r, y + h - r, 0.0, math.pi / 2),
            (x + r, y + h - r, math.pi / 2, math.pi),
            (x + r, y + r, math.pi, 3 * math.pi / 2),
        ]
        for cx, cy, a0, a1 in corners:
            for k in range(segs + 1):
                a = a0 + (a1 - a0) * (k / segs)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.add_polyline(pts, closed=True, layer=layer, color=color)

    def add_text_centered(self, cx, cy, height, text, layer="ENGRAVE", color=7):
        safe = text.replace("“", "\"").replace("”", "\"").replace("—", "-").replace("·", "-")
        self.entities.append(
            f"0\nTEXT\n8\n{layer}\n62\n{color}\n"
            f"10\n{cx:.4f}\n20\n{cy:.4f}\n30\n0.0\n"
            f"40\n{height:.4f}\n1\n{safe}\n"
            f"72\n1\n73\n2\n"
            f"11\n{cx:.4f}\n21\n{cy:.4f}\n31\n0.0\n"
        )

    def to_string(self):
        header = (
            "0\nSECTION\n2\nHEADER\n"
            "9\n$ACADVER\n1\nAC1009\n"
            "9\n$INSUNITS\n70\n4\n"
            "0\nENDSEC\n"
            "0\nSECTION\n2\nTABLES\n"
            "0\nTABLE\n2\nLAYER\n70\n3\n"
            "0\nLAYER\n2\nCUT\n70\n0\n62\n1\n6\nCONTINUOUS\n"
            "0\nLAYER\n2\nENGRAVE\n70\n0\n62\n7\n6\nCONTINUOUS\n"
            "0\nLAYER\n2\nREFERENCE_KEEPOUT\n70\n0\n62\n5\n6\nCONTINUOUS\n"
            "0\nENDTAB\n0\nENDSEC\n"
            "0\nSECTION\n2\nENTITIES\n"
        )
        return header + "".join(self.entities) + "0\nENDSEC\n0\nEOF\n"


# =============================================================================
# Parametric Finger-Joint Edge Generator (with 0.15 mm kerf compensation)
# =============================================================================
def finger_edge(p0, p1, n_fingers, depth, tabs_out=True, invert=False):
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    # Outward normal for CW loop in SVG (Y down): (uy, -ux)
    nx, ny = uy, -ux
    seg = L / n_fingers
    pts = []
    pts_prev_off = 0.0
    for i in range(n_fingers):
        is_tab = ((i % 2 == 1) ^ invert)
        s0 = i * seg
        s1 = (i + 1) * seg
        if is_tab:
            a = max(0.0, s0 - (HK if i > 0 else 0.0))
            off = depth if tabs_out else 0.0
        else:
            a = max(0.0, s0 + (HK if i > 0 else 0.0))
            off = 0.0 if tabs_out else -depth
        if i == 0:
            pts = [(x0 + nx * off, y0 + ny * off)]
        else:
            pts.append((x0 + ux * a + nx * pts_prev_off, y0 + uy * a + ny * pts_prev_off))
            pts.append((x0 + ux * a + nx * off, y0 + uy * a + ny * off))
        if i == n_fingers - 1:
            pts.append((x0 + ux * L + nx * off, y0 + uy * L + ny * off))
        pts_prev_off = off
    return pts


def pts_to_svg_path(pts):
    parts = [f"M {pts[0][0]:.3f},{pts[0][1]:.3f}"]
    for x, y in pts[1:]:
        parts.append(f"L {x:.3f},{y:.3f}")
    parts.append("Z")
    return " ".join(parts)


def make_bottom_panel(ox, oy):
    x0, y0 = ox + T, oy + T
    x1, y1 = x0 + INT_X, y0 + INT_Y
    top = finger_edge((x0, y0), (x1, y0), 9, T, tabs_out=True, invert=False)
    right = finger_edge((x1, y0), (x1, y1), 7, T, tabs_out=True, invert=False)
    bottom = finger_edge((x1, y1), (x0, y1), 9, T, tabs_out=True, invert=False)
    left = finger_edge((x0, y1), (x0, y0), 7, T, tabs_out=True, invert=False)
    outer = top + right[1:] + bottom[1:] + left[1:-1]

    sx = x0 + DIVIDER_X_INT + HK
    sw = T - KERF
    slot_len = 14.0 - KERF
    slots = []
    for cy in (y0 + INT_Y * 0.27, y0 + INT_Y * 0.73):
        sy = cy - slot_len / 2.0
        slots.append([(sx, sy), (sx + sw, sy), (sx + sw, sy + slot_len), (sx, sy + slot_len)])
    return outer, slots


def assert_orthogonal(name, pts):
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        if abs(x2 - x1) > 1e-4 and abs(y2 - y1) > 1e-4:
            raise AssertionError(f"{name} non-orthogonal edge: ({x1:.3f},{y1:.3f}) -> ({x2:.3f},{y2:.3f})")


def make_front_back_panel(ox, oy):
    x0, y0 = ox + T, oy
    x1, y_bot = x0 + INT_X, oy + WALL_H
    right = finger_edge((x1, y0), (x1, y_bot), 5, T, tabs_out=True, invert=True)
    bottom = finger_edge((x1, y_bot), (x0, y_bot), 9, T, tabs_out=False, invert=True)
    left = finger_edge((x0, y_bot), (x0, y0), 5, T, tabs_out=True, invert=True)
    pts = right + bottom + left
    assert_orthogonal("front_back", pts)
    return pts


def make_left_right_panel(ox, oy):
    x0, y0 = ox + T, oy
    x1, y_bot = x0 + INT_Y, oy + WALL_H
    right = finger_edge((x1, y0), (x1, y_bot), 5, T, tabs_out=True, invert=False)
    bottom = finger_edge((x1, y_bot), (x0, y_bot), 7, T, tabs_out=False, invert=True)
    left = finger_edge((x0, y_bot), (x0, y0), 5, T, tabs_out=True, invert=False)
    pts = right + bottom[1:] + left[1:]
    assert_orthogonal("left_right", pts)
    return pts


def make_divider_panel(ox, oy):
    w = INT_Y - 0.2
    h = DIVIDER_H
    tab_w = 14.0 + KERF
    c1 = w * 0.27
    c2 = w * 0.73
    return [
        (ox, oy),
        (ox + w, oy),
        (ox + w, oy + h),
        (ox + c2 + tab_w / 2, oy + h),
        (ox + c2 + tab_w / 2, oy + h + T),
        (ox + c2 - tab_w / 2, oy + h + T),
        (ox + c2 - tab_w / 2, oy + h),
        (ox + c1 + tab_w / 2, oy + h),
        (ox + c1 + tab_w / 2, oy + h + T),
        (ox + c1 - tab_w / 2, oy + h + T),
        (ox + c1 - tab_w / 2, oy + h),
        (ox, oy + h),
    ]


# =============================================================================
# 1. Baseplate Engraving SVG + DXF (124.0 x 32.0 mm exact CAD bottom face)
# =============================================================================
def generate_baseplate(ed, out_dir):
    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W_BODY}mm" height="{D_BASE}mm" viewBox="0 0 {W_BODY} {D_BASE}">
  <title>OmaStoic Desk {ed["number"]} Baseplate Engraving ({W_BODY}x{D_BASE} mm)</title>
  <!-- LightBurn Color Map: #FF0000 = Cut / MDF Alignment Jig | #000000 = Walnut Engrave | #0000FF = Non-Output Keepouts -->
  <g id="REFERENCE_KEEPOUT" fill="none" stroke="#0000FF" stroke-width="0.15" stroke-dasharray="1.2,0.8">
    <!-- CAD Wool Felt Recess (118.0 x 26.0 mm, R2.0 mm) -->
    <rect x="{(W_BODY - FELT_RECESS_W)/2:.2f}" y="{(D_BASE - FELT_RECESS_D)/2:.2f}" width="{FELT_RECESS_W:.2f}" height="{FELT_RECESS_D:.2f}" rx="{FELT_RECESS_R:.2f}"/>
    <!-- 4x Corner Silicone Foot Keepouts (Dia 8.0 mm) -->
    {"".join(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{FOOT_DIA/2:.2f}"/>' for cx, cy in FOOT_CENTERS)}
  </g>
  <g id="CUT_JIG_OUTLINE" fill="none" stroke="#FF0000" stroke-width="0.20">
    <!-- Exact Walnut Baseplate Envelope: {W_BODY:.1f} x {D_BASE:.1f} mm, R{BODY_FILLET_R:.1f} mm -->
    <rect x="0.00" y="0.00" width="{W_BODY:.2f}" height="{D_BASE:.2f}" rx="{BODY_FILLET_R:.2f}"/>
  </g>
  <g id="ENGRAVE" fill="#000000" stroke="none" text-anchor="middle">
    <text x="{W_BODY/2:.2f}" y="9.20" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="3.4" font-weight="700" letter-spacing="1.4">OMASTOIC DESK</text>
    <line x1="34.0" y1="11.5" x2="90.0" y2="11.5" stroke="#000000" stroke-width="0.22"/>
    <text x="{W_BODY/2:.2f}" y="15.30" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="1.95" font-weight="600" letter-spacing="0.45">{sax.escape(ed["subtitle"])}</text>
    <text x="{W_BODY/2:.2f}" y="20.60" font-family="DejaVu Serif, Georgia, serif" font-style="italic" font-size="2.35">{sax.escape(ed["quote_line1"])}</text>
    <text x="{W_BODY/2:.2f}" y="24.60" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="1.55" letter-spacing="0.25">{sax.escape(ed["quote_line2"])}</text>
  </g>
</svg>
'''
    (out_dir / "baseplate-engraving.svg").write_text(svg, encoding="utf-8")

    dxf = DxfDoc()
    dxf.add_rounded_rect(0.0, 0.0, W_BODY, D_BASE, BODY_FILLET_R, layer="CUT", color=1)
    dxf.add_rounded_rect(
        (W_BODY - FELT_RECESS_W) / 2.0, (D_BASE - FELT_RECESS_D) / 2.0,
        FELT_RECESS_W, FELT_RECESS_D, FELT_RECESS_R,
        layer="REFERENCE_KEEPOUT", color=5
    )
    for cx, cy in FOOT_CENTERS:
        dxf.add_circle(cx, D_BASE - cy, FOOT_DIA / 2.0, layer="REFERENCE_KEEPOUT", color=5)
    dxf.add_text_centered(W_BODY / 2.0, D_BASE - 8.2, 2.8, "OMASTOIC DESK", layer="ENGRAVE", color=7)
    dxf.add_line(34.0, D_BASE - 11.5, 90.0, D_BASE - 11.5, layer="ENGRAVE", color=7)
    dxf.add_text_centered(W_BODY / 2.0, D_BASE - 14.8, 1.65, ed["subtitle"], layer="ENGRAVE", color=7)
    dxf.add_text_centered(W_BODY / 2.0, D_BASE - 20.0, 1.95, ed["quote_line1"], layer="ENGRAVE", color=7)
    dxf.add_text_centered(W_BODY / 2.0, D_BASE - 24.3, 1.30, ed["quote_line2"], layer="ENGRAVE", color=7)
    (out_dir / "baseplate-engraving.dxf").write_text(dxf.to_string(), encoding="utf-8")


# =============================================================================
# 2. Parametric 3 mm MDF Finger-Jointed Gift Box SVG + DXF (580 x 260 mm sheet)
# =============================================================================
def generate_gift_box(ed, out_dir):
    SHEET_W, SHEET_H = 580.0, 260.0
    lid_x, lid_y = 8.0, 8.0
    bot_x, bot_y = 198.0, 8.0
    reg_x, reg_y = 388.0, 11.3
    reg_ow, reg_oh = INT_X - 0.6, INT_Y - 0.6      # 175.4 x 113.4 mm
    reg_iw, reg_ih = reg_ow - 16.0, reg_oh - 16.0  # 159.4 x 97.4 mm

    front_x, front_y = 8.0, 138.0
    back_x, back_y = 198.0, 138.0
    left_x, left_y = 388.0, 138.0

    right_x, right_y = 8.0, 193.0
    div_x, div_y = 138.0, 193.0

    bot_outer, bot_slots = make_bottom_panel(bot_x, bot_y)
    front_pts = make_front_back_panel(front_x, front_y)
    back_pts = make_front_back_panel(back_x, back_y)
    left_pts = make_left_right_panel(left_x, left_y)
    right_pts = make_left_right_panel(right_x, right_y)
    div_pts = make_divider_panel(div_x, div_y)

    lcx, lcy = lid_x + OUT_X / 2.0, lid_y + OUT_Y / 2.0
    if ed["boot_mark"] == "monolith":
        lid_mark_svg = (
            f'<rect x="{lcx-5:.2f}" y="{lcy-18:.2f}" width="10" height="10" fill="none" stroke="#000000" stroke-width="0.6"/>'
            f'<rect x="{lcx-2.6:.2f}" y="{lcy-15.6:.2f}" width="5.2" height="5.2" fill="none" stroke="#000000" stroke-width="0.35"/>'
            f'<rect x="{lcx-0.9:.2f}" y="{lcy-13.9:.2f}" width="1.8" height="1.8" fill="#000000"/>'
        )
    else:
        lid_mark_svg = (
            f'<line x1="{lcx:.2f}" y1="{lcy-19:.2f}" x2="{lcx:.2f}" y2="{lcy-8:.2f}" stroke="#000000" stroke-width="0.55"/>'
            f'<line x1="{lcx-5.5:.2f}" y1="{lcy-13.5:.2f}" x2="{lcx+5.5:.2f}" y2="{lcy-13.5:.2f}" stroke="#000000" stroke-width="0.55"/>'
            f'<line x1="{lcx-14:.2f}" y1="{lcy-5.5:.2f}" x2="{lcx+14:.2f}" y2="{lcy-5.5:.2f}" stroke="#000000" stroke-width="0.4"/>'
        )

    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{SHEET_W}mm" height="{SHEET_H}mm" viewBox="0 0 {SHEET_W} {SHEET_H}">
  <title>OmaStoic Desk {ed["number"]} 3 mm MDF Gift Box ({OUT_X:.0f}x{OUT_Y:.0f}x{OUT_Z:.0f} mm outer, kerf {KERF:.2f} mm)</title>
  <!-- LightBurn Color Map: #FF0000 = Cut (3 mm MDF) | #000000 = Lid Engrave -->
  <g id="CUT" fill="none" stroke="#FF0000" stroke-width="0.20">
    <!-- 1. Lift-off Lid (182 x 120 mm, R2.0 mm) -->
    <rect x="{lid_x:.2f}" y="{lid_y:.2f}" width="{OUT_X:.2f}" height="{OUT_Y:.2f}" rx="2.0"/>
    <!-- 2. Bottom Panel (finger-jointed 4 sides + 2 cable-divider mortise slots) -->
    <path d="{pts_to_svg_path(bot_outer)}"/>
    {"".join(f'<path d="{pts_to_svg_path(s)}"/>' for s in bot_slots)}
    <!-- 3. Lid Inner Registration Collar (glued centered under lid for 0.3 mm slip fit) -->
    <rect x="{reg_x:.2f}" y="{reg_y:.2f}" width="{reg_ow:.2f}" height="{reg_oh:.2f}" rx="1.5"/>
    <rect x="{reg_x+8.0:.2f}" y="{reg_y+8.0:.2f}" width="{reg_iw:.2f}" height="{reg_ih:.2f}" rx="1.0"/>
    <!-- 4. Front Wall (182 x 45 mm) -->
    <path d="{pts_to_svg_path(front_pts)}"/>
    <!-- 5. Back Wall (182 x 45 mm) -->
    <path d="{pts_to_svg_path(back_pts)}"/>
    <!-- 6. Left Wall (120 x 45 mm) -->
    <path d="{pts_to_svg_path(left_pts)}"/>
    <!-- 7. Right Wall (120 x 45 mm) -->
    <path d="{pts_to_svg_path(right_pts)}"/>
    <!-- 8. Internal USB-C Cable Bay Divider (113.8 x 38 mm + 2 floor tabs) -->
    <path d="{pts_to_svg_path(div_pts)}"/>
  </g>
  <g id="ENGRAVE" fill="#000000" stroke="none" text-anchor="middle">
    {lid_mark_svg}
    <text x="{lcx:.2f}" y="{lcy+5.0:.2f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="4.2" font-weight="700" letter-spacing="1.8">OMASTOIC DESK · {ed["number"]}</text>
    <line x1="{lcx-26:.2f}" y1="{lcy+9.2:.2f}" x2="{lcx+26:.2f}" y2="{lcy+9.2:.2f}" stroke="#000000" stroke-width="0.25"/>
    <text x="{lcx:.2f}" y="{lcy+14.2:.2f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="2.1" letter-spacing="0.9">CRAFTED IN DENMARK</text>
  </g>
</svg>
'''
    (out_dir / "gift-box-3mm-mdf.svg").write_text(svg, encoding="utf-8")

    def flip_y(pts):
        return [(x, SHEET_H - y) for x, y in pts]

    dxf = DxfDoc()
    dxf.add_rounded_rect(lid_x, SHEET_H - (lid_y + OUT_Y), OUT_X, OUT_Y, 2.0, layer="CUT", color=1)
    dxf.add_polyline(flip_y(bot_outer), closed=True, layer="CUT", color=1)
    for s in bot_slots:
        dxf.add_polyline(flip_y(s), closed=True, layer="CUT", color=1)
    dxf.add_rounded_rect(reg_x, SHEET_H - (reg_y + reg_oh), reg_ow, reg_oh, 1.5, layer="CUT", color=1)
    dxf.add_rounded_rect(reg_x + 8.0, SHEET_H - (reg_y + 8.0 + reg_ih), reg_iw, reg_ih, 1.0, layer="CUT", color=1)
    for poly in (front_pts, back_pts, left_pts, right_pts, div_pts):
        dxf.add_polyline(flip_y(poly), closed=True, layer="CUT", color=1)

    dxf.add_text_centered(lcx, SHEET_H - (lcy + 3.5), 3.6, f"OMASTOIC DESK - {ed['number']}", layer="ENGRAVE", color=7)
    dxf.add_line(lcx - 26.0, SHEET_H - (lcy + 9.2), lcx + 26.0, SHEET_H - (lcy + 9.2), layer="ENGRAVE", color=7)
    dxf.add_text_centered(lcx, SHEET_H - (lcy + 13.5), 1.8, "CRAFTED IN DENMARK", layer="ENGRAVE", color=7)
    (out_dir / "gift-box-3mm-mdf.dxf").write_text(dxf.to_string(), encoding="utf-8")

    return {
        "sheet": (SHEET_W, SHEET_H),
        "lid": (lid_x, lid_y, OUT_X, OUT_Y),
        "bot": (bot_x, bot_y, OUT_X, OUT_Y),
        "reg": (reg_x, reg_y, reg_ow, reg_oh),
        "front": (front_x, front_y, OUT_X, WALL_H),
        "back": (back_x, back_y, OUT_X, WALL_H),
        "left": (left_x, left_y, OUT_Y, WALL_H),
        "right": (right_x, right_y, OUT_Y, WALL_H),
        "div": (div_x, div_y, INT_Y - 0.2, DIVIDER_H + T),
        "svg_text": svg,
    }


# =============================================================================
# 3. Atomstack A40 Max LightBurn Guide
# =============================================================================
def generate_laser_settings(ed, out_dir):
    b = chr(96)  # backtick
    md = (
        f'# Atomstack A40 Max — LightBurn Starting Settings (Edition {ed["number"]})\n\n'
        f'**Machine:** Atomstack A40 Max (~40 W optical 455 nm blue diode, 800 × 400 mm work area, air assist ON)  \n'
        f'**Matched CAD Envelope:** Solid American Walnut Monolith {b}124.0 × 82.0 × 32.0 mm{b} ({b}14.0°{b} tilt), '
        f'felt recess {b}118.0 × 26.0 mm{b}, rear brass plate {b}101.6 × 61.6 mm{b}.\n\n'
        f'> **Always run a 10 × 20 mm test swatch on scrap material from the exact same board/sheet before engraving the finished walnut monolith.** '
        f'Wood density, moisture, and MDF glue content vary batch to batch.\n\n'
        f'## LightBurn Color Layer Mapping\n'
        f'| Color | Layer | Mode | Purpose |\n'
        f'| :--- | :--- | :--- | :--- |\n'
        f'| {b}#000000{b} (Black) | {b}C00 ENGRAVE{b} | Fill (0.08 mm line interval, Bi-directional ON) | Baseplate typography & gift box lid mark |\n'
        f'| {b}#FF0000{b} (Red) | {b}C02 CUT{b} | Line | 3 mm MDF box cuts / 124×32 mm scrap-MDF alignment jig |\n'
        f'| {b}#0000FF{b} (Blue) | {b}C01 REFERENCE{b} | **Output = OFF (Tool layer)** | CAD keepouts ({b}118×26 mm{b} felt recess + 4× Ø8 mm corner silicone feet) |\n\n'
        f'## Starting Parameters (Atomstack A40 Max, 40 W Optical)\n\n'
        f'| Material & Operation | Speed (mm/min) | Power (%) | Passes | Air Assist | Notes |\n'
        f'| :--- | ---: | ---: | ---: | :--- | :--- |\n'
        f'| **American Walnut** — Baseplate Engrave ({b}#000000{b}) | {b}6000{b} | {b}28–35%{b} | {b}1{b} | Low/Med | Mask walnut with low-tack transfer tape to keep edges soot-free; wipe with mineral spirits and hand-oil after engraving. |\n'
        f'| **3 mm MDF** — Through Cut ({b}#FF0000{b}) | {b}900–1100{b} | {b}85–90%{b} | {b}1{b} | **Full ON** | Honeycomb bed + pins. Verify clean drop-out on a test finger joint before running full sheet. |\n'
        f'| **3 mm Birch Plywood** — Through Cut ({b}#FF0000{b}) | {b}1000–1200{b} | {b}80–85%{b} | {b}1{b} | **Full ON** | Cleaner edge & stronger finger joints than MDF if upgrading the presentation box. |\n'
        f'| **3 mm MDF / Birch** — Lid Engrave ({b}#000000{b}) | {b}7000{b} | {b}25–30%{b} | {b}1{b} | Low | Crisp dark mark ({b}OMASTOIC DESK · {ed["number"]}{b}) without scorching. |\n\n'
        f'## Alignment & Kerf Workflow\n'
        f'1. **Dead-Center Walnut Jig:** Cut the {b}#FF0000{b} {b}124.0 × 32.0 mm{b} outline from {b}baseplate-engraving.svg{b} into a clamped scrap 3 mm MDF board on the laser bed. Do **not** move the scrap board — drop the finished walnut monolith bottom-up into the pocket, disable {b}#FF0000{b} output, focus on the walnut bottom surface, and run {b}#000000{b} engrave.\n'
        f'2. **Baseplate Feet vs. Felt:** If you want the walnut underside engraving visible on the finished gift, fit 4× Ø8 mm thin silicone/rubber feet in the {b}#0000FF{b} corner keepout circles instead of covering the underside with the full {b}118 × 26 mm{b} wool felt pad.\n'
        f'3. **Rear Brass Plate Note:** The 455 nm blue diode engraves walnut and anodized aluminum directly, but reflects off bare C360 brass. To mark the {b}101.6 × 61.6 mm{b} rear brass plate on the A40 Max, apply a thin coat of laser marking spray (e.g. Brilliance / CerMark) first, or engrave on a fiber laser.\n'
        f'4. **Gift Box Kerf ({b}0.15 mm{b}):** {b}gift-box-3mm-mdf.svg{b} / {b}.dxf{b} includes {b}0.15 mm{b} kerf compensation ({b}±0.075 mm{b} per mating edge). Glue the inner registration frame ({b}175.4 × 113.4 mm{b}) centered underneath the lid ({b}182 × 120 mm{b}) for a crisp 0.3 mm slip fit.\n'
    )
    (out_dir / "laser-settings-a40-max.md").write_text(md, encoding="utf-8")


# =============================================================================
# 4. Minimalist A6 Gift Insert Card (148 x 105 mm SVG + PDF)
# =============================================================================
def generate_gift_card(ed, out_dir):
    W_C, H_C = 148.0, 105.0
    if ed["boot_mark"] == "monolith":
        mark = (
            '<rect x="69.0" y="13.5" width="10" height="10" fill="none" stroke="#1A1917" stroke-width="0.65"/>'
            '<rect x="71.4" y="15.9" width="5.2" height="5.2" fill="none" stroke="#6E6A63" stroke-width="0.4"/>'
            '<rect x="73.1" y="17.6" width="1.8" height="1.8" fill="#1A1917"/>'
        )
    else:
        mark = (
            '<line x1="74.0" y1="12.5" x2="74.0" y2="23.5" stroke="#1A1917" stroke-width="0.6"/>'
            '<line x1="68.5" y1="18.0" x2="79.5" y2="18.0" stroke="#1A1917" stroke-width="0.6"/>'
            '<line x1="60.0" y1="26.0" x2="88.0" y2="26.0" stroke="#9C7A3C" stroke-width="0.45"/>'
        )

    svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W_C}mm" height="{H_C}mm" viewBox="0 0 {W_C} {H_C}">
  <title>OmaStoic Desk {ed["number"]} A6 Gift Insert Card</title>
  <rect x="0" y="0" width="{W_C}" height="{H_C}" fill="#F6F3EC"/>
  <rect x="6.5" y="6.5" width="{W_C-13}" height="{H_C-13}" fill="none" stroke="#D5CFC3" stroke-width="0.35"/>

  {mark}

  <g text-anchor="middle" fill="#1A1917">
    <text x="74" y="34.5" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="5.2" font-weight="700" letter-spacing="2.2">OMASTOIC DESK</text>
    <text x="74" y="40.8" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="2.35" fill="#6E6A63" letter-spacing="0.9">{sax.escape(ed["subtitle"])}</text>
    <line x1="48" y1="46.2" x2="100" y2="46.2" stroke="#9C7A3C" stroke-width="0.35"/>

    <text x="74" y="55.5" font-family="DejaVu Serif, Georgia, serif" font-size="3.15" fill="#23211E">One solid block of American walnut. One 219 PPI paper-like E-Ink screen.</text>
    <text x="74" y="61.5" font-family="DejaVu Serif, Georgia, serif" font-size="3.15" fill="#23211E">One cited Stoic passage each morning — quiet, unweighted by notifications.</text>
    <text x="74" y="67.5" font-family="DejaVu Serif, Georgia, serif" font-size="3.15" fill="#23211E">Works 100% offline out of the box. Optional USB-C or Wi-Fi settings at /setup.</text>

    <text x="74" y="79.5" font-family="DejaVu Serif, Georgia, serif" font-style="italic" font-size="2.75" fill="#59544C">{sax.escape(ed["card_quote"])}</text>

    <line x1="22" y1="86.5" x2="126" y2="86.5" stroke="#DDD7CB" stroke-width="0.3"/>
    <text x="74" y="92.2" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="2.15" fill="#59544C" letter-spacing="0.4">OPEN SOURCE HARDWARE &amp; FIRMWARE · MIT + CERN-OHL-P v2</text>
    <text x="74" y="96.0" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="2.3" font-weight="600" fill="#1A1917" letter-spacing="0.3">github.com/rastermanden/omastoic-desk</text>
  </g>
</svg>
'''
    svg_path = out_dir / "gift-card.svg"
    pdf_path = out_dir / "gift-card.pdf"
    svg_path.write_text(svg, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-f", "pdf", "-o", str(pdf_path), str(svg_path)], check=True)


# =============================================================================
# 5. High-Res Visual Preview PNGs (via rsvg-convert)
# =============================================================================
def generate_baseplate_and_boot_preview(ed, out_dir):
    prev_dir = out_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)

    if ed["boot_mark"] == "monolith":
        boot_emblem = '''
        <rect x="1724" y="346" width="52" height="52" fill="none" stroke="#141414" stroke-width="3.5"/>
        <rect x="1736" y="358" width="28" height="28" fill="none" stroke="#555555" stroke-width="2.2"/>
        <rect x="1746" y="368" width="8" height="8" fill="#141414"/>
        '''
    else:
        boot_emblem = '''
        <line x1="1750" y1="336" x2="1750" y2="386" stroke="#141414" stroke-width="3.2"/>
        <line x1="1725" y1="361" x2="1775" y2="361" stroke="#141414" stroke-width="3.2"/>
        <line x1="1738" y1="349" x2="1762" y2="373" stroke="#555555" stroke-width="1.6"/>
        <line x1="1738" y1="373" x2="1762" y2="349" stroke="#555555" stroke-width="1.6"/>
        <rect x="1746" y="357" width="8" height="8" fill="#141414"/>
        <line x1="1682" y1="398" x2="1818" y2="398" stroke="#141414" stroke-width="2.4"/>
        <line x1="1712" y1="405" x2="1788" y2="405" stroke="#666666" stroke-width="1.3"/>
        '''

    S = 7.4
    px0, py0 = 115.0, 420.0
    pw, ph = W_BODY * S, D_BASE * S
    fx0 = px0 + ((W_BODY - FELT_RECESS_W) / 2.0) * S
    fy0 = py0 + ((D_BASE - FELT_RECESS_D) / 2.0) * S
    fw, fh = FELT_RECESS_W * S, FELT_RECESS_D * S

    feet_svg = "".join(
        f'<circle cx="{px0 + cx*S:.1f}" cy="{py0 + cy*S:.1f}" r="{(FOOT_DIA/2)*S:.1f}" '
        f'fill="#221914" fill-opacity="0.35" stroke="#6CB4FF" stroke-width="2" stroke-dasharray="6,4"/>'
        for cx, cy in FOOT_CENTERS
    )

    grain_lines = "".join(
        f'<path d="M {px0:.1f},{py0 + 14 + i*19:.1f} Q {px0+pw*0.35:.1f},{py0 + 10 + i*19 + (i%2)*7:.1f} '
        f'{px0+pw:.1f},{py0 + 16 + i*19:.1f}" stroke="#2B1A10" stroke-opacity="0.28" stroke-width="{1.5 + (i%3)*0.7:.1f}" fill="none"/>'
        for i in range(12)
    )

    preview_svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="1160" viewBox="0 0 2400 1160">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#141312"/>
      <stop offset="100%" stop-color="#1C1A18"/>
    </linearGradient>
    <linearGradient id="walnut" x1="0" y1="0" x2="1" y2="0.2">
      <stop offset="0%" stop-color="#4A3020"/>
      <stop offset="50%" stop-color="#5B3B28"/>
      <stop offset="100%" stop-color="#432A1C"/>
    </linearGradient>
    <clipPath id="plateClip">
      <rect x="{px0:.1f}" y="{py0:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{BODY_FILLET_R*S:.1f}"/>
    </clipPath>
  </defs>

  <rect x="0" y="0" width="2400" height="1160" fill="url(#bg)"/>

  <text x="90" y="88" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="34" font-weight="700" fill="#F2EDE4" letter-spacing="4">OMASTOIC DESK · EDITION {ed["number"]} ({ed["recipient"]})</text>
  <text x="90" y="130" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="20" fill="#A39B8F" letter-spacing="1.2">ATOMSTACK A40 MAX WALNUT BASEPLATE ENGRAVING (1:1 CAD) + 800×480 E-INK COLD-BOOT SPLASH</text>
  <line x1="90" y1="158" x2="2310" y2="158" stroke="#332E2A" stroke-width="2"/>

  <!-- LEFT CARD: Walnut Baseplate -->
  <rect x="70" y="195" width="1040" height="890" rx="18" fill="#1F1D1B" stroke="#302C28" stroke-width="2"/>
  <text x="115" y="252" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="22" font-weight="700" fill="#E6DFD3" letter-spacing="2">1. AMERICAN WALNUT BOTTOM BASEPLATE</text>
  <text x="115" y="286" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="17" fill="#9B9286">Matched to cad/out/cad_metrics.json — 124.0 × 32.0 mm (R1.5 mm) · LightBurn layers verified</text>

  <!-- Dimension lines top (124.0 mm) -->
  <line x1="{px0:.1f}" y1="{py0-42:.1f}" x2="{px0+pw:.1f}" y2="{py0-42:.1f}" stroke="#C8A96A" stroke-width="1.8"/>
  <line x1="{px0:.1f}" y1="{py0-54:.1f}" x2="{px0:.1f}" y2="{py0-14:.1f}" stroke="#C8A96A" stroke-width="1.5"/>
  <line x1="{px0+pw:.1f}" y1="{py0-54:.1f}" x2="{px0+pw:.1f}" y2="{py0-14:.1f}" stroke="#C8A96A" stroke-width="1.5"/>
  <rect x="{px0+pw/2-78:.1f}" y="{py0-59:.1f}" width="156" height="32" fill="#1F1D1B"/>
  <text x="{px0+pw/2:.1f}" y="{py0-36:.1f}" text-anchor="middle" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="20" font-weight="700" fill="#C8A96A">124.0 mm</text>

  <!-- Dimension lines right (32.0 mm) -->
  <line x1="{px0+pw+32:.1f}" y1="{py0:.1f}" x2="{px0+pw+32:.1f}" y2="{py0+ph:.1f}" stroke="#C8A96A" stroke-width="1.8"/>
  <line x1="{px0+pw+14:.1f}" y1="{py0:.1f}" x2="{px0+pw+44:.1f}" y2="{py0:.1f}" stroke="#C8A96A" stroke-width="1.5"/>
  <line x1="{px0+pw+14:.1f}" y1="{py0+ph:.1f}" x2="{px0+pw+44:.1f}" y2="{py0+ph:.1f}" stroke="#C8A96A" stroke-width="1.5"/>
  <text x="{px0+pw+52:.1f}" y="{py0+ph/2+7:.1f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="18" font-weight="700" fill="#C8A96A" transform="rotate(-90 {px0+pw+52:.1f} {py0+ph/2:.1f})" text-anchor="middle">32.0 mm</text>

  <!-- Walnut plate rendering -->
  <rect x="{px0+6:.1f}" y="{py0+10:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{BODY_FILLET_R*S:.1f}" fill="#0B0A09" fill-opacity="0.65"/>
  <rect x="{px0:.1f}" y="{py0:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="{BODY_FILLET_R*S:.1f}" fill="url(#walnut)" stroke="#FF4A4A" stroke-width="2.2"/>
  <g clip-path="url(#plateClip)">{grain_lines}</g>

  <!-- Keepout reference overlays -->
  <rect x="{fx0:.1f}" y="{fy0:.1f}" width="{fw:.1f}" height="{fh:.1f}" rx="{FELT_RECESS_R*S:.1f}" fill="none" stroke="#6CB4FF" stroke-width="1.6" stroke-dasharray="9,6" stroke-opacity="0.8"/>
  {feet_svg}

  <!-- Engraved dark-charred typography on walnut -->
  <g text-anchor="middle" fill="#160D08">
    <text x="{px0+pw/2:.1f}" y="{py0+9.2*S:.1f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="{3.4*S:.1f}" font-weight="700" letter-spacing="{1.4*S:.1f}">OMASTOIC DESK</text>
    <line x1="{px0+34.0*S:.1f}" y1="{py0+11.5*S:.1f}" x2="{px0+90.0*S:.1f}" y2="{py0+11.5*S:.1f}" stroke="#160D08" stroke-width="2.0"/>
    <text x="{px0+pw/2:.1f}" y="{py0+15.3*S:.1f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="{1.95*S:.1f}" font-weight="700" letter-spacing="{0.45*S:.1f}">{sax.escape(ed["subtitle"])}</text>
    <text x="{px0+pw/2:.1f}" y="{py0+20.6*S:.1f}" font-family="DejaVu Serif, Georgia, serif" font-style="italic" font-size="{2.35*S:.1f}">{sax.escape(ed["quote_line1"])}</text>
    <text x="{px0+pw/2:.1f}" y="{py0+24.6*S:.1f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="{1.55*S:.1f}" letter-spacing="{0.25*S:.1f}">{sax.escape(ed["quote_line2"])}</text>
  </g>

  <!-- Legend below walnut plate -->
  <g font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="17" fill="#C4BCB0">
    <rect x="115" y="750" width="22" height="22" rx="4" fill="#160D08" stroke="#8C7E70" stroke-width="1.5"/>
    <text x="150" y="767">#000000 — Walnut Engrave (Atomstack A40 Max: 6000 mm/min, 28–35% power, 1 pass)</text>
    <rect x="115" y="792" width="22" height="22" rx="4" fill="none" stroke="#FF4A4A" stroke-width="2.5"/>
    <text x="150" y="809">#FF0000 — 124.0 × 32.0 mm Cut / Scrap-MDF Alignment Jig Outline (R1.5 mm)</text>
    <rect x="115" y="834" width="22" height="22" rx="4" fill="none" stroke="#6CB4FF" stroke-width="2" stroke-dasharray="5,3"/>
    <text x="150" y="851">#0000FF — Non-Output CAD Keepouts: 118×26 mm felt recess + 4× Ø8.0 mm corner feet</text>
  </g>

  <rect x="115" y="905" width="940" height="135" rx="10" fill="#171514" stroke="#2D2926" stroke-width="1.5"/>
  <text x="145" y="944" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="17" font-weight="700" fill="#C8A96A">WORKSHOP TIP</text>
  <text x="145" y="978" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="16" fill="#BDB5A8">Fit 4× Ø8 mm corner silicone feet inside the blue keepouts instead of full wool felt so the</text>
  <text x="145" y="1006" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="16" fill="#BDB5A8">hand-oiled walnut baseplate engraving stays visible. Run a scrap walnut swatch first.</text>

  <!-- RIGHT CARD: 800x480 E-Ink Boot Screen Mockup -->
  <rect x="1150" y="195" width="1180" height="890" rx="18" fill="#1F1D1B" stroke="#302C28" stroke-width="2"/>
  <text x="1195" y="252" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="22" font-weight="700" fill="#E6DFD3" letter-spacing="2">2. E-INK COLD-BOOT SPLASH (800×480 · 219 PPI)</text>
  <text x="1195" y="286" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="17" fill="#9B9286">GDEY0426T82 / SSD1677 · Opt-in flag: -DOMASTOIC_EDITION_{ed["recipient"]}=1 ([env:{ed["slug"].replace("-", "_")}])</text>

  <!-- Walnut Front Frame around E-Ink -->
  <rect x="1310" y="330" width="880" height="560" rx="22" fill="#4E3322" stroke="#2A1910" stroke-width="4"/>
  <!-- Flush matte glass / E-Ink paper panel (800 x 480 at 1:1!) -->
  <rect x="1350" y="370" width="800" height="480" rx="6" fill="#EFECE4" stroke="#242220" stroke-width="3"/>
  <!-- Subtle architectural outer hairline frame (matches firmware 28 px inset) -->
  <rect x="1378" y="398" width="744" height="424" fill="none" stroke="#B7B3AA" stroke-width="2"/>

  <!-- Geometric Emblem -->
  <g transform="translate(0, 74)">
    {boot_emblem}
  </g>

  <!-- E-Ink Typography (exact layout matching firmware/src/editions.h) -->
  <g text-anchor="middle" fill="#141414">
    <text x="1750" y="594" font-family="DejaVu Sans Mono, monospace" font-size="44" font-weight="700" letter-spacing="8">OMASTOIC DESK</text>
    <line x1="1640" y1="628" x2="1860" y2="628" stroke="#5A5854" stroke-width="2.5"/>
    <text x="1750" y="676" font-family="DejaVu Sans Mono, monospace" font-size="25" font-weight="700" letter-spacing="4">{sax.escape(ed["boot_edition_line"])}</text>
    <text x="1750" y="780" font-family="DejaVu Sans Mono, monospace" font-size="18" fill="#52504C" letter-spacing="3">{sax.escape(ed["boot_footer"])}</text>
  </g>

  <!-- Footer caption under E-Ink -->
  <text x="1750" y="948" text-anchor="middle" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="18" fill="#C4BCB0">Displayed 2.5 s on cold boot, then transitions directly to curated Stoic passages — zero setup required.</text>
  <text x="1750" y="982" text-anchor="middle" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="16" fill="#8D857A">100% offline by default · Standard open-source build stays generic when edition flags are 0</text>
</svg>
'''
    tmp_svg = prev_dir / "_tmp_baseplate_boot.svg"
    out_png = prev_dir / "baseplate-and-boot-preview.png"
    tmp_svg.write_text(preview_svg, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-o", str(out_png), str(tmp_svg)], check=True)
    tmp_svg.unlink()


def generate_gift_box_preview(ed, out_dir, box_meta):
    prev_dir = out_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)

    SHEET_W, SHEET_H = box_meta["sheet"]
    S = 3.65
    ox, oy = 142.0, 225.0

    inner = box_meta["svg_text"].split('<g id="CUT"', 1)[1].rsplit('</svg>', 1)[0]
    inner = '<g id="CUT"' + inner

    def label_box(key, title, dims):
        bx, by, bw, bh = box_meta[key]
        cx = ox + (bx + bw / 2.0) * S
        cy = oy + (by + bh / 2.0) * S
        y_off = 128 if key == "lid" else 0
        return (
            f'<text x="{cx:.1f}" y="{cy + y_off - 8:.1f}" text-anchor="middle" '
            f'font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="22" font-weight="700" fill="#1F3B5C">{title}</text>'
            f'<text x="{cx:.1f}" y="{cy + y_off + 20:.1f}" text-anchor="middle" '
            f'font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="18" fill="#52657A">{dims}</text>'
        )

    labels = "".join([
        label_box("lid", "LIFT-OFF LID", "182 × 120 mm (engraved)"),
        label_box("bot", "BOTTOM PANEL", "182 × 120 mm · 2 divider slots"),
        label_box("reg", "LID REG. COLLAR", "175.4 × 113.4 mm (0.3 mm slip)"),
        label_box("front", "FRONT WALL", "182 × 45 mm"),
        label_box("back", "BACK WALL", "182 × 45 mm"),
        label_box("left", "LEFT WALL", "120 × 45 mm"),
        label_box("right", "RIGHT WALL", "120 × 45 mm"),
        label_box("div", "CABLE DIVIDER", "113.8 × 38 mm"),
    ])

    preview_svg = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="2400" height="1350" viewBox="0 0 2400 1350">
  <rect x="0" y="0" width="2400" height="1350" fill="#F4F1EA"/>

  <text x="90" y="78" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="34" font-weight="700" fill="#1A1917" letter-spacing="3">OMASTOIC DESK {ed["number"]} — 3 mm MDF GIFT BOX FLAT-PACK</text>
  <text x="90" y="116" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="20" fill="#5C564E">Outer: 182 × 120 × 48 mm · Inner: 176 × 114 × 42 mm (136 mm monolith bay + 37 mm USB-C cable bay + A6 card) · Kerf: 0.15 mm</text>
  <line x1="90" y1="142" x2="2310" y2="142" stroke="#D5CFC3" stroke-width="2"/>

  <rect x="{ox:.1f}" y="{oy:.1f}" width="{SHEET_W*S:.1f}" height="{SHEET_H*S:.1f}" rx="8" fill="#FFFFFF" stroke="#B8B0A2" stroke-width="2.5" stroke-dasharray="12,8"/>
  <text x="{ox+16:.1f}" y="{oy-14:.1f}" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="18" font-weight="700" fill="#6B645A">SHEET ENVELOPE: 580 × 260 mm (FITS STANDARD 600 × 300 mm 3 mm MDF &amp; ATOMSTACK A40 MAX 800 × 400 mm BED)</text>

  <g transform="translate({ox:.1f}, {oy:.1f}) scale({S:.4f})">
    {inner}
  </g>

  {labels}

  <rect x="142" y="1205" width="2116" height="104" rx="12" fill="#E9E4D9" stroke="#CFC8BA" stroke-width="1.5"/>
  <text x="176" y="1248" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="20" font-weight="700" fill="#1A1917">LIGHTBURN LAYERS &amp; INTERNAL FITMENT</text>
  <text x="176" y="1284" font-family="DejaVu Sans, Helvetica, Arial, sans-serif" font-size="18" fill="#46413B">
    Red (#FF0000) = Through Cut (3 mm MDF/Birch, 0.15 mm kerf)  ·  Black (#000000) = Lid Engrave  ·  Walnut Monolith (124×83.2×32 mm) + Foam Cradle + Braided USB-C Cable + A6 Card (148×105 mm)
  </text>
</svg>
'''
    tmp_svg = prev_dir / "_tmp_gift_box.svg"
    out_png = prev_dir / "gift-box-flatpack-preview.png"
    tmp_svg.write_text(preview_svg, encoding="utf-8")
    subprocess.run(["rsvg-convert", "-o", str(out_png), str(tmp_svg)], check=True)
    tmp_svg.unlink()


def main():
    for ed in EDITIONS:
        out_dir = ROOT / "editions" / ed["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        generate_baseplate(ed, out_dir)
        box_meta = generate_gift_box(ed, out_dir)
        generate_laser_settings(ed, out_dir)
        generate_gift_card(ed, out_dir)
        generate_baseplate_and_boot_preview(ed, out_dir)
        if ed["render_box_preview"]:
            generate_gift_box_preview(ed, out_dir, box_meta)
        print(f"Generated {ed['slug']} -> {out_dir}")


if __name__ == "__main__":
    main()
