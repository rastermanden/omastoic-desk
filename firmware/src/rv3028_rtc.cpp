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
  // RV-8263-C7 alarm registers: 0x0B sec, 0x0C min, 0x0D hour, 0x0E date, 0x0F weekday (bit 7 = 1 disables)
  bool ok = true;
  ok &= writeReg(0x0B, 0x80); // Ignore seconds
  ok &= writeReg(0x0C, toBcd(minute) & 0x7F);
  ok &= writeReg(0x0D, toBcd(hour24) & 0x7F);
  ok &= writeReg(0x0E, 0x80); // Ignore date
  ok &= writeReg(0x0F, 0x80); // Ignore weekday
  uint8_t ctrl2 = readReg(0x01);
  ok &= writeReg(0x01, (ctrl2 | 0x80) & ~0x40); // Set AIE (bit 7), clear AF (bit 6)
  return ok;
}

bool RV3028RTC::clearAlarmFlag() {
  uint8_t ctrl2 = readReg(0x01);
  return writeReg(0x01, ctrl2 & ~0x40); // Clear AF (bit 6)
}
