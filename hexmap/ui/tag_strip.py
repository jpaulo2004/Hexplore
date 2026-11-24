"""The Tag Stamp's strip (8.11): tags as chips, like a palette strip. Pinned tags come
first, then the current tag if it is neither, then the tags stamped most recently. Each
chip is in its tag's look color (a plain chip when it has none) with its name. Clicking
a chip makes it the current tag (and picks the Tag Stamp); right-click pins or unpins it.
The + hexagon pins a tag picked from the tree, or makes a new one.

Pins and recent tags are tag ids kept in the settings ("brush_pins", "brush_recent");
a tag the map doesn't have is skipped."""

import colorsys
import tkinter as tk

from ..colors import normalize_color
from ..photos import fill_color
from .icon_images import icon_image, scale_of
from .swatch_strip import Strip
from .theme import BORDER, FG, FIELD

RECENT = 8          # how many recently stamped tags the strip shows
DARK_TEXT, LIGHT_TEXT = "#15171c", "#f2efe6"


def tag_color(doc, tid):
    """The color a tag's chip shows: its look's (or the nearest ancestor's), or None."""
    src = doc.fill_source(tid)
    return normalize_color(fill_color(src[1])) if src else None


def text_on(color):
    """Dark or light text, whichever reads better on `color`."""
    r, g, b = (int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    return DARK_TEXT if colorsys.rgb_to_hls(r, g, b)[1] > 0.55 else LIGHT_TEXT


class TagStrip(Strip):
    def __init__(self, parent, app, tooltips=False, max_width=None):
        super().__init__(parent, app, tooltips, app.add_brush_pin,
                         "Pin a tag to this strip, or make a new one", max_width)
        c = self.canvas
        for b in ("<Button-3>",) + (("<Button-2>",) if app.is_mac else ()):
            c.bind(b, self._context)
        self.menu = tk.Menu(c, tearoff=False)

    def items(self):
        """(tag id, "pinned" | "brush" | "recent"), in strip order."""
        app, doc = self.app, self.app.doc
        pins = [t for t in app.brush_pins if t in doc.tags]
        out = [(t, "pinned") for t in pins]
        if app.brush_tag in doc.tags and app.brush_tag not in pins:
            out.append((app.brush_tag, "brush"))
        shown = {t for t, _kind in out}
        recent = [t for t in app.brush_recent if t in doc.tags and t not in shown]
        return out + [(t, "recent") for t in recent[:RECENT]]

    def draw_item(self, i, item, x, tag):
        tid, kind = item
        c, s, doc = self.canvas, self.s, self.app.doc
        font = self.app.fonts.small
        name = doc.tags[tid].name
        pad = self.app.px(7)
        w = font.measure(name) + 2 * pad
        top, bottom = s * 0.14, s * 0.86
        color = tag_color(doc, tid)
        chosen = tid == self.app.brush_tag
        c.create_rectangle(x, top, x + w, bottom, fill=color or FIELD,
                           outline=FG if chosen else (BORDER if color is None else ""),
                           width=2 if chosen else 1, tags=(tag,))
        c.create_text(x + w / 2, s / 2, text=name, font=font,
                      fill=text_on(color) if color else FG, tags=(tag,))
        if kind == "pinned":   # a small corner mark (icon tag-chip-pin), so pins stand out
            c.create_image(x, top, anchor="nw", tags=(tag,), image=icon_image(
                "tag-chip-pin", scale_of(self.app.px), master=c))
        return w

    def text(self, item):
        tid, kind = item
        what = {"pinned": "pinned; right-click to unpin",
                "brush": "the current tag; right-click to pin it",
                "recent": "used recently; right-click to pin it"}[kind]
        return f"{self.app.doc.path(tid)}  ({what})"

    def pick(self, i, item):
        self.app.pick_brush_tag(item[0])

    def index_of(self, tid):
        return next((i for i, (t, _k) in enumerate(self.items()) if t == tid), None)

    def _context(self, e):
        i = self._index(e)
        if i is None:
            return
        tid, kind = self.items()[i]
        name = self.app.doc.tags[tid].name
        m = self.menu
        m.delete(0, "end")
        if kind == "pinned":
            m.add_command(label=f"Unpin “{name}”",
                          command=lambda: self.app.unpin_brush_tag(tid))
        else:
            m.add_command(label=f"Pin “{name}”",
                          command=lambda: self.app.pin_brush_tag(tid))
        m.tk_popup(e.x_root, e.y_root)
        m.grab_release()


def fill_tag_menu(menu, doc, command, parent=None):
    """The tag tree as nested menus: a tag with children is a submenu whose first entry
    is the tag itself. `command(tid)` runs for the one chosen."""
    for tid in doc.children(parent):
        name = doc.tags[tid].name
        if doc.children(tid):
            sub = tk.Menu(menu, tearoff=False)
            sub.add_command(label=name, command=lambda t=tid: command(t))
            sub.add_separator()
            fill_tag_menu(sub, doc, command, tid)
            menu.add_cascade(label=name, menu=sub)
        else:
            menu.add_command(label=name, command=lambda t=tid: command(t))

