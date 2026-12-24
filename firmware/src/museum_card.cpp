#include "museum_card.h"
#include "braille_portraits.h"
#include "fonts/FONT_AUTHOR.h"
#include "fonts/FONT_META.h"
#include "fonts/FONT_QUOTE.h"

#include <ctype.h>
#include <string.h>

namespace {

constexpr uint8_t G_BLACK = 0x00;
constexpr uint8_t G_DARK = 0x01;
constexpr uint8_t G_LIGHT = 0x02;
constexpr uint8_t G_WHITE = 0x03;

struct FontFace {
  int ascent;
  int glyphCount;
  const uint8_t* bitmap;
  const void* glyphs;
  int (*cp)(const void* glyphs, int i);
  uint8_t (*w)(const void* glyphs, int i);
  uint8_t (*h)(const void* glyphs, int i);
  int8_t (*xoff)(const void* glyphs, int i);
  int8_t (*yoff)(const void* glyphs, int i);
  uint8_t (*xadv)(const void* glyphs, int i);
  uint32_t (*off)(const void* glyphs, int i);
};

#define FONT_FACE(NAME)                                                     \
  static int NAME##_cp(const void* g, int i) {                              \
    return static_cast<const NAME##Glyph*>(g)[i].cp;                        \
  }                                                                         \
  static uint8_t NAME##_w(const void* g, int i) {                           \
    return static_cast<const NAME##Glyph*>(g)[i].w;                         \
  }                                                                         \
  static uint8_t NAME##_h(const void* g, int i) {                           \
    return static_cast<const NAME##Glyph*>(g)[i].h;                         \
  }                                                                         \
  static int8_t NAME##_xoff(const void* g, int i) {                         \
    return static_cast<const NAME##Glyph*>(g)[i].xoff;                      \
  }                                                                         \
  static int8_t NAME##_yoff(const void* g, int i) {                         \
    return static_cast<const NAME##Glyph*>(g)[i].yoff;                      \
  }                                                                         \
  static uint8_t NAME##_xadv(const void* g, int i) {                        \
    return static_cast<const NAME##Glyph*>(g)[i].xadv;                      \
  }                                                                         \
  static uint32_t NAME##_off(const void* g, int i) {                        \
    return static_cast<const NAME##Glyph*>(g)[i].off;                       \
  }                                                                         \
  static const FontFace NAME##_FACE = {                                     \
      NAME##_ASCENT, NAME##_GLYPH_COUNT, NAME##_BITMAP, NAME##_GLYPHS,      \
      NAME##_cp, NAME##_w, NAME##_h, NAME##_xoff, NAME##_yoff, NAME##_xadv, \
      NAME##_off};

FONT_FACE(FONT_QUOTE)
FONT_FACE(FONT_AUTHOR)
FONT_FACE(FONT_META)

void setPixel(uint8_t* fb, uint16_t w, uint16_t h, int x, int y, uint8_t gray2) {
  if (x < 0 || y < 0 || x >= (int)w || y >= (int)h) return;
  size_t idx = ((size_t)y * (size_t)w + (size_t)x);
  size_t byteIdx = idx >> 2;
  uint8_t shift = (uint8_t)((3 - (idx & 3)) * 2);
  fb[byteIdx] = (uint8_t)((fb[byteIdx] & ~(0x03u << shift)) | ((gray2 & 0x03u) << shift));
}

void fillRect(uint8_t* fb, uint16_t w, uint16_t h, int x0, int y0, int rw, int rh, uint8_t gray2) {
  for (int y = y0; y < y0 + rh; ++y) {
    for (int x = x0; x < x0 + rw; ++x) setPixel(fb, w, h, x, y, gray2);
  }
}

void drawRect(uint8_t* fb, uint16_t w, uint16_t h, int x0, int y0, int rw, int rh, int t, uint8_t gray2) {
  fillRect(fb, w, h, x0, y0, rw, t, gray2);
  fillRect(fb, w, h, x0, y0 + rh - t, rw, t, gray2);
  fillRect(fb, w, h, x0, y0, t, rh, gray2);
  fillRect(fb, w, h, x0 + rw - t, y0, t, rh, gray2);
}

uint32_t nextCodepoint(const char*& s) {
  const unsigned char* p = (const unsigned char*)s;
  if (*p == 0) return 0;
  if (*p < 0x80) {
    s += 1;
    return *p;
  }
  if ((*p & 0xE0) == 0xC0 && p[1]) {
    uint32_t cp = ((uint32_t)(p[0] & 0x1F) << 6) | (p[1] & 0x3F);
    s += 2;
    return cp;
  }
  if ((*p & 0xF0) == 0xE0 && p[1] && p[2]) {
    uint32_t cp = ((uint32_t)(p[0] & 0x0F) << 12) | ((uint32_t)(p[1] & 0x3F) << 6) | (p[2] & 0x3F);
    s += 3;
    return cp;
  }
  s += 1;
  return '?';
}

int findGlyph(const FontFace& font, uint32_t cp) {
  for (int i = 0; i < font.glyphCount; ++i) {
    if ((uint32_t)font.cp(font.glyphs, i) == cp) return i;
  }
  for (int i = 0; i < font.glyphCount; ++i) {
    if (font.cp(font.glyphs, i) == '?') return i;
  }
  return 0;
}

int glyphAdvance(const FontFace& font, uint32_t cp) {
  return font.xadv(font.glyphs, findGlyph(font, cp));
}

int textWidth(const FontFace& font, const char* text) {
  int w = 0;
  const char* s = text;
  while (*s) w += glyphAdvance(font, nextCodepoint(s));
  return w;
}

void drawGlyph(uint8_t* fb, uint16_t fw, uint16_t fh, const FontFace& font, int gi, int x, int yBaseline,
               uint8_t ink) {
  uint8_t gw = font.w(font.glyphs, gi);
  uint8_t gh = font.h(font.glyphs, gi);
  if (gw == 0 || gh == 0) return;
  int x0 = x + font.xoff(font.glyphs, gi);
  int y0 = yBaseline + font.yoff(font.glyphs, gi);
  uint32_t off = font.off(font.glyphs, gi);
  int n = 0;
  for (int row = 0; row < gh; ++row) {
    for (int col = 0; col < gw; ++col) {
      uint8_t packed = font.bitmap[off + (n >> 2)];
      uint8_t g = (packed >> ((3 - (n & 3)) * 2)) & 0x03;
      n++;
      if (g == G_WHITE) continue;
      uint8_t out = g;
      if (ink == G_DARK && g == G_BLACK) out = G_DARK;
      setPixel(fb, fw, fh, x0 + col, y0 + row, out);
    }
  }
}

int drawText(uint8_t* fb, uint16_t fw, uint16_t fh, const FontFace& font, int x, int yBaseline,
             const char* text, uint8_t ink) {
  const char* s = text;
  int cx = x;
  while (*s) {
    uint32_t cp = nextCodepoint(s);
    int gi = findGlyph(font, cp);
    drawGlyph(fb, fw, fh, font, gi, cx, yBaseline, ink);
    cx += font.xadv(font.glyphs, gi);
  }
  return cx - x;
}

int wrapText(const FontFace& font, const char* text, int maxW, char lines[][192], int maxLines) {
  int lineCount = 0;
  char current[192];
  current[0] = 0;
  const char* s = text;
  while (*s && lineCount < maxLines) {
    while (*s == ' ') s++;
    if (!*s) break;
    char word[96];
    int wi = 0;
    const char* start = s;
    while (*s && *s != ' ' && wi < 95) word[wi++] = *s++;
    word[wi] = 0;
    (void)start;
    char trial[192];
    if (current[0]) {
      strncpy(trial, current, sizeof(trial) - 1);
      trial[sizeof(trial) - 1] = 0;
      strncat(trial, " ", sizeof(trial) - strlen(trial) - 1);
      strncat(trial, word, sizeof(trial) - strlen(trial) - 1);
    } else {
      strncpy(trial, word, sizeof(trial) - 1);
      trial[sizeof(trial) - 1] = 0;
    }
    if (textWidth(font, trial) <= maxW || current[0] == 0) {
      strncpy(current, trial, sizeof(current) - 1);
      current[sizeof(current) - 1] = 0;
    } else {
      strncpy(lines[lineCount++], current, 191);
      lines[lineCount - 1][191] = 0;
      strncpy(current, word, sizeof(current) - 1);
      current[sizeof(current) - 1] = 0;
    }
  }
  if (current[0] && lineCount < maxLines) {
    strncpy(lines[lineCount++], current, 191);
    lines[lineCount - 1][191] = 0;
  }
  return lineCount;
}

const char* portraitForAuthor(const char* author) {
  char upper[48];
  size_t n = 0;
  for (; author[n] && n + 1 < sizeof(upper); ++n) upper[n] = (char)toupper((unsigned char)author[n]);
  upper[n] = 0;
  const char* slug = nullptr;
  if (strstr(upper, "MARCUS")) slug = "marcus";
  else if (strstr(upper, "SENECA")) slug = "seneca";
  else if (strstr(upper, "EPICTETUS")) slug = "epictetus";
  else if (strstr(upper, "ZENO")) slug = "zeno";
  else if (strstr(upper, "CLEANTH")) slug = "cleanthes";
  else if (strstr(upper, "CHRYSIPP")) slug = "chrysippus";
  if (!slug) return nullptr;
  for (size_t i = 0; i < BRAILLE_PORTRAIT_COUNT; ++i) {
    if (strcmp(BRAILLE_PORTRAITS[i].slug, slug) == 0) return BRAILLE_PORTRAITS[i].art;
  }
  return nullptr;
}

void drawBraillePortrait(uint8_t* fb, uint16_t fw, uint16_t fh, int x, int y, const char* art,
                         MuseumPortraitStyle style) {
  const int cellW = 6;
  const int cellH = 12;
  const int dot = (style == MuseumPortraitStyle::FINE_ETCHING_4GRAY) ? 2 : 2;
  int row = 0;
  const char* s = art;
  int col = 0;
  while (*s) {
    if (*s == '\n') {
      row++;
      col = 0;
      s++;
      continue;
    }
    uint32_t cp = nextCodepoint(s);
    if (cp == ' ') {
      col++;
      continue;
    }
    if (cp < 0x2800 || cp > 0x28FF) {
      col++;
      continue;
    }
    uint8_t bits = (uint8_t)(cp - 0x2800);
    static const uint8_t map[8] = {0x01, 0x02, 0x04, 0x40, 0x08, 0x10, 0x20, 0x80};
    for (int d = 0; d < 8; ++d) {
      if ((bits & map[d]) == 0) continue;
      int dx = (d < 4) ? 0 : 1;
      int dy = (d < 4) ? d : (d - 4);
      int px = x + col * cellW + dx * 3;
      int py = y + row * cellH + dy * 3;
      uint8_t ink = G_BLACK;
      if (style == MuseumPortraitStyle::FINE_ETCHING_4GRAY) {
        ink = ((dx + dy) & 1) ? G_DARK : G_BLACK;
      }
      fillRect(fb, fw, fh, px, py, dot, dot, ink);
    }
    col++;
  }
}

void toUpperCopy(char* dst, size_t dstSize, const char* src) {
  size_t i = 0;
  for (; src[i] && i + 1 < dstSize; ++i) dst[i] = (char)toupper((unsigned char)src[i]);
  dst[i] = 0;
}

}  // namespace

void renderMuseumCard(uint8_t* fb2bpp, uint16_t width, uint16_t height,
                      const StoicQuote& quote, MuseumPortraitStyle style) {
  memset(fb2bpp, 0xFF, ((size_t)width * (size_t)height) / 4);

  drawRect(fb2bpp, width, height, 22, 22, width - 44, height - 44, 1, G_LIGHT);
  drawRect(fb2bpp, width, height, 28, 28, width - 56, height - 56, 1, G_DARK);

  const char* art = portraitForAuthor(quote.author);
  if (art) {
    drawBraillePortrait(fb2bpp, width, height, 48, 52, art, style);
  } else {
    drawRect(fb2bpp, width, height, 56, 72, 220, 250, 1, G_LIGHT);
    drawText(fb2bpp, width, height, FONT_META_FACE, 78, 200, "A cited Stoic voice", G_DARK);
  }

  fillRect(fb2bpp, width, height, 318, 48, 1, 384, G_LIGHT);

  char authorUpper[48];
  toUpperCopy(authorUpper, sizeof(authorUpper), quote.author ? quote.author : "");
  drawText(fb2bpp, width, height, FONT_AUTHOR_FACE, 48, 392, authorUpper, G_BLACK);
  drawText(fb2bpp, width, height, FONT_META_FACE, 48, 416, quote.dates ? quote.dates : "", G_DARK);

  const int textX = 348;
  const int textW = 412;
  char lines[12][192];
  int n = wrapText(FONT_QUOTE_FACE, quote.text ? quote.text : "", textW, lines, 12);
  int lineH = FONT_QUOTE_ASCENT + FONT_QUOTE_DESCENT + 4;
  int blockH = n * lineH;
  int y = 78 + FONT_QUOTE_ASCENT;
  if (blockH < 280) y = 96 + FONT_QUOTE_ASCENT;
  for (int i = 0; i < n; ++i) {
    drawText(fb2bpp, width, height, FONT_QUOTE_FACE, textX, y, lines[i], G_BLACK);
    y += lineH;
  }

  fillRect(fb2bpp, width, height, textX, 400, 72, 1, G_DARK);
  drawText(fb2bpp, width, height, FONT_META_FACE, textX, 424, quote.citation ? quote.citation : "", G_DARK);
}
