#include "rv3028_rtc.h"
#include <Wire.h>

static uint8_t toBcd(uint8_t v) { return ((v / 10) << 4) | (v % 10); }

bool RV3028RTC::begin() {
  Wire.beginTransmission(I2C_ADDR);
  return Wire.endTransmission() == 0;
}

bool RV3028RTC::writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(I2C_ADDR);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

uint8_t RV3028RTC::readReg(uint8_t reg) {
  Wire.beginTransmission(I2C_ADDR);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(I2C_ADDR, (uint8_t)1);
  return Wire.available() ? Wire.read() : 0;
}

bool RV3028RTC::setDailyAlarm(uint8_t hour24, uint8_t minute) {
  // Match minute & hour, ignore weekday/date (bit 7 = 1 disables weekday alarm)
  bool ok = true;
  ok &= writeReg(0x07, toBcd(minute) & 0x7F);
  ok &= writeReg(0x08, toBcd(hour24) & 0x7F);
  ok &= writeReg(0x09, 0x80);
  uint8_t ctrl2 = readReg(0x0F);
  ok &= writeReg(0x0F, (ctrl2 | 0x08)); // Enable AIE (Alarm Interrupt Enable on INT pin)
  ok &= clearAlarmFlag();
  return ok;
}

bool RV3028RTC::clearAlarmFlag() {
  uint8_t status = readReg(0x0E);
  return writeReg(0x0E, status & ~0x04); // Clear AF
}
