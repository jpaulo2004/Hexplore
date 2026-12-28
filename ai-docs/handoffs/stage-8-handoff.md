# Hand-off: Stage 8

Stage 8 is seventeen smaller changes on top of Stage 7. The app now starts on Windows
with a double-click (`Click here to start.exe`). The toolbar has a clear order with a
second row for the tool's options, and the Fill tool became Shift+click with the
Paintbrush. Icons come in **icon palettes** and can carry tags. The Tag brush has a
strip of pinned and recent tags, and Erase a legend that says what a click takes. A new
**Move** tool moves, swaps and duplicates hexes. Hex details is in sections with the
notes beside them. The hover window can dock in the left panel. And pictures can be
**imported** as image layers, placed on the land with handles and traced over.

It is built on the Stage 7 folder (the user's `Downloads\hexmap-stage7`), checked
against Stage 7's own results before anything changed (347 passed with Pillow, 346
with 12 skipped without). It was built in steps 8.01 to 8.17 with no checkpoints (as
asked), each step a working, tested app with its own patch.

New choices are logged as **S8-1 to S8-78** in `DECISIONS_TO_REVIEW.md`. The earlier
decisions are kept; the ones Stage 8 changes are marked there and listed below by id.

## What I built

**The left panel, the window and dialogs (8.01 to 8.06)**

1. **Left panel defaults.** The sections start in the order Find (stashed), View,
   Overlays on selected hex (stashed), Layers, Grid, Icons, Tags, Tag priority
   (stashed). Your Stage 7 setup gets this order once, the first time Stage 8 starts;
   your later changes are kept. **View > Reset Panel Layout** puts the order, stashes,
   widths and every floating panel's place back. "Gaps between hexes" is in the View
   section too (the same setting as the View menu's).
2. **The window keeps its size.** Both side panels have a fixed width, so folding or
   unfolding a section, or what Hex details shows, never resizes the window; they
   scroll when taller. A thin divider between each panel and the map sets its width,
   remembered between sessions.
3. **The hover window docks.** A dock button in its header puts it at the very top of
   the left panel as a section (it folds, reorders, stashes and pops out like the
   others); the section's undock button floats it again at its last place. Remembered.
4. **Centred dialogs; Clear Paint asks.** Every dialog of the app opens centred on the
   main window's screen (on Windows, its monitor's work area). Clear Paint asks first,
   with "Don't ask again"; **Help > Show Warnings Again** brings such questions back.
5. **Hex details in sections**: Coordinates, Name (with the attachment), Tags, Links,
   Fields, Icons. They fold and reorder by their headers like the left panel's, with
   one order for every Hex details (Paint's, Annotate's, pop-outs, the pop-up).
6. **Notes on their own side.** Wide enough (the double-click pop-up, a wide pop-out),
   Hex details splits: sections on the left, notes on the right, with a divider; in a
   narrow panel the notes go under the sections. Each side scrolls on its own.

**Tools (8.07 to 8.12)**

7. **Toolbar order and names.** Select, Paintbrush, Icon Stamp, Tag brush, Move, Erase
   (`1` to `6`; `Q W S T V E`). The Fill tool is gone: **Shift+click** with the
   Paintbrush fills from that hex, as one undo step. `R` is free. A key you gave Fill
   is dropped.
8. **Palettes.** Built-ins are Terrain & Biomes (the default), Muted Terrain, Basic
   (the old Default) and Political. The swatch strip ends with a **+ hexagon** that
   makes a new swatch in the swatch editor; on a built-in palette it first offers an
   editable copy.
9. **Icon palettes.** Built-ins Shapes, Arrows, Monochrome, Letters & Numbers and
   Symbols; your Stage 7 presets became the icon palette "My icons" (same ids, so your
   stamped icons stay linked). The Icon Stamp's options row holds the icon palette's
   dropdown and strip (click, or drag onto the map; + makes a new icon). **Edit > Icon
   Palettes...** manages them. Maps carry the icon palettes they use. Paint's toolbar
   now has two rows: the tools on top, the current tool's options under them.
10. **Icons carry tags.** A palette icon can carry tags (the Icons section's **Link
    icon to tag**, or Tags in the icon editor); every hex with a stamp of it gets them,
    live. Built-in icons are copied into an editable palette first. Hex details marks
    such tags "icon", and they can be blocked on a hex like color tags. The app asks
    whether hexes that already have the same icon (not linked) should get the tags.
11. **The Tag brush's strip**: pinned tags, then recent ones, as colored chips; + picks
    any tag (or makes one) and pins it; right-click pins or unpins.
12. **Erase's legend**: the options row names the mode Erase is in and lights up what a
    click takes (Paint, Icons, Tags, Name and notes, Fields, Attachment, Keep and
    Block, Links), following Shift, Ctrl and Alt as you press them.

**Moving hexes (8.13, 8.14)**

13. **The model** (`doc.move_plan`, `doc.move_hexes`): move, swap or duplicate a set of
    hexes by a grid offset as one undo step. Everything on a hex goes along, and every
    link end anywhere (any Level, either way) at a moved hex follows it. A move that
    would put a hex off the map does nothing.
14. **The Move tool** (`V` or `5`): drag a hex, or the selection, to a new place. A
    see-through copy follows the pointer, colored by mode: plain **Move** (blue),
    **Shift** to swap (amber), **Ctrl** to duplicate (green), red when it can't drop.
    The options row says what letting go will do. Esc cancels. Paint and Annotate.

**Imported images (8.15, 8.16)**

15. **Image layers.** File > Import Image... or Layers' **Add image...** adds a picture
    as a row in the Layers list, right under the Level you work on, with an eye and an
    opacity like a Level's. It can be dragged or moved among the Levels, renamed and
    deleted, but it is never the working Level. It is stored in the map file. Without
    Pillow a map with images still opens, edits and saves; each image shows as an
    outline with a note.
16. **Placing them.** Pick an image's row: its frame shows on the map. Drag inside to
    move it, a corner to resize (Shift keeps the proportions), the round knob to turn
    (Shift: 15 degrees). Number boxes and a **Lock** box sit in the Layers section.
    The image is tied to the land, so it shows on every Scale at its place;
    **Show images on other Scales** (View section and View menu) can limit each to its
    own Scale. Showcase shows image layers, and Export's "As shown" includes them.

**The launcher (8.17)**

17. **`Click here to start.exe`**, built from `launcher/` with Zig. It finds a Python
    without a console (pythonw on PATH, `pyw -3`, the Python install manager, the
    registry), skips any older than 3.9 or without tkinter, starts `main.py` from its
    own folder with what it was given (a dropped `.hexmap` opens), and shows Python's
    message if the app stops in its first 30 seconds (the whole of it in
    `%TEMP%\Hex Map.log`). With no usable Python it says how to get one.

## Tests

| | Python 3.9 | Python 3.12 |
|---|---|---|
| With Pillow | 409 passed (1 skipped: pefile isn't installed there) | 409 passed |
| Without Pillow | 408 run, 14 skipped | 408 run, 14 skipped |

Python 3.9.25 with Tk 8.6 and 3.12.13 with Tk 9.0, under Xvfb. Without Pillow, the 12
Stage 7 skips, the image import test and the launcher's PE check (pefile) are skipped.
Two new files hold 62 new tests: `tests/test_stage8.py` (44 unit tests, a class per
area: the panel layout and its one-time update, window placement, tool keys, palettes,
icon palettes, icon tags (live inheritance, removing the icon, a missing palette
icon, Block, rules and search), moving (every kind of hex data, links two-way and
one-way both ways, on the same Level and other Levels, two linked hexes moving
together, undo, saving and reopening), image layers (the stack order with Levels,
saving and reopening, older versions keeping them, a map with an image opened without
Pillow, positions on every Scale, the "other Scales" setting, drags) and the launcher)
and `tests/test_gui_stage8.py` (18 GUI tests, one window, in step order, ending with a
restart that checks the settings Stage 8 keeps).

**Tests of old behavior that changed**, by step:
- 8.01: `tests/helpers.py` gets `stage7_panels(app)` (Stage 7's section order, nothing
  stashed), used by `test_gui_stage4`, `5` and `7`; `test_gui_smoke` unstashes Find.
- 8.06: `test_gui_stage7` 7.11 (the sections' side is what scrolls).
- 8.07: `test_shortcuts` (the defaults; the key-move test uses the Icon Stamp),
  `test_gui_smoke` (the Tag brush is `4`), `test_gui_stage4` (fills with Shift+click),
  `test_gui_stage5` (no `R`; the Paintbrush's tooltip and Help line),
  `test_gui_stage7` 7.10 (no Fill tool for Shift+wheel).
- 8.08: `test_palettes_photos` (names and order), `test_gui_stage3` (the first palette
  is Terrain & Biomes), `test_gui_stage7` 7.04 (the palette's name in the hover window).
- 8.09: `helpers.doc_state` (icon palettes), `test_icons` (built-in icons, icons saved
  to a palette, the icon palette file), `test_modes` (icon palette edits), `test_stage7`
  7.08 (saved to an icon palette), `test_gui_stage2` (the strip, My icons),
  `test_gui_stage4` (Annotate's icon strip, Save to icon palette refused, Icon
  Palettes... greyed), `test_gui_stage7` 7.04 and 7.08, `test_gui_stage8` 8.04 (Clear
  paint is in the top row); `doc.preset(...)` is `doc.palette_icon(...)` everywhere.
- 8.11: `test_gui_stage4` (Annotate's strip picks the tag), `test_gui_stage7` 7.10
  (Annotate's strip follows Shift+S).
- 8.14: `test_gui_stage8` 8.07 (the tool names include Move), `test_stage8`
  `ToolKeysTest` (`V` and `5` are Move's).
- 8.15: `test_gui_stage6` (finds Delete by its name: "Add image..." comes after it).

## Performance

Under Xvfb (software drawing), 1366 x 768, Python 3.12 with Pillow, the same map as
Stage 7's table (biome tag colors on, a star on every 7th hex, coordinate labels on).
`dev-tools/perf8.py` (perf7.py's measurements, made to run on Stage 7's folder too) ran
Stage 7 and Stage 8 one after the other on the same machine. "Pan" is one step of a
14-pixel drag; "paint" and "tag" are one hex of a stroke. Times in ms, median / worst.
Stage 8's side panels have fixed widths, so its zoomed view draws a few hexes fewer.

| Map | View | Drawn S7 / S8 | Redraw S7 / S8 | Pan S7 | Pan S8 | Paint S7 | Paint S8 | Tag S7 | Tag S8 |
|---|---|---|---|---|---|---|---|---|---|
| 2,500 | fitted (6 px) | 2,500 / 2,500 | 31.7 / 29.9 | 2.1 / 3.1 | 2.0 / 3.1 | 0.2 / 0.7 | 0.1 / 0.7 | 0.1 / 10.4 | 0.1 / 10.2 |
| 2,500 | zoomed (42 px) | 350 / 333 | 7.5 / 7.9 | 0.9 / 1.8 | 0.9 / 1.6 | 0.1 / 0.4 | 0.1 / 0.4 | 0.1 / 5.6 | 0.1 / 5.1 |
| 10,000 | fitted (5 px) | 10,000 / 10,000 | 109 / 110 | 7.2 / 8.3 | 7.1 / 9.2 | 0.1 / 0.5 | 0.1 / 0.5 | 0.1 / 45.9 | 0.1 / 48.0 |
| 10,000 | zoomed (42 px) | 350 / 333 | 9.5 / 11.4 | 1.0 / 2.0 | 1.1 / 2.2 | 0.1 / 0.4 | 0.1 / 0.5 | 0.1 / 6.5 | 0.1 / 6.6 |

Stage 8's new features (`perf8.py ... image`, `image-over` and `move`): a 3000 x 2200
picture as an image layer shown at 50%, where a new one goes (under the Surface, so
painted hexes hide it) or moved over the Surface; and the Move tool dragging a 10 x 10
selection (100 hexes) one hex per step, then dropping it.

| Map | View | Setup | Redraw | Pan | Paint | Tag |
|---|---|---|---|---|---|---|
| 2,500 | fitted | image under the Surface, 50% | 45.8 | 4.2 / 5.0 | 0.3 / 2.1 | 0.1 / 27.3 |
| 2,500 | zoomed | image under the Surface, 50% | 11.9 | 1.0 / 1.8 | 0.2 / 0.7 | 0.2 / 11.5 |
| 2,500 | fitted | image over the Surface, 50% | 40.3 | 5.0 / 6.0 | 0.2 / 0.9 | 0.1 / 22.4 |
| 2,500 | zoomed | image over the Surface, 50% | 22.9 | 4.2 / 5.0 | 0.1 / 1.3 | 0.1 / 22.6 |
| 10,000 | fitted | image under the Surface, 50% | 136 | 7.3 / 9.1 | 0.1 / 0.6 | 0.1 / 73.8 |
| 10,000 | zoomed | image under the Surface, 50% | 11.8 | 0.9 / 1.6 | 0.1 / 0.6 | 0.1 / 11.3 |
| 10,000 | fitted | image over the Surface, 50% | 122 | 9.6 / 11.4 | 0.1 / 0.6 | 0.1 / 67.9 |
| 10,000 | zoomed | image over the Surface, 50% | 24.2 | 4.1 / 4.8 | 0.1 / 0.5 | 0.1 / 21.5 |

| Map | View | Move tool, 100 hexes: drag step | Drop (the move) |
|---|---|---|---|
| 2,500 | fitted | 4.1 / 4.7 | 16.5 |
| 2,500 | zoomed | 2.4 / 2.8 | 12.9 |
| 10,000 | fitted | 8.6 / 9.3 | 32.7 |
| 10,000 | zoomed | 2.1 / 2.6 | 42.8 |

Stage 8 without images pans, paints and tags as Stage 7 did. With an image, panning
and painting stay well inside the targets (16 ms at 2,500 hexes, 33 ms at 10,000):
the picture is drawn in tiles, cached per zoom, and a painted hex redraws only itself
in the tile under it. Drawn over everything, a half-transparent picture costs about
3 ms per pan step here, because Xvfb blends it in software. The worst tag time rises
with an image (the first use of a tag works out every hex's colors again, and the
image's tiles with them; see Known issues). A note from building it: Tk keeps a list
of the fully clear pixel runs in a photo and remakes it on every change, which made
each painted hex cost 15 to 40 ms; no tile pixel is fully clear now (alpha 1 of 255,
which can't be seen), and a painted hex costs 1 to 3 ms.

## Try it yourself

1. **Double-click `Click here to start.exe`** in the folder. If Windows says it
   "protected your PC", choose **More info**, then **Run anyway** (the program isn't
   signed). The app opens with no console window. (`py main.py` still works.)
2. **The left panel**: Find, Overlays and Tag priority are small square buttons at
   the top (stashed); View, Layers, Grid, Icons and Tags are open. View has "Gaps
   between hexes" and "Show images on other Scales".
3. Fold and unfold some sections: the window doesn't change size. Drag the thin line
   between the left panel and the map to make the panel wider; the same for Hex
   details on the right.
4. In the floating **hover window**'s header, click the dock button (an arrow into a
   bar): it moves to the top of the left panel. Hover over hexes; it still follows
   them. Its undock button floats it again.
5. **View > Reset Panel Layout** puts everything back as it started.
6. Paint some hexes. Click **Clear paint**: it asks first. Tick "Don't ask again" and
   go ahead; undo. **Help > Show Warnings Again** brings the question back.
7. **The toolbar**: Select, Paintbrush, Icon Stamp, Tag brush, Move, Erase, on `1` to
   `6` (or `Q W S T V E`). Under them, the row for the tool you have. With the
   Paintbrush, **Shift+click** fills an area.
8. The palette dropdown starts on **Terrain & Biomes**. Click the **+ hexagon** at the
   end of the strip: it offers a copy of the built-in palette, then the swatch editor
   for the new swatch; OK adds it and picks it.
9. Press `S` (Icon Stamp): the row shows an icon palette and its icons. Try **Arrows**
   and **Letters & Numbers** in the dropdown. Click an icon and stamp; drag one onto
   the map. **Edit > Icon Palettes...** shows them all; your old presets are in "My
   icons".
10. In the Icons section, **Link icon to tag** > the Icon Stamp's icon: tick a tag and
    OK (a built-in icon is copied into an editable palette first). Every hex with that
    icon gets the tag; in Hex details it is marked "icon". Remove the icon from a hex:
    the tag goes with it.
11. Press `T` (Tag brush): brush with a few tags. They appear in the strip as recent
    chips. Right-click one to pin it; **+** picks any tag and pins it.
12. Press `E` (Erase) and hold Shift, then Ctrl, then Alt: the legend lights up what a
    click would take.
13. Select a block of hexes (Shift+drag with Select), press `V` (Move) and drag one of
    them: the copy follows, blue. Hold **Shift** (amber: swap) or **Ctrl** (green:
    duplicate) as you let go. Drag past the edge of the map: it turns red and won't
    drop. Esc cancels. Undo puts everything back.
14. Click a hex: **Hex details** is in sections. Drag a section's header to reorder it,
    click to fold it. Double-click a hex: the pop-up shows the sections on the left and
    the notes on the right; drag the line between them.
15. **File > Import Image...** (the app offers to install Pillow if needed): pick a
    picture, such as a scanned map. It appears over the map and as a row in Layers,
    under the Surface; painted hexes cover it and empty ones show it.
16. With its row picked: drag the picture to move it, a corner to resize it (with
    Shift it keeps its shape), the round knob to turn it (with Shift in 15 degree
    steps). Try the number boxes and **Lock**. Set its % to 50 and drag its row above
    the Surface. Esc goes back to painting.
17. Add a smaller Scale and Alt+click into a hex: the picture shows over the same land.
    Untick **View > Show Images on Other Scales**: it disappears there, and shows again
    on the Scale where you added it.
18. Press `F3` (Showcase): the picture is there. Export an image "As shown": it is
    there too; "This Level only" leaves it out.
19. Save, close and reopen the map: the image is still there, where you put it.
20. Drop a `.hexmap` file on `Click here to start.exe`: the app opens with that map.

## Final shortcut table

Defaults; **Edit > Shortcuts...** changes them and Help > Controls lists the current
keys. On macOS `Ctrl` is `Cmd` and `Alt` is `Option`.

| Command | Keys |
|---|---|
| Select tool | `Q`, `1` |
| Paintbrush tool | `W`, `2` |
| Icon Stamp tool | `S`, `3` |
| Tag brush tool | `T`, `4` |
| Move tool | `V`, `5` |
| Erase tool | `E`, `6` |
| Previous / next tag in the tree (Tag brush) | `Shift+W` / `Shift+S` |
| Collapse / expand the tag (Tag brush) | `Shift+A` / `Shift+D` |
| Fit grid to window | `F`, `Home` |
| Zoom in / out | `+` (`=`, keypad `+`) / `-` (`_`, keypad `-`) |
| Coordinate labels | `C` |
| Pan | Arrow keys, `Alt+W` `Alt+A` `Alt+S` `Alt+D` |
| Level down / up | `Z`, Page Down / `X`, Page Up |
| Show other Levels | `G` |
| Back up one Scale | `B` |
| Paint / Annotate / Showcase | `F1` / `F2` / `F3` |
| Next / previous mode | `Tab` / `Shift+Tab` |
| Find hexes | `Ctrl+F` |
| New map | `Ctrl+N`, `Ctrl+T` |
| Open map | `Ctrl+O`, `Ctrl+R` |
| Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` |
| Export image | `Ctrl+E` |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y`, `Ctrl+Shift+Z` |
| Clear selection, put down a picked image, leave Showcase | `Esc` |
| Hover window, Auto-expand canvas, Next smaller Scale at the selected hex, Placeholder names..., Auto-tag rules..., Palettes..., Icon palettes..., Shortcuts... | no key (set one in Edit > Shortcuts...) |

Mouse: Shift+click fills (Paintbrush); Shift+click removes an icon (Icon Stamp);
Shift held removes the tag (Tag brush); Shift / Ctrl / Shift+Ctrl / Alt / Ctrl+Alt
choose what Erase takes; nothing / Shift / Ctrl held when letting go moves, swaps or
duplicates (Move); Alt+click dives into a hex (but with Erase); a picked image: drag
inside, a corner, the knob (Shift: proportions, 15 degree steps).

## Conflicts with earlier decisions

Each is marked **Stage 8:** in `DECISIONS_TO_REVIEW.md`.
- **S1-10** (Fill spreads over hexes that show the same color): Fill is now
  Shift+click with the Paintbrush (8.07, S8-21); how it spreads is unchanged.
- **S1-24** (the hover window): it can also dock in the left panel (8.03, S8-6 to
  S8-9).
- **S2-6**, **S7-38** (Save as preset): now "Save to icon palette" (8.09, S8-32);
  unlinking an icon from its copies also ends the tags its palette icon gives (8.10).
- **S2-12**, **S2-13**, **S7-36** (the Icons panel's thumbnails, dragging them onto the
  map): replaced by the Icon Stamp's strip of the icon palette on show (8.09, S8-35,
  S8-36).
- **S2-14** (presets): presets became icon palettes, carried by maps (8.09, S8-30 to
  S8-34).
- **S3-1**, **S7-20** (built-in palettes and their names): Terrain & Biomes is the
  default; Default is Basic (8.08, S8-24).
- **S3-5** (photos stored in the map): imported images are stored the same way, under
  `assets/images/` (8.15, S8-61).
- **S4-17** (palettes are Paint's): icon palettes too (8.09, S8-33).
- **S5-1** (tool keys): the tool order and number keys changed and `R` is free
  (8.07 and 8.14, S8-22, S8-55).
- **S6-4** (Levels are Paint's): image layers too (8.15, S8-64).
- **S7-34** (swatches made in the palette editor): also from the strip's +, in the
  swatch editor (8.08, S8-28).
- **S7-37** (the position dot; Annotate's icon menu): the dot is in the strip, and
  Annotate's icon menu is a strip (8.09).
- **S7-43** (Annotate's Erase hint): it is the Erase legend (8.12, S8-48).
- **S7-44** (Shift+wheel): the Paintbrush's only, as there is no Fill tool (8.07).
- **S7-47** (Hex details scrolling): it scrolls inside itself, the sections and the
  notes each on their own (8.06, S8-17).
- **S7-118**, **S7-125** (the left panel's default order and stashes): the brief's
  order, applied once over Stage 7's settings (8.01, S8-1).
- **S7-122** (the hover window stashes): docked or floating, it shares one stash
  (8.03, S8-7).
- **S7-129** (a separate pop-out starts near the main window's corner): it starts
  centred (8.04, S8-11).

## Known issues

- **The launcher is tested under Wine 9.0, not on Windows.** Under Wine it finds a
  stand-in pythonw on PATH and in the registry, passes a dropped map along, shows
  Python's error and the no-Python message (`launcher/wine-test/`, screenshots 22 and
  23). Real Windows things (SmartScreen's "protected your PC", the Microsoft Store's
  `python.exe` stand-ins, the `py` launcher, a slow first Python start against the
  30-second watch) weren't tried. Its icon is the app's 64-pixel icon, so very large
  Explorer views scale it up.
- **Image layers mix approximately** under a part-transparent Level: Tk can't mix
  colors through transparency, so the picture is drawn over the hexes and each hex
  lets it through as much as the Levels above it leave. With every Level above at 100%
  or 0% (the usual case) it is exact; at 50% it is close.
- **Icons draw over image layers** even when an image is above the working Level, and
  the grid's gaps show over an image only when it is under the working Level.
- **Resizing or turning an image** shows a quick preview (no hexes hiding any of it)
  until you let go.
- **The first use of a tag on a big map** (Stage 7's known issue) is slower with an
  image layer shown: about 74 ms on a fitted 10,000-hex map (48 ms without), once per
  new tag.
- **Moving hexes moves only the Scale on screen**: a big hex's small hexes stay where
  they are (S8-54).
- Stage 7's known issues are unchanged (parked for this stage): a floating pop-out
  shorter than its section cuts off; floating panels can overlap; Annotate's toolbar
  can't be stashed; pop-outs hide in Annotate and Showcase; tag icons repeat on small
  hexes; field values aren't inherited; the Layers section's counts are the base
  Scale's (images aside); the first use of a tag on a big map.
- Everything was tested on Linux (under Xvfb, without a window manager). Running
  `test_gui_stage4` together with `test_gui_smoke` on their own still fails one focus
  test (Stage 6's ordering effect); the full `discover` passes.

## For the next stage

- **Toolbar strips** share `ui/swatch_strip.Strip` (variable-width items, a +, a
  tooltip, scrolling): the swatch strip, `icon_strip.IconStrip` and
  `tag_strip.TagStrip` are small subclasses. Paint's toolbar is `app.tools_row` over
  `app.tool_options`, whose rows (`app.option_rows`) `_sync_tool_options()` switches
  with the tool.
- **Icon palettes** (`hexmap/icon_palettes.py`, the Document's `icon_palette*` and
  `palette_icon*` methods) mirror palettes. A stamped icon links to its palette icon
  by `Icon.link`; its tags come from the palette icon (`doc.icon_tags(h)`), worked out
  live like color tags.
- **Moving** is `doc.move_plan` (what would happen) and `doc.move_hexes` (doing it);
  the tool (`ui/move_tool.py`) only draws the ghost and calls them. Link ends are
  remapped in one place (`move_hexes`), so a new kind of per-hex data only needs to
  be part of the stored hex to move along.
- **Image layers**: the model is `hexmap/images.py` (`ImageLayer`, `ImageView`, the
  Layers rows `stack_rows` / `split_rows`, `drag_place`) and the Document's image
  methods; an image's place in the stack is its `slot` (Levels above it), so
  `doc.levels` is unchanged and every Level-only code path still works.
  `Document.image_stack()` says what draws on the Scale on screen and over how many
  Levels. Drawing is `ui/image_tiles.ImageTiles` (tiles, masks, caching, panning) on
  `image_render.py` (Pillow only, no Tk; export uses it too); `Renderer.image_cover`
  is the one place that says how much a hex lets a picture through. Handles are
  `ui/image_handles.py`. **Fog of war** (parked) could be drawn the same way: a mask
  per tile, kept, redrawn a hex at a time.
- **Settings** new in Stage 8: `layout_updates`, `left_width`, `right_width`,
  `hover_docked`, `details_sections`, `details_split`, `dont_ask`, `brush_pins`,
  `brush_recent`, `images_other_scales`; `user_data/icon_palettes.json`.
- **The launcher**: `launcher/build.md` (build, check, the Wine test). Rebuild it for
  every zip; change it only when needed.
- `dev-tools/perf8.py` repeats these timings (it also runs on Stage 7's folder);
  `dev-tools/shot.py` takes screenshots.

## Where everything is

In the project:
- `claude/stage-8-handoff.md`: this document.
- `claude/decisions-to-review.md`: every decision, S1 to S8, with Stage 8's changes
  marked.
- `claude/stage-8-progress.md`: the step-by-step log (marked "Stage 8 complete").
- `claude/hexmap-stage8/`: the Stage 8 folder as edits to the Stage 7 folder, in text
  parts, with `how-to-unpack.md` (which also says how the launcher's binary files are
  handled) and the manifest. The step patches were deleted once the bundle was saved
  and checked.
- `claude/standing-rules.md`, `claude/stage-8-prompt.md`: the rules and the brief.

In the zip (`hexmap-stage8.zip`): the whole app with `Click here to start.exe` next to
`main.py`, `README.md`, this file, `DECISIONS_TO_REVIEW.md`, and the screenshots in
`ai-docs/screenshots/stage-8/` (the earlier stages' are beside them). Its `user_data/` holds
the tag library, rules, palettes and settings from your Stage 7 folder, so Stage 8
starts with them (the left panel's new order is applied over your settings once).

## Files

New: `hexmap/panel_layout.py`, `hexmap/icon_palettes.py`, `hexmap/images.py`,
`hexmap/image_render.py`, `hexmap/ui/place.py`, `hexmap/ui/icon_strip.py`,
`hexmap/ui/icon_palette_dialog.py`, `hexmap/ui/tag_strip.py`,
`hexmap/ui/erase_legend.py`, `hexmap/ui/move_tool.py`, `hexmap/ui/image_tiles.py`,
`hexmap/ui/image_handles.py`, `launcher/` (`launcher.c`, `launcher.rc`,
`launcher.manifest`, `hexmap.ico`, `build.md`, `wine-test/run.sh`,
`wine-test/standin.c`), `Click here to start.exe` (built), `tests/test_stage8.py`,
`tests/test_gui_stage8.py`, `dev-tools/perf8.py`, `ai-docs/handoffs/stage-8-handoff.md`,
`ai-docs/screenshots/stage-8/*.png`.

Changed: `export.py`, `icons.py`, `model.py`, `modes.py`, `palettes.py`, `render.py`,
`settings.py`, `shortcuts.py`, `storage.py`, and in `ui/`: `annotate_toolbar.py`,
`app.py`, `details.py`, `dialogs.py`, `floating.py`, `hover.py`, `icon_editor.py`,
`icon_panel.py`, `layers_panel.py`, `map_view.py`, `naming_dialog.py`,
`overlay_column.py`, `palette_dialog.py`, `popout.py`, `rules_window.py`,
`shortcuts_window.py`, `stash.py`, `swatch_strip.py`, `symbols.py`, `tag_panel.py`,
`widgets.py`; `dev-tools/shot.py`; the old tests listed above; `user_data/README.txt`,
`README.md`, `DECISIONS_TO_REVIEW.md`.

## Screenshots

In `ai-docs/screenshots/stage-8/`:
1. `01-paint-window.png`: the two-row toolbar, the left panel's new order with three
   sections stashed, the dividers, the floating hover window.
2. `02-hover-docked.png`: the hover window docked at the top of the left panel.
3. `03-clear-paint-asks.png`: Clear Paint's question, centred.
4. `04-hex-details-sections.png`: Hex details in sections, the notes under them.
5. `05-details-popup-split.png`: the pop-up split: sections left, notes right.
6. `06-new-swatch-copy-question.png`: the + on a built-in palette offers a copy.
7. `07-new-swatch-editor.png`: the new swatch in the swatch editor.
8. `08-icon-stamp-palettes.png`: the Icon Stamp's row with the Arrows icon palette.
9. `09-icon-palette-manager.png`: Edit > Icon Palettes...
10. `10-icon-carries-tags.png`: choosing the tags an icon carries.
11. `11-tag-brush-strip.png`: the Tag brush's strip, pinned and recent tags.
12. `12-erase-legend.png`: Erase's legend with Shift held (icons).
13. `13-move-tool-move.png`: the Move tool dragging 9 hexes (blue).
14. `14-move-tool-duplicate.png`: with Ctrl, Duplicate (green).
15. `15-move-tool-refused.png`: off the map, "Can't drop here" (red).
16. `16-annotate-tag-strip.png`: Annotate's toolbar with the Tag brush's strip.
17. `17-image-layer-picked.png`: an imported image under the Surface, picked: its
    frame and handles, its row and number boxes.
18. `18-image-over-the-level-turned.png`: the image over the Surface at 60%, turned.
19. `19-image-on-a-smaller-scale.png`: the image on a smaller Scale, only under the
    hexes shown.
20. `20-showcase-with-image.png`: Showcase with the image.
21. `21-image-without-pillow.png`: an image layer without Pillow: an outline and a
    note.
22. `22-launcher-python-error-wine.png`: the launcher showing Python's error (Wine).
23. `23-launcher-no-python-wine.png`: the launcher when no Python will do (Wine).
