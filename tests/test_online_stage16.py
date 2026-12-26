"""Engine and packaging tests for Stage 16's optional Online Play module (16.06–16.15)."""

import hashlib
import io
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


if __name__ == "__main__":
    unittest.main()
