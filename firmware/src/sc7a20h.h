#pragma once
#include <Arduino.h>

// Silan SC7A20HTR 3-axis accelerometer (U6). Default I2C address is 0x19 with SDO floating.
// WHO_AM_I (0x0F) is 0x11 on most units and 0x1F on some. 0x33 is accepted only as a
// leftover LIS2DH12 identifier; this board's U6 pinout is SC7A20H, not LIS2DH12.
class SC7A20H {
public:
  bool begin();
  bool configureDoubleTapWake();
  bool powerDown();
  uint8_t whoAmI() const { return whoAmI_; }
  uint8_t address() const { return addr_; }

private:
  bool probe(uint8_t addr);
  bool writeReg(uint8_t reg, uint8_t val);
  uint8_t readReg(uint8_t reg);

  uint8_t addr_ = 0;
  uint8_t whoAmI_ = 0;
};
