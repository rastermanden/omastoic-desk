#!/usr/bin/env python3
"""
Export JLCPCB 4-layer fabrication outputs (gerbers.zip, bom.csv, cpl.csv) and crisp PNG renders
for OmaStoic Desk Rev A.
"""
import csv
import pathlib
import re
import subprocess
import tempfile
import zipfile
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent
SCH_PATH = ROOT / "omastoic_desk.kicad_sch"
PCB_PATH = ROOT / "omastoic_desk.kicad_pcb"
FAB_DIR = ROOT / "fab"
RENDERS_DIR = ROOT / "renders"
FAB_DIR.mkdir(exist_ok=True)
RENDERS_DIR.mkdir(exist_ok=True)

def export_gerbers():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        subprocess.run([
            "kicad-cli", "pcb", "export", "gerbers",
            "--output", str(tmp_dir) + "/",
            "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
            "--use-drill-file-origin",
            "--subtract-soldermask",
            "--no-protel-ext",
            str(PCB_PATH),
        ], check=True)
        subprocess.run([
            "kicad-cli", "pcb", "export", "drill",
            "--output", str(tmp_dir) + "/",
            "--format", "excellon",
            "--drill-origin", "plot",
            "--excellon-units", "mm",
            str(PCB_PATH),
        ], check=True)
        zip_path = FAB_DIR / "gerbers.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(tmp_dir.iterdir()):
                if f.is_file():
                    zf.write(f, arcname=f.name)
        print(f"Wrote {zip_path} ({len(list(tmp_dir.iterdir()))} files)")

def parse_schematic_bom():
    text = SCH_PATH.read_text(encoding="utf-8")
    idx = text.find("(lib_symbols")
    depth, end_lib = 0, 0
    for i in range(idx, len(text)):
        if text[i] == "(": depth += 1
        elif text[i] == ")":
            depth -= 1
            if depth == 0:
                end_lib = i + 1
                break
    body = text[end_lib:]
    rows = []
    pos = 0
    while True:
        m = re.search(r'\(symbol\s+\(lib_id\s+"([^"]+)"\)', body[pos:])
        if not m: break
        start = pos + m.start()
        d, end = 0, start
        for i in range(start, len(body)):
            if body[i] == "(": d += 1
            elif body[i] == ")":
                d -= 1
                if d == 0:
                    end = i + 1
                    break
        block = body[start:end]
        pos = end
        def prop(name):
            pm = re.search(rf'\(property\s+"{re.escape(name)}"\s+"([^"]*)"', block)
            return pm.group(1) if pm else ""
        ref, val, fp, lcsc = prop("Reference"), prop("Value"), prop("Footprint"), prop("LCSC")
        if not ref or ref.startswith("#") or not lcsc:
            continue
        fp_short = fp.split(":")[-1] if ":" in fp else fp
        rows.append((ref, val, fp_short, lcsc))
    return rows

def export_bom_and_cpl():
    rows = parse_schematic_bom()
    bom_refs = {r[0] for r in rows}
    groups = defaultdict(list)
    for ref, val, fp, lcsc in rows:
        groups[(val, fp, lcsc)].append(ref)

    def sort_ref(r):
        m = re.match(r"([A-Za-z_]+)(\d*)", r)
        return (m.group(1), int(m.group(2)) if m.group(2) else 0) if m else (r, 0)

    bom_path = FAB_DIR / "bom.csv"
    with bom_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (val, fp, lcsc) in sorted(groups.keys(), key=lambda k: (k[0], k[2])):
            refs = sorted(groups[(val, fp, lcsc)], key=sort_ref)
            w.writerow([val, ", ".join(refs), fp, lcsc])

    with tempfile.TemporaryDirectory() as tmp:
        raw_pos = pathlib.Path(tmp) / "raw.csv"
        subprocess.run([
            "kicad-cli", "pcb", "export", "pos",
            "--output", str(raw_pos),
            "--format", "csv",
            "--units", "mm",
            "--side", "both",
            "--use-drill-file-origin",
            str(PCB_PATH),
        ], check=True)
        cpl_rows = []
        with raw_pos.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                ref = (r.get("Ref") or "").strip()
                if ref not in bom_refs:
                    continue
                side = "top" if (r.get("Side") or "").strip().lower() == "top" else "bottom"
                cpl_rows.append((ref, f"{float(r['PosX']):.4f}mm", f"{float(r['PosY']):.4f}mm", side, f"{float(r['Rot']):.2f}"))
        cpl_rows.sort(key=lambda t: sort_ref(t[0]))
        cpl_path = FAB_DIR / "cpl.csv"
        with cpl_path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
            w.writerows(cpl_rows)
    print(f"Wrote {bom_path} ({len(groups)} lines, {len(bom_refs)} parts) & {cpl_path} ({len(cpl_rows)} parts)")

def export_renders():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)
        for name, layers in [
            ("pcb_top", "F.Cu,F.Mask,F.Silkscreen,F.Fab,Edge.Cuts"),
            ("pcb_bottom", "B.Cu,B.Mask,B.Silkscreen,B.Fab,Edge.Cuts"),
        ]:
            svg = tmp_dir / f"{name}.svg"
            png = RENDERS_DIR / f"{name}.png"
            subprocess.run([
                "kicad-cli", "pcb", "export", "svg",
                "--output", str(svg),
                "--layers", layers,
                "--page-size-mode", "2",
                "--exclude-drawing-sheet",
                str(PCB_PATH),
            ], check=True)
            subprocess.run(["rsvg-convert", "-w", "1800", "-b", "#141618", "-o", str(png), str(svg)], check=True)
        subprocess.run([
            "kicad-cli", "sch", "export", "svg",
            "--output", str(tmp_dir),
            str(SCH_PATH),
        ], check=True)
        sch_svg = next(tmp_dir.glob("omastoic_desk*.svg"))
        subprocess.run(["rsvg-convert", "-w", "2200", "-b", "#ffffff", "-o", str(RENDERS_DIR / "schematic.png"), str(sch_svg)], check=True)
        print(f"Wrote PCB & schematic renders in {RENDERS_DIR}")

if __name__ == "__main__":
    export_gerbers()
    export_bom_and_cpl()
    export_renders()
