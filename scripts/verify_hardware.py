#!/usr/bin/env python3
"""
Deterministic hardware verification gate for OmaStoic Desk Rev A (4-layer PCB).
"""
import csv
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
HW = ROOT / "hardware" / "kicad"
BOM_PATH = HW / "fab" / "bom.csv"
CPL_PATH = HW / "fab" / "cpl.csv"
GERBERS_ZIP = HW / "fab" / "gerbers.zip"
SCH_PATH = HW / "omastoic_desk.kicad_sch"
PCB_PATH = HW / "omastoic_desk.kicad_pcb"

BANNED_PARTS = [
    (r"\bAMS1117\b", "AMS1117 high-dropout LDO"),
    (r"\bCH340[A-Z]?\b", "CH340 USB-UART bridge"),
    (r"\bLM7805\b|\b7805\b", "7805 linear regulator"),
    (r"\bLM2596\b", "LM2596 obsolete 150 kHz buck"),
    (r"\bTP4056\b", "TP4056 linear charger (use BQ25185)"),
    (r"\bESP8266\b", "ESP8266 aging MCU"),
    (r"\bATMEGA328P?\b", "ATmega328P"),
    (r"\bDHT11\b|\bDHT22\b", "DHT11/22 sensor"),
    (r"\bHC-05\b|\bHC-06\b", "HC-05/06 BT Classic"),
    (r"\bY5V\b|\bZ5U\b", "Y5V/Z5U ceramic capacitor"),
    (r"TYPE-C-31-M-12|\bC165948\b", "HRO TYPE-C-31-M-12 USB-C (use approved GCT USB4105-GF-A, LCSC C3020560)"),
]

def check_usb_c_identity():
    """BOM, PCB and interfaces.yaml must name the same USB-C MPN, and it must match the GCT USB4105 footprint."""
    errs = []
    bom_mpn = bom_fp = bom_lcsc = None
    with BOM_PATH.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            refs = [r.strip() for r in (row.get("Designator") or "").split(",")]
            if "J1" in refs:
                bom_mpn = (row.get("Comment") or "").strip()
                bom_fp = (row.get("Footprint") or "").strip()
                bom_lcsc = (row.get("LCSC Part #") or "").strip()
    pcb_val = None
    try:
        import pcbnew
        b = pcbnew.LoadBoard(str(PCB_PATH))
        j1 = b.FindFootprintByReference("J1")
        pcb_val = j1.GetValue() if j1 else None
    except ImportError:
        m = re.search(r'\(property "Reference" "J1".*?\(property "Value" "([^"]+)"', PCB_PATH.read_text(encoding="utf-8"), re.S)
        pcb_val = m.group(1) if m else None
    ifc_mpn = ifc_lcsc = None
    in_j1 = False
    for line in (ROOT / "hardware" / "interfaces.yaml").read_text(encoding="utf-8").splitlines():
        if re.match(r"^  \S+:", line):
            in_j1 = line.strip() == "J1:"
            continue
        if in_j1 and line.strip().startswith("mpn:"):
            ifc_mpn = line.split(":", 1)[1].strip()
        if in_j1 and line.strip().startswith("lcsc:"):
            ifc_lcsc = line.split(":", 1)[1].strip()
    if not bom_mpn or bom_mpn != pcb_val or bom_mpn != ifc_mpn:
        errs.append(f"USB-C MPN mismatch: BOM={bom_mpn} PCB={pcb_val} interfaces.yaml={ifc_mpn}")
    if bom_mpn and bom_fp and "USB4105" in bom_fp and not bom_mpn.startswith("USB4105"):
        errs.append(f"USB-C BOM MPN {bom_mpn} does not match footprint {bom_fp}")
    if ifc_lcsc and bom_lcsc and ifc_lcsc != bom_lcsc:
        errs.append(f"USB-C LCSC mismatch: BOM={bom_lcsc} interfaces.yaml={ifc_lcsc}")
    return errs


def check_fiducials_and_u3_thermal_vias():
    """Rev B: >=3 global fiducials on top; U3 exposed pad has 3 thermal GND vias (max that fit the 0.84 mm EP width)."""
    errs = []
    try:
        import pcbnew
    except ImportError:
        n_fid = PCB_PATH.read_text(encoding="utf-8").count('(property "Reference" "FID')
        if n_fid < 3:
            errs.append(f"expected >=3 global fiducials, found {n_fid}")
        return errs
    b = pcbnew.LoadBoard(str(PCB_PATH))
    fids = [f for f in b.GetFootprints() if str(f.GetFPID().GetLibItemName()).startswith("Fiducial")]
    if len(fids) < 3 or any(f.IsFlipped() for f in fids):
        errs.append(f"expected >=3 top-side global fiducials, found {len(fids)}")
    u3 = b.FindFootprintByReference("U3")
    ep = next(p for p in u3.Pads() if p.GetNumber() == "11")
    n = sum(1 for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND" and ep.HitTest(t.GetPosition()))
    if n < 3:
        errs.append(f"U3 exposed pad has {n} thermal GND vias, expected >=3")
    return errs


errors = []
for req in (BOM_PATH, CPL_PATH, GERBERS_ZIP, SCH_PATH, PCB_PATH):
    if not req.is_file():
        errors.append(f"missing required hardware file: {req.relative_to(ROOT)}")

if errors:
    print("\n".join(errors))
    sys.exit(1)

bom_refs = set()
bom_lcsc = set()
bom_rows = 0
with BOM_PATH.open(newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        bom_rows += 1
        comment = (row.get("Comment") or "").strip()
        fp = (row.get("Footprint") or "").strip()
        lcsc = (row.get("LCSC Part #") or "").strip()
        refs = [d.strip() for d in (row.get("Designator") or "").split(",") if d.strip()]
        if not refs:
            errors.append(f"BOM row missing Designator: {row}")
        if not re.match(r"^C\d+$", lcsc):
            errors.append(f"invalid LCSC part number '{lcsc}' for {refs}")
        elif lcsc in bom_lcsc:
            errors.append(f"duplicate LCSC part number in BOM: {lcsc} ({refs})")
        else:
            bom_lcsc.add(lcsc)
        for r in refs:
            if r in bom_refs:
                errors.append(f"duplicate BOM designator: {r}")
            bom_refs.add(r)
        for pat, reason in BANNED_PARTS:
            if re.search(pat, comment, re.I):
                errors.append(f"banned part in BOM ({refs}): {reason}")
        if re.search(r"\bSS1[246]\b", comment, re.I) and "SOD-123" in fp.upper():
            errors.append(f"MPN/footprint mismatch ({refs}): {comment} is SMA, not {fp}")
        if re.search(r"\bB5819W\b", comment, re.I) and "SOD-123" not in fp.upper():
            errors.append(f"MPN/footprint mismatch ({refs}): B5819W requires SOD-123, got {fp}")
        if "ESP32-C6-MINI-1" in comment and "ESP32-C6-MINI-1" not in fp:
            errors.append(f"MPN/footprint mismatch ({refs}): {comment} vs {fp}")
        if "RV-8263-C7" in comment and "MicroCrystal_C7" not in fp:
            errors.append(f"MPN/footprint mismatch ({refs}): {comment} vs {fp}")
        if "SC7A20H" in comment and "SC7A20H_LGA-12" not in fp:
            errors.append(f"MPN/footprint mismatch ({refs}): {comment} vs {fp}")
        if "XY-S2B-PH-SM4-TB" in comment and "S2B-PH-SM4-TB" not in fp:
            errors.append(f"MPN/footprint mismatch ({refs}): {comment} vs {fp}")

cpl_refs = set()
with CPL_PATH.open(newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        ref = (row.get("Designator") or "").strip()
        if not ref:
            errors.append(f"CPL row missing Designator: {row}")
            continue
        if ref in cpl_refs:
            errors.append(f"duplicate CPL designator: {ref}")
        cpl_refs.add(ref)

if bom_refs != cpl_refs:
    errors.append(f"BOM<->CPL mismatch: missing_in_cpl={sorted(bom_refs - cpl_refs)}, extra_in_cpl={sorted(cpl_refs - bom_refs)}")

pcb_text = PCB_PATH.read_text(encoding="utf-8")
ko_match = re.search(r'\(zone\b.*?\(name "ESP32_C6_RF_ANTENNA_KEEPOUT_4L"\).*?\(keepout\b', pcb_text, re.S)
if not ko_match:
    errors.append("missing explicit 4-layer RF antenna keepout zone (ESP32_C6_RF_ANTENNA_KEEPOUT_4L) in PCB")
else:
    ko_block = ko_match.group(0)
    for lyr in ('"F.Cu"', '"In1.Cu"', '"In2.Cu"', '"B.Cu"'):
        if lyr not in ko_block:
            errors.append(f"4-layer RF keepout zone missing copper layer {lyr}")

with zipfile.ZipFile(GERBERS_ZIP, "r") as zf:
    names = zf.namelist()
    for suf in ("F_Cu.gbr", "In1_Cu.gbr", "In2_Cu.gbr", "B_Cu.gbr", "Edge_Cuts.gbr", ".drl"):
        if not any(n.endswith(suf) for n in names):
            errors.append(f"gerbers.zip missing expected layer *{suf}")

kicad_cli = shutil.which("kicad-cli")
if kicad_cli:
    with tempfile.TemporaryDirectory() as tmp:
        erc_rpt = pathlib.Path(tmp) / "erc.rpt"
        drc_rpt = pathlib.Path(tmp) / "drc.rpt"
        erc = subprocess.run([kicad_cli, "sch", "erc", "--exit-code-violations", "--output", str(erc_rpt), str(SCH_PATH)], capture_output=True, text=True)
        if erc.returncode != 0:
            errors.append(f"kicad-cli ERC failed (rc={erc.returncode}): {erc_rpt.read_text()[:300]}")
        drc = subprocess.run([kicad_cli, "pcb", "drc", "--exit-code-violations", "--output", str(drc_rpt), str(PCB_PATH)], capture_output=True, text=True)
        if drc.returncode != 0:
            errors.append(f"kicad-cli DRC failed (rc={drc.returncode}): {drc_rpt.read_text()[:300]}")

errors.extend(check_usb_c_identity())
errors.extend(check_fiducials_and_u3_thermal_vias())

if errors:
    print("\n".join(errors))
    sys.exit(1)

note = " + KiCad 9 ERC=0 / DRC=0" if kicad_cli else " (static CI mode)"
print(f"hardware OK: 4-layer PCB, {bom_rows} BOM lines, {len(bom_refs)} BOM<->CPL 1:1 parts, 0 banned parts, 4-layer RF keepout verified{note}")


