# AGENTS.md — OmaStoic Desk (Free & Open Source Hardware + Finished Walnut Editions)

Public open-source hardware, CAD, firmware, and storefront repository for **OmaStoic Desk** (solid American Walnut E-Ink desk object).

## Rules
1. **Open Source + Buy Finished:** The PCB, CNC walnut CAD, and firmware are 100% Free & Open Source (MIT + CERN-OHL-P v2). The storefront (`site/`) sells/reserves the finished hand-oiled American walnut desk object AND proudly links to this public GitHub repository.
2. **Consumer-friendly `/setup` page:** `site/setup/index.html` must remain 100% consumer-friendly (zero DIY/GitHub/KiCad/chip-name jargon) with browser USB-C firmware updates (manifest hosted on the product's own domain), optional Wi-Fi OTA configuration (OFF by default, persisted in NVS), and daily refresh / portrait / quote-pack preferences.
3. **3-Step Product-to-Sales Truth Gate:**
   - Every claim in `site/` maps 1:1 in `docs/verification/claims-manifest.json` to real BOM, CAD, and firmware artifacts.
   - Pre-prototype renders remain honestly labeled as product visualizations until Rev A physical bring-up passes.
   - `paid_checkout_enabled` stays `false` in both `claims-manifest.json` and `functions/api/waitlist.js` until `docs/physical-test-checklist.md` is signed off.
4. **Hardware verification (`./scripts/verify`):**
   - Zero banned parts, 1-to-1 BOM↔CPL match, MPN↔footprint sanity, 4-layer RF keepout on all 4 copper layers, and KiCad 9 ERC = 0 / DRC = 0.
5. **Source control:** Only ever push to GitHub account `rastermanden`. Repository visibility: **PUBLIC**.
