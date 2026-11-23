"""Levels: the stack of sheets one map is made of. Each Level has its own hexes and
rule tags; the grid, tags, rules and undo history are shared; files keep the Surface
where older versions look for it."""

import json
import os
import tempfile
import unittest
import zipfile

from helpers import Recorder, make_doc
from hexmap import storage
from hexmap.model import (EDIT_LEVELS, Document, EditBlocked, GridSpec, TagError,
                          starter_library)
from hexmap.rules import Condition, Group, Rule
from hexmap.sheets import SURFACE


def reopen(d):
    path = os.path.join(tempfile.mkdtemp(), "levels.hexmap")
    storage.write_map(path, d)
    data, _ = storage.read_map(path)
    d2 = Document(starter_library())
    d2.load(data)
    return d2, path


def three_levels():
    d = make_doc()
    d.new_map(GridSpec("Rectangle", True, 8, 6))
    sky = d.add_level("Sky", 0)
    cave = d.add_level("Caves", len(d.levels))
    d.show_level(SURFACE)
    return d, sky, cave


class StackTest(unittest.TestCase):
    def test_new_map_has_only_the_surface(self):
        d = make_doc()
        self.assertEqual([lv.id for lv in d.levels], [SURFACE])
        self.assertEqual(d.sheet.level, SURFACE)
        self.assertIs(d.cells, d.layers[(SURFACE, 0)])

    def test_add_order_and_stepping(self):
        d, sky, cave = three_levels()
        self.assertEqual([lv.name for lv in d.levels], ["Sky", "Surface", "Caves"])
        self.assertEqual(d.step_level(1).id, cave)
        self.assertIsNone(d.step_level(1))           # already at the bottom
        self.assertEqual(d.sheet.level, cave)
        d.step_level(-1)
        self.assertEqual(d.step_level(-1).id, sky)
        self.assertIsNone(d.step_level(-1))

    def test_each_level_has_its_own_hexes(self):
        d, sky, cave = three_levels()
        d.set_paint((1, 1), "#ff0000")
        d.show_level(cave)
        self.assertNotIn((1, 1), d.cells)
        self.assertEqual(d.effective_fill((1, 1)), None)
        d.set_paint((1, 1), "#0000ff")
        d.assign_tag([(2, 2)], "t_forest")
        d.show_level(SURFACE)
        self.assertEqual(d.effective_fill((1, 1)), "#ff0000")
        self.assertNotIn((2, 2), d.cells)
        self.assertEqual(d.layers[(cave, 0)][(1, 1)].paint, "#0000ff")

    def test_undo_brings_the_level_back_on_screen(self):
        d, sky, cave = three_levels()
        d.show_level(cave)
        d.set_paint((3, 3), "#00ff00")
        d.show_level(SURFACE)
        rec = Recorder(d)
        d.undo()
        self.assertEqual(d.sheet.level, cave)
        self.assertNotIn((3, 3), d.cells)
        self.assertTrue(any(ch.sheet for ch in rec.changes))
        self.assertIn((3, 3), rec.cells())
        d.show_level(sky)
        d.redo()
        self.assertEqual(d.sheet.level, cave)
        self.assertEqual(d.effective_fill((3, 3)), "#00ff00")

    def test_rename_move_delete_and_undo(self):
        d, sky, cave = three_levels()
        self.assertTrue(d.rename_level(cave, "Deep caves"))
        self.assertEqual(d.level(cave).name, "Deep caves")
        self.assertTrue(d.move_level(cave, -1))
        self.assertEqual([lv.id for lv in d.levels], [sky, cave, SURFACE])
        d.show_level(cave)
        d.set_paint((0, 0), "#123456")
        d.delete_level(cave)
        self.assertIsNone(d.level(cave))
        self.assertEqual(d.sheet.level, SURFACE)     # the one below came on screen
        d.undo()
        self.assertEqual(d.level(cave).name, "Deep caves")
        d.show_level(cave)
        self.assertEqual(d.effective_fill((0, 0)), "#123456")
        d.undo()   # the paint
        d.undo()   # the move
        d.undo()   # the rename
        self.assertEqual([lv.name for lv in d.levels], ["Sky", "Surface", "Caves"])

    def test_surface_stays_and_undoing_add_leaves_it(self):
        d, sky, cave = three_levels()
        with self.assertRaises(TagError):
            d.delete_level(SURFACE)
        d.show_level(cave)
        d.undo()   # the Caves are taken back while on screen
        self.assertIsNone(d.level(cave))
        self.assertEqual(d.sheet.level, SURFACE)

    def test_level_edits_are_paint_only(self):
        d, sky, cave = three_levels()
        d.permits = lambda kind: kind != EDIT_LEVELS
        with self.assertRaises(EditBlocked):
            d.add_level("Nope", 0)
        with self.assertRaises(EditBlocked):
            d.rename_level(sky, "Clouds")
        d.show_level(cave)   # switching is not an edit
        self.assertEqual(d.sheet.level, cave)


class SharedTest(unittest.TestCase):
    def test_deleting_a_tag_reaches_every_level(self):
        d, sky, cave = three_levels()
        d.assign_tag([(1, 1)], "t_forest")
        d.show_level(cave)
        d.assign_tag([(2, 2)], "t_forest")
        d.show_level(SURFACE)
        self.assertEqual(d.tag_usage("t_forest"), 2)
        self.assertFalse(d.can_remove_from_map("t_forest"))
        d.delete_tag("t_forest")
        self.assertNotIn((2, 2), d.layers[(cave, 0)])
        d.undo()
        self.assertEqual(d.layers[(cave, 0)][(2, 2)].tags, ["t_forest"])

    def test_rules_run_per_level_and_catch_up(self):
        d, sky, cave = three_levels()
        coast = d.create_tag("coast", scope="map")
        d.assign_tag([(1, 1)], "t_ocean")
        d.show_level(cave)
        d.assign_tag([(4, 4)], "t_ocean")
        d.show_level(SURFACE)
        # The rule arrives while the Caves are away: they work it out when shown.
        d.set_rules([Rule(name="Shore", when=Group("and", [
            Condition("tag", "t_ocean", negate=True), Condition("neighbors", "t_ocean")]),
            add=coast)])
        self.assertIn((2, 1), d.auto)
        self.assertNotIn((5, 4), d.auto)
        d.show_level(cave)
        self.assertIn((5, 4), d.auto)
        self.assertNotIn((2, 1), d.auto)
        self.assertEqual(d.all_tags((5, 4)), (coast,))

    def test_grid_growth_is_shared(self):
        d, sky, cave = three_levels()
        before = set(d.grid_order)
        d.show_level(cave)
        d.begin("Paint", kind="paint")
        d.expand_near((0, 0), 100)
        d.set_paint((0, 0), "#ff0000")
        d.commit()
        grown = set(d.grid_order)
        self.assertTrue(grown > before)
        d.show_level(sky)
        self.assertEqual(set(d.grid_order), grown)
        d.undo()
        self.assertEqual(d.sheet.level, cave)
        self.assertEqual(set(d.grid_order), before)

    def test_orientation_flip_moves_every_level(self):
        d, sky, cave = three_levels()
        d.show_level(cave)
        d.set_paint((3, 4), "#ff0000")
        d.show_level(SURFACE)
        remap = d.set_grid(GridSpec("Rectangle", False, 8, 6))
        self.assertEqual(d.layers[(cave, 0)][remap((3, 4))].paint, "#ff0000")


class StackFillsTest(unittest.TestCase):
    """Stage 6's ghost colors, kept for the stack of Levels (7.16)."""

    def test_level_fills_come_from_the_other_level(self):
        from helpers import classic_looks
        from hexmap.photos import PhotoFill
        d, sky, cave = three_levels()
        classic_looks(d)   # forest has a color
        d.set_paint((1, 1), "#ff0000")
        d.set_paint((2, 2), PhotoFill("p.png", avg="#336699"))
        d.assign_tag([(3, 3)], "t_forest")
        d.show_level(cave)
        self.assertEqual(d.level_fills(SURFACE),
                         {(1, 1): "#ff0000", (2, 2): "#336699", (3, 3): "#3e8a45"})
        self.assertEqual(d.sheet.level, cave)    # still on the Caves
        self.assertEqual(d.cells, {})


def ends(links):
    """The far ends of Links (7.18 made links values with a way and a marker)."""
    return [link.end for link in links]


class LinkTest(unittest.TestCase):
    def test_links_go_both_ways_and_undo(self):
        d, sky, cave = three_levels()
        a, b = ((SURFACE, 0), (2, 2)), ((cave, 0), (3, 3))
        self.assertTrue(d.add_link(a, b))
        self.assertFalse(d.add_link(b, a))           # already linked
        self.assertEqual(ends(d.links((2, 2))), [b])
        self.assertEqual(ends(d.layers[(cave, 0)][(3, 3)].links), [a])
        self.assertEqual(d.next_undo().kind, "details")
        d.undo()
        self.assertEqual(d.links((2, 2)), [])
        self.assertNotIn((3, 3), d.layers[(cave, 0)])
        d.redo()
        d.remove_link(b, a)
        self.assertEqual(d.links((2, 2)), [])
        with self.assertRaises(TagError):
            d.add_link(a, a)    # 7.18: the same Level is fine, the same hex isn't

    def test_deleting_a_level_drops_its_links(self):
        d, sky, cave = three_levels()
        a, b = ((SURFACE, 0), (2, 2)), ((cave, 0), (3, 3))
        d.add_link(a, b)
        d.add_link(a, ((sky, 0), (2, 2)))
        d.delete_level(cave)
        self.assertEqual(ends(d.links((2, 2))), [((sky, 0), (2, 2))])
        d.undo()
        self.assertEqual(ends(d.links((2, 2))), [b, ((sky, 0), (2, 2))])

    def test_links_saved_and_moved_with_the_grid(self):
        d, sky, cave = three_levels()
        a, b = ((SURFACE, 0), (2, 3)), ((cave, 0), (5, 1))
        d.add_link(a, b)
        d2, path = reopen(d)
        self.assertEqual(ends(d2.links((2, 3))), [b])
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json"))
        saved = raw["cells"][0]["links"][0]
        self.assertEqual((saved["level"], saved["q"], saved["r"]), (cave, 5, 1))
        remap = d2.set_grid(GridSpec("Rectangle", False, 8, 6))
        self.assertEqual(ends(d2.links(remap((2, 3)))), [((cave, 0), remap((5, 1)))])
        self.assertEqual(ends(d2.layers[(cave, 0)][remap((5, 1))].links),
                         [((SURFACE, 0), remap((2, 3)))])


class FileTest(unittest.TestCase):
    def test_levels_saved_and_reopened(self):
        d, sky, cave = three_levels()
        d.set_paint((1, 1), "#ff0000")
        d.show_level(cave)
        d.set_paint((2, 2), "#0000ff")
        d.assign_tag([(2, 2)], "t_forest")
        d.rename_level(sky, "Sky islands")
        d2, path = reopen(d)
        self.assertEqual([lv.name for lv in d2.levels], ["Sky islands", "Surface", "Caves"])
        self.assertEqual(d2.sheet.level, SURFACE)
        self.assertEqual(d2.effective_fill((1, 1)), "#ff0000")
        d2.show_level(cave)
        self.assertEqual(d2.cells[(2, 2)].paint, "#0000ff")
        self.assertEqual(d2.cells[(2, 2)].tags, ["t_forest"])
        # The Surface stays in "cells", where a Stage 5 build finds it.
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json"))
        self.assertEqual([(c["q"], c["r"]) for c in raw["cells"]], [(1, 1)])
        self.assertEqual(raw["version"], 2)
        self.assertEqual(raw["levels"][1], {"id": SURFACE, "name": "Surface", "surface": True})

    def test_saving_from_another_level_keeps_the_surface_in_cells(self):
        d, sky, cave = three_levels()
        d.set_paint((1, 1), "#ff0000")
        d.show_level(cave)
        d2, _ = reopen(d)
        self.assertEqual(d2.cells[(1, 1)].paint, "#ff0000")

    def test_one_level_map_has_no_levels_key(self):
        d = make_doc()
        d.set_paint((1, 1), "#ff0000")
        self.assertNotIn("levels", storage.map_to_dict(d))

    def test_unknown_keys_on_a_level_ride_along(self):
        d, sky, cave = three_levels()
        raw = storage.map_to_dict(d)
        raw["levels"][0]["future"] = {"x": 1}
        data = storage.dict_to_mapdata(raw)
        d2 = Document(starter_library())
        d2.load(data)
        self.assertEqual(storage.map_to_dict(d2)["levels"][0]["future"], {"x": 1})

    def test_photos_on_other_levels_are_saved(self):
        from hexmap.photos import PhotoFill
        d, sky, cave = three_levels()
        d.show_level(cave)
        d.set_paint((1, 1), PhotoFill("abc.png"))
        d.show_level(SURFACE)
        self.assertIn("abc.png", d.photo_refs())


if __name__ == "__main__":
    unittest.main()
