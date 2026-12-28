# Stage 7 progress
**Stage 7 complete** (2026-11-12): all 28 steps are built and the hand-back is saved.

Base: Stage 6 (tests: 230 passed with Pillow; 229 + 7 skipped without; Python 3.9 and 3.12)

How to get the Stage 7 folder: unzip `hexmap-stage7.zip`, or follow
`claude/hexmap-stage7/how-to-unpack.md` (the Stage 6 folder plus the 10 parts; the step
patches aren't needed). The step patches below are the same work in build order: on a
committed Stage 6 folder, `git apply` each `claude/hexmap-stage7/step-7.NN.patch` in order.
Leave out `user_data/*.json` (the app writes them when it runs).

## Done
- 7.01 Defaults and renames. Patch: step-7.01.patch. Tests: 235 passed (234 + 7 skipped
  without Pillow; Python 3.9 and 3.12).
  Choices: S7-1 Find's Clear empties the search and tag filter but leaves Dim others and
  Highlight as they are (it used to switch Dim off). S7-2 The Find section's tag list is
  headed "Hexes with any of these tags" (it said "Outline...", now optional). S7-3 The
  readout is "Hex (q, r)" in the View section's style ("Hex (q, r, s)" for Cube, "Hex (col,
  row)" for Offset); its More/Less toggle is one setting (`details_more`) shared by the side
  panel, the pop-up and Annotate's panel; More shows the old seven lines. S7-4 The
  Colorblind-friendly file keeps the old palette and swatch ids, so a map that used it
  finds it again once imported; until then it falls back to Default. Palette Import starts
  in `assets/palettes`. S7-5 The Placeholder Names window's text wraps to its width and
  its preview columns share it.
  Changes: S4-11 (Dim others now on, Highlight added); labels and the Neighbors and Line
  overlays start off.
- 7.02 Tag editor's Advanced section. Patch: step-7.02.patch. Tests: 241 passed (240 + 7
  skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-6 A tag saved before Stage 7 (no switch stored) has its switch on when it
  has a color, photo, icon or movement value, so the user's own looks keep working (7.03
  switches the starter tags off). New tags start off. The switch is stored as "advanced"
  on every tag. S7-7 The Advanced section always opens folded; its header says "ADVANCED:
  ON" or "OFF". S7-8 The tag tree's right-click menu loses "Set color..." and "Clear
  color" (looks live only in the Advanced section); "Edit tag (name, color, fields)..."
  is now "Edit tag...". S7-9 Hand paint inherited from the big hex counts as hand paint:
  it also beats tag looks. The priority list shows a tag's swatch only while its switch is
  on.
  Changes: the Stage 1 rule "tag colors always cover hand paint" (removed); S2-2 and
  S5-42 (tag icons and movement count only switched-on tags).
  Tests changed: tests/helpers.py gets `make_doc(looks=True)` / `classic_looks`, which
  give the starter biome tags their Stage 6 colors with the switch on; test_visuals
  (`test_tag_beats_paint...` became `test_paint_beats_tag_looks`), test_movement,
  test_icons, test_rules, test_levels, test_palettes_photos, test_tags (starter tags have
  no look), test_gui_smoke (paint wins), test_gui_stage2/3/5 (switch tags on).
- 7.03 New starter tags and the library update. Patch: step-7.03.patch. Tests: 244 passed
  (243 + 7 skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-10 `coast` is a top-level starter tag with the id the example Coast rule
  adds (`t_coast`), so the rule uses it instead of making a map tag (and 7.23 can give it
  elevation 0). New starter ids are the names in snake case (`t_deep_ocean`,
  `t_church_of_moradin`...). S7-11 The update (hexmap/library_update.py) adds only starter
  tags that are new in Stage 7: a Stage 1-6 starter tag the user deleted stays deleted, a
  new tag whose parent the user deleted isn't added, and neither is one whose name the
  user already has under the same parent. New tags go after the user's tags of the same
  parent. A starter tag counts as renamed when its name differs from its Stage 1-6 name;
  renamed ones are untouched (switch, ruler field). S7-12 The settings keep a list of the
  updates that ran (`library_updates`), saved at once; a new or reset library is marked
  done without changes. The backup `tag_library.before-stage7.json` is made only if it
  isn't there yet (so 7.23's part keeps the original).
  Tests changed: test_tags (starter set), test_fields and test_storage (no ruler),
  test_search (the ruler is a hex-only field there; the hidden-field check uses
  population), test_gui_stage5 (the rule builder adds the starter coast tag).
- 7.04 Colors carry tags. Patch: step-7.04.patch (one line of context). Tests: 253 passed
  (252 + 7 skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-13 The link is stored on the hex as "swatch": {"palette", "swatch"}. Painting
  the same color from Custom... unlinks; adjusting a painted photo keeps the link. Fill
  links too. S7-14 A missing swatch or palette: the hex keeps its color and its link (so
  undo or importing the palette again brings the tags back) and has no color tags. S7-15
  Color tags come after hand tags and before kept and rule tags. Block uses the hex's
  existing block list, so blocking a tag stops its color and any rule adding it there;
  for a tag no rule adds, the right-click menu offers "Block on this hex" and "Let its
  color add it again". The override undo labels are now "Block tag on hex" / "Unblock
  tag". S7-16 A swatch's tags join the map (in-map list, priority) when a hex is painted
  with it, or when tags are added to a swatch already painted somewhere. S7-17 Changing a
  swatch's tags works out every hex's tags again (rules included): rare, so kept simple.
  S7-18 Annotate's swatch strip shows a swatch's name, code and tags in a tooltip (Annotate
  has no status bar). S7-19 The "Also add..." count covers every Level and Scale; hexes
  linked to another swatch of the same color move to this one. S7-20 Muted Terrain keeps
  id `pal_parchment` with muted tones chosen for the 14 Terrain swatches; Terrain keeps its
  name "Terrain / biomes". S7-21 The palette editor's swatch list gets a Tags column; the
  tag picker lists every tag by path. S7-22 The status bar's "N tagged" still counts
  hand-tagged hexes only. S7-23 The "paint is stored under a tag color" warning is gone
  (paint now wins).
  Changes: S3-2 (map palette copies carry swatch tags), S5-35 (Block covers color tags).
  Tests changed: test_palettes_photos (Muted Terrain name).
- 7.05 Colors carry icons. Patch: step-7.05.patch. Tests: 258 passed (257 + 8 skipped
  without Pillow; Python 3.9 and 3.12).
  Choices: S7-24 Icon order, bottom to top: the color's icons, the tag icon, the hex's own
  layers (Document.shown_icons). S7-25 Only a hex whose own paint is linked shows the
  color's icons: a small hex that only shows its big hex's paint gets the color's tags but
  not its icons (no 25 repeats at Region). S7-26 The icon editor lists color icons as
  read-only "(from color)" layers; choosing one shows a note to edit it in Edit >
  Palettes... (the swatch editor comes in 7.07; until then `set_swatch_icons` in the model).
  Changing a swatch's icons redraws every hex (the same check as its tags).
- 7.06 New look for the hex editor. Patch: step-7.06.patch. Tests: 259 passed (258 + 8
  skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-27 The hex keeps its own fill (or photo) and gets a thin outline drawn on
  top of its icons; nothing outside it is masked. The hexes around are drawn at 60% toward
  the background: all fills first, then their icons, so icons reaching across an edge show
  as on the map; hexes off the grid are left out. "Plain background" (setting
  `editor_plain`) sits under the canvas. S7-28 For "clip to hex" icons, the cut-off part
  shows faintly (75% toward the background, no outline or shadow). S7-29 The editor gets
  what it draws from a session object (`HexSession`, `ValueSession`, each with
  `neighbors()`), so 7.07 adds a swatch session to reuse it.
- 7.07 Swatch editor in the palette editor. Patch: step-7.07.patch. Tests: 263 passed (262
  + 8 skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-30 Changes reach linked hexes as you make them, as in the hex editor; each
  change is one undo step (a drag is one step), and the window has Close, not OK/Cancel.
  S7-31 Changing a swatch's color or photo repaints every hex linked to it on every Level
  and Scale; they stay linked. Hexes painted with the same color by hand (not linked) keep
  theirs. S7-32 The six hexes around show the swatch itself, as a patch painted with it
  would look ("Plain background" hides them). S7-33 No "Apply edits to" choice and no
  "Unlink from copies" in the swatch editor: a swatch is one thing. Name, color (with
  "Choose...") and Tags sit above the layers; a photo swatch's position, rotation, scale,
  flips and mode are edited on its "Photo (base fill)" layer. S7-34 In the palette editor,
  Edit... (or a double-click) opens it; for a built-in palette the button reads View... and
  the editor is read-only: every change is refused with a status-bar note to Duplicate the
  palette. The old small swatch dialog is gone. Removing the swatch (or undoing its
  creation) closes its editor; closing the palette editor closes it too.
  The palette editor's Tags area and the swatch editor share one "Add tag" function.
- 7.08 Icon presets that keep their position. Patch: step-7.08.patch. Tests: 266 passed
  (265 + 8 skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-35 Size, rotation and reflection are already part of every preset's look
  (only X and Y were reset), so "including position" adds X and Y. The preset stores
  "keep_position": true in icon_library.json (an extra key, so older versions carry it);
  icons placed from it don't carry it. S7-36 Stamping a position preset ignores "Stamp at
  the hex center", and a drag across hexes stamps each hex. Dragging its thumbnail onto
  the map puts it at its saved spot in the hex you drop it on (the drop picks the hex
  only); the status bar says "at its saved spot". S7-37 The mark: a small blue dot in the
  thumbnail's corner, with a tooltip; the "Stamp (6):" line adds "(keeps its position)",
  and so does Annotate's icon menu. S7-38 The icon editor shows two buttons, "Save as
  preset..." and under it "Save as preset (including position)..."; both are refused in
  Annotate (presets are Paint's) and in a read-only swatch (saving links the icon). The
  editor's layer buttons (Add, Duplicate, Delete, Up, Down, Unlink) now also check that
  the layer can be edited. S7-39 (follows 7.07) The swatch editor's Name, Color and Tags
  sit under the picture, so that window is shorter (709 px tall at 100% instead of 791);
  the hex editor is one button row taller (764 px).
- 7.09 Erase with modifier keys. Patch: step-7.09.patch. Tests: 272 passed (271 + 8
  skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-40 Erase works through `Document.erase(h, parts)`; the keys held at the
  press decide the whole stroke, and its undo label names it ("Erase icons", "Erase
  everything"...). With Alt (Option) held, Shift changes nothing. S7-41 Ctrl+click on a
  small hex whose tags all come from its big hex removes them for that hex (it gets an
  empty tag list of its own, as unticking an inherited tag does); its paint still
  follows the big hex. Ctrl+click on a small hex with tags of its own also leaves it
  with none (not back to the big hex's). S7-42 Ctrl+Alt also clears keys from newer
  versions stored on the hex (a blank tile has nothing); at the top Scale the hex is
  then not stored at all. S7-43 The hover outline shows the mode: red (paint), orange
  (Shift: icons), lilac (Ctrl: tags), pink (Shift+Ctrl), bright red (Alt), white
  (Ctrl+Alt); it changes as modifier keys go down and up, not only when the mouse moves.
  Annotate's Erase hint lists the keys on two lines.
  Changes: S6-27 (Alt+click dives with every tool but Erase), S6-23 (a blank tile below
  the top Scale sets both "own" flags), S1-11 (click still erases paint; the other keys
  are new).
- 7.10 Scroll through colors and tags. Patch: step-7.10.patch. Tests: 274 passed (273 + 8
  skipped without Pillow; Python 3.9 and 3.12).
  Choices: S7-44 Fill gets Shift+wheel too (it uses the same current swatch). From a
  custom color, Shift+wheel starts at a swatch of that color, or else at the first
  (down) or last (up). The name shows for 2.5 s in the status bar (Annotate: its toast).
  S7-45 Tool commands sit in their own key scope (`shortcuts.TOOL_OF`): a Tag brush key
  may repeat another command's key, and wins only while the Tag brush is active; within
  the scope keys move and reset as usual. The Shortcuts window lists them under "Tag brush
  tool". S7-46 Walking the tree never wraps (like the arrow keys); with no brush tag it
  starts at the first row; the tag reached is selected in the tree (which opens its
  parents) and named in the status bar. The Tag brush hint lists the current keys.
  Changes: S5-4 (Shift+W/A/S/D with the Tag brush are its own commands now).
- 7.11 Hex details: scrolling, a fixed Close button, and managing tags. Patch:
  step-7.11.patch. Tests: 275 passed (274 + 8 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-47 The side panel and Annotate's panel already scrolled; the pop-up now
  scrolls too (its notes still fill the window while there is room) with Close pinned
  under it. All scrolling frames share one wheel handler, so pop-ups no longer leave one
  behind each time. S7-48 The buttons (New..., Child..., Rename..., Edit..., Move...,
  Delete...) stand in a column right of the checklist and act on the chosen row: the last
  one clicked (which still ticks it), right-clicked or reached with the arrow keys; it
  shows with a quiet highlight. The right-click menu always opens now: Keep/Block items
  when they apply, then the same six. They reuse the Tags panel's dialogs and warnings.
  S7-49 A new tag made from Hex details has a ticked "Put it on this hex" box (or "the N
  selected hexes"); creating and ticking is one undo step ("New tag").
- 7.12 Drag to reorder: the tag priority list and the Levels. Patch: step-7.12.patch.
  Tests: 277 passed (276 + 8 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-50 One helper, `hexmap/ui/drag_reorder.py` (`DragReorder`, given the items'
  extents and a drop callback; `for_treeview` for lists), ready for 7.26. A press becomes
  a drag after 5 px; a 2 px accent line shows the gap; dragging past the list's edge
  scrolls it. Pressing a Level row still shows that Level (as a click does). S7-51
  Tag priority drags are Paint only too (they change the library's order, EDIT_LIBRARY);
  both hints mention dragging. New model calls `move_level_to` and `move_priority_to`.
- 7.13 Auto-tag rules: commit when closing. Patch: step-7.13.patch. Tests: 280 passed
  (279 + 8 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-52 The model holds a "rule session" (`start_rule_session`,
  `in_rule_session`, `end_rule_session`): the window's edits (rules, a tag it makes)
  gather in one pending step, apart from edits made on the map meanwhile, which stay
  their own steps and survive No. S7-53 An Apply button commits what is pending as one
  step ("Edit auto-tag rules") and keeps the window open; a note by the buttons says
  when changes are pending. S7-54 New, Open and leaving Paint ask the same question as
  quitting (Cancel stays); while changes are pending, Undo and Redo do nothing and the
  window says why (undoing under a pending step could tangle the two). Saving the map
  writes the rules as previewed.
  Changes: S5-39 (changes still show at once but are one step per session, not per rule),
  S5-37 (library saves wait for the commit).
  Tests changed: test_gui_stage5 (closing the builder answers Yes).
- 7.14 Auto-tag rules: Advanced mode. Patch: step-7.14.patch. Tests: 286 passed (285 + 8
  skipped without Pillow; 3.9 and 3.12).
  Choices: S7-55 Syntax (`hexmap/rule_text.py`): RULE name / WHEN item / AND or OR item
  (one joiner for the whole WHEN) / THEN add tag NAME. Groups are a header line (ALL OF:,
  ANY OF:, NONE OF:, NOT ALL OF:) with their items below, indented further, one per line,
  no joiners; a WHEN that is one group is written "WHEN ANY OF:". Conditions read as the
  builder's menus ("this hex doesn't have", "at least 3 neighbors have", "field
  population is more than 500"); NOT before a tag or neighbor test flips it, before a
  field test only with equals. S7-56 Names: bare when one plain word, else in quotes; a
  name two tags share is written as its path; a missing tag or field as @id; a choice
  not made yet as ?; text values always in quotes, yes/no for booleans; # starts a note.
  Keys from newer versions on conditions stay with the condition in the same place. S7-57
  The On box stays above the text; the RULE line holds the name. The text is checked a
  quarter second after typing stops; error lines get a dark red band and the messages
  are listed by line under it; each valid version goes on the map (inside the 7.13
  pending step). The builder comes back only for valid text without groups inside
  groups; choosing such a rule switches to text with a note. Help > Auto-tag Rule Syntax
  (and a "Syntax help" button) show the syntax; the toggle starts off and isn't
  remembered.
- 7.15 Placeholder Names window: a live example. Patch: step-7.15.patch. Tests: 288 passed
  (287 + 8 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-58 The live example sits between the template and the preview table: on
  the left the selected hex (drawn as on the map, fill and icons, with its tags and its
  placeholder, or its typed name); on the right a test hex with its own tag tree to tick
  (ticks are only for the example, never stored) and the placeholder it would get. Both
  follow the template as it is typed; the selected hex also follows the selection and
  edits on the map. With a bad template both say "Fix the template first."
- 7.16 Levels: eyes, opacity and stacking. Patch: step-7.16.patch. Tests: 292 passed (291
  + 8 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-59 Each Level has two opacities: how strongly it shows while another Level
  is the working one (its eye's), and how strongly it draws while it is the working Level.
  A row's % shows the one in force, so a Level you work on stays solid by default.
  Defaults: every Level hidden, at 50%, and 100% while worked on; old maps look as before
  with Stage 6's ghost off. S7-60 The eye is a drawn image at the left of each row (white
  on the working row, which is always drawn; clicking that eye just says so); the % is at
  the right: drag it sideways (1% per 2 pixels) or click it to type a number. Changing the
  opacity of a hidden Level doesn't show it; the status bar says to click its eye. Not an
  undo step and doesn't mark the map as changed (as S3-4); saved on each Level's entry
  ("shown", "opacity", "work_opacity", only when not the defaults); a one-Level map writes
  "levels" only if its view changed. S7-61 The stack mixes colors from an empty hex up,
  in Layers order; empty hexes are see-through; other Levels use their colors at the same
  Scale and place (inherited paint included). Other Levels show only their colors: no
  icons, link rings or labels, and photos as their average color. The working Level's
  icons draw on top, faded by its working opacity; its photos draw as photos only when
  nothing is mixed into that hex. Coordinate labels draw once, readable on the mixed
  color; Dim others and the dimmer hexes around a big hex apply after the mixing. S7-62 G,
  the View menu's "Show Other Levels" and the bar's "Show other Levels" box hide every
  other Level shown and remember them; the next press brings them back. With none shown
  and none remembered, G shows the Level just below the working one (above it, at the
  bottom) at its opacity; one Level: the status bar says so. Opening an eye by hand
  forgets what G hid. The command keeps Stage 6's id, so changed keys still work; the
  "ghost" settings are no longer used.
  Changes: S6-10 (no "above or below" choice; G hides and brings back), S6-11 (each
  Level's own opacity, over or under the working Level, not only on empty hexes; still
  without icons), S6-12 (eyes and opacity live in the map, not the settings; export comes
  in 7.24), S6-18 (the bar's Ghost box is "Show other Levels"), S6-38 (kept: other Levels
  show at the same Scale and place).
  Tests changed: test_gui_stage6 (G and the bar's box), test_levels (GhostTest became
  StackFillsTest).
- 7.17 Air and Void swatches. Patch: step-7.17.patch. Tests: 297 passed (296 + 9 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S7-63 Air and Void are paints stored on the hex as {"type": "air"} and
  {"type": "void"} (Stage 6 keeps them as a fill type it doesn't know). Painting with one
  links the hex to no swatch, so they carry no tags or icons; they can't be edited, and
  no palette can hold them (adding one is refused; a palette file with one drops it).
  S7-64 They open every palette's strip, in Paint's toolbar and Annotate's: Air is a
  dashed sky-blue hex with two wind lines, Void a black hex with a grey rim and a smaller
  rim inside; the current-fill chip shows the same. Pointing at one names it with a short
  hint. Shift+wheel steps through them too, but from a custom color it starts at the
  palette's first color. While painting with one the hover outline is sky blue (Air) or
  grey (Void). S7-65 Void is the bare background, no fill and no outline: it hides what
  is under it (mixed at its Level's opacity, like a color), and Levels above draw over
  it. Air is see-through; where nothing drawn under it has a fill, it shows the next
  Level down, shown or not, at Stage 6's ghost fade (72% toward an empty hex), without
  icons; air there keeps looking down, a blank hex there shows blank, and Void or the
  bottom of the stack shows the bare background. S7-66 The status bar adds "Air" or
  "Void" to the hover line (they look like an empty hex or the background); the hover
  window and Showcase card list "Air (hand paint)" as they list a photo; Hex details
  reads "paint    Air". S7-67 PNG export leaves Air and Void hexes (the whole hex, gap
  included) as see-through pixels; a map without them is saved without transparency, as
  before. Until 7.24 export draws the Level on screen only, so air doesn't show the Level
  below there.
  Changes: S6-11 (its fade comes back for air), S7-44 (the strip starts with Air and Void;
  from a custom color, Shift+wheel starts at the palette's first color).
  Tests changed: test_gui_stage3 (strip positions), test_gui_stage7 7.04 and 7.10 (strip
  positions and order), test_stage7 LevelStackTest (the stack lists every Level).
- 7.18 Links: the same Level, one-way links, and markers. Patch: step-7.18.patch. Tests:
  302 passed (301 + 9 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-68 Each end of a link is a `Link` value on its hex: the far end, which way
  ("both", or "out" / "in" for a one-way link) and the marker (shape and color), stored
  on both ends so they match and either end can remove it. In the file: "way" (only for
  one-way links) and "marker": {"shape", "color"}; keys from newer versions ride along.
  A hex can't link to itself; both ends must be at the same Scale. S7-69 Markers sit
  along the top of the hex, one per link (three a row, two rows), drawn as small icons
  (0.18 hex radii) with a dark rim; the incoming end of a one-way link draws its marker
  hollow (dark inside a thick rim in its color). Links from before 7.18 have no marker
  and keep Stage 6's yellow ring (same size as a marker) until a marker is chosen for
  them. Markers are part of the working Level's icon layer, so other Levels in the stack
  don't show them. S7-70 New links: a circle in a hue as far as can be from the link hues
  already on the map (36 steps round the color wheel, saturation 62%, brightness 95%).
  The default marker (shape, color, "Random hues", on by default) is a setting
  (settings.json, so it applies to every map on this computer), set with "Default
  marker..." under Links in Hex details. S7-71 Hex details: the section is "Links"; each
  line is in its marker's color and reads "Link: ...", "Link (one-way): ..." or "Linked
  from ..."; buttons Link..., Go, Marker..., Remove; Go is off for an incoming link (a
  double-click says why). The hover window lists an incoming link as plain text, not a
  clickable line; the Showcase card lists it too. For now the Link dialog lists every
  Level, this one included; the one-way choice comes with 7.19's dialog. Markers stay out
  of exports, as the ring did; 7.24 decides whether its dialog offers them.
  Changes: S6-13 (both hexes also store the way and the marker), S6-14 (the section is
  "Links" and the dialog lists this Level too), S6-15 (an incoming link is a plain line),
  S6-16 (markers; old links keep the ring), S6-17 (one-way links into a deleted Level go
  too, and Ctrl+Alt erase removes incoming links from both ends).
  Tests changed: test_levels, test_scales and test_stage7 (links are Link values),
  test_gui_stage6 (the "Link:" lines and Remove's place).
- 7.19 The link dialog: basic and advanced views. Patch: step-7.19.patch. Tests: 303
  passed (302 + 9 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-72 The dialog (`hexmap/ui/link_dialog.py`, replacing the old one) lists
  every Level; the Level below is suggested (above it at the bottom, this one when it is
  the only one) with the same hex chosen, and on this Level nothing is chosen at first.
  S7-73 The simplified map draws the Level at the Scale and place on screen, fitted like
  the main map: fill colors only (Air and Void as the bare background, the big hexes
  around dimmer below the top Scale), and link markers as dots (hollow at an incoming
  end, or for a link with no marker). Every hex is drawn once and panning and zooming move
  and scale the drawn shapes (a 10,000-hex Level opens in about 0.4 s here). A click
  chooses (outlined in the selection's yellow); a drag of more than 4 px pans; the wheel
  zooms. The hex being linked has a dashed white outline. S7-74 "One-way link?" with two
  choices: "From this hex to the chosen one" or "From the chosen one to this hex" (that
  link then starts at the far end). S7-75 The advanced view's one box reads the system
  the View section's labels use (axial "3, -1", cube "3, -1, -2", or offset "column,
  row"), says so beside the box, and starts with this hex's own place; the dialog's top
  line names the hex the same way. "Advanced view" is a setting
  (`link_dialog_advanced`). S7-76 While the dialog is open the main map is frozen: any
  redraw it would have done (a window resize, say) waits, and one redraw happens when it
  closes.
  Changes: S6-14 (the dialog has the simplified map and the one-way choice).
  Tests changed: test_gui_stage6 and test_gui_stage7 7.18 (the dialog's result is the far
  end and the way).
- 7.20 Scales: start with one, and grow both ways. Patch: step-7.20.part-1.patch then
  step-7.20.part-2.patch (75 KB, split by file; apply both in order). Tests: 312 passed
  (311 + 9 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-77 A new map has one Scale, "Base". A map file without "scales" (Stages 1
  to 6 with the default three, and version 1 maps) opens with Stage 6's World, Region and
  Local, so those maps don't change; a new map always writes "scales", so it doesn't
  open with three. S7-78 Scales are numbered from the base: 0 is the base (it holds the
  grid), larger Scales are -1, -2..., smaller ones 1, 2.... Adding a larger Scale renumbers
  nothing, so no hex, link or undo step moves. In the file, "base_scale" is the base's
  place in "scales" (top first, written only when not 0) and a sheet's "scale" can be
  negative. S7-79 Add larger and Add smaller open one dialog with the name and the size
  (5 to start). The name suggested is the next step from the end Scale it joins on the
  ladder World, Continent, Kingdom, Region, Local, Town, Street, Building, Room (else
  Region going up, Local going down), never a name in use. A new top Scale's size is
  stored on the old top (how many of its hexes fit across one new big hex). S7-80
  Adding a larger Scale gives each hex of the old top Scale with paint or tags both "own"
  flags (paint and tags), so it keeps all it shows; hexes with only a name, notes or icons
  follow the new big hex. One undo step takes the Scale and the flags away. S7-81 Remove
  largest and Remove smallest take the end Scale away with its hexes on every Level
  (asking when it has any; undoable), and the links at that Scale; the base stays, so
  the button for an end that is the base is greyed. S7-82 Sizes: the top Scale has none.
  A Scale below the base can change size while it and the Scales below are empty, as
  before; the base or a Scale above it while every Scale above it is empty (the base's
  own hexes never move). S7-83 The base and the Scales above it are shown whole; Scales
  below the base are still seen by diving. Clicking a whole Scale in the Scales list shows
  it: going up lands as B does, going down fits the view to the selected hex's small
  hexes (or the whole Scale with nothing selected), without Stage 6's wider margin. A
  smaller Scale in the list still says to Alt+click. Alt+click on a larger Scale shows the
  next Scale down whole, fitted to the clicked hex's small hexes. B goes up one Scale and
  selects the big hex holding the selected hex (or the one dived into); on the top Scale
  it says "Already on the top Scale". The breadcrumb shows on every Scale but the top: the
  whole Scales by name, then the dived ones with their big hex. The status bar and the
  title name the Scale on any but the top, and an export of a whole Scale that isn't the
  top suggests its name. S7-84 A larger Scale's hexes are worked out from the base grid
  (a big hex is there when any of its small hexes is) and cached. Painting within reach
  of a larger Scale's edge grows the base grid so the big hexes near the painted one have
  all their small hexes: a rectangle grows as a rectangle, other shapes add hexes, up to
  the grid limit, as auto-expand does. S7-85 Flipping the base grid's orientation keeps
  each big hex over its place: it follows its centre hex (the small hex in its middle,
  down to the base).
  Changes: S6-19 (new maps get one Scale; older maps keep three), S6-24 (the grid and
  auto-expand belong to the base Scale; a grid change made on another Scale goes to the
  base first; flipping keeps larger Scales' hexes in place too), S6-25 (Scales are added
  and removed at either end, never the base; the size rule in S7-82), S6-26 ("scales" is
  written for every new map; "base_scale" and negative sheet numbers), S6-28 (the
  breadcrumb shows on every Scale but the top and lists whole Scales without a hex),
  S6-29 (going down to a whole Scale fits the big hex's small hexes, no wider margin),
  S6-30 (the Scales list adds Add larger and Remove largest; any whole Scale can be
  clicked).
  Tests changed: tests/helpers.py gets `three_scales(doc)` (Stage 6's World, Region and
  Local) for tests of the old behaviour; test_scales (`world()` uses it; the new-map test
  is now `test_maps_from_stage_6_have_three_scales`), test_stage7 (seven tests that dive),
  test_gui_stage6 (`fresh_map` uses it; Add smaller answers the new dialog),
  test_gui_stage7 7.09.
- 7.21 Scales: the "shared rows" fit. Patch: step-7.21.part-1.patch then
  step-7.21.part-2.patch (76 KB, split by file). Tests: 323 passed (322 + 9 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S7-86 A pair of Scales' fit is kept on the smaller Scale, as its size is
  ("fit": "shared" in the file, written only for shared rows; older Scales are One owner).
  The Scales list reads "5 across, shared rows". The Add dialogs start with the fit chosen
  last (setting `scale_fit`), One owner the first time, since the user likes how Scales
  work today. S7-87 Big hexes keep their own axial coordinates with the same origin as
  the small ones. With small hexes pointy-top, big hex (q, r) is centred on small hex
  (R(q - r), R(q + 2r)); flat-top, on (R(2q + r), R(r - q)) (hexmath, tested both ways). A
  small hex's first big hex is the one its centre falls in (nudged off borders as Stage 6
  does), and the first big hexes tile the map; it is the one used where one big hex is
  needed (B, the hex dived into, the breadcrumb, the selection after going up). S7-88
  Size... opens "Scale size and fit" (the size and the two fits), under S7-82's rule.
  Shared rows need an odd size: the box steps by 2 and turns an even size into the next
  odd one (so does opening a hand-edited file). S7-89 A shared hex without paint of its
  own, whose big hexes show different paints, is drawn in pieces cut along the big hexes'
  borders, inside the gap, each in that big hex's paint mixed through the stack (a big
  hex without paint leaves its piece blank; a photo shows its average color). Where one
  color stands for the hex (other Levels in the stack, the Link dialog's map), it is
  the first big hex's paint that has one. It takes the hand tags all its big hexes
  show and the color tags all their swatches give; a big hex off the map doesn't count.
  S7-90 A hex one Scale down (or deeper) inside a split hex takes the paint of the piece
  its centre lies in. S7-91 A shared hex says so: "Shared by 2 Kingdom hexes" in the
  status bar's hover line, the hover window, the Showcase card and Hex details' readout;
  its paint source reads "from its Kingdom hexes"; inherited tags still say "from Kingdom".
  S7-92 Each Scale has its own orientation (`doc.pointy` is the one on screen): the map,
  coordinate labels and readouts (offset coordinates use it), the Link dialog, the
  editors and export follow it. The Grid section's Orientation stays the base grid's; the
  status bar names the orientation on screen. S7-93 A larger Scale has every big hex that
  holds a small hex of the Scale below, so with shared rows it also has the edge big
  hexes that share only a row with the map. S7-94 Flipping the base grid's orientation:
  below the base, each small hex keeps its place in its first big hex; above it, big hexes
  are placed one by one where their centre hex went, and one whose place is taken goes to
  the nearest free hex, so none is lost. This replaces S7-85, which could put two big
  hexes in one place (with either fit) and lose one. S7-95 PNG export draws split hexes in
  pieces too (an Air or Void piece in the background color).
  Changes: S6-20 (with shared rows a small hex belongs to two or three big hexes), S6-22
  (what a shared hex inherits), S6-24 and S7-85 (the flip, S7-94), S6-25 (Size... also
  sets the fit; shared rows take odd sizes), S6-34 (the "Shared by" line).
  Tests changed: test_gui_stage6 and test_gui_stage7 7.20 (the Scale dialog also answers
  the fit).
- 7.22 Diving: hide the big hexes around. Patch: step-7.22.patch. Tests: 326 passed (325
  + 9 skipped without Pillow; 3.9 and 3.12).
  Choices: S7-96 Below the base, the sheet still holds the big hex dived into and the six
  around it, so rules see them and their data stays. What is shown is the dived hex's own
  small hexes (`doc.view_set`), and that is also what can be clicked, selected, found
  (Find), counted (the Tags panel and the status bar), filled (Fill stops at its edge),
  cleared (Clear Paint) and exported; the Link dialog's map and the hex editor's hexes
  around follow it. The view fits it with the base Scale's margin. S7-97 "Show the big
  hexes around" is in a small fold, "Advanced", under the Scales buttons and note in the
  Layers section. The fold starts closed; while the option is on its header reads
  "Advanced    big hexes around shown". The option is the setting `show_around` (off). On,
  it is Stage 6's view: the six around dimmed and editable, the wider margin, and Find,
  counts, Fill, Clear Paint and export cover them too.
  Changes: S6-21 and S6-29 (only with the option on), S6-39 (export includes the six
  around only when they are shown); the Stage 6 known issue that Find, counts and Clear
  Paint covered the six around holds only with the option on.
  Tests changed: test_gui_stage6 (`fresh_map` turns the option on, for Stage 6's view).
- 7.23 Elevation. Patch: step-7.23.patch. Tests: 334 passed (333 + 10 skipped without
  Pillow; 3.9 and 3.12).
  Choices: S7-98 A tag's elevation is a whole number (negatives allowed) or blank, stored
  as "elevation" only when set. It counts while the tag's Advanced switch is on; a tag
  without one, or switched off, takes the nearest ancestor's that has one switched on, as
  movement does. The tag editor's Advanced section has an Elevation box under Movement,
  with a line saying what the tag comes to ("Comes to 0, from the parent."). S7-99
  `doc.elevation(h)` is the highest elevation among the hex's own tags (by hand or from
  its big hex, from its color, kept, and from rules), None when none has one; a tag's
  ancestors don't count on their own, so a child's lower value wins over its parent's.
  S7-100 New libraries start with ocean 0, beach 0, coast 0, hills 1 and mountain 2,
  switched on. Existing libraries get the same from a second part of the one-time update
  ("stage7-elevations" in `library_updates`), which skips renamed tags and ones that have
  an elevation. Side effect: an old library's ocean or mountain color, switched off by
  7.03's part, shows again on unpainted hexes with those tags; clearing the color in the
  tag editor removes it. S7-101 Rules: an elevation condition with is / is not / is at
  least / is at most / is set ("elevation is at least 1" in text; NOT only before "is");
  a hex with no elevation "is not" any number and is never at least or at most one. The
  builder has "Elevation" in the condition menu, then the test and a number box. The loop
  warning counts a rule that tests elevation as depending on every rule whose tag has an
  elevation. S7-102 View > Elevation Shading, off at start and not remembered (as the
  other View switches): a hex with an elevation keeps its hue and saturation and takes a
  lightness set by its height (30% at 0, 9% more per level, from 6% to 94%), so a height
  looks the same on every map; hexes without one are drawn as usual. It works in every
  mode and on every Scale; with other Levels shown it shades the mixed color by the
  working Level's elevation; Void stays bare; a shaded hex shows a photo as its average
  color; split shared hexes shade each piece. Export saves the shading as shown. S7-103
  (follows 7.22) The Advanced fold's arrow is drawn like the section headers' arrows (a
  text arrow didn't show in every font).
  Changes: S7-6 (the starter tags with an elevation have the switch on), S7-11 (the update
  has a second part), S7-97 (the fold's arrow).
  Tests changed: test_tags (those five starter tags are switched on, with elevations),
  test_stage7 LibraryUpdateTest (the update's two parts), test_gui_stage7 7.11 (the fake
  tag dialog answers an elevation) and 7.22 (the fold's text).
- 7.24 Export dialog. Patch: step-7.24.patch. Tests: 339 passed (338 + 12 skipped without
  Pillow; 3.9 and 3.12).
  Choices: S7-104 File > Export Image... (Ctrl+E) opens an Export dialog
  (`hexmap/ui/export_dialog.py`) before the save box. Its first line says what the image
  is of ("Exports the Base Scale, whole." or "Exports Sky, Local: the Base hex (2, 1)
  and the six around it."). Its choices are remembered in settings.json ("export"), each
  checked when read; Elevation shading starts as the View menu has it and isn't
  remembered, like the other View switches. The choices apply in every mode. S7-105
  Format: PNG or JPEG, with JPEG quality 1 to 95 (90 to start; greyed out for PNG). A
  JPEG has the background color where a PNG is see-through. S7-106 Area: the whole map
  (with its 24-pixel margin, as before) or the visible area: the window's rectangle at
  the chosen hex size, with the hexes that touch it and no margin. S7-107 Levels: "As
  shown" (to start with) mixes the Levels as on screen (eyes and %), see-through only
  where the bare background shows (Void, or air with nothing under it); "This Level only"
  draws the working Level alone, Air and Void see-through and air not showing the Level
  below. Where something is mixed into a photo hex, the photo is left out and the mixed
  color drawn, as on screen. S7-108 Show: Lines between hexes (on), Coordinate labels
  (off), Icons (on, at full strength), Link markers (off; a link from before 7.18 draws
  its yellow ring as a hollow yellow circle) and Elevation shading. S7-109 Image size: by
  hex size (4 to 400 pixels, 30 to start) or by image width (64 to 20,000 pixels, 2,000 to
  start). The dialog shows "The image will be W × H pixels."; over 10 million pixels it
  says so and greys out Export (export draws at twice the size, so that is 40 million
  drawn). S7-110 EPS export is gone: Tk's PostScript has no photos, no Level stack and none
  of these choices, and "The visible area" covers what it was for.
  Changes: S4-22 (Annotate no longer drops labels and gaps: the dialog decides), S6-12
  (the Levels shown export with "As shown"), S6-39 (the dialog picks the area and Levels;
  the hex size no longer follows the zoom), S7-67 (air shows the Levels below with "As
  shown"; a JPEG has the background color), S7-71 (link markers can be exported).
  README.md still mentions EPS export until the Stage 7 README (after 7.28).
  Tests changed: test_gui_stage7 7.16 (`renderer.covered`, no longer private).
- 7.25 Floating panels. Patch: step-7.25.patch. Tests: 343 passed (342 + 12 skipped without
  Pillow; 3.9 and 3.12).
  Choices: S7-111 The shared piece is `hexmap/ui/floating.py`: a `Spot` (the distance from
  the nearer side and edge of the map, so a panel keeps to its corner when the window
  changes size and grows away from it; always kept inside), used by the hover window and
  by `Floater`, a frame placed over the map canvas (not a window of its own, so it stays
  on top in full screen everywhere, as Stage 4's column did). A Floater's header looks
  like the hover window's: name, grip, and buttons at the right (close; stash in 7.27);
  the whole header but its buttons drags it. S7-112 Each panel has one place for Annotate
  and Showcase (the Find bar and the Level and Scale bar are the same in both), kept in
  settings.json as "floating" (find, card, details, levels) when it is dropped; the
  hover window keeps "hover_position", which now also has a "side" (old ones read as from
  the left). S7-113 Default places as before: the Find bar at the top right, Showcase's
  card or Annotate's details below it while both are at their default places, the Level
  and Scale bar at the bottom centre. The Find bar's and the card's x moved into their
  headers; the card's header reads "Hex details". The Level and Scale bar has a slim
  grip at its left instead of a header, so it stays one row. S7-114 Annotate's details
  panel reaches from its top down to the map's bottom margin (at least 220 pixels tall,
  so it can be dragged down that far); Fit keeps clear of it while it is in the right
  half of the map, and uses the whole width when it is in the left half. S7-115
  Annotate's toolbar already floated this way (dragged by its grip, kept inside,
  remembered) and keeps its own code and setting. S7-116 Showcase gets nothing new: the
  Find bar and the card show only when opened, as before.
  Changes: S4-10 (the card's x is in its header, and the card can be dragged), S4-11 (the
  Find bar floats on its own), S4-20 (the details panel can be dragged; Fit keeps clear of
  it only in the right half), S6-18 and S6-31 (the bar can be dragged).
  Tests changed: test_gui_stage4 test_6 (the details panel is its own floating panel).
- 7.26 Reorder the left panel's sections. Patch: step-7.26.patch. Tests: 345 passed (344 + 12
  skipped without Pillow; 3.9 and 3.12).
  Choices: S7-117 A section is dragged by its header (arrow and title), with 7.12's drop
  line and 5-pixel threshold; dragging past the panel's top or bottom scrolls it. A click
  that doesn't move still folds it, so folding now happens on the release instead of the
  press (in the tag editor's Advanced section too). S7-118 The order is kept as section
  titles in settings.json ("section_order"), saved when a section is dropped and at quit;
  unknown titles are dropped, and a section the saved order lacks keeps its own place.
  S7-119 Each section's widgets now sit in a frame of their own, made in the main
  window's body and packed into the panel (Tk can't move a widget to another parent), so
  7.27 and 7.28 can take a section out of the panel; the wheel over a section still
  scrolls the panel.
- 7.27 Stash. Patch: step-7.27.patch. Tests: 346 passed (345 + 12 skipped without Pillow;
  3.9 and 3.12).
  Choices: S7-120 These can be stashed: the hover window, each left-panel section, Hex
  details, the Find bar, Showcase's card and the Level and Scale bar (not Annotate's
  toolbar: it holds the tools, and folds instead). Each has a stash button (a bar with an
  arrow up to it) at the right of its header, left of any close button; the hover
  window's sits left of its grip. S7-121 Hex details is one panel to stash: Paint's
  right panel (strip and all) and Annotate's floating panel go and come back together;
  View > Right Panel and Annotate's Details button bring it back too. Ctrl+F brings back
  a stashed Find bar (and in Paint the Find section), since asking for Find means
  wanting it. S7-122 The hover window is stashed exactly while it is hidden: View >
  Hover Window (and its key) stash and unstash it, so a hidden hover window always has
  its button; a saved "hover_visible" off reads as stashed. S7-123 The buttons are
  24-pixel squares with a drawn symbol (Layers: stacked diamonds; Grid: a hex with its
  edges; View: an eye; Overlays: a hex in a ring; Tags: a tag; Tag priority: shortening
  bars; Icons: a star; Find: a magnifier; Hex details and the card: a card with lines;
  hover window: a small window; Levels and Scales: up and down arrows) and the tooltip
  "<name> (stashed): click to bring it back"; the newest comes last, eight to a row.
  S7-124 Where they are: in Paint, a row at the top of the left panel, above the part
  that scrolls; while the panel is folded, down its strip (which widens to fit). In
  Annotate and Showcase, a small "Stashed" tray floating over the map (a 7.25 panel with
  a grip at its left; at first at the top left, below Annotate's toolbar; its place
  remembered as "stash"), shown only while one of that mode's panels is stashed. Each
  mode shows only its own panels' buttons (Paint: hover window, sections, Hex details;
  Annotate: hover window, Hex details, Find, Levels and Scales; Showcase: hover window,
  Find, the card, Levels and Scales), so Showcase stays clean. S7-125 What is stashed is
  kept in settings.json ("stashed", oldest first); stashing says in the status bar (in
  Annotate and Showcase, the note) where the button went. S7-126 (follows 7.26) Ctrl+F in
  Paint scrolls the left panel to the Find section wherever it now is, not to the bottom.
  Changes: S1-24 (hiding the hover window stashes it, with a button to bring it back),
  S4-10, S4-11, S4-20, S6-18 and S6-31 (the card, the Find bar, the details panel and the
  Level and Scale bar can be stashed).
- 7.28 Pop-out section windows. Patch: step-7.28.patch. Tests: 347 passed (346 + 12 skipped
  without Pillow; 3.9 and 3.12).
  Choices: S7-127 Each left-panel section and the Hex details panel has a pop-out button
  (a box with an arrow leaving it) beside its stash button. A pop-out first floats over
  the map, as wide as its panel, at the top left (later ones cascade); its header has
  the panel's name, the grip and three buttons: the kind switch (a window symbol: "make
  it a separate window"; as a window, a small-panel symbol: "float it over the map"),
  stash and close. S7-128 Floating, it behaves as the 7.25 panels do, and a corner at
  its bottom right sizes it (at least 160 by 100 pixels); a section shows its body
  without its own header (the pop-out's has its name), even if it was folded. Hex details
  pops out the whole right panel (without its strip) and reaches down the map until it is
  sized by hand. S7-129 A separate window is the same frame made a window by Tk's `wm
  manage` (and back with `wm forget`): the system's title bar moves it, anywhere and onto
  another monitor; it starts as big as the panel, near the main window's top left; its
  close button puts the panel back. Where Tk can't do this, the pop-out stays floating
  and the status bar says so. Ctrl shortcuts (save, undo...) work in it, as in the
  details window. S7-130 Closing a pop-out puts it back in its panel at its place in the
  order, folded or open as it was; View > Right Panel puts Hex details back too. Stashing
  a pop-out hides it and its button brings it back out where it was. S7-131 Pop-outs are
  Paint's, like the panels they come from: Annotate and Showcase hide them (Showcase
  stays clean), and Paint shows them again. S7-132 Remembered: settings.json "popouts"
  (kind and the window's geometry, for those out) and "floating" (place and size over the
  map, as "popout:<panel>"); pop-outs open again when the app starts. S7-133 (follows
  7.25) Every floating panel is placed again when the map changes size, so the Level and
  Scale bar and the stash tray keep to their corner too; their size is read after
  pending layout, so a panel shown at start-up isn't placed in a map of size 1.
  Changes: S7-111 (a Floater can wrap a panel's own frame), S7-126 (Ctrl+F with Find
  popped out focuses it there).

## Checkpoint 7.08 (the user said "onward to the next checkpoint" on 2026-11-11)
`hexmap-7.08.zip` sent; tests 266 passed (265 + 8 skipped without Pillow) on 3.9 and 3.12.
Screenshots 01 to 07 in `ai-docs/screenshots/stage-7/` (start-up and readout, tag editor
Advanced, palette editor tags, color tags in details and hover, hex editor, swatch editor,
position preset). The try-this list (9 items: copy user_data, defaults, Advanced switch,
lava swatch tags, palette tags, swatch editor, hex editor, position presets, old maps)
went to the user in the reply.

## Checkpoint 7.15 (the user said "onward to the next checkpoint!" on 2026-11-11)
Zip: `hexmap-7.15.zip` (the folder with screenshots 01 to 14; no `.git`). Tests on Python
3.9 and 3.12, with and without Pillow: 288 passed (287 + 8 skipped without Pillow); the
unpacked zip passes too and starts with `main.py`.

New screenshots (`ai-docs/screenshots/stage-7/`, in the zip, not in the patches):
- 08-erase-ctrl-alt-hover-and-hint.png: Erase with Ctrl+Alt held (white outline), hint
- 09-hex-details-tag-buttons.png: New / Child / Rename / Edit / Move / Delete by the tags
- 10-details-popup-scrolls-close-pinned.png: a short pop-up with its scrollbar and Close
- 11-drag-tag-priority.png: a priority row being dragged, the blue line where it lands
- 12-shortcuts-tag-brush-keys.png: the "Tag brush tool" group in Edit > Shortcuts...
- 13-rules-advanced-mode.png: a rule as text with an error on line 8, "not committed yet"
- 14-placeholder-live-example.png: the selected hex and a test hex with their names

Try this (sent to the user in the reply too):
1. Erase (E): click erases paint. Hold Shift for the hex's own icons, Ctrl for its tags,
   Shift+Ctrl for both, Alt for paint, tags and icons (name and notes stay), Ctrl+Alt for
   everything. The hover outline changes color as you hold the keys. With Erase, Alt+click
   no longer dives into a hex; with the other tools it still does.
2. Paint (W) or Fill (R): Shift + mouse wheel over the map steps through the palette; the
   status bar names each color and the strip scrolls to it.
3. Tag brush (T): Shift+W and Shift+S move up and down the tag tree, Shift+A and Shift+D
   close and open branches; the brush tag follows. Edit > Shortcuts... lists them under
   "Tag brush tool", where you can change them.
4. Select a hex: next to its tags in Hex details are New..., Child..., Rename..., Edit...,
   Move... and Delete... (also on right-click). New... can put the tag on the hex at once.
5. Press "Open in window" and make that window short: it scrolls, and Close stays put.
6. Drag a row in the Tag priority list, and a Level in the Layers list (the Surface too):
   a blue line shows where it lands. Ctrl+Z undoes each drag.
7. Edit > Auto-tag Rules...: change a rule. The map shows it, and the bottom says it isn't
   committed yet. Close asks "Commit these changes?"; No puts everything back. Apply
   commits without closing.
8. In that window tick "Advanced mode?": the rule shows as text. Change it, break a line on
   purpose to see the errors, then untick to go back. Help > Auto-tag Rule Syntax explains
   the format.
9. Edit > Placeholder Names...: the Live example shows the selected hex and its name;
   click other hexes on the map, then tick tags on the test hex.

## Checkpoint 7.19 (the user said "onward to the next checkpoint!" on 2026-11-11)
Zip: `hexmap-7.19.zip` (the folder with screenshots 01 to 20; no `.git`). Tests on Python
3.9 and 3.12, with and without Pillow: 303 passed (302 + 9 skipped without Pillow); the
unpacked zip passes too and starts with `main.py`.

New screenshots (`ai-docs/screenshots/stage-7/`, in the zip, not in the patches):
- 15-levels-eyes-opacity-stack.png: three Levels shown at 40%, 80% (working) and 60%
- 16-air-and-void.png: a sky island with Air round it showing the Level below, a Void pit
- 17-link-markers-one-way.png: markers, a hollow incoming one, "Linked from" in Hex
  details and the hover window, and an old yellow ring
- 18-link-dialog-basic.png: the simplified map, a hex chosen, one-way ticked
- 19-link-dialog-advanced.png: the one box in offset coordinates
- 20-default-link-marker.png: the default marker with "Random hues"

Try this (sent to the user in the reply too):
1. In Layers, click Add below and paint a few hexes on the new Level. Click the Surface's
   eye (left of its name): it shows over your new Level at 50%. Drag its % left or right,
   or click the % to type a number. The bold row is the Level you work on; lower its %
   to see the Levels under it.
2. Press G: the other Levels hide; press G again and they come back. With none shown, G
   shows the Level just below. In Annotate and Showcase the bottom bar's "Show other
   Levels" box does the same. Eyes and % are saved with the map, but changing them
   doesn't ask you to save.
3. Air and Void are the first two swatches of every palette. On a Level above another,
   paint Air round an island: the Level below shows through, faded; open its eye and it
   shows at its own %. Void is a hole. Hovering names them in the status bar and the
   hover window. A PNG export leaves them see-through.
4. Select a hex, then Hex details > Links > Link...: a small map of the chosen Level
   (this one too). Drag it, scroll to zoom, click a hex. Tick "One-way link?" and pick
   which way it goes.
5. Each link has a marker in its own color on both hexes. At the receiving end of a
   one-way link the marker is hollow, the line reads "Linked from ...", Go is greyed out,
   and the hover window's line can't be clicked.
6. Marker... changes a link's shape and color (both ends); Default marker... sets what new
   links get ("Random hues" is on to start with).
7. In the Link dialog, tick "Advanced view" to type the hex as one pair, like "3, -1", in
   the coordinates the View section uses (Axial, Cube or Offset). The dialog remembers the
   view.
8. Open a Stage 6 map with links: they keep the yellow ring until you pick a marker.

## Checkpoint 7.24 (the user said "onward to the next checkpoint!" on 2026-11-11)
Zip: `hexmap-7.24.zip` (the folder with screenshots 01 to 28; no `.git`). Tests on Python
3.9 and 3.12, with and without Pillow: 339 passed (338 + 12 skipped without Pillow); the
unpacked zip passes too and starts with `main.py`.

New screenshots (`ai-docs/screenshots/stage-7/`, in the zip, not in the patches):
- 21-kingdom-scale-whole.png: a larger Kingdom Scale shown whole over the Base map
- 22-shared-rows-split-hexes.png: shared rows, hexes split between big hexes, "Shared by"
- 23-scale-dialog-fit.png: the "Scale size and fit" dialog with its two fits
- 24-dive-hides-around.png: a dive showing only the big hex's small hexes, and the
  Advanced fold
- 25-tag-editor-elevation.png: the Elevation box under Movement, "Comes to ..."
- 26-elevation-shading.png: View > Elevation Shading on a map of hills and mountains
- 27-rule-elevation.png: a rule with "Elevation is at least 1"
- 28-export-dialog.png: the Export dialog

Try this (sent to the user in the reply too):
1. Start a new map: it has one Scale, Base. In Layers, under Scales, click Add larger,
   call it Kingdom and keep the size and "One owner". Press B: the Kingdom map is shown
   whole, each big hex over a patch of Base hexes. Alt+click a Kingdom hex to go back
   down to its Base hexes.
2. Add another larger Scale with "Shared rows" as its fit (odd sizes only). Its hexes are
   turned and share their edge rows with their neighbors. Paint two neighboring big
   hexes different colors, then go down a Scale: the hexes on the shared row are drawn
   split, and the status bar, hover window and Hex details say "Shared by 2 ... hexes".
3. Select a Scale in Layers and click Size...: the "Scale size and fit" dialog changes the
   size and the fit; paint and tags stay.
4. Click Add smaller, then Alt+click a Base hex: you see only that hex's small hexes now.
   To see the six big hexes around it too, as before, open the Advanced fold at the
   bottom of the Layers section and tick "Show the big hexes around".
5. Open the tag editor for Hills: under Advanced, Elevation is under Movement (Hills 1,
   Mountain 2, Ocean, Beach and Coast 0). A child with an empty box takes its parent's;
   the line under it says what it comes to.
6. View > Elevation Shading: hexes with an elevation get darker or lighter by height and
   keep their hue. It works in every mode and on every Scale.
7. Edit > Auto-tag Rules...: add a condition, pick Elevation, then "is at least" and 1 to
   tag the high ground. In Advanced mode it reads "elevation is at least 1".
8. Ctrl+E opens the Export dialog: PNG or JPEG, the whole map or the visible area, the
   Levels as shown or this Level only, what to draw, and the size by hex or by width.
   The last line gives the size in pixels; past 10 million Export greys out. Your choices
   are there next time.
9. Open a Stage 6 map: its Scales, paint, tags and links are all there. Diving hides the
   hexes around until you tick the option in step 4.

## Hand-back (2026-11-12)
- The user said "try again and skip all checkpoints", so the final checkpoint after 7.28
  didn't wait.
- `hexmap-stage7.zip` (154 files, 1.4 MB): the whole folder with 33 screenshots in
  `ai-docs/screenshots/stage-7/` (29 to 33 new for 7.25 to 7.28). Unpacked, it passes 347
  tests with Pillow (346 + 12 skipped without) on Python 3.9 and 3.12, and starts with
  `main.py`.
- In the folder and the project: `ai-docs/handoffs/stage-7-handoff.md` (`claude/stage-7-handoff.md`),
  `DECISIONS_TO_REVIEW.md` (`claude/decisions-to-review.md`: S1 to S5 noted as reviewed,
  40 earlier items marked "Stage 7:", S7-1 to S7-133 added), and the rewritten `README.md`
  (the "tag colors always cover hand paint" passage is gone).
- The full bundle in `claude/hexmap-stage7/`: `how-to-unpack.md` and `part-01.txt` to
  `part-10.txt` (55 edits to Stage 6 files, 20 files written, a manifest of 94 files),
  checked by rebuilding from the Stage 6 base and comparing with the zip.
- Performance (`dev-tools/perf7.py`, next to Stage 6's `perf6.py` on the same machine):
  panning and painting stay where Stage 6 had them; a fitted redraw of 10,000 hexes is
  150 ms against 131; a tag's first use on that map is 87 ms against 31 (a known issue).
- Commits: the steps end at `1ead2d5` (7.28); `bf8874c` adds the hand-back documents and
  `dev-tools/perf7.py`.

## Next
- Nothing for Stage 7. A Stage 8 starts from `hexmap-stage7.zip` or the bundle above.

## Notes for the next chat
- The project's packed Stage 4 to 6 parts come back from project reads as chat text and
  can't be saved as files without retyping them. This chat copied the code from the
  user's `C:\Users\jpaul\Downloads\hexmap-stage6` folder instead (read-only access, granted
  for that one folder). Only `user_data/*.json` there had changed since unzipping.
- Tests: plain `xvfb-run -a` (the default screen). With `-screen 0 1366x768x24`, one
  Stage 4 focus test (Tab inside the details window) fails. A GUI test that fails makes
  the later GUI classes error in setUpClass ("image pyimageN doesn't exist"); fix the
  first failure and the rest come back.
- Keep `__pycache__/` out of commits (`.git/info/exclude`), so patches stay small. The
  Stage 7 screenshots are excluded the same way (`/ai-docs/screenshots/stage-7/`): they ship
  in the checkpoint zips; retake them with `dev-tools/shot.py` if needed.
- Saving a patch with project_write needs the file read whole first, and one read stops
  near 55 KB: patches from 7.04 use one line of context (`git diff --binary -U1`); a
  bigger one would be split into `part-N` files.
- New test files: `tests/test_stage7.py` (unit, a class per step) and
  `tests/test_gui_stage7.py` (one GUI test per step, in order).
- The user's latest word (2026-11-11): stop at the checkpoints (7.08, 7.15, 7.19, 7.24)
  and wait, as the brief says. After 7.08: "onward to the next checkpoint" (7.15). After
  7.15: "onward to the next checkpoint!" (7.19). After 7.19: "onward to the next
  checkpoint!" (7.24). After 7.24: "onward to the next checkpoint!" (7.28, the last).
  2026-11-12: "try again and skip all checkpoints": the hand-back was finished without
  stopping.
- step-7.16.patch is 54.5 KB, just under the one-read limit: split bigger patches. A split
  patch is checked by applying its parts to the commit before it (`git worktree add`) and
  comparing with `git diff --cached --stat` against the step's commit.
- Scale numbers (7.20): `doc.top_scale` is negative or 0, `doc.bottom_scale` 0 or more;
  `doc.scale_of(k)`, `doc.has_scale(k)`, `doc.has_above()` (the Scale on screen inherits);
  `sheet_key(level, k, focus)` keeps the focus only for k > 0. Old-behaviour tests use
  `helpers.three_scales(doc)`.
- Fits (7.21): `doc.owners(k, h)` (first one first), `doc.owner`, `doc.patch(k, big)`,
  `doc.centre_of(k, big)`, `doc.owners_on_map`, `doc.scale_pointy(k)`, `doc.hex_point`;
  inheritance is `_from_above` / `_look` (memo `sheet.looks_above`) returning `Inherit`.
  `/home/claude/splitpatch.py NN` (in the dev workspace) splits and checks big patches.
- Export (7.24): `hexmap/export_area.py` (no tkinter or Pillow) gives the area and size;
  `export_png` takes `mix` (the renderer's `shown_color` for "As shown") and `covered`;
  the dialog's GUI test answers the save box and message boxes itself.
- `/home/claude/run4.sh` (dev workspace) runs the suite on the four setups at once.
