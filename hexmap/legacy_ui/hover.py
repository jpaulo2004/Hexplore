"""The floating hover window, and the same docked in the left panel (8.03).

It is drawn as items on the map canvas rather than as a separate widget.
Canvas items never take mouse events away from the canvas, so the map keeps
receiving clicks, drags and the wheel everywhere; only a press on the header
starts dragging the window, and (10.10) a press on a fold row folds it. Its items are
updated in place (never deleted and recreated), which keeps it from flickering. Its
place is a `Spot`, as the panels floating over the map have (7.25).

Top to bottom (11.06): the name, the hex's notes and attachment, then five folds,
each with a triangle: Coordinates, Routes, Portals, Tags & Fields, Icons (`SECTIONS`).
A folded one shows just its title; one with nothing in it doesn't show. The folds are
the app's (kept in the settings), the same in both windows. The Routes fold has a line
per route, a short sample of its style and its name; the Portals fold a line per
portal, in its marker's color, clickable when the portal can be gone through.
"""

import tkinter as tk

from ..path_draw import dash, shaped, widths
from ..paths import STRAIGHT, PathStyle
from .floating import Spot, draw_grip
from .icon_images import icon_image, scale_of
from .widgets import Tooltip
from . import theme

TAG = "hud"
HEAD_TAG = "hud-head"
STASH_TAG = "hud-stash"   # the stash button in the header (7.27)
DOCK_TAG = "hud-dock"     # the dock button: into the left panel (8.03)
FOLD_TAG = "hud-fold"     # the fold rows (10.10)
# The folds, in their order (10.10): (key, title). The coordinates are in the small
# monospaced font, muted, as before.
SECTIONS = (("coords", "Coordinates"), ("routes", "Routes"), ("portals", "Portals"),
            ("tags", "Tags & Fields"), ("icons", "Icons"))
LISTS = ("routes", "portals")   # the folds holding rows of their own; the rest hold text
# The kinds of route the Routes fold lists, each switched on or off in View > Routes in
# the Hover Window (11.07), in Document.hex_routes's order: (key, the menu's label).
ROUTE_KINDS = (("crossing", "Crossing"), ("bordering", "Bordering"), ("endpoints", "Endpoints"))
SAMPLE_W = 30       # design pixels across a route's sample, the text after it
SAMPLE_SIZE = 24    # the hex size (design pixels) a sample's width and waves are drawn at
SAMPLE_MAX = 7      # and the widest its line gets


def route_sample(look, px):
    """A route's style sample, one short stroke: (points, line width, border width or
    0, dash pattern or None), the points as x, y pairs flat, from x 0 across, on y 0.
    `look` is (color, width, line, border, border_color), the style's look."""
    color, width, line, border, border_color = look
    st = PathStyle("ps_sample", "", color, width, line, STRAIGHT, border, border_color)
    size = px(SAMPLE_SIZE)
    w, b = widths(st, size)
    if w > px(SAMPLE_MAX):   # very wide styles: as wide as the line of text allows
        w = float(px(SAMPLE_MAX))
        b = w + 2 * max(1.0, w * 0.3) if border else 0.0
    inset = max(w, b) / 2 + 1
    pts = shaped([(inset, 0.0), (px(SAMPLE_W - 6) - inset, 0.0)], st, size)
    return [v for xy in pts for v in xy], w, b, dash(st, w)


def sample_canvas(parent, look, px, height):
    """A small canvas with a route's style sample on it (`look` as route_sample takes
    it; None leaves it empty), for the docked hover window and the Showcase card."""
    cv = tk.Canvas(parent, width=px(SAMPLE_W), height=height, bg=theme.PANEL,
                   highlightthickness=0, bd=0)
    draw_sample(cv, look, px, height)
    return cv


def draw_sample(cv, look, px, height):
    """Draw a route's style sample on a sample canvas, in place of what it showed."""
    cv.delete("all")
    if look is not None:
        pts, w, b, pattern = route_sample(look, px)
        flat = [v + (height / 2 if j % 2 else 0) for j, v in enumerate(pts)]
        extra = {"dash": pattern} if pattern else {}
        if b:
            cv.create_line(flat, fill=look[4], width=b, capstyle="round", joinstyle="round",
                           **extra)
        cv.create_line(flat, fill=look[0], width=w, capstyle="round", joinstyle="round",
                       **extra)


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
        # The folds (10.10): {key: (triangle, title, text)}, and where each row is. The
        # Routes and Portals folds (11.06) have no text item: their lines are rows of
        # items kept for reuse, made when first needed and hidden when not, so hovering
        # only configures them: routes [(border, line, name)], portals [text].
        self.folded = set()
        self.sections = {}
        for key, name in SECTIONS:
            self.sections[key] = (
                c.create_image(0, 0, anchor="w", tags=(TAG, FOLD_TAG),
                               image=chevron(False, px, c, theme.PANEL)),
                c.create_text(0, 0, anchor="w", text=name, fill=theme.MUTED, font=fonts.header,
                              tags=(TAG, FOLD_TAG)),
                None if key in LISTS else
                c.create_text(0, 0, anchor="nw", width=wrap, tags=(TAG,),
                              fill=theme.MUTED if key == "coords" else theme.FG,
                              font=fonts.small_mono if key == "coords" else fonts.small))
        self._route_rows = []
        self._route_pts = []      # each row's sample points, from its left middle
        self._routes_used = 0
        self._portal_rows = []
        self._portals_used = 0
        self._rows = {}
        self.row_h = px(18)
        self.line_h = fonts.small.metrics("linespace")
        # The portals that can be gone through, one clickable line each: [(item, far end)].
        self._links = []
        # Each item's state as last set (layout runs on every hover change, so it sets
        # only what changed); forgotten when set_visible sets them all.
        self._states = {}
        self._coords = {}   # each item's coordinates as last set (layout's, likewise)
        self._opts = {}     # and set_content's options
        self._heights = {}  # each text item's height, measured once per text
        self.set_visible(visible)

    # ------------------------------------------------------------ content
    def set_content(self, title, body="", muted_title=False, sections=(), routes=(),
                    portals=()):
        """`body` is the notes and attachment; `sections` {key: text} for the folds
        holding text; `routes` (look, name) pairs for the Routes fold, look as
        `route_sample` takes it, or None for a line of plain text ("+2 more routes");
        `portals` (text, color, far end) for the Portals fold, the far end None for a
        portal that can't be gone through (plain text, not clickable)."""
        routes, portals = tuple(routes), tuple(portals)
        sections = dict(sections)
        key = (title, body, muted_title, tuple(sorted(sections.items())), routes, portals)
        if key == self._content:
            return
        self._content = key
        # A placeholder name (no name typed) is muted and italic.
        self._set(self.title, text=title, fill=theme.MUTED if muted_title else theme.FG,
                  font=self.fonts.bold_italic if muted_title else self.fonts.bold)
        self._set(self.body, text=body)
        for k, (_img, _name, text) in self.sections.items():
            if text is not None:
                self._set(text, text=sections.get(k, ""))
        self._fill_routes(routes)
        self._fill_portals(portals)
        self.layout()

    def _item(self, kind, **opts):
        """A new line or text item for a fold's rows (11.06)."""
        state = "normal" if self.visible else "hidden"
        if kind == "line":
            item = self.canvas.create_line(0, 0, 0, 0, tags=(TAG,), state=state, **opts)
        else:
            item = self.canvas.create_text(0, 0, anchor="nw", tags=(TAG,), state=state, **opts)
        self._states[item] = state
        return item

    def _fill_routes(self, routes):
        wrap = self.width - 2 * self.pad - self.px(14 + SAMPLE_W)
        while len(self._route_rows) < len(routes):
            self._route_rows.append((self._item("line", capstyle="round", joinstyle="round"),
                                     self._item("line", capstyle="round", joinstyle="round"),
                                     self._item("text", width=wrap, font=self.fonts.small)))
            self._route_pts.append(None)
        for i, (look, name) in enumerate(routes):
            border, line, text = self._route_rows[i]
            self._set(text, text=name, fill=theme.FG if look is not None else theme.MUTED)
            if look is None:
                self._route_pts[i] = None
                continue
            pts, w, b, pattern = route_sample(look, self.px)
            self._route_pts[i] = (pts, bool(b))
            self._set(line, fill=look[0], width=w, dash=pattern or "")
            if b:
                self._set(border, fill=look[4], width=b, dash=pattern or "")
        self._routes_used = len(routes)

    def _fill_portals(self, portals):
        wrap = self.width - 2 * self.pad - self.px(14)
        while len(self._portal_rows) < len(portals):
            self._portal_rows.append(self._item("text", width=wrap, font=self.fonts.small))
        self._links = []
        for item, (text, color, end) in zip(self._portal_rows, portals):
            # In its marker's color when it can be gone through; plain text when not.
            self._set(item, text=text, fill=color if end is not None else theme.FG)
            if end is not None:
                self._links.append((item, end))
        self._portals_used = len(portals)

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
        """A fold's text; for Routes and Portals their lines' (route names), one a line."""
        c = self.canvas
        if key == "routes":
            return "\n".join(c.itemcget(text, "text")
                             for _b, _l, text in self._route_rows[:self._routes_used])
        if key == "portals":
            return "\n".join(c.itemcget(item, "text")
                             for item in self._portal_rows[:self._portals_used])
        return c.itemcget(self.sections[key][2], "text")

    def _set(self, item, **opts):
        """Configure an item with what changed only (as _at, Tk redraws the area of an
        item that is configured)."""
        had = self._opts.setdefault(item, {})
        new = {k: v for k, v in opts.items() if had.get(k) != v}
        if new:
            self.canvas.itemconfigure(item, **new)
            had.update(new)
            if "text" in new or "font" in new:
                self._heights.pop(item, None)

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
        """A text item's height, measured once per text: a hidden item has no box to
        measure, so it is shown for that (layout then hides it again if it should be)."""
        got = self._heights.get(item)
        if got is None:
            if not self.canvas.itemcget(item, "text"):
                return 0
            self._show(item, True)
            bb = self.canvas.bbox(item)
            got = 0 if bb is None else bb[3] - bb[1]
            if got:
                self._heights[item] = got
        return got

    def _body_heights(self, key):
        """The heights of a fold's lines: one for a text fold (0 if it has no text), a
        row each for Routes and Portals."""
        if key == "routes":
            return [max(self.line_h, self._text_height(text))
                    for _b, _l, text in self._route_rows[:self._routes_used]]
        if key == "portals":
            return [self._text_height(item) for item in self._portal_rows[:self._portals_used]]
        return [self._text_height(self.sections[key][2])]

    # ------------------------------------------------------------ layout
    def layout(self):
        if not self.visible:
            return
        c = self.canvas
        cw, ch = max(1, c.winfo_width()), max(1, c.winfo_height())
        pad, gap = self.pad, self.px(6)
        items = [self.title, self.body]
        heights = [self._text_height(i) for i in items]
        # The folds with something in them: a row each, and their lines when unfolded.
        shown, lines = [], {}
        for key, _name in SECTIONS:
            lines[key] = [lh for lh in self._body_heights(key) if lh]
            if lines[key]:
                shown.append((key, 0 if key in self.folded else sum(lines[key]) + gap))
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
        x = left + pad + self.px(14)   # where a fold's lines start
        for key, _name in SECTIONS:
            img, name, text = self.sections[key]
            if key not in on:
                for item in (img, name):
                    self._show(item, False)
                self._place_lines(key, x, y, False)
                continue
            mid = y + self.row_h / 2
            self._at(img, left + pad, mid)
            self._at(name, left + pad + self.px(14), mid)
            self._show(img, True)
            self._show(name, True)
            self._rows[key] = (left, y, left + w, y + self.row_h)   # the whole row folds
            y += self.row_h
            self._place_lines(key, x, y, bool(on[key]))
            y += on[key]
        c.tag_raise(TAG)

    def _place_lines(self, key, x, y, shown):
        """Put a fold's lines from (x, y) down, shown or hidden; rows not in use hide."""
        if key == "routes":
            used = self._routes_used
            for i, (border, line, text) in enumerate(self._route_rows):
                on = shown and i < used
                sample = self._route_pts[i] if on else None
                self._show(text, on)
                self._show(line, sample is not None)
                self._show(border, sample is not None and sample[1])
                if not on:
                    continue
                if sample is not None:
                    mid = y + self.line_h / 2
                    flat = [v + (x if j % 2 == 0 else mid) for j, v in enumerate(sample[0])]
                    self._at(line, *flat)
                    if sample[1]:
                        self._at(border, *flat)
                    self._at(text, x + self.px(SAMPLE_W), y)
                else:   # "+2 more routes": no sample, the text where the samples start
                    self._at(text, x, y)
                y += max(self.line_h, self._text_height(text))
            return
        if key == "portals":
            for i, item in enumerate(self._portal_rows):
                on = shown and i < self._portals_used
                self._show(item, on)
                if on:
                    self._at(item, x, y)
                    y += self._text_height(item)
            return
        text = self.sections[key][2]
        if shown:
            self._at(text, x, y)
        self._show(text, shown)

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
    wraps to the panel's width; portal lines are clickable (`on_link(end)`), and so are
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
        self.folded = set()
        # The folds (10.10): {key: (row, triangle, body)}; a text fold's body is a label,
        # the Routes and Portals folds' (11.06) a frame of lines, made again when the
        # content changes.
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
            if key in LISTS:
                body = tk.Frame(self.frame, bg=theme.PANEL)
            else:
                body = tk.Label(self.frame, fg=theme.MUTED if key == "coords" else theme.FG,
                                font=fonts.small_mono if key == "coords" else fonts.small,
                                **opts)
            self.sections[key] = (row, tri, body)
        self._content = None
        self._lines = {key: [] for key in LISTS}   # each list fold's labels
        # The Routes fold's rows (row, sample canvas, label), made once and reused, as
        # the floating card's are: hovering sets them rather than making widgets.
        self._route_rows = []
        self._packed = None     # what _pack showed last, so it repacks only on a change
        self._wrapped = None    # the width _wrap wrapped to last
        self.frame.bind("<Configure>", self._wrap)

    def _wrap_width(self):
        return max(self.px(80), self.frame.winfo_width() - self.px(4))

    def _line_wrap(self, key, w):
        """How wide a fold's line wraps: a route's name sits after its sample."""
        return max(self.px(60), w - self.px(14) - (self.px(SAMPLE_W) if key == "routes" else 0))

    def _wrap(self, e=None):
        w = self._wrap_width()
        if w == self._wrapped:
            return
        self._wrapped = w
        for lbl in (self.title, self.body):
            lbl.configure(wraplength=w)
        for key, (_row, _tri, body) in self.sections.items():
            if key in LISTS:
                for lbl in self._lines[key]:
                    lbl.configure(wraplength=self._line_wrap(key, w))
            else:
                body.configure(wraplength=max(self.px(60), w - self.px(14)))

    def set_content(self, title, body="", muted_title=False, sections=(), routes=(),
                    portals=()):
        routes, portals = tuple(routes), tuple(portals)
        sections = dict(sections)
        key = (title, body, muted_title, tuple(sorted(sections.items())), routes, portals)
        if key == self._content:
            return
        old = self._content
        self._content = key
        self.title.configure(text=title, fg=theme.MUTED if muted_title else theme.FG,
                             font=self.fonts.bold_italic if muted_title else self.fonts.bold)
        self.body.configure(text=body)
        for k, (_row, _tri, text) in self.sections.items():
            if k not in LISTS:
                text.configure(text=sections.get(k, ""))
        if old is None or old[4] != routes:
            self._fill_routes(routes)
        if old is None or old[5] != portals:
            self._fill_portals(portals)
        self._pack()
        self._wrap()

    def _clear(self, key):
        for w in self.sections[key][2].winfo_children():
            w.destroy()
        self._lines[key] = []

    def _fill_routes(self, routes):
        frame, px = self.sections["routes"][2], self.px
        wrap = self._line_wrap("routes", self._wrap_width())
        line_h = self.fonts.small.metrics("linespace")
        rows = self._route_rows
        shown = len(self._lines["routes"])
        for i, (look, name) in enumerate(routes):
            if i == len(rows):
                row = tk.Frame(frame)
                cv = sample_canvas(row, None, px, line_h)
                cv.pack(side="left", anchor="n")
                lbl = tk.Label(row, font=self.fonts.small, anchor="w", justify="left")
                lbl.pack(side="left", fill="x")
                rows.append((row, cv, lbl))
            row, cv, lbl = rows[i]
            row.configure(bg=theme.PANEL)
            cv.configure(bg=theme.PANEL)
            draw_sample(cv, look, px, line_h)
            lbl.configure(text=name, fg=theme.FG if look is not None else theme.MUTED,
                          bg=theme.PANEL, wraplength=wrap)
            if i >= shown:   # packed after the rows shown already, so in order
                row.pack(fill="x")
        for row, _cv, _lbl in rows[len(routes):shown]:
            row.pack_forget()
        self._lines["routes"] = [lbl for _row, _cv, lbl in rows[:len(routes)]]

    def _fill_portals(self, portals):
        self._clear("portals")
        frame = self.sections["portals"][2]
        wrap = self._line_wrap("portals", self._wrap_width())
        for text, color, end in portals:
            lbl = tk.Label(frame, text=text, fg=color if end is not None else theme.FG,
                           bg=theme.PANEL, font=self.fonts.small, anchor="w", justify="left",
                           cursor="hand2" if end is not None else "", wraplength=wrap)
            lbl.pack(fill="x")
            if end is not None:
                lbl.bind("<Button-1>", lambda e, end=end: self.on_link(end))
                Tooltip(lbl, "Go through this portal")
            self._lines["portals"].append(lbl)

    def set_folded(self, folded):
        folded = set(folded)
        if folded != self.folded:
            self.folded = folded
            for k, (row, tri, _text) in self.sections.items():
                tri.configure(image=chevron(k in folded, self.px, row, theme.PANEL))
            self._pack()

    def section_text(self, key):
        if key in LISTS:
            return "\n".join(lbl.cget("text") for lbl in self._lines[key])
        return self.sections[key][2].cget("text")

    def _pack(self):
        """Only the parts with something in them take room, in the card's order."""
        parts = [(self.body, bool(self.body.cget("text")), False)]
        for key, _name in SECTIONS:
            row, _tri, body = self.sections[key]
            has = bool(self._lines[key]) if key in LISTS else bool(body.cget("text"))
            parts.append((row, has, False))
            parts.append((body, has and key not in self.folded, True))
        layout = tuple(shown for _part, shown, _indent in parts)
        if layout == self._packed:
            return
        self._packed = layout
        for part, _shown, _indent in parts:
            part.pack_forget()
        for part, shown, indent in parts:
            if shown:
                part.pack(fill="x", pady=(0, self.px(4)), padx=(self.px(14) if indent else 0, 0))
