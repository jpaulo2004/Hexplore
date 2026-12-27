"""Engine and packaging tests for Stage 16's optional Online Play module (16.06–16.15)."""

import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from stage12_helpers import EngineCase  # noqa: E402
from hexmap import addons  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Step1606OnlineModuleTest(unittest.TestCase):
    """16.06: package separation, deterministic build, install/verify/remove, and hooks."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hexplore-online-1606-")
        self.addons_dir = os.path.join(self.tmp, "addons")
        os.makedirs(self.addons_dir, exist_ok=True)
        self._old_addons = os.environ.get("HEXPLORE_ADDONS_DIR")
        self._old_from = os.environ.get("HEXPLORE_ONLINE_FROM")
        os.environ["HEXPLORE_ADDONS_DIR"] = self.addons_dir
        os.environ.pop("HEXPLORE_ONLINE_FROM", None)

    def tearDown(self):
        if self._old_addons is None:
            os.environ.pop("HEXPLORE_ADDONS_DIR", None)
        else:
            os.environ["HEXPLORE_ADDONS_DIR"] = self._old_addons
        if self._old_from is None:
            os.environ.pop("HEXPLORE_ONLINE_FROM", None)
        else:
            os.environ["HEXPLORE_ONLINE_FROM"] = self._old_from
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_nothing_in_hexmap_imports_online_module(self):
        hexmap_dir = os.path.join(ROOT, "hexmap")
        for dirpath, _dirnames, filenames in os.walk(hexmap_dir):
            for name in filenames:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(dirpath, name)
                with open(path, encoding="utf-8") as f:
                    src = f.read()
                if name == "addons.py":
                    continue
                self.assertNotIn("hexplore_online", src, path)
                self.assertNotIn("import online", src, path)
                self.assertNotIn("from online", src, path)

    def test_deterministic_build_matches_addons_sha_and_size(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "build_online", os.path.join(ROOT, "dev-tools", "build_online.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        zip1 = os.path.join(self.tmp, "out1.zip")
        zip2 = os.path.join(self.tmp, "out2.zip")
        _, sha1, sz1 = mod.build(out_path=zip1)
        _, sha2, sz2 = mod.build(out_path=zip2)
        with open(zip1, "rb") as f1, open(zip2, "rb") as f2:
            b1, b2 = f1.read(), f2.read()
        self.assertEqual(b1, b2)
        self.assertEqual(sha1, sha2)
        self.assertEqual(sz1, sz2)
        self.assertEqual(sha1, addons.ONLINE_SHA256)
        self.assertEqual(sz1, addons.ONLINE_SIZE)

    def test_install_from_file_wrong_file_and_traversal_refused_and_remove(self):
        dist_zip = os.path.join(ROOT, "dist", "hexplore-online.zip")
        self.assertTrue(os.path.isfile(dist_zip))
        self.assertFalse(addons.is_installed())

        # Wrong / tampered file refused cleanly.
        bad_zip = os.path.join(self.tmp, "wrong.zip")
        with open(bad_zip, "wb") as f:
            f.write(b"not the real online zip")
        os.environ["HEXPLORE_ONLINE_FROM"] = bad_zip
        with self.assertRaises(addons.OnlineInstallError):
            addons.install_online()
        self.assertFalse(addons.is_installed())

        # Traversal entry (`../escape.txt`) refused even if checksum matches.
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("__init__.py", "def register(api): pass\n")
            zf.writestr("../escape.txt", "bad")
        evil = buf.getvalue()
        evil_sha = hashlib.sha256(evil).hexdigest()
        with self.assertRaises(addons.OnlineInstallError):
            addons.install_from_bytes(evil, expected_sha256=evil_sha)
        self.assertFalse(os.path.exists(os.path.join(self.addons_dir, "escape.txt")))
        self.assertFalse(addons.is_installed())

        # Symlink member refused even if checksum matches.
        buf2 = io.BytesIO()
        with zipfile.ZipFile(buf2, "w") as zf:
            zf.writestr("__init__.py", "def register(api): pass\n")
            info = zipfile.ZipInfo("link")
            info.external_attr = 0o120777 << 16
            zf.writestr(info, "/etc/passwd")
        sym = buf2.getvalue()
        with self.assertRaises(addons.OnlineInstallError):
            addons.install_from_bytes(sym, expected_sha256=hashlib.sha256(sym).hexdigest())
        self.assertFalse(addons.is_installed())

        # Valid zip from HEXPLORE_ONLINE_FROM installs and remove removes it.
        os.environ["HEXPLORE_ONLINE_FROM"] = dist_zip
        addons.install_online()
        self.assertTrue(addons.is_installed())
        self.assertTrue(os.path.isfile(os.path.join(addons.online_dir(), "README.txt")))
        addons.remove_online()
        self.assertFalse(addons.is_installed())


class Step1606EngineAddonHooksTest(EngineCase, unittest.TestCase):
    """16.06: Engine with and without addons/hexplore_online/."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-eng-addons-")
        self._old_addons = os.environ.get("HEXPLORE_ADDONS_DIR")
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        super().setUp()

    def tearDown(self):
        super().tearDown()
        if self._old_addons is None:
            os.environ.pop("HEXPLORE_ADDONS_DIR", None)
        else:
            os.environ["HEXPLORE_ADDONS_DIR"] = self._old_addons
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def test_without_module_no_addon_ops_or_menus(self):
        dm = self.screen()
        snap = dm.numbered[0]
        self.assertFalse(snap["onlineInstalled"])
        self.assertNotIn("addons", snap)
        res = dm.request("online.info", {})
        self.assertFalse(res["ok"])

    def test_with_installed_module_loads_at_start_and_registers_hooks(self):
        self.engine.stop()
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        try:
            addons.install_online()
        finally:
            os.environ.pop("HEXPLORE_ONLINE_FROM", None)

        # Restart a fresh Engine with the addon installed.
        self.door.stop()
        from hexmap.door import Engine
        from hexmap.server import Door
        eng = Engine().start()
        door = Door(eng).start()
        self.engine, self.door = eng, door
        dm = self.screen()
        snap = dm.numbered[0]
        self.assertTrue(snap["onlineInstalled"])
        res = dm.request("online.info", {})
        self.assertTrue(res["ok"])
        self.assertEqual(res["value"]["version"], "1.0")
        # Traversal on /addon/ is refused with 404 (or 403/invalid).
        status, _body, _hdrs = self.get(f"/s/{self.door.secret}/addon/hexplore_online/../__init__.py")
        self.assertEqual(status, 404)


class Step1607PlayersDoorTest(EngineCase, unittest.TestCase):
    """16.07: PlayersDoor isolation, allowed files/pictures, Host/Origin checks, Same house, stop."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-pdoor-")
        self._env_save = {k: os.environ.get(k) for k in (
            "HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM",
            "HEXPLORE_TEST_LOOPBACK", "HEXPLORE_TEST_LAN_IP",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "192.168.1.42"
        addons.install_online()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for k, v in self._env_save.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def _pget(self, port, path, headers=None, method="GET"):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}", headers=headers or {}, method=method
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_players_door_restrictions_host_origin_pictures_and_stop(self):
        from hexmap.icons import IMAGE, Icon
        from hexmap.photos import photo_name
        from hexmap import websocket

        vis_png = b"\x89PNG\r\n\x1a\n" + b"V" * 20
        hid_png = b"\x89PNG\r\n\x1a\n" + b"H" * 20
        vis_name = photo_name(vis_png)
        hid_name = photo_name(hid_png)

        def setup_map(e):
            d = e.doc
            d.assets["assets/photos/" + vis_name] = vis_png
            d.assets["assets/photos/" + hid_name] = hid_png
            d.place_icon([(1, 1)], Icon(shape=IMAGE, picture=vis_name, name="VisPic"))
            d.place_icon([(2, 2)], Icon(shape=IMAGE, picture=hid_name, name="HidPic"))
            hid_id = d.cells[(2, 2)].icons[0].id
            d.set_icon_hidden((2, 2), hid_id, True)

        self.on_engine(setup_map)
        dm = self.screen()

        # Start hosting with Same house ON.
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        self.assertTrue(st["hosting"])
        self.assertTrue(st["sameHouse"])
        port = st["port"]
        self.assertNotEqual(port, self.door.port)
        self.assertEqual(st["sameHouseUrl"], f"http://192.168.1.42:{port}/")
        self.assertEqual(self.on_engine(lambda e: e.online_host.door.requested_bind_host), "0.0.0.0")

        # Allowed files: root, play.html, play.js, join.css, screen.css, icons.
        for path in ("/", "/play.html", "/play.js", "/join.css", "/screen.css", "/icons/app-icon-16.png"):
            code, _ = self._pget(port, path, {"Host": f"192.168.1.42:{port}"})
            self.assertEqual(code, 200, path)

        # Disallowed: DM page/scripts, unauthenticated player.html/js, traversal, DM secret URL, export.
        for bad in (
            "/player.html", "/player.js",
            "/index.html", "/main.js", "/frame.js", "/palettes.js",
            f"/s/{self.door.secret}/", f"/s/{self.door.secret}/index.html",
            "/../model.py", "/%2e%2e/model.py", "/export",
        ):
            code, _ = self._pget(port, bad, {"Host": f"192.168.1.42:{port}"})
            self.assertIn(code, (403, 404), bad)
        code_post, _ = self._pget(port, "/export", {"Host": f"192.168.1.42:{port}"}, method="POST")
        self.assertEqual(code_post, 405)

        # Pictures BEFORE joining: refused (403)!
        c_unauth, _ = self._pget(port, f"/pic/{vis_name}", {"Host": f"127.0.0.1:{port}"})
        self.assertEqual(c_unauth, 403)

        # Host & Origin checks: wrong Host or wrong Origin refused (403).
        c_bad_host, _ = self._pget(port, "/play.html", {"Host": f"evil.example:{port}"})
        self.assertEqual(c_bad_host, 403)
        c_bad_orig, _ = self._pget(port, "/play.html", {
            "Host": f"192.168.1.42:{port}",
            "Origin": "http://evil.example",
        })
        self.assertEqual(c_bad_orig, 403)

        # Add a player slot so this test can authenticate via the join gate.
        def add_alice(e):
            e.doc.player_view["players"] = ["Alice"]
        self.on_engine(add_alice)

        # Unauthenticated WS sending role="dm" gets ONLY join_menu (no map snapshot).
        ws = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://192.168.1.42:{port}")
        try:
            ws.send(json.dumps({"t": "hello", "role": "dm", "screen": dm.screen}))
            m0 = json.loads(ws.receive())
            self.assertEqual(m0.get("t"), "join_menu")
            self.assertEqual(m0.get("names"), ["Alice"])

            # Join as Alice and have DM Allow.
            ws.send(json.dumps({"t": "join_pick", "name": "Alice"}))
            self.assertEqual(json.loads(ws.receive()).get("t"), "join_waiting")
            req_id = dm.request("online.host.state", {})["value"]["pending"][0]["id"]
            self.assertTrue(dm.request("online.host.allow", {"id": req_id})["value"]["ok"])
            allowed = json.loads(ws.receive())
            self.assertEqual(allowed.get("t"), "join_allowed")
            pkey = allowed["key"]

            # Enter map with key (even trying to pass role="dm" & dm.screen stays a player).
            ws.send(json.dumps({
                "t": "join_enter", "playerKey": pkey, "role": "dm", "screen": dm.screen,
            }))
            msgs = []
            while True:
                m = json.loads(ws.receive())
                msgs.append(m)
                if m.get("t") == "snapshot":
                    break
            welcome = next(m for m in msgs if m.get("t") == "welcome")
            self.assertEqual(welcome["person"]["role"], "player")
            self.assertEqual(welcome["person"]["id"], "player:Alice")
            self.assertNotEqual(welcome["screen"], dm.screen)

            # Pictures WITH key: visible allowed, hidden refused, bad key 403.
            c_vis, b_vis = self._pget(port, f"/pic/{vis_name}?k={pkey}", {"Host": f"127.0.0.1:{port}"})
            self.assertEqual(c_vis, 200)
            self.assertEqual(b_vis, vis_png)
            c_hid, _ = self._pget(port, f"/pic/{hid_name}?k={pkey}", {"Host": f"127.0.0.1:{port}"})
            self.assertEqual(c_hid, 404)
            c_badk, _ = self._pget(port, f"/pic/{vis_name}?k=wrong", {"Host": f"127.0.0.1:{port}"})
            self.assertEqual(c_badk, 403)

            # Trying a DM op is refused.
            ws.send(json.dumps({"t": "req", "id": 1, "op": "player_view.state", "args": {}}))
            reply = json.loads(ws.receive())
            while reply.get("t") != "reply":
                reply = json.loads(ws.receive())
            self.assertFalse(reply["ok"])

            # Turn Same house OFF -> LAN host refused, requested bind is 127.0.0.1.
            st2 = dm.request("online.host.set", {"sameHouse": False})["value"]
            self.assertIsNone(st2["sameHouseUrl"])
            self.assertEqual(self.on_engine(lambda e: e.online_host.door.requested_bind_host), "127.0.0.1")
            c_lan_off, _ = self._pget(st2["port"], "/play.html", {"Host": f"192.168.1.42:{st2['port']}"})
            self.assertEqual(c_lan_off, 403)
        finally:
            try:
                ws.close()
            except Exception:
                pass

        # Stop Hosting closes player WebSocket and shuts down PlayersDoor.
        ws2 = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
        ws2.send(json.dumps({"t": "hello"}))
        self.assertEqual(json.loads(ws2.receive()).get("t"), "join_menu")
        dm.request("online.host.stop", {})
        # Remote screen disconnected and stopped.
        closed = False
        try:
            while True:
                m = json.loads(ws2.receive())
                if m.get("t") == "stopping":
                    closed = True
                    break
        except Exception:
            closed = True
        self.assertTrue(closed)
        try:
            ws2.close()
        except Exception:
            pass
        with self.assertRaises(Exception):
            self._pget(port, "/play.html", {"Host": f"127.0.0.1:{port}"})


class Step1608TunnelTest(EngineCase, unittest.TestCase):
    """16.08: Cloudflare Quick Tunnel stand-in, checksum verification, error fallback, and lifecycle."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-tunnel-")
        self._env_save = {k: os.environ.get(k) for k in (
            "HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM",
            "HEXPLORE_TEST_LOOPBACK", "HEXPLORE_TEST_LAN_IP",
            "HEXPLORE_CLOUDFLARED_FROM",
            "HEXPLORE_TUNNEL_TIMEOUT",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        os.environ.pop("HEXPLORE_CLOUDFLARED_FROM", None)
        addons.install_online()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for k, v in self._env_save.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def test_cloudflared_download_checksum_standin_tunnel_and_failure_fallback(self):
        import time
        import urllib.error
        import urllib.request
        from hexplore_online import tunnel

        # Pinned version and SHA-256 checksums exist for Windows, Linux, and macOS.
        self.assertEqual(tunnel.CLOUDFLARED_VERSION, "2026.12.2")
        for key in (("windows", "amd64"), ("linux", "amd64"), ("linux", "arm64"),
                    ("darwin", "amd64"), ("darwin", "arm64")):
            self.assertEqual(len(tunnel.PLATFORMS[key]["sha256"]), 64)

        # Wrong binary checksum is refused cleanly before writing anything.
        bad_bin = os.path.join(self.tmp, "bad_cfd")
        with open(bad_bin, "wb") as f:
            f.write(b"not cloudflared")
        os.environ["HEXPLORE_CLOUDFLARED_FROM"] = bad_bin
        with self.assertRaises(tunnel.TunnelError):
            tunnel.install_cloudflared()
        self.assertFalse(tunnel.is_installed())

        # Stand-in script recording argv & printing a fake trycloudflare.com URL.
        args_file = os.path.join(self.tmp, "args.json")
        fake_cfd = os.path.join(self.tmp, "fake_cloudflared.py")
        with open(fake_cfd, "w", encoding="utf-8") as f:
            f.write(
                "import json, sys, time\n"
                f"with open({args_file!r}, 'w') as out: json.dump(sys.argv[1:], out)\n"
                "print('2026-12-26 INF +----------------------------+', flush=True)\n"
                "print('2026-12-26 INF |  https://standin-quick-link.trycloudflare.com  |', flush=True)\n"
                "time.sleep(30)\n"
            )
        # Valid install check with matching hash succeeds into addons/cloudflared/.
        with open(fake_cfd, "rb") as f:
            raw = f.read()
        os.environ["HEXPLORE_CLOUDFLARED_FROM"] = fake_cfd
        target = tunnel.install_cloudflared(expected_sha256=hashlib.sha256(raw).hexdigest())
        self.assertTrue(os.path.isfile(target))
        self.assertTrue(target.startswith(tunnel.cloudflared_dir()))

        # Point stand-in runner to the .py script and start Internet tunnel.
        tunnel.cloudflared_bin = lambda: fake_cfd
        dm = self.screen()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": True})["value"]
        self.assertTrue(st["hosting"])
        port = st["port"]
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            cur = dm.request("online.host.state", {})["value"]
            if cur["internetUrl"]:
                break
            time.sleep(0.05)
        self.assertEqual(cur["internetUrl"], "https://standin-quick-link.trycloudflare.com/")

        # Exact CLI flags passed to cloudflared.
        with open(args_file, encoding="utf-8") as f:
            argv = json.load(f)
        self.assertEqual(argv, ["tunnel", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"])

        # PlayersDoor accepts Host/Origin of THAT tunnel link and refuses other tunnels.
        def pget(headers, port_num=port):
            req = urllib.request.Request(f"http://127.0.0.1:{port_num}/play.html", headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    return r.status
            except urllib.error.HTTPError as e:
                return e.code

        self.assertEqual(pget({
            "Host": "standin-quick-link.trycloudflare.com",
            "Origin": "https://standin-quick-link.trycloudflare.com",
        }), 200)
        self.assertEqual(pget({
            "Host": "wrong-tunnel.trycloudflare.com",
            "Origin": "https://wrong-tunnel.trycloudflare.com",
        }), 403)

        # Stopping clears the tunnel process and stops hosting.
        proc = self.on_engine(lambda e: e.online_host.tunnel.proc)
        self.assertIsNotNone(proc)
        dm.request("online.host.stop", {})
        deadline2 = time.monotonic() + 5.0
        while time.monotonic() < deadline2 and proc.poll() is None:
            time.sleep(0.05)
        self.assertIsNotNone(proc.poll())

        # Failing tunnel reports plain error while Same house still works.
        fail_cfd = os.path.join(self.tmp, "fail_cloudflared.py")
        with open(fail_cfd, "w", encoding="utf-8") as f:
            f.write("import sys; print('nope', flush=True); sys.exit(1)\n")
        tunnel.cloudflared_bin = lambda: fail_cfd
        dm.request("online.host.start", {"sameHouse": True, "internet": True})
        deadline3 = time.monotonic() + 5.0
        while time.monotonic() < deadline3:
            cur2 = dm.request("online.host.state", {})["value"]
            if cur2["tunnelError"]:
                break
            time.sleep(0.05)
        self.assertFalse(cur2["internet"])
        self.assertIsNotNone(cur2["tunnelError"])
        self.assertTrue(cur2["hosting"])
        self.assertTrue(cur2["sameHouse"])
        self.assertEqual(pget({"Host": f"127.0.0.1:{cur2['port']}"}, port_num=cur2["port"]), 200)


class Step1609JoinTest(EngineCase, unittest.TestCase):
    """16.09: Player join flow, Allow/Deny/Remove, sessionStorage reconnect, and bad-key refusal."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-join-")
        self._env_save = {k: os.environ.get(k) for k in (
            "HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM",
            "HEXPLORE_TEST_LOOPBACK", "HEXPLORE_TEST_LAN_IP",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        addons.install_online()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for k, v in self._env_save.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def _ws(self, port):
        from hexmap import websocket
        return websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")

    def _recv_until(self, ws, pred):
        seen = []
        while True:
            m = json.loads(ws.receive())
            seen.append(m)
            if pred(m):
                return m, seen

    def test_join_deny_allow_reconnect_and_remove(self):
        import time
        def add_players(e):
            e.doc.player_view["players"] = ["Alice", "Bob"]
        self.on_engine(add_players)
        dm = self.screen()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]

        ws1 = self._ws(port)
        ws2 = self._ws(port)
        ws_recon = None
        try:
            # 1. Both unauthenticated clients receive only join_menu.
            ws1.send(json.dumps({"t": "hello"}))
            m1 = json.loads(ws1.receive())
            self.assertEqual(m1["t"], "join_menu")
            self.assertEqual(m1["names"], ["Alice", "Bob"])

            ws2.send(json.dumps({"t": "hello"}))
            m2 = json.loads(ws2.receive())
            self.assertEqual(m2["t"], "join_menu")

            # Wrong/spoofed session key is refused before any map data is sent.
            ws2.send(json.dumps({"t": "hello", "playerKey": "spoofed-key"}))
            rej = json.loads(ws2.receive())
            self.assertEqual(rej["t"], "join_rejected")

            # 2. Player 1 picks Alice -> waiting, DM gets "Alice wants to join" notice once.
            ws1.send(json.dumps({"t": "join_pick", "name": "Alice"}))
            self.assertEqual(json.loads(ws1.receive())["t"], "join_waiting")
            st_p = dm.request("online.host.state", {})["value"]
            self.assertEqual(len(st_p["pending"]), 1)
            req_id = st_p["pending"][0]["id"]
            self.assertEqual(st_p["pending"][0]["name"], "Alice")
            # DM screen update carries notice once.
            dm.pump()
            self.assertTrue(any(
                m.get("onlineNotice") == "Alice wants to join" for m in dm.numbered
            ), dm.numbered)

            # Duplicate pick for same name is refused while pending.
            ws2.send(json.dumps({"t": "join_pick", "name": "Alice"}))
            err = json.loads(ws2.receive())
            self.assertEqual(err["t"], "join_error")

            # 3. DM denies Alice -> ws1 gets join_denied, no session created.
            dres = dm.request("online.host.deny", {"id": req_id})["value"]
            self.assertTrue(dres["ok"])
            denied = json.loads(ws1.receive())
            self.assertEqual(denied["t"], "join_denied")
            self.assertEqual(denied["names"], ["Alice", "Bob"])

            # 4. Player 1 picks Alice again -> DM allows -> key issued -> enters map.
            ws1.send(json.dumps({"t": "join_pick", "name": "Alice"}))
            self.assertEqual(json.loads(ws1.receive())["t"], "join_waiting")
            req2 = dm.request("online.host.state", {})["value"]["pending"][0]["id"]
            ares = dm.request("online.host.allow", {"id": req2})["value"]
            self.assertTrue(ares["ok"])
            allowed1 = json.loads(ws1.receive())
            self.assertEqual(allowed1["t"], "join_allowed")
            key1 = allowed1["key"]

            ws1.send(json.dumps({"t": "join_enter", "playerKey": key1}))
            snap1, seq1 = self._recv_until(ws1, lambda m: m.get("t") == "snapshot")
            w1 = next(m for m in seq1 if m.get("t") == "welcome")
            self.assertEqual(w1["person"]["id"], "player:Alice")

            # Available list for other browsers no longer includes Alice.
            ws2.send(json.dumps({"t": "join_list"}))
            menu2 = json.loads(ws2.receive())
            self.assertEqual(menu2["names"], ["Bob"])

            # 5. Player 2 joins as Bob concurrently.
            ws2.send(json.dumps({"t": "join_pick", "name": "Bob"}))
            self.assertEqual(json.loads(ws2.receive())["t"], "join_waiting")
            req_bob = dm.request("online.host.state", {})["value"]["pending"][0]["id"]
            self.assertTrue(dm.request("online.host.allow", {"id": req_bob})["value"]["ok"])
            key2 = json.loads(ws2.receive())["key"]
            ws2.send(json.dumps({"t": "join_enter", "playerKey": key2}))
            _, seq2 = self._recv_until(ws2, lambda m: m.get("t") == "snapshot")
            w2 = next(m for m in seq2 if m.get("t") == "welcome")
            self.assertEqual(w2["person"]["id"], "player:Bob")

            st_both = dm.request("online.host.state", {})["value"]
            self.assertEqual(
                {(pl["name"], pl["connected"]) for pl in st_both["players"]},
                {("Alice", True), ("Bob", True)},
            )

            # 6. Dropped connection reconnects seamlessly using saved key without DM Allow.
            ws1.close()
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline:
                cur = dm.request("online.host.state", {})["value"]
                alice_row = next((pl for pl in cur["players"] if pl["name"] == "Alice"), None)
                if alice_row and not alice_row["connected"]:
                    break
                time.sleep(0.05)

            ws_recon = self._ws(port)
            ws_recon.send(json.dumps({"t": "hello", "playerKey": key1}))
            _, seq_r = self._recv_until(ws_recon, lambda m: m.get("t") == "snapshot")
            wr = next(m for m in seq_r if m.get("t") == "welcome")
            self.assertEqual(wr["person"]["id"], "player:Alice")

            # 7. DM clicks Remove on Alice -> notified, disconnected, old key rejected!
            rres = dm.request("online.host.remove", {"name": "Alice"})["value"]
            self.assertTrue(rres["ok"])
            rem_msg, _ = self._recv_until(ws_recon, lambda m: m.get("t") == "join_removed")
            self.assertEqual(rem_msg["t"], "join_removed")

            ws_old = self._ws(port)
            try:
                ws_old.send(json.dumps({"t": "hello", "playerKey": key1}))
                old_rej = json.loads(ws_old.receive())
                self.assertEqual(old_rej["t"], "join_rejected")
                self.assertEqual(old_rej["names"], ["Alice"])
            finally:
                ws_old.close()
        finally:
            for s in (ws1, ws2, ws_recon):
                if s is not None:
                    try:
                        s.close()
                    except Exception:
                        pass


class Step1610PlayerScreenAndTokensTest(EngineCase, unittest.TestCase):
    """16.10: Player sight, independent Level/Scale switching & pan/zoom, here list, and owned token moves."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-1610-")
        self._env_save = {k: os.environ.get(k) for k in (
            "HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM",
            "HEXPLORE_TEST_LOOPBACK", "HEXPLORE_TEST_LAN_IP",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        addons.install_online()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for k, v in self._env_save.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def _join_player(self, dm, port, name):
        from hexmap import websocket
        ws = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
        ws.sock.settimeout(4.0)
        ws.send(json.dumps({"t": "hello"}))
        self.assertEqual(json.loads(ws.receive())["t"], "join_menu")
        ws.send(json.dumps({"t": "join_pick", "name": name}))
        self.assertEqual(json.loads(ws.receive())["t"], "join_waiting")
        pending = dm.request("online.host.state", {})["value"]["pending"]
        req_id = next(p["id"] for p in pending if p["name"] == name)
        self.assertTrue(dm.request("online.host.allow", {"id": req_id})["value"]["ok"])
        allowed = json.loads(ws.receive())
        key = allowed["key"]
        ws.send(json.dumps({"t": "join_enter", "playerKey": key}))
        snap = None
        while True:
            m = json.loads(ws.receive())
            if m.get("t") == "snapshot":
                snap = m
                break
        return ws, key, snap

    def _req(self, ws, rid, op, args=None):
        ws.send(json.dumps({"t": "req", "id": rid, "op": op, "args": args or {}}))
        seen = []
        while True:
            m = json.loads(ws.receive())
            if m.get("t") == "reply" and m.get("id") == rid:
                return m, seen
            seen.append(m)

    def _recv_until(self, ws, pred, timeout=3.0):
        import time
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            m = json.loads(ws.receive())
            if pred(m):
                return m
        raise AssertionError("Timed out waiting for matching WS message")

    def test_player_snapshot_independent_navigation_and_token_ownership(self):
        from hexmap.icons import Icon
        from hexmap.model import SURFACE

        ids = {}
        def setup_map(e):
            d = e.doc
            caves = d.add_level("Caves", len(d.levels))
            secret = d.add_level("Secret", len(d.levels))
            d.show_level(SURFACE)
            d.set_name([(2, 2)], "Surface Camp")
            d.show_level(caves)
            d.set_name([(2, 2)], "Caves Cavern")
            d.show_level(SURFACE)
            d.player_view["players"] = ["Alice", "Bob"]
            d.player_view["levels"] = [SURFACE, caves]

            # Visible and hidden tokens, owned and unowned.
            ids["caves"] = caves
            ids["secret"] = secret
            ids["t_alice"] = d.place_token(
                "Hero", Icon(shape="star", name="Star"), (1, 1),
                owners=["Alice"], everyone=False,
            )
            ids["t_bob"] = d.place_token(
                "Wizard", Icon(shape="star", name="Star"), (2, 2),
                owners=["Bob"], everyone=False,
            )
            ids["t_hidden"] = d.place_token(
                "Ghost", Icon(shape="star", name="Star"), (3, 3),
                owners=["Alice"], everyone=False, hidden=True,
            )

        self.on_engine(setup_map)
        dm = self.screen()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]

        ws_a, _ka, snap_a = self._join_player(dm, port, "Alice")
        ws_b, _kb, snap_b = self._join_player(dm, port, "Bob")
        try:
            # What player is sent: open levels only, no secret, no DM keys/strip/paint, own tokens visible (no hidden).
            self.assertEqual(snap_a["me"], "Alice")
            self.assertEqual([lv["id"] for lv in snap_a["levels"]], [SURFACE, ids["caves"]])
            self.assertNotIn("keys", snap_a)
            self.assertNotIn("strip", snap_a)
            self.assertNotIn("paint", snap_a)
            self.assertNotIn("selection", snap_a)
            tok_ids = {t["id"] for t in snap_a["tokens"]}
            self.assertEqual(tok_ids, {ids["t_alice"], ids["t_bob"]})
            self.assertEqual(
                {(h["name"], h["connected"]) for h in snap_a["onlineHere"]},
                {("DM", True), ("Alice", True)},
            )
            self.assertEqual(
                {(h["name"], h["connected"]) for h in snap_b["onlineHere"]},
                {("DM", True), ("Alice", True), ("Bob", True)},
            )
            alice_here = self._recv_until(
                ws_a,
                lambda m: any(h.get("name") == "Bob" and h.get("connected") for h in m.get("onlineHere", ())),
            )
            self.assertEqual(
                {(h["name"], h["connected"]) for h in alice_here["onlineHere"]},
                {("DM", True), ("Alice", True), ("Bob", True)},
            )

            # Alice switches independently to Caves -> DM & Bob stay on Surface!
            rep, seq = self._req(ws_a, 1, "level.show", {"level": ids["caves"]})
            self.assertTrue(rep["ok"])
            caves_snap = next(m for m in seq if m.get("t") == "snapshot")
            self.assertEqual(caves_snap["view"]["sheet"][0], ids["caves"])
            # Hover on Alice evaluates on Caves, while DM doc stays on Surface!
            h_rep, _ = self._req(ws_a, 2, "hover", {"h": [2, 2]})
            self.assertEqual(h_rep["value"]["title"], "Caves Cavern")
            self.assertEqual(self.on_engine(lambda e: e.doc.sheet.level), SURFACE)
            # Switching to unopened secret level is refused.
            s_rep, _ = self._req(ws_a, 3, "level.show", {"level": ids["secret"]})
            self.assertFalse(s_rep["ok"])

            # Alice switches back to Surface cleanly.
            back_rep, back_seq = self._req(ws_a, 4, "level.show", {"level": SURFACE})
            self.assertTrue(back_rep["ok"])
            self.assertTrue(any(m.get("t") == "snapshot" and m["view"]["sheet"][0] == SURFACE for m in back_seq))

            # Alice tries moving Bob's token -> refused.
            bad_own, _ = self._req(ws_a, 5, "token.move", {"id": ids["t_bob"], "h": [4, 4]})
            self.assertFalse(bad_own["ok"])

            # Alice tries moving hidden token -> refused.
            bad_hid, _ = self._req(ws_a, 6, "token.move", {"id": ids["t_hidden"], "h": [4, 4]})
            self.assertFalse(bad_hid["ok"])

            # Alice tries moving her own token off-map -> refused.
            bad_hex, _ = self._req(ws_a, 7, "token.move", {"id": ids["t_alice"], "h": [999, 999]})
            self.assertFalse(bad_hex["ok"])

            # Alice moves her own token to (4, 3) -> succeeds, DM and Bob both see it!
            ok_move, _ = self._req(ws_a, 8, "token.move", {"id": ids["t_alice"], "h": [4, 3]})
            self.assertTrue(ok_move["ok"])

            dm_chg = dm.pump(lambda m: "tokens" in m)
            self.assertEqual(
                next(t for t in dm_chg["tokens"] if t["id"] == ids["t_alice"])["q"], 4,
            )
            bob_chg = self._recv_until(ws_b, lambda m: "tokens" in m)
            self.assertEqual(
                next(t for t in bob_chg["tokens"] if t["id"] == ids["t_alice"])["q"], 4,
            )
        finally:
            ws_a.close()
            ws_b.close()


class Step1611PlayerCharactersTest(EngineCase, unittest.TestCase):
    """16.11: Player-made characters (visible icons, PNG validation, deny, approve, drop/anchor)."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-1611-")
        self._env_save = {k: os.environ.get(k) for k in (
            "HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM",
            "HEXPLORE_TEST_LOOPBACK", "HEXPLORE_TEST_LAN_IP",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        addons.install_online()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for k, v in self._env_save.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def _make_png(self, w, h, color=(200, 80, 40, 255)):
        import struct, zlib
        def chunk(tag, data):
            crc = zlib.crc32(tag + data) & 0xffffffff
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)
        row = b"\x00" + (bytes(color) * w)
        raw = zlib.compress(row * h)
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")

    def _join(self, dm, port, name):
        from hexmap import websocket
        ws = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
        ws.sock.settimeout(4.0)
        ws.send(json.dumps({"t": "hello"}))
        ws.receive()
        ws.send(json.dumps({"t": "join_pick", "name": name}))
        ws.receive()
        pending = dm.request("online.host.state", {})["value"]["pending"]
        req_id = next(p["id"] for p in pending if p["name"] == name)
        dm.request("online.host.allow", {"id": req_id})
        key = json.loads(ws.receive())["key"]
        ws.send(json.dumps({"t": "join_enter", "playerKey": key}))
        while json.loads(ws.receive()).get("t") != "snapshot":
            pass
        return ws, key

    def _req(self, ws, rid, op, args=None):
        ws.send(json.dumps({"t": "req", "id": rid, "op": op, "args": args or {}}))
        while True:
            m = json.loads(ws.receive())
            if m.get("t") == "reply" and m.get("id") == rid:
                return m

    def test_icon_picture_validation_deny_and_approve(self):
        import base64
        import urllib.error
        import urllib.request
        from hexmap.icons import IMAGE, Icon
        from hexmap.model import SCOPE_MAP
        from hexmap.photos import photo_name

        secret_png = self._make_png(8, 8, (10, 20, 30, 255))
        secret_name = photo_name(secret_png)
        ids = {}

        def setup_map(e):
            d = e.doc
            d.player_view["players"] = ["Alice", "Bob"]
            d.assets["assets/photos/" + secret_name] = secret_png
            secret_ic = Icon(shape=IMAGE, picture=secret_name, name="SecretMonster")
            pid = d.create_icon_palette("SecretPics", icons=[secret_ic])
            ids["secret_pal"] = pid
            ids["secret_ic"] = d.icon_palette(pid).icons[0].id

        self.on_engine(setup_map)
        dm = self.screen()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]
        ws_a, key_a = self._join(dm, port, "Alice")
        ws_b, _key_b = self._join(dm, port, "Bob")
        try:
            # 1. Palettes exclude secret picture icon not visible on the map!
            pal_rep = self._req(ws_a, 1, "online.char.palettes")
            self.assertTrue(pal_rep["ok"])
            all_ids = {
                it["id"]
                for _pid, _nm, items in pal_rep["value"]["palettes"]
                for it in items
            }
            self.assertNotIn(ids["secret_ic"], all_ids)
            self.assertIn("p_star", all_ids)

            # Submitting secret palette icon directly is refused!
            bad_ic = self._req(ws_a, 2, "online.char.submit", {
                "name": "Sneaky", "paletteId": ids["secret_pal"], "iconId": ids["secret_ic"],
            })
            self.assertFalse(bad_ic["ok"])

            # 2. Wrong uploads refused: text/GIF, bad CRC, >256x256, >250 KB.
            for bad_raw in (
                b"GIF89a\x01\x00\x01\x00",
                b"hello plain text",
                self._make_png(257, 16),
                self._make_png(16, 257),
                self._make_png(8, 8)[:-1] + b"\xff",
                b"\x89PNG\r\n\x1a\n" + b"\x00" * (251 * 1024),
            ):
                b64 = base64.b64encode(bad_raw).decode("ascii")
                bad_up = self._req(ws_a, 3, "online.char.submit", {"name": "BadPic", "imageBase64": b64})
                self.assertFalse(bad_up["ok"])

            # 3. Valid icon character -> DM sees notice, then Denies -> no token created.
            sub_ic = self._req(ws_a, 4, "online.char.submit", {
                "name": "Aria", "paletteId": "ipal_shapes", "iconId": "p_star",
            })
            self.assertTrue(sub_ic["ok"])
            dm.pump()
            self.assertTrue(any(m.get("onlineNotice") == "Alice made a character" for m in dm.numbered))
            hst = dm.request("online.host.state", {})["value"]
            self.assertEqual(len(hst["characters"]), 1)
            cid1 = hst["characters"][0]["id"]
            self.assertTrue(dm.request("online.char.deny", {"id": cid1})["value"]["ok"])
            self.assertEqual(self.on_engine(lambda e: len(e.doc.player_layer.tokens)), 0)

            # 4. Valid 16x16 PNG upload -> stored in photo store, unseen on /pic/ until approved.
            good_png = self._make_png(16, 16, (40, 180, 90, 255))
            good_name = photo_name(good_png)
            good_b64 = base64.b64encode(good_png).decode("ascii")
            sub_pic = self._req(ws_a, 5, "online.char.submit", {
                "name": "Moss", "imageBase64": good_b64,
            })
            self.assertTrue(sub_pic["ok"])
            hst2 = dm.request("online.host.state", {})["value"]
            cid2 = hst2["characters"][0]["id"]
            self.assertEqual(hst2["characters"][0]["picName"], good_name)

            # Picture in photo_store / assets, blocked on PlayersDoor until approved!
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{port}/pic/{good_name}?k={key_a}", timeout=5)
                self.fail("Unapproved character picture should not be served to players")
            except urllib.error.HTTPError as e:
                self.assertEqual(e.code, 404)

            # 5. Approve on drop hex (3, 2) -> creates token owned by Alice, DM can edit/delete!
            app = dm.request("online.char.approve", {"id": cid2, "h": [3, 2]})["value"]
            self.assertTrue(app["ok"])
            tid = app["tokenId"]
            tok = self.on_engine(lambda e: e.doc.token(tid))
            self.assertIsNotNone(tok)
            self.assertEqual(tok.name, "Moss")
            self.assertEqual(tok.owners, ["Alice"])
            self.assertFalse(tok.everyone)
            self.assertEqual(tok.h, (3, 2))
            self.assertEqual(tok.icon.picture, good_name)

            # Now PlayersDoor serves the approved picture to authenticated players!
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/pic/{good_name}?k={key_a}", timeout=5) as r:
                self.assertEqual(r.status, 200)
                self.assertEqual(r.read(), good_png)

            # Alice can move her approved character, Bob cannot!
            self.assertTrue(self._req(ws_a, 6, "token.move", {"id": tid, "h": [4, 2]})["ok"])
            self.assertFalse(self._req(ws_b, 7, "token.move", {"id": tid, "h": [5, 2]})["ok"])

            # DM can edit and delete it like any token!
            self.assertTrue(dm.request("token.edit", {"id": tid, "name": "Mossy"})["ok"])
            self.assertEqual(self.on_engine(lambda e: e.doc.token(tid).name), "Mossy")
            self.assertTrue(dm.request("token.delete", {"id": tid})["ok"])
            self.assertIsNone(self.on_engine(lambda e: e.doc.token(tid)))
        finally:
            ws_a.close()
            ws_b.close()


class Step1612ChatWhispersPingsLookHereTest(EngineCase, unittest.TestCase):
    """16.12: Shared chat, DM whispers vs player-to-player whispers, pings by sight, look here."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-1612-")
        self._env_save = {k: os.environ.get(k) for k in (
            "HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM",
            "HEXPLORE_TEST_LOOPBACK", "HEXPLORE_TEST_LAN_IP",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        addons.install_online()
        super().setUp()

    def tearDown(self):
        super().tearDown()
        for k, v in self._env_save.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        for k in list(sys.modules):
            if k == "hexplore_online" or k.startswith("hexplore_online."):
                sys.modules.pop(k, None)
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def _join(self, dm, port, name):
        from hexmap import websocket
        ws = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
        ws.sock.settimeout(3.0)
        ws.send(json.dumps({"t": "hello"}))
        ws.receive()
        ws.send(json.dumps({"t": "join_pick", "name": name}))
        ws.receive()
        pending = dm.request("online.host.state", {})["value"]["pending"]
        req_id = next(p["id"] for p in pending if p["name"] == name)
        dm.request("online.host.allow", {"id": req_id})
        key = json.loads(ws.receive())["key"]
        ws.send(json.dumps({"t": "join_enter", "playerKey": key}))
        while json.loads(ws.receive()).get("t") != "snapshot":
            pass
        return ws, key

    def _req(self, ws, rid, op, args=None):
        ws.send(json.dumps({"t": "req", "id": rid, "op": op, "args": args or {}}))
        seen = []
        while True:
            m = json.loads(ws.receive())
            if m.get("t") == "reply" and m.get("id") == rid:
                return m, seen
            seen.append(m)

    def _drain_matching(self, ws, pred):
        hits = []
        old_to = ws.sock.gettimeout()
        ws.sock.settimeout(0.35)
        try:
            while True:
                m = json.loads(ws.receive())
                if pred(m):
                    hits.append(m)
        except Exception:
            pass
        finally:
            ws.sock.settimeout(old_to)
        return hits

    def test_chat_whispers_saved_vs_ephemeral_pings_and_look_here(self):
        from hexmap.model import SURFACE
        from hexmap.storage import read_map, write_map

        ids = {}
        def setup_map(e):
            d = e.doc
            caves = d.add_level("Caves", len(d.levels))
            secret = d.add_level("Secret", len(d.levels))
            d.show_level(SURFACE)
            d.player_view["players"] = ["Alice", "Bob"]
            d.player_view["levels"] = [SURFACE, caves]
            ids["caves"] = caves
            ids["secret"] = secret

        self.on_engine(setup_map)
        dm = self.screen()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]
        ws_a, key_a = self._join(dm, port, "Alice")
        ws_b, key_b = self._join(dm, port, "Bob")
        try:
            # 1. Length limit (500 max).
            r501, _ = self._req(ws_a, 1, "online.chat.send", {"text": "x" * 501})
            self.assertFalse(r501["ok"])
            r500, _ = self._req(ws_a, 2, "online.chat.send", {"text": "x" * 500})
            self.assertTrue(r500["ok"])
            self._drain_matching(ws_b, lambda m: "onlineChat" in m)
            dm.pump()

            # 2. Shared chat -> saved, sent to DM + Alice + Bob.
            r_pub, seq_a = self._req(ws_a, 3, "online.chat.send", {"text": "<b>Hi all</b>"})
            self.assertTrue(r_pub["ok"])
            bob_pub = self._drain_matching(ws_b, lambda m: "onlineChat" in m)
            dm.pump()
            self.assertEqual(bob_pub[-1]["onlineChat"][-1]["text"], "<b>Hi all</b>")
            self.assertTrue(any(
                any(c["text"] == "<b>Hi all</b>" for c in m.get("onlineChat", ()))
                for m in dm.numbered
            ))

            # 3. Whisper to DM -> saved, sent ONLY to Alice & DM (not Bob!).
            r_wdm, _ = self._req(ws_a, 4, "online.chat.send", {"text": "Secret trap", "to": "DM"})
            self.assertTrue(r_wdm["ok"])
            self.assertEqual(self._drain_matching(ws_b, lambda m: "onlineChat" in m), [])
            dm.pump()
            self.assertTrue(any(
                any(c["text"] == "Secret trap" and c["to"] == "DM" for c in m.get("onlineChat", ()))
                for m in dm.numbered
            ))

            # 4. Player-to-player whisper -> ONLY Alice & Bob get it, NEVER saved, NEVER sent to DM!
            dm_before = len(dm.numbered)
            r_p2p, p2p_seq = self._req(ws_a, 5, "online.chat.send", {"text": "Psst Bob", "to": "Bob"})
            self.assertTrue(r_p2p["ok"])
            self.assertTrue(any(
                any(c["text"] == "Psst Bob" and c["to"] == "Bob" for c in m.get("onlineChat", ()))
                for m in p2p_seq
            ))
            bob_p2p = self._drain_matching(ws_b, lambda m: "onlineChat" in m)
            self.assertTrue(any(
                any(c["text"] == "Psst Bob" and c["sender"] == "Alice" for c in m.get("onlineChat", ()))
                for m in bob_p2p
            ))
            dm.pump()
            self.assertFalse(any(
                "onlineChat" in m and any(c["text"] == "Psst Bob" for c in m["onlineChat"])
                for m in dm.numbered[dm_before:]
            ))

            # Check saved vs unsaved on player_layer and save/reload round-trip!
            saved_texts = self.on_engine(lambda e: [c["text"] for c in e.doc.player_layer.chat])
            self.assertIn("<b>Hi all</b>", saved_texts)
            self.assertIn("Secret trap", saved_texts)
            self.assertNotIn("Psst Bob", saved_texts)
            map_path = os.path.join(self.tmp, "chat_save.hexmap")
            self.on_engine(lambda e: write_map(map_path, e.doc))
            loaded, _notice = read_map(map_path)
            self.assertEqual([c["text"] for c in loaded.player_layer.chat], saved_texts)

            # Reconnecting player snapshot includes shared + own whispers only (another
            # player's came from memory: it isn't in the saved map).
            from hexmap import websocket
            ws_b2 = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
            ws_b2.sock.settimeout(3.0)
            ws_b2.send(json.dumps({"t": "hello", "playerKey": key_b}))
            snap_b2 = None
            while True:
                m = json.loads(ws_b2.receive())
                if m.get("t") == "snapshot":
                    snap_b2 = m
                    break
            try:
                snap_texts = [c["text"] for c in snap_b2["onlineChatSnapshot"]]
                self.assertIn("<b>Hi all</b>", snap_texts)
                self.assertNotIn("Secret trap", snap_texts)
                self.assertIn("Psst Bob", snap_texts)
            finally:
                ws_b2.close()

            # Rebuild clean Bob socket on Surface for ping test, move ws_b to Caves first.
            self._req(ws_b, 6, "level.show", {"level": ids["caves"]})
            self._drain_matching(ws_b, lambda m: False)

            # 5. Pings: Alice on Surface pings (2, 2) -> DM gets it, Bob (on Caves) does NOT! Pings never saved.
            p_ok, _ = self._req(ws_a, 7, "online.ping", {"h": [2, 2]})
            self.assertTrue(p_ok["ok"])
            self.assertEqual(self._drain_matching(ws_b, lambda m: "onlinePings" in m), [])
            dm.pump()
            self.assertTrue(any(
                any(p["h"] == [2, 2] and p["who"] == "Alice" for p in m.get("onlinePings", ()))
                for m in dm.numbered
            ))
            # Out-of-bounds hex ping refused.
            p_bad, _ = self._req(ws_a, 8, "online.ping", {"h": [999, 999]})
            self.assertFalse(p_bad["ok"])

            # 6. Look here: DM moves view on Surface -> brings Bob back from Caves to Surface at DM center!
            lh = dm.request("online.host.look_here", {
                "sheet": [SURFACE, 0, None], "pan": [12.0, 34.0], "zoom": 44.0, "center": [3.5, 2.5],
            })["value"]
            self.assertEqual(lh["moved"], 2)
            bob_lh = self._drain_matching(ws_b, lambda m: m.get("t") == "snapshot" or "onlineLookHere" in m)
            self.assertTrue(any(
                m.get("view", {}).get("sheet", [None])[0] == SURFACE for m in bob_lh if m.get("t") == "snapshot"
            ))
            self.assertTrue(any(
                m.get("onlineLookHere", {}).get("center") == [3.5, 2.5] for m in bob_lh
            ))

            # Unopened secret sheet in look_here does NOT switch players to secret!
            dm.request("online.host.look_here", {
                "sheet": [ids["secret"], 0, None], "pan": [0.0, 0.0], "zoom": 30.0, "center": [1.0, 1.0],
            })
            self.assertEqual(self._drain_matching(ws_b, lambda m: m.get("t") == "snapshot"), [])
        finally:
            ws_a.close()
            ws_b.close()


class Step1613AutosaveHoldUndoTest(Step1612ChatWhispersPingsLookHereTest):
    """16.13: Save prompt & autosave while hosting, Hold token safety, and DM undo
    respecting player token moves with a status-bar note."""

    def test_save_before_hosting_and_autosave_only_while_hosting(self):
        import time
        from hexmap import storage
        from hexmap.model import Document
        dm = self.screen()
        with tempfile.TemporaryDirectory() as td:
            save_path = os.path.join(td, "campaign.hexmap")
            asked = []

            class FakeNative:
                def __init__(self, answers):
                    self._answers = list(answers)

                def ask_save_path(self, initial, start=None):
                    asked.append(initial)
                    return self._answers.pop(0) if self._answers else None

            def saved_paint(path, h):
                mdata, _ = storage.read_map(path)
                d = Document()
                d.load(mdata)
                return d.effective_fill(h)

            # Never-saved map with cancelled Save prompt -> hosting does NOT start.
            self.on_engine(lambda e: setattr(e, "native", FakeNative([None, save_path])))
            r_cancel = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
            self.assertFalse(r_cancel["hosting"])
            self.assertTrue(r_cancel.get("cancelled"))
            self.assertEqual(len(asked), 1)
            self.assertFalse(os.path.exists(save_path))

            # Confirmed Save prompt -> saves map first, then starts hosting.
            r_ok = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
            self.assertTrue(r_ok["hosting"])
            self.assertTrue(os.path.isfile(save_path))
            self.assertEqual(self.on_engine(lambda e: e.current_path), save_path)

            # Speed up debounce for deterministic timing check.
            self.on_engine(lambda e: setattr(e.online_host, "autosave_delay", 0.45))
            self.on_engine(lambda e: e.doc.set_paint((1, 1), "#336699"))
            dm.pump()
            # Immediately after change (before debounce elapses), disk still has old save.
            self.assertNotEqual(saved_paint(save_path, (1, 1)), "#336699")
            # Wait for autosave debounce after changes stop.
            deadline = time.time() + 3.0
            while time.time() < deadline:
                if not self.on_engine(lambda e: e.doc.dirty):
                    break
                time.sleep(0.05)
            self.assertFalse(self.on_engine(lambda e: e.doc.dirty))
            self.assertEqual(saved_paint(save_path, (1, 1)), "#336699")

            # Stop hosting -> changes NEVER autosave while not hosting.
            dm.request("online.host.stop", {})
            self.on_engine(lambda e: e.doc.set_paint((2, 2), "#aa4444"))
            dm.pump()
            time.sleep(0.25)
            self.assertTrue(self.on_engine(lambda e: e.doc.dirty))
            self.assertNotEqual(saved_paint(save_path, (2, 2)), "#aa4444")

    def test_hold_and_dm_undo_with_players(self):
        from hexmap.icons import Icon
        from hexmap.model import SURFACE
        dm = self.screen()

        def setup(e):
            e.doc.player_view["players"] = ["Alice"]
            lid = e.doc.add_level("Caves", len(e.doc.levels))
            e.doc.show_level(SURFACE)
            e.doc.set_player_level(lid, True)
            e.doc.set_paint((1, 1), "#226644")
            t1 = e.doc.place_token(
                "Hero", owners=["Alice"], everyone=False,
                icon=Icon("star", "#ffd166"), h=(1, 1),
            )
            t2 = e.doc.place_token(
                "Scout", owners=["Alice"], everyone=False,
                icon=Icon("star", "#66aaff"), h=(2, 2), level=lid,
            )
            t3 = e.doc.place_token(
                "Villain", owners=[], everyone=False,
                icon=Icon("star", "#ff5566"), h=(5, 5),
            )
            return lid, t1, t2, t3

        caves_id, t1, t2, t3 = self.on_engine(setup)
        dm.pump()

        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]
        ws_a, _ = self._join(dm, port, "Alice")
        try:
            self._req(ws_a, 1, "hello", {"view": "player"})
            self._drain_matching(ws_a, lambda m: m.get("t") == "snapshot")

            # Hold ON: DM deletes Caves level & paints Hero's hex (1, 1) red.
            dm.request("hold", {"on": True})
            self.on_engine(lambda e: e.doc.delete_level(caves_id))
            self.on_engine(lambda e: e.doc.set_paint((1, 1), "#bb2222"))
            dm.pump()
            # Even after Hero moves on released Surface during Hold, Scout on Caves stays in released_doc!
            r_mv = self._req(ws_a, 2, "token.move", {"id": t1, "h": [2, 1]})[0]
            self.assertTrue(r_mv["ok"])
            self.assertIsNotNone(self.on_engine(lambda e: e.released_doc.token(t2)))
            # Release: now held level deletion & red hex arrive.
            dm.request("hold.release", {})
            self._drain_matching(ws_a, lambda m: m.get("t") == "snapshot")
            self.assertIsNone(self.on_engine(lambda e: e.released_doc.token(t2)))
            dm.request("hold", {"on": False})
        finally:
            ws_a.close()
            dm.request("online.host.stop", {})

        # Fresh hosting session to test DM Undo ordering and player token move conflict.
        dm2 = self.screen()
        def setup2(e):
            e.doc.player_view["players"] = ["Alice"]
            th = e.doc.place_token(
                "Hero", owners=["Alice"], everyone=False,
                icon=Icon("star", "#ffd166"), h=(1, 1),
            )
            e.doc.set_paint((0, 0), "#3355aa")
            e.doc.move_token(th, (2, 2))
            ts = e.doc.place_token(
                "Goblin", owners=[], everyone=False,
                icon=Icon("star", "#ff4444"), h=(4, 4),
            )
            return th, ts

        t_hero, t_side = self.on_engine(setup2)
        dm2.pump()

        st2 = dm2.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        ws2, _ = self._join(dm2, st2["port"], "Alice")
        try:
            self._req(ws2, 1, "hello", {"view": "player"})
            self._drain_matching(ws2, lambda m: m.get("t") == "snapshot")

            # Alice moves Hero from (2, 2) to (3, 3).
            self.assertTrue(self._req(ws2, 2, "token.move", {"id": t_hero, "h": [3, 3]})[0]["ok"])
            # DM's next_undo skips Alice's move and still shows DM's last step ("Place token Goblin").
            dm2.pump()
            last_map = next(m["map"] for m in reversed(dm2.numbered) if "map" in m)
            self.assertEqual(last_map["undo"], "Place token Goblin")
            self.assertEqual(
                self.on_engine(lambda e: e.map_info(e.screens[dm2.screen])["undo"]),
                "Place token Goblin",
            )

            # 1st DM Undo: undoes Goblin cleanly while Hero stays at (3, 3).
            u1 = dm2.request("undo", {})
            self.assertTrue(u1["ok"])
            self.assertEqual(u1["value"], "Place token Goblin")
            self.assertIsNone(self.on_engine(lambda e: e.doc.token(t_side)))
            self.assertEqual(self.on_engine(lambda e: e.doc.token(t_hero).h), (3, 3))

            # 2nd DM Undo: DM's "Move token Hero" was before Alice moved Hero -> leaves Hero + note!
            u2 = dm2.request("undo", {})
            self.assertTrue(u2["ok"])
            self.assertIsInstance(u2["value"], dict)
            self.assertIn("note", u2["value"])
            self.assertIn("Alice", u2["value"]["note"])
            self.assertEqual(self.on_engine(lambda e: e.doc.token(t_hero).h), (3, 3))

            # 3rd DM Undo: undoes DM's Paint (0, 0), STILL leaving Hero at (3, 3)!
            u3 = dm2.request("undo", {})
            self.assertTrue(u3["ok"])
            self.assertEqual(u3["value"], "Paint")
            self.assertEqual(self.on_engine(lambda e: e.doc.token(t_hero).h), (3, 3))
            self.assertNotEqual(self.on_engine(lambda e: e.doc.effective_fill((0, 0))), "#3355aa")
        finally:
            ws2.close()
            dm2.request("online.host.stop", {})


class Step1614SafetyPassTest(Step1612ChatWhispersPingsLookHereTest):
    """16.14: Adversarial security tests written from a player's perspective."""

    @staticmethod
    def _tiny_png_chunk(ctype, data):
        import struct
        import zlib
        return (
            struct.pack(">I", len(data))
            + ctype
            + data
            + struct.pack(">I", zlib.crc32(ctype + data) & 0xffffffff)
        )

    @classmethod
    def _make_png(cls, width, height):
        import struct
        import zlib
        row = b"\x00" + b"\x80\x40\x20\xff" * width
        idat = zlib.compress(row * height)
        ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
        return (
            b"\x89PNG\r\n\x1a\n"
            + cls._tiny_png_chunk(b"IHDR", ihdr)
            + cls._tiny_png_chunk(b"IDAT", idat)
            + cls._tiny_png_chunk(b"IEND", b"")
        )

    def test_player_ops_allowlist_and_malformed_args_refused(self):
        from hexmap.door import OPS, PLAYER_OPS
        from hexmap.icons import Icon
        from hexmap.model import SURFACE

        dm = self.screen()

        def setup(e):
            e.doc.player_view["players"] = ["Alice", "Bob"]
            secret_lv = e.doc.add_level("SecretVault", len(e.doc.levels))
            e.doc.show_level(SURFACE)
            e.doc.set_player_level(secret_lv, False)
            # Portal on a visible hex pointing to secret level must stay hidden & unusable.
            e.doc.add_link(((SURFACE, 0), (1, 1)), ((secret_lv, 0), (2, 2)))
            tok_bob = e.doc.place_token("BobHero", Icon("star", "#00ff00"), (2, 2), owners=["Bob"], everyone=False)
            tok_hid = e.doc.place_token("Spy", Icon("star", "#ff0000"), (3, 3), everyone=True, hidden=True)
            return secret_lv, tok_bob, tok_hid

        secret_lv, tok_bob, tok_hid = self.on_engine(setup)
        dm.pump()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]
        ws_a, _ = self._join(dm, port, "Alice")
        try:
            # Bump rate limit high enough to probe every single DM-only op in one pass.
            self.on_engine(lambda e: setattr(e.online_host.door, "rate_limit", 5000))
            dm_only_ops = [
                op for op in list(OPS) + list(self.on_engine(lambda e: e.addon_ops))
                if op not in PLAYER_OPS and op not in self.on_engine(lambda e: e.addon_player_ops)
            ]
            self.assertGreater(len(dm_only_ops), 30)
            for idx, op in enumerate(dm_only_ops, start=10):
                res, _ = self._req(ws_a, idx, op, {})
                self.assertFalse(res["ok"], f"{op} was unexpectedly permitted for player")
                self.assertEqual(res.get("error"), "Only the DM can do that.")

            # Malformed / non-dict args & NaN/type confusion in allowed PLAYER_OPS.
            ws_a.send(json.dumps({"t": "req", "id": 9001, "op": "view", "args": ["not-a-dict"]}))
            r_args = json.loads(ws_a.receive())
            self.assertFalse(r_args["ok"])

            bad_calls = [
                ("view", {"zoom": "nan"}),
                ("view", {"pan": ["inf", 0]}),
                ("view", {"level": secret_lv}),
                ("view", {"sheet": [secret_lv, 0, None]}),
                ("routes", {"size": -5}),
                ("routes", {"size": "inf"}),
                ("level.step", {"delta": "bad"}),
                ("level.show", {"level": secret_lv}),
                ("scale.show", {"scale": 99}),
                ("portal.go", {"end": [[secret_lv, 0], [2, 2]]}),
                ("token.move", {"id": tok_bob, "h": [3, 2]}),
                ("token.move", {"id": tok_hid, "h": [3, 2]}),
                ("online.ping", {"h": [999, 999]}),
            ]
            for rid, (op, a) in enumerate(bad_calls, start=9100):
                r, _ = self._req(ws_a, rid, op, a)
                self.assertFalse(r["ok"], f"{op} with {a} should fail")
        finally:
            ws_a.close()
            dm.request("online.host.stop", {})

    def test_size_limits_rate_limit_and_pending_cap(self):
        import base64
        import socket
        from hexmap import websocket

        dm = self.screen()
        many_players = [f"P{i}" for i in range(30)]
        self.on_engine(lambda e: e.doc.player_view.__setitem__("players", many_players))
        dm.pump()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]

        # 1. Pre-auth oversized message (> 8 KB) is refused.
        ws_big_pre = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
        try:
            ws_big_pre.send(json.dumps({"t": "join_pick", "name": "P0" + ("A" * 9000)}))
            err = json.loads(ws_big_pre.receive())
            self.assertEqual(err.get("t"), "join_error")
        finally:
            ws_big_pre.close()

        # 2. Pending join cap (MAX_PENDING = 24): 25th waiting player is refused!
        waiting = []
        self.on_engine(lambda e: setattr(e.online_host, "max_pending_each", 24))
        self.on_engine(lambda e: setattr(e.online_host.door, "max_sockets_each", 48))
        try:
            for i in range(24):
                w = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
                waiting.append(w)
                w.send(json.dumps({"t": "join_pick", "name": f"P{i}"}))
                ack = json.loads(w.receive())
                self.assertEqual(ack.get("t"), "join_waiting")
            w25 = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
            waiting.append(w25)
            w25.send(json.dumps({"t": "join_pick", "name": "P25"}))
            deny = json.loads(w25.receive())
            self.assertEqual(deny.get("t"), "join_error")
            self.assertIn("Too many", deny.get("error", ""))
        finally:
            for w in waiting:
                w.close()

        # 3. Upload & message size caps + rate limit for authenticated player P0.
        ws_a, key_a = self._join(dm, port, "P0")
        ws_a2 = None
        try:
            # Oversized PNG dimension (>256px) refused.
            big_dim = base64.b64encode(self._make_png(300, 10)).decode("ascii")
            r_dim, _ = self._req(ws_a, 10, "online.char.submit", {"name": "Giant", "imageBase64": big_dim})
            self.assertFalse(r_dim["ok"])

            # Fake script/HTML disguised as PNG upload refused.
            fake_b64 = base64.b64encode(b"<script>alert(1)</script>").decode("ascii")
            r_fake, _ = self._req(ws_a, 11, "online.char.submit", {"name": "Bad", "imageBase64": fake_b64})
            self.assertFalse(r_fake["ok"])

            # Oversized chat (>500 chars) refused.
            r_chat, _ = self._req(ws_a, 12, "online.chat.send", {"text": "x" * 501})
            self.assertFalse(r_chat["ok"])

            # Multi-frame continuation message > 512 KB closes socket.
            ws_huge = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
            try:
                ws_huge.send(json.dumps({"t": "join_enter", "playerKey": key_a}))
                while json.loads(ws_huge.receive()).get("t") != "snapshot":
                    pass
                f1 = bytearray(websocket.frame(websocket.TEXT, b"A" * 300_000, mask=True))
                f1[0] &= 0x7F  # clear FIN bit so it continues in next frame
                f2 = websocket.frame(websocket.CONTINUATION, b"B" * 300_000, mask=True)
                ws_huge.sock.sendall(bytes(f1) + f2)
                with self.assertRaises(websocket.Closed):
                    ws_huge.receive()
            finally:
                ws_huge.close()

            # Per-player request rate limit (tested across same session key).
            self.on_engine(lambda e: setattr(e.online_host.door, "rate_limit", 4))
            self.on_engine(lambda e: e.online_host.door._rate_buckets.clear())
            outcomes = []
            for k in range(8):
                r, _ = self._req(ws_a, 200 + k, "ping", {"echo": k})
                outcomes.append(r["ok"])
            self.assertEqual(outcomes[:4], [True, True, True, True])
            self.assertFalse(outcomes[-1])

            # Second tab sharing the same playerKey is STILL rate-limited by the same bucket!
            ws_a2 = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
            ws_a2.send(json.dumps({"t": "join_enter", "playerKey": key_a}))
            while json.loads(ws_a2.receive()).get("t") != "snapshot":
                pass
            r_tab2, _ = self._req(ws_a2, 300, "ping", {"echo": 9})
            self.assertFalse(r_tab2["ok"])
            self.assertIn("Slow down", r_tab2.get("error", ""))
        finally:
            if ws_a2 is not None:
                ws_a2.close()
            ws_a.close()
            dm.request("online.host.stop", {})

    def test_players_door_isolation_hidden_pictures_and_xss_sinks(self):
        import pathlib
        import re
        import urllib.error
        import urllib.request
        from hexmap import websocket
        from hexmap.icons import IMAGE, Icon
        from hexmap.model import SURFACE

        # Static audit: zero unsafe HTML sinks across player UI & host UI JS files.
        js_files = (
            list(pathlib.Path(ROOT, "online", "hexplore_online", "screen").glob("*.js"))
            + list(pathlib.Path(ROOT, "hexmap", "screen").glob("player*.js"))
            + [pathlib.Path(ROOT, "hexmap", "screen", p) for p in ("hover.js", "dialogs.js", "tokens.js")]
        )
        for jf in js_files:
            txt = jf.read_text(encoding="utf-8")
            self.assertIsNone(
                re.search(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write", txt),
                f"Unsafe HTML sink in {jf}",
            )

        hidden_png = self._make_png(8, 8)
        visible_png = self._make_png(8, 8)

        dm = self.screen()
        def setup(e):
            d = e.doc
            d.player_view["players"] = ["Alice", "<img src=x onerror=alert(1)>"]
            d.assets["assets/photos/secret_map.png"] = hidden_png
            d.assets["assets/photos/open_map.png"] = visible_png
            # Hidden icon picture MUST never be served on PlayersDoor /pic/!
            d.place_icon([(2, 2)], Icon(shape=IMAGE, picture="secret_map.png", hidden=True))
            # Pending character picture also must NOT leak before Approve.
            d.place_icon([(3, 3)], Icon(shape=IMAGE, picture="open_map.png", hidden=False))
            e.current_path = os.path.join(ROOT, "secret_campaign_path.hexmap")

        self.on_engine(setup)
        dm.pump()
        st = dm.request("online.host.start", {"sameHouse": True, "internet": False})["value"]
        port = st["port"]
        ws_a, key_a = self._join(dm, port, "Alice")
        try:
            def http_code(path, headers=None, method="GET"):
                req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", method=method)
                for hk, hv in (headers or {}).items():
                    req.add_header(hk, hv)
                try:
                    with urllib.request.urlopen(req, timeout=2.0) as resp:
                        return resp.status, resp.read()
                except urllib.error.HTTPError as err:
                    return err.code, err.read()

            # DM paths, files, traversal, and non-GET methods must never expose anything.
            for bad_path in (
                "/s/anything/main.js",
                "/main.js",
                "/frame.js",
                "/host_ui.js",
                "/player.html",
                "/player.js",
                "/../hexmap/door.py",
                "/%2e%2e/hexmap/door.py",
                "/icons/../../hexmap/door.py",
            ):
                code, _ = http_code(bad_path)
                self.assertIn(code, (403, 404), f"{bad_path} returned {code}")

            self.assertEqual(http_code("/", method="POST")[0], 405)
            self.assertEqual(http_code("/", headers={"Host": "evil.example"})[0], 403)
            self.assertEqual(http_code("/", headers={"Origin": "http://evil.example"})[0], 403)
            self.assertEqual(http_code("/", headers={"Sec-Fetch-Site": "cross-site"})[0], 403)

            # Visible picture succeeds with valid key; hidden picture returns 404 even with valid key!
            c_ok, b_ok = http_code(f"/pic/open_map.png?k={key_a}")
            self.assertEqual(c_ok, 200)
            self.assertEqual(b_ok, visible_png)
            self.assertEqual(http_code(f"/pic/secret_map.png?k={key_a}")[0], 404)
            self.assertEqual(http_code("/pic/open_map.png")[0], 403)

            # Attempting to spoof DM screen ID or role="dm" via PlayersDoor WS gets forced back to player!
            ws_spoof = websocket.connect(f"ws://127.0.0.1:{port}/ws", origin=f"http://127.0.0.1:{port}")
            try:
                ws_spoof.send(json.dumps({
                    "t": "hello",
                    "screen": dm.screen,
                    "role": "dm",
                    "player_view": True,
                    "playerKey": key_a,
                }))
                welcome = json.loads(ws_spoof.receive())
                self.assertEqual(welcome["person"]["role"], "player")
                self.assertNotEqual(welcome["screen"], dm.screen)
                snap = None
                for _ in range(5):
                    m = json.loads(ws_spoof.receive())
                    if m.get("t") == "snapshot":
                        snap = m
                        break
                self.assertIsNotNone(snap)
                blob = json.dumps(snap)
                self.assertNotIn("secret_campaign_path", blob)
                self.assertNotIn("secret_map.png", blob)
                self.assertNotIn("addons", snap)
            finally:
                ws_spoof.close()
        finally:
            ws_a.close()
            dm.request("online.host.stop", {})


class Step1615ReleaseAndVersionTest(EngineCase, unittest.TestCase):
    """16.15: Stage 16 launcher version, APP_NAME, zip hash/size match, and HEXPLORE_ONLINE_FROM install."""

    def test_stage_16_launcher_app_name_and_perf12_rows(self):
        import importlib.util
        with open(os.path.join(ROOT, "launcher", "launcher.rc"), encoding="utf-8") as f:
            rc = f.read()
        for needed in ("FILEVERSION 16,0,0,0", "PRODUCTVERSION 16,0,0,0",
                       '"FileDescription", "Hexplore launcher (Stage 16)"',
                       '"FileVersion", "16.0 (Stage 16)"',
                       '"ProductVersion", "Stage 16"'):
            self.assertIn(needed, rc)
        with open(os.path.join(ROOT, "launcher", "launcher.manifest"), encoding="utf-8") as f:
            self.assertIn('version="16.0.0.0"', f.read())
        from hexmap import storage
        self.assertEqual(storage.APP_NAME, "Hexplore (stage 16)")
        try:
            import pefile
            exe = os.path.join(ROOT, "Click here to start.exe")
            if os.path.exists(exe):
                pe = pefile.PE(exe)
                self.assertEqual((pe.FILE_HEADER.Machine, pe.OPTIONAL_HEADER.Subsystem), (0x8664, 2))
                self.assertEqual(pe.VS_FIXEDFILEINFO[0].FileVersionMS >> 16, 16)
        except ImportError:
            pass
        spec = importlib.util.spec_from_file_location("perf12_16", os.path.join(ROOT, "dev-tools", "perf12.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for added in ("pv", "players6", "tokenmove"):
            self.assertIn(added, mod.ROWS)

    def test_dist_zip_matches_addons_and_installs_via_env_end_to_end(self):
        zpath = os.path.join(ROOT, "dist", "hexplore-online.zip")
        self.assertTrue(os.path.isfile(zpath))
        with open(zpath, "rb") as f:
            raw = f.read()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), addons.ONLINE_SHA256)
        self.assertEqual(len(raw), addons.ONLINE_SIZE)

        tmp = tempfile.mkdtemp(prefix="hexplore-1615-install-")
        old_addons = os.environ.get("HEXPLORE_ADDONS_DIR")
        old_from = os.environ.get("HEXPLORE_ONLINE_FROM")
        try:
            os.environ["HEXPLORE_ADDONS_DIR"] = tmp
            os.environ["HEXPLORE_ONLINE_FROM"] = zpath
            addons.install_online()
            from hexmap.door import Engine
            eng = Engine().start()
            try:
                self.assertIn("online.info", eng.addon_ops)
                self.assertIn("online.chat.send", eng.addon_player_ops)
            finally:
                eng.stop()
        finally:
            if old_addons is None:
                os.environ.pop("HEXPLORE_ADDONS_DIR", None)
            else:
                os.environ["HEXPLORE_ADDONS_DIR"] = old_addons
            if old_from is None:
                os.environ.pop("HEXPLORE_ONLINE_FROM", None)
            else:
                os.environ["HEXPLORE_ONLINE_FROM"] = old_from
            for k in list(sys.modules):
                if k == "hexplore_online" or k.startswith("hexplore_online."):
                    sys.modules.pop(k, None)
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
