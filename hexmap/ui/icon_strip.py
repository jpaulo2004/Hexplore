"""The Icon Stamp's strip (8.09): the icons of the icon palette on show, like the
Paintbrush's swatch strip. Click an icon to stamp with it; drag one onto the map to drop
it exactly where you let go (one that keeps its position lands at its saved spot in that
hex). Right-click an icon of your own palette to edit, rename or remove it. Pointing at
an icon names it in the status bar (in Annotate's strip, in a tooltip)."""

import tkinter as tk
from tkinter import messagebox

from ..colors import CELL
from ..icons import PATTERN
from ..patterns import hex_points, swatch_color
from ..model import EDIT_ICON_PALETTES
from ..render import draw_icon
from .dialogs import StringDialog
from .icon_images import NORMAL, STATE2, icon_image
from .swatch_strip import Strip

THUMB_R = 24 * 0.48   # the radius of icon-thumb's hex at 100%
PATTERN_FIT = 0.86    # a pattern icon's swatch-colored hex, inside the thumb's frame


def icon_text(doc, icon):
    """A palette icon for the status bar: its name, whether it keeps its position, and the
    tags it carries (8.10)."""
    text = icon.name or icon.label()
    if icon.keeps_position:
        text += "  (keeps its position: it goes to its saved spot in the hex)"
    tags = [doc.tags[t].name for t in icon.carried_tags if t in doc.tags]
    return text + ("    tags: " + ", ".join(tags) if tags else "")


def draw_icon_thumb(canvas, icon, cx, cy, r, family, tags=(), selected=False):
    """An icon on a small hex of radius r, as the strip and the icon palette manager show
    them: at the hex's center, not too big, a dot in the corner when it keeps its
    position. The hex (framed when selected) and the dot are icons icon-thumb and
    icon-thumb-dot (9.17), their 24-pixel size scaled to r."""
    scale = r / THUMB_R
    canvas.create_image(cx, cy, tags=tags, image=icon_image(
        "icon-thumb", scale, STATE2 if selected else NORMAL, canvas, canvas.cget("bg")))
    if icon.shape == PATTERN:   # on its swatch's color, filling the hex (11.14)
        rr = r * PATTERN_FIT
        color = swatch_color(icon.pattern)
        canvas.create_polygon([v for x, y in hex_points(rr, True) for v in (cx + x, cy + y)],
                              fill=color, outline="", tags=tags)
        shown = icon.copy()
        shown.x = shown.y = 0.0
        shown.scale = 1.0
        draw_icon(canvas, shown, cx, cy, rr, True, color, family, tags)
        return
    shown = icon.copy()
    shown.x = shown.y = 0.0
    shown.scale = min(shown.scale, 1.2)
    draw_icon(canvas, shown, cx, cy, r * 1.45, True, CELL, family, tags)
    if icon.keeps_position:
        canvas.create_image(cx, cy, tags=tags,
                            image=icon_image("icon-thumb-dot", scale, master=canvas))


class IconStrip(Strip):
    def __init__(self, parent, app, tooltips=False, on_add=None, max_width=None):
        super().__init__(parent, app, tooltips, on_add, "Add an icon to this palette",
                         max_width)
        self.palette = None
        self._drag = None
        c = self.canvas
        # A press picks the icon or, if the pointer moves, starts dragging it to the map.
        c.bind("<Button-1>", self._press)
        c.bind("<B1-Motion>", self._drag_motion)
        c.bind("<ButtonRelease-1>", self._release)
        for b in ("<Button-3>",) + (("<Button-2>",) if app.is_mac else ()):
            c.bind(b, self._context)
        self.menu = tk.Menu(c, tearoff=False)

    def set_palette(self, palette):
        self.palette = palette
        self.redraw()

    def items(self):
        return list(self.palette.icons) if self.palette is not None else []

    def draw_item(self, i, icon, x, tag):
        s = self.s
        selected = icon.id == self.app.stamp_icon
        draw_icon_thumb(self.canvas, icon, x + s / 2, s / 2, s * 0.48,
                        self.app.fonts.ui.actual("family"), (tag,), selected)
        return s

    def text(self, icon):
        return icon_text(self.app.doc, icon)

    def pick(self, i, icon):
        self.app.set_stamp_icon(icon.id)

    def index_of(self, iid):
        return next((i for i, icon in enumerate(self.items()) if icon.id == iid), None)

    # ------------------------------------------------ click, or drag onto the map
    def _press(self, e):
        i = self._index(e)
        if self.tooltip is not None:
            self.tooltip.hide()
        self._drag = None if i is None else {"icon": self.items()[i], "i": i, "x": e.x_root,
                                             "y": e.y_root, "moved": False}

    def _drag_motion(self, e):
        d = self._drag
        if d is None:
            return
        if not d["moved"] and abs(e.x_root - d["x"]) + abs(e.y_root - d["y"]) > 5:
            d["moved"] = True
            self.app.root.configure(cursor="plus")
        if d["moved"]:
            self.app.drag_icon_over(e.x_root, e.y_root)

    def _release(self, e):
        d, self._drag = self._drag, None
        if d is None:
            return
        if d["moved"]:
            self.app.root.configure(cursor="")
            self.app.drop_icon(d["icon"].id, e.x_root, e.y_root)
        else:
            self.pick(d["i"], d["icon"])

    # ------------------------------------------------ your own palette's icons
    def _context(self, e):
        i = self._index(e)
        if i is None or self.palette is None or self.palette.builtin:
            return
        iid = self.items()[i].id
        m = self.menu
        m.delete(0, "end")
        m.add_command(label="Edit icon...",
                      command=lambda: self.app.edit_palette_icon(self.palette.id, iid))
        m.add_command(label="Rename...", command=lambda: self._rename(iid))
        m.add_command(label="Remove from palette", command=lambda: self._remove(iid))
        m.tk_popup(e.x_root, e.y_root)
        m.grab_release()

    def _allowed(self):
        if self.app.doc.allows(EDIT_ICON_PALETTES):
            return True
        self.app.explain_blocked(EDIT_ICON_PALETTES)
        return False

    def _rename(self, iid):
        icon = self.app.doc.palette_icon(iid)
        if icon is None or not self._allowed():
            return
        name = StringDialog(self, self.app.px, "Rename icon", "Icon name:",
                            icon.name or icon.label()).show()
        if name and name.strip():
            self.app.doc.update_palette_icon(self.palette.id, iid, {"name": name.strip()},
                                             label="Rename palette icon")

    def _remove(self, iid):
        icon = self.app.doc.palette_icon(iid)
        if icon is None or not self._allowed():
            return
        if messagebox.askyesno("Remove icon", f"Remove “{icon.name or icon.label()}” from "
                               f"“{self.palette.name}”?\n\nIcons already stamped stay. You "
                               "can undo this.", parent=self):
            self.app.doc.remove_palette_icon(self.palette.id, iid)
