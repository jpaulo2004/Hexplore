# Stage 2 hand-off: icons and the icon editor

Stage 2 is built on top of Stage 1 and tested. Every choice I made without asking
is listed with an id (S2-1, S2-2...) in `DECISIONS_TO_REVIEW.md`, so you can
correct any of them by id.

## What I built

- **Starter icons** (`hexmap/icons.py`): circle, square, triangle, diamond, hexagon,
  star, cross, X, ring, crescent, arrow, double arrow, line, and text (any short text
  or number). All are plain geometry drawn by the app; no image files or icon packs.
- **Icon style:** fill color, outline color and width, opacity, drop shadow.
- **Free placement:** each hex holds any number of icons in layers you can reorder.
  An icon's position and size are stored relative to the hex, so it zooms with the map.
- **Three ways to add icons:**
  - the **Stamp** tool (key `6`): click or drag across hexes; Shift+click removes;
  - dragging a thumbnail from the new **Icons** panel onto the map, which places it
    exactly where you let go;
  - **Add** inside the icon editor.
- **Icon editor** (Hex details > **Edit icons...**, or double-click the icon list):
  - a pop-up window with the hex drawn large in a hexagonal frame;
  - drag an icon to move it, drag a corner to scale, drag the round knob to rotate;
    hold Shift to snap the angle to 15 degree steps;
  - number boxes for X, Y, scale and rotation, plus left-right and up-down reflection;
  - shape, text, fill, outline, outline width, opacity, drop shadow and **Clip to hex**;
  - **Apply edits to:** "This hex only", "All copies", or "All hexes with these tags";
  - layers: Add, Duplicate, Delete, Up, Down; **Save as preset...** and **Unlink from copies**.
- **Tag icons:** the tag editor has a new **Icon** row (Set... / None) that opens the
  same editor for the tag's icon. Every hex with the tag, or a child tag, shows it.
  Like colors, icons are inherited from the nearest ancestor that has one, and the
  priority list decides between tags.
- **Your own presets:** saved icons appear in the Icons panel, are kept in
  `user_data/icon_library.json`, and can be renamed or deleted (right-click).
- **Undo:** stamping, dropping, every editor drag, number box and style change, layer
  changes, tag icons and presets are all on the same undo history. A drag is one step.
- **Hover window and details:** both list a hex's icons.
- **PNG export** draws icons with real transparency and shadows.

The renderer's `icons` layer sits between the base fill and the find/selection
highlights, as planned in Stage 1.

## Test results

- 76 automated tests pass on Python 3.9 and 3.12, with and without Pillow. New:
  icon geometry, transforms, clipping, round trips, presets, edit scopes, tag icon
  priority, and a GUI test that drives the stamp tool, drag and drop from the
  panel, and the editor's handles (move, corner scale, Shift-snapped rotation).
- Screenshots checked: map with icons, the icon editor, the Icons panel, the tag
  editor's Icon row, and a PNG export.
- **Performance with an icon on every hex** (software rendering under Xvfb):

  | Map | Full redraw | Pan step | Hover | Change a tag's icon |
  |---|---|---|---|---|
  | 2,500 hexes, labels and icons all on screen | 160 ms | 33 ms | 19 ms | 120 ms |
  | 10,000 hexes, zoomed out | 370 ms | 34 ms | 22 ms | 340 ms |

  Testing found that changing a tag's icon on a 10,000-hex map took 31 seconds;
  icons are now rebuilt in one pass for big updates, which brought it to a third of
  a second.

## Checklist for you to try

1. Click the star in the **Icons** panel (the Stamp tool turns on), then drag across
   some hexes. Ctrl+Z removes the whole stroke.
2. Shift+click a stamped hex to remove its star.
3. Untick "Stamp at the hex center" and click near the edge of a hex: the icon lands there.
4. Drag the crescent thumbnail onto the map and let go over a hex.
5. Select a hex with icons and press **Edit icons...** in Hex details. Drag the icon,
   drag a corner, and drag the round knob while holding Shift.
6. In the editor, change fill, opacity and drop shadow; tick **Clip to hex** and make
   the icon big enough to poke out of the hex.
7. Choose **All copies** and change the fill: every star on the map changes. Undo.
8. Choose **All hexes with these tags**, pick "biome", and change the size.
9. Press **Save as preset...**; your preset appears in the Icons panel. Right-click it
   to rename or delete it.
10. Edit the tag "mountain", click **Set...** next to Icon, make a triangle, and press
    OK: every mountain hex shows it.
11. Export a PNG and check the icons.

## Known issues

- **Opacity on screen is simulated.** Tk's canvas has no transparency, so a faded
  icon is mixed with the hex color underneath. Icons overlapping other icons don't
  show through each other. PNG export uses real transparency.
- **Text icons** can't be mirrored or clipped to the hex on screen (Tk limitations),
  and their outline is drawn as offset copies.
- With an icon on every hex, panning a 2,500-hex map runs at about 30 frames a
  second (40 without icons). Icons are hidden when hexes are under 11 pixels.
- Labels are still drawn above icons, so on small hexes a label can cover part of an
  icon. Turn labels off with `C` for a clean view.
- The editor works on one hex at a time. For many hexes, use the Stamp tool plus
  "All copies" or the tag scope.
- Same as Stage 1: tested on Linux only; Windows and macOS untested.

## Suggestions for the next stages

- Stage 3's photo adjustments will reuse this editor: the base photo will appear as
  the bottom layer of the hex.
- An "icon size follows hex size" option for text labels might be wanted once maps
  have many named places; at the moment text scales with the map like every icon.
