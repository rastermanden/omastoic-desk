# Third-Party Licenses & Attributions

## OmaStoic Curated Stoic Quotes & Braille Portraits
- **Source:** https://github.com/rastermanden/omastoic
- **Author:** Martin Jensen (2026)
- **License:** MIT License
- **Scope:** Canonical cited Stoic quote corpus (`firmware/corpus/quotes_source.tsv` and SPIFFS `firmware/data/quotes.tsv`, 84 verified cited quotes across Marcus Aurelius, Seneca, Epictetus, Zeno of Citium, Cleanthes, and Chrysippus) and braille portrait conversions in `firmware/corpus/art/`.
- **Portrait provenance:** The braille portraits are converted from AI-generated likeness illustrations in the upstream repository. They are illustrations, not historical photographs. See https://github.com/rastermanden/omastoic/blob/main/CREDITS.md.

## Liberation Serif bitmap fonts
- **Source:** Liberation Fonts, https://github.com/liberationfonts
- **License:** SIL Open Font License 1.1
- **Scope:** Pre-rendered 4-gray bitmap glyphs in `firmware/src/fonts/` generated from Liberation Serif Regular, Italic, and Bold for museum-card rendering. The generated glyph tables remain under the OFL; the surrounding firmware remains MIT.

## KiCad Standard Libraries & Open Tooling
- Standard schematic symbols and footprints from KiCad 9 official libraries (CC-BY-SA 4.0 with library exception).
- Firmware scaffold targets Espressif ESP-IDF / Arduino-ESP32 (Apache 2.0) and Good Display GDEY0426T82 / SSD1677 SPI register protocol.
