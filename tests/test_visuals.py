import unittest

from helpers import make_doc

from hexmap.model import SCOPE_MAP


class VisualPriorityTest(unittest.TestCase):
    def setUp(self):
        self.doc = make_doc(looks=True)

    def test_default_and_hand_paint(self):
        d = self.doc
        self.assertEqual(d.fill_info((0, 0)), (None, None))
        d.set_paint((0, 0), "#E57373")
        self.assertEqual(d.fill_info((0, 0)), ("#e57373", "paint"))

    def test_paint_beats_tag_looks(self):
        """Stage 7: a tag's look shows only on hexes with no hand paint (it used to
        cover the paint)."""
        d = self.doc
        d.set_paint((0, 0), "#e57373")
        d.assign_tag([(0, 0)], "t_forest")
        self.assertEqual(d.fill_info((0, 0)), ("#e57373", "paint"))
        d.set_paint((0, 0), None)
        self.assertEqual(d.fill_info((0, 0)), (d.tags["t_forest"].color, "t_forest"))
        d.undo()
        self.assertEqual(d.effective_fill((0, 0)), "#e57373")

    def test_tag_without_any_color_shows_paint(self):
        d = self.doc
        d.set_paint((0, 0), "#e57373")
        d.assign_tag([(0, 0)], "t_city")  # settlement tags have no color
        self.assertEqual(d.fill_info((0, 0)), ("#e57373", "paint"))
        d.unassign_tag([(0, 0)], "t_city")
        d.assign_tag([(1, 0)], "t_dungeon")
        self.assertEqual(d.fill_info((1, 0)), (None, None), "no visual: default cell color")

    def test_inherited_color(self):
        d = self.doc
        child = d.create_tag("reef", "t_deep_ocean", SCOPE_MAP)
        d.assign_tag([(0, 0)], child)
        self.assertEqual(d.fill_info((0, 0)), (d.tags["t_deep_ocean"].color, "t_deep_ocean"))
        d.update_tag("t_deep_ocean", color=None)
        self.assertEqual(d.fill_info((0, 0)), (d.tags["t_ocean"].color, "t_ocean"))

    def test_priority_ranks_the_supplying_tag(self):
        d = self.doc
        reef = d.create_tag("reef", "t_deep_ocean", SCOPE_MAP)   # no color of its own
        d.assign_tag([(0, 0)], "t_forest")
        d.assign_tag([(0, 0)], reef)
        rest = [t for t in d.priority if t not in (reef, "t_forest", "t_deep_ocean")]
        # reef ranks above forest, but its color comes from deep water, which ranks
        # below forest. The supplying tag's rank decides, so forest is shown.
        d.set_priority([reef, "t_forest", "t_deep_ocean"] + rest)
        self.assertEqual(d.fill_info((0, 0))[1], "t_forest")
        d.move_priority("t_deep_ocean", -1)
        self.assertEqual(d.fill_info((0, 0))[1], "t_deep_ocean")
        self.assertEqual(d.effective_fill((0, 0)), d.tags["t_deep_ocean"].color)

    def test_cache_cleared_on_changes(self):
        d = self.doc
        d.assign_tag([(0, 0)], "t_desert")
        first = d.effective_fill((0, 0))
        d.update_tag("t_desert", color="#123456")
        self.assertNotEqual(d.effective_fill((0, 0)), first)
        self.assertEqual(d.effective_fill((0, 0)), "#123456")
        d.undo()
        self.assertEqual(d.effective_fill((0, 0)), first)

    def test_fill_follows_what_is_shown(self):
        d = self.doc
        for h in [(5, 5), (6, 5), (7, 5)]:
            d.assign_tag([h], "t_mountain")
        painted = d.flood_fill((0, 0), "#4fc3f7")
        self.assertNotIn((6, 5), painted, "fill stops at tag-colored hexes")
        self.assertEqual(len(painted), len(d.grid_order) - 3)
        self.assertEqual(d.history.undo_label(), "Fill")
        d.undo()
        self.assertIsNone(d.effective_fill((0, 0)))


if __name__ == "__main__":
    unittest.main()
