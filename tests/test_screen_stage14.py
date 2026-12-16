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
import test_screen_stage12 as s12
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, inventory_map, new_words, old_words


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



# What every section's header said differently until 14.11 (dragging sections, popping
# them out): nothing now, every header as today. Kept by name for the tests that use it.
HEADER_LATER = {}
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


TAG_ROW_TIPS = "the rows' tooltips (today's TreeTooltip, not read by the inventory)"
WINDOW_TITLE = "the window's title (in its title bar today)"
ADVANCED_FOLD = {
    "Click to fold or unfold it; drag it up or down to move it":
        "the Advanced fold's tooltip: it folds; it doesn't move",
    "Click to fold or unfold it": "the same",
}


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1405TagsTest(ScreenCase):
    """14.05: Tags and Tag priority, and the tag piece's buttons and windows."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        p = self.page
        p.eval("(hexplore.frame.showLeft(true), true)")
        p.settle()
        self.ids = p.eval("Object.fromEntries(hexplore.tagPiece.rows().map(r => [r.path, r.id]))")

    def tid(self, path):
        return self.ids[path]

    def window(self, call, wait=".hx-shade"):
        """Open a window with `call` (JavaScript), not waiting for its answer."""
        p = self.page
        p.eval(f"(window.__got = undefined, {call}.then(v => {{ window.__got = v === undefined ? null : v; }}), true)")
        p.wait(f"!!document.querySelector('{wait}')")
        p.settle()

    def button(self, text):
        """Press a button of the window on top."""
        self.page.eval(f"""(() => {{ const shades = document.querySelectorAll('.hx-shade');
          const b = [...shades[shades.length - 1].querySelectorAll('.hx-dialog-buttons button')]
          .find(b => b.textContent === {json.dumps(text)}); b.click(); return true; }})()""")

    def show(self, selector):
        """Scroll the left panel so `selector` is in view."""
        self.page.eval(f"(document.querySelector({json.dumps(selector)}).scrollIntoView({{block: 'center'}}), true)")
        self.page.settle()

    def test_tags_words_as_today(self):
        p = self.page
        # The inventory reads every row of the tree, scrolled into view or not.
        p.eval("(document.querySelector(\"[data-section='Tags'] .hx-tag-list\").style.maxHeight = 'none', true)")
        p.settle()
        differs = dict(HEADER_LATER)
        for path in self.ids:
            differs[f"{path}: double-click to edit it; right-click for more"] = TAG_ROW_TIPS
        as_today(p, "section-tags", "[data-section='Tags']", differs=differs)

    def test_the_more_menu_as_today(self):
        p = self.page
        with open(os.path.join(stage12_helpers.INVENTORY, "section-tags.json"), encoding="utf-8") as f:
            today = json.load(f)["menus"]["More"]
        self.show("[data-section='Tags'] .hx-more")
        p.click_element("[data-section='Tags'] .hx-more")
        p.wait("hexplore.frame.menubar.open.length > 0")
        got = p.eval("hexplore.frame.menubar.open[0].rows.map(r => r.querySelector('.hx-menu-label') ? r.querySelector('.hx-menu-label').textContent : r.textContent).filter(t => t)")
        self.assertEqual(got, today)
        p.key("Escape")

    def test_priority_words_as_today(self):
        p = self.page
        p.eval("(hexplore.frame.stash.unstash('section:Tag priority'), true)")
        p.settle()
        differs = dict(HEADER_LATER)
        differs["Drag it, or use Move up and Move down: where a hex has several tags, the higher one's "
                "color and icon win"] = TAG_ROW_TIPS
        as_today(p, "section-tag-priority", "[data-section='Tag priority']", differs=differs)

    def test_priority_moves(self):
        p = self.page
        p.eval("(hexplore.frame.stash.unstash('section:Tag priority'), true)")
        p.settle()
        city = self.tid("settlement > city")
        self.show("[data-section='Tag priority'] .hx-button-row")
        p.click_element(f"[data-section='Tag priority'] .hx-tag-row[data-id='{city}']")
        p.eval("(hexplore.prioritySection.buttons['Move up'].click(), true)")
        p.wait(f"hexplore.tagPiece.data.priority[0].id === '{city}'")
        self.assertEqual(self.on_engine(lambda e: e.doc.priority[0]), city)
        # A drag is one undo step too.
        rows = p.eval("[...document.querySelectorAll(\"[data-section='Tag priority'] .hx-tag-row\")].map(r => { const b = r.getBoundingClientRect(); return [b.left + 30, b.top + b.height / 2]; })")
        (x0, y0), y3 = rows[0], rows[3][1]
        o = (0, 0)   # the page's own coordinates
        p.move(x0, y0, origin=o)
        p.press(x0, y0, origin=o)
        for y in (y0 + 6, y3 + 6, y3 + 8):
            p.move(x0, y, buttons=1, origin=o)
        p.release_mouse(x0, y3 + 8, origin=o)
        p.wait(f"hexplore.tagPiece.data.priority[0].id !== '{city}'")
        self.assertEqual(self.on_engine(lambda e: e.doc.priority.index(city)), 3)

    def test_new_window_words_as_today(self):
        h = list(self.hs[3])
        self.window(f"hexplore.tagPiece.newTag(null, {{hexes: [{h}]}})", ".hx-tag-dialog")
        differs = dict(ADVANCED_FOLD, **{"New tag": WINDOW_TITLE})
        as_today(self.page, "tag-window-new", ".hx-tag-dialog", differs=differs)
        self.button("Cancel")
        self.page.wait("window.__got === null")

    def test_child_window_words_as_today(self):
        h = list(self.hs[3])
        sid = self.tid("settlement")
        self.window(f"hexplore.tagPiece.newTag('{sid}', {{hexes: [{h}]}})", ".hx-tag-dialog")
        differs = dict(ADVANCED_FOLD, **{"New tag": WINDOW_TITLE})
        as_today(self.page, "tag-window-child", ".hx-tag-dialog", differs=differs)
        self.button("Cancel")

    def test_edit_window_words_as_today(self):
        sid = self.tid("settlement")
        self.window(f"hexplore.tagPiece.edit('{sid}')", ".hx-tag-dialog")
        differs = dict(ADVANCED_FOLD, **{"Edit tag": WINDOW_TITLE})
        as_today(self.page, "tag-window-edit", ".hx-tag-dialog", differs=differs)
        self.button("Cancel")

    def test_rename_move_and_delete_windows_as_today(self):
        p = self.page
        sid = self.tid("settlement")
        self.window(f"hexplore.tagPiece.rename('{sid}')")
        as_today(p, "tag-window-rename", ".hx-dialog", differs={"Rename tag": WINDOW_TITLE})
        p.eval("(document.querySelector('.hx-tag-entry').value = 'towns', true)")
        self.button("OK")
        p.wait(f"hexplore.tagPiece.row('{sid}').name === 'towns'")
        self.assertEqual(self.on_engine(lambda e: e.doc.tags[sid].name), "towns")
        self.on_engine(lambda e: e.doc.undo())
        p.wait(f"hexplore.tagPiece.row('{sid}').name === 'settlement'")
        self.window(f"hexplore.tagPiece.move('{sid}')")
        as_today(p, "tag-window-move", ".hx-dialog", differs={"Change parent": WINDOW_TITLE})
        self.button("Cancel")
        p.wait("!document.querySelector('.hx-shade')")
        self.window(f"hexplore.tagPiece.remove('{sid}')")
        as_today(p, "tag-window-delete", ".hx-dialog", differs={"Delete tag": WINDOW_TITLE})
        self.button("Yes")
        p.wait(f"!hexplore.tagPiece.has('{sid}')")
        self.assertFalse(self.on_engine(lambda e: sid in e.doc.tags))

    def test_a_new_tag_from_the_section(self):
        p = self.page
        p.eval("(hexplore.tagsSection.buttons['+ Tag'].click(), true)")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        p.settle()
        # Its checks, as today: no name says why, and the window stays.
        self.button("Create tag")
        p.wait("document.querySelector('.hx-tag-error').textContent === 'A tag needs a name.'")
        p.eval("(document.querySelector('.hx-tag-name-box').value = 'outpost', true)")
        self.button("Create tag")
        # Nothing on the map shows it: the warning, then OK.
        p.wait("(document.querySelector('.hx-dialog-title') || {}).textContent === \"This tag won't show on the map\"")
        self.button("OK")
        p.wait("hexplore.tagPiece.rows().some(r => r.name === 'outpost')")
        tid = p.eval("hexplore.tagPiece.rows().find(r => r.name === 'outpost').id")
        p.wait(f"hexplore.tagsSection.tree.chosen === '{tid}'")
        self.assertTrue(self.on_engine(lambda e: tid in e.doc.tags))
        # Give it a look... opens Edit with Advanced on.
        p.eval("(hexplore.tagsSection.buttons['+ Tag'].click(), true)")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        p.eval("(document.querySelector('.hx-tag-name-box').value = 'bivouac', true)")
        self.button("Create tag")
        p.wait("(document.querySelector('.hx-dialog-title') || {}).textContent === \"This tag won't show on the map\"")
        self.button("Give it a look...")
        p.wait("(document.querySelector('.hx-dialog-title') || {}).textContent === 'Edit tag'")
        p.settle()
        self.assertEqual(p.eval("document.querySelector('.hx-tag-advanced-bar').textContent"), "ADVANCED: ON")
        self.assertFalse(p.eval("document.querySelector('.hx-tag-advanced-body').classList.contains('hx-hidden')"))
        p.click_element(".hx-tag-quick-pick")
        p.wait("document.querySelector('.hx-tag-color-prev polygon') && document.querySelector('.hx-tag-color-prev polygon').getAttribute('fill') === '#e57373'")
        self.button("OK")
        camp = p.eval("hexplore.tagPiece.rows().find(r => r.name === 'bivouac').id")
        p.wait(f"hexplore.tagPiece.row('{camp}').fill === '#e57373'")
        self.assertEqual(self.on_engine(lambda e: (e.doc.tags[camp].color, e.doc.tags[camp].advanced)),
                         ("#e57373", True))

    def test_child_needs_a_tag_picked(self):
        p = self.page
        p.eval("(hexplore.tagsSection.buttons['+ Child'].click(), true)")
        p.wait("hexplore.lastNote === 'Select a tag first, then add a child to it.'")

    def test_a_field_in_the_window(self):
        p = self.page
        sid = self.tid("settlement")
        self.window(f"hexplore.tagPiece.edit('{sid}')", ".hx-tag-dialog")
        p.eval("([...document.querySelectorAll('.hx-fields-buttons button')].find(b => b.textContent === 'Add').click(), true)")
        p.wait("!!document.querySelector('.hx-field-window')")
        p.eval("(() => { const s = document.querySelector('.hx-field-type'); s.value = '3'; s.dispatchEvent(new Event('change')); return true; })()")
        p.eval("(document.querySelector('.hx-field-window input').value = 'kind', true)")
        self.button("OK")   # the field window's: no options yet
        p.wait("[...document.querySelectorAll('.hx-tag-error')].some(e => e.textContent === 'Add at least one option to pick from.')")
        p.eval("(document.querySelector('.hx-field-options').value = 'hamlet\\nburg', true)")
        self.button("OK")
        p.wait("!document.querySelector('.hx-field-window')")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-fields-body .hx-fields-row')].map(r => r.textContent)"),
                         ["populationNumber", "kindPick from listhamlet, burg"])
        self.button("OK")
        p.wait("!document.querySelector('.hx-shade')")
        self.assertEqual(self.on_engine(lambda e: [(f.name, f.options) for f in e.doc.tags[sid].fields]),
                         [("population", []), ("kind", ["hamlet", "burg"])])

    def test_a_change_shows_in_every_checklist(self):
        """The piece's checklist with Hex details' buttons (Link icon to tag, New hex field's
        Some list and Hex details use it from 14.06): a tag made there starts ticked, a
        deleted one is unticked, and a change shows at once in the Tags section too."""
        p = self.page
        p.eval("""import('./tags.js').then(m => {
          const box = document.createElement('div');
          box.id = 'picker-test';
          box.style.cssText = 'position:fixed;left:400px;top:80px;width:360px;z-index:50;background:#111';
          document.body.appendChild(box);
          window.__picked = [];
          window.__picker = new m.TagPicker(hexplore.tagPiece, { onChange: (t) => { window.__picked = t; } });
          box.appendChild(window.__picker.el);
          return true; })""")
        p.wait("!!window.__picker")
        self.assertEqual(p.eval("Object.values(window.__picker.checklist.buttons).map(b => b.textContent)"),
                         ["New...", "Child...", "Rename...", "Edit...", "Move...", "Delete..."])
        self.assertTrue(p.eval("window.__picker.checklist.buttons.child.disabled"))
        p.eval("(window.__picker.checklist.buttons.new.click(), true)")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        p.eval("(document.querySelector('.hx-tag-name-box').value = 'shrine', true)")
        self.button("Create tag")
        p.wait("(document.querySelector('.hx-dialog-title') || {}).textContent === \"This tag won't show on the map\"")
        self.button("OK")
        p.wait("window.__picked.length === 1")
        shrine = p.eval("window.__picked[0]")
        self.assertEqual(p.eval(f"hexplore.tagPiece.row('{shrine}').name"), "shrine")
        self.assertTrue(p.eval(f"!!document.querySelector(\"[data-section='Tags'] .hx-tag-row[data-id='{shrine}']\")"))
        # Renamed from the Tags section: the checklist shows it at once.
        self.on_engine(lambda e: e.doc.update_tag(shrine, name="temple"))
        p.wait(f"document.querySelector(\"#picker-test .hx-tag-row[data-id='{shrine}'] .hx-tag-name\").textContent === 'temple'")
        # Deleted from the checklist: unticked.
        p.eval("(window.__picker.checklist.buttons.delete.click(), true)")
        p.wait("!!document.querySelector('.hx-shade')")
        self.button("Yes")
        p.wait("window.__picked.length === 0")
        self.assertFalse(self.on_engine(lambda e: shrine in e.doc.tags))


CHECKLIST_BUTTONS = {
    t: "the tag piece's buttons beside every checklist (notes-after-stage-11 section 9)"
    for t in ("New...", "New top-level tag", "Child...", "New child tag under the chosen tag",
              "Rename...", "Rename the chosen tag", "Edit...",
              "Edit the chosen tag (name, fields, Advanced)", "Move...",
              "Change the chosen tag's parent", "Delete...", "Delete the chosen tag")}


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1406IconsTest(ScreenCase):
    """14.06: the Icons section, Stamp at the hex center and Link icon to tag."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        p = self.page
        p.eval("(hexplore.frame.showLeft(true), true)")
        p.settle()

    def button(self, text):
        Step1405TagsTest.button(self, text)

    def test_icons_words_as_today(self):
        as_today(self.page, "section-icons", "[data-section='Icons']", differs=HEADER_LATER)

    def test_the_menu_as_today(self):
        p = self.page
        with open(os.path.join(stage12_helpers.INVENTORY, "section-icons.json"), encoding="utf-8") as f:
            today = json.load(f)["menus"]["Link icon to tag"]
        p.eval("(document.querySelector('.hx-link-icon').scrollIntoView({block: 'center'}), true)")
        p.settle()
        p.click_element(".hx-link-icon")
        p.wait("hexplore.frame.menubar.open.length > 0")
        got = p.eval("hexplore.frame.menubar.open[0].rows.map(r => r.querySelector('.hx-menu-label').textContent)")
        self.assertEqual(got, today)
        self.assertEqual(p.eval("hexplore.frame.menubar.open[0].rows[0].querySelectorAll('.hx-menu-picture canvas').length"), 1)
        p.key("Escape")

    def test_the_window_as_today_and_a_new_tag_starts_ticked(self):
        p = self.page
        star = p.eval("hexplore.iconTool.strip.stamp")
        p.eval(f"(window.__got = undefined, hexplore.iconsSection.linkIcon('{star}').then(v => {{ window.__got = v; }}), true)")
        p.wait("!!document.querySelector('.hx-link-dialog .hx-tag-row')")
        p.settle()
        differs = dict(CHECKLIST_BUTTONS)
        differs.update({
            "Link icon to tag": "the window's title (in its title bar today)",
            "New tags are made in Hex details or the Tags section.":
                "the checklist's line goes, with nothing in its place (section 9)",
            "Fold the description to one line": "one description now, where there were two"})
        as_today(p, "link-icon-to-tag-window", ".hx-link-dialog", differs=differs)
        # New... there: the tag starts ticked.
        p.eval("([...document.querySelectorAll('.hx-link-dialog .hx-tag-buttons button')][0].click(), true)")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        p.eval("(document.querySelector('.hx-tag-name-box').value = 'star-marked', true)")
        self.button("Create tag")
        p.wait("(document.querySelector('.hx-shade:last-child .hx-dialog-title') || {}).textContent === \"This tag won't show on the map\"")
        self.button("OK")
        p.wait("document.querySelectorAll('.hx-shade').length === 1")
        tid = p.eval("hexplore.tagPiece.rows().find(r => r.name === 'star-marked').id")
        self.assertTrue(p.eval(f"!!document.querySelector(\".hx-link-dialog .hx-tag-row[data-id='{tid}'] [data-icon='check-on']\")"))
        # OK: Shapes is built in, so a copy gets the tag; the hexes with a star are asked about.
        self.button("OK")
        p.wait("(document.querySelector('.hx-shade:last-child .hx-dialog-title') || {}).textContent === 'Icon tags'")
        self.button("No")
        p.wait("window.__got !== undefined")
        copy = p.eval("window.__got.icon")
        self.assertEqual(self.on_engine(lambda e: (e.doc.palette_of_icon(copy).name,
                                                   e.doc.palette_icon(copy).carried_tags)),
                         ("Shapes (copy)", [tid]))
        p.wait(f"hexplore.iconTool.strip.stamp === '{copy}'")

    def test_stamp_where_you_click(self):
        p = self.page
        p.eval("(document.querySelector(\"[data-section='Icons'] .hx-check\").scrollIntoView({block: 'center'}), true)")
        p.settle()
        p.click_element("[data-section='Icons'] .hx-check")
        self.assertFalse(p.eval("hexplore.iconTool.center"))
        self.assertEqual(p.eval("hexplore.iconsSection.center.el.getAttribute('aria-checked')"), "false")
        p.eval("hexplore.frame.setTool('stamp')")
        h = list(self.hs[20])
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        size = p.eval("hexplore.map.size")
        n = self.on_engine(lambda e: len(e.doc.cells[tuple(h)].icons))
        p.click(x + size * 0.3, y + size * 0.2)
        p.settle()
        icons = self.on_engine(lambda e: [(round(i.x, 2), round(i.y, 2)) for i in e.doc.cells[tuple(h)].icons])
        self.assertEqual(len(icons), n + 1)
        self.assertAlmostEqual(icons[-1][0], 0.3, delta=0.05)
        self.assertAlmostEqual(icons[-1][1], 0.2, delta=0.05)


FIELDS_HELP = (
    "A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, "
    "search and compare the same fact across hexes.\n\nExamples:\n* An \"Explored\" yes/no field on "
    "every biome hex lets a rule mark unexplored hexes so the party's progress shows on the map.\n"
    "* A \"Controlled by\" pick-from-a-list field holding your factions lets Find show every hex "
    "the Cult of Kurtulmak holds.")
LATER_1408 = {t: "Portals, Fields, Icons and Open in window come in 14.08" for t in (
    "Open in window", "Open this hex in a window of its own", "PORTALS", "Portal...",
    "Make a portal from this hex to another one", "Go", "Go to the hex at the portal's other end",
    "Marker...", "The portal's mark on the map", "Remove", "Take the portal picked away",
    "Default marker...", "The mark new portals get", "Fold the description to one line",
    "A portal joins this hex to another, on this Level or another: stairs, a cave mouth, a magic gate.",
    "Select a single hex to give it a portal.",
    FIELDS_HELP, "FIELDS", "population", "1200", "population: type here", "+ Field for this hex",
    "A new field for this hex, which can go on other hexes too",
    "No fields yet. Tags with fields add them here. 3 more fields not shared by all selected hexes.",
    "ICONS", "Edit icons...", "Open the hex's icons in the icon editor", "Up",
    "Draw it higher (over the others)", "Down", "Draw it lower", "Delete",
    "Delete the chosen icon from this hex",
    "No icons. Use the Icon Tool (3), drag one from its strip, or Edit icons.",
    "Select a single hex to edit its icons.")}
# "settlement" is also the Fields section's heading for its fields (14.08): taken out of
# both lists, the Tags checklist's row goes with it.
LATER_1408["settlement"] = "the Fields section's heading (14.08); the Tags row goes with it"
DETAILS_1408 = {
    FIELDS_HELP: "what a field is, on the Fields header, its name and the note (today's empty note's was read too)",
    "The hex's portals: pick one, then Go, Marker... or Remove": "the lists' tooltips (Tk's Listbox's weren't read)",
    "The hex's icons, top first (the first is drawn on top)": "the same",
    "Edit icons...": "the icon editor comes in Stage 15",
    "Open the hex's icons in the icon editor": "the same",
}
NOTES_SIDE = {t: "the notes' side, checked on its own" for t in (
    "NOTES", "Line one Line two", "type here", "(mixed)")}
NOTES_SIDE["Click to fold or unfold it; drag it up or down to move it"] = \
    "the headers of the sections 14.08 brings and of the notes' side (the headers are checked on their own)"
NAME_TIP = {
    "A file or a web link that goes with this hex": "the Name box's tooltip was the attachment's",
    "The hex's name": "the Name box's own tooltip"}


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1407DetailsTest(ScreenCase):
    """14.07: the right panel and Hex details' Coordinates, Name, Tags and Notes."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        self.h = list(self.hs[20])

    def pick(self, hexes, anchor=True):
        p = self.page
        a = json.dumps(hexes[-1] if anchor else None)
        p.eval(f"hexplore.link.request('select', {{how: 'set', hexes: {json.dumps(hexes)}, anchor: {a}}}).then(r => hexplore.select.load(r.value))")
        p.wait(f"hexplore.details.data && hexplore.details.data.targets.length === {len(hexes)}")
        p.settle()

    def test_one_hex_words_as_today(self):
        p = self.page
        self.pick([self.h])
        differs = dict(LATER_1408, **NOTES_SIDE, **NAME_TIP)
        as_today(p, "hex-details-one-hex", ".hx-details", differs=differs)
        heads = [w for w in new_words(p, ".hx-details-sections") if w.startswith("Click to fold")]
        # On every header and its name; the Fields header's say what a field is (14.08).
        self.assertEqual(len(heads), 2 * 5)
        self.assertEqual(new_words(p, ".hx-details-notes"), [
            "Click to fold or unfold it; drag it up or down to move it", "NOTES",
            "Click to fold or unfold it; drag it up or down to move it", "Line one Line two", "type here"])

    def test_several_hexes_words_as_today(self):
        p = self.page
        hexes = [list(self.hs[i]) for i in (20, 30, 40)]   # the inventory's
        self.pick(hexes, anchor=False)   # as the inventory's: no hex clicked last
        differs = dict(LATER_1408, **NOTES_SIDE, **NAME_TIP)
        as_today(p, "hex-details-several-hexes", ".hx-details", differs=differs)
        self.assertEqual(p.eval("document.querySelector('.hx-details-notes-box').value"), "(mixed)")

    def test_the_right_panel_words_as_today(self):
        p = self.page
        self.pick([self.h])
        differs = dict(LATER_1408, **NOTES_SIDE, **NAME_TIP)
        as_today(p, "right-panel", ".hx-side-right", differs=differs)

    def test_typing_a_name_is_one_undo_step(self):
        p = self.page
        self.pick([self.h])
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        p.click_element(".hx-details-name")
        p.key("End")
        p.type_text(" Keep")
        p.click_element(".hx-details-attachment")   # leaving the box seals the typing
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[tuple(self.h)].name),
                         "Ironhold (Château du Nord) Keep")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)

    def test_ticking_a_tag_and_the_buttons(self):
        p = self.page
        self.pick([self.h])
        dungeon = self.on_engine(lambda e: next(t for t in e.doc.walk() if e.doc.tags[t].name == "dungeon"))
        p.eval(f"(document.querySelector(\".hx-details .hx-tag-row[data-id='{dungeon}']\").click(), true)")
        p.wait(f"hexplore.details.tagRows['{dungeon}'] && hexplore.details.tagRows['{dungeon}'].state === 'on'")
        self.assertIn(dungeon, self.on_engine(lambda e: e.doc.cells[tuple(self.h)].tags))
        self.assertFalse(p.eval("hexplore.details.checklist.buttons.child.disabled"))
        # New... here offers to put the new tag on the hex.
        p.eval("(hexplore.details.checklist.buttons.new.click(), true)")
        p.wait("!!document.querySelector('.hx-tag-tick')")
        self.assertEqual(p.eval("document.querySelector('.hx-tag-tick').textContent"), "Put it on this hex")

    def test_more_and_the_sections_order_and_folds(self):
        p = self.page
        self.pick([self.h])
        p.eval("(hexplore.details.moreButton.click(), true)")
        p.wait("!hexplore.details.summary.classList.contains('hx-hidden')")
        self.assertEqual(p.eval("hexplore.details.moreButton.textContent"), "Less")
        self.assertTrue(p.eval("hexplore.settings.details_more"))
        # Name dragged below Portals.
        r = p.eval("(() => { const h = document.querySelector(\".hx-details-section[data-section='Name'] .hx-details-head\").getBoundingClientRect(); const n = document.querySelector(\".hx-details-section[data-section='Portals']\").getBoundingClientRect(); return [h.left + 30, h.top + h.height / 2, n.bottom - 4]; })()")
        o = (0, 0)
        p.move(r[0], r[1], origin=o)
        p.press(r[0], r[1], origin=o)
        for y in (r[1] + 8, r[2] - 20, r[2]):
            p.move(r[0], y, buttons=1, origin=o)
        p.release_mouse(r[0], r[2], origin=o)
        p.wait("(hexplore.settings.details_sections || {}).order && hexplore.settings.details_sections.order.indexOf('Portals') < hexplore.settings.details_sections.order.indexOf('Name')")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-details-box > .hx-details-section:not(.hx-hidden)')].map(e => e.dataset.section)")[:3],
                         ["Coordinates", "Portals", "Name"])
        # A click folds it.
        p.click_element(".hx-details-section[data-section='Name'] .hx-details-head")
        p.wait("hexplore.settings.details_sections.folded.includes('Name')")
        self.assertTrue(p.eval("document.querySelector(\".hx-details-section[data-section='Name'] .hx-details-body\").classList.contains('hx-hidden')"))

    def test_the_right_panel_shows_folds_and_stashes(self):
        p = self.page
        self.pick([self.h])
        self.assertTrue(p.eval("hexplore.frame.rightShown()"))
        p.eval("(hexplore.frame.showRight(false), true)")
        p.wait("hexplore.frame.right.collapsed")
        self.assertTrue(p.eval("hexplore.settings.right_collapsed"))
        p.eval("(hexplore.frame.showRight(true), true)")
        p.wait("!hexplore.frame.right.collapsed")
        p.click_element(".hx-panel-head [data-tool='stash']")
        p.wait("hexplore.frame.stash.isStashed('details')")
        self.assertTrue(p.eval("hexplore.frame.right.el.classList.contains('hx-hidden')"))
        self.assertFalse(p.eval("hexplore.frame.rightShown()"))
        p.eval("(hexplore.frame.showRight(true), true)")   # View > Right Panel brings it back
        p.wait("!hexplore.frame.stash.isStashed('details')")
        self.assertFalse(p.eval("hexplore.frame.right.el.classList.contains('hx-hidden')"))

    def test_wide_it_splits_in_two(self):
        p = self.page
        self.pick([self.h])
        self.assertFalse(p.eval("hexplore.details.el.classList.contains('hx-split')"))
        p.eval("(hexplore.frame.right.setWidth(640), true)")
        p.wait("hexplore.details.el.classList.contains('hx-split')")
        left = p.eval("hexplore.details.left.getBoundingClientRect().right")
        notes = p.eval("hexplore.details.notesSide.getBoundingClientRect().left")
        self.assertGreater(notes, left)



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1408DetailsTest(ScreenCase):
    """14.08: Hex details' Portals, Fields and Icons, its windows, and Open in window."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        self.h = list(self.hs[20])

    pick = Step1407DetailsTest.pick

    def button(self, text):
        Step1405TagsTest.button(self, text)

    def window(self, call, wait):
        Step1405TagsTest.window(self, call, wait)

    def test_one_hex_words_as_today(self):
        p = self.page
        self.pick([self.h])
        as_today(p, "hex-details-one-hex", ".hx-details", differs=dict(DETAILS_1408, **NOTES_SIDE, **NAME_TIP))

    def test_several_hexes_words_as_today(self):
        p = self.page
        self.pick([list(self.hs[i]) for i in (20, 30, 40)], anchor=False)
        as_today(p, "hex-details-several-hexes", ".hx-details", differs=dict(DETAILS_1408, **NOTES_SIDE, **NAME_TIP))

    def test_the_right_panel_words_as_today(self):
        p = self.page
        self.pick([self.h])
        differs = dict(DETAILS_1408, **NOTES_SIDE, **NAME_TIP)
        as_today(p, "right-panel", ".hx-side-right", differs=differs)

    def test_the_window_words_as_today(self):
        p = self.page
        self.pick([self.h])
        p.eval(f"(hexplore.openDetailsWindow([{self.h}]), true)")
        p.wait("!!hexplore.detailsWindow && !!hexplore.detailsWindow.form.data")
        p.settle()
        differs = dict(DETAILS_1408, **NOTES_SIDE, **NAME_TIP)
        differs.update({
            "The hex's icons, top first (the first is drawn on top); double-click to edit them":
                "the icon editor comes in Stage 15"})
        # Its two sides read side by side, so their words interleave by height: the same
        # words as today's window, in another order.
        skip = {" ".join(k.split()) for k in differs}
        old = sorted(w for w in old_words("details-window") if w not in skip)
        new = sorted(w for w in new_words(p, ".hx-details-window .hx-float-body") if w not in skip)
        self.assertEqual(new, old)
        self.assertEqual(p.eval("document.querySelector('.hx-details-window .hx-float-title').textContent"),
                         "Ironhold (Château du Nord) (8, 1) - Hex details")
        p.eval("(hexplore.detailsWindow.close(), true)")
        self.assertFalse(p.eval("!!hexplore.detailsWindow"))

    def test_new_hex_field_window_as_today(self):
        p = self.page
        self.pick([self.h])
        self.window("hexplore.details.newField()", ".hx-field-window")
        as_today(p, "new-hex-field-window", ".hx-field-dialog", differs={"New hex field": WINDOW_TITLE})
        p.eval("([...document.querySelectorAll('.hx-field-window .hx-radio')].find(b => b.textContent === 'Some').click(), true)")
        p.wait("document.querySelector('.hx-field-apply').textContent === 'Apply to 0 other hexes?'")
        p.settle()
        differs = dict(CHECKLIST_BUTTONS, **{"New hex field": WINDOW_TITLE})
        as_today(p, "new-hex-field-window-some", ".hx-field-dialog", differs=differs)

    def test_a_field_for_these_hexes_with_some_tags(self):
        p = self.page
        self.pick([self.h])
        self.window("hexplore.details.newField()", ".hx-field-window")
        p.eval("(document.querySelector('.hx-field-window input').value = 'patrol', true)")
        p.eval("([...document.querySelectorAll('.hx-field-window .hx-radio')].find(b => b.textContent === 'Some').click(), true)")
        p.wait("!document.querySelector('.hx-field-tags').classList.contains('hx-hidden')")
        # A tag made with New... there starts ticked.
        p.eval("(document.querySelector('.hx-field-tags .hx-tag-buttons button').click(), true)")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        p.eval("(document.querySelector('.hx-tag-name-box').value = 'patrolled', true)")
        self.button("Create tag")
        p.wait("(document.querySelector('.hx-shade:last-child .hx-dialog-title') || {}).textContent === \"This tag won't show on the map\"")
        self.button("OK")
        p.wait("document.querySelector('.hx-field-apply').textContent.startsWith('Apply to ')")
        tid = p.eval("hexplore.tagPiece.rows().find(r => r.name === 'patrolled').id")
        self.assertTrue(p.eval(f"!!document.querySelector(\".hx-field-tags .hx-tag-row[data-id='{tid}'] [data-icon='check-on']\")"))
        self.button("OK")
        p.wait("!document.querySelector('.hx-shade')")
        rule = self.on_engine(lambda e: [(r.field.name, r.tags) for r in e.doc.field_rules])
        self.assertIn(("patrol", [tid]), rule)

    def test_a_portal_made_marked_and_followed(self):
        p = self.page
        self.pick([self.h])
        self.window("hexplore.details.portalWindow()", ".hx-portal-map")
        p.wait("document.querySelector('.hx-portal-chosen').textContent === 'Chosen: Caves (8, 1)'")
        differs = {"Portal from this hex": WINDOW_TITLE}
        as_today(p, "portal-dialog-window", ".hx-portal-dialog", differs=differs)
        self.button("Make portal")
        p.wait("hexplore.details.data.portals.rows.length === 1")
        self.assertEqual(p.eval("hexplore.details.data.portals.rows[0].text"), "Portal: Caves (8, 1)")
        p.eval("(document.querySelector('.hx-portal-list [data-i]').click(), true)")
        self.assertFalse(p.eval("hexplore.details.portalButtons['Marker...'].disabled"))
        p.eval("(window.__got = undefined, hexplore.details.portalMarker().then(() => { window.__got = 1; }), true)")
        p.wait("!!document.querySelector('.hx-shade')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), "Portal marker")
        self.button("OK")
        p.wait("window.__got === 1")
        p.eval("(hexplore.details.portalButtons.Go.click(), true)")
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        p.wait("hexplore.select.sel.hexes.size === 1")
        self.assertEqual(self.on_engine(lambda e: e.doc.sheet.level), caves)

    def test_double_click_opens_the_window(self):
        p = self.page
        x, y = p.eval(f"hexplore.map.centerOf({self.h[0]}, {self.h[1]})")
        o = p._origin()
        for clicks in (1, 2):
            p._mouse("mousePressed", x, y, "left", 1, clicks, 0, o)
            p._mouse("mouseReleased", x, y, "left", 0, clicks, 0, o)
        p.wait("!!hexplore.detailsWindow")
        p.wait("hexplore.detailsWindow.form.data && hexplore.detailsWindow.form.data.targets.length === 1")



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1409ModesTest(ScreenCase):
    """14.09: Paint, Annotate and Showcase: the keys, the layout, the panels over the map."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        self.h = list(self.hs[20])

    pick = Step1407DetailsTest.pick

    def shown(self, sel):
        return self.page.eval(f"(() => {{ const e = document.querySelector({json.dumps(sel)}); "
                              "return !!e && e.getBoundingClientRect().width > 0; })()")

    def test_every_key_and_the_menu(self):
        p = self.page
        for key, mode in (("F2", "annotate"), ("F3", "showcase"), ("F1", "paint"), ("Tab", "annotate"),
                          ("Shift+Tab", "paint")):
            p.key(key)
            p.wait(f"hexplore.modes.mode === '{mode}'")
            self.assertEqual(self.on_engine(lambda e: [s.mode for s in e.screens.values()]), [mode])
        self.assertEqual(p.eval("hexplore.frame.menubar.read(['Mode'])"), [
            ["Paint", "F1", True, True], ["Annotate", "F2", False, True], ["Showcase", "F3", False, True],
            "-", ["Next Mode", "Tab", None, True], ["Previous Mode", "Shift+Tab", None, True]])
        p.click_element(".hx-mode-button[data-mode='annotate']")
        p.wait("hexplore.modes.mode === 'annotate'")

    def test_what_annotate_and_showcase_hold_back(self):
        p = self.page
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        view = {row[0]: row[3] for row in p.eval("hexplore.frame.menubar.read(['View'])") if row != "-"}
        self.assertEqual([k for k, on in view.items() if not on], [
            "Coordinate Labels", "Axial Coordinates", "Cube Coordinates", "Offset Coordinates",
            "Left Panel", "Right Panel", "Reset Panel Layout"])
        edit = {row[0]: row[3] for row in p.eval("hexplore.frame.menubar.read(['Edit'])") if row != "-"}
        self.assertFalse(edit["Clear Paint"])
        labels = p.eval("hexplore.map.showLabels")
        p.eval("hexplore.commands.run('view.labels')")
        p.wait("document.querySelector('.hx-toast').textContent === "
               "'Coordinate labels are hidden in Annotate and Showcase.'")
        self.assertEqual(p.eval("hexplore.map.showLabels"), labels)
        # Every tool works in Annotate; Showcase only selects, and keeps its files shut.
        p.key("q")
        p.wait("hexplore.frame.tool === 'erase'")
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase'")
        p.wait("hexplore.frame.tool === 'select'")
        p.eval("hexplore.commands.run('tool.erase')")
        p.wait("document.querySelector('.hx-toast').textContent === "
               "'Showcase is view-only. Press Esc to leave it.'")
        self.assertEqual(p.eval("hexplore.frame.tool"), "select")
        p.eval("hexplore.commands.run('file.save')")
        p.wait("document.querySelector('.hx-toast').textContent === "
               "'File commands are back when you leave Showcase (Esc).'")
        self.assertFalse(p.eval("!!document.querySelector('.hx-shade')"))

    def test_annotate_and_showcase_give_the_window_to_the_map(self):
        p = self.page
        self.assertTrue(self.shown(".hx-toolbar") and self.shown(".hx-status") and self.shown(".hx-side-right"))
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.settle()
        self.assertFalse(self.shown(".hx-toolbar") or self.shown(".hx-status") or self.shown(".hx-side-left")
                         or self.shown(".hx-side-right"))
        self.assertTrue(self.shown(".hx-menubar"))
        self.assertFalse(p.eval("hexplore.map.gaps"))   # Annotate's own hex borders: off at first
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase'")
        p.settle()
        self.assertFalse(self.shown(".hx-menubar"))
        # The status bar's message shows over the map.
        p.wait("!!document.querySelector('.hx-toast:not(.hx-hidden)')")
        self.assertEqual(p.eval("document.querySelector('.hx-toast').textContent"),
                         "Showcase: Esc leaves, Tab goes to the next mode, Ctrl+F finds.")
        # Esc leaves it (full screen, the browser's own Esc leaves full screen: the same).
        p.eval("hexplore.commands.run('edit.clear_selection')")
        p.wait("hexplore.modes.mode === 'annotate'")

    def test_annotates_hex_details_as_today(self):
        p = self.page
        self.pick([self.h])
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("hexplore.modes.details && hexplore.modes.details.data && hexplore.modes.details.data.targets.length === 1")
        p.settle()
        differs = dict(DETAILS_1408, **NOTES_SIDE, **NAME_TIP)
        differs["Pop out: its own window, floating over the map or anywhere else; closing it puts it back here"] = \
            "Annotate's floating Hex details doesn't pop out: pop-outs are Paint's (7.28)"
        differs["Close"] = "the close button's tooltip: today's said Close too, after Stash"
        differs["The hex's icons, top first (the first is drawn on top); double-click to edit them"] = \
            "the icon editor (and the double-click that opens it) comes in Stage 15"
        differs["1200"] = differs["population: type here"] = \
            "a field's box and its tooltip: Tk read them after the + Field button, the page in their place"
        as_today(p, "annotate-hex-details", ".hx-annotate-details", differs=differs)
        # Its close button hides it; it stays hidden (annotate_details).
        p.click_element(".hx-annotate-details [data-tool='close']")
        p.wait("hexplore.settings.annotate_details === false")
        p.wait("hexplore.link.waiting.size === 0")
        self.assertIs(self.on_engine(lambda e: e.settings.get("annotate_details")), False)
        self.assertFalse(self.shown(".hx-annotate-details"))

    def test_showcases_card_as_today(self):
        p = self.page
        self.pick([self.h])
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase'")
        p.wait("!!document.querySelector('.hx-showcase-card .hx-sc-title')")
        p.settle()
        differs = {"Close": "the close button's tooltip, as today's (its header reads as the window's)"}
        old = [w for w in old_words("showcase-card") if w not in differs]
        new = [w for w in new_words(p, ".hx-card-float") if w not in differs]
        self.assertEqual(new, old)

    def test_the_stashed_tray_over_the_map(self):
        p = self.page
        self.pick([self.h])
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("!!hexplore.modes.details")
        p.click_element(".hx-annotate-details [data-tool='stash']")
        p.wait("hexplore.frame.stash.isStashed('details')")
        p.wait("!!document.querySelector('.hx-stash-tray.hx-shown [data-stash=\"details\"]')")
        self.assertEqual(p.eval("document.querySelector('.hx-toast').textContent"),
                         "Hex details is stashed. Its button in the Stashed tray over the map brings it back.")
        p.click_element(".hx-stash-tray [data-stash='details']")
        p.wait("!hexplore.frame.stash.isStashed('details')")
        self.assertTrue(self.shown(".hx-annotate-details"))
        # In Paint the same stash is the right panel's, and the tray is gone.
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")
        self.assertFalse(self.shown(".hx-stash-tray"))

    def test_the_levels_bar_names_the_scale_outside_paint(self):
        p = self.page
        self.assertFalse(self.shown(".hx-levels.hx-scales"))
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.settle()
        self.assertTrue(self.shown(".hx-levels.hx-scales"))



# What Annotate's toolbar leaves out on purpose (14.10), by the text.
ANNOTATE_LATER = {
    "Add a swatch to this palette": "the strips' + comes with the palette windows (Stage 15)",
    "Add an icon to this palette": "the same",
    "Make a new route style": "the same",
    "Custom...": "Custom... isn't built in the toolbar's Swatch Tool row yet (Stage 12's row)",
    "Paint with a color of your own": "the same",
    "Tags": "Erase's row is Stage 13's, without the Tags chip (12.04)",
    "Scroll the strip left": "the strip's arrows, shown while it doesn't fit, as in the toolbar's row",
    "Scroll the strip right": "the same",
}
SELECT_HINT_TIP = "Click a hex to select it. Double-click opens it in a window."
ANNOTATE_FIND = {"Find": "Find shows once Gemini's Find piece is built",
                 "Search the hexes (Ctrl+F)": "the same"}


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1410AnnotateToolbarTest(ScreenCase):
    """14.10: Annotate's floating toolbar: its rows, the chips, folding, sizing, its place."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def setUp(self):
        super().setUp()
        p = self.page
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("!!document.querySelector('.hx-annotate-toolbar.hx-shown')")
        p.settle()

    def rect(self, sel):
        return self.page.eval(f"(() => {{ const r = document.querySelector({json.dumps(sel)})"
                              ".getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()")

    def drag_page(self, a, b):
        p = self.page
        p.move(a[0], a[1], origin=(0, 0))
        p.press(a[0], a[1], origin=(0, 0))
        for i in range(1, 6):
            p.move(a[0] + (b[0] - a[0]) * i / 5, a[1] + (b[1] - a[1]) * i / 5, buttons=1, origin=(0, 0))
        p.release_mouse(b[0], b[1], origin=(0, 0))

    def differs(self, tool):
        d = dict(ANNOTATE_LATER)
        if tool == "select":
            d[SELECT_HINT_TIP] = "the hint's tooltip, the toolbar's row's (the whole hint when it is cut)"
        if tool == "move":
            text = self.page.eval("document.querySelector('.hx-annotate-toolbar .hx-move-text').textContent")
            d[text] = "the line's tooltip, the toolbar's row's (the whole line when it is cut)"
        if not self.page.eval("!!hexplore.pieces.find.built"):
            d.update(ANNOTATE_FIND)
        if tool == "erase":
            # Stage 13's chips and keys line, whose tooltips are Stage 12's (12.04): checked
            # in their own tests (test_screen_stage13), the same row as the toolbar's.
            texts = old_words("annotate-toolbar-erase")
            for t in texts[texts.index("Paint"):texts.index(
                    "Drag to make the toolbar wider (its strip shows more) or narrower")]:
                d.setdefault(t, "Erase's row is Stage 13's one-line row (12.04), checked in its own tests")
        return d

    def test_every_tools_row_as_today(self):
        p = self.page
        for key, tool in (("1", "select"), ("2", "paint"), ("3", "stamp"), ("4", "move"), ("q", "erase"),
                          ("w", "path"), ("e", "link")):
            p.key(key)
            p.wait(f"hexplore.frame.tool === '{tool}'")
            p.settle()
            differs = self.differs(tool)
            if tool == "erase":
                # The top row and the corner as today; the row is Stage 13's (12.04).
                skip = {" ".join(k.split()) for k in differs}
                old = [w for w in old_words("annotate-toolbar-erase") if w not in skip]
                new = [w for w in new_words(p, ".hx-annotate-top") + new_words(p, ".hx-annotate-corner")
                       if w not in skip]
                self.assertEqual(new, old)
                # The row itself is the toolbar's: Stage 13's four chips on one line.
                self.assertEqual(p.eval("[...document.querySelectorAll('.hx-annotate-toolbar .hx-erase-chips > *')]"
                                        ".map(e => e.textContent)"), ["Paint", "Icons", "Routes", "& everything else"])
                continue
            as_today(p, f"annotate-toolbar-{tool}", ".hx-annotate-toolbar", differs=differs)
        # The tools' buttons pick the tool.
        p.click_element(".hx-annotate-toolbar .hx-annotate-tool[data-tool='move']")
        p.wait("hexplore.frame.tool === 'move'")
        self.assertEqual(p.eval("document.querySelector('.hx-annotate-tool.hx-selected').dataset.tool"), "move")

    def test_its_strips_are_the_toolbars(self):
        p = self.page
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")
        p.settle()
        # The same chips, drawn once: in Annotate's toolbar, with their inherited icons.
        drawn = p.eval("hexplore.swatches.drawn")
        self.assertTrue(p.eval("!!document.querySelector('.hx-annotate-toolbar .hx-chip[data-swatch] canvas')"))
        self.assertFalse(p.eval("!!document.querySelector('.hx-toolbar .hx-chip[data-swatch]')"))
        self.assertEqual(p.eval("hexplore.swatches.drawn"), drawn)
        # A chip opens the preview card in place of a tooltip.
        sel = ".hx-annotate-toolbar .hx-chip[data-swatch]"
        x, y, w, h = self.rect(sel)
        p.move(x + w / 2, y + h / 2, origin=(0, 0))
        p.wait("hexplore.card.shown() !== null", timeout=5)
        self.assertFalse(p.eval("!!document.querySelector('.hx-tip.hx-shown')"))
        p.move(5, 400, origin=(0, 0))
        # Back in Paint, the rows are the toolbar's again.
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")
        self.assertTrue(p.eval("!!document.querySelector('.hx-toolbar .hx-chip[data-swatch]')"))
        self.assertFalse(p.eval("document.querySelector('.hx-annotate-toolbar').classList.contains('hx-shown')"))

    def test_details_and_at_the_hex_center(self):
        p = self.page
        p.click_element(".hx-annotate-toolbar .hx-annotate-tool:not([data-tool])")   # Details
        p.wait("hexplore.settings.annotate_details === false")
        self.assertEqual(p.eval("document.querySelector('.hx-annotate-toolbar [role=checkbox]').getAttribute('aria-checked')"),
                         "false")
        p.click_element(".hx-annotate-toolbar .hx-annotate-tool:not([data-tool])")
        p.wait("hexplore.settings.annotate_details === true")
        p.key("3")
        p.wait("hexplore.frame.tool === 'stamp'")
        on = p.eval("hexplore.iconTool.center")
        p.click_element(".hx-annotate-toolbar .hx-annotate-only")
        p.wait(f"hexplore.iconTool.center === {json.dumps(not on)}")
        self.assertEqual(p.eval("hexplore.iconsSection.center.el.getAttribute('aria-checked')"),
                         json.dumps(not on))

    def test_folded_dragged_sized_and_remembered(self):
        p = self.page
        x, y, w, h = self.rect(".hx-annotate-toolbar")
        self.assertEqual((round(x), round(y) - round(self.rect(".hx-map")[1])), (12, 12))
        # Folded to one line: its title, and +.
        p.click_element(".hx-annotate-fold")
        p.wait("document.querySelector('.hx-annotate-toolbar').classList.contains('hx-annotate-folded')")
        self.assertEqual(new_words(p, ".hx-annotate-toolbar"),
                         ["Drag to move it", "ANNOTATE · SELECT", "+", "Unfold the toolbar"])
        p.wait("hexplore.link.waiting.size === 0")
        self.assertIs(self.on_engine(lambda e: e.settings.get("annotate_toolbar"))["collapsed"], True)
        p.click_element(".hx-annotate-fold")
        p.wait("!document.querySelector('.hx-annotate-toolbar').classList.contains('hx-annotate-folded')")
        # Wider by its corner: the strip shows more; never narrower than its top row.
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")
        p.settle()
        track = "document.querySelector('.hx-annotate-toolbar .hx-strip-track').clientWidth"
        before = p.eval(track)
        cx, cy, cw, ch = self.rect(".hx-annotate-corner")
        self.drag_page((cx + cw / 2, cy + ch / 2), (cx + cw / 2 + 160, cy + ch / 2))
        p.settle()
        self.assertGreater(p.eval(track), before + 100)
        cx, cy, cw, ch = self.rect(".hx-annotate-corner")
        self.drag_page((cx + cw / 2, cy + ch / 2), (5, cy + ch / 2))
        p.settle()
        least = p.eval("hexplore.annotateBar.minWidth()")
        self.assertAlmostEqual(self.rect(".hx-annotate-toolbar")[2], least, delta=2)
        # Dragged by its grip, kept inside the map, remembered (the old screen's key).
        gx, gy, gw, gh = self.rect(".hx-annotate-toolbar .hx-float-grip")
        self.drag_page((gx + gw / 2, gy + gh / 2), (gx + gw / 2 + 100, gy + gh / 2 + 60))
        p.wait("hexplore.link.waiting.size === 0")
        saved = self.on_engine(lambda e: e.settings.get("annotate_toolbar"))
        self.assertEqual((saved["x"], saved["y"], saved["collapsed"]), (112, 72, False))
        self.assertAlmostEqual(saved["width"], least, delta=2)
        # Reset Panel Layout puts it back at the map's top left, at its narrowest.
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")
        self.assertTrue(p.eval("hexplore.frame.menubar.invoke(['View', 'Reset Panel Layout'])"))
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("annotate_toolbar")), {"collapsed": False})



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1411PanelsTest(ScreenCase):
    """14.11: popping out, stashing and reordering panels, and View > Reset Panel Layout."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        engine.settings.set("screen_left_collapsed", False)

    rect = Step1410AnnotateToolbarTest.rect
    drag_page = Step1410AnnotateToolbarTest.drag_page
    restart = s12.Step1217RestartTest.restart

    def click(self, sel):
        """Click it, scrolled into view first (the left panel scrolls)."""
        self.page.eval(f"document.querySelector({json.dumps(sel)}).scrollIntoView({{block: 'nearest'}})")
        self.page.settle()
        self.page.click_element(sel)

    def popouts(self):
        self.page.wait("hexplore.link.waiting.size === 0")
        return self.on_engine(lambda e: e.settings.get("popouts"))

    def setting(self, key):
        self.page.wait("hexplore.link.waiting.size === 0")
        return self.on_engine(lambda e: e.settings.get(key))

    def order(self):
        return self.page.eval("[...document.querySelectorAll('.hx-side-left .hx-side-body > [data-section]:not(.hx-hidden)')]"
                              ".map(e => e.dataset.section)")

    def test_a_section_floats_over_the_map_and_comes_back(self):
        p = self.page
        before = self.order()
        self.click(".hx-section[data-section='View'] [data-tool='popout']")
        f = ".hx-popout[data-popout='section:View']"
        p.wait(f"!!document.querySelector(\"{f}.hx-shown\")")
        self.assertEqual(self.popouts(), {"section:View": {"kind": "float", "geometry": None}})
        self.assertNotIn("View", self.order())
        # Its own header goes; the pop-out's names it, as today's.
        self.assertEqual(new_words(p, f)[:5], ["VIEW", "Make it a separate window (it can go anywhere, another monitor too)",
                                               "Stash: hide it, with a button at the top of the left panel to bring it back",
                                               "Close", "Hex size"])
        # Dragged by its header, sized by its corner, both kept.
        hx, hy, hw, hh = self.rect(f"{f} .hx-float-head")
        self.drag_page((hx + 40, hy + hh / 2), (hx + 140, hy + hh / 2 + 50))
        cx, cy, cw, ch = self.rect(f"{f} .hx-float-corner")
        self.drag_page((cx + cw / 2, cy + ch / 2), (cx + cw / 2 + 60, cy + ch / 2 + 80))
        w0, h0 = self.rect(f)[2:]
        place = self.setting("floating")["popout:section:View"]
        self.assertEqual((place["w"], place["h"]), (round(w0), round(h0)))
        # Its x puts it back where it was.
        p.click_element(f"{f} [data-tool='close']")
        p.wait(f"!document.querySelector(\"{f}.hx-shown\")")
        self.assertEqual(self.order(), before)
        self.assertEqual(self.popouts(), {})
        self.assertTrue(p.eval("!document.querySelector(\".hx-section[data-section='View']\").classList.contains('hx-out')"))

    def test_a_section_as_a_separate_window(self):
        p = self.page
        self.click(".hx-section[data-section='Grid'] [data-tool='popout']")
        f = ".hx-popout[data-popout='section:Grid']"
        p.wait(f"!!document.querySelector(\"{f}.hx-shown\")")
        p.click_element(f"{f} [data-tool='popout-window']")
        pop = "hexplore.frame.popouts.get('section:Grid')"
        p.wait(f"!!({pop}.win && {pop}.win.document.querySelector(\"[data-section='Grid'] .hx-section-body\"))")
        self.assertFalse(p.eval(f"document.querySelector(\"{f}\").classList.contains('hx-shown')"))
        self.assertEqual(p.eval(f"{pop}.win.document.title"), "Grid")
        self.assertEqual(self.popouts()["section:Grid"]["kind"], "window")
        # Its controls are the panel's: a change there is a request as from the panel.
        self.assertIn("Shape", p.eval(f"{pop}.win.document.body.textContent"))
        # Its tooltips show in its own window.
        p.wait(f"[...{pop}.win.document.querySelectorAll(\"[data-section='Grid'] *\")]"
               ".some((e) => hexplore.frame.tips.textOf(e) && e.offsetParent !== null)")
        p.eval(f"hexplore.frame.tips.show([...{pop}.win.document.querySelectorAll(\"[data-section='Grid'] *\")]"
               ".find((e) => hexplore.frame.tips.textOf(e) && e.offsetParent !== null)); true")
        self.assertTrue(p.eval(f"!!{pop}.win.document.querySelector('.hx-tip.hx-shown')"))
        # Annotate hides it (its window closes), Paint brings it back.
        p.key("F2")
        p.wait(f"hexplore.modes.mode === 'annotate' && !{pop}.win")
        self.assertEqual(p.eval(f"{pop}.kind"), "window")
        p.key("F1")
        p.wait(f"!!{pop}.win")
        # Back as floating, then its own window's close button puts it back in the panel.
        p.eval(f"{pop}.setKind('float')")
        p.wait(f"!{pop}.win && !!document.querySelector(\"{f}.hx-shown\")")
        p.eval(f"{pop}.setKind('window')")
        p.wait(f"!!{pop}.win")
        p.eval(f"{pop}.win.close()")
        p.wait(f"{pop}.kind === null")
        self.assertIn("Grid", self.order())
        self.assertEqual(self.popouts(), {})

    def test_stashed_while_out_and_pop_outs_are_paints(self):
        p = self.page
        self.click(".hx-section[data-section='Icons'] [data-tool='popout']")
        f = ".hx-popout[data-popout='section:Icons']"
        p.wait(f"!!document.querySelector(\"{f}.hx-shown\")")
        p.key("F2")
        p.wait(f"hexplore.modes.mode === 'annotate' && !document.querySelector(\"{f}.hx-shown\")")
        p.key("F1")
        p.wait(f"!!document.querySelector(\"{f}.hx-shown\")")
        # Stashing it from its header: back in the panel, stashed there.
        p.click_element(f"{f} [data-tool='stash']")
        p.wait("hexplore.frame.stash.isStashed('section:Icons')")
        self.assertFalse(p.eval(f"document.querySelector(\"{f}\").classList.contains('hx-shown')"))
        self.assertEqual(self.popouts(), {})
        p.eval("hexplore.frame.stash.unstash('section:Icons')")
        p.wait("!hexplore.frame.stash.isStashed('section:Icons')")
        self.assertIn("Icons", self.order())

    def test_hex_details_pops_out_of_the_right_panel(self):
        p = self.page
        p.click_element(".hx-panel-head [data-tool='popout']")
        f = ".hx-popout[data-popout='details']"
        p.wait(f"!!document.querySelector(\"{f}.hx-shown\")")
        self.assertTrue(p.eval("document.querySelector('.hx-side-right').classList.contains('hx-hidden')"))
        # Tall: it reaches down to the map's bottom.
        mx, my, mw, mh = self.rect(".hx-map-host")
        x, y, w, h = self.rect(f)
        self.assertAlmostEqual(y + h, my + mh - 12, delta=2)
        self.assertGreaterEqual(w, 600)
        # Stashed, it stays out but hidden; brought back, it shows out again.
        p.click_element(f"{f} [data-tool='stash']")
        p.wait(f"hexplore.frame.stash.isStashed('details') && !document.querySelector(\"{f}.hx-shown\")")
        p.eval("hexplore.frame.stash.unstash('details')")
        p.wait(f"!!document.querySelector(\"{f}.hx-shown\")")
        # View > Right Panel means the panel: Hex details goes back into it.
        self.assertFalse(p.eval("hexplore.frame.rightShown()"))
        self.assertTrue(p.eval("hexplore.frame.menubar.invoke(['View', 'Right Panel'])"))
        p.wait("!hexplore.frame.detailsOut")
        self.assertFalse(p.eval("document.querySelector('.hx-side-right').classList.contains('hx-hidden')"))
        self.assertTrue(p.eval("!!document.querySelector('.hx-side-right .hx-details')"))

    def test_sections_dragged_up_or_down_and_folded_by_a_click(self):
        p = self.page
        order = self.order()
        above = order[order.index("Grid") - 1]   # the section above it: Grid goes before it
        p.click_element(".hx-section[data-section='Scales'] .hx-section-title")   # folded: both in view
        p.eval("document.querySelector(\".hx-section[data-section='Grid']\").scrollIntoView({block: 'nearest'})")
        p.settle()
        p.eval("hexplore.frame.setSetting('collapsed_sections', []); true")
        hx, hy, hw, hh = self.rect(".hx-section[data-section='Grid'] .hx-section-title")
        top = self.rect(f".hx-section[data-section='{above}'] .hx-section-head")
        self.drag_page((hx + 5, hy + hh / 2), (hx + 5, top[1] + 3))
        want = [t for t in order if t != "Grid"]
        want.insert(want.index(above), "Grid")
        p.wait(f"JSON.stringify([...document.querySelectorAll('.hx-side-left .hx-side-body > [data-section]:not(.hx-hidden)')]"
               f".map(e => e.dataset.section)) === {json.dumps(json.dumps(want, separators=(',', ':')))}")
        saved = self.setting("section_order")
        self.assertLess(saved.index("Grid"), saved.index(above))
        self.assertNotIn("Grid", self.setting("collapsed_sections") or [])   # a drag doesn't fold
        # A click without moving folds it.
        self.click(".hx-section[data-section='Grid'] .hx-section-title")
        p.wait("document.querySelector(\".hx-section[data-section='Grid'] .hx-section-body\").classList.contains('hx-hidden')")
        self.assertIn("Grid", self.setting("collapsed_sections"))

    def test_reset_panel_layout_puts_every_panel_back(self):
        p = self.page
        defaults = p.eval("hexplore.frame.layoutDefaults")
        self.click(".hx-section[data-section='View'] [data-tool='popout']")
        p.click_element(".hx-panel-head [data-tool='popout']")
        p.wait("!!document.querySelector(\".hx-popout[data-popout='details'].hx-shown\")")
        self.click(".hx-section[data-section='Scales'] .hx-section-title")   # folded
        self.click(".hx-section[data-section='Grid'] [data-tool='stash']")
        p.eval("hexplore.frame.setSetting('section_order', ['Icons', 'Tags', 'Layers']); "
               "hexplore.frame.orderSections(); true")
        self.assertTrue(p.eval("hexplore.frame.menubar.invoke(['View', 'Reset Panel Layout'])"))
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.setting("popouts"), {})
        self.assertEqual(self.setting("section_order"), defaults["sectionOrder"])
        self.assertEqual(self.setting("collapsed_sections"), [])
        stashed = self.setting("stashed")
        self.assertEqual(sorted(k for k in stashed if k.startswith("section:") and k != "section:Find"),
                         sorted(f"section:{t}" for t in defaults["stashedSections"] if t != "Find"))
        self.assertFalse(p.eval("hexplore.frame.detailsOut"))
        self.assertFalse(p.eval("!!document.querySelector('.hx-popout.hx-shown')"))
        shown = [t for t in defaults["sectionOrder"]
                 if p.eval(f"!!document.querySelector(\".hx-side-body > .hx-section[data-section='{t}']:not(.hx-hidden)\")")]
        self.assertEqual(self.order(), shown)
        self.assertEqual(p.eval("hexplore.frame.flashText"), "The panels are back in their default places.")

    def test_what_the_new_screen_remembers(self):
        p = self.page
        # The Level bar's place, the sections' order, folds and stashes, the right panel,
        # a pop-out, the mode and Annotate's toolbar.
        p.eval("hexplore.frame.setSetting('section_order', ['Icons', 'Layers', 'Scales', 'View', 'Grid', 'Tags']); "
               "hexplore.frame.orderSections(); true")
        self.click(".hx-section[data-section='Scales'] .hx-section-title")
        self.click(".hx-section[data-section='Tags'] [data-tool='stash']")
        self.click(".hx-section[data-section='View'] [data-tool='popout']")
        p.wait("!!document.querySelector(\".hx-popout[data-popout='section:View'].hx-shown\")")
        self.assertTrue(p.eval("hexplore.frame.menubar.invoke(['View', 'Right Panel'])"))   # folded
        p.settle()   # the floating panels placed again in the wider map
        lx, ly, lw, lh = self.rect(".hx-float[data-panel='levels'] .hx-float-grip")
        self.drag_page((lx + lw / 2, ly + lh / 2), (lx + lw / 2 - 200, ly + lh / 2 - 100))
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.click_element(".hx-annotate-fold")
        p.wait("hexplore.link.waiting.size === 0")
        levels = self.setting("floating")["levels"]
        p = self.restart()
        p.wait("hexplore.ready() && hexplore.modes.mode === 'annotate'")
        self.assertTrue(p.eval("document.querySelector('.hx-annotate-toolbar').classList.contains('hx-annotate-folded')"))
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")
        p.wait("!!document.querySelector(\".hx-popout[data-popout='section:View'].hx-shown\")")
        self.assertEqual(self.order()[:4], ["Icons", "Layers", "Scales", "Grid"])
        self.assertTrue(p.eval("document.querySelector(\".hx-section[data-section='Scales'] .hx-section-body\")"
                               ".classList.contains('hx-hidden')"))
        self.assertTrue(p.eval("hexplore.frame.stash.isStashed('section:Tags')"))
        self.assertTrue(p.eval("hexplore.frame.right.collapsed"))
        self.assertEqual(self.setting("floating")["levels"], levels)


if __name__ == "__main__":
    unittest.main()
