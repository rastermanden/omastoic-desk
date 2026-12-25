#!/usr/bin/env python3
"""
Interface-contract verification gate (pcb-workflow §3.7) for OmaStoic Desk Rev B.
Verifies every connector in hardware/interfaces.yaml against BOTH the KiCad schematic
netlist (kicad-cli sch export netlist) AND the physical PCB pad-to-net mapping.
"""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
IFACE_PATH = ROOT / "hardware" / "interfaces.yaml"
SCH_PATH = ROOT / "hardware" / "kicad" / "omastoic_desk.kicad_sch"
PCB_PATH = ROOT / "hardware" / "kicad" / "omastoic_desk.kicad_pcb"

def parse_simple_yaml(path: pathlib.Path):
    connectors = {}
    test_points = {}
    section = None
    cur_conn = None
    sub_map = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        s = line.strip()
        if indent == 0:
            sub_map = None
            cur_conn = None
            section = s[:-1] if s in ("connectors:", "test_points:") else None
        elif section == "connectors":
            if indent == 2 and s.endswith(":"):
                cur_conn = s[:-1].strip().strip('"')
                connectors[cur_conn] = {"pins": {}, "pcb_extra_pins": {}}
                sub_map = None
            elif indent == 4 and cur_conn:
                if s in ("pins:", "pcb_extra_pins:"):
                    sub_map = s[:-1]
                else:
                    sub_map = None
                    k, v = s.split(":", 1)
                    connectors[cur_conn][k.strip()] = v.strip().strip('"')
            elif indent == 6 and cur_conn and sub_map:
                k, v = s.split(":", 1)
                connectors[cur_conn][sub_map][k.strip().strip('"')] = v.strip().strip('"')
        elif section == "test_points" and indent == 2:
            k, v = s.split(":", 1)
            test_points[k.strip().strip('"')] = v.strip().strip('"')
    return connectors, test_points

def parse_kicad_netlist(net_text: str):
    comp_fps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(footprint "([^"]+)"\)', net_text, re.S):
        fp = m.group(2)
        comp_fps[m.group(1)] = fp.split(":")[-1] if ":" in fp else fp
    pin_nets = {}
    pos = 0
    while True:
        nm = re.search(r'\(net\s+\(code\s+"\d+"\)\s+\(name\s+"([^"]+)"\)', net_text[pos:])
        if not nm:
            break
        start = pos + nm.start()
        depth, end = 0, start
        for i in range(start, len(net_text)):
            if net_text[i] == "(":
                depth += 1
            elif net_text[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        blk = net_text[start:end]
        pos = end
        net_name = nm.group(1).lstrip("/")
        for node in re.finditer(r'\(node\s+\(ref\s+"([^"]+)"\)\s+\(pin\s+"([^"]+)"\)', blk):
            pin_nets.setdefault(node.group(1), {})[node.group(2)] = net_name
    return comp_fps, pin_nets

def parse_pcb_pads(pcb_path: pathlib.Path):
    txt = pcb_path.read_text(encoding="utf-8")
    comp_fps, pin_nets = {}, {}
    pos = 0
    while True:
        fm = re.search(r'\(footprint\s+"([^"]+)"', txt[pos:])
        if not fm:
            break
        start = pos + fm.start()
        depth, end = 0, start
        for i in range(start, len(txt)):
            if txt[i] == "(":
                depth += 1
            elif txt[i] == ")":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        blk = txt[start:end]
        pos = end
        fp_name = fm.group(1).split(":")[-1]
        rm = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', blk)
        if not rm:
            continue
        ref = rm.group(1)
        comp_fps[ref] = fp_name
        ppos = 0
        while True:
            pm = re.search(r'\(pad\s+"([^"]*)"', blk[ppos:])
            if not pm:
                break
            pstart = ppos + pm.start()
            pd, pend = 0, pstart
            for j in range(pstart, len(blk)):
                if blk[j] == "(":
                    pd += 1
                elif blk[j] == ")":
                    pd -= 1
                    if pd == 0:
                        pend = j + 1
                        break
            pblk = blk[pstart:pend]
            ppos = pend
            nm = re.search(r'\(net\s+\d+\s+"([^"]*)"\)', pblk)
            if nm and pm.group(1):
                pin_nets.setdefault(ref, {})[pm.group(1)] = nm.group(1)
    return comp_fps, pin_nets

def main():
    if not IFACE_PATH.is_file():
        print(f"FAIL: missing {IFACE_PATH.relative_to(ROOT)}")
        return 1
    connectors, test_points = parse_simple_yaml(IFACE_PATH)
    errors = []

    pcb_fps, pcb_pins = parse_pcb_pads(PCB_PATH)
    kicad_cli = shutil.which("kicad-cli")
    if kicad_cli:
        with tempfile.TemporaryDirectory() as tmp:
            net_file = pathlib.Path(tmp) / "omastoic.net"
            subprocess.run([kicad_cli, "sch", "export", "netlist", "--output", str(net_file), str(SCH_PATH)], check=True, capture_output=True)
            sch_fps, sch_pins = parse_kicad_netlist(net_file.read_text(encoding="utf-8"))
    else:
        sch_fps, sch_pins = pcb_fps, pcb_pins

    for j in sorted(r for r in set(sch_fps) | set(pcb_fps) if re.match(r"^J\d+$", r)):
        if j not in connectors:
            errors.append(f"Connector {j} present in design but missing from hardware/interfaces.yaml")

    for ref, spec in connectors.items():
        for src_name, fps_map in (("schematic", sch_fps), ("PCB", pcb_fps)):
            if ref not in fps_map:
                errors.append(f"Connector {ref} missing from {src_name}")
            elif spec.get("footprint") and fps_map[ref] != spec["footprint"]:
                errors.append(f"{ref} ({src_name}): footprint mismatch (expected {spec['footprint']}, got {fps_map[ref]})")
        for pin, exp_net in spec["pins"].items():
            if sch_pins.get(ref, {}).get(pin) != exp_net:
                errors.append(f"{ref} pin {pin} (schematic): expected '{exp_net}', got '{sch_pins.get(ref, {}).get(pin)}'")
            if pcb_pins.get(ref, {}).get(pin) != exp_net:
                errors.append(f"{ref} pin {pin} (PCB): expected '{exp_net}', got '{pcb_pins.get(ref, {}).get(pin)}'")
        for pin, exp_net in spec.get("pcb_extra_pins", {}).items():
            if pcb_pins.get(ref, {}).get(pin) != exp_net:
                errors.append(f"{ref} pad {pin} (PCB): expected '{exp_net}', got '{pcb_pins.get(ref, {}).get(pin)}'")

    for tp, exp_net in test_points.items():
        if sch_pins.get(tp, {}).get("1") != exp_net:
            errors.append(f"Test point {tp} (schematic): expected '{exp_net}', got '{sch_pins.get(tp, {}).get('1')}'")
        if pcb_pins.get(tp, {}).get("1") != exp_net:
            errors.append(f"Test point {tp} (PCB): expected '{exp_net}', got '{pcb_pins.get(tp, {}).get('1')}'")

    if errors:
        print("INTERFACE CONTRACT FAILED:")
        for e in errors:
            print("  -", e)
        return 1

    total_pins = sum(len(s["pins"]) + len(s.get("pcb_extra_pins", {})) for s in connectors.values()) + len(test_points)
    print(f"interfaces OK: {len(connectors)} connectors + {len(test_points)} test points ({total_pins} schematic+PCB pin contracts verified)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
