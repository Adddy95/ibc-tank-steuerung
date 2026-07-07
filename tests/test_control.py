"""
Host-Tests (CPython) fuer die hardwarefreie Regellogik.
Ausfuehren:  py -m pytest tests/   (oder: py -m pytest tests/test_control.py)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "firmware"))

from control import (  # noqa: E402
    Controller, level_from_distance, liters_from_level, percent_from_level,
)
from sensor import parse_frame, median  # noqa: E402
from display import status_lines  # noqa: E402


BASE = {
    "sensor_to_bottom_mm": 1000,
    "full_level_mm": 1000,
    "full_volume_l": 300,
    "start_mm": 300,
    "stop_mm": 900,
    "sensor_timeout_s": 10,
    "max_fill_time_s": 5,
    "switch_debounce": 1,
}


# --- Umrechnungen --------------------------------------------------------
def test_level_from_distance_clamps():
    assert level_from_distance(800, 1000) == 200
    assert level_from_distance(1200, 1000) == 0      # unter Boden -> 0
    assert level_from_distance(-50, 1000) == 1000    # ueber Sensor -> max


def test_liters_and_percent():
    assert liters_from_level(500, 1000, 300) == 150.0
    assert percent_from_level(250, 1000) == 25.0
    assert percent_from_level(2000, 1000) == 100.0   # Deckelung
    assert liters_from_level(100, 0, 300) == 0.0     # Division durch 0 abgefangen


# --- Hysterese -----------------------------------------------------------
def test_fills_below_start_and_stops_at_stop():
    c = Controller(BASE, now_s=0)
    # Stand 200 (<=300) -> Fuellen startet
    assert c.update(800, 0) is True
    assert c.valve_open is True
    # Stand 800 (<900) -> bleibt offen
    assert c.update(200, 1) is True
    # Stand 950 (>=900) -> stoppt
    assert c.update(50, 2) is False
    assert c.valve_open is False


def test_hysteresis_no_chatter_between_setpoints():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)                 # oeffnet (Stand 200)
    # Stand 500 liegt zwischen start(300) und stop(900): offen bleibt offen
    assert c.update(500, 1) is True
    # Geschlossen gestartet bei Stand 500 wuerde NICHT oeffnen:
    c2 = Controller(BASE, now_s=0)
    assert c2.update(500, 0) is False


def test_debounce_requires_consecutive_confirmations():
    cfg = dict(BASE, switch_debounce=3)
    c = Controller(cfg, now_s=0)
    assert c.update(800, 0) is False   # 1. Bestaetigung
    assert c.update(800, 1) is False   # 2.
    assert c.update(800, 2) is True    # 3. -> schaltet


# --- Sicherheit ----------------------------------------------------------
def test_sensor_timeout_closes_valve():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)                   # offen
    assert c.valve_open is True
    res = c.update(None, 20)           # 20s ohne gueltigen Wert (Timeout 10s)
    assert res is False
    assert c.warning == "sensor_timeout"


def test_fill_watchdog_latches_fault():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)                   # oeffnet, fill_start=0
    res = c.update(800, 10)            # 10s > max_fill_time 5s
    assert res is False
    assert c.fault == "fill_timeout"
    # bleibt zu, auch wenn Fuellbedarf besteht
    assert c.update(800, 11) is False
    c.clear_fault()
    assert c.fault is None
    assert c.update(800, 12) is True   # nach Quittierung wieder normal


def test_no_progress_fault_when_level_stalls():
    cfg = dict(BASE, max_fill_time_s=100000, progress_window_s=5, progress_min_mm=10)
    c = Controller(cfg, now_s=0)
    c.update(800, 0)                   # oeffnet, Stand 200, Referenz gesetzt
    assert c.valve_open is True
    res = c.update(800, 6)             # Stand unveraendert, Fenster (5s) vorbei -> kein Fortschritt
    assert res is False
    assert c.fault == "no_progress"


def test_progress_ok_keeps_filling():
    cfg = dict(BASE, max_fill_time_s=100000, progress_window_s=5, progress_min_mm=10)
    c = Controller(cfg, now_s=0)
    c.update(800, 0)                   # Stand 200, oeffnet
    res = c.update(750, 6)             # Stand 250 -> +50 mm > 10 mm -> ok, bleibt offen
    assert res is True
    assert c.fault is None


def test_invalid_distance_ignored():
    c = Controller(BASE, now_s=0)
    # ausserhalb Plausibilitaet (max 4500) -> kein Level-Update, kein Schalten
    assert c.update(99999, 0) is False
    assert c.distance_mm is None


# --- Aktorik-Logik -------------------------------------------------------
def test_gpio_level_respects_active_low():
    c = Controller(dict(BASE, valve_active_high=True), now_s=0)
    c.valve_open = True
    assert c.gpio_level() is True
    c2 = Controller(dict(BASE, valve_active_high=False), now_s=0)
    c2.valve_open = True
    assert c2.gpio_level() is False


# --- Status-LEDs ---------------------------------------------------------
def test_leds_red_before_first_reading():
    c = Controller(BASE, now_s=0)
    leds = c.led_states()
    assert leds == {"green": False, "red": True, "blue": False}


def test_leds_green_when_measuring_ok_idle():
    c = Controller(BASE, now_s=0)
    c.update(500, 0)                 # gueltiger Wert, Stand 500 (zwischen start/stop) -> zu
    assert c.valve_open is False
    assert c.led_states() == {"green": True, "red": False, "blue": False}


def test_leds_green_and_blue_while_filling():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)                 # Stand 200 -> Ventil oeffnet
    assert c.valve_open is True
    assert c.led_states() == {"green": True, "red": False, "blue": True}


def test_leds_red_on_sensor_timeout():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)
    c.update(None, 20)               # Sensor-Timeout -> Stoerung, Ventil zu
    assert c.led_states() == {"green": False, "red": True, "blue": False}


def test_leds_red_on_fault():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)
    c.update(800, 10)                # Fuellzeit-Watchdog -> fault
    assert c.fault == "fill_timeout"
    leds = c.led_states()
    assert leds["red"] is True and leds["green"] is False


# --- Sensor-Parser -------------------------------------------------------
def test_parse_frame_valid_and_invalid():
    # Abstand 500 mm
    frame = bytes([0xFF, 500 // 256, 500 % 256, (0xFF + 1 + 244) & 0xFF])
    assert parse_frame(frame) == 500
    # falsche Checksumme
    assert parse_frame(bytes([0xFF, 1, 244, 0x00])) is None
    # falscher Header
    assert parse_frame(bytes([0x00, 1, 244, 244])) is None


def test_median():
    assert median([3, 1, 2]) == 2
    assert median([4, 1, 3, 2]) == 2.5


# --- Display-Layout ------------------------------------------------------
def test_status_lines_filling():
    c = Controller(BASE, now_s=0)
    c.update(800, 0)                 # Stand 200 -> fuellt
    lines = status_lines(c.status())
    assert lines["state"] == "FUELLT"
    assert lines["pct"].endswith("%")
    assert lines["liters"].endswith("L")
    assert lines["level"].startswith("Stand ")


def test_status_lines_idle_and_fault():
    c = Controller(BASE, now_s=0)
    c.update(500, 0)                 # gueltig, zwischen start/stop -> zu
    assert status_lines(c.status())["state"] == "BEREIT"
    c.update(800, 0)                 # oeffnet
    c.update(800, 10)                # Fuellzeit-Watchdog -> fault
    line = status_lines(c.status())["state"]
    assert line.startswith("!") and len(line) <= 16


def test_status_lines_truncates_to_16():
    for st in ["FUELLT", "BEREIT", "! kein Anstieg", "~ Sensor weg"]:
        assert len(st) <= 16
