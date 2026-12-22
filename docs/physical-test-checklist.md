# Physical Bring-Up & Pre-Checkout Test Checklist — OmaStoic Desk Rev A

**Gate Rule:** `paid_checkout_enabled` MUST remain `false` until Martin completes and signs off every item below on physical Rev A hardware.

## 1. Power & Battery Safety
- [ ] **PH 2.0 mm Battery Connector Polarity Check:** Confirm Pin 1 = `+BATT` (red) and Pin 2 = `GND` (black) on `J2` (`XY-S2B-PH-SM4-TB`) before plugging in the protected 2500 mAh LiPo cell (UN38.3 / IEC 62133 certified). Confirm the PH plug seats fully and the SMT joints wet on both signal pads and the two mounting tabs.
- [ ] **3.3 V Buck-Boost Regulation:** Measure `+3V3` at `TP5` across `3.0 V - 4.2 V` battery voltage (`TPS63802` target: `3.28-3.33 V`, ripple < 30 mV).
- [ ] **USB-C Charging & Thermal:** Plug in USB-C (5 V), verify `BQ25185DLHR` charges cleanly and terminates at 4.20 V with zero hot spots (> 45 C).
- [ ] **Ship Mode Verification:** Verify `BQ25185DLHR` battery-only quiescent current (< 500 nA) and clean power-path switchover on USB-C plug-in.
- [ ] **Whole-Board Deep Sleep (PPK2):** Measure full board deep sleep current on Nordic PPK2 with `TPS22918` OFF and Wi-Fi OFF — **Pass threshold: < 45 uA** (design target: ~38 uA).

## 2. E-Ink Display & Typography
- [ ] **4-Level Grayscale Crispness:** Verify `GDEY0426T82` (800x480, 219 PPI) renders both Classic Braille and 4-Gray Fine Etching portraits + serif citations cleanly in daylight and warm desk lamp light.
- [ ] **Zero Back-Powering:** Confirm `+3V3_EPD` drops to 0.00 V after `deepSleepAndCutRail()` with zero ghosting or SPI back-power leakage.
- [ ] **Refresh Timing:** Verify full 4-gray refresh completes in ~3.5-4.0 s without brownout at 3.1 V battery.

## 3. Controls, RTC & Browser `/setup`
- [ ] **Daily RTC Wake:** Verify `RV-8263-C7` wakes the MCU on `GPIO4` at the configured hour with clean daily alarm wake.
- [ ] **Rear Flush Brass Button & Tap Wake:** Confirm short press advances quote, 3 s hold enters `/setup` USB-C mode, and optional `SC7A20H` top-wood double-tap triggers cleanly without false desk-vibration wakes. Probe `U6` I2C (`WHO_AM_I` `0x11` or `0x1F` at address `0x19` with `SDO` floating) and confirm `INT1` idles high and pulses/latches low on a double-tap.
- [ ] **Browser `/setup` Round-Trip:** Test `/setup` in Chrome/Brave over USB-C: read status, change refresh hour + portrait style, upload a custom quote, verify NVS persistence across power cycle.
- [ ] **Optional Wi-Fi OTA:** Confirm Wi-Fi stays 100% OFF by default; enable optional Wi-Fi OTA on `/setup`, verify HTTPS manifest check works and Wi-Fi powers completely OFF afterward.

## 4. Solid American Walnut CNC & Industrial Design
- [ ] **Flush Glass Fit:** Measure AR cover glass to walnut face step — **Pass threshold: +/-0.10 mm** dead flush.
- [ ] **Finish & Grain:** Confirm 320-grit hand-sanded Rubio Monocoat Pure matte oil finish has zero gloss or plastic feel.
- [ ] **Weighted Anchor & Felt Base:** Confirm assembled weight (~386 g Standard / ~458 g Founder's Brass) stays completely planted during a top-wood double-tap and glides silently on charcoal wool felt.
- [ ] **Magnetic Rear Plate:** Confirm 4x N52 magnets hold the rear brass/aluminum plate securely during drop/shake test while allowing tool-free service access.

## Sign-Off
- **Reviewer:** Martin Bjærge Jensen
- **Rev A Unit Serial:** ____________________
- **Date:** ____________________
- **Ready to replace CAD visualizations with real photos & flip `paid_checkout_enabled = true`:** [ ] YES  [ ] NO
