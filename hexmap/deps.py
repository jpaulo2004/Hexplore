"""Pillow detection and one-click install. No tkinter here.

The install runs `sys.executable -m pip install pillow` in a background
thread. The thread only collects output; the UI polls the job from the main
thread, because only the main thread may touch tkinter.
"""

import collections
import importlib
import importlib.util
import os
import site
import subprocess
import sys
import threading

INSTALL_COMMAND = (sys.executable, "-m", "pip", "install", "pillow")


def pillow_available():
    importlib.invalidate_caches()
    return importlib.util.find_spec("PIL") is not None


def pillow_version():
    try:
        import PIL
    except ImportError:
        return None
    return getattr(PIL, "__version__", "unknown version")


def refresh_import_paths():
    """Make a package that was installed while the app runs importable, without a restart.

    pip falls back to the per-user site-packages folder when the main one is not
    writable. If that folder did not exist when Python started, it is not on
    sys.path yet, so add it.
    """
    importlib.invalidate_caches()
    try:
        user_site = site.getusersitepackages()
    except AttributeError:  # some embedded Pythons have no user site
        user_site = None
    if user_site and os.path.isdir(user_site) and user_site not in sys.path:
        site.addsitedir(user_site)
    importlib.invalidate_caches()


def manual_command():
    if sys.platform.startswith("win"):
        return "py -m pip install pillow"
    return f"{os.path.basename(sys.executable) or 'python3'} -m pip install pillow"


class InstallJob:
    """A pip install running in a background thread."""

    def __init__(self, command=INSTALL_COMMAND):
        self.command = list(command)
        self.done = False
        self.returncode = None
        self.error = None
        self.cancelled = False
        self._lines = collections.deque(maxlen=300)
        self._lock = threading.Lock()
        self._proc = None
        self._thread = threading.Thread(target=self._run, name="pip-install", daemon=True)

    def start(self):
        self._thread.start()

    def _run(self):
        try:
            kwargs = {}
            if sys.platform.startswith("win"):
                kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW: no console flash
            env = dict(os.environ, PYTHONIOENCODING="utf-8", PIP_NO_INPUT="1")
            self._proc = subprocess.Popen(
                self.command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, env=env, text=True, encoding="utf-8",
                errors="replace", **kwargs)
            if self.cancelled:   # cancelled before there was a process to stop
                self._proc.terminate()
            with self._proc.stdout:
                for line in self._proc.stdout:
                    line = line.rstrip()
                    if line:
                        with self._lock:
                            self._lines.append(line)
            self.returncode = self._proc.wait()
        except OSError as exc:
            self.error = str(exc)
        finally:
            self.done = True

    def lines(self):
        with self._lock:
            return list(self._lines)

    def last_line(self):
        with self._lock:
            return self._lines[-1] if self._lines else ""

    def cancel(self):
        self.cancelled = True
        proc = self._proc
        if proc is not None and proc.poll() is None:
            proc.terminate()

    @property
    def succeeded(self):
        return self.done and not self.cancelled and self.error is None and self.returncode == 0

    def summary(self, max_lines=5):
        """A short explanation of a failed install."""
        if self.error:
            return self.error
        lines = self.lines()
        errors = [ln for ln in lines if "error" in ln.lower()]
        picked = (errors or lines)[-max_lines:]
        if not picked:
            return f"pip exited with code {self.returncode}."
        return "\n".join(picked)
