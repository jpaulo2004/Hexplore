import unittest

from helpers import Recorder, make_doc

from hexmap.model import SCOPE_LIBRARY, SCOPE_MAP, MapData, Tag, TagError


class TagTreeTest(unittest.TestCase):
    def setUp(self):
        self.doc = make_doc()

    def test_paths_and_ancestors(self):
        d = self.doc
        self.assertEqual(d.path("t_deep_ocean"), "biome > water > deep water")   # 11.01
        self.assertEqual(d.ancestors("t_deep_ocean"), ("t_ocean", "t_biome"))
        self.assertEqual(d.path("t_capital"), "settlement > capital")
        self.assertIn("t_deep_ocean", d.descendants("t_biome"))
        self.assertEqual(d.children(None), ["t_settlement", "t_dungeon", "t_biome",
                                            "t_underground", "t_hazardous", "t_faction",
                                            "t_coast", "t_landmark"])
        # 9.11 added underground, 13.02 landmark

    def test_starter_library(self):
        d = self.doc
        self.assertEqual([d.tags[t].name for t in d.children("t_settlement")],
                         ["village", "town", "city", "capital"])
        biomes = [d.tags[t].name for t in d.children("t_biome")]
        self.assertEqual(biomes, ["water", "grassland", "meadow", "forest", "jungle", "hills",
                                  "mountain", "snow", "desert", "swamp", "tundra", "beach",
                                  "lava", "coral reef", "mudflats", "savanna", "farmland",
                                  "taiga", "glacier", "badlands", "blighted land",
                                  "high peaks", "chasm"])   # 9.09 added the last ten
        self.assertEqual([d.tags[t].name for t in d.children("t_ocean")],
                         ["deep water", "shallow water"])   # 11.01: warm and cold went
        self.assertEqual([d.tags[t].name for t in d.children("t_faction")],
                         ["Church of Moradin", "Cult of Kurtulmak", "Primordial Conclave"])
        from hexmap.model import STARTER_ELEVATION, STARTER_TERRAIN
        for t in d.tags:
            # Stage 7: starter tags are plain (the Advanced switch off, no values), but
            # for the few with an elevation (7.23) or terrain values (9.10), which have
            # the switch on.
            tag = d.tags[t]
            terrain = STARTER_TERRAIN.get(t, (None, None))
            self.assertEqual(tag.advanced, t in STARTER_ELEVATION or t in STARTER_TERRAIN,
                             d.path(t))
            self.assertEqual(tag.elevation, STARTER_ELEVATION.get(t, terrain[0]), d.path(t))
            self.assertEqual(tag.obstructed, terrain[1], d.path(t))
            self.assertFalse(tag.color or tag.photo or tag.movement, d.path(t))
            # 11.15: the terrain and underground swatches' tags carry their patterns.
            from hexmap.icon_palettes import PATTERN_TAGS
            self.assertEqual(tag.icon.pattern if tag.icon else None, PATTERN_TAGS.get(t),
                             d.path(t))
        self.assertEqual([f.name for f in d.tags["t_settlement"].fields], ["population"])

    def test_inheritance_child_counts_as_parents(self):
        d = self.doc
        d.assign_tag([(1, 1)], "t_deep_ocean")
        cell = d.cells[(1, 1)]
        self.assertEqual(cell.tags, ["t_deep_ocean"], "only the assigned tag is stored")
        self.assertEqual(d.effective_tags(cell), {"t_deep_ocean", "t_ocean", "t_biome"})
        self.assertEqual(d.search("", ["t_biome"]), [(1, 1)])
        self.assertEqual(d.tag_usage("t_ocean"), 1)

    def test_assigning_adds_tag_and_ancestors_to_map(self):
        d = self.doc
        self.assertFalse(d.is_in_map("t_city"))
        d.assign_tag([(0, 0)], "t_city")
        self.assertTrue(d.is_in_map("t_city"))
        self.assertTrue(d.is_in_map("t_settlement"))
        self.assertEqual(d.priority[:2], ["t_city", "t_settlement"])

    def test_any_number_of_tags(self):
        d = self.doc
        for t in ("t_forest", "t_city", "t_dungeon", "t_faction"):
            d.assign_tag([(2, 2)], t)
        self.assertEqual(len(d.cells[(2, 2)].tags), 4)

    def test_create_rename_reparent(self):
        d = self.doc
        tid = d.create_tag("jungle", "t_biome", SCOPE_LIBRARY, "#2a7a3a")
        self.assertEqual(d.path(tid), "biome > jungle")
        d.update_tag(tid, name="rainforest", parent="t_forest")
        self.assertEqual(d.path(tid), "biome > forest > rainforest")
        with self.assertRaises(TagError):
            d.update_tag("t_biome", parent=tid)  # would make a cycle
        with self.assertRaises(TagError):
            d.create_tag("  ")

    def test_library_tags_cannot_sit_under_map_tags(self):
        d = self.doc
        mine = d.create_tag("my realm", None, SCOPE_MAP)
        with self.assertRaises(TagError):
            d.create_tag("shared child", mine, SCOPE_LIBRARY)
        child = d.create_tag("map child", "t_city", SCOPE_MAP)  # map tag under a library tag
        self.assertEqual(d.path(child), "settlement > city > map child")
        self.assertNotIn(mine, d.valid_parents("t_forest"))

    def test_reorder_siblings(self):
        d = self.doc
        self.assertTrue(d.move_tag("t_town", -1))
        self.assertEqual(d.children("t_settlement")[:2], ["t_town", "t_village"])
        self.assertFalse(d.move_tag("t_town", -1))
        d.undo()
        self.assertEqual(d.children("t_settlement")[:2], ["t_village", "t_town"])

    def test_promote_and_map_membership(self):
        d = self.doc
        mine = d.create_tag("realm", None, SCOPE_MAP)
        sub = d.create_tag("province", mine, SCOPE_MAP)
        self.assertNotIn(mine, [t.id for t in d.library_tags_for_save()])
        d.promote(sub)
        self.assertTrue(d.is_library_tag(sub))
        self.assertTrue(d.is_library_tag(mine), "map-only ancestors are promoted too")
        self.assertIn(sub, [t.id for t in d.library_tags_for_save()])
        self.assertTrue(d.is_in_map(sub))

    def test_add_and_remove_from_map(self):
        d = self.doc
        d.include_in_map("t_desert")
        self.assertTrue(d.is_in_map("t_desert"))
        self.assertTrue(d.is_in_map("t_biome"))
        self.assertTrue(d.can_remove_from_map("t_desert"))
        d.assign_tag([(0, 0)], "t_desert")
        self.assertFalse(d.can_remove_from_map("t_desert"), "in use")
        d.unassign_tag([(0, 0)], "t_desert")
        self.assertTrue(d.remove_from_map("t_desert"))
        self.assertNotIn("t_desert", d.priority)

    def test_map_keeps_tags_missing_from_this_library(self):
        """A map from another computer carries copies of the library tags it uses."""
        d = self.doc
        foreign = Tag("t_other", "volcano", "t_mountain", "#cc3300", scope=SCOPE_LIBRARY)
        data = MapData(tags=[foreign, Tag("t_mountain", "mountain (old copy)", "t_biome")])
        d.load(data)
        self.assertFalse(d.tags["t_other"].in_library)
        self.assertEqual(d.tags["t_mountain"].name, "mountain", "the local library wins")
        self.assertEqual(d.path("t_other"), "biome > mountain > volcano")
        self.assertNotIn("t_other", [t.id for t in d.library_tags_for_save()])
        d.promote("t_other")
        self.assertIn("t_other", [t.id for t in d.library_tags_for_save()])

    def test_delete_warns_with_count_and_undoes(self):
        d = self.doc
        d.assign_tag([(0, 0), (1, 0)], "t_deep_ocean")
        d.assign_tag([(2, 0)], "t_ocean")
        self.assertEqual(d.tag_usage("t_ocean"), 3)
        rec = Recorder(d)
        d.delete_tag("t_ocean")
        self.assertNotIn("t_deep_ocean", d.tags)
        self.assertNotIn((0, 0), d.cells)
        self.assertNotIn("t_ocean", d.priority)
        self.assertTrue(any(ch.library for ch in rec.changes), "library file must be saved")
        d.undo()
        self.assertEqual(d.cells[(0, 0)].tags, ["t_deep_ocean"])
        self.assertIn("t_ocean", d.priority)
        d.redo()
        self.assertNotIn("t_ocean", d.tags)


if __name__ == "__main__":
    unittest.main()
