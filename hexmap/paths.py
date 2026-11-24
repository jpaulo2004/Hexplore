"""Paths (9.12): rivers, roads and trails drawn over the map. No tkinter here.

A path runs between hexes (along their edges, corner to corner) or through them
(center to center). It is a list of points: hex corners for Between, hex centers for
Through. Paths belong to a Level and Scale, as hexes do, and each has a style (how it
looks, and the tags it gives the hexes it touches) and an optional name.

A corner is where three hexes meet. It is written (q, r, t): t 0 is the corner of hex
(q, r) shared with (q+1, r) and (q, r+1), t 1 the one shared with (q+1, r) and
(q+1, r-1). Every corner has exactly one such name, whichever way the grid is turned,
and sits at the middle of its three hexes' centers.

A Through path gives its style's tags to the hexes it crosses; a Between path to the
hexes on both sides of its edges.
"""

import copy
import uuid

from .colors import normalize_color
from .hexmath import DIRECTIONS

BETWEEN, THROUGH = "between", "through"
KINDS = (BETWEEN, THROUGH)
SOLID, DASHED, WAVY = "solid", "dashed", "wavy"
LINES = (SOLID, DASHED, WAVY)
CURVED, STRAIGHT = "curved", "straight"
SHAPES = (CURVED, STRAIGHT)
SCOPE_GLOBAL, SCOPE_MAP = "global", "map"
MIN_WIDTH, MAX_WIDTH = 0.02, 0.6   # a style's width, as a share of a hex's size


def new_path_id():
    return f"p_{uuid.uuid4().hex[:12]}"


def new_style_id():
    return f"ps_{uuid.uuid4().hex[:12]}"


# ------------------------------------------------------------------ corners
def corner_hexes(c):
    """The three hexes that meet at corner c."""
    q, r, t = c
    return ((q, r), (q + 1, r), (q, r + 1)) if t == 0 else ((q, r), (q + 1, r), (q + 1, r - 1))


def corner_of(hexes):
    """The corner where these three hexes meet, or None if they don't meet at one."""
    hexes = set(hexes)
    if len(hexes) != 3:
        return None
    for q, r in hexes:
        for t in (0, 1):
            if set(corner_hexes((q, r, t))) == hexes:
                return (q, r, t)
    return None


def hex_corners(h):
    """The six corners of hex h, going round it."""
    q, r = h
    out = []
    for i, (dq, dr) in enumerate(DIRECTIONS):
        eq, er = DIRECTIONS[(i + 1) % 6]
        out.append(corner_of((h, (q + dq, r + dr), (q + eq, r + er))))
    return out


def corner_neighbors(c):
    """The three corners one edge away from c."""
    a, b, d = corner_hexes(c)
    out = []
    for pair, other in (((a, b), d), ((a, d), b), ((b, d), a)):
        # The corner at the other end of the edge between the pair: the pair's other
        # common neighbor.
        x, y = pair
        common = set(_neighbors(x)) & set(_neighbors(y))
        common.discard(other)
        out.append(corner_of((x, y, common.pop())))
    return out


def edge_hexes(c1, c2):
    """The two hexes on either side of the edge from corner c1 to c2, or None if the
    corners aren't one edge apart."""
    shared = set(corner_hexes(c1)) & set(corner_hexes(c2))
    return tuple(sorted(shared)) if len(shared) == 2 else None


def corner_xy(c, center):
    """Where corner c is, given center(h) -> (x, y) for a hex."""
    pts = [center(h) for h in corner_hexes(c)]
    return sum(p[0] for p in pts) / 3.0, sum(p[1] for p in pts) / 3.0


def _neighbors(h):
    q, r = h
    return [(q + dq, r + dr) for dq, dr in DIRECTIONS]


def adjacent(kind, a, b):
    """Whether two points of a path of this kind are one step apart."""
    if kind == THROUGH:
        return (b[0] - a[0], b[1] - a[1]) in DIRECTIONS
    return edge_hexes(a, b) is not None


def clean_point(kind, raw):
    """A point as stored: (q, r) for Through, (q, r, t) for Between; None if damaged."""
    try:
        if kind == THROUGH and len(raw) == 2:
            return (int(raw[0]), int(raw[1]))
        if kind == BETWEEN and len(raw) == 3 and raw[2] in (0, 1):
            return (int(raw[0]), int(raw[1]), int(raw[2]))
    except (TypeError, ValueError):
        pass
    return None


def runs(kind, points):
    """Split a list of points into the runs whose neighbors are one step apart (a
    damaged or remapped path); runs of one point are dropped."""
    out, cur = [], []
    for p in points:
        if cur and not adjacent(kind, cur[-1], p):
            if len(cur) > 1:
                out.append(cur)
            cur = []
        cur.append(p)
    if len(cur) > 1:
        out.append(cur)
    return out


def touched(kind, points):
    """The hexes a path gives its tags to: the hexes it crosses (Through), or those on
    both sides of its edges (Between), in the order it meets them."""
    if kind == THROUGH:
        return list(dict.fromkeys(points))
    out = {}
    for a, b in zip(points, points[1:]):
        for h in edge_hexes(a, b) or ():
            out[h] = None
    return list(out)


def segments(kind, points):
    """The path's steps as frozensets of two points (a step is the same either way)."""
    return [frozenset((a, b)) for a, b in zip(points, points[1:])]


# ------------------------------------------------------------------ paths
class Path:
    """One path: its kind, points, style and name, on one Level and Scale (`layer`,
    (level id, scale)). Keys from newer versions ride along in `extra`."""

    KNOWN = ("id", "kind", "points", "style", "name", "level", "scale")

    def __init__(self, id, kind, points, style, name="", layer=None, extra=None):
        self.id = id
        self.kind = kind if kind in KINDS else BETWEEN
        self.points = list(points)
        self.style = style
        self.name = name
        self.layer = tuple(layer) if layer else None
        self.extra = extra or {}

    def copy(self):
        return Path(self.id, self.kind, self.points, self.style, self.name, self.layer,
                    copy.deepcopy(self.extra))

    def __eq__(self, other):
        return isinstance(other, Path) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"Path({self.id!r}, {self.kind!r}, {len(self.points)} points)"

    def touched(self):
        return touched(self.kind, self.points)

    def ends(self):
        return (self.points[0], self.points[-1]) if self.points else ()

    def to_dict(self):
        d = {"id": self.id, "kind": self.kind, "points": [list(p) for p in self.points],
             "style": self.style}
        if self.name:
            d["name"] = self.name
        if self.layer is not None:
            d["level"], d["scale"] = self.layer
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        """A path from its dict, or None if it has no usable points. A path whose points
        don't follow on keeps its first run (see `runs`)."""
        kind = d.get("kind") if d.get("kind") in KINDS else BETWEEN
        points = [clean_point(kind, p) for p in d.get("points") or () if isinstance(p, list)]
        good = runs(kind, [p for p in points if p is not None])
        if not good:
            return None
        level, scale = d.get("level"), d.get("scale", 0)
        layer = (str(level), int(scale)) if level is not None and isinstance(scale, int) else None
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        return cls(str(d.get("id") or new_path_id()), kind, good[0], str(d.get("style") or ""),
                   str(d.get("name") or ""), layer, extra)


# ------------------------------------------------------------------ styles
class PathStyle:
    """How a path looks, where it runs by default and the tags it gives. `width` is a
    share of a hex's size, so it scales with the zoom."""

    KNOWN = ("id", "name", "color", "width", "line", "shape", "border", "border_color",
             "placement", "tags", "scope")

    def __init__(self, id, name, color="#3f86c9", width=0.12, line=SOLID, shape=CURVED,
                 border=False, border_color="#2b2f36", placement=BETWEEN, tags=(),
                 builtin=False, scope=SCOPE_GLOBAL, extra=None):
        self.id = id
        self.name = name
        self.color = normalize_color(color) or "#3f86c9"
        self.width = clean_width(width)
        self.line = line if line in LINES else SOLID
        self.shape = shape if shape in SHAPES else CURVED
        self.border = bool(border)
        self.border_color = normalize_color(border_color) or "#2b2f36"
        self.placement = placement if placement in KINDS else BETWEEN
        self.tags = list(dict.fromkeys(str(t) for t in tags))
        self.builtin = builtin
        self.scope = scope
        self.extra = extra or {}

    def copy(self):
        return PathStyle(self.id, self.name, self.color, self.width, self.line, self.shape,
                         self.border, self.border_color, self.placement, self.tags,
                         self.builtin, self.scope, copy.deepcopy(self.extra))

    def __eq__(self, other):
        return (isinstance(other, PathStyle) and self.to_dict(True) == other.to_dict(True)
                and self.builtin == other.builtin)

    def __repr__(self):
        return f"PathStyle({self.id!r}, {self.name!r})"

    def to_dict(self, include_scope=False):
        d = {"id": self.id, "name": self.name, "color": self.color, "width": self.width,
             "line": self.line, "shape": self.shape, "border": self.border,
             "border_color": self.border_color, "placement": self.placement,
             "tags": list(self.tags)}
        if include_scope:
            d["scope"] = self.scope
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d, scope=SCOPE_GLOBAL):
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        tags = d.get("tags") if isinstance(d.get("tags"), list) else ()
        return cls(str(d.get("id") or new_style_id()), str(d.get("name") or "Path"),
                   d.get("color"), d.get("width"), d.get("line"), d.get("shape"),
                   d.get("border"), d.get("border_color"), d.get("placement"), tags,
                   scope=scope, extra=extra)


def clean_width(raw):
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or raw != raw:
        return 0.12
    return max(MIN_WIDTH, min(MAX_WIDTH, float(raw)))


# The built-in styles (9.12): read-only, all Between by default. They give no tags (the
# starter library has no river or road tag); an editable copy can.
BUILTIN_STYLES = [
    PathStyle("ps_river", "River", "#3f86c9", 0.16, SOLID, CURVED, builtin=True),
    PathStyle("ps_stream", "Stream", "#7fb7e6", 0.08, SOLID, CURVED, builtin=True),
    PathStyle("ps_road", "Road", "#d2b27c", 0.12, SOLID, STRAIGHT, border=True,
              border_color="#3b2f22", builtin=True),
    PathStyle("ps_trail", "Trail", "#b08d5e", 0.06, DASHED, STRAIGHT, builtin=True),
]
BUILTIN_STYLE_IDS = {s.id for s in BUILTIN_STYLES}
DEFAULT_STYLE = "ps_river"
