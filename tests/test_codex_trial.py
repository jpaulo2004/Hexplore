import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap.hexmath import hex_distance, hex_ring  # noqa: E402


class HexRingTest(unittest.TestCase):
    def test_radius_zero(self):
        for center in ((0, 0), (-4, -2)):
            with self.subTest(center=center):
                self.assertEqual(hex_ring(center, 0), [center])

    def test_radius_one_order(self):
        self.assertEqual(hex_ring((0, 0), 1),
                         [(-1, 1), (0, 1), (1, 0), (1, -1), (0, -1), (-1, 0)])

    def test_ring_distances_and_counts(self):
        for center in ((0, 0), (-4, -2)):
            for radius in (1, 3):
                with self.subTest(center=center, radius=radius):
                    ring = hex_ring(center, radius)
                    self.assertEqual(len(ring), 6 * radius)
                    self.assertEqual(len(set(ring)), len(ring))
                    self.assertTrue(all(hex_distance(center, h) == radius for h in ring))


if __name__ == "__main__":
    unittest.main()
