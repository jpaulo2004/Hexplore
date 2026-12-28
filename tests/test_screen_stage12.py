"""Stage 12: the new screen in Google Chrome (12.03 on). One class per step, in order;
skipped where Chrome isn't installed."""

import json
import math
import os
import time
import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, Browser, ScreenCase, XKeys, close_colors, pixel, png_pixels

from hexmap.shortcuts import COMMANDS, DEFAULTS, ORTHODOX, SOUTHPAW, Shortcuts


def every_default_key():
    """Every default key of both layouts, as shortcuts.py writes them."""
    keys = set()
    for layout in (ORTHODOX, SOUTHPAW):
        s = Shortcuts({}, layout)
        for cid, *_rest in COMMANDS:
            keys.update(s.keys(cid))
    return sorted(keys)


class Step1203BenchTest(ScreenCase):
    """12.03: the bench itself: the screen opens with an empty frame in the theme."""

    def test_an_empty_frame_in_the_current_theme(self):
        p = self.page
        theme = self.on_engine(lambda e: e.theme_colors())
        self.assertEqual(p.eval("document.title"), "Untitled - Hexplore")
        self.assertEqual(p.eval("document.documentElement.dataset.theme"),
                         "color-no-216-190-216")
        shot = p.screenshot(whole=True)
        from chrome import pixel, png_pixels
        decoded = png_pixels(shot)
        self.assertEqual(decoded[:2], self.size)
        # From 12.04 the map fills what the frame (12.10) leaves: its background shows
        # round an empty map, and the page behind it is the theme's background.
        left, top, w, h = (round(v) for v in p.map_box())
        for x, y in ((left + 5, top + 5), (left + w - 6, top + h - 6)):
            self.assertTrue(close_colors(pixel(decoded, x, y), theme["map"], 2),
                            (x, y, pixel(decoded, x, y)))
        self.assertTrue(close_colors(pixel(decoded, 5, top - 10), theme["toolbar"], 2))
        bg = p.eval("getComputedStyle(document.body).backgroundColor")
        self.assertEqual(bg, "rgb(%d, %d, %d)" % tuple(int(theme["background"][i:i + 2], 16)
                                                      for i in (1, 3, 5)))

    def test_console_errors_fail_a_test(self):
        p = self.page
        p.eval("setTimeout(() => { throw new Error('boom') }, 0); true")
        p.wait("true")
        time.sleep(0.2)
        self.assertTrue(any("boom" in (e or "") for e in p.errors))
        p.errors.clear()

    def test_keys_mouse_and_wheel_reach_the_page(self):
        p = self.page
        p.eval("""window.__got = []; for (const t of ['pointerdown','pointerup','pointermove','wheel'])
                  window.addEventListener(t, e => __got.push(t + ':' + e.button), true); true""")
        p.click(100, 120)
        p.wheel(100, 120, 120)
        p.drag([(10, 10), (20, 20), (30, 30)], button="right")
        got = p.eval("__got")
        self.assertIn("pointerdown:0", got)
        self.assertIn("wheel:0", got)
        self.assertIn("pointerdown:2", got)
        p.key("Ctrl+Shift+s")
        seen = p.eval("hexplore.guard.seen.slice(-1)[0]")
        self.assertEqual((seen["key"], seen["ctrl"], seen["shift"]), ("S", True, True))
        self.assertTrue(seen["prevented"])


class Step1203PerfTest(ScreenCase):
    """12.03: perf12's rows are measured by the screen; opening a map is one."""

    def setUp(self):
        import tempfile
        from hexmap import storage
        from hexmap.model import Document, starter_library
        self._dir = tempfile.mkdtemp()
        self.map_path = os.path.join(self._dir, "small.hexmap")
        storage.write_map(self.map_path, Document(starter_library()))
        super().setUp()

    def test_opening_a_map_is_timed(self):
        p = self.page
        self.assertTrue(p.eval("hexplore.perf.has('open')"))
        got = p.eval("hexplore.perf.run('open')")
        self.assertEqual(len(got), 3)
        self.assertTrue(all(isinstance(v, (int, float)) and v > 0 for v in got))
        self.assertEqual(p.eval("hexplore.mapInfo.name"), "small.hexmap")


# Ctrl+F puts the cursor in Find's box (Stage 14b): the tests that press every key go
# back to the map after it, so the keys that follow aren't typed there.
BACK_TO_THE_MAP = "document.activeElement.blur(); true"


class Step1202KeysTest(ScreenCase):
    """12.02, tested with the bench: every default key of both layouts reaches Hexplore,
    and the page itself neither reloads, scrolls, zooms nor moves focus."""

    def test_every_default_key_reaches_hexplore(self):
        p = self.page
        p.eval("window.__mark = 7; true")
        keys = every_default_key()
        self.assertIn("F12", keys)        # Southpaw's F1
        self.assertIn("backslash", keys)  # Southpaw's Tab
        for spec in keys:
            p.key(spec)
            seen = p.eval("hexplore.guard.seen.slice(-1)[0]")
            self.assertTrue(seen["prevented"], spec)
            self.assertFalse(seen["typing"], spec)
            if spec == "Ctrl+f":
                p.eval(BACK_TO_THE_MAP)
        self.assertEqual(p.eval("window.__mark"), 7)   # never reloaded
        self.assertEqual(p.eval("[scrollX, scrollY, devicePixelRatio]"), [0, 0, 1])
        self.assertEqual(p.eval("document.activeElement === document.body"), True)

    def test_browser_keys_are_kept_from_the_browser(self):
        p = self.page
        for spec in ("F1", "F3", "Ctrl+f", "F5", "Ctrl+r", "F11", "F12", "Ctrl+Shift+i",
                     "Alt+d", "Ctrl+e", "Ctrl+l", "Ctrl+s", "Ctrl+p", "Tab", "space", "Down",
                     "Ctrl+plus", "Ctrl+minus", "Ctrl+0"):
            p.key(spec)
            self.assertTrue(p.eval("hexplore.guard.seen.slice(-1)[0].prevented"), spec)
            if spec == "Ctrl+f":
                p.eval(BACK_TO_THE_MAP)
        p.wheel(200, 200, -240, mods=2)   # Ctrl+wheel
        self.assertEqual(p.eval("devicePixelRatio"), 1)

    def test_typing_in_a_text_box_goes_in(self):
        p = self.page
        p.eval("""const i = document.createElement('input'); i.id = 'box';
                  document.body.appendChild(i); i.focus(); true""")
        p.key("h")
        p.key("i")
        p.key("Ctrl+a")
        p.key("F5")
        self.assertEqual(p.eval("box.value"), "hi")
        last = p.eval("hexplore.guard.seen.slice(-2)")
        self.assertTrue(last[0]["typing"])
        self.assertFalse(last[0]["prevented"])   # Ctrl+A belongs to the text box
        self.assertTrue(last[1]["prevented"])    # F5 never reaches the browser

    def test_reconnecting_after_a_reload(self):
        p = self.page
        sid = p.eval("hexplore.link.screen")
        p.send("Page.reload")
        p.wait("window.hexplore && hexplore.ready()")
        self.assertEqual(p.eval("hexplore.link.screen"), sid)
        n = self.on_engine(lambda e: len(e.screens))
        self.assertEqual(n, 1)

    def test_the_window_says_so_when_the_engine_stops(self):
        p = self.page
        self.engine.stop()
        p.wait("document.querySelector('.hx-dialog') !== null")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"),
                         "Hexplore has stopped")
        bg = p.eval("getComputedStyle(document.querySelector('.hx-dialog')).backgroundColor")
        panels = self.on_engine_stopped_theme()["panels"]
        rgb = "rgb(%d, %d, %d)" % tuple(int(panels[i:i + 2], 16) for i in (1, 3, 5))
        self.assertEqual(bg, rgb)

    def on_engine_stopped_theme(self):
        from hexmap.themes import BUILTIN_THEMES
        return next(t for t in BUILTIN_THEMES if t.id == "color-no-216-190-216").colors()

    def test_closing_the_page_says_goodbye(self):
        closed = []
        self.on_engine(lambda e: setattr(e, "on_window_closed",
                                         lambda eng: closed.append(eng.doc.dirty)))
        self.page.close()
        self.page = None
        for _ in range(60):
            if closed:
                break
            time.sleep(0.1)
        self.assertEqual(closed, [False])

    def tearDown(self):
        if self.page is None:
            from chrome import Page   # noqa: F401
            self.page = _NoPage()
        super().tearDown()


class _NoPage:
    errors = []

    def close(self):
        pass


@unittest.skipIf(CHROME is None, NO_CHROME)
@unittest.skipUnless(XKeys.available(), "real keys need an X display with XTest (Xvfb)")
class Step1202RealKeysTest(unittest.TestCase):
    """12.02: in a real app window, the keys a browser keeps for itself (reload, find,
    full screen, developer tools, new and closed windows, zooming) reach Hexplore and
    the browser does nothing with them."""

    BROWSER_KEYS = ("F1", "F3", "Ctrl+f", "F5", "Ctrl+r", "F11", "F12", "Ctrl+Shift+i",
                    "Ctrl+Shift+j", "Alt+d", "Ctrl+e", "Ctrl+l", "Ctrl+s", "Ctrl+p", "Ctrl+o",
                    "Ctrl+w", "Ctrl+n", "Ctrl+t", "Ctrl+Shift+n", "Ctrl+Shift+t", "Ctrl+Tab",
                    "Ctrl+plus", "Ctrl+equal", "Ctrl+minus", "Ctrl+0", "Alt+f", "Alt+e",
                    "Tab", "Shift+Tab", "space", "Down", "Next", "Escape")

    def test_browser_keys_in_an_app_window(self):
        from hexmap.door import Engine
        from hexmap.server import Door
        import tempfile
        import shutil
        tmp = tempfile.mkdtemp()
        old = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(tmp, "ud")
        engine = Engine().start()
        door = Door(engine).start()
        browser = Browser(headless=False, app_url=door.url, size=(1000, 700))
        xk = XKeys()
        try:
            page_t = None
            for _ in range(100):
                page_t = next((t for t in browser.targets() if t["type"] == "page"
                               and t["url"].startswith(door.url)), None)
                if page_t:
                    break
                time.sleep(0.1)
            page = browser.attach(page_t["targetId"])
            page.wait("window.hexplore && hexplore.ready()")
            page.eval("window.__mark = 11; true")
            xk.pointer(400, 300)   # the X server gives the keys to the window under it
            page.wait("document.hasFocus()")
            for _ in range(20):    # until the window takes keys (slow under load)
                xk.press("Escape")
                try:
                    page.wait("hexplore.guard.seen.length > 0", timeout=1)
                    break
                except AssertionError:
                    xk.pointer(420, 320)
            keys = list(self.BROWSER_KEYS) + every_default_key()
            for spec in keys:
                # The mode keys switch modes (14.09), and Showcase goes full screen, where
                # Esc is the browser's own: each key is pressed in Paint.
                page.eval("hexplore.modes.mode === 'paint' || hexplore.modes.set('paint')")
                page.wait("hexplore.modes.mode === 'paint' && !document.fullscreenElement")
                before = page.eval("hexplore.guard.seen.length")
                xk.press(spec)
                page.wait(f"hexplore.guard.seen.length > {before}", timeout=15)
                time.sleep(0.05)
                got = page.eval("hexplore.guard.seen.slice(-1)[0]")
                self.assertTrue(got["prevented"], spec)
                if spec == "Ctrl+f":
                    page.eval(BACK_TO_THE_MAP)
            time.sleep(0.6)
            pages = [t for t in browser.targets() if t["type"] == "page"]
            self.assertEqual(len(pages), 1, "a key opened or closed a window")
            self.assertFalse(any(t["url"].startswith("devtools:") for t in browser.targets()))
            self.assertEqual(page.eval("window.__mark"), 11)   # never reloaded
            self.assertEqual(page.eval("[devicePixelRatio, innerWidth < screen.width]"),
                             [1, True])   # no page zoom, no full screen
            self.assertEqual(page.errors, [])
        finally:
            xk.close()
            browser.close()
            door.stop()
            engine.stop()
            if old is None:
                os.environ.pop("HEXMAP_USER_DATA", None)
            else:
                os.environ["HEXMAP_USER_DATA"] = old
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()


def _paint(doc, hexes, colors):
    for i, h in enumerate(hexes):
        doc.set_paint(h, colors[i % len(colors)])


class Step1204HexMathTest(ScreenCase):
    """12.04: the screen's small hex math and label colors agree with the engine's."""

    def test_hex_math_agrees(self):
        from hexmap import hexmath
        import random
        rnd = random.Random(4)
        pts = [(rnd.uniform(-900, 900), rnd.uniform(-900, 900)) for _ in range(300)]
        pts += [(0.0, 0.0), (hexmath.SQRT3 * 10, 0.0), (15.0, 0.0), (7.5, 12.99)]
        for pointy in (True, False):
            for size in (5.0, 24.0, 41.7):
                got = self.js("hexmath.js", f"{json.dumps(pts)}.map(([x, y]) => m.pixelToHex(x, y, {size}, {str(pointy).lower()}))")
                want = [list(hexmath.pixel_to_hex(x, y, size, pointy)) for x, y in pts]
                self.assertEqual(got, want, (pointy, size))
                hexes = [(q, r) for q in range(-4, 5) for r in range(-4, 5)]
                got = self.js("hexmath.js", f"{json.dumps(hexes)}.map(([q, r]) => m.hexToPixel(q, r, {size}, {str(pointy).lower()}))")
                for (q, r), xy in zip(hexes, got):
                    want = hexmath.hex_to_pixel(q, r, size, pointy)
                    self.assertAlmostEqual(xy[0], want[0], 9)
                    self.assertAlmostEqual(xy[1], want[1], 9)
                got = self.js("hexmath.js", f"m.cornerOffsets({size}, {str(pointy).lower()})")
                for a, b in zip(got, hexmath.corner_offsets(size, pointy)):
                    self.assertAlmostEqual(a[0], b[0], 9)
                    self.assertAlmostEqual(a[1], b[1], 9)
                got = self.js("hexmath.js", f"{json.dumps(hexes)}.map(([q, r]) => m.axialToOffset(q, r, {str(pointy).lower()}))")
                self.assertEqual(got, [list(hexmath.axial_to_offset(q, r, pointy)) for q, r in hexes])
        pairs = [((rnd.randint(-9, 9), rnd.randint(-9, 9)), (rnd.randint(-9, 9), rnd.randint(-9, 9)))
                 for _ in range(60)]
        got = self.js("hexmath.js", f"{json.dumps(pairs)}.map(([a, b]) => m.hexLine(a, b))")
        self.assertEqual(got, [[list(h) for h in hexmath.hex_line(a, b)] for a, b in pairs])

    def test_label_colors_agree(self):
        from hexmap.colors import CELL, label_color_for
        colors = [CELL, "#000000", "#ffffff", "#3e8a45", "#9cc35b", "#e0c27a", "#808080",
                  "#8c8c8c", "#8d8d8d", "#ffd54f", "#2d4f86"]
        got = self.js("colors.js", f"{json.dumps(colors)}.map(c => m.labelColorFor(c))")
        self.assertEqual(got, [label_color_for(c) for c in colors])


class Step1204MapTest(ScreenCase):
    """12.04: hexes as the old screen shows them, borders, labels, panning, zooming,
    fitting, and drawing only near the view."""

    size = (900, 640)

    def prepare(self, e):
        from hexmap.photos import AIR, VOID, PhotoFill
        import helpers as h
        doc = e.doc
        hexes = list(doc.view_order)
        _paint(doc, hexes[:40], ["#3e8a45", "#9cc35b", "#e0c27a", "#3d6fb0", "#8c7b6b"])
        doc.set_paint(hexes[41], AIR)
        doc.set_paint(hexes[42], VOID)
        doc.assets["assets/photos/p1.png"] = h.tiny_png(8, 8, (200, 120, 40))
        doc.set_paint(hexes[43], PhotoFill("p1.png", avg="#808080"))
        # A second Level under the Surface, shown at 60% through it: real transparency.
        lid = doc.add_level("Caves", len(doc.levels))
        _paint(doc, hexes[30:60], ["#aa2222"])
        doc.show_level("surface")
        doc.set_level_view(lid, shown=True, opacity=60)
        self.hexes = hexes

    def test_hexes_look_as_the_old_screen_mixes_them(self):
        looks = self.looks()
        shown = self.hex_pixels()
        self.assertGreater(len(shown), 100)
        photo = self.hexes[43]
        checked = 0
        for h, color in shown.items():
            if h == photo:
                continue
            want = looks.get(h, {}).get("c", "#262b35")
            self.assertTrue(close_colors(color, want, 3), (h, color, want))
            checked += 1
        self.assertGreater(checked, 100)
        # The photo is drawn in its hex (the picture's own color, not its average).
        self.assertTrue(close_colors(shown[photo], "#c87828", 3), shown[photo])
        # Void shows the map's background; the Caves show through the Surface's air.
        bg = self.on_engine(lambda e: e.theme_colors()["map"])
        self.assertTrue(close_colors(shown[self.hexes[42]], bg, 2))

    def test_real_transparency_for_the_level_stack(self):
        looks = self.looks()
        # The Surface's paint covers the Caves; where the Surface is empty or air, the
        # Caves show through at their 60%, drawn see-through over an empty hex.
        self.assertEqual(looks[self.hexes[35]]["s"], "#3e8a45")
        self.assertEqual(looks[self.hexes[45]]["s"], [["E", 1.0], ["#aa2222", 0.6]])
        self.assertEqual(looks[self.hexes[41]]["s"], [["E", 1.0], ["#aa2222", 0.6]])

    def test_hex_borders_on_and_off(self):
        p = self.page
        bg = self.on_engine(lambda e: e.theme_colors()["map"])
        a, b = self.hexes[0], self.hexes[1]
        mid = p.eval(f"""(() => {{ const m = hexplore.map; const a = m.centerOf({a[0]}, {a[1]});
            const b = m.centerOf({b[0]}, {b[1]}); return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; }})()""")
        x, y = int(round(mid[0])), int(round(mid[1]))

        def border_there():
            from chrome import png_pixels
            got = png_pixels(p.screenshot(clip=(x - 1, y - 1, 3, 3)))
            return any(close_colors(pixel(got, i, j), bg, 12) for i in range(3) for j in range(3))
        self.assertTrue(border_there())
        p.key("v")
        p.settle()
        self.assertFalse(p.eval("hexplore.map.gaps"))
        self.assertFalse(border_there())
        saved = self.on_engine(lambda e: e.settings.get("gaps"))
        self.assertEqual(saved["paint"], False)   # kept per mode, as today
        p.key("v")
        p.settle()
        self.assertTrue(p.eval("hexplore.map.gaps"))

    def test_coordinate_labels(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(40, 100, 100); true")
        p.settle()
        labels = "[...hexplore.map.tiles.map.values()].some(t => t.labels)"
        self.assertFalse(p.eval(labels))
        p.key("c")
        p.settle()
        self.assertTrue(p.eval(labels))
        self.assertGreaterEqual(p.eval("hexplore.map.tiles.labelPx"), 8)
        self.assertEqual(p.eval("hexplore.map.labelText(3, -1)"), "3,-1")
        p.key("c")
        p.settle()
        self.assertFalse(p.eval(labels))

    def test_panning_with_the_right_and_middle_buttons(self):
        p = self.page
        before = p.eval("[hexplore.map.ox, hexplore.map.oy]")
        p.drag([(400, 300), (420, 310), (450, 330)], button="right")
        p.settle()
        after = p.eval("[hexplore.map.ox, hexplore.map.oy]")
        self.assertAlmostEqual(after[0] - before[0], 50, 3)
        self.assertAlmostEqual(after[1] - before[1], 30, 3)
        p.drag([(400, 300), (380, 300)], button="middle")
        p.settle()
        self.assertAlmostEqual(p.eval("hexplore.map.ox") - after[0], -20, 3)
        # The engine keeps the view for this screen.
        time.sleep(0.6)
        kept = self.on_engine(lambda e: next(iter(e.screens.values())).pan)
        self.assertAlmostEqual(kept[0], p.eval("hexplore.map.ox"), 3)

    def test_the_wheel_zooms_about_the_pointer(self):
        p = self.page
        x, y = 333, 222
        under = p.eval(f"hexplore.map.hexAt({x}, {y})")
        size = p.eval("hexplore.map.size")
        p.wheel(x, y, -120)
        p.settle()
        self.assertAlmostEqual(p.eval("hexplore.map.size"), size * 1.12, 3)
        self.assertEqual(p.eval(f"hexplore.map.hexAt({x}, {y})"), under)
        for _ in range(40):
            p.wheel(x, y, -360)
        p.settle()
        self.assertEqual(p.eval("hexplore.map.size"), 160)
        for _ in range(60):
            p.wheel(x, y, 360)
        p.settle()
        self.assertEqual(p.eval("hexplore.map.size"), 5)
        p.key("f")   # Fit Grid to Window
        p.settle()
        self.assertTrue(p.eval("hexplore.map.autoFit"))
        box = p.eval("""(() => { const m = hexplore.map; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
            for (const [q, r] of m.hexes) { const [x, y] = m.centerOf(q, r);
              x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); }
            return [x0, y0, x1, y1]; })()""")
        self.assertGreaterEqual(box[0], 36 - 1)
        self.assertLessEqual(box[2], self.size[0] - 36 + 1)
        self.assertTrue(box[1] >= 36 - 30 and box[3] <= self.size[1] - 6)

    def test_the_view_fits_itself_to_the_window(self):
        p = self.page
        size0 = p.eval("hexplore.map.size")
        p.send("Emulation.setDeviceMetricsOverride", {"width": 1300, "height": 900,
                                                     "deviceScaleFactor": 1, "mobile": False})
        p.wait("innerWidth === 1300 && hexplore.map.cssW === hexplore.map.el.clientWidth")
        p.settle()
        self.assertGreater(p.eval("hexplore.map.size"), size0)   # still fitted, bigger
        # After a pan the place is kept (the middle stays the middle).
        p.drag([(300, 300), (340, 300)], button="right")
        ox = p.eval("hexplore.map.ox")
        p.send("Emulation.setDeviceMetricsOverride", {"width": 1200, "height": 900,
                                                     "deviceScaleFactor": 1, "mobile": False})
        p.wait("innerWidth === 1200 && hexplore.map.cssW === hexplore.map.el.clientWidth")
        p.settle()
        self.assertAlmostEqual(p.eval("hexplore.map.ox"), ox - 50, 3)

    def test_sharp_at_twice_the_display_scale(self):
        p = self.page
        p.send("Emulation.setDeviceMetricsOverride", {"width": 900, "height": 640,
                                                     "deviceScaleFactor": 2, "mobile": False})
        # A real window moving to a monitor of another scale gets a media-query change;
        # the emulation sends none, so the test calls what that change calls.
        p.eval("hexplore.map.scaleChanged(); true")
        p.wait("hexplore.map.dpr === 2")
        p.settle()
        self.assertEqual(p.eval("hexplore.map.base.width"), 2 * p.eval("hexplore.map.cssW"))
        self.assertEqual(p.eval("hexplore.map.tiles.dpr"), 2)
        self.assertEqual(p.eval("[...hexplore.map.tiles.map.values()][0].canvas.width"), 512)

    def test_smooth_edges(self):
        """Where two hexes meet with borders off, some pixels are between their colors:
        the edges are smoothed (anti-aliased), not stair-stepped."""
        p = self.page
        p.key("v")
        p.eval("hexplore.map.zoomTo(60, 450, 320); true")
        p.settle()
        from chrome import png_pixels
        w, h, rows, bpp = png_pixels(p.screenshot())
        mids = set()
        for y in range(0, h, 7):
            row = rows[y]
            for x in range(1, w - 1):
                c = row[x * bpp:x * bpp + 3]
                l, r = row[(x - 1) * bpp:(x - 1) * bpp + 3], row[(x + 1) * bpp:(x + 1) * bpp + 3]
                if l != r and c != l and c != r:
                    mids.add(c)
        self.assertGreater(len(mids), 20)
        p.key("v")

    def test_only_what_is_near_the_view_is_drawn(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(120, 10, 10); true")
        p.settle()
        # Only tiles near the view are drawn: a view and a half each way at most.
        tiles, view = p.eval("[hexplore.map.tiles.map.size, hexplore.map.viewRect()]")
        span = ((view[2] - view[0]) * 2 / 256 + 2) * ((view[3] - view[1]) * 2 / 256 + 2)
        self.assertLessEqual(tiles, span)
        n = p.eval("""(() => { const m = hexplore.map; const seen = new Set();
            for (const t of m.tiles.map.values()) for (const h of m.hexesIn(t.rect)) seen.add(h + '');
            return seen.size; })()""")
        self.assertLess(n, len(self.hexes) / 2)
        # Pan across in small steps: every hex on screen is drawn whole each time.
        looks = self.looks()
        for i in range(12):
            for _ in range(5):
                p.eval("hexplore.map.panBy(-30, -9); true")
            p.settle()
            for hx, color in self.hex_pixels().items():
                if hx == self.hexes[43]:
                    continue
                want = looks.get(hx, {}).get("c", "#262b35")
                self.assertTrue(close_colors(color, want, 3), (i, hx, color, want))


class Step1204FlatTopTest(Step1204MapTest):
    """12.04 on a flat-top map."""

    def prepare(self, e):
        from hexmap.model import GridSpec
        e.doc.new_map(GridSpec("Rectangle", False, 16, 11))
        super().prepare(e)


class Step1205IconsTest(ScreenCase):
    """12.05: icons drawn as today, from their shapes, sharp at every zoom."""

    size = (900, 640)

    def prepare(self, e):
        from hexmap.icons import Icon
        doc = e.doc
        hexes = self.hexes = list(doc.view_order)
        _paint(doc, hexes, ["#3d6fb0"])
        star = doc.palette_icon("p_star")
        doc.place_icon([hexes[20]], star)
        doc.place_icon([hexes[22]], Icon(shape="circle", scale=1.5, fill="#ff0000", opacity=0.5,
                                         outline=None))
        doc.place_icon([hexes[24]], Icon(shape="square", scale=0.5, x=0.4, y=0.0, fill="#00ff00",
                                         outline=None))
        doc.place_icon([hexes[26]], Icon(shape="text", text="W", scale=2.0, fill="#ffffff",
                                         outline=None))
        doc.assign_tag([hexes[28]], "t_forest")
        self.star_fill = star.fill

    def center(self, h, dx=0.0, dy=0.0):
        p = self.page
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        s = p.eval("hexplore.map.size")
        return int(round(x + dx * s)), int(round(y + dy * s))

    def zoom(self, size, h=None):
        self.page.eval(f"hexplore.map.zoomTo({size}, 450, 320); true")
        self.page.settle()
        # bring the icons' hexes on screen
        h = h or self.hexes[24]
        self.page.eval(f"""(() => {{ const m = hexplore.map; const [x, y] = m.centerOf({h[0]}, {h[1]});
            m.panBy(450 - x, 320 - y); }})()""")
        self.page.settle()

    def test_shapes_text_and_opacity(self):
        p = self.page
        self.zoom(60)
        self.assertTrue(close_colors(p.pixel(*self.center(self.hexes[20])), self.star_fill, 4))
        # 50% red over the blue hex: real transparency.
        from hexmap.colors import blend
        self.assertTrue(close_colors(p.pixel(*self.center(self.hexes[22])),
                                     blend("#ff0000", "#3d6fb0", 0.5), 4))
        # Moved 0.4 hex radii to the right: the middle is the hex's, the right is green.
        self.assertTrue(close_colors(p.pixel(*self.center(self.hexes[24])), "#3d6fb0", 4))
        self.assertTrue(close_colors(p.pixel(*self.center(self.hexes[24], 0.4)), "#00ff00", 4))
        # The text icon's letter is drawn (white pixels near the middle).
        from chrome import png_pixels
        x, y = self.center(self.hexes[26])
        shot = png_pixels(p.screenshot(clip=(x - 20, y - 20, 40, 40)))
        whites = sum(1 for j in range(40) for i in range(40)
                     if close_colors(pixel(shot, i, j), "#ffffff", 30))
        self.assertGreater(whites, 30)

    def test_patterns_from_tags(self):
        p = self.page
        self.zoom(80, self.hexes[28])
        look = self.looks()[self.hexes[28]]
        ref, color = look["i"][0]
        self.assertEqual(p.eval(f"hexplore.icons.table.get('{ref}').k"), "p")
        from chrome import png_pixels
        x, y = self.center(self.hexes[28])
        shot = png_pixels(p.screenshot(clip=(x - 40, y - 40, 80, 80)))
        marks = sum(1 for j in range(80) for i in range(80)
                    if close_colors(pixel(shot, i, j), color, 10))
        self.assertGreater(marks, 20)

    def test_no_icons_below_the_size_today_stops_at(self):
        p = self.page
        self.zoom(9)
        self.assertFalse(p.eval("hexplore.icons.visible()"))
        self.assertTrue(close_colors(p.pixel(*self.center(self.hexes[20])), "#3d6fb0", 4))
        self.zoom(12)
        self.assertTrue(p.eval("hexplore.icons.visible()"))

    def test_sharp_at_every_zoom(self):
        """The star is drawn from its shape at the size on screen: zooming in, its edge
        stays one smooth pixel wide rather than a stretched picture's blur."""
        p = self.page
        self.zoom(150)
        from chrome import png_pixels
        x, y = self.center(self.hexes[20])
        row = png_pixels(p.screenshot(clip=(x - 60, y, 120, 1)))
        colors = [pixel(row, i, 0) for i in range(120)]
        between = [c for c in colors if not close_colors(c, self.star_fill, 6)
                   and not close_colors(c, "#3d6fb0", 6) and not close_colors(c, "#15171c", 40)]
        self.assertLess(len(between), 10)

    def test_a_painted_icon_shows_at_once(self):
        p = self.page
        self.zoom(60)
        h = self.hexes[21]

        def add(e):
            e.doc.place_icon([h], e.doc.palette_icon("p_star"))
        self.on_engine(add)
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').i !== undefined")
        p.settle()
        self.assertTrue(close_colors(p.pixel(*self.center(h)), self.star_fill, 4))


class Step1205FlatIconsTest(Step1205IconsTest):
    """12.05 on a flat-top map."""

    def prepare(self, e):
        from hexmap.model import GridSpec
        e.doc.new_map(GridSpec("Rectangle", False, 16, 11))
        super().prepare(e)


def shadow_spot(doc, pointy=True):
    """The spot of the user's picture (ai-docs/mockups/stage-12/1-shadow-ends.png): higher
    badlands over lower desert, light from Top. Returns {name: hex}."""
    from hexmap.hexmath import offset_to_axial
    from hexmap.model import GridSpec
    doc.new_map(GridSpec("Rectangle", pointy, 6, 4))
    pal = doc.palette("pal_terrain")
    sw = {s.name: s for s in pal.swatches}

    def paint(col, row, name):
        h = offset_to_axial(col, row, pointy)
        doc.set_paint(h, sw[name].fill, link=(pal.id, sw[name].id))
        return h
    for row in range(4):
        for col in range(6):
            paint(col, row, "desert")
    for col in range(5):
        paint(col, 0, "badlands")
    paint(5, 0, "savanna")
    paint(0, 1, "badlands")
    paint(1, 1, "badlands")
    paint(0, 2, "badlands")
    return {"A": offset_to_axial(2, 1, pointy), "B": offset_to_axial(3, 1, pointy),
            "H": offset_to_axial(3, 0, pointy)}


class Step1206ShadowsTest(ScreenCase):
    """12.06: drop shadows with full-width ends, Hex borders off, light from Top, as the
    user's picture shows them."""

    size = (890, 405)

    def prepare_user_data(self, folder):
        from hexmap.settings import Settings
        os.makedirs(folder, exist_ok=True)
        s = Settings(os.path.join(folder, "settings.json"))
        s.set("elevation_shading", True)
        s.set("shadow_light", 0)
        s.set("gaps", {"paint": False, "annotate": False, "showcase": False})
        s.set("view_updates", ["stage11-shading-on"])
        s.save()

    def prepare(self, e):
        self.spot = shadow_spot(e.doc)

    def at(self, h, ux, uy):
        """The page point ux, uy hex radii from hex h's centre."""
        x, y = self.page.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        s = self.page.eval("hexplore.map.size")
        return int(round(x + ux * s)), int(round(y + uy * s))

    def setUp(self):
        super().setUp()
        p = self.page
        a = self.spot["A"]
        p.eval(f"""(() => {{ const m = hexplore.map; m.zoomTo(143, 0, 0); m.endGlide(); m.frameNow();
            const [x, y] = m.centerOf({a[0]}, {a[1]}); m.panBy(300 - x, 170 - y); }})()""")
        p.settle()

    def dark(self, color):
        from hexmap.colors import blend
        return close_colors(color, blend("#e0c27a", "#000000", 0.45), 6)

    def test_the_v_where_two_lower_hexes_meet(self):
        p = self.page
        a, b = self.spot["A"], self.spot["B"]
        self.assertIn("b", self.looks()[a])
        self.assertIn("b", self.looks()[b])
        # Just inside each hex, by the high hex's lowest corner, on their shared side:
        # Stage 11 left desert showing there (each band narrowed into the corner).
        self.assertTrue(self.dark(p.pixel(*self.at(a, 0.84, -0.46))), p.pixel(*self.at(a, 0.84, -0.46)))
        self.assertTrue(self.dark(p.pixel(*self.at(b, -0.84, -0.46))))

    def test_an_end_along_a_side_without_a_band(self):
        p = self.page
        a = self.spot["A"]
        # The left side: a higher hex there, but not toward the light. The band runs at
        # full width right up to it.
        self.assertTrue(self.dark(p.pixel(*self.at(a, -0.84, -0.46))))

    def test_no_line_of_the_lower_hexs_paint_by_the_band(self):
        p = self.page
        a = self.spot["A"]
        size = p.eval("hexplore.map.size")
        # Across the side shared with the higher hex up and to the right.
        mx, my = 0.433, -0.75
        nx, ny = 0.5, -0.866
        for t in range(-6, 7):
            x, y = self.at(a, mx + nx * t / size, my + ny * t / size)
            got = p.pixel(x, y)
            self.assertFalse(close_colors(got, "#e0c27a", 10), (t, got))

    def test_shading_off_and_on(self):
        p = self.page
        point = self.at(self.spot["A"], 0.0, -0.9)
        self.assertTrue(self.dark(p.pixel(*point)))
        p.eval("hexplore.commands.run('view.elevation_shading'); true")
        p.wait("hexplore.settings.elevation_shading === false")
        p.settle()
        self.assertTrue(close_colors(p.pixel(*point), "#e0c27a", 6))
        p.eval("hexplore.commands.run('view.elevation_shading'); true")
        p.wait("hexplore.settings.elevation_shading === true")
        p.settle()
        self.assertTrue(self.dark(p.pixel(*point)))

    def test_painting_draws_its_bands_and_its_neighbors_again(self):
        p = self.page
        h = self.spot["H"]

        def lower(e):
            pal = e.doc.palette("pal_terrain")
            sw = next(s for s in pal.swatches if s.name == "desert")
            e.doc.set_paint(h, sw.fill, link=(pal.id, sw.id))
        b = self.spot["B"]
        before = json.dumps(self.looks()[b]["b"])
        self.on_engine(lower)
        p.wait(f"JSON.stringify(hexplore.map.look('{b[0]},{b[1]}').b) !== {json.dumps(before)}")
        p.settle()
        # B keeps the band from its other high neighbor; the one from H is gone, and
        # with it the V.
        self.assertFalse(self.dark(p.pixel(*self.at(b, -0.84, -0.46))))


class Step1206FlatShadowsTest(ScreenCase):
    """12.06 on a flat-top map: the bands are there, and their ends lie along a side."""

    size = (890, 405)
    prepare_user_data = Step1206ShadowsTest.prepare_user_data

    def prepare(self, e):
        self.spot = shadow_spot(e.doc, pointy=False)

    def test_flat_top_bands(self):
        looks = self.looks()
        banded = [h for h, look in looks.items() if "b" in look]
        self.assertTrue(banded)
        from hexmap import shadows
        from hexmap.hexmath import corner_offsets
        corners = corner_offsets(1.0, False)
        for h in banded:
            for poly in looks[h]["b"]:
                pts = list(zip(poly[0::2], poly[1::2]))
                # every point on the outline or inside it
                for x, y in pts:
                    self.assertLessEqual(math.hypot(x, y), 1.0 + 1e-4)
        self.assertIsNotNone(shadows)
        self.assertEqual(len(corners), 6)


class Step1207RoutesPortalsImagesTest(ScreenCase):
    """12.07: routes, portal markers and image layers as today, see-through for real."""

    size = (900, 640)

    def prepare(self, e):
        import helpers as H
        from hexmap.images import image_name
        from hexmap.paths import THROUGH
        d = e.doc
        hs = self.hexes = list(d.view_order)
        for h in hs:
            d.set_paint(h, "#9cc35b")
        d.draw_path(THROUGH, [hs[40], hs[41], hs[57], hs[58]], "ps_road")
        L = ("surface", 0)
        d.add_link((L, hs[33]), (L, hs[100]), one_way=True, marker=("circle", "#aa44ff"))
        d.add_link((L, hs[66]), (L, hs[120]), marker=("square", "#44aaff"))
        # A portal from before 7.18: no marker of its own, Stage 6's yellow ring.
        from hexmap.model import Link
        d._writable_cell(hs[80], L).links.append(Link((L, hs[140]), shape=None, color=None))
        data = H.tiny_png(40, 30, (220, 60, 60))
        self.image = d.add_image("pic", image_name(data, ".png"), data, (40, 30),
                                 (12.0, 4.0, 3.0, 2.0, 0.0))
        d.move_layer(self.image, -1)   # over the Surface
        d.set_image_view(self.image, opacity=60)

    def center(self, h, ux=0.0, uy=0.0):
        p = self.page
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        s = p.eval("hexplore.map.size")
        return int(round(x + ux * s)), int(round(y + uy * s))

    def test_routes_come_from_the_engine_and_are_drawn(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(50, 450, 320); true")
        p.settle()
        size = p.eval("hexplore.map.size")
        got = p.eval("hexplore.routes.data")
        self.assertAlmostEqual(got["size"], size, 2)

        def want(e):
            from hexmap.route_joints import geometry, style_lookup
            doc = e.doc
            topo = doc.route_topology(doc.pointy)
            paths = {q.id: q for q in doc.sheet_paths()}
            return [[st.color for st in ud.strokes]
                    for ud in geometry(topo, paths, style_lookup(doc), got["size"], doc.pointy)]
        self.assertEqual([[s[2] for s in u["s"]] for u in got["units"]], self.on_engine(want))
        # The road's line color halfway between the first two hexes.
        road = self.on_engine(lambda e: e.doc.path_style("ps_road").color)
        a, b = self.hexes[40], self.hexes[41]
        (ax, ay), (bx, by) = self.center(a), self.center(b)
        self.assertTrue(close_colors(p.pixel((ax + bx) // 2, (ay + by) // 2), road, 8))

    def test_routes_follow_the_zoom(self):
        p = self.page
        for size in (30, 70):
            p.eval(f"hexplore.map.zoomTo({size}, 450, 320); true")
            p.settle()
            self.assertAlmostEqual(p.eval("hexplore.routes.data.size"), p.eval("hexplore.map.size"), 2)

    def test_portal_markers(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(60, 450, 320); true")
        p.settle()
        h = self.hexes[33]
        p.eval(f"""(() => {{ const m = hexplore.map; const [x, y] = m.centerOf({h[0]}, {h[1]});
            m.panBy(450 - x, 320 - y); }})()""")
        p.settle()
        look = self.looks()[h]
        self.assertEqual(len(look["m"]), 1)
        from hexmap.marks import MARKER_SPOTS
        sx, sy = MARKER_SPOTS[0]
        self.assertTrue(close_colors(p.pixel(*self.center(h, sx, sy)), "#aa44ff", 8))
        # The far end of a one-way portal: hollow, dark inside a rim in its color.
        far = self.hexes[100]
        p.eval(f"""(() => {{ const m = hexplore.map; const [x, y] = m.centerOf({far[0]}, {far[1]});
            m.panBy(450 - x, 320 - y); }})()""")
        p.settle()
        self.assertTrue(close_colors(p.pixel(*self.center(far, sx, sy)), "#15171c", 12))
        ring = self.hexes[80]
        self.assertEqual(self.looks()[ring]["m"][0][0], "ring")
        p.eval(f"""(() => {{ const m = hexplore.map; const [x, y] = m.centerOf({ring[0]}, {ring[1]});
            m.panBy(450 - x, 320 - y); }})()""")
        p.settle()
        size = p.eval("hexplore.map.size")
        rr = max(3, 0.18 * size)
        x, y = self.center(ring, sx, sy)
        self.assertTrue(close_colors(p.pixel(x + int(rr), y), "#ffd54f", 40), p.pixel(x + int(rr), y))

    def image_point(self, ux, uy):
        """The page point at (ux, uy) of the image's own frame (-0.5 to 0.5)."""
        p = self.page
        return p.eval(f"""(() => {{ const m = hexplore.map; const e = hexplore.images.entries[0];
            const pl = hexplore.images.placement(e); const c = Math.cos(pl.a), s = Math.sin(pl.a);
            const x = {ux} * pl.w, y = {uy} * pl.h;
            return [Math.round(pl.cx + x * c - y * s + m.ox), Math.round(pl.cy + x * s + y * c + m.oy)]; }})()""")

    def test_an_image_layer_see_through_and_cropped(self):
        from hexmap.colors import blend
        p = self.page
        p.key("v")   # borders off: the picture alone over the paint
        p.settle()
        x, y = self.image_point(0.1, 0.1)
        self.assertTrue(close_colors(p.pixel(x, y), blend("#dc3c3c", "#9cc35b", 0.4), 6),
                        p.pixel(x, y))
        # Cropped: a fifth off the bottom leaves less of it, the place is the part left.
        self.on_engine(lambda e: e.doc.set_image_crop(self.image, (0.0, 0.0, 0.0, 0.2)))
        p.wait("hexplore.images.entries[0].crop[3] > 0.1")
        p.settle()
        x, y = self.image_point(0.0, 0.45)
        self.assertTrue(close_colors(p.pixel(x, y), blend("#dc3c3c", "#9cc35b", 0.4), 6))
        x, y = self.image_point(0.0, 0.56)
        self.assertTrue(close_colors(p.pixel(x, y), "#9cc35b", 6))
        p.key("v")

    def test_an_image_under_the_surface_is_covered_by_its_paint(self):
        p = self.page
        p.key("v")
        self.on_engine(lambda e: e.doc.move_layer(self.image, 1))   # under the Surface again
        p.wait("hexplore.images.entries[0].below === 0")
        p.settle()
        x, y = self.image_point(0.1, 0.1)
        self.assertTrue(close_colors(p.pixel(x, y), "#9cc35b", 6), p.pixel(x, y))
        p.key("v")

    def test_images_on_other_scales(self):
        p = self.page

        def bigger(e):
            e.doc.add_larger_scale("Region")
            e.set_setting("images_other_scales", False)
            e.doc.images_other_scales = False
        self.on_engine(bigger)
        top = self.on_engine(lambda e: e.doc.top_scale)
        p.eval(f"hexplore.link.request('view', {{sheet: ['surface', {top}, null]}}); true")
        p.wait(f"hexplore.map.sheet[1] === {top}")
        p.settle()
        self.assertEqual(p.eval("hexplore.images.entries.length"), 0)
        p.eval("hexplore.link.request('setting', {key: 'images_other_scales', value: true}); true")
        p.wait("hexplore.images.entries.length === 1")


class Step1208LevelsScalesTest(ScreenCase):
    """12.08: the Level stack with real transparency, other Levels' faded routes and
    portals, and moving between Levels and Scales."""

    size = (900, 640)

    def prepare(self, e):
        from hexmap.paths import THROUGH
        from hexmap.photos import AIR
        d = e.doc
        hs = self.hexes = list(d.view_order)
        for h in hs:
            d.set_paint(h, "#9cc35b")
        # Caves under the Surface, with a route and a portal; the Surface is air in its
        # first rows, so the Caves show there faded (Air's 0.28) with their route.
        self.caves = d.add_level("Caves", len(d.levels))
        for h in hs:
            d.set_paint(h, "#553322")
        d.draw_path(THROUGH, hs[1:6], "ps_road")
        L = (self.caves, 0)
        d.add_link((L, hs[20]), (L, hs[60]), marker=("circle", "#ff00ff"))
        d.show_level("surface")
        for h in hs[:40]:
            d.set_paint(h, AIR)

    def test_air_shows_the_level_below_faded_with_its_route(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(50, 200, 100); true")
        p.settle()
        others = p.eval("hexplore.routes.others")
        self.assertEqual([o["id"] for o in others], [self.caves])
        self.assertAlmostEqual(others[0]["k"], 0.28, 3)
        self.assertTrue(others[0]["routes"]["units"])
        self.assertIn(f"{self.hexes[20][0]},{self.hexes[20][1]}", others[0]["markers"])
        look = self.looks()[self.hexes[10]]
        self.assertEqual(look["s"], [["#553322", 1.0], ["E", 0.72]])
        # View > Routes from Other Levels off: gone.
        p.eval("hexplore.link.request('setting', {key: 'other_routes', value: false}); true")
        p.wait("hexplore.routes.others.every(o => !o.routes)")
        p.eval("hexplore.link.request('setting', {key: 'other_portals', value: false}); true")
        p.wait("hexplore.routes.others.length === 0")

    def test_levels_down_and_up_keep_the_view(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(40, 300, 300); true")
        p.settle()
        view = p.eval("[hexplore.map.size, hexplore.map.ox, hexplore.map.oy]")
        p.key("z")
        p.wait(f"hexplore.map.sheet[0] === '{self.caves}'")
        p.settle()
        self.assertEqual(p.eval("[hexplore.map.size, hexplore.map.ox, hexplore.map.oy]"), view)
        p.key("z")
        p.wait("hexplore.lastNote === 'Already on the bottom Level.'")
        p.key("x")
        p.wait("hexplore.map.sheet[0] === 'surface'")
        self.assertEqual(p.eval("document.title"), "*Untitled (Surface) - Hexplore")

    def test_show_other_levels(self):
        p = self.page
        p.key("g")
        p.wait("(hexplore.lastNote || '').startsWith('Showing Caves at 50%')")
        p.settle()
        look = self.looks()[self.hexes[60]]
        # Surface painted, Caves shown under it at 50%: the Surface covers it.
        self.assertEqual(look["s"], "#9cc35b")
        p.key("g")
        p.wait("(hexplore.lastNote || '').startsWith('Other Levels hidden')")

    def test_scales_dive_and_back_up(self):
        p = self.page

        def scales(e):
            e.doc.add_scale("Local")
        self.on_engine(scales)
        p.settle()
        h = self.hexes[70]
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        p.click(int(x), int(y), mods=1)   # Alt+click
        p.wait("hexplore.map.sheet[1] === 1")
        p.settle()
        self.assertEqual(p.eval("hexplore.map.sheet[2]"), list(h))
        self.assertTrue(p.eval("(hexplore.lastNote || '').includes('goes back up')"))
        # The view is fitted to the big hex dived into.
        box = p.eval("""(() => { const m = hexplore.map; let x0 = 1e9, x1 = -1e9;
            for (const [q, r] of m.fitHexes()) { const [x] = m.centerOf(q, r); x0 = Math.min(x0, x); x1 = Math.max(x1, x); }
            return [x0, x1]; })()""")
        self.assertGreater(box[0], 0)
        self.assertLess(box[1], p.eval("hexplore.map.cssW"))
        p.key("b")
        p.wait("hexplore.map.sheet[1] === 0")
        p.settle()
        # Landed on the big hex: selected, in the middle.
        sel = p.eval("hexplore.link && hexplore.map.sheet")
        self.assertEqual(sel[1], 0)
        cx, cy = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        w, hh = p.eval("[hexplore.map.cssW, hexplore.map.cssH]")
        self.assertAlmostEqual(cx, w / 2, 0)
        self.assertAlmostEqual(cy, hh / 2, 0)
        self.assertEqual(self.on_engine(lambda e: next(iter(e.screens.values())).selection.anchor), h)
        p.key("b")
        p.wait("hexplore.lastNote === 'Already on the top Scale. Alt+click a hex to see it smaller.'")

    def test_big_hexes_around_a_dive_dimmed_when_shown(self):
        p = self.page

        def setup(e):
            e.doc.add_scale("Local")
            e.set_setting("show_around", True)
            e.doc.hide_around = False
        self.on_engine(setup)
        h = self.hexes[70]
        p.eval(f"hexplore.ask('scale.dive', {{h: [{h[0]}, {h[1]}]}}); true")
        p.wait("hexplore.map.sheet[1] === 1")
        p.settle()
        dim = [k for k, look in self.looks().items() if look.get("d")]
        self.assertTrue(dim)
        self.assertLess(len(p.eval("hexplore.map.fitHexes()")), len(p.eval("hexplore.map.hexes")))

    def test_each_screen_its_own_level(self):
        other = self.browser.new_page(self.door.url, (600, 400))
        try:
            other.wait("hexplore.ready && hexplore.ready()")
            other.key("z")
            other.wait(f"hexplore.map.sheet[0] === '{self.caves}'")
            self.page.settle()
            self.assertEqual(self.page.eval("hexplore.map.sheet[0]"), "surface")
        finally:
            other.close()


def _clip_pixels(page, x, y, w, h):
    from chrome import png_pixels
    return png_pixels(page.screenshot(clip=(x, y, w, h)))


class Step1209BordersOnTopTest(ScreenCase):
    """12.09: with Hex borders on, the borders are over drop shadows, image layers and
    portal markers, and under routes and icons; icons stay over routes."""

    size = (900, 640)

    def prepare_user_data(self, folder):
        from hexmap.settings import Settings
        os.makedirs(folder, exist_ok=True)
        s = Settings(os.path.join(folder, "settings.json"))
        s.set("elevation_shading", True)
        s.set("view_updates", ["stage11-shading-on"])
        s.save()

    def prepare(self, e):
        from hexmap.icons import Icon
        from hexmap.paths import BETWEEN, THROUGH, hex_corners
        self.spot = shadow_spot(e.doc)
        d = e.doc
        hs = self.hexes = list(d.view_order)
        # A Between route along the side between two hexes, a Through route under a big
        # icon, and a big icon reaching over a border.
        b = self.spot["B"]
        shared = [c for c in hex_corners(b) if c in hex_corners((b[0] + 1, b[1]))]
        d.draw_path(BETWEEN, shared, "ps_river")   # along B's right side
        far = (self.spot["B"][0], self.spot["B"][1] + 1)
        d.draw_path(THROUGH, [far, (far[0] + 1, far[1])], "ps_road")
        d.place_icon([far], Icon(shape="square", scale=1.0, fill="#00ffff", outline=None))
        d.place_icon([self.spot["A"]], Icon(shape="circle", scale=2.4, fill="#ff00ff",
                                            outline=None, opacity=1.0))
        self.far = far

    def setUp(self):
        super().setUp()
        p = self.page
        a = self.spot["A"]
        p.eval(f"""(() => {{ const m = hexplore.map; m.zoomTo(100, 0, 0); m.endGlide(); m.frameNow();
            const [x, y] = m.centerOf({a[0]}, {a[1]}); m.panBy(450 - x, 300 - y); }})()""")
        p.settle()
        self.bg = self.on_engine(lambda e: e.theme_colors()["map"])

    def point(self, h, ux, uy):
        p = self.page
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        s = p.eval("hexplore.map.size")
        return int(round(x + ux * s)), int(round(y + uy * s))

    def test_the_order_is_written_in_one_place(self):
        self.assertEqual(self.page.eval("import('./map.js').then(m => m.LAYERS)"),
                         ["paint", "shadows", "images", "markers", "borders", "otherRoutes",
                          "litRoute", "routes", "icons", "findDim", "tokens"])   # findDim: 14.01; tokens: 16.04

    def test_borders_over_shadows(self):
        """A shadowed side keeps its full border (Stage 11's bands ran over the gap)."""
        p = self.page
        b = self.spot["B"]
        self.assertIn("b", self.looks()[b])
        # B's upper-left side, shared with the higher hex H: its middle is a border
        # pixel, over the band.
        x, y = self.point(b, -0.433, -0.75)
        got = _clip_pixels(p, x - 1, y - 1, 3, 3)
        self.assertTrue(any(close_colors(pixel(got, i, j), self.bg, 10)
                            for i in range(3) for j in range(3)))

    def test_routes_over_borders(self):
        p = self.page
        b = self.spot["B"]
        river = self.on_engine(lambda e: e.doc.path_style("ps_river").color)
        x, y = self.point(b, 0.866, 0.0)   # the middle of B's right side: the river on it
        got = _clip_pixels(p, x - 2, y - 2, 5, 5)
        self.assertTrue(any(close_colors(pixel(got, i, j), river, 20) for i in range(5)
                            for j in range(5)))
        self.assertFalse(close_colors(pixel(got, 2, 2), self.bg, 10))

    def test_icons_over_borders_and_routes(self):
        p = self.page
        a = self.spot["A"]
        # The big circle reaches over A's right side: magenta there, not the border.
        x, y = self.point(a, 0.866, 0.2)
        self.assertTrue(close_colors(p.pixel(x, y), "#ff00ff", 6))
        # The cyan square sits on the road: the square is over it.
        self.assertTrue(close_colors(p.pixel(*self.point(self.far, 0.0, 0.0)), "#00ffff", 6))
        self.assertTrue(close_colors(p.pixel(*self.point(self.far, 0.25, 0.0)), "#00ffff", 6))

    def test_borders_off_keep_the_shadow_ends(self):
        p = self.page
        p.key("v")
        p.settle()
        x, y = self.point(self.spot["B"], -0.433, -0.75)
        self.assertFalse(close_colors(p.pixel(x, y), self.bg, 10))
        p.key("v")


class Step1209PanTest(ScreenCase):
    """12.09: the pan test (a Stage 11 bug: icons missing after a pan until the next
    zoom). A map painted with patterned swatches, drop shadows on, labels on, zoomed in
    to hexes about 160 px across, panned to the far side in small steps: every hex on
    screen has its paint, bands, icons and labels; then the same while painting hex by
    hex; no error in the screen's console. It stays in the suite for every later stage."""

    size = (1000, 700)

    def prepare_user_data(self, folder):
        Step1209BordersOnTopTest.prepare_user_data(self, folder)

    def prepare(self, e):
        from hexmap.model import GridSpec
        d = e.doc
        d.new_map(GridSpec("Rectangle", True, 18, 12))
        pal = d.palette("pal_terrain")
        sw = {s.name: s for s in pal.swatches}
        names = ["forest", "desert", "hills", "mountain", "meadow", "badlands", "swamp", "tundra"]
        for h in d.view_order:
            s = sw[names[(h[0] // 2 + h[1] // 3) % len(names)]]
            d.set_paint(h, s.fill, link=(pal.id, s.id))
        self.swatches = sw

    def check_screen(self, step):
        """Every hex wholly on screen shows its paint, its bands, its icons and its label."""
        from hexmap.colors import blend, label_color_for
        p = self.page
        size = p.eval("hexplore.map.size")
        looks = self.looks()
        shown = p.eval(f"""(() => {{ const m = hexplore.map; const out = [];
            for (const [q, r] of m.hexes) {{ const [x, y] = m.centerOf(q, r);
              if (x > {size} && y > {size} && x < m.cssW - {size} && y < m.cssH - {size}) out.push([q, r, x, y]); }}
            return out; }})()""")
        self.assertTrue(shown, step)
        half = int(size * 0.92)
        for q, r, x, y in shown[::2]:
            look = looks.get((q, r), {})
            paint = look.get("s")
            if not isinstance(paint, str) or not paint.startswith("#"):
                continue
            box = _clip_pixels(p, int(x) - half, int(y) - half, 2 * half, 2 * half)
            colors = {}
            for j in range(0, 2 * half, 3):
                for i in range(0, 2 * half, 3):
                    c = pixel(box, i, j)
                    colors[c] = colors.get(c, 0) + 1

            def count(want, slack=8):
                return sum(n for c, n in colors.items() if close_colors(c, want, slack))
            self.assertGreater(count(paint), 40, (step, q, r, "paint"))
            if look.get("b"):
                self.assertGreater(count(blend(paint, "#000000", 0.45)), 10, (step, q, r, "bands"))
            for ref in look.get("i", []):
                if len(ref) > 1:   # a pattern colored from the hex
                    self.assertGreater(count(ref[1], 14) + count(blend(ref[1], "#000000", 0.45), 14),
                                       3, (step, q, r, "icons"))
            # The label: in the middle, every pixel looked at (its strokes are thin).
            label = label_color_for(look.get("c", paint))
            mid = _clip_pixels(p, int(x) - 24, int(y) - 10, 48, 20)
            ink = sum(1 for j in range(20) for i in range(48)
                      if close_colors(pixel(mid, i, j), label, 40))
            self.assertGreater(ink, 5, (step, q, r, "label"))

    def test_pan_across_zoomed_in(self):
        p = self.page
        p.key("c")   # coordinate labels on
        p.eval("""import('./hexmath.js').then(h => { const m = hexplore.map;
            m.zoomTo(160 / Math.sqrt(3), 0, 0); m.endGlide(); m.frameNow();
            const b = h.gridBounds(m.hexes, m.size, m.pointy);
            m.ox = 20 - b[0]; m.oy = 20 - b[1]; m.viewChanged(); })""")
        p.settle()
        self.assertAlmostEqual(p.eval("hexplore.map.size * Math.sqrt(3)"), 160, 0)
        # From the top left corner of the map to its bottom right one.
        total = p.eval("""import('./hexmath.js').then(h => { const m = hexplore.map;
            const b = h.gridBounds(m.hexes, m.size, m.pointy);
            return [b[2] + 40 - m.cssW - b[0], b[3] + 40 - m.cssH - b[1]]; })""")
        steps = 24
        for i in range(1, steps + 1):
            p.eval(f"hexplore.map.panBy({-total[0] / steps:.2f}, {-total[1] / steps:.2f}); true")
            p.settle()
            if i % 6 == 0:
                self.check_screen(f"pan {i}")
        self.assertEqual(p.errors, [])

    def test_pan_while_painting_hex_by_hex(self):
        p = self.page
        p.key("c")
        p.eval("""(() => { const m = hexplore.map; m.zoomTo(160 / Math.sqrt(3), 0, 0); m.endGlide();
            m.frameNow(); m.ox = 20; m.oy = 20; m.viewChanged(); })()""")
        p.settle()
        sw = self.swatches["high peaks"]
        p.eval(f"hexplore.link.request('swatch', {{palette: 'pal_terrain', swatch: '{sw.id}'}}); true")
        p.settle()
        hexes = p.eval("hexplore.map.hexes")
        line = [h for h in hexes if h[1] == 4][:16]
        p.eval(f"hexplore.link.request('stroke.begin', {{h: {line[0]}}}); true")
        for i, h in enumerate(line[1:], 1):
            p.eval(f"hexplore.link.request('stroke.hex', {{h: {h}}}); true")
            p.eval("hexplore.map.panBy(-60, -14); true")
            p.settle()
            self.assertEqual(p.eval(f"hexplore.map.look('{h[0]},{h[1]}').s"), sw.fill)
            if i % 5 == 0:
                self.check_screen(f"paint {i}")
        p.eval("hexplore.link.request('stroke.end'); true")
        p.settle()
        self.check_screen("end")
        self.assertEqual(p.errors, [])


def rgb(color):
    """'#rrggbb' as the browser writes a computed color."""
    return "rgb(%d, %d, %d)" % tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


class FrameCase(ScreenCase):
    """What the frame's tests share: finding, pointing at and reading its parts."""

    def rect(self, selector):
        return self.page.eval(f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
            if (!e) return null; const r = e.getBoundingClientRect();
            return [r.left, r.top, r.width, r.height]; }})()""")

    def point_at(self, selector, dx=0.5, dy=0.5):
        r = self.rect(selector)
        self.assertIsNotNone(r, selector)
        x, y = r[0] + r[2] * dx, r[1] + r[3] * dy
        self.page.move(x, y, origin=(0, 0))
        return x, y

    def css(self, selector, prop):
        return self.page.eval(f"getComputedStyle(document.querySelector({json.dumps(selector)}))"
                              f".getPropertyValue({json.dumps(prop)})")

    def setting(self, key):
        """The engine's value, once the screen's requests have all been answered."""
        self.page.wait("hexplore.link.waiting.size === 0")
        return self.on_engine(lambda e: e.settings.get(key))

    def open_menu(self, name):
        p = self.page
        p.eval(f"""(() => {{ const t = [...document.querySelectorAll('.hx-menubar-item')]
            .find(e => e.textContent === {json.dumps(name)}); const r = t.getBoundingClientRect();
            window.__menuAt = [r.left + r.width / 2, r.top + r.height / 2]; }})()""")
        x, y = p.eval("__menuAt")
        p.page_click(x, y)
        p.wait("hexplore.frame.menubar.isOpen()")

    def menu_item(self, label):
        """Click an item of the open menu by its label."""
        p = self.page
        r = p.eval(f"""(() => {{ const rows = [...document.querySelectorAll('.hx-menu-item')];
            const e = rows.reverse().find(e => e.querySelector('.hx-menu-label').textContent === {json.dumps(label)});
            if (!e) return null; const r = e.getBoundingClientRect();
            return [r.left + r.width / 2, r.top + r.height / 2]; }})()""")
        self.assertIsNotNone(r, label)
        p.move(r[0], r[1], origin=(0, 0))
        time.sleep(0.25)   # a submenu opens after a moment under the pointer
        p.page_click(r[0], r[1])


class Step1210FrameTest(FrameCase):
    """12.10: the frame as today: menu bar, toolbar row, left panel and divider, map,
    status bar; only what works; tooltips; the theme's colors."""

    def test_the_parts_in_their_places(self):
        p = self.page
        theme = self.on_engine(lambda e: e.theme_colors())
        menubar, toolbar = self.rect(".hx-menubar"), self.rect(".hx-toolbar")
        body, status = self.rect(".hx-body"), self.rect(".hx-status")
        mp = self.rect(".hx-map")
        self.assertEqual(menubar[1], 0)
        self.assertLess(menubar[1], toolbar[1])
        self.assertLess(toolbar[1], body[1])
        self.assertLess(body[1], status[1])
        self.assertAlmostEqual(status[1] + status[3], self.size[1], delta=0.5)
        # The map fills what the frame leaves, right of the folded left panel's strip.
        self.assertGreater(mp[0], 0)
        # The right panel (14.07), folded here, keeps its strip at the window's edge.
        strip = p.eval("document.querySelector('.hx-side-right').getBoundingClientRect().width")
        self.assertAlmostEqual(mp[0] + mp[2], self.size[0] - strip, delta=0.5)
        self.assertAlmostEqual(mp[1] + mp[3], status[1] - 1, delta=0.5)
        self.assertEqual(p.eval("[hexplore.map.cssW, hexplore.map.cssH]"), [mp[2], mp[3]])
        # In the theme's colors.
        self.assertEqual(self.css(".hx-toolbar", "background-color"), rgb(theme["toolbar"]))
        self.assertEqual(self.css(".hx-status", "color"), rgb(theme["muted"]))
        self.assertEqual(self.css(".hx-menubar", "background-color"), rgb(theme["toolbar"]))
        # The tools built so far (Stage 13 adds its own, TOOLS_BUILT), Select chosen; its
        # options row; Undo and Redo.
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-tools button')].map(b => b.textContent)"),
                         TOOLS_BUILT)
        self.assertEqual(p.eval("document.querySelector('.hx-toolbutton.hx-selected').textContent"),
                         "Select")
        self.assertEqual(p.eval("document.querySelector('.hx-tool-row:not(.hx-hidden)').textContent"),
                         "Click a hex to select it. Double-click opens it in a window.")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-bar-right button')].map(b => [b.textContent, b.disabled])"),
                         [["Undo", True], ["Redo", True], ["Clear paint", False],
                          ["Hold", False], ["Release", False]])   # Hold/Release: 16.05
        # The status bar: Select's hint at the left, the grid at the right.
        self.assertTrue(p.eval("document.querySelector('.hx-status-left').textContent")
                        .startswith("Click a hex to select it, Ctrl+click to add more"))
        size = p.eval("Math.round(hexplore.map.size)")
        self.assertEqual(p.eval("document.querySelector('.hx-status-right').textContent"),
                         f"Rectangle, pointy top    176 cells    0 painted    0 tagged    hex size {size} px")

    def test_the_status_bar_follows_the_map(self):
        p = self.page

        def paint(e):
            d = e.doc
            for h in list(d.view_order)[:5]:
                d.set_paint(h, "#9cc35b")
            d.add_level("Caves", len(d.levels))
            d.show_level("surface")
        self.on_engine(paint)
        p.wait("document.querySelector('.hx-status-right').textContent.includes('5 painted')")
        text = p.eval("document.querySelector('.hx-status-right').textContent")
        self.assertTrue(text.startswith("Level: Surface    Rectangle, pointy top    176 cells"), text)
        p.eval("hexplore.map.zoomTo(40, 200, 200); hexplore.map.endGlide(); true")
        p.wait("document.querySelector('.hx-status-right').textContent.endsWith('hex size 40 px')")

    def test_only_what_works(self):
        p = self.page
        view = p.eval("hexplore.frame.menubar.read(['View'])")
        self.assertEqual([v if isinstance(v, str) else v[0] for v in view], [
            "Fit Grid to Window", "Zoom In", "Zoom Out", "-", "Coordinate Labels",
            "Axial Coordinates", "Cube Coordinates", "Offset Coordinates", "Hex Borders",
            "Elevation Shading", "Elevation Shading...", "Show Images on Other Scales", "Routes from Other Levels",
            "Portals from Other Levels", "-", "Left Panel", "Right Panel", "Hover Window",
            "Routes in the Hover Window", "Show Other Levels", "Reset Panel Layout", "-",
            "Player View Window", "Lock Player View", "-",
            "Auto-expand Canvas", "-", "Theme"])
        # Nothing greyed out for later: every item can be used.
        self.assertTrue(all(v[3] for v in view if not isinstance(v, str)))
        # Every command a menu item shown names is one the screen has (14.01: a Gemini
        # piece's item shows, with its command, once the piece is built).
        cids = p.eval("""(() => { const out = []; const walk = (items) => { for (const it of items) {
            if (it.shown && !it.shown()) continue;
            if (it.cid) out.push(it.cid); if (it.items) walk(typeof it.items === 'function' ? it.items() : it.items); } };
            for (const m of hexplore.frame.menubar.menus) walk(m.items); return out; })()""")
        for cid in cids:
            self.assertTrue(p.eval(f"hexplore.commands.has('{cid}')"), cid)

    def test_menus_drawn_by_the_screen_with_their_keys(self):
        p = self.page
        theme = self.on_engine(lambda e: e.theme_colors())
        self.open_menu("View")
        self.assertEqual(self.css(".hx-menu", "background-color"), rgb(theme["panels"]))
        keys = p.eval("""Object.fromEntries([...document.querySelectorAll('.hx-menu-item')].map(e =>
            [e.querySelector('.hx-menu-label').textContent, e.querySelector('.hx-menu-key').textContent]))""")
        self.assertEqual((keys["Fit Grid to Window"], keys["Coordinate Labels"], keys["Hex Borders"],
                          keys["Show Other Levels"]), ("F", "C", "V", "G"))
        self.assertEqual(keys["Reset Panel Layout"], "")
        # Under the pointer, in the accent.
        self.point_at(".hx-menu-item")
        p.wait("!!document.querySelector('.hx-menu-item.hx-active')")
        self.assertEqual(self.css(".hx-menu-item.hx-active", "background-color"), rgb(theme["accent"]))
        # A click runs the item and closes the menu.
        self.menu_item("Coordinate Labels")
        p.wait("hexplore.map.showLabels === true")
        self.assertFalse(p.eval("hexplore.frame.menubar.isOpen()"))
        self.open_menu("View")
        self.menu_item("Cube Coordinates")
        p.wait("hexplore.map.coordMode === 'Cube'")
        self.open_menu("View")
        ticks = p.eval("""Object.fromEntries([...document.querySelectorAll('.hx-menu-item')].map(e =>
            [e.querySelector('.hx-menu-label').textContent, e.getAttribute('aria-checked')]))""")
        self.assertEqual((ticks["Coordinate Labels"], ticks["Cube Coordinates"], ticks["Axial Coordinates"]),
                         ("true", "true", "false"))
        # A click outside closes it, without doing anything there.
        p.page_click(600, 400)
        p.wait("!hexplore.frame.menubar.isOpen()")

    def test_menus_by_keys(self):
        p = self.page
        p.key("F10")
        p.wait("hexplore.frame.menubar.isOpen()")
        # Keys go to the open menu, not to the map: C doesn't turn the labels on.
        p.key("c")
        self.assertFalse(p.eval("hexplore.map.showLabels"))
        self.assertEqual(p.eval("document.querySelector('.hx-menu-item.hx-active .hx-menu-label').textContent"),
                         "New Map")   # F10 opens the first menu, File (12.11 on)
        p.key("Right")
        p.key("Right")
        self.assertEqual(p.eval("document.querySelector('.hx-menubar-item.hx-open').textContent"), "View")
        self.assertEqual(p.eval("document.querySelector('.hx-menu-item.hx-active .hx-menu-label').textContent"),
                         "Fit Grid to Window")
        for _ in range(3):
            p.key("Down")   # Zoom In, Zoom Out, Coordinate Labels
        p.key("Return")
        p.wait("hexplore.map.showLabels === true")
        self.assertEqual(p.eval("hexplore.frame.menubar.ran.slice(-1)[0]"), "Coordinate Labels")
        p.key("F10")
        p.wait("hexplore.frame.menubar.isOpen()")
        p.key("Escape")
        p.wait("!hexplore.frame.menubar.isOpen()")
        # Closed, the keys are the map's again.
        p.key("c")
        p.wait("hexplore.map.showLabels === false")

    def test_every_control_has_a_tooltip(self):
        p = self.page

        def two_levels(e):
            e.doc.add_level("Caves", len(e.doc.levels))
            e.doc.add_scale("Local")
        self.on_engine(two_levels)
        p.wait("!document.querySelector('.hx-levels').classList.contains('hx-hidden')")
        self.open_menu("View")
        self.menu_item("Left Panel")
        p.wait("!hexplore.frame.left.collapsed")
        without = p.eval("""[...document.querySelectorAll('.hx-frame button, .hx-frame [role=checkbox], .hx-frame input, .hx-frame select')]
            .filter(e => e.offsetParent !== null && !e.closest('[data-tip]')).map(e => e.outerHTML.slice(0, 80))""")
        self.assertEqual(without, [])
        # Shown after 0.6 s of rest, with the command's keys, not before.
        self.point_at(".hx-toolbutton[data-tool=paint]")
        time.sleep(0.3)
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))
        p.wait("hexplore.frame.tips.shown() !== null", timeout=3)
        tip = p.eval("hexplore.frame.tips.shown()")
        self.assertEqual(tip["text"], "Swatch Tool (2)")
        theme = self.on_engine(lambda e: e.theme_colors())
        self.assertEqual(self.css(".hx-tip", "background-color"), rgb(theme["fields"]))
        # Kept on screen: Redo is at the right edge.
        self.point_at("[data-cmd='clear_paint']")
        p.wait("hexplore.frame.tips.shown() && hexplore.frame.tips.shown().text.startsWith('Take')", timeout=3)
        tip = p.eval("hexplore.frame.tips.shown()")
        self.assertEqual(tip["text"], "Take the paint off every hex of the Level you work on (asks first)")
        r = tip["rect"]
        self.assertGreaterEqual(r["left"], 0)
        self.assertLessEqual(r["right"], self.size[0])
        self.point_at("[data-cmd='edit.redo']")
        p.wait("hexplore.frame.tips.shown() && hexplore.frame.tips.shown().text.startsWith('Redo')", timeout=3)
        tip = p.eval("hexplore.frame.tips.shown()")
        self.assertEqual(tip["text"], "Redo (Ctrl+Y)")
        r = tip["rect"]
        self.assertGreaterEqual(r["left"], 0)
        self.assertLessEqual(r["right"], self.size[0])
        # A press hides it.
        p.press(r["left"] - 40, 20, origin=(0, 0))
        p.release_mouse(r["left"] - 40, 20, origin=(0, 0))
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))

    def test_tools_buttons_and_keys(self):
        p = self.page
        p.click_element(".hx-toolbutton[data-tool=paint]")
        p.wait("hexplore.frame.tool === 'paint'")
        self.assertTrue(p.eval("document.querySelector('.hx-status-left').textContent")
                        .startswith("Click or drag to paint."))
        self.assertEqual(p.eval("document.querySelector('.hx-toolbutton.hx-selected').dataset.tool"), "paint")
        p.key("1")
        p.wait("hexplore.frame.tool === 'select'")
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")

    def test_undo_and_redo_buttons(self):
        p = self.page
        h = self.on_engine(lambda e: list(e.doc.view_order)[3])
        self.on_engine(lambda e: e.doc.set_paint(h, "#9cc35b"))
        p.wait("!document.querySelector('[data-cmd=\"edit.undo\"]').disabled")
        p.click_element("[data-cmd='edit.undo']")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === 'E'")
        p.wait("!document.querySelector('[data-cmd=\"edit.redo\"]').disabled")
        p.click_element("[data-cmd='edit.redo']")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === '#9cc35b'")

    def test_text_boxes_take_typing_at_once(self):
        p = self.page
        p.eval("""import('./dialogs.js').then(m => { const i = document.createElement('input');
            i.id = 'box'; i.value = 'old'; document.querySelector('.hx-toolbar').appendChild(i);
            m.takeTyping(i); })""")
        p.wait("document.activeElement && document.activeElement.id === 'box'")
        p.key("n")
        p.key("e")
        p.key("w")
        self.assertEqual(p.eval("box.value"), "new")

    def test_interface_icons_from_their_svgs_in_the_theme(self):
        p = self.page
        theme = self.on_engine(lambda e: e.theme_colors())
        chevron = ".hx-side-chevron svg"
        p.wait(f"!!document.querySelector('{chevron}')")
        self.assertEqual(p.eval(f"document.querySelector('.hx-side-chevron').dataset.icon"), "chevron-right")
        self.assertEqual(self.rect(chevron)[2:], [14, 14])
        self.assertEqual(self.css(f"{chevron} polygon", "fill"), rgb(theme["muted"]))
        # Another theme: the icons follow at once.
        p.eval("""import('./theme.js').then(m => m.applyTheme({id: 'test', colors: {muted: '#123456'}}))""")
        self.assertEqual(self.css(f"{chevron} polygon", "fill"), rgb("#123456"))
        # Sharp at twice the display scale: drawn as vectors, not pictures.
        self.assertEqual(p.eval("document.querySelectorAll('.hx-frame img').length"), 0)


class Step1210PanelsTest(FrameCase):
    """12.10: the left panel and its divider, View > Left Panel, Reset Panel Layout."""

    def test_the_left_panel_folds_and_unfolds(self):
        p = self.page
        self.assertTrue(p.eval("hexplore.frame.left.collapsed"))   # folded: it holds nothing yet
        x0 = self.rect(".hx-map")[0]
        p.click_element(".hx-side-strip")
        p.wait("!hexplore.frame.left.collapsed")
        self.assertEqual(self.rect(".hx-side-column")[2], 345)
        self.assertAlmostEqual(self.rect(".hx-map")[0], x0 + 345 + 6, delta=0.5)
        p.wait("hexplore.settings.screen_left_collapsed === false")
        self.assertIs(self.setting("screen_left_collapsed"), False)
        self.assertEqual(p.eval("document.querySelector('.hx-side-chevron').dataset.icon"), "chevron-left")
        self.open_menu("View")
        self.menu_item("Left Panel")
        p.wait("hexplore.frame.left.collapsed")
        p.wait("hexplore.settings.screen_left_collapsed === true")

    def test_the_divider_sets_the_width_kept_for_next_time(self):
        p = self.page
        self.open_menu("View")
        self.menu_item("Left Panel")
        p.wait("!hexplore.frame.left.collapsed")
        d = self.rect(".hx-divider")
        x, y = d[0] + 3, d[1] + 200
        o = (0, 0)
        p.move(x, y, origin=o)
        p.press(x, y, origin=o)
        p.move(x + 50, y, buttons=1, origin=o)
        p.move(x + 100, y, buttons=1, origin=o)
        p.release_mouse(x + 100, y, origin=o)
        p.wait("hexplore.settings.left_width === 445")
        self.assertEqual(self.setting("left_width"), 445)
        self.assertEqual(self.rect(".hx-side-column")[2], 445)
        p.settle()
        self.assertEqual(p.eval("hexplore.map.cssW"), self.rect(".hx-map")[2])
        # Dragged far, the map keeps at least 240 px.
        x = self.rect(".hx-divider")[0] + 3
        p.move(x, y, origin=o)
        p.press(x, y, origin=o)
        p.move(self.size[0] - 2, y, buttons=1, origin=o)   # as far as the window goes
        p.release_mouse(self.size[0] - 2, y, origin=o)
        p.settle()
        self.assertGreaterEqual(self.rect(".hx-map")[2], 240)
        # The next start keeps it.
        p.wait("hexplore.settings.left_width > 445")
        width = self.setting("left_width")
        self.open_screen()
        self.assertEqual(self.rect(".hx-side-column")[2], width)
        # View > Reset Panel Layout: back to its default width.
        self.open_menu("View")
        self.menu_item("Reset Panel Layout")
        p = self.page
        p.wait("hexplore.settings.left_width === null")
        self.assertEqual(self.rect(".hx-side-column")[2], 345)
        self.assertIsNone(self.setting("left_width"))

    def test_the_old_screens_width_is_shared(self):
        p = self.page
        self.on_engine(lambda e: e.set_setting("left_width", 300))
        p.wait("hexplore.settings.left_width === 300")
        self.assertEqual(p.eval("hexplore.frame.left.width()"), 300)


class Step1210FloatingTest(FrameCase):
    """12.10: floating panels, one piece for all of them (the hover window first, 12.14),
    and the stash."""

    size = (1000, 700)

    def make(self, key="test", title="Test panel"):
        self.page.eval(f"""import('./floating.js').then(m => {{
            const f = new m.Floater(hexplore.frame, {json.dumps(key)}, {json.dumps(title)},
                {{width: 220, symbol: 'view'}});
            f.body.style.height = '120px'; window.__f = f; f.show(); }})""")
        self.page.wait("!!window.__f")
        self.page.settle()   # its icons in

    def head(self):
        r = self.rect(".hx-float[data-panel=test] .hx-float-title")
        return r[0] + 20, r[1] + r[3] / 2

    def test_dragged_by_its_header_kept_inside_and_remembered(self):
        p = self.page
        self.make()
        mp = self.rect(".hx-map")
        f = self.rect(".hx-float[data-panel=test]")
        # Its default place: the map's top right corner, 12 px in.
        self.assertAlmostEqual(f[0] + f[2], mp[0] + mp[2] - 12, delta=0.5)
        self.assertAlmostEqual(f[1], mp[1] + 12, delta=0.5)
        self.assertEqual(p.eval("document.querySelector('[data-panel=test] .hx-float-title').textContent"), "TEST PANEL")
        x, y = self.head()
        o = (0, 0)
        p.move(x, y, origin=o)
        p.press(x, y, origin=o)
        p.move(x - 200, y + 100, buttons=1, origin=o)
        p.move(1, self.size[1] - 1, buttons=1, origin=o)   # past the map: kept inside it
        p.release_mouse(1, self.size[1] - 1, origin=o)
        f = self.rect(".hx-float[data-panel=test]")
        self.assertAlmostEqual(f[0], mp[0], delta=0.5)
        self.assertAlmostEqual(f[1] + f[3], mp[1] + mp[3], delta=0.5)
        p.wait("!!(hexplore.settings.floating || {}).test")
        spot = self.setting("floating")["test"]
        self.assertEqual(spot, {"x": 0, "y": 0, "anchor": "bottom", "side": "left"})
        # It keeps to its corner as the window changes size.
        p.send("Emulation.setDeviceMetricsOverride", {"width": 900, "height": 600,
                                                      "deviceScaleFactor": 1, "mobile": False})
        p.settle()
        mp = self.rect(".hx-map")
        f = self.rect(".hx-float[data-panel=test]")
        self.assertAlmostEqual(f[1] + f[3], mp[1] + mp[3], delta=0.5)
        # Made again (the next start), it is where it was left.
        p.eval("__f.el.remove(); hexplore.frame.floaters.splice(hexplore.frame.floaters.indexOf(__f), 1); window.__f = null; true")
        self.make()
        f = self.rect(".hx-float[data-panel=test]")
        self.assertAlmostEqual(f[0], mp[0], delta=0.5)
        self.assertAlmostEqual(f[1] + f[3], mp[1] + mp[3], delta=0.5)

    def test_stashed_and_brought_back(self):
        p = self.page
        before = self.setting("stashed")   # the old screen's own, kept as they are
        self.make()
        p.click_element(".hx-float[data-panel=test] [data-tool=stash]")
        p.wait("!__f.visible")
        self.assertEqual(self.setting("stashed"), before + ["test"])
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"),
                         "Test panel is stashed. Its button at the top of the left panel brings it back.")
        # The left panel is folded: its button is down the strip.
        self.assertTrue(p.eval("!!document.querySelector('.hx-stash-column [data-stash=test]')"))
        p.wait("!!document.querySelector('[data-stash=test] svg')")
        self.assertEqual(p.eval("document.querySelector('[data-stash=test] .hx-icon').dataset.icon"),
                         "stash-view")
        p.click_element(".hx-side-chevron")
        p.wait("!!document.querySelector('.hx-stash-row [data-stash=test]')")
        p.click_element(".hx-stash-row [data-stash=test]")
        p.wait("__f.visible")
        self.assertEqual(self.setting("stashed"), before)

    def test_keys_of_panels_this_screen_hasnt_are_kept(self):
        p = self.page
        self.on_engine(lambda e: e.set_setting("stashed", ["no such panel"]))
        p.wait("(hexplore.settings.stashed || []).length === 1")
        self.make()
        p.click_element(".hx-float[data-panel=test] [data-tool=stash]")
        p.wait("(hexplore.settings.stashed || []).length === 2")
        self.assertEqual(self.setting("stashed"), ["no such panel", "test"])
        self.assertEqual(p.eval("[...document.querySelectorAll('[data-stash]')].map(b => b.dataset.stash)"), ["test"])
        # Reset Panel Layout brings this screen's back and leaves the others; since 14.11
        # it stashes the left panel's default stashes again, as today.
        self.open_menu("View")
        self.menu_item("Reset Panel Layout")
        p.wait("__f.visible")
        defaults = [f"section:{t}" for t in p.eval("hexplore.frame.layoutDefaults.stashedSections")
                    if p.eval(f"hexplore.frame.stash.items.has('section:{t}')")]
        self.assertEqual(self.setting("stashed"), ["no such panel"] + defaults)


class Step1210LevelsTest(FrameCase):
    """12.10: the Level control and the breadcrumb strip."""

    def prepare(self, e):
        d = e.doc
        self.caves = d.add_level("Caves", len(d.levels))
        d.show_level("surface")
        d.add_scale("Local")

    def test_the_level_control(self):
        p = self.page
        self.assertEqual(p.eval("document.querySelector('.hx-levels-name').innerText"),
                         "Surface\nLevel 1 of 2, top first")
        self.assertTrue(p.eval("hexplore.frame.levelUp.disabled"))
        p.click_element(".hx-levels button:nth-of-type(2)")
        p.wait(f"hexplore.map.sheet[0] === '{self.caves}'")
        p.wait("document.querySelector('.hx-levels-name').innerText === 'Caves\\nLevel 2 of 2, top first'")
        self.assertTrue(p.eval("hexplore.frame.levelDown.disabled"))
        p.click_element(".hx-levels .hx-check")
        p.wait("document.querySelector('.hx-levels .hx-check').getAttribute('aria-checked') === 'true'")
        p.wait("!!document.querySelector('.hx-levels .hx-check .hx-icon[data-icon=ttk-check-on] svg')")
        p.click_element(".hx-levels button:first-child")
        p.wait("hexplore.map.sheet[0] === 'surface'")

    def test_the_breadcrumb_below_the_top_scale(self):
        p = self.page
        self.assertTrue(p.eval("document.querySelector('.hx-crumbs').classList.contains('hx-hidden')"))
        h = self.on_engine(lambda e: list(e.doc.view_order)[30])
        p.eval(f"hexplore.ask('scale.dive', {{h: {list(h)}}}); true")
        p.wait("!document.querySelector('.hx-crumbs').classList.contains('hx-hidden')")
        self.assertEqual(p.eval("document.querySelector('.hx-crumbs-trail').innerText.replace(/\\s+/g, ' ')"),
                         f"Surface: Base > Local ({h[0]}, {h[1]})")
        self.assertEqual(p.eval("document.querySelector('.hx-crumbs-right').innerText.replace(/\\s+/g, ' ')"),
                         "The smallest Scale. Back up")
        # The map moved down for it, and the bench still finds its hexes.
        mp = self.rect(".hx-map")
        self.assertAlmostEqual(mp[1], self.rect(".hx-crumbs")[1] + self.rect(".hx-crumbs")[3], delta=0.5)
        p.click_element(".hx-crumbs .hx-crumb.hx-link")
        p.wait("document.querySelector('.hx-crumbs').classList.contains('hx-hidden')")
        p.eval(f"hexplore.ask('scale.dive', {{h: {list(h)}}}); true")
        p.wait("!document.querySelector('.hx-crumbs').classList.contains('hx-hidden')")
        p.click_element(".hx-crumbs-right button")
        p.wait("document.querySelector('.hx-crumbs').classList.contains('hx-hidden')")


class Step1211FileEditTest(FrameCase):
    """12.11: File and Edit in the new screen, with the old screen's questions."""

    def prepare(self, e):
        from test_stage12 import FakeNative
        self.native = e.native = FakeNative(answer=None, path=os.path.join(self.tmp, "saved.hexmap"))
        self.hexes = list(e.doc.view_order)

    def paint(self, i=0, color="#9cc35b"):
        h = self.hexes[i]
        self.page.eval(f"hexplore.link.request('swatch', {{color: '{color}'}}); "
                       f"hexplore.link.request('fill', {{h: {list(h)}}}); true")
        self.page.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === '{color}'")
        return h

    def dialog(self):
        return self.page.eval("""(() => { const d = document.querySelector('.hx-dialog');
            return d ? {title: d.querySelector('.hx-dialog-title').textContent,
                        text: (d.querySelector('.hx-dialog-text') || {}).textContent || '',
                        buttons: [...d.querySelectorAll('.hx-dialog-buttons button')].map(b => b.textContent),
                        check: d.querySelector('.hx-dialog-check') ? d.querySelector('.hx-dialog-check').innerText.trim() : null} : null; })()""")

    def answer(self, label):
        p = self.page
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval(f"""(() => {{ const b = [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === {json.dumps(label)}); const r = b.getBoundingClientRect();
            window.__at = [r.left + r.width / 2, r.top + r.height / 2]; }})()""")
        x, y = p.eval("__at")
        p.page_click(x, y)
        p.wait("!document.querySelector('.hx-dialog')")

    def test_the_menus(self):
        p = self.page
        names = p.eval("hexplore.frame.menubar.menus.map(m => m.label)")
        self.assertEqual(names, ["File", "Edit", "View", "Mode", "Help"])   # Mode: 14.09, Help: 15.02
        # Import Image... shows once image layers' piece is built (14.01, Stage 14b).
        imports = [["Import Image...", "", None, True]] if p.eval(
            "hexplore.pieces.images.built") else []
        # So does Find... once Find is built.
        finds = [["Find...", "Ctrl+F", None, True]] if p.eval("hexplore.pieces.find.built") else []
        self.assertEqual(p.eval("hexplore.frame.menubar.read(['File'])"), [
            ["New Map", "", None, True], ["Open Map...", "", None, True],
            ["Save", "Ctrl+S", None, True], ["Save As...", "Ctrl+Shift+S", None, True], "-",
            *imports, ["Export Image...", "Ctrl+E", None, True],
            ["Clear Player Layer...", "", None, True], "-", ["Quit", "", None, True]])
        self.assertEqual(p.eval("hexplore.frame.menubar.read(['Edit'])"), [
            ["Undo", "Ctrl+Z", None, False], ["Redo", "Ctrl+Y", None, False], "-",
            ["Clear Paint", "", None, True], ["Clear Selection", "Esc", None, True], "-",
            ["Palettes...", "", None, True], ["Icon Palettes...", "", None, True],
            ["Route Palettes...", "", None, True], ["Placeholder Names...", "", None, True],
            ["Auto-tag Rules...", "", None, True], ["Players' View...", "", None, True],
            *finds, "-", ["Shortcuts...", "", None, True]])
        self.paint()
        p.wait("hexplore.mapInfo.undo === 'Fill'")
        self.assertEqual(p.eval("hexplore.frame.menubar.read(['Edit'])")[0], ["Undo Fill", "Ctrl+Z", None, True])
        view = p.eval("hexplore.frame.menubar.read(['View'])")
        on = self.setting("auto_expand")
        self.assertEqual(view[-4:-2], ["-", ["Auto-expand Canvas", "", on, True]])

    def test_save_with_ctrl_s_says_so(self):
        p = self.page
        self.paint()
        p.wait("document.title === '*Untitled - Hexplore'")
        p.key("Ctrl+s")
        p.wait("document.title === 'saved.hexmap - Hexplore'")
        p.wait("document.querySelector('.hx-status-left').textContent === 'Saved saved.hexmap'")
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "saved.hexmap")))
        self.assertEqual(self.native.asked, [("save_path", "Untitled.hexmap")])
        # Save As... asks again.
        self.native.path = os.path.join(self.tmp, "other.hexmap")
        p.key("Ctrl+Shift+s")
        p.wait("document.title === 'other.hexmap - Hexplore'")

    def file(self, label):
        self.open_menu("File")
        self.menu_item(label)

    def test_new_map_asks_before_losing_changes(self):
        p = self.page
        self.paint()
        self.file("New Map")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertEqual(self.dialog(), {
            "title": "Save changes to Untitled?",
            "text": "Your changes will be lost if you don't save them.",
            "buttons": ["Save", "Don't Save", "Cancel"], "check": None})
        # Keys are the question's while it is open: Ctrl+Z does nothing.
        p.key("Ctrl+z")
        h = self.hexes[0]
        self.assertEqual(p.eval(f"hexplore.map.look('{h[0]},{h[1]}').s"), "#9cc35b")
        self.answer("Cancel")
        self.assertEqual(p.eval("document.title"), "*Untitled - Hexplore")
        self.file("New Map")
        self.answer("Don't Save")
        p.wait("document.title === 'Untitled - Hexplore'")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === 'E'")
        # Save: the map is saved first (asking where), then the new one comes.
        self.paint()
        self.file("New Map")
        self.answer("Save")
        p.wait("document.title === 'Untitled - Hexplore' && hexplore.snapshotsTaken() >= 3")
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "saved.hexmap")))

    def test_open_from_the_systems_window(self):
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from stage12_helpers import build_everything
        p = self.page
        d = Document(starter_library())
        build_everything(d)
        path = os.path.join(self.tmp, "rich.hexmap")
        storage.write_map(path, d)
        self.native.path = path
        self.file("Open Map...")
        p.wait("document.title === 'rich.hexmap (Surface, Base) - Hexplore'")
        self.assertEqual(self.native.asked, [("open_path",)])
        bad = os.path.join(self.tmp, "bad.hexmap")
        with open(bad, "w") as f:
            f.write("not a map")
        self.native.path = bad
        self.file("Open Map...")
        p.wait("!!document.querySelector('.hx-dialog')")
        got = self.dialog()
        self.assertEqual(got["title"], "Open failed")
        self.assertTrue(got["text"].startswith("Could not read this map file:"))
        self.answer("OK")

    def test_clear_paint_asks_first(self):
        p = self.page
        h = self.paint(3)
        p.click_element("[data-cmd='clear_paint']")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertEqual(self.dialog(), {
            "title": "Clear Paint", "text": "Clear all paint on this Level and Scale? You can undo this.",
            "buttons": ["Clear", "Cancel"], "check": "Don't ask again"})
        self.answer("Cancel")
        self.assertEqual(p.eval(f"hexplore.map.look('{h[0]},{h[1]}').s"), "#9cc35b")
        p.click_element("[data-cmd='clear_paint']")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.click_element(".hx-dialog-check")
        self.answer("Clear")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === 'E'")
        self.assertIn("clear_paint", self.setting("dont_ask"))
        # Not asked again; undo brings the paint back.
        p.key("Ctrl+z")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === '#9cc35b'")
        self.open_menu("Edit")
        self.menu_item("Clear Paint")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === 'E'")
        self.assertIsNone(self.dialog())

    def test_quit_asks_then_closes_the_window(self):
        p = self.page
        p.eval("window.__closed = 0; window.close = () => { window.__closed += 1; }; true")
        self.paint()
        self.open_menu("File")
        self.menu_item("Quit")
        self.answer("Cancel")
        self.assertEqual(p.eval("__closed"), 0)
        self.assertFalse(self.on_engine(lambda e: e.quitting))
        self.open_menu("File")
        self.menu_item("Quit")
        self.answer("Don't Save")
        p.wait("__closed === 1")
        self.assertTrue(self.on_engine(lambda e: e.quitting))
        self.engine._stopped.wait(10)   # the window stayed open (a stub): stopped anyway
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertEqual(self.dialog()["title"], "Hexplore has stopped")

    def test_auto_expand_and_clear_selection(self):
        p = self.page
        self.assertIs(self.setting("auto_expand"), True)   # on by default, as today
        self.open_menu("View")
        self.menu_item("Auto-expand Canvas")
        p.wait("hexplore.settings.auto_expand === false")
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"),
                         "Auto-expand is off.")
        self.open_menu("View")
        self.menu_item("Auto-expand Canvas")
        p.wait("hexplore.settings.auto_expand === true")
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"),
                         "Auto-expand is on: painting near the edge grows the map.")
        self.assertIs(self.setting("auto_expand"), True)
        self.on_engine(lambda e: next(iter(e.screens.values())).selection.set_many({self.hexes[2]}, anchor=self.hexes[2]))
        p.key("Escape")
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.on_engine(lambda e: len(next(iter(e.screens.values())).selection.hexes)), 0)


class ShortcutsCase(FrameCase):
    """A map with two Levels and a Scale below, and the user's keys from `keys_settings`."""

    keys_settings = {}

    def prepare_user_data(self, folder):
        from hexmap.settings import Settings
        os.makedirs(folder, exist_ok=True)
        s = Settings(os.path.join(folder, "settings.json"))
        for k, v in self.keys_settings.items():
            s.set(k, v)
        s.save()

    def prepare(self, e):
        from test_stage12 import FakeNative
        d = e.doc
        self.caves = d.add_level("Caves", len(d.levels))
        d.show_level("surface")
        d.add_scale("Local")
        self.native = e.native = FakeNative(path=os.path.join(self.tmp, "keys.hexmap"))
        self.hexes = list(d.view_order)

    def press(self, spec):
        """Press a key; what it did: (command, ran)."""
        p = self.page
        p.eval("hexplore.keys.last = null; true")
        p.key(spec)
        p.wait("hexplore.keys.last !== null")
        last = p.eval("hexplore.keys.last")
        return last.get("command"), last.get("ran")

    def check_keys(self, k):
        """The Stage 12 commands by their keys in the layout `k` maps them to."""
        p = self.page
        self.assertEqual(self.press(k["tool.paint"]), ("tool.paint", True))
        self.assertEqual(p.eval("hexplore.frame.tool"), "paint")
        self.assertEqual(self.press(k["tool.select"]), ("tool.select", True))
        self.assertEqual(p.eval("hexplore.frame.tool"), "select")
        self.press(k["view.labels"])
        p.wait("hexplore.map.showLabels === true")
        self.press(k["view.gaps"])
        p.wait("hexplore.settings.gaps && hexplore.settings.gaps.paint === false")
        p.eval("hexplore.map.zoomTo(60, 100, 100); hexplore.map.endGlide(); true")
        p.settle()
        size = p.eval("hexplore.map.size")
        self.press(k["view.fit"])
        p.wait(f"hexplore.map.size !== {size}")
        ox = p.eval("hexplore.map.ox")
        self.press(k["view.pan_left"])
        self.assertAlmostEqual(p.eval("hexplore.map.ox"), ox + 60, 3)
        self.press(k["view.pan_right"])
        self.press(k["view.pan_up"])
        self.press(k["view.pan_down"])
        self.assertAlmostEqual(p.eval("hexplore.map.ox"), ox, 3)
        self.press(k["level.down"])
        p.wait(f"hexplore.map.sheet[0] === '{self.caves}'")
        self.press(k["level.up"])
        p.wait("hexplore.map.sheet[0] === 'surface'")
        self.press(k["level.ghost"])
        p.wait("hexplore.mapInfo.others_shown === true")
        h = self.hexes[30]
        p.eval(f"hexplore.ask('scale.dive', {{h: {list(h)}}}); true")
        p.wait("hexplore.map.sheet[1] === 1")
        self.press(k["scale.up"])
        p.wait("hexplore.map.sheet[1] === 0")
        p.eval(f"hexplore.link.request('swatch', {{color: '#123456'}}); "
               f"hexplore.link.request('fill', {{h: {list(h)}}}); true")
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === '#123456'")
        self.press(k["edit.undo"])
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === 'E'")
        self.press(k["edit.redo"])
        p.wait(f"hexplore.map.look('{h[0]},{h[1]}').s === '#123456'")
        self.press(k["file.save"])
        p.wait("document.title.startsWith('keys.hexmap')")
        self.native.path = os.path.join(self.tmp, "again.hexmap")
        self.press(k["file.save_as"])
        p.wait("document.title.startsWith('again.hexmap')")
        self.assertEqual(self.press(k["edit.clear_selection"]), ("edit.clear_selection", True))


ORTHODOX_KEYS = {"tool.select": "1", "tool.paint": "2", "view.labels": "c", "view.gaps": "v",
                 "view.fit": "f", "view.pan_left": "Alt+a", "view.pan_right": "Alt+d",
                 "view.pan_up": "Alt+w", "view.pan_down": "Alt+s", "level.down": "z",
                 "level.up": "x", "level.ghost": "g", "scale.up": "b", "edit.undo": "Ctrl+z",
                 "edit.redo": "Ctrl+y", "file.save": "Ctrl+s", "file.save_as": "Ctrl+Shift+s",
                 "edit.clear_selection": "Escape"}
# What Stage 13 builds, step by step (13.01 on): the toolbar's tools, and the commands
# that now do something (their keys are tested in test_screen_stage13).
TOOLS_BUILT = ["Select", "Swatches", "Icons", "Move", "Erase", "Routes", "Portals", "Tokens"]
# Built in Stage 13 (the tools), 14.09 (the modes), and 15.15 (Export): tested there.
COMMANDS_BUILT_LATER = {"tool.stamp", "tool.move", "tool.path", "tool.erase", "tool.link",
                        "mode.paint", "mode.annotate", "mode.showcase", "mode.next",
                        "file.export"}

SOUTHPAW_KEYS = dict(ORTHODOX_KEYS, **{
    "tool.select": "0", "tool.paint": "9", "view.labels": "comma", "view.gaps": "m",
    "view.fit": "j", "view.pan_left": "Alt+k", "view.pan_right": "Alt+semicolon",
    "view.pan_up": "Alt+o", "view.pan_down": "Alt+l", "level.down": "slash",
    "level.up": "period", "level.ghost": "h", "scale.up": "n"})


class Step1212OrthodoxTest(ShortcutsCase):
    """12.12: the keys in the Orthodox layout."""

    def test_every_stage_12_key(self):
        self.check_keys(ORTHODOX_KEYS)

    def test_unbuilt_commands_do_nothing_and_keep_their_keys(self):
        p = self.page
        for spec, cid in (("3", "tool.stamp"), ("4", "tool.move"), ("q", "tool.erase"),
                          ("w", "tool.path"), ("e", "tool.link"), ("F1", "mode.paint"),
                          ("F2", "mode.annotate"), ("F3", "mode.showcase"), ("Tab", "mode.next"),
                          ("Ctrl+f", "find.focus"), ("Ctrl+e", "file.export")):
            if cid in COMMANDS_BUILT_LATER:
                continue   # built in Stage 13 or 14.09: tested there
            if cid == "find.focus" and p.eval("hexplore.pieces.find.built"):
                continue   # Find is built (Stage 14b): tested in test_screen_find
            self.assertEqual(self.press(spec), (cid, False), spec)
        self.assertEqual(p.eval("hexplore.frame.tool"), "select")
        self.assertFalse(p.eval("hexplore.frame.menubar.isOpen()"))
        # A key with no command does nothing either.
        self.assertEqual(self.press("t"), (None, False))

    def test_keys_dont_fire_while_typing(self):
        p = self.page
        p.eval("""import('./dialogs.js').then(m => { const i = document.createElement('input');
            i.id = 'box'; document.querySelector('.hx-toolbar').appendChild(i); m.takeTyping(i); })""")
        p.wait("document.activeElement && document.activeElement.id === 'box'")
        for spec in ("c", "2", "g", "Alt+d"):
            p.key(spec)
        self.assertEqual(p.eval("box.value"), "c2g")
        self.assertFalse(p.eval("hexplore.map.showLabels"))
        self.assertEqual(p.eval("hexplore.frame.tool"), "select")
        # Ctrl+Z is the text box's; Ctrl+S saves, as today (Ctrl and the F keys work
        # while you type).
        self.assertIsNone(self.press("Ctrl+z")[0])
        self.press("Ctrl+s")
        p.wait("document.title.startsWith('keys.hexmap')")

    def test_the_menus_show_the_keys(self):
        p = self.page
        view = {v[0]: v[1] for v in p.eval("hexplore.frame.menubar.read(['View'])") if not isinstance(v, str)}
        self.assertEqual((view["Fit Grid to Window"], view["Coordinate Labels"], view["Hex Borders"],
                          view["Show Other Levels"]), ("F", "C", "V", "G"))


class Step1212SouthpawTest(ShortcutsCase):
    """12.12: the same in the Southpaw layout: every key at its mirror place."""

    keys_settings = {"shortcut_layout": "southpaw"}

    def test_every_stage_12_key(self):
        self.check_keys(SOUTHPAW_KEYS)

    def test_the_menus_and_tooltips_show_the_layouts_keys(self):
        p = self.page
        view = {v[0]: v[1] for v in p.eval("hexplore.frame.menubar.read(['View'])") if not isinstance(v, str)}
        self.assertEqual((view["Fit Grid to Window"], view["Coordinate Labels"], view["Hex Borders"],
                          view["Show Other Levels"]), ("J", ",", "M", "H"))
        self.point_at(".hx-toolbutton[data-tool=paint]")
        p.wait("hexplore.frame.tips.shown() !== null", timeout=3)
        self.assertEqual(p.eval("hexplore.frame.tips.shown().text"), "Swatch Tool (9)")

    def test_f10_is_showcase_here_not_the_menu(self):
        p = self.page
        self.assertEqual(self.press("F10"), ("mode.showcase", True))   # the modes: 14.09
        p.wait("hexplore.modes.mode === 'showcase'")
        self.assertFalse(p.eval("hexplore.frame.menubar.isOpen()"))


class Step1212ChangedKeysTest(ShortcutsCase):
    """12.12: keys the person changed (the "shortcuts" setting) work, and their old ones
    don't."""

    keys_settings = {"shortcuts": {"view.fit": ["r"], "tool.paint": ["Shift+p", "2"]}}

    def test_changed_keys(self):
        p = self.page
        p.eval("hexplore.map.zoomTo(60, 100, 100); hexplore.map.endGlide(); true")
        p.settle()
        size = p.eval("hexplore.map.size")
        self.assertEqual(self.press("f"), (None, False))
        self.assertEqual(p.eval("hexplore.map.size"), size)
        self.assertEqual(self.press("r"), ("view.fit", True))
        self.assertEqual(self.press("Shift+p"), ("tool.paint", True))
        self.assertEqual(p.eval("hexplore.frame.tool"), "paint")
        view = {v[0]: v[1] for v in p.eval("hexplore.frame.menubar.read(['View'])") if not isinstance(v, str)}
        self.assertEqual(view["Fit Grid to Window"], "R")
        self.point_at(".hx-toolbutton[data-tool=paint]")
        p.wait("hexplore.frame.tips.shown() !== null", timeout=3)
        self.assertEqual(p.eval("hexplore.frame.tips.shown().text"), "Swatch Tool (Shift+P or 2)")


def parse_rgb(css):
    """'rgb(r, g, b)' or 'rgba(r, g, b, a)' as '#rrggbb' (the alpha left out)."""
    nums = [float(v) for v in css[css.index("(") + 1:css.index(")")].replace("/", ",").split(",")[:3]]
    return "#" + "".join(f"{round(v):02x}" for v in nums)


class Step1213ThemesScreenTest(FrameCase):
    """12.13: View > Theme with its two sections; a theme recolors every part at once;
    every control reads well in all twenty-three themes."""

    def pick(self, tid):
        p = self.page
        p.eval(f"hexplore.link.request('setting', {{key: 'theme', value: '{tid}'}}); true")
        p.wait(f"hexplore.theme && hexplore.theme.id === '{tid}'")
        p.settle()

    def test_the_theme_menu_in_two_sections(self):
        from hexmap import themes
        p = self.page
        items = p.eval("hexplore.frame.menubar.read(['View', 'Theme'])")
        self.assertEqual(items[0], "# Dark")
        dark = items[1:13]
        self.assertEqual([i[0] for i in dark], [t.name for t in themes.BUILTIN_THEMES])
        self.assertEqual(items[13:15], ["-", "# Light"])
        self.assertEqual([i[0] for i in items[15:-2]], [t.name for t in themes.LIGHT_THEMES])
        self.assertEqual([i[0] if isinstance(i, list) else i for i in items[-2:]],
                         ["-", "Edit Themes..."])
        self.assertEqual([i[0] for i in items[1:] if isinstance(i, list) and i[2]],
                         ["Color No. 216-190-216"])
        # Headings are labels: they can't be picked.
        self.open_menu("View")
        self.menu_item("Theme")
        p.wait("document.querySelectorAll('.hx-menu').length === 2")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-menu')[1].querySelectorAll('.hx-menu-heading')].map(e => e.textContent)"),
                         ["Dark", "Light"])
        self.menu_item("Aged Moustache Grey")
        p.wait("hexplore.theme.id === 'aged-moustache-grey'")
        self.assertEqual(self.setting("theme"), "aged-moustache-grey")

    def test_a_light_theme_recolors_everything_at_once(self):
        from hexmap.themes import builtin, empty_hex
        p = self.page
        p.eval("hexplore.frame.showLeft(true); true")
        p.wait("!!document.querySelector('.hx-side-chevron svg')")
        self.pick("dark-salmon-injustice")
        t = builtin("dark-salmon-injustice")
        c = t.colors()
        for sel, prop, role in ((".hx-toolbar", "background-color", "toolbar"),
                                (".hx-menubar", "background-color", "toolbar"),
                                (".hx-side", "background-color", "panels"),
                                (".hx-status", "color", "muted"),
                                (".hx-body", "background-color", "background"),
                                (".hx-toolbutton.hx-selected", "background-color", "accent"),
                                (".hx-toolbutton.hx-selected", "color", "on_accent"),
                                (".hx-side-chevron svg polygon", "fill", "muted")):
            self.assertEqual(self.css(sel, prop), rgb(c[role]), (sel, role))
        # The map: its background and the empty hexes (light grey in a light theme).
        h = p.eval("hexplore.map.hexes[20]")
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        self.assertTrue(close_colors(p.pixel(int(x), int(y)), empty_hex(t), 3), p.pixel(int(x), int(y)))
        self.assertTrue(close_colors(p.pixel(3, 3), c["map"], 2))
        # Back to a dark one: the same at once.
        self.pick("team-spirit")
        d = builtin("team-spirit").colors()
        self.assertEqual(self.css(".hx-toolbar", "background-color"), rgb(d["toolbar"]))
        self.assertTrue(close_colors(p.pixel(int(x), int(y)), "#262b35", 3))

    def test_every_control_reads_well_in_all_twenty_three(self):
        from hexmap import themes
        p = self.page
        # Show the parts that have their own colors: a disabled button (Redo), the
        # Level control, a tooltip, an open menu with a row under the pointer, a dialog.
        self.on_engine(lambda e: e.doc.add_level("Caves", len(e.doc.levels)))
        p.wait("!document.querySelector('.hx-levels').classList.contains('hx-hidden')")
        pairs = (  # (selector, its text's color, its background's color, the least)
            (".hx-menubar-item", "color", ".hx-menubar", 4.5),
            (".hx-toolbutton:not(.hx-selected)", "color", ".hx-toolbutton:not(.hx-selected)", 4.5),
            # The accent: 3.9 or more but in Claude Classic (Stage 9's look, 3.2).
            (".hx-toolbutton.hx-selected", "color", ".hx-toolbutton.hx-selected", 3.1),
            (".hx-fit-text", "color", ".hx-toolbar", 3.0),
            (".hx-levels-name .hx-muted", "color", ".hx-toolbar", 3.0),
            (".hx-levels-name .hx-strong", "color", ".hx-toolbar", 4.5),
            ("[data-cmd='clear_paint']", "color", "[data-cmd='clear_paint']", 4.5),
            (".hx-status-left", "color", ".hx-status", 3.0),
            (".hx-tip", "color", ".hx-tip", 4.5),
        )
        for t in themes.EVERY_BUILTIN:
            self.pick(t.id)
            p.eval("""(() => { const t = hexplore.frame.tips; t.el.textContent = 'A tip';
                t.el.classList.add('hx-shown'); return true; })()""")
            for sel, fg, bg_sel, least in pairs:
                a = parse_rgb(self.css(sel, fg))
                b = parse_rgb(self.css(bg_sel, "background-color"))
                self.assertGreaterEqual(themes.contrast(a, b), least, (t.name, sel, a, b))
            # Disabled text shows less, but still shows.
            a = parse_rgb(self.css("[data-cmd='edit.redo']", "color"))
            b = parse_rgb(self.css("[data-cmd='edit.redo']", "background-color"))
            self.assertTrue(1.8 <= themes.contrast(a, b) <= 3.2, (t.name, a, b))
        p.eval("hexplore.frame.tips.hide(); true")
        # A menu row under the pointer and a dialog, in a light and a dark theme.
        for tid in ("a-manns-mint-light", "color-no-216-190-216"):
            self.pick(tid)
            self.open_menu("View")
            self.point_at(".hx-menu-item")
            p.wait("!!document.querySelector('.hx-menu-item.hx-active')")
            a = parse_rgb(self.css(".hx-menu-item.hx-active", "color"))
            b = parse_rgb(self.css(".hx-menu-item.hx-active", "background-color"))
            self.assertGreaterEqual(themes.contrast(a, b), 3.9, tid)
            p.key("Escape")
            p.eval("hexplore.messageBox('Title', 'Some words', [{label: 'OK', main: true, cancel: true}]); true")
            p.wait("!!document.querySelector('.hx-dialog')")
            for sel, least in ((".hx-dialog-title", 4.5), (".hx-dialog-text", 3.0)):
                a = parse_rgb(self.css(sel, "color"))
                b = parse_rgb(self.css(".hx-dialog", "background-color"))
                self.assertGreaterEqual(themes.contrast(a, b), least, (tid, sel))
            p.key("Escape")
            p.wait("!document.querySelector('.hx-dialog')")


class Step1214HoverTest(FrameCase):
    """12.14: the hover outline, the hover window (floating and docked) and the status
    bar's hover text, as today."""

    size = (1200, 760)

    def prepare(self, e):
        from stage12_helpers import build_everything
        self.hexes = build_everything(e.doc)

    def at(self, h):
        """Move the pointer onto hex h (map coordinates)."""
        p = self.page
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        p.move(x, y)
        p.wait(f"hexplore.hover.content.h && hexplore.hover.content.h[0] === {h[0]} && hexplore.hover.content.h[1] === {h[1]}")
        p.settle()
        return x, y

    def zoom(self, size=46):
        p = self.page
        h = self.hexes[20]
        p.eval(f"""(() => {{ const m = hexplore.map; m.zoomTo({size}, 0, 0); m.endGlide(); m.frameNow();
            const [x, y] = m.centerOf({h[0]}, {h[1]}); m.panBy(m.cssW / 2 - x, m.cssH / 2 - y); }})()""")
        p.settle()

    def test_outline_window_and_status_follow_the_pointer(self):
        p = self.page
        self.zoom()
        h = self.hexes[20]
        x, y = self.at(h)
        c = p.eval("hexplore.hover.content")
        self.assertEqual(c["title"], "Ironhold (Château du Nord)")
        self.assertEqual(p.eval("document.querySelector('.hx-hover-float .hx-hover-title').textContent"),
                         "Ironhold (Château du Nord)")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-hover-float .hx-hover-fold')].map(e => e.textContent)"),
                         ["Coordinates", "Tags & Fields"])
        self.assertTrue(p.eval("document.querySelector('.hx-status-left').textContent").startswith(
            f"Hover   axial ({h[0]}, {h[1]})    cube ({h[0]}, {h[1]}, {-h[0] - h[1]})"))
        # The white outline, just inside the hex's edge.
        size = p.eval("hexplore.map.size")
        edge = pixel(png_pixels(p.screenshot(clip=(int(x) - 2, int(y - size * 0.97) - 1, 4, 4))), 2, 2)
        self.assertTrue(close_colors(edge, "#ffffff", 40), edge)
        # Off the map: "Hover over a hex", and the tool's hint again.
        p.move(5, -30)
        p.wait("hexplore.hover.content.title === 'Hover over a hex'")
        self.assertTrue(p.eval("document.querySelector('.hx-status-left').textContent").startswith(
            "Click a hex to select it, Ctrl+click"))

    def test_a_hover_draws_only_the_marks(self):
        p = self.page
        self.zoom()
        before = p.eval("[hexplore.map.stats.regions, hexplore.map.stats.tiles, hexplore.map.stats.worlds]")
        for h in self.hexes[14:30:3]:
            self.at(h)
        self.assertEqual(p.eval("[hexplore.map.stats.regions, hexplore.map.stats.tiles, hexplore.map.stats.worlds]"), before)

    def test_routes_and_portals_folds_and_the_route_kinds(self):
        p = self.page
        self.zoom(30)
        self.at(self.hexes[3])   # on the river
        rows = p.eval("[...document.querySelectorAll('.hx-hover-float .hx-hover-route')].map(e => e.textContent)")
        self.assertEqual(rows, ["River"])
        self.assertTrue(p.eval("!!document.querySelector('.hx-hover-float .hx-hover-route svg polyline')"))
        self.open_menu("View")
        self.menu_item("Routes in the Hover Window")
        p.wait("document.querySelectorAll('.hx-menu').length === 2")
        self.assertEqual(p.eval("hexplore.frame.menubar.read(['View', 'Routes in the Hover Window'])"),
                         [["Crossing", "", True, True], ["Bordering", "", True, True],
                          ["Endpoints", "", True, True]])
        self.menu_item("Crossing")
        p.wait("hexplore.settings.hover_crossing === false")
        p.wait("document.querySelectorAll('.hx-hover-float .hx-hover-route').length === 0")
        self.assertIs(self.setting("hover_crossing"), False)

    def test_folds_are_remembered(self):
        p = self.page
        self.zoom()
        x, y = self.at(self.hexes[20])
        # Onto the fold row: the window keeps its hex, and the row folds.
        r = self.rect(".hx-hover-float .hx-hover-fold[data-fold=coords]")
        p.move(r[0] + 40, r[1] + r[3] / 2, origin=(0, 0))
        time.sleep(0.2)
        self.assertEqual(p.eval("hexplore.hover.content.title"), "Ironhold (Château du Nord)")
        p.page_click(r[0] + 40, r[1] + r[3] / 2)
        p.wait("!document.querySelector('.hx-hover-float .hx-hover-coords')")
        self.assertEqual(self.setting("hover_folds"), ["coords"])
        self.assertEqual(p.eval("document.querySelector('.hx-hover-float [data-fold=coords] .hx-icon').dataset.icon"),
                         "chevron-right-10")
        self.open_screen()
        p = self.page
        self.at(self.hexes[20])
        self.assertFalse(p.eval("!!document.querySelector('.hx-hover-float .hx-hover-coords')"))

    def test_dragged_docked_and_remembered(self):
        p = self.page
        # Its default place: the map's bottom left corner.
        mp, f = self.rect(".hx-map"), self.rect(".hx-hover-float")
        self.assertAlmostEqual(f[0], mp[0] + 12, delta=0.5)
        self.assertAlmostEqual(f[1] + f[3], mp[1] + mp[3] - 12, delta=0.5)
        self.assertEqual(f[2], 300)
        r = self.rect(".hx-hover-float .hx-float-title")
        o = (0, 0)
        p.move(r[0] + 10, r[1] + 5, origin=o)
        p.press(r[0] + 10, r[1] + 5, origin=o)
        p.move(r[0] + 400, r[1] - 300, buttons=1, origin=o)
        p.release_mouse(r[0] + 400, r[1] - 300, origin=o)
        p.wait("!!hexplore.settings.hover_position")
        spot = self.setting("hover_position")
        self.assertEqual((spot["side"], spot["anchor"]), ("left", "top"))
        # Docked: in the left panel, which opens for it.
        p.click_element(".hx-hover-float [data-tool=dock]")
        p.wait("!document.querySelector('.hx-hover-section').classList.contains('hx-hidden')")
        self.assertFalse(p.eval("hexplore.frame.left.collapsed"))
        self.assertFalse(p.eval("hexplore.hover.floater.visible"))
        self.assertIs(self.setting("hover_docked"), True)
        self.zoom()
        self.at(self.hexes[20])
        self.assertEqual(p.eval("document.querySelector('.hx-hover-section .hx-hover-title').textContent"),
                         "Ironhold (Château du Nord)")
        # The next start: docked still; floating again, it is where it was dragged.
        self.open_screen()
        p = self.page
        self.assertFalse(p.eval("document.querySelector('.hx-hover-section').classList.contains('hx-hidden')"))
        p.click_element(".hx-hover-section [data-tool=undock]")
        p.wait("hexplore.hover.floater.visible")
        self.assertEqual(self.setting("hover_position"), spot)

    def test_view_hover_window_stashes_it(self):
        p = self.page
        self.open_menu("View")
        self.menu_item("Hover Window")
        p.wait("!hexplore.hover.floater.visible")
        self.assertIn("hover", self.setting("stashed"))
        self.assertIs(self.setting("hover_visible"), False)
        self.assertTrue(p.eval("!!document.querySelector('[data-stash=hover]')"))
        p.key("Escape")
        self.open_menu("View")
        self.menu_item("Hover Window")
        p.wait("hexplore.hover.floater.visible")
        self.assertIs(self.setting("hover_visible"), True)
        # Hidden in the old screen (hover_visible false): stashed here too.
        self.on_engine(lambda e: (e.settings.set("hover_visible", False), e.settings.set("stashed", [])))
        self.open_screen()
        self.assertFalse(self.page.eval("hexplore.hover.floater.visible"))

    def test_going_through_a_portal_from_its_line(self):
        p = self.page
        self.zoom(30)
        self.at(self.hexes[10])
        line = ".hx-hover-float .hx-hover-link"
        p.wait(f"!!document.querySelector('{line}')")
        r = self.rect(line)
        p.move(r[0] + 20, r[1] + r[3] / 2, origin=(0, 0))
        time.sleep(0.2)
        self.assertEqual(p.eval("hexplore.hover.content.h"), list(self.hexes[10]))
        p.page_click(r[0] + 20, r[1] + r[3] / 2)
        far = self.hexes[50]
        p.wait(f"(hexplore.lastNote || '').startsWith('Went through the portal to Surface ({far[0]}, {far[1]})')")
        p.settle()
        x, y = p.eval(f"hexplore.map.centerOf({far[0]}, {far[1]})")
        w, h = p.eval("[hexplore.map.cssW, hexplore.map.cssH]")
        self.assertAlmostEqual(x, w / 2, delta=1)
        self.assertAlmostEqual(y, h / 2, delta=1)

    def test_reset_panel_layout_floats_it_again(self):
        p = self.page
        p.click_element(".hx-hover-float [data-tool=dock]")
        p.wait("hexplore.settings.hover_docked === true")
        self.open_menu("View")
        self.menu_item("Reset Panel Layout")
        p.wait("hexplore.hover.floater.visible")
        self.assertIs(self.setting("hover_docked"), False)
        self.assertIsNone(self.setting("hover_position"))


class Step1215SelectTest(FrameCase):
    """12.15: Select as today: click, Ctrl+click, Ctrl+drag, Shift+drag, a plain drag
    pans, Esc; the selection drawn in yellow; the line from the selected hex; the status
    bar's lines; each screen its own."""

    size = (1100, 720)

    def prepare(self, e):
        self.hexes = list(e.doc.view_order)

    def setUp(self):
        super().setUp()
        p = self.page
        p.eval("""(() => { const m = hexplore.map; m.zoomTo(36, 0, 0); m.endGlide(); m.frameNow(); })()""")
        p.settle()

    def engine_sel(self):
        self.page.wait("hexplore.link.waiting.size === 0")
        return self.on_engine(lambda e: (sorted(next(iter(e.screens.values())).selection.hexes),
                                          next(iter(e.screens.values())).selection.anchor))

    def xy(self, h):
        return self.page.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")

    def test_click_ctrl_click_and_esc(self):
        p = self.page
        a, b = self.hexes[20], self.hexes[22]
        p.click(*self.xy(a))
        p.wait("hexplore.select.sel.hexes.size === 1")
        self.assertEqual(self.engine_sel(), ([a], a))
        p.wait("document.querySelector('.hx-status-right').textContent.includes('1 selected')")
        p.click(*self.xy(b), mods=2)   # Ctrl+click adds
        self.assertEqual(self.engine_sel(), (sorted([a, b]), b))
        p.click(*self.xy(b), mods=2)   # and takes away
        self.assertEqual(self.engine_sel(), ([a], None))
        p.click(*self.xy(a))   # the only one: none
        self.assertEqual(self.engine_sel(), ([], None))
        p.click(*self.xy(a))
        self.assertEqual(self.engine_sel(), ([a], a))
        p.click(*self.xy(a))
        p.key("Escape")
        self.assertEqual(self.engine_sel(), ([], None))
        p.wait("hexplore.select.sel.hexes.size === 0")
        p.click(*self.xy(a))
        x, y = p.eval("[hexplore.map.cssW - 4, hexplore.map.cssH - 4]")
        self.assertEqual(self.engine_sel()[0], [a])
        p.click(x, y)   # off the map: none (if no hex is there)
        if p.eval(f"!hexplore.map.has(...hexplore.map.hexAt({x}, {y}))"):
            self.assertEqual(self.engine_sel(), ([], None))

    def test_drags(self):
        p = self.page
        # Ctrl+drag gathers every hex it passes over; the last is the anchor.
        row = [h for h in self.hexes if h[1] == 3][:5]
        pts = [self.xy(h) for h in row]
        p.drag(pts, mods=2, step_wait=0.02)
        got = self.engine_sel()
        self.assertEqual(got[0], sorted(row))
        self.assertEqual(got[1], row[-1])
        # Shift+drag: a box, the hexes whose centres are in it; the hex pressed on is the anchor.
        a, b = self.hexes[0], [h for h in self.hexes if h[1] == 2][2]
        (x0, y0), (x1, y1) = self.xy(a), self.xy(b)
        p.drag([(x0 - 5, y0 - 5), ((x0 + x1) / 2, (y0 + y1) / 2), (x1 + 5, y1 + 5)], mods=8)
        inside = p.eval(f"""hexplore.map.hexes.filter(([q, r]) => {{ const [x, y] = hexplore.map.centerOf(q, r);
            return x >= {x0 - 5} && x <= {x1 + 5} && y >= {y0 - 5} && y <= {y1 + 5}; }})""")
        got = self.engine_sel()
        self.assertEqual(got[0], sorted(map(tuple, inside)))
        self.assertEqual(got[1], a)
        # A plain drag pans, and leaves the selection.
        ox = p.eval("hexplore.map.ox")
        p.drag([(300, 300), (320, 300), (360, 300)])
        self.assertAlmostEqual(p.eval("hexplore.map.ox"), ox + 60, delta=1)
        self.assertEqual(self.engine_sel()[0], sorted(map(tuple, inside)))

    def test_drawn_in_yellow_with_the_line(self):
        p = self.page
        a, far = self.hexes[20], self.hexes[60]
        p.click(*self.xy(a))
        p.wait("hexplore.select.sel.hexes.size === 1")
        p.move(2, 2)   # the hover outline away from it
        p.settle()
        x, y = self.xy(a)
        size = p.eval("hexplore.map.size")
        edge = pixel(png_pixels(p.screenshot(clip=(int(x) - 1, int(y - size * 0.93) - 1, 3, 4))), 1, 1)
        self.assertTrue(close_colors(edge, "#ffc940", 50), edge)
        # Line to cursor, from the left panel's Overlays on selected hex.
        p.eval("hexplore.frame.stash.unstash('section:Overlays on selected hex'); hexplore.frame.showLeft(true); true")
        p.wait("!document.querySelector('[data-section^=Overlays]').classList.contains('hx-hidden')")
        p.click_element("[data-overlay=line]")
        p.wait("hexplore.select.overlays.line === true")
        fx, fy = self.xy(far)
        p.move(fx, fy)
        p.wait(f"hexplore.map.hovered && hexplore.map.hovered[0] === {far[0]} && hexplore.map.hovered[1] === {far[1]}")
        p.settle()
        mid = self.xy(a)   # a dot on every hex of the line, the selected one's first
        dot = pixel(png_pixels(p.screenshot(clip=(int(mid[0]) - 1, int(mid[1]) - 1, 3, 3))), 1, 1)
        self.assertTrue(close_colors(dot, "#ff7a7a", 30), dot)
        status = p.eval("document.querySelector('.hx-status-left').textContent")
        from hexmap.hexmath import hex_distance
        self.assertIn(f"distance from selected: {hex_distance(a, far)}", status)

    def test_each_screen_its_own(self):
        p = self.page
        a = self.hexes[20]
        p.click(*self.xy(a))
        p.wait("hexplore.select.sel.hexes.size === 1")
        other = self.browser.new_page(self.door.url, self.size)
        try:
            other.wait("hexplore.ready && hexplore.ready()")
            other.settle()
            self.assertEqual(other.eval("hexplore.select.sel.hexes.size"), 0)
        finally:
            other.close()


class Step1216SwatchToolTest(FrameCase):
    """12.16: the Swatch Tool: its options row, its chips with their icons, painting,
    Shift+click fill, Shift+wheel, Air and Void."""

    size = (1366, 760)

    def prepare(self, e):
        self.hexes = list(e.doc.view_order)
        e.doc.use_palette("pal_terrain")

    def setUp(self):
        super().setUp()
        self.page.key("2")
        self.page.wait("hexplore.frame.tool === 'paint'")
        self.page.settle()

    def items(self):
        return self.page.eval("hexplore.swatches.items().map(i => [i.kind, i.id, i.name])")

    def test_only_its_tool_shows_its_row(self):
        p = self.page
        p.key("1")
        p.wait("hexplore.frame.tool === 'select'")
        self.assertTrue(p.eval("document.querySelector('.hx-tool-row[data-tool=paint]').classList.contains('hx-hidden')"))
        self.assertFalse(p.eval("document.querySelector('.hx-tool-row[data-tool=select]').classList.contains('hx-hidden')"))
        # And at the start, before any tool is picked.
        self.open_screen()
        p = self.page
        self.assertEqual(p.eval("hexplore.frame.tool"), "select")
        self.assertTrue(p.eval("document.querySelector('.hx-tool-row[data-tool=paint]').classList.contains('hx-hidden')"))
        self.assertEqual(self.rect(".hx-combo"), [0, 0, 0, 0])

    def test_the_row_as_today(self):
        p = self.page
        self.assertEqual(p.eval("document.querySelector('.hx-combo-text').textContent"), "Terrain & Biomes")
        kinds = [k for k, _i, _n in self.items()]
        self.assertEqual(kinds[:2], ["air", "void"])
        # 24 px chips; the swatch in use in its ring, the others' hexagons 0.42 of it.
        r = self.rect(".hx-chip[data-kind=color]")
        self.assertEqual(r[2:], [24, 24])
        self.assertTrue(p.eval("!!document.querySelector('.hx-chip.hx-chosen [data-icon=swatch-ring]')"))
        p.wait("!!document.querySelector('.hx-chip[data-kind=air] svg')")
        # The palette picker: a list of the palettes; picking one shows its swatches.
        p.click_element(".hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        names = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertIn("Underground", names)
        self.menu_item("Underground")
        p.wait("document.querySelector('.hx-combo-text').textContent === 'Underground'")
        self.assertEqual(self.on_engine(lambda e: e.doc.active_palette), "pal_underground")
        # Pointing at a chip names it in the status bar; its preview card takes the place
        # of its tooltip (13.07, test_screen_stage13's Step1307).
        self.point_at(".hx-chip[data-kind=color]")
        text = p.eval("document.querySelector('.hx-status-left').textContent")
        self.assertTrue(text and "#" in text, text)
        p.wait("hexplore.card.shown() !== null", timeout=3)
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))

    def test_chips_show_their_icons_drawn_once(self):
        from hexmap import patterns
        p = self.page
        pal = self.on_engine(lambda e: e.doc.palette("pal_terrain"))
        sw = next(s for s in pal.swatches if s.name.lower() == "badlands")
        sel = f".hx-chip[data-swatch={sw.id}] canvas"
        p.wait(f"!!document.querySelector('{sel}')")
        # In view in the strip (the mode switch at the toolbar's left, 14.09, leaves it
        # less room).
        p.eval(f"document.querySelector('{sel}').scrollIntoView({{block: 'nearest', inline: 'nearest'}})")
        p.settle()
        r = self.rect(sel)
        shot = png_pixels(p.screenshot(clip=(r[0], r[1], 24, 24), whole=True))
        colors = {pixel(shot, x, y) for x in range(6, 18) for y in range(6, 18)}
        side = self.on_engine(lambda e: e.doc.tags[sw.tags[0]].icon.side)
        mark = patterns.mark_color(sw.fill, side)
        self.assertTrue(any(close_colors(c, sw.fill, 6) for c in colors), colors)
        self.assertTrue(any(close_colors(c, mark, 40) for c in colors), (mark, colors))
        drawn = p.eval("hexplore.swatches.drawn")
        p.eval("hexplore.swatches.render(); true")
        self.assertEqual(p.eval("hexplore.swatches.drawn"), drawn)   # kept
        p.eval("hexplore.link.request('setting', {key: 'theme', value: 'aged-moustache-grey'}); true")
        p.wait("hexplore.theme.id === 'aged-moustache-grey'")
        p.eval("hexplore.swatches.render(); true")
        self.assertGreater(p.eval("hexplore.swatches.drawn"), drawn)   # once per theme

    def test_painting_a_stroke_is_one_step(self):
        p = self.page
        p.eval("""(() => { const m = hexplore.map; m.zoomTo(30, 0, 0); m.endGlide(); m.frameNow(); })()""")
        p.settle()
        row = [h for h in self.hexes if h[1] == 3][2:8]
        pts = [p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})") for h in row]
        paint = p.eval("hexplore.swatches.paint.fill")
        p.drag(pts, step_wait=0.03)
        p.wait("hexplore.link.waiting.size === 0")
        p.settle()
        for h in row:
            self.assertEqual(p.eval(f"hexplore.map.look('{h[0]},{h[1]}').s"), paint, h)
        self.assertEqual(p.eval("hexplore.mapInfo.undo"), "Paint")
        p.key("Ctrl+z")
        p.wait(f"hexplore.map.look('{row[0][0]},{row[0][1]}').s === 'E'")
        self.assertTrue(all(p.eval(f"hexplore.map.look('{h[0]},{h[1]}').s") == "E" for h in row))
        # The hover outline is the paint's color.
        x, y = pts[0]
        p.move(x, y)
        p.wait("hexplore.map.hovered !== null")
        self.assertEqual(p.eval("hexplore.hover.outlineColor()"), p.eval("hexplore.swatches.paint.color"))

    def test_shift_click_fills_and_shift_wheel_steps(self):
        p = self.page
        x, y = p.eval(f"hexplore.map.centerOf({self.hexes[40][0]}, {self.hexes[40][1]})")
        paint = p.eval("hexplore.swatches.paint.fill")
        p.click(x, y, mods=8)   # Shift+click: the connected area of the same color
        p.wait(f"hexplore.map.look('{self.hexes[0][0]},{self.hexes[0][1]}').s === '{paint}'")
        self.assertEqual(self.on_engine(lambda e: e.doc.next_undo().label), "Fill")
        items = self.items()
        i = p.eval("hexplore.swatches.items().findIndex(it => hexplore.swatches.isActive(it))")
        p.wheel(x, y, 120, mods=8)   # down: the next swatch
        p.wait(f"hexplore.swatches.items().findIndex(it => hexplore.swatches.isActive(it)) === {(i + 1) % len(items)}")
        p.wheel(x, y, -120, mods=8)   # up: back
        p.wait(f"hexplore.swatches.items().findIndex(it => hexplore.swatches.isActive(it)) === {i}")
        # Air and Void from the strip.
        p.click_element(".hx-chip[data-kind=air]")
        p.wait("hexplore.swatches.paint && hexplore.swatches.paint.fill === 'air'")
        self.assertEqual(p.eval("hexplore.swatches.paint.color"), "#8fc1e3")
        self.assertTrue(p.eval("document.querySelector('.hx-chip[data-kind=air]').classList.contains('hx-chosen')"))

    def test_the_strip_scrolls_when_narrow(self):
        p = self.page
        # 1,100 px: narrow enough for the strip to scroll, wide enough for its arrows beside
        # the mode switch (14.09) and +, Custom... (15.11, with the tool buttons only as
        # wide as their names below 1,200 px; 900 px in 12).
        p.send("Emulation.setDeviceMetricsOverride", {"width": 1100, "height": 700,
                                                     "deviceScaleFactor": 1, "mobile": False})
        p.wait("innerWidth === 1100")
        p.settle()
        p.wait("!document.querySelector('.hx-strip-arrow').classList.contains('hx-hidden')")
        before = p.eval("document.querySelector('.hx-strip-track').scrollLeft")
        p.click_element(".hx-strip-arrow:last-child")
        p.wait(f"document.querySelector('.hx-strip-track').scrollLeft > {before}")


class Step1217RestartTest(FrameCase):
    """The restart: quit and start again (a new engine on the same user_data), and the
    new screen comes back as it was left."""

    def restart(self):
        from hexmap.door import Engine
        from hexmap.server import Door
        errors = list(self.page.errors)
        self.page.close()
        self.page = None
        self.door.stop()
        self.engine.stop()
        self.assertEqual(errors, [], "errors in the screen's console")
        self.engine = Engine(path=self.map_path).start()
        self.door = Door(self.engine).start()
        return self.open_screen()

    def request(self, op, args):
        self.page.eval(f"hexplore.link.request({json.dumps(op)}, {json.dumps(args)}); true")
        self.page.wait("hexplore.link.waiting.size === 0")

    def view(self, label):
        row = next(r for r in self.page.eval("hexplore.frame.menubar.read(['View'])")
                   if isinstance(r, list) and r[0] == label)
        return row[2]

    def test_what_the_new_screen_remembers(self):
        from hexmap import app_window
        from hexmap.themes import builtin
        p = self.page
        # Change what this stage keeps: through the menus where they have the item...
        self.open_menu("View")
        self.menu_item("Hex Borders")
        p.wait("hexplore.map.gaps === false")
        self.open_menu("View")
        self.menu_item("Auto-expand Canvas")
        p.wait("hexplore.settings.auto_expand === false")
        self.open_menu("View")
        self.menu_item("Left Panel")
        p.wait("!hexplore.frame.left.collapsed")
        p.click_element(".hx-hover-float [data-tool=dock]")
        p.wait("!document.querySelector('.hx-hover-section').classList.contains('hx-hidden')")
        # ...and as the screen's own controls send them.
        for key, value in (("theme", "a-manns-mint-light"), ("left_width", 400),
                           ("hover_folds", ["coords"]), ("hover_crossing", False),
                           ("elevation_shading", False)):
            self.request("setting", {"key": key, "value": value})
        self.request("window", {"size": [1200, 700], "zoomed": True})
        p.wait("hexplore.theme.id === 'a-manns-mint-light'")
        saved = {k: self.setting(k) for k in ("gaps", "auto_expand", "screen_left_collapsed",
                                               "hover_docked", "theme", "left_width")}
        self.assertEqual(saved["gaps"]["paint"], False)
        self.assertEqual((saved["auto_expand"], saved["screen_left_collapsed"],
                          saved["hover_docked"]), (False, False, True))

        p = self.restart()
        # The theme, everywhere at once.
        self.assertEqual(p.eval("hexplore.theme.id"), "a-manns-mint-light")
        self.assertEqual(self.css(".hx-toolbar", "background-color"),
                         rgb(builtin("a-manns-mint-light").colors()["toolbar"]))
        # The View menu's ticks, and the map without borders.
        self.assertFalse(p.eval("hexplore.map.gaps"))
        self.assertIs(self.view("Hex Borders"), False)
        self.assertIs(self.view("Auto-expand Canvas"), False)
        self.assertIs(self.view("Left Panel"), True)
        self.assertIs(p.eval("hexplore.settings.elevation_shading"), False)
        # The left panel at its width, with the hover window docked in it, folded as left.
        self.assertFalse(p.eval("hexplore.frame.left.collapsed"))
        self.assertEqual(self.rect(".hx-side-column")[2], 400)
        self.assertFalse(p.eval("document.querySelector('.hx-hover-section').classList.contains('hx-hidden')"))
        self.assertFalse(p.eval("hexplore.hover.floater.visible"))
        x, y = p.eval("""(() => { const m = hexplore.map;
            for (const [q, r] of m.hexes) { const [x, y] = m.centerOf(q, r);
              if (x > 40 && y > 40 && x < m.cssW - 40 && y < m.cssH - 40) return [x, y]; } })()""")
        p.move(x, y)
        p.wait("!!document.querySelector('.hx-hover-section [data-fold=coords] .hx-icon')")
        self.assertEqual(p.eval("document.querySelector('.hx-hover-section [data-fold=coords] .hx-icon').dataset.icon"),
                         "chevron-right-10")
        self.assertFalse(p.eval("!!document.querySelector('.hx-hover-section .hx-hover-coords')"))
        self.assertIs(p.eval("hexplore.settings.hover_crossing"), False)
        # The window opens at the size it had, maximized.
        self.assertEqual(app_window.window_size(self.engine.settings), (1200, 700, True))
        # All of it in user_data/settings.json, where the old screen reads what it shares.
        with open(os.path.join(os.environ["HEXMAP_USER_DATA"], "settings.json"), encoding="utf-8") as f:
            raw = json.load(f)
        for key, value in (("theme", "a-manns-mint-light"), ("left_width", 400),
                           ("hover_docked", True), ("hover_folds", ["coords"]),
                           ("auto_expand", False), ("screen_window_size", [1200, 700]),
                           ("screen_window_zoomed", True), ("screen_left_collapsed", False)):
            self.assertEqual(raw[key], value, key)

