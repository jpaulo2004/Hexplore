"""Find, the engine's side (Stage 14b, built by Gemini; 14.01 made this file): the
requests in hexmap/door_find.py, tested without a browser. Gemini adds its tests here."""

import unittest

import helpers  # noqa: F401  (puts the app on the path)
from stage12_helpers import EngineCase


class FindHookupsTest(unittest.TestCase):
    """14.01: Find's requests are part of the engine's request table."""

    def test_its_requests_are_the_engines(self):
        from hexmap import door, door_find
        self.assertIsInstance(door_find.OPS, dict)
        for name, fn in door_find.OPS.items():
            self.assertIs(door.OPS.get(name), fn, name)


class FindRequestsTest(EngineCase, unittest.TestCase):
    """Engine requests for Find: find.tags and find.search."""

    def test_tags_and_search_requests(self):
        from hexmap.model import SCOPE_MAP, GridSpec

        def setup(e):
            d = e.doc
            d.new_map(GridSpec("Rectangle", True, 6, 4))
            hs = list(d.view_order)
            ruins = d.create_tag("ruins", None, SCOPE_MAP, "#aa66cc")
            d.set_name([hs[0]], "Ironhold")
            d.set_notes([hs[0]], "Ancient keep by the river")
            d.assign_tag([hs[0]], "t_city")
            d.set_name([hs[1]], "Sunwatch")
            d.assign_tag([hs[1]], ruins)
            d.assign_tag([hs[2]], "t_deep_ocean")
            return hs, ruins

        hs, ruins = self.on_engine(setup)
        c = self.screen()

        # find.tags lists tags in the map in tree order.
        tr = c.request("find.tags", {})
        self.assertTrue(tr["ok"])
        tag_pairs = tr["value"]["tags"]
        tag_ids = [tid for tid, _path in tag_pairs]
        self.assertIn("t_city", tag_ids)
        self.assertIn("t_ocean", tag_ids)
        self.assertIn("t_deep_ocean", tag_ids)
        self.assertIn(ruins, tag_ids)
        self.assertIn([ruins, "ruins"], tag_pairs)

        # Empty search returns no hexes.
        empty = c.request("find.search", {"text": "   ", "tags": []})
        self.assertTrue(empty["ok"])
        self.assertEqual(empty["value"]["hexes"], [])
        self.assertEqual(empty["value"]["total"], 0)

        # Text-only search (matches notes too).
        by_note = c.request("find.search", {"text": "ancient keep", "tags": []})
        self.assertEqual(by_note["value"]["hexes"], [list(hs[0])])
        self.assertEqual(by_note["value"]["total"], 1)
        self.assertEqual(by_note["value"]["items"],
                         [{"h": list(hs[0]), "name": "Ironhold", "named": True}])

        # Tag-only search includes descendant tags ("ocean" matches "deep ocean").
        by_tag = c.request("find.search", {"text": "", "tags": ["t_ocean"]})
        self.assertEqual(by_tag["value"]["hexes"], [list(hs[2])])

        # Text and tags together intersect both criteria.
        both = c.request("find.search", {"text": "river", "tags": [ruins, "t_city"]})
        self.assertEqual(both["value"]["hexes"], [list(hs[0])])
        no_match = c.request("find.search", {"text": "river", "tags": [ruins]})
        self.assertEqual(no_match["value"]["hexes"], [])

    def test_placeholder_name_flag_and_match(self):
        from hexmap.model import GridSpec

        def setup(e):
            d = e.doc
            d.new_map(GridSpec("Rectangle", True, 4, 4))
            hs = list(d.view_order)
            d.assign_tag([hs[0]], "t_city")
            d.assign_tag([hs[0]], "t_deep_ocean")
            d.set_name([hs[1]], "Haven")
            d.assign_tag([hs[1]], "t_city")
            return hs

        hs = self.on_engine(setup)
        c = self.screen()

        # Both hexes match t_city; hs[0] has a placeholder name (named=False).
        res = c.request("find.search", {"text": "", "tags": ["t_city"]})
        items = res["value"]["items"]
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["h"], list(hs[0]))
        self.assertFalse(items[0]["named"])
        self.assertTrue(bool(items[0]["name"]))
        self.assertEqual(items[1], {"h": list(hs[1]), "name": "Haven", "named": True})

        # Searching by the placeholder text matches the unnamed hex.
        ph = items[0]["name"]
        by_ph = c.request("find.search", {"text": ph, "tags": []})
        self.assertIn(list(hs[0]), by_ph["value"]["hexes"])

    def test_more_than_1000_matches(self):
        from hexmap.door_find import MAX_RESULTS
        from hexmap.model import GridSpec

        def setup(e):
            d = e.doc
            d.new_map(GridSpec("Rectangle", True, 40, 30))  # 1,200 hexes
            d.assign_tag(list(d.view_order), "t_city")
            return len(d.view_order)

        total = self.on_engine(setup)
        self.assertGreater(total, MAX_RESULTS)
        c = self.screen()
        res = c.request("find.search", {"text": "", "tags": ["t_city"]})
        self.assertTrue(res["ok"])
        v = res["value"]
        self.assertEqual(v["total"], total)
        self.assertEqual(v["max"], MAX_RESULTS)
        self.assertEqual(len(v["hexes"]), total)
        self.assertEqual(len(v["items"]), MAX_RESULTS)

    def test_search_updates_after_map_changes_and_sheet_switch(self):
        from hexmap.model import GridSpec

        def setup(e):
            d = e.doc
            d.new_map(GridSpec("Rectangle", True, 5, 4))
            hs = list(d.view_order)
            caves = d.add_level("Caves", len(d.levels))
            d.set_name([hs[1]], "Crystal Cavern")
            d.show_level("surface")
            return hs, caves

        hs, caves = self.on_engine(setup)
        c = self.screen()

        # Before change on Surface: no match for "Beacon".
        r0 = c.request("find.search", {"text": "Beacon", "tags": []})
        self.assertEqual(r0["value"]["total"], 0)

        # Rename hs[0] on Surface, then search again.
        self.on_engine(lambda e: e.doc.set_name([hs[0]], "North Beacon"))
        r1 = c.request("find.search", {"text": "Beacon", "tags": []})
        self.assertEqual(r1["value"]["hexes"], [list(hs[0])])

        # Switch to Caves sheet and search for "Crystal".
        c.request("view", {"level": caves})
        r2 = c.request("find.search", {"text": "Crystal", "tags": []})
        self.assertEqual(r2["value"]["hexes"], [list(hs[1])])

        # Undo on Surface (after switching back) removes the match.
        c.request("view", {"level": "surface"})
        self.on_engine(lambda e: e.doc.undo())
        r3 = c.request("find.search", {"text": "Beacon", "tags": []})
        self.assertEqual(r3["value"]["total"], 0)

    def test_a_screen_that_searched_hears_of_every_change_find_looks_through(self):
        c = self.screen()
        hs = self.on_engine(lambda e: list(e.doc.view_order))
        self.on_engine(lambda e: e.doc.set_name([hs[0]], "Ironhold"))
        c.pump()
        self.assertFalse(any(m.get("find") for m in c.numbered))   # it hasn't searched
        c.request("find.search", {"text": "iron", "tags": []})
        # A second name in a row: no hex looks different, and the undo step says the same.
        for change in (lambda d: d.set_name([hs[1]], "Ironside"), lambda d: d.set_name([hs[2]], "Iron"),
                       lambda d: d.set_notes([hs[0]], "old"), lambda d: d.set_notes([hs[1]], "older")):
            n = c.n
            self.on_engine(lambda e: change(e.doc))
            c.pump(lambda m: m.get("find"))
            self.assertGreater(c.n, n)
        # Saving and settings change nothing Find looks through.
        n = c.n
        self.on_engine(lambda e: e.doc.mark_saved())
        c.pump()
        self.assertFalse(any(m.get("find") for m in c.since(n)))

    def test_invalid_arguments_are_refused(self):
        c = self.screen()
        bad_text = c.request("find.search", {"text": 123})
        self.assertFalse(bad_text["ok"])
        bad_tags = c.request("find.search", {"text": "a", "tags": "not-a-list"})
        self.assertFalse(bad_tags["ok"])


if __name__ == "__main__":
    unittest.main()
