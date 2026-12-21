# Atomstack A40 Max — LightBurn Starting Settings (Edition #002)

**Machine:** Atomstack A40 Max (~40 W optical 455 nm blue diode, 800 × 400 mm work area, air assist ON)  
**Matched CAD Envelope:** Solid American Walnut Monolith `124.0 × 82.0 × 32.0 mm` (`14.0°` tilt), felt recess `118.0 × 26.0 mm`, rear brass plate `101.6 × 61.6 mm`.

> **Always run a 10 × 20 mm test swatch on scrap material from the exact same board/sheet before engraving the finished walnut monolith.** Wood density, moisture, and MDF glue content vary batch to batch.

## LightBurn Color Layer Mapping
| Color | Layer | Mode | Purpose |
| :--- | :--- | :--- | :--- |
| `#000000` (Black) | `C00 ENGRAVE` | Fill (0.08 mm line interval, Bi-directional ON) | Baseplate typography & gift box lid mark |
| `#FF0000` (Red) | `C02 CUT` | Line | 3 mm MDF box cuts / 124×32 mm scrap-MDF alignment jig |
| `#0000FF` (Blue) | `C01 REFERENCE` | **Output = OFF (Tool layer)** | CAD keepouts (`118×26 mm` felt recess + 4× Ø8 mm corner silicone feet) |

## Starting Parameters (Atomstack A40 Max, 40 W Optical)

| Material & Operation | Speed (mm/min) | Power (%) | Passes | Air Assist | Notes |
| :--- | ---: | ---: | ---: | :--- | :--- |
| **American Walnut** — Baseplate Engrave (`#000000`) | `6000` | `28–35%` | `1` | Low/Med | Mask walnut with low-tack transfer tape to keep edges soot-free; wipe with mineral spirits and hand-oil after engraving. |
| **3 mm MDF** — Through Cut (`#FF0000`) | `900–1100` | `85–90%` | `1` | **Full ON** | Honeycomb bed + pins. Verify clean drop-out on a test finger joint before running full sheet. |
| **3 mm Birch Plywood** — Through Cut (`#FF0000`) | `1000–1200` | `80–85%` | `1` | **Full ON** | Cleaner edge & stronger finger joints than MDF if upgrading the presentation box. |
| **3 mm MDF / Birch** — Lid Engrave (`#000000`) | `7000` | `25–30%` | `1` | Low | Crisp dark mark (`OMASTOIC DESK · #002`) without scorching. |

## Alignment & Kerf Workflow
1. **Dead-Center Walnut Jig:** Cut the `#FF0000` `124.0 × 32.0 mm` outline from `baseplate-engraving.svg` into a clamped scrap 3 mm MDF board on the laser bed. Do **not** move the scrap board — drop the finished walnut monolith bottom-up into the pocket, disable `#FF0000` output, focus on the walnut bottom surface, and run `#000000` engrave.
2. **Baseplate Feet vs. Felt:** If you want the walnut underside engraving visible on the finished gift, fit 4× Ø8 mm thin silicone/rubber feet in the `#0000FF` corner keepout circles instead of covering the underside with the full `118 × 26 mm` wool felt pad.
3. **Rear Brass Plate Note:** The 455 nm blue diode engraves walnut and anodized aluminum directly, but reflects off bare C360 brass. To mark the `101.6 × 61.6 mm` rear brass plate on the A40 Max, apply a thin coat of laser marking spray (e.g. Brilliance / CerMark) first, or engrave on a fiber laser.
4. **Gift Box Kerf (`0.15 mm`):** `gift-box-3mm-mdf.svg` / `.dxf` includes `0.15 mm` kerf compensation (`±0.075 mm` per mating edge). Glue the inner registration frame (`175.4 × 113.4 mm`) centered underneath the lid (`182 × 120 mm`) for a crisp 0.3 mm slip fit.
