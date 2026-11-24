"""Where windows open (8.04): every dialog and pop-up window opens centered on the
screen the main window is on, through `center_window`, rather than wherever the system
puts a new window (the top left on Windows).

Which screen: on Windows, the work area (the screen less the taskbar) of the monitor
holding most of the main window, from the Windows API. Tk can't see monitors
elsewhere: there the screen Tk reports is used when the main window lies on it and it
has the shape of one monitor; otherwise (several monitors side by side, as one X
screen) the dialog centers on the main window, which keeps it on the same monitor.

Windows that remember their own place (separate pop-out windows, 7.28) keep it, unless
no screen shows it any more (a monitor was unplugged): `on_screen` tells.
"""

import re
import sys

WIDE = 2.4   # a "screen" wider than this many heights is taken for monitors side by side


def _windows_monitor(root, rect=None):
    """The work area (x, y, w, h) of the monitor nearest the main window, or of the
    monitor `rect` = (x, y, w, h) touches (False when it touches none). None when the
    Windows API can't be asked (not Windows, or it refused)."""
    try:
        import ctypes
        from ctypes import wintypes

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        user32 = ctypes.windll.user32
        if rect is None:
            mon = user32.MonitorFromWindow(wintypes.HWND(int(root.wm_frame(), 16)), 2)
        else:
            x, y, w, h = (int(v) for v in rect)
            r = wintypes.RECT(x, y, x + w, y + h)
            mon = user32.MonitorFromRect(ctypes.byref(r), 0)   # 0: none if on no screen
            if not mon:
                return False
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(mon, ctypes.byref(info)):
            return None
        a = info.rcWork
        return (a.left, a.top, a.right - a.left, a.bottom - a.top)
    except Exception:
        return None


def screen_area(root):
    """(x, y, w, h) to center windows in: the screen the main window is on."""
    if sys.platform.startswith("win"):
        area = _windows_monitor(root)
        if area:
            return area
    root.update_idletasks()
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    rx, ry = root.winfo_rootx(), root.winfo_rooty()
    rw, rh = root.winfo_width(), root.winfo_height()
    inside = rx >= -8 and ry >= -8 and rx + rw <= sw + 8 and ry + rh <= sh + 8
    if inside and sw <= WIDE * sh:
        return (0, 0, sw, sh)
    return (rx, ry, rw, rh)


def centered(root, w, h):
    """(w, h, x, y): a window w by h centered on the main window's screen, made to fit
    it if it is bigger."""
    ax, ay, aw, ah = screen_area(root)
    w, h = min(w, aw), min(h, ah)
    return w, h, ax + max(0, (aw - w) // 2), ay + max(0, (ah - h) // 2)


def center_window(win, root, size=None):
    """Open `win` (a Toplevel) centered on the main window's screen. `size` (w, h) is
    the size it should have; without it, the size its content asks for."""
    win.withdraw()
    win.update_idletasks()
    w, h, x, y = centered(root, *(size or (win.winfo_reqwidth(), win.winfo_reqheight())))
    win.geometry(f"{w}x{h}+{x}+{y}" if size is not None else f"+{x}+{y}")
    win.deiconify()


def tip_area(root, x, y):
    """(x, y, w, h) a tooltip at the point (x, y) must stay in (9.05): on Windows the
    work area of the monitor showing that point (or the main window's), elsewhere the
    screen Tk reports."""
    if sys.platform.startswith("win"):
        area = _windows_monitor(root, (x, y, 1, 1)) or _windows_monitor(root)
        if area:
            return area
    return (0, 0, root.winfo_screenwidth(), root.winfo_screenheight())


def tip_position(area, w, h, x, y, flip_y):
    """Where a tooltip w by h goes (9.05): at (x, y), below its widget or the pointer,
    when it fits in `area`. Past the right edge it slides in from the edge; past the
    bottom it flips above, its bottom edge at `flip_y`; it never leaves the area's top
    or left."""
    ax, ay, aw, ah = area
    if x + w > ax + aw:
        x = ax + aw - w
    if y + h > ay + ah:
        y = flip_y - h
    x = max(ax, x)
    y = max(ay, min(y, ay + ah - h))
    return int(x), int(y)


def parse_geometry(text):
    """(w, h, x, y) from Tk's "WxH+X+Y" (X and Y may be negative), or None."""
    m = re.fullmatch(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", (text or "").strip())
    return tuple(int(v) for v in m.groups()) if m else None


def on_screen(root, x, y, w, h):
    """Whether a window at (x, y), w by h, would be seen on some screen."""
    if sys.platform.startswith("win"):
        area = _windows_monitor(root, (x, y, max(1, w), max(1, h)))
        if area is not None:
            return bool(area)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    # Enough of its title bar to grab (60 by 30 pixels, or all of a narrower window).
    seen = min(x + w, sw) - max(x, 0)
    return seen >= min(w, 60) and y + 30 > 0 and y < sh - 30
