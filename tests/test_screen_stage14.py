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


if __name__ == "__main__":
    unittest.main()
