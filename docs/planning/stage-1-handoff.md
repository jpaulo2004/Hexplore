# Stage 1 hand-off: foundation and tags

Stage 1 is built and tested. I have stopped here and will start Stage 2 once you
have tried it and confirmed.

## What I built

The single-file app is now a project folder (layout in the README). The model
(`hexmath.py`, `model.py`, `history.py`, `storage.py`, `deps.py`) has no tkinter
and is tested on its own. Everything the original app did still works: grid shapes
and orientations, coordinate labels, pan and zoom, the four paint tools, overlays,
the status bar readout, PNG/EPS export, DPI awareness and the scrolling sidebar.

1. **Pillow one-click install.** The app starts without Pillow. PNG export asks
   "This feature needs Pillow. Install it now?", runs `sys.executable -m pip install
   pillow` in a background thread with a progress dialog (Cancel works), makes
   Pillow importable without a restart, then finishes the export. A failure shows
   pip's error lines and the manual command. **Help > Install Pillow** does the same.
2. **Layout.** Collapsible left and right panels (click the thin strip with the
   arrow, or use the View menu). Left: Grid, View, Overlays, Tags, Tag priority, Find.
   Right: Hex details. Each sidebar section also folds by clicking its title. Panel
   states, folded sections and the window size are saved in `user_data/settings.json`.
3. **Save format v2.** `.hexmap` = zip with `map.json` (`"version": 2`) and `assets/`.
   Each hex stores paint (as a typed fill object, ready for photo fills), tags, name,
   notes, field values, hex-only fields and an attachment. Unknown keys at every
   level (map, grid, tag, field, hex) and any extra files in the zip are kept when
   saving. Version 1 `.json` maps open as imports. The map carries a copy of every
   tag it uses, plus their parents. `*` in the title, **File > New Map**, and
   Save / Don't Save / Cancel before closing, opening or starting a new map.
4. **Tags.** Tree of any depth with stable ids, optional colors, and fields (text,
   number, yes/no, pick from a list). Inheritance for search, filters, fields and
   colors; only assigned tags are stored. Color priority ranks the tag that supplies
   the color. Tag colors cover hand paint, which stays underneath. Global library
   plus map-only tags, starter tags on first run, a Treeview tag manager with every
   requested action, a priority list editor, the tag brush (key `5`) with an
   Add/Remove toggle and Shift to remove, and multi-select (Ctrl/Cmd+click,
   Shift+drag, Esc).
5. **Hex details.** Right panel and a pop-up (double-click) with a large notes editor,
   kept in sync. Typing in a field is one undo step. Multi-select edits all selected
   hexes and shows "(mixed)" where they differ, and a partial tick in the tag
   checklist. Attachments are links (file path or URL) that open in the default app
   or browser, with a warning when a file is missing.
6. **Hover window.** Floats over the map, starts bottom-left, drags by its header,
   remembers its position, never blocks the map, and updates in place without flicker.
7. **Find.** Search box (names, tags including descendants, notes, field values,
   ignoring case), tag filter with outlines and "Dim others", clickable results, Clear.
8. **Undo/redo.** One history for paint, fill, erase, tag assignment, tag library
   edits, priority and hex details. Ctrl+Z, Ctrl+Y, Ctrl+Shift+Z (Cmd on macOS). The
   Edit menu names the step ("Undo Tag brush"), and undoing back to the last save
   clears the `*`.

**Ready for later stages:** the renderer draws in layers (base fill, an `icons`
slot, find and selection highlights, hover, labels) and can draw without gaps or
labels. The map view has a `read_only` switch for Showcase mode, tested in the GUI
test. Tab and F1 to F3 are not bound.

## Test results

- 61 automated tests pass on Python 3.9.25 and 3.12 (Tk 8.6, Linux under Xvfb). The
  model tests also pass on a Python without tkinter. They cover everything the brief
  lists, plus the Pillow job, the tag library file and dirty tracking.
- The GUI smoke test drives the real window: painting, brushing, selecting, the
  details panel and pop-up, hover, find, the tag manager, collapsing panels,
  read-only input, save/open, the unsaved-changes prompt, v1 import, the Pillow
  dialog (success and failure) and closing.
- **A real Pillow install from inside the app** in a clean virtual environment:
  Pillow 13.0 installed in about 1.5 seconds, PNG export then carried on, and the
  window never froze for more than 0.1 seconds.
- I checked the layout in screenshots at 1440x900, 1366x768 and 2560x1600.
- **Performance** (software rendering under Xvfb, so a real Windows PC should be
  similar or faster):

  | Map | Full redraw | Pan step | Hover update |
  |---|---|---|---|
  | 2,500 hexes, all on screen, with labels and tag colors | 60 ms | 25 ms | 12 ms |
  | 10,000 hexes, whole map fitted | 105 ms | 10 ms | 13 ms |
  | 10,000 hexes, zoomed in | 16 ms | 3 ms | 2 ms |

  Panning moves existing shapes and redraws once you let go, so 25 ms per step is
  about 40 frames a second.

## Checklist for you to try

1. Run `py main.py`. The window opens with a grid, and the Tags section lists the starter tags.
2. Press `2`, paint a few hexes, then Ctrl+Z and Ctrl+Y.
3. Click "forest" in the Tags tree, press `5`, drag across your painted hexes: they turn green.
   Hold Shift and drag again: the tag comes off and your paint shows again.
4. Give one hex both "forest" and "desert". In **Tag priority**, move one above the
   other and watch the hex change color.
5. Press `1`. Click a hex, Ctrl+click two more, Shift+drag a box, press Esc. A plain drag still pans.
6. With one hex selected, type a name in the right panel, tick "city", enter a
   population and some notes. Ctrl+Z removes the whole name in one step.
7. Select several hexes and tick a tag: all get it, and fields that differ show "(mixed)".
8. Double-click a hex to open the pop-up. Edit the notes there and watch the right panel follow.
9. Move the mouse over hexes and read the hover window. Drag it by its header,
   close and reopen the app: it is where you left it.
10. In **Find**, type "forest", then pick tags in the filter list, tick "Dim others",
    and click a result.
11. In the Tags section try **+ Tag**, **+ Child**, **Edit** (color, fields) and the
    **More** menu (move, change parent, add to library). Delete a tag that is in use:
    it tells you how many hexes have it. Then undo.
12. Save with Ctrl+S. The `*` leaves the title. Change something and close the window:
    you get Save / Don't Save / Cancel.
13. Open a `.json` map from the old app.
14. Export a PNG. If Pillow isn't installed yet, say Yes and watch it install.
15. Collapse both panels with the thin arrow strips, resize the window, and restart:
    both are remembered.
16. Optional: copy a `.hexmap` file to another computer, or temporarily rename
    `user_data`, and open it. Its tags still appear (in orange if this library lacks them).

## Assumptions

Where the brief left a detail open, I chose the following. All of them are easy to change.

**Tags and the library**
- The tag tree shows every library tag plus this map's own tags. A library tag
  becomes "part of this map" when you use it on a hex or choose **Add to this map**.
  The map file stores copies of those tags and their parents.
- **Add to this map** includes a library tag in the map before it is used, so the
  map carries it and it gets a place in the priority list. **Remove from this map**
  undoes that for unused tags.
- When a map's copy of a library tag differs from your library, your library's
  version is used. Any keys the copy has that this version doesn't know are kept.
- Library tags that came with a map from another computer show in orange.
  **Add to my library** keeps them.
- New top-level tags default to the library. Children of map-only tags must be
  map-only. Library tags can't sit under map-only tags, because the library has to
  stand on its own. Map-only tags can sit under library tags.
- Library edits are saved to `user_data/tag_library.json` straight away, because the
  library is global, and they also mark the open map as changed. Choosing
  "Don't Save" for the map does not undo them.
- Deleting a tag also deletes its child tags, removes them from hexes together with
  their field values, and removes them from the library. Other maps keep their own
  copies. You can undo it.
- If the tag library file is damaged, it is renamed (not overwritten) and the
  starter tags are loaded, with a message.

**Priority and colors**
- The priority list belongs to each map and is saved in the map file. It holds the
  tags in this map. Newly added tags go to the top, children above their parents,
  so the tag you brush last wins until you reorder.
- Fill spreads over connected hexes that show the same color, so it stops at
  tag-colored areas. Paint applied under a tag color is stored, and the status bar
  says it is hidden.
- Erase removes hand paint only, never tags.

**Assigning tags and selecting**
- In Remove mode, the brush also removes the tag's children from the hex
  ("remove ocean" also removes "warm ocean"). The details checklist is exact: it
  unticks only the tag you click. Parents implied by a child show a dot, and
  ticking one assigns it explicitly.
- Shift+drag replaces the selection and Ctrl+Shift+drag adds to it. Multi-select
  gestures and double-click work with the Select tool.
- Selecting a tag in the tree makes it the brush tag but does not switch tools;
  press `5` to brush.

**Hex details**
- Removing a tag from a hex keeps that tag's field values (hidden), so adding the
  tag back restores them. They are saved in the file.
- With several hexes selected, the panel shows the fields that all of them share,
  and says how many others exist.
- A yes/no field that was never set shows as "No".
- Numbers are typed plainly (1200 or 2.5). Commas aren't accepted, because "1,5"
  means different things in different countries.
- Attachments are stored exactly as entered: a full file path, or a URL. Links
  starting with "www." open as https. Paths are not stored relative to the map,
  so moving files breaks the link. This is worth revisiting.

**Grid, files and display**
- Grid changes are still not undoable (as before), but they mark the map as changed.
  Hexes outside the current grid keep their data, are saved, and come back when the
  grid grows. Search ignores them.
- Opening an old `.json` map imports it: the title says "(imported)", and Save asks
  for a new `.hexmap` name, leaving the original file untouched.
- Saving writes to a temporary file and then swaps it in, so a failed save can't
  damage the existing map. No backup copies are kept.
- The undo history keeps 300 steps (as before) and is cleared when you open or start a map.
- The hover window shows up to 4 tag paths, up to 5 field values, the first 150
  characters of the notes, the attachment name, and axial plus offset coordinates.
  The status bar keeps all three coordinate systems. **View > Hover Window** hides it.
- The original "Selected hex" box now sits at the top of the right panel, with
  one extra line for the color shown and where it comes from.
- I added **View > Gaps Between Hexes**, so you can try the gapless drawing that
  Showcase mode will use.
- The tag filter in Find matches hexes with *any* of the chosen tags. Search text
  and the filter combine (both must match). The results list shows up to 1,000 hexes.
- On macOS and Linux, the manual Pillow command shows the Python name
  (for example `python3 -m pip install pillow`) instead of `py`.

## Known issues

- **Not run on Windows or macOS.** I tested on Linux only. The Windows-specific
  parts (DPI awareness, the taskbar icon, `os.startfile` for attachments, no console
  flash during the pip install) follow the original app's approach but are untested
  on a real Windows machine.
- On Linux system Pythons that block pip ("externally managed environment"), the
  one-click install fails and shows the manual command. Windows and macOS installers
  from python.org don't have this restriction.
- With 10,000 hexes on screen, each zoom step redraws in about 0.1 s, so zooming
  out over a huge map feels a little stepped. Zoomed in, it is quick.
- The tag tree has no drag and drop. Use **Move up/down** and **Change parent**.
- Ctrl+Z while typing undoes the whole field edit, not single characters.
- Tk's default Tab key behavior (moving focus between controls) is still active.
  Stage 4 takes Tab over for mode switching.
- The hover window can cover part of the map on small screens. Drag it away or hide it.

## Suggestions for Stages 2 to 4

- **Stage 2, icons without Pillow.** Tk can draw rotated text and transformed
  polygons by itself, so map icons could be drawn as canvas shapes, with Pillow
  only for photos and export. That would make Pillow optional for Stage 2 as well.
  The brief currently says icon transforms need Pillow; worth deciding.
- **Stage 2, which tag icons show.** Colors use "highest-priority tag wins". For
  icons, it may be more useful to show the icons of every tag on a hex (a city icon
  on a forest hex). Worth deciding before building.
- **Stage 2, "all copies" edits.** This needs icons to reference a shared definition
  (an icon in the library, with per-hex overrides) rather than being copied into each
  hex. I'd store them that way from the start.
- **Stage 2, performance.** Several icons per hex multiplies canvas items. I'd hide
  icons below a zoom threshold so 10,000-hex maps stay usable.
- **Stage 3, photo fills.** Cropped and tiled photos need images rendered per zoom
  level. I'd render one image per visible area and cache it by zoom step. The
  `.hexmap` assets folder and the typed paint object are ready for this.
- **Tags, exclusive groups.** An option on a tag such as "biome" so its children
  replace each other (brushing forest removes ocean) would avoid most priority
  surprises on terrain maps.
- **Tags, default priority.** The priority list is per map. A "use this order for
  new maps" option would save reordering on every map.
- **Attachments.** Optionally store paths relative to the map file, so a map and its
  documents can move together.
- **Stage 4.** The map view's `read_only` switch is in place. The details panel will
  need a matching read-only mode for Showcase. Full screen can use the window's
  `-fullscreen` attribute.
- Undoable grid changes would now be cheap to add, if you'd like them.
