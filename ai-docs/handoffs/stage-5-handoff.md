# Hand-off: Stage 5 of 6

Stage 5 adds customizable left-hand shortcuts, placeholder names worked out from
tags (and "Hex" instead of "Unnamed hex"), a map that grows when you paint past its
edge, auto-tag rules with a visual When/Then builder, movement costs with a
range-by-movement overlay, and faster panning and painting on big maps. It is
built on the Stage 4 code, rebuilt from the project parts and checked against
Stage 4's own test results before anything changed (108 passed with Pillow, 107
with 7 skipped without).

New choices are logged as **S5-1 to S5-50** in `DECISIONS_TO_REVIEW.md`. The 84
earlier decisions are kept; the few places Stage 5 changes one are listed below
by id.

## What I built

**1. Customizable shortcuts** (`hexmap/shortcuts.py`, `hexmap/ui/shortcuts_window.py`)
- **Edit > Shortcuts...** lists every main-window command in six groups (Tools,
  View, Modes, Find, File, Edit) with its key and any other keys. **Set...** waits
  for a key and replaces the first key, **Add...** adds another, **Clear** removes
  them, **Reset** restores one command, **Reset all to defaults** restores all.
- A taken key names its command and offers **Swap** or **Move**. Keys kept for
  Stage 6 (Z, X, Page Up, Page Down, G, B) ask before you use them.
- Only your changes are stored, in `user_data/settings.json`. Menus, the tool and
  Undo/Redo tooltips (Paint's toolbar and Annotate's), Help > Controls (now a
  window that follows changes), the "Tag brush (T or 5)" title and the Showcase
  note all follow at once.
- One key handler reads the key and the Shift bit (never the letter's case), so
  Caps Lock and Shift don't get in the way; in text boxes only Ctrl combinations
  and the F keys reach the shortcuts.
- Left-hand panning: `Alt+W/A/S/D` beside the arrows.

**2. "Hex" instead of "Unnamed hex"** everywhere a name shows: the hover window,
the details pop-up's title, the icon editor's title, the Showcase card and both
Find result lists (the search code said "Unnamed" there). The placeholder is
muted and italic in the hover window and on the card, plain in window titles, and
muted in result lists. The details panel's name box stays empty and shows it as
grey italic hint text. A typed name always wins; nothing is ever stored.

**3. Placeholder names** (`hexmap/naming.py`, `hexmap/ui/naming_dialog.py`)
- Templates like `{biome:3} {biome:2} | {biome:2} | Hex`, with backslash escapes,
  Title Case or As typed, one category per template (a clear message otherwise;
  the parser handles several already).
- **Edit > Placeholder Names...** (Paint only): the template, capitalization,
  "All maps" or "This map only", a live preview of the selected hex and up to five
  hexes that come out differently, and clear errors for bad syntax and unknown
  categories.
- Two tags in one category: the higher one in the priority list wins (S5-17).
- Cached per hex; dropped when the hex's tags, the template, the tag tree or the
  priority change. Search finds placeholders ("cold ocean" finds Cold Ocean).

**4. Auto-expanding canvas** (`hexmath.py`, `model.py`)
- On by default: **View > Auto-expand Canvas** and a checkbox in the Grid section.
- A Paint, Tag brush or Stamp stroke that reaches the edge hex or the one next to
  it adds three rows or columns on that side. Rectangles have an **origin**, so
  growing left or up changes no axial coordinate and nothing moves on screen.
  Hexagons, triangles and parallelograms grow where you paint and become
  **Free-form** (new in the Shape dropdown; Columns, Rows and Radius greyed).
- **Expand maximum** (Grid section, 100 to 250) with a warning above 100. At the
  limit the stroke grows as far as allowed and says why once.
- The stroke and its growth are one undo step (the grid is part of the step).
  Grid-section changes are still not undoable. Works in Annotate, never in Showcase.
- The grid is one definition per document, ready to be shared by every Level.

**5a. Auto-tag rules** (`hexmap/rules.py`, `hexmap/ui/rules_window.py`)
- **Edit > Auto-tag Rules...** (Paint only): this map's rules (on/off, order,
  New, Duplicate, Delete) and the global library (Add to map, Save rule to
  library, Remove). The builder: Match all of / any of / none of / not all of; This
  hex has / doesn't have [tag]; Neighbors any / all / at least N have / don't have
  [tag]; Field equals, doesn't equal, less than, more than, contains, is set (the
  choices fit the field's type); + Condition, + Group; THEN add tag [tag] or New tag...
- Live: each change applies to the map at once and is undoable (one step per rule
  while you keep editing it). Hex edits re-check the hex and its neighbors and keep
  going while results change; loops are shown in the builder; a hex that keeps
  flipping is stopped after 12 checks and counted.
- Rule tags work like any tag: colors, photos and icons by priority, search, the
  Find filter, hover window, Showcase card, placeholders, movement and fields.
- Badges: "auto" / "kept" / "blocked" rows with a tooltip naming the rule in the
  details checklist, an "auto" badge with a tooltip on the Showcase card, and
  "[auto: Coast]" in the hover window (S5-40).
- Right-click a rule tag in the details checklist: **Keep**, **Block**, **Let the
  rules decide**. Allowed in Annotate, undoable, saved per hex. A tag added by hand
  wins and isn't marked.
- `user_data/rules.json` starts with **Coast** and **Open sea**, switched off. Maps
  store copies of their rules; rule tags are worked out on open, not stored.

**5b. Movement** (`hexmap/movement.py`)
- The tag editor gains **Cost** and **Same as parent / Impassable / Passable**,
  with a line saying what the tag comes to. Stored per travel type (`"walk"`).
- A hex costs its highest tag cost, or the map's **Default move cost** (Overlays
  section, undoable); any impassable tag makes it impassable.
- The Range overlay has **Steps** and **By movement** (Dijkstra over hex costs).
  Line and distance are unchanged.

**6. Speed** (`render.py`, `ui/map_view.py`, `ui/app.py`)
- Panning moves what is drawn and draws only the strip that comes into view (no
  more full redraw mid-drag or when the drag ends); far-off hexes are dropped now
  and then. Hexes near the view are found row by row from the view's bounds.
- Big refreshes skip hexes whose colors didn't change; tag counts, the status bar
  and Find wait for a stroke to pause instead of running in the middle of it.
- Below a 6-pixel hex radius, photos draw as their average color (S5-48). Nothing
  else looks different.

## Tests

| | Python 3.9 | Python 3.12 |
|---|---|---|
| With Pillow | 182 passed | 182 passed |
| Without Pillow | 181 passed, 7 skipped | 181 passed, 7 skipped |

Python 3.9.25 with Tk 8.6 and 3.12.13 with Tk 9.0, under Xvfb. The 108 earlier tests
all pass (two assertions changed, see below). 74 new tests:

- `test_shortcuts.py` (11): keys from events per platform, Caps Lock and Shift,
  defaults and reserved keys, conflicts with swap and move, storage round trip
  (unknown commands kept), clear, reset taking keys back, reset all, labels.
- `test_naming.py` (17): parsing, escapes, every syntax error, one category,
  the brief's three examples, implied parents, case, unknown categories, the
  priority tie-break and tree order, one branch, both capitalizations, cache
  updates, typed name wins and nothing stored, search, map override with undo
  and reopen, Paint only.
- `test_expand.py` (14): each rectangle side and a corner, flat-top, axial
  coordinates unchanged, the middle not growing, undo in one step, the limit and
  Expand maximum, origin saved and reopened, Grid section still untracked,
  hexagon / triangle / parallelogram to free-form, free-form saved and reopened,
  its bounding-box limit, back to a regular shape, a Stage 4 map saved back
  with the same content apart from the app name.
- `test_rules.py` (22): each condition type, the field comparisons, AND / OR /
  NOT, the Coast rule live with neighbors and undo, chains, a spreading loop that
  settles, a flip-flop loop that is capped and reported, hand tag wins, Keep and
  Block with undo, modes, rule edits undo, merged edits, rule tags in colors by
  priority, search, the Find filter, fields, placeholders and movement, storage
  (overrides and rules saved, rule tags not), the example rules and the library file.
- `test_movement.py` (6): highest cost wins, inheritance and a child overriding,
  impassable and the default cost with undo, range by movement on a hand-checked
  row of hexes, rule tags counting, saving and reopening (other travel types kept).
- `test_gui_stage5.py` (5, one window, in order): the new tool keys (Caps Lock,
  Shift), rebinding Paint to Q in the Shortcuts window with a conflict swap, keys,
  tooltip, Help and settings following, a menu accelerator changing live, a letter
  typed in a text box staying text, Annotate using the keys, Showcase ignoring
  them; placeholders in the hover window (muted italic), the details hint, typing
  a name, Find; painting to the left edge growing the map with the view unchanged
  and new hexes drawn, undo, Erase not growing, Annotate growing, a hexagon
  turning free-form, Auto-expand off; building the Coast rule with the builder's
  own menus and the map updating live, the checklist badge, Block and undo, the
  Showcase badge; the range overlay by movement and the default cost.

The GUI test of the builder caught a real bug while I wrote it (editing two menus
in a row lost the first change), which is fixed.

## Performance

All timings are under Xvfb (software drawing, no graphics card), so they are on the
slow side of what a real screen gives. The map has biome tag colors, a triangle
icon on forest and a diamond on mountains, photos on four biomes (tiled) and
coordinate labels on. "Pan step" is one step of a continuous drag (14 pixels every
16 ms), including any drawing that happens during the drag; "paint hex" and "tag
hex" are one hex of a stroke, from the mouse event to the repainted canvas.
"After" is with the two example rules switched on and the default placeholder
template, so it includes Stage 5's work on every edit.

**Before (Stage 4)**

| Map | Window | View | Hex size | Hexes drawn | Full redraw | Pan step (median / worst) | After the pan ends | Paint hex | Tag hex |
|---|---|---|---|---|---|---|---|---|---|
| 2,500 | 1366 x 768 | fitted | 6.8 px | 2,500 | 46 ms | 4 / 8 ms | 20 ms | 3 / 6 ms | 4 / 8 ms |
| 2,500 | 1366 x 768 | zoomed | 42 px | 288 | 11 ms | 2 / 27 ms | 11 ms | 1 / 3 ms | 1 / 4 ms |
| 2,500 | 2560 x 1440 | fitted | 16.6 px | 2,500 | 102 ms | 10 / 23 ms | 54 ms | 5 / 10 ms | 6 / 16 ms |
| 2,500 | 2560 x 1440 | zoomed | 42 px | 1,558 | 51 ms | 10 / **81** ms | 57 ms | 4 / 6 ms | 4 / 7 ms |
| 10,000 | 1366 x 768 | fitted | 5.0 px | 10,000 | 166 ms | 13 / 22 ms | 65 ms | 9 / 15 ms | 10 / 15 ms |
| 10,000 | 1366 x 768 | zoomed | 42 px | 288 | 19 ms | 2 / 27 ms | 15 ms | 1 / 7 ms | 1 / 7 ms |
| 10,000 | 2560 x 1440 | fitted | 8.4 px | 10,000 | 183 ms | 26 / **44** ms | 176 ms | 11 / 18 ms | 12 / 22 ms |
| 10,000 | 2560 x 1440 | zoomed | 42 px | 1,558 | 85 ms | 11 / **80** ms | 54 ms | 5 / 12 ms | 4 / 8 ms |
| 62,500 | | | | | Not possible: Stage 4 stops at 100 x 100 | | | | |

**After (Stage 5, rules and placeholders on)**

| Map | Window | View | Hex size | Hexes drawn | Full redraw | Pan step (median / worst) | After the pan ends | Paint hex | Tag hex |
|---|---|---|---|---|---|---|---|---|---|
| 2,500 | 1366 x 768 | fitted | 6.8 px | 2,500 | 47 ms | 5 / 9 ms | 2 ms | 4 / 5 ms | 4 / 6 ms |
| 2,500 | 1366 x 768 | zoomed | 42 px | 288 | 12 ms | 2 / 12 ms | 3 ms | 2 / 13 ms | 2 / 7 ms |
| 2,500 | 2560 x 1440 | fitted | 16.6 px | 2,500 | 87 ms | 13 / 27 ms | 11 ms | 6 / 10 ms | 6 / 9 ms |
| 2,500 | 2560 x 1440 | zoomed | 42 px | 1,558 | 50 ms | 8 / 14 ms | 7 ms | 3 / 30 ms | 4 / 11 ms |
| 10,000 | 1366 x 768 | fitted | 5.0 px | 10,000 | 153 ms | 8 / 15 ms | 3 ms | 7 / 9 ms | 4 / 6 ms |
| 10,000 | 1366 x 768 | zoomed | 42 px | 288 | 12 ms | 1 / 8 ms | 1 ms | 1 / 2 ms | 1 / 2 ms |
| 10,000 | 2560 x 1440 | fitted | 8.4 px | 10,000 | 188 ms | 28 / 37 ms | 26 ms | 13 / 17 ms | 14 / 23 ms |
| 10,000 | 2560 x 1440 | zoomed | 42 px | 1,558 | 73 ms | 9 / 16 ms | 7 ms | 5 / 8 ms | 5 / 9 ms |
| 62,500 | 2560 x 1440 | fitted | 5.0 px | 62,500 | 736 ms | 60 / 80 ms | 42 ms | 18 / 29 ms | 19 / 23 ms |
| 62,500 | 2560 x 1440 | zoomed | 42 px | 1,558 | 69 ms | 10 / 15 ms | 9 ms | 4 / 6 ms | 4 / 6 ms |

What this says:
- **Where the time went:** the worst pan steps were full redraws in the middle of a
  drag (the old renderer redrew everything 40 ms into each drag), and every drag
  ended with another full redraw. Both are gone: zoomed-in worst pan steps fell
  from about 80 ms to about 15 ms, and the wait after a drag from up to 176 ms to
  under 30 ms.
- **Targets:** medians are inside them everywhere up to 10,000 hexes (pan under
  16 ms at 2,500, under 33 ms at 10,000; strokes far under). The worst pan steps
  at the fitted view on the 2560 x 1440 window (27 ms at 2,500, 37 ms at 10,000)
  are over: there every hex is on screen and moves, and the time is Tk repainting
  them all. The occasional 30 ms stroke hex at 2,500 is a one-off, not a pattern.
- **62,500 hexes (Expand maximum 250):** usable, not snappy. Zoomed in it feels
  like a small map. Fitted, panning runs at about 15 frames a second, a stroke hex
  takes about 20 ms, and a zoom step redraws in about 0.75 s (it was 3.3 s before
  photos under 6 pixels were simplified). Opening and the first redraw of such a
  map take a few seconds. That is what the warning above 100 x 100 is about.

**Rules** (model only, re-checking every hex after a rule change, then one hex changing)

| Hexes | Rules | Re-check all | One hex changes | Hexes with rule tags |
|---|---|---|---|---|
| 2,500 | 1 (Coast) | 11 ms | 0.1 ms | 475 |
| 2,500 | 3 (Coast, Open sea, a chained Beach) | 20 ms | 0.1 ms | 642 |
| 10,000 | 1 | 45 ms | 0.1 ms | 1,693 |
| 10,000 | 3 | 88 ms | 0.1 ms | 2,420 |
| 62,500 | 1 | 467 ms | 0.1 ms | 8,628 |
| 62,500 | 3 | 668 ms | 0.1 ms | 13,321 |

The target was about 0.3 s at 2,500 hexes; it takes 20 ms. In the app, the map's
redraw of the changed hexes comes on top (the builder shows the time of each full
re-check).

The scripts are in `dev-tools/` in the project parts (`perf5.py`,
`perf_rules.py`), not in the app.

## Try it yourself

1. Press `Q`, `W`, `E`, `R`, `T`, `S`: the tool changes (the number keys still
   work). Try with Caps Lock on.
2. Edit > Shortcuts..., pick Paint tool, Set..., press `Q`. It says Select tool has
   Q: choose Swap. Now `Q` paints and `W` selects. Point at the Paint button: the
   tooltip says "Paint (Q or 2)". Help > Controls says so too. Reset all to defaults.
3. Click in the Find box and type `q`: it types, the tool doesn't change.
4. Switch to Annotate (`F2`): the same keys pick tools. Switch to Showcase (`F3`):
   they do nothing. `Esc` twice to leave.
5. Tag a hex `cold ocean` and leave it unnamed: the hover window calls it "Cold
   Ocean" in grey italics, and the name box in Hex details shows it as grey hint
   text. Type a name: the name wins. Search "cold ocean": it is found.
6. Edit > Placeholder Names...: try `{biome:2} | Unexplored`, watch the preview,
   try `{biome` to see the error, choose "This map only", Save. Undo puts it back.
7. Paint along the left edge of a rectangle: three columns appear and nothing
   moves. Undo: they go. Do the same on a hexagon: the Shape says Free-form.
8. Set the map to 99 columns and paint the right edge twice: the second time it
   says the map is at its limit. Raise Expand maximum: the warning appears.
9. Edit > Auto-tag Rules...: select Coast in the library, Add to map, tick On.
   Hexes beside the ocean get the "coast" tag. Paint ocean next to land: the land
   becomes coast at once. Undo works.
10. Select a coast hex: in Hex details its "coast" row says auto; point at it for
    the rule. Right-click it, Block: the tag goes. Undo.
11. Open a tag (swamp) in the tag editor, set Cost 3; set mountains Impassable.
    Select a hex, tick Range, choose "By movement", set 4: the outline follows the
    costs. Change the Default move cost to see it change.
12. On a big map (Expand maximum 250, Columns and Rows 250), pan and paint.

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
| Stage 6 (free) | Level down / up, ghost, back one Scale | `Z` `X` `Page Down` `Page Up` `G` `B`, Alt+click |

On macOS, `Cmd` for `Ctrl` and `Option` for `Alt`. Mouse controls are unchanged.

## Conflicts with earlier decisions

- **S1-20** (grid changes aren't undoable): a stroke that grows the map is undone
  with the stroke, as the brief asks. Grid-section changes stay as S1-20 says.
- **S1-14** says "press `5`" for the tag brush: `T` now does it too, and the key can
  change.
- **S4-13** blocked "tool keys 2 to 6" in Showcase: now every tool key except
  Select's (`Q` and `1` by default), whatever they are set to.
- **S4-2, S4-4, S4-6, S4-7, S4-12:** the keys they name are now defaults that can
  change; the behavior they describe is the same. The Mode menu also has
  "Previous Mode".
- **S1-24** (what the hover window shows) is unchanged except that a rule tag's
  line ends with "[auto: rule name]".
- **S4-10** (the Showcase card): tags are now one per row, so rule tags can carry a
  badge.
- **S1-3** says the library's version of a tag wins over a map's copy. Rules work
  the other way on purpose (S5-37): the map's copy is what the map uses.
- The brief's "Don't change how anything looks" and its idea "simplify drawing at
  very small hex sizes": photos under a 6-pixel radius draw as their average color
  (S5-48), the same stand-in S3-8 uses without Pillow.

Two Stage 4 test assertions changed for Stage 5's required behavior: the Showcase
card title of an unnamed hex is its placeholder instead of "Unnamed hex", and the
card's tags are read from its new tag rows (`card.tag_text()`) instead of the body
text.

## Known issues

- Some fixed messages still name the default keys: "only available in Paint mode
  (F1)", "Showcase is view-only. Press Esc to leave it." and the tool hints. Menus,
  tooltips, Help, the tag brush title and the Showcase entry note follow changes.
- On macOS, `Option`+letter types a special character on some keyboard layouts,
  so `Alt+W/A/S/D` panning may not respond there; give panning other keys in the
  Shortcuts window. I couldn't test on a Mac.
- The Find result lists show placeholders muted, not italic (a list box has one font).
- A rule tag in the hover window is marked in text ("[auto: Coast]") rather than a
  drawn badge you can point at, because the hover window never takes the pointer.
- Rules that undo each other (a loop through "doesn't have") end where the last
  pass left them, which can depend on the order of edits. The builder warns about
  such loops.
- Hexes far outside the grid's area are never auto-tagged (rules only look at hexes
  in the grid), so after a regular shape is chosen again, rule tags on hexes left
  outside disappear until they are back inside.
- A Stage 4 build can't open a free-form map, and draws a grown rectangle without
  its added rows on the left or top (it ignores the origin). Stage 4 maps open
  unchanged here.
- Panning the fitted view of a 10,000-hex map on a 2560 x 1440 window can still
  take over 33 ms a step at worst under Xvfb (see Performance).
- Earlier known issues from the Stage 1 to 4 hand-offs that this work didn't touch
  are unchanged.

## For Stage 6

- **One grid, many sheets.** `Document.grid` (a `GridSpec`) is the only grid, so
  every Level shares it and `expand_near` grows it for all of them. What belongs to
  one Level and Scale is in a few places: `doc.cells`, `doc.auto` (rule tags), and
  the caches (`_fill_cache`, `_icon_cache`, `_names`, `rule_engine`'s tag sets,
  `movement_cache`). Moving those into a per-(Level, Scale) "sheet" object, with
  today's map as Surface / top Scale, lets the rule engine, placeholders and
  movement run per sheet unchanged: each reads `doc.all_tags(h)`, `doc.cells` and
  `doc.grid_set` and nothing else.
- **Neighbors across Levels or Scales** aren't used by rules. If Stage 6 wants
  "the hex above has [cave]", add a condition type to `rules.py` (the format keeps
  unknown keys).
- **Keys:** `Z`, `X`, `Page Down`, `Page Up`, `G`, `B` are unbound and listed as
  reserved in `shortcuts.RESERVED`; add commands for them to `shortcuts.COMMANDS`
  and they appear in the Shortcuts window, menus and Help. A user who gave one of
  them to something else keeps it (their stored key wins over a new default, S5-1).
- **File:** Stage 5 adds keys to map version 2: `rules`, `placeholder`,
  `movement` at the top level, `origin` and free-form `cells` in `grid`, `keep` and
  `block` on hexes, `movement` on tags. A version 3 file could hold a list of
  sheets, each with its own `cells`.

## Files

New: `hexmap/shortcuts.py`, `hexmap/naming.py`, `hexmap/rules.py`,
`hexmap/movement.py`, `hexmap/ui/shortcuts_window.py`, `hexmap/ui/naming_dialog.py`,
`hexmap/ui/rules_window.py`, `tests/test_shortcuts.py`, `tests/test_naming.py`,
`tests/test_expand.py`, `tests/test_rules.py`, `tests/test_movement.py`,
`tests/test_gui_stage5.py`, `ai-docs/handoffs/stage-5-handoff.md`, `DECISIONS_TO_REVIEW.md`,
`ai-docs/screenshots/stage-5/*.png`.

Changed: `hexmath.py`, `model.py`, `storage.py`, `settings.py`, `render.py`,
`ui/app.py`, `ui/map_view.py`, `ui/details.py`, `ui/hover.py`, `ui/overlay_column.py`,
`ui/find_panel.py`, `ui/icon_editor.py`, `ui/dialogs.py`, `ui/tag_panel.py`,
`ui/annotate_toolbar.py`, `ui/widgets.py`, `ui/theme.py`,
`tests/test_gui_stage4.py`, `README.md`.

## Screenshots

In `ai-docs/screenshots/stage-5/`:
1. `01-hover-and-details-placeholder.png`: the hover window's muted italic
   "Tundra" with "coast [auto: Coast]", and the details panel's grey hint.
2. `02-showcase-card.png`: the Showcase card with the italic placeholder and the
   "auto" badge.
3. `03-rule-builder.png`: the Coast rule in the builder.
4. `04-shortcuts-window.png`: the Shortcuts window.
5. `05-placeholder-dialog.png`: the placeholder dialog with its preview.
6. `06-range-by-movement.png`: range by movement around mountains and forest.
7. `07-free-form-after-expanding.png`: a hexagon painted past two edges, now Free-form.
