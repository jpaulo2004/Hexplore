"""Imported images (8.15, 8.16): pictures in the Level stack, such as a reference map
to trace. No tkinter here, and Pillow is only needed by the functions that read
image files.

An image layer sits in the Layers list among the Levels, with an eye and an opacity
like theirs, but it has no hexes, so it is never the working Level. Where it sits is
its `slot`: how many Levels are above it. Image layers with the same slot keep the
order of the document's list (top first).

An image is tied to the land: its centre, size and rotation are in base Scale hexes
(UNIT: the step from one base hex centre to the next), so it shows on every Scale at
the same place. Its pixels are stored once, by content, in the map file under
assets/images/ (as photos are under assets/photos/, S3-5).
"""

import copy
import hashlib
import io
import math
import uuid

from .hexmath import SQRT3

IMAGE_PREFIX = "assets/images/"
MAX_SIDE = 4096        # imported images are shrunk to fit this many pixels
JPEG_QUALITY = 90
UNIT = SQRT3           # one hex (between neighbouring base hex centres) in base hex radii
MIN_SIZE = 0.05        # the smallest width or height, in hexes
MAX_SIZE = 100000.0
OPACITY = 100          # how strongly a new image draws (percent)


def new_image_id():
    return f"im_{uuid.uuid4().hex[:12]}"


def _number(value, default):
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


class ImageLayer:
    """One imported image: its name, the stored picture (`asset`, `pixels` its width and
    height), where it lies (centre x, y and size in hexes, rotation in degrees
    clockwise), whether it is locked, the Scale it was added on (numbered from the
    base, for "Show images on other Scales") and its place in the stack. How it shows
    (eye and opacity) is an ImageView, kept apart as a Level's is. Keys from newer
    versions ride along."""

    KNOWN = ("id", "name", "asset", "pixels", "x", "y", "width", "height", "rotation",
             "locked", "scale", "slot", "shown", "opacity")

    def __init__(self, id, name, asset, pixels=(1, 1), x=0.0, y=0.0, width=10.0,
                 height=10.0, rotation=0.0, locked=False, scale=0, slot=0, extra=None):
        self.id = id
        self.name = name
        self.asset = str(asset)
        w, h = pixels
        self.pixels = (max(1, int(w)), max(1, int(h)))
        self.x = _number(x, 0.0)
        self.y = _number(y, 0.0)
        self.width = min(MAX_SIZE, max(MIN_SIZE, _number(width, 10.0)))
        self.height = min(MAX_SIZE, max(MIN_SIZE, _number(height, 10.0)))
        self.rotation = _number(rotation, 0.0) % 360.0
        self.locked = bool(locked)
        self.scale = int(scale)
        self.slot = max(0, int(slot))
        self.extra = extra or {}

    def copy(self):
        return copy.deepcopy(self)

    def __eq__(self, other):
        return isinstance(other, ImageLayer) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"ImageLayer({self.id!r}, {self.name!r})"

    @property
    def place(self):
        """(x, y, width, height, rotation): where it lies, in hexes and degrees."""
        return (self.x, self.y, self.width, self.height, self.rotation)

    def set_place(self, x, y, width, height, rotation):
        self.x, self.y = _number(x, self.x), _number(y, self.y)
        self.width = min(MAX_SIZE, max(MIN_SIZE, _number(width, self.width)))
        self.height = min(MAX_SIZE, max(MIN_SIZE, _number(height, self.height)))
        self.rotation = _number(rotation, self.rotation) % 360.0

    def corners(self):
        """Its four corners, in hexes: top left, top right, bottom right, bottom left
        (before the rotation turns them)."""
        a = math.radians(self.rotation)
        ca, sa = math.cos(a), math.sin(a)
        hw, hh = self.width / 2.0, self.height / 2.0
        return [(self.x + dx * ca - dy * sa, self.y + dx * sa + dy * ca)
                for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]

    def to_dict(self):
        d = {"id": self.id, "name": self.name, "asset": self.asset,
             "pixels": list(self.pixels), "x": round(self.x, 4), "y": round(self.y, 4),
             "width": round(self.width, 4), "height": round(self.height, 4),
             "rotation": round(self.rotation, 3), "scale": self.scale, "slot": self.slot}
        if self.locked:
            d["locked"] = True
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        pixels = d.get("pixels")
        if not (isinstance(pixels, (list, tuple)) and len(pixels) == 2):
            pixels = (1, 1)
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        try:
            pixels = (int(pixels[0]), int(pixels[1]))
            scale, slot = int(d.get("scale") or 0), int(d.get("slot") or 0)
        except (TypeError, ValueError):
            pixels, scale, slot = (1, 1), 0, 0
        return cls(str(d.get("id") or new_image_id()), str(d.get("name") or "Image"),
                   str(d.get("asset") or ""), pixels, d.get("x"), d.get("y"),
                   d.get("width"), d.get("height"), d.get("rotation"),
                   d.get("locked") is True, scale, slot, extra)


class ImageView:
    """How an image shows in the stack: its eye and opacity (percent). As a Level's
    (sheets.LevelView), saved in the map but not an edit. An image starts shown, at
    full strength."""

    __slots__ = ("shown", "opacity")

    def __init__(self, shown=True, opacity=OPACITY):
        self.shown = bool(shown)
        self.opacity = max(0, min(100, int(round(_number(opacity, OPACITY)))))

    def copy(self):
        return ImageView(self.shown, self.opacity)

    def __eq__(self, other):
        return isinstance(other, ImageView) and (self.shown, self.opacity) == \
            (other.shown, other.opacity)

    def __repr__(self):
        return f"ImageView({self.shown!r}, {self.opacity!r})"

    def to_dict(self):
        d = {}
        if not self.shown:
            d["shown"] = False
        if self.opacity != OPACITY:
            d["opacity"] = self.opacity
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("shown") is not False, d.get("opacity", OPACITY))


def stack_rows(levels, images):
    """The Layers list, top first: ("level", Level) and ("image", ImageLayer) rows.
    An image with slot s comes after the first s Levels; one whose slot is past the
    bottom goes at the bottom."""
    rows = []
    by_slot = {}
    for im in images:
        by_slot.setdefault(min(im.slot, len(levels)), []).append(im)
    for i, lv in enumerate(levels):
        rows.extend(("image", im) for im in by_slot.get(i, ()))
        rows.append(("level", lv))
    rows.extend(("image", im) for im in by_slot.get(len(levels), ()))
    return rows


def split_rows(rows):
    """(levels, images) from Layers rows, top first: each image's slot becomes the
    number of Levels above it."""
    levels, images = [], []
    for kind, obj in rows:
        if kind == "level":
            levels.append(obj)
        else:
            obj.slot = len(levels)
            images.append(obj)
    return levels, images


def fit_place(pixels, box, share=1.0):
    """(x, y, width, height) of an image of `pixels` fitted inside `box` (x0, y0, x1, y1,
    in hexes), centred, keeping its proportions, at `share` of the box."""
    x0, y0, x1, y1 = box
    bw, bh = max(MIN_SIZE, x1 - x0) * share, max(MIN_SIZE, y1 - y0) * share
    pw, ph = pixels
    f = min(bw / pw, bh / ph)
    return (x0 + x1) / 2.0, (y0 + y1) / 2.0, max(MIN_SIZE, pw * f), max(MIN_SIZE, ph * f)


SNAP = 15.0   # degrees a turn snaps to with Shift (8.16)
# The corners in ImageLayer.corners order: which way each lies from the centre.
SIDES = ((-1, -1), (1, -1), (1, 1), (-1, 1))


def drag_place(kind, start, corner, p0, p, shift):
    """Where a drag puts an image: `start` its (x, y, width, height, rotation), the drag
    from hex point p0 to p (both in base hexes). For a resize, `corner` is the corner
    dragged (0 to 3, ImageLayer.corners)."""
    x, y, w, h, rot = start
    if kind == "move":
        return (x + p[0] - p0[0], y + p[1] - p0[1], w, h, rot)
    if kind == "rotate":
        # The knob sits above the top edge, so the pointer's angle is the turn less 90.
        ang = math.degrees(math.atan2(p[1] - y, p[0] - x)) + 90.0
        if shift:
            ang = round(ang / SNAP) * SNAP
        return (x, y, w, h, ang % 360.0)
    a = math.radians(rot)
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    sx, sy = SIDES[corner]
    # The opposite corner stays where it is.
    fx = x - sx * w / 2 * u[0] - sy * h / 2 * v[0]
    fy = y - sx * w / 2 * u[1] - sy * h / 2 * v[1]
    dx, dy = p[0] - fx, p[1] - fy
    nw = max(MIN_SIZE, (dx * u[0] + dy * u[1]) * sx)
    nh = max(MIN_SIZE, (dx * v[0] + dy * v[1]) * sy)
    if shift:   # keep the proportions: the larger of the two stretches wins
        s = max(nw / w, nh / h)
        nw, nh = max(MIN_SIZE, w * s), max(MIN_SIZE, h * s)
    cx = fx + sx * nw / 2 * u[0] + sy * nh / 2 * v[0]
    cy = fy + sx * nw / 2 * u[1] + sy * nh / 2 * v[1]
    return (cx, cy, nw, nh, rot)


# ---------------------------------------------------------------------------
# Storing image files
# ---------------------------------------------------------------------------
def import_image(path):
    """Read an image file with Pillow. Returns (asset name, bytes, (width, height)).

    A PNG or JPEG that fits MAX_SIDE and needs no turning is kept byte for byte.
    Anything else is turned upright and shrunk to fit: one with transparency is kept
    as PNG, a JPEG as JPEG (quality 90), any other as PNG. The name comes from the
    content, so the same picture is only stored once in a map."""
    from PIL import Image, ImageOps

    with open(path, "rb") as f:
        raw = f.read()
    with Image.open(io.BytesIO(raw)) as im:
        fmt = (im.format or "").upper()
        turned = im.getexif().get(0x0112, 1) not in (None, 1)
        if fmt in ("PNG", "JPEG") and max(im.size) <= MAX_SIDE and not turned:
            im.load()
            ext = ".png" if fmt == "PNG" else ".jpg"
            return image_name(raw, ext), raw, im.size
        im = ImageOps.exif_transpose(im)
        alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
        im = im.convert("RGBA" if alpha else "RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    if not alpha and fmt == "JPEG":
        im.save(buf, "JPEG", quality=JPEG_QUALITY)
        ext = ".jpg"
    else:
        im.save(buf, "PNG")
        ext = ".png"
    data = buf.getvalue()
    return image_name(data, ext), data, im.size


def image_name(data, ext):
    return hashlib.sha1(data).hexdigest()[:16] + ext
