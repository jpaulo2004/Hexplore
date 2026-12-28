# Developer Brief: Hexplore (the Hex Map app), Stage 9

## Your role and goal

You are a senior Python desktop developer continuing the Hex Map app, which the user is renaming **Hexplore** in this stage. It is a tkinter map-making tool for worldbuilding, tabletop RPG hex crawls, and board or war game design. Stages 1 to 8 are built and handed off. Since Stage 8 the user has sent a long list of changes, all recorded word for word in `claude/stage-9-future-list.md`. This stage builds them:
- the new name;
- the user's own shortcuts as the defaults, with a mirrored layout for left-handed mouse users;
- a one-row toolbar;
- Path and Link tools;
- tooltips everywhere, kept on screen;
- tidier descriptions, and text boxes that take the typing at once;
- new and removed terrain swatches with Elevation and Obstructed View?, and two Underground palettes;
- hex borders in every mode;
- a smoother look.

**Your session may end at any moment.** So the stage is cut into 20 small steps, 9.01 to 9.20. Each step ends with a working, tested app saved to the project, so that a new chat can carry on exactly where you stopped. Read "How to work" before anything else, and follow it on every step.

**No checkpoints.** Run straight through all 20 steps and hand back at the end, without stopping to wait for the user.

---

## How to work

### Starting or resuming

1. **Check for a progress note.** Open `claude/stage-9-progress.md` in the project attached to this chat.
   - If it doesn't exist, you are starting. Create it from the template below.
   - If it exists, you are resuming. It lists the steps already done; don't redo them.
2. **Get the Stage 8 code.** The user gives you only this brief. Follow section 2 of `claude/standing-rules.md`:
   1. If `hexmap-stage8.zip` is attached, use it.
   2. Otherwise ask the user for **read access to one folder**, `C:\Users\Paulo\Downloads\hexmap-stage8` (their unzipped Stage 8, on their PC "p3"), and copy it into your workspace. Don't change anything there. Its `user_data/` holds the user's own tag library, rules, palettes and settings: copy it too, and keep it in the zip you hand back, as Stage 8 did.
   3. Only as a last resort, rebuild it from `claude/hexmap-stage8/` with its `how-to-unpack.md`. Project reads return the packed parts as chat text, which may not be savable as files.
   - Then apply the patch of each finished step from `claude/hexmap-stage9/`, in order, with `git apply`.
3. **Run the tests.** The count must match the last one in the progress note. If you are just starting, it must match Stage 8's results: 409 passed with Pillow (on Python 3.9, 1 skipped because pefile isn't installed), or 408 run with 14 skipped without Pillow.
4. **Use git locally.** Run `git init` and commit, so that each step is one diff. Keep `__pycache__/` and screenshots out of commits (`.git/info/exclude`), as Stage 8 did.

### Each step

1. **Build only that step.** Don't start the next step's work.
2. **Test it.** Add or update tests for the step, then run the whole suite.
3. **Save the patch.** When everything passes, commit locally. Then save the step's diff as `claude/hexmap-stage9/step-9.NN.patch`.
   - Use `git diff --binary -U1` from the previous step: saving a file to the project needs it read whole first, and one read stops near 55 KB.
   - Split a patch bigger than about 50 KB into `step-9.NN.part-1.patch`, `part-2.patch`, ..., each starting with a header line that says which part it is. Check a split patch by applying its parts to the commit before it and comparing with the step's commit, as Stage 8's progress note describes.
   - PNG files (9.17 and 9.18) are binary: keep them out of the step patches and make them again from their sources with the script (9.17), and say so in the progress note.
4. **Update the progress note.** Only after the patch is saved, add the step to the note. The note must never list a step whose patch isn't saved.
5. **If you can't finish,** don't save a half-done patch. Under "Notes for the next chat", write what you tried.
6. **Then go straight on** to the next step. If the user writes to you in the middle, deal with what they say as a sub-step (9.05a, 9.05b) with its own patch and note line, then carry on.

### The progress note: `claude/stage-9-progress.md`

Keep it short, using this template:

```
# Stage 9 progress
Base: Stage 8 (tests: N passed)

## Done
- 9.01 The name Hexplore, and the Tag Stamp. Patch: step-9.01.patch. Tests: N passed.
  Choices: S9-1 ..., S9-2 ...  Changes: S8-n (what changed)

## Next
- 9.02 Orthodox shortcuts and the Southpaw layout

## Notes for the next chat
- anything half-known: a bug you saw, a file to look at
```

- **Choices:** every choice you make that this brief doesn't settle gets a one-line `S9-n` entry under its step.
- **Changes:** list the ids of earlier decisions that a step changes.

These lines become the decisions log at the end.

### Only at the very end, after 9.20's launcher

Write the README, the hand-off and the decisions log. Don't write them during the steps. See "What to hand back".

---

## Read before writing code

- **The standing rules:** `claude/standing-rules.md`. All four sections apply: the launcher (9.20), where your starting code comes from, the rules every brief repeats (keyboard layouts, words, muted palettes, floating panels, speed) and handing back one file.
- **The previous hand-off:** `claude/stage-8-handoff.md`, especially "For the next stage" (the toolbar strips in `ui/swatch_strip.Strip`, `app.tools_row` over `app.tool_options` and `_sync_tool_options()`, icon palettes, moving, image layers and their tiles, the settings Stage 8 added) and its known issues.
- **The Stage 8 progress note:** `claude/stage-8-progress.md`. Its "Notes for the next chat" has practical tips (Pythons, tests under Xvfb, patch splitting, GUI tests that hang).
- **The decisions log:** `claude/decisions-to-review.md`.
- **The user's list, in their own words:** `claude/stage-9-future-list.md`, sections 1 to 11. This brief turns it into requirements; each step names the sections it comes from. Where the list and this brief differ, the brief wins. The list records several rounds of decisions; where an earlier section is marked "superseded" or "undone", the later one counts.
- **For the smoother look:** `claude/smoothing-plan.md` (why the app looks jagged, and every change with its code locations) and `claude/system-icons.md` (every system icon by id, size, place and the code that draws it).

**Earlier decisions.** The user approved S1 to S5 earlier. Stage 6's, 7's and 8's decisions (S6-1 to S6-41, S7-1 to S7-133, S8-1 to S8-78) haven't been reviewed: keep the ones this brief doesn't change. Several steps change earlier decisions on purpose (the toolbar's second row S8-35, Shift+wheel S7-44 and S8-21, gaps only in Paint S4-21, the default keys). When a step changes any earlier decision, put its id in the progress note.

## Constraints

- Everything in section 3 of `claude/standing-rules.md`:
  - the platform: Windows 11 with `py main.py` and the launcher, also macOS and Linux; Python 3.9 or newer; tkinter; Pillow optional at startup;
  - the dark theme, and generic shapes only;
  - no autosave, backups or recent files;
  - fog of war is parked;
  - simple on start-up;
  - floating panels for anything new.
- **Keyboard:** the defaults become the user's **Orthodox** layout (9.02). **Every shortcut you add gets an Orthodox key and its Southpaw mirror.** This brief gives the keys for Path, Link and Hex borders; any other key you add follows the mirror mapping in 9.02, and you log it.
- **Words:** the tool is the **Tag Stamp**, and the tag it puts down is **"the current tag"** in every message. Nothing the user sees calls the Tag Stamp or its tag a "brush" (internal ids may keep it; the Paintbrush keeps its name).
- **Muted twins:** Muted Terrain mirrors Terrain & Biomes, and Muted Underground mirrors Underground: the same swatches, names, order, tags and fields; only the colors differ.
- **Tooltips:** every control you add in this stage gets a tooltip when you build it, kept on screen (9.05). 9.06 covers the controls that exist today.
- **Text boxes and descriptions:** any text box you add takes the keyboard focus when it appears (9.08), and any description you add is short and folds away (9.07).
- **Speed:** the user said of the smoother look, "if it will make performance worse, do not worry about it". So nothing in 9.17 to 9.19 may make panning, zooming, hovering or painting slower. Measure with `dev-tools/perf9.py` (below). If a change costs speed, leave it out and log it. Smooth map edges (smoothing plan C1 and C2) are **not** in this stage. Paths (9.12 to 9.14) must keep the speed targets of section 3 too, with paths on the map.
- Only the main thread touches tkinter.
- Don't fix older known issues unless a step changes that code anyway. The user has parked them.
- Comment logic that isn't obvious. Leave no dead code: code that drew today's icons with canvas shapes goes once the images replace it.
- **Old maps** from Stages 1 to 8 must open without errors and keep all their data. The map file can stay version 2 with new keys; unknown keys must still ride along. Hexes painted with a removed swatch keep their color.
- **Levels and Scales:** everything per hex in this stage (paths and the tags they give, Elevation and Obstructed View? values, links made with the Link tool) works on every Level and Scale, through the sheet API.
- **The user's settings** from Stage 8 must load without errors. Where a step changes something the user may have saved over, it says what happens.

---

## The steps

**Overview**

| Steps | Theme |
|---|---|
| 9.01 to 9.02 | The name, the Tag Stamp, the keyboard |
| 9.03 to 9.04 | The toolbar |
| 9.05 to 9.08 | Tooltips, descriptions, text boxes |
| 9.09 to 9.11 | Terrain: swatches, Elevation and Obstructed View?, Underground |
| 9.12 to 9.15 | The Path tool and the Link tool |
| 9.16 | Hex borders in every mode |
| 9.17 to 9.19 | A smoother look |
| 9.20 | The launcher, hand back, GitHub |

### 9.01 The name Hexplore, and the Tag Stamp

From `claude/stage-9-future-list.md` section 3 (3c and the answers) and the user's choice to rename the app.

**Hexplore**
- Call the app **Hexplore** wherever the user sees its name: the window title, Help and About, dialog titles and messages that name the app, the README, and the launcher's version information and messages (9.20).
- The launcher's log becomes `%TEMP%\Hexplore.log`.
- **Keep the internal names**, so nothing the user has breaks: the `hexmap` package, `main.py`, the `.hexmap` map files, `user_data/` and the settings keys. `Click here to start.exe` keeps its name (standing rules, section 1). The zip and project paths stay `hexmap-stage9` (see "What to hand back").

**The Tag Stamp**
- Rename **"Tag brush"** to **"Tag Stamp"** everywhere the user sees it:
  - the tool button and its tooltip;
  - the Shortcuts window, including its "Tag brush tool" group;
  - Help > Controls, the tool hints and the status messages;
  - the README.
- The tag it puts down is **"the current tag"** in every message, for example "Click or drag to add the current tag". "Brush" leaves the Tag Stamp's wording entirely (the Paintbrush keeps its name).
- Keep the internal ids (the tool id `tags`, the shortcut ids `brush.*`, the settings `brush_pins` and `brush_recent`), so saved keys and settings still match, as 8.07 did for the Paintbrush (S8-23).
- Name only: it works as before.

### 9.02 Orthodox shortcuts and the Southpaw layout

From section 4a, with the decisions in section 5.

**The Orthodox layout becomes the default.** It is the user's own Shortcuts window. Commands with no key below have none, and there are no second keys: the "Also" keys go.

| Group | Command | Key |
|---|---|---|
| Tools | Select, Paintbrush, Icon Stamp, Tag Stamp | `1`, `2`, `3`, `4` |
| Tools | Move, Erase | `Q`, `W` |
| Tools (new in 9.13 and 9.15) | Path, Link | `E`, `R` |
| Tag Stamp tool | Previous / next tag in the tree | `Shift+W` / `Shift+S` |
| Tag Stamp tool | Collapse or go to parent / expand or go to first child | `Shift+A` / `Shift+D` |
| View | Fit grid to window | `F` |
| View | Zoom in, Zoom out | none (the wheel still zooms) |
| View | Coordinate labels | `C` |
| View (new in 9.16) | Hex borders | `V` |
| View | Pan left, right, up, down | `Alt+A`, `Alt+D`, `Alt+W`, `Alt+S` |
| View | Hover window, Auto-expand canvas | none |
| Levels and Scales | Level down, Level up | `Z`, `X` |
| Levels and Scales | Show other Levels, Back up one Scale | `G`, `B` |
| Levels and Scales | Next smaller Scale at the selected hex | none |
| Modes | Paint, Annotate, Showcase | `F1`, `F2`, `F3` |
| Modes | Next mode, Previous mode | `Tab`, `Shift+Tab` |
| Find | Find hexes | `Ctrl+F` |
| File | New map, Open map | none |
| File | Save, Save as, Export image | `Ctrl+S`, `Ctrl+Shift+S`, `Ctrl+E` |
| Edit | Undo, Redo | `Ctrl+Z`, `Ctrl+Y` |
| Edit | Clear selection (leave Showcase) | `Esc` |
| Edit | Placeholder names, Auto-tag rules, Palettes, Icon palettes, Path styles, Shortcuts | none |

- The old second keys go: `Home`, the arrow keys for panning, `Page Up` and `Page Down`, `+` and `-` and the keypad's, `Ctrl+N`, `Ctrl+T`, `Ctrl+O`, `Ctrl+R`, `Ctrl+Shift+Z`, and the tools' old letters and the numbers `5` and `6`.
- Until 9.13 and 9.15, `E` and `R` do nothing; until 9.16, `V` does nothing.

**The Southpaw layout** (approved by the user): for the mouse in the left hand, every key goes to its mirror place on the right of the keyboard.

| Command | Orthodox | Southpaw |
|---|---|---|
| Select, Paintbrush, Icon Stamp, Tag Stamp | `1`, `2`, `3`, `4` | `0`, `9`, `8`, `7` |
| Move, Erase, Path, Link | `Q`, `W`, `E`, `R` | `P`, `O`, `I`, `U` |
| Tag Stamp: previous / next tag | `Shift+W` / `Shift+S` | `Shift+O` / `Shift+L` |
| Tag Stamp: collapse or parent / expand or first child | `Shift+A` / `Shift+D` | `Shift+K` / `Shift+;` |
| Pan left, right, up, down | `Alt+A`, `Alt+D`, `Alt+W`, `Alt+S` | `Alt+K`, `Alt+;`, `Alt+O`, `Alt+L` |
| Fit grid to window | `F` | `J` |
| Coordinate labels | `C` | `,` |
| Hex borders | `V` | `M` |
| Level down, Level up | `Z`, `X` | `/`, `.` |
| Show other Levels, Back up one Scale | `G`, `B` | `H`, `N` |
| Paint, Annotate, Showcase mode | `F1`, `F2`, `F3` | `F12`, `F11`, `F10` |
| Next mode, Previous mode | `Tab`, `Shift+Tab` | `\`, `Shift+\` |
| Ctrl shortcuts, `Esc`, and commands with no key | as Orthodox | as Orthodox |

- **The mirror mapping**, for any key you add: `1 2 3 4 5` ↔ `0 9 8 7 6`, `Q W E R T` ↔ `P O I U Y`, `A S D F G` ↔ `; L K J H`, `Z X C V B` ↔ `/ . , M N`, `F1` to `F6` ↔ `F12` to `F7`, `Tab` ↔ `\`. The W, A, S and D directions keep their meaning (up, left, down, right ↔ O, K, L, `;`).
- **Choosing it:** Edit > Shortcuts... gets a **Layout: Orthodox / Southpaw** switch at the top. It swaps every default at once. Keys the user set themselves stay as they set them (S5-1). The choice is remembered in the settings, and Help > Controls, the tooltips and the hints show the keys of the layout in use.
- Use the key names Tk needs (`semicolon`, `comma`, `period`, `slash`, `backslash`), and show them as `;`, `,`, `.`, `/` and `\`. Make sure the Southpaw keys work while a text box has the focus only where today's single-letter keys do.

**The user's saved keys, once.** The user's `user_data/settings.json` holds their own key choices (`shortcuts`), which are now the defaults. The first time Stage 9 starts, drop every saved key that equals the new Orthodox default for its command, and record that this ran (as `layout_updates` and `library_updates` do). Without this, those keys would count as the user's own and wouldn't follow the Southpaw switch. Keep every saved key that differs from the new default.

### 9.03 One toolbar row

From section 3 (3b, the answers), with 10e.

The current tool's options (Stage 8's second row, S8-35) move into the **top row**, between the tools and Undo, so Paint's toolbar is **one row**:

1. The mode switch.
2. The tools: Select, Paintbrush, Icon Stamp, Tag Stamp, Move, Erase (Path and Link join them in 9.13 and 9.15).
3. A divider.
4. The tool's options.
5. At the far right: Undo, Redo and Clear paint.

The options for each tool:

| Tool | Options |
|---|---|
| Select | **No palette, strip or colors.** Show Select's one-line hint instead, as Annotate's floating toolbar already does: "Click a hex to select it. Double-click opens it in a window." |
| Paintbrush | The palette dropdown, the strip and its +, then Custom... and the current-color chip, which sit just left of Undo |
| Icon Stamp | The icon palette dropdown, the strip and its +, and the stamp's icon |
| Tag Stamp | The tag strip with its +, and the Add tag / Remove tag choice |
| Move | Its live line ("Move 3 hexes: 1 will be overwritten") |
| Erase | The legend below |

- **Every tool has its own options row.** None falls back to the colors (today `_sync_tool_options` in `hexmap/ui/app.py` gives Select the color row; that goes). Path and Link get theirs in 9.13 and 9.15.
- **The strip takes the room that's left** and scrolls with its arrows when it doesn't fit.
- **It must fit at 1280 px wide** (S4-24), with all eight tools (leave room for Path and Link now, and check again in 9.15). If it doesn't fit, shorten what you must (for example the hint or the palette dropdown's width) and log it.

**Erase in the one row**, from the user's crude example:
- After the divider, the chips **Paint**, **Icons** and **Tags**, then one chip **"& everything else"**. That chip stands for Name and notes, Fields, Attachment, Keep and Block, and Links, and it lights with Ctrl+Alt.
- Then a divider and the keys line: "Shift: icons  Ctrl: tags  Shift+Ctrl: both  Alt: paint, tags and icons  Ctrl+Alt: everything".
- The bold mode name ("Erase paint") goes; the lit chips say it.
- The chips still follow Shift, Ctrl and Alt as they are pressed and released (8.12). The hover outline's color stays.

Annotate's floating toolbar keeps its two lines (9.04). Select's hint and Erase's new legend go there too.

### 9.04 Shift+wheel for the Icon Stamp and the Tag Stamp; Annotate's toolbar resizes

From section 3 (3a and the answers).

- **Shift+wheel works the same for all three:** today it is the Paintbrush's only (S7-44, S8-21), stepping through the palette strip and naming the swatch.
  - **Icon Stamp:** it steps through the icons of the icon palette on show and picks each for stamping, named in the status bar (Annotate: in its note).
  - **Tag Stamp:** it steps through **its strip only** (pinned, then recent tags) and makes each the current tag, named the same way.
  - The strip scrolls to keep the picked item in view, in Paint's toolbar and Annotate's.
- **Annotate's floating toolbar** keeps its second line, but can be **resized**: a corner to drag, like the pop-outs' (S7-128), remembered in the settings. Wider shows more of its strip; narrower, the strip scrolls. Choose its smallest size and log it.

### 9.05 Tooltips that stay on screen, and the Fields tooltip

From sections 4e and 8d.

- **Every tooltip stays inside the screen**, or inside the monitor's work area on Windows (`ui/place.py` already finds it). That covers `Tooltip`, the strips' tooltips, the tag tree's and any others. Near an edge, a tooltip flips to the pointer's other side, or slides in from the edge. The user's screenshot showed the Fields tooltip running off the right edge of the screen from Hex details, at the right of the window.
- **The Fields tooltip** (the user calls it "E3423444") gets **a blank line before "Examples:"** and none after it. It must fit inside its box and the screen. Its text, word for word:

  ```
  A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, search and compare the same fact across hexes.

  Examples:
  * An "Explored" yes/no field on every biome hex lets a rule mark unexplored hexes so the party's progress shows on the map.
  * A "Controlled by" pick-from-a-list field holding your factions lets Find show every hex the Cult of Kurtulmak holds.
  ```

  Wrap it to a sensible width; keep the words, line breaks and bullets as they are.
- Use one shared placement helper for every tooltip.

### 9.06 Tooltips on everything

From section 4d: "everything that does not currently have a hover information tidbit needs one".

- Every control without a tooltip gets one:
  - buttons, checkboxes, radio buttons, dropdowns and number boxes;
  - section headers and their buttons;
  - list columns, and the strips' items;
  - the Layers rows' eyes and controls;
  - the Levels and Scales bar;
  - every dialog's controls.
- **Say what it does, in a short line, and its key** if it has one, in the layout in use (9.02).
- Where a control already has a status-bar hint, the tooltip can say the same.
- Go through the app window by window and list in the hand-off which windows you covered. Leave out the menus themselves (their items already show their keys).
- Add tooltips through one helper, so later controls get them the same way.

### 9.07 Descriptions fold away

From section 6e: "about descriptions in all sections, make them minimizable... try to consolidate as much as possible".

- **Every section's description text** can be folded away, and the fold is remembered in the settings. That covers, for example:
  - Layers' "Each Level has its own hexes on the same grid...";
  - the notes under lists;
  - Icons' "Top first";
  - the help lines in dialogs.
- Use one small control for this everywhere (for example a fold arrow or an "i" at the description's start), with a tooltip. Folded, a description shows as a single line or nothing; choose which and log it.
- **Consolidate them:** one short line where possible. Longer explanations move into a tooltip, as E3423444 is on Fields.
- **List in the hand-off every description you shortened, merged or moved into a tooltip**, with its old and new wording.

### 9.08 New text boxes take the typing at once

From section 6f: "any time an editable text box opens up, make it so you can actually edit it instead of having to manually click it".

- Whenever an editable text box appears, it gets the **keyboard focus with its text selected**, so the user types straight away. That covers, for example:
  - the name box after "+ Field for this hex";
  - a new tag's, palette's, icon palette's or Level's name;
  - Rename...;
  - the % box of a Level, and number boxes opened by a click;
  - Find;
  - every dialog's first box.
- Make one helper do it, and use it for every new box from now on. While a text box has the focus, single-letter shortcuts type into it, as today.
- Add GUI tests that open a few of these and type without clicking.

### 9.09 The overworld palettes: swatches out and in

From sections 4g, 6c, 7, 8c, 10c and 10d. The user calls Terrain & Biomes and Muted Terrain the **"overworld"** palettes.

- **Removed:** lava, snow and grassland, from both. Hexes already painted with them keep their color (S7-14). Their starter tags stay in the library, since the user may use them; only the swatches go.
- **The overworld palettes, in this order** (21 swatches; Terrain & Biomes color, then Muted Terrain's):

| # | Swatch | Terrain & Biomes | Muted Terrain | Starter tags |
|---|---|---|---|---|
| 1 | deep water | `#2d4f86` | `#5b6f7a` | as today |
| 2 | shallow water | `#3fa7c9` | `#8fa6a8` | as today |
| 3 | coral reef | `#4cc2a8` | `#96baa3` | new |
| 4 | beach | `#e6d39a` | `#e6d6ae` | as today |
| 5 | mudflats | `#7a6a55` | `#897962` | new |
| 6 | meadow | `#6fa64a` | `#a6ad80` | as today |
| 7 | savanna | `#c9b85a` | `#cbb480` | new |
| 8 | farmland | `#d6cf6e` | `#d9c690` | new |
| 9 | forest | `#3e8a45` | `#7d8a5e` | as today |
| 10 | jungle | `#2f6b3a` | `#66754f` | as today |
| 11 | taiga | `#2f5d52` | `#636d5c` | new |
| 12 | swamp | `#6b7a45` | `#7f7d5a` | as today |
| 13 | tundra | `#c7d5db` | `#c9c6b4` | as today |
| 14 | glacier | `#a3d3e6` | `#c2cdc5` | new |
| 15 | desert | `#e0c27a` | `#d9c08f` | as today |
| 16 | badlands | `#b8643f` | `#a37658` | new |
| 17 | blighted land | `#7a5a6e` | `#836f68` | new, plus **hazardous** |
| 18 | hills | `#b5a26a` | `#b59f74` | as today |
| 19 | mountain | `#8c7b6b` | `#8f7f6c` | as today |
| 20 | high peaks | `#5d5664` | `#746a62` | new |
| 21 | chasm | `#2b2424` | `#4c4135` | new (also in Underground, 9.11) |

- **New starter tags:** each new swatch gets a starter tag under "biome", as the others have. Blighted land also carries the starter tag **hazardous**, as lava did.
- **Existing libraries** get the new tags through a one-time update in `hexmap/library_update.py`, as 7.03 did. As there, leave alone any tag the user renamed.
- Keep both palettes' ids. Maps that chose them get the new swatches. Maps that carry their own copy of a built-in palette (S3-2) keep that copy; check what Stage 8 does and log it.
- The swatch strip, the swatch editor and the hover window show the new names. Update `palettes.TERRAIN` and the tests that list the swatches.

### 9.10 Elevation and Obstructed View? on every terrain swatch

From section 4f (the values are approved), with the meaning from sections 9 and 10. This is the foundation of the fog of war, which is **not** built in this stage (section 6b). Don't build sight, parties or fog. The sight equations in section 10b only explain what the two values will mean.

**The two values**
- **Elevation:** the height of the surface you stand or sail on, in whole levels: 0 sea level, 1 hills, 2 mountains, 3 high peaks. Water is 0 (you look across its surface). Stage 7 already has elevation on tags (the Advanced switch, 7.23, `STARTER_ELEVATION`, `doc.elevation(h)`), which shades hexes and feeds rules: these are the same values.
- **Obstructed View?** (with the question mark, as the user wrote it): Yes or No. Yes means a party standing in the hex sees only the six hexes around it, and the hex blocks sight past it. For the future fog of war it counts as a full level of height against the cliff bonus, and as half a level on a sight line.

**The values for each swatch**

| Swatches | Elevation | Obstructed View? |
|---|---|---|
| deep water, shallow water, coral reef, beach, mudflats, meadow, savanna, farmland, desert, tundra, blighted land | 0 | No |
| forest, jungle, taiga, swamp | 0 | Yes |
| hills, badlands, glacier | 1 | No |
| mountain | 2 | No |
| high peaks | 3 | No |
| chasm | -1 | No |

The Underground swatches' values are in 9.11.

**Where they live**
- On each swatch's starter tag: Elevation as Stage 7's tag elevation, and **Obstructed View? as a new tag property beside it**, in the tag's Advanced section, saved with the tag. Old builds keep it as an unknown key. Give existing libraries the values through the one-time update in 9.09, leaving alone tags the user renamed or gave an elevation already (as `_elevations` does).
- **Shown as standard fields:** every hex painted with a terrain or underground swatch shows **Elevation** and **Obstructed View?** in Hex details > Fields, filled from the swatch.
- **A hex can override either value** (a clearing in a forest, a lone rise). Choose how the override shows and how it is cleared, and log it.
- A hex with several such tags takes the values as `doc.elevation(h)` already decides, and Obstructed View? is Yes when any of them says Yes. Log what you choose if that rule doesn't fit.
- The hover window and Showcase's card show the two values where they show fields.
- Find, rules and placeholders can use them like other fields and tag values.
- Elevation keeps driving shading (7.23) and rules.
- Add `doc.obstructed(h)` next to `doc.elevation(h)`, so the fog of war can ask for both later.

### 9.11 The Underground and Muted Underground palettes

From sections 9c and 10c.

Two new built-in palettes for cave and dungeon Levels, listed right after Muted Terrain (then Basic and the rest; log the final order). **Muted Underground mirrors Underground** (standing rules, section 3). Elevation counts from the Level's floor. In this order:

| # | Swatch | Underground | Muted Underground | Elevation | Obstructed View? | Notes |
|---|---|---|---|---|---|---|
| 1 | cavern | `#4a4038` | `#645847` | 0 | No | open cave floor |
| 2 | upper ledge | `#7a6a58` | `#897964` | 1 | No | a raised shelf over the floor |
| 3 | rubble | `#8f8270` | `#9c8d76` | 1 | No | collapsed rock |
| 4 | old mine | `#8a6d4e` | `#927c61` | 0 | No | timbered shafts |
| 5 | stalagmite forest | `#7a6450` | `#87755e` | 0 | Yes | stone columns |
| 6 | fungal grove | `#8a5fa0` | `#8b767f` | 0 | Yes | giant mushrooms |
| 7 | crystal grotto | `#9b8fd6` | `#a59ba7` | 0 | No | glittering walls |
| 8 | ice cave | `#9cc0cc` | `#b8beb3` | 0 | No | frozen walls |
| 9 | salt cavern | `#d8d2c4` | `#dacdb6` | 0 | No | white crystal salt |
| 10 | flooded passage | `#3f6f7a` | `#717c73` | 0 | No | waist-deep water |
| 11 | mineral pools | `#3d8a78` | `#7a8f7b` | 0 | No | hazardous |
| 12 | foul air | `#8f9a5a` | `#a59d75` | 0 | Yes | hazardous |
| 13 | webbed tunnels | `#8c8a94` | `#9d9489` | 0 | Yes | hazardous |
| 14 | chasm | `#2b2424` | `#4c4135` | -1 | No | also in the overworld palettes |
| 15 | solid rock | `#57524c` | `#706656` | 3 | Yes | the cave wall |

- **Starter tags:**
  - A new starter tag **"underground"** with a child tag for each swatch, as "biome" holds the terrain tags. Each carries its Elevation and Obstructed View? (9.10).
  - Mineral pools, foul air and webbed tunnels also carry **hazardous**.
  - **Chasm** is the same swatch in all four palettes, with **one** starter tag. Choose where it sits in the tag tree and log it.
  - Existing libraries get the new tags through the one-time update (9.09).
- Both palettes are read-only like the other built-ins (S3-1). The + on their strip offers an editable copy first (8.08).
- Underground rivers are drawn with the Path tool (9.13); nothing extra is needed here.

### 9.12 Paths: the model

From sections 4b and 6a. **The Path tool is approved as pitched** ("path tool is cleared to go, all looks good"). This step adds paths to the document, with tests; 9.13 adds the tool and the drawing, 9.14 the styles window.

**What a path is**
- A line drawn over the map for rivers and roads. It runs **between hexes** (along their edges, corner to corner; the default) or **through hexes** (center to center).
- It is a list of points: hex corners for Between, hex centers for Through. It also has a style (9.14) and an optional name.
- Paths belong to a Level and Scale, like paint, through the sheet API. They are saved in the map file, and old builds keep them as unknown keys.
- Adding, extending, joining, trimming, renaming, restyling and deleting a path are each one undo step.

**Paths carry tags** (the user liked this idea):
- A path's style can give tags (9.14):
  - a **Through** path gives them to the hexes it crosses;
  - a **Between** path gives them to the hexes on both sides of its edges.
- **Live, like color tags and icon tags** (7.04, 8.10): change the style's tags, or the path, and the hexes follow.
- Inherited path tags behave like any other tag: rules, placeholders, search and the Find filter, the hover window and the Showcase card, fields, movement and elevation. Mark them with a **"path"** badge whose tooltip names the path. Right-click offers **Block on this hex**.
- **Scales:** decide whether small hexes inherit path tags from their big hex's paths, as you decide for icon tags (8.10), and log it.

**Built-in styles:** River, Stream, Road and Trail. All four are read-only and default to Between. Choose their looks (River: blue, wavy or gently curved, no border; Stream: thinner and lighter; Road: solid with a contrasting border; Trail: dashed and thin) and whether they give tags (for example a starter "river" or "road" tag, if the library has one), and log them.

**Moving and erasing**
- Decide what the Move tool (8.13) does with paths on moved hexes (for example, a path wholly inside the moved hexes moves with them; others stay), and log it.
- Erase leaves paths alone; the Path tool removes them (9.13).

### 9.13 The Path tool

- **Path** is tool 7 (`E`, Southpaw `I`), after Erase, in Paint's toolbar and Annotate's floating toolbar. It works in Paint and Annotate, as other hex edits do (S4-16), and never in Showcase.
- **Its options row:**
  - the **style strip** (River, Stream, Road and Trail, then the user's own styles, then the + hexagon, which opens 9.14's window);
  - a divider;
  - a **Between hexes / Through hexes** switch. It starts at the picked style's default, and the user can change it for the next path.
- **Drawing:**
  - Drag across the map. Between snaps corner to corner along the edges; Through snaps center to center.
  - Going back over the last point takes it off. Letting go finishes the path (one undo step).
  - A drag that starts on a path's end extends it. A drag that ends on another path joins them.
  - **Shift+drag** takes off the parts it crosses.
  - **Shift+wheel** steps through the styles (as 9.04).
  - **Esc** while dragging cancels.
  - Right-click a path: Rename..., Change style, Delete.
- **Drawing on the map:** paths draw over the fills and under icons and labels, per Level and Scale like paint. They show in Annotate and Showcase and in exports (`export.py`). A style's width is a share of a hex, so it scales with zoom. Draw only what is on screen, and keep the speed targets with many paths.
- The tool hint and Help > Controls describe it.

### 9.14 Path styles

- **Edit > Path Styles...** is a manager like Edit > Palettes: make, rename, duplicate, reorder and delete styles. The + at the end of the style strip opens the **New path style** window directly.
- **The New path style window** opens centered (8.04), with a **live preview** of the path over a few hexes, and Cancel and OK. It holds:
  - **Name**, **Color** (Choose...), **Width** (a share of a hex);
  - **Line:** Solid, Dashed or Wavy. **Shape:** Gently curved or Straight;
  - **Border:** on or off, with its own color. The user: "the border could be for contrast for a road, or no border for a river";
  - **Placement:** Between hexes or Through hexes, the style's default (the toolbar switch can still change it);
  - **Tags** the path gives the hexes it touches (Add..., Remove).
- OK adds the style at the end of the strip and picks it (one undo step, "New path style").
- **Right-click a style** in the strip: Edit style..., Rename..., Delete. Delete asks first when paths use it, and says what happens to them; choose that and log it.
- **Editing a style changes every path drawn with it.**
- River, Stream, Road and Trail are built in and read-only: editing one offers an editable copy, as built-in palettes do (8.08).
- **Storage:** the user's styles are kept for every map (in `user_data/`, as palettes are), and maps carry copies of the styles they use (S3-2), so a map opened elsewhere draws the same.
- Making and editing styles is Paint only, like palette editing (S4-17). Drawing paths works in Paint and Annotate.

### 9.15 The Link tool

From section 4c. Links themselves exist already (S6-13, 7.18, 7.19: two-way and one-way links and their markers); this tool makes them quickly.

- **Link** is tool 8 (`R`, Southpaw `U`), after Path, in Paint's toolbar and Annotate's floating toolbar. It works where links can be made today (Paint and Annotate), never in Showcase.
- **Click one hex, then another**, and they are linked. After the first click a line follows the pointer. **Esc** cancels.
- **Its options row:** Two-way / One-way, and the marker (as the link dialog offers).
- **To link across Levels**, change Level (`Z`, `X`) between the two clicks. The first hex stays marked.
- Clicking two hexes that are already linked does nothing, and says so in the status bar. Each link made is one undo step.
- The tool hint and Help > Controls describe it.
- **Check the one-row toolbar again at 1280 px** with all eight tools.

### 9.16 Hex borders in every mode

From section 11b.

Today the lines between hexes ("Gaps between hexes": View > Gaps Between Hexes and the View section's checkbox, S1-26) are Paint's only. Annotate and Showcase always hide them (S4-21; `_set_mode` and `_on_gaps` in `hexmap/ui/app.py`).

- **They can be turned on and off in every mode.** Each mode remembers its own setting in the settings: on in Paint and off in Annotate and Showcase to start, so the app looks as it does today until the user changes it.
- **A shortcut**, because Showcase has no menu bar: **Hex borders**, `V` (Southpaw `M`), in Edit > Shortcuts under View. In Showcase it shows a short note ("Hex borders on" or "off") that fades.
- In Annotate, View > Gaps Between Hexes and the checkbox work as in Paint, for Annotate's own setting; they are no longer greyed.
- **The name:** the user calls them "hex borders". Rename "Gaps between hexes" to **"Hex borders"** everywhere the user sees it: the View menu, the View section's checkbox, and the Export dialog's "Lines between hexes". Keep the internal ids and settings keys.
- Exports keep their own choice in the Export dialog, as today.
- Image layers' gaps (`ui/image_tiles.py`) and photo fills follow the setting of the mode on screen.

### 9.17 Smooth icons: the image set

From section 2 and `claude/smoothing-plan.md` part A. The user is redesigning the system icons themselves. **Build now, swap later:** move today's icons to smooth images, so their redesigned SVGs can drop in later **without code changes**.

- **The sources:** `assets/ui-icons/svg/<id>.svg`, and `<id>--state2.svg` for an icon's pointer-over, chosen or locked state.
  - Use the **same ids and file names as the user's icon pack** (`claude/system-icons.md`; the pack's `svg/` folder used these names).
  - Make the first set from today's drawing code, at 100% size, as the pack was made: run each drawing function against a recording canvas and write its shapes as SVG. Then every icon looks as it does today, only smooth.
- **The script:** `dev-tools/build_ui_icons.py` renders every SVG to PNG at 100, 125, 150, 175, 200 and 250% into `assets/ui-icons/png/<id>@<percent>.png`.
  - It may use a dev-only renderer (for example `cairosvg`, or `rsvg-convert`). The app itself never reads SVG and needs no new library.
  - It reports any SVG whose size doesn't match its id's size in `claude/system-icons.md`.
  - The PNGs ship in the zip.
- **The loader:** `hexmap/ui/icon_images.py`, with something like `icon_image(id, state, scale)`.
  - It returns a cached `tk.PhotoImage` from the PNG nearest the UI scale. Tk 8.6 reads PNG with partial transparency without Pillow.
  - If a PNG is missing, it falls back to the nearest scale, then to a plain placeholder, and logs it; it never crashes.
- **Every fixed-color icon in `claude/system-icons.md` moves to these images**, wherever it is drawn:
  - the panel header buttons, the stash buttons and the + hexagon (`SymbolButton` in `symbols.py`);
  - the floating hover window's own stash, dock and grip, drawn on the map canvas in `hover.py` (use `create_image` there);
  - the grips (`floating.draw_grip`, `mode_widgets.Grip`, `Floater(side_grip=True)`) and the pop-out resize corner;
  - `Chevron` in `widgets.py`, at every size (10, 12 and 14 px);
  - Air and Void (`swatch_strip.draw_special`), the chosen-swatch ring, the Tag Stamp's pin corner, and the icon strip's thumbnail hex and keeps-position dot;
  - the Layers eyes (`eye.py`), the checklist checkboxes, and the no-color chip;
  - the round knob of the image and icon editor handles.
  - Colored shapes (swatch hexagons, tag swatches, the legend hexagon, the current-color chip) are 9.18's.
  - Any new icon this stage adds (the Path style strip's items, the Link tool's marks, the descriptions' fold control) also goes into the set, with a new id. List the new ids in the hand-off, so the user can redesign them too.
- **Swapping later:** replacing `assets/ui-icons/svg/<id>.svg` with a redesign of the same size, then running the script, is all it takes. Write that in the hand-off and in `assets/ui-icons/README.md`, with how to run the script on Windows.
- **The old canvas drawing code goes**, once the images replace it.
- Measure with `perf9.py` before and after: toolbar and panel redraws must not get slower.

### 9.18 Smooth colored shapes, Tk's widgets and the app icon

From `claude/smoothing-plan.md` parts A1 to A4.

- **Shapes drawn in any color** can't be files. Draw them at run time as smooth images: sample each pixel several times for its coverage, write an RGBA PNG with `zlib`, and load it with `PhotoImage(data=...)`. No Pillow is needed.
  - **What this covers:** each swatch's hexagon in the strips, the tag swatches (solid and hollow, `widgets.swatch_image`), the Overlays legend hexagon (`legend_hex`), and the current-color chip in Paint's toolbar.
  - **Caching:** cache each image by color, size and scale.
  - **Speed:** the strips must scroll and redraw as fast as today. Measure it.
- **Tk's own widgets** in the `clam` theme (`theme.py`): give the checkboxes, radio buttons, the dropdown arrow, and the scrollbar and spinbox arrows image elements (`ttk.Style().element_create(..., "image", ...)`) from the same image set (9.17), with new ids, so they match the icons. List the new ids in the hand-off.
- **The app icon:**
  - Make a smooth version at 16, 24, 32, 48, 64, 128 and 256 px from today's design. Its source goes in the image set as `app-icon.svg`, so the user's redesign can replace it.
  - Give the window several sizes (`iconphoto`).
  - Rebuild `launcher/hexmap.ico` with all of them, in 9.20.

### 9.19 Crisp on every monitor, and the Move ghost

From `claude/smoothing-plan.md` parts B and C3.

**Crisp on every monitor**
- `main.py`: per-monitor DPI awareness v2 (`SetProcessDpiAwarenessContext(-4)`, falling back to `SetProcessDpiAwareness(2)`, then today's call).
- When the window moves to a monitor with another scale (check `GetDpiForWindow` on `<Configure>`), update `ui_scale`, `tk scaling`, the fonts and the `px()` sizes, and reload the icon images at the new scale. Tk 8.6 doesn't do this itself.
- It can't be tested on Windows with two monitors here: say so under known issues.

**The Move ghost and dashed outlines**
- The Move ghost (`move_tool.py`) uses `stipple="gray50"`, a checkerboard. Make it a half-transparent image instead.
- The dashed outlines (the image frame, the selection rubber band in `map_view.py`, the link dialog's marks) become images or solid lines.
- **Only if they cost no speed:** measure a 100-hex Move drag and a rubber-band drag with `perf9.py`. Keep any of these changes only if it is no slower than Stage 8. Otherwise keep today's look and log it.

### 9.20 The launcher, hand back, and GitHub

**The launcher:** rebuild `Click here to start.exe` as section 1 of `claude/standing-rules.md` describes, with:
- version information that names **Hexplore** and Stage 9;
- the log at `%TEMP%\Hexplore.log`;
- messages that say Hexplore;
- the new multi-size icon from 9.18.

Check it is a 64-bit Windows program with the GUI subsystem. If Wine is available, test it with a stand-in pythonw; if not, write "the launcher is untested on Windows" under known issues.

**Then hand back:** see below.

**Then push to GitHub**, after the zip is sent and the project is saved. The user's private repository is **`jpaulo2004/Hexplore`**.
- If this chat can attach GitHub repositories (an `add_repo` tool: owner `jpaulo2004`, repo `Hexplore`, push access), clone `https://github.com/jpaulo2004/hexplore`. Keep the remote URL **lowercase**: the mixed-case URL broke fetching. The branch is `main`.
- Replace everything except `ai-docs/planning/` with the Stage 9 folder (exactly what the zip holds, `user_data/` included).
- Commit with the author `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>` and the message "Hexplore Stage 9", and push.
- **If you can't attach or push, say so in your last reply**: the director chat will push it. Never ask the user for a password or token.

---

## Parked (do not build)

These are in `claude/parked-tasks.md` and the user's checklist:
- **The fog of war itself** and everything around it: the party token, sight (section 10b's equations only explain the two values for now), player and DM roles, lighting, beacons, internet play and online hosting, character roles, players with several characters.
- **Smooth map edges** (smoothing plan C1 and C2): they cost speed.
- Placeholders that combine several tag categories; calculated fields.
- Stage 7's and Stage 8's known issues, unless a step changes that code anyway.

## Testing

- **Every step:** the whole suite passes, with new tests for the step: unit tests where possible, GUI tests where needed. Put them in `tests/test_stage9.py` (a class per step) and `tests/test_gui_stage9.py` (one GUI test per step, in order).
- **Worth a unit test in particular:**
  - **the one-time updates:** saved keys equal to the new defaults are dropped once and others are kept; the library gets the new tags once, leaving renamed tags alone;
  - **the Southpaw switch:** every default mirrors, and the user's own keys stay;
  - **paths:** Between and Through geometry, extending, joining, Shift-drag trimming, undo, saving and reopening, old maps without paths, and the tags given to hexes, live, on Levels and Scales;
  - **Elevation and Obstructed View?:** from the swatch, overridden on a hex, several tags on one hex, `doc.obstructed(h)`;
  - **the palettes:** swatches, order, colors and tags of all four terrain palettes. Muted Terrain and Muted Underground have the same names, order, tags and values as their twins;
  - **the Link tool:** two-way and one-way, across Levels, Esc, and already-linked hexes;
  - **hex borders:** each mode's own setting, the key, and the setting kept after a restart;
  - **icon images:** every id in `claude/system-icons.md` has its SVG and its PNGs at every scale; the loader's fallback; the runtime PNG writer's output loads in Tk;
  - **tooltips:** placement near each screen edge stays on screen.
- **At the end:**
  - Run on Python 3.9 and 3.12, with and without Pillow.
  - Take screenshots of every new or changed screen in `ai-docs/screenshots/stage-9/` and list them in the hand-off. Include:
    - the one-row toolbar with each tool;
    - Erase's legend;
    - the New path style window;
    - paths on the map;
    - the Link tool's line;
    - the four terrain palettes;
    - the Fields tooltip at the screen's right edge;
    - the Shortcuts window with the layout switch;
    - icons at 100% and 200%.
  - **A performance check** with `dev-tools/perf8.py`, copied to `perf9.py` with rows added. Run it against Stage 8 on the same machine, at 2,500 and 10,000 hexes:
    - a pan step, and painting and tagging one hex;
    - the same with 50 paths on the map;
    - a toolbar strip redraw;
    - a 100-hex Move drag.
- **Tests of old behavior:** update the tests that check behavior this stage changes, and list each one in the hand-off. These include:
  - the default keys and second keys, the "Tag brush" wording and the app's name;
  - the second toolbar row, and the Select tool's color row;
  - gaps only in Paint;
  - the Terrain & Biomes and Muted Terrain swatches;
  - the icons drawn as canvas shapes.

## What to hand back (after 9.20's launcher)

Follow section 4 of `claude/standing-rules.md`: **the user gets one file**, and everything else goes in the project.

1. **The one file for the user:** `hexmap-stage9.zip`. It holds the complete folder, with `Click here to start.exe` at the top next to `main.py`, and `README.md`, `ai-docs/handoffs/stage-9-handoff.md` and `DECISIONS_TO_REVIEW.md` inside. Keep the name `hexmap-stage9` for the zip and the project paths, so the next stage finds them the usual way. Send nothing else as a file.
2. `ai-docs/handoffs/stage-9-handoff.md` (in the zip, and in the project as `claude/stage-9-handoff.md`), covering:
   - what each step built;
   - test results and the performance table, against Stage 8;
   - a plain-language checklist for trying everything, starting with double-clicking the launcher;
   - the final shortcut table, Orthodox and Southpaw;
   - conflicts with earlier decisions, by id;
   - the tests you changed;
   - the descriptions you shortened, merged or moved into tooltips (9.07), and the windows whose tooltips you covered (9.06);
   - **for the icon redesign:** the new icon ids (9.17 and 9.18), and how to swap in redesigned SVGs;
   - known issues;
   - "For the next stage": notes on how the new code fits together (paths and their tags, the image set and the loader, the two values for the fog of war);
   - "Where everything is": the project paths in item 5.
3. `DECISIONS_TO_REVIEW.md` (in the zip, and in the project as `claude/decisions-to-review.md`): add the S9 items from the progress note, and mark which earlier decisions Stage 9 changed.
4. `README.md` (in the zip), with the title **Hexplore**, updated with:
   - getting started, as Stage 8's: double-click `Click here to start.exe`, with the "Windows protected your PC" note (More info, then Run anyway); `py main.py` and `python3 main.py` still work;
   - the one-row toolbar, the Tag Stamp, and Shift+wheel for all three strips;
   - the Orthodox and Southpaw layouts;
   - the Path and Link tools and path styles;
   - the terrain palettes, Underground, and Elevation and Obstructed View?;
   - hex borders in every mode;
   - folding descriptions.
5. Save to the project:
   - `claude/stage-9-handoff.md`;
   - the updated `claude/decisions-to-review.md`;
   - a full Stage 9 bundle under `claude/hexmap-stage9/`: the edits to the Stage 8 folder, the new files as text and a manifest, with a `how-to-unpack.md`. That file says how the binary files are handled: the launcher (standing rules, section 1) and the icon PNGs, which are made again from their SVGs with `dev-tools/build_ui_icons.py`.

   Once the bundle is saved and checked, **delete the Stage 9 step patches** (`claude/hexmap-stage9/step-9.*`), as standing rules section 4 says. Mark the progress note "Stage 9 complete".
6. Push to GitHub (9.20).
7. In your last reply, say in a few lines what the zip is, where the hand-off and decisions are in the project, and whether the GitHub push worked. Then stop.

## Questions

Don't ask any. The only thing you ask the user for is read access to the Stage 8 folder at the start. When something isn't covered, make the sensible choice, log it as an S9 item in the progress note, and carry on.
