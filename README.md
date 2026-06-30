# IBC-Tank — Automatische Befüllsteuerung (Raspberry Pi Pico W)

Automatische Füllstandsregelung für einen 300 L IBC-Tank (VE-Wasser). Ein **Raspberry Pi Pico W**
misst den Füllstand per **A02YYUW-Ultraschallsensor (UART)** und schaltet ein **12 V Magnetventil
(Normally Closed)** über ein **DC-SSR**. Bedienung, Schaltpunkte und Kalibrierung erfolgen über eine
vom Pico gehostete **Smartphone-Weboberfläche** (Verbindung per QR-Code, eigener WLAN-Hotspot mit
Captive Portal).

## Funktionsweise

- Tank füllt automatisch, sobald der Wasserstand **≤ Start** fällt, und stoppt bei **≥ Stop**
  (Hysterese, kein Ventil-Flattern).
- Schaltpunkte werden in **mm** gesetzt; der Füllstand wird in **Liter und %** angezeigt.
- Sicherheits-Logik: Sensor-Timeout (Fail-safe zu), Füllzeit-Watchdog, Plausibilitätsprüfung,
  Entprellung, „erst ab erster gültiger Messung schalten".

## Projektstruktur

```
firmware/    MicroPython-Code für den Pico (1:1 auf den Pico kopieren)
schematics/  Schaltplan in 4 Formaten (SVG, Tabelle, KiCad, Fritzing-Anleitung)
docs/        Stückliste (BOM) + Inbetriebnahme-/Kalibrieranleitung
tools/       make_qr.py (WLAN-QR), gen_kicad.py (KiCad-Schaltplan erzeugen)
tests/       Host-Tests der Regellogik (pytest, ohne Hardware)
```

## Schnellstart

1. **Hardware** nach `schematics/schematic.svg` + `schematics/wiring_table.md` aufbauen.
2. **MicroPython** auf den Pico flashen, dann Inhalt von `firmware/` auf den Pico kopieren (Thonny).
3. Pico mit 12 V versorgen → WLAN **`IBC-Tank`** erscheint.
4. `py tools/make_qr.py` → `tools/wifi_qr.png` ausdrucken, am Tank anbringen, mit dem Handy scannen.
5. In der Weboberfläche Geometrie kalibrieren und Schaltpunkte setzen
   (siehe `docs/inbetriebnahme.md`).

## Entwicklung / Tests (am PC)

```bash
py -m pip install pytest
py -m pytest tests/          # Regellogik testen (control.py, sensor-Parser)
```

Die Regellogik in `firmware/control.py` ist bewusst hardwarefrei und damit auf dem PC testbar.

## Lizenz

MIT — siehe [LICENSE](LICENSE). Nutzung, Änderung und Weitergabe sind frei, solange der
Copyright-Hinweis erhalten bleibt.

## ⚠️ Wichtig zum SSR

Das Ventil ist **12 V DC**. Es **muss** ein **DC-taugliches** SSR verwendet werden — TRIAC-basierte
AC-SSR schalten DC nicht ab. Alternativen: Logic-Level-MOSFET (IRLZ44N) oder mechanisches
Relais-Modul, jeweils mit Freilaufdiode (1N4007). Details in `docs/BOM.md`.
