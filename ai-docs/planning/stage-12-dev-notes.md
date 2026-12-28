# Stage 12 dev notes

Working notes for the next chat. Not part of the stage's final commit.

## Choices you might notice (for the hand-off)
- 12.02 Closing the app window with unsaved changes: the window closes, then Hexplore asks Save / Don't Save / Cancel in a small window of the system's own (tkinter, in the theme's colors); Cancel opens the app window again where it was. A browser window can't hold its closing for a question of its own (it can only show the browser's "Leave site?").
- 12.02 What opens the window: Windows: Microsoft Edge as an app window (every Windows 11 has it), Chrome if Edge is missing, else the default browser in a tab. macOS/Linux: Chrome, Edge or Chromium as an app window, else the default browser in a tab. The window's browser keeps a profile of its own (Windows %LOCALAPPDATA%\Hexplore\Screen, macOS ~/Library/Application Support/Hexplore/Screen, Linux ~/.cache/hexplore/screen).
- New settings keys (new screen only): screen_window_size, screen_window_zoomed, screen_left_collapsed (12.10).
- 12.10 The left panel starts folded (its own key, screen_left_collapsed, default folded): in Stage 12 it holds only the docked hover window and the stash buttons, so the map gets the room until you open it (View > Left Panel or its strip). Its width (left_width) is shared with the old screen.
- 12.10 The Level control (Up, the Level's name and "Level i of n, top first", Down, Show other Levels) sits in the toolbar row, at the right before Undo, shown when the map has more than one Level (today it floats over the map in Annotate and Showcase; in Paint the Layers section has the Levels). The breadcrumb is today's strip above the map, below the top Scale.
- 12.10 View > Reset Panel Layout puts back what this screen has (its stashed panels, its floating panels' places, the left panel's width); the old screen's sections and their places are left as they are.
- 12.10 Menus: drawn by the screen; F10 opens the first menu (as Tk does today); the arrows, Enter and Esc work in an open menu. No Mode or Help menu yet (nothing in them is built). The menus show each command's first key, as today.
- 12.10 Fonts: the system's own face at today's sizes: 13 px for text (Tk's 10 pt), 12 px small and headers; Segoe UI on Windows, the system UI font on macOS, DejaVu Sans / Noto Sans on Linux.
- 12.10 Tooltips also on disabled buttons (as Tk's) and on the breadcrumb's earlier Scales ("Back up to World"; today they have none).
- 12.11 Open and Save: the system's own Open and Save windows (tkinter's filedialog, from the engine; on Windows they get an invisible always-on-top parent so they open in front of the app window: untested on Windows). While one is open the map waits for it, as today. No recent files.
- 12.11 The questions (Save changes to ...?, Clear Paint with Don't ask again, Open failed, Save failed, Newer map, Missing photos) are drawn by the screen in the theme, word for word as today. Only closing the window itself asks in a system window (12.02). Clear Paint's "Don't ask again" is the old screen's ("dont_ask"); Help > Show Warnings Again (old screen) turns it back on.
- 12.11 File > Quit closes the app window and the engine stops; in a browser tab that can't be closed by the page, the engine stops 2 s later and the page says "Hexplore has stopped".
- 12.11 A map given at the start that can't be read: an empty map, and "Open failed" with the reason when the window opens (the old screen does the same).
- 12.12 Keys while typing in a text box: the plain keys are the text's; Ctrl/Cmd combinations (not Ctrl+Alt, AltGr on Windows) and the function keys still run their commands, as today (app.works_in_text), except the ones a text box uses (Ctrl+A/C/V/X/Z/Y). F10 opens the first menu as Tk does, unless the layout gives F10 a command (Southpaw's Showcase).
- 12.13 The light themes are the new screen's: the old screen keeps its twelve dark ones (five now named "(Dark)"), and opens in Color No. 216-190-216 when a light one is picked, leaving the choice as it is. View > Theme has no Edit Themes... yet (the theme editor isn't in the new screen); the user's own themes come after a line in their section.
- 12.13 Light themes' worked-out roles (where 10.13's dark rules would read badly on a light window, adjusted): the accent under the pointer moves away from the text on the accent (darker where that text is white, lighter where it is dark), map-only tags are the accent 32% toward the text (not toward white), disabled text is the text 60% toward the panels (70% in the dark themes, which reads too faint on light), and the warning is #a34a00 (Classic's orange reads 1.5:1 on light panels). Everything else as 10.13. The table's on-accent colors give 4.0:1 (Aged Moustache Grey, Gentlemann's, A Mann's Mint (Light)) and up.
- 12.13 Empty hexes in light themes: the map background 12% of the way to the text (1.25:1 against the map; the dark themes' empty hex is 1.35:1 on Classic's map); patterns on unpainted hexes follow. Dark themes: #262b35 as today.
- 12.13 A user's theme goes in the Light section when its background is lighter than its text (WCAG luminance), else Dark.
- 12.14 The hover window's folds in today's order (Coordinates, Routes, Portals, Tags & Fields, Icons; the brief lists them in another order). Its words come from the engine (hexmap/describe.py, the old screen's hex_parts and hover_content copied without tkinter; a test checks both say the same for every hex of a rich map, on each Level and Scale). Docked, it is a section at the top of the left panel ("HOVER", folding as one, with stash and undock buttons; the old screen's pop-out button isn't there yet). New tooltips: the floating window's dock button ("Put it at the top of the left panel") and stash button, and the docked header ("Fold or unfold the hover window").
- 12.15 Select as today: a plain drag pans (today's Select hint says so), Ctrl+drag gathers, Shift+drag boxes (Ctrl+Shift adds). A double-click does nothing yet (it opens Hex details, Stage 14). The line from the selected hex is the left panel's "Overlays on selected hex" > Line to cursor, as today; the section has Neighbors and Line to cursor (Range, with its steps or movement points, comes later), and it starts stashed as in the old screen (its button at the top of the left panel).
- 12.16 The Swatch Tool's row has the palette picker (a list drawn by the screen, without "Edit palettes..." until the palette editor comes), the strip and the swatch in use; no + to add a swatch and no Custom... yet (the swatch editor and the color picker come later). The swatch in use at the row's end shows its icons too. Chips are pointy-top, as today, on flat-top maps too.
- 12.10 Interface icons are drawn from their SVGs in the page (sharp at any display scale); the PNGs stay for the old screen. No icon ids added or removed so far.

## Tests changed
- test_stage10 Step1002NamesTest: INTERNAL also holds the Windows registry key app_window.py reads (a string with a space nobody reads).
- test_stage10 Step1014BuiltinThemesTest: NAMES has the five dark themes' new names (12.13).
- test_gui_stage10 test_10_15_theme_editor: the copy of Pink as Hell is "Pink as Hell (Dark) (copy)" (12.13's name, shown by the old screen's theme editor by itself).
- Stage 12's own Chrome tests (12.14): hex_pixels leaves out hexes under a floating panel (the hover window).
- Stage 12's own Chrome tests (12.10): the bench's page gives mouse events and pictures in the map's coordinates (the map is no longer at the page's corner); tests that used the window's size for the map's now use the map's (12.03 empty frame, 12.04 fit and twice the scale, 12.08 dive).

## Test bench (12.03)
- tests/chrome.py: Browser (headless, or an app window on Xvfb), Page (eval, wait, settle, key, hold, mouse, wheel, screenshot, pixel), XKeys (real keys through XTest by ctypes), ScreenCase (fails on console errors). tests/test_screen_stage12.py holds the Chrome tests.
- Real keys in a Chrome app window (Linux, XTest): every key reaches the page, including Ctrl+W, Ctrl+N, Ctrl+T, Ctrl+Shift+N/T, Ctrl+Tab, F11, F12 (Chrome reserves no keys in app windows). Not tried: Edge on Windows, Chrome on macOS.
- dev-tools/perf12.py N [rows]; dev-tools/shot12.py OUT.png [--map] [--size] [--js] [--py] [--theme].
- perf12 at 12.03 (this machine): 2,500 hexes start 345 ms, open 83 ms (no map drawn yet).

## 12.04
- Map drawing: a "world" picture (view + 30% of a view each way, at the zoom and display scale) is drawn once; pan steps only show another part; near its edge a new world keeps the overlap and draws only the strip (shift a sixth of a view ahead). Hexes are drawn one shape at a time (a cached Path2D moved to each hex): one big path of every hex took 0.7 s for 10,000 hexes in Chrome's software drawing.
- Zoom glides 110 ms (the world shown scaled), then the world is drawn sharp at the new zoom.
- perf12 (this machine, headless Chrome, software drawing): 2,500 hexes: pan 0.0 median, 7-13 ms when a strip is drawn; zoom 16 ms. 10,000: pan 0.0/0.3 fitted; zoom 42 ms fitted, 33 zoomed. Start 0.4 s / 0.7 s; open 0.1 s / 0.3 s.
- Choices you might notice: zooming glides; label font: Segoe UI on Windows, the system font elsewhere (LABEL_FONT in map.js); with hex borders off each hex is filled 0.6 px wider so no hairline shows between hexes.

## 12.05
- Icons come as an icon table per screen (looks.IconTable, each look sent once) and per-hex [id] or [id, pattern color]. Shapes in hex radii from icons.icon_contours and patterns.placed (one copy of the geometry); the screen scales them.
- The map cache became tiles (256 px, drawn ahead while idle, nearest first, 8 ms at a time; tiles far from the view let go): pan steps 0.1/0.4 ms at 2,500 and 10,000 hexes, every hex patterned, labels on.
- Small icons: kept as today: none below 11 px hex radius (ICON_MIN_SIZE). At 10,000 hexes fitted (5 px) every hex has a pattern of ~50 marks: too slow to keep.
- An icon drawn see-through (opacity < 1) is drawn whole into a scratch canvas, then laid on at its opacity, so its outline doesn't show through its fill.
- Text icons: the outline is the browser's stroked text (2 x the old outline width) under the fill, not Tk's four offset copies.

## 12.06
- shadows.band_shapes: a free end's inner point is where the band's inner line meets the next side (width 0), so the end lies along it at full width (the V comes from that on both hexes). test_stage11 test_band_shapes_join_and_miter's free-end check changed (Tests changed).
- New screen: bands black at 0.45 over whatever is under (photos too: Stage 11 used a photo's average color); drawn after all paint. With borders off, hexes are filled a hair wider, then again at their own size, so no paint line shows between band and higher hex.
- Stage 11's known issue "a pattern mark's edge keeps the unshaded color over a drop shadow": not in the new screen (marks are drawn smooth over the band). The marks themselves aren't darkened over a band (icons are over shadows), as in Stage 11.
- Shot of the picture's spot: /tmp/spot.png made by shadow_spot (tests/test_screen_stage12.py) at 143 px, 890x405.

## 12.07
- Routes: the screen asks for its zoom's routes (op "routes", 120 ms after the zoom settles); the engine sends route_joints.geometry's strokes in map pixels at that size, and again whenever routes, route styles or tags change. Meanwhile the last zoom's are scaled.
- Portal markers: looks' "m" (marker icons through the icon table; ["ring", x, y] for pre-7.18 portals), drawn with the icons' size cutoff and faded with the working Level, as today.
- Image layers: drawn by the browser (with or without Pillow) with the crop's pixels; each hex's share where Levels over the image cover it comes from the engine (looks' "v", Renderer.image_cover); a mask per tile. Borders over image layers (12.09 rule) take the place of Stage 11's gap lines in the image's mask.

## 12.08
- Other Levels: engine computes strengths (eye opacity; Air 0.28 where the working Level's air sees a Level, kept hex by hex per screen, `Screen.air_reach`) and sends each Level's routes (at the screen's zoom) and markers by hex. The screen draws each Level's routes whole into a scratch, then lays it on at its strength (real transparency: no mixing toward the colors under them). So Stage 11's known issue "other Levels' faded routes keep their old mix over a just-painted hex" is gone.
- Z/X/G/B and Alt+click: requests level.step, level.ghost, scale.up, scale.dive, scale.show, level.show; their status words come back as reply notes (the status bar shows them from 12.10). A snapshot after a Scale change carries "fit" (small hexes to fit to) and "land" (a hex to select and centre), as app._land and _fit_to.
- The toolbar's Level control and breadcrumb come with the toolbar (12.10); the snapshot already carries "levels", "crumbs", "scales".

## 12.09
- The order lives in map.js LAYERS (with the comment listing what each is); marks and labels on their own canvases above. "litRoute" is in the order with no drawer until Stage 13.
- Borders over shadows: a shadowed side keeps its full border (S11-52's bands-over-the-gap is gone). Pattern icons stay cut inside the borders (S11-62), so they don't cover them; other icons and routes are over the borders.
- The pan test: tests/test_screen_stage12.py Step1209PanTest (both panning and painting hex by hex), checks paint, bands, pattern marks and labels by pixels in every other hex on screen.

## 12.10
- hexmap/screen: frame.js (layout, toolbar, Level control, breadcrumb, status bar), menus.js (MenuBar), tips.js (Tips), panels.js (SidePanel, Divider, Stash), floating.js (Spot, Floater, follow), uiicons.js (uiIcon, setIcon), dialogs.takeTyping.
- Engine: FRAME_SETTINGS (left_width, screen_left_collapsed, floating, stashed) are sent and settable, with SETTING_CHECKS; key_table has "labels" (as the menus show keys, Cmd/Option on macOS); map_info has "status" (counts cached per sheet, cleared by changes to cells, tags, rules, grid, Levels) and "others_shown".
- Drags (divider, floating headers) follow the pointer at the window level, not with pointer capture (capture didn't follow CDP's moves in headless Chrome).
- Stash keys of panels the new screen doesn't have (the old screen's sections) are kept in "stashed" untouched.

## 12.11
- Engine ops: new, open (path or the system's Open window), save ({as} for Save As; returns saved, note, missing), quit (quitting flag; stops when the window goes or after QUIT_WAIT), clear_paint ({dont_ask}), selection.clear. Engine.notices: the start map's "Open failed" / "Newer map", sent in the first DM snapshot.
- Settings: auto_expand (settable), dont_ask (read; set by clear_paint).
- Both ways (test_stage12 Step1211BothWaysTest): a map with everything (stage12_helpers.build_everything) and the user's Starter Map (HEXPLORE_STARTER_MAP=path; from the project, not in the repo): saved by the new screen, opened in the old (HexMapApp.load_path), saved by the old (_write), opened in the new: the same map.json bytes each way. Starter Map sha256 68029b2f... unchanged.

## 12.12
- Keys in the new screen: Orthodox and Southpaw (shortcut_layout) with the person's changes (shortcuts), from the engine's key table. Built: tool.select, tool.paint, view.fit, view.labels, view.gaps, view.pan_*, level.down/up/ghost, scale.up, file.save/save_as, edit.undo/redo/clear_selection; with no key by default: view.zoom_in/out, view.other_routes/portals, view.auto_expand, file.new/open. Not built (keys kept, do nothing): tool.stamp/move/erase/path/link, mode.*, find.focus, file.export, the hover routes (12.14 brings view.hover*), scale.dive (Alt+click works), edit.* windows.
- Tests: Step1212OrthodoxTest, Step1212SouthpawTest, Step1212ChangedKeysTest.

## 12.13
- themes.py: LIGHT_PITCHED (the table's ten columns), LIGHT_THEMES (light_rules), EVERY_BUILTIN, EVERY_BUILTIN_IDS (storage drops a user theme with any built-in's id), Theme.is_light, empty_hex, LIGHT_WARNING, LIGHT_DISABLED, LIGHT_EMPTY_SHARE; work_out(given, light).
- Engine: all_themes, theme_message (id, colors, light, empty), theme_list; "theme" settable (checked against the themes there are); a theme change sends the theme with the change and every look again.
- The light themes' worked-out colors:

| Theme | button under pointer | accent under pointer | disabled | map-only tags | warning | empty hex |
|---|---|---|---|---|---|---|
| A Color Similar to Slate | #d1d6d6 | #2b4848 | #9ca3a3 | #284343 | #a34a00 | #c5caca |
| A Deep Commitment to Purple | #d7d0d6 | #6d3862 | #a49aa2 | #633359 | #a34a00 | #cbc3ca |
| Aged Moustache Grey | #d3d3d3 | #6b6b6b | #a0a0a0 | #606060 | #a34a00 | #c7c7c7 |
| An Extraordinary Abundance of Tinge | #cccccc | #5c5c5c | #9b9b9b | #535353 | #a34a00 | #c7c7c7 |
| Dark Salmon Injustice | #dcc4bd | #9c3d1d | #a49691 | #8b381c | #a34a00 | #d3c1bc |
| The Color of a Gentlemann's Business Pants | #dcd9bd | #aaa042 | #a4a291 | #736a14 | #a34a00 | #d3d0bc |
| Pink as Hell (Light) | #dcbdcc | #b4055c | #a4919b | #9f0753 | #a34a00 | #d3bcc7 |
| Waterlogged Lab Coat (Light) | #d2d5d5 | #89a4a7 | #9da1a2 | #526c6f | #a34a00 | #c6c9c9 |
| A Distinctive Lack of Hue (Light) | #d3d3d3 | #171717 | #a0a0a0 | #181818 | #a34a00 | #c7c7c7 |
| Peculiarly Drab Tincture (Light) | #d5cec4 | #856334 | #a19c94 | #77592f | #a34a00 | #cec8c1 |
| A Mann's Mint (Light) | #c6d7c2 | #70a960 | #97a293 | #3c722d | #a34a00 | #c3cfbf |

## 12.14
- Engine: op "hover" {h} (describe.for_screen: content, route samples, portals with far ends, the status text, for what the person may see), op "portal.go" {end} (app.follow_link: same sheet centres and selects; another sheet lands there). HOVER_SETTINGS settable: hover_visible, hover_position, hover_docked, hover_folds, hover_crossing/bordering/endpoints, collapsed_sections ("Hover" folds the docked window).
- Screen: hover.js (HoverWindow, HoverView), the map's hovered hex (pointer and view moves; leaving onto .hx-keeps-hover keeps it), marksChanged (only the marks canvas), outline (render._poly 0.97, line width render.line_width). One hover request at a time, the latest wins; changes re-ask for the hex hovered.
- perf12 hover (this machine, headless): 10,000 hexes 4.4 ms fitted / 4.5 zoomed (median; the engine's answer and the marks drawn), the map drawn 0 times.
- Settings a screen sets are kept as set there until the engine echoes them (main.js withPending): two settings set in a row could otherwise be taken back for a moment by the first one's broadcast.

## 12.15
- Engine: op "select" {how: click|toggle|set, h, hexes, add, anchor} (model.Selection; seals the history as app.selection_changed), selection changes the engine makes (B, a portal, a new map) sent as "selection" in the change (Screen.sent_selection).
- Screen: select.js (Selection mirrors model.Selection; SelectTool: drawn selection, anchor thicker, neighbors, the line with dots, the box in the accent), map.onLeftDown, panels.Section and legendHex (the Overlays section).

## 12.16
- Engine: strip_of (palettes, active, items with kind, fill, icons as [ref] or [ref, mark color]; describe.swatch_icons orders them as inherited_icons: the tags' pattern by priority, the swatch's icons, the tag icon by priority), paint_of (fill, link, outline color), both sent in the snapshot and when they change; op "palette" (use_palette; its change marked strip_only, so no hex is drawn again); _paint_hex grows the map near its edge when auto_expand is on (Document.expand_near, expand_maximum as the old screen's), noting the size limit once per stroke; Engine.notes go into the request's reply. Status counts are kept per sheet and only changed hexes are counted again.
- Screen: swatches.js (SwatchTool: row, strip with arrows when it doesn't fit, chips drawn once per swatch, size, display scale and theme and copied, icons with the map's IconLayer code on a pointy hexagon, photos from pic/, Shift+wheel, paint strokes, Shift+click fill), map.onShiftWheel.
- perf12 (this machine, 10,000 hexes): paint 4.5 ms fitted / 5.4 zoomed; stroke step 11 / 24 ms (median; the engine's flush is about 2.5 ms of it); palette switch 44 ms; strip redraw 1.2 ms with chips kept, 3.1 ms drawing every chip.
