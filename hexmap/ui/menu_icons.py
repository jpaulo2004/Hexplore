"""Icon pictures in menus (10.04): every menu that lists icons by name shows each icon's
picture to the left of its name (`compound="left"`): the Link icon to tag menu (its first
item and every palette's submenu) and the icon editor's Add icon menu.

A picture is the icon alone, fitted into a square about the text's height (16 pixels at
100% display scale), smooth: its outline polygons (`icons.icon_contours`, the shapes the
map and exports draw) are sampled 4 x 4 times per pixel, the fill even-odd along each
sample row and the outline as a band along each edge, and written as a PNG with
partly see-through edges (`smooth.png`, no Pillow; menus highlight the row under the
pointer, so the picture isn't laid over one background). Text icons need a font, so
they are drawn with Pillow when it is installed; without it they get an empty square
and the names stay lined up. A pattern icon (11.14) shows on its swatch's color: the
hex filled, the marks over it as bands (at least PATTERN_LINE pixels wide). Pictures are
made once per look and size and kept, so a menu opens as fast as before after its first
time."""

import base64
import functools
import tkinter as tk

from ..icons import PATTERN, icon_contours, outline_pixels
from ..patterns import clipped, hex_points, share_of, swatch_color
from ..render import pattern_color
from .smooth import _rgb, png

SUB = 4          # samples per pixel, each way
SIZE = 16        # design pixels (the menu text's height)
FIT = 0.86       # the part of the square the icon fills
PATTERN_LINE = 0.8   # a pattern's marks, at least this wide (pixels)


def _fitted(contours, size):
    """The contours moved and scaled to fill `size` * FIT, centered; and the scale."""
    pts = [p for c in contours for p in c]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    span = max(x1 - x0, y1 - y0, 1e-6)
    k = size * FIT / span
    mx, my = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    c = size / 2.0
    return [[(c + (x - mx) * k, c + (y - my) * k) for x, y in contour]
            for contour in contours], k


def _fill_samples(contours, size):
    """The samples inside the contours (even-odd, so holes stay open), as a set of
    (sample x, sample y), found along each sample row."""
    inside = set()
    n = size * SUB
    edges = [(c[i], c[(i + 1) % len(c)]) for c in contours for i in range(len(c))]
    for sy in range(n):
        y = (sy + 0.5) / SUB
        xs = sorted(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                    for a, b in edges if (a[1] <= y < b[1]) or (b[1] <= y < a[1]))
        for left, right in zip(xs[0::2], xs[1::2]):
            first = max(0, int(left * SUB + 0.5))
            last = min(n - 1, int(right * SUB - 0.5))
            inside.update((sx, sy) for sx in range(first, last + 1))
    return inside


def _band_samples(contours, size, width):
    """The samples within width / 2 of any edge of the contours: the outline."""
    out = set()
    if width <= 0:
        return out
    half = width / 2.0
    n = size * SUB
    for c in contours:
        for i in range(len(c)):
            (ax, ay), (bx, by) = c[i], c[(i + 1) % len(c)]
            dx, dy = bx - ax, by - ay
            seg = dx * dx + dy * dy
            lo_x = max(0, int((min(ax, bx) - half) * SUB))
            hi_x = min(n - 1, int((max(ax, bx) + half) * SUB) + 1)
            lo_y = max(0, int((min(ay, by) - half) * SUB))
            hi_y = min(n - 1, int((max(ay, by) + half) * SUB) + 1)
            for sy in range(lo_y, hi_y + 1):
                y = (sy + 0.5) / SUB
                for sx in range(lo_x, hi_x + 1):
                    x = (sx + 0.5) / SUB
                    t = 0.0 if seg == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy)
                                                         / seg))
                    ex, ey = ax + t * dx - x, ay + t * dy - y
                    if ex * ex + ey * ey <= half * half:
                        out.add((sx, sy))
    return out


def _line_samples(runs, size, width):
    """The samples within width / 2 of open polylines `runs`."""
    return _band_samples([[a, b] for run in runs for a, b in zip(run, run[1:])], size,
                         width)


def _pattern_counts(icon, size):
    """(hex coverage, marks coverage) of a pattern icon filling the square."""
    r = size * FIT / 2.0
    c = size / 2.0
    hexagon = [(c + x, c + y) for x, y in hex_points(r, True)]
    runs, dots = [], []
    for shape, filled in clipped(icon, True, 0.985):
        if filled:
            dots.append([(c + x * r, c + y * r) for x, y in shape])
        else:
            runs += [[(c + x * r, c + y * r) for x, y in run] for run in shape]
    width = max(PATTERN_LINE, share_of(icon) * r)
    marks = _line_samples(runs, size, width) | (_fill_samples(dots, size) if dots else set())
    return _counts(_fill_samples([hexagon], size), size), _counts(marks, size)


def _counts(samples, size):
    """How many of each pixel's samples are in `samples`, row by row."""
    counts = [0] * (size * size)
    for sx, sy in samples:
        counts[(sy // SUB) * size + sx // SUB] += 1
    return counts


@functools.lru_cache(maxsize=8)
def _font(px):
    """Pillow's font at `px` (the exports' own, loaded once per size), or None."""
    try:
        from ..export import _font as export_font
    except ImportError:   # no Pillow
        return None
    return export_font(px)


def _text_counts(icon, size):
    """The coverage of a text icon (samples out of SUB * SUB per pixel), drawn with
    Pillow; None without it."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    big = size * SUB
    font = _font(big)
    if font is None or not icon.text:
        return None
    mask = Image.new("L", (big * 3, big * 3), 0)
    draw = ImageDraw.Draw(mask)
    draw.text((big, big), icon.text, font=font, fill=255)
    box = mask.getbbox()
    if box is None:
        return None
    glyph = mask.crop(box)
    k = big * FIT / max(glyph.width, glyph.height)
    glyph = glyph.resize((max(1, round(glyph.width * k)), max(1, round(glyph.height * k))))
    square = Image.new("L", (big, big), 0)
    square.paste(glyph, ((big - glyph.width) // 2, (big - glyph.height) // 2))
    small = square.resize((size, size), Image.BOX)
    return [round(v * SUB * SUB / 255.0) for v in small.tobytes()]


def icon_menu_image(icon, px, master):
    """The picture of palette icon `icon` for a menu row, kept per look and size."""
    size = max(8, int(round(px(SIZE))))
    root = master._root()
    cache = root.__dict__.setdefault("_hexplore_menu_icons", {})
    key = (icon.look_key(), size)
    img = cache.get(key)
    if img is not None:
        return img
    full = SUB * SUB
    shown = icon.copy()
    shown.x = shown.y = 0.0
    shown.clip = False
    fill_counts = line_counts = None
    if shown.shape == PATTERN:   # the hex in its swatch's color, the marks over it
        shown.scale, shown.rotation = 1.0, 0.0
        fill_counts, line_counts = _pattern_counts(shown, size)
        shown.outline = pattern_color(shown, swatch_color(shown.pattern))
        shown.fill = swatch_color(shown.pattern)
    elif shown.shape == "text":
        fill_counts = _text_counts(shown, size)
    else:
        contours = icon_contours(shown, 0.0, 0.0, 100.0, True)
        if contours:
            fitted, k = _fitted(contours, size)
            width = min(size / 6.0, outline_pixels(shown, 100.0) * k) if shown.outline else 0
            fill_counts = _counts(_fill_samples(fitted, size), size) if shown.fill else None
            line_counts = _counts(_band_samples(fitted, size, width), size) if width else None
    n = size * size
    fill_counts = fill_counts or [0] * n
    line_counts = line_counts or [0] * n
    fc = _rgb(shown.fill, root) if shown.fill else (0, 0, 0)
    oc = _rgb(shown.outline, root) if shown.outline else fc
    opacity = max(0.0, min(1.0, shown.opacity))
    chans = [bytearray(n) for _ in range(4)]
    for i in range(n):
        o = line_counts[i] / full
        f = fill_counts[i] / full * (1.0 - o)   # the outline lies over the fill
        a = o + f
        if a <= 0:
            continue
        for ch in range(3):
            chans[ch][i] = round((oc[ch] * o + fc[ch] * f) / a)
        chans[3][i] = round(255 * a * opacity)
    img = cache[key] = tk.PhotoImage(master=root, data=base64.b64encode(
        png(size, size, [bytes(c) for c in chans])))
    return img
