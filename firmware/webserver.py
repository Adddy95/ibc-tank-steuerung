"""
webserver.py — Schlanker, abhaengigkeitsfreier HTTP-Server (Sockets) fuer den Pico W.

Routen:
    GET  /              -> www/index.html (Single-Page-UI)
    GET  /api/status    -> aktueller Status als JSON
    POST /api/config    -> Konfiguration aktualisieren + speichern
    POST /api/reset     -> gelatchten Fehler quittieren
    *                   -> 302 Redirect auf /  (Captive-Portal-Trigger)

Non-blocking: poll() wird aus der Hauptschleife aufgerufen.
"""
import json
import socket

PORTAL_IP = "192.168.4.1"


class WebServer:
    def __init__(self, controller, on_config_change, www_path="www/index.html", port=80):
        self.controller = controller
        self.on_config_change = on_config_change   # callback(cfg_dict) -> persistiert
        self.www_path = www_path
        addr = socket.getaddrinfo("0.0.0.0", port)[0][-1]
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(addr)
        self.sock.listen(2)
        self.sock.setblocking(False)

    def poll(self):
        try:
            cl, addr = self.sock.accept()
        except OSError:
            return  # keine Verbindung wartend
        try:
            cl.settimeout(2)
            self._handle(cl)
        except OSError:
            pass
        finally:
            try:
                cl.close()
            except OSError:
                pass

    # --- intern ----------------------------------------------------------
    def _handle(self, cl):
        raw = cl.recv(2048)
        if not raw:
            return
        text = raw.decode("utf-8", "ignore")
        request_line = text.split("\r\n", 1)[0]
        parts = request_line.split(" ")
        if len(parts) < 2:
            return
        method, path = parts[0], parts[1]

        if path == "/" and method == "GET":
            self._send_file(cl)
        elif path == "/api/status" and method == "GET":
            self._send_json(cl, self.controller.status())
        elif path == "/api/config" and method == "POST":
            body = self._body(text)
            self._update_config(body)
            self._send_json(cl, {"ok": True, **self.controller.status()})
        elif path == "/api/reset" and method == "POST":
            self.controller.clear_fault()
            self._send_json(cl, {"ok": True, **self.controller.status()})
        else:
            self._redirect(cl)  # Captive-Portal

    def _body(self, text):
        if "\r\n\r\n" not in text:
            return {}
        body = text.split("\r\n\r\n", 1)[1]
        try:
            return json.loads(body) if body.strip() else {}
        except ValueError:
            return {}

    def _update_config(self, body):
        # Nur bekannte, numerische Felder zulassen
        allowed = (
            "sensor_to_bottom_mm", "full_level_mm", "full_volume_l",
            "start_mm", "stop_mm", "min_distance_mm", "max_distance_mm",
            "sensor_timeout_s", "max_fill_time_s", "switch_debounce",
            "progress_window_s", "progress_min_mm", "valve_active_high",
        )
        clean = {}
        for k in allowed:
            if k in body:
                clean[k] = body[k]
        if clean:
            self.controller.update_config(clean)
            self.on_config_change(self.controller.cfg)

    def _send_file(self, cl):
        cl.send(b"HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\n"
                b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
        with open(self.www_path, "rb") as f:
            while True:
                chunk = f.read(512)
                if not chunk:
                    break
                cl.send(chunk)

    def _send_json(self, cl, obj):
        payload = json.dumps(obj).encode("utf-8")
        cl.send(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                b"Cache-Control: no-store\r\nConnection: close\r\n\r\n")
        cl.send(payload)

    def _redirect(self, cl):
        cl.send(("HTTP/1.1 302 Found\r\nLocation: http://%s/\r\n"
                 "Connection: close\r\n\r\n" % PORTAL_IP).encode("utf-8"))
