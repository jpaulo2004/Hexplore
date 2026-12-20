#!/usr/bin/env python3
"""Hexplore: start the app.

    py main.py                 (Windows)
    python3 main.py            (macOS / Linux)
    py main.py mymap.hexmap    open a map straight away

It opens the screen in an app window. `--new-screen` and `--legacy` are still accepted
and open the app as usual (the old tkinter screen was removed after Stage 15; its code is
at the git tag `old-screen`).
"""

import sys


def _enable_windows_dpi_awareness():
    """Render crisply on high-DPI Windows displays instead of being bitmap-scaled,
    on every monitor (9.19: per-monitor v2, so the app draws itself at each monitor's
    scale, see legacy_ui/dpi.py), and give the app its own taskbar entry and icon."""
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        aware = False
        try:   # Windows 10 1703 and later: per-monitor v2
            aware = bool(ctypes.windll.user32.SetProcessDpiAwarenessContext(
                ctypes.c_void_p(-4)))
        except Exception:
            pass
        if not aware:
            try:   # Windows 8.1 and later: per-monitor
                aware = ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0
            except Exception:
                pass
        if not aware:   # as before: the scale of the main monitor
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                ctypes.windll.user32.SetProcessDPIAware()
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HexMap.App")
    except Exception:
        pass


def main():
    if sys.version_info < (3, 9):
        sys.exit("Hexplore needs Python 3.9 or newer.")
    try:
        import tkinter  # noqa: F401
    except ImportError:
        sys.exit("tkinter is missing. On Linux install it with, for example:\n"
                 "    sudo apt install python3-tk")
    if "--legacy" in sys.argv[1:]:
        print("Note: --legacy was removed after Stage 15; opening Hexplore.", file=sys.stderr)
    args = [a for a in sys.argv[1:] if a not in ("--new-screen", "--legacy")]
    # The screen (12.02): the engine, its server, and an app window. The system's own
    # dialogs it needs (the Save question, Open and Save) use tkinter.
    _enable_windows_dpi_awareness()
    from hexmap.newscreen import run
    sys.exit(run(args[0] if args else None))


if __name__ == "__main__":
    main()
