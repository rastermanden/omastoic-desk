#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

#include "museum_card.h"
#include "quotes_data.h"

static uint8_t pixelGray(const uint8_t* fb, int x, int y, int w) {
  size_t idx = (size_t)y * (size_t)w + (size_t)x;
  return (fb[idx >> 2] >> ((3 - (idx & 3)) * 2)) & 0x03;
}

int main(int argc, char** argv) {
  const char* outPath = (argc > 1) ? argv[1] : "museum_card_preview.ppm";
  const int quoteIndex = (argc > 2) ? std::atoi(argv[2]) : 0;
  const int style = (argc > 3) ? std::atoi(argv[3]) : 0;

  constexpr uint16_t W = 800;
  constexpr uint16_t H = 480;
  std::vector<uint8_t> fb((W * H) / 4, 0xFF);

  const StoicQuote& q = BUNDLED_QUOTES[quoteIndex % BUNDLED_QUOTE_COUNT];
  renderMuseumCard(fb.data(), W, H, q,
                   style ? MuseumPortraitStyle::FINE_ETCHING_4GRAY : MuseumPortraitStyle::CLASSIC_BRAILLE);

  std::ofstream out(outPath, std::ios::binary);
  if (!out) {
    std::cerr << "failed to write " << outPath << "\n";
    return 1;
  }
  out << "P6\n" << W << " " << H << "\n255\n";
  static const uint8_t palette[4] = {18, 78, 150, 236};
  for (int y = 0; y < H; ++y) {
    for (int x = 0; x < W; ++x) {
      uint8_t g = palette[pixelGray(fb.data(), x, y, W)];
      out.put((char)g);
      out.put((char)g);
      out.put((char)g);
    }
  }
  std::cout << "wrote " << outPath << " quote=" << q.id << " " << q.citation << "\n";
  return 0;
}
