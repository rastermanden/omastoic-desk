#pragma once
#include <stdint.h>

// Micro Crystal RV-8263-C7 (U4, 190 nA Iq, I2C 0x51). INT is open-drain active LOW on GPIO4.
class RV8263RTC {
public:
  static constexpr uint8_t I2C_ADDR = 0x51;
  bool begin();
  bool setDailyAlarm(uint8_t hour24, uint8_t minute);
  bool clearAlarmFlag();
  bool alarmFlagSet();

private:
  bool writeReg(uint8_t reg, uint8_t val);
  uint8_t readReg(uint8_t reg);
};

// Compatibility alias for older translation units.
using RV3028RTC = RV8263RTC;
