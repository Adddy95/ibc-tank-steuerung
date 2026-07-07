"""
control.py — Reine Regellogik der IBC-Tank-Befuellsteuerung.

Bewusst OHNE Hardware-Importe gehalten, damit dieses Modul 1:1 auf dem PC
(CPython) getestet werden kann (siehe tests/test_control.py) und unveraendert
auf dem Pico (MicroPython) laeuft.

Zeit-Einheit durchgaengig: Sekunden (now_s), Laengen in mm, Volumen in Liter.
"""


def clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value


def level_from_distance(distance_mm, sensor_to_bottom_mm):
    """Wasserstand (mm ueber Tankboden) aus gemessenem Abstand Sensor->Wasser."""
    return clamp(sensor_to_bottom_mm - distance_mm, 0, sensor_to_bottom_mm)


def liters_from_level(level_mm, full_level_mm, full_volume_l):
    """mm Wasserstand -> Liter (lineare Annahme: gerade IBC-Waende)."""
    if full_level_mm <= 0:
        return 0.0
    return clamp(level_mm, 0, full_level_mm) / full_level_mm * full_volume_l


def percent_from_level(level_mm, full_level_mm):
    """mm Wasserstand -> Fuellstand in Prozent."""
    if full_level_mm <= 0:
        return 0.0
    return clamp(level_mm / full_level_mm * 100.0, 0, 100.0)


# Default-Konfiguration (wird zur Laufzeit aus config.json ueberschrieben).
DEFAULT_CONFIG = {
    # Geometrie / Kalibrierung
    "sensor_to_bottom_mm": 1000,   # Abstand Sensorflaeche -> Tankboden
    "full_level_mm": 950,          # Wasserstand der als "voll" gilt
    "full_volume_l": 300,          # zugehoeriges Volumen in Liter
    # Schaltpunkte (in mm Wasserstand)
    "start_mm": 300,               # Fuellen startet wenn Stand <= start_mm
    "stop_mm": 900,                # Fuellen stoppt wenn Stand >= stop_mm
    # Plausibilitaet des Rohwerts (A02YYUW Blindzone ~30 mm, Reichweite ~4500 mm)
    "min_distance_mm": 30,
    "max_distance_mm": 4500,
    # Sicherheit
    "sensor_timeout_s": 10,        # kein gueltiger Messwert -> Ventil zu
    "max_fill_time_s": 18000,      # absolute Notbremse (5 h; langsame Osmose ~1,3 L/min)
    "progress_window_s": 600,      # Fortschritts-Fenster (10 Min)
    "progress_min_mm": 10,         # in diesem Fenster geforderter Pegelanstieg
    "switch_debounce": 3,          # geforderte aufeinanderfolgende Bestaetigungen
    # Aktorik
    "valve_active_high": True,     # SSR-Eingang active-high (False falls active-low)
}


class Controller:
    """Zustandsbehaftete Regelung mit Hysterese, Entprellung und Sicherheits-Logik."""

    def __init__(self, config=None, now_s=0):
        self.cfg = dict(DEFAULT_CONFIG)
        if config:
            self.cfg.update(config)
        self.valve_open = False
        self.fault = None          # gelatchter Fehler (z.B. "fill_timeout")
        self.warning = None        # transienter Hinweis (z.B. "sensor_timeout")
        self.level_mm = 0
        self.distance_mm = None
        self.last_valid_s = now_s
        self._have_reading = False  # erst nach erster gueltiger Messung regeln
        self._fill_start_s = None
        self._progress_ref_level = 0  # Referenz-Pegel fuer Fortschritts-Ueberwachung
        self._progress_ref_s = now_s
        self._pending = 0          # Entprell-Zaehler fuer Schaltwunsch

    # --- Konfiguration ---------------------------------------------------
    def update_config(self, new_cfg):
        self.cfg.update(new_cfg)

    def clear_fault(self):
        self.fault = None
        self._pending = 0

    # --- abgeleitete Anzeigewerte ---------------------------------------
    def liters(self):
        return liters_from_level(self.level_mm, self.cfg["full_level_mm"], self.cfg["full_volume_l"])

    def percent(self):
        return percent_from_level(self.level_mm, self.cfg["full_level_mm"])

    # --- Hauptschritt ----------------------------------------------------
    def update(self, distance_mm, now_s):
        """Einen Regelschritt ausfuehren. distance_mm darf None sein (kein Frame).

        Rueckgabe: gewuenschter Ventilzustand (True = offen/fuellen).
        """
        cfg = self.cfg
        self.warning = None

        valid = (
            distance_mm is not None
            and cfg["min_distance_mm"] <= distance_mm <= cfg["max_distance_mm"]
        )
        if valid:
            self.distance_mm = distance_mm
            self.level_mm = level_from_distance(distance_mm, cfg["sensor_to_bottom_mm"])
            self.last_valid_s = now_s
            self._have_reading = True

        # 0) Noch nie eine gueltige Messung gehabt -> nicht regeln (Fail-safe zu)
        if not self._have_reading:
            self.warning = "sensor_init"
            return self._set_valve(False)

        # 1) Sensor-Timeout -> Fail-safe schliessen (nicht gelatcht)
        if now_s - self.last_valid_s > cfg["sensor_timeout_s"]:
            self.warning = "sensor_timeout"
            return self._set_valve(False)

        # 2) Gelatchter Fehler -> geschlossen bleiben bis quittiert
        if self.fault is not None:
            return self._set_valve(False)

        # 3) Watchdog: absolute Notbremse + Fortschritts-Ueberwachung
        if self.valve_open and self._fill_start_s is not None:
            # 3a) Absolute Maximaldauer (letzter Notausschalter)
            if now_s - self._fill_start_s > cfg["max_fill_time_s"]:
                self.fault = "fill_timeout"
                return self._set_valve(False)
            # 3b) Steigt der Pegel trotz offenem Ventil? Sonst: klemmt/kein Wasser.
            if now_s - self._progress_ref_s >= cfg["progress_window_s"]:
                if self.level_mm - self._progress_ref_level < cfg["progress_min_mm"]:
                    self.fault = "no_progress"
                    return self._set_valve(False)
                # Fortschritt ok -> Fenster zuruecksetzen
                self._progress_ref_level = self.level_mm
                self._progress_ref_s = now_s

        # 4) Hysterese mit Entprellung
        if self.valve_open:
            want_open = self.level_mm < cfg["stop_mm"]
        else:
            want_open = self.level_mm <= cfg["start_mm"]

        if want_open != self.valve_open:
            self._pending += 1
            if self._pending >= cfg["switch_debounce"]:
                self._pending = 0
                if want_open:
                    self._fill_start_s = now_s
                    self._progress_ref_level = self.level_mm
                    self._progress_ref_s = now_s
                return self._set_valve(want_open)
        else:
            self._pending = 0

        return self.valve_open

    def _set_valve(self, open_state):
        if not open_state:
            self._fill_start_s = None
        self.valve_open = open_state
        return open_state

    def gpio_level(self):
        """Logischer GPIO-Pegel fuer das SSR (beruecksichtigt active-high/low)."""
        on = self.valve_open
        return on if self.cfg["valve_active_high"] else (not on)

    def led_states(self):
        """Status-LEDs: gruen = Messung ok, rot = Stoerung, blau = Ventil offen.

        - gruen an, solange ein gueltiger Messwert vorliegt und keine Stoerung anliegt
        - rot an bei Fehler (gelatcht) ODER Sensor-Problem (Timeout / noch keine Messung)
        - blau an, wenn das Ventil offen ist (Wasser laeuft) -- unabhaengig von gruen/rot
        """
        problem = (self.fault is not None) or (self.warning is not None) or (not self._have_reading)
        return {
            "green": not problem,
            "red": problem,
            "blue": self.valve_open,
        }

    # --- Status fuer die Web-API ----------------------------------------
    def status(self):
        return {
            "distance_mm": self.distance_mm,
            "level_mm": round(self.level_mm),
            "liters": round(self.liters(), 1),
            "percent": round(self.percent(), 1),
            "valve_open": self.valve_open,
            "fault": self.fault,
            "warning": self.warning,
            "start_mm": self.cfg["start_mm"],
            "stop_mm": self.cfg["stop_mm"],
            "sensor_to_bottom_mm": self.cfg["sensor_to_bottom_mm"],
            "full_level_mm": self.cfg["full_level_mm"],
            "full_volume_l": self.cfg["full_volume_l"],
            "sensor_timeout_s": self.cfg["sensor_timeout_s"],
            "max_fill_time_s": self.cfg["max_fill_time_s"],
            "progress_window_s": self.cfg["progress_window_s"],
            "progress_min_mm": self.cfg["progress_min_mm"],
        }
