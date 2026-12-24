#pragma once
#include <Arduino.h>
#include "quotes_store.h"

enum class PortraitStyle : uint8_t {
  CLASSIC_BRAILLE = 0,
  FINE_ETCHING_4GRAY = 1,
};

struct DeviceConfig {
  uint8_t refreshHour = 5;        // Daily RTC wake hour (0..23), default 05:00
  PortraitStyle portraitStyle = PortraitStyle::CLASSIC_BRAILLE;
  bool tapWakeEnabled = true;
  bool wifiOtaEnabled = false;    // STRICTLY OFF by default (100% offline out of the box)
  String wifiSsid = "";
  String wifiPass = "";
  String otaManifestUrl = "https://omastoic.com/firmware/manifest.json";
  uint32_t quoteIndex = 0;
};

// Persists settings in ESP32 NVS, handles consumer /setup Web Serial JSON commands,
// and performs optional HTTPS OTA updates ONLY when wifiOtaEnabled == true.
class ConfigAndOTA {
public:
  void attachQuotes(QuotesStore* store) { quotes_ = store; }
  void load(DeviceConfig& cfg);
  void save(const DeviceConfig& cfg);
  void handleWebSerialSession(DeviceConfig& cfg, uint32_t windowMs = 60000);
  bool checkHttpsOtaIfEnabled(const DeviceConfig& cfg);

private:
  QuotesStore* quotes_ = nullptr;
};
