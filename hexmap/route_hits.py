"""The Route Tool's geometry (9.13, 10.08, 10.09), without tkinter: where the pointer
snaps (a hex, or its nearest corner), the steps of a fast drag, a route's end at a point,
and which route (or which steps of routes) the pointer is on, within the click zone.
Moved from legacy_ui/path_tool.py in 13.04, so the engine (door_tools) hit-tests and draws for
the new screen with the old screen's own code.

`view` is the old screen's MapView, or anything with the same few attributes: `size`
(the hex size in pixels), `px(n)` (n pixels at 100% display scale), `app.doc`,
`renderer.path_screen(route)` (its points in the view's pixels) and `view.hex_at(x, y)`
and `view.center(hex)`.

The click zone (10.08): a route is under the pointer within a quarter of a hex of its
line's edge, never less than 10 px at 100% display scale; where zones overlap the
nearer line wins. Only the routes touching hexes near the pointer are looked at."""

import math

from .hexmath import hex_line, hex_range
from .path_draw import MISSING_STYLE, near_segment, widths
from .paths import (BETWEEN, MAX_WIDTH, THROUGH, WAVY, corner_hexes, corner_neighbors,
                    hex_corners, segments)

KIND_NAMES = {BETWEEN: "Between hexes", THROUGH: "Through hexes"}
KIND_TIPS = {BETWEEN: "The next route runs along the hexes' edges, corner to corner, and "
                      "gives its tags to the hexes on both sides",
             THROUGH: "The next route runs through the hexes, center to center, and gives "
                      "its tags to the hexes it crosses"}
MAX_ROUTE = 60   # corners walked toward the pointer in one motion event, at most


def style_text(doc, st):
    """A style for the status bar and tooltips: its name, placement and tags."""
    tags = [doc.tags[t].name for t in st.tags if t in doc.tags]
    text = f"{st.name}  ({KIND_NAMES[st.placement].lower()}"
    text += ", built in)" if st.builtin else ")"
    return text + ("    tags: " + ", ".join(tags) if tags else "")


# ------------------------------------------------------------ snapping
def snap(view, x, y, kind):
    """The point a pointer at canvas (x, y) snaps to: the hex under it (Through), or the
    nearest of that hex's corners (Between). None off the map."""
    doc = view.app.doc
    h = view.view.hex_at(x, y)
    if kind == THROUGH:
        return h if h in doc.view_set else None
    best = None
    for c in hex_corners(h):
        if not any(n in doc.view_set for n in corner_hexes(c)):
            continue
        cx, cy = corner_point(view, c)
        d = (cx - x) ** 2 + (cy - y) ** 2
        if best is None or d < best[0]:
            best = (d, c)
    return best[1] if best else None


def corner_point(view, c):
    pts = [view.view.center(h) for h in corner_hexes(c)]
    return sum(p[0] for p in pts) / 3.0, sum(p[1] for p in pts) / 3.0


def point_xy(view, kind, p):
    return view.view.center(p) if kind == THROUGH else corner_point(view, p)


def route(view, kind, a, b):
    """The points from a to b one step at a time (not counting a), for a fast drag."""
    if kind == THROUGH:
        return [h for h in hex_line(a, b)[1:] if h in view.app.doc.view_set]
    doc = view.app.doc
    tx, ty = corner_point(view, b)
    out, cur = [], a
    for _ in range(MAX_ROUTE):
        if cur == b:
            break
        here = corner_point(view, cur)
        dist = math.hypot(here[0] - tx, here[1] - ty)
        options = [n for n in corner_neighbors(cur)
                   if any(x in doc.view_set for x in corner_hexes(n))]
        if not options:
            break
        nxt = min(options, key=lambda n: math.hypot(corner_point(view, n)[0] - tx,
                                                    corner_point(view, n)[1] - ty))
        nx, ny = corner_point(view, nxt)
        if math.hypot(nx - tx, ny - ty) >= dist:
            break
        out.append(nxt)
        cur = nxt
    return out


def end_at(doc, kind, point, skip=None):
    """(path id, 0 or -1) of the newest path of this kind on the sheet with an end at
    `point`, or None."""
    for p in reversed(doc.sheet_paths()):
        if p.kind != kind or p.id == skip:
            continue
        if p.points[-1] == point:
            return (p.id, -1)
        if p.points[0] == point:
            return (p.id, 0)
    return None


# ------------------------------------------------------------ the click zone (10.08)
def click_zone(view):
    """How far from a route's line (its edge) the pointer may be and still be on the
    route: a quarter of a hex (the hex size), never less than 10 px at 100% display
    scale."""
    return max(view.px(10), view.size * 0.25)


def route_reach(style, size):
    """Half the width a route's line takes on screen (its border included), plus the
    swing of a wavy one: where its edge is, from the middle of the line."""
    w, border = widths(style, size)
    half = max(w, border) / 2.0
    return half + (max(1.0, size * 0.08) if style.line == WAVY else 0.0)


def candidates(view, x, y, zone):
    """The sheet's routes that could be within `zone` of (x, y): the ones touching the
    hexes around the pointer (`Document.paths_touching`), not every route on the map."""
    size = view.size
    # The widest a line's edge can be from its middle, and how many hexes away (by steps)
    # a route touching them could still pass that near: hex centers n steps apart are at
    # least 1.5 n sizes apart, and a touched hex's center is within a size of its line.
    reach = zone + MAX_WIDTH * size * 0.8 + 2 + size * 0.08
    rings = int(math.ceil(reach / (1.5 * size) + 1.34))
    return view.app.doc.paths_touching(hex_range(view.view.hex_at(x, y), rings))


def routes_near(view, x, y, zone=None):
    """[(distance from the line's edge, route)] for the routes on the sheet whose click
    zone (x, y) is in, the nearest first; among equals (the pointer on both lines) the
    newest, drawn on top, first."""
    doc, renderer = view.app.doc, view.renderer
    zone = click_zone(view) if zone is None else zone
    out = []
    for rank, p in enumerate(candidates(view, x, y, zone)):
        st = doc.path_style(p.style) or MISSING_STYLE
        reach = route_reach(st, view.size)
        far = zone + reach   # segments whose box is farther than this can't count
        best = None
        pts = renderer.path_screen(p)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if (x < min(ax, bx) - far or x > max(ax, bx) + far
                    or y < min(ay, by) - far or y > max(ay, by) + far):
                continue
            d = near_segment(x, y, ax, ay, bx, by)
            if best is None or d < best:
                best = d
        if best is not None and best - reach <= zone:
            out.append((max(0.0, best - reach), -rank, p))
    out.sort(key=lambda t: (t[0], t[1]))
    return [(d, p) for d, _r, p in out]


def sections_near(view, x, y, zone=None):
    """The steps (frozensets of two points, as `paths.segments`) of the sheet's routes
    whose line is within the click zone of (x, y): what Erase's Alt+drag marks (10.09)."""
    doc, renderer = view.app.doc, view.renderer
    zone = click_zone(view) if zone is None else zone
    out = set()
    for p in candidates(view, x, y, zone):
        reach = route_reach(doc.path_style(p.style) or MISSING_STYLE, view.size)
        pts = renderer.path_screen(p)
        for step, (ax, ay), (bx, by) in zip(segments(p.kind, p.points), pts, pts[1:]):
            if near_segment(x, y, ax, ay, bx, by) - reach <= zone:
                out.add(step)
    return out


def route_at(view, x, y):
    """The route under the pointer (the nearer line where click zones overlap), or None."""
    hits = routes_near(view, x, y)
    return hits[0][1] if hits else None


def end_near(view, x, y):
    """(route, 0 or -1) when the pointer is on a route (its click zone) near one of its
    ends: within the zone of that end's point. Used to start extending it (10.08)."""
    zone = click_zone(view)
    for d, p in routes_near(view, x, y, zone):
        pts = view.renderer.path_screen(p)
        reach = zone + route_reach(view.app.doc.path_style(p.style) or MISSING_STYLE,
                                   view.size)
        ends = [(math.hypot(x - pts[i][0], y - pts[i][1]), i) for i in (-1, 0)]
        dist, i = min(ends)
        if dist <= reach:
            return p, i
    return None


