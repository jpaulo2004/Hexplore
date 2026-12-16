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
        # Only what works: Find... and Import Image... show once their pieces are built.
        edit = [i[0] for i in p.eval("hexplore.frame.menubar.read(['Edit'])") if i != "-"]
        file = [i[0] for i in p.eval("hexplore.frame.menubar.read(['File'])") if i != "-"]
        self.assertEqual("Find..." in edit, p.eval("hexplore.pieces.find.built"))
        self.assertEqual("Import Image..." in file, p.eval("hexplore.pieces.images.built"))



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



# What every section's header says today that the new one says from 14.11 on (dragging
# sections, popping them out); the header's own fold tooltip says the rest.
HEADER_LATER = {
    "Click to fold or unfold it; drag it up or down to move it": "dragging sections: 14.11",
    "Pop out: its own window, floating over the map or anywhere else; closing it puts it back here":
        "popping out: 14.11",
    "Click to fold or unfold it": "the header's tooltip until dragging comes (14.11)",
}
LAYER_ROW_TIPS = {
    "A Level. Eye: show or hide it (the one you work on always shows). %: drag sideways or click "
    "to set how strongly it shows. Click the name to work on it; double-click to rename it; drag "
    "the row to move it.": "the rows' tooltips (today's TreeTooltip, not read by the inventory)",
    "An image layer. Eye: show or hide it. %: drag sideways or click to set how strongly it shows. "
    "Click the name to place it on the map; drag the row to move it among the Levels.":
        "the rows' tooltips (today's TreeTooltip, not read by the inventory)",
}


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1403LayersScalesTest(ScreenCase):
    """14.03: the left panel's Layers and Scales sections."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        p = self.page
        p.eval("(hexplore.frame.showLeft(true), true)")
        p.settle()

    def rows(self, sel="[data-section='Layers'] .hx-layer-row"):
        return self.page.eval(f"[...document.querySelectorAll(\"{sel}\")].map(r => r.textContent)")

    def test_layers_words_as_today(self):
        differs = dict(HEADER_LATER, **LAYER_ROW_TIPS)
        differs.update({"Add image...": "image layers' piece (Gemini): shows once it is built",
                        "Import a picture as an image layer, to trace over": "the same"})
        as_today(self.page, "section-layers", "[data-section='Layers']", differs=differs)

    def test_scales_words_as_today(self):
        differs = dict(HEADER_LATER)
        differs["The Scales, biggest first: click one to see it"] = \
            "the list's tooltip (today's, not read by the inventory)"
        as_today(self.page, "section-scales", "[data-section='Scales']", differs=differs)

    def test_working_on_a_level_and_its_eye(self):
        p = self.page
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        p.click_element(f"[data-section='Layers'] .hx-layer-row[data-id='{caves}'] .hx-layer-name")
        p.wait(f"hexplore.layersSection.data.work === '{caves}'")
        self.assertEqual(self.on_engine(lambda e: e.doc.sheet.level), caves)
        surface = self.on_engine(lambda e: e.doc.levels[0].id)
        p.settle()   # the eyes drawn
        p.click_element(f"[data-section='Layers'] .hx-layer-row[data-id='{surface}'] .hx-layer-eye")
        p.wait("(hexplore.lastNote || '').startsWith('Surface ')")   # shown or hidden, as it was
        self.assertRegex(p.eval("hexplore.lastNote"), r"^Surface (hidden\.|shown at \d+%\.)$")

    def test_add_above_asks_a_name(self):
        p = self.page
        p.click_element("[data-section='Layers'] .hx-button-row button")   # Add above
        p.wait("!!document.querySelector('.hx-dialog-entry')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-entry').value"), "Sky")
        p.wait("document.activeElement === document.querySelector('.hx-dialog-entry')")
        p.key("Return")
        p.wait("hexplore.layersSection.data.rows.length === 5")
        self.assertEqual(self.rows()[0].split()[0], "Sky")
        p.key("Ctrl+z")   # one undo step
        p.wait("hexplore.layersSection.data.rows.length === 4")

    def test_delete_asks_first(self):
        p = self.page
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        self.on_engine(lambda e: e.doc.show_level(caves))
        p.wait(f"hexplore.layersSection.data.work === '{caves}'")
        p.eval("(hexplore.layersSection.remove(), true)")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertIn("Delete the Level \u201cCaves\u201d and its 20 hexes?",
                      p.eval("document.querySelector('.hx-dialog-text').textContent"))
        p.key("Escape")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertEqual(len(self.on_engine(lambda e: e.doc.levels)), 3)

    def test_dragging_a_level(self):
        p = self.page
        p.map_relative = False
        names = lambda: [t.split()[0] for t in self.rows()]   # noqa: E731
        self.assertEqual(names(), ["Surface", "Reference", "Caves", "Deep"])
        box = lambda i: p.eval(f"(() => {{ const r = document.querySelectorAll(\"[data-section='Layers'] .hx-layer-name\")[{i}].getBoundingClientRect(); return [r.left + 30, r.top + r.height / 2, r.height]; }})()")  # noqa: E731
        x, y, h = box(3)
        p.drag([(x, y), (x, y - 8), (x, y - h * 2.6)], step_wait=0.02)
        p.wait("hexplore.layersSection.data.rows[1].name === 'Deep caves'")
        self.assertEqual(names()[:2], ["Surface", "Deep"])

    def test_picking_an_image_row(self):
        p = self.page
        image = self.on_engine(lambda e: e.doc.images[0].id)
        p.click_element(f"[data-section='Layers'] .hx-layer-row[data-id='{image}'] .hx-layer-name")
        self.assertEqual(p.eval("hexplore.pieces.images.picked()"), image)
        self.assertTrue(p.eval(f"document.querySelector(\"[data-id='{image}']\").classList.contains('hx-picked')"))
        self.assertFalse(p.eval("hexplore.layersSection.buttons.Delete.disabled"))

    def test_scales_rows_and_advanced(self):
        p = self.page
        self.assertEqual(self.rows("[data-section='Scales'] .hx-layer-row")[0], "Region")
        p.click_element("[data-section='Scales'] .hx-scale-row[data-scale='-1']")
        p.wait("hexplore.scalesSection.data.shown === -1")
        self.assertTrue(p.eval("hexplore.scalesSection.advanced.classList.contains('hx-hidden')"))
        p.eval("(document.querySelector(\"[data-section='Scales'] .hx-advanced-bar\").click(), true)")
        self.assertFalse(p.eval("hexplore.scalesSection.advanced.classList.contains('hx-hidden')"))

    def test_folded_stashed_and_in_order(self):
        p = self.page
        order = p.eval("[...document.querySelectorAll('.hx-side-left [data-section]')].map(e => e.dataset.section)")
        self.assertEqual([t for t in order if t in ("Layers", "Scales", "Overlays on selected hex")],
                         ["Overlays on selected hex", "Layers", "Scales"])
        p.click_element("[data-section='Layers'] .hx-section-title")
        p.wait("(hexplore.settings.collapsed_sections || []).includes('Layers')")
        p.click_element("[data-section='Scales'] [data-tool='stash']")
        p.wait("hexplore.frame.stash.isStashed('section:Scales')")
        self.assertFalse(p.eval("document.querySelector(\"[data-section='Scales']\").offsetHeight > 0"))



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1404ViewGridRangeTest(ScreenCase):
    """14.04: the View and Grid sections, and Overlays' Range."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        p = self.page
        p.eval("(hexplore.frame.showLeft(true), hexplore.frame.stash.unstash('section:Overlays on selected hex'), true)")
        p.settle()

    def test_view_words_as_today(self):
        size = self.page.eval("Math.round(hexplore.map.size)")
        as_today(self.page, "section-view", "[data-section='View']", differs=dict(HEADER_LATER, **{
            "26 px": "the hex size: the map fitted to the new screen's map area",
            f"{size} px": "the same"}))

    def test_grid_words_as_today(self):
        as_today(self.page, "section-grid", "[data-section='Grid']", differs=dict(HEADER_LATER, **{
            "Pointy top": "the orientation's radio buttons: the inventory didn't read them",
            "Hexes with a point at the top: rows run straight across": "the same",
            "Flat top": "the same",
            "Hexes with a flat top: columns run straight down": "the same",
            "Grow the map when a stroke reaches its edge": "with its key: the View menu's Auto-expand Canvas has one now"}))

    def test_overlays_words_as_today(self):
        as_today(self.page, "section-overlays-on-selected-hex", "[data-section='Overlays on selected hex']",
                 differs=HEADER_LATER)

    def test_view_in_step_with_the_keys(self):
        p = self.page
        p.key("c")
        p.wait("hexplore.viewSection.labels.el.getAttribute('aria-checked') === 'true'")
        p.eval("(() => { const s = hexplore.viewSection.mode; s.value = 'Offset'; s.dispatchEvent(new Event('change')); return true; })()")
        self.assertEqual(p.eval("hexplore.map.coordMode"), "Offset")
        before = p.eval("hexplore.map.size")
        p.eval("(() => { const s = hexplore.viewSection.slider; s.value = String(Math.log(60)); s.dispatchEvent(new Event('input')); return true; })()")
        p.settle()
        self.assertAlmostEqual(p.eval("hexplore.map.size"), 60, delta=1)
        self.assertNotEqual(before, 60)
        self.assertEqual(p.eval("hexplore.viewSection.sizeLabel.textContent"), "60 px")
        p.key("v")
        p.wait("hexplore.viewSection.gaps.el.getAttribute('aria-checked') === 'false'")

    def test_grid_changes(self):
        p = self.page
        p.eval("(() => { const b = hexplore.gridSection.spins.columns.box; b.value = '15'; b.dispatchEvent(new Event('change')); return true; })()")
        p.wait("hexplore.gridSection.data.columns === 15")
        self.assertEqual(self.on_engine(lambda e: e.doc.grid.columns), 15)
        p.eval("(() => { const s = hexplore.gridSection.shape; s.value = 'Hexagon'; s.dispatchEvent(new Event('change')); return true; })()")
        p.wait("hexplore.gridSection.data.shape === 'Hexagon'")
        self.assertFalse(p.eval("hexplore.gridSection.spins.radius.box.disabled"))
        self.assertTrue(p.eval("hexplore.gridSection.spins.columns.box.disabled"))
        p.eval("(hexplore.gridSection.flat.el.click(), true)")   # Flat top
        p.wait("hexplore.gridSection.data.pointy === false")
        p.eval("(() => { const b = hexplore.gridSection.expand; b.value = '160'; b.dispatchEvent(new Event('change')); return true; })()")
        p.wait("!hexplore.gridSection.note.classList.contains('hx-hidden')")

    def test_range(self):
        p = self.page
        h = list(self.hs[40])
        p.eval(f"hexplore.pieces.find.goToHex({h})")
        p.wait("hexplore.select.sel.hexes.size === 1")
        p.click_element("[data-overlay='range']")
        p.wait("hexplore.select.rangeHexes.length > 0")
        n = p.eval("hexplore.select.rangeHexes.length")
        self.assertLessEqual(n, 18)
        p.eval("(() => { const b = document.querySelector('.hx-range-radius'); b.value = '3'; b.dispatchEvent(new Event('change')); return true; })()")
        p.wait(f"hexplore.select.rangeHexes.length > {n}")


if __name__ == "__main__":
    unittest.main()
