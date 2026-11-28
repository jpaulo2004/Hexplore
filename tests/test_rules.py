"""Auto-tag rules: conditions, groups, chains, loops, Keep and Block, live updates,
and rule tags acting like any tag (visuals, search, fields, names, movement)."""

import os
import tempfile
import unittest

from helpers import make_doc
from hexmap import storage
from hexmap.model import EDIT_LIBRARY, Document, EditBlocked, FieldDef, GridSpec, starter_library
from hexmap.rules import (MAX_VISITS, Condition, Group, Rule, example_rules, field_test,
                          rule_cycles)


def setup():
    d = make_doc()
    d.new_map(GridSpec("Rectangle", True, 8, 6))
    coast = d.create_tag("coast", scope="map")
    return d, coast


def coast_rule(coast):
    return Rule(name="Coast", when=Group("and", [
        Condition("tag", "t_biome"), Condition("tag", "t_ocean", negate=True),
        Condition("neighbors", "t_ocean")]), add=coast)


class ConditionTest(unittest.TestCase):
    def test_this_hex_has_and_children_count(self):
        d, coast = setup()
        d.assign_tag([(1, 1)], "t_shallow_ocean")
        d.assign_tag([(2, 1)], "t_forest")
        d.set_rules([Rule(name="Wet", when=Group("and", [Condition("tag", "t_ocean")]),
                          add=coast)])
        self.assertEqual(set(d.auto), {(1, 1)})
        d.set_rules([Rule(name="Dry", when=Group("and", [Condition("tag", "t_ocean", negate=True)]),
                          add=coast)])
        self.assertIn((2, 1), d.auto)
        self.assertIn((5, 5), d.auto)       # untagged hexes don't have ocean either
        self.assertNotIn((1, 1), d.auto)

    def test_neighbors_any_all_at_least(self):
        d, coast = setup()
        center = (3, 2)
        ring = [(4, 2), (4, 1), (3, 1), (2, 2), (2, 3), (3, 3)]
        d.assign_tag(ring[:2], "t_ocean")
        for quant, count, neg, expect in (("any", 1, False, True), ("all", 1, False, False),
                                          ("atleast", 2, False, True), ("atleast", 3, False, False),
                                          ("any", 1, True, True), ("all", 1, True, False)):
            d.set_rules([Rule(name="N", when=Group("and", [
                Condition("neighbors", "t_ocean", quant=quant, count=count, negate=neg)]),
                add=coast)])
            self.assertEqual(center in d.auto, expect, (quant, count, neg))
        d.assign_tag(ring, "t_ocean")
        d.set_rules([Rule(name="N", when=Group("and", [
            Condition("neighbors", "t_ocean", quant="all")]), add=coast)])
        self.assertIn(center, d.auto)

    def test_field_tests_by_type(self):
        self.assertTrue(field_test("gt", "100", 1200))
        self.assertFalse(field_test("lt", "100", 1200))
        self.assertTrue(field_test("eq", "1200", 1200.0))
        self.assertTrue(field_test("ne", "5", 4))
        self.assertTrue(field_test("contains", "IRON", "Ironhold"))
        self.assertTrue(field_test("eq", "Ironhold", "ironhold"))
        self.assertTrue(field_test("set", None, "x"))
        self.assertFalse(field_test("set", None, ""))
        self.assertFalse(field_test("set", None, None))
        self.assertTrue(field_test("eq", True, True))
        self.assertFalse(field_test("eq", True, False))
        self.assertFalse(field_test("gt", "10", "abc"))

    def test_field_condition_on_hexes(self):
        d, coast = setup()
        d.assign_tag([(1, 1), (2, 1)], "t_city")
        d.set_field([(1, 1)], "f_population", 5000)
        d.set_field([(2, 1)], "f_population", 50)
        d.set_rules([Rule(name="Big", when=Group("and", [
            Condition("field", field="f_population", op="gt", value="1000")]), add=coast)])
        self.assertEqual(set(d.auto), {(1, 1)})
        d.set_field([(2, 1)], "f_population", 2000)    # live
        self.assertEqual(set(d.auto), {(1, 1), (2, 1)})
        d.unassign_tag([(1, 1)], "t_city")             # the field no longer applies
        self.assertEqual(set(d.auto), {(2, 1)})

    def test_and_or_not(self):
        d, coast = setup()
        d.assign_tag([(1, 1)], "t_forest")
        d.assign_tag([(2, 1)], "t_desert")
        d.assign_tag([(3, 1)], "t_swamp")
        either = Group("or", [Condition("tag", "t_forest"), Condition("tag", "t_desert")])
        d.set_rules([Rule(name="Or", when=Group("and", [either]), add=coast)])
        self.assertEqual(set(d.auto), {(1, 1), (2, 1)})
        neither = Group("or", [Condition("tag", "t_forest"), Condition("tag", "t_desert")],
                        negate=True)
        d.set_rules([Rule(name="Not", when=Group("and", [Condition("tag", "t_biome"), neither]),
                          add=coast)])
        self.assertEqual(set(d.auto), {(3, 1)})


class RuleBehaviourTest(unittest.TestCase):
    def test_coast_live_with_neighbors(self):
        d, coast = setup()
        d.assign_tag([(2, 2)], "t_ocean")
        d.assign_tag([(3, 2), (5, 2)], "t_grassland")
        d.set_rules([coast_rule(coast)])
        self.assertEqual(set(d.auto), {(3, 2)})
        d.assign_tag([(4, 2)], "t_ocean")           # (5, 2) is now next to the ocean
        self.assertEqual(set(d.auto), {(3, 2), (5, 2)})
        d.undo()
        self.assertEqual(set(d.auto), {(3, 2)})

    def test_chains(self):
        d, coast = setup()
        beach = d.create_tag("beach", scope="map")
        d.assign_tag([(2, 2)], "t_ocean")
        d.assign_tag([(3, 2)], "t_desert")
        d.set_rules([Rule(name="Beach", when=Group("and", [Condition("tag", coast),
                                                           Condition("tag", "t_desert")]),
                          add=beach), coast_rule(coast)])
        self.assertEqual(set(d.auto[(3, 2)]), {coast, beach})
        self.assertEqual(rule_cycles(d.rules, d.lineage), [])

    def test_spreading_loop_settles(self):
        d, coast = setup()
        d.assign_tag([(0, 0)], coast)
        spread = Rule(name="Spread", when=Group("and", [Condition("neighbors", coast)]), add=coast)
        d.set_rules([spread])
        self.assertEqual(len(d.auto) + 1, len(d.grid_order))   # every other hex
        (ids, flips), = rule_cycles(d.rules, d.lineage)
        self.assertEqual(ids, [spread.id])
        self.assertFalse(flips)
        self.assertFalse(d.rule_engine.unstable)

    def test_flip_flop_loop_is_capped_and_reported(self):
        d, coast = setup()
        other = d.create_tag("other", scope="map")
        a = Rule(name="A", when=Group("and", [Condition("tag", other, negate=True)]), add=coast)
        b = Rule(name="B", when=Group("and", [Condition("tag", coast)]), add=other)
        d.set_rules([a, b])
        (ids, flips), = rule_cycles(d.rules, d.lineage)
        self.assertEqual(set(ids), {a.id, b.id})
        self.assertTrue(flips)
        self.assertTrue(d.rule_engine.unstable)
        self.assertLessEqual(d.rule_engine.last_visits, MAX_VISITS * len(d.grid_order))

    def test_hand_tag_wins_and_is_not_auto(self):
        d, coast = setup()
        d.assign_tag([(2, 2)], "t_ocean")
        d.assign_tag([(3, 2)], "t_grassland")
        d.set_rules([coast_rule(coast)])
        d.assign_tag([(3, 2)], coast)
        self.assertNotIn((3, 2), d.auto)
        self.assertEqual(d.tag_state((3, 2), coast), "hand")
        d.unassign_tag([(3, 2)], coast)
        self.assertEqual(d.tag_state((3, 2), coast), "auto")

    def test_keep_and_block(self):
        d, coast = setup()
        d.assign_tag([(2, 2)], "t_ocean")
        d.assign_tag([(3, 2)], "t_grassland")
        d.set_rules([coast_rule(coast)])
        d.set_rule_override([(3, 2)], coast, "keep")
        d.unassign_tag([(2, 2)], "t_ocean")         # the rule stops matching
        self.assertEqual(d.tag_state((3, 2), coast), "kept")
        self.assertIn(coast, d.all_tags((3, 2)))
        d.set_rule_override([(3, 2)], coast, None)
        self.assertIsNone(d.tag_state((3, 2), coast))
        d.assign_tag([(2, 2)], "t_ocean")
        d.set_rule_override([(3, 2)], coast, "block")
        self.assertEqual(d.tag_state((3, 2), coast), "blocked")
        self.assertNotIn(coast, d.all_tags((3, 2)))
        d.undo()
        self.assertEqual(d.tag_state((3, 2), coast), "auto")

    def test_keep_and_block_allowed_in_annotate_rules_are_not(self):
        from hexmap.modes import ANNOTATE, allows
        d, coast = setup()
        d.permits = lambda kind: allows(ANNOTATE, kind)
        d.set_rule_override([(3, 2)], coast, "block")
        with self.assertRaises(EditBlocked):
            d.set_rules([coast_rule(coast)])
        self.assertFalse(allows(ANNOTATE, EDIT_LIBRARY))

    def test_rule_edits_undo(self):
        d, coast = setup()
        d.assign_tag([(2, 2)], "t_ocean")
        d.assign_tag([(3, 2)], "t_grassland")
        r = coast_rule(coast)
        d.set_rules([r])
        r2 = r.copy()
        r2.enabled = False
        d.set_rules([r2])
        self.assertEqual(d.auto, {})
        d.undo()
        self.assertEqual(set(d.auto), {(3, 2)})
        d.undo()
        self.assertEqual(d.rules, [])
        self.assertEqual(d.auto, {})

    def test_merge_key_makes_one_step(self):
        d, coast = setup()
        r = coast_rule(coast)
        d.set_rules([r])
        steps = len(d.history.undo_stack)
        for name in ("C", "Co", "Coa"):
            r = r.copy()
            r.name = name
            d.set_rules([r], merge_key=("rule", r.id))
        self.assertEqual(len(d.history.undo_stack), steps + 1)


class RuleTagsAreTagsTest(unittest.TestCase):
    def setUp(self):
        from helpers import classic_looks
        d, coast = setup()
        classic_looks(d)
        d.update_tag(coast, color="#ffcc00", fields=[FieldDef("f_tide", "tide", "number")],
                     movement={"walk": {"cost": 2}}, advanced=True)
        d.assign_tag([(2, 2)], "t_ocean")
        d.assign_tag([(3, 2)], "t_grassland")
        d.set_rules([coast_rule(coast)])
        d.set_priority([coast] + [t for t in d.priority if t != coast])
        self.d, self.coast = d, coast

    def test_visuals_by_priority(self):
        d = self.d
        self.assertEqual(d.fill_info((3, 2)), ("#ffcc00", self.coast))
        d.set_priority([t for t in d.priority if t != self.coast] + [self.coast])
        self.assertEqual(d.fill_info((3, 2))[1], "t_grassland")

    def test_search_and_find_filter(self):
        d = self.d
        self.assertEqual(d.search("coast"), [(3, 2)])
        self.assertEqual(d.search("", [self.coast]), [(3, 2)])

    def test_fields_editable_per_hex(self):
        d = self.d
        self.assertIn("f_tide", [f.id for f, _ in d.hex_fields((3, 2))])
        d.set_field([(3, 2)], "f_tide", 3)
        self.assertEqual(d.cells[(3, 2)].fields["f_tide"], 3)

    def test_placeholder_and_movement(self):
        d = self.d
        d.set_global_naming({"template": "{coast:1} | Hex"})
        self.assertEqual(d.placeholder((3, 2))[0], "Coast")
        self.assertEqual(d.hex_cost((3, 2)), 2)

    def test_not_stored_but_overrides_and_rules_are(self):
        d = self.d
        d.set_rule_override([(3, 2)], self.coast, "keep")
        path = os.path.join(tempfile.mkdtemp(), "r.hexmap")
        storage.write_map(path, d)
        raw = storage.map_json_bytes(d).decode()
        self.assertEqual(raw.count(f'"{self.coast}"') >= 2, True)
        data, _ = storage.read_map(path)
        cells = {h: c for h, c in data.cells.items()}
        self.assertEqual(cells[(3, 2)].keep, [self.coast])
        self.assertNotIn(self.coast, cells[(3, 2)].tags)
        d2 = Document(starter_library())
        d2.load(data)
        self.assertEqual(len(d2.rules), 1)
        self.assertEqual(d2.tag_state((3, 2), self.coast), "kept")
        self.assertEqual(d2.fill_info((3, 2))[1], self.coast)


class LibraryTest(unittest.TestCase):
    def test_examples_are_off_and_make_their_tag(self):
        examples = example_rules()
        self.assertTrue(examples)
        self.assertTrue(all(not r.enabled for r in examples))
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 6, 6))
        r = d.add_rule_copy(examples[0])
        self.assertEqual(d.tags[r.add].name, "coast")
        self.assertEqual(r.source, examples[0].id)
        self.assertTrue(d.is_in_map(r.add))

    def test_rule_library_file(self):
        path = os.path.join(tempfile.mkdtemp(), "rules.json")
        f = storage.RuleLibraryFile(path)
        rules, notice = f.load()
        self.assertIsNone(notice)
        self.assertEqual([r.name for r in rules], [r.name for r in example_rules()])
        rules[0].enabled = True
        f.save(rules)
        again, _ = storage.RuleLibraryFile(path).load()
        self.assertTrue(again[0].enabled)
        self.assertEqual(again[0], rules[0])


if __name__ == "__main__":
    unittest.main()
