"""Claude's check of Stage 16: attacks on the online game, written as a player (or a
stranger with the link) would try them. Each class is one part of the attack: the players'
door, joining, what a player asks, what a player is sent, typed text, pictures, the
installer, the tunnel. No browser here: test_screen_stage16_check.py plays a whole session.
"""

import base64
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import socket
import struct
import sys
import tempfile
import time
import unittest
import zipfile
import zlib

from helpers import rgba_png
from stage12_helpers import EngineCase

from hexmap import addons, storage, websocket
from hexmap.door import OPS, PLAYER_OPS
from hexmap.icons import IMAGE, Icon
from hexmap.images import IMAGE_PREFIX
from hexmap.model import SURFACE, FieldDef, TagError
from hexmap.paths import THROUGH
from hexmap.photos import MAP_PREFIX, PhotoFill, photo_name
from hexmap.rules import Condition, Group, Rule

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = ("HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM", "HEXPLORE_TEST_LOOPBACK",
       "HEXPLORE_TEST_LAN_IP", "HEXPLORE_CLOUDFLARED_FROM", "HEXPLORE_TUNNEL_TIMEOUT",
       "HEXPLORE_TEST_RATE_LIMIT", "HEXPLORE_CLOUDFLARED_BIN")
TUNNEL = "check-tunnel.trycloudflare.com"


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))


def png(w=8, h=8, extra=(), data=None, header=None, tail=b""):
    """A PNG with whatever parts a test wants in it."""
    rows = b"".join(b"\0" + b"\x40\x80\xc0\xff" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", header or struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + b"".join(chunk(k, d) for k, d in extra)
            + chunk(b"IDAT", zlib.compress(rows) if data is None else data)
            + chunk(b"IEND", b"") + tail)


class Player:
    """A player's page without a browser, keeping every raw message it was ever sent."""

    def __init__(self, port, name, headers=None):
        self.name = name
        self.port = port
        self.raw = []
        self.key = None
        self.next_id = 0
        self.connect()

    def connect(self):
        self.ws = websocket.connect(f"ws://127.0.0.1:{self.port}/ws",
                                    origin=f"http://127.0.0.1:{self.port}")
        self.ws.sock.settimeout(5.0)

    def send(self, msg):
        self.ws.send(json.dumps(msg))

    def receive(self):
        text = self.ws.receive()
        self.raw.append(text)
        return json.loads(text)

    def until(self, kind):
        while True:
            m = self.receive()
            if m.get("t") == kind:
                return m

    def ask(self, op, args=None):
        self.next_id += 1
        self.send({"t": "req", "id": self.next_id, "op": op, "args": args})
        while True:
            m = self.receive()
            if m.get("t") == "reply" and m.get("id") == self.next_id:
                return m

    def settle(self, wait=0.25):
        """Take in what is on its way."""
        out = []
        try:
            self.ws.sock.settimeout(wait)
            while True:
                out.append(self.receive())
        except (OSError, websocket.Closed):
            pass
        try:
            self.ws.sock.settimeout(5.0)
        except OSError:
            pass   # the door closed it
        return out

    def everything(self):
        return "\n".join(self.raw)

    def close(self):
        self.ws.close()


class OnlineCase(EngineCase):
    """An engine with Online Play installed from its built zip, and helpers to host a game
    and join it. Limits on how fast one may ask are out of the way unless a test sets them."""

    names = ("Ana", "Ben")

    def setUp(self):
        self._addons = tempfile.mkdtemp(prefix="hexplore-check-")
        self._saved = {k: os.environ.pop(k, None) for k in ENV}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        addons.install_online()
        super().setUp()
        self.players = []

    def tearDown(self):
        for p in self.players:
            p.close()
        super().tearDown()
        for k, v in self._saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
        for k in [k for k in sys.modules if k.split(".")[0] == "hexplore_online"]:
            del sys.modules[k]
        shutil.rmtree(self._addons, ignore_errors=True)

    @property
    def host(self):
        return self.engine.online_host

    def start(self, fast=True, names=None):
        self.on_engine(lambda e: e.doc.player_view.__setitem__("players",
                                                               list(names or self.names)))
        self.dm = self.screen()
        self.state = self.dm.request("online.host.start", {"sameHouse": True})["value"]
        self.port = self.state["port"]
        if fast:
            d = self.host.door
            d.rate_limit = d.sheet_rate_limit = d.say_rate_limit = d.preauth_rate_limit = 5000
        return self.dm

    def join(self, name):
        p = Player(self.port, name)
        self.players.append(p)
        p.send({"t": "hello"})
        p.until("join_menu")
        p.send({"t": "join_pick", "name": name})
        p.until("join_waiting")
        rid = next(r["id"] for r in self.host.state()["pending"] if r["name"] == name)
        self.assertTrue(self.dm.request("online.host.allow", {"id": rid})["value"]["ok"])
        p.key = p.until("join_allowed")["key"]
        p.send({"t": "join_enter", "playerKey": p.key})
        p.snapshot = p.until("snapshot")
        return p

    def http(self, path, headers=None, method="GET", host=None):
        """(status, headers, body): the path is sent exactly as given."""
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            c.putrequest(method, path, skip_host=True)
            c.putheader("Host", host or f"127.0.0.1:{self.port}")
            for k, v in (headers or {}).items():
                c.putheader(k, v)
            c.endheaders()
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def wait_for(self, fn, timeout=5.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            got = fn()
            if got:
                return got
            time.sleep(0.02)
        self.fail("it never happened")


class PlayersDoorTest(OnlineCase, unittest.TestCase):
    """Reaching for files, the DM's secret and other sites through the players' door."""

    def test_only_the_players_pages_and_files_come_out(self):
        path = os.path.join(self.tmp, "Secret Campaign.hexmap")
        self.on_engine(lambda e: storage.write_map(path, e.doc))
        self.on_engine(lambda e: setattr(e, "current_path", path))
        self.start()
        ok, headers, body = self.http("/play.html")
        self.assertEqual(ok, 200)
        self.assertNotIn(self.door.secret.encode(), body)
        inside = "/" + self.door.secret
        tries = [
            "/", "/index.html", "/play.html", inside + "/", inside + "/index.html",
            inside + "/main.js", inside + "/ws", inside + "/file", "/map.json", "/settings.json",
            "/user_data/settings.json", "/main.py", "/hexmap/server.py", "/online/README.txt",
            "/addon/hexplore_online/host_ui.js", "/host_ui.js", "/__init__.py", "/players_door.py",
            "/../server.py", "/../../main.py", "/../../../../../../etc/passwd",
            "/%2e%2e/server.py", "/..%2fserver.py", "/%2e%2e%2f%2e%2e%2fmain.py",
            "/%252e%252e%252fserver.py", "/..\\server.py", "/..%5cserver.py", "/....//server.py",
            "/icons/../server.py", "/icons/..%2f..%2f..%2fmain.py", "/pic/../server.py",
            "/pic/..%2f..%2fsettings.json", "/pic/%2e%2e%2fsettings.json", "/play.html%00.js",
            "//etc/passwd", "/C:/Windows/win.ini", "/file:///etc/passwd", "/" + "a" * 5000,
            "/" + os.path.basename(path).replace(" ", "%20"), path.replace(" ", "%20"),
            "http://127.0.0.1/main.py", "/play.html?key=" + self.door.secret,
        ]
        source = open(os.path.join(ROOT, "hexmap", "server.py"), "rb").read()[:200]
        for p in tries:
            with self.subTest(path=p[:60]):
                try:
                    status, _h, body = self.http(p)
                except http.client.HTTPException:
                    continue
                if status == 200:
                    self.assertIn(p.split("?")[0], ("/", "/index.html", "/play.html"))
                    self.assertIn(b"play.js", body)
                for leak in (source, b"root:", self.door.secret.encode(), b"HostManager",
                             b"import urllib", os.path.basename(path).encode()):
                    self.assertNotIn(leak, body)
        # Everything it does serve: the screen's own files and nothing else of the DM's.
        for p in ("main.js", "hostgame.js", "player.js", "savedialog.js"):
            status, _h, body = self.http("/" + p)
            if status == 200:
                self.assertTrue(os.path.isfile(os.path.join(ROOT, "hexmap", "screen", p)))

    def test_other_methods_hosts_and_sites_are_refused(self):
        self.start()
        for method in ("POST", "PUT", "DELETE", "OPTIONS", "TRACE", "CONNECT"):
            status, _h, _b = self.http("/play.html", method=method)
            self.assertGreaterEqual(status, 400, method)
        mine = f"127.0.0.1:{self.port}"
        for host in ("evil.example", f"evil.example:{self.port}", "127.0.0.1",
                     f"127.0.0.1:{self.door.port}", TUNNEL, mine + ".evil.example",
                     f"[::1]:{self.port}", f"0.0.0.0:{self.port}", mine + "@evil.example"):
            self.assertEqual(self.http("/play.html", host=host)[0], 403, host)
        for headers in ({"Origin": "http://evil.example"}, {"Origin": "null"},
                        {"Origin": f"https://{mine}"}, {"Origin": f"http://{mine}.evil.example"},
                        {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "no-cors",
                         "Sec-Fetch-Dest": "image"},
                        {"Sec-Fetch-Site": "cross-site", "Sec-Fetch-Mode": "websocket"}):
            self.assertEqual(self.http("/play.js", headers)[0], 403, headers)
        for origin in ("http://evil.example", "null", f"http://127.0.0.1:{self.door.port}"):
            with self.assertRaises((websocket.HandshakeError, websocket.Closed, OSError)):
                websocket.connect(f"ws://{mine}/ws", origin=origin).receive()
        with self.assertRaises((websocket.HandshakeError, websocket.Closed, OSError)):   # no origin at all
            websocket.connect(f"ws://{mine}/ws").receive()

    def test_the_players_door_is_no_way_to_the_dms_door(self):
        self.start()
        ana = self.join("Ana")
        for role in ("dm", "DM", "player"):
            p = Player(self.port, "?")
            self.players.append(p)
            p.send({"t": "hello", "role": role, "secret": self.door.secret,
                    "screen": self.dm.screen, "after": 0})
            self.assertEqual(p.receive()["t"], "join_menu")
        # Nor can someone in the game take the DM's screen for theirs.
        n = len(ana.raw)
        ana.send({"t": "hello", "role": "dm", "screen": self.dm.screen, "after": 0})
        ana.until("snapshot")
        fresh = "\n".join(ana.raw[n:])
        self.assertIn('"role": "player"', fresh.replace('":"', '": "'))
        self.assertNotIn("onlineHost", fresh)
        self.assertNotIn(self.door.secret, ana.everything())
        self.assertEqual(self.on_engine(lambda e: e.screens[self.dm.screen].person.role), "dm")

    def test_the_page_tells_no_one_the_other_addresses(self):
        os.environ["HEXPLORE_TEST_LAN_IP"] = "10.11.12.13"
        self.start()
        self.host.door.set_tunnel_host(TUNNEL)
        status, headers, body = self.http("/play.html", host=TUNNEL)
        self.assertEqual(status, 200)
        said = repr(headers) + body.decode()
        self.assertNotIn("10.11.12.13", said)
        self.assertNotIn("127.0.0.1", said)
        policy = headers["Content-Security-Policy"]
        for part in ("default-src 'self'", f"wss://{TUNNEL}", "frame-ancestors 'none'",
                     "base-uri 'none'", "form-action 'none'"):
            self.assertIn(part, policy)
        self.assertNotIn("script-src", policy)      # scripts: only this site's files
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")
        ana = Player(self.port, "Ana")
        self.players.append(ana)
        ana.send({"t": "hello"})
        ana.until("join_menu")
        self.assertNotIn("10.11.12.13", ana.everything())

    def test_a_connection_that_says_nothing_is_let_go_and_they_cannot_pile_up(self):
        self.start()
        handler = self.host.door.httpd.RequestHandlerClass
        self.assertTrue(0 < handler.timeout <= 60)
        saved, handler.timeout = handler.timeout, 0.3
        try:
            s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
            s.sendall(b"GET /play.html HT")      # never finished
            self.assertEqual(s.recv(100), b"")
            s.close()
        finally:
            handler.timeout = saved
        self.host.door.httpd.max_connections = 5
        held = []
        for _ in range(12):
            s = socket.create_connection(("127.0.0.1", self.port), timeout=1.5)
            s.sendall(b"GET /")
            held.append(s)
        cut = 0
        for s in held:
            s.settimeout(0.2)
            try:
                cut += s.recv(1) == b""
            except socket.timeout:
                pass
            except OSError:
                cut += 1
            s.close()
        self.assertGreaterEqual(cut, 7)
        self.wait_for(lambda: self.host.door.httpd._open == 0)
        self.assertEqual(self.http("/play.html")[0], 200)

    def test_a_player_who_stops_reading_holds_nobody_up(self):
        self.start()
        ana, ben = self.join("Ana"), self.join("Ben")
        # Ana's page stops reading; the DM's map keeps changing and Ben keeps playing.
        big = [{"id": f"x{i}", "sender": "DM", "to": None, "text": "z" * 500} for i in range(1500)]
        self.on_engine(lambda e: e.doc.player_layer.chat.extend(big))
        for _ in range(30):
            ana.send({"t": "hello"})
        worst = 0.0
        for i in range(20):
            t = time.monotonic()
            self.on_engine(lambda e, i=i: e.doc.set_paint((i % 5, 1), f"#{i:02x}3344"))
            self.assertTrue(ben.ask("ping", {})["ok"])
            worst = max(worst, time.monotonic() - t)
        self.assertLess(worst, 2.0)
        self.assertTrue(self.dm.request("online.host.remove", {"name": "Ana"})["value"]["ok"])

    def test_the_tests_own_settings_never_loosen_the_door(self):
        os.environ["HEXPLORE_TEST_RATE_LIMIT"] = "0"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "evil.example"
        os.environ["HEXPLORE_CLOUDFLARED_BIN"] = sys.executable
        self.start(fast=False)
        from hexplore_online import players_door, tunnel
        self.assertEqual(self.host.door.rate_limit, players_door.DEFAULT_RATE_LIMIT)
        self.assertFalse(tunnel.is_installed())     # an unchecked program is never run
        for limit in (0, -5):
            self.host.door.rate_limit = limit
            allowed = [self.host.door._allow_rate(("t", limit), limit) for _ in range(5)]
            self.assertEqual(allowed, [True, False, False, False, False])
        os.environ.pop("HEXPLORE_TEST_LOOPBACK")
        self.assertNotEqual(players_door.local_lan_ip(), "evil.example")


class JoiningTest(OnlineCase, unittest.TestCase):
    """Getting in without the DM's Allow, as someone else, or by asking without end."""

    def test_nothing_of_the_game_before_the_dm_allows(self):
        self.on_engine(lambda e: e.doc.set_name([(1, 1)], "Hidden Keep"))
        self.start()
        p = Player(self.port, "Ana")
        self.players.append(p)
        p.send({"t": "hello"})
        p.until("join_menu")
        p.send({"t": "join_pick", "name": "Ana"})
        p.until("join_waiting")
        for msg in ({"t": "req", "id": 1, "op": "hover", "args": {"h": [1, 1]}},
                    {"t": "catchup", "after": 0}, {"t": "join_enter", "playerKey": ""},
                    {"t": "join_enter", "playerKey": "A" * 32}, {"t": "join_enter"},
                    {"t": "join_enter", "playerKey": ["x"]}, {"t": "join_enter", "playerKey": 7},
                    {"t": "hello", "playerKey": "Ana"}, {"t": "bye"}, {"t": None}, {}, [], 5):
            p.send(msg)
        p.settle()
        self.assertNotIn("Hidden Keep", p.everything())
        self.assertNotIn("snapshot", [json.loads(r)["t"] for r in p.raw])
        self.assertEqual(self.on_engine(lambda e: len(e.screens)), 1)
        # Pictures need the key too.
        self.assertIn(self.http("/pic/x.png?k=nope")[0], (403, 404))

    def test_keys_names_and_leaving(self):
        self.start()
        ana = self.join("Ana")
        self.assertGreaterEqual(len(ana.key), 30)
        menu = Player(self.port, "?")
        self.players.append(menu)
        menu.send({"t": "hello"})
        self.assertEqual(menu.until("join_menu")["names"], ["Ben"])
        for name in ("Ana", "ana", "Zed", "DM", "", None, 4, ["Ben"], "Ben\0", "B" * 5000):
            menu.send({"t": "join_pick", "name": name})
            self.assertEqual(menu.receive()["t"], "join_error", repr(name)[:20])
        # Two who ask for one name: the second is told, and only one gets in.
        menu.send({"t": "join_pick", "name": "Ben"})
        menu.until("join_waiting")
        other = Player(self.port, "?")
        self.players.append(other)
        other.send({"t": "join_pick", "name": "Ben"})
        self.assertEqual(other.receive()["t"], "join_error")
        # Removed: the key is dead at once, on every connection and for pictures.
        self.dm.request("online.host.remove", {"name": "Ana"})
        ana.until("join_removed")
        with self.assertRaises((websocket.Closed, OSError)):
            for _ in range(5):
                ana.receive()
        ana.connect()
        ana.send({"t": "join_enter", "playerKey": ana.key})
        self.assertEqual(ana.receive()["t"], "join_rejected")

    def test_a_name_taken_off_the_list_is_out_at_once(self):
        self.start()
        ana, ben = self.join("Ana"), self.join("Ben")
        self.on_engine(lambda e: e.doc.rename_player("Ana", "Anna"))
        ana.until("join_removed")
        n = len(ana.raw)
        self.on_engine(lambda e: e.doc.set_name([(1, 1)], "After Ana"))
        ana.settle()
        self.assertNotIn("After Ana", "\n".join(ana.raw[n:]))
        self.assertEqual([p["name"] for p in self.host.state()["players"]], ["Ben"])
        # Another map, without Ben: he is out too, and sees nothing of it.
        path = os.path.join(self.tmp, "Other.hexmap")

        def other(e):
            storage.write_map(path, e.doc)
            data, _ = storage.read_map(path)
            data.player_view["players"] = ["Cleo"]
            data.name = "Other"
            e.doc.load(data)
            e.doc.set_name([(2, 2)], "Other Map Town")
        self.on_engine(other)
        ben.until("join_removed")
        ben.settle()
        self.assertNotIn("Other Map Town", ben.everything())

    def test_names_that_would_pass_for_someone_else(self):
        for name in ("DM", "dm", " Dm ", "Everyone", "all", "", "\u202e", "x" * 61, None):
            with self.assertRaises(TagError):
                self.on_engine(lambda e, n=name: e.doc.add_player(n))
        self.on_engine(lambda e: e.doc.add_player("Ana\nLee\u202e"))
        self.assertEqual(self.on_engine(lambda e: e.doc.player_view["players"]), ["Ana Lee"])

    def test_asking_without_end(self):
        names = [f"P{i}" for i in range(12)]
        self.start(fast=False, names=names)
        ps = []
        said = []
        for name in names[:6]:       # one address may have only a few waiting
            p = Player(self.port, name)
            self.players.append(p)
            ps.append(p)
            p.send({"t": "join_pick", "name": name})
            said.append(p.receive()["t"])
        self.assertEqual(said, ["join_waiting"] * 3 + ["join_error"] * 3)
        # Asking again and again doesn't tell the DM again and again.
        self.dm.pump()
        n = len(self.dm.numbered)
        for _ in range(8):
            ps[0].send({"t": "join_pick", "name": "P0"})
        ps[0].settle()
        self.dm.pump()
        self.assertFalse([m for m in self.dm.numbered[n:] if m.get("onlineNotice")])
        # And past the limit the messages aren't even looked at.
        for _ in range(60):
            ps[0].send({"t": "join_list"})
        answers = [m["t"] for m in ps[0].settle()]
        self.assertLess(answers.count("join_menu"), 15)
        # The DM's no counts: after a few, that address is not asked about again for a while.
        for r in self.host.state()["pending"]:
            self.dm.request("online.host.deny", {"id": r["id"]})
        time.sleep(1.1)
        ps[1].settle(0.1)
        ps[1].send({"t": "join_pick", "name": "P1"})
        m = ps[1].receive()
        self.assertEqual(m["t"], "join_error")
        self.assertIn("Try again later", m["error"])
        self.assertEqual(self.host.state()["pending"], [])
        # Connections from one address are counted too.
        self.host.door.max_sockets_each = 8
        extra = 0
        with self.assertRaises((websocket.HandshakeError, websocket.Closed, OSError)):
            for _ in range(12):
                p = Player(self.port, "?")
                self.players.append(p)
                p.send({"t": "join_list"})
                p.receive()
                extra += 1
        self.assertLessEqual(extra, 2)

    def test_over_the_tunnel_each_player_has_their_own_limits(self):
        self.start()
        self.host.door.set_tunnel_host(TUNNEL)

        def address(extra):
            s = socket.create_connection(("127.0.0.1", self.port), timeout=5)
            s.sendall((f"GET /ws HTTP/1.1\r\nHost: {extra.pop('Host')}\r\n"
                       f"Origin: {extra.pop('Origin')}\r\nUpgrade: websocket\r\n"
                       "Connection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
                       "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                       + "".join(f"{k}: {v}\r\n" for k, v in extra.items()) + "\r\n").encode())
            self.assertIn(b"101", s.recv(300))
            self.addCleanup(s.close)
            new = self.wait_for(lambda: {c.address for c in self.host.door.sockets} - seen)
            seen.update(new)
            return new
        seen = set()
        over = {"Host": TUNNEL, "Origin": "https://" + TUNNEL}
        self.assertEqual(address(dict(over, **{"CF-Connecting-IP": "203.0.113.5"})),
                         {"net:203.0.113.5"})
        self.assertEqual(address(dict(over, **{"CF-Connecting-IP": "203.0.113.9"})),
                         {"net:203.0.113.9"})
        # In the house nobody can say they are someone else.
        home = {"Host": f"127.0.0.1:{self.port}", "Origin": f"http://127.0.0.1:{self.port}"}
        self.assertEqual(address(dict(home, **{"CF-Connecting-IP": "1.2.3.4"})), {"127.0.0.1"})


def secrets_map(e):
    """A map with one of everything to hide: `secrets` are words no player may ever get,
    `shown` ones they may. Pictures by what they are of."""
    doc = e.doc
    pics = {}
    for i, what in enumerate(("cave", "local", "icon", "palette", "token", "layer", "local_layer",
                              "seen")):
        data = rgba_png(8, 8, (20 + 25 * i, 90, 200 - 20 * i, 255))
        name = photo_name(data)
        pics[what] = (name, data)
        e.files.photo_store.write(name, data)
        doc.assets[MAP_PREFIX + name] = data
    ids = {"pics": {k: v[0] for k, v in pics.items()}}
    cave = ids["cave"] = doc.add_level("SECRET Caves", 1)
    doc.show_level(cave)
    doc.set_name([(1, 1)], "SECRET cave hex")
    doc.set_paint((1, 1), PhotoFill(pics["cave"][0]))
    ids["cave_token"] = doc.place_token("SECRET cave token", Icon(shape="star"), (2, 2))
    doc.show_level(SURFACE)
    ids["local"] = doc.add_scale("SECRET Local", 3)
    doc.dive((0, 0))
    doc.set_name([(0, 0)], "SECRET local hex")
    doc.set_paint((0, 0), PhotoFill(pics["local"][0]))
    name, data = pics["local_layer"]
    doc.add_image("SECRET local layer", IMAGE_PREFIX + name, data, (8, 8), (0.0, 0.0, 2.0, 2.0))
    doc.scale_up()
    name, data = pics["layer"]
    ids["layer"] = doc.add_image("SECRET layer name", IMAGE_PREFIX + name, data, (8, 8),
                                 (0.0, 0.0, 3.0, 3.0))
    # Tags, fields and a rule.
    tag = ids["tag"] = doc.create_tag("SECRET tag", fields=[FieldDef("f_sec", "SECRET field")])
    auto = doc.create_tag("SECRET auto tag")
    doc.set_rules([Rule(name="SECRET rule", enabled=True,
                        when=Group("and", [Condition("tag", tag)]), add=auto)])
    doc.assign_tag([(3, 3)], tag)
    doc.set_field([(3, 3)], "f_sec", "SECRET value")
    doc.set_name([(3, 3)], "SECRET name")
    doc.set_notes([(3, 3)], "SECRET notes")
    # Icons: one hidden by itself, one seen; a palette of the DM's own with more in it.
    pal = ids["palette"] = doc.create_icon_palette("Monsters", icons=[
        Icon(shape="star", name="Goblin"), Icon(shape="star", fill="#123456", name="SECRET boss"),
        Icon(shape=IMAGE, picture=pics["palette"][0], picture_name="SECRET drawing",
             name="SECRET dragon")])
    goblin, boss, dragon = doc.icon_palette(pal).icons
    ids["boss"], ids["dragon"], ids["goblin"] = boss.id, dragon.id, goblin.id
    doc.place_icon([(4, 1)], goblin)
    doc.place_icon([(4, 2)], Icon(shape=IMAGE, picture=pics["icon"][0], name="SECRET icon"))
    ids["hidden_icon"] = doc.cells[(4, 2)].icons[0].id
    doc.set_icon_hidden((4, 2), ids["hidden_icon"], True)
    doc.place_icon([(4, 3)], Icon(shape=IMAGE, picture=pics["seen"][0]))
    # Routes and portals, one of each hidden; and portals into what isn't open.
    ids["route"] = doc.draw_path(THROUGH, [(5, 1), (6, 1)], "ps_river", name="SECRET river")
    doc.set_path_hidden(ids["route"], True)
    doc.draw_path(THROUGH, [(5, 2), (6, 2)], "ps_road", name="Kings Road")
    a, b = ((SURFACE, 0), (7, 1)), ((SURFACE, 0), (8, 1))
    doc.add_link(a, b)
    doc.set_link_hidden(a, b, True)
    doc.add_link(((SURFACE, 0), (7, 2)), ((cave, 0), (1, 1)))
    # Tokens.
    ids["mine"] = doc.place_token("Ana hero", Icon(shape="star"), (2, 1), owners=["Ana"],
                                  everyone=False)
    ids["his"] = doc.place_token("Ben hero", Icon(shape="star"), (2, 2), owners=["Ben"],
                                 everyone=False)
    ids["hidden_token"] = doc.place_token(
        "SECRET token", Icon(shape=IMAGE, picture=pics["token"][0]), (2, 3), hidden=True)
    for kind in ("name", "terrain", "tags", "fields", "notes", "routes", "portals"):
        doc.set_player_hover(kind, False)
    return ids


class WhatAPlayerGetsTest(OnlineCase, unittest.TestCase):
    """Everything a player was ever sent, read raw: by id, by name and by picture."""

    def setUp(self):
        super().setUp()
        self.ids = self.on_engine(secrets_map)
        self.start()

    def look_everywhere(self, p):
        """Ask for all a player can ask about, on every hex of every sheet they can reach."""
        for args in ({"size": 24}, {"size": 60}):
            p.ask("routes", args)
        for h in [(q, r) for q in range(9) for r in range(-1, 5)]:
            p.ask("hover", {"h": list(h)})
            p.ask("scale.dive", {"h": list(h)})
        for op, args in (("level.step", {"delta": 1}), ("level.step", {"delta": -1}),
                         ("scale.up", {}), ("level.show", {"level": self.ids["cave"]}),
                         ("scale.show", {"scale": self.ids["local"]}),
                         ("view", {"sheet": [self.ids["cave"], 0, None]}),
                         ("view", {"sheet": [SURFACE, self.ids["local"], [0, 0]]}),
                         ("portal.go", {"end": [[self.ids["cave"], 0], [1, 1]]}),
                         ("portal.go", {"end": [[SURFACE, 0], [8, 1]]}),
                         ("online.char.palettes", {})):
            p.ask(op, args)
        p.settle()

    def assertClean(self, p, *more):
        said = p.everything()
        for word in ("SECRET", self.ids["cave"], self.ids["hidden_icon"], self.ids["route"],
                     self.ids["hidden_token"], self.ids["cave_token"], self.ids["boss"],
                     self.ids["dragon"], self.ids["tag"], "f_sec") + more:
            at = said.find(word)
            self.assertEqual(at, -1, f"{word}: ...{said[max(0, at - 200):at + 80]}")
        for what in ("cave", "local", "icon", "palette", "token", "local_layer"):
            self.assertNotIn(self.ids["pics"][what], said, what)

    def picture(self, p, what):
        return self.http(f"/pic/{self.ids['pics'][what]}?k={p.key}")[0]

    def test_nothing_hidden_or_unopened_is_ever_sent(self):
        ana = self.join("Ana")
        self.look_everywhere(ana)
        self.assertClean(ana)
        for what in ("cave", "local", "icon", "palette", "token", "local_layer"):
            self.assertIn(self.picture(ana, what), (403, 404), what)
        for what in ("layer", "seen"):
            self.assertEqual(self.picture(ana, what), 200, what)
        # The DM works on, on what they can't see: still nothing.
        def work(e):
            d = e.doc
            d.set_name([(3, 3)], "SECRET renamed")
            d.set_notes([(3, 3)], "SECRET more notes")
            d.update_icons([((4, 2), self.ids["hidden_icon"])], {"fill": "#ff0000"})
            d.rename_path(self.ids["route"], "SECRET stream")
            d.move_token(self.ids["hidden_token"], (3, 2))
            d.show_level(self.ids["cave"])
            d.set_name([(4, 4)], "SECRET new cave")
            d.set_paint((4, 4), "#101010")
            d.show_level(SURFACE)
            d.rename_image(self.ids["layer"], "SECRET layer again")
        self.on_engine(work)
        self.dm.request("undo", {})
        self.dm.request("redo", {})
        ana.settle()
        self.look_everywhere(ana)
        self.assertClean(ana)

    def test_each_kind_hidden_goes_from_what_is_sent_and_from_the_pictures(self):
        for kind in ("routes", "icons", "portals", "image_layers"):
            self.on_engine(lambda e, k=kind: e.doc.set_player_hide(k, True))
        self.on_engine(lambda e: [e.doc.set_player_hover(s, True) for s in ("routes", "portals")])
        ana = self.join("Ana")
        self.look_everywhere(ana)
        said = ana.everything()
        self.assertClean(ana, "Kings Road")
        for what in ("layer", "seen"):
            self.assertNotIn(self.ids["pics"][what], said)
            self.assertIn(self.picture(ana, what), (403, 404))
        self.assertEqual(ana.snapshot["images"], [])
        for look in ana.snapshot["looks"].values():
            self.assertFalse({"i", "m", "v"} & set(look), look)
        # The DM's icons can't be learned from the palettes either.
        self.assertNotIn("Goblin", said)
        # Shown again, they come; hidden again, they go from a page that had them.
        self.on_engine(lambda e: e.doc.set_player_hide("image_layers", False))
        ana.settle()
        self.assertEqual(self.picture(ana, "layer"), 200)
        self.on_engine(lambda e: e.doc.set_player_hide("image_layers", True))
        ana.settle()
        self.assertIn(self.picture(ana, "layer"), (403, 404))

    def test_a_hover_section_that_is_off_says_nothing(self):
        def shown(e):
            d = e.doc
            d.set_name([(6, 3)], "NAMEHERE")
            d.set_notes([(6, 3)], "NOTESHERE")
            t = d.create_tag("TAGHERE", fields=[FieldDef("f_here", "FIELDHERE")])
            d.assign_tag([(6, 3)], t)
            d.set_field([(6, 3)], "f_here", "VALUEHERE")
            d.draw_path(THROUGH, [(6, 3), (7, 3)], "ps_road", name="ROUTEHERE")
            d.set_name([(8, 3)], "FARNAME")
            d.add_link(((SURFACE, 0), (6, 3)), ((SURFACE, 0), (8, 3)))
        self.on_engine(shown)
        ana = self.join("Ana")
        words = {"name": "NAMEHERE", "notes": "NOTESHERE", "tags": "TAGHERE",
                 "fields": "VALUEHERE", "routes": "ROUTEHERE"}
        n = len(ana.raw)
        ana.ask("hover", {"h": [6, 3]})
        for w in list(words.values()) + ["FARNAME", "FIELDHERE"]:
            self.assertNotIn(w, "\n".join(ana.raw), w)
        for sec in list(words) + ["portals", "terrain"]:
            self.on_engine(lambda e, s=sec: e.doc.set_player_hover(s, True))
            ana.settle(0.1)
            n = len(ana.raw)
            ana.ask("hover", {"h": [6, 3]})
            said = "\n".join(ana.raw[n:])
            for other, w in words.items():
                (self.assertIn if other == sec else self.assertNotIn)(w, said, (sec, other))
            self.assertNotIn("FARNAME", said, sec)   # the far hex's name is a name too
            self.on_engine(lambda e, s=sec: e.doc.set_player_hover(s, False))

    def test_other_peoples_whispers_and_characters(self):
        ana, ben = self.join("Ana"), self.join("Ben")
        self.dm.request("online.chat.send", {"text": "SECRET to ben", "to": "Ben"})
        ben.ask("online.chat.send", {"text": "SECRET to dm", "to": "DM"})
        data = rgba_png(16, 16, (9, 8, 7, 255))
        self.assertTrue(ben.ask("online.char.submit", {
            "name": "SECRET character",
            "imageBase64": base64.b64encode(data).decode()})["ok"])
        self.assertTrue(ana.ask("online.chat.send", {"text": "psst", "to": "Ben"})["ok"])
        ana.settle()
        ana.close()
        ana.connect()
        ana.send({"t": "join_enter", "playerKey": ana.key})
        snap = ana.until("snapshot")
        self.assertClean(ana)
        self.assertNotIn(photo_name(data), ana.everything())
        self.assertIn(self.http(f"/pic/{photo_name(data)}?k={ana.key}")[0], (403, 404))
        # What Ana said is hers and Ben's; the DM never gets it, nor does the saved map.
        self.assertIn("psst", json.dumps(snap["onlineChatSnapshot"]))
        self.assertIn("psst", "\n".join(json.dumps(m) for m in ben.settle()) + ben.everything())
        self.dm.pump()
        self.assertNotIn("psst", json.dumps(self.dm.numbered))
        self.assertNotIn("psst", json.dumps(self.on_engine(lambda e: e.doc.player_layer.to_dict())))
        # Out and in again under the same name isn't the same person.
        self.dm.request("online.host.remove", {"name": "Ben"})
        ben2 = self.join("Ben")
        self.assertNotIn("psst", ben2.everything())

    def test_hold_keeps_everything_back_until_release(self):
        ana = self.join("Ana")
        self.assertTrue(self.dm.request("hold", {"on": True})["ok"])

        def held(e):
            d = e.doc
            d.set_player_hover("name", True)
            d.set_name([(5, 3)], "HELD name")
            d.set_paint((5, 3), "#abcdef")
            d.draw_path(THROUGH, [(1, 3), (2, 3)], "ps_road", name="HELD road")
            d.set_player_level(self.ids["cave"], True)
            self.ids["held_token"] = d.place_token("HELD token", Icon(shape="star"), (5, 4))
            d.set_token_hidden(self.ids["hidden_token"], False)
            d.edit_token(self.ids["his"], name="HELD renamed")
            d.move_token(self.ids["his"], (3, 2))
        self.on_engine(held)
        self.look_everywhere(ana)
        said = ana.everything()
        for w in ("HELD", "abcdef", "SECRET", self.ids["held_token"], self.ids["hidden_token"],
                  self.ids["pics"]["token"]):
            self.assertNotIn(w, said)
        # Moves stay live, the DM's too; and Release is offered for what waits.
        moved = next(json.loads(r)["tokens"] for r in reversed(ana.raw) if '"tokens"' in r)
        self.assertIn([3, 2], [[t["q"], t["r"]] for t in moved if t["id"] == self.ids["his"]])
        self.assertTrue(self.on_engine(lambda e: e.hold_state()["held"]))
        # A character the DM approves shows at once; a token the DM hides goes at once.
        ana.ask("online.char.submit", {"name": "Moss", "paletteId": "ipal_shapes",
                                       "iconId": "p_star"})
        cid = self.host.state()["characters"][0]["id"]
        tid = self.dm.request("online.char.approve", {"id": cid})["value"]["tokenId"]
        self.on_engine(lambda e: e.doc.set_token_hidden(self.ids["his"], True))
        ana.settle()
        ids = [t["id"] for t in next(json.loads(r)["tokens"] for r in reversed(ana.raw)
                                     if '"tokens"' in r)]
        self.assertIn(tid, ids)
        self.assertNotIn(self.ids["his"], ids)
        # Coming back during Hold shows nothing either.
        ana.close()
        ana.connect()
        ana.send({"t": "join_enter", "playerKey": ana.key})
        ana.until("snapshot")
        self.look_everywhere(ana)
        self.assertNotIn("HELD", ana.everything())
        self.assertNotIn(self.ids["held_token"], ana.everything())
        self.dm.request("hold.release", {})
        ana.settle()
        ana.ask("hover", {"h": [5, 3]})
        self.assertIn("HELD name", ana.everything())
        self.assertIn("HELD token", ana.everything())
        self.assertFalse(self.on_engine(lambda e: e.hold_state()["held"]))

    def test_coming_back_never_brings_what_was_hidden_meanwhile(self):
        """A page that asks for the messages it missed gets the map as it is now."""
        self.on_engine(lambda e: e.doc.set_player_hover("name", True))
        ana = self.join("Ana")
        first = ana.settle()
        n = max([ana.snapshot["n"]] + [m["n"] for m in first if "n" in m])
        screen = next(json.loads(r)["screen"] for r in ana.raw if json.loads(r)["t"] == "welcome")
        ana.close()
        self.wait_for(lambda: not self.host.state()["players"][0]["connected"])
        self.on_engine(lambda e: e.doc.draw_path(THROUGH, [(1, 3), (2, 3)], "ps_road",
                                                 name="BRIEF road"))
        tid = self.on_engine(lambda e: e.doc.place_token("BRIEF token", Icon(shape="star"), (5, 4)))
        self.on_engine(lambda e: e.doc.set_token_hidden(tid, True))
        k = len(ana.raw)
        ana.connect()
        ana.send({"t": "join_enter", "playerKey": ana.key, "screen": screen, "after": n})
        ana.until("snapshot")
        ana.send({"t": "catchup", "after": n})
        ana.settle()
        self.assertNotIn("BRIEF token", "\n".join(ana.raw[k:]))

    def test_a_token_says_its_name_only_when_names_show(self):
        ana = self.join("Ana")
        self.assertNotIn("Ben hero", ana.everything())
        self.on_engine(lambda e: e.doc.set_player_hover("name", True))
        ana.settle()
        self.assertIn("Ben hero", ana.everything())


class WhatAPlayerAsksTest(OnlineCase, unittest.TestCase):
    """Every request there is, with every wrong thing in it."""

    JUNK = (None, True, 0, -1, 10 ** 30, 1.5, float("nan"), float("inf"), "", "x", "x" * 20000,
            "\ud800", [], [1], [None, None], [1, 2, 3], ["a", "b"], [10 ** 30, 10 ** 30], {},
            {"a": 1}, [[]], [[[[1]]]])
    ARGS = {
        "ping": ("echo",), "view": ("pan", "zoom", "center", "sheet", "level", "size", "mode"),
        "routes": ("size",), "hover": ("h",), "level.step": ("delta",), "level.show": ("level",),
        "scale.dive": ("h",), "scale.up": ("x",), "scale.show": ("scale",), "portal.go": ("end",),
        "token.move": ("id", "h"), "online.char.palettes": ("x",),
        "online.char.submit": ("name", "imageBase64", "paletteId", "iconId"),
        "online.chat.send": ("text", "to"), "online.ping": ("h",),
    }

    def setUp(self):
        super().setUp()
        self.ids = self.on_engine(secrets_map)
        self.start()

    def state_of_map(self):
        def read(e):
            d = e.doc
            tokens = {t.id: t.h for t in d.player_layer.tokens}
            return tokens, json.dumps(d.player_view), d.sheet.key, d.history.undo_label(), len(d.cells)
        return self.on_engine(read)

    def test_the_one_list_of_what_players_may_ask(self):
        may = PLAYER_OPS | set(self.on_engine(lambda e: e.addon_player_ops))
        self.assertEqual(set(self.ARGS), may)       # a new one must be attacked here too
        ana = self.join("Ana")
        before = self.state_of_map()
        ops = (set(OPS) | set(self.on_engine(lambda e: e.addon_ops))) - may
        self.assertGreater(len(ops), 60)
        for op in sorted(ops):
            r = ana.ask(op, {"id": self.ids["his"], "h": [1, 1], "name": "Ana", "on": True})
            self.assertFalse(r["ok"], op)
        self.assertEqual(self.state_of_map(), before)

    def test_every_request_with_wrong_missing_and_huge_values(self):
        ana, ben = self.join("Ana"), self.join("Ben")
        before = self.state_of_map()
        for op, names in self.ARGS.items():
            calls = [None, [], "x", 5, {}] + [{n: j} for n in names for j in self.JUNK]
            if op == "token.move":
                calls = [c for c in calls if c != {}] + [{"id": self.ids["mine"], "h": j}
                                                         for j in self.JUNK if j != [1, 2, 3]]
            for args in calls:
                r = ana.ask(op, args)
                if not r["ok"]:
                    self.assertIsInstance(r["error"], str)
                    for inside in ("Error:", "Traceback", "hexmap", "object has no", ".py"):
                        self.assertNotIn(inside, r["error"], (op, args if args else None))
        after = self.state_of_map()
        self.assertEqual(before, after)
        self.assertNotIn("SECRET", ana.everything())
        self.assertTrue(ben.ask("hover", {"h": [1, 1]})["ok"])
        self.assertTrue(self.dm.request("hover", {"h": [1, 1]})["ok"])
        for op in (None, 5, [], {}, ["ping"], "x" * 5000, "__class__", "undo\0"):
            self.assertFalse(ana.ask(op, {})["ok"])
        for t in (None, 5, [], {}, "welcome", "snapshot"):
            ana.send({"t": t})
        self.assertTrue(ana.ask("ping", {})["ok"])

    def test_other_peoples_tokens_and_the_dms(self):
        ana = self.join("Ana")
        for tid in (self.ids["his"], self.ids["hidden_token"], self.ids["cave_token"], "tok-nope"):
            at = self.on_engine(lambda e, t=tid: getattr(e.doc.token(t), "h", None))
            r = ana.ask("token.move", {"id": tid, "h": [4, 4], "player": "Ben", "owners": ["Ana"]})
            self.assertFalse(r["ok"], tid)
            self.assertNotIn("SECRET", json.dumps(r))
            self.assertEqual(self.on_engine(lambda e, t=tid: getattr(e.doc.token(t), "h", None)), at)
        # One that is hidden and one that isn't there get the same answer.
        a, b = (ana.ask("token.move", {"id": t, "h": [4, 4]})["error"]
                for t in (self.ids["hidden_token"], "tok-nope"))
        self.assertEqual(a, b)
        for h in ([500, 500], [-40, 0], [10 ** 9, 0]):
            self.assertFalse(ana.ask("token.move", {"id": self.ids["mine"], "h": h})["ok"])
        self.assertTrue(ana.ask("token.move", {"id": self.ids["mine"], "h": [3, 1]})["ok"])
        self.assertTrue(ana.ask("token.move", {"id": self.ids["mine"], "h": [2, 1]})["ok"])

    def test_a_player_never_disturbs_the_dms_work(self):
        ana = self.join("Ana")
        self.on_engine(lambda e: e.doc.set_paint((0, 1), "#111111"))
        self.on_engine(lambda e: e.doc.set_paint((0, 1), "#222222"))
        self.on_engine(lambda e: e.doc.undo())
        self.assertTrue(self.on_engine(lambda e: e.doc.history.redo_label()))
        ana.ask("hover", {"h": [1, 1]})
        ana.ask("online.chat.send", {"text": "hi"})
        self.assertTrue(ana.ask("token.move", {"id": self.ids["mine"], "h": [3, 1]})["ok"])
        self.assertTrue(self.on_engine(lambda e: e.doc.history.redo_label()))   # still there to redo
        # Hundreds of moves don't push the DM's own steps out of the undo list.
        for i in range(320):
            self.assertTrue(ana.ask("token.move", {"id": self.ids["mine"],
                                                   "h": [2 + i % 2, 1]})["ok"])
        self.on_engine(lambda e: e.doc.redo())
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[(0, 1)].paint), "#222222")
        self.dm.request("undo", {})
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[(0, 1)].paint), "#111111")
        # During Hold as well, a player's move is never the DM's to undo.
        self.dm.request("hold", {"on": True})
        self.assertTrue(ana.ask("token.move", {"id": self.ids["mine"], "h": [1, 2]})["ok"])
        self.assertEqual(self.on_engine(lambda e: e.doc.history.undo_stack[-1].who), "player:Ana")

    def test_asking_too_fast_and_opening_page_after_page(self):
        ana = self.join("Ana")
        d = self.host.door
        from hexplore_online import players_door as pd
        d.rate_limit, d.sheet_rate_limit, d.say_rate_limit = (
            pd.DEFAULT_RATE_LIMIT, pd.DEFAULT_SHEET_RATE, pd.DEFAULT_SAY_RATE)
        time.sleep(1.1)

        def burst(op, args, n):
            return sum(ana.ask(op, args)["ok"] for _ in range(n))
        self.assertLessEqual(burst("level.show", {"level": SURFACE}, 30), 10)
        time.sleep(1.1)
        self.assertLessEqual(burst("online.chat.send", {"text": "spam"}, 40), 20)
        time.sleep(1.1)
        k = len(ana.raw)
        for _ in range(40):
            ana.send({"t": "hello"})
        ana.settle()
        self.assertLessEqual(sum('"snapshot"' in r[:40] for r in ana.raw[k:]), 10)
        # One connection is one screen, and pages that come and go don't pile up.
        for _ in range(8):
            time.sleep(0.25)
            ana.close()
            ana.connect()
            ana.send({"t": "join_enter", "playerKey": ana.key})
            ana.until("snapshot")
        mine = self.on_engine(lambda e: [s for s in e.screens.values() if s.person.name == "Ana"])
        self.assertLessEqual(len(mine), 4)

    def test_broken_frames_and_deep_nesting(self):
        self.start()
        for bad in (b"[" * 5000, b'{"t":' * 3000, b"\xff\xfe\x00", b"nonsense", b"null"):
            ana = Player(self.port, "?")
            self.players.append(ana)
            ana.ws.sock.sendall(websocket.frame(websocket.TEXT, bad, mask=True))
            ana.settle(0.1)
        self.assertEqual(self.http("/play.html")[0], 200)
        self.assertTrue(self.join("Ana").ask("ping", {})["ok"])


class TypedTextTest(OnlineCase, unittest.TestCase):
    """What a player types ends up on other people's screens and in the DM's file."""

    BAD = ("\ud800half", "a\0b", "turn\u202eed", "line\nline\u2028line", "<img src=x onerror=1>")

    def test_it_is_kept_plain_and_the_map_still_saves(self):
        path = os.path.join(self.tmp, "Night.hexmap")
        self.on_engine(lambda e: storage.write_map(path, e.doc))
        self.on_engine(lambda e: setattr(e, "current_path", path))
        self.start()
        ana = self.join("Ana")
        for text in self.BAD:
            self.assertTrue(ana.ask("online.chat.send", {"text": text})["ok"])
            self.assertTrue(ana.ask("online.char.submit", {
                "name": text, "paletteId": "ipal_shapes", "iconId": "p_star"})["ok"])
        for ch in self.host.state()["characters"]:
            self.assertTrue(self.dm.request("online.char.approve", {"id": ch["id"]})["value"]["ok"])
        self.on_engine(lambda e: e.save())
        data, _ = storage.read_map(path)
        words = ([m["text"] for m in data.player_layer.chat]
                 + [t.name for t in data.player_layer.tokens])
        self.assertEqual(len(words), 10)
        for w in words:
            self.assertFalse(re.search("[\ud800-\udfff\0-\x1f\u202a-\u202e\u2028\u2029]", w), repr(w))
        self.assertIn("<img src=x onerror=1>", words)      # shown as typed, never as HTML
        for text in ("\u202e\0 \n", "   ", "x" * 501, 5, None, ["a"]):
            self.assertFalse(ana.ask("online.chat.send", {"text": text})["ok"])

    def test_a_new_run_never_repeats_a_saved_lines_id(self):
        self.on_engine(lambda e: e.doc.player_layer.chat.append(
            {"id": "chat-1", "sender": "DM", "to": None, "text": "last week"}))
        self.start()
        ana = self.join("Ana")
        ana.ask("online.chat.send", {"text": "first"})
        ids = [m["id"] for m in self.on_engine(lambda e: list(e.doc.player_layer.chat))]
        self.assertEqual(len(set(ids)), 2)

    def test_chat_does_not_grow_the_map_without_end(self):
        self.start()
        ana = self.join("Ana")
        self.on_engine(lambda e: e.doc.player_layer.chat.extend(
            {"id": f"c{i}", "sender": "DM", "to": None, "text": "x"} for i in range(3000)))
        ana.ask("online.chat.send", {"text": "one more"})
        kept = self.on_engine(lambda e: len(e.doc.player_layer.chat))
        self.assertLessEqual(kept, 2000)

    def test_a_save_that_fails_is_said(self):
        self.on_engine(lambda e: setattr(e, "current_path", os.path.join(self.tmp, "x.hexmap")))
        self.start()

        def fail():
            raise OSError("disk full")
        self.on_engine(lambda e: setattr(e, "save", fail))
        self.on_engine(lambda e: e.doc.set_paint((1, 1), "#123123"))
        self.on_engine(lambda e: self.host._autosave_on_engine())
        self.wait_for(lambda: self.dm.pump() or [m for m in self.dm.numbered
                                                 if "disk full" in str(m.get("onlineNotice"))])

    def test_no_text_is_put_on_a_page_as_html(self):
        folders = [os.path.join(ROOT, "online", "hexplore_online", "screen"),
                   os.path.join(ROOT, "hexmap", "screen")]
        sink = re.compile(r"\.(innerHTML|outerHTML)\s*\+?=(?!=)(?!\s*(\"\"|''))|insertAdjacentHTML|"
                          r"document\.write|\beval\(|new Function|createContextualFragment")
        for folder in folders:
            for name in os.listdir(folder):
                if name.endswith((".js", ".html")):
                    with open(os.path.join(folder, name), encoding="utf-8") as f:
                        self.assertIsNone(sink.search(f.read()), name)


class PicturesTest(OnlineCase, unittest.TestCase):
    """Pictures a player sends as a character."""

    def test_only_a_plain_png_is_taken_and_nothing_else_is_written(self):
        self.start()
        ana = self.join("Ana")
        folder = self.engine.files.photo_store.folder

        def files():
            return sorted(os.listdir(folder)) if os.path.isdir(folder) else []
        before = files()
        rows = b"".join(b"\0" + b"\x40\x80\xc0\xff" * 8 for _ in range(8))
        svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
        bad = {
            "svg": svg, "svg in a png name": b"\x89PNG\r\n\x1a\n" + svg, "gif": b"GIF89a" + b"\0" * 60,
            "jpeg": b"\xff\xd8\xff\xe0" + b"\0" * 60, "empty": b"",
            "too wide": png(257, 1), "too tall": png(1, 257), "no size": png(0, 0),
            "text part": png(extra=[(b"tEXt", b"Comment\0<script>")]),
            "camera data": png(extra=[(b"eXIf", b"MM\0*home address")]),
            "compressed text": png(extra=[(b"zTXt", b"a\0\0" + zlib.compress(b"x" * 9999))]),
            "profile": png(extra=[(b"iCCP", b"a\0\0" + zlib.compress(b"x"))]),
            "made-up part": png(extra=[(b"heXp", b"PK\x03\x04")]),
            "a second header": png(extra=[(b"IHDR", struct.pack(">IIBBBBB", 9, 9, 8, 6, 0, 0, 0))]),
            "big standard part": png(extra=[(b"pHYs", b"x" * 500)]),
            "after the end": png(tail=b"PK\x03\x04 a zip"),
            "hidden after the pixels": png(data=zlib.compress(rows) + b"hidden"),
            "more pixels than it says": png(data=zlib.compress(rows + b"hidden")),
            "fewer pixels": png(data=zlib.compress(rows[:-1])),
            "a bomb": png(data=zlib.compress(b"\0" * 50_000_000)),
            "not pixels": png(data=b"not zlib"),
            "interlaced": png(header=struct.pack(">IIBBBBB", 8, 8, 8, 6, 0, 0, 1)),
            "odd depth": png(header=struct.pack(">IIBBBBB", 8, 8, 7, 6, 0, 0, 0)),
            "too heavy": png(extra=[(b"PLTE", b"x" * 768)], data=os.urandom(260_000)),
        }
        for what, raw in bad.items():
            r = ana.ask("online.char.submit", {"name": "X", "imageBase64":
                                               base64.b64encode(raw).decode()})
            self.assertFalse(r["ok"], what)
        for b64 in ("%%%", "data:image/svg+xml;base64," + base64.b64encode(svg).decode(),
                    "data:text/html,<b>", "A" * 400_000, "\u00e9" * 8):
            self.assertFalse(ana.ask("online.char.submit", {"name": "X", "imageBase64": b64})["ok"])
        self.assertEqual(files(), before)
        self.assertEqual(self.host.state()["characters"], [])
        good = png(64, 64)
        ask = {"name": "Moss", "imageBase64": base64.b64encode(good).decode()}
        self.assertTrue(ana.ask("online.char.submit", ask)["ok"])
        self.assertEqual(len(files()), len(before) + 1)
        # Past the waiting limit nothing is written either.
        for i in range(12):
            raw = png(20 + i, 20)
            ana.ask("online.char.submit", {"name": f"N{i}",
                                           "imageBase64": base64.b64encode(raw).decode()})
        self.assertLessEqual(len(files()), len(before) + 5)

    def test_a_picture_opened_by_itself_can_run_nothing(self):
        self.on_engine(secrets_map)
        self.start()
        ana = self.join("Ana")
        name = next(n for n in re.findall(r"[0-9a-f]{16,}\.png", ana.everything()))
        status, headers, _b = self.http(f"/pic/{name}?k={ana.key}")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Security-Policy"], "default-src 'none'; sandbox")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertTrue(headers["Content-Type"].startswith("image/"))


class InstallerTest(unittest.TestCase):
    """A file that isn't Online Play changes nothing on the DM's PC."""

    def setUp(self):
        self.top = tempfile.mkdtemp(prefix="hexplore-inst-")
        self._saved = {k: os.environ.pop(k, None) for k in ENV}
        os.environ["HEXPLORE_ADDONS_DIR"] = os.path.join(self.top, "addons")
        with open(os.path.join(ROOT, "dist", "hexplore-online.zip"), "rb") as f:
            self.good = f.read()

    def tearDown(self):
        for k, v in self._saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
        shutil.rmtree(self.top, ignore_errors=True)

    def files(self):
        out = {}
        for folder, _dirs, names in os.walk(self.top):
            for n in names:
                p = os.path.join(folder, n)
                with open(p, "rb") as f:
                    out[os.path.relpath(p, self.top)] = hashlib.sha256(f.read()).hexdigest()
        return out

    @staticmethod
    def zipped(entries):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in entries:
                z.writestr(name, data)
        return buf.getvalue()

    def test_bad_files_change_nothing(self):
        start = ("__init__.py", "x = 1")
        link = zipfile.ZipInfo("link.py")
        link.external_attr = 0o120777 << 16
        cut = self.zipped([start, ("a.py", os.urandom(5000))])
        bad = {
            "climbs out": self.zipped([start, ("../evil.py", "x")]),
            "climbs further": self.zipped([start, ("a/../../../evil.py", "x")]),
            "absolute": self.zipped([start, ("/tmp/evil.py", "x")]),
            "windows drive": self.zipped([start, ("C:/evil.py", "x")]),
            "backslashes": self.zipped([start, ("..\\evil.py", "x")]),
            "a link": self.zipped([start, (link, "/etc/passwd")]),
            "a bomb": self.zipped([start, ("big.bin", b"\0" * 60_000_000)]),
            "countless files": self.zipped([start] + [(f"f{i}", "") for i in range(5000)]),
            "no __init__.py": self.zipped([("hosting.py", "x = 1")]),
            "in a folder": self.zipped([("hexplore_online/__init__.py", "x = 1")]),
            "not a zip": b"PK but no", "empty": b"", "cut short": cut[:len(cut) // 2],
            "damaged": cut.replace(cut[200:260], b"\0" * 60),
        }
        for installed in (False, True):
            if installed:
                addons.install_from_bytes(self.good)
            before = self.files()
            for what, data in bad.items():
                with self.subTest(what=what, installed=installed):
                    with self.assertRaises(addons.OnlineInstallError):   # not the real one
                        addons.install_from_bytes(data)
                    self.assertEqual(self.files(), before)
                    # Even if its sum were right (as in a bad release).
                    with self.assertRaises(addons.OnlineInstallError):
                        addons.install_from_bytes(data, hashlib.sha256(data).hexdigest())
                    self.assertEqual(self.files(), before)
            self.assertEqual(addons.is_installed(), installed)

    def test_the_built_zip_is_what_the_app_expects(self):
        self.assertEqual(hashlib.sha256(self.good).hexdigest(), addons.ONLINE_SHA256)
        self.assertEqual(len(self.good), addons.ONLINE_SIZE)
        sys.path.insert(0, os.path.join(ROOT, "dev-tools"))
        try:
            import build_online
        finally:
            sys.path.pop(0)
        out = os.path.join(self.top, "again.zip")
        self.assertEqual(build_online.build(out_path=out)[1], addons.ONLINE_SHA256)
        # A Windows checkout ends its lines its own way: the same file all the same.
        src = os.path.join(self.top, "crlf")
        shutil.copytree(os.path.join(ROOT, "online", "hexplore_online"), src,
                        ignore=shutil.ignore_patterns("__pycache__"))
        for folder, _dirs, names in os.walk(src):
            for n in names:
                p = os.path.join(folder, n)
                with open(p, "rb") as f:
                    data = f.read()
                with open(p, "wb") as f:
                    f.write(data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        self.assertEqual(build_online.build(src, out)[1], addons.ONLINE_SHA256)

    def test_a_damaged_add_on_does_not_stop_hexplore(self):
        from hexmap.door import Engine
        addons.install_from_bytes(self.good)
        with open(os.path.join(addons.online_dir(), "__init__.py"), "w") as f:
            f.write("raise RuntimeError('broken')\n")
        saved = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(self.top, "user_data")
        err, sys.stderr = sys.stderr, io.StringIO()
        try:
            e = Engine().start()
            try:
                self.assertTrue(e.call(lambda x: x.doc is not None))
            finally:
                e.stop()
        finally:
            sys.stderr = err
            os.environ.pop("HEXMAP_USER_DATA")
            if saved is not None:
                os.environ["HEXMAP_USER_DATA"] = saved
            for k in [k for k in sys.modules if k.split(".")[0] == "hexplore_online"]:
                del sys.modules[k]


class TunnelTest(OnlineCase, unittest.TestCase):
    """The program Hexplore fetches and runs, and what it says."""

    def test_only_the_pinned_file_is_kept(self):
        from hexplore_online import tunnel
        # Worked out from the files of the release itself (Claude's check).
        sums = {("windows", "amd64"): "6957105acaf6", ("linux", "amd64"): "758796d8fdea",
                ("linux", "arm64"): "4dcab96c3534", ("darwin", "amd64"): "f64432dc7b11",
                ("darwin", "arm64"): "9a01239dc2fb"}
        self.assertEqual({k: v["sha256"][:12] for k, v in tunnel.PLATFORMS.items()}, sums)
        fake = os.path.join(self.tmp, "cloudflared")
        with open(fake, "wb") as f:
            f.write(b"#!/bin/sh\necho hello\n")
        os.environ["HEXPLORE_CLOUDFLARED_FROM"] = fake
        with self.assertRaises(tunnel.TunnelError):
            tunnel.install_cloudflared()
        self.assertFalse(tunnel.is_installed())
        self.assertFalse(os.path.exists(tunnel.cloudflared_dir())
                         and os.listdir(tunnel.cloudflared_dir()))

    def stand_in(self, body):
        from hexplore_online import tunnel
        path = os.path.join(self.tmp, "stand_in.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write("import time\n" + body)
        tunnel.cloudflared_bin = lambda: path

    def test_an_error_naming_cloudflares_own_address_is_no_link(self):
        self.start()
        self.stand_in("print('failed to request quick Tunnel: Post \"https://api.trycloudflare.com"
                      "/tunnel\": timeout', flush=True)\nraise SystemExit(1)\n")
        self.dm.request("online.host.set", {"internet": True})
        st = self.wait_for(lambda: self.host.state()["tunnelError"] and self.host.state())
        self.assertFalse(st["internet"])
        self.assertIsNone(st["internetUrl"])
        self.assertTrue(st["sameHouse"])

    def test_a_tunnel_that_dies_is_said_and_its_link_closed(self):
        self.start()
        self.stand_in(f"print('https://{TUNNEL}', flush=True)\ntime.sleep(1.0)\n")
        self.dm.request("online.host.set", {"internet": True})
        self.wait_for(lambda: self.host.state()["internetUrl"])
        self.assertEqual(self.http("/play.html", host=TUNNEL)[0], 200)
        st = self.wait_for(lambda: self.host.state()["tunnelError"] and self.host.state())
        self.assertFalse(st["internet"])
        self.assertEqual(self.http("/play.html", host=TUNNEL)[0], 403)

    def test_switches(self):
        self.on_engine(lambda e: None)
        dm = self.screen()
        self.assertFalse(dm.request("online.host.state", {})["value"]["hosting"])
        st = dm.request("online.host.set", {"sameHouse": False})["value"]
        self.assertFalse(st["hosting"])
        st = dm.request("online.host.set", {"sameHouse": True})["value"]
        self.assertTrue(st["hosting"] and st["sameHouse"])
        port = st["port"]
        st = dm.request("online.host.set", {"sameHouse": False})["value"]
        self.assertTrue(st["hosting"])
        self.assertEqual(st["port"], port)
        self.assertEqual(self.host.door.requested_bind_host, "127.0.0.1")
        st = dm.request("online.host.stop", {})["value"]
        self.assertFalse(st["hosting"])
        with self.assertRaises(OSError):
            socket.create_connection(("127.0.0.1", port), timeout=1)

    def test_stopping_tells_the_players_and_ends_their_keys(self):
        self.start()
        ana = self.join("Ana")
        self.dm.request("online.host.stop", {})
        ana.until("stopping")
        with self.assertRaises((websocket.Closed, OSError)):
            while True:
                ana.receive()
        self.state = self.dm.request("online.host.start", {"sameHouse": True})["value"]
        self.port = ana.port = self.state["port"]
        ana.connect()
        ana.send({"t": "join_enter", "playerKey": ana.key})
        self.assertEqual(ana.receive()["t"], "join_rejected")


if __name__ == "__main__":
    unittest.main()
