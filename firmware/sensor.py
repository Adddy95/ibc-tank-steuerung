"""
sensor.py — Treiber fuer den A02YYUW Ultraschall-Abstandssensor (UART-Version).

Frame-Format (Auto-Output-Modus, 9600 Baud, 4 Byte):
    Byte0 = 0xFF             (Header)
    Byte1 = Data_H           (Abstand High-Byte)
    Byte2 = Data_L           (Abstand Low-Byte)
    Byte3 = Checksum         (Byte0+Byte1+Byte2) & 0xFF
    Abstand_mm = Data_H*256 + Data_L

Nur auf dem Pico (MicroPython) verwendbar — importiert `machine`.
Die Parser-Funktion `parse_frame` ist bewusst hardwarefrei und damit testbar.
"""

HEADER = 0xFF


def parse_frame(buf):
    """Parst genau 4 Byte. Gibt Abstand in mm zurueck oder None bei Fehler."""
    if len(buf) != 4 or buf[0] != HEADER:
        return None
    checksum = (buf[0] + buf[1] + buf[2]) & 0xFF
    if checksum != buf[3]:
        return None
    return buf[1] * 256 + buf[2]


def median(values):
    """Median einer nicht-leeren Liste (ohne externe Abhaengigkeiten)."""
    s = sorted(values)
    n = len(s)
    mid = n // 2
    if n % 2:
        return s[mid]
    return (s[mid - 1] + s[mid]) / 2


class UltrasonicSensor:
    """A02YYUW an einem UART. Sammelt mehrere Frames und liefert den Median."""

    def __init__(self, uart_id=0, rx_pin=1, baud=9600, samples=5):
        from machine import UART, Pin

        self.uart = UART(uart_id, baudrate=baud, rx=Pin(rx_pin), bits=8, parity=None, stop=1)
        self.samples = samples
        self._buf = bytearray()

    def _drain(self):
        """Alle aktuell im Puffer vollstaendigen Frames parsen -> Liste gueltiger Abstaende.

        Der A02YYUW (Auto-Modus) sendet laut Datenblatt kontinuierlich (100-500 ms),
        daher sind zwischen zwei Aufrufen meist schon mehrere Frames gepuffert.
        """
        out = []
        if self.uart.any():
            self._buf.extend(self.uart.read())
        if len(self._buf) > 64:           # Schutz gegen unbegrenztes Wachstum
            self._buf = self._buf[-64:]
        while len(self._buf) >= 4:
            if self._buf[0] != HEADER:
                del self._buf[0]          # auf Header (0xFF) synchronisieren
                continue
            dist = parse_frame(self._buf[0:4])
            if dist is not None:
                out.append(dist)
                del self._buf[0:4]
            else:
                del self._buf[0]          # Pruefsumme falsch -> 1 Byte weiter resynchronisieren
        return out

    def read_distance_mm(self):
        """Median frischer Messungen aus dem UART-Puffer. None wenn keine vorhanden."""
        import time

        values = self._drain()
        # Falls der Puffer leer war, kurz auf mindestens einen Frame warten
        # (Auto-Modus 'processed value': bis ~500 ms Intervall).
        deadline = time.ticks_add(time.ticks_ms(), 600)
        while not values and time.ticks_diff(deadline, time.ticks_ms()) > 0:
            time.sleep_ms(20)
            values = self._drain()
        if not values:
            return None
        if len(values) > self.samples:
            values = values[-self.samples:]   # nur die juengsten N
        return median(values)
