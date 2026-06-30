"""
storage.py — Laden/Speichern der Konfiguration als JSON im Pico-Flash.

Beim ersten Start wird config_default.json nach config.json kopiert.
Funktioniert auf MicroPython und CPython (nur `json`/`os`).
"""
import json

CONFIG_FILE = "config.json"
DEFAULT_FILE = "config_default.json"


def _exists(path):
    try:
        open(path).close()
        return True
    except OSError:
        return False


def load_config():
    """Liest config.json; faellt auf config_default.json zurueck."""
    path = CONFIG_FILE if _exists(CONFIG_FILE) else DEFAULT_FILE
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    """Schreibt die Konfiguration atomar-ish nach config.json."""
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cfg, f)
    try:
        import os

        os.remove(CONFIG_FILE)
    except OSError:
        pass
    try:
        import os

        os.rename(tmp, CONFIG_FILE)
    except OSError:
        # Fallback: direkt schreiben
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f)
