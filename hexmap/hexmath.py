"""Pure hex-grid math. No tkinter here.

Coordinates are axial (q, r); the cube coordinate s is -q - r. Offset
coordinates use "odd-r" for pointy-top grids and "odd-q" for flat-top grids.
Conventions follow https://www.redblobgames.com/grids/hexagons/
"""

import math

SQRT3 = math.sqrt(3.0)

FREEFORM = "Free-form"   # an explicit set of hexes (what a grown hexagon becomes)
SHAPES = ("Rectangle", "Hexagon", "Parallelogram", "Triangle", FREEFORM)
MAX_DIM = 100            # the default size limit (Expand maximum raises it)
HARD_MAX_DIM = 250       # the highest Expand maximum
MAX_RADIUS = 50
EXPAND_ROWS = 3          # how far a stroke near the edge grows the map
EXPAND_REACH = 2         # a stroke this close to the edge (the edge hex is 1) grows it

DIRECTIONS = ((1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1))


def hex_distance(a, b):
    dq, dr = a[0] - b[0], a[1] - b[1]
    return (abs(dq) + abs(dr) + abs(dq + dr)) // 2


def hex_round(fq, fr):
    fs = -fq - fr
    q, r, s = round(fq), round(fr), round(fs)
    dq, dr, ds = abs(q - fq), abs(r - fr), abs(s - fs)
    if dq > dr and dq > ds:
        q = -r - s
    elif dr > ds:
        r = -q - s
    return int(q), int(r)


def hex_neighbors(h):
    q, r = h
    return [(q + dq, r + dr) for dq, dr in DIRECTIONS]


def hex_line(a, b):
    n = hex_distance(a, b)
    if n == 0:
        return [a]
    # A tiny nudge keeps the sample points off hex edges, so ties never occur.
    aq, ar = a[0] + 1e-6, a[1] + 2e-6
    bq, br = b[0] + 1e-6, b[1] + 2e-6
    return [hex_round(aq + (bq - aq) * i / n, ar + (br - ar) * i / n) for i in range(n + 1)]


def hex_range(center, radius):
    cq, cr = center
    out = []
    for dq in range(-radius, radius + 1):
        for dr in range(max(-radius, -dq - radius), min(radius, -dq + radius) + 1):
            out.append((cq + dq, cr + dr))
    return out


def hex_ring(center, radius):
    if radius == 0:
        return [center]
    # Start at a corner, then walk the six sides in direction order.
    dq, dr = DIRECTIONS[4]
    q, r = center[0] + radius * dq, center[1] + radius * dr
    out = []
    for dq, dr in DIRECTIONS:
        for _ in range(radius):
            out.append((q, r))
            q, r = q + dq, r + dr
    return out


# ---------------------------------------------------------------------------
# Scales: small hexes nested in big ones
# ---------------------------------------------------------------------------
# A Scale's hexes are `across` times smaller than the hexes of the Scale above, on a
# grid with the same orientation and the same centre: small hex (q, r) sits where big
# hex (q / across, r / across) would. Hexes don't nest exactly, so each small hex
# belongs to the big hex its centre falls in. A centre exactly on a border is pushed
# a hair (OWN_NUDGE) one fixed way, so every big hex owns the same pattern of
# across x across small hexes and the patterns tile the map without gaps.
OWN_NUDGE = (1e-6, 2e-6)
MAX_ACROSS = 25
_PATCHES = {}


def owner_hex(h, across):
    """The big hex (one Scale up) that small hex h belongs to."""
    return hex_round(h[0] / across + OWN_NUDGE[0], h[1] / across + OWN_NUDGE[1])


def patch_offsets(across):
    """The small hexes big hex (0, 0) owns, as offsets from its centre hex
    (0, 0). There are always across * across of them."""
    got = _PATCHES.get(across)
    if got is None:
        got = _PATCHES[across] = tuple(h for h in hex_range((0, 0), across)
                                       if owner_hex(h, across) == (0, 0))
    return got


def patch_hexes(big, across):
    """The small hexes big hex `big` owns. Its centre small hex is across * big."""
    bq, br = big[0] * across, big[1] * across
    return [(bq + q, br + r) for q, r in patch_offsets(across)]


# ---------------------------------------------------------------------------
# Scales: the "shared rows" fit (7.21)
# ---------------------------------------------------------------------------
# A big hex is the hexagon of small hexes within R steps of its centre hex, where
# across = 2R + 1. Neighbouring big hexes share their edge rows: a small hex on an
# edge belongs to two big hexes, one at a corner to three. The big Scale is turned 30
# degrees (flat-top big hexes over pointy-top small ones, and the other way round).
# Its corners sit on the centres of the corner small hexes, so its hexes are SQRT3 * R
# small hexes in size, and the big centres lie, in small axial coordinates, on the
# lattice spanned by (2R, -R) and (R, R). With the same origin for both Scales, big hex
# (q, r) in the big Scale's own axial coordinates has its centre at small hex:
#   small hexes pointy-top (big flat-top): (R (q - r), R (q + 2 r))
#   small hexes flat-top (big pointy-top): (R (2 q + r), R (r - q))
# (found by putting both through hex_to_pixel), so a small hex is at fractional big
# coordinates ((2 hq + hr) / 3R, (hr - hq) / 3R) or ((hq - hr) / 3R, (hq + 2 hr) / 3R).

def shared_radius(across):
    """R of a shared-rows Scale: its big hexes reach R small hexes from the centre."""
    return max(1, (across - 1) // 2)


def shared_centre(big, radius, small_pointy):
    """The small hex at the centre of big hex `big` (in the big Scale's coordinates)."""
    q, r = big
    if small_pointy:
        return radius * (q - r), radius * (q + 2 * r)
    return radius * (2 * q + r), radius * (r - q)


def shared_big_frac(h, radius, small_pointy):
    """Where small hex h's centre lies in the big Scale's (fractional) coordinates."""
    hq, hr = h
    n = 3.0 * radius
    if small_pointy:
        return (2 * hq + hr) / n, (hr - hq) / n
    return (hq - hr) / n, (hq + 2 * hr) / n


def shared_owners(h, radius, small_pointy):
    """The big hexes small hex h belongs to: the one its centre falls in first (on a
    border nudged one fixed way, as owner_hex does, so each small hex has one "first"
    big hex and those tile the map), then any neighbour of it within R steps."""
    fq, fr = shared_big_frac(h, radius, small_pointy)
    first = hex_round(fq + OWN_NUDGE[0], fr + OWN_NUDGE[1])
    out = [first]
    for n in hex_neighbors(first):
        if hex_distance(shared_centre(n, radius, small_pointy), h) <= radius:
            out.append(n)
    return tuple(out)


def shared_patch(big, radius, small_pointy):
    """The small hexes of big hex `big`: 3R(R + 1) + 1 of them, the 6R on its edge
    shared with the big hexes around."""
    return hex_range(shared_centre(big, radius, small_pointy), radius)


def _polygon_area(pts):
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1]
               for i in range(len(pts))) / 2.0


def clip_convex(poly, clip):
    """The part of convex polygon `poly` inside convex polygon `clip` (Sutherland and
    Hodgman's method). Points are (x, y); either winding works."""
    sign = 1.0 if _polygon_area(clip) > 0 else -1.0
    eps = 1e-9

    def inside(a, b, p):
        return sign * ((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) >= -eps

    def cross(a, b, p, q):
        # Where segment p-q meets the line through a and b.
        dx, dy = b[0] - a[0], b[1] - a[1]
        sp = dx * (p[1] - a[1]) - dy * (p[0] - a[0])
        sq = dx * (q[1] - a[1]) - dy * (q[0] - a[0])
        t = sp / (sp - sq) if sp != sq else 0.0
        return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t

    out = list(poly)
    for i in range(len(clip)):
        a, b = clip[i - 1], clip[i]
        pts, out = out, []
        for j in range(len(pts)):
            p, q = pts[j - 1], pts[j]
            if inside(a, b, q):
                if not inside(a, b, p):
                    out.append(cross(a, b, p, q))
                out.append(q)
            elif inside(a, b, p):
                out.append(cross(a, b, p, q))
        if not out:
            break
    return out


_WEDGES = {}


def wedge_shapes(offsets, radius, pointy):
    """The pieces of a shared hex, one per big hex it belongs to (7.21). `offsets` are
    the big hexes' centres from the hex's own, in pixels at hex size 1; the big hexes
    are SQRT3 * radius in size and turned 30 degrees. Returns a polygon [(x, y)] per
    big hex, about the hex's centre at size 1 (the big borders run through it, so
    shrinking a piece toward the centre keeps them in place)."""
    key = (tuple((round(x, 6), round(y, 6)) for x, y in offsets), radius, pointy)
    got = _WEDGES.get(key)
    if got is None:
        small = corner_offsets(1.0, pointy)
        big = corner_offsets(SQRT3 * radius, not pointy)
        got = _WEDGES[key] = [clip_convex(small, [(ox + dx, oy + dy) for dx, dy in big])
                              for ox, oy in offsets]
    return got


def axial_to_offset(q, r, pointy):
    if pointy:  # "odd-r": odd rows are shoved right
        return q + (r - (r & 1)) // 2, r
    return q, r + (q - (q & 1)) // 2  # "odd-q": odd columns are shoved down


def offset_to_axial(col, row, pointy):
    if pointy:
        return col - (row - (row & 1)) // 2, row
    return col, row - (col - (col & 1)) // 2


def convert_orientation(h, old_pointy, new_pointy):
    """Map a hex to the hex at the same offset column/row in the other orientation."""
    return offset_to_axial(*axial_to_offset(h[0], h[1], old_pointy), new_pointy)


def hex_to_pixel(q, r, size, pointy):
    if pointy:
        return size * SQRT3 * (q + r / 2.0), size * 1.5 * r
    return size * 1.5 * q, size * SQRT3 * (r + q / 2.0)


def pixel_to_hex(x, y, size, pointy):
    if pointy:
        fq = (SQRT3 / 3.0 * x - y / 3.0) / size
        fr = (2.0 / 3.0 * y) / size
    else:
        fq = (2.0 / 3.0 * x) / size
        fr = (-x / 3.0 + SQRT3 / 3.0 * y) / size
    return hex_round(fq, fr)


def corner_offsets(size, pointy):
    start = 30 if pointy else 0
    pts = []
    for i in range(6):
        a = math.radians(60 * i - start)
        pts.append((size * math.cos(a), size * math.sin(a)))
    return pts


def build_grid(shape, pointy, width, height, radius, origin=(0, 0), cells=()):
    """Return the list of axial coordinates that make up a grid of the given shape.
    A rectangle starts at offset column and row `origin` (moved when it grows left or
    up, so no hex changes its axial coordinates); a free-form grid is `cells`."""
    if shape == "Rectangle":
        c0, r0 = origin
        return [offset_to_axial(col, row, pointy) for row in range(r0, r0 + height)
                for col in range(c0, c0 + width)]
    if shape == FREEFORM:
        return sorted(cells, key=lambda h: (h[1], h[0]))
    if shape == "Hexagon":
        return hex_range((0, 0), radius)
    if shape == "Parallelogram":
        return [(q, r) for r in range(height) for q in range(width)]
    if shape == "Triangle":
        n = max(1, radius)
        return [(q, r) for q in range(n) for r in range(n - q)]
    return []


def grid_bounds(cells, size, pointy):
    """Pixel bounding box (x0, y0, x1, y1) of the given hexes, relative to hex (0, 0)."""
    xs, ys = [], []
    for q, r in cells:
        x, y = hex_to_pixel(q, r, size, pointy)
        xs.append(x)
        ys.append(y)
    if not xs:
        return 0.0, 0.0, 0.0, 0.0
    hw, hh = ((SQRT3 / 2) * size, size) if pointy else (size, (SQRT3 / 2) * size)
    return min(xs) - hw, min(ys) - hh, max(xs) + hw, max(ys) + hh


def offset_bounds(cells, pointy):
    """(columns, rows) of the offset-coordinate box around some hexes."""
    if not cells:
        return 0, 0
    cols, rows = zip(*(axial_to_offset(q, r, pointy) for q, r in cells))
    return max(cols) - min(cols) + 1, max(rows) - min(rows) + 1


def edge_distance(h, cells):
    """1 for a hex on the edge of `cells` (it has a neighbor outside), 2 for the next
    ring in, and so on up to EXPAND_REACH + 1 (meaning "farther in")."""
    ring = [h]
    seen = {h}
    for d in range(1, EXPAND_REACH + 1):
        nxt = []
        for x in ring:
            for n in hex_neighbors(x):
                if n not in cells:
                    return d
                if n not in seen:
                    seen.add(n)
                    nxt.append(n)
        ring = nxt
    return EXPAND_REACH + 1


def expand_rectangle(origin, columns, rows, pointy, h, limit):
    """Grow a rectangle by EXPAND_ROWS on each side `h` is near. Returns
    ((origin, columns, rows), capped): capped is True when the limit stopped a side
    from growing as far as it should."""
    col, row = axial_to_offset(h[0], h[1], pointy)
    c0, r0 = origin
    capped = False

    def grow(lo, size, pos):
        nonlocal capped
        add_lo = EXPAND_ROWS if pos - lo < EXPAND_REACH else 0
        add_hi = EXPAND_ROWS if lo + size - 1 - pos < EXPAND_REACH else 0
        room = max(0, limit - size)
        if add_lo + add_hi > room:
            capped = True
            add_lo = min(add_lo, room)
            add_hi = min(add_hi, room - add_lo)
        return lo - add_lo, size + add_lo + add_hi

    c0, columns = grow(c0, columns, col)
    r0, rows = grow(r0, rows, row)
    return ((c0, r0), columns, rows), capped


def expand_rectangle_to(origin, columns, rows, pointy, hexes, limit):
    """Grow a rectangle (its origin moves, so no hex changes coordinates) to hold
    `hexes`, as far as limit x limit allows. Returns ((origin, columns, rows),
    capped)."""
    cols, rws = zip(*(axial_to_offset(q, r, pointy) for q, r in hexes))
    capped = False

    def grow(lo, size, want_lo, want_hi):
        nonlocal capped
        add_lo, add_hi = max(0, lo - want_lo), max(0, want_hi - (lo + size - 1))
        room = max(0, limit - size)
        if add_lo + add_hi > room:
            capped = True
            share = min(add_lo, room - min(add_hi, room // 2))
            add_hi = min(add_hi, room - share)
            add_lo = share
        return lo - add_lo, size + add_lo + add_hi

    c0, columns = grow(origin[0], columns, min(cols), max(cols))
    r0, rows = grow(origin[1], rows, min(rws), max(rws))
    return ((c0, r0), columns, rows), capped


def expand_freeform(cells, pointy, h, limit):
    """Grow a set of hexes around `h` when it is near the edge: every hex within
    reach that brings the edge EXPAND_ROWS further out on that side. Hexes that would
    take the bounding box past limit x limit are left out. Returns (added, capped)."""
    d = edge_distance(h, cells)
    if d > EXPAND_REACH:
        return [], False
    return add_within_limit(cells, pointy, hex_range(h, d - 1 + EXPAND_ROWS), h, limit)


def add_within_limit(cells, pointy, candidates, near, limit):
    """The candidates not in `cells` that can join them, nearest to `near` first, while
    the bounding box stays within limit x limit. Returns (added, capped)."""
    candidates = sorted((x for x in set(candidates) if x not in cells),
                        key=lambda x: (hex_distance(x, near), x[1], x[0]))
    cols, rows = zip(*(axial_to_offset(q, r, pointy) for q, r in cells))
    c0, c1, r0, r1 = min(cols), max(cols), min(rows), max(rows)
    added, capped = [], False
    # Nearest first, so a capped growth still fills in next to the stroke.
    for x in candidates:
        c, r = axial_to_offset(x[0], x[1], pointy)
        nc0, nc1, nr0, nr1 = min(c0, c), max(c1, c), min(r0, r), max(r1, r)
        if nc1 - nc0 + 1 > limit or nr1 - nr0 + 1 > limit:
            capped = True
            continue
        c0, c1, r0, r1 = nc0, nc1, nr0, nr1
        added.append(x)
    return added, capped
