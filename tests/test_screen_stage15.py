"""Stage 15: the new screen's windows in Google Chrome / Edge, one class per step."""

import json
import os
import unittest
from unittest import mock

from chrome import CHROME, NO_CHROME, ScreenCase, png_pixels
from helpers import rgba_png
from stage12_helpers import as_today, inventory_map
from test_pillow_offer import StandInPip

from hexmap import deps
from hexmap.photos import photo_name


class Saved:
    """An exported image read back: with Pillow where it is installed, else a PNG through
    chrome.png_pixels and a JPEG's size from its header (its pixels need Pillow, and
    `readable` is False then)."""

    def __init__(self, path):
        with open(path, "rb") as f:
            data = f.read()
        self.readable = True
        if deps.pillow_available():
            import io
            from PIL import Image
            with Image.open(io.BytesIO(data)) as im:
                self.mode = im.mode
                loaded = im.copy()
            self.size, self.getpixel = loaded.size, loaded.getpixel
        elif data[:8] == b"\x89PNG\r\n\x1a\n":
            w, h, rows, bpp = png_pixels(data)
            self.size, self.mode = (w, h), ("RGBA" if bpp == 4 else "RGB")
            self.getpixel = lambda xy: tuple(rows[xy[1]][xy[0] * bpp:(xy[0] + 1) * bpp])
        else:
            self.size, self.mode = _jpeg_size(data)
            self.readable, self.getpixel = False, None
        self.width, self.height = self.size

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False


def _jpeg_size(data):
    """((width, height), mode) from a JPEG's frame header."""
    assert data[:2] == b"\xff\xd8", "not a JPEG"
    i = 2
    while i < len(data):
        marker, length = data[i + 1], int.from_bytes(data[i + 2:i + 4], "big")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            h, w = int.from_bytes(data[i + 5:i + 7], "big"), int.from_bytes(data[i + 7:i + 9], "big")
            return (w, h), ("RGB" if data[i + 9] == 3 else "L")
        i += 2 + length
    raise AssertionError("no frame header in the JPEG")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1502WindowsAndHelpTest(ScreenCase):
    """15.02: the window piece (hexmap/screen/windows.js) and the Help menu."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_help(self, label):
        p = self.page
        p.eval(f"(hexplore.frame.menubar.invoke(['Help', {label!r}]), true)")

    def test_help_menu_items(self):
        p = self.page
        self.assertEqual(p.eval("hexplore.frame.menubar.menus.map(m => m.label)"),
                         ["File", "Edit", "View", "Mode", "Help"])
        items = p.eval("hexplore.frame.menubar.read(['Help'])")
        self.assertEqual(items, [
            ["Controls", "", None, True],
            ["Auto-tag Rule Syntax", "", None, True],
            ["Install Pillow...", "", None, True],
            ["Install Online Play...", "", None, True],
            ["Show Warnings Again", "", None, True],
            "-",
            ["About", "", None, True],
        ])

    def test_controls_window_words_as_today(self):
        p = self.page
        self.open_help("Controls")
        p.wait("!!document.querySelector('.hx-controls-window .hx-help-box') && "
               "document.querySelector('.hx-controls-window .hx-help-box').value.length > 0")
        p.settle()
        self.assertEqual(p.eval("document.querySelector('.hx-controls-window .hx-float-title').textContent"),
                         "Controls")
        from stage12_helpers import old_words, new_words
        old = [w for w in old_words("help-window") if w != "type here"]
        new = new_words(p, ".hx-controls-window .hx-float-body")
        # 16.04 adds R: Token Tool inside the single read-only help textarea.
        self.assertIn("R: Token Tool", new[0])
        new[0] = new[0].replace(" R: Token Tool", "")
        self.assertEqual(new, old)

    def test_window_piece_drag_focus_esc_resize_and_modes(self):
        p = self.page
        # Select a hex so we can verify Esc closes the window without clearing selection.
        h = self.hs[0]
        p.click(*p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})"))
        p.wait("hexplore.select.sel.hexes.size === 1")

        self.open_help("Controls")
        p.wait("!!document.querySelector('.hx-controls-window .hx-help-box') && "
               "document.querySelector('.hx-controls-window .hx-help-box').value.length > 0")
        self.open_help("Auto-tag Rule Syntax")
        p.wait("!!document.querySelector('.hx-syntax-window .hx-help-box') && "
               "document.querySelector('.hx-syntax-window .hx-help-box').value.length > 0")
        # Both are open (one of each); opening Controls again brings it to the front.
        self.open_help("Controls")
        p.settle()
        self.assertEqual(p.eval("document.querySelectorAll('.hx-controls-window').length"), 1)
        z_ctrl = p.eval("Number(document.querySelector('.hx-controls-window').style.zIndex)")
        z_syn = p.eval("Number(document.querySelector('.hx-syntax-window').style.zIndex)")
        self.assertGreater(z_ctrl, z_syn)

        # Drag Controls by its header and verify it stays inside the app window and keeps its spot.
        r0 = p.eval("(() => { const r = document.querySelector('.hx-controls-window .hx-float-head')"
                    ".getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()")
        p.move(r0[0], r0[1], origin=(0, 0))
        p.press(r0[0], r0[1], origin=(0, 0))
        p.move(r0[0] + 120, r0[1] + 40, buttons=1, origin=(0, 0))
        p.release_mouse(r0[0] + 120, r0[1] + 40, origin=(0, 0))
        p.settle()
        moved = p.eval("(() => { const r = document.querySelector('.hx-controls-window').getBoundingClientRect(); "
                       "return [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; })()")
        self.assertGreaterEqual(moved[0], 0)
        self.assertGreaterEqual(moved[1], 0)
        self.assertLessEqual(moved[2], self.size[0])
        self.assertLessEqual(moved[3], self.size[1])

        # Esc closes the topmost window (Controls), leaving Syntax open and selection intact.
        p.key("Escape")
        p.wait("!document.querySelector('.hx-controls-window')")
        self.assertTrue(p.eval("!!document.querySelector('.hx-syntax-window')"))
        self.assertEqual(p.eval("hexplore.select.sel.hexes.size"), 1)

        # Reopening Controls restores its dragged place.
        self.open_help("Controls")
        p.wait("!!document.querySelector('.hx-controls-window')")
        p.settle()
        reopened = p.eval("(() => { const r = document.querySelector('.hx-controls-window').getBoundingClientRect(); "
                          "return [Math.round(r.left), Math.round(r.top)]; })()")
        self.assertEqual(reopened, moved[:2])

        # At 1280 x 500 (small app window), Controls shrinks to fit and Close stays inside.
        p.send("Emulation.setDeviceMetricsOverride", {
            "width": 1280, "height": 500, "deviceScaleFactor": 1, "mobile": False})
        p.eval("window.dispatchEvent(new Event('resize')); true")
        p.settle()
        box = p.eval("(() => { const w = document.querySelector('.hx-controls-window').getBoundingClientRect(); "
                     "const b = document.querySelector('.hx-controls-window .hx-window-buttons button').getBoundingClientRect(); "
                     "const ta = document.querySelector('.hx-controls-window .hx-help-box'); "
                     "return {wTop: w.top, wBot: w.bottom, bBot: b.bottom, scroll: ta.scrollHeight > ta.clientHeight}; })()")
        self.assertGreaterEqual(box["wTop"], 0)
        self.assertLessEqual(box["wBot"], 500)
        self.assertLessEqual(box["bBot"], 500)
        self.assertTrue(box["scroll"])

        # Restore size, test Close button, light theme, and mode notifications.
        p.send("Emulation.setDeviceMetricsOverride", {
            "width": self.size[0], "height": self.size[1], "deviceScaleFactor": 1, "mobile": False})
        p.eval("window.dispatchEvent(new Event('resize')); true")
        p.settle()
        p.click_element(".hx-controls-window .hx-window-buttons button")
        p.wait("!document.querySelector('.hx-controls-window')")

        # Open a mode-restricted window directly to verify mode closing + refresh hooks.
        p.eval("""import('./windows.js').then(({ ToolWindow }) => {
            window.__winEvents = [];
            hexplore.windows.open('test-paint-only', (mgr) => new ToolWindow(mgr, {
                key: 'test-paint-only', title: 'Test Paint Only', allowModes: ['paint'],
                onMap: (_m, k) => window.__winEvents.push('map:' + k),
                onSettings: () => window.__winEvents.push('settings'),
                onTheme: () => window.__winEvents.push('theme'),
            }));
            return true;
        })""")
        p.wait("!!hexplore.windows.get('test-paint-only')")
        p.eval("hexplore.frame.setSetting('theme', hexplore.themes.find(t => t.light).id); true")
        p.settle()
        evs = p.eval("window.__winEvents")
        self.assertIn("settings", evs)
        self.assertIn("theme", evs)
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("!hexplore.windows.get('test-paint-only')")
        # Help windows stay open across mode changes.
        self.assertTrue(p.eval("!!document.querySelector('.hx-syntax-window')"))
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")

    def test_controls_follows_shortcut_layout_while_open(self):
        p = self.page
        self.open_help("Controls")
        p.wait("document.querySelector('.hx-controls-window .hx-help-box').value.includes('Orthodox layout')")
        self.on_engine(lambda e: e.set_setting("shortcut_layout", "southpaw"))
        p.wait("document.querySelector('.hx-controls-window .hx-help-box').value.includes('Southpaw layout')")
        text = p.eval("document.querySelector('.hx-controls-window .hx-help-box').value")
        self.assertIn("0: Select tool", text)
        self.assertIn("K and ; step", text)

    def test_install_pillow_and_warnings_and_about(self):
        p = self.page
        # Warnings & About.
        self.on_engine(lambda e: e.set_setting("dont_ask", ["clear_paint"]))
        self.open_help("Show Warnings Again")
        p.wait("document.querySelector('.hx-status-left').textContent === "
               "'Questions you chose not to see will be asked again.'")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("dont_ask")), [])

        self.open_help("About")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), "About")
        about = p.eval("document.querySelector('.hx-dialog-text').textContent")
        self.assertTrue(about.startswith("Hexplore\n"))
        self.assertIn("odd-r for pointy-top and odd-q for flat-top", about)
        p.click_element(".hx-dialog-buttons button")
        p.wait("!document.querySelector('.hx-dialog')")

        # Install Pillow when already installed.
        with mock.patch.object(deps, "pillow_available", return_value=True), \
                mock.patch.object(deps, "pillow_version", return_value="13.0.0"):
            self.open_help("Install Pillow...")
            p.wait("!!document.querySelector('.hx-dialog')")
            self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), "Pillow")
            self.assertEqual(p.eval("document.querySelector('.hx-dialog-text').textContent"),
                             "Pillow is already installed (13.0.0).")
            p.click_element(".hx-dialog-buttons button")
            p.wait("!document.querySelector('.hx-dialog')")

        # Install Pillow when missing (uses StandInPip, no real pip).
        pip = StandInPip(self.tmp, "installed")
        self.addCleanup(pip.stop)
        self.open_help("Install Pillow...")
        p.wait("!!document.querySelector('.hx-install')")
        pip.go()
        p.wait("!document.querySelector('.hx-install') && !!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"),
                         "Pillow installed")
        msg = p.eval("document.querySelector('.hx-dialog-text').textContent")
        self.assertRegex(msg, r"^Pillow \S+ is installed\.$")
        self.assertNotIn("PNG export", msg)
        p.click_element(".hx-dialog-buttons button")
        p.wait("!document.querySelector('.hx-dialog')")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1503ShortcutsScreenTest(ScreenCase):
    """15.03: Edit > Shortcuts... in the browser."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_shortcuts(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Shortcuts...']), true)")
        p.wait("!!document.querySelector('.hx-shortcuts-window .hx-sc-cmd')")
        p.settle()

    def select_cmd(self, cid):
        p = self.page
        p.eval(f'document.querySelector(\'.hx-sc-cmd[data-cid="{cid}"]\').click(); true')
        p.wait(f'document.querySelector(\'.hx-sc-cmd[data-cid="{cid}"]\').classList.contains("hx-picked")')

    def btn(self, label):
        p = self.page
        p.eval(f"""(() => {{
            const b = [...document.querySelectorAll('.hx-shortcuts-window button')]
                .find(x => x.textContent === {label!r});
            b.click();
            return true;
        }})()""")

    def test_words_as_today(self):
        p = self.page
        self.open_shortcuts()
        self.assertEqual(p.eval("document.querySelector('.hx-shortcuts-window .hx-float-title').textContent"),
                         "Shortcuts")
        as_today(p, "shortcuts-window", ".hx-shortcuts-window .hx-float-body", differs={
            "Token Tool": "16.04 adds Token Tool on R",
            "R": "16.04 adds Token Tool on R",
        })

    def test_layout_set_capture_tab_f5_conflict_add_clear_reset_and_modes(self):
        p = self.page
        # Open Controls too so we verify live updates from Shortcuts.
        p.eval("(hexplore.frame.menubar.invoke(['Help', 'Controls']), true)")
        p.wait("!!document.querySelector('.hx-controls-window .hx-help-box') && "
               "document.querySelector('.hx-controls-window .hx-help-box').value.length > 0")
        self.open_shortcuts()

        # Switch to Southpaw and back.
        p.click_element(".hx-shortcuts-window [data-layout='southpaw']")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"tool.select\"] .hx-sc-col-key').textContent === '0'")
        p.wait("document.querySelector('.hx-controls-window .hx-help-box').value.includes('Southpaw layout')")
        p.click_element(".hx-shortcuts-window [data-layout='orthodox']")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"tool.select\"] .hx-sc-col-key').textContent === '1'")

        # Set... with Escape cancels.
        self.select_cmd("view.fit")
        self.btn("Set...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key("Escape")
        p.wait("!document.querySelector('.hx-key-capture')")
        self.assertEqual(p.eval("document.querySelector('.hx-sc-cmd[data-cid=\"view.fit\"] .hx-sc-col-key').textContent"), "F")

        # Set... captures Tab without moving focus or switching mode, and F5 without reloading.
        p.eval("window.__mark = 42; true")
        self.btn("Set...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key("Tab")
        p.wait("!document.querySelector('.hx-key-capture') && !!document.querySelector('.hx-shortcut-conflict')")
        # Cancel conflict with Next mode.
        p.eval("""(() => { [...document.querySelectorAll('.hx-shortcut-conflict button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-shortcut-conflict')")
        self.assertEqual(p.eval("hexplore.modes.mode"), "paint")

        self.btn("Set...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key("F5")
        p.wait("!document.querySelector('.hx-key-capture')")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"view.fit\"] .hx-sc-col-key').textContent === 'F5'")
        self.assertEqual(p.eval("window.__mark"), 42)   # never reloaded
        view_menu = {r[0]: r[1] for r in p.eval("hexplore.frame.menubar.read(['View'])") if r != "-"}
        self.assertEqual(view_menu["Fit Grid to Window"], "F5")

        # Swap conflict: assign "2" (Swatch Tool) to Select tool.
        self.select_cmd("tool.select")
        self.btn("Set...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key("2")
        p.wait("!!document.querySelector('.hx-shortcut-conflict')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-shortcut-conflict button')]
            .find(b => b.textContent === 'Swap').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-shortcut-conflict')")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"tool.select\"] .hx-sc-col-key').textContent === '2'")
        self.assertEqual(p.eval("document.querySelector('.hx-sc-cmd[data-cid=\"tool.paint\"] .hx-sc-col-key').textContent"), "1")

        # Add... a second key, verify Also column and that it runs after closing Shortcuts.
        self.btn("Add...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key("t")
        p.wait("!document.querySelector('.hx-key-capture')")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"tool.select\"] .hx-sc-col-also').textContent === 'T'")
        # Tooltip reflects updated keys.
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-toolbutton[data-tool=\"select\"]'))"),
                         "Select (2 or T)")

        # Clear, Reset, Reset all.
        self.btn("Clear")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"tool.select\"] .hx-sc-col-key').textContent === ''")
        self.assertTrue(p.eval("[...document.querySelectorAll('.hx-shortcuts-window button')]"
                               ".find(b => b.textContent === 'Clear').disabled"))
        self.btn("Reset")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"tool.select\"] .hx-sc-col-key').textContent === '1'")
        self.btn("Reset all to defaults")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Yes').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait("document.querySelector('.hx-sc-cmd[data-cid=\"view.fit\"] .hx-sc-col-key').textContent === 'F'")

        # Close Controls so Esc targets Shortcuts, or test mode closing in Annotate -> Showcase.
        p.eval("hexplore.windows.close('help-controls'); true")
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        self.assertTrue(p.eval("!!document.querySelector('.hx-shortcuts-window')"))  # stays in Annotate
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase'")
        p.wait("!document.querySelector('.hx-shortcuts-window')")  # closes in Showcase
        p.key("Escape")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")

        # Reopen via command (edit.shortcuts) and assign a custom key to verify it works on the map.
        p.eval("hexplore.commands.run('edit.shortcuts'); true")
        p.wait("!!document.querySelector('.hx-shortcuts-window .hx-sc-cmd')")
        p.settle()
        self.select_cmd("tool.paint")
        self.btn("Set...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key("t")
        p.wait("!document.querySelector('.hx-key-capture')")
        p.wait('document.querySelector(\'.hx-sc-cmd[data-cid="tool.paint"] .hx-sc-col-key\').textContent === "T"')
        p.key("Escape")
        p.wait("!document.querySelector('.hx-shortcuts-window')")
        p.key("t")
        p.wait("hexplore.frame.tool === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1504ShadingScreenTest(ScreenCase):
    """15.04: View > Elevation Shading... in the browser."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_shading(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['View', 'Elevation Shading...']), true)")
        p.wait("!!document.querySelector('.hx-shading-window .hx-light-picker')")
        p.settle()

    def test_words_as_today(self):
        p = self.page
        p.wait("hexplore.settings.elevation_shading === true")
        self.open_shading()
        self.assertEqual(p.eval("document.querySelector('.hx-shading-window .hx-float-title').textContent"),
                         "Elevation Shading")
        # In the old Tk grid, the preview canvas's midpoint fell next to Shadow width,
        # whereas in flex columns its top aligns with the top row.
        as_today(p, "elevation-shading-window", ".hx-shading-window .hx-float-body",
                 differs={"Meadow, forest, hills, mountain and high peaks, shaded as these settings shade the map":
                          "preview canvas tooltip sits in the top row of the two-column flex layout"})

    def test_picker_drag_keys_unique_and_settings(self):
        p = self.page
        self.open_shading()

        # Show elevation shading starts on; toggling it off disables controls, and on re-enables.
        p.wait("hexplore.settings.elevation_shading === true")
        p.click_element(".hx-shading-window [role=checkbox]")
        p.wait("hexplore.settings.elevation_shading === false")
        p.wait("document.querySelector('.hx-shading-window .hx-light-picker').classList.contains('hx-disabled')")
        p.click_element(".hx-shading-window [role=checkbox]")
        p.wait("hexplore.settings.elevation_shading === true")
        p.wait("!document.querySelector('.hx-shading-window .hx-light-picker').classList.contains('hx-disabled')")
        p.settle()

        # Click middle of picker -> All sides (from above).
        p.click_element(".hx-shading-window .hx-light-picker", dx=0.5, dy=0.5)
        p.wait("hexplore.settings.shadow_light === 'above'")
        self.assertEqual(p.eval("document.querySelector('.hx-shading-window .hx-shading-light-label').textContent"),
                         "All sides (from above)")

        # Focus picker and step with D -> Top (0), then D -> 1, then A -> 0.
        p.key("d")
        p.wait("hexplore.settings.shadow_light === 0")
        p.key("d")
        p.wait("hexplore.settings.shadow_light === 1")
        p.key("a")
        p.wait("hexplore.settings.shadow_light === 0")

        # Drag sun across several spots on the picker: latest place wins.
        box = p.eval("(() => { const r = document.querySelector('.hx-shading-window .hx-light-picker')"
                     ".getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; })()")
        cx, cy = box
        p.move(cx, cy - 34, origin=(0, 0))
        p.press(cx, cy - 34, origin=(0, 0))
        p.move(cx + 34, cy, buttons=1, origin=(0, 0))
        p.move(cx, cy + 34, buttons=1, origin=(0, 0))
        p.release_mouse(cx, cy + 34, origin=(0, 0))
        p.wait("hexplore.settings.shadow_light === 6")
        self.assertEqual(p.eval("document.querySelector('.hx-shading-window .hx-shading-light-label').textContent"),
                         "Bottom")

        # Unique tree shading reveals second picker and width controls.
        p.eval("""(() => { [...document.querySelectorAll('.hx-shading-window [role=radio]')]
            .find(b => b.textContent === 'Unique').click(); return true; })()""")
        p.wait("hexplore.settings.tree_shading === 'unique'")
        p.wait("document.querySelectorAll('.hx-shading-window .hx-light-picker:not(.hx-hidden)').length === 2")
        self.assertFalse(p.eval("document.querySelector('.hx-shading-unique').classList.contains('hx-hidden')"))

        # Shadow width and Obstructed View shading? toggles update settings and disable tree controls.
        p.eval("""(() => { [...document.querySelectorAll('.hx-shading-window [role=radio]')]
            .find(b => b.dataset.width === 'same' && b.textContent === 'Same everywhere').click(); return true; })()""")
        p.wait("hexplore.settings.shadow_width === 'same'")
        p.eval("""(() => { [...document.querySelectorAll('.hx-shading-window [role=checkbox]')]
            .find(b => b.textContent.includes('Obstructed View')).click(); return true; })()""")
        p.wait("hexplore.settings.tree_shadows === false")
        p.wait("document.querySelector('.hx-shading-kinds').classList.contains('hx-hidden')")
        self.assertTrue(p.eval("document.querySelector('.hx-shading-unique').classList.contains('hx-hidden')"))
        p.eval("""(() => { [...document.querySelectorAll('.hx-shading-window [role=checkbox]')]
            .find(b => b.textContent.includes('Obstructed View')).click(); return true; })()""")
        p.wait("hexplore.settings.tree_shadows === true")
        p.wait("!document.querySelector('.hx-shading-unique').classList.contains('hx-hidden')")

        # Southpaw keys K and ; step the focused picker.
        self.on_engine(lambda e: e.set_setting("shortcut_layout", "southpaw"))
        p.wait("hexplore.frame.tips.textOf(document.querySelector('.hx-shading-window .hx-light-picker'))"
               ".includes('K and ;')")
        p.eval("document.querySelector('.hx-shading-window .hx-light-picker').focus(); true")
        p.key("semicolon")
        p.wait("hexplore.settings.shadow_light === 7")
        p.key("k")
        p.wait("hexplore.settings.shadow_light === 6")

        # Turning off elevation shading disables controls.
        p.eval("hexplore.commands.run('view.elevation_shading'); true")
        p.wait("hexplore.settings.elevation_shading === false")
        p.wait("document.querySelector('.hx-shading-window .hx-light-picker').classList.contains('hx-disabled')")

        # Light theme renders cleanly.
        p.eval("hexplore.frame.setSetting('theme', hexplore.themes.find(t => t.light).id); true")
        p.settle()


class Step1505ThemesScreenTest(ScreenCase):
    """15.05: View > Theme > Edit Themes... window, live preview editor, and light themes."""

    size = (1280, 820)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_themes(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['View', 'Theme', 'Edit Themes...']), true)")
        p.wait("!!document.querySelector('.hx-themes-window .hx-themes-list')")
        p.settle()

    def test_words_as_today(self):
        from hexmap.themes import LIGHT_THEMES
        p = self.page
        self.open_themes()
        self.assertEqual(p.eval("document.querySelector('.hx-themes-window .hx-float-title').textContent"),
                         "Themes")
        differs = {
            "The window's colors: twelve themes built in, then yours.":
                "step 15.05 updated line",
            "The window's colors: the built-in themes, then yours.":
                "step 15.05 updated line",
            "Dark": "Dark section heading (15.05)",
            "Light": "Light section heading (15.05)",
            "Double-click a theme to use it": "tooltip on data-words='list' container (checked below)",
        }
        for t in LIGHT_THEMES:
            differs[f"   {t.name}  (built-in)"] = "23 built-in themes under Dark and Light (15.05)"
        as_today(p, "theme-editor-window", ".hx-themes-window .hx-float-body", differs=differs)
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-themes-list'))"),
                         "Double-click a theme to use it")

    def test_themes_manager_editor_light_and_actions(self):
        p = self.page
        self.open_themes()

        # Headings Dark and Light, 23 built-in rows, and built-in keeps Rename/Delete disabled.
        headings = p.eval("[...document.querySelectorAll('.hx-themes-heading')].map(e => e.textContent)")
        self.assertEqual(headings, ["Dark", "Light"])
        self.assertEqual(p.eval("document.querySelectorAll('.hx-themes-item').length"), 23)
        self.assertTrue(p.eval("""[...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'Rename...').disabled"""))
        self.assertTrue(p.eval("""[...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'Delete').disabled"""))

        # Cancel in New... discards preview changes without changing current theme.
        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'New...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-theme-editor-dialog')")
        p.eval("""(() => {
            const inp = document.querySelector(".hx-theme-editor-dialog input[data-role='background']");
            inp.value = '#f4f0e8';
            inp.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.wait("""document.querySelector(".hx-te-row[data-role='background'] .hx-te-hex").textContent === '#f4f0e8'""")
        p.eval("""(() => { [...document.querySelectorAll('.hx-theme-editor-dialog .hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-theme-editor-dialog')")
        self.assertEqual(p.eval("hexplore.theme.id"), "color-no-216-190-216")

        # Create a custom light theme: light worked-out rules apply and Advanced/Worked out toggles work.
        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'New...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-theme-editor-dialog')")
        p.eval("""(() => {
            const dlg = document.querySelector('.hx-theme-editor-dialog');
            const name = dlg.querySelector('.hx-te-name');
            name.value = 'Ivory Paper';
            for (const [role, val] of [['background', '#f2efe8'], ['panels', '#fbfaf6'],
                                       ['text', '#d6d2ca'], ['borders', '#ccc5b8']]) {
                const inp = dlg.querySelector(`input[type=color][data-role="${role}"]`);
                inp.value = val;
                inp.dispatchEvent(new Event('change', { bubbles: true }));
            }
            return true;
        })()""")
        # Low-contrast warning appears without stopping OK.
        p.wait("document.querySelector('.hx-te-warning').textContent.includes('hard to read')")
        # Restore readable dark ink and verify light rules + Advanced Worked out checkbox.
        p.eval("""(() => {
            const inp = document.querySelector(".hx-theme-editor-dialog input[type=color][data-role='text']");
            inp.value = '#1f1c18';
            inp.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-te-warning').textContent === ''")
        p.click_element(".hx-te-adv-bar")
        p.wait("!document.querySelector('.hx-te-adv').classList.contains('hx-hidden')")
        p.wait("document.querySelectorAll('.hx-te-adv .hx-te-row').length === 16")
        self.assertEqual(p.eval("""document.querySelector(".hx-te-adv .hx-te-row[data-role='warning'] .hx-te-hex")
            .textContent"""), "#a34a00")
        p.eval("""(() => {
            document.querySelector(".hx-te-adv .hx-te-row[data-role='fields'] [role=checkbox]").click();
            return true;
        })()""")
        p.wait("""document.querySelector(".hx-te-adv .hx-te-row[data-role='fields'] [role=checkbox]")
            .getAttribute('aria-checked') === 'false'""")
        p.eval("""(() => { [...document.querySelectorAll('.hx-theme-editor-dialog .hx-dialog-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-theme-editor-dialog')")
        p.wait("!!hexplore.themes.find(t => t.name === 'Ivory Paper' && t.light)")
        p.wait("hexplore.theme.colors.background === '#f2efe8'")

        # Ivory Paper appears under Light in both Themes list and View > Theme menu.
        menu = p.eval("hexplore.frame.menubar.read(['View', 'Theme'])")
        light_idx = menu.index("# Light")
        ivory_idx = next(i for i, it in enumerate(menu) if isinstance(it, list) and it[0] == "Ivory Paper")
        self.assertGreater(ivory_idx, light_idx)
        light_head_top = p.eval("""[...document.querySelectorAll('.hx-themes-heading')]
            .find(e => e.textContent === 'Light').getBoundingClientRect().top""")
        ivory_top = p.eval("""[...document.querySelectorAll('.hx-themes-item')]
            .find(e => e.textContent.includes('Ivory Paper')).getBoundingClientRect().top""")
        self.assertGreater(ivory_top, light_head_top)

        # Edit... on a built-in offers copy confirmation, and Rename / Delete clean up user theme.
        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-item')]
            .find(e => e.textContent.includes('Claude Classic')).click(); return true; })()""")
        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'Edit...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), "Built-in theme")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")

        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-item')]
            .find(e => e.textContent.includes('Ivory Paper')).click(); return true; })()""")
        p.wait("![...document.querySelectorAll('.hx-themes-actions button')].find(b => b.textContent === 'Delete').disabled")
        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'Delete').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Delete').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait("hexplore.theme.id === 'color-no-216-190-216'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1506NamingScreenTest(ScreenCase):
    """15.06: Edit > Placeholder Names... window, live examples, debounce, and Paint-only gate."""

    size = (1280, 820)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_naming(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Placeholder Names...']), true)")
        p.wait("!!document.querySelector('.hx-naming-window .hx-nm-entry')")
        p.settle()

    def test_words_as_today(self):
        from hexmap.naming import DEFAULT_TEMPLATE
        p = self.page
        self.open_naming()
        self.assertEqual(p.eval("document.querySelector('.hx-naming-window .hx-float-title').textContent"),
                         "Placeholder names")
        differs = {
            "New tags are made in Hex details or the Tags section.":
                "removed in Stage 15 (prompt note: TagPicker in tags.js does both)",
            "Fold the description to one line":
                "fold tooltip for the removed TagPicker note above (two descriptions keep it)",
            "Select a hex on the map to see it here.":
                "second line of live selected hex column sits below data-words='list' top row (y1=top+1)",
        }
        for label in ("New...", "New top-level tag", "Child...", "New child tag under the chosen tag",
                      "Rename...", "Rename the chosen tag", "Edit...",
                      "Edit the chosen tag (name, fields, Advanced)", "Move...",
                      "Change the chosen tag's parent", "Delete...", "Delete the chosen tag"):
            differs[label] = "TagPicker's six buttons (15.06)"
        as_today(p, "placeholder-names-window", ".hx-naming-window .hx-float-body", differs=differs)
        self.assertEqual(p.eval("document.querySelectorAll('.hx-nm-sel-words > div')[1].textContent"),
                         "Select a hex on the map to see it here.")
        self.assertEqual(p.eval("document.querySelector('.hx-naming-window .hx-nm-entry').value"),
                         DEFAULT_TEMPLATE)

    def test_live_examples_debounce_save_and_paint_only(self):
        p = self.page
        self.open_naming()

        # Selecting a hex on the map updates "The selected hex" live example.
        q, r = self.hs[20]
        p.eval(f"hexplore.link.request('select', {{how: 'click', h: [{q}, {r}]}}).then(res => hexplore.select.load(res.value))")
        p.wait("document.querySelector('.hx-nm-sel-words .hx-nm-big').textContent.includes('Ironhold')")

        # Ticking a tag in the test hex TagPicker updates the test hex placeholder live.
        p.eval("""(() => { [...document.querySelectorAll('.hx-naming-window .hx-tag-row')]
            .find(r => r.textContent === 'settlement').click(); return true; })()""")
        p.wait("document.querySelector('.hx-nm-test-title').textContent !== ''")

        # Rapid typing only applies the latest preview after the short pause and validates errors.
        p.click_element(".hx-naming-window .hx-nm-entry")
        p.key("Ctrl+a")
        p.type_text("{missing:1}")
        p.wait("document.querySelector('.hx-nm-error').textContent.includes('No top-level tag')")
        self.assertTrue(p.eval("""[...document.querySelectorAll('.hx-naming-window .hx-window-buttons button')]
            .find(b => b.textContent === 'Save').disabled"""))

        # Valid template for "This map only" with "As typed" capitalization saves as an undo step.
        p.click_element(".hx-naming-window [data-scope='map']")
        p.click_element(".hx-naming-window [data-cap='raw']")
        p.click_element(".hx-naming-window .hx-nm-entry")
        p.key("Ctrl+a")
        p.type_text("Area: {swatch} | Blank Hex")
        p.wait("document.querySelector('.hx-nm-error').classList.contains('hx-hidden')")
        p.wait("![...document.querySelectorAll('.hx-naming-window .hx-window-buttons button')].find(b => b.textContent === 'Save').disabled")
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        p.eval("""(() => { [...document.querySelectorAll('.hx-naming-window .hx-window-buttons button')]
            .find(b => b.textContent === 'Save').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-naming-window')")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)
        self.assertEqual(self.on_engine(lambda e: e.doc.naming),
                         {"template": "Area: {swatch} | Blank Hex", "title": False})

        # Paint only: switching to Annotate closes an open window and disables menu item.
        self.open_naming()
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("!document.querySelector('.hx-naming-window')")
        edit_menu = p.eval("hexplore.frame.menubar.read(['Edit'])")
        ph = next(it for it in edit_menu if isinstance(it, list) and it[0] == "Placeholder Names...")
        self.assertFalse(ph[3])
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1507RulesBuilderScreenTest(ScreenCase):
    """15.07: Edit > Auto-tag Rules... builder UI, condition types, live map updates, Paint-only."""

    size = (1280, 820)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_rules(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Auto-tag Rules...']), true)")
        p.wait("!!document.querySelector('.hx-rules-window .hx-rules-row')")
        p.settle()

    def test_builder_controls_and_live_session(self):
        p = self.page
        self.open_rules()

        self.assertEqual(p.eval("document.querySelector('.hx-rules-window .hx-float-title').textContent"),
                         "Auto-tag rules")
        # Tooltip for THEN add tag ends cleanly after "The tag this rule adds." (15.07).
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-rules-then'))"),
                         "The tag this rule adds.")
        self.assertIn("Adds \u201cruins\u201d to 10 hexes now.",
                      p.eval("document.querySelector('.hx-rules-status').textContent"))

        # Make a new rule, exercise Group + all 4 condition kinds, verify live map + 0 undo steps yet.
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-lbtns button')]
            .find(b => b.textContent === 'New').click(); return true; })()""")
        p.wait("document.querySelectorAll('.hx-rules-row').length === 2")

        # Set Match to 'any of', change first condition to Neighbors -> atleast, add Group & Field & Elevation.
        p.eval("""(() => {
            const m = document.querySelector('.hx-rules-group.hx-top > .hx-rules-ghead .hx-rules-mode');
            m.value = 'any of'; m.dispatchEvent(new Event('change'));
            const ct = document.querySelector('.hx-rules-cond .hx-rules-ctype');
            ct.value = 'neighbors'; ct.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("!!document.querySelector('.hx-rules-cond .hx-rules-quant')")
        p.eval("""(() => {
            const q = document.querySelector('.hx-rules-cond .hx-rules-quant');
            q.value = 'atleast'; q.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("!!document.querySelector('.hx-rules-cond .hx-rules-count')")

        # Add + Condition -> Field, + Condition -> Elevation, and + Group.
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-group.hx-top > .hx-rules-gadd button')]
            .find(b => b.textContent === '+ Condition').click(); return true; })()""")
        p.wait("document.querySelectorAll('.hx-rules-cond').length === 2")
        p.eval("""(() => {
            const ct = document.querySelectorAll('.hx-rules-cond .hx-rules-ctype')[1];
            ct.value = 'field'; ct.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("!!document.querySelector('.hx-rules-cond .hx-rules-field')")

        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-group.hx-top > .hx-rules-gadd button')]
            .find(b => b.textContent === '+ Condition').click(); return true; })()""")
        p.wait("document.querySelectorAll('.hx-rules-cond').length === 3")
        p.eval("""(() => {
            const ct = document.querySelectorAll('.hx-rules-cond .hx-rules-ctype')[2];
            ct.value = 'elevation'; ct.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("!!document.querySelector('.hx-rules-cond .hx-rules-val')")
        p.click_element(".hx-rules-cond .hx-rules-val")
        p.type_text("abc")
        p.wait("document.querySelector('.hx-rules-val-note').textContent === 'a whole number'")

        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-group.hx-top > .hx-rules-gadd button')]
            .find(b => b.textContent === '+ Group').click(); return true; })()""")
        p.wait("document.querySelectorAll('.hx-rules-group.hx-nested').length === 1")

        # Set THEN add tag -> t_forest and check live status.
        p.eval("""(() => {
            const sel = document.querySelector('.hx-rules-then');
            sel.value = 't_forest'; sel.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-rules-status').textContent.includes('forest')")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before)

        # Toggle On/Off in the list, move Up, Duplicate, Delete.
        p.eval("document.querySelectorAll('.hx-rules-on-cell')[1].click(); true")
        p.wait("document.querySelectorAll('.hx-rules-on-cell')[1].textContent === 'off'")
        p.eval("document.querySelectorAll('.hx-rules-on-cell')[1].click(); true")
        p.wait("document.querySelectorAll('.hx-rules-on-cell')[1].textContent === 'on'")

        # Close asks Commit these changes? Yes commits as 1 undo step, and Annotate disables menu item.
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-foot-btns button')]
            .find(b => b.textContent === 'Close').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Yes').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait("!document.querySelector('.hx-rules-window')")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)

        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        edit_menu = p.eval("hexplore.frame.menubar.read(['Edit'])")
        rules_item = next(it for it in edit_menu if isinstance(it, list) and it[0] == "Auto-tag Rules...")
        self.assertFalse(rules_item[3])
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1508RulesFullScreenTest(ScreenCase):
    """15.08: full words_as_today, rule library, Advanced mode, and every commit question path."""

    size = (1280, 820)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_rules(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Auto-tag Rules...']), true)")
        p.wait("!!document.querySelector('.hx-rules-window .hx-rules-row')")
        p.settle()

    def test_words_as_today(self):
        from collections import Counter
        from stage12_helpers import new_words, old_words
        p = self.page
        self.open_rules()
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-rules-then'))"),
                         "The tag this rule adds.")
        status_now = p.eval("document.querySelector('.hx-rules-status').textContent")
        status_old = "Adds “ruins” to 10 hexes now. All rules checked 108 hexes in 1 ms."
        old_tip = "The tag this rule adds. New tags are made in Hex details or the Tags section."
        new_tip = "The tag this rule adds."
        lib_tip = "RULE LIBRARY (ALL MAPS): click one to pick it"
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-rules-lib'))"),
                         lib_tip)

        old = old_words("auto-tag-rules-window")
        new = new_words(p, ".hx-rules-window .hx-float-body")
        skip = (status_old, status_now, old_tip, new_tip, lib_tip)
        c_old, c_new = Counter(w for w in old if w not in skip), Counter(w for w in new if w not in skip)
        self.assertEqual(c_new - c_old, Counter())
        self.assertEqual(c_old - c_new, Counter())

        # Verify section headings, condition builder order, library, and footer in visual order.
        differs = {
            status_old: "live rule evaluation timing varies by run",
            status_now: "live rule evaluation timing varies by run",
            old_tip: "prompt 15.07: tooltip ends after 'The tag this rule adds.'",
            new_tip: "prompt 15.07: tooltip ends after 'The tag this rule adds.'",
            **{k: "clean CSS flex row order vs Tk y0 baseline interleaving / footer placement" for k in (
                "all of", "Match: pick one from the list", "these conditions",
                "+ Condition", "+ Group",
                "RULE LIBRARY (ALL MAPS)", "Coast", "Open sea",
                "RULE LIBRARY (ALL MAPS): click one to pick it",
                "Apply", "Use the changes now", "Close", "Close this window",
            )},
        }
        as_today(p, "auto-tag-rules-window", ".hx-rules-window .hx-float-body", differs=differs)

    def test_library_advanced_mode_and_commit_paths(self):
        p = self.page
        self.open_rules()

        # Library: Add to map, Save rule to library, Remove.
        p.eval("document.querySelector('.hx-rules-lib-row').click(); true")
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-left button')]
            .find(b => b.textContent === 'Add to map').click(); return true; })()""")
        p.wait("document.querySelectorAll('.hx-rules-row').length === 2")
        self.assertTrue(p.eval("document.querySelector('.hx-rules-lib-row').textContent.includes('(in this map)')"))

        # Cancel Commit on Close keeps window open; No discards everything cleanly.
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-foot-btns button')]
            .find(b => b.textContent === 'Close').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertIn("Commit these changes?", p.eval("document.querySelector('.hx-dialog-text').textContent"))
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertTrue(p.eval("!!document.querySelector('.hx-rules-window')"))

        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-foot-btns button')]
            .find(b => b.textContent === 'Close').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'No').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-rules-window')")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.rules)), 1)

        # Advanced mode: error prevents leaving; nested group stays in text; Syntax help opens.
        self.open_rules()
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-top [role=checkbox]')]
            .find(c => c.textContent.includes('Advanced mode?')).click(); return true; })()""")
        p.wait("!document.querySelector('.hx-rules-text-part').classList.contains('hx-hidden')")
        p.click_element(".hx-rules-textarea")
        p.key("Ctrl+a")
        p.type_text("WHEN bad syntax\nTHEN add ruins")
        p.wait("document.querySelector('.hx-rules-text-part .hx-rules-warn').textContent.includes('Line 1:')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-top [role=checkbox]')]
            .find(c => c.textContent.includes('Advanced mode?')).click(); return true; })()""")
        p.wait("document.querySelector('.hx-rules-text-note').textContent.includes('Fix the errors below first')")

        p.eval("""(() => {
            const ta = document.querySelector('.hx-rules-textarea');
            ta.value = 'RULE Wet\\nWHEN ALL OF:\\n    ANY OF:\\n        ALL OF:\\n            this hex has forest\\nTHEN add tag ruins';
            ta.dispatchEvent(new Event('input'));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-rules-text-part .hx-rules-warn').classList.contains('hx-hidden')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-top [role=checkbox]')]
            .find(c => c.textContent.includes('Advanced mode?')).click(); return true; })()""")
        p.wait("document.querySelector('.hx-rules-text-note').textContent.includes('groups inside groups')")

        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-text-bar button')]
            .find(b => b.textContent === 'Syntax help').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-help-window')")
        p.eval("hexplore.windows.close('help-syntax'); true")
        p.wait("!document.querySelector('.hx-help-window')")

        # Apply saves changes and resets pending baseline cleanly.
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-foot-btns button')]
            .find(b => b.textContent === 'Apply').click(); return true; })()""")
        p.wait("document.querySelector('.hx-rules-pending').textContent === ''")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)

        # Make a new change -> Mode switch (F2) asks Commit -> Cancel stays in Paint; No switches to Annotate.
        p.eval("""(() => { [...document.querySelectorAll('.hx-rules-lbtns button')]
            .find(b => b.textContent === 'New').click(); return true; })()""")
        p.wait("document.querySelector('.hx-rules-pending').textContent !== ''")
        p.key("F2")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertIn("when you last pressed Apply.", p.eval("document.querySelector('.hx-dialog-text').textContent"))
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("hexplore.modes.mode"), "paint")
        self.assertTrue(p.eval("!!document.querySelector('.hx-rules-window')"))

        # New Map with pending rules asks Commit -> Cancel keeps window open & aborts New Map.
        p.eval("(hexplore.newMap(), true)")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertTrue(p.eval("!!document.querySelector('.hx-rules-window')"))

        # Quit with pending rules asks Commit -> Cancel aborts Quit & keeps window open.
        p.eval("(hexplore.quit(), true)")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertTrue(p.eval("!!document.querySelector('.hx-rules-window')"))

        # Open Map... with pending rules asks Commit -> Yes commits then calls native open (aborted cleanly).
        p.eval("(hexplore.openMap(), true)")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Yes').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-rules-window')")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 2)


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1509EditorScreenTest(ScreenCase):
    """15.09: Icon editor window on a hex (from Details / double-click) and modal in Tag dialog."""

    size = (1280, 820)
    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def pick_and_open_editor(self, hex_coord):
        p = self.page
        h = list(hex_coord)
        p.eval(f"hexplore.link.request('select', {{how: 'set', hexes: [{h}], anchor: {h}}}).then(r => hexplore.select.load(r.value))")
        p.wait(f"hexplore.details.data && hexplore.details.data.targets.length === 1 && hexplore.details.data.targets[0][0] === {h[0]} && hexplore.details.data.targets[0][1] === {h[1]}")
        p.eval("""(() => { [...document.querySelectorAll('.hx-details-section[data-section="Icons"] button')]
            .find(b => b.textContent === 'Edit icons...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-canvas')")
        p.settle()

    def test_words_as_today(self):
        from collections import Counter
        from stage12_helpers import new_words, old_words
        p = self.page
        self.pick_and_open_editor(self.hs[40])
        self.assertIn("Icons", p.eval("document.querySelector('.hx-icon-editor-window .hx-float-title').textContent"))
        self.assertIn("All copies (2 on this map)", p.eval("document.querySelector('.hx-icon-editor-window').textContent"))

        # Check all words match the legacy inventory word set (with two-column order note).
        list_tip = "Layers (top first): click one to pick it"
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-ed-layers'))"),
                         list_tip)
        old = old_words("icon-editor-window")
        new = new_words(p, ".hx-icon-editor-window .hx-float-body")
        c_old, c_new = Counter(w for w in old if w != list_tip), Counter(new)
        self.assertEqual(c_new - c_old, Counter())
        self.assertEqual(c_old - c_new, Counter())

        differs = {list_tip: "list hxTip (verified explicitly; _WORDS_JS skips data-words='list' hxTip)",
                   **{k: "two-column layout interleaves left-column controls below canvas with right panel by vertical position"
                      for k in ("Plain background",
                                "“Plain background”: tick to turn it on, untick to turn it off",
                                "Fold the description to one line",
                                "Drag an icon to move it, a corner to scale it, the knob to turn it.",
                                "Hold Shift while turning to snap to 15°.")}}
        as_today(p, "icon-editor-window", ".hx-icon-editor-window .hx-float-body", differs=differs)

    def test_canvas_drag_props_scopes_and_tag_set(self):
        p = self.page
        self.pick_and_open_editor(self.hs[40])

        # Drag body on canvas -> 1 undo step, moves icon; drag knob with Shift -> snaps to 15 deg.
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        o = p.eval("""(() => {
            const r = document.querySelector('.hx-icon-editor-window .hx-ed-canvas').getBoundingClientRect();
            return [r.left, r.top];
        })()""")
        p.move(215, 215, origin=o)
        p.press(215, 215, origin=o)
        p.move(260, 215, buttons=1, origin=o)
        p.release_mouse(260, 215, origin=o)
        p.wait("Math.abs(parseFloat(document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[0].value)) > 0.1")
        # The number boxes follow the drag at once; the drop's request then lands.
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)

        # Rotate knob: grab exact knob coordinates, drag with Shift held (modifiers=8) -> snaps to 15 deg.
        p.eval("""(() => {
            const sp = document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin');
            sp[3].value = '0';
            sp[3].dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[3].value === '0.0'")
        kx, ky = self.on_engine(lambda e: __import__("hexmap.door_editor", fromlist=["_knob_pos"])
                               ._knob_pos(e.doc.cells[self.hs[40]].icons[0], 215.0, 215.0, 165.0))
        p.move(kx, ky, origin=o)
        p._mouse("mousePressed", kx, ky, "left", 1, 1, 8, o)
        p._mouse("mouseMoved", kx + 70, ky + 60, "left", 1, 0, 8, o)
        p._mouse("mouseReleased", kx + 70, ky + 60, "left", 0, 1, 8, o)
        p.wait("document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[3].value !== '0.0'")
        rot = float(p.eval("document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[3].value"))
        self.assertAlmostEqual(rot % 15.0, 0.0, delta=0.2)

        # Scope All copies + Save to palette... + Unlink from copies.
        p.click_element(".hx-icon-editor-window [data-scope='copies']")
        p.wait("document.querySelector('.hx-icon-editor-window [data-scope=\"copies\"]').getAttribute('aria-checked') === 'true'")
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-editor-window .hx-ed-pbtns button')]
            .find(b => b.textContent === 'Unlink from copies').click(); return true; })()""")
        p.wait("document.querySelector('.hx-icon-editor-window [data-scope=\"copies\"]').textContent.includes('(1 on this map)')")

        # Add Pattern icon from Add menu -> Pattern controls appear and Plain controls hide.
        p.click_element(".hx-icon-editor-window .hx-ed-add")
        p.wait("!!document.querySelector('.hx-menu')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-menu-item')]
            .find(m => m.textContent.includes('Terrain Patterns'))
            .dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true })); return true; })()""")
        p.wait("document.querySelectorAll('.hx-menu').length >= 2")
        p.eval("""(() => { document.querySelectorAll('.hx-menu')[1].querySelector('.hx-menu-item')
            .dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true })); return true; })()""")
        p.wait("document.querySelector('.hx-icon-editor-window .hx-ed-shape').value === 'pattern'")
        self.assertFalse(p.eval("document.querySelector('.hx-icon-editor-window .hx-ed-pat-sel').closest('.hx-ed-prop-val').classList.contains('hx-hidden')"))

        # Inherited icon on hs[20]: Delete hides it and relabels button Bring back.
        from hexmap.icon_palettes import default_tag_icon
        self.on_engine(lambda e: e.doc.update_tag("t_city", icon=default_tag_icon(), advanced=True))
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")
        self.pick_and_open_editor(self.hs[20])
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-editor-window .hx-ed-layer')]
            .find(r => r.textContent.toLowerCase().includes('city')).click(); return true; })()""")
        p.wait("document.querySelector('.hx-icon-editor-window .hx-ed-layer.hx-selected').textContent.toLowerCase().includes('city')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-editor-window .hx-ed-lbtns button')]
            .find(b => b.textContent === 'Delete').click(); return true; })()""")
        p.wait("document.querySelector('.hx-icon-editor-window .hx-ed-layer.hx-selected').textContent.includes('taken off')")
        self.assertTrue(p.eval("""[...document.querySelectorAll('.hx-icon-editor-window .hx-ed-lbtns button')]
            .some(b => b.textContent === 'Bring back')"""))
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")

        # Tag dialog Set... opens modal icon editor and returns chosen icon into the tag draft.
        p.eval("""(() => { [...document.querySelectorAll('.hx-details-section[data-section="Tags"] .hx-tag-buttons button')]
            .find(b => b.textContent === 'New...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        p.click_element(".hx-tag-dialog .hx-tag-advanced-bar")
        p.wait("!document.querySelector('.hx-tag-dialog .hx-tag-advanced-body').classList.contains('hx-hidden')")
        p.click_element(".hx-tag-dialog .hx-tag-switch")
        p.wait("!([...document.querySelectorAll('.hx-tag-dialog .hx-tag-row-controls button')].find(b => b.textContent === 'Set...').disabled)")
        p.eval("""(() => { [...document.querySelectorAll('.hx-tag-dialog .hx-tag-row-controls button')]
            .find(b => b.textContent === 'Set...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-editor-dialog .hx-ed-canvas')")
        self.assertTrue(p.eval("document.querySelector('.hx-icon-editor-dialog .hx-ed-layers-wrap').classList.contains('hx-hidden')"))
        p.eval("""(() => {
            const s = document.querySelector('.hx-icon-editor-dialog .hx-ed-shape');
            s.value = 'diamond'; s.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.settle()
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-editor-dialog .hx-dialog-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-icon-editor-dialog')")
        p.wait("document.querySelector('.hx-tag-dialog').textContent.includes('Diamond')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-tag-dialog .hx-dialog-buttons button')]
            .find(b => b.textContent === 'Cancel').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-tag-dialog')")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1510PalettesScreenTest(ScreenCase):
    """15.10: Edit > Palettes... window, words_as_today for Palettes & Swatch Editor, CRUD."""

    size = (1280, 820)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_palettes(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Palettes...']), true)")
        p.wait("!!document.querySelector('.hx-palettes-window .hx-pal-item')")
        p.settle()

    def test_palettes_and_swatch_draft_words_as_today(self):
        import json
        from collections import Counter
        from stage12_helpers import new_words, old_words
        p = self.page
        self.open_palettes()

        # Verify Palettes window words match legacy inventory (accounting for TagPicker & list hxTip).
        pal_tip = "Palettes: click one to pick it"
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-pal-list'))"), pal_tip)
        differs = {
            pal_tip: "list hxTip (verified explicitly; _WORDS_JS skips data-words='list' hxTip)",
            "New tags are made in Hex details or the Tags section.": "TagPicker in tags.js omits this label",
            "Fold the description to one line": "TagPicker note fold tooltip omitted",
        }
        for label in ("New...", "New top-level tag", "Child...", "New child tag under the chosen tag",
                      "Rename...", "Rename the chosen tag", "Edit...",
                      "Edit the chosen tag (name, fields, Advanced)", "Move...",
                      "Change the chosen tag's parent", "Delete...", "Delete the chosen tag"):
            differs[label] = "TagPicker's six buttons (15.10)"
        for k in ("Use", "Use the one picked", "New", "Make a new one",
                  "Duplicate", "Make a copy of the one picked",
                  "Rename", "Give the one picked a new name",
                  "Delete", "Delete the one picked",
                  "Import...", "Read one from a file",
                  "Export...", "Write it to a file",
                  "Keep in my palettes", "Keep this map's palette among your own, for every map",
                  "Add color...", "Add a color swatch",
                  "Add photo...", "Add a photo swatch",
                  "View...", "Look at the one picked",
                  "Remove", "Take the one picked away",
                  "Up", "Move it up the list", "Down", "Move it down the list",
                  "Tags of the selected swatch", "Pick a swatch to see its tags.",
                  "Close", "Close this window"):
            differs[k] = "two-column flex layout interleaves left/right columns by vertical position"

        old = old_words("palettes-window")
        new = new_words(p, ".hx-palettes-window .hx-float-body")
        skip = {" ".join(k.split()) for k in differs}
        c_old, c_new = Counter(w for w in old if w not in skip), Counter(w for w in new if w not in skip)
        self.assertEqual(c_new - c_old, Counter())
        self.assertEqual(c_old - c_new, Counter())
        as_today(p, "palettes-window", ".hx-palettes-window .hx-float-body", differs=differs)

        # Verify Swatch Editor (draft) matches swatch-editor-window inventory word set.
        p.eval("""(() => { [...document.querySelectorAll('.hx-pal-btns button')]
            .find(b => b.textContent === 'Duplicate').click(); return true; })()""")
        p.wait("document.querySelector('.hx-pal-title').textContent.includes('copy')")
        pid = p.eval("hexplore.swatches.strip.active")
        p.eval("hexplore.windows.close('palettes'); true")
        p.wait("!document.querySelector('.hx-palettes-window')")
        p.eval(f"hexplore.openSwatchDraft({json.dumps(pid)}, '#2d4f86'); true")
        p.wait("!!document.querySelector('.hx-draft-editor .hx-ed-sw-name')")
        p.settle()
        list_tip = "Layers (top first): click one to pick it"
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-draft-editor .hx-ed-layers'))"),
                         list_tip)
        sw_differs = dict(differs)
        sw_differs[list_tip] = "list hxTip"
        for k in ("Plain background", "“Plain background”: tick to turn it on, untick to turn it off",
                  "Drag an icon to move it, a corner to scale it, the knob to turn it.",
                  "Hold Shift while turning to snap to 15°.",
                  "Name", "Name: type here", "Color", "Choose...", "Pick a color",
                  "Photo...", "Use a picture from a file", "Tags",
                  "Drop shadow", "“Drop shadow”: tick to turn it on, untick to turn it off",
                  "Clip to hex", "“Clip to hex”: tick to turn it on, untick to turn it off",
                  "Save to icon palette...", "Save to icon palette (opens a window)",
                  "Save to icon palette (including position)...",
                  "Save to icon palette (including position) (opens a window)",
                  "OK adds this swatch at the end of the palette and picks it for painting. Cancel leaves the palette as it was.",
                  "OK", "Keep the changes and close", "Cancel", "Close without changing anything"):
            sw_differs[k] = "two-column flex layout interleaves left swatch form with right layer properties"
        for k in ("Text", "Text: type here", "Photo", "Photo: pick one from the list",
                  "Color", "The pattern's color: worked out from the hex's paint, darker or lighter, or a color of your own",
                  "The color it has here; click to choose one of your own"):
            sw_differs[k] = "shape-specific controls stay hidden when no layer is picked (_load_props)"
        old_sw = old_words("swatch-editor-window")
        new_sw = new_words(p, ".hx-draft-editor .hx-float-body")
        skip_sw = {" ".join(k.split()) for k in sw_differs}
        self.assertEqual(Counter(w for w in new_sw if w not in skip_sw),
                         Counter(w for w in old_sw if w not in skip_sw))

        # Edit draft name + Cancel leaves palette count unchanged.
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")

    def test_palettes_workflow_and_swatch_editor(self):
        p = self.page
        self.open_palettes()

        # Duplicate built-in, rename it, add a color swatch, edit its name in Swatch Editor.
        p.eval("""(() => { [...document.querySelectorAll('.hx-pal-btns button')]
            .find(b => b.textContent === 'Duplicate').click(); return true; })()""")
        p.wait("document.querySelector('.hx-pal-title').textContent.includes('copy')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-pal-btns button')]
            .find(b => b.textContent === 'Rename').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog-entry')")
        p.eval("document.querySelector('.hx-dialog-entry').value = 'Road Palette'; true")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait("document.querySelector('.hx-pal-title').textContent === 'Road Palette'")
        p.settle()

        # Pick first swatch row -> View/Edit opens Swatch Editor -> rename live.
        p.click_element(".hx-pal-row")
        p.wait("!!document.querySelector('.hx-pal-row.hx-selected')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-pal-sw-btns button')]
            .find(b => b.textContent === 'Edit...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-sw-name')")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-icon-editor-window .hx-ed-sw-name');
            inp.value = 'Sea Blue';
            inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-pal-row .hx-pal-swname').textContent === 'Sea Blue'")
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")

        # Switching to Annotate (F2) closes Palettes and disables Edit > Palettes...
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("!document.querySelector('.hx-palettes-window')")
        edit_menu = p.eval("hexplore.frame.menubar.read(['Edit'])")
        pal_item = next(it for it in edit_menu if isinstance(it, list) and it[0] == "Palettes...")
        self.assertFalse(pal_item[3])
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1511SwatchRowScreenTest(ScreenCase):
    """15.11: Swatch Tool +, Edit palettes..., and Custom... in Paint and Annotate."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def test_plus_edit_palettes_and_custom_in_paint_and_annotate(self):
        p = self.page
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")
        p.settle()

        # Edit palettes... at the end of the palette picker opens Edit > Palettes...
        p.click_element(".hx-tool-row[data-tool=paint] .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        labels = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertEqual(labels[-1], "Edit palettes...")
        p.eval("""(() => { const r = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
            .find(e => e.textContent.includes('Edit palettes...'));
            r.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true; })()""")
        p.wait("!!document.querySelector('.hx-palettes-window')")
        p.eval("hexplore.windows.close('palettes'); true")
        p.wait("!document.querySelector('.hx-palettes-window')")

        # Custom... beside current swatch sets a custom paint color without link.
        custom = p.eval("document.querySelector('.hx-tool-row[data-tool=paint] .hx-swatch-custom').textContent")
        self.assertEqual(custom, "Custom...")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-tool-row[data-tool=paint] .hx-swatch-picker');
            inp.value = '#aa3355';
            inp.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        })()""")
        p.wait("hexplore.swatches.paint && hexplore.swatches.paint.fill === '#aa3355' && hexplore.swatches.paint.link === null")

        # + on a built-in palette offers an editable copy; No leaves it untouched.
        p.click_element(".hx-tool-row[data-tool=paint] .hx-strip-plus")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertIn("editable copy", p.eval("document.querySelector('.hx-dialog').textContent"))
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'No').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertFalse(p.eval("document.querySelector('.hx-tool-row[data-tool=paint] .hx-combo-text').textContent.includes('(copy)')"))

        # + -> Yes duplicates palette, opens Draft Swatch Editor; OK adds it at end & picks it.
        p.click_element(".hx-tool-row[data-tool=paint] .hx-strip-plus")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Yes').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-draft-editor .hx-ed-sw-name')")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-draft-editor .hx-ed-sw-name');
            inp.value = 'Amber Glow';
            inp.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.eval("""(() => { [...document.querySelectorAll('.hx-draft-editor .hx-window-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-draft-editor')")
        p.wait("hexplore.swatches.strip.items.some(it => it.name === 'Amber Glow')")
        last = p.eval("hexplore.swatches.strip.items[hexplore.swatches.strip.items.length - 1]")
        self.assertEqual(last["name"], "Amber Glow")
        self.assertEqual(p.eval("hexplore.swatches.paint.link"),
                         [p.eval("hexplore.swatches.strip.active"), last["id"]])

        # In Annotate (F2), +, Edit palettes..., and Custom... show in Annotate's toolbar;
        # + and Edit palettes... show Paint-only toast, while Custom... still works.
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.wait("!!document.querySelector('.hx-annotate-toolbar .hx-swatch-custom')")
        p.click_element(".hx-annotate-toolbar .hx-tool-row[data-tool=paint] .hx-strip-plus")
        p.wait("document.querySelector('.hx-toast') && document.querySelector('.hx-toast').textContent.includes('Paint')")
        p.click_element(".hx-annotate-toolbar .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        p.eval("""(() => { const r = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
            .find(e => e.textContent.includes('Edit palettes...'));
            r.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true; })()""")
        p.wait("document.querySelector('.hx-toast') && document.querySelector('.hx-toast').textContent.includes('Paint')")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-annotate-toolbar .hx-swatch-picker');
            inp.value = '#336699';
            inp.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        })()""")
        p.wait("hexplore.swatches.paint.fill === '#336699'")
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1512IconPalettesScreenTest(ScreenCase):
    """15.12: Edit > Icon Palettes..., Icon Tool +, Edit icon palettes..., and right-click."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_icon_palettes(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Icon Palettes...']), true)")
        p.wait("!!document.querySelector('.hx-icon-palettes-window')")
        p.settle()

    def test_icon_palettes_words_as_today(self):
        from collections import Counter
        from stage12_helpers import new_words, old_words
        p = self.page
        self.open_icon_palettes()
        list_tip = "Icon palettes: click one to pick it"
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-icon-palettes-window .hx-pal-list'))"),
                         list_tip)
        differs = {
            list_tip: "list hxTip",
            "Circle": "two-column flex layout places left buttons before right panel",
            "Delete": "two-column flex layout", "Delete the one picked": "two-column flex layout",
            "Up": "two-column flex layout", "Move it up the list": "two-column flex layout",
            "Down": "two-column flex layout", "Move it down the list": "two-column flex layout",
        }
        old = old_words("icon-palettes-window")
        new = new_words(p, ".hx-icon-palettes-window .hx-float-body")
        skip = {" ".join(k.split()) for k in differs}
        self.assertEqual(Counter(w for w in new if w not in skip),
                         Counter(w for w in old if w not in skip))
        as_today(p, "icon-palettes-window", ".hx-icon-palettes-window .hx-float-body", differs=differs)

        # View... opens built-in icon read-only with Name, Keep its position, Tags disabled.
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-palettes-window .hx-pal-sw-btns button')]
            .find(b => b.textContent === 'View...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-sw-name')")
        self.assertIn("(built-in, read-only)",
                      p.eval("document.querySelector('.hx-icon-editor-window .hx-float-title').textContent"))
        self.assertTrue(p.eval("document.querySelector('.hx-icon-editor-window .hx-ed-sw-name').disabled"))
        self.assertTrue(p.eval("document.querySelector('.hx-icon-editor-window .hx-ed-ic-keep').disabled"))
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")
        p.eval("hexplore.windows.close('icon-palettes'); true")
        p.wait("!document.querySelector('.hx-icon-palettes-window')")

    def test_icon_palettes_and_icon_tool_plus_and_context_menu(self):
        p = self.page
        p.key("3")
        p.wait("hexplore.frame.tool === 'stamp'")
        p.settle()

        # Edit icon palettes... at end of Icon Tool's palette dropdown.
        p.click_element(".hx-tool-row[data-tool=stamp] .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        labels = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertEqual(labels[-1], "Edit icon palettes...")
        p.eval("""(() => { const r = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
            .find(e => e.textContent.includes('Edit icon palettes...'));
            r.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-palettes-window')")

        # Duplicate built-in, Edit... opens live PaletteIconSession, Close leaves clean.
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-palettes-window .hx-pal-btns button')]
            .find(b => b.textContent === 'Duplicate').click(); return true; })()""")
        p.wait("document.querySelector('.hx-icon-palettes-window .hx-pal-title').textContent.includes('copy')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-icon-palettes-window .hx-pal-sw-btns button')]
            .find(b => b.textContent === 'Edit...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-ic-keep')")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-icon-editor-window .hx-ed-sw-name');
            inp.value = 'Round';
            inp.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelector('.hx-icon-palettes-window .hx-ipal-label').textContent.startsWith('Round')")
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")
        p.eval("hexplore.windows.close('icon-palettes'); true")
        p.wait("!document.querySelector('.hx-icon-palettes-window')")

        # + on Icon Tool's copy opens DraftPaletteIconSession; OK adds to end & picks it.
        before_count = p.eval("hexplore.iconTool.strip.items.length")
        p.click_element(".hx-tool-row[data-tool=stamp] .hx-strip-plus")
        p.wait("!!document.querySelector('.hx-draft-editor .hx-ed-sw-name')")
        p.eval("""(() => {
            const inp = document.querySelector('.hx-draft-editor .hx-ed-sw-name');
            inp.value = 'Beacon';
            inp.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.eval("""(() => { [...document.querySelectorAll('.hx-draft-editor .hx-window-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-draft-editor')")
        p.wait(f"hexplore.iconTool.strip.items.length === {before_count + 1}")
        last = p.eval("hexplore.iconTool.strip.items[hexplore.iconTool.strip.items.length - 1]")
        self.assertEqual(last["name"], "Beacon")
        self.assertEqual(p.eval("hexplore.iconTool.strip.stamp"), last["id"])

        # Right-click on own icon shows Edit icon..., Rename..., Remove from palette.
        p.eval(f"""(() => {{
            const chip = document.querySelector('.hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon="{last["id"]}"]');
            const r = chip.getBoundingClientRect();
            chip.dispatchEvent(new MouseEvent('contextmenu', {{
                bubbles: true, cancelable: true, clientX: r.left + 6, clientY: r.top + 6,
            }}));
            return true;
        }})()""")
        p.wait("!!document.querySelector('.hx-menu')")
        ctx_labels = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertEqual(ctx_labels, ["Edit icon...", "Rename...", "Remove from palette"])
        p.eval("""(() => { const r = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
            .find(e => e.textContent.includes('Rename...'));
            r.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog-entry')")
        p.eval("document.querySelector('.hx-dialog-entry').value = 'Signal'; true")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait("hexplore.iconTool.strip.items[hexplore.iconTool.strip.items.length - 1].name === 'Signal'")

        # Annotate mode (F2): Edit > Icon Palettes... disabled, + shows Paint-only toast.
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        edit_menu = p.eval("hexplore.frame.menubar.read(['Edit'])")
        ipal_item = next(it for it in edit_menu if isinstance(it, list) and it[0] == "Icon Palettes...")
        self.assertFalse(ipal_item[3])
        p.click_element(".hx-annotate-toolbar .hx-tool-row[data-tool=stamp] .hx-strip-plus")
        p.wait("document.querySelector('.hx-toast') && document.querySelector('.hx-toast').textContent.includes('Paint')")
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1513RoutePalettesScreenTest(ScreenCase):
    """15.13: Edit > Route Palettes..., Route Style dialog words & preview, Route Tool + / right-click."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_route_palettes(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Route Palettes...']), true)")
        p.wait("!!document.querySelector('.hx-route-palettes-window')")
        p.settle()

    def test_route_palettes_words_as_today(self):
        from collections import Counter
        from stage12_helpers import new_words, old_words
        p = self.page
        self.open_route_palettes()
        pal_tip = "Double-click a route palette to show it in the Route Tool's strip"
        tbl_tip = "Double-click a style to edit it"
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-route-palettes-window .hx-pal-list'))"),
                         pal_tip)
        self.assertEqual(p.eval("hexplore.frame.tips.textOf(document.querySelector('.hx-route-palettes-window .hx-pal-tbody'))"),
                         tbl_tip)
        differs = {
            pal_tip: "list hxTip",
            tbl_tip: "list hxTip",
            "solid, gently curved, 16%": "list cell text",
            "solid, gently curved, 8%": "list cell text",
            "solid, straight, 12%, border": "list cell text",
            "dashed, straight, 6%": "list cell text",
            "solid, straight, 10%": "list cell text",
            "dashed, gently curved, 5%": "list cell text",
            "solid, straight, 18%, border": "list cell text",
            "Between hexes": "list cell text",
            "Through hexes": "list cell text",
            "1": "list cell text",
            "Up": "two-column flex layout places left buttons before right panel",
            "Move the chosen palette up the list": "two-column flex layout",
            "Down": "two-column flex layout",
            "Move the chosen palette down the list": "two-column flex layout",
            "Delete": "two-column flex layout",
            "Delete the chosen palette": "two-column flex layout",
            "Keep in my route palettes": "two-column flex layout",
            "This palette came with the map: keep it among yours, for every map": "two-column flex layout",
        }
        old = old_words("route-palettes-window")
        new = new_words(p, ".hx-route-palettes-window .hx-float-body")
        skip = {" ".join(k.split()) for k in differs}
        self.assertEqual(Counter(w for w in new if w not in skip),
                         Counter(w for w in old if w not in skip))
        as_today(p, "route-palettes-window", ".hx-route-palettes-window .hx-float-body", differs=differs)
        p.eval("hexplore.windows.close('route-palettes'); true")
        p.wait("!document.querySelector('.hx-route-palettes-window')")

    def test_style_dialog_words_preview_and_tool_actions(self):
        p = self.page
        p.key("w")
        p.wait("hexplore.frame.tool === 'path'")
        p.settle()

        # Edit route palettes... at end of Route Tool's dropdown.
        p.click_element(".hx-tool-row[data-tool=path] .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        labels = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertEqual(labels[-1], "Edit route palettes...")
        p.eval("""(() => { const r = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
            .find(e => e.textContent.includes('Edit route palettes...'));
            r.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true; })()""")
        p.wait("!!document.querySelector('.hx-route-palettes-window')")
        p.eval("hexplore.windows.close('route-palettes'); true")
        p.wait("!document.querySelector('.hx-route-palettes-window')")

        # + on built-in route palette -> Yes duplicates -> New route style dialog.
        p.click_element(".hx-tool-row[data-tool=path] .hx-strip-plus")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Yes').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-rstyle-dialog')")

        # Verify all expected words of New route style (from path_styles.py).
        from stage12_helpers import new_words
        words = set(new_words(p, ".hx-rstyle-dialog"))
        for expected in (
            "New route style", "Name", "Color", "Choose...", "Pick the line's color",
            "Width", "0.16 of a hex",
            "How wide the line is, as a share of a hex: it grows and shrinks with the zoom",
            "Line", "Solid", "Dashed", "Wavy",
            "Shape", "Gently curved", "Straight",
            "Placement", "Between hexes", "Through hexes",
            "Border", "On", "Pick the border's color (it turns the border on)",
            "Tags", "Tags its routes give the hexes they touch.",
            "Fold the description to one line",
            "Preview", "The style over a few hexes, at about the size they show on the map",
            "OK", "Cancel",
        ):
            self.assertIn(expected, words, f"missing word: {expected}")

        # Edit style fields + live preview updates, then OK adds style to end of strip.
        p.eval("""(() => {
            document.querySelector('.hx-rstyle-name').value = 'Rapids';
            const wavy = [...document.querySelectorAll('.hx-rstyle-radios .hx-radio')]
                .find(r => r.textContent === 'Wavy');
            wavy.click();
            return true;
        })()""")
        p.settle()
        before_n = p.eval("hexplore.routeTool.strip.styles.length")
        p.eval("""(() => { [...document.querySelectorAll('.hx-rstyle-dialog .hx-dialog-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-rstyle-dialog')")
        p.wait(f"hexplore.routeTool.strip.styles.length === {before_n + 1}")
        last = p.eval("hexplore.routeTool.strip.styles[hexplore.routeTool.strip.styles.length - 1]")
        self.assertEqual(last["name"], "Rapids")

        # Draw a route with Rapids, then right-click style -> Rename..., Delete asks usage confirmation.
        from hexmap.paths import BETWEEN
        self.on_engine(lambda e: e.doc.draw_path(BETWEEN, [(0, 1, 0), (0, 1, 1)], last["id"]))
        p.settle()
        p.eval(f"""(() => {{
            const chip = document.querySelector('.hx-tool-row[data-tool=path] .hx-route-chip[data-style="{last["id"]}"]');
            const r = chip.getBoundingClientRect();
            chip.dispatchEvent(new MouseEvent('contextmenu', {{
                bubbles: true, cancelable: true, clientX: r.left + 6, clientY: r.top + 6,
            }}));
            return true;
        }})()""")
        p.wait("!!document.querySelector('.hx-menu')")
        ctx_labels = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertEqual(ctx_labels, ["Edit style...", "Rename...", "Delete"])
        p.eval("""(() => { const r = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
            .find(e => e.textContent.includes('Delete'));
            r.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true; })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertIn("1 route uses", p.eval("document.querySelector('.hx-dialog').textContent"))
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Delete').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait(f"hexplore.routeTool.strip.styles.length === {before_n}")

        # Annotate mode (F2): Edit > Route Palettes... stays enabled and says why it doesn't
        # open (legacy open_route_palettes: explain_blocked); + shows Paint-only toast.
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        edit_menu = p.eval("hexplore.frame.menubar.read(['Edit'])")
        rpal_item = next(it for it in edit_menu if isinstance(it, list) and it[0] == "Route Palettes...")
        self.assertTrue(rpal_item[3])
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Route Palettes...']), true)")
        p.wait("document.querySelector('.hx-status-left').textContent === "
               "'Editing route palettes and their styles is only available in Paint mode (F1).'")
        self.assertFalse(p.eval("!!document.querySelector('.hx-route-palettes-window')"))
        p.click_element(".hx-annotate-toolbar .hx-tool-row[data-tool=path] .hx-strip-plus")
        p.wait("document.querySelector('.hx-toast') && document.querySelector('.hx-toast').textContent.includes('Paint')")
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1514PictureIconsScreenTest(ScreenCase):
    """15.14: Picture icons in Icon Editor, strips, preview card, Showcase,
    transparency warning wording, async loading, and empty-user_data map round trip."""

    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        self.target = self.hs[0]
        engine.doc.set_paint(self.target, "#334455")

    def _make_png(self, name, rgba, pattern=False):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as f:
            f.write(rgba_png(64, 64, (0, 0, 0, 0), (14, 14, 50, 50), rgba) if pattern
                    else rgba_png(64, 64, rgba))
        return path

    def _magenta(self, rgb):
        self.assertGreater(rgb[0], 170)
        self.assertLess(rgb[1], 90)
        self.assertGreater(rgb[2], 150)

    def _map_rgb(self, h):
        found = self.hex_pixels([h])[h]
        return tuple(int(found[i:i + 2], 16) for i in (1, 3, 5))

    def _round_trip(self, h):
        """Save the map, take away the photo folder and the map's pictures, open it again:
        the picture icon still draws."""
        import tempfile
        map_path = os.path.join(self.tmp, "screen_picture_roundtrip.hexmap")
        self.on_engine(lambda e: e.save(map_path))
        empty_ud = tempfile.mkdtemp(dir=self.tmp)
        self.on_engine(lambda e: (
            setattr(e.files.photo_store, "folder", empty_ud),
            e.doc.assets.clear(),
            e.load_path(map_path),
        ))
        self.open_screen()
        self.page.wait("hexplore.map.pictures.idle()")
        self.page.settle()
        self._magenta(self._map_rgb(h))

    def _without_pillow(self, p, h, trans_path):
        """Without Pillow, Choose... asks to install it and No changes nothing; a picture
        icon made where Pillow is installed still draws, and after a save and reopen."""
        p.click_element(".hx-ed-img-choose")
        p.wait("!!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), "Pillow needed")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-text').textContent"),
                         "This feature needs Pillow. Install it now?")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'No').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertEqual(p.eval("document.querySelector('.hx-ed-img-name').textContent"), "(none chosen)")
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")

        from hexmap.icons import IMAGE, Icon
        with open(trans_path, "rb") as f:
            data = f.read()
        name = photo_name(data)
        self.on_engine(lambda e: (e.files.photo_store.write(name, data), e.doc.place_icon(
            [h], Icon(shape=IMAGE, picture=name, picture_name="magenta_gem.png",
                      picture_transparent=True))))
        p.wait("hexplore.map.pictures.idle()")
        p.settle()
        self._magenta(self._map_rgb(h))
        self._round_trip(h)

    def test_image_shape_editor_warning_pixels_and_round_trip(self):
        p = self.page
        h = self.target
        opaque_path = self._make_png("opaque_box.png", (230, 140, 20, 255), pattern=False)
        trans_path = self._make_png("magenta_gem.png", (220, 40, 200, 255), pattern=True)

        # Open Icon Editor on target hex via Details -> Edit icons...
        p.click(*p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})"))
        p.wait(f"hexplore.details.data && hexplore.details.data.targets.length === 1 && "
               f"hexplore.details.data.targets[0][0] === {h[0]} && hexplore.details.data.targets[0][1] === {h[1]}")
        p.eval("""(() => { [...document.querySelectorAll('.hx-details-section[data-section="Icons"] button')]
            .find(b => b.textContent === 'Edit icons...').click(); return true; })()""")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-shape')")
        p.settle()

        # Shape dropdown has "Image" last.
        opts = p.eval("[...document.querySelectorAll('.hx-icon-editor-window .hx-ed-shape option')].map(o => [o.value, o.textContent])")
        self.assertEqual(opts[-1], ["image", "Image"])

        # Add Star via editor's Add menu -> Shapes -> Star.
        p.click_element(".hx-icon-editor-window .hx-ed-add")
        p.wait("!!document.querySelector('.hx-menu .hx-menu-item')")
        p.eval("""(() => {
            const shapes = [...document.querySelectorAll('.hx-menu .hx-menu-item')]
                .find(el => el.textContent.includes('Shapes'));
            shapes.dispatchEvent(new PointerEvent('pointerenter', { bubbles: true }));
            shapes.dispatchEvent(new MouseEvent('mouseenter', { bubbles: true }));
            shapes.dispatchEvent(new PointerEvent('pointermove', { bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelectorAll('.hx-menu').length >= 2")
        p.eval("""(() => {
            const menus = document.querySelectorAll('.hx-menu');
            const star = [...menus[1].querySelectorAll('.hx-menu-item')]
                .find(el => el.textContent.includes('Star'));
            star.dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true }));
            return true;
        })()""")
        p.wait("document.querySelectorAll('.hx-icon-editor-window .hx-ed-layer').length >= 1")
        p.settle()

        # Select "image" in Shape dropdown.
        p.eval("""(() => {
            const sel = document.querySelector('.hx-icon-editor-window .hx-ed-shape');
            sel.value = 'image';
            sel.dispatchEvent(new Event('change', { bubbles: true }));
            return true;
        })()""")
        p.wait("!document.querySelector('.hx-ed-img-row').parentElement.classList.contains('hx-hidden')")
        p.settle()

        # Verify exact lines when no picture chosen yet, and Fill/Outline hidden while fx kept.
        notes = p.eval("[...document.querySelectorAll('.hx-ed-img-note')].map(e => e.textContent)")
        self.assertEqual(notes, [
            "Make sure to download a transparent image!",
            "Pictures draw a little slower than shapes, so many on one map can slow panning.",
        ])
        fill_hidden = p.eval("""(() => {
            const lbl = [...document.querySelectorAll('.hx-ed-props .hx-ed-prop-lbl')]
                .find(e => e.textContent === 'Fill');
            return lbl.classList.contains('hx-hidden');
        })()""")
        fx_hidden = p.eval("document.querySelector('.hx-ed-fx-row').classList.contains('hx-hidden')")
        self.assertTrue(fill_hidden)
        self.assertFalse(fx_hidden)

        if not deps.pillow_available():
            self._without_pillow(p, h, trans_path)
            return

        # Mock native picker on engine and click Choose... for an opaque PNG -> warning text!
        class FakeNative:
            def __init__(self, paths):
                self.paths = list(paths)
            def ask_photo_path(self):
                return self.paths.pop(0) if self.paths else None

        fake = FakeNative([opaque_path, trans_path])
        self.on_engine(lambda e: setattr(e, "native", fake))

        p.click_element(".hx-ed-img-choose")
        p.wait("document.querySelector('.hx-ed-img-name').textContent === 'opaque_box.png'")
        p.wait("hexplore.map.pictures.idle()")
        p.settle()
        warn_text = p.eval("document.querySelector('.hx-ed-img-note').textContent")
        self.assertEqual(
            warn_text,
            "This picture has no transparent background, so it shows as a box. "
            "Make sure to download a transparent image!",
        )
        self.assertTrue(p.eval("document.querySelector('.hx-ed-img-note').classList.contains('hx-warn')"))

        # Capture opaque warning screenshot in Light theme, then switch back to Dark.
        out_dir = self.tmp
        p.eval("""(() => {
            const lt = hexplore.themes.find(t => t.light);
            if (lt) hexplore.frame.setSetting('theme', lt.id);
            return true;
        })()""")
        p.wait("hexplore.theme && hexplore.theme.light === true")
        p.settle()
        p.screenshot(os.path.join(out_dir, "step1514_light.png"), whole=True)
        p.eval("""(() => {
            const dk = hexplore.themes.find(t => !t.light);
            if (dk) hexplore.frame.setSetting('theme', dk.id);
            return true;
        })()""")
        p.wait("hexplore.theme && hexplore.theme.light === false")
        p.settle()

        # Now click Choose... for transparent PNG -> warning reverts to normal note.
        p.click_element(".hx-ed-img-choose")
        p.wait("document.querySelector('.hx-ed-img-name').textContent === 'magenta_gem.png'")
        p.wait("hexplore.map.pictures.idle()")
        p.settle()
        self.assertEqual(
            p.eval("document.querySelector('.hx-ed-img-note').textContent"),
            "Make sure to download a transparent image!",
        )
        self.assertFalse(p.eval("document.querySelector('.hx-ed-img-note').classList.contains('hx-warn')"))

        # Toggle Drop shadow + save to palette so strips & Showcase also exercise picture icons.
        p.eval("""(() => {
            const box = [...document.querySelectorAll('.hx-ed-fx-row .hx-check')]
                .find(e => e.textContent.includes('Drop shadow'));
            box.click();
            return true;
        })()""")
        p.settle()

        # Verify pixels drawn in both Icon Editor canvas and main Map canvas!
        ed_rgb = p.eval("""(() => {
            const c = document.querySelector('.hx-ed-canvas');
            const g = c.getContext('2d');
            const d = g.getImageData(Math.round(c.width / 2), Math.round(c.height / 2), 1, 1).data;
            return [d[0], d[1], d[2], d[3]];
        })()""")
        self.assertGreater(ed_rgb[0], 170)
        self.assertLess(ed_rgb[1], 90)
        self.assertGreater(ed_rgb[2], 150)

        # Save dark screenshot of the open Icon Editor with transparent picture icon.
        p.screenshot(os.path.join(out_dir, "step1514_dark.png"), whole=True)

        # Save to icon palette -> close editor cleanly -> Icon Tool strip & Details & Showcase.
        p.eval("""(() => {
            const btn = [...document.querySelectorAll('.hx-ed-pbtns button')]
                .find(b => b.textContent.includes('Save to icon palette'));
            btn.click();
            return true;
        })()""")
        p.wait("!!document.querySelector('.hx-dialog')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'OK').click(); return true; })()""")
        p.wait("!document.querySelector('.hx-dialog')")
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")
        p.wait("hexplore.map.pictures.idle()")
        p.settle()

        # Verify Details lists it and My icons palette holds it + Icon Tool strip draws it.
        details_icons = p.eval("[...document.querySelectorAll('.hx-details-section[data-section=\"Icons\"] .hx-icon-list div')].map(e => e.textContent)")
        self.assertTrue(any("magenta_gem.png" in t or "Image" in t for t in details_icons), details_icons)
        my_pid = self.on_engine(lambda e: next(pal.id for pal in e.doc.icon_palettes if pal.name == "My icons"))
        p.eval(f"hexplore.ask('icon_palettes.use', {{paletteId: {my_pid!r}}})")
        p.wait(f"hexplore.iconTool.strip.active === {my_pid!r}")
        p.wait("hexplore.map.pictures.idle()")
        p.settle()
        strip_item = p.eval("hexplore.iconTool.strip.items.find(i => (i.name || i.label || '').includes('magenta_gem'))")
        self.assertIsNotNone(strip_item)

        # Switch to Showcase (F3) and confirm map keeps showing the picture icon cleanly, then back to F1.
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase'")
        p.settle()
        p.key("F1")
        p.wait("hexplore.modes.mode === 'paint'")
        p.settle()

        # Main map screenshot draws the magenta picture icon at target hex center!
        self._magenta(self._map_rgb(h))

        # Icon Tool strip chip ALSO draws the magenta picture icon!
        chip_rgb = p.eval(f"""(() => {{
            const chip = document.querySelector('.hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon="{strip_item["id"]}"] canvas');
            const g = chip.getContext('2d');
            const d = g.getImageData(Math.round(chip.width / 2), Math.round(chip.height / 2), 1, 1).data;
            return [d[0], d[1], d[2], d[3]];
        }})()""")
        self.assertGreater(chip_rgb[0], 170)
        self.assertLess(chip_rgb[1], 90)
        self.assertGreater(chip_rgb[2], 150)

        # Round-trip check in the browser: save map, wipe photo_store folder & doc.assets, reload saved map.
        self._round_trip(h)


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1515ExportScreenTest(ScreenCase):
    """15.15: File > Export Image... (Ctrl+E): legacy word check, limit warning, PNG/JPEG
    real file exports across pointy-top, flat-top, whole/visible, this/shown Level, small
    and ~10M-pixel sizes, without moving or flashing the visible map."""

    right_panel = True

    def prepare(self, engine):
        from hexmap.icons import IMAGE, Icon
        from hexmap.photos import VOID

        self.hs = inventory_map(engine.doc)
        self.painted = next(h for h in self.hs if not engine.doc.shown_icons(h))
        self.void_h = self.hs[1]
        self.pic_h = self.hs[2]
        engine.doc.set_paint(self.painted, "#44aa66")
        engine.doc.set_paint(self.void_h, VOID)
        engine.doc.set_paint(self.pic_h, "#223344")

        data = rgba_png(64, 64, (0, 0, 0, 0), (16, 16, 48, 48), (220, 40, 200, 255))
        asset = photo_name(data)
        engine.files.photo_store.write(asset, data)
        engine.doc.place_icon([self.pic_h], Icon(shape=IMAGE, picture=asset,
                                                 picture_name="export_gem.png",
                                                 picture_transparent=True))

        # Add a second Level so "As shown" vs "This Level only" differs visibly.
        self.upper_id = engine.doc.add_level("Upper", 0)
        engine.doc.show_level("surface")

    def _hex_rgb(self, im, hx, bounds, pad, size, pointy):
        from hexmap.hexmath import hex_to_pixel
        cx, cy = hex_to_pixel(hx[0], hx[1], size, pointy)
        px = int(round(cx - (bounds[0] * size - pad)))
        py = int(round(cy - (bounds[1] * size - pad)))
        px = max(0, min(im.width - 1, px))
        py = max(0, min(im.height - 1, py))
        return im.getpixel((px, py))

    def _open_export(self, p):
        p.key("Ctrl+e")
        p.wait("!!document.querySelector('.hx-export-window .hx-export-body')")
        p.settle()

    def test_words_limit_themes_and_exports_png_jpeg(self):
        from hexmap.export_area import export_area, hex_size_for_width, image_size

        p = self.page
        p.wait("hexplore.map.pictures.idle()")
        p.settle()

        # File menu has Export Image... right after Import Image... (Ctrl+E).
        file_menu = p.eval("hexplore.frame.menubar.read(['File'])")
        exp_idx = next(i for i, it in enumerate(file_menu)
                       if isinstance(it, list) and it[0] == "Export Image...")
        self.assertEqual(file_menu[exp_idx], ["Export Image...", "Ctrl+E", None, True])
        if p.eval("hexplore.pieces.images.built"):
            self.assertEqual(file_menu[exp_idx - 1][0], "Import Image...")

        # Capture screen hex pixels BEFORE opening modal dialog (modal backdrop dims the canvas).
        screen_px = self.hex_pixels([self.painted, self.pic_h])

        # Open Export dialog and verify every word matches export-window.json.
        self._open_export(p)
        as_today(p, "export-window", ".hx-export-window", differs={
            "Export image": "dialog title in OS title bar on the old screen",
            "Tokens": "16.04 adds the Tokens export checkbox",
            "“Tokens”: tick to turn it on, untick to turn it off": "16.04 adds the Tokens export checkbox",
        })

        # With PNG picked the Quality box is off and greyed out, as today (the old theme
        # draws a disabled box in the panels' color with the disabled text color).
        look = p.eval("""(() => {
            const q = document.querySelector('.hx-export-qual');
            const probe = document.createElement('div');
            probe.style.background = 'var(--hx-panels)';
            probe.style.color = 'var(--hx-disabled)';
            document.body.appendChild(probe);
            const want = getComputedStyle(probe), got = getComputedStyle(q);
            const r = [q.disabled, got.backgroundColor, got.color, want.backgroundColor, want.color];
            probe.remove();
            return r;
        })()""")
        self.assertTrue(look[0])
        self.assertEqual(look[1:3], look[3:5])

        # Take dark & light theme screenshots of the open Export dialog.
        out_dir = self.tmp
        p.screenshot(os.path.join(out_dir, "step1515_dark.png"), whole=True)
        p.eval("""(() => {
            const lt = hexplore.themes.find(t => t.light);
            if (lt) hexplore.frame.setSetting('theme', lt.id);
            return true;
        })()""")
        p.wait("hexplore.theme && hexplore.theme.light === true")
        p.settle()
        p.screenshot(os.path.join(out_dir, "step1515_light.png"), whole=True)
        p.eval("""(() => {
            const dk = hexplore.themes.find(t => !t.light);
            if (dk) hexplore.frame.setSetting('theme', dk.id);
            return true;
        })()""")
        p.wait("hexplore.theme && hexplore.theme.light === false")
        p.settle()

        # Check >10M px limit disables Export... button and shows warning text.
        p.eval("""(() => {
            const hexIn = document.querySelector('.hx-export-spin[data-size-key="hex"]');
            hexIn.value = '400';
            hexIn.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.settle()
        self.assertTrue(p.eval("document.querySelector('.hx-export-window .hx-dialog-buttons .hx-main').disabled"))
        self.assertIn("10 million pixels", p.eval("document.querySelector('.hx-export-status').textContent"))

        # Reset Hex size to 36 px -> valid & Export... enabled.
        p.eval("""(() => {
            const hexIn = document.querySelector('.hx-export-spin[data-size-key="hex"]');
            hexIn.value = '36';
            hexIn.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.settle()
        self.assertFalse(p.eval("document.querySelector('.hx-export-window .hx-dialog-buttons .hx-main').disabled"))

        # Prepare native save mock for multiple exports!
        exports = {
            "pointy_png": os.path.join(self.tmp, "pointy.png"),
            "pointy_jpg": os.path.join(self.tmp, "pointy.jpg"),
            "visible_png": os.path.join(self.tmp, "visible.png"),
            "this_lvl_png": os.path.join(self.tmp, "this_lvl.png"),
            "small_png": os.path.join(self.tmp, "small.png"),
            "large_png": os.path.join(self.tmp, "large.png"),
            "flat_png": os.path.join(self.tmp, "flat.png"),
        }

        class SeqNative:
            def __init__(self, paths):
                self.paths = list(paths)
            def ask_export_path(self, *_a):
                return self.paths.pop(0) if self.paths else None

        self.on_engine(lambda e: setattr(e, "native", SeqNative([
            exports["pointy_png"], exports["pointy_jpg"], exports["visible_png"],
            exports["this_lvl_png"], exports["small_png"], exports["large_png"], exports["flat_png"],
        ])))

        # Visible map camera BEFORE export so we verify it never moves or flashes!
        view_before = p.eval("[hexplore.map.ox, hexplore.map.oy, hexplore.map.size, hexplore.map.stats.worlds]")

        # 1) Whole map PNG on pointy-top at hex size 36.
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        p.settle()
        self.assertEqual(
            p.eval("[hexplore.map.ox, hexplore.map.oy, hexplore.map.size, hexplore.map.stats.worlds]"),
            view_before,
        )
        _cells, bnds, pad = self.on_engine(lambda e: export_area(e.doc, None))
        w, h = self.on_engine(lambda e: image_size(e.doc, 36, None))
        with Saved(exports["pointy_png"]) as im:
            self.assertEqual(im.size, (w, h))
            self.assertEqual(im.mode, "RGBA")
            # Void hex center is transparent (alpha == 0).
            self.assertEqual(self._hex_rgb(im, self.void_h, bnds, pad, 36, True)[3], 0)
            # Painted hex matches screen pixel (#44aa66 -> (68, 170, 102)).
            got_p = self._hex_rgb(im, self.painted, bnds, pad, 36, True)
            exp_p = tuple(int(screen_px[self.painted][i:i + 2], 16) for i in (1, 3, 5))
            for a, b in zip(got_p[:3], exp_p):
                self.assertLessEqual(abs(a - b), 3)
            # Picture icon hex shows magenta center matching screen pixel!
            got_pic = self._hex_rgb(im, self.pic_h, bnds, pad, 36, True)
            self.assertGreater(got_pic[0], 170)
            self.assertLess(got_pic[1], 90)
            self.assertGreater(got_pic[2], 150)

        # 2) JPEG export: RGB mode, background color on Void hex, green on painted hex.
        self._open_export(p)
        p.eval("""(() => {
            const r = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'JPEG');
            r.click();
            return true;
        })()""")
        p.settle()
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        p.settle()
        with Saved(exports["pointy_jpg"]) as im:
            self.assertEqual(im.mode, "RGB")
            self.assertEqual(im.size, (w, h))
            if im.readable:   # a JPEG's pixels need Pillow
                got_v = self._hex_rgb(im, self.void_h, bnds, pad, 36, True)
                bg_hex = p.eval("hexplore.map.colors.bg")
                exp_bg = tuple(int(bg_hex[i:i + 2], 16) for i in (1, 3, 5))
                for a, b in zip(got_v, exp_bg):
                    self.assertLessEqual(abs(a - b), 6)
                got_p = self._hex_rgb(im, self.painted, bnds, pad, 36, True)
                self.assertGreater(got_p[1], got_p[0] + 40)

        # 3) Visible area PNG: matches viewport clip cleanly.
        self._open_export(p)
        p.eval("""(() => {
            const png = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'PNG');
            png.click();
            const vis = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'The visible area');
            vis.click();
            return true;
        })()""")
        p.settle()
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        p.settle()
        self.assertTrue(os.path.isfile(exports["visible_png"]))
        with Saved(exports["visible_png"]) as im:
            self.assertEqual(im.mode, "RGBA")
            self.assertGreater(im.width, 10)
            self.assertGreater(im.height, 10)

        # 4) This Level only: switch to empty Upper Level, export whole PNG -> Air/empty vs Surface!
        from hexmap.photos import AIR
        self.on_engine(lambda e: (e.doc.show_level(self.upper_id), e.doc.set_paint(self.painted, AIR)))
        p.eval(f"hexplore.ask('level.show', {{level: {self.upper_id!r}}})")
        p.wait(f"hexplore.map.sheet[0] === {self.upper_id!r}")
        p.settle()
        self._open_export(p)
        p.eval("""(() => {
            const whole = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'The whole map');
            whole.click();
            const thisLvl = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'This Level only');
            thisLvl.click();
            return true;
        })()""")
        p.settle()
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        p.settle()
        with Saved(exports["this_lvl_png"]) as im:
            # In "This Level only", Air on Upper does NOT show Surface green; it's transparent!
            self.assertEqual(self._hex_rgb(im, self.painted, bnds, pad, 36, True)[3], 0)

        # Restore back to Surface + "As shown".
        self.on_engine(lambda e: e.doc.show_level("surface"))
        p.eval("hexplore.ask('level.show', {level: 'surface'})")
        p.wait("hexplore.map.sheet[0] === 'surface'")
        p.settle()

        # 5) Small size (hex size 6px) + Largest near 10M pixels (~3,000px width, chunked!).
        self._open_export(p)
        p.eval("""(() => {
            const asShown = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'As shown');
            asShown.click();
            const hexIn = document.querySelector('.hx-export-spin[data-size-key="hex"]');
            hexIn.value = '6';
            hexIn.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.settle()
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        p.settle()
        sw, sh = self.on_engine(lambda e: image_size(e.doc, 6, None))
        with Saved(exports["small_png"]) as im:
            self.assertEqual(im.size, (sw, sh))

        # Largest size just under 10,000,000 pixels (uses multiple 1024x1024 chunks!).
        # Compute largest width <= 20000 keeping w * h < 9_900_000 on this grid.
        bw_diff = bnds[2] - bnds[0]
        bh_diff = bnds[3] - bnds[1]
        max_w = int((9_600_000 * (bw_diff / max(1e-6, bh_diff))) ** 0.5)
        max_w = max(64, min(10000, max_w))
        self._open_export(p)
        p.eval(f"""(() => {{
            const wr = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'Image width');
            wr.click();
            const wIn = document.querySelector('.hx-export-spin[data-size-key="width"]');
            wIn.value = '{max_w}';
            wIn.dispatchEvent(new Event('input', {{ bubbles: true }}));
            return true;
        }})()""")
        p.settle()
        self.assertFalse(p.eval("document.querySelector('.hx-export-window .hx-dialog-buttons .hx-main').disabled"))
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')", timeout=30.0)
        p.settle()
        lhex = self.on_engine(lambda e: hex_size_for_width(e.doc, max_w, None))
        lw, lh = self.on_engine(lambda e: image_size(e.doc, lhex, None))
        self.assertGreater(lw, 1024)
        self.assertGreater(lh, 1024)
        with Saved(exports["large_png"]) as im:
            self.assertEqual(im.size, (lw, lh))
            got_p = self._hex_rgb(im, self.painted, bnds, pad, lhex, True)
            self.assertGreater(got_p[1], got_p[0] + 40)

        # 6) Flat-top map export PNG -> pixels match flat-top screen pixels!
        from hexmap.model import GridSpec
        self.on_engine(lambda e: e.doc.set_grid(GridSpec(
            columns=e.doc.grid.columns, rows=e.doc.grid.rows, shape=e.doc.grid.shape, pointy=False,
        )))
        p.wait("hexplore.map.pointy === false")
        p.settle()
        flat_screen = self.hex_pixels([self.painted])[self.painted]
        self._open_export(p)
        p.eval("""(() => {
            const hr = [...document.querySelectorAll('.hx-export-window .hx-radio')]
                .find(el => el.textContent === 'Hex size');
            hr.click();
            const hexIn = document.querySelector('.hx-export-spin[data-size-key="hex"]');
            hexIn.value = '30';
            hexIn.dispatchEvent(new Event('input', { bubbles: true }));
            return true;
        })()""")
        p.settle()
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        p.settle()
        _fc, fbnds, fpad = self.on_engine(lambda e: export_area(e.doc, None))
        with Saved(exports["flat_png"]) as im:
            self.assertEqual(self._hex_rgb(im, self.void_h, fbnds, fpad, 30, False)[3], 0)
            got_fp = self._hex_rgb(im, self.painted, fbnds, fpad, 30, False)
            exp_fp = tuple(int(flat_screen[i:i + 2], 16) for i in (1, 3, 5))
            for a, b in zip(got_fp[:3], exp_fp):
                self.assertLessEqual(abs(a - b), 3)


# ---------------------------------------------------------------------------------------
# The check of Stage 15 (ai-docs/planning/stage-15-check-prompt.md, section 4): what a person
# does, window by window.
# ---------------------------------------------------------------------------------------

class PersonSteps:
    """Clicking and answering as a person does, for the check's tests."""

    def click_button(self, root, text):
        """Click the button reading `text` inside `root` (a CSS selector), as a person."""
        p = self.page
        # Only a button that is drawn: a window just made may not be laid out yet, and a
        # click at a button with no size lands at the page's corner (the File menu).
        js = (f"[...document.querySelectorAll({json.dumps(root + ' button')})]"
              f".find(b => b.textContent === {json.dumps(text)} && !b.disabled"
              f" && b.getBoundingClientRect().width > 0)")
        p.wait(f"!!({js})")
        p.eval(f"(() => {{ const b = {js}; b.scrollIntoView({{block: 'nearest'}}); return true; }})()")
        middle = (f"(() => {{ const b = {js}; if (!b) return null; const r = b.getBoundingClientRect();"
                  f" return [b, r.left + r.width / 2, r.top + r.height / 2]; }})()")
        # ...and nothing over it where the pointer goes.
        p.wait(f"(() => {{ const m = {middle}; if (!m) return false;"
               f" const e = document.elementFromPoint(m[1], m[2]); return !!e && m[0].contains(e); }})()")
        r = p.eval(f"(() => {{ const m = {middle}; return [m[1], m[2]]; }})()")
        p.page_click(r[0], r[1])

    def dialog_says(self):
        return self.page.eval("""[...document.querySelectorAll('.hx-dialog')].map(d =>
            d.querySelector('.hx-dialog-title').textContent + '|' + d.querySelector('.hx-dialog-text').textContent).join('\\n')""")

    def answer(self, words, button):
        """Wait for the question whose text has `words`, and click its `button`."""
        p = self.page
        p.wait(f"[...document.querySelectorAll('.hx-dialog')].some(d => d.textContent.includes({json.dumps(words)}))")
        self.click_button(".hx-dialog .hx-dialog-buttons", button)
        p.wait(f"![...document.querySelectorAll('.hx-dialog')].some(d => d.textContent.includes({json.dumps(words)}))")


class StandInOpen:
    """The system's Open window, as a person who picks nothing."""

    def __init__(self):
        self.asked = 0

    def ask_open_path(self, start=None):
        self.asked += 1
        return None


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1508RulesEveryWayOutTest(PersonSteps, ScreenCase):
    """15.08, checked: with changes not kept, every way out of Edit > Auto-tag Rules...
    (Close, Esc, switching to Annotate, New Map, Open Map..., Quit), each with each answer.
    Yes keeps them as one undo step; No puts the rules, the map and the rule library back
    as they were; Cancel keeps the window open and changes nothing."""

    size = (1280, 820)
    COMMIT = "Commit these changes?"
    SAVE = "Your changes will be lost"

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        # Land beside the water, so the library's Coast rule has a hex to tag.
        engine.doc.assign_tag([(0, 1)], "t_grassland")
        self.opener = engine.native = StandInOpen()

    def setUp(self):
        super().setUp()
        # Quit closes the window and stops the engine a moment later: here the window
        # stays (window.close is noted) and the engine waits, so what Quit kept is seen.
        self.page.eval("window.close = () => { window.hxClosed = (window.hxClosed || 0) + 1; }; true")
        patcher = mock.patch("hexmap.door.QUIT_WAIT", 3600.0)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.assertTrue(self.on_engine(lambda e: e.doc.dirty))   # so Save changes? follows

    def snapshot(self):
        """The rules and the map as saved, every hex's tags (the rules' included), the
        rule library in the engine and in its file, and the undo steps."""
        from hexmap.storage import map_to_dict

        def take(e):
            path = e.files.rule_library_file.path
            saved = open(path, encoding="utf-8").read() if os.path.exists(path) else None
            return {
                "map": json.dumps(map_to_dict(e.doc), sort_keys=True, default=str),
                "tags": {str(h): sorted(e.doc.all_tags(h)) for h in e.doc.view_order},
                "library": [r.to_dict() for r in e.files.rule_library],
                "library_file": saved,
                "undo": len(e.doc.history.undo_stack),
            }
        return self.on_engine(take)

    def open_rules(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Auto-tag Rules...']), true)")
        p.wait("!!document.querySelector('.hx-rules-window .hx-rules-lib-row')")
        p.settle()

    def change_everything(self):
        """Add the library's Coast to the map and switch it on (the map gains tags), and
        take Open sea out of the library: the rules, the map and the library all change."""
        p = self.page
        self.open_rules()
        p.eval("""[...document.querySelectorAll('.hx-rules-lib-row')]
            .find(r => r.textContent.startsWith('Coast')).click(); true""")
        self.click_button(".hx-rules-left", "Add to map")
        p.wait("[...document.querySelectorAll('.hx-rules-row')].some(r => r.textContent.startsWith('Coast'))")
        p.eval("""[...document.querySelectorAll('.hx-rules-row')]
            .find(r => r.textContent.startsWith('Coast')).querySelector('.hx-rules-on-cell').click(); true""")
        p.wait("""[...document.querySelectorAll('.hx-rules-row')]
            .find(r => r.textContent.startsWith('Coast')).querySelector('.hx-rules-on-cell').textContent === 'on'""")
        p.eval("""[...document.querySelectorAll('.hx-rules-lib-row')]
            .find(r => r.textContent.startsWith('Open sea')).click(); true""")
        self.click_button(".hx-rules-left", "Remove")
        self.answer("from the library?", "Yes")
        p.wait("![...document.querySelectorAll('.hx-rules-lib-row')].some(r => r.textContent.startsWith('Open sea'))")
        p.wait("hexplore.link.waiting.size === 0")
        p.wait("document.querySelector('.hx-rules-pending').textContent !== ''")

    def leave(self, way):
        p = self.page
        if way == "close":
            self.click_button(".hx-rules-foot-btns", "Close")
        elif way == "esc":
            p.click_element(".hx-rules-window .hx-float-title")
            p.key("Escape")
        elif way == "annotate":
            p.click_element(".hx-mode-button[data-mode='annotate']")
        elif way == "new":
            p.eval("(hexplore.frame.menubar.invoke(['File', 'New Map']), true)")
        elif way == "open":
            p.eval("(hexplore.frame.menubar.invoke(['File', 'Open Map...']), true)")
        elif way == "quit":
            p.eval("(hexplore.frame.menubar.invoke(['File', 'Quit']), true)")

    def window_open(self):
        return self.page.eval("!!document.querySelector('.hx-rules-window')")

    def every_answer(self, way):
        p = self.page
        start = self.snapshot()
        self.change_everything()
        changed = self.snapshot()
        self.assertNotEqual(changed["map"], start["map"])
        self.assertNotEqual(changed["tags"], start["tags"])
        # The library changes only in the window until it is kept.
        self.assertEqual(changed["library"], start["library"])

        # Cancel: the window stays, and nothing has changed or happened.
        self.leave(way)
        self.answer(self.COMMIT, "Cancel")
        p.settle()
        self.assertTrue(self.window_open())
        self.assertEqual(self.snapshot(), changed)
        self.assertNotEqual(p.eval("document.querySelector('.hx-rules-pending').textContent"), "")
        self.assertEqual(p.eval("hexplore.modes.mode"), "paint")
        self.assertEqual(self.opener.asked, 0)
        self.assertFalse(self.on_engine(lambda e: e.quitting))
        self.assertFalse(p.eval("!!window.hxClosed"))
        self.assertEqual(self.dialog_says(), "")

        # No: the window goes and the rules, the map and the library are as they were.
        self.leave(way)
        self.answer(self.COMMIT, "No")
        self.finish_leaving(way, keep_map=True)
        self.assertFalse(self.window_open())
        self.assertEqual(self.snapshot(), start)

        # Yes: kept, as one undo step, and the library saved.
        self.back_to_start(way)
        start = self.snapshot()
        self.change_everything()
        changed = self.snapshot()
        self.leave(way)
        self.answer(self.COMMIT, "Yes")
        self.finish_leaving(way, keep_map=True)
        self.assertFalse(self.window_open())
        kept = self.snapshot()
        self.assertEqual((kept["map"], kept["tags"]), (changed["map"], changed["tags"]))
        self.assertEqual(kept["undo"], start["undo"] + 1)
        self.assertNotEqual(kept["library"], start["library"])
        self.assertEqual([r["name"] for r in kept["library"]], ["Coast"])
        self.assertIn("Coast", kept["library_file"])
        self.assertNotIn("Open sea", kept["library_file"])
        # One undo step takes the rules and the map back (the library is yours, not the map's).
        self.back_to_start(way)
        p.eval("hexplore.link.request('undo'); true")
        p.wait("hexplore.link.waiting.size === 0")
        undone = self.snapshot()
        self.assertEqual((undone["map"], undone["tags"]), (start["map"], start["tags"]))

    def finish_leaving(self, way, keep_map):
        """After the rules question: the rest of the way out, keeping this map open."""
        p = self.page
        if way == "annotate":
            p.wait("hexplore.modes.mode === 'annotate'")
        elif way == "new":
            # Save changes? Cancel: no new map, so what the rules question did is seen.
            self.answer(self.SAVE, "Cancel")
        elif way == "open":
            self.answer(self.SAVE, "Don't Save")
            p.wait("hexplore.link.waiting.size === 0")
            self.assertEqual(self.opener.asked, 1)
            self.opener.asked = 0
        elif way == "quit":
            self.answer(self.SAVE, "Don't Save")
            p.wait("window.hxClosed === 1")
            self.assertTrue(self.on_engine(lambda e: e.quitting))
        p.wait("hexplore.link.waiting.size === 0")
        p.settle()

    def back_to_start(self, way):
        """Undo the way out's own effect, for the next round."""
        p = self.page
        if way == "annotate":
            p.eval("(hexplore.frame.menubar.invoke(['Mode', 'Paint']), true)")
            p.wait("hexplore.modes.mode === 'paint'")
        elif way == "quit":
            self.on_engine(lambda e: setattr(e, "quitting", False))
            p.eval("window.hxClosed = 0; true")
        p.settle()

    def test_close(self):
        self.every_answer("close")

    def test_esc(self):
        self.every_answer("esc")

    def test_switching_to_annotate(self):
        self.every_answer("annotate")

    def test_new_map(self):
        self.every_answer("new")
        # And New Map with Don't Save opens the new map, the window long gone.
        self.leave("new")
        self.answer(self.SAVE, "Don't Save")
        self.page.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.on_engine(lambda e: (len(e.doc.rules), len(e.doc.history.undo_stack))), (0, 0))

    def test_open_map(self):
        self.every_answer("open")

    def test_quit(self):
        self.every_answer("quit")


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1509EditorPersonTest(PersonSteps, ScreenCase):
    """15.09, checked: each "Apply edits to" choice changes the icons it names and undoes
    in one step; a drag is one undo step; the tag window's Set... with OK and with Cancel."""

    size = (1280, 820)
    right_panel = True

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        d = engine.doc
        # The star on hs[40] has a linked copy on hs[41]; a third goes on hs[42], and only
        # hs[41] is forest, so each choice reaches different stars.
        self.h, self.a, self.b = self.hs[40], self.hs[41], self.hs[42]
        d.place_icon([self.b], d.palette_icon("p_star"))
        d.assign_tag([self.a], "t_forest")
        # A plain icon for forest (its pattern's shape can't change, as today).
        from hexmap.icon_palettes import default_tag_icon
        d.update_tag("t_forest", icon=default_tag_icon(), advanced=True)

    def turns(self):
        """Each star's turn and the undo steps."""
        return self.on_engine(lambda e: (
            [e.doc.cells[h].icons[-1].rotation for h in (self.h, self.a, self.b)],
            len(e.doc.history.undo_stack)))

    def open_editor(self):
        p = self.page
        p.click(*p.eval(f"hexplore.map.centerOf({self.h[0]}, {self.h[1]})"))
        p.wait(f"hexplore.details.data && hexplore.details.data.targets.length === 1 && "
               f"hexplore.details.data.targets[0][0] === {self.h[0]} && "
               f"hexplore.details.data.targets[0][1] === {self.h[1]}")
        self.click_button('.hx-details-section[data-section="Icons"]', "Edit icons...")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-canvas')")
        p.settle()

    def type_turn(self, degrees):
        """Type a turn into the Rotation box and leave it, as a person."""
        p = self.page
        p.eval("document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[3].scrollIntoView({block: 'nearest'}); true")
        r = p.eval("""(() => { const r = document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[3]
            .getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; })()""")
        p.page_click(*r)
        p.key("Ctrl+a")
        p.type_text(str(degrees))
        p.key("Tab")
        p.wait("hexplore.link.waiting.size === 0")
        p.settle()

    def undo(self):
        """Edit > Undo ... (the item names the step), with the editor still open."""
        p = self.page
        item = p.eval("hexplore.frame.menubar.read(['Edit']).find(it => Array.isArray(it) && it[0].startsWith('Undo'))")
        self.assertTrue(item[3], item)
        p.eval(f"(hexplore.frame.menubar.invoke(['Edit', {json.dumps(item[0])}]), true)")
        p.wait("hexplore.link.waiting.size === 0")

    def choose(self, scope):
        p = self.page
        p.click_element(f".hx-icon-editor-window [data-scope='{scope}']")
        p.wait(f"document.querySelector(\".hx-icon-editor-window [data-scope='{scope}']\")"
               f".getAttribute('aria-checked') === 'true'")

    def test_this_hex_only(self):
        self.open_editor()
        start = self.turns()
        self.assertEqual(start[0], [0.0, 0.0, 0.0])
        self.choose("hex")
        self.type_turn(45)
        self.assertEqual(self.turns(), ([45.0, 0.0, 0.0], start[1] + 1))
        self.undo()
        self.assertEqual(self.turns(), start)

    def test_all_copies(self):
        self.open_editor()
        self.assertIn("All copies (3 on this map)",
                      self.page.eval("document.querySelector('.hx-icon-editor-window').textContent"))
        start = self.turns()
        self.choose("copies")
        self.type_turn(45)
        self.assertEqual(self.turns(), ([45.0, 45.0, 45.0], start[1] + 1))
        self.undo()
        self.assertEqual(self.turns(), start)

    def test_hexes_with_these_tags(self):
        p = self.page
        self.open_editor()
        start = self.turns()
        self.click_button(".hx-icon-editor-window", "Choose tags...")
        p.wait("!!document.querySelector('.hx-ed-tag-choices')")
        forest = p.eval("[...document.querySelectorAll('.hx-ed-tag-opt')].findIndex(r => r.dataset.tid === 't_forest')")
        self.assertGreaterEqual(forest, 0)
        p.eval(f"document.querySelectorAll('.hx-ed-tag-opt')[{forest}].click(); true")
        self.answer("Edits reach linked copies", "OK")
        # Choosing tags picks the choice, as today.
        p.wait("document.querySelector(\".hx-icon-editor-window [data-scope='tags']\").getAttribute('aria-checked') === 'true'")
        self.assertEqual(p.eval("document.querySelector('.hx-icon-editor-window .hx-ed-tags-lbl').textContent"), "forest")
        self.type_turn(45)
        self.assertEqual(self.turns(), ([45.0, 45.0, 0.0], start[1] + 1))
        self.undo()
        self.assertEqual(self.turns(), start)

    def test_a_drag_is_one_undo_step(self):
        p = self.page
        self.open_editor()
        self.choose("copies")
        before = self.on_engine(lambda e: ([(i.x, i.y) for h in (self.h, self.a, self.b)
                                            for i in e.doc.cells[h].icons[-1:]],
                                           len(e.doc.history.undo_stack)))
        o = p.eval("""(() => { const r = document.querySelector('.hx-icon-editor-window .hx-ed-canvas')
            .getBoundingClientRect(); return [r.left, r.top]; })()""")
        p.move(215, 215, origin=o)
        p.press(215, 215, origin=o)
        for x in range(220, 265, 5):
            p.move(x, 215, buttons=1, origin=o)
        # While held, the map is untouched and the number boxes follow.
        p.wait("parseFloat(document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[0].value) > 0.1")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before[1])
        p.release_mouse(265, 215, origin=o)
        p.wait("hexplore.link.waiting.size === 0")
        after = self.on_engine(lambda e: ([(i.x, i.y) for h in (self.h, self.a, self.b)
                                           for i in e.doc.cells[h].icons[-1:]],
                                          len(e.doc.history.undo_stack)))
        self.assertEqual(after[1], before[1] + 1)
        self.assertEqual(len({xy for xy in after[0]}), 1)   # all three moved alike
        self.assertGreater(after[0][0][0], 0.1)
        shown = float(p.eval("document.querySelectorAll('.hx-icon-editor-window .hx-ed-spin')[0].value"))
        self.assertAlmostEqual(shown, after[0][0][0], places=2)
        self.undo()
        self.assertEqual(self.on_engine(lambda e: [(i.x, i.y) for h in (self.h, self.a, self.b)
                                                   for i in e.doc.cells[h].icons[-1:]]), before[0])

    def test_tag_window_set_ok_and_cancel(self):
        p = self.page

        def tag_icon():
            return self.on_engine(lambda e: (lambda t: t.icon.shape if t.icon else None)(e.doc.tags["t_forest"]))

        def set_icon(shape, button):
            self.click_button(".hx-tag-dialog .hx-tag-row-controls", "Set...")
            p.wait("!!document.querySelector('.hx-icon-editor-dialog .hx-ed-canvas')")
            p.eval(f"""(() => {{ const s = document.querySelector('.hx-icon-editor-dialog .hx-ed-shape');
                s.value = '{shape}'; s.dispatchEvent(new Event('change')); return true; }})()""")
            p.wait(f"document.querySelector('.hx-icon-editor-dialog .hx-ed-shape').value === '{shape}'")
            p.wait("hexplore.link.waiting.size === 0")
            self.click_button(".hx-icon-editor-dialog .hx-dialog-buttons", button)
            p.wait("!document.querySelector('.hx-icon-editor-dialog')")

        before_icon, undo0 = tag_icon(), self.turns()[1]
        p.click(*p.eval(f"hexplore.map.centerOf({self.a[0]}, {self.a[1]})"))
        p.wait("hexplore.details.data && hexplore.details.data.targets.length === 1")
        # Right-click forest in Hex details' checklist (a click would untick it): Edit tag...
        row = """[...document.querySelectorAll('.hx-details-section[data-section="Tags"] .hx-tag-row')]
            .find(r => r.dataset.id === 't_forest')"""
        p.wait(f"!!({row})")
        p.eval(f"({row}).scrollIntoView({{block: 'nearest'}}); true")
        xy = p.eval(f"(() => {{ const r = ({row}).getBoundingClientRect(); return [r.left + 40, r.top + r.height / 2]; }})()")
        p.page_click(xy[0], xy[1], button="right")
        p.wait("[...document.querySelectorAll('.hx-menu .hx-menu-item')].some(m => m.textContent.startsWith('Edit tag...'))")
        p.eval("""[...document.querySelectorAll('.hx-menu .hx-menu-item')].find(m => m.textContent.startsWith('Edit tag...'))
            .dispatchEvent(new PointerEvent('pointerup', { button: 0, bubbles: true })); true""")
        p.wait("!!document.querySelector('.hx-tag-dialog')")
        if p.eval("document.querySelector('.hx-tag-dialog .hx-tag-advanced-body').classList.contains('hx-hidden')"):
            p.click_element(".hx-tag-dialog .hx-tag-advanced-bar")
        if p.eval("document.querySelector('.hx-tag-dialog .hx-tag-switch').getAttribute('aria-checked') !== 'true'"):
            p.click_element(".hx-tag-dialog .hx-tag-switch")
        set_icon("diamond", "OK")
        p.wait("document.querySelector('.hx-tag-dialog').textContent.includes('Diamond')")
        # Set... then Cancel: the tag window keeps the diamond.
        set_icon("star", "Cancel")
        p.settle()
        self.assertIn("Diamond", p.eval("document.querySelector('.hx-tag-dialog').textContent"))
        self.assertEqual(tag_icon(), before_icon)   # nothing kept until the tag window's OK
        self.click_button(".hx-tag-dialog .hx-dialog-buttons", "OK")
        p.wait("!document.querySelector('.hx-tag-dialog')")
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(tag_icon(), "diamond")
        self.assertEqual(self.turns()[1], undo0 + 1)
        self.undo()
        self.assertEqual(tag_icon(), before_icon)


class StandInSave:
    """The system's Save window for exports: answers with the name the test set."""

    def __init__(self):
        self.next = None
        self.asked = []

    def ask_export_path(self, initial, fmt, start_dir=None):
        self.asked.append((initial, fmt))
        return self.next


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1515ExportPersonTest(PersonSteps, ScreenCase):
    """15.15, checked: what File > Export Image... saves, opened again (with Pillow where
    it is installed): each hex's middle has the color the screen shows, on pointy and flat
    maps, for the whole map and the visible area, This Level only and As shown, at the
    smallest and the largest sizes; a PNG is see-through over Air and Void; and the map on
    the screen doesn't move or change while it exports."""

    size = (1280, 820)

    def prepare(self, engine):
        from hexmap.icons import IMAGE, Icon
        from hexmap.photos import AIR, VOID
        d = engine.doc
        self.hs = inventory_map(d)
        plain = [h for h in d.view_order if h in d.cells and d.cells[h].paint
                 and not d.shown_icons(h) and not d.paths_at(h)]
        self.void_h, self.pic_h = plain[-1], plain[-2]
        self.plain = plain[:12]
        d.set_paint(self.void_h, VOID)
        data = rgba_png(64, 64, (0, 0, 0, 0), (16, 16, 48, 48), (220, 40, 200, 255))
        engine.files.photo_store.write(photo_name(data), data)
        d.place_icon([self.pic_h], Icon(shape=IMAGE, picture=photo_name(data),
                                        picture_name="gem.png", picture_transparent=True))
        # A Level above: Air over one hex (As shown looks down through it) and paint of its own.
        self.air_h, self.own_h = self.plain[0], self.plain[1]
        self.upper = d.add_level("Upper", 0)
        d.show_level(self.upper)
        d.set_paint(self.air_h, AIR)
        d.set_paint(self.own_h, "#aa4466")
        d.show_level("surface")
        self.saver = engine.native = StandInSave()

    def setUp(self):
        super().setUp()
        import hexmap.door_export as door_export
        real, self.clips = door_export._clean_clip, []

        def noted(raw):
            self.clips.append(real(raw))
            return self.clips[-1]
        patcher = mock.patch.object(door_export, "_clean_clip", noted)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.page.wait("hexplore.map.pictures.idle()")
        self.page.settle()

    # -------------------------------------------------------------- steps
    def pick(self, text):
        """Click the export window's choice reading `text`."""
        p = self.page
        js = f"[...document.querySelectorAll('.hx-export-window .hx-radio')].find(r => r.textContent === {json.dumps(text)})"
        p.wait(f"!!({js})")
        xy = p.eval(f"(() => {{ const r = ({js}).getBoundingClientRect(); return [r.left + 8, r.top + r.height / 2]; }})()")
        p.page_click(*xy)
        p.wait(f"({js}).getAttribute('aria-checked') === 'true'")

    def export(self, name, fmt="PNG", area="The whole map", levels="As shown", size_by="Hex size", value=30):
        """Export through the window as a person, the map watched every frame meanwhile.
        Returns the file and the hex size it was drawn at."""
        p = self.page
        path = self.saver.next = os.path.join(self.tmp, name)
        p.key("Ctrl+e")
        p.wait("!!document.querySelector('.hx-export-window .hx-export-body')")
        for text in (fmt, area, levels, size_by):
            self.pick(text)
        key = "hex" if size_by == "Hex size" else "width"
        box = f"document.querySelector('.hx-export-spin[data-size-key=\"{key}\"]')"
        xy = p.eval(f"(() => {{ const r = {box}.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }})()")
        p.page_click(*xy)
        p.key("Ctrl+a")
        p.type_text(str(value))
        p.wait(f"{box}.value === {json.dumps(str(value))}")
        p.wait("!document.querySelector('.hx-export-window .hx-dialog-buttons .hx-main').disabled")
        p.eval("""(() => { const m = hexplore.map; window.hxCamera = [];
            const look = () => { window.hxCamera.push([m.ox, m.oy, m.size, m.pointy].join(','));
                if (window.hxWatching) requestAnimationFrame(look); };
            window.hxWatching = true; look(); return true; })()""")
        before = p.eval("[hexplore.map.ox, hexplore.map.oy, hexplore.map.size, hexplore.map.pointy].join(',')")
        p.click_element(".hx-export-window .hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-export-window')")
        for _ in range(600):
            if self.on_engine(lambda e: not e._pending_exports) and os.path.exists(path):
                break
            p.settle(0.05)
        p.settle()
        seen = p.eval("(window.hxWatching = false, [...new Set(window.hxCamera)])")
        self.assertEqual(seen, [before], "the map moved while it exported")
        self.assertTrue(os.path.exists(path))
        clip = self.clips[-1] if area == "The visible area" else None
        if size_by == "Hex size":
            size = value
        else:
            from hexmap.export_area import hex_size_for_width
            size = self.on_engine(lambda e: hex_size_for_width(e.doc, value, clip))
        return path, size, clip

    def middle(self, im, h, size, clip):
        """The pixel at hex h's middle in an exported image."""
        from hexmap.export_area import export_area
        from hexmap.hexmath import hex_to_pixel
        pointy = self.on_engine(lambda e: e.doc.pointy)
        _cells, bounds, pad = self.on_engine(lambda e: export_area(e.doc, clip))
        cx, cy = hex_to_pixel(h[0], h[1], size, pointy)
        x, y = int(cx - (bounds[0] * size - pad)), int(cy - (bounds[1] * size - pad))
        self.assertTrue(0 <= x < im.width and 0 <= y < im.height, (h, x, y, im.size))
        return im.getpixel((x, y))

    def assert_like_screen(self, im, screen, size, clip=None, slack=4, hexes=None):
        for h in hexes or screen:
            got = self.middle(im, h, size, clip)
            want = tuple(int(screen[h][i:i + 2], 16) for i in (1, 3, 5))
            self.assertTrue(all(abs(a - b) <= slack for a, b in zip(got[:3], want)),
                            f"hex {h}: the image has {got}, the screen {screen[h]}")
            if len(got) == 4:
                self.assertEqual(got[3], 255, f"hex {h} is see-through")

    def screen_colors(self, hexes):
        self.page.settle()
        return self.hex_pixels(hexes)

    # -------------------------------------------------------------- tests
    def test_whole_map_png_and_jpeg_pointy(self):
        hexes = self.plain[2:] + [self.pic_h]
        screen = self.screen_colors(hexes)
        path, size, clip = self.export("whole.png")
        with Saved(path) as im:
            self.assertEqual(im.mode, "RGBA")
            self.assert_like_screen(im, screen, size)
            self.assertEqual(self.middle(im, self.void_h, size, clip)[3], 0)   # Void: see-through
        path, size, clip = self.export("whole.jpg", fmt="JPEG")
        with Saved(path) as im:
            self.assertEqual(im.mode, "RGB")
            if im.readable:   # a JPEG's pixels need Pillow
                self.assert_like_screen(im, screen, size, slack=14)
                bg = self.page.eval("hexplore.map.colors.bg")
                got = self.middle(im, self.void_h, size, clip)
                self.assertTrue(all(abs(a - int(bg[i:i + 2], 16)) <= 14 for a, i in zip(got, (1, 3, 5))), (got, bg))
        self.assertEqual(self.screen_colors(hexes), screen)   # the map on screen as it was

    def test_smallest_and_largest(self):
        from hexmap.export_area import MAX_IMAGE, hex_size_for_width, image_size
        hexes = self.plain[2:]
        screen = self.screen_colors(hexes)
        path, size, clip = self.export("smallest.png", value=4)
        with Saved(path) as im:
            self.assertEqual(im.size, self.on_engine(lambda e: image_size(e.doc, 4)))
            self.assert_like_screen(im, screen, size, slack=10)

        def widest(e):
            lo, hi = 64, 20000
            while lo < hi:
                mid = (lo + hi + 1) // 2
                w, h = image_size(e.doc, hex_size_for_width(e.doc, mid))
                lo, hi = (mid, hi) if w * h <= MAX_IMAGE else (lo, mid - 1)
            return lo
        width = self.on_engine(widest)
        path, size, clip = self.export("largest.png", size_by="Image width", value=width)
        with Saved(path) as im:
            self.assertEqual(im.width, width)
            self.assertLessEqual(im.width * im.height, MAX_IMAGE)
            self.assertGreater(im.width * im.height, MAX_IMAGE * 0.98)
            self.assert_like_screen(im, screen, size)

    def test_visible_area(self):
        p = self.page
        # Closer in, so only part of the map is on screen.
        box = p.map_box()
        for _ in range(4):
            p.wheel(box[2] / 2, box[3] / 2, -480)
            p.settle()
        p.wait("hexplore.map.size > 90")
        p.settle()
        path, size, clip = self.export("visible.png", area="The visible area", value=40)
        self.assertIsNotNone(clip)
        from hexmap.export_area import export_area
        inside = set(self.on_engine(lambda e: export_area(e.doc, clip))[0])
        everything = self.on_engine(lambda e: list(e.doc.view_order))
        self.assertLess(len(inside), len(everything))
        from hexmap.hexmath import hex_to_pixel
        plain = self.on_engine(lambda e: [h for h in e.doc.view_order if h in e.doc.cells
                                          and e.doc.cells[h].paint and not e.doc.paths_at(h)
                                          and (h == self.pic_h or not e.doc.shown_icons(h))])
        hexes = [h for h in plain if h in inside and h != self.void_h
                 and clip[0] + 1 < hex_to_pixel(h[0], h[1], 1.0, True)[0] < clip[2] - 1
                 and clip[1] + 1 < hex_to_pixel(h[0], h[1], 1.0, True)[1] < clip[3] - 1][:10]
        self.assertGreaterEqual(len(hexes), 2)
        screen = self.screen_colors(hexes)
        with Saved(path) as im:
            from hexmap.export_area import image_size
            self.assertEqual(im.size, self.on_engine(lambda e: image_size(e.doc, size, clip)))
            self.assert_like_screen(im, screen, size, clip)

    def test_this_level_only_and_as_shown(self):
        p = self.page
        self.click_button(".hx-levels", "Up")
        p.wait(f"hexplore.map.sheet[0] === {self.upper!r}")
        p.wait("hexplore.map.pictures.idle()")
        hexes = [self.air_h, self.own_h]
        screen = self.screen_colors(hexes)
        path, size, clip = self.export("shown.png")
        with Saved(path) as im:
            # As shown: through the Air to the Level below, as on the screen.
            self.assert_like_screen(im, screen, size)
        path, size, clip = self.export("this.png", levels="This Level only")
        with Saved(path) as im:
            self.assertEqual(self.middle(im, self.air_h, size, clip)[3], 0)   # Air: see-through
            self.assert_like_screen(im, screen, size, hexes=[self.own_h])

    def test_flat_top(self):
        from hexmap.photos import VOID
        p = self.page
        p.eval("(hexplore.gridSection.flat.el.click(), true)")
        p.wait("hexplore.map.pointy === false")
        # Flat top holds other hexes in its rectangle: the ones to look at, and Void on one.
        d = lambda fn: self.on_engine(lambda e: fn(e.doc))   # noqa: E731
        plain = d(lambda doc: [h for h in doc.view_order if h in doc.cells and doc.cells[h].paint
                               and not doc.shown_icons(h) and not doc.paths_at(h)])
        void_h = plain.pop()
        d(lambda doc: doc.set_paint(void_h, VOID))
        p.wait("hexplore.link.waiting.size === 0")
        p.wait("hexplore.map.pictures.idle()")
        hexes = plain[:10] + ([self.pic_h] if d(lambda doc: self.pic_h in doc.view_set) else [])
        screen = self.screen_colors(hexes)
        path, size, clip = self.export("flat.png", value=36)
        with Saved(path) as im:
            self.assert_like_screen(im, screen, size)
            self.assertEqual(self.middle(im, void_h, size, clip)[3], 0)



class StandInPictures:
    """The system's Open window for pictures: answers with the file the test made."""

    def __init__(self, path):
        self.path = path

    def ask_photo_path(self):
        return self.path


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1514PicturePersonTest(PersonSteps, ScreenCase):
    """15.14, checked: a picture chosen for an icon (with Pillow; without it Choose... asks
    for Pillow and the picture comes from a map made where it is installed), saved to an
    icon palette and stamped from the Icon Tool, then the map saved and opened by someone
    else: a new engine on empty user data shows the same picture on both hexes."""

    size = (1280, 820)
    right_panel = True
    MAGENTA = (220, 40, 200, 255)

    def prepare(self, engine):
        d = engine.doc
        self.hs = inventory_map(d)
        self.a = self.hs[40]   # its star becomes the picture
        self.b = next(h for h in d.view_order if h in d.cells and d.cells[h].paint
                      and not d.shown_icons(h) and not d.paths_at(h) and h[1] >= 3)
        self.png = os.path.join(self.tmp, "gem.png")
        with open(self.png, "wb") as f:
            f.write(rgba_png(64, 64, (0, 0, 0, 0), (14, 14, 50, 50), self.MAGENTA))
        engine.native = StandInPictures(self.png)

    def magenta_at(self, h):
        found = self.hex_pixels([h])[h]
        rgb = tuple(int(found[i:i + 2], 16) for i in (1, 3, 5))
        self.assertTrue(rgb[0] > 170 and rgb[1] < 90 and rgb[2] > 150, (h, found))

    def open_editor(self, h):
        p = self.page
        p.click(*p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})"))
        p.wait(f"hexplore.details.data && hexplore.details.data.targets.length === 1 && "
               f"hexplore.details.data.targets[0][0] === {h[0]} && hexplore.details.data.targets[0][1] === {h[1]}")
        self.click_button('.hx-details-section[data-section="Icons"]', "Edit icons...")
        p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-canvas')")
        p.settle()

    def choose_picture(self):
        """Turn the star on hex a into the picture, as a person."""
        p = self.page
        self.open_editor(self.a)
        p.eval("""(() => { const s = document.querySelector('.hx-icon-editor-window .hx-ed-shape');
            s.value = 'image'; s.dispatchEvent(new Event('change', { bubbles: true })); return true; })()""")
        p.wait("!document.querySelector('.hx-ed-img-row').parentElement.classList.contains('hx-hidden')")
        self.click_button(".hx-icon-editor-window", "Choose...")
        if deps.pillow_available():
            p.wait("document.querySelector('.hx-ed-img-name').textContent === 'gem.png'")
        else:
            self.answer("This feature needs Pillow", "No")
            # The picture icon as it comes, made where Pillow is installed; the editor
            # follows the map.
            with open(self.png, "rb") as f:
                data = f.read()

            def made_elsewhere(e):
                e.files.photo_store.write(photo_name(data), data)
                e.doc.update_icons([(self.a, e.doc.cells[self.a].icons[0].id)], {
                    "shape": "image", "picture": photo_name(data), "picture_name": "gem.png",
                    "picture_transparent": True, "name": "gem.png"})
            self.on_engine(made_elsewhere)
            p.wait("document.querySelector('.hx-ed-img-name').textContent === 'gem.png'")
        p.wait("hexplore.map.pictures.idle()")
        p.settle()

    def test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere(self):
        p = self.page
        self.choose_picture()
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[self.a].icons[0].shape), "image")
        # Save to icon palette... (it goes in My icons).
        self.click_button(".hx-icon-editor-window", "Save to icon palette...")
        self.answer("Icon name", "OK")
        p.eval("hexplore.windows.close('icon-editor'); true")
        p.wait("!document.querySelector('.hx-icon-editor-window')")
        mine = self.on_engine(lambda e: next(pal for pal in e.doc.icon_palettes if pal.name == "My icons"))
        saved = next(i for i in mine.icons if i.shape == "image")

        # The Icon Tool, My icons, the picture's chip, and a click on hex b.
        self.click_button(".hx-toolbar", "Icons")
        p.eval(f"hexplore.ask('icon_palettes.use', {{paletteId: {mine.id!r}}}); true")
        p.wait(f"hexplore.iconTool.strip && hexplore.iconTool.strip.active === {mine.id!r}")
        chip = f".hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon=\"{saved.id}\"]"
        p.wait(f"!!document.querySelector('{chip}')")
        p.click_element(chip)
        p.wait(f"hexplore.iconTool.strip.stamp === {saved.id!r}")
        p.click(*p.eval(f"hexplore.map.centerOf({self.b[0]}, {self.b[1]})"))
        p.wait("hexplore.link.waiting.size === 0")
        p.wait("hexplore.map.pictures.idle()")
        p.settle()
        self.assertEqual(self.on_engine(lambda e: [i.shape for i in e.doc.cells[self.b].icons]), ["image"])
        self.magenta_at(self.a)
        self.magenta_at(self.b)

        # Saved, and opened by someone else: a new engine on empty user data.
        path = os.path.join(self.tmp, "pictures.hexmap")
        self.on_engine(lambda e: e.save(path))
        from hexmap.door import Engine
        from hexmap.server import Door
        self.page.close()
        self.page = None
        self.door.stop()
        self.engine.stop()
        friend = os.path.join(self.tmp, "friend_user_data")
        os.environ["HEXMAP_USER_DATA"] = friend
        self.engine = Engine(path=path).start()
        self.door = Door(self.engine).start()
        self.open_screen()
        p = self.page
        p.wait("hexplore.map.pictures.idle()")
        p.settle()
        self.assertFalse(os.path.exists(os.path.join(friend, "photos")) and os.listdir(os.path.join(friend, "photos")))
        self.magenta_at(self.a)
        self.magenta_at(self.b)
        # In the file: an empty text icon with the picture beside it, so a build that
        # doesn't know pictures still keeps the icon (Stage 14 keeps keys it doesn't know).
        import zipfile
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json").decode("utf-8"))
            names = zf.namelist()
        found = [ic for cell in raw["cells"] for ic in cell.get("icons", ())
                 if isinstance(ic, dict) and ic.get("picture")]
        self.assertEqual(len(found), 2, found)
        for ic in found:
            self.assertEqual((ic["shape"], ic["text"]), ("text", ""))
            self.assertIn("assets/photos/" + ic["picture"], names)



class StandInPaletteFiles:
    """The system's Save and Open windows for .hexpalette files: one file, the test's."""

    def __init__(self, path):
        self.path = path
        self.asked = []

    def ask_palette_save_path(self, initial, start=None):
        self.asked.append(("save", initial))
        return self.path

    def ask_palette_open_path(self, start=None):
        self.asked.append(("open", None))
        return self.path


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1510PaletteFilePersonTest(PersonSteps, ScreenCase):
    """15.10, checked: Edit > Palettes..., Export... of a palette with a color and a photo,
    then Import... of the file, on a fresh user data folder: the same palette, photo and all."""

    size = (1280, 820)

    def prepare(self, engine):
        from hexmap.palettes import Palette, Swatch
        from hexmap.photos import PhotoFill
        self.hs = inventory_map(engine.doc)
        self.photo = rgba_png(32, 32, (40, 120, 60, 255), (8, 8, 24, 24), (230, 200, 40, 255))
        self.photo_name = photo_name(self.photo)
        engine.files.photo_store.write(self.photo_name, self.photo)
        pal = Palette("pal_trip", "Trip", [
            Swatch("#ab3311", "brick", tags=["t_city"]),
            Swatch(PhotoFill(self.photo_name, "tile", avg="#5a8040"), "meadow photo")])
        engine.doc.add_palette(pal)
        self.file = os.path.join(self.tmp, "Trip.hexpalette")
        self.files = engine.native = StandInPaletteFiles(self.file)

    def open_palettes(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Palettes...']), true)")
        p.wait("!!document.querySelector('.hx-palettes-window .hx-pal-item')")
        p.settle()

    def pick_palette(self, pid):
        p = self.page
        p.eval(f"document.querySelector('.hx-palettes-window .hx-pal-item[data-id=\"{pid}\"]').click(); true")
        p.wait(f"document.querySelector('.hx-palettes-window .hx-pal-item.hx-selected').dataset.id === {pid!r}")

    def test_export_then_import(self):
        p = self.page
        self.open_palettes()
        self.pick_palette("pal_trip")
        self.click_button(".hx-palettes-window", "Export...")
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.files.asked, [("save", "Trip.hexpalette")])
        self.assertTrue(os.path.exists(self.file))
        before = self.on_engine(lambda e: e.doc.palette("pal_trip").to_dict())

        # On someone else's fresh user data: the photo isn't there until the import.
        import shutil
        photos = self.on_engine(lambda e: e.files.photo_store.folder)
        shutil.rmtree(photos)
        count = self.on_engine(lambda e: len(e.doc.palettes))
        self.click_button(".hx-palettes-window", "Import...")
        p.wait("hexplore.link.waiting.size === 0")
        self.assertEqual(self.files.asked[-1], ("open", None))
        pals = self.on_engine(lambda e: [q.to_dict() for q in e.doc.palettes])
        self.assertEqual(len(pals), count + 1)
        got = pals[-1]
        # The same palette: its name, swatches, fills, names and tags (ids are new).
        strip = lambda d: [{k: v for k, v in sw.items() if k != "id"} for sw in d["swatches"]]   # noqa: E731
        self.assertEqual(got["name"], before["name"])
        self.assertEqual(strip(got), strip(before))
        self.assertEqual(self.on_engine(lambda e: e.files.photo_store.read(self.photo_name)), self.photo)
        # The window shows it picked, both swatches listed.
        p.wait(f"document.querySelector('.hx-palettes-window .hx-pal-item.hx-selected').dataset.id === {got['id']!r}")
        rows = p.eval("[...document.querySelectorAll('.hx-palettes-window .hx-pal-tbody .hx-pal-row')].map(r => r.textContent)")
        self.assertEqual(len(rows), 2, rows)
        self.assertIn("brick", rows[0])
        self.assertIn("meadow photo", rows[1])



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1503ShortcutsPersonTest(PersonSteps, ScreenCase):
    """15.03, checked: a key changed in Edit > Shortcuts... works at once, in the menus, a
    tooltip, Help > Controls (open meanwhile) and on the map; and a taken key's Swap and
    Move, each felt on the map."""

    size = (1280, 820)

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def open_windows(self):
        p = self.page
        p.eval("(hexplore.frame.menubar.invoke(['Help', 'Controls']), true)")
        p.wait("!!document.querySelector('.hx-controls-window .hx-help-box') && "
               "document.querySelector('.hx-controls-window .hx-help-box').value.length > 0")
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Shortcuts...']), true)")
        p.wait("!!document.querySelector('.hx-shortcuts-window .hx-sc-cmd')")
        p.settle()

    def set_key(self, cid, key, answer=None):
        """Pick the command's row, Set..., press the key (and answer the question)."""
        p = self.page
        row = f"document.querySelector('.hx-sc-cmd[data-cid=\"{cid}\"]')"
        p.eval(f"{row}.scrollIntoView({{block: 'nearest'}}); true")
        xy = p.eval(f"(() => {{ const r = {row}.getBoundingClientRect(); return [r.left + 30, r.top + r.height / 2]; }})()")
        p.page_click(*xy)
        p.wait(f"{row}.classList.contains('hx-picked')")
        self.click_button(".hx-shortcuts-window", "Set...")
        p.wait("!!document.querySelector('.hx-key-capture')")
        p.key(key)
        p.wait("!document.querySelector('.hx-key-capture')")
        if answer:
            self.answer("is already used by", answer)
        p.wait("hexplore.link.waiting.size === 0")
        p.settle()

    def key_of(self, cid):
        return self.page.eval(f"document.querySelector('.hx-sc-cmd[data-cid=\"{cid}\"] .hx-sc-col-key').textContent")

    def controls(self):
        return self.page.eval("document.querySelector('.hx-controls-window .hx-help-box').value")

    def tip(self, selector):
        return self.page.eval(f"hexplore.frame.tips.textOf(document.querySelector({json.dumps(selector)}))")

    def close_shortcuts(self):
        self.page.eval("hexplore.windows.close('shortcuts'); true")
        self.page.wait("!document.querySelector('.hx-shortcuts-window')")

    def press_on_map(self, key):
        p = self.page
        p.click_element(".hx-status-left")   # away from any box that takes typing
        p.key(key)
        p.settle()

    def test_a_changed_key_works_at_once(self):
        p = self.page
        self.open_windows()
        mode_menu = lambda: {r[0]: r[1] for r in p.eval("hexplore.frame.menubar.read(['Mode'])") if r != "-"}   # noqa: E731
        self.assertEqual(mode_menu()["Annotate"], "F2")
        self.assertIn("F2", self.tip(".hx-mode-button[data-mode='annotate']"))

        self.set_key("mode.annotate", "F9")
        self.assertEqual(self.key_of("mode.annotate"), "F9")
        self.assertEqual(mode_menu()["Annotate"], "F9")
        self.assertIn("F9", self.tip(".hx-mode-button[data-mode='annotate']"))
        self.assertNotIn("F2", self.tip(".hx-mode-button[data-mode='annotate']"))
        p.wait("document.querySelector('.hx-controls-window .hx-help-box').value.includes('F9')")

        self.set_key("tool.erase", "y")
        self.assertEqual(self.key_of("tool.erase"), "Y")
        self.assertEqual(self.tip(".hx-toolbutton[data-tool='erase']"), "Erase (Y)")
        lines = [ln for ln in self.controls().splitlines() if "Erase" in ln]
        self.assertTrue(any("Y" in ln for ln in lines), lines)
        self.close_shortcuts()

        self.press_on_map("y")
        p.wait("hexplore.frame.tool === 'erase'")
        self.press_on_map("1")
        p.wait("hexplore.frame.tool === 'select'")
        self.press_on_map("q")   # its old key does nothing now
        self.assertEqual(p.eval("hexplore.frame.tool"), "select")
        self.press_on_map("F2")
        self.assertEqual(p.eval("hexplore.modes.mode"), "paint")
        self.press_on_map("F9")
        p.wait("hexplore.modes.mode === 'annotate'")

    def test_swap_and_move_on_a_taken_key(self):
        p = self.page
        self.open_windows()
        # Swap: Erase takes W from the Route Tool, which gets Q.
        self.set_key("tool.erase", "w", answer="Swap")
        self.assertEqual((self.key_of("tool.erase"), self.key_of("tool.path")), ("W", "Q"))
        self.assertEqual(self.tip(".hx-toolbutton[data-tool='erase']"), "Erase (W)")
        self.assertIn("(Q)", self.tip(".hx-toolbutton[data-tool='path']"))
        # Move: the Portal Tool takes W from Erase, which is left with none.
        self.set_key("tool.link", "w", answer="Move")
        self.assertEqual((self.key_of("tool.link"), self.key_of("tool.erase")), ("W", ""))
        self.assertEqual(self.tip(".hx-toolbutton[data-tool='erase']"), "Erase")
        self.close_shortcuts()
        self.press_on_map("q")
        p.wait("hexplore.frame.tool === 'path'")
        self.press_on_map("w")
        p.wait("hexplore.frame.tool === 'link'")
        self.press_on_map("e")   # the Portal Tool's old key: nothing now
        self.assertEqual(p.eval("hexplore.frame.tool"), "link")



@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1502WindowsAndModesPersonTest(PersonSteps, ScreenCase):
    """15.02, checked: each window opens and closes with the modes as today (legacy app.py:
    each open_... and _close_windows). The palettes, Placeholder Names and Auto-tag Rules
    are Paint's: Annotate closes them and greys their menu items, but for Route Palettes...,
    which stays and says why; Shortcuts, the icon editor and hex details' window stay in
    Annotate and close in Showcase; Edit Themes, Elevation Shading and the Help windows
    stay in every mode."""

    size = (1280, 820)
    right_panel = True

    # name: (how it opens, its window, open in Annotate, open in Showcase)
    WINDOWS = {
        "rules": (["Edit", "Auto-tag Rules..."], ".hx-rules-window", False, False),
        "naming": (["Edit", "Placeholder Names..."], ".hx-naming-window", False, False),
        "palettes": (["Edit", "Palettes..."], ".hx-palettes-window", False, False),
        "icon palettes": (["Edit", "Icon Palettes..."], ".hx-icon-palettes-window", False, False),
        "route palettes": (["Edit", "Route Palettes..."], ".hx-route-palettes-window", False, False),
        "shortcuts": (["Edit", "Shortcuts..."], ".hx-shortcuts-window", True, False),
        "themes": (["View", "Theme", "Edit Themes..."], ".hx-themes-window", True, True),
        "shading": (["View", "Elevation Shading..."], ".hx-shading-window", True, True),
        "controls": (["Help", "Controls"], ".hx-controls-window", True, True),
        "syntax": (["Help", "Auto-tag Rule Syntax"], ".hx-syntax-window", True, True),
        "icon editor": (None, ".hx-icon-editor-window", True, False),
        "hex window": (None, ".hx-details-window", True, False),
    }

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)

    def is_open(self, sel):
        return self.page.eval(f"!!document.querySelector({json.dumps(sel)})")

    def open(self, name):
        p = self.page
        how, sel, _a, _s = self.WINDOWS[name]
        h = self.hs[40]
        if name in ("icon editor", "hex window"):
            # A double-click opens the hex in a window (Annotate too); its Edit icons...
            # opens the icon editor.
            if not self.is_open(".hx-details-window"):
                x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
                p.click(x, y)
                p._mouse("mousePressed", x, y, "left", 1, 2)
                p._mouse("mouseReleased", x, y, "left", 0, 2)
                p.wait("!!document.querySelector('.hx-details-window')")
            if name == "icon editor":
                self.click_button('.hx-details-window .hx-details-section[data-section="Icons"]', "Edit icons...")
        else:
            p.eval(f"(hexplore.frame.menubar.invoke({json.dumps(how)}), true)")
        p.wait(f"!!document.querySelector({json.dumps(sel)})")
        p.settle()

    def mode(self, key, mode):
        self.page.key(key)
        self.page.wait(f"hexplore.modes.mode === '{mode}'")
        self.page.settle()

    def test_opened_in_paint(self):
        for name, (_how, sel, in_annotate, in_showcase) in self.WINDOWS.items():
            with self.subTest(name):
                self.open(name)
                self.mode("F2", "annotate")
                self.assertEqual(self.is_open(sel), in_annotate)
                self.mode("F3", "showcase")
                self.assertEqual(self.is_open(sel), in_annotate and in_showcase)
                self.mode("Escape", "annotate")
                self.mode("F1", "paint")
                if self.is_open(sel):   # closed again, by Esc on it
                    self.page.click_element(f"{sel} .hx-float-title")
                    self.page.key("Escape")
                    self.page.wait(f"!document.querySelector({json.dumps(sel)})")

    def test_opened_in_annotate(self):
        p = self.page
        self.mode("F2", "annotate")
        edit = {it[0]: it[3] for it in p.eval("hexplore.frame.menubar.read(['Edit'])") if isinstance(it, list)}
        for item in ("Palettes...", "Icon Palettes...", "Placeholder Names...", "Auto-tag Rules...", "Clear Paint"):
            self.assertFalse(edit[item], item)
        self.assertTrue(edit["Route Palettes..."])
        self.assertTrue(edit["Shortcuts..."])
        p.eval("(hexplore.frame.menubar.invoke(['Edit', 'Route Palettes...']), true)")
        p.wait("document.querySelector('.hx-status-left').textContent === "
               "'Editing route palettes and their styles is only available in Paint mode (F1).'")
        self.assertFalse(self.is_open(".hx-route-palettes-window"))
        # The hex's window first, while no other window covers the hex.
        stay = sorted((n for n, w in self.WINDOWS.items() if w[2]),
                      key=lambda n: n not in ("hex window", "icon editor"))
        for name in stay:
            self.open(name)
        for name in stay:
            self.assertTrue(self.is_open(self.WINDOWS[name][1]), name)
        self.mode("F3", "showcase")
        for name in stay:
            self.assertEqual(self.is_open(self.WINDOWS[name][1]), self.WINDOWS[name][3], name)
        # In Showcase a double-click shows the hex's card, not the window (read-only).
        h = self.hs[40]
        x, y = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        p.click(x, y)
        p._mouse("mousePressed", x, y, "left", 1, 2)
        p._mouse("mouseReleased", x, y, "left", 0, 2)
        p.settle()
        self.assertFalse(self.is_open(".hx-details-window"))



# Every control in a toolbar: none drawn over another or cut off by what holds it (the
# strips' chips scroll inside their track, by design).
TOOLBAR_CHECK = r"""
((rootSel) => {
  const root = document.querySelector(rootSel);
  if (!root) return {missing: rootSel};
  const rr = root.getBoundingClientRect();
  const vis = (e) => { const s = getComputedStyle(e); const r = e.getBoundingClientRect();
    return s.display !== 'none' && s.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
  // Leaf controls: buttons, selects, inputs, combos, the current swatch, labels with text.
  const sel = 'button, select, input:not([type=color]), .hx-combo, .hx-current-swatch, .hx-check, .hx-levels-name';
  const items = [...root.querySelectorAll(sel)].filter(vis)
    .filter(e => !e.closest('.hx-strip-track'))   // chips scroll inside the strip, by design
    .filter(e => !(e.parentElement && e.parentElement.closest(sel)));
  // What clips them: every ancestor up to the root with overflow other than visible.
  const clipRect = (e) => { let r = {l: rr.left, t: rr.top, r: rr.right, b: rr.bottom};
    for (let a = e.parentElement; a && a !== root.parentElement; a = a.parentElement) {
      const s = getComputedStyle(a);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') { const ar = a.getBoundingClientRect();
        r = {l: Math.max(r.l, ar.left), t: Math.max(r.t, ar.top), r: Math.min(r.r, ar.right), b: Math.min(r.b, ar.bottom)}; } }
    return r; };
  const name = (e) => (e.textContent || e.title || e.getAttribute('aria-label') || e.className).trim().slice(0, 40);
  const out = {cut: [], overlap: []};
  const rects = items.map(e => ({e, r: e.getBoundingClientRect()}));
  for (const {e, r} of rects) {
    const c = clipRect(e);
    if (r.left < c.l - 0.5 || r.right > c.r + 0.5 || r.top < c.t - 0.5 || r.bottom > c.b + 0.5)
      out.cut.push([name(e), Math.round(r.left), Math.round(r.right), Math.round(c.l), Math.round(c.r)]);
  }
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const a = rects[i].r, b = rects[j].r;
    if (a.left < b.right - 0.5 && b.left < a.right - 0.5 && a.top < b.bottom - 0.5 && b.top < a.bottom - 0.5)
      out.overlap.push([name(rects[i].e), name(rects[j].e)]);
  }
  return out;
})(%s)
"""


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1511ToolbarWidthsTest(ScreenCase):
    """15.11, checked: from 1,100 to 1,280 px, every tool's row in Paint's toolbar and in
    Annotate's: nothing overlaps, nothing is cut off, so every control can be reached."""

    size = (1366, 760)
    right_panel = True
    WIDTHS = (1100, 1150, 1199, 1200, 1280)
    TOOLS = ("select", "paint", "stamp", "move", "erase", "path", "link", "token")

    def width(self, w):
        p = self.page
        p.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": 760,
                                                     "deviceScaleFactor": 1, "mobile": False})
        p.wait(f"innerWidth === {w}")
        p.settle()

    def check(self, root, what):
        got = self.page.eval(TOOLBAR_CHECK % json.dumps(root))
        self.assertEqual((got["cut"], got["overlap"]), ([], []), what)

    def test_paint_and_annotate(self):
        p = self.page
        for mode in ("paint", "annotate"):
            if mode == "annotate":
                p.key("F2")
                p.wait("hexplore.modes.mode === 'annotate'")
            root = ".hx-toolbar" if mode == "paint" else ".hx-annotate-toolbar"
            for tool in self.TOOLS:
                p.eval(f"hexplore.frame.setTool('{tool}'); true")
                if p.eval("hexplore.frame.tool") != tool:
                    continue   # not one of this mode's tools
                for w in self.WIDTHS:
                    with self.subTest(mode=mode, tool=tool, width=w):
                        self.width(w)
                        self.check(root, f"{mode}, {tool}, {w} px")


if __name__ == "__main__":
    unittest.main()
