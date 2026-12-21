#include <Arduino.h>
#include <Wire.h>
#include <esp_sleep.h>
#include "pins.h"
#include "ssd1677_epd.h"
#include "rv3028_rtc.h"
#include "bq25180_pmic.h"
#include "quotes_data.h"
#include "config_ota.h"

static SSD1677Display epd;
static RV3028RTC rtc;
static BQ25180PMIC pmic;
static ConfigAndOTA cfgOta;
static uint8_t framebuffer[SSD1677Display::FB_2BPP_BYTES];

static float readBatteryVoltage() {
  pinMode(PIN_BAT_SENSE_EN, OUTPUT);
  digitalWrite(PIN_BAT_SENSE_EN, LOW); // Enable Q2 (AO3401A P-MOSFET)
  delay(2);
  uint32_t mv = analogReadMilliVolts(PIN_BAT_ADC); // Factory eFuse calibrated ADC1_CH0
  digitalWrite(PIN_BAT_SENSE_EN, HIGH); // Cut divider -> 0 uA sleep draw
  return (mv * 2.0f) / 1000.0f;
}

static void renderMuseumCard(const StoicQuote& q, PortraitStyle style) {
  // Fill 4-gray framebuffer with matte paper white (0b11)
  memset(framebuffer, 0xFF, sizeof(framebuffer));
  // Left column (X=40..310): Braille or 4-Gray Etching portrait + Museum label (author & dates)
  // Right column (X=360..760): Wrapped serif passage + exact citation
  // (Full bitmap glyph & braille renderer links to SPIFFS /fonts & /art assets.)
  (void)q;
  (void)style;
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);

  DeviceConfig cfg;
  cfgOta.load(cfg);

  pinMode(PIN_BTN_USER, INPUT_PULLUP);
  bool heldForSetup = false;
  if (digitalRead(PIN_BTN_USER) == LOW) {
    uint32_t t0 = millis();
    while (digitalRead(PIN_BTN_USER) == LOW && (millis() - t0) < 3000) delay(20);
    heldForSetup = (millis() - t0) >= 2800;
  }

  // Enter interactive /setup Web Serial configuration if rear brass button held 3 s or USB host connects
  if (heldForSetup || (pmic.begin() && pmic.isUsbPresent() && Serial)) {
    cfgOta.handleWebSerialSession(cfg, 60000);
  }

  // Advance daily quote and refresh 4.26" 219 PPI 4-gray E-Ink
  cfg.quoteIndex = (cfg.quoteIndex + 1) % BUNDLED_QUOTE_COUNT;
  cfgOta.save(cfg);

  const StoicQuote& q = BUNDLED_QUOTES[cfg.quoteIndex];
  renderMuseumCard(q, cfg.portraitStyle);

  epd.powerOn();
  epd.init4Gray();
  epd.display4Gray(framebuffer);
  epd.deepSleepAndCutRail(); // Cuts +3V3_EPD via TPS22918

  // Optional HTTPS OTA check ONLY if owner explicitly enabled Wi-Fi OTA on /setup
  cfgOta.checkHttpsOtaIfEnabled(cfg);

  // Schedule next daily wake on RV-3028-C7 (45 nA)
  if (rtc.begin()) {
    rtc.setDailyAlarm(cfg.refreshHour, 0);
  }

  (void)readBatteryVoltage();

  // Configure GPIO deep-sleep wakeup (RTC INT, rear brass button, optional LIS2DH12 tap)
  uint64_t wakeMask = (1ULL << PIN_BTN_USER) | (1ULL << PIN_RTC_INT);
  if (cfg.tapWakeEnabled) wakeMask |= (1ULL << PIN_ACC_INT1);
  esp_deep_sleep_enable_gpio_wakeup(wakeMask, ESP_GPIO_WAKEUP_GPIO_LOW);
  esp_deep_sleep_start(); // Whole-board target: ~38 uA
}

void loop() {}
