#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include "quotes_data.h"

#ifndef OMASTOIC_EDITION_DHH
#define OMASTOIC_EDITION_DHH 0
#endif

#ifndef OMASTOIC_EDITION_ELON
#define OMASTOIC_EDITION_ELON 0
#endif

#if OMASTOIC_EDITION_DHH && OMASTOIC_EDITION_ELON
#error "Enable at most one custom edition flag: OMASTOIC_EDITION_DHH or OMASTOIC_EDITION_ELON"
#endif

#define OMASTOIC_HAS_CUSTOM_EDITION (OMASTOIC_EDITION_DHH || OMASTOIC_EDITION_ELON)

#if OMASTOIC_HAS_CUSTOM_EDITION

#if OMASTOIC_EDITION_DHH
// Edition #001 curated out-of-the-box Stoic quote set (zero setup required).
// Opens on Marcus Aurelius V.20 matching the walnut baseplate engraving.
static constexpr StoicQuote EDITION_QUOTES[] = {
  {
    "dhh01",
    "MARCUS AURELIUS",
    "AD 121 - 180",
    "The impediment to action advances action. What stands in the way becomes the way.",
    "Meditations, Book V, 20"
  },
  {
    "dhh02",
    "SENECA",
    "c. 4 BC - AD 65",
    "We suffer more often in imagination than in reality.",
    "Epistulae Morales ad Lucilium, Letter XIII, 4"
  },
  {
    "dhh03",
    "EPICTETUS",
    "c. AD 50 - 135",
    "Some things are within our power, while others are not. Within our power are opinion, motivation, desire, aversion.",
    "Enchiridion, I, 1"
  },
  {
    "dhh04",
    "MARCUS AURELIUS",
    "AD 121 - 180",
    "If you seek tranquillity, do less. Or more accurately, do what is essential - which brings a double satisfaction: to do less, better.",
    "Meditations, Book IV, 24"
  },
  {
    "dhh05",
    "SENECA",
    "c. 4 BC - AD 65",
    "It is not that we have a short time to live, but that we waste a lot of it.",
    "De Brevitate Vitae, I, 3"
  },
  {
    "dhh06",
    "EPICTETUS",
    "c. AD 50 - 135",
    "First say to yourself what you would be; and then do what you have to do.",
    "Discourses, Book III, 23"
  }
};
#elif OMASTOIC_EDITION_ELON
// Edition #002 curated out-of-the-box Stoic quote set (zero setup required).
// Opens on Seneca (Hercules Furens 437) matching the walnut baseplate engraving.
static constexpr StoicQuote EDITION_QUOTES[] = {
  {
    "elon01",
    "SENECA",
    "c. 4 BC - AD 65",
    "Non est ad astra mollis e terris via. There is no easy way from the earth to the stars.",
    "Hercules Furens, Line 437"
  },
  {
    "elon02",
    "MARCUS AURELIUS",
    "AD 121 - 180",
    "The impediment to action advances action. What stands in the way becomes the way.",
    "Meditations, Book V, 20"
  },
  {
    "elon03",
    "EPICTETUS",
    "c. AD 50 - 135",
    "No great thing is created suddenly, any more than a bunch of grapes or a fig.",
    "Discourses, Book I, 15"
  },
  {
    "elon04",
    "SENECA",
    "c. 4 BC - AD 65",
    "It is not because things are difficult that we do not dare; it is because we do not dare that they are difficult.",
    "Epistulae Morales ad Lucilium, Letter CIV, 26"
  },
  {
    "elon05",
    "MARCUS AURELIUS",
    "AD 121 - 180",
    "If you seek tranquillity, do less. Or more accurately, do what is essential - which brings a double satisfaction: to do less, better.",
    "Meditations, Book IV, 24"
  },
  {
    "elon06",
    "EPICTETUS",
    "c. AD 50 - 135",
    "Some things are within our power, while others are not. Within our power are opinion, motivation, desire, aversion.",
    "Enchiridion, I, 1"
  }
};
#endif

static constexpr size_t EDITION_QUOTE_COUNT =
    sizeof(EDITION_QUOTES) / sizeof(EDITION_QUOTES[0]);

namespace edition_splash {

// 2-bpp grayscale pixel writer for SSD1677 800x480 framebuffer
// gray2: 0b00 = black, 0b01 = dark gray, 0b10 = light gray, 0b11 = paper white
inline void setPixel2bpp(uint8_t* fb, uint16_t w, uint16_t h, int x, int y, uint8_t gray2) {
  if (x < 0 || y < 0 || x >= (int)w || y >= (int)h) return;
  size_t idx = ((size_t)y * (size_t)w + (size_t)x);
  size_t byteIdx = idx >> 2;
  uint8_t shift = (3 - (idx & 3)) * 2;
  fb[byteIdx] = (uint8_t)((fb[byteIdx] & ~(0x03u << shift)) | ((gray2 & 0x03u) << shift));
}

inline void fillRect(uint8_t* fb, uint16_t w, uint16_t h, int x0, int y0, int rw, int rh, uint8_t gray2) {
  for (int y = y0; y < y0 + rh; ++y) {
    for (int x = x0; x < x0 + rw; ++x) {
      setPixel2bpp(fb, w, h, x, y, gray2);
    }
  }
}

inline void drawRectOutline(uint8_t* fb, uint16_t w, uint16_t h, int x0, int y0, int rw, int rh, int t, uint8_t gray2) {
  fillRect(fb, w, h, x0, y0, rw, t, gray2);
  fillRect(fb, w, h, x0, y0 + rh - t, rw, t, gray2);
  fillRect(fb, w, h, x0, y0, t, rh, gray2);
  fillRect(fb, w, h, x0 + rw - t, y0, t, rh, gray2);
}

inline void drawLine(uint8_t* fb, uint16_t w, uint16_t h, int x0, int y0, int x1, int y1, uint8_t gray2) {
  int dx = x1 > x0 ? (x1 - x0) : (x0 - x1);
  int sx = x0 < x1 ? 1 : -1;
  int dy = -(y1 > y0 ? (y1 - y0) : (y0 - y1));
  int sy = y0 < y1 ? 1 : -1;
  int err = dx + dy;
  while (true) {
    setPixel2bpp(fb, w, h, x0, y0, gray2);
    if (x0 == x1 && y0 == y1) break;
    int e2 = 2 * err;
    if (e2 >= dy) { err += dy; x0 += sx; }
    if (e2 <= dx) { err += dx; y0 += sy; }
  }
}

// Minimal 5x7 uppercase + digit + punctuation bitmap glyphs (5 columns, LSB=top)
inline const uint8_t* glyph5x7(char c) {
  static const uint8_t SP[5]   = {0x00, 0x00, 0x00, 0x00, 0x00};
  static const uint8_t HASH[5] = {0x14, 0x7F, 0x14, 0x7F, 0x14};
  static const uint8_t DASH[5] = {0x08, 0x08, 0x08, 0x08, 0x08};
  static const uint8_t DOT[5]  = {0x00, 0x08, 0x1C, 0x08, 0x00};
  static const uint8_t D0[5]   = {0x3E, 0x51, 0x49, 0x45, 0x3E};
  static const uint8_t D1[5]   = {0x00, 0x42, 0x7F, 0x40, 0x00};
  static const uint8_t D2[5]   = {0x42, 0x61, 0x51, 0x49, 0x46};
  static const uint8_t D6[5]   = {0x3C, 0x4A, 0x49, 0x49, 0x30};
  static const uint8_t GA[5]   = {0x7E, 0x11, 0x11, 0x11, 0x7E};
  static const uint8_t GC[5]   = {0x3E, 0x41, 0x41, 0x41, 0x22};
  static const uint8_t GD[5]   = {0x7F, 0x41, 0x41, 0x22, 0x1C};
  static const uint8_t GE[5]   = {0x7F, 0x49, 0x49, 0x49, 0x41};
  static const uint8_t GF[5]   = {0x7F, 0x09, 0x09, 0x09, 0x01};
  static const uint8_t GI[5]   = {0x00, 0x41, 0x7F, 0x41, 0x00};
  static const uint8_t GK[5]   = {0x7F, 0x08, 0x14, 0x22, 0x41};
  static const uint8_t GL[5]   = {0x7F, 0x40, 0x40, 0x40, 0x40};
  static const uint8_t GM[5]   = {0x7F, 0x02, 0x0C, 0x02, 0x7F};
  static const uint8_t GN[5]   = {0x7F, 0x04, 0x08, 0x10, 0x7F};
  static const uint8_t GO[5]   = {0x3E, 0x41, 0x41, 0x41, 0x3E};
  static const uint8_t GR[5]   = {0x7F, 0x09, 0x19, 0x29, 0x46};
  static const uint8_t GS[5]   = {0x46, 0x49, 0x49, 0x49, 0x31};
  static const uint8_t GT[5]   = {0x01, 0x01, 0x7F, 0x01, 0x01};
  static const uint8_t GU[5]   = {0x3F, 0x40, 0x40, 0x40, 0x3F};
  static const uint8_t GV[5]   = {0x1F, 0x20, 0x40, 0x20, 0x1F};
  switch (c) {
    case '#': return HASH; case '-': return DASH; case '.': return DOT;
    case '0': return D0;   case '1': return D1;   case '2': return D2; case '6': return D6;
    case 'A': return GA;   case 'C': return GC;   case 'D': return GD; case 'E': return GE;
    case 'F': return GF;   case 'I': return GI;   case 'K': return GK; case 'L': return GL;
    case 'M': return GM;   case 'N': return GN;   case 'O': return GO; case 'R': return GR;
    case 'S': return GS;   case 'T': return GT;   case 'U': return GU; case 'V': return GV;
    default:  return SP;
  }
}

inline void drawCenteredText(uint8_t* fb, uint16_t w, uint16_t h, int y,
                             const char* text, int scale, int trackingPx, uint8_t gray2) {
  size_t len = strlen(text);
  if (len == 0) return;
  int charW = 5 * scale;
  int totalW = (int)len * charW + (int)(len - 1) * trackingPx;
  int x = ((int)w - totalW) / 2;
  for (size_t i = 0; i < len; ++i) {
    const uint8_t* g = glyph5x7(text[i]);
    for (int col = 0; col < 5; ++col) {
      for (int row = 0; row < 7; ++row) {
        if ((g[col] >> row) & 0x01) {
          fillRect(fb, w, h, x + col * scale, y + row * scale, scale, scale, gray2);
        }
      }
    }
    x += charW + trackingPx;
  }
}

// Understated 800x480 cold-boot splash screen for custom editions (#001 / #002)
inline void renderEditionBootSplash(uint8_t* fb2bpp, uint16_t width, uint16_t height) {
  memset(fb2bpp, 0xFF, ((size_t)width * (size_t)height) / 4);

  // Subtle architectural outer hairline frame
  drawRectOutline(fb2bpp, width, height, 28, 28, width - 56, height - 56, 2, 0x02);

  int cx = (int)width / 2;

#if OMASTOIC_EDITION_DHH
  // Minimalist geometric monolith emblem centered above wordmark
  drawRectOutline(fb2bpp, width, height, cx - 26, 94, 52, 52, 3, 0x00);
  drawRectOutline(fb2bpp, width, height, cx - 14, 106, 28, 28, 2, 0x01);
  fillRect(fb2bpp, width, height, cx - 4, 116, 8, 8, 0x00);

  drawCenteredText(fb2bpp, width, height, 198, "OMASTOIC DESK", 5, 10, 0x00);
  fillRect(fb2bpp, width, height, cx - 110, 260, 220, 2, 0x01);
  drawCenteredText(fb2bpp, width, height, 288, "#001 - CRAFTED IN DENMARK", 3, 6, 0x00);
  drawCenteredText(fb2bpp, width, height, 396, "MEDITATIONS . LETTERS . DISCOURSES", 2, 4, 0x01);
#elif OMASTOIC_EDITION_ELON
  // Minimalist geometric star & horizon emblem centered above wordmark
  int sy = 112;
  // Crisp 4-point north star
  fillRect(fb2bpp, width, height, cx - 1, sy - 24, 3, 49, 0x00);
  fillRect(fb2bpp, width, height, cx - 24, sy - 1, 49, 3, 0x00);
  drawLine(fb2bpp, width, height, cx - 11, sy - 11, cx + 11, sy + 11, 0x01);
  drawLine(fb2bpp, width, height, cx - 11, sy + 11, cx + 11, sy - 11, 0x01);
  fillRect(fb2bpp, width, height, cx - 3, sy - 3, 7, 7, 0x00);
  // Subtle horizon line below star
  fillRect(fb2bpp, width, height, cx - 64, sy + 36, 128, 2, 0x00);
  fillRect(fb2bpp, width, height, cx - 36, sy + 42, 72, 1, 0x01);

  drawCenteredText(fb2bpp, width, height, 198, "OMASTOIC DESK", 5, 10, 0x00);
  fillRect(fb2bpp, width, height, cx - 110, 260, 220, 2, 0x01);
  drawCenteredText(fb2bpp, width, height, 288, "#002 - CRAFTED IN DENMARK", 3, 6, 0x00);
  drawCenteredText(fb2bpp, width, height, 396, "NON EST AD ASTRA MOLLIS E TERRIS VIA", 2, 4, 0x01);
#endif
}

} // namespace edition_splash

#endif // OMASTOIC_HAS_CUSTOM_EDITION
