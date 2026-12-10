"""Crisp on every monitor (9.19).

`main.py` makes the app per-monitor DPI aware (v2) on Windows, so Windows no longer
stretches the window into a blur on a monitor whose scaling (125%, 150%...) differs
from the main one's: the app has to draw itself at that monitor's scale, which Tk 8.6
doesn't do on its own. `MonitorScale` watches the main window: once it has stopped
moving on a monitor whose scale isn't the one it is drawn at, `app.rescale` draws it
again at that scale. Elsewhere (macOS, Linux) nothing is watched: Tk follows the
system there, or there is one scale.

A scale changed in Windows' settings while the app runs is noticed the next time the
window moves or is resized (Tk passes the message Windows sends then, WM_DPICHANGED,
to no one).
"""

import sys

TAG = "HexploreMonitor"   # a bind tag of the main window's own, so its children's
                          # <Configure> events don't come here
WAIT = 400                # ms the window must be still before the scale is checked
RETRY = 1000              # ms to wait while a dialog holds the app (its grab)


def window_scale(root):
    """The display scale of the monitor the main window is on (1.0 at 96 dpi, the
    least the app uses, as at the start), or None where Windows can't say (another
    system, or Windows before 8.1)."""
    if not sys.platform.startswith("win"):
        return None
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        hwnd = wintypes.HWND(int(root.wm_frame(), 16))
        dpi = 0
        if hasattr(user32, "GetDpiForWindow"):   # Windows 10 1607 and later
            dpi = user32.GetDpiForWindow(hwnd)
        if not dpi:
            mon = user32.MonitorFromWindow(hwnd, 2)   # the nearest monitor
            x, y = wintypes.UINT(), wintypes.UINT()
            if ctypes.windll.shcore.GetDpiForMonitor(mon, 0, ctypes.byref(x),
                                                    ctypes.byref(y)) != 0:
                return None
            dpi = x.value
        return max(1.0, dpi / 96.0) if dpi else None
    except Exception:
        return None


class MonitorScale:
    """Tells the app when its window has settled on a monitor of another scale.
    Moving or resizing the window sends <Configure>; the scale is looked up once the
    window has been still for WAIT ms, so dragging it across stays smooth and the
    window is drawn again once, where it ends up."""

    def __init__(self, app):
        self.app = app
        if window_scale(app.root) is None:
            return
        root = app.root
        root.bindtags((TAG,) + tuple(t for t in root.bindtags() if t != TAG))
        root.bind_class(TAG, "<Configure>", self._on_configure)

    def _on_configure(self, e):
        self.app.later("monitor_scale", WAIT, self.check, restart=True)

    def check(self):
        app = self.app
        scale = window_scale(app.root)
        if scale is None:
            return
        if app.root.grab_current() is not None:   # a dialog is open: after it closes
            app.later("monitor_scale", RETRY, self.check)
            return
        app.rescale(scale)
