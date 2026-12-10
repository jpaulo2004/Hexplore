"""The interface icons in the current theme's colors (10.13), in pure Python.

The image set (assets/ui-icons, 9.17) is drawn in Claude Classic's colors: the muted
grey, the text's white, the accent, the fields', buttons' and borders' greys. For
another theme each icon's PNG is read here, every pixel in one of Claude Classic's
role colors takes that role in the theme (a pixel between two of them, where two
colors meet at an edge, takes the same mix of the theme's two), and the PNG is written
again for Tk; its see-through edges stay as they are. Pixels in no role's color (Air's
sky blue, Void's rim) keep their color, and the icons in FIXED keep all of theirs.
Recolored PNGs are kept per file and theme, so drawing the window again costs nothing
more. No SVG needs marking: redesigning an icon in Claude Classic's colors is enough.
"""

import struct
import zlib

from .. import themes

# Icons that keep their own colors in every theme (their colors mean something).
FIXED = ("air", "void")
# Colors of the image set that are no role's but follow the theme as a mix of roles:
# the Classic color, and (role, role, how far from the first to the second).
EXTRA = {"#3a5aa8": ("accent", "panels", 0.45),   # check-kept: a dim accent
         "#2a3140": ("buttons", "accent", 0.04)}  # the icon thumbnail's hex
SEGMENT_TOLERANCE = 3.0   # how far (RGB units) a pixel may be from a mix of two roles
NEAR_TOLERANCE = 7.0      # ... or from one role's color, to count as it

_cache = {}   # (path, theme key) -> PNG bytes


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


class ColorMap:
    """From Claude Classic's role colors to `colors` (a theme's roles), with a
    remembered answer for every pixel color it has seen."""

    def __init__(self, colors):
        anchors = {}
        for role, classic in themes.CLASSIC_COLORS.items():
            anchors.setdefault(_rgb(classic), _rgb(colors[role]))
        self.identity = dict(colors) == themes.CLASSIC_COLORS
        for classic, (a, b, t) in EXTRA.items():
            anchors.setdefault(_rgb(classic), _rgb(classic) if self.identity else
                               _rgb(themes.blend(colors[a], colors[b], t)))
        self.anchors = list(anchors.items())
        self.key = tuple(sorted(colors.items()))
        self._seen = {}

    def __call__(self, rgb):
        got = self._seen.get(rgb)
        if got is None:
            got = self._seen[rgb] = self._map(rgb)
        return got

    def _map(self, rgb):
        best = None
        for s, d in self.anchors:
            if s == rgb:
                return d
        # A mix of two roles' colors (an edge where they meet).
        n = len(self.anchors)
        for i in range(n):
            s1, d1 = self.anchors[i]
            for j in range(i + 1, n):
                s2, d2 = self.anchors[j]
                v = [b - a for a, b in zip(s1, s2)]
                len2 = sum(x * x for x in v)
                if not len2:
                    continue
                t = sum((c - a) * x for c, a, x in zip(rgb, s1, v)) / len2
                if not 0.0 < t < 1.0:
                    continue
                dist2 = sum((c - (a + t * x)) ** 2 for c, a, x in zip(rgb, s1, v))
                if dist2 <= SEGMENT_TOLERANCE ** 2 and (best is None or dist2 < best[0]):
                    best = (dist2, tuple(round(p + t * (q - p)) for p, q in zip(d1, d2)))
        if best is not None:
            return best[1]
        # Close to one role's color (rounding at a see-through edge).
        near = min(self.anchors, key=lambda a: sum((c - x) ** 2 for c, x in zip(rgb, a[0])))
        if sum((c - x) ** 2 for c, x in zip(rgb, near[0])) <= NEAR_TOLERANCE ** 2:
            return tuple(max(0, min(255, dd + c - ss)) for c, ss, dd in zip(rgb, near[0], near[1]))
        return rgb


def read_png(data):
    """(width, height, RGBA bytes) of an 8-bit RGBA PNG (the image set's kind)."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos, idat, head = 8, [], None
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        if kind == b"IHDR":
            head = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
        pos += 12 + length
    if head is None:
        raise ValueError("no IHDR")
    w, h, depth, ctype, _comp, _filt, interlace = head
    if depth != 8 or ctype != 6 or interlace:
        raise ValueError("not 8-bit RGBA")
    raw = zlib.decompress(b"".join(idat))
    stride, bpp = w * 4, 4
    out = bytearray(h * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(h):
        f = raw[pos]
        line = bytearray(raw[pos + 1:pos + 1 + stride])
        pos += 1 + stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return w, h, bytes(out)


def write_png(w, h, rgba):
    """PNG bytes of RGBA pixels (no filtering)."""
    stride = w * 4
    raw = b"".join(b"\0" + rgba[y * stride:(y + 1) * stride] for y in range(h))

    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def recolored(path, cmap):
    """The PNG at `path` in the theme `cmap` maps to, as bytes (kept)."""
    key = (path, cmap.key)
    got = _cache.get(key)
    if got is None:
        with open(path, "rb") as f:
            w, h, px = read_png(f.read())
        out = bytearray(px)
        for i in range(0, len(px), 4):
            if px[i + 3]:   # see-through pixels keep theirs
                out[i:i + 3] = bytes(cmap(tuple(px[i:i + 3])))
        got = _cache[key] = write_png(w, h, bytes(out))
    return got
