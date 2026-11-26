"""The Link tool (9.15): link two hexes with two clicks.

Click one hex, then another, and they are linked (Document.add_link, one undo step).
After the first click the first hex is marked and a dashed line follows the pointer;
Esc cancels. To link across Levels, change Level (Z, X) between the two clicks: the
first hex stays marked, at its place on the grid every Level shares, with its Level's
name. Two hexes linked already stay as they are, and the status bar says so. The
options row has Two-way / One-way and the marker new links get (the default marker of
Hex details' Links, 7.18)."""

import tkinter as tk
from tkinter import ttk

from ..hexmath import corner_offsets
from ..model import EDIT_DETAILS, LINK_BOTH, MARKER_DEFAULT, TagError
from ..render import draw_icon, marker_icon
from .tips import tip
from . import theme

WAY_NAMES = (("Two-way", False), ("One-way", True))
WAY_TIPS = {False: "The next portal can be used from both hexes",
            True: "The next portal goes from the first hex you click to the second"}
MARKER_TIP = ("The marker new portals get: click to choose its shape and color (or random "
              "hues, each portal its own color). Hex details' Marker... changes one "
              "portal's.")
# The chip shows random hues as three markers in these colors.
RANDOM_HUES = ("#4fc3f7", "#f48fb1", "#aed581")
DRAFT = "link-draft"


class LinkBar(ttk.Frame):
    """The Link tool's options row: Two-way / One-way, a divider and the marker."""

    def __init__(self, parent, app, style="Toolbar.TFrame", bg=None):
        super().__init__(parent, style=style)
        bg = bg or theme.TOOLBAR   # the current theme's (10.13)
        self.app = app
        px = app.px
        for text, value in WAY_NAMES:
            b = ttk.Radiobutton(self, text=text, value=value, variable=app.link_one_way_var,
                                takefocus=0, command=app.on_link_way)
            b.pack(side="left", padx=(0, px(8)))
            tip(b, WAY_TIPS[value])
        ttk.Separator(self, orient="vertical").pack(side="left", fill="y", padx=(0, px(8)))
        label = ttk.Label(self, text="Marker",
                          style="Toolbar.TLabel" if style == "Toolbar.TFrame" else "TLabel")
        label.pack(side="left", padx=(0, px(6)))
        self.chip = tk.Canvas(self, width=px(40), height=px(24), bg=bg, highlightthickness=0,
                              bd=0, cursor="hand2")
        self.chip.pack(side="left")
        self.chip.bind("<Button-1>", lambda e: app.choose_default_marker())
        tip(self.chip, MARKER_TIP)
        tip(label, MARKER_TIP)
        self.refresh()

    def refresh(self):
        """Draw the marker new links get."""
        c, app = self.chip, self.app
        c.delete("all")
        d = app.doc.link_marker
        shape = d.get("shape") or MARKER_DEFAULT["shape"]
        w, h = int(c.cget("width")), int(c.cget("height"))
        family = app.fonts.ui.actual("family")
        bg = c.cget("bg")
        if d.get("random", True):
            colors = RANDOM_HUES
        else:
            colors = (d.get("color") or MARKER_DEFAULT["color"],)
        for i, color in enumerate(colors):
            x = w * (i + 0.5) / len(colors)
            draw_icon(c, marker_icon(shape, color, LINK_BOTH, scale=1.4), x, h / 2,
                      h * 0.42, True, bg, family, ())


class LinkPicker:
    """The first hex of a link being made, kept while the Level changes, and the line
    from it to the pointer."""

    def __init__(self, view):
        self.view = view
        self.start = None     # ((level id, scale), hex) of the first click
        self.pointer = None   # (x, y) on the canvas

    def click(self, h):
        app = self.view.app
        doc = app.doc
        if not doc.allows(EDIT_DETAILS):
            app.explain_blocked(EDIT_DETAILS)
            return
        if h not in doc.view_set:
            return
        here = (doc.sheet.layer, h)
        if self.start is None:
            self.start = here
            down, up = app.shortcut_text("level.down"), app.shortcut_text("level.up")
            keys = f" ({down} / {up})" if down and up else ""
            app.flash_status(f"Portal from {app.link_text(here)}: click the hex it leads "
                             f"to, on this Level or another{keys}. Esc cancels.", ms=8000)
            self.draw()
            return
        if here == self.start:
            app.flash_status("Click another hex: a portal can't lead from a hex to itself. "
                             "Esc cancels.")
            return
        a, b = self.start, here
        one_way = bool(app.link_one_way_var.get())
        try:
            made = doc.add_link(a, b, one_way=one_way)
        except TagError as exc:   # another Scale, or the first hex's Level went
            app.flash_status(f"{exc} Esc cancels.")
            if doc.level(a[0][0]) is None:
                self.cancel()
            return
        self.cancel()
        if not made:
            app.flash_status(f"{app.link_text(a)} and {app.link_text(b)} have a portal "
                             "between them already.")
        elif one_way:
            app.flash_status(f"One-way portal from {app.link_text(a)} to {app.link_text(b)}.")
        else:
            app.flash_status(f"Portal between {app.link_text(a)} and {app.link_text(b)}.")

    def motion(self, x, y):
        if self.start is not None:
            self.pointer = (x, y)
            self.draw()

    def cancel(self):
        """Forget the first hex. True if there was one."""
        had = self.start is not None
        self.start = self.pointer = None
        self.view.canvas.delete(DRAFT)
        return had

    def draw(self):
        """The first hex's mark and the line to the pointer, over the map."""
        view, c = self.view, self.view.canvas
        c.delete(DRAFT)
        if self.start is None:
            return
        doc = view.app.doc
        (lid, scale), h = self.start
        if scale != doc.sheet.scale:
            return   # its place means nothing at another Scale; the status bar said where
        x, y = view.view.center(h)
        tags = ("world", DRAFT)
        lw = max(2.0, view.px(2.5))
        other = lid != doc.sheet.level
        pts = [v for dx, dy in corner_offsets(view.size * 0.86, doc.pointy)
               for v in (x + dx, y + dy)]
        c.create_polygon(pts, fill="", outline=theme.ACCENT, width=lw,
                         dash=(6, 4) if other else (), tags=tags)
        r = max(2.5, view.size * 0.1)
        c.create_oval(x - r, y - r, x + r, y + r, fill=theme.ACCENT, outline="", tags=tags)
        if other:   # the first hex is on another Level: say which
            lv = doc.level(lid)
            c.create_text(x, y - view.size * 0.95, text=f"from {lv.name if lv else '?'}",
                          fill=theme.ACCENT, font=view.app.fonts.small, anchor="s", tags=tags)
        if self.pointer is not None:
            px, py = self.pointer
            arrow = "last" if view.app.link_one_way_var.get() else "none"
            c.create_line(x, y, px, py, fill=theme.ACCENT, width=lw, dash=(6, 4), arrow=arrow,
                          arrowshape=(lw * 5, lw * 6, lw * 2), capstyle="round", tags=tags)
        c.tag_raise(DRAFT)
        c.tag_raise("hud")
