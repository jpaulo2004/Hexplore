# Stage 13 dev notes (work branch only)

## Environment
- Python 3.9.25 and 3.12.13 (uv, python-build-standalone, Tk 8.6 / 9.0), venvs with and without Pillow; pefile in all.
- Run the suite from the repo: `xvfb-run -a python -m unittest discover tests` (Xvfb's default 1280x1024 screen: at 1600x1000 two Stage 7 GUI tests fail, the map fits differently).
- HEXPLORE_STARTER_MAP set to the project's Starter Map copied out.
- Baseline (3.12 + Pillow, Starter Map set): 860 run, all passed.

## 13.00
- shadows.bands returns `Banded` (a list with `.along`: corners where a stopping end lies along the next side). band_shapes: corners not in `along` end on the miter. A plain list keeps 12.06's ends (every end along).
- The picture's spot differs from tests' shadow_spot: the savanna is the 5th hex of the top row (col 4), not the 6th. `picture_spot` in tests/test_screen_stage13.py; A at (549, 206) of the map at 143 px matches the picture (found by a difference search).
- Difference image: only antialiasing along edges and pattern lines, and the white hex outline at the picture's bottom right (the old screen's hover outline in your screenshot; not a shadow).

## 13.01
- Engine: `hexmap/door_tools.py` holds the tools' requests (OPS merged into door.OPS); `stroke.begin` takes `tool` ("paint", "stamp"; "erase" at 13.05). The tools' words moved, unchanged, from ui/map_view.py to `hexmap/tool_words.py` (no tkinter), with `icon_text` from ui/icon_strip.py; the old screen imports them from there. The engine sends `hints` and `iconStrip` in the snapshot and on change.
- Screen: `StripRow` (swatches.js) is the strip row the Swatch, Icon and Route Tools share; `chipIcons` draws a chip's icons. `icontool.js`, `modkeys.js` (Shift/Ctrl/Alt held, for outlines and rows).
- A stroke also counts the hex under the pointer when it is let go (Chrome may fold the last move into the release).
- Tests: test_screen_stage12's Step1210 (the toolbar's tools) and Step1212 (unbuilt commands) read `TOOLS_BUILT` / `COMMANDS_BUILT_LATER`, which each step extends. Tool tests turn Auto-expand off (the map growing at the edge moves the hexes under the pointer).
- Perf (2,500 hexes, this machine): stamp 6.6 / 7.5 ms, a stroke's next hex 6.6 / 8.4 ms (fitted / zoomed medians), icon palette switch 9.8 ms.

## 13.02
- Landmarks are pattern icons (the same kind, `icons.PATTERN`), keyed "landmark/<file key>" in `patterns.PATTERNS` (loaded from `hexmap/landmark_data/`, the three files copied as they are). `Pattern.share` is each pattern's line width (3.4 or 3.6 of 200); `Mark.evenodd` marks a landmark's filled shape, its subpaths joined by `icons.keyhole` (Tk and Pillow fill even-odd; the new screen fills those marks with "evenodd", sent as filled 2).
- Ids: palettes `ipal_where_people_live`, `ipal_wonders_and_monuments`, `ipal_danger_and_mystery`; icons `p_landmark_<key>`; tags `t_landmark` and `t_landmark_<key>` (file keys: the evil tower's is `t_landmark_dark_tower`, the frontier outpost's `t_landmark_outpost`).
- `Document.carried_tags(icon)`: a landmark tag missing by id is found by path ("landmark" > name), so a library with its own landmark tags uses them. Library update "stage13-landmarks" (backup tag_library.before-stage13.json).
- Old tests changed: test_stage11 Step1101WaterTest.test_the_library_update and Step1115PatternsOnTagsTest.test_the_library_update, test_stage9 Step909OverworldTest.test_the_library_update and Step910TerrainValuesTest.test_the_library_update_gives_the_values, test_stage7 LibraryUpdateTest test_update, test_elevations_part and test_app_runs_it_once_and_records_it (the library updates that run include 13.02's: added to `done` or to the list expected); test_stage11 Step1114PatternIconsTest.test_both_files_load_whole (counts the swatch patterns, not the landmarks); test_tags TagTreeTest.test_paths_and_ancestors (the top tags end with landmark); test_gui_stage7 test_7_11 (finds the tag it made, not the landmark "ruins").
- Perf: landmarkpan (2,500 hexes zoomed, a landmark on every hex) 0.1 ms median, as the plain pan (tiles drawn ahead).

## 13.03
- Engine: `move.begin` (the hex or the selection, its ghost colors; refused where the mode doesn't allow moving), `move.plan` (the row's name and line, the ghost's color), `move.drop`, `move.cancel` in door_tools. Move's words moved unchanged from ui/move_tool.py to tool_words.py (IDLE_MOVE_TEXT, MOVE_NAMES, REFUSED_DROP, plan_text, done_text); the old screen imports them.
- Screen: `movetool.js`; the ghost on the marks canvas; Esc (edit.clear_selection's key) cancels a drag first.

## 13.04
- Engine: route_hits.py (no tkinter) holds the Route Tool's geometry, moved unchanged from ui/path_tool.py (snap, route, end_at, end_near, routes_near, route_at, sections_near, click_zone, route_reach) with its words (KIND_NAMES, KIND_TIPS, style_text); path_tool imports them. door_tools: `RouteView` (route_hits' view in the screen's map pixels at a given size), `routeStrip` (palettes, styles with their chips' strokes and lines, the style and placement), `route_style`, `route_palette`, `route_kind`, `route.at` (the lit route's line as drawn, joints too), `route.begin` / `route.drag` / `route.end` / `route.cancel` (the draft's line in its style; one undo step), `route.menu`, `route.rename`, `route.restyle`.
- Screen: `routetool.js`; the draft on the marks canvas (a ring in the accent color at its last point); `dialogs.askText` (StringDialog's twin, for Rename...); `frame.radio`; map.js gives `onPointer` and `onRightClick` (a right press and release within 4 px; a right-drag still pans).
- The lit route: each tile is two canvases now, the map up to the other Levels' routes below, routes and icons above (`LAYERS` from "litRoute" on); the frame composes lower tiles, the light, upper tiles. A hover changes only the light; the tiles aren't drawn again (the Chrome test checks the map's counters).
- Old tests changed: test_screen_stage12's `TOOLS_BUILT` gains "Routes" and `COMMANDS_BUILT_LATER` "tool.path".
- Perf (10,000 hexes, 300 routes, this machine): routehover 10.1 / 10.3 ms, routepoint 4.8 / 3.1 ms (fitted / zoomed medians). perf12 waits for the routes it adds to arrive before timing, and takes them off after.

## 13.05
- Engine: Erase's modes (ERASE_MODES, ROUTES_ONLY, `erase_mode`) and the legend's words (CHIPS, TIPS, KEEP_TEXT, KEEP_TIP, KEYS, KEYS_TIP, `erased`, `text_on`) moved unchanged from ui/map_view.py and ui/erase_legend.py to tool_words.py; the old screen imports them. New: LEGEND_CHIPS / LEGEND_TIPS / `legend_lit` (four chips, the Tags chip's words in "& everything else"'s tooltip). door_tools: `eraseRow` (the chips, the keys line, the box, and all eight key combinations' modes, so the row and outline follow the keys with no round trip), `erase_keep`, `stroke.begin` with `tool: "erase"` and `keys`, `route.erase.begin` / `.drag` / `.end` / `.cancel` (RouteEraseGesture: a click deletes the route whole, a drag marks and cuts the sections crossed).
- Screen: `erasetool.js`; the marked sections on the marks canvas; `map.altPicks` stops Alt+click diving with Erase; the lit route's color comes from `routeTool.lightColor` (white with Routes, the erase salmon with Erase and Alt alone).
- Old tests changed: test_screen_stage12's `TOOLS_BUILT` gains "Erase" and `COMMANDS_BUILT_LATER` "tool.erase".

## 13.06
- Engine: the Portal Tool's words (WAY_NAMES, WAY_TIPS, MARKER_LABEL, MARKER_TIP, RANDOM_HUES, PORTAL_SAME_HEX, `portal_first_text`, `portal_made_text`) and the marker window's (MARKER_DEFAULT_TITLE / NOTE, MARKER_ONE_TITLE / NOTE, MARKER_WORDS) moved unchanged to tool_words.py from ui/link_tool.py, ui/dialogs.MarkerDialog, app.choose_default_marker and details._edit_marker, which import them. door_tools: `portalRow` (the ways, the marker and its chip's icon ids, the first hex as the screen marks it, the window's words and shapes), `link_way`, `portal.click` (first and second click, the refusals, one undo step), `portal.cancel`, `marker.look` (a marker's icon look for the window's preview), `link_marker` (the default marker, in the settings).
- Screen: `portaltool.js`; `markerwindow.js` (`markerWindow(ctx, opts)`, for Stage 14's Hex details' Marker... too: pass MARKER_ONE_TITLE / NOTE, the portal's way, `random: null`); `messageBox` takes a `body` part; menus sit above question boxes now (z-index), for the window's Shape dropdown.
- Old tests changed: test_screen_stage12's `TOOLS_BUILT` gains "Portals" and `COMMANDS_BUILT_LATER` "tool.link".

## 13.07
- Engine: `describe.swatch_card` (the title, and the folds' lines as the hover window writes them for a hex painted with the swatch: tags with "[color: ...]", the standard fields, the icons with their sources; a test checks they match `hex_parts` for every Terrain & Biomes and Underground swatch), `card.swatch`, and the setting `screen_card_folds` (the new screen's own, in SCREEN_SETTINGS / SCREEN_SETTABLE as CARD_SETTINGS).
- Screen: `previewcard.js` (`PreviewCard`: one piece, `attach(item, {content, picture})`; a 150 ms grace to cross from the item to the card); the swatch strip's items use it instead of a tooltip; `SwatchTool.drawHex` (the chip's drawing, shared with the card's large hex) and `cardPicture`.
- Perf: card (a swatch's card opened) 3.4 ms median at 2,500 hexes.
- Old tests changed: test_screen_stage12 Step1216SwatchToolTest.test_the_row_as_today (a chip's tooltip: now its preview card, and no tooltip).

## 13.08
- Engine: `describe.icon_card` and `describe.route_card` (the hover window's words for a hex stamped with the icon, or crossed by a route in the style; tests check them against `hex_parts`), `card.icon`, `card.route` (with its picture: the route's strokes through five hexes zigzagging across two rows).
- Screen: the Icon Tool's and the Route Tool's strip items use the card instead of a tooltip; `IconTool.cardPicture`, `RouteTool.cardPicture`.

## 13.09
- shortcuts.py: "view.freeze_hover", "Hold to freeze hover", View, Space (no mirror place, so Space in Southpaw too); the old screen's run_command does nothing with it, and its Edit > Shortcuts... lists it (tests/test_gui_stage13.py).
- Screen: `freeze.js` (`HoverFreeze`): the command's key press starts it (repeats change nothing), letting go of that key (by the key alone) or the window losing the focus ends it. `map.freeze` (the hovered hex and the pointer's spot kept, the spot in map units so it stays put through pans and zooms; left clicks on the map ignored), `map.hoverPoint()` (the Portal Tool's line), `frame.freezeHover` (the status bar's hover text kept, caught up on letting go), the card's and the tooltips' `frozen`, `routeTool.hover` returns while frozen. Letting go: the map's hover, the hover window and the lit route catch up; the card closes unless the pointer is on it or its item.
- Old tests changed: test_stage9 Step902ShortcutsTest.test_orthodox_defaults and test_southpaw_mirrors_every_default (their table of default keys gains Hold to freeze hover's Space, the same in both layouts).
- Tests also: Step13RestartTest (what the new screen keeps from Stage 13) and Step13BothScreensTest (a map from every tool's requests opens whole as the old screen opens maps).

## 13.10
- Launchers rebuilt with Zig 0.17.1 (the commands in `launcher/build.md`): launcher.rc and launcher.manifest name Stage 13 (13.0.0.0); both PE32+ x64 GUI, 75,264 bytes. Tested under Wine 9.0 (`launcher/wine-test/run.sh`), installed through apt.
- storage.APP_NAME = "Hexplore (stage 13)".
- screen.css: `.hx-tool-row` clips what doesn't fit at its end (`overflow-x: clip`), so a long row never runs under the Level control; `.hx-route-row` is a size container, and at 460 px or less Between hexes and Through hexes stack in two small lines. `.hx-menu` sits above the card and the floating panels (z-index 1100).
- Old tests changed: test_stage12 Step1217LauncherTest (checks the launchers and a saved map name a stage from 12 on, by a pattern on the stage number; test_a_saved_map_names_stage_12 became test_a_saved_map_names_its_stage). Step1310LaunchersTest checks Stage 13 by name.
- Screenshots: `dev-tools/shot13.py` (each shot by name; the old screen's Erase row grabbed from Xvfb with ImageMagick's import). perf12.py gains routehover, routepoint and card rows.

## Choices you might notice
- 13.00: the white outline at the bottom right of your picture is the old screen's hover outline; the new screen's shot has no pointer over the map, so it isn't there (the only spot the difference image shows besides antialiasing).
- 13.01: the Icon Tool stamps at each hex's own spot, as the old screen does with the left panel's "Stamp at the hex center" ticked (its start-up value); the box itself comes with the Icons section in Stage 14.
- 13.02: landmarks are cut to the hex, as the swatch patterns are (they are pattern icons); at size 1 every landmark lies inside its hex.
- 13.02: in the strips and menus a landmark is shown on a light hex (#dcd6c8), so its dark ink shows in every theme; on the map nothing is painted behind it.
- 13.03: while a Move drag would duplicate, the pointer is the browser's copy arrow; while it would land off the map, the not-allowed sign (the old screen's Tk pointers: plus, X); move and swap keep the four-way arrow (Tk's swap pointer has no browser twin).
- 13.03: the ghost is each hex's color at half strength (Tk's 50% stipple), outlined 2 px in the mode's color.
- 13.01: the pointer over the map follows the tool in the new screen now: a pencil for the Swatch Tool (Stage 12 left the arrow), a plus for the Icon Tool.
- 13.04: the route style strip has no + and its chips no right-click menu yet (Edit style..., Rename..., Delete): those come with Route Palettes in Stage 15, as the Swatch strip's editing does.
- 13.04: the lit route's outline is drawn with round ends and joins at the route's width plus two of the marks' line widths, as the old screen's canvas line.
- 13.05: Erase's row is chips, divider, keys line, then the box right after the keys line (they move left together, as the user's picture shows); the room left over is at the row's end. In a narrow window the keys line goes first, then the chips' end (the box is always whole, as S11-74 packs it). With a map of several Levels the Level control shares the toolbar: at 1,600 pixels the four chips, part of the keys line and the box show (the keys line's tooltip has it all); at 1,366 the keys line has no room and the last chips are cut; at 1,280 with three Levels the row has about 300 pixels, so only the box shows and its end is cut (screenshot 07; Known issues: Stage 14 should move or fold the Level control).
- 13.06: the marker window's Choose... opens the browser's color chooser (the old screen opens the system's); its Shape list is a dropdown like the strips' palette pickers.
- 13.07: a photo swatch's card is titled "Name (photo)", as its status bar line says, since a photo has no one color code; a swatch with no name shows its code alone.
- 13.07: the card lists the standard fields its tags give (Elevation, Obstructed View?), as the hover window shows for a painted hex; tags' own fields have no values until a hex gets them, so none show.
- 13.07: the card closes on a press anywhere but on it, a wheel, or the window going, as a tooltip does; between the swatch and the card the pointer has 0.15 s to cross the gap.
- 13.07: a section with nothing in it (Air and Void, a swatch with no tags or icons) isn't shown, so the card has no empty headers.
- 13.08: an icon's card: its name; the icon magnified on a hex the size of the swatch card's (a pattern or landmark on its hex's color, as in the strip; any other icon on an empty hex); Inherited Tags & Fields lists the tags it carries ("landmark > castle  [icon: castle (Where People Live)]") and their fields; Inherited Icons lists the icon itself, then what its tags bring, as the hover window lists a stamped hex.
- 13.08: a route style's card: its name; a stretch of the route in its style through five empty hexes zigzagging across two rows (so a curved or wavy style shows its bends), 280 by 150 px; under the headers the tags the style carries ("[route: Lava flow]") and any icons they bring. The built-in styles carry no tags, so their cards are the name and the picture.
- 13.09: while Space is held, a press anywhere but on the card doesn't close it (it closes when Space is let go and the pointer is on neither it nor its item); a tooltip already showing stays until the pointer presses or leaves the window.
- 13.09: with a modifier held, Space is another key (Shift+Space and so on run nothing), as every key works in the shortcuts.
- 13.04, 13.10: in a narrow toolbar row (the Level control beside it, about 1,366 pixels and under with several Levels) Between hexes and Through hexes stack in two small lines, so both stay whole; a tool's row still too long is cut at its end rather than running under the Level control.
