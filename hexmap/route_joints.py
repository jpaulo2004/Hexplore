"""Route joints (11.03): where routes meet they are drawn as one line, or as a stream
joining a river, instead of each on its own with round caps sticking out. Drawing only:
the routes stay as they are in the map. No tkinter here.

A joint is where a route's end lands on a point of another route of the same Level and
Scale: corners for routes between hexes, hex centers for routes through hexes (the two
kinds never share a point). At a point where route ends land:
- one end and nothing else: a free end, the only kind with a round cap;
- ends on the middle of other routes: each is a confluence: its last stretch bends to
  run along the other route (of its two directions, the one that turns least), ends on
  that route's center line, and is drawn under it;
- two ends: end to end, one line through the point;
- three or more (a fork): the two that continue most nearly straight are one line, the
  others join it as confluences.

Routes joined end to end that share a shape (curved or straight) form a chain, shaped as
one line, so a curve passes through the joint with no kink. Consecutive routes of one
style are one stroke; where the styles differ the line is cut at the joint with flat
ends, the wider drawn on top, and solid and wavy lines blend their width and color over
about half a hex edge (dashed ones keep their dashes, so they only join their curve). Two
ends of different shapes meet at the point, each drawn to it with a flat end.

`topology` finds the joints of one Level's routes (it depends only on their points and
styles, so the document keeps it until they change); `geometry` turns it into strokes at
a hex size. The map, Showcase and exports all draw those strokes.
"""

import math

from .path_draw import MISSING_STYLE, chaikin, dash, widths, world_points
from .paths import CURVED, WAVY

FREE, CONF, MEET = "free", "conf", "meet"
BLEND_PARTS = 6         # pieces a blend is drawn in
BLEND_SHARE = 0.25      # of the hex size, on each side of the joint: half an edge in all
BEND_SHARE = 0.35       # of the hex size: a confluence's bend along its target
WAVE_AMP, WAVE_LENGTH = 0.08, 0.9   # path_draw.shaped's wave, in hex sizes


class Stroke:
    """One line to draw: points in map pixels, width in pixels, color, dash pattern (or
    None), and whether each end is round (a free end) or flat (a joint). A dashed
    stroke's dashes are always round, as before. A band (`band`) is a filled polygon
    instead: a piece of the tapering ribbon that blends two styles."""

    __slots__ = ("pts", "width", "color", "dash", "round0", "round1", "band")

    def __init__(self, pts, width, color, dash_pattern, round0, round1, band=False):
        self.pts, self.width, self.color, self.dash = pts, width, color, dash_pattern
        self.round0, self.round1, self.band = round0, round1, band

    def __repr__(self):
        return f"Stroke({self.color}, {self.width:.1f}, {len(self.pts)} points)"


class Unit:
    """A chain of routes joined end to end, or a lone route: its members as (path id,
    reversed), whether it closes on itself, and how each of its two ends joins: (FREE,),
    (MEET,) or (CONF, target path id, (dx, dy)): the direction along the target the
    end turns into."""

    __slots__ = ("members", "closed", "joins", "rank")

    def __init__(self, members, closed, joins, rank):
        self.members, self.closed, self.joins, self.rank = members, closed, joins, rank


class Topology:
    """The joints of one Level's routes: its units in drawing order, which unit each
    route is in, and each route's points in map pixels at hex size 1 (`px`: points at
    another size are these times the size)."""

    def __init__(self, units, px):
        self.units, self.px = units, px
        self.unit_of = {pid: i for i, u in enumerate(units) for pid, _rev in u.members}


def _unit(v):
    length = math.hypot(v[0], v[1])
    return (v[0] / length, v[1] / length) if length else (0.0, 0.0)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def topology(paths, style_of, pointy, px_cache=None, split_hidden=False):
    """Find the joints of these routes (one Level and Scale, in drawing order: oldest
    first). `style_of(path)` gives a route's PathStyle. `px_cache` ({path id: (points,
    pointy, map points)}), kept by the caller, saves working out the points of routes
    that didn't change."""
    paths = [p for p in paths if len(p.points) >= 2]
    rank = {p.id: i for i, p in enumerate(paths)}
    px = {}
    cache = px_cache if px_cache is not None else {}
    for p in paths:
        key = (tuple(p.points), pointy)
        got = cache.get(p.id)
        if got is None or got[0] != key:
            got = cache[p.id] = (key, world_points(p, 1.0, pointy))
        px[p.id] = got[1]
    for pid in [pid for pid in cache if pid not in px]:
        del cache[pid]
    width = {p.id: style_of(p).width for p in paths}
    shape = {p.id: style_of(p).shape for p in paths}
    hidden = {p.id: bool(getattr(p, "hidden", False)) for p in paths}

    def arriving(end):
        """The direction a route travels as it reaches its end (pid, 0 or 1)."""
        pid, which = end
        pts = px[pid]
        a, b = (pts[1], pts[0]) if which == 0 else (pts[-2], pts[-1])
        return _unit((b[0] - a[0], b[1] - a[1]))

    ends, middles = {}, {}
    for p in paths:
        ends.setdefault(p.points[0], []).append((p.id, 0))
        ends.setdefault(p.points[-1], []).append((p.id, 1))
        for i, q in enumerate(p.points[1:-1], 1):
            middles.setdefault(q, []).append((p.id, i))
    link, join, below = {}, {}, []

    def best_turn(end, candidates):
        """Of (target pid, direction away from the point) candidates, the one the end
        turns into least (the wider route on a tie)."""
        come = arriving(end)
        return max(candidates, key=lambda c: (round(_dot(come, c[1]), 6), width[c[0]]))

    def pair(a, b):
        if shape[a[0]] == shape[b[0]] and (not split_hidden or hidden[a[0]] == hidden[b[0]]):
            link[a], link[b] = b, a
        else:
            join[a] = join[b] = (MEET,)
            if width[a[0]] != width[b[0]]:
                lo, hi = sorted((a[0], b[0]), key=width.get)
                below.append((lo, hi))

    for point, here in ends.items():
        mids = [(pid, i) for pid, i in middles.get(point, ())
                if not any(pid == e[0] for e in here)]
        if mids:
            # Ends on other routes' middles: confluences.
            options = []
            for pid, i in mids:
                pts = px[pid]
                for j in (i + 1, i - 1):
                    options.append((pid, _unit((pts[j][0] - pts[i][0], pts[j][1] - pts[i][1]))))
            for end in here:
                target, d = best_turn(end, options)
                join[end] = (CONF, target, d)
                below.append((end[0], target))
            continue
        if len(here) == 1:
            continue   # a free end
        if len(here) == 2:
            pair(*here)
            continue
        # A fork: the straightest pair is one line, the others join it.
        # (At a hex corner the three directions are 120 degrees apart, so pairs often
        # tie: then the wider pair, then the oldest, continues.)
        a, b = max(((x, y) for i, x in enumerate(here) for y in here[i + 1:]),
                   key=lambda xy: (round(_dot(arriving(xy[0]),
                                              tuple(-v for v in arriving(xy[1]))), 6),
                                   width[xy[0][0]] + width[xy[1][0]],
                                   -rank[xy[0][0]] - rank[xy[1][0]]))
        pair(a, b)
        options = [(a[0], tuple(-v for v in arriving(a))),
                   (b[0], tuple(-v for v in arriving(b)))]
        for end in here:
            if end not in (a, b):
                target, d = best_turn(end, options)
                join[end] = (CONF, target, d)
                below.append((end[0], target))

    # Chains: follow the end-to-end links.
    units, used = [], set()
    for p in paths:
        if p.id in used:
            continue
        # Walk back to the chain's first member (or round a closed one).
        cur, enter, seen, closed = p.id, 0, {p.id}, False
        while True:
            other = link.get((cur, enter))
            if other is None:
                break
            if other[0] in seen:
                closed = True
                cur, enter = p.id, 0
                break
            seen.add(other[0])
            cur, enter = other[0], 1 - other[1]
        first = (cur, enter)
        members, m, e = [], cur, enter
        while True:
            members.append((m, e == 1))
            used.add(m)
            other = link.get((m, 1 - e))
            if other is None or other == first or other[0] in used:
                break
            m, e = other
        last = (members[-1][0], 0 if members[-1][1] else 1)
        joins = ([(FREE,), (FREE,)] if closed
                 else [join.get(first, (FREE,)), join.get(last, (FREE,))])
        units.append(Unit(members, closed, joins, min(rank[pid] for pid, _ in members)))
    units.sort(key=lambda u: u.rank)
    # Drawing order: oldest first, but a joining route goes under the one it joins and
    # the narrower of two that meet goes under the wider: each such unit takes a place
    # just before the unit it must be under (a few passes settle chains of them; a loop
    # of them just stops there).
    unit_of = {pid: i for i, u in enumerate(units) for pid, _ in u.members}
    place = [float(i) for i in range(len(units))]
    pairs = [(unit_of[lo], unit_of[hi]) for lo, hi in below
             if lo in unit_of and hi in unit_of and unit_of[lo] != unit_of[hi]]
    for _ in range(3):
        moved = False
        for lo, hi in pairs:
            if place[lo] > place[hi]:
                place[lo] = place[hi] - 0.001
                moved = True
        if not moved:
            break
    order = sorted(range(len(units)), key=lambda i: place[i])
    return Topology([units[i] for i in order], px)


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def _lengths(pts):
    out, s = [0.0], 0.0
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        s += math.hypot(bx - ax, by - ay)
        out.append(s)
    return out


def _cut(pts, s_of, s0, s1):
    """The part of a polyline between arc lengths s0 and s1 (s_of: each point's arc
    length), with points put in at the exact ends."""
    def at(s):
        for i in range(1, len(pts)):
            if s_of[i] >= s:
                a, b = s_of[i - 1], s_of[i]
                t = 0.0 if b == a else (s - a) / (b - a)
                return i, (pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * t,
                           pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * t)
        return len(pts), pts[-1]
    i0, p0 = at(s0)
    i1, p1 = at(s1)
    return [p0] + [pts[i] for i in range(i0, i1) if s0 < s_of[i] < s1] + [p1]


def _chaikin_closed(pts, rounds=2):
    """Chaikin's rounding of a closed polyline (first point == last)."""
    ring = pts[:-1]
    for _ in range(rounds):
        out = []
        for i, (ax, ay) in enumerate(ring):
            bx, by = ring[(i + 1) % len(ring)]
            out.append((0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by))
            out.append((0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by))
        ring = out
    return ring + [ring[0]]


def _wave(pts, amp, wavelength, taper0, taper1):
    """path_draw.wavy's wave, also giving each point's arc length along `pts`, and
    fading to nothing over half a wave at a joint end (taper0, taper1) so the line meets
    the next one on its center line."""
    total = _lengths(pts)[-1]
    fade = min(wavelength / 2.0, total / 2.0)
    step = wavelength / 8.0
    out, s_out, s = [], [], 0.0
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        if length == 0:
            continue
        nx, ny = -dy / length, dx / length
        n = max(1, int(length / step))
        for i in range(n):
            t = i / n
            here = s + t * length
            k = 1.0
            if taper0 and fade > 0:
                k = min(k, here / fade)
            if taper1 and fade > 0:
                k = min(k, (total - here) / fade)
            off = amp * k * math.sin(2 * math.pi * here / wavelength)
            out.append((ax + dx * t + nx * off, ay + dy * t + ny * off))
            s_out.append(here)
        s += length
    out.append(pts[-1])
    s_out.append(total)
    return out, s_out


def _nearest(pts, q):
    """(index of the segment, point, unit tangent) on a polyline nearest to q: on the
    segments beside its nearest point (the lines are finely divided, so that is it)."""
    qx, qy = q
    k = min(range(len(pts)), key=lambda i: (pts[i][0] - qx) ** 2 + (pts[i][1] - qy) ** 2)
    best = None
    for i in range(max(0, k - 1), min(len(pts) - 1, k + 1)):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((q[0] - ax) * dx + (q[1] - ay) * dy) / l2))
        p = (ax + dx * t, ay + dy * t)
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        if best is None or d < best[0]:
            best = (d, i, p, _unit((dx, dy)))
    return best[1], best[2], best[3]


def _mix(a, b, t):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


class UnitDraw:
    """A unit's strokes at a hex size (borders, then fills narrowest first, then
    blends), its box in map pixels, and each member route's drawn line (for the
    outline of the route under the pointer)."""

    __slots__ = ("strokes", "box", "shapes")

    def __init__(self, strokes, box, shapes):
        self.strokes, self.box, self.shapes = strokes, box, shapes


def _ribbon(path, wa, wb, ca, cb, parts):
    """A band along `path` whose width goes from wa to wb, in `parts` polygons whose
    colors go from ca to cb: the blend between two styles (11.03). Polygons share their
    edges, so there are no seams; their ends are square to the path, as the flat ends
    of the lines they join."""
    s_path = _lengths(path)
    total = s_path[-1]
    if total <= 0:
        return []
    steps = parts * 4
    pts = [path[0]] + [_cut(path, s_path, 0.0, total * k / steps)[-1]
                       for k in range(1, steps)] + [path[-1]]
    left, right = [], []
    for k, (x, y) in enumerate(pts):
        a, b = pts[max(0, k - 1)], pts[min(steps, k + 1)]
        nx, ny = _unit((-(b[1] - a[1]), b[0] - a[0]))
        hw = (wa + (wb - wa) * k / steps) / 2.0
        left.append((x + nx * hw, y + ny * hw))
        right.append((x - nx * hw, y - ny * hw))
    out = []
    for i in range(parts):
        sl = slice(4 * i, 4 * i + 5)
        poly = left[sl] + right[sl][::-1]
        out.append(Stroke(poly, 0.0, _mix(ca, cb, (i + 0.5) / parts), None, False, False,
                          band=True))
    return out


def geometry(topo, paths, style_of, size, pointy, cache=None):
    """Every unit's strokes at this hex size, in drawing order. `paths` maps path ids to
    routes. `cache` ({key: UnitDraw}, kept by the caller for one size) gives back the
    strokes of units whose routes, styles and joints haven't changed; it is left
    holding just the units of this call."""
    def pts_of(pid, rev):
        pts = [(x * size, y * size) for x, y in topo.px[pid]]
        return pts[::-1] if rev else pts

    def look(pid):
        st = style_of(paths[pid])
        return (st.width, st.color, st.line, st.shape, st.border, st.border_color)

    def key_of(unit):
        return (size, pointy, unit.closed,
                tuple((pid, rev, id(topo.px[pid]), look(pid)) for pid, rev in unit.members),
                tuple(j[:2] for j in unit.joins))
    old = cache if cache is not None else {}
    new = {}

    def draw(unit, extra=()):
        key = key_of(unit) + tuple(extra)
        got = old.get(key)
        if got is None:
            got = _draw_unit(unit, *polyline(unit) if not extra else bent(unit),
                             style_of, paths, size)
        new[key] = got
        return got

    def polyline(unit):
        """The unit's points joined, and the index of each joint between members."""
        line, bounds = [], []
        for k, (pid, rev) in enumerate(unit.members):
            pts = pts_of(pid, rev)
            if k:
                bounds.append(len(line) - 1)
                pts = pts[1:]
            line.extend(pts)
        return line, bounds

    # Pass 1: every unit drawn as if nothing joined it, so confluences can find the
    # line of the route they join, waves and all. Pass 2: the units with a confluence
    # end drawn again, bent onto that line.
    first = [draw(u) for u in topo.units]
    drawn_line = {pid: shape for d in first for pid, shape in d.shapes.items()}

    def bent(unit):
        """The unit's joined points, its confluence ends bent onto their targets."""
        line, bounds = polyline(unit)
        for side in (1, 0):
            j = unit.joins[side]
            if j[0] != CONF or j[1] not in drawn_line:
                continue
            if side == 0:
                line.reverse()
                bounds = [len(line) - 1 - b for b in reversed(bounds)]
            _i, p, t = _nearest(drawn_line[j[1]], line[-1])
            prev, end = line[-2], line[-1]
            come = _unit((end[0] - prev[0], end[1] - prev[1]))
            # The bend: where the joiner's own line meets the target's direction at p,
            # so it keeps its heading and turns into the target's direction at the end,
            # like a stream running into a river.
            cross = come[0] * t[1] - come[1] * t[0]
            bend = None
            if abs(cross) > 0.05:
                # prev + come * a == p + t * b
                a = ((p[0] - prev[0]) * t[1] - (p[1] - prev[1]) * t[0]) / cross
                c = (prev[0] + come[0] * a, prev[1] + come[1] * a)
                if 0 < a and math.hypot(c[0] - p[0], c[1] - p[1]) < 1.5 * size:
                    bend = c
            if bend is None:
                # Already running along it (or meeting it far off): bend over a short
                # stretch along whichever direction turns least.
                k = min(BEND_SHARE * size, 0.6 * math.hypot(end[0] - prev[0],
                                                            end[1] - prev[1]))

                def turn(d):
                    c = (p[0] - d[0] * k, p[1] - d[1] * k)
                    return (round(_dot(_unit((c[0] - prev[0], c[1] - prev[1])), d), 6),
                            _dot(d, j[2]))
                d = max((t, (-t[0], -t[1])), key=turn)
                bend = (p[0] - d[0] * k, p[1] - d[1] * k)
            line[-1:] = [bend, p]
            if side == 0:
                line.reverse()
                bounds = [len(line) - 1 - b for b in reversed(bounds)]
        return line, bounds

    out = []
    for unit, done in zip(topo.units, first):
        targets = [j[1] for j in unit.joins if j[0] == CONF and j[1] in drawn_line]
        # A bent unit is kept while the lines it bends onto are the same objects.
        out.append(draw(unit, [id(drawn_line[t]) for t in targets]) if targets else done)
    if cache is not None:
        cache.clear()
        cache.update(new)
    return out


def _draw_unit(unit, line, bounds, style_of, paths, size):
    """A unit's UnitDraw from its joined points (`bounds`: the joints' indices)."""
    curved = style_of(paths[unit.members[0][0]]).shape == CURVED
    if curved:
        shaped = _chaikin_closed(line) if unit.closed else chaikin(line)
    else:
        shaped = list(line)
    # Where each joint falls on the shaped line.
    cuts, start = [], 0
    for b in bounds:
        q = line[b]
        j = min(range(start, len(shaped)),
                key=lambda i: (shaped[i][0] - q[0]) ** 2 + (shaped[i][1] - q[1]) ** 2)
        cuts.append(j)
        start = j
    edges = [0] + cuts + [len(shaped) - 1]
    # Pieces: runs of members of one style, drawn as one stroke each.
    pieces = []   # [style, member pids, first index, last index, member edges]
    for k, (pid, _rev) in enumerate(unit.members):
        st = style_of(paths[pid])
        if pieces and pieces[-1][0] is st:
            pieces[-1][1].append(pid)
            pieces[-1][3] = edges[k + 1]
            pieces[-1][4].append(edges[k + 1])
        else:
            pieces.append([st, [pid], edges[k], edges[k + 1], [edges[k], edges[k + 1]]])
    drawn, shapes = [], {}
    for n, (st, pids, i0, i1, medges) in enumerate(pieces):
        base_pts = shaped[i0:i1 + 1]
        if len(base_pts) < 2:
            base_pts = [shaped[i0], shaped[min(i1 + 1, len(shaped) - 1)]]
        s_base = _lengths(base_pts)
        free0 = n == 0 and not unit.closed and unit.joins[0][0] == FREE
        free1 = (n == len(pieces) - 1 and not unit.closed and unit.joins[1][0] == FREE)
        if st.line == WAVY:
            # The wave fades out at a joint, so the line meets the next on its center.
            pts, s_pts = _wave(base_pts, max(1.0, size * WAVE_AMP), size * WAVE_LENGTH,
                               not (free0 or (n == 0 and unit.closed)), not free1)
        else:
            pts, s_pts = base_pts, s_base
        drawn.append((st, pts, s_pts, free0, free1))
        # Each member's part of the drawn line, by arc length along the base.
        marks = [s_base[min(i - i0, len(s_base) - 1)] for i in medges]
        for pid, s0, s1 in zip(pids, marks, marks[1:]):
            shapes[pid] = _cut(pts, s_pts, s0, s1) if len(pids) > 1 else pts
    borders, fills, blends = [], [], []
    trims = [[0.0, None] for _ in drawn]   # where each fill starts and ends (arc length)
    for n in range(len(drawn) - 1):
        sa, pa, spa, _f0, _f1 = drawn[n]
        sb, pb, spb, _g0, _g1 = drawn[n + 1]
        wa, wb = widths(sa, size)[0], widths(sb, size)[0]
        if dash(sa, wa) or dash(sb, wb) or (wa, sa.color) == (wb, sb.color):
            continue   # dashes keep their dashes; the same look needs no blend
        la = min(BLEND_SHARE * size, 0.45 * spa[-1])
        lb = min(BLEND_SHARE * size, 0.45 * spb[-1])
        trims[n][1] = spa[-1] - la
        trims[n + 1][0] = lb
        path = _cut(pa, spa, spa[-1] - la, spa[-1]) + _cut(pb, spb, 0.0, lb)[1:]
        blends.extend(_ribbon(path, wa, wb, sa.color, sb.color, BLEND_PARTS))
    for n, (st, pts, s_pts, free0, free1) in enumerate(drawn):
        w, border = widths(st, size)
        pattern = dash(st, w)
        if border:
            borders.append(Stroke(pts, border, st.border_color, pattern, free0, free1))
        s0, s1 = trims[n]
        fill = pts if (s0 == 0.0 and s1 is None) else _cut(pts, s_pts, s0,
                                                           s_pts[-1] if s1 is None else s1)
        fills.append(Stroke(fill, w, st.color, pattern, free0, free1))
    if unit.closed and len(drawn) == 1:
        # A closed ring: overlap its start a little so its flat ends leave no notch.
        for st in borders + fills:
            if len(st.pts) > 2:
                st.pts = st.pts + [st.pts[1]]
    fills.sort(key=lambda st: st.width)   # the wider on top
    strokes = borders + fills + blends
    xs = [x for st in strokes for x, _ in st.pts]
    ys = [y for st in strokes for _, y in st.pts]
    pad = max((st.width for st in strokes), default=0) / 2.0
    box = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad) if xs else None
    return UnitDraw(strokes, box, shapes)


def style_lookup(doc):
    """A route's style (the missing style's look when it is gone)."""
    return lambda p: doc.path_style(p.style) or MISSING_STYLE
