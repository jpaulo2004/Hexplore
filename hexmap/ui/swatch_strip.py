"""The toolbar's strips. `Strip` is a row of items that scrolls sideways; the swatch
strip (Air and Void, 7.17, then the active palette's colors and photos) is one, and the
Icon Stamp's icon strip (8.09) another. Pointing at a swatch names it, with its color
code and tags, in the status bar (and, in Annotate's strip, where there is no status
bar, in a tooltip)."""

import math
import tkinter as tk

from ..colors import CANVAS_BG
from ..palettes import SPECIAL_SWATCHES
from ..photos import AIR, PhotoFill, is_special
from .symbols import SymbolButton
from .theme import FG, MUTED, TOOLBAR
from .widgets import Chevron, Tooltip

AIR_MARK = "#8fc1e3"    # the sky blue of Air's symbol
VOID_MARK = "#6b7280"   # the grey rim of Void's
SPECIAL_HINTS = {"air": "see-through: shows the Levels below, or the next one down faded",
                 "void": "a hole: the bare background, hiding the Levels below"}


def hex_points(cx, cy, r):
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 30)
        pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return pts


def special_color(fill):
    """The color that stands for Air or Void where one color is needed (the hover
    outline while painting with it, the color picker's start)."""
    return AIR_MARK if fill == AIR else VOID_MARK


def draw_special(canvas, fill, cx, cy, r, tags=()):
    """Air's or Void's symbol: a dashed sky-blue hex with two wind lines for Air, a
    black hex with a grey rim and a smaller rim inside (a hole) for Void."""
    if fill == AIR:
        canvas.create_polygon(hex_points(cx, cy, r), fill="", outline=AIR_MARK, width=1.5,
                              dash=(3, 2), tags=tags)
        for dy, a, b in ((-0.22, -0.5, 0.35), (0.2, -0.3, 0.5)):
            canvas.create_line(cx + a * r, cy + dy * r, cx + b * r, cy + dy * r,
                               fill=AIR_MARK, width=1.5, capstyle="round", tags=tags)
    else:
        canvas.create_polygon(hex_points(cx, cy, r), fill=CANVAS_BG, outline=VOID_MARK,
                              width=1.5, tags=tags)
        canvas.create_polygon(hex_points(cx, cy, r * 0.5), fill="", outline=VOID_MARK,
                              width=1, tags=tags)


def swatch_text(doc, sw):
    """A swatch for the status bar: its name, color code (or "photo") and tags."""
    if is_special(sw.fill):
        return f"{sw.name}  ({SPECIAL_HINTS[sw.fill]})"
    kind = "photo" if isinstance(sw.fill, PhotoFill) else sw.fill
    text = f"{sw.name}  ({kind})" if sw.name else kind
    tags = [doc.tags[t].name for t in sw.tags if t in doc.tags]
    return text + ("    tags: " + ", ".join(tags) if tags else "")


class StripTooltip(Tooltip):
    """A tooltip that follows the pointer from item to item of a strip."""

    def __init__(self, strip):
        super().__init__(strip.canvas, "")
        self.strip = strip
        self._index = None

    def current_text(self):
        return self.strip.text_at(self._index) if self._index is not None else ""

    def moved(self, index):
        if index != self._index:
            self._index = index
            self._leave()
            if index is not None:
                self._job = self.widget.after(self.DELAY, self._show)


class Strip(tk.Frame):
    """A toolbar strip of items in a row that scrolls sideways (mouse wheel or the arrows)
    when they don't all fit, with an optional + hexagon at the far right that stays in
    view (8.08). Subclasses say what the items are and draw them; the items may differ
    in width (the Tag brush's chips, 8.11). Pointing at an item names it in the status
    bar, or with `tooltips` (Annotate's strips: it has no status bar) in a tooltip.

    The strip asks for the width of its items, at most `max_width`, so the + follows the
    last item; where there isn't room it gets less, and scrolls."""

    GAP = 2

    def __init__(self, parent, app, tooltips=False, on_add=None, add_tip="", max_width=None):
        super().__init__(parent, bg=TOOLBAR)
        self.app = app
        px = app.px
        self.s = px(24)
        self.max_width = max_width
        self._spans = []   # (left, right) of each item on the canvas
        self.plus = None
        if on_add is not None:
            self.plus = SymbolButton(self, px, "plushex", on_add, add_tip, bg=TOOLBAR,
                                     size=self.s)
            self.plus.pack(side="right", padx=(px(4), 0))
        self.left = Chevron(self, px(14), "left", bg=TOOLBAR)
        self.canvas = tk.Canvas(self, height=self.s, bg=TOOLBAR, highlightthickness=0, bd=0,
                                width=px(120), cursor="hand2")
        self.right = Chevron(self, px(14), "right", bg=TOOLBAR)
        self.canvas.pack(side="left", fill="x", expand=True)
        self.left.bind("<Button-1>", lambda e: self.canvas.xview_scroll(-3, "units"))
        self.right.bind("<Button-1>", lambda e: self.canvas.xview_scroll(3, "units"))
        c = self.canvas
        c.configure(xscrollincrement=self.s + self.GAP)
        c.bind("<Configure>", lambda e: self._update_arrows())
        c.bind("<Button-1>", self._click)
        c.bind("<Motion>", self._motion)
        c.bind("<Leave>", lambda e: app.update_status_left())
        c.bind("<MouseWheel>", lambda e: c.xview_scroll(-1 if e.delta > 0 else 1, "units"))
        c.bind("<Button-4>", lambda e: c.xview_scroll(-1, "units"))
        c.bind("<Button-5>", lambda e: c.xview_scroll(1, "units"))
        self._arrows = False
        self.tooltip = StripTooltip(self) if tooltips else None

    # ------------------------------------------------ for subclasses
    def items(self):
        return []

    def draw_item(self, i, item, x, tag):
        """Draw item i with its left edge at x, its canvas items tagged `tag`; return
        its width."""
        return self.s

    def text(self, item):
        """What pointing at an item says."""
        return ""

    def pick(self, i, item):
        """A click on item i."""

    # ------------------------------------------------ drawing and scrolling
    def redraw(self):
        c = self.canvas
        c.delete("all")
        self._spans = []
        x = self.GAP
        for i, item in enumerate(self.items()):
            w = self.draw_item(i, item, x, f"it{i}")
            self._spans.append((x, x + w))
            x += w + self.GAP
        c.configure(scrollregion=(0, 0, max(1, x), self.s),
                    width=max(1, min(x, self.max_width or x)))
        self._update_arrows()

    def _hex_scaled(self, x, size, k):
        return hex_points(x + size / 2.0, size / 2.0, size * k)

    def _update_arrows(self):
        c = self.canvas
        total = c.bbox("all")
        need = bool(total) and total[2] > c.winfo_width() + 2
        if need and not self._arrows:
            self.left.pack(side="left", before=self.canvas)
            self.right.pack(side="left", after=self.canvas)
        elif not need and self._arrows:
            self.left.pack_forget()
            self.right.pack_forget()
            c.xview_moveto(0)
        self._arrows = need

    def _index_at(self, x):
        x = self.canvas.canvasx(x)
        for i, (a, b) in enumerate(self._spans):
            if a <= x < b + self.GAP:
                return i
        return None

    def _index(self, e):
        return self._index_at(e.x)

    def show_index(self, i):
        """Scroll so item i is in view (Shift+wheel on the map picks swatches)."""
        if not 0 <= i < len(self._spans):
            return
        c = self.canvas
        step = int(c.cget("xscrollincrement")) or 1
        left = c.canvasx(0)
        right = left + c.winfo_width()
        a, b = self._spans[i]
        if a < left:
            c.xview_scroll(-int(math.ceil((left - a) / step)), "units")
        elif b > right:
            c.xview_scroll(int(math.ceil((b - right) / step)), "units")

    def text_at(self, i):
        items = self.items()
        return self.text(items[i]) if i is not None and i < len(items) else ""

    def _click(self, e):
        i = self._index(e)
        if i is not None:
            self.pick(i, self.items()[i])

    def _motion(self, e):
        i = self._index(e)
        if self.tooltip is not None:
            self.tooltip.moved(i)
        if i is not None:
            self.app.status_var.set(self.text_at(i))


class SwatchStrip(Strip):
    """Air and Void (7.17), then the active palette's colors and photos."""

    def __init__(self, parent, app, tooltips=False, on_add=None, max_width=None):
        super().__init__(parent, app, tooltips, on_add, "Add a swatch to this palette",
                         max_width)
        self.palette = None
        self._images = []

    def set_palette(self, palette):
        self.palette = palette
        self.redraw()

    def items(self):
        """What the strip shows, in order: Air and Void, then the palette's swatches."""
        return list(SPECIAL_SWATCHES) + (self.palette.swatches if self.palette else [])

    def redraw(self):
        self._images = []
        super().redraw()

    def draw_item(self, i, sw, x, tag):
        c, s = self.canvas, self.s
        current, link = self.app.current_fill, self.app.current_link
        # The swatch painting links to (a custom color marks swatches of its color).
        special = is_special(sw.fill)
        active = (self.palette.id, sw.id) == link if link and not special else \
            sw.fill == current
        if active:
            c.create_polygon(self._hex_scaled(x, s, 0.48), fill="", outline=FG, width=2,
                             tags=(tag,))
        if special:
            draw_special(c, sw.fill, x + s / 2, s / 2, s * (0.32 if active else 0.4), (tag,))
        elif isinstance(sw.fill, PhotoFill):
            img = self.app.photos.thumb(sw.fill, int(s * (0.7 if active else 0.85)))
            if img is not None:
                self._images.append(img)
                c.create_image(x + s / 2, s / 2, image=img, tags=(tag,))
            else:
                c.create_polygon(self._hex_scaled(x, s, 0.32 if active else 0.42),
                                 fill=sw.fill.avg, outline=MUTED, tags=(tag,))
        else:
            c.create_polygon(self._hex_scaled(x, s, 0.32 if active else 0.42), fill=sw.fill,
                             outline="", tags=(tag,))
        return s

    def text(self, sw):
        return swatch_text(self.app.doc, sw)

    def pick(self, i, sw):
        # Air and Void link the hex to no swatch.
        self.app.set_fill(sw.fill, None if is_special(sw.fill) else (self.palette.id, sw.id))
