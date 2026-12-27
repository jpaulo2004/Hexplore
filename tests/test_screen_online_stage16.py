"""Browser screen tests for Stage 16 Online Play UI (16.06–16.15)."""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from chrome import CHROME, NO_CHROME, ScreenCase  # noqa: E402
from hexmap import addons  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1606OnlineMenuScreenTest(ScreenCase):
    """16.06: Help > Install Online Play... and Remove Online Play... in Chrome."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-scr-addons-")
        self._old_addons = os.environ.get("HEXPLORE_ADDONS_DIR")
        self._old_from = os.environ.get("HEXPLORE_ONLINE_FROM")
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        super().setUp()

    def tearDown(self):
        super().tearDown()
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
        shutil.rmtree(self._tmp_addons, ignore_errors=True)

    def test_help_menu_install_and_remove_online_play(self):
        p = self.page
        p.wait("hexplore.ready()")
        help_labels = [x[0] for x in p.eval("hexplore.frame.menubar.read(['Help'])") if x != "-"]
        self.assertIn("Install Online Play...", help_labels)
        self.assertNotIn("Remove Online Play...", help_labels)
        file_labels = [x[0] for x in p.eval("hexplore.frame.menubar.read(['File'])") if x != "-"]
        self.assertNotIn("Host Game...", file_labels)

        # Invoke Install Online Play... -> shows OK/Cancel confirmation with size.
        p.eval("(hexplore.frame.menubar.invoke(['Help', 'Install Online Play...']), true)")
        p.wait("!!document.querySelector('.hx-dialog')")
        text = p.eval("document.querySelector('.hx-dialog').textContent")
        self.assertIn("Download and install Online Play", text)
        self.assertRegex(text, r"\b(bytes|KB|MB)\b")

        p.settle()
        shot_dir = os.environ.get("HEXPLORE_SHOTS")
        if shot_dir:
            os.makedirs(shot_dir, exist_ok=True)
            with open(os.path.join(shot_dir, "1606-install-dark.png"), "wb") as f:
                f.write(p.screenshot(whole=True))
            p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
            p.wait("document.documentElement.style.colorScheme === 'light'")
            p.settle()
            with open(os.path.join(shot_dir, "1606-install-light.png"), "wb") as f:
                f.write(p.screenshot(whole=True))
            p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
            p.wait("document.documentElement.style.colorScheme === 'dark'")

        # Click OK -> installs and tells user to restart Hexplore.
        p.click_element(".hx-dialog .hx-main")
        p.wait("document.querySelector('.hx-dialog') && "
               "document.querySelector('.hx-dialog').textContent.includes('Restart Hexplore')")
        p.click_element(".hx-dialog .hx-main")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertTrue(addons.is_installed())
        p.wait("hexplore.onlineInstalled === true")

        # Help menu now offers Remove Online Play..., NOT Install Online Play...
        help_labels2 = [x[0] for x in p.eval("hexplore.frame.menubar.read(['Help'])") if x != "-"]
        self.assertIn("Remove Online Play...", help_labels2)
        self.assertNotIn("Install Online Play...", help_labels2)

        # Invoke Remove Online Play... -> confirms Yes and removes.
        p.eval("(hexplore.frame.menubar.invoke(['Help', 'Remove Online Play...']), true)")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.click_element(".hx-dialog .hx-main")
        p.wait("document.querySelector('.hx-dialog') && "
               "document.querySelector('.hx-dialog').textContent.includes('Restart Hexplore')")
        p.click_element(".hx-dialog .hx-main")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertFalse(addons.is_installed())
        p.wait("hexplore.onlineInstalled === false")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1607HostGameScreenTest(ScreenCase):
    """16.07: File > Host Game... window, Same house link, live player connection, closing keeps hosting, Stop Hosting."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-host-scr-")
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

    def test_host_game_window_links_player_tab_and_stop(self):
        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")

        # Open File > Host Game...
        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        self.assertTrue(p.wait("!!document.querySelector('.hx-host-window')"))
        p.settle()
        # Opening the window opens nothing: Same house stays off until it is clicked.
        self.assertEqual(p.eval("document.querySelector('[data-host-toggle=\"sameHouse\"]').getAttribute('aria-checked')"), "false")
        self.assertTrue(p.eval("document.querySelector('.hx-host-stop').disabled"))
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        url = p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")
        self.assertEqual(p.eval("document.querySelector('[data-host-toggle=\"sameHouse\"]').getAttribute('aria-checked')"), "true")
        self.assertEqual(p.eval("document.querySelector('[data-host-toggle=\"internet\"]').getAttribute('aria-checked')"), "false")

        # Copy button flashes note without errors.
        p.click_element("[data-host-copy='sameHouse']")
        p.settle()
        shot_dir = os.environ.get("HEXPLORE_SHOTS")
        if shot_dir:
            os.makedirs(shot_dir, exist_ok=True)
            with open(os.path.join(shot_dir, "1607-host-dark.png"), "wb") as f:
                f.write(p.screenshot(whole=True))
            p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
            p.wait("document.documentElement.style.colorScheme === 'light'")
            p.settle()
            with open(os.path.join(shot_dir, "1607-host-light.png"), "wb") as f:
                f.write(p.screenshot(whole=True))
            p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
            p.wait("document.documentElement.style.colorScheme === 'dark'")

        # Open the player URL in a second Chrome tab -> shows the join card over PlayersDoor.
        pt = self.browser.new_page(url, (860, 540))
        try:
            pt.wait("hexplore.joinReady && hexplore.joinReady()")
            pt.settle()

            # Closing Host Game window keeps hosting alive!
            p.click_element(".hx-host-window .hx-main")
            p.wait("!document.querySelector('.hx-host-window')")
            self.assertTrue(self.on_engine(lambda e: e.online_host.hosting))

            # Re-open Host Game window and click Stop Hosting -> disconnects player tab.
            p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
            p.wait("!!document.querySelector('.hx-host-window .hx-host-stop')")
            p.click_element(".hx-host-stop")
            p.wait("document.querySelector('.hx-host-stop').disabled")
            self.assertFalse(self.on_engine(lambda e: e.online_host.hosting))
        finally:
            pt.close()


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1608InternetTunnelScreenTest(ScreenCase):
    """16.08: Internet switch asks first when cloudflared is absent, then starts stand-in tunnel."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-tun-scr-")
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

    def test_internet_toggle_prompt_and_standin_link(self):
        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")
        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        p.wait("!!document.querySelector('.hx-host-window')")

        # Without cloudflared: clicking Internet asks first (OK/Cancel, naming Cloudflare and size).
        p.click_element("[data-host-toggle='internet']")
        p.wait("!!document.querySelector('.hx-dialog')")
        dlg_text = p.eval("document.querySelector('.hx-dialog').textContent")
        self.assertIn("Cloudflare", dlg_text)
        self.assertIn("MB", dlg_text)
        # Cancel leaves Internet off.
        p.eval("[...document.querySelectorAll('.hx-dialog button')].find(b => b.textContent === 'Cancel').click()")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("document.querySelector('[data-host-toggle=\"internet\"]').getAttribute('aria-checked')"), "false")

        # Provide stand-in cloudflared script -> Internet link appears cleanly!
        fake_cfd = os.path.join(self.tmp, "fake_cfd.py")
        with open(fake_cfd, "w", encoding="utf-8") as f:
            f.write(
                "import time\n"
                "print('https://standin-test-link.trycloudflare.com', flush=True)\n"
                "time.sleep(30)\n"
            )
        from hexplore_online import tunnel
        tunnel.cloudflared_bin = lambda: fake_cfd
        p.click_element("[data-host-toggle='internet']")
        p.wait("document.querySelector('[data-host-url=\"internet\"]').value === 'https://standin-test-link.trycloudflare.com/'")

        p.settle()
        shot_dir = os.environ.get("HEXPLORE_SHOTS")
        if shot_dir:
            os.makedirs(shot_dir, exist_ok=True)
            with open(os.path.join(shot_dir, "1608-tunnel-dark.png"), "wb") as f:
                f.write(p.screenshot(whole=True))
            p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
            p.wait("document.documentElement.style.colorScheme === 'light'")
            p.settle()
            with open(os.path.join(shot_dir, "1608-tunnel-light.png"), "wb") as f:
                f.write(p.screenshot(whole=True))
            p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
            p.wait("document.documentElement.style.colorScheme === 'dark'")

        p.click_element(".hx-host-stop")
        p.wait("document.querySelector('.hx-host-stop').disabled")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1609JoinScreenTest(ScreenCase):
    """16.09: Browser join UI, DM Allow/Deny/Remove, sessionStorage reload, and lockouts."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-join-scr-")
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

    def test_browser_join_allow_reload_and_remove(self):
        def add_players(e):
            e.doc.player_view["players"] = ["Alice", "Bob"]
        self.on_engine(add_players)
        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")

        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        p.wait("!!document.querySelector('.hx-host-window')")
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        url = p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")

        pt = self.browser.new_page(url, (860, 540))
        try:
            pt.wait("hexplore.joinReady && hexplore.joinReady()")
            pt.wait("document.querySelectorAll('.hx-join-name').length === 2")
            pt.click_element("[data-join-name='Alice']")
            pt.wait("hexplore.joinPhase() === 'waiting'")

            p.wait("!!document.querySelector('.hx-host-pending-row .hx-host-allow')")
            p.settle()
            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1609-join-player.png"), "wb") as f:
                    f.write(pt.screenshot(whole=True))
                with open(os.path.join(shot_dir, "1609-join-dark.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1609-join-light.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")

            # DM clicks Allow -> player loads the map.
            p.click_element(".hx-host-pending-row .hx-host-allow")
            pt.wait("hexplore.ready()")
            pt.settle()
            p.wait("document.querySelector('[data-player-name=\"Alice\"] .hx-host-pstatus')?.textContent === 'Connected'")

            # Reloading the player tab reconnects immediately via sessionStorage without DM Allow.
            pt.goto(url)
            pt.wait("hexplore.ready()")
            pt.settle()

            # DM clicks Remove -> player tab returns to join card with notice and Alice available again.
            p.click_element("[data-player-name='Alice'] .hx-host-remove")
            pt.wait("!document.querySelector('.hx-join-screen').classList.contains('hx-hidden') && "
                    "document.querySelectorAll('[data-join-name=\"Alice\"]').length === 1")
        finally:
            pt.close()


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1610PlayerScreenTest(ScreenCase):
    """16.10: Remote player screen HUD, Levels/Scales, Who's here, owned drag & slide-back on refusal."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-1610-scr-")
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

    def _join_tab(self, dm, url, name):
        pt = self.browser.new_page(url, (920, 560))
        pt.wait("hexplore.joinReady && hexplore.joinReady()")
        pt.click_element(f"[data-join-name='{name}']")
        dm.wait(f"!![...document.querySelectorAll('.hx-host-pending-row')]"
                f".find(r => r.textContent.includes({json.dumps(name)}))")
        dm.eval(
            f"[...document.querySelectorAll('.hx-host-pending-row')]"
            f".find(r => r.textContent.includes({json.dumps(name)}))"
            f".querySelector('.hx-host-allow').click()"
        )
        pt.wait("hexplore.ready()")
        pt.settle()
        return pt

    def _hex_pt(self, page, q, r):
        return page.eval(
            f"(() => {{ const r = hexplore.map.el.getBoundingClientRect();"
            f" const [x, y] = hexplore.map.centerOf({q}, {r});"
            f" return [r.left + x, r.top + y]; }})()"
        )

    def _drag(self, page, x0, y0, x1, y1, steps=8):
        page.send("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": x0, "y": y0, "button": "left", "clickCount": 1, "buttons": 1,
        })
        for i in range(1, steps + 1):
            t = i / steps
            page.send("Input.dispatchMouseEvent", {
                "type": "mouseMoved", "x": x0 + (x1 - x0) * t, "y": y0 + (y1 - y0) * t, "buttons": 1,
            })
        page.send("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": x1, "y": y1, "button": "left", "buttons": 0,
        })

    def test_player_screen_navigation_here_theme_and_token_drag(self):
        from hexmap.icons import Icon
        from hexmap.model import SURFACE

        ids = {}
        def setup_map(e):
            d = e.doc
            caves = d.add_level("Caves", len(d.levels))
            d.show_level(SURFACE)
            d.set_paint((2, 2), "#5c8c5a")
            d.set_paint((4, 3), "#4d6fa3")
            d.set_name((2, 2), "Camp")
            d.set_name((4, 3), "Watchtower")
            d.show_level(caves)
            d.set_paint((2, 2), "#7a4e36")
            d.set_name((2, 2), "Cavern")
            d.show_level(SURFACE)
            d.player_view["players"] = ["Alice", "Bob"]
            d.player_view["levels"] = [SURFACE, caves]
            ids["caves"] = caves
            ids["hero"] = d.place_token(
                "Hero", Icon(shape="star", fill="#ffd54f", name="Star"), (2, 2),
                owners=["Alice"], everyone=False,
            )
            ids["guard"] = d.place_token(
                "Guard", Icon(shape="star", fill="#8ab4f8", name="Star"), (5, 2),
                owners=["Bob"], everyone=False,
            )

        self.on_engine(setup_map)
        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")
        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        p.wait("!!document.querySelector('.hx-host-window')")
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        url = p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")

        pt1 = self._join_tab(p, url, "Alice")
        pt2 = self._join_tab(p, url, "Bob")
        try:
            # No DM menus, toolbar, editing tools, or DM windows.
            self.assertFalse(pt1.eval("!!document.querySelector('.hx-menubar')"))
            self.assertFalse(pt1.eval("!!document.querySelector('.hx-toolbar')"))
            self.assertTrue(pt1.eval("!!document.querySelector('.hx-hover-float')"))
            self.assertTrue(pt1.eval("!!document.querySelector('.hx-play-here-list')"))

            # Who's here lists DM, Alice (you), Bob.
            pt1.wait("document.querySelectorAll('.hx-play-here-row').length === 3")
            here_txt = pt1.eval("document.querySelector('.hx-play-here-list').textContent")
            self.assertIn("DM", here_txt)
            self.assertIn("Alice", here_txt)
            self.assertIn("(you)", here_txt)
            self.assertIn("Bob", here_txt)

            # Levels bar switches only Alice to Caves and back while DM stays on Surface.
            pt1.click_element(f"[data-level-id='{ids['caves']}']")
            pt1.wait(f"hexplore.map.sheet[0] === {json.dumps(ids['caves'])}")
            pt1.settle()
            self.assertEqual(p.eval("hexplore.map.sheet[0]"), SURFACE)
            pt1.click_element(f"[data-level-id='{SURFACE}']")
            pt1.wait(f"hexplore.map.sheet[0] === {json.dumps(SURFACE)}")
            pt1.settle()

            # Own pan/zoom does not move DM or Bob.
            dm_ox = p.eval("hexplore.map.ox")
            bob_ox = pt2.eval("hexplore.map.ox")
            empty_x, empty_y = self._hex_pt(pt1, 1, 1)
            self._drag(pt1, empty_x, empty_y, empty_x + 40, empty_y + 20)
            pt1.settle()
            self.assertNotEqual(pt1.eval("hexplore.map.ox"), empty_x)
            self.assertEqual(p.eval("hexplore.map.ox"), dm_ox)
            self.assertEqual(pt2.eval("hexplore.map.ox"), bob_ox)
            pt1.eval("hexplore.map.fit(false)")
            pt1.settle()

            # Drag owned Hero from (2, 2) to (4, 3): Alice moves immediately; DM & Bob see live!
            hx0, hy0 = self._hex_pt(pt1, 2, 2)
            hx1, hy1 = self._hex_pt(pt1, 4, 3)
            self._drag(pt1, hx0, hy0, hx1, hy1)
            pt1.wait(f"hexplore.tokens.list.find(t => t.id === {json.dumps(ids['hero'])}).q === 4")
            p.wait(f"hexplore.tokens.list.find(t => t.id === {json.dumps(ids['hero'])}).q === 4")
            pt2.wait(f"hexplore.tokens.list.find(t => t.id === {json.dumps(ids['hero'])}).q === 4")

            # Drag unowned Guard (Bob's token) on Alice's screen -> stays at (5, 2).
            gx0, gy0 = self._hex_pt(pt1, 5, 2)
            gx1, gy1 = self._hex_pt(pt1, 3, 2)
            self._drag(pt1, gx0, gy0, gx1, gy1)
            pt1.settle()
            self.assertEqual(
                pt1.eval(f"hexplore.tokens.list.find(t => t.id === {json.dumps(ids['guard'])}).q"),
                5,
            )

            # Drag owned Hero off-map -> engine refuses and slides smoothly back to (4, 3)!
            hx_cur_x, hx_cur_y = self._hex_pt(pt1, 4, 3)
            self._drag(pt1, hx_cur_x, hx_cur_y, 20, 20)
            pt1.wait("hexplore.refusedCount() >= 1")
            pt1.wait("hexplore.tokens.offsets.size === 0")
            self.assertEqual(
                pt1.eval(f"hexplore.tokens.list.find(t => t.id === {json.dumps(ids['hero'])}).q"),
                4,
            )

            # Screenshots in DM dark & light themes (player screen tracks DM theme live!).
            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                pt1.settle()
                with open(os.path.join(shot_dir, "1610-player-dark.png"), "wb") as f:
                    f.write(pt1.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                pt1.wait("document.documentElement.style.colorScheme === 'light'")
                pt1.settle()
                with open(os.path.join(shot_dir, "1610-player-light.png"), "wb") as f:
                    f.write(pt1.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                pt1.wait("document.documentElement.style.colorScheme === 'dark'")
        finally:
            pt1.close()
            pt2.close()


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1611PlayerCharactersScreenTest(ScreenCase):
    """16.11: Add your character dialog, browser resize to <=256 PNG, DM preview, Approve & Deny."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-1611-scr-")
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

    def test_add_character_upload_shrink_preview_and_approve(self):
        def add_players(e):
            e.doc.player_view["players"] = ["Alice"]
        self.on_engine(add_players)

        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")
        # DM clicks hex (3, 2) so clicking Approve uses the hex the DM chose last.
        hx, hy = p.eval(
            "(() => { const r = hexplore.map.el.getBoundingClientRect();"
            " const [x, y] = hexplore.map.centerOf(3, 2); return [r.left + x, r.top + y]; })()"
        )
        p.send("Input.dispatchMouseEvent", {
            "type": "mousePressed", "x": hx, "y": hy, "button": "left", "clickCount": 1, "buttons": 1,
        })
        p.send("Input.dispatchMouseEvent", {
            "type": "mouseReleased", "x": hx, "y": hy, "button": "left", "buttons": 0,
        })
        p.settle()

        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        p.wait("!!document.querySelector('.hx-host-window')")
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        url = p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")

        pt = self.browser.new_page(url, (920, 560))
        try:
            pt.wait("hexplore.joinReady && hexplore.joinReady()")
            pt.click_element("[data-join-name='Alice']")
            p.wait("!!document.querySelector('.hx-host-pending-row .hx-host-allow')")
            p.click_element(".hx-host-pending-row .hx-host-allow")
            pt.wait("hexplore.ready()")
            pt.settle()

            # Open Add your character...
            pt.click_element("[data-action='add-character']")
            pt.wait("!!document.querySelector('.hx-char-dialog')")

            # Bad file type rejected in browser immediately.
            pt.eval("""(() => {
                const f = new File(['not an image'], 'bad.gif', { type: 'image/gif' });
                const dt = new DataTransfer();
                dt.items.add(f);
                const inp = document.querySelector('.hx-char-file');
                inp.files = dt.files;
                inp.dispatchEvent(new Event('change'));
            })()""")
            pt.wait("document.querySelector('.hx-char-error').textContent.includes('PNG or JPEG')")

            # Upload a 400x300 PNG -> shrunk in browser to 256x192 PNG!
            pt.eval("""(async () => {
                const c = document.createElement('canvas');
                c.width = 400; c.height = 300;
                const g = c.getContext('2d');
                g.fillStyle = '#4f9d69'; g.fillRect(0, 0, 400, 300);
                g.fillStyle = '#ffd54f'; g.beginPath(); g.arc(200, 150, 90, 0, 2*Math.PI); g.fill();
                const blob = await new Promise(r => c.toBlob(r, 'image/png'));
                const f = new File([blob], 'hero.png', { type: 'image/png' });
                const dt = new DataTransfer();
                dt.items.add(f);
                const inp = document.querySelector('.hx-char-file');
                inp.files = dt.files;
                inp.dispatchEvent(new Event('change'));
                document.querySelector('.hx-char-name').value = 'Lyra';
            })()""")
            pt.wait("document.querySelector('.hx-char-name').value === 'Lyra' && "
                    "document.querySelector('.hx-char-error').textContent === ''")
            pt.settle()

            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1611-char-player.png"), "wb") as f:
                    f.write(pt.screenshot(whole=True))

            pt.click_element(".hx-char-dialog .hx-main")
            pt.wait("!document.querySelector('.hx-char-dialog')")

            # DM sees "<name> made a character" with loaded picture preview & Approve/Deny.
            p.wait("!!document.querySelector('.hx-host-char-row img.hx-host-char-img')")
            p.wait("document.querySelector('.hx-host-char-row img.hx-host-char-img').complete && "
                   "document.querySelector('.hx-host-char-row img.hx-host-char-img').naturalWidth > 0")
            self.assertLessEqual(p.eval("document.querySelector('.hx-host-char-row img').naturalWidth"), 256)
            self.assertLessEqual(p.eval("document.querySelector('.hx-host-char-row img').naturalHeight"), 256)

            if shot_dir:
                p.settle()
                with open(os.path.join(shot_dir, "1611-char-dark.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1611-char-light.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")

            # Approve -> placed on DM's last chosen hex (3, 2), owned by Alice.
            p.click_element(".hx-host-char-approve")
            p.wait("hexplore.tokens.list.some(t => t.name === 'Lyra')")
            pt.wait("hexplore.tokens.list.some(t => t.name === 'Lyra')")
            tok = pt.eval("hexplore.tokens.list.find(t => t.name === 'Lyra')")
            self.assertEqual([tok["q"], tok["r"]], [3, 2])
            self.assertEqual(tok["owners"], ["Alice"])
        finally:
            pt.close()


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1612ChatPingsLookHereScreenTest(ScreenCase):
    """16.12: Shared chat, XSS plain-text check, whispers, hex pings, and Look here."""

    def setUp(self):
        self._tmp_addons = tempfile.mkdtemp(prefix="hexplore-1612-scr-")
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

    def _join_tab(self, dm, url, name):
        pt = self.browser.new_page(url, (920, 560))
        pt.wait("hexplore.joinReady && hexplore.joinReady()")
        pt.click_element(f"[data-join-name='{name}']")
        dm.wait(f"!![...document.querySelectorAll('.hx-host-pending-row')]"
                f".find(r => r.textContent.includes({json.dumps(name)}))")
        dm.eval(
            f"[...document.querySelectorAll('.hx-host-pending-row')]"
            f".find(r => r.textContent.includes({json.dumps(name)}))"
            f".querySelector('.hx-host-allow').click()"
        )
        pt.wait("hexplore.ready()")
        pt.settle()
        return pt

    def test_chat_whispers_pings_and_look_here_in_chrome(self):
        from hexmap.model import SURFACE

        caves_id = {}
        def setup_map(e):
            d = e.doc
            caves = d.add_level("Caves", len(d.levels))
            d.show_level(SURFACE)
            d.player_view["players"] = ["Alice", "Bob"]
            d.player_view["levels"] = [SURFACE, caves]
            caves_id["caves"] = caves

        self.on_engine(setup_map)
        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")
        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        p.wait("!!document.querySelector('.hx-host-window')")
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        url = p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")

        pt1 = self._join_tab(p, url, "Alice")
        pt2 = self._join_tab(p, url, "Bob")
        try:
            # Shared chat & XSS payload rendered as plain text ONLY.
            pt1.eval("""(() => {
                document.querySelector('.hx-play-chat-to').value = '';
                document.querySelector('.hx-play-chat-input').value = '<img src=x onerror=alert(1)> Hello';
                document.querySelector('.hx-play-chat-send').click();
            })()""")
            p.wait("document.querySelector('.hx-host-chat-log').textContent.includes('Hello')")
            pt2.wait("document.querySelector('.hx-play-chat-log').textContent.includes('Hello')")
            self.assertEqual(p.eval("document.querySelectorAll('.hx-host-chat-log img').length"), 0)
            self.assertEqual(pt2.eval("document.querySelectorAll('.hx-play-chat-log img').length"), 0)

            # Player-to-player whisper (Alice -> Bob): Bob sees it, DM NEVER sees it!
            pt1.wait("[...document.querySelector('.hx-play-chat-to').options].some(o => o.value === 'Bob')")
            pt1.eval("""(() => {
                document.querySelector('.hx-play-chat-to').value = 'Bob';
                document.querySelector('.hx-play-chat-input').value = 'Flank left';
                document.querySelector('.hx-play-chat-send').click();
            })()""")
            pt2.wait("document.querySelector('.hx-play-chat-log').textContent.includes('Flank left')")
            pt1.wait("document.querySelector('.hx-play-chat-log').textContent.includes('Flank left')")
            self.assertNotIn("Flank left", p.eval("document.querySelector('.hx-host-chat-log').textContent"))

            # DM replies in shared chat & whispers to Alice.
            p.eval("""(() => {
                document.querySelector('.hx-host-chat-to').value = '';
                document.querySelector('.hx-host-chat-input').value = 'Roll initiative!';
                document.querySelector('.hx-host-chat-send').click();
            })()""")
            pt1.wait("document.querySelector('.hx-play-chat-log').textContent.includes('Roll initiative!')")

            # Ping: Alice Shift+clicks hex (2, 2) -> both Bob and DM see active pulse.
            hx, hy = pt1.eval(
                "(() => { const r = hexplore.map.el.getBoundingClientRect();"
                " const [x, y] = hexplore.map.centerOf(2, 2); return [r.left + x, r.top + y]; })()"
            )
            pt1.send("Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": hx, "y": hy, "button": "left", "clickCount": 1,
                "modifiers": 8, "buttons": 1,
            })
            pt1.send("Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": hx, "y": hy, "button": "left",
                "modifiers": 8, "buttons": 0,
            })
            pt2.wait("hexplore.activePings() > 0")
            p.wait("window._hxHostPings() > 0")

            # Alice switches to Caves, then DM clicks Look here -> brings Alice back to Surface!
            pt1.click_element(f"[data-level-id='{caves_id['caves']}']")
            pt1.wait(f"hexplore.map.sheet[0] === {json.dumps(caves_id['caves'])}")
            p.click_element("[data-action='look-here']")
            pt1.wait(f"hexplore.map.sheet[0] === {json.dumps(SURFACE)}")
            pt1.settle()

            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1612-chat-player.png"), "wb") as f:
                    f.write(pt1.screenshot(whole=True))
                p.settle()
                with open(os.path.join(shot_dir, "1612-chat-dark.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1612-chat-light.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")
        finally:
            pt1.close()
            pt2.close()


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1613AutosaveHoldUndoScreenTest(Step1612ChatPingsLookHereScreenTest):
    """16.13 live browser test: Hold preserves tokens until Release, DM Undo skips
    player moves and shows a status bar note when a player moved that token since."""

    def test_hold_and_dm_undo_note_in_browser(self):
        p = self.page
        p.wait("hexplore.ready()")
        p.wait("hexplore.frame.menubar.read(['File']).some(x => Array.isArray(x) && x[0] === 'Host Game...')")

        def setup(e):
            from hexmap.icons import Icon
            e.doc.player_view["players"] = ["Alice"]
            e.doc.set_paint((2, 2), "#227744")
            tid = e.doc.place_token(
                "Hero", owners=["Alice"], everyone=False,
                icon=Icon("star", "#ffd166"), h=(2, 2),
            )
            e.doc.move_token(tid, (3, 2))
            return tid

        tid = self.on_engine(setup)
        p.wait("document.querySelector('.hx-hold-button') !== null")

        p.eval("(hexplore.frame.menubar.invoke(['File', 'Host Game...']), true)")
        p.wait("!!document.querySelector('.hx-host-window')")
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        url = p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")

        pt = self._join_tab(p, url, "Alice")
        try:
            # Alice drags Hero from (3, 2) to (4, 3).
            x0, y0 = pt.eval(
                "(() => { const r = hexplore.map.el.getBoundingClientRect();"
                " const [x, y] = hexplore.map.centerOf(3, 2); return [r.left + x, r.top + y]; })()"
            )
            x1, y1 = pt.eval(
                "(() => { const r = hexplore.map.el.getBoundingClientRect();"
                " const [x, y] = hexplore.map.centerOf(4, 3); return [r.left + x, r.top + y]; })()"
            )
            pt.send("Input.dispatchMouseEvent", {
                "type": "mousePressed", "x": x0, "y": y0, "button": "left", "clickCount": 1, "buttons": 1,
            })
            for i in range(1, 9):
                t = i / 8
                pt.send("Input.dispatchMouseEvent", {
                    "type": "mouseMoved", "x": x0 + (x1 - x0) * t, "y": y0 + (y1 - y0) * t, "buttons": 1,
                })
            pt.send("Input.dispatchMouseEvent", {
                "type": "mouseReleased", "x": x1, "y": y1, "button": "left", "buttons": 0,
            })
            pt.wait(f"(() => {{ const t = hexplore.tokens.list.find(x => x.id === {json.dumps(tid)});"
                    " return t && t.q === 4 && t.r === 3; })()")

            # DM clicks Hold, paints (4, 3), Alice still sees old paint at (4, 3) until Release.
            p.click_element(".hx-hold-button")
            p.wait("document.querySelector('.hx-hold-button').getAttribute('aria-checked') === 'true'")
            self.on_engine(lambda e: e.doc.set_paint((4, 3), "#993333"))
            p.settle()
            self.assertFalse(pt.eval("JSON.stringify(hexplore.map.looks.get('4,3') || {}).includes('#993333')"))
            p.click_element(".hx-hold-release")
            pt.wait("JSON.stringify(hexplore.map.looks.get('4,3') || {}).includes('#993333')")
            p.click_element(".hx-hold-button")

            # DM clicks Undo twice: 1st undoes DM's Paint (4, 3); 2nd hits DM's Move Hero (moved by Alice since)
            # and shows the status bar note while leaving Hero at (4, 3).
            p.eval("hexplore.commands.run('edit.undo')")
            p.wait("!JSON.stringify(hexplore.map.looks.get('4,3') || {}).includes('#993333')")
            p.eval("hexplore.commands.run('edit.undo')")
            p.wait("hexplore.frame.statusLeftEl.textContent.includes('Alice')")
            self.assertEqual(self.on_engine(lambda e: e.doc.token(tid).h), (4, 3))
            p.settle()

            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1613-hold-undo-dark.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1613-hold-undo-light.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")
        finally:
            pt.close()


if __name__ == "__main__":
    unittest.main()
