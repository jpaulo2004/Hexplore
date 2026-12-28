# Hand-off: Stage 7

Stage 7 is twenty-eight smaller changes on top of Stage 6. Colors carry tags and icons.
Air and Void are new swatches, and tag looks are opt-in through an Advanced section.
Elevation is new, and auto-tag rules can be written as text. Levels stack with their
own eyes and opacity. Links can join hexes on the same Level, go one way and carry
markers. Scales grow both ways from a base, with a second way to fit. Export has a
dialog. Every panel can be dragged, reordered, stashed and popped out.

It is built on the Stage 6 folder, checked against Stage 6's own results before
anything changed (230 passed with Pillow, 229 with 7 skipped without). It was built
in steps 7.01 to 7.28, each a working, tested app with its own patch in
`claude/hexmap-stage7/`, with checkpoints after 7.08, 7.15, 7.19 and 7.24.

New choices are logged as **S7-1 to S7-133** in `DECISIONS_TO_REVIEW.md`. The earlier
decisions are kept; the ones Stage 7 changes are marked there and listed below by id.

## What I built

**Defaults, tags and colors (7.01 to 7.08)**

1. **Defaults and renames.** Coordinate labels and every overlay start off. Find's
   **Dim others** starts on, with a new **Highlight** toggle (off). Hex details opens
   with a one-line readout (`Hex (2, -1)`) and a **More** toggle. The Placeholder
   Names window is wider. "Political / kingdoms" is **Political**, with named swatches.
   Colorblind-friendly became an importable file in `assets/palettes/`.
2. **The tag editor's Advanced section.** Color, photo, icon and movement sit in a
   folded section with one switch, off for new tags. **Hand paint now wins over tag
   looks**: the old rule that tag colors cover paint is gone.
3. **New starter tags** (deep, shallow ocean, meadow, jungle, hills, snow, beach, lava,
   hazardous, three factions, coast; no ruler field), and a **one-time update** of an
   existing library that adds only the new ones and leaves deleted or renamed tags
   alone, with a backup.
4. **Colors carry tags.** A palette swatch has tags; a hex painted with it is linked
   to the swatch and gets them. Block works on them, and the palette editor has a Tags
   column.
5. **Colors carry icons**, drawn under the tag and hex icons.
6. **A new look for the hex editor**: the hex with its six neighbors faded around it.
7. **A swatch editor** in the palette editor: name, color, tags and icon layers,
   changing every linked hex live.
8. **Icon presets that keep their position** ("Save as preset (including position)").

**Tools and windows (7.09 to 7.15)**

9. **Erase with modifier keys** (Shift icons, Ctrl tags, Alt paint/tags/icons,
   Ctrl+Alt everything), with the hover outline's color showing which.
10. **Shift+wheel** steps through the palette; with the Tag brush, **Shift+W A S D**
    walk the tag tree (their own key scope).
11. **Hex details** scrolls everywhere, the pop-up keeps Close in view, and New /
    Child / Rename / Edit / Move / Delete stand beside the tag checklist.
12. **Drag to reorder** the tag priority list and the Levels.
13. **Auto-tag rules commit when closing**: one pending step, Apply, and a question on
    closing.
14. **Rules as text** ("Advanced mode?"), with a syntax help page and live error
    lines.
15. **A live example** in the Placeholder Names window.

**Levels and links (7.16 to 7.19)**

16. **Eyes, opacity and stacking.** Each Level has an eye and a % (and its own % while
    worked on); shown Levels mix in Layers order. `G` is now **Show other Levels**.
17. **Air and Void** swatches at the start of every palette.
18. **Links** on the same Level, **one-way** links, and **markers** in their own colors.
19. **The link dialog**: a small map of the chosen Level, or an advanced box for
    coordinates, and the one-way choice.

**Scales, elevation and export (7.20 to 7.24)**

20. **Scales grow both ways.** A new map has one Scale, **Base**; Add larger and Add
    smaller at either end, without moving any hex. Larger Scales are shown whole.
21. **The shared-rows fit**: big hexes turned, sharing their edge rows; shared hexes
    drawn split, with "Shared by" lines; each Scale has its own orientation.
22. **Diving hides the big hexes around** unless you tick the option in the Layers
    section's Advanced fold.
23. **Elevation**: a value per tag (Advanced), a hex's highest, starter values, rules
    that test it, and View > Elevation Shading.
24. **The Export dialog**: PNG or JPEG, the whole map or the visible area, the Levels
    as shown or this Level only, what to draw, the size by hex or width (EPS export
    went).

**Panels (7.25 to 7.28)**

25. **Floating panels.** The hover window's behavior became one shared piece
    (`hexmap/ui/floating.py`): dragged by its header, kept inside the window, its place
    remembered. The Find bar, Showcase's card, Annotate's details and the Level and
    Scale bar each float on their own.
26. **Reorder the left panel** by dragging a section's header (a click still folds it).
27. **Stash**: any of those panels hides behind a small square button with its symbol,
    at the top of the left panel (down its strip when folded) or in a tray over the map
    in Annotate and Showcase, and comes back exactly as it was.
28. **Pop-outs**: any left-panel section and Hex details can float over the map
    (sized by its corner) or become a separate window, and go back where it was.

## Tests

| | Python 3.9 | Python 3.12 |
|---|---|---|
| With Pillow | 347 passed | 347 passed |
| Without Pillow | 346 run, 12 skipped | 346 run, 12 skipped |

Python 3.9.25 with Tk 8.6.14 and 3.12.13 with Tk 9.0.3, under Xvfb; the unpacked zip
passes the same and starts with `main.py`. Two new files hold 118 new tests:
`tests/test_stage7.py` (91 unit tests, a class per step: the shared-rows fit with
every patch having `3R² + 3R + 1` small hexes and tiling in both orientations, the
stack's colors with Levels above and below, hidden, empty, air and void, growing
upward without moving a hex, one-way links through erasing, deleting a Level, undo and
saving, the rule text reading and writing, elevation, export sizes, the floating
places and the section order) and `tests/test_gui_stage7.py` (27 GUI tests, one window,
in step order). One Stage 6 test went with the ghost direction (below).

**Tests of old behavior that changed**, by step:
- 7.01: `test_gui_stage3` (four built-in palettes), `test_gui_stage4` (labels start
  off; the outline needs Highlight), `test_palettes_photos` (palette names).
- 7.02: `tests/helpers.py` gets `make_doc(looks=True)` / `classic_looks`, which give
  the starter biome tags their Stage 6 colors with the switch on; `test_visuals`
  (`test_tag_beats_paint...` became `test_paint_beats_tag_looks`), `test_movement`,
  `test_icons`, `test_rules`, `test_levels`, `test_palettes_photos`, `test_tags`
  (starter tags have no look), `test_gui_smoke` (paint wins), `test_gui_stage2`, `3`
  and `5` (tags switched on).
- 7.03: `test_tags` (the starter set), `test_fields` and `test_storage` (no ruler),
  `test_search` (the ruler is a hex-only field there; the hidden-field check uses
  population), `test_gui_stage5` (the rule builder adds the starter coast tag).
- 7.04: `test_palettes_photos` (Muted Terrain's name).
- 7.13: `test_gui_stage5` (closing the rule builder answers Yes: rules commit on close).
- 7.16: `test_gui_stage6` (G and the bar's box), `test_levels` (`GhostTest` became
  `StackFillsTest`; `test_which_level_is_ghosted` went, with the above-or-below
  choice).
- 7.17: `test_gui_stage3` (strip positions after Air and Void).
- 7.18: `test_levels`, `test_scales` (links are `Link` values), `test_gui_stage6` (the
  "Link:" lines and Remove's place). Links on the same Level are now allowed.
- 7.19: `test_gui_stage6` (the dialog's result is the far end and the way).
- 7.20: `tests/helpers.py` gets `three_scales(doc)` (Stage 6's World, Region and Local)
  for tests of the old behavior; `test_scales` (the new-map test is now
  `test_maps_from_stage_6_have_three_scales`), `test_gui_stage6` (`fresh_map` uses it;
  Add smaller answers the new dialog).
- 7.21: `test_gui_stage6` (the Scale dialog also answers the fit).
- 7.22: `test_gui_stage6` (`fresh_map` turns on "Show the big hexes around", for
  Stage 6's diving view).
- 7.23: `test_tags` (five starter tags switched on, with elevations).
- 7.25: `test_gui_stage4` `test_6` (the details panel is its own floating panel).

## Performance

Under Xvfb (software drawing), 1366 x 768, Python 3.12 with Pillow, biome tag colors
(switched on in Stage 7, which starts them plain), a star icon on every 7th hex and
coordinate labels on. Stage 6 ran `dev-tools/perf6.py` and Stage 7 ran
`dev-tools/perf7.py` (the same measurements, plus the variants below), one after the
other on the same machine. Stage 6's own table was measured in another setup (8 px and
472 hexes drawn), so this table re-measures Stage 6 next to Stage 7. "Pan" is one step
of a 14-pixel drag; "paint" and "tag" are one hex of a stroke. Times in ms, median /
worst.

| Map | View | Drawn | Redraw S6 / S7 | Pan S6 | Pan S7 | Paint S6 | Paint S7 | Tag S6 | Tag S7 |
|---|---|---|---|---|---|---|---|---|---|
| 2,500 | fitted (5.7 px) | 2,500 | 41.4 / 41.2 | 3.0 / 6.5 | 2.6 / 4.2 | 0.1 / 0.5 | 0.1 / 1.2 | 0.1 / 10.3 | 0.1 / 11.5 |
| 2,500 | zoomed (42 px) | 332 | 11.3 / 10.5 | 1.3 / 3.1 | 1.3 / 4.0 | 0.1 / 0.5 | 0.1 / 0.5 | 0.1 / 5.1 | 0.1 / 6.6 |
| 10,000 | fitted (5 px) | 10,000 | 131 / 150 | 8.3 / 16.8 | 9.3 / 18.8 | 0.1 / 0.5 | 0.1 / 0.8 | 0.1 / 30.5 | 0.1 / 86.8 |
| 10,000 | zoomed (42 px) | 332 | 12.0 / 15.5 | 1.3 / 2.9 | 1.5 / 4.6 | 0.1 / 0.6 | 0.1 / 1.5 | 0.1 / 6.2 | 0.1 / 8.4 |

Stage 7 with more of its features on (`perf7.py ... stack` and `... colors`):

| Map | View | Setup | Redraw | Pan | Paint | Tag |
|---|---|---|---|---|---|---|
| 2,500 | fitted | two other Levels shown at 50% | 39.7 | 2.8 / 4.7 | 0.4 / 1.4 | 0.1 / 10.8 |
| 2,500 | zoomed | two other Levels shown at 50% | 10.3 | 1.7 / 2.5 | 0.1 / 0.6 | 0.1 / 6.7 |
| 10,000 | fitted | two other Levels shown at 50% | 143 | 8.4 / 15.2 | 0.1 / 1.2 | 0.1 / 67.1 |
| 10,000 | zoomed | two other Levels shown at 50% | 12.0 | 1.6 / 4.2 | 0.5 / 1.2 | 0.1 / 14.4 |
| 2,500 | fitted | color tags, a color icon on every hex, elevation shading | 52.3 | 2.7 / 8.2 | 0.2 / 1.1 | 0.1 / 17.4 |
| 2,500 | zoomed | color tags, a color icon on every hex, elevation shading | 33.1 | 2.5 / 6.4 | 0.1 / 0.7 | 0.2 / 13.2 |
| 10,000 | fitted | color tags, a color icon on every hex, elevation shading | 197 | 8.0 / 12.2 | 0.1 / 0.6 | 0.1 / 74.8 |
| 10,000 | zoomed | color tags, a color icon on every hex, elevation shading | 19.0 | 2.9 / 5.5 | 0.1 / 0.7 | 0.2 / 16.6 |

The link dialog's simplified map of a 10,000-hex Level (`perf7.py ... linkmap`): opens
in 140 ms (157 worst), a pan step 8.0 / 18.6 ms, a zoom step 4.6 / 5.2 ms.

Panning and painting stay where Stage 6 had them with the stack, color tags, color
icons and shading on. The zoomed "colors" pan is about 1.5 ms slower because every
hex there has two icons to move. A full fitted redraw of 10,000 hexes is about 15%
slower in plain use (the stack and inheritance checks per hex), and about 50% slower
with an icon on every hex. The worst tag time is the one hex where a tag first joins
the map and every hex's colors are checked again: about 87 ms on 10,000 hexes against
Stage 6's 31, once per new tag (see Known issues).

## Try it yourself

Defaults and tags:

1. Start the app: no coordinate labels, no overlays, and Hex details shows one line
   (`Hex (q, r)`) with **More** beside it. Ctrl+F: Dim others is on, Highlight off.
2. Open a tag (Tags panel > Edit...): Color, Photo, Icon, Movement and Elevation are in
   the folded **Advanced** section. Tick "Use advanced features for this tag", give it a
   color: it shows on hexes without hand paint. Hand paint always wins now.
3. Edit > Palettes...: duplicate Terrain, select a swatch and press **Edit...**: give it
   tags and an icon. Paint with it: the hexes get them (Hex details lists them as color
   tags; right-click one to Block it).

Tools:

4. Erase (`E`): click erases paint; hold Shift (icons), Ctrl (tags), Shift+Ctrl,
   Alt (all but name and notes) or Ctrl+Alt (everything). The outline color follows.
5. Paint: Shift + mouse wheel steps through the palette. Tag brush: Shift+W, S, A, D
   walk the tag tree.
6. Hex details: New / Child / Rename / Edit / Move / Delete beside the tags. Drag rows
   in Tag priority and in the Levels list.
7. Edit > Auto-tag Rules...: change a rule, then close: it asks to commit. Tick
   **Advanced mode?** to see the rule as text.
8. Icon editor: **Save as preset (including position)...**, then stamp it: it lands
   in the same spot.

Levels and links:

9. Add a Level below, paint on it, click the Surface's eye: it shows over it at 50%.
   Drag the %. `G` hides the other Levels and brings them back.
10. Paint **Air** round an island on an upper Level: the Level below shows through.
    **Void** is a hole.
11. Hex details > Links > **Link...**: a small map of any Level (this one too); tick
    **One-way link?**. Each link gets a marker; the receiving end is hollow.

Scales, elevation and export:

12. Layers > Scales: **Add larger** (Kingdom). Press `B`: Kingdom shown whole.
    Alt+click a Kingdom hex to go back down.
13. Add another larger Scale with **Shared rows**; paint two neighboring big hexes,
    go down: shared hexes are split, "Shared by 2 ... hexes".
14. **Add smaller**, Alt+click a Base hex: only its small hexes show. The Advanced fold
    under the Scales buttons shows the six around again.
15. View > **Elevation Shading** on a map with hills and mountains. In the rules,
    `elevation is at least 1`.
16. `Ctrl+E`: the Export dialog. Try JPEG, the visible area and This Level only.

Panels:

17. `F2`: drag the Find bar, the details panel and the Level bar by their headers.
    Restart: they come back where you left them.
18. `F1`: drag a section's header (Find to the top, say). A click still folds it.
19. Press a section's **stash** button (bar and arrow): it goes, and a square button
    at the top of the left panel brings it back. Fold the panel: the buttons move to
    its strip. In `F2`, stash the Find bar: a small tray over the map holds its button.
20. Press a section's **pop-out** button (box and arrow): it floats over the map. Drag
    it, size it by its corner, press the window button in its header: it becomes a
    window you can move to another monitor. Close it: it goes back in its place.
21. Open a Stage 6 map: its Levels, its three Scales, its links (with their yellow
    rings) and every hex's data are there.

## Final shortcut table

| Group | Command | Keys |
|---|---|---|
| Tools | Select | `Q`, `1` |
| Tools | Paint | `W`, `2` |
| Tools | Erase | `E`, `3` (hold `Shift`, `Ctrl`, `Alt` to choose what goes) |
| Tools | Fill | `R`, `4` |
| Tools | Tag brush | `T`, `5` |
| Tools | Stamp | `S`, `6` |
| Tag brush tool | Previous / next tag in the tree | `Shift+W` / `Shift+S` |
| Tag brush tool | Collapse / expand the tag | `Shift+A` / `Shift+D` |
| View | Fit grid to window | `F`, `Home` |
| View | Zoom in / out | `+` `=` `Keypad +` / `-` `_` `Keypad -` |
| View | Coordinate labels | `C` (Paint only) |
| View | Pan left / right / up / down | arrows, `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` |
| View | Hover window, Auto-expand canvas | no key (can be given one) |
| Levels and Scales | Level down / up | `Z`, `Page Down` / `X`, `Page Up` |
| Levels and Scales | Show other Levels | `G` |
| Levels and Scales | Back up one Scale | `B` |
| Levels and Scales | Next smaller Scale at the selected hex | no key; Alt+click a hex |
| Modes | Paint / Annotate / Showcase | `F1` / `F2` / `F3` |
| Modes | Next / previous mode | `Tab` / `Shift+Tab` |
| Find | Find hexes | `Ctrl+F` |
| File | New map | `Ctrl+N`, `Ctrl+T` |
| File | Open map | `Ctrl+O`, `Ctrl+R` |
| File | Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` |
| File | Export image | `Ctrl+E` |
| Edit | Undo | `Ctrl+Z` |
| Edit | Redo | `Ctrl+Y`, `Ctrl+Shift+Z` |
| Edit | Clear selection (leave Showcase) | `Esc` |
| Edit | Placeholder names, Auto-tag rules, Palettes, Shortcuts | no key (can be given one) |

Mouse: `Shift`+wheel steps through the palette (Paint, Fill). On macOS, `Cmd` for
`Ctrl` and `Option` for `Alt`. The `G` command keeps Stage 6's id, so a key you gave
"Ghost the next Level" now shows other Levels.

## Conflicts with earlier decisions

Stage 1 to 5 (you reviewed these):
- The Stage 1 rule **tag colors always cover hand paint** is gone: hand paint wins
  (7.02, S7-9). Removed from the code, Help and the README.
- **S1-11** Erase removes more with modifier keys; a plain click still erases paint
  only (7.09).
- **S1-24** Hiding the hover window stashes it (7.27).
- **S2-2** Tag icons show only while the tag's Advanced switch is on (7.02).
- **S3-1** Four built-in palettes: Colorblind-friendly is an importable file; two
  were renamed (7.01, 7.04).
- **S3-2** Map palette copies carry their swatches' tags (7.04).
- **S4-10** The card floats and can be dragged and stashed (7.25, 7.27).
- **S4-11** Dim others starts on, Highlight is new (7.01); the Find bar floats on
  its own and can be stashed (7.25, 7.27).
- **S4-20** Annotate's details panel can be dragged; Fit keeps clear of it only in
  the right half; it is stashed with Paint's Hex details (7.25, 7.27).
- **S4-22** The Export dialog decides labels and gaps in every mode (7.24).
- **S5-4** With the Tag brush, Shift+W, A, S, D are its own commands (7.10).
- **S5-35** Block also covers a color's tags (7.04).
- **S5-37**, **S5-39** Rule changes show at once but are kept only when committed, as
  one step; library saves wait for the commit (7.13).
- **S5-42** Movement counts only switched-on tags (7.02).

Stage 6:
- **S6-10**, **S6-11**, **S6-12**, **S6-18**, **S6-38** Ghosting became eyes,
  opacity and the stack; `G` shows and hides the other Levels; the 72% fade stays for
  air; the Levels shown export with "As shown" (7.16, 7.17, 7.24).
- **S6-13** to **S6-17**, **S6-37** Links on the same Level, one way, with markers and
  a new dialog (7.18, 7.19).
- **S6-19**, **S6-24** to **S6-26**, **S6-28** to **S6-30** New maps have one Scale;
  Scales are added at either end around a base that holds the grid (7.20).
- **S6-20**, **S6-22**, **S6-34** The shared-rows fit: hexes with two or three big
  hexes, what they inherit, "Shared by" (7.21).
- **S6-21**, **S6-29**, **S6-39** Diving hides the six around unless shown; export
  follows (7.22, 7.24).
- **S6-23**, **S6-27** Erasing a blank tile sets both "own" flags; Alt+click with
  Erase erases instead of diving (7.09).
- **S6-31** The Level and Scale bar floats and can be stashed (7.25, 7.27).

## Known issues

- **The first use of a tag on a big map** checks every hex's colors once: about 87 ms on
  a fitted 10,000-hex map (Stage 6: about 31 ms). It happens once per new tag. A tag
  without a look (Advanced off) can't change any color, so that check could be
  skipped for it; I left the refresh as it was.
- **Separate pop-out windows** use Tk's `wm manage`. They were tested on Linux only
  here, as was everything (under Xvfb, without a window manager, so no title bars show
  in screenshot 33). If Tk refuses on a system, the pop-out stays floating and the
  status bar says so.
- **A floating pop-out made shorter than its section** cuts off the bottom: sections
  don't scroll on their own (Hex details does). Make it taller, or use a window.
- **Pop-outs hide in Annotate and Showcase** (they belong to Paint, S7-131).
- **Floating panels can overlap** each other; they are kept inside the window, not apart.
- **Annotate's toolbar** can't be stashed (it holds the tools) and keeps its own drag
  code.
- **A Stage 6 build opening a Stage 7 map** shows what it knows: one-way links,
  markers, Air and Void, color links, eyes and opacity, the base Scale and the fits are
  carried along but not shown.
- Running `test_gui_stage4` together with `test_gui_smoke` on their own fails one focus
  test (an ordering effect from Stage 6); the full `discover` passes.
- Stage 6's known issues that Stage 7 didn't touch are unchanged: tag icons repeat on
  every small hex that inherits the tag, field values aren't inherited, and the Layers
  section's hex counts are the base Scale's.

## For the next stage

- **Panels.** A movable panel's frame is made in the window's body (`app.body`), not
  in the panel, and packed into it (`Section(..., host=app.body)`), because Tk can't
  move a widget to another parent. Floating places it over the map canvas; a separate
  window is the same frame through `wm manage`. `floating.Spot` is the shared "kept
  inside, by the nearer corner" place; `floating.Floater` the panel with a header;
  `stash.Stash` and `popout.PopOut` sit on top. A new left-panel section only needs
  `app._section(...)`: it can then be reordered, stashed and popped out.
- **Per-hex features** still go through the sheet API (Stage 6 notes). Stage 7 adds
  `doc.view_set` / `doc.view_order` (what is shown and clickable: below the base,
  only the dived hex's own small hexes), `doc.owners(k, h)` for shared hexes,
  `doc.elevation(h)`, `doc.color_tags(h)` and `doc.shown_icons(h)` (color icons, tag
  icon, own icons).
- **Fog of war** (parked) can read `doc.elevation(h)`, and the rules already test it.
- **Export** works out its area in `hexmap/export_area.py` (no Tk or Pillow) and
  takes the renderer's `shown_color` to mix the stack.
- `dev-tools/perf7.py` repeats these timings; `dev-tools/shot.py` takes screenshots.

## Files

New: `hexmap/rule_text.py`, `hexmap/library_update.py`, `hexmap/export_area.py`,
`hexmap/ui/drag_reorder.py`, `hexmap/ui/eye.py`, `hexmap/ui/link_dialog.py`,
`hexmap/ui/export_dialog.py`, `hexmap/ui/floating.py`, `hexmap/ui/stash.py`,
`hexmap/ui/popout.py`, `hexmap/ui/symbols.py`,
`assets/palettes/Colorblind-friendly.hexpalette`, `tests/test_stage7.py`,
`tests/test_gui_stage7.py`, `dev-tools/perf7.py`, `ai-docs/handoffs/stage-7-handoff.md`,
`ai-docs/screenshots/stage-7/*.png`.

Changed: `hexmath.py`, `model.py`, `sheets.py`, `colors.py`, `export.py`, `icons.py`,
`movement.py`, `palettes.py`, `photos.py`, `render.py`, `rules.py`, `settings.py`,
`shortcuts.py`, `storage.py`, and in `ui/`: `annotate_toolbar.py`, `app.py`,
`breadcrumb.py`, `details.py`, `dialogs.py`, `find_panel.py`, `hover.py`,
`icon_editor.py`, `icon_panel.py`, `layers_panel.py`, `level_control.py`,
`map_view.py`, `naming_dialog.py`, `overlay_column.py`, `palette_dialog.py`,
`rules_window.py`, `shortcuts_window.py`, `swatch_strip.py`, `tag_panel.py`,
`theme.py`, `widgets.py`; the old tests listed above; `assets/README.md`,
`user_data/README.txt`, `README.md`, `DECISIONS_TO_REVIEW.md`.

## Screenshots

In `ai-docs/screenshots/stage-7/`:
1. `01-start-up-defaults-and-readout.png`: start-up with the new defaults and the
   one-line readout.
2. `02-tag-editor-advanced-section.png`: the tag editor's Advanced section.
3. `03-palette-editor-swatch-tags.png`: the palette editor's Tags column.
4. `04-color-tags-in-details-and-hover.png`: color tags in Hex details and the hover
   window.
5. `05-hex-editor-new-look.png`: the icon editor with the neighbors around.
6. `06-swatch-editor.png`: the swatch editor.
7. `07-position-preset-in-icons-panel.png`: a position preset's blue dot.
8. `08-erase-ctrl-alt-hover-and-hint.png`: Erase with Ctrl+Alt (white outline).
9. `09-hex-details-tag-buttons.png`: the tag buttons in Hex details.
10. `10-details-popup-scrolls-close-pinned.png`: the pop-up scrolling, Close in view.
11. `11-drag-tag-priority.png`: dragging a priority row.
12. `12-shortcuts-tag-brush-keys.png`: the Tag brush keys in Edit > Shortcuts.
13. `13-rules-advanced-mode.png`: a rule as text with an error line.
14. `14-placeholder-live-example.png`: the live example.
15. `15-levels-eyes-opacity-stack.png`: three Levels stacked at their own %.
16. `16-air-and-void.png`: a sky island in Air over the Surface, a Void pit.
17. `17-link-markers-one-way.png`: markers, a hollow incoming one, "Linked from".
18. `18-link-dialog-basic.png`: the link dialog's small map.
19. `19-link-dialog-advanced.png`: the advanced box.
20. `20-default-link-marker.png`: the default marker dialog.
21. `21-kingdom-scale-whole.png`: a larger Kingdom Scale shown whole.
22. `22-shared-rows-split-hexes.png`: shared rows and split hexes.
23. `23-scale-dialog-fit.png`: "Scale size and fit".
24. `24-dive-hides-around.png`: a dive showing only its small hexes, the Advanced fold.
25. `25-tag-editor-elevation.png`: the Elevation box.
26. `26-elevation-shading.png`: elevation shading.
27. `27-rule-elevation.png`: an elevation condition.
28. `28-export-dialog.png`: the Export dialog.
29. `29-floating-panels-annotate.png`: Annotate with the Find bar, details panel and
    Level bar dragged to new places.
30. `30-drag-section-header.png`: a section dragged by its header, the blue line where
    it lands.
31. `31-stash-buttons-paint.png`: four stashed panels' buttons at the top of the left
    panel (three sections and the hover window).
32. `32-stash-tray-annotate.png`: Annotate's Stashed tray, with Hex details, the Level
    bar and the Find bar in it.
33. `33-pop-outs.png`: View floating, Hex details floating (sized by hand) and Tags as
    a separate window (no title bar here: the test screen has no window manager).
