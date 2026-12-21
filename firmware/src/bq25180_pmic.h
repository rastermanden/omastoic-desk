#pragma once
#include <stdint.h>

// TI BQ25180 I2C LiPo Charger (15 nA ship mode, JEITA NTC monitoring)
class BQ25180PMIC {
public:
  static constexpr uint8_t I2C_ADDR = 0x6A;
  bool begin();
  bool enterShipMode();
  bool isUsbPresent();
};
