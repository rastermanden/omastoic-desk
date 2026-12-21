#include "ssd1677_epd.h"
#include "pins.h"
#include <Arduino.h>
#include <SPI.h>

void SSD1677Display::powerOn() {
  pinMode(PIN_EPD_PWR_EN, OUTPUT);
  digitalWrite(PIN_EPD_PWR_EN, HIGH); // Enable TPS22918 (+3V3_EPD)
  delay(10);
  pinMode(PIN_EPD_CS, OUTPUT);
  pinMode(PIN_EPD_DC, OUTPUT);
  pinMode(PIN_EPD_RST, OUTPUT);
  pinMode(PIN_EPD_BUSY, INPUT);
  digitalWrite(PIN_EPD_CS, HIGH);
  SPI.begin(PIN_EPD_SCK, -1, PIN_EPD_MOSI, PIN_EPD_CS);
  SPI.beginTransaction(SPISettings(10000000, MSBFIRST, SPI_MODE0));
}

void SSD1677Display::powerOff() {
  SPI.endTransaction();
  SPI.end();
  // Drive SPI lines LOW before cutting TPS22918 to prevent back-powering through ESD diodes
  for (int pin : {PIN_EPD_SCK, PIN_EPD_MOSI, PIN_EPD_CS, PIN_EPD_DC, PIN_EPD_RST}) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  digitalWrite(PIN_EPD_PWR_EN, LOW); // Cut +3V3_EPD completely (<0.5 uA TPS22918 off-state)
}

void SSD1677Display::sendCommand(uint8_t cmd) {
  digitalWrite(PIN_EPD_DC, LOW);
  digitalWrite(PIN_EPD_CS, LOW);
  SPI.transfer(cmd);
  digitalWrite(PIN_EPD_CS, HIGH);
}

void SSD1677Display::sendData(uint8_t data) {
  digitalWrite(PIN_EPD_DC, HIGH);
  digitalWrite(PIN_EPD_CS, LOW);
  SPI.transfer(data);
  digitalWrite(PIN_EPD_CS, HIGH);
}

void SSD1677Display::waitBusy(uint32_t timeoutMs) {
  uint32_t t0 = millis();
  while (digitalRead(PIN_EPD_BUSY) == HIGH && (millis() - t0) < timeoutMs) {
    delay(5);
  }
}

void SSD1677Display::init4Gray() {
  digitalWrite(PIN_EPD_RST, LOW);
  delay(10);
  digitalWrite(PIN_EPD_RST, HIGH);
  delay(10);
  waitBusy();

  sendCommand(0x12); // SWRESET
  waitBusy();
  sendCommand(0x0C); // Booster soft-start control
  sendData(0xAE); sendData(0xC7); sendData(0xC3); sendData(0xC0); sendData(0x80);
  sendCommand(0x01); // Driver output control (480 lines)
  sendData((HEIGHT - 1) & 0xFF);
  sendData(((HEIGHT - 1) >> 8) & 0x03);
  sendData(0x02);
  sendCommand(0x11); // Data entry mode: X inc, Y inc
  sendData(0x03);
  sendCommand(0x44); // Set RAM X address start/end (0..799)
  sendData(0x00); sendData(0x00);
  sendData((WIDTH - 1) & 0xFF); sendData(((WIDTH - 1) >> 8) & 0x03);
  sendCommand(0x45); // Set RAM Y address start/end (0..479)
  sendData(0x00); sendData(0x00);
  sendData((HEIGHT - 1) & 0xFF); sendData(((HEIGHT - 1) >> 8) & 0x03);
  sendCommand(0x3C); // Border waveform
  sendData(0x01);
  sendCommand(0x18); // Internal temperature sensor
  sendData(0x80);
}

void SSD1677Display::display4Gray(const uint8_t* fb2bpp) {
  // Split 2-bit-per-pixel grayscale framebuffer into SSD1677 BW (0x24) and RED (0x26) bitplanes
  const size_t planeBytes = (WIDTH * HEIGHT) / 8;
  sendCommand(0x4E); sendData(0x00); sendData(0x00);
  sendCommand(0x4F); sendData(0x00); sendData(0x00);
  sendCommand(0x24); // Bitplane 0 (MSB)
  for (size_t i = 0; i < planeBytes; ++i) {
    uint8_t b = 0;
    for (int px = 0; px < 8; ++px) {
      size_t idx = i * 8 + px;
      uint8_t g = (fb2bpp[idx >> 2] >> ((3 - (idx & 3)) * 2)) & 0x03;
      if (g & 0x02) b |= (1u << (7 - px));
    }
    sendData(b);
  }
  sendCommand(0x4E); sendData(0x00); sendData(0x00);
  sendCommand(0x4F); sendData(0x00); sendData(0x00);
  sendCommand(0x26); // Bitplane 1 (LSB)
  for (size_t i = 0; i < planeBytes; ++i) {
    uint8_t b = 0;
    for (int px = 0; px < 8; ++px) {
      size_t idx = i * 8 + px;
      uint8_t g = (fb2bpp[idx >> 2] >> ((3 - (idx & 3)) * 2)) & 0x03;
      if (g & 0x01) b |= (1u << (7 - px));
    }
    sendData(b);
  }
  sendCommand(0x22); // Display Update Control 2 (4-gray LUT)
  sendData(0xC7);
  sendCommand(0x20); // Master Activation
  waitBusy();
}

void SSD1677Display::deepSleepAndCutRail() {
  sendCommand(0x10); // Deep sleep mode 1
  sendData(0x01);
  delay(20);
  powerOff();
}
