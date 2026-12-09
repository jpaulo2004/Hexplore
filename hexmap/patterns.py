"""Pattern icons (11.14): the swatch patterns as a kind of map icon. No tkinter here.

The designs live in pattern_data/overworld.json and underground.json, one pattern
per swatch key ("mountain", "deep-water"...): marks as SVG path data in a pointy-top hex
200 units tall (corners at radius 100) centered on 0,0. A string is a line, stroked
`line_width` wide (3.4) with round caps and joins; [path, 1] is a filled dot. `side`
says how the marks are colored: darker or lighter than the hex's paint (`mark_color`).

The landmark icons (13.02) live in landmark_data/, one file per built-in icon palette,
in the same units: a string is a line, [path, 1, ...] a filled shape (even-odd: its
holes stay open), [path, 0, ...] a line; every line `line_width` (3.6) wide. They are
pattern icons too, keyed "landmark/<key>", each with one tag "landmark" > its name
(LANDMARKS keeps each file's order, name and tag) and its color #1a1a1a to start.

Here the marks are read once and flattened into polylines in units of the pattern
hex's radius (corners at 1). `placed` moves them as an icon's transform says, in units
of the map hex's radius: at scale 1 the pattern's hex is the map hex. On flat-top maps
the pattern is turned FLAT_TURN degrees, so its hex lines up with the map's. Drawing is
elsewhere: the canvas (pattern_draw), Pillow images (pattern_render), export, menus.
"""

import colorsys
import json
import math
import os
import re

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pattern_data")
FILES = ("overworld.json", "underground.json")
LANDMARK_HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "landmark_data")
LANDMARK_FILES = ("where-people-live.json", "wonders-and-monuments.json",
                  "danger-and-mystery.json")
LANDMARK = "landmark"    # the landmarks' group, the start of their keys and their tag
LANDMARK_COLOR = "#1a1a1a"
# The hex a landmark is shown on in the strips and menus (they are icons, not swatches:
# on the map nothing is painted behind them). Light, so the dark ink shows on any theme.
LANDMARK_CHIP = "#dcd6c8"
UNITS = 100.0            # the pattern hex's radius in the files' units
DARKER, LIGHTER = "darker", "lighter"
SIDES = (DARKER, LIGHTER)
FLAT_TURN = 30.0         # turned on flat-top maps, so the pattern's hex is the map's
STEP = 3.0               # curves are flattened into pieces about this long (file units)


class Mark:
    """One mark: its points (pattern radius units), whether it closes on itself, and
    whether it is a filled dot rather than a line. A landmark's filled shape is filled
    even-odd (`evenodd`): its subpaths are joined into one polygon by thin seams
    (icons.keyhole), so its holes stay open in every drawing that fills even-odd."""

    __slots__ = ("points", "closed", "filled", "evenodd")

    def __init__(self, points, closed=False, filled=False, evenodd=False):
        self.points = tuple(points)
        self.closed = bool(closed)
        self.filled = bool(filled)
        self.evenodd = bool(evenodd)


class Pattern:
    """A pattern's marks, with `share`, its lines' width as a share of the pattern
    hex's height (the swatch patterns' 3.4 of 200, the landmarks' 3.6)."""

    __slots__ = ("key", "name", "side", "group", "marks", "share")

    def __init__(self, key, name, side, group, marks, share=None):
        self.key, self.name, self.side, self.group = key, name, side, group
        self.marks = tuple(marks)
        self.share = share


# ---------------------------------------------------------------------------
# SVG path data, flattened
# ---------------------------------------------------------------------------
_TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _pieces(length):
    return max(1, min(48, int(math.ceil(length / STEP))))


def _cubic(p0, p1, p2, p3):
    n = _pieces(math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3))
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0]
                    + t * t * t * p3[0],
                    u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1]
                    + t * t * t * p3[1]))
    return out


def _quad(p0, p1, p2):
    n = _pieces(math.dist(p0, p1) + math.dist(p1, p2))
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def _arc(p0, rx, ry, phi, large, sweep, p1):
    """SVG's elliptical arc from p0 to p1 (its endpoint form, the spec's F.6.5)."""
    if p0 == p1:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [p1]
    c, s = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1, y1 = c * dx + s * dy, -s * dx + c * dy
    lam = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
    if lam > 1:
        k = math.sqrt(lam)
        rx, ry = rx * k, ry * k
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    f = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        f = -f
    cx1, cy1 = f * rx * y1 / ry, -f * ry * x1 / rx
    cx = c * cx1 - s * cy1 + (p0[0] + p1[0]) / 2
    cy = s * cx1 + c * cy1 + (p0[1] + p1[1]) / 2
    a0 = math.atan2((y1 - cy1) / ry, (x1 - cx1) / rx)
    a1 = math.atan2((-y1 - cy1) / ry, (-x1 - cx1) / rx)
    da = a1 - a0
    if sweep and da < 0:
        da += 2 * math.pi
    elif not sweep and da > 0:
        da -= 2 * math.pi
    n = _pieces(abs(da) * max(rx, ry))
    out = []
    for i in range(1, n + 1):
        a = a0 + da * i / n
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + c * ex - s * ey, cy + s * ex + c * ey))
    out[-1] = p1
    return out


def parse_path(d):
    """SVG path data as [(points, closed)], one per subpath, in the path's units."""
    tokens = _TOKEN.findall(d)
    out, pts, closed = [], [], False
    cur = start = (0.0, 0.0)
    last_ctrl, last_cmd = None, None
    i, cmd = 0, None

    def finish():
        if len(pts) >= 2 or (pts and closed):
            out.append((list(pts), closed))

    while i < len(tokens):
        t = tokens[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                closed = True
                cur = start
                finish()
                pts, closed = [start], False   # a line after Z starts where it closed
                last_cmd = "Z"
                continue
        elif cmd is None:
            raise ValueError("a mark must start with a command")
        n = _ARGS[cmd.upper()]
        args = [float(v) for v in tokens[i:i + n]]
        if len(args) < n:
            break
        i += n
        rel = cmd.islower()
        up = cmd.upper()
        ox, oy = cur if rel else (0.0, 0.0)
        ctrl = None
        if up == "M":
            finish()
            cur = start = (ox + args[0], oy + args[1])
            pts, closed = [cur], False
            cmd = "l" if rel else "L"   # pairs after a move are lines
        elif up == "L":
            cur = (ox + args[0], oy + args[1])
            pts.append(cur)
        elif up == "H":
            cur = ((cur[0] if rel else 0.0) + args[0], cur[1])
            pts.append(cur)
        elif up == "V":
            cur = (cur[0], (cur[1] if rel else 0.0) + args[0])
            pts.append(cur)
        elif up in "CS":
            if up == "C":
                p1 = (ox + args[0], oy + args[1])
                rest = args[2:]
            else:
                p1 = ((2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1])
                      if last_cmd in "CS" and last_ctrl else cur)
                rest = args
            p2 = (ox + rest[0], oy + rest[1])
            p3 = (ox + rest[2], oy + rest[3])
            pts += _cubic(cur, p1, p2, p3)
            ctrl, cur = p2, p3
        elif up in "QT":
            if up == "Q":
                p1 = (ox + args[0], oy + args[1])
                p2 = (ox + args[2], oy + args[3])
            else:
                p1 = ((2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1])
                      if last_cmd in "QT" and last_ctrl else cur)
                p2 = (ox + args[0], oy + args[1])
            pts += _quad(cur, p1, p2)
            ctrl, cur = p1, p2
        elif up == "A":
            end = (ox + args[5], oy + args[6])
            pts += _arc(cur, args[0], args[1], args[2], bool(args[3]), bool(args[4]), end)
            cur = end
        last_ctrl, last_cmd = ctrl, up
    finish()
    return out


def _marks(raw):
    """A pattern's marks from the file: strings are lines, [path, 1] filled dots."""
    out = []
    for m in raw:
        filled = isinstance(m, list)
        d = m[0] if filled else m
        for pts, closed in parse_path(d):
            out.append(Mark([(x / UNITS, y / UNITS) for x, y in pts], closed or filled,
                            filled))
    return out


def _landmark_marks(raw):
    """A landmark's marks (13.02): strings and [path, 0, ...] are lines; [path, 1, ...]
    is one filled shape, even-odd, its subpaths joined by seams so the holes stay open.
    Anything after the second item is the design tools' and means nothing here."""
    from .icons import keyhole
    out = []
    for m in raw:
        if isinstance(m, list):
            d, filled = m[0], bool(m[1]) if len(m) > 1 else False
        else:
            d, filled = m, False
        subpaths = parse_path(d)
        if filled:
            rings = [[(x / UNITS, y / UNITS) for x, y in pts] for pts, _closed in subpaths
                     if len(pts) >= 3]
            if rings:
                out.append(Mark(keyhole(rings), True, True, True))
            continue
        for pts, closed in subpaths:
            out.append(Mark([(x / UNITS, y / UNITS) for x, y in pts], closed, False))
    return out


def _load_landmarks(patterns):
    """The landmark files into `patterns`; [(palette name, [keys])] in the files' order,
    and {key: (name, [tag path])}."""
    palettes, about = [], {}
    for name in LANDMARK_FILES:
        with open(os.path.join(LANDMARK_HERE, name), encoding="utf-8") as f:
            data = json.load(f)
        share = float(data.get("line_width", 3.6)) / (2 * UNITS)
        keys = []
        for raw_key, p in data["icons"].items():
            key = f"{LANDMARK}/{raw_key}"
            patterns[key] = Pattern(key, p.get("name", raw_key), DARKER, LANDMARK,
                                    _landmark_marks(p.get("marks") or ()), share)
            about[key] = (p.get("name", raw_key), list(p.get("tag") or (LANDMARK, raw_key)))
            keys.append(key)
        palettes.append((data.get("palette", name), keys))
    return palettes, about


def _load():
    patterns, width = {}, 3.4
    for name in FILES:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            data = json.load(f)
        width = float(data.get("line_width", width))
        for key, p in data["patterns"].items():
            if key in patterns:
                continue   # chasm: one pattern shared by both palettes
            side = p.get("side") if p.get("side") in SIDES else DARKER
            patterns[key] = Pattern(key, p.get("name", key), side, data.get("group", ""),
                                    _marks(p.get("marks") or ()))
    share = width / (2 * UNITS)
    for p in patterns.values():
        p.share = share
    landmarks = _load_landmarks(patterns)
    return patterns, share, landmarks


# Every pattern by key, in the files' order (solid rock's has no marks), the landmarks
# after them; the swatch patterns' line width as a share of the pattern hex's radius
# (3.4 of 200 tall: 0.017 of the height); the landmark palettes [(name, [keys])] and
# each landmark's name and tag path.
PATTERNS, LINE_SHARE, (LANDMARK_PALETTES, LANDMARKS) = _load()


def is_landmark(key):
    return isinstance(key, str) and key.startswith(LANDMARK + "/")


def share_of(icon):
    """The line width of a pattern icon's marks, as a share of its pattern hex's height."""
    p = PATTERNS.get(icon.pattern)
    return p.share if p is not None and p.share else LINE_SHARE


def pattern(key):
    return PATTERNS.get(key)


def name_of(key):
    p = PATTERNS.get(key)
    return p.name if p is not None else str(key)


def key_of(swatch_name):
    """The pattern key for a swatch's name ("high peaks" -> "high-peaks")."""
    return swatch_name.replace(" ", "-")


# ---------------------------------------------------------------------------
# Colors: worked out from the hex's paint, as a theme's roles from its main colors
# ---------------------------------------------------------------------------
_colors = {}


def mark_color(paint, side):
    """The marks' color on a hex painted `paint` (#rrggbb): darker (brightness x 0.84,
    color strength x 1.22 + 0.03) or lighter (brightness x 1.32 + 0.06, or + 0.28 when
    under 0.3; color strength x 0.82), in HSV."""
    key = (paint, side)
    got = _colors.get(key)
    if got is not None:
        return got
    try:
        rgb = tuple(int(paint[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    except (TypeError, ValueError):
        rgb = (0.5, 0.5, 0.5)
    h, s, v = colorsys.rgb_to_hsv(*rgb)
    if side == LIGHTER:
        v2, s2 = (min(1.0, v * 1.32 + 0.06) if v >= 0.3 else v + 0.28), s * 0.82
    else:
        v2, s2 = v * 0.84, min(1.0, s * 1.22 + 0.03)
    got = "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c * 255))))
                                  for c in colorsys.hsv_to_rgb(h, s2, v2))
    if len(_colors) > 4096:
        _colors.clear()
    _colors[key] = got
    return got


def swatch_color(key):
    """The color of the built-in swatch a pattern belongs to (Terrain & Biomes, or
    Underground for the underground ones): what menus show a pattern on."""
    from .palettes import BUILTIN_PALETTES
    if is_landmark(key):
        return LANDMARK_CHIP
    p = PATTERNS.get(key)
    pal = "pal_underground" if p is not None and p.group == "underground" else "pal_terrain"
    for palette in BUILTIN_PALETTES:
        if palette.id == pal:
            for s in palette.swatches:
                if key_of(s.name) == key and isinstance(s.fill, str):
                    return s.fill
    return "#808080"


# ---------------------------------------------------------------------------
# Placing: an icon's transform, in units of the map hex's radius
# ---------------------------------------------------------------------------
_placed = {}


def transform_key(icon, pointy):
    return (icon.pattern, round(icon.scale, 4), round(icon.rotation, 3), icon.flip_h,
            icon.flip_v, round(icon.x, 4), round(icon.y, 4), bool(pointy))


def placed(icon, pointy):
    """The icon's marks as [Mark] in units of the map hex's radius, around its center:
    reflected, scaled, turned (FLAT_TURN more on flat-top maps) and moved as icons are
    (icons.transformer), the pattern's hex radius being `scale` hex radii."""
    key = transform_key(icon, pointy)
    got = _placed.get(key)
    if got is not None:
        return got
    p = PATTERNS.get(icon.pattern)
    if p is None:
        got = ()
    else:
        k = icon.scale
        t = math.radians(icon.rotation + (0.0 if pointy else FLAT_TURN))
        c, s = math.cos(t), math.sin(t)
        fx = -k if icon.flip_h else k
        fy = -k if icon.flip_v else k
        ox, oy = icon.x, icon.y

        def move(pt):
            x, y = pt[0] * fx, pt[1] * fy
            return (ox + x * c - y * s, oy + x * s + y * c)
        got = tuple(Mark([move(pt) for pt in m.points], m.closed, m.filled, m.evenodd)
                    for m in p.marks)
    if len(_placed) > 512:
        _placed.clear()
    _placed[key] = got
    return got


def line_width(icon, hex_size):
    """The marks' width in pixels on a hex of radius `hex_size`: 3.4 of 200 at scale 1
    (a landmark's 3.6), never under one pixel."""
    return max(1.0, share_of(icon) * icon.scale * hex_size)


def hex_points(radius, pointy):
    """The corners of a hex of `radius` around 0, 0 (as the map draws them)."""
    start = 30 if pointy else 0
    return [(radius * math.cos(math.radians(60 * i - start)),
             radius * math.sin(math.radians(60 * i - start))) for i in range(6)]


def _inside(p, a, b):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]) >= 0


def clip_line(points, window):
    """The parts of polyline `points` inside the convex polygon `window` (clockwise on
    screen, as hex_points gives it): [[points]]."""
    n = len(window)
    out, run = [], []
    for a, b in zip(points, points[1:]):
        t0, t1 = 0.0, 1.0
        dx, dy = b[0] - a[0], b[1] - a[1]
        keep = True
        for i in range(n):
            p, q = window[i], window[(i + 1) % n]
            ex, ey = q[0] - p[0], q[1] - p[1]
            # inside when ex * (y - py) - ey * (x - px) >= 0, along the segment
            f0 = ex * (a[1] - p[1]) - ey * (a[0] - p[0])
            fd = ex * dy - ey * dx
            if abs(fd) < 1e-12:
                if f0 < 0:
                    keep = False
                    break
                continue
            t = -f0 / fd
            if fd > 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                keep = False
                break
        if not keep:
            if len(run) >= 2:
                out.append(run)
            run = []
            continue
        start = (a[0] + dx * t0, a[1] + dy * t0)
        end = (a[0] + dx * t1, a[1] + dy * t1)
        if run and t0 == 0.0:
            run.append(end)
        else:
            if len(run) >= 2:
                out.append(run)
            run = [start, end]
        if t1 < 1.0:
            out.append(run)
            run = []
    if len(run) >= 2:
        out.append(run)
    return out


_clipped = {}


def clipped(icon, pointy, clip):
    """`placed` marks clipped to the map hex (radius `clip`, in hex radii): lines as
    [[points]] runs, dots as polygons. [(runs or polygon, filled)]. For drawing with
    canvas lines (no Pillow) and menu pictures."""
    from .icons import clip_convex
    key = transform_key(icon, pointy) + (round(clip, 4),)
    got = _clipped.get(key)
    if got is not None:
        return got
    window = hex_points(clip, pointy)
    out = []
    for m in placed(icon, pointy):
        if m.filled:
            poly = clip_convex(list(m.points), window)
            if len(poly) >= 3:
                out.append((poly, True))
            continue
        pts = list(m.points) + ([m.points[0]] if m.closed else [])
        runs = clip_line(pts, window)
        if runs:
            out.append((runs, False))
    got = tuple(out)
    if len(_clipped) > 512:
        _clipped.clear()
    _clipped[key] = got
    return got
