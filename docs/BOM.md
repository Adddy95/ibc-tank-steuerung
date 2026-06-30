# Stückliste (BOM) — IBC-Tank Befüllsteuerung

| Pos | Bauteil | Spez. / Hinweis | Anschluss am Pico |
|-----|---------|-----------------|-------------------|
| 1 | Netzteil 12 V DC | ausreichend dimensioniert für Ventil + DC/DC (z. B. ≥ 1 A) | — |
| 2 | DC/DC-Konverter 12 V → 5 V | USB-C-Ausgang, ≥ 1 A | 5V → VBUS (Pin 40) |
| 3 | Raspberry Pi Pico W | RP2040, WLAN | — |
| 4 | A02YYUW Ultraschallsensor | **UART-Version**, wasserdicht, 3,3–5 V | TX → GP1 (Pin 2) |
| 5 | SSR-Modul | **DC-tauglich!** Steuereingang 3–5 V, Last 12 V DC | IN+ → GP15 (Pin 20) |
| 6 | Magnetventil 12 V | **NC** (stromlos = zu), passend für VE-Wasser | über SSR |
| 7 | Freilaufdiode 1N4007 | antiparallel zum Ventil, Kathode an + | — |
| 8 | Verkabelung / Klemmen | Aderendhülsen, Lüsterklemmen o. WAGO | — |
| 9 | Gehäuse (IP-geschützt) | Spritzwasserschutz, Tanknähe | — |

## Wichtige Hinweise

- **SSR & DC:** Viele günstige „SSR" sind TRIAC-basiert und schalten **nur AC**. Bei DC bleiben sie
  „kleben". Für das 12-V-DC-Ventil ein ausdrücklich **DC-fähiges** SSR verwenden (oder alternativ
  Logic-Level-MOSFET wie IRLZ44N bzw. mechanisches Relais-Modul – jeweils mit Freilaufdiode).
- **Sensorversorgung:** A02YYUW an **3,3 V** des Pico (3V3 OUT, Pin 36) → UART-Pegel Pico-sicher.
- **Ventil NC:** Bei Strom- oder Steuerausfall schließt das Ventil automatisch (Überlaufschutz).
- **Sensor-Montage:** Senkrecht über der Wasseroberfläche, Blindzone (~3 cm) beachten, frei von Schaum
  und Tankwänden, damit die Ultraschallmessung stabil ist.

## A02YYUW — Pinbelegung (laut Datenblatt, „UART Auto Output")

| Pin | Mark | Funktion | Aderfarbe (typ.) |
|-----|------|----------|------------------|
| ① | VCC | Versorgung (3,3 V vom Pico) | rot |
| ② | GND | Masse | schwarz |
| ③ | RX | Steuer-/Modus-Eingang — **offen lassen** | weiß |
| ④ | TX | UART-Datenausgang → Pico GP1 | gelb |

- **UART:** TTL-Pegel, **9600 Baud, 8 Datenbits, 1 Stopbit, keine Parität.**
- **Frame (4 Byte):** `0xFF, Data_H, Data_L, SUM`; `SUM = (0xFF + Data_H + Data_L) & 0xFF`;
  `Abstand_mm = Data_H·256 + Data_L`.
- **RX-Verhalten:** offen/High → **verarbeiteter, stabiler** Messwert (100–500 ms);
  Low → Echtzeitwert (100 ms). Für die Tankregelung **RX offen lassen** (stabil).
- **Aderfarben können abweichen** — maßgeblich ist die Pin-Nummer/Mark; TX (Pin ④) ist der Datenausgang.
