import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap.hexmath import (axial_to_offset, build_grid, convert_orientation, corner_offsets,  # noqa: E402
                            grid_bounds, hex_distance, hex_line, hex_neighbors, hex_range,
                            hex_round, hex_to_pixel, offset_to_axial, pixel_to_hex)


class HexMathTest(unittest.TestCase):
    def test_distance(self):
        self.assertEqual(hex_distance((0, 0), (0, 0)), 0)
        self.assertEqual(hex_distance((0, 0), (3, -1)), 3)
        self.assertEqual(hex_distance((-2, 5), (1, 1)), 4)

    def test_neighbors_are_distance_one(self):
        ns = hex_neighbors((2, -1))
        self.assertEqual(len(set(ns)), 6)
        self.assertTrue(all(hex_distance((2, -1), n) == 1 for n in ns))

    def test_round(self):
        self.assertEqual(hex_round(0.1, 0.1), (0, 0))
        self.assertEqual(hex_round(0.9, -0.1), (1, 0))

    def test_pixel_round_trip(self):
        for pointy in (True, False):
            for q in range(-6, 7):
                for r in range(-6, 7):
                    x, y = hex_to_pixel(q, r, 17.0, pointy)
                    self.assertEqual(pixel_to_hex(x + 3, y - 2, 17.0, pointy), (q, r))

    def test_offset_round_trip(self):
        for pointy in (True, False):
            for q in range(-8, 9):
                for r in range(-8, 9):
                    self.assertEqual(offset_to_axial(*axial_to_offset(q, r, pointy), pointy), (q, r))
        self.assertEqual(axial_to_offset(0, 1, True), (0, 1))   # odd-r
        self.assertEqual(axial_to_offset(1, 0, False), (1, 0))  # odd-q

    def test_convert_orientation_keeps_column_and_row(self):
        h = offset_to_axial(5, 3, True)
        flat = convert_orientation(h, True, False)
        self.assertEqual(axial_to_offset(*flat, False), (5, 3))

    def test_range(self):
        self.assertEqual(len(hex_range((0, 0), 0)), 1)
        self.assertEqual(len(hex_range((0, 0), 2)), 19)
        self.assertTrue(all(hex_distance((4, 4), h) <= 3 for h in hex_range((4, 4), 3)))

    def test_line(self):
        line = hex_line((0, 0), (4, -2))
        self.assertEqual(line[0], (0, 0))
        self.assertEqual(line[-1], (4, -2))
        self.assertEqual(len(line), 5)
        self.assertTrue(all(hex_distance(a, b) == 1 for a, b in zip(line, line[1:])))
        self.assertEqual(hex_line((3, 3), (3, 3)), [(3, 3)])

    def test_grid_shapes(self):
        self.assertEqual(len(build_grid("Rectangle", True, 16, 11, 6)), 176)
        self.assertEqual(len(build_grid("Parallelogram", True, 4, 3, 0)), 12)
        self.assertEqual(len(build_grid("Hexagon", True, 0, 0, 3)), 37)
        self.assertEqual(len(build_grid("Triangle", False, 0, 0, 4)), 10)
        self.assertEqual(len(set(build_grid("Rectangle", False, 100, 100, 0))), 10000)

    def test_corners_and_bounds(self):
        pts = corner_offsets(10, True)
        self.assertEqual(len(pts), 6)
        self.assertAlmostEqual(min(y for _, y in pts), -10)
        x0, y0, x1, y1 = grid_bounds([(0, 0)], 10, True)
        self.assertAlmostEqual(y1 - y0, 20)
        self.assertEqual(grid_bounds([], 10, True), (0.0, 0.0, 0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
