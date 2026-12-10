"""Photo images for the canvas (Pillow + ImageTk), with caching.

Without Pillow nothing here is used: hexes with photo fills show the photo's
average color instead.
"""

from collections import OrderedDict

from .. import deps
from ..photos import photo_box

CACHE_SIZE = 6000   # per-hex photo images kept (tiled photos need one per hex)


class PhotoCache:
    def __init__(self, store):
        self.store = store
        self._sources = {}
        self._hexes = OrderedDict()
        self._prepared = {}
        self._masks = {}
        self._thumbs = {}
        self._available = None

    @property
    def available(self):
        if self._available is None:
            self._available = deps.pillow_available()
        return self._available

    def reset(self):
        """Forget everything (after Pillow is installed, or another map opens)."""
        self._available = None
        self._sources.clear()
        self._hexes.clear()
        self._prepared.clear()
        self._masks.clear()
        self._thumbs.clear()

    def source(self, name):
        """The photo as a Pillow image, or None if it can't be found."""
        if name not in self._sources:
            data = self.store.read(name)
            img = None
            if data is not None:
                from ..photo_render import open_photo
                try:
                    img = open_photo(data)
                except (OSError, ValueError):
                    img = None
            self._sources[name] = img
        return self._sources[name]

    def hex_image(self, fill, size, pointy, gap, center, world=None):
        """A Tk image of the photo for one hex centered at `center` on the canvas, and
        where to draw it: (image, x, y), to be drawn centered on the whole pixel
        (x, y). Cropped photos look alike in every hex, so hexes share images (one
        per sub-pixel position). Tiled photos differ by position: `world` is the hex
        center relative to hex (0, 0), and each piece is cached so panning reuses it.
        Returns None when the photo can't be shown."""
        if not self.available:
            return None
        src = self.source(fill.asset)
        if src is None:
            return None
        size = round(size, 3)
        x, y, w, h, phase = photo_box(center[0], center[1], size, pointy, gap)
        tiled = fill.mode == "tile"
        spot = (round(world[0], 1), round(world[1], 1)) if tiled else None
        key = (fill.key(), size, pointy, gap, phase, spot)
        img = self._hexes.get(key)
        if img is not None:
            self._hexes.move_to_end(key)
            return img, x, y
        from PIL import ImageTk
        from ..photo_render import PreparedTile, screen_crop, screen_masks, screen_tile
        mkey = (size, pointy, gap, phase)
        masks = self._masks.get(mkey)
        if masks is None:
            if len(self._masks) > 400:
                self._masks.clear()
            masks = self._masks[mkey] = screen_masks(size, pointy, gap, w, h, phase)
        if tiled:
            pkey = (fill.key(), size)
            prep = self._prepared.get(pkey)
            if prep is None:
                prep = self._prepared[pkey] = PreparedTile(src, fill, size)
                while len(self._prepared) > 16:
                    self._prepared.pop(next(iter(self._prepared)))
            offset = (center[0] - x, center[1] - y)
            img = ImageTk.PhotoImage(screen_tile(prep, world, size, masks, offset))
        else:
            img = ImageTk.PhotoImage(screen_crop(src, fill, size, pointy, masks, phase))
        self._hexes[key] = img
        while len(self._hexes) > CACHE_SIZE:
            self._hexes.popitem(last=False)
        return img, x, y

    def thumb(self, fill, px):
        """A small hexagonal thumbnail for swatches and lists."""
        if not self.available:
            return None
        key = (fill.asset, fill.mode, px)
        if key not in self._thumbs:
            src = self.source(fill.asset)
            if src is None:
                return None
            from PIL import ImageTk
            from ..photo_render import render_crop
            plain = fill.with_changes(x=0, y=0, rotation=0, scale=1, flip_h=False, flip_v=False)
            self._thumbs[key] = ImageTk.PhotoImage(render_crop(src, plain, px * 0.48, True))
        return self._thumbs[key]
