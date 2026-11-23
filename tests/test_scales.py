"""Scales: the same land with ever smaller hexes. Small hexes nest in big ones,
show their big hex's paint and tags until they are given their own, and are saved
per Level and Scale."""

import json
import os
import tempfile
import unittest
import zipfile

from helpers import make_doc, three_scales
from hexmap import storage
from hexmap.hexmath import owner_hex, patch_hexes, patch_offsets
from hexmap.model import Document, GridSpec, TagError, starter_library
from hexmap.rules import Condition, Group, Rule
from hexmap.sheets import SURFACE


def reopen(d):
    path = os.path.join(tempfile.mkdtemp(), "scales.hexmap")
    storage.write_map(path, d)
    data, _ = storage.read_map(path)
    d2 = Document(starter_library())
    d2.load(data)
    return d2, path


def world():
    """A map with Stage 6's three Scales (new maps have one since 7.20)."""
    d = make_doc()
    d.new_map(GridSpec("Rectangle", True, 6, 5))
    return three_scales(d)


class NestingTest(unittest.TestCase):
    def test_every_big_hex_owns_the_same_number_of_small_hexes(self):
        for n in range(2, 12):
            self.assertEqual(len(patch_offsets(n)), n * n)
            for big in ((0, 0), (4, -3), (-7, 2)):
                small = patch_hexes(big, n)
                self.assertEqual(len(set(small)), n * n)
                self.assertTrue(all(owner_hex(h, n) == big for h in small))
                self.assertIn((big[0] * n, big[1] * n), small)   # its centre hex

    def test_patches_tile_without_gaps(self):
        n = 4
        seen = {}
        for q in range(-3, 4):
            for r in range(-3, 4):
                for h in patch_hexes((q, r), n):
                    self.assertNotIn(h, seen)
                    seen[h] = (q, r)
        # Every small hex near the middle belongs to exactly one of them.
        for q in range(-6, 7):
            for r in range(-6, 7):
                self.assertIn((q, r), seen)


class DiveTest(unittest.TestCase):
    def test_maps_from_stage_6_have_three_scales(self):
        # 7.20: new maps have one Scale; a map file without Scales has Stage 6's three.
        d = make_doc()
        self.assertEqual([s.name for s in d.scales], ["Base"])
        data = storage.dict_to_mapdata({"grid": {}, "cells": []})
        self.assertEqual([s.name for s in data.scales], ["World", "Region", "Local"])
        self.assertEqual([s.across for s in data.scales], [None, 5, 5])

    def test_dive_shows_the_big_hex_and_its_neighbours(self):
        d = world()
        middle = (1, 2)
        self.assertEqual(d.dive(middle), (SURFACE, 1, middle))
        self.assertEqual(d.sheet.scale, 1)
        self.assertEqual(len(d.focus_hexes()), 25)
        self.assertEqual(set(d.focus_hexes()), set(patch_hexes(middle, 5)))
        self.assertEqual(len(d.grid_order), 7 * 25)
        self.assertEqual(len(d.context_hexes()), 6 * 25)
        self.assertEqual(d.breadcrumb(), [(0, None), (1, middle)])
        self.assertEqual(d.scale_up(), middle)
        self.assertEqual(d.sheet.key, (SURFACE, 0))
        # A corner hex has fewer neighbours on the map, so fewer hexes around it.
        d.dive((0, 0))
        self.assertLess(len(d.grid_order), 7 * 25)
        self.assertTrue(all(d.hex_exists(1, h) for h in d.grid_order))

    def test_three_scales_deep_and_back(self):
        d = world()
        d.dive((2, 2))
        small = sorted(d.focus_hexes())[3]
        d.dive(small)
        self.assertEqual(d.sheet.scale, 2)
        self.assertEqual(d.breadcrumb(), [(0, None), (1, (2, 2)), (2, small)])
        self.assertFalse(d.can_dive(d.focus_hexes()[0]))   # Local is the smallest
        self.assertIsNone(d.dive(d.focus_hexes()[0]))
        self.assertEqual(d.scale_up(), small)
        self.assertEqual(d.sheet.key, (SURFACE, 1, (2, 2)))

    def test_levels_keep_the_scale_and_place(self):
        d = world()
        cave = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        d.dive((2, 2))
        d.show_level(cave)
        self.assertEqual(d.sheet.key, (cave, 1, (2, 2)))
        self.assertEqual(d.step_level(-1).id, SURFACE)
        self.assertEqual(d.sheet.key, (SURFACE, 1, (2, 2)))


class InheritTest(unittest.TestCase):
    def setUp(self):
        d = self.d = world()
        d.set_paint((2, 2), "#ff0000")
        d.assign_tag([(2, 2)], "t_village")
        d.dive((2, 2))
        self.small = sorted(d.focus_hexes())

    def test_small_hexes_show_their_big_hex(self):
        d, a = self.d, self.small[0]
        self.assertEqual(d.effective_fill(a), "#ff0000")
        self.assertEqual(d.fill_info(a), ("#ff0000", "inherited"))
        self.assertEqual(list(d.all_tags(a)), ["t_village"])
        self.assertEqual(d.tag_state(a, "t_village"), "inherited")
        self.assertIn(a, d.search("village"))
        self.assertEqual(d.cells, {})            # nothing stored for them
        around = next(iter(d.context_hexes()))
        self.assertEqual(d.effective_fill(around), None)

    def test_tagging_copies_the_big_hex_tags_first(self):
        d, a, b = self.d, self.small[0], self.small[1]
        d.assign_tag([a], "t_forest")
        self.assertEqual(d.cells[a].tags, ["t_village", "t_forest"])
        self.assertEqual(d.tag_state(a, "t_village"), "hand")
        # It no longer follows its big hex; the others still do.
        d.scale_up()
        d.unassign_tag([(2, 2)], "t_village")
        d.assign_tag([(2, 2)], "t_town")
        d.dive((2, 2))
        self.assertEqual(list(d.all_tags(a)), ["t_village", "t_forest"])
        self.assertEqual(list(d.all_tags(b)), ["t_town"])

    def test_untagging_an_inherited_tag_leaves_the_hex_untagged(self):
        d, a = self.d, self.small[0]
        d.unassign_tag([a], "t_village")
        self.assertEqual(list(d.all_tags(a)), [])
        self.assertEqual(d.cells[a].own, ["tags"])
        d.undo()
        self.assertEqual(list(d.all_tags(a)), ["t_village"])

    def test_paint_erase_clear_and_inherit_again(self):
        d, a, b, c = self.d, self.small[0], self.small[1], self.small[2]
        d.set_paint(a, "#0000ff")
        self.assertEqual(d.fill_info(a), ("#0000ff", "paint"))
        self.assertTrue(d.set_paint(b, None))           # erasing a red one makes it blank
        self.assertIsNone(d.effective_fill(b))
        self.assertFalse(d.set_paint(b, None))          # already blank
        d.set_paint(c, None)
        d.inherit_again([c])
        self.assertEqual(d.effective_fill(c), "#ff0000")
        d.clear_paint()                                 # the hexes on show inherit again
        self.assertEqual(d.effective_fill(a), "#ff0000")
        self.assertEqual(d.effective_fill(b), "#ff0000")
        d.undo()
        self.assertEqual(d.effective_fill(a), "#0000ff")

    def test_two_scales_down_and_changes_above_reach_below(self):
        d = self.d
        mid = self.small[4]
        d.set_paint(mid, "#00ff00")
        d.dive(mid)
        local = d.focus_hexes()[0]
        self.assertEqual(d.effective_fill(local), "#00ff00")
        self.assertEqual(list(d.all_tags(local)), ["t_village"])   # from two Scales up
        d.scale_up()
        d.scale_up()
        d.set_paint((2, 2), "#ffff00")
        d.dive((2, 2))
        d.dive(mid)
        self.assertEqual(d.effective_fill(local), "#00ff00")  # its Region hex has paint
        d.scale_up()
        d.inherit_again([mid])
        d.dive(mid)
        self.assertEqual(d.effective_fill(local), "#ffff00")

    def test_undo_comes_back_to_the_scale(self):
        d, a = self.d, self.small[0]
        d.set_paint(a, "#0000ff")
        d.scale_up()
        d.undo()
        self.assertEqual(d.sheet.key, (SURFACE, 1, (2, 2)))
        self.assertEqual(d.effective_fill(a), "#ff0000")

    def test_no_auto_expand_below_the_top(self):
        d = self.d
        d.begin("Paint", kind="paint")
        self.assertIsNone(d.expand_near(d.grid_order[0], 100))
        d.commit()

    def test_rules_run_on_each_scale(self):
        d = world()
        coast = d.create_tag("coast", scope="map")
        d.assign_tag([(2, 2)], "t_ocean")
        d.set_rules([Rule(name="Shore", when=Group("and", [
            Condition("tag", "t_ocean", negate=True), Condition("neighbors", "t_ocean")]),
            add=coast)])
        self.assertIn((3, 2), d.auto)
        d.dive((3, 2))
        # On the Region Scale only the small hexes next to ocean ones are coast.
        shore = {h for h in d.grid_order if coast in d.all_tags(h)}
        self.assertTrue(shore)
        self.assertLess(len(shore), 25)
        for h in shore:
            self.assertNotIn("t_ocean", d.all_tags(h))
            self.assertEqual(owner_hex(h, 5) != (2, 2), True)


class ScaleEditTest(unittest.TestCase):
    def test_add_rename_resize_and_remove(self):
        d = world()
        k = d.add_scale("Site", 4)
        self.assertEqual((k, d.scales[k].name, d.scales[k].across), (3, "Site", 4))
        d.rename_scale(1, "Province")
        self.assertTrue(d.set_across(1, 3))
        d.dive((2, 2))
        self.assertEqual(len(d.focus_hexes()), 9)
        d.set_paint(d.focus_hexes()[0], "#ff0000")
        with self.assertRaises(TagError):
            d.set_across(1, 6)           # its hexes would land in other big hexes
        d.scale_up()
        d.remove_scale()                 # Site, empty
        d.dive((2, 2))
        d.dive(d.focus_hexes()[0])
        self.assertEqual(d.sheet.scale, 2)
        d.remove_scale()                 # Local, on screen: back to the Province
        self.assertEqual(d.sheet.scale, 1)
        self.assertEqual(len(d.scales), 2)
        d.remove_scale()                 # Province with its painted hex
        self.assertEqual(d.sheet.scale, 0)
        self.assertEqual(d.layers.get((SURFACE, 1)), {})
        d.undo()
        self.assertEqual(len(d.scales), 2)
        self.assertEqual(len(d.layers[(SURFACE, 1)]), 1)
        with self.assertRaises(TagError):
            d.remove_scale()
            d.remove_scale()


class FileTest(unittest.TestCase):
    def test_smaller_scales_saved_and_reopened(self):
        d = world()
        cave = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        d.dive((2, 2))
        a = d.focus_hexes()[0]
        d.set_paint(a, "#0000ff")
        d.assign_tag([a], "t_forest")
        d.show_level(cave)
        d.set_paint(a, "#00ff00")
        d.rename_scale(2, "Village")
        d2, path = reopen(d)
        self.assertEqual([s.name for s in d2.scales], ["World", "Region", "Village"])
        d2.dive((2, 2))
        self.assertEqual(d2.cells[a].paint, "#0000ff")
        self.assertEqual(d2.cells[a].tags, ["t_forest"])
        d2.show_level(cave)
        self.assertEqual(d2.cells[a].paint, "#00ff00")
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json"))
        self.assertEqual(raw["cells"], [])
        surface = next(lv for lv in raw["levels"] if lv.get("surface"))
        self.assertEqual(surface["sheets"][0]["scale"], 1)
        self.assertEqual(raw["scales"][2], {"name": "Village", "across": 5})

    def test_plain_map_writes_neither_key(self):
        d = world()
        d.dive((2, 2))
        raw = storage.map_to_dict(d)
        self.assertNotIn("levels", raw)
        self.assertNotIn("scales", raw)

    def test_own_flags_are_saved(self):
        d = world()
        d.set_paint((2, 2), "#ff0000")
        d.dive((2, 2))
        a = d.focus_hexes()[0]
        d.set_paint(a, None)
        d2, _ = reopen(d)
        d2.dive((2, 2))
        self.assertEqual(d2.cells[a].own, ["paint"])
        self.assertIsNone(d2.effective_fill(a))

    def test_orientation_flip_keeps_small_hexes_in_their_big_hex(self):
        d = world()
        d.dive((2, 3))
        a = d.focus_hexes()[7]
        offset = (a[0] - 10, a[1] - 15)
        d.set_paint(a, "#ff0000")
        d.scale_up()
        remap = d.set_grid(GridSpec("Rectangle", False, 6, 5))
        big = remap((2, 3))
        moved = (big[0] * 5 + offset[0], big[1] * 5 + offset[1])
        self.assertEqual(d.layers[(SURFACE, 1)][moved].paint, "#ff0000")
        self.assertEqual(owner_hex(moved, 5), big)

    def test_links_on_smaller_scales(self):
        d = world()
        cave = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        d.dive((2, 2))
        a = d.focus_hexes()[0]
        d.add_link(((SURFACE, 1), a), ((cave, 1), a))
        self.assertEqual(d.sheet_key_for((cave, 1), a), (cave, 1, (2, 2)))
        d2, _ = reopen(d)
        d2.dive((2, 2))
        # 7.18: links are Link values; their far ends are what matters here.
        self.assertEqual([link.end for link in d2.links(a)], [((cave, 1), a)])
        d2.remove_scale()          # Local: the Region link stays
        self.assertEqual([link.end for link in d2.links(a)], [((cave, 1), a)])


if __name__ == "__main__":
    unittest.main()
