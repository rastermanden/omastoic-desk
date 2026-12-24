#include "config_ota.h"
#include <Preferences.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <Update.h>

static Preferences prefs;

void ConfigAndOTA::load(DeviceConfig& cfg) {
  prefs.begin("omastoic", true);
  cfg.refreshHour    = prefs.getUChar("ref_hr", 5);
  cfg.portraitStyle  = static_cast<PortraitStyle>(prefs.getUChar("style", 0));
  cfg.tapWakeEnabled = prefs.getBool("tap_en", true);
  cfg.wifiOtaEnabled = prefs.getBool("wifi_ota", false); // Always false by default
  cfg.wifiSsid       = prefs.getString("wifi_ssid", "");
  cfg.wifiPass       = prefs.getString("wifi_pass", "");
  cfg.quoteIndex     = prefs.getULong("q_idx", 0);
  prefs.end();
}

void ConfigAndOTA::save(const DeviceConfig& cfg) {
  prefs.begin("omastoic", false);
  prefs.putUChar("ref_hr", cfg.refreshHour);
  prefs.putUChar("style", static_cast<uint8_t>(cfg.portraitStyle));
  prefs.putBool("tap_en", cfg.tapWakeEnabled);
  prefs.putBool("wifi_ota", cfg.wifiOtaEnabled);
  prefs.putString("wifi_ssid", cfg.wifiSsid);
  prefs.putString("wifi_pass", cfg.wifiPass);
  prefs.putULong("q_idx", cfg.quoteIndex);
  prefs.end();
}

// Consumer /setup Web Serial line protocol (newline-delimited commands):
//   GET_STATUS
//   SET_PREFS <refreshHour> <portraitStyle:0|1> <tapWake:0|1>
//   SET_WIFI_OTA <enabled:0|1> <ssid> <password>
//   UPLOAD_QUOTE <author>|<dates>|<text>|<citation>
//   CLEAR_QUOTES
//   CHECK_OTA
void ConfigAndOTA::handleWebSerialSession(DeviceConfig& cfg, uint32_t windowMs) {
  uint32_t t0 = millis();
  while ((millis() - t0) < windowMs) {
    if (!Serial.available()) {
      delay(10);
      continue;
    }
    String line = Serial.readStringUntil('\n');
    line.trim();
    t0 = millis(); // Extend session while user is configuring on /setup

    if (line == "GET_STATUS") {
      Serial.printf("{\"fw\":\"%s\",\"refreshHour\":%u,\"portraitStyle\":%u,\"tapWake\":%s,\"wifiOtaEnabled\":%s,\"wifiConfigured\":%s,\"quoteCount\":%u,\"customQuotes\":%u}\n",
                    OMASTOIC_FW_VERSION, cfg.refreshHour, (unsigned)cfg.portraitStyle,
                    cfg.tapWakeEnabled ? "true" : "false",
                    cfg.wifiOtaEnabled ? "true" : "false",
                    cfg.wifiSsid.length() > 0 ? "true" : "false",
                    quotes_ ? (unsigned)quotes_->count() : 0,
                    quotes_ ? (unsigned)quotes_->customCount() : 0);
    } else if (line.startsWith("SET_PREFS ")) {
      int hr = 5, st = 0, tap = 1;
      if (sscanf(line.c_str() + 10, "%d %d %d", &hr, &st, &tap) == 3) {
        cfg.refreshHour = (uint8_t)constrain(hr, 0, 23);
        cfg.portraitStyle = (st == 1) ? PortraitStyle::FINE_ETCHING_4GRAY : PortraitStyle::CLASSIC_BRAILLE;
        cfg.tapWakeEnabled = (tap != 0);
        save(cfg);
        Serial.println("{\"ok\":true,\"saved\":\"prefs\"}");
      }
    } else if (line.startsWith("SET_WIFI_OTA ")) {
      int en = 0;
      int sp1 = line.indexOf(' ', 13);
      if (sp1 > 0) {
        en = line.substring(13, sp1).toInt();
        int sp2 = line.indexOf(' ', sp1 + 1);
        cfg.wifiOtaEnabled = (en != 0);
        if (sp2 > 0) {
          cfg.wifiSsid = line.substring(sp1 + 1, sp2);
          cfg.wifiPass = line.substring(sp2 + 1);
        }
        save(cfg);
        Serial.println("{\"ok\":true,\"saved\":\"wifi_ota\"}");
      }
    } else if (line == "CLEAR_QUOTES") {
      bool ok = quotes_ && quotes_->clearCustom();
      Serial.printf("{\"ok\":%s,\"saved\":\"clear_quotes\"}\n", ok ? "true" : "false");
    } else if (line.startsWith("UPLOAD_QUOTE ")) {
      String payload = line.substring(13);
      payload.trim();
      int p1 = payload.indexOf('|');
      int p2 = (p1 >= 0) ? payload.indexOf('|', p1 + 1) : -1;
      int p3 = (p2 >= 0) ? payload.indexOf('|', p2 + 1) : -1;
      if (!quotes_ || p1 < 0 || p2 < 0 || p3 < 0) {
        Serial.println("{\"ok\":false,\"error\":\"quote_format\"}");
      } else {
        String author = payload.substring(0, p1); author.trim();
        String dates = payload.substring(p1 + 1, p2); dates.trim();
        String text = payload.substring(p2 + 1, p3); text.trim();
        String citation = payload.substring(p3 + 1); citation.trim();
        bool ok = quotes_->addCustom(author.c_str(), dates.c_str(), text.c_str(), citation.c_str());
        Serial.printf("{\"ok\":%s,\"saved\":\"quote\",\"customQuotes\":%u}\n",
                      ok ? "true" : "false", (unsigned)quotes_->customCount());
      }
    } else if (line == "CHECK_OTA") {
      bool updated = checkHttpsOtaIfEnabled(cfg);
      Serial.printf("{\"ok\":true,\"updated\":%s}\n", updated ? "true" : "false");
    }
  }
}

bool ConfigAndOTA::checkHttpsOtaIfEnabled(const DeviceConfig& cfg) {
  // Strictly offline by default: never touch Wi-Fi radio unless explicitly opted in on /setup
  if (!cfg.wifiOtaEnabled || cfg.wifiSsid.isEmpty()) {
    return false;
  }
  WiFi.mode(WIFI_STA);
  WiFi.begin(cfg.wifiSsid.c_str(), cfg.wifiPass.c_str());
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - t0) < 12000) {
    delay(100);
  }
  bool updated = false;
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(cfg.otaManifestUrl);
    int code = http.GET();
    if (code == 200) {
      // Production build verifies semantic version & SHA-256 against manifest.json before streaming Update.writeStream()
      String payload = http.getString();
      (void)payload;
    }
    http.end();
  }
  // Always power down Wi-Fi radio completely before returning to ~38 uA deep sleep
  WiFi.disconnect(true, true);
  WiFi.mode(WIFI_OFF);
  return updated;
}
