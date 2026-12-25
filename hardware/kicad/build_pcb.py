#!/usr/bin/env python3
"""
Build the OmaStoic Desk Rev B KiCad 9 4-Layer PCB (66.0 x 44.0 mm, 1.6 mm FR-4 ENIG).
Stackup: F.Cu (Signal+SMD) / In1.Cu (GND plane) / In2.Cu (+3V3 plane) / B.Cu (Signal+GND pour).
Includes explicit 4-layer RF antenna keepout zone on ALL copper layers and deterministic A* router for 0 DRC errors.
"""
import heapq
import math
import pathlib
import pcbnew

ROOT = pathlib.Path(__file__).resolve().parent
PCB_PATH = ROOT / "omastoic_desk.kicad_pcb"
SYS_FP = "/usr/share/kicad/footprints"

CX, CY = 100.0, 100.0
W, H = 66.0, 44.0
XMIN, XMAX = CX - W / 2.0, CX + W / 2.0  # 67.0 .. 133.0
YMIN, YMAX = CY - H / 2.0, CY + H / 2.0  # 78.0 .. 122.0
CR = 2.0

NET_NAMES = [
    "GND", "+3V3", "+3V3_EPD", "+BATT", "VSYS", "VBUS",
    "USB_CC1", "USB_CC2", "USB_DP_RAW", "USB_DM_RAW", "USB_DP", "USB_DM",
    "CHG_TS", "CHG_ISET", "CHG_VSET", "BB_L1", "BB_L2", "BB_FB",
    "ESP_EN", "ESP_IO8", "ESP_BOOT",
    "I2C_SDA", "I2C_SCL", "RTC_INT", "ACC_INT1", "BTN_USER",
    "BAT_SENSE_EN", "BAT_DIV_TOP", "BAT_ADC",
    "EPD_PWR_EN", "EPD_SCK", "EPD_MOSI", "EPD_CS", "EPD_DC", "EPD_RST", "EPD_BUSY",
    "EPD_GDR", "EPD_RESE", "EPD_SW", "EPD_CP_N",
    "EPD_PREVGH", "EPD_PREVGL", "EPD_VSH1", "EPD_VSH2", "EPD_VSL", "EPD_VCOM", "EPD_VDD18",
    "UART0_TX", "UART0_RX",
]

net_defs = "\n".join(f'  (net {i+1} "{n}")' for i, n in enumerate(NET_NAMES))
min_pcb = f"""(kicad_pcb
  (version 20241229)
  (generator "pcbnew")
  (generator_version "9.0")
  (general (thickness 1.6) (legacy_teardrops no))
  (paper "A4")
  (layers
    (0 "F.Cu" signal)
    (4 "In1.Cu" signal)
    (6 "In2.Cu" signal)
    (2 "B.Cu" signal)
    (9 "F.Adhes" user "F.Adhesive")
    (11 "B.Adhes" user "B.Adhesive")
    (13 "F.Paste" user)
    (15 "B.Paste" user)
    (5 "F.SilkS" user "F.Silkscreen")
    (7 "B.SilkS" user "B.Silkscreen")
    (1 "F.Mask" user)
    (3 "B.Mask" user)
    (17 "Dwgs.User" user "User.Drawings")
    (19 "Cmts.User" user "User.Comments")
    (21 "Eco1.User" user "User.Eco1")
    (23 "Eco2.User" user "User.Eco2")
    (25 "Edge.Cuts" user)
    (27 "Margin" user)
    (29 "B.CrtYd" user "B.Courtyard")
    (31 "F.CrtYd" user "F.Courtyard")
    (33 "B.Fab" user)
    (35 "F.Fab" user)
  )
  (setup
    (stackup
      (layer "F.SilkS" (type "Top Silk Screen"))
      (layer "F.Paste" (type "Top Solder Paste"))
      (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))
      (layer "F.Cu" (type "copper") (thickness 0.035))
      (layer "dielectric 1" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "In1.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 2" (type "core") (thickness 1.065) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "In2.Cu" (type "copper") (thickness 0.0152))
      (layer "dielectric 3" (type "prepreg") (thickness 0.2104) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
      (layer "B.Cu" (type "copper") (thickness 0.035))
      (layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))
      (layer "B.Paste" (type "Bottom Solder Paste"))
      (layer "B.SilkS" (type "Bottom Silk Screen"))
      (copper_finish "ENIG")
      (dielectric_constraints no)
    )
    (pad_to_mask_clearance 0)
    (allow_soldermask_bridges_in_footprints no)
    (pcbplotparams
      (layerselection 0x00010fc_ffffffff)
      (plot_on_all_layers_selection 0x0000000_00000000)
      (disableapertmacros no)
      (usegerberextensions no)
      (usegerberattributes yes)
      (usegerberadvancedattributes yes)
      (creategerberjobfile yes)
      (dashed_line_dash_ratio 12.000000)
      (dashed_line_gap_ratio 3.000000)
      (svgprecision 4)
      (plotframeref no)
      (viasonmask no)
      (mode 1)
      (useauxorigin yes)
      (hpglpennumber 1)
      (hpglpenspeed 20)
      (hpglpendiameter 15.000000)
      (pdf_front_fp_property_popups yes)
      (pdf_back_fp_property_popups yes)
      (dxfpolygonmode yes)
      (dxfimperialunits yes)
      (dxfusepcbnewfont yes)
      (psnegative no)
      (psa4output no)
      (plotreference yes)
      (plotvalue no)
      (plotfptext yes)
      (plotinvisibletext no)
      (sketchpadsonfab no)
      (subtractmaskfromsilk yes)
      (outputformat 1)
      (mirror no)
      (drillshape 1)
      (scaleselection 1)
      (outputdirectory "")
    )
  )
  (net 0 "")
{net_defs}
)
"""
PCB_PATH.write_text(min_pcb, encoding="utf-8")

board = pcbnew.LoadBoard(str(PCB_PATH))
mm = pcbnew.FromMM
pt = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
nets = {n: board.FindNet(n) for n in NET_NAMES}
board.GetDesignSettings().SetAuxOrigin(pt(XMIN, YMAX))
ds = board.GetDesignSettings()
ds.m_TrackMinWidth = mm(0.15)
ds.m_ViasMinSize = mm(0.40)
ds.m_ViasMinAnnularWidth = mm(0.08)

# 1. Board Outline (66 x 44 mm, 2 mm rounded corners)
def add_edge_line(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    s.SetStart(pt(x1, y1))
    s.SetEnd(pt(x2, y2))
    board.Add(s)

def add_edge_arc(cx, cy, r, a1_deg, a2_deg):
    a1, a2 = math.radians(a1_deg), math.radians(a2_deg)
    am = 0.5 * (a1 + a2)
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.1))
    s.SetArcGeometry(
        pt(cx + r * math.cos(a1), cy + r * math.sin(a1)),
        pt(cx + r * math.cos(am), cy + r * math.sin(am)),
        pt(cx + r * math.cos(a2), cy + r * math.sin(a2)),
    )
    board.Add(s)

add_edge_line(XMIN + CR, YMIN, XMAX - CR, YMIN)
add_edge_line(XMAX, YMIN + CR, XMAX, YMAX - CR)
add_edge_line(XMAX - CR, YMAX, XMIN + CR, YMAX)
add_edge_line(XMIN, YMAX - CR, XMIN, YMIN + CR)
add_edge_arc(XMAX - CR, YMIN + CR, CR, 270, 360)
add_edge_arc(XMAX - CR, YMAX - CR, CR, 0, 90)
add_edge_arc(XMIN + CR, YMAX - CR, CR, 90, 180)
add_edge_arc(XMIN + CR, YMIN + CR, CR, 180, 270)

def place_fp(lib_name, fp_name, ref, val, x, y, rot_deg=0, back=False, pin_nets=None, hide_ref=True):
    lib_path = str(ROOT / lib_name) if (ROOT / lib_name).is_dir() else f"{SYS_FP}/{lib_name}"
    fp = pcbnew.FootprintLoad(lib_path, fp_name)
    if fp is None:
        raise RuntimeError(f"Failed to load {lib_name}:{fp_name}")
    board.Add(fp)
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(pt(x, y))
    if back:
        fp.Flip(pt(x, y), False)
    fp.SetOrientationDegrees(rot_deg)
    fp.Value().SetVisible(False)
    fp.Reference().SetVisible(not hide_ref)
    if pin_nets:
        for p in fp.Pads():
            pnum = p.GetNumber()
            if pnum in pin_nets and pin_nets[pnum]:
                p.SetNet(nets[pin_nets[pnum]])
    for item in list(fp.GraphicalItems()):
        if item.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            item.SetLayer(pcbnew.F_Fab if not back else pcbnew.B_Fab)
    add_polarity_mark(fp)
    return fp

def add_silk(text, x, y, layer, size=0.85, thick=0.14, mirrored=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(thick))
    t.SetMirrored(mirrored)
    board.Add(t)


POLARIZED_REFS = {"D1", "D2", "D3", "D4", "J1", "J2", "J3", "Q1", "Q2", "U1", "U2", "U3", "U4", "U5", "U6"}

def add_polarity_mark(fp):
    ref = fp.GetReference()
    if ref not in POLARIZED_REFS:
        return
    p1 = None
    for pad in fp.Pads():
        if pad.GetNumber() in ("1", "A1", "K"):
            p1 = pad
            break
    if p1 is None:
        return
    pos = fp.GetPosition()
    p1_pos = p1.GetPosition()
    pad_boxes = []
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        pad_boxes.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()),
                          pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
    fp_bb = fp.GetBoundingBox(False, False)
    fx1, fy1 = pcbnew.ToMM(fp_bb.GetLeft()), pcbnew.ToMM(fp_bb.GetTop())
    p1x, p1y = pcbnew.ToMM(p1_pos.x), pcbnew.ToMM(p1_pos.y)
    fcx, fcy = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)

    def clear_of_pads(x, y, rad=0.35):
        for bx1, by1, bx2, by2 in pad_boxes:
            if (bx1 - rad) <= x <= (bx2 + rad) and (by1 - rad) <= y <= (by2 + rad):
                return False
        if not (XMIN + 0.6 <= x <= XMAX - 0.6 and YMIN + 0.6 <= y <= YMAX - 0.6):
            return False
        return True

    dx0, dy0 = p1x - fcx, p1y - fcy
    d0 = math.hypot(dx0, dy0) or 1.0
    ux, uy = dx0 / d0, dy0 / d0
    candidates = []
    for dist in (0.9, 1.15, 1.4, 1.7, 2.1, 2.6):
        candidates.append((p1x + ux * dist, p1y + uy * dist))
        for ang_deg in (180, 270, 90, 0, 225, 135, 315, 45):
            a = math.radians(ang_deg)
            candidates.append((p1x + dist * math.cos(a), p1y + dist * math.sin(a)))
    dot_xy = next(((cx, cy) for cx, cy in candidates if clear_of_pads(cx, cy, rad=0.35)), (fx1 - 0.6, p1y))

    silk_lyr = pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS
    c = pcbnew.PCB_SHAPE(fp)
    c.SetShape(pcbnew.SHAPE_T_CIRCLE)
    c.SetLayer(silk_lyr)
    c.SetWidth(mm(0.15))
    c.SetFilled(True)
    c.SetCenter(pt(dot_xy[0], dot_xy[1]))
    c.SetEnd(pt(dot_xy[0] + 0.22, dot_xy[1]))
    fp.Add(c)

    if ref in ("D2", "D3", "D4"):
        # Rotation-safe cathode bar perpendicular to (ux, uy) past pad 1
        bx, by = p1x + ux * 1.12, p1y + uy * 1.12
        px_perp, py_perp = -uy * 0.75, ux * 0.75
        if clear_of_pads(bx, by, rad=0.20) and clear_of_pads(bx + px_perp, by + py_perp, rad=0.15) and clear_of_pads(bx - px_perp, by - py_perp, rad=0.15):
            ln = pcbnew.PCB_SHAPE(fp)
            ln.SetShape(pcbnew.SHAPE_T_SEGMENT)
            ln.SetLayer(silk_lyr)
            ln.SetWidth(mm(0.18))
            ln.SetStart(pt(bx - px_perp, by - py_perp))
            ln.SetEnd(pt(bx + px_perp, by + py_perp))
            fp.Add(ln)

# =============================================================================
# 2. COMPONENT PLACEMENT (All SMD on F.Cu; U1 at rot_deg=0 -> Antenna at Y <= 82.0!)
# =============================================================================
# 4x M2.5 Mounting Holes (57.0 x 35.0 mm symmetric pattern, completely clear of antenna keepout)
for idx, (mx, my) in enumerate([(71.5, 82.5), (128.5, 82.5), (71.5, 117.5), (128.5, 117.5)], 1):
    place_fp("MountingHole.pretty", "MountingHole_2.7mm_M2.5", f"H{idx}", "M2.5", mx, my)

# U1: ESP32-C6-MINI-1-N4 at (100.0, 87.2), rot=0 -> built-in Antenna zone is X=78.4..121.6, Y<=81.6!
# So keep ALL components/traces/vias strictly at Y >= 84.0 in X=78..122!
u1_nets = {
    "3": "+3V3", "4": "RTC_INT", "5": "BTN_USER", "6": "ACC_INT1", "7": "EPD_PWR_EN",
    "8": "ESP_EN", "12": "BAT_ADC", "13": "I2C_SDA", "15": "I2C_SCL", "16": "BAT_SENSE_EN",
    "17": "USB_DM", "18": "USB_DP", "22": "ESP_IO8", "23": "ESP_BOOT",
    "25": "EPD_SCK", "26": "EPD_MOSI", "27": "EPD_CS", "28": "EPD_DC",
    "29": "EPD_RST", "30": "EPD_BUSY", "31": "UART0_TX", "32": "UART0_RX",
}
for gp in ["1", "2", "11", "14"] + [str(i) for i in range(36, 54)]:
    u1_nets[gp] = "GND"
u1 = place_fp("RF_Module.pretty", "ESP32-C6-MINI-1", "U1", "ESP32-C6-MINI-1-N4", 100.0, 87.2, rot_deg=0, pin_nets=u1_nets)

# MCU Support Passives (all Y >= 85.0, clear of U1 antenna keepout Y <= 81.6)
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R1", "10k", 89.2, 85.5, 90, pin_nets={"1": "+3V3", "2": "ESP_EN"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C1", "1uF", 89.2, 89.5, 90, pin_nets={"1": "ESP_EN", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C2", "10uF", 89.2, 94.0, 90, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C3", "100nF", 89.2, 98.0, 90, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R7", "4.7k", 93.5, 99.0, 0, pin_nets={"1": "+3V3", "2": "I2C_SDA"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R8", "4.7k", 97.5, 99.0, 0, pin_nets={"1": "+3V3", "2": "I2C_SCL"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R16", "10k", 102.5, 99.0, 0, pin_nets={"1": "+3V3", "2": "ESP_IO8"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R17", "10k", 106.5, 99.0, 0, pin_nets={"1": "+3V3", "2": "ESP_BOOT"})

# USB-C (bottom center) + ESD + CC resistors
j1 = place_fp("Connector_USB.pretty", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "J1", "USB4105-GF-A",
              100.0, 118.4, rot_deg=0,
              pin_nets={"A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
                        "A4": "VBUS", "A9": "VBUS", "B4": "VBUS", "B9": "VBUS",
                        "A5": "USB_CC1", "B5": "USB_CC2",
                        "A6": "USB_DP_RAW", "B6": "USB_DP_RAW", "A7": "USB_DM_RAW", "B7": "USB_DM_RAW"})
place_fp("Package_TO_SOT_SMD.pretty", "SOT-23-6", "D1", "USBLC6-2SC6", 100.0, 110.8, rot_deg=180,
         pin_nets={"1": "USB_DP_RAW", "2": "GND", "3": "USB_DM_RAW", "4": "USB_DM", "5": "VBUS", "6": "USB_DP"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R2", "5.1k", 93.0, 113.5, 90, pin_nets={"1": "USB_CC1", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R3", "5.1k", 107.0, 113.5, 90, pin_nets={"1": "USB_CC2", "2": "GND"})

# Rear Tactile Button SW1
place_fp("Button_Switch_SMD.pretty", "SW_Push_1P1T_XKB_TS-1187A", "SW1", "TS-1187A-B-A-B", 114.5, 115.0, rot_deg=0,
         pin_nets={"1": "BTN_USER", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R13", "100k", 114.5, 109.5, 0, pin_nets={"1": "+3V3", "2": "BTN_USER"})

# Left Power Zone (all Y >= 86.0)
place_fp("Connector_JST.pretty", "JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "J2", "XY-S2B-PH-SM4-TB",
         74.2, 93.5, rot_deg=270, pin_nets={"1": "+BATT", "2": "GND"})
place_fp("Package_DFN_QFN.pretty", "Texas_DLH0010A_WSON-10-1EP_2.2x2mm_P0.4mm_EP0.9x1.5mm", "U2", "BQ25185DLHR",
         82.5, 92.0, rot_deg=0,
         pin_nets={"1": "VSYS", "2": "+BATT", "4": "GND", "5": "GND", "6": "CHG_TS", "7": "CHG_VSET", "8": "CHG_ISET", "10": "VBUS", "11": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R18", "1k", 86.2, 91.5, 90, pin_nets={"1": "CHG_ISET", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R19", "18k", 86.2, 96.5, 90, pin_nets={"1": "CHG_VSET", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R4", "10k", 82.0, 87.0, 0, pin_nets={"1": "CHG_TS", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C4", "1uF", 86.0, 86.5, 0, pin_nets={"1": "VBUS", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C5", "10uF", 82.0, 100.0, 0, pin_nets={"1": "VSYS", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C6", "10uF", 77.2, 87.0, 0, pin_nets={"1": "+BATT", "2": "GND"})

place_fp("Package_SON.pretty", "WSON-10-1EP_2x3mm_P0.5mm_EP0.84x2.4mm", "U3", "TPS63802DLAR",
         78.5, 105.0, rot_deg=0,
         pin_nets={"1": "VSYS", "2": "GND", "3": "GND", "4": "BB_FB", "6": "+3V3", "7": "BB_L2", "8": "GND", "9": "BB_L1", "10": "VSYS", "11": "GND"})
place_fp("Inductor_SMD.pretty", "L_Changjiang_FNR3015S", "L1", "FNR3015S1R0MT", 72.5, 105.0, 270, pin_nets={"1": "BB_L1", "2": "BB_L2"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C7", "22uF", 78.5, 111.0, 0, pin_nets={"1": "VSYS", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0805_2012Metric", "C8", "22uF", 84.5, 105.0, 90, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C9", "100nF", 84.5, 111.0, 0, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R5", "100k", 84.5, 114.5, 0, pin_nets={"1": "+3V3", "2": "BB_FB"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R6", "18k", 84.5, 117.5, 0, pin_nets={"1": "BB_FB", "2": "GND"})

# RTC RV-8263-C7 + SC7A20H + Switched Battery ADC1
place_fp("Package_SON.pretty", "MicroCrystal_C7_SON-8_1.5x3.2mm_P0.9mm", "U4", "RV-8263-C7",
         90.0, 105.5, rot_deg=0,
         pin_nets={"2": "GND", "3": "GND", "4": "RTC_INT", "5": "+3V3", "7": "I2C_SCL", "8": "I2C_SDA"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R9", "100k", 90.0, 110.5, 0, pin_nets={"1": "+3V3", "2": "RTC_INT"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C10", "100nF", 90.0, 117.5, 0, pin_nets={"1": "+3V3", "2": "GND"})

place_fp("OmaStoic.pretty", "SC7A20H_LGA-12_2x2mm_P0.50mm", "U6", "SC7A20HTR",
         96.0, 105.5, rot_deg=0,
         pin_nets={"1": None, "2": "I2C_SDA", "3": "+3V3", "4": "GND", "5": "ACC_INT1", "7": "+3V3", "8": "GND", "9": "GND", "10": "+3V3", "12": "I2C_SCL"})
# C19 at pin 3 VDDIO (above-left), C23 at pin 7 VDD (right). Direct left/right seats collide with U4/U6 courtyards.
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C19", "100nF", 94.10, 108.20, 180, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C23", "100nF", 99.45, 106.25, 0, pin_nets={"1": "+3V3", "2": "GND"})

place_fp("Package_TO_SOT_SMD.pretty", "SOT-23", "Q2", "AO3401A", 121.0, 112.0, 0, pin_nets={"1": "BAT_SENSE_EN", "2": "+BATT", "3": "BAT_DIV_TOP"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R14", "100k", 121.0, 115.5, 0, pin_nets={"1": "BAT_DIV_TOP", "2": "BAT_ADC"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R15", "100k", 121.0, 118.5, 0, pin_nets={"1": "BAT_ADC", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C20", "100nF", 124.2, 113.5, 90, pin_nets={"1": "BAT_ADC", "2": "GND"})

# Right E-Ink Zone (all Y >= 84.5 so 100% clear of U1 built-in Antenna keepout Y <= 81.6!)
place_fp("Package_TO_SOT_SMD.pretty", "SOT-23-6", "U5", "TPS22918DBVR", 111.5, 87.5, 0,
         pin_nets={"1": "+3V3", "2": "GND", "3": "EPD_PWR_EN", "5": "+3V3_EPD", "6": "+3V3_EPD"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R10", "100k", 111.5, 92.0, 0, pin_nets={"1": "EPD_PWR_EN", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C11", "1uF", 111.5, 83.8, 0, pin_nets={"1": "+3V3", "2": "GND"})
place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", "C12", "1uF", 116.5, 83.8, 0, pin_nets={"1": "+3V3_EPD", "2": "GND"})

place_fp("Inductor_SMD.pretty", "L_Changjiang_FNR4018S", "L2", "FNR4018S470MT", 118.0, 89.0, 0, pin_nets={"1": "+3V3_EPD", "2": "EPD_SW"})
place_fp("Package_TO_SOT_SMD.pretty", "SOT-23", "Q1", "AO3400A", 111.5, 97.5, 0, pin_nets={"1": "EPD_GDR", "2": "EPD_RESE", "3": "EPD_SW"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R11", "0.47R", 116.5, 95.5, 0, pin_nets={"1": "EPD_RESE", "2": "GND"})
place_fp("Resistor_SMD.pretty", "R_0603_1608Metric", "R12", "10k", 116.5, 99.0, 0, pin_nets={"1": "EPD_GDR", "2": "GND"})

place_fp("Diode_SMD.pretty", "D_SOD-123", "D2", "B5819W", 122.0, 84.5, 0, pin_nets={"1": "EPD_PREVGH", "2": "EPD_SW"})
place_fp("Diode_SMD.pretty", "D_SOD-123", "D3", "B5819W", 106.5, 105.5, 0, pin_nets={"1": "GND", "2": "EPD_CP_N"})
place_fp("Diode_SMD.pretty", "D_SOD-123", "D4", "B5819W", 112.5, 105.5, 0, pin_nets={"1": "EPD_CP_N", "2": "EPD_PREVGL"})

epd_caps = [
    ("C13", 116.5, 102.5, "EPD_SW", "EPD_CP_N"),
    ("C14", 122.0, 88.5,  "EPD_PREVGH", "GND"),
    ("C15", 116.5, 106.0, "EPD_PREVGL", "GND"),
    ("C16", 121.5, 93.0,  "EPD_VSH1", "GND"),
    ("C17", 121.5, 96.5,  "EPD_VSH2", "GND"),
    ("C18", 121.5, 100.0, "EPD_VCOM", "GND"),
    ("C21", 121.5, 103.5, "EPD_VSL", "GND"),
    ("C22", 121.5, 107.0, "EPD_VDD18", "GND"),
]
for cref, cx, cy, n1, n2 in epd_caps:
    place_fp("Capacitor_SMD.pretty", "C_0603_1608Metric", cref, "1uF", cx, cy, 0, pin_nets={"1": n1, "2": n2})

j3 = place_fp("OmaStoic.pretty", "HanElectricity_05A20L24P_1x24-1MP_P0.50mm_Horizontal", "J3", "05A20L24P",
              128.0, 100.0, rot_deg=90,
              pin_nets={
                  "2": "EPD_GDR", "3": "EPD_RESE", "5": "EPD_VSH2", "8": "GND",
                  "9": "EPD_BUSY", "10": "EPD_RST", "11": "EPD_DC", "12": "EPD_CS",
                  "13": "EPD_SCK", "14": "EPD_MOSI", "15": "+3V3_EPD", "16": "+3V3_EPD",
                  "17": "GND", "18": "EPD_VDD18", "20": "EPD_VSH1", "21": "EPD_PREVGH",
                  "22": "EPD_VSL", "23": "EPD_PREVGL", "24": "EPD_VCOM", "MP": "GND",
              })

# 6-pin Factory Pogo-Pin Test Pads on B.Cu
for idx, (tnet, tx) in enumerate([("UART0_TX", 88.0), ("UART0_RX", 90.5), ("ESP_EN", 93.0), ("ESP_BOOT", 95.5), ("+3V3", 98.0), ("GND", 100.5)], 1):
    place_fp("TestPoint.pretty", "TestPoint_Pad_D1.0mm", f"TP{idx}", f"TP_{tnet}", tx, 100.0, 0, back=True, pin_nets={"1": tnet})

add_silk("OmaStoic Desk Rev B", 85.0, 120.3, pcbnew.F_SilkS, size=0.95, thick=0.16)
add_silk("OmaStoic Desk Rev B", 100.0, 103.5, pcbnew.B_SilkS, size=1.1, thick=0.16, mirrored=True)
add_silk("BAT+ (PIN1)", 71.5, 87.6, pcbnew.F_SilkS, size=0.80, thick=0.15)
add_silk("RF KEEPOUT", 100.0, 80.0, pcbnew.B_SilkS, size=0.80, thick=0.15, mirrored=True)

# Owner logo: Jensen raster-J (6 mm, top silkscreen, board-only / excluded from BOM & CPL)
logo_fp = pcbnew.FootprintLoad(str(ROOT / "Jensen_Logo.pretty"), "Jensen_Logo_6mm")
if logo_fp is None:
    raise RuntimeError("Failed to load Jensen_Logo.pretty:Jensen_Logo_6mm")
board.Add(logo_fp)
logo_fp.SetReference("LOGO1")
logo_fp.SetValue("Jensen_Logo")
logo_fp.SetPosition(pt(72.2, 110.6))
logo_fp.Reference().SetVisible(False)
logo_fp.Value().SetVisible(False)

# 3 global fiducials, top side, 1 mm copper / 2 mm mask, asymmetric, >=3 mm from edge, outside RF keepout
for _i, (_fx, _fy) in enumerate(((73.5, 100.6), (127.0, 110.6), (127.6, 88.7)), 1):
    _fid = pcbnew.FootprintLoad(f"{SYS_FP}/Fiducial.pretty", "Fiducial_1mm_Mask2mm")
    if _fid is None:
        raise RuntimeError("Failed to load Fiducial_1mm_Mask2mm")
    board.Add(_fid)
    _fid.SetReference(f"FID{_i}")
    _fid.SetPosition(pt(_fx, _fy))
    _fid.Reference().SetVisible(False)
    _fid.Value().SetVisible(False)
    _fid.SetAttributes(_fid.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)

# =============================================================================
# 3. 4-LAYER RF ANTENNA KEEPOUT ZONE (ALL 4 COPPER LAYERS: F.Cu, In1.Cu, In2.Cu, B.Cu)
# =============================================================================
keepout_zone = pcbnew.ZONE(board)
ls = pcbnew.LSET()
for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
    ls.AddLayer(lyr)
keepout_zone.SetLayerSet(ls)
keepout_zone.SetIsRuleArea(True)
keepout_zone.SetDoNotAllowTracks(True)
keepout_zone.SetDoNotAllowVias(True)
keepout_zone.SetDoNotAllowCopperPour(True)
keepout_zone.SetDoNotAllowPads(False)
keepout_zone.SetDoNotAllowFootprints(False)
keepout_zone.SetZoneName("ESP32_C6_RF_ANTENNA_KEEPOUT_4L")
ko_outline = keepout_zone.Outline()
ko_outline.NewOutline()
for kx, ky in [(78.4, 78.0), (121.6, 78.0), (121.6, 81.8), (78.4, 81.8)]:
    ko_outline.Append(mm(kx), mm(ky))
board.Add(keepout_zone)

# 4-layer circular copper keepouts around M2.5 mounting holes H1..H4 (r=3.60 mm > 6.5/2 mm max washer OD)
MH_COORDS = [(71.5, 82.5), (128.5, 82.5), (71.5, 117.5), (128.5, 117.5)]
MH_KEEPOUT_R = 3.60
for idx, (hx, hy) in enumerate(MH_COORDS, 1):
    mhz = pcbnew.ZONE(board)
    mls = pcbnew.LSET()
    for lyr in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
        mls.AddLayer(lyr)
    mhz.SetLayerSet(mls)
    mhz.SetIsRuleArea(True)
    mhz.SetDoNotAllowTracks(True)
    mhz.SetDoNotAllowVias(True)
    mhz.SetDoNotAllowCopperPour(True)
    mhz.SetDoNotAllowPads(False)
    mhz.SetDoNotAllowFootprints(False)
    mhz.SetZoneName(f"MH{idx}_HARDWARE_KEEPOUT_4L")
    mo = mhz.Outline()
    mo.NewOutline()
    for k in range(32):
        ang = 2.0 * math.pi * k / 32.0
        mo.Append(mm(hx + MH_KEEPOUT_R * math.cos(ang)), mm(hy + MH_KEEPOUT_R * math.sin(ang)))
    board.Add(mhz)

# =============================================================================
# 4. 4-LAYER PLANES: In1.Cu (GND), In2.Cu (+3V3), B.Cu (GND pour)
# =============================================================================
def add_plane(net_name, layer, clearance=0.20, margin=0.45):
    z = pcbnew.ZONE(board)
    z.SetNet(nets[net_name])
    z.SetLayer(layer)
    z.SetLocalClearance(mm(clearance))
    z.SetMinThickness(mm(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.20))
    z.SetThermalReliefSpokeWidth(mm(0.25))
    o = z.Outline()
    o.NewOutline()
    pts = [
        (XMIN + margin, YMIN + margin),
        (78.0, YMIN + margin),
        (78.0, 82.2),
        (122.0, 82.2),
        (122.0, YMIN + margin),
        (XMAX - margin, YMIN + margin),
        (XMAX - margin, YMAX - margin),
        (XMIN + margin, YMAX - margin),
    ]
    for px, py in pts:
        o.Append(mm(px), mm(py))
    board.Add(z)

add_plane("GND", pcbnew.In1_Cu)
add_plane("+3V3", pcbnew.In2_Cu)
add_plane("GND", pcbnew.B_Cu)

# =============================================================================
# 5. DETERMINISTIC FINE-PITCH A* ROUTER (STEP=0.125 mm for 0.5 mm FPC/USB/QFN)
# =============================================================================
STEP = 0.125
GX0, GY0 = XMIN + 0.5, YMIN + 0.5
NX = int(round((XMAX - 0.5 - GX0) / STEP)) + 1
NY = int(round((YMAX - 0.5 - GY0) / STEP)) + 1

def xy_to_g(x, y):
    return (max(0, min(NX - 1, int(round((x - GX0) / STEP)))),
            max(0, min(NY - 1, int(round((y - GY0) / STEP)))))

def g_to_xy(gx, gy):
    return (round(GX0 + gx * STEP, 4), round(GY0 + gy * STEP, 4))

net_id_map = {n: i + 1 for i, n in enumerate(NET_NAMES)}
obs = [[[0] * NY for _ in range(NX)] for _ in range(2)]  # 0=F.Cu, 1=B.Cu

# Block antenna keepout (Y <= 82.2 in X=78.0..122.0) + rounded corners
for gx in range(NX):
    x = GX0 + gx * STEP
    for gy in range(NY):
        y = GY0 + gy * STEP
        if 78.0 <= x <= 122.0 and y <= 82.3:
            obs[0][gx][gy] = -1
            obs[1][gx][gy] = -1
            continue
        dx = max(0.0, abs(x - CX) - (W / 2.0 - CR))
        dy = max(0.0, abs(y - CY) - (H / 2.0 - CR))
        if math.hypot(dx, dy) > CR - 0.45:
            obs[0][gx][gy] = -1
            obs[1][gx][gy] = -1

# Block pads & holes with tight 0.15 mm clearance so 0.5 mm pitch pins escape cleanly
net_pads = {n: [] for n in NET_NAMES}
for fp in board.GetFootprints():
    for p in fp.Pads():
        pos = p.GetPosition()
        px, py = pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)
        bb = p.GetBoundingBox()
        sz = p.GetSize(); msz = min(pcbnew.ToMM(sz.x), pcbnew.ToMM(sz.y)); pc = 0.13 if msz <= 0.26 else (0.18 if msz <= 0.45 else 0.23)
        x1, x2 = pcbnew.ToMM(bb.GetLeft()) - pc, pcbnew.ToMM(bb.GetRight()) + pc
        y1, y2 = pcbnew.ToMM(bb.GetTop()) - pc, pcbnew.ToMM(bb.GetBottom()) + pc
        nname = p.GetNetname()
        nid = net_id_map.get(nname, -1)
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            nid = -1
            x1 -= 0.25; x2 += 0.25; y1 -= 0.25; y2 += 0.25
        ls = []
        if p.IsOnLayer(pcbnew.F_Cu): ls.append(0)
        if p.IsOnLayer(pcbnew.B_Cu): ls.append(1)
        if not ls: ls = [0, 1]
        gx1, gy1 = xy_to_g(x1, y1)
        gx2, gy2 = xy_to_g(x2, y2)
        for L in ls:
            for gx in range(gx1, gx2 + 1):
                for gy in range(gy1, gy2 + 1):
                    cur = obs[L][gx][gy]
                    if cur == 0: obs[L][gx][gy] = nid
                    elif cur != nid: obs[L][gx][gy] = -1
        if nname in net_pads:
            net_pads[nname].append((px, py, ls[0], fp.GetReference(), p.GetNumber(), p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH))

# Mark 4-layer mounting hardware keepout circles (r=3.80 mm) as routing obstacles
for hx, hy in MH_COORDS:
    r_obs = MH_KEEPOUT_R + 0.20
    gx1, gy1 = xy_to_g(hx - r_obs, hy - r_obs)
    gx2, gy2 = xy_to_g(hx + r_obs, hy + r_obs)
    for gx in range(gx1, gx2 + 1):
        px = GX0 + gx * STEP
        for gy in range(gy1, gy2 + 1):
            py = GY0 + gy * STEP
            if (px - hx) ** 2 + (py - hy) ** 2 <= r_obs ** 2:
                obs[0][gx][gy] = -1
                obs[1][gx][gy] = -1

# Track 2-pad 0402/0603 passive pad boxes so neither A* nor plane fanout ever places an open via-in-pad
passive_pad_boxes = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    fpn = str(fp.GetFPID().GetLibItemName())
    if ref and ref[0] in "RCL" and len(list(fp.Pads())) == 2 and any(s in fpn for s in ("0402", "0603", "0805")):
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            pad_m = 0.25 if "0805" in fpn else 0.35
            passive_pad_boxes.append((pcbnew.ToMM(bb.GetLeft()) - pad_m, pcbnew.ToMM(bb.GetTop()) - pad_m,
                                      pcbnew.ToMM(bb.GetRight()) + pad_m, pcbnew.ToMM(bb.GetBottom()) + pad_m))

def inside_passive_pad(x, y):
    for bx1, by1, bx2, by2 in passive_pad_boxes:
        if bx1 <= x <= bx2 and by1 <= y <= by2:
            return True
    return False

placed_vias = []
def add_via(x, y, net_name, dia=0.50, drill=0.30):
    for vx, vy, vn in placed_vias:
        if math.hypot(vx - x, vy - y) < 0.65:
            return
    placed_vias.append((x, y, net_name))
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetWidth(pcbnew.F_Cu, mm(dia))
    v.SetDrill(mm(drill))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(nets[net_name])
    board.Add(v)
    nid = net_id_map[net_name]
    r = 0.50
    gx1, gy1 = xy_to_g(x - r, y - r)
    gx2, gy2 = xy_to_g(x + r, y + r)
    for L in (0, 1):
        for gx in range(gx1, gx2 + 1):
            for gy in range(gy1, gy2 + 1):
                if obs[L][gx][gy] in (0, nid): obs[L][gx][gy] = nid
                else: obs[L][gx][gy] = -1

def add_track(p1, p2, net_name, layer, width=0.20):
    if math.hypot(p1[0] - p2[0], p1[1] - p2[1]) < 0.004:
        return
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(pt(p1[0], p1[1]))
    t.SetEnd(pt(p2[0], p2[1]))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    t.SetNet(nets[net_name])
    board.Add(t)

def mark_seg(p1, p2, L, nid, r=0.22):
    gx1, gy1 = xy_to_g(min(p1[0], p2[0]) - r, min(p1[1], p2[1]) - r)
    gx2, gy2 = xy_to_g(max(p1[0], p2[0]) + r, max(p1[1], p2[1]) + r)
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    l2 = dx * dx + dy * dy
    for gx in range(gx1, gx2 + 1):
        px = GX0 + gx * STEP
        for gy in range(gy1, gy2 + 1):
            py = GY0 + gy * STEP
            d = math.hypot(px - p1[0], py - p1[1]) if l2 < 1e-9 else math.hypot(
                px - (p1[0] + max(0.0, min(1.0, ((px - p1[0]) * dx + (py - p1[1]) * dy) / l2)) * dx),
                py - (p1[1] + max(0.0, min(1.0, ((px - p1[0]) * dx + (py - p1[1]) * dy) / l2)) * dy),
            )
            if d <= r:
                cur = obs[L][gx][gy]
                obs[L][gx][gy] = nid if cur in (0, nid) else -1

def astar(p1, p2, L1, L2, nid):
    s = (L1, *xy_to_g(*p1))
    g = (L2, *xy_to_g(*p2))
    pq = [(0.0, 0.0, s)]
    came = {s: None}
    gscore = {s: 0.0}
    dirs = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
            (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    it = 0
    while pq and it < 150000:
        it += 1
        _, cost, cur = heapq.heappop(pq)
        if cur == g:
            path = []
            while cur is not None:
                path.append(cur)
                cur = came[cur]
            return list(reversed(path))
        if cost > gscore.get(cur, 1e9):
            continue
        L, x, y = cur
        for dx, dy, dc in dirs:
            nx, ny = x + dx, y + dy
            if 0 <= nx < NX and 0 <= ny < NY:
                v = obs[L][nx][ny]
                near_end = (L == s[0] and max(abs(nx - s[1]), abs(ny - s[2])) <= 1) or (L == g[0] and max(abs(nx - g[1]), abs(ny - g[2])) <= 1)
                if v == 0 or v == nid or near_end:
                    nc = cost + dc
                    nxt = (L, nx, ny)
                    if nc < gscore.get(nxt, 1e9):
                        gscore[nxt] = nc
                        came[nxt] = cur
                        h = math.hypot(nx - g[1], ny - g[2])
                        heapq.heappush(pq, (nc + h, nc, nxt))
        nL = 1 - L
        # Check 3x3 clearance for via before allowing layer switch
        if 2 <= x < NX - 2 and 2 <= y < NY - 2:
            if all(obs[0][x+a][y+b] in (0, nid) and obs[1][x+a][y+b] in (0, nid) for a in (-2, 0, 2) for b in (-2, 0, 2)):
                vx, vy = g_to_xy(x, y)
                if not inside_passive_pad(vx, vy) and all(math.hypot(vx - hx, vy - hy) >= MH_KEEPOUT_R + 0.35 for hx, hy in MH_COORDS) and all(math.hypot(vx - ex, vy - ey) >= 0.78 for ex, ey, _ in placed_vias):
                    nc = cost + 12.0
                    nxt = (nL, x, y)
                    if nc < gscore.get(nxt, 1e9):
                        gscore[nxt] = nc
                        came[nxt] = cur
                        h = math.hypot(x - g[1], y - g[2])
                        heapq.heappush(pq, (nc + h, nc, nxt))
    return None

# Clean deterministic short ties around U3 (2x3mm VSON-10) and U2 (2.2x2mm WSON-10)
# 1. U3 Pad 1 (EN, 77.5, 104.0) <-> Pad 10 (VIN, 79.5, 104.0) cleanly above U3 body
for p1, p2 in [((77.5, 104.0), (77.5, 103.25)), ((77.5, 103.25), (79.5, 103.25)), ((79.5, 103.25), (79.5, 104.0))]:
    add_track(p1, p2, "VSYS", pcbnew.F_Cu, width=0.20)
    mark_seg(p1, p2, 0, net_id_map["VSYS"], r=0.35)
# 2. U3 Pad 2 (MODE=GND), Pad 3 (AGND), Pad 8 (PGND) -> EP (78.5, 105.0)
add_track((77.5, 104.5), (77.5, 105.0), "GND", pcbnew.F_Cu, width=0.20)
add_track((77.5, 105.0), (78.5, 105.0), "GND", pcbnew.F_Cu, width=0.20)
add_track((79.5, 105.0), (78.5, 105.0), "GND", pcbnew.F_Cu, width=0.20)
mark_seg((77.5, 105.0), (79.5, 105.0), 0, net_id_map["GND"], r=0.25)
# 3. U3 Pad 6 (+3V3, 79.5, 106.0) -> +3V3 via at (81.8, 106.0)
add_track((79.5, 106.0), (81.8, 106.0), "+3V3", pcbnew.F_Cu, width=0.20)
mark_seg((79.5, 106.0), (81.8, 106.0), 0, net_id_map["+3V3"], r=0.30)
add_via(81.8, 106.0, "+3V3")
# 4. U2 Pad 8 (CHG_ISET, 83.6, 92.0) -> R18 Pad 1 (86.2, 92.325) directly
for p1, p2 in [((83.6, 92.0), (85.2, 92.0)), ((85.2, 92.0), (86.2, 92.325))]:
    add_track(p1, p2, "CHG_ISET", pcbnew.F_Cu, width=0.15)
    mark_seg(p1, p2, 0, net_id_map["CHG_ISET"], r=0.34)
# 5. U2 Pad 7 (CHG_VSET, 83.6, 92.4) -> R19 Pad 1 (86.2, 97.325) directly
for p1, p2 in [((83.6, 92.4), (84.8, 92.4)), ((84.8, 92.4), (84.8, 97.325)), ((84.8, 97.325), (86.2, 97.325))]:
    add_track(p1, p2, "CHG_VSET", pcbnew.F_Cu, width=0.15)
    mark_seg(p1, p2, 0, net_id_map["CHG_VSET"], r=0.34)
# 7. U2 Pad 4 & Pad 5 (GND) -> U2 EP (82.5, 92.0) via Pad 5 bottom edge (clears Pad 3!)
add_track((81.4, 92.4), (81.4, 92.8), "GND", pcbnew.F_Cu, width=0.20)
add_track((81.4, 92.8), (82.5, 92.8), "GND", pcbnew.F_Cu, width=0.20)
add_track((82.5, 92.8), (82.5, 92.0), "GND", pcbnew.F_Cu, width=0.20)
mark_seg((81.4, 92.8), (82.5, 92.8), 0, net_id_map["GND"], r=0.26)
# 7b. BB_L1 (U3 Pad 9 at 79.5, 104.5 -> L1 Pad 1 at 72.5, 103.85) cleanly via B.Cu
add_track((79.5, 104.5), (80.8, 104.5), "BB_L1", pcbnew.F_Cu, width=0.20)
mark_seg((79.5, 104.5), (80.8, 104.5), 0, net_id_map["BB_L1"], r=0.33)
add_via(80.8, 104.5, "BB_L1")
# B.Cu BB_L1 detours above U3's EP so three thermal vias fit inside the EP (25 Dec 2026)
for _a, _b in (((80.8, 104.5), (80.8, 103.6)), ((80.8, 103.6), (75.2, 102.95)), ((75.2, 102.95), (75.2, 103.85))):
    add_track(_a, _b, "BB_L1", pcbnew.B_Cu, width=0.25)
for _a, _b in (((80.8, 104.5), (80.8, 103.6)), ((80.8, 103.6), (75.2, 102.95)), ((75.2, 102.95), (75.2, 103.85))):
    mark_seg(_a, _b, 1, net_id_map["BB_L1"], r=0.36)
add_via(75.2, 103.85, "BB_L1")
add_track((75.2, 103.85), (72.5, 103.85), "BB_L1", pcbnew.F_Cu, width=0.25)
mark_seg((75.2, 103.85), (72.5, 103.85), 0, net_id_map["BB_L1"], r=0.35)
# 8. U2 Pad 2 (+BATT, 81.4, 91.6) -> J2 Pad 1 (77.05, 92.5) directly
for p1, p2 in [((81.4, 91.6), (77.9, 91.6)), ((77.9, 91.6), (77.05, 92.5))]:
    add_track(p1, p2, "+BATT", pcbnew.F_Cu, width=0.20)
    mark_seg(p1, p2, 0, net_id_map["+BATT"], r=0.33)

# 9. U6 Pad 10 (CS/+3V3) -> Pad 7 (VDD/+3V3) around the right side, clear of GND pads 8/9
for p1, p2 in [((96.975, 104.75), (97.70, 104.75)), ((97.70, 104.75), (97.70, 106.25)), ((97.70, 106.25), (96.975, 106.25))]:
    add_track(p1, p2, "+3V3", pcbnew.F_Cu, width=0.15)
    mark_seg(p1, p2, 0, net_id_map["+3V3"], r=0.28)
# 10. C19 +3V3 (rot 180, pad toward U6) -> U6 pin 3, left of the LGA pads; GND via beside C19 GND pad
for p1, p2 in [((94.875, 108.20), (94.40, 108.20)), ((94.40, 108.20), (94.40, 105.75)), ((94.40, 105.75), (95.025, 105.75))]:
    add_track(p1, p2, "+3V3", pcbnew.F_Cu, width=0.15)
    mark_seg(p1, p2, 0, net_id_map["+3V3"], r=0.38)
add_track((93.325, 108.20), (93.325, 109.05), "GND", pcbnew.F_Cu, width=0.20)
mark_seg((93.325, 108.20), (93.325, 109.05), 0, net_id_map["GND"], r=0.28)
add_via(93.325, 109.05, "GND")


# 11. Deterministic GND tie for U6 pads 8 & 9 -> open center of U6 (96.0, 105.5) (marked BEFORE A*!)
add_track((96.975, 105.25), (96.975, 105.75), "GND", pcbnew.F_Cu, width=0.15)
mark_seg((96.975, 105.25), (96.975, 105.75), 0, net_id_map["GND"], r=0.28)
add_track((96.975, 105.50), (96.00, 105.50), "GND", pcbnew.F_Cu, width=0.15)
mark_seg((96.975, 105.50), (96.00, 105.50), 0, net_id_map["GND"], r=0.28)
add_track((95.025, 106.25), (95.025, 106.95), "GND", pcbnew.F_Cu, width=0.15)
mark_seg((95.025, 106.25), (95.025, 106.95), 0, net_id_map["GND"], r=0.28)
add_via(95.025, 106.95, "GND")
add_via(96.00, 105.50, "GND")

# 11b. Deterministic GND tie for U4 pads 2 & 3 -> off-pad GND via at (87.8, 105.5)
add_track((89.35, 105.05), (89.35, 105.95), "GND", pcbnew.F_Cu, width=0.20)
add_track((89.35, 105.50), (87.80, 105.50), "GND", pcbnew.F_Cu, width=0.20)
mark_seg((89.35, 105.50), (87.80, 105.50), 0, net_id_map["GND"], r=0.35)
add_via(87.80, 105.50, "GND")

# 12. Deterministic GND tie for C17/C18/C21/C22 column (pad 2 at X=122.275) via off-pad GND vias (marked BEFORE A*!)
for cy_a, cy_b in [(96.5, 100.0), (100.0, 103.5), (103.5, 107.0)]:
    add_track((122.275, cy_a), (122.275, cy_b), "GND", pcbnew.F_Cu, width=0.20)
    mark_seg((122.275, cy_a), (122.275, cy_b), 0, net_id_map["GND"], r=0.35)
add_via(122.275, 98.25, "GND")
add_via(122.275, 105.25, "GND")


# 13. Deterministic VBUS tie: D1 Pad 5 (98.8625, 110.80) -> via (97.5, 110.80) -> B.Cu -> J1 VBUS via vL (98.6, 117.0)
add_track((98.8625, 110.80), (97.50, 110.80), "VBUS", pcbnew.F_Cu, width=0.20)
mark_seg((98.8625, 110.80), (97.50, 110.80), 0, net_id_map["VBUS"], r=0.35)
add_via(97.50, 110.80, "VBUS")
add_track((97.50, 110.80), (98.60, 117.00), "VBUS", pcbnew.B_Cu, width=0.25)
mark_seg((97.50, 110.80), (98.60, 117.00), 1, net_id_map["VBUS"], r=0.40)

failed_nets = []
priority_first = [
    "USB_DP_RAW", "USB_DM_RAW", "USB_CC1", "USB_CC2", "VBUS",
    "BB_L2", "BB_FB", "CHG_TS", "VSYS",
    "EPD_RESE", "EPD_GDR", "EPD_SW", "EPD_CP_N",
    "EPD_PREVGH", "EPD_PREVGL", "EPD_VSH1", "EPD_VSH2", "EPD_VSL", "EPD_VCOM", "EPD_VDD18",
    "I2C_SCL", "I2C_SDA", "ACC_INT1", "RTC_INT", "+BATT", "BAT_ADC",
]
ordered_nets = [n for n in priority_first if n in NET_NAMES] + [n for n in NET_NAMES if n not in priority_first and n not in ("GND", "+3V3", "CHG_ISET", "CHG_VSET", "BB_L1")]
for nname in ordered_nets:
    pads = [p for p in net_pads[nname] if not (nname == "+BATT" and p[3] == "U2")]
    if nname == "VBUS":
        pads = [p for p in pads if p[3] != "J1"]
    if len(pads) < 2:
        continue
    nid = net_id_map[nname]
    FINE_PITCH_NETS = {"CHG_ISET", "CHG_VSET", "CHG_TS", "BB_FB", "USB_DP_RAW", "USB_DM_RAW", "USB_CC1", "USB_CC2", "EPD_GDR", "EPD_RESE", "EPD_CP_N", "EPD_PREVGH", "EPD_PREVGL", "EPD_VSH1", "EPD_VSH2", "EPD_VSL", "EPD_VCOM", "EPD_VDD18", "EPD_SCK", "EPD_MOSI", "EPD_CS", "EPD_DC", "EPD_RST", "EPD_BUSY", "I2C_SDA", "I2C_SCL"}
    w = 0.20 if nname in ("+BATT", "VSYS", "VBUS", "+3V3_EPD", "BB_L1", "BB_L2", "EPD_SW") else (0.15 if nname in FINE_PITCH_NETS else 0.20)
    r_mark = 0.37 if w >= 0.20 else 0.34
    connected = [pads[0]]
    remaining = list(pads[1:])
    while remaining:
        best = min(
            ((math.hypot(a[0] - b[0], a[1] - b[1]), a, b) for a in connected for b in remaining),
            key=lambda t: t[0]
        )
        _, a, b = best
        remaining.remove(b)
        connected.append(b)
        path = astar((a[0], a[1]), (b[0], b[1]), a[2], b[2], nid)
        if not path:
            failed_nets.append((nname, a[3], b[3]))
            continue
        prev_pt = (a[0], a[1])
        prev_L = a[2]
        for idx, (L, gx, gy) in enumerate(path):
            xy = g_to_xy(gx, gy)
            if L != prev_L:
                add_track(prev_pt, xy, nname, pcbnew.F_Cu if prev_L == 0 else pcbnew.B_Cu, width=w)
                mark_seg(prev_pt, xy, prev_L, nid, r=r_mark)
                add_via(xy[0], xy[1], nname)
                prev_pt = xy
                prev_L = L
            else:
                if idx == len(path) - 1:
                    add_track(prev_pt, xy, nname, pcbnew.F_Cu if L == 0 else pcbnew.B_Cu, width=w)
                    mark_seg(prev_pt, xy, L, nid, r=r_mark)
                    prev_pt = xy
                else:
                    nxt = path[idx + 1]
                    if nxt[0] != L or (idx > 0 and (gx - path[idx - 1][1], gy - path[idx - 1][2]) != (nxt[1] - gx, nxt[2] - gy)):
                        add_track(prev_pt, xy, nname, pcbnew.F_Cu if L == 0 else pcbnew.B_Cu, width=w)
                        mark_seg(prev_pt, xy, L, nid, r=r_mark)
                        prev_pt = xy
        add_track(prev_pt, (b[0], b[1]), nname, pcbnew.F_Cu if b[2] == 0 else pcbnew.B_Cu, width=w)
        mark_seg(prev_pt, (b[0], b[1]), b[2], nid, r=r_mark)


# Plane fanout vias for GND (In1.Cu) and +3V3 (In2.Cu)
def seg_clear(p1, p2, L, nid):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    steps = max(2, int(dist / 0.10))
    for i in range(1, steps + 1):
        t = i / steps
        x = p1[0] + t * (p2[0] - p1[0])
        y = p1[1] + t * (p2[1] - p1[1])
        if 77.6 <= x <= 122.4 and y <= 82.6:
            return False
        gx, gy = xy_to_g(x, y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < NX and 0 <= ny < NY:
                    if obs[L][nx][ny] not in (0, nid):
                        return False
    return True

def find_free_via(px, py, L, nid, allow_zero=False):
    for rad in ((0.0,) if allow_zero else ()) + (0.65, 0.85, 1.10, 1.40, 1.75, 2.15, 2.60, 3.15, 3.80, 4.50, 5.20):
        for k in range(20):
            ang = 2 * math.pi * k / 20
            vx, vy = px + rad * math.cos(ang), py + rad * math.sin(ang)
            if not (XMIN + 0.9 <= vx <= XMAX - 0.9 and YMIN + 0.9 <= vy <= YMAX - 0.9):
                continue
            if 77.6 <= vx <= 122.4 and vy <= 82.6:
                continue
            if any(math.hypot(vx - hx, vy - hy) < MH_KEEPOUT_R + 0.35 for hx, hy in MH_COORDS):
                continue
            if inside_passive_pad(vx, vy):
                continue
            gx, gy = xy_to_g(vx, vy)
            ok = True
            for ddx in (-3, -2, -1, 0, 1, 2, 3):
                for ddy in (-3, -2, -1, 0, 1, 2, 3):
                    nx, ny = gx + ddx, gy + ddy
                    if 0 <= nx < NX and 0 <= ny < NY:
                        if obs[0][nx][ny] not in (0, nid) or obs[1][nx][ny] not in (0, nid):
                            ok = False
                            break
                if not ok: break
            if ok and all(math.hypot(vx - ex, vy - ey) >= 0.78 for ex, ey, _ in placed_vias):
                if seg_clear((px, py), (vx, vy), L, nid):
                    return (vx, vy)
    return None

# Mesh U1 thermal GND pads (36..53) on F.Cu so they form one solid thermal pad connected to In1.Cu GND
u1_tpads = [(px, py) for (px, py, L, ref, pnum, _pth) in net_pads["GND"] if ref == "U1" and pnum.isdigit() and int(pnum) >= 36]
# Connect U1 thermal pads only to immediate sorted neighbors in each row and column (zero overlapping segments)
u1_rows = {}
u1_cols = {}
for px, py in u1_tpads:
    u1_rows.setdefault(int(round(py / 0.2)), []).append((px, py))
    u1_cols.setdefault(int(round(px / 0.2)), []).append((px, py))
for pts_list in u1_rows.values():
    pts_list.sort()
    for a, b in zip(pts_list, pts_list[1:]):
        if abs(b[0] - a[0]) < 2.15:
            add_track(a, b, "GND", pcbnew.F_Cu, width=0.25)
for pts_list in u1_cols.values():
    pts_list.sort(key=lambda t: t[1])
    for a, b in zip(pts_list, pts_list[1:]):
        if abs(b[1] - a[1]) < 2.15:
            add_track(a, b, "GND", pcbnew.F_Cu, width=0.25)

for plane_net in ("GND", "+3V3"):
    nid = net_id_map[plane_net]
    vias_for_net = []
    unrouted_plane = []
    if plane_net == "GND" and u1_tpads:
        # Also connect U1 Pad 51 (and any outer thermal pads) to nearest inner thermal pad
        for tp in u1_tpads:
            if not any(0.01 < math.hypot(tp[0] - o[0], tp[1] - o[1]) < 2.2 for o in u1_tpads):
                spot_t = find_free_via(tp[0], tp[1], 0, nid)
                if spot_t:
                    add_track(tp, spot_t, "GND", pcbnew.F_Cu, width=0.20)
                    mark_seg(tp, spot_t, 0, nid, r=0.265)
                    add_via(spot_t[0], spot_t[1], "GND")
                    vias_for_net.append((spot_t[0], spot_t[1], 0))
        # Drop one clean via inside the 3x3 thermal array where B.Cu is free
        for tp in u1_tpads:
            spot_u1 = find_free_via(tp[0], tp[1], 0, nid)
            if spot_u1:
                add_track(tp, spot_u1, "GND", pcbnew.F_Cu, width=0.20)
                mark_seg(tp, spot_u1, 0, nid, r=0.265)
                add_via(spot_u1[0], spot_u1[1], "GND")
                vias_for_net.append((spot_u1[0], spot_u1[1], 0))
                break
    for px, py, L, ref, pnum, is_pth in net_pads[plane_net]:
        if is_pth: continue
        if plane_net == "GND" and ref == "U1" and pnum.isdigit() and int(pnum) >= 36:
            continue
        if plane_net == "+3V3" and ref == "U3" and pnum == "6":
            continue
        if plane_net == "GND" and ((ref == "U6" and pnum in ("4", "8", "9")) or (ref == "U4" and pnum in ("2", "3")) or (ref in ("C17", "C18", "C21", "C22") and pnum == "2")):
            continue
        spot = find_free_via(px, py, L, nid, allow_zero=(ref.startswith("U") and ref != "U1")) if ref != "J1" else ((94.4, 116.8) if px < 100 else (105.6, 116.8))
        if spot:
            vx, vy = spot
            lyr = pcbnew.F_Cu if L == 0 else pcbnew.B_Cu
            if math.hypot(vx - px, vy - py) > 0.02:
                add_track((px, py), (vx, vy), plane_net, lyr, width=0.20)
                mark_seg((px, py), (vx, vy), L, nid, r=0.265)
            add_via(vx, vy, plane_net)
            vias_for_net.append((vx, vy, L))
        else:
            unrouted_plane.append((px, py, L, ref, pnum))
    # Route any remaining plane pads to the nearest already-placed via of the same net using A*
    for px, py, L, ref, pnum in unrouted_plane:
        if not vias_for_net:
            continue
        vias_sorted = sorted(vias_for_net, key=lambda v: math.hypot(v[0] - px, v[1] - py))[:12]
        routed = False
        for vx, vy, vL in vias_sorted:
            path = astar((px, py), (vx, vy), L, 0, nid)
            if path:
                prev_pt, prev_L = (px, py), L
                for idx, (cL, gx, gy) in enumerate(path):
                    xy = g_to_xy(gx, gy)
                    if cL != prev_L:
                        add_track(prev_pt, xy, plane_net, pcbnew.F_Cu if prev_L == 0 else pcbnew.B_Cu, width=0.20)
                        mark_seg(prev_pt, xy, prev_L, nid, r=0.265)
                        add_via(xy[0], xy[1], plane_net)
                        prev_pt, prev_L = xy, cL
                    elif idx == len(path) - 1 or path[idx+1][0] != cL or (idx > 0 and (gx-path[idx-1][1], gy-path[idx-1][2]) != (path[idx+1][1]-gx, path[idx+1][2]-gy)):
                        add_track(prev_pt, xy, plane_net, pcbnew.F_Cu if cL == 0 else pcbnew.B_Cu, width=0.20)
                        mark_seg(prev_pt, xy, cL, nid, r=0.265)
                        prev_pt = xy
                add_track(prev_pt, (vx, vy), plane_net, pcbnew.F_Cu, width=0.20)
                mark_seg(prev_pt, (vx, vy), 0, nid, r=0.265)
                routed = True
                break


# Clean local tie bridges for remaining 3 pad pairs
# (a) J1 VBUS left<->right tie via B.Cu under J1 body (Y=116.8, completely clear of F.Cu USB signals)
vbus_j1 = [(px, py) for (px, py, L, ref, pnum, _pth) in net_pads["VBUS"] if ref == "J1"]
if len(vbus_j1) >= 2:
    vbus_j1.sort(key=lambda t: t[0])
    pL, pR = vbus_j1[0], vbus_j1[-1]
    vL, vR = (98.6, 117.0), (101.4, 117.0)
    add_track(pL, (pL[0], 115.35), "VBUS", pcbnew.F_Cu, width=0.20)
    add_track((pL[0], 115.35), vL, "VBUS", pcbnew.F_Cu, width=0.20)
    add_track(pR, (pR[0], 115.35), "VBUS", pcbnew.F_Cu, width=0.20)
    add_track((pR[0], 115.35), vR, "VBUS", pcbnew.F_Cu, width=0.20)
    for vx, vy in (vL, vR):
        vv = pcbnew.PCB_VIA(board)
        vv.SetPosition(pt(vx, vy))
        vv.SetWidth(pcbnew.F_Cu, mm(0.50))
        vv.SetDrill(mm(0.30))
        vv.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        vv.SetNet(nets["VBUS"])
        board.Add(vv)
    add_track(vL, vR, "VBUS", pcbnew.B_Cu, width=0.25)



# (b) U2 thermal GND via at EP center (82.5, 92.0) + U3 thermal GND via at EP center (78.5, 105.0)
# U3 EP (0.84 x 2.4 mm) takes three 0.5/0.3 mm GND vias in a column; TI gives no via count, 3x3/5 cannot fit the 0.84 mm width
for vx, vy in ((82.5, 92.0), (78.5, 105.0), (78.5, 104.25), (78.5, 105.75)):
    v_ep = pcbnew.PCB_VIA(board)
    v_ep.SetPosition(pt(vx, vy))
    v_ep.SetWidth(pcbnew.F_Cu, mm(0.50))
    v_ep.SetDrill(mm(0.30))
    v_ep.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v_ep.SetNet(nets["GND"])
    board.Add(v_ep)

# (c) U1 Pad 1 GND (96.0, 82.3) -> GND via at (94.1, 83.2), and U1 Pad 51 GND (105.95, 92.15) -> nearest thermal GND pad (101.975, 89.2)

add_track((96.0, 82.3), (94.1, 83.2), "GND", pcbnew.F_Cu, width=0.20)
spot_p51 = find_free_via(105.95, 92.15, 0, net_id_map["GND"], allow_zero=True)
if spot_p51:
    add_track((105.95, 92.15), spot_p51, "GND", pcbnew.F_Cu, width=0.20)
    add_via(spot_p51[0], spot_p51[1], "GND")


def cleanup_duplicate_and_overlapping_tracks(brd):
    tracks = [t for t in brd.GetTracks() if t.GetClass() == "PCB_TRACK"]
    seen = set()
    to_remove = []
    for t in tracks:
        s, e = t.GetStart(), t.GetEnd()
        p1 = (round(pcbnew.ToMM(s.x), 3), round(pcbnew.ToMM(s.y), 3))
        p2 = (round(pcbnew.ToMM(e.x), 3), round(pcbnew.ToMM(e.y), 3))
        if p1 == p2:
            to_remove.append(t)
            continue
        key = (t.GetLayer(), t.GetNetname(), min(p1, p2), max(p1, p2))
        if key in seen:
            to_remove.append(t)
        else:
            seen.add(key)
    for t in to_remove:
        brd.Remove(t)

    tracks = [t for t in brd.GetTracks() if t.GetClass() == "PCB_TRACK"]
    by_ln = {}
    for t in tracks:
        by_ln.setdefault((t.GetLayer(), t.GetNetname()), []).append(t)
    removed_ov = 0
    for (lyr, netname), tlist in by_ln.items():
        tlist.sort(key=lambda tr: tr.GetLength(), reverse=True)
        kept = []
        for t in tlist:
            sx, sy = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            ex, ey = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            L = math.hypot(ex - sx, ey - sy)
            if L < 0.005:
                brd.Remove(t)
                removed_ov += 1
                continue
            ux, uy = (ex - sx) / L, (ey - sy) / L
            drop = False
            for k in kept:
                ksx, ksy = pcbnew.ToMM(k.GetStart().x), pcbnew.ToMM(k.GetStart().y)
                kex, key_ = pcbnew.ToMM(k.GetEnd().x), pcbnew.ToMM(k.GetEnd().y)
                kL = math.hypot(kex - ksx, key_ - ksy)
                kux, kuy = (kex - ksx) / kL, (key_ - ksy) / kL
                if abs(ux * kux + uy * kuy) < 0.998:
                    continue
                d1 = abs((sx - ksx) * (-kuy) + (sy - ksy) * kux)
                d2 = abs((ex - ksx) * (-kuy) + (ey - ksy) * kux)
                if max(d1, d2) > 0.05:
                    continue
                t1 = (sx - ksx) * kux + (sy - ksy) * kuy
                t2 = (ex - ksx) * kux + (ey - ksy) * kuy
                if min(t1, t2) >= -0.02 and max(t1, t2) <= kL + 0.02:
                    drop = True
                    break
            if drop:
                brd.Remove(t)
                removed_ov += 1
            else:
                kept.append(t)

    # (c) Remove tiny dangling stub segments (<= 0.80 mm) left by grid snapping or overlap dedup
    removed_stubs = 0
    for _pass in range(8):
        tracks = [t for t in brd.GetTracks() if t.GetClass() == "PCB_TRACK"]
        vias = [t for t in brd.GetTracks() if t.GetClass() == "PCB_VIA"]
        pads = [p for fp in brd.GetFootprints() for p in fp.Pads()]
        def pt_connected(px, py, lyr, netname, skip_t):
            for p in pads:
                if p.GetNetname() == netname and p.IsOnLayer(lyr) and math.hypot(pcbnew.ToMM(p.GetPosition().x) - px, pcbnew.ToMM(p.GetPosition().y) - py) < 0.05:
                    return True
            for v in vias:
                if v.GetNetname() == netname and math.hypot(pcbnew.ToMM(v.GetPosition().x) - px, pcbnew.ToMM(v.GetPosition().y) - py) < 0.15:
                    return True
            for o in tracks:
                if o is skip_t or o.GetLayer() != lyr or o.GetNetname() != netname:
                    continue
                ox1, oy1 = pcbnew.ToMM(o.GetStart().x), pcbnew.ToMM(o.GetStart().y)
                ox2, oy2 = pcbnew.ToMM(o.GetEnd().x), pcbnew.ToMM(o.GetEnd().y)
                if math.hypot(ox1 - px, oy1 - py) < 0.005 or math.hypot(ox2 - px, oy2 - py) < 0.005:
                    return True
                # Check point strictly inside segment (not just touching at 0.005)
                dx, dy = ox2 - ox1, oy2 - oy1
                l2 = dx * dx + dy * dy
                if l2 > 1e-9:
                    u = ((px - ox1) * dx + (py - oy1) * dy) / l2
                    if 0.01 < u < 0.99 and math.hypot(ox1 + u * dx - px, oy1 + u * dy - py) < 0.005:
                        return True
            return False
        to_drop = []
        for t in tracks:
            if pcbnew.ToMM(t.GetLength()) > 0.80:
                continue
            sx, sy = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            ex, ey = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            if not pt_connected(sx, sy, t.GetLayer(), t.GetNetname(), t) or not pt_connected(ex, ey, t.GetLayer(), t.GetNetname(), t):
                to_drop.append(t)
        if not to_drop:
            break
        for t in to_drop:
            brd.Remove(t)
            removed_stubs += 1

    # (d) Split any track at an interior T-junction so KiCad DRC sees clean vertex-to-vertex junctions (0 track_dangling)
    tracks = [t for t in brd.GetTracks() if t.GetClass() == "PCB_TRACK"]
    by_ln = {}
    for t in tracks:
        by_ln.setdefault((t.GetLayer(), t.GetNetname()), []).append(t)
    splits = 0
    for (lyr, netname), tlist in by_ln.items():
        pts = set()
        for t in tlist:
            pts.add((round(pcbnew.ToMM(t.GetStart().x), 4), round(pcbnew.ToMM(t.GetStart().y), 4)))
            pts.add((round(pcbnew.ToMM(t.GetEnd().x), 4), round(pcbnew.ToMM(t.GetEnd().y), 4)))
        for t in list(tlist):
            sx, sy = pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)
            ex, ey = pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)
            dx, dy = ex - sx, ey - sy
            l2 = dx * dx + dy * dy
            if l2 < 1e-6: continue
            mids = []
            for px, py in pts:
                u = ((px - sx) * dx + (py - sy) * dy) / l2
                if 0.01 < u < 0.99 and math.hypot(sx + u * dx - px, sy + u * dy - py) < 0.005:
                    mids.append((u, px, py))
            if mids:
                mids.sort()
                dedup_mids = []
                for u_val, px, py in mids:
                    if not dedup_mids or math.hypot(px - dedup_mids[-1][0], py - dedup_mids[-1][1]) >= 0.006:
                        dedup_mids.append((px, py))
                w_mm = pcbnew.ToMM(t.GetWidth())
                brd.Remove(t)
                chain = [(sx, sy)] + dedup_mids + [(ex, ey)]
                for a, b_pt in zip(chain, chain[1:]):
                    add_track(a, b_pt, netname, lyr, width=w_mm)
                splits += len(mids)
    # Final exact-duplicate pass after T-junction splits
    seen2 = set()
    dup2 = []
    for t in [t for t in brd.GetTracks() if t.GetClass() == "PCB_TRACK"]:
        p1 = (round(pcbnew.ToMM(t.GetStart().x), 3), round(pcbnew.ToMM(t.GetStart().y), 3))
        p2 = (round(pcbnew.ToMM(t.GetEnd().x), 3), round(pcbnew.ToMM(t.GetEnd().y), 3))
        key = (t.GetLayer(), t.GetNetname(), min(p1, p2), max(p1, p2))
        if p1 == p2 or key in seen2:
            dup2.append(t)
        else:
            seen2.add(key)
    for t in dup2:
        brd.Remove(t)
    print(f"Track cleanup: removed {len(to_remove) + len(dup2)} exact duplicates, {removed_ov} contained collinear overlaps, {removed_stubs} tiny stubs, {splits} T-junction splits")

cleanup_duplicate_and_overlapping_tracks(board)

filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
board.Save(str(PCB_PATH))
print(f"Saved 4-layer PCB {PCB_PATH} (failed routes: {len(failed_nets)}: {failed_nets})")
