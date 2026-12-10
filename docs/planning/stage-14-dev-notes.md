# Stage 14 dev notes

Working notes for Stage 14 (the brief is `claude/stage-14a-prompt.md` in the user's
project). Short; the hand-off is written from them at the end.

## 14.00 The old screen frozen

- **Renames:** `hexmap/ui/` is `hexmap/legacy_ui/` (git mv); the old screen's window title
  says "LEGACY Hexplore". `hexmap/render.py` was split: what the engine, export and the
  new screen share (portal markers, coordinate labels, pattern colors, the fades:
  `LINK_MARK`, `MARKER_SPOTS`, `MARKER_SCALE`, `MARKER_INSIDE`, `marker_icon`,
  `label_text`, `label_px`, `pattern_color`, `COORD_MODES`, `DIM_AMOUNT`, `AIR_FADE`,
  `AROUND_AMOUNT`, `ICON_MIN_SIZE`) is `hexmap/marks.py`; the canvas drawing went to
  `hexmap/legacy_ui/render.py`. Dev tools only the old screen uses are
  `dev-tools/legacy_perf6.py` to `legacy_perf11.py`, `legacy_perf6_scales.py` and
  `legacy_shot.py`.
- **Imports of the old screen** outside `hexmap/legacy_ui/`, `tests/legacy_test_*.py` and
  `dev-tools/legacy_*.py`: only `main.py` (`--legacy`) and `dev-tools/shot13.py`'s
  `old_erase_row` (Stage 13's screenshot 07, kept as a record of that stage's shots).
  `Step1400FreezeTest` checks it.
- **`py main.py --legacy`** opened the Starter Map under Xvfb (tried by hand, Python 3.9
  and Tk 8.6), with one error on start in the console (`tagOrId "shadows" doesn't match
  any items`, from `update_stack`), which Stage 13's own code shows the same way here:
  left as it is (frozen).
- **The inventory** (`dev-tools/legacy_inventory.py`, run once under Xvfb with Python 3.9
  and Tk 8.6): `docs/planning/legacy-inventory/`, a `.json` and a `.png` per piece; the
  pieces it couldn't open are in `_missing.json` and below. It ran after the renames
  (they change no words: only the window title, which no piece shows). Texts with a
  digit, coordinates and the map's names are marked `"map": true`.

### Tests that left the run (14.00)

The old screen's GUI files were renamed whole; its classes and methods in the engine's
files moved to `tests/legacy_test_<file>.py` (a class whose tests touch the old screen
only in some methods keeps the others in place). 189 tests:

| File | Tests |
|---|---|
| `legacy_test_gui_smoke.py` | 1 |
| `legacy_test_gui_stage2.py` to `stage6.py` | 1, 1, 6, 5, 7 |
| `legacy_test_gui_stage7.py` | 27 |
| `legacy_test_gui_stage8.py` | 18 |
| `legacy_test_gui_stage9.py` | 19 |
| `legacy_test_gui_stage10.py` | 17 |
| `legacy_test_gui_stage11.py` | 18 |
| `legacy_test_gui_stage13.py` | 1 |
| `legacy_test_stage7.py` | 6 |
| `legacy_test_stage8.py` | 3 |
| `legacy_test_stage9.py` | 13 |
| `legacy_test_stage10.py` | 22 |
| `legacy_test_stage11.py` | 15 |
| `legacy_test_stage12.py` | 6 |
| `legacy_test_stage13.py` | 3 |

### Tests changed (14.00)

- `test_stage12` Step1206ShadingLooksTest.test_the_old_screen_draws_the_new_ends and
  `test_stage13` Step1300BandEndsTest.test_every_caller_passes_bands_straight_to_band_shapes:
  they read the old screen's `render.py` and `shading_panel.py` too; now only the engine's
  files (`export.py`, `looks.py`).

### Tests changed (14.01)

- `test_screen_stage12` Step1209BordersOnTopTest.test_the_order_is_written_in_one_place:
  `LAYERS` ends with `findDim` (Find's "Dim others").
- `test_screen_stage12` Step1210FrameTest.test_only_what_works: the menu items checked for
  a command are those shown (a Gemini piece's item shows once it is built).
- `test_screen_stage12` Step1212OrthodoxTest.test_unbuilt_commands_do_nothing_and_keep_their_keys:
  `Ctrl+F` is left to `test_screen_find` once Find is built.
- `test_stage12` Step1202WindowTest.test_the_browser_for_each_system and `test_stage11`'s
  `visible_strings`: Windows paths (below).

## 14.01 The setup for Gemini

- **Gemini's files and hook-ups:** `docs/planning/stage-14-gemini.md` (and `AGENTS.md`).
  Each piece shows once its module says `BUILT = true` (only what works shows).
- **The map's hook-ups:** `map.setFind` (a `findDim` layer at the top of `LAYERS`, drawn
  into the tiles, and Find's pink ring on the marks canvas, under the selection), and a
  handles canvas between the tiles and the marks (`map.handles`, drawn with the marks).
- **The left panel's sections** now follow the setting `section_order` (shared with the
  old screen; the engine sends it to the screen now), so Find is first wherever it is made.
- **The picked image's inventory piece** (`section-layers-image-picked`) was added to the
  inventory for image layers' word test.

### The tests on Windows (not run on Windows here; Gemini's first run on p1 shows it)

- **Headless Chrome didn't start** (Codex's run): `tests/chrome.py` read the DevTools
  address only from the line Chrome prints on its error output, which Chrome and Edge on
  Windows don't print there. It now also reads the file Chrome writes in its profile,
  `DevToolsActivePort` (the port and the path), whichever comes first, waiting up to 60 s
  (Edge's first start is slow). The browser is still `app_window.find_browser`'s (Edge
  first on Windows), or `HEXPLORE_CHROME`.
- **`test_stage12` Step1202WindowTest.test_the_browser_for_each_system:** the macOS path is
  joined with the system's separator, so on Windows it has backslashes; the test now
  compares with "/" in their place. It also puts back a real `PROGRAMFILES(X86)` it sets
  for a moment (on Windows the variable exists; the test removed it for the rest of the
  run).
- **`test_stage11`'s "ocean" scanner** (eight strings on Windows): `visible_strings` named
  files with `os.path.relpath`, which gives backslashes on Windows, so `model.py` and
  `library_update.py` (where the old names are kept on purpose, `OLD_DATA`) didn't match
  "hexmap/model.py": their eight old names were reported. The cause is Windows itself;
  the paths now use "/".
- The real-keys test (`XKeys`, X11 only) is skipped on Windows, as before.

## 14.02 The Levels and Scales bar

- Built on `Floater` with a new `sideGrip` option (the grip at the left, the stash button
  under it, as the old bar). Every floating panel now places itself again when its size
  changes (a centered or right-hand panel stays there), and reads its kept place when the
  first settings come (it was made before them).
- The bar's words: `levels-and-scales-bar` (from Annotate); in Paint its Scale part is
  hidden, listed in the word test's `differs`.
- Erase's row at 1,280 pixels with three Levels is pixel for pixel the row with one Level
  (`Step1402LevelsBarTest.test_eraser_row_with_several_levels_as_with_one`).

## 14.03 Layers and Scales

- The engine works out both sections (`hexmap/door_layers.py`: the rows, the descriptions,
  the tooltips that name keys) and runs their requests (`layers.*`, `scales.*`), each
  through the Document's own steps, so undo and the modes' refusals (EDIT_LEVELS) are
  as today. The snapshot and changes carry `panels` when they look different.
- The screen's pieces: `hexmap/screen/layers.js`; `Description` (the folding "i", the
  setting `folded_descriptions`, now sent to the screen) and `dragReorder` in `panels.js`.
- The questions (a new Level's name, Delete, the Scale window) are the screen's windows,
  with the engine's words; a Scale window with a wrong value opens again with today's
  reason under it.
- **Perf:** `levels` (perf12.py): switching the working Level from the list on 2,500 hexes
  with 20 Levels, median 183 ms (a new sheet: the map drawn again whole, as opening it).

## 14.04 View, Grid and Overlays' Range

- View (`hexmap/screen/viewgrid.js`): the Hex size slider zooms around the map's middle;
  Labels, the coordinate style, Hex borders, Show images on other Scales and Fit grid to
  window run the View menu's commands, and follow the keys (the map's "view" event now also
  comes with labels and the coordinate style, and after a resize).
- Grid: `grid.set` remakes the grid as `app._apply_grid` (not an undo step, as today; every
  screen's selection follows its hexes); Shape and Orientation fit the grid to the window
  after it, as today. `grid.expand_max` sets Expand maximum, with today's note.
- Range: `range.reach` gives the hexes (by steps, or By movement with `movement.reachable`);
  the screen rings them at 0.84 of a hex in Range's color under the neighbors and the
  selection (legacy_ui/render.draw_selection), asking again when the anchor, how far or how
  it counts change, and when the map changes. Range's box and values aren't kept between
  starts (as today).

## 14.05 plan (for whoever builds it)

- The engine: `hexmap/door_tags.py` beside `door_layers.py` (its OPS merged into door.OPS,
  its part in the snapshot and changes): the tag tree's rows (id, name, parent, depth,
  scope, how many hexes use it), Tag priority's order, and the requests the old Tags
  section and Hex details' buttons make (`TagPanel.new_tag`, `_manage` rename, edit, move,
  delete; `Document.create_tag`, the priority moves), each one undo step, with today's
  questions as `{"ask": ...}` answers (as `layers.delete`).
- The screen: one piece, `hexmap/screen/tags.js`: the tree (as a checklist or as the
  manager), the six buttons and the windows (Rename, Move, Delete's question, and the
  New/Edit tag window of `dialogs.TagDialog`, about 590 lines of Tk: Name, Saved in,
  Parent, the tick for the hexes, Fields with the field window, and the Advanced fold:
  color, photo, icon, movement cost, elevation, Obstructed View with their notes). Every
  open checklist reloads from the engine's part, so a change shows at once everywhere.
  The icon's Set... opens the icon editor (Stage 15): until then that button isn't there.
- Word tests: section-tags, section-tag-priority and tag-window-new, -child, -rename,
  -edit, -move, -delete.

## Choices you might notice

- **14.00:** the old screen is named "LEGACY Hexplore" in its window title.
- **14.02:** the Level control left the toolbar row (Stage 12's 12.10 put it there) and
  floats over the map as the old screen's Levels and Scales bar, in Paint too, centered
  74 px above the map's bottom; its stash button (a "Levels" button in the tray) works in
  every mode, where the old screen had it in Annotate and Showcase only.
- **14.03:** the Layers section's **Add image...** row shows once image layers' piece
  (Gemini) is built; the sections' headers say "Click to fold or unfold it" and have no
  pop-out button until 14.11 (dragging and popping out); the Layers rows and the Scales
  list have today's tooltips (the word tests list them under `differs`).
- **14.03:** a wrong value in the Scale window (no name, a size out of range, an even size
  with shared rows) opens the window again with today's reason under it, where the old
  window kept itself open.
- **14.04:** the Grid section's number boxes send what was typed when you press Enter or
  leave the box (Tk's arrows are the browser's, in the box); the Hex size slider shows its
  size in px beside it as today.
