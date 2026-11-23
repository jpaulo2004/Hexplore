"""Rendering photo fills with Pillow. No tkinter here.

Import this module only when Pillow is installed. Two modes:

- crop: the photo covers each hex on its own, moved, scaled, rotated and
  reflected by the fill's transform, and cut to the hex shape;
- tile: the photo repeats as a texture anchored to the map, so neighboring
  hexes join up. On screen each hex gets its own piece; PNG export draws one
  image over the whole map and masks it to the hexes that use the fill.
"""

import io
import math

from PIL import Image, ImageChops, ImageDraw

from .colors import CANVAS_BG
from .hexmath import SQRT3
from .photos import PHASE_STEP, TILE_BASE, photo_reach

RESAMPLE = getattr(getattr(Image, "Resampling", Image), "BILINEAR")
LANCZOS = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
MAX_TILED = 6000   # longest side of the repeated texture before it is resampled


def open_photo(data):
    with Image.open(io.BytesIO(data)) as im:
        return im.convert("RGB")


def hex_box(size, pointy):
    """Pixel width and height of a hex's bounding box."""
    w, h = (SQRT3 * size, 2 * size) if pointy else (2 * size, SQRT3 * size)
    return max(2, int(math.ceil(w))), max(2, int(math.ceil(h)))


def _hex_points(cx, cy, r, pointy):
    start = 30 if pointy else 0
    return [(cx + r * math.cos(math.radians(60 * i - start)),
             cy + r * math.sin(math.radians(60 * i - start))) for i in range(6)]


def _box_center(w, h, phase):
    """The hex center inside a screen image (see photos.photo_box)."""
    return w // 2 + phase[0] / PHASE_STEP, h // 2 + phase[1] / PHASE_STEP


def _hex_spans(size, pointy, inset, w, h, phase):
    """A hard-edged mask of the hex shrunk by `inset` on every side: a pixel is in
    when its center is."""
    cx, cy = _box_center(w, h, phase)
    a = SQRT3 / 2.0 * size - inset          # distance from the center to each side
    buf = bytearray(w * h)
    for j in range(h):
        y = abs(j + 0.5 - cy)
        # Half the hex's width at this height.
        if pointy:
            half = min(a, 2 * a - SQRT3 * y)
        else:
            half = (a - y / 2.0) * 2.0 / SQRT3 if y <= a else -1.0
        if half < 0:
            continue
        i0 = max(0, math.ceil(cx - half - 0.5))
        i1 = min(w - 1, math.floor(cx + half - 0.5))
        if i1 >= i0:
            buf[j * w + i0:j * w + i1 + 1] = b"\xff" * (i1 - i0 + 1)
    return Image.frombytes("L", (w, h), bytes(buf))


def screen_masks(size, pointy, gap, w, h, phase):
    """Masks for a photo hex on screen: (outer, ring).

    The photo fills the hex shrunk by half the gap. The ring around it is drawn in
    the background color and is at least a pixel wide (see photos.photo_reach), so
    the gap always shows, next to colored hexes too: Tk's outline around those lands
    a pixel either way, depending on how a hex falls between pixels. The image
    covers its whole hex, so the colored polygon drawn underneath never shows
    through. `outer` is the whole image; `ring` is None without gaps.

    The position is rounded to 1/PHASE_STEP pixel, so the outer edge is a little
    further out (no cracks between neighbors) and the photo a little smaller (the
    gap is never narrower than asked). Hard edges keep Tk fast."""
    outer = _hex_spans(size, pointy, -photo_reach(gap), w, h, phase)
    if not gap:
        return outer, None
    inner = _hex_spans(size, pointy, gap / 2.0 + 0.5 / PHASE_STEP, w, h, phase)
    return outer, ImageChops.subtract(outer, inner)


def _finish(img, masks):
    """An opaque RGB image made into a screen hex: the gap around it painted in the
    background color, transparent beyond."""
    outer, ring = masks
    if ring is not None:
        img.paste(CANVAS_BG, (0, 0) + img.size, ring)
    img.putalpha(outer)
    return img


def photo_layer(src, fill, size, pointy, w, h, cx, cy):
    """The photo moved, scaled, rotated and reflected by the fill's transform, as a
    w x h RGB image with the hex center at (cx, cy). Not yet cut to the hex; where
    the photo doesn't reach shows the photo's average color."""
    bw, bh = (SQRT3 * size, 2 * size) if pointy else (2 * size, SQRT3 * size)
    sw, sh = src.size
    k = max(bw / sw, bh / sh) * fill.scale
    # Shrink big photos first, so sampling them down doesn't alias.
    while k < 0.5 and min(sw, sh) > 8:
        src = src.reduce(2)
        sw, sh = src.size
        k *= 2
    t = math.radians(fill.rotation)
    c, s = math.cos(t), math.sin(t)
    fx = -1.0 if fill.flip_h else 1.0
    fy = -1.0 if fill.flip_v else 1.0
    ox, oy = cx + fill.x * size, cy + fill.y * size
    # Pillow wants the inverse map: output pixel -> source pixel.
    matrix = (fx * c / k, fx * s / k, sw / 2 - fx * (c * ox + s * oy) / k,
              -fy * s / k, fy * c / k, sh / 2 + fy * (s * ox - c * oy) / k)
    return src.transform((w, h), Image.AFFINE, matrix, resample=RESAMPLE, fillcolor=fill.avg)


def render_crop(src, fill, size, pointy):
    """The photo cut to one hex with smooth edges, as an RGBA image of the hex's
    bounding box. Used for thumbnails."""
    w, h = hex_box(size, pointy)
    ss = 3
    big = Image.new("L", (w * ss, h * ss), 0)
    # Pillow puts pixel centers on whole numbers, hence the half-pixel shift.
    ImageDraw.Draw(big).polygon(_hex_points(w * ss / 2 - 0.5, h * ss / 2 - 0.5, size * ss,
                                            pointy), fill=255)
    img = photo_layer(src, fill, size, pointy, w, h, w / 2, h / 2)
    img.putalpha(big.resize((w, h), LANCZOS))
    return img


def screen_crop(src, fill, size, pointy, masks, phase):
    """A photo cropped to one hex for the screen; `masks` come from screen_masks."""
    w, h = masks[0].size
    cx, cy = _box_center(w, h, phase)
    return _finish(photo_layer(src, fill, size, pointy, w, h, cx, cy), masks)


class PreparedTile:
    """A photo resized (and reflected) to its on-screen tile size, ready to repeat."""

    def __init__(self, src, fill, size):
        sw, sh = src.size
        self.th = max(2.0, TILE_BASE * fill.scale * size)
        self.tw = max(2.0, self.th * sw / sh)
        self.grow = 1.0
        self.src = src
        self.fill = fill
        self._tile = None

    def tile(self, grow):
        """The tile image, drawn `grow` times smaller than its true size."""
        if self._tile is None or grow != self.grow:
            self.grow = grow
            tile = self.src.resize((max(1, round(self.tw / grow)), max(1, round(self.th / grow))),
                                   LANCZOS)
            if self.fill.flip_h:
                tile = tile.transpose(Image.FLIP_LEFT_RIGHT)
            if self.fill.flip_v:
                tile = tile.transpose(Image.FLIP_TOP_BOTTOM)
            self._tile = tile
        return self._tile


def tile_region(prep, region, origin, size):
    """The repeated texture over a region (x, y, width, height in canvas pixels), as
    an RGB image. `origin` is where hex (0, 0)'s center is, so the pattern stays put."""
    fill = prep.fill
    rx0, ry0, rw, rh = region
    rw, rh = max(1, int(round(rw))), max(1, int(round(rh)))
    tw, th = prep.tw, prep.th
    t = math.radians(fill.rotation)
    c, s = math.cos(t), math.sin(t)
    px0 = origin[0] + fill.x * size
    py0 = origin[1] + fill.y * size

    def plane(u, v):
        du, dv = u - px0, v - py0
        return c * du + s * dv, -s * du + c * dv

    pts = [plane(u, v) for u, v in ((rx0, ry0), (rx0 + rw, ry0), (rx0, ry0 + rh),
                                    (rx0 + rw, ry0 + rh))]
    i0 = math.floor(min(p[0] for p in pts) / tw)
    i1 = math.ceil(max(p[0] for p in pts) / tw)
    j0 = math.floor(min(p[1] for p in pts) / th)
    j1 = math.ceil(max(p[1] for p in pts) / th)
    # Keep the repeated texture a sensible size; very small tiles are drawn larger
    # and scaled down by the final transform.
    grow = max(1.0, max((i1 - i0) * tw, (j1 - j0) * th) / MAX_TILED)
    tile = prep.tile(grow)
    tw2, th2 = tile.size
    big = Image.new("RGB", ((i1 - i0) * tw2, (j1 - j0) * th2))
    for i in range(i1 - i0):
        for j in range(j1 - j0):
            big.paste(tile, (i * tw2, j * th2))
    sx, sy = tw2 / tw, th2 / th   # plane pixels -> pixels of the repeated texture
    matrix = (c * sx, s * sx, (c * (rx0 - px0) + s * (ry0 - py0)) * sx - i0 * tw2,
              -s * sy, c * sy, (-s * (rx0 - px0) + c * (ry0 - py0)) * sy - j0 * th2)
    return big.transform((rw, rh), Image.AFFINE, matrix, resample=RESAMPLE)


def render_tile(src, fill, region, origin, size, polygons):
    """The tiled photo over `region`, masked to `polygons` (lists of canvas points)."""
    rx0, ry0 = int(round(region[0])), int(round(region[1]))
    img = tile_region(PreparedTile(src, fill, size), (rx0, ry0, region[2], region[3]), origin,
                      size).convert("RGBA")
    mask = Image.new("L", img.size, 0)
    draw = ImageDraw.Draw(mask)
    for poly in polygons:
        draw.polygon([(x - rx0, y - ry0) for x, y in poly], fill=255)
    img.putalpha(mask)
    return img


def screen_tile(prep, world, size, masks, offset):
    """One hex's piece of a tiled photo for the screen. `world` is the hex center
    relative to hex (0, 0) and `offset` is exactly how far the center lies from the
    image's middle pixel corner, so neighboring pieces line up; `masks` come from
    screen_masks."""
    w, h = masks[0].size
    cx, cy = w // 2 + offset[0], h // 2 + offset[1]
    return _finish(tile_region(prep, (0, 0, w, h), (cx - world[0], cy - world[1]), size), masks)
