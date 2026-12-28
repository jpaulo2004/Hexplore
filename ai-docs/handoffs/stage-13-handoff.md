# Hexplore: Stage 13 hand-off

Stage 13 builds the second part of **the new screen**: **every tool**. The Icon Tool,
Move, Erase, the Route Tool (with the route under the pointer lighting up) and the
Portal Tool (with its marker window) work as in the screen you know, each request run
by the engine as one undo step. **Your 37 landmark icons** are in three new built-in
icon palettes, in both screens. Resting the pointer on an item in a tool's strip opens
a **preview card**, your design, in place of its tooltip. **Holding Space freezes every
hover effect**, so the pointer can reach the hover window's and the cards' folds. And
drop shadow ends now follow your picture. The screen you know is still the default:
`Click here to start.exe` opens it, `Click here to start (new screen).exe` the new one.

## Where everything is

- **GitHub:** `jpaulo2004/Hexplore`, branch `main`, the commit "Hexplore Stage 13" (its
  hash is in the project's copy of this hand-off) on top of the ten step commits
  (13.00 to 13.09), each on `main` as it was finished. The
  work branch `stage-13-steps` is left on GitHub: this chat's connection can't delete
  branches, so delete it on GitHub's Branches page when you like (it holds nothing
  `main` doesn't).
- **In the project:** `claude/stage-13-handoff.md` (this document) and
  `claude/stage-13-progress.md` (the step-by-step log, marked "Stage 13 complete").
  The brief is `claude/stage-13-prompt.md`; your list is `claude/stage-12-future-list.md`.
- **In the zip `hexmap-stage13.zip`:** the whole app with both launchers next to
  `main.py`, this document, `README.md`, `user_data/` and the screenshots in
  `ai-docs/screenshots/stage-13/`.
- **Your `user_data/`:** the zip and the commit carry the repository's `user_data/`
  (Stage 10's). Copy your own over it when you unzip, as before. The first time either
  screen starts with your library, it adds the 37 landmark tags under a new "landmark"
  tag, once, with a backup (`tag_library.before-stage13.json`).
- **Working notes:** `ai-docs/planning/stage-13-dev-notes.md` (on GitHub and in the zip).

## What each step built

- **13.00 Drop shadow ends, as your picture.** Where a band stops at a corner and the
  hex across this hex's next side is neither higher nor carrying a band along the
  higher hex's side, the end now follows the miter, in line with the higher hex's side,
  so nothing sticks out past it; the V at a low corner and an end against a higher side
  still lie along the next side. Worked out in the engine (`shadows.bands` marks the
  ends, `band_shapes` draws them), so the map in both screens, Showcase, export and the
  Elevation Shading window's preview all get it. Screenshot 00 puts your picture, the
  new screen at the picture's size and the difference image side by side: only
  antialiasing differs, and the white hex outline at your picture's bottom right (the
  old screen's hover outline in your screenshot).
- **13.01 The Icon Tool** (`3`): the icon palette picker, the strip (scrolling,
  Shift+wheel), the icon in use at the row's end; click or drag to stamp (a drag is one
  undo step), Shift+click takes an icon off, dragging an icon from the strip onto the
  map places it freely. The hover outline is the accent color, the erase salmon with
  Shift held; the pointer a plus. The tools' words moved, unchanged, to
  `hexmap/tool_words.py`, which both screens read.
- **13.02 Landmark icons.** Your three files, copied as they are
  (`hexmap/landmark_data/`), in three read-only icon palettes after Terrain Patterns and
  Underground Patterns: **Where People Live** (12), **Wonders & Monuments** (13) and
  **Danger & Mystery** (12). They are pattern icons: drawn from their shapes at every
  size, every line 3.6 of 200 wide (never under a pixel), filled shapes even-odd so
  holes stay open, in their own ink `#1a1a1a` (Your own color in the icon editor), with
  nothing painted behind them; moved, sized, turned, mirrored, stacked, saved to icon
  palettes, linked to tags and erased like any icon. Each carries **landmark > its
  name**. The screen you know lists the three palettes and draws them too.
- **13.03 Move** (`4`): drag a hex or the selection it is part of; a ghost follows,
  snapped to the grid, outlined in the mode's color; the keys held on letting go choose:
  none moves, Shift swaps, Ctrl duplicates, and the row says so as they go down and up;
  `Esc` cancels. One undo step, done by the engine.
- **13.04 The Route Tool** (`W`): the route palette picker, the strip of route styles
  (the picked one framed), a divider and Between hexes / Through hexes; drag to draw,
  start near a route's end to extend it, end on another's end to join them, `Esc`
  cancels; right-click a route for its name, **Rename...** (a question box in the theme)
  and **Change style**. **The lit route:** the route under the pointer (within a quarter
  of a hex) lights up in white, drawn between the map's tiles, so a hover never draws the
  map again. The Route Tool's geometry moved, unchanged, to `hexmap/route_hits.py`.
- **13.05 Erase** (`Q`), by the keys held as today (the table below); Alt alone works
  on routes (the route under the pointer lights in the erase salmon; a click deletes it,
  a drag marks and cuts the sections crossed); Alt+click doesn't show the next smaller
  Scale. The hover outline follows the keys at once; the pointer is a dotted box. **The
  row, from your picture:** four chips, Paint, Icons, Routes, & everything else (no
  Tags chip; its words about tags are in "& everything else"'s tooltip), the keys line,
  and **Make inherited icons permanent?** on one line. The screen you know keeps its
  five chips and two-line box.
- **13.06 The Portal Tool** (`E`): click a hex, then the hex it leads to, on this Level
  or another (`Z` / `X` between: the first hex stays marked, dashed and named "from
  <Level>" on another Level); a dashed line follows the pointer, with an arrowhead for
  one way; `Esc` cancels; the status bar's words and refusals as today. The row:
  Two-way / One-way (remembered), a divider and **Marker**, whose chip opens **the
  marker window** ("Default portal marker": shape, color or random hues, a preview),
  drawn in the theme and built so Hex details' Marker... can use it in Stage 14.
- **13.07 The preview card: swatches.** Rest the pointer on a swatch for 0.6 s and a
  card opens beside it, kept on screen as tooltips are: the title "Name (#rrggbb)", the
  swatch on a large hex (about 225 px) with its inherited icons, drawn with the map's
  own drawing (a photo swatch shows its photo; Air and Void their symbol, large), and
  the folds **Inherited Tags & Fields** and **Inherited Icons**, in the sections' title
  style. It stays while the pointer is on the swatch or the card; the folds can be
  clicked and are remembered. The words are the engine's, the same as the hover window
  shows for a hex painted with that swatch (a test checks every Terrain & Biomes and
  Underground swatch).
- **13.08 The preview card: icons and route styles.** The Icon Tool's and the Route
  Tool's strips get the same card (see Choices you might notice for their layout). It
  replaces the items' tooltips on all three strips; each item's status bar line stays.
- **13.09 Hold Space to freeze every hover effect.** While Space is held nothing
  changes on hover: the hover outline, the lit route, the line from the selected hex and
  the Portal Tool's line stay on their hexes (also as the map pans and zooms); the hover
  window, floating or docked, keeps its hex, also off the map; the status bar keeps its
  hover text; an open card stays and no new card or tooltip opens. Clicks on the map do
  nothing; the hover window's folds and portal lines, a card's folds and every control
  click as usual; panning and zooming work. Letting go, or the window losing the focus,
  brings everything back to what is under the pointer at once. The command is **Hold to
  freeze hover** (Space in both layouts); the screen you know lists it in Edit >
  Shortcuts..., so its key can be changed there, and holding it does nothing there.
- **13.10** Both launchers rebuilt, naming Stage 13 (a saved map says "Hexplore (stage
  13)"), the screenshots, this document and the README.

## The new screen beside the old

| Part of the app | New screen |
|---|---|
| The map: paint, photos, tag looks, empty hexes, Air and Void, pointy and flat top | in the new screen |
| Icons, pattern icons, landmarks, inherited icons | in the new screen |
| Drop shadows (ends as your picture), Obstructed View shading | in the new screen |
| Routes and joints, the lit route, portal markers, image layers with crops | in the new screen |
| Levels, Show Other Levels, other Levels' routes and portals, Scales, diving, breadcrumb | in the new screen |
| Hex borders, coordinate labels, panning, zooming, Fit Grid to Window | in the new screen |
| Select, Swatch Tool | in the new screen |
| **Icon Tool, Move, Erase, Route Tool, Portal Tool** | **in the new screen (Stage 13)** |
| **The marker window (Default portal marker)** | **in the new screen (Stage 13)** |
| **Preview cards on the tools' strips; holding Space** | **in the new screen (Stage 13)** |
| The strips' **+**, your palettes' items' right-click menus (Edit icon..., Rename..., Delete...), Edit icon palettes... and Edit route palettes... in the pickers | Stage 15 (with the palette windows) |
| "Stamp at the hex center" (the left panel's Icons section) | Stage 14 (until then the new screen stamps at the hex center, its start-up value) |
| Hover window (floating, docked, folds, Routes in the Hover Window) | in the new screen |
| Status bar | in the new screen |
| Menu bar: File (New, Open, Save, Save As, Quit) | in the new screen |
| File > Import Image..., Export Image... | Stage 14 (image layers' handles), Stage 15 (Export) |
| Edit: Undo, Redo, Clear Paint, Clear Selection | in the new screen |
| Edit: Palettes..., Icon Palettes..., Route Palettes..., Placeholder Names..., Auto-tag Rules..., Shortcuts... | Stage 15 |
| Edit > Find... and the Find section | Stage 14 |
| View: the map's switches, Left Panel, Hover Window, Routes in the Hover Window, Show Other Levels, Reset Panel Layout, Auto-expand Canvas, Theme | in the new screen |
| View > Elevation Shading... (the window), Theme > Edit Themes... | Stage 15 |
| View > Right Panel, Hex details (and its Marker...) | Stage 14 |
| Mode menu: Paint, Annotate, Showcase | Stage 14 (the new screen works in Paint) |
| Help menu | Stage 15 |
| Left panel: Overlays on selected hex (Neighbors, Line to cursor) | in the new screen (Range later) |
| Left panel: View, Layers, Scales, Grid, Icons, Tags, Tag priority sections | Stage 14 |
| Image layers' handles and crop mode | Stage 14 |
| Every other editor and dialog window | Stage 15 |
| Floating panels, stash, Reset Panel Layout, tooltips, themes (twelve dark, eleven light) | in the new screen |
| Settings shared with the old screen (`user_data/settings.json`) | in the new screen |
| Online play (players, hosting, fog of war) | after the rebuild |

## Test results

| | Stage 12 | Stage 13 |
|---|---|---|
| With Pillow (Python 3.9 and 3.12) | 859 passed, 1 skipped (860 run) | **982 passed, none skipped** |
| Without Pillow (Python 3.9 and 3.12) | 859 run, 18 skipped | **981 run, 18 skipped** |

All four runs passed: Python 3.12.13 and 3.9.25, each with Pillow and without it. With
Pillow nothing is skipped this time: the Starter Map tests ran with your map (a copy,
through `HEXPLORE_STARTER_MAP`; the map in the project wasn't touched). Without Pillow
the same 18 are skipped as in Stage 12 (the Pillow-only tests); none of Stage 13's
needs Pillow. 122 tests are new (68 in the engine, 53 in Chrome, 1 in the screen you
know); 176 of the 982 run in Chrome.

New tests: `tests/test_stage13.py` (the engine, no browser: a class per step, then
`Step13BothScreensTest`, a map made with every tool's requests saved and opened as the
screen you know opens maps, and `Step1310LaunchersTest`), `tests/test_screen_stage13.py`
(the new screen in headless Chrome: at least one class per step, pointy-top and
flat-top where it matters, then `Step13RestartTest`, which quits and starts again and
checks what the new screen keeps: Erase's box, Two-way or One-way, the default marker,
the route style, the cards' folds) and `tests/test_gui_stage13.py` (the screen you
know lists Hold to freeze hover). Every Chrome test fails on any error in the screen's
console, and the pan test (12.09) is still in the suite. Chrome was Google Chrome for
Testing 158; the old screen's GUI tests ran under Xvfb.

## Performance

`dev-tools/perf12.py` (the new screen in headless Chrome), Stage 13 beside Stage 12 (the
commit "Hexplore Stage 12", run from its own folder) on the same machine, one run after
the other, three times each: Linux, two cores, no graphics card (Chrome draws in
software), Python 3.12, a 1366 x 768 window, the default theme, perf11's map (the biome
tags with their colors, a star on every 7th hex, coordinate labels on), drop shadows and
hex borders on. "Fitted" is the whole map in the window, "zoomed" is 42 px.
Milliseconds: the range of the three runs' medians.

| 2,500 hexes | Stage 12 | Stage 13 |
|---|---|---|
| Start: to the map drawn | 819 to 878 | 851 to 963 |
| Open the map again | 267 | 267 to 283 |
| Pan step, fitted / zoomed | 0.1 / 0.1 | 0.1 / 0.2 |
| Zoom step, fitted / zoomed | 16.9 to 17.5 / 20.5 to 23.3 | 18.4 to 21.5 / 23.2 to 25.4 |
| Hover, fitted / zoomed | 3.5 to 4.0 / 3.6 to 4.8 | 3.0 to 5.3 / 3.2 to 3.9 |
| Paint one hex, fitted / zoomed | 4.4 to 4.5 / 5.5 to 5.7 | 4.5 to 4.6 / 5.7 to 5.9 |
| A stroke's next hex, fitted / zoomed | 3.5 to 5.1 / 5.2 to 7.1 | 4.6 to 5.2 / 7.2 to 10.5 |
| Switch the Swatch Tool's palette | 6.4 to 9.0 | 4.8 to 10.0 |
| The strip drawn again: chips kept / first time | 1.4 to 1.8 / 2.6 to 4.0 | 1.3 to 2.4 / 3.1 to 4.6 |

| 10,000 hexes | Stage 12 | Stage 13 |
|---|---|---|
| Start: to the map drawn | 1,112 to 1,197 | 1,218 to 1,364 |
| Open the map again | 600 to 617 | 650 to 680 |
| Pan step, fitted / zoomed | 0.1 / 0.1 | 0.1 / 0.2 |
| Zoom step, fitted / zoomed | 42.5 to 47.6 / 20.5 to 21.0 | 48.4 to 52.7 / 22.5 to 24.5 |
| Hover, fitted / zoomed | 3.8 to 5.1 / 3.3 to 5.0 | 4.2 to 5.8 / 4.0 to 6.0 |
| Paint one hex, fitted / zoomed | 4.4 to 4.5 / 5.3 to 5.6 | 4.5 / 5.3 to 5.4 |
| A stroke's next hex, fitted / zoomed | 3.1 to 4.9 / 6.2 to 7.3 | 4.8 to 6.7 / 6.2 to 7.3 |
| Switch the Swatch Tool's palette | 7.1 to 7.8 | 5.9 to 6.8 |
| The strip drawn again: chips kept / first time | 1.5 / 2.9 to 3.4 | 1.4 to 1.7 / 3.0 to 3.5 |

Stage 13's new rows (Stage 12 has none of these tools):

| New rows | 2,500 hexes | 10,000 hexes |
|---|---|---|
| Stamp one hex (Icon Tool), fitted / zoomed | 5.5 to 5.9 / 5.7 to 7.0 | 5.0 to 5.5 / 6.6 to 7.3 |
| An Icon Tool stroke's next hex, fitted / zoomed | 4.5 to 5.5 / 6.1 to 7.1 | 4.5 to 6.2 / 5.4 to 7.6 |
| Switch the Icon Tool's palette | 4.9 to 5.7 | 5.5 to 6.2 |
| Route Tool: the pointer onto another route, to it lit (300 routes), fitted / zoomed | 5.9 to 6.8 / 5.8 to 7.3 | 7.1 to 8.3 / 7.5 to 8.5 |
| A drawn route's next point, to the draft drawn, fitted / zoomed | 1.6 to 1.9 / 1.4 to 2.3 | 1.4 to 1.8 / 1.8 to 2.5 |
| A swatch's preview card, from asking the engine to the card laid out | 2.0 to 3.2 | 2.3 to 3.2 |
| Pan step zoomed in, a landmark on every hex | 0.1 to 0.2 | 0.2 |

What this says:
- **Every new row is inside the targets** (16 ms at 2,500 hexes, 33 ms at 10,000):
  the slowest median is lighting a route at 10,000 hexes, 8.5 ms. Stamping costs about
  what painting costs (the same trip through the engine).
- **Lighting a route never draws the map again** (the Chrome tests count the tiles
  drawn): it costs about what a hover costs plus finding the route (the engine's
  `route.at`) and drawing its line between the tiles. In the screen you know a plain
  hover with 300 routes on the map was 4.7 ms at 2,500 hexes and 11.1 ms at 10,000
  (Stage 12's perf11 rows), and hovering with the Route Tool costs more (Stage 10).
- **Landmarks cost nothing when panning**: they are drawn into the tiles ahead of time,
  as every icon is.
- **Stage 12's rows are about the same.** Painting, hovering, the strips and the palette
  switch are within this machine's noise. Zooming and starting are 5 to 15 percent
  slower, and opening the map 0 to 10 percent: each tile is now two canvases (the map
  below the lit route and the marks above it), so drawing the tiles costs a little
  more; a pan step zoomed in moves twice the canvases (0.2 ms, against 0.1).
- **A card's slowest time** at 10,000 hexes was about 140 ms, once in each run: the
  row comes right after the 300 routes are taken off the map, and the first card waits
  for the map's tiles to be drawn again. Timed alone, the card row's slowest was
  12.7 ms.

## Try it: a checklist

1. **Double-click `Click here to start (new screen).exe`.** If Windows says it
   "protected your PC", choose **More info**, then **Run anyway**. Open your Starter Map
   (File > Open Map...).
2. Zoom right in where the mountains or the badlands meet lower hexes, borders off
   (`V`): where a band stops and nothing carries on, its end is now cut in line with the
   higher hex's side.
3. Press `3` (the Icon Tool). Pick **Where People Live** in the palette picker: your
   landmarks. Stamp a castle, drag across a few hexes (one `Ctrl+Z` takes the stroke
   back), Shift+click to take one off, and drag a village from the strip onto the map to
   place it freely. Try **Danger & Mystery** and **Wonders & Monuments** too.
4. Rest the pointer on a landmark in the strip: its card opens with the tag it carries.
   Press `2` and rest on a swatch (badlands, mountain): its card shows its pattern large,
   its tags with where they come from, Elevation and Obstructed View?, and its icons.
   Move onto the card and click a fold; rest on another swatch: it stays folded.
5. Press `4` (Move): drag a hex; hold Shift, then Ctrl, before letting go and watch
   the row and the ghost; `Esc` cancels.
6. Press `W` (the Route Tool): draw a road; start at its end to extend it; move the
   pointer along it: it lights up white. Right-click it: **Rename...**, **Change style**.
7. Press `Q` (Erase). Hold Shift, Alt, Ctrl+Alt, Ctrl+Shift+Alt in turn: the chips and
   the outline change at once. With Alt held, the road lights in salmon: click it to
   delete it, or `Ctrl+Z` and Alt+drag across it to cut a piece out.
8. Press `E` (the Portal Tool): click a hex, press `Z` (a Level down), click a hex there:
   a portal between the Levels. Click the **Marker** chip: pick a shape and a color.
9. Hover over a hex with routes, hold **Space**, and move the pointer to the hover
   window: it keeps the hex while you click its folds. Let go: it follows the pointer
   again.
10. **File > Save As...**, then open that file in the screen you know
    (`Click here to start.exe`): your landmarks, routes and portals are there. In the
    screen you know, Edit > Shortcuts... lists **Hold to freeze hover**.
11. Close and start the new screen again: Erase's box, Two-way or One-way, your marker,
    your route style and the cards' folds are as you left them.

## Keys in the new screen

Your layout (Orthodox or Southpaw) and every key you changed in the screen you know
work in the new screen. Stage 13 adds one command, **Hold to freeze hover**, Space in
both layouts; the tool keys Stage 12 kept for them work now.

| Command | Orthodox | Southpaw |
|---|---|---|
| Select, Swatch Tool, Icon Tool, Move | `1` `2` `3` `4` | `0` `9` `8` `7` |
| Erase, Route Tool, Portal Tool | `Q` `W` `E` | `P` `O` `I` |
| Hold to freeze hover | `Space` | `Space` |
| Fit grid to window | `F` | `J` |
| Coordinate labels | `C` | `,` |
| Hex borders | `V` | `M` |
| Pan left / right / up / down | `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` | `Alt+K` / `Alt+;` / `Alt+O` / `Alt+L` |
| Level down / up | `Z` / `X` | `/` / `.` |
| Show other Levels | `G` | `H` |
| Back up one Scale | `B` | `N` |
| Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` | the same |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y` | the same |
| Clear selection (also cancels a Move drag, a route being drawn, Erase's Alt drag and a portal's first hex) | `Esc` | `Esc` |

**The mouse, tool by tool:**

| Tool | Gesture | Does |
|---|---|---|
| Any | Right or middle drag; wheel; `Alt`+click | Pan; zoom; see a hex at the next smaller Scale (not with Erase) |
| Any with a strip | `Shift`+wheel | Step through the strip (Swatch, Icon, Route Tools) |
| Any with a strip | Rest the pointer on an item | Its preview card |
| Any | Hold `Space` | Freeze every hover effect (map clicks do nothing) |
| Select | Click / `Ctrl`+click / `Ctrl`+drag / `Shift`+drag | Select / add or remove / add every hex passed over / box select |
| Swatch Tool | Click or drag / `Shift`+click | Paint / fill from the hex |
| Icon Tool | Click or drag / `Shift`+click / drag from the strip | Stamp / remove an icon / place freely |
| Move | Drag; hold nothing / `Shift` / `Ctrl` on letting go | Move / swap / duplicate |
| Route Tool | Drag; start near a route's end; end on another's end | Draw / extend / join (`Esc` cancels) |
| Route Tool | Right-click a route (a right-drag pans) | Its name, Rename..., Change style |
| Portal Tool | Click a hex, then another (`Z`/`X` between) | Make a portal (Two-way or One-way) |
| Portal Tool | Click the Marker chip | The marker window |
| Hover window | Click a fold's row; click a portal line | Fold or unfold it; go through the portal |

**Erase**, by the keys held at the press:

| Held | Erases | Lit chips | Outline |
|---|---|---|---|
| nothing (`Ctrl` alone is ignored) | paint, with the tags its color brings | Paint | salmon `#ff8a80` |
| `Shift` (`Shift+Ctrl` the same) | the hex's own icons, with their tags | Icons | orange `#ffb74d` |
| `Alt` (`Shift+Alt` the same) | routes: click a whole route, drag for the sections crossed; hexes stay | Routes | none: the route lights in salmon |
| `Ctrl+Alt` | paint and icons, with the tags they bring | Paint, Icons | bright red `#ff5252` |
| `Ctrl+Shift+Alt` | everything on the hex, hand tags included, and every whole route touching it | all four | white |

With **Make inherited icons permanent?** unticked, the three icon rows also take off
the icons the hex still gets from its tags, its swatch and its routes' tags, on that hex
only; the lit Icons chip's tooltip says so. On macOS `Ctrl` is `Cmd` and `Alt` is
`Option`.

## Stage 9 to 11 known issues the new screen doesn't have

- **The Move ghost is a checkerboard** (S9-69): in the new screen it is each hex's color
  at half strength, smooth, outlined in the mode's color.
- **Without Pillow, text icons show an empty square in the icon menus** (Stage 10): the
  new screen draws text icons itself in the Icon Tool's strip, with or without Pillow.
- **Hovering with the Route Tool, or Erase holding Alt, costs more than other hovers**
  (Stage 10): in the new screen the lit route is drawn between the map's tiles, never
  the map; hovering and lighting a route stays inside the targets at 10,000 hexes with
  300 routes (see Performance).
- **Erase's row cuts its last chip at about 1,200 pixels** (Stage 11): in the new screen
  the row has four chips and the box takes one line, so with one Level everything but
  the keys line fits at 1,280 pixels. With several Levels the new screen's Level control
  shares the toolbar, and the row has less room than the old one (Known issues).

## Choices you might notice

Drop shadows and landmarks:
- **13.00:** the white outline at the bottom right of your picture is the old screen's
  hover outline; the new screen's shot has no pointer on the map, so it isn't there.
  It is the only spot the difference image (screenshot 00) shows besides antialiasing.
- **13.02:** landmarks are cut to their hex, as the swatch patterns are (they are pattern
  icons); at size 1 every landmark lies inside its hex.
- **13.02:** in the strips, menus and cards a landmark is shown on a light hex
  (`#dcd6c8`), so its dark ink shows in every theme; on the map nothing is painted
  behind it.

The tools:
- **13.01:** the Icon Tool stamps at each hex's own spot, as the screen you know does with
  the left panel's "Stamp at the hex center" ticked (its start-up value); the box comes
  with the Icons section in Stage 14.
- **13.01:** the pointer over the map follows the tool now: a pencil for the Swatch Tool
  (Stage 12 left the arrow), a plus for the Icon Tool, a four-way arrow for Move, a
  dotted box for Erase, a crosshair for Routes, a target for Portals.
- **13.03:** while a Move drag would duplicate, the pointer is the browser's copy arrow;
  while it would land off the map, the not-allowed sign (the old screen's Tk pointers: a
  plus and an X); move and swap keep the four-way arrow.
- **13.03:** the ghost is each hex's color at half strength (Tk's 50% stipple), outlined
  2 px in the mode's color; it doesn't show the hexes' icons (as today).
- **13.04:** the lit route's outline has round ends and joins, at the route's width plus
  two of the marks' line widths, as the old screen's canvas line.
- **13.04, 13.10:** in a narrow toolbar row (the Level control beside it, about 1,366
  pixels and under with several Levels), **Between hexes** and **Through hexes** stack
  in two small lines, so both stay whole (screenshot 04); with more room they sit side
  by side as today. A tool's row that is still too long is cut at its end, so it never
  runs under the Level control (13.10).
- **13.05, Erase's row** (your picture): chips, a divider, the keys line, then the box
  right after the keys line (they move left together); the room left over is at the
  row's end. In a narrow window the keys line gives way first, then the chips' end; the
  box comes first (S11-74). Screenshot 07 shows it at 1,280 and 1,600 pixels beside the
  screen you know's: at 1,600 the four chips, part of the keys line and the box show; at
  1,280 with three Levels, only the box shows, and its end is cut (Known issues).
- **13.05:** "& everything else"'s tooltip now begins with the Tags chip's words: "The
  tags added to it by hand, name and notes, fields, the attachment, Keep and Block, and
  portals (from both ends): only with Ctrl+Shift+Alt. Tags a color, icon or route
  brings go with it (rule tags come back while a rule matches)".
- **13.06:** the marker window's **Choose...** opens the browser's color chooser (the
  screen you know opens the system's); its Shape list is a dropdown like the strips'
  palette pickers (screenshot 09).

The preview cards:
- **13.07:** the card takes the place of the items' tooltips on the Swatch, Icon and
  Route Tools' strips (Stage 9's tooltips, 9.06); the status bar line stays.
- **13.07:** a photo swatch's card is titled "Name (photo)", as its status bar line says,
  since a photo has no one color code; a swatch with no name shows its code alone.
- **13.07:** the card lists the standard fields its tags give (Elevation, Obstructed
  View?), as the hover window shows for a painted hex; tags' own fields have no values
  until a hex has them, so none show.
- **13.07:** a fold with nothing in it (Air and Void; a swatch, icon or style with no
  tags or icons) isn't shown, so a card has no empty headers.
- **13.07:** the card closes on a press anywhere but on it, a wheel, or the window going,
  as a tooltip does; between the item and the card the pointer has 0.15 s to cross the
  gap.
- **13.08, an icon's card** (screenshot 11): its name; the icon magnified on a hex the
  size of the swatch card's (a pattern or landmark on its hex's color, any other icon on
  an empty hex); under Inherited Tags & Fields the tags it carries ("landmark > castle
  [icon: castle (Where People Live)]") and their fields; under Inherited Icons the icon
  itself, then what its tags bring, as the hover window lists a stamped hex.
- **13.08, a route style's card** (screenshot 11): its name; a stretch of the route in
  its style through five empty hexes zigzagging across two rows (so a curved or wavy
  style shows its bends), 280 by 150 px; under the headers the tags the style carries
  ("[route: Lava flow]") and any icons they bring. The built-in styles carry no tags, so
  their cards are the name and the picture.

Holding Space:
- **13.09:** while Space is held, a press anywhere but on the card doesn't close it (it
  closes when Space is let go and the pointer is on neither it nor its item); a tooltip
  already showing stays until the pointer presses.
- **13.09:** with a modifier held, Space is another key (Shift+Space runs nothing), as
  for every key.

Files and launchers:
- **A saved map says "Hexplore (stage 13)"** in its `app` key; the file stays version 2.
- **The launchers' version information** names Stage 13 ("Hexplore launcher (Stage 13)"
  and "Hexplore launcher (Stage 13, new screen)").
- **New settings of the new screen's own:** `screen_card_folds` (the cards' folded
  folds). Everything else Stage 13 keeps is shared with the screen you know
  (`keep_inherited_icons`, `link_one_way`, `link_marker`, `path_style`,
  `route_palette`).

## Tests changed

Tests of older behavior this stage changes:
- **13.00:** none. The band-shape tests 12.06 added (`test_stage11`
  `test_band_shapes_join_and_miter`, `test_stage12`'s 12.06 tests) pass unchanged: a
  plain list of bands keeps 12.06's ends, and their spots' stopping ends lie along a
  higher hex's side. Stage 13's `Step1300BandEndsTest` (the miter ends, the V, an end
  against a higher side, the picture's two spots, every light position, both widths,
  pointy-top and flat-top, tree shadows) and the Chrome `Step1300ShadowEndsTest` and
  `Step1300FlatShadowEndsTest` cover the change.
- **13.01 to 13.06:** `test_screen_stage12` Step1210 (the toolbar's tools) and Step1212
  (keys of commands not built yet) read `TOOLS_BUILT` and `COMMANDS_BUILT_LATER`, which
  each tool's step extends.
- **13.02:** `test_stage11` Step1101WaterTest.test_the_library_update and
  Step1115PatternsOnTagsTest.test_the_library_update, `test_stage9`
  Step909OverworldTest.test_the_library_update and
  Step910TerrainValuesTest.test_the_library_update_gives_the_values, `test_stage7`
  LibraryUpdateTest test_update, test_elevations_part and
  test_app_runs_it_once_and_records_it (the library updates that run now include
  13.02's); `test_stage11` Step1114PatternIconsTest.test_both_files_load_whole (counts
  the swatch patterns, not the landmarks); `test_tags` TagTreeTest.test_paths_and_ancestors
  (the top tags end with "landmark"); `test_gui_stage7` test_7_11 (finds the tag it made,
  not the landmark "ruins").
- **13.07:** `test_screen_stage12` Step1216SwatchToolTest.test_the_row_as_today (a
  chip's tooltip: now its preview card, and no tooltip).
- **13.09:** `test_stage9` Step902ShortcutsTest.test_orthodox_defaults and
  test_southpaw_mirrors_every_default (their table of default keys gains Hold to freeze
  hover's Space, the same in both layouts).
- **13.10:** `test_stage12` Step1217LauncherTest (checks that the launchers and a saved
  map name a stage from 12 on; its test_a_saved_map_names_stage_12 is now
  test_a_saved_map_names_its_stage; Stage 13's `Step1310LaunchersTest` checks which).

## For the icon redesign

- **Interface icons:** no id was added or removed. Stage 13 uses ids that were already
  there: `path-picked` (the picked route style), `ttk-radio` and `ttk-radio-on` (Between
  / Through, Two-way / One-way), `ttk-check` and `ttk-check-on` (Erase's box, the
  marker window's Random hues), `ttk-combo-arrow` (the pickers, the marker window's
  Shape), `chevron-down-10` and `chevron-right-10` (the cards' folds), `icon-thumb` and
  `icon-thumb-dot` (the Icon Tool's chips), `air` and `void` (the cards' symbols).
- **The pointers** over the map are small SVGs in `hexmap/screen/screen.css` (the pencil,
  the dotted box and the target; the browser has no such pointers): redraw them there.
- **The landmark icons** are your files in `hexmap/landmark_data/`, as they are.

## Known issues

- **The launchers are tested under Wine 9.0, not on Windows:** both found pythonw on
  PATH with a dropped map, `--new-screen` passed first by the new screen's, a Python
  from the registry, Python's error box (each naming its own log) and the no-Python box
  (screenshot 14).
- **The new screen's window was not tried on Windows** (or macOS); see Stage 12's notes.
  Everything was tested on Linux, in headless Chrome and under Xvfb.
- **The toolbar is crowded with several Levels.** The new screen's Level control sits in
  the toolbar row (Stage 12; the screen you know floats it over the map), so on a map
  with several Levels the tools' rows have about 300 pixels at 1,280 and 1,366 pixels:
  the Swatch, Icon and Route Tools' strips show one or two items (they scroll, and
  Shift+wheel steps through them), and Erase's row shows only its box, cut at its end
  (screenshot 07). On a map with one Level, or a window from about 1,600 pixels, the
  rows show as they should. Stage 14, which brings the modes' buttons into the same row,
  should move or fold the Level control.
- **Alt on Linux and AltGr on Windows** (Stage 10) as before: many Linux desktops move
  the window on Alt+drag, so Erase's Alt+drag may not reach Hexplore there (Alt+click
  still works); on some Windows keyboard layouts Ctrl+Alt is AltGr.
- **The marker window's color chooser** is the browser's (untested in Edge on Windows).
- **A route style's card** shows its style through five hexes; a style's look along hex
  sides (Between) is shown through hex centers.
- Stage 12's known issues still apply (a stroke that grows the map sends the whole map
  again, zooming at 10,000 hexes fitted, the closing question in a small system window,
  the Open and Save windows), and Stage 11's to the screen you know, which is unchanged
  but for 13.00, 13.02 and 13.09.

## For the next stage

**How the tools' requests work** (`hexmap/door_tools.py`, merged into `door.OPS`):
- **Strokes:** `stroke.begin {h, tool}` (tool "paint", "stamp" or "erase"; Erase also
  sends `keys: {ctrl, alt, shift}`), `stroke.hex {h}` (the hexes on the line from the
  last one too), `stroke.end`: one undo step. `door_tools.STROKES` maps a tool to its
  undo label, edit kind and one-hex function; `stroke_setup` does what a tool needs
  before it opens (the icon to stamp, Erase's mode).
- **Gestures** that are one request when they end: Move (`move.begin`, `move.plan`,
  `move.drop`, `move.cancel`), a route (`route.begin`, `route.drag`, `route.end`,
  `route.cancel`; the draft's line in its style comes back with each), Erase's Alt
  (`route.erase.begin`, `.drag`, `.end`, `.cancel`), a portal (`portal.click` twice,
  `portal.cancel`). Each refuses with `EditBlocked` where the mode doesn't allow it.
- **Rows:** the snapshot and changes carry `iconStrip`, `routeStrip`, `eraseRow` (all
  eight key combinations' modes), `portalRow` and `hints`, worked out by the engine;
  `screen.tools_dirty` makes the next flush send a screen's rows again.
- **Words:** `hexmap/tool_words.py` (no tkinter) holds the tools' words for both
  screens; `hexmap/route_hits.py` the Route Tool's geometry (snapping, the route under
  the pointer, its click zone), with a duck-typed view (`door_tools.RouteView` for the
  engine, the old screen's map view for it).
- **The lit route:** `route.at {x, y, size}` gives the route under the pointer, its line
  as drawn (joints too); the map's tiles are two canvases each (below and above
  "litRoute" in `LAYERS`), and `map.setLight` draws the light between them when the
  frame is composed.

**The preview card piece** (`hexmap/screen/previewcard.js`): one `PreviewCard` for the
whole screen (`hexplore.card`); a strip calls `card.attach(item, {content, picture})`,
where `content()` asks the engine (`card.swatch`, `card.icon`, `card.route`; the words
from `describe.swatch_card`, `icon_card`, `route_card`) and `picture(content)` draws
the large item. Annotate's strip in Stage 14 attaches its chips the same way (its
swatches can use `SwatchTool.cardPicture`). The folds are the setting
`screen_card_folds`.

**The marker window** (`hexmap/screen/markerwindow.js`): `markerWindow(ctx, opts)`
gives `{shape, color}` (and `random` when `opts.random` isn't null) or null. For Hex
details' Marker... in Stage 14: `opts` = `{title: MARKER_ONE_TITLE, note:
MARKER_ONE_NOTE, words, shapes}` (the words and shapes are in `portalRow.window`), the
portal's shape, color and way, `random: null`; then `Document.set_link_marker` through
a request of its own. The preview asks `marker.look`.

**The Space freeze** (`hexmap/screen/freeze.js`, `hexplore.freeze`): the command
`view.freeze_hover` starts it; letting go of its key, or the window losing the focus,
ends it. Each hover effect has a switch it reads: `map.frozen` (with `map.hoverPoint()`
for anything that follows the pointer), `frame.freezeHover`, `card.frozen`,
`tips.frozen`, and `routeTool.hover()` returns while frozen. A new hover effect in
Stage 14 (Find's highlight, the Layers rows...) should read `map.frozen` the same way.

**The landmark icons:** pattern icons (`icons.PATTERN`) keyed "landmark/<file key>" in
`patterns.PATTERNS`, loaded from `hexmap/landmark_data/`; `Pattern.share` is a
pattern's line width, `Mark.evenodd` a filled shape with holes (filled 2 in the icon
looks the screen gets). Palettes `ipal_where_people_live`, `ipal_wonders_and_monuments`,
`ipal_danger_and_mystery`; icons `p_landmark_<key>`; tags `t_landmark` and
`t_landmark_<key>`; `Document.carried_tags(icon)` finds a landmark tag by its path
when your library has its own. The library update is "stage13-landmarks".

**Other pieces Stage 14 can reuse:** `frame.radio`, `dialogs.askText` (a question with a
text box) and `messageBox`'s `body` part, `map.onPointer` and `map.onRightClick`,
`ModKeys` (`hexplore.mods`: the keys held), and `dev-tools/shot13.py` (each shot by
name).

## Screenshots

`ai-docs/screenshots/stage-13/` (headless Chrome and Xvfb on Linux, your Starter Map unless
named, 1,366 x 768 unless named):
- `00-shadow-ends-your-picture-the-new-screen-and-the-difference.png`: the lower half of
  your picture, the same spot in the new screen at its size (Hex borders off, light from
  Top), and the difference image (red where they differ: antialiasing along edges, and
  the hover outline in your screenshot).
- `01-icon-tool-row-with-each-landmark-palette.png`: the Icon Tool's row with Where
  People Live, Wonders & Monuments and Danger & Mystery (1,600 px).
- `02-landmarks-on-a-map-dark-and-light.png`: the 37 landmarks stamped on the Starter
  Map, in Color No. 216-190-216 and A Color Similar to Slate.
- `03-move-while-dragging-move-swap-duplicate.png`: a Move drag with its ghost and row:
  nothing held, Shift, Ctrl.
- `04-route-tool-drawing-a-route.png`, `05-the-lit-route.png`,
  `06-a-routes-right-click-menu.png`: a road being drawn (the ring at its last point),
  the route under the pointer lit, and its menu with Change style open.
- `07-erase-row-old-and-new-at-1280-and-1600-ctrl-shift-alt.png`: Erase's row with
  Ctrl+Shift+Alt held, the screen you know above the new one, at 1,280 and at 1,600
  pixels.
- `08-portal-tool-line-across-levels.png`: a portal's first hex on the Surface, seen from
  the Level below (dashed, "from Surface"), and the line to the pointer.
- `09-the-marker-window.png`: Default portal marker.
- `10-preview-cards-swatch-open-and-folded-photo-and-air-dark.png`: badlands' card with
  its folds open and folded, a photo swatch's, Air's.
- `11-preview-cards-landmark-and-route-style-dark.png`: the castle's card and River's.
- `12-preview-cards-light-theme.png`: the same cards in A Color Similar to Slate.
- `13-holding-space-clicking-the-hover-windows-folds.png`: Space held, the pointer on the
  floating hover window, a fold just clicked: the window and the outline keep the hex.
- `14-launcher-new-screen-python-error-under-wine.png`: the new screen's launcher's
  message box under Wine.
