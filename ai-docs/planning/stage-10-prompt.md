# Developer Brief: Hexplore (the Hex Map app), Stage 10

## Your role and goal

You are a senior Python desktop developer continuing **Hexplore** (internally the Hex Map app, package `hexmap`), a tkinter map-making tool for worldbuilding, tabletop RPG hex crawls, and board or war game design. Stages 1 to 9 are built and handed off. Since Stage 9 the user has sent a long list of changes, recorded word for word with their answers in `claude/stage-10-future-list.md`, sections 1 to 14. This stage builds them:
- the Tag Tool goes, new tool keys, and new names for the tools (Swatches, Icons, Routes, Portals), with paths called **routes** and links called **portals** everywhere the user reads them;
- tags are made and put on hexes by hand only in Hex details and the Tags section; every other window ticks existing tags in the same checklist; a warning for tags nothing on the map shows;
- icon pictures in every menu that lists icons; a `{swatch}` placeholder so every swatch names its hexes;
- route palettes like the swatch palettes, with new built-in styles; a thicker click zone for routes;
- Erase becomes the only tool that removes routes, with new modifier keys;
- the hover window in a new order with folds; Scales as its own section; side panels that never hide anything;
- themes: View > Theme with twelve built-ins, a purple default, and a theme editor.

**Your session may end at any moment.** So the stage is cut into 16 small steps, 10.01 to 10.16. Each step ends with a working, tested app saved to the project, so that a new chat can carry on exactly where you stopped. Read "How to work" before anything else, and follow it on every step.

**No checkpoints.** Run straight through all 16 steps and hand back at the end, without stopping to wait for the user.

---

## How to work

### Starting or resuming

1. **Check for a progress note.** Open `claude/stage-10-progress.md` in the project attached to this chat.
   - If it doesn't exist, you are starting. Create it from the template below.
   - If it exists, you are resuming. It lists the steps already done; don't redo them.
2. **Get the Stage 9 code.** The user gives you only this brief. Follow section 2 of `claude/standing-rules.md`:
   1. If `hexmap-stage9.zip` is attached, use it.
   2. Otherwise ask the user for **read access to one folder**, `C:\Users\Paulo\Downloads\hexmap-stage9` (their unzipped Stage 9, on their PC "p3"), and copy it into your workspace. Don't change anything there. Its `user_data/` holds the user's own tag library, rules, palettes, path styles and settings: copy it too, and keep it in the zip you hand back, as Stage 9 did.
   3. If that isn't possible but this chat can attach GitHub repositories (an `add_repo` tool), the user's private repo `jpaulo2004/Hexplore` should hold Stage 9 (branch `main`, commit "Hexplore Stage 9"; clone `https://github.com/jpaulo2004/hexplore`, lowercase). Use it only if its tests match Stage 9's below.
   4. Only as a last resort, rebuild it from `claude/hexmap-stage9/` with its `how-to-unpack.md`. Project reads return the packed parts as chat text, which may not be savable as files. The icon PNGs are made again from their SVGs with `dev-tools/build_ui_icons.py`.
   - Then apply the patch of each finished step from `claude/hexmap-stage10/`, in order, with `git apply`.
3. **Run the tests.** The count must match the last one in the progress note. If you are just starting, it must match Stage 9's results: **483 passed with Pillow; 482 run with 16 skipped without** (the Pillow-only tests, and one that reads the built launcher with `pefile`), on Python 3.9 and 3.12.
4. **Use git locally.** Run `git init` and commit, so that each step is one diff. Keep `__pycache__/`, `*.pyc`, screenshots and the built exe out of commits (`.git/info/exclude`), as Stage 9 did.

### Each step

1. **Build only that step.** Don't start the next step's work.
2. **Test it.** Add or update tests for the step, then run the whole suite.
3. **Save the patch.** When everything passes, commit locally. Then save the step's diff as `claude/hexmap-stage10/step-10.NN.patch`.
   - Use `git diff --binary -U1` from the previous step: saving a file to the project needs it read whole first, and one read stops near 55 KB.
   - Split a patch bigger than about 50 KB into `step-10.NN.part-1.patch`, `part-2.patch`, ..., each starting with a header line that says which part it is. Check a split patch by applying its parts to the commit before it and comparing with the step's commit.
   - PNG files are binary: keep them out of the step patches, make them again from their sources with `dev-tools/build_ui_icons.py`, and say so in the progress note.
4. **Update the progress note.** Only after the patch is saved, add the step to the note. The note must never list a step whose patch isn't saved.
5. **If you can't finish,** don't save a half-done patch. Under "Notes for the next chat", write what you tried.
6. **Then go straight on** to the next step. If the user writes to you in the middle, deal with what they say as a sub-step (10.05a, 10.05b) with its own patch and note line, then carry on.

### The progress note: `claude/stage-10-progress.md`

Keep it short, using this template:

```
# Stage 10 progress
Base: Stage 9 (tests: N passed)

## Done
- 10.01 The Tag Tool goes; new tool keys. Patch: step-10.01.patch. Tests: N passed.
  Choices: S10-1 ..., S10-2 ...  Changes: S8-n (what changed)

## Next
- 10.02 The new names

## Notes for the next chat
- anything half-known: a bug you saw, a file to look at
```

- **Choices:** every choice you make that this brief doesn't settle gets a one-line `S10-n` entry under its step.
- **Changes:** list the ids of earlier decisions that a step changes.

These lines become the decisions log at the end.

### Only at the very end, after 10.16's launcher

Write the README, the hand-off and the decisions log. Don't write them during the steps. See "What to hand back".

---

## Read before writing code

- **The standing rules:** `claude/standing-rules.md`. All four sections apply: the launcher (10.16), where your starting code comes from, the rules every brief repeats (keyboard layouts and tool-scoped shortcuts, words, muted twins, same pickers everywhere, floating panels, side panels, themes, speed) and handing back one file.
- **The previous hand-off:** `claude/stage-9-handoff.md`, especially "For the next stage" (paths and `hexmap/paths.py`, path tags, the two terrain values, the image set and `icon_images.icon_image`, `smooth.hex_image`, display scale and `app.rescale`, tooltips in `ui/tips.py`, `widgets.Description`, `widgets.take_typing`, the settings Stage 9 added), its final shortcut table and its known issues.
- **The Stage 9 progress note:** `claude/stage-9-progress.md`. Its "Notes for the next chat" has practical tips (Pythons with uv, the four test runs under Xvfb, `resvg_py` for the icon script, screenshots with `dev-tools/shot.py`, keys Xvfb can't send, modal dialogs in GUI tests).
- **The decisions log:** `claude/decisions-to-review.md`.
- **The user's list, in their own words:** `claude/stage-10-future-list.md`, sections 1 to 14. This brief turns it into requirements; each step names the sections it comes from. Where the list and this brief differ, the brief wins. The list records several rounds of decisions; where a section is marked superseded or changed by a later one, the later one counts (section 2 is superseded by section 9; section 9's Erase table and section 10's buttons were changed by section 11).
- **The icon inventory:** `claude/system-icons.md`, with Stage 9's new ids in the Stage 9 hand-off ("For the icon redesign").

**Words in this brief.** It uses Stage 10's words. In Stage 9's code and documents the Swatch Tool is the Paintbrush, the Icon Tool is the Icon Stamp, the Route Tool is the Path tool, routes are paths, the Portal Tool is the Link tool, portals are links, and the Tag Tool is the Tag Stamp (`tags`, `brush.*`).

**Earlier decisions.** The user approved S1 to S5 earlier. Stage 6's to 9's decisions (S6-1 to S6-41, S7-1 to S7-133, S8-1 to S8-78, S9-1 to S9-72) haven't been reviewed: keep the ones this brief doesn't change. Several steps change earlier decisions on purpose (for example the tools and keys S8-23 and S9-2 to S9-4, the Tag Stamp's strip S8-44 to S8-47, Erase S7-40 to S7-43 and S8-48, the Path tool's erasing S9-44, path styles S9-41 and S9-46 to S9-49, the default placeholder template S5-19, the Scales list in Layers S6-30, the hover window's lines). When a step changes any earlier decision, put its id in the progress note.

## Constraints

- Everything in section 3 of `claude/standing-rules.md`:
  - the platform: Windows 11 with `py main.py` and the launcher, also macOS and Linux; Python 3.9 or newer; tkinter; Pillow optional at startup;
  - dark themes only, and generic shapes only;
  - no autosave, backups or recent files;
  - fog of war is parked;
  - simple on start-up;
  - floating panels for anything new; side panels never hide anything.
- **Keyboard:** the Orthodox layout with its Southpaw mirror (Stage 9, 9.02), with Stage 10's tool keys (10.01). **Every shortcut you add gets an Orthodox key and its Southpaw mirror,** and **belongs to its tool** (it works only while that tool is active, in its key scope, S7-45) unless it is useful everywhere: picking tools, modes, panning and zooming, view toggles, Levels and Scales, file and edit commands.
- **Words** (from 10.02 on): on the toolbar the tools are **Select, Swatches, Icons, Move, Erase, Routes, Portals**; everywhere else the user reads a tool's name they are **the Swatch Tool, the Icon Tool, the Route Tool, the Portal Tool**. Routes and portals everywhere the user reads them. Nothing the user sees says Paintbrush, Icon Stamp, Tag Stamp, Tag Tool, brush, path or link. Internal names (modules, map file keys, settings keys, tool and shortcut ids) stay, so old maps and settings open unchanged.
- **Muted twins:** Muted Terrain mirrors Terrain & Biomes, Muted Underground mirrors Underground, and from 10.05 Muted Overworld Routes mirrors Overworld Routes and Muted Underground Routes mirrors Underground Routes: the same contents, names, order and tags; only the colors differ.
- **Same pickers everywhere:** any window that gives something a set of tags uses Hex details' tag checklist (10.03); any menu that lists icons by name shows their pictures (10.04).
- **Tooltips, descriptions, text boxes:** every control you add gets a tooltip, kept on screen (9.05, `ui/tips.py`); any description you add is short and folds away (`widgets.Description`); any text box you add takes the typing at once (`widgets.take_typing`).
- **Themes** (from 10.13): any UI you add takes its colors from the current theme, never fixed colors.
- **Speed:** panning, zooming, hovering and painting stay inside the targets of standing rules section 3 (16 ms at 2,500 hexes, 33 ms at 10,000), and no slower than Stage 9. Measure with `dev-tools/perf10.py` (below). The route highlight under the pointer (10.08) and theme switching (10.13) must not slow hovering or panning.
- Only the main thread touches tkinter.
- Don't fix older known issues unless a step changes that code anyway. The user has parked them.
- Comment logic that isn't obvious. Leave no dead code: the Tag Tool's code, its strip and its icons go (10.01); the Route Tool's erasing code goes (10.08).
- **Old maps** from Stages 1 to 9 must open without errors and keep all their data, routes, path styles and portals included. The map file can stay version 2 with new keys; unknown keys must still ride along.
- **Levels and Scales:** everything per hex in this stage (routes, Erase's route keys, tags ticked in Hex details for many hexes) works on every Level and Scale, through the sheet API.
- **The user's settings** from Stage 9 must load without errors. Where a step changes something the user may have saved over, it says what happens.

---

## The steps

**Overview**

| Steps | Theme |
|---|---|
| 10.01 to 10.02 | The Tag Tool goes, new keys, new names |
| 10.03 to 10.04 | Tags and icons: one checklist, icon pictures in menus |
| 10.05 to 10.09 | Swatch names; routes: palettes, the Route Tool, Erase |
| 10.10 to 10.12 | The hover window and the side panels |
| 10.13 to 10.15 | Themes |
| 10.16 | The launcher, hand back, GitHub |

### 10.01 The Tag Tool goes; new tool keys; Select gathers hexes

From `claude/stage-10-future-list.md` sections 11 and 14.

**The Tag Tool (Stage 9's Tag Stamp) is removed:**
- its button in Paint's toolbar and Annotate's floating toolbar;
- its options row: the tag strip (`ui/tag_strip.py`), the + with "New tag...", the Add tag / Remove tag switch, and its Shift+wheel;
- its commands (Shift+W, Shift+S, Shift+A, Shift+D; Southpaw Shift+O, Shift+L, Shift+K, Shift+;) and their group in Edit > Shortcuts;
- its icon `tag-chip-pin` from the image set, and its tests;
- its settings `brush_pins` and `brush_recent` are no longer used: drop them or leave them, and log which.
- Picking a tag in the left Tags tree no longer picks a tool.

Tags still reach hexes by hand through Hex details (one hex, or every selected hex at once, as today, in Paint and Annotate), and on their own through swatches, icons, routes and rules.

**Select gathers hexes:** with the Select tool, **Ctrl+drag adds every hex the drag passes over to the selection**, so scattered hexes can be gathered and then tagged at once in Hex details. Check first what Ctrl+drag does with Select today (Ctrl+click toggles a hex and Ctrl+Shift+drag adds a box, S3), and log what you change. On macOS Ctrl is Cmd, as for the app's other Ctrl gestures.

**The tool keys** (Orthodox, with the Southpaw mirror in brackets):

| Tool | Stage 9 | Stage 10 |
|---|---|---|
| Select | `1` (`0`) | `1` (`0`) |
| Swatches | `2` (`9`) | `2` (`9`) |
| Icons | `3` (`8`) | `3` (`8`) |
| Tag Stamp | `4` (`7`) | removed |
| Move | `Q` (`P`) | **`4` (`7`)** |
| Erase | `W` (`O`) | **`Q` (`P`)** |
| Routes | `E` (`I`) | **`W` (`O`)** |
| Portals | `R` (`U`) | **`E` (`I`)** |

- `R` (Southpaw `U`) is free.
- The toolbar order is Select, Swatches, Icons, Move, Erase, Routes, Portals: seven tools. Check the one-row toolbar at 1280 px; the Swatch Tool's strip gets back the room it lost (S9-53). Log what it shows now.
- **The user's saved keys, once:** as Stage 9 did (S9-4, `shortcut_updates`), the first time Stage 10 starts, drop every saved key that equals Stage 9's default for its command, so it follows Stage 10's defaults, and drop saved keys of the removed commands. Keep every other key the user set. Record that this ran.
- Shift+W and the others are no longer tool commands. Log what Shift+letter does now (Stage 9's fallback, S5-4 and 9.02).

**Shortcuts belong to their tool** (section 14): check every existing shortcut against the rule in "Constraints". Don't move any unless this brief says so; list in the hand-off which are universal and which belong to a tool, and any you think should move.

### 10.02 The new names: Swatches, Icons, Routes, Portals

From section 1, and the "Words" rule.

| Stage 9 name | On the toolbar | Everywhere else |
|---|---|---|
| Paintbrush | **Swatches** | **the Swatch Tool** |
| Icon Stamp | **Icons** | **the Icon Tool** |
| Path | **Routes** | **the Route Tool** |
| Link | **Portals** | **the Portal Tool** |

- **Everywhere else** means every place the user reads a tool's name outside its toolbar button: tooltips, the tool hint, the status bar and Annotate's notes, Help > Controls, Edit > Shortcuts' groups, menus, messages, undo labels, the README. The left panel's **Icons** section keeps its name; that is why the tools say "Tool" there. For example, the Link icon to tag menu's first item becomes "The Icon Tool's icon (Equals sign)...".
- **Routes everywhere:** what Stage 9 calls paths are **routes** wherever the user reads them: route styles, the New route style window, Edit > Route Styles... (until 10.07 makes it Edit > Route Palettes...), the "route" badge on the tags they give (tooltip "From the route ..."), the hover window's "[route: ...]", undo labels ("Draw route", "Extend route", "Join routes", "Rename route", "Change route style"...), Help.
- **Portals everywhere:** what Stage 9 calls links are **portals** wherever the user reads them: Hex details' Links section becomes **Portals** and its Link... button **Portal...**, portal markers and the default portal marker (7.18), one-way and two-way portals, the dialog that makes them, the Erase legend's "& everything else" chip, the hover window and the Showcase card, the Move tool's line ("portals follow"). Word the verbs (Stage 9 says "linked") and log it.
- **Internal names stay**: modules (`paths.py`, `path_tool.py`, `link_tool.py`), map file keys (`paths`, `path_styles`, `links`), settings keys (`path_style`, `link_one_way`, `link_marker`), tool and shortcut ids.

### 10.03 One tag checklist; tags made only in Hex details and the Tags section

From sections 10 and 11.

**Where tags are made and put on hexes by hand:**
- **New tags are made only** in Hex details' Tags section and the left panel's Tags section (their New... and Child...).
- **Tags go on hexes by hand only** through Hex details.
- The auto-tag rules window can't make tags any more (S7-52: it picks existing ones). Check what else can make a tag today and log what you take away.

**One checklist.** Build one widget from Hex details' tag checklist (the tag tree with tick boxes, folding branches, the same looks and states; S7-48) and use it **in every window that gives something a set of tags**:
- **Link icon to tag** (8.10), replacing its flat list of tag paths;
- the swatch editor's and the palette editor's tags (S7's shared "Add tag");
- the icon editor's Tags area (S8-43);
- the New route style window's Tags (9.14);
- any later window that gives a thing several tags.

In those windows it is **ticks only**: no New..., Child..., Rename..., Edit..., Move... or Delete..., and no right-click menu for them. A short line says where new tags are made ("New tags are made in Hex details or the Tags section"). The ticks apply on OK; Cancel leaves the thing as it was. The built-in note in Link icon to tag ("OK first makes an editable copy...") stays. Only Hex details and the Tags section keep the six buttons.

Places that pick **one** tag (auto-tag rule conditions) and the Find filter keep their own pickers.

**A warning for quiet tags.** When the user makes a tag (in Hex details or the Tags section) that nothing on the map shows or uses (no look: color, photo or icon; no Elevation, Obstructed View? or movement cost), show a warning:
- the tag won't show on the map;
- its hexes can be found with Find's tag filter, the hover window and Hex details;
- **Give it a look...** opens the tag editor's Advanced section; **OK** carries on.
- It has "Don't ask again" (`app.confirm`, S8-12; Help > Show Warnings Again brings it back).

Choose the wording and exactly which properties count, and log them.

### 10.04 Icon pictures in every icon menu

From section 10.

- **Every menu that lists icons by name shows each icon's picture to the left of its name**: the Link icon to tag menu's palette submenus (Shapes, Arrows, Monochrome, Letters & Numbers, Symbols, and the user's own) and its first item, Annotate's icon menu, and any other menu that names icons. Find them all and list them in the hand-off.
- The pictures are small (about the text's height, 16 px at 100% display scale, `app.px`), drawn smooth like the strip's thumbnails (9.17), and made once per palette and kept, so menus open as fast as today. Tk menu items take an image with `compound="left"`.

### 10.05 Every swatch names its hexes

From section 5. The default placeholder template is `{biome:3} | {biome:2} | Hex` (S5-19), so names come from tags under "biome"; Stage 9 put the cave tags under a new top-level "underground" (S9-35), so cave hexes show "Hex".

- **A new placeholder, `{swatch}`:** the name of the swatch the hex is painted with, in any palette, built-in or the user's own, Air and Void included. A hex with no swatch (a Custom... color, or no paint) gives nothing, so the template's next alternative is used.
- **The default template becomes `{biome:3} | {biome:2} | {swatch} | Hex`**, so overworld hexes keep today's names and every other swatch names its hexes.
- **The user's saved template** (`settings.json`, `placeholder`), once: if it is Stage 9's default, it becomes the new default; if the user changed it, add `{swatch}` before its last plain-text alternative, or leave it, and log which. Maps with their own template (`map.json`) are left as they are.
- The Placeholder Names window's syntax help, errors and live example know `{swatch}`. Title Case applies as for tag names.
- Decide whether Find matches names that come from `{swatch}` (S5-21 matches only names from tags), and log it.
- Placeholders show wherever names show: the hover window, the Showcase card, window titles, Find.

### 10.06 Route palettes: the model and the built-ins

From section 3. Stage 9's route styles (`hexmap/paths.py`, `user_data/path_styles.json`, S9-41, S9-46 to S9-49) become **route palettes**, built the way swatch palettes are (`palettes.py`).

- **A route palette** has an id, a name and an ordered list of route styles. A style is Stage 9's: name, color, width (a share of a hex), line (Solid, Dashed, Wavy), shape (Gently curved, Straight), border (on or off, with its color), placement (Between hexes or Through hexes), tags.
- **Built-in palettes are read-only** (S3-1). The user's own palettes are kept for every map in `user_data/` (as palettes are), and maps carry copies of the palettes their routes use (S3-2), so a map opened elsewhere draws the same. Routes keep pointing at their style; choose how a style is found when its palette is missing (as for swatches), and log it.
- **The user's Stage 9 styles** (`user_data/path_styles.json`) move once into a palette of their own (for example "My Routes", as Stage 8 put old icon presets in "My icons"). Routes already drawn keep their looks. Maps carrying Stage 9 style copies (`path_styles`) still open and draw the same. Log what you do.
- **The four built-ins**, in this order, with **Overworld Routes** picked to start:
  1. **Overworld Routes**
  2. **Muted Overworld Routes**
  3. **Underground Routes**
  4. **Muted Underground Routes**
- **Each muted palette mirrors its twin** (standing rules section 3): the same styles, names, order, tags, widths, lines, shapes, borders and placements; only the colors differ.
- **Overworld Routes** (and its muted mirror):

| Style | Look | Placement |
|---|---|---|
| River, Stream, Road, Trail | Stage 9's four, as they are (S9-41) | Between hexes |
| Canal | a straight blue line | Between hexes |
| Sea route | a dashed pale line | Through hexes (across sea hexes) |
| Wall | thick dark grey, straight | Between hexes |

- **Underground Routes** (and its muted mirror):

| Style | Look | Placement |
|---|---|---|
| Underground river | dark teal, wavy | Between hexes |
| Tunnel | grey-brown with a border | Through hexes |
| Mine track | dashed, straight | Through hexes |
| Crawlway | a thin dashed squeeze | Through hexes |
| Rope bridge | dashed tan, straight, over a chasm | Through hexes (the user's pitch gave no placement; you may change it and log it) |
| Collapsed passage | dashed grey (blocked) | Through hexes |

- **No built-in style gives tags** (the user's answer; as S9-41). The user's own copies can have tags.
- Choose the exact colors and widths to sit with Stage 9's four (S9-41), the muted ones in the spirit of Muted Terrain and Muted Underground (9.09, 9.11), and log them.
- Every change to a palette or style is one undo step, Paint only (as palette editing, S4-17), with the edit kind Stage 9 used for styles (S9-46) or a new one; log which.

### 10.07 Route palettes in the toolbar, and the manager

From section 3.

- **The Route Tool's options row** works like the Swatch Tool's: a **route palette dropdown**, the strip of that palette's styles with the + hexagon at the end, then a divider and Stage 9's **Between hexes / Through hexes** switch.
- **The route palette and the swatch palette are picked separately** (the user's answer): choosing Muted Terrain doesn't change the route palette. The palette on show is remembered in the settings.
- **The + on a built-in palette's strip** offers an editable copy first (8.08), then opens **New route style** on the copy; on the user's own palette it opens New route style directly. OK adds the style at the end of that palette's strip and picks it.
- **Right-click a style** in the strip: Edit style..., Rename..., Delete (Delete asks when routes use it, as S9-48; greyed for built-ins).
- **Edit > Route Palettes...** replaces Edit > Path Styles...: a manager like Edit > Palettes, to make, rename, duplicate, reorder and delete palettes, and add, edit, reorder and remove the styles in them. Built-in palettes show read-only. It closes when leaving Paint, as Stage 9's did.
- **Shift+wheel** steps through the strip of the palette on show (9.04).
- Making and editing route palettes is Paint only; drawing routes works in Paint and Annotate. Annotate's floating toolbar shows the dropdown and strip too.

### 10.08 The Route Tool only draws; a thicker click zone

From sections 2 (the control table), 4 and 9.

**The Route Tool loses every way of erasing:** Shift+drag (cut) and Delete in a route's right-click menu go. Its right-click menu keeps the route's name, Rename... and Change style. Going back over the last point while drawing still takes it off (that is part of drawing). Deleting a Level or a Scale still deletes its routes (S9-42); deleting a style still asks (S9-48). The Route Tool's controls after this step are listed in section 2 of the future list ("Every Route Tool control after Stage 10").

**A thicker click zone:**
- A route counts as under the pointer within **a quarter of a hex** of its line on each side (measured from the line's edge), **never less than 10 px** at 100% display scale (`app.px`). Stage 9's was about 6 px (S9-44).
- It is used by everything that picks a route: Erase's Alt+click and Alt+drag (10.09), the Route Tool's right-click, and starting a drag on a route's end to extend it.
- **The route under the pointer lights up** (a light outline round its line) while the Route Tool is active. Where two routes' zones overlap, the nearer line wins.
- The hover test looks only at routes near the pointer: keep hovering and panning as fast as Stage 9, with 300 routes on the map (perf10).

### 10.09 Erase: routes on Alt, and new keys

From sections 9 and 11. **Routes are erased only with Erase.**

| Held | Erases | Lit chips |
|---|---|---|
| nothing (Ctrl is ignored) | paint, with the tags its color brings | Paint |
| Shift (Shift+Ctrl acts the same) | the hex's own icons, with the tags they bring | Icons |
| **Alt** (Shift+Alt acts the same) | **routes**: Alt+click on a route deletes the whole route; Alt+drag deletes only the sections it touches. Hexes are left alone. | **Routes** (new chip) |
| **Ctrl+Alt** | **paint and icons**, with the tags they bring (name, notes and hand-added tags stay) | Paint, Icons |
| **Ctrl+Shift+Alt** | **everything** on the hex (the old Ctrl+Alt, S7-42), hand-added tags included, **and every whole route that touches an erased hex** | all five |

- **Tags in Erase:** tags the user added by hand go only with "everything". Tags that depend on something else go with it: a color's tags with its paint, an icon's with the icon, a route's with the route. Stage 7's Ctrl (tags), Shift+Ctrl (icons and tags) and Ctrl+click on a small hex's inherited tags (S7-41) go.
- **Alt+click vs Alt+drag:** a press and release on one spot (within a drag threshold you choose and log) is a click and deletes the whole route under the pointer. Anything longer is a drag: it marks, in the erase color, every section whose line is within the click zone (10.08) of the drag's track, and deletes them on release, splitting a route where a middle part goes (as S9-38's cut does). Esc cancels a drag. Each is one undo step ("Delete route", "Erase route sections").
- **With Alt held**, Erase shows no hex outline: the route under the pointer lights up in the erase color instead; nothing lights where no route is near.
- **Ctrl+Shift+Alt and routes:** "touches" means what route tags use (S9-39, `doc.paths_at`): a Through route touches the hexes it passes through, a Between route the hexes on both sides of its edges. Every such route of an erased hex goes whole, in the stroke's one undo step.
- **Alt+click doesn't dive** with Erase (S7-09 already).
- **The legend** (9.03's one row): the chips **Paint, Icons, Tags, Routes, & everything else** (the Tags chip lights only with Ctrl+Shift+Alt, with a tooltip saying tags a color, icon or route brings go with it), then the keys line, shortened to fit 1280 px, for example "Shift: icons  Alt: routes (click whole, drag sections)" and "Ctrl+Alt: paint and icons  Ctrl+Shift+Alt: everything". The chips follow the keys as they go down and up (8.12), in Paint's toolbar and Annotate's.
- **The hover outline's colors** (S7-43) follow the new keys: Ctrl's lilac and Shift+Ctrl's pink go; choose Ctrl+Alt's and log it; Ctrl+Shift+Alt keeps white.
- Erasing routes works where drawing them does (Paint and Annotate), never in Showcase. On macOS Alt is Option and Ctrl is Cmd. Southpaw needs no mirror: modifiers sit on both sides of most keyboards.
- **Known risks** to write under known issues: many Linux desktops move the window on Alt+drag, so Alt+drag may not reach the app there; on Windows, Ctrl+Alt is AltGr on some keyboard layouts.

### 10.10 The hover window: a new order, and folds

From section 6.

**Top to bottom:**
1. **The name** (a placeholder in muted italic, as now).
2. **The hex's notes**, directly under the name (shortened as now), then the attachment line.
3. **▸ Coordinates**: the coordinates line.
4. **▸ Tags & Fields**: the tag lines (with "[from World]", "[icon: ...]" and "[route: ...]" as now), then **Elevation** and **Obstructed View?**, then every other field. The "+N more" limits stay.
5. **▸ Icons**, at the bottom: the icons line.

- Coordinates, Tags & Fields and Icons each **fold separately** with a triangle (the image set's chevrons); a folded one shows **just its title**, with no count or summary.
- Folds are remembered in the settings, and are the same in the floating hover window (drawn on the map canvas, `hover.py`) and the docked one (8.03, `HoverPanel`).
- A click on a fold row folds it; it never reaches the map or the current tool.
- Anything else the hover window shows today (for example the paint line) goes where it fits best; log where.
- The Showcase card keeps its own layout.

### 10.11 Scales as its own section; Overlays unstashes into the left panel

From sections 7 and 12.

**Scales:**
- **Scales** becomes its own left-panel section, right after **Layers**, open by default. It takes the Scales list, Rename..., Size..., Add larger, Add smaller, Remove largest, Remove smallest, the "Alt+click a hex to see it at the next smaller Scale." description and the Advanced fold (S6-30, 7.20 to 7.22).
- It has its own header, stash and pop-out buttons, and a stash symbol of its own: a new icon id in `assets/ui-icons/` (list it in the hand-off).
- **Layers** keeps the Levels and the image layers.
- The user's saved section order gets Scales after Layers once; after that, their own arrangement is kept. View > Reset Panel Layout includes it.
- **The Advanced fold's header says just "Advanced"**, whether "Show the big hexes around" is on or off: no summary after it (the user, about a screenshot: "just shorten it to 'Advanced'... we're just trying to declutter here").

**Unstashing:** unstashing a left-panel section always puts it back in its place in the left panel, never as a floating pop-out; it floats only when the user presses its pop-out button (S7-127). The user saw **Overlays on selected hex** pop out over the map when unstashed. Find why, fix it for every section (check Find and Tag priority, which also start stashed, 8.01), and log the cause.

### 10.12 Side panels never hide anything

From section 13.

- At any width the divider allows (8.02), **every piece of information and every button in both side panels stays reachable**: nothing cut off at the edge, hidden behind another control or pushed out of the panel. Text wraps; a row of buttons may wrap onto a second line, keeping its order.
- Each panel gets a **minimum width**, the narrowest at which that holds for every section: Find, View, Overlays, Layers, Scales, Grid, Icons, Tags, Tag priority, the docked hover window; and Hex details' sections, including the tag checklist with its six buttons. The divider stops there; the main window's own minimum grows if it must. Log the widths.
- **A GUI test** drags each divider to its minimum and checks that every widget of every section lies inside the panel's visible width.
- Pop-outs keep their parked known issue (a floating pop-out shorter than its section cuts off).

### 10.13 Themes: the engine, and Claude Classic

From section 8. This step makes the look switchable; 10.14 adds the themes and the menu, 10.15 the editor.

- **A theme** is a named set of colors for every role the interface uses. Today they are constants in `hexmap/ui/theme.py` (`BG`, `PANEL`, `TOOLBAR`, `FIELD`, `BUTTON`, `BUTTON_HOVER`, `BORDER`, `MUTED`, `DISABLED`, `ACCENT`, `ACCENT_HOVER`, `WARNING`, `MAP_TAG`, the white text on the accent) and `hexmap/colors.py` (`FG`), plus the map's background behind the hexes. List every role in the hand-off.
- **Claude Classic** is Stage 9's look exactly, as a theme.
- **Every color of the interface comes from the current theme.** Constants imported by value (`from .theme import ACCENT`) don't follow a switch: route every use through the current theme. Nothing the user paints changes: swatch, tag, route and icon colors on the map stay as they are. Decide what the map's own marks (the selection outline, Find's highlight, the hover outline) use, keep them readable on every theme, and log it.
- **What a theme colors:** panels, toolbar, buttons and every ttk widget, menus where Tk allows, dialogs, the hover window, the stash tray, and **the map's background behind the hexes** (so hex borders show in the theme's background).
- **Switching** redraws the main window at once, the way a monitor change does (`app.rescale`, `_build_window`, `_refresh_window`), keeping the view, layout, mode, selection and search. Windows of their own may keep the old colors until opened again (as Stage 9's known issue for scale); log what you do.
- **The interface icons follow the theme.** The image set (9.17) is drawn in Claude Classic's colors and flattened onto known backgrounds; with other themes, the icons drawn in theme colors (the muted grey, the accent, text) must take that theme's colors, the user's own themes included, and flattening must use the theme's backgrounds. Choose how (for example marking theme colors in the SVGs and recoloring when the PNGs are loaded, in pure Python, cached), keep `dev-tools/build_ui_icons.py` and the redesign swap (replace an SVG, run the script) working, and log it in `assets/ui-icons/README.md` and the hand-off. Fixed-color icons (Air and Void, the app icon) stay as they are.
- Keep Stage 9's speed: measure a pan step, a strip redraw and a theme switch (perf10).

### 10.14 Twelve built-in themes, View > Theme, and the default

From section 8.

- **View > Theme** lists the built-in themes, then the user's own (10.15), with a mark on the current one, and **Edit Themes...** at the end. Picking one switches at once and is remembered in the settings. It works in Paint and Annotate (Showcase has no menu bar).
- **The twelve built-ins, in this order**, named after Team Fortress 2 paints (the user's choice), except Claude Classic:
  1. **Color No. 216-190-216** (the default)
  2. **Claude Classic** (10.13)
  3. Pink as Hell
  4. Balaclavas Are Forever
  5. Waterlogged Lab Coat
  6. The Value of Teamwork
  7. Mann Co. Orange
  8. Team Spirit
  9. The Bitter Taste of Defeat and Lime
  10. A Distinctive Lack of Hue
  11. Peculiarly Drab Tincture
  12. A Mann's Mint
- **Their colors** are in `claude/stage-10-future-list.md` section 8:
  - Color No. 216-190-216 (pitched as Lavender fog): background `#1c1a23`, panels `#25222e`, fields `#312d3c`, buttons `#393446`, button hover `#463f57`, borders `#3f394f`, text `#efecf6`, muted text `#ada6c0`, accent `#b59cff`, accent hover `#c9b7ff`, text on the accent `#1c1a23`.
  - The other ten: the table "The 30 pitched schemes", the rows marked **built in** (background, panels, fields, buttons, borders, text, muted text, accent), under their pitch names (Nebula, Midnight navy, Glacier, Deep teal, Rust, Crimson, Charcoal and lime, High contrast, Parchment night, Aurora; the table "Names from Team Fortress 2's paints" maps them to the names above).
  - Work out the roles a theme doesn't list (button hover, disabled, accent hover, text on the accent, warning, map-only tag color, toolbar, map background) as the editor will (10.15), and log the values.
  - **Text on the accent** is dark where the accent is light (Color No. 216-190-216, A Distinctive Lack of Hue, The Bitter Taste of Defeat and Lime, Waterlogged Lab Coat, A Mann's Mint, Peculiarly Drab Tincture, and any other where it reads better).
- **Readable in every built-in:** text on panels and fields at least 4.5:1 contrast, muted text at least 3:1; adjust a pitched color slightly if it fails, and log it.
- **Color No. 216-190-216 is the default** for new users and, once, for the user's own settings (their look was Claude Classic). Record that this ran, as the other one-time updates do.
- Built-in themes are read-only.

### 10.15 The theme editor

From section 8.

- **View > Theme > Edit Themes...** opens a manager like Edit > Palettes: **New..., Duplicate, Rename..., Delete, Use**; built-in themes show read-only, and editing one offers an editable copy ("... (copy)"), as 8.08.
- **The theme editor** (centered, 8.04) holds:
  - **Name**;
  - **five main colors: Background, Panels, Text, Accent, Borders**, each with Choose...; the other roles are worked out from them;
  - an **Advanced** fold listing every role, each with Choose... and a way back to "worked out";
  - a **live preview**: a small sketch of the app in the theme (the toolbar with a picked tool, a panel with a section header, a ticked checkbox, a text box and a button, the map with a few hexes, a selected hex and the hover window), redrawn as colors change;
  - Cancel and OK. OK saves the theme and uses it.
- Warn (without blocking) when text would be hard to read (the contrast limits in 10.14).
- **Storage:** the user's themes are kept in `user_data/` (for example `themes.json`) for every map; maps don't carry themes. Themes are settings, not undo steps.
- Text boxes take the typing (9.08); every control has a tooltip; descriptions fold.

### 10.16 The launcher, hand back, and GitHub

**The launcher:** rebuild `Click here to start.exe` as section 1 of `claude/standing-rules.md` describes (with Stage 9's names: Hexplore, the log at `%TEMP%\Hexplore.log`, the seven-size icon), with version information that names **Stage 10**. Check it is a 64-bit Windows program with the GUI subsystem. If Wine is available, test it with a stand-in pythonw (`launcher/wine-test/`); if not, write "the launcher is untested on Windows" under known issues.

**Then hand back:** see below.

**Then push to GitHub**, after the zip is sent and the project is saved. The user's private repository is **`jpaulo2004/Hexplore`**.
- If this chat can attach GitHub repositories (an `add_repo` tool: owner `jpaulo2004`, repo `Hexplore`, push access), clone `https://github.com/jpaulo2004/hexplore`. Keep the remote URL **lowercase**: the mixed-case URL broke fetching. The branch is `main`.
- Replace everything except `ai-docs/planning/` with the Stage 10 folder (exactly what the zip holds, `user_data/` included).
- Commit with the author `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>` and the message "Hexplore Stage 10", and push.
- **If you can't attach or push, say so in your last reply**: the director chat will push it. Never ask the user for a password or token.

---

## Parked (do not build)

These are in `claude/parked-tasks.md` and the user's checklist:
- **The fog of war itself** and everything around it: the party token, sight (Elevation and Obstructed View? are its foundation, built in Stage 9), player and DM roles, lighting, beacons, internet play and online hosting, character roles.
- **Smooth map edges** (smoothing plan C1 and C2): they cost speed.
- Placeholders that combine several tag categories; calculated fields.
- Starter tags on built-in routes (the user said none for now).
- Stage 7's, 8's and 9's known issues, unless a step changes that code anyway.

## Testing

- **Every step:** the whole suite passes, with new tests for the step: unit tests where possible, GUI tests where needed. Put them in `tests/test_stage10.py` (a class per step) and `tests/test_gui_stage10.py` (one GUI test per step, in order).
- **Worth a unit test in particular:**
  - **the one-time updates:** saved keys equal to Stage 9's defaults follow Stage 10's and others stay; the Tag Tool's saved keys go; Stage 9's path styles move into the user's route palette once; the placeholder template gets `{swatch}` once; the default theme is set once;
  - **the tool keys** in both layouts, and Shift+letter after the Tag Tool's commands are gone;
  - **Select's Ctrl+drag** adds every hex passed over;
  - **tags by hand:** the rules window and the tag windows can't make tags; the checklist's ticks apply on OK and Cancel changes nothing; the quiet-tag warning and its Don't ask again;
  - **`{swatch}`:** every built-in palette's swatches name their hexes, Air and Void included; a Custom... color falls through; overworld names unchanged;
  - **route palettes:** the four built-ins (styles, order, placements, muted twins equal but for colors), the user's own, maps carrying copies, old maps with Stage 9 styles;
  - **the click zone:** a quarter of a hex at close zoom, 10 px at far zoom, the nearer route winning;
  - **Erase:** every row of the table in 10.09, Alt+click and Alt+drag on Between and Through routes, splitting, Ctrl+Shift+Alt taking touching routes whole, dependent tags going with their source, on Levels and Scales, undo;
  - **the hover window:** the order and each fold, kept after a restart, floating and docked;
  - **themes:** every role comes from the current theme (no fixed colors left in the main window after a switch), the contrast limits for every built-in, the editor's worked-out roles, saving and loading the user's themes, the icons recolored.
- **At the end:**
  - Run on Python 3.9 and 3.12, with and without Pillow.
  - Take screenshots of every new or changed screen in `ai-docs/screenshots/stage-10/` and list them in the hand-off. Include:
    - the one-row toolbar at 1280 px with each of the seven tools;
    - Erase's legend with Alt held, a route lit, and Ctrl+Shift+Alt held;
    - the Route Tool's palette dropdown and strip, and Edit > Route Palettes...;
    - Link icon to tag with the checklist, and its menu with icon pictures;
    - the quiet-tag warning;
    - the hover window with a fold closed, floating and docked;
    - the Scales section, and the left panel at its minimum width;
    - the app in each of the twelve themes, and the theme editor.
  - **A performance check** with `dev-tools/perf9.py`, copied to `perf10.py` with rows added. Run it against Stage 9 on the same machine, at 2,500 and 10,000 hexes:
    - a pan step, and painting one hex;
    - hovering with the Route Tool and with Erase holding Alt, with 300 routes on the map;
    - a toolbar strip redraw, and a panel redraw, in Claude Classic and Color No. 216-190-216;
    - a theme switch.
- **Tests of old behavior:** update the tests that check behavior this stage changes, and list each one in the hand-off. These include:
  - the Tag Stamp and its strip, keys and wording;
  - the tool keys and toolbar order;
  - the Path tool's Shift+drag and right-click Delete, path styles and Edit > Path Styles...;
  - Erase's modes and legend;
  - the default placeholder template;
  - the Layers section's Scales list;
  - the hover window's lines;
  - the fixed theme colors.

## What to hand back (after 10.16's launcher)

Follow section 4 of `claude/standing-rules.md`: **the user gets one file**, and everything else goes in the project.

1. **The one file for the user:** `hexmap-stage10.zip`. It holds the complete folder, with `Click here to start.exe` at the top next to `main.py`, and `README.md`, `ai-docs/handoffs/stage-10-handoff.md` and `DECISIONS_TO_REVIEW.md` inside. Keep the name `hexmap-stage10` for the zip and the project paths. Send nothing else as a file.
2. `ai-docs/handoffs/stage-10-handoff.md` (in the zip, and in the project as `claude/stage-10-handoff.md`), covering:
   - what each step built;
   - test results and the performance table, against Stage 9;
   - a plain-language checklist for trying everything, starting with double-clicking the launcher;
   - the final shortcut table, Orthodox and Southpaw, with the mouse gestures of every tool (Erase's table included), and which shortcuts are universal and which belong to a tool (10.01);
   - conflicts with earlier decisions, by id;
   - the tests you changed;
   - the menus that now show icon pictures (10.04), and the windows that now use the tag checklist (10.03);
   - **for the icon redesign:** new and removed icon ids, and how the icons follow themes;
   - every theme role and each built-in theme's values (10.13, 10.14);
   - known issues;
   - "For the next stage": how route palettes, the tag checklist widget, themes and the recolored icons fit together;
   - "Where everything is": the project paths in item 5.
3. `DECISIONS_TO_REVIEW.md` (in the zip, and in the project as `claude/decisions-to-review.md`): add the S10 items from the progress note, and mark which earlier decisions Stage 10 changed.
4. `README.md` (in the zip), updated with:
   - getting started, as Stage 9's: double-click `Click here to start.exe`, with the "Windows protected your PC" note (More info, then Run anyway); `py main.py` and `python3 main.py` still work;
   - the seven tools and their keys, Orthodox and Southpaw; Select's Ctrl+drag;
   - tagging hexes in Hex details, and the tag checklist;
   - routes and route palettes; Erase's keys, routes included;
   - the hover window's folds; the Scales section;
   - themes and the theme editor.
5. Save to the project:
   - `claude/stage-10-handoff.md`;
   - the updated `claude/decisions-to-review.md`;
   - a full Stage 10 bundle under `claude/hexmap-stage10/`: the edits to the Stage 9 folder, the new files as text and a manifest, with a `how-to-unpack.md` that says how the binary files are handled (the launcher, standing rules section 1, and the icon PNGs, made again from their SVGs with `dev-tools/build_ui_icons.py`).

   Once the bundle is saved and checked, **delete the Stage 10 step patches** (`claude/hexmap-stage10/step-10.*`), as standing rules section 4 says. Mark the progress note "Stage 10 complete".
6. Push to GitHub (10.16).
7. In your last reply, say in a few lines what the zip is, where the hand-off and decisions are in the project, and whether the GitHub push worked. Then stop.

## Questions

Don't ask any. The only thing you ask the user for is read access to the Stage 9 folder at the start. When something isn't covered, make the sensible choice, log it as an S10 item in the progress note, and carry on.
