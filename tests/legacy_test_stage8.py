"""The old screen's tests from `test_stage8.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import sys
import unittest
from hexmap.legacy_ui import place



class FakeRoot:
    """What place.py asks of the main window, without Tk."""

    def __init__(self, screen, window):
        self.screen, self.window = screen, window

    def update_idletasks(self):
        pass

    def winfo_screenwidth(self):
        return self.screen[0]

    def winfo_screenheight(self):
        return self.screen[1]

    def winfo_rootx(self):
        return self.window[0]

    def winfo_rooty(self):
        return self.window[1]

    def winfo_width(self):
        return self.window[2]

    def winfo_height(self):
        return self.window[3]


@unittest.skipIf(sys.platform.startswith("win"), "Windows asks the monitor itself")
class PlacementTest(unittest.TestCase):
    """8.04: windows open centered on the main window's screen."""

    def test_one_screen(self):
        root = FakeRoot((1920, 1080), (100, 50, 1400, 900))
        self.assertEqual(place.screen_area(root), (0, 0, 1920, 1080))
        self.assertEqual(place.centered(root, 400, 300), (400, 300, 760, 390))
        self.assertEqual(place.centered(root, 3000, 2000), (1920, 1080, 0, 0),
                         "too big for the screen: made to fit")

    def test_monitors_side_by_side(self):
        """Tk sees two monitors as one wide screen: center on the main window there."""
        root = FakeRoot((3840, 1080), (2000, 100, 1200, 800))
        self.assertEqual(place.screen_area(root), (2000, 100, 1200, 800))
        self.assertEqual(place.centered(root, 400, 200)[2:], (2400, 400))

    def test_remembered_places(self):
        root = FakeRoot((1920, 1080), (0, 0, 1920, 1080))
        self.assertTrue(place.on_screen(root, 100, 100, 500, 400))
        self.assertFalse(place.on_screen(root, 2500, 100, 500, 400), "a monitor unplugged")
        self.assertFalse(place.on_screen(root, -800, 100, 500, 400))
        self.assertTrue(place.on_screen(root, -400, 100, 500, 400), "partly on screen")
        self.assertEqual(place.parse_geometry("640x480+-1200+30"), (640, 480, -1200, 30))
        self.assertIsNone(place.parse_geometry("nonsense"))
        self.assertIsNone(place.parse_geometry(None))
