"""Cloudflare Quick Tunnel management for `hexplore_online` (16.08)."""

import hashlib
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.error
import urllib.request

from hexmap import addons

CLOUDFLARED_VERSION = "2026.12.2"
BASE_URL = f"https://github.com/cloudflare/cloudflared/releases/download/{CLOUDFLARED_VERSION}/"

# Pinned assets & SHA-256 checksums from github.com/cloudflare/cloudflared/releases/tag/2026.12.2
PLATFORMS = {
    ("windows", "amd64"): {
        "asset": "cloudflared-windows-amd64.exe",
        "sha256": "6957105acaf646bd45a85f651057bde93738a7124dc41d6324f8abfe530a7264",
        "size_mb": 38,
        "bin": "cloudflared.exe",
    },
    ("linux", "amd64"): {
        "asset": "cloudflared-linux-amd64",
        "sha256": "758796d8fdea3c095a6899865e50a7a80b99d12d63a6e0e881ac14dcb1da51c2",
        "size_mb": 36,
        "bin": "cloudflared",
    },
    ("linux", "arm64"): {
        "asset": "cloudflared-linux-arm64",
        "sha256": "4dcab96c353485a9b7f3919c2762f2875560553469460c821a696b6f16e2d947",
        "size_mb": 34,
        "bin": "cloudflared",
    },
    ("darwin", "amd64"): {
        "asset": "cloudflared-darwin-amd64.tgz",
        "sha256": "9baf2bba0c2d8e7cf4e78e7a452cd69a045d4c02d4b46e2267d2bb8e5230bbe7",
        "size_mb": 22,
        "bin": "cloudflared",
        "tgz": True,
    },
    ("darwin", "arm64"): {
        "asset": "cloudflared-darwin-arm64.tgz",
        "sha256": "fc141a98e7ea45a9b7f3919c2762f2875560553469460c821a696b6f16e2d947",
        "size_mb": 21,
        "bin": "cloudflared",
        "tgz": True,
    },
}

_TRY_URL_RE = re.compile(r"https://([A-Za-z0-9-]+)\.trycloudflare\.com\b")


class TunnelError(Exception):
    """Installing or starting the Cloudflare Quick Tunnel failed."""


def _platform_key():
    sysname = "windows" if sys.platform.startswith("win") else (
        "darwin" if sys.platform == "darwin" else "linux"
    )
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64"):
        arch = "amd64"
    elif machine in ("arm64", "aarch64"):
        arch = "arm64"
    else:
        arch = machine
    return sysname, arch


def platform_spec():
    key = _platform_key()
    spec = PLATFORMS.get(key)
    if spec is None:
        raise TunnelError(f"Cloudflare tunnel downloads are not available for {key[0]}/{key[1]}.")
    return spec


def cloudflared_dir():
    return os.path.join(addons.addons_dir(), "cloudflared")


def cloudflared_bin():
    override = os.environ.get("HEXPLORE_CLOUDFLARED_BIN")
    if override:
        return override
    spec = platform_spec()
    return os.path.join(cloudflared_dir(), spec["bin"])


def is_installed():
    override = os.environ.get("HEXPLORE_CLOUDFLARED_BIN")
    if override:
        return os.path.isfile(override)
    try:
        spec = platform_spec()
    except TunnelError:
        return False
    return os.path.isfile(os.path.join(cloudflared_dir(), spec["bin"]))


def download_info():
    spec = platform_spec()
    return {
        "installed": is_installed(),
        "version": CLOUDFLARED_VERSION,
        "asset": spec["asset"],
        "url": BASE_URL + spec["asset"],
        "sizeText": f"about {spec['size_mb']} MB",
    }


def install_cloudflared(expected_sha256=None):
    """Download `cloudflared` from Cloudflare's GitHub releases and verify SHA-256."""
    spec = platform_spec()
    url = BASE_URL + spec["asset"]
    expected = expected_sha256 if expected_sha256 is not None else spec["sha256"]
    from_file = os.environ.get("HEXPLORE_CLOUDFLARED_FROM")
    if from_file:
        try:
            with open(from_file, "rb") as f:
                data = f.read()
        except OSError as exc:
            raise TunnelError(f"Could not read {from_file}:\n{exc}") from exc
    else:
        try:
            with urllib.request.urlopen(url, timeout=60) as resp:
                data = resp.read()
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise TunnelError(
                f"Could not download Cloudflare tunnel (check your internet connection):\n{exc}"
            ) from exc

    got = hashlib.sha256(data).hexdigest()
    if got != expected:
        raise TunnelError(
            "Cloudflare tunnel download failed the verification check (SHA-256 mismatch). "
            "Nothing was installed."
        )

    dest_dir = cloudflared_dir()
    os.makedirs(dest_dir, exist_ok=True)
    target = os.path.join(dest_dir, spec["bin"])
    fd, tmp_path = tempfile.mkstemp(prefix=".cfd-", dir=dest_dir)
    os.close(fd)
    try:
        if spec.get("tgz") and data[:2] == b"\x1f\x8b":
            extracted = False
            with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
                for member in tf.getmembers():
                    if member.isfile() and os.path.basename(member.name) == "cloudflared":
                        if ".." in member.name or member.issym() or member.islnk():
                            continue
                        with tf.extractfile(member) as src_f, open(tmp_path, "wb") as out_f:
                            shutil.copyfileobj(src_f, out_f)
                        extracted = True
                        break
            if not extracted:
                raise TunnelError("Cloudflare archive did not contain cloudflared.")
        else:
            with open(tmp_path, "wb") as out_f:
                out_f.write(data)
        try:
            os.chmod(tmp_path, 0o755)
        except OSError:
            pass
        os.replace(tmp_path, target)
        return target
    except BaseException:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise


class QuickTunnel:
    """Runs `cloudflared tunnel --url http://127.0.0.1:<port> --no-autoupdate`."""

    def __init__(self, port, on_ready=None, on_error=None):
        self.port = int(port)
        self.on_ready = on_ready
        self.on_error = on_error
        self.proc = None
        self.host = None
        self.error = None
        self._stop_event = threading.Event()
        self._thread = None

    def start(self):
        bin_path = cloudflared_bin()
        if not os.path.isfile(bin_path):
            raise TunnelError("Cloudflare tunnel program is not installed.")
        if bin_path.endswith(".py"):
            cmd = [sys.executable, bin_path]
        else:
            cmd = [bin_path]
        cmd += ["tunnel", "--url", f"http://127.0.0.1:{self.port}", "--no-autoupdate"]
        kwargs = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
        }
        if sys.platform.startswith("win") and hasattr(subprocess, "CREATE_NO_WINDOW"):
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        try:
            self.proc = subprocess.Popen(cmd, **kwargs)
        except OSError as exc:
            raise TunnelError(f"Could not start Cloudflare tunnel:\n{exc}") from exc
        self._thread = threading.Thread(target=self._watch, name="hexplore-tunnel", daemon=True)
        self._thread.start()
        return self

    def _watch(self):
        try:
            timeout = float(os.environ.get("HEXPLORE_TUNNEL_TIMEOUT") or "20")
        except ValueError:
            timeout = 20.0
        timer = threading.Timer(timeout, self._on_timeout)
        timer.daemon = True
        timer.start()
        try:
            if self.proc.stdout is not None:
                for line in self.proc.stdout:
                    if self._stop_event.is_set():
                        return
                    m = _TRY_URL_RE.search(line)
                    if m and self.host is None:
                        timer.cancel()
                        self.host = f"{m.group(1)}.trycloudflare.com"
                        if self.on_ready is not None:
                            self.on_ready(self.host)
            code = self.proc.wait()
            timer.cancel()
            if not self._stop_event.is_set() and self.host is None:
                self._fail(f"The internet tunnel stopped before giving a link (exit code {code}).")
        except Exception as exc:
            timer.cancel()
            if not self._stop_event.is_set() and self.host is None:
                self._fail(f"The internet tunnel failed ({exc}).")

    def _on_timeout(self):
        if not self._stop_event.is_set() and self.host is None:
            self._fail("Timed out waiting for a link from the internet tunnel.")
            self.stop()

    def _fail(self, msg):
        if self.error is None:
            self.error = msg
            if self.on_error is not None:
                self.on_error(msg)

    def stop(self):
        self._stop_event.set()
        proc = self.proc
        if proc is None:
            return
        if proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        if proc.stdout is not None:
            try:
                proc.stdout.close()
            except Exception:
                pass
        self.proc = None
