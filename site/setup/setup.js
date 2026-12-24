(() => {
  let port = null;
  let writer = null;

  const connStatus = document.getElementById("conn-status");
  const updateStatus = document.getElementById("update-status");
  const prefsStatus = document.getElementById("prefs-status");
  const wifiStatus = document.getElementById("wifi-status");

  async function sendLine(line) {
    if (!writer) throw new Error("Connect your OmaStoic Desk over USB-C first.");
    const enc = new TextEncoder();
    await writer.write(enc.encode(line + "\n"));
  }

  async function startReader(readable) {
    const reader = readable.getReader();
    const dec = new TextDecoder();
    let buf = "";
    try {
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        let nl;
        while ((nl = buf.indexOf("\n")) >= 0) {
          const line = buf.slice(0, nl).trim();
          buf = buf.slice(nl + 1);
          if (!line) continue;
          if (line.startsWith("{") && connStatus) {
            connStatus.textContent = "Connected over USB-C. Device replied.";
          }
        }
      }
    } catch (_err) {
      // Port closed by the browser or unplugged cable.
    }
  }

  document.getElementById("btn-connect")?.addEventListener("click", async () => {
    if (!("serial" in navigator)) {
      connStatus.textContent = "Browser USB-C connection requires Chrome, Edge, or Brave.";
      return;
    }
    try {
      port = await navigator.serial.requestPort();
      await port.open({ baudRate: 115200 });
      writer = port.writable.getWriter();
      startReader(port.readable);
      connStatus.textContent = "Connected over USB-C.";
      await sendLine("GET_STATUS");
    } catch (err) {
      connStatus.textContent = "Connection cancelled or unavailable: " + err.message;
    }
  });

  document.getElementById("btn-usb-update")?.addEventListener("click", async () => {
    try {
      const res = await fetch("/firmware/manifest.json", { cache: "no-store" });
      if (!res.ok) throw new Error("Release manifest unavailable.");
      const manifest = await res.json();
      updateStatus.textContent = "Latest hosted release: v" + manifest.version + " (" + manifest.release_channel + "). Connect over USB-C to flash once Rev A binary is published.";
    } catch (err) {
      updateStatus.textContent = "Could not check release manifest: " + err.message;
    }
  });

  document.getElementById("prefs-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const hr = document.getElementById("refresh-hour").value;
      const st = document.getElementById("portrait-style").value;
      const tap = document.getElementById("tap-wake").value;
      await sendLine("SET_PREFS " + hr + " " + st + " " + tap);

      const pack = (document.getElementById("quote-pack")?.value || "")
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter(Boolean);
      if (pack.length) {
        await sendLine("CLEAR_QUOTES");
        for (const line of pack) {
          await sendLine("UPLOAD_QUOTE " + line);
        }
        prefsStatus.textContent = "Preferences and custom quotes sent to your OmaStoic Desk.";
      } else {
        prefsStatus.textContent = "Preferences sent to your OmaStoic Desk.";
      }
    } catch (err) {
      prefsStatus.textContent = err.message;
    }
  });

  document.getElementById("wifi-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const en = document.getElementById("wifi-enabled").value;
      const ssid = document.getElementById("wifi-ssid").value.trim();
      const pass = document.getElementById("wifi-pass").value;
      await sendLine("SET_WIFI_OTA " + en + " " + ssid + " " + pass);
      wifiStatus.textContent = en === "1"
        ? "Optional automatic Wi-Fi updates saved to device."
        : "Wi-Fi updates disabled — device stays 100% offline.";
    } catch (err) {
      wifiStatus.textContent = err.message;
    }
  });
})();
