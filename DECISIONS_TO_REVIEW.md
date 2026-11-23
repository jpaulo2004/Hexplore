# Decisions to review

Everything below was decided without asking you. Each item has an id, so you can
reply with something like "change S2-4: edits to all copies should keep each
icon's position" and I'll know exactly what to change. Items are grouped by the
stage that introduced them.

**Reviewed so far.** You reviewed S1 to S5. Items marked **Stage 7:** were changed by
Stage 7 (the S1 to S5 ones and the S6 ones), with the step that changed them. Stage 7
also replaced the Stage 1 rule that tag colors always cover hand paint: hand paint now
wins, and a tag's look shows only on hexes without paint (7.02, S7-9). Items marked
**Stage 8:** were changed by Stage 8, with its step and the S8 items that changed
them. The Stage 8 items are new, at the end.

## Stage 1: foundation and tags

**Tags and the library**
- **S1-1** The tag tree shows every library tag plus this map's own tags. A library tag becomes part of a map when you use it on a hex or choose "Add to this map"; the map file stores copies of those tags and their parents.
- **S1-2** "Add to this map" includes an unused library tag in the map (so the map carries it and it gets a priority slot); "Remove from this map" reverses that for unused tags.
- **S1-3** When a map's copy of a library tag differs from your library, your library's version wins. Keys the copy has that this version doesn't know are kept.
- **S1-4** Library tags that arrive with a map from another computer show in orange; "Add to my library" keeps them.
- **S1-5** New top-level tags go to the library by default. Library tags can only sit under library tags; map-only tags can sit under either.
- **S1-6** Library edits are saved to `user_data` straight away and also mark the open map as changed. "Don't Save" on the map does not undo them.
- **S1-7** Deleting a tag also deletes its child tags and removes them, with their field values, from hexes and from the library (other maps keep their copies). Undoable.
- **S1-8** A damaged tag library file is renamed, not overwritten, and the starter tags are loaded.

**Colors and assigning tags**
- **S1-9** The priority list belongs to each map. Newly added tags go to the top, children above their parents.
- **S1-10** Fill spreads over connected hexes that *show* the same color, so it stops at tag-colored areas. **Stage 8:** 8.07: Fill is no longer a tool: Shift+click with the Paintbrush fills from that hex (S8-21).
- **S1-11** Erase removes hand paint only, never tags. **Stage 7:** 7.09: Erase takes modifier keys: Shift for icons, Ctrl for tags, Alt for paint, tags and icons, Ctrl+Alt for everything; a plain click still erases paint only (S7-40 to S7-43).
- **S1-12** Brush Remove mode also removes the tag's children ("remove ocean" removes "warm ocean"). The details checklist only unticks the tag you click; implied parents show a dot.
- **S1-13** Shift+drag replaces the selection, Ctrl+Shift+drag adds. Multi-select gestures and double-click work with the Select tool.
- **S1-14** Selecting a tag in the tree makes it the brush tag but doesn't switch tools (press `5`).

**Hex details**
- **S1-15** Removing a tag from a hex keeps that tag's field values (hidden), so re-adding the tag restores them.
- **S1-16** With several hexes selected, only the fields they all share are shown.
- **S1-17** A yes/no field that was never set shows as "No".
- **S1-18** Numbers are typed plainly (1200 or 2.5); commas aren't accepted.
- **S1-19** Attachments are stored as typed: a full file path or a URL ("www." links open as https). Paths aren't relative to the map, so moving files breaks links.

**Files and display**
- **S1-20** Grid changes are not undoable but mark the map as changed. Hexes outside the grid keep their data and are saved; search ignores them.
- **S1-21** Old `.json` maps open as imports; Save asks for a new `.hexmap` name.
- **S1-22** Saving writes a temporary file and swaps it in; no backup copies.
- **S1-23** Undo keeps 300 steps and is cleared when you open or start a map.
- **S1-24** The hover window shows up to 4 tag paths, 5 field values, the first 150 characters of the notes, and axial plus offset coordinates. View > Hover Window hides it. **Stage 7:** 7.27: hiding the hover window stashes it, with a button to bring it back (S7-122). **Stage 8:** 8.03: the hover window can also dock at the top of the left panel as a section (S8-6 to S8-9).
- **S1-25** The original "Selected hex" box moved to the top of the right panel.
- **S1-26** View > Gaps Between Hexes was added, to try the gapless look Showcase mode uses.
- **S1-27** The Find tag filter matches hexes with *any* chosen tag; search text and the filter must both match; the results list shows up to 1,000 hexes.
- **S1-28** On macOS and Linux the manual Pillow command uses the Python name (for example `python3`) instead of `py`.

## Stage 2: icons and the icon editor

- **S2-1** Map icons are drawn as vector shapes by tkinter itself, so icons don't need Pillow. Pillow is still needed for PNG export (and photos in Stage 3). The brief said icon transforms would need Pillow; they don't.
- **S2-2** A hex shows one tag icon: the icon of its highest-priority tag that has one (ranked by the tag that supplies it, as with colors). Fill and icon are chosen separately, so a city icon can sit on a forest-colored hex. **Stage 7:** 7.02: a tag's icon shows only while the tag's Advanced switch is on.
- **S2-3** The tag icon is drawn underneath the hex's own icons. Labels stay on top of all icons; find and selection highlights sit above icons.
- **S2-4** "All copies" means icons placed from the same library icon (by stamp, drag, Add or Duplicate). An edit sets the changed values on every copy, including position, so copies stay identical.
- **S2-5** "All hexes with these tags" reaches copies on hexes that have any chosen tag (children count), plus the icon you are editing.
- **S2-6** "Unlink from copies" makes an icon independent. "Save as preset" links the icon to the new preset. **Stage 8:** 8.09: "Save as preset" is "Save to icon palette" (S8-32). 8.10: unlinking an icon from its copies also ends the tags its palette icon gives the hex (S8-39).
- **S2-7** Opacity on screen is simulated by mixing with the hex color underneath (Tk has no transparency); PNG export uses real transparency.
- **S2-8** Text icons can't be mirrored or clipped to the hex on screen, and are limited to 12 characters.
- **S2-9** Icons are hidden when hexes are smaller than 11 pixels across their radius, to keep large maps fast and readable.
- **S2-10** Icon positions and sizes are relative to the hex: X and Y in hex radii, scale 100% = an icon about half the hex's radius. Rotation is in degrees, clockwise.
- **S2-11** The Stamp tool places icons at the hex center by default (a checkbox switches to "where you click"). Dragging stamps one icon per hex; with free placement each click stamps once. Shift+click removes the top copy of the current stamp icon, or else the top icon.
- **S2-12** Dragging a thumbnail onto the map places the icon exactly where you let go. **Stage 8:** 8.09: the Icons panel's thumbnails gave way to the Icon Stamp's strip of the icon palette on show (S8-35, S8-36).
- **S2-13** Clicking a library icon switches to the Stamp tool, the way picking a color switches to Paint. **Stage 8:** 8.09: icons are dragged onto the map from the Icon Stamp's strip (S8-36).
- **S2-14** Your own icon presets are global (`user_data/icon_library.json`) and are not stored in map files; placed icons carry their full look, so maps don't need them. Saving, renaming and deleting presets is undoable. **Stage 8:** 8.09: presets became icon palettes; maps carry copies of the icon palettes they use (S8-30 to S8-34).
- **S2-15** The icon editor works on one hex at a time; "Edit icons" is disabled when several hexes are selected.
- **S2-16** A tag's icon is edited in the same editor in a single-icon mode, and takes effect when you press OK in the tag editor.
- **S2-17** The map file stays at version 2; icons are new keys that a Stage 1 build would keep untouched.
- **S2-18** The hex icon editor is not modal; only one is open at a time, and it closes when the grid changes or another map opens.

## Stage 3: palettes and photo fills

- **S3-1** The five built-in palettes can't be changed; "Duplicate" makes an editable copy. The Default palette is the original 12 colors. **Stage 7:** 7.01: four built-ins now. Colorblind-friendly became an importable file; Political / kingdoms is Political and Parchment / old map is Muted Terrain (S7-4, S7-20). **Stage 8:** 8.08: built-ins in order Terrain & Biomes (the default), Muted Terrain, Basic (the old Default), Political (S8-24).
- **S3-2** "Saved with each map" means: a map stores copies of the custom palettes used while it was open (picked in the dropdown, created or imported) and which palette was active. **Stage 7:** 7.04: a map's palette copies carry their swatches' tags.
- **S3-3** A palette that arrives with a map from another computer shows as "(this map only)"; "Keep in my palettes" adds it (and its photos) to your palettes. If you already have a palette with the same id, yours wins.
- **S3-4** Choosing a palette isn't an undo step and doesn't mark the map as changed. Editing palettes and swatches is undoable.
- **S3-5** Photos are converted to PNG, shrunk to at most 1024 pixels, and stored once by content (the file name comes from the content). They live in `user_data/photos/` and inside each map that uses them; photos a map no longer uses are dropped when it is saved. **Stage 8:** 8.15: imported images are stored the same way, under assets/images/ (S8-61).
- **S3-6** "Crop into each hex" scales the photo to cover the hex at 100%. "Tile across hexes" repeats it with a tile height of 2.5 hex radii at 100%, anchored to the map so neighbors join up. Repeats aren't mirrored or blended, so a photo that isn't seamless shows seams between repeats.
- **S3-7** In the editor, a photo's X and Y are in hex radii and its scale is a percentage. "All copies" for a photo means hexes painted with the same photo in the same mode. A photo that comes from a tag can only be adjusted on the tag, so the edit changes every hex with that tag.
- **S3-8** A tag's photo is used instead of its color. The photo's average color stands in for it in swatches, label colors, "Dim others", and when Pillow is missing.
- **S3-9** Adding a photo needs Pillow (the app offers to install it). Without Pillow, maps with photos still open and edit normally, showing average colors.
- **S3-10** On screen, photo edges are hard-edged for speed; PNG export is anti-aliased.
- **S3-11** Palettes import and export as `.hexpalette` files (a zip with the palette and its photos).
- **S3-12** Colors picked with "Custom..." aren't added to a palette automatically.
- **S3-13** The editor can't add a photo to a hex; photos are painted from a palette or come from a tag.
- **S3-14** On screen, each photo hex draws its own gap: the photo is inset by half the gap, with a band of the background color around it at least a pixel wide (for gaps under 2 pixels, the band reaches a little past the hex's edge). That keeps the gap visible next to any neighbor; next to a photo it can be up to half a pixel wider than between colored hexes. Where a moved or shrunk photo doesn't reach the hex's edge, the hex shows the photo's average color.

## Stage 4: Paint, Annotate and Showcase

**Switching**
- **S4-1** The app opens in the mode you last worked in, Paint or Annotate. It never opens in Showcase (that would start full screen); quitting from Showcase remembers the mode you entered it from. The mode is stored in `user_data/settings.json`, not in the map.
- **S4-2** Tab goes Paint, Annotate, Showcase, Paint; Shift+Tab goes the other way. F1, F2 and F3 jump to Paint, Annotate and Showcase. The menu bar has a **Mode** menu with the same three choices and "Next Mode".
- **S4-3** The 3-part switch sits at the far left of Paint's toolbar. Annotate's floating toolbar has no switch, to keep it small; there you use the Mode menu, Tab or the F keys.
- **S4-4** Ways out of Showcase: Esc, Tab, Shift+Tab, F1 and F2. The first Esc clears the selection (closing the details card); the next one goes back to the mode you came from. There is no on-screen button, so the map stays clean; a hint at the bottom says "Esc leaves" for six seconds on entry.
- **S4-5** Switching modes never changes the map: unsaved changes, the undo history, the selection and an active search all carry across. A brush stroke in progress when you switch is finished and kept as one undo step, and the next edit starts a new step.

**Tab while typing**
- **S4-6** In text boxes (entries, number boxes, dropdowns) Tab and Shift+Tab move to the next or previous control as before, and in a notes box Tab types a tab. Everywhere else in the main window (the map, lists, buttons, the tag tree) Tab switches modes and the focus goes to the map, never to another control.
- **S4-7** F1 to F3 switch modes from anywhere in the main window, text boxes included. Separate windows (the hex details pop-up, the icon editor, the palette manager, the tag editor and other dialogs) keep Tk's normal Tab and ignore F1 to F3.

**Showcase**
- **S4-8** Showcase hides the menu bar, toolbar, both side panels, the status bar, coordinate labels and the gaps between hexes. Photos are drawn edge to edge. The hover window and selection overlays (neighbors, line, range) stay.
- **S4-9** Messages that would go to the status bar (for example "Showcase is view-only") appear as a small note at the bottom center for a few seconds, in Annotate too.
- **S4-10** Click for full details: a read-only card at the top right with the name, coordinates, tags, field values, the attachment (with an Open button, since opening isn't an edit) and the notes in a scrollable box. Double-click shows the same card. With several hexes selected it shows the last one clicked and says how many are selected. The x closes it until you select again. **Stage 7:** 7.25 and 7.27: the card floats, is dragged by its header (where its x now is) and can be stashed.
- **S4-11** Search and highlight live in a floating **Find** bar at the top right (Ctrl+F): search box, Tags filter menu, "Dim others", Clear, match count, Prev/Next and a results list. Esc in the search box gives the keys back to the map. The same bar is used in Annotate. **Stage 7:** 7.01: Dim others starts on and a Highlight toggle was added. 7.25 and 7.27: the Find bar floats on its own and can be stashed.
- **S4-12** File commands (New, Open, Save, Save As, Export) are off in Showcase as well as editing, because file dialogs can open behind a full-screen window on some systems. Ctrl+S and the others show a note instead.
- **S4-13** Read-only is enforced in two layers. The document refuses every edit kind in Showcase before anything changes, whatever asked for it. On top of that the screen blocks the routes themselves: tool keys 2 to 6, editing tools behave as Select, undo/redo keys, double-click (opens the card), dropping icons, the details panel (hidden), menu items (no menu bar), and the windows that edit (the details pop-up, the icon editor and the palette manager close when you enter Showcase).
- **S4-14** Quitting from Showcase leaves full screen first, so the Save question appears over a normal window and the normal window size is remembered. Cancelling goes back to Showcase.

**Annotate**
- **S4-15** Annotate has the Showcase look (no labels, no gaps, no status bar, no side panels) but stays in a normal window with its menu bar, since you are editing and need Save.
- **S4-16** Annotate allows: Paint, Fill and Erase with any palette's swatches or a custom color; the tag brush and the details checklist for putting tags on hexes and taking them off; names, notes, field values, hex-only fields and attachments; and icons (Stamp, the icon editor, including a hex's own photo adjustment). Undo and redo cover these.
- **S4-17** Paint mode only: anything in the tag library (create, rename, recolor, delete, move, tag photos and icons, add to / remove from this map) and tag priority; editing palettes (choosing one is fine); saving, renaming and deleting icon presets; grid settings; and Clear Paint. Trying one shows "... is only available in Paint mode (F1)." Using a library tag on a hex for the first time is allowed (that adds it to the map, as in Paint). **Stage 8:** 8.09: icon palettes are Paint's too (S8-33).
- **S4-18** Undo in Annotate stops at a step Annotate couldn't have made (say, a tag rename done in Paint): the Undo button greys out and Ctrl+Z explains. Back in Paint it undoes as usual.
- **S4-19** The floating toolbar has the six tools, Undo, Redo, a **Details** toggle for the details panel, **Find**, and a fold button; the row below shows the current tool's options (palette dropdown and swatches; the brush tag and Add/Remove; the stamp icon and "At the hex center"). It starts at the top left of the map, moves by its grip, stays inside the window, and folds to one line. Its place, folded state and the Details toggle are remembered in `user_data/settings.json`.
- **S4-20** Annotate's hex details panel floats at the right, full height, with the same form as Paint's right panel. Fitting the map (F, Home) uses the area to its left. Double-click still opens the details pop-up window. Showcase's card and the Find bar don't make the map refit. **Stage 7:** 7.25: the panel can be dragged; Fit keeps clear of it only while it is in the right half of the map. 7.27: it is stashed together with Paint's Hex details.
- **S4-21** Coordinate labels and gaps are hidden in Annotate and Showcase whatever the View menu says; those View items are greyed there and come back as they were in Paint. `C` shows a note instead of toggling.
- **S4-22** Export Image from Annotate exports what you see: no labels and no gaps. From Paint it follows the View settings as before. **Stage 7:** 7.24: the Export dialog decides labels and gaps, in every mode.

**Full screen and layout**
- **S4-23** Full screen uses Tk's own full-screen switch on all three systems. On Linux, if the window manager ignores it, the window is sized to the screen by hand. Leaving puts back the window's size, position and maximized state, the panels as they were (folded panels stay folded), the toolbar, the status bar and the menu bar. On Linux the menu bar returns half a second later, after the window manager is done, or the window ends up taller.
- **S4-24** To fit the switch, Paint's toolbar lost its "Tool" caption and got slightly tighter padding and a narrower palette dropdown. It still fits at 1280 pixels wide.

## Stage 5: shortcuts, placeholder names, auto-expand, rules, movement, speed

**Shortcuts**
- **S5-1** Only the shortcuts you change are stored, in `user_data/settings.json` under `"shortcuts"` (command id to its list of keys). A command this version doesn't know is kept as it was, so a later version's changes survive. A key you gave a command wins over the same key in another command's defaults. **Stage 8:** 8.07 and 8.14: tools in the order Select, Paintbrush, Icon Stamp, Tag brush, Move, Erase on 1 to 6 (Q W S T V E); R is free (S8-22, S8-55).
- **S5-2** A command can have several keys. **Set...** replaces its first key and keeps the rest (so `2` keeps working when Paint gets a new letter); **Add...** adds one; **Clear** removes them all; **Reset** puts back that command's defaults, taking them back from any command you gave them to (the window says which); **Reset all to defaults** clears every change.
- **S5-3** When a key is taken, the window names the command that has it and offers **Swap** (that command gets the key you are replacing), **Move** (it just loses the key) or Cancel. Swap is offered only when there is a key to give back, so not for Add.
- **S5-4** Letters are read from the key and the Shift bit, never from the letter's case, so Caps Lock changes nothing. Shift+letter runs the letter's command unless Shift+letter has a command of its own. For punctuation, Shift is part of the key (`+` is Shift+`=` on many keyboards), so it isn't recorded. **Stage 7:** 7.10: with the Tag brush, Shift+W, A, S and D walk the tag tree (commands of their own).
- **S5-5** In text boxes only `Ctrl`/`Cmd` combinations (but not `Ctrl+Alt`, which is AltGr on Windows) and the F keys reach the shortcuts; letters, `Tab`, `Esc` and arrows do their usual job there (as S4-6 and S4-7).
- **S5-6** In the key-capture window, `Esc` cancels, so `Esc` can't be given to another command through Set. **Reset** gives "Clear selection" its `Esc` back.
- **S5-7** `Z`, `X`, `Page Up`, `Page Down`, `G` and `B` are left unbound for Stage 6. The Shortcuts window lists them and asks before you give one to a command.
- **S5-8** Left-hand panning is `Alt+W/A/S/D`, next to the arrow keys. Plain `W` and `S` are tools, and Shift+letter has to keep picking the tool (S5-4). On macOS, `Option`+letter types special characters on some layouts; give panning other keys there if it doesn't respond.
- **S5-9** Left-hand alternatives: `Ctrl+T` for New and `Ctrl+R` for Open (redo already had `Ctrl+Shift+Z`). Every default sits on the left except the standard `Ctrl+O`, `Ctrl+N`, `Ctrl+Y`, the arrows, `Home`, `+` and `-`.
- **S5-10** The hex details pop-up, icon editor, palette manager and rule builder pass on only the File, Undo, Redo and Find shortcuts, and only `Ctrl` ones, as before.
- **S5-11** Help > Controls is now a scrollable window built from the current shortcuts (it was a message box), so it can follow changes while it's open.
- **S5-12** The Shortcuts window also lists commands that have no key yet, so you can give them one: Previous mode, Hover window, Auto-expand canvas, Placeholder names, Auto-tag rules, Palettes and Shortcuts.
- **S5-13** Everything that names a tool key follows your changes: tool and Undo/Redo tooltips (in Paint's toolbar and Annotate's), menu accelerators (the first key), Help > Controls, the "Tag brush (T or 5)" title, the icons hint and the Showcase entry note. A few fixed messages still name the default key (see known issues).

**Placeholder names**
- **S5-14** A backslash makes the next character plain text, anywhere in a template: `\{ \} \| \: \\`. A category name with a colon is written `{north\:south:2}`.
- **S5-15** `{biome}` without a depth is an error that suggests `{biome:2}`; a depth must be a whole number from 1.
- **S5-16** An alternative's text has its spaces tidied (runs of spaces become one, ends trimmed). An alternative that comes out empty is skipped. An unknown category simply doesn't resolve when a map is used (say the tag was deleted later); the dialog won't save a template with one.
- **S5-17** Two tags in one category: for each branch the deepest tag counts (a hex tagged both ocean and cold ocean is one branch); then the one higher in the priority list wins. Tags missing from the list come after the ones in it, in tag-tree order. Today every tag in a map is in its list (S1-9), so this only matters for odd files.
- **S5-18** Title Case capitalizes the first letter of each word of the tag names, leaving the rest of the word alone ("USA" stays "USA") and leaving the template's plain text as typed.
- **S5-19** The default template is `{biome:3} | {biome:2} | Hex`. The brief's example `{biome:3} {biome:2} | ...` assumes depth 3 is "cold"; in the starter library depth 3 is "cold ocean", which would read "Cold Ocean Ocean".
- **S5-20** The default lives in `user_data/settings.json` (`"placeholder"`); a map's own template in `map.json` (`"placeholder"`). In the dialog, "All maps" changes the default (not undoable, like other settings) and removes this map's own template; "This map only" sets the map's (undoable). Paint only.
- **S5-21** Search matches a placeholder only when it came from tags, not a plain-text alternative or the "Hex" fallback, so searching "hex" doesn't list every empty hex.
- **S5-22** The Find results lists show placeholder names muted but not italic: a list box can't mix fonts. The "Hover over a hex" prompt is now italic too, since it uses the same muted title.

**Auto-expand**
- **S5-23** "Within one or two hexes of the edge" means the edge hex or the one next to it: for rectangles, the first two offset columns or rows on a side; for other shapes, two steps or fewer from a hex outside the grid.
- **S5-24** A rectangle grows 3 columns or rows on each side the hex is near (both at a corner), moving its origin when it grows left or up. Other shapes add the hexes around the stroke that bring the edge 3 hexes further out there: a bump on the side you paint, not a whole side.
- **S5-25** Removing a tag with the brush (Shift or Remove mode) and Shift+click with Stamp don't grow the map, since they don't paint anything.
- **S5-26** Expand maximum goes from 100 to 250 (`user_data/settings.json`, `"expand_maximum"`), and is also the top of the Columns and Rows boxes, so 250 x 250 can be made directly. A map bigger than the setting still opens and keeps its size. At the limit a stroke grows as far as it may, then says so once per stroke.
- **S5-27** Free-form chosen in the Shape dropdown keeps exactly the hexes the grid has. Columns, Rows and Radius are greyed and keep their last values for when you go back to a regular shape. Flipping the orientation of a free-form grid keeps each hex's column and row, as rectangles do.
- **S5-28** In the file, a rectangle's origin is written only when it isn't 0,0, and a free-form grid lists its hexes. A Stage 4 build can't open a free-form map (unknown shape) and ignores the origin of a grown rectangle.
- **S5-29** The grid itself now accepts up to 250 x 250 (it used to cut sizes to 100); the 100 default is applied by the app.

**Auto-tag rules**
- **S5-30** Grouping goes two levels: the rule's top group holds conditions and groups, and a group holds conditions. Each group is "all of", "any of", "none of" or "not all of", which gives AND, OR and NOT. The stored format and the evaluator take any depth, so deeper groups can come later.
- **S5-31** "All neighbors" counts only neighbors inside the grid; a hex with none fails it. "Don't have" applies to each neighbor ("all neighbors don't have ocean").
- **S5-32** Field conditions compare numbers as numbers and text without regard to capitals; "contains" looks for the text inside. A value counts only while the field applies to the hex (a tag of it, rule tags included, defines it), since S1-15 keeps hidden values.
- **S5-33** Rules are checked from the current state: an edit re-checks the hex and its neighbors, and keeps going while results change. A hex checked more than 12 times in one update is left as the last pass had it, and the rule builder says how many hexes didn't settle. A rule change, a change to the tag tree, opening a map, a Grid-section change or a grid that shrank re-check everything from scratch.
- **S5-34** Loops are found between rules (a rule's tag, or one of its ancestors, in another rule's conditions). The builder marks them and says whether the loop goes through "doesn't have" or NOT, which can keep flipping, or only adds tags, which settles.
- **S5-35** Keep and Block are stored per hex (`"keep"` and `"block"` in a hex's data). A kept tag stays even if its rule stops matching or is deleted; a hex can't both keep and block a tag. They are set by right-clicking a rule tag in the details checklist (Ctrl+click or the second button on macOS). **Stage 7:** 7.04: Block also covers the tags a hex's color adds.
- **S5-36** Ticking a rule tag in the checklist adds it by hand (hand wins and shows no badge, as the brief says); unticking a hand tag that a rule also adds turns it back into an auto tag.
- **S5-37** The rule library is `user_data/rules.json` and starts with **Coast** (land next to ocean) and **Open sea** (ocean with ocean all round), switched off. A map stores its own copies of its rules (each remembers the library rule it came from). The builder edits the map's copy; **Save rule to library** shares it, and editing the library doesn't change maps. This differs from S1-3 (the library's tag wins) on purpose: a rule change can rewrite a whole map. **Stage 7:** 7.13: library saves wait until the rule window's changes are committed.
- **S5-38** Adding a library rule whose tag a map doesn't have uses a top-level tag of that name, or makes a map tag ("coast").
- **S5-39** The builder applies each change at once (typing waits a quarter second), so the map updates while you build. Changes to the same rule while it stays selected are one undo step. **Stage 7:** 7.13: changes still show at once, but are kept only when committed (Apply, or Yes on closing), as one undo step.
- **S5-40** The hover window shows a rule tag as "coast [auto: Coast]": it never takes the pointer (it doesn't block the map, S1-24), so the rule's name is written out instead of shown on hover. The details checklist and the Showcase card have a real "auto" badge with a tooltip.
- **S5-41** The Showcase card lists each tag on its own row so rule tags can carry the badge. The Tags panel's hex counts include rule tags.

**Movement**
- **S5-42** Costs are stored on tags as `"movement": {"walk": {"cost": 3, "impassable": true}}`. "walk" is the one travel type for now; a later type (boat, cart) gets its own entry, and entries this version doesn't know are kept. A cost can be 0 or more; impassable has three settings: Same as parent, Impassable, Passable (so a child can undo its parent's). **Stage 7:** 7.02: movement counts only tags whose Advanced switch is on.
- **S5-43** The map's default cost is in the Overlays section ("Default move cost"), stored in `map.json` as `"movement": {"default_cost": 1}`. Changing it is Paint only and undoable.
- **S5-44** Range by movement uses the same number box (1 to 30) as points. The selected hex is always included, even if it is impassable; hexes outside the grid are never entered.

**Speed**
- **S5-45** Panning moves what is drawn and draws only the hexes that come into view, a strip a few hexes wide at a time; nothing is redrawn when a pan ends. Hexes far out of view are dropped now and then, so long pans don't pile up items.
- **S5-46** The hexes near the view are found row by row from the view's bounds, so drawing costs what is on screen, not the size of the map.
- **S5-47** Big refreshes (a tag recolored, priority changed) skip hexes whose colors didn't change. During a stroke, the tag counts, status bar and Find results wait until the stroke pauses.
- **S5-48** Below a hex radius of 6 pixels a photo is drawn as its average color. At that size it is a few pixels across, and building an image per hex took seconds on a 62,500-hex map. This is the one visible change (only when very zoomed out on big maps).
- **S5-49** Coordinate labels drawn while panning use the size the last full redraw chose.

**Stage 6**
- **S5-50** The grid stays one definition per document, so every future Level shares it and auto-expand applies to all of them. Rules, placeholders and movement work on the document's hexes and caches; Stage 6 moves those (hexes, rule tags, caches) into one sheet per Level and Scale, with today's map as "Surface, top Scale". The file stays version 2 with new keys.

## Stage 6: Levels and Scales

**Levels**
- **S6-1** What belongs to one Level and Scale (its hexes, rule tags and caches) lives in a sheet (`hexmap/sheets.py`); `doc.cells` and the caches read the sheet on screen. One undo history covers the whole map: an undo step made on another Level or Scale first brings that one on screen.
- **S6-2** The map file stays version 2. The Surface's hexes stay in "cells", where earlier builds read them; the stack is in a new "levels" key, written only when the map has more than the Surface.
- **S6-3** The Surface can be renamed but not deleted.
- **S6-4** Adding, renaming, moving and deleting Levels is Paint only (a new edit kind, "levels"). Switching Levels is allowed in every mode, since it only changes the view. **Stage 8:** 8.15: image layers are added, moved and deleted in Paint only too (S8-64).
- **S6-5** Deleting a tag reaches every Level. Clear Paint, Fill, Find and the Tags panel's counts work on the Level (and Scale) on screen.
- **S6-6** Layers is the first section of the left panel: the Levels top first with their hex counts, Add above / Add below (suggesting "Sky" or "Underground"), Rename, Move up / down and Delete.
- **S6-7** `Z` and Page Down go down a Level, `X` and Page Up go up, in every mode. They are in a new shortcut group (now "Levels and Scales", S6-32).
- **S6-8** The selection stays when the Level changes (every Level has the same grid), so the same spot can be compared. The icon editor closes.
- **S6-9** The title and status bar name the Level when the map has more than one.

**Ghosting**
- **S6-10** `G` ghosts the next Level above, or below (a choice in Layers). At the top or bottom of the stack it ghosts the other way. **Stage 7:** 7.16: no above-or-below choice; G hides the other Levels shown and brings them back.
- **S6-11** The ghost is the other Level's fill colors (a photo's average color), faded 72% toward an empty hex, shown only on hexes with no fill of their own. Icons aren't ghosted. **Stage 7:** 7.16: each Level has its own opacity, over or under the working Level. 7.17: the 72% fade remains for air.
- **S6-12** Ghosting is a view setting (`settings.json`), works in every mode, and is never exported. **Stage 7:** 7.16: eyes and opacity are saved in the map. 7.24: the Levels shown export with "As shown".

**Links**
- **S6-13** A link is stored on both hexes (a hex's "links": Level, q, r, and the Scale below the top). It is a hex detail, so Annotate allows it, and it is undoable. **Stage 7:** 7.18: both hexes also store the way (one-way links) and the marker.
- **S6-14** Links are made from Hex details > Links to other Levels > Link...: a dialog picks the Level and suggests the same hex. There is no "click the other end on the map" mode. **Stage 7:** 7.18 and 7.19: the section is "Links"; the dialog lists this Level too and has a small map and a one-way choice.
- **S6-15** The hover window lists links as blue lines. While it lists any, the pointer can move onto it (it keeps showing its hex) and a click follows the link; otherwise it still lets the pointer through (S5-40). The Showcase card lists links as text. **Stage 7:** 7.18: an incoming one-way link is a plain line.
- **S6-16** A small yellow ring near the top corner marks linked hexes. It is drawn with the icons and isn't exported. **Stage 7:** 7.18: links have markers; old links keep the ring until given one.
- **S6-17** Deleting a Level removes the links into it; Undo brings them back. **Stage 7:** 7.18: one-way links into a deleted Level go too; Ctrl+Alt erase removes links from both ends.
- **S6-18** Annotate and Showcase have a small bar at the bottom centre of the map, above the message note: Up, the Level's name and place in the stack, Down and Ghost, shown when the map has more than one Level. Annotate gets it too because it hides the Layers section. **Stage 7:** 7.16: the box is "Show other Levels". 7.25 and 7.27: the bar floats and can be stashed.

**Scales**
- **S6-19** Scales belong to the map: their names and sizes are shared by every Level, and each Level has its own hexes at each Scale. New and older maps get World, Region and Local, 5 small hexes across each big one. **Stage 7:** 7.20: new maps get one Scale, Base; older maps keep World, Region and Local.
- **S6-20** A small hex belongs to the big hex its centre falls in. Ties on a border are always broken the same way, so every big hex owns exactly across x across small hexes (25 at 5) and they tile with no gaps or overlaps. **Stage 7:** 7.21: with shared rows a small hex belongs to two or three big hexes.
- **S6-21** Below the top Scale, the view shows the big hex dived into plus the six around it. All of them can be edited and rules see them; the view fits the middle one. **Stage 7:** 7.22: the six around show only with "Show the big hexes around" on.
- **S6-22** A small hex shows the paint and the hand tags of the nearest big hex above that has any, until it has its own. Rule tags are worked out again on each Scale. Icons, names, notes and field values aren't inherited. **Stage 7:** 7.21: what a hex shared by several big hexes inherits (S7-89).
- **S6-23** Tagging a hex that inherits first copies its big hex's tags, so "village" on a forest hex stays forest. Erasing a hex that shows inherited paint makes it blank. Both are kept as "own" flags on the hex. Clear Paint below the top Scale, and "Use the big hex's paint and tags", let hexes inherit again. **Stage 7:** 7.09: a blank tile below the top Scale sets both "own" flags.
- **S6-24** The grid, and Auto-expand, belong to the top Scale. A grid change made from a smaller Scale goes up to the top first. Flipping the orientation keeps each small hex at its place in its big hex. **Stage 7:** 7.20 and 7.21: the grid belongs to the base Scale; flipping keeps larger Scales' hexes in place (S7-94).
- **S6-25** Scales are added at the bottom, renamed, resized only while that Scale and the ones below are empty, and removed from the bottom with their hexes. All undoable and Paint only. Up to 25 small hexes across a big one. **Stage 7:** 7.20 and 7.21: Scales are added and removed at either end, never the base; Size... also sets the fit.
- **S6-26** In the file, a "scales" key is written only when the Scales aren't the default three, and each Level in "levels" has `"sheets": [{"scale", "cells"}]`, written when any smaller-Scale hex exists. **Stage 7:** 7.20: "scales" is written for every new map, with "base_scale" and negative sheet numbers.

**Moving between Scales**
- **S6-27** Alt+click (Option+click on macOS) dives into a hex with every tool and in every mode. `B` backs up one Scale and selects the big hex the view was in. A "Next smaller Scale at the selected hex" command has no default key. **Stage 7:** 7.09: Alt+click dives with every tool but Erase.
- **S6-28** The breadcrumb is a strip above the map, shown only below the top Scale (so the top looks as before): the Level's name, then each Scale with the big hex it is centred on. Earlier entries are clickable; Back up is on the right. **Stage 7:** 7.20: the breadcrumb shows on every Scale but the top and lists the whole Scales.
- **S6-29** Changing Scale clears the selection and fits the view to the big hex dived into, with a wider margin so the six around it show, dimmed 45%. **Stage 7:** 7.20: going down to a whole Scale fits its small hexes. 7.22: the wider margin only with the hexes around shown.
- **S6-30** The Layers section has a Scales list: rename, size, add smaller, remove smallest. Clicking a Scale above the current one goes up to it. **Stage 7:** 7.20: the Scales list adds Add larger and Remove largest; any whole Scale can be clicked.
- **S6-31** The Annotate / Showcase bar always has a Scale part (its name, a hint and Back up); its Level part shows only with 2 or more Levels. **Stage 7:** 7.25 and 7.27: the bar can be dragged and stashed.
- **S6-32** The shortcut group is named "Levels and Scales". No keys are reserved any more.
- **S6-33** A photo a small hex inherits can't be adjusted in that hex's icon editor (it belongs to the big hex).

**Inheritance on screen**
- **S6-34** Inherited tags show ticked and muted in the details checklist, with "from World" (the Scale above) and a tooltip; "[from World]" in the hover window; a "from World" badge on the Showcase card. **Stage 7:** 7.21: a shared hex adds a "Shared by" line.
- **S6-35** Ticking or unticking any tag on a hex that inherits gives it its own copy of the tags first (as S6-23).
- **S6-36** "Use the big hex's paint and tags" appears under the checklist below the top Scale when a selected hex has its own. It is one undo step, and Annotate allows it.

**Smaller Scales everywhere**
- **S6-37** A link made below the top Scale joins hexes at that Scale on two Levels. Following one shows its far end's Level and Scale, centred on its big hex. **Stage 7:** 7.18: a link can also join two hexes on the same Level.
- **S6-38** Ghosting below the top Scale shows the other Level at the same Scale and place, inherited paint included. **Stage 7:** 7.16 kept this for the Level stack.
- **S6-39** Export saves what is on screen: the Level and Scale shown (below the top, the big hex dived into and the six around it, not dimmed). The file name suggests the Level and Scale. **Stage 7:** 7.22: the six around are exported only when shown. 7.24: the Export dialog picks the area and the Levels.
- **S6-40** The details pop-up closes when the Scale changes, since its hexes were the old Scale's.
- **S6-41** The breadcrumb strip shows in Paint only: Annotate's toolbar floats over the top of the map and would hide it. In Annotate and Showcase the bottom bar names the big hex instead ("In World hex (5, 4)").

## Stage 7: colors, tags, Levels, Scales, export and panels

**7.01 Defaults and renames**
- **S7-1** Find's Clear empties the search and tag filter but leaves Dim others and Highlight as they are (it used to switch Dim off).
- **S7-2** The Find section's tag list is headed "Hexes with any of these tags" (it said "Outline...", now optional).
- **S7-3** The readout is "Hex (q, r)" in the View section's style ("Hex (q, r, s)" for Cube, "Hex (col, row)" for Offset); its More/Less toggle is one setting (`details_more`) shared by the side panel, the pop-up and Annotate's panel; More shows the old seven lines.
- **S7-4** The Colorblind-friendly file keeps the old palette and swatch ids, so a map that used it finds it again once imported; until then it falls back to Default. Palette Import starts in `assets/palettes`.
- **S7-5** The Placeholder Names window's text wraps to its width and its preview columns share it.

**7.02 Tag editor's Advanced section**
- **S7-6** A tag saved before Stage 7 (no switch stored) has its switch on when it has a color, photo, icon or movement value, so the user's own looks keep working (7.03 switches the starter tags off). New tags start off. The switch is stored as "advanced" on every tag.
- **S7-7** The Advanced section always opens folded; its header says "ADVANCED: ON" or "OFF".
- **S7-8** The tag tree's right-click menu loses "Set color..." and "Clear color" (looks live only in the Advanced section); "Edit tag (name, color, fields)..." is now "Edit tag...".
- **S7-9** Hand paint inherited from the big hex counts as hand paint: it also beats tag looks. The priority list shows a tag's swatch only while its switch is on.

**7.03 New starter tags and the library update**
- **S7-10** `coast` is a top-level starter tag with the id the example Coast rule adds (`t_coast`), so the rule uses it instead of making a map tag (and 7.23 can give it elevation 0). New starter ids are the names in snake case (`t_deep_ocean`, `t_church_of_moradin`...).
- **S7-11** The update (hexmap/library_update.py) adds only starter tags that are new in Stage 7: a Stage 1-6 starter tag the user deleted stays deleted, a new tag whose parent the user deleted isn't added, and neither is one whose name the user already has under the same parent. New tags go after the user's tags of the same parent. A starter tag counts as renamed when its name differs from its Stage 1-6 name; renamed ones are untouched (switch, ruler field).
- **S7-12** The settings keep a list of the updates that ran (`library_updates`), saved at once; a new or reset library is marked done without changes. The backup `tag_library.before-stage7.json` is made only if it isn't there yet (so 7.23's part keeps the original).

**7.04 Colors carry tags**
- **S7-13** The link is stored on the hex as "swatch": {"palette", "swatch"}. Painting the same color from Custom... unlinks; adjusting a painted photo keeps the link. Fill links too.
- **S7-14** A missing swatch or palette: the hex keeps its color and its link (so undo or importing the palette again brings the tags back) and has no color tags.
- **S7-15** Color tags come after hand tags and before kept and rule tags. Block uses the hex's existing block list, so blocking a tag stops its color and any rule adding it there; for a tag no rule adds, the right-click menu offers "Block on this hex" and "Let its color add it again". The override undo labels are now "Block tag on hex" / "Unblock tag".
- **S7-16** A swatch's tags join the map (in-map list, priority) when a hex is painted with it, or when tags are added to a swatch already painted somewhere.
- **S7-17** Changing a swatch's tags works out every hex's tags again (rules included): rare, so kept simple.
- **S7-18** Annotate's swatch strip shows a swatch's name, code and tags in a tooltip (Annotate has no status bar).
- **S7-19** The "Also add..." count covers every Level and Scale; hexes linked to another swatch of the same color move to this one.
- **S7-20** Muted Terrain keeps id `pal_parchment` with muted tones chosen for the 14 Terrain swatches; Terrain keeps its name "Terrain / biomes". **Stage 8:** 8.08: the Terrain palette is "Terrain & Biomes", and the default (S8-24).
- **S7-21** The palette editor's swatch list gets a Tags column; the tag picker lists every tag by path.
- **S7-22** The status bar's "N tagged" still counts hand-tagged hexes only.
- **S7-23** The "paint is stored under a tag color" warning is gone (paint now wins).

**7.05 Colors carry icons**
- **S7-24** Icon order, bottom to top: the color's icons, the tag icon, the hex's own layers (Document.shown_icons).
- **S7-25** Only a hex whose own paint is linked shows the color's icons: a small hex that only shows its big hex's paint gets the color's tags but not its icons (no 25 repeats at Region).
- **S7-26** The icon editor lists color icons as read-only "(from color)" layers; choosing one shows a note to edit it in Edit > Palettes... (the swatch editor comes in 7.07; until then `set_swatch_icons` in the model). Changing a swatch's icons redraws every hex (the same check as its tags).

**7.06 New look for the hex editor**
- **S7-27** The hex keeps its own fill (or photo) and gets a thin outline drawn on top of its icons; nothing outside it is masked. The hexes around are drawn at 60% toward the background: all fills first, then their icons, so icons reaching across an edge show as on the map; hexes off the grid are left out. "Plain background" (setting `editor_plain`) sits under the canvas.
- **S7-28** For "clip to hex" icons, the cut-off part shows faintly (75% toward the background, no outline or shadow).
- **S7-29** The editor gets what it draws from a session object (`HexSession`, `ValueSession`, each with `neighbors()`), so 7.07 adds a swatch session to reuse it.

**7.07 Swatch editor in the palette editor**
- **S7-30** Changes reach linked hexes as you make them, as in the hex editor; each change is one undo step (a drag is one step), and the window has Close, not OK/Cancel.
- **S7-31** Changing a swatch's color or photo repaints every hex linked to it on every Level and Scale; they stay linked. Hexes painted with the same color by hand (not linked) keep theirs.
- **S7-32** The six hexes around show the swatch itself, as a patch painted with it would look ("Plain background" hides them).
- **S7-33** No "Apply edits to" choice and no "Unlink from copies" in the swatch editor: a swatch is one thing. Name, color (with "Choose...") and Tags sit above the layers; a photo swatch's position, rotation, scale, flips and mode are edited on its "Photo (base fill)" layer.
- **S7-34** In the palette editor, Edit... (or a double-click) opens it; for a built-in palette the button reads View... and the editor is read-only: every change is refused with a status-bar note to Duplicate the palette. The old small swatch dialog is gone. Removing the swatch (or undoing its creation) closes its editor; closing the palette editor closes it too. The palette editor's Tags area and the swatch editor share one "Add tag" function. **Stage 8:** 8.08: a new swatch can also be made in the swatch editor, from the strip's + (S8-28).

**7.08 Icon presets that keep their position**
- **S7-35** Size, rotation and reflection are already part of every preset's look (only X and Y were reset), so "including position" adds X and Y. The preset stores "keep_position": true in icon_library.json (an extra key, so older versions carry it); icons placed from it don't carry it.
- **S7-36** Stamping a position preset ignores "Stamp at the hex center", and a drag across hexes stamps each hex. Dragging its thumbnail onto the map puts it at its saved spot in the hex you drop it on (the drop picks the hex only); the status bar says "at its saved spot". **Stage 8:** 8.09: the strip of the icon palette on show replaces the Icons panel's thumbnails (S8-35, S8-36).
- **S7-37** The mark: a small blue dot in the thumbnail's corner, with a tooltip; the "Stamp (6):" line adds "(keeps its position)", and so does Annotate's icon menu. **Stage 8:** 8.09: the dot shows in the Icon Stamp's strip; Annotate's icon menu is a strip (S8-36, S8-38).
- **S7-38** The icon editor shows two buttons, "Save as preset..." and under it "Save as preset (including position)..."; both are refused in Annotate (presets are Paint's) and in a read-only swatch (saving links the icon). The editor's layer buttons (Add, Duplicate, Delete, Up, Down, Unlink) now also check that the layer can be edited. **Stage 8:** 8.09: "Save to icon palette (including position)" (S8-32).
- **S7-39** (follows 7.07) The swatch editor's Name, Color and Tags sit under the picture, so that window is shorter (709 px tall at 100% instead of 791); the hex editor is one button row taller (764 px).

**7.09 Erase with modifier keys**
- **S7-40** Erase works through `Document.erase(h, parts)`; the keys held at the press decide the whole stroke, and its undo label names it ("Erase icons", "Erase everything"...). With Alt (Option) held, Shift changes nothing.
- **S7-41** Ctrl+click on a small hex whose tags all come from its big hex removes them for that hex (it gets an empty tag list of its own, as unticking an inherited tag does); its paint still follows the big hex. Ctrl+click on a small hex with tags of its own also leaves it with none (not back to the big hex's).
- **S7-42** Ctrl+Alt also clears keys from newer versions stored on the hex (a blank tile has nothing); at the top Scale the hex is then not stored at all.
- **S7-43** The hover outline shows the mode: red (paint), orange (Shift: icons), lilac (Ctrl: tags), pink (Shift+Ctrl), bright red (Alt), white (Ctrl+Alt); it changes as modifier keys go down and up, not only when the mouse moves. Annotate's Erase hint lists the keys on two lines. **Stage 8:** 8.12: Annotate's Erase hint is the Erase legend (S8-48).

**7.10 Scroll through colors and tags**
- **S7-44** Fill gets Shift+wheel too (it uses the same current swatch). From a custom color, Shift+wheel starts at a swatch of that color, or else at the first (down) or last (up). The name shows for 2.5 s in the status bar (Annotate: its toast). **Stage 8:** 8.07: Shift+wheel is the Paintbrush's only (no Fill tool) (S8-21).
- **S7-45** Tool commands sit in their own key scope (`shortcuts.TOOL_OF`): a Tag brush key may repeat another command's key, and wins only while the Tag brush is active; within the scope keys move and reset as usual. The Shortcuts window lists them under "Tag brush tool".
- **S7-46** Walking the tree never wraps (like the arrow keys); with no brush tag it starts at the first row; the tag reached is selected in the tree (which opens its parents) and named in the status bar. The Tag brush hint lists the current keys.

**7.11 Hex details: scrolling, a fixed Close button, and managing tags**
- **S7-47** The side panel and Annotate's panel already scrolled; the pop-up now scrolls too (its notes still fill the window while there is room) with Close pinned under it. All scrolling frames share one wheel handler, so pop-ups no longer leave one behind each time. **Stage 8:** 8.06: Hex details scrolls inside itself, by side: the sections and the notes each scroll (S8-17).
- **S7-48** The buttons (New..., Child..., Rename..., Edit..., Move..., Delete...) stand in a column right of the checklist and act on the chosen row: the last one clicked (which still ticks it), right-clicked or reached with the arrow keys; it shows with a quiet highlight. The right-click menu always opens now: Keep/Block items when they apply, then the same six. They reuse the Tags panel's dialogs and warnings.
- **S7-49** A new tag made from Hex details has a ticked "Put it on this hex" box (or "the N selected hexes"); creating and ticking is one undo step ("New tag").

**7.12 Drag to reorder: the tag priority list and the Levels**
- **S7-50** One helper, `hexmap/ui/drag_reorder.py` (`DragReorder`, given the items' extents and a drop callback; `for_treeview` for lists), ready for 7.26. A press becomes a drag after 5 px; a 2 px accent line shows the gap; dragging past the list's edge scrolls it. Pressing a Level row still shows that Level (as a click does).
- **S7-51** Tag priority drags are Paint only too (they change the library's order, EDIT_LIBRARY); both hints mention dragging. New model calls `move_level_to` and `move_priority_to`.

**7.13 Auto-tag rules: commit when closing**
- **S7-52** The model holds a "rule session" (`start_rule_session`, `in_rule_session`, `end_rule_session`): the window's edits (rules, a tag it makes) gather in one pending step, apart from edits made on the map meanwhile, which stay their own steps and survive No.
- **S7-53** An Apply button commits what is pending as one step ("Edit auto-tag rules") and keeps the window open; a note by the buttons says when changes are pending.
- **S7-54** New, Open and leaving Paint ask the same question as quitting (Cancel stays); while changes are pending, Undo and Redo do nothing and the window says why (undoing under a pending step could tangle the two). Saving the map writes the rules as previewed.

**7.14 Auto-tag rules: Advanced mode**
- **S7-55** Syntax (`hexmap/rule_text.py`): RULE name / WHEN item / AND or OR item (one joiner for the whole WHEN) / THEN add tag NAME. Groups are a header line (ALL OF:, ANY OF:, NONE OF:, NOT ALL OF:) with their items below, indented further, one per line, no joiners; a WHEN that is one group is written "WHEN ANY OF:". Conditions read as the builder's menus ("this hex doesn't have", "at least 3 neighbors have", "field population is more than 500"); NOT before a tag or neighbor test flips it, before a field test only with equals.
- **S7-56** Names: bare when one plain word, else in quotes; a name two tags share is written as its path; a missing tag or field as @id; a choice not made yet as ?; text values always in quotes, yes/no for booleans; # starts a note. Keys from newer versions on conditions stay with the condition in the same place.
- **S7-57** The On box stays above the text; the RULE line holds the name. The text is checked a quarter second after typing stops; error lines get a dark red band and the messages are listed by line under it; each valid version goes on the map (inside the 7.13 pending step). The builder comes back only for valid text without groups inside groups; choosing such a rule switches to text with a note. Help > Auto-tag Rule Syntax (and a "Syntax help" button) show the syntax; the toggle starts off and isn't remembered.

**7.15 Placeholder Names window: a live example**
- **S7-58** The live example sits between the template and the preview table: on the left the selected hex (drawn as on the map, fill and icons, with its tags and its placeholder, or its typed name); on the right a test hex with its own tag tree to tick (ticks are only for the example, never stored) and the placeholder it would get. Both follow the template as it is typed; the selected hex also follows the selection and edits on the map. With a bad template both say "Fix the template first."

**7.16 Levels: eyes, opacity and stacking**
- **S7-59** Each Level has two opacities: how strongly it shows while another Level is the working one (its eye's), and how strongly it draws while it is the working Level. A row's % shows the one in force, so a Level you work on stays solid by default. Defaults: every Level hidden, at 50%, and 100% while worked on; old maps look as before with Stage 6's ghost off.
- **S7-60** The eye is a drawn image at the left of each row (white on the working row, which is always drawn; clicking that eye just says so); the % is at the right: drag it sideways (1% per 2 pixels) or click it to type a number. Changing the opacity of a hidden Level doesn't show it; the status bar says to click its eye. Not an undo step and doesn't mark the map as changed (as S3-4); saved on each Level's entry ("shown", "opacity", "work_opacity", only when not the defaults); a one-Level map writes "levels" only if its view changed.
- **S7-61** The stack mixes colors from an empty hex up, in Layers order; empty hexes are see-through; other Levels use their colors at the same Scale and place (inherited paint included). Other Levels show only their colors: no icons, link rings or labels, and photos as their average color. The working Level's icons draw on top, faded by its working opacity; its photos draw as photos only when nothing is mixed into that hex. Coordinate labels draw once, readable on the mixed color; Dim others and the dimmer hexes around a big hex apply after the mixing.
- **S7-62** G, the View menu's "Show Other Levels" and the bar's "Show other Levels" box hide every other Level shown and remember them; the next press brings them back. With none shown and none remembered, G shows the Level just below the working one (above it, at the bottom) at its opacity; one Level: the status bar says so. Opening an eye by hand forgets what G hid. The command keeps Stage 6's id, so changed keys still work; the "ghost" settings are no longer used.

**7.17 Air and Void swatches**
- **S7-63** Air and Void are paints stored on the hex as {"type": "air"} and {"type": "void"} (Stage 6 keeps them as a fill type it doesn't know). Painting with one links the hex to no swatch, so they carry no tags or icons; they can't be edited, and no palette can hold them (adding one is refused; a palette file with one drops it).
- **S7-64** They open every palette's strip, in Paint's toolbar and Annotate's: Air is a dashed sky-blue hex with two wind lines, Void a black hex with a grey rim and a smaller rim inside; the current-fill chip shows the same. Pointing at one names it with a short hint. Shift+wheel steps through them too, but from a custom color it starts at the palette's first color. While painting with one the hover outline is sky blue (Air) or grey (Void).
- **S7-65** Void is the bare background, no fill and no outline: it hides what is under it (mixed at its Level's opacity, like a color), and Levels above draw over it. Air is see-through; where nothing drawn under it has a fill, it shows the next Level down, shown or not, at Stage 6's ghost fade (72% toward an empty hex), without icons; air there keeps looking down, a blank hex there shows blank, and Void or the bottom of the stack shows the bare background.
- **S7-66** The status bar adds "Air" or "Void" to the hover line (they look like an empty hex or the background); the hover window and Showcase card list "Air (hand paint)" as they list a photo; Hex details reads "paint Air".
- **S7-67** PNG export leaves Air and Void hexes (the whole hex, gap included) as see-through pixels; a map without them is saved without transparency, as before. Until 7.24 export draws the Level on screen only, so air doesn't show the Level below there.

**7.18 Links: the same Level, one-way links, and markers**
- **S7-68** Each end of a link is a `Link` value on its hex: the far end, which way ("both", or "out" / "in" for a one-way link) and the marker (shape and color), stored on both ends so they match and either end can remove it. In the file: "way" (only for one-way links) and "marker": {"shape", "color"}; keys from newer versions ride along. A hex can't link to itself; both ends must be at the same Scale.
- **S7-69** Markers sit along the top of the hex, one per link (three a row, two rows), drawn as small icons (0.18 hex radii) with a dark rim; the incoming end of a one-way link draws its marker hollow (dark inside a thick rim in its color). Links from before 7.18 have no marker and keep Stage 6's yellow ring (same size as a marker) until a marker is chosen for them. Markers are part of the working Level's icon layer, so other Levels in the stack don't show them.
- **S7-70** New links: a circle in a hue as far as can be from the link hues already on the map (36 steps round the color wheel, saturation 62%, brightness 95%). The default marker (shape, color, "Random hues", on by default) is a setting (settings.json, so it applies to every map on this computer), set with "Default marker..." under Links in Hex details.
- **S7-71** Hex details: the section is "Links"; each line is in its marker's color and reads "Link: ...", "Link (one-way): ..." or "Linked from ..."; buttons Link..., Go, Marker..., Remove; Go is off for an incoming link (a double-click says why). The hover window lists an incoming link as plain text, not a clickable line; the Showcase card lists it too. For now the Link dialog lists every Level, this one included; the one-way choice comes with 7.19's dialog. Markers stay out of exports, as the ring did; 7.24 decides whether its dialog offers them.

**7.19 The link dialog: basic and advanced views**
- **S7-72** The dialog (`hexmap/ui/link_dialog.py`, replacing the old one) lists every Level; the Level below is suggested (above it at the bottom, this one when it is the only one) with the same hex chosen, and on this Level nothing is chosen at first.
- **S7-73** The simplified map draws the Level at the Scale and place on screen, fitted like the main map: fill colors only (Air and Void as the bare background, the big hexes around dimmer below the top Scale), and link markers as dots (hollow at an incoming end, or for a link with no marker). Every hex is drawn once and panning and zooming move and scale the drawn shapes (a 10,000-hex Level opens in about 0.4 s here). A click chooses (outlined in the selection's yellow); a drag of more than 4 px pans; the wheel zooms. The hex being linked has a dashed white outline.
- **S7-74** "One-way link?" with two choices: "From this hex to the chosen one" or "From the chosen one to this hex" (that link then starts at the far end).
- **S7-75** The advanced view's one box reads the system the View section's labels use (axial "3, -1", cube "3, -1, -2", or offset "column, row"), says so beside the box, and starts with this hex's own place; the dialog's top line names the hex the same way. "Advanced view" is a setting (`link_dialog_advanced`).
- **S7-76** While the dialog is open the main map is frozen: any redraw it would have done (a window resize, say) waits, and one redraw happens when it closes.

**7.20 Scales: start with one, and grow both ways**
- **S7-77** A new map has one Scale, "Base". A map file without "scales" (Stages 1 to 6 with the default three, and version 1 maps) opens with Stage 6's World, Region and Local, so those maps don't change; a new map always writes "scales", so it doesn't open with three.
- **S7-78** Scales are numbered from the base: 0 is the base (it holds the grid), larger Scales are -1, -2..., smaller ones 1, 2.... Adding a larger Scale renumbers nothing, so no hex, link or undo step moves. In the file, "base_scale" is the base's place in "scales" (top first, written only when not 0) and a sheet's "scale" can be negative.
- **S7-79** Add larger and Add smaller open one dialog with the name and the size (5 to start). The name suggested is the next step from the end Scale it joins on the ladder World, Continent, Kingdom, Region, Local, Town, Street, Building, Room (else Region going up, Local going down), never a name in use. A new top Scale's size is stored on the old top (how many of its hexes fit across one new big hex).
- **S7-80** Adding a larger Scale gives each hex of the old top Scale with paint or tags both "own" flags (paint and tags), so it keeps all it shows; hexes with only a name, notes or icons follow the new big hex. One undo step takes the Scale and the flags away.
- **S7-81** Remove largest and Remove smallest take the end Scale away with its hexes on every Level (asking when it has any; undoable), and the links at that Scale; the base stays, so the button for an end that is the base is greyed.
- **S7-82** Sizes: the top Scale has none. A Scale below the base can change size while it and the Scales below are empty, as before; the base or a Scale above it while every Scale above it is empty (the base's own hexes never move).
- **S7-83** The base and the Scales above it are shown whole; Scales below the base are still seen by diving. Clicking a whole Scale in the Scales list shows it: going up lands as B does, going down fits the view to the selected hex's small hexes (or the whole Scale with nothing selected), without Stage 6's wider margin. A smaller Scale in the list still says to Alt+click. Alt+click on a larger Scale shows the next Scale down whole, fitted to the clicked hex's small hexes. B goes up one Scale and selects the big hex holding the selected hex (or the one dived into); on the top Scale it says "Already on the top Scale". The breadcrumb shows on every Scale but the top: the whole Scales by name, then the dived ones with their big hex. The status bar and the title name the Scale on any but the top, and an export of a whole Scale that isn't the top suggests its name.
- **S7-84** A larger Scale's hexes are worked out from the base grid (a big hex is there when any of its small hexes is) and cached. Painting within reach of a larger Scale's edge grows the base grid so the big hexes near the painted one have all their small hexes: a rectangle grows as a rectangle, other shapes add hexes, up to the grid limit, as auto-expand does.
- **S7-85** Flipping the base grid's orientation keeps each big hex over its place: it follows its centre hex (the small hex in its middle, down to the base).

**7.21 Scales: the "shared rows" fit**
- **S7-86** A pair of Scales' fit is kept on the smaller Scale, as its size is ("fit": "shared" in the file, written only for shared rows; older Scales are One owner). The Scales list reads "5 across, shared rows". The Add dialogs start with the fit chosen last (setting `scale_fit`), One owner the first time, since the user likes how Scales work today.
- **S7-87** Big hexes keep their own axial coordinates with the same origin as the small ones. With small hexes pointy-top, big hex (q, r) is centred on small hex (R(q - r), R(q + 2r)); flat-top, on (R(2q + r), R(r - q)) (hexmath, tested both ways). A small hex's first big hex is the one its centre falls in (nudged off borders as Stage 6 does), and the first big hexes tile the map; it is the one used where one big hex is needed (B, the hex dived into, the breadcrumb, the selection after going up).
- **S7-88** Size... opens "Scale size and fit" (the size and the two fits), under S7-82's rule. Shared rows need an odd size: the box steps by 2 and turns an even size into the next odd one (so does opening a hand-edited file).
- **S7-89** A shared hex without paint of its own, whose big hexes show different paints, is drawn in pieces cut along the big hexes' borders, inside the gap, each in that big hex's paint mixed through the stack (a big hex without paint leaves its piece blank; a photo shows its average color). Where one color stands for the hex (other Levels in the stack, the Link dialog's map), it is the first big hex's paint that has one. It takes the hand tags all its big hexes show and the color tags all their swatches give; a big hex off the map doesn't count.
- **S7-90** A hex one Scale down (or deeper) inside a split hex takes the paint of the piece its centre lies in.
- **S7-91** A shared hex says so: "Shared by 2 Kingdom hexes" in the status bar's hover line, the hover window, the Showcase card and Hex details' readout; its paint source reads "from its Kingdom hexes"; inherited tags still say "from Kingdom".
- **S7-92** Each Scale has its own orientation (`doc.pointy` is the one on screen): the map, coordinate labels and readouts (offset coordinates use it), the Link dialog, the editors and export follow it. The Grid section's Orientation stays the base grid's; the status bar names the orientation on screen.
- **S7-93** A larger Scale has every big hex that holds a small hex of the Scale below, so with shared rows it also has the edge big hexes that share only a row with the map.
- **S7-94** Flipping the base grid's orientation: below the base, each small hex keeps its place in its first big hex; above it, big hexes are placed one by one where their centre hex went, and one whose place is taken goes to the nearest free hex, so none is lost. This replaces S7-85, which could put two big hexes in one place (with either fit) and lose one.
- **S7-95** PNG export draws split hexes in pieces too (an Air or Void piece in the background color).

**7.22 Diving: hide the big hexes around**
- **S7-96** Below the base, the sheet still holds the big hex dived into and the six around it, so rules see them and their data stays. What is shown is the dived hex's own small hexes (`doc.view_set`), and that is also what can be clicked, selected, found (Find), counted (the Tags panel and the status bar), filled (Fill stops at its edge), cleared (Clear Paint) and exported; the Link dialog's map and the hex editor's hexes around follow it. The view fits it with the base Scale's margin.
- **S7-97** "Show the big hexes around" is in a small fold, "Advanced", under the Scales buttons and note in the Layers section. The fold starts closed; while the option is on its header reads "Advanced big hexes around shown". The option is the setting `show_around` (off). On, it is Stage 6's view: the six around dimmed and editable, the wider margin, and Find, counts, Fill, Clear Paint and export cover them too.

**7.23 Elevation**
- **S7-98** A tag's elevation is a whole number (negatives allowed) or blank, stored as "elevation" only when set. It counts while the tag's Advanced switch is on; a tag without one, or switched off, takes the nearest ancestor's that has one switched on, as movement does. The tag editor's Advanced section has an Elevation box under Movement, with a line saying what the tag comes to ("Comes to 0, from the parent.").
- **S7-99** `doc.elevation(h)` is the highest elevation among the hex's own tags (by hand or from its big hex, from its color, kept, and from rules), None when none has one; a tag's ancestors don't count on their own, so a child's lower value wins over its parent's.
- **S7-100** New libraries start with ocean 0, beach 0, coast 0, hills 1 and mountain 2, switched on. Existing libraries get the same from a second part of the one-time update ("stage7-elevations" in `library_updates`), which skips renamed tags and ones that have an elevation. Side effect: an old library's ocean or mountain color, switched off by 7.03's part, shows again on unpainted hexes with those tags; clearing the color in the tag editor removes it.
- **S7-101** Rules: an elevation condition with is / is not / is at least / is at most / is set ("elevation is at least 1" in text; NOT only before "is"); a hex with no elevation "is not" any number and is never at least or at most one. The builder has "Elevation" in the condition menu, then the test and a number box. The loop warning counts a rule that tests elevation as depending on every rule whose tag has an elevation.
- **S7-102** View > Elevation Shading, off at start and not remembered (as the other View switches): a hex with an elevation keeps its hue and saturation and takes a lightness set by its height (30% at 0, 9% more per level, from 6% to 94%), so a height looks the same on every map; hexes without one are drawn as usual. It works in every mode and on every Scale; with other Levels shown it shades the mixed color by the working Level's elevation; Void stays bare; a shaded hex shows a photo as its average color; split shared hexes shade each piece. Export saves the shading as shown.
- **S7-103** (follows 7.22) The Advanced fold's arrow is drawn like the section headers' arrows (a text arrow didn't show in every font).

**7.24 Export dialog**
- **S7-104** File > Export Image... (Ctrl+E) opens an Export dialog (`hexmap/ui/export_dialog.py`) before the save box. Its first line says what the image is of ("Exports the Base Scale, whole." or "Exports Sky, Local: the Base hex (2, 1) and the six around it."). Its choices are remembered in settings.json ("export"), each checked when read; Elevation shading starts as the View menu has it and isn't remembered, like the other View switches. The choices apply in every mode.
- **S7-105** Format: PNG or JPEG, with JPEG quality 1 to 95 (90 to start; greyed out for PNG). A JPEG has the background color where a PNG is see-through.
- **S7-106** Area: the whole map (with its 24-pixel margin, as before) or the visible area: the window's rectangle at the chosen hex size, with the hexes that touch it and no margin.
- **S7-107** Levels: "As shown" (to start with) mixes the Levels as on screen (eyes and %), see-through only where the bare background shows (Void, or air with nothing under it); "This Level only" draws the working Level alone, Air and Void see-through and air not showing the Level below. Where something is mixed into a photo hex, the photo is left out and the mixed color drawn, as on screen.
- **S7-108** Show: Lines between hexes (on), Coordinate labels (off), Icons (on, at full strength), Link markers (off; a link from before 7.18 draws its yellow ring as a hollow yellow circle) and Elevation shading.
- **S7-109** Image size: by hex size (4 to 400 pixels, 30 to start) or by image width (64 to 20,000 pixels, 2,000 to start). The dialog shows "The image will be W × H pixels."; over 10 million pixels it says so and greys out Export (export draws at twice the size, so that is 40 million drawn).
- **S7-110** EPS export is gone: Tk's PostScript has no photos, no Level stack and none of these choices, and "The visible area" covers what it was for.

**7.25 Floating panels**
- **S7-111** The shared piece is `hexmap/ui/floating.py`: a `Spot` (the distance from the nearer side and edge of the map, so a panel keeps to its corner when the window changes size and grows away from it; always kept inside), used by the hover window and by `Floater`, a frame placed over the map canvas (not a window of its own, so it stays on top in full screen everywhere, as Stage 4's column did). A Floater's header looks like the hover window's: name, grip, and buttons at the right (close; stash in 7.27); the whole header but its buttons drags it.
- **S7-112** Each panel has one place for Annotate and Showcase (the Find bar and the Level and Scale bar are the same in both), kept in settings.json as "floating" (find, card, details, levels) when it is dropped; the hover window keeps "hover_position", which now also has a "side" (old ones read as from the left).
- **S7-113** Default places as before: the Find bar at the top right, Showcase's card or Annotate's details below it while both are at their default places, the Level and Scale bar at the bottom centre. The Find bar's and the card's x moved into their headers; the card's header reads "Hex details". The Level and Scale bar has a slim grip at its left instead of a header, so it stays one row.
- **S7-114** Annotate's details panel reaches from its top down to the map's bottom margin (at least 220 pixels tall, so it can be dragged down that far); Fit keeps clear of it while it is in the right half of the map, and uses the whole width when it is in the left half.
- **S7-115** Annotate's toolbar already floated this way (dragged by its grip, kept inside, remembered) and keeps its own code and setting.
- **S7-116** Showcase gets nothing new: the Find bar and the card show only when opened, as before.

**7.26 Reorder the left panel's sections**
- **S7-117** A section is dragged by its header (arrow and title), with 7.12's drop line and 5-pixel threshold; dragging past the panel's top or bottom scrolls it. A click that doesn't move still folds it, so folding now happens on the release instead of the press (in the tag editor's Advanced section too).
- **S7-118** The order is kept as section titles in settings.json ("section_order"), saved when a section is dropped and at quit; unknown titles are dropped, and a section the saved order lacks keeps its own place. **Stage 8:** 8.01: the default order is Find, View, Overlays on selected hex, Layers, Grid, Icons, Tags, Tag priority (S8-1).
- **S7-119** Each section's widgets now sit in a frame of their own, made in the main window's body and packed into the panel (Tk can't move a widget to another parent), so 7.27 and 7.28 can take a section out of the panel; the wheel over a section still scrolls the panel.

**7.27 Stash**
- **S7-120** These can be stashed: the hover window, each left-panel section, Hex details, the Find bar, Showcase's card and the Level and Scale bar (not Annotate's toolbar: it holds the tools, and folds instead). Each has a stash button (a bar with an arrow up to it) at the right of its header, left of any close button; the hover window's sits left of its grip.
- **S7-121** Hex details is one panel to stash: Paint's right panel (strip and all) and Annotate's floating panel go and come back together; View > Right Panel and Annotate's Details button bring it back too. Ctrl+F brings back a stashed Find bar (and in Paint the Find section), since asking for Find means wanting it.
- **S7-122** The hover window is stashed exactly while it is hidden: View > Hover Window (and its key) stash and unstash it, so a hidden hover window always has its button; a saved "hover_visible" off reads as stashed. **Stage 8:** 8.03: the hover window can dock in the left panel; docked or floating, one stash (S8-7).
- **S7-123** The buttons are 24-pixel squares with a drawn symbol (Layers: stacked diamonds; Grid: a hex with its edges; View: an eye; Overlays: a hex in a ring; Tags: a tag; Tag priority: shortening bars; Icons: a star; Find: a magnifier; Hex details and the card: a card with lines; hover window: a small window; Levels and Scales: up and down arrows) and the tooltip "<name> (stashed): click to bring it back"; the newest comes last, eight to a row.
- **S7-124** Where they are: in Paint, a row at the top of the left panel, above the part that scrolls; while the panel is folded, down its strip (which widens to fit). In Annotate and Showcase, a small "Stashed" tray floating over the map (a 7.25 panel with a grip at its left; at first at the top left, below Annotate's toolbar; its place remembered as "stash"), shown only while one of that mode's panels is stashed. Each mode shows only its own panels' buttons (Paint: hover window, sections, Hex details; Annotate: hover window, Hex details, Find, Levels and Scales; Showcase: hover window, Find, the card, Levels and Scales), so Showcase stays clean.
- **S7-125** What is stashed is kept in settings.json ("stashed", oldest first); stashing says in the status bar (in Annotate and Showcase, the note) where the button went. **Stage 8:** 8.01: Find, Overlays on selected hex and Tag priority start stashed, set once over Stage 7's settings (S8-1).
- **S7-126** (follows 7.26) Ctrl+F in Paint scrolls the left panel to the Find section wherever it now is, not to the bottom.

**7.28 Pop-out section windows**
- **S7-127** Each left-panel section and the Hex details panel has a pop-out button (a box with an arrow leaving it) beside its stash button. A pop-out first floats over the map, as wide as its panel, at the top left (later ones cascade); its header has the panel's name, the grip and three buttons: the kind switch (a window symbol: "make it a separate window"; as a window, a small-panel symbol: "float it over the map"), stash and close.
- **S7-128** Floating, it behaves as the 7.25 panels do, and a corner at its bottom right sizes it (at least 160 by 100 pixels); a section shows its body without its own header (the pop-out's has its name), even if it was folded. Hex details pops out the whole right panel (without its strip) and reaches down the map until it is sized by hand.
- **S7-129** A separate window is the same frame made a window by Tk's `wm manage` (and back with `wm forget`): the system's title bar moves it, anywhere and onto another monitor; it starts as big as the panel, near the main window's top left; its close button puts the panel back. Where Tk can't do this, the pop-out stays floating and the status bar says so. Ctrl shortcuts (save, undo...) work in it, as in the details window. **Stage 8:** 8.04: a separate pop-out starts centred (S8-11).
- **S7-130** Closing a pop-out puts it back in its panel at its place in the order, folded or open as it was; View > Right Panel puts Hex details back too. Stashing a pop-out hides it and its button brings it back out where it was.
- **S7-131** Pop-outs are Paint's, like the panels they come from: Annotate and Showcase hide them (Showcase stays clean), and Paint shows them again.
- **S7-132** Remembered: settings.json "popouts" (kind and the window's geometry, for those out) and "floating" (place and size over the map, as "popout:<panel>"); pop-outs open again when the app starts.
- **S7-133** (follows 7.25) Every floating panel is placed again when the map changes size, so the Level and Scale bar and the stash tray keep to their corner too; their size is read after pending layout, so a panel shown at start-up isn't placed in a map of size 1.

## Stage 8: toolbar, icon palettes, moving hexes, images and the launcher

**8.01 Left panel defaults**
- **S8-1** The order and stashes live in `hexmap/panel_layout.py`; the one-time update is recorded as "stage8-left-panel" in a new setting `layout_updates` (as `library_updates`), and a new setup gets the defaults the same way. It replaces only the sections' order and stashes: other stashed panels (the card, the hover window, Hex details...), folds, pop-outs and floating places stay as the user had them.
- **S8-2** View > Reset Panel Layout (Paint only, greyed elsewhere like the other panel items) puts back the order and stashes, opens every section, puts pop-outs (Hex details too) back in their panels, and every floating panel (Find bar, card, Annotate's details, Level bar, stash tray, the hover window and Annotate's toolbar) at its default place; the stash buttons come back in the default order. Not undoable (a view change).
- **S8-3** "Gaps between hexes" sits in the View section under Labels.

**8.02 The window keeps its size**
- **S8-4** Both side panels have a fixed width (their content no longer passes its size up), so folding, stashing or what Hex details shows never moves the map or the window; their content scrolls when taller. Defaults 345 (left) and 305 (Hex details) design pixels, about Stage 7's natural widths; settings `left_width` and `right_width` (design pixels, so they follow the display scale).
- **S8-5** Each has a 6-pixel divider between it and the map (a thin line that lights up under the pointer); dragging it sets the width, from 200 pixels up to what leaves the map 240. A folded panel, Annotate and Showcase hide the dividers. Reset Panel Layout puts the widths back too.

**8.03 The hover window docks**
- **S8-6** The dock button (an arrow into a bar) sits left of the floating window's stash button; docked, the section "Hover" has an undock button (an arrow out of the bar) left of its pop-out and stash buttons. Docking opens the left panel if it was folded.
- **S8-7** Docked and floating share one stash key ("hover"), so View > Hover Window and the stash buttons work the same either way, and a stashed hover window stays stashed when docked or undocked.
- **S8-8** Docking is Paint's, like the left panel: in Annotate and Showcase a docked hover window floats over the map at its floating place as before (the dock button hides there).
- **S8-9** The section is in the section order only while docked (`app.sections["Hover"]`); undocking takes it out, and docking always puts it at the very top, as the brief says. Reset Panel Layout floats it. Setting `hover_docked`. The docked view (`hover.HoverPanel`) shows the same lines as the card, wrapped to the panel, links clickable.

**8.04 Centered dialogs, Clear Paint asks**
- **S8-10** One helper, `hexmap/ui/place.py` (`center_window`): on Windows the work area of the main window's monitor (Windows API); elsewhere Tk's screen when it has one monitor's shape, else the main window (Tk can't see monitors there). Every `Dialog` (tag, palette, swatch, Scale, Level, link, Export, marker, field...), the Pillow installer, the icon and swatch editor, the palette editor, the rules window, Shortcuts (and its key and conflict boxes), Help windows, Placeholder Names and the details pop-up use it; a window bigger than the screen is made to fit. Message boxes, file and color choosers are the system's own and stay where it puts them (Windows centers message boxes on their parent).
- **S8-11** Separate pop-out windows open where they were; the first time, or when no screen shows that place, centered (it was near the main window's top left).
- **S8-12** The question is a `ConfirmDialog` ("Clear Paint", the text from the brief, Cancel and Clear, Clear the default button). "Don't ask again" counts only when the user goes ahead; it is kept in the setting `dont_ask` (question ids), which any later question can use through `app.confirm(qid, ...)`; Help > Show Warnings Again empties it. The Edit menu's Clear Paint asks too. Where a mode refuses Clear Paint (Annotate, Showcase), it says so without asking.

**8.05 Hex details sections**
- **S8-13** The sections use the left panel's `Section` header (arrow and title, fold on click, drag by the header with `DragReorder`). Order and folds are one setting, `details_sections` ({"order", "folded"}); every Hex details on screen (Paint's panel, Annotate's panel, a pop-out, the double-click pop-up) is in `app.details_forms` and lays itself out again when any of them changes.
- **S8-14** The attachment sits in Name, under the name box (its own small label, box, Browse / Open / Clear). "Open in window" stays in Coordinates under the readout. Icons gets a "Top first" hint line.
- **S8-15** With nothing selected only Coordinates shows (its "Nothing selected." line) with the hint under it.
- **S8-16** The Fields hint (E3423444, word for word) shows over the Fields header and its "No fields yet..." text, wrapped at 380 pixels (`Tooltip(..., wrap=)`). Until 8.06 the notes sit under the sections in every Hex details (the pop-up's second column went with the sections).

**8.06 Notes on their own side**
- **S8-17** Hex details scrolls inside itself now: the sections' side is its own scrolling frame and the notes box scrolls itself; the containers (Paint's right panel, Annotate's panel, the pop-up) are stretched and just give it their height.
- **S8-18** It splits when at least 560 design pixels wide (two columns of about 270, the docked panel's content width); narrower, the notes go below the sections, six lines tall, at the bottom of the form (each part still scrolls on its own). So Paint's docked panel (305) and Annotate's (370) are one column, the pop-up (at least 640) is always split, and a popped-out Hex details now starts 600 wide so it opens split (it was as wide as the panel); sized narrower it goes to one column.
- **S8-19** The divider (the 8.02 kind) sets the sections' share, from the middle, each side kept at least 200 pixels; one setting `details_split` (a fraction) for every Hex details.
- **S8-20** "Notes" folds like a section, in both layouts (its fold is in `details_sections`); split and folded, its side shows just the header. With no hex to edit there are no notes. The pop-up's notes no longer start 24 lines tall: they fill their side.

**8.07 Toolbar order and names, Fill into the Paintbrush**
- **S8-21** Shift+drag with the Paintbrush fills only from the hex pressed (one "Fill" undo step); the rest of the drag does nothing, so a fill never spreads by accident. A plain click or drag still paints.
- **S8-22** A key the user gave the Fill command is dropped for good (`shortcuts.REMOVED`), not kept as an unknown command; every other change of theirs stays. R is free.
- **S8-23** Names everywhere: "Paintbrush" and "Icon Stamp" (buttons, tooltips, Shortcuts and Help, hints, the Icons panel's "Icon Stamp (S or 3):" line, which now follows the key instead of a fixed "(6)", the "No icons" note). Internal ids stay "paint" and "stamp", so saved keys still match.

**8.08 Palettes and the + hexagon**
- **S8-24** Built-in order: Terrain & Biomes (default, `pal_terrain`), Muted Terrain, Basic (`pal_default`, the old Default), Political. Maps that chose Default keep it (as Basic); a map with no palette, or a missing one, gets Terrain & Biomes.
- **S8-25** The Paintbrush now starts on the default palette's first swatch (deep water, linked), not the old Default's light blue. The toolbar's palette box is 17 characters wide so "Terrain & Biomes" fits.
- **S8-26** The + hexagon is a button at the strip's right end, outside the part that scrolls, so it stays in view; tooltip "Add a swatch to this palette".
- **S8-27** On a built-in palette it asks (yes/no): "“Terrain & Biomes” is built in, so it can't change. Make an editable copy, “Terrain & Biomes (copy)”, and add the new swatch there?"; Yes makes the copy (its own "New palette" step, kept even if the swatch is then cancelled) and switches to it.
- **S8-28** The new swatch is made in the swatch editor before it exists (`DraftSwatchSession`): color (Choose...) or photo (a new Photo... button, needs Pillow), name, tags (picked from every tag, without the 7.04 "Also add..." question, since nothing is painted with it yet) and icon layers; it starts as the color being painted with (grey for Air or Void). The editor shows OK and Cancel; OK adds it at the end, as one "New swatch" step (`add_swatch` takes tags and icons now), picks it for painting and scrolls the strip to it.
- **S8-29** Annotate's strip shows the + too; there it says palettes are edited in Paint (S4-17).

**8.09 Icon palettes**
- **S8-30** Icon palettes live in `hexmap/icon_palettes.py`. A stamped icon links to its palette icon by id (`Icon.link`, the link "All copies" already used); palette icon ids are unique across palettes (a copy's icons get new ids).
- **S8-31** Built-ins, in order: Shapes (the default; 11 shapes), Arrows (an arrow every 30 degrees, named by the clock, "Arrow to 12 o'clock"..., then 6 double arrows), Monochrome (10 shapes in white and in black), Letters & Numbers (A to Z, 0 to 9), Symbols (? ! $ # & @ * % = ~, ASCII so every font has them). The Stage 2 starter presets keep their ids in them (p_arrow is 3 o'clock, p_text is A, p_number is 1), so old stamps stay linked. The Icon Stamp still starts on the star.
- **S8-32** The user's presets become one icon palette, "My icons", in `user_data/icon_palettes.json`, made once when that file doesn't exist yet, with the same ids; `icon_library.json` is left as it was for older builds. The icon editor's "Save as preset..." became "Save to icon palette..." (and "... (including position)..."): it goes to the Icon Stamp's palette when that is yours, else to "My icons" (made if missing), and links the icon to it.
- **S8-33** Icon palettes get their own manager, Edit > Icon Palettes... (also "Edit icon palettes..." at the end of the dropdown): Use, New, Duplicate, Rename, Delete, Up, Down (your palettes among yours) and Keep in my icon palettes; the icons as a grid of thumbnails with New icon..., Edit... (View... when built in), Remove, Earlier and Later. All undoable, Paint only (edit kind "icon palettes" replaces "presets"). No import or export file for icon palettes.
- **S8-34** Maps carry copies of the custom icon palettes used with them (picked while the map is open, or holding an icon stamped on any Level or Scale) as "icon_palettes", and the one on show as "active_icon_palette"; both are written only when used. Your own copy wins over the map's; a missing one falls back to Shapes.
- **S8-35** Paint's toolbar has two rows: the modes, tools, Undo, Redo and Clear paint on top, and the current tool's options (palette dropdown, strip, +...) under them across the whole width. A strip asks for its items' width, so the + follows the last item and stays at the right only when the strip scrolls; Annotate's strips are at most 320 pixels. The toolbar shows the stamp's icon at the right, as it shows the current swatch.
- **S8-36** The icon strip: click picks (and picks the Icon Stamp), drag drops onto the map, right-click on an icon of your own palette: Edit icon..., Rename..., Remove from palette. A dot marks an icon that keeps its position; the status bar names icons (Annotate: tooltips). The Icons section keeps "Icon Stamp (S or 3): Star", "Stamp at the hex center" and a hint.
- **S8-37** Palette icons open in the icon editor's single-icon mode with Name and "Keep its position" under the picture; edits are undo steps and don't change icons already stamped (they carry their look, S2-14); one that doesn't keep its position stays at the center. The + starts from the stamp's icon; on a built-in palette it asks "“Arrows” is built in, so it can't change. Make an editable copy, “Arrows (copy)”, and add the new icon there?" ("New icon palette" step, then "New palette icon").
- **S8-38** Annotate's Icon Stamp options: the icon palette dropdown, the strip (its + says icon palettes are Paint's) and "At the hex center".

**8.10 Icons carry tags**
- **S8-39** A palette icon keeps its tags under the key "tags" (with its other keys, as "keep_position"); placed icons never carry it. A hex has the tags of the palette icons its own icons link to (`doc.icon_tags`), after its color tags and before kept and rule tags; a missing palette icon (or one unlinked from its copies) gives none, and the hex keeps the icon. Changing an icon's tags works everything out again, as a swatch's tags do. Stamping an icon brings its tags into the map.
- **S8-40** Small hexes don't take their big hex's icon tags: icons aren't inherited (S6-22), and an icon marks one spot, not every small hex inside.
- **S8-41** "Hexes that already have this icon" are those, on every Level and Scale, with an icon of the same look (shape, text, colors, size, rotation, reflection, opacity, shadow, clip; not place or name) that isn't linked to it; Yes relinks them, in the same undo step ("Icon tags"). The question names every tag just added: "Also add “capital” to the 1 hex that already have this icon?"
- **S8-42** "Link icon to tag" is a menu button in the Icons section: the Icon Stamp's icon first, then a submenu per icon palette ("(has tags)" marks icons that carry some); an icon opens a dialog to tick its tags. A built-in icon can't change: OK copies its palette ("Shapes (copy)", reused if it exists, matched by look) and gives the copy's icon the tags; if the Icon Stamp held the built-in icon it moves to the copy's (without picking the Icon Stamp). Paint only.
- **S8-43** The icon editor's single-icon mode (Edit icon..., the manager's Edit..., the +) has a Tags area (Add..., Remove), the strip and the manager name an icon's tags ("tags: capital, city"). Hex details marks them "icon" (tooltip "From the icon “Town (Places)”"); right-click offers "Block on this hex (its icon doesn't add it here)" and "Let its icon add it again"; the hover window and the Showcase card say "[icon: Town (Places)]".

**8.11 The Tag brush's strip**
- **S8-44** The strip (`hexmap/ui/tag_strip.py`, on the shared `Strip`) shows the pinned tags, then the brush tag if it is neither pinned nor recent (so the strip always shows it), then up to 8 recently brushed tags. "Used" means a Tag brush stroke began with it (add or remove); choosing a tag doesn't count. Pins and the recent list are settings (`brush_pins`, `brush_recent`, tag ids, newest first, 16 kept); tags the map doesn't have are skipped but stay in the settings.
- **S8-45** A chip is a rectangle in the tag's look color (its own or its nearest ancestor's, as the Tags tree shows; only tags with Advanced on have one), dark or light text as reads better; a plain chip otherwise; the brush tag's chip is outlined; pinned chips have a small blue corner.
- **S8-46** The + opens a menu: "New tag..." (Paint only, greyed in Annotate), then the tag tree as nested menus (a tag with children is a submenu whose first entry is the tag itself); the tag chosen is pinned and becomes the brush tag. Right-click a chip: "Unpin “city”", or "Pin “city”" on a recent one. Pinning is a setting, not an undo step, so Annotate can pin too.
- **S8-47** The Tag brush's options row (Paint and Annotate) holds the strip and the "Add tag" / "Remove tag" choice. Clicking a chip selects the tag in the Tags tree and picks the Tag brush.

**8.12 Erase's legend**
- **S8-48** The legend (`hexmap/ui/erase_legend.py`) reads `map_view.ERASE_MODES`, so it can't disagree with what a click does: the mode's name in bold (the undo label, "Erase paint" for a plain click), then eight chips, Paint, Icons, Tags, Name and notes, Fields, Attachment, Keep and Block, Links, lit in the hover outline's color when they go and dim when they stay (some with a tooltip, e.g. Paint "with the tags and icons its color brings"), then the keys ("Shift: icons  Ctrl: tags ...", Cmd and Option on macOS). Annotate's toolbar has the same legend with the keys on a line under it (it replaces Annotate's two-line Erase hint).
- **S8-49** It follows the modifier keys from anywhere in the main window (not only over a hex) and on pointer moves; a stroke shows the mode it began with until it ends. On Linux the Alt key's release can come as Meta (both Mod1): Meta now counts as Alt there, so the legend and the hover outline (7.09) don't stay on Alt's mode.

**8.13 Moving hexes: the model**
- **S8-50** `doc.move_plan(hexes, delta, mode)` says what a move would do without doing it (`MovePlan`: mapping, moved, overwritten, outside); `doc.move_hexes(...)` does it as one undo step ("Move hexes", "Swap hexes", "Duplicate hexes"), edit kind "move" (new), which Annotate allows like its other hex edits (S4-16); Showcase refuses it. A move is a translation by an axial (dq, dr), so a selection keeps its shape.
- **S8-51** Destinations must be hexes shown on screen; if any isn't (off the map, or outside a dive), nothing moves (no growing the map, unlike auto-expand).
- **S8-52** Move: the places left are blank, with no stored hex (below the top Scale they show their big hex again); the destination's content is lost and its links go from both ends. Swap: the hexes at the destination slide back along the move into the places left empty, so a block moved one hex over rotates; far apart it is a plain swap; nothing is lost. Duplicate: copies take no links; the originals keep theirs; the destination's content (and links) are lost, even where a destination is one of the originals.
- **S8-53** Every link end anywhere (any Level) at a moved hex follows it, two-way and one-way, including links between hexes that move together.
- **S8-54** Only the Scale on screen moves: a big hex's small hexes stay where they are (they belong to the land there; those with nothing of their own show the big hex now above them), and small hexes move on their own sheet.

**8.14 The Move tool**
- **S8-55** The tool (`hexmap/ui/move_tool.py`) is "Move", place 5 (V or 5), pointer a four-way arrow. Pressing a shown hex starts a drag (Paint and Annotate; Showcase refuses); a hex in the selection takes the whole selection, any other hex goes alone.
- **S8-56** The ghost is a stippled copy of the hexes' fills outlined in the mode's color, snapped to the grid: Move blue (the accent), Swap amber, Duplicate green, and red with "Can't drop here" when any hex would land off the map; the pointer changes with it (exchange, plus, X).
- **S8-57** Ctrl (Cmd) duplicates, Shift swaps, both together duplicate (Ctrl wins); Alt is left out (it dives, S6-27). The mode follows the keys as they go down and up during the drag; the keys held at the drop decide.
- **S8-58** The options row (Paint's second row, Annotate's toolbar, wrapped at 420) says the mode and what the drop will do: "Move 3 hexes: 1 will be overwritten", "Swap 3 hexes with the 1 hex there", "1 hex would land off the map"; idle it says how to use the tool. The status bar says what happened ("Duplicated 3 hexes (1 overwritten).").
- **S8-59** When the moved hexes were the selection, the selection goes with them (to the copies, for a duplicate). Esc cancels and keeps the selection; letting go over their own place does nothing. Help > Controls and the tool hint describe it.

**8.15 Imported images: image layers**
- **S8-60** Image layers live in `hexmap/images.py` (ImageLayer; ImageView holds the eye and %, kept apart from undo as a Level's). An image's place in the stack is its slot, the number of Levels above it; images in the same slot keep their list order. Where it lies is in base Scale hexes (one hex = the step between two base hex centres): centre x, y from base hex (0, 0)'s centre, width, height, and rotation in degrees clockwise; it also keeps the Scale it was added on and a lock (for 8.16).
- **S8-61** In the map: one top-level key, "image_layers" (top first; id, name, asset, pixels, x, y, width, height, rotation, scale, slot, and locked, shown, opacity when not the default), and the pictures under `assets/images/`, named by content (16 hex digits of SHA-1), stored without compression like photos. Older versions keep both (an unknown key; any asset outside assets/photos/). A picture no image uses is left out at the next save but kept for the session, so undoing a delete finds it.
- **S8-62** Import: File > Import Image... (after Save As) and "Add image..." (a third row of the Layers buttons); the photo file types. A PNG or JPEG up to 4096 pixels on its longer side, needing no EXIF turn, is stored byte for byte; anything else is turned upright and shrunk to 4096: with transparency as PNG, a JPEG as JPEG (quality 90), any other as PNG. The name is the file's name without its extension. Without Pillow the app offers to install it first (as photos do).
- **S8-63** A new image goes right under the working Level, so its paint draws over the picture and its empty hexes show it (the tracing case), shown at 100%, fitted (proportions kept, centred) inside the part of the map on screen (the screen and the hexes' bounds overlapping); it is picked in Layers; one undo step "Add image NAME".
- **S8-64** Layers: an image row is warm grey and says "image" ("picture missing" when it can't be read); clicking it picks it without changing the working Level; then Rename..., Move up, Move down and Delete act on it (Delete asks, and can be undone); Move up and down go one row, past images and Levels alike, and dragging rows (7.12) works the same. "Add above" and "Add below" stay about the working Level: "Add below" puts the new Level right under it, over images there. Deleting a Level leaves images where they were among the others. A note under the list says what images are, or that they need Pillow. Eye and % as a Level's (view changes, not undo steps). Everything else is Paint only, as Levels (the refusal now says "Changing the Levels, Scales or image layers").
- **S8-65** Drawing: Tk can't mix colors through transparency, so a picture is drawn over the hexes' colors and photos and under their icons, labels and outlines, and each hex lets it through as much as the Levels drawn above it there leave (a fill at opacity o lets 1 - o through, Void hides it, empty hexes and Air let it all through); it dims with "Dim others" and the hexes around a dive. Under the working Level the grid's gaps show over the picture; over the working Level the picture covers them. Icons always draw over images. With a part-transparent Level above an image the mix is close, not exact.
- **S8-66** Speed: tiles of 256 map pixels, only near the canvas; the moved and scaled picture is cached per tile (160 kept), each tile keeps its mask so painting a hex redraws only that hex of it, and tiles ahead of a pan are drawn between pan steps. No tile pixel is fully clear (alpha 1 of 255): Tk remakes a list of clear runs on every change, and gap lines made that 15 to 40 ms per painted hex. Painting with an image under the Level: 1 to 3 ms.
- **S8-67** Without Pillow a map with images opens, edits and saves; each image shows as a dashed outline with its name and "Install Pillow to see this image", and opening says so in the status bar.

**8.16 Imported images: placing them on the map**
- **S8-68** On another Scale an image is drawn where its land is: Scale k's map pixels are base hexes times UNIT x hex size / Scale k's hex size, the same frame `hex_point` uses, so both fits line up. Below the base only the hexes on screen show it (the one dived into, and the six around when shown, dimmed like them).
- **S8-69** "Show images on other Scales" is in the View section (under Gaps) and the View menu (after Elevation Shading), one setting kept between sessions (`images_other_scales`, on); it works in every mode, Showcase and export as set. Off, an image shows only on the Scale it was added on (the base if that Scale is gone).
- **S8-70** Picking an image in Layers shows its frame on the map (dashed, in the accent color) with square corner handles and the round knob on a stalk past the top edge, as the icon editor draws them; the pointer shows what a drag does (four-way arrow inside, sizing at corners, exchange at the knob). While an image is picked, a press inside it or on a handle is the image's, not the tool's; anywhere else the tool works. Esc (not dragging) goes back to the working Level; Esc while dragging leaves the image where it was. Handles show in Paint only.
- **S8-71** Resizing keeps the opposite corner where it is; Shift keeps the proportions (the larger stretch wins); the smallest size is 0.05 hexes. Turning follows the pointer around the centre; Shift snaps to 15 degrees. Each drag is one undo step ("Move image", "Resize image", "Rotate image"). While dragging, a move slides the drawn tiles; a resize or turn shows a quick preview (the whole picture at its opacity, hexes not hiding it) until the drop draws it properly.
- **S8-72** Under the buttons, while an image is picked: X, Y (its centre), Width, Height (base Scale hexes, steps of 0.5) and Rotation (degrees, 0 to 359, wrapping), each committed on Enter, leaving the box or its arrows as one "Place image" step (a box's steps join up); a Lock box ("Lock image" / "Unlock image" steps). Locked: the boxes grey out, the frame is muted with "Locked" and no handles, and the tools work over it.
- **S8-73** Export "As shown" draws the image layers as the screen does (over the hexes, under icons and labels, each hex letting them through as on screen), in 1024-pixel pieces to keep memory down; "This Level only" leaves them out. Help > Controls has a line for the handles.

**8.17 The launcher: Click here to start.exe**
- **S8-74** The launcher (`launcher/launcher.c`, Unicode, wWinMain) follows standing rules section 1: pythonw on PATH, then `pyw -3`, then %LOCALAPPDATA%\Python\bin\pythonw.exe, then the registered Pythons (HKCU, then HKLM 64- and 32-bit views), newest version first, by WindowedExecutablePath or pythonw.exe in InstallPath; duplicates once. Each is checked first by running `-c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3, 9) else 9)"` (up to 20 s, no window); one that fails is skipped.
- **S8-75** main.py starts from the exe's folder (also the working folder) with everything after the exe's name passed along as typed; PYTHONIOENCODING=utf-8 so the log is UTF-8; output and errors go to %TEMP%\Hex Map.log, made new each launch. If the app ends with an error within 30 s, a box shows the log's last 1,800 characters (from a line start) and the log's path; a clean quick exit shows nothing; after 30 s the launcher leaves. No usable Python: a box says to install Python 3.9 or newer from python.org (with "Add python.exe to PATH") or run `py main.py`. main.py missing next to it: a box says to keep the exe in the Hex Map folder.
- **S8-76** Resources: the icon (`launcher/hexmap.ico`, 16 to 64 pixels from the 64-pixel `assets/icon.png`), a manifest (asInvoker, Windows 10/11, per-monitor DPI, Common Controls 6), version information "Hex Map launcher (Stage 8)", 8.0. Built with Zig 0.17.1 (`-municode` added to the standing rules' command): 72 KB, x64, GUI subsystem (checked with pefile, and by a unit test when the exe and pefile are there). The exe is built, not kept in git (`.git/info/exclude`).
- **S8-77** Tested under Wine 9.0 with a stand-in pythonw (`launcher/wine-test/`, kept so later stages can run it): found on PATH with a dropped map passed along and the right working folder, found in the registry, the error box with Python's message, and the no-Python box. Wine here needed `/run/user/0` made first (it aborted without it).
- **S8-78** main.py already opened a map given on its command line (`py main.py mymap.hexmap`), so nothing was added; a GUI test starts main.py that way and checks the map opens.
