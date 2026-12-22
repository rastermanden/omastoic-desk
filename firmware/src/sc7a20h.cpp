#include "sc7a20h.h"
#include <Wire.h>

static constexpr uint8_t REG_WHO_AM_I = 0x0F;
static constexpr uint8_t REG_CTRL1 = 0x20;
static constexpr uint8_t REG_CTRL3 = 0x22;
static constexpr uint8_t REG_CTRL4 = 0x23;
static constexpr uint8_t REG_CTRL6 = 0x25;
static constexpr uint8_t REG_CLICK_CFG = 0x38;
static constexpr uint8_t REG_CLICK_SRC = 0x39;
static constexpr uint8_t REG_CLICK_THS = 0x3A;
static constexpr uint8_t REG_TIME_LIMIT = 0x3B;
static constexpr uint8_t REG_TIME_LATENCY = 0x3C;
static constexpr uint8_t REG_TIME_WINDOW = 0x3D;
static constexpr uint8_t REG_CLICK_COEFF4 = 0x3D;

static constexpr uint8_t WHO_SC7A20H = 0x11;
static constexpr uint8_t WHO_SC7A20H_ALT = 0x1F;
static constexpr uint8_t WHO_LIS2DH12 = 0x33;

bool SC7A20H::probe(uint8_t addr) {
  Wire.beginTransmission(addr);
  if (Wire.endTransmission() != 0) return false;
  addr_ = addr;
  whoAmI_ = readReg(REG_WHO_AM_I);
  return whoAmI_ == WHO_SC7A20H || whoAmI_ == WHO_SC7A20H_ALT || whoAmI_ == WHO_LIS2DH12;
}

bool SC7A20H::begin() {
  // Rev A ties SC7A20H SDO (pin 1) floating -> 0x19. Also probe 0x18 in case SDO is later strapped low.
  return probe(0x19) || probe(0x18);
}

bool SC7A20H::writeReg(uint8_t reg, uint8_t val) {
  Wire.beginTransmission(addr_);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

uint8_t SC7A20H::readReg(uint8_t reg) {
  // One register per transaction: SC7A20H I2C auto-increment is unreliable.
  Wire.beginTransmission(addr_);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return 0;
  if (Wire.requestFrom(addr_, (uint8_t)1) != 1) return 0;
  return Wire.available() ? Wire.read() : 0;
}

bool SC7A20H::configureDoubleTapWake() {
  if (addr_ == 0) return false;

  bool ok = true;
  // 100 Hz, low-power, XYZ enabled. Click detection needs the sensor running in deep sleep.
  ok &= writeReg(REG_CTRL1, 0x5F);
  ok &= writeReg(REG_CTRL4, 0x80);          // BDU
  ok &= writeReg(REG_CTRL6, 0x02);          // H_LACTIVE=1 -> INT active LOW (matches GPIO wake)
  ok &= writeReg(REG_CTRL3, 0x80);          // I1_CLICK

  if (whoAmI_ == WHO_LIS2DH12) {
    // LIS2DH12 click map: ZD|YD|XD, latched threshold, time windows.
    ok &= writeReg(REG_CLICK_CFG, 0x2A);
    ok &= writeReg(REG_CLICK_THS, 0x80 | 0x12);
    ok &= writeReg(REG_TIME_LIMIT, 0x10);
    ok &= writeReg(REG_TIME_LATENCY, 0x20);
    ok &= writeReg(REG_TIME_WINDOW, 0x50);
  } else {
    // SC7A20H click map is not LIS2DH12-compatible at 0x38..0x3D.
    // Enable XYZ click, latch INT until CLICK_SRC is read, require the configured multi-click count.
    ok &= writeReg(REG_CLICK_CFG, 0x1F);    // CLICK_SEL | LIR_CLICK | X/Y/Z enable
    (void)readReg(REG_CLICK_SRC);
    ok &= writeReg(REG_CLICK_COEFF4, 0x52); // SCMT default-ish, MCNTH=2 double-tap
  }
  return ok;
}
