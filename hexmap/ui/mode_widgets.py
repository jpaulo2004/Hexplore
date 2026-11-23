"""Small widgets for the modes: the Paint | Annotate | Showcase switch, the message
toast that stands in for the status bar, and the grip used to drag floating panels."""

import tkinter as tk
from tkinter import ttk

from ..modes import LABELS, ORDER
from .theme import BORDER, BUTTON, FG, MUTED, PANEL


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
        self.label = tk.Label(parent, bg=BUTTON, fg=FG, font=app.fonts.ui, bd=0,
                              padx=app.px(16), pady=app.px(8), highlightthickness=1,
                              highlightbackground=BORDER, wraplength=app.px(720),
                              justify="center")
        self.visible = False

    def show(self, text):
        self.label.configure(text=text)
        self.label.place(relx=0.5, rely=1.0, y=-self.app.px(26), anchor="s")
        self.label.lift()
        self.visible = True

    def hide(self):
        self.label.place_forget()
        self.visible = False


class Grip(tk.Canvas):
    """Six dots to drag a floating panel by. `on_drag(dx, dy)` gets the movement
    since the press; `on_drop()` runs when the button is let go."""

    def __init__(self, parent, px, on_drag, on_drop, bg=PANEL):
        w, h = px(14), px(22)
        super().__init__(parent, width=w, height=h, bg=bg, highlightthickness=0, bd=0,
                         cursor="fleur")
        r = max(1.0, px(1.5))
        for i in range(6):
            x = w / 2 + (-1 if i % 2 == 0 else 1) * px(3)
            y = h / 2 + (i // 2 - 1) * px(5)
            self.create_oval(x - r, y - r, x + r, y + r, fill=MUTED, outline="")
        self._start = None
        self.on_drag = on_drag
        self.on_drop = on_drop
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)

    def _press(self, e):
        self._start = (e.x_root, e.y_root)

    def _motion(self, e):
        if self._start is not None:
            self.on_drag(e.x_root - self._start[0], e.y_root - self._start[1])

    def _release(self, e):
        if self._start is not None:
            self._start = None
            self.on_drop()
