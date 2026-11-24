import importlib.util
import io
import os
import shutil
import tempfile
import unittest
import zipfile

from helpers import make_doc

from hexmap import storage
from hexmap.model import Document, TagError, starter_library
from hexmap.palettes import BUILTIN_PALETTES, DEFAULT_PALETTE, Palette, Swatch, parse_fill
from hexmap.photos import MAP_PREFIX, PhotoFill, PhotoStore, fill_color, fill_to_dict

HAS_PIL = importlib.util.find_spec("PIL") is not None


def photo(name="aaaa.png", mode="crop", **kw):
    return PhotoFill(name, mode, avg="#336699", **kw)


class FillTest(unittest.TestCase):
    def test_photo_fill_values(self):
        f = photo(x=0.2, rotation=-30, scale=50)
        self.assertEqual(f.rotation, 330)
        self.assertEqual(f.scale, 8.0)
        self.assertEqual(PhotoFill.from_dict(f.to_dict()), f)
        self.assertEqual(f.with_changes(x=0.5).x, 0.5)
        self.assertEqual(f.x, 0.2, "with_changes leaves the original alone")
        self.assertEqual(fill_color(f), "#336699")
        self.assertEqual(fill_color("#ffffff"), "#ffffff")
        self.assertEqual(parse_fill(fill_to_dict(f)), f)
        self.assertEqual(parse_fill({"type": "color", "color": "#ABCDEF"}), "#abcdef")
        self.assertIsNone(parse_fill({"type": "gradient"}))
        self.assertEqual(len({photo(), photo()}), 1, "fills can key caches and groups")

    def test_painting_and_filling_with_photos(self):
        d = make_doc()
        d.set_paint((0, 0), photo())
        self.assertEqual(d.fill_info((0, 0)), (photo(), "paint"))
        painted = d.flood_fill((1, 0), photo("bbbb.png", "tile"))
        self.assertNotIn((0, 0), painted, "the fill stops at a different fill")
        self.assertEqual(d.cells[(5, 5)].paint.mode, "tile")
        d.update_photo_paint([(5, 5), (0, 0)], {"scale": 2.0})
        self.assertEqual(d.cells[(5, 5)].paint.scale, 2.0)
        self.assertEqual(d.cells[(0, 0)].paint.scale, 2.0)
        d.undo()
        self.assertEqual(d.cells[(5, 5)].paint.scale, 1.0)

    def test_tag_photo_beats_color_and_is_inherited(self):
        d = make_doc(looks=True)
        d.update_tag("t_forest", photo=photo("trees.png"))
        d.assign_tag([(0, 0)], "t_forest")
        self.assertEqual(d.fill_info((0, 0)), (photo("trees.png"), "t_forest"))
        child = d.create_tag("pine wood", "t_forest", "map")
        d.assign_tag([(1, 0)], child)
        self.assertEqual(d.fill_info((1, 0))[1], "t_forest")
        d.update_tag("t_forest", photo=None)
        self.assertEqual(d.effective_fill((0, 0)), d.tags["t_forest"].color)


class PaletteModelTest(unittest.TestCase):
    def setUp(self):
        self.doc = make_doc()

    def test_builtins(self):
        names = [p.name for p in BUILTIN_PALETTES]
        # 8.08: Terrain & Biomes first (the default), the old Default is Basic.
        # 9.11: the Underground pair after Muted Terrain.
        self.assertEqual(names, ["Terrain & Biomes", "Muted Terrain", "Underground",
                                 "Muted Underground", "Basic", "Political"])
        self.assertEqual(len(BUILTIN_PALETTES[4].swatches), 12, "the original 12 colors")
        with self.assertRaises(TagError):
            self.doc.add_swatch(DEFAULT_PALETTE, "#000000")

    def test_custom_palettes_with_undo(self):
        d = self.doc
        pid = d.duplicate_palette("pal_terrain")
        pal = d.palette(pid)
        self.assertEqual(pal.name, "Terrain & Biomes copy")
        self.assertEqual(len(pal.swatches), len(d.palette("pal_terrain").swatches))
        self.assertNotEqual(pal.swatches[0].id, d.palette("pal_terrain").swatches[0].id)
        sid = d.add_swatch(pid, photo(), "grass photo")
        d.add_swatch(pid, "#123456")
        self.assertEqual(pal.swatches[-2].label(), "grass photo")
        self.assertEqual(Swatch("#123456").label(), "#123456")
        d.move_swatch(pid, sid, -1)
        self.assertEqual(pal.swatches[-3].id, sid)
        d.update_swatch(pid, sid, photo(mode="tile"), "grass tiles")
        self.assertEqual(pal.swatches[-3].fill.mode, "tile")
        d.rename_palette(pid, "My terrain")
        d.remove_swatch(pid, sid)
        d.delete_palette(pid)
        self.assertIsNone(d.palette(pid))
        d.undo()
        self.assertEqual(d.palette(pid).name, "My terrain")
        d.undo()
        self.assertIn(sid, [s.id for s in d.palette(pid).swatches])

    def test_palettes_travel_with_the_map(self):
        d = self.doc
        pid = d.create_palette("Kingdoms of Ash")
        d.add_swatch(pid, "#aa3300", "Ashfall")
        other = d.create_palette("Not used here")
        d.use_palette(pid)
        d.map_palettes.discard(other)
        data = storage.dict_to_mapdata(storage.map_to_dict(d))
        self.assertEqual([p.name for p in data.palettes], ["Kingdoms of Ash"])
        fresh = Document(starter_library())
        fresh.load(data)
        pal = fresh.palette(pid)
        self.assertEqual(pal.scope, "map", "from another computer: kept with the map")
        self.assertEqual(fresh.active_palette, pid)
        self.assertEqual(fresh.global_palettes_for_save(), [])
        fresh.promote_palette(pid)
        self.assertEqual([p.id for p in fresh.global_palettes_for_save()], [pid])
        same = Document(starter_library(), palettes=d.global_palettes_for_save())
        same.load(data)
        self.assertEqual(same.palette(pid).scope, "global")


class PhotoStorageTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_maps_embed_used_photos_and_drop_unused(self):
        d = make_doc()
        store = PhotoStore(os.path.join(self.dir, "photos"), lambda: d.assets)
        store.write("used.png", b"used-bytes")
        store.write("palette.png", b"palette-bytes")
        store.write("tag.png", b"tag-bytes")
        d.set_paint((0, 0), photo("used.png"))
        pid = d.create_palette("P")
        d.add_swatch(pid, photo("palette.png"))
        d.update_tag("t_desert", photo=photo("tag.png"))
        d.assign_tag([(1, 1)], "t_desert")
        d.assets = {MAP_PREFIX + "stale.png": b"old", "assets/future/thing.bin": b"keep"}
        p = os.path.join(self.dir, "m.hexmap")
        missing = storage.write_map(p, d, store.read)
        self.assertEqual(missing, [])
        with zipfile.ZipFile(p) as zf:
            names = set(zf.namelist())
            self.assertEqual(zf.read(MAP_PREFIX + "used.png"), b"used-bytes")
        self.assertTrue({MAP_PREFIX + n for n in ("used.png", "palette.png", "tag.png")} <= names)
        self.assertNotIn(MAP_PREFIX + "stale.png", names, "photos no longer used are dropped")
        self.assertIn("assets/future/thing.bin", names, "files from newer versions stay")
        # Another computer has no photo folder: the map's own copies are used.
        data, _ = storage.read_map(p)
        other = Document(starter_library())
        other.load(data)
        other_store = PhotoStore(os.path.join(self.dir, "empty"), lambda: other.assets)
        self.assertEqual(other_store.read("used.png"), b"used-bytes")
        d.set_paint((2, 2), photo("lost.png"))
        self.assertEqual(storage.write_map(p, d, store.read), ["lost.png"])

    def test_palette_files(self):
        pal = Palette("pal_x", "Swamp kit", [Swatch(photo("moss.png"), "moss"), Swatch("#335533")])
        p = os.path.join(self.dir, "kit.hexpalette")
        storage.export_palette(p, pal, lambda name: b"moss-bytes")
        got, photos = storage.import_palette(p)
        self.assertEqual(got.name, "Swamp kit")
        self.assertEqual(photos, {"moss.png": b"moss-bytes"})
        self.assertEqual(got.swatches[0].fill, photo("moss.png"))
        d = make_doc()
        pid = d.add_palette(got)
        self.assertEqual(d.palette(pid).scope, "global")
        lib = storage.PaletteLibraryFile(os.path.join(self.dir, "palettes.json"))
        lib.save(d.global_palettes_for_save())
        loaded, notice = storage.PaletteLibraryFile(lib.path).load()
        self.assertIsNone(notice)
        self.assertEqual(loaded[0].swatches[1].fill, "#335533")
        with open(os.path.join(self.dir, "bad.hexpalette"), "w") as f:
            f.write("nope")
        with self.assertRaises(storage.MapFileError):
            storage.import_palette(os.path.join(self.dir, "bad.hexpalette"))


@unittest.skipUnless(HAS_PIL, "Pillow is not installed")
class PhotoRenderTest(unittest.TestCase):
    def setUp(self):
        from PIL import Image, ImageDraw
        self.src = Image.linear_gradient("L").resize((200, 150)).convert("RGB")
        ImageDraw.Draw(self.src).rectangle((20, 20, 80, 60), fill=(255, 0, 0))

    def test_import_photo(self):
        from PIL import Image
        from hexmap.photos import import_photo
        path = os.path.join(tempfile.mkdtemp(), "big.png")
        Image.new("RGB", (2400, 1200), (10, 200, 30)).save(path)
        name, data, avg = import_photo(path)
        self.assertTrue(name.endswith(".png"))
        with Image.open(io.BytesIO(data)) as im:
            self.assertEqual(max(im.size), 1024, "big photos are shrunk")
        self.assertEqual(avg, "#0ac81e")
        self.assertEqual(import_photo(path)[0], name, "same content, same name")

    def test_crop_is_hex_shaped(self):
        from hexmap.photo_render import render_crop
        img = render_crop(self.src, photo(rotation=30, scale=1.2), 40, True)
        self.assertEqual(img.size, (70, 80))
        self.assertEqual(img.getpixel((0, 0))[3], 0, "corners are transparent")
        self.assertEqual(img.getpixel((35, 40))[3], 255)

    # Photo hexes on screen sit on top of colored hexes, which Tk draws with an
    # outline in the background color to make the gap. A photo image covers its
    # hex: the photo inside, a band at least a pixel wide in the background color
    # around it. These check the masks wherever a hex falls between pixels.
    CASES = [(pointy, size, gap, shift) for pointy in (True, False)
             for size, gap in ((20.9, 2), (17.37, 2), (11.6, 1), (33.25, 0))
             for shift in ((0.0, 0.0), (0.37, 0.81), (0.5, 0.5), (-0.2, 0.45))]

    def _cluster(self, size, pointy, shift):
        """A hex and its six neighbors: [(hex, canvas center)], hex (0, 0) first."""
        from hexmap.hexmath import hex_neighbors, hex_to_pixel
        out = []
        for q, r in [(0, 0)] + list(hex_neighbors((0, 0))):
            x, y = hex_to_pixel(q, r, size, pointy)
            out.append(((q, r), (100 + shift[0] + x, 100 + shift[1] + y)))
        return out

    def _covered(self, center, size, pointy, gap):
        """The screen pixels under a hex's photo image (photo and gap), and under the
        photo itself, with the image placed as the renderer places it."""
        from hexmap.photo_render import screen_masks
        from hexmap.photos import photo_box
        x, y, w, h, phase = photo_box(center[0], center[1], size, pointy, gap)
        x0, y0 = x - w // 2, y - h // 2
        outer, ring = screen_masks(size, pointy, gap, w, h, phase)

        def pixels(mask):
            return {(x0 + i, y0 + j) for j in range(h) for i in range(w) if mask.getpixel((i, j))}
        image = pixels(outer)
        return image, image - (pixels(ring) if ring is not None else set())

    def test_screen_masks_follow_the_hex_outline(self):
        import math
        from hexmap.hexmath import SQRT3
        from hexmap.photos import PHASE_STEP
        for pointy, size, gap, shift in self.CASES:
            cx, cy = self._cluster(size, pointy, shift)[0][1]
            outer, inner = self._covered((cx, cy), size, pointy, gap)
            reach = max(0, 1 - gap / 2) if gap else 0   # the gap band is at least a pixel
            slack = 1.5 / PHASE_STEP + 0.01
            start = 0 if pointy else 30
            normals = [(math.cos(math.radians(start + 60 * k)),
                        math.sin(math.radians(start + 60 * k))) for k in range(6)]
            for px in range(int(cx - size) - 2, int(cx + size) + 3):
                for py in range(int(cy - size) - 2, int(cy + size) + 3):
                    u, v = px + 0.5 - cx, py + 0.5 - cy
                    d = max(nx * u + ny * v for nx, ny in normals) - SQRT3 / 2 * size
                    for got, inset in ((outer, -reach), (inner, gap / 2)):
                        if abs(d + inset) > slack:   # rounding to 1/PHASE_STEP pixel
                            self.assertEqual((px, py) in got, d + inset < 0,
                                             (pointy, size, gap, shift, (px, py), inset))

    def test_neighboring_photo_hexes_meet_with_an_even_gap(self):
        import math
        for pointy, size, gap, shift in self.CASES:
            hexes = self._cluster(size, pointy, shift)
            cov = [self._covered(c, size, pointy, gap) for _, c in hexes]
            mx, my = hexes[0][1]
            # Together the images cover everything around the middle hex, so the
            # colored polygons underneath never show.
            union = set().union(*(outer for outer, _ in cov))
            around = {(px, py) for px in range(int(mx - size), int(mx + size))
                      for py in range(int(my - size), int(my + size))}
            self.assertFalse(around - union, (pointy, size, gap, shift))
            if not gap:
                continue
            ring = cov[0][0] - cov[0][1]
            for (_, (nx, ny)), (_, inner) in zip(hexes[1:], cov[1:]):
                self.assertFalse(cov[0][1] & inner, "photos never touch")
                between = {(math.floor(mx + (nx - mx) * t / 200),
                            math.floor(my + (ny - my) * t / 200)) for t in range(1, 200)}
                self.assertTrue(between - cov[0][1] - inner,
                                f"a gap is left between neighbors {(pointy, size, gap, shift)}")
                self.assertTrue(between & ring, "next to a colored hex, the photo's own band "
                                f"leaves a gap {(pointy, size, gap, shift)}")

    def test_tiled_pieces_line_up_on_screen(self):
        from hexmap.photo_render import PreparedTile, render_tile, screen_masks, screen_tile
        from hexmap.photos import photo_box
        from hexmap.hexmath import hex_to_pixel
        f = photo(mode="tile", x=0.3, y=-0.2, scale=1.3, rotation=25, flip_h=True)
        for pointy in (True, False):
            size, shift = 21.3, (0.37, 0.81)
            hexes = self._cluster(size, pointy, shift)
            origin = (100 + shift[0], 100 + shift[1])
            whole = render_tile(self.src, f, (0, 0, 200, 200), origin, size,
                                [[(0, 0), (200, 0), (200, 200), (0, 200)]])
            prep = PreparedTile(self.src, f, size)
            worst = 0
            for (q, r), (cx, cy) in hexes:
                x, y, w, h, phase = photo_box(cx, cy, size, pointy, 2)
                masks = screen_masks(size, pointy, 2, w, h, phase)
                piece = screen_tile(prep, hex_to_pixel(q, r, size, pointy), size, masks,
                                    (cx - x, cy - y))
                for j in range(0, h, 3):
                    for i in range(0, w, 3):
                        a = piece.getpixel((i, j))
                        if masks[0].getpixel((i, j)) and not masks[1].getpixel((i, j)):
                            b = whole.getpixel((x - w // 2 + i, y - h // 2 + j))
                            worst = max(worst, max(abs(m - n) for m, n in zip(a[:3], b[:3])))
            self.assertLessEqual(worst, 3, "each piece shows its part of one texture")

    def test_tiles_join_up_across_regions(self):
        from hexmap.photo_render import render_tile
        f = photo(mode="tile", x=0.3, y=-0.2, scale=1.3, rotation=25, flip_h=True)
        whole = [[(0, 0), (400, 0), (400, 300), (0, 300)]]
        big = render_tile(self.src, f, (0, 0, 400, 300), (100, 80), 30, whole)
        part = render_tile(self.src, f, (150, 100, 60, 60), (100, 80), 30,
                           [[(150, 100), (210, 100), (210, 160), (150, 160)]])
        for u, v in [(160, 110), (180, 140), (205, 155)]:
            a, b = big.getpixel((u, v)), part.getpixel((u - 150, v - 100))
            self.assertLessEqual(max(abs(x - y) for x, y in zip(a[:3], b[:3])), 2)


if __name__ == "__main__":
    unittest.main()
