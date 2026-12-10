"""The old screen's tests from `test_stage7.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import os
import unittest
from hexmap import storage
from hexmap.library_update import ELEVATIONS, PATTERNS, STAGE9_TAGS, STARTER_TAGS, WATER
from hexmap.model import starter_library

import test_stage7
from test_stage7 import stage6_library_file  # noqa: F401


class LibraryUpdateTest(test_stage7.LibraryUpdateTest):
    """LibraryUpdateTest's tests of the old screen (moved here in 14.00)."""

    def test_app_runs_it_once_and_records_it(self):
        try:
            from hexmap.legacy_ui.app import HexMapApp
        except ImportError:
            self.skipTest("tkinter is not available")
        from hexmap.settings import Settings

        class Host:   # just what _load_library uses
            library = storage.LibraryFile(self.path)
            settings = Settings(os.path.join(self.dir, "settings.json"))

        stage6_library_file(self.path)
        host = Host()
        tags, notice = HexMapApp._load_library(host)
        self.assertIsNone(notice)
        self.assertIn("t_meadow", {t.id for t in tags})
        self.assertEqual(Settings(host.settings.path).get("library_updates"),
                         [STARTER_TAGS, ELEVATIONS, STAGE9_TAGS, WATER,
                          PATTERNS, "stage13-landmarks"])   # 11.01, 11.15, 13.02 added one each
        self.assertIn("t_meadow", self.load(), "the updated library was saved")
        # A user who switches ocean back on keeps it on: the update doesn't run again.
        lib = storage.LibraryFile(self.path)
        tags = lib.load()[0]
        next(t for t in tags if t.id == "t_ocean").advanced = True
        lib.save(tags)
        tags, _ = HexMapApp._load_library(host)
        self.assertTrue(next(t for t in tags if t.id == "t_ocean").advanced)
        # A first run (no library yet) gets the new starter set and needs no update.
        os.remove(self.path)
        host.settings.set("library_updates", [])
        tags, _ = HexMapApp._load_library(host)
        self.assertEqual(host.settings.get("library_updates"),
                         [STARTER_TAGS, ELEVATIONS, STAGE9_TAGS, WATER, PATTERNS,
                          "stage13-landmarks"])
        self.assertEqual(len(tags), len(starter_library()))


class ExportOptionsTest(test_stage7.ExportOptionsTest):
    """ExportOptionsTest's tests of the old screen (moved here in 14.00)."""

    def test_choices_are_checked(self):
        from hexmap.legacy_ui.export_dialog import DEFAULTS, export_choices
        self.assertEqual(export_choices(None), DEFAULTS)
        got = export_choices({"format": "jpeg", "quality": 500, "area": "visible",
                              "levels": "nope", "gaps": "yes", "icons": False, "hex_px": 12,
                              "width_px": True, "other": 1})
        self.assertEqual((got["format"], got["quality"], got["area"], got["levels"],
                          got["gaps"], got["icons"], got["hex_px"], got["width_px"]),
                         ("jpeg", 90, "visible", "shown", True, False, 12, 2000))
        self.assertNotIn("other", got)


class FloatingSpotTest(unittest.TestCase):
    """7.25: where a floating panel sits, kept inside the map."""

    def test_reading_places(self):
        from hexmap.legacy_ui.floating import Spot
        default = Spot(12, 12, "right", "top")
        self.assertEqual(Spot.from_dict(None, default), default)
        self.assertEqual(Spot.from_dict({"x": "nope"}, default), default)
        # Stage 6 saved the hover window from the left, with an anchor only.
        old = Spot.from_dict({"x": 30, "y": 40, "anchor": "top"}, default)
        self.assertEqual((old.side, old.anchor, old.x, old.y), ("left", "top", 30, 40))
        spot = Spot(20, 30, "right", "bottom")
        self.assertEqual(Spot.from_dict(spot.to_dict(), default), spot)

    def test_boxes_stay_inside(self):
        from hexmap.legacy_ui.floating import Spot
        self.assertEqual(Spot(12, 12, "right", "top").box(800, 600, 100, 50), (688, 12))
        self.assertEqual(Spot(0, 74, "center", "bottom").box(800, 600, 200, 40), (300, 486))
        self.assertEqual(Spot(5000, -30, "left", "top").box(800, 600, 100, 50), (700, 0))
        # A box bigger than the map sits at its top left.
        self.assertEqual(Spot(10, 10, "right", "bottom").box(80, 60, 100, 70), (0, 0))

    def test_dropping_picks_the_nearer_side_and_edge(self):
        from hexmap.legacy_ui.floating import Spot
        spot = Spot.at(650, 500, 100, 50, 800, 600)
        self.assertEqual((spot.side, spot.x, spot.anchor, spot.y), ("right", 50, "bottom", 50))
        spot = Spot.at(-40, 90, 100, 50, 800, 600)
        self.assertEqual((spot.side, spot.x, spot.anchor, spot.y), ("left", 0, "top", 90))
        # A panel reaching down to the bottom keeps to the top.
        spot = Spot.at(10, 300, 100, 280, 800, 600, keep_top=True)
        self.assertEqual((spot.anchor, spot.y), ("top", 300))
        # The window grows: the panel keeps its distance from its corner.
        self.assertEqual(Spot.at(650, 500, 100, 50, 800, 600).box(1000, 700, 100, 50),
                         (850, 600))


class SectionOrderTest(unittest.TestCase):
    """7.26: the left panel's order, as remembered."""

    def test_merged_order(self):
        from hexmap.legacy_ui.drag_reorder import merged_order
        default = ["Layers", "Grid", "View", "Find"]
        self.assertEqual(merged_order(None, default), default)
        self.assertEqual(merged_order(["Find", "Layers", "Grid", "View"], default),
                         ["Find", "Layers", "Grid", "View"])
        # Unknown names go, doubles count once, and a missing section keeps its place.
        self.assertEqual(merged_order(["Find", "Old", "Find", "View", "Layers"], default),
                         ["Find", "Grid", "View", "Layers"])
        self.assertEqual(merged_order("nope", default), default)
