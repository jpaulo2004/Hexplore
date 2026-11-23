"""Reusable widgets: scrolling frames, collapsible panels and sections, and the
small images (checkboxes, color swatches) the app draws for itself."""

import math
import tkinter as tk
from tkinter import ttk

from . import theme
from .drag_reorder import THRESHOLD
from .theme import ACCENT, BG, BORDER, FIELD, MUTED, PANEL


# ---------------------------------------------------------------------------
# Pixel-drawn images. Tk photo images start out transparent; spans of pixels
# are filled with put(color, to=rect), which is quick even in pure Python.
# ---------------------------------------------------------------------------
def _hex_span(y, size, radius):
    """Horizontal extent of a pointy-top hexagon at pixel row y (or None)."""
    c = size / 2.0
    dy = abs(y + 0.5 - c)
    if dy > radius:
        return None
    half = min(radius * math.sqrt(3) / 2.0, (radius - dy) * math.sqrt(3))
    x0, x1 = int(round(c - half)), int(round(c + half))
    return (x0, x1) if x1 > x0 else None


def swatch_image(size, color, hollow=False):
    """A small hexagon in `color`; hollow draws only a ring (an inherited color)."""
    img = tk.PhotoImage(width=size, height=size)
    outer = size * 0.48
    inner = outer - max(2, size // 6)
    for y in range(size):
        span = _hex_span(y, size, outer)
        if span is None:
            continue
        hole = _hex_span(y, size, inner) if hollow else None
        if hole is None:
            img.put(color, to=(span[0], y, span[1], y + 1))
        else:
            if hole[0] > span[0]:
                img.put(color, to=(span[0], y, hole[0], y + 1))
            if span[1] > hole[1]:
                img.put(color, to=(hole[1], y, span[1], y + 1))
    return img


def blank_image(size):
    return tk.PhotoImage(width=size, height=size)


def _thick_line(img, color, x0, y0, x1, y1, width):
    steps = max(abs(x1 - x0), abs(y1 - y0)) * 2 + 1
    for i in range(int(steps) + 1):
        t = i / steps
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        xi, yi = int(x - width / 2.0 + 0.5), int(y - width / 2.0 + 0.5)
        img.put(color, to=(xi, yi, xi + width, yi + width))


def checkbox_images(size):
    """Images for the tag checklist: off, on, mixed (some selected hexes) and
    implied (not assigned, but a child tag is)."""
    def box(fill, border):
        img = tk.PhotoImage(width=size, height=size)
        img.put(border, to=(0, 0, size, size))
        img.put(fill, to=(1, 1, size - 1, size - 1))
        return img

    off = box(FIELD, MUTED)
    on = box(ACCENT, ACCENT)
    w = max(2, size // 7)
    _thick_line(on, "#ffffff", size * 0.22, size * 0.52, size * 0.42, size * 0.72, w)
    _thick_line(on, "#ffffff", size * 0.42, size * 0.72, size * 0.78, size * 0.28, w)
    mixed = box(ACCENT, ACCENT)
    m = size // 4
    mixed.put("#ffffff", to=(m, size // 2 - w // 2, size - m, size // 2 - w // 2 + w))
    implied = box(FIELD, MUTED)
    d = max(2, size // 4)
    implied.put(MUTED, to=(size // 2 - d // 2, size // 2 - d // 2,
                           size // 2 - d // 2 + d, size // 2 - d // 2 + d))
    # Rule tags: an outlined check (a rule adds it), a dimmer filled check (kept on the
    # hex) and a cross (blocked on the hex).
    auto = box(FIELD, ACCENT)
    _thick_line(auto, ACCENT, size * 0.22, size * 0.52, size * 0.42, size * 0.72, w)
    _thick_line(auto, ACCENT, size * 0.42, size * 0.72, size * 0.78, size * 0.28, w)
    kept = box("#3a5aa8", "#3a5aa8")
    _thick_line(kept, "#ffffff", size * 0.22, size * 0.52, size * 0.42, size * 0.72, w)
    _thick_line(kept, "#ffffff", size * 0.42, size * 0.72, size * 0.78, size * 0.28, w)
    blocked = box(FIELD, MUTED)
    _thick_line(blocked, MUTED, size * 0.28, size * 0.28, size * 0.72, size * 0.72, w)
    _thick_line(blocked, MUTED, size * 0.28, size * 0.72, size * 0.72, size * 0.28, w)
    return {"off": off, "on": on, "mixed": mixed, "implied": implied, "auto": auto,
            "kept": kept, "blocked": blocked}


class SwatchCache:
    """Hexagon swatch images for tags, shared by every tree in the app."""

    def __init__(self, size):
        self.size = size
        self._images = {}
        self.blank = blank_image(size)

    def get(self, color, hollow=False):
        if not color:
            return self.blank
        key = (color, hollow)
        if key not in self._images:
            self._images[key] = swatch_image(self.size, color, hollow)
        return self._images[key]


# ---------------------------------------------------------------------------
# Chevrons drawn on a tiny canvas
# ---------------------------------------------------------------------------
class Chevron(tk.Canvas):
    def __init__(self, parent, size, direction, bg=PANEL, color=MUTED):
        super().__init__(parent, width=size, height=size, bg=bg, highlightthickness=0, bd=0,
                         cursor="hand2")
        self.size = size
        self.color = color
        self.set(direction)

    def set(self, direction):
        self.delete("all")
        s = self.size
        a, b, m = s * 0.3, s * 0.7, s * 0.5
        pts = {"right": (a, s * 0.2, b, m, a, s * 0.8),
               "left": (b, s * 0.2, a, m, b, s * 0.8),
               "down": (s * 0.2, a, s * 0.8, a, m, b)}[direction]
        self.create_polygon(pts, fill=self.color, outline="")


# ---------------------------------------------------------------------------
# A frame that scrolls vertically when its content is taller than the space
# ---------------------------------------------------------------------------
class ScrollableFrame(tk.Frame):
    """A frame whose content scrolls (mouse wheel and a scrollbar shown when needed).
    With stretch, the content is at least as tall as the frame, so a part of it that
    expands (the pop-up's notes) fills the window while there is room."""

    # One wheel handler per Tk interpreter serves every scrollable frame, so frames
    # in windows that open and close (the details pop-up) don't pile up handlers.
    _live = []

    def __init__(self, parent, bg, padding, stretch=False, height=None):
        super().__init__(parent, bg=bg)
        self.stretch = stretch
        # `height` is what it asks for when its parent doesn't decide (8.06: Hex details'
        # sections ask for little, so the form fits the panel and scrolls inside it).
        self._canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, width=1,
                                 **({"height": height} if height is not None else {}))
        self._vbar = ttk.Scrollbar(self, orient="vertical", command=self._canvas.yview)
        self.inner = ttk.Frame(self._canvas, padding=padding)
        self._window = self._canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self._canvas.configure(yscrollcommand=self._vbar.set)
        self._canvas.pack(side="left", fill="both", expand=True)
        self._bar_shown = False
        # Widgets made elsewhere but packed into `inner` (the sections, 7.26): the wheel
        # over them scrolls this frame too.
        self.members = []
        self.inner.bind("<Configure>", self._on_inner_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)
        ScrollableFrame._live.append(self)
        self.bind("<Destroy>", self._on_destroy, add="+")
        if not int(self.tk.call("info", "exists", "::hexmap_wheel")):
            self.tk.call("set", "::hexmap_wheel", 1)   # marks this interpreter as bound
            self.bind_all("<MouseWheel>", ScrollableFrame._dispatch, add="+")
            self.bind_all("<Button-4>", lambda e: ScrollableFrame._dispatch(e, -1), add="+")
            self.bind_all("<Button-5>", lambda e: ScrollableFrame._dispatch(e, 1), add="+")

    @staticmethod
    def _dispatch(e, direction=None):
        for frame in list(ScrollableFrame._live):
            frame._on_wheel(e, direction)

    def _on_destroy(self, e):
        if e.widget is self and self in ScrollableFrame._live:
            ScrollableFrame._live.remove(self)

    def _on_inner_configure(self, e):
        self._canvas.configure(scrollregion=(0, 0, e.width, e.height),
                               width=self.inner.winfo_reqwidth())
        self._update_bar()

    def _on_canvas_configure(self, e):
        self._canvas.itemconfigure(self._window, width=e.width)
        self._fit_height()
        self._update_bar()

    def _fit_height(self):
        if self.stretch:
            want = max(self._canvas.winfo_height(), self.inner.winfo_reqheight())
            self._canvas.itemconfigure(self._window, height=want)

    def _update_bar(self):
        need = self.inner.winfo_reqheight() > self._canvas.winfo_height() + 1
        if need and not self._bar_shown:
            self._vbar.pack(side="right", fill="y")
            self._bar_shown = True
        elif not need and self._bar_shown:
            self._vbar.pack_forget()
            self._bar_shown = False
            self._canvas.yview_moveto(0)
        if self.stretch:
            self.after_idle(self._fit_height)

    def _wheel_target(self, e):
        try:
            w = self.winfo_containing(e.x_root, e.y_root)
        except (KeyError, tk.TclError):  # the pointer is over a menu or a closed window
            return False
        # A member out of the panel (a pop-out, 7.28) scrolls by itself, not with the panel.
        inside = [self] + [m for m in self.members if m.winfo_manager() == "pack"]
        if w is None or not any(str(w).startswith(str(m)) for m in inside):
            return False
        # Widgets that scroll themselves keep the wheel.
        return w.winfo_class() not in ("TSpinbox", "TCombobox", "Treeview", "Listbox", "Text")

    def _on_wheel(self, e, direction=None):
        if not self._bar_shown or not self._wheel_target(e):
            return
        if direction is None:
            direction = -1 if e.delta > 0 else 1
        self.scroll(direction * 2)

    def scroll(self, units):
        if self._bar_shown:
            self._canvas.yview_scroll(units, "units")

    def scroll_to_top(self):
        self._canvas.yview_moveto(0)

    def see(self, widget):
        """Scroll so `widget` (packed into `inner`) starts at the top, as far as it can."""
        if self._bar_shown:
            y = widget.winfo_rooty() - self.inner.winfo_rooty()
            self._canvas.yview_moveto(y / max(1, self.inner.winfo_height()))


# ---------------------------------------------------------------------------
# Collapsible side panel and sections
# ---------------------------------------------------------------------------
class SidePanel(tk.Frame):
    """A side panel with a slim strip that collapses and expands it. `top` sits above
    the part that scrolls (the stash buttons, 7.27); the strip can hold buttons too."""

    def __init__(self, parent, side, px, on_toggle, stretch=False):
        super().__init__(parent, bg=PANEL)
        self.side = side
        self.on_toggle = on_toggle
        self.collapsed = False
        self.strip = tk.Frame(self, bg=PANEL, width=px(16), cursor="hand2")
        self.chevron = Chevron(self.strip, px(14), "left" if side == "left" else "right")
        self.chevron.pack(side="top", pady=(px(8), 0))
        self.column = tk.Frame(self, bg=PANEL)
        self.top = tk.Frame(self.column, bg=PANEL)
        self.top.pack(side="top", fill="x")
        self.body = ScrollableFrame(self.column, PANEL, (px(14), 0, px(14), px(12)), stretch)
        self.body.pack(side="top", fill="both", expand=True)
        self.inner = self.body.inner
        strip_side = "right" if side == "left" else "left"
        self.strip.pack(side=strip_side, fill="y")
        self.border = tk.Frame(self, width=1, bg=BORDER)
        self.border.pack(side=strip_side, fill="y")
        self.column.pack(side=strip_side, fill="both", expand=True)
        for w in (self.strip, self.chevron):
            w.bind("<Button-1>", lambda e: self.toggle())

    def set_width(self, width):
        """Fix the panel's width (8.02): its content no longer decides it, so opening or
        folding a section never moves the map or resizes the window. The content scrolls
        when it is taller than the panel."""
        self.column.configure(width=width)
        self.column.pack_propagate(False)

    def width(self):
        return int(self.column.cget("width"))

    def out_of_panel(self, out):
        """Popped out (7.28): no strip or border, and the content shows even if the
        panel was folded; back in, as it was."""
        strip_side = "right" if self.side == "left" else "left"
        self.column.pack_forget()
        if out:
            self.strip.pack_forget()
            self.border.pack_forget()
            self.column.pack(side=strip_side, fill="both", expand=True)
        else:
            self.strip.pack(side=strip_side, fill="y")
            self.border.pack(side=strip_side, fill="y")
            if not self.collapsed:
                self.column.pack(side=strip_side, fill="both", expand=True)

    def toggle(self):
        self.set_collapsed(not self.collapsed)
        self.on_toggle()

    def set_collapsed(self, collapsed):
        self.collapsed = collapsed
        if collapsed:
            self.column.pack_forget()
        else:
            strip_side = "right" if self.side == "left" else "left"
            self.column.pack(side=strip_side, fill="both", expand=True)
        pointing_out = (self.side == "left") == collapsed
        self.chevron.set("right" if pointing_out else "left")


class Section:
    """A titled block in a side panel. Clicking the title folds it away (a click, not a
    drag: the left panel's sections are dragged by their headers to reorder them, 7.26).
    Its widgets sit in `frame`. With `host` (a frame holding both the side panel and the
    map) the frame is made there and packed into `parent`: Tk can't move a widget to
    another parent, and this way the section can leave the panel (7.27, 7.28). With
    `tools(header)` given, it makes the buttons at the right of the header (stash).
    A `grow` section's body takes all the height its frame is given."""

    def __init__(self, parent, title, px, collapsed=False, on_toggle=None, host=None,
                 tools=None, grow=False):
        self.title = title
        self.grow = grow   # the body takes the height it is given (Hex details' notes)
        self.on_toggle = on_toggle
        self.parent = parent
        self.frame = tk.Frame(host or parent, bg=PANEL)
        self.frame.pack(in_=parent, fill="x")
        self.header = ttk.Frame(self.frame, cursor="hand2")
        self._header_pady = (px(12), px(5))
        self.header.pack(fill="x", pady=self._header_pady)
        self.out = False   # popped out of its panel (7.28)
        self.chevron = Chevron(self.header, px(12), "down")
        self.chevron.pack(side="left", padx=(0, px(4)))
        self.label = ttk.Label(self.header, text=title.upper(), style="Header.TLabel",
                               cursor="hand2")
        self.label.pack(side="left")
        if tools is not None:
            tools(self.header)
        self.body = ttk.Frame(self.frame)
        self.collapsed = False
        self._pressed = None
        for w in self.handles():
            w.bind("<ButtonPress-1>", self._press, add="+")
            w.bind("<ButtonRelease-1>", self._release, add="+")
        self._pack_body()
        if collapsed:
            self._set(True)

    def handles(self):
        """The widgets a press on starts a drag of the section."""
        return (self.header, self.chevron, self.label)

    def _press(self, e):
        self._pressed = (e.x_root, e.y_root)

    def _release(self, e):
        p, self._pressed = self._pressed, None
        if p is None or max(abs(e.x_root - p[0]), abs(e.y_root - p[1])) >= THRESHOLD:
            return   # that was a drag
        h = self.header
        x, y = e.x_root - h.winfo_rootx(), e.y_root - h.winfo_rooty()
        if 0 <= x < h.winfo_width() and 0 <= y < h.winfo_height():
            self.toggle()

    def out_of_panel(self, out):
        """Popped out (7.28): no header of its own (the pop-out has one) and the body
        shown even if folded; back in the panel, as it was."""
        self.out = out
        if out:
            self.header.pack_forget()
            self.body.pack(fill="both", expand=True)
        else:
            self.body.pack_forget()
            self.header.pack(fill="x", pady=self._header_pady)
            self._set(self.collapsed)

    def _set(self, collapsed):
        self.collapsed = collapsed
        if self.out:   # folding waits until it is back in its panel
            self.chevron.set("right" if collapsed else "down")
            return
        if collapsed:
            self.body.pack_forget()
        else:
            self._pack_body()
        self.chevron.set("right" if collapsed else "down")

    def _pack_body(self):
        self.body.pack(fill="both" if self.grow else "x", expand=self.grow, after=self.header)

    def toggle(self):
        self._set(not self.collapsed)
        if self.on_toggle:
            self.on_toggle(self)


class Divider(tk.Frame):
    """A slim upright bar dragged sideways to share space between two things: a side
    panel and the map (8.02), or Hex details' two sides (8.06). `on_press()` runs on
    the press, `on_drag(dx)` with the distance moved since, `on_drop()` on release."""

    def __init__(self, parent, px, on_press, on_drag, on_drop, bg=BG):
        super().__init__(parent, bg=bg, width=px(6), cursor="sb_h_double_arrow")
        self.on_press, self.on_drag, self.on_drop = on_press, on_drag, on_drop
        self.line = tk.Frame(self, bg=BORDER, width=1, cursor="sb_h_double_arrow")
        self.line.place(relx=0.5, rely=0, relheight=1, anchor="n")
        self._x = None
        for w in (self, self.line):
            w.bind("<Enter>", lambda e: self.line.configure(bg=MUTED))
            w.bind("<Leave>", lambda e: self._x is None and self.line.configure(bg=BORDER))
            w.bind("<ButtonPress-1>", self._press)
            w.bind("<B1-Motion>", self._motion)
            w.bind("<ButtonRelease-1>", self._release)

    def _press(self, e):
        self._x = e.x_root
        self.line.configure(bg=ACCENT)
        self.on_press()

    def _motion(self, e):
        if self._x is not None:
            self.on_drag(e.x_root - self._x)

    def _release(self, e):
        if self._x is not None:
            self._x = None
            self.line.configure(bg=BORDER)
            self.on_drop()


def make_listbox(parent, fonts, **kw):
    opts = theme.text_widget_options(fonts)
    del opts["insertbackground"]  # listboxes have no text cursor
    opts.update(activestyle="none", exportselection=False, selectborderwidth=0)
    opts.update(kw)
    return tk.Listbox(parent, **opts)


def make_text(parent, fonts, **kw):
    opts = theme.text_widget_options(fonts)
    opts.update(wrap="word", undo=False, padx=6, pady=4)
    opts.update(kw)
    return tk.Text(parent, **opts)


def legend_hex(parent, color, size):
    """The small outlined hexagon used as a legend next to overlay checkboxes."""
    cv = tk.Canvas(parent, width=size, height=size, bg=PANEL, highlightthickness=0, bd=0)
    r = size * 0.42
    pts = []
    for i in range(6):
        a = math.radians(60 * i - 30)
        pts += [size / 2 + r * math.cos(a), size / 2 + r * math.sin(a)]
    cv.create_polygon(pts, fill="", outline=color, width=2)
    return cv



class Tooltip:
    """A small hint shown when the pointer rests on a widget. `text` may be a function,
    so the hint is worked out when it appears and always shows the current shortcut
    keys. `wrap` (pixels) wraps a long hint to that width, keeping its own line breaks."""

    DELAY = 600   # ms

    def __init__(self, widget, text, wrap=0):
        self.widget = widget
        self.text = text
        self.wrap = wrap
        self._job = None
        self._tip = None
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def current_text(self):
        return self.text() if callable(self.text) else self.text

    def hide(self):
        self._leave()

    def _enter(self, e=None):
        self._cancel()
        self._job = self.widget.after(self.DELAY, self._show)

    def _leave(self, e=None):
        self._cancel()
        if self._tip is not None:
            self._tip.destroy()
            self._tip = None

    def _cancel(self):
        if self._job is not None:
            self.widget.after_cancel(self._job)
            self._job = None

    def _show(self):
        self._job = None
        text = self.current_text()
        if not text or not self.widget.winfo_viewable():
            return
        tip = self._tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tk.Label(tip, text=text, bg=FIELD, fg=theme.FG, bd=0, padx=7, pady=3,
                 highlightthickness=1, highlightbackground=BORDER, justify="left",
                 wraplength=self.wrap).pack()
        x = self.widget.winfo_rootx() + 6
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        tip.geometry(f"+{x}+{y}")
        try:
            tip.attributes("-topmost", True)
        except tk.TclError:
            pass


class TreeTooltip(Tooltip):
    """A tooltip for the rows of a Treeview: `text(iid)` gives a row's text ("" for
    none). It follows the pointer from row to row."""

    def __init__(self, tree, text):
        super().__init__(tree, "")
        self.row_text = text
        self._row = None
        tree.bind("<Motion>", self._motion, add="+")

    def current_text(self):
        return self.row_text(self._row) if self._row else ""

    def _motion(self, e):
        row = self.widget.identify_row(e.y)
        if row != self._row:
            self._row = row
            self._leave()
            if row and self.row_text(row):
                self._job = self.widget.after(self.DELAY, self._show)

    def _show(self):
        super()._show()
        if self._tip is not None:
            # Next to the pointer rather than under the whole tree.
            x = self.widget.winfo_pointerx() + 14
            y = self.widget.winfo_pointery() + 12
            self._tip.geometry(f"+{x}+{y}")
