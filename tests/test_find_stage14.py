"""Find, the engine's side (Stage 14b, built by Gemini; 14.01 made this file): the
requests in hexmap/door_find.py, tested without a browser. Gemini adds its tests here."""

import unittest

import helpers  # noqa: F401  (puts the app on the path)


class FindHookupsTest(unittest.TestCase):
    """14.01: Find's requests are part of the engine's request table."""

    def test_its_requests_are_the_engines(self):
        from hexmap import door, door_find
        self.assertIsInstance(door_find.OPS, dict)
        for name, fn in door_find.OPS.items():
            self.assertIs(door.OPS.get(name), fn, name)


if __name__ == "__main__":
    unittest.main()
