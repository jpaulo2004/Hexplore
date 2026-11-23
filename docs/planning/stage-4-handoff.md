# Stage 4 hand-off: Paint, Annotate and Showcase

Stage 4 is built on Stages 1 to 3 and tested. New choices are listed as S4-1 to
S4-24 in `DECISIONS_TO_REVIEW.md`. No earlier decision had to change.

## What I built

**Switching**
- A 3-part **Paint | Annotate | Showcase** switch at the far left of the toolbar,
  a **Mode** menu in the menu bar, `Tab` / `Shift+Tab` to cycle, and `F1`, `F2`,
  `F3` to jump. Tk's own Tab handling is overridden in the main window: a mode
  switch never moves the focus or types a tab, and the map gets the keys afterwards.
- In text boxes Tab still moves to the next box (and types a tab in notes), and
  separate windows keep normal Tab. F1 to F3 work from any box in the main window.
- Switching keeps everything: unsaved changes (the `*` in the title), the undo
  history, the selection and an active search. A stroke in progress is finished
  and kept as one undo step.
- The app opens in the mode you last used, Paint or Annotate (never Showcase).

**Paint** is the app as it was, with every tool, panel and shortcut. To make room
for the switch, the toolbar lost its "Tool" caption and got slightly tighter
spacing; it fits at 1280 pixels wide.

**Showcase**
- Full screen on Windows, macOS and Linux, with no menu bar, toolbar, side panels,
  status bar, coordinate labels or gaps between hexes. Photos are drawn edge to edge.
- Pan, zoom, the hover window, selection overlays, and click (or double-click) for
  a read-only details card with name, coordinates, tags, fields, attachment (with
  Open) and notes.
- `Ctrl+F` opens a floating Find bar: search, tag filter, Dim others, Prev/Next and
  a results list.
- Read-only everywhere: the document itself refuses every edit in Showcase, so no
  route can change the map, and the routes are also blocked on screen (tool keys,
  editing tools, undo/redo, double-click, dropping icons, menus, the details
  panel). Windows that edit close when you enter. File commands are off too.
- `Esc` clears the selection, a second `Esc` goes back to where you came from;
  `Tab`, `F1` and `F2` also leave. Leaving puts back the window's size, position and
  maximized state, the panels as they were, the toolbar, status bar and menu bar.

**Annotate**
- The Showcase look in a normal window with its menu bar, plus a small floating
  toolbar: the six tools, Undo, Redo, a Details toggle, Find, and a fold button,
  with the current tool's options below it (palette and swatches plus Custom color,
  brush tag, stamp icon). Drag it by its grip; it stays inside the window and
  remembers its place and whether it is folded.
- A floating details panel at the right (the same form as Paint's), which Fit now
  leaves room for. Double-click still opens the details pop-up window.
- Allowed: paint fills (paint, fill, erase), putting tags on hexes and taking them
  off, names, notes, fields, attachments, and icons. Everything else (the tag
  library and priority, palette editing, icon presets, the grid, Clear Paint)
  stays in Paint and says so when you try it.
- Undo and redo work for what Annotate allows. A Paint-only step at the top of the
  history waits for Paint (S4-18).

**Under the hood:** every undo step now has a kind (paint, tags, details, icons,
library...), and `hexmap/modes.py` says which kinds each mode allows. The document
checks before any change, so a refused edit never half-happens. The map file
format is unchanged (still version 2); only the "app" name inside it now says
stage 4.

## Test results

- **108 automated tests pass** on Python 3.9 (Tk 8.6) and 3.12 (Tk 9.0), with and
  without Pillow (7 photo tests are skipped without it), under Xvfb both without a
  window manager and with the Openbox window manager. All 91 earlier tests still
  pass unchanged.
- New: a mode policy and model test that tries 32 edit routes covering every edit
  kind in each mode (allowed ones change the map, refused ones raise and leave the
  map and its unsaved state exactly as they were, and a brush stroke can't sneak a
  refused edit in), and a GUI test that drives:
  - switching by the toolbar switch, the Mode menu, Tab, Shift+Tab (from the map
    and from the tag tree) and F1 to F3 (also from a text box);
  - Tab still moving through entries, number boxes, the details pop-up and the
    Find bar, and typing a tab in notes;
  - Showcase: full screen at the screen's size, no menu, panels, status bar,
    labels or gaps; every edit route refused with the map unchanged; pan, zoom,
    hover, the card, double-click, selection overlays, search, tag filter, dimming
    and Next all working; photos edge to edge;
  - leaving Showcase: same window size and position, a folded panel still folded,
    status bar, toolbar, menu and labels back;
  - Annotate: each allowed edit (paint, fill, erase, tag brush, stamp, name, field,
    tag checklist, notes, icon editor drag) and each refused one (library, priority,
    palettes, presets, grid, Clear Paint, `C`), and undo stopping at a Paint step;
  - unsaved changes and undo carrying across all three modes;
  - settings: the mode, toolbar place and fold, and the details panel remembered
    after a restart, and quitting from Showcase storing the mode and window size
    from before full screen.
- I also drove by hand (script) what the tests don't reach: the details pop-up in
  Annotate, Tab and Shift+Tab in the panel's boxes, the toolbar after the window
  shrinks, toolbar Undo/Redo, menus greyed in Annotate, Save in Annotate, a search
  carrying into Showcase, the Esc order, multi-select in the card, moving the hover
  window in Showcase, and quitting from Showcase with unsaved changes.
- **Screenshots** checked at 1366 x 768 and 2560 x 1440: Paint, Annotate (toolbar
  open and folded), Showcase with Find and the card, and a photo-full map in Paint
  and in Showcase (fitted and zoomed in): no gaps and no labels in Showcase. The
  photos are textures generated by code.
- **Performance**, 2560 x 1440 window, software rendering under Xvfb (a real PC
  should be similar or faster), whole map on screen:

  | Map | Mode | Switch to it | Full redraw | Pan step | Hover | Zoom step | Find + dim |
  |---|---|---|---|---|---|---|---|
  | 2,500 hexes, tag colors | Paint | 60 ms | 42 ms | 8 ms | 5 ms | 49 ms | 43 ms |
  | | Annotate | 82 ms | 37 ms | 8 ms | 5 ms | 43 ms | 47 ms |
  | | Showcase | 64 ms | 38 ms | 8 ms | 5 ms | 44 ms | 44 ms |
  | 2,500 hexes, a photo on every hex | Paint | 270 ms | 75 ms | 13 ms | 10 ms | 280 ms | 53 ms |
  | | Annotate | 314 ms | 68 ms | 14 ms | 8 ms | 268 ms | 53 ms |
  | | Showcase | 108 ms | 77 ms | 14 ms | 8 ms | 265 ms | 73 ms |
  | 10,000 hexes, tag colors | Paint | 166 ms | 129 ms | 17 ms | 8 ms | 122 ms | 134 ms |
  | | Annotate | 202 ms | 129 ms | 19 ms | 10 ms | 124 ms | 133 ms |
  | | Showcase | 149 ms | 151 ms | 17 ms | 8 ms | 130 ms | 159 ms |

  The modes cost nothing extra once you are in them. Switching with photos takes
  about 0.3 s because the photos are rebuilt for the new hex size and gap. The
  zoom step includes rebuilding every photo at the new size. "Switch to it" doesn't
  include the window manager's own time to go full screen.
- **Fixed while testing:** leaving Showcase left its hint in Paint's status bar;
  on Linux with a window manager, quitting straight from Showcase could remember
  the full-screen size as the window size; in Annotate, Fit put part of the map
  under the details panel; cancelling the Save question when quitting from
  Showcase dropped you out of Showcase; Annotate had no way to paint a custom color.

## Checklist for you to try

**Switching**
1. Start the app (`py main.py`). Click **Annotate**, then **Showcase** in the
   switch at the top left. Press `Esc` to come back.
2. Click on the map and press `Tab` a few times: Paint, Annotate, Showcase, Paint.
   `Shift+Tab` goes backwards. Try `F1`, `F2` and `F3`.
3. Click in the Columns box under Grid and press `Tab`: the cursor moves to the
   next box and the mode stays. In a hex's Notes, `Tab` types a tab.

**Paint**
4. Check your usual tools, panels and shortcuts work as before.

**Annotate**
5. Press `F2`. Pick a swatch in the floating toolbar and paint a few hexes; try
   Fill, Erase and **Custom...**.
6. Choose **Tag brush**, pick a tag from the toolbar's tag menu and brush it on.
7. Click a hex and change its name, notes and a field in the panel on the right.
   Double-click a hex for the pop-up window.
8. Choose **Stamp**, pick an icon and stamp it. Open the hex's icon editor and
   move an icon. Press `Ctrl+Z` and `Ctrl+Y`.
9. Try something Paint-only, such as Edit > Palettes... (greyed) or `C`: a note
   at the bottom explains.
10. Drag the toolbar by its dots, fold it with "–", hide the panel with
    **Details**, quit, and start again: it opens in Annotate the way you left it.

**Showcase**
11. Press `F3`. The map fills the screen with no gaps or labels. Pan, zoom, hover.
12. Click a hex: the card at the top right shows everything about it, read-only.
13. Press `Ctrl+F`, type "forest", tick "Dim others", step with Next.
14. Try to change something: number keys, dragging with a tool, `Ctrl+Z`,
    double-click. Nothing changes.
15. Press `Esc` (twice if a hex is selected): the window comes back exactly as it
    was, with folded panels still folded and the status bar back.
16. Paint something, go to Showcase and back: the title still shows `*` and
    `Ctrl+Z` undoes it.

## Known issues

- **Not run on Windows or macOS.** Full screen uses Tk's own switch, which both
  support, but I could only test it on Linux (with and without a window manager).
- On many Mac keyboards F1 to F3 need `fn`, and F3 may open Mission Control
  instead; Tab and the Mode menu always work.
- On Linux the menu bar comes back half a second after leaving Showcase.
- Showcase's card and Find bar float over the top right of the map and can cover
  hexes there; close them with x. In Annotate the details panel covers the right
  edge (Fit allows for it; hide it with **Details** for the whole window).
- If the window shrinks, the floating toolbar is pushed inside it, and it stays
  there when the window grows again.
- Annotate's swatch strip is narrower than Paint's, so the Default palette already
  scrolls with the small arrows.
- Without gaps, neighboring hexes of the same color join into one shape, so a big
  unpainted area reads as one region. That's the gapless look, as intended.

## Everything still open, all four stages

**Known issues**
- All stages: tested on Linux only. Windows and macOS (DPI, taskbar icon, opening
  attachments, the Pillow install, full screen, F keys) are untested.
- Stage 1: the one-click Pillow install fails on Linux Pythons that block pip
  (the manual command is shown); zooming a 10,000-hex map is a little stepped
  (about 0.1 s per step); no drag and drop in the tag tree; `Ctrl+Z` while typing
  undoes the whole field edit; the hover window can cover the map on small screens.
  (The Tab key item from Stage 1 is now resolved.)
- Stage 2: icon opacity is simulated on screen; text icons can't be mirrored or
  clipped on screen; panning with an icon on every hex runs at about 30 frames a
  second; labels can cover icons on small hexes; the icon editor works on one hex
  at a time.
- Stage 3: photos keep their old size while zooming, then take up to half a second
  to rebuild; photo edges are hard-edged on screen; tiling shows seams with photos
  that aren't made to tile; big tiled maps use more memory.
- Stage 4: the items in the section above.

**Decisions awaiting your review:** all 84, none reviewed yet: S1-1 to S1-28,
S2-1 to S2-18, S3-1 to S3-14 and S4-1 to S4-24. The Stage 4 ones most worth a look:
S4-3 (no switch on Annotate's toolbar), S4-4 (Showcase is left by keyboard only),
S4-12 (file commands off in Showcase) and S4-17 (what stays in Paint).
