# Hand-off: Stage 6

Stage 6 adds **Levels** (a stack of maps on one grid: sky islands above the Surface,
caves below it, with ghosting and two-way links between them) and **Scales** (the same
land with ever smaller hexes: World, Region, Local, as deep as you like, where small
hexes show their big hex's paint and tags until they get their own). Both work in
Paint, Annotate and Showcase, and together: every Level has its own hexes at every
Scale.

It is built on the Stage 5 folder, checked against Stage 5's own results before
anything changed (182 passed with Pillow, 181 with 7 skipped without). It was built in
eleven small steps, 6.01 to 6.11, each a working, tested app with its own patch in
`claude/hexmap-stage6/`.

New choices are logged as **S6-1 to S6-41** in `DECISIONS_TO_REVIEW.md`. The 134
earlier decisions are kept; the places Stage 6 changes one are listed below by id.

## What I built

**Levels (6.01 to 6.05)**

1. **One document, many sheets** (`hexmap/sheets.py`, `hexmap/model.py`). As the
   Stage 5 hand-off planned, what belongs to one Level and Scale (its hexes, rule
   tags and caches) now lives in a `Sheet`. `doc.cells`, `doc.auto` and the caches
   are properties that read the sheet on screen, so the rule engine, placeholders,
   movement and search run unchanged on whichever sheet is active. Today's map is
   "Surface, top Scale". The grid is still one `GridSpec` for the whole map, so
   hexes line up from Level to Level and Auto-expand grows every Level at once.
2. **The Layers section** (`hexmap/ui/layers_panel.py`), first in the left panel: the
   Levels top first with their hex counts; **Add above** / **Add below** (suggesting
   "Sky" or "Underground"), **Rename**, **Move up / down**, **Delete**. The Surface
   can be renamed but not deleted. All of these are undoable and Paint only;
   switching Levels works in every mode.
3. **Keys:** `Z` or Page Down goes down a Level, `X` or Page Up goes up, in every
   mode, in a new "Levels and Scales" group of the Shortcuts window. The title and
   status bar name the Level when the map has more than one. The selection stays,
   so the same spot can be compared from Level to Level.
4. **Undo across Levels:** one undo history for the whole map. Undoing a step made
   on another Level (or Scale) first brings that sheet on screen.
5. **Ghosting** (`G`, a box in Layers, View menu): the next Level up (or down, a
   choice in Layers) shows faintly on the hexes that have no fill of their own. At
   the top or bottom of the stack it ghosts the other way. It is a view setting
   kept in `settings.json`, and is never exported.
6. **Links** (Hex details > Links to other Levels): **Link...** picks a Level and
   suggests the same hex; **Go** follows a link and **Remove** removes it, from both
   ends. A link is stored on both hexes, is undoable and is allowed in Annotate. A
   small yellow ring marks linked hexes. The hover window lists links as blue lines;
   while it lists any, the pointer can move onto it and a click follows the link.
   Deleting a Level removes the links into it (Undo brings them back).
7. **The floating bar** (`hexmap/ui/level_control.py`): in Annotate and Showcase a
   small bar at the bottom of the map has Up, the Level's name and place, Down and
   Ghost (when the map has 2+ Levels), and the Scale part below.

**Scales (6.06 to 6.11)**

8. **Nesting** (`hexmath.owner_hex`, `patch_hexes`). Each Scale says how many small
   hexes fit across one hex of the Scale above (5 by default, up to 25). A small hex
   belongs to the big hex its centre falls in, with border ties always broken the
   same way, so every big hex owns exactly 5 x 5 = 25 small hexes and the patches
   tile with no gaps or overlaps (tested on both orientations).
9. **Scales are map-wide:** their names and sizes are shared by every Level, and each
   Level has its own hexes at each Scale. New and older maps get World, Region and
   Local. The Scales list in Layers renames them, sets a size (while that Scale and
   the ones below are still empty), adds a smaller Scale (no limit) and removes the
   smallest with its hexes. Undoable, Paint only.
10. **Diving:** **Alt+click** a hex (Option+click on macOS), with any tool and in any
    mode, to see it at the next smaller Scale. The view fits the big hex dived into;
    the six big hexes around it are shown too, 45% dimmer, and can be painted, so
    work can run across a border. `B` backs up one Scale with the big hex selected.
    In Paint a **breadcrumb** strip above the map ("World > Region (4, 3) > Local",
    after the Level's name when there are several) appears below the top Scale;
    earlier entries are clickable. In Annotate and Showcase the floating bar names
    the Scale and the big hex and has Back up. Double-click is still hex details.
11. **Inheritance:** a small hex shows the paint and hand tags of the nearest big hex
    above that has any, until it gets its own. Rule tags are worked out again on each
    Scale from what each hex has (inherited tags count). Tagging a hex that inherits
    first copies its big hex's tags, so "village" on a forest hex stays forest.
    Erasing a hex that shows inherited paint makes it blank. **Use the big hex's
    paint and tags** in Hex details (and Clear Paint, for paint) lets hexes follow
    their big hex again. Icons, names, notes and field values are not inherited.
12. **Showing where things come from:** inherited tags are ticked and muted in the
    details checklist with "from World" and a tooltip, "[from World]" in the hover
    window, and a "from World" badge on the Showcase card.
13. **Everything else per Scale:** links can join hexes at any Scale (following one
    shows its far end's Level and Scale); ghosting shows the other Level at the same
    Scale and place; Find, rules, placeholders, movement range, the icon editor and
    Export work on the sheet on screen. The export file name suggests the Level and
    Scale. A grid change made below the top Scale goes up to the top first (the grid
    is the top Scale's); flipping orientation keeps each small hex in its big hex.
14. **The map file** stays version 2. The Surface's top-Scale hexes stay in "cells",
    where Stage 5 reads them. A "levels" key holds the stack and every other sheet's
    hexes (`"sheets": [{"scale": 1, "cells": [...]}]` per Level), written only when
    there is more than the plain Surface. A "scales" key is written only when the
    Scales aren't the default three. Hexes gain "links" and "own" keys. Unknown keys
    on Levels and Scales ride along.

## Tests

| | Python 3.9 | Python 3.12 |
|---|---|---|
| With Pillow | 230 passed | 230 passed |
| Without Pillow | 229 passed, 7 skipped | 229 passed, 7 skipped |

Python 3.9.25 with Tk 8.6 and 3.12.13 with Tk 9.0, under Xvfb. The 182 Stage 5 tests
all pass; one was extended (`test_modes.py`'s route guard now knows the four Level
routes and adds a "Sky" Level in its setup). 48 new tests:

- `test_levels.py` (21): a new map has only the Surface; adding, order and stepping;
  each Level's own hexes; undo bringing the Level back on screen; rename, move,
  delete and undo; the Surface staying; Level edits Paint only; deleting a tag
  reaching every Level; rules per Level catching up when shown; shared grid growth;
  orientation flips moving every Level; which Level is ghosted and its colors; links
  both ways with undo, dropped with their Level, saved and moved with the grid;
  saving and reopening, saving from another Level, a one-Level map writing no
  "levels" key, unknown keys riding along, photos on other Levels saved.
- `test_scales.py` (20): every big hex owning the same number of small hexes, patches
  tiling without gaps, three Scales on new maps, diving with the neighbours, three
  Scales deep and back, Levels keeping the Scale and place, inheritance, tagging
  copying the big hex's tags, unticking an inherited tag, paint / erase / Clear Paint
  / inherit again, two Scales down with changes above reaching below, undo coming back
  to the Scale, no auto-expand below the top, rules on each Scale, Scale edits, saving
  and reopening, plain maps writing neither key, "own" flags saved, orientation flips
  keeping small hexes in their big hex, links on smaller Scales.
- `test_gui_stage6.py` (7, one window, in order): the Layers section and keys; ghost;
  links in Hex details and the hover window (moving onto it and clicking); the
  floating bar in Annotate and Showcase; Scales (Alt+click, B drawing the map once,
  the breadcrumb, painting a small hex, undo from the top, adding and removing a
  Scale, Showcase); inheritance shown in the checklist, hover window and card; links,
  ghosting and export below the top Scale.

## Performance

Under Xvfb (software drawing), 1366 x 768, Python 3.12 with Pillow, biome tag colors,
a star icon on every 7th hex and coordinate labels on. The same script
(`dev-tools/perf6.py`) was run on the Stage 5 base and on Stage 6. "Pan" is one step
of a 14-pixel drag. "Paint" and "tag" are one hex of a stroke: the model call plus the
idle work Tk runs at once; the canvas repaint is batched after it, so these columns are
not comparable with Stage 5's hand-off table, only with each other. Times in ms,
median / worst.

| Map | View | Hexes drawn | Full redraw S5 / S6 | Pan S5 | Pan S6 | Tag hex S5 | Tag hex S6 |
|---|---|---|---|---|---|---|---|
| 2,500 | fitted (8 px) | 2,500 | 37.5 / 37.3 | 4.3 / 5.3 | 4.6 / 6.8 | 0.1 / 10.8 | 0.1 / 6.8 |
| 2,500 | zoomed (42 px) | 472 | 15.1 / 15.1 | 2.8 / 4.2 | 2.3 / 3.8 | 0.1 / 7.2 | 0.1 / 7.6 |
| 10,000 | fitted (5 px) | 10,000 | 129 / 143 | 10.8 / 18.6 | 11.1 / 17.8 | 0.1 / 19.6 | 0.1 / 35.3 |
| 10,000 | zoomed (42 px) | 472 | 16.1 / 13.3 | 2.7 / 4.0 | 2.1 / 3.3 | 0.1 / 8.2 | 0.1 / 9.3 |

Painting one hex is 0.1 ms median (0.4 to 0.7 worst) in both. The worst tag time is the
one hex where a tag first joins the map and every hex's colors are checked again;
across runs it was 20 to 26 ms in Stage 5 and 27 to 43 ms in Stage 6 on 10,000 hexes,
once per new tag. Redraws on a fitted 10,000-hex map vary by about 10% from run to run.

Scales, on a 100 x 100 World (`dev-tools/perf6_scales.py`, 5 big hexes in a row):

| Action | ms (median / worst) |
|---|---|
| Alt+click into a big hex (175 small hexes shown, view fitted) | 43 / 48 |
| Full redraw at Region | 7.7 |
| Pan step at Region | 1.7 / 19.9 |
| Paint / tag a small hex | 0.1 / 1.1, 0.1 / 2.6 |
| Back up (B) to the 10,000-hex World | 179 / 215 |

Backing up is one full fitted redraw of the World. Before 6.11 it drew the map three
times (451 ms); now it draws once, already centred on the big hex.

## Try it yourself

Levels:

1. Layers (top of the left panel): **Add below**, call it Caves. Paint a few hexes.
   Press `X`: the Surface is back without them. `Z` or Page Down returns to the Caves.
2. **Add above** makes a Sky Level. Rename, Move up / down and Delete (with Undo)
   work; the Surface can be renamed but not deleted.
3. On the Caves press `G`: the Surface shows faintly on empty hexes. Pick "below" in
   Layers to ghost the other way.
4. Paint on the Caves, press `X`, then `Ctrl+Z`: the app goes back to the Caves to
   undo it.
5. Select a hex, Hex details > Links to other Levels > **Link...**, pick the Caves.
   A small yellow ring marks the hex. Hover it, move onto the blue line in the hover
   window and click: you jump down. **Go** jumps back.

Scales:

6. **Alt+click** a hex: Region shows that hex as 25 small ones, with the six around it
   dimmed. The small hexes have the big hex's color, and Hex details shows its tags
   ticked and muted, "from World".
7. Paint a few small hexes, and paint across into a dimmed neighbour. Press `B`: back
   on the World, the big hex is selected and unchanged. Alt+click it again: your paint
   is still there.
8. Tick "village" on a small forest hex: it keeps forest and adds village. **Use the
   big hex's paint and tags** puts it back.
9. Repaint the big hex on the World, then dive: the small hexes you didn't touch
   follow the new color.
10. Alt+click a small hex to go to Local. Click "World" in the breadcrumb to go
    straight back up. Alt+click on Local says it is the smallest; **Add smaller** in
    the Scales list adds one.
11. Press `Z` while on Region: the Caves at the same Scale and place. `G` ghosts the
    Surface's Region there.
12. `F2`, then `F3`: the bar at the bottom names the Scale and big hex ("In World hex
    (5, 4)") and has Back up; Alt+click, `B`, `Z` and `X` work in both.
13. Save, reopen: Levels, Scales, small hexes, links and inheritance all come back.

## Final shortcut table

| Group | Command | Keys |
|---|---|---|
| Tools | Select | `Q`, `1` |
| Tools | Paint | `W`, `2` |
| Tools | Erase | `E`, `3` |
| Tools | Fill | `R`, `4` |
| Tools | Tag brush | `T`, `5` |
| Tools | Stamp | `S`, `6` |
| View | Fit grid to window | `F`, `Home` |
| View | Zoom in / out | `+` `=` `Keypad +` / `-` `_` `Keypad -` |
| View | Coordinate labels | `C` (Paint only) |
| View | Pan left / right / up / down | arrows, `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` |
| View | Hover window, Auto-expand canvas | no key (can be given one) |
| Levels and Scales | Level down / up | `Z`, `Page Down` / `X`, `Page Up` |
| Levels and Scales | Ghost the next Level | `G` |
| Levels and Scales | Back up one Scale | `B` |
| Levels and Scales | Next smaller Scale at the selected hex | no key (can be given one); Alt+click a hex |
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

On macOS, `Cmd` for `Ctrl` and `Option` for `Alt`. No keys are reserved any more. A
user who gave Z, X, G, B or Page Up / Down to another command in Stage 5 keeps it
(S5-1); the Level command then has only its other key.

## Conflicts with earlier decisions

- **S5-7** (Z, X, Page Up, Page Down, G and B kept free): they are now bound to the
  Level and Scale commands, and nothing is reserved.
- **S1-24, S5-40** (the hover window never takes the pointer): it still lets the
  pointer through, except while it lists links. Then the pointer can move onto it
  (it keeps showing its hex) so a link can be clicked (S6-15). Its lines also show
  "[from World]" for inherited tags.
- **S4-8** (Showcase hides everything but the map): Showcase now has the small Level
  and Scale bar at the bottom of the map, as the brief asks (S6-18, S6-31).
- **S4-13** (Showcase blocks routes): Level and Scale keys, Alt+click and following a
  link work in Showcase, since they change the view, not the map.
- **S4-10** (the Showcase card): it also lists links, and inherited tags carry a
  "from World" badge.
- **S4-16 / S4-17** (what Annotate allows): links and "Use the big hex's paint and
  tags" are allowed in Annotate; adding, renaming, moving and deleting Levels and
  Scales is Paint only.
- **S1-11** (Erase removes hand paint only): below the top Scale, erasing a hex that
  shows its big hex's paint makes it blank rather than doing nothing.
- **S1-20** (grid changes aren't undoable): unchanged, but a grid change made below
  the top Scale goes up to the top first.
- **S1-27, S5-41** (Find, the Tags panel's counts): they cover the Level and Scale on
  screen (S6-5).
- **S4-22** (Export from Annotate exports what you see): Export now saves the Level
  and Scale on screen, from every mode (S6-39).
- **Undo** (S1-23 keeps its 300 steps): an undo step made on another Level or Scale
  first switches to it.
- **S5-50 / the Stage 5 hand-off** suggested a version 3 file with a list of sheets;
  the file stays version 2 with new keys instead, so Stage 5 still opens Stage 6 maps.

## Known issues

- Tag icons repeat on every small hex that inherits the tag, so a forest hex's tree
  icon shows 25 times at Region. Hex icons aren't inherited.
- Field values aren't inherited: a small hex in a village has the village tag but
  not its population.
- Export below the top Scale includes the six big hexes around the one dived into,
  not dimmed.
- Find, the Tags panel's counts and Clear Paint cover the sheet on screen. At a
  smaller Scale that is the big hex dived into and the six around it.
- The Layers section's hex counts are the top Scale's only.
- A Stage 5 build opens a Stage 6 map showing only the Surface's top Scale, and keeps
  the other Levels and Scales when it saves. It drops photo files used only on other
  Levels or Scales, though, since it doesn't see them.
- Links are made from a dialog; there is no "click the other end on the map" mode.
- A link can only join different Levels. Joining two Scales of the same Level isn't
  offered (diving already does that).
- When a tag first joins a big map, the one-off color check takes a little longer than
  in Stage 5 (about 30 to 40 ms on 10,000 hexes, see Performance).
- Earlier known issues from the Stage 1 to 5 hand-offs that this work didn't touch are
  unchanged.

## For the next stage

Notes on how the Stage 6 code fits together, for whoever builds on it:

- **The sheet API.** Everything per hex reads the sheet on screen: `doc.cells`,
  `doc.all_tags(h)` (hand, inherited and rule tags), `doc.hand_tags(h)` (own or
  inherited), `doc.fill_info(h)`. To look at another sheet, use `with
  doc.on_sheet(key):`. Edits record `(layer, h)` in undo and call `_touch_cell(h,
  layer)`, which marks the sheets that inherit from that layer stale. A per-hex
  feature that keeps to these works on every Level and Scale.
- **Inheritance** happens in `_inherited` and `own_paint` in `model.py`; the `Cell`
  "own" flags say what a small hex has of its own (even when it is empty).
- **Alt+click** is caught in `map_view.py`'s press handler before any tool runs.
- **Clearing a hex** completely should also remove its links (both ends,
  `doc.remove_link`) and its "own" flags.
- **Export** saves the sheet on screen (`export_image` in `ui/app.py`); ghosting is
  never exported.
- The floating bar sits at the bottom centre of the map (`rely=1.0, y=-74 px`), above
  the message toast.

## Files

New: `hexmap/sheets.py`, `hexmap/ui/layers_panel.py`, `hexmap/ui/level_control.py`,
`hexmap/ui/breadcrumb.py`, `tests/test_levels.py`, `tests/test_scales.py`,
`tests/test_gui_stage6.py`, `ai-docs/handoffs/stage-6-handoff.md`, `ai-docs/screenshots/stage-6/*.png`.

Changed: `hexmath.py`, `history.py`, `model.py`, `modes.py`, `render.py`,
`settings.py`, `shortcuts.py`, `storage.py`, `ui/app.py`, `ui/details.py`,
`ui/dialogs.py`, `ui/hover.py`, `ui/icon_editor.py`, `ui/map_view.py`,
`ui/overlay_column.py`, `ui/shortcuts_window.py`, `tests/test_modes.py`,
`README.md`, `DECISIONS_TO_REVIEW.md`.

## Screenshots

In `ai-docs/screenshots/stage-6/`:
1. `01-layers-and-ghost.png`: the Layers section with the Surface and the Caves, on
   the Caves with the Surface ghosted on its empty hexes.
2. `02-link-in-hover-window.png`: a linked hex's ring and the link in the hover window.
3. `03-region-scale-inherited-tags.png`: Region inside World hex (4, 3), with the
   breadcrumb, the dimmed neighbours, a small hex painted its own color, and
   "village, from World" in Hex details and the hover window.
4. `04-annotate-level-and-scale-bar.png`: Annotate's bar at the bottom ("In World hex
   (5, 4)") with Back up.
