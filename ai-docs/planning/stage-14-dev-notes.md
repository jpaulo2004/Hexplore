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

## 14.05 Tags and Tag priority, with the tag piece

- The engine: `hexmap/door_tags.py`. Its part `tags` (in the snapshot and in changes when it
  looks different) is the tree (each tag's name, parent, depth, Saved in, hexes, color and
  whether it is in this map), Tag priority, the sections' descriptions and whether the
  screen's mode lets tags change. Its requests are what the old buttons do
  (`TagPanel.new_tag`, edit, rename, change parent, delete, More's items, the priority
  moves and drags), each one undo step, with today's questions as `{"ask"}` answers and the
  library's refusals as `{"tell"}`. `tags.window`, `tags.notes` and `tags.field` give the
  tag window's and the field window's words (TagDialog's lines that follow what is set, and
  OK's checks), so the screen only draws them; `tags.photo` takes a photo from a file
  (Pillow; the system's window comes from `Native.ask_photo_path`).
- The screen: one piece, `hexmap/screen/tags.js`. `TagPiece` holds the part and runs the
  buttons with their windows; `TagTree` is the tree, as the Tags section's manager or as a
  checklist; `TagChecklist` has Hex details' six buttons beside it (New..., Child...,
  Rename..., Edit..., Move..., Delete...), and `TagPicker` is the ticks-only kind for the
  other windows (a tag made there starts ticked; a deleted one is unticked). Every tree on
  screen redraws from the piece, so a change shows at once in each. 14.06 (Link icon to
  tag), 14.07 (Hex details) and 14.08 (New hex field's Some list) put them in their windows.
- `dialogs.messageBox` gained `before` (the window closes only once it says yes: the tag
  window and the field window keep themselves open with the reason, as today), a button's
  `tip` and `cls`; `dialogTips(frame.tips)` gives the buttons their tooltips.
- Word tests: section-tags, section-tag-priority and tag-window-new, -child, -edit,
  -rename, -move and -delete pass, the More menu too. Their differences: the sections'
  headers (until 14.11), the rows' tooltips (today's TreeTooltip, which the inventory
  doesn't read), the windows' titles (in the title bar today) and the Advanced fold's
  tooltip.

## 14.06 Icons, with Link icon to tag

- The section (`hexmap/screen/iconsection.js`): the Icon Tool's icon and its keys come with
  the Icon Tool's strip (`door_tools.icon_strip_of` now also gives `stampText` and the
  description; its chips' item is `icon_item`, shared with the menu). **Stamp at the hex
  center** is the Icon Tool's (`iconTool.center`): off, a stroke begins with where the press
  was (`at`, in hex radii), and stamps that one hex, as today.
- Link icon to tag (`hexmap/door_icons.py`): `icons.link_menu` (the Icon Tool's icon, then
  each icon palette's icons, with their shapes for the pictures), `icons.link_window` (its
  words; refused where the mode doesn't let icon palettes change, before it opens) and
  `icons.link` (a built-in palette copied first as "Shapes (copy)", reused when there,
  the Icon Tool moving to the copy's icon when it held the built-in one; today's question
  about the hexes that already have the icon comes back as `{"question"}`, and Yes or No
  goes with the answer). Menus can show a picture beside an item's name (`picture`).
- The window's checklist is the tag piece's `TagPicker` with its buttons (14.05): a tag
  made there starts ticked, and the line "New tags are made in Hex details or the Tags
  section." is gone.

## 14.07 Hex details, part 1: the right panel, Coordinates, Name, Tags and Notes

- The right panel (frame.js): Stage 12's `SidePanel` at the right, under its "HEX DETAILS"
  header with the stash button; View > Right Panel shows or hides it (showing it brings a
  stashed Hex details back, as today); it folds to its strip and its width is dragged and
  kept (`right_width` and its fold `right_collapsed`, the old screen's keys (14.12: the fold
  had a key of its own until then, `screen_right_collapsed`); open at first as today).
- Hex details (`hexmap/screen/details.js`, `DetailsForm`; the engine's side
  `hexmap/door_details.py`): `details.of` gives what it shows for its hexes (the screen
  asks again when the selection, the map or the coordinate style changes, one request at a
  time); `details.set` and `details.seal` make typing one undo step, sealed when the box is
  left; `details.tag`, `details.tag_menu` and `details.override` are the checklist's
  clicks and right-click menu; `details.inherit`, `details.browse` and `details.open` the
  buttons. The order and folds ("details_sections"), the split ("details_split") and More
  ("details_more") are the old screen's settings; the headers drag the sections up and
  down (8.05), and every Hex details on screen follows them.
- The word tests read a list (the tag tree) as one block, as Tk's Treeview was read
  (`data-words="list"`), so the checklist's buttons beside it come after its rows, as
  today.
- Tests changed (14.07): the test bench (`ScreenCase.right_panel`) starts the tests
  written before the right panel with it folded, as they measure the map without it;
  `test_screen_stage12` Step1210FrameTest's View menu has **Right Panel**, and the map
  reaches the folded right panel's strip, not the window's edge. Dragging a side panel
  leaves the map its 240 px beside the other panel too (`frame.dragPanel`).

## 14.08 Hex details, part 2: Fields, Icons, Portals, and Open in window

- Fields (`door_details._fields`, the form's `renderFields`): the standard fields when every
  hex picked has them (grey from the tags, x back to them), then each owner's fields under
  its heading (a tag's path; the hexes a field rule reaches, with Edit...; "This hex
  only"), typed in place (`details.field`: a number checked as typed, typing one undo
  step), removed with x (a field rule's asks today's question, `{"choose"}`). New hex
  field (`details.field_window`, `field_count`, `field_add`) is the screen's window with
  the tag piece's `TagPicker` for Some.
- Icons: the hex's own icons, top first, then those its tags and color give it, muted
  (taken off: "Bring back"); Up, Down and Delete. **Edit icons...** comes with the icon
  editor (Stage 15).
- Portals: each in its marker's color, Portal... (the Portal window: a map of the chosen
  Level to pick the hex on, or the advanced view's box, one way or both), Go (as the
  hover window's), Marker... (Stage 13's `markerWindow` with `MARKER_ONE_TITLE`; the
  choice is `details.marker_set`, one undo step), Remove and Default marker....
- Open in window (`DetailsWindow`): one at a time, over the map, with its title and Close;
  a plain Select double-click on a hex opens it too. Its form is a `DetailsForm` for the
  hexes it was opened for.
- Word tests: one hex, several hexes, the right panel, New hex field (and with Some), the
  Portal window; the window's words are today's, compared as a set (its two sides
  interleave by height in another order).

## 14.09 The modes: Paint, Annotate and Showcase

- The engine (`door_modes.py`): `mode.set` ends a gesture, seals the typing and switches
  the screen's own mode (`Screen.permits`, so the Document refuses with `EditBlocked` as
  today); the mode is remembered in "mode" (Showcase never: the mode it was entered
  from); `mode.leave_showcase` is Esc there; `mode.refused` gives the words for a command
  a mode holds back (the snapshot's `modeRules` say which, so the screen holds it back
  at once); `card.hex` is Showcase's card.
- The screen (`modes.js`, `ModeScreen`): the Mode menu, the switch at the toolbar's left,
  F1, F2, F3, Tab and Shift+Tab. Outside Paint the toolbar, the rulers, the status bar and
  both side panels hide (Showcase hides the menu bar too and goes full screen); the hover
  window floats; the status bar's message shows over the map (`frame.showToast`); a
  stashed panel's button goes to the Stashed tray over the map. Annotate's Hex details
  floats (a `DetailsForm`, top right, closed with its x: `annotate_details`), Showcase's
  card floats there instead. Annotate turns off the menu items it leaves to Paint
  (`_update_menus`); Showcase only selects and keeps the file commands, undo and redo
  shut, with today's words.
- Hex borders and labels per mode as today (`map.setMode`: Annotate's and Showcase's own
  gap settings, labels only in Paint).
- Speed: `perf12.py` row `modes` (Annotate, Showcase, Paint in turn).
- Word tests: Annotate's Hex details and Showcase's card.

### Tests changed (14.09)

- `test_screen_stage12`: the menu bar's names now end with Mode (`Step1211FileEditTest`);
  the mode keys are built, so the unbuilt-keys test skips them and F10 (Southpaw) switches
  to Showcase (`Step1212OrthodoxTest`, `Step1212SouthpawTest`); the real-keys test presses
  each key in Paint, since Showcase goes full screen, where Esc is the browser's
  (`Step1202RealKeysTest`); the swatch chip test brings Badlands into view in the strip,
  and the narrow-strip test is at 1,100 px (900 until now), as the mode switch at the
  toolbar's left takes room (`Step1216SwatchToolTest`).
- `test_screen_stage13`: the preview card tests bring the chip into view before resting
  on it (`Step1307PreviewCardTest`), and the Route Tool's row test brings the second style
  into view before clicking it (`Step1304RouteToolTest`), for the same reason.

## 14.10 Annotate's floating toolbar, with the new chips

- `hexmap/screen/annotate.js` (`AnnotateToolbar`, hexplore.annotateBar): a `Floater` whose
  header is only its grip, at the top row's left; the tools, Undo and Redo, Details
  (`annotate_details`) and Find (once Find is built), then "–" (folded: "ANNOTATE · <TOOL>"
  and "+"). Under it, the toolbar's own options box (`frame.options`, every tool's row)
  is moved in while Annotate is on and back in Paint, so the strips are the toolbar's:
  chips drawn once, with their inherited icons, and the preview card on every item.
- The corner makes it wider (the strips show more) or narrower, down to its top row's
  width; its place, fold and width are kept in "annotate_toolbar" (the old screen's key:
  x and y from the map's top left), which the screen may now set, as "annotate_details"
  (14.09 kept that one on screen only).
- The Icon Tool's row has the old toolbar's "At the hex center" in Annotate's toolbar
  only, in step with the Icons section's "Stamp at the hex center".
- View > Reset Panel Layout puts the toolbar back at the map's top left, at its narrowest.
- `menus.invoke(path)` runs a menu item as a click does (for the tests).
- Word tests: the toolbar for each tool (Erase: its top row and corner; the row is Stage
  13's, checked in its own tests).

## 14.11 Popping out, stashing and reordering panels

- `hexmap/screen/popout.js` (`PopOut`): every left-panel section and Hex details leaves
  its panel by the pop-out button in its header (`Section.popOut`, the right panel's
  header). Floating, it is a `Floater` (dragged by its header, kept inside the map, sized
  by its new corner: `resizable`, its size kept with its place as w and h; Hex details is
  `tall`, down to the map's bottom until sized). As a separate window it is a window the
  screen opens (`window.open`) with the page's styles and theme (kept in step), the
  panel's own element moved in, and the main window's keys, modifier keys, tooltips and
  menus (`guard.start(win)`, `ModKeys.watch`, `Tips.watch`, `MenuBar.watch`; drags follow
  the press's own window). Its x, or the separate window's own close button, puts it
  back where it was. "popouts" keeps the kind and the separate window's geometry
  ("WxH+X+Y", as Tk's), the old screen's key, which the screen may now set; the screen
  puts them back at the start (`restorePopouts`; one whose panel is stashed is
  forgotten).
- Pop-outs are Paint's: Annotate and Showcase hide them (a separate window closes, and
  opens again back in Paint). A section stashed while out goes back into the panel
  first; Hex details stashed while out stays out, hidden.
- The app window starts Chrome with `--disable-popup-blocking`, so a separate window
  kept from last time opens at the start too (`app_window.QUIET_FLAGS`, which the test
  bench uses).
- One piece for dragging to reorder (`panels.dragReorder`, now with `handle` and
  `onClick`): the left panel's sections (by their headers; a click folds), Hex details'
  sections (14.07's own code goes), the Levels and Tag priority. The sections' headers
  now say "Click to fold or unfold it; drag it up or down to move it", as today's.
- View > Reset Panel Layout as today: pop-outs back, the stashed panels back and the
  default stashes again, the sections in the default order and unfolded, every floating
  panel (Annotate's toolbar and the hover window too) at its default place and size, the
  side panels' widths, and "The panels are back in their default places." The defaults
  come from the engine (`layoutDefaults`, `panel_layout.py`).
- Annotate's toolbar reads its fold and width once the settings come (it is made before
  they do).

### Tests changed (14.11)

- `test_screen_stage12`: Reset Panel Layout now stashes the default stashes again
  (`Step1210FloatingTest.test_keys_of_panels_this_screen_hasnt_are_kept`).
- `test_screen_stage14`: the section headers' and the right panel's words are as today
  (`HEADER_LATER` is empty now; it is kept by name).

## 14.12 Speed, the launchers, hand back

- `perf12.py` row `details100`: Hex details for a selection of 100 hexes. Find's row (a
  search typed on 10,000 hexes) and the picked image's handle row wait for Gemini's pieces
  on `main`; the director adds them with those pieces.
- `Click here to start.exe` rebuilt from `launcher/` (Zig), naming Stage 14 in its version
  information; it opens the new screen. `Click here to start (new screen).exe`, its
  `launcher-new-screen.rc` and their lines in `build.md` and `launcher.c` are gone. It is
  a 64-bit Windows program with the GUI subsystem (`0x8664 2`), and passes
  `launcher/wine-test/run.sh` under Wine 9.0 (pythonw on PATH with a dropped map passed
  along, the registry's Python, both message boxes, `Hexplore.log`).
- Erase's row: its four chips stay whole; in a narrow window "Make inherited icons
  permanent?" is cut short after the keys line gives way (the mode switch takes room).
- `dev-tools/shot14.py` takes the stage's screenshots (`docs/stage14-screenshots/`).

## Where the tokens went

The explain-usage skill, run once the launcher was built. This chat continued from earlier
ones that ran out of room: its numbers cover only the part since the last summary (the end
of 14.09 to 14.12); 14.00 to most of 14.09 aren't counted, nor 10 earlier replies with no
usage on record.

| Where (as the skill splits it) | Share of usage |
|---|---|
| Instructions and context re-read on every request | 54.7% |
| Commands (`Bash`: test runs, screenshots, perf, builds, git) | 32.3% |
| Project docs (the brief, the progress note) | 6.3% |
| Reading files | 2.4% |
| Replies and reasoning | 1.6% |
| The summary of the earlier part | 1.4% |
| Writing files | 1.4% |
| **Total** (315 requests; 113.6 M cache reads, 0.70 M cache writes, 0.21 M output tokens) | 100% |

What cost the most: the whole-suite runs at every step (about ten minutes each, with the
waiting for them, and the reruns of 14.09's after its fixes), then 14.11 (pop-outs, with
its debugging in Chrome).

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
- **14.05:** in the tag window, Photo's **Choose...** and **None** and Icon's **None** have
  their own tooltips ("Use a picture from a file", "No photo", "No icon"), where today's
  borrowed the color buttons' ("Pick a color", "No color"); the Advanced fold's tooltip is
  "Click to fold or unfold it" (today's also says it drags, which it doesn't). Icon's
  **Set...** isn't there until the icon editor comes (Stage 15); **None** is.
- **14.05:** Color's **Choose...** opens the browser's color chooser. A photo needs Pillow
  as today: without it, Photo's **Choose...** says "This feature needs Pillow." in the
  status bar (today's offers to install it; installing Pillow from the new screen isn't
  built yet).
- **14.05:** the tag window scrolls when it is taller than the app window.

- **14.06:** **Stamp at the hex center** starts ticked each time the app starts, as today
  (it isn't kept). In Link icon to tag's menu, a palette with more icons than the window
  can show scrolls.
- **14.07:** Hex details' Name box has its own tooltip, "The hex's name" (today's showed
  the attachment's, "A file or a web link that goes with this hex").

- **14.08:** Hex details' Portals and Icons lists have tooltips ("The hex's portals: pick one,
  then Go, Marker... or Remove"; "The hex's icons, top first (the first is drawn on top)",
  without today's "double-click to edit them" until the icon editor comes). Open in window
  opens over the map, 860 by 760 px at most and 640 by 480 at least.
- **14.08:** the Portal window (Portal... in Hex details' Portals) came now, with the button
  14.08 lists, though the brief's "Not in this stage" names the portal dialog for Stage 15:
  the button can't work without it.
- **14.09:** the mode switch takes 185 px of the toolbar row (as today's did), so the
  tools' strips show fewer items: at 1,366 px about 10 swatches, and the Route Tool's strip
  two styles beside Between hexes and Through hexes (their arrows scroll them).
- **14.09:** the Paint | Annotate | Showcase switch sits at the toolbar's left in Paint;
  outside Paint the Mode menu and the keys switch (Showcase has no menu bar, as today).
  The message that stands in for the status bar shows at the bottom of the map.
- **14.09:** Annotate's floating Hex details is the same form as the right panel's (14.07
  and 14.08), so its Icons list's tooltip leaves out today's "double-click to edit them"
  until the icon editor comes.
- **14.10:** Annotate's toolbar has no **+** at the end of its strips (it comes with the
  palette windows, Stage 15) and no **Custom...** (not in the toolbar's Swatch Tool row
  yet either); its Find button shows once Find is built. Its rows are the toolbar's, so
  Select's hint and Move's line have their tooltip (the whole line when it is cut), the
  strips their arrows while they don't fit, and Erase's row is Stage 13's one line.
- **14.11:** a pop-out that is a separate window is a window of the browser's: its
  title bar is the system's, and its dialogs (a question, the tag windows) open over the
  main window, as today's did. The docked hover window stays at the top of the left
  panel, as in Stages 12 and 13: it doesn't pop out or move among the sections (it floats
  with its own button). Annotate's floating Hex details doesn't pop out (pop-outs are
  Paint's).
- **14.12:** Erase's row keeps its four chips whole; at 1,280 pixels "Make inherited icons
  permanent?" shows as "Make inh...", since the mode switch
  at the toolbar's left takes room.
