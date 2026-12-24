# OmaStoic Desk Rev A – pre-order checks (report only, no layout changes)

Board: `hardware/kicad/omastoic_desk.kicad_pcb` (main, commit 433a712).
Inspired by Michael W., "14 things to ask your AI agent before you order the PCB": https://x.com/Michaelskywal/status/2136121216729510228
Run: `python3 scripts/preorder_checks.py hardware/kicad/omastoic_desk.kicad_pcb --bom hardware/kicad/fab/bom.csv` (also called from `scripts/verify`). Design-rule log: docs/design-rules-log.md.
Nothing on the board or in the design rules was changed.

| # | Check | Result |
|---|---|---|
| 1 | Same-net copper gap < 0.09 mm | **PASS**: 0 gaps; smallest 0.200 mm |
| 2 | Body < 2.5 mm from Edge.Cuts | **WARN**: 4 component bodies (J1 USB-C excluded as edge connector). J3 display FPC 05A20L24P 0.0 (edge by design), U1 ESP32-C6-MINI-1 0.0 (antenna at edge by design), J2 battery JST-PH 0.9, C20 100 nF ceramic 1.93 (long axis parallel to edge = OK) |
| 3 | Mounting hardware keepout | **WARN**: H1–H4 (M2.5 NPTH): the inner +3V3 plane (In2.Cu) lies under the head/washer/standoff area at all four holes. Inner layer, not exposed to the metal hardware; outer layers only GND. Low risk |
| 4 | Leftover copper | **WARN**: 0 dangling ends, 0 dead vias; 11 duplicate segments in 10 groups (GND, USB_DM_RAW, VBUS, VSYS); 54 overlapping segments (longest +3V3 F.Cu 1.0 mm, GND 0.8 mm) |
| 5 | Design-rule change log | **WARN**: Default net class clearance 0.127 / track 0.15 mm; min clearance/track 0.127; 1256 tracks at 0.13 mm. Below the 0.20 mm baseline, no approval recorded |
| 6 | Thermal / tombstone | **WARN**: no solid SMD connections; 29 of 37 0402/0603 passives flagged, mostly GND/+3V3 pads with an open via-in-pad to the plane (e.g. C12, C15, C16, C17, R10, R12) |
| 7 | Polarity / orientation | **WARN**: 14 of 15 polarized parts have no silk polarity mark: D1 USBLC6-2SC6 (USB ESD), D2–D4 B5819W, Q1 AO3400A, Q2 AO3401A, U1 ESP32-C6-MINI-1, U2 BQ25185 charger, U3 TPS63802, U4 RV-8263 RTC, U5 TPS22918, U6 SC7A20H, J1 USB-C, J3 display FPC. Only J2 has "BAT+ (PIN1)". The footprints carry no silkscreen graphics at all. CPL rotation/position matches all placed parts |

## Chip consolidation / DNP ideas
- U5 TPS22918 load switch + U3 TPS63802 buck-boost: no obvious merge. DNP: optional extra bulk on the EPD rails is already covered by C18/C21; nothing urgent.
