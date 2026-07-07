# Inbetriebnahme & Kalibrierung

## 1. Firmware flashen

1. **MicroPython** auf den Pico W spielen (UF2 von micropython.org, BOOTSEL gedrückt einstecken).
2. Mit **Thonny** verbinden (Interpreter: „MicroPython (Raspberry Pi Pico)").
3. Den **kompletten Inhalt von `firmware/`** auf den Pico kopieren (so dass `main.py`,
   `config_default.json` und der Ordner `www/` im Stammverzeichnis des Pico liegen).
4. Pico neu starten. Beim ersten Start wird `config_default.json` automatisch nach `config.json`
   übernommen.

## 2. Mit dem Smartphone verbinden

1. Pico mit 12 V versorgen (über das fertige Setup). Der Pico spannt ein WLAN auf:
   **SSID `IBC-Tank`**, Passwort `tankwasser` (in `config_default.json` änderbar).
2. **QR-Code** zum Verbinden erzeugen: `py tools/make_qr.py` → `tools/wifi_qr.png` ausdrucken und
   am Tank anbringen. Scannen verbindet das Handy direkt mit dem Hotspot.
3. Dank **Captive Portal** öffnet sich die Steuerseite meist automatisch. Falls nicht, im Browser
   `http://192.168.4.1` aufrufen.

## 3. Kalibrierung (Geometrie)

Im Bereich **„Kalibrierung (Geometrie)"** eintragen:

- **Abstand Sensor → Tankboden (mm):** Distanz von der Sensor-Unterkante bis zum Tankboden bei
  *leerem* Tank. (Tipp: leeren Tank messen lassen — der angezeigte „Abstand Sensor→Wasser" entspricht
  diesem Wert.)
- **Füllhöhe „voll" (mm):** Wasserstandshöhe, die als „voll" gelten soll.
- **Volumen bei „voll" (L):** zugehöriges Volumen, z. B. `300`.

Daraus berechnet die Firmware live **mm → Liter → %**.

## 4. Schaltpunkte setzen

Im Bereich **„Schaltpunkte"** in **mm Wasserstand**:

- **Start (Füllen ab):** unterer Wasserstand, ab dem das Ventil öffnet.
- **Stop (Füllen bis):** oberer Wasserstand, bei dem gestoppt wird (muss > Start sein).

Unter den Feldern wird die Entsprechung in **% / L** angezeigt. Auf **„Einstellungen speichern"**
tippen — die Werte werden dauerhaft im Pico-Flash gespeichert.

## 5. Sicherheit

- **Sensor-Timeout (s):** Ohne gültigen Messwert über diese Zeit schließt das Ventil (Fail-safe).
- **Fortschritts-Überwachung:** Steigt der Pegel bei offenem Ventil im eingestellten *Fenster*
  (Standard 10 Min) nicht um den *Mindest-Anstieg* (Standard 10 mm), wird zwangsgestoppt und der
  Fehler `no_progress` gesetzt (z. B. Ventil klemmt oder kein Wasser). Das toleriert auch sehr
  langsames Befüllen — passend zur Osmoseanlage (~1,3 L/min ≈ 4 mm/Min).
- **Max. Füllzeit (s):** absolute Notbremse (Standard 5 h). Nur für den Extremfall gedacht.
- Fehler werden über **„Fehler quittieren"** in der UI zurückgesetzt.
- Bei Strom-/Steuerausfall schließt das **NC-Ventil** ohnehin automatisch.

> Tipp zur Einstellung: In der UI wird der Füllstand live in Litern angezeigt. Rate messen
> (z. B. Δ Liter über 10 Min) → daraus Pegelanstieg pro Fenster ableiten und den Mindest-Anstieg
> mit Reserve darunter wählen.

## 6. Funktionstest

1. Sensor abdecken/freigeben (oder Hand im Abstand bewegen) und in der UI den Live-Füllstand
   beobachten.
2. Start-/Stop-Werte testweise so setzen, dass das Ventil schaltet → **Onboard-LED** an = füllt.
3. Schnelles LED-Blinken = Fehler (siehe UI-Badge).

## Optional: OLED-Display (0,96" I²C)

Wird ein SSD1306-Display an **GP4 (SDA) / GP5 (SCL) / 3V3 / GND** angeschlossen, zeigt es
automatisch Füllstand (%, Liter), Wasserstand, einen Balken und den Status an; beim Start kurz
die WLAN-SSID und IP zum Verbinden. Ist kein Display gesteckt, läuft die Steuerung normal weiter
(oder in `config.json` mit `display_enabled: false` ganz abschalten). Der Treiber `ssd1306.py`
liegt bereits im `firmware/`-Ordner und wird beim Kopieren mit übertragen.

## Statusanzeigen (LEDs)

| LED | Bedeutung |
|-----|-----------|
| 🟢 grün (GP16) | Sensor misst sauber, alles ok |
| 🔴 rot (GP17) | Störung: Sensorausfall/Timeout oder Füllzeit-Fehler |
| 🔵 blau (GP18) | Ventil offen — Wasser läuft |
| Onboard-LED | Heartbeat (blinkt im Sekundentakt = Programm läuft) |

Grün und Rot wechseln sich ab (eines von beiden leuchtet). Blau leuchtet unabhängig davon,
sobald gefüllt wird — beim normalen Befüllen also **grün + blau** zusammen.
