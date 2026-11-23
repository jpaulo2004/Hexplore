#!/usr/bin/env python3
"""Hex Map: start the app.

    py main.py                 (Windows)
    python3 main.py            (macOS / Linux)
    py main.py mymap.hexmap    open a map straight away
"""

import sys


def _enable_windows_dpi_awareness():
    """Render crisply on high-DPI Windows displays instead of being bitmap-scaled,
    and give the app its own taskbar entry and icon."""
    if not sys.platform.startswith("win"):
        return
    try:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            ctypes.windll.user32.SetProcessDPIAware()
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("HexMap.App")
    except Exception:
        pass


def main():
    if sys.version_info < (3, 9):
        sys.exit("Hex Map needs Python 3.9 or newer.")
    try:
        import tkinter as tk
    except ImportError:
        sys.exit("tkinter is missing. On Linux install it with, for example:\n"
                 "    sudo apt install python3-tk")
    from hexmap.ui.app import HexMapApp

    _enable_windows_dpi_awareness()
    root = tk.Tk()
    app = HexMapApp(root)
    if len(sys.argv) > 1:
        root.after(50, lambda: app.load_path(sys.argv[1]))
    root.mainloop()


if __name__ == "__main__":
    main()
