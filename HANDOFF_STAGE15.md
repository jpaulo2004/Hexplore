# Hexplore Stage 15 hand-off

Stage 15 ("The New Screen Update, part 4 (the windows)") built every remaining editor and
dialog window in the new screen, added user picture icons, wired `File > Export Image...`,
updated performance benchmarks and `README.md`, and rebuilt `Click here to start.exe` for
Stage 15 on branch `gemini-stage-15`.

## What each step built (commits on `gemini-stage-15`)

- **15.01 (`9ae024f`) Set up: Pillow, and the tests that fail only on Windows:** Diagnosed
  baseline failures in headless Microsoft Edge on Windows (`Ctrl+Shift+S` intercepted as Web
  Capture outside `--app` mode), configured `tests/chrome.py` with `--app=data:text/html,`
  and `BackForwardCache` disabled, fixed an intermittent timing race in
  `Step1306PortalToolTest.test_two_clicks_make_a_portal`, and updated
  `Step1401GeminiSetupTest.test_agents_md_and_the_setup_notes` to point at
  `docs/planning/stage-14-gemini.md`.
- **15.02 (`a2b8b75`) The window piece, and the Help menu:** Built `ToolWindow` and
  `WindowManager` (`hexmap/screen/windows.js`) over `Floater` (`inApp` fixed over the app
  window, dragging, z-order focus, `Esc` closing, remembered position per open session),
  `hexmap/door_help.py`, `controls_text` / `light_keys` (`hexmap/shortcuts.py`), live key
  broadcasts (`hexmap/door.py`), and `hexmap/screen/help.js` (`Help > Controls`, `Auto-tag
  Rule Syntax`, `Install Pillow...`, `Show Warnings Again`, `About Hexplore`).
- **15.03 (`4138ec3`) Edit > Shortcuts...:** Built `hexmap/door_shortcuts.py`,
  `hexmap/screen/shortcuts.js` (`KeyCapture`, conflict Swap/Move prompt, Orthodox/Southpaw
  switch, Set/Add/Clear/Reset/Reset all), `Tab` capture guard (`hexmap/screen/guard.js`),
  and `Edit > Shortcuts...` (`main.js`).
- **15.04 (`e166b02`) View > Elevation Shading...:** Built `hexmap/door_shading.py`
  (`PREVIEW`, `picker_data`, `preview_data`, `shading.state`, `shading.set`), live shading
  broadcasts (`hexmap/door.py`), and `hexmap/screen/shading.js` (`LightPicker` + `openShading`
  with coalesced updates, `Shadow width`, and `Obstructed View shading?` Same/Unique).
- **15.05 (`17bf692`) View > Theme > Edit Themes...:** Updated `Theme.colors()`
  (`hexmap/themes.py`) so `light_rules=None` computes light-theme colors by luminance,
  built `hexmap/door_themes.py`, `sent_theme` / `sent_themes` updates (`hexmap/door.py`), and
  `hexmap/screen/themes.js` (`Themes` Dark/Light manager + `ThemeEditor` dialog with
  miniature preview, Advanced fold, Worked out switches, and contrast warning).
- **15.06 (`1f8122f`) Edit > Placeholder Names...:** Built `hexmap/door_naming.py`, gated
  `edit.placeholder` to Paint (`hexmap/door_modes.py`), emitted `names` updates
  (`hexmap/door.py`), generalized `unitHex` / `chipIcons` for flat-top hexes
  (`hexmap/screen/swatches.js`), and built `hexmap/screen/naming.js` (debounced live
  preview, selected-hex canvas, and `TagPicker` test hex).
- **15.07 (`30558fd`) Edit > Auto-tag Rules...: the builder:** Built `hexmap/door_rules.py`
  (live unsaved rule session, nested Match/Group builder for `This hex`, `Neighbors`,
  `Field`, `Elevation`), Paint-only gating + undo/redo guards (`door.py`), and
  `hexmap/screen/rules.js`.
- **15.08 (`4d4a3ac`) Auto-tag Rules: the library, Advanced mode, the commit question:** Added
  the global Rule Library (`Add to map`, `Save rule to library`, `Remove`), `Advanced mode?`
  text mode via `hexmap/rule_text.py` (live error checking and auto-switch for nested groups),
  `Apply`, and `"Commit these changes?"` (Yes/No/Cancel) on close, mode switch, New, Open,
  and Quit.
- **15.09 (`64ea83f`) The icon editor, on a hex and for a tag:** Built `hexmap/door_editor.py`
  (`HexSession`, `ValueSession`, `editor.*` ops for live hex icons/photos, scopes `hex` /
  `copies` / `tags`, palette save, unlink, and drag move/scale/rotate with `Shift` 15-degree
  snap), `editor_plain` setting (`door.py`), draft icon preservation (`door_tags.py`),
  `hexmap/screen/iconeditor.js` (`openIconEditor`, `openModalIconEditor`,
  `createEditorCore`), `Edit icons...` / double-click in `details.js`, and `Set...` in
  `tags.js`.
- **15.10 (`d28ab8c`) Edit > Palettes... and the swatch editor:** Built
  `hexmap/door_palettes.py`, Paint-only gating (`door_modes.py`), native OS file pickers
  `ask_palette_open_path` / `ask_palette_save_path` (`hexmap/native.py`), `SwatchSession` /
  `DraftSwatchSession` (`door_editor.py`), `hexmap/screen/palettes.js`, extended
  `iconeditor.js` (`swatchPanel`, 5-row `TagPicker`, read-only built-in lock), exported
  `askYesNo` (`dialogs.js`), and wired `Edit > Palettes...` (`main.js`).
- **15.11 (`774c719`) The Swatch Tool's +, Edit palettes... and Custom...:** Added
  `op_new_swatch` (`door_palettes.py`), dict PhotoFill support in `op_open_swatch_draft`
  (`door_editor.py`), `+` button (`plus-hexagon`), `Edit palettes...` in the palette
  dropdown, and `Custom...` (`<input type="color" class="hx-swatch-picker">`) in
  `hexmap/screen/swatches.js` (shared between Paint and Annotate toolbars, with Paint-only
  toasts in Annotate for `+` and `Edit palettes...`).
- **15.12 (`4c14b2e`) Edit > Icon Palettes..., and the Icon Tool's + and right-click:**
  Built `hexmap/door_icon_palettes.py`, exposed `builtin` on `icon_strip_of`
  (`door_tools.py`), added `PaletteIconSession` / `DraftPaletteIconSession` (`door_editor.py`),
  built `hexmap/screen/iconpalettes.js`, extended `iconeditor.js` (`iconPanel` with Name,
  `Keep its position`, `TagPicker`, `ask_to_link` prompt), and added `+`, `Edit icon
  palettes...`, and strip right-click menu (`Edit icon...`, `Rename...`, `Remove from
  palette`) to `hexmap/screen/icontool.js`.
- **15.13 (`700d64b`) Edit > Route Palettes..., the style window, and the Route Tool's +
  and right-click:** Built `hexmap/door_route_palettes.py` (with live route preview geometry
  using `hexmap/route_joints.py`), exposed `builtin` on `route_strip_of` (`door_tools.py`),
  built `hexmap/screen/routepalettes.js` (`openRoutePalettes`, `openStyleDialog`, CRUD), and
  added `+`, `Edit route palettes...`, and right-click menu (`Edit style...`, `Rename...`,
  `Delete` with route-count confirmation and "Don't ask again") to
  `hexmap/screen/routetool.js`.
- **15.14 (`0b09cb1`) Your own pictures as icons:** Added `("image", "Image")` (`IMAGE`) in
  `hexmap/icons.py` (saved as empty text icon with `"picture"` for older-reader
  compatibility, excluded from `MARKER_SHAPES`), added `import_picture` (`MAX_SIDE`, `RGBA`
  alpha check) in `hexmap/photos.py`, expanded `Palette.photos()` / `IconPalette.photos()` /
  `Document.photo_refs()` and global promotion helpers (`door_editor.py`,
  `door_icon_palettes.py`), added `"k": "i"` to `looks.icon_def`, and added
  `editor.choose_picture` (`needPillow` + `ask_photo_path`). Updated `pictures.js`, `icons.js`
  (per-size/turn/flip offscreen stamp + shadow cache and clip), `iconeditor.js` (`Image`
  row, transparent/opaque lines, hidden shape fill/outline controls), and all strip/menu/card
  renderers (`icontool.js`, `swatches.js`, `iconpalettes.js`, `tags.js`, `naming.js`,
  `iconsection.js`, `main.js`, `screen.css`).
- **15.15 (`fe773bb`) File > Export Image...:** Added `ask_export_path` (`hexmap/native.py`),
  `hexmap/door_export.py` (choices, ranges, 64 MB upload cap, `_SingleLevelBuilder`,
  single-use export token + offscreen `scene`), `POST /s/<secret>/export?token=...` with
  token validation and atomic write (`hexmap/server.py`, `door.py`), `transparentHoles`
  `"destination-out"` hole punch (`hexmap/screen/map.js`), `hexmap/screen/export.js` (dialog
  UI + `1024 x 1024` chunked offscreen renderer awaiting all `pictures`), and `File > Export
  Image...` (`Ctrl+E`).
- **15.16 Speed, the launcher, the README, the hand-off:** Added `picturepan`,
  `editordrag`, and `export` rows to `hexmap/screen/perf.js` and `dev-tools/perf12.py`;
  rebuilt `Click here to start.exe` naming Stage 15 and verified launching it here; captured
  all 14 screenshots in `docs/stage15-screenshots/` (`dev-tools/shot15.py`); updated
  `README.md`, `storage.APP_NAME = "Hexplore (stage 15)"`, and launcher/release tests; wrote
  `HANDOFF_STAGE15.md` and `docs/planning/stage-15-reply.md`.

## What is in the new screen now beside the old one's windows

All windows listed in Stage 14 as pending for Stage 15 are now implemented in the new screen:
- **Help menu:** `Controls`, `Auto-tag Rule Syntax`, `Install Pillow...`, `Show Warnings
  Again`, `About Hexplore` (`help.js`, `door_help.py`).
- **Shortcuts:** `Edit > Shortcuts...` (`shortcuts.js`, `door_shortcuts.py`).
- **Elevation Shading:** `View > Elevation Shading...` (`shading.js`, `door_shading.py`).
- **Themes:** `View > Theme > Edit Themes...` and the Theme editor (`themes.js`,
  `door_themes.py`).
- **Placeholder Names:** `Edit > Placeholder Names...` (`naming.js`, `door_naming.py`).
- **Auto-tag Rules:** `Edit > Auto-tag Rules...` with builder, Rule Library, and Advanced
  text mode (`rules.js`, `door_rules.py`).
- **Icon Editor & Picture Icons:** Hex Details `Edit icons...`, double-click on a hex icon row,
  Tag dialog `Set...`, plus `Image` shape picture icons (`iconeditor.js`, `door_editor.py`,
  `icons.js`, `pictures.js`).
- **Palettes & Swatch Editor:** `Edit > Palettes...`, Swatch Editor, Swatch strip `+`,
  `Edit palettes...`, and `Custom...` (`palettes.js`, `door_palettes.py`, `swatches.js`).
- **Icon Palettes:** `Edit > Icon Palettes...`, Icon strip `+`, `Edit icon palettes...`, and
  strip right-click menu (`iconpalettes.js`, `door_icon_palettes.py`, `icontool.js`).
- **Route Palettes & Route Styles:** `Edit > Route Palettes...`, `New route style`, Route
  strip `+`, `Edit route palettes...`, and strip right-click menu (`routepalettes.js`,
  `door_route_palettes.py`, `routetool.js`).
- **Export:** `File > Export Image...` (`Ctrl+E`) with offscreen chunked PNG/JPEG rendering
  (`export.js`, `door_export.py`, `server.py`).

`hexmap/legacy_ui/` (`py main.py --legacy`, "LEGACY Hexplore") remains untouched in the repo as
the frozen reference until its removal stage.

## Test results

Full test suite on Windows (`Python 3.13.17` in `.venv`, Pillow installed, headless
Microsoft Edge):

- Command: `.\.venv\Scripts\python -u -m unittest discover tests`
- Result: `Ran 1058 tests in 1014.433s` -> `OK (skipped=1)`
- Skipped test (`1`): `test_browser_keys_in_an_app_window`
  (`test_screen_stage12.Step1202RealKeysTest`) — skipped automatically because there is no X
  display (`DISPLAY` / `xdotool` on Linux).

Without Pillow, tests on Linux/macOS/Windows were not separately re-run after 15.16 (though
the Pillow-gating unit tests in `test_pillow_offer.py` and `test_stage15.py` mock
`deps.pillow_available` and `native.ask_*` and pass). Interactive OS file chooser dialogs in
`hexmap/native.py` (`ask_palette_open_path`, `ask_palette_save_path`, `ask_photo_path`,
`ask_export_path`) and `<input type="color">` OS popups are mocked/driven via script in tests
and were not manually clicked by hand.

## Performance (`dev-tools/perf12.py`)

Measured in headless Microsoft Edge at `1366 x 768` on this Windows PC (`perf12.py 50` and
`perf12.py 100`, with `engine.native.ask_export_path` stubbed to a temp PNG in `perf12.py`
for `export` so no OS Save dialog blocks):

All Stage 14 rows stay in place, followed by the three Stage 15 rows (`picturepan`,
`editordrag`, `export`):

```
  2500 start     1862.0 ms
  2500 open       599.8 ms
  2500 pan      fitted    0.9/   4.8  zoomed    0.9/   2.1 ms (median/max)
  2500 zoom     fitted   41.1/  54.1  zoomed   24.6/  29.6 ms (median/max)
  2500 hover    fitted    8.8/  28.8  zoomed   11.5/  20.6 ms (median/max)
  2500 paint    fitted    9.5/  16.9  zoomed   15.5/  19.0 ms (median/max)
  2500 stroke   fitted    8.1/  20.4  zoomed   14.1/  22.0 ms (median/max)
  2500 palette     18.0 ms
  2500 strip    kept    5.0/   7.4  first   13.1/  13.4 ms (median/max)
  2500 stamp    fitted   12.2/  21.1  zoomed   11.7/  18.5 ms (median/max)
  2500 stampstroke fitted    7.6/  16.3  zoomed   14.9/  23.4 ms (median/max)
  2500 iconpalette    14.9 ms
  2500 routehover fitted   15.1/  35.8  zoomed   13.9/  26.6 ms (median/max)
  2500 routepoint fitted    6.7/  20.2  zoomed    4.0/   5.7 ms (median/max)
  2500 card     fitted    4.8/ 172.4 ms (median/max)
  2500 landmarkpan zoomed    0.9/   4.9 ms (median/max)
  2500 levels   list  599.9/1300.0 ms (median/max)
  2500 modes    list  613.2/ 683.9 ms (median/max)
  2500 details100 list   66.1/ 101.5 ms (median/max)
  2500 find     fitted  242.8/ 323.1  zoomed  218.4/ 241.5  pause  154.5/ 158.7 ms (median/max)
  2500 imagedrag fitted    2.0/   5.8  zoomed    2.1/   5.5  first   13.8/  21.2  drawn    0.0/   0.0 ms (median/max)
  2500 picturepan fitted    1.8/   3.5  zoomed    2.3/   6.5 ms (median/max)
  2500 editordrag step  165.8/ 211.8 ms (median/max)
  2500 export   draw 1437.0/1532.7  total 2165.1/2197.3 ms (median/max)

 10000 start     3623.9 ms
 10000 open      2490.9 ms
 10000 pan      fitted    0.6/   1.5  zoomed    0.9/   1.7 ms (median/max)
 10000 zoom     fitted  139.4/ 189.2  zoomed   18.7/  53.2 ms (median/max)
 10000 hover    fitted    8.3/  31.1  zoomed    6.3/  15.6 ms (median/max)
 10000 paint    fitted   11.6/  18.7  zoomed   14.2/  18.1 ms (median/max)
 10000 stroke   fitted    7.9/  20.4  zoomed    9.7/  19.5 ms (median/max)
 10000 palette     17.1 ms
 10000 strip    kept    4.3/   4.8  first    9.4/  10.1 ms (median/max)
 10000 stamp    fitted    8.2/  14.3  zoomed    9.5/  16.0 ms (median/max)
 10000 stampstroke fitted    8.5/  19.7  zoomed    9.5/  12.5 ms (median/max)
 10000 iconpalette    15.2 ms
 10000 routehover fitted   11.8/  25.5  zoomed   11.8/  27.2 ms (median/max)
 10000 routepoint fitted    3.7/   6.0  zoomed    2.5/   2.9 ms (median/max)
 10000 card     fitted    4.2/1154.0 ms (median/max)
 10000 landmarkpan zoomed    0.9/  10.3 ms (median/max)
 10000 levels   list 2000.1/3516.5 ms (median/max)
 10000 modes    list 1266.9/1366.5 ms (median/max)
 10000 details100 list   66.9/  83.5 ms (median/max)
 10000 find     fitted  792.5/1052.0  zoomed  689.4/ 827.2  pause  155.0/ 157.9 ms (median/max)
 10000 imagedrag fitted    1.7/   2.5  zoomed    1.8/   2.6  first   19.9/  32.2  drawn    0.0/   0.0 ms (median/max)
 10000 picturepan fitted    1.2/   2.1  zoomed    1.6/   2.3 ms (median/max)
 10000 editordrag step  172.2/ 207.9 ms (median/max)
 10000 export   draw 3254.3/3429.0  total 4931.4/5806.2 ms (median/max)
```

Notice `export` at N=100 uses `hex_px: 16` (`< 10 million` pixels) while N=50 exports the
2,500-hex map at `hex_px: 24`.

## Try it

1. Double-click `Click here to start.exe` (opens the Stage 15 launcher and new screen).
2. Open **Help > Controls** and **Help > About Hexplore** (`docs/stage15-screenshots/01-help-window-old-and-new.png`).
3. Open **Edit > Shortcuts...**, click a command, set a key (test conflict Swap/Move), switch Orthodox/Southpaw (`02-shortcuts-window-old-and-new.png`).
4. Open **View > Elevation Shading...**, drag the sun around the light picker, and toggle **Unique** under Obstructed View shading (`03-elevation-shading-window-old-and-new.png`).
5. Open **View > Theme > Edit Themes...**, duplicate a theme, edit its Main colors, and watch the live miniature map and app theme update (`04-theme-editor-window-old-and-new.png`).
6. Open **Edit > Placeholder Names...**, edit `{swatch}` or `{biome:3}`, tick tags on the test hex, and click **Save** (`05-placeholder-names-window-old-and-new.png`).
7. Open **Edit > Auto-tag Rules...**, add a rule in the builder, switch to **Advanced mode?**, save a rule to the library, and close (`06-auto-tag-rules-window-old-and-new.png`).
8. Select a hex, click **Edit icons...**, drag the icon/corner/knob (`Shift` snaps rotation to 15 degrees), change Shape to **Image**, and test a transparent PNG and an opaque image (`07-icon-editor-window-old-and-new.png`, `13-picture-icon-editor-both-lines.png`).
9. Open **Edit > Palettes...**, duplicate a palette, edit a swatch, then test **+**, **Edit palettes...**, and **Custom...** on the Swatch Tool (`08-palettes-window-old-and-new.png`, `09-swatch-editor-window-old-and-new.png`).
10. Open **Edit > Icon Palettes...** and **Edit > Route Palettes...**, test **+** and right-click (`Edit...`, `Rename...`, `Remove`/`Delete`) on both tool strips (`10-icon-palettes-window-old-and-new.png`, `11-route-palettes-window-old-and-new.png`).
11. Press `Ctrl+E` (**File > Export Image...**), export a PNG with Air/Void hexes, labels, routes, and a picture icon, and open the saved PNG (`12-export-window-old-and-new.png`, `14-exported-picture-beside-the-map.png`).

## Choices you might notice

Every difference from the old tkinter screen (also visible in `docs/stage15-screenshots/`):

- **All Stage 15 non-blocking windows** (`Help`, `Shortcuts`, `Elevation Shading`, `Themes`,
  `Placeholder Names`, `Auto-tag Rules`, `Icon Editor`, `Palettes`, `Icon Palettes`,
  `Route Palettes`) float inside the app window (`ToolWindow` over `Floater`, screenshots
  `01` to `11`) rather than opening as OS sub-windows outside the browser viewport; closing or
  switching into an unsupported mode (`Annotate` / `Showcase`) dismisses Paint-only windows
  cleanly (checking `"Commit these changes?"` first for Auto-tag Rules).
- **Theme changes apply live without reopening windows** (`01` to `13` bottom/right panels
  in `A Color Similar to Slate`), and user light themes use light worked-out color rules by
  background vs text luminance.
- **Help > Controls** omits the old read-only Text widget's `"type here"` tooltip
  (`01-help-window-old-and-new.png`), and **Help > Install Pillow...** ends at
  `"Pillow <version> is installed."` rather than `"PNG export is ready."`.
- **Two-column layout order in flex dialogs** (`Icon Editor` `07`, `Swatch Editor` `09`,
  `Palettes` `08`, `Icon Palettes` `10`, `Route Palettes` `11`): controls sit beside the
  preview/table at `1,280 x 720` with minimal scrolling (`swatch-editor` shrunk to a 330 px
  canvas so the 5-row `TagPicker` and OK/Cancel fit inside 720 px).
- **Color pickers:** `Custom...` (`Swatches`), swatch Fill/Color, icon Fill/Outline, route
  style Fill/Border, and Theme Editor colors open the browser's `<input type="color">`
  chooser rather than tkinter's dialog.
- **Picture icons & Export Image:** Export renders in `1024 x 1024` offscreen canvas chunks
  using the browser's `MapView`/`IconLayer`/`ImageLayer`/`RouteLayer` and streams the PNG
  or JPEG blob back via `POST /s/<secret>/export?token=...` instead of calling Pillow to draw
  the map (`12-export-window-old-and-new.png`, `14-exported-picture-beside-the-map.png`).
  Air and Void hexes punch true PNG alpha holes (`"destination-out"`), and picture icons wait
  for all `map.pictures` to decode before rendering.
- **Launcher metadata:** `Click here to start.exe` and saved maps (`storage.APP_NAME`) now
  name Stage 15 (`"Hexplore (stage 15)"`); `Step1412LauncherTest` was relaxed to `>= 14` so
  it passes alongside `Step1516LauncherAndReleaseTest`.

## Known issues

- Interactive OS file dialogs (`native.ask_export_path`, `native.ask_photo_path`,
  `native.ask_palette_open_path`, `native.ask_palette_save_path`) use tkinter in a small
  hidden root window as in 14.00 and were mocked in automated tests rather than clicked by
  hand.
- Headless browser tests run in Microsoft Edge on Windows here; `Step1202RealKeysTest` only
  runs on Linux X11/Xvfb and skipped (`skipped=1`).
- Dragging in `editordrag` runs one `editor.drag_move` engine round-trip + preview redraw
  per pointer move (`~166-172 ms/step` in headless Edge including IPC and frame wait).
- Exporting images above the `10 million` pixel limit disables **Export...** as before; very
  large uploads above `64 MB` are rejected with HTTP 413.

## For the next stage

- **Reusable Stage 15 UI pieces:** `ToolWindow` / `WindowManager` (`hexmap/screen/windows.js`),
  shared `createEditorCore` / `openModalIconEditor` (`hexmap/screen/iconeditor.js`),
  `renderExportBlob` (`hexmap/screen/export.js`), `StripRow` (`+` + right-click context
  menus in `swatches.js`, `icontool.js`, `routetool.js`), and `Picture` icon caching
  (`icons.js`, `pictures.js`).
- **What is left in `hexmap/legacy_ui/` that nothing in the active app needs any more:** All
  55 files in `hexmap/legacy_ui/` (`app.py`, `annotate_toolbar.py`, `breadcrumb.py`,
  `details.py`, `dialogs.py`, `dpi.py`, `drag_reorder.py`, `erase_legend.py`,
  `export_dialog.py`, `find_panel.py`, `fit.py`, `floating.py`, `fullscreen.py`,
  `hover.py`, `icon_editor.py`, `icon_images.py`, `icon_palette_dialog.py`, `icon_panel.py`,
  `icon_strip.py`, `image_handles.py`, `image_tiles.py`, `layers_panel.py`,
  `level_control.py`, `link_dialog.py`, `link_tool.py`, `map_view.py`, `menu_icons.py`,
  `mode_widgets.py`, `move_tool.py`, `naming_dialog.py`, `overlay_column.py`,
  `palette_dialog.py`, `path_styles.py`, `path_tool.py`, `photo_cache.py`, `place.py`,
  `popout.py`, `recolor.py`, `render.py`, `rules_window.py`, `scales_panel.py`,
  `shading_panel.py`, `shortcuts_window.py`, `smooth.py`, `stash.py`, `swatch_strip.py`,
  `symbols.py`, `tag_checklist.py`, `tag_panel.py`, `theme.py`, `theme_editor.py`,
  `tips.py`, `widgets.py`, `__init__.py`) are unused except when `py main.py --legacy` is
  invoked or `tests/legacy_test_*.py` are run manually. Note that `hexmap/native.py` still
  handles OS file/save/confirm dialogs for the new screen, and `hexmap/export.py` /
  `hexmap/pattern_render.py` / `hexmap/photo_render.py` / `hexmap/image_render.py` are still
  imported by the engine/tests (wait until legacy removal if/when retiring Python-side
  export).
