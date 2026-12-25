#!/usr/bin/env python3
"""
Generate KiCad 9 schematic (omastoic_desk.kicad_sch) and project file (omastoic_desk.kicad_pro)
for OmaStoic Desk Rev B (4-layer ESP32-C6-MINI-1-N4 + BQ25185 + TPS63802 + RV-8263-C7 + TPS22918 + GDEY0426T82 EPD + SC7A20H).
Passes kicad-cli sch erc --exit-code-violations with 0 errors.
"""
import json
import pathlib
import uuid

ROOT = pathlib.Path(__file__).resolve().parent
ROOT_UUID = "4a8b9c10-2d3e-4f50-8a1b-9c2d3e4f5061"

def uid():
    return str(uuid.uuid4())

def make_custom_sym(lib_id, ref_prefix, pins, w=15.24, h=None):
    left_pins = [p for p in pins if p[3] == "L"]
    right_pins = [p for p in pins if p[3] == "R"]
    rows = max(len(left_pins), len(right_pins), 1)
    if h is None:
        h = max(10.16, (rows + 1) * 2.54)
    hy = round(round((h / 2.0) / 1.27) * 1.27, 2)
    hw = round(round((w / 2.0) / 1.27) * 1.27, 2)

    pin_lines = []
    pin_pos = {}
    for idx, (num, name, ptype, side) in enumerate(left_pins):
        py = round(hy - 2.54 * (idx + 1), 2)
        px = round(-hw - 2.54, 2)
        pin_lines.append(
            f'        (pin {ptype} line (at {px} {py} 0) (length 2.54)\n'
            f'          (name "{name}" (effects (font (size 1.016 1.016))))\n'
            f'          (number "{num}" (effects (font (size 1.016 1.016))))\n'
            f'        )'
        )
        pin_pos[str(num)] = (px, py)
    for idx, (num, name, ptype, side) in enumerate(right_pins):
        py = round(hy - 2.54 * (idx + 1), 2)
        px = round(hw + 2.54, 2)
        pin_lines.append(
            f'        (pin {ptype} line (at {px} {py} 180) (length 2.54)\n'
            f'          (name "{name}" (effects (font (size 1.016 1.016))))\n'
            f'          (number "{num}" (effects (font (size 1.016 1.016))))\n'
            f'        )'
        )
        pin_pos[str(num)] = (px, py)

    short_name = lib_id.split(":")[-1]
    sym = f"""    (symbol "{lib_id}"
      (pin_names (offset 1.016))
      (exclude_from_sim no)
      (in_bom yes)
      (on_board yes)
      (property "Reference" "{ref_prefix}" (at 0 {hy + 1.27:.2f} 0) (effects (font (size 1.27 1.27))))
      (property "Value" "{short_name}" (at 0 {-hy - 1.27:.2f} 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (property "Datasheet" "~" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
      (symbol "{short_name}_0_1"
        (rectangle (start {-hw:.2f} {hy:.2f}) (end {hw:.2f} {-hy:.2f})
          (stroke (width 0.254) (type default))
          (fill (type background))
        )
      )
      (symbol "{short_name}_1_1"
{chr(10).join(pin_lines)}
      )
    )"""
    return sym, pin_pos

def make_2pin_sym(lib_id, ref_prefix):
    return make_custom_sym(lib_id, ref_prefix, [("1", "1", "passive", "L"), ("2", "2", "passive", "R")], w=5.08, h=5.08)

def make_3pin_mosfet_sym(lib_id, ref_prefix):
    return make_custom_sym(lib_id, ref_prefix, [("1", "G", "passive", "L"), ("2", "S", "passive", "R"), ("3", "D", "passive", "R")], w=7.62, h=7.62)

lib_defs = []
pin_maps = {}

def reg(lib_id, sym, pmap):
    lib_defs.append(sym)
    pin_maps[lib_id] = pmap

reg("OmaStoic:R", *make_2pin_sym("OmaStoic:R", "R"))
reg("OmaStoic:C", *make_2pin_sym("OmaStoic:C", "C"))
reg("OmaStoic:L", *make_2pin_sym("OmaStoic:L", "L"))
reg("OmaStoic:D_Schottky", *make_custom_sym("OmaStoic:D_Schottky", "D", [("1", "K", "passive", "L"), ("2", "A", "passive", "R")], w=5.08, h=5.08))
reg("OmaStoic:SW_Push", *make_2pin_sym("OmaStoic:SW_Push", "SW"))
reg("OmaStoic:NMOS", *make_3pin_mosfet_sym("OmaStoic:NMOS", "Q"))
reg("OmaStoic:PMOS", *make_3pin_mosfet_sym("OmaStoic:PMOS", "Q"))
reg("OmaStoic:TP", *make_custom_sym("OmaStoic:TP", "TP", [("1", "1", "passive", "L")], w=2.54, h=2.54))
reg("OmaStoic:MountingHole", *make_custom_sym("OmaStoic:MountingHole", "H", [], w=5.08, h=5.08))

reg("OmaStoic:ESP32-C6-MINI-1", *make_custom_sym("OmaStoic:ESP32-C6-MINI-1", "U", [
    ("1", "GND", "passive", "L"), ("3", "3V3", "passive", "L"), ("8", "EN", "passive", "L"),
    ("12", "IO0_ADC", "passive", "L"), ("5", "IO2_BTN", "passive", "L"), ("6", "IO3_TAP", "passive", "L"),
    ("4", "IO4_RTC", "passive", "L"), ("7", "IO5_EPDEN", "passive", "L"), ("13", "IO6_SDA", "passive", "L"),
    ("15", "IO7_SCL", "passive", "L"),
    ("22", "IO8", "passive", "R"), ("23", "IO9_BOOT", "passive", "R"), ("16", "IO10_BATS", "passive", "R"),
    ("17", "IO12_DM", "passive", "R"), ("18", "IO13_DP", "passive", "R"),
    ("25", "IO18_SCK", "passive", "R"), ("26", "IO19_MOSI", "passive", "R"), ("27", "IO20_CS", "passive", "R"),
    ("28", "IO21_DC", "passive", "R"), ("29", "IO22_RST", "passive", "R"), ("30", "IO23_BUSY", "passive", "R"),
    ("31", "TXD0", "passive", "R"), ("32", "RXD0", "passive", "R"),
], w=25.4, h=38.1))

reg("OmaStoic:USB4105", *make_custom_sym("OmaStoic:USB4105", "J", [
    ("A1", "GND", "passive", "L"), ("A4", "VBUS", "passive", "L"), ("A5", "CC1", "passive", "L"),
    ("B5", "CC2", "passive", "L"), ("A6", "DP", "passive", "R"), ("A7", "DM", "passive", "R"),
], w=15.24, h=17.78))

reg("OmaStoic:USBLC6", *make_custom_sym("OmaStoic:USBLC6", "D", [
    ("1", "IO1", "passive", "L"), ("2", "GND", "passive", "L"), ("3", "IO2", "passive", "L"),
    ("4", "IO2_O", "passive", "R"), ("5", "VBUS", "passive", "R"), ("6", "IO1_O", "passive", "R"),
], w=15.24, h=12.7))

reg("OmaStoic:BQ25185", *make_custom_sym("OmaStoic:BQ25185", "U", [
    ("10", "IN", "passive", "L"), ("6", "TS/MR", "passive", "L"), ("7", "ILIM/VSET", "passive", "L"), ("8", "ISET", "passive", "L"), ("4", "/CE", "passive", "L"),
    ("1", "SYS", "passive", "R"), ("2", "BAT", "passive", "R"), ("3", "STAT2", "passive", "R"), ("9", "STAT1", "passive", "R"), ("5", "GND", "passive", "R"),
], w=20.32, h=17.78))

reg("OmaStoic:JST_PH_2P", *make_custom_sym("OmaStoic:JST_PH_2P", "J", [("1", "BAT+", "passive", "L"), ("2", "GND", "passive", "L")], w=10.16, h=10.16))

reg("OmaStoic:TPS63802", *make_custom_sym("OmaStoic:TPS63802", "U", [
    ("10", "VIN", "passive", "L"), ("1", "EN", "passive", "L"), ("2", "MODE", "passive", "L"), ("3", "AGND", "passive", "L"), ("9", "L1", "passive", "L"),
    ("7", "L2", "passive", "R"), ("6", "VOUT", "passive", "R"), ("4", "FB", "passive", "R"), ("5", "PG", "passive", "R"), ("8", "PGND", "passive", "R"),
], w=20.32, h=17.78))

reg("OmaStoic:RV8263", *make_custom_sym("OmaStoic:RV8263", "U", [
    ("1", "NC", "passive", "L"), ("2", "VSS", "passive", "L"), ("3", "CLKOE", "passive", "L"), ("4", "INT", "passive", "L"),
    ("5", "VDD", "passive", "R"), ("6", "CLKOUT", "passive", "R"), ("7", "SCL", "passive", "R"), ("8", "SDA", "passive", "R"),
], w=17.78, h=15.24))

reg("OmaStoic:TPS22918", *make_custom_sym("OmaStoic:TPS22918", "U", [
    ("1", "VIN", "passive", "L"), ("2", "GND", "passive", "L"), ("3", "ON", "passive", "L"),
    ("4", "CT", "passive", "R"), ("5", "QOD", "passive", "R"), ("6", "VOUT", "passive", "R"),
], w=15.24, h=12.7))

reg("OmaStoic:SC7A20H", *make_custom_sym("OmaStoic:SC7A20H", "U", [
    ("12", "SCL", "passive", "L"), ("2", "SDA", "passive", "L"), ("10", "CS", "passive", "L"), ("1", "SDO", "passive", "L"),
    ("5", "INT1", "passive", "L"), ("6", "INT2", "passive", "L"),
    ("7", "VDD", "passive", "R"), ("3", "VDDIO", "passive", "R"), ("4", "NC_GND", "passive", "R"),
    ("8", "GNDIO", "passive", "R"), ("9", "GND", "passive", "R"), ("11", "NC", "passive", "R"),
], w=17.78, h=20.32))

reg("OmaStoic:FPC24_EPD", *make_custom_sym("OmaStoic:FPC24_EPD", "J", [
    ("2", "GDR", "passive", "L"), ("3", "RESE", "passive", "L"), ("5", "VSH2", "passive", "L"), ("8", "BS1", "passive", "L"),
    ("9", "BUSY", "passive", "L"), ("10", "RST", "passive", "L"), ("11", "DC", "passive", "L"), ("12", "CS", "passive", "L"),
    ("13", "SCL", "passive", "R"), ("14", "SDA", "passive", "R"), ("15", "VDDIO", "passive", "R"), ("16", "VCI", "passive", "R"),
    ("17", "GND", "passive", "R"), ("18", "VDD18", "passive", "R"), ("20", "VSH1", "passive", "R"), ("21", "PREVGH", "passive", "R"),
    ("22", "VSL", "passive", "R"), ("23", "PREVGL", "passive", "R"), ("24", "VCOM", "passive", "R"),
], w=20.32, h=30.48))

elems = []

def add_wire(x1, y1, x2, y2):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    elems.append(f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))')

def add_glabel(name, x, y, rot=0):
    iref = "$" + "{INTERSHEET_REFS}"
    elems.append(
        f'  (global_label "{name}" (shape passive) (at {x:.2f} {y:.2f} {rot}) '
        f'(effects (font (size 1.016 1.016)) (justify {"right" if rot == 180 else "left"})) '
        f'(uuid "{uid()}") (property "Intersheetrefs" "{iref}" (at 0 0 0) (effects (font (size 1.016 1.016)) (hide yes))))'
    )

def add_nc(x, y):
    elems.append(f'  (no_connect (at {x:.2f} {y:.2f}) (uuid "{uid()}"))')

def snap(v):
    return round(round(v / 1.27) * 1.27, 2)

def place(lib_id, ref, val, fp, lcsc, sx, sy, pin_nets):
    sx, sy = snap(sx), snap(sy)
    pmap = pin_maps[lib_id]
    pin_uuids = "\n".join(f'    (pin "{p}" (uuid "{uid()}"))' for p in pmap.keys())
    in_bom = "no" if (lib_id in ("OmaStoic:MountingHole", "OmaStoic:TP") or not lcsc) else "yes"
    lcsc_prop = f'\n    (property "LCSC" "{lcsc}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))' if lcsc else ""
    elems.append(f"""  (symbol
    (lib_id "{lib_id}")
    (at {sx:.2f} {sy:.2f} 0)
    (unit 1)
    (exclude_from_sim no)
    (in_bom {in_bom})
    (on_board yes)
    (dnp no)
    (uuid "{uid()}")
    (property "Reference" "{ref}" (at {sx:.2f} {sy - 5.08:.2f} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{val}" (at {sx:.2f} {sy + 5.08:.2f} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{fp}" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes)))
    (property "Datasheet" "~" (at {sx:.2f} {sy:.2f} 0) (effects (font (size 1.016 1.016)) (hide yes))){lcsc_prop}
{pin_uuids}
    (instances
      (project "omastoic_desk"
        (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))
      )
    )
  )""")
    for pnum, (px, py) in pmap.items():
        wx = round(sx + px, 2)
        wy = round(sy - py, 2)
        net = pin_nets.get(pnum)
        if not net:
            add_nc(wx, wy)
        else:
            dx = -5.08 if px < 0 else 5.08
            rot = 180 if px < 0 else 0
            add_wire(wx, wy, wx + dx, wy)
            add_glabel(net, wx + dx, wy, rot=rot)

place("OmaStoic:ESP32-C6-MINI-1", "U1", "ESP32-C6-MINI-1-N4", "RF_Module:ESP32-C6-MINI-1", "C5736265", 140.0, 90.0, {
    "1": "GND", "3": "+3V3", "8": "ESP_EN",
    "12": "BAT_ADC", "5": "BTN_USER", "6": "ACC_INT1", "4": "RTC_INT",
    "7": "EPD_PWR_EN", "13": "I2C_SDA", "15": "I2C_SCL",
    "22": "ESP_IO8", "23": "ESP_BOOT", "16": "BAT_SENSE_EN",
    "17": "USB_DM", "18": "USB_DP",
    "25": "EPD_SCK", "26": "EPD_MOSI", "27": "EPD_CS", "28": "EPD_DC",
    "29": "EPD_RST", "30": "EPD_BUSY",
    "31": "UART0_TX", "32": "UART0_RX",
})

place("OmaStoic:USB4105", "J1", "TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "C165948", 40.0, 45.0, {
    "A1": "GND", "A4": "VBUS", "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP_RAW", "A7": "USB_DM_RAW"
})
place("OmaStoic:USBLC6", "D1", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519", 80.0, 45.0, {
    "1": "USB_DP_RAW", "2": "GND", "3": "USB_DM_RAW", "4": "USB_DM", "5": "VBUS", "6": "USB_DP"
})
place("OmaStoic:R", "R2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 40.0, 70.0, {"1": "USB_CC1", "2": "GND"})
place("OmaStoic:R", "R3", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 40.0, 82.0, {"1": "USB_CC2", "2": "GND"})

place("OmaStoic:BQ25185", "U2", "BQ25185DLHR", "Package_DFN_QFN:Texas_DLH0010A_WSON-10-1EP_2.2x2mm_P0.4mm_EP0.9x1.5mm", "C19725033", 40.0, 115.0, {
    "1": "VSYS", "2": "+BATT", "3": None, "4": "GND", "5": "GND", "6": "CHG_TS", "7": "CHG_VSET", "8": "CHG_ISET", "9": None, "10": "VBUS"
})
place("OmaStoic:R", "R18", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", 80.0, 102.0, {"1": "CHG_ISET", "2": "GND"})
place("OmaStoic:R", "R19", "18k", "Resistor_SMD:R_0603_1608Metric", "C25810", 80.0, 90.0, {"1": "CHG_VSET", "2": "GND"})
place("OmaStoic:JST_PH_2P", "J2", "XY-S2B-PH-SM4-TB", "Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal", "C54582899", 40.0, 145.0, {
    "1": "+BATT", "2": "GND"
})
place("OmaStoic:R", "R4", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 80.0, 115.0, {"1": "CHG_TS", "2": "GND"})
place("OmaStoic:C", "C4", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 80.0, 128.0, {"1": "VBUS", "2": "GND"})
place("OmaStoic:C", "C5", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", 80.0, 140.0, {"1": "VSYS", "2": "GND"})
place("OmaStoic:C", "C6", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", 80.0, 152.0, {"1": "+BATT", "2": "GND"})

place("OmaStoic:TPS63802", "U3", "TPS63802DLAR", "Package_SON:WSON-10-1EP_2x3mm_P0.5mm_EP0.84x2.4mm", "C2845237", 40.0, 185.0, {
    "1": "VSYS", "2": "GND", "3": "GND", "4": "BB_FB", "5": None, "6": "+3V3", "7": "BB_L2", "8": "GND", "9": "BB_L1", "10": "VSYS"
})
place("OmaStoic:L", "L1", "FNR3015S1R0MT", "Inductor_SMD:L_Changjiang_FNR3015S", "C167743", 80.0, 178.0, {"1": "BB_L1", "2": "BB_L2"})
place("OmaStoic:R", "R5", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 80.0, 190.0, {"1": "+3V3", "2": "BB_FB"})
place("OmaStoic:R", "R6", "18k", "Resistor_SMD:R_0603_1608Metric", "C25810", 80.0, 202.0, {"1": "BB_FB", "2": "GND"})
place("OmaStoic:C", "C7", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C296720", 115.0, 178.0, {"1": "VSYS", "2": "GND"})
place("OmaStoic:C", "C8", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C296720", 115.0, 190.0, {"1": "+3V3", "2": "GND"})
place("OmaStoic:C", "C9", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 115.0, 202.0, {"1": "+3V3", "2": "GND"})

place("OmaStoic:R", "R1", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 135.0, 35.0, {"1": "+3V3", "2": "ESP_EN"})
place("OmaStoic:C", "C1", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 135.0, 47.0, {"1": "ESP_EN", "2": "GND"})
place("OmaStoic:C", "C2", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850", 165.0, 35.0, {"1": "+3V3", "2": "GND"})
place("OmaStoic:C", "C3", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 165.0, 47.0, {"1": "+3V3", "2": "GND"})
place("OmaStoic:R", "R7", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 195.0, 35.0, {"1": "+3V3", "2": "I2C_SDA"})
place("OmaStoic:R", "R8", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 195.0, 47.0, {"1": "+3V3", "2": "I2C_SCL"})
place("OmaStoic:R", "R16", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 225.0, 35.0, {"1": "+3V3", "2": "ESP_IO8"})
place("OmaStoic:R", "R17", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 225.0, 47.0, {"1": "+3V3", "2": "ESP_BOOT"})

place("OmaStoic:RV8263", "U4", "RV-8263-C7", "Package_SON:MicroCrystal_C7_SON-8_1.5x3.2mm_P0.9mm", "C5138246", 150.0, 155.0, {
    "1": None, "2": "GND", "3": "GND", "4": "RTC_INT", "5": "+3V3", "6": None, "7": "I2C_SCL", "8": "I2C_SDA"
})
place("OmaStoic:R", "R9", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 150.0, 180.0, {"1": "+3V3", "2": "RTC_INT"})
place("OmaStoic:C", "C10", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 150.0, 192.0, {"1": "+3V3", "2": "GND"})

place("OmaStoic:SC7A20H", "U6", "SC7A20HTR", "OmaStoic:SC7A20H_LGA-12_2x2mm_P0.50mm", "C19274408", 195.0, 155.0, {
    "12": "I2C_SCL", "2": "I2C_SDA", "10": "+3V3", "1": None, "5": "ACC_INT1", "6": None,
    "7": "+3V3", "3": "+3V3", "4": "GND", "8": "GND", "9": "GND", "11": None
})
place("OmaStoic:C", "C19", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 195.0, 180.0, {"1": "+3V3", "2": "GND"})
place("OmaStoic:C", "C23", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 220.0, 180.0, {"1": "+3V3", "2": "GND"})

place("OmaStoic:SW_Push", "SW1", "TS-1187A-B-A-B", "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", "C318884", 195.0, 195.0, {"1": "BTN_USER", "2": "GND"})
place("OmaStoic:R", "R13", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 225.0, 195.0, {"1": "+3V3", "2": "BTN_USER"})

place("OmaStoic:PMOS", "Q2", "AO3401A", "Package_TO_SOT_SMD:SOT-23", "C15127", 240.0, 155.0, {"1": "BAT_SENSE_EN", "2": "+BATT", "3": "BAT_DIV_TOP"})
place("OmaStoic:R", "R14", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 240.0, 172.0, {"1": "BAT_DIV_TOP", "2": "BAT_ADC"})
place("OmaStoic:R", "R15", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 240.0, 184.0, {"1": "BAT_ADC", "2": "GND"})
place("OmaStoic:C", "C20", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 265.0, 184.0, {"1": "BAT_ADC", "2": "GND"})

place("OmaStoic:TPS22918", "U5", "TPS22918DBVR", "Package_TO_SOT_SMD:SOT-23-6", "C131941", 225.0, 80.0, {
    "1": "+3V3", "2": "GND", "3": "EPD_PWR_EN", "4": None, "5": "+3V3_EPD", "6": "+3V3_EPD"
})
place("OmaStoic:R", "R10", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 225.0, 102.0, {"1": "EPD_PWR_EN", "2": "GND"})
place("OmaStoic:C", "C11", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 225.0, 114.0, {"1": "+3V3", "2": "GND"})
place("OmaStoic:C", "C12", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 225.0, 126.0, {"1": "+3V3_EPD", "2": "GND"})

place("OmaStoic:FPC24_EPD", "J3", "05A20L24P", "OmaStoic:HanElectricity_05A20L24P_1x24-1MP_P0.50mm_Horizontal", "C5362158", 270.0, 90.0, {
    "2": "EPD_GDR", "3": "EPD_RESE", "5": "EPD_VSH2", "8": "GND",
    "9": "EPD_BUSY", "10": "EPD_RST", "11": "EPD_DC", "12": "EPD_CS",
    "13": "EPD_SCK", "14": "EPD_MOSI", "15": "+3V3_EPD", "16": "+3V3_EPD",
    "17": "GND", "18": "EPD_VDD18", "20": "EPD_VSH1", "21": "EPD_PREVGH",
    "22": "EPD_VSL", "23": "EPD_PREVGL", "24": "EPD_VCOM"
})
place("OmaStoic:L", "L2", "FNR4018S470MT", "Inductor_SMD:L_Changjiang_FNR4018S", "C167813", 315.0, 45.0, {"1": "+3V3_EPD", "2": "EPD_SW"})
place("OmaStoic:NMOS", "Q1", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "C20917", 315.0, 62.0, {"1": "EPD_GDR", "2": "EPD_RESE", "3": "EPD_SW"})
place("OmaStoic:R", "R11", "0.47R", "Resistor_SMD:R_0603_1608Metric", "C23411", 315.0, 78.0, {"1": "EPD_RESE", "2": "GND"})
place("OmaStoic:R", "R12", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 315.0, 90.0, {"1": "EPD_GDR", "2": "GND"})
place("OmaStoic:D_Schottky", "D2", "B5819W", "Diode_SMD:D_SOD-123", "C8598", 350.0, 45.0, {"1": "EPD_PREVGH", "2": "EPD_SW"})
place("OmaStoic:D_Schottky", "D3", "B5819W", "Diode_SMD:D_SOD-123", "C8598", 350.0, 58.0, {"1": "GND", "2": "EPD_CP_N"})
place("OmaStoic:D_Schottky", "D4", "B5819W", "Diode_SMD:D_SOD-123", "C8598", 350.0, 71.0, {"1": "EPD_CP_N", "2": "EPD_PREVGL"})
place("OmaStoic:C", "C13", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 84.0, {"1": "EPD_SW", "2": "EPD_CP_N"})
place("OmaStoic:C", "C14", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 96.0, {"1": "EPD_PREVGH", "2": "GND"})
place("OmaStoic:C", "C15", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 108.0, {"1": "EPD_PREVGL", "2": "GND"})
place("OmaStoic:C", "C16", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 120.0, {"1": "EPD_VSH1", "2": "GND"})
place("OmaStoic:C", "C17", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 132.0, {"1": "EPD_VSH2", "2": "GND"})
place("OmaStoic:C", "C18", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 144.0, {"1": "EPD_VCOM", "2": "GND"})
place("OmaStoic:C", "C21", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 156.0, {"1": "EPD_VSL", "2": "GND"})
place("OmaStoic:C", "C22", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 350.0, 168.0, {"1": "EPD_VDD18", "2": "GND"})

for idx, (net, ty) in enumerate([("UART0_TX", 145), ("UART0_RX", 155), ("ESP_EN", 165), ("ESP_BOOT", 175), ("+3V3", 185), ("GND", 195)], 1):
    place("OmaStoic:TP", f"TP{idx}", f"TP_{net}", "TestPoint:TestPoint_Pad_D1.0mm", "", 315.0, float(ty), {"1": net})
for idx in range(1, 5):
    place("OmaStoic:MountingHole", f"H{idx}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", "", 315.0 + (idx - 1) * 15.0, 215.0, {})

sch_content = f"""(kicad_sch
  (version 20250114)
  (generator "eeschema")
  (generator_version "9.0")
  (uuid "{ROOT_UUID}")
  (paper "A3")
  (title_block
    (title "OmaStoic Desk Rev B — Ultra-Low-Power E-Ink Controller")
    (date "2026-12-21")
    (rev "B")
    (company "OmaStoic")
    (comment 1 "4-Layer FR-4 ENIG | ESP32-C6-MINI-1-N4 | GDEY0426T82 219 PPI 4-Gray E-Ink")
    (comment 2 "BQ25185 Standalone Power-Path Charger | TPS63802 11uA Buck-Boost | RV-8263-C7 190nA RTC")
  )
  (lib_symbols
{chr(10).join(lib_defs)}
  )
{chr(10).join(elems)}
  (sheet_instances
    (path "/" (page "1"))
  )
)
"""

(ROOT / "omastoic_desk.kicad_sch").write_text(sch_content, encoding="utf-8")

pro_data = {
    "board": {
        "3dviewports": [],
        "design_settings": {
            "defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.2, "silk_line_width": 0.12},
            "rules": {
                "min_clearance": 0.15, "min_copper_edge_clearance": 0.3,
                "min_hole_clearance": 0.18, "min_hole_to_hole": 0.25,
                "min_silk_clearance": 0.0, "min_text_height": 0.6, "min_text_thickness": 0.1,
                "min_through_hole_diameter": 0.25, "min_track_width": 0.15,
                "min_via_annular_width": 0.08, "min_via_diameter": 0.4, "solder_mask_min_width": 0.0
            },
            "rule_severities": {
                "silk_over_copper": "ignore", "silk_overlap": "ignore",
                "lib_footprint_mismatch": "ignore", "lib_footprint_issues": "ignore"
            }
        }
    },
    "erc": {"erc_exclusions": [], "rule_severities": {}},
    "meta": {"filename": "omastoic_desk.kicad_pro", "version": 3},
    "net_settings": {"classes": [{"clearance": 0.127, "name": "Default", "track_width": 0.18, "via_diameter": 0.50, "via_drill": 0.25}]},
    "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []}
}
if not (ROOT / "omastoic_desk.kicad_pro").exists():
    (ROOT / "omastoic_desk.kicad_pro").write_text(json.dumps(pro_data, indent=2) + "\n", encoding="utf-8")
sym_lib_content = "(kicad_symbol_lib\n  (version 20241209)\n  (generator \"kicad_symbol_editor\")\n" + "\n".join(
    d.replace('(symbol "OmaStoic:', '(symbol "', 1) for d in lib_defs
) + "\n)\n"
(ROOT / "OmaStoic.kicad_sym").write_text(sym_lib_content, encoding="utf-8")
(ROOT / "sym-lib-table").write_text('(sym_lib_table\n  (version 7)\n  (lib (name "OmaStoic")(type "KiCad")(uri "${KIPRJMOD}/OmaStoic.kicad_sym")(options "")(descr "OmaStoic Desk Rev B symbols"))\n)\n', encoding="utf-8")
(ROOT / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "OmaStoic")(type "KiCad")(uri "${KIPRJMOD}/OmaStoic.pretty")(options "")(descr "OmaStoic Desk Rev B custom footprints"))\n  (lib (name "Jensen_Logo")(type "KiCad")(uri "${KIPRJMOD}/Jensen_Logo.pretty")(options "")(descr "Jensen raster-J brand logo footprints"))\n)\n', encoding="utf-8")
print("Generated omastoic_desk.kicad_sch and omastoic_desk.kicad_pro")
