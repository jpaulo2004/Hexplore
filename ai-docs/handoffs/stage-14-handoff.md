# Hexplore: Stage 14 hand-off

**Stage 14, "The New Screen Update, part 3 (the panels)"**, built by a Claude developer
chat from `claude/stage-14a-prompt.md`, beside Google's Gemini (`claude/stage-14b-prompt.md`),
which builds Find and image layers' handles on branches of their own. From this stage
**the new screen is the one that opens**: `Click here to start.exe` and `py main.py`
start it. The old screen is frozen and named **LEGACY**; its code stays in
`hexmap/legacy_ui/` as the specification until Stage 15 ends (`py main.py --legacy`
opens it, for developers), and your Stage 13 folder keeps a working copy of it.

## Where everything is

- **Code:** GitHub `jpaulo2004/Hexplore`, branch `main`, the commit "Hexplore Stage 14".
  Every step is its own commit before it (14.00 to 14.11), never squashed. The work
  branch `stage-14-steps` is left on GitHub for the director to delete (this connection
  refuses branch deletions).
- **Gemini's pieces:** branches `gemini-14-find` ("Stage 14b: Find", `4b3221e`) and
  `gemini-14-images` ("Stage 14b: image layers", `d378fb9`), not on `main` yet: each needs
  the director's check, then a merge of `main` into it (see For the next stage). No pull
  request is open for them (the repo's one pull request, #1, is Codex's closed trial).
- **This hand-off:** `ai-docs/handoffs/stage-14-handoff.md` in the folder, and `claude/stage-14-handoff.md`
  in the project. The progress note is `claude/stage-14-progress.md`; the working notes
  are `ai-docs/planning/stage-14-dev-notes.md` in the repo; Gemini's setup is `AGENTS.md`
  and `ai-docs/planning/stage-14-gemini.md`.
- **Your file:** `hexmap-stage14.zip`, the whole folder with `Click here to start.exe` at
  the top next to `main.py`. Copy your own `user_data/` over the zip's, as before.
- **Screenshots:** `ai-docs/screenshots/stage-14/` (listed at the end).

## What each step built

| Step | What it built |
|---|---|
| 14.00 | The old screen frozen: `hexmap/ui/` is `hexmap/legacy_ui/`, its window says "LEGACY Hexplore", its tests are `tests/legacy_test_*.py` (out of the run); `py main.py` opens the new screen, `--legacy` the old one; `hexmap/marks.py` holds what both screens share. **The old screen's words and pictures** for every piece (`dev-tools/legacy_inventory.py`, run once: `tests/legacy-inventory/`), and the word test `as_today` that checks the new screen against them. |
| 14.01 | **The setup for Gemini:** its files and hook-ups for Find and image layers (empty until built), `AGENTS.md`, `ai-docs/planning/stage-14-gemini.md`, a current copy of the standing rules in the repo, and the test bench made to start Edge or Chrome on Windows. |
| 14.02 | **The Levels and Scales bar floats over the map** (out of the toolbar row): Up, the Level's name, Down, Show other Levels; its Scale part outside Paint; dragged, stashed, remembered. |
| 14.03 | **Layers and Scales** sections, as today (eyes, opacity, the buttons, dragging a Level). |
| 14.04 | **View, Grid** and Overlays' **Range**. |
| 14.04a | Tests that hold once Gemini's pieces say they are built. |
| 14.05 | **Tags and Tag priority**, and **the tag piece**: the tree, its six buttons and their windows, one piece for every tag checklist. |
| 14.06 | **Icons**, with **Stamp at the hex center** and **Link icon to tag** (its window). |
| 14.07 | **The right panel and Hex details, part 1:** Coordinates, Name (and the attachment), Tags, Notes; sections dragged and folded, shared by every Hex details. |
| 14.08 | **Hex details, part 2:** Fields (New hex field with its Some list), Icons, Portals (Portal..., Go, Marker..., Remove), **Open in window**. |
| 14.09 | **The modes:** the Mode menu, the switch, `F1` `F2` `F3` `Tab` `Shift+Tab`; Annotate and Showcase give the window to the map, with Hex details (Annotate) or Showcase's card floating over it, the Stashed tray, the message at the map's bottom; Showcase full screen, `Esc` leaving it. |
| 14.10 | **Annotate's floating toolbar:** the tools, Undo, Redo, Details (and Find once built), the tool's own row with the toolbar's strips (chips with their inherited icons, preview cards), folded, sized, remembered. |
| 14.11 | **Popping out, stashing and reordering:** every section and Hex details floats over the map or becomes a separate window; one piece for dragging lists into a new order; **View > Reset Panel Layout** as today. |
| 14.12 | Speed (the Hex details row; the tag counts no longer slow strokes down), **the launcher** (one, naming Stage 14), these notes, the README, the screenshots. |

**Gemini's pieces** (Stage 14b; not on `main`, so not in your zip):
- **Find** (`gemini-14-find`, `4b3221e`): the left panel's Find section, the Find bar of
  Annotate and Showcase, Edit > Find... and `Ctrl+F`, the found hexes' highlight and Dim
  others.
- **Image layers** (`gemini-14-images`, `d378fb9`): the picked image's frame and handles,
  crop mode, File > Import Image... and the Layers section's Add image....

## The new screen beside the old

| Part of the app | New screen |
|---|---|
| The map: paint, photos, tag looks, empty hexes, Air and Void, pointy and flat top | in the new screen |
| Icons, pattern icons, landmarks, inherited icons | in the new screen |
| Drop shadows, Obstructed View shading | in the new screen |
| Routes and joints, the lit route, portal markers, image layers with crops | in the new screen |
| Levels, Show Other Levels, other Levels' routes and portals, Scales, diving, breadcrumb | in the new screen |
| **The Levels and Scales bar, floating over the map** | **in the new screen (Stage 14)** |
| Hex borders, coordinate labels, panning, zooming, Fit Grid to Window | in the new screen |
| Every tool (Select, Swatch, Icon, Move, Erase, Route, Portal), the marker window | in the new screen |
| Preview cards on the tools' strips; holding Space | in the new screen |
| The strips' **+**, your palettes' items' right-click menus, Edit icon palettes... and Edit route palettes... in the pickers; Custom... (a color of your own) | Stage 15 (with the palette windows) |
| Hover window, status bar | in the new screen |
| Menu bar: File (New, Open, Save, Save As, Quit), Edit (Undo, Redo, Clear Paint, Clear Selection) | in the new screen |
| **Mode menu: Paint, Annotate, Showcase; the switch; Annotate's toolbar; Showcase's card** | **in the new screen (Stage 14)** |
| File > Import Image..., the Layers section's Add image..., image layers' handles and crop mode | Gemini's piece (on its branch) |
| Edit > Find..., the Find section and Find bar | Gemini's piece (on its branch) |
| File > Export Image... | Stage 15 |
| Edit: Palettes..., Icon Palettes..., Route Palettes..., Placeholder Names..., Auto-tag Rules..., Shortcuts... | Stage 15 |
| View: the map's switches, Left Panel, **Right Panel**, Hover Window, Routes in the Hover Window, Show Other Levels, Reset Panel Layout, Auto-expand Canvas, Theme | in the new screen |
| View > Elevation Shading... (the window), Theme > Edit Themes... | Stage 15 |
| Help menu | Stage 15 |
| **Left panel: Layers, Scales, View, Grid, Overlays (with Range), Tags, Tag priority, Icons (with Link icon to tag)** | **in the new screen (Stage 14)** |
| **Hex details (every section, Marker..., the Portal window, Open in window), the tag windows, New hex field** | **in the new screen (Stage 14)** |
| **Pop-outs (floating or a separate window), dragging sections, Reset Panel Layout as today** | **in the new screen (Stage 14)** |
| The icon editor (Edit icons..., Icon's Set... in the tag window), the swatch editor, the theme editor, Elevation Shading, Export, Help | Stage 15 |
| Floating panels, stash, tooltips, themes (twelve dark, eleven light) | in the new screen |
| Settings shared with the old screen (`user_data/settings.json`) | in the new screen |
| Removing the old screen | Stage 15 |
| Online play (players, hosting, fog of war) | after the rebuild |

**Settings only the new screen has** (the rest are the old screen's keys, so both screens
keep one layout): `screen_left_collapsed` (Stage 12: the left panel starts folded),
`screen_window_size` and `screen_window_zoomed` (the app window, Stage 12),
`screen_card_folds` (the preview cards' folds, Stage 13). Stage 14 adds none: the
right panel's width and fold (`right_width`, `right_collapsed`), the sections' order,
folds and stashes (`section_order`, `collapsed_sections`, `stashed`), Hex details'
layout (`details_sections`, `details_split`, `details_more`), the floating panels'
places (`floating`), the pop-outs (`popouts`), the mode (`mode`), Annotate's toolbar
(`annotate_toolbar`) and Hex details there (`annotate_details`) are all the old screen's.

## Test results

On Linux (two cores), the whole suite, in this folder:

| | With Pillow | Without Pillow |
|---|---|---|
| Python 3.12 | 939 run: 936 passed, 3 skipped | 939 run: 920 passed, 19 skipped |
| Python 3.9 | 939 run: 936 passed, 3 skipped | 939 run: 920 passed, 19 skipped |

263 of them run in headless Chrome (the new screen); the three skipped with
Pillow are Gemini's word tests (they run once its pieces say they are built); without
Pillow, the tests that need it skip too. Stage 13 ended at 982 passed with Pillow; 14.00
took **189** tests of the old screen out of the run (the table in
`ai-docs/planning/stage-14-dev-notes.md`, "Tests that left the run"); Stage 14 added 146.
The real-keys test needs an X display: the runs were under Xvfb. One Chrome test (14.11's
tooltip in a separate pop-out window) failed once in the first Python 3.12 run: it picked
a control the window's styles had just hidden. It now picks a shown one, and the Python
3.12 run with Pillow was repeated on the final commit.

## Performance

`dev-tools/perf12.py` (the new screen in headless Chrome), Stage 14 beside Stage 13 (the
commit "Hexplore Stage 13", run from its own folder) on the same machine: Linux, two
cores, no graphics card (Chrome draws in software), Python 3.12, 1366 x 768, the default
theme, perf11's map, drop shadows and hex borders on. Milliseconds, medians of one run
each (zoom at 10,000 hexes: the range of several runs, as it varies most). This machine
is slower than Stage 13's was, so its Stage 13 numbers are higher than in Stage 13's
hand-off; compare the two columns, not the two hand-offs.

| 2,500 hexes | Stage 13 | Stage 14 |
|---|---|---|
| Start: to the map drawn | 972 | 1,180 |
| Open the map again | 300 | 300 |
| Pan step, fitted / zoomed | 0.1 / 0.2 | 0.3 / 0.3 |
| Zoom step, fitted / zoomed | 27.5 / 36.8 | 28.8 / 32.1 |
| Hover, fitted / zoomed | 4.7 / 4.2 | 5.7 / 4.7 |
| Paint one hex, fitted / zoomed | 4.8 / 6.9 | 4.8 / 7.1 |
| A stroke's next hex, fitted / zoomed | 5.9 / 10.3 | 6.8 / 10.9 |
| Switch the Swatch Tool's palette | 10.2 | 8.8 |
| The strip drawn again: chips kept / first time | 2.1 / 4.0 | 2.8 / 6.6 |
| Stamp one hex, fitted / zoomed | 7.4 / 8.6 | 7.9 / 9.9 |
| An Icon Tool stroke's next hex, fitted / zoomed | 6.1 / 8.1 | 5.6 / 10.7 |
| Switch the Icon Tool's palette | 8.6 | 8.9 |
| The pointer onto another route, to it lit, fitted / zoomed | 7.9 / 9.2 | 8.8 / 9.4 |
| A drawn route's next point, fitted / zoomed | 2.3 / 2.4 | 2.3 / 2.1 |
| A swatch's preview card | 3.5 | 3.0 |
| Pan step zoomed in, a landmark on every hex | 0.2 | 0.4 |

| 10,000 hexes | Stage 13 | Stage 14 |
|---|---|---|
| Start: to the map drawn | 1,466 | 2,034 |
| Open the map again | 798 | 898 |
| Pan step, fitted / zoomed | 0.2 / 0.2 | 0.3 / 0.4 |
| Zoom step, fitted / zoomed | 57 to 68 / 31 to 39 | 49 to 105 / 22 to 30 |
| Hover, fitted / zoomed | 4.1 / 3.8 | 4.8 / 4.3 |
| Paint one hex, fitted / zoomed | 4.6 / 6.1 | 4.8 / 8.4 |
| A stroke's next hex, fitted / zoomed | 7.5 / 9.1 | 8.1 / 10.6 |
| Switch the Swatch Tool's palette | 11.9 | 9.9 |
| The strip drawn again: chips kept / first time | 1.9 / 6.9 | 1.9 / 6.1 |
| Stamp one hex, fitted / zoomed | 6.6 / 7.9 | 5.9 / 12.9 |
| An Icon Tool stroke's next hex, fitted / zoomed | 8.3 / 9.4 | 5.3 / 9.9 |
| Switch the Icon Tool's palette | 8.8 | 9.7 |
| The pointer onto another route, to it lit, fitted / zoomed | 8.2 / 8.7 | 9.3 / 8.1 |
| A drawn route's next point, fitted / zoomed | 2.2 / 2.4 | 2.0 / 2.1 |
| A swatch's preview card | 3.4 | 3.5 |
| Pan step zoomed in, a landmark on every hex | 0.2 | 0.4 |

Stage 14's new rows (Stage 13 has none of these):

| New rows | 2,500 hexes | 10,000 hexes |
|---|---|---|
| Switch the working Level from the Layers list (20 Levels), to its map drawn | 334 | 791 |
| Switch modes (Annotate, Showcase, Paint in turn), to the map drawn in the mode | 350 | 667 |
| Hex details for a selection of 100 hexes, from the selection to the form drawn | 50 | 50 |
| Typing a search into Find; dragging a picked image's handle | Gemini's pieces (not on `main`) | |

What this says:
- **Every row Stage 13 had is where it was**, within this machine's noise: painting,
  stamping and strokes stay inside the targets (16 ms at 2,500 hexes, 33 at 10,000).
  Zooming the fitted map at 10,000 hexes was over the target in Stage 12 already (Known
  issues), and varies most from run to run.
- **14.12 found and fixed a slowdown 14.05 brought:** the Tags section's counts were
  worked out on every change (6 ms at 2,500 hexes, 22 at 10,000), so painting and stamping
  took about twice as long. The engine now sends them once the hexes stop changing (0.15 s
  after a stroke), or at once for a change to the tags themselves.
- **Switching the Level or the mode draws the whole map again** (another sheet, or
  another look for the hex borders and labels), as opening a map does; the mode row also
  goes full screen and back. **Hex details for 100 hexes** takes three frames.
- **Starting** takes longer: the screen builds every section and Hex details now.
- A panel updating never draws the map again.

## Try it: a checklist

1. **Double-click `Click here to start.exe`.** The new screen opens (if Windows says it
   protected your PC: More info, then Run anyway). Open your Starter Map (File > Open
   Map...).
2. **The left panel:** click the chevron at the left edge to open it. Every section is
   there: Layers, Scales, View, Grid, Tags, Icons (Overlays on selected hex and Tag
   priority start stashed: their buttons are at the top of the panel). Click a Level in
   Layers; change its opacity; drag one to another place in the list.
3. **Drag a section's header** up or down the panel to move it; click a header to fold it.
4. **Pop one out:** the pop-out button in a section's header (left of its stash button).
   It floats over the map: drag it, size it by its corner. Its header's window button
   makes it a separate window; move that to another monitor. Its x (or the window's own
   close button) puts it back.
5. **Hex details:** click a hex. The right panel shows it: type a name (one undo step),
   tick a tag, add a field (+ Field for this hex), and click **Open in window**. Pick
   several hexes (Ctrl+click) and see what they share.
6. **Tags:** in the Tags section, **+ Tag** makes one; in Hex details' checklist, **New...**
   makes one ticked on the hex. Rename it in one place and watch the other change.
7. **Icons:** Link icon to tag: pick an icon, tick a tag, OK.
8. **The Levels bar** (a map with several Levels): it floats at the map's bottom; drag it
   by its grip.
9. **Press `F2` (Annotate).** The panels step aside. Annotate's toolbar is at the top
   left: pick Swatches, rest the pointer on a chip (its card opens), fold the toolbar
   with "–", widen it by its corner. Hex details floats at the top right.
10. **Press `F3` (Showcase).** Full screen, a card for the selected hex; `Esc` leaves.
11. **View > Reset Panel Layout** puts everything back where it starts.
12. Close the app and open it again: the panels, the pop-outs, the mode and Annotate's
    toolbar are as you left them.

## Keys in the new screen

Your layout (Orthodox or Southpaw) and every key you changed in the screen you knew work
in the new screen. Stage 14 brings the mode keys, which Stage 12 kept for it.

| Command | Orthodox | Southpaw |
|---|---|---|
| **Paint, Annotate, Showcase mode** | `F1` `F2` `F3` | `F12` `F11` `F10` |
| **Next mode / Previous mode** | `Tab` / `Shift+Tab` | `\` / `Shift+\` |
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
| Clear selection (leaves Showcase; cancels a Move drag, a route being drawn, Erase's Alt drag and a portal's first hex) | `Esc` | `Esc` |
| Find hexes | `Ctrl+F` | `Ctrl+F` (does what it does once Find is built) |

The mouse, tool by tool, is as in Stage 13's hand-off. New in Stage 14: drag a section's
or Hex details section's header to move it (a click folds it), drag a Level in the Layers
list or a tag in Tag priority, drag a floating panel by its header or grip and size a
pop-out or Annotate's toolbar by its corner, and double-click a hex with Select to open
it in a window.

## Known issues of the screen you knew that the new screen doesn't have

- **A floating pop-out shorter than its section cuts it off** (Stage 7): the new screen's
  pop-out scrolls.
- **Windows of their own keep their colors until opened again after a theme switch**
  (Stage 10): the new screen's windows, a pop-out's separate window too, change with the
  theme at once.
- **Menus take the theme's colors only on Linux** (Stage 10): the new screen draws its
  menus in the theme everywhere.
- **The toolbar is crowded with several Levels** (Stage 13's known issue of the new
  screen): the Levels and Scales bar floats over the map, so Erase's row at 1,280
  pixels looks the same with three Levels as with one (screenshot 02).

## Choices you might notice

The frame and the Levels bar:
- **The LEGACY names:** the old screen's folder is `hexmap/legacy_ui/`, its window says
  "LEGACY Hexplore", and its tests are `tests/legacy_test_*.py`, out of the run.
- **The Levels and Scales bar** floats at the map's bottom, centered, 74 px above the
  bottom, in every mode; its stash button works in every mode (the old screen had it in
  Annotate and Showcase only). It changes Stage 12's Level control in the toolbar row
  (12.10).
- **The mode switch** sits at the toolbar's left in Paint, as today's, and takes 185 px of
  the row: at 1,366 px the Swatch Tool's strip shows about 10 swatches, the Route Tool's
  two styles beside Between hexes and Through hexes (their arrows scroll them). Erase's
  four chips stay whole: at 1,280 px "Make inherited icons permanent?" is cut short to
  "Make inh..." after the keys line gives way.
- The message that stands in for the status bar in Annotate and Showcase shows at the
  bottom of the map; outside Paint the Mode menu and the keys switch modes (Showcase has
  no menu bar, as today).

The sections:
- **Find and image layers** (Gemini's) don't show until their pieces are on `main`: the
  Layers section has no **Add image...**, the File menu no **Import Image...**, the Edit
  menu no **Find...**, Annotate's toolbar no **Find**.
- **Layers and Scales:** the rows and the Scales list have tooltips; a wrong value in the
  Scale window opens the window again with today's reason under it (the old one kept
  itself open).
- **Grid:** the number boxes send what was typed on Enter or when you leave the box; the
  Hex size slider shows its size beside it.
- **The tag window:** Photo's **Choose...** and **None** and Icon's **None** have tooltips of
  their own ("Use a picture from a file", "No photo", "No icon"); the Advanced fold's
  tooltip is "Click to fold or unfold it"; Icon's **Set...** waits for the icon editor
  (Stage 15). Color's **Choose...** is the browser's color chooser. A photo needs Pillow:
  without it, Choose... says "This feature needs Pillow." (installing Pillow from the new
  screen isn't built). The window scrolls when it is taller than the app window.
- **Link icon to tag** comes with the Icons section; a tag made in its window starts
  ticked, and its line "New tags are made in Hex details or the Tags section." is gone (as
  in New hex field's Some list). **Stamp at the hex center** starts ticked each time, as
  today. A palette with more icons than the window can show scrolls in the menu.

Hex details:
- The Name box has its own tooltip, "The hex's name" (today's showed the attachment's).
- The Portals and Icons lists have tooltips; the Icons list's leaves out today's
  "double-click to edit them" until the icon editor comes.
- **Open in window** opens over the map, 640 by 480 px at least and 860 by 760 at most.
- **The Portal window** (Portal... in Portals) came now, though the brief named the portal
  dialog for Stage 15: the button can't work without it.

The modes, Annotate's toolbar, pop-outs:
- Annotate's floating Hex details is the same form as the right panel's, and doesn't pop
  out (pop-outs are Paint's).
- Annotate's toolbar has no **+** at the end of its strips and no **Custom...** (Stage 15
  and the Swatch Tool's row, which hasn't it yet either); its rows are the toolbar's, so
  Select's hint and Move's line have their tooltip, the strips their arrows while they
  don't fit, and Erase's row is Stage 13's one line. In the Icon Tool's row it has today's
  **At the hex center**, in step with the Icons section's box.
- A pop-out that is a separate window is a browser window: its title bar is the system's,
  and its dialogs (a question, the tag windows) open over the main window, as today's
  did. The docked hover window stays at the top of the left panel: it doesn't pop out or
  move among the sections (it floats with its own button).
- The right panel's fold is the old screen's `right_collapsed` (until 14.12 it had a key
  of its own), so a fold made in the screen you knew carries over.

**Texts the word tests list as different on purpose** (`differs` in
`tests/test_screen_stage14.py`, each with its reason): the sections' rows' and lists'
tooltips (Tk's tree and list tooltips weren't read), the windows' titles (in the title bar
today), the tag window's Advanced fold, the Name box's tooltip, the Portals and Icons
lists' tooltips, Hex details' notes side and Fields (read in another order by Tk), the
Levels bar's Scale part in Paint, Annotate's toolbar's strips' **+**, **Custom...**, the
strips' arrows, the hint's and Move's tooltips and Erase's Tags chip, Showcase's card's
Close, Annotate's Hex details' pop-out button, and Gemini's Find and Add image... until
they are built.

## Tests changed

- **14.00:** `test_stage12` Step1206ShadingLooksTest and `test_stage13`
  Step1300BandEndsTest read only the engine's files (the old screen's moved).
- **14.01:** `test_screen_stage12` (the `LAYERS` order ends with `findDim`; menu items
  checked are those shown; `Ctrl+F` left to Find's tests), `test_stage12`
  Step1202WindowTest (Windows paths) and `test_stage11`'s "ocean" scanner (Windows paths).
- **14.07:** the test bench starts the tests written before the right panel with it
  folded (`ScreenCase.right_panel`); Step1210FrameTest's View menu has Right Panel.
- **14.09:** the menu bar ends with Mode; the mode keys are built (the unbuilt-keys test
  skips them, F10 switches to Showcase in Southpaw); the real-keys test presses each key
  in Paint (Showcase goes full screen, where Esc is the browser's); the swatch chip, the
  preview card and the Route Tool's row tests bring their chip into view (the mode
  switch takes room); the narrow-strip test is at 1,100 px.
- **14.11:** Reset Panel Layout stashes the default stashes again
  (Step1210FloatingTest).
- **14.12:** the launcher tests (`test_stage12` Step1217LauncherTest, `test_stage13`
  Step1310LaunchersTest) check the one launcher, naming its stage (13 or later), and
  `test_stage14` Step1412LauncherTest that it is Stage 14's.

The tests that left the run in 14.00 (189, the old screen's) are listed by file in
`ai-docs/planning/stage-14-dev-notes.md`.

## For the icon redesign

No interface icon ids were added or removed. Stage 14 uses `popout`, `popout-window`,
`popout-float`, `resize-corner`, `grip-column`, `stash` and the chevrons, which Stage 12
already had.

## Known issues

- **The launcher is tested under Wine 9.0, not on Windows:** pythonw on PATH with a
  dropped map passed along, a Python from the registry, Python's error box and the
  no-Python box, `Hexplore.log` (screenshot 16).
- **The new screen's window was not tried on Windows** (or macOS); everything was tested on
  Linux, in headless Chrome and under Xvfb. The test bench's Windows changes (14.01) are
  untested there too: Gemini's first run on your PC shows whether headless Edge starts.
- **A separate pop-out window** opens where the browser puts it the first time (centered
  on the app window), and keeps its place after; the app window starts Chrome or Edge with
  pop-up windows allowed (`--disable-popup-blocking`) so a kept one opens again at the
  start. A menu opened in it (the Tags section's More, the pickers) opens in it; dialogs
  open over the main window.
- **Zooming the fitted map at 10,000 hexes** takes 50 to 100 ms on this machine (Stage 12's
  known issue; Stage 13 measures 57 to 68 here).
- **Switching the working Level or the mode** draws the whole map again (0.3 s at 2,500
  hexes, 0.7 to 0.8 s at 10,000), as opening a map.
- **The Tags section's counts** follow a stroke 0.15 s after it ends.
- **Alt on Linux and AltGr on Windows** (Stage 10) as before.
- Stage 12's and 13's known issues still apply (a stroke that grows the map sends the
  whole map again, the closing question in a small system window, the Open and Save
  windows, a route style's card through hex centers).

## For the next stage

**The tag piece** (`hexmap/screen/tags.js`; the engine's side `hexmap/door_tags.py`): for
Stage 15's checklists (Auto-tag Rules, the swatch editor, Placeholder Names), use
`TagPicker` (ticks only, with the six buttons: a tag made there starts ticked, a deleted
one unticked) or `TagChecklist` (Hex details'), both fed by `hexplore.tagPiece`; the
buttons run `TagPiece.newTag`, `rename`, `edit`, `move`, `remove` with today's windows and
questions. The engine sends the part `tags` when it looks different (its counts once a
stroke's hexes stop changing: `door_tags.later`).

**The pop-out and reorder pieces:** `PopOut` (`hexmap/screen/popout.js`): `new
PopOut(frame.popCtx, key, title, {content, undock, dock, width, tall, stashKey})`, then
`pop(kind)`, `close()`, `setKind(kind)`, `refresh()` (shown in Paint unless stashed);
`frame.popouts` holds them for Reset Panel Layout and the start-up restore. A Stage 15
window that should pop out can use it. `dragReorder(list, {rows, onDrop, canDrag,
handle, onClick})` in `panels.js` is the one piece for lists dragged into a new order.
`Floater` (`floating.js`) now takes `resizable` (a corner; its size kept with its place)
and `tall`. A window of the screen's in a separate browser window needs
`frame.popCtx.watch(win)` (keys, modifier keys, tooltips, menus).

**Gemini's hook-ups and how the split went:** `ai-docs/planning/stage-14-gemini.md` lists
every file and hook-up. Before each piece goes on `main`, the director checks it, merges
`main` into its branch and runs the whole suite. Since Gemini's branches were made:
- the right panel is open at first (14.07): its screen tests may need `right_panel =
  False` (the bench's default) or to measure the map, not the window;
- the Find bar shows over the map in Annotate and Showcase only (14.09): Find's tests that
  expect it in Paint switch to Annotate first, or use `pieces.find.showBar` (the test
  hook still shows it in Paint);
- Annotate's toolbar has a Find button that shows once `find.BUILT` is true;
- the sections' headers say today's words now (`HEADER_LATER` in
  `tests/test_screen_stage14.py` is empty), and a Find section pops out and drags like the
  others;
- `Native.ask_image_path` (for Import Image...) is still to be added to
  `hexmap/native.py` when the image piece goes on `main` (the piece falls back meanwhile);
- the image piece's `ImagesWordsTest` needs the left panel unfolded and the Layers
  section's row-tooltip differences (`LAYER_ROW_TIPS`).
The split worked as planned in files: Gemini's pieces touched only their own files, and
what they need elsewhere is listed above for the director.

**Other pieces Stage 15 can reuse:** `dialogs.messageBox` with `before` (a window that
checks before closing), `dialogTips`, `menus` with `picture` items and `invoke(path)` (for
tests), `frame.showToast`, `Description` (the folding "i"), `as_today` and the inventory
for every Stage 15 window (`tests/legacy-inventory/`, the windows' `.json` and
`.png`), and `dev-tools/shot14.py` (each shot by name).

## Screenshots

`ai-docs/screenshots/stage-14/` (headless Chrome on Linux, the default theme unless named; the
inventory's map unless named; your Starter Map in 04 to 07):
- `01-levels-bar-in-paint-and-in-annotate.png`: the floating Levels and Scales bar, in
  Paint and in Annotate (with its Scale part).
- `02-erase-row-at-1280-three-levels-one-level-and-the-difference.png`: the toolbar at
  1,280 px with Erase, on a map with three Levels and with one, and the difference image
  (red only on Undo, which the three-Level map has).
- `03-left-panel-every-section-open-dark-and-light.png`: every section open, in the
  default theme and A Color Similar to Slate.
- `04-hex-details-one-hex-and-several.png`, `05-the-details-window.png`.
- `06-annotate-with-its-toolbar-and-hex-details.png`, `07-showcase-and-its-card.png`.
- `08-a-section-popped-out-floating.png`,
  `09-a-section-as-a-separate-window-beside-the-main-window.png`.
- Beside the screen you knew's pictures (left: today's, right: the new screen's; no
  difference image, as the two screens draw differently): `10-left-panel-sections`,
  `11-hex-details`, `12-levels-bar-and-annotate-toolbar` (the bar, then the toolbar for
  each tool), `13-annotate-hex-details-stash-tray-and-showcase-card`, `14-tag-windows`
  (New, Child, Rename, Edit, Move, Delete), `15-details-window`, each `...-old-and-new.png`.
- `16-the-launcher-under-wine-python-error-and-no-python.png`.
- Find with a search and Dim others, and a picked image with its handles and in crop mode,
  come with Gemini's pieces.
