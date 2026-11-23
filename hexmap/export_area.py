"""What an exported image covers and how big it is (7.24). No tkinter or Pillow
here, so the Export dialog can show the size before Pillow is installed."""

from .hexmath import grid_bounds, hex_to_pixel

PAD = 24                      # pixels round the whole map in an image
MIN_HEX = 4                   # the smallest hex size an export draws
MAX_PIXELS = 40_000_000       # the most pixels export draws (at twice the size)
MAX_IMAGE = MAX_PIXELS // 4   # so an image has at most 10 million pixels


def export_area(doc, clip=None):
    """(hexes, (x0, y0, x1, y1), pad) an export draws: the hexes shown, or with `clip`
    (a rectangle in hex-size-1 map units: the visible area) the ones it touches, and
    the rectangle the image covers, in the same units."""
    pointy = doc.pointy   # the Scale on screen's (7.21: Scales can turn)
    cells = doc.view_order   # below the base, the big hexes around only when shown (7.22)
    if clip is None:
        return cells, grid_bounds(cells, 1.0, pointy), PAD
    x0, y0, x1, y1 = clip
    inside = []
    for h in cells:
        x, y = hex_to_pixel(h[0], h[1], 1.0, pointy)
        if x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1:
            inside.append(h)
    return inside, clip, 0


def image_size(doc, hex_size, clip=None):
    """(width, height) in pixels of an image of the hexes shown at `hex_size`."""
    _cells, (x0, y0, x1, y1), pad = export_area(doc, clip)
    size = max(MIN_HEX, hex_size)
    return int((x1 - x0) * size + 2 * pad), int((y1 - y0) * size + 2 * pad)


def hex_size_for_width(doc, width, clip=None):
    """The hex size that makes an image `width` pixels wide."""
    _cells, (x0, _y0, x1, _y1), pad = export_area(doc, clip)
    return max(MIN_HEX, (width - 2 * pad) / max(1e-6, x1 - x0))
