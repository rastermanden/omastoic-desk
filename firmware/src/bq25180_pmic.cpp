#include "bq25180_pmic.h"
#include <Arduino.h>

// BQ25185DLHR is standalone (non-I2C); USB-C presence is detected via native USB CDC host state.
bool BQ25180PMIC::isUsbPresent() {
  return (bool)Serial;
}
