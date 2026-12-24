#!/usr/bin/env python3
"""Generate 4-gray bitmap fonts, braille portrait headers, and the SPIFFS quote corpus."""
from __future__ import annotations

import pathlib
import unicodedata

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CORPUS = ROOT / "corpus"
SRC = ROOT / "src"
FONT_DIR = SRC / "fonts"

# Liberation Serif is metrically compatible with Times New Roman and licensed
# under the SIL Open Font License 1.1 (compatible with embedding in MIT firmware).
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
FONT_ITAL = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"

# ASCII plus the punctuation that appears in the cited corpus.
CODEPOINTS = list(range(0x20, 0x7F)) + [
    0x00B7,  # ·
    0x2013,  # –
    0x2014,  # —
    0x2018,  # ‘
    0x2019,  # ’
    0x201C,  # “
    0x201D,  # ”
    0x2026,  # …
]


def quantize_gray(v: int) -> int:
    # SSD1677 2-bpp: 0 black, 1 dark gray, 2 light gray, 3 paper white
    if v < 48:
        return 0
    if v < 112:
        return 1
    if v < 176:
        return 2
    return 3


def render_font(ttf: str, px: int, name: str) -> None:
    font = ImageFont.truetype(ttf, px)
    ascent, descent = font.getmetrics()
    glyphs = []
    blob = bytearray()

    for cp in CODEPOINTS:
        ch = chr(cp)
        bbox = font.getbbox(ch)
        advance = int(round(font.getlength(ch)))
        if bbox is None:
            glyphs.append((cp, 0, 0, 0, 0, max(advance, 1), 0))
            continue
        x0, y0, x1, y1 = bbox
        w = max(0, x1 - x0)
        h = max(0, y1 - y0)
        if w == 0 or h == 0:
            glyphs.append((cp, 0, 0, 0, 0, max(advance, 1), 0))
            continue
        img = Image.new("L", (w, h), 255)
        draw = ImageDraw.Draw(img)
        draw.text((-x0, -y0), ch, font=font, fill=0)
        offset = len(blob)
        packed = 0
        nibble = 0
        for y in range(h):
            for x in range(w):
                g = quantize_gray(img.getpixel((x, y)))
                packed = (packed << 2) | g
                nibble += 1
                if nibble == 4:
                    blob.append(packed)
                    packed = 0
                    nibble = 0
        if nibble:
            packed <<= 2 * (4 - nibble)
            blob.append(packed)
        glyphs.append((cp, w, h, x0, y0, max(advance, 1), offset))

    header = FONT_DIR / f"{name}.h"
    lines = [
        "#pragma once",
        "#include <stdint.h>",
        f"// Generated from {pathlib.Path(ttf).name} at {px}px. SIL OFL 1.1 (Liberation Serif).",
        f"static constexpr int {name}_ASCENT = {ascent};",
        f"static constexpr int {name}_DESCENT = {descent};",
        f"static constexpr int {name}_GLYPH_COUNT = {len(glyphs)};",
        f"static const uint8_t {name}_BITMAP[] = {{",
    ]
    for i in range(0, len(blob), 16):
        chunk = ", ".join(f"0x{b:02X}" for b in blob[i : i + 16])
        lines.append(f"  {chunk},")
    lines.append("};")
    lines.append(f"struct {name}Glyph {{ uint16_t cp; uint8_t w, h; int8_t xoff, yoff; uint8_t xadv; uint32_t off; }};")
    lines.append(f"static const {name}Glyph {name}_GLYPHS[] = {{")
    for cp, w, h, xoff, yoff, xadv, off in glyphs:
        lines.append(f"  {{0x{cp:04X}, {w}, {h}, {xoff}, {yoff}, {xadv}, {off}}},")
    lines.append("};")
    header.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {header} glyphs={len(glyphs)} bitmap={len(blob)}B")


def emit_portraits() -> None:
    art_dir = CORPUS / "art"
    out = SRC / "braille_portraits.h"
    parts = [
        "#pragma once",
        "// Braille portraits adapted from rastermanden/omastoic art/*.txt (MIT).",
        "// Source illustrations are AI-generated likenesses; see THIRD_PARTY_LICENSES.md.",
        "",
    ]
    names = []
    for path in sorted(art_dir.glob("*.txt")):
        slug = path.stem
        text = path.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip() + "\n"
        ident = f"PORTRAIT_{slug.upper()}"
        names.append((slug, ident))
        escaped = (
            text.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
        )
        parts.append(f'static const char {ident}[] = "{escaped}";')
        parts.append("")
    parts.append("struct BraillePortrait { const char* slug; const char* art; };")
    parts.append("static const BraillePortrait BRAILLE_PORTRAITS[] = {")
    for slug, ident in names:
        parts.append(f'  {{"{slug}", {ident}}},')
    parts.append("};")
    parts.append(
        "static constexpr size_t BRAILLE_PORTRAIT_COUNT = sizeof(BRAILLE_PORTRAITS) / sizeof(BRAILLE_PORTRAITS[0]);"
    )
    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"wrote {out}")


def emit_device_quotes() -> None:
    authors = {}
    for line in (CORPUS / "authors.tsv").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        slug, name, dates = line.split("\t")
        authors[slug] = (name, dates)

    rows = []
    src = CORPUS / "quotes_source.tsv"
    idx = 0
    for line in src.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        slug, citation, text = line.split("\t")
        if slug not in authors:
            raise SystemExit(f"unknown author slug: {slug}")
        idx += 1
        name, dates = authors[slug]
        qid = f"q{idx:02d}"
        # Device SPIFFS format: id, author, dates, citation, text
        rows.append("\t".join([qid, name, dates, citation, text]))

    out = DATA / "quotes.tsv"
    header = [
        "# OmaStoic Desk SPIFFS quote corpus",
        "# id <TAB> author <TAB> dates <TAB> citation <TAB> text",
        f"# {len(rows)} cited passages from https://github.com/rastermanden/omastoic (MIT)",
    ]
    out.write_text("\n".join(header + rows) + "\n", encoding="utf-8")
    print(f"wrote {out} quotes={len(rows)}")

    bundled = SRC / "quotes_fallback.inc"
    # Compile the full cited corpus into flash so a firmware-only flash still
    # rotates every sourced quote if the SPIFFS image has not been uploaded yet.
    fb_lines = []
    for row in rows:
        qid, name, dates, citation, text = row.split("\t")
        def cstr(s: str) -> str:
            return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
        fb_lines.append("  {")
        fb_lines.append(f"    {cstr(qid)},")
        fb_lines.append(f"    {cstr(name.upper())},")
        fb_lines.append(f"    {cstr(dates)},")
        fb_lines.append(f"    {cstr(text)},")
        fb_lines.append(f"    {cstr(citation)}")
        fb_lines.append("  },")
    bundled.write_text("\n".join(fb_lines) + "\n", encoding="utf-8")
    print(f"wrote {bundled} fallback_quotes={len(rows)}")


def main() -> None:
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    render_font(FONT_ITAL, 26, "FONT_QUOTE")
    render_font(FONT_BOLD, 16, "FONT_AUTHOR")
    render_font(FONT_REG, 14, "FONT_META")
    emit_portraits()
    emit_device_quotes()


if __name__ == "__main__":
    main()
