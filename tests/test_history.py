import unittest

from helpers import Recorder, make_doc

from hexmap.model import SCOPE_MAP, GridSpec


class HistoryTest(unittest.TestCase):
    def setUp(self):
        self.doc = make_doc()

    def test_brush_stroke_is_one_step(self):
        d = self.doc
        d.begin("Tag brush")
        for h in [(0, 0), (1, 0), (2, 0)]:
            d.assign_tag([h], "t_forest")
        d.commit()
        self.assertEqual(len(d.history.undo_stack), 1)
        d.undo()
        self.assertEqual(d.cells, {})
        d.redo()
        self.assertEqual(len(d.cells), 3)

    def test_undo_redo_tag_assignment_and_removal(self):
        d = self.doc
        d.assign_tag([(0, 0), (1, 1)], "t_city", label="Tag hexes")
        d.unassign_tag([(0, 0)], "t_city")
        self.assertEqual(d.history.undo_label(), "Remove tag")
        d.undo()
        self.assertIn("t_city", d.cells[(0, 0)].tags)
        d.undo()
        self.assertEqual(d.cells, {})
        self.assertEqual(d.history.redo_label(), "Tag hexes")
        d.redo()
        d.redo()
        self.assertNotIn((0, 0), d.cells)
        self.assertIn("t_city", d.cells[(1, 1)].tags)

    def test_undo_restores_map_membership_and_priority(self):
        d = self.doc
        d.assign_tag([(0, 0)], "t_tundra")
        self.assertIn("t_tundra", d.priority)
        d.undo()
        self.assertNotIn("t_tundra", d.priority)
        self.assertNotIn("t_tundra", d.in_map)

    def test_undo_tag_library_edits(self):
        d = self.doc
        rec = Recorder(d)
        d.update_tag("t_forest", name="woods", color="#224422")
        d.undo()
        self.assertEqual(d.tags["t_forest"].name, "forest")
        self.assertTrue(rec.changes[-1].library, "undoing a library edit saves the library")
        tid = d.create_tag("mine", None, SCOPE_MAP)
        d.undo()
        self.assertNotIn(tid, d.tags)
        d.redo()
        self.assertIn(tid, d.tags)

    def test_priority_change_undo(self):
        d = self.doc
        d.assign_tag([(0, 0)], "t_forest")
        d.assign_tag([(0, 0)], "t_desert")
        before = list(d.priority)
        d.move_priority("t_forest", -1)
        self.assertNotEqual(d.priority, before)
        d.undo()
        self.assertEqual(d.priority, before)

    def test_typing_merges_until_sealed(self):
        d = self.doc
        for text in ("I", "Ir", "Iro"):
            d.set_name([(0, 0)], text)
        d.seal_history()
        d.set_name([(0, 0)], "Iron")
        self.assertEqual(len(d.history.undo_stack), 2)
        d.undo()
        self.assertEqual(d.cells[(0, 0)].name, "Iro")
        d.undo()
        self.assertNotIn((0, 0), d.cells)

    def test_dirty_tracking(self):
        d = self.doc
        self.assertFalse(d.dirty)
        d.set_paint((0, 0), "#ffffff")
        self.assertTrue(d.dirty)
        d.mark_saved()
        self.assertFalse(d.dirty)
        d.set_name([(0, 0)], "x")
        self.assertTrue(d.dirty)
        d.undo()
        self.assertFalse(d.dirty, "undoing back to the saved state is clean")
        d.set_grid(GridSpec("Hexagon", True, 16, 11, 4))
        self.assertTrue(d.dirty, "grid changes are not undoable but still count")

    def test_orientation_flip_remaps_history(self):
        d = self.doc
        d.assign_tag([(3, 3)], "t_city")
        d.set_grid(GridSpec("Rectangle", False, 16, 11, 6))
        moved = next(iter(d.cells))
        d.undo()
        self.assertNotIn(moved, d.cells)
        d.redo()
        self.assertIn("t_city", d.cells[moved].tags)


if __name__ == "__main__":
    unittest.main()
