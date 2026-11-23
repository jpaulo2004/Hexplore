"""Drawing image layers with Pillow (8.15, 8.16). No tkinter here; import this module
only when Pillow is installed.

An image layer is drawn in square pieces ("tiles") of the map, in map pixels: each
piece is the picture moved, scaled and turned to where it lies, then given an alpha
that says how much of it shows there. Tk can't mix colors through transparency
itself, but it does draw an image's alpha over what is under it, so the picture is
drawn over the hexes, with each hex letting it through as much as the Levels drawn
above the picture leave it (see Renderer.image_cover). Export draws a whole image the
same way.
"""

import io
import math

from PIL import Image, ImageChops, ImageDraw

from .hexmath import corner_offsets, hex_to_pixel

BILINEAR = getattr(getattr(Image, "Resampling", Image), "BILINEAR")
BOX = getattr(getattr(Image, "Resampling", Image), "BOX")
AFFINE = getattr(getattr(Image, "Transform", Image), "AFFINE")


def open_image(data):
    """The stored picture as a Pillow image: RGBA if it has transparency, else RGB."""
    with Image.open(io.BytesIO(data)) as im:
        alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
        return im.convert("RGBA" if alpha else "RGB")


class Mips:
    """A picture and copies of it halved again and again, so a small view of a big
    picture is drawn from a copy near its size (sharp, and quick) instead of from
    every pixel of the original."""

    def __init__(self, image):
        self.levels = [image]
        while max(self.levels[-1].size) > 64:
            im = self.levels[-1]
            self.levels.append(im.resize((max(1, im.width // 2), max(1, im.height // 2)), BOX))

    def pick(self, shown_width):
        """The copy to draw from for a picture shown `shown_width` pixels wide: the
        smallest one at least that wide (the original when shown bigger)."""
        for im in reversed(self.levels):
            if im.width >= shown_width:
                return im
        return self.levels[0]


def placement(layer, f):
    """Where an image lies in map pixels for `f` map pixels per hex: (centre x, centre y,
    width, height, cos, sin) of its rotation."""
    a = math.radians(layer.rotation)
    return (layer.x * f, layer.y * f, layer.width * f, layer.height * f, math.cos(a),
            math.sin(a))


def corners_px(layer, f):
    """Its four corners in map pixels."""
    return [(x * f, y * f) for x, y in layer.corners()]


def bbox(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def transformed(src, layer, f, x0, y0, w, h):
    """The part of the picture that covers the map-pixel rectangle (x0, y0) + (w, h),
    as an image that size, and its coverage (an "L" mask: 255 where the picture is).
    `src` is the copy to draw from (Mips.pick)."""
    cx, cy, pw, ph, ca, sa = placement(layer, f)
    sx, sy = pw / src.width, ph / src.height
    # Output pixel (i, j) is map point (x0 + i, y0 + j); turned back and scaled into
    # the picture, measured from its centre.
    a, b = ca / sx, sa / sx
    d, e = -sa / sy, ca / sy
    c = a * (x0 - cx) + b * (y0 - cy) + src.width / 2.0
    g = d * (x0 - cx) + e * (y0 - cy) + src.height / 2.0
    out = src.transform((w, h), AFFINE, (a, b, c, d, e, g), resample=BILINEAR)
    cover = Image.new("L", (w, h), 0)
    ImageDraw.Draw(cover).polygon([(x - x0, y - y0) for x, y in corners_px(layer, f)],
                                  fill=255)
    if out.mode == "RGBA":
        cover = ImageChops.multiply(cover, out.getchannel("A"))
        out = out.convert("RGB")
    return out, cover


def cover_mask(w, h, x0, y0, background, hexes, size, pointy, gaps=0.0):
    """How much of an image shows in the map-pixel rectangle (x0, y0) + (w, h), as an
    "L" mask: `background` (0 to 255) where no hex is listed, and each listed hex's
    value in it, `hexes` [(hex, value)]. With `gaps` (a width in pixels), the lines
    between the listed hexes hide it, so the grid shows over the picture."""
    mask = Image.new("L", (w, h), background)
    draw_hexes(mask, x0, y0, hexes, size, pointy, gaps, skip=background)
    return mask


def draw_hexes(mask, x0, y0, hexes, size, pointy, gaps=0.0, skip=None):
    """Draw hexes [(hex, value)] into a mask of the map-pixel rectangle at (x0, y0), with
    their gap lines (see cover_mask); a value equal to `skip` needs no drawing."""
    draw = ImageDraw.Draw(mask)
    corners = corner_offsets(size, pointy)
    width = max(1, int(round(gaps)))
    for hx, value in hexes:
        px, py = hex_to_pixel(hx[0], hx[1], size, pointy)
        pts = [(px - x0 + dx, py - y0 + dy) for dx, dy in corners]
        if value != skip:
            draw.polygon(pts, fill=value)
        if gaps:
            draw.line(pts + [pts[0]], fill=0, width=width)


def compose(tile, cover, mask, opacity, floor=1):
    """The tile ready to draw: RGBA with alpha = coverage x mask x opacity.

    On screen no pixel is left fully clear (`floor`, alpha 1 of 255 instead of 0,
    which can't be seen): Tk keeps a list of every run of clear pixels in a photo and
    remakes it on each change, and gap lines (a clear run between every two hexes on
    each row) made that cost tens of milliseconds per painted hex. Export uses 0."""
    alpha = ImageChops.multiply(cover, mask)
    alpha = alpha.point([max(floor, int(v * opacity + 0.5)) for v in range(256)])
    out = tile.copy()
    out.putalpha(alpha)
    return out


EXPORT_CHUNK = 1024   # export draws an image in pieces this big, to keep memory down


def paste_images(img, images, centers, size, pointy, offset, f, below_base, gap):
    """Export (7.24 "As shown", 8.16): draw image layers into `img` (RGBA), bottom first,
    as the screen does. `images` holds (layer, opacity, Mips, cover, under): cover(h)
    is how much of it hex h lets through, `under` whether it is under the working Level
    (the gaps then show over it). `centers` {hex: export pixel}, `offset` the export
    pixel of map point (0, 0), `f` export pixels per base hex. Below the base only the
    part under the hexes is drawn."""
    ox, oy = offset
    background = 0 if below_base else 255
    for layer, opacity, mips, cover, under in images:
        x0, y0, x1, y1 = bbox(corners_px(layer, f))
        ex0, ey0 = max(0, int(x0 + ox)), max(0, int(y0 + oy))
        ex1, ey1 = min(img.width, int(x1 + ox) + 1), min(img.height, int(y1 + oy) + 1)
        if ex1 <= ex0 or ey1 <= ey0:
            continue
        src = mips.pick(layer.width * f)
        values = [(h, centers[h], int(255 * cover(h) + 0.5)) for h in centers]
        for cy in range(ey0, ey1, EXPORT_CHUNK):
            for cx in range(ex0, ex1, EXPORT_CHUNK):
                w, h = min(EXPORT_CHUNK, ex1 - cx), min(EXPORT_CHUNK, ey1 - cy)
                tile, cov = transformed(src, layer, f, cx - ox, cy - oy, w, h)
                if cov.getbbox() is None:
                    continue
                near = [(hx, v) for hx, (px, py), v in values
                        if cx - size <= px <= cx + w + size and cy - size <= py <= cy + h + size
                        and (v != background or (under and gap))]
                mask = cover_mask(w, h, cx - ox, cy - oy, background, near, size, pointy,
                                  gap if under else 0)
                img.alpha_composite(compose(tile, cov, mask, opacity, floor=0), dest=(cx, cy))
