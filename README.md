# Hexplore

A desktop map maker built on hexagonal grids, for worldbuilding and fantasy maps,
tabletop RPG hex crawls, and board or war game design. Paint hexes, tag them
(`biome > water > deep water`, `settlement > city`), give them names, notes,
custom fields, routes and portals, then search and highlight what you need.

This build contains **sixteen stages**: foundation and tags, icons and the icon
editor, palettes and photo fills, the Paint / Annotate / Showcase modes, Stage 5
(customizable shortcuts, placeholder names, a map that grows as you paint, auto-tag
rules, movement costs), Stage 6 (**Levels** and **Scales**), Stage 7 (colors that
carry tags and icons, Air and Void, elevation, rules as text, stacking Levels,
one-way portals, an Export dialog, panels you can drag, stash and pop out), Stage 8 (a
start-up program for Windows, a **Move** tool, **icon palettes**, an Erase legend, Hex
details in sections, a hover window that docks, **imported images**) and Stage 9: the
name **Hexplore**, a **one-row toolbar**, the **Orthodox** and **Southpaw** key
layouts, **routes** (rivers, roads, trails) and route styles, a tool for **portals**, new terrain palettes and the **Underground** palettes, **Elevation and
Obstructed View?** on every terrain swatch, hex borders in every mode, descriptions
that fold away, tooltips on everything, and smooth icons that stay crisp on every
monitor) and Stage 10: **seven tools** with new names and keys (**Swatches, Icons,
Routes, Portals**; the tag-stamping tool is gone), tags put on hexes in **Hex details** with
**one tag checklist** everywhere, icon pictures in menus, a `{swatch}` placeholder so
every swatch names its hexes, **route palettes** with new built-in styles, **Erase**
removing routes, a hover window with **folds**, a **Scales** section, side panels that
never hide anything, and **themes**: twelve built-ins, a purple default and a **theme
editor**) and Stage 11: **water** in place of ocean in the starter tags, routes that
**join** cleanly where they meet, the **routes and portals of other Levels** shown faded
on the one you work on, **Routes** and **Portals** in the hover window, **fields on
other hexes** (every painted hex, or those with chosen tags, now and later),
**cropping** image layers, **drop shadows** with an **Elevation Shading** window and a
light picker, and **pattern icons**: every terrain and underground tag brings its
swatch's pattern (peaks, trees, waves...), with Erase's **Make inherited icons
permanent?**. Stage 12 starts **the new screen**: Hexplore split into an engine (the
map and everything it works out) and a screen drawn with web tools, which opens in a
window of its own beside the screen you know (see The new screen). It brings **eleven
light themes**, drop shadows that keep their full width to their ends, hex borders over
the shadows, and swatch chips that show their icons. Stage 13 gives the new screen
**every tool** (the Icon Tool, Move, Erase, the Route Tool with the route under the
pointer lighting up, the Portal Tool with its marker window), **37 landmark icons** in
three new icon palettes (in both screens), **preview cards** when the pointer rests on
a strip's item, and **holding Space to freeze every hover effect**; drop shadow ends
follow your picture. Stage 14 makes **the new screen the one that opens**: its left
panel's sections (Layers, Scales, View, Grid, Overlays' Range, Tags and Tag priority,
Icons with Link icon to tag), **Hex details** in the right panel (with Open in window),
the **Paint, Annotate and Showcase** modes with Annotate's floating toolbar, the Levels
and Scales bar floating over the map, and panels that **pop out** (over the map or as a
window of their own), stash and drag into a new order. Stage 15 completes **all editor
and dialog windows** in the new screen: **Help**, **Edit > Shortcuts...**, **View >
Elevation Shading...**, the **theme editor**, **Edit > Placeholder Names...**, **Edit >
Auto-tag Rules...** (builder, Rule Library and Advanced text mode), the **icon editor**
(on a hex, for a tag, and **your own picture icons**), **Edit > Palettes...** and the
swatch editor, **Edit > Icon Palettes...**, **Edit > Route Palettes...** and **New
route style**, the strips' **+**, **Custom...** and right-click menus, and **File >
Export Image...**. Stage 16 adds **playing together**: a **Player View Window** for a
second monitor or shared display, **Edit > Players' View...** (Open Levels, Open Scales,
Hide by kind or per item with faded ghosts for the DM, Hover folds, Players list), **tokens**
and the **Token Tool** (`R`, Southpaw `U`) on the **player layer**, a **Hold** toggle and
**Release** button on the toolbar, and the optional **Online Play** module (`Help > Install
Online Play...`, `File > Host Game...` for same-house LAN or free Cloudflare tunnel
internet play, DM Allow/Deny/Remove, player-made characters, shared chat and whispers,
hex pings, and `Look here`). After Stage 15, the old tkinter screen was removed (its code
is at the git tag `old-screen`, and its words and pictures are in
`tests/legacy-inventory/`); "as today" from now on means what the new screen on
`main` does. Stage 16's notes are in `ai-docs/handoffs/stage-16-handoff.md` (earlier stages' in
`ai-docs/handoffs/stage-15-handoff.md` to `ai-docs/handoffs/stage-5-handoff.md`), and the choices made before Stage 12 are
listed in `ai-docs/planning/decisions-S1-S11.md`.

## Setup on Windows

1. Install Python 3.9 or newer from [python.org](https://www.python.org/downloads/)
   (tick "Add python.exe to PATH"). The standard installer includes tkinter, which the
   app needs.
2. **Double-click `Click here to start.exe`** in this folder. It starts the app (the new
   screen) with no console window. It isn't signed, so the first time you start it
   Windows may say it **"protected your PC"**: choose **More info**, then **Run anyway**.
   Your Stage 13 folder still has the old tkinter screen if you want to open it.
   - It finds your Python by itself (the one on PATH, the `py` launcher, or the ones
     Windows has registered), skipping any older than 3.9 or without tkinter.
   - Drop a `.hexmap` file on it to open that map.
   - If the app stops while starting, it shows Python's message; the whole of it is
     in `%TEMP%\Hexplore.log`. If no Python will do, it says how to get one.
   - Its source is in `launcher/` (`launcher/build.md` says how to build it).
3. With several monitors at different Windows scaling (100%, 150%...), the window
   draws itself again at a monitor's scale once you let go of it there, so it stays
   crisp and the same size on each.

The steps below still work, and are the way to start the app on macOS and Linux.

1. Open a terminal in this folder and, optionally, install Pillow:

   ```
   py -m pip install -r requirements.txt
   ```

   This step is optional: Pillow is only needed to bring in a picture (an imported
   image, a tag's photo, or your own picture icon) and to export an image. The app offers
   to install it for you the first time you need it.
2. Start the app:

   ```
   py main.py
   ```

   You can also open a map straight away with `py main.py mymap.hexmap`.
   (`--new-screen` and `--legacy` are still accepted for old shortcuts and open the app
   as usual.)

**macOS / Linux:** use `python3` instead of `py`. On Linux, if tkinter is
missing, install it with your package manager (for example
`sudo apt install python3-tk`).

**Running the tests:** `py -m unittest discover tests` (`python3` on macOS and Linux).
No screen is needed: the new screen's tests run in Google Chrome, Chromium or Microsoft
Edge without a window (where none is installed they are skipped and say so). One test
presses real keys in an app window and runs only with an X display (`xvfb-run -a` on
Linux).

## The new screen

From Stage 12 Hexplore is two parts: an **engine** (the map, your tags, palettes and
settings, and everything worked out from them) and a **screen** drawn with web tools. After
Stage 15 the old tkinter screen (`hexmap/legacy_ui/`) was removed: its code is kept at the
git tag `old-screen`, its words and pictures are in `tests/legacy-inventory/`, and
"as today" from now on means what the new screen on `main` does (your Stage 13 folder has
a working copy of the old screen). Both read the same maps and
`user_data/`, so a map saved in the new screen opens in the Stage 13 screen with nothing
lost, and the panels' places are kept under the same settings.

**Opening it:** double-click `Click here to start.exe`, or run `py main.py` (`python3
main.py` on macOS and Linux). It opens in a window of its own, with no tabs or address
bar: on Windows, Microsoft Edge's app window (every Windows 11 has Edge; nothing to
install); on macOS and Linux, Chrome, Edge or Chromium's, or your default browser if none
of them is there. The window remembers its size and whether it was maximized. Every
Hexplore key reaches the app: the browser's own keys (help, find, reload, full screen,
zooming the page...) are off.

**Closing it** with unsaved changes asks **Save / Don't Save / Cancel** in a small
window of the system's own, just after the app window closes; Cancel opens the app
window again where it was. When the window closes, the engine stops.

**What it has:**
- **The map, drawn in full** and smooth at every zoom: paint, photos, tag looks, Air and
  Void; every icon (shapes, text icons, the built-in icons, pattern icons and the icons
  hexes get from their tags and swatches); drop shadows and Obstructed View shading;
  routes with their joints; portal markers; image layers with their crops; the Level
  stack with real see-through, other Levels' faded routes and portals; hex borders
  and coordinate labels; panning, zooming (it glides) and Fit Grid to Window.
- **The frame:** the menu bar (File, Edit, View, Mode), the toolbar row with the Paint |
  Annotate | Showcase switch, the seven tools, Undo, Redo and Clear paint, the status
  bar, the left and right panels with their dividers, tooltips on every control.
- **The Levels and Scales bar** (Stage 14) floats over the map whenever the map has more
  than one Level, in every mode: Up (`Z`), the Level's name, Down (`X`), Show other
  Levels (`G`); in Annotate and Showcase it also names the Scale, with Back up (`B`).
  Drag it by its grip; it stashes and remembers its place. `Alt`+click a hex to see it at
  the next smaller Scale; the breadcrumb above the map names the Scale in Paint.
- **The left panel's sections** (Stage 14), as in the screen you knew: **Layers** (the
  Levels, top of the stack first, with each one's eye and opacity, Add above, Add below,
  Rename..., Move up, Move down, Delete, and dragging a Level to a new place),
  **Scales**, **View**, **Grid**, **Overlays on selected hex** (Neighbors, Line to cursor
  and Range), **Tags** (the tag manager, with New..., Child..., Rename..., Edit...,
  Move..., Delete... and their windows), **Tag priority** (drag to reorder) and **Icons**
  (the Icon Tool's icon, Stamp at the hex center, and **Link icon to tag**). A tag made
  in a tag checklist's window starts ticked there, and a change to the tags shows at once
  in every checklist on screen.
- **Hex details** (Stage 14) in the right panel (View > Right Panel), following the
  selection, one hex or several: Coordinates (with More), Name and its attachment,
  Portals (Portal..., Go, Marker..., Remove, Default marker...), Fields (standard fields
  and the hex's own, New hex field with its "Some" list), Icons, Tags (the one tag
  checklist with its six buttons) and Notes; typing is one undo step per box. Its
  sections drag into a new order and fold, the same in every Hex details; **Open in
  window** opens a larger one with a big notes box (a double-click on a hex with Select
  opens it too).
- **The modes** (Stage 14): **Paint** (`F1`), **Annotate** (`F2`) and **Showcase**
  (`F3`); `Tab` and `Shift+Tab` go round them (Southpaw `F12`, `F11`, `F10`, `\`,
  `Shift+\`). Annotate and Showcase give the window to the map: the side panels, the
  toolbar and the status bar step aside, and float over the map instead: **Annotate's
  toolbar** (every tool, Undo and Redo, Details; under it the tool's own row, the same
  strips with their preview cards; drag it by its grip, fold it to one line with "–",
  size it by its corner), **Hex details** (in Annotate), **Showcase's card** (in
  Showcase, read-only), the Levels and Scales bar, the **Stashed** tray while something is
  stashed, and the status bar's message at the bottom of the map. Showcase goes full
  screen, only selects, and `Esc` leaves it. What each mode lets you change is the
  engine's, with the screen you knew's words when it says no. The mode you were in comes
  back the next time (Showcase leaves you in the mode you came from).
- **Panels you can move** (Stage 14): every left-panel section and Hex details has a
  **pop-out** button in its header: out of the panel it **floats over the map** (drag it
  by its header, size it by its corner), and its own header's button makes it **a
  separate window** that can go anywhere, another monitor too. Its x, or the separate
  window's close button, puts it back where it was. Drag a section's header up or down
  to move it in the panel (a click folds it), stash any panel, and **View > Reset Panel
  Layout** puts everything back where it starts. All of it is remembered.
- **File:** New Map, Open Map..., Save, Save As... (the system's own Open and Save
  windows), Import Image..., Export Image... (`Ctrl+E`), Clear Player Layer...,
  Host Game... (when Online Play is installed) and Quit; **Edit:** Undo, Redo,
  Find..., Clear Paint, Clear Selection, Palettes..., Icon Palettes..., Route
  Palettes..., Placeholder Names..., Auto-tag Rules..., Players' View..., Shortcuts...;
  **View:** the map's switches, Left Panel, Right Panel, Hover Window, Routes in the
  Hover Window, Show Other Levels, Reset Panel Layout, Auto-expand Canvas, Player View
  Window, Lock Player View, Elevation Shading... and Theme (including Edit Themes...);
  **Help:** Controls, Auto-tag Rule Syntax, Install Pillow..., Install Online Play... /
  Remove Online Play..., Show Warnings Again and About Hexplore.
- **The editors and picture icons:** non-blocking editor windows (`Help`, `Shortcuts...`,
  `Elevation Shading...`, `Edit Themes...`, `Placeholder Names...`, `Auto-tag Rules...`
  with its Rule Library and Advanced text mode, the hex **icon editor**, `Palettes...`
  with the **swatch editor**, `Icon Palettes...`, and `Route Palettes...` with **New
  route style**), the **+** and right-click menus on the Swatch, Icon and Route strips
  (and **Custom...** on the swatch strip), and **your own PNG/JPG/BMP/WebP/GIF picture
  icons** in the icon editor.
- **The hover window**, floating or docked, with its folds, and the hover outline.
- **Every tool** (Stages 12, 13 and 16), as in the screen you knew: **Select** (`1`), the
  **Swatch Tool** (`2`; every swatch chip shows the icons a hex painted with it gets),
  the **Icon Tool** (`3`), **Move** (`4`), **Erase** (`Q`: its row on one line with four
  chips, Paint, Icons, Routes and & everything else), the **Route Tool** (`W`), the
  **Portal Tool** (`E`, with its marker window) and the **Token Tool** (`R`, Southpaw `U`).
  See Erasing, Routes, Portals and Playing together for what each does.
- **Preview cards** (Stage 13): rest the pointer on a swatch, an icon or a route style
  in a tool's strip and a card opens beside it, in place of the tooltip: the item large
  on a hex, with **Inherited Tags & Fields** and **Inherited Icons** under it. Move the
  pointer onto the card to click its folds; they stay as you leave them.
- **Hold Space to freeze every hover effect** (Stage 13): while Space is held, the hover
  outline, the lit route, the lines that follow the pointer, the hover window, the status
  bar and an open card stay as they are; clicks on the map do nothing, panning and
  zooming still work. Let go and everything catches up.
- **Themes:** the twelve dark themes and **eleven light ones** (see Themes).
- Your keys, in the Orthodox or Southpaw layout, with the ones you changed in **Edit >
  Shortcuts...**.

## What starts on and off

New options start off, so the app opens simple:
- **Coordinate labels** start off (`C` turns them on, in Paint).
- Every **overlay on the selected hex** (Neighbors, Line, Range) starts off.
- **Find** starts with **Dim others** on and **Highlight** (the outline round each
  match) off, so matches stand out because everything else is dimmed.
- A tag's looks, movement and elevation are off until you switch on its **Advanced**
  section (see Tags).
- A new map has one Scale and one Level; other Levels start hidden; diving into a big
  hex shows only its own small hexes.
- Hex details opens with a one-line readout, `Hex (2, -1)`, in the coordinate style
  the View section uses; **More** at its right shows the old seven lines.
- The look is the theme **Color No. 216-190-216**, a soft lavender dark theme;
  **View > Theme** has eleven more dark ones, Claude Classic (the look of Stages 1 to 9)
  among them, and in the new screen eleven light ones (see Themes).
- These start on: **Elevation Shading** (drop shadows), **Routes from other Levels**
  and **Portals from other Levels**, and Erase's **Make inherited icons permanent?**.

## Modes

The app has three modes. Switch with the 3-part switch at the left of the toolbar,
the **Mode** menu, `Tab` (and `Shift+Tab` to go back), or `F1`, `F2`, `F3`.
Switching never changes the map: unsaved changes, undo, the selection and a search
all carry across.

- **Paint** (`F1`) is the full app: every tool, panel, menu and shortcut below.
- **Annotate** (`F2`) shows the map the way Showcase does (no coordinate labels,
  hex borders off to start, no side panels or status bar) in a normal window, with a
  small floating toolbar and a details panel. Here you can paint with any palette
  or a custom color, fill and erase, put tags on hexes and take them off, edit
  names, notes, fields and attachments, place and edit icons, move hexes, draw and
  erase routes and make portals. The tag library, tag priority, palettes, icon
  palettes, route palettes, Levels, image layers, the grid and Clear Paint stay in
  Paint.
  Drag the toolbar by its grip, fold it with "–", and hide or show the details
  panel with its **Details** button; all of that is remembered.
- **Showcase** (`F3`) is full screen and view-only, for presenting. Pan, zoom,
  hover, click a hex for a read-only details card, and search and highlight with
  `Ctrl+F`. Selection overlays still show. Nothing can be changed, and file
  commands wait until you leave. `Esc` clears the selection, and a second `Esc`
  goes back to the mode you came from (`Tab`, `F1` and `F2` also leave).

`Tab` keeps its usual job in text boxes (moving to the next box, or typing a tab
in notes) and in separate windows such as the hex details pop-up.

## Features

**Grid and view**
- Rectangle, hexagon, parallelogram, triangle and free-form grids, pointy-top or
  flat-top, up to 100 x 100 (raise **Expand maximum** in the Grid section for up to 250 x 250).
- The map grows as you paint near its edge (see Auto-expand below).
- Axial, cube or offset (odd-r / odd-q) coordinate labels. Hex borders (the lines between
  hexes) turn on and off with `V` in every mode; each mode keeps its own setting.
- Pan with right or middle drag (or left drag with the Select tool), zoom around the cursor, fit to window.
- With the Select tool, `Ctrl`+drag (`Cmd`+drag on macOS) adds every hex the drag
  passes over to the selection, so scattered hexes can be gathered and then tagged at
  once in Hex details. `Ctrl`+click still adds or removes one hex, `Shift`+drag boxes.
- Overlays on the selected hex: neighbors, a hex line to the cursor, and a range.

**The toolbar**
- **One row**: the modes, then the seven tools in this order: **Select** (`1`),
  **Swatches** (`2`), **Icons** (`3`), **Move** (`4`), **Erase** (`Q`), **Routes**
  (`W`) and **Portals** (`E`), then the current tool's options, then Undo, Redo and
  Clear paint. Everywhere else (tooltips, Help, messages) they are called the **Swatch
  Tool**, the **Icon Tool**, the **Route Tool** and the **Portal Tool**, so they aren't
  mixed up with the left panel's Icons section. The options are the palette and its
  swatches for the Swatch Tool, the icon palette and its icons for the Icon Tool,
  Erase's legend, the Move tool's line, the route palette and its styles for the Route
  Tool, and Two-way / One-way with the marker for the Portal Tool. Where the window is
  narrow the strips get shorter (their arrows stay), and long lines of text shrink to
  two small lines.
- **Shift + mouse wheel** over the map steps through the current tool's strip, for
  the Swatch Tool, the Icon Tool and the Route Tool alike, going round at the ends;
  the status bar names each one.
- **Fill** is part of the Swatch Tool: **Shift+click** fills from the hex clicked
  (one undo step).
- **Every control has a tooltip**: point at it for a moment. Tooltips stay on the
  screen, flipping above or sliding left near its edges.
- **Descriptions fold away.** The short explanations under section titles and in
  dialogs start with a small "i": click it to fold the text to one line, and again to
  unfold it. Longer explanations are in the tooltip. Folds are remembered.
- **Clear paint** asks first ("Don't ask again" is there; **Help > Show Warnings
  Again** brings such questions back). Dialogs open centred on the main window.

**Painting, palettes and photos**
- The Swatch Tool paints with the current swatch or a custom color.
- The toolbar's **palette** dropdown picks a palette; its swatches (colors or photos)
  fill the strip next to it. Built-in palettes: **Terrain & Biomes** (the default),
  **Muted Terrain**, **Underground**, **Muted Underground**, Basic (the old Default)
  and Political. The old Colorblind-friendly
  palette is a file you can import (`assets/palettes/Colorblind-friendly.hexpalette`,
  in the palette editor's Import).
- The **+ hexagon** at the end of the strip makes a new swatch in the swatch editor
  (color or photo, name, tags, icons). On a built-in palette it first offers an
  editable copy.
- **Terrain & Biomes** has 21 swatches, from deep water, shallow water, coral reef and
  beach through meadow, savanna, farmland, forest, jungle, taiga, swamp, tundra,
  glacier, desert, badlands and blighted land to hills, mountain, high peaks and chasm.
  **Muted Terrain** has the same swatches, names and tags in softer colors.
  Grassland, snow and lava left the palettes: hexes painted with them keep their color
  and tags.
- **Underground** is for caves and dungeons: cavern, rubble, old mine,
  stalagmite forest, fungal grove, crystal grotto, ice cave, salt cavern, flooded
  passage, mineral pools, foul air, webbed tunnels, chasm and solid rock, each with
  its own tag under "underground" (mineral pools, foul air and webbed tunnels are
  also hazardous). **Muted Underground** mirrors it. Upper ledge left both: hexes
  painted with it keep their color and its tag.
- Every terrain and underground swatch's tag brings the swatch's **pattern icon**
  (see Pattern icons), so a painted hex shows its peaks, trees or waves.
- **Edit > Palettes...** (or "Edit palettes..." in the dropdown) makes your own:
  add swatches (a color or a photo), duplicate and edit any palette, and import or
  export `.hexpalette` files. **Edit...** on a swatch opens the swatch editor (below).
- **Photo swatches** either crop into each hex or tile as a texture across
  neighboring hexes. Adjust a hex's photo in the icon editor, where it is the bottom
  layer. Photos need Pillow; the app offers to install it.
- Shift+click fill spreads over connected hexes that show the same color or photo.

**Colors that carry tags and icons**
- A palette color can carry **tags** and **icons**. A hex painted with that swatch
  gets them: a lava color can add the `lava` and `hazardous` tags, and an icon.
  The palette editor's swatch list has a Tags column; the **swatch editor** sets the
  name, color, tags and icon layers, with the change reaching every hex painted with
  that swatch on every Level and Scale. Built-in palettes are read-only (duplicate one
  to change it).
- Color tags show like any tag, after the hex's own tags. Right-click one in Hex
  details to **Block** it on that hex. Changing a swatch's color repaints the hexes
  linked to it; the same color picked by hand isn't linked.
- Color icons draw over the tags' pattern and under the tag icon and the hex's own icons. Only hexes with their
  own linked paint show them (a small hex showing its big hex's paint doesn't repeat
  the icon).

**Air and Void**
- Every palette's strip starts with two special swatches. **Air** (a sky-blue hex
  with a broken rim) is see-through: where nothing below it on this Level has a color, it shows the
  Level below, faded. **Void** (a black hex with a grey rim) is the bare background:
  a hole that hides what is under it.
- They carry no tags or icons. The status bar and hover window name them. An exported
  PNG leaves them see-through.

**Tags**
- A tag tree of any depth. Each tag can have custom fields (text, number, yes/no,
  pick from a list). A hex can have any number of tags.
- Child tags count as their parents: a "deep water" hex is also "water" and "biome"
  for search, filters and fields.
- **The Advanced section.** In the tag editor, a tag's **Color, Photo, Icon,
  Movement** and **Elevation** sit in a folded Advanced section with one switch,
  **"Use advanced features for this tag"**. While it is off, the tag has no look, no
  movement effect and no elevation (its values are kept, greyed out). A child tag
  without a value of its own uses its parent's, as before.
- **Hand paint wins over tag looks.** A tag's color or photo shows only on hexes
  without hand paint. When a hex has several tags with a look, the **Tag priority**
  list (drag a row to reorder it) decides which one shows.
- One **global tag library** shared by all your maps (kept in `user_data/`), plus
  tags that belong to a single map. In the tag tree, blue tags belong to this map only,
  grey ones are library tags this map doesn't use yet, and orange ones are library
  tags that came with a map from another computer.
- Starter tags: settlement (village, town, city, capital, with a population field),
  dungeon, biome (water with deep and shallow water, and a tag for every
  terrain swatch: meadow, forest, jungle, hills, mountain, desert, swamp, tundra,
  beach, coral reef, mudflats, savanna, farmland, taiga, glacier, badlands, blighted
  land, high peaks, chasm...), underground (one tag per Underground swatch), coast,
  hazardous and faction (Church of Moradin, Cult of Kurtulmak, Primordial Conclave).
  The terrain tags have their Elevation and Obstructed View? switched on (below), and
  the terrain and underground tags have their swatch's pattern as their icon; the
  rest start plain. An existing library gets the new starter tags and values once (a
  tag you deleted or renamed is left alone; a backup is kept as
  `user_data/tag_library.before-stage9.json`).
- **Water.** Stage 11 renamed ocean, deep ocean and shallow ocean to **water**, **deep
  water** and **shallow water**, and removed warm ocean and cold ocean. Your library was
  updated once (a tag you had renamed is left alone; the backup is
  `user_data/tag_library.before-stage11.json`). A map loses warm and cold ocean when it
  is opened, and then counts as changed (`*`), so saving keeps the update. A rule that
  tests one of them says the tag no longer exists.
- **Tagging hexes by hand happens in Hex details.** Select a hex (or several:
  `Ctrl`+click, `Ctrl`+drag or `Shift`+drag) and tick tags in Hex details' **tag
  checklist**; with several hexes selected a tick goes on all of them at once. This
  works in Paint and Annotate. Tags also reach hexes on their own, through swatches,
  icons, routes and auto-tag rules.
- **New tags are made in two places only:** Hex details' Tags section and the left
  panel's Tags section (their **New...** and **Child...**).
- **One tag checklist everywhere.** Every window that gives something a set of tags
  (Link icon to tag, the swatch and palette editors, the icon editor, New route style)
  shows the same tag tree with tick boxes, ticks only, with a line saying where new
  tags are made. In windows with OK and Cancel the ticks apply on OK.
- **Quiet tags.** A new tag that nothing on the map shows or uses (no color, photo or
  icon, no Elevation, no Obstructed View? and no movement cost) brings a warning: the
  tag won't show on the map, though Find's tag filter, the hover window and Hex details
  still find it. **Give it a look...** opens the tag editor's Advanced section; **OK**
  carries on; "Don't ask again" is there.

**Elevation**
- A tag can have an **elevation**: a whole number, negatives included, in its
  Advanced section, under Movement, and an **Obstructed View?** (Yes, No, or the same
  as its parent): whether the terrain blocks the view (forest, jungle, mountains...).
  Every terrain swatch's tag has both, from chasm (-1) to high peaks (3); the
  hand-off lists them. A child with an empty box takes its parent's; the line under the
  box says what the tag comes to.
- **Elevation** and **Obstructed View?** are standard fields: they come first in Hex
  details' Fields, on every hex whose tags give them. Type another elevation, or tick
  the box the other way, to give one hex its own value (an x puts the tags' value
  back). The hover window and Showcase's card show them too.
- A hex's elevation is its own, else the highest among its tags (by hand, from its
  big hex, from its color, kept and from rules); a hex with none has no elevation. Its
  view is obstructed when it says so itself, else when any of its tags says Yes.
- **Elevation Shading** (on to start; the View menu's tick turns it on and off) draws
  **drop shadows** where the ground drops: a hex gets a dark band along each side where
  the hex beside it stands higher and lies toward the light. Hexes whose Obstructed
  View? is Yes (forests and the like) stand half a level higher, so they cast **tree
  shadows**. Every shadow is equally dark, a hex's bands join at its corners, and they
  run over the hex borders. Swatch colors stay true. It works in every mode and on
  every Scale, in Showcase and in exports.
- **View > Elevation Shading...** opens its window: **Show elevation shading**, the
  light's name, the **light picker** (a hexagon in the map's orientation: click one of
  its six sides, six corners or the middle, **All sides (from above)**, or drag the sun
  round it; with the picker focused, `A` and `D`, Southpaw `K` and `;`, step it round),
  **Shadow width** (**Grows with the drop** or **Same everywhere**), then **Obstructed
  View shading?** with **Same as elevation** or **Unique** (a light and width of their
  own for tree shadows). A preview of meadow, forest, hills, mountain and high peaks
  follows your choices; everything is remembered.
- Auto-tag rules can test them: `elevation is at least 1`,
  `field "Obstructed View?" equals yes`. Find finds them: "elevation 2",
  "obstructed view? yes".

**Icons and icon palettes**
- Icons come in **icon palettes**, as colors come in palettes. Built in: **Shapes**
  (the default), **Arrows** (one every 30 degrees, named by the clock, and double
  arrows), **Monochrome** (shapes in white and in black), **Letters & Numbers**,
  **Symbols**, **Terrain Patterns** and **Underground Patterns** (see Pattern icons).
  Your old presets are in an icon palette of yours, **My icons**.
- With the **Icon Tool**, the options row shows the icon palette and its icons: click
  an icon to stamp with it, or drag it onto the map. The **+** makes a new icon in the
  icon editor (on a built-in palette, in an editable copy).
- **Edit > Icon Palettes...** makes, copies, renames, orders and deletes icon palettes
  and their icons. Maps carry copies of the icon palettes they use.
- **Icons carry tags.** Give a palette icon tags (the Icons section's **Link icon to
  tag**, or Tags in the icon editor): every hex with a stamp of that icon gets them,
  and changing the icon's tags changes them everywhere. Hex details marks such tags
  "icon"; right-click one to Block it on that hex.
- **Menus show icon pictures.** The Link icon to tag menu (its first item and every
  icon palette's submenu) and the icon editor's Add icon menu show each icon's picture
  beside its name.
- Each hex holds any number of icons in layers you can reorder. Place them anywhere
  in the hex, at any size and angle, mirrored or not.
- Style each icon: fill and outline color, outline width, opacity, drop shadow, and
  "clip to hex".
- Add icons with the **Icon Tool** (key `3`), by dragging an icon from its
  strip onto the map, or inside the icon editor. Shift+click with the Icon Tool
  removes an icon.
- The **icon editor** (Hex details > Edit icons...) shows the hex large, with its six
  neighbors faded around it (tick "Plain background" to hide them), drag handles to
  move, scale and rotate (hold Shift to snap to 15 degrees) and number boxes for exact
  values. Choose whether an edit changes this hex only, every copy of the icon, or
  copies on hexes with chosen tags.
- **Save to icon palette...** keeps an icon's look; **Save to icon palette (including
  position)...** also keeps where it sits in the hex, so stamping it puts it in the
  same spot every time (it has a small blue dot in the strip).
- Tags can have an icon too (Advanced > **Set...**), which shows on every hex with the tag.
- **Your own picture icons:** in the icon editor (for a hex or an icon palette), choose
  **Image** as the shape and click **Choose...** to use a PNG, JPG, JPEG, BMP, WebP or
  GIF picture (large pictures are shrunk to at most 512 pixels on a side). A transparent
  PNG preserves its see-through background and lets Drop shadow follow its shape; an
  opaque image warns that it shows as a box. Maps and user icon palettes carry their
  icon pictures with them.

**Pattern icons**
- A **pattern icon** holds a swatch's marks (the four peaks of mountain, the trees of
  forest, the waves of water...) and fills its hex, cut to the hex. Like any icon it
  can be moved, sized, turned, mirrored, layered, saved to icon palettes, linked to
  tags and erased.
- Its color is worked out from the color under it: a little darker than the hex's
  paint, or a little lighter for dark swatches (the waters, swamp...). In the icon
  editor its **Color** offers **Worked out (darker)**, **Worked out (lighter)** and
  **Your own color**.
- **Terrain Patterns** (21, in Terrain & Biomes' order) and **Underground Patterns**
  (13) are built-in icon palettes, each icon named after its swatch.
- **Landmark icons** (Stage 13): your 37 landmarks, drawn in one line width, in three
  more built-in icon palettes: **Where People Live** (12: city, village, castle,
  frontier outpost, camp, igloo, inn, trading post, harbor, lighthouse, windmill,
  signpost), **Wonders & Monuments** (13: temple, ziggurat, pyramid, colossal statue,
  beacon, stone circle, volcano, waterfall, geyser, crater, whirlpool, oasis, blank
  signpost) and **Danger & Mystery** (12: evil tower, monster, battlefield, shipwreck,
  ruins, graveyard, dungeon, cave, crystal outcrop, rune stones 1 to 3). They work like
  pattern icons, in their own ink (`#1a1a1a`, Your own color in the icon editor), with
  nothing painted behind them, and each carries its tag, **landmark > its name** (your
  library got the 37 tags once).
- **Patterns come with the tags.** Every terrain and underground swatch's tag has its
  pattern as its icon (solid rock has none), so painting a swatch shows its pattern;
  the tag put on by hand, by a rule or by a route style brings it too. Muted Terrain
  and Muted Underground give the same tags, colored from their own paint. Your
  library's starter tags got their patterns once (a tag you gave another icon keeps it).
- A hex shows, bottom to top: its tags' pattern, its swatch's icons, its
  highest-priority other tag icon (a village's house stays over the trees), then its
  own icons.
- Icons, patterns included, show on hexes 11 pixels or more in size; without Pillow
  patterns are drawn as lines, on hexes 24 pixels or more.

**Hex details**
- Each hex has a name, notes, field values (from its tags, plus fields for that
  hex only), portals and one attachment (a file or a web link).
- Edit in the right panel, or double-click a hex for a pop-up window. Hex details is
  in **sections** (Coordinates, Name with the attachment, Tags, Portals, Fields, Icons)
  that fold and reorder like the left panel's; the order is the same everywhere.
- The **notes** have a side of their own: beside the sections when Hex details is wide
  enough (the pop-up, a pop-out made wide), under them when it is narrow. Drag the
  divider between them; "Notes" folds too.
- Select several hexes to edit them all at once; values that differ show as
  "(mixed)".
- **Fields on other hexes.** **+ Field for this hex** opens **New hex field**: Name and
  Type, then "Apply to other hexes?" with **No** (this hex only), **All** (every painted
  hex, now and later: not blank hexes, Air or Void) or **Some** (every hex with one of
  the tags you tick, or a tag under one, now and later), and **This Level** or **Each
  Level**; the line counts the hexes as you choose ("Apply to 703 other hexes?"). Each
  hex keeps its own value. Hex details lists such a field under a heading of its own
  ("Every painted hex", "Hexes with forest or hills") with **Edit...** to change it; its
  x asks whether to take it off **Every hex** or **Only this hex**. The tag editor lists,
  muted, the fields a map gives to hexes with that tag.
- **Inherited icons.** The Icons list shows, muted, the icons a hex gets from its tags
  and swatch ("mountain (from tag mountain)"). **Delete** takes one off this hex only
  (its tag and swatch stay), and **Bring back** shows it again; the icon editor does the
  same.
- Beside the tag checklist: **New..., Child..., Rename..., Edit..., Move...** and
  **Delete...** act on the chosen tag (also on right-click). A new tag can go on the
  hex at once.
- The **hover window** over the map shows the hex under the cursor: its name, its
  notes (and attachment), then the folds **Coordinates**, **Routes**, **Portals**,
  **Tags & Fields** (the tags, Elevation and Obstructed View?, the other fields and the
  paint) and **Icons**. **Routes** lists the routes of the Level you work on that cross
  the hex, run along its sides or end at one of its corners, each as a short sample of
  its style and its name; **View > Routes in the Hover Window** chooses which
  (**Crossing**, **Bordering**, **Endpoints**). **Portals** lists its portals: click one
  to go through it. Routes and Portals show only when the hex has some. Click a fold's
  row to fold or unfold it; folded, it shows just its title. Folds are remembered, and are the same in the floating and the docked hover
  window. Drag it by its header. Its **dock** button (an arrow into a bar) puts it at
  the top of the left panel as a section; the undock button there floats it again.

**Find**
- Search names, tags, notes and field values, and mark hexes that have chosen tags.
  **Dim others** dims everything else; **Highlight** outlines the matches. Click a
  result to jump to it.
- `Ctrl+F` (or **Edit > Find...**) puts the cursor in its box: in the left panel's Find
  section in Paint, in the Find bar over the map in Annotate and Showcase. The bar stays
  open from mode to mode until you close it, and a search carries over; opening another
  map clears it.

**Files**
- Maps save as a single `.hexmap` file (a zip with `map.json` and an `assets/`
  folder for the photos the map uses). Maps from the original app (`.json`) still open,
  and so does every map from Stages 1 to 6, with all its data.
- A map carries a copy of every tag it uses, so it opens correctly on another computer.
- `*` in the title means unsaved changes; closing, opening or starting a new map asks
  Save / Don't Save / Cancel.
- One undo history for everything: paint, tags, the tag library, priority and hex details.

## Erasing

With the Erase tool (`Q`), the keys you hold when you press decide what goes; the
hover outline's color shows which, and the **legend** in the options row lights up
what goes (**Paint, Icons, Tags, Routes, & everything else**) as you press and let go
of the keys. Erase is the only tool that removes routes.

| Hold | Erases | Outline |
|---|---|---|
| nothing (`Ctrl` alone changes nothing) | paint, with the tags its color brings | red |
| `Shift` (or `Shift+Ctrl`) | the hex's own icons, with the tags they bring | orange |
| `Alt` (or `Shift+Alt`) | **routes**: `Alt`+click deletes the whole route under the pointer; `Alt`+drag deletes only the sections it passes over. Hexes are left alone | none: the route under the pointer lights up |
| `Ctrl+Alt` | paint and icons, with the tags they bring (the name, notes and tags you added by hand stay) | bright red |
| `Ctrl+Shift+Alt` | everything on the hex, the tags you added by hand included, and every whole route that touches it | white |

Tags you added by hand go only with "everything"; tags that come with something go
with it (a color's with its paint, an icon's with the icon, a route's with the route).

**Make inherited icons permanent?** at the end of Erase's options row (ticked to
start, remembered) decides what the icon keys (`Shift`, `Ctrl+Alt`, `Ctrl+Shift+Alt`)
do with the icons a hex gets from its tags, its swatch and its routes' tags, such as
a mountain's peaks: ticked, they stay; unticked, they go too, **on that hex only** (the
tags, the swatch, its color and the routes stay), and the Icons chip's tooltip says
so. An icon taken off stays off, saved with the map, until the hex is painted with a
swatch again or the tag that brings it is put on again; Undo brings it back too.
An `Alt`+drag marks the sections it will take in the erase color; `Esc` cancels it.
Each click, drag or stroke is one undo step. On macOS `Ctrl` is `Cmd` and `Alt` is
`Option`. With Erase, `Alt`+click erases a route instead of diving into a hex. On
many Linux desktops `Alt`+drag moves the window instead; on Windows some keyboard
layouts treat `Ctrl+Alt` as AltGr.

## Exporting

**File > Export Image...** (`Ctrl+E`) opens the Export dialog, then asks where to
save. Its first line says what the image shows (the Level and Scale on screen).
- **Format:** PNG or JPEG (with a quality from 1 to 95). A PNG is see-through where
  Air and Void leave the background bare; a JPEG has the background color there.
- **Area:** the whole map, or the visible area of the window.
- **Levels:** **As shown** mixes in the other Levels and the image layers exactly as
  on screen; **This Level only** draws the working Level alone.
- **Show:** hex borders, coordinate labels, icons (picture icons included), portal markers
  (this Level's), elevation shading, **routes from other Levels** and **portals from
  other Levels** (with Levels "As shown").
- **Image size:** by hex size (4 to 400 pixels) or by image width (64 to 20,000
  pixels). The last line gives the size in pixels; an image is limited to 10 million
  pixels, and Export greys out above that.

Your choices are there next time (elevation shading follows the View menu, and the two
"from other Levels" boxes start as the Layers section's). Exporting
needs Pillow. The old "visible area to EPS" export is gone: the visible area choice
does that job, with photos and the Level stack.

## Shortcuts

Every key below can be changed in **Edit > Shortcuts...**: pick a command, then
**Set...** (press the new key; it replaces the command's first key), **Add...**
(another key for the same command), **Clear** or **Reset**. If the key is already
used, the window says by which command and offers to **Swap** (that command gets
the key you replaced) or **Move** (that command loses it). **Reset all to defaults**
puts everything back. Changes apply at once to menus, tooltips and Help > Controls,
and are kept in `user_data/settings.json`, not in maps.

**Two layouts.** The defaults are the **Orthodox** layout, everything under the left
hand for a mouse in the right: the tools on `1 2 3 4` and `Q W E R`, the view on `F C
V G`, Levels on `Z X`, no second keys. **Southpaw** is its mirror for a mouse in the
left hand: every key at its mirror place on the right of the keyboard (`1` is `0`,
`Q` is `P`, `Z` is `/`, `F1` is `F12`, `Tab` is `\`). Choose it at the top of **Edit >
Shortcuts...**; keys you set yourself stay as you set them. The tables below give
both.

Letters work with Caps Lock on or Shift held (`Shift+W` picks the Route Tool, as `W`
does). A letter typed in a text box is always text; only `Ctrl` combinations and the
F keys reach the shortcuts from there. Every shortcut today works with any tool; a
shortcut that only makes sense for one tool would work only while that tool is picked.

## Moving hexes

The **Move** tool (`Q`) picks hexes up and puts them down somewhere else. Press
a hex and drag: the selection goes along if the hex is in it, else just that hex. A
see-through copy follows the pointer, snapped to the grid, and the options row says
what letting go will do ("Move 9 hexes: 2 will be overwritten").

| Hold when you let go | Does | Copy's color |
|---|---|---|
| nothing | **Move**: the hexes go to the new place; the places they leave are blank | blue |
| `Shift` | **Swap**: the hexes there come back to the places left | amber |
| `Ctrl` (`Cmd` on macOS) | **Duplicate**: copies go to the new place | green |

Everything on a hex moves with it (paint, tags, icons, name, notes, fields, the
attachment, Keep and Block), and portals anywhere that lead to a moved hex follow it.
A drop that would put a hex off the map turns red ("Can't drop here") and does
nothing. `Esc` cancels; letting go over the hexes' own place does nothing. Each move
is one undo step. It works in Paint and Annotate.

## Imported images

Bring in a picture, such as an old map to trace: **File > Import Image...** or **Add
image...** in the Layers section (needs Pillow; the app offers to install it, then goes
on to pick the picture; you can keep working meanwhile).

- It becomes an **image layer** in the Layers list, right under the Level you work on:
  that Level's paint draws over the picture and its empty hexes show it. It has an
  eye and an opacity like a Level, can be dragged (or moved with Move up and Move
  down) above or below Levels, renamed and deleted, but it is never the Level you
  work on. Changing it is Paint only and can be undone.
- It starts fitted over the part of the map on screen. **Click its row** to pick it:
  its frame shows on the map. Drag inside it to move it, a corner to resize it (Shift
  keeps its proportions), the round knob to turn it (Shift: 15 degree steps). Number
  boxes in the Layers section give its exact centre, size (in hexes of the base
  Scale) and rotation, and **Lock** stops it moving by accident. `Esc` goes back to
  the Level.
- **Cropping.** **Crop** (beside Lock while the image is picked), or a double-click on
  its picture, starts **crop mode**: the whole picture shows, the part cut away dimmed,
  with black bars on the corners and sides of the crop frame. Drag a bar to move that
  side or corner, or drag inside the frame to slide it over the picture. `Enter`,
  **Crop** again or a click outside the picture keeps the crop; `Esc` goes back. Only
  the part left is drawn (and kept in memory), the handles go round it, and exports
  show it. **Reset crop** brings the whole picture back, and cropping again shows the
  parts cut away so they can be dragged back in. A locked image can't be cropped. Each
  crop is one undo step; the whole picture stays in the map file.
- It is tied to the land, so it shows on every Scale at the right place and size
  (below the base, only under the hexes on screen). **View > Show Images on Other
  Scales** (also in the View section) turns that off: each image then shows only on
  the Scale it was added on.
- Showcase shows image layers; Export's "As shown" includes them.
- The picture is stored in the map file (shrunk to 4,096 pixels on its longer side if
  bigger). Only bringing a picture in needs Pillow: a map with images opens, shows and
  edits without it.

## Routes

The **Route Tool** (`W`) draws rivers, roads, walls, tunnels and anything else that
runs across the map. Pick a **route palette** in its dropdown and a style in its strip,
then drag:
- **Between hexes** follows the hex edges, corner to corner (a river between two
  kingdoms); **Through hexes** runs from hex centre to hex centre (a road through
  towns). Picking a style picks its own placement; the options row can change it.
- Going back over the last point takes it off. Starting a drag near a route's end
  **extends** it; ending on another route's end **joins** them. `Esc` cancels.
- The route under the pointer **lights up**: a route counts as under the pointer
  within a quarter of a hex of its line (never less than 10 pixels). **Right-click** it
  for its name, **Rename...** and **Change style**. Shift + mouse wheel steps through
  the styles.
- The Route Tool only draws: routes are erased with **Erase** holding `Alt` (see
  Erasing).
- Each route is one undo step. Routes work in Paint and Annotate, on every Level and
  Scale, move with their hexes (the Move tool), turn with the grid, and export.
- **Where routes meet** they are drawn as one: a river becoming a stream is one line
  through the joint, its width and color blending over about half a hex edge; a stream
  ending on the middle of a river bends into it like a real confluence and runs under
  it; at a fork the two that go on most nearly straight are one line and the others
  join it. Round ends show only where a route ends on its own. This is drawing only:
  the routes stay separate (names, styles, erasing, the hover window).

**Route palettes.** Styles come in route palettes, as colors come in palettes. Built
in, read-only:
- **Overworld Routes** (picked to start): River, Stream, Road, Trail, Canal, Sea route
  (through hexes) and Wall.
- **Muted Overworld Routes**: the same styles in softer colors.
- **Underground Routes**: Underground river, Tunnel, Mine track, Crawlway, Rope bridge
  and Collapsed passage (all but the river through hexes).
- **Muted Underground Routes**: the same in softer colors.

The route palette and the swatch palette are picked separately, and the one on show is
remembered. The **+** at the end of the strip opens **New route style** (name, color,
width, Solid, Dashed or Wavy, Gently curved or Straight, Between or Through, an
optional border, and **tags**, with a live preview); on a built-in palette it first
offers an editable copy. A style's tags go on every hex its routes touch (Hex details
marks them "route"; right-click to Block one on a hex). Right-click a style in the strip
to edit, rename or delete it; editing a built-in one makes an editable copy of its
palette. **Edit > Route Palettes...** (also the dropdown's last entry) makes, copies,
renames, orders and deletes palettes and their styles, and says how many routes use
each style. Your route palettes are kept for every map in
`user_data/route_palettes.json` (your Stage 9 route styles moved into one, **My
Routes**), and maps carry copies of the ones their routes use. Route palettes are made
and edited in Paint.

## Portals

The **Portal Tool** (`E`) makes a portal between two hexes with two clicks: click the
first hex (it is outlined, and a line follows the pointer), then the second. Choose
**Two-way** or **One-way** (from the first click to the second) in the options row,
beside the marker new portals get (click it to choose another). The second hex can be
on another Level: press `Z` or `X` between the clicks. `Esc` lets the first hex go.
Portals made this way are the same as Hex details' **Portal...** makes; each is one
undo step, in Paint and Annotate.

## Placeholder names

An unnamed hex is called by a name worked out from its tags, shown muted and
italic so it never looks like a name you typed ("Hex" when nothing applies). Set
the template in **Edit > Placeholder Names...** (Paint only), for all maps or for
this map only:

```
{biome:3} {biome:2} | {biome:2} | {swatch} | Hex
```

- `{category:N}` is the hex's tag at depth N under the top-level tag `category`
  (matched without regard to capitals; the category itself is depth 1). For a hex
  tagged biome > water > deep water, `{biome:2}` is "water" and `{biome:3}` is "deep water".
- `{swatch}` is the name of the swatch the hex is painted with, from any palette
  (Air and Void included). A hex with a custom color, or no paint, gives nothing, so
  the next alternative is used.
- `|` separates alternatives. The first one whose placeholders all have a value is
  used. Plain text can go anywhere.
- Write `\{`, `\}`, `\|`, `\:` and `\\` for those characters as plain text, also
  in a category name: `{north\:south:2}`.
- If a hex has two tags in the category, the one higher in the priority list wins.
- **Title Case** capitalizes each word of the tag names; **As typed** leaves them.
- One category per template for now.
- The window's **Live example** shows the selected hex with its name, and a test
  hex whose tags you tick to try the template.

The default, `{biome:3} | {biome:2} | {swatch} | Hex`, suits the starter tags: an
overworld hex is named by its biome tags, and any other painted hex (a cavern, say) by
its swatch. Your own template got `{swatch}` once, before its last plain-text
alternative. The name box in the hex details shows the placeholder as grey hint text
and stays empty; a name you type always wins, and placeholders are never saved as
names. Search finds them: "deep water" finds unnamed hexes called Deep Water, and
"cavern" finds unnamed hexes named by the Cavern swatch.

## Auto-expand

With **View > Auto-expand Canvas** on (the default; also in the Grid section), a
Swatch Tool or Icon Tool stroke that reaches a hex one or two hexes from the edge
adds three rows or columns on that side. Rectangles stay rectangles and nothing
moves: hexes keep their coordinates and their place on screen. A hexagon, triangle
or parallelogram grows only where you paint and becomes **Free-form** (an explicit
set of hexes; Columns, Rows and Radius don't apply). Undo takes the stroke and the
added rows back together. Fill, Erase and Select never grow the map, and Showcase
never does. The map stops at 100 x 100 (for free-form maps, the box around it)
unless you raise **Expand maximum**; above 100 x 100 the app warns that big maps
get slower.

## Auto-tag rules

**Edit > Auto-tag Rules...** (Paint only) builds rules from menus:

```
Rule: Coast
  WHEN  this hex has  [biome]
  AND   this hex doesn't have  [water]
  AND   any neighbor has  [water]
  THEN  add tag  [coast]
```

- Conditions: this hex has / doesn't have a tag (child tags count); any, all or at
  least N neighbors have / don't have a tag; a field equals, doesn't equal, is less
  than, is more than, contains, or is set; the hex's elevation is, is not, is at
  least, is at most, or is set.
- Combine them with **Match all of / any of / none of / not all of these
  conditions**, and one level of groups inside (AND, OR and NOT).
- The map shows your changes as you make them, but they are only kept when you
  commit them: **Apply** commits and keeps the window open; closing asks "Commit
  these changes?" (No puts everything back). While changes wait, Undo and Redo wait
  too. Rules that depend on each other in a loop are pointed out.
- A rule's tag works like any tag: looks by priority, search, Find, the hover window
  and Showcase card, placeholder names, movement, elevation and fields. It carries an
  **auto** badge; point at it for the rule's name.
- In the hex details, right-click a rule tag to **Keep** it (it stays even if the
  rule stops matching) or **Block** it (the rule never adds it there). Keep and
  Block work in Annotate too. Adding the tag by hand also wins over the rule.
- The rule library (`user_data/rules.json`, for all maps) starts with **Coast** and
  **Open sea**, switched off: select one and press **Add to map**. A map keeps its
  own copies of the rules it uses; **Save rule to library** shares a rule with
  other maps. Rule tags themselves are not saved; they are worked out on open.

**Rules as text.** Tick **Advanced mode?** to write the rule as text (Help > Auto-tag
Rule Syntax has the full syntax):

```
RULE Coast
WHEN this hex has biome
AND any neighbor has water
AND NOT this hex has water
THEN add tag coast
```

- `RULE` names the rule; `WHEN` and the lines after it are the conditions, joined by
  `AND` or by `OR` (not both); `THEN add tag` names the tag. Keywords take any
  capitals.
- Conditions read like the builder's menus: `this hex has forest`, `any neighbor
  doesn't have water`, `at least 3 neighbors have hills`, `field population is more
  than 500`, `field ruler equals "Queen Mab"`, `elevation is at least 1`,
  `elevation is set`. `NOT` in front of a tag test turns "has" into "doesn't have".
- Groups: a header line (`ALL OF:`, `ANY OF:`, `NONE OF:`, `NOT ALL OF:`) with its
  items indented below it, one per line. Groups can hold groups (the builder shows one
  level, so a deeper rule stays in text).
- Names with spaces go in quotes (`"deep water"`); a name two tags share is written
  with its parents (`"biome > water"`). Text values go in quotes, yes / no fields take
  `yes` or `no`. A missing tag shows as `@id`, a choice not made yet as `?`, and `#`
  starts a note.
- The text is checked as you type; errors are listed by line and the map keeps the
  last version that worked. Untick Advanced mode to go back to the builder.

## Movement

In the tag editor's Advanced section, a tag can have a movement **Cost** (swamp 3,
road 0.5) and be **Impassable**. A child tag uses its parent's values unless it sets
its own; only tags with the Advanced switch on count. A hex costs the highest cost
among its tags (rule tags included), or the map's default move cost (1 unless
changed; its box in the Overlays section is hidden until a later update, and each map
keeps its value) when none sets one; any impassable tag makes it
impassable. The **Range** overlay can count **Steps** or go **By movement**: then its
number is movement points, and it shows every hex reachable for that many points from
the selected hex.

## Levels

A map is a stack of **Levels**: sky islands above the **Surface**, caves and
dungeons below it. Every Level has its own hexes on the same grid, so hexes line up
from Level to Level, and the grid grows for all of them.

- The **Layers** section (left panel) lists the Levels, top first, with how many hexes
  each has. Click one to work on it (the bold row). **Add above** and **Add below**
  put a new Level next to it; **Rename**, **Move up / down** and **Delete** (with
  Undo) are there too, and you can drag a row to move it. The Surface can be renamed
  but not deleted. Changing the Levels is Paint only; switching works in every mode.
- `Z` goes down a Level, `X` goes up. The title and status
  bar name the Level. The selection stays, so you can compare the same spot.
- **Eyes and opacity.** Click the eye at the left of a row to show that Level while
  you work on another; its **%** at the right says how strongly it shows (drag the %
  sideways, or click it to type a number). The working Level has its own % too, so
  you can lower it to see the Levels under it. Shown Levels **stack** in Layers
  order: each mixes its colors over the ones below at its %. Other Levels show their
  colors and, faded as much as their colors (a Level seen only through Air at Air's
  fade), their **routes** and **portal markers**, over the working Level's hexes and
  under its own routes; no icons or labels. The boxes under the Level list, **Routes
  from other Levels** and **Portals from other Levels** (also in the View menu; ticked
  to start, remembered), turn them off. They can't be picked or erased from another
  Level. Eyes and % are saved with the map but don't count
  as an unsaved change.
- **Show other Levels** (`G`, the View menu, or the box in Annotate's and Showcase's
  bar) hides the other Levels shown and brings them back on the next press; with none
  shown it shows the Level just below.
- **Portals** join two hexes, on another Level or this one (stairs, a cave mouth, a
  magic gate): the Portal Tool, or Hex details > Portals > **Portal...**, which opens
  the portal dialog. It shows a small map of the chosen Level at the Scale and place on
  screen (drag it, scroll to zoom, click a hex), or with **Advanced view**, one box to
  type the hex in the View section's coordinates. **One-way portal?** makes it go one
  way only.
- Each portal has a **marker**: a small shape in its own color on both hexes (hollow
  at the receiving end of a one-way portal). **Marker...** changes it; **Default
  marker...** sets what new portals get (a new hue each time, to start with). Portals
  from Stage 6 keep their yellow ring until you choose a marker.
- The hover window's Portals fold lists the portals; move the pointer onto one and click to go
  through it (or use **Go** in Hex details). The receiving end of a one-way portal
  reads "Portal from ..." and can't be followed back.
- Undo comes back to the Level a step was made on.
- In Annotate and Showcase a small bar at the bottom of the map has Up, Down and
  Show other Levels.

## Scales

Each Level also comes in **Scales**: the same land with bigger or smaller hexes. A
new map has one Scale, **Base**, which holds the grid. Maps from Stage 6 keep their
World, Region and Local.

- The **Scales** section of the left panel (right after Layers) lists the Scales,
  biggest first, with Rename..., Size..., Add larger, Add smaller, Remove largest and
  Remove smallest, and an **Advanced** fold.
- **Add larger** and **Add smaller** add a Scale at
  either end, with a name and a size: how many hexes of the smaller Scale fit across
  one hex of the larger. Adding a larger Scale moves nothing: your hexes keep their
  places, and keep everything they showed. **Remove largest** and **Remove smallest**
  take an end Scale away (asking first if it has hexes); the base always stays.
- The base and the larger Scales are shown **whole**: click one in the Scales list, or
  press `B` to go up one Scale. A larger Scale grows with the base grid as you paint.
- **Diving:** `Alt`+click a hex (`Option`+click on macOS), with any tool but Erase and
  in any mode, to see it at the next smaller Scale. Only that hex's small hexes show;
  to see the six big hexes around it too, open the Scales section's **Advanced** fold
  and tick **Show the big hexes around**. A breadcrumb strip above the map
  names the Scales on the way; click one, or press `B`, to go back up.
- **Two ways to fit.** **One owner** (as before): each small hex belongs to the one
  big hex its centre falls in. **Shared rows** (odd sizes only): the big hexes are
  turned and share their edge rows, so a small hex on a shared row belongs to two or
  three big hexes. Such a hex, if it has no paint of its own, is drawn split between
  its big hexes' colors, and the status bar, hover window and Hex details say
  "Shared by 2 Kingdom hexes". **Size...** opens "Scale size and fit" to change both.
- **Small hexes show their big hex's paint and tags** until you give them their own.
  The details checklist marks those tags "from World", the hover window "[from
  World]". **Use the big hex's paint and tags** in Hex details (or Clear Paint, for
  paint) lets hexes follow their big hex again. Rules are worked out on each Scale.
- Each Level has its own hexes at every Scale. Switching Level keeps the Scale and
  place; portals, routes and the stack work at every Scale.

## Panels you can move

**Floating panels.** In Annotate and Showcase, the Find bar, the details (Showcase's
card, Annotate's panel) and the Level and Scale bar float over the map like the hover
window: drag one by its header (the bar by the grip at its left). They stay inside
the window and keep their places between sessions.

**The left panel** starts in this order: Find (stashed), View, Overlays on selected
hex (stashed), Layers, Scales, Grid, Icons, Tags, Tag priority (stashed). **View >
Reset Panel Layout** puts back this order, the stashes, the panels' widths and every
floating panel's place. Your own order got Scales after Layers once.

**Reorder the left panel.** Drag a section's header up or down; a blue line shows
where it lands. A click on the header still folds it. The order is remembered.

**Widths.** The side panels keep their width whatever they show, so the window never
changes size by itself; drag the thin divider between a panel and the map to change
it. **Nothing hides**: at any width the divider allows, every piece of information
and every button in both side panels stays reachable. Text wraps, a row of buttons
wraps onto a second line in its order, and a list row cut off at the edge shows its
whole text in its tooltip. The divider stops at the narrowest width where that holds
(200 pixels for the left panel, 180 for Hex details, at 100% display scale).

**Stash.** The hover window, every left-panel section, Hex details and the floating
panels have a **stash** button (a bar with an arrow up to it) in their header.
Stashing hides the panel and leaves a small square button with its symbol; click it
and the panel comes back exactly as it was. In Paint the buttons sit at the top of
the left panel (down its strip when the panel is folded); in Annotate and Showcase,
in a small **Stashed** tray over the map, shown only while something is stashed.
Hiding the hover window (View > Hover Window) stashes it. Unstashing a left-panel
section always puts it back in its place in the panel. What is stashed is
remembered.

**Pop out.** Every left-panel section and Hex details has a **pop-out** button (a box
with an arrow leaving it). A pop-out floats over the map: drag it by its header, size
it by its bottom-right corner. The window button in its header makes it a **separate
window** that can go anywhere, another monitor included (and back). Closing it puts
it back in its panel where it was. Pop-outs belong to Paint: Annotate and Showcase
hide them until you come back. Their kind, place and size are remembered.

## Themes

**View > Theme** picks the app's look. Every panel, toolbar, button, menu (where the
system allows), dialog, the hover window and the map's background behind the hexes
follow it, and so do the interface icons. What you paint (swatch, tag, route and icon
colors) never changes, and neither do exported images.

Twelve built-in dark themes, read-only:
1. **Color No. 216-190-216** (the default): soft lavender.
2. **Claude Classic**: the look of Stages 1 to 9.
3. Pink as Hell (Dark)
4. Balaclavas Are Forever
5. Waterlogged Lab Coat (Dark)
6. The Value of Teamwork
7. Mann Co. Orange
8. Team Spirit
9. The Bitter Taste of Defeat and Lime
10. A Distinctive Lack of Hue (Dark) (high contrast)
11. Peculiarly Drab Tincture (Dark)
12. A Mann's Mint (Dark)

**Light themes (the new screen):** in the new screen, View > Theme has a **Dark**
section with the twelve above and a **Light** section with eleven light themes, from
the Team Fortress 2 paints:
1. A Color Similar to Slate
2. A Deep Commitment to Purple
3. Aged Moustache Grey
4. An Extraordinary Abundance of Tinge
5. Dark Salmon Injustice
6. The Color of a Gentlemann's Business Pants
7. Pink as Hell (Light)
8. Waterlogged Lab Coat (Light)
9. A Distinctive Lack of Hue (Light)
10. Peculiarly Drab Tincture (Light)
11. A Mann's Mint (Light)

In a light theme the map's background is light, and unpainted hexes are a soft light
grey worked out from the theme (dark themes keep today's dark empty hex). The map's own
marks (the white hover outline, the yellow selection, Find's pink) stay the same in
every theme. Your own themes go in the Dark or the Light section by their background.
The screen you know keeps the twelve dark themes: if a light one is picked in the new
screen, it opens in Color No. 216-190-216 and leaves your choice as it is.

Your own themes come after the built-in ones in the menu. In the screen you know,
**View > Theme > Edit Themes...** opens
the theme manager: **Use**, **New...**, **Duplicate**, **Rename...**, **Edit...** and
**Delete**. Editing a built-in theme offers an editable copy first. The **theme
editor** has the name and five main colors (**Background, Panels, Text, Accent,
Borders**), each with **Choose...**; every other color is worked out from them. The
**Advanced** fold lists all sixteen colors, each with Choose... and a **Worked out**
box to go back. A live preview sketches the app in the theme as you change it, and a
line warns (without stopping you) when text would be hard to read. **OK** saves the
theme and uses it. Your themes are kept in `user_data/themes.json`. Switching redraws
the main window at once and keeps the view, the layout, the mode, the selection and
the search; windows of their own take the new look the next time they open.

## Mouse and keyboard

| Action | Control |
|---|---|
| Use the current tool | Left click / left drag |
| Pan | Right or middle drag (or left drag with Select) |
| Zoom | Mouse wheel |
| Step through the current tool's strip (Swatch Tool, Icon Tool, Route Tool) | `Shift` + mouse wheel |
| Fill from a hex (Swatch Tool) | `Shift`+click |
| Draw a route (Route Tool) | Drag; start near a route's end to extend it |
| Rename a route or change its style (Route Tool) | Right-click it |
| Delete a whole route / sections of routes (Erase) | `Alt`+click / `Alt`+drag |
| Make a portal (Portal Tool) | Click one hex, then the other |
| Add or remove a hex from the selection | `Ctrl`+click (`Cmd`+click on macOS) |
| Add every hex a drag passes over to the selection (Select) | `Ctrl`+drag (`Cmd`+drag on macOS) |
| Box-select | `Shift`+drag (`Ctrl`+`Shift`+drag adds to the selection) |
| Open a hex in the details window | Double-click (Select tool) |
| See a hex at the next smaller Scale | `Alt`+click (`Option`+click on macOS) |
| Erase icons / routes / paint and icons / everything | Hold `Shift` / `Alt` / `Ctrl+Alt` / `Ctrl+Shift+Alt` (Erase) |
| Remove an icon with the Icon Tool | `Shift`+click |
| Place an icon freely | Drag an icon from the Icon Tool's strip onto the map |
| Fold or unfold a part of the hover window | Click its row |
| Move / swap / duplicate hexes (Move tool) | Drag; hold nothing / `Shift` / `Ctrl` when letting go |
| Move, resize, turn the picked image layer | Drag inside it / a corner / the round knob (`Shift`: keep proportions, 15 degree steps) |
| Crop the picked image layer | **Crop** or double-click its picture; drag the black bars or inside the frame; `Enter` keeps the crop, `Esc` goes back |
| Pick where the light comes from (View > Elevation Shading...) | Click a side, a corner or the middle of the picker, or drag the sun; with the picker focused, `A` / `D` (Southpaw `K` / `;`) |
| Take an inherited icon off a hex (Erase, the box unticked) | Hold `Shift`, `Ctrl+Alt` or `Ctrl+Shift+Alt` |
| Move the hover window or a floating panel | Drag its header |
| Move a left-panel section | Drag its header |
| Snap rotation to 15 degrees (icon editor) | Hold `Shift` while dragging the knob |
| Leave Showcase | `Esc` (a second press, if hexes are selected) |

The keys, in the **Orthodox** layout and its **Southpaw** mirror:

| Command | Orthodox | Southpaw |
|---|---|---|
| Select, Swatch Tool, Icon Tool, Move | `1` `2` `3` `4` | `0` `9` `8` `7` |
| Erase, Route Tool, Portal Tool | `Q` `W` `E` | `P` `O` `I` |
| Fit grid to window | `F` | `J` |
| Coordinate labels (Paint) | `C` | `,` |
| Hex borders | `V` | `M` |
| Pan left / right / up / down | `Alt+A` / `Alt+D` / `Alt+W` / `Alt+S` | `Alt+K` / `Alt+;` / `Alt+O` / `Alt+L` |
| Level down / up | `Z` / `X` | `/` / `.` |
| Show other Levels | `G` | `H` |
| Back up one Scale | `B` | `N` |
| Paint / Annotate / Showcase | `F1` / `F2` / `F3` | `F12` / `F11` / `F10` |
| Next mode / previous mode (outside text boxes) | `Tab` / `Shift+Tab` | `\` / `Shift+\` |
| Find (the Find bar over the map in Annotate and Showcase) | `Ctrl+F` | `Ctrl+F` |
| Save / Save as | `Ctrl+S` / `Ctrl+Shift+S` | the same |
| Export image | `Ctrl+E` | the same |
| Undo / Redo | `Ctrl+Z` / `Ctrl+Y` | the same |
| Clear the selection (or put down a picked image, or let a portal's first hex go) | `Esc` | `Esc` |
| Hold to freeze hover (the new screen) | `Space` | `Space` |

`R` (Southpaw `U`) is free. Zoom in and out, New map, Open map, the Hover window,
Auto-expand, the next smaller Scale, the Edit menu's windows, Routes and Portals from
Other Levels and the three Routes in the Hover Window switches have no key to start
with; **Edit > Shortcuts...**
can give them one. It changes any key, and Help > Controls always lists the current
keys. On macOS use `Cmd` instead of `Ctrl` and `Option`
instead of `Alt` (Option+letter types special characters on some layouts; give
panning other keys if so). On many Mac keyboards the F keys need the `fn` key held
down. Coordinate labels only work in Paint. In Showcase the tool keys (all but Select) and the
undo and file shortcuts do nothing. Every key above works whatever tool is picked.

## Where things are kept

- `user_data/tag_library.json`: your global tag library (created on first run).
- `user_data/icon_palettes.json`: your icon palettes (the built-in ones are part of the
  app). Stage 8 made your old presets (`user_data/icon_library.json`, left as it was)
  into the icon palette "My icons".
- `user_data/palettes.json` and `user_data/photos/`: your palettes and their photos.
  Maps carry copies of the palettes and photos they use.
- `user_data/rules.json`: the auto-tag rule library (maps carry copies of the rules they use).
- `user_data/route_palettes.json`: your route palettes (the built-in ones are part of
  the app; maps carry copies of the ones their routes use). Stage 10 made your Stage 9
  route styles (`user_data/path_styles.json`, left as it was for older versions) into the
  route palette "My Routes".
- `user_data/themes.json`: your own themes (the twelve built-in ones are part of the
  app; maps don't carry themes).
- `user_data/settings.json`: window size, panel states, the mode you last worked in,
  your shortcuts, the default placeholder template, Auto-expand, and where your panels
  are: the hover window, Annotate's toolbar, the floating panels, the left panel's
  order, what is stashed and what is popped out, the panels' widths, whether the hover
  window is docked, questions not to ask again and "Show images on other Scales".
  Also the Export dialog's choices, the default portal marker, the key layout
  (Orthodox or Southpaw), each mode's hex borders, the route palette, route style and
  portal direction last used, which descriptions are folded, the hover window's folds
  and the theme. From Stage 11 also Elevation Shading and its window's choices, the
  two "from other Levels" boxes, which routes the hover window lists and Erase's "Make
  inherited icons permanent?". From Stage 12 also the new screen's own: its window's
  size and whether it was maximized, and whether its left panel is folded (keys
  `screen_window_size`, `screen_window_zoomed`, `screen_left_collapsed`), and from
  Stage 13 the preview cards' folds (`screen_card_folds`); everything else the two
  screens share.
- The new screen's window keeps a browser profile of its own, outside this folder (on
  Windows `%LOCALAPPDATA%\Hexplore\Screen`, on macOS `~/Library/Application
  Support/Hexplore/Screen`, on Linux `~/.cache/hexplore/screen`), so it never touches
  your own browsing.

A map file keeps the Surface's top-Scale hexes where earlier versions look for them,
and everything else in keys they don't know, so an older build still opens a Stage 13
map, which keeps Stage 11's file format. It shows what it understands and keeps the
rest when it saves, image layers, routes, crops, fields on other hexes, pattern icons
and icons taken off hexes included; Stage 10 draws a cropped image whole and draws
nothing for a pattern icon; Stage 9 draws its routes with the copies of their styles
the map carries. Stage 12 and earlier show nothing where a landmark is (it is written
as an empty text icon with its key) and keep it when they save.

Both stay inside this folder (the new screen's browser profile aside), so you can move
or copy the whole folder.

## Playing together: Player View Window, Tokens, Hold and Online Play

- **Player View Window:** `View > Player View Window` opens a second window filtered by
  the players' sight (`visibility.Sight` and `VisibleDoc`): no menus, no DM toolbar, and
  hidden Levels, Scales, items, routes, portals and tokens are held back. Unlock it
  to follow the DM's active sheet, center and zoom (or snap to a second monitor when one is
  present); tick **View > Lock Player View** so players keep looking where they are while
  the DM works elsewhere.
- **Players' View settings:** `Edit > Players' View...` controls which Levels and Scales
  are open to players, what kinds are hidden everywhere (`Icons`, `Routes`, `Portals`,
  `Image layers`), which folds appear on the players' Hover window (`Terrain`, `Routes`,
  `Portals`, `Tags`, `Fields`), and the **Players** list of names who may join or own tokens.
  Individual icons, portals and routes can also be marked **Hidden from players** (shown to
  the DM faded at 35% opacity).
- **Tokens and the player layer:** The **Token Tool** (`R`, Southpaw `U`, available in
  Paint and Annotate) places and edits tokens on hexes (`player_layer` in `map.json`,
  alongside saved shared chat). Drag a token to move it; double-click or right-click to
  rename, change look, pick owners or `Everyone`, hide from players or delete. `File >
  Clear Player Layer...` clears the player layer cleanly; **Export Image...** leaves
  `Tokens` off by default.
- **Hold and Release:** The **Hold** switch at the right of the toolbar keeps DM map
  edits back from players until **Release** is clicked (or Hold is switched off), and with
  them any token you place, show or change; tokens moving still show at once. Undoing
  a held edit before Release never sends it to players. DM `Undo` skips player token moves
  so players stay where they moved; if the DM tries to undo a DM edit touching a token a
  player moved since, it leaves the token there and says so in the status bar.

### The Online Play module

Online Play is kept as an optional downloadable add-on (`dist/hexplore-online.zip`, never
loaded unless installed) so Hexplore's core stays offline and standalone until you choose it.

1. **Installing it:** Choose `Help > Install Online Play...` (and `Help > Remove Online
   Play...` to remove it). Hexplore downloads and verifies its SHA-256 checksum against
   `hexmap/addons.py` before unpacking into `addons/hexplore_online/`. (To test offline with
   a local zip file, set `HEXPLORE_ONLINE_FROM=/path/to/hexplore-online.zip`.)
2. **Hosting:** Open `File > Host Game...`. A never-saved map asks for a filename before
   hosting begins, and while hosting is active Hexplore autosaves changes a few seconds
   after edits stop (never while not hosting). Opening the window shares nothing: hosting
   begins with the first switch you turn on. **Same house** shares the map on your local
   network; **Internet** downloads Cloudflare's free `cloudflared` tunnel program (after
   an OK/Cancel confirmation and SHA-256 verification) to give you a public HTTPS link.
3. **Joining and playing:** Players open your link, pick their name from the Players
   list and wait until you click **Allow** (**Deny** refuses, **Remove** disconnects a
   player at any time). Each remote player explores open Levels and Scales on their own,
   drags owned tokens (`Everyone` or assigned to them), submits character tokens via **Add
   your character...** (icon palettes or PNG/JPEG upload resized to 256 px, waiting for DM
   **Approve** onto a hex or **Deny**), chats or whispers (**DM** whispers are saved with the
   map; whispers between players are never saved, and never shown to the DM), pings hexes with
   `Shift`+click or right-click, and follows **Look here** when the DM summons everyone.

## Project layout

```
main.py               entry point (opens the screen)
Click here to start.exe  the Windows start-up program (built from launcher/)
launcher/             its source (C, resources, build.md, a Wine test)
AGENTS.md             for AIs working on Hexplore from outside the user's project
requirements.txt      Pillow (optional)
hexmap/
  hexmath.py          hex math, including the shared-rows fit (no tkinter)
  paths.py            routes: corners, joining, cutting, route styles (no tkinter)
  route_joints.py     where routes meet: chains, blends, confluences, forks (no tkinter)
  route_palettes.py   route palettes, built in and yours (no tkinter)
  path_draw.py        a route's line: curves, waves, dashes (no tkinter)
  themes.py           themes: the roles, the built-ins, working colors out (no tkinter)
  model.py            tags, fields, hexes, the document, selection (no tkinter)
  sheets.py           Levels, Scales and the sheet on screen (no tkinter)
  history.py          undo/redo stack
  modes.py            Paint, Annotate, Showcase and what each allows (no tkinter)
  storage.py          .hexmap save/load, v1 import, tag library file
  library_update.py   the one-time update of an existing tag library (no tkinter)
  settings.py         paths and the settings file
  deps.py             Pillow detection and background install
  colors.py           map colors and mixing them (no tkinter)
  shadows.py          drop shadows: heights, which sides, the bands (no tkinter)
  patterns.py         pattern icons: reading pattern_data/, colors, placing (no tkinter)
  pattern_data/       the patterns' marks (overworld.json, underground.json)
  icons.py            icon shapes, transforms and clipping (no tkinter)
  palettes.py         built-in and custom palettes (no tkinter)
  icon_palettes.py    built-in icon palettes (no tkinter)
  images.py           image layers: where they lie, storing pictures (no tkinter)
  panel_layout.py     the left panel's default order and stashes (no tkinter)
  photos.py           photo fills, Air and Void (no tkinter)
  shortcuts.py        commands, default keys and your changes (no tkinter)
  naming.py           placeholder templates, {swatch} included (no tkinter)
  rules.py            auto-tag rules and their evaluation (no tkinter)
  rule_text.py        rules as text: reading, writing and the syntax help (no tkinter)
  movement.py         movement costs and range by movement (no tkinter)
  door.py             the engine's door: requests one at a time, what each screen is sent
  server.py           the engine's local server: the screen's files, pictures, WebSockets
  websocket.py        WebSockets, standard library only
  looks.py            what a screen draws, worked out by the engine
  visibility.py       what a person may see, decided in one place
  describe.py         the hover window's and the status bar's words, for the new screen
  session.py          user_data for the engine, loaded and saved as the old screen does
  newscreen.py        starting the new screen (main.py)
  app_window.py       opening it in an app window (Edge, Chrome or Chromium)
  native.py           the system's own windows for it (Open, Save, the closing question)
  door_tools.py       the tools' requests (Stage 13): Icon Tool, Move, Routes, Erase,
                      Portals, the preview cards
  door_layers.py      the Layers and Scales sections' requests (Stage 14)
  door_tags.py        the Tags and Tag priority sections and the tag windows (Stage 14)
  door_icons.py       the Icons section and Link icon to tag (Stage 14)
  door_details.py     Hex details (Stage 14)
  door_modes.py       the modes, Showcase's card and the layout's defaults (Stage 14)
  door_find.py, door_images.py  Find and image layers' requests (Stage 14b)
  door_pillow.py      the offer to install Pillow, for every window that needs it
  door_help.py        Help > Controls, Syntax, Install Pillow..., About Hexplore
  door_shortcuts.py   Edit > Shortcuts... requests
  door_shading.py     View > Elevation Shading... requests and preview
  door_themes.py      View > Theme > Edit Themes... requests and live theme editor
  door_naming.py      Edit > Placeholder Names... requests and preview
  door_rules.py       Edit > Auto-tag Rules... builder, Rule Library and Advanced text
  door_editor.py      the icon editor (hexes, swatches, palette icons, picture icons)
  door_palettes.py    Edit > Palettes... requests, import and export
  door_icon_palettes.py   Edit > Icon Palettes... requests and link-to-tag prompts
  door_route_palettes.py  Edit > Route Palettes... and route style requests
  door_export.py      File > Export Image... scene builder and single-use /export write
  door_playerview.py  Edit > Players' View... requests (Stage 16)
  door_tokens.py      Tokens & File > Clear Player Layer... requests (Stage 16)
  player_layer.py     tokens and chat saved on player_layer (no tkinter)
  visibility.py       Person, Sight, VisibleDoc and allowed_pictures (no tkinter)
  addons.py           optional Online Play installer, SHA-256 verify, AddonAPI
  marks.py            what the engine, export and the new screen share for marks:
                      portal markers, coordinate labels, pattern colors (no tkinter)
  tool_words.py       the tools' words, for both screens (no tkinter)
  route_hits.py       the Route Tool's geometry: snapping, the route under the pointer
  landmark_data/      the landmark icons, as drawn (three files)
  screen/             the new screen: index.html, screen.css and its modules (map.js,
                      icons.js, routes.js, images.js, frame.js, menus.js, panels.js,
                      floating.js, hover.js, select.js, swatches.js, keys.js, theme.js,
                      icontool.js, movetool.js, routetool.js, erasetool.js,
                      portaltool.js, markerwindow.js, previewcard.js, freeze.js,
                      layers.js, viewgrid.js, tags.js, iconsection.js, details.js,
                      modes.js, annotate.js, popout.js, find.js, imagehandles.js,
                      pillow.js, windows.js, help.js, shortcuts.js, shading.js,
                      themes.js, naming.js, rules.js, iconeditor.js, palettes.js,
                      iconpalettes.js, routepalettes.js, pictures.js, export.js,
                      tokens.js, tokentool.js, playerview.js, player.html, player.js,
                      playerhover.js...)
  export_area.py      what an exported image covers and its size (no tkinter)
online/               source of the optional Online Play add-on (hexplore_online/)
dist/                 built hexplore-online.zip downloadable archive
assets/               palettes to import, and ui-icons/: the icon set (SVG sources,
                      PNGs at six scales, the app icon; see its README.md)
dev-tools/            screenshots (shot12.py to shot15.py), build_online.py,
                      timing scripts (perf12.py) and build_ui_icons.py
user_data/            global tag library and settings
tests/                unit tests (one file per stage) and the screen's tests
                      (test_screen_*.py; chrome.py is their bench, headless Chrome);
                      legacy-inventory/ has the old screen's words and pictures for the
                      word tests
ai-docs/              the AIs' working docs: hand-offs, briefs, notes, screenshots
```
