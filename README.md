# OmaStoic Desk — Solid American Walnut E-Ink Desk Object

**Free & Open Source Hardware (CERN-OHL-P v2) and Firmware (MIT) — build your own, fork it, or reserve the finished hand-oiled American walnut piece.**

One solid piece of American Black Walnut (*Juglans nigra*). One crisp 219 PPI paper-like Stoic portrait. One exact cited thought each morning.

## What's Inside
- `hardware/kicad/` — KiCad 9 Rev A 4-layer ENIG PCB (`ESP32-C6-MINI-1-N4`, `BQ25185` 15 nA ship mode, `TPS63802` 11 µA buck-boost, `TPS22918` E-Ink rail gating, `RV-8263-C7` 45 nA RTC, `SC7A20H` tap wake, `GDEY0426T82` 24-pin 0.5 mm FPC + boost driver), 1:1 JLCPCB `fab/` (Gerbers, BOM, CPL), and PCB renders. Verified **ERC = 0, DRC = 0**.
- `cad/` — FreeCAD 1.0 parametric CNC solid American Walnut monolith (`124 × 82 × 32 mm`, `14°` ergonomic tilt), solid C360 brass magnetic rear plate, 202 g stainless steel ballast, charcoal Merino wool felt pad, STEP/STL exports, and studio renders.
- `firmware/` — PlatformIO / Arduino-ESP32 firmware for 4-level grayscale `SSD1677` museum-card rendering, 84 cited Stoic quotes (SPIFFS `/quotes.tsv` with compiled fallback), daily `RV-8263-C7` wake, ~38 µA deep sleep target, USB-C Web Serial `/setup` config, and optional HTTPS OTA (Wi-Fi 100% OFF by default). Build with `pio run` in `firmware/`; upload the quote filesystem with `pio run -t uploadfs`.
- `site/` & `functions/` — Storefront (American Walnut Standard $179 / Founder's Brass $229 + Open Source Hardware section), consumer-friendly `/setup` browser updater & settings portal, and hardened Cloudflare Pages + D1 + Resend waitlist API (`paid_checkout_enabled: false`).
- `docs/verification/claims-manifest.json` & `docs/physical-test-checklist.md` — 3-step Product-to-Sales Truth Gate and Rev A physical bring-up test checklist.
- `scripts/verify` — Deterministic CI verification gate (BOM↔CPL 1:1, banned parts, MPN↔footprint, 4-layer RF keepout, KiCad 9 ERC/DRC, Truth Gate).

## Verify Locally
```bash
./scripts/verify
```

## License
- **Software, Firmware, CAD, Docs & Site:** MIT License
- **PCB Schematics, Layout & Gerbers (`hardware/kicad/`):** CERN-OHL-P v2 (Permissive)
- **Stoic Quote Corpus Attribution:** Adapted from [rastermanden/omastoic](https://github.com/rastermanden/omastoic) (MIT License). See `THIRD_PARTY_LICENSES.md`.
