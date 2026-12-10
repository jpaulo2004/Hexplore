#!/usr/bin/env python3
"""Hexplore: start the app.

    py main.py                 (Windows)
    python3 main.py            (macOS / Linux)
    py main.py mymap.hexmap    open a map straight away

It opens the new screen (Stage 12 on; the default from 14.00), in an app window.
`--new-screen` is still accepted and does nothing (Stage 13's launchers pass it).

    py main.py --legacy [mymap.hexmap]
                               the old screen (tkinter), frozen in Stage 14: for
                               developers, as the specification ("as today")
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
        import tkinter as tk
    except ImportError:
        sys.exit("tkinter is missing. On Linux install it with, for example:\n"
                 "    sudo apt install python3-tk")
    args = [a for a in sys.argv[1:] if a != "--new-screen"]   # the default now (14.00)
    if "--legacy" not in args:
        # The new screen (12.02): the engine, its server, and an app window. The
        # system's own dialogs it needs (the Save question, Open and Save) are tkinter's.
        _enable_windows_dpi_awareness()
        from hexmap.newscreen import run
        sys.exit(run(args[0] if args else None))
    # The old screen, frozen in 14.00 (hexmap/legacy_ui/): nothing is built or tested in
    # it; developers open it to see how a piece looks and behaves "as today".
    args.remove("--legacy")
    from hexmap.legacy_ui.app import HexMapApp

    _enable_windows_dpi_awareness()
    root = tk.Tk()
    app = HexMapApp(root)
    if args:
        root.after(50, lambda: app.load_path(args[0]))
    root.mainloop()


if __name__ == "__main__":
    main()
