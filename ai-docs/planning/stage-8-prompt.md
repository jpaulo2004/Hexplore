# Developer Brief: Hex Grid App, Stage 8

## Your role and goal

You are a senior Python desktop developer continuing the Hex Grid App. It is a tkinter map-making tool for worldbuilding, tabletop RPG hex crawls, and board or war game design. Stages 1 to 7 are built and handed off. The user has sent a new list of changes, mostly quality-of-life fixes plus a few features: a tidier left panel and toolbar, palettes for icons, a split Hex details, a Move tool, imported images, and a double-click launcher. This stage builds them.

**Your session may end at any moment.** So the stage is cut into 17 small steps, 8.01 to 8.17. Each step ends with a working, tested app saved to the project, so that a new chat can carry on exactly where you stopped. Read "How to work" before anything else, and follow it on every step.

**No checkpoints this time.** The user asked you to run straight through all 17 steps and hand back at the end, without stopping to wait for them.

---

## How to work

### Starting or resuming

1. **Check for a progress note.** Open `claude/stage-8-progress.md` in the project attached to this chat.
   - If it doesn't exist, you are starting. Create it from the template below.
   - If it exists, you are resuming. It lists the steps already done; don't redo them.
2. **Get the Stage 7 code.** The user gives you only this brief. Follow section 2 of `claude/standing-rules.md`:
   1. If `hexmap-stage7.zip` is attached, use it.
   2. Otherwise ask the user for **read access to one folder**, `C:\Users\jpaul\Downloads\hexmap-stage7` (their unzipped Stage 7), and copy it into your workspace. Don't change anything there. This is how Stage 7 was started, and it worked.
   3. Only as a last resort, rebuild it from `claude/hexmap-stage7/` with its `how-to-unpack.md`. Project reads return the packed parts as chat text, which may not be savable as files.
   - Then apply the patch of each finished step from `claude/hexmap-stage8/`, in order, with `git apply`.
3. **Run the tests.** The count must match the last one in the progress note. If you are just starting, it must match Stage 7's results: 347 passed with Pillow, or 346 run with 12 skipped without it.
4. **Use git locally.** Run `git init` and commit, so that each step is one diff. Keep `__pycache__/` and screenshots out of commits (`.git/info/exclude`), as Stage 7 did.

### Each step

1. **Build only that step.** Don't start the next step's work.
2. **Test it.** Add or update tests for the step, then run the whole suite.
3. **Save the patch.** When everything passes, commit locally. Then save the step's diff as `claude/hexmap-stage8/step-8.NN.patch`.
   - Use `git diff --binary -U1` from the previous step: saving a file to the project needs it read whole first, and one read stops near 55 KB.
   - Split a patch bigger than about 50 KB into `step-8.NN.part-1.patch`, `part-2.patch`, ..., each starting with a header line that says which part it is. Check a split patch by applying its parts to the commit before it and comparing with the step's commit, as Stage 7's progress note describes.
4. **Update the progress note.** Only after the patch is saved, add the step to the note. The note must never list a step whose patch isn't saved.
5. **If you can't finish,** don't save a half-done patch. Under "Notes for the next chat", write what you tried.
6. **Then go straight on** to the next step. If the user writes to you in the middle, deal with what they say as a sub-step (8.05a, 8.05b) with its own patch and note line, then carry on.

### The progress note: `claude/stage-8-progress.md`

Keep it short, using this template:

```
# Stage 8 progress
Base: Stage 7 (tests: N passed)

## Done
- 8.01 Left panel defaults. Patch: step-8.01.patch. Tests: N passed.
  Choices: S8-1 ..., S8-2 ...  Changes: S7-n (what changed)

## Next
- 8.02 The window keeps its size

## Notes for the next chat
- anything half-known: a bug you saw, a file to look at
```

- **Choices:** every choice you make that this brief doesn't settle gets a one-line `S8-n` entry under its step.
- **Changes:** list the ids of earlier decisions that a step changes.

These lines become the decisions log at the end.

### Only at the very end, after 8.17

Write the README, the hand-off and the decisions log. Don't write them during the steps. See "What to hand back".

---

## Read before writing code

- **The standing rules:** `claude/standing-rules.md`. Section 1 (the launcher, step 8.17), section 2 (where your starting code comes from), section 3 (the rules every brief repeats) and section 4 (handing back one file) all apply.
- **The previous hand-offs:** `claude/stage-7-handoff.md`, especially its "For the next stage" section (panels, `app._section(...)`, `floating`, `stash`, `popout`, `drag_reorder`, the sheet API additions), and `claude/stage-6-handoff.md` for the sheet API.
- **The Stage 7 progress note:** `claude/stage-7-progress.md`. Its "Notes for the next chat" has practical tips (tests under `xvfb-run -a`, patch sizes, Scale numbers).
- **The decisions log:** `claude/decisions-to-review.md`.
- **The user's list, in their own words:** `claude/stage-8-future-list.md`, with their Q&A answers. This brief turns it into requirements. Where the list and this brief differ, the brief wins.

**Earlier decisions.** The user approved S1 to S5 earlier. Stage 6's and Stage 7's decisions (S6-1 to S6-41, S7-1 to S7-133) haven't been reviewed: keep the ones this brief doesn't change. Several steps here change Stage 7 decisions on purpose (the toolbar, the Icons section, the left panel order, Hex details). When a step changes any earlier decision, put its id in the progress note.

## Constraints

- Everything in section 3 of `claude/standing-rules.md`: the platform (Windows 11 with `py main.py`, also macOS and Linux; Python 3.9 or newer; tkinter; Pillow optional at startup), the dark theme, generic shapes only, no autosave, backups or recent files, fog of war parked, the left-hand keyboard philosophy, simple on start-up, and floating panels for anything new.
- Only the main thread touches tkinter.
- Don't fix older known issues unless a step changes that code anyway. The user has parked the Stage 7 known issues for later.
- Comment logic that isn't obvious. Leave no dead code. Removing the Fill tool (8.07) and moving the icon library (8.09) mean removing their old code, not leaving it unused.
- **Old maps** from Stages 1 to 7 must open without errors and keep all their data. The map file can stay version 2 with new keys; unknown keys must still ride along.
- **Levels and Scales:** everything per hex in this stage (icon tags, moving hexes) must work on every Level and Scale, through the sheet API.
- **The user's settings** from Stage 7 (section order, stashed items, floating places, shortcuts) must load without errors. Where this stage changes a default the user may have saved over, the step says what happens.

---

## The steps

**Overview**

| Steps | Theme |
|---|---|
| 8.01 to 8.04 | The left panel, the window, the hover window, dialogs |
| 8.05 to 8.06 | Hex details: sections, then the split |
| 8.07 to 8.14 | The toolbar: order and names, palettes, icon palettes, icon tags, the Tag brush strip, Erase feedback, the Move tool |
| 8.15 to 8.16 | Imported images |
| 8.17 | The launcher, then hand back |

### 8.01 Left panel defaults, and gaps in the View section

**The new default order**, top to bottom:

| Place | Section | Starts |
|---|---|---|
| 1 | Find | stashed |
| 2 | View | open in the panel |
| 3 | Overlays on selected hex | stashed |
| 4 | Layers | open in the panel |
| 5 | Grid | open in the panel |
| 6 | Icons | open in the panel |
| 7 | Tags | open in the panel |
| 8 | Tag priority | stashed |

- Stashed sections show as their small square buttons at the top of the left panel (7.27), and unstash into their place in this order.
- **The user's own setup:** apply this order and these stashes **once**, the first time Stage 8 starts, over whatever Stage 7 saved, and record in the settings that it has run. After that, the user's own changes are kept as usual.
- Add **View > Reset Panel Layout**, which puts back this default order, these stashes, and the default places of floating panels.

**Gaps between hexes:** add a **"Gaps between hexes"** checkbox to the View section. It is the same setting as the View menu's item (S1-26), kept in step with it, and greyed in Annotate and Showcase as the menu item is (S4-21).

### 8.02 The window keeps its size

- Opening or folding a left-panel section must **never change the size of the main window**. Today folding and unfolding sections can make the window grow or shrink.
- When the sections are taller than the panel, the panel scrolls (wheel and scrollbar), as it already does on short screens.
- The user changes sizes only by dragging: the window's own edges as usual, and a **draggable divider** between the left panel and the map that sets the panel's width. Remember the width in the settings.
- Check the right panel (Hex details) behaves the same way.

### 8.03 The hover window can dock in the left panel

- By default the hover window stays where it is: floating over the map, bottom-left (S1-24, 7.25).
- Give it a **dock** control in its header. Docking puts it in the left panel as a section that follows the standard section rules: it folds, reorders by dragging its header, stashes and pops out. When docked it goes in at the **very top, above Find**.
- Undocking (from the section's header) returns it to floating, at its last floating place.
- Docked or floating is remembered between sessions.
- Docked, it still shows the hex under the pointer, as it does today.

### 8.04 Dialogs open centered, and Clear Paint asks first

**Centered dialogs**
- Every dialog and pop-up window opens **centered on the screen the main window is on**, not at the top left. That includes message boxes and questions where Tk allows it, the tag editor, palette and swatch editors, the icon editor, the rule builder, the Shortcuts window, Placeholder Names, the link and Export dialogs, the details pop-up, and the Scale and Level dialogs.
- Use one shared helper for this rather than code in each window.
- Windows that remember their own place (separate pop-out windows, 7.28) open where they were. If a remembered place is now off-screen (a monitor was unplugged), center it instead.

**Clear Paint**
- The **Clear Paint** button at the right of Paint's toolbar asks first: "Clear all paint on this Level and Scale? You can undo this." with **Clear** and **Cancel**, and a **"Don't ask again"** checkbox.
- **Help > Show Warnings Again** turns the question back on. Build it so any later "don't ask again" question can use the same setting and the same Help item.

### 8.05 Hex details: sections you can fold and reorder

Hex details (Paint's panel, Annotate's floating panel, a popped-out panel and the double-click pop-up) becomes a stack of **sections**, each with a header that folds it ("you should be able to minimize everything"):

| Default order | Section | Holds |
|---|---|---|
| 1 | Coordinates | the one-line readout with More (7.01) |
| 2 | Name | the name box |
| 3 | Links | links to other hexes (7.18) |
| 4 | Fields | tag fields and hex-only fields, with "+ Field for this hex" |
| 5 | Icons | the hex's icons and Edit icons |
| 6 | Tags | the tag checklist with its buttons (7.11), color and icon tags, Keep and Block, and "Use the big hex's paint and tags" |

- Decide where the attachment goes (for example in Name, under the name box), and log it.
- **Drag a section's header** to change the order, with the same dragging as the left panel (7.26, `drag_reorder`). A click still folds it. Order and folds are remembered in the settings and shared by every place Hex details shows.
- **The Notes** aren't in this list: 8.06 gives them their own side.
- **A hover explanation for Fields:** pointing at the Fields section's header (and at its empty-state text) shows this tooltip, word for word. The user calls this text "E3423444":

  ```
  A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, search and compare the same fact across hexes.
  Examples:

  * An "Explored" yes/no field on every biome hex lets a rule mark unexplored hexes so the party's progress shows on the map.
  * A "Controlled by" pick-from-a-list field holding your factions lets Find show every hex the Cult of Kurtulmak holds.
  ```

  Wrap the tooltip to a sensible width; keep the words, line breaks and bullets as they are.

### 8.06 Hex details: notes on their own side

- Hex details splits **down the middle**: the **Notes** fill the whole right side, and the sections from 8.05 fill the left.
- A **draggable divider** sets how much each side takes. Remember it in the settings.
- **Each side scrolls on its own** (wheel and scrollbar).
- **Automatic by width:** when the panel or window is too narrow for two useful columns, the Notes go below the sections instead, as one column. Choose the width where it switches and log it. Paint's docked right panel is narrow, so it will usually be one column there, and the double-click pop-up and a popped-out panel will usually be split.
- Notes can be folded like a section, in both layouts.
- With several hexes selected, the Notes side shows the mixed state as today.

### 8.07 The toolbar: new order and names, and Fill moves into the Paintbrush

**The tools, left to right** (Paint's toolbar and Annotate's floating toolbar):

| Place | Tool | Was | Keys |
|---|---|---|---|
| 1 | Select | Select | `Q`, `1` |
| 2 | **Paintbrush** | Paint | `W`, `2` |
| 3 | **Icon Stamp** | Stamp | `S`, `3` |
| 4 | Tag brush | Tag brush | `T`, `4` |
| 5 | Move (from 8.14) | (new) | `V`, `5` |
| 6 | Erase | Erase | `E`, `6` |

- **The Fill tool goes.** With the Paintbrush, **Shift+click** fills instead: it fills from the clicked hex exactly as the Fill tool did (S1-10), as one undo step. Decide whether Shift+drag fills each hex it passes or only the first, and log it. Shift+wheel still steps through the palette (7.10).
- **Keys:** the number keys follow the new order. Letters stay on the tools they had; `R` (Fill's key) is now free. Keep a user's own key changes (S5-1); a key the user gave the Fill command is dropped. Update the Shortcuts window, menus, tooltips, Help > Controls, the tool hints and every message that names a tool.
- Rename everywhere the user sees the names: "Paintbrush", "Icon Stamp".
- Until 8.14, place 5 is empty and `V` and `5` do nothing.

### 8.08 Palettes: Terrain & Biomes by default, Basic, and the + hexagon

**Renames and the default**
- Rename the built-in "Terrain / biomes" palette to **"Terrain & Biomes"** and make it the **default**: new maps use it, and so does a map with no palette chosen.
- Rename today's "Default" palette (the original 12 colors) to **"Basic"**, and move it a few places down the palette list (for example after Terrain & Biomes and Muted Terrain). Log the final order.
- Keep both palettes' ids, so maps that chose them still find them.

**The + hexagon**
- At the far right of every palette's swatch strip (Paint's toolbar and Annotate's strip), draw a **hexagon with a "+"**.
- Clicking it opens the **swatch editor** (7.07) for a new swatch in that palette: its color (or photo), its icons and its tags. OK adds it at the end of the strip and selects it. Undoable.
- Built-in palettes are read-only (S3-1). On one, the + first offers to make an editable copy ("Terrain & Biomes (copy)"), switches to it, and adds the swatch there. Log the exact wording.
- Air and Void stay first in every strip (7.17).

### 8.09 Icon Stamp: icon palettes

The Icon Stamp should work **nearly the same as the Paintbrush**, with icons instead of colors.

**Its options row**
- A **palette dropdown** and a **strip of icons**, like the Paintbrush's palette dropdown and swatch strip, with the same scrolling.
- Clicking an icon picks it for stamping. Pointing at one shows its name (and, from 8.10, its tags) in the status bar.
- The **+ hexagon** at the far right adds an icon to that palette: it opens the icon editor's single-icon mode (as for tag icons, S2-16) to make the icon, and from 8.10 a Tags area. Built-in icon palettes are read-only and offer a copy first, as in 8.08.

**Icon palettes**
- Built-in icon palettes made from the starter icons (generic shapes only), at least **"Shapes"**, **"Arrows"** and **"Monochrome"** (for example the shapes and symbols drawn in white and in black, with no color). Add others if the starter set suggests them (letters and numbers, symbols), and log them.
- The user's own **icon presets** (S2-14), position presets included (7.08), become the user's own icon palette(s), kept in `user_data/`. Decide how presets map to palettes (for example one "My icons" palette, with presets moving between palettes), and log it.
- Icon palettes can be made, renamed, duplicated, reordered and deleted, like color palettes. Decide whether they get their own manager or share Edit > Palettes... with a Colors / Icons switch, and log it. All of this is undoable and Paint only, like palette editing (S4-17).
- Dragging an icon from the strip onto the map works as dragging from the Icons panel did (S2-12, 7.08).

**The left Icons section**
- **The icon library leaves it.** Its icons now live only in the Icon Stamp's strip.
- It keeps **"Stamp at the hex center"**, and gets the **"Link icon to tag"** menu in 8.10.

**Storage:** placed icons still carry their full look (S2-14), so a map without the palette still draws them. Decide whether maps carry copies of the icon palettes they use (as color palettes do, S3-2), and log it. 8.10 needs the answer.

### 8.10 Icons carry tags

This mirrors "colors carry tags" (7.04).

- Any icon in an icon palette can carry **any number of tags**. Give icons in palettes stable ids if they don't have them.
- Stamping an icon **links** the placed icon to it. The hex then **inherits the icon's tags live**: change the icon's tags and every hex with that icon follows.
- The link ends when the placed icon is removed (Shift+click with the Icon Stamp, Shift+click with Erase, the icon editor). Unlinking it from copies (S2-6) also ends it. If the palette icon is missing, the hex keeps the icon and inherits nothing. Log what you decide.
- **Inherited icon tags behave like any other tag**, as color tags do: rules, placeholders, search and the Find filter, the hover window and the Showcase card, fields, movement and elevation (for tags whose Advanced switch is on). Mark them with an **"icon"** badge whose tooltip names the icon; right-click offers **Block on this hex**.
- **The "Link icon to tag" menu** in the left Icons section: pick an icon from any icon palette and tick the tags it carries. When a tag is added and the open map already has hexes with that icon that aren't linked to it, ask: "Also add [tag] to the N hexes that already have this icon?" Yes links them. Undoable.
- The + hexagon's icon editor (8.09) gets the same Tags area.
- **Scales:** decide whether small hexes inherit icon tags from their big hex's icons (icons themselves aren't inherited, S6-22), and log it.

### 8.11 The Tag brush gets a tag strip

The user kept the Tag brush after hearing why it helps: it puts tags that aren't terrain (faction territory, "explored", "haunted", a road) across many hexes without changing their colors, and Shift-drag takes them off again.

- Its options row gets a **strip of tags**, like a palette strip: each tag as a small chip in its look's color (or a plain chip when it has none), with its name.
- The strip holds **pinned tags** first, then the **most recently used** ones. Decide how many recent tags show, and log it.
- Clicking a chip makes it the brush tag. The tag tree's selection follows, and Shift+W/A/S/D (7.10) still walk the tree.
- The **+ hexagon** at the far right pins a tag (pick it from the tree), or makes a new one. Right-click a chip to unpin it.
- Pins are kept in the settings (they are tag ids; a pinned tag that's missing from the map is skipped).
- Annotate's toolbar shows the same strip in place of its tag menu.

### 8.12 Erase shows what it will erase

- With Erase active, its options row (where a palette strip sits for the Paintbrush) shows a **live legend** of what a click will erase right now: Paint, Icons, Tags, and with Ctrl+Alt also Name and notes, Fields, Attachment, Keep and Block, and Links.
- It follows **Shift, Ctrl and Alt as they are pressed and released**, before any click, with a short name for the current mode (for example "Erase paint" or "Erase everything"). Use the table in 7.09. On macOS, Cmd and Option.
- The hover outline's color (7.09) stays as it is.
- Annotate's toolbar shows the same legend.

### 8.13 Moving hexes: the model

Moving is new: today a hex's data always stays on its coordinates. This step adds moving to the document, with tests; 8.14 adds the tool.

**What moves**
- **Everything a hex holds:** paint and its color link, hand tags, icons (with their icon links), name, notes, field values and hex-only fields, the attachment, Keep and Block, Stage 6's "own" flags, and its **links**.
- **Links follow** (the user's "links that survive moving hexes"). The far end of every link, on any Level, now points at the new place. This covers two-way, one-way (both directions) and same-Level links, including links between two hexes that move together.
- Rule tags aren't moved; they are worked out again at both the old and the new places.

**The three modes** (the user asked for these; 8.14 chooses them with keys)

| Mode | What happens |
|---|---|
| **Move** | The hexes move. The places they leave become blank. Whatever was at the destination is overwritten. |
| **Swap** | The moved hexes and the hexes at the destination trade places, so nothing is lost. Links on both sides follow. |
| **Duplicate** | Copies go to the destination and the originals stay. Whatever was at the destination is overwritten. Decide whether copies take links (a link joins exactly two hexes, so probably not), and log it. |

- A move, swap or duplicate is **one undo step**.
- It works on the sheet on screen (one Level and Scale). Decide what happens to small hexes inside moved big hexes, and to moving where the destination falls outside the grid (for example refusing, or growing the map as auto-expand does), and log both.
- Moving is a hex edit: decide which modes allow it (Paint certainly; Annotate as it allows other hex edits, S4-16), and never Showcase.

### 8.14 The Move tool

- **Move** is tool 5 (`V`, `5`), between the Tag brush and Erase.
- **Press on a hex and drag.** If the hex is part of the selection (made with Select), the whole selection moves together; otherwise just that hex.
- While dragging, a **ghost** of the moving hexes follows the pointer, snapped to the grid, and the destination hexes are outlined.
- **Keys choose the mode, and the drop seals it:**

  | Held while dropping | Mode |
  |---|---|
  | nothing | Move |
  | Shift | Swap |
  | Ctrl (Cmd on macOS) | Duplicate |

  Don't use Alt: Alt+click dives into a Scale (S6-27).
- **Make the mode known as the keys are pressed:** the Move tool's options row shows the current mode and what the drop will do ("Move 4 hexes: 2 will be overwritten"), updating live as Shift and Ctrl are pressed and released. The ghost's color and the cursor change with the mode too.
- **Esc** while dragging cancels. Releasing over the hexes' own place does nothing.
- The tool hint and Help > Controls describe the modes.

### 8.15 Imported images: image layers

The user wants to bring in a picture (a reference map to trace, say) and "treat this like adding a layer of hexes, but without any hexes".

- **File > Import Image...** (and an **Add image** button in the Layers section) adds an **image layer** to the Layers list. It sits in the stack like a Level: it has an **eye** and an **opacity** control (7.16), and it can be **dragged above or below Levels** (7.12). It has no hexes, so it is never the working Level.
- Rename and Delete work as for Levels. Everything is undoable. Adding, moving and deleting image layers is Paint only, like Levels (S6-4).
- The image is **stored in the map file**, like photos (S3-5). Decide the largest size kept (for example 4096 pixels on the longer side) and the format, and log them.
- It needs Pillow, offering to install it as today. Without Pillow, a map with images still opens and edits; the image layers show as a plain outline and a note.
- Old builds keep the layer's data as unknown keys.

### 8.16 Imported images: placing them on the map

**Where it shows**
- An image is **tied to the land**: it has a position, size and rotation in the base Scale's coordinates. So it shows on **every Scale**, at the right size and place, like a traced reference map. Below the base, only the part under the hexes on screen is drawn.
- A **View** setting (in the View section and the View menu), **"Show images on other Scales"**, on by default, hides each image on every Scale except the one it was added on.
- It draws in the stack at its place in Layers, at its opacity, under or over the Levels around it.
- Showcase shows image layers as they are set. Export's "As shown" (7.24) includes them; "This Level only" leaves them out.

**Changing it**
- Selecting an image layer in Layers shows **handles on the map**, like the icon editor's (S2-10): drag inside to **move**, drag a corner to **resize** (Shift keeps the proportions), drag the round knob to **rotate** (Shift snaps to 15 degrees). Number boxes in the Layers section give exact position, size and rotation.
- A **Lock** box per image stops it moving by accident. A new image starts unlocked and fitted over the visible map.
- Each drag is one undo step.

**Speed:** draw the transformed image once per zoom level and cache it (as photos do, S3-10), and draw only the part on screen. Panning and painting must not noticeably slow down with an image shown.

### 8.17 The launcher: Click here to start.exe

Build `Click here to start.exe` exactly as **section 1 of `claude/standing-rules.md`** describes: a Windows program next to `main.py` that starts the app with pythonw and no console window, finds Python the same way the user's own checklist launcher does, watches the first 30 seconds and shows Python's error, and says what to do when no Python is found.

- Its source goes in `launcher/` (`launcher.c`, `launcher.rc`, the manifest, the `.ico` made from `assets/icon.png`, and `build.md` with the Zig command).
- Check the result is a 64-bit Windows program with the GUI subsystem. If Wine is available, test it with a stand-in pythonw; if not, write "the launcher is untested on Windows" under known issues.
- If `main.py` doesn't take a map file on its command line, decide whether to add that now (so a `.hexmap` dropped on the launcher opens), and log it.

**Then hand back:** see below.

---

## Parked (do not build)

These are in `claude/parked-tasks.md` and the user's checklist:
- placeholders that combine several tag categories
- calculated fields
- the multiplayer update: fog of war (which will use elevation), the party's transportation method, player interactions
- fixes for Stage 7's known issues: short floating pop-outs that cut off, floating panels overlapping, stashing Annotate's toolbar, pop-outs in Annotate and Showcase, tag icons repeating on small hexes, small hexes inheriting field values, the Layers section's counts below the base Scale, and the first use of a tag on a big map

## Testing

- **Every step:** the whole suite passes, with new tests for the step: unit tests where possible, GUI tests where needed. Put them in `tests/test_stage8.py` (a class per step) and `tests/test_gui_stage8.py` (one GUI test per step, in order).
- **Worth a unit test in particular:**
  - moving, swapping and duplicating: every kind of hex data arrives, links on other Levels point at the new place (two-way, one-way both ways, same-Level, and two linked hexes moving together), undo puts everything back, saving and reopening
  - icon tags: live inheritance, removing the icon, a missing palette icon, Block, rules and search
  - image layers: position on two Scales, the "other Scales" setting, the stack order with Levels, saving and reopening, a map with an image opened without Pillow
  - the one-time left-panel reset runs once and keeps later changes
- **At the end:**
  - Run on Python 3.9 and 3.12, with and without Pillow.
  - Take screenshots of every new or changed screen in `ai-docs/screenshots/stage-8/` and list them in the hand-off.
  - A performance check with `dev-tools/perf7.py` (copy it to `perf8.py` and add rows): a pan step and painting and tagging one hex at 2,500 and 10,000 hexes, against Stage 7 on the same machine; panning with an image layer shown at 50%; and dragging a 100-hex selection with the Move tool.
- **Tests of old behavior:** update the tests that check behavior this stage changes, and list each one in the hand-off. These include the Fill tool and its key, the tool order and number keys, the Default palette, the Icons panel's library, the left panel's order, the hover window, Hex details' layout, and Clear Paint without a question.

## What to hand back (after 8.17)

Follow section 4 of `claude/standing-rules.md`: **the user gets one file**, and everything else goes in the project.

1. **The one file for the user:** `hexmap-stage8.zip`, the complete folder, with `Click here to start.exe` at the top next to `main.py`, and `README.md`, `ai-docs/handoffs/stage-8-handoff.md` and `DECISIONS_TO_REVIEW.md` inside. Send nothing else as a file.
2. `ai-docs/handoffs/stage-8-handoff.md` (in the zip, and in the project as `claude/stage-8-handoff.md`), covering:
   - what each step built
   - test results and the performance table
   - a plain-language checklist for trying everything, starting with double-clicking the launcher
   - the final shortcut table
   - conflicts with earlier decisions, by id
   - the tests you changed
   - known issues
   - "For the next stage": notes on how the new code fits together
   - "Where everything is": the project paths in item 5
3. `DECISIONS_TO_REVIEW.md` (in the zip, and in the project as `claude/decisions-to-review.md`): add the S8 items from the progress note, and mark which earlier decisions Stage 8 changed.
4. `README.md` (in the zip), updated with:
   - getting started: double-click `Click here to start.exe`, with the "Windows protected your PC" note (More info, then Run anyway); `py main.py` and `python3 main.py` still work
   - the new toolbar, its keys, Shift+click to fill, and the Move tool's modes
   - icon palettes and icons that carry tags, and the Tag brush strip
   - the left panel's order, the docked hover window, Reset Panel Layout and Show Warnings Again
   - Hex details' sections and split
   - imported images
5. Save to the project:
   - `claude/stage-8-handoff.md`
   - the updated `claude/decisions-to-review.md`
   - a full Stage 8 bundle under `claude/hexmap-stage8/`: the edits to the Stage 7 folder, the new files (the launcher's source as text) and a manifest, with a `how-to-unpack.md` that says how the launcher's binary files are handled (standing rules, section 1)

   Once the bundle is saved and checked, **delete the Stage 8 step patches** (`claude/hexmap-stage8/step-8.*`), as standing rules section 4 says. Mark the progress note "Stage 8 complete".
6. In your last reply, say in a few lines what the zip is and where the hand-off and decisions are in the project. Then stop.

## Questions

Don't ask any. The only thing you ask the user for is read access to the Stage 7 folder at the start. When something isn't covered, make the sensible choice, log it as an S8 item in the progress note, and carry on.
