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

A crop (11.10) cuts shares of the picture's width and height off its four sides, in
its own frame. The layer's place (x, y, width, height) is the part left, as the user
sees it: moving, resizing and turning act on that part, and the crop's shares stay.
The map file keeps the whole picture's place with the crop beside it, so a build from
before 11.10 draws the whole picture where it lies.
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
NO_CROP = (0.0, 0.0, 0.0, 0.0)
MIN_LEFT = 0.01        # a crop leaves at least this share of the picture each way


def clean_crop(crop):
    """A crop as (left, top, right, bottom) shares, each 0 or more, leaving at least
    MIN_LEFT of the picture across and down; NO_CROP for anything unreadable."""
    try:
        left, top, right, bottom = (max(0.0, min(1.0, _number(v, 0.0))) for v in crop)
    except (TypeError, ValueError):
        return NO_CROP
    room = 1.0 - MIN_LEFT
    if left + right > room:
        k = room / (left + right)
        left, right = left * k, right * k
    if top + bottom > room:
        k = room / (top + bottom)
        top, bottom = top * k, bottom * k
    return (left, top, right, bottom)


def crop_box(size, crop):
    """The pixels of a picture of `size` (w, h) that a crop leaves: (x0, y0, x1, y1),
    at least one pixel each way."""
    w, h = size
    left, top, right, bottom = crop
    x0, y0 = int(round(left * w)), int(round(top * h))
    x1, y1 = int(round(w - right * w)), int(round(h - bottom * h))
    x0, y0 = min(x0, w - 1), min(y0, h - 1)
    return x0, y0, max(x0 + 1, x1), max(y0 + 1, y1)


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
             "locked", "scale", "slot", "shown", "opacity", "crop")

    def __init__(self, id, name, asset, pixels=(1, 1), x=0.0, y=0.0, width=10.0,
                 height=10.0, rotation=0.0, locked=False, scale=0, slot=0, extra=None,
                 crop=NO_CROP):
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
        self.crop = clean_crop(crop)   # 11.10; x, y, width, height are the part it leaves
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
        """Its four corners (of the part a crop leaves), in hexes: top left, top right,
        bottom right, bottom left (before the rotation turns them)."""
        return _corners(self.place)

    @property
    def cropped(self):
        return self.crop != NO_CROP

    def full_place(self):
        """(x, y, width, height, rotation) of the whole picture, crop or no crop."""
        left, top, right, bottom = self.crop
        fw = self.width / (1.0 - left - right)
        fh = self.height / (1.0 - top - bottom)
        # The part left's centre, from the whole picture's, in the picture's own frame.
        du, dv = (left - right) / 2.0 * fw, (top - bottom) / 2.0 * fh
        a = math.radians(self.rotation)
        ca, sa = math.cos(a), math.sin(a)
        return (self.x - (du * ca - dv * sa), self.y - (du * sa + dv * ca), fw, fh,
                self.rotation)

    def full_corners(self):
        """The whole picture's four corners, as corners() gives them."""
        return _corners(self.full_place())

    def set_crop(self, crop):
        """Crop it, the whole picture staying where it lies (only the part shown
        changes), or uncrop it with NO_CROP."""
        fx, fy, fw, fh, _rot = self.full_place()
        self.crop = clean_crop(crop)
        self._place_from_full(fx, fy, fw, fh)

    def _place_from_full(self, fx, fy, fw, fh):
        left, top, right, bottom = self.crop
        du, dv = (left - right) / 2.0 * fw, (top - bottom) / 2.0 * fh
        a = math.radians(self.rotation)
        ca, sa = math.cos(a), math.sin(a)
        self.x, self.y = fx + du * ca - dv * sa, fy + du * sa + dv * ca
        self.width = min(MAX_SIZE, max(MIN_SIZE, fw * (1.0 - left - right)))
        self.height = min(MAX_SIZE, max(MIN_SIZE, fh * (1.0 - top - bottom)))

    def to_dict(self):
        # The whole picture's place, the crop beside it (see the module notes).
        x, y, width, height, _rot = self.full_place()
        d = {"id": self.id, "name": self.name, "asset": self.asset,
             "pixels": list(self.pixels), "x": round(x, 4), "y": round(y, 4),
             "width": round(width, 4), "height": round(height, 4),
             "rotation": round(self.rotation, 3), "scale": self.scale, "slot": self.slot}
        if self.locked:
            d["locked"] = True
        if self.cropped:
            d["crop"] = [round(v, 6) for v in self.crop]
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
        layer = cls(str(d.get("id") or new_image_id()), str(d.get("name") or "Image"),
                    str(d.get("asset") or ""), pixels, d.get("x"), d.get("y"),
                    d.get("width"), d.get("height"), d.get("rotation"),
                    d.get("locked") is True, scale, slot, extra)
        if d.get("crop") is not None:   # the file has the whole picture's place
            layer.set_crop(d["crop"])
        return layer


def _corners(place):
    """The four corners of a place (x, y, width, height, rotation), in hexes."""
    x, y, width, height, rotation = place
    a = math.radians(rotation)
    ca, sa = math.cos(a), math.sin(a)
    hw, hh = width / 2.0, height / 2.0
    return [(x + dx * ca - dy * sa, y + dx * sa + dy * ca)
            for dx, dy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))]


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
