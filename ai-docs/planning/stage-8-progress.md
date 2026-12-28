# Stage 8 progress

**Stage 8 complete.** All 17 steps are done and handed back: the user got
`hexmap-stage8.zip`; the project has `claude/stage-8-handoff.md`, the updated
`claude/decisions-to-review.md` and the Stage 8 folder as edits to Stage 7 in
`claude/hexmap-stage8/` (9 parts and `how-to-unpack.md`, checked by unpacking onto the
user's Stage 7 folder and onto a clean Stage 7 copy). The step patches named below were
deleted after that, as the standing rules ask.

Base: Stage 7 (tests: 347 passed with Pillow; 346 run, 12 skipped without; Python 3.9 and 3.12)

How to get the code now: the Stage 8 folder from `hexmap-stage8.zip`, or one rebuilt from
`claude/hexmap-stage8/how-to-unpack.md` (Stage 7 folder plus the 9 parts). While Stage 8
was built: the user's `C:\Users\jpaul\Downloads\hexmap-stage7` was copied (read access to
that one folder, staged in three batches of 50 files with device_stage_files;
device_bash can't hand back a tar), committed, and each step's patch applied on top.
`user_data/*.json` stays out of git (the app writes them; the user's own copies are
useful to test the one-time panel reset).

## Done
- 8.01 Left panel defaults. Patch: step-8.01.patch. Tests: 353 passed (352 + 12 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S8-1 The order and stashes live in `hexmap/panel_layout.py`; the one-time
  update is recorded as "stage8-left-panel" in a new setting `layout_updates` (as
  `library_updates`), and a new setup gets the defaults the same way. It replaces only
  the sections' order and stashes: other stashed panels (the card, the hover window,
  Hex details...), folds, pop-outs and floating places stay as the user had them. S8-2
  View > Reset Panel Layout (Paint only, greyed elsewhere like the other panel items)
  puts back the order and stashes, opens every section, puts pop-outs (Hex details too)
  back in their panels, and every floating panel (Find bar, card, Annotate's details,
  Level bar, stash tray, the hover window and Annotate's toolbar) at its default
  place; the stash buttons come back in the default order. Not undoable (a view
  change). S8-3 "Gaps between hexes" sits in the View section under Labels.
  Changes: S7-118 (the default order), S7-125 (three sections start stashed).
  Tests changed: `tests/helpers.py` gets `stage7_panels(app)` (Stage 7's order, nothing
  stashed), used by test_gui_stage4, 5 and 7's setUpClass; test_gui_smoke unstashes Find.

- 8.02 The window keeps its size. Patch: step-8.02.patch. Tests: 354 passed (353 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-4 Both side panels have a fixed width (their content no longer passes its
  size up), so folding, stashing or what Hex details shows never moves the map or the
  window; their content scrolls when taller. Defaults 345 (left) and 305 (Hex details)
  design pixels, about Stage 7's natural widths; settings `left_width` and
  `right_width` (design pixels, so they follow the display scale). S8-5 Each has a
  6-pixel divider between it and the map (a thin line that lights up under the
  pointer); dragging it sets the width, from 200 pixels up to what leaves the map 240.
  A folded panel, Annotate and Showcase hide the dividers. Reset Panel Layout puts the
  widths back too.

- 8.03 The hover window docks. Patch: step-8.03.patch. Tests: 356 passed (355 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-6 The dock button (an arrow into a bar) sits left of the floating
  window's stash button; docked, the section "Hover" has an undock button (an arrow
  out of the bar) left of its pop-out and stash buttons. Docking opens the left panel
  if it was folded. S8-7 Docked and floating share one stash key ("hover"), so View >
  Hover Window and the stash buttons work the same either way, and a stashed hover
  window stays stashed when docked or undocked. S8-8 Docking is Paint's, like the left
  panel: in Annotate and Showcase a docked hover window floats over the map at its
  floating place as before (the dock button hides there). S8-9 The section is in the
  section order only while docked (`app.sections["Hover"]`); undocking takes it out,
  and docking always puts it at the very top, as the brief says. Reset Panel Layout
  floats it. Setting `hover_docked`. The docked view (`hover.HoverPanel`) shows the
  same lines as the card, wrapped to the panel, links clickable.
  Changes: S1-24 and S7-122 (the hover window can also live in the left panel).

- 8.04 Centered dialogs, Clear Paint asks. Patch: step-8.04.patch. Tests: 360 passed
  (359 + 12 skipped without Pillow; 3.9 and 3.12).
  Choices: S8-10 One helper, `hexmap/ui/place.py` (`center_window`): on Windows the work
  area of the main window's monitor (Windows API); elsewhere Tk's screen when it has
  one monitor's shape, else the main window (Tk can't see monitors there). Every
  `Dialog` (tag, palette, swatch, Scale, Level, link, Export, marker, field...), the
  Pillow installer, the icon and swatch editor, the palette editor, the rules window,
  Shortcuts (and its key and conflict boxes), Help windows, Placeholder Names and the
  details pop-up use it; a window bigger than the screen is made to fit. Message boxes,
  file and color choosers are the system's own and stay where it puts them (Windows
  centers message boxes on their parent). S8-11 Separate pop-out windows open where
  they were; the first time, or when no screen shows that place, centered (it was near
  the main window's top left). S8-12 The question is a `ConfirmDialog` ("Clear Paint",
  the text from the brief, Cancel and Clear, Clear the default button). "Don't ask
  again" counts only when the user goes ahead; it is kept in the setting `dont_ask`
  (question ids), which any later question can use through `app.confirm(qid, ...)`;
  Help > Show Warnings Again empties it. The Edit menu's Clear Paint asks too. Where a
  mode refuses Clear Paint (Annotate, Showcase), it says so without asking.
  Changes: S7-129 (a separate pop-out starts centered).

- 8.05 Hex details sections. Patch: step-8.05.patch. Tests: 361 passed (360 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-13 The sections use the left panel's `Section` header (arrow and title,
  fold on click, drag by the header with `DragReorder`). Order and folds are one
  setting, `details_sections` ({"order", "folded"}); every Hex details on screen
  (Paint's panel, Annotate's panel, a pop-out, the double-click pop-up) is in
  `app.details_forms` and lays itself out again when any of them changes. S8-14 The
  attachment sits in Name, under the name box (its own small label, box, Browse / Open
  / Clear). "Open in window" stays in Coordinates under the readout. Icons gets a
  "Top first" hint line. S8-15 With nothing selected only Coordinates shows (its
  "Nothing selected." line) with the hint under it. S8-16 The Fields hint (E3423444,
  word for word) shows over the Fields header and its "No fields yet..." text,
  wrapped at 380 pixels (`Tooltip(..., wrap=)`). Until 8.06 the notes sit under the
  sections in every Hex details (the pop-up's second column went with the sections).

- 8.06 Notes on their own side. Patch: step-8.06.patch. Tests: 362 passed (361 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-17 Hex details scrolls inside itself now: the sections' side is its own
  scrolling frame and the notes box scrolls itself; the containers (Paint's right
  panel, Annotate's panel, the pop-up) are stretched and just give it their height.
  S8-18 It splits when at least 560 design pixels wide (two columns of about 270, the
  docked panel's content width); narrower, the notes go below the sections, six lines
  tall, at the bottom of the form (each part still scrolls on its own). So Paint's
  docked panel (305) and Annotate's (370) are one column, the pop-up (at least 640)
  is always split, and a popped-out Hex details now starts 600 wide so it opens split
  (it was as wide as the panel); sized narrower it goes to one column. S8-19 The
  divider (the 8.02 kind) sets the sections' share, from the middle, each side kept at
  least 200 pixels; one setting `details_split` (a fraction) for every Hex details.
  S8-20 "Notes" folds like a section, in both layouts (its fold is in
  `details_sections`); split and folded, its side shows just the header. With no hex
  to edit there are no notes. The pop-up's notes no longer start 24 lines tall: they
  fill their side.
  Changes: S7-47 (the pop-up and the panels scroll inside Hex details, by side).
  Tests changed: test_gui_stage7 7.11 (the sections' side is what scrolls).

- 8.07 Toolbar order and names, Fill into the Paintbrush. Patch: step-8.07.patch.
  Tests: 365 passed (364 + 12 skipped without Pillow; 3.9 and 3.12).
  Choices: S8-21 Shift+drag with the Paintbrush fills only from the hex pressed (one
  "Fill" undo step); the rest of the drag does nothing, so a fill never spreads by
  accident. A plain click or drag still paints. S8-22 A key the user gave the Fill
  command is dropped for good (`shortcuts.REMOVED`), not kept as an unknown command;
  every other change of theirs stays. R is free. S8-23 Names everywhere: "Paintbrush"
  and "Icon Stamp" (buttons, tooltips, Shortcuts and Help, hints, the Icons panel's
  "Icon Stamp (S or 3):" line, which now follows the key instead of a fixed "(6)", the
  "No icons" note). Internal ids stay "paint" and "stamp", so saved keys still match.
  Changes: S1-10 (Fill is Shift+click with the Paintbrush), S5-1 (tool number keys),
  S7-44 (Shift+wheel is the Paintbrush's only).
  Tests changed: test_shortcuts (defaults; the move test uses the Icon Stamp),
  test_gui_smoke (Tag brush is 4), test_gui_stage4 (fills with Shift+click),
  test_gui_stage5 (no R; the Paintbrush tooltip and Help line), test_gui_stage7 7.10
  (no Fill tool for Shift+wheel).

- 8.08 Palettes and the + hexagon. Patch: step-8.08.patch. Tests: 369 passed (368 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-24 Built-in order: Terrain & Biomes (default, `pal_terrain`), Muted
  Terrain, Basic (`pal_default`, the old Default), Political. Maps that chose Default
  keep it (as Basic); a map with no palette, or a missing one, gets Terrain & Biomes.
  S8-25 The Paintbrush now starts on the default palette's first swatch (deep water,
  linked), not the old Default's light blue. The toolbar's palette box is 17
  characters wide so "Terrain & Biomes" fits. S8-26 The + hexagon is a button at the
  strip's right end, outside the part that scrolls, so it stays in view; tooltip "Add a
  swatch to this palette". S8-27 On a built-in palette it asks (yes/no): "“Terrain &
  Biomes” is built in, so it can't change. Make an editable copy, “Terrain & Biomes
  (copy)”, and add the new swatch there?"; Yes makes the copy (its own "New palette"
  step, kept even if the swatch is then cancelled) and switches to it. S8-28 The new
  swatch is made in the swatch editor before it exists (`DraftSwatchSession`): color
  (Choose...) or photo (a new Photo... button, needs Pillow), name, tags (picked from
  every tag, without the 7.04 "Also add..." question, since nothing is painted with it
  yet) and icon layers; it starts as the color being painted with (grey for Air or
  Void). The editor shows OK and Cancel; OK adds it at the end, as one "New swatch"
  step (`add_swatch` takes tags and icons now), picks it for painting and scrolls the
  strip to it. S8-29 Annotate's strip shows the + too; there it says palettes are
  edited in Paint (S4-17).
  Changes: S3-1 (palette names and order; the default), S7-20 (the Terrain palette's
  name), S7-34 (a swatch can also be made in the swatch editor).
  Tests changed: test_palettes_photos (names and order), test_gui_stage3 (the first
  palette is Terrain & Biomes), test_gui_stage7 7.04 (the palette's name in the hover
  window).

- 8.09 Icon palettes. Patch: step-8.09.part-1 to part-4.patch (154 KB, split). Tests:
  374 passed (373 + 12 skipped without Pillow; 3.9 and 3.12).
  Choices: S8-30 Icon palettes live in `hexmap/icon_palettes.py`. A stamped icon links
  to its palette icon by id (`Icon.link`, the link "All copies" already used); palette
  icon ids are unique across palettes (a copy's icons get new ids). S8-31 Built-ins,
  in order: Shapes (the default; 11 shapes), Arrows (an arrow every 30 degrees, named
  by the clock, "Arrow to 12 o'clock"..., then 6 double arrows), Monochrome (10 shapes
  in white and in black), Letters & Numbers (A to Z, 0 to 9), Symbols (? ! $ # & @ * %
  = ~, ASCII so every font has them). The Stage 2 starter presets keep their ids in
  them (p_arrow is 3 o'clock, p_text is A, p_number is 1), so old stamps stay linked.
  The Icon Stamp still starts on the star. S8-32 The user's presets become one icon
  palette, "My icons", in `user_data/icon_palettes.json`, made once when that file
  doesn't exist yet, with the same ids; `icon_library.json` is left as it was for
  older builds. The icon editor's "Save as preset..." became "Save to icon palette..."
  (and "... (including position)..."): it goes to the Icon Stamp's palette when that
  is yours, else to "My icons" (made if missing), and links the icon to it. S8-33 Icon
  palettes get their own manager, Edit > Icon Palettes... (also "Edit icon
  palettes..." at the end of the dropdown): Use, New, Duplicate, Rename, Delete, Up,
  Down (your palettes among yours) and Keep in my icon palettes; the icons as a grid
  of thumbnails with New icon..., Edit... (View... when built in), Remove, Earlier and
  Later. All undoable, Paint only (edit kind "icon palettes" replaces "presets"). No
  import or export file for icon palettes. S8-34 Maps carry copies of the custom icon
  palettes used with them (picked while the map is open, or holding an icon stamped on
  any Level or Scale) as "icon_palettes", and the one on show as
  "active_icon_palette"; both are written only when used. Your own copy wins over the
  map's; a missing one falls back to Shapes. S8-35 Paint's toolbar has two rows: the
  modes, tools, Undo, Redo and Clear paint on top, and the current tool's options
  (palette dropdown, strip, +...) under them across the whole width. A strip asks for
  its items' width, so the + follows the last item and stays at the right only when
  the strip scrolls; Annotate's strips are at most 320 pixels. The toolbar shows the
  stamp's icon at the right, as it shows the current swatch. S8-36 The icon strip:
  click picks (and picks the Icon Stamp), drag drops onto the map, right-click on an
  icon of your own palette: Edit icon..., Rename..., Remove from palette. A dot marks
  an icon that keeps its position; the status bar names icons (Annotate: tooltips).
  The Icons section keeps "Icon Stamp (S or 3): Star", "Stamp at the hex center" and
  a hint. S8-37 Palette icons open in the icon editor's single-icon mode with Name and
  "Keep its position" under the picture; edits are undo steps and don't change icons
  already stamped (they carry their look, S2-14); one that doesn't keep its position
  stays at the center. The + starts from the stamp's icon; on a built-in palette it
  asks "“Arrows” is built in, so it can't change. Make an editable copy, “Arrows
  (copy)”, and add the new icon there?" ("New icon palette" step, then "New palette
  icon"). S8-38 Annotate's Icon Stamp options: the icon palette dropdown, the strip
  (its + says icon palettes are Paint's) and "At the hex center".
  Changes: S2-6 and S7-38 (Save to icon palette), S2-12, S2-13 and S7-36 (the strip
  instead of the Icons panel's thumbnails), S2-14 (presets are icon palettes; maps
  carry the ones they use), S4-17 (icon palettes are Paint's), S7-37 (the dot is in
  the strip; Annotate's icon menu is a strip).
  Tests changed: helpers.doc_state (icon palettes), test_icons (built-in icons, icons
  saved to a palette, the icon palette file), test_modes (icon palette edits),
  test_stage7 7.08 (saved to an icon palette), test_gui_stage2 (the strip, My icons),
  test_gui_stage4 (Annotate's icon strip, Save to icon palette refused, Icon Palettes...
  greyed), test_gui_stage7 7.04 and 7.08, test_gui_stage8 8.04 (Clear paint is in the
  top row); `doc.preset(...)` is `doc.palette_icon(...)` everywhere.

- 8.10 Icons carry tags. Patch: step-8.10.patch. Tests: 381 passed (380 + 12 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S8-39 A palette icon keeps its tags under the key "tags" (with its other
  keys, as "keep_position"); placed icons never carry it. A hex has the tags of the
  palette icons its own icons link to (`doc.icon_tags`), after its color tags and
  before kept and rule tags; a missing palette icon (or one unlinked from its copies)
  gives none, and the hex keeps the icon. Changing an icon's tags works everything out
  again, as a swatch's tags do. Stamping an icon brings its tags into the map. S8-40
  Small hexes don't take their big hex's icon tags: icons aren't inherited (S6-22), and
  an icon marks one spot, not every small hex inside. S8-41 "Hexes that already have
  this icon" are those, on every Level and Scale, with an icon of the same look (shape,
  text, colors, size, rotation, reflection, opacity, shadow, clip; not place or name)
  that isn't linked to it; Yes relinks them, in the same undo step ("Icon tags"). The
  question names every tag just added: "Also add “capital” to the 1 hex that already
  have this icon?" S8-42 "Link icon to tag" is a menu button in the Icons section: the
  Icon Stamp's icon first, then a submenu per icon palette ("(has tags)" marks icons
  that carry some); an icon opens a dialog to tick its tags. A built-in icon can't
  change: OK copies its palette ("Shapes (copy)", reused if it exists, matched by look)
  and gives the copy's icon the tags; if the Icon Stamp held the built-in icon it moves
  to the copy's (without picking the Icon Stamp). Paint only. S8-43 The icon editor's
  single-icon mode (Edit icon..., the manager's Edit..., the +) has a Tags area (Add...,
  Remove), the strip and the manager name an icon's tags ("tags: capital, city").
  Hex details marks them "icon" (tooltip "From the icon “Town (Places)”"); right-click
  offers "Block on this hex (its icon doesn't add it here)" and "Let its icon add it
  again"; the hover window and the Showcase card say "[icon: Town (Places)]".
  Changes: S2-6 (unlinking an icon from its copies also ends its tags).

- 8.11 The Tag brush's strip. Patch: step-8.11.patch. Tests: 382 passed (381 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-44 The strip (`hexmap/ui/tag_strip.py`, on the shared `Strip`) shows the
  pinned tags, then the brush tag if it is neither pinned nor recent (so the strip
  always shows it), then up to 8 recently brushed tags. "Used" means a Tag brush stroke
  began with it (add or remove); choosing a tag doesn't count. Pins and the recent
  list are settings (`brush_pins`, `brush_recent`, tag ids, newest first, 16 kept);
  tags the map doesn't have are skipped but stay in the settings. S8-45 A chip is a
  rectangle in the tag's look color (its own or its nearest ancestor's, as the Tags
  tree shows; only tags with Advanced on have one), dark or light text as reads
  better; a plain chip otherwise; the brush tag's chip is outlined; pinned chips have
  a small blue corner. S8-46 The + opens a menu: "New tag..." (Paint only, greyed in
  Annotate), then the tag tree as nested menus (a tag with children is a submenu whose
  first entry is the tag itself); the tag chosen is pinned and becomes the brush tag.
  Right-click a chip: "Unpin “city”", or "Pin “city”" on a recent one. Pinning is a
  setting, not an undo step, so Annotate can pin too. S8-47 The Tag brush's options row
  (Paint and Annotate) holds the strip and the "Add tag" / "Remove tag" choice. Clicking
  a chip selects the tag in the Tags tree and picks the Tag brush.
  Tests changed: test_gui_stage4 (Annotate's strip picks the tag), test_gui_stage7 7.10
  (Annotate's strip follows Shift+S).

- 8.12 Erase's legend. Patch: step-8.12.patch. Tests: 383 passed (382 + 12 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S8-48 The legend (`hexmap/ui/erase_legend.py`) reads `map_view.ERASE_MODES`,
  so it can't disagree with what a click does: the mode's name in bold (the undo label,
  "Erase paint" for a plain click), then eight chips, Paint, Icons, Tags, Name and
  notes, Fields, Attachment, Keep and Block, Links, lit in the hover outline's color
  when they go and dim when they stay (some with a tooltip, e.g. Paint "with the tags
  and icons its color brings"), then the keys ("Shift: icons  Ctrl: tags ...", Cmd and
  Option on macOS). Annotate's toolbar has the same legend with the keys on a line
  under it (it replaces Annotate's two-line Erase hint). S8-49 It follows the modifier
  keys from anywhere in the main window (not only over a hex) and on pointer moves; a
  stroke shows the mode it began with until it ends. On Linux the Alt key's release
  can come as Meta (both Mod1): Meta now counts as Alt there, so the legend and the
  hover outline (7.09) don't stay on Alt's mode.
  Changes: S7-43 (Annotate's Erase hint is the legend now).

- 8.13 Moving hexes: the model. Patch: step-8.13.patch. Tests: 392 passed (391 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S8-50 `doc.move_plan(hexes, delta, mode)` says what a move would do without
  doing it (`MovePlan`: mapping, moved, overwritten, outside); `doc.move_hexes(...)`
  does it as one undo step ("Move hexes", "Swap hexes", "Duplicate hexes"), edit kind
  "move" (new), which Annotate allows like its other hex edits (S4-16); Showcase
  refuses it. A move is a translation by an axial (dq, dr), so a selection keeps its
  shape. S8-51 Destinations must be hexes shown on screen; if any isn't (off the map,
  or outside a dive), nothing moves (no growing the map, unlike auto-expand). S8-52
  Move: the places left are blank, with no stored hex (below the top Scale they show
  their big hex again); the destination's content is lost and its links go from both
  ends. Swap: the hexes at the destination slide back along the move into the places
  left empty, so a block moved one hex over rotates; far apart it is a plain swap;
  nothing is lost. Duplicate: copies take no links; the originals keep theirs; the
  destination's content (and links) are lost, even where a destination is one of the
  originals. S8-53 Every link end anywhere (any Level) at a moved hex follows it,
  two-way and one-way, including links between hexes that move together. S8-54 Only
  the Scale on screen moves: a big hex's small hexes stay where they are (they belong
  to the land there; those with nothing of their own show the big hex now above
  them), and small hexes move on their own sheet.

- 8.14 The Move tool. Patch: step-8.14.patch. Tests: 393 passed (392 + 12 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S8-55 The tool (`hexmap/ui/move_tool.py`) is "Move", place 5 (V or 5),
  pointer a four-way arrow. Pressing a shown hex starts a drag (Paint and Annotate;
  Showcase refuses); a hex in the selection takes the whole selection, any other hex
  goes alone. S8-56 The ghost is a stippled copy of the hexes' fills outlined in the
  mode's color, snapped to the grid: Move blue (the accent), Swap amber, Duplicate
  green, and red with "Can't drop here" when any hex would land off the map; the
  pointer changes with it (exchange, plus, X). S8-57 Ctrl (Cmd) duplicates, Shift
  swaps, both together duplicate (Ctrl wins); Alt is left out (it dives, S6-27). The
  mode follows the keys as they go down and up during the drag; the keys held at the
  drop decide. S8-58 The options row (Paint's second row, Annotate's toolbar, wrapped
  at 420) says the mode and what the drop will do: "Move 3 hexes: 1 will be
  overwritten", "Swap 3 hexes with the 1 hex there", "1 hex would land off the map";
  idle it says how to use the tool. The status bar says what happened ("Duplicated 3
  hexes (1 overwritten)."). S8-59 When the moved hexes were the selection, the selection
  goes with them (to the copies, for a duplicate). Esc cancels and keeps the selection;
  letting go over their own place does nothing. Help > Controls and the tool hint
  describe it.
  Changes: S5-1 (number key 5 is Move).
  Tests changed: test_gui_stage8 8.07 (the tool names include Move; only R is checked
  as free), test_stage8 ToolKeysTest (V and 5 are Move's).

- 8.15 Imported images: image layers. Patch: step-8.15.part-1 and part-2.patch (88 KB,
  split). Tests: 401 passed (400 + 13 skipped without Pillow; 3.9 and 3.12).
  Choices: S8-60 Image layers live in `hexmap/images.py` (ImageLayer; ImageView holds
  the eye and %, kept apart from undo as a Level's). An image's place in the stack is
  its slot, the number of Levels above it; images in the same slot keep their list
  order. Where it lies is in base Scale hexes (one hex = the step between two base hex
  centres): centre x, y from base hex (0, 0)'s centre, width, height, and rotation in
  degrees clockwise; it also keeps the Scale it was added on and a lock (for 8.16).
  S8-61 In the map: one top-level key, "image_layers" (top first; id, name, asset,
  pixels, x, y, width, height, rotation, scale, slot, and locked, shown, opacity when
  not the default), and the pictures under `assets/images/`, named by content (16 hex
  digits of SHA-1), stored without compression like photos. Older versions keep both
  (an unknown key; any asset outside assets/photos/). A picture no image uses is left
  out at the next save but kept for the session, so undoing a delete finds it. S8-62
  Import: File > Import Image... (after Save As) and "Add image..." (a third row of the
  Layers buttons); the photo file types. A PNG or JPEG up to 4096 pixels on its longer
  side, needing no EXIF turn, is stored byte for byte; anything else is turned upright
  and shrunk to 4096: with transparency as PNG, a JPEG as JPEG (quality 90), any other
  as PNG. The name is the file's name without its extension. Without Pillow the app
  offers to install it first (as photos do). S8-63 A new image goes right under the
  working Level, so its paint draws over the picture and its empty hexes show it (the
  tracing case), shown at 100%, fitted (proportions kept, centred) inside the part of
  the map on screen (the screen and the hexes' bounds overlapping); it is picked in
  Layers; one undo step "Add image NAME". S8-64 Layers: an image row is warm grey and
  says "image" ("picture missing" when it can't be read); clicking it picks it without
  changing the working Level; then Rename..., Move up, Move down and Delete act on it
  (Delete asks, and can be undone); Move up and down go one row, past images and Levels
  alike, and dragging rows (7.12) works the same. "Add above" and "Add below" stay
  about the working Level: "Add below" puts the new Level right under it, over images
  there. Deleting a Level leaves images where they were among the others. A note under
  the list says what images are, or that they need Pillow. Eye and % as a Level's
  (view changes, not undo steps). Everything else is Paint only, as Levels (the
  refusal now says "Changing the Levels, Scales or image layers"). S8-65 Drawing: Tk
  can't mix colors through transparency, so a picture is drawn over the hexes' colors
  and photos and under their icons, labels and outlines, and each hex lets it through
  as much as the Levels drawn above it there leave (a fill at opacity o lets 1 - o
  through, Void hides it, empty hexes and Air let it all through); it dims with "Dim
  others" and the hexes around a dive. Under the working Level the grid's gaps show
  over the picture; over the working Level the picture covers them. Icons always draw
  over images. With a part-transparent Level above an image the mix is close, not
  exact. S8-66 Speed: tiles of 256 map pixels, only near the canvas; the moved and
  scaled picture is cached per tile (160 kept), each tile keeps its mask so painting
  a hex redraws only that hex of it, and tiles ahead of a pan are drawn between pan
  steps. No tile pixel is fully clear (alpha 1 of 255): Tk remakes a list of clear
  runs on every change, and gap lines made that 15 to 40 ms per painted hex. Painting
  with an image under the Level: 1 to 3 ms. S8-67 Without Pillow a map with images
  opens, edits and saves; each image shows as a dashed outline with its name and
  "Install Pillow to see this image", and opening says so in the status bar.
  Changes: S3-5 (image layers are stored in the map like photos, under
  assets/images/), S6-4 (image layers are Paint's too).
  Tests changed: test_gui_stage6 (finds Delete by name: "Add image..." comes after it).

- 8.16 Imported images: placing them on the map. Patch: step-8.16.part-1 and
  part-2.patch (50 KB, split). Tests: 406 passed (405 + 13 skipped without Pillow; 3.9
  and 3.12).
  Choices: S8-68 On another Scale an image is drawn where its land is: Scale k's map
  pixels are base hexes times UNIT x hex size / Scale k's hex size, the same frame
  `hex_point` uses, so both fits line up. Below the base only the hexes on screen show
  it (the one dived into, and the six around when shown, dimmed like them). S8-69 "Show
  images on other Scales" is in the View section (under Gaps) and the View menu (after
  Elevation Shading), one setting kept between sessions (`images_other_scales`, on);
  it works in every mode, Showcase and export as set. Off, an image shows only on the
  Scale it was added on (the base if that Scale is gone). S8-70 Picking an image in
  Layers shows its frame on the map (dashed, in the accent color) with square corner
  handles and the round knob on a stalk past the top edge, as the icon editor draws
  them; the pointer shows what a drag does (four-way arrow inside, sizing at corners,
  exchange at the knob). While an image is picked, a press inside it or on a handle is
  the image's, not the tool's; anywhere else the tool works. Esc (not dragging) goes
  back to the working Level; Esc while dragging leaves the image where it was. Handles
  show in Paint only. S8-71 Resizing keeps the opposite corner where it is; Shift keeps
  the proportions (the larger stretch wins); the smallest size is 0.05 hexes. Turning
  follows the pointer around the centre; Shift snaps to 15 degrees. Each drag is one
  undo step ("Move image", "Resize image", "Rotate image"). While dragging, a move
  slides the drawn tiles; a resize or turn shows a quick preview (the whole picture
  at its opacity, hexes not hiding it) until the drop draws it properly. S8-72 Under
  the buttons, while an image is picked: X, Y (its centre), Width, Height (base Scale
  hexes, steps of 0.5) and Rotation (degrees, 0 to 359, wrapping), each committed on
  Enter, leaving the box or its arrows as one "Place image" step (a box's steps join
  up); a Lock box ("Lock image" / "Unlock image" steps). Locked: the boxes grey out,
  the frame is muted with "Locked" and no handles, and the tools work over it. S8-73
  Export "As shown" draws the image layers as the screen does (over the hexes, under
  icons and labels, each hex letting them through as on screen), in 1024-pixel pieces
  to keep memory down; "This Level only" leaves them out. Help > Controls has a line
  for the handles.
  Changes: none.

- 8.17 The launcher: Click here to start.exe. Patch: step-8.17.patch. Tests: 409 passed
  (408 + 14 skipped without Pillow and pefile; 3.9 and 3.12).
  Choices: S8-74 The launcher (`launcher/launcher.c`, Unicode, wWinMain) follows
  standing rules section 1: pythonw on PATH, then `pyw -3`, then
  %LOCALAPPDATA%\Python\bin\pythonw.exe, then the registered Pythons (HKCU, then
  HKLM 64- and 32-bit views), newest version first, by WindowedExecutablePath or
  pythonw.exe in InstallPath; duplicates once. Each is checked first by running
  `-c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 9) else 9)"` (up to
  20 s, no window); one that fails is skipped. S8-75 main.py starts from the exe's
  folder (also the working folder) with everything after the exe's name passed along
  as typed; PYTHONIOENCODING=utf-8 so the log is UTF-8; output and errors go to
  %TEMP%\Hex Map.log, made new each launch. If the app ends with an error within 30 s,
  a box shows the log's last 1,800 characters (from a line start) and the log's path;
  a clean quick exit shows nothing; after 30 s the launcher leaves. No usable Python:
  a box says to install Python 3.9 or newer from python.org (with "Add python.exe to
  PATH") or run `py main.py`. main.py missing next to it: a box says to keep the exe in
  the Hex Map folder. S8-76 Resources: the icon (`launcher/hexmap.ico`, 16 to 64
  pixels from the 64-pixel `assets/icon.png`), a manifest (asInvoker, Windows 10/11,
  per-monitor DPI, Common Controls 6), version information "Hex Map launcher (Stage
  8)", 8.0. Built with Zig 0.17.1 (`-municode` added to the standing rules' command):
  72 KB, x64, GUI subsystem (checked with pefile, and by a unit test when the exe and
  pefile are there). The exe is built, not kept in git (`.git/info/exclude`). S8-77
  Tested under Wine 9.0 with a stand-in pythonw (`launcher/wine-test/`, kept so later
  stages can run it): found on PATH with a dropped map passed along and the right
  working folder, found in the registry, the error box with Python's message, and the
  no-Python box. Wine here needed `/run/user/0` made first (it aborted without it).
  S8-78 main.py already opened a map given on its command line (`py main.py
  mymap.hexmap`), so nothing was added; a GUI test starts main.py that way and checks
  the map opens.

## Hand-back (done)
- Final tests: 409 passed with Pillow (3.9: 1 skipped, no pefile there), 408 run with 14
  skipped without Pillow, on Python 3.9 and 3.12; the same from the unzipped folder and
  from both unpacked bundles (409 with 1 skipped there: no built launcher).
- Docs: README.md (getting started with the launcher, the new toolbar, palettes, icons,
  Tag brush strip, Move, imported images, panels), ai-docs/handoffs/stage-8-handoff.md (also in the
  project), DECISIONS_TO_REVIEW.md (S8-1 to S8-78; 23 earlier items marked Stage 8).
- 23 screenshots in ai-docs/screenshots/stage-8/ (zip only); dev-tools/perf8.py with the
  timings in the hand-off.
- `Click here to start.exe` rebuilt for the zip (72,192 bytes, sha256 80ca2784...; the
  Zig build gives the same bytes every time) and checked again under Wine. The bundle
  holds its source and icon, not the exe (how-to-unpack.md says how to get or build it).
- The zip carries the user's own user_data JSON from the Stage 7 folder.

## Next
- Nothing: Stage 8 is complete. A new stage starts from the Stage 8 folder.

## Notes for the next chat
- Pythons: `uv python install 3.9.25 3.12.13` (both have Tk); venvs with Pillow in
  /home/claude/venv39 and venv312 (`uv venv -p ...; uv pip install pillow pefile`). The
  system python3.13 has no tkinter. /home/claude/run4.sh runs the four setups at once.
- Tests: `xvfb-run -a <python> -m unittest discover -s tests`.
- `.git/info/exclude`: __pycache__, screenshots folders, user_data/*.json.
- Patches are written to /mnt/user-data/outputs/patches/, read whole, then saved with
  project_write's local_path. Check `git diff --cached` before writing a patch file, so
  it isn't read twice. Over 48 KB: /home/claude/splitpatch.py NN splits it at file
  boundaries into part-N files (a header line each) and checks them by applying them
  to the commit before the step in a scratch worktree.
- The project holds at most 2 MB (680 KB before 8.09). Standing rules section 4: hand
  back one file (the zip); after the bundle is saved and checked, delete the step
  patches.
- A GUI test that opens a modal dialog nobody answers hangs the suite: run the suite
  under `timeout`, and find the hang with `faulthandler.dump_traceback_later`.
- Under Xvfb the bitmap Helvetica draws no "I" at 10 pixels (the Letters strip shows an
  empty hex there); it is the test machine's font, not the app.
