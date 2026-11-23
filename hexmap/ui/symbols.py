"""Small symbols drawn on canvases, and the buttons that show them (7.25 to 7.28).

Every symbol is a generic shape drawn in a square of `size` pixels, in one color, so
it can turn brighter under the pointer. The stash buttons (7.27) show the symbol of
the panel they bring back; panel headers use the ones for close, stash and the
pop-outs (7.28).
"""

import math
import tkinter as tk

from .theme import BORDER, BUTTON, FG, MUTED
from .widgets import Tooltip


def _star(cx, cy, r_out, r_in, points=5):
    pts = []
    for i in range(points * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.pi * i / points - math.pi / 2
        pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return pts


def _hexagon(cx, cy, r):
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 30)
        pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return pts


def draw_symbol(c, name, size, color=MUTED, width=1.6, tag="sym"):
    """Draw symbol `name` on canvas c in a size x size square (its top left at 0, 0)."""
    s, w = size, width

    def line(*pts):
        c.create_line(*[p * s for p in pts], fill=color, width=w, tags=tag, capstyle="round",
                      joinstyle="round")

    def poly(pts, fill=""):
        c.create_polygon(*[p * s for p in pts], fill=fill, outline=color, width=w, tags=tag,
                         joinstyle="round")

    def oval(x0, y0, x1, y1, fill=""):
        c.create_oval(x0 * s, y0 * s, x1 * s, y1 * s, outline=color, fill=fill, width=w,
                      tags=tag)

    if name == "close":
        line(0.3, 0.3, 0.7, 0.7)
        line(0.3, 0.7, 0.7, 0.3)
    elif name == "stash":      # up into a bar at the top: off to the stash buttons
        line(0.25, 0.24, 0.75, 0.24)
        line(0.3, 0.68, 0.5, 0.44, 0.7, 0.68)
    elif name == "popout":     # a box with an arrow leaving it at the top right (7.28)
        line(0.56, 0.22, 0.22, 0.22, 0.22, 0.78, 0.78, 0.78, 0.78, 0.44)
        line(0.48, 0.52, 0.8, 0.2)
        line(0.58, 0.2, 0.8, 0.2, 0.8, 0.42)
    elif name == "window":     # a window with a title bar: "make it a separate window"
        poly((0.18, 0.24, 0.82, 0.24, 0.82, 0.78, 0.18, 0.78))
        c.create_rectangle(0.18 * s, 0.24 * s, 0.82 * s, 0.38 * s, fill=color, outline=color,
                           width=w, tags=tag)
    elif name == "float":      # a small panel over a bigger one: "float it over the map"
        poly((0.14, 0.18, 0.86, 0.18, 0.86, 0.82, 0.14, 0.82))
        c.create_rectangle(0.44 * s, 0.46 * s, 0.76 * s, 0.72 * s, fill=color, outline=color,
                           width=w, tags=tag)
    elif name == "find":
        oval(0.2, 0.2, 0.62, 0.62)
        line(0.58, 0.58, 0.8, 0.8)
    elif name == "layers":
        for dy in (0.16, 0.0, -0.16):
            poly((0.5, 0.36 + dy, 0.8, 0.5 + dy, 0.5, 0.64 + dy, 0.2, 0.5 + dy),
                 fill=BUTTON if dy < 0 else "")
    elif name == "grid":       # a hex with its neighbors' edges
        poly([p / s for p in _hexagon(0.5 * s, 0.5 * s, 0.24 * s)])
        for i in range(6):
            a = math.radians(60 * i - 30)
            x, y = 0.5 + 0.24 * math.cos(a), 0.5 + 0.24 * math.sin(a)
            line(x, y, 0.5 + 0.38 * math.cos(a), 0.5 + 0.38 * math.sin(a))
    elif name == "view":       # an eye
        c.create_arc(0.14 * s, 0.26 * s, 0.86 * s, 0.98 * s, start=30, extent=120,
                     style="arc", outline=color, width=w, tags=tag)
        c.create_arc(0.14 * s, 0.02 * s, 0.86 * s, 0.74 * s, start=210, extent=120,
                     style="arc", outline=color, width=w, tags=tag)
        oval(0.41, 0.41, 0.59, 0.59, fill=color)
    elif name == "overlays":   # a hex with the ring a range draws round it
        poly([p / s for p in _hexagon(0.5 * s, 0.5 * s, 0.17 * s)], fill=color)
        oval(0.16, 0.16, 0.84, 0.84)
    elif name == "tags":       # a luggage tag
        poly((0.2, 0.32, 0.62, 0.32, 0.82, 0.5, 0.62, 0.68, 0.2, 0.68))
        oval(0.58, 0.45, 0.68, 0.55, fill=color)
    elif name == "priority":   # a ranking: bars getting shorter
        for y, x1 in ((0.3, 0.8), (0.5, 0.65), (0.7, 0.5)):
            line(0.2, y, x1, y)
    elif name == "icons":
        poly([p / s for p in _star(0.5 * s, 0.53 * s, 0.33 * s, 0.14 * s)])
    elif name in ("details", "card"):   # a card with lines of text
        poly((0.24, 0.18, 0.76, 0.18, 0.76, 0.82, 0.24, 0.82))
        for y, x1 in ((0.36, 0.64), (0.5, 0.64), (0.64, 0.52)):
            line(0.36, y, x1, y)
    elif name == "hover":      # a small window with its header band
        poly((0.16, 0.26, 0.84, 0.26, 0.84, 0.76, 0.16, 0.76))
        c.create_rectangle(0.16 * s, 0.26 * s, 0.84 * s, 0.4 * s, fill=color, outline=color,
                           width=w, tags=tag)
        line(0.28, 0.54, 0.64, 0.54)
        line(0.28, 0.65, 0.54, 0.65)
    elif name == "plushex":    # a hexagon with a "+": add one to the strip (8.08)
        poly(_hexagon(0.5, 0.5, 0.44))
        line(0.5, 0.31, 0.5, 0.69)
        line(0.31, 0.5, 0.69, 0.5)
    elif name == "dock":       # an arrow into a bar at the left: into the left panel (8.03)
        line(0.2, 0.22, 0.2, 0.78)
        line(0.8, 0.5, 0.34, 0.5)
        line(0.5, 0.34, 0.34, 0.5, 0.5, 0.66)
    elif name == "undock":     # an arrow away from that bar: out over the map
        line(0.2, 0.22, 0.2, 0.78)
        line(0.34, 0.5, 0.8, 0.5)
        line(0.64, 0.34, 0.8, 0.5, 0.64, 0.66)
    elif name == "levels":     # up and down
        poly((0.5, 0.16, 0.7, 0.4, 0.3, 0.4), fill=color)
        poly((0.5, 0.84, 0.7, 0.6, 0.3, 0.6), fill=color)
    else:                      # anything else: a plain square
        poly((0.25, 0.25, 0.75, 0.25, 0.75, 0.75, 0.25, 0.75))


class SymbolButton(tk.Canvas):
    """A small button showing a drawn symbol. `boxed` draws the square stash buttons
    (a border, a little bigger); otherwise it is a bare symbol for a panel header.
    `size` (pixels) overrides either size (the strips' + hexagon, 8.08)."""

    def __init__(self, parent, px, symbol, command, tip="", bg=BUTTON, boxed=False, size=None):
        s = size or (px(24) if boxed else px(18))
        super().__init__(parent, width=s, height=s, bg=bg, highlightthickness=1 if boxed else 0,
                         highlightbackground=BORDER, highlightcolor=BORDER, bd=0, cursor="hand2")
        self.px, self.size, self.command, self.boxed = px, s, command, boxed
        self.symbol = None
        self.set_symbol(symbol)
        self.bind("<Enter>", lambda e: self._shade(FG))
        self.bind("<Leave>", lambda e: self._shade(MUTED))
        self.bind("<ButtonRelease-1>", self._click)
        self.tooltip = Tooltip(self, tip) if tip else None

    def _shade(self, color):
        for item in self.find_withtag("sym"):
            kind = self.type(item)
            if kind in ("line",):
                self.itemconfigure(item, fill=color)
            elif kind == "arc":
                self.itemconfigure(item, outline=color)
            else:
                filled = self.itemcget(item, "fill") not in ("", BUTTON)
                self.itemconfigure(item, outline=color, **({"fill": color} if filled else {}))

    def _click(self, e):
        if 0 <= e.x < self.size and 0 <= e.y < self.size:
            self.command()

    def set_symbol(self, symbol):
        self.symbol = symbol
        self.delete("all")
        inset = self.px(3) if self.boxed else 0
        draw_symbol(self, symbol, self.size - 2 * inset, width=max(1.0, self.px(1.6)))
        if inset:
            self.move("sym", inset, inset)
