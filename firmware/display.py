"""
display.py — OLED-Statusanzeige (SSD1306, 128x64, I2C).

- Zeigt Fuellstand (% gross), Liter, Wasserstand, Fortschrittsbalken und Status.
- Laeuft robust ohne Display: schlaegt die I2C-Init fehl, bleibt self.ok = False
  und alle Methoden tun nichts (die Steuerung laeuft normal weiter).

Die Layout-Funktion `status_lines()` ist hardwarefrei und damit testbar.
"""

# Kurze Klartexte fuer Stoerungen/Hinweise (max. ~14 Zeichen fuers Display)
_FAULT_TXT = {"fill_timeout": "Zeit-Notaus", "no_progress": "kein Anstieg"}
_WARN_TXT = {"sensor_timeout": "Sensor weg", "sensor_init": "Sensor init"}


def status_lines(status):
    """Reine Funktion: liefert die Textzeilen fuers Display (testbar)."""
    st_fault = status.get("fault")
    st_warn = status.get("warning")
    if st_fault:
        state = "! " + _FAULT_TXT.get(st_fault, st_fault)
    elif st_warn:
        state = "~ " + _WARN_TXT.get(st_warn, st_warn)
    elif status.get("valve_open"):
        state = "FUELLT"
    else:
        state = "BEREIT"
    return {
        "pct": "%d%%" % round(status.get("percent", 0)),
        "liters": "%.0f L" % status.get("liters", 0),
        "level": "Stand %d mm" % status.get("level_mm", 0),
        "state": state[:16],
    }


def _big_text(oled, text, x, y, scale=2):
    """Zeichnet Text vergroessert (framebuf hat nur die 8x8-Schrift)."""
    import framebuf

    w = len(text) * 8
    w8 = ((w + 7) // 8) * 8
    buf = bytearray(w8)
    fb = framebuf.FrameBuffer(buf, w8, 8, framebuf.MONO_HLSB)
    fb.text(text, 0, 0, 1)
    for i in range(w):
        for j in range(8):
            if fb.pixel(i, j):
                oled.fill_rect(x + i * scale, y + j * scale, scale, scale, 1)


class Display:
    WIDTH = 128
    HEIGHT = 64

    def __init__(self, sda_pin=4, scl_pin=5, addr=0x3C, i2c_id=0):
        self.ok = False
        try:
            from machine import I2C, Pin
            from ssd1306 import SSD1306_I2C

            i2c = I2C(i2c_id, sda=Pin(sda_pin), scl=Pin(scl_pin), freq=400000)
            self.oled = SSD1306_I2C(self.WIDTH, self.HEIGHT, i2c, addr=addr)
            self.ok = True
        except Exception as e:  # kein Display gesteckt -> ohne weiterlaufen
            print("Display nicht gefunden:", e)

    def splash(self, ssid, ip):
        if not self.ok:
            return
        o = self.oled
        o.fill(0)
        o.text("IBC-Tank", 0, 2, 1)
        o.text("WLAN:", 0, 24, 1)
        o.text(str(ssid)[:16], 0, 36, 1)
        o.text(str(ip), 0, 52, 1)
        o.show()

    def show(self, status):
        if not self.ok:
            return
        lines = status_lines(status)
        o = self.oled
        o.fill(0)
        _big_text(o, lines["pct"], 0, 0, 2)      # grosse Prozentzahl
        o.text(lines["liters"], 76, 4, 1)        # Liter oben rechts
        o.text(lines["level"], 0, 22, 1)
        pct = status.get("percent", 0)
        if pct < 0:
            pct = 0
        elif pct > 100:
            pct = 100
        o.rect(0, 34, 128, 9, 1)                 # Fortschrittsbalken
        o.fill_rect(0, 34, int(128 * pct / 100), 9, 1)
        o.text(lines["state"], 0, 52, 1)
        o.show()
