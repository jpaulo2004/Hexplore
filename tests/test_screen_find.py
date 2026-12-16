"""Find in the new screen (Stage 14b, built by Gemini; 14.01 made this file): tests in
Google Chrome, skipped where Chrome isn't installed. Gemini adds its tests here.

The word tests (`as_today`, docs/planning/legacy-inventory/) are skipped until find.js
says it is built (`export const BUILT = true`)."""

import os
import re
import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, inventory_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "hexmap", "screen", "find.js"), encoding="utf-8") as _f:
    BUILT = bool(re.search(r"^export const BUILT = true", _f.read(), re.M))
NOT_BUILT = "Find isn't built yet (Stage 14b)"


@unittest.skipIf(CHROME is None, NO_CHROME)
class FindHookupsTest(ScreenCase):
    """14.01: the hook-ups find.js is given (docs/planning/stage-14-gemini.md)."""

    def test_the_hook_ups(self):
        p = self.page
        self.assertEqual(p.eval("hexplore.pieces.find.built"), BUILT)
        edit = [i[0] for i in p.eval("hexplore.frame.menubar.read(['Edit'])") if i != "-"]
        self.assertEqual("Find..." in edit, BUILT)   # only what works shows
        self.assertEqual(p.eval("!!document.querySelector('[data-section=\"Find\"]')"), BUILT)
        self.assertEqual(p.eval("!!hexplore.pieces.find.piece"), BUILT)
        # The Find bar: a floating panel over the map, hidden until shown (14.09, tests).
        self.assertFalse(p.eval("hexplore.pieces.find.bar.visible"))
        p.eval("hexplore.pieces.find.showBar(true)")
        self.assertEqual(p.eval("hexplore.pieces.find.bar.visible"), BUILT)
        p.eval("hexplore.pieces.find.showBar(false)")
        self.assertFalse(p.eval("hexplore.pieces.find.bar.visible"))


LIST_TIPS = {
    "The hexes found: click one to go to it":
        "the results' tooltip (today's, find_panel.py; not read by the inventory)",
    "Find hexes with any of the tags picked (click to pick several)":
        "the tag list's tooltip (the same)",
}


@unittest.skipIf(CHROME is None, NO_CHROME)
@unittest.skipUnless(BUILT, NOT_BUILT)
class FindWordsTest(ScreenCase):
    """The word tests: the Find section and the Find bar say what today's say."""

    def prepare(self, engine):
        inventory_map(engine.doc)

    def test_the_find_section_as_today(self):
        p = self.page
        p.eval("(() => { hexplore.frame.showLeft(true); hexplore.frame.stash.unstash('section:Find'); return true; })()")
        p.settle()
        as_today(p, "section-find", "[data-section='Find']", differs=LIST_TIPS)
        tip = "hexplore.frame.tips.textOf(document.querySelector('.hx-find-{}-list'))"
        self.assertEqual([p.eval(tip.format(n)) for n in ("results", "tags")], list(LIST_TIPS))

    def test_the_find_bar_as_today(self):
        p = self.page
        p.eval("hexplore.pieces.find.showBar(true)")
        p.settle()
        as_today(p, "find-bar", ".hx-float[data-panel='find']")


class FindCase(ScreenCase):
    """A small map with two named hexes ("Iron..."), two cities and a tag of its own."""

    size = (1280, 760)
    pointy = True

    def prepare(self, engine):
        from hexmap.model import SCOPE_MAP, GridSpec
        d = engine.doc
        d.new_map(GridSpec("Rectangle", self.pointy, 8, 6))
        hs = list(d.view_order)
        ruins = d.create_tag("ruins", None, SCOPE_MAP, "#aa66cc")
        d.set_paint(hs[0], "#9cc35b")
        d.set_paint(hs[5], "#4f7fb8")
        d.set_name([hs[0]], "Ironhold")
        d.set_notes([hs[0]], "Old gatehouse")
        d.assign_tag([hs[0]], "t_city")
        d.set_name([hs[1]], "Ironside")
        d.assign_tag([hs[1]], ruins)
        d.assign_tag([hs[2]], "t_city")  # unnamed placeholder hex
        self.hs = hs
        self.ruins = ruins

    def open_section(self):
        p = self.page
        p.eval("(() => { hexplore.frame.showLeft(true); hexplore.frame.stash.unstash('section:Find'); return true; })()")
        p.settle()


@unittest.skipIf(CHROME is None, NO_CHROME)
class FindBehaviorTest(FindCase):
    """End-to-end behavior of the Find section, Find bar, and map overlays."""

    MARK_AT = """((q, r) => { const m = hexplore.map, [cx, cy] = m.centerOf(q, r);
      const a = (m.pointy ? -90 : -60) * Math.PI / 180, b = a + Math.PI / 3, k = m.size * 0.8;
      const x = cx + k * (Math.cos(a) + Math.cos(b)) / 2, y = cy + k * (Math.sin(a) + Math.sin(b)) / 2;
      const c = m.marksCanvas.getContext('2d');
      return [...c.getImageData(Math.round(x * m.dpr), Math.round(y * m.dpr), 1, 1).data]; })"""

    def test_typing_enter_tags_dim_highlight_clear_and_click_result(self):
        p = self.page
        self.open_section()

        other = self.hs[5]
        before_other = self.hex_pixels([other])[other]

        # Focus input via Ctrl+F: typing searches after debounce.
        p.key("Ctrl+f")
        p.wait("document.activeElement === document.querySelector('.hx-find-section .hx-find-input')")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-find-section .hx-find-input');
            inp.value = 'Iron';
            inp.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-find-count').textContent === '2 matches'")
        p.settle()

        # Shared state: Find bar input and count also show the search.
        self.assertEqual(p.eval("document.querySelector('.hx-find-bar .hx-find-bar-input').value"), "Iron")
        self.assertEqual(p.eval("document.querySelector('.hx-find-bar .hx-find-bar-count').textContent"), "2 matches")

        # Dim others is on by default, so non-matching hex is dimmed.
        dimmed_other = self.hex_pixels([other])[other]
        self.assertNotEqual(before_other, dimmed_other)

        # Toggle Dim others off restores non-matching hex.
        p.click_element(".hx-find-section .hx-find-row button.hx-check:nth-of-type(1)")
        p.settle()
        self.assertEqual(self.hex_pixels([other])[other], before_other)

        # Toggle Highlight on draws pink outline on marksCanvas.
        h0 = list(self.hs[0])
        p.click_element(".hx-find-section .hx-find-row button.hx-check:nth-of-type(2)")
        p.settle()
        ring = p.eval(f"{self.MARK_AT}({h0[0]}, {h0[1]})")
        self.assertGreater(ring[3], 200)
        self.assertGreater(ring[0], 200)
        self.assertLess(ring[1], 160)

        # Enter runs search immediately (no wait for debounce).
        p.eval("""(() => {
            const inp = document.querySelector('.hx-find-section .hx-find-input');
            inp.focus();
            inp.value = 'gatehouse';
            inp.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.key("Return")
        p.wait("document.querySelector('.hx-find-count').textContent === '1 match'")

        # Clicking Clear resets text, results, count, and map overlays.
        p.click_element(".hx-find-section .hx-find-clear")
        p.settle()
        self.assertEqual(p.eval("document.querySelector('.hx-find-count').textContent"), "")
        self.assertEqual(p.eval("hexplore.map.find.hexes"), [])
        self.assertEqual(p.eval(f"{self.MARK_AT}({h0[0]}, {h0[1]})")[3], 0)

        # Picking a tag in the tag list includes placeholder hexes (shown muted).
        p.click_element(".hx-find-tags-list [data-tag='t_city']")
        p.wait("document.querySelector('.hx-find-count').textContent === '2 matches'")
        p.settle()
        items = p.eval("""[...document.querySelectorAll('.hx-find-results-list .hx-find-item')]
            .map(e => ({ text: e.textContent, muted: e.classList.contains('hx-muted') }))""")
        self.assertEqual(len(items), 2)
        self.assertFalse(items[0]["muted"])
        self.assertTrue(items[1]["muted"])
        self.assertIn(f"({self.hs[2][0]},{self.hs[2][1]})", items[1]["text"])

        # Clicking a result selects and centers the map on that hex.
        p.click_element(".hx-find-results-list .hx-find-item:nth-child(2)")
        p.wait("hexplore.select.sel.hexes.size === 1")
        h2 = self.hs[2]
        self.assertEqual(p.eval("[...hexplore.select.sel.hexes.keys()]"), [f"{h2[0]},{h2[1]}"])
        cx, cy = p.eval(f"hexplore.map.centerOf({h2[0]}, {h2[1]})")
        w, ht = p.eval("[hexplore.map.cssW, hexplore.map.cssH]")
        self.assertAlmostEqual(cx, w / 2, delta=2)
        self.assertAlmostEqual(cy, ht / 2, delta=2)

    def test_edit_menu_find_and_ctrl_f_open_stashed_collapsed_section(self):
        p = self.page
        p.eval("(() => { hexplore.frame.showLeft(false); hexplore.frame.stash.stash('section:Find', true); return true; })()")
        p.settle()
        p.click_element(".hx-menubar-item:nth-child(2)")  # Edit
        p.wait("hexplore.frame.menubar.isOpen()")
        p.eval("""(() => {
            const items = [...document.querySelectorAll('.hx-menu .hx-menu-item')];
            const el = items.find(e => e.textContent.includes('Find...'));
            el.dispatchEvent(new MouseEvent('pointerup', { button: 0, bubbles: true }));
            return true;
        })()""")
        p.wait("!hexplore.frame.stash.isStashed('section:Find')")
        self.assertFalse(p.eval("hexplore.frame.left.collapsed"))
        self.assertEqual(p.eval("document.activeElement === document.querySelector('.hx-find-section .hx-find-input')"), True)

        # Fold section, then Ctrl+F unfolds and focuses it.
        p.click_element("[data-section='Find'] .hx-section-head")
        p.settle()
        p.eval("document.activeElement.blur(); true")
        p.key("Ctrl+f")
        p.wait("document.activeElement === document.querySelector('.hx-find-section .hx-find-input')")

    def test_find_bar_tags_menu_prev_and_next(self):
        p = self.page
        p.eval("hexplore.pieces.find.showBar(true)")
        p.settle()
        self.assertEqual(p.eval("document.querySelector('.hx-find-bar-count').textContent"),
                         "Type to search, or pick tags.")
        self.assertTrue(p.eval("document.querySelectorAll('.hx-find-bar-nav button')[0].disabled"))
        self.assertTrue(p.eval("document.querySelectorAll('.hx-find-bar-nav button')[1].disabled"))

        # Open Tags menu and pick t_city.
        p.click_element(".hx-find-tags-btn")
        p.wait("hexplore.frame.menubar.isOpen()")
        p.eval("""(() => {
            const items = [...document.querySelectorAll('.hx-menu .hx-menu-item')];
            const el = items.find(e => e.querySelector('.hx-menu-label').textContent === 'settlement > city');
            el.dispatchEvent(new MouseEvent('pointerup', { button: 0, bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-find-bar-count').textContent === '2 matches'")
        self.assertEqual(p.eval("document.querySelector('.hx-find-tags-btn').textContent.trim()"), "Tags (1)")
        self.assertFalse(p.eval("document.querySelectorAll('.hx-find-bar-nav button')[0].disabled"))
        self.assertFalse(p.eval("document.querySelectorAll('.hx-find-bar-nav button')[1].disabled"))

        # Next selects first match, Next again selects second, Prev goes back to first.
        p.click_element(".hx-find-bar-nav button:nth-of-type(2)")  # Next
        p.wait(f"hexplore.select.sel.hexes.has('{self.hs[0][0]},{self.hs[0][1]}')")
        p.click_element(".hx-find-bar-nav button:nth-of-type(2)")  # Next
        p.wait(f"hexplore.select.sel.hexes.has('{self.hs[2][0]},{self.hs[2][1]}')")
        p.click_element(".hx-find-bar-nav button:nth-of-type(1)")  # Prev
        p.wait(f"hexplore.select.sel.hexes.has('{self.hs[0][0]},{self.hs[0][1]}')")

        # Enter in the Find bar input steps to the next match; Escape returns focus from input.
        p.eval("document.querySelector('.hx-find-bar-input').focus(); true")
        p.key("Return")
        p.wait(f"hexplore.select.sel.hexes.has('{self.hs[2][0]},{self.hs[2][1]}')")
        p.key("Escape")
        p.wait("document.activeElement !== document.querySelector('.hx-find-bar-input')")

        # Light theme renders without errors.
        p.eval("hexplore.frame.setSetting('theme', hexplore.themes.find(t => t.light).id); true")
        p.settle()

    def test_hover_while_space_is_held_does_not_change_find(self):
        p = self.page
        self.open_section()
        p.click_element(".hx-find-tags-list [data-tag='t_city']")
        p.wait("document.querySelector('.hx-find-count').textContent === '2 matches'")
        p.click_element(".hx-find-section .hx-find-row button.hx-check:nth-of-type(2)")  # Highlight on
        p.settle()

        before_find = p.eval("hexplore.map.find")
        regions = p.eval("hexplore.map.stats.regions")
        p.hold("space")
        try:
            p.wait("hexplore.map.frozen")
            for h in (self.hs[0], self.hs[5], self.hs[2]):
                x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
                p.move(x, y)
                p.settle()
            self.assertEqual(p.eval("hexplore.map.find"), before_find)
            self.assertEqual(p.eval("hexplore.map.stats.regions"), regions)
            self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))
        finally:
            p.release("space")
        p.wait("!hexplore.map.frozen")


@unittest.skipIf(CHROME is None, NO_CHROME)
class FindCheckedTest(FindCase):
    """The Stage 14b check: the Find bar from mode to mode, Find popped out, the
    coordinate style, and a map that changes under a search."""

    size = (1366, 768)

    IN_BAR = "document.activeElement === document.querySelector('.hx-find-bar-input')"
    IN_SECTION = "document.activeElement === document.querySelector('.hx-find-section .hx-find-input')"
    BAR = "hexplore.pieces.find.bar.visible"

    def mode(self, name):
        p = self.page
        p.eval(f"(hexplore.commands.run('mode.{name}'), true)")
        p.wait(f"hexplore.modes.mode === '{name}'")
        p.settle()

    def search(self, text, count):
        p = self.page
        p.eval("""((text) => {
            const inp = document.querySelector('.hx-find-section .hx-find-input');
            inp.value = text;
            inp.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })""" + f"({text!r})")
        p.wait(f"document.querySelector('.hx-find-count').textContent === '{count}'")
        p.settle()

    def test_ctrl_f_in_each_mode_and_the_bar_stays_open(self):
        p = self.page
        self.mode("annotate")
        self.assertFalse(p.eval(self.BAR))
        p.key("Ctrl+f")
        p.wait(self.IN_BAR)
        self.assertTrue(p.eval(self.BAR))
        p.key("Escape")   # back to the map
        self.mode("showcase")
        self.assertTrue(p.eval(self.BAR))
        self.mode("annotate")
        self.assertTrue(p.eval(self.BAR))
        self.mode("paint")
        self.assertFalse(p.eval(self.BAR))   # Paint has the Find section
        self.mode("showcase")
        self.assertTrue(p.eval(self.BAR))
        p.click_element(".hx-float[data-panel='find'] [data-tool=close]")
        p.wait(f"!{self.BAR}")
        self.mode("annotate")
        self.assertFalse(p.eval(self.BAR))
        # In Paint, Ctrl+F opens the Find section.
        self.mode("paint")
        self.assertTrue(p.eval("hexplore.frame.stash.isStashed('section:Find')"))
        p.key("Ctrl+f")
        p.wait(self.IN_SECTION)
        self.assertFalse(p.eval("hexplore.frame.stash.isStashed('section:Find')"))
        self.assertFalse(p.eval(self.BAR))

    def test_ctrl_f_brings_a_stashed_bar_back(self):
        p = self.page
        self.mode("annotate")
        p.key("Ctrl+f")
        p.wait(self.IN_BAR)
        p.click_element(".hx-float[data-panel='find'] [data-tool=stash]")
        p.wait(f"!{self.BAR}")
        p.key("Ctrl+f")
        p.wait(f"{self.BAR} && {self.IN_BAR}")
        self.assertFalse(p.eval("hexplore.frame.stash.isStashed('find')"))

    def test_a_search_made_in_paint_opens_the_bar_in_annotate(self):
        p = self.page
        self.open_section()
        self.search("Iron", "2 matches")
        self.mode("annotate")
        self.assertTrue(p.eval(self.BAR))
        self.assertEqual(p.eval("document.querySelector('.hx-find-bar-input').value"), "Iron")

    def test_hex_details_stand_below_the_bar(self):
        p = self.page
        top = "document.querySelector('.hx-annotate-details').getBoundingClientRect().top"
        bottom = "document.querySelector(\".hx-float[data-panel='find']\").getBoundingClientRect().bottom"
        self.mode("annotate")
        alone = p.eval(top)
        p.key("Ctrl+f")
        p.wait(self.IN_BAR)
        p.wait(f"Math.abs({top} - {bottom} - 8) < 1.5")
        was = p.eval(bottom)
        self.search("Iron", "2 matches")   # its results make it taller
        p.wait(f"{bottom} > {was} + 20 && Math.abs({top} - {bottom} - 8) < 1.5")
        p.click_element(".hx-float[data-panel='find'] [data-tool=close]")
        p.wait(f"{top} === {alone}")

    def test_ctrl_f_with_the_section_popped_out(self):
        p = self.page
        self.open_section()
        p.click_element("[data-section='Find'] [data-tool=popout]")
        p.wait("hexplore.frame.popouts.get('section:Find').kind === 'float'")
        p.eval("(hexplore.frame.showLeft(false), document.activeElement.blur(), true)")
        p.settle()
        p.key("Ctrl+f")
        p.wait(self.IN_SECTION)
        self.assertTrue(p.eval("hexplore.frame.left.collapsed"))   # the left panel stays folded
        self.assertEqual(p.eval("hexplore.frame.popouts.get('section:Find').kind"), "float")
        self.assertTrue(p.eval("!!document.querySelector('.hx-popout .hx-find-section')"))

    def test_the_coordinate_style_rewrites_the_results_without_a_search(self):
        p = self.page
        self.open_section()
        self.search("Iron", "2 matches")
        p.click_element(".hx-find-results-list .hx-find-item:nth-child(2)")
        p.settle()
        p.eval("""(() => { window.__asked = []; const was = hexplore.link.request.bind(hexplore.link);
            hexplore.link.request = (op, args) => { __asked.push(op); return was(op, args); };
            window.__rows = [...document.querySelectorAll('.hx-find-item[data-index]')]; return true; })()""")
        q, r = self.hs[1]
        texts = "[...document.querySelectorAll('.hx-find-item[data-index=\"1\"]')].map(e => e.textContent)"
        p.eval("(hexplore.map.setCoordMode('Cube'), true)")
        self.assertEqual(p.eval(texts), [f"Ironside   ({q},{r},{-q - r})"] * 2)
        p.eval("(hexplore.map.panBy(5, 5), true)")
        p.settle()
        self.assertNotIn("find.search", p.eval("__asked"))
        self.assertTrue(p.eval("__rows.every(e => e.isConnected)"))   # the same rows
        self.assertEqual(p.eval("document.querySelectorAll('.hx-find-results-list .hx-selected').length"), 1)

    def test_the_search_follows_the_map_once_it_stops_changing(self):
        p = self.page
        self.open_section()
        self.search("Iron", "2 matches")
        p.eval("""(() => { window.__asked = 0; const was = hexplore.link.request.bind(hexplore.link);
            hexplore.link.request = (op, args) => { if (op === 'find.search') __asked += 1; return was(op, args); };
            return true; })()""")
        for i in (10, 11, 12):   # three changes close together: one search
            self.on_engine(lambda e, i=i: e.doc.set_name([self.hs[i]], f"Iron {i}"))
        p.wait("document.querySelector('.hx-find-count').textContent === '5 matches'")
        p.settle()
        self.assertEqual(p.eval("__asked"), 1)
        # The match gone to is kept when the same hexes are found again.
        p.click_element(".hx-find-results-list .hx-find-item:nth-child(2)")
        self.on_engine(lambda e: e.doc.set_name([self.hs[20]], "Elsewhere"))
        p.wait("__asked === 2")
        p.settle()
        self.assertEqual(p.eval("document.querySelector('.hx-find-results-list .hx-selected').dataset.index"), "1")

    def test_another_map_clears_the_search(self):
        p = self.page
        self.open_section()
        self.search("Iron", "2 matches")
        self.on_engine(lambda e: e.doc.mark_saved())   # nothing to ask about
        p.wait("!hexplore.mapInfo.dirty")
        p.eval("hexplore.newMap().then(() => true)")
        p.settle()
        self.assertEqual(p.eval("document.querySelector('.hx-find-section .hx-find-input').value"), "")
        self.assertEqual(p.eval("document.querySelector('.hx-find-count').textContent"), "")
        self.assertEqual(p.eval("hexplore.map.find.hexes"), [])


@unittest.skipIf(CHROME is None, NO_CHROME)
class FindFlatTopTest(ScreenCase):
    """Find on a flat-top map, including Offset coordinates and >1000 count."""

    size = (1280, 760)

    def prepare(self, engine):
        from hexmap.model import GridSpec
        d = engine.doc
        d.new_map(GridSpec("Rectangle", False, 35, 30))  # 1,050 hexes, flat-top
        hs = list(d.view_order)
        d.assign_tag(hs, "t_city")
        d.set_name([hs[12]], "Flatspire")
        self.hs = hs

    def test_flat_top_over_1000_and_offset_coords(self):
        p = self.page
        p.eval("(() => { hexplore.frame.showLeft(true); hexplore.frame.stash.unstash('section:Find'); return true; })()")
        p.eval("hexplore.map.setCoordMode('Offset'); true")
        p.settle()
        p.click_element(".hx-find-tags-list [data-tag='t_city']")
        p.wait("document.querySelector('.hx-find-count').textContent === '1050 matches (showing the first 1000)'")
        self.assertEqual(p.eval("document.querySelectorAll('.hx-find-results-list .hx-find-item').length"), 1000)
        self.assertEqual(p.eval("hexplore.map.find.hexes.length"), 1050)
        # Flat-top offset coordinates for hs[12] match map.labelText.
        h12 = self.hs[12]
        expected_coords = p.eval(f"hexplore.map.labelText({h12[0]}, {h12[1]})")
        row_text = p.eval("document.querySelectorAll('.hx-find-results-list .hx-find-item')[12].textContent")
        self.assertEqual(row_text, f"Flatspire   ({expected_coords})")


if __name__ == "__main__":
    unittest.main()
