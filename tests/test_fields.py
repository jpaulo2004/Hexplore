import unittest

from helpers import make_doc

from hexmap.model import (SCOPE_MAP, FieldDef, format_field_value, parse_number)


class FieldTest(unittest.TestCase):
    def setUp(self):
        self.doc = make_doc()

    def names(self, h):
        return [f.name for f, _ in self.doc.cell_fields(self.doc.cells[h])]

    def test_inherited_from_parent_tags(self):
        d = self.doc
        d.assign_tag([(0, 0)], "t_capital")
        fields = d.cell_fields(d.cells[(0, 0)])
        self.assertEqual([(f.name, owner) for f, owner in fields],
                         [("population", "t_settlement")])   # Stage 7: no "ruler" field

    def test_deep_inheritance_order_and_no_duplicates(self):
        d = self.doc
        d.update_tag("t_ocean", fields=[FieldDef("f_depth", "depth", "number")])
        d.update_tag("t_warm_ocean", fields=[FieldDef("f_temp", "temperature", "choice",
                                                      ["warm", "hot"])])
        d.assign_tag([(0, 0)], "t_warm_ocean")
        d.assign_tag([(0, 0)], "t_ocean")
        self.assertEqual(self.names((0, 0)), ["depth", "temperature"])

    def test_fields_from_several_tags_and_local_fields(self):
        d = self.doc
        d.update_tag("t_dungeon", fields=[FieldDef("f_level", "level", "number")])
        d.assign_tag([(1, 1)], "t_city")
        d.assign_tag([(1, 1)], "t_dungeon")
        d.add_local_field([(1, 1)], FieldDef("f_secret", "secret", "bool"))
        self.assertEqual(self.names((1, 1)), ["population", "level", "secret"])
        d.set_field([(1, 1)], "f_secret", True)
        d.remove_local_field([(1, 1)], "f_secret")
        self.assertNotIn("f_secret", d.cells[(1, 1)].fields)

    def test_values_survive_untagging(self):
        d = self.doc
        d.assign_tag([(0, 0)], "t_city")
        d.set_field([(0, 0)], "f_population", 5000)
        d.unassign_tag([(0, 0)], "t_city")
        self.assertEqual(self.doc.cells[(0, 0)].fields["f_population"], 5000)
        d.assign_tag([(0, 0)], "t_town")
        self.assertIn("population", self.names((0, 0)))

    def test_bulk_edit_one_undo_step(self):
        d = self.doc
        hexes = [(0, 0), (1, 0), (2, 0)]
        d.assign_tag(hexes, "t_village")
        for text in ("Ma", "Mab", "Queen Mab"):
            d.set_field(hexes, "f_ruler", text)
        self.assertTrue(all(d.cells[h].fields["f_ruler"] == "Queen Mab" for h in hexes))
        d.seal_history()
        d.undo()
        self.assertTrue(all("f_ruler" not in d.cells[h].fields for h in hexes))

    def test_map_tag_fields(self):
        d = self.doc
        tid = d.create_tag("shrine", None, SCOPE_MAP, fields=[FieldDef("f_god", "god")])
        d.assign_tag([(3, 3)], tid)
        self.assertEqual(self.names((3, 3)), ["god"])

    def test_number_parsing_and_formatting(self):
        self.assertEqual(parse_number("1200"), 1200)
        self.assertEqual(parse_number(" 2.5 "), 2.5)
        self.assertIsNone(parse_number(""))
        with self.assertRaises(ValueError):
            parse_number("12x")
        with self.assertRaises(ValueError):
            parse_number("nan")
        num = FieldDef("f", "n", "number")
        self.assertEqual(format_field_value(num, 3.0), "3")
        self.assertEqual(format_field_value(FieldDef("b", "b", "bool"), True), "Yes")


if __name__ == "__main__":
    unittest.main()
