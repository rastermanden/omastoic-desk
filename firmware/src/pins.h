#pragma once
// Exact 1:1 pin mapping for OmaStoic Desk Rev A (hardware/kicad/omastoic_desk.kicad_sch)

// I2C Bus (RV-8263-C7 @ 0x51, SC7A20H @ 0x19 with SDO floating; BQ25185 is standalone)
static constexpr int PIN_I2C_SDA      = 6;
static constexpr int PIN_I2C_SCL      = 7;

// Wake & Control Inputs (all RTC-wakeup capable, zero strapping pin conflicts)
static constexpr int PIN_BTN_USER     = 2;   // Rear flush solid-brass tactile switch (active LOW)
static constexpr int PIN_ACC_INT1     = 3;   // SC7A20H double-tap wake interrupt (active LOW)
static constexpr int PIN_RTC_INT      = 4;   // RV-8263-C7 daily alarm interrupt (active LOW, open-drain)

// E-Ink Power Gating (TPS22918 high-side load switch -> 0 uA EPD sleep draw)
static constexpr int PIN_EPD_PWR_EN   = 5;   // Active HIGH enables +3V3_EPD

// Battery Voltage Monitor (ADC1_CH0 via AO3401A P-MOSFET high-side switch)
static constexpr int PIN_BAT_ADC      = 0;   // ADC1_CH0 (never ADC2)
static constexpr int PIN_BAT_SENSE_EN = 10;  // Active LOW turns on Q2 divider

// Good Display GDEY0426T82 (SSD1677) 4-Wire SPI
static constexpr int PIN_EPD_SCK      = 18;
static constexpr int PIN_EPD_MOSI     = 19;
static constexpr int PIN_EPD_CS       = 20;
static constexpr int PIN_EPD_DC       = 21;
static constexpr int PIN_EPD_RST      = 22;
static constexpr int PIN_EPD_BUSY     = 23;
