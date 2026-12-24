#include "rv8263_rtc.h"
#include <Wire.h>

// RV-8263-C7 register map (Micro Crystal application manual):
//   00h Control1, 01h Control2, 04h..0Ah time, 0Bh..0Fh alarm, 11h Timer Mode.
// Control2: bit7 AIE, bit6 AF (write 0 clears), bit5 MI, bit4 HMI, bit3 TF, bits2:0 FD.
// Alarm AE_x bit7 = 1 disables that field. INT follows AF while AIE=1 and stays LOW until AF is cleared.

static constexpr uint8_t REG_CONTROL1 = 0x00;
static constexpr uint8_t REG_CONTROL2 = 0x01;
static constexpr uint8_t REG_SECONDS_ALARM = 0x0B;
static constexpr uint8_t REG_MINUTES_ALARM = 0x0C;
static constexpr uint8_t REG_HOURS_ALARM = 0x0D;
static constexpr uint8_t REG_DATE_ALARM = 0x0E;
static constexpr uint8_t REG_WEEKDAY_ALARM = 0x0F;
static constexpr uint8_t REG_TIMER_MODE = 0x11;

static constexpr uint8_t CTRL2_AIE = 1u << 7;
static constexpr uint8_t CTRL2_AF = 1u << 6;
static constexpr uint8_t CTRL2_MI = 1u << 5;
static constexpr uint8_t CTRL2_HMI = 1u << 4;
static constexpr uint8_t CTRL2_TF = 1u << 3;
static constexpr uint8_t CTRL2_FD_CLKOUT_LOW = 0x07;

static uint8_t toBcd(uint8_t v) { return (uint8_t)(((v / 10) << 4) | (v % 10)); }

bool RV8263RTC::begin() {
  Wire.beginTransmission(I2C_ADDR);
  if (Wire.endTransmission() != 0) return false;

  // 24-hour mode, oscillator running, compensation interrupt off.
  if (!writeReg(REG_CONTROL1, 0x00)) return false;
  // Timer disabled; keep 1/60 Hz source for lowest timer-block current.
  if (!writeReg(REG_TIMER_MODE, 0x18)) return false;
  // Leave alarm interrupt as previously configured; just make sure minute/half-minute IRQs stay off.
  uint8_t ctrl2 = readReg(REG_CONTROL2);
  ctrl2 &= (uint8_t)~(CTRL2_MI | CTRL2_HMI);
  ctrl2 = (uint8_t)((ctrl2 & (uint8_t)~0x07) | CTRL2_FD_CLKOUT_LOW);
  // Preserve AIE; clear AF/TF by writing 0 to those flag bits.
  ctrl2 &= (uint8_t)~(CTRL2_AF | CTRL2_TF);
  return writeReg(REG_CONTROL2, ctrl2);
}

bool RV8263RTC::writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(I2C_ADDR);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

uint8_t RV8263RTC::readReg(uint8_t reg) {
  Wire.beginTransmission(I2C_ADDR);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return 0;
  if (Wire.requestFrom(I2C_ADDR, (uint8_t)1) != 1) return 0;
  return Wire.available() ? Wire.read() : 0;
}

bool RV8263RTC::setDailyAlarm(uint8_t hour24, uint8_t minute) {
  bool ok = true;
  ok &= writeReg(REG_SECONDS_ALARM, 0x80);                 // AE_S = 1, ignore seconds
  ok &= writeReg(REG_MINUTES_ALARM, toBcd(minute) & 0x7F); // AE_M = 0
  ok &= writeReg(REG_HOURS_ALARM, toBcd(hour24) & 0x7F);   // AE_H = 0, 24-hour
  ok &= writeReg(REG_DATE_ALARM, 0x80);                    // AE_D = 1
  ok &= writeReg(REG_WEEKDAY_ALARM, 0x80);                 // AE_W = 1

  // Enable alarm IRQ, disable minute IRQs, force CLKOUT off, clear AF/TF so INT releases.
  uint8_t ctrl2 = CTRL2_AIE | CTRL2_FD_CLKOUT_LOW;
  ok &= writeReg(REG_CONTROL2, ctrl2);
  return ok;
}

bool RV8263RTC::clearAlarmFlag() {
  uint8_t ctrl2 = readReg(REG_CONTROL2);
  ctrl2 &= (uint8_t)~(CTRL2_AF | CTRL2_TF | CTRL2_MI | CTRL2_HMI);
  ctrl2 = (uint8_t)((ctrl2 & (uint8_t)~0x07) | CTRL2_FD_CLKOUT_LOW);
  return writeReg(REG_CONTROL2, ctrl2);
}

bool RV8263RTC::alarmFlagSet() {
  return (readReg(REG_CONTROL2) & CTRL2_AF) != 0;
}
