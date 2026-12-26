"""The players' door (16.07): a separate HTTP and WebSocket server for remote players.

Serves only:
- the player screen's HTML, CSS, JS, and UI icons it needs
- the map pictures allowed by that player's Sight (checked one by one)
- a WebSocket for player connections

Nothing else: never the DM screen (`index.html`, `main.js`), DM endpoints (`/s/...`,
`/export`), parent folders (`..`), or pictures not sent to players. Every request
checks Host, Origin, and Sec-Fetch-Site.
"""

import json
import mimetypes
import os
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

from hexmap import websocket
from hexmap.visibility import Sight, THE_PLAYERS

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

PLAYER_SCREEN_FILES = frozenset({
    "player.html",
    "screen.css",
    "player.js",
    "link.js",
    "theme.js",
    "map.js",
    "icons.js",
    "routes.js",
    "images.js",
    "tokens.js",
    "hover.js",
    "tips.js",
    "uiicons.js",
    "dialogs.js",
    "floating.js",
    "hexmath.js",
    "colors.js",
    "pictures.js",
})

APP_ICONS = frozenset({
    "app-icon-16.png",
    "app-icon-32.png",
    "app-icon-48.png",
    "app-icon-256.png",
})


def local_lan_ip():
    """Best-effort LAN IPv4 address for Same house links; falls back to 127.0.0.1."""
    override = os.environ.get("HEXPLORE_TEST_LAN_IP")
    if override:
        return override
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    finally:
        s.close()
    return "127.0.0.1"


class _PlayersServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class _PlayersConn:
    """Marks a WebSocket connection as arriving from the players' door."""

    players_door = True

    def __init__(self, raw_conn, person=THE_PLAYERS):
        self._conn = raw_conn
        self.player_person = person

    def send(self, text):
        return self._conn.send(text)

    def receive(self):
        return self._conn.receive()

    def close(self):
        return self._conn.close()


class PlayersDoor:
    """Second server in `hexplore_online` serving only the player screen and player WS."""

    def __init__(self, engine, screen_dir, icon_dir, same_house=False, port=0,
                 tunnel_host=None):
        self.engine = engine
        self.screen_dir = screen_dir
        self.icon_dir = icon_dir
        self.same_house = bool(same_house)
        self.lan_ip = local_lan_ip()
        self.tunnel_host = tunnel_host
        self.requested_bind_host = "0.0.0.0" if self.same_house else "127.0.0.1"
        actual_bind = ("127.0.0.1" if os.environ.get("HEXPLORE_TEST_LOOPBACK")
                       else self.requested_bind_host)
        self.bind_host = actual_bind
        self.httpd = _PlayersServer((actual_bind, port), _Handler)
        self.httpd.door = self
        self.port = self.httpd.server_address[1]
        self._thread = None
        self.sockets = set()
        self._lock = threading.Lock()
        self._stopping = False

    @property
    def allowed_hosts(self):
        hosts = {f"127.0.0.1:{self.port}", f"localhost:{self.port}"}
        if self.same_house and self.lan_ip:
            hosts.add(f"{self.lan_ip}:{self.port}")
        if self.tunnel_host:
            hosts.add(self.tunnel_host)
        return hosts

    @property
    def allowed_origins(self):
        origins = {f"http://{h}" for h in self.allowed_hosts if h != self.tunnel_host}
        if self.tunnel_host:
            origins.add(f"https://{self.tunnel_host}")
        return origins

    @property
    def local_url(self):
        return f"http://127.0.0.1:{self.port}/"

    @property
    def same_house_url(self):
        if not self.same_house:
            return None
        return f"http://{self.lan_ip}:{self.port}/"

    @property
    def tunnel_url(self):
        return f"https://{self.tunnel_host}/" if self.tunnel_host else None

    def set_tunnel_host(self, host):
        self.tunnel_host = host

    def start(self):
        self._thread = threading.Thread(target=self.httpd.serve_forever,
                                        name="hexplore-players-door", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stopping = True
        try:
            self.httpd.shutdown()
        except Exception:
            pass
        try:
            self.httpd.server_close()
        except Exception:
            pass
        with self._lock:
            conns = list(self.sockets)
        for c in conns:
            try:
                c.close()
            except Exception:
                pass


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "Hexplore"
    sys_version = ""

    def log_message(self, fmt, *args):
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
        door = self.door
        if door._stopping:
            return None
        host = self.headers.get("Host", "")
        if host not in door.allowed_hosts:
            return None
        origin = self.headers.get("Origin")
        if origin is not None and origin not in door.allowed_origins:
            return None
        if websocket_wanted and origin is None:
            return None
        site = self.headers.get("Sec-Fetch-Site")
        if site is not None and site not in ("same-origin", "none"):
            return None
        raw_path = urlsplit(self.path).path
        path = unquote(raw_path)
        if not path.startswith("/") or "\\" in path or "\x00" in path:
            return None
        if raw_path == "/s" or raw_path.startswith("/s/") or path.startswith("/s/"):
            return None
        return path.lstrip("/")

    def do_GET(self):
        wants_ws = self.headers.get("Upgrade", "").lower() == "websocket"
        rest = self._checked_path(wants_ws)
        if rest is None:
            self._refuse(403)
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
        self._screen_file(rest or "player.html")

    def do_HEAD(self):
        self._refuse(405)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if 0 < length <= 65536:
            self.rfile.read(length)
        self._refuse(405)

    def _send_bytes(self, data, ctype, cache):
        door = self.door
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        if ctype.startswith("text/html"):
            ws_list = " ".join(
                f"{'wss' if h == door.tunnel_host else 'ws'}://{h}"
                for h in sorted(door.allowed_hosts)
            )
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data: blob:; "
                f"style-src 'self' 'unsafe-inline'; connect-src 'self' {ws_list}",
            )
        self.end_headers()
        self.wfile.write(data)

    def _screen_file(self, name):
        parts = [p for p in name.split("/") if p]
        if not parts or any(p in (".", "..") or p.startswith(".") or "\\" in p for p in parts):
            self._refuse(404)
            return
        door = self.door
        if len(parts) == 1:
            fname = parts[0]
            if fname not in PLAYER_SCREEN_FILES:
                self._refuse(404)
                return
            path = os.path.join(door.screen_dir, fname)
        elif len(parts) == 2 and parts[0] == "icons":
            iname = parts[1]
            ext = os.path.splitext(iname)[1].lower()
            if ext == ".svg":
                path = os.path.join(door.icon_dir, "svg", iname)
            elif iname in APP_ICONS:
                path = os.path.join(door.icon_dir, "png", iname)
            else:
                self._refuse(404)
                return
        else:
            self._refuse(404)
            return
        ext = os.path.splitext(path)[1].lower()
        if ext not in TYPES or not os.path.isfile(path):
            self._refuse(404)
            return
        with open(path, "rb") as f:
            data = f.read()
        self._send_bytes(data, TYPES[ext], "no-cache")

    def _picture(self, name):
        if "/" in name or "\\" in name or ".." in name or not name:
            self._refuse(404)
            return
        clean = os.path.basename(name)
        try:
            got = self.door.engine.picture(clean, sight=Sight(THE_PLAYERS))
        except Exception:
            got = None
        if got is None:
            self._refuse(404)
            return
        data, ctype = got
        self._send_bytes(
            data,
            ctype or mimetypes.guess_type(clean)[0] or "application/octet-stream",
            "max-age=31536000, immutable",
        )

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
        raw = websocket.Connection(self.connection)
        conn = _PlayersConn(raw, THE_PLAYERS)
        door, engine = self.door, self.door.engine
        with door._lock:
            door.sockets.add(conn)
        engine.connected(conn)
        try:
            while True:
                text = conn.receive()
                try:
                    msg = json.loads(text)
                except ValueError:
                    continue
                if isinstance(msg, dict) and msg.get("t") == "hello":
                    msg["role"] = "player"
                    msg["player_view"] = False
                    text = json.dumps(msg)
                engine.received(conn, text)
        except websocket.Closed:
            pass
        finally:
            with door._lock:
                door.sockets.discard(conn)
            conn.close()
            engine.disconnected(conn)
            self.close_connection = True
