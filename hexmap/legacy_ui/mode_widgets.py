"""Small widgets for the modes: the Paint | Annotate | Showcase switch, the message
toast that stands in for the status bar, and the grip used to drag floating panels."""

import tkinter as tk
from tkinter import ttk

from ..colors import blend
from ..modes import LABELS, ORDER
from .icon_images import icon_image, scale_of
from .widgets import Tooltip
from . import theme


class ModeSwitch(ttk.Frame):
    """Three joined buttons, one per mode. They share the app's mode variable, so the
    switch, the Mode menu and the keys always agree."""

    def __init__(self, parent, app, style="Toolbar.TFrame"):
        super().__init__(parent, style=style)
        self.buttons = {}
        for mode in ORDER:
            b = ttk.Radiobutton(self, text=LABELS[mode], value=mode, variable=app.mode_var,
                                style="Mode.Toolbutton", takefocus=0,
                                command=lambda: app.set_mode(app.mode_var.get()))
            b.pack(side="left")
            self.buttons[mode] = b


class Toast:
    """A one-line message at the bottom of the map. Annotate and Showcase hide the
    status bar, so messages that would go there show here instead."""

    def __init__(self, parent, app):
        self.app = app
        self.label = tk.Label(parent, bg=theme.BUTTON, fg=theme.FG, font=app.fonts.ui, bd=0,
                              padx=app.px(16), pady=app.px(8), highlightthickness=1,
                              highlightbackground=theme.BORDER, wraplength=app.px(720),
                              justify="center")
        self.visible = False
        self._fade_job = None

    FADE_STEPS, FADE_MS = 8, 40

    def show(self, text):
        self._stop_fade()
        self.label.configure(text=text, fg=theme.FG, highlightbackground=theme.BORDER)
        self.label.place(relx=0.5, rely=1.0, y=-self.app.px(26), anchor="s")
        self.label.lift()
        self.visible = True

    def hide(self):
        self._stop_fade()
        self.label.place_forget()
        self.visible = False

    def flash(self, text, ms=1200):
        """A short note that fades away after `ms` (Hex borders on / off, 9.16)."""
        self.show(text)
        self._fade_job = self.label.after(ms, self._fade, 1)

    def _fade(self, i):
        self._fade_job = None
        if i > self.FADE_STEPS:
            self.hide()
            return
        t = i / self.FADE_STEPS
        self.label.configure(fg=blend(theme.FG, theme.BUTTON, t),
                             highlightbackground=blend(theme.BORDER, theme.BUTTON, t))
        self._fade_job = self.label.after(self.FADE_MS, self._fade, i + 1)

    def _stop_fade(self):
        job, self._fade_job = self._fade_job, None
        if job is not None:
            self.label.after_cancel(job)


class Grip(tk.Canvas):
    """Six dots to drag a floating panel by (icon grip-column). `on_drag(dx, dy)` gets
    the movement since the press; `on_drop()` runs when the button is let go."""

    def __init__(self, parent, px, on_drag, on_drop, bg=None):
        w, h = px(14), px(22)
        bg = bg or theme.PANEL   # the current theme's (10.13)
        super().__init__(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0,
                         cursor="fleur")
        self.create_image(w / 2, h / 2, image=icon_image("grip-column", scale_of(px),
                                                         master=self, bg=bg))
        self._start = None
        self.on_drag = on_drag
        self.on_drop = on_drop
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)
        Tooltip(self, "Drag to move it")   # 9.06

    def _press(self, e):
        self._start = (e.x_root, e.y_root)

    def _motion(self, e):
        if self._start is not None:
            self.on_drag(e.x_root - self._start[0], e.y_root - self._start[1])

    def _release(self, e):
        if self._start is not None:
            self._start = None
            self.on_drop()
