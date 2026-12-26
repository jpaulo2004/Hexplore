"""The engine's local server (12.01): the new screen's files, the map's pictures, and
a WebSocket per open screen. Standard library only. No tkinter here.

Safety (standing rules section 5): it listens on 127.0.0.1 only; a random secret made
at each start is part of every address it answers (/s/<secret>/...), so relative
addresses in the screen carry it and no other program or web page can guess one; and
each request's Host and Origin are checked, so a web page elsewhere can't reach it
through the browser either (DNS rebinding, another local site). Anything else gets
403 and no hint why.

Addresses, all under /s/<secret>/:
    (nothing) or index.html     the screen
    <file>                      the screen's other files (hexmap/screen/), never cached
    pic/<name>                  a picture the map uses, by its content name: sent once
                                and cached for good, as a name never changes its bytes
    icons/<file>                the interface icons and the app's icon (assets/ui-icons)
    ws                          the WebSocket to the engine
"""

import json
import mimetypes
import os
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from . import websocket

SCREEN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screen")
# The interface icons (Stage 10's SVGs, assets/ui-icons/svg/<id>.svg) and the app's icon
# (png/app-icon-<size>.png), as icons/<file>.
ICON_DIR = os.path.join(os.path.dirname(SCREEN_DIR), os.pardir, "assets", "ui-icons")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
         ".json": "application/json", ".ico": "image/x-icon", ".woff2": "font/woff2"}


class Door:
    """The server in front of an Engine. `start()` serves on a thread; `url` is the
    screen's address (with the secret)."""

    def __init__(self, engine, port=0, secret=None):
        self.engine = engine
        self.secret = secret or secrets.token_urlsafe(24)
        self.httpd = _Server(("127.0.0.1", port), _Handler)
        self.httpd.door = self
        self.port = self.httpd.server_address[1]
        self.hosts = {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}
        self.origins = {f"http://{h}" for h in self.hosts}
        self._thread = None
        self.sockets = set()   # open WebSockets, closed when the door stops
        self._lock = threading.Lock()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/s/{self.secret}/"

    @property
    def player_url(self):
        return f"http://127.0.0.1:{self.port}/s/{self.secret}/player.html"

    @property
    def ws_url(self):
        return f"ws://127.0.0.1:{self.port}/s/{self.secret}/ws"

    def start(self):
        self._thread = threading.Thread(target=self.httpd.serve_forever, name="hexplore-door",
                                        daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        with self._lock:
            conns = list(self.sockets)
        for c in conns:
            c.close()


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def server_bind(self):
        # Exclusive on Windows, so no other program can take the same port meanwhile.
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Hexplore"
    sys_version = ""

    def log_message(self, fmt, *args):   # quiet: the launcher's log is for errors
        pass

    @property
    def door(self):
        return self.server.door

    def _refuse(self, status=403):
        body = b"Not here."
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def _checked_path(self, websocket_wanted=False):
        """The part of the path after the secret, or None (refused) if the Host, the
        secret or the Origin is wrong."""
        door = self.door
        if self.headers.get("Host", "") not in door.hosts:
            return None
        origin = self.headers.get("Origin")
        # Browsers always send an Origin with a WebSocket; a page's own GETs may not.
        if origin is not None and origin not in door.origins:
            return None
        if websocket_wanted and origin is None:
            return None
        site = self.headers.get("Sec-Fetch-Site")
        if site is not None and site not in ("same-origin", "none"):
            return None
        path = urlsplit(self.path).path
        prefix = f"/s/{door.secret}/"
        if not path.startswith(prefix):
            return None
        return unquote(path[len(prefix):])

    def do_GET(self):
        wants_ws = self.headers.get("Upgrade", "").lower() == "websocket"
        rest = self._checked_path(wants_ws)
        if rest is None:
            self._refuse()
            return
        if rest == "ws":
            if not wants_ws:
                self._refuse(400)
                return
            self._websocket()
            return
        if rest.startswith("pic/"):
            self._picture(rest[4:])
            return
        if rest.startswith("addon/"):
            self._addon_file(rest[6:])
            return
        self._screen_file(rest or "index.html")

    def do_HEAD(self):
        self._refuse(405)

    def _drain_small_post(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if 0 < length <= 65536:
            self.rfile.read(length)

    def do_POST(self):
        rest = self._checked_path(False)
        if rest is None:
            self._drain_small_post()
            self._refuse()
            return
        if rest != "export":
            self._drain_small_post()
            self._refuse(404)
            return
        query = parse_qs(urlsplit(self.path).query)
        token = (query.get("token") or [""])[0]
        if not token:
            self._drain_small_post()
            self._refuse(400)
            return
        try:
            length = int(self.headers.get("Content-Length", "-1"))
        except ValueError:
            self._refuse(400)
            return
        from .door_export import MAX_UPLOAD_BYTES
        if length <= 0 or length > MAX_UPLOAD_BYTES:
            if 0 < length <= 65536:
                self.rfile.read(length)
            self._refuse(413 if length > MAX_UPLOAD_BYTES else 400)
            return
        data = self.rfile.read(length)
        if len(data) != length:
            self._refuse(400)
            return
        ok, status, msg = self.door.engine.write_export(token, data)
        if not ok:
            self._refuse(status)
            return
        body = json.dumps({"ok": True, "name": msg}).encode("utf-8")
        self._send_bytes(body, "application/json", "no-store")

    def _send_bytes(self, data, ctype, cache):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        if ctype.startswith("text/html"):
            # Nothing from the internet while Hexplore runs (standing rules section 5).
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; img-src 'self' data: blob:; "
                             "style-src 'self' 'unsafe-inline'; "
                             f"connect-src 'self' ws://127.0.0.1:{self.door.port} "
                             f"ws://localhost:{self.door.port}")
        self.end_headers()
        self.wfile.write(data)

    def _screen_file(self, name):
        parts = [p for p in name.split("/") if p]
        if not parts or any(p in (".", "..") or p.startswith(".") or "\\" in p for p in parts):
            self._refuse(404)
            return
        if parts[0] == "icons" and len(parts) == 2:
            ext = os.path.splitext(parts[1])[1].lower()
            path = os.path.join(ICON_DIR, "svg" if ext == ".svg" else "png", parts[1])
        else:
            path = os.path.join(SCREEN_DIR, *parts)
        ext = os.path.splitext(path)[1].lower()
        if ext not in TYPES or not os.path.isfile(path):
            self._refuse(404)
            return
        with open(path, "rb") as f:
            data = f.read()
        self._send_bytes(data, TYPES[ext], "no-cache")

    def _addon_file(self, name):
        parts = [p for p in name.split("/") if p]
        if len(parts) < 2 or any(p in (".", "..") or p.startswith(".") or "\\" in p for p in parts):
            self._refuse(404)
            return
        pkg, rest = parts[0], parts[1:]
        base = self.door.engine.addon_static.get(pkg)
        if not base:
            self._refuse(404)
            return
        base_real = os.path.realpath(base)
        path = os.path.realpath(os.path.join(base_real, *rest))
        ext = os.path.splitext(path)[1].lower()
        if (not path.startswith(base_real + os.sep) or ext not in TYPES
                or not os.path.isfile(path)):
            self._refuse(404)
            return
        with open(path, "rb") as f:
            data = f.read()
        self._send_bytes(data, TYPES[ext], "no-cache")

    def _picture(self, name):
        name = os.path.basename(name)
        try:
            got = self.door.engine.picture(name)
        except Exception:
            got = None
        if got is None:
            self._refuse(404)
            return
        data, ctype = got
        self._send_bytes(data, ctype or mimetypes.guess_type(name)[0] or
                         "application/octet-stream", "max-age=31536000, immutable")

    def _websocket(self):
        key = self.headers.get("Sec-WebSocket-Key")
        if not key or self.headers.get("Sec-WebSocket-Version") != "13":
            self._refuse(400)
            return
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", websocket.accept_key(key))
        self.end_headers()
        self.wfile.flush()
        conn = websocket.Connection(self.connection)
        door, engine = self.door, self.door.engine
        with door._lock:
            door.sockets.add(conn)
        engine.connected(conn)
        try:
            while True:
                engine.received(conn, conn.receive())
        except websocket.Closed:
            pass
        finally:
            with door._lock:
                door.sockets.discard(conn)
            conn.close()
            engine.disconnected(conn)
            self.close_connection = True
