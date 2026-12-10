"""The breadcrumb strip above the map, shown in Paint below the top Scale.

It reads like "Surface:  World  >  Region (3, 4)  >  Local (17, 21)": click an
earlier Scale to go back up to it, or use Back up (B). The base Scale and the Scales
above it are shown whole, so they have no place in brackets. On the top Scale the
strip is hidden, so the map looks as it always has. Annotate and Showcase have the
floating Level and Scale bar instead (their toolbars float over the top of the map).
"""

import tkinter as tk
from tkinter import ttk

from ..modes import PAINT
from .widgets import Tooltip
from . import theme


class Breadcrumb:
    def __init__(self, parent, app):
        self.app = app
        px = app.px
        self.frame = tk.Frame(parent, bg=theme.TOOLBAR, highlightthickness=0)
        self.rule = tk.Frame(parent, height=1, bg=theme.BORDER)
        self.trail = tk.Frame(self.frame, bg=theme.TOOLBAR)
        self.trail.pack(side="left", padx=px(12), pady=px(4))
        self.back = ttk.Button(self.frame, text="Back up", style="Small.TButton", takefocus=0,
                               command=app.scale_up)
        self.back.pack(side="right", padx=px(10), pady=px(3))
        Tooltip(self.back, lambda: app.tip("scale.up", "Back up one Scale"))
        self.hint = tk.Label(self.frame, bg=theme.TOOLBAR, fg=theme.MUTED, font=app.fonts.small)
        self.hint.pack(side="right", padx=px(6))
        self.shown = False

    def refresh(self):
        app, doc = self.app, self.app.doc
        if doc.sheet.scale == doc.top_scale or app.mode != PAINT:
            if self.shown:
                self.frame.pack_forget()
                self.rule.pack_forget()
                self.shown = False
            return
        for w in self.trail.winfo_children():
            w.destroy()
        font, bold = app.fonts.ui, app.fonts.bold
        if len(doc.levels) > 1:
            tk.Label(self.trail, text=f"{doc.level(doc.sheet.level).name}:", bg=theme.TOOLBAR,
                     fg=theme.MUTED, font=font).pack(side="left", padx=(0, app.px(8)))
        crumbs = doc.breadcrumb()
        for i, (k, focus) in enumerate(crumbs):
            if i:
                tk.Label(self.trail, text=">", bg=theme.TOOLBAR, fg=theme.MUTED, font=font).pack(
                    side="left", padx=app.px(6))
            text = doc.scale_name(k) + (f" ({focus[0]}, {focus[1]})" if focus else "")
            last = i == len(crumbs) - 1
            lbl = tk.Label(self.trail, text=text, bg=theme.TOOLBAR, font=bold if last else font,
                           fg=theme.FG if last else theme.ACCENT, cursor="" if last else "hand2")
            lbl.pack(side="left")
            if not last:
                lbl.bind("<Button-1>", lambda e, k=k: app.scale_up_to(k))
        deeper = doc.sheet.scale < doc.bottom_scale
        self.hint.configure(text="Alt+click a hex for the next Scale." if deeper else
                            "The smallest Scale.")
        if not self.shown:
            canvas = app.map_view.canvas
            self.frame.pack(side="top", fill="x", before=canvas)
            self.rule.pack(side="top", fill="x", before=canvas)
            self.shown = True
