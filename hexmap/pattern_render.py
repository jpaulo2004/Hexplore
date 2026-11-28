"""Pattern icons drawn with Pillow (11.14): the map's images and exports. No tkinter
here; import this module only when Pillow is installed.

A pattern is drawn SS times larger, as lines with round ends and joins (dots filled),
cut to the hex and shrunk, so its edges are smooth; the result is its coverage. In an
export it is the alpha of a picture in the marks' color. On screen the edges are mixed
with the color the hex shows instead and every pixel is either drawn or not: Tk draws
pictures that have partly see-through pixels several times slower (it blends each
pixel with what is under it), which a map with a pattern on every hex can't afford.
"""

import math

from PIL import Image, ImageChops, ImageDraw

from .patterns import hex_points, line_width, placed

BOX = getattr(getattr(Image, "Resampling", Image), "BOX")
EDGE = 24   # on screen, a pixel a mark covers less of (out of 255) is left out


def supersample(size):
    """How many times larger a pattern is drawn on a hex of radius `size` pixels."""
    return 4 if size < 30 else 3 if size < 80 else 2


def draw_marks(draw, marks, ox, oy, scale, width, fill=255):
    """Draw `marks` (in hex radii) around (ox, oy), `scale` pixels to the hex radius, the
    lines `width` pixels wide."""
    w = max(1, int(round(width)))
    r = w / 2.0
    for m in marks:
        pts = [(ox + x * scale, oy + y * scale) for x, y in m.points]
        if m.filled:
            if len(pts) >= 3:
                draw.polygon(pts, fill=fill)
            continue
        if m.closed:
            pts.append(pts[0])
        if len(pts) >= 2:
            draw.line(pts, fill=fill, width=w, joint="curve")
        if not m.closed or len(pts) < 3:   # round caps at the free ends
            for x, y in (pts[0], pts[-1]):
                draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def box(size, pointy, clip):
    """(width, height) in whole even pixels of the picture for a hex of radius `size`
    cut at `clip` hex radii, centered on its middle."""
    r = size * clip
    hw, hh = (r * math.sqrt(3) / 2, r) if pointy else (r, r * math.sqrt(3) / 2)
    return 2 * int(math.ceil(hw)) + 2, 2 * int(math.ceil(hh)) + 2


def coverage(icon, size, pointy, clip):
    """The marks of pattern icon `icon` on a hex of radius `size` pixels, cut to the hex
    of radius clip x size: an "L" picture, centered on the hex's middle."""
    w, h = box(size, pointy, clip)
    ss = supersample(size)
    big = Image.new("L", (w * ss, h * ss), 0)
    draw_marks(ImageDraw.Draw(big), placed(icon, pointy), w * ss / 2.0, h * ss / 2.0,
               size * ss, line_width(icon, size) * ss)
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).polygon([(w * ss / 2.0 + x, h * ss / 2.0 + y)
                                  for x, y in hex_points(size * clip * ss, pointy)], fill=255)
    return ImageChops.multiply(big, mask).resize((w, h), BOX)


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def picture(icon, size, pointy, clip, color, base=None):
    """The pattern in `color` (#rrggbb): an RGBA picture, centered on the hex's middle.
    Without `base` the marks' edges are partly see-through (exports); with it they are
    mixed with `base` and a pixel is drawn where a mark covers more than EDGE of it."""
    cov = coverage(icon, size, pointy, clip)
    out = Image.new("RGBA", cov.size, _rgb(color) + (0,))
    if base is None:
        out.putalpha(cov)
        return out
    under = Image.new("RGBA", cov.size, _rgb(base) + (0,))
    out = Image.composite(out, under, cov)
    out.putalpha(cov.point(lambda v: 255 if v > EDGE else 0))
    return out


def paste(img, icon, cx, cy, size, pointy, clip, color, alpha=255):
    """Draw the pattern onto RGBA picture `img` (an export) on the hex at (cx, cy)."""
    pic = picture(icon, size, pointy, clip, color)
    if alpha < 255:
        pic.putalpha(pic.getchannel("A").point(lambda v: v * alpha // 255))
    x, y = int(round(cx - pic.width / 2.0)), int(round(cy - pic.height / 2.0))
    # Pillow pastes only inside the picture: cut off what lies past its edges.
    left, top = max(0, -x), max(0, -y)
    right, bottom = min(pic.width, img.width - x), min(pic.height, img.height - y)
    if right <= left or bottom <= top:
        return
    img.alpha_composite(pic.crop((left, top, right, bottom)), dest=(x + left, y + top))
