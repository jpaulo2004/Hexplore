"""Browser screen tests for Stage 16 Online Play UI (16.06–16.15)."""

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
        p.wait("!!document.querySelector('.hx-host-window') && "
               "document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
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
            p.wait("document.querySelector('.hx-host-stop').textContent === 'Start Hosting'")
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
            "HEXPLORE_CLOUDFLARED_BIN",
        )}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._tmp_addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        os.environ.pop("HEXPLORE_CLOUDFLARED_BIN", None)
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
        os.environ["HEXPLORE_CLOUDFLARED_BIN"] = fake_cfd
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
        p.wait("document.querySelector('.hx-host-stop').textContent === 'Start Hosting'")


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
        p.wait("!!document.querySelector('.hx-host-window') && "
               "document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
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


if __name__ == "__main__":
    unittest.main()
