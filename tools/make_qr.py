"""
make_qr.py — Erzeugt QR-Codes fuer die Verbindung zum IBC-Tank-Hotspot.

- wifi_qr.png : WLAN-Beitritt (Smartphone verbindet sich automatisch)
- url_qr.png  : direkter Link zur Steuerseite (http://192.168.4.1)

SSID/Passwort werden aus firmware/config_default.json gelesen, damit alles synchron bleibt.

Voraussetzung:  py -m pip install "qrcode[pil]"
Ausfuehren:     py tools/make_qr.py
"""
import json
import os

try:
    import qrcode
except ImportError:
    raise SystemExit('Bitte zuerst installieren:  py -m pip install "qrcode[pil]"')

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "..", "firmware", "config_default.json")
PORTAL_URL = "http://192.168.4.1"


def wifi_payload(ssid, password, auth="WPA"):
    # WLAN-QR-Standardformat: WIFI:T:WPA;S:<ssid>;P:<pass>;;
    def esc(s):
        for ch in ['\\', ';', ',', ':', '"']:
            s = s.replace(ch, "\\" + ch)
        return s
    return "WIFI:T:%s;S:%s;P:%s;;" % (auth, esc(ssid), esc(password))


def save_qr(data, filename):
    img = qrcode.make(data)
    out = os.path.join(HERE, filename)
    img.save(out)
    print("geschrieben:", out)


def main():
    with open(CONFIG) as f:
        cfg = json.load(f)
    ssid = cfg.get("ap_ssid", "IBC-Tank")
    pw = cfg.get("ap_password", "tankwasser")

    save_qr(wifi_payload(ssid, pw), "wifi_qr.png")
    save_qr(PORTAL_URL, "url_qr.png")
    print("\nWLAN: SSID=%s  Passwort=%s" % (ssid, pw))
    print("Nach Verbindung oeffnet die Seite automatisch (Captive Portal) –")
    print("andernfalls %s im Browser aufrufen." % PORTAL_URL)


if __name__ == "__main__":
    main()
