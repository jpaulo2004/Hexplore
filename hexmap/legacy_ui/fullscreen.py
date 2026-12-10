"""Full screen for Showcase mode, on Windows, macOS and Linux, without the menu bar.

Tk's -fullscreen attribute is honored directly on Windows and macOS, and they put
the window back when it is turned off. On Linux (X11) it is a request to the window
manager: most honor it and restore the window afterwards, but some ignore it (and
without a window manager nothing happens at all). So on X11 the window is checked
shortly afterwards and, if it still doesn't cover the screen, sized to the screen
by hand; only in that case does leaving put the old size and position back itself.

The menu bar comes off before full screen starts and goes back after it ends. On
X11 the window manager restores the window in its own time, and adding the menu bar
before it has done so leaves the window taller by the menu's height, so there the
menu bar returns a moment later.
"""

import re
import tkinter as tk

SETTLE_MS = 500   # how long the X11 window manager gets to go full screen or come back


class FullScreen:
    def __init__(self, root, menu):
        self.root = root
        self.menu = menu
        self.active = False
        self._saved = None      # (state, geometry) from before full screen
        self._covered = False   # True when we sized the window to the screen ourselves
        self._job = None

    def _x11(self):
        return self.root.tk.call("tk", "windowingsystem") == "x11"

    def _cancel(self):
        if self._job is not None:
            self.root.after_cancel(self._job)
            self._job = None

    def enter(self):
        if self.active:
            return
        root = self.root
        self._cancel()
        root.update_idletasks()
        self._saved = (root.state(), root.geometry())
        self._covered = False
        self.active = True
        root.configure(menu="")
        root.update_idletasks()
        try:
            root.attributes("-fullscreen", True)
        except tk.TclError:   # a Tk without the attribute: cover the screen ourselves
            self._cover_screen()
            return
        if self._x11():
            self._job = root.after(SETTLE_MS, self._check)

    def _check(self):
        self._job = None
        root = self.root
        if self.active and (root.winfo_width() < root.winfo_screenwidth()
                            or root.winfo_height() < root.winfo_screenheight()):
            self._cover_screen()

    def _cover_screen(self):
        root = self.root
        self._covered = True
        root.geometry(f"{root.winfo_screenwidth()}x{root.winfo_screenheight()}+0+0")

    def leave(self):
        if not self.active:
            return
        root = self.root
        self._cancel()
        self.active = False
        try:
            root.attributes("-fullscreen", False)
        except tk.TclError:
            pass
        state, geometry = self._saved
        if self._covered:
            root.geometry(geometry)
        elif state == "zoomed" and root.state() != "zoomed":
            try:   # some systems bring a maximized window back unmaximized
                root.state("zoomed")
            except tk.TclError:
                pass
        # The menu bar goes back now, or on X11 once the window manager is done.
        # Either way, the window counts as settled SETTLE_MS later (normal_window).
        later = self._x11() and not self._covered
        if not later:
            self._restore_menu()
        self._job = root.after(SETTLE_MS, lambda: self._settled(later))

    def _settled(self, restore_menu):
        self._job = None
        if restore_menu:
            self._restore_menu()

    def normal_window(self):
        """The window's (state, width, height) outside full screen, while it is in
        full screen or still settling back from it; None when it is a plain window."""
        if self._saved is None or not (self.active or self._job is not None):
            return None
        state, geometry = self._saved
        w, h = re.match(r"(\d+)x(\d+)", geometry).groups()   # "WxH+X+Y"
        return state, int(w), int(h)

    def _restore_menu(self):
        self.root.configure(menu=self.menu)
