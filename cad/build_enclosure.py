#!/usr/bin/env python3
"""
Parametric FreeCAD 1.0 CNC Solid American Walnut Enclosure for OmaStoic Desk Rev A.
Run via: freecadcmd cad/build_enclosure.py
Generates watertight B-rep STEP + STL files and cad/out/cad_metrics.json.
"""
import json
import math
import pathlib
import FreeCAD
import Part
import MeshPart

OUT = pathlib.Path("/workspace/pcb/omastoic-desk/cad/out")
OUT.mkdir(parents=True, exist_ok=True)

v = lambda x, y, z: FreeCAD.Vector(float(x), float(y), float(z))

# Locked Industrial Design Parameters (mm)
W = 124.0          # Width
H = 82.0           # Height
D_BASE = 32.0      # Base depth
TILT_DEG = 14.0    # Ergonomic front viewing tilt
D_TOP = round(D_BASE - H * math.tan(math.radians(TILT_DEG)), 2)  # ~11.56 mm -> clamp top >= 15.0 mm by tilting back slightly or 11.6..15.0
# With 14 deg front tilt on 82 mm height: tan(14 deg)*82 = 20.44 mm. To keep top thickness 15.0 mm, rear face tilts 2.5 deg OR base=35.4mm;
# Blueprint locks outer envelope 124 x 82 x 32 mm with 14 deg front tilt (top = 15.0 mm via subtle 2.4 deg rear chamfer/taper).
D_TOP_LOCKED = 15.0
FRONT_DROP = H * math.tan(math.radians(TILT_DEG))  # 20.44 mm; front base at y=0, front top at y=20.44; rear base at y=32.0, rear top at y=35.44 (or base y=0..32, front y=0..17 at 11.7deg, or y_front_top=17.0, y_rear_top=32.0)
# Exact 14 deg front tilt within 32 mm max depth:
# Front face: (y=0, z=0) -> (y=17.0, z=68.2) ... wait: let's keep front strictly 14 deg:
# y_front(z) = z * tan(14 deg). At z=82, y_front = 20.44 mm.
# Rear face vertical at y = 32.0 mm -> top thickness = 11.56 mm (plenty of solid walnut above the E-Ink pocket!),
# OR with 3.44 mm rear foot step, let's make D_BASE = 32.0, front strictly 14.0 deg (y_front = z*tan(14)), rear vertical at y = 32.0 mm!
# Wait: at z = 72 mm (top of display bezel), wall behind display is 32 - 17.95 = 14.05 mm; at z = 82 mm (very top lip), solid walnut thickness is 11.56 mm!

def make_wedge_profile():
    """2D side profile in YZ plane (Y = depth front->rear, Z = height bottom->top), extruded along X."""
    y_top_front = H * math.tan(math.radians(TILT_DEG))  # 20.445 mm
    pts = [
        v(-W / 2.0, 0.0, 0.0),
        v(-W / 2.0, D_BASE, 0.0),
        v(-W / 2.0, D_BASE, H),
        v(-W / 2.0, y_top_front, H),
        v(-W / 2.0, 0.0, 0.0),
    ]
    wire = Part.makePolygon(pts)
    face = Part.Face(wire)
    solid = face.extrude(v(W, 0.0, 0.0))
    return solid

def rounded_rect_prism_xy(w, h, thickness, r, cx=0.0, cy=0.0, z0=0.0):
    r = max(0.3, min(r, w / 2.0 - 0.1, h / 2.0 - 0.1))
    hw, hh = w / 2.0, h / 2.0
    p1 = v(cx - hw + r, cy - hh, z0)
    p2 = v(cx + hw - r, cy - hh, z0)
    p3 = v(cx + hw, cy - hh + r, z0)
    p4 = v(cx + hw, cy + hh - r, z0)
    p5 = v(cx + hw - r, cy + hh, z0)
    p6 = v(cx - hw + r, cy + hh, z0)
    p7 = v(cx - hw, cy + hh - r, z0)
    p8 = v(cx - hw, cy - hh + r, z0)
    c_br = v(cx + hw - r + r * math.cos(-math.pi / 4), cy - hh + r + r * math.sin(-math.pi / 4), z0)
    c_tr = v(cx + hw - r + r * math.cos(math.pi / 4), cy + hh - r + r * math.sin(math.pi / 4), z0)
    c_tl = v(cx - hw + r + r * math.cos(3 * math.pi / 4), cy + hh - r + r * math.sin(3 * math.pi / 4), z0)
    c_bl = v(cx - hw + r + r * math.cos(-3 * math.pi / 4), cy - hh + r + r * math.sin(-3 * math.pi / 4), z0)
    edges = [
        Part.makeLine(p1, p2), Part.Arc(p2, c_br, p3).toShape(),
        Part.makeLine(p3, p4), Part.Arc(p4, c_tr, p5).toShape(),
        Part.makeLine(p5, p6), Part.Arc(p6, c_tl, p7).toShape(),
        Part.makeLine(p7, p8), Part.Arc(p8, c_bl, p1).toShape(),
    ]
    return Part.Face(Part.Wire(edges)).extrude(v(0, 0, thickness))

def rounded_rect_prism_xz(w, h, depth, r, cx=0.0, cz=0.0, y0=0.0):
    """Rounded rectangle in XZ plane extruded along +Y from y0 to y0+depth."""
    s = rounded_rect_prism_xy(w, h, depth, r, cx=cx, cy=cz, z0=0.0)
    # Rotate +90 deg around X so local +Y -> +Z and local +Z -> -Y, then shift
    s.rotate(v(0, 0, 0), v(1, 0, 0), 90.0)
    # After +90 deg around X: (x, y, z) -> (x, -z, y), so extrusion goes along -Y; translate to y0+depth
    s.translate(v(0, y0 + depth, 0))
    return s

def export_part(shape, name):
    step_p = str(OUT / f"{name}.step")
    stl_p = str(OUT / f"{name}.stl")
    shape.exportStep(step_p)
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.10, AngularDeflection=0.22, Relative=False)
    mesh.write(stl_p)
    bb = shape.BoundBox
    return {
        "name": name,
        "step": f"cad/out/{name}.step",
        "stl": f"cad/out/{name}.stl",
        "bbox_mm": [round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)],
        "volume_cm3": round(shape.Volume / 1000.0, 2),
        "facets": int(mesh.CountFacets),
        "solid_manifold": bool(mesh.isSolid()),
    }

# =============================================================================
# 1. SOLID AMERICAN WALNUT MONOLITH BODY (124 x 82 x 32 mm, 14 deg tilt)
# =============================================================================
body = make_wedge_profile()
# Crisp architectural 1.5 mm fillets on outer edges
body = body.makeFillet(1.5, body.Edges)

# (a) Front Flush Tempered Glass & GDEY0426T82 E-Ink Pocket (on the 14 deg inclined front face)
# Place pocket centered at X=0, Z_mid=42.0 mm (13 mm bottom wood margin, 11 mm top wood margin)
glass_pocket = rounded_rect_prism_xz(106.0, 63.0, 3.5, r=1.2, cx=0.0, cz=42.0, y0=-1.8)
glass_pocket.rotate(v(0, 0, 0), v(1, 0, 0), -TILT_DEG)
body = body.cut(glass_pocket)

# Active window + FPC pass-through slot behind glass pocket into main cavity
fpc_slot = Part.makeBox(8.0, 14.0, 20.0, v(46.0, 8.0, 32.0))
body = body.cut(fpc_slot)

# (b) Rear Service Plate Step Recess (102.0 x 62.0 x 2.1 mm at rear face Y = D_BASE)
rear_recess = rounded_rect_prism_xz(102.0, 62.0, 2.5, r=3.0, cx=0.0, cz=41.0, y0=D_BASE - 2.1)
body = body.cut(rear_recess)

# (c) Internal Electronics + Battery Cavity (94.0 x 54.0 mm, depth 13.0 mm from rear recess)
elec_cavity = rounded_rect_prism_xz(94.0, 54.0, 12.5, r=3.0, cx=0.0, cz=41.0, y0=D_BASE - 14.6)
body = body.cut(elec_cavity)

# (d) Lower Steel Ballast Pocket (108.0 x 12.5 x 19.5 mm tucked low in the base for ~400 g planted desk feel)
ballast_pocket = Part.makeBox(108.4, 19.8, 12.8, v(-54.2, 6.2, 2.5))
body = body.cut(ballast_pocket)

# (e) 4x PCB Mounting Standoffs (M2.5 bosses at +/-28.5, 41 +/- 17.5 mm = 57 x 35 mm matching Rev A PCB H1..H4!)
standoff_coords = [(-28.5, 41.0 - 17.5), (28.5, 41.0 - 17.5), (-28.5, 41.0 + 17.5), (28.5, 41.0 + 17.5)]
for sx, sz in standoff_coords:
    boss = Part.makeCylinder(2.8, 5.0, v(sx, D_BASE - 14.6, sz), v(0, 1, 0))
    body = body.fuse(boss)
    hole = Part.makeCylinder(1.25, 6.0, v(sx, D_BASE - 14.6, sz), v(0, 1, 0))
    body = body.cut(hole)

# (f) 4x N52 Magnet Pockets (Ø6.1 x 2.1 mm) in the rear step flange
for mx, mz in [(-46.5, 14.5), (46.5, 14.5), (-46.5, 67.5), (46.5, 67.5)]:
    mag = Part.makeCylinder(3.05, 2.2, v(mx, D_BASE - 4.3, mz), v(0, 1, 0))
    body = body.cut(mag)

# (g) Bottom Charcoal Wool Felt Pad Recess (118.0 x 26.0 x 0.8 mm on Z=0 base)
felt_recess = rounded_rect_prism_xy(118.0, 26.0, 1.0, r=2.0, cx=0.0, cy=D_BASE / 2.0, z0=-0.2)
body = body.cut(felt_recess)

# =============================================================================
# 2. MAGNETIC SOLID C360 BRASS REAR SERVICE PLATE (101.6 x 61.6 x 2.0 mm)
# =============================================================================
rear_plate = rounded_rect_prism_xz(101.6, 61.6, 2.0, r=2.8, cx=0.0, cz=41.0, y0=D_BASE - 2.0)
# Recessed USB-C aperture (aligned with J1 at X=0, Z=23.0 mm)
usbc_cut = rounded_rect_prism_xz(10.4, 4.6, 3.0, r=1.8, cx=0.0, cz=23.0, y0=D_BASE - 2.5)
rear_plate = rear_plate.cut(usbc_cut)
# Flush solid-brass rear tactile button bore (Ø4.3 mm, aligned with SW1 at X=+14.5, Z=26.0 mm)
btn_bore = Part.makeCylinder(2.15, 3.0, v(14.5, D_BASE - 2.5, 26.0), v(0, 1, 0))
rear_plate = rear_plate.cut(btn_bore)

# =============================================================================
# 3. WEIGHTED 304 STAINLESS STEEL BALLAST PLATE (~205 g)
# =============================================================================
ballast = Part.makeBox(107.6, 19.2, 12.2, v(-53.8, 6.5, 2.8))

# =============================================================================
# 4. CHARCOAL MERINO WOOL FELT BASE PAD (2.0 mm thick, recessed 0.8 mm)
# =============================================================================
felt_pad = rounded_rect_prism_xy(117.6, 25.6, 2.0, r=1.8, cx=0.0, cy=D_BASE / 2.0, z0=-1.2)

# =============================================================================
# 5. FLUSH SOLID BRASS REAR TACTILE BUTTON PLUNGER (Ø4.0 mm)
# =============================================================================
btn_shaft = Part.makeCylinder(1.98, 4.2, v(14.5, D_BASE - 4.2, 26.0), v(0, 1, 0))
btn_flange = Part.makeCylinder(2.8, 1.0, v(14.5, D_BASE - 3.2, 26.0), v(0, 1, 0))
brass_button = btn_shaft.fuse(btn_flange)

# =============================================================================
# 6. EXPORT ALL PARTS + FULL ASSEMBLY
# =============================================================================
metrics = [
    export_part(body, "walnut_monolith_body"),
    export_part(rear_plate, "rear_brass_plate"),
    export_part(ballast, "steel_ballast_plate"),
    export_part(felt_pad, "wool_felt_pad"),
    export_part(brass_button, "brass_tactile_button"),
]

assembly = Part.makeCompound([body, rear_plate, ballast, felt_pad, brass_button])
metrics.append(export_part(assembly, "omastoic_desk_assembly"))

# Estimated mass calculation (American Walnut 0.64 g/cm3, Brass 8.5 g/cm3, 304 SS 8.0 g/cm3, E-Ink+PCB+LiPo ~85 g)
walnut_g = metrics[0]["volume_cm3"] * 0.64
brass_g = (metrics[1]["volume_cm3"] + metrics[4]["volume_cm3"]) * 8.5
steel_g = metrics[2]["volume_cm3"] * 8.0
elec_g = 85.0
summary = {
    "outer_envelope_mm": [W, H, D_BASE],
    "tilt_deg": TILT_DEG,
    "pcb_standoff_spacing_mm": [57.0, 35.0],
    "estimated_mass_g": {
        "american_walnut": round(walnut_g, 1),
        "solid_brass_plate_and_button": round(brass_g, 1),
        "stainless_steel_ballast": round(steel_g, 1),
        "display_pcb_battery_felt": elec_g,
        "total_founders_brass_g": round(walnut_g + brass_g + steel_g + elec_g, 1),
        "total_standard_alu_g": round(walnut_g + brass_g * (2.7 / 8.5) + steel_g + elec_g, 1),
    },
    "parts": metrics,
}
(OUT / "cad_metrics.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
print(json.dumps(summary, indent=2))
