"""The old screen's tests from `test_stage11.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import math
import unittest

import test_stage11
from test_stage11 import source  # noqa: F401


class Step1102MoveCostAndLedgeTest(test_stage11.Step1102MoveCostAndLedgeTest):
    """Step1102MoveCostAndLedgeTest's tests of the old screen (moved here in 14.00)."""

    def test_no_move_cost_box(self):
        app = source("hexmap", "legacy_ui", "app.py")
        self.assertNotIn('text="Default move cost"', app)
        self.assertNotIn("default_cost_var", app)


class Step1104OtherLevelsTest(test_stage11.Step1104OtherLevelsTest):
    """Step1104OtherLevelsTest's tests of the old screen (moved here in 14.00)."""

    def renderer(self):
        """A renderer with the stack as the app gives it (App.update_stack)."""
        from hexmap.legacy_ui.render import LevelFills, Renderer, View
        d = self.d
        r = Renderer(None, d, View(30.0, True), None, lambda v: v)
        r.stack = [(None, op) if lid == d.sheet.level else
                   (LevelFills(lambda lid=lid: d.level_fills(lid)), op)
                   for lid, op in d.stack()]
        r.stack_levels = [lid for lid, _op in d.stack()]
        return r

    def test_seen_through_air(self):
        r = self.renderer()
        got = r.other_strengths()
        self.assertEqual(list(got), [self.surface])
        self.assertAlmostEqual(got[self.surface], 0.28, msg="Air's fade (S7-65)")

    def test_the_eye_and_the_stronger_one(self):
        d = self.d
        d.set_level_view(self.surface, shown=True, opacity=40)
        self.assertAlmostEqual(self.renderer().other_strengths()[self.surface], 0.4)
        d.set_level_view(self.surface, opacity=10)
        self.assertAlmostEqual(self.renderer().other_strengths()[self.surface], 0.28,
                               msg="Air's fade is stronger than 10%")

    def test_hidden_or_zero_and_not_through_air_gives_none(self):
        d = self.d
        for h in d.grid_set:
            d.set_paint(h, "#8c7b6b")   # no air left on the Sky
        self.assertEqual(self.renderer().other_strengths(), {})
        d.set_level_view(self.surface, shown=True, opacity=0)
        self.assertEqual(self.renderer().other_strengths(), {}, "0% draws none")
        d.set_level_view(self.surface, opacity=60)
        self.assertEqual(self.renderer().other_strengths(), {self.surface: 0.6})

    def test_air_looks_down_to_the_first_level_with_a_fill(self):
        d = self.d
        mid = d.add_level("Clouds", 1)   # between the Sky and the Surface
        for h in list(d.grid_set)[5:]:
            d.set_paint(h, self.AIR)   # air but on five hexes, which are blank
        d.show_level(self.sky)
        got = self.renderer().other_strengths()
        self.assertIn(mid, got)
        self.assertIn(self.surface, got, "where the Clouds are air, the Surface shows")
        self.assertAlmostEqual(got[mid], 0.28, msg="a blank hex still shows its Level")
        d.show_level(mid)
        for h in d.grid_set:
            d.set_paint(h, "#ffffff")
        d.show_level(self.sky)
        got = self.renderer().other_strengths()
        self.assertEqual(set(got), {mid}, "covered by the Clouds everywhere")

    def test_a_level_above_shows_by_its_eye_only(self):
        d = self.d
        d.show_level(self.surface)
        self.assertEqual(self.renderer().other_strengths(), {}, "the Sky is hidden")
        d.set_level_view(self.sky, shown=True, opacity=50)
        self.assertEqual(self.renderer().other_strengths(), {self.sky: 0.5})


class Step1105OtherLevelsSwitchesTest(test_stage11.Step1105OtherLevelsSwitchesTest):
    """Step1105OtherLevelsSwitchesTest's tests of the old screen (moved here in 14.00)."""

    def test_the_export_dialog_doesnt_remember_them(self):
        from hexmap.legacy_ui.export_dialog import DEFAULTS, export_choices
        self.assertNotIn("other_routes", DEFAULTS)
        self.assertNotIn("other_routes", export_choices({"other_routes": False}))


class Step1106HoverRoutesTest(test_stage11.Step1106HoverRoutesTest):
    """Step1106HoverRoutesTest's tests of the old screen (moved here in 14.00)."""

    def test_samples(self):
        try:
            from hexmap.legacy_ui.hover import SECTIONS, SAMPLE_MAX, route_sample
        except ImportError:
            self.skipTest("tkinter is not available")
        self.assertEqual([k for k, _n in SECTIONS],
                         ["coords", "routes", "portals", "tags", "icons"])
        px = lambda v: int(round(v))   # noqa: E731
        pts, w, b, dash = route_sample(("#d2b27c", 0.12, "solid", True, "#3b2f22"), px)
        self.assertGreater(b, w, "a border is wider than its line")
        self.assertIsNone(dash)
        self.assertEqual(len(pts), 4, "one short straight stroke")
        _pts, w, b, dash = route_sample(("#b08d5e", 0.06, "dashed", False, "#000000"), px)
        self.assertEqual(b, 0)
        self.assertTrue(dash)
        pts, w, _b, _d = route_sample(("#1f7a80", 0.14, "wavy", False, "#000000"), px)
        self.assertGreater(len(pts), 4, "a wave")
        self.assertTrue(any(v != 0 for v in pts[1::2]))
        _pts, w, _b, _d = route_sample(("#ffffff", 0.6, "solid", False, "#000000"), px)
        self.assertLessEqual(w, SAMPLE_MAX, "as wide as a line of text allows")


class Step1107HoverRouteKindsTest(unittest.TestCase):
    """11.07: View > Routes in the Hover Window."""

    def test_settings_and_commands(self):
        from hexmap import shortcuts
        from hexmap.settings import DEFAULTS
        for kind in ("crossing", "bordering", "endpoints"):
            self.assertIs(DEFAULTS[f"hover_{kind}"], True, "all three on to start")
        commands = {c[0]: (c[2], c[3]) for c in shortcuts.COMMANDS}
        for kind in ("crossing", "bordering", "endpoints"):
            self.assertEqual(commands[f"view.hover_{kind}"], ("View", ()), "no default keys")
            for layout in ("orthodox", "southpaw"):
                self.assertEqual(shortcuts.Shortcuts({}, layout).keys(f"view.hover_{kind}"), [])
        try:
            from hexmap.legacy_ui.hover import ROUTE_KINDS
        except ImportError:
            self.skipTest("tkinter is not available")
        self.assertEqual(ROUTE_KINDS, (("crossing", "Crossing"), ("bordering", "Bordering"),
                                       ("endpoints", "Endpoints")))


class Step1110CropTest(test_stage11.Step1110CropTest):
    """Step1110CropTest's tests of the old screen (moved here in 14.00)."""

    def test_only_the_cropped_part_is_kept_and_drawn(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        import io
        from hexmap.image_render import transformed
        from hexmap.legacy_ui.image_tiles import ImageTiles
        # Left half red, right half blue.
        pic = Image.new("RGB", (40, 20), (255, 0, 0))
        pic.paste((0, 0, 255), (20, 0, 40, 20))
        buf = io.BytesIO()
        pic.save(buf, "PNG")
        tiles = ImageTiles(None, lambda asset: buf.getvalue())
        whole = tiles.mips_of("a.png")
        half = tiles.mips_of("a.png", (0.5, 0.0, 0.0, 0.0))
        self.assertEqual(whole.levels[0].size, (40, 20))
        self.assertEqual(half.levels[0].size, (20, 20), "only the part left is kept")
        self.assertIs(tiles.mips_of("a.png", (0.5, 0.0, 0.0, 0.0)), half)
        d = self.d
        d.set_image_crop(self.iid, (0.5, 0.0, 0.0, 0.0))
        im = self.im()
        f = 10.0
        x0, y0 = (im.x - im.width / 2) * f, (im.y - im.height / 2) * f
        out, cover = transformed(half.levels[0], im, f, int(x0) - 5, int(y0) - 5,
                                 int(im.width * f) + 10, int(im.height * f) + 10)
        box = cover.getbbox()
        self.assertLessEqual(abs((box[2] - box[0]) - im.width * f), 2, "the part left only")
        colors = {out.getpixel((x, y)) for x in range(box[0] + 2, box[2] - 2)
                  for y in range(box[1] + 2, box[3] - 2)}
        self.assertEqual(colors, {(0, 0, 255)}, "the blue half, where it lay")
        self.assertAlmostEqual(im.x, 4.0)   # the right half of a picture 8 wide at x 2


class Step1111CropModeTest(unittest.TestCase):
    """11.11: crop mode's drags."""

    def test_sides_corners_and_sliding(self):
        try:
            from hexmap.legacy_ui.image_handles import crop_drag
        except ImportError:
            self.skipTest("tkinter is not available")
        from hexmap.images import MIN_LEFT
        start = (0.1, 0.2, 0.3, 0.0)
        # A side moves that side only; past the far side it stops at the minimum.
        self.assertEqual(crop_drag("side", 3, start, (0.1, 0.5), (0.25, 0.9)),
                         (0.25, 0.2, 0.3, 0.0))
        left = crop_drag("side", 3, start, (0.1, 0.5), (0.95, 0.5))[0]
        self.assertAlmostEqual(left, 1 - 0.3 - MIN_LEFT)
        self.assertEqual(crop_drag("side", 1, start, (0.7, 0.5), (1.4, 0.5)),
                         (0.1, 0.2, 0.0, 0.0), "no further than the picture's edge")
        # A corner moves its two sides.
        self.assertEqual(crop_drag("corner", 2, start, (0.7, 1.0), (0.6, 0.75)),
                         (0.1, 0.2, 0.4, 0.25))
        self.assertEqual(crop_drag("corner", 0, start, (0.1, 0.2), (0.0, 0.1)),
                         (0.0, 0.1, 0.3, 0.0))
        # Sliding keeps the frame's size and stays inside the picture.
        got = crop_drag("slide", None, start, (0.5, 0.5), (0.6, 0.4))
        self.assertAlmostEqual(got[0], 0.2)
        self.assertAlmostEqual(got[2], 0.2)
        self.assertAlmostEqual(got[1], 0.1)
        self.assertAlmostEqual(got[3], 0.1)
        self.assertEqual(crop_drag("slide", None, start, (0.5, 0.5), (2.0, -2.0)),
                         (0.4, 0.0, 0.0, 0.2))


class Step1113ShadingMenuTest(test_stage11.Step1113ShadingMenuTest):
    """Step1113ShadingMenuTest's tests of the old screen (moved here in 14.00)."""

    def test_where_a_click_goes(self):
        from hexmap.shadows import ABOVE
        from hexmap.legacy_ui.shading_panel import MIDDLE, light_at, spot
        r = 34
        self.assertEqual(light_at(0, 0, r), ABOVE)
        self.assertEqual(light_at(r * MIDDLE - 1, 0, r), ABOVE)
        self.assertEqual(light_at(0, -50, r), 0)
        self.assertEqual(light_at(50, 0, r), 3)
        self.assertEqual(light_at(0, 50, r), 6)
        self.assertEqual(light_at(-50, 0, r), 9)
        for pointy in (True, False):
            for k in range(12):
                x, y = spot(k, r, pointy)
                self.assertEqual(light_at(x, y, r), k, "each spot picks itself")
                corner = math.hypot(x, y) > r - 0.01
                self.assertEqual(corner, k % 2 == (0 if pointy else 1))
        self.assertEqual(spot(ABOVE, r, True), (0.0, 0.0))

    def test_keys_mirror(self):
        from hexmap.shortcuts import ORTHODOX, SOUTHPAW
        from hexmap.legacy_ui.shading_panel import picker_keys
        self.assertEqual(picker_keys(ORTHODOX), ("a", "d"))
        self.assertEqual(picker_keys(SOUTHPAW), ("k", "semicolon"))

    def test_the_preview_cluster(self):
        from hexmap.hexmath import hex_neighbors
        from hexmap.shadows import ShadowSettings, bands, height
        from hexmap.legacy_ui.shading_panel import PREVIEW, preview_looks
        self.assertEqual(len(PREVIEW), 19)
        kinds = set(PREVIEW.values())
        self.assertEqual(kinds, {"meadow", "forest", "hills", "mountain", "high peaks"})
        for kind in kinds:   # each touches all four others
            touching = {PREVIEW[n] for h, k in PREVIEW.items() if k == kind
                        for n in hex_neighbors(h) if n in PREVIEW}
            self.assertEqual(touching - {kind}, kinds - {kind}, kind)
        looks = preview_looks()
        self.assertEqual(looks["mountain"], ("#8c7b6b", (2, False)))
        self.assertEqual(looks["forest"], ("#3e8a45", (0, True)))
        self.assertEqual(looks["high peaks"][1], (3, False))
        settings = ShadowSettings()
        heights = {h: height(*looks[k][1], settings.trees) for h, k in PREVIEW.items()}
        self.assertEqual(bands((0, 0), heights.get, True, settings), [],
                         "the high peaks are the highest")
        below = bands((0, 1), heights.get, True, settings)
        self.assertTrue(below, "the meadow below the peaks takes their shadow")


class Step1116InheritedIconsTest(test_stage11.Step1116InheritedIconsTest):
    """Step1116InheritedIconsTest's tests of the old screen (moved here in 14.00)."""

    def test_the_icon_keys_with_the_box(self):
        from hexmap.model import ERASE_ICONS, ERASE_INHERITED, ERASE_PAINT
        from hexmap.legacy_ui.map_view import ERASE_MODES
        d = self.d
        a, b = self.full(self.hexes[0]), self.full(self.hexes[1])
        self.assertEqual(self.shown(a), ["mountain", "cairn", "house", "Star"])
        # Ticked (Shift): the hex's own icons go, inherited ones stay.
        d.erase(a, (ERASE_ICONS,))
        self.assertEqual(self.shown(a), ["mountain", "cairn", "house"])
        # Unticked: they go too, on this hex only; the tags, swatch and color stay.
        d.erase(a, (ERASE_ICONS, ERASE_INHERITED))
        self.assertEqual(self.shown(a), [])
        self.assertEqual(d.cells[a].paint, self.mountain.fill)
        self.assertIn("t_mountain", d.all_tags(a))
        self.assertIn("t_village", d.all_tags(a))
        self.assertEqual(self.shown(b), ["mountain", "cairn", "house", "Star"], "this hex only")
        self.assertEqual(len(d.cells[a].hidden_icons), 3)
        # Undo, one step each.
        d.undo()
        self.assertEqual(self.shown(a), ["mountain", "cairn", "house"])
        # Ctrl+Alt (paint and icons): the paint goes with its icons; what is left
        # inherited (the village's house) goes when unticked.
        d.erase(b, (ERASE_PAINT, ERASE_ICONS, ERASE_INHERITED))
        self.assertEqual(self.shown(b), [])
        self.assertIn("t_village", d.all_tags(b))
        # The icon keys are Shift, Ctrl+Shift, Ctrl+Alt and Ctrl+Shift+Alt.
        icon_keys = [k for k, (parts, _l, _c) in ERASE_MODES.items()
                     if ERASE_ICONS in parts or "all" in parts]
        self.assertEqual(sorted(icon_keys), sorted([(False, False, True), (True, False, True),
                                                    (True, True, False), (True, True, True)]))
