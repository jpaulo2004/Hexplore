"""Stage 14: the new screen's panels in Google Chrome. One class per step, in order, then
a restart test; skipped where Chrome isn't installed."""

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import helpers  # noqa: F401
import stage12_helpers
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, inventory_map, new_words


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1400AsTodayTest(ScreenCase):
    """14.00: the word test, on a small page of its own and a made-up piece."""

    PAGE = """(() => {
      const box = document.createElement('div');
      box.id = 'wt'; box.style.cssText = 'position:fixed;left:10px;top:10px;width:300px;z-index:99';
      box.innerHTML = `<h3>Layers</h3>
        <div style="display:flex;gap:8px"><button id="wt-a">Add above</button><button>Delete</button></div>
        <label><input type="checkbox"> Show images</label>
        <div style="display:none">Hidden away</div>
        <input type="text" value="Surface">`;
      document.body.appendChild(box);
      const a = document.getElementById('wt-a');
      a.hxTip = 'Add a Level above this one'; a.dataset.tip = '';
      return true; })()"""

    def setUp(self):
        super().setUp()
        self.inv = tempfile.mkdtemp(prefix="hexplore14-inv-")
        self.patch = mock.patch.object(stage12_helpers, "INVENTORY", self.inv)
        self.patch.start()
        self.page.eval(self.PAGE)

    def tearDown(self):
        self.patch.stop()
        shutil.rmtree(self.inv, ignore_errors=True)
        super().tearDown()

    def piece(self, texts, name="made-up"):
        words = [{"text": t, "kind": "tooltip" if t.startswith("Add a") else "label"}
                 for t in texts]
        with open(os.path.join(self.inv, name + ".json"), "w", encoding="utf-8") as f:
            json.dump({"piece": name, "words": words, "menus": {}}, f)
        return name

    TODAY = ["Layers", "Add above", "Add a Level above this one", "Delete", "Show images",
             "Surface"]

    def test_screen_order_with_tooltips_and_hidden_left_out(self):
        self.assertEqual(new_words(self.page, "#wt"), self.TODAY)

    def test_the_same_words_pass(self):
        as_today(self.page, self.piece(self.TODAY), "#wt")

    def test_a_missing_text_fails(self):
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece(self.TODAY + ["Rename..."]), "#wt")

    def test_a_text_of_its_own_fails(self):
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece([t for t in self.TODAY if t != "Delete"]), "#wt")

    def test_another_order_fails(self):
        moved = ["Layers", "Delete", "Add above", "Add a Level above this one",
                 "Show images", "Surface"]
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece(moved), "#wt")

    def test_a_missing_tooltip_fails(self):
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece([t for t in self.TODAY if not t.startswith("Add a")]),
                     "#wt")

    def test_differences_on_purpose_pass(self):
        today = ["Layers", "Add above", "Add a Level above this one", "Rename...", "Show images",
                 "Surface"]
        as_today(self.page, self.piece(today), "#wt",
                 differs={"Rename...": "left out (a line of the brief)",
                          "Delete": "its own (a line of the brief)"})

    def test_whitespace_is_one_space(self):
        as_today(self.page, self.piece(["Layers", "Add  above", "Add a Level\nabove this one",
                                        "Delete", "Show images", "Surface"]), "#wt")



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1401HookupsTest(ScreenCase):
    """14.01: what Gemini's pieces are given, called as docs/planning/stage-14-gemini.md
    says (find.js and imagehandles.js do nothing yet)."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    MARK_AT = """((q, r) => { const m = hexplore.map, [cx, cy] = m.centerOf(q, r);
      const a = (m.pointy ? -90 : -60) * Math.PI / 180, b = a + Math.PI / 3, k = m.size * 0.8;
      const x = cx + k * (Math.cos(a) + Math.cos(b)) / 2, y = cy + k * (Math.sin(a) + Math.sin(b)) / 2;
      const c = m.marksCanvas.getContext('2d');
      return [...c.getImageData(Math.round(x * m.dpr), Math.round(y * m.dpr), 1, 1).data]; })"""

    def test_find_on_the_map(self):
        p = self.page
        h = list(self.hs[20])
        other = list(self.hs[30])
        before = self.hex_pixels([tuple(other)])[tuple(other)]
        p.eval(f"hexplore.map.setFind({{hexes: [{h}], dim: true, outline: true}})")
        p.settle()
        # The found hex ringed in Find's pink on the marks; the others dimmed in the tiles.
        ring = p.eval(f"{self.MARK_AT}({h[0]}, {h[1]})")
        self.assertGreater(ring[3], 200)
        self.assertGreater(ring[0], 200)
        self.assertLess(ring[1], 160)
        after = self.hex_pixels([tuple(other)])[tuple(other)]
        self.assertNotEqual(before, after)
        # A hover draws the marks again, never the map.
        regions = p.eval("hexplore.map.stats.regions")
        for x, y in p.eval(f"[hexplore.map.centerOf({other[0]}, {other[1]}), hexplore.map.centerOf({h[0]}, {h[1]})]"):
            p.move(x, y)
            p.settle()
        self.assertEqual(p.eval("hexplore.map.stats.regions"), regions)
        self.assertGreater(p.eval(f"{self.MARK_AT}({h[0]}, {h[1]})")[3], 200)
        p.eval("hexplore.map.setFind({hexes: []})")
        p.settle()
        self.assertEqual(self.hex_pixels([tuple(other)])[tuple(other)], before)
        self.assertEqual(p.eval(f"{self.MARK_AT}({h[0]}, {h[1]})")[3], 0)

    def test_going_to_a_hex(self):
        p = self.page
        h = list(self.hs[20])
        p.eval(f"hexplore.pieces.find.goToHex({h})")
        p.wait("hexplore.select.sel.hexes.size === 1")
        self.assertEqual(p.eval("[...hexplore.select.sel.hexes.keys()]"), [f"{h[0]},{h[1]}"])
        cx, cy = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        w, ht = p.eval("[hexplore.map.cssW, hexplore.map.cssH]")
        self.assertAlmostEqual(cx, w / 2, delta=2)
        self.assertAlmostEqual(cy, ht / 2, delta=2)

    def test_the_find_bar_and_section(self):
        p = self.page
        # Hidden until Find is built and shown (14.09 in Annotate and Showcase).
        self.assertFalse(p.eval("hexplore.pieces.find.bar.visible"))
        self.assertEqual(p.eval("hexplore.pieces.find.bar.title"), "Find")
        p.eval("hexplore.pieces.find.bar.show()")
        box = p.eval("(() => { const r = hexplore.pieces.find.bar.el.getBoundingClientRect(),"
                     " m = hexplore.map.el.getBoundingClientRect();"
                     " return [r.right - m.right, r.top - m.top]; })()")
        self.assertAlmostEqual(box[0], -12, delta=1)   # top right, as today
        self.assertAlmostEqual(box[1], 12, delta=1)
        p.eval("hexplore.pieces.find.bar.hide()")
        # The section: first among the left panel's sections, stashed at first.
        p.eval("(hexplore.pieces.find.makeSection(), true)")
        order = p.eval("[...document.querySelectorAll('.hx-side-left [data-section]')].map(e => e.dataset.section)")
        self.assertEqual(order[0], "Find")
        self.assertTrue(p.eval("hexplore.frame.stash.isStashed('section:Find')"))

    def test_the_handles_canvas_and_the_picked_image(self):
        p = self.page
        p.eval("""hexplore.map.handles.push((g) => { g.fillStyle = '#00ff00'; g.fillRect(5, 5, 10, 10); });
                  hexplore.map.marksChanged(); true""")
        p.settle()
        px = p.eval("[...hexplore.map.handlesCanvas.getContext('2d').getImageData("
                    "Math.round(8 * hexplore.map.dpr), Math.round(8 * hexplore.map.dpr), 1, 1).data]")
        self.assertEqual(px, [0, 255, 0, 255])
        p.eval("hexplore.pieces.images.pick('img1')")
        self.assertEqual(p.eval("hexplore.pieces.images.picked()"), "img1")
        # Only what works: no Find..., Import Image... or Ctrl+F while the pieces aren't built.
        edit = [i[0] for i in p.eval("hexplore.frame.menubar.read(['Edit'])") if i != "-"]
        file = [i[0] for i in p.eval("hexplore.frame.menubar.read(['File'])") if i != "-"]
        self.assertNotIn("Find...", edit)
        self.assertNotIn("Import Image...", file)
        self.assertEqual(file[-2:], ["Save As...", "Quit"])



LEVELS_BAR = ".hx-float[data-panel='levels']"
# In Paint the breadcrumb names the Scale (the brief, 14.02: "in Paint the breadcrumb names
# the Scale, as in Stages 12 and 13"), so the bar's Scale part shows in Annotate and
# Showcase only (14.09); today's picture of the bar is from Annotate.
SCALE_PART = {t: "the Scale part: Annotate and Showcase only (14.02)" for t in (
    "Base", "Back up", "Back up one Scale (B)", "Alt+click a hex to look closer")}


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1402LevelsBarTest(ScreenCase):
    """14.02: the Level control floats over the map, as the old screen's Levels and Scales
    bar, whenever the map has more than one Level (Paint too)."""

    size = (1280, 760)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def bar(self):
        return self.page.eval(f"""(() => {{ const e = document.querySelector("{LEVELS_BAR}");
            const r = e.getBoundingClientRect(), m = hexplore.map.el.getBoundingClientRect();
            return {{shown: e.classList.contains('hx-shown'), left: r.left - m.left,
                     right: m.right - r.right, bottom: m.bottom - r.bottom,
                     inBar: !!e.closest('.hx-toolbar'), inMap: !!e.closest('.hx-map-host')}}; }})()""")

    def test_it_floats_at_the_bottom_of_the_map_in_paint(self):
        b = self.bar()
        self.assertTrue(b["shown"])
        self.assertTrue(b["inMap"])
        self.assertFalse(b["inBar"])
        self.assertAlmostEqual(b["left"], b["right"], delta=1.5)   # centered
        self.assertAlmostEqual(b["bottom"], 74, delta=1)
        self.assertFalse(self.page.eval("!!document.querySelector('.hx-toolbar .hx-levels')"))

    def test_its_words_as_today(self):
        as_today(self.page, "levels-and-scales-bar", LEVELS_BAR, differs=SCALE_PART)

    def test_the_keys_update_it(self):
        p = self.page
        p.key("z")
        p.wait("hexplore.frame.levelName.textContent === 'Caves'")
        self.assertEqual(p.eval("hexplore.frame.levelWhere.textContent"), "Level 2 of 3, top first")
        self.assertFalse(p.eval("hexplore.frame.levelUp.disabled"))
        p.key("z")
        p.wait("hexplore.frame.levelDown.disabled")
        p.click_element(f"{LEVELS_BAR} button.hx-button")   # Up
        p.wait("hexplore.frame.levelName.textContent === 'Caves'")
        p.key("g")
        p.wait("hexplore.frame.others.el.classList.contains('hx-on') || "
               "hexplore.frame.others.el.getAttribute('aria-checked') === 'true'")

    def test_dragged_stashed_and_remembered(self):
        p = self.page
        p.settle()
        grip = p.eval(f"""(() => {{ const r = document.querySelector("{LEVELS_BAR} .hx-float-grip")
            .getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()""")
        p.map_relative = False
        p.drag([grip, (grip[0] - 200, grip[1] - 150)], step_wait=0.02)
        p.map_relative = True
        p.wait("(hexplore.settings.floating || {}).levels !== undefined")
        spot = self.on_engine(lambda e: e.settings.get("floating"))["levels"]
        self.assertEqual(spot["anchor"], "bottom")
        self.assertAlmostEqual(self.bar()["bottom"], 74 + 150, delta=2)
        p.eval("(hexplore.frame.showLeft(true), true)")   # its tray at the panel's top
        p.click_element(f"{LEVELS_BAR} [data-tool='stash']")
        p.wait("hexplore.frame.stash.isStashed('levels')")
        self.assertFalse(self.bar()["shown"])
        p.settle()   # the tray's button has its symbol
        p.click_element(".hx-stash-button[data-stash='levels']")
        p.wait("!hexplore.frame.stash.isStashed('levels')")
        self.assertTrue(self.bar()["shown"])
        # Kept for the next start (the restart test checks it after a restart).
        self.open_screen()
        self.assertAlmostEqual(self.bar()["bottom"], 74 + 150, delta=2)

    def test_hidden_with_one_level(self):
        p = self.page
        self.on_engine(lambda e: [e.doc.delete_level(lv.id) for lv in list(e.doc.levels)[1:]])
        p.settle()
        self.open_screen()
        self.assertFalse(self.bar()["shown"])

    def test_eraser_row_with_several_levels_as_with_one(self):
        """At 1,280 pixels, Erase's row looks as it does on a map with one Level (the
        user's picture of Erase's row): the same pixels, compared as a difference image."""
        from chrome import png_pixels
        p = self.page
        p.key("q")
        p.wait("hexplore.frame.tool === 'erase'")
        p.settle()
        box = p.eval("(() => { const r = document.querySelector('.hx-options').getBoundingClientRect();"
                     " return [r.left, r.top, r.width, r.height]; })()")
        several = png_pixels(p.screenshot(clip=box, whole=True))
        self.on_engine(lambda e: [e.doc.delete_level(lv.id) for lv in list(e.doc.levels)[1:]])
        self.open_screen()
        p = self.page
        p.key("q")
        p.wait("hexplore.frame.tool === 'erase'")
        p.settle()
        box1 = p.eval("(() => { const r = document.querySelector('.hx-options').getBoundingClientRect();"
                      " return [r.left, r.top, r.width, r.height]; })()")
        self.assertEqual(box1, box)
        one = png_pixels(p.screenshot(clip=box1, whole=True))
        self.assertEqual(several[:2], one[:2])   # the same size
        differ = sum(1 for a, b in zip(several[2], one[2]) if a != b)
        self.assertEqual(differ, 0)


if __name__ == "__main__":
    unittest.main()
