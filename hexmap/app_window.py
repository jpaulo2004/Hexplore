"""Opening the new screen in an app window (12.02): a window of its own, with no tabs,
address bar or browser menus. No tkinter here.

What opens it (`claude/online-play-notes.md` open question 13, the developer's call):
- Windows: Microsoft Edge, which every Windows 11 has (it carries the WebView2 engine),
  as an app window (--app); Google Chrome if Edge is missing; otherwise the default
  browser, in a tab.
- macOS and Linux: an app window of Google Chrome, Microsoft Edge or Chromium where one
  is installed; otherwise the default browser, in a tab.

Edge and Chrome are started as a browser of their own, with a profile kept for Hexplore
(not in user_data: it is only the browser's cache), so the window is not mixed with the
person's own browsing, opens at the size Hexplore remembers (`screen_window_size`,
`screen_window_zoomed`, the new screen's own settings keys) and fetches nothing from the
internet.
"""

import os
import shutil
import subprocess
import sys
import webbrowser

DEFAULT_SIZE = (1440, 860)   # the old screen's starting size (app._setup_window)
MIN_SIZE = (400, 300)

# Turned off so the window is a quiet app: nothing fetched or offered, no swipe back or
# pinch zoom, no translation bar.
QUIET_FLAGS = (
    "--no-first-run", "--no-default-browser-check", "--disable-extensions",
    "--disable-sync", "--disable-background-networking", "--disable-component-update",
    "--disable-default-apps", "--disable-domain-reliability", "--disable-breakpad",
    "--disable-features=Translate,TranslateUI,MediaRouter,OptimizationHints,"
    "AutofillServerCommunication",
    "--overscroll-history-navigation=0", "--disable-pinch", "--hide-crash-restore-bubble",
    "--disable-session-crashed-bubble", "--password-store=basic",
    "--metrics-recording-only", "--no-pings",
    # A pop-out that is a separate window (14.11) opens one, also when the screen puts
    # it back at start-up, before anything is clicked.
    "--disable-popup-blocking",
)


def profile_dir(name="Screen"):
    """Where the window's browser keeps its profile: the system's place for an app's
    local data, not the portable user_data folder."""
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local")
        return os.path.join(base, "Hexplore", name)
    if sys.platform == "darwin":
        return os.path.expanduser(f"~/Library/Application Support/Hexplore/{name}")
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return os.path.join(base, "hexplore", name.lower())


def second_monitor_bounds():
    """Work area (x, y, width, height) of a non-primary monitor on Windows, or None."""
    if not sys.platform.startswith("win"):
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT),
                        ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]

        found = []
        proc_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                                       ctypes.POINTER(RECT), wintypes.LPARAM)

        def callback(hmon, _hdc, _rect, _lparam):
            info = MONITORINFO()
            info.cbSize = ctypes.sizeof(MONITORINFO)
            if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
                r = info.rcWork
                found.append((bool(info.dwFlags & 1),
                              (r.left, r.top, max(MIN_SIZE[0], r.right - r.left),
                               max(MIN_SIZE[1], r.bottom - r.top))))
            return True

        ctypes.windll.user32.EnumDisplayMonitors(0, 0, proc_type(callback), 0)
        for primary, bounds in found:
            if not primary:
                return bounds
    except Exception:
        return None
    return None


def _windows_candidates():
    names = (("Microsoft", "Edge", "msedge.exe"), ("Google", "Chrome", "chrome.exe"))
    roots = [os.environ.get(k) for k in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
    out = []
    for vendor, product, exe in names:
        found = _registry_app_path(exe)
        if found:
            out.append(found)
        for root in roots:
            if root:
                out.append(os.path.join(root, vendor, product, "Application", exe))
    return out


def _registry_app_path(exe):
    """A browser's path from Windows' App Paths, or None."""
    try:
        import winreg
    except ImportError:
        return None
    key = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe}"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, key) as k:
                return winreg.QueryValue(k, None)
        except OSError:
            continue
    return None


def _mac_candidates():
    apps = ("Google Chrome", "Microsoft Edge", "Chromium")
    out = []
    for base in ("/Applications", os.path.expanduser("~/Applications")):
        out += [os.path.join(base, f"{a}.app", "Contents", "MacOS", a) for a in apps]
    return out


LINUX_NAMES = ("google-chrome", "google-chrome-stable", "microsoft-edge",
               "microsoft-edge-stable", "chromium", "chromium-browser")


def find_browser(platform=None, which=shutil.which, exists=os.path.isfile):
    """The path of a browser that can open an app window, or None (then the default
    browser opens a tab)."""
    platform = platform or sys.platform
    if platform.startswith("win"):
        candidates = _windows_candidates()
    elif platform == "darwin":
        candidates = _mac_candidates()
    else:
        candidates = [p for p in (which(n) for n in LINUX_NAMES) if p]
    return next((p for p in candidates if p and exists(p)), None)


def window_size(settings):
    """(width, height, maximized) from the settings, or the defaults."""
    size = settings.get("screen_window_size")
    if (isinstance(size, list) and len(size) == 2
            and all(isinstance(v, int) and v > 0 for v in size)):
        w, h = max(MIN_SIZE[0], size[0]), max(MIN_SIZE[1], size[1])
    else:
        w, h = DEFAULT_SIZE
    return w, h, bool(settings.get("screen_window_zoomed"))


def command(browser, url, settings, profile=None, extra=(), bounds=None):
    """The command line that opens the app window."""
    if bounds is not None:
        x, y, w, h = bounds
        args = [browser, f"--app={url}", f"--user-data-dir={profile or profile_dir()}",
                f"--window-position={x},{y}", f"--window-size={w},{h}", *QUIET_FLAGS, *extra]
        return args
    w, h, zoomed = window_size(settings)
    args = [browser, f"--app={url}", f"--user-data-dir={profile or profile_dir()}",
            f"--window-size={w},{h}", *QUIET_FLAGS, *extra]
    if zoomed:
        args.append("--start-maximized")
    return args


class AppWindow:
    """The new screen's window: opened (and opened again after Cancel) by `open`."""

    def __init__(self, url, settings, browser=None, extra=(), bounds=None, profile_name="Screen"):
        self.url = url
        self.settings = settings
        self.browser = browser if browser is not None else find_browser()
        self.extra = extra
        self.bounds = bounds
        self.profile_name = profile_name
        self.process = None

    @property
    def is_app_window(self):
        return self.browser is not None

    def open(self):
        if self.browser is None:
            webbrowser.open(self.url)   # a tab: Hexplore gets fewer keys there
            return None
        prof = profile_dir(self.profile_name)
        os.makedirs(prof, exist_ok=True)
        flags = 0
        if sys.platform.startswith("win"):
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.process = subprocess.Popen(command(self.browser, self.url, self.settings, prof,
                                                self.extra, bounds=self.bounds),
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        creationflags=flags)
        return self.process
