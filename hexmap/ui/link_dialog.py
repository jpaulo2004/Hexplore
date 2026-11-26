"""The Link dialog (7.19): choose the far end of a new link, and which way it goes.

The basic view shows a simplified map of the chosen Level at the Scale and place on
screen (fill colors only; link markers as dots), to pan, zoom and click; the advanced
view takes the hex's coordinates in one box, in the system the View section's labels
use. "Advanced view" is remembered in the settings. While the dialog is open the main
map doesn't redraw (MapView.freeze); it catches up when the dialog closes.
"""

import re
import tkinter as tk
from tkinter import ttk

from ..colors import CELL, SELECT, blend
from ..hexmath import (axial_to_offset, corner_offsets, grid_bounds, hex_to_pixel,
                       offset_to_axial, pixel_to_hex)
from ..model import LINK_BOTH, LINK_IN, LINK_OUT
from ..photos import AIR, VOID
from ..render import AROUND_AMOUNT, LINK_MARK, label_text
from .dialogs import Dialog
from .widgets import Description, take_typing
from . import theme

DRAG = 4            # pixels the pointer moves before a press pans instead of choosing
ZOOM_STEP = 1.15
MIN_SIZE, MAX_SIZE = 1.5, 80.0
COORD_HINTS = {"Axial": "axial q, r", "Cube": "cube q, r, s", "Offset": "offset column, row"}


def parse_coords(text, mode, pointy):
    """The axial hex typed in the advanced view's box, in the View section's system:
    "3, -1" (axial), "3, -1, -2" (cube; the three must add up to 0) or "4, 2" (offset).
    Returns (hex, None) or (None, message)."""
    parts = [p for p in re.split(r"[\s,;]+", text.strip().strip("()")) if p]
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        nums = None
    want = 3 if mode == "Cube" else 2
    if not nums or len(nums) not in (2, want):
        example = {"Cube": "3, -1, -2", "Offset": "4, 2"}.get(mode, "3, -1")
        return None, f"Type {COORD_HINTS[mode]} as whole numbers, like {example}."
    if mode == "Cube":
        if len(nums) == 3 and sum(nums) != 0:
            return None, "Cube coordinates add up to 0."
        return (nums[0], nums[1]), None
    if mode == "Offset":
        return offset_to_axial(nums[0], nums[1], pointy), None
    return (nums[0], nums[1]), None


class LinkMap:
    """The basic view's simplified map: a Level's hexes at the Scale and place on screen,
    in their fill colors, with link markers as dots. Drag to pan, scroll to zoom, click
    to choose. Every hex is drawn once; panning and zooming move and scale the drawn
    items, so a 10,000-hex Level stays quick."""

    def __init__(self, parent, app, width, height, on_choose):
        self.app = app
        self.doc = app.doc
        self.on_choose = on_choose
        self.canvas = c = tk.Canvas(parent, width=width, height=height, bg=theme.MAP_BG,
                                    highlightthickness=0, cursor="hand2")
        self.size = 10.0
        self.origin = [0.0, 0.0]
        self._press = None
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<MouseWheel>", lambda e: self.zoom(1 if e.delta > 0 else -1, e.x, e.y))
        c.bind("<Button-4>", lambda e: self.zoom(1, e.x, e.y))
        c.bind("<Button-5>", lambda e: self.zoom(-1, e.x, e.y))

    def center(self, h):
        x, y = hex_to_pixel(h[0], h[1], self.size, self.doc.pointy)
        return x + self.origin[0], y + self.origin[1]

    def hex_at(self, x, y):
        h = pixel_to_hex(x - self.origin[0], y - self.origin[1], self.size,
                         self.doc.pointy)
        return h if h in self.doc.view_set else None

    def show(self, lid):
        """Draw Level `lid` at the Scale and place on screen, fitted to the hexes the
        main map fits to (below the top Scale, the big hex dived into)."""
        c, doc = self.canvas, self.doc
        c.delete("all")
        w, h = int(c.cget("width")), int(c.cget("height"))   # the dialog doesn't resize
        pointy = doc.pointy
        x0, y0, x1, y1 = grid_bounds(doc.focus_hexes(), 1.0, pointy)
        m = 16
        self.size = max(MIN_SIZE, min(MAX_SIZE, (w - 2 * m) / max(1e-6, x1 - x0),
                                      (h - 2 * m) / max(1e-6, y1 - y0)))
        self.origin = [w / 2.0 - (x0 + x1) / 2.0 * self.size,
                       h / 2.0 - (y0 + y1) / 2.0 * self.size]
        fills = doc.level_fills(lid)
        around = doc.context_hexes()
        corners = corner_offsets(self.size, pointy)
        gap = 1 if self.size >= 4 else 0
        for hx in doc.view_order:
            v = fills.get(hx)
            color = theme.MAP_BG if v in (AIR, VOID) else (v or CELL)
            if hx in around:
                color = blend(color, theme.MAP_BG, AROUND_AMOUNT)
            cx, cy = self.center(hx)
            c.create_polygon([p for dx, dy in corners for p in (cx + dx, cy + dy)], fill=color,
                             outline=theme.MAP_BG if gap else color, width=max(1, gap),
                             tags=("hex",))
        # The links already there: a dot near each linked hex's top, in its marker's
        # color (hollow at the far end of a one-way link).
        r = max(2.0, self.size * 0.16)
        for hx, cell in doc.layers.get((lid, doc.sheet.scale), {}).items():
            if not cell.links or hx not in doc.view_set:
                continue
            for i, link in enumerate(cell.links[:3]):
                cx, cy = self.center(hx)
                cx += (0.36 - 0.36 * i) * self.size
                cy -= 0.56 * self.size
                color = link.color or LINK_MARK
                hollow = link.way == LINK_IN or link.color is None
                c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color,
                              fill=theme.MAP_BG if hollow else color, width=1.5, tags=("mark",))

    def mark(self, h, tag, color):
        """Outline hex h (the one chosen, or the hex being linked)."""
        c = self.canvas
        c.delete(tag)
        if h is None or h not in self.doc.view_set:
            return
        cx, cy = self.center(h)
        corners = corner_offsets(self.size * 0.92, self.doc.pointy)
        c.create_polygon([p for dx, dy in corners for p in (cx + dx, cy + dy)], fill="",
                         outline=color, width=2, tags=(tag,))

    # ------------------------------------------------------------ pan, zoom, choose
    def _on_press(self, e):
        self._press = (e.x, e.y, False)

    def _on_drag(self, e):
        if self._press is None:
            return
        x, y, moving = self._press
        if not moving and abs(e.x - x) + abs(e.y - y) < DRAG:
            return
        self.canvas.move("all", e.x - x, e.y - y)
        self.origin[0] += e.x - x
        self.origin[1] += e.y - y
        self._press = (e.x, e.y, True)

    def _on_release(self, e):
        press, self._press = self._press, None
        if press is not None and not press[2]:
            h = self.hex_at(e.x, e.y)
            if h is not None:
                self.on_choose(h)

    def zoom(self, steps, x, y):
        f = ZOOM_STEP ** steps
        new = max(MIN_SIZE, min(MAX_SIZE, self.size * f))
        f = new / self.size
        if abs(f - 1.0) < 1e-9:
            return
        self.canvas.scale("all", x, y, f, f)
        self.size = new
        self.origin = [x + (self.origin[0] - x) * f, y + (self.origin[1] - y) * f]


class LinkDialog(Dialog):
    """Choose the far end of a new link and which way it goes. The result is
    (far end, way): the far end is ((level id, scale), (q, r)), the way LINK_BOTH,
    LINK_OUT (from this hex to the chosen one) or LINK_IN (from the chosen one to this
    hex)."""

    def __init__(self, parent, app, h):
        px = app.px
        super().__init__(parent, "Portal from this hex", px)
        self.app = app
        doc = self.doc = app.doc
        self.h = h
        self.scale = doc.sheet.scale
        here = doc.sheet.level
        self.levels = list(doc.levels)
        i = doc.level_index(here)
        # The Level below is suggested (stairs down), or this one if it is the only one.
        below = i + 1 if i + 1 < len(self.levels) else (i - 1 if i else 0)
        self.chosen = None
        g = self.body
        g.columnconfigure(1, weight=1)
        where = doc.level(here).name + (f", {doc.scale_name()}" if self.scale else "")
        mode = self.mode = app.coord_mode_var.get()
        name = label_text(h, mode, doc.pointy).replace(",", ", ")
        ttk.Label(g, text=f"A portal from hex ({name}) on {where} to:").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, px(8)))
        self.advanced_var = tk.BooleanVar(value=bool(app.settings.get("link_dialog_advanced")))
        ttk.Checkbutton(g, text="Advanced view", variable=self.advanced_var,
                        command=self._toggle_view).grid(row=0, column=2, sticky="e",
                                                        pady=(0, px(8)))
        ttk.Label(g, text="Level").grid(row=1, column=0, sticky="w", padx=(0, px(10)),
                                        pady=px(3))
        self.level_cb = ttk.Combobox(g, values=[lv.name for lv in self.levels],
                                     state="readonly", width=26)
        self.level_cb.current(below)
        self.level_cb.grid(row=1, column=1, columnspan=2, sticky="w", pady=px(3))
        self.level_cb.bind("<<ComboboxSelected>>", lambda e: self._level_changed())

        # The basic view: the simplified map.
        self.basic = ttk.Frame(g)
        self.map = LinkMap(self.basic, app, px(440), px(300), self._choose)
        self.map.canvas.pack()
        self.chosen_label = ttk.Label(self.basic, text="", wraplength=px(440), justify="left")
        self.chosen_label.pack(anchor="w", pady=(px(4), 0))
        Description(self.basic, None, "link.help", wrap=px(440),
                    text="Click a hex to choose it.",
                    more="Drag to move the map, scroll to zoom. The white outline is the hex "
                         "the portal starts from.").pack(anchor="w", fill="x")

        # The advanced view: the coordinates in one box.
        self.advanced = ttk.Frame(g)
        ttk.Label(self.advanced, text="Hex").grid(row=0, column=0, sticky="w",
                                                  padx=(0, px(10)), pady=px(3))
        self.coords_var = tk.StringVar(value=label_text(h, mode, doc.pointy)
                                       .replace(",", ", "))
        self.coords = ttk.Entry(self.advanced, textvariable=self.coords_var, width=14)
        self.coords.grid(row=0, column=1, sticky="w", pady=px(3))
        ttk.Label(self.advanced, text=f"{COORD_HINTS[mode]}, as the View section's labels",
                  style="Hint.TLabel").grid(row=0, column=2, sticky="w", padx=(px(8), 0))
        Description(self.advanced, None, "link.place", wrap=px(420),
                    text="This hex's own place is suggested (stairs straight down, say).",
                    more="Every Level has the same grid.").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(px(4), 0))

        # One way or both, in either view.
        ways = ttk.Frame(g)
        ways.grid(row=3, column=0, columnspan=3, sticky="w", pady=(px(10), 0))
        self.one_way_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(ways, text="One-way portal?", variable=self.one_way_var,
                        command=self._sync_ways).pack(anchor="w")
        self.way_var = tk.StringVar(value=LINK_OUT)
        self.way_buttons = []
        for value, text in ((LINK_OUT, "From this hex to the chosen one"),
                            (LINK_IN, "From the chosen one to this hex")):
            b = ttk.Radiobutton(ways, text=text, value=value, variable=self.way_var)
            b.pack(anchor="w", padx=(px(20), 0))
            self.way_buttons.append(b)
        self.error = ttk.Label(g, text="", style="Warn.TLabel")
        self.error.grid(row=4, column=0, columnspan=3, sticky="w", pady=(px(4), 0))
        self.add_button("Cancel", self.cancel)
        self.add_button("Make portal", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())
        self._sync_ways()
        self._sync_view()

    def show(self):
        """Open the dialog; the main map holds still meanwhile (7.19)."""
        mv = self.app.map_view
        mv.freeze()
        try:
            return super().show()
        finally:
            mv.thaw()

    # ------------------------------------------------------------ views
    def _level(self):
        return self.levels[max(0, self.level_cb.current())].id

    def _toggle_view(self):
        self.app.settings.set("link_dialog_advanced", self.advanced_var.get())
        self.app.settings.save()
        self._sync_view()

    def _sync_view(self):
        advanced = self.advanced_var.get()
        self.basic.grid_forget()
        self.advanced.grid_forget()
        self.error.configure(text="")
        if advanced:
            self.advanced.grid(row=2, column=0, columnspan=3, sticky="w", pady=(self.px(6), 0))
            take_typing(self.coords)
        else:
            self.basic.grid(row=2, column=0, columnspan=3, sticky="nsew", pady=(self.px(6), 0))
            self._level_changed()

    def _sync_ways(self):
        for b in self.way_buttons:
            b.state(["!disabled"] if self.one_way_var.get() else ["disabled"])

    def _level_changed(self):
        """Draw the chosen Level; another Level's same hex is chosen to start with."""
        if self.advanced_var.get():
            return
        lid = self._level()
        self.map.show(lid)
        self.chosen = None if lid == self.doc.sheet.level else self.h
        self.map.mark(self.h, "here", "#ffffff")   # solid (9.19), as the chosen one
        self._choose(self.chosen)

    def _choose(self, h):
        self.chosen = h
        self.map.mark(h, "chosen", SELECT)   # as the selection on the main map
        self.error.configure(text="")
        if h is None:
            self.chosen_label.configure(text="Click a hex on the map.", foreground=theme.MUTED)
            return
        end = ((self._level(), self.scale), h)
        self.chosen_label.configure(text=f"Chosen: {self.app.link_text(end)}", foreground="")

    # ------------------------------------------------------------ result
    def ok(self):
        if self.advanced_var.get():
            h, problem = parse_coords(self.coords_var.get(), self.mode, self.doc.pointy)
            if problem:
                self.error.configure(text=problem)
                return
        else:
            h = self.chosen
            if h is None:
                self.error.configure(text="Click the hex the portal leads to on the map.")
                return
        if not self.doc.hex_exists(self.scale, h):
            col, row = axial_to_offset(h[0], h[1], self.doc.pointy)
            self.error.configure(text=f"Hex ({h[0]}, {h[1]}) isn't on the map "
                                      f"(offset {col}, {row}).")
            return
        end = ((self._level(), self.scale), h)
        if end == (self.doc.sheet.layer, self.h):
            self.error.configure(text="Choose another hex: a portal can't lead from a hex to itself.")
            return
        way = self.way_var.get() if self.one_way_var.get() else LINK_BOTH
        self.result = (end, way)
        self.close()
