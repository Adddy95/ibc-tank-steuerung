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
- **Max. Füllzeit (s):** Watchdog — dauert ein Füllvorgang länger, wird zwangsgestoppt und ein
  Fehler gesetzt. Quittierung über **„Fehler quittieren"** in der UI.
- Bei Strom-/Steuerausfall schließt das **NC-Ventil** ohnehin automatisch.

## 6. Funktionstest

1. Sensor abdecken/freigeben (oder Hand im Abstand bewegen) und in der UI den Live-Füllstand
   beobachten.
2. Start-/Stop-Werte testweise so setzen, dass das Ventil schaltet → **Onboard-LED** an = füllt.
3. Schnelles LED-Blinken = Fehler (siehe UI-Badge).

## Statusanzeigen (LED)

| LED | Bedeutung |
|-----|-----------|
| aus | bereit / kein Füllen |
| an  | Ventil offen, füllt |
| blinkt | Fehler (z. B. Füllzeit-Watchdog) |
