"""Placeholder names: template parsing, depths, fallbacks, priority, capitals, where
they show, search, storage."""

import os
import tempfile
import unittest

from helpers import make_doc
from hexmap import storage
from hexmap.model import Document, GridSpec, starter_library
from hexmap.naming import HEX, Slot, Template, TemplateError, parse

BRIEF = "{biome:3} {biome:2} | {biome:2} | Hex"


def doc_with(template=BRIEF, title=True):
    d = make_doc()
    d.new_map(GridSpec("Rectangle", True, 8, 6))
    # The brief's example tree: biome > ocean > cold.
    d.create_tag("cold", parent="t_ocean")
    d.set_global_naming({"template": template, "title": title})
    return d


def tag(d, name):
    return next(t for t, tg in d.tags.items() if tg.name == name)


class ParseTest(unittest.TestCase):
    def test_alternatives_and_slots(self):
        alts = parse("{biome:3} {biome:2} | {biome:2} | Hex")
        self.assertEqual(len(alts), 3)
        self.assertIsInstance(alts[0][0], Slot)
        self.assertEqual((alts[0][0].category, alts[0][0].depth), ("biome", 3))
        self.assertEqual(alts[2], [" Hex"])

    def test_escapes(self):
        alts = parse(r"\{x\} {a\:b:2} \| \\")
        self.assertEqual(alts[0][0], "{x} ")
        self.assertEqual(alts[0][1].category, "a:b")
        self.assertEqual(alts[0][2], " | \\")
        self.assertEqual(len(alts), 1)

    def test_errors(self):
        for bad in ("{biome:2", "biome}", "{biome}", "{biome:0}", "{biome:x}", "{:2}",
                    "{a:b:2}", "{bi{ome:2}", "{biome|x:2}"):
            with self.assertRaises(TemplateError, msg=bad):
                parse(bad)

    def test_one_category_for_now(self):
        t = Template("{biome:2} {settlement:1}")
        self.assertIn("one category", t.error)
        self.assertTrue(t.empty)
        # The parser itself is general: multi-category works once allowed.
        self.assertIsNone(Template("{biome:2} {settlement:1}", multi=True).error)

    def test_bad_template_names_hexes_hex(self):
        d = doc_with("{biome:2")
        d.assign_tag([(1, 1)], "t_swamp")
        self.assertEqual(d.placeholder((1, 1)), (HEX, False))


class ResolveTest(unittest.TestCase):
    def test_brief_examples(self):
        d = doc_with()
        d.assign_tag([(1, 1)], tag(d, "cold"))
        d.assign_tag([(2, 1)], "t_swamp")
        self.assertEqual(d.placeholder((1, 1)), ("Cold Water", True))
        self.assertEqual(d.placeholder((2, 1)), ("Swamp", True))
        self.assertEqual(d.placeholder((3, 3)), ("Hex", False))

    def test_implied_parents_count(self):
        d = doc_with("{biome:1}")
        d.assign_tag([(1, 1)], "t_shallow_ocean")   # biome is implied by shallow water
        self.assertEqual(d.placeholder((1, 1))[0], "Biome")

    def test_category_ignores_case_and_unknown_category_falls_through(self):
        d = doc_with("{BIOME:2} | Unexplored")
        d.assign_tag([(1, 1)], "t_forest")
        self.assertEqual(d.placeholder((1, 1))[0], "Forest")
        self.assertEqual(d.placeholder((2, 2)), ("Unexplored", False))
        d.set_global_naming({"template": "{weather:2} | Unexplored"})
        self.assertEqual(d.placeholder((1, 1)), ("Unexplored", False))
        self.assertEqual(Template("{weather:2}").unknown(d.find_category), ["weather"])

    def test_priority_breaks_ties(self):
        d = doc_with("{biome:2}")
        d.assign_tag([(1, 1)], "t_forest")
        d.assign_tag([(1, 1)], "t_desert")   # newest goes to the top of the priority list
        self.assertEqual(d.placeholder((1, 1))[0], "Desert")
        order = [t for t in d.priority if t != "t_forest"]
        d.set_priority(["t_forest"] + order)
        self.assertEqual(d.placeholder((1, 1))[0], "Forest")   # cache dropped on change

    def test_tags_not_in_the_priority_list_use_tree_order(self):
        d = doc_with("{biome:2}")
        d.assign_tag([(1, 1)], "t_forest")
        d.assign_tag([(1, 1)], "t_grassland")
        d.priority = [t for t in d.priority if t not in ("t_forest", "t_grassland")]
        d._invalidate_tags()
        # grassland comes before forest in the starter tree.
        self.assertEqual(d.placeholder((1, 1))[0], "Grassland")

    def test_a_tag_and_its_ancestor_are_one_branch(self):
        d = doc_with("{biome:3}")
        d.assign_tag([(1, 1)], "t_ocean")
        d.assign_tag([(1, 1)], "t_shallow_ocean")
        self.assertEqual(d.placeholder((1, 1))[0], "Shallow Water")

    def test_capitalization(self):
        d = doc_with("{biome:3}", title=False)
        d.assign_tag([(1, 1)], "t_shallow_ocean")
        self.assertEqual(d.placeholder((1, 1))[0], "shallow water")
        d.set_global_naming({"template": "{biome:3} of the deep", "title": True})
        self.assertEqual(d.placeholder((1, 1))[0], "Shallow Water of the deep")

    def test_cache_follows_tag_changes(self):
        d = doc_with()
        d.assign_tag([(1, 1)], "t_swamp")
        self.assertEqual(d.placeholder((1, 1))[0], "Swamp")
        d.unassign_tag([(1, 1)], "t_swamp")
        self.assertEqual(d.placeholder((1, 1))[0], "Hex")
        d.assign_tag([(1, 1)], "t_swamp")
        d.update_tag("t_swamp", name="marsh")
        self.assertEqual(d.placeholder((1, 1))[0], "Marsh")


class WhereTheyShowTest(unittest.TestCase):
    def test_typed_name_wins_and_placeholder_is_never_stored(self):
        d = doc_with()
        d.assign_tag([(1, 1)], tag(d, "cold"))
        self.assertEqual(d.hex_title((1, 1)), ("Cold Water", False))
        d.set_name([(1, 1)], "The Grey Deep")
        self.assertEqual(d.hex_title((1, 1)), ("The Grey Deep", True))
        d.set_name([(1, 1)], "")
        self.assertEqual(d.cells[(1, 1)].name, "")
        self.assertNotIn("Cold Water", storage.map_json_bytes(d).decode())

    def test_search_finds_placeholders(self):
        d = doc_with()
        d.assign_tag([(1, 1), (2, 2)], tag(d, "cold"))
        d.set_name([(2, 2)], "Named")
        self.assertEqual(d.search("cold water"), [(1, 1)])
        # The plain "Hex" fallback is not searched.
        d.assign_tag([(3, 3)], "t_dungeon")
        self.assertNotIn((3, 3), d.search("hex"))

    def test_map_override_and_reopen(self):
        d = doc_with("{biome:2}")
        d.assign_tag([(1, 1)], "t_shallow_ocean")
        d.set_naming({"template": "{biome:3}", "title": False})
        self.assertEqual(d.placeholder((1, 1))[0], "shallow water")
        d.undo()
        self.assertIsNone(d.naming)
        self.assertEqual(d.placeholder((1, 1))[0], "Water")
        d.redo()
        path = os.path.join(tempfile.mkdtemp(), "n.hexmap")
        storage.write_map(path, d)
        data, _ = storage.read_map(path)
        d2 = Document(starter_library())
        d2.load(data)
        self.assertEqual(d2.naming["template"], "{biome:3}")
        self.assertEqual(d2.placeholder((1, 1))[0], "shallow water")

    def test_override_is_paint_only(self):
        from hexmap.model import EDIT_LIBRARY, EditBlocked
        d = doc_with()
        d.permits = lambda kind: kind != EDIT_LIBRARY
        with self.assertRaises(EditBlocked):
            d.set_naming({"template": "{biome:2}"})


if __name__ == "__main__":
    unittest.main()
