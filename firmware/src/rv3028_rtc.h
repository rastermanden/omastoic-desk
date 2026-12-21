#pragma once
#include <stdint.h>

// Micro Crystal RV-3028-C7 (45 nA Iq, +/-1 ppm) I2C driver
class RV3028RTC {
public:
  static constexpr uint8_t I2C_ADDR = 0x52;
  bool begin();
  bool setDailyAlarm(uint8_t hour24, uint8_t minute = 0);
  bool clearAlarmFlag();
private:
  bool writeReg(uint8_t reg, uint8_t val);
  uint8_t readReg(uint8_t reg);
};
