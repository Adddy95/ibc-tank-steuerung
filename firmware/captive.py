"""
captive.py — Minimaler DNS-Responder fuer den Captive-Portal-Effekt.

Beantwortet JEDE A-Anfrage mit der AP-IP (Standard 192.168.4.1). Dadurch
oeffnet das Smartphone nach dem WLAN-Beitritt automatisch die Steuerseite.

Nur Pico/MicroPython (Sockets). Non-blocking: poll() wird aus der Hauptschleife
aufgerufen.
"""
import socket


def _ip_to_bytes(ip):
    return bytes(int(x) for x in ip.split("."))


class CaptiveDNS:
    def __init__(self, ip="192.168.4.1", port=53):
        self.ip_bytes = _ip_to_bytes(ip)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        self.sock.bind(("0.0.0.0", port))

    def poll(self):
        """Eine ausstehende DNS-Anfrage beantworten (falls vorhanden)."""
        try:
            data, addr = self.sock.recvfrom(512)
        except OSError:
            return  # nichts da (EAGAIN)
        if len(data) < 12:
            return
        try:
            self.sock.sendto(self._build_response(data), addr)
        except OSError:
            pass

    def _build_response(self, query):
        # Header: ID uebernehmen, Flags = Standard-Antwort
        tid = query[0:2]
        flags = b"\x81\x80"          # QR=1, RD=1, RA=1
        qdcount = b"\x00\x01"
        ancount = b"\x00\x01"
        header = tid + flags + qdcount + ancount + b"\x00\x00" + b"\x00\x00"
        # Frage-Sektion unveraendert anhaengen (ab Byte 12 bis zum 0x00-Terminator + QTYPE/QCLASS)
        idx = 12
        while query[idx] != 0:
            idx += query[idx] + 1
        question = query[12:idx + 5]
        # Antwort: Pointer auf Namen (0xC00C), TYPE A, CLASS IN, TTL, RDLENGTH=4, RDATA=IP
        answer = (
            b"\xc0\x0c" + b"\x00\x01" + b"\x00\x01"
            + b"\x00\x00\x00\x1e" + b"\x00\x04" + self.ip_bytes
        )
        return header + question + answer
