#include "sc7a20h.h"
#include <Wire.h>

static constexpr uint8_t REG_WHO_AM_I = 0x0F;
static constexpr uint8_t REG_CTRL0 = 0x1F;
static constexpr uint8_t REG_CTRL1 = 0x20;
static constexpr uint8_t REG_CTRL3 = 0x22;
static constexpr uint8_t REG_CTRL4 = 0x23;
static constexpr uint8_t REG_CTRL6 = 0x25;
static constexpr uint8_t REG_CLICK_CFG = 0x38;
static constexpr uint8_t REG_CLICK_SRC = 0x39;
static constexpr uint8_t REG_CLICK_COEFF1 = 0x3A;
static constexpr uint8_t REG_CLICK_COEFF2 = 0x3B;
static constexpr uint8_t REG_CLICK_COEFF3 = 0x3C;
static constexpr uint8_t REG_CLICK_COEFF4 = 0x3D;
static constexpr uint8_t REG_CLICK_THS = 0x3A;
static constexpr uint8_t REG_TIME_LIMIT = 0x3B;
static constexpr uint8_t REG_TIME_LATENCY = 0x3C;
static constexpr uint8_t REG_TIME_WINDOW = 0x3D;
static constexpr uint8_t REG_DIG_CTRL = 0x57;

static constexpr uint8_t WHO_SC7A20H = 0x11;
static constexpr uint8_t WHO_SC7A20H_ALT = 0x1F;
static constexpr uint8_t WHO_LIS2DH12 = 0x33;

bool SC7A20H::probe(uint8_t addr) {
  addr_ = 0;
  whoAmI_ = 0;
  Wire.beginTransmission(addr);
  if (Wire.endTransmission() != 0) return false;
  addr_ = addr;
  whoAmI_ = readReg(REG_WHO_AM_I);
  if (whoAmI_ == WHO_SC7A20H || whoAmI_ == WHO_SC7A20H_ALT || whoAmI_ == WHO_LIS2DH12) {
    return true;
  }
  addr_ = 0;
  whoAmI_ = 0;
  return false;
}

bool SC7A20H::begin() {
  // Rev A ties SC7A20H SDO (pin 1) floating -> 0x19. Also probe 0x18 in case SDO is later strapped low.
  return probe(0x19) || probe(0x18);
}

bool SC7A20H::writeReg(uint8_t reg, uint8_t val) {
  if (addr_ == 0) return false;
  Wire.beginTransmission(addr_);
  Wire.write(reg);
  Wire.write(val);
  return Wire.endTransmission() == 0;
}

uint8_t SC7A20H::readReg(uint8_t reg) {
  // One register per transaction: SC7A20H I2C auto-increment is unreliable.
  if (addr_ == 0) return 0;
  Wire.beginTransmission(addr_);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return 0;
  if (Wire.requestFrom(addr_, (uint8_t)1) != 1) return 0;
  return Wire.available() ? Wire.read() : 0;
}

bool SC7A20H::powerDown() {
  if (addr_ == 0 && !begin()) return false;
  return writeReg(REG_CTRL1, 0x00);
}

bool SC7A20H::configureDoubleTapWake() {
  if (addr_ == 0) return false;

  bool ok = true;
  // 100 Hz, low-power, XYZ enabled, +/-2 g. Click detection needs the sensor running in deep sleep.
  ok &= writeReg(REG_CTRL1, 0x5F);
  ok &= writeReg(REG_CTRL4, 0x80);          // BDU, FS=00 -> +/-2 g
  ok &= writeReg(REG_CTRL6, 0x02);          // H_LACTIVE=1 -> INT active LOW (matches GPIO wake)
  ok &= writeReg(REG_CTRL3, 0x80);          // I1_CLICK
  if (whoAmI_ != WHO_LIS2DH12) {
    ok &= writeReg(REG_CTRL0, 0x00);        // HR off, normal/low-power path
    ok &= writeReg(REG_DIG_CTRL, 0x04);     // disable internal I2C pull-ups; keep SDO pull-up
  }

  if (whoAmI_ == WHO_LIS2DH12) {
    // LIS2DH12 click map: ZD|YD|XD, latched threshold, time windows.
    ok &= writeReg(REG_CLICK_CFG, 0x2A);
    ok &= writeReg(REG_CLICK_THS, 0x80 | 0x12);
    ok &= writeReg(REG_TIME_LIMIT, 0x10);
    ok &= writeReg(REG_TIME_LATENCY, 0x20);
    ok &= writeReg(REG_TIME_WINDOW, 0x50);
  } else {
    // SC7A20H click map is not LIS2DH12-compatible at 0x38..0x3D.
    // Coefficients below are scaled for 100 Hz and +/-2 g; walnut-tap thresholds still need board tuning.
    // 0x3A: PRE_QT=00 (short quiet window at 100 Hz), PRE_NTH=010, SCTH1=100
    ok &= writeReg(REG_CLICK_COEFF1, 0x14);
    // 0x3B: QT_MT=01, SCTH2=100, SCTH1T=010
    ok &= writeReg(REG_CLICK_COEFF2, 0x62);
    // 0x3C: SCNTT=00, SCST=010 -> 20/ODR = 200 ms recovery at 100 Hz
    ok &= writeReg(REG_CLICK_COEFF3, 0x02);
    // 0x3D: SCMT=0010, MCNTH=2 double-tap
    ok &= writeReg(REG_CLICK_COEFF4, 0x22);
    ok &= writeReg(REG_CLICK_CFG, 0x1F);    // CLICK_SEL | LIR_CLICK | X/Y/Z enable
    delay(1);
    (void)readReg(REG_CLICK_SRC);
  }
  return ok;
}
