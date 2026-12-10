"""The Level and Scale bar that floats at the bottom of the map in Annotate and
Showcase.

Those modes hide the side panels, so this small bar names the Level on screen and
steps up and down the stack (as Z and X do), with "Show other Levels" (G) beside it, and
names the Scale with a Back up button (as B does; Alt+click dives in). The Level
part only shows when the map has more than one Level. It changes the view, never
the map, so Showcase allows it. It floats (7.25), dragged by the grip at its left;
its default place is above the message toast, clear of Annotate's toolbar at the top.
"""

import tkinter as tk
from tkinter import ttk

from ..modes import ANNOTATE, PAINT, SHOWCASE
from .floating import Floater, Spot
from .widgets import Tooltip
from . import theme


class LevelControl:
    def __init__(self, app):
        self.app = app
        px = app.px
        self.float = Floater(app, "levels", "Levels and Scales", side_grip=True,
                             default=Spot(0, px(74), "center", "bottom"),
                             on_stash=lambda: app.stash.stash("levels"))
        app.stash.add("levels", "Levels and Scales", "levels", (ANNOTATE, SHOWCASE),
                      self.refresh, self.refresh)
        f = self.frame = tk.Frame(self.float.body, bg=theme.PANEL)
        f.pack(fill="both", expand=True)
        self.levels = f = tk.Frame(f, bg=theme.PANEL)
        self.up = ttk.Button(f, text="Up", style="Small.TButton", takefocus=0,
                             command=lambda: app.step_level(-1))
        self.up.pack(side="left", padx=(px(6), 0), pady=px(5))
        Tooltip(self.up, lambda: app.tip("level.up", "Level up"))
        box = tk.Frame(f, bg=theme.PANEL)
        box.pack(side="left", padx=px(10))
        self.name = tk.Label(box, bg=theme.PANEL, fg=theme.FG, font=app.fonts.bold)
        self.name.pack()
        self.where = tk.Label(box, bg=theme.PANEL, fg=theme.MUTED, font=app.fonts.small)
        self.where.pack()
        self.down = ttk.Button(f, text="Down", style="Small.TButton", takefocus=0,
                               command=lambda: app.step_level(1))
        self.down.pack(side="left", pady=px(5))
        Tooltip(self.down, lambda: app.tip("level.down", "Level down"))
        # Ticked while another Level is shown; pressing it hides them or brings them back.
        self.others = ttk.Checkbutton(f, text="Show other Levels", variable=app.others_var,
                                      takefocus=0, command=app.toggle_others)
        self.others.pack(side="left", padx=px(10))
        Tooltip(self.others, lambda: app.tip("level.ghost", "Show other Levels"))
        s = self.scales = tk.Frame(self.frame, bg=theme.PANEL)
        box = tk.Frame(s, bg=theme.PANEL)
        box.pack(side="left", padx=px(10))
        self.scale_name = tk.Label(box, bg=theme.PANEL, fg=theme.FG, font=app.fonts.bold)
        self.scale_name.pack()
        self.scale_hint = tk.Label(box, bg=theme.PANEL, fg=theme.MUTED, font=app.fonts.small)
        self.scale_hint.pack()
        self.back = ttk.Button(s, text="Back up", style="Small.TButton", takefocus=0,
                               command=app.scale_up)
        self.back.pack(side="left", padx=(0, px(6)), pady=px(5))
        Tooltip(self.back, lambda: app.tip("scale.up", "Back up one Scale"))
        self.visible = False

    def refresh(self):
        app, doc = self.app, self.app.doc
        many = len(doc.levels) > 1
        if (app.mode == PAINT or not (many or len(doc.scales) > 1)
                or app.stash.is_stashed("levels")):
            self.float.hide()
            self.visible = False
            return
        self.levels.pack_forget()
        self.scales.pack_forget()
        if many:
            self.levels.pack(side="left")
        if len(doc.scales) > 1:
            self.scales.pack(side="left")
        k = doc.sheet.scale
        self.scale_name.configure(text=doc.scale_name())
        inside = ""
        if k > 0:
            f = doc.sheet.focus
            inside = f"In {doc.scale_name(k - 1)} hex ({f[0]}, {f[1]}). "
        self.scale_hint.configure(text=inside + ("Alt+click a hex to look closer"
                                                 if k < doc.bottom_scale else "The smallest Scale"))
        self.back.state(["disabled"] if k == doc.top_scale else ["!disabled"])
        i = doc.level_index(doc.sheet.level)
        self.name.configure(text=doc.levels[i].name)
        self.where.configure(text=f"Level {i + 1} of {len(doc.levels)}, top first")
        self.up.state(["disabled"] if i == 0 else ["!disabled"])
        self.down.state(["disabled"] if i == len(doc.levels) - 1 else ["!disabled"])
        self.float.show()
        self.visible = True
