import unittest

from helpers import make_doc

from hexmap.model import FieldDef


class SearchTest(unittest.TestCase):
    def setUp(self):
        d = self.doc = make_doc()
        d.set_name([(0, 0)], "Ironhold")
        d.set_notes([(1, 0)], "Rumors of a DRAGON in the hills.")
        d.assign_tag([(2, 0)], "t_deep_ocean")
        d.assign_tag([(3, 0)], "t_city")
        d.add_local_field([(3, 0)], FieldDef("f_ruler", "ruler", "text"))
        d.set_field([(3, 0)], "f_ruler", "Queen Mab")
        d.set_field([(3, 0)], "f_population", 1200)
        d.assign_tag([(4, 0)], "t_forest")

    def test_matches_names_notes_tags_fields_ignoring_case(self):
        d = self.doc
        self.assertEqual(d.search("ironHOLD"), [(0, 0)])
        self.assertEqual(d.search("dragon"), [(1, 0)])
        self.assertEqual(d.search("deep"), [(2, 0)])
        self.assertEqual(d.search("queen mab"), [(3, 0)])
        self.assertEqual(d.search("1200"), [(3, 0)])

    def test_tag_search_includes_descendants(self):
        d = self.doc
        self.assertEqual(d.search("water"), [(2, 0)])
        self.assertEqual(sorted(d.search("biome")), [(2, 0), (4, 0)])
        self.assertEqual(d.search("settlement"), [(3, 0)])
        self.assertEqual(d.search("biome > water"), [(2, 0)])

    def test_tag_filter(self):
        d = self.doc
        self.assertEqual(sorted(d.search("", ["t_biome"])), [(2, 0), (4, 0)])
        self.assertEqual(sorted(d.search("", ["t_ocean", "t_city"])), [(2, 0), (3, 0)])
        self.assertEqual(d.search("deep", ["t_forest"]), [], "text and filter both apply")

    def test_empty_search_and_hidden_fields(self):
        d = self.doc
        self.assertEqual(d.search("   "), [])
        d.unassign_tag([(3, 0)], "t_city")
        self.assertEqual(d.search("1200"), [], "values of fields that no longer apply are hidden")

    def test_only_hexes_in_the_grid(self):
        d = self.doc
        d.set_name([(90, 90)], "Ironhold Outpost")
        self.assertEqual(d.search("ironhold"), [(0, 0)])


if __name__ == "__main__":
    unittest.main()
