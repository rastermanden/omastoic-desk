# OmaStoic Desk Rev B – pre-order checks (post-fix report)

Board: `hardware/kicad/omastoic_desk.kicad_pcb` (**Rev B**, bumped from Rev A; Rev A was never ordered).
Reference: Michael W., "14 things to ask your AI agent before you order the PCB": https://x.com/Michaelskywal/status/2136121216729510228
Run: `./scripts/verify` (includes `verify_hardware.py`, `verify_interfaces.py`, `mechanical/fit/verify_fit.py`, `verify_claims.py`, and `preorder_checks.py`). Design-rule log: `docs/design-rules-log.md`.

## Before (Rev A) vs After (Rev B)

| # | Check | Rev A (before) | Rev B (after) |
|---|---|---|---|
| 1 | Same-net copper gap < 0.09 mm | PASS (0 gaps; min 0.200 mm) | **PASS** (0 gaps; min 0.200 mm) |
| 2 | Body < 2.5 mm from Edge.Cuts | WARN (4 bodies: J3, U1, J2 0.9 mm, C20 1.93 mm) | **WARN (2 edge-by-design only)**: J2 moved inward to 2.6 mm, C20 moved to >5 mm; only U1 (antenna overhang) and J3 (display FPC) remain at edge by design |
| 3 | Mounting hardware keepout (H1–H4) | WARN (+3V3 In2.Cu & GND under M2.5 washer/standoff) | **PASS**: 4-layer circular copper keepouts (r = 3.60 mm > 3.25 mm ISO 7089 max washer radius) around H1–H4; **zero** non-GND and **zero** GND copper underneath |
| 4 | Leftover copper | WARN (11 exact duplicates, 54 overlapping segments) | **WARN (minimal)**: 0 dangling ends, **0 exact duplicates**, 0 dead vias, 3 tiny 0.05–0.125 mm sub-grid pad-entry overlaps (down from 54) |
| 5 | Design-rule log | WARN (0.127 mm clearance, 0.15 mm default track; 1,808 tracks < 0.20 mm incl. 1,256 at 0.13 mm) | **WARN (documented fine-pitch limit)**: Default track raised to **0.20 mm** (power/normal signals 0.20–0.25 mm), clearance raised to **0.15 mm** (+18%, max clean value for J1 USB-C 0.175 mm pad gap & U2 0.40 mm WSON-10), fine-pitch nets raised to **0.15 mm** (0 tracks < 0.15 mm) |
| 6 | Thermal relief / tombstone | WARN (29/37 passives flagged; ~23 with open via-in-pad) | **WARN (area-ratio only)**: **0 open via-in-pad** on all 37 0402/0603 passives (all plane vias fanned out cleanly); 0 solid SMD plane connections |
| 7 | Polarity / orientation | WARN (14/15 missing silk marks) | **PASS (15/15)**: crisp silkscreen pin-1 dots on all 15 polarized parts + cathode bars on D2–D4 + `BAT+ (PIN1)` on J2; 0 pad overlaps; 0 CPL mismatches |

## Standing Rules & Workflow Gates Added in Rev B
- **Top silkscreen version marking:** `OmaStoic Desk Rev B` (0.95 mm height, 0.16 mm stroke) on `F.SilkS` (and mirrored on `B.SilkS`).
- **Owner logo:** `Jensen_Logo_6mm` (4×5 raster-J) on `F.SilkS` (board-only, excluded from BOM/CPL), library vendored in `hardware/kicad/Jensen_Logo.pretty/`.
- **Single-sided PCBA:** All 60 BOM components remain on `F.Cu` (top side) for JLCPCB Economic PCBA; only factory pogo-pin test pads TP1–TP6 are on `B.Cu`.
- **Interface-contract gate (§3.7):** `hardware/interfaces.yaml` + `scripts/verify_interfaces.py` (3 connectors + 6 test points, 43 pin contracts verified).
- **PCB ↔ Walnut enclosure fit gate (§3.6):** `mechanical/fit/verify_fit.py` (verifies cavity clearance, H1–H4 ±0.2 mm standoff match, J1 USB-C & SW1 brass button cutout alignment, and `kicad-cli pcb export step`).
- **BOM unchanged:** 27 BOM lines, 60 parts, 0 banned parts, no price or part changes.
