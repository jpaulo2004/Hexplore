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


if __name__ == "__main__":
    unittest.main()
