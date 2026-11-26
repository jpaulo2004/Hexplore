"""The floating hover window, and the same docked in the left panel (8.03).

It is drawn as items on the map canvas rather than as a separate widget.
Canvas items never take mouse events away from the canvas, so the map keeps
receiving clicks, drags and the wheel everywhere; only a press on the header
starts dragging the window, and (10.10) a press on a fold row folds it. Its items are
updated in place (never deleted and recreated), which keeps it from flickering. Its
place is a `Spot`, as the panels floating over the map have (7.25).

Top to bottom (10.10): the name, the hex's notes and attachment, the portals, then
three folds, each with a triangle: Coordinates, Tags & Fields, Icons (`SECTIONS`). A
folded one shows just its title; one with nothing in it doesn't show. The folds are
the app's (kept in the settings), the same in both windows.
"""

import tkinter as tk

from .floating import Spot, draw_grip
from .icon_images import icon_image, scale_of
from . import theme

TAG = "hud"
HEAD_TAG = "hud-head"
STASH_TAG = "hud-stash"   # the stash button in the header (7.27)
DOCK_TAG = "hud-dock"     # the dock button: into the left panel (8.03)
FOLD_TAG = "hud-fold"     # the fold rows (10.10)
# The folds, in their order (10.10): (key, title). The coordinates are in the small
# monospaced font, muted, as before.
SECTIONS = (("coords", "Coordinates"), ("tags", "Tags & Fields"), ("icons", "Icons"))


def chevron(folded, px, master, bg):
    """A fold row's triangle: the image set's small chevron, right when folded."""
    return icon_image("chevron-right-10" if folded else "chevron-down-10", scale_of(px),
                      master=master, bg=bg)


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
        self.bg = c.create_rectangle(0, 0, 1, 1, fill=theme.PANEL, outline=theme.BORDER,
                                     tags=(TAG,))
        self.head = c.create_rectangle(0, 0, 1, 1, fill=theme.BUTTON, outline="",
                                       tags=(TAG, HEAD_TAG))
        self.head_text = c.create_text(0, 0, text="HOVER", anchor="w", fill=theme.MUTED,
                                       font=fonts.header, tags=(TAG, HEAD_TAG))
        # The grip, the stash symbol and the dock symbol are the panels' icons (9.17):
        # grip-row, stash and dock (dock shown only in Paint, 8.03).
        scale = scale_of(px)
        self.grip = draw_grip(c, 0, 0, px, (TAG, HEAD_TAG), theme.BUTTON)
        self.stash_box = c.create_rectangle(0, 0, 1, 1, fill=theme.BUTTON, outline="",
                                            tags=(TAG, STASH_TAG))
        self.stash_mark = c.create_image(0, 0, tags=(TAG, STASH_TAG), image=icon_image(
            "stash", scale, master=c, bg=theme.BUTTON))
        self._stash_rect = (0, 0, 0, 0)
        self.dock_box = c.create_rectangle(0, 0, 1, 1, fill=theme.BUTTON, outline="",
                                           tags=(TAG, DOCK_TAG))
        self.dock_mark = c.create_image(0, 0, tags=(TAG, DOCK_TAG), image=icon_image(
            "dock", scale, master=c, bg=theme.BUTTON))
        self._dock_rect = (0, 0, 0, 0)
        self.dock_shown = True
        wrap = self.width - 2 * self.pad
        self.title = c.create_text(0, 0, anchor="nw", fill=theme.FG, font=fonts.bold, width=wrap,
                                   tags=(TAG,))
        self.body = c.create_text(0, 0, anchor="nw", fill=theme.FG, font=fonts.small, width=wrap,
                                  tags=(TAG,))
        # The folds (10.10): {key: (triangle, title, text)}, and where each row is.
        self.folded = set()
        self.sections = {}
        for key, name in SECTIONS:
            self.sections[key] = (
                c.create_image(0, 0, anchor="w", tags=(TAG, FOLD_TAG),
                               image=chevron(False, px, c, theme.PANEL)),
                c.create_text(0, 0, anchor="w", text=name, fill=theme.MUTED, font=fonts.header,
                              tags=(TAG, FOLD_TAG)),
                c.create_text(0, 0, anchor="nw", width=wrap, tags=(TAG,),
                              fill=theme.MUTED if key == "coords" else theme.FG,
                              font=fonts.small_mono if key == "coords" else fonts.small))
        self._rows = {}
        self.row_h = px(18)
        # Links to other Levels, one clickable line each: [(item, far end)].
        self._links = []
        # Each item's state as last set (layout runs on every hover change, so it sets
        # only what changed); forgotten when set_visible sets them all.
        self._states = {}
        self._coords = {}   # each item's coordinates as last set (layout's, likewise)
        self._opts = {}     # and set_content's options
        self.set_visible(visible)

    # ------------------------------------------------------------ content
    def set_content(self, title, body="", muted_title=False, links=(), sections=()):
        """`body` is the notes and attachment; `links` (text, far end) pairs, shown as
        clickable lines; `sections` {key: text} for the folds (`SECTIONS`)."""
        links = tuple(links)
        sections = dict(sections)
        key = (title, body, muted_title, links, tuple(sorted(sections.items())))
        if key == self._content:
            return
        self._content = key
        c = self.canvas
        for item, _end in self._links:
            c.delete(item)
            self._coords.pop(item, None)
        wrap = self.width - 2 * self.pad
        self._links = [(c.create_text(0, 0, anchor="nw", fill=theme.ACCENT, font=self.fonts.small,
                                      width=wrap, text=text, tags=(TAG,),
                                      state="normal" if self.visible else "hidden"), end)
                       for text, end in links]
        # A placeholder name (no name typed) is muted and italic.
        self._set(self.title, text=title, fill=theme.MUTED if muted_title else theme.FG,
                  font=self.fonts.bold_italic if muted_title else self.fonts.bold)
        self._set(self.body, text=body)
        for k, (_img, _name, text) in self.sections.items():
            self._set(text, text=sections.get(k, ""))
        self.layout()

    def set_folded(self, folded):
        """Fold these sections (keys), unfold the rest."""
        folded = set(folded)
        if folded != self.folded:
            self.folded = folded
            for k, (img, _name, _text) in self.sections.items():
                self.canvas.itemconfigure(img, image=chevron(k in folded, self.px, self.canvas,
                                                             theme.PANEL))
            self.layout()

    def section_text(self, key):
        return self.canvas.itemcget(self.sections[key][2], "text")

    def _set(self, item, **opts):
        """Configure an item with what changed only (as _at, Tk redraws the area of an
        item that is configured)."""
        had = self._opts.setdefault(item, {})
        new = {k: v for k, v in opts.items() if had.get(k) != v}
        if new:
            self.canvas.itemconfigure(item, **new)
            had.update(new)

    def _at(self, item, *coords):
        """Move an item, only when it moves: Tk redraws the area under an item whose
        coordinates are set, the map's hexes there included, even to where it was."""
        if self._coords.get(item) != coords:
            self.canvas.coords(item, *coords)
            self._coords[item] = coords

    def _show(self, item, shown):
        state = "normal" if shown else "hidden"
        if self._states.get(item) != state:
            self.canvas.itemconfigure(item, state=state)
            self._states[item] = state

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
        items = [self.title, self.body] + [item for item, _ in self._links]
        heights = [self._text_height(i) for i in items]
        # The folds with something in them: a row each, and their text when unfolded.
        shown = []
        for key, _name in SECTIONS:
            text = self.sections[key][2]
            # A hidden item has no box to measure: shown first, hidden below if folded.
            self._show(text, c.itemcget(text, "text"))
            th = self._text_height(text)
            if th:
                shown.append((key, 0 if key in self.folded else th + gap))
        # The content's height as laid out below: each text and open fold is followed by
        # a gap, a fold row by none; the last gap gives way to the bottom padding.
        rel = sum(ih + gap for ih in heights if ih)
        rel += sum(self.row_h + open_h for _k, open_h in shown)
        last_gap = gap if (shown[-1][1] if shown else any(heights)) else 0
        h = self.header_h + pad + rel - last_gap + pad
        w = self.width
        left, top = self.spot.box(cw, ch, w, h)
        self._rect = (left, top, left + w, top + h)

        self._at(self.bg, left, top, left + w, top + h)
        self._at(self.head, left + 1, top + 1, left + w - 1, top + self.header_h)
        self._at(self.head_text, left + pad, top + self.header_h / 2 + 0.5)
        gx = left + w - pad - self.px(14)   # the grip's first dot
        self._at(self.grip, gx + self.px(6), top + self.header_h / 2)
        s = self.px(18)
        sx, sy = gx - self.px(10) - s, top + (self.header_h - s) / 2
        self._stash_rect = (sx, sy, sx + s, sy + s)
        self._at(self.stash_box, *self._stash_rect)
        self._at(self.stash_mark, sx + s / 2, sy + s / 2)
        dx = sx - self.px(6) - s
        self._dock_rect = (dx, sy, dx + s, sy + s) if self.dock_shown else (0, 0, 0, 0)
        self._at(self.dock_box, *self._dock_rect)
        self._at(self.dock_mark, dx + s / 2, sy + s / 2)
        self._show(DOCK_TAG, self.dock_shown)
        y = top + self.header_h + pad
        for item, ih in zip(items, heights):
            self._at(item, left + pad, y)
            if ih:
                y += ih + gap
        self._rows = {}
        on = {key: open_h for key, open_h in shown}
        for key, _name in SECTIONS:
            img, name, text = self.sections[key]
            if key not in on:
                for item in (img, name, text):
                    self._show(item, False)
                continue
            mid = y + self.row_h / 2
            self._at(img, left + pad, mid)
            self._at(name, left + pad + self.px(14), mid)
            self._show(img, True)
            self._show(name, True)
            self._rows[key] = (left, y, left + w, y + self.row_h)   # the whole row folds
            y += self.row_h
            if on[key]:
                self._at(text, left + pad + self.px(14), y)
                y += on[key]
            self._show(text, on[key])
        c.tag_raise(TAG)

    def set_visible(self, visible):
        self.visible = visible
        self.canvas.itemconfigure(TAG, state="normal" if visible else "hidden")
        self._states = {}
        if visible:
            self.layout()

    def fold_at(self, x, y):
        """The key of the fold row at (x, y), or None (10.10)."""
        if not self.visible:
            return None
        for key, (x0, y0, x1, y1) in self._rows.items():
            if x0 <= x <= x1 and y0 <= y <= y1:
                return key
        return None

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
    wraps to the panel's width; link lines are clickable (`on_link(end)`), and so are
    the fold rows (`on_fold(key)`, 10.10)."""

    def __init__(self, parent, fonts, px, on_link, on_fold=None):
        self.fonts, self.px, self.on_link = fonts, px, on_link
        self.on_fold = on_fold
        self.frame = tk.Frame(parent, bg=theme.PANEL)
        self.frame.pack(fill="x")
        self.frame.fits_itself = True   # it wraps to the panel's width itself (10.12)
        opts = dict(bg=theme.PANEL, anchor="w", justify="left")
        self.title = tk.Label(self.frame, fg=theme.FG, font=fonts.bold, **opts)
        self.title.pack(fill="x", pady=(0, px(4)))
        self.body = tk.Label(self.frame, fg=theme.FG, font=fonts.small, **opts)
        self.links = tk.Frame(self.frame, bg=theme.PANEL)
        self.folded = set()
        # The folds (10.10): {key: (row, triangle, text)}.
        self.sections = {}
        for key, name in SECTIONS:
            row = tk.Frame(self.frame, bg=theme.PANEL, cursor="hand2")
            tri = tk.Label(row, bg=theme.PANEL, image=chevron(False, px, row, theme.PANEL),
                           cursor="hand2")
            tri.pack(side="left", padx=(0, px(4)))
            lbl = tk.Label(row, text=name, fg=theme.MUTED, font=fonts.header, bg=theme.PANEL,
                           cursor="hand2")
            lbl.pack(side="left")
            for w in (row, tri, lbl):
                w.bind("<Button-1>", lambda e, k=key: self.on_fold and self.on_fold(k))
            text = tk.Label(self.frame, fg=theme.MUTED if key == "coords" else theme.FG,
                            font=fonts.small_mono if key == "coords" else fonts.small, **opts)
            self.sections[key] = (row, tri, text)
        self._content = None
        self._link_labels = []
        self._packed = None     # what _pack showed last, so it repacks only on a change
        self._wrapped = None    # the width _wrap wrapped to last
        self.frame.bind("<Configure>", self._wrap)

    def _wrap_width(self):
        return max(self.px(80), self.frame.winfo_width() - self.px(4))

    def _wrap(self, e=None):
        w = self._wrap_width()
        if w == self._wrapped:
            return
        self._wrapped = w
        for lbl in [self.title, self.body] + self._link_labels:
            lbl.configure(wraplength=w)
        for _row, _tri, text in self.sections.values():
            text.configure(wraplength=max(self.px(60), w - self.px(14)))

    def set_content(self, title, body="", muted_title=False, links=(), sections=()):
        links = tuple(links)
        sections = dict(sections)
        key = (title, body, muted_title, links, tuple(sorted(sections.items())))
        if key == self._content:
            return
        self._content = key
        self.title.configure(text=title, fg=theme.MUTED if muted_title else theme.FG,
                             font=self.fonts.bold_italic if muted_title else self.fonts.bold)
        for lbl in self._link_labels:
            lbl.destroy()
        self._link_labels = []
        for text, end in links:
            lbl = tk.Label(self.links, text=text, fg=theme.ACCENT, bg=theme.PANEL,
                           font=self.fonts.small, anchor="w", justify="left", cursor="hand2",
                           wraplength=self._wrap_width())
            lbl.pack(fill="x")
            lbl.bind("<Button-1>", lambda e, end=end: self.on_link(end))
            self._link_labels.append(lbl)
        self.body.configure(text=body)
        for k, (_row, _tri, text) in self.sections.items():
            text.configure(text=sections.get(k, ""))
        self._pack()
        self._wrap()

    def set_folded(self, folded):
        folded = set(folded)
        if folded != self.folded:
            self.folded = folded
            for k, (row, tri, _text) in self.sections.items():
                tri.configure(image=chevron(k in folded, self.px, row, theme.PANEL))
            self._pack()

    def section_text(self, key):
        return self.sections[key][2].cget("text")

    def _pack(self):
        """Only the parts with something in them take room, in the card's order."""
        parts = [(self.body, bool(self.body.cget("text"))),
                 (self.links, bool(self._link_labels))]
        for key, _name in SECTIONS:
            row, _tri, text = self.sections[key]
            has = bool(text.cget("text"))
            parts.append((row, has))
            parts.append((text, has and key not in self.folded))
        layout = tuple(shown for _part, shown in parts)
        if layout == self._packed:
            return
        self._packed = layout
        for part, _shown in parts:
            part.pack_forget()
        for part, shown in parts:
            if shown:
                indent = self.px(14) if part in [t for _r, _t, t in self.sections.values()] \
                    else 0
                part.pack(fill="x", pady=(0, self.px(4)), padx=(indent, 0))
