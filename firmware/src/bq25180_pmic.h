#pragma once
#include <stdint.h>

// TI BQ25185DLHR standalone 1-cell power-path LiPo charger (resistor-set 4.20 V / 300 mA ISET, 500 mA ILIM)
class BQ25180PMIC {
public:
  bool begin() { return true; }
  bool isUsbPresent();
  bool enterShipMode() { return true; }
};
