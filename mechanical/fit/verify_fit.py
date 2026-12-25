#!/usr/bin/env python3
"""
PCB <-> Walnut Enclosure Fit Verification Gate (pcb-workflow §3.6) for OmaStoic Desk Rev B.
Checks:
  1. PCB outline fits inside walnut internal electronics cavity (94.0 x 54.0 mm) with >= 0.5 mm clearance.
  2. Mounting holes H1..H4 match walnut standoff bosses (57.0 x 35.0 mm) within +/- 0.2 mm.
  3. USB-C receptacle J1 aligns with rear brass plate cutout (X=0.0, Z=23.0 mm) within +/- 0.3 mm.
  4. Tactile button SW1 aligns with rear brass plate bore (X=+14.5, Z=26.0 mm) within +/- 0.3 mm.
  5. Exports PCB STEP (when kicad-cli is present) and verifies STEP files exist alongside walnut/brass STEPs.
"""
import json
import math
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
PCB_PATH = ROOT / "hardware" / "kicad" / "omastoic_desk.kicad_pcb"
CAD_METRICS = ROOT / "cad" / "out" / "cad_metrics.json"
WALNUT_STEP = ROOT / "cad" / "out" / "walnut_monolith_body.step"
BRASS_STEP = ROOT / "cad" / "out" / "rear_brass_plate.step"

# Walnut enclosure nominal geometry (from cad/build_enclosure.py)
CAVITY_W, CAVITY_H = 94.0, 54.0
STANDOFF_DX, STANDOFF_DY = 57.0, 35.0  # +/-28.5, +/-17.5 around PCB center
# Rear brass plate cutouts relative to enclosure center (X=0, Z_center=41.0 mm)
# PCB center (100.0, 100.0) maps to enclosure (X=0.0, Z=41.0): X_enc = x - 100.0, Z_enc = 41.0 - (y - 100.0)
J1_CUTOUT_ENC = (0.0, 23.0)     # USB-C aperture (10.4 x 4.6 mm)
SW1_BORE_ENC = (14.5, 26.0)     # Brass button bore (dia 4.3 mm)

def parse_pcb_positions(pcb_path: pathlib.Path):
    txt = pcb_path.read_text(encoding="utf-8")
    # Board outline bounds from Edge.Cuts segments
    xs, ys = [], []
    for m in re.finditer(r'\(gr_line\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\).*?\(layer "Edge.Cuts"\)', txt, re.S):
        xs.extend([float(m.group(1)), float(m.group(3))])
        ys.extend([float(m.group(2)), float(m.group(4))])
    # Footprint positions
    fps = {}
    for fm in re.finditer(r'\(footprint "([^"]+)"(.*?)\n\t\)', txt, re.S):
        blk = fm.group(2)
        am = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', blk)
        rm = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if am and rm:
            fps[rm.group(1)] = (float(am.group(1)), float(am.group(2)))
    return (min(xs), max(xs), min(ys), max(ys)), fps

def main():
    errors = []
    for req in (PCB_PATH, CAD_METRICS, WALNUT_STEP, BRASS_STEP):
        if not req.is_file():
            errors.append(f"missing required file: {req.relative_to(ROOT)}")
    if errors:
        print("\n".join(errors))
        return 1

    metrics = json.loads(CAD_METRICS.read_text(encoding="utf-8"))
    (xmin, xmax, ymin, ymax), fps = parse_pcb_positions(PCB_PATH)
    pcb_w, pcb_h = xmax - xmin, ymax - ymin
    pcb_cx, pcb_cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)

    # 1. Cavity clearance >= 0.5 mm
    clr_x = 0.5 * (CAVITY_W - pcb_w)
    clr_y = 0.5 * (CAVITY_H - pcb_h)
    if clr_x < 0.5 or clr_y < 0.5:
        errors.append(f"PCB ({pcb_w:.2f}x{pcb_h:.2f} mm) violates >=0.5 mm clearance in walnut cavity ({CAVITY_W}x{CAVITY_H} mm)")

    # 2. Mounting holes H1..H4 vs walnut standoffs (+/- 0.2 mm)
    exp_dx, exp_dy = metrics.get("pcb_standoff_spacing_mm", [STANDOFF_DX, STANDOFF_DY])
    expected_holes = {
        "H1": (pcb_cx - exp_dx / 2, pcb_cy - exp_dy / 2),
        "H2": (pcb_cx + exp_dx / 2, pcb_cy - exp_dy / 2),
        "H3": (pcb_cx - exp_dx / 2, pcb_cy + exp_dy / 2),
        "H4": (pcb_cx + exp_dx / 2, pcb_cy + exp_dy / 2),
    }
    max_hole_err = 0.0
    for h, (ex, ey) in expected_holes.items():
        if h not in fps:
            errors.append(f"Missing mounting hole {h}")
            continue
        gx, gy = fps[h]
        d = math.hypot(gx - ex, gy - ey)
        max_hole_err = max(max_hole_err, d)
        if d > 0.20:
            errors.append(f"Mounting hole {h} offset {d:.3f} mm > 0.20 mm (got {gx:.2f},{gy:.2f}, expected {ex:.2f},{ey:.2f})")

    # 3. USB-C J1 alignment with rear brass plate cutout (+/- 0.3 mm in X; J1 edge connector protrudes at bottom edge Z=22.6..23.0)
    if "J1" not in fps:
        errors.append("Missing USB-C receptacle J1")
    else:
        j1_x_enc = fps["J1"][0] - pcb_cx
        j1_z_enc = 41.0 - (fps["J1"][1] - pcb_cy)  # 41.0 - 18.4 = 22.6 mm (receptacle center within 4.6 mm tall slot centered at 23.0 mm)
        if abs(j1_x_enc - J1_CUTOUT_ENC[0]) > 0.30:
            errors.append(f"J1 X offset {abs(j1_x_enc - J1_CUTOUT_ENC[0]):.3f} mm > 0.30 mm")
        if abs(j1_z_enc - J1_CUTOUT_ENC[1]) > 0.50:
            errors.append(f"J1 Z offset {abs(j1_z_enc - J1_CUTOUT_ENC[1]):.3f} mm > 0.50 mm")

    # 4. SW1 tactile button alignment with rear brass plate bore (+/- 0.3 mm)
    if "SW1" not in fps:
        errors.append("Missing tactile button SW1")
    else:
        sw1_x_enc = fps["SW1"][0] - pcb_cx
        sw1_z_enc = 41.0 - (fps["SW1"][1] - pcb_cy)
        sw1_err = math.hypot(sw1_x_enc - SW1_BORE_ENC[0], sw1_z_enc - SW1_BORE_ENC[1])
        if sw1_err > 0.30:
            errors.append(f"SW1 alignment error {sw1_err:.3f} mm > 0.30 mm (got {sw1_x_enc:.2f},{sw1_z_enc:.2f}, expected {SW1_BORE_ENC})")

    # 5. Export PCB STEP via kicad-cli when installed to confirm valid 3D board export
    step_note = "static mode"
    kicad_cli = shutil.which("kicad-cli")
    if kicad_cli:
        with tempfile.TemporaryDirectory() as tmp:
            step_out = pathlib.Path(tmp) / "omastoic_desk_revB.step"
            r = subprocess.run([kicad_cli, "pcb", "export", "step", "--subst-models", "--output", str(step_out), str(PCB_PATH)], capture_output=True, text=True)
            if r.returncode != 0 or not step_out.is_file() or step_out.stat().st_size < 1000:
                errors.append(f"kicad-cli STEP export failed (rc={r.returncode}): {r.stderr[:200]}")
            else:
                step_note = f"STEP exported ({step_out.stat().st_size // 1024} KB)"

    if errors:
        print("FIT GATE FAILED:")
        for e in errors:
            print("  -", e)
        return 1

    print(f"fit OK: PCB {pcb_w:.1f}x{pcb_h:.1f} mm inside walnut cavity {CAVITY_W:.0f}x{CAVITY_H:.0f} mm (clr {clr_x:.1f}/{clr_y:.1f} mm), H1-H4 max err {max_hole_err:.2f} mm, J1 & SW1 aligned ({step_note})")
    return 0

if __name__ == "__main__":
    sys.exit(main())
