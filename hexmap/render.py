"""Drawing the map on a tkinter canvas.

Layers, bottom to top: base fill ("cell": colors, with photo images on top of
them when Pillow is installed), image layers ("images", 8.15), paths ("paths", 9.13:
the sheet's rivers and roads, those near the view), icons ("icons"), find
highlights ("find"), selection overlays ("sel"), the hover outline ("hover"),
then coordinate labels ("label"). Every map item also carries the "world"
tag, so panning and zooming move the map but leave the floating hover window
(tag "hud") where it is.

Hover only redraws the "hover" layer; selection and find changes redraw only
their own layer. Panning moves the drawn items and draws only the hexes that come
into view (a strip along one edge); a full redraw happens after zooming or grid
changes. Which hexes are near the view is worked out from the view's bounds, not by
looking at every hex of the map.
"""

import math

from .hexmath import (SQRT3, axial_to_offset, corner_offsets, hex_line, hex_neighbors,
                      hex_range, hex_to_pixel, pixel_to_hex)
from .colors import (CANVAS_BG, CELL, FIND, LINE, NEIGH, RANGE, SELECT, blend,
                     elevation_shade, label_color_for)
from .movement import reachable
from .icons import (ICON_BASE, SHADOW_OFFSET, Icon, icon_contours, keyhole, outline_pixels,
                    text_pixel_size)
from .model import LINK_IN
from .path_draw import MISSING_STYLE, dash, shaped, widths, world_points
from .photos import AIR, VOID, PhotoFill, fill_color, is_special

COORD_MODES = ("Axial", "Cube", "Offset")
# Between the cells and the labels; image layers (8.15) come first, over the hexes'
# colors and under their icons.
# "route-lit" (10.08): the outline round the route under the pointer, under the routes.
OVERLAY_LAYERS = ("images", "route-lit", "paths", "icons", "find", "sel", "hover")
DIM_AMOUNT = 0.72
AIR_FADE = 0.72   # how far a Level seen through air fades toward an empty hex (S6-11's ghost)
HOLE = CANVAS_BG  # Void, or air with nothing under it: the bare background
LINK_MARK = "#ffd54f"   # the yellow ring of a link from before 7.18 (no marker of its own)
MARKER_INSIDE = "#15171c"   # a marker's dark rim, or a hollow marker's inside
MARKER_SCALE = 0.4          # a link marker's size as an icon scale: 0.18 hex radii
# Where a hex's link markers go, in hex radii from its centre: three along the top, then
# a second row (a hex with more links than spots stacks the rest on the last).
MARKER_SPOTS = tuple((x, y) for y in (-0.56, -0.2) for x in (0.36, 0.0, -0.36))
AROUND_AMOUNT = 0.45    # how much dimmer the big hexes around the one dived into are
ICON_MIN_SIZE = 11.0  # below this hex radius (pixels) icons are too small to read
BULK_ICONS = 150      # updates touching more hexes than this rebuild the icon layer at once
# Below this hex radius (pixels) a photo is drawn as its average color: at that size
# it is a few pixels across, and building an image for every hex of a huge map would
# take seconds.
PHOTO_MIN_SIZE = 6.0


def _mix(color, base, opacity, fade, bg=CANVAS_BG):
    """Simulate opacity by mixing with the color underneath (Tk has no alpha),
    then fade toward the map's background `bg` for "Dim others"."""
    if not color:
        return ""
    c = blend(color, base, 1.0 - opacity) if opacity < 1.0 else color
    return blend(c, bg, fade) if fade else c


def draw_icon(canvas, icon, cx, cy, size, pointy, base, family, tags, fade=0.0, alpha=1.0,
              bg=CANVAS_BG):
    """Draw one icon on a canvas. `base` is the color under it, used for opacity
    and the shadow; `alpha` fades the whole icon on top of its own opacity. Returns
    the new item ids."""
    items = []
    opacity = icon.opacity * alpha
    fill = _mix(icon.fill, base, opacity, fade, bg)
    outline = _mix(icon.outline, base, opacity, fade, bg)
    width = outline_pixels(icon, size)
    shadow = _mix("#000000", base, 0.55 * opacity, fade, bg) if icon.shadow else ""
    if icon.shape == "text":
        if not icon.text:
            return items
        font = (family, -text_pixel_size(icon, size))
        x, y = cx + icon.x * size, cy + icon.y * size
        angle = -icon.rotation  # Tk measures text angles counter-clockwise
        if shadow:
            items.append(canvas.create_text(x + SHADOW_OFFSET[0] * size, y + SHADOW_OFFSET[1] * size,
                                            text=icon.text, font=font, fill=shadow, angle=angle,
                                            tags=tags))
        if outline and width:
            d = max(1.0, width)
            for dx, dy in ((-d, 0), (d, 0), (0, -d), (0, d)):
                items.append(canvas.create_text(x + dx, y + dy, text=icon.text, font=font,
                                                fill=outline, angle=angle, tags=tags))
        if fill:
            items.append(canvas.create_text(x, y, text=icon.text, font=font, fill=fill,
                                            angle=angle, tags=tags))
        return items
    if shadow:
        sc = icon_contours(icon, cx, cy, size, pointy, SHADOW_OFFSET)
        if sc:
            items.append(canvas.create_polygon([v for p in keyhole(sc) for v in p], fill=shadow,
                                               outline="", tags=tags))
    contours = icon_contours(icon, cx, cy, size, pointy)
    if not contours:
        return items
    if len(contours) == 1:
        items.append(canvas.create_polygon([v for p in contours[0] for v in p], fill=fill,
                                           outline=outline if width else "", width=width or 1,
                                           joinstyle="round", tags=tags))
    else:
        # A shape with holes: fill through a seam, then outline each contour.
        items.append(canvas.create_polygon([v for p in keyhole(contours) for v in p], fill=fill,
                                           outline="", tags=tags))
        if outline and width:
            for c in contours:
                items.append(canvas.create_polygon([v for p in c for v in p], fill="",
                                                   outline=outline, width=width, tags=tags))
    return items


def marker_icon(shape, color, way, x=0.0, y=0.0, scale=MARKER_SCALE):
    """An Icon that draws a link's marker (7.18): filled with its color with a dark rim,
    or, at the far end of a one-way link, hollow: dark inside a thick rim in its color."""
    if way == LINK_IN:
        return Icon(shape=shape, x=x, y=y, scale=scale, fill=MARKER_INSIDE, outline=color,
                    outline_width=4.5)
    return Icon(shape=shape, x=x, y=y, scale=scale, fill=color, outline=MARKER_INSIDE,
                outline_width=1.5)


def label_text(h, mode, pointy):
    q, r = h
    if mode == "Cube":
        return f"{q},{r},{-q - r}"
    if mode == "Offset":
        col, row = axial_to_offset(q, r, pointy)
        return f"{col},{row}"
    return f"{q},{r}"


def label_px(texts, size, max_px):
    """Font size that fits the longest label inside a hex of the given size."""
    chars = max((len(t) for t in texts), default=3)
    return min(max_px, 2.4 * size / max(3, chars))


def stroke_path(canvas, pts, style, size, tags=()):
    """Draw a path's line through canvas points `pts` in its style, at hex size `size`:
    its border first (if it has one), then the line. Returns the canvas items."""
    pts = shaped(pts, style, size)
    if len(pts) < 2:
        return []
    flat = [v for xy in pts for v in xy]
    w, border = widths(style, size)
    pattern = dash(style, w)
    extra = {"dash": pattern} if pattern else {}
    items = []
    if border:
        items.append(canvas.create_line(flat, fill=style.border_color, width=border,
                                        capstyle="round", joinstyle="round", tags=tags,
                                        **extra))
    items.append(canvas.create_line(flat, fill=style.color, width=w, capstyle="round",
                                    joinstyle="round", tags=tags, **extra))
    return items


class View:
    """Screen transform: hex size in pixels and the screen position of hex (0, 0)."""

    def __init__(self, size, pointy=True):
        self.size = size
        self.pointy = pointy
        self.origin = [0.0, 0.0]

    def center(self, h):
        x, y = hex_to_pixel(h[0], h[1], self.size, self.pointy)
        return x + self.origin[0], y + self.origin[1]

    def hex_at(self, x, y):
        return pixel_to_hex(x - self.origin[0], y - self.origin[1], self.size, self.pointy)


class LevelFills:
    """Another Level's fills at the place on screen ({hex: color, AIR or VOID}, see
    Document.level_fills), worked out the first time they are needed: a hidden
    Level's only when air looks down into it."""

    def __init__(self, load):
        self._load = load
        self._fills = None

    def get(self, h):
        if self._fills is None:
            self._fills = self._load()
        return self._fills.get(h)


class Renderer:
    def __init__(self, canvas, doc, view, fonts, px):
        self.canvas = canvas
        self.doc = doc
        self.view = view
        self.fonts = fonts
        self.px = px
        # Display options. Labels are Paint's and start off (C turns them on); gaps
        # (hex borders) follow the mode on screen's own setting (9.16).
        self.show_labels = False
        self.show_gaps = True
        self.coord_mode = "Axial"
        # Overlay state, set by the map view before it asks for a layer redraw.
        self.selection = None
        self.overlays = {"neighbors": False, "line": False, "range": False, "radius": 2}
        self.hovered = None
        self.hover_color = "#ffffff"
        # The map's background behind the hexes: the theme's (the app sets it, 10.13).
        # Hex borders, Void and "Dim others" show it; exports keep CANVAS_BG.
        self.bg = CANVAS_BG
        self.lit_route, self.lit_color = None, "#ffffff"   # the route lit up (10.08)
        self._lit_item = None
        self.find_hexes = set()
        self.dim_others = False
        self.find_outline = False   # Find's "Highlight": outline the matching hexes
        # Every Level, bottom first (7.16), as (fills, opacity): fills is None for the
        # working Level (its fills come from the document), else a LevelFills; opacity
        # is 0 to 1, or None for a Level that isn't drawn (air still looks down through
        # it, 7.17). Set by the app (App.update_stack).
        self.stack = [(None, 1.0)]
        self.work_opacity = 1.0
        # Below the top Scale, the small hexes of the big hexes around the one dived
        # into: drawn dimmer, so the middle one stands out.
        self.around = set()
        # View > Elevation shading (7.23): hexes with an elevation are drawn lighter the
        # higher they are (colors.elevation_shade); the others as usual.
        self.elevation_shading = False

        self.show_icons = True
        # Image layers (8.15): an ImageTiles when the UI has one (it draws them with
        # Pillow, or as outlines without it).
        self.image_tiles = None
        # Called after each redraw, for what the UI draws over the map (the picked image
        # layer's handles, 8.16).
        self.after_redraw = None
        self._markers = {}     # (shape, color, way, spot) -> the Icon that draws a marker
        self.photos = None     # a PhotoCache when the UI has one; photos need Pillow
        self.photo_items = {}  # hex -> canvas image of its photo
        self.cell_items = {}
        self.label_items = {}
        self.icon_items = {}   # hex -> canvas items of its icons
        self.wedge_items = {}  # hex -> canvas items of a shared hex's pieces (7.21)
        self._shown = {}       # hex -> (fill, label color) its items have now
        self.all_drawn = False
        # Map-pixel rectangle (relative to hex (0, 0), so panning doesn't change it) whose
        # hexes are all drawn. Hexes outside it may be drawn too, left over from panning.
        self._drawn_rect = (0, 0, 0, 0)
        self._label_font_px = 0    # the label size of the last full redraw (0: no labels)
        self._extent_key = None
        self._extents = ({}, 0, -1)
        self._filled = set()   # layers that currently have items
        # Each path's points in map pixels and their box, {path id: (key, points, box)},
        # kept while the zoom and the path stay the same (9.13).
        self._path_px = {}
        self._lit_shapes = {}   # route id: (its look and points, its shaped map points)

    # ------------------------------------------------------------ helpers
    def gap_width(self):
        return 1 if self.view.size < 14 else max(2, self.px(2))

    def _own(self, h):
        """The working Level's fill at h as the stack uses it: a plain color (a photo's
        average), AIR, VOID or None."""
        f = self.doc.effective_fill(h)
        return f if is_special(f) else fill_color(f)

    def _base(self, h):
        """The color of a hex with the Levels drawn mixed: what its icons sit on."""
        return self.stack_color(h, self._own(h), self.bg)

    def stack_color(self, h, own, hole=HOLE):
        """Mix a hex's color through the stack, bottom to top: an empty hex at the
        bottom, then each Level drawn that has a fill there at its opacity, the
        working Level's (`own`) among them. Tk has no transparency, so the colors are
        mixed. Empty hexes and air are see-through; Void is the bare background
        (`hole`: the map's on screen, Stage 9's for exports), so it hides what is under
        it. Air with nothing drawn under it looks further down (_look_down)."""
        color, bare = CELL, True
        for i, (fills, opacity) in enumerate(self.stack):
            if opacity is None:
                continue
            v = own if fills is None else fills.get(h)
            if v is None:
                continue
            if v == AIR:
                if bare:
                    color = self._look_down(h, i, hole)
                continue
            c = hole if v == VOID else v
            color = blend(c, color, 1.0 - opacity) if opacity < 1.0 else c
            bare = False
        return color

    def _look_down(self, h, i, hole=HOLE):
        """What air at h on stack entry i shows when nothing drawn under it has a fill
        there: the next Level down, shown or not, faded like Stage 6's ghost, without
        icons. Air there keeps looking down; a blank hex shows blank; Void, or the
        bottom of the stack, shows the bare background."""
        for fills, _opacity in reversed(self.stack[:i]):
            v = self._own(h) if fills is None else fills.get(h)
            if v == AIR:
                continue
            if v is None:
                return CELL
            return hole if v == VOID else blend(v, CELL, AIR_FADE)
        return hole

    def shown_color(self, h, own):
        """A hex's color through the stack as on screen, for export (7.24): None where
        only the bare background shows (Void, or air with nothing under it), which an
        image leaves see-through."""
        color = self.stack_color(h, own)
        return None if color == HOLE else color

    def work_index(self):
        """The working Level's place in the stack, bottom first."""
        return next(i for i, (fills, _opacity) in enumerate(self.stack) if fills is None)

    def image_cover(self, h, below):
        """How much of an image drawn over the first `below` entries of the stack shows
        at hex h (0 to 1): each Level drawn above it with a fill there (Void too, which
        hides what is under it) lets through what its opacity leaves. Empty hexes and
        air let it through, and it dims with the hex ("Dim others", the hexes around a
        big hex dived into)."""
        t = 1.0
        for fills, opacity in self.stack[below:]:
            if opacity is None:
                continue
            v = self._own(h) if fills is None else fills.get(h)
            if v is None or v == AIR:
                continue
            t *= 1.0 - opacity
            if t <= 0.0:
                return 0.0
        if self._faded(h):
            t *= 1.0 - DIM_AMOUNT
        elif h in self.around:
            t *= 1.0 - AROUND_AMOUNT
        return t

    def covered(self, h):
        """Whether something is mixed into the working Level's color at h, so its
        photo can't be drawn as it is."""
        if self.work_opacity < 1.0:
            return True
        above = False
        for fills, opacity in self.stack:
            if fills is None:
                above = True
            elif above and opacity is not None and fills.get(h) not in (None, AIR):
                return True
        return False

    def display_colors(self, h):
        """(fill, label color) for a hex as shown: its color mixed through the stack
        of Levels drawn, shaded by elevation, then "Dim others" and the dimmer hexes
        around a big hex."""
        return self._dimmed(h, self._shaded(h, self._base(h)))

    def _shaded(self, h, color):
        """A hex's mixed color shaded by the working Level's elevation there, when the
        shading is on (7.23). Bare background (Void) stays bare."""
        if not self.elevation_shading or color == self.bg:
            return color
        e = self.doc.elevation(h)
        return color if e is None else elevation_shade(color, e)

    def _dimmed(self, h, color):
        """(fill, label color) for a mixed color of hex h after the dimming."""
        bg = self.bg
        label = label_color_for(color)
        if self.dim_others and self.find_hexes and h not in self.find_hexes:
            return blend(color, bg, DIM_AMOUNT), blend(label, bg, DIM_AMOUNT)
        if h in self.around:
            return blend(color, bg, AROUND_AMOUNT), blend(label, bg, AROUND_AMOUNT)
        return color, label

    def _is_visible(self, h):
        return h in self.cell_items

    # ------------------------------------------------------------ what is near the view
    def _row_extents(self):
        """{row: (first, last)} of the grid (columns for flat-top grids), worked out once
        per grid. Rows are r for pointy-top grids and q for flat-top ones."""
        order, pointy = self.doc.view_order, self.view.pointy
        key = (id(order), len(order), pointy)
        if key != self._extent_key:
            ext = {}
            for q, r in order:
                k, v = (r, q) if pointy else (q, r)
                e = ext.get(k)
                ext[k] = (v, v) if e is None else (min(e[0], v), max(e[1], v))
            self._extents = (ext, min(ext) if ext else 0, max(ext) if ext else -1)
            self._extent_key = key
        return self._extents

    def hexes_in(self, x0, y0, x1, y1):
        """Grid hexes whose centers are in a map-pixel rectangle (relative to hex (0, 0)),
        row by row. The cost depends on the rectangle, not on the size of the map."""
        ext, kmin, kmax = self._row_extents()
        size, grid = self.view.size, self.doc.view_set
        step, across = 1.5 * size, SQRT3 * size
        out = []
        if self.view.pointy:   # y = 1.5 size r, x = sqrt3 size (q + r / 2)
            a, b, lo, hi = y0, y1, x0, x1
        else:                  # x = 1.5 size q, y = sqrt3 size (r + q / 2)
            a, b, lo, hi = x0, x1, y0, y1
        for k in range(max(kmin, math.ceil(a / step)), min(kmax, math.floor(b / step)) + 1):
            e = ext.get(k)
            if e is None:
                continue
            first = max(e[0], math.ceil(lo / across - k / 2.0))
            last = min(e[1], math.floor(hi / across - k / 2.0))
            if self.view.pointy:
                out.extend(h for h in ((v, k) for v in range(first, last + 1)) if h in grid)
            else:
                out.extend(h for h in ((k, v) for v in range(first, last + 1)) if h in grid)
        return out

    def _screen_rect(self, margin):
        """The canvas area plus a margin, in map pixels."""
        c = self.canvas
        w, h = max(1, c.winfo_width()), max(1, c.winfo_height())
        ox, oy = self.view.origin
        return (-margin - ox, -margin - oy, w + margin - ox, h + margin - oy)

    def _place(self, layer, items=None):
        """Put a freshly drawn overlay layer in its slot (or just its `items`, a tag):
        below the next layer up that has items, or below the labels."""
        c = self.canvas
        items = items or layer
        self._filled.add(layer)
        above = OVERLAY_LAYERS[OVERLAY_LAYERS.index(layer) + 1:]
        for name in above:
            if name in self._filled:
                c.tag_lower(items, name)
                return
        if self.label_items:
            c.tag_lower(items, "label")
        else:
            c.tag_raise("hud")

    def _poly(self, h, scale, layer, **kw):
        cx, cy = self.view.center(h)
        pts = [v for dx, dy in corner_offsets(self.view.size * scale, self.view.pointy)
               for v in (cx + dx, cy + dy)]
        return self.canvas.create_polygon(pts, tags=("world", layer), **kw)

    def line_width(self):
        return max(1.5, min(3.5, self.view.size / 11.0))

    # ------------------------------------------------------------ full redraw
    def redraw(self):
        c = self.canvas
        c.delete("world")
        self._filled.clear()
        self.cell_items = {}
        self.label_items = {}
        self.icon_items = {}
        self.photo_items = {}
        self.wedge_items = {}
        self._shown = {}
        w, h = max(1, c.winfo_width()), max(1, c.winfo_height())
        size, pointy = self.view.size, self.view.pointy
        ox, oy = self.view.origin

        # Only draw hexes near the visible area.
        self._drawn_rect = self._screen_rect(size * 2 + 0.25 * max(w, h))
        hexes = self.hexes_in(*self._drawn_rect)
        visible = [(hx, *hex_to_pixel(hx[0], hx[1], size, pointy)) for hx in hexes]
        visible = [(hx, x + ox, y + oy) for hx, x, y in visible]
        self.all_drawn = len(visible) == len(self.doc.view_order)
        self._label_font_px = 0
        if self.show_labels and visible:
            mode = self.coord_mode
            font_px = label_px((label_text(hx, mode, pointy) for hx, _, _ in visible), size,
                               self.px(15))
            if font_px >= 8:
                self._label_font_px = int(font_px)
                self.fonts.label.configure(size=-int(font_px))
        self._draw_hexes(visible)
        if self.icon_items:
            self._filled.add("icons")
        if self.image_tiles is not None:
            self.image_tiles.redraw()
        self.draw_paths()
        if self.after_redraw is not None:
            self.after_redraw()
        self.draw_find()
        self.draw_selection()
        self.draw_hover()
        c.tag_raise("hud")

    def _draw_hexes(self, visible, tag=None):
        """Draw hexes [(hex, x, y)]: cells, photos, icons, then labels. `tag` marks the
        new items so a strip drawn after panning can be put in its place in the stack."""
        c = self.canvas
        extra = (tag,) if tag else ()
        corners = corner_offsets(self.view.size, self.view.pointy)
        gap = self.gap_width()
        colors = {}
        shown = self._shown
        for hx, cx, cy in visible:
            fill, _ = shown[hx] = colors[hx] = self.display_colors(hx)
            pts = [v for dx, dy in corners for v in (cx + dx, cy + dy)]
            if self.show_gaps:
                item = c.create_polygon(pts, fill=fill, outline=self.bg, width=gap,
                                        tags=("world", "cell") + extra)
            else:
                # Outline in the fill color hides the hairline seams between hexes.
                item = c.create_polygon(pts, fill=fill, outline=fill, width=1,
                                        tags=("world", "cell") + extra)
            self.cell_items[hx] = item
        if tag:
            c.tag_lower(tag)   # cells are the bottom layer
            c.dtag(tag, tag)
        for hx, cx, cy in visible:
            self._draw_wedges(hx, cx, cy, ("world", "cell", "wedge") + extra)
            fill = self._photo_fill(hx)
            if fill is not None:
                self._hex_photo(hx, fill, cx, cy, ("world", "cell", "photo") + extra)
        if tag:
            self._slot(tag)
            c.dtag(tag, tag)
        if self._icons_visible():
            for hx, cx, cy in visible:
                self._draw_hex_icons(hx, cx, cy, self._base(hx), tag)
            if tag:
                self._slot_icons(tag)
                c.dtag(tag, tag)
        # Labels come after all cells and icons, so every label sits above them and
        # overlays can be slotted in between with a single tag_lower.
        if self._label_font_px and self.show_labels:
            mode, pointy = self.coord_mode, self.view.pointy
            for hx, cx, cy in visible:
                self.label_items[hx] = c.create_text(
                    cx, cy, text=label_text(hx, mode, pointy), fill=colors[hx][1],
                    font=self.fonts.label, tags=("world", "label"))
            if tag:
                c.tag_raise("hud")

    # ------------------------------------------------------------ panning
    def extend(self):
        """After a pan, draw the hexes that came near the view, if any. Draws a strip a
        few hexes wide at a time, and now and then drops hexes far out of view, so long
        pans keep the canvas small."""
        if self.image_tiles is not None:
            self.image_tiles.extend()   # images reach past the map's edge
        if self.all_drawn:
            return
        size = self.view.size
        x0, y0, x1, y1 = self._screen_rect(size * 1.5)
        d = self._drawn_rect
        if d[0] <= x0 and d[1] <= y0 and d[2] >= x1 and d[3] >= y1:
            return
        m = max(size * 4, self.px(160))
        rect = self._screen_rect(m)
        near = self.hexes_in(*rect)
        self._drawn_rect = rect
        new = [hx for hx in near if hx not in self.cell_items]
        if new:
            self.add_hexes(new)
        if self.doc.paths:   # the paths that came near the view
            self.draw_paths()
        if len(self.cell_items) > 3 * len(near) + 500:
            self._prune(rect, m)

    def add_hexes(self, hexes):
        """Draw hexes that have no items yet (a pan strip, or hexes a stroke added)."""
        ox, oy = self.view.origin
        size, pointy = self.view.size, self.view.pointy
        visible = []
        for hx in hexes:
            if hx in self.cell_items or hx not in self.doc.view_set:
                continue
            x, y = hex_to_pixel(hx[0], hx[1], size, pointy)
            visible.append((hx, x + ox, y + oy))
        if not visible:
            return
        self._draw_hexes(visible, "strip-new")
        self.all_drawn = len(self.cell_items) >= len(self.doc.view_order)
        if self.icon_items:
            self._filled.add("icons")
        # Find and selection outlines only cover drawn hexes: let them cover the new ones.
        if self.find_hexes:
            self.draw_find()
        if self.selection is not None and self.selection.hexes:
            self.draw_selection()

    def _prune(self, rect, margin):
        """Delete the items of hexes well outside `rect` (map pixels)."""
        x0, y0, x1, y1 = rect[0] - margin, rect[1] - margin, rect[2] + margin, rect[3] + margin
        size, pointy = self.view.size, self.view.pointy
        drop = []
        for hx in list(self.cell_items):
            x, y = hex_to_pixel(hx[0], hx[1], size, pointy)
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                drop.append(self.cell_items.pop(hx))
                self._shown.pop(hx, None)
                for table in (self.photo_items, self.label_items):
                    item = table.pop(hx, None)
                    if item is not None:
                        drop.append(item)
                drop.extend(self.icon_items.pop(hx, ()))
                drop.extend(self.wedge_items.pop(hx, ()))
        for i in range(0, len(drop), 2000):
            self.canvas.delete(*drop[i:i + 2000])

    def stale(self):
        """Whether drawn hexes have left the grid (undo shrank a grown map)."""
        grid = self.doc.view_set
        return any(h not in grid for h in self.cell_items)

    # ------------------------------------------------------------ photos
    def _photo_fill(self, h):
        """The PhotoFill to draw for a hex, or None (no photo, dimmed, or no Pillow)."""
        if (self.photos is None or not self.photos.available or self._faded(h)
                or self.view.size < PHOTO_MIN_SIZE or self.covered(h) or self.doc.wedges(h)
                or self.elevation_shading and self.doc.elevation(h) is not None):
            # A split shared hex (7.21) shows its pieces' plain colors, and a shaded
            # one (7.23) its average color shaded.
            return None
        fill = self.doc.effective_fill(h)
        return fill if isinstance(fill, PhotoFill) else None

    def _photo_gap(self):
        return self.gap_width() if self.show_gaps else 0.0

    def _slot(self, tag):
        """Put new base-fill items above the cells but below icons and overlays."""
        c = self.canvas
        for name in OVERLAY_LAYERS:
            if name in self._filled:
                c.tag_lower(tag, name)
                return
        if self.label_items:
            c.tag_lower(tag, "label")
        else:
            c.tag_raise("hud")

    def _hex_photo(self, h, fill, cx, cy, tags):
        """Draw a hex's photo; returns the canvas item, or None. Tiled photos need the
        hex's position on the map."""
        size, pointy = self.view.size, self.view.pointy
        world = hex_to_pixel(h[0], h[1], size, pointy) if fill.mode == "tile" else None
        got = self.photos.hex_image(fill, size, pointy, self._photo_gap(), (cx, cy), world)
        if got is None:
            return None
        img, x, y = got
        item = self.canvas.create_image(x, y, image=img, tags=tags)
        self.photo_items[h] = item
        return item

    def _draw_photos(self, visible):
        for h, cx, cy in visible:
            fill = self._photo_fill(h)
            if fill is not None:
                self._hex_photo(h, fill, cx, cy, ("world", "cell", "photo"))

    def _update_photo(self, h):
        """Replace one hex's photo after its fill changed."""
        c = self.canvas
        item = self.photo_items.pop(h, None)
        if item is not None:
            c.delete(item)
        fill = self._photo_fill(h)
        if fill is None:
            return
        cx, cy = self.view.center(h)
        if self._hex_photo(h, fill, cx, cy, ("world", "cell", "photo", "photo-new")):
            self._slot("photo-new")
            c.dtag("photo-new", "photo-new")

    def redraw_photos(self):
        c = self.canvas
        c.delete("photo")
        self.photo_items = {}
        self._draw_photos([(h, *self.view.center(h)) for h in self.cell_items])
        c.addtag_withtag("photo-new", "photo")
        self._slot("photo-new")
        c.dtag("photo-new", "photo-new")

    # ------------------------------------------------------------ shared hexes (7.21)
    def _draw_wedges(self, h, cx, cy, tags):
        """Draw a shared hex split into pieces, one per big hex, each in that big hex's
        paint mixed through the stack like any fill (Document.wedge_shapes). They sit
        on the hex's own cell item, inside the gap between hexes."""
        pieces = self.doc.wedge_shapes(h)
        if not pieces:
            return
        c = self.canvas
        size = self.view.size - (self.gap_width() / SQRT3 if self.show_gaps else 0.0)
        items = []
        for shape, paint in pieces:
            own = paint if paint is None or is_special(paint) else fill_color(paint)
            fill = self._dimmed(h, self._shaded(h, self.stack_color(h, own, self.bg)))[0]
            pts = [v for x, y in shape for v in (cx + x * size, cy + y * size)]
            outline = {"outline": ""} if self.show_gaps else {"outline": fill, "width": 1}
            items.append(c.create_polygon(pts, fill=fill, tags=tags, **outline))
        self.wedge_items[h] = items

    def _update_wedges(self, h):
        """Draw a hex's pieces again after its data (or its big hexes') changed."""
        c = self.canvas
        for item in self.wedge_items.pop(h, ()):
            c.delete(item)
        cx, cy = self.view.center(h)
        self._draw_wedges(h, cx, cy, ("world", "cell", "wedge", "wedge-new"))
        if h in self.wedge_items:
            self._slot("wedge-new")
            c.dtag("wedge-new", "wedge-new")

    def redraw_wedges(self):
        """Draw every drawn hex's pieces again in one pass (see redraw_icons)."""
        c = self.canvas
        c.delete("wedge")
        self.wedge_items = {}
        for h in self.cell_items:
            cx, cy = self.view.center(h)
            self._draw_wedges(h, cx, cy, ("world", "cell", "wedge", "wedge-new"))
        if self.wedge_items:
            self._slot("wedge-new")
            c.dtag("wedge-new", "wedge-new")

    # ------------------------------------------------------------ icons
    def _icons_visible(self):
        return self.show_icons and self.view.size >= ICON_MIN_SIZE

    def _faded(self, h):
        return bool(self.dim_others and self.find_hexes and h not in self.find_hexes)

    def _draw_hex_icons(self, h, cx, cy, base, extra_tag=None):
        """Draw a hex's icons: its color's, its tag icon, then its own layers (see
        Document.shown_icons). `base` is the hex's fill before any dimming."""
        cell = self.doc.cells.get(h)
        shown = self.doc.shown_icons(h)   # rule tags can give a hex with no Cell an icon
        linked = cell is not None and cell.links
        if not (shown or linked):
            return
        tags = ("world", "icons") + ((extra_tag,) if extra_tag else ())
        fade = DIM_AMOUNT if self._faded(h) else 0.0
        size, pointy = self.view.size, self.view.pointy
        family = self.fonts.ui.actual("family")
        items = []
        # The working Level's icons fade with it when its opacity is lowered.
        alpha = self.work_opacity
        for icon, _source in shown:
            items += draw_icon(self.canvas, icon, cx, cy, size, pointy, base, family, tags, fade,
                               alpha, self.bg)
        for i, link in enumerate(cell.links if linked else ()):
            # Each link's marker, along the top of the hex (7.18).
            spot = MARKER_SPOTS[min(i, len(MARKER_SPOTS) - 1)]
            if link.shape is None:   # a link from before 7.18: Stage 6's yellow ring
                x, y = cx + spot[0] * size, cy + spot[1] * size
                r = max(3.0, MARKER_SCALE * ICON_BASE * size)
                items.append(self.canvas.create_oval(
                    x - r, y - r, x + r, y + r,
                    fill=_mix(MARKER_INSIDE, base, alpha, fade, self.bg),
                    outline=_mix(LINK_MARK, base, alpha, fade, self.bg), width=max(1.5, r * 0.45),
                    tags=tags))
                continue
            key = (link.shape, link.color, link.way, spot)
            icon = self._markers.get(key)
            if icon is None:
                icon = self._markers[key] = marker_icon(link.shape, link.color, link.way, *spot)
            items += draw_icon(self.canvas, icon, cx, cy, size, pointy, base, family, tags, fade,
                               alpha, self.bg)
        if items:
            self.icon_items[h] = items

    def _redraw_icons(self, h, base):
        c = self.canvas
        for item in self.icon_items.pop(h, ()):
            c.delete(item)
        if not self._icons_visible():
            return
        cx, cy = self.view.center(h)
        self._draw_hex_icons(h, cx, cy, base, "icons-new")
        if h in self.icon_items:
            self._filled.add("icons")
            self._slot_icons("icons-new")
            c.dtag("icons-new", "icons-new")

    def _slot_icons(self, tag):
        """Put new icon items above the photos but below the overlays and labels."""
        c = self.canvas
        for name in OVERLAY_LAYERS[OVERLAY_LAYERS.index("icons") + 1:]:
            if name in self._filled:
                c.tag_lower(tag, name)
                return
        if self.label_items:
            c.tag_lower(tag, "label")
        else:
            c.tag_raise("hud")

    def redraw_icons(self):
        """Rebuild the whole icon layer in one pass. Re-stacking icons hex by hex
        costs a scan of every canvas item each time, so big updates come here."""
        self.canvas.delete("icons")
        self.icon_items = {}
        self._filled.discard("icons")
        if self._icons_visible():
            for h in self.cell_items:
                cx, cy = self.view.center(h)
                self._draw_hex_icons(h, cx, cy, self._base(h))
            if self.icon_items:
                self._place("icons")

    # ------------------------------------------------------------ partial updates
    def update_cells(self, hexes, images=True):
        """Recolor hexes whose data changed, without a redraw (and the image layers
        under them, unless `images` is False)."""
        c = self.canvas
        bulk = len(hexes) > BULK_ICONS
        for h in hexes:
            item = self.cell_items.get(h)
            if item is None:
                continue
            fill, label = colors = self.display_colors(h)
            if not bulk and (h in self.wedge_items or self.doc.wedges(h)):
                self._update_wedges(h)
            if not bulk and (h in self.photo_items or self._photo_fill(h) is not None):
                self._update_photo(h)
            cell = self.doc.cells.get(h)
            if not bulk and (h in self.icon_items or (cell is not None and (cell.icons or cell.links))
                             or self.doc.shown_icons(h)):
                self._redraw_icons(h, self._base(h))
            if self._shown.get(h) == colors:
                continue   # a big refresh (a tag edit) leaves most hexes as they were
            self._shown[h] = colors
            if self.show_gaps:
                c.itemconfigure(item, fill=fill)
            else:
                c.itemconfigure(item, fill=fill, outline=fill)
            lbl = self.label_items.get(h)
            if lbl is not None:
                c.itemconfigure(lbl, fill=label)
        if bulk:
            self.redraw_wedges()
            self.redraw_photos()
            self.redraw_icons()
        if self.image_tiles is not None and images:
            if bulk:
                self.image_tiles.restack()
            else:
                self.image_tiles.update_hexes(hexes)

    def redraw_images(self):
        """Image layers were added, changed, moved or deleted (8.15)."""
        if self.image_tiles is not None:
            self.image_tiles.redraw()

    def refresh_all_fills(self):
        """Recolor every hex drawn, and draw the image layers again over them: the stack
        (a Level's or an image's eye or opacity) or the tags changed."""
        self.update_cells(list(self.cell_items), images=False)
        if self.image_tiles is not None:
            self.image_tiles.restack()

    def move(self, dx, dy):
        self.view.origin[0] += dx
        self.view.origin[1] += dy
        self.canvas.move("world", dx, dy)

    def scale(self, f, ax, ay):
        """Scale existing items right away for instant feedback; a redraw follows."""
        self.canvas.scale("world", ax, ay, f, f)

    # ------------------------------------------------------------ paths (9.13)
    def path_world(self, p):
        """A path's points in map pixels (relative to hex (0, 0)) and their box."""
        key = (self.view.size, self.view.pointy, tuple(p.points))
        got = self._path_px.get(p.id)
        if got is None or got[0] != key:
            pts = world_points(p, self.view.size, self.view.pointy)
            xs, ys = [x for x, _ in pts], [y for _, y in pts]
            got = self._path_px[p.id] = (key, pts, (min(xs), min(ys), max(xs), max(ys)))
        return got[1], got[2]

    def path_screen(self, p):
        """A path's points on the canvas."""
        ox, oy = self.view.origin
        return [(x + ox, y + oy) for x, y in self.path_world(p)[0]]

    def paths_changed(self):
        """Paths or path styles changed: forget their points and draw them again."""
        self._path_px = {pid: v for pid, v in self._path_px.items() if pid in self.doc.paths}
        self._lit_shapes = {pid: v for pid, v in self._lit_shapes.items()
                            if pid in self.doc.paths}
        self.draw_paths()

    def draw_paths(self):
        """Draw the sheet's paths that come near the view (all of them when every hex is
        drawn), over the fills and image layers, under the icons and labels."""
        c = self.canvas
        c.delete("paths")
        self._filled.discard("paths")
        x0, y0, x1, y1 = self._drawn_rect
        ox, oy = self.view.origin
        size = self.view.size
        drawn = False
        for p in self.doc.sheet_paths():
            pts, (bx0, by0, bx1, by1) = self.path_world(p)
            if not self.all_drawn and (bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1):
                continue
            style = self.doc.path_style(p.style) or MISSING_STYLE
            stroke_path(c, [(x + ox, y + oy) for x, y in pts], style, size, ("world", "paths"))
            drawn = True
        if drawn:
            self._place("paths")
        self.draw_route_lit()

    def light_route(self, pid, color):
        """Light up a route (10.08: the one under the pointer), or none. The outline is
        one canvas line, moved rather than made again, so hovering stays fast."""
        if (pid, color) == (self.lit_route, self.lit_color):
            return
        self.lit_route, self.lit_color = pid, color
        item = self._lit_item
        if item is not None and self.canvas.type(item):
            self._shape_route_lit(item)
        else:
            self.draw_route_lit()

    def _lit_line(self):
        """(points, width) of the lit route's outline, or None."""
        p = self.doc.paths.get(self.lit_route) if self.lit_route else None
        if p is None or p.layer != self.doc.sheet.layer:
            return None
        style = self.doc.path_style(p.style) or MISSING_STYLE
        size = self.view.size
        # Its curves and waves don't depend on where the map is, so they are worked out
        # once per zoom on the map's own points and moved to the view: the pointer going
        # from route to route only moves the outline.
        key = (size, self.view.pointy, tuple(p.points), style.shape, style.line)
        got = self._lit_shapes.get(p.id)
        if got is None or got[0] != key:
            got = self._lit_shapes[p.id] = (key, shaped(self.path_world(p)[0], style, size))
        ox, oy = self.view.origin
        w, border = widths(style, size)
        return ([v for x, y in got[1] for v in (x + ox, y + oy)],
                max(w, border) + 2 * self.line_width())

    def _shape_route_lit(self, item):
        got = self._lit_line()
        if got is None:
            self.canvas.itemconfigure(item, state="hidden")
            return
        self.canvas.coords(item, got[0])
        self.canvas.itemconfigure(item, fill=self.lit_color, width=got[1], state="normal")

    def draw_route_lit(self):
        """The lit route's outline: its line drawn wider in the light color, under the
        routes, so it rings the line (dashes and all). Made again with the routes."""
        c = self.canvas
        c.delete("route-lit")
        self._filled.discard("route-lit")
        self._lit_item = None
        got = self._lit_line()
        if got is None:
            return
        self._lit_item = c.create_line(got[0], fill=self.lit_color, width=got[1],
                                       capstyle="round", joinstyle="round",
                                       tags=("world", "route-lit"))
        self._place("route-lit")

    # ------------------------------------------------------------ overlay layers
    def draw_find(self):
        c = self.canvas
        c.delete("find")
        self._filled.discard("find")
        if self.find_hexes and self.find_outline:
            lw = self.line_width()
            for h in self.find_hexes:
                if h in self.doc.view_set and self._is_visible(h):
                    self._poly(h, 0.80, "find", outline=FIND, fill="", width=lw)
            self._place("find")

    def draw_selection(self):
        c = self.canvas
        c.delete("sel")
        self._filled.discard("sel")
        sel = self.selection
        if sel is None or not sel.hexes:
            return
        cells = self.doc.view_set
        lw = self.line_width()
        anchor = sel.anchor if sel.anchor in cells else None
        ov = self.overlays
        if anchor is not None:
            if ov["range"]:
                # By steps, or every hex the radius in movement points can reach.
                area = (reachable(self.doc, anchor, ov["radius"]) if ov.get("movement")
                        else hex_range(anchor, ov["radius"]))
                for h in area:
                    if h != anchor and h in cells and self._is_visible(h):
                        self._poly(h, 0.84, "sel", outline=RANGE, fill="", width=lw)
            if ov["neighbors"]:
                for h in hex_neighbors(anchor):
                    if h in cells:
                        self._poly(h, 0.66, "sel", outline=NEIGH, fill="", width=lw)
        for h in sel.hexes:
            if h in cells and h != anchor and self._is_visible(h):
                self._poly(h, 0.93, "sel", outline=SELECT, fill="", width=lw)
        if anchor is not None:
            self._poly(anchor, 0.93, "sel", outline=SELECT, fill="", width=lw + 1.5)
        self._place("sel")

    def draw_hover(self):
        c = self.canvas
        c.delete("hover")
        self._filled.discard("hover")
        hov = self.hovered
        if hov is None:
            return
        lw = self.line_width()
        sel = self.selection
        anchor = sel.anchor if sel is not None and sel.anchor in self.doc.view_set else None
        if self.overlays["line"] and anchor is not None and hov != anchor:
            path = hex_line(anchor, hov)
            pts = [v for h in path for v in self.view.center(h)]
            c.create_line(pts, fill=LINE, width=lw, capstyle="round", joinstyle="round",
                          tags=("world", "hover"))
            rr = max(2.5, self.view.size * 0.13)
            for h in path:
                x, y = self.view.center(h)
                c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=LINE, outline="",
                              tags=("world", "hover"))
        if self.hover_color is not None:   # None: Erase with Alt shows no outline (10.09)
            self._poly(hov, 0.97, "hover", outline=self.hover_color, fill="", width=lw)
        self._place("hover")
