"""Auto-expand: rectangles grow on the side painted, keeping every axial coordinate;
other shapes become Free-form; the size limit; undo; saving and reopening."""

import json
import os
import tempfile
import unittest

from helpers import make_doc
from hexmap import storage
from hexmap.hexmath import EXPAND_ROWS, FREEFORM, axial_to_offset, offset_to_axial
from hexmap.model import EDIT_PAINT, Document, GridSpec, starter_library


def stroke(d, h, limit=100, color="#ff0000"):
    """One stroke at h, as the map view does it: grow, then paint."""
    d.begin("Paint", kind=EDIT_PAINT)
    got = d.expand_near(h, limit)
    d.set_paint(h, color)
    d.commit()
    return got


def reopen(d):
    path = os.path.join(tempfile.mkdtemp(), "e.hexmap")
    storage.write_map(path, d)
    data, _ = storage.read_map(path)
    d2 = Document(starter_library())
    d2.load(data)
    return d2


class RectangleTest(unittest.TestCase):
    def setUp(self):
        self.d = make_doc()
        self.d.new_map(GridSpec("Rectangle", True, 10, 8))
        self.d.set_paint((3, 3), "#00ff00")
        self.before = set(self.d.grid_order)

    def edge(self, col, row):
        return offset_to_axial(col, row, True)

    def test_each_side(self):
        d = self.d
        for (col, row), origin, size in (((0, 4), (-3, 0), (13, 8)),      # left
                                         ((9, 4), (0, 0), (13, 8)),       # right
                                         ((5, 0), (0, -3), (10, 11)),     # top
                                         ((5, 7), (0, 0), (10, 11)),      # bottom
                                         ((1, 4), (-3, 0), (13, 8))):     # one in from the edge
            d.new_map(GridSpec("Rectangle", True, 10, 8))
            d.set_paint((3, 3), "#00ff00")
            self.assertEqual(stroke(d, self.edge(col, row)), "grew", (col, row))
            self.assertEqual(d.grid.origin, origin, (col, row))
            self.assertEqual((d.grid.columns, d.grid.rows), size, (col, row))
            # No existing hex changed its axial coordinates.
            self.assertTrue(self.before <= d.grid_set)
            self.assertEqual(d.cells[(3, 3)].paint, "#00ff00")

    def test_middle_does_not_grow(self):
        self.assertIsNone(stroke(self.d, self.edge(5, 4)))
        self.assertEqual(self.d.grid_set, self.before)

    def test_corner_grows_both_ways(self):
        stroke(self.d, self.edge(0, 0))
        self.assertEqual(self.d.grid.origin, (-3, -3))
        self.assertEqual((self.d.grid.columns, self.d.grid.rows), (13, 11))

    def test_flat_top(self):
        d = self.d
        d.new_map(GridSpec("Rectangle", False, 10, 8))
        before = set(d.grid_order)
        stroke(d, offset_to_axial(0, 3, False))
        self.assertEqual(d.grid.origin, (-3, 0))
        self.assertTrue(before <= d.grid_set)
        cols = {axial_to_offset(q, r, False)[0] for q, r in d.grid_order}
        self.assertEqual(min(cols), -3)

    def test_undo_takes_the_rows_back_in_one_step(self):
        d = self.d
        steps = len(d.history.undo_stack)
        stroke(d, self.edge(0, 4))
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        d.undo()
        self.assertEqual(d.grid_set, self.before)
        self.assertEqual(d.grid.origin, (0, 0))
        d.redo()
        self.assertEqual(d.grid.columns, 13)

    def test_limit_and_expand_maximum(self):
        d = self.d
        d.new_map(GridSpec("Rectangle", True, 99, 20))
        self.assertEqual(stroke(d, offset_to_axial(98, 10, True)), "limit")
        self.assertEqual(d.grid.columns, 100)    # grew as far as the limit allowed
        self.assertEqual(stroke(d, offset_to_axial(99, 10, True)), "limit")
        self.assertEqual(d.grid.columns, 100)
        self.assertEqual(stroke(d, offset_to_axial(99, 10, True), limit=150), "grew")
        self.assertEqual(d.grid.columns, 100 + EXPAND_ROWS)

    def test_save_and_reopen_keeps_the_origin(self):
        d = self.d
        stroke(d, self.edge(0, 0))
        d2 = reopen(d)
        self.assertEqual(d2.grid.origin, (-3, -3))
        self.assertEqual(d2.grid_set, d.grid_set)

    def test_grid_section_changes_stay_untracked(self):
        d = self.d
        steps = len(d.history.undo_stack)
        d.set_grid(GridSpec("Rectangle", True, 12, 8))
        self.assertEqual(len(d.history.undo_stack), steps)


class FreeFormTest(unittest.TestCase):
    def test_hexagon_grows_on_the_painted_side_and_becomes_free_form(self):
        d = make_doc()
        d.new_map(GridSpec("Hexagon", True, radius=4))
        before = set(d.grid_order)
        self.assertEqual(stroke(d, (4, 0)), "grew")
        self.assertEqual(d.grid.shape, FREEFORM)
        self.assertTrue(before < d.grid_set)
        added = d.grid_set - before
        self.assertTrue(all(q > 0 for q, r in added), "only the painted side grows")
        self.assertEqual(max(q for q, r in added), 4 + EXPAND_ROWS)
        d.undo()
        self.assertEqual(d.grid.shape, "Hexagon")
        self.assertEqual(d.grid_set, before)

    def test_triangle_and_parallelogram(self):
        for spec, h in ((GridSpec("Triangle", True, radius=6), (0, 0)),
                        (GridSpec("Parallelogram", True, 6, 6), (5, 5))):
            d = make_doc()
            d.new_map(spec)
            self.assertEqual(stroke(d, h), "grew")
            self.assertEqual(d.grid.shape, FREEFORM)

    def test_free_form_saves_and_reopens(self):
        d = make_doc()
        d.new_map(GridSpec("Hexagon", True, radius=3))
        stroke(d, (3, 0))
        d2 = reopen(d)
        self.assertEqual(d2.grid.shape, FREEFORM)
        self.assertEqual(d2.grid_set, d.grid_set)
        self.assertEqual(d2.cells[(3, 0)].paint, "#ff0000")

    def test_free_form_limit_is_the_bounding_box(self):
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 20, 20))
        d.set_grid(GridSpec(FREEFORM, True, cells=d.grid_set))
        self.assertEqual(stroke(d, (0, 0), limit=20), "limit")
        self.assertEqual(stroke(d, (0, 0), limit=22), "limit")   # partly: up to 22 x 22
        self.assertLessEqual(max(d.grid_size()), 22)

    def test_choosing_a_regular_shape_again(self):
        d = make_doc()
        d.new_map(GridSpec("Hexagon", True, radius=3))
        stroke(d, (3, 0))
        d.set_grid(GridSpec("Hexagon", True, radius=3))
        self.assertEqual(len(d.grid_order), 37)
        self.assertIn((3, 0), d.cells)   # data outside the grid is kept (S1-20)


class CompatibilityTest(unittest.TestCase):
    def test_a_stage_4_map_saves_back_unchanged(self):
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 6, 5))
        d.assign_tag([(1, 1)], "t_forest")
        d.set_name([(1, 1)], "Wood")
        raw = json.loads(storage.map_json_bytes(d))
        raw["app"] = "Hex Map (stage 4)"
        d2 = Document(starter_library())
        d2.load(storage.dict_to_mapdata(raw))
        again = json.loads(storage.map_json_bytes(d2))
        again["app"] = raw["app"]
        self.assertEqual(again, raw)
        for key in ("rules", "placeholder", "movement"):
            self.assertNotIn(key, again)
        self.assertNotIn("origin", again["grid"])


if __name__ == "__main__":
    unittest.main()
