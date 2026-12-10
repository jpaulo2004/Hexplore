"""Reusable widgets: scrolling frames, collapsible panels and sections, and the
small images (checkboxes, color swatches) the app draws for itself."""

import tkinter as tk
import weakref
from tkinter import ttk

from . import theme
from .drag_reorder import THRESHOLD
from .fit import pack_room
from .icon_images import NORMAL, STATE2, icon_image, scale_of
from .place import tip_area, tip_position
from .smooth import hex_image


# ---------------------------------------------------------------------------
# Small images: tag swatches are smooth hexagons drawn at run time (9.18,
# smooth.py); the checklist's boxes come from the icon set (9.17).
# ---------------------------------------------------------------------------
def swatch_image(size, color, hollow=False):
    """A small hexagon in `color`; hollow draws only a ring (an inherited color)."""
    return hex_image(color, size, 0.48, ring=max(2, size // 6) if hollow else 0)


def blank_image(size):
    return tk.PhotoImage(width=size, height=size)


CHECK_STATES = ("off", "on", "mixed", "implied", "auto", "kept", "blocked")


def checkbox_images(px):
    """Images for the tag checklist (from the icon set, 9.17): off, on, mixed (some
    selected hexes), implied (not assigned, but a child tag is), and for rule tags auto
    (a rule adds it), kept (kept on the hex) and blocked (blocked on the hex)."""
    scale = scale_of(px)
    return {state: icon_image(f"check-{state}", scale) for state in CHECK_STATES}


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
    """A fold or scroll arrow, from the icon set (9.17): `size` is its design size, 10,
    12 or 14 pixels (icons chevron-<direction>, -12 and -10)."""

    def __init__(self, parent, px, size, direction, bg=None):
        s = px(size)
        bg = bg or theme.PANEL   # the current theme's (10.13)
        super().__init__(parent, width=s, height=s, bg=bg, highlightthickness=0, bd=0,
                         cursor="hand2")
        self.px, self.design = px, size
        self._item = self.create_image(s / 2, s / 2)
        self.set(direction)

    def set(self, direction):
        suffix = "" if self.design == 14 else f"-{self.design}"
        self.itemconfigure(self._item, image=icon_image(f"chevron-{direction}{suffix}",
                                                        scale_of(self.px), master=self,
                                                        bg=self.cget("bg")))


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
            # Before the canvas, so a panel narrower than its content keeps it (10.12).
            self._vbar.pack(side="right", fill="y", before=self._canvas)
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
        super().__init__(parent, bg=theme.PANEL)
        self.side = side
        self.on_toggle = on_toggle
        self.collapsed = False
        self.strip = tk.Frame(self, bg=theme.PANEL, width=px(16), cursor="hand2")
        self.chevron = Chevron(self.strip, px, 14, "left" if side == "left" else "right")
        self.chevron.pack(side="top", pady=(px(8), 0))
        self.column = tk.Frame(self, bg=theme.PANEL)
        self.top = tk.Frame(self.column, bg=theme.PANEL)
        self.top.pack(side="top", fill="x")
        self.body = ScrollableFrame(self.column, theme.PANEL, (px(14), 0, px(14), px(12)), stretch)
        self.body.pack(side="top", fill="both", expand=True)
        self.inner = self.body.inner
        strip_side = "right" if side == "left" else "left"
        self.strip.pack(side=strip_side, fill="y")
        self.border = tk.Frame(self, width=1, bg=theme.BORDER)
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
        self.frame = tk.Frame(host or parent, bg=theme.PANEL)
        self.frame.pack(in_=parent, fill="x")
        self.header = ttk.Frame(self.frame, cursor="hand2")
        self._header_pady = (px(12), px(5))
        self.header.pack(fill="x", pady=self._header_pady)
        self.out = False   # popped out of its panel (7.28)
        self.chevron = Chevron(self.header, px, 12, "down")
        self.chevron.pack(side="left", padx=(0, px(4)))
        self.label = ttk.Label(self.header, text=title.upper(), style="Header.TLabel",
                               cursor="hand2")
        # The buttons are packed before the title, so a narrow panel wraps the title
        # rather than pushing them out (10.12).
        if tools is not None:
            tools(self.header)
        self.label.pack(side="left")
        self.label.wraps_in_row = True
        # Section headers fold and move (9.06 gives them a tooltip).
        for w in (self.header, self.label):
            Tooltip(w, "Click to fold or unfold it; drag it up or down to move it")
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

    def __init__(self, parent, px, on_press, on_drag, on_drop, bg=None):
        super().__init__(parent, bg=bg or theme.BG, width=px(6), cursor="sb_h_double_arrow")
        self.on_press, self.on_drag, self.on_drop = on_press, on_drag, on_drop
        self.line = tk.Frame(self, bg=theme.BORDER, width=1, cursor="sb_h_double_arrow")
        self.line.place(relx=0.5, rely=0, relheight=1, anchor="n")
        self._x = None
        for w in (self, self.line):
            w.bind("<Enter>", lambda e: self.line.configure(bg=theme.MUTED))
            w.bind("<Leave>", lambda e: self._x is None and self.line.configure(bg=theme.BORDER))
            w.bind("<ButtonPress-1>", self._press)
            w.bind("<B1-Motion>", self._motion)
            w.bind("<ButtonRelease-1>", self._release)

    def _press(self, e):
        self._x = e.x_root
        self.line.configure(bg=theme.ACCENT)
        self.on_press()

    def _motion(self, e):
        if self._x is not None:
            self.on_drag(e.x_root - self._x)

    def _release(self, e):
        if self._x is not None:
            self._x = None
            self.line.configure(bg=theme.BORDER)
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
    """The small outlined hexagon used as a legend next to overlay checkboxes (smooth,
    9.18)."""
    cv = tk.Canvas(parent, width=size, height=size, bg=theme.PANEL, highlightthickness=0, bd=0)
    cv.create_image(size / 2, size / 2, image=hex_image(None, size, 0.42, outline=color,
                                                        bg=theme.PANEL, master=cv, line=2))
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
        # One tooltip per widget (9.06): a later one replaces the earlier, and the
        # attribute tells the fallback (ui/tips.py) that the control has one.
        old = getattr(widget, "_tooltip", None)
        if old is not None:
            old.disabled = True
        self.disabled = False
        widget._tooltip = self
        widget.bind("<Enter>", self._enter, add="+")
        widget.bind("<Leave>", self._leave, add="+")
        widget.bind("<ButtonPress>", self._leave, add="+")

    def current_text(self):
        return self.text() if callable(self.text) else self.text

    def hide(self):
        self._leave()

    def _enter(self, e=None):
        self._cancel()
        if not self.disabled:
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

    def anchor(self):
        """(x, y, flip_y): where the tooltip goes, under its widget, and the y its
        bottom edge goes to when it flips above, near the screen's bottom."""
        w = self.widget
        return w.winfo_rootx() + 6, w.winfo_rooty() + w.winfo_height() + 4, w.winfo_rooty() - 4

    def _show(self):
        self._job = None
        text = self.current_text()
        if not text or not self.widget.winfo_viewable():
            return
        tip = self._tip = tk.Toplevel(self.widget)
        tip.withdraw()   # measured first, then shown where it fits
        tip.wm_overrideredirect(True)
        label = tk.Label(tip, text=text, bg=theme.FIELD, fg=theme.FG, bd=0, padx=7, pady=3,
                         highlightthickness=1, highlightbackground=theme.BORDER, justify="left",
                         wraplength=self.wrap)
        label.pack()
        # Kept on the screen, or the monitor's work area on Windows (9.05), through the
        # one placement helper every tooltip uses.
        x, y, flip_y = self.anchor()
        area = tip_area(self.widget.winfo_toplevel(), x, y)
        tip.update_idletasks()
        if tip.winfo_reqwidth() > area[2]:   # wider than the screen: wrap to it
            label.configure(wraplength=area[2] - 24)
            tip.update_idletasks()
        x, y = tip_position(area, tip.winfo_reqwidth(), tip.winfo_reqheight(), x, y, flip_y)
        tip.geometry(f"+{x}+{y}")
        tip.deiconify()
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
        if isinstance(self._row, tuple):   # a column heading (9.06)
            from .tips import heading_text
            return heading_text(self.widget, self._row[1])
        return self.row_text(self._row) if self._row else ""

    def _motion(self, e):
        if self.disabled:
            return
        tree = self.widget
        if tree.identify_region(e.x, e.y) == "heading":
            row = ("heading", tree.identify_column(e.x))
        else:
            row = tree.identify_row(e.y)
        if row != self._row:
            self._row = row
            self._leave()
            if row and self.current_text():
                self._job = self.widget.after(self.DELAY, self._show)

    def anchor(self):
        # Next to the pointer rather than under the whole tree.
        x, y = self.widget.winfo_pointerx(), self.widget.winfo_pointery()
        return x + 14, y + 12, y - 8


class ListTooltip(Tooltip):
    """A tooltip for the rows of a Listbox, like TreeTooltip: `text(index)` gives a
    row's text ("" for none)."""

    def __init__(self, listbox, text):
        super().__init__(listbox, "")
        self.row_text = text
        self._row = None
        listbox.bind("<Motion>", self._motion, add="+")

    def current_text(self):
        return self.row_text(self._row) if self._row is not None else ""

    def _motion(self, e):
        if self.disabled:
            return
        lb = self.widget
        row = lb.nearest(e.y) if lb.size() else None
        box = lb.bbox(row) if row is not None else None
        if not box or not box[1] <= e.y < box[1] + box[3]:
            row = None
        if row != self._row:
            self._row = row
            self._leave()
            if row is not None and self.current_text():
                self._job = self.widget.after(self.DELAY, self._show)

    anchor = TreeTooltip.anchor


def _measure(widget, font, text):
    return int(widget.tk.call("font", "measure", font, text))


def tree_row_cut(tree, iid):
    """A Treeview row's text when its column is too narrow to show all of it, else ""."""
    try:
        text = str(tree.item(iid, "text"))
        box = tree.bbox(iid, "#0")
    except tk.TclError:
        return ""
    if not text or not box:
        return ""
    style = ttk.Style(tree)
    name = str(tree.cget("style")) or "Treeview"
    try:   # str(): Tk 9 gives Tcl objects
        indent = int(float(str(style.lookup(name, "indent")) or 20))
    except ValueError:
        indent = 20
    font = str(style.lookup(name, "font")) or "TkDefaultFont"
    for tag in tree.item(iid, "tags") or ():
        f = str(tree.tag_configure(tag, "font") or "")
        if f:
            font = f
    depth, p = 0, tree.parent(iid)
    while p:
        depth, p = depth + 1, tree.parent(p)
    image = tree.item(iid, "image")
    image = str(image[0] if isinstance(image, (list, tuple)) and image else image or "")
    width = int(tree.tk.call("image", "width", image)) if image else 0
    need = (depth + 1) * indent + width + _measure(tree, font, text) + 6
    room = min(box[2], tree.winfo_width() - box[0])
    return text if need > room else ""


def list_row_cut(listbox, index):
    """A Listbox row's text when the list is too narrow to show all of it, else ""."""
    try:
        text = str(listbox.get(index))
        room = listbox.winfo_width() - 2 * (int(listbox.cget("borderwidth"))
                                            + int(listbox.cget("highlightthickness"))) - 4
    except (tk.TclError, ValueError):
        return ""
    return text if text and _measure(listbox, str(listbox.cget("font")), text) > room else ""


def cut_row_tips(widget):
    """Rows cut off at a narrow panel's edge show their whole text in the row's tooltip
    (10.12), before what the tooltip said already. Once per Treeview or Listbox."""
    if getattr(widget, "_cut_tips", False):
        return
    widget._cut_tips = True
    old = getattr(widget, "_tooltip", None)
    is_tree = widget.winfo_class() == "Treeview"
    cut = tree_row_cut if is_tree else list_row_cut
    if isinstance(old, (TreeTooltip, ListTooltip)) and not old.disabled:
        base = old.row_text
    elif old is not None and not old.disabled:
        base = lambda row, t=old: t.current_text()   # one hint for the whole list
    else:
        base = lambda row: ""

    def text(row):
        return "\n\n".join(t for t in (cut(widget, row), base(row)) if t)
    if isinstance(old, (TreeTooltip, ListTooltip)) and not old.disabled:
        old.row_text = text
    else:
        (TreeTooltip if is_tree else ListTooltip)(widget, text)


# Widgets you type into (9.08); a read-only dropdown isn't one.
TEXT_BOXES = ("TEntry", "Entry", "TSpinbox", "Spinbox", "TCombobox", "Text")


def is_text_box(w):
    try:
        cls = w.winfo_class()
        if cls not in TEXT_BOXES:
            return False
        state = str(w.cget("state"))
    except tk.TclError:
        return False
    return state not in ("disabled", "readonly")


def first_text_box(container):
    """The first box you can type into in `container` (in the order it was built)."""
    stack = [container]
    while stack:
        w = stack.pop(0)
        if w is not container and is_text_box(w):
            return w
        stack[0:0] = w.winfo_children()
    return None


def take_typing(box):
    """The one helper for every text box that appears (9.08): give it the keyboard focus
    with its text selected, so what you type replaces it at once, without clicking it.
    Done when Tk is idle, once the window holding it shows."""
    def go():
        try:
            if not box.winfo_exists():
                return
            box.focus_force()
            if box.winfo_class() == "Text":
                box.tag_add("sel", "1.0", "end-1c")
                box.mark_set("insert", "end-1c")
            else:
                box.selection_range(0, "end")
                box.icursor("end")
        except tk.TclError:
            pass
    box.after_idle(go)


class FitText(tk.Label):
    """A line of text in a toolbar row (9.03): one line where it fits, else wrapped to
    `lines` lines in the room the row leaves it (two small lines fit the row's height,
    so the toolbar never changes height), cut with "…" past that. Its tooltip always
    has the whole text."""

    fits_itself = True   # fit.fit_panel leaves it alone (10.12)

    def __init__(self, parent, text, font, bg, fg=None, lines=2, tip_wrap=420):
        super().__init__(parent, text=text, font=font, bg=bg, fg=fg or theme.MUTED, justify="left",
                         anchor="w", bd=0, padx=0, pady=0)
        self.full = text
        self.lines = lines
        self._width = None
        self.bind("<Configure>", lambda e: self._fit())
        self.tooltip = Tooltip(self, lambda: self.full, wrap=tip_wrap)

    def set(self, text):
        if text != self.full:
            self.full = text
            self._width = None
            self.configure(text=text)
            self._fit()

    def _fit(self):
        width = self.winfo_width()
        if width <= 1 or width == self._width:
            return
        self._width = width
        self.configure(text=fit_lines(self.full, tkfont_of(self), width, self.lines))


def tkfont_of(widget):
    from tkinter import font as tkfont
    return tkfont.Font(font=widget.cget("font"))


def fit_lines(text, font, width, lines):
    """`text` wrapped at word breaks to `width` pixels in `font`, at most `lines` lines;
    the last line ends with "…" when the text goes on."""
    if font.measure(text) <= width:
        return text
    out, words = [], text.split()
    while words and len(out) < lines:
        line = words.pop(0)
        while words and font.measure(line + " " + words[0]) <= width:
            line += " " + words.pop(0)
        out.append(line)
    if words or font.measure(out[-1]) > width:
        # Cut at a word break, or inside a word that is too long on its own.
        last = out[-1].split()
        while len(last) > 1 and font.measure(" ".join(last) + " …") > width:
            last.pop()
        last = " ".join(last)
        while last and font.measure(last + " …") > width:
            last = last[:-1].rstrip()
        out[-1] = (last + " …") if last else "…"
    return "\n".join(out)


class Description(tk.Frame):
    """A section's or dialog's description (9.07): a small "i" at its start folds it to
    one line (its first words and "…"), and unfolds it again; the fold is remembered by
    `key` in the settings ("folded_descriptions"), for every description with that key.
    `more` is a longer explanation, shown in the text's tooltip. With no text it shows
    nothing. It stands in for a label: configure(text=...) and cget("text") work."""

    _all = weakref.WeakSet()
    SETTING = "folded_descriptions"
    default_app = None   # the app, for dialogs that aren't given it (set by the app)
    fits_itself = True   # it wraps to the room it has (10.12); fit.fit_panel leaves it

    def __init__(self, parent, app, key, text="", wrap=300, more="", bg=None):
        bg = bg or theme.PANEL   # the current theme's (10.13)
        super().__init__(parent, bg=bg)
        app = app or Description.default_app
        self.app, self.key, self.wrap = app, key, wrap
        self.full, self.more = text, more
        # `wrap` is the widest its lines get; narrower where its line has less room
        # (a narrow side panel, 10.12).
        self._room = None
        parent.bind("<Configure>", lambda e: self._fit_room(), add="+")
        px = app.px
        s = px(12)
        # The "i" (icon "info"; brighter under the pointer, 9.17).
        self.icon = tk.Canvas(self, width=s, height=s, bg=bg, highlightthickness=0, bd=0,
                              cursor="hand2")
        self._icon_item = self.icon.create_image(s / 2, s / 2)
        self._draw_icon(NORMAL)
        self.icon.bind("<Button-1>", lambda e: self.toggle())
        self.icon.bind("<Enter>", lambda e: self._draw_icon(STATE2), add="+")
        self.icon.bind("<Leave>", lambda e: self._draw_icon(NORMAL), add="+")
        Tooltip(self.icon, lambda: "Show the whole description" if self.folded()
                else "Fold the description to one line")
        self.label = tk.Label(self, bg=bg, fg=theme.MUTED, font=app.fonts.small, justify="left",
                              anchor="w", bd=0, padx=0, pady=0)
        self.label.bind("<Button-1>", lambda e: self.folded() and self.toggle())
        Tooltip(self.label, self._tip, wrap=px(360))
        Description._all.add(self)
        self._apply()

    def _fit_room(self):
        try:
            room = pack_room(self)
        except tk.TclError:
            return
        if room is None or room <= 1:
            return
        room -= self.app.px(12) + self.app.px(4)   # the "i" and its gap
        if room != self._room:
            self._room = room
            self._apply()

    def width(self):
        """How wide its lines may be: `wrap`, or less where there is less room."""
        return max(self.app.px(40), min(self.wrap, self._room)) if self._room else self.wrap

    def _draw_icon(self, state):
        self.icon.itemconfigure(self._icon_item, image=icon_image(
            "info", scale_of(self.app.px), state, self.icon, self.icon.cget("bg")))

    def _tip(self):
        if self.folded():
            return "\n\n".join(t for t in (self.full, self.more) if t)
        return self.more

    def folded(self):
        keys = self.app.settings.get(self.SETTING)
        return isinstance(keys, list) and self.key in keys

    def toggle(self):
        keys = self.app.settings.get(self.SETTING)
        keys = [k for k in keys if isinstance(k, str)] if isinstance(keys, list) else []
        if self.key in keys:
            keys.remove(self.key)
        else:
            keys.append(self.key)
        self.app.settings.set(self.SETTING, keys)
        for d in list(Description._all):
            if d.key == self.key and d.app is self.app:
                d._apply()

    def set(self, text, more=None):
        self.full = text
        if more is not None:
            self.more = more
        self._apply()

    def _apply(self):
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        if not self.full:
            self.icon.pack_forget()
            self.label.pack_forget()
            self.configure(height=1)
            return
        if self.folded():
            text = fit_lines(self.full, tkfont_of(self.label), self.width(), 1)
            self.label.configure(text=text, wraplength=0, cursor="hand2")
        else:
            self.label.configure(text=self.full, wraplength=self.width(), cursor="")
        if not self.icon.winfo_manager():
            self.icon.pack(side="left", anchor="n", padx=(0, self.app.px(4)),
                           pady=(self.app.px(1), 0))
            self.label.pack(side="left", fill="x", expand=True, anchor="w")

    # A stand-in for a label: the notes set their text this way.
    def configure(self, cnf=None, **kw):
        if "text" in kw:
            self.set(kw.pop("text"))
        if cnf or kw:
            return super().configure(cnf, **kw)
    config = configure

    def cget(self, key):
        return self.full if key == "text" else super().cget(key)

