#pragma once
#include <stddef.h>
#include <stdint.h>
#include "quotes_data.h"

enum class MuseumPortraitStyle : uint8_t {
  CLASSIC_BRAILLE = 0,
  FINE_ETCHING_4GRAY = 1,
};

// Render an 800x480 4-gray museum card into fb2bpp (SSD1677 packing:
// 0b00 black, 0b01 dark gray, 0b10 light gray, 0b11 paper white).
void renderMuseumCard(uint8_t* fb2bpp, uint16_t width, uint16_t height,
                      const StoicQuote& quote, MuseumPortraitStyle style);
