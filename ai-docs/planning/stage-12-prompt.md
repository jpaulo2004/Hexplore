# Developer Brief: Hexplore, Stage 12: the new screen, part 1

## Your role and goal

You are a senior developer at home in both Python and web screens (HTML, CSS and JavaScript), continuing **Hexplore** (internally the Hex Map app, package `hexmap`), a map-making tool for worldbuilding, tabletop RPG hex crawls, and board or war game design. Stages 1 to 11 are built with tkinter, and Stage 11 is the latest commit on GitHub.

**Where Hexplore is going.** On 2026-12-01 the user settled with a networking adviser how Hexplore will go online (`claude/online-play-notes.md`) and picked **path C**: Hexplore splits into an **engine** (today's plain-Python model, kept with its tests) and a **screen** rebuilt with web tools. The DM's screen runs in an app window on the DM's computer, still started with a double-click; later, players will open the same screen in a browser tab. The user's main goal, in their words: "my main goal with everything we do is qol". The rebuild takes four stages, 12 to 15 (`claude/rebuild-plan.md`), and the requests first planned for a tkinter Stage 12 are built into the new screen along the way.

**This stage builds the first part of the new screen:**
- **the engine's door:** a local server that sends each screen what it may see, worked out, and runs every request one at a time (12.01);
- **the app window,** with every key reaching Hexplore (12.02), and a way to test the screen without a window (12.03);
- **the map, drawn in full:** hexes, photos, icons, drop shadows, routes, portals, image layers, Levels and Scales, smooth and with real transparency (12.04 to 12.09), with two of the user's requests: drop shadows that keep their full width to their ends, and hex borders over everything but routes;
- **the frame:** menus, toolbar, status bar, side panels, tooltips, floating panels, File and Edit, and the shortcuts (12.10 to 12.12);
- **themes,** with the user's eleven new light themes (12.13);
- **the hover window, Select, and the Swatch Tool,** whose chips show their icons (12.14 to 12.16);
- **two launchers,** then hand back and push (12.17).

**The old screen stays** (confirmed 2026-12-01). Until the rebuild ends (Stage 15), `Click here to start.exe` and `py main.py` open today's tkinter screen as Stage 11 built it. The new screen opens with a second launcher, **`Click here to start (new screen).exe`**, or with `py main.py --new-screen`. Both open the same maps and share the user's data. Build nothing new in the old screen.

**Not in this stage** (Stages 13 to 15, `claude/rebuild-plan.md`): the Icon, Move, Erase, Route and Portal Tools, the preview cards, holding Space, the left panel's sections, Hex details, Find, the modes, image layers' handles, and every editor and dialog window. Online play itself (players, hosting, tokens, chat, permissions, fog of war) comes after the rebuild; this stage only shapes the engine's door so those can be added without a second way of sending things.

**Your session may end at any moment.** So the stage is cut into 17 small steps, 12.01 to 12.17. Each step ends with a working, tested app pushed to the stage's work branch on GitHub, so that a new chat can carry on exactly where you stopped. Read "How to work" before anything else, and follow it on every step.

**No checkpoints** (confirmed 2026-12-01). Run straight through all 17 steps and hand back at the end, without stopping to wait for the user.

**The code lives on GitHub only** (the user, 2026-11-29: "we are now using github"). You start from the repo, push each step to the work branch `stage-12-steps`, and put the finished stage on `main`; the project holds docs, never code (`claude/standing-rules.md` sections 2 and 4).

---

## How to work

### Starting or resuming

1. **Check for a progress note.** Open `claude/stage-12-progress.md` in the project attached to this chat.
   - If it doesn't exist, you are starting. Create it from the template below.
   - If it exists, you are resuming. It lists the steps already done; don't redo them.
2. **Get the Stage 11 code** from GitHub (`claude/standing-rules.md` section 2): attach the user's private repo with the `add_repo` tool (owner `jpaulo2004`, repo `Hexplore`, push access) and clone `https://github.com/jpaulo2004/hexplore`. Keep the remote URL **lowercase** (the mixed-case URL broke fetching). Branch `main`: its commit "Hexplore Stage 11" is the code; the commits after it only add docs (`ai-docs/planning/`, with the old decisions log as `ai-docs/planning/decisions-S1-S11.md`, and `ai-docs/mockups/stage-12/`). When starting, create the work branch `stage-12-steps` from `main` and push it (standing rules section 2).
   - If you can't attach the repo, ask the user for read access to their unzipped Stage 11 folder, `C:\Users\Paulo\Downloads\hexmap-stage11` (on their PC "p3"), and copy it. Don't change anything there.
   - **The user's own data:** the repo's `user_data/` is Stage 10's. Ask the user once, at the start, for read access to `C:\Users\Paulo\Downloads\hexmap-stage11\user_data` (or the folder they name), and use their newest `user_data/` in the zip and the push. If they can't give it, keep the repo's and say so in the hand-off.
   - When resuming, fetch the work branch `stage-12-steps` (standing rules section 2) and continue from its last commit.
3. **Run the tests.** The count must match the last one in the progress note. If you are just starting, it must match Stage 11's: **657 passed with Pillow; 656 run with 21 skipped without** (the Pillow-only tests and the ones that read the built launcher with `pefile`), on Python 3.9 and 3.12. From 12.03 on the count includes the new screen's tests in Chrome; note how many ran and how many were skipped.
4. **Use git.** Work in the clone: one commit per step, pushed to `stage-12-steps`; `main` gets the stage at 12.17. Keep `__pycache__/`, `*.pyc`, screenshots, browser profiles, test output and the built exes out of the step commits (`.git/info/exclude`).

### Each step

1. **Build only that step.** Don't start the next step's work. Read what its **Read** line names first.
2. **Test it.** Add or update tests for the step, then run the whole suite.
3. **Save it.** When everything passes, commit and push to `stage-12-steps` (standing rules section 2).
4. **Update the progress note** only after the push is checked: one line. The note must never list a step that isn't pushed.
5. **If you can't finish,** don't push a half-done step. Under "Notes for the next chat", write what you tried.
6. **Then go straight on** to the next step. If the user writes to you in the middle, deal with what they say as a sub-step (12.05a, 12.05b) with its own commit and note line, then carry on.

### The progress note: `claude/stage-12-progress.md`

Keep it short, using this template:

```
# Stage 12 progress
Base: GitHub main <hash> (Stage 11 and docs; tests: 657 passed)
Work branch: stage-12-steps

## Done
- 12.01 The engine's door. Commit: <hash>. Tests: N passed, M skipped.

## Next
- 12.02 The window

## Notes for the next chat
- a few lines at most; longer working notes go in the branch as `ai-docs/planning/stage-12-dev-notes.md`
```

There is no decisions log (standing rules section 4). Make each call, comment it in the code where it isn't obvious, and keep a short list, in the dev notes, of the ones the user would notice: they become the hand-off's **Choices you might notice**.

### Only at the very end, after 12.17's launchers

Write the README and the hand-off. Don't write them during the steps. See "What to hand back".

---

## Read before writing code

- **Now:** this brief and `claude/standing-rules.md`, all five sections (section 5 is new: the engine and the screen, the window, safety, tests, and how the old screen is kept during the rebuild).
- **At each step:** its **Read** line names the docs and sections it needs. Read them when you start that step, and only the sections named; search a doc for anything else (`project_search`, or grep in the clone). Where the user's list (`claude/stage-12-future-list.md`) and this brief differ, the brief wins.
- **The old screen is the specification.** Where this brief says "as today", run Stage 11's tkinter screen (under Xvfb) beside the new one and match it, look and behavior, unless a step says otherwise.
- **The user's map:** `Starter Map.hexmap` in the project's files (`project_read` with `original: true`), a real map to test and take screenshots with. Don't change it in the project.
- The Claude workspace used on 2026-12-01 had Google Chrome and Node 22 installed.

**Earlier decisions.** The user doesn't review decisions any more (2026-12-01). Earlier stages' choices are history in the repo, `ai-docs/planning/decisions-S1-S11.md`: grep it for an id when a step touches one; don't read it whole. Some steps change what earlier stages built on purpose: how shadow bands end (S11's `band_shapes` items), borders over the band gap (S11-52), "dark themes only" and the empty hex that never follows a theme (S10's 10.13 to 10.15 items), the swatch strip's plain chips. When a step changes something an earlier stage built on purpose, say so under **Choices you might notice**.

## Constraints

**Everything in `claude/standing-rules.md`.** What is new or different for this stage:
- **Third-party code:** none unless it saves a great deal; if you use any, copy it into the repo with its license and name it in the hand-off.
- **The engine's work, in practice.** Every change is a request the engine runs through the Document as today (`Document.begin` and `commit`, so undo, `allows(kind)` and `EditBlocked` work as they do now). Placeholder names, tag looks, the icons a hex shows (`Document.shown_icons`, inherited icons included), auto-tags, field rules, values from bigger Scales, elevation and Obstructed View come to the screen worked out (when players come, the engine works them out from only what each player may see: notes section 6, "Rebuild, don't just delete").
- **One copy of each piece of geometry:** what Python works out today (`shadows`' band shapes, `route_joints`, the patterns' marks, `icons.icon_contours`) stays in Python and the screen gets ready shapes, unless measuring shows that's too slow (then say so in the hand-off, and test the two copies against each other). Small hex math (a hex's corners, the hex under the pointer) may live in both, with a test that they agree.
- **Text:** rebuilding is no reason to add any. The new screen says what the old one says, where the old one says it (the no-taglines rule).
- **Keys:** this stage adds no shortcut.
- **Speed:** measured in the new screen in Chrome with `dev-tools/perf12.py` (12.03), with drop shadows on and every hex patterned, beside Stage 11's old screen on the same machine (`dev-tools/perf11.py`).
- **Both screens, one set of files:** a map saved by either screen opens in the other with nothing lost (the map file stays version 2; unknown keys ride along). Both read and write `user_data/settings.json`: everything the old screen saves loads in the new one and the other way round; settings only the new screen has get keys of their own (list them in the hand-off).
- **The old screen:** keep it working exactly as Stage 11 built it, with its tests passing. Change it only where an engine change shows in it by itself (12.06's band ends) or where it must ignore something new (12.13's light themes), and list every old test you change and why.
- **Known issues:** don't fix older ones in the old screen. In the hand-off, list which of Stage 9's to 11's known issues the new screen doesn't have (for example menus that follow the theme only on Linux, or text icons that need Pillow).

---

## The steps

**Overview**

| Steps | Theme |
|---|---|
| 12.01 | The engine's door |
| 12.02 to 12.03 | The window, and the test bench |
| 12.04 to 12.09 | The map |
| 12.10 to 12.12 | The frame, File and Edit, the shortcuts |
| 12.13 | Themes, with the eleven light ones |
| 12.14 to 12.16 | The hover window, Select, the Swatch Tool |
| 12.17 | The launchers, hand back, GitHub |

### 12.01 The engine's door

**Read:** `claude/online-play-notes.md` sections 2, 6, 12 and 15; `claude/rebuild-plan.md`.

From the online play notes, sections 2, 6 and 12.
- **A server in the engine,** standard library only (for example `hexmap/server.py`, with the screen's files in `hexmap/screen/`; the hand-off's "For the next stage" says where things are). It serves the screen's files and the pictures the map uses (photos, image layers, icon pictures: each sent once, named by its content, and cached), and talks to each open screen over **a WebSocket** (the free tunnel the user picked for hosting carries WebSockets but not Server-Sent Events).
- **Safety,** as in the constraints, tested: a request without the secret, from another Origin or for another Host is refused.
- **One at a time:** the engine runs every request (paint these hexes, undo, open a map, change a setting) one at a time, in the order they arrive, on one thread, which alone touches the Document. That order settles any clash.
- **Joining:** a screen that connects gets a snapshot of what it may see for its view: the map's settings, tags, palettes and route styles, and the Level and Scale it shows with every hex's look worked out, plus what it needs from other Levels and Scales to draw them (the Level stack, other Levels' faded routes and portals, the big hexes around a dive).
- **Then the changes, as they happen,** built from the Document's change notices (`Document.listeners`, `model.Change`) and its Edits, as "these hexes look like this now". They are numbered per screen, so a screen that misses one asks to catch up, or gets a fresh snapshot. A stroke shows hex by hex, not only when it ends.
- **A view per screen:** each screen has its own Level and Scale, pan, zoom and selection, kept for it by the engine. Today the Document holds one (`doc.sheet`, `Selection`): keep that working for the old screen, and say in the hand-off's "For the next stage" how the two live side by side. Undo still takes a screen to the Level and Scale its step was made on (`Edit.view`).
- **Who:** every screen belongs to a person. In this stage the only person is the DM, but every Edit records who made it. Undo doesn't change now (later the DM's Ctrl+Z will undo only the DM's own changes, notes section 7).
- **What a person may see** is decided in one place in the engine. In this stage the DM sees everything; the player view (after the rebuild) adds rules there, never a second way of sending.
- **Reconnecting:** a screen that loses its connection (the window reloads, a moment's hiccup) reconnects by itself and carries on from its last number.
- **Tests,** in Python, without a browser (a small test client): joining and the snapshot; a paint answered by numbered changes; a missed number caught up; two screens on different Levels each getting only their own; a request refused with `EditBlocked` leaving the map as it was; the secret, Host and Origin checks; a hundred quick requests run in order.

### 12.02 The window

**Read:** `claude/online-play-notes.md` section 2 ("Keys") and section 14, question 13; in the clone, `hexmap/shortcuts.py` (both layouts' default keys).

- **Starting:** `py main.py --new-screen` (on macOS and Linux, `python3 main.py --new-screen`), with a map path after it as today, starts the engine and opens the new screen in **an app window**: a window of its own, with no tabs, address bar or browser menus, Hexplore's icon, and today's title (the map's name and its unsaved mark, as `app.py` sets it). `py main.py` alone still opens the old screen.
- **What opens it:** on Windows 11, only what every Windows 11 has (Microsoft Edge, or its WebView2 runtime); nothing for the user to install. On macOS and Linux, an app window of Chrome, Edge or Chromium where one is installed, otherwise the default browser (the notes' open question 13). Say in the hand-off what you chose for each system, and why.
- **The window's size** is remembered between sessions, with its maximized state, as the old screen remembers its own (with keys of the new screen's own).
- **Every key reaches Hexplore.** The browser's own uses of keys are off in the window: help on F1, find on F3 or Ctrl+F, reload on F5, full screen on F11, developer tools on F12, the address bar on Alt+D or Ctrl+E, saving the page on Ctrl+S, moving focus with Tab (outside text boxes and dialogs), scrolling with Space or the arrows, zooming the page with Ctrl and the wheel or Ctrl+plus and minus. Check every default key of both layouts (Southpaw puts F1 to F6 on F12 to F7, and Tab on Backslash). If the window can't be stopped from taking some keys (in some, Ctrl+W, Ctrl+N or Ctrl+T), list them in the hand-off; no default key may be among them.
- **Closing:** closing the window with unsaved changes asks **Save / Don't Save / Cancel**, as the old screen does (`app.py`, the method near line 3354), and Cancel keeps it open. When the window closes, the engine stops. If the window can't hold its closing for the question, do the nearest you can and put it under known issues.
- **If the engine stops** while the window is open, the window says so in a message box in the theme, instead of going blank.
- **Pictures** (photo swatches, image layers) show **with or without Pillow**: the window reads them itself.
- **Start-up time:** from the command to a drawn map, measured on a 2,500-hex map and set beside the old screen's.

### 12.03 The test bench

**Read:** in the clone, `ai-docs/planning/stage-11-progress.md`, "Notes for the next chat"; `dev-tools/perf11.py` and `dev-tools/shot.py`.

- **The new screen's tests run in Google Chrome without a window** (headless), started from the same test run as everything else (`python -m unittest`, or one command you document), and are skipped with a clear reason where Chrome isn't installed, as the Pillow-only tests are. Prefer driving Chrome from Python (its DevTools protocol, over 12.01's WebSocket code); if you use Node or npm tools, they are for testing only, never needed to run Hexplore.
- **Helpers** that start the engine with a map, open the screen, press and hold keys, move, click, drag and wheel the mouse, wait for the screen to settle, read what it drew (from its own record of what it drew, and from pixels), take screenshots, and fail the test on any error in the screen's console.
- **`dev-tools/perf12.py`:** the new screen's timings in Chrome at 2,500 and 10,000 hexes (zoomed in, every hex patterned, drop shadows on, borders on): a pan step, a zoom step, a hover, painting one hex, a stroke, opening the map, switching the Swatch Tool's palette and scrolling its strip, beside `dev-tools/perf11.py`'s numbers for the old screen on the same machine. Add rows as the steps add things.
- **Screenshots** of the new screen with `dev-tools/shot.py`, or a twin of it.
- To prove the bench: the new screen opens with an empty frame in the current theme, and a test checks it.

### 12.04 The map: hexes and the view

**Read:** `claude/stage-11-handoff.md`, "Try it" and "For the next stage"; `claude/smoothing-plan.md`, part C.

- **Hexes as today:** the working Level's paint, photo swatches (the photo in the hex), tag looks, empty hexes, Air and Void, on pointy-top and flat-top maps, on the theme's map background.
- **Hex borders** on and off (View > Hex Borders, `V`, remembered per mode as today; this stage has only Paint) and **coordinate labels** (View > Coordinate Labels, `C`, as today).
- **Smooth everywhere:** every edge and line drawn smooth (anti-aliased), photo hexes included. This brings the smooth hexes `claude/smoothing-plan.md` parked as too slow for tkinter (C1 and C2), as long as the speed targets hold.
- **Panning and zooming as today:** right- or middle-drag pans; the wheel zooms about the pointer; Fit Grid to Window (`F`); View > Zoom In and Zoom Out; the view fitting itself to the window as today. Zooming may glide instead of jumping (confirmed 2026-12-01), and the map is sharp at every zoom and every display scale (also across two monitors with different Windows scaling).
- **Draw only what is near the view,** and never leave a hex on screen half drawn after a pan or a zoom.
- **Speed:** perf12's pan, zoom and hover rows.

### 12.05 The map: icons

**Read:** `claude/stage-11-handoff.md`, "For the next stage" (pattern icons, inherited icons).

- **Every icon as today,** in the order today's map stacks them on a hex: shapes (fill, outline and its width, opacity, drop shadow, clip to hex, moved, sized, turned, mirrored), text icons, the built-in icons, pattern icons (11.14: the size of the hex, turned on flat-top), and the icons a hex gets from its tags, its swatch and its big hex (`Document.shown_icons`, inherited icons), leaving out hidden icons; on pointy-top and flat-top maps.
- **Drawn from their shapes** at the size on screen (no pictures made ahead of time), so they are sharp at every zoom. Text icons draw their letters with or without Pillow.
- **Small icons:** below the size where today's map stops drawing icons (`render.ICON_MIN_SIZE`), do as today, unless the new screen draws them fast enough to keep them (then list it under Choices you might notice).
- **Speed:** perf12's rows, every hex patterned.

### 12.06 The map: drop shadows, with full-width ends

**Read:** `claude/stage-12-future-list.md` section 1; the user's picture `ai-docs/mockups/stage-12/1-shadow-ends.png` (in the clone); S11-51 to S11-55 in `ai-docs/planning/decisions-S1-S11.md` (grep).

From the future list, section 1 (the user, with two close-ups, Hex borders off: "shadows came out wrong, this is what they should look like with borders off").
- **Drop shadows and Obstructed View shading as Stage 11:** View > Elevation Shading on and off, with the light, width and shading settings the Elevation Shading window saves (the window itself is Stage 15).
- **The user's picture** is `ai-docs/mockups/stage-12/1-shadow-ends.png`: Stage 11 on top, how it should look below (Hex borders off, light from Top; the red hexes are higher than the tan ones). Build the lower half, and put a screenshot of the same spot beside it in the hand-off (standing rules section 3, "Mockups and the user's pictures").
- **The band ends** (confirmed by the user 2026-12-01, word for word): "Bands lie on the lower hex, along each side it shares with a higher hex toward the light. Each band keeps its full width to its end: where it reaches a side of the lower hex that gets no band (in the picture, the tan hex's straight side against a higher red hex that isn't toward the light), it runs at full width right up to that side and its end lies along it, so no tan paint shows between the band and the red hex. Where two lower hexes meet under one higher hex, their bands meet in one unbroken V. The band meets the higher hex's paint directly, with no line of the lower hex's paint between them." This replaces Stage 11's "where a band stops, its end follows the same miter, narrowing into the corner" (`hexmap/shadows.py`, `band_shapes`), and Stage 11's dotted line of the lower hex's paint along the band with Hex borders off.
- Where two bands on the same hex meet (a lower hex's top corner), they still meet in a mitered corner, as in Stage 11.
- **Change it in the engine** (`shadows.band_shapes`), so every drawing of bands gets it: the new screen, and by themselves the old screen's map, Showcase, export and the Elevation Shading window's preview (confirmed 2026-12-01). Update the old tests of the band shapes and list them.
- On pointy-top and flat-top maps, at both widths, for every light position, and for Obstructed View shading (Same as elevation or Unique).
- Stage 11's known issue "a pattern mark's edge keeps the unshaded color over a drop shadow": say in the hand-off whether the new screen has it.

### 12.07 The map: routes, portals and image layers

**Read:** `claude/stage-11-handoff.md`, "For the next stage" (route joints, crops).

- **Routes as today:** every route style (width, line, dashes, shapes, borders, placement), joints drawn as one line or a confluence (11.03, `route_joints`), only the routes near the view.
- **Portal markers as today:** their shapes and colors, one-way portals, their spots on a hex, and the yellow ring of a portal from before 7.18.
- **Image layers as today:** placed, sized and turned, cropped (11.10), with their opacity, on their Level, and on other Scales when View > Show Images on Other Scales is on; drawn by the window from the map's pictures, with or without Pillow.
- **See-through for real:** where the old screen mixes colors to fake transparency (`render.py`: "Tk has no alpha"), draw them see-through.
- (The route under the pointer lights up with the Route Tool and Erase, in Stage 13.)

### 12.08 The map: Levels and Scales

**Read:** `claude/stage-11-handoff.md`, "For the next stage" (other Levels' routes).

- **The Level stack as today,** with real transparency: the Levels' eyes and opacity, Air and Void showing what lies below, Show Other Levels (`G`), and other Levels' routes and portals faded on the working Level (View > Routes from Other Levels and Portals from Other Levels, 11.05).
- **Moving between them as today:** Level down and up (`Z`, `X`), Back up one Scale (`B`), Next smaller Scale at the selected hex (no key), the big hexes around a dive dimmed when that setting is on, and the toolbar's Level control and breadcrumb. (The Layers and Scales sections are Stage 14.)
- Each screen shows its own Level and Scale (12.01).
- Stage 11's known issue "other Levels' faded routes keep their old mix over a just-painted hex": say in the hand-off whether the new screen has it.

### 12.09 The map: borders on top, and the pan test

**Read:** `claude/stage-12-future-list.md` sections 3 and 4.

From the future list, sections 3 and 4 (the user: "basically, just make hex borders over every thing except for routes").
- **With Hex borders on, the borders are drawn over drop shadows, image layers and portal markers, and under routes and icons** (the user, 2026-12-01: "Icons over routes", from "Icons stay on top as in Stage 11. Borders go over shadows, image layers and portal markers, under icons and routes."). So shadowed sides keep their full border (Stage 11's bands start at the hex's full outline, over the border gap, S11-52, which leaves those borders half as thick). **Routes stay over the borders,** other Levels' faded routes included, and **icons stay over routes,** as in Stage 11. Pattern icons are cut to the hex inside the borders (S11-62), so they don't cover them.
- **The map's own marks stay on top of the borders** (confirmed 2026-12-01): the lit route, Find's highlight, the selection, the hover outline and the lines the tools draw.
- With Hex borders off, 12.06's look holds.
- **The order, bottom to top,** written in one place in the code: hexes (paint, photos, tag looks); drop shadows; image layers; portal markers (other Levels' faded ones first); hex borders; other Levels' faded routes; the lit route's outline (Stage 13); routes; icons (patterns first, as `shown_icons` orders them); Find's highlight, the selection, the hover outline and the tools' lines; coordinate labels.
- **The pan test** (from section 4, a Stage 11 bug where icons were missing after a pan until the next zoom): paint a map with patterned swatches and drop shadows on, zoom in to hexes about 160 px across, pan to the far side in small steps, and check that every hex on screen has its paint, bands, icons and labels; then the same while painting hex by hex; with no error in the screen's console. It stays in the suite for every later stage.

### 12.10 The frame

**Read:** `claude/stage-11-handoff.md`, "Try it"; `claude/hover-inventory.md` items 15 to 26.

- **The main window as today:** the menu bar, the toolbar row (the tools' buttons, the tool's options row, Undo and Redo, the Level control and breadcrumb), the map and the status bar; the left and right panels with their dividers and remembered widths (`left_width`, `right_width`); View > Left Panel and Reset Panel Layout. In this stage the left panel holds the docked hover window (12.14); its sections come in Stage 14, and the right panel (Hex details) with them, so View > Right Panel waits until then.
- **Only what works** (confirmed 2026-12-01): the menus, the toolbar and the panels hold only what this stage builds (the tools Select and Swatches, the menu items of 12.04 to 12.16). Nothing is greyed out as "coming later"; the hand-off lists what is still to come.
- **Menus** drawn by the screen in the theme's colors, with each command's key beside it, and icon pictures where today shows them.
- **Tooltips** on every control, with today's delay, kept on screen as today (9.05, `ui/tips.py`), in the theme.
- **Interface icons** from their SVGs (`assets/ui-icons/svg/<id>.svg`) at the size on screen, following the theme as today (Stage 10). The ids stay, so the user's icon redesign drops in as before.
- **Floating panels,** built as one piece every later panel will use: dragged by its header, kept inside the main window, remembered between sessions (`floating`), stashable (`stashed`), as today. The hover window is the first to use it (12.14).
- **Text:** the browser draws it. Pick fonts close to today's on each system, and list them under Choices you might notice. Text boxes take the typing at once (`widgets.take_typing`'s rule).

### 12.11 File and Edit

**Read:** `claude/stage-11-handoff.md`, "Try it".

- **File:** New Map, Open Map..., Save (`Ctrl+S`), Save As... (`Ctrl+Shift+S`) and Quit, as today, with today's questions before unsaved changes are lost. A map given after `--new-screen` (or dropped on the new launcher) opens.
- **The Open and Save windows:** open and save `.hexmap` files anywhere on the DM's computer. The system's own windows are best (the engine can open them, for example with tkinter's file dialogs, which are there wherever the old screen runs); otherwise draw them in the screen. Say which in the hand-off. No recent files.
- **Edit:** Undo (`Ctrl+Z`), Redo (`Ctrl+Y`), Clear Paint (asking first) and Clear Selection (`Esc`), as today: 300 steps, a stroke as one step, and the screen going to the step's Level and Scale.
- **View > Auto-expand Canvas** as today.
- **Both ways:** a map saved by the new screen opens in the old one with nothing lost, and the other way round. Test with a map that uses everything Stage 11 can make, and with the user's `Starter Map.hexmap`.

### 12.12 Shortcuts

**Read:** `claude/stage-11-handoff.md`, its shortcut tables.

- **The keys of `hexmap/shortcuts.py`,** in the user's layout (`shortcut_layout`, Orthodox or Southpaw) with the keys they changed (`shortcuts` in the settings), exactly as the old screen reads them: the tool keys, the view keys (`F`, `C`, `V`, `G`), panning (`Alt+A`, `Alt+D`, `Alt+W`, `Alt+S`), Levels and Scales (`Z`, `X`, `B`), and the file and edit keys, with commands that belong to a tool working only in that tool (S7-45). The menus show each command's key.
- **Commands not built yet** (the other tools, the modes, Find): their keys do nothing until their stage, and stay theirs.
- **Keys don't fire while typing** in a text box, as today.
- Edit > Shortcuts... comes in Stage 15; until then, keys changed in the old screen apply in both.

### 12.13 Themes, with the eleven light themes

**Read:** `claude/stage-12-future-list.md` section 2; `claude/hover-inventory.md` items 15 to 26 and 36.

From the future list, section 2 (the user: "why does the prompt say only dark mode, i like light modes", then "add some light themes, basing them off the team fortress 2 paints", then their picks).
- **Every part of the new screen in the theme:** each role in `hexmap/themes.py`, menus and every window included. Picking a theme recolors everything at once, open windows too.
- **The twelve dark themes** as today, Color No. 216-190-216 the default.
- **Eleven new built-in themes,** light, with the colors in section 2's table (every column: background, panels, fields, buttons, borders, text, muted, accent, text on accent, and **"Map (light)" as the map's background**, the user's pick, "Map in light themes: light"). Work out every other role as 10.13 does for the dark ones. In this order:
  1. A Color Similar to Slate
  2. A Deep Commitment to Purple
  3. Aged Moustache Grey
  4. An Extraordinary Abundance of Tinge
  5. Dark Salmon Injustice
  6. The Color of a Gentlemann's Business Pants
  7. Pink as Hell (Light)
  8. Waterlogged Lab Coat (Light) (the BLU paint, as the table)
  9. A Distinctive Lack of Hue (Light)
  10. Peculiarly Drab Tincture (Light)
  11. A Mann's Mint (Light)
- **Five dark themes are renamed** "(Dark)": Pink as Hell (Dark), Waterlogged Lab Coat (Dark), A Distinctive Lack of Hue (Dark), Peculiarly Drab Tincture (Dark), A Mann's Mint (Dark). Only their names change: their colors and ids stay, so a user who picked one keeps it.
- **The map's own marks stay as they are in every theme** (the white hover outline, the yellow selection, Find's pink, the lit route, the erase colors), even where they show less on a light map (the user's answer, "Same marks in every theme"). So `themes.py`'s check that a built-in's map background leaves them readable (`MIN_MARK_CONTRAST`, 3:1) applies to dark themes only.
- **Contrast:** every control, menu, tooltip and window must read well in all twenty-three themes. Check contrast the way 10.13's checks do, and list any role you had to adjust under Choices you might notice.
- **Under the pointer:** every control that changes color under the pointer (`claude/hover-inventory.md` items 15 to 26) uses the light theme's own "under the pointer" colors, worked out from its main colors as the dark themes' are; on a light theme some get darker rather than lighter (item 36).
- **View > Theme** is one menu with sections: a **"Dark"** heading over the twelve dark themes (today's order, Color No. 216-190-216 first), a line, and a **"Light"** heading over the eleven light ones (the order above). Once the theme editor exists (Stage 15), a line and Edit Themes... follow. The headings are labels, not choices.
- **Empty (unpainted) hexes are light grey in light themes** ("Light grey in light themes"): a soft grey worked out from each light theme (pick the shade, check it reads against the map background, and list the shades under Choices you might notice). Dark themes keep today's empty hex. Patterns worked out for a hex with no paint (11.14) follow the new empty color in light themes. `themes.py`'s note that the empty hex never follows a theme changes.
- **The user's own themes** (made in the old screen's theme editor) go in the Dark or the Light section by their background (confirmed 2026-12-01; decide the rule, for example the background's lightness, and list it under Choices you might notice).
- **The old screen** keeps its twelve themes and its menu (confirmed 2026-12-01): it doesn't offer the light ones, and if the saved theme is a light one, it opens in Color No. 216-190-216 without changing the saved choice (say how in the hand-off). It shows the five new names.

### 12.14 The hover window

**Read:** `claude/hover-inventory.md` items 1 to 30.

From `claude/hover-inventory.md`, items 1 to 30.
- **The hover outline** on the map as today, with Select and the Swatch Tool (the other tools' outlines come with them).
- **The hover window as today:** floating over the map (12.10's floating panel) or docked in the left panel; the hex's name and notes, then the folds Coordinates, Tags & Fields, Routes, Portals and Icons, and "Hover over a hex" when there is none; View > Hover Window and View > Routes in the Hover Window (crossing, bordering, endpoint); its place, dock and folds remembered (`hover_position`, `hover_docked`, `hover_folds`).
- **The status bar's hover text** as today.
- **Speed:** a hover changes only the outline, the window and the status bar, never the whole map (perf12's hover row, at 10,000 hexes).
- (Holding Space to freeze hover comes in Stage 13, with the preview cards.)

### 12.15 Select

**Read:** `claude/hover-inventory.md` (Select's outline and its line from the selected hex).

- **Select (`1`) as today:** click a hex, drag over hexes, Shift+drag a box, Ctrl+drag to add, `Esc` to clear; the selection in today's yellow; the line from the selected hex; the status bar's lines.
- The selection belongs to the screen (12.01). Hex details, which Select fills today, comes in Stage 14.

### 12.16 The Swatch Tool and its chips

**Read:** `claude/stage-12-future-list.md` section 5.

From the future list, section 5 (the user's picture, its note: "each should have their inhereted icons"; then "24 px (today's size)" and "Everywhere a swatch shows").
- **Swatches (`2`) as today:** its options row and strip (the palette picker, the chips, Shift+wheel for the next or previous swatch, scrolling the strip), painting by click and drag as one undo step, Shift+click to fill as today, Air and Void, photo swatches; auto-tag rules, placeholder names and auto-expand working as today (in the engine).
- **Every swatch chip shows the icons a hex painted with it gets:** its tags' pattern at the bottom, then the swatch's own icons, then its tag icon, as `Document.shown_icons` orders them on the map, drawn over the chip's color with the map's own drawing and colors (`patterns.mark_color`). Keep today's sizes (`swatch_strip.SwatchStrip.draw_item`: 24 px chips, the hex at radius 0.42 of the slot, 0.32 inside the ring of the swatch in use); the chip in use shows them too, smaller. **Air and Void** keep their symbols; **photo swatches** show their icons over the photo (confirmed 2026-12-01).
- Draw each chip once per swatch, size and theme and reuse it, so switching palettes and scrolling the strip stay quick (perf12).
- Annotate's strip (Stage 14) and Edit > Palettes' list (Stage 15) get the same chips when they are rebuilt. The preview card when the pointer rests on a chip is Stage 13.

### 12.17 The launchers, hand back, and GitHub

**Read:** `claude/standing-rules.md` sections 1, 2 and 4.

**The launchers:**
- **`Click here to start.exe`,** rebuilt as section 1 of `claude/standing-rules.md` describes, opening the old screen as today (with Stage 11's names: Hexplore, the log at `%TEMP%\Hexplore.log`, the seven-size icon), with version information that names **Stage 12**.
- **`Click here to start (new screen).exe`,** next to it: the same launcher built from the same source with one difference set at build time: it starts `main.py --new-screen` (passing along a dropped map) and logs to `%TEMP%\Hexplore (new screen).log`. The same icon, and version information that names Stage 12.
- Check that both are 64-bit Windows programs with the GUI subsystem. If Wine is available, test both with a stand-in pythonw (`launcher/wine-test/`); if not, write "the launchers are untested on Windows" under known issues. The new screen's window can't be tried on Windows here either: say so under known issues, with what you tested instead.

**Then hand back** (below), **then push to GitHub:**
- From the work branch, make the stage **one commit** on top of `main` (standing rules section 2: `git reset --soft origin/main`, then commit): the Stage 12 folder, exactly what the zip holds (the user's `user_data/` from step 2 of "Starting", both launchers, `ai-docs/handoffs/stage-12-handoff.md`, `README.md` and the screenshots in `ai-docs/screenshots/stage-12/`), with `ai-docs/planning/` and `ai-docs/mockups/` left as they are. Leave `ai-docs/planning/stage-12-dev-notes.md` out of it.
- Author `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`, message **"Hexplore Stage 12"**. Push with `git -c push.negotiate=true push origin main`, then fetch and check that `origin/main` is your commit.
- **If you can't attach or push, say so in your last reply**: the director chat will push it from your zip. Never ask the user for a password or token.

---

## Not in this stage (do not build)

- **The rest of the rebuild** (`claude/rebuild-plan.md`): Stage 13's Icon Tool with the landmark palettes, Move, Erase with its one-line row, the Route Tool, the Portal Tool, the preview cards and holding Space; Stage 14's left panel sections, Find, Hex details with its tag buttons, image layers' handles and crops, and the modes; Stage 15's editor and dialog windows, picture icons, the theme editor, Export, and the switch-over.
- **Online play:** the notes' build steps 2 to 6 (the player view window, hosting and joining, play, permissions by tag, fog of war) and the rest of the parked Multiplayer update.
- **Anything new in the old screen.**
- From `claude/parked-tasks.md`: placeholders over several tag categories, calculated fields, starter tags on built-in routes, the 3d Update; Stage 7's to 11's known issues.

## Testing

- **Every step:** the whole suite passes, with new tests for the step: the engine's and the server's in `tests/test_stage12.py` (a class per step), and the new screen's in Chrome in `tests/test_screen_stage12.py` (at least one per step, in order, then a restart test that checks what the new screen remembers). The old screen's GUI tests keep running under Xvfb.
- **Worth a test in particular:**
  - **the door:** 12.01's list;
  - **the window:** every default key of both layouts reaches Hexplore and does its job, and none sets off the browser; Save / Don't Save / Cancel on closing; the engine stopping with the window; reconnecting after a reload;
  - **the map:** the new screen draws a map as the old one does (compared at many hexes, allowing for the smoothing: colors, which icons on which hex, bands, routes, markers, labels), pointy-top and flat-top, every case of the Level stack, image layers with crops, real transparency where the old screen mixed colors;
  - **shadows:** the V where two lower hexes meet under one higher hex, and a band's end lying along a side of the lower hex that gets no band, at full width with no paint showing (12.06's confirmed words), for each light position, pointy-top and flat-top, both widths; no paint line between a band and the higher hex; Obstructed View shading; the old screen's band tests updated;
  - **borders:** the order of 12.09, with routes and icons over the borders, and icons over routes;
  - **the pan test** (12.09);
  - **files:** maps and settings both ways between the screens, old maps, the Starter Map, unknown keys kept;
  - **themes:** the eleven light themes and their colors, the five renamed (ids unchanged, a saved choice kept), the menu's sections, the empty grey in light themes only, the contrast checks (dark only for the map's marks), a user theme sorted by its background, the old screen ignoring a light theme without losing the saved choice;
  - **the hover window, Select, and the Swatch Tool:** as today, and the chips (a patterned swatch's chip draws its pattern; Air, Void and photo swatches; the chip in use);
  - **no error in the screen's console** anywhere in the suite (fail on one).
- **At the end:**
  - Run on Python 3.9 and 3.12, with and without Pillow.
  - Take screenshots of the new screen in `ai-docs/screenshots/stage-12/` and list them in the hand-off. Include:
    - the old and the new screen side by side at the same spot of the Starter Map, zoomed out and zoomed in;
    - beside the user's shadow picture (`ai-docs/mockups/stage-12/1-shadow-ends.png`), the same spot in the new screen with Hex borders off, at the picture's size; then Hex borders on (full borders over the bands, a river over the border, icons over both);
    - a pan across a zoomed-in patterned map;
    - Levels stacked with opacity, and other Levels' faded routes;
    - an image layer with a crop;
    - the map, the hover window and a menu in three light themes, and View > Theme with its two sections;
    - the hover window floating and docked, with its folds open;
    - the Swatch Tool's strip with patterned chips on Terrain & Biomes and Underground;
    - a 10,000-hex map zoomed out.
  - **A performance table:** perf12's rows for the new screen beside perf11's for the old screen, on the same machine, at 2,500 and 10,000 hexes.
- **Tests of old behavior:** list in the hand-off each old test you changed and why (the shadow band shapes, the theme names, and any other).

## What to hand back (after 12.17's launchers)

Follow section 4 of `claude/standing-rules.md`: **the user gets one file**, the code goes to GitHub, and the docs go in the project.

1. **The one file for the user:** `hexmap-stage12.zip`. It holds the complete folder, with both launchers at the top next to `main.py`, and `README.md` and `ai-docs/handoffs/stage-12-handoff.md` inside. Send nothing else as a file.
2. `ai-docs/handoffs/stage-12-handoff.md` (in the zip, and in the project as `claude/stage-12-handoff.md`), covering:
   - what each step built;
   - **the new screen beside the old:** a table of every part of the app (tools, panels, windows, menus, settings) saying "in the new screen" or which stage brings it;
   - test results and the performance table, against Stage 11;
   - a plain-language checklist for trying the new screen, starting with double-clicking `Click here to start (new screen).exe`;
   - the keys that work in the new screen, Orthodox and Southpaw, and any key the window can't take;
   - which of Stage 9's to 11's known issues the new screen doesn't have;
   - **Choices you might notice** (standing rules section 4): among them S11-52's border gap, the borders under icons and routes, the band ends, the theme names and the empty hex, and anything the screenshots show that differs from the user's picture;
   - the tests you changed;
   - **for the icon redesign:** any new or removed interface icon ids;
   - known issues;
   - "For the next stage": how the engine's door works (joining, numbering, a view per screen, who, what a person may see), how the screen draws (the layer order, what comes ready from the engine), the floating panel piece, themes in the screen, the test bench and perf12, and what Stage 13 should reuse;
   - "Where everything is": the GitHub commit and the project paths in item 5.
3. `README.md` (in the zip), updated: getting started with both launchers (double-click `Click here to start (new screen).exe` to try the new screen, or `Click here to start.exe` for the screen you know; the "Windows protected your PC" note for each: More info, then Run anyway; `py main.py --new-screen` and `py main.py` still work); what the new screen has so far, and what is still to come; the light themes.
4. Save to the project: `claude/stage-12-handoff.md` and the progress note marked **"Stage 12 complete"**. **No code bundle:** the code is the GitHub commit.
5. Push to GitHub (12.17). Once `origin/main` is checked, **delete the work branch** `stage-12-steps`, as standing rules section 2 says.
6. In your last reply, say in a few lines what the zip is, where the hand-off is in the project, and whether the GitHub push worked (with its commit). Then stop.

## Questions

Don't ask any. The only things you ask the user for are read access to their Stage 11 `user_data` at the start (and to their Stage 11 folder, if GitHub can't be reached). When something isn't covered, make the sensible choice, comment it in the code where it isn't obvious, add it to the dev notes' list if the user would notice it (it goes under Choices you might notice), and carry on.
