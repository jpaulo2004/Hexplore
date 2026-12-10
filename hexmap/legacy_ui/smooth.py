"""Smooth shapes in any color (9.18): the swatch hexagons in the strips, the tag
swatches, the Overlays legend hexagon and the current-color chip.

A shape whose color the user picks can't be a file, so it is drawn at run time: each
pixel's coverage is measured from four rows of samples (exactly across, from the
hexagon's edges), the colors written as a PNG with zlib, and the PNG given to
`tk.PhotoImage(data=...)`, which Tk 8.6 reads with partly see-through pixels without
Pillow. The coverage of a shape depends only on its size, so it is worked out once per
size and kept; each color then only costs the PNG, and is kept too, per color, size and
scale (`hex_image`). With `bg` (the color it is shown on) the image is laid over that
color and has no see-through pixels, which Tk draws faster.
"""

import base64
import math
import struct
import tkinter as tk
import zlib

SUB = 4            # sample rows per pixel row
SQRT3 = math.sqrt(3.0)

_masks = {}


def _hex_coverage(size, radius):
    """Coverage (0 to 1) of each pixel of a size x size square by a pointy-top hexagon
    of `radius` at its middle, row by row."""
    key = (size, round(radius, 3))
    got = _masks.get(key)
    if got is not None:
        return got
    c = size / 2.0
    rows = []
    for y in range(size):
        row = [0.0] * size
        for k in range(SUB):
            dy = abs(y + (k + 0.5) / SUB - c)
            if dy >= radius:
                continue
            half = min(radius * SQRT3 / 2.0, (radius - dy) * SQRT3)
            x0, x1 = c - half, c + half
            for x in range(max(0, int(x0)), min(size, int(math.ceil(x1)))):
                row[x] += (min(x + 1.0, x1) - max(float(x), x0)) / SUB
        rows.append(row)
    _masks[key] = rows
    return rows


def _rgb(color, root=None):
    """(r, g, b) of "#rrggbb" or "#rgb"; any other color Tk knows through `root`."""
    hexa = color.lstrip("#")
    if color.startswith("#") and len(hexa) in (3, 6):
        if len(hexa) == 3:
            hexa = "".join(ch * 2 for ch in hexa)
        try:
            return tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError:
            pass
    return tuple(v >> 8 for v in root.winfo_rgb(color))


def _alpha(size, outer, inner=None):
    """The coverage of the ring between two hexagon radii (or of the whole hexagon) as
    one byte per pixel, row by row; kept."""
    key = ("a", size, round(outer, 3), None if inner is None else round(inner, 3))
    got = _masks.get(key)
    if got is None:
        a = _hex_coverage(size, outer)
        b = _hex_coverage(size, inner) if inner is not None and inner > 0 else None
        got = _masks[key] = bytes(
            max(0, min(255, round(255 * (a[y][x] - (b[y][x] if b else 0.0)))))
            for y in range(size) for x in range(size))
    return got


def png(width, height, channels, alpha=True):
    """PNG bytes from whole channels (bytes of width * height, row by row): r, g, b and,
    with `alpha`, a."""
    n = len(channels)
    pixels = bytearray(width * height * n)
    for i, ch in enumerate(channels):
        pixels[i::n] = ch
    stride = width * n
    raw = b"".join(b"\0" + bytes(pixels[y * stride:(y + 1) * stride]) for y in range(height))

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    head = struct.pack(">IIBBBBB", width, height, 8, 6 if alpha else 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head)
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def _levels(alpha):
    """The coverage values a mask has (few: most pixels are 0 or 255); kept."""
    got = _masks.get(("levels", alpha))
    if got is None:
        got = _masks[("levels", alpha)] = sorted(set(alpha))
    return got


def _over(alpha, color, bg):
    """Channels of `color` laid over `bg` by `alpha` (bytes.translate: quick)."""
    out = []
    levels = _levels(alpha)
    for c, b in zip(color, bg):
        table = bytearray(256)
        for a in levels:
            table[a] = round(b + (c - b) * a / 255.0)
        out.append(alpha.translate(table))
    return out


def hex_image(color, size, ratio=0.42, outline=None, ring=0, bg=None, master=None,
              line=1.5):
    """A smooth pointy-top hexagon in `color` (or None: no fill), `size` pixels square
    (screen pixels), radius size * ratio; `ring` (pixels) makes it hollow, `outline` adds
    an edge line `line` pixels wide; on `bg`, laid over that color. Kept per Tk
    window."""
    root = master._root() if master is not None else tk._default_root
    cache = root.__dict__.setdefault("_hexplore_shapes", {})
    key = (color, size, round(ratio, 4), outline, ring, bg, line)
    img = cache.get(key)
    if img is not None:
        return img
    r = size * ratio
    n = size * size
    if color is not None and outline is not None:
        # Two colors: the edge line over the hexagon, pixel by pixel.
        fill, edge = _alpha(size, r, r - ring if ring else None), _alpha(size, r + line / 2,
                                                                         r - line / 2)
        fc, oc = _rgb(color, root), _rgb(outline, root)
        alpha = bytes(round(o + f * (255 - o) / 255.0) for f, o in zip(fill, edge))
        chans = [bytes(round((oc[i] * o + fc[i] * f * (255 - o) / 255.0) / a) if a else 0
                       for f, o, a in zip(fill, edge, alpha)) for i in range(3)]
    else:
        if outline is not None:
            alpha, rgb = _alpha(size, r + line / 2, r - line / 2), _rgb(outline, root)
        else:
            alpha, rgb = _alpha(size, r, r - ring if ring else None), _rgb(color, root)
        chans = [bytes([c]) * n for c in rgb]
    if bg is None:
        data = png(size, size, chans + [alpha])
    elif color is not None and outline is not None:
        b = _rgb(bg, root)
        data = png(size, size, [bytes(round(b[i] + (ch[j] - b[i]) * alpha[j] / 255.0)
                                      for j in range(n)) for i, ch in enumerate(chans)],
                   alpha=False)
    else:
        data = png(size, size, _over(alpha, rgb, _rgb(bg, root)), alpha=False)
    img = cache[key] = tk.PhotoImage(master=root, data=base64.b64encode(data))
    return img
