"""Side panels never hide anything (10.12): at any width the divider allows, text wraps
to the room the panel gives it and rows of buttons wrap onto more lines, keeping their
order, so nothing is cut off at the panel's edge or pushed out of it.

`fit_panel(widgets)` goes through a panel's widgets once they are built:
- every label, check box and radio button alone on its line (packed top or bottom)
  wraps to its line's width, and so does a section header's title beside its buttons;
- every row of buttons (a frame whose packed children are all buttons) becomes a
  `Flow`, which lays them out left to right and starts a new line when one doesn't fit.
- every list's rows (Treeview, Listbox) cut off at the edge show their whole text in
  their tooltip.
Widgets that wrap themselves (`fits_itself`: Description, FitText, the docked hover
window) are left alone. What can't wrap (one button, a slider row, a box with its label)
sets the panel's minimum width (app.MIN_PANEL_WIDTHS).
"""

import itertools
import time
import tkinter as tk
from tkinter import ttk

TEXT_CLASSES = ("TLabel", "Label", "TCheckbutton", "TRadiobutton")
# What shrinks with the panel and still shows everything (its text scrolls; a slider
# just gets shorter): in a grid column that stretches, it counts at no more than
# SHRINK_MIN design pixels.
SHRINKS = ("TEntry", "Entry", "TCombobox", "TSpinbox", "Treeview", "Listbox", "Text",
           "TScale", "Scale")
SHRINK_MIN = 60
BUTTON_CLASSES = ("TButton", "Button", "TMenubutton", "TCheckbutton", "TRadiobutton")
_style_ids = itertools.count(1)


def _ints(value):
    """A padding or pad option as a list of ints: 4, "0 4", (0, 4), ""."""
    if isinstance(value, (int, float)):
        return [int(value)]
    if isinstance(value, (list, tuple)):
        value = " ".join(str(v) for v in value)
    value = str(value)   # Tk 9 may give a Tcl object
    try:
        return [int(float(v)) for v in value.replace("{", " ").replace("}", " ").split()]
    except ValueError:
        return []


def _pair(value):
    """A pad option as (before, after): "4" is (4, 4), "0 4" is (0, 4)."""
    v = _ints(value)
    return (v[0], v[1] if len(v) > 1 else v[0]) if v else (0, 0)


def inside_width(frame):
    """The width a frame gives what is packed in it: less its border and padding."""
    w = frame.winfo_width()
    try:
        w -= 2 * (int(frame.cget("borderwidth") or 0) + int(frame.cget("highlightthickness")))
    except (tk.TclError, ValueError):
        pass
    try:
        pad = _ints(frame.cget("padding"))
    except tk.TclError:
        pad = []
    if pad:
        w -= pad[0] + (pad[2] if len(pad) > 2 else pad[0])
    return w


def pack_room(w):
    """The width `w` can have where it is packed: its master's inside width less its
    own padx, and less the siblings sharing its line when it is packed left or right.
    None when it isn't packed."""
    try:
        info = w.pack_info()
    except tk.TclError:
        return None
    master = info.get("in") or w.master
    if isinstance(master, str):
        master = w.nametowidget(master)
    room = inside_width(master) - sum(_pair(info.get("padx", 0)))
    if info.get("side") in ("left", "right"):
        for s in master.pack_slaves():
            if s is w:
                continue
            si = s.pack_info()
            if si.get("side") in ("left", "right"):
                room -= s.winfo_reqwidth() + sum(_pair(si.get("padx", 0)))
    return room


def grid_room(w):
    """The width `w` can have in its grid: its master's inside width less the columns it
    doesn't span (each as wide as the widest thing in it alone), so it doesn't depend on
    `w` itself. None when it isn't gridded."""
    try:
        info = w.grid_info()
    except tk.TclError:
        return None
    if not info:
        return None
    master = info.get("in") or w.master
    if isinstance(master, str):
        master = w.nametowidget(master)
    col = int(info["column"])
    span = range(col, col + int(info.get("columnspan", 1)))
    widths = {}
    for s in master.grid_slaves():
        si = s.grid_info()
        c = int(si["column"])
        if c in span or int(si.get("columnspan", 1)) != 1:
            continue
        # Boxes and lists get narrower without hiding anything (their text scrolls), so
        # they count at no more than SHRINK_MIN (when their column stretches).
        req = s.winfo_reqwidth()
        if s.winfo_class() in SHRINKS and int(master.columnconfigure(c)["weight"]):
            req = min(req, round(SHRINK_MIN * _scale(w)))
        widths[c] = max(widths.get(c, 0), req + sum(_pair(si.get("padx", 0))))
    for c in range(master.grid_size()[0]):
        if c not in span:
            widths[c] = max(widths.get(c, 0), int(master.columnconfigure(c)["minsize"]))
    return inside_width(master) - sum(widths.values()) - sum(_pair(info.get("padx", 0)))


def wrap_room(w):
    """The width text wraps to: alone on its line (packed top or bottom), a header's
    title beside its buttons (`wraps_in_row`), or in a grid cell that stretches; None
    where it keeps its width (a label beside a box in a row)."""
    mgr = w.winfo_manager()
    if mgr == "pack":
        if w.pack_info().get("side") in ("top", "bottom") or getattr(w, "wraps_in_row", False):
            return pack_room(w)
        return None
    if mgr == "grid":
        return grid_room(w)
    return None


def room(w):
    """The width `w` can have where it is laid out (pack or grid), or None."""
    mgr = w.winfo_manager()
    if mgr == "pack":
        return pack_room(w)
    if mgr == "grid":
        return grid_room(w)
    return None


def _scale(w):
    """The UI scale of `w`'s screen, as app.ui_scale works it out."""
    try:
        return max(1.0, w.winfo_fpixels("1i") / 96.0)
    except tk.TclError:
        return 1.0


def _font_of(w):
    """The font a label's text is drawn in (a ttk widget's comes from its style)."""
    try:
        f = str(w.cget("font"))
    except tk.TclError:
        f = ""
    if not f:
        name = str(w.cget("style")) or w.winfo_class()
        f = str(ttk.Style(w).lookup(name, "font")) or "TkDefaultFont"
    return f


def text_width(w, text):
    """The width of `text`'s longest line in `w`'s font, in pixels."""
    f = _font_of(w)
    return max(int(w.tk.call("font", "measure", f, line)) for line in text.split("\n"))


def _chrome(w):
    """What a widget adds to its text's width: a check box's box, a label's padding.
    Measured on a stand-in with no text."""
    cls = w.winfo_class()
    if cls == "Label":
        try:
            return 2 * (int(w.cget("padx")) + int(w.cget("borderwidth"))
                        + int(w.cget("highlightthickness")))
        except (tk.TclError, ValueError):
            return 0
    kind = {"TLabel": ttk.Label, "TCheckbutton": ttk.Checkbutton,
            "TRadiobutton": ttk.Radiobutton}[cls]
    probe = kind(w.master, text="", style=str(w.cget("style")) or cls)
    try:
        return probe.winfo_reqwidth() if cls != "TLabel" else max(0, probe.winfo_reqwidth() - 1)
    finally:
        probe.destroy()


class Wrap:
    """Keeps a label's (or check box's) text wrapped to the room it has, at most `cap`
    pixels wide (its own wraplength when it had one). ttk check boxes and radio buttons
    have no wraplength of their own, so each gets a style of its own that has one."""

    def __init__(self, w, room_of=room):
        self.w, self.room_of = w, room_of
        self.ttk_style = None
        cls = w.winfo_class()
        if cls in ("TCheckbutton", "TRadiobutton"):
            base = str(w.cget("style")) or cls
            self.ttk_style = f"Wrap{next(_style_ids)}.{base}"
            w.configure(style=self.ttk_style)
            self.cap = 0
        else:
            try:
                self.cap = int(float(str(w.cget("wraplength")) or 0))
            except (tk.TclError, ValueError):
                self.cap = 0
        self.chrome = _chrome(w)
        self.length = None
        self.changes, self.waiting = [], False
        w.wrap = self
        w.master.bind("<Configure>", lambda e: self.update(), add="+")
        w.bind("<Map>", lambda e: self.update(), add="+")

    def update(self):
        w = self.w
        try:
            if not w.winfo_viewable():
                return   # it is laid out again when it shows (<Map>)
            room = self.room_of(w)
            if room is None or room <= 1:
                return
            # Only where the text doesn't fit: a master as wide as the text itself
            # would otherwise shrink with it, step by step.
            text = str(w.cget("text"))
            natural = text_width(w, text)
        except tk.TclError:
            return
        length = self.cap
        if natural + self.chrome > room:
            # Never narrower than its longest word: Tk would break the word itself,
            # letter by letter where the room is small.
            word = max((text_width(w, t) for t in text.split()), default=1)
            length = max(word, room - self.chrome)
            if self.cap:
                length = min(self.cap, length)
        if length == self.length:
            return
        # A guard against wrapping that feeds on itself (a master whose width follows
        # what it holds): at most a few changes a second, then it waits.
        now = time.monotonic()
        self.changes = [t for t in self.changes if now - t < 1.0] + [now]
        if len(self.changes) > 6:
            if not self.waiting:
                self.waiting = True
                w.after(1000, self._retry)
            return
        self.length = length
        if self.ttk_style:
            ttk.Style(w).configure(self.ttk_style, wraplength=length)
        else:
            w.configure(wraplength=length)

    def _retry(self):
        self.waiting = False
        self.changes = []
        try:
            self.update()
        except tk.TclError:
            pass


class Flow:
    """A row of buttons that wraps (10.12): its buttons (packed left, then right, in a
    frame) are placed left to right in their order and go on to the next line when the
    row is too narrow. The frame asks to be as wide as its widest button, and fills the
    width its master gives it."""

    def __init__(self, frame, gap):
        self.frame, self.gap = frame, gap
        slaves = frame.pack_slaves()
        left = [s for s in slaves if s.pack_info().get("side") != "right"]
        right = [s for s in slaves if s.pack_info().get("side") == "right"]
        # Packed right, the first is rightmost: in reading order they come reversed.
        self.items = [(s, _pair(s.pack_info().get("padx", 0)))
                      for s in left + right[::-1]]
        for s, _pad in self.items:
            s.pack_forget()
        try:
            frame.pack_configure(fill="x")
        except tk.TclError:
            pass
        frame.flow = self
        self._shape = None
        frame.bind("<Configure>", lambda e: self.layout(), add="+")
        self.layout()

    def widest(self):
        return max((s.winfo_reqwidth() + a + b for s, (a, b) in self.items), default=1)

    def layout(self):
        width = max(self.frame.winfo_width(), self.widest())
        sizes = [(s.winfo_reqwidth(), s.winfo_reqheight(), a, b) for s, (a, b) in self.items]
        spots, height = flow_places(sizes, width, self.gap)
        shape = (width, tuple(spots))
        if shape == self._shape:
            return
        self._shape = shape
        for (s, _pad), (x, y), (w, h, _a, _b) in zip(self.items, spots, sizes):
            s.place(x=x, y=y, width=w, height=h)
        self.frame.configure(width=self.widest(), height=max(1, height))


def flow_places(sizes, width, gap):
    """Where a Flow's items go: `sizes` are (width, height, pad before, pad after) in
    order; returns their (x, y) and the height of all the lines. An item that would
    pass `width` starts a new line, `gap` below the tallest item of the line before;
    a line's first item goes to the left edge, without its pad before."""
    x = y = line_h = 0
    spots = []
    for w, h, a, b in sizes:
        if x and x + a + w + b > width:
            x, y, line_h = 0, y + line_h + gap, 0
        if not x:
            a = 0
        spots.append((x + a, y))
        x += a + w + b
        line_h = max(line_h, h)
    return spots, y + line_h


def is_button_row(frame):
    """A frame whose packed children are two or more buttons, side by side."""
    slaves = frame.pack_slaves()
    return (len(slaves) >= 2 and not frame.grid_slaves()
            and all(s.winfo_class() in BUTTON_CLASSES for s in slaves)
            and all(s.pack_info().get("side") in ("left", "right") for s in slaves))


def _walk(w):
    if getattr(w, "fits_itself", False):
        return
    yield w
    for c in w.winfo_children():
        yield from _walk(c)


def fit_panel(roots, gap):
    """Make the widgets under `roots` keep inside their panel's width (see the module's
    note): wrapping text, rows of buttons that wrap (`gap` between their lines), and the
    whole text of a cut list row in its tooltip. Safe to run again over widgets already
    done."""
    from .widgets import cut_row_tips   # widgets imports this module
    for root in roots:
        for w in list(_walk(root)):
            if hasattr(w, "flow") or hasattr(w, "wrap"):
                continue
            cls = w.winfo_class()
            if cls in ("Treeview", "Listbox"):
                cut_row_tips(w)
            elif cls in ("Frame", "TFrame") and is_button_row(w):
                Flow(w, gap)
            elif cls in TEXT_CLASSES and str(w.cget("image")) in ("", "()"):
                # Whether it wraps is settled each time it is laid out (`wrap_room`), so
                # labels shown or filled in later wrap too.
                Wrap(w, wrap_room)
