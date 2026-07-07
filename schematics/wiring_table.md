# Verdrahtungstabelle — IBC-Tank Steuerung

Maßgebliche, eindeutige Pin-zu-Pin-Verbindungen (ergänzt den `schematic.svg`).

## Versorgung (Power)

| Von | Pin | Nach | Pin | Netz | Farbe |
|-----|-----|------|-----|------|-------|
| 12V Netzteil | +12V | DC/DC Konverter | 12V IN (+) | +12V | rot |
| 12V Netzteil | +12V | SSR-Modul | Last-Eingang (+12V) | +12V | rot |
| 12V Netzteil | GND  | DC/DC Konverter | GND (−) | GND | schwarz/grau |
| 12V Netzteil | GND  | gemeinsame Masse | (Sammelschiene) | GND | schwarz/grau |
| DC/DC Konverter | 5V OUT (+) | Pico W | VBUS (Pin 40) | +5V | orange |
| DC/DC Konverter | GND (−)    | Pico W | GND (Pin 38)  | GND | schwarz/grau |

## Sensor (A02YYUW, UART Auto Output) — **4 Adern**

Pin-Reihenfolge laut Datenblatt: **① VCC · ② GND · ③ RX · ④ TX** (TTL, 9600 Baud, 8N1).

| Sensor-Pin | Mark | Nach | Pin | Netz | Aderfarbe (typ.) |
|-----------|------|------|-----|------|------------------|
| ① | VCC | Pico W | 3V3 OUT (Pin 36) | +3V3 | rot |
| ② | GND | Pico W | GND (Pin 38) | GND | schwarz |
| ③ | RX  | —      | **offen** (nicht belegt) | — | weiß |
| ④ | TX  | Pico W | GP1 / UART0 RX (Pin 2) | UART | gelb |

> **RX (Pin ③) — wichtig:** Laut Datenblatt gibt der Sensor bei **RX offen oder High** den
> **verarbeiteten (gefilterten, stabilen) Messwert** aus (Reaktionszeit 100–500 ms). Bei **RX auf Low**
> liefert er den **Echtzeitwert** (100 ms). Für die Tankregelung ist der stabile Modus ideal → **RX
> offen lassen.** (Optional an einen GPIO, falls später Echtzeit/Trigger gewünscht.)
>
> **Versorgung:** Der A02YYUW wird mit **3,3 V** versorgt, damit der UART-TX-Pegel für den Pico
> (3,3 V GPIO) sicher ist — kein Pegelwandler nötig. (Das Datenblatt nennt keinen Spannungswert;
> die übliche A02YYUW-Betriebsspannung ist 3,3–5 V.)
>
> **Aderfarben können je nach Charge/Hersteller abweichen.** Maßgeblich sind Pin-Nummer/Mark.
> Funktionsregel: **Datenausgang (TX, Pin ④) → Pico GP1**.

## Aktor (Magnetventil über SSR)

| Von | Pin | Nach | Pin | Netz | Farbe |
|-----|-----|------|-----|------|-------|
| Pico W | GP15 (Pin 20) | SSR-Modul | IN+ (Steuereingang) | SSR_CTRL | cyan |
| Pico W | GND (Pin 38)  | SSR-Modul | IN− (Steuer-GND) | GND | grau |
| 12V Netzteil | +12V | SSR-Modul | Last-Eingang | +12V | rot |
| SSR-Modul | Last-Ausgang | Magnetventil | + | geschaltete +12V | rot |
| Magnetventil | − | 12V Netzteil | GND | GND | grau |
| Magnetventil | + | 1N4007 Kathode | — | Schutz | — |
| Magnetventil | − | 1N4007 Anode | — | Schutz | — |

## Status-LEDs

Jede LED: **Pico-GPIO → Vorwiderstand → LED (Anode) → LED (Kathode) → GND.**

| Von | Pin | Vorwiderstand | LED | Bedeutung |
|-----|-----|---------------|-----|-----------|
| Pico W | GP16 | 330 Ω | grün | Messung ok |
| Pico W | GP17 | 330 Ω | rot | Störung / Fehler |
| Pico W | GP18 | 150 Ω | blau | Ventil offen (Wasser läuft) |

> **Blau** bekommt 150 Ω statt 330 Ω, weil blaue LEDs eine höhere Flussspannung haben und am
> 3,3-V-GPIO sonst zu dunkel wären. Kathode (kurzes Bein / abgeflachte Seite) zeigt zu GND.
> LED-Pins sind in `config_default.json` änderbar (`led_green_pin` usw.).

## OLED-Display (optional, 0,96" SSD1306, I²C)

| Von | Pin | Nach | Display-Pin | Netz |
|-----|-----|------|-------------|------|
| Pico W | GP4 (SDA) | OLED | SDA | I²C |
| Pico W | GP5 (SCL) | OLED | SCL | I²C |
| Pico W | 3V3 OUT (Pin 36) | OLED | VCC | +3V3 |
| Pico W | GND | OLED | GND | GND |

> I²C-Standardadresse **0x3C** (`display_addr` in `config.json`, dezimal 60). Ist kein Display
> gesteckt, läuft die Steuerung normal weiter (`display_enabled` = false schaltet es ganz ab).

## Pin-Belegung Pico W (Zusammenfassung)

| Pico-Pin | Funktion | verbunden mit |
|----------|----------|---------------|
| Pin 40 (VBUS) | 5 V Versorgung | DC/DC 5V OUT |
| Pin 38 (GND)  | Masse | gemeinsame Masse |
| Pin 36 (3V3 OUT) | 3,3 V Sensorversorgung | A02YYUW VCC |
| Pin 2 (GP1, UART0 RX) | Füllstand einlesen | A02YYUW TX |
| Pin 20 (GP15) | SSR ansteuern | SSR IN+ |
| GP16 | Status grün (ok) | 330 Ω → grüne LED → GND |
| GP17 | Status rot (Fehler) | 330 Ω → rote LED → GND |
| GP18 | Status blau (Ventil) | 150 Ω → blaue LED → GND |
| GP4 (SDA) | I²C-Display | OLED SDA |
| GP5 (SCL) | I²C-Display | OLED SCL |
| Onboard-LED | Heartbeat (läuft) | — |

## ASCII-Übersicht

```
            +12V ──────────────┬───────────────► SSR (Last+)
 [12V NT]                       │                  │
            GND ──┬───────────  │  ──────────┐     ▼ (geschaltet)
                  │   [DC/DC]    │            │   [Magnetventil 12V NC]
                  │   12V→5V     │            │     │  ▲1N4007
                  │    │ 5V      │            │     ▼  │
                  │    ▼         │            └─────────► GND
                  │  [Pico W]    │
                  │   VBUS◄5V    │
                  │   3V3 ──────────► [A02YYUW] VCC
                  │   GP1 ◄──────────  TX (gelb)
                  │   GP15 ─────────► SSR IN+
                  └── GND ── gemeinsame Masse (NT, DC/DC, Pico, Sensor, SSR, Ventil)
```
