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
        self.assertIn("bytes", text)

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


if __name__ == "__main__":
    unittest.main()
