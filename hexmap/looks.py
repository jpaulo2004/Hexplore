"""What a screen draws, worked out by the engine (12.01). No tkinter here.

The new screen draws what it is sent and never works out what tags mean (standing
rules section 5): every hex comes to it as a *look*, built here from the Document for
one screen's view (its Level, Scale and place) and only from what that screen's person
may see (`visibility.Sight`).

A look is a small dict, with short keys since a map can have 10,000 hexes:

    s   the paint to lay down, bottom to top: a fill, or [[fill, alpha], ...] when more
        than one shows (the Level stack, 7.16, with real transparency). A fill is a
        color "#rrggbb", EMPTY (the empty hex's color in the screen's theme), HOLE (the
        map's background: Void, or air with nothing under it) or "@n", photo fill n
        of the message's "fills" table.
    c   the color the hex shows, the stack mixed as Stage 11's screen mixed it
        (Renderer.stack_color): what its icons and coordinate label sit on.
    w   a shared hex split in pieces (7.21): [[shape, s], ...], each shape a flat
        [x0, y0, x1, y1, ...] about the hex's centre at hex size 1.
    d   1 for the small hexes around the big hex dived into, drawn dimmer (7.22).
    b   its drop shadows (12.06), when Elevation Shading is on: [flat polygon], in hex
        radii about its centre (shadows.band_shapes); drawn black at shadows.DARKNESS.
    m   its portal markers (12.07), in order along the top of the hex: an icon id, or
        ["ring", x, y] for a portal from before 7.18 (Stage 6's yellow ring at x, y).
    v   how much of each image layer shows over it (12.07), {"below": 0 to 1}, where
        not all of it: the Levels drawn over the image cover it (Renderer.image_cover).
    i   its icons, bottom first as Document.shown_icons orders them (12.05): [id] or
        [id, color] for a pattern colored from the hex (patterns.mark_color), ids into
        the screen's icon table (IconTable), whose entries come once.

Hexes whose look is DEFAULT_LOOK (an empty hex on a one-Level map) are left out of a
snapshot; the screen fills them in. The steps after 12.01 add icons, shadow bands,
portal markers, routes and image layers.
"""

from . import patterns, shadows
from .colors import CELL, blend
from .icons import ICON_BASE, IMAGE, PATTERN, SHADOW_OFFSET, icon_contours, text_half_width
from .photos import AIR, VOID, PhotoFill
from .sheets import sheet_key

MISSING = object()
EMPTY = "E"
HOLE = "H"
AIR_FADE = 0.72        # as marks.AIR_FADE: a Level seen through air fades toward empty
AROUND_AMOUNT = 0.45   # as marks.AROUND_AMOUNT


def key_parts(key):
    """(level, scale, focus or None) of a sheet key (sheets.sheet_key leaves the focus
    out for the Scales shown whole)."""
    return key[0], key[1], key[2] if len(key) > 2 else None


def hex_key(h):
    """A hex as a JSON object key: "q,r"."""
    return f"{h[0]},{h[1]}"


def parse_hex(value):
    """[q, r] or "q,r" from a screen, as a hex (a tuple of ints)."""
    if isinstance(value, str):
        q, r = value.split(",")
        return int(q), int(r)
    return int(value[0]), int(value[1])


def photo_dict(fill):
    """A photo fill as the screen needs it: the picture by its content name, how it
    covers the hex, and its average color (drawn on hexes too small for a photo)."""
    return {"p": fill.asset, "m": fill.mode, "x": fill.x, "y": fill.y, "k": fill.scale,
            "r": fill.rotation, "fh": fill.flip_h, "fv": fill.flip_v, "a": fill.avg}


class Fills:
    """The photo fills a message refers to, each once: "@n" in a look is entry n."""

    def __init__(self):
        self.table = {}
        self._ids = {}

    def ref(self, fill):
        key = fill.key()
        got = self._ids.get(key)
        if got is None:
            got = self._ids[key] = f"@{len(self._ids)}"
            self.table[got[1:]] = photo_dict(fill)
        return got


def _flat(points, nd=4):
    return [round(v, nd) for p in points for v in p]


def icon_def(icon, pointy):
    """An icon as the screen draws it, every shape ready in hex radii about the hex's
    centre (so the screen only scales it to the zoom): one copy of the geometry, the
    engine's (icons.icon_contours, patterns.placed).

    k   "g" a shape: c its contours (holes after the first), sc its drop shadow's;
        "t" a text icon: t, x, y, rot, s (its radius in hex radii); "p" a pattern:
        m its marks [[flat points, closed, filled]] (filled 2: even-odd, a landmark's
        shape with holes, 13.02), w the marks' width in hex radii.
    f, o, ow   fill, outline and the outline's width in hex radii (at least a pixel)
    a          opacity; sh: a drop shadow
    r          how far it reaches from the hex's centre, in hex radii (for redrawing)
    """
    d = {"a": icon.opacity}
    s = icon.scale * ICON_BASE
    if icon.shape == PATTERN:
        d["k"] = "p"
        d["m"] = [[_flat(m.points), 1 if m.closed else 0,
                   (2 if m.evenodd else 1) if m.filled else 0]
                  for m in patterns.placed(icon, pointy)]
        d["w"] = round(patterns.share_of(icon) * icon.scale, 6)
        if icon.fill:
            d["f"] = icon.fill
        d["r"] = 1.0   # cut to the hex
        return d
    if icon.shape == IMAGE:
        d["k"] = "i"
        d["p"] = icon.picture
        d["x"] = icon.x
        d["y"] = icon.y
        d["s"] = s
        d["rot"] = icon.rotation
        if icon.flip_h:
            d["fh"] = 1
        if icon.flip_v:
            d["fv"] = 1
        if icon.shadow:
            d["sh"] = 1
        if icon.clip:
            d["cl"] = 1
        d["r"] = round(abs(icon.x) + abs(icon.y) + s * 1.42 + 0.15, 3)
        return d
    d["f"] = icon.fill
    d["o"] = icon.outline
    d["ow"] = round(icon.outline_width * s * 0.1, 6) if icon.outline and icon.outline_width > 0 else 0
    if icon.shadow:
        d["sh"] = 1
    if icon.shape == "text":
        d.update(k="t", t=icon.text, x=icon.x, y=icon.y, rot=icon.rotation, s=s)
        d["r"] = round(abs(icon.x) + abs(icon.y) + s * text_half_width(icon) + 0.2, 3)
        return d
    d["k"] = "g"
    d["c"] = [_flat(c) for c in icon_contours(icon, 0.0, 0.0, 1.0, pointy)]
    if icon.shadow:
        d["sc"] = [_flat(c) for c in icon_contours(icon, 0.0, 0.0, 1.0, pointy, SHADOW_OFFSET)]
    pts = [v for c in d["c"] + d.get("sc", []) for v in c]
    d["r"] = round(max((abs(v) for v in pts), default=0.0) * 1.42 + 0.05, 3)
    return d


class IconTable:
    """The icons a screen has been sent, by an id of the engine's: each look (shape,
    colors, place, turn) is sent once, then named by its id."""

    def __init__(self):
        self.ids = {}
        self.new = {}

    def ref(self, icon, pointy, ghost=False):
        key = (icon.look_key(), round(icon.x, 5), round(icon.y, 5), bool(pointy), bool(ghost))
        got = self.ids.get(key)
        if got is None:
            got = self.ids[key] = f"i{len(self.ids)}"
            d = icon_def(icon, pointy)
            if ghost:
                d = dict(d, a=round(d["a"] * GHOST_ALPHA, 4))
            self.new[got] = d
        return got

    def take_new(self):
        out, self.new = self.new, {}
        return out


class Colors:
    """The two theme colors a look depends on (12.13 makes them follow the theme)."""

    def __init__(self, empty=CELL, bg="#0d0f13"):
        self.empty, self.bg = empty, bg


DEFAULT_LOOK = {"s": EMPTY}
GHOST_ALPHA = 0.35   # hidden icons, routes and portals drawn faded on the DM's map (16.03)


class LookBuilder:
    """Looks for one screen's view, built on the sheet the view shows. Make one per
    message: it keeps the other Levels' fills while it builds."""

    def __init__(self, doc, key, sight, colors=None, fills=None, icons=None, shading=None,
                 image_belows=()):
        self.doc = doc
        self.key = tuple(key)
        self.sight = sight
        self.vdoc = doc.for_sight(sight)
        self.colors = colors or Colors()
        self.fills = fills or Fills()
        self.icons = icons if icons is not None else IconTable()
        self.shading = shading     # shadows.ShadowSettings, or None with shading off
        self._heights = {}
        self.image_belows = sorted(set(image_belows))   # the image layers' places (12.07)
        self._stack = None
        self._others = {}

    # ------------------------------------------------------------ the Level stack
    def stack(self):
        """[(level id, opacity or None, working)] bottom first, as Document.stack,
        restricted to Levels the screen's person may see."""
        if self._stack is None:
            work = self.key[0]
            self._stack = [(lid, op, lid == work) for lid, op in self.doc.stack()
                           if self.sight.level(lid, self.doc)]
        return self._stack

    def other_fill(self, lid, h):
        """Another Level's fill at h at this Scale and place (a color, a PhotoFill, AIR,
        VOID or None), read the first time a hex of it is needed."""
        got = self._others.get(lid)
        if got is None:
            doc, (_level, scale, focus) = self.doc, key_parts(self.key)
            got = {}
            with doc.on_sheet(sheet_key(lid, scale, focus)):
                vdoc = doc.for_sight(self.sight)
                hexes = vdoc.view_order if vdoc.has_above() else set(vdoc.cells) | set(vdoc.auto)
                for x in hexes:
                    f = vdoc.effective_fill(x)
                    if f is not None:
                        got[x] = f
            self._others[lid] = got
        return got.get(h)

    def _fill_of(self, entry, h, own):
        lid, _op, working = entry
        return own if working else self.other_fill(lid, h)

    def _out(self, f):
        """A fill as the screen gets it."""
        if f == VOID:
            return HOLE
        if isinstance(f, PhotoFill):
            return self.fills.ref(f)
        return f

    def paint_layers(self, h, own):
        """[[fill, alpha]] bottom to top for a hex whose working Level shows `own`, as
        Renderer.stack_color mixes them but kept apart for real transparency: an empty
        hex at the bottom, then each Level drawn that has a fill there at its opacity.
        Empty hexes and air are see-through; Void is the bare background; air with
        nothing drawn under it shows the next Level down faded (_look_down)."""
        layers, bare = [[EMPTY, 1.0]], True
        stack = self.stack()
        for i, entry in enumerate(stack):
            op = entry[1]
            if op is None:
                continue
            v = self._fill_of(entry, h, own)
            if v is None:
                continue
            if v == AIR:
                if bare:
                    layers = self._look_down(h, i, own)
                continue
            layers.append([self._out(v), op])
            bare = False
        return layers

    def _look_down(self, h, i, own):
        for entry in reversed(self.stack()[:i]):
            v = self._fill_of(entry, h, own)
            if v == AIR:
                continue
            if v is None:
                return [[EMPTY, 1.0]]
            if v == VOID:
                return [[HOLE, 1.0]]
            return [[self._out(v), 1.0], [EMPTY, AIR_FADE]]
        return [[HOLE, 1.0]]

    def mixed(self, layers):
        """The one color `layers` show, mixed as the old screen mixed them."""
        color = None
        for f, a in layers:
            c = (self.colors.empty if f == EMPTY else self.colors.bg if f == HOLE
                 else self.fills.table[f[1:]]["a"] if f.startswith("@") else f)
            color = c if color is None or a >= 1.0 else blend(c, color, 1.0 - a)
        return color

    @staticmethod
    def compact(layers):
        """The `s` of a look: one fill when it covers the rest."""
        top = layers[-1]
        if top[1] >= 1.0:
            return top[0]
        start = max(i for i, (_f, a) in enumerate(layers) if a >= 1.0)
        return [[f, round(a, 4)] for f, a in layers[start:]]

    def height(self, h):
        """A hex's (elevation, height) for its shadows (as Renderer._height_of), kept."""
        got = self._heights.get(h, MISSING)
        if got is MISSING:
            vdoc = self.vdoc
            got = None
            if h in vdoc.view_set:
                e = vdoc.elevation(h)
                if e is not None:
                    got = shadows.height(e, vdoc.obstructed(h), self.shading.trees)
            self._heights[h] = got
        return got

    def bands(self, h, color):
        """The hex's band polygons in hex radii, or None: none on Void or bare
        background (S11-52)."""
        if self.shading is None or color == self.colors.bg:
            return None
        banded = shadows.bands(h, self.height, self.doc.pointy, self.shading)
        if not banded:
            return None
        return [[round(v, 5) for v in poly]
                for poly in shadows.band_shapes(0.0, 0.0, 1.0, self.doc.pointy, banded)]

    def air_sees(self, h, own):
        """The Level the working Level's air at h looks down onto, or None (as
        Renderer._air_sees): only where no Level drawn under it has a fill there."""
        stack = self.stack()
        w = next(i for i, e in enumerate(stack) if e[2])
        if not w or own != AIR:
            return None
        below = stack[:w]
        if any(e[1] is not None and self.other_fill(e[0], h) not in (None, AIR) for e in below):
            return None
        for e in reversed(below):
            if self.other_fill(e[0], h) != AIR:
                return e[0]
        return None

    def covers(self, h, own, around):
        """{below: share} of the image layers over hex h that don't show whole there
        (legacy_ui/render.Renderer.image_cover): each Level drawn above an image with a fill at
        h (Void too) lets through what its opacity leaves; the hexes around a dive
        are dimmer."""
        out = {}
        stack = self.stack()
        for below in self.image_belows:
            t = 1.0
            for entry in stack[below:]:
                op = entry[1]
                if op is None:
                    continue
                v = self._fill_of(entry, h, own)
                if v is None or v == AIR:
                    continue
                t *= 1.0 - op
                if t <= 0.0:
                    t = 0.0
                    break
            if around:
                t *= 1.0 - AROUND_AMOUNT
            if t < 1.0:
                out[str(below)] = round(t, 4)
        return out

    def markers(self, h):
        """The hex's portal markers (Renderer._draw_hex_icons' links), as the screen
        draws them: icon ids, or ["ring", x, y] for a portal from before 7.18."""
        links = self.vdoc.links(h)
        if not links:
            return None
        from .marks import MARKER_SPOTS, marker_icon
        out = []
        for i, link in enumerate(links):
            spot = MARKER_SPOTS[min(i, len(MARKER_SPOTS) - 1)]
            ghost = bool(self.sight.everything and getattr(link, "hidden", False))
            if link.shape is None:
                out.append(["ring", spot[0], spot[1], GHOST_ALPHA] if ghost
                           else ["ring", spot[0], spot[1]])
            else:
                out.append(self.icons.ref(marker_icon(link.shape, link.color, link.way, *spot),
                                          self.doc.pointy, ghost=ghost))
        return out

    # ------------------------------------------------------------ one hex
    def look(self, h):
        """The look of hex h (on the sheet the builder was made for, which must be the
        active one), or None when its person may not see it."""
        doc = self.doc
        vdoc = self.vdoc
        if not self.sight.hex(self.key, h, doc):
            return None
        f = vdoc.effective_fill(h)
        layers = self.paint_layers(h, f)
        out = {"s": self.compact(layers)}
        color = self.mixed(layers)
        if color != self.colors.empty or len(layers) > 1:
            out["c"] = color
        pieces = doc.wedge_shapes(h)
        if pieces:
            out["w"] = [[[round(v, 5) for p in shape for v in p],
                         self.compact(self.paint_layers(h, paint))] for shape, paint in pieces]
        sheet = doc.sheet
        around = sheet.scale > 0 and not doc.hide_around and h not in sheet.focus_set
        if around:
            out["d"] = 1
        if self.image_belows:
            covers = self.covers(h, f, around)
            if covers:
                out["v"] = covers
        marks = self.markers(h)
        if marks:
            out["m"] = marks
        bands = self.bands(h, color)
        if bands:
            out["b"] = bands
        shown = vdoc.shown_icons(h)
        if shown:
            pointy = doc.pointy
            icons = []
            for icon, _source in shown:
                ghost = bool(self.sight.everything and getattr(icon, "hidden", False))
                ref = self.icons.ref(icon, pointy, ghost=ghost)
                if icon.shape == PATTERN and not icon.fill:
                    icons.append([ref, patterns.mark_color(color or CELL, icon.side)])
                else:
                    icons.append([ref])
            out["i"] = icons
        return out


def is_default(look):
    return look == DEFAULT_LOOK

