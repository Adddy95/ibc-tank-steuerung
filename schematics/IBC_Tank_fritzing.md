# Fritzing — Aufbauanleitung

> **Hinweis (ehrlich):** Eine valide binäre `.fzz`-Datei lässt sich ohne die Original-Part-Bibliothek
> von Fritzing nicht zuverlässig erzeugen (Parts werden über interne Modul-IDs referenziert). Daher
> hier eine **Nachbau-Anleitung** für Fritzing. Maßgeblich sind `schematic.svg` und `wiring_table.md`.

## Benötigte Parts in Fritzing

- Raspberry Pi Pico W (aus der Fritzing-Part-Bibliothek oder als generisches Modul mit 40 Pins)
- Generisches 4-Pin-Modul → A02YYUW (VCC, GND, TX, RX)
- Generisches Relais-/SSR-Modul (IN, GND, COM/NO)
- DC/DC-Step-Down (IN+/IN−, OUT+/OUT−)
- Magnetventil (als 2-Pin-Aktor)
- Diode 1N4007
- 12-V-Spannungsquelle (Battery/Power)

## Verbindungen (Breadboard-/Schematic-Ansicht)

1. **12 V+** → DC/DC IN+ **und** → SSR-Last-Eingang.
2. **12 V−/GND** → DC/DC IN− → gemeinsame Masseschiene.
3. **DC/DC 5V OUT+** → Pico **VBUS (Pin 40)**; **DC/DC OUT−** → Pico **GND (Pin 38)**.
4. **Pico 3V3 (Pin 36)** → A02YYUW **VCC**; **Pico GND** → A02YYUW **GND**.
5. **A02YYUW TX (gelb)** → Pico **GP1 (Pin 2)**.
6. **Pico GP15 (Pin 20)** → SSR **IN+**; **Pico GND** → SSR **IN−**.
7. **SSR-Last-Ausgang** → Magnetventil **+**; Magnetventil **−** → **GND**.
8. **1N4007** antiparallel zum Magnetventil (Kathode/Ring an **+**).

## Tipps

- In Fritzing alle Massen auf eine gemeinsame Schiene legen.
- Den A02YYUW-Weiß-Pin (Mode) offen lassen → Auto-Output-Modus.
- Für den SSR in Fritzing ein generisches Modul verwenden und die Pins entsprechend beschriften.
