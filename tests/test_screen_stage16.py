"""Browser tests for Stage 16 (Microsoft Edge / Google Chrome headless), one class per step."""

import os
import unittest

from chrome import CHROME, NO_CHROME, ScreenCase

from hexmap.photos import PhotoFill
from hexmap.paths import THROUGH
from hexmap.sheets import SURFACE
from hexmap.visibility import HOVER_SECTIONS


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1602PlayerViewScreenTest(ScreenCase):
    """16.02: View > Player View Window, View > Lock Player View, following DM's view,
    no DM UI chrome, and the players' hover window per section."""

    def prepare(self, engine):
        doc = engine.doc
        pal = doc.palette("pal_terrain")
        sw = next(s for s in pal.swatches if "forest" in s.name.lower())
        doc.set_paint((2, 2), sw.fill, link=(pal.id, sw.id))
        doc.set_name([(2, 2)], "Oakwood")
        doc.set_notes([(2, 2)], "Shaded camp.")
        doc.place_icon([(2, 2)], doc.palette_icon("p_star"))
        doc.set_icon_hidden((2, 2), doc.cells[(2, 2)].icons[0].id, True)
        doc.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_road", name="King's Road")
        doc.add_link(((SURFACE, 0), (2, 2)), ((SURFACE, 0), (4, 2)))
        caves = doc.add_level("Caves", 1)
        doc.show_level(caves)
        doc.set_name([(2, 2)], "Deep Cavern")
        doc.show_level(SURFACE)
        doc.set_player_level(caves, True)
        self.caves = caves

    def _open_pv(self):
        pv = self.browser.new_page(self.door.player_url, (960, 620))
        pv.wait("hexplore.ready && hexplore.ready()")
        pv.settle()
        return pv

    def test_player_view_has_no_dm_chrome_follows_and_locks(self):
        dm = self.page
        pv = self._open_pv()
        try:
            # Menu items exist in View menu and Player View Window is checked.
            dm.wait("hexplore.playerViewOpen === true")
            view_items = dm.eval("hexplore.frame.menubar.read(['View'])")
            labels = [it[0] for it in view_items if isinstance(it, list)]
            self.assertIn("Player View Window", labels)
            self.assertIn("Lock Player View", labels)

            # Player View Window has no menubar, toolbar, panels or status bar.
            for sel in (".hx-menubar", ".hx-toolbar", ".hx-side-column", ".hx-status"):
                self.assertIsNone(pv.eval(f"document.querySelector({sel!r})"), sel)

            # Hidden placed icon on (2, 2) is omitted from player view (only the swatch terrain icon remains).
            self.assertEqual(len(pv.eval("hexplore.map.look('2,2').i")), 1)
            self.assertEqual(len(dm.eval("hexplore.map.look('2,2').i")), 2)

            # DM pans and zooms -> player view follows center & zoom.
            dm.eval("hexplore.map.panBy(80, -40)")
            dm.eval("hexplore.map.zoomBy(1.25)")
            dm.eval("hexplore.map.endGlide()")
            dm.settle()
            dm_zoom = dm.eval("hexplore.map.size")
            pv.wait(f"Math.abs(hexplore.map.size - {dm_zoom}) < 0.5")
            pv.settle()
            dm_center = dm.eval("[(hexplore.map.cssW/2 - hexplore.map.ox)/hexplore.map.size,"
                                " (hexplore.map.cssH/2 - hexplore.map.oy)/hexplore.map.size]")
            pv_center = pv.eval("[(hexplore.map.cssW/2 - hexplore.map.ox)/hexplore.map.size,"
                                " (hexplore.map.cssH/2 - hexplore.map.oy)/hexplore.map.size]")
            self.assertAlmostEqual(dm_center[0], pv_center[0], places=1)
            self.assertAlmostEqual(dm_center[1], pv_center[1], places=1)

            # DM switches to Caves -> player view switches to Caves too.
            dm.eval(f"hexplore.ask('level.show', {{level: {self.caves!r}}})")
            pv.wait(f"hexplore.map.sheet && hexplore.map.sheet[0] === {self.caves!r}")
            pv.settle()

            # Lock Player View -> DM goes back to Surface and zooms, player view stays on Caves.
            dm.eval("hexplore.frame.menubar.invoke(['View', 'Lock Player View'])")
            dm.wait("hexplore.playerViewLocked === true")
            dm.eval("hexplore.ask('level.show', {level: 'surface'})")
            dm.wait("hexplore.map.sheet && hexplore.map.sheet[0] === 'surface'")
            dm.eval("hexplore.map.zoomBy(1.2)")
            dm.eval("hexplore.map.endGlide()")
            dm.settle()
            self.assertEqual(pv.eval("hexplore.map.sheet[0]"), self.caves)

            # Unlock -> player view catches up to Surface and DM's zoom.
            dm.eval("hexplore.frame.menubar.invoke(['View', 'Lock Player View'])")
            dm.wait("hexplore.playerViewLocked === false")
            pv.wait("hexplore.map.sheet && hexplore.map.sheet[0] === 'surface'")
            pv.settle()
            dm_zoom2 = dm.eval("hexplore.map.size")
            pv.wait(f"Math.abs(hexplore.map.size - {dm_zoom2}) < 0.5")

            # Check themes in dark and light + hover window per section.
            self._check_hover_sections(pv)
        finally:
            pv.close()

    def _check_hover_sections(self, pv):
        # Move pointer over hex (2, 2) in player view.
        xy = pv.eval("hexplore.map.centerOf(2, 2)")
        pv.move(xy[0], xy[1])
        pv.wait("hexplore.hover.floater.visible === true")
        self.assertEqual(pv.eval("document.querySelector('.hx-hover-title').textContent"), "Oakwood")
        self.assertIsNone(pv.eval("document.querySelector('.hx-hover-body')"))
        self.assertEqual(pv.eval("document.querySelectorAll('.hx-hover-fold').length"), 0)

        # Untick name -> nothing appears.
        self.on_engine(lambda e: e.doc.set_player_hover("name", False))
        pv.wait("hexplore.hover.floater.visible === false")

        # Enable all sections -> all 5 folds + title + body show cleanly.
        self.on_engine(lambda e: [e.doc.set_player_hover(s, True) for s in HOVER_SECTIONS])
        pv.wait("hexplore.hover.floater.visible === true && "
                "document.querySelectorAll('.hx-hover-fold').length === 5")
        pv.settle()
        folds = pv.eval("[...document.querySelectorAll('.hx-hover-fold > span:last-child')].map(e => e.textContent)")
        self.assertEqual(folds, ["Terrain", "Routes", "Portals", "Tags", "Fields"])
        self.assertEqual(pv.eval("document.querySelector('.hx-hover-body').textContent"), "Shaded camp.")

        # Save dark & light screenshots for visual inspection if requested via env or scratch.
        shot_dir = os.environ.get("HEXPLORE_SHOTS")
        if shot_dir:
            os.makedirs(shot_dir, exist_ok=True)
            with open(os.path.join(shot_dir, "1602-pv-dark.png"), "wb") as f:
                f.write(pv.screenshot())
            self.page.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
            pv.wait("document.documentElement.style.colorScheme === 'light'")
            pv.settle()
            with open(os.path.join(shot_dir, "1602-pv-light.png"), "wb") as f:
                f.write(pv.screenshot())
            self.page.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
            pv.wait("document.documentElement.style.colorScheme === 'dark'")

        # Check player view page had no console errors.
        self.assertEqual(pv.errors, [])


if __name__ == "__main__":
    unittest.main()
