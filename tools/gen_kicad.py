"""
gen_kicad.py — Erzeugt schematics/IBC_Tank.kicad_sch (KiCad 7).

Best-Effort-Schaltplan aus grafischen Rechtecken (Modulen), Beschriftungen und
*globalen Labels* fuer die Netze. Gleichnamige globale Labels = gleiches Netz,
dadurch ist die Verdrahtung in KiCad ablesbar, ohne externe Symbol-Bibliotheken.

Ausfuehren:  py tools/gen_kicad.py
"""
import os
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "schematics", "IBC_Tank.kicad_sch")


def U():
    return str(uuid.uuid4())


def rect(x, y, w, h):
    return ('  (rectangle (start %g %g) (end %g %g)\n'
            '    (stroke (width 0.3) (type default)) (fill (type none)) (uuid "%s"))\n'
            % (x, y, x + w, y + h, U()))


def text(s, x, y, size=2.0):
    return ('  (text "%s" (at %g %g 0)\n'
            '    (effects (font (size %g %g)) (justify left bottom)) (uuid "%s"))\n'
            % (s, x, y, size, size, U()))


def glabel(net, x, y, justify="left"):
    return ('  (global_label "%s" (shape input) (at %g %g 0) (fields_autoplaced)\n'
            '    (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))\n'
            % (net, x, y, justify, U()))


def module(name, x, y, w, h, labels):
    """labels: Liste von (net, dx, dy, justify)."""
    out = rect(x, y, w, h)
    out += text(name, x + 2, y + 5)
    for net, dx, dy, just in labels:
        out += glabel(net, x + dx, y + dy, just)
    return out


def build():
    parts = []
    parts.append('(kicad_sch\n')
    parts.append('  (version 20230121)\n')
    parts.append('  (generator "ibc_tank")\n')
    parts.append('  (uuid "%s")\n' % U())
    parts.append('  (paper "A3")\n')
    parts.append('  (lib_symbols)\n')

    parts.append(text("IBC-Tank Befuellsteuerung - Schaltplan (Pico W)", 20, 20, 3.0))
    parts.append(text("Gleiche globale Labels = gleiches Netz", 20, 28, 1.5))

    # Module mit globalen Netz-Labels
    parts.append(module("12V Netzteil", 30, 40, 45, 25, [
        ("+12V", 47, 12, "left"), ("GND", 47, 20, "left"),
    ]))
    parts.append(module("DC/DC 12V->5V", 30, 95, 50, 35, [
        ("+12V", 52, 10, "left"), ("+5V", 52, 20, "left"), ("GND", 52, 30, "left"),
    ]))
    parts.append(module("Raspberry Pi Pico W", 160, 40, 75, 75, [
        ("+5V", -5, 15, "right"), ("GND", -5, 25, "right"),
        ("+3V3", 80, 15, "left"), ("UART_RX", 80, 35, "left"), ("SSR_CTRL", 80, 55, "left"),
    ]))
    parts.append(text("Status-LEDs: GP16 gruen (ok), GP17 rot (Fehler), GP18 blau (Ventil)", 160, 124, 1.4))
    parts.append(text("je Vorwiderstand -> GND (gruen/rot 330R, blau 150R)", 160, 130, 1.4))
    parts.append(text("OLED 0,96 I2C (optional): SDA=GP4, SCL=GP5, VCC=3V3, GND", 160, 136, 1.4))
    parts.append(module("A02YYUW (UART, 4 Adern)", 320, 40, 70, 40, [
        ("+3V3", -5, 12, "right"), ("GND", -5, 22, "right"), ("UART_RX", -5, 32, "right"),
    ]))
    parts.append(text("Pins: 1VCC 2GND 3RX 4TX | RX offen = stabiler Wert", 322, 88, 1.3))
    parts.append(module("SSR-Modul (DC)", 160, 175, 65, 40, [
        ("SSR_CTRL", -5, 12, "right"), ("GND", -5, 22, "right"), ("+12V", -5, 32, "right"),
        ("VALVE", 70, 20, "left"),
    ]))
    parts.append(module("Magnetventil 12V NC", 320, 175, 65, 35, [
        ("VALVE", -5, 12, "right"), ("GND", -5, 22, "right"),
    ]))

    parts.append(text("Hinweis: SSR muss DC-tauglich sein. 1N4007 antiparallel zum Ventil.", 30, 235, 1.5))

    parts.append('  (sheet_instances\n    (path "/" (page "1"))\n  )\n')
    parts.append(')\n')
    return "".join(parts)


def main():
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build())
    print("geschrieben:", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
