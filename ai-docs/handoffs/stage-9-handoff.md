# Hand-off: Stage 9

Stage 9 renames the app **Hexplore** and gives it twenty changes on top of Stage 8. The
toolbar is **one row**, the Tag brush is the **Tag Stamp**, and Shift+wheel steps through
every tool's strip. The keys are your **Orthodox** layout, with its **Southpaw** mirror
one click away. Two new tools: **Path** draws rivers, roads and trails between or through
hexes, in **path styles** that can carry tags, and **Link** links two hexes with two
clicks. The terrain palettes have new swatches, there are two **Underground** palettes,
and every terrain swatch gives its hexes an **Elevation** and an **Obstructed View?**.
Hex borders work in every mode, every control has a tooltip, descriptions fold away and
new text boxes take your typing at once. And the look is smoother: every icon of the
interface is a smooth image from an SVG set you can redesign, colored hexagons and Tk's
own checkboxes and arrows are smooth too, the app icon has seven sizes, and on Windows
the window stays crisp on monitors at different scales.

It is built on the Stage 8 folder (your `Downloads\hexmap-stage8`), checked against
Stage 8's own results before anything changed (409 passed with Pillow, 408 with 14
skipped without). It was built in steps 9.01 to 9.20 with no checkpoints (as asked),
each step a working, tested app with its own patch.

New choices are logged as **S9-1 to S9-72** in `DECISIONS_TO_REVIEW.md`. The earlier
decisions are kept; the ones Stage 9 changes are marked there (**Stage 9:**) and listed
below by id.

## What I built

**9.01 The name Hexplore, and the Tag Stamp.** The window title, Help and About, dialog
titles and messages, the README and the launcher say Hexplore. The Tag brush is the **Tag
Stamp**, and the tag it puts down is **the current tag** everywhere you read it.

**9.02 Orthodox keys and the Southpaw layout.** Your keys are the defaults (tools on
`1 2 3 4` and `Q W E R`, no second keys); the keys you had saved that equal them were
dropped once, so they follow the layout switch like any default (S9-4: all 18 of yours
were equal). **Edit > Shortcuts...** has **Layout: Orthodox / Southpaw** at the top:
Southpaw puts every key at its mirror place on the right of the keyboard. Keys you set
yourself stay as you set them. The full table is below.

**9.03 One toolbar row.** Modes, the eight tools, then the current tool's options, then
Undo, Redo and Clear paint, in one row that fits 1280 pixels. The options narrow first:
strips get shorter (their arrows stay) and long lines (Select's hint, Move's line,
Erase's keys) drop to two small lines, with the whole text in a tooltip.

**9.04 Shift+wheel for every strip; Annotate's toolbar resizes.** Shift+wheel over the map
steps through the Paintbrush's, the Icon Stamp's and the Tag Stamp's strips (and Path's
styles), round at both ends; the status bar names each. Annotate's floating toolbar has a
corner to make it wider; its narrowest is what its top row needs.

**9.05 and 9.06 Tooltips on everything, on screen.** Every tooltip is measured before it
shows and placed inside the screen (sliding left at the right edge, flipping above at the
bottom); the Fields tooltip has its blank line back. Every control has a tooltip: written
ones for the main window, and a short one made from a control's own text for anything
else, dialogs included (the list is below).

**9.07 Descriptions fold away.** A small "i" starts each description; click it to fold
the text to one line, again to unfold. Long explanations were shortened, the rest moved
into tooltips (the list is below). Folds are remembered.

**9.08 New text boxes take the typing.** Every name prompt and dialog puts the cursor in
its first box with the text selected, so you can type at once.

**9.09 to 9.11 Terrain.** Terrain & Biomes and Muted Terrain have 21 swatches (coral
reef, mudflats, savanna, farmland, taiga, glacier, badlands, blighted land, high peaks
and chasm are new; grassland, snow and lava left, and hexes painted with them keep their
color and tags). Every swatch has a starter tag with an **Elevation** and an
**Obstructed View?** (below); they show first in Hex details' Fields as standard fields,
where a hex can have its own value. **Underground** and **Muted Underground** come after
Muted Terrain, with 15 cave swatches under a new top-level tag, "underground". Your
library gets the new tags and values once, with a backup
(`user_data/tag_library.before-stage9.json`).

**9.12 to 9.14 Paths.** The **Path** tool (`E`) draws paths **between** hexes (along
their edges, corner to corner) or **through** them (centre to centre). Drag from a path's
end to extend it, onto another's end to join them, Shift+drag to cut, right-click to
rename, restyle or delete. Built-in styles: River, Stream, Road and Trail; the + makes
your own (color, width, solid, dashed or wavy, curved or straight, a border, and
**tags**, which go on every hex the path touches). Paths are saved in the map, undo one
step at a time, move with the Move tool, turn with the grid, export, and work on every
Level and Scale.

**9.15 The Link tool.** `R`: click a hex, then another (on this Level or, after `Z` or
`X`, another), and they are linked, two-way or one-way. The options row shows the marker
new links get.

**9.16 Hex borders in every mode.** `V` turns hex borders on and off in Paint, Annotate
and Showcase, each mode keeping its own setting; Showcase says so in a small fading note.

**9.17 and 9.18 A smoother look.** Every fixed icon of the interface (68 ids: panel and
stash buttons, the + hexagon, arrows, grips, the resize corner, Air and Void, the Layers
eyes, the checklist boxes, the knob, the "i"...) is now a smooth PNG made from an SVG in
`assets/ui-icons/`, at six display scales, picked to match yours. Hexagons in a color you
choose (swatches, tag colors, the legend, the current-color chip) are drawn smooth at run
time. Tk's own checkboxes, radio buttons and arrows use the same set. The app icon is
smooth at 16 to 256 pixels, in the window and in the launcher.

**9.19 Crisp on every monitor; solid outlines.** On Windows the app is per-monitor DPI
aware: when you let go of the window on a monitor with other scaling, it is drawn again
at that monitor's scale (same size on the monitor, the same view, layout, mode, selection
and search). The box-select rubber band, an image layer's frame, the icon editor's frame
and the link dialog's marks are solid lines now. The Move tool's ghost keeps its
checkerboard: a half-transparent image was two to three times slower here (S9-69).

**9.20 The launcher.** `Click here to start.exe` rebuilt: Hexplore in its messages and
version information (Stage 9), its log at `%TEMP%\Hexplore.log`, the new icon.

### Terrain values (9.10, 9.11)

| Swatches | Elevation | Obstructed View? |
|---|---|---|
| deep water, shallow water, coral reef, beach, mudflats, meadow, savanna, farmland, desert, tundra, blighted land | 0 | No |
| forest, jungle, taiga, swamp | 0 | Yes |
| hills, badlands, glacier | 1 | No |
| mountain | 2 | No |
| high peaks | 3 | No |
| chasm (also Underground) | -1 | No |
| Underground: cavern (open cave floor), old mine (timbered shafts), crystal grotto (glittering walls), ice cave (frozen walls), salt cavern (white crystal salt), flooded passage (waist-deep water), mineral pools (hazardous) | 0 | No |
| Underground: stalagmite forest (stone columns), fungal grove (giant mushrooms), foul air (hazardous), webbed tunnels (hazardous) | 0 | Yes |
| Underground: upper ledge (a raised shelf over the floor), rubble (collapsed rock) | 1 | No |
| Underground: solid rock (the cave wall) | 3 | Yes |

Underground elevations count from the Level's floor. The notes in brackets are the
brief's; swatches have no description of their own, so they live here.

## Tests

- **483 passed** with Pillow; **482 run, 16 skipped** without (the Pillow-only tests, and
  one that reads the built launcher with `pefile`), on
  Python 3.9 (Tk 8.6) and Python 3.12 (Tk 9.0), under Xvfb on Linux. Stage 8 had 409 /
  408 + 14.
- New: `tests/test_stage9.py` (a class per step: the one-time key and library updates,
  the Southpaw mirror, the palettes and their muted twins, Elevation and Obstructed View?,
  paths (geometry, extending, joining, cutting, undo, saving, old maps, tags on Levels and
  Scales), path styles, the Link tool, hex borders, the icon set (every id in
  `claude/system-icons.md` has its SVG and its PNGs at every scale; the loader's fallback),
  the runtime PNG writer, tooltip placement near every edge, main.py's DPI calls and the
  monitor watch, the launcher's names) and `tests/test_gui_stage9.py` (one GUI test per step, in order, on one
  window, then a restart).
- **Tests of old behavior I changed** (each for the behavior this stage changes):
  - 9.01: `test_gui_stage7` (the Tag Stamp tool group), `test_gui_stage8` 8.07 (tool
    names), `test_stage7` ToolShortcutTest (group).
  - 9.02: `test_shortcuts` (defaults, fallback, conflicts, clear and reset, labels),
    `test_stage7` ToolShortcutTest, `test_stage8` ToolKeysTest, `test_gui_stage5`
    test_1_shortcuts, `test_gui_stage6` (Z, not Page Down), `test_gui_stage7` 7.10
    (Shift+W picks Erase), `test_gui_stage8` 8.07 and 8.14.
  - 9.03: `test_gui_stage7` 7.04 and `test_gui_stage8` 8.08 (pick the Paintbrush to see
    its strip), 8.09 (the strip scrolls), 8.12 (Erase's chips; the mode's label), 8.14
    (the Move line).
  - 9.04: `test_gui_stage4` test_6 (the saved Annotate toolbar has "width").
  - 9.05: `test_gui_stage8` 8.05 (the Fields text). 9.07: `test_gui_stage8` 8.15 (the
    images note's longer part).
  - 9.09: `test_stage7` LibraryUpdateTest (Stage 9's update), ColorTagsTest
    (blighted land at 16), `test_tags` test_starter_library, `test_gui_stage3` (the
    fourth swatch is beach).
  - 9.10: `test_stage7` ElevationTest (forest has 0 now), LibraryUpdateTest.test_update,
    `test_tags` test_starter_library, `test_gui_stage7` 7.11 and 7.23.
  - 9.11: `test_palettes_photos` test_builtins, `test_stage8` PalettesTest (the order),
    `test_gui_stage3` (seven palettes), `test_gui_stage8` 8.08 (the dropdown), `test_tags`
    test_paths_and_ancestors.
  - 9.12: `test_modes` (paths in Annotate), `test_stage8` ImageLayersTest (the known map
    keys grew). 9.14: `test_modes` (path style routes).
  - 9.13 and 9.15: `test_gui_stage8` 8.07 (Path and Link after Erase), `test_shortcuts`
    (E and R are bound), `test_stage8` ToolKeysTest (R is Link), `test_gui_stage7` 7.04
    and 7.10 (the strip is narrower at 1280 px).
  - 9.16: `test_gui_stage4` test_4_annotate and `test_gui_stage8` 8.01 (hex borders work
    in Annotate).
  - 9.18 and 9.19: `test_gui_stage9` 9.18 (Tk's image elements are named per display
    scale).
  - 9.20: `test_stage8` LauncherTest (the launcher's names and log are Hexplore's).

## Performance

Under Xvfb (software drawing), 1366 x 768, Python 3.9 with Pillow, on the same machine,
`dev-tools/perf9.py` (perf8's measurements, which also run on Stage 8's folder, plus
Stage 9's rows) against Stage 8: the same colorful map as before (biome tag colors, a
star on every 7th hex, labels on). Medians of several runs, in ms; "pan" is one step of a
14-pixel drag, "paint" and "tag" one hex of a stroke (median / worst). This machine is
noisy: the same code varies by 20 to 40% from run to run.

**Panning, painting, tagging** (`plain`; `paths50`: the same with 50 River paths of 20
steps on the map, Stage 9 only):

| Map | View | Redraw S8 / S9 | Pan S8 / S9 | Paint S8 / S9 | Tag S8 / S9 | With 50 paths: redraw, pan, paint, tag |
|---|---|---|---|---|---|---|
| 2,500 | fitted (6 px) | 37.6 / 41.0 | 2.3 / 2.7 | 0.2 / 0.2 | 0.1 / 0.1 | 43.7, 2.5, 0.2, 0.1 |
| 2,500 | zoomed (42 px) | 10.8 / 12.9 | 1.2 / 1.4 | 0.2 / 0.1 | 0.1 / 0.1 | 13.0, 1.4, 0.1, 0.1 |
| 10,000 | fitted (5 px) | 154 / 160 | 8.6 / 8.4 | 0.1 / 1.6 (*) | 0.1 / 0.1 | 174, 8.6, 1.1, 0.1 |
| 10,000 | zoomed (42 px) | 15.1 / 17.9 | 1.7 / 1.8 | 0.1 / 0.1 | 0.1 / 0.1 | 18.4, 1.3, 0.1, 0.1 |

(*) Not a slowdown: perf9 paints the map's first 40 hexes. Stage 8's taller toolbar put
them just above the view's top edge, so nothing was drawn; Stage 9's one-row toolbar
leaves them on screen. Painting a hex that shows costs about 1.2 ms on a fitted
10,000-hex map in both stages (measured on the same hexes, both on screen). The worst tag
time (the first use of a tag, which works out every hex's colors) was about 20 / 20 ms
at 2,500 and 87 / 82 ms at 10,000, fitted.

**Moving 100 hexes** (`move`: a 10 x 10 selection dragged one hex per step, then
dropped) and **the rubber band** (`rubber`, new in 9.19: Shift+drag with Select, 12
steps, then the release):

| Map | View | Move drag S8 / S9 | Drop S8 / S9 | Rubber band step S8 / S9 | Release S8 / S9 |
|---|---|---|---|---|---|
| 2,500 | fitted | 6.0 / 4.0 | 23.3 / 22.7 | 1.1 / 1.0 | 92 / 101 (2,300 hexes picked) |
| 2,500 | zoomed | 2.8 / 3.2 | 18.7 / 19.4 | 0.4 / 0.3 | 9.9 / 11.8 |
| 10,000 | fitted | 10.4 / 10.4 | 55 / 51 | | |
| 10,000 | zoomed | 3.4 / 3.0 | 37 / 33 | | |

**Toolbar and panel redraws** (`ui`, new in Stage 9; the icon images touch all of them):
the Paintbrush's strip, its first draw (Stage 9 makes the palette's smooth hexagons
then, once), the current-color chip, the stash buttons (four panels stashed), Layers
(its eyes), the Tags tree (its swatches), Hex details with the tag checklist (one hex
picked), a section folding and unfolding, and a tool switch:

| Map | Strip | First draw | Chip | Stash | Layers | Tags tree | Hex details | Fold | Tool |
|---|---|---|---|---|---|---|---|---|---|
| 2,500, S8 / S9 | 0.4 / 0.4 | - / 4.0 | 0.7 / 0.6 | 1.0 / 0.6 | 0.4 / 0.3 | 7.0 / 7.9 | 0.8 / 1.1 | 1.6 / 0.6 | 0.6 / 0.5 |
| 10,000, S8 / S9 | 0.4 / 0.3 | - / 3.5 | 0.6 / 0.6 | 0.9 / 0.8 | 0.3 / 0.3 | 29.9 / 32.5 | 0.8 / 1.1 | 1.7 / 0.7 | 1.8 / 1.8 |

Stage 9 pans, paints, tags and moves as Stage 8 did, inside the targets (16 ms at 2,500
hexes, 33 ms at 10,000), with or without paths. Two panel refreshes are slower than
Stage 8's, for content Stage 9 added, not for the smoother look (9.17 to 9.19 measured
the same as the step before each time): the Tags tree has about 40 more starter tags to
list, and Hex details has the standard fields. A palette's first strip draw makes its
smooth hexagons once (3 to 4 ms). The smooth-look steps measured against the step before
them (S9-60, S9-65, S9-70): strip, current-color chip, stash buttons, Layers, Tags tree,
Hex details, a section fold, a tool switch and a zoomed pan step were the same within the
noise.

## Try it yourself

1. Unzip `hexmap-stage9.zip` and **double-click `Click here to start.exe`** in the
   `hexmap-stage9` folder. If Windows says it "protected your PC", choose **More info**,
   then **Run anyway**. The window says **Hexplore**; your tags, palettes, rules and
   settings from Stage 8 are there.
2. Look at the toolbar: one row, eight tools. Press `1`, `2`, `3`, `4`, `Q`, `W`, `E`,
   `R` and watch the options change after the tools. Make the window narrower: the strip
   gets shorter, the arrows stay.
3. Paintbrush (`2`): open the palette dropdown: Terrain & Biomes, Muted Terrain,
   Underground, Muted Underground. Paint a few hexes with forest, hills and high peaks.
   Hold **Shift and turn the wheel** over the map to step through the swatches; do the
   same with the Icon Stamp (`3`) and the Tag Stamp (`4`).
4. Click a forest hex with Select (`1`): Hex details > Fields starts with **Elevation 0**
   and **Obstructed View?** ticked. Type 1 in Elevation: it is the hex's own now (an x
   puts the tags' value back). Point at the hex: the hover window shows both.
5. **Edit > Shortcuts...**: choose **Southpaw** at the top; the tools move to `0 9 8 7`
   and `P O I U`. Switch back to Orthodox.
6. Path tool (`E`): pick River, drag across the map along the hex edges. Drag from its end
   to make it longer. **Shift+drag** across it to cut it. Right-click it to rename it.
   Pick Road and choose **Through hexes**, then drag through some hexes. Click the **+**
   after the styles, make a style with a tag, draw with it, and see the tag in Hex
   details ("path").
7. Link tool (`R`): click a hex, then another: they are linked (the hover window lists
   it). Choose **One-way**, click a hex, press `X` to go up a Level (add one in Layers
   first), click a hex there.
8. Press `V` in Paint, then `F2` (Annotate) and `V` again, then `F3` (Showcase) and `V`:
   each mode keeps its own hex borders; Showcase says it in a small fading note. `Esc`
   leaves Showcase (a first `Esc` clears a selection).
9. Point at anything for a moment: it has a tooltip. Click a small "i" at the start of a
   description (Layers has one): it folds to one line.
10. Open a name prompt (Layers > Rename...): type straight away.
11. Look closely at the panel buttons, arrows, checkboxes and the Layers eyes: smooth. If
    you have two monitors with different scaling, drag the window to the other one and
    let go: after a moment it is drawn again at that scale.
12. Shift+drag with Select: the box is a solid line now.

## Final shortcut table

The Orthodox layout is the default; Southpaw is its mirror (Edit > Shortcuts...). "-" is
no key to start with (Edit > Shortcuts... can give one).

| Group | Command | Orthodox | Southpaw |
|---|---|---|---|
| Tools | Select | `1` | `0` |
| Tools | Paintbrush | `2` | `9` |
| Tools | Icon Stamp | `3` | `8` |
| Tools | Tag Stamp | `4` | `7` |
| Tools | Move | `Q` | `P` |
| Tools | Erase | `W` | `O` |
| Tools | Path | `E` | `I` |
| Tools | Link | `R` | `U` |
| Tag Stamp tool | Previous tag in the tree | `Shift+W` | `Shift+O` |
| Tag Stamp tool | Next tag in the tree | `Shift+S` | `Shift+L` |
| Tag Stamp tool | Close the tag, or go to its parent | `Shift+A` | `Shift+K` |
| Tag Stamp tool | Open the tag, or go to its first child | `Shift+D` | `Shift+;` |
| View | Fit grid to window | `F` | `J` |
| View | Zoom in / out | - | - |
| View | Coordinate labels | `C` | `,` |
| View | Hex borders | `V` | `M` |
| View | Pan left / right / up / down | `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` | `Alt+K` / `Alt+;` / `Alt+O` / `Alt+L` |
| View | Hover window, Auto-expand canvas | - | - |
| Levels and Scales | Level down / up | `Z` / `X` | `/` / `.` |
| Levels and Scales | Show other Levels | `G` | `H` |
| Levels and Scales | Back up one Scale | `B` | `N` |
| Levels and Scales | Next smaller Scale at the selected hex | - | - |
| Modes | Paint / Annotate / Showcase | `F1` / `F2` / `F3` | `F12` / `F11` / `F10` |
| Modes | Next / previous mode | `Tab` / `Shift+Tab` | `\` / `Shift+\` |
| Find | Find hexes | `Ctrl+F` | `Ctrl+F` |
| File | New map, Open map | - | - |
| File | Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` | the same |
| File | Export image | `Ctrl+E` | `Ctrl+E` |
| Edit | Undo / Redo | `Ctrl+Z` / `Ctrl+Y` | the same |
| Edit | Clear selection (leave Showcase) | `Esc` | `Esc` |
| Edit | Placeholder names, Auto-tag rules, Palettes, Icon palettes, Path styles, Shortcuts | - | - |

Mouse: Shift+wheel steps through the tool's strip; Shift+click fills (Paintbrush);
Shift+drag box-selects (Select) or cuts paths (Path); Alt+click dives into a hex.

## Conflicts with earlier decisions

Each is marked **Stage 9:** in `DECISIONS_TO_REVIEW.md`.

- **S1-26, S4-21, S8-3** Hex borders ("gaps") work in every mode, each with its own
  setting; renamed "Hex borders" (9.16).
- **S3-1, S8-24** Six built-in palettes: Terrain & Biomes and Muted Terrain with new
  swatches, then Underground and Muted Underground (9.09, 9.11).
- **S4-16** Annotate also draws paths and makes links (9.12 to 9.15).
- **S4-24, S8-35, S8-58, S8-48** One toolbar row with the options after the tools;
  Annotate's strips no longer stop at 320 px; Move's line and Erase's legend fit the row
  (9.03, 9.04).
- **S5-1, S5-4, S5-7, S5-8, S8-55** The Orthodox defaults: no second keys (your saved
  keys equal to them dropped once), Shift+letter falls back only without Ctrl, no Page
  Up / Page Down for Levels, no arrow-key panning, Move on `Q` (9.02).
- **S7-14** Swatches taken out of the built-ins aren't "missing": their hexes keep color
  and tags (9.09).
- **S7-15, S8-39** Path tags come after icon tags (9.12).
- **S7-44, S8-21** Shift+wheel works for all three strips (9.04).
- **S7-98 to S7-102** Obstructed View? beside elevation; a hex's own value first; every
  terrain tag has values; the rule loop check counts the standard fields; shading covers
  every terrain hex (9.10, 9.11).
- **S8-23** The Tag Stamp; eight tools with Path and Link after Erase (9.01, 9.13, 9.15).
- **S8-75, S8-76** The launcher's log is `%TEMP%\Hexplore.log`; its icon has seven sizes
  and its version information says Hexplore, Stage 9 (9.18, 9.20).
- Within Stage 9: **S9-43** (the + makes path styles, 9.14) and **S9-63** (Tk's image
  elements per display scale, 9.19).

## Descriptions and tooltips (9.06, 9.07)

**Descriptions shortened, with the rest in their tooltip.** Each old description was
the two parts together (with small wording changes); what shows now is the first part,
and pointing at it (or at the "i") shows the second:

| Where | Shows now | In its tooltip |
|---|---|---|
| Layers, the Levels | Levels: sky islands above the Surface, caves below. | Each Level has its own hexes on the same grid. Z / X go down and up. Drag a Level to move it. |
| Layers, one Level | Add a Level to stack it over or under this one. | Its eye shows or hides it, and its % says how strongly it draws. |
| Layers, several Levels | The bold Level is the one you work on: it always shows. | Click an eye to show or hide another Level; drag a % sideways, or click it, to set how strongly a Level draws. G hides the other Levels or brings them back. |
| Layers, images | Images sit among the Levels but have no hexes. | So an image is never the Level you work on. Click one to pick it. |
| Layers, images without Pillow | Images need Pillow to show (Help > Install Pillow...). | Until then each shows as an outline on the map. |
| Layers, Scales | Alt+click a hex to see it at the next smaller Scale. | The base Scale holds the grid; it and the Scales above it are shown whole... (the rest of the old note) |
| Layers, an image's place | Center and size in base Scale hexes, rotation in degrees. | On the map: drag the picture to move it, a corner to resize it (Shift keeps its shape), the round knob to turn it (Shift: 15 degree steps). |
| Tags, colors | Blue: this map only. Grey: not in this map yet. Orange: from another computer. | Grey: library tags not in this map yet. Orange: library tags from another computer. |
| Tag priority | The highest tag here gives a hex its look. | When a hex with no hand paint has several tags with a look (Advanced, in the tag editor), the highest one here is shown. Drag a row, or use Move up and Move down. |
| Icons | Pick icons in the Icon Stamp's strip, or drag one onto the map. | Make your own with the strip's + or in Edit > Icon Palettes.... Click or drag across hexes to stamp; Shift+click removes. An icon dragged from the strip goes exactly where you drop it. An icon's tags go to every hex with that icon. |
| Edit > Shortcuts | Select a command, then Set a new key or Add another one. | Set replaces the first key. A tool's own commands work only while that tool is active, and come first then. |
| Placeholder names | Unnamed hexes are called by this template. | A name you type always wins, and placeholders are never stored as names. |
| The link dialog | Click a hex to choose it. | Drag to move the map, scroll to zoom. The white outline is the hex you are linking. |
| The link dialog, another Level | This hex's own place is suggested (stairs straight down, say). | Every Level has the same grid. |
| The icon editor | Drag an icon to move it, a corner to scale it, the knob to turn it. | Hold Shift while turning to snap to 15 degrees. |

**Merged into a control's tooltip (the label is gone):** "Hold Shift while stamping to
remove." (the Remove tag radio button's), Layers Advanced's "When you look closer at a big
hex..." (its checkbox's), Hex details' "Top first" (the icon list's).

**Made foldable as they were:** Hex details' Links, Fields, Icons, rules and library
notes; Placeholder names' syntax; the Export dialog's "what" line; the Scale dialog's
size prompt; the marker dialog's note; the icon tags dialog's note.

**Windows whose tooltips are written for them:** Paint's toolbar and mode switch, every
left section (Find, View, Overlays, Layers with its rows, Grid, Icons, Tags with its tree,
Tag priority, the docked Hover section's header), Hex details in every form (panel,
Annotate's, pop-outs, the double-click window), Annotate's toolbar, the floating Find bar,
the Levels and Scales bar, the stash and header buttons, the Shortcuts window's layout
switch, the Path and Link options.

**Windows whose tooltips come from the fallback** (a short tooltip from the control's own
text or label, made the first time the pointer rests on it): Shortcuts, Placeholder
names, Auto-tag rules, Palettes and the palette editor, Icon palettes, the icon and swatch
editor, the details window, the tag, link, Scale, Level, field, marker, Export, New
swatch and New path style dialogs, Path Styles, the key and conflict boxes, Help windows.

## For the icon redesign

- **Where:** `assets/ui-icons/svg/<id>.svg` (and `<id>--state2.svg` for a second look:
  under the pointer, or chosen), each at its size at 100% display scale, listed in
  `assets/ui-icons/icons.json`. `assets/ui-icons/README.md` explains it all.
- **The ids** (68): the pack's (`claude/system-icons.md`) plus Stage 9's new ones:
  - 9.17: `chevron-down-12`, `chevron-left-12`, `chevron-right-12` and the `-10` sizes
    (the smaller arrows), `swatch-ring` (the chosen swatch's ring alone; the colored hex
    is drawn by the app), `tag-chip-pin` (the 5 px pin corner alone), `icon-thumb` (the
    thumbnail's hex; second look: chosen) and `icon-thumb-dot` (the keeps-position dot),
    `knob` (the image and icon editor handles' round knob), `info` (the descriptions'
    "i"; second look under the pointer), `path-picked` (the frame round the picked path
    style).
  - 9.18: `ttk-check`, `ttk-check-on`, `ttk-check-mixed`, `ttk-check-disabled`,
    `ttk-check-on-disabled`, `ttk-radio`, `ttk-radio-on`, `ttk-radio-disabled`,
    `ttk-radio-on-disabled`, `ttk-combo-arrow` (second look: disabled),
    `ttk-scroll-up`, `ttk-scroll-down`, `ttk-scroll-left`, `ttk-scroll-right`,
    `ttk-spin-up`, `ttk-spin-down` (second looks under the pointer), and `app-icon`
    (64 x 64, rendered at 16 to 256).
- **To swap in a redesign:** save each new SVG over the old one at the same size, then
  in the Hexplore folder run `py -m pip install resvg_py` (once) and
  `py dev-tools\build_ui_icons.py`; it writes the PNGs at 100 to 250% and warns about
  any SVG whose size isn't its id's. Start Hexplore: no code changes. For the app icon,
  also remake `launcher/hexmap.ico` and the exe (`launcher/build.md`).
- The first set copies Stage 8's drawing exactly, only smooth, so nothing looks
  different until the redesign arrives.

## Known issues

- **Two monitors at different scales were not tried on Windows.** The window is drawn
  again at a monitor's scale under Xvfb in the tests (by telling the app the scale), but
  the Windows side (the DPI calls, `GetDpiForWindow`, when Windows sends the moves) is
  untested. A scale changed in Windows' settings while Hexplore runs is noticed at the
  next move or resize of the window. A window that opens on a monitor other than the
  main one is drawn twice at the start. Windows of their own (dialogs, Palettes, Path
  Styles, Shortcuts, Help, Hex details' window) keep their old size until opened again.
- **The launcher is tested under Wine 9.0, not on Windows**, as in Stage 8: found on
  PATH and in the registry, a dropped map passed along, Python's error and the no-Python
  boxes (`launcher/wine-test/`).
- **The Move ghost is still a checkerboard** (S9-69): half-transparent images were two
  to three times slower per drag step here.
- **Speed was measured on Linux under Xvfb.** Windows draws smooth images with its own
  blending; icons on a known background are flattened onto it, which Tk draws fastest
  on every system, but the timings on Windows are unknown.
- **At 1280 pixels with eight tools** the Paintbrush's strip shows two swatches
  (S9-53), and a window narrower than about 1210 pixels shows only its arrows (Shift+wheel
  still steps through it). The app opens at 94% of the screen's width.
- **Paths on other Scales stay as drawn when a Scale's size changes** (S9-42).
- **Placeholder names** use tag names only; the terrain values come through the tags
  (S9-32).
- Stage 7's and Stage 8's known issues are unchanged (parked): a floating pop-out shorter
  than its section cuts off; floating panels can overlap; Annotate's toolbar can't be
  stashed; pop-outs hide in Annotate and Showcase; tag icons repeat on small hexes; field
  values aren't inherited; the Layers counts are the base Scale's; the first use of a tag
  on a big map is slow; image layers mix approximately under a part-transparent Level;
  moving hexes moves only the Scale on screen.
- Everything was tested on Linux (Xvfb, no window manager).

## For the next stage

- **Paths** (`hexmap/paths.py`, no tkinter): a corner is `(q, r, t)`, the one name of the
  point where three hexes meet; a path is `{id, kind, points, style, name, level,
  scale}` in the Document's `paths` (the map's "paths" key), `kind` "between" (corners)
  or "through" (hexes). One call, `doc.draw_path(kind, points, style, start=, end=)`,
  draws, extends and joins; `doc.cut_paths(steps)`, `rename_path`, `restyle_path`,
  `delete_path`; every edit is one EDIT_PATHS undo step. Styles are `doc.path_style(sid)`
  (built-ins in `paths.py`, yours in `user_data/path_styles.json`, maps carry copies).
  Drawing is `hexmap/path_draw.py` (curves, waves, dashes), shared by the map
  (`render.py`, its own "paths" layer), the strips and exports.
- **Path tags:** `doc.path_tags(h)` gives the tags of the styles of the paths touching
  hex h (`doc.paths_at(h)`), worked out live like color and icon tags, after icon tags in
  `all_tags`, with Block on a hex; `path_tag_sources(h, tid)` says which paths.
- **The two values for the fog of war:** `doc.elevation(h)` (the hex's own, else the
  highest among its tags) and `doc.obstructed(h)` (the hex's own, else Yes when any tag
  says Yes; None when nothing says). `doc.tags_elevation(h)` / `tags_obstructed(h)` give
  the tags' value and the tag it comes from; `doc.standard_fields(h)` the Hex details
  rows. Sight can ask for both per hex, on any Level and Scale (the sheet API).
- **The image set:** `hexmap/ui/icon_images.icon_image(id, scale, state, master, bg)`
  returns the PNG for the display scale nearest the app's (`scale_of(app.px)`), kept per
  window; with `bg` it is flattened onto that color (Tk draws those faster: use it where
  the background is known). Missing files fall back (another size, the first look, a grey
  box) and are logged once. Colored shapes come from `hexmap/ui/smooth.hex_image`.
  `dev-tools/build_ui_icons.py` makes the PNGs.
- **Display scale:** `app.px(n)` converts design pixels; `app.rescale(scale)` builds the
  main window again at another scale (`_build_window` and `_refresh_window`, which the
  start uses too). Anything new in the main window that keeps state only in its widgets
  should save it in the settings or the app, so it survives a rescale; a delayed job
  should look its widget up when it runs (as `later("counts", ...)` does).
- **Tooltips:** `hexmap/ui/tips.py` (texts, `tip()`, `apply_tips()`, the fallback);
  **descriptions:** `widgets.Description`; **typing:** `widgets.take_typing`.
- **Settings new in Stage 9:** `shortcut_layout`, `shortcut_updates`,
  `folded_descriptions`, `gaps` (per mode), `path_style`, `link_one_way`;
  `annotate_toolbar` has "width"; `user_data/path_styles.json`.
- `dev-tools/perf9.py` repeats the timings (rows `rubber`, `ui`, `paths`, `paths50` are
  new); `dev-tools/shot.py` takes screenshots.

## Where everything is

In the project:
- `claude/stage-9-handoff.md`: this document.
- `claude/decisions-to-review.md`: every decision, S1 to S9, with Stage 9's changes
  marked.
- `claude/stage-9-progress.md`: the step-by-step log (marked "Stage 9 complete").
- `claude/hexmap-stage9/`: the Stage 9 folder as edits to the Stage 8 folder and new
  files, in text parts, with `how-to-unpack.md` (which says how the binary files are
  handled: the launcher and its icon, and the icon PNGs, made again from their SVGs) and
  the manifest. The step patches were deleted once the bundle was saved and checked.
- `claude/standing-rules.md`, `claude/stage-9-prompt.md`: the rules and the brief.

In the zip (`hexmap-stage9.zip`): the whole app with `Click here to start.exe` next to
`main.py`, `README.md`, this file, `DECISIONS_TO_REVIEW.md`, and the screenshots in
`ai-docs/screenshots/stage-9/` (the earlier stages' are beside them). Its `user_data/` holds
the tag library, rules, palettes and settings from your Stage 8 folder, untouched:
Stage 9's one-time updates run on them the first time Hexplore starts.

On GitHub: `jpaulo2004/Hexplore` (main), the same folder (see the last message of the
chat for whether the push worked).

## Files

New: `hexmap/paths.py`, `hexmap/path_draw.py`, `hexmap/ui/tips.py`,
`hexmap/ui/path_tool.py`, `hexmap/ui/path_styles.py`, `hexmap/ui/link_tool.py`,
`hexmap/ui/icon_images.py`, `hexmap/ui/smooth.py`, `hexmap/ui/dpi.py`,
`assets/ui-icons/` (`README.md`, `icons.json`, 100 SVGs, 601 PNGs),
`dev-tools/build_ui_icons.py`, `dev-tools/perf9.py`, `tests/test_stage9.py`,
`tests/test_gui_stage9.py`, `ai-docs/handoffs/stage-9-handoff.md`, `ai-docs/screenshots/stage-9/*.png`.

Gone: `hexmap/ui/eye.py` (the eyes are icons), `assets/icon.png` (the app icon is
`assets/ui-icons/svg/app-icon.svg`).

Changed: `main.py`, `hexmap/__init__.py`, `export.py`, `library_update.py`, `model.py`,
`modes.py`, `palettes.py`, `render.py`, `rule_text.py`, `rules.py`, `settings.py`,
`shortcuts.py`, `storage.py`, and in `ui/`: `annotate_toolbar.py`, `app.py`,
`details.py`, `dialogs.py`, `erase_legend.py`, `export_dialog.py`, `find_panel.py`,
`floating.py`, `hover.py`, `icon_editor.py`, `icon_palette_dialog.py`, `icon_panel.py`,
`icon_strip.py`, `image_handles.py`, `layers_panel.py`, `link_dialog.py`, `map_view.py`,
`mode_widgets.py`, `move_tool.py`, `naming_dialog.py`, `overlay_column.py`,
`palette_dialog.py`, `place.py`, `rules_window.py`, `shortcuts_window.py`,
`swatch_strip.py`, `symbols.py`, `tag_panel.py`, `tag_strip.py`, `theme.py`,
`widgets.py`; `launcher/` (`launcher.c`, `launcher.rc`, `launcher.manifest`,
`hexmap.ico`, `build.md`) and `Click here to start.exe` (rebuilt); the old tests listed
above; `assets/README.md`, `user_data/README.txt`, `README.md`,
`DECISIONS_TO_REVIEW.md`.

## Screenshots

In `ai-docs/screenshots/stage-9/`:
- `01-toolbar-each-tool-1280.png`: the one-row toolbar at 1280 pixels with each of the
  eight tools picked (Select, Paintbrush, Icon Stamp, Tag Stamp, Move, Erase, Path, Link).
- `02-erase-legend-ctrl-alt.png`: Erase's legend with Ctrl+Alt held (everything lit).
- `03-paths-on-the-map.png`: a river between hexes, a road with its border, a trail
  through hexes, with the Path tool's style strip.
- `04-link-tool-line.png`: the Link tool after the first click, One-way, its line to the
  pointer.
- `05-four-terrain-palettes.png`: Terrain & Biomes, Muted Terrain, Underground and Muted
  Underground in the Paintbrush's strip.
- `06-new-path-style.png`: the New path style window.
- `07-fields-tooltip-right-edge.png`: the Fields tooltip with the window at the screen's
  right edge.
- `08-shortcuts-layout-switch.png`: Edit > Shortcuts with the Orthodox / Southpaw switch.
- `09-icons-100.png` and `10-icons-200.png`: the same corner of the window at 100% and
  at 200% (drawn again as on a 200% monitor).
