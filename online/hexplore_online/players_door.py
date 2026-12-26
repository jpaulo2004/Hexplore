"""The players' door (16.07, 16.09): a separate HTTP and WebSocket server for remote players.

Serves only:
- the remote player screen (`play.html`, `play.js`, `join.css`) and shared read-only map viewer modules
- the map pictures allowed by that authenticated player's Sight (checked one by one)
- a WebSocket for joining (name pick + DM approval) and player gameplay
"""

import collections
import json
import mimetypes
import os
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from hexmap import websocket
from hexmap.visibility import Sight, THE_PLAYERS

ONLINE_SCREEN_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screen")

TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

ONLINE_SCREEN_FILES = frozenset({"play.html", "play.js", "join.css"})

PLAYER_SCREEN_FILES = frozenset({
    "screen.css",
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

# Safety limits for players' door (16.14).
MAX_PLAYER_MSG_BYTES = 512 * 1024   # covers max 250 KB PNG character upload + JSON envelope
MAX_PREAUTH_BYTES = 8 * 1024        # join / hello messages before DM approval
MAX_PLAYER_SOCKETS = 64             # cap total open player HTTP WebSocket connections
DEFAULT_RATE_LIMIT = 30             # max player requests per 1.0s window
DEFAULT_PREAUTH_RATE = 10           # max unauthenticated join/list messages per 1.0s window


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

    def __init__(self, raw_conn):
        self._conn = raw_conn
        self.authenticated = False
        self.player_key = None
        self.player_person = THE_PLAYERS

    def send(self, text):
        return self._conn.send(text)

    def receive(self):
        return self._conn.receive()

    def close(self):
        return self._conn.close()


class PlayersDoor:
    """Second server in `hexplore_online` serving only the player screen and player WS."""

    def __init__(self, engine, screen_dir, icon_dir, host_mgr=None, same_house=False,
                 port=0, tunnel_host=None):
        self.engine = engine
        self.screen_dir = screen_dir
        self.icon_dir = icon_dir
        self.host_mgr = host_mgr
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
        env_rl = os.environ.get("HEXPLORE_TEST_RATE_LIMIT")
        self.rate_limit = int(env_rl) if env_rl else DEFAULT_RATE_LIMIT
        self.preauth_rate_limit = DEFAULT_PREAUTH_RATE
        self.max_message_bytes = MAX_PLAYER_MSG_BYTES
        self.max_preauth_bytes = MAX_PREAUTH_BYTES
        self.max_sockets = MAX_PLAYER_SOCKETS
        self._rate_buckets = {}   # bucket_key -> deque of monotonic timestamps

    def _allow_rate(self, bucket_key, limit):
        if limit <= 0:
            return True
        now = time.monotonic()
        cutoff = now - 1.0
        with self._lock:
            q = self._rate_buckets.get(bucket_key)
            if q is None:
                q = collections.deque()
                self._rate_buckets[bucket_key] = q
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            return True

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
        self._screen_file(rest or "play.html")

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
            if fname in ONLINE_SCREEN_FILES:
                root_dir = ONLINE_SCREEN_DIR
                path = os.path.join(root_dir, fname)
            elif fname in PLAYER_SCREEN_FILES:
                root_dir = door.screen_dir
                path = os.path.join(root_dir, fname)
            else:
                self._refuse(404)
                return
        elif len(parts) == 2 and parts[0] == "icons":
            iname = parts[1]
            ext = os.path.splitext(iname)[1].lower()
            root_dir = door.icon_dir
            if ext == ".svg":
                path = os.path.join(root_dir, "svg", iname)
            elif iname in APP_ICONS:
                path = os.path.join(root_dir, "png", iname)
            else:
                self._refuse(404)
                return
        else:
            self._refuse(404)
            return
        real_root = os.path.realpath(root_dir)
        real_path = os.path.realpath(path)
        if not real_path.startswith(real_root + os.sep):
            self._refuse(404)
            return
        ext = os.path.splitext(real_path)[1].lower()
        if ext not in TYPES or not os.path.isfile(real_path):
            self._refuse(404)
            return
        with open(real_path, "rb") as f:
            data = f.read()
        self._send_bytes(data, TYPES[ext], "no-cache")

    def _picture(self, name):
        if "/" in name or "\\" in name or ".." in name or not name:
            self._refuse(404)
            return
        door = self.door
        query = parse_qs(urlsplit(self.path).query)
        key = (query.get("k") or [""])[0] or self.headers.get("X-Player-Key", "")
        if door.host_mgr is not None:
            sess = door.host_mgr.lookup_session(key)
            if sess is None:
                self._refuse(403)
                return
            person = sess["person"]
        else:
            person = THE_PLAYERS
        clean = os.path.basename(name)
        try:
            got = door.engine.picture(clean, sight=Sight(person))
        except Exception:
            got = None
        if got is None:
            self._refuse(404)
            return
        data, ctype = got
        self._send_bytes(
            data,
            ctype or mimetypes.guess_type(clean)[0] or "application/octet-stream",
            "private, max-age=31536000",
        )

    def _websocket(self):
        key = self.headers.get("Sec-WebSocket-Key")
        if not key or self.headers.get("Sec-WebSocket-Version") != "13":
            self._refuse(400)
            return
        door, engine, mgr = self.door, self.door.engine, self.door.host_mgr
        with door._lock:
            if len(door.sockets) >= door.max_sockets:
                self._refuse(429)
                return
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", websocket.accept_key(key))
        self.end_headers()
        self.wfile.flush()
        raw = websocket.Connection(self.connection, max_message=door.max_message_bytes)
        conn = _PlayersConn(raw)
        with door._lock:
            door.sockets.add(conn)
        try:
            while True:
                text = conn.receive()
                if not conn.authenticated and len(text.encode("utf-8")) > door.max_preauth_bytes:
                    conn.send(json.dumps({"t": "join_error", "error": "Message too large."}))
                    break
                try:
                    msg = json.loads(text)
                except ValueError:
                    continue
                if not isinstance(msg, dict):
                    continue
                t = msg.get("t")
                if not conn.authenticated:
                    if not door._allow_rate(("preauth", id(conn)), door.preauth_rate_limit):
                        conn.send(json.dumps({"t": "join_error", "error": "Slow down: too many requests."}))
                        continue
                    if t in ("hello", "join_enter"):
                        pkey = msg.get("playerKey")
                        if mgr is None:
                            conn.authenticated = True
                            conn.player_person = THE_PLAYERS
                        elif pkey:
                            sess = mgr.authenticate(pkey, conn)
                            if sess is None:
                                conn.send(json.dumps({
                                    "t": "join_rejected",
                                    "reason": "Your session expired or was removed. Pick a name to join.",
                                    "names": mgr.available_names(),
                                    "mapName": engine.display_name,
                                }))
                                continue
                            conn.authenticated = True
                            conn.player_key = pkey
                            conn.player_person = sess["person"]
                        else:
                            conn.send(json.dumps({
                                "t": "join_menu",
                                "names": mgr.available_names(),
                                "mapName": engine.display_name,
                            }))
                            continue
                        engine.connected(conn)
                        msg["t"] = "hello"
                        msg["role"] = "player"
                        msg["player_view"] = False
                        engine.received(conn, json.dumps(msg))
                    elif t == "join_list":
                        conn.send(json.dumps({
                            "t": "join_menu",
                            "names": mgr.available_names() if mgr else [],
                            "mapName": engine.display_name,
                        }))
                    elif t == "join_pick":
                        ok, res = mgr.request_join(conn, msg.get("name"))
                        if ok:
                            conn.send(json.dumps({"t": "join_waiting", "name": res}))
                        else:
                            conn.send(json.dumps({
                                "t": "join_error",
                                "error": res,
                                "names": mgr.available_names(),
                            }))
                    elif t == "req":
                        conn.send(json.dumps({
                            "t": "reply",
                            "id": msg.get("id"),
                            "ok": False,
                            "error": "Join first.",
                        }))
                    continue

                if mgr is not None and mgr.lookup_session(conn.player_key) is None:
                    conn.send(json.dumps({
                        "t": "join_removed",
                        "reason": "You were removed by the DM.",
                    }))
                    break
                if t not in ("hello", "req", "bye", "catchup"):
                    continue
                if t in ("req", "catchup"):
                    bucket = ("sess", conn.player_key) if conn.player_key else ("conn", id(conn))
                    if not door._allow_rate(bucket, door.rate_limit):
                        if t == "req":
                            conn.send(json.dumps({
                                "t": "reply",
                                "id": msg.get("id"),
                                "ok": False,
                                "error": "Slow down: too many requests.",
                            }))
                        continue
                if t == "req":
                    raw_args = msg.get("args")
                    if raw_args is not None and not isinstance(raw_args, dict):
                        conn.send(json.dumps({
                            "t": "reply",
                            "id": msg.get("id"),
                            "ok": False,
                            "error": "Invalid request arguments.",
                        }))
                        continue
                if t == "hello":
                    msg["role"] = "player"
                    msg["player_view"] = False
                    text = json.dumps(msg)
                engine.received(conn, text)
        except websocket.Closed:
            pass
        finally:
            with door._lock:
                door.sockets.discard(conn)
                door._rate_buckets.pop(("preauth", id(conn)), None)
                door._rate_buckets.pop(("conn", id(conn)), None)
            conn.close()
            if mgr is not None:
                mgr.disconnected(conn)
            if conn.authenticated:
                engine.disconnected(conn)
            self.close_connection = True
