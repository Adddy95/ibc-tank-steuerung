"""
main.py — Einstiegspunkt der IBC-Tank-Steuerung auf dem Raspberry Pi Pico W.

Ablauf:
  1. Konfiguration laden (config.json / config_default.json)
  2. WLAN-Access-Point starten (eigener Hotspot)
  3. Captive-DNS + Webserver starten
  4. Endlosschleife: Sensor lesen -> Regelung -> Ventil/LED setzen,
     dazwischen DNS- und Web-Anfragen bedienen.

Ventil ist beim Boot sicher ZU (NC-Ventil + GPIO low).
"""
import time

import network
from machine import Pin

import storage
from control import Controller
from sensor import UltrasonicSensor
from captive import CaptiveDNS
from webserver import WebServer
from display import Display

# --- Hardware-Pins -------------------------------------------------------
SSR_PIN = 15          # GP15 -> SSR-Steuereingang
SENSOR_UART = 0       # UART0
SENSOR_RX = 1         # GP1 <- A02YYUW TX (gelb)
SENSE_INTERVAL_S = 1  # Sensor-/Regeltakt
# Status-LED-Pins (Defaults; per config.json ueberschreibbar):
#   gruen = Messung ok | rot = Stoerung | blau = Ventil offen / Wasser laeuft


def start_ap(cfg):
    ap = network.WLAN(network.AP_IF)
    ap.config(essid=cfg.get("ap_ssid", "IBC-Tank"),
              password=cfg.get("ap_password", "tankwasser"))
    ap.active(True)
    # Auf AP-Hochlauf warten
    for _ in range(20):
        if ap.active():
            break
        time.sleep(0.2)
    print("AP aktiv:", ap.ifconfig())
    return ap


def main():
    cfg = storage.load_config()
    controller = Controller(cfg, now_s=time.time())

    def persist(new_cfg):
        storage.save_config(new_cfg)

    ap = start_ap(cfg)
    dns = CaptiveDNS(ip="192.168.4.1")
    web = WebServer(controller, on_config_change=persist)

    sensor = UltrasonicSensor(uart_id=SENSOR_UART, rx_pin=SENSOR_RX)
    valve = Pin(SSR_PIN, Pin.OUT)
    valve.value(0)                       # sicher ZU

    # Status-LEDs (Pins aus config, mit Defaults)
    led_green = Pin(cfg.get("led_green_pin", 16), Pin.OUT)
    led_red = Pin(cfg.get("led_red_pin", 17), Pin.OUT)
    led_blue = Pin(cfg.get("led_blue_pin", 18), Pin.OUT)
    led_board = Pin("LED", Pin.OUT)      # Onboard: Heartbeat = "Programm laeuft"

    # OLED-Display (optional; laeuft ohne Display einfach weiter)
    display = None
    if cfg.get("display_enabled", True):
        display = Display(sda_pin=cfg.get("display_sda_pin", 4),
                          scl_pin=cfg.get("display_scl_pin", 5),
                          addr=cfg.get("display_addr", 0x3C))
        display.splash(cfg.get("ap_ssid", "IBC-Tank"), ap.ifconfig()[0])

    last_sense = 0
    while True:
        # Netzwerk haeufig bedienen (responsives UI)
        dns.poll()
        web.poll()

        now = time.time()
        if now - last_sense >= SENSE_INTERVAL_S:
            last_sense = now
            distance = sensor.read_distance_mm()
            controller.update(distance, now)
            valve.value(1 if controller.gpio_level() else 0)

            leds = controller.led_states()
            led_green.value(1 if leds["green"] else 0)
            led_red.value(1 if leds["red"] else 0)
            led_blue.value(1 if leds["blue"] else 0)
            led_board.toggle()           # Heartbeat im Sekundentakt
            if display:
                display.show(controller.status())

        time.sleep_ms(20)


if __name__ == "__main__":
    main()
