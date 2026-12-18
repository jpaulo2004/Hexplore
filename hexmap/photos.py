"""Photo fills and the photo store. No tkinter here, and Pillow is only needed
by the functions that read image files.

A hex's base fill is a color ("#rrggbb"), a PhotoFill, or (as paint only) Air or
Void, below. A photo either crops into each hex or tiles as a texture across
neighboring hexes, and carries an adjustable transform (offset, scale, rotation,
reflection) that the icon editor changes. Photos are stored once, by content, under a name like
"3fa2c9e1d0b4a5c6.png": globally in user_data/photos/, and inside each map file
under assets/photos/.
"""

import copy
import hashlib
import io
import math
import os

from .hexmath import SQRT3

MODES = (("crop", "Crop into each hex"), ("tile", "Tile across hexes"))
MODE_LABELS = dict(MODES)
TILE_BASE = 2.5        # height of one texture tile at scale 1, in hex radii
MAX_SIDE = 1024        # imported photos are shrunk to fit this size
PHASE_STEP = 4         # on screen, photo masks are placed to 1/4 pixel
MAP_PREFIX = "assets/photos/"
PHOTO_TYPES = (("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff"),
               ("All files", "*.*"))


class PhotoFill:
    """A photo used as a base fill. Treated as a value: edits make a new one."""

    KNOWN = ("type", "asset", "mode", "x", "y", "scale", "rotation", "flip_h", "flip_v", "avg")

    def __init__(self, asset, mode="crop", x=0.0, y=0.0, scale=1.0, rotation=0.0,
                 flip_h=False, flip_v=False, avg="#808080", extra=None):
        self.asset = str(asset)
        self.mode = mode if mode in MODE_LABELS else "crop"
        self.x = float(x)
        self.y = float(y)
        self.scale = min(8.0, max(0.1, float(scale)))
        self.rotation = float(rotation) % 360.0
        self.flip_h = bool(flip_h)
        self.flip_v = bool(flip_v)
        self.avg = avg if isinstance(avg, str) and len(avg) == 7 and avg.startswith("#") \
            else "#808080"
        self.extra = extra or {}

    def key(self):
        return (self.asset, self.mode, round(self.x, 4), round(self.y, 4), round(self.scale, 4),
                round(self.rotation, 3), self.flip_h, self.flip_v)

    def __eq__(self, other):
        return isinstance(other, PhotoFill) and self.key() == other.key() \
            and self.extra == other.extra

    def __hash__(self):
        return hash(self.key())

    def __repr__(self):
        return f"PhotoFill({self.asset!r}, {self.mode!r})"

    def copy(self):
        return PhotoFill(self.asset, self.mode, self.x, self.y, self.scale, self.rotation,
                         self.flip_h, self.flip_v, self.avg, copy.deepcopy(self.extra))

    def with_changes(self, **changes):
        d = self.to_dict()
        d.update(changes)
        return PhotoFill.from_dict(d)

    def to_dict(self):
        d = {"type": "photo", "asset": self.asset, "mode": self.mode, "x": self.x, "y": self.y,
             "scale": self.scale, "rotation": self.rotation, "flip_h": self.flip_h,
             "flip_v": self.flip_v, "avg": self.avg}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        kw = {k: d[k] for k in cls.KNOWN if k in d and k != "type"}
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        return cls(extra=extra, **kw)


# Two special paints (7.17), not colors. Air is see-through: it shows the Levels under
# it, or, where they aren't shown, the next Level down faded. Void is a hole: the bare
# background. They belong to no palette and are stored as {"type": "air"} or
# {"type": "void"}.
AIR = "air"
VOID = "void"
SPECIAL_FILLS = (AIR, VOID)
SPECIAL_NAMES = {AIR: "Air", VOID: "Void"}


def is_special(fill):
    return isinstance(fill, str) and fill in SPECIAL_FILLS


def special_from_dict(d):
    """Air or Void from its file form, else None."""
    kind = d.get("type") if isinstance(d, dict) else None
    return kind if kind in SPECIAL_FILLS else None


def fill_color(fill):
    """A plain color standing in for a fill: the color itself, or a photo's average.
    Air and Void have no color of their own: None, as for no fill."""
    if isinstance(fill, PhotoFill):
        return fill.avg
    if is_special(fill):
        return None
    return fill


def fill_to_dict(fill):
    if isinstance(fill, PhotoFill):
        return fill.to_dict()
    if is_special(fill):
        return {"type": fill}
    return {"type": "color", "color": fill}


def photos_in_fill(fill):
    return [fill.asset] if isinstance(fill, PhotoFill) else []


def photo_reach(gap):
    """How far a photo hex's image reaches beyond the hex's edge on screen, in pixels.
    The gap band around a photo is at least a pixel wide, so it always shows: half
    the gap inside the hex, and for gaps under 2 pixels, the rest outside. Plus the
    rounding slack (see photo_render.screen_masks)."""
    outside = max(0.0, 1.0 - gap / 2.0) if gap else 0.0
    return outside + 1.0 / PHASE_STEP


def photo_box(cx, cy, size, pointy, gap=0.0):
    """Where a hex's photo image goes on screen, for a hex centered at (cx, cy).

    Returns (x, y, width, height, phase). The image has odd sides, just enough
    room for the hex and what it reaches beyond (photo_reach), and is drawn
    centered on the whole pixel (x, y), so nothing is left to Tk's rounding.
    `phase` is how far the true center lies from that pixel corner, in steps of
    1/PHASE_STEP pixel; the hex mask is drawn there, so photo hexes line up with
    the colored hexes around them."""
    reach = photo_reach(gap)
    side, corner = SQRT3 / 2 * size + reach, size + reach * 2 / SQRT3
    hw, hh = (side, corner) if pointy else (corner, side)
    w = 2 * math.ceil(hw) + 1
    h = 2 * math.ceil(hh) + 1
    x, y = math.floor(cx + 0.5), math.floor(cy + 0.5)
    phase = (round((cx - x) * PHASE_STEP), round((cy - y) * PHASE_STEP))
    return x, y, w, h, phase


# ---------------------------------------------------------------------------
# Storing photo files
# ---------------------------------------------------------------------------
def import_photo(path):
    """Read an image file with Pillow. Returns (name, png bytes, average color).

    The photo is turned upright, converted to RGB and shrunk to fit MAX_SIDE,
    so map files stay small. The name comes from the content, so the same photo
    is only ever stored once.
    """
    from PIL import Image, ImageOps

    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    data = buf.getvalue()
    r, g, b = im.resize((1, 1), Image.BOX).getpixel((0, 0))
    return photo_name(data), data, f"#{r:02x}{g:02x}{b:02x}"


def import_picture(path):
    """Read an image file for a picture icon with Pillow (15.14).
    Returns (name, png bytes, transparent), preserving alpha so see-through icons
    stay see-through. Shrunk to fit MAX_SIDE and named by its content."""
    from PIL import Image, ImageOps

    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGBA")
    im.thumbnail((MAX_SIDE, MAX_SIDE))
    lo, _hi = im.getchannel("A").getextrema()
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    data = buf.getvalue()
    return photo_name(data), data, lo < 255


def photo_name(data):
    return hashlib.sha1(data).hexdigest()[:16] + ".png"


class PhotoStore:
    """Finds photo bytes by name: first in the open map's embedded assets, then in
    the global photo folder."""

    def __init__(self, folder, doc_assets=None):
        self.folder = folder
        self.doc_assets = doc_assets  # a function returning the open map's assets dict

    def path(self, name):
        return os.path.join(self.folder, os.path.basename(name))

    def read(self, name):
        if self.doc_assets is not None:
            data = self.doc_assets().get(MAP_PREFIX + name)
            if data is not None:
                return data
        try:
            with open(self.path(name), "rb") as f:
                return f.read()
        except OSError:
            return None

    def write(self, name, data):
        """Keep a photo in the global folder (for palettes and photos you add)."""
        os.makedirs(self.folder, exist_ok=True)
        path = self.path(name)
        if not os.path.exists(path):
            tmp = path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
