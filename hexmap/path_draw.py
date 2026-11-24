"""How a path is drawn (9.13), shared by the map, the strips, the style window and
exports. No tkinter here.

A path's points are hex centers (Through) or corners (Between). Its style decides the
line drawn through them: gently curved (the corners rounded off, Chaikin's way, the
ends kept) or straight; solid, dashed or wavy; its width a share of a hex's size, so it
scales with the zoom; and an optional border of its own color around it.
"""

import math

from .hexmath import hex_to_pixel
from .paths import CURVED, DASHED, THROUGH, WAVY, PathStyle, corner_xy

# How an unknown style's paths are drawn: thin, grey and dashed.
MISSING_STYLE = PathStyle("ps_missing", "a missing style", "#9aa0a6", 0.06, DASHED)


def world_points(path, size, pointy):
    """A path's points in map pixels (relative to hex (0, 0)) at this hex size."""
    def center(h):
        return hex_to_pixel(h[0], h[1], size, pointy)
    if path.kind == THROUGH:
        return [center(h) for h in path.points]
    return [corner_xy(c, center) for c in path.points]


def chaikin(pts, rounds=2):
    """Round the corners off a polyline, keeping its ends where they are."""
    for _ in range(rounds):
        if len(pts) < 3:
            return pts
        out, last = [pts[0]], len(pts) - 2
        for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
            if i > 0:
                out.append((0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by))
            if i < last:
                out.append((0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by))
        out.append(pts[-1])
        pts = out
    return pts


def wavy(pts, amp, wavelength):
    """The polyline as a wave of this amplitude and wavelength along it."""
    if len(pts) < 2 or wavelength <= 0:
        return pts
    step = wavelength / 8.0
    out, s = [], 0.0
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        if length == 0:
            continue
        nx, ny = -dy / length, dx / length
        n = max(1, int(length / step))
        for i in range(n):
            t = i / n
            off = amp * math.sin(2 * math.pi * (s + t * length) / wavelength)
            out.append((ax + dx * t + nx * off, ay + dy * t + ny * off))
        s += length
    out.append(pts[-1])
    return out


def shaped(pts, style, size):
    """The points the line is drawn through, after its shape and line."""
    if style.shape == CURVED:
        pts = chaikin(pts)
    if style.line == WAVY:
        pts = wavy(pts, max(1.0, size * 0.08), size * 0.9)
    return pts


def widths(style, size):
    """(line width, border width or 0) in pixels."""
    w = max(1.0, style.width * size)
    return w, (w + 2 * max(1.0, w * 0.3)) if style.border else 0.0


def dash(style, w):
    """The dash pattern (on, off) in pixels, or None for an unbroken line."""
    if style.line != DASHED:
        return None
    return max(2, int(round(w * 2.5))), max(2, int(round(w * 1.8)))


def dashes(pts, on, off):
    """The polyline cut into dashes (for drawing without a dash option)."""
    out, cur, left, drawing = [], [pts[0]], float(on), True
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        length = math.hypot(bx - ax, by - ay)
        pos = 0.0
        while length - pos > left:
            pos += left
            t = pos / length
            p = (ax + (bx - ax) * t, ay + (by - ay) * t)
            if drawing:
                cur.append(p)
                out.append(cur)
            cur = [p]
            drawing = not drawing
            left = float(on if drawing else off)
        left -= length - pos
        if drawing:
            cur.append((bx, by))
        else:
            cur = [(bx, by)]
    if drawing and len(cur) > 1:
        out.append(cur)
    return out


def near_segment(px, py, ax, ay, bx, by):
    """The distance from a point to a segment."""
    dx, dy = bx - ax, by - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))
