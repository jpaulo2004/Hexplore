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


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1603PlayersViewScreenTest(ScreenCase):
    """16.03: Edit > Players' View... ToolWindow, hiding whole kinds / hover sections /
    Levels & Scales / players list, and hiding individual icons, routes & portals."""

    size = (1280, 820)
    right_panel = True

    def prepare(self, engine):
        doc = engine.doc
        pal = doc.palette("pal_terrain")
        sw = next(s for s in pal.swatches if "water" in s.name.lower() or "grass" in s.name.lower())
        doc.set_paint((2, 2), sw.fill, link=(pal.id, sw.id))
        doc.set_name([(2, 2)], "Riverford")
        doc.set_notes([(2, 2)], "Crossing.")
        doc.place_icon([(2, 2)], doc.palette_icon("p_star"))
        doc.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_road", name="North Road")
        doc.add_link(((SURFACE, 0), (2, 2)), ((SURFACE, 0), (4, 2)))
        caves = doc.add_level("Caves", 1)
        doc.add_scale("Local", 3)
        doc.show_level(SURFACE)
        self.caves = caves

    def _open_pv(self):
        pv = self.browser.new_page(self.door.player_url, (900, 560))
        pv.wait("hexplore.ready && hexplore.ready()")
        pv.settle()
        return pv

    def test_players_view_window_and_one_at_a_time_hiding(self):
        p = self.page
        pv = self._open_pv()
        try:
            # Open Edit > Players' View...
            p.eval("hexplore.frame.menubar.invoke(['Edit', \"Players' View...\"])")
            p.wait("!!document.querySelector('.hx-pv-window')")
            p.settle()

            # Check all 4 parts exist.
            for part in ("hide", "hover", "sheets", "players"):
                self.assertIsNotNone(
                    p.eval(f"document.querySelector('.hx-pv-section[data-part=\"{part}\"]')"), part)

            # Hide from players: toggle Routes and Icons -> player view updates immediately.
            p.click_element(".hx-pv-section[data-part='hide'] [data-kind='routes']")
            pv.wait("hexplore.routes.data && hexplore.routes.data.units.length === 0")
            p.click_element(".hx-pv-section[data-part='hide'] [data-kind='routes']")
            pv.wait("hexplore.routes.data && hexplore.routes.data.units.length > 0")

            # Hover window: tick Terrain, hover (2, 2) on pv, then untick Name.
            p.click_element(".hx-pv-section[data-part='hover'] [data-section='terrain']")
            p.wait("document.querySelector(\".hx-pv-section[data-part='hover'] [data-section='terrain']\").getAttribute('aria-checked') === 'true'")
            xy = pv.eval("hexplore.map.centerOf(2, 2)")
            pv.move(xy[0], xy[1])
            pv.wait("hexplore.hover.floater.visible === true && document.querySelectorAll('.hx-hover-fold').length === 1")

            # Levels and Scales: last open Level & Scale are disabled; opening Caves enables closing Surface.
            self.assertTrue(p.eval("document.querySelector(\".hx-pv-window [data-level='surface']\").disabled"))
            self.assertTrue(p.eval("document.querySelector(\".hx-pv-window [data-scale='0']\").disabled"))
            p.click_element(f".hx-pv-window [data-level={self.caves!r}]")
            p.wait("document.querySelector(\".hx-pv-window [data-level='surface']\").disabled === false")

            # Players list: Add..., Rename..., Remove...
            p.click_element(".hx-pv-section[data-part='players'] button:nth-of-type(1)")
            p.wait("!!document.querySelector('.hx-dialog input')")
            p.eval("(() => { const i = document.querySelector('.hx-dialog input'); i.value = 'Alice'; i.dispatchEvent(new Event('input', {bubbles:true})); })()")
            p.click_element(".hx-dialog .hx-main")
            p.wait("!!document.querySelector(\".hx-pv-row[data-name='Alice']\")")

            p.click_element(".hx-pv-row[data-name='Alice']")
            p.click_element(".hx-pv-section[data-part='players'] button:nth-of-type(2)")
            p.wait("!!document.querySelector('.hx-dialog input')")
            p.eval("(() => { const i = document.querySelector('.hx-dialog input'); i.value = 'Alicia'; i.dispatchEvent(new Event('input', {bubbles:true})); })()")
            p.click_element(".hx-dialog .hx-main")
            p.wait("!!document.querySelector(\".hx-pv-row[data-name='Alicia']\")")

            p.click_element(".hx-pv-row[data-name='Alicia']")
            p.click_element(".hx-pv-section[data-part='players'] button:nth-of-type(3)")
            p.wait("!!document.querySelector('.hx-dialog')")
            p.click_element(".hx-dialog .hx-main")
            p.wait("!document.querySelector(\".hx-pv-row[data-name='Alicia']\")")

            # Close Players' View window so it doesn't sit over hex (2, 2), then test
            # one-at-a-time hiding, and re-open it beside the faded ghost items for shots.
            p.eval("hexplore.windows.close('player-view'); true")
            p.wait("!document.querySelector('.hx-pv-window')")

            # 1) Hide icon on (2, 2) via Hex details' Icons list right-click menu.
            before_i = pv.eval("(hexplore.map.look('2,2').i || []).length")
            p.click(*p.eval("hexplore.map.centerOf(2, 2)"))
            p.wait("document.querySelectorAll('.hx-icon-list [data-i]').length >= 1")
            r = p.eval("(() => { const e = document.querySelector('.hx-icon-list [data-i=\"0\"]'); e.scrollIntoView({block:'center'}); const b = e.getBoundingClientRect(); return [b.left + b.width/2, b.top + b.height/2]; })()")
            p.page_click(r[0], r[1], button="right")
            p.wait("!!document.querySelector('.hx-menu')")
            p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].find(e => e.textContent.includes('Hidden from players')).dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }))")
            p.wait("document.querySelector('.hx-icon-list [data-i=\"0\"]').classList.contains('hx-ghost-row')")
            pv.wait(f"(hexplore.map.look('2,2').i || []).length === {before_i - 1}")

            # 2) Hide portal on (2, 2) via Hex details' Portals list right-click menu.
            r2 = p.eval("(() => { const e = document.querySelector('.hx-portal-list [data-i=\"0\"]'); e.scrollIntoView({block:'center'}); const b = e.getBoundingClientRect(); return [b.left + b.width/2, b.top + b.height/2]; })()")
            p.page_click(r2[0], r2[1], button="right")
            p.wait("!!document.querySelector('.hx-menu')")
            p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].find(e => e.textContent.includes('Hidden from players')).dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }))")
            p.wait("document.querySelector('.hx-portal-list [data-i=\"0\"]').classList.contains('hx-ghost-row')")
            pv.wait("!hexplore.map.look('2,2').m")

            # 3) Hide route (2,2)-(3,2) via Route Tool right-click menu.
            p.eval("[...document.querySelectorAll('.hx-toolbar button')].find(b => b.textContent.trim() === 'Routes').click(); true")
            p.wait("hexplore.frame.tool === 'path'")
            xy1 = p.eval("hexplore.map.centerOf(2, 2)")
            xy2 = p.eval("hexplore.map.centerOf(3, 2)")
            p.click((xy1[0] + xy2[0]) / 2, (xy1[1] + xy2[1]) / 2, button="right")
            p.wait("!!document.querySelector('.hx-menu')")
            p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].find(e => e.textContent.includes('Hidden from players')).dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }))")
            p.wait("hexplore.routes.data && hexplore.routes.data.units.some(u => u.a && u.a < 1)")
            pv.wait("hexplore.routes.data && hexplore.routes.data.units.length === 0")

            p.eval("hexplore.frame.menubar.invoke(['Edit', \"Players' View...\"])")
            p.wait("!!document.querySelector('.hx-pv-window')")
            p.settle()

            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1603-pv-dialog-dark.png"), "wb") as f:
                    f.write(p.screenshot())
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1603-pv-dialog-light.png"), "wb") as f:
                    f.write(p.screenshot())
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")
        finally:
            pv.close()


class _StandInSave:
    def __init__(self, paths):
        self.paths = list(paths)

    def ask_export_path(self, *_a):
        return self.paths.pop(0) if self.paths else None


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1604TokenToolScreenTest(ScreenCase):
    """16.04: Token Tool (R), placing via dialog, dragging to move, right-click Edit/Hide/Delete,
    reading at every zoom, Export Image with/without Tokens, and File > Clear Player Layer...."""

    size = (1280, 820)

    def prepare(self, engine):
        doc = engine.doc
        pal = doc.palette("pal_terrain")
        sw = next(s for s in pal.swatches if "grass" in s.name.lower() or "forest" in s.name.lower())
        doc.set_paint((2, 2), sw.fill, link=(pal.id, sw.id))
        doc.set_paint((3, 2), "#88aa88")
        doc.add_player("Alice")

    def _open_pv(self):
        pv = self.browser.new_page(self.door.player_url, (900, 560))
        pv.wait("hexplore.ready && hexplore.ready()")
        pv.settle()
        return pv

    def test_token_tool_zoom_export_and_clear_player_layer(self):
        from chrome import png_pixels
        p = self.page
        pv = self._open_pv()
        try:
            # Press R -> switches to Token Tool.
            p.key("r")
            p.wait("hexplore.frame.tool === 'token'")

            # Click hex (2, 2) -> opens Place token dialog.
            xy22 = p.eval("hexplore.map.centerOf(2, 2)")
            p.click(xy22[0], xy22[1])
            p.wait("!!document.querySelector('.hx-tok-dialog')")
            p.eval("(() => { const i = document.querySelector('.hx-tok-name'); i.value = 'Aldric'; i.dispatchEvent(new Event('input', {bubbles:true})); })()")
            p.click_element(".hx-tok-dialog .hx-main")
            p.wait("!document.querySelector('.hx-tok-dialog')")
            p.wait("hexplore.tokens.list.length === 1")
            pv.wait("hexplore.tokens.list.length === 1 && hexplore.tokens.list[0].name === 'Aldric'")

            # Drag token from (2, 2) to (3, 2).
            xy32 = p.eval("hexplore.map.centerOf(3, 2)")
            p.drag([xy22, xy32])
            p.wait("hexplore.tokens.list[0].q === 3 && hexplore.tokens.list[0].r === 2")
            pv.wait("hexplore.tokens.list[0].q === 3 && hexplore.tokens.list[0].r === 2")

            # Hover (3, 2) on pv -> Name section shows "Aldric".
            pv_xy = pv.eval("hexplore.map.centerOf(3, 2)")
            pv.move(pv_xy[0], pv_xy[1])
            pv.wait("hexplore.hover.floater.visible === true && "
                    "document.querySelector('.hx-hover-title').textContent.includes('Aldric')")

            # Right-click token at (3, 2) -> Edit..., Hidden from players, Delete.
            p.click(xy32[0], xy32[1], button="right")
            p.wait("!!document.querySelector('.hx-menu')")
            labels = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
            self.assertIn("Edit...", labels)
            self.assertIn("Hidden from players", labels)
            self.assertIn("Delete", labels)

            # Edit... -> rename to Lyra.
            p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].find(e => e.textContent.includes('Edit...')).dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }))")
            p.wait("!!document.querySelector('.hx-tok-dialog')")
            p.eval("(() => { const i = document.querySelector('.hx-tok-name'); i.value = 'Lyra'; i.dispatchEvent(new Event('input', {bubbles:true})); })()")
            p.click_element(".hx-tok-dialog .hx-main")
            p.wait("!document.querySelector('.hx-tok-dialog')")
            pv.wait("hexplore.tokens.list[0].name === 'Lyra'")

            # Place a second token on (2, 2) and mark it Hidden from players for ghost screenshot.
            p.click(xy22[0], xy22[1])
            p.wait("!!document.querySelector('.hx-tok-dialog')")
            p.eval("(() => { const i = document.querySelector('.hx-tok-name'); i.value = 'Trap'; i.dispatchEvent(new Event('input', {bubbles:true})); })()")
            p.click_element(".hx-tok-dialog .hx-main")
            p.wait("hexplore.tokens.list.length === 2")
            p.click(xy22[0], xy22[1], button="right")
            p.wait("!!document.querySelector('.hx-menu')")
            p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].find(e => e.textContent.includes('Hidden from players')).dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }))")
            p.wait("hexplore.tokens.list.some(t => t.hidden)")
            pv.wait("hexplore.tokens.list.length === 1")

            # Zoom way out: token radius stays readable (>= 12 px).
            self.assertGreaterEqual(p.eval("hexplore.tokens.tokenRadius(5)"), 12)

            p.settle()
            pv.settle()
            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1604-tokens-dark.png"), "wb") as f:
                    f.write(p.screenshot())
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1604-tokens-light.png"), "wb") as f:
                    f.write(p.screenshot())
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")

            # Export Image...: Tokens off by default; exporting with vs without Tokens changes pixel output.
            out_off = os.path.join(self.tmp, "no_tokens.png")
            out_on = os.path.join(self.tmp, "with_tokens.png")
            self.on_engine(lambda e: setattr(e, "native", _StandInSave([out_off, out_on])))
            p.eval("hexplore.frame.menubar.invoke(['File', 'Export Image...'])")
            p.wait("!!document.querySelector('.hx-export-window')")
            tok_box = "[...document.querySelectorAll('.hx-export-window .hx-check')].find(b => b.textContent.trim() === 'Tokens')"
            self.assertEqual(p.eval(f"({tok_box}).getAttribute('aria-checked')"), "false")
            p.click_element(".hx-export-window .hx-main")
            p.wait("!document.querySelector('.hx-export-window')")

            p.eval("hexplore.frame.menubar.invoke(['File', 'Export Image...'])")
            p.wait("!!document.querySelector('.hx-export-window')")
            p.eval(f"({tok_box}).click()")
            self.assertEqual(p.eval(f"({tok_box}).getAttribute('aria-checked')"), "true")
            p.click_element(".hx-export-window .hx-main")
            p.wait("!document.querySelector('.hx-export-window')")

            with open(out_off, "rb") as f:
                b_off = png_pixels(f.read())
            with open(out_on, "rb") as f:
                b_on = png_pixels(f.read())
            self.assertNotEqual(b_off[2], b_on[2])

            # File > Clear Player Layer... asks (Yes/Cancel) and clears; Undo restores.
            p.eval("hexplore.frame.menubar.invoke(['File', 'Clear Player Layer...'])")
            p.wait("!!document.querySelector('.hx-dialog')")
            p.click_element(".hx-dialog .hx-main")
            p.wait("!document.querySelector('.hx-dialog')")
            p.wait("hexplore.tokens.list.length === 0")
            pv.wait("hexplore.tokens.list.length === 0")
            p.key("Ctrl+z")
            p.wait("hexplore.tokens.list.length === 2")
            pv.wait("hexplore.tokens.list.length === 1")
        finally:
            pv.close()


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1605HoldScreenTest(ScreenCase):
    """16.05: Hold switch and Release button on the toolbar's right end, live tokens during
    Hold, undo while held, and dark & light screenshots."""

    size = (1280, 760)
    right_panel = True

    def prepare(self, engine):
        doc = engine.doc
        doc.set_paint((2, 2), "#228833")
        doc.set_name([(2, 2)], "Pinewood")
        from hexmap.icons import Icon
        doc.place_token("Scout", owners=[], everyone=True, icon=Icon("star", "#ffd166"), h=(2, 2))

    def test_hold_switch_release_live_tokens_and_undo(self):
        p = self.page
        pv = self.browser.new_page(self.door.player_url, (860, 540))
        try:
            pv.wait("hexplore.ready && hexplore.ready()")
            pv.settle()

            # Hold switch starts off, Release starts hidden.
            self.assertEqual(p.eval("document.querySelector('.hx-hold-button').getAttribute('aria-checked')"), "false")
            self.assertTrue(p.eval("document.querySelector('.hx-hold-release').classList.contains('hx-hidden')"))

            # Click Hold -> ON, Release still hidden while nothing is held.
            p.click_element(".hx-hold-button")
            p.wait("hexplore.frame.holdOn === true")
            self.assertEqual(p.eval("document.querySelector('.hx-hold-button').getAttribute('aria-checked')"), "true")
            self.assertTrue(p.eval("document.querySelector('.hx-hold-release').classList.contains('hx-hidden')"))

            # Paint hex (2, 2) with Swatch Tool and rename it -> Release appears beside Hold,
            # while Player View Window still shows Old Pinewood.
            p.key("2")
            p.wait("hexplore.frame.tool === 'paint'")
            p.click_element(".hx-toolbar .hx-chip[data-swatch]")
            xy22 = p.eval("hexplore.map.centerOf(2, 2)")
            p.click(xy22[0], xy22[1])
            self.on_engine(lambda e: e.doc.set_name([(2, 2)], "BurnedKeep"))
            p.wait("hexplore.frame.holdHeld === true")
            self.assertFalse(p.eval("document.querySelector('.hx-hold-release').classList.contains('hx-hidden')"))

            # Paint (3, 2) then undo it (Ctrl+Z) while Hold is active.
            orig32 = p.eval("JSON.stringify(hexplore.map.look('3,2'))")
            xy32 = p.eval("hexplore.map.centerOf(3, 2)")
            p.click(xy32[0], xy32[1])
            p.wait(f"JSON.stringify(hexplore.map.look('3,2')) !== {orig32!r}")
            p.key("Ctrl+z")
            p.wait(f"JSON.stringify(hexplore.map.look('3,2')) === {orig32!r}")

            # Player view still shows Pinewood (not BurnedKeep).
            pv_xy22 = pv.eval("hexplore.map.centerOf(2, 2)")
            pv.move(pv_xy22[0], pv_xy22[1])
            pv.wait("hexplore.hover.floater.visible === true")
            self.assertEqual(pv.eval("document.querySelector('.hx-hover-title').textContent"), "Pinewood (Scout)")

            # Token move goes out LIVE while Hold is active.
            p.key("r")
            p.wait("hexplore.frame.tool === 'token'")
            p.drag([xy22, xy32])
            p.wait("hexplore.tokens.list[0].q === 3 && hexplore.tokens.list[0].r === 2")
            pv.wait("hexplore.tokens.list[0].q === 3 && hexplore.tokens.list[0].r === 2")
            self.assertEqual(pv.eval("document.querySelector('.hx-hover-title').textContent"), "Pinewood (Scout)")

            # Capture dark & light screenshots of Hold + Release on toolbar.
            p.settle()
            shot_dir = os.environ.get("HEXPLORE_SHOTS")
            if shot_dir:
                os.makedirs(shot_dir, exist_ok=True)
                with open(os.path.join(shot_dir, "1605-hold-dark.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'a-manns-mint-light')")
                p.wait("document.documentElement.style.colorScheme === 'light'")
                p.settle()
                with open(os.path.join(shot_dir, "1605-hold-light.png"), "wb") as f:
                    f.write(p.screenshot(whole=True))
                p.eval("hexplore.frame.setSetting('theme', 'color-no-216-190-216')")
                p.wait("document.documentElement.style.colorScheme === 'dark'")

            # Click Release -> Release hides, Hold stays ON, Player View gets BurnedKeep (and NOT undone 3,2 paint).
            p.click_element(".hx-hold-release")
            p.wait("hexplore.frame.holdHeld === false")
            self.assertTrue(p.eval("hexplore.frame.holdOn"))
            self.assertTrue(p.eval("document.querySelector('.hx-hold-release').classList.contains('hx-hidden')"))
            pv.wait("document.querySelector('.hx-hover-title') && "
                    "document.querySelector('.hx-hover-title').textContent === 'BurnedKeep'")
            self.assertEqual(pv.eval("JSON.stringify(hexplore.map.look('3,2'))"), orig32)
        finally:
            pv.close()


if __name__ == "__main__":
    unittest.main()
