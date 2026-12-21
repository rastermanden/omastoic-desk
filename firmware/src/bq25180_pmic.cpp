#include "bq25180_pmic.h"
#include <Wire.h>

bool BQ25180PMIC::begin() {
  Wire.beginTransmission(I2C_ADDR);
  return Wire.endTransmission() == 0;
}

bool BQ25180PMIC::isUsbPresent() {
  Wire.beginTransmission(I2C_ADDR);
  Wire.write(0x00); // STAT0
  if (Wire.endTransmission(false) != 0) return false;
  Wire.requestFrom(I2C_ADDR, (uint8_t)1);
  if (!Wire.available()) return false;
  return (Wire.read() & 0x01) != 0; // VIN_PGOOD_STAT
}

bool BQ25180PMIC::enterShipMode() {
  // SHIP_RST register (0x09): EN_RST_SHIP = 10b (Enter Ship Mode, ~15 nA quiescent)
  Wire.beginTransmission(I2C_ADDR);
  Wire.write(0x09);
  Wire.write(0x40);
  return Wire.endTransmission() == 0;
}
