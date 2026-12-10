"""Drag to reorder (7.12): press on an item, drag it up or down, and a line shows where
it will land; letting go there moves it. Used for the tag priority list, the Levels
and the left panel's sections (7.26): anything that can say where its items are can be
reordered.

`DragReorder` works on any widget, given:
- `extents()`: the items on show, in order, as (key, top, bottom) in the widget's own
  pixels;
- `on_drop(key, index)`: move `key` so it ends up at `index` in the new order;
- optionally `order()`: every key in order, when only some of them are on show (a
  scrolled list).
A drag starts with a press on the widget itself, or on the `handles` added (the
sections' headers); `view` is the part of the screen the widget is seen through, so
dragging past its edges scrolls.
`for_treeview()` supplies them for a flat ttk.Treeview.
"""

import tkinter as tk

from . import theme

THRESHOLD = 5   # pixels the pointer moves before a press becomes a drag


class DragReorder:
    def __init__(self, widget, extents, on_drop, can_drag=None, scroll=None, px=None,
                 order=None, handles=None, line_parent=None, view=None):
        self.widget = widget
        self.extents = extents
        self.order = order or (lambda: [k for k, _t, _b in self.extents()])
        self.on_drop = on_drop
        self.can_drag = can_drag or (lambda key: True)
        self.scroll = scroll          # scroll(direction) when dragging past an edge
        self.view = view or widget
        self._press = None
        thick = px(2) if px else 2
        # The drop line is placed over the widget; it lives in the widget's parent unless
        # it has to be made higher up to show above the items (the sections).
        self.line = tk.Frame(line_parent or widget.master, height=thick, bg=theme.ACCENT)
        self._thick = thick
        for w in [widget] if handles is None else handles:
            self.add_handle(w)

    def add_handle(self, w):
        """Let a press on w start a drag (of the item w lies in)."""
        w.bind("<ButtonPress-1>", self._on_press, add="+")
        w.bind("<B1-Motion>", self._on_motion, add="+")
        w.bind("<ButtonRelease-1>", self._on_release, add="+")

    def _y(self, e):
        """The pointer's height in the widget's own pixels (presses may come from a
        handle inside it)."""
        return e.y_root - self.widget.winfo_rooty()

    @property
    def dragging(self):
        return self._press is not None and self._press["moving"]

    def key_at(self, y):
        for key, top, bottom in self.extents():
            if top <= y < bottom:
                return key
        return None

    def drop_index(self, y):
        """Where an item let go at y lands: the number of items whose middle is above y."""
        return sum(1 for _key, top, bottom in self.extents() if (top + bottom) / 2.0 < y)

    def _on_press(self, e):
        y = self._y(e)
        key = self.key_at(y)
        self._press = {"key": key, "y": y, "moving": False} if key is not None else None

    def _on_motion(self, e):
        p = self._press
        if p is None:
            return None
        y = self._y(e)
        if not p["moving"]:
            if abs(y - p["y"]) < THRESHOLD:
                return None
            if not self.can_drag(p["key"]):
                self._press = None
                return None
            p["moving"] = True
            self.widget.configure(cursor="sb_v_double_arrow")
        if self.scroll is not None:
            top = self.view.winfo_rooty()
            if e.y_root < top:
                self.scroll(-1)
            elif e.y_root > top + self.view.winfo_height():
                self.scroll(1)
        self._show_line(self.drop_index(self._y(e)))
        return "break"   # the widget's own drag handling (Treeview selection) stays out

    def _show_line(self, index):
        items = self.extents()
        if not items:
            return
        y = items[index][1] if index < len(items) else items[-1][2]
        y = max(0, min(self.widget.winfo_height() - self._thick, y - self._thick // 2))
        self.line.place(in_=self.widget, x=0, y=y, relwidth=1.0)
        self.line.lift()

    def _on_release(self, e):
        p, self._press = self._press, None
        if p is None or not p["moving"]:
            return None
        self.line.place_forget()
        self.widget.configure(cursor="")
        keys, shown = self.order(), self.extents()
        i = self.drop_index(self._y(e))
        # The gap let go at, as a place in the whole list (it may scroll).
        if i < len(shown):
            index = keys.index(shown[i][0])
        else:
            index = keys.index(shown[-1][0]) + 1 if shown else len(keys)
        old = keys.index(p["key"]) if p["key"] in keys else None
        if old is not None:
            new = index - 1 if index > old else index   # counted without the item itself
            if new != old:
                self.on_drop(p["key"], new)
        return "break"


def merged_order(saved, default):
    """A remembered order of `default`'s keys: those it knows in its order (once each),
    and any it doesn't know at their own place in `default`."""
    order = [k for k in saved if k in default] if isinstance(saved, list) else []
    order = list(dict.fromkeys(order))
    for i, key in enumerate(default):
        if key not in order:
            order.insert(min(i, len(order)), key)
    return order


def for_treeview(tree, on_drop, can_drag=None, px=None):
    """Drag to reorder the rows of a flat Treeview (rows scrolled out of view are left
    out of the extents; dragging past an edge scrolls)."""

    def extents():
        out = []
        for iid in tree.get_children():
            box = tree.bbox(iid)
            if box:
                out.append((iid, box[1], box[1] + box[3]))
        return out
    return DragReorder(tree, extents, on_drop, can_drag,
                       scroll=lambda d: tree.yview_scroll(d, "units"), px=px,
                       order=lambda: list(tree.get_children()))
