# Hexplore: Stage 11 hand-off

Stage 11 builds sections 1 to 11 of `claude/stage-11-future-list.md`, as the Stage 11
brief turned them into 17 steps: "ocean" becomes water and warm and cold ocean go, the
Default move cost box is parked and upper ledge leaves the Underground palettes, route
joints that look right, the routes and portals of other Levels on the one you work on,
Routes and Portals in the hover window, fields on other hexes, cropping image layers,
drop shadows with an Elevation Shading window, pattern icons that come with the terrain
and underground tags, and Erase's "Make inherited icons permanent?". Every choice the
brief didn't settle is an `S11-n` item in `DECISIONS_TO_REVIEW.md`; earlier items Stage
11 changed are marked **Stage 11:** there.

## Where everything is

In the project:
- `claude/stage-11-handoff.md`: this document.
- `claude/decisions-to-review.md`: every decision, Stage 11's at the end (S11-1 to S11-83).
- `claude/stage-11-progress.md`: the step-by-step log (marked "Stage 11 complete").
- `claude/hexmap-stage11/`: the full Stage 11 bundle (`part-01.txt` to `part-05.txt`),
  with `how-to-unpack.md` and `hexmap-stage11-manifest.txt`.
- `claude/swatch-patterns/overworld.json` and `underground.json`: the pattern designs;
  the app carries copies in `hexmap/pattern_data/`.
- `claude/stage-11-prompt.md` and `claude/stage-11-future-list.md`: the brief and your list.

In the zip `hexmap-stage11.zip`: the whole app with `Click here to start.exe`, this
document, `README.md`, `DECISIONS_TO_REVIEW.md`, your `user_data/` (from your Stage 10
folder) and the screenshots in `ai-docs/screenshots/stage-11/`. GitHub: the push to
`jpaulo2004/Hexplore` was not done from this chat (it could not attach the
repository); the director chat pushes it.

## What each step built

- **11.00 Two Stage 10 tests follow your settings.** The Stage 10 code came from your
  folder on p3. Two Stage 10 tests expected Stage 10's one-time updates not to have run
  on your settings, but you have run Stage 10 since; they now check that a recorded
  update doesn't run again.
- **11.01 "Ocean" becomes "water"; warm and cold ocean go.** The starter tags are
  biome > water > deep water and shallow water (the ids stay `t_ocean`, `t_deep_ocean`,
  `t_shallow_ocean`). Your library was updated once (renames only of tags still named as
  started; a clash is skipped and logged; warm and cold ocean deleted with their
  children; backup `tag_library.before-stage11.json`). Maps lose the two when opened and
  count as changed. Rules testing them say "(missing tag: warm ocean)" and the rules
  window lists them. A unit test scans every visible string for "ocean".
- **11.02 The Default move cost box is hidden; upper ledge goes.** The box left the
  Overlays section (each map keeps its value; By movement uses it). Upper ledge left
  Underground and Muted Underground; its hexes and its tag stay.
- **11.03 Route joints.** Routes of the same kind meeting at a point are drawn as one
  line through the joint (the width and color blend over about half a hex edge), a
  route ending on the middle of another bends into it like a confluence and runs under
  it, at a fork the two going on most nearly straight are one line, and round ends show
  only at free ends. Drawing only; worked out when routes change, not on each redraw.
- **11.04 Routes and portals from other Levels: drawing.** Every other Level's routes
  and portal markers show on the working Level, faded as their colors are (its eye's %,
  or Air's 28% where seen through Air; the stronger counts), over the working Level's
  hexes and under its own routes, markers and icons. Display only.
- **11.05 The switches, Showcase and export.** "Routes from other Levels" and "Portals
  from other Levels" under the Level list and in the View menu (ticked to start,
  remembered); Showcase follows them; the Export dialog has both.
- **11.06 The hover window's Routes and Portals folds.** The order is the name, the
  notes, then Coordinates, **Routes**, **Portals**, Tags & Fields, Icons. Routes lists
  the working Level's routes crossing the hex, along its sides, then ending at one of
  its corners, each as a short sample of its style and its name.
- **11.07 View > Routes in the Hover Window.** Crossing, Bordering, Endpoints (all on to
  start, remembered); Showcase's card follows them.
- **11.08 Fields on other hexes: the model.** A map-wide field rule (All: every painted
  hex; Some: every hex with one of the chosen tags; This Level or Each Level), kept with
  the map, so hexes that qualify later get the field; a live count; one undo step.
- **11.09 The New hex field window.** Name, Type, "Apply to other hexes?" with No, All,
  Some, the count in the line, This Level / Each Level, and the tag checklist for Some.
  Hex details' Edit... on such a field opens it again.
- **11.10 Cropping image layers: the model and drawing.** A crop of four shares in the
  picture's own frame; only the part left is drawn and cached; exports draw it; one undo
  step each; older builds keep the crop as an unknown key.
- **11.11 Crop mode.** Crop and Reset crop beside Lock; Crop or a double-click on the
  picture starts crop mode (the whole picture, the part cut away dimmed, black bars on
  corners and sides); Enter, Crop again or a click outside keeps it, Esc goes back.
- **11.12 Drop shadows.** Elevation Shading draws a dark band (45% toward black) along
  each side where the neighbor stands higher and lies toward the light; forests and
  other Obstructed View? hexes stand half a level higher; widths grow with the drop or
  stay the same; corners join; on by default (once for your settings too), remembered;
  Stage 7's lighter-when-higher look is gone.
- **11.13 The Elevation Shading window.** View > Elevation Shading... with Show elevation
  shading, the light's name, the light picker (twelve sides and corners and All sides
  from above; click, drag the sun, or A and D), Shadow width, Obstructed View shading?
  with Same as elevation or Unique (its own light and width), and a live preview.
- **11.14 Pattern icons.** A new kind of icon holding a pattern's marks, filling and cut
  to its hex, colored from the paint under it (darker or lighter, or a color of your
  own); the Terrain Patterns and Underground Patterns icon palettes; drawn once per look
  and reused, as one picture per hex with Pillow, as canvas lines without.
- **11.15 Patterns come with the tags.** Every terrain and underground swatch's tag has
  its pattern as its icon (your library once: tags without an icon of yours). A hex
  shows its tags' pattern at the bottom, then its swatch's icons, its other tag icon and
  its own icons.
- **11.16 Inherited icons: "Make inherited icons permanent?"** A box at the end of
  Erase's options row (ticked to start, remembered). Unticked, Erase's icon keys also
  take the icons a hex gets from its tags and swatch, on that hex only, kept off with
  the map until the hex is painted with a swatch again or the tag is put on again. Hex
  details and the icon editor list them and take one off or bring it back.
- **11.17 The launcher.** Rebuilt naming Stage 11 and tested under Wine; a saved map
  says "Hexplore (stage 11)"; the restart test. The performance check found the docked
  hover window making its route rows again on every hover; they are now reused (S11-83).

## Test results

| | Stage 10 | Stage 11 |
|---|---|---|
| With Pillow (Python 3.9 and 3.12) | 554 passed | **657 passed** |
| Without Pillow (Python 3.9 and 3.12) | 553 run, 17 skipped | **656 run, 21 skipped** |

The 21 skipped need Pillow, or `pefile` to read the built launcher (four are new in
Stage 11: export with other Levels' routes, a cropped picture's pixels, pattern
pictures, and the Stage 11 launcher check). GUI tests run under Xvfb on Linux. New
tests: `tests/test_stage11.py` (a class per step, 16 classes: the 11.09 window is
tested in the GUI file) and `tests/test_gui_stage11.py` (one GUI test per step, then
`test_11_99`, a restart that checks what Stage 11 remembers).

## Performance

`dev-tools/perf11.py` (perf10 plus the rows below, S11-81), run against Stage 10 on the
same machine: Linux, Xvfb, Python 3.12, a 1366 x 768 window, DejaVu Sans, the default
theme, the biome tags on a 50 x 50 or 100 x 100 map. "Fitted" is the whole map in the
window, "zoomed" is hex size 42. Milliseconds, medians (hover: medians of 200 pointer
moves); where a row ran more than once, the range. This machine's run-to-run noise is
about 1 ms on the pan steps (the same build gave 2.4 to 4.5 ms in four runs).

Three columns: **Stage 10**; **Stage 11** as you see it (drop shadows on, and the biome
tags bring their patterns, which show zoomed in); **Stage 11, bare** (`--bare`: the tags'
patterns taken off and shading off unless the row sets it), which draws what Stage 10
draws, to compare like with like.

| 2,500 hexes | Stage 10 | Stage 11 | Stage 11, bare |
|---|---|---|---|
| Pan step, fitted / zoomed | 2.4 to 3.3 / 1.3 to 2.0 | 3.0 to 4.3 / 2.1 to 2.7 | 2.4 to 4.5 / 1.4 to 1.9 |
| Paint one hex, fitted / zoomed | 0.2 to 0.5 / 0.1 | 0.4 to 0.5 / 0.3 to 0.5 | 0.2 to 0.4 / 0.2 to 0.4 |
| Shading off: pan step, fitted / zoomed | 3.2 / 1.4 | 2.8 / 2.4 | |
| Shading off: paint one hex | 0.3 / 0.1 | 0.3 / 0.3 | |
| Shading on (Stage 10: lighter colors): pan step | 2.7 / 1.8 | 3.0 / 2.2 | 3.1 / 2.0 |
| Shading on: paint one hex | 0.3 / 0.1 | 0.4 / 0.6 | 0.4 / 0.3 |
| 300 routes on the Surface, seen from the Sky through Air: pan step | 3.2 / 1.1 (none drawn) | 6.1 / 3.4 | 7.2 / 2.6 |
| The same: hover, Select | 3.2 / 1.3 | 4.6 / 2.6 | 4.6 / 2.3 |
| Hover over 300 routes (Routes fold open), Select | 4.6 to 4.7 / 2.1 to 2.2 | 6.6 / 2.8 | 5.1 / 2.7 |
| The same, Route Tool | 4.7 to 5.2 / 2.7 to 3.1 | 6.3 / 3.5 | 6.6 / 3.1 |
| The same, Erase holding Alt | 4.6 to 4.7 / 2.1 to 2.5 | 5.9 / 3.4 | 5.9 / 2.6 |
| A cropped image layer (Stage 10: the whole picture): pan step | 4.6 to 6.7 / 4.7 to 5.6 | 5.0 to 6.4 / 6.0 | 5.1 to 6.0 / 5.5 to 7.4 |
| 300 routes with ~345 joints: redraw | 75 to 82 / 14 to 27 | 82 / 29 | 89 / 16 |
| The same: pan step | 3.9 to 4.3 / 2.0 to 3.1 | 4.4 / 3.3 | 3.9 / 2.3 |
| The same: drawing one more route | 94 to 104 / 33 | 84 / 51 | 108 / 43 |
| The same: a style change (every route drawn again) | 38 / 10 | 95 / 77 | 82 / 77 |
| Every hex patterned: pan step / paint one hex, zoomed | (plain: 1.3 to 2.0 / 0.1) | 2.9 / 0.6 | |

| 10,000 hexes | Stage 10 | Stage 11 | Stage 11, bare |
|---|---|---|---|
| Pan step, fitted / zoomed | 8.6 / 1.3 | 8.4 / 1.7 | 9.1 / 1.6 |
| Paint one hex, fitted / zoomed | 0.2 / 0.2 | 0.2 / 0.3 | 0.1 / 0.2 |
| Shading off: pan step | 8.0 / 1.4 | 9.5 / 1.9 | |
| Shading on (Stage 10: lighter colors): pan step | 9.2 / 1.6 | 9.7 / 1.6 | 9.2 / 2.0 |
| Shading on: paint one hex | 0.1 / 0.1 | 0.2 / 0.6 | 0.2 / 0.3 |
| 300 routes on the Surface, seen from the Sky through Air: pan step | 9.7 / 1.9 (none drawn) | 10.6 / 1.6 | 10.6 / 1.4 |
| The same: hover, Select | 8.9 / 1.3 | 9.4 / 1.6 | 8.1 / 1.6 |
| Hover over 300 routes (Routes fold open), Select | 9.4 / 1.6 | 9.5 / 1.9 | 9.5 / 2.2 |
| The same, Route Tool | 8.8 / 1.6 | 10.3 / 2.3 | 9.4 / 1.8 |
| The same, Erase holding Alt | 7.6 / 1.2 | 10.0 / 2.1 | 7.9 / 1.5 |
| A cropped image layer (Stage 10: the whole picture): pan step | 13.1 / 7.9 | 11.0 / 6.7 | 13.0 / 6.2 |
| 300 routes: redraw | 152 to 188 / 14 to 21 | 205 / 27 | 204 / 16 |
| The same: pan step | 9.6 to 12.8 / 1.5 to 2.1 | 12.6 / 1.9 | 10.6 / 1.6 |
| The same: drawing one more route | 69 to 77 / 28 to 34 | 110 / 41 | 88 / 51 |
| The same: a style change | 37 to 43 / 6 | 88 / 48 | 90 / 47 |
| Every hex patterned: pan step / paint one hex, zoomed | (plain: 1.3 / 0.2) | 2.4 / 0.5 | |

What this says:
- Every pan step, paint and hover stays inside the targets (16 ms at 2,500 hexes, 33 ms
  at 10,000): the slowest pan step is 13 ms (10,000 hexes fitted, with an image layer, as
  in Stage 10), the slowest hover 10.3 ms.
- Drawing what Stage 10 draws (bare), Stage 11 pans and paints as Stage 10 does within
  the noise.
- As you see it, the new drawing costs a little: zoomed in, a pan step is about 0.5 to 1
  ms slower with the drop shadows and the tags' patterns on screen, and painting a hex
  0.2 to 0.5 ms (its bands, its six neighbors' and its pattern are drawn again). Fitted,
  patterns don't show (hexes under 11 pixels), so only the shadows count.
- Hovering over routes is about 0.5 to 2.5 ms slower, bare or not: the hover window
  now lists the routes under the pointer (11.06), and the Route Tool and Erase light the
  route as before. The check found the docked window making its route rows again on
  every hover, also while hidden; they are now reused (S11-83), which took about a
  third of a millisecond off each such hover.
- The routes of another Level (300 on the Surface under an all-Air Sky) cost about 3 ms
  per pan step fitted at 2,500 hexes and 1 ms at 10,000: Stage 10 drew none of them.
- A cropped image layer pans as Stage 10's whole picture did, within the noise.
- Route edits are slower: drawing one route takes up to about 40 ms more, and a style
  change (every route of the style drawn again) 80 to 95 ms against Stage 10's 6 to 43,
  as the joints are found again and every changed unit drawn again (S11-17). These are
  single edits, not steps of a drag.
- The first tag change after opening a 10,000-hex map works every height out for the
  shadows: the slowest tag change was 185 to 255 ms (Stage 10: about 80); later ones take
  0.2 ms.

## Try it: a checklist

1. **Double-click `Click here to start.exe`.** If Windows says it "protected your PC",
   choose More info, then Run anyway. The first start updates your tag library once:
   in the Tags section, biome now has **water** with deep water and shallow water, and
   no warm or cold ocean.
2. Open a map of yours that used warm ocean: the title shows `*` (it changed), and
   those hexes have no water tag left. Save to keep it.
3. Paint a few hexes with **Terrain & Biomes**: each shows its pattern (peaks on
   mountain, trees on forest, waves on the waters). Switch to **Muted Terrain**: the same
   patterns, colored from its own paint. Try **Underground** (no upper ledge any more).
4. Zoom out until hexes are tiny: the patterns go, and come back when you zoom in.
5. Mountains and hills cast **drop shadows** (on to start). Open **View > Elevation
   Shading...**: drag the sun round the hexagon, click its middle (All sides), click the
   picker and press `A` and `D`; try **Same everywhere**; tick **Unique** under
   Obstructed View shading? and give forests their own light. The preview follows.
6. Pick **Routes** (`W`): draw a river, then a stream starting at its end; draw a stream
   that ends on the middle of the river; make three streams meet at one corner. Look
   close: no blobs or kinks.
7. In Layers, **Add above** a Level "Sky" and paint it with **Air**: the Surface's routes
   and portal markers show faded on the Sky. Untick **Routes from other Levels** and
   **Portals from other Levels** under the Level list (also in the View menu).
8. Hover over a hex where routes cross, run along a side and end at a corner, with a
   portal: the hover window's **Routes** and **Portals** folds. Try **View > Routes in
   the Hover Window**. Dock the hover window: the same.
9. Select a painted hex, open Hex details, **+ Field for this hex**: name it "Explored",
   pick **All**, then **Some** and tick forest: the line counts the hexes. OK. Paint
   another forest hex: it has the field too. Press its x: Every hex or Only this hex.
10. **Add image...** in Layers, then **Crop** beside Lock: drag the black bars and the
    frame, press Enter. **Reset crop**. Double-click the picture to crop again. Tick
    **Lock**: Crop greys out.
11. Pick **Icons** (`3`), choose **Terrain Patterns** in its dropdown and stamp a
    pattern on a hex. Open the icon editor on it: Color offers Worked out (darker),
    Worked out (lighter) and Your own color.
12. Pick **Erase** (`Q`). Shift+click a mountain hex: its peaks stay (they come from its
    tag). Untick **Make inherited icons permanent?** at the end of the row and Shift+click
    again: the peaks go, on that hex only. In Hex details' Icons, "mountain (from tag
    mountain, taken off)": **Bring back**. Paint the hex with mountain again: back too.
13. The Overlays section has no Default move cost box any more.
14. **File > Export Image...**: the Show list has Routes from other Levels and Portals
    from other Levels.
15. Quit and start again: the two Layers boxes, the hover window's route switches,
    Elevation Shading and its window's choices, and the Erase box come back.

## Shortcuts

No default key was added or changed in Stage 11. The new View switches (Routes from
Other Levels, Portals from Other Levels, and the three Routes in the Hover Window
switches) have commands with no key to start with; Edit > Shortcuts can give them one.
Two places have keys of their own, which work only there: **crop mode** (Enter keeps
the crop, Esc goes back) and the **light picker** while it has the focus (A and D,
Southpaw K and ;). Change any key in Edit > Shortcuts...; the layout is chosen at its
top.

| Command | Orthodox | Southpaw |
|---|---|---|
| Select tool | `1` | `0` |
| Swatch Tool | `2` | `9` |
| Icon Tool | `3` | `8` |
| Move tool | `4` | `7` |
| Erase tool | `Q` | `P` |
| Route Tool | `W` | `O` |
| Portal Tool | `E` | `I` |
| (free) | `R` | `U` |
| Fit grid to window | `F` | `J` |
| Coordinate labels | `C` | `,` |
| Hex borders | `V` | `M` |
| Pan left / right / up / down | `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` | `Alt+K` / `Alt+;` / `Alt+O` / `Alt+L` |
| Level down / up | `Z` / `X` | `/` / `.` |
| Show other Levels | `G` | `H` |
| Back up one Scale | `B` | `N` |
| Paint / Annotate / Showcase mode | `F1` / `F2` / `F3` | `F12` / `F11` / `F10` |
| Next / previous mode | `Tab` / `Shift+Tab` | `\` / `Shift+\` |
| Find hexes | `Ctrl+F` | `Ctrl+F` |
| Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` | the same |
| Export image | `Ctrl+E` | the same |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y` | the same |
| Clear selection (leave Showcase) | `Esc` | `Esc` |
| Crop mode: keep the crop / go back (only in crop mode) | `Enter` / `Esc` | the same |
| Light picker: counterclockwise / clockwise (only with the picker focused) | `A` / `D` | `K` / `;` |
| Zoom in, Zoom out, Hover window, Auto-expand canvas, Routes from other Levels, Portals from other Levels, Crossing / Bordering / Endpoint routes in the hover window, Next smaller Scale, New map, Open map, Placeholder names, Auto-tag rules, Palettes, Icon palettes, Route palettes, Shortcuts | none | none |

`Shift`+letter runs the letter's command (`Shift+W` picks the Route Tool). On macOS `Ctrl`
is `Cmd` and `Alt` is `Option`. View > Elevation Shading (the tick) and Elevation
Shading... have no shortcut command, as before.

**Mouse, tool by tool**

| Tool | Gesture | Does |
|---|---|---|
| Any | Right or middle drag; wheel; `Alt`+click | Pan; zoom; see a hex at the next smaller Scale (not with Erase) |
| Any with a strip | `Shift`+wheel | Step through the strip (Swatch, Icon, Route Tools) |
| Select | Click / drag / double-click | Select / pan / open the hex's window |
| Select | `Ctrl`+click / `Ctrl`+drag | Add or remove one hex / add every hex passed over |
| Select | `Shift`+drag / `Ctrl+Shift`+drag | Box select / box add |
| Swatch Tool | Click or drag / `Shift`+click | Paint / fill from the hex |
| Icon Tool | Click or drag / `Shift`+click / drag from the strip | Stamp / remove an icon / place freely |
| Move | Drag; hold nothing / `Shift` / `Ctrl` on letting go | Move / swap / duplicate |
| Route Tool | Drag; start near a route's end; end on another's end | Draw / extend / join (`Esc` cancels) |
| Route Tool | Right-click a route | Its name, Rename..., Change style |
| Portal Tool | Click a hex, then another (`Z`/`X` between) | Make a portal (Two-way or One-way) |
| Hover window | Click a fold's row; click a portal line | Fold or unfold it; go through the portal |
| Picked image layer | Drag inside / a corner / the knob | Move / resize / turn (`Shift`: proportions, 15 degree steps) |
| Picked image layer | Double-click its picture (or **Crop**) | Crop mode (not on a locked image: the status bar says why) |
| Crop mode | Drag a corner bar / a side / inside the frame | Move two sides / one side / slide the frame over the picture |
| Crop mode | `Enter`, **Crop** again, a click outside the picture / `Esc` | Keep the crop / go back to the crop it began with |
| Light picker | Click a side, a corner or the middle; drag the sun | Pick where the light comes from (jumping spot to spot) |

**Erase**

| Held | Erases | Lit chips | Outline |
|---|---|---|---|
| nothing (`Ctrl` alone is ignored) | paint, with the tags its color brings | Paint | red |
| `Shift` (`Shift+Ctrl` the same) | the hex's own icons, with their tags | Icons | orange |
| `Alt` (`Shift+Alt` the same) | routes: click a whole route, drag for the sections crossed; hexes stay | Routes | none: the route lights up |
| `Ctrl+Alt` | paint and icons, with the tags they bring | Paint, Icons | bright red |
| `Ctrl+Shift+Alt` | everything on the hex, hand tags included, and every whole route touching it | all five | white |

With **Make inherited icons permanent?** unticked, the three icon rows (`Shift`,
`Ctrl+Alt`, `Ctrl+Shift+Alt`) also take off the icons the hex still gets from its
tags, its swatch and its routes' tags, on that hex only; the lit Icons chip's tooltip
says so.

## Conflicts with earlier decisions

Each earlier item Stage 11 changed is marked **Stage 11:** in `DECISIONS_TO_REVIEW.md`. By id:
- **Water:** S7-10 (the starter ocean tags), S5-37 (the example rules' wording).
- **The move cost box and upper ledge:** S5-43, S9-34.
- **Routes:** S9-41 and S10-25 (how routes are drawn where they meet).
- **Other Levels:** S7-61 and S7-69 (other Levels showed only their colors), S7-108 (the
  Export dialog's Show list).
- **The hover window:** S10-45 and S1-24 (the order), S10-46 (`hover_folds` keys), S7-71
  (the incoming portal's line is in the Portals fold).
- **Image layers:** S8-70 (a double-click on the picked picture starts crop mode, not the
  hex's window), S8-71 and S8-72 (the place, handles and number boxes act on the part a
  crop leaves).
- **Shading:** S7-102 (drop shadows replace lighter-when-higher; on by default and
  remembered; the Elevation Shading... window), S7-108 (export draws the drop shadows).
- **Icons:** S2-2 (a hex shows one tag icon: now its tags' pattern and one other tag
  icon), S7-24 (a swatch's icons sit over the tag pattern and can be taken off one
  hex), S7-26 (Hex details' and the editor's lists: Delete works on inherited icons),
  S7-108 (export draws pattern icons), S8-31 (two more built-in icon palettes), S9-35
  (the starter underground tags have icons), S10-41 and S10-44 (Erase's icon keys and
  its legend's box).
- **The launcher and files:** S10-72 (the "app" key), S10-73 (the launcher names Stage 11).
- Within Stage 11: S11-71 (by 11.16: the lists say "taken off").

## Tests changed

Tests of older behavior this stage changes, by step:
- **11.00:** test_stage10 Step1011ScalesTest, Step1014BuiltinThemesTest (they follow your
  settings).
- **11.01:** helpers.CLASSIC_LOOKS; test_fields; test_gui_stage5 (2 and 4);
  test_gui_stage7 (7.04 status, 7.14 rule text, 7.23 TagDialog); test_movement;
  test_naming; test_rules; test_search; test_storage; test_tags; test_visuals;
  test_stage7 (AdvancedTagsTest, LibraryUpdateTest, ColorTagsTest, RuleTextTest,
  TestHexNameTest, ElevationTest); test_stage9 (Step909, Step910 library updates). Where
  warm or cold ocean stood in for a tag, deep water or shallow water took its place, or
  a plain child "lagoon" or "bay" of water where a tag without values was needed.
- **11.02:** test_gui_stage5 test_5 (sets the map's default through the model);
  test_stage9 Step911UndergroundTest (14 swatches; the tag kept); test_gui_stage9 9.11.
- **11.05:** test_gui_stage7 7.24 (its stand-in Export dialog answers the two boxes).
- **11.06:** test_stage10 Step1010HoverTest (five folds); test_gui_stage10 10.10;
  test_gui_stage7 7.18 (the incoming portal line read from the Portals fold).
- **11.12:** test_stage7 ElevationTest (test_smaller_scales_take_the_elevation,
  test_export_shades_as_shown: bands, not lighter colors); test_gui_stage7 7.23 (shading
  draws shadow items).
- **11.14:** test_stage8 IconPalettesTest.test_built_in_icon_palettes (the first five).
- **11.15:** test_tags TagTreeTest.test_starter_library (the patterns); test_stage7
  LibraryUpdateTest (four tests) and EraseTest.test_shift_icons_and_ctrl_tags (the swamp
  pattern under the color's icon); test_stage9 Step909OverworldTest.test_the_library_update
  and Step910TerrainValuesTest.test_the_library_update_gives_the_values; test_gui_stage10
  10.10 (the Icons line lists cavern's pattern).
- **11.17:** test_stage10 Step1016LauncherTest (names no stage); test_gui_stage10 10.16
  (the saved map names the current stage).

## For the icon redesign

- **Interface icons:** no id was added or removed in Stage 11 (`assets/ui-icons` is as
  Stage 10 left it). The Elevation Shading window's sun, picker and preview, the crop
  bars and the route samples in the hover window are drawn on canvases in the theme's
  colors, not icons.
- **Map icons (not interface icons):** the pattern icons. The two built-in icon palettes
  `ipal_terrain_patterns` (21 icons, ids `p_pattern_<swatch>`, such as
  `p_pattern_mountain`, `p_pattern_deep-water`) and `ipal_underground_patterns` (13,
  ids `p_underground_pattern_<swatch>`); the tags' copies have ids `ti_<palette icon
  id>`. Their marks come from `hexmap/pattern_data/*.json` (copies of the project's
  `claude/swatch-patterns/`): change a design there and every pattern icon follows.

## Known issues

- **The launcher is tested under Wine 9.0, not on Windows**: found on PATH with a dropped
  map, found in the registry, Python's error and the no-Python boxes (screenshots 29, 30).
- **Everything was tested on Linux** (Xvfb, no window manager), with DejaVu Sans, and
  speed was measured there only.
- **Erase's options row at about 1,200 pixels** cuts its last chip ("& everything
  else") and its key list; the new box is packed first so it always shows whole. At
  1,600 pixels everything fits (screenshot 27). The chips' tooltips and Help > Controls
  give the keys.
- **Patterns over image layers:** icons draw over image layers (S8-65), so a picture
  placed above a Level is covered by that Level's patterns where they show. Lower the
  picture under the Level, untick the tags' Advanced switch, or erase the patterns
  (the box unticked) where that matters.
- **Pattern edges over shadows:** Tk draws pictures with partly see-through pixels about
  6 times slower, so each pattern picture is drawn in or out pixel by pixel, its edge
  pixels mixed with the hex's color; over a drop shadow a mark's edge pixels keep the
  unshaded color (S11-65). It shows only very close up.
- **Other Levels' routes** are mixed with the colors under them on each redraw and stack
  change, not while painting: a faded route over a hex just painted keeps its old mix
  until the next pan or zoom (S11-19).
- **The first tag change after opening a big map** works every height out for the
  shadows (about 240 ms at 10,000 hexes); later ones are quick (S11-54).
- **Drawing one more route** takes longer than in Stage 10 (the joints are found again
  and the changed units drawn again, S11-17); see the performance table.
- **Hovering over routes** is 0.5 to 2.5 ms slower than in Stage 10, as the hover window
  lists them; still far inside the targets.
- **Stage 10 and older builds** draw nothing for a pattern icon (they keep it), draw a
  cropped image whole, and show no field for a field rule (they keep it); see S11-38,
  S11-44, S11-63.
- **The README names "ocean"** only where it says what was renamed (S11-80).
- Stage 10's known issues not touched here still apply: windows of their own keep their
  colors until opened again after a theme switch; menus take the theme's colors only on
  Linux; the "▸" mark is a font glyph; without Pillow, text icons show an empty square
  in the icon menus; the Route Tool's strip shows about two styles at 1,280 pixels;
  Alt+drag on Linux and AltGr on Windows; and Stage 7's to 9's parked issues listed in
  `ai-docs/handoffs/stage-10-handoff.md`.

## For the next stage

- **Route joints** (`hexmap/route_joints.py`, no tkinter): `topology(paths, style_of,
  pointy)` finds the joints of one Level and Scale (points compared exactly: corners or
  hex centers), `geometry(topo, paths, style_of, size, pointy, cache)` gives each unit's
  `Stroke`s (points, width, color, dash, round ends, or a `band` polygon for blends).
  `Document.route_topology(pointy, sheet)` keeps each layer's topology, keyed on a
  revision count bumped wherever the route index is reset (`_forget_path_index`) and on
  the looks of the styles used. The Renderer keeps strokes per zoom and reuses unchanged
  units; the map, Showcase, exports and the lit outline all draw these strokes.
- **Other Levels' routes and markers**: `Renderer.other_strengths` (a Level's eye %, or
  Air's 0.28 where the working Level's air looks down onto it, `_air_reach`, kept hex by
  hex), `Renderer.other_layers()` (the Levels drawn and their strengths, also used by
  export), the overlay layer "others" (between "images" and "route-lit"), `draw_others`.
  Fading mixes each unit's colors toward the average color under it (`_under_cache`).
  The switches are `app.other_routes_var` and `other_portals_var` (settings
  `other_routes`, `other_portals`); hit tests use the working sheet only.
- **The hover window's routes**: `Document.hex_routes(h)` gives (crossing, bordering,
  endpoints) on the sheet on screen (an index of Between routes' ends per layer,
  `_end_index`); `app.route_lines(h)` and `app.portal_lines(h)` build the lines for the
  hover window and the Showcase card; `hover.ROUTE_KINDS` and `app.hover_route_vars`
  (settings `hover_crossing`, `hover_bordering`, `hover_endpoints`). The floating card's
  route and portal lines are canvas items made once and reused: keep using `_set`, `_at`
  and `_show`.
- **Field rules**: `model.FieldRule` (the field, reach "all" or "some", the tags, the
  Level or None) in `doc.field_rules`, saved as "field_rules"; `Document.cell_fields`
  asks `rule_reaches`, so nothing is stored per hex but the cells' `rule_fields` (the
  hexes it was made for) and `no_fields` (left out). `doc.field_reach(origins).count(...)`
  counts live; `doc.set_field_rule` changes one; `doc.tag_field_rules(tid)` feeds the tag
  editor. The window is `ui/dialogs.HexFieldDialog`.
- **Crops**: `ImageLayer.crop` (left, top, right, bottom shares, `images.NO_CROP`,
  `clean_crop`); the app's place is the part left (`set_crop`, `full_place`,
  `full_corners`); the file keeps the whole picture's place plus "crop".
  `ImageTiles.mips_of(asset, crop)` keeps only the cropped pixels; crop mode is
  `ImageHandles.start_crop` / `finish_crop` with `image_handles.crop_drag`;
  `Document.set_image_crop` is the undo step.
- **Shadows** (`hexmap/shadows.py`, no tkinter): `ShadowSettings(light, width, trees,
  tree_light, tree_width)`, `height(...)`, `bands(h, height_of, pointy, settings)`,
  `light_name`, `step_light`. The Renderer keeps heights per sheet and settings
  (`_heights`) and bands per hex, in the overlay layer "shadows" (first of the
  overlays); painting redraws a hex's and its six neighbors' bands. `app.shadow_settings()`
  and `app.apply_shadow_settings()`; the window is `ui/shading_panel.ShadingWindow` with
  `LightPicker`; export draws them in `export._draw_shadows`.
- **Pattern icons**: `icons.PATTERN` with `Icon.pattern` and `Icon.side` (saved as an
  empty text icon plus "pattern" and "side", so older builds keep it);
  `hexmap/patterns.py` reads `pattern_data/` once (`PATTERNS`), works colors out
  (`mark_color`, `swatch_color`) and places marks (`placed`, `clipped`);
  `pattern_render.picture` and `paste` draw them with Pillow; `pattern_draw.draw_pattern`
  puts one on a canvas, cached per Tk root (`reset()` after Pillow is installed).
  `render.pattern_color` is the color under icons; `Renderer._pattern_clip` cuts them.
- **Icons from tags**: `icon_palettes.PATTERN_TAGS` and `pattern_tag_icon`;
  `Document.icon_source(tid, pattern)`, `tag_pattern_info`, `tag_icon_info` and
  `shown_icons` (bottom first: tag pattern, color icons, tag icon, own icons).
- **Inherited icons**: `Document.inherited_icons(h)` gives (icon, source, tag) of the
  icons a hex gets from its tags and swatch; `Cell.hidden_icons` keeps those taken off
  (`hide_inherited_icon`, `icon_hidden`, `_bring_back_icons`, called by `set_paint` and
  `flood_fill` with a swatch and by `assign_tag`); Erase adds `ERASE_INHERITED` through
  `map_view.erase_mode` when `app.keep_inherited_var` (setting `keep_inherited_icons`) is
  unticked.
- **One-time updates** run at start and are recorded in the settings:
  `library_updates` ("stage11-water", "stage11-patterns", with the backup
  `tag_library.before-stage11.json`) and `view_updates` ("stage11-shading-on").
- **Your user_data** in the zip is the one from your Stage 10 folder, untouched. Stage
  11's one-time updates run on it the first time Hexplore starts.
- **The pattern designs** in `hexmap/pattern_data/` are copies of the project's
  `claude/swatch-patterns/*.json`; the bundle carries them too.

## Screenshots

`ai-docs/screenshots/stage-11/` (Xvfb, DejaVu Sans, demo maps, the default theme):
- `01-joint-river-becomes-stream.png`, `02-joint-stream-joins-river.png`,
  `03-joint-fork.png`: route joints close up.
- `04-sky-shows-surface-routes-and-portals.png`: the Sky (Air over the Surface) showing
  the Surface's routes and portal markers, with the Layers section's two boxes.
- `05-hover-routes-portals-floating.png` and `06-hover-routes-portals-docked.png`: the
  hover window over a hex with crossing, bordering and corner routes and portals.
- `07-view-routes-in-the-hover-window.png`: View > Routes in the Hover Window.
- `08-new-hex-field-no.png`, `09-new-hex-field-all.png`, `10-new-hex-field-some.png`:
  the New hex field window with No, All, and Some with ticks.
- `11-image-crop-mode.png`, `12-image-cropped.png`, `13-image-crop-reset.png`: an image
  layer in crop mode, cropped, and reset.
- `14-shadows-from-top.png`, `15-shadows-from-the-right.png`,
  `16-shadows-from-all-sides.png`, `17-shadows-same-width.png`: drop shadows (14 to 16
  grow with the drop).
- `18-elevation-shading-same-as-elevation.png` and `19-elevation-shading-unique.png`:
  the Elevation Shading window.
- `20-patterns-terrain-fitted.png`, `21-patterns-terrain-close-up.png`,
  `22-patterns-muted-fitted.png`, `23-patterns-muted-close-up.png`: every terrain
  swatch (top rows) and underground swatch (bottom rows) with its pattern, on Terrain &
  Biomes with Underground and on Muted Terrain with Muted Underground.
- `24-icon-palette-terrain-patterns.png` and `25-icon-palette-underground-patterns.png`:
  the Icon Tool's strip with each pattern palette.
- `26-pattern-icon-in-the-icon-editor.png`: a pattern icon in the icon editor.
- `27-erase-make-inherited-icons-permanent.png`: Erase's options row with the box
  (unticked, Shift held), at 1,600 pixels.
- `28-mountain-with-its-peaks-erased.png`: the middle mountain hex with its peaks erased.
- `29-launcher-wine-python-error.png` and `30-launcher-wine-no-python.png`: the
  launcher's two message boxes under Wine.
