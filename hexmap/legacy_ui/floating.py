"""Panels that float over the map like the hover window (7.25).

A `Spot` is where a floating thing sits: its distance from the nearer side (left or
right) and the nearer edge (top or bottom) of the map, so it keeps to that corner
when the window changes size and grows away from it when its content does. It is
always kept inside the map. The hover window (drawn on the map canvas) and every
`Floater` share it, and their places are remembered in the settings.

A `Floater` is an ordinary frame placed over the map canvas, not a window of its
own, so it stays on top in full screen on every system (as Stage 4's column over
the map did). Its header has its name, a grip and, on the right, room for buttons.
"""

import tkinter as tk

from .icon_images import icon_image, scale_of
from .symbols import SymbolButton
from . import theme

SIDES = ("left", "right", "center")
EDGES = ("top", "bottom")
MARGIN = 12      # design pixels between a floating panel and the map's edge
GAP = 8          # between panels stacked at their default places
STASH_TIP = "Stash: hide it, with a button at the top of the left panel to bring it back"


class Spot:
    """`x` is measured from the left or right side (`side`), or from the centre
    for "center" (only default places use it); `y` from the top or bottom
    (`anchor`). Both are in screen pixels."""

    def __init__(self, x=0.0, y=0.0, side="left", anchor="top"):
        self.x, self.y = float(x), float(y)
        self.side = side if side in SIDES else "left"
        self.anchor = anchor if anchor in EDGES else "top"

    @classmethod
    def from_dict(cls, d, default):
        """A spot from the settings. Stage 6 saved the hover window's place without a
        side (it was always from the left); anything unreadable gives `default`."""
        if not isinstance(d, dict):
            return default.copy()
        try:
            x, y = float(d.get("x", default.x)), float(d.get("y", default.y))
        except (TypeError, ValueError):
            return default.copy()
        anchor = d.get("anchor") if d.get("anchor") in EDGES else default.anchor
        return cls(x, y, d.get("side", "left"), anchor)

    @classmethod
    def at(cls, left, top, w, h, cw, ch, keep_top=False):
        """The spot of a w x h box dropped at (left, top) in a cw x ch map: kept
        inside, and measured from the nearer side and edge (from the top always with
        `keep_top`, for a panel that reaches down to the bottom)."""
        left = min(max(0.0, left), max(0.0, cw - w))
        top = min(max(0.0, top), max(0.0, ch - h))
        if left + w / 2 > cw / 2:
            side, x = "right", cw - left - w
        else:
            side, x = "left", left
        if top + h / 2 > ch / 2 and not keep_top:
            anchor, y = "bottom", ch - top - h
        else:
            anchor, y = "top", top
        return cls(x, y, side, anchor)

    def copy(self):
        return Spot(self.x, self.y, self.side, self.anchor)

    def box(self, cw, ch, w, h):
        """(left, top) of a w x h box at this spot in a cw x ch map, kept inside."""
        if self.side == "left":
            left = self.x
        elif self.side == "right":
            left = cw - self.x - w
        else:
            left = (cw - w) / 2 + self.x
        top = self.y if self.anchor == "top" else ch - self.y - h
        left = min(max(0.0, left), max(0.0, cw - w))
        top = min(max(0.0, top), max(0.0, ch - h))
        return left, top

    def to_dict(self):
        return {"x": round(self.x), "y": round(self.y), "anchor": self.anchor, "side": self.side}

    def __eq__(self, other):
        return isinstance(other, Spot) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"Spot({self.to_dict()})"


def draw_grip(canvas, cx, cy, px, tags=(), bg=None):
    """The grip (icon grip-row: six dots in two rows of three), centred on (cx, cy), on
    `bg` (the canvas's color unless given): the hover window's and the floating panels'
    headers."""
    return canvas.create_image(cx, cy, tags=tags, image=icon_image(
        "grip-row", scale_of(px), master=canvas, bg=bg or canvas.cget("bg")))


def draw_resize_corner(canvas, px):
    """The corner to drag a size by (icon resize-corner, in a 14-pixel square): the
    pop-outs', S7-128, and Annotate's toolbar's, 9.04."""
    canvas.create_image(px(7), px(7), image=icon_image("resize-corner", scale_of(px),
                                                       master=canvas, bg=canvas.cget("bg")))


class Floater:
    """A panel floating over the map. `key` names its place in the settings
    ("floating"); `title` is shown in its header. `width` (design pixels) fixes its
    width, else the content's is used. A `fill` panel reaches from its top down to the
    map's bottom margin (Annotate's hex details). `default` is the Spot it has until
    it is dragged; `stack_below` (another Floater) moves a default place down below
    that panel while both are at their default places. `side_grip` puts a slim grip
    at the left instead of a header across the top (the Level and Scale bar). Content
    goes in `body`; header buttons go in `tools`: close (`on_close`) and stash (`on_stash`,
    7.27). `on_moved()` runs after each drag step.

    A pop-out (7.28) passes its own `frame`, already full: the header is then packed
    at its top only while it floats (`show_header`), and `resizable` adds a corner to
    drag its size by; the size is kept with its place."""

    def __init__(self, app, key, title, width=None, fill=False, default=None,
                 side_grip=False, on_close=None, on_stash=None, frame=None, resizable=False):
        px = app.px
        self.app, self.key, self.title = app, key, title
        self.width, self.fill = width, fill
        self.default = default or Spot(px(MARGIN), px(MARGIN), "right", "top")
        saved = (app.settings.get("floating") or {}).get(key)
        # None while the panel is at its default place (which can follow stack_below).
        self.spot = Spot.from_dict(saved, self.default) if isinstance(saved, dict) else None
        self.size = None   # (w, h) once a resizable panel has been sized by hand
        if resizable and isinstance(saved, dict):
            try:
                self.size = (max(1, int(saved["w"])), max(1, int(saved["h"])))
            except (KeyError, TypeError, ValueError):
                pass
        self.stack_below = None
        self.on_moved = None
        self.fixed = False   # True while a pop-out is a separate window (7.28): no dragging
        self.min_width = 0   # a pop-out starts as wide as its panel (screen pixels)
        self.visible = False
        self.rect = (0, 0, 0, 0)
        self._drag = None
        if hasattr(app, "floaters"):   # View > Reset Panel Layout puts them all back (8.01)
            app.floaters.append(self)

        own = frame is None
        f = self.frame = frame if not own else tk.Frame(app.body, bg=theme.PANEL)
        f.configure(highlightthickness=1, highlightbackground=theme.BORDER)
        head = self.header = tk.Frame(f, bg=theme.BUTTON, cursor="fleur")
        self.tools = tk.Frame(head, bg=theme.BUTTON)
        if side_grip:
            head.pack(side="left", fill="y")
            grip = tk.Canvas(head, width=px(14), height=px(22), bg=theme.BUTTON,
                             highlightthickness=0, bd=0, cursor="fleur")
            grip.pack(side="top", expand=True)
            # The dots stand in a column here: two columns of three (icon grip-column).
            grip.create_image(px(7), px(11), image=icon_image("grip-column", scale_of(px),
                                                              master=grip, bg=theme.BUTTON))
            self.tools.pack(side="bottom")
            handles = (head, grip)
            self.label = None
        else:
            if own:
                head.pack(side="top", fill="x")
            self.label = tk.Label(head, text=title.upper(), bg=theme.BUTTON, fg=theme.MUTED,
                                  font=app.fonts.header, cursor="fleur")
            self.label.pack(side="left", padx=(px(10), 0), pady=px(2))
            self.tools.pack(side="right", padx=(0, px(4)))
            grip = self.grip = tk.Canvas(head, width=px(20), height=px(14), bg=theme.BUTTON,
                                         highlightthickness=0, bd=0, cursor="fleur")
            draw_grip(grip, px(10), px(7), px)
            grip.pack(side="right", padx=(0, px(6)))
            handles = (head, self.label, grip)
        if on_close is not None:
            self.close_button = SymbolButton(self.tools, px, "close", on_close, "Close")
            self.close_button.pack(side="right")
        if on_stash is not None:
            self.stash_button = SymbolButton(self.tools, px, "stash", on_stash, STASH_TIP)
            self.stash_button.pack(side="right" if self.label is not None else "bottom")
        if own:
            self.body = tk.Frame(f, bg=theme.PANEL)
            self.body.pack(side="left" if side_grip else "top", fill="both", expand=True)
        else:
            self.body = f
            f.configure(highlightthickness=0)   # its border shows only while it floats
        for w in handles:
            w.bind("<ButtonPress-1>", self._press)
            w.bind("<B1-Motion>", self._motion)
            w.bind("<ButtonRelease-1>", self._release)
        # Kept inside the map, by its corner, as the window changes size.
        app.map_view.canvas.bind("<Configure>", lambda e: self.layout(), add="+")
        self.corner = None
        if resizable:
            # The corner to drag the size by, drawn as three short diagonal lines.
            c = self.corner = tk.Canvas(f, width=px(14), height=px(14), bg=theme.PANEL,
                                        highlightthickness=0, bd=0, cursor="bottom_right_corner")
            draw_resize_corner(c, px)
            c.bind("<ButtonPress-1>", self._size_press)
            c.bind("<B1-Motion>", self._size_motion)
            c.bind("<ButtonRelease-1>", self._release)

    def add_tool(self, symbol, command, tip):
        """Another header button, left of the others."""
        b = SymbolButton(self.tools, self.app.px, symbol, command, tip)
        b.pack(side="right")
        return b

    def show_header(self, shown):
        """For a pop-out's own frame: its header goes on top while it is out."""
        if shown:
            if self.header.winfo_manager() != "pack":
                first = self.frame.pack_slaves()
                self.header.pack(side="top", fill="x", **({"before": first[0]} if first else {}))
            self.frame.configure(highlightthickness=1)
        else:
            self.header.pack_forget()
            self.frame.configure(highlightthickness=0)

    # ------------------------------------------------------------ showing
    def show(self):
        if not self.visible:
            self.visible = True
            self.layout()
            self.frame.lift()
        else:
            self.layout()

    def hide(self):
        self.visible = False
        self.frame.place_forget()
        if self.corner is not None:
            self.corner.place_forget()

    def _map_size(self):
        c = self.app.map_view.canvas
        return max(1, c.winfo_width()), max(1, c.winfo_height())

    def current_spot(self):
        """Where the panel is: its own place, or its default one (below stack_below
        while that panel is shown at its own default place)."""
        if self.spot is not None:
            return self.spot
        spot = self.default.copy()
        above = self.stack_below
        if (above is not None and above.visible and above.spot is None
                and spot.anchor == "top" and above.default.anchor == "top"):
            spot.y = above.rect[3] + self.app.px(GAP)
        return spot

    def layout(self):
        """Place the panel at its spot, kept inside the map."""
        if not self.visible:
            return
        px = self.app.px
        self.frame.update_idletasks()   # sizes waiting to be worked out, the map's too
        cw, ch = self._map_size()
        m = px(MARGIN)
        w = min(cw, px(self.width) if self.width else
                max(self.min_width, self.frame.winfo_reqwidth()))
        spot = self.current_spot()
        if self.size is not None:   # sized by hand: kept, but never bigger than the map
            w, h = min(cw, self.size[0]), min(ch, self.size[1])
            left, top = spot.box(cw, ch, w, h)
        elif self.fill:
            # From its top down to the bottom margin, and never shorter than its least.
            low = self._least_height(ch)
            top = min(max(0.0, spot.y), max(0.0, ch - low))
            h = max(low, ch - top - m)
            left = spot.box(cw, ch, w, h)[0]
        else:
            h = min(self.frame.winfo_reqheight(), max(px(80), ch - 2 * m))
            left, top = spot.box(cw, ch, w, h)
        self.rect = (left, top, left + w, top + h)
        self.frame.place(in_=self.app.map_view.canvas, x=round(left), y=round(top),
                         width=round(w), height=round(h))
        if self.corner is not None:
            self.corner.place(relx=1.0, rely=1.0, anchor="se")
            tk.Misc.lift(self.corner)   # a canvas's own lift() raises items, not the widget

    # ------------------------------------------------------------ dragging
    def _press(self, e):
        if self.fixed:
            return
        self.frame.lift()
        self._drag = (e.x_root, e.y_root, self.rect[0], self.rect[1])

    def _motion(self, e):
        if self._drag is not None and self._drag[0] != "size":
            x0, y0, left, top = self._drag
            self.move_to(left + e.x_root - x0, top + e.y_root - y0)

    def _release(self, e):
        if self._drag is not None:
            self._drag = None
            self.save()

    def _size_press(self, e):
        self.frame.lift()
        x0, y0, x1, y1 = self.rect
        self._drag = ("size", e.x_root, e.y_root, x1 - x0, y1 - y0)

    def _size_motion(self, e):
        if self._drag is None or self._drag[0] != "size":
            return
        _kind, x, y, w, h = self._drag
        px = self.app.px
        self.resize(max(px(160), w + e.x_root - x), max(px(100), h + e.y_root - y))

    def resize(self, w, h):
        """Give the panel a size of its own (its top left corner stays put)."""
        x0, y0, _x1, _y1 = self.rect
        cw, ch = self._map_size()
        self.size = (round(min(w, cw - x0)), round(min(h, ch - y0)))
        self.spot = Spot.at(x0, y0, self.size[0], self.size[1], cw, ch)
        self.layout()

    def reset(self):
        """Back to its default place and size (not remembered until dragged again)."""
        self.spot, self.size = None, None
        self.layout()

    def _least_height(self, ch):
        return min(ch, self.app.px(220))

    def move_to(self, left, top):
        """Move the panel's top left corner to (left, top) on the map (kept inside)."""
        cw, ch = self._map_size()
        x0, y0, x1, y1 = self.rect
        # A panel reaching down to the bottom shortens as it goes down, to its least.
        h = self._least_height(ch) if self.fill else y1 - y0
        self.spot = Spot.at(left, top, x1 - x0, h, cw, ch, keep_top=self.fill)
        self.layout()
        if self.on_moved is not None:
            self.on_moved()

    def save(self):
        """Remember the panel's place (written with the other settings)."""
        places = dict(self.app.settings.get("floating") or {})
        if self.spot is not None:
            places[self.key] = self.spot.to_dict()
            if self.size is not None:
                places[self.key].update(w=self.size[0], h=self.size[1])
        self.app.settings.set("floating", places)
