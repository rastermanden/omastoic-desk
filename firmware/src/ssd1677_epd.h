#pragma once
#include <stdint.h>
#include <stddef.h>

// Good Display GDEY0426T82 (4.26", 800x480, 219 PPI, 4-level grayscale, SSD1677)
class SSD1677Display {
public:
  static constexpr uint16_t WIDTH  = 800;
  static constexpr uint16_t HEIGHT = 480;
  static constexpr size_t   FB_2BPP_BYTES = (WIDTH * HEIGHT) / 4; // 96,000 bytes

  void powerOn();
  void powerOff();
  void init4Gray();
  void display4Gray(const uint8_t* fb2bpp);
  void deepSleepAndCutRail();

private:
  void sendCommand(uint8_t cmd);
  void sendData(uint8_t data);
  void waitBusy(uint32_t timeoutMs = 6000);
};
