"""Optional add-on discovery and Online Play installer (16.06).

Nothing inside `hexmap/` ever imports `hexplore_online` directly. If
`addons/hexplore_online/` exists at start, Hexplore loads it from here and lets
it register menus, requests, static files, and lifecycle hooks through AddonAPI.
"""

import hashlib
import importlib
import io
import os
import shutil
import stat
import sys
import tempfile
import traceback
import urllib.error
import urllib.request
import zipfile
import zlib

from .settings import PROJECT_ROOT

# The module is a few dozen small files: anything far past that is not it.
MAX_DOWNLOAD = 5 * 1024 * 1024
MAX_UNPACKED = 20 * 1024 * 1024
MAX_FILES = 500

ONLINE_URL = "https://raw.githubusercontent.com/jpaulo2004/Hexplore/online-v1/dist/hexplore-online.zip"
ONLINE_SHA256 = "5bf372781a1198d17b4af825ee03cb6b04f0acab9b295476698baaac79d75b71"
ONLINE_SIZE = 149892


class OnlineInstallError(Exception):
    """Installing or verifying the Online Play add-on failed."""


def addons_dir():
    return os.environ.get("HEXPLORE_ADDONS_DIR") or os.path.join(PROJECT_ROOT, "addons")


def online_dir():
    return os.path.join(addons_dir(), "hexplore_online")


def is_installed():
    d = online_dir()
    return os.path.isfile(os.path.join(d, "__init__.py"))


def format_size(size):
    if size <= 0:
        return "unknown size"
    if size < 1024:
        return f"{size} bytes"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def install_info():
    src = os.environ.get("HEXPLORE_ONLINE_FROM")
    size = ONLINE_SIZE
    if src and os.path.isfile(src):
        try:
            size = os.path.getsize(src)
        except OSError:
            pass
    return {
        "installed": is_installed(),
        "url": ONLINE_URL,
        "size": size,
        "sizeText": format_size(size),
    }


def _safe_zip_members(zf, target_root):
    root_real = os.path.realpath(target_root)
    members = []
    if len(zf.infolist()) > MAX_FILES or sum(i.file_size for i in zf.infolist()) > MAX_UNPACKED:
        raise OnlineInstallError("The zip is far larger than Online Play and was refused.")
    for info in zf.infolist():
        name = info.filename
        if stat.S_ISLNK(info.external_attr >> 16):
            raise OnlineInstallError("The zip contains an unsupported file entry and was refused.")
        if not name or "\\" in name or name.startswith("/") or ":" in name:
            raise OnlineInstallError("The zip contains an invalid entry name and was refused.")
        raw_parts = [p for p in name.split("/") if p != ""]
        if any(p in (".", "..") for p in raw_parts):
            raise OnlineInstallError(
                "The zip contains an entry outside addons/hexplore_online and was refused."
            )
        if name.endswith("/"):
            dest = os.path.realpath(os.path.join(root_real, *raw_parts))
            if dest != root_real and not dest.startswith(root_real + os.sep):
                raise OnlineInstallError(
                    "The zip contains an entry outside addons/hexplore_online and was refused."
                )
            continue
        if not raw_parts:
            raise OnlineInstallError("The zip contains an invalid empty filename and was refused.")
        dest = os.path.realpath(os.path.join(root_real, *raw_parts))
        if not dest.startswith(root_real + os.sep):
            raise OnlineInstallError(
                "The zip contains an entry outside addons/hexplore_online and was refused."
            )
        members.append((info, raw_parts))
    return members


def install_from_bytes(data, expected_sha256=None):
    expected = expected_sha256 if expected_sha256 is not None else ONLINE_SHA256
    if not expected:
        raise OnlineInstallError("No expected SHA-256 checksum is configured for Online Play.")
    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise OnlineInstallError(
            "Verification failed: the downloaded file checksum does not match. Nothing was changed."
        )
    base = addons_dir()
    os.makedirs(base, exist_ok=True)
    target = online_dir()
    stage = tempfile.mkdtemp(prefix=".online-stage-", dir=base)
    backup = None
    try:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                members = _safe_zip_members(zf, stage)
                for info, parts in members:
                    dest = os.path.join(stage, *parts)
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    with zf.open(info, "r") as src_f, open(dest, "wb") as out_f:
                        shutil.copyfileobj(src_f, out_f)
        except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, NotImplementedError) as exc:
            raise OnlineInstallError(f"The downloaded file is not a valid zip archive ({exc}).")
        if not os.path.isfile(os.path.join(stage, "__init__.py")):
            raise OnlineInstallError("The archive does not contain Online Play (__init__.py missing).")
        if os.path.exists(target):
            backup = target + ".old-" + os.path.basename(stage)
            os.replace(target, backup)
        os.replace(stage, target)
        if backup and os.path.exists(backup):
            shutil.rmtree(backup, ignore_errors=True)
        return True
    except BaseException:
        if backup and not os.path.exists(target) and os.path.exists(backup):
            try:
                os.replace(backup, target)
            except OSError:
                pass
        if os.path.exists(stage):
            shutil.rmtree(stage, ignore_errors=True)
        raise


def install_online():
    src = os.environ.get("HEXPLORE_ONLINE_FROM")
    if src:
        try:
            with open(src, "rb") as f:
                data = f.read()
        except OSError as exc:
            raise OnlineInstallError(f"Could not read {src}:\n{exc}") from exc
    else:
        try:
            with urllib.request.urlopen(ONLINE_URL, timeout=20) as resp:
                data = resp.read(MAX_DOWNLOAD + 1)
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise OnlineInstallError(
                f"Could not download Online Play (check your internet connection):\n{exc}"
            ) from exc
    return install_from_bytes(data)


def remove_online():
    target = online_dir()
    if os.path.exists(target):
        shutil.rmtree(target)
    return True


class AddonAPI:
    """Small surface handed to `hexplore_online.register(api)` at startup."""

    def __init__(self, engine, name, folder):
        self.engine = engine
        self.name = name
        self.folder = folder
        self.screen_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "screen")
        self.icon_dir = os.path.join(PROJECT_ROOT, "assets", "ui-icons")

    def add_op(self, op, fn, player=False):
        self.engine.addon_ops[op] = fn
        if player:
            self.engine.addon_player_ops.add(op)

    def add_menu(self, menu, label, op=None, after=None, arg=None):
        self.engine.addon_menus.append({
            "menu": menu,
            "label": label,
            "op": op,
            "after": after,
            "arg": arg,
        })

    def add_static_dir(self, subfolder="screen"):
        path = os.path.join(self.folder, subfolder)
        if os.path.isdir(path):
            self.engine.addon_static[self.name] = path

    def add_dm_script(self, rel_path):
        clean = rel_path.lstrip("/")
        url = f"addon/{self.name}/{clean}"
        if url not in self.engine.addon_scripts:
            self.engine.addon_scripts.append(url)

    def on(self, event, fn):
        self.engine.addon_hooks.setdefault(event, []).append(fn)


def load_addons(engine):
    """Load `addons/hexplore_online/` if present; returns True if loaded."""
    if not is_installed():
        return False
    base = os.path.abspath(addons_dir())
    if base in sys.path:
        sys.path.remove(base)
    sys.path.insert(0, base)
    # Reload cleanly if sys.modules points to a different addons directory (e.g. across tests).
    expected_init = os.path.realpath(os.path.join(online_dir(), "__init__.py"))
    existing = sys.modules.get("hexplore_online")
    if existing is not None:
        mod_file = getattr(existing, "__file__", "") or ""
        if os.path.realpath(mod_file) != expected_init:
            for k in list(sys.modules):
                if k == "hexplore_online" or k.startswith("hexplore_online."):
                    sys.modules.pop(k, None)
    importlib.invalidate_caches()
    try:
        mod = importlib.import_module("hexplore_online")
        reg = getattr(mod, "register", None)
        if callable(reg):
            reg(AddonAPI(engine, "hexplore_online", online_dir()))
    except Exception:   # a damaged add-on never keeps Hexplore from opening
        traceback.print_exc()
        engine.addon_ops.clear()
        engine.addon_player_ops.clear()
        engine.addon_menus.clear()
        engine.addon_scripts.clear()
        engine.addon_static.clear()
        engine.addon_hooks.clear()
        engine.notices.append(("Online Play", "Online Play couldn't start. Remove it and install "
                                              "it again in the Help menu."))
        return False
    return True
