"""Movement: costs per tag, inheritance, impassable, the map default, and the range
a number of movement points reaches."""

import os
import tempfile
import unittest

from helpers import make_doc
from hexmap import storage
from hexmap.model import Document, GridSpec, starter_library
from hexmap.movement import reachable, tag_movement


def setup():
    d = make_doc()
    d.new_map(GridSpec("Rectangle", True, 7, 1))   # one row: (0, 0) .. (6, 0)
    return d


class CostTest(unittest.TestCase):
    def test_highest_cost_wins(self):
        d = setup()
        d.update_tag("t_forest", movement={"walk": {"cost": 2}}, advanced=True)
        d.update_tag("t_mountain", movement={"walk": {"cost": 3}}, advanced=True)
        d.assign_tag([(1, 0)], "t_forest")
        d.assign_tag([(1, 0)], "t_mountain")
        self.assertEqual(d.hex_cost((1, 0)), 3)

    def test_inheritance(self):
        d = setup()
        d.update_tag("t_ocean", movement={"walk": {"cost": 4, "impassable": True}}, advanced=True)
        self.assertEqual(tag_movement(d, "t_shallow_ocean"), (4, True))
        d.update_tag("t_shallow_ocean", movement={"walk": {"impassable": False}}, advanced=True)
        self.assertEqual(tag_movement(d, "t_shallow_ocean"), (4, False))
        d.assign_tag([(2, 0)], "t_shallow_ocean")
        self.assertEqual(d.hex_cost((2, 0)), 4)

    def test_impassable_and_default(self):
        d = setup()
        d.update_tag("t_mountain", movement={"walk": {"impassable": True}}, advanced=True)
        d.update_tag("t_forest", movement={"walk": {"cost": 0.5}}, advanced=True)
        d.assign_tag([(3, 0)], "t_mountain")
        d.assign_tag([(3, 0)], "t_forest")
        self.assertIsNone(d.hex_cost((3, 0)))
        self.assertEqual(d.hex_cost((4, 0)), 1)
        d.set_default_cost(2)
        self.assertEqual(d.hex_cost((4, 0)), 2)
        d.undo()
        self.assertEqual(d.hex_cost((4, 0)), 1)

    def test_range_by_movement(self):
        d = setup()
        d.update_tag("t_swamp", movement={"walk": {"cost": 3}}, advanced=True)
        d.update_tag("t_mountain", movement={"walk": {"impassable": True}}, advanced=True)
        d.assign_tag([(2, 0)], "t_swamp")
        d.assign_tag([(5, 0)], "t_mountain")
        got = reachable(d, (0, 0), 4)
        self.assertEqual(got, {(0, 0): 0, (1, 0): 1, (2, 0): 4})
        got = reachable(d, (0, 0), 10)
        self.assertEqual(got[(4, 0)], 6)
        self.assertNotIn((5, 0), got)
        self.assertNotIn((6, 0), got)   # only reachable through the mountain
        self.assertEqual(reachable(d, (9, 9), 3), {})

    def test_rule_tags_count(self):
        from hexmap.rules import Condition, Group, Rule
        d = setup()
        road = d.create_tag("road", scope="map", movement={"walk": {"cost": 0.5}}, advanced=True)
        d.assign_tag([(1, 0)], "t_town")
        d.set_rules([Rule(name="Road", when=Group("and", [Condition("neighbors", "t_town")]),
                          add=road)])
        self.assertEqual(d.hex_cost((2, 0)), 0.5)

    def test_save_and_reopen(self):
        d = setup()
        d.update_tag("t_swamp", movement={"walk": {"cost": 3}, "boat": {"cost": 1}}, advanced=True)
        d.assign_tag([(2, 0)], "t_swamp")
        d.set_default_cost(1.5)
        path = os.path.join(tempfile.mkdtemp(), "m.hexmap")
        storage.write_map(path, d)
        data, _ = storage.read_map(path)
        d2 = Document(starter_library())
        d2.load(data)
        self.assertEqual(d2.default_cost(), 1.5)
        swamp = next(t for t in data.tags if t.id == "t_swamp")
        self.assertEqual(swamp.movement, {"walk": {"cost": 3}, "boat": {"cost": 1}})


if __name__ == "__main__":
    unittest.main()
