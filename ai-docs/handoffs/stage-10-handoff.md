# Hexplore: Stage 10 hand-off

Stage 10 builds the changes in `claude/stage-10-future-list.md` (sections 1 to 14), as
the Stage 10 brief turned them into 16 steps: seven tools with new names and keys (the
Tag Stamp is gone), tags put on hexes by hand only in Hex details, one tag checklist in
every window that gives tags, icon pictures in icon menus, a `{swatch}` placeholder,
route palettes with new built-in styles, the Route Tool that only draws with a thicker
click zone, Erase removing routes on Alt, a hover window with folds, a Scales section,
side panels that never hide anything, and themes: twelve built-ins, a purple default
and a theme editor. Every choice the brief didn't settle is an `S10-n` item in
`DECISIONS_TO_REVIEW.md`; earlier items Stage 10 changed are marked **Stage 10:** there.

Words: this document uses Stage 10's words. Stage 9's Paintbrush is the Swatch Tool,
the Icon Stamp the Icon Tool, the Path tool the Route Tool (paths are routes), the Link
tool the Portal Tool (links are portals). Internal names (modules, map file keys,
settings keys, tool and shortcut ids) didn't change, so old maps and settings open as
before.

## Where everything is

In the project:
- `claude/stage-10-handoff.md`: this document.
- `claude/decisions-to-review.md`: every decision, Stage 10's at the end (S10-1 to S10-78).
- `claude/stage-10-progress.md`: the step-by-step log (marked "Stage 10 complete").
- `claude/hexmap-stage10/`: the full Stage 10 bundle, with `how-to-unpack.md` and
  `MANIFEST.txt`.
- `claude/stage-10-prompt.md` and `claude/stage-10-future-list.md`: the brief and your list.

In the zip `hexmap-stage10.zip`: the whole app with `Click here to start.exe`, this
document, `README.md`, `DECISIONS_TO_REVIEW.md` and the screenshots in
`ai-docs/screenshots/stage-10/`. On GitHub: `jpaulo2004/Hexplore`, branch `main`, commit
"Hexplore Stage 10".

## What each step built

- **10.01 The Tag Tool goes; new tool keys; Select gathers hexes.** The Tag Stamp, its
  strip, its keys (Shift+W, S, A, D) and its icon are gone. The tools are Select `1`,
  Swatches `2`, Icons `3`, Move `4`, Erase `Q`, Routes `W`, Portals `E` (Southpaw `0 9 8 7
  P O I`); `R` (`U`) is free. Your saved keys equal to Stage 9's defaults were dropped once
  so they follow the new ones; the Tag Stamp's keys and its pins and recent tags went.
  With Select, `Ctrl`+drag adds every hex it passes over to the selection. At 1280 px
  the Swatch Tool's strip gets 157 px back (S10-5).
- **10.02 The new names.** Swatches, Icons, Routes and Portals on the toolbar; the Swatch
  Tool, Icon Tool, Route Tool and Portal Tool everywhere else; routes and portals in every
  message, menu, undo label, tooltip and Help (a unit test scans every visible string).
  Hex details' Links section is Portals; your saved section order kept it.
- **10.03 One tag checklist.** Tags are made only in Hex details and the Tags section, and
  put on hexes by hand only in Hex details. One widget (`ui/tag_checklist.py`) is Hex
  details' checklist and the ticks-only picker every other window uses. A new tag that
  nothing shows on the map brings the quiet-tag warning (Give it a look... / OK / Don't
  ask again).
- **10.04 Icon pictures in icon menus.** Link icon to tag's menu and the icon editor's Add
  icon menu show each icon's picture, drawn smooth, made once and kept.
- **10.05 Every swatch names its hexes.** `{swatch}`; the default template is
  `{biome:3} | {biome:2} | {swatch} | Hex`; your template got `{swatch}` once; Find
  matches such names; Basic's twelve swatches got names.
- **10.06 Route palettes: the model.** Four built-in route palettes (Overworld Routes and
  its muted twin with River, Stream, Road, Trail, Canal, Sea route, Wall; Underground
  Routes and its muted twin with Underground river, Tunnel, Mine track, Crawlway, Rope
  bridge, Collapsed passage); yours in `user_data/route_palettes.json`; maps carry copies;
  Stage 9 styles moved once into "My Routes" (you had none).
- **10.07 Route palettes in the toolbar, and the manager.** The Route Tool's row: the
  route palette dropdown, its strip with the +, Between hexes / Through hexes. Edit >
  Route Palettes... manages palettes and styles. The swatch palette and the route
  palette are picked separately.
- **10.08 The Route Tool only draws.** No Shift+drag cut and no Delete; a click zone of a
  quarter of a hex (at least 10 px) for the right-click, extending from an end, and
  Erase; the route under the pointer lights up.
- **10.09 Erase: routes on Alt.** The new Erase table (below), Alt+click a whole route and
  Alt+drag sections, Ctrl+Shift+Alt taking touching routes, the legend's five chips.
- **10.10 The hover window.** Name, notes, portals, then the folds Coordinates, Tags &
  Fields and Icons, each folding on a click, remembered, floating and docked alike.
- **10.11 Scales as its own section; unstashing.** The Scales section after Layers (its
  own stash symbol `stash-scales`); the Advanced fold says just "Advanced"; the cause of
  Overlays popping out when unstashed was found and fixed for every section (S10-52).
- **10.12 Side panels never hide anything.** Text wraps, button rows flow onto more lines,
  cut-off list rows show their text in the tooltip; minimum widths 200 (left) and 180
  (Hex details); a GUI test drags both dividers to their minimum and checks every widget.
- **10.13 Themes: the engine and Claude Classic.** Sixteen color roles; every interface
  color comes from the current theme; the map's background follows it; the interface
  icons are recolored to the theme as they load; switching redraws the main window and
  keeps the view, layout, mode, selection and search.
- **10.14 Twelve built-in themes, View > Theme, the default.** Color No. 216-190-216 is the
  default, once, for your settings too.
- **10.15 The theme editor.** View > Theme > Edit Themes...: Use, New..., Duplicate,
  Rename..., Edit..., Delete; the editor with five main colors, an Advanced fold with all
  sixteen, a live preview and readability warnings; your themes in `user_data/themes.json`.
- **10.16 The launcher, screenshots and perf10.** The launcher names Stage 10; tested under
  Wine; the screenshots; `dev-tools/perf10.py`. The screenshots found three things, fixed
  here: Tk's own check boxes kept the first theme's colors after a switch, a check box beside
  a slider wrapped letter by letter at the minimum width, and the theme editor with Advanced
  open was too tall for a 768-pixel screen (S10-75). Hovering was made lighter (S10-76).

## Test results

| | Stage 9 | Stage 10 |
|---|---|---|
| With Pillow (Python 3.9 and 3.12) | 483 passed | **554 passed** |
| Without Pillow (Python 3.9 and 3.12) | 482 run, 16 skipped | **553 run, 17 skipped** |

The 17 skipped need Pillow, or `pefile` to read the built launcher (one of those is
new in Stage 10). GUI tests run under Xvfb on Linux. New tests: `tests/test_stage10.py` (a
class per step, 16 classes) and `tests/test_gui_stage10.py` (one GUI test per step, then
`test_10_99`, a restart that checks what Stage 10 remembers).

## Performance

`dev-tools/perf10.py` (perf9 plus the rows below), run against Stage 9 on the same
machine: Linux, Xvfb, Python 3.12, a 1366 x 768 window, DejaVu Sans. "Fitted" is the
whole map in the window, "zoomed" is hex size 42. Milliseconds, medians (hover: medians of
200 pointer moves; where runs differed, the range of two or three runs). This machine's
run-to-run noise is about 0.5 ms on the small numbers. Stage 10 is in its default theme,
Color No. 216-190-216; "Classic" is Stage 10 in Claude Classic.

| 2,500 hexes | Stage 9 | Stage 10 | Stage 10, Classic |
|---|---|---|---|
| Pan step, fitted / zoomed | 2.2 / 1.2 | 2.4 / 1.5 | 2.5 / 1.3 |
| Paint one hex, fitted / zoomed | 0.3 / 0.1 | 0.4 / 0.1 | 0.2 / 0.1 |
| Hover, Select tool, fitted / zoomed (300 routes) | 2.6 to 2.8 / 1.7 | 2.8 to 3.7 / 1.6 to 1.9 | |
| Hover, Route Tool, fitted / zoomed | 2.4 to 2.9 / 1.3 to 1.7 | 3.4 to 4.3 / 2.1 to 2.3 | |
| Hover, Erase with Alt, fitted / zoomed | 2.4 to 2.9 / 1.3 to 1.6 | 3.0 to 3.3 / 1.8 to 1.9 | |
| Swatch strip redraw | 0.2 | 0.3 | 0.3 |
| Route strip redraw | 0.3 | 0.1 | 0.2 |
| Stash buttons / Layers / Tags tree | 0.6 / 0.4 / 4.8 | 0.5 / 0.2 / 4.8 | 0.6 / 0.2 / 5.1 |
| Hex details redraw | 1.4 | 1.0 | 1.1 |
| A section folding | 0.6 | 1.3 | 1.3 |
| Switching tools | 0.5 | 0.5 | 0.7 |

| 10,000 hexes | Stage 9 | Stage 10 | Stage 10, Classic |
|---|---|---|---|
| Pan step, fitted / zoomed | 9.7 / 1.2 | 8.3 / 1.2 | 9.0 / 1.6 |
| Paint one hex, fitted / zoomed | 1.4 / 0.1 | 0.9 / 0.1 | 1.8 / 0.1 |
| Hover, Select tool, fitted / zoomed | 6.2 to 8.3 / 1.0 to 1.3 | 6.2 to 6.4 / 1.1 to 1.2 | |
| Hover, Route Tool, fitted / zoomed | 6.3 to 8.4 / 0.9 to 1.3 | 6.2 to 6.7 / 1.2 to 1.3 | |
| Hover, Erase with Alt, fitted / zoomed | 6.4 to 9.6 / 1.1 to 1.3 | 5.8 / 0.7 to 1.2 | |
| Swatch strip / route strip redraw | 0.4 / 0.5 | 0.4 / 0.2 | 0.3 / 0.1 |
| Hex details redraw / Tags tree | 1.8 / 18.3 | 1.0 / 17.8 | 1.0 / 17.0 |
| A section folding / switching tools | 0.8 / 2.5 | 1.2 / 1.6 | 1.2 / 1.7 |

| Theme switch (Stage 10) | to Claude Classic, first time | again | to Pink as Hell, first time | back |
|---|---|---|---|---|
| 2,500 hexes, fitted / zoomed | 149 / 116 | 137 / 118 | 241 / 134 | 181 / 128 |
| 10,000 hexes, fitted / zoomed | 176 / 168 | 154 / 179 | 348 / 180 | 171 / 229 |

What this says:
- Panning and painting are as fast as Stage 9 (within the noise), in both themes, and far
  inside the targets (16 ms at 2,500 hexes, 33 ms at 10,000).
- Hovering with Select is as fast as Stage 9 within the noise. With the Route Tool, and
  with Erase holding Alt, it is about 0.5 to 0.9 ms slower at 2,500 hexes: those tools now
  light the route under the pointer (10.08, 10.09), which Stage 9 didn't do. At 10,000
  hexes there is no difference beyond the noise. 10.16 made the hover window set only what
  changed (Tk redraws the hexes under any item it touches), so the new folds cost nothing
  measurable.
- A section folds about 0.7 ms slower: the side panels now fit their text and buttons to
  the room they get (10.12).
- A theme switch takes 120 to 350 ms (the whole main window drawn again); the first switch
  to a theme recolors its icons.
- The route lighting only looks at routes near the pointer (S10-39): a hit test takes about
  0.04 ms with 300 routes.

## Try it: a checklist

1. **Double-click `Click here to start.exe`.** If Windows says it "protected your PC",
   choose More info, then Run anyway. Hexplore opens in **Color No. 216-190-216**, a soft
   lavender look (your settings' first Stage 10 start switches you to it once).
2. **View > Theme**: pick each of the twelve; the window redraws at once and keeps what you
   were doing. Pick **Claude Classic** to see Stage 9's look.
3. **View > Theme > Edit Themes...**: press **New...**, change the five main colors with
   Choose..., open **Advanced** and untick a "Worked out" box, watch the preview, set the
   text color close to the panels to see the warning, press OK. Your theme is now in the
   menu, after a separator. Try Edit... on a built-in theme (it offers a copy).
4. Look at the toolbar: **Select, Swatches, Icons, Move, Erase, Routes, Portals**, on `1 2 3
   4 Q W E`. Point at each: tooltips say "the Swatch Tool" and so on.
5. With **Select**, hold `Ctrl` and drag across scattered hexes: they all join the
   selection. In Hex details tick a tag: it goes on all of them.
6. In Hex details press **New...**, name a tag "explored", leave its Advanced section off:
   the quiet-tag warning comes. Try **Give it a look...**.
7. In the Icons section open **Link icon to tag**: every icon has its picture. Pick one: the
   dialog shows the tag checklist (ticks only).
8. Pick **Routes** (`W`): the route palette dropdown and its strip. Draw a river (Between
   hexes) and a road (Through hexes). Pick **Underground Routes** and draw a tunnel.
   Right-click a route: its name, Rename..., Change style. Hover over routes: the one
   under the pointer lights up.
9. Press the **+** at the end of the route strip on Overworld Routes: it offers an editable
   copy, then New route style. **Edit > Route Palettes...** lists palettes and styles.
10. Pick **Erase** (`Q`). Hold `Alt`: the route under the pointer lights in red; Alt+click
    deletes it, Alt+drag across routes deletes only the sections you cross. Hold
    `Ctrl+Alt` (paint and icons) and `Ctrl+Shift+Alt` (everything, with the routes
    touching the hex): watch the legend's chips.
11. Paint a cave with the **Underground** palette: unnamed hexes are now named by their
    swatch ("Cavern").
12. Hover over hexes: the hover window shows the name, the notes, then **Coordinates**,
    **Tags & Fields** and **Icons**; click a fold's title to fold it. Dock the hover
    window: the folds are the same there.
13. The left panel has a **Scales** section after Layers. Drag the left panel's divider all
    the way left: nothing is cut off, buttons wrap onto more lines.
14. Make a portal with the **Portal Tool** (`E`): click a hex, then another. Hex details
    shows it under **Portals**.
15. Quit and start again: the theme, the hover folds, the route palette and your themes come
    back.

## Shortcuts

Every shortcut below is **universal**: it works whatever tool is picked. No shortcut
belongs to a tool any more (the Tag Stamp's four were the only ones, S10-6); the key scope
(S7-45) is kept for new tool shortcuts. None looked like it should move: each is a tool
pick, a view, Level, Scale, mode, file or edit command, all of which the rule keeps
universal. Change any key in Edit > Shortcuts...; the layout is chosen at its top.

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
| Zoom in, Zoom out, Hover window, Auto-expand canvas, Next smaller Scale, New map, Open map, Placeholder names, Auto-tag rules, Palettes, Icon palettes, Route palettes, Shortcuts | none | none |

`Shift`+letter runs the letter's command (`Shift+W` picks the Route Tool). On macOS `Ctrl`
is `Cmd` and `Alt` is `Option`.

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
| Hover window | Click a fold's row | Fold or unfold it |

**Erase**

| Held | Erases | Lit chips | Outline |
|---|---|---|---|
| nothing (`Ctrl` alone is ignored) | paint, with the tags its color brings | Paint | red |
| `Shift` (`Shift+Ctrl` the same) | the hex's own icons, with their tags | Icons | orange |
| `Alt` (`Shift+Alt` the same) | routes: click a whole route, drag for the sections crossed; hexes stay | Routes | none: the route lights up |
| `Ctrl+Alt` | paint and icons, with the tags they bring | Paint, Icons | bright red |
| `Ctrl+Shift+Alt` | everything on the hex, hand tags included, and every whole route touching it | all five | white |

## Conflicts with earlier decisions

Each earlier item Stage 10 changed is marked **Stage 10:** in `DECISIONS_TO_REVIEW.md`. By id:
- **Tools and keys:** S8-23, S9-43, S9-50, S9-53, S5-4, S9-4, S7-45; the Tag Stamp's S1-14,
  S7-46, S8-44 to S8-47, S9-2, S9-14; Select's S1-13.
- **Names:** S7-71, S8-13, S9-38, S9-49, S9-51.
- **Tags by hand and the checklist:** S7-33, S7-34, S7-52, S8-42, S8-43, S9-47.
- **Placeholders:** S5-19, S5-21, S3-1.
- **Route palettes and the Route Tool:** S3-1, S3-2, S9-41, S9-44, S9-46 to S9-49, S9-43.
- **Erase:** S1-11, S7-40 to S7-43, S8-48, S9-12, S9-38.
- **Hover window:** S1-24, S6-15.
- **Scales and panels:** S6-30, S7-97, S7-130, S8-1, S8-5, S8-72.
- **Themes:** S7-65, S9-59, S9-60, S9-63, S9-68; and two things no item named: Stage 1's
  fixed dark look is the theme Claude Classic, and the default look is Color No.
  216-190-216.
- **The launcher and files:** S9-1, S9-71.
- Within Stage 10: S10-31 (by 10.07), S10-61 (by 10.14), S10-66 (by 10.15).

## Tests changed

Tests of older behavior this stage changes, by step:
- **10.01:** test_shortcuts (defaults, fallback, stored key); test_stage7 ToolShortcutTest (a
  stand-in tool command); test_stage8 ToolKeysTest; test_stage9 Step901NameTest (the Tag
  Stamp wording test went), Step902ShortcutsTest (Stage 10's tables), Step917IconSetTest (no
  tag-chip-pin); test_gui_smoke; test_gui_stage4 test_4; test_gui_stage5 test_1;
  test_gui_stage7 7.10; test_gui_stage8 8.07, 8.11, 8.14, 8.99; test_gui_stage9 9.01, 9.02,
  9.03, 9.04, 9.06, 9.13, 9.15, 9.99.
- **10.02:** test_gui_stage5 test_1; test_gui_stage6 test_3, test_7; test_gui_stage7 7.18,
  7.19; test_gui_stage8 8.05, 8.07, 8.10; test_gui_stage9 9.02, 9.12 to 9.15; test_stage7
  LinkMarkerTest; test_stage8 ToolKeysTest; test_stage9 Step912PathsTest,
  Step914PathStylesTest.
- **10.03:** test_gui_smoke; test_gui_stage7 7.04, 7.11; test_gui_stage8 8.10;
  test_gui_stage9 9.14.
- **10.06:** test_stage9 Step912PathsTest, Step913PathDrawingTest.test_shapes,
  Step914PathStylesTest; test_gui_stage9 9.12, 9.13, 9.14.
- **10.07:** test_gui_stage9 9.14; test_gui_stage10 10.02, 10.06; test_stage10
  Step1002NamesTest.
- **10.08:** test_gui_stage9 9.13.
- **10.09:** test_gui_stage7 7.09; test_gui_stage8 8.12; test_gui_stage9 9.03; test_stage9
  Step903ToolbarTest.test_erase_chips, Step912PathsTest; test_stage10 Step1008ClickZoneTest.
- **10.10:** test_gui_smoke; test_gui_stage2 test_icons; test_gui_stage7 7.04, 7.05.
- **10.11:** test_gui_stage6 test_5_scales; test_gui_stage7 7.20 to 7.22, 7.26, 7.28;
  test_gui_stage8 8.01 and its restart test; test_gui_stage9 9.07; test_stage8
  PanelLayoutTest; tests/helpers.py.
- **10.13:** test_gui_stage8 8.14.
- **10.14:** test_gui_stage7 7.17; test_stage10 Step1013ThemesTest; test_gui_stage10 10.13,
  10.99.
- **10.15:** test_gui_stage10 10.14, 10.99.
- **10.16:** test_stage8 LauncherTest and test_stage9 Step920LauncherTest (they no longer
  name a stage); test_gui_stage10 10.14 (check boxes follow the theme).

## Menus with icon pictures, and windows with the tag checklist

Menus that list icons by name and now show each icon's picture (10.04):
- the Icons section's **Link icon to tag** menu: its first item, "The Icon Tool's icon
  (...)...", and the submenu of every icon palette (built in and yours);
- the icon editor's **Add icon** menu (every palette's submenu).

Annotate has no icon menu (its strip replaced it in 8.09), and the portal marker's shape
is a dropdown, which Tk can't give pictures.

Windows that use the tag checklist (10.03): Hex details (with New..., Child..., Rename...,
Edit..., Move..., Delete...), and, ticks only: **Link icon to tag**, the **swatch editor**
and the new-swatch editor, the **palette editor**'s "Tags of the selected swatch", the
**icon editor**'s Tags for palette icons and new ones, **New route style** and Edit route
style, and the Placeholder Names window's test hex. The auto-tag rules' conditions and
Find's filter keep their own pickers (they pick one tag, or filter).

## For the icon redesign

- **New id:** `stash-scales` (24 x 24, with its second state): the Scales section's stash
  symbol, a hexagon outline with a small solid hexagon inside.
- **Removed id:** `tag-chip-pin` (the Tag Stamp's strip went). Its PNGs are gone from the zip.
- **How icons follow themes** (10.13): the SVGs are drawn in Claude Classic's colors, as in
  Stage 9, and nothing in them is marked. When a PNG is loaded, `hexmap/ui/recolor.py`
  turns every pixel in one of Claude Classic's role colors into that role's color in the
  current theme (a mix of two role colors becomes the same mix of the theme's two), in pure
  Python, cached per file and theme. Air, Void and the app icon keep their colors.
  `dev-tools/build_ui_icons.py` and the swap (replace an SVG, run the script) work as
  before; draw a redesigned icon in Claude Classic's colors (the table in
  `assets/ui-icons/README.md`, "Themes") and it follows every theme. Tk's own check boxes
  and arrows are image elements that copy the current theme's pixels on every switch.

## Theme roles and the built-in themes

Sixteen roles (`hexmap/themes.py`; the editor shows the names in brackets). A theme gives
some; the rest are worked out (S10-57): toolbar = panels; map = background 25% toward
black; fields = panels 6% toward the text, buttons 9%; button hover = buttons 8% toward
the text; muted = text 45% toward the panels, disabled 70%; accent hover = accent 20%
toward white; text on the accent = white, or the background where that reads better;
warning = #ffb454; map-only tags = accent 32% toward white.

- `background` (Background): the window behind everything
- `map` (Map background): behind the hexes, the hex borders, Void
- `panels` (Panels), `toolbar` (Toolbar), `fields` (Fields), `buttons` (Buttons),
  `button_hover` (Button under the pointer), `borders` (Borders)
- `text` (Text), `muted` (Muted text), `disabled` (Disabled)
- `accent` (Accent), `accent_hover` (Accent under the pointer), `on_accent` (Text on the accent)
- `warning` (Warning), `map_tag` (Map-only tags)

The five main colors are background, panels, text, accent and borders.

| Theme | background | map | panels | toolbar | fields | buttons | button hover | borders | text | muted | disabled | accent | accent hover | on accent | warning | map tags |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Color No. 216-190-216 | #1c1a23 | #15141a | #25222e | #25222e | #312d3c | #393446 | #463f57 | #3f394f | #efecf6 | #ada6c0 | #625f6a | #b59cff | #c9b7ff | #1c1a23 | #ffb454 | #cdbcff |
| Claude Classic | #111318 | #0d0f13 | #1a1d24 | #1a1d24 | #252a33 | #2a303b | #363d4b | #2e3440 | #e6e9ef | #8b93a3 | #555c69 | #5b8cff | #7aa2ff | #ffffff | #ffb454 | #8fb3ff |
| Pink as Hell | #0f0d1a | #0b0a14 | #171427 | #171427 | #211c37 | #282241 | #383250 | #2f284e | #ece8fb | #9a92c4 | #575467 | #ff6ec7 | #ff8bd2 | #0f0d1a | #ffb454 | #ff9cd9 |
| Balaclavas Are Forever | #0d1020 | #0a0c18 | #141a2e | #141a2e | #1d2540 | #232c4b | #333b59 | #2a3457 | #e6ebfa | #8f9bc0 | #53596b | #5b9dff | #7cb1ff | #0d1020 | #ffb454 | #8fbcff |
| Waterlogged Lab Coat | #121820 | #0e1218 | #1a222c | #1a222c | #232e3a | #2a3644 | #394552 | #314050 | #e8f1f8 | #98abbd | #586069 | #8fd3ff | #a5dcff | #121820 | #ffb454 | #b3e1ff |
| The Value of Teamwork | #0b1516 | #081010 | #112021 | #112021 | #192d2f | #1e3638 | #2e4547 | #244043 | #e2f2f2 | #8bb0b1 | #505f60 | #46d0d4 | #6bd9dd | #0b1516 | #ffb454 | #81dfe2 |
| Mann Co. Orange | #16110e | #100d0a | #201914 | #201914 | #2c221c | #342821 | #433831 | #3d2f27 | #f3ebe4 | #b0a091 | #5f5852 | #d2693c | #db8763 | #16110e | #ffb454 | #e0997a |
| Team Spirit | #170c0f | #11090b | #211216 | #211216 | #2e1a1f | #361f25 | #452f35 | #40252c | #f6e8eb | #b8939b | #615256 | #e5484d | #ea6d71 | #170c0f | #ffb454 | #ed8386 |
| The Bitter Taste of Defeat and Lime | #121312 | #0e0e0e | #1a1c1a | #1a1c1a | #242724 | #2b2e2b | #3a3d3a | #333733 | #eceeec | #9ba09b | #595b59 | #b6f23a | #c5f561 | #121312 | #ffb454 | #cdf679 |
| A Distinctive Lack of Hue | #000000 | #000000 | #0a0a0a | #0a0a0a | #141414 | #1c1c1c | #2e2e2e | #5a5a5a | #ffffff | #c8c8c8 | #545454 | #ffd400 | #ffdd33 | #000000 | #ffb454 | #ffe252 |
| Peculiarly Drab Tincture | #1a1712 | #14110e | #24201a | #24201a | #302b23 | #38322a | #474138 | #423b31 | #f3ead9 | #b5a88e | #625d53 | #c9a86a | #d4b988 | #1a1712 | #ffb454 | #dac49a |
| A Mann's Mint | #0e1218 | #0a0e12 | #151b23 | #151b23 | #1d2530 | #232d39 | #333c48 | #2a3544 | #e6edf3 | #8fa0b3 | #545a61 | #3ee0a9 | #65e6ba | #0e1218 | #ffb454 | #7ceac5 |

Color No. 216-190-216 gives eleven roles as pitched; the ten others give the pitch
table's eight; Claude Classic gives all sixteen (Stage 9's). All pass the readability
limits as pitched (text at least 11.5:1, muted text at least 5.5:1), so no color was
changed (S10-65). What doesn't follow a theme: everything you paint (swatch, tag, route,
icon and portal marker colors), the map's own marks (the selection outline, Find's
highlight, the hover outline, Erase's colors), and exported images (S10-59).

## Known issues

- **The launcher is tested under Wine 9.0, not on Windows**: found on PATH with a dropped
  map, found in the registry, Python's error and the no-Python boxes (screenshots 30, 31).
- **Everything was tested on Linux** (Xvfb, no window manager), with DejaVu Sans. The
  panels' minimum widths (S10-56) were measured with that font; wider fonts need about
  15% more, which the 200 and 180 pixel minimums leave.
- **Alt+drag on Linux, AltGr on Windows** (10.09): many Linux desktops move the window on
  Alt+drag, so Erase's Alt+drag may not reach Hexplore there (Alt+click still works); on
  Windows, some keyboard layouts treat Ctrl+Alt as AltGr, so Erase's Ctrl+Alt may type
  instead.
- **Windows of their own keep their colors until opened again** after a theme switch
  (dialogs, Palettes, Route Palettes, Shortcuts, Help, the theme manager), as they keep
  their size after a monitor change (9.19).
- **Menus take the theme's colors only on Linux**: Windows and macOS draw their own.
- **The "▸" mark** (the palette or theme on show, in the managers) is a font glyph; under
  the test machine's fonts it drew with no width. Check it on Windows.
- **Without Pillow, text icons** (letters, numbers, symbols) show an empty square in the icon
  menus (10.04).
- **At 1280 pixels the Route Tool's strip shows about two styles** (S10-32); it scrolls,
  and Shift+wheel steps through all of them.
- **Hovering with the Route Tool, or Erase holding Alt,** is about 0.5 to 0.9 ms slower
  than Stage 9's hovering at 2,500 hexes (the route under the pointer lights up); a
  section folds about 0.7 ms slower (the panels fit their contents). Both are far inside
  the targets.
- Stage 9's known issues not touched here still apply: two monitors at different scales
  untested on Windows; the Move ghost is a checkerboard (S9-69); routes on other Scales
  stay as drawn when a Scale's size changes (S9-42); speed measured on Linux only; and
  Stage 7's and 8's parked issues (a floating pop-out shorter than its section cuts off;
  floating panels can overlap; Annotate's toolbar can't be stashed; pop-outs hide in
  Annotate and Showcase; tag icons repeat on small hexes; field values aren't inherited;
  the Layers counts are the base Scale's; the first use of a tag on a big map is slow;
  image layers mix approximately under a part-transparent Level; moving hexes moves only
  the Scale on screen).

## For the next stage

- **Route palettes** (`hexmap/route_palettes.py`, no tkinter) are built like swatch
  palettes: `RoutePalette(id, name, styles, scope)` holding `paths.PathStyle`s. A route
  still points at its style by id; `doc.path_style(sid)` finds it through an index over
  every palette (built in, yours, the map's). Every palette or style change is one undo
  step of the kind EDIT_PATH_STYLES (Paint only). Yours are saved by
  `storage.RoutePaletteFile`; maps carry copies under "route_palettes" and still write
  Stage 9's "path_styles". The palette on show is the app's setting `route_palette`; the
  Route Tool's row is `ui/path_tool.PathBar`, the manager `ui/path_styles.RoutePalettesWindow`.
  The click zone is `path_tool.click_zone`, the hit test `path_tool.route_at`, the lit
  outline `Renderer.light_route`.
- **The tag checklist** (`hexmap/ui/tag_checklist.py`): `TagChecklist` is the tree with tick
  boxes and Hex details' states; `TagPicker` is the ticks-only
  version for any window that gives a thing a set of tags: `TagPicker(parent, app,
  tags=(), on_change=None)`; `.value()` gives the ticked ids, and `on_change(tags)` runs
  after each tick for windows that apply each one. Use `TagPicker` for any new window.
  New tags come only from `TagPanel.new_tag` (a test checks it).
- **Themes** (`hexmap/themes.py`, no tkinter; `hexmap/ui/theme.py`): the current theme's
  colors are module values in `ui/theme.py` (`theme.PANEL`, `theme.FG`, `theme.ACCENT`...),
  set by `theme.use(t)`. **Read them when drawing** (`from . import theme`, then
  `theme.PANEL`), never import a color by value or read one at import time: a unit test
  parses every ui module for that. `app.set_theme(id)` draws the main window again through
  `_draw_again`, shared with `rescale`. The map's background is `renderer.bg`. Your themes
  are `storage.ThemeFile` (`user_data/themes.json`); the manager and editor are
  `ui/theme_editor.py`. A new interface color means a new role only if no role fits:
  add it to `ROLES` with its working-out rule.
- **The recolored icons** (`hexmap/ui/recolor.py`, `icon_images.use_colors`): icons are
  drawn in Claude Classic's colors; `recolor.ColorMap` maps them to the theme's; images
  are cached per file, scale, background and theme. A new icon needs nothing special if
  drawn in the set's colors; a new fixed-color icon goes in `recolor.FIXED`.
- **Side panels** (`hexmap/ui/fit.py`): `fit_panel` runs over both panels; labels and check
  boxes wrap to their room (`Wrap`), rows of buttons flow (`Flow`). A widget that fits
  itself sets `fits_itself = True`; a title beside buttons sets `wraps_in_row = True`. A new
  section is checked by test 10.12's `hidden_in`.
- **The hover window** (`ui/hover.py`): `app.hex_parts(h)` gives the parts,
  `app.hover_content(h)` the hover window's content; folds are `app.hover_folds`
  (setting `hover_folds`). The floating card sets only what changed: keep using its
  `_set`, `_at` and `_show` when adding items, so hovering stays light.
- **One-time updates** run at start and are recorded in the settings: `shortcut_updates`
  ("stage10-tool-keys"), `placeholder_updates` ("stage10-swatch"), `layout_updates`
  ("stage10-scales-section"), `theme_updates` ("stage10-default-theme").
- **Your user_data** in the zip is the one from GitHub (Stage 9's, untouched). Stage 10's
  one-time updates run on it the first time Hexplore starts: keys, the placeholder
  template, the Scales section in your panel order, and the default theme.

## Screenshots

`ai-docs/screenshots/stage-10/` (a 1280 x 800 window, Xvfb, DejaVu Sans, a demo map):
- `01-toolbar-1280-seven-tools.png`: the one-row toolbar at 1280 px with each of the seven tools.
- `02-erase-alt-route-lit.png`: Erase's legend with Alt held, the route under the pointer lit.
- `03-erase-ctrl-shift-alt.png`: Erase with Ctrl+Shift+Alt held: every chip lit, the white outline.
- `04-route-tool-strip.png` and `05-route-palette-dropdown.png`: the Route Tool's strip and its palette dropdown.
- `06-edit-route-palettes.png`: Edit > Route Palettes... with Underground Routes picked.
- `07-link-icon-to-tag-menu.png`: Link icon to tag's menu with icon pictures.
- `08-link-icon-to-tag-checklist.png`: Link icon to tag with the checklist.
- `09-quiet-tag-warning.png`: the quiet-tag warning.
- `10-hover-floating-fold-closed.png` and `11-hover-docked-fold-closed.png`: the hover window with Coordinates folded, floating and docked.
- `12-scales-section.png`: the Scales section with its Advanced fold open.
- `13-left-panel-minimum-width.png`: the left panel at its minimum width.
- `20-theme-01-...png` to `20-theme-12-...png`: the app in each of the twelve themes.
- `21-edit-themes.png`, `22-theme-editor.png`, `23-theme-editor-advanced-warning.png`: the theme manager, the editor, and the editor with Advanced open and the readability warning.
- `30-launcher-wine-python-error.png` and `31-launcher-wine-no-python.png`: the launcher's two message boxes under Wine.
