"""Image layers on the map's canvas (8.15, 8.16).

Each image is drawn in square tiles of TILE map pixels, only those near the canvas,
so a big picture zoomed in costs no more than the screen it fills. A tile is the
picture moved, scaled and turned for the zoom on screen (kept in a cache, so panning
back or painting doesn't make it again), with an alpha that lets it show as much as
the Levels drawn above it leave it, hex by hex (Renderer.image_cover). The tiles sit
over the hexes' colors and photos and under their icons, labels and outlines (the
"images" layer, render.OVERLAY_LAYERS), bottom image first.

Without Pillow an image shows as a dashed outline (of the part its crop leaves, 11.10)
with its name and a note.
"""

import math
import time
from collections import OrderedDict

from .. import deps
from ..images import NO_CROP, UNIT, crop_box

TILE = 256       # a tile's side, in map pixels
MARGIN = 128     # tiles this far past the canvas are drawn ahead of a pan
KEEP = 3 * TILE  # tiles further away than this are let go
CACHE = 160      # moved and scaled tiles kept
CROPS = 6        # cropped pictures kept (11.10)
SLICE = 0.008    # seconds of drawing tiles ahead of a pan between two pan steps
CUT_AWAY = 0.35  # in crop mode, how strongly the part a crop cuts away shows (11.11)
OUTLINE = "#9aa4b5"


class ImageTiles:
    def __init__(self, renderer, read):
        """`read(asset)` gives a stored picture's bytes, or None."""
        self.r = renderer
        self.read = read
        self._available = None
        self._mips = OrderedDict()     # (asset, crop) -> Mips, or None if it can't be read
        self._cache = OrderedDict()    # tile key -> (tile, coverage), or None (empty)
        self.drawn = {}                # (image id, i, j) -> (canvas item or None, photo)
        self.masks = {}                # (image id, i, j) -> the tile's mask (_mask)
        self.order = []                # the ids of the images drawn, bottom first
        self.missing = set()           # assets that couldn't be read
        self._queue = []               # tiles to draw soon, off the canvas: (image id, ij)
        self._job = None
        self._preview = None           # the photo of a handle drag's preview (8.16)
        # Crop mode (11.11): the image being cropped (its tiles aren't drawn; the whole
        # picture is, as one image), and that picture worked out for the view on screen.
        self.cropping = None
        self._crop_base = None         # (key, rect asked for, (x0, y0, bright, dim) or None)
        self._crop_photo = None
        self._crop_last = None         # the crop last put together
        self._crop_args = None         # (layer, crop) last shown, for a pan

    @property
    def available(self):
        if self._available is None:
            self._available = deps.pillow_available()
        return self._available

    def reset(self):
        """Forget everything (after Pillow is installed, or another map opens)."""
        self._available = None
        self._mips.clear()
        self._cache.clear()
        self.missing.clear()

    # ------------------------------------------------------------ what to draw
    def entries(self):
        """The images to draw on the Scale on screen, bottom first (see
        Document.image_stack); not the one in crop mode, drawn whole by crop_preview."""
        return [e for e in self.r.doc.image_stack() if e[0].id != self.cropping]

    def px_per_hex(self):
        """Map pixels per hex of the base Scale (images are placed in those), on the
        Scale on screen."""
        doc, view = self.r.doc, self.r.view
        return UNIT * view.size / doc.hex_size_of(doc.sheet.scale)

    def mips_of(self, asset, crop=NO_CROP):
        """A stored picture ready to draw (image_render.Mips), or None if it can't be
        read. With a crop (11.10), only the part it leaves: a cropped image is drawn and
        kept as a smaller one would be. Whole pictures are kept until reset; the last
        CROPS cropped ones as well."""
        key = (asset, tuple(crop))
        if key in self._mips:
            self._mips.move_to_end(key)
            return self._mips[key]
        data = self.read(asset)
        mips = None
        if data is not None:
            from ..image_render import Mips, open_image
            try:
                picture = open_image(data)
                if crop != NO_CROP:
                    picture = picture.crop(crop_box(picture.size, crop))
                mips = Mips(picture)
            except (OSError, ValueError):
                mips = None
        self._mips[key] = mips
        if mips is None:
            self.missing.add(asset)
        else:
            self.missing.discard(asset)
        cropped = [k for k in self._mips if k[1] != NO_CROP]
        for k in cropped[:max(0, len(cropped) - CROPS)]:
            del self._mips[k]
        return mips

    def _wanted(self, layer):
        """The tiles of an image near the canvas: [(i, j)]."""
        from ..image_render import bbox, corners_px
        r = self.r
        f = self.px_per_hex()
        x0, y0, x1, y1 = bbox(corners_px(layer, f))
        sx0, sy0, sx1, sy1 = r._screen_rect(MARGIN)
        x0, y0, x1, y1 = max(x0, sx0), max(y0, sy0), min(x1, sx1), min(y1, sy1)
        shown = self._shown_box()
        if shown is not None:   # below the base, only under the hexes on screen
            x0, y0 = max(x0, shown[0]), max(y0, shown[1])
            x1, y1 = min(x1, shown[2]), min(y1, shown[3])
        if x1 <= x0 or y1 <= y0:
            return []
        return [(i, j) for j in range(math.floor(y0 / TILE), math.floor(y1 / TILE) + 1)
                for i in range(math.floor(x0 / TILE), math.floor(x1 / TILE) + 1)]

    def _shown_box(self):
        """Below the base Scale, the map-pixel box of the hexes on screen; else None
        (the image shows past the map's edge too)."""
        doc, view = self.r.doc, self.r.view
        if doc.sheet.scale <= 0:
            return None
        key = (id(doc.sheet), len(doc.view_set), view.size, view.pointy)
        if getattr(self, "_box_key", None) != key:
            from ..hexmath import hex_to_pixel
            pts = [hex_to_pixel(h[0], h[1], view.size, view.pointy) for h in doc.view_set]
            if pts:
                s = view.size
                self._box = (min(p[0] for p in pts) - s, min(p[1] for p in pts) - s,
                             max(p[0] for p in pts) + s, max(p[1] for p in pts) + s)
            else:
                self._box = (0, 0, 0, 0)
            self._box_key = key
        return self._box

    # ------------------------------------------------------------ drawing
    def redraw(self):
        """Draw every image again (after a zoom, another Scale, or an image changed)."""
        self._redraw()
        if self.cropping is not None and self._crop_args is not None and self.available:
            self.crop_preview(*self._crop_args)

    def _redraw(self):
        r, c = self.r, self.r.canvas
        c.delete("images")
        self._crop_photo = None   # its canvas item went too
        self.drawn = {}
        self.masks = {}
        self._queue = []
        r._filled.discard("images")
        entries = self.entries()
        self.order = [layer.id for layer, _op, _below in entries]
        if not entries:
            return
        if not self.available:
            self._outlines(entries)
            return
        for entry in entries:
            for ij in self._wanted(entry[0]):
                self._draw_tile(entry, ij)
        if self.drawn:
            r._place("images")

    def _outlines(self, entries):
        """Without Pillow: each image's outline, its name and a note."""
        r, c = self.r, self.r.canvas
        f = self.px_per_hex()
        ox, oy = r.view.origin
        for layer, _op, _below in entries:
            pts = []
            for x, y in layer.corners():
                pts += [x * f + ox, y * f + oy]
            c.create_polygon(pts, fill="", outline=OUTLINE, dash=(6, 4), width=2,
                             tags=("world", "images"))
            c.create_text(layer.x * f + ox, layer.y * f + oy, fill=OUTLINE,
                          text=f"{layer.name}\nInstall Pillow to see this image",
                          justify="center", font=r.fonts.ui, tags=("world", "images"))
        r._place("images")

    def _tile_source(self, layer, ij):
        """The moved and scaled picture for one tile, and its coverage: (tile, cover),
        or None where the picture isn't."""
        r = self.r
        f = self.px_per_hex()
        key = (layer.id, layer.asset, layer.place, layer.crop, round(r.view.size, 4),
               r.doc.sheet.scale, ij)
        if key in self._cache:
            self._cache.move_to_end(key)
            return self._cache[key]
        mips = self.mips_of(layer.asset, layer.crop)
        got = None
        if mips is not None:
            from ..image_render import transformed
            src = mips.pick(layer.width * f)
            tile, cover = transformed(src, layer, f, ij[0] * TILE, ij[1] * TILE, TILE, TILE)
            got = (tile, cover) if cover.getbbox() else None
        self._cache[key] = got
        while len(self._cache) > CACHE:
            self._cache.popitem(last=False)
        return got

    def _gaps(self, below):
        """Under the working Level the grid's gaps show over the picture: their width,
        else 0."""
        r = self.r
        return r.gap_width() if r.show_gaps and below <= r.work_index() else 0

    def _mask(self, entry, ij):
        """How much of the image shows in a tile, hex by hex (Renderer.image_cover)."""
        from ..image_render import cover_mask
        below = entry[2]
        r = self.r
        x0, y0 = ij[0] * TILE, ij[1] * TILE
        size = r.view.size
        background = 0 if r.doc.sheet.scale > 0 else 255
        gaps = self._gaps(below)
        values = []
        for h in r.hexes_in(x0 - size, y0 - size, x0 + TILE + size, y0 + TILE + size):
            v = int(255 * r.image_cover(h, below) + 0.5)
            if v != background or gaps:
                values.append((h, v))
        return cover_mask(TILE, TILE, x0, y0, background, values, size, r.view.pointy, gaps)

    def _compose(self, entry, ij, mask=None):
        """The tile's image to draw, or None where nothing of it shows. Its mask is
        made afresh unless given, and kept for later changes to a few hexes."""
        from ..image_render import compose
        got = self._tile_source(entry[0], ij)
        key = (entry[0].id, *ij)
        if got is None:
            self.masks.pop(key, None)
            return None
        if mask is None:
            mask = self._mask(entry, ij)
        self.masks[key] = mask
        if mask.getbbox() is None:
            return None
        return compose(got[0], got[1], mask, entry[1])

    def _draw_tile(self, entry, ij, tag=None, pil=None):
        """Draw one tile (`pil`, the composed tile, if already made)."""
        from PIL import ImageTk
        layer = entry[0]
        if pil is None:
            pil = self._compose(entry, ij)
        if pil is None:
            self.drawn[(layer.id, *ij)] = (None, None)
            return
        photo = ImageTk.PhotoImage(pil)
        ox, oy = self.r.view.origin
        tags = ("world", "images", f"img:{layer.id}") + ((tag,) if tag else ())
        item = self.r.canvas.create_image(ij[0] * TILE + ox, ij[1] * TILE + oy, anchor="nw",
                                          image=photo, tags=tags)
        self.drawn[(layer.id, *ij)] = (item, photo)

    def _slot_new(self, iid, tag):
        """Put an image's new tiles (canvas tag `tag`) in their place: under the images
        above it that have tiles, else at the top of the images layer."""
        r, c = self.r, self.r.canvas
        for other in self.order[self.order.index(iid) + 1:]:
            if c.find_withtag(f"img:{other}"):
                c.tag_lower(tag, f"img:{other}")
                r._filled.add("images")
                break
        else:
            r._place("images", tag)
        c.dtag(tag, tag)

    # ------------------------------------------------------------ panning
    def extend(self):
        """After a pan: draw the tiles that came near the canvas, let far ones go."""
        if self.cropping is not None and self._crop_args is not None and self.available:
            self.crop_preview(*self._crop_args)   # worked out again past its margin
        if not self.order or not self.available:
            return
        r = self.r
        entries = self.entries()
        if [e[0].id for e in entries] != self.order:
            self.redraw()
            return
        x0, y0, x1, y1 = r._screen_rect(KEEP)
        for key in [k for k in self.drawn
                    if not (x0 <= (k[1] + 0.5) * TILE <= x1 and y0 <= (k[2] + 0.5) * TILE <= y1)]:
            item, _photo = self.drawn.pop(key)
            self.masks.pop(key, None)
            if item is not None:
                r.canvas.delete(item)
        # Tiles on the canvas are drawn now; those still in the margin a moment
        # later, between pan steps (_drain), so a pan step stays quick.
        sx0, sy0, sx1, sy1 = r._screen_rect(0)
        queued = set(self._queue)
        for entry in entries:
            iid = entry[0].id
            for ij in self._wanted(entry[0]):
                if (iid, *ij) in self.drawn or (iid, ij) in queued:
                    continue
                x, y = ij[0] * TILE, ij[1] * TILE
                if x < sx1 and x + TILE > sx0 and y < sy1 and y + TILE > sy0:
                    self._draw_tile(entry, ij, "images-new")
                else:
                    self._queue.append((iid, ij))
            if r.canvas.find_withtag("images-new"):
                self._slot_new(iid, "images-new")
        if self._queue and self._job is None:
            self._job = r.canvas.after(1, self._drain)

    def _drain(self):
        """Draw queued tiles for a short while, then let the next pan step in."""
        self._job = None
        entries = {e[0].id: e for e in self.entries()}
        x0, y0, x1, y1 = self.r._screen_rect(KEEP)
        end = time.perf_counter() + SLICE
        while self._queue and time.perf_counter() < end:
            iid, ij = self._queue.pop(0)
            x, y = (ij[0] + 0.5) * TILE, (ij[1] + 0.5) * TILE
            if (iid not in entries or (iid, *ij) in self.drawn
                    or not (x0 <= x <= x1 and y0 <= y <= y1)):
                continue
            self._draw_tile(entries[iid], ij, "images-new")
            if self.r.canvas.find_withtag("images-new"):
                self._slot_new(iid, "images-new")
        if self._queue:
            self._job = self.r.canvas.after(1, self._drain)

    # ------------------------------------------------------------ dragging (8.16)
    def slide(self, iid, dx, dy):
        """Move an image's drawn tiles by (dx, dy) canvas pixels while it is dragged."""
        self.r.canvas.move(f"img:{iid}", dx, dy)

    def preview(self, layer):
        """While a corner or the knob is dragged: the image at its new place as one
        picture over the canvas, at its opacity, without the hexes hiding any of it
        (quick enough to follow the pointer); its tiles hide until the drop."""
        r, c = self.r, self.r.canvas
        c.itemconfigure(f"img:{layer.id}", state="hidden")
        c.delete("img-preview")
        self._preview = None
        mips = self.mips_of(layer.asset, layer.crop) if self.available else None
        if mips is None:
            return
        from PIL import Image, ImageTk
        from ..image_render import bbox, compose, corners_px, transformed
        f = self.px_per_hex()
        x0, y0, x1, y1 = bbox(corners_px(layer, f))
        sx0, sy0, sx1, sy1 = r._screen_rect(0)
        x0, y0 = int(max(x0, sx0)), int(max(y0, sy0))
        x1, y1 = int(min(x1, sx1)) + 1, int(min(y1, sy1)) + 1
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        tile, cover = transformed(mips.pick(layer.width * f), layer, f, x0, y0, x1 - x0,
                                  y1 - y0)
        opacity = r.doc.image_view(layer.id).opacity / 100.0
        full = Image.new("L", tile.size, 255)
        self._preview = ImageTk.PhotoImage(compose(tile, cover, full, opacity))
        ox, oy = r.view.origin
        c.create_image(x0 + ox, y0 + oy, anchor="nw", image=self._preview,
                       tags=("world", "images", "img-preview"))
        r._place("images", "img-preview")

    def end_preview(self):
        self.r.canvas.delete("img-preview")
        self._preview = None

    # ------------------------------------------------------------ crop mode (11.11)
    def start_crop(self, iid):
        """Crop mode: the image's tiles go; crop_preview draws it whole instead."""
        self.cropping = iid
        self._crop_base = None
        self.redraw()

    def end_crop(self):
        self.cropping = None
        self._crop_base = self._crop_photo = self._crop_last = self._crop_args = None
        self.r.canvas.delete("img-crop")
        self.redraw()

    def crop_preview(self, layer, crop):
        """In crop mode: the whole picture over the canvas (the part on screen and a
        margin), at the image's opacity, with the part `crop` cuts away dimmed
        (CUT_AWAY). The picture is worked out once for the view (again after a zoom, or
        a pan past the margin), and put together again only when the crop changes. It
        shows above the other images while cropping."""
        r, c = self.r, self.r.canvas
        self._crop_args = (layer, crop)
        mips = self.mips_of(layer.asset) if self.available else None
        if mips is None:
            return
        from PIL import Image, ImageDraw, ImageTk
        from ..image_render import bbox, compose, corners_px, transformed
        from ..images import NO_CROP
        whole = layer.copy()
        whole.set_crop(NO_CROP)
        f = self.px_per_hex()
        key = (whole.place, round(f, 6), r.doc.image_view(layer.id).opacity)
        base = self._crop_base
        vx0, vy0, vx1, vy1 = r._screen_rect(0)
        if base is None or base[0] != key or not (
                base[1][0] <= vx0 and base[1][1] <= vy0 and vx1 <= base[1][2]
                and vy1 <= base[1][3]):
            want = r._screen_rect(MARGIN)
            x0, y0, x1, y1 = bbox(corners_px(whole, f))
            x0, y0 = int(max(x0, want[0])), int(max(y0, want[1]))
            x1, y1 = int(min(x1, want[2])) + 1, int(min(y1, want[3])) + 1
            c.delete("img-crop")
            self._crop_photo = None
            if x1 - x0 < 2 or y1 - y0 < 2:
                self._crop_base = (key, want, None)
                return
            tile, cover = transformed(mips.pick(whole.width * f), whole, f, x0, y0,
                                      x1 - x0, y1 - y0)
            opacity = r.doc.image_view(layer.id).opacity / 100.0
            full = Image.new("L", tile.size, 255)
            base = self._crop_base = (key, want, (x0, y0, compose(tile, cover, full, opacity),
                                                  compose(tile, cover, full,
                                                          opacity * CUT_AWAY)))
        elif self._crop_photo is not None and self._crop_last == crop:
            return   # nothing changed (a pan inside the margin)
        if base[2] is None:
            return
        x0, y0, bright, dim = base[2]
        shown = whole.copy()
        shown.set_crop(crop)
        inside = Image.new("L", bright.size, 0)
        ImageDraw.Draw(inside).polygon([(x - x0, y - y0) for x, y in corners_px(shown, f)],
                                       fill=255)
        pil = Image.composite(bright, dim, inside)
        self._crop_last = crop
        if self._crop_photo is None:
            self._crop_photo = ImageTk.PhotoImage(pil)
            ox, oy = r.view.origin
            c.create_image(x0 + ox, y0 + oy, anchor="nw", image=self._crop_photo,
                           tags=("world", "images", "img-crop"))
        else:
            self._crop_photo.paste(pil)
        r._place("images", "img-crop")

    # ------------------------------------------------------------ changes
    def update_hexes(self, hexes):
        """Hexes of the working Level changed: the tiles of images under it there let
        the picture through again as much as they now do."""
        if not self.drawn or not self.available:
            return
        r = self.r
        work = r.work_index()
        size = r.view.size
        from ..hexmath import hex_to_pixel
        from ..image_render import draw_hexes
        touched = {}   # tile -> the changed hexes reaching into it
        for h in hexes:
            if h not in r.doc.view_set:
                continue
            x, y = hex_to_pixel(h[0], h[1], size, r.view.pointy)
            for i in range(math.floor((x - size) / TILE), math.floor((x + size) / TILE) + 1):
                for j in range(math.floor((y - size) / TILE), math.floor((y + size) / TILE) + 1):
                    touched.setdefault((i, j), []).append(h)
        for entry in self.entries():
            below = entry[2]
            if below > work:   # over the working Level: its paint doesn't hide it
                continue
            for ij, changed in touched.items():
                key = (entry[0].id, *ij)
                if key not in self.drawn:
                    continue
                mask = self.masks.get(key)
                if mask is not None:   # draw just the changed hexes again
                    mask = mask.copy()
                    draw_hexes(mask, ij[0] * TILE, ij[1] * TILE,
                               [(h, int(255 * r.image_cover(h, below) + 0.5)) for h in changed],
                               size, r.view.pointy, self._gaps(below))
                self._recompose(entry, ij, mask)

    def restack(self):
        """Opacities, eyes or the working Level changed: every tile again, or every
        image again if which images are drawn changed."""
        entries = self.entries()
        if [e[0].id for e in entries] != self.order:
            self.redraw()
            return
        if not self.available:
            return
        for entry in entries:
            for key in [k for k in self.drawn if k[0] == entry[0].id]:
                self._recompose(entry, key[1:])

    def _recompose(self, entry, ij, mask=None):
        key = (entry[0].id, *ij)
        item, photo = self.drawn[key]
        pil = self._compose(entry, ij, mask)
        c = self.r.canvas
        if pil is None:
            if item is not None:
                c.delete(item)
            self.drawn[key] = (None, None)
            return
        if item is not None and photo.width() == pil.width and photo.height() == pil.height:
            photo.paste(pil)
            return
        if item is not None:
            c.delete(item)
        self._draw_tile(entry, ij, "images-new", pil)
        self._slot_new(entry[0].id, "images-new")

