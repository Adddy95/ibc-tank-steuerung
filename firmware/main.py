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

# --- Hardware-Pins -------------------------------------------------------
SSR_PIN = 15          # GP15 -> SSR-Steuereingang
SENSOR_UART = 0       # UART0
SENSOR_RX = 1         # GP1 <- A02YYUW TX (gelb)
SENSE_INTERVAL_S = 1  # Sensor-/Regeltakt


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

    start_ap(cfg)
    dns = CaptiveDNS(ip="192.168.4.1")
    web = WebServer(controller, on_config_change=persist)

    sensor = UltrasonicSensor(uart_id=SENSOR_UART, rx_pin=SENSOR_RX)
    valve = Pin(SSR_PIN, Pin.OUT)
    valve.value(0)                       # sicher ZU
    led = Pin("LED", Pin.OUT)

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
            # LED: an = fuellt, schnelles Blinken = Fehler, aus = idle
            if controller.fault:
                led.toggle()
            else:
                led.value(1 if controller.valve_open else 0)

        time.sleep_ms(20)


if __name__ == "__main__":
    main()
