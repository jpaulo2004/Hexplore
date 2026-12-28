# Developer Brief: Hexplore, Stage 13: the new screen, part 2

## Your role and goal

You are a senior developer at home in both Python and web screens (HTML, CSS and JavaScript), continuing **Hexplore** (internally the Hex Map app, package `hexmap`), a map-making tool for worldbuilding, tabletop RPG hex crawls, and board or war game design.

**Where Hexplore is.** On 2026-12-01 the user picked **path C** (`claude/online-play-notes.md`): Hexplore is an **engine** (the plain-Python model, with its tests) and a **screen** rebuilt with web tools, which opens in an app window of its own. The rebuild takes four stages, 12 to 15 (`claude/rebuild-plan.md`). **Stage 12**, the latest finished stage on GitHub, built the first part: the engine's door, the window, the whole map, the frame, File and Edit, the shortcuts, the themes with eleven light ones, the hover window, Select and the Swatch Tool (`claude/stage-12-handoff.md`). The user's main goal, in their words: "my main goal with everything we do is qol".

**This stage builds the second part of the new screen: the other tools and their strips.**
- first, **drop shadow ends as the user's picture shows them** (13.00), a fix to Stage 12;
- **the Icon Tool** (13.01), with **three new built-in icon palettes** of the user's landmark icons (13.02);
- **Move** (13.03);
- **the Route Tool**, with the route under the pointer lighting up (13.04);
- **Erase**, with its options row on one line and no Tags chip (13.05);
- **the Portal Tool**, with its marker window (13.06);
- **the preview card** when the pointer rests on an item in a strip (13.07 to 13.08);
- **holding Space to freeze every hover effect** (13.09);
- **the two launchers,** then hand back and push (13.10).

**The old screen stays** (confirmed 2026-12-01). Until the rebuild ends (Stage 15), `Click here to start.exe` and `py main.py` open the tkinter screen as Stage 11 built it, and `Click here to start (new screen).exe` or `py main.py --new-screen` opens the new one. Both open the same maps and share the user's data. Build nothing new in the old screen (the exceptions are named where they come up).

**Not in this stage** (`claude/rebuild-plan.md`): Stage 14's left panel sections (Layers, Scales, Tags, Icons, Overlays' Range), Find, Hex details with its tag buttons, image layers' handles and crops, the Paint, Annotate and Showcase modes (with Annotate's strip), and popping out and reordering panels; Stage 15's editor and dialog windows (the palette windows, the icon editor with picture icons, the swatch editor, Auto-tag Rules, Placeholder Names, Shortcuts, the theme editor, Elevation Shading, Export, Help) and the switch-over. Online play comes after the rebuild.

**Your session may end at any moment.** So the stage is cut into 11 small steps, 13.00 to 13.10. Each step ends with a working, tested app pushed to the stage's work branch and then onto `main` on GitHub, so that a new chat can carry on exactly where you stopped. Read "How to work" before anything else, and follow it on every step.

**No checkpoints** (confirmed 2026-12-02). Run straight through all 11 steps and hand back at the end, without stopping to wait for the user.

**The code lives on GitHub only** (the user, 2026-11-29: "we are now using github"). You start from the repo and push each step to the work branch `stage-13-steps` and then onto `main` as soon as its tests pass (the user, 2026-12-04: "the end of every step should be merged into main"); the project holds docs, never code (`claude/standing-rules.md` sections 2 and 4).

---

## How to work

### Starting or resuming

1. **Check for a progress note.** Open `claude/stage-13-progress.md` in the project attached to this chat.
   - If it doesn't exist, you are starting. Create it from the template below.
   - If it exists, you are resuming. It lists the steps already done; don't redo them.
2. **Get the code** from GitHub (`claude/standing-rules.md` section 2): attach the user's private repo with the `add_repo` tool (owner `jpaulo2004`, repo `Hexplore`, push access) and clone `https://github.com/jpaulo2004/hexplore`. Keep the remote URL **lowercase**. Branch `main` holds Stage 12 ("Hexplore Stage 12", `692466a`), a docs commit (`941cabd`) and, since 2026-12-04, step 13.00 (`10b3a27`, put on `main` by the director at the user's word). The work branch `stage-13-steps` already exists and holds 13.00.
   - If you can't attach the repo, ask the user for read access to their unzipped Stage 12 folder and copy it. Don't change anything there.
   - **The user's own data:** the repo's `user_data/` is Stage 10's. Don't ask the user for theirs: the zip and the commit carry the repo's, and the user copies their own `user_data/` over it when they unzip, as before (confirmed 2026-12-02).
   - When resuming, fetch the work branch `stage-13-steps` and `main` (standing rules section 2) and continue from the branch's last commit; check that `main` has it too.
3. **Run the tests.** The count must match the last one in the progress note. Stage 12's were **859 passed and 1 skipped with Pillow (860 run); 859 run with 18 skipped without**, 123 of them in Chrome, on Python 3.9 and 3.12. The one skipped with Pillow is the Starter Map test: set `HEXPLORE_STARTER_MAP` to the project's `Starter Map.hexmap` (copied out with `project_read`, `original: true`) to run it too.
4. **Use git.** Work in the clone: one commit per step, pushed to `stage-13-steps` and then onto `main` (standing rules section 2: `git -c push.negotiate=true push origin stage-13-steps:main`); 13.10's commit is "Hexplore Stage 13". Keep `__pycache__/`, `*.pyc`, screenshots, browser profiles, test output and the built exes out of the step commits (`.git/info/exclude`).

### Each step

1. **Build only that step.** Don't start the next step's work. Read what its **Read** line names first.
2. **Test it.** Add or update tests for the step, then run the whole suite.
3. **Save it.** When everything passes, commit and push to `stage-13-steps`, then put the commit on `main` (standing rules section 2).
4. **Update the progress note** only after both pushes are checked: one line. The note must never list a step that isn't on `main`.
5. **If you can't finish,** don't push a half-done step. Under "Notes for the next chat", write what you tried.
6. **Then go straight on** to the next step. If the user writes to you in the middle, deal with what they say as a sub-step (13.05a, 13.05b) with its own commit and note line, then carry on.

### The progress note: `claude/stage-13-progress.md`

Keep it short, using this template:

```
# Stage 13 progress
Base: GitHub main <hash> (Stage 12; tests: 859 passed, 1 skipped)
Work branch: stage-13-steps (each step also on main)

## Done
- 13.00 Drop shadow ends. Commit: <hash>. Tests: N passed, M skipped; K in Chrome.

## Next
- 13.01 The Icon Tool

## Notes for the next chat
- a few lines at most; longer working notes go in the branch as `ai-docs/planning/stage-13-dev-notes.md`
```

There is no decisions log (standing rules section 4). Make each call, comment it in the code where it isn't obvious, and keep a short list, in the dev notes, of the ones the user would notice: they become the hand-off's **Choices you might notice**.

### Only at the very end, after 13.10's launchers

Write the README and the hand-off. Don't write them during the steps. See "What to hand back".

---

## Read before writing code

- **Now:** this brief and `claude/standing-rules.md`, all five sections; then `claude/stage-12-handoff.md`, "For the next stage" (how the engine's door and the screen work, and "What Stage 13 should reuse") and "Choices you might notice".
- **At each step:** its **Read** line names the docs and sections it needs. Read them when you start that step, and only the sections named; search a doc for anything else (`project_search`, or grep in the clone). Where the user's list (`claude/stage-12-future-list.md`) and this brief differ, the brief wins.
- **The old screen is the specification.** Where this brief says "as today", run the tkinter screen (`py main.py`, under Xvfb) beside the new one and match it, look and behavior, unless a step says otherwise. Its hand-off is `ai-docs/handoffs/stage-11-handoff.md` in the clone: its "Shortcuts" section has the keys and every tool's mouse gestures, and the Erase table.
- **The new screen's own pieces are Stage 12's:** build on them rather than beside them (the requests and their `stroke.*` pattern in `hexmap/door.py`, `LAYERS` in `hexmap/screen/map.js`, the strip and chips in `swatches.js`, the marks canvas in `select.js`, `Floater` and `Section` in `floating.js` and `panels.js`, `commands.js` and `keys.js`, the questions in `dialogs.js`, the test bench in `tests/chrome.py` and `tests/stage12_helpers.py`).
- **The user's map:** `Starter Map.hexmap` in the project's files (`project_read` with `original: true`), a real map to test and take screenshots with. Don't change it in the project.

**Earlier decisions.** The user doesn't review decisions any more (2026-12-01). Stage 12's choices are in `claude/stage-12-handoff.md`, "Choices you might notice"; earlier stages' are history in the repo, `ai-docs/planning/decisions-S1-S11.md`: grep it for an id when a step touches one; don't read it whole. Some steps change what earlier stages built on purpose: Stage 12's shadow band ends (12.06, changed by 13.00), Erase's legend and its box (S10-44, S11-74), and the strips' item tooltips (9.06) where the preview card takes their place. When a step changes something an earlier stage built on purpose, say so under **Choices you might notice**.

## Constraints

**Everything in `claude/standing-rules.md`.** What is new or different for this stage:
- **Third-party code:** none unless it saves a great deal; if you use any, copy it into the repo with its license and name it in the hand-off.
- **The engine does the work,** as in Stage 12: every stamp, move, erase, route and portal is a request the engine runs through the Document as today (`Document.begin` and `commit`, so undo, `allows(kind)` and `EditBlocked` work as they do now), and the screen is sent what changed, worked out. A drag is one undo step (the `stroke.*` pattern). The words the old screen shows for a tool (its hints, the status bar's lines, refusals) come from the engine, as the hover window's do (`hexmap/describe.py`).
- **One copy of each piece of geometry:** route joints and strokes (`route_joints.geometry`), pattern and landmark marks (`patterns.placed`) and icon shapes stay in Python; small hex math (a hex's corners, the hex or corner under the pointer) may live in both, with a test that they agree.
- **Text:** the new screen says what the old one says, where the old one says it (the no-taglines rule). New words only where this brief gives them.
- **Keys:** this stage adds one shortcut, **Space** (13.09). The tool keys Stage 12 kept for them now work: Icons `3`, Move `4`, Erase `Q`, Routes `W`, Portals `E` (Southpaw `8`, `7`, `P`, `O`, `I`), and each tool's own keys work only in that tool (S7-45).
- **Only what works** (Stage 12's rule, confirmed 2026-12-01): the screen holds only what is built. **Not yet** (Stage 15, with the palette windows): the strips' **+** and the right-click menus of your own palettes' items (Edit icon..., Rename..., Remove from palette; Edit style..., Rename..., Delete), and **Edit icon palettes...** and **Edit route palettes...** at the end of the palette pickers. Nothing stands in for them, and nothing is greyed out as "coming later"; the hand-off's table says when each comes (confirmed 2026-12-02).
- **Speed:** measured in Chrome with `dev-tools/perf12.py` (keep its name; add the new rows in `hexmap/screen/perf.js`), beside Stage 12's numbers for the rows it already had, run on the same machine. The targets of standing rules section 3 hold for every new row.
- **Both screens, one set of files:** a map changed by any tool of the new screen opens in the old one with nothing lost, and the other way round (the map file stays version 2; unknown keys ride along). Settings only the new screen has get keys of their own (list them in the hand-off).
- **The old screen:** keep it working exactly as before, with its tests passing. It changes only where 13.00, 13.02 and 13.09 say. List every old test you change and why.
- **Known issues:** don't fix older ones unless a step changes that code anyway. In the hand-off, list which of the old screen's known issues about these tools the new screen doesn't have.

---

## The steps

**Overview**

| Steps | Theme |
|---|---|
| 13.00 | Drop shadow ends, as the user's picture |
| 13.01 to 13.02 | The Icon Tool, and the landmark palettes |
| 13.03 to 13.06 | Move, the Route Tool, Erase, the Portal Tool |
| 13.07 to 13.08 | The preview card |
| 13.09 | Holding Space |
| 13.10 | The launchers, hand back, GitHub |

### 13.00 Drop shadow ends, as the user's picture

**Read:** `claude/stage-12-handoff.md`, "Choices you might notice", the line "Differs from your picture (12.06)"; `claude/stage-12-future-list.md` section 1; in the clone, the picture `ai-docs/mockups/stage-12/1-shadow-ends.png`, Stage 12's `ai-docs/screenshots/stage-12/03-shadow-ends-your-picture-and-the-new-screen.png`, and `band_shapes` in `hexmap/shadows.py`.

Shown screenshot 03 with the differences circled, the user picked "Like my picture (Recommended)" (2026-12-02; its note: "Straight down, in line with the higher hex's side; fixed as Stage 13's first step"). Stage 12 matches the picture except at a corner where a band stops and no band carries on: there the picture ends the band straight down, in line with the higher hex's side, and Stage 12 runs it on along the lower hex's next side, so a dark point sticks out. Screenshot 03 shows it twice: at the foot of the lower V's right arm (Stage 12's hand-off lists it) and at the band's right end under the green hex (it doesn't).
- **Where a band stops at a corner,** look at the hex across this hex's next side there:
  - if that hex is **higher than this one**, or has **a band of its own along the higher hex's side** (the low corner of a zigzag, where two bands meet in one V), the end lies along the next side, as Stage 12 built it;
  - **otherwise the end follows the miter**, in line with the higher hex's side (that side's line, carried on through the corner, splits this hex's corner in half), as Stage 11 drew it there. Nothing sticks out past the higher hex's side.
- **The picture wins** (standing rules section 3): where these words and the picture disagree, build the picture's version, and list what you found under Choices you might notice.
- **Change it in the engine** (`band_shapes` and what feeds it, which now needs to know, for each stopping end, what the hex across the next side is), so the old screen's map, Showcase, export and the Elevation Shading window's preview get it by themselves, as with 12.06. On pointy-top and flat-top maps, at both widths, for every light position, and for Obstructed View shading (Same as elevation or Unique).
- **The check:** draw the picture's spot in the new screen at the picture's size (Hex borders off, light from Top, as screenshot 03 does), make a difference image against the picture, and look at every spot that differs: only antialiasing may. Put the picture, the new screen and the difference image side by side as `ai-docs/screenshots/stage-13/00-shadow-ends-your-picture-the-new-screen-and-the-difference.png`.
- Update the band-shape tests 12.06 added, and list them in the hand-off.

### 13.01 The Icon Tool

**Read:** `claude/hover-inventory.md` items 1, 5, 11 and 12; in the clone, `ai-docs/handoffs/stage-11-handoff.md` "Shortcuts" (Mouse, tool by tool), `hexmap/ui/icon_strip.py`, and the Icon Tool's clicks in `hexmap/ui/map_view.py` (`drop_icon_at`).

- **Icons (`3`) as today:** its options row: the icon palette picker (every built-in and own icon palette), the strip of the palette's icons (scrolling, Shift+wheel for the next or previous icon), and the icon in use at the row's end.
- **Stamping as today:** click or drag stamps the icon picked in the strip, a drag as one undo step; Shift+click removes an icon from the hex; dragging an icon from the strip and letting go over the map places it freely there. The tags an icon carries (8.10), placeholder names and auto-tags work as today, in the engine.
- **The strip's chips:** each icon drawn from its shapes as on the map (12.05), at today's chip size, built on Stage 12's chips (`swatches.js`: drawn once per item, size, display scale and theme).
- **On the map:** the hover outline in the accent color, and with Shift held the erase salmon (`claude/hover-inventory.md` item 1); the pointer a plus (item 5); the status bar's hint and the strip's lines as today (items 11 and 12).
- **Speed:** perf rows for a stamp, a stroke's next hex, and switching the icon palette.

### 13.02 Landmark icons: three built-in icon palettes

**Read:** `claude/stage-12-future-list.md` section 8, its last part, "In the app" (the earlier rounds only if you need them: where they differ, the later round counts, and the final icons are the files in `claude/landmark-icons/app/`); the three files `claude/landmark-icons/app/where-people-live.json`, `wonders-and-monuments.json` and `danger-and-mystery.json` (each under 35 KB, so one project read takes it whole); in the clone, `hexmap/patterns.py`, `hexmap/icon_palettes.py` and `hexmap/library_update.py`.

From the future list, section 8 (the user's catalog and picks over many rounds, their own drawings, then "Three broad ones" and "landmark > its name (Recommended)"). The rest of `claude/landmark-icons/` is the design tooling (tracing, the scrappy look, previews): you don't need it.
- **The designs:** copy the three files into the app as they are (for example `hexmap/landmark_data/`). Their format is the swatch patterns' (11.14): a pointy-top hex 200 units tall, centered on 0,0, y down; a string is a line stroked with the file's `line_width` (3.6 of 200) with round caps and joins; `[path, 1, ...]` is a filled shape, **even-odd** (holes stay open); `[path, 0, ...]` is a line; anything after the second item means nothing to the app. **Every line has the same width** (the user: "make all lines the same thickness").
- **A landmark icon works like a pattern icon** (reuse that kind, or make a sibling of it, and say which under "For the next stage"): at size 1 its hex is the map hex, on pointy-top and flat-top maps alike (turned on flat-top as 11.14 does); it can be moved, sized, turned and mirrored, stacked, saved to icon palettes, linked to tags and erased; it is drawn from its shapes at the size on screen (12.05), its line width scaling with it, never thinner than 1 pixel on screen. **No paint behind it:** they are icons, not swatches (the user: "i am only creating icons, NOT full swatches").
- **Its color starts as `#1a1a1a`,** kept as the icon's own color the way a pattern icon keeps Your own color, so the icon editor (the old screen's now, the new screen's in Stage 15) offers Worked out (darker), Worked out (lighter) and Your own color for it, as for pattern icons (confirmed 2026-12-02).
- **Three new built-in icon palettes,** read-only like the others, after Terrain Patterns and Underground Patterns, with exactly these names, icons and order:
  - **Where People Live** (12): city, village, castle, frontier outpost, camp, igloo, inn, trading post, harbor, lighthouse, windmill, signpost.
  - **Wonders & Monuments** (13): temple, ziggurat, pyramid, colossal statue, beacon, stone circle, volcano, waterfall, geyser, crater, whirlpool, oasis, blank signpost.
  - **Danger & Mystery** (12): evil tower, monster, battlefield, shipwreck, ruins, graveyard, dungeon, cave, crystal outcrop, rune stone 1, rune stone 2, rune stone 3.
- **Each carries one tag, "landmark" > its name** (as landmark > castle, landmark > rune stone 1), as icons carry tags (8.10). The starter tag library gets a **"landmark"** parent with the 37 tags; **the user's library gets them once** (with the backup and record of 11.15's update, `library_update.py`): a tag the user already has with that name under "landmark" is used, not doubled. The landmark tags get no icon look of their own.
- **The old screen:** it lists the three palettes and draws landmarks with its own pattern drawing, changed only as far as that takes (their line width, even-odd fills, their own color), so a map with landmarks looks the same in both screens; list those changes and the old tests they touch (director's choice: the user skipped the question in the readings round, 2026-12-02).
- **Older builds** (Stage 12 and before) open a map with landmarks and keep them (a pattern icon is written as an empty text icon, so older builds keep it); say in the hand-off what they show.
- **Speed:** a perf row for a pan step at 2,500 hexes, zoomed in, with a landmark on every hex.

### 13.03 Move

**Read:** in the clone, `hexmap/ui/move_tool.py`; `ai-docs/handoffs/stage-11-handoff.md`, "Shortcuts" (Mouse, tool by tool).

- **Move (`4`) as today:** press on a hex and drag it, or the selection it is part of, to a new place; a ghost of the hexes follows the pointer, snapped to the grid, outlined in the mode's color. The keys held on letting go choose what the drop does: none moves, **Shift** swaps, **Ctrl** (Cmd on macOS) duplicates. The options row says it as the keys go down and up (8.14, `MoveBar`). `Esc` cancels; letting go over their own place does nothing. One undo step, done by the engine (`Document.move_hexes`).
- **On the map:** the hover outline white, the pointer a four-way arrow; the ghost on the marks canvas (Stage 12's `select.js` overlays), never a redraw of the map while dragging.

### 13.04 The Route Tool, and the lit route

**Read:** `claude/stage-12-handoff.md`, "How the screen draws" (the layer order, `route_joints.geometry`); `claude/hover-inventory.md` item 2; in the clone, `hexmap/ui/path_tool.py` (its row and strip, drawing, and the right-click menu on a route).

- **Routes (`W`) as today:** its options row: the route palette picker, the strip of the palette's route styles (each chip as today's, built on Stage 12's chips), a divider and the placement switch (**Through** or **Between**: the hex, or its nearest corner).
- **Drawing as today:** drag to draw a route in the style picked; start near a route's end to extend it; end on another route's end to join them; `Esc` cancels the route being drawn. Joints come as one line or a confluence (11.03), worked out by the engine. One undo step per route.
- **Right-click a route:** its name, **Rename...** and **Change style** (the palette's styles), as today. Rename... asks for the name in a question box the screen draws in the theme, like 12.11's questions (confirmed 2026-12-02).
- **The lit route:** the route under the pointer (within a quarter of a hex of it) lights up, in white with the Route Tool (and in the erase salmon with Erase and Alt, 13.05), drawn in its place in `LAYERS` (the lit route's outline: over the borders, under routes). A hover changes only the light, never the map.
- **On the map:** the hover outline white, the pointer a crosshair; the status bar's hint and the strip's lines as today.
- **Speed:** perf rows for a hover with the lit route (10,000 hexes, 300 routes) and for a drawn route's next point.

### 13.05 Erase, with its row on one line and no Tags chip

**Read:** `claude/stage-12-future-list.md` section 3 (differences 3 and 4, and "Decided"); in the clone, `ai-docs/handoffs/stage-11-handoff.md` "Shortcuts" (the Erase table) and `hexmap/ui/erase_legend.py`; S10-44 and S11-74 in `ai-docs/planning/decisions-S1-S11.md` (grep).

- **Erase (`Q`) as today,** by the keys held (the Stage 11 hand-off's Erase table): nothing (Ctrl alone is ignored), the paint with the tags its color brings; **Shift** (Shift+Ctrl the same), the hex's own icons with their tags; **Alt** (Shift+Alt the same), routes: click a route to delete it whole, drag to erase the sections crossed, hexes stay; **Ctrl+Alt**, paint and icons; **Ctrl+Shift+Alt**, everything on the hex, hand tags included, and every whole route touching it. A click or a drag is one undo step. `Alt`+click doesn't show the next smaller Scale with Erase, as today.
- **The hover outline** by the keys held, changing at once as they go down and up: salmon `#ff8a80`; Shift orange `#ffb74d`; Ctrl+Alt bright red `#ff5252`; Ctrl+Shift+Alt white; Alt none (the route under the pointer lights in salmon, 13.04). The pointer is a dotted box (drawn as the screen's own pointer where the browser has none, as for the Portal Tool's target).
- **Make inherited icons permanent?** as today (11.16): unticked, the three icon rows also take off the icons the hex gets from its tags, its swatch and its routes' tags, on that hex only, and the lit Icons chip's tooltip says so; remembered (the setting the old screen keeps).
- **The options row,** from the user's picture (future list section 3: "not all differences between the 2 pictures", then "i made one more edit, removing the tag thing"). The picture itself isn't in the repo: build the row from the differences section 3 lists, as written here.
  - **The legend has four chips: Paint, Icons, Routes, & everything else.** No Tags chip. Each key lights the chips of what it takes, as today; Ctrl+Shift+Alt lights all four. The Tags chip's tooltip words about tags move into the "& everything else" chip's tooltip.
  - **"Make inherited icons permanent?" takes one line,** with the usual space between the box and its words. The keys line and the box move left to close the gap. In a narrow window the keys line gives way first, as S11-74 packs it.
- **The old screen** keeps its five chips and its two-line box (nothing new is built in it; confirmed 2026-12-02).

### 13.06 The Portal Tool

**Read:** in the clone, `hexmap/ui/link_tool.py` and `MarkerDialog` in `hexmap/ui/dialogs.py`; `claude/hover-inventory.md` item 4.

- **Portals (`E`) as today:** click a hex, then the hex it leads to, on this Level or another (Level down and up between the clicks, `Z` and `X`: the first hex stays marked); a dashed line from the first hex to the pointer; `Esc` cancels. The status bar's words as today ("Portal from ...: click the hex it leads to, on this Level or another (Z / X). Esc cancels.", and the refusals: the same hex, another Scale, a portal there already). One undo step.
- **The options row as today:** **Two-way** or **One-way** (remembered as today), a divider, and **Marker**: the marker new portals get.
- **The marker window** (shape, and a color or random hues) comes with the Portal Tool in this stage, opened by a click on the Marker chip, drawn by the screen in the theme, with today's title, words and choices ("Default portal marker"); the choice is kept in the settings as today. Build it so Hex details' Marker... (Stage 14) uses it too (confirmed 2026-12-02).
- **On the map:** the hover outline white, the pointer a target.

### 13.07 The preview card: swatches

**Read:** `claude/stage-12-future-list.md` sections 5 and 6; `claude/hover-inventory.md` item 31.

From the future list, section 6 (the user: "when you hover over a swatch for long enough, you get a magnified version of it with its information"; then "Same as tooltips", "Yes, and the card stays open" and "Every tool's strip"). Section 5's picture was the user's own design of it. The picture itself isn't in the repo: build the card from its description in sections 5 and 6, as written here (confirmed 2026-12-02).
- **When the pointer rests on a swatch** in the Swatch Tool's strip for the tooltip delay (today's 0.6 s), a card opens beside it, kept on screen as tooltips are. It stays open while the pointer is on the swatch or the card, and closes when the pointer leaves both.
- **The card replaces the strip items' tooltips** on the Swatch, Icon and Route Tools' strips (each item's status bar line stays), as it replaces Annotate's in Stage 14 (confirmed 2026-12-02).
- **The card** (the user's design, about 300 px wide, in the theme's colors):
  - the title **"Name (#rrggbb)"**, as "Badlands (#b8643f)";
  - a **large hex** (about 225 px across) painted with the swatch and showing its inherited icons, drawn with the map's own drawing; a photo swatch shows its photo in the hex; Air and Void show their symbol, large, with their names;
  - a fold **Inherited Tags & Fields:** each tag as its path with where it comes from, as "biome > badlands  [color: badlands (Terrain & Biomes)]", then its fields and values, as "Elevation: 1", "Obstructed View?: No";
  - a fold **Inherited Icons:** each icon with its source, as "badlands (from badlands)".
  - The two headers are **one font each**, in Hex details' section-title style (muted, bold, capitals, a fold arrow; the new screen's left panel sections have it), as the user chose ("One font per header"). Long lines wrap. No other text.
- **The folds can be clicked** (moving the pointer onto the card keeps it open), and are remembered between sessions, like the hover window's (a settings key of the new screen's own).
- **Built as one piece** every strip uses (this step's swatches, 13.08's icons and route styles, Stage 14's Annotate strip), on Stage 12's tooltips' placement. The card's words come from the engine, as the hover window's do.
- **Speed:** a perf row for opening a card.

### 13.08 The preview card: icons and route styles

**Read:** `claude/stage-12-future-list.md` section 6.

- **The Icon Tool's strip and the Route Tool's strip** get the same card, working the same way (the delay, staying open, the folds and their memory):
  - **an icon:** its name as the title; the icon magnified on a hex (pattern and landmark icons included); under the same two headers, the tags and fields it carries and the icons it brings (for an icon, itself);
  - **a route style:** its name as the title; a stretch of the route drawn with the map's own route drawing; under the same two headers, the tags and fields it carries and any icons they bring.
- Lay them out to match the swatch card, and list what you chose under Choices you might notice.

### 13.09 Hold Space to freeze every hover effect

**Read:** `claude/stage-12-future-list.md` section 7; `claude/hover-inventory.md` items 1 to 14, 31 and 35.

From the future list, section 7 (the user: "what if shifting stops all the hover effects? ... it's kind of hard to open/close the dropdowns in the hover window + the future preview cards", then, after the director advised against Shift: "i think freeze everything while holding space is the move").
- **While Space is held, nothing changes on hover:** the map's hover outline, the lit route, the line from the selected hex and the Portal Tool's line stay where they were; the hover window (floating and docked) keeps its hex, also when the pointer leaves the map; the status bar keeps its hover text; an open preview card stays, and no new card or tooltip opens. `claude/hover-inventory.md` lists every hover effect: freeze them all.
- **Letting go of Space** brings everything back to what is under the pointer at once.
- **While Space is held, the pointer can click** the hover window's fold rows and portal lines, a preview card's folds, and any control. **Clicks on the map do nothing**, so a click can't land on a hex other than the one the outline and the hover window show. Buttons' hover colors and pointer shapes keep working.
- **Panning and zooming still work** while Space is held, and the frozen outline and lines stay on their hexes (confirmed 2026-12-02).
- **The key:** Space, the same in Orthodox and Southpaw; a command **"Hold to freeze hover"** in `hexmap/shortcuts.py`, so Edit > Shortcuts can change it; it works with every tool (a universal shortcut). In a text box Space types a space as usual; in a question box it presses the focused button.
- **The old screen's Edit > Shortcuts...** lists Hold to freeze hover (it lists every command), so its key can be changed there; holding it does nothing in the old screen (confirmed 2026-12-02).
- **Holding a key repeats it:** ignore the repeats. Losing the window's focus while Space is held lets go too.

### 13.10 The launchers, hand back, and GitHub

**Read:** `claude/standing-rules.md` sections 1, 2 and 4.

**The launchers:**
- **`Click here to start.exe`** and **`Click here to start (new screen).exe`,** rebuilt from the one source as Stage 12 built them (`launcher/build.md`), with version information that names **Stage 13**.
- Check that both are 64-bit Windows programs with the GUI subsystem. If Wine is available, test both with a stand-in pythonw (`launcher/wine-test/`); if not, write "the launchers are untested on Windows" under known issues. The new screen's window can't be tried on Windows here either: say so under known issues.

**Then hand back** (below), **then push to GitHub:**
- Commit what the end of the stage adds (both launchers, `ai-docs/handoffs/stage-13-handoff.md`, `README.md` and the screenshots in `ai-docs/screenshots/stage-13/`) as the stage's last commit, **"Hexplore Stage 13"**, on the work branch, then put it on `main` like every step (standing rules section 2). Nothing is squashed: the steps stay on `main` as their own commits. Leave `ai-docs/planning/` and `ai-docs/mockups/` as they are, apart from your dev notes.
- Author `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`, on every commit. Fetch and check that `origin/main` is the "Hexplore Stage 13" commit.
- **Leave the work branch** `stage-13-steps` on GitHub, and don't try to delete it: this connection refuses branch deletions (HTTP 403, every chat since Stage 12). The hand-off says it is left for the user to delete on GitHub's Branches page (standing rules sections 2 and 4).
- **If you can't attach or push, say so in your last reply**: the director chat will push it from your zip. Never ask the user for a password or token.

---

## Not in this stage (do not build)

- **The rest of the rebuild** (`claude/rebuild-plan.md`): Stage 14's left panel sections, Find, Hex details with its tag buttons, image layers' handles and crops, the modes and Annotate's strip, popping out and reordering panels; Stage 15's editor and dialog windows (the palette windows with the strips' + and right-click menus, the icon editor with picture icons, the swatch editor, Edit > Shortcuts..., the theme editor, Elevation Shading, Export, Help), and the switch-over.
- **Online play:** the notes' build steps 2 to 6 and the rest of the parked Multiplayer update.
- **Anything new in the old screen** beyond what 13.00, 13.02 and 13.09 say.
- From `claude/parked-tasks.md`: placeholders over several tag categories, calculated fields, starter tags on built-in routes, the 3d Update; older known issues.

## Testing

- **Every step:** the whole suite passes, with new tests for the step: the engine's in `tests/test_stage13.py` (a class per step), and the new screen's in Chrome in `tests/test_screen_stage13.py` (at least one per step, in order, then a restart test that checks what the new screen remembers). Every Chrome test fails on any error in the screen's console, and the pan test (12.09) stays in the suite.
- **Worth a test in particular:**
  - **shadow ends (13.00):** the V at a low corner, the end against a higher side, and the miter end where nothing carries on (both spots of screenshot 03), pointy-top and flat-top, both widths, each light position; the old screen's band tests updated;
  - **every tool:** its gestures as today, each one undo step (a drag as one), a request refused (`EditBlocked`) leaving the map as it was, its keys only in that tool, and the map it leaves opening in the old screen with nothing lost;
  - **the Icon Tool:** a stamp, a stroke, Shift+click removing, a drop from the strip placing freely, the outline with and without Shift;
  - **landmarks:** all three files load whole (12, 13 and 12 icons), even-odd fills keep their holes, the three palettes in order with their names, the tags (the starter library, and the user's library once, with no doubles), the color, pointy-top and flat-top, the old screen as 13.02 says, an older build keeping them;
  - **Move:** move, swap and duplicate, the row following the keys, `Esc`;
  - **the Route Tool:** draw, extend, join, `Esc`, Through and Between, Rename... and Change style, the lit route within a quarter of a hex, a hover not redrawing the map;
  - **Erase:** each row of the Erase table, the outlines, the four chips lit for each key, Make inherited icons permanent?, Alt+click not diving;
  - **the Portal Tool:** two clicks on one Level and across Levels, the refusals, `Esc`, the marker window;
  - **the card:** opening after the delay, staying while on the card, closing after both are left, the folds remembered, its lines for a swatch, a photo swatch, Air and Void, an icon and a route style, no tooltip on a strip item;
  - **Space:** each hover effect frozen and map clicks ignored, controls and folds working, panning and zooming, repeats ignored, letting go on focus out, a space typed in a text box, a changed key working the same.
- **At the end:**
  - Run on Python 3.9 and 3.12, with and without Pillow.
  - Take screenshots of the new screen in `ai-docs/screenshots/stage-13/` and list them in the hand-off. Include:
    - the shadow ends beside the user's picture, with the difference image (13.00);
    - the Icon Tool's row with each landmark palette, and a map with landmarks on it in a dark and a light theme;
    - Move while dragging, with its ghost and row (move, swap, duplicate);
    - the Route Tool drawing a route, the lit route, and a route's right-click menu;
    - Erase's row at 1,280 and 1,600 pixels beside the old screen's, with Ctrl+Shift+Alt held;
    - the Portal Tool's line across Levels, and the marker window;
    - the preview card for a swatch (folds open and closed), a photo swatch, Air, a landmark icon and a route style, in a dark and a light theme;
    - holding Space with the floating hover window's folds being clicked.
  - **A performance table:** perf12's rows for Stage 13 beside Stage 12's on the same machine (the new rows alone), at 2,500 and 10,000 hexes.
- **Tests of old behavior:** list in the hand-off each old test you changed and why.

## What to hand back (after 13.10's launchers)

Follow section 4 of `claude/standing-rules.md`: **the user gets one file**, the code goes to GitHub, and the docs go in the project.

1. **The one file for the user:** `hexmap-stage13.zip`. It holds the complete folder, with both launchers at the top next to `main.py`, and `README.md` and `ai-docs/handoffs/stage-13-handoff.md` inside. Send nothing else as a file.
2. `ai-docs/handoffs/stage-13-handoff.md` (in the zip, and in the project as `claude/stage-13-handoff.md`), covering:
   - what each step built;
   - **the new screen beside the old:** Stage 12's table, brought up to date;
   - test results and the performance table, against Stage 12;
   - a plain-language checklist for trying what is new, starting with double-clicking `Click here to start (new screen).exe`;
   - the keys that work in the new screen, Orthodox and Southpaw, with Space, and every tool's mouse gestures and the Erase table;
   - **Choices you might notice** (standing rules section 4): among them Erase's row, the card's layout for icons and route styles, the card in place of the strips' tooltips, and anything the screenshots show that differs from the user's words or pictures (every spot the difference images show);
   - the tests you changed;
   - **for the icon redesign:** any new or removed interface icon ids;
   - known issues;
   - "For the next stage": how the tools' requests work, the preview card piece (for Stage 14's Annotate strip), the marker window (for Stage 14's Hex details), the Space freeze, and the landmark icons;
   - "Where everything is": the GitHub commit and the project paths in item 4.
3. `README.md` (in the zip), updated: what the new screen has now (the five tools, the landmark palettes, the preview cards, holding Space), and what is still to come.
4. Save to the project: `claude/stage-13-handoff.md` and the progress note marked **"Stage 13 complete"**. **No code bundle:** the code is on GitHub's `main`.
5. Push to GitHub, and leave the work branch for the user (13.10).
6. In your last reply, say in a few lines what the zip is, where the hand-off is in the project, and whether the GitHub push worked (with the commit). Then stop.

## Questions

Don't ask any. When something isn't covered, make the sensible choice, comment it in the code where it isn't obvious, add it to the dev notes' list if the user would notice it (it goes under Choices you might notice), and carry on.
