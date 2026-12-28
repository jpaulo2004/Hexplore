# Hexplore: Stage 12 hand-off

Stage 12 builds the first part of **the new screen**. Hexplore is now an **engine** (the
plain-Python model, which holds the map, runs every change one at a time and works out
everything the screen shows) and a **screen** drawn with web tools, which opens in an
app window of its own. This stage builds the engine's door, the window, a test bench in
headless Chrome, the whole map (hexes, photos, icons, drop shadows with full-width
ends, routes, portals, image layers, Levels and Scales, hex borders over the shadows),
the frame (menus, toolbar, status bar, left panel, tooltips, floating panels), File and
Edit, your shortcuts in both layouts, themes with **eleven new light ones**, the hover
window, Select, and the Swatch Tool with chips that show their icons. The screen you
know stays as Stage 11 built it and is still the default: `Click here to start.exe`
opens it, and `Click here to start (new screen).exe` opens the new one.

## Where everything is

- **GitHub:** `jpaulo2004/Hexplore`, branch `main`, the commit "Hexplore Stage 12",
  `692466a6988ba2adf5986f389ec0495758ee72f3`, pushed and checked. The work branch
  `stage-12-steps` (last commit `f0100cd`) could **not** be deleted from this chat: its
  connection to GitHub refuses deleting a branch. Everything on it is in the Stage 12
  commit, so it can be deleted on GitHub's Branches page, or by the director chat. (The
  copy of this hand-off in the zip and the commit, written before the push, says it is
  deleted.)
- **In the project:** `claude/stage-12-handoff.md` (this document) and
  `claude/stage-12-progress.md` (the step-by-step log, marked "Stage 12 complete").
  The brief is `claude/stage-12-prompt.md`; your list is `claude/stage-12-future-list.md`.
- **In the zip `hexmap-stage12.zip`:** the whole app with both launchers next to
  `main.py`, this document, `README.md`, `user_data/` and the screenshots in
  `ai-docs/screenshots/stage-12/`.
- **Your `user_data/`:** your Stage 11 folder (`Downloads\hexmap-stage11` on p3) couldn't
  be reached from this chat (it was linked to p1), so the zip and the commit carry the
  repository's `user_data/`, which is Stage 10's. Copy your own `user_data/` over it
  when you unzip, as before; both screens read it.

## What each step built

- **12.01 The engine's door.** A local server in the engine (`hexmap/server.py`,
  standard library only) serves the screen's files and the map's pictures and talks to
  each open screen over a WebSocket. Every request runs on one thread, one at a time, in
  the order it arrives. A screen that joins gets a snapshot of what it may see (every
  hex's look worked out, the Level stack, other Levels' faded routes and portals), then
  numbered changes as they happen, hex by hex during a stroke; a screen that misses a
  number catches up, and one that loses its connection reconnects by itself. Each
  screen has its own Level and Scale, pan, zoom and selection. Every Edit records who
  made it (only the DM for now), and what a person may see is decided in one place
  (`hexmap/visibility.py`). It listens on 127.0.0.1 only, needs a secret made at each
  start, and checks Host and Origin.
- **12.02 The window.** `py main.py --new-screen [map]` starts the engine and opens the
  screen in an app window (no tabs, address bar or browser menus) with Hexplore's icon
  and today's title. Its size and maximized state are remembered. The browser's own
  keys are off, so every Hexplore key reaches the app. Closing with unsaved changes asks
  Save / Don't Save / Cancel; the engine stops with the window, and the window says so
  in a message box if the engine stops first. Pictures show with or without Pillow.
- **12.03 The test bench.** The new screen's tests run in headless Google Chrome from
  the same `python -m unittest` run (skipped with a reason where Chrome is missing),
  driven from Python over Chrome's DevTools protocol; helpers for keys, the mouse,
  settling, reading what was drawn, screenshots, and failing on any console error.
  `dev-tools/perf12.py` times the new screen and `dev-tools/shot12.py` takes its
  screenshots.
- **12.04 The map: hexes and the view.** Paint, photos, tag looks, empty hexes, Air and
  Void on pointy-top and flat-top maps; hex borders and coordinate labels; every edge
  smooth (the smooth hexes parked in Stage 11's smoothing plan); panning and zooming as
  today (the zoom glides), sharp at every zoom and display scale; only what is near the
  view is drawn, in tiles drawn ahead while the screen is idle.
- **12.05 The map: icons.** Every icon as today, in `shown_icons` order, drawn from its
  shapes at the size on screen; text icons with or without Pillow; small icons as today.
- **12.06 The map: drop shadows, with full-width ends.** Bands keep their full width to
  their ends, as your confirmed words say; two lower hexes under one higher hex meet in
  one V; no line of the lower hex's paint between a band and the higher hex. Changed in
  the engine (`shadows.band_shapes`), so the screen you know, Showcase, export and the
  Elevation Shading window's preview have it too.
- **12.07 The map: routes, portals and image layers.** Every route style and joint (the
  engine draws the lines, the screen strokes them), portal markers (with the old yellow
  ring), image layers placed, turned, cropped and see-through, all with real
  transparency where the old screen mixed colors.
- **12.08 The map: Levels and Scales.** The Level stack with real see-through, Air and
  Void, Show Other Levels, other Levels' faded routes and portals; `Z`, `X`, `B`,
  `Alt`+click to dive, the big hexes around a dive.
- **12.09 The map: borders on top, and the pan test.** With Hex borders on, borders go
  over drop shadows, image layers and portal markers, under routes and icons; the
  map's own marks stay on top. The layer order is written in one place (`LAYERS` in
  `hexmap/screen/map.js`). The pan test stays in the suite.
- **12.10 The frame.** The menu bar (drawn in the theme, keys beside each command), the
  toolbar row (Select and Swatches, the tool's options row, the Level control, Undo,
  Redo, Clear paint), the breadcrumb, the status bar, the left panel with its divider
  and remembered width, View > Left Panel and Reset Panel Layout, tooltips on every
  control with today's delay, interface icons drawn from their SVGs, and the floating
  panel piece (dragged by its header, kept inside the window, remembered, stashable).
- **12.11 File and Edit.** New Map, Open Map..., Save, Save As... and Quit with today's
  questions; the system's own Open and Save windows; Undo, Redo, Clear Paint (asking
  first) and Clear Selection; View > Auto-expand Canvas; a map given at the start opens.
  Maps go both ways between the screens with nothing lost (tested with a map that uses
  everything and with your Starter Map).
- **12.12 Shortcuts.** Your keys in Orthodox or Southpaw with the ones you changed, read
  as the old screen reads them; tool keys only in their tool; keys of commands not built
  yet do nothing and stay theirs; keys don't fire while typing.
- **12.13 Themes.** The eleven light themes from your table, the five dark ones renamed
  "(Dark)", View > Theme in Dark and Light sections, light grey empty hexes in light
  themes, every control checked for contrast in all twenty-three themes.
- **12.14 The hover window.** The hover outline; the window floating or docked, with its
  folds, Routes in the Hover Window and the status bar's text, in the old screen's
  words (the engine says them, `hexmap/describe.py`, checked hex by hex against the old
  screen). A hover redraws only the outline, never the map.
- **12.15 Select.** Click, Ctrl+click, Ctrl+drag, Shift+drag box, a plain drag pans,
  `Esc`; the selection in yellow; the left panel's Overlays on selected hex (Neighbors,
  Line to cursor). Each screen has its own selection.
- **12.16 The Swatch Tool and its chips.** The palette picker, the strip (scrolling,
  Shift+wheel), painting a stroke as one undo step, Shift+click fill, Air and Void,
  photo swatches; auto-tag rules, placeholder names and auto-expand in the engine.
  Every chip shows the icons a hex painted with it gets, drawn once per swatch, size
  and theme.
- **12.17 The launchers, hand back.** Both launchers rebuilt from one source for Stage
  12 and tested under Wine; a saved map says "Hexplore (stage 12)"; the restart test of
  what the new screen remembers. Timing the stroke row found two things, fixed: the
  engine now sends each message at once (it could wait up to 40 ms for the one before
  to be acknowledged), and perf12 turns Auto-expand off so the paint rows time painting.
  The Swatch Tool's options row showed with Select until a tool was picked; fixed.

## The new screen beside the old

| Part of the app | New screen |
|---|---|
| The map: paint, photos, tag looks, empty hexes, Air and Void, pointy and flat top | in the new screen |
| Icons, pattern icons, inherited icons | in the new screen |
| Drop shadows, Obstructed View shading (View > Elevation Shading) | in the new screen |
| Routes and joints, portal markers, image layers with crops | in the new screen |
| Levels, Show Other Levels, other Levels' routes and portals, Scales, diving, breadcrumb | in the new screen |
| Hex borders, coordinate labels (and their kind), panning, zooming, Fit Grid to Window | in the new screen |
| Select tool | in the new screen |
| Swatch Tool (palette picker, strip, chips, strokes, fill, Air and Void, photos) | in the new screen |
| Icon Tool, Move, Erase, Route Tool, Portal Tool | Stage 13 |
| Preview cards (the pointer resting on a chip), holding Space to freeze the hover | Stage 13 |
| Hover window (floating, docked, folds, Routes in the Hover Window) | in the new screen |
| Status bar | in the new screen |
| Menu bar: File (New, Open, Save, Save As, Quit) | in the new screen |
| File > Import Image..., Export Image... | Stage 15 (Export), Stage 14 (image layers' handles) |
| Edit: Undo, Redo, Clear Paint, Clear Selection | in the new screen |
| Edit: Palettes..., Icon Palettes..., Route Palettes..., Placeholder Names..., Auto-tag Rules..., Shortcuts... | Stage 15 |
| Edit > Find... and the Find section | Stage 14 |
| View: Fit, Zoom In and Out, Coordinate Labels and their kind, Hex Borders, Elevation Shading, Show Images on Other Scales, Routes and Portals from Other Levels, Left Panel, Hover Window, Routes in the Hover Window, Show Other Levels, Reset Panel Layout, Auto-expand Canvas, Theme | in the new screen |
| View > Elevation Shading... (the window) | Stage 15 |
| View > Right Panel, Hex details | Stage 14 |
| View > Theme > Edit Themes... (the theme manager and editor) | Stage 15 |
| Mode menu: Paint, Annotate, Showcase (`F1` to `F3`, `Tab`) | Stage 14 (the new screen works in Paint) |
| Help menu (Controls, Rule Syntax, Install Pillow, Show Warnings Again, About) | Stage 15 |
| Left panel: Overlays on selected hex (Neighbors, Line to cursor) | in the new screen (Range later) |
| Left panel: View, Layers, Scales, Grid, Icons, Tags, Tag priority sections | Stage 14 |
| Toolbar's Level control and the breadcrumb | in the new screen |
| Image layers' handles and crop mode | Stage 14 |
| Every editor and dialog window (portal dialog, New hex field, icon editor, ...) | Stage 15 |
| Floating panels, stash, Reset Panel Layout | in the new screen (the hover window and Overlays use them) |
| Tooltips, interface icons following the theme | in the new screen |
| Themes: twelve dark, eleven light | in the new screen (light ones only there) |
| Settings shared with the old screen (`user_data/settings.json`) | in the new screen |
| Online play (players, hosting, fog of war) | after the rebuild |

## Test results

| | Stage 11 | Stage 12 |
|---|---|---|
| With Pillow (Python 3.9 and 3.12) | 657 passed | **859 passed, 1 skipped (860 run)** |
| Without Pillow (Python 3.9 and 3.12) | 656 run, 21 skipped | **859 run, 18 skipped** |

New tests: `tests/test_stage12.py` (the engine and the server, no browser: 21 classes,
80 tests) and `tests/test_screen_stage12.py` (the new screen in headless Chrome: 123
tests in 28 classes, at least one per step, then `Step1217RestartTest`, which quits
and starts again and checks what the new screen remembers). Every Chrome test fails on
any error in the screen's console. The one test skipped with Pillow is the Starter Map
both ways test, which needs your map (`HEXPLORE_STARTER_MAP`, as it isn't in the
repository): run by hand, it passed both ways and the file was unchanged. Without
Pillow the 17 Pillow-only tests are skipped as before (the launcher tests read the built
programs with `pefile`, which was installed here). Chrome was Google Chrome for
Testing 158; the old screen's GUI tests ran under Xvfb.

## Performance

`dev-tools/perf12.py` (the new screen in headless Chrome) beside `dev-tools/perf11.py`
(the screen you know, under Xvfb), on the same machine: Linux, two cores, no graphics
card (Chrome draws in software), Python 3.12, a 1366 x 768 window, the default theme,
perf11's map (the biome tags with their colors, so every hex is patterned zoomed in, a
star on every 7th hex, coordinate labels on), drop shadows and hex borders on. "Fitted"
is the whole map in the window (8 px hexes at 2,500, 5 px at 10,000, the smallest),
"zoomed" is 42 px. Milliseconds, medians; where perf12 ran three times, the range of
the three medians. perf11 ran once (this machine's run-to-run noise is about 1 ms).

| 2,500 hexes | Screen you know (perf11) | New screen (perf12) |
|---|---|---|
| Start: to the map drawn | 490 to 550 (from the command) | 840 to 900 (from the engine starting; Chrome's own start adds about 200 here) |
| Open the map again | 124 to 128 | 283 |
| Pan step, fitted / zoomed | 4.0 / 3.1 | 0.1 / 0.1 to 0.2 |
| Zoom step, fitted / zoomed | 55 / 25 (a redraw) | 22 to 26 / 23 to 28 |
| Hover, fitted / zoomed | 4.7 (300 routes on the map) | 3.3 to 3.7 / 3.8 to 4.4 |
| Paint one hex, fitted / zoomed | 0.4 / 0.7 | 4.5 to 4.6 / 5.9 to 6.2 |
| A stroke's next hex, fitted / zoomed | (not timed) | 4.3 to 5.2 / 6.8 to 9.9 |
| Switch the Swatch Tool's palette | (not timed) | 8.0 to 10.3 |
| The strip drawn again: chips kept / first time | 0.3 / 3.4 | 1.9 to 2.2 / 3.5 to 6.3 |

| 10,000 hexes | Screen you know (perf11) | New screen (perf12) |
|---|---|---|
| Start: to the map drawn | 750 to 790 (from the command) | 1,190 to 1,340 (from the engine starting; Chrome's own start adds about 200 here) |
| Open the map again | 437 to 494 | 664 to 731 |
| Pan step, fitted / zoomed | 11.3 / 3.2 | 0.1 / 0.1 to 0.2 |
| Zoom step, fitted / zoomed | 219 / 23 (a redraw) | 58 to 73 / 23 to 29 |
| Hover, fitted / zoomed | 11.1 (300 routes on the map) | 3.5 to 5.1 / 3.5 to 6.2 |
| Paint one hex, fitted / zoomed | 2.0 / 0.6 | 4.5 / 5.6 to 5.7 |
| A stroke's next hex, fitted / zoomed | (not timed) | 4.3 to 4.9 / 7.5 to 8.3 |
| Switch the Swatch Tool's palette | (not timed) | 7.4 to 9.7 |
| The strip drawn again: chips kept / first time | 0.3 / 4.3 | 1.7 to 2.1 / 3.8 to 4.5 |

What this says:
- **Every pan step, hover, paint and stroke step is inside the targets** (16 ms at
  2,500 hexes, 33 ms at 10,000), with room to spare: the slowest median is a stroke
  step at 2,500 hexes zoomed in, 9.9 ms.
- **Panning costs almost nothing** in the new screen: the map is drawn in tiles ahead
  of time while the screen is idle, so a pan step only shows another part (0.1 ms
  against 3 to 11 ms). The pan test (12.09) checks that no hex is left half drawn.
- **Zooming** draws the tiles again at the new size: as fast as the old screen's redraw
  zoomed in, three to four times faster fitted, and it glides meanwhile.
- **Hovering** is a little quicker (the hover window's words come from the engine, and
  only the outline is drawn, never the map), and doesn't grow with the map.
- **Painting a hex takes longer, 4.5 to 6 ms against under 1 ms:** the paint goes to
  the engine and comes back worked out (tags, auto-tags, the shadows of its
  neighbors), then the screen draws it. That round trip is the price of the split, and
  it is what will let players see the same map; it is a quarter of the 16 ms target.
- **Starting and opening a map take longer** (the engine works out every hex's look for
  the screen, and the screen draws the tiles around the view too); about 0.9 s and
  1.3 s from the engine starting, plus Chrome's own start.
- **The palette switch** first measured 44 ms: a message could wait for the one before
  it to be acknowledged (Nagle's algorithm with delayed acknowledgements, up to 40 ms).
  The engine now sends each message at once (12.17): the switch takes 8 to 10 ms, and
  stroke steps lost their slow ones too. perf12 also turns Auto-expand off now, so its
  paint rows time painting, not the map growing at its edge (see Known issues).
- The old screen's numbers are perf11's, which times its own work in the same process;
  the new screen's are from the request to the frame that shows it, the trip through
  the engine included.


## Try it: a checklist

1. **Double-click `Click here to start (new screen).exe`.** If Windows says it
   "protected your PC", choose **More info**, then **Run anyway** (the same for
   `Click here to start.exe` the first time). The new screen opens in a window of its
   own with your theme and an empty map.
2. **File > Open Map...** and open your Starter Map: the system's own Open window. The
   map is drawn as in the screen you know, smoother: patterns, drop shadows, the river
   and roads, the stars.
3. Zoom with the wheel (it glides), pan with a right- or middle-drag, press `F` to fit.
   Press `V` (hex borders) and `C` (coordinate labels); try **View > Axial / Cube /
   Offset Coordinates**.
4. Zoom right in where a mountain or the badlands meet lower hexes: the shadows run at
   full width to their ends and meet in a V; with borders on, the borders lie over the
   bands, the river over the borders, the stars over everything.
5. Press `X` and `Z` to go up and down the Levels (the Level control in the toolbar row
   says where you are), and `G` to show the other Levels through Air; the other Levels'
   routes and portals show faded. **View > Routes from Other Levels** turns theirs off.
6. Move the pointer over hexes: the white outline, the hover window (bottom left) and
   the status bar follow. Click the hover window's fold rows; drag it by its header;
   press its dock button: it goes to the top of the left panel. **View > Hover Window**
   puts it away and brings it back.
7. Press `1` (Select): click a hex, Ctrl+click others, Ctrl+drag, Shift+drag a box,
   `Esc`. Open the left panel (the strip at the left, or View > Left Panel) and its
   stashed **Overlays on selected hex**: tick Neighbors and Line to cursor.
8. Press `2` (the Swatch Tool): the chips show each swatch's pattern and icons. Paint a
   stroke, then `Ctrl+Z` takes it back in one step; Shift+click fills; Shift+wheel steps
   through the swatches; pick **Underground** in the palette picker.
9. **View > Theme**: the Dark section, then the Light one. Pick **A Mann's Mint
   (Light)**: everything recolors at once, and empty hexes turn light grey.
10. **File > Save As...** to a new file, then open that file in the screen you know
    (`Click here to start.exe`): the same map. Paint something there, save, and open it
    in the new screen again.
11. Change something and close the window: Save / Don't Save / Cancel. Cancel brings
    the window back.
12. Start the new screen again: the theme, the left panel and its width, the hover
    window's place, dock and folds, Hex borders and Auto-expand Canvas are as you left
    them.

## Keys in the new screen

Your layout (Orthodox or Southpaw) and every key you changed in the screen you know
(Edit > Shortcuts...) work in the new screen. No key was added or changed in Stage 12.
Keys of commands the new screen doesn't have yet (the other tools, the modes, Find,
Export, the editor windows) do nothing there and stay theirs.

| Command | Orthodox | Southpaw |
|---|---|---|
| Select | `1` | `0` |
| Swatch Tool | `2` | `9` |
| Fit grid to window | `F` | `J` |
| Coordinate labels | `C` | `,` |
| Hex borders | `V` | `M` |
| Pan left / right / up / down | `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` | `Alt+K` / `Alt+;` / `Alt+O` / `Alt+L` |
| Level down / up | `Z` / `X` | `/` / `.` |
| Show other Levels | `G` | `H` |
| Back up one Scale | `B` | `N` |
| Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` | the same |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y` | the same |
| Clear selection | `Esc` | `Esc` |
| The first menu | `F10` | (`F10` is Showcase's key in Southpaw, not built yet) |
| Zoom in, Zoom out, New map, Open map, Hover window, Routes in the hover window, Routes and Portals from other Levels, Auto-expand canvas | none | none |

The mouse: right or middle drag pans, the wheel zooms, `Alt`+click shows a hex at the
next smaller Scale; Select and the Swatch Tool as in Stage 11's table; Shift+wheel steps
through the Swatch Tool's strip. On macOS `Ctrl` is `Cmd` and `Alt` is `Option`.

**Keys the window can't take:** none found. In Chrome's app window on Linux every key
reaches Hexplore, Ctrl+W, Ctrl+N, Ctrl+T, Ctrl+Tab, F11 and F12 included (tested with
real key presses). Edge on Windows and Chrome on macOS were not tried; no default key
of either layout is one a browser keeps for itself (Alt+F4 closes the window, as any
window).

## Stage 9 to 11 known issues the new screen doesn't have

- **Menus take the theme's colors only on Linux** (Stage 10): the new screen draws its
  menus itself, in the theme, on every system.
- **Windows of their own keep their colors until opened again** after a theme switch
  (Stage 10): everything the new screen shows recolors at once, its message boxes
  included.
- **Without Pillow, text icons show an empty square** (Stage 10): the new screen draws
  letters itself, with or without Pillow (on the map and on the chips; the icon menus
  come in Stage 13). Photos and image layers also show without Pillow.
- **The "▸" mark is a font glyph** (Stage 10): the new screen's submenu mark is a shape.
- **A pattern mark's edge keeps the unshaded color over a drop shadow** (S11-65): marks
  are drawn smooth over the bands.
- **Other Levels' faded routes keep their old mix over a just-painted hex** (S11-19):
  they are drawn see-through for real, so there is no mix to go stale.
- **Image layers mix approximately under a part-transparent Level** (Stages 7 and 8):
  real see-through.
- **Two monitors at different scales** (Stage 9): the window is drawn at each monitor's
  scale by the browser itself, sharp as soon as it is there (untested on Windows).
- **At 1280 pixels the Swatch Tool's strip shows about two swatches** (S9-53): with the
  new screen's toolbar row, 13 of the 23 chips show at 1280 pixels (Air, Void and
  eleven swatches; 16 at 1366).

## Choices you might notice

The map:
- **Drop shadow ends (12.06):** each band keeps its full width to its end; where it
  reaches a side of the lower hex that gets no band, its end lies along that side; two
  lower hexes under one higher hex meet in one V; no line of the lower hex's paint by
  the band. Changed in the engine, so the screen you know, Showcase, export and the
  Elevation Shading window's preview have it too (screenshot 03).
- **Differs from your picture (12.06):** at the foot of the lower V's right arm (where
  that band meets the tan hex's side shared with another tan hex), your picture cuts the
  band straight down, in line with the red hex's side. The new screen ends it along the
  tan hex's own side there, as your words say ("its end lies along it"), so its foot
  reaches about 15 px further right at this size. Everything else in screenshot 03
  matches the picture.
- **Borders over the bands (12.09, S11-52):** with Hex borders on, a shadowed side keeps
  its full border; Stage 11's bands started at the hex's outline, over the border gap,
  which left those borders half as thick (screenshot 04).
- **Borders under routes and icons (12.09):** borders are drawn over drop shadows, image
  layers and portal markers, under other Levels' faded routes, routes and icons; icons
  stay over routes. Pattern icons stay cut inside the borders (S11-62) (screenshot 04).
- **Drop shadows are black at 45% over whatever is under them** (12.06), photos
  included; Stage 11 mixed toward the photo's average color.
- **Zooming glides** (about 0.1 s) instead of jumping (12.04, confirmed 2026-12-01).
- **With Hex borders off** each hex is filled a hair wider so no hairline shows between
  hexes (12.04).
- **Small icons:** none below 11 px hexes, as today (12.05): at 10,000 hexes fitted
  every hex has a pattern of about 50 marks, too slow to keep.
- **Text icons** are outlined with the browser's stroked text (twice the old outline
  width) under the fill, not Tk's four offset copies (12.05).
- **Coordinate labels and all text** use the system's own font: Segoe UI on Windows, the
  system font on macOS, DejaVu Sans or Noto Sans on Linux, at today's sizes (13 px for
  text, Tk's 10 pt; 12 px small text and headers) (12.10).

The frame and the files:
- **The left panel starts folded** (12.10, its own key `screen_left_collapsed`): it holds
  only the docked hover window, the Overlays section and the stash buttons in Stage 12,
  so the map gets the room until you open it. Its width (`left_width`) is shared with
  the screen you know.
- **The Level control** (Up, the Level's name and place, Down, Show other Levels) sits in
  the toolbar row at the right, shown when the map has more than one Level (12.10).
- **Menus:** no Mode or Help menu yet (nothing in them is built); `F10` opens the first
  menu as Tk does, unless the layout gives `F10` a command (Southpaw's Showcase).
- **Tooltips** also on disabled buttons (as Tk's) and on the breadcrumb's earlier
  Scales (12.10).
- **View > Reset Panel Layout** puts back what the new screen has (its stashed and
  floating panels, the left panel's width); the old screen's sections are left as they
  are (12.10).
- **Open and Save** use the system's own windows (tkinter's, from the engine); while one
  is open the map waits for it, as today (12.11).
- **Questions** (Save changes?, Clear Paint with Don't ask again, Open failed, Save
  failed, Newer map, Missing photos) are drawn by the screen in the theme, word for word
  as today; only the question on closing the window is a system window (12.02, 12.11).
- **File > Quit** closes the app window and stops the engine (12.11).
- **New settings keys,** the new screen's own: `screen_window_size`,
  `screen_window_zoomed` (12.02), `screen_left_collapsed` (12.10). Everything else is
  shared with the screen you know.
- **What opens the window (12.02):** on Windows, Microsoft Edge's app window (every
  Windows 11 has Edge; Chrome if Edge is missing, else the default browser in a tab);
  on macOS and Linux, Chrome, Edge or Chromium's app window, else the default browser in
  a tab. The window's browser keeps a profile of its own, outside the Hexplore folder.
- **Keys while typing** in a text box: the plain keys are the text's; Ctrl and Cmd
  combinations and the function keys still run their commands, as today, except the
  ones a text box uses (Ctrl+A, C, V, X, Z, Y) (12.12).

Themes:
- **Five dark themes renamed** (12.13): Pink as Hell (Dark), Waterlogged Lab Coat (Dark),
  A Distinctive Lack of Hue (Dark), Peculiarly Drab Tincture (Dark), A Mann's Mint
  (Dark); their ids and colors are unchanged, so a saved choice stays. The screen you
  know shows the new names.
- **The empty hex in light themes** is the map background 12% of the way to the text,
  1.25:1 against the map (the dark themes' empty hex is 1.35:1 on Classic's map):
  A Color Similar to Slate `#c5caca`, A Deep Commitment to Purple `#cbc3ca`, Aged
  Moustache Grey `#c7c7c7`, An Extraordinary Abundance of Tinge `#c7c7c7`, Dark Salmon
  Injustice `#d3c1bc`, Gentlemann's Business Pants `#d3d0bc`, Pink as Hell (Light)
  `#d3bcc7`, Waterlogged Lab Coat (Light) `#c6c9c9`, A Distinctive Lack of Hue (Light)
  `#c7c7c7`, Peculiarly Drab Tincture (Light) `#cec8c1`, A Mann's Mint (Light)
  `#c3cfbf`. Patterns on unpainted hexes follow it. Dark themes keep `#262b35`.
- **Hex borders in light themes** are light: a border is the map's background between
  the hexes, as in every theme (screenshots 08 to 10).
- **Roles adjusted for light themes** (12.13), where 10.13's dark rules read badly on a
  light window: the accent under the pointer moves away from the text on the accent
  (darker where that text is white, lighter where it is dark); map-only tags are the
  accent 32% toward the text (not toward white); disabled text is the text 60% toward
  the panels (70% in dark themes reads too faint on light); the warning color is
  `#a34a00` (Classic's orange reads 1.5:1 on light panels). The table's on-accent colors
  give 4.0:1 or more (Aged Moustache Grey, Gentlemann's and A Mann's Mint (Light) are
  the lowest).
- **Your own themes** go in the Light section when their background is lighter than
  their text (by luminance), else in Dark (12.13).
- **The screen you know with a light theme picked** opens in Color No. 216-190-216 and
  leaves the choice as it is: it doesn't know the light themes' ids, and treats them as
  any theme it doesn't have (12.13).
- **View > Theme** has no Edit Themes... yet (the theme editor comes in Stage 15); your
  own themes come after a line in their section.

The hover window, Select and the Swatch Tool:
- **The hover window's folds** are in today's order (Coordinates, Routes, Portals, Tags &
  Fields, Icons); the brief listed them in another order (12.14).
- **Docked,** the hover window is a section at the top of the left panel ("HOVER",
  folding as one, with stash and undock buttons); the old screen's pop-out button isn't
  there yet. New tooltips: the floating window's dock button ("Put it at the top of the
  left panel") and the docked header ("Fold or unfold the hover window") (12.14).
- **Select** as today: a plain drag pans, Ctrl+drag gathers, Shift+drag boxes. A
  double-click does nothing yet (it opens Hex details, Stage 14). The Overlays section
  has Neighbors and Line to cursor (Range comes later) and starts stashed, as in the old
  screen (12.15).
- **The Swatch Tool's row** has the palette picker (without Edit palettes... until the
  palette editor comes), the strip and the swatch in use; no + to add a swatch and no
  Custom... yet. The swatch in use at the row's end shows its icons too. Chips are
  pointy-top, as today, on flat-top maps too (12.16, screenshots 14 and 15).
- **The strip at 1280 pixels** shows 13 of the 23 chips on Terrain & Biomes (the old
  screen's showed about two, S9-53).

Files and launchers:
- **A saved map says "Hexplore (stage 12)"** in its `app` key; the file stays version 2.
- **The launchers' version information** names Stage 12 ("Hexplore launcher (Stage 12)"
  and "Hexplore launcher (Stage 12, new screen)"); the new screen's is built from the
  same source with `NEW_SCREEN` set (`launcher/build.md`).


## Tests changed

Tests of older behavior this stage changes:
- **12.02:** test_stage10 Step1002NamesTest: its list of internal strings also holds the
  Windows registry path `app_window.py` reads (a string with a space that no one reads).
- **12.06:** test_stage11 `test_band_shapes_join_and_miter`: a band's free end now lies
  along the next side at full width (your words), not narrowing into the corner.
- **12.13:** test_stage10 Step1014BuiltinThemesTest (NAMES: the five "(Dark)" names);
  test_gui_stage10 `test_10_15` (the theme editor's copy of Pink as Hell is "Pink as
  Hell (Dark) (copy)", the new name shown by the old screen by itself).
- **12.17:** test_stage11 Step1117LauncherTest (checks that the launcher names a stage,
  not Stage 11; Stage 12's test checks which); test_gui_stage11
  `test_11_17_started_as_the_launcher_starts_it` (a saved map names the current stage).

## For the icon redesign

- **Interface icons:** no id was added or removed (`assets/ui-icons` is as Stage 11
  left it). The new screen draws each one from its SVG (`assets/ui-icons/svg/<id>.svg`)
  at its size on screen, in the theme's colors, so a redesigned SVG drops in as before;
  the PNGs stay for the screen you know.
- The chips' Air and Void symbols, the ring round the swatch in use and the menus'
  check boxes use the same ids as today (`air`, `void`, `swatch-ring`, `ttk-check`,
  `ttk-check-on`).

## Known issues

- **The launchers are tested under Wine 9.0, not on Windows:** both found pythonw on
  PATH with a dropped map, `--new-screen` passed first by the new screen's, a Python
  from the registry, Python's error box (each naming its own log) and the no-Python box
  (screenshots 17 and 18).
- **The new screen's window was not tried on Windows** (or macOS). What was tested
  instead: on Linux under Xvfb, the real app window (Chrome's `--app` window) with real
  key presses through XTest, its size and maximized state kept, closing with unsaved
  changes, the engine stopping with it, and reconnecting after a reload; and every
  part of the screen in headless Chrome. On Windows it opens with Microsoft Edge's app
  window (`msedge --app`), found where Windows installs it or through the registry;
  if Edge were missing it tries Chrome, then the default browser in a tab.
- **Closing with unsaved changes** asks in a small system window just after the app
  window has closed (a browser window can't hold its closing for a question); Cancel
  opens the app window again where it was.
- **The Open and Save windows** are tkinter's; on Windows they are given an invisible
  always-on-top parent so they open in front of the app window (untested on Windows).
- **A stroke that grows the map** (Auto-expand Canvas, at the map's edge) sends the
  whole map again for that step: about 45 ms at 2,500 hexes.
- **Zooming at 10,000 hexes fitted** takes about 50 ms a step (the tiles drawn again at
  the new size); the zoom glides meanwhile, so it doesn't jump, but the sharp picture
  comes a moment later.
- **Patterns over image layers** (Stage 11) as before: icons are over image layers.
- **Everything was tested on Linux**, with DejaVu Sans and Noto Sans, and speed was
  measured there only, on a two-core machine, in headless Chrome drawing without a
  graphics card.
- Stage 11's other known issues still apply to the screen you know, which is unchanged.

## For the next stage

**How the engine's door works** (`hexmap/door.py`, `hexmap/server.py`,
`hexmap/websocket.py`, `hexmap/looks.py`, `hexmap/visibility.py`):
- `Engine` runs one worker thread, the only one that touches the Document. Requests
  come in as `{"t": "req", "id", "op", "args"}`; `OPS` maps each op to a handler
  `op_<name>(engine, screen, args)`. After each job the engine flushes: the Document's
  change notices (`Document.listeners`, `model.Change`) become, per screen, numbered
  `change` messages ("these hexes look like this now", `looks.LookBuilder`), and only
  then the reply goes out. A handler raising `RequestError` or `EditBlocked` answers
  `ok: false` with the words to show.
- **Joining:** `hello` (with the screen's id and its last number, kept in the page's
  session storage) gets a snapshot (`Engine._snapshot`): map info, settings, theme,
  keys, view, Levels, stack, hexes, looks, fills, icons, image layers, routes, other
  Levels, crumbs, Scales, strip and paint. **Numbering:** every snapshot and change has
  `n`, per screen; a gap makes the screen send `catchup`, answered from the last
  messages the engine keeps for it (`Screen.log`) or, when they are gone, with a fresh
  snapshot. **Reconnecting:** `link.js` reconnects by
  itself and says hello with its last number.
- **A view per screen:** `Screen` keeps its own sheet (Level, Scale, focus), pan and
  zoom, selection (a `model.Selection` of its own), mode, paint, strip, route size and
  what it was sent. Before each request `Engine._enter` puts the screen's sheet on the
  Document (`doc._activate`) and its permissions and person on it; `_leave` follows an
  undo to its step's sheet (`Edit.view`) and sends that screen a snapshot. The
  Document's own `doc.sheet` and `doc.selection` stay the old screen's, which runs
  without the engine.
- **Who:** each `Screen` has a `person` (only the DM, `THE_DM`, now); `_enter` sets
  `doc.actor`, and every Edit records it (`Edit.who` in `history.py`).
- **What a person may see:** `visibility.sight_for(person)` gives each screen its
  `Sight`; every snapshot and change goes through it. The DM sees everything; the
  player view adds its rules there.
- **Settings** a screen may change are `SCREEN_SETTABLE`, checked by `SETTING_CHECKS`;
  every screen gets the new value. The screen keeps a value it set until the engine
  echoes it (`withPending` in `main.js`).

**How the screen draws** (`hexmap/screen/`, ES modules, no build step):
- **The layer order**, bottom to top, is `LAYERS` in `map.js`: hexes (paint, photos, tag
  looks), drop shadows, image layers, portal markers (other Levels' faded first), hex
  borders, other Levels' faded routes, the lit route (Stage 13, no drawer yet), routes,
  icons; then on canvases of their own the marks (Find, selection, hover outline,
  tools' lines) and coordinate labels.
- **What comes ready from the engine:** each hex's look (paint or photo, tag look,
  Air/Void mix, stack strengths, the bands' polygons from `shadows.band_shapes`, its
  icons as ids into a per-screen icon table, `looks.IconTable`, with pattern marks
  placed by `patterns.placed`), the routes' strokes at the screen's zoom
  (`route_joints.geometry`, asked for with `routes` after a zoom), image layers'
  placement and each hex's cover, other Levels' strengths, the hover window's words
  (`describe.py`), the status counts, the strip's chips. The screen does only small hex
  math (`hexmath.js`, tested against `hexmath.py`).
- **Tiles:** the map is drawn in 256 px tiles, those in view first, those around while
  idle; a change redraws only the tiles its hexes touch.

**The floating panel piece:** `floating.js` (`Floater`: a header with its name, grip
and tool buttons, dragged within the window, `Spot` saved under `floating`, stashed
through `panels.Stash`, `follow()` for drags). `panels.js` has the left panel
(`SidePanel`), its `Divider`, the `Stash` and `Section` (a foldable, stashable left-panel
section). Stage 13's and 14's panels should be Floaters and Sections.

**Themes in the screen:** `theme.js` sets every role of `themes.py` as a CSS variable,
`--hx-<role>`; everything takes its colors from those. The engine sends `theme` with
`colors`, `light` and `empty` (the empty hex); a theme change sends it again with every
look. `uiicons.js` maps Classic's icon colors to roles.

**The test bench and perf12:** `tests/chrome.py` (`Browser`, `Page`, `ScreenCase`,
`XKeys`), `tests/stage12_helpers.py` (`ScreenClient`, `EngineCase`, `build_everything`),
`dev-tools/perf12.py N [rows]` (rows timed by the screen itself, `hexmap/screen/perf.js`;
add a row there for each new thing to time), `dev-tools/shot12.py`.

**What Stage 13 should reuse:** the Swatch Tool's strip and chips for the Icon Tool's
and Route Tool's strips (`swatches.js`: chips drawn once per item, size, display scale
and theme); `SelectTool`'s overlay drawing on the marks canvas for the tools' lines;
the hover window's request (`hover` op) for the preview cards; `Floater` for any panel;
the `stroke.*` ops' pattern (begin, hex, end as one undo step) for the Icon Tool and
Erase; `commands.js` and `keys.js` for new commands (a command not built is just
missing from `commands.js`).

## Screenshots

`ai-docs/screenshots/stage-12/` (headless Chrome and Xvfb on Linux, DejaVu Sans, your Starter
Map unless named):
- `01-old-and-new-starter-map-zoomed-out.png`, `02-old-and-new-starter-map-zoomed-in.png`:
  the screen you know (left) and the new screen (right), the same spot and hex size (14
  and 44 px).
- `03-shadow-ends-your-picture-and-the-new-screen.png`: the lower half of your picture
  (`ai-docs/mockups/stage-12/1-shadow-ends.png`) and the same spot in the new screen at
  the picture's size, Hex borders off, light from Top.
- `04-shadow-ends-borders-off-then-on-with-a-river-and-an-icon.png`: the same spot,
  Hex borders off, then on: full borders over the bands, a river over the borders, a
  star over both.
- `05-a-pan-across-a-zoomed-in-patterned-map.png`: three moments of a pan (right-drag,
  in small steps) across the Starter Map at 64 px.
- `06-levels-stacked-with-opacity-and-faded-routes.png`: the Sky Level (Air, with a sky
  island) over the Surface, Show other Levels on: the Surface seen through the Air,
  faded, with its routes.
- `07-an-image-layer-with-a-crop.png`: a picture over the Surface at 85%, cropped at
  each side.
- `08-light-theme-a-color-similar-to-slate.png`, `09-light-theme-dark-salmon-injustice.png`,
  `10-light-theme-a-manns-mint-light.png`: the map, the hover window and the View menu in
  three light themes.
- `11-view-theme-dark-and-light.png`: View > Theme with its Dark and Light sections.
- `12-hover-window-floating.png`, `13-hover-window-docked.png`: the hover window over a
  hex with routes, floating and docked, its folds open.
- `14-swatch-strip-terrain-and-biomes.png`, `15-swatch-strip-underground.png`: the
  Swatch Tool's row with patterned chips (at twice the size, a 2x display).
- `16-a-10000-hex-map-zoomed-out.png`: a 100 x 100 map painted with Terrain & Biomes,
  fitted (5 px hexes, the smallest).
- `17-launcher-new-screen-python-error-under-wine.png`,
  `18-launcher-no-python-under-wine.png`: the launchers' message boxes under Wine.
