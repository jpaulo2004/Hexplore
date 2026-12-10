"""The old screen's tests from `test_stage9.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import os
import sys
import unittest
from hexmap import shortcuts, storage

import test_stage9
from test_stage9 import ROOT  # noqa: F401


def source(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class Step901NameTest(test_stage9.Step901NameTest):
    """Step901NameTest's tests of the old screen (moved here in 14.00)."""

    def test_the_name_the_user_sees(self):
        self.assertIn('APP_TITLE = "Hexplore"', source("hexmap", "legacy_ui", "app.py"))
        self.assertIn("Hexplore needs Python 3.9", source("main.py"))
        self.assertTrue(storage.APP_NAME.startswith("Hexplore"))


class Step903ToolbarTest(unittest.TestCase):
    """9.03: one toolbar row; Erase's chips; text that fits the room left."""

    def test_erase_chips(self):
        from hexmap.model import ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_ROUTES
        try:
            from hexmap.legacy_ui.erase_legend import CHIPS, KEYS, erased
        except ImportError:   # no tkinter
            self.skipTest("tkinter is not available")
        # 10.09: a Routes chip; hand tags go only with everything.
        self.assertEqual(CHIPS, ("Paint", "Icons", "Tags", "Routes", "& everything else"))
        self.assertEqual(erased((ERASE_PAINT,)), ["Paint"])
        self.assertEqual(erased((ERASE_PAINT, ERASE_ICONS)), ["Paint", "Icons"])
        self.assertEqual(erased((ERASE_ROUTES,)), ["Routes"])
        self.assertEqual(erased((ERASE_ALL,)), list(CHIPS))
        if sys.platform != "darwin":
            self.assertEqual(KEYS, "Shift: icons  Alt: routes (click whole, drag sections)  "
                                   "Ctrl+Alt: paint and icons  Ctrl+Shift+Alt: everything")

    def test_fit_lines(self):
        try:
            from hexmap.legacy_ui.widgets import fit_lines
        except ImportError:
            self.skipTest("tkinter is not available")

        class Font:   # every character 10 pixels wide
            def measure(self, text):
                return 10 * len(text)
        f = Font()
        self.assertEqual(fit_lines("one two three", f, 200, 2), "one two three")
        self.assertEqual(fit_lines("one two three four", f, 100, 2), "one two\nthree four")
        self.assertEqual(fit_lines("one two three four five six", f, 100, 2),
                         "one two\nthree …")
        self.assertEqual(fit_lines("abcdefghijkl", f, 50, 1), "abc …")


class Step905TooltipTest(unittest.TestCase):
    """9.05: tooltips stay on screen; the Fields tooltip's text."""

    def test_tip_position(self):
        from hexmap.legacy_ui.place import tip_position
        area = (0, 0, 1000, 800)
        self.assertEqual(tip_position(area, 200, 50, 100, 100, 80), (100, 100))
        # Past the right edge: it slides in from the edge.
        self.assertEqual(tip_position(area, 300, 50, 900, 100, 80), (700, 100))
        # Past the bottom: it flips above the widget or pointer.
        self.assertEqual(tip_position(area, 200, 50, 100, 780, 760), (100, 710))
        # Both at once, in the corner.
        self.assertEqual(tip_position(area, 300, 50, 950, 790, 770), (700, 720))
        # Bigger than the area, or flipped past the top: kept at the top left.
        self.assertEqual(tip_position(area, 300, 900, 10, 10, 0), (10, 0))
        # A monitor that doesn't start at 0 (a second screen on the left).
        self.assertEqual(tip_position((-1920, 0, 1920, 1040), 300, 50, -100, 10, 0),
                         (-300, 10))

    def test_fields_tooltip_text(self):
        try:
            from hexmap.legacy_ui.details import FIELDS_HELP
        except ImportError:
            self.skipTest("tkinter is not available")
        self.assertEqual(FIELDS_HELP, (
            "A field is a labeled box that a tag adds to every hex carrying it, so you can "
            "fill in, search and compare the same fact across hexes.\n"
            "\n"
            "Examples:\n"
            "* An \"Explored\" yes/no field on every biome hex lets a rule mark unexplored "
            "hexes so the party's progress shows on the map.\n"
            "* A \"Controlled by\" pick-from-a-list field holding your factions lets Find "
            "show every hex the Cult of Kurtulmak holds."))


class Step906TipsTest(unittest.TestCase):
    """9.06: tooltip texts name keys in the layout in use."""

    def test_resolve_keys(self):
        try:
            from hexmap.legacy_ui.tips import resolve
        except ImportError:
            self.skipTest("tkinter is not available")

        class App:
            def __init__(self, layout):
                self.shortcuts = shortcuts.Shortcuts(layout=layout)

            def shortcut_text(self, cid):
                return self.shortcuts.label(cid)
        self.assertEqual(resolve("Labels{key:view.labels}", App("orthodox")), "Labels (C)")
        self.assertEqual(resolve("Labels{key:view.labels}", App("southpaw")), "Labels (,)")
        self.assertEqual(resolve("Zoom{key:view.zoom_in}", App("orthodox")), "Zoom")


class Step917IconSetTest(test_stage9.Step917IconSetTest):
    """Step917IconSetTest's tests of the old screen (moved here in 14.00)."""

    def test_the_old_drawing_code_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "hexmap", "legacy_ui", "eye.py")))
        from hexmap.legacy_ui import floating, mode_widgets, symbols, swatch_strip, widgets
        self.assertFalse(hasattr(symbols, "draw_symbol"))
        self.assertFalse(hasattr(widgets, "_thick_line"))
        with open(os.path.join(ROOT, "hexmap", "legacy_ui", "hover.py"), encoding="utf-8") as f:
            self.assertNotIn("create_oval", f.read())
        for mod in (floating, mode_widgets, swatch_strip):
            with open(mod.__file__, encoding="utf-8") as f:
                self.assertNotIn("create_oval", f.read(), mod.__name__)

    def test_nearest_scale(self):
        from hexmap.legacy_ui.icon_images import nearest
        self.assertEqual([nearest(s) for s in (0.8, 1.0, 1.12, 1.13, 1.5, 1.85, 3.0)],
                         [100, 100, 100, 125, 150, 175, 250])


class Step918SmoothShapesTest(unittest.TestCase):
    """9.18: hexagons in any color drawn at run time as PNG (zlib), no Pillow needed."""

    def test_coverage_and_png(self):
        import math
        import struct
        import zlib
        from hexmap.legacy_ui import smooth
        size, r = 24, 24 * 0.42
        alpha = smooth._alpha(size, r)
        self.assertEqual(len(alpha), size * size)
        self.assertEqual(alpha[12 * size + 12], 255)       # the middle
        self.assertEqual(alpha[0], 0)                      # a corner
        partial = [a for a in alpha if 0 < a < 255]
        self.assertTrue(partial, "the edge is smooth")
        area = sum(alpha) / 255.0
        self.assertAlmostEqual(area, 3 * math.sqrt(3) / 2 * r * r, delta=2.0)
        ring = smooth._alpha(size, r, r - 3)
        self.assertEqual(ring[12 * size + 12], 0)          # hollow
        data = smooth.png(2, 1, [b"\x10\x20", b"\x30\x40", b"\x50\x60", b"\xff\x80"])
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        w, h, depth, kind = struct.unpack(">IIBB", data[16:26])
        self.assertEqual((w, h, depth, kind), (2, 1, 8, 6))
        idat = data.index(b"IDAT")
        n = struct.unpack(">I", data[idat - 4:idat])[0]
        raw = zlib.decompress(data[idat + 4:idat + 4 + n])
        self.assertEqual(raw, b"\x00\x10\x30\x50\xff\x20\x40\x60\x80")

    def test_the_old_icon_and_pixel_code_are_gone(self):
        import struct
        from hexmap.legacy_ui import swatch_strip, widgets
        self.assertFalse(os.path.exists(os.path.join(ROOT, "assets", "icon.png")))
        self.assertFalse(hasattr(widgets, "_hex_span"))
        self.assertFalse(hasattr(swatch_strip, "hex_points"))
        for size in (16, 24, 32, 48, 64, 128, 256):
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "assets", "ui-icons", "png", f"app-icon-{size}.png")))
        with open(os.path.join(ROOT, "launcher", "hexmap.ico"), "rb") as f:
            head = f.read(6)
        self.assertEqual(struct.unpack("<HHH", head), (0, 1, 7), "seven sizes in the .ico")


class Step919MonitorScaleTest(test_stage9.Step919MonitorScaleTest):
    """Step919MonitorScaleTest's tests of the old screen (moved here in 14.00)."""

    def test_no_monitor_watching_off_windows(self):
        from hexmap.legacy_ui import dpi
        if not sys.platform.startswith("win"):
            self.assertIsNone(dpi.window_scale(None))

    def test_it_waits_until_the_window_is_still_and_no_dialog_is_open(self):
        from unittest import mock
        from hexmap.legacy_ui import dpi

        class Root:
            grab = None

            def grab_current(self):
                return self.grab

        class App:
            def __init__(self):
                self.root, self.jobs, self.scales = Root(), [], []

            def later(self, key, ms, fn, restart=False):
                self.jobs.append((key, ms, restart))

            def rescale(self, scale):
                self.scales.append(scale)
        app = App()
        watch = dpi.MonitorScale.__new__(dpi.MonitorScale)
        watch.app = app
        watch._on_configure(None)
        watch._on_configure(None)
        self.assertEqual(app.jobs, [("monitor_scale", dpi.WAIT, True)] * 2,
                         "each move starts the wait again")
        with mock.patch.object(dpi, "window_scale", return_value=1.5):
            app.root.grab = object()   # a dialog holds the app: later
            watch.check()
            self.assertEqual(app.scales, [])
            self.assertEqual(app.jobs[-1], ("monitor_scale", dpi.RETRY, False))
            app.root.grab = None
            watch.check()
        self.assertEqual(app.scales, [1.5])
        with mock.patch.object(dpi, "window_scale", return_value=None):
            watch.check()
        self.assertEqual(app.scales, [1.5], "nothing where Windows can't say")

    def test_each_ui_scale_has_its_own_image_elements(self):
        from hexmap.legacy_ui import theme
        self.assertEqual(theme._original("hx150.Spinbox.uparrow"), "Spinbox.uparrow")
        self.assertEqual(theme._original("Checkbutton.padding"), "Checkbutton.padding")
        self.assertFalse(any(e[0].startswith("hx") for e in theme.IMAGE_ELEMENTS),
                         "the table names clam's elements; the scale names the new ones")
