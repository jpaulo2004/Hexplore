import os
import shutil
import tempfile
import unittest

from helpers import make_doc

from hexmap import storage
from hexmap.icon_palettes import BUILTIN_ICON_PALETTES
from hexmap.icons import (SHAPES, Icon, clip_convex, hex_corners, hit_test, icon_contours,
                          inverse, keyhole, transformer, unit_contours)
from hexmap.model import Document, starter_library


def inside_hex(p, cx, cy, size, pointy):
    corners = hex_corners(cx, cy, size, pointy)
    for i in range(6):
        (ax, ay), (bx, by) = corners[i], corners[(i + 1) % 6]
        if (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax) < -1e-6:
            return False
    return True


class IconGeometryTest(unittest.TestCase):
    def test_every_shape_has_geometry(self):
        for key, _ in SHAPES:
            contours = unit_contours(key)
            if key == "text":
                self.assertEqual(contours, [])
                continue
            self.assertTrue(contours and all(len(c) >= 3 for c in contours), key)
            for c in contours:
                self.assertTrue(all(-1.06 <= x <= 1.06 and -1.06 <= y <= 1.06 for x, y in c), key)
        self.assertEqual(len(unit_contours("ring")), 2, "the ring has a hole")

    def test_transform_and_inverse(self):
        icon = Icon(shape="star", x=0.2, y=-0.3, scale=1.5, rotation=37, flip_h=True)
        f = transformer(icon, 100, 80, 40)
        for p in [(0.3, -0.7), (1, 1), (-0.5, 0.2)]:
            x, y = f(p)
            u, v = inverse(icon, 100, 80, 40, x, y)
            self.assertAlmostEqual(u, p[0], places=6)
            self.assertAlmostEqual(v, p[1], places=6)
        self.assertEqual(f((0, 0)), (100 + 0.2 * 40, 80 - 0.3 * 40))

    def test_rotation_is_clockwise_on_screen(self):
        icon = Icon(shape="arrow", rotation=90)
        x, y = transformer(icon, 0, 0, 10)((1, 0))  # the arrow tip
        self.assertAlmostEqual(x, 0, places=6)
        self.assertGreater(y, 0, "90 degrees turns a right-pointing arrow downward")

    def test_clip_to_hex(self):
        icon = Icon(shape="circle", scale=4, clip=True)
        for pointy in (True, False):
            contours = icon_contours(icon, 50, 50, 20, pointy)
            self.assertTrue(contours)
            for p in contours[0]:
                self.assertTrue(inside_hex(p, 50, 50, 20, pointy), p)
        unclipped = icon_contours(Icon(shape="circle", scale=4), 50, 50, 20, True)
        self.assertFalse(all(inside_hex(p, 50, 50, 20, True) for p in unclipped[0]))
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertEqual(clip_convex(square, [(20, 20), (30, 20), (30, 30)]), [])

    def test_keyhole_and_hit_test(self):
        ring = icon_contours(Icon(shape="ring"), 0, 0, 10, True)
        self.assertEqual(len(keyhole(ring)), len(ring[0]) + len(ring[1]) + 2)
        icon = Icon(shape="square", x=0.5, rotation=45)
        self.assertTrue(hit_test(icon, 0, 0, 20, 10, 0))
        self.assertFalse(hit_test(icon, 0, 0, 20, -10, -10))

    def test_dict_round_trip_and_ranges(self):
        icon = Icon(shape="text", text="Keep", rotation=-30, scale=99, opacity=2, extra={"z": 1})
        self.assertEqual(icon.rotation, 330)
        self.assertEqual(icon.scale, 6.0)
        self.assertEqual(icon.opacity, 1.0)
        again = Icon.from_dict(icon.to_dict())
        self.assertEqual(again, icon)
        self.assertEqual(again.extra, {"z": 1})
        self.assertEqual(Icon.from_dict({"shape": "nonsense"}).shape, "circle")

    def test_built_in_icons_are_generic_shapes(self):
        # 8.09: the starter presets live on in the built-in icon palettes.
        shapes = {i.shape for p in BUILTIN_ICON_PALETTES for i in p.icons}
        for needed in ("circle", "square", "triangle", "diamond", "hexagon", "star", "plus", "x",
                       "ring", "crescent", "arrow", "line", "text"):
            self.assertIn(needed, shapes)


class IconModelTest(unittest.TestCase):
    def setUp(self):
        self.doc = make_doc(looks=True)

    def test_place_edit_reorder_remove_with_undo(self):
        d = self.doc
        star = d.palette_icon("p_star")
        [(h, a)] = d.place_icon([(1, 1)], star)
        [(_, b)] = d.place_icon([(1, 1)], d.palette_icon("p_circle"), at=(0.3, -0.2))
        cell = d.cells[(1, 1)]
        self.assertEqual([i.id for i in cell.icons], [a, b])
        self.assertEqual(cell.icons[0].link, "p_star")
        self.assertEqual((cell.icons[1].x, cell.icons[1].y), (0.3, -0.2))
        d.update_icons([(h, a)], {"rotation": 30, "fill": "#123456"})
        self.assertEqual(d.find_icon(h, a)[1].rotation, 30)
        d.move_icon(h, a, 1)
        self.assertEqual([i.id for i in d.cells[h].icons], [b, a])
        d.remove_icons([(h, b)])
        self.assertEqual(len(d.cells[h].icons), 1)
        for _ in range(5):
            d.undo()
        self.assertNotIn((1, 1), d.cells)
        for _ in range(5):
            d.redo()
        self.assertEqual([i.id for i in d.cells[h].icons], [a])

    def test_typing_merges_and_drags_are_one_step(self):
        d = self.doc
        [(h, a)] = d.place_icon([(0, 0)], d.palette_icon("p_text"))
        for t in ("I", "Ir", "Iron"):
            d.update_icons([(h, a)], {"text": t}, merge_key=("text", a))
        d.seal_history()
        d.begin("Move icon")
        for x in (0.1, 0.2, 0.3):
            d.update_icons([(h, a)], {"x": x})
        d.commit()
        d.undo()
        self.assertEqual(d.find_icon(h, a)[1].x, 0.0)
        self.assertEqual(d.find_icon(h, a)[1].text, "Iron")
        d.undo()
        self.assertEqual(d.find_icon(h, a)[1].text, "A")

    def test_edit_scopes(self):
        d = self.doc
        hexes = [(0, 0), (1, 0), (2, 0)]
        placed = d.place_icon(hexes, d.palette_icon("p_star"))
        d.place_icon([(3, 0)], d.palette_icon("p_circle"))
        d.assign_tag([(1, 0)], "t_city")
        h, a = placed[0]
        self.assertEqual(d.icon_targets(h, a, "hex"), [(h, a)])
        self.assertEqual(len(d.icon_targets(h, a, "copies")), 3, "circle isn't a copy")
        tagged = d.icon_targets(h, a, "tags", ["t_settlement"])
        self.assertEqual({x for x, _ in tagged}, {(0, 0), (1, 0)},
                         "tagged hexes (by inheritance) plus the icon being edited")
        d.update_icons(d.icon_targets(h, a, "copies"), {"scale": 2})
        self.assertTrue(all(d.cells[x].icons[0].scale == 2 for x in hexes))
        d.undo()
        self.assertTrue(all(d.cells[x].icons[0].scale == 1 for x in hexes))

    def test_tag_icon_visual_is_separate_from_color(self):
        d = self.doc
        d.update_tag("t_settlement", icon=Icon(shape="square"), advanced=True)
        d.assign_tag([(0, 0)], "t_forest")
        d.assign_tag([(0, 0)], "t_city")
        self.assertEqual(d.fill_info((0, 0))[1], "t_forest", "forest supplies the color")
        icon, src = d.tag_icon_info((0, 0))
        self.assertEqual((icon.shape, src), ("square", "t_settlement"), "inherited icon")
        d.update_tag("t_forest", icon=Icon(shape="triangle"), advanced=True)
        top = [t for t in d.priority if t in ("t_forest", "t_settlement")][0]
        self.assertEqual(d.tag_icon_info((0, 0))[1], top, "highest supplying tag wins")
        d.set_priority(["t_settlement"] + [t for t in d.priority if t != "t_settlement"])
        self.assertEqual(d.tag_icon_info((0, 0))[1], "t_settlement")
        d.update_tag("t_settlement", icon=None)
        self.assertEqual(d.tag_icon_info((0, 0))[1], "t_forest")

    def test_icons_saved_to_a_palette(self):
        # 8.09: what saving a preset did, into an icon palette ("My icons").
        d = self.doc
        [(h, a)] = d.place_icon([(0, 0)], d.palette_icon("p_star"), at=(0.4, 0.4))
        d.update_icons([(h, a)], {"fill": "#00ff00"})
        pal, iid = d.save_icon_to_palette(d.find_icon(h, a)[1], "Green star")
        p = d.palette_icon(iid)
        self.assertEqual((p.name, p.fill, p.x, p.link), ("Green star", "#00ff00", 0.0, None))
        self.assertEqual(d.icon_palette(pal).name, "My icons")
        with self.assertRaises(Exception):
            d.remove_palette_icon("ipal_shapes", "p_star")   # built-in icons stay
        d.update_palette_icon(pal, iid, {"name": "Lime star"})
        d.remove_palette_icon(pal, iid)
        self.assertIsNone(d.palette_icon(iid))
        d.undo()
        self.assertEqual(d.palette_icon(iid).name, "Lime star")


class IconStorageTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_icons_round_trip_in_map_file(self):
        d = make_doc()
        d.update_tag("t_city", icon=Icon(shape="square", fill="#e57373", shadow=True),
                     advanced=True)
        d.assign_tag([(0, 0)], "t_city")
        [(h, a)] = d.place_icon([(0, 0)], d.palette_icon("p_text"), at=(0, 0.5))
        d.update_icons([(h, a)], {"text": "Ironhold", "clip": True, "rotation": 15})
        p = os.path.join(self.dir, "m.hexmap")
        storage.write_map(p, d)
        data, _ = storage.read_map(p)
        d2 = Document(d.library_tags_for_save())  # the same library, as on the same computer
        d2.load(data)
        self.assertEqual(storage.map_json_bytes(d), storage.map_json_bytes(d2))
        icon = d2.cells[(0, 0)].icons[0]
        self.assertEqual((icon.text, icon.clip, icon.rotation, icon.link),
                         ("Ironhold", True, 15, "p_text"))
        other = Document([])
        other.load(data)
        self.assertEqual(other.tag_icon_info((0, 0))[0].shape, "square",
                         "the map carries the tag icon to another computer")

    def test_icon_palette_file(self):
        # 8.09: user_data/icon_palettes.json (it was icon_library.json's presets).
        p = os.path.join(self.dir, "user_data", "icon_palettes.json")
        lib = storage.IconPaletteFile(p)
        self.assertEqual(lib.load(), ([], None, False))
        d = Document(starter_library())
        d.save_icon_to_palette(Icon(shape="ring", fill="#ff0000"), "Red ring")
        lib.save(d.global_icon_palettes_for_save())
        [pal], notice, write_back = storage.IconPaletteFile(p).load()
        self.assertIsNone(notice)
        self.assertFalse(write_back)
        self.assertEqual([x.name for x in pal.icons], ["Red ring"])
        with open(p, "w") as f:
            f.write("{oops")
        palettes, notice, _ = storage.IconPaletteFile(p).load()
        self.assertEqual(palettes, [])
        self.assertIn("could not be read", notice)


if __name__ == "__main__":
    unittest.main()
