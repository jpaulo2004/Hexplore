"""Icons: generic vector shapes placed freely on hexes. No tkinter here.

An icon is a shape (circle, star, arrow, a short text...) with a transform
(offset from the hex center, scale, rotation, reflection) and a style (fill,
outline, opacity, drop shadow, clip to hex). Shapes are outlines in a unit box
from -1 to 1; `icon_contours` turns them into screen points, so the canvas
renderer, the icon editor and the PNG export all draw the same geometry.

Positions and sizes are relative to the hex radius, so icons zoom with the map.
"""

import copy
import math
import uuid

# (shape key, label). Every starter icon is a plain geometric shape or text.
SHAPES = (
    ("circle", "Circle"), ("square", "Square"), ("triangle", "Triangle"),
    ("diamond", "Diamond"), ("hexagon", "Hexagon"), ("star", "Star"), ("plus", "Cross"),
    ("x", "X"), ("ring", "Ring"), ("crescent", "Crescent"), ("arrow", "Arrow"),
    ("double_arrow", "Double arrow"), ("line", "Line"), ("text", "Text"),
    ("image", "Image"),
)
# Pattern icons (11.14) are a shape of their own, not in the list above (the icon
# editor's Shape box): they come from the pattern icon palettes.
PATTERN = "pattern"
IMAGE = "image"
SHAPE_LABELS = dict(SHAPES, **{PATTERN: "Pattern"})

ICON_BASE = 0.45          # icon radius at scale 1, as a fraction of the hex radius
MIN_SCALE, MAX_SCALE = 0.05, 6.0
SHADOW_OFFSET = (0.05, 0.07)  # in hex radii
DEFAULT_FILL = "#f2efe6"
DEFAULT_OUTLINE = "#15171c"
# On a palette icon (7.08, 8.09): it was saved with its X and Y, and stamping or
# dropping it puts it there. Stored with the icon's other keys; placed icons don't
# carry it.
KEEP_POSITION = "keep_position"
# On a palette icon (8.10): the tag ids it carries. Every hex whose icon is linked to it
# has them; placed icons don't carry the key (they follow their palette icon live).
ICON_TAGS = "tags"
# What doesn't count as an icon's look: where it is, what it is called and linked to.
_NOT_LOOK = ("id", "link", "name", "x", "y", KEEP_POSITION, ICON_TAGS,
             "picture_name", "picture_transparent", "hidden")


def new_icon_id():
    return f"i_{uuid.uuid4().hex[:12]}"


class Icon:
    """An icon. A pattern icon (11.14) has `pattern` (its key in patterns.PATTERNS) and
    `side` (its color worked out darker or lighter than the hex's paint, used while
    `fill` is None; a fill of its own wins). Its scale makes the pattern's hex that many
    hex radii (1: the map hex), and it is always cut to the hex.

    In a file a pattern icon is written as an empty text icon with the keys "pattern"
    and "side": builds before 11.14 keep it (the two as unknown keys) and draw nothing
    for it; reading it back, "pattern" makes it a pattern icon again."""

    KNOWN = ("id", "shape", "text", "x", "y", "scale", "rotation", "flip_h", "flip_v", "fill",
             "outline", "outline_width", "opacity", "shadow", "clip", "link", "name",
             "pattern", "side", "picture", "picture_name", "picture_transparent", "hidden")

    def __init__(self, id=None, shape="circle", text="", x=0.0, y=0.0, scale=1.0, rotation=0.0,
                 flip_h=False, flip_v=False, fill=DEFAULT_FILL, outline=DEFAULT_OUTLINE,
                 outline_width=1.0, opacity=1.0, shadow=False, clip=False, link=None, name="",
                 pattern=None, side=None, picture=None, picture_name="",
                 picture_transparent=True, hidden=False, extra=None):
        self.id = id or new_icon_id()
        self.shape = shape if shape in SHAPE_LABELS else "circle"
        if self.shape == PATTERN:
            from .patterns import SIDES, pattern as find_pattern
            self.pattern = str(pattern or "")
            known = find_pattern(self.pattern)
            self.side = side if side in SIDES else (known.side if known else SIDES[0])
        else:
            self.pattern = self.side = None
        if self.shape == IMAGE:
            self.picture = str(picture or "")
            self.picture_name = str(picture_name or "")
            self.picture_transparent = True if picture_transparent is None else bool(picture_transparent)
        else:
            self.picture = ""
            self.picture_name = ""
            self.picture_transparent = True
        self.text = text
        self.x = float(x)
        self.y = float(y)
        self.scale = min(MAX_SCALE, max(MIN_SCALE, float(scale)))
        self.rotation = float(rotation) % 360.0
        self.flip_h = bool(flip_h)
        self.flip_v = bool(flip_v)
        self.fill = fill or None
        self.outline = outline or None
        self.outline_width = max(0.0, min(5.0, float(outline_width)))
        self.opacity = max(0.0, min(1.0, float(opacity)))
        self.shadow = bool(shadow)
        self.clip = bool(clip)
        # Icons stamped from the same palette icon share a link, its id (8.09), so an
        # edit can reach "all copies".
        self.link = link
        self.name = name
        self.hidden = bool(hidden)
        self.extra = extra or {}

    def copy(self):
        return Icon(**{k: getattr(self, k) for k in self.KNOWN}, extra=copy.deepcopy(self.extra))

    def __eq__(self, other):
        return isinstance(other, Icon) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"Icon({self.shape!r}, id={self.id!r})"

    @property
    def keeps_position(self):
        """A palette icon saved with its position (see KEEP_POSITION)."""
        return bool(self.extra.get(KEEP_POSITION))

    @property
    def carried_tags(self):
        """The tag ids a palette icon carries (see ICON_TAGS)."""
        tags = self.extra.get(ICON_TAGS)
        return [str(t) for t in tags] if isinstance(tags, list) else []

    def look_key(self):
        """The icon's look, comparable between icons: two icons with the same key look the
        same wherever they are (8.10, "hexes that already have this icon")."""
        d = self.to_dict()
        return repr(sorted((k, v) for k, v in d.items() if k not in _NOT_LOOK))

    def label(self):
        if self.shape == "text" and self.text:
            return f"\"{self.text}\""
        if self.shape == PATTERN and not self.name:
            from .patterns import name_of
            return name_of(self.pattern)
        if self.shape == IMAGE and not self.name:
            return self.picture_name or SHAPE_LABELS[self.shape]
        return self.name or SHAPE_LABELS[self.shape]

    def placed_copy(self, x=None, y=None):
        """A new icon placed from this one (a palette icon or another copy), linked to it."""
        out = self.copy()
        out.id = new_icon_id()
        out.link = self.link or self.id
        out.extra.pop(KEEP_POSITION, None)
        out.extra.pop(ICON_TAGS, None)
        if x is not None:
            out.x, out.y = x, y
        return out

    def to_dict(self):
        d = {k: getattr(self, k) for k in self.KNOWN}
        if self.shape == PATTERN:   # an empty text icon to older builds (see the class)
            d["shape"], d["text"] = "text", ""
            d.pop("picture", None)
            d.pop("picture_name", None)
            d.pop("picture_transparent", None)
        elif self.shape == IMAGE:   # an empty text icon to older builds (15.14)
            d["shape"], d["text"] = "text", ""
            del d["pattern"], d["side"]
            d["picture"] = self.picture or ""
            if not self.picture_name:
                d.pop("picture_name", None)
            if self.picture_transparent:
                d.pop("picture_transparent", None)
        else:
            del d["pattern"], d["side"]
            d.pop("picture", None)
            d.pop("picture_name", None)
            d.pop("picture_transparent", None)
        if not self.hidden:
            d.pop("hidden", None)
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        kw = {k: d[k] for k in cls.KNOWN if k in d}
        if kw.get("shape") == IMAGE:
            kw.pop("pattern", None)
            kw.pop("side", None)
        elif isinstance(kw.get("pattern"), str) and kw["pattern"] and kw.get("shape") in (None, "text", PATTERN):
            kw["shape"] = PATTERN
            kw.pop("picture", None)
            kw.pop("picture_name", None)
            kw.pop("picture_transparent", None)
        elif isinstance(kw.get("picture"), str) and kw.get("shape") in (None, "text") and not kw.get("text"):
            kw["shape"] = IMAGE
            kw.pop("pattern", None)
            kw.pop("side", None)
        else:
            kw.pop("pattern", None)
            kw.pop("side", None)
            kw.pop("picture", None)
            kw.pop("picture_name", None)
            kw.pop("picture_transparent", None)
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        try:
            return cls(**kw, extra=extra)
        except (TypeError, ValueError):
            return cls(extra=dict(extra, **{k: v for k, v in kw.items() if k != "id"}))


# ---------------------------------------------------------------------------
# Shape geometry in the unit box (y points down, like the screen)
# ---------------------------------------------------------------------------
def _circle(r, n=40, cx=0.0, cy=0.0, start=0.0):
    return [(cx + r * math.cos(start + 2 * math.pi * i / n),
             cy + r * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


def _star(points=5, outer=1.0, inner=0.42):
    out = []
    for i in range(points * 2):
        r = outer if i % 2 == 0 else inner
        a = -math.pi / 2 + math.pi * i / points
        out.append((r * math.cos(a), r * math.sin(a)))
    return out


def _plus(arm=0.34, length=1.0):
    a, b = arm, length
    return [(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a),
            (-b, a), (-b, -a), (-a, -a)]


def _rotate_pts(pts, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return [(x * c - y * s, x * s + y * c) for x, y in pts]


def _crescent():
    """The part of the unit circle outside a second circle, nudged to the right."""
    cx, cy, r2 = 0.42, -0.12, 0.84
    # Intersection points of |p| = 1 and |p - c| = r2.
    d = math.hypot(cx, cy)
    a = (1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, 1 - a * a))
    ux, uy = cx / d, cy / d
    px, py = a * ux, a * uy
    p1 = (px - h * uy, py + h * ux)
    p2 = (px + h * uy, py - h * ux)
    base = math.atan2(-cy, -cx)  # the side of the outer circle away from the cut

    def arc(center, radius, frm, to, through):
        a0 = math.atan2(frm[1] - center[1], frm[0] - center[0])
        a1 = math.atan2(to[1] - center[1], to[0] - center[0])
        span = (a1 - a0) % (2 * math.pi)
        mid = (through - a0) % (2 * math.pi)
        if mid > span:  # go the other way round, so the arc passes `through`
            span -= 2 * math.pi
        return [(center[0] + radius * math.cos(a0 + span * i / 24),
                 center[1] + radius * math.sin(a0 + span * i / 24)) for i in range(25)]

    outer = arc((0, 0), 1.0, p1, p2, base)
    inner = arc((cx, cy), r2, p2, p1, base)
    return outer + inner[1:-1]


_SHAPE_CACHE = {}


def unit_contours(shape):
    """Outlines of a shape in the unit box. Most shapes have one contour; the
    ring has an outer and an inner one."""
    got = _SHAPE_CACHE.get(shape)
    if got is not None:
        return got
    if shape == "circle":
        got = [_circle(1.0)]
    elif shape == "square":
        got = [[(-0.82, -0.82), (0.82, -0.82), (0.82, 0.82), (-0.82, 0.82)]]
    elif shape == "triangle":
        got = [[(0.0, -0.95), (0.95, 0.72), (-0.95, 0.72)]]
    elif shape == "diamond":
        got = [[(0.0, -1.0), (0.75, 0.0), (0.0, 1.0), (-0.75, 0.0)]]
    elif shape == "hexagon":
        got = [_circle(0.95, 6, start=-math.pi / 2)]
    elif shape == "star":
        got = [_star()]
    elif shape == "plus":
        got = [_plus()]
    elif shape == "x":
        got = [_rotate_pts(_plus(0.3, 1.05), 45)]
    elif shape == "ring":
        got = [_circle(1.0), list(reversed(_circle(0.62)))]
    elif shape == "crescent":
        got = [_crescent()]
    elif shape == "arrow":
        got = [[(-1.0, -0.17), (0.25, -0.17), (0.25, -0.52), (1.0, 0.0), (0.25, 0.52),
                (0.25, 0.17), (-1.0, 0.17)]]
    elif shape == "double_arrow":
        got = [[(-1.0, 0.0), (-0.38, -0.52), (-0.38, -0.17), (0.38, -0.17), (0.38, -0.52),
                (1.0, 0.0), (0.38, 0.52), (0.38, 0.17), (-0.38, 0.17), (-0.38, 0.52)]]
    elif shape in ("line", IMAGE):
        got = [[(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]] if shape == IMAGE else \
              [[(-1.0, -0.07), (1.0, -0.07), (1.0, 0.07), (-1.0, 0.07)]]
    else:  # text: its box, used for handles and hit testing
        got = []
    _SHAPE_CACHE[shape] = got
    return got


def text_half_width(icon):
    return max(0.5, 0.36 * max(1, len(icon.text)))


def unit_box(icon):
    """The icon's bounding box in the unit space, as four corners. A pattern's is the
    square around its hex (radius 1 / ICON_BASE in this space), whatever its turn."""
    if icon.shape == PATTERN:
        w = 1.0 / ICON_BASE
        return [(-w, -w), (w, -w), (w, w), (-w, w)]
    if icon.shape == "text":
        w = text_half_width(icon)
        return [(-w, -0.75), (w, -0.75), (w, 0.75), (-w, 0.75)]
    return [(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0), (-1.0, 1.0)]


# ---------------------------------------------------------------------------
# Transforms
# ---------------------------------------------------------------------------
def pixel_radius(icon, hex_size):
    return icon.scale * ICON_BASE * hex_size


def transformer(icon, cx, cy, hex_size):
    """A function mapping unit-box points to screen points for this icon on a hex
    centered at (cx, cy) with the given radius. Order: reflect, scale, rotate, move."""
    s = pixel_radius(icon, hex_size)
    t = math.radians(icon.rotation)
    c, sn = math.cos(t), math.sin(t)
    fx = -1.0 if icon.flip_h else 1.0
    fy = -1.0 if icon.flip_v else 1.0
    ox = cx + icon.x * hex_size
    oy = cy + icon.y * hex_size

    def apply(p):
        x, y = p[0] * fx * s, p[1] * fy * s
        return ox + x * c - y * sn, oy + x * sn + y * c
    return apply


def inverse(icon, cx, cy, hex_size, px, py):
    """Screen point back to the icon's unit space."""
    s = pixel_radius(icon, hex_size) or 1e-9
    t = math.radians(-icon.rotation)
    c, sn = math.cos(t), math.sin(t)
    x = px - (cx + icon.x * hex_size)
    y = py - (cy + icon.y * hex_size)
    x, y = x * c - y * sn, x * sn + y * c
    x, y = x / s, y / s
    if icon.flip_h:
        x = -x
    if icon.flip_v:
        y = -y
    return x, y


def hex_corners(cx, cy, size, pointy):
    start = 30 if pointy else 0
    return [(cx + size * math.cos(math.radians(60 * i - start)),
             cy + size * math.sin(math.radians(60 * i - start))) for i in range(6)]


def clip_convex(subject, clip):
    """Sutherland-Hodgman: clip a polygon against a convex polygon (clockwise on screen)."""
    out = list(subject)
    n = len(clip)
    for i in range(n):
        if not out:
            break
        ax, ay = clip[i]
        bx, by = clip[(i + 1) % n]

        def inside(p):
            return (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) >= 0

        def cross(p, q):
            dx1, dy1 = q[0] - p[0], q[1] - p[1]
            dx2, dy2 = bx - ax, by - ay
            den = dx1 * dy2 - dy1 * dx2
            if abs(den) < 1e-12:
                return q
            t = ((ax - p[0]) * dy2 - (ay - p[1]) * dx2) / den
            return p[0] + t * dx1, p[1] + t * dy1

        inp, out = out, []
        prev = inp[-1]
        for cur in inp:
            if inside(cur):
                if not inside(prev):
                    out.append(cross(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(cross(prev, cur))
            prev = cur
    return out


def icon_contours(icon, cx, cy, hex_size, pointy, offset=(0.0, 0.0)):
    """Screen-space contours for a non-text icon, clipped to the hex if asked.
    `offset` shifts everything (in hex radii), for the drop shadow."""
    f = transformer(icon, cx + offset[0] * hex_size, cy + offset[1] * hex_size, hex_size)
    contours = [[f(p) for p in c] for c in unit_contours(icon.shape)]
    if icon.clip:
        clip = hex_corners(cx, cy, hex_size * 0.985, pointy)
        contours = [c for c in (clip_convex(c, clip) for c in contours) if len(c) >= 3]
    return contours


def keyhole(contours):
    """Join an outer contour and holes into one polygon by cutting a thin seam,
    so a canvas or Pillow polygon fill leaves the holes empty."""
    if len(contours) <= 1:
        return contours[0] if contours else []
    outer = list(contours[0])
    for hole in contours[1:]:
        # Bridge from the outer point nearest to the hole's first point.
        hx, hy = hole[0]
        i = min(range(len(outer)), key=lambda k: (outer[k][0] - hx) ** 2 + (outer[k][1] - hy) ** 2)
        outer = outer[:i + 1] + list(hole) + [hole[0], outer[i]] + outer[i + 1:]
    return outer


def screen_box(icon, cx, cy, hex_size):
    f = transformer(icon, cx, cy, hex_size)
    return [f(p) for p in unit_box(icon)]


def hit_test(icon, cx, cy, hex_size, px, py, slack=0.15):
    u, v = inverse(icon, cx, cy, hex_size, px, py)
    (x0, y0), _, (x1, y1), _ = unit_box(icon)
    return x0 - slack <= u <= x1 + slack and y0 - slack <= v <= y1 + slack


def text_pixel_size(icon, hex_size):
    return max(6, int(round(pixel_radius(icon, hex_size) * 1.25)))


def outline_pixels(icon, hex_size):
    if not icon.outline or icon.outline_width <= 0:
        return 0
    return max(1.0, icon.outline_width * pixel_radius(icon, hex_size) * 0.1)
