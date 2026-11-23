"""The floating hover window.

It is drawn as items on the map canvas rather than as a separate widget.
Canvas items never take mouse events away from the canvas, so the map keeps
receiving clicks, drags and the wheel everywhere; only a press on the header
starts dragging the window. Its items are updated in place (never deleted and
recreated), which keeps it from flickering. Its place is a `Spot`, as the panels
floating over the map have (7.25).
"""

import tkinter as tk

from .floating import Spot
from .theme import ACCENT, BORDER, BUTTON, FG, MUTED, PANEL

TAG = "hud"
HEAD_TAG = "hud-head"
STASH_TAG = "hud-stash"   # the stash button in the header (7.27)
DOCK_TAG = "hud-dock"     # the dock button: into the left panel (8.03)


class HoverCard:
    def __init__(self, canvas, fonts, px, position=None, visible=True):
        self.canvas = canvas
        self.fonts = fonts
        self.px = px
        self.width = px(300)
        self.pad = px(10)
        self.header_h = px(22)
        self.default = Spot(px(12), px(12), "left", "bottom")
        self.spot = Spot.from_dict(position, self.default)
        self.visible = visible
        self._drag = None
        self._content = None
        self._rect = (0, 0, 0, 0)

        c = canvas
        self.bg = c.create_rectangle(0, 0, 1, 1, fill=PANEL, outline=BORDER, tags=(TAG,))
        self.head = c.create_rectangle(0, 0, 1, 1, fill=BUTTON, outline="", tags=(TAG, HEAD_TAG))
        self.head_text = c.create_text(0, 0, text="HOVER", anchor="w", fill=MUTED,
                                       font=fonts.header, tags=(TAG, HEAD_TAG))
        self.grip = [c.create_oval(0, 0, 1, 1, fill=MUTED, outline="", tags=(TAG, HEAD_TAG))
                     for _ in range(6)]
        # The stash symbol (a bar with an arrow up to it), drawn as the panels' is.
        w = max(1.0, px(1.6))
        self.stash_box = c.create_rectangle(0, 0, 1, 1, fill=BUTTON, outline="",
                                            tags=(TAG, STASH_TAG))
        self.stash_marks = [c.create_line(0, 0, 1, 1, fill=MUTED, width=w, capstyle="round",
                                          joinstyle="round", tags=(TAG, STASH_TAG))
                            for _ in range(2)]
        self._stash_rect = (0, 0, 0, 0)
        # The dock symbol (an arrow into a bar at the left), shown only in Paint (8.03).
        self.dock_box = c.create_rectangle(0, 0, 1, 1, fill=BUTTON, outline="",
                                           tags=(TAG, DOCK_TAG))
        self.dock_marks = [c.create_line(0, 0, 1, 1, fill=MUTED, width=w, capstyle="round",
                                         joinstyle="round", tags=(TAG, DOCK_TAG))
                           for _ in range(3)]
        self._dock_rect = (0, 0, 0, 0)
        self.dock_shown = True
        wrap = self.width - 2 * self.pad
        self.title = c.create_text(0, 0, anchor="nw", fill=FG, font=fonts.bold, width=wrap,
                                   tags=(TAG,))
        self.body = c.create_text(0, 0, anchor="nw", fill=FG, font=fonts.small, width=wrap,
                                  tags=(TAG,))
        self.coords = c.create_text(0, 0, anchor="nw", fill=MUTED, font=fonts.small_mono,
                                    width=wrap, tags=(TAG,))
        # Links to other Levels, one clickable line each: [(item, far end)]. While the
        # card shows links, the pointer can move onto it to click one (see MapView).
        self._links = []
        self.set_visible(visible)

    # ------------------------------------------------------------ content
    def set_content(self, title, body="", coords="", muted_title=False, links=()):
        """`links` are (text, far end) pairs, shown as clickable lines."""
        links = tuple(links)
        key = (title, body, coords, muted_title, links)
        if key == self._content:
            return
        self._content = key
        c = self.canvas
        for item, _end in self._links:
            c.delete(item)
        wrap = self.width - 2 * self.pad
        self._links = [(c.create_text(0, 0, anchor="nw", fill=ACCENT, font=self.fonts.small,
                                      width=wrap, text=text, tags=(TAG,),
                                      state="normal" if self.visible else "hidden"), end)
                       for text, end in links]
        # A placeholder name (no name typed) is muted and italic.
        c.itemconfigure(self.title, text=title, fill=MUTED if muted_title else FG,
                        font=self.fonts.bold_italic if muted_title else self.fonts.bold)
        c.itemconfigure(self.body, text=body)
        c.itemconfigure(self.coords, text=coords)
        self.layout()

    def _text_height(self, item):
        if not self.canvas.itemcget(item, "text"):
            return 0
        bb = self.canvas.bbox(item)
        return 0 if bb is None else bb[3] - bb[1]

    # ------------------------------------------------------------ layout
    def layout(self):
        if not self.visible:
            return
        c = self.canvas
        cw, ch = max(1, c.winfo_width()), max(1, c.winfo_height())
        pad, gap = self.pad, self.px(6)
        items = [self.title, self.body] + [item for item, _ in self._links] + [self.coords]
        heights = [self._text_height(i) for i in items]
        h = self.header_h + pad + sum(heights) + gap * sum(1 for x in heights[1:] if x) + pad
        w = self.width
        left, top = self.spot.box(cw, ch, w, h)
        self._rect = (left, top, left + w, top + h)

        c.coords(self.bg, left, top, left + w, top + h)
        c.coords(self.head, left + 1, top + 1, left + w - 1, top + self.header_h)
        c.coords(self.head_text, left + pad, top + self.header_h / 2 + 0.5)
        r = max(1.0, self.px(1.5))
        gx = left + w - pad - self.px(14)
        for i, dot in enumerate(self.grip):
            x = gx + (i % 3) * self.px(6)
            y = top + self.header_h / 2 + (-1 if i < 3 else 1) * self.px(3)
            c.coords(dot, x - r, y - r, x + r, y + r)
        s = self.px(18)
        sx, sy = gx - self.px(10) - s, top + (self.header_h - s) / 2
        self._stash_rect = (sx, sy, sx + s, sy + s)
        c.coords(self.stash_box, *self._stash_rect)
        c.coords(self.stash_marks[0], sx + 0.25 * s, sy + 0.24 * s, sx + 0.75 * s, sy + 0.24 * s)
        c.coords(self.stash_marks[1], sx + 0.3 * s, sy + 0.68 * s, sx + 0.5 * s, sy + 0.44 * s,
                 sx + 0.7 * s, sy + 0.68 * s)
        dx = sx - self.px(6) - s
        self._dock_rect = (dx, sy, dx + s, sy + s) if self.dock_shown else (0, 0, 0, 0)
        c.coords(self.dock_box, *self._dock_rect)
        for item, pts in zip(self.dock_marks, ((0.2, 0.22, 0.2, 0.78), (0.8, 0.5, 0.34, 0.5),
                                               (0.5, 0.34, 0.34, 0.5, 0.5, 0.66))):
            c.coords(item, *[(dx if i % 2 == 0 else sy) + p * s for i, p in enumerate(pts)])
        c.itemconfigure(DOCK_TAG, state="normal" if self.dock_shown else "hidden")
        y = top + self.header_h + pad
        for item, ih in zip(items, heights):
            c.coords(item, left + pad, y)
            if ih:
                y += ih + gap
        c.tag_raise(TAG)

    def set_visible(self, visible):
        self.visible = visible
        self.canvas.itemconfigure(TAG, state="normal" if visible else "hidden")
        if visible:
            self.layout()

    # ------------------------------------------------------------ links
    def has_links(self):
        return self.visible and bool(self._links)

    def contains(self, x, y):
        x0, y0, x1, y1 = self._rect
        return self.visible and x0 <= x <= x1 and y0 <= y <= y1

    def link_at(self, x, y):
        """The far end of the link line at (x, y), or None."""
        if not self.visible:
            return None
        for item, end in self._links:
            bb = self.canvas.bbox(item)
            if bb is not None and bb[0] <= x <= bb[2] and bb[1] <= y <= bb[3]:
                return end
        return None

    def hit_stash(self, x, y):
        x0, y0, x1, y1 = self._stash_rect
        return self.visible and x0 <= x <= x1 and y0 <= y <= y1

    def show_dock(self, shown):
        """The dock button shows where docking means something: in Paint."""
        if shown != self.dock_shown:
            self.dock_shown = shown
            self.layout()

    def hit_dock(self, x, y):
        x0, y0, x1, y1 = self._dock_rect
        return self.visible and self.dock_shown and x0 <= x <= x1 and y0 <= y <= y1

    # ------------------------------------------------------------ dragging
    def hit_header(self, x, y):
        if not self.visible:
            return False
        x0, y0, x1, _ = self._rect
        return x0 <= x <= x1 and y0 <= y <= y0 + self.header_h

    def drag_start(self, x, y):
        self._drag = (x - self._rect[0], y - self._rect[1])

    def drag_to(self, x, y):
        dx, dy = self._drag
        c = self.canvas
        x0, y0, x1, y1 = self._rect
        # Measured from the nearer side and edge, so content changes grow the box away.
        self.spot = Spot.at(x - dx, y - dy, x1 - x0, y1 - y0, max(1, c.winfo_width()),
                            max(1, c.winfo_height()))
        self.layout()

    def drag_end(self):
        self._drag = None

    def position(self):
        return self.spot.to_dict()

    def reset(self):
        """Back to its default place, the map's bottom left (S1-24)."""
        self.spot = self.default.copy()
        self.layout()


class HoverPanel:
    """The hover window docked in the left panel (8.03): the same content as the card
    (`set_content` takes the same values), as widgets in a section's body. Its text
    wraps to the panel's width; link lines are clickable (`on_link(end)`)."""

    def __init__(self, parent, fonts, px, on_link):
        self.fonts, self.px, self.on_link = fonts, px, on_link
        self.frame = tk.Frame(parent, bg=PANEL)
        self.frame.pack(fill="x")
        opts = dict(bg=PANEL, anchor="w", justify="left")
        self.title = tk.Label(self.frame, fg=FG, font=fonts.bold, **opts)
        self.title.pack(fill="x", pady=(0, px(4)))
        self.body = tk.Label(self.frame, fg=FG, font=fonts.small, **opts)
        self.links = tk.Frame(self.frame, bg=PANEL)
        self.coords = tk.Label(self.frame, fg=MUTED, font=fonts.small_mono, **opts)
        self._content = None
        self._link_labels = []
        self.frame.bind("<Configure>", self._wrap)

    def _wrap(self, e=None):
        w = max(self.px(80), self.frame.winfo_width() - self.px(4))
        for lbl in [self.title, self.body, self.coords] + self._link_labels:
            lbl.configure(wraplength=w)

    def set_content(self, title, body="", coords="", muted_title=False, links=()):
        links = tuple(links)
        key = (title, body, coords, muted_title, links)
        if key == self._content:
            return
        self._content = key
        self.title.configure(text=title, fg=MUTED if muted_title else FG,
                             font=self.fonts.bold_italic if muted_title else self.fonts.bold)
        for lbl in self._link_labels:
            lbl.destroy()
        self._link_labels = []
        for text, end in links:
            lbl = tk.Label(self.links, text=text, fg=ACCENT, bg=PANEL, font=self.fonts.small,
                           anchor="w", justify="left", cursor="hand2")
            lbl.pack(fill="x")
            lbl.bind("<Button-1>", lambda e, end=end: self.on_link(end))
            self._link_labels.append(lbl)
        # Only the parts with something in them take room, in the card's order.
        for part, shown in ((self.body, bool(body)), (self.links, bool(links)),
                            (self.coords, bool(coords))):
            part.pack_forget()
            if shown:
                part.pack(fill="x", pady=(0, self.px(4)))
        self.body.configure(text=body)
        self.coords.configure(text=coords)
        self._wrap()
