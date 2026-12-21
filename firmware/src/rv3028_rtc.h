#pragma once
#include <stdint.h>

// Micro Crystal RV-8263-C7 (190 nA Iq, integrated 32.768 kHz crystal) I2C driver
class RV3028RTC {
public:
  static constexpr uint8_t I2C_ADDR = 0x51;
  bool begin();
  bool setDailyAlarm(uint8_t hour24, uint8_t minute);
  bool clearAlarmFlag();
private:
  bool writeReg(uint8_t reg, uint8_t val);
  uint8_t readReg(uint8_t reg);
};
