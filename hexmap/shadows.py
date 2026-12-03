"""Drop shadows (11.12): View > Elevation Shading. No tkinter here.

A hex gets a shadow band along a side when the hex beside it there stands higher and
lies toward the light: the side's outward direction and the direction to the light
are less than about 78 degrees apart (their cosine is over FACING). With the light
from above (ABOVE), every side faces it. Flat ground has none.

A hex's height is its Elevation (Document.elevation), plus half a level when its
Obstructed View? is Yes while Obstructed View shading is on; a hex without an elevation
casts and takes none. A band whose drop is there only because of that half level is a
tree shadow (it can have a light and width of its own, 11.13); any other is an
elevation shadow, as wide as the whole difference makes it.

Shadows are binary: every band is the color under it mixed DARKNESS toward black, and a
hex's bands are drawn as one shape (runs of sides that meet in mitered corners), so
nothing darkens twice. Bands start at the hex's full outline. A band keeps its full
width to its end (12.06). Where it stops at a corner (13.00, the user's picture), the
hex across this hex's next side there decides how it ends: if that hex is higher than
this one, or has a band of its own along the higher hex's side (the low corner of a
zigzag, where two lower hexes' bands meet in one unbroken V), the end lies along the
next side; otherwise it follows the corner's miter, in line with the higher hex's side
carried on through the corner, so nothing sticks out past that side.

The light is a clock position on the screen: 0 is the top, 1 is 30 degrees clockwise
from it, and so on to 11; ABOVE is the middle ("All sides (from above)").
"""

import math

from .colors import blend
from .hexmath import DIRECTIONS, corner_offsets, hex_to_pixel

DARKNESS = 0.45     # how far toward black a band mixes the color under it
FACING = 0.2        # a side faces the light when the cosine is over this
TREE_RISE = 0.5     # what Obstructed View? Yes adds to a hex's height
GROWS, SAME = "grows", "same"   # Shadow width: grows with the drop, or the same
GROW_BASE, GROW_STEP, GROW_MAX = 0.04, 0.10, 0.45   # GROWS: size x (base + step x drop)
SAME_SHARE = 0.16   # SAME: this share of the hex size
ABOVE = "above"
LIGHTS = tuple(range(12)) + (ABOVE,)


class ShadowSettings:
    """How shadows are drawn: the light and width for elevation shadows, whether
    Obstructed View? adds half a level (`trees`), and the light and width of the tree
    shadows (the same as the others unless the Unique settings give their own)."""

    __slots__ = ("light", "width", "trees", "tree_light", "tree_width")

    def __init__(self, light=0, width=GROWS, trees=True, tree_light=None, tree_width=None):
        self.light = light if light in LIGHTS else 0
        self.width = width if width in (GROWS, SAME) else GROWS
        self.trees = bool(trees)
        self.tree_light = tree_light if tree_light in LIGHTS else self.light
        self.tree_width = tree_width if tree_width in (GROWS, SAME) else self.width

    def key(self):
        return (self.light, self.width, self.trees, self.tree_light, self.tree_width)

    def __eq__(self, other):
        return isinstance(other, ShadowSettings) and self.key() == other.key()

    def __hash__(self):
        return hash(self.key())


_dark = {}
_corners = {}


def darkened(color):
    """A band's color over `color` (#rrggbb): DARKNESS toward black."""
    got = _dark.get(color)
    if got is None:
        got = _dark[color] = blend(color, "#000000", DARKNESS)
    return got


def light_vector(light):
    """The direction to the light on the screen (y down), or None from above."""
    if light == ABOVE:
        return None
    a = math.radians(30 * light)
    return (math.sin(a), -math.cos(a))


# The lights' names (11.13), by clock position: the four straight up, right, down and
# left are named alone; the others by their quarter, then "corner" or "side" as the
# map's orientation makes them (on pointy-top maps the corners are the even positions,
# Top among them; on flat-top maps the sides are).
_STRAIGHT = {0: "Top", 3: "Right", 6: "Bottom", 9: "Left"}
_QUARTER = {1: "Upper right", 2: "Upper right", 4: "Lower right", 5: "Lower right",
            7: "Lower left", 8: "Lower left", 10: "Upper left", 11: "Upper left"}
ABOVE_NAME = "All sides (from above)"


def is_corner(light, pointy):
    """Whether a light (a clock position) sits at a corner of the hexagon."""
    return light != ABOVE and light % 2 == (0 if pointy else 1)


def light_name(light, pointy):
    """What the Elevation Shading panel calls a light: "Top", "Upper right side"..."""
    if light == ABOVE:
        return ABOVE_NAME
    if light in _STRAIGHT:
        return _STRAIGHT[light]
    return f"{_QUARTER[light]} {'corner' if is_corner(light, pointy) else 'side'}"


def step_light(light, delta):
    """The light one spot clockwise (delta 1) or counterclockwise (-1) round the hexagon;
    from the middle (ABOVE), back to Top."""
    if light not in LIGHTS or light == ABOVE:
        return 0
    return (light + delta) % 12


def faces(outward, light):
    """Whether a side whose outward direction is `outward` faces the light."""
    v = light_vector(light)
    return v is None or outward[0] * v[0] + outward[1] * v[1] > FACING


def width_share(drop, mode):
    """A band's width as a share of the hex size, for a drop in levels."""
    if mode == SAME:
        return SAME_SHARE
    return min(GROW_MAX, GROW_STEP * drop + GROW_BASE)


_SIDES = {}


def sides(pointy):
    """The six sides of a hex: [(axial direction to the hex beside it, outward unit
    vector)], side k running from corner k to corner k + 1 of corner_offsets."""
    got = _SIDES.get(pointy)
    if got is None:
        corners = corner_offsets(1.0, pointy)
        got = []
        for k in range(6):
            (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 6]
            mx, my = (ax + bx) / 2, (ay + by) / 2
            d = math.hypot(mx, my)
            out = (mx / d, my / d)
            # The neighbor whose centre lies that way.
            best = max(DIRECTIONS, key=lambda dq: _dot(_unit(hex_to_pixel(*dq, 1.0, pointy)),
                                                       out))
            got.append((best, out))
        got = _SIDES[pointy] = tuple(got)
    return got


def _unit(p):
    d = math.hypot(*p)
    return (p[0] / d, p[1] / d)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def height(elevation, obstructed, trees):
    """(elevation, height) of a hex, or None without an elevation: the height adds
    TREE_RISE for Obstructed View? Yes while tree shadows are on."""
    if elevation is None:
        return None
    return (elevation, elevation + (TREE_RISE if trees and obstructed else 0.0))


class Banded(list):
    """`bands`' answer: [(side, width share)], with `along`, the corners (j, between
    sides j - 1 and j) where a band stops and its end lies along the next side; at any
    other corner where a band stops, its end follows the miter (13.00)."""

    __slots__ = ("along",)

    def __init__(self, items=(), along=()):
        super().__init__(items)
        self.along = frozenset(along)


def _side_band(h, k, mine, height_of, pointy, settings):
    """The width share of hex h's band along side k, or None: the hex beside it there
    stands higher and that side faces the light (the tree light for a drop there only
    because of the half level). `mine` is h's (elevation, height)."""
    (dq, dr), outward = sides(pointy)[k]
    other = height_of((h[0] + dq, h[1] + dr))
    if other is None:
        return None
    drop = other[1] - mine[1]
    if drop <= 0:
        return None
    tree = other[0] - mine[0] <= 0   # higher only by the half level
    light, mode = ((settings.tree_light, settings.tree_width) if tree
                   else (settings.light, settings.width))
    return width_share(drop, mode) if faces(outward, light) else None


def _side_toward(pointy, d):
    """The side whose neighbor lies in axial direction d."""
    return next(k for k, (dq, _o) in enumerate(sides(pointy)) if dq == d)


def bands(h, height_of, pointy, settings):
    """The sides of hex h that get a band: a Banded [(side, width share)], with the
    corners where an end lies along the next side. `height_of(hex)` gives
    (elevation, height) or None (see `height`)."""
    mine = height_of(h)
    if mine is None:
        return Banded()
    out = []
    for k in range(6):
        w = _side_band(h, k, mine, height_of, pointy, settings)
        if w is not None:
            out.append((k, w))
    if not out or len(out) == 6:
        return Banded(out)
    banded = {k for k, _w in out}
    six = sides(pointy)
    along = set()
    for k in banded:
        # Each end of side k's band that stops: at corner k + 1 the next side is k + 1,
        # at corner k it is k - 1. N is the hex across that next side, H the higher hex
        # across side k.
        for nxt, corner in (((k + 1) % 6, (k + 1) % 6), ((k - 1) % 6, k)):
            if nxt in banded:
                continue
            nd, hd = six[nxt][0], six[k][0]
            n = (h[0] + nd[0], h[1] + nd[1])
            theirs = height_of(n)
            if theirs is None:
                continue
            if theirs[1] > mine[1]:
                along.add(corner)
                continue
            # N's side toward H: does N have a band of its own there?
            m = _side_toward(pointy, (hd[0] - nd[0], hd[1] - nd[1]))
            if _side_band(n, m, theirs, height_of, pointy, settings) is not None:
                along.add(corner)
    return Banded(out, along)


def _cross(p, d, q, e):
    """Where the line through p along d meets the line through q along e."""
    det = d[0] * e[1] - d[1] * e[0]
    if abs(det) < 1e-12:
        return p
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / det
    return (p[0] + d[0] * t, p[1] + d[1] * t)


def band_shapes(cx, cy, size, pointy, banded):
    """The polygons (flat x, y lists) that draw a hex's bands, `banded` as `bands`
    gives them: one per run of sides side by side (a hex banded all round in two), each
    from the hex's outline in to lines `share` x size inside it, mitered where two
    bands meet. A band keeps its full width to its end (12.06). Where it stops, its end
    lies along the hex's next side at the corners in `banded.along`, and follows the
    corner's miter at the others (13.00); a plain list of (side, share) has every end
    along the next side, as 12.06 drew them."""
    if not banded:
        return []
    widths = dict(banded)
    along = getattr(banded, "along", None)
    offsets = _corners.get((size, pointy))
    if offsets is None:
        if len(_corners) > 64:
            _corners.clear()
        offsets = _corners[(size, pointy)] = corner_offsets(size, pointy)
    corners = [(cx + dx, cy + dy) for dx, dy in offsets]
    outward = [out for _d, out in sides(pointy)]

    def inner_line(k, w):
        """A point and the direction of side k's inner line, w inside."""
        (ax, ay), (bx, by) = corners[k], corners[(k + 1) % 6]
        ox, oy = outward[k]
        return (ax - ox * w, ay - oy * w), (bx - ax, by - ay)

    def inner_corner(j):
        """Where the bands meet at corner j (between sides j - 1 and j): on the miter
        when both sides have a band. At an end that lies along the next side, where the
        band's inner line meets that side itself (width 0); at one that follows the
        miter, where it meets the miter (the other side's inner line at the same
        width)."""
        a, b = (j - 1) % 6, j % 6
        sa, sb = widths.get(a, 0.0), widths.get(b, 0.0)
        if along is not None and j not in along and (sa == 0.0) != (sb == 0.0):
            sa = sb = sa or sb
        return _cross(*inner_line(a, sa * size), *inner_line(b, sb * size))

    if len(widths) == 6:
        runs = [[0, 1, 2], [3, 4, 5]]
    else:
        start = next(k for k in range(6) if k in widths and (k - 1) % 6 not in widths)
        runs, run = [], []
        for i in range(6):
            k = (start + i) % 6
            if k in widths:
                run.append(k)
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
    shapes = []
    for run in runs:
        outer = [corners[k] for k in run] + [corners[(run[-1] + 1) % 6]]
        inner = [inner_corner(k) for k in run] + [inner_corner((run[-1] + 1) % 6)]
        pts = outer + inner[::-1]
        shapes.append([v for p in pts for v in p])
    return shapes


def clip(flat, window):
    """The part of polygon `flat` (x, y flat) inside the convex polygon `window`
    ([(x, y)]), as a flat list, or [] (a split shared hex's piece of a band)."""
    pts = list(zip(flat[0::2], flat[1::2]))
    n = len(window)
    area = sum(window[i][0] * window[(i + 1) % n][1] - window[(i + 1) % n][0] * window[i][1]
               for i in range(n))
    sign = 1.0 if area >= 0 else -1.0
    for i in range(n):
        if not pts:
            break
        (ax, ay), (bx, by) = window[i], window[(i + 1) % n]

        def side(p):
            return sign * ((bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax))

        out = []
        for j, p in enumerate(pts):
            q = pts[j - 1]
            sp, sq = side(p), side(q)
            if sp >= 0:
                if sq < 0:
                    t = sq / (sq - sp)
                    out.append((q[0] + (p[0] - q[0]) * t, q[1] + (p[1] - q[1]) * t))
                out.append(p)
            elif sq >= 0:
                t = sq / (sq - sp)
                out.append((q[0] + (p[0] - q[0]) * t, q[1] + (p[1] - q[1]) * t))
        pts = out
    return [v for p in pts for v in p] if len(pts) >= 3 else []
