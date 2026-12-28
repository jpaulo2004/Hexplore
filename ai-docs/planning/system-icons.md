# System icons: the inventory for the icon redesign

Made 2026-11-22 by the director chat, from the Stage 8 code (the user's `C:\Users\Paulo\Downloads\hexmap-stage8`), because the user said the app's symbols are ugly and asked for "every single system icon so i can redesign it". The user got the pack as one zip, `hexmap-system-icons-stage8.zip`: `index.html` (the sheet), `contact-sheet.png`, `svg/` (each icon at real pixel size; `ID--state2.svg` is its pointer-over, chosen or locked state), `png/` (1:1 and @8x) and `app-icon/`. Each icon was drawn by the app's own drawing functions against a recording canvas, so the shapes are exact.

The user is redesigning them. **Redesigns should come back named by the ids below**, so a developer brief can say which code to change for each. Nothing has been decided about how the new icons will be drawn (Tk canvas shapes as now, or image files, which Tk 8.6 reads as PNG without Pillow); ask the user when the redesigns arrive.

## Things a brief will need

- **Sizes** (at 100% display scale; the app multiplies by its UI scale): header buttons 18 px; stash buttons 24 px with a 1 px border, the symbol in the middle 18 px; strip items 24 px; fold arrows 12 px in section headers, 14 px in fold strips and strips, 10 px in the Layers Advanced fold; checkboxes and tag swatches 14 px; the eye 18 x 11 px.
- **Colors:** one-color symbols are `MUTED` `#8b93a3`, `FG` `#e6e9ef` under the pointer (`SymbolButton._shade` in `hexmap/ui/symbols.py`). Theme colors are in `hexmap/ui/theme.py` and `hexmap/colors.py`.
- **Drawn twice:** the stash and dock symbols of the floating hover window are drawn by hand in `hexmap/ui/hover.py` (`HoverCard.layout`), apart from `symbols.py`; the six-dot grip is drawn in `floating.py` (`draw_grip`), `hover.py`, `mode_widgets.py` (`Grip`) and `Floater(side_grip=True)`. The icon editor's handles copy `image_handles.py`'s look.
- **Pixel-drawn** (into a PhotoImage, no image file): the Layers eyes (`eye.py`), the checklist checkboxes and the tag swatches (`widgets.py`).
- **Not system icons, left out:** Tk's and the system's own widgets (checkboxes and radio buttons in the sections, dropdown arrows, scrollbars, mouse pointers); map marks (selection, hover outlines, Find highlights, overlays, the Move ghost); the icon palettes' shapes, which link markers also use.

## Every icon

### Panel header buttons

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `close` | Close | 18 x 18 | Header of the Find bar, Showcase's card and every pop-out | `hexmap/ui/symbols.py, draw_symbol("close")` |
| `stash` | Stash | 18 x 18 | Header of every left-panel section, Hex details, the floating panels, the pop-outs and the hover window | `hexmap/ui/symbols.py, draw_symbol("stash"); drawn again by hand in hexmap/ui/hover.py (HoverCard.layout) for the floating hover window` |
| `popout` | Pop out | 18 x 18 | Header of every left-panel section and of Hex details | `hexmap/ui/symbols.py, draw_symbol("popout")` |
| `popout-window` | Make it a separate window | 18 x 18 | Header of a pop-out while it floats over the map | `hexmap/ui/symbols.py, draw_symbol("window")` |
| `popout-float` | Float it over the map | 18 x 18 | Header of a pop-out while it is a separate window | `hexmap/ui/symbols.py, draw_symbol("float")` |
| `dock` | Dock in the left panel | 18 x 18 | Header of the floating hover window (Paint only) | `hexmap/ui/symbols.py, draw_symbol("dock"); the hover window draws its own copy in hexmap/ui/hover.py (HoverCard.layout)` |
| `undock` | Float it over the map again (undock) | 18 x 18 | Header of the docked Hover section in the left panel | `hexmap/ui/symbols.py, draw_symbol("undock")` |

### Stash buttons (the symbol of each panel)

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `stash-find` | Find | 24 x 24 | Stash button for Find: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("find") inside a SymbolButton(boxed=True)` |
| `stash-layers` | Layers | 24 x 24 | Stash button for Layers: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("layers") inside a SymbolButton(boxed=True)` |
| `stash-grid` | Grid | 24 x 24 | Stash button for Grid: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("grid") inside a SymbolButton(boxed=True)` |
| `stash-view` | View | 24 x 24 | Stash button for View: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("view") inside a SymbolButton(boxed=True)` |
| `stash-overlays` | Overlays on selected hex | 24 x 24 | Stash button for Overlays on selected hex: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("overlays") inside a SymbolButton(boxed=True)` |
| `stash-tags` | Tags | 24 x 24 | Stash button for Tags: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("tags") inside a SymbolButton(boxed=True)` |
| `stash-priority` | Tag priority | 24 x 24 | Stash button for Tag priority: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("priority") inside a SymbolButton(boxed=True)` |
| `stash-icons` | Icons | 24 x 24 | Stash button for Icons: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("icons") inside a SymbolButton(boxed=True)` |
| `stash-details` | Hex details and Showcase's card | 24 x 24 | Stash button for Hex details and Showcase's card (same symbol): the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("details") inside a SymbolButton(boxed=True)` |
| `stash-hover` | Hover window | 24 x 24 | Stash button for Hover window (floating or docked): the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("hover") inside a SymbolButton(boxed=True)` |
| `stash-levels` | Levels and Scales bar | 24 x 24 | Stash button for Levels and Scales bar: the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("levels") inside a SymbolButton(boxed=True)` |
| `stash-square` | Fallback square | 24 x 24 | Stash button for Any panel without a symbol of its own (fallback): the row at the top of the left panel (Paint), or the floating "Stashed" tray (Annotate, Showcase) | `hexmap/ui/symbols.py, draw_symbol("...") inside a SymbolButton(boxed=True)` |

### Toolbar strips

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `plus-hexagon` | + hexagon (add a swatch or icon) | 24 x 24 | Right end of the palette strip, the Icon Stamp's icon strip and the Tag brush's strip | `hexmap/ui/symbols.py, draw_symbol("plushex")` |
| `air` | Air swatch | 24 x 24 | First two items of every palette strip (Paint's toolbar and Annotate's); the current-fill chip while painting with Air | `hexmap/ui/swatch_strip.py, draw_special()` |
| `void` | Void swatch | 24 x 24 | First two items of every palette strip (Paint's toolbar and Annotate's); the current-fill chip while painting with Void | `hexmap/ui/swatch_strip.py, draw_special()` |
| `swatch` | Color swatch, and chosen | 24 x 24 | Every color in the palette strip; the ring marks the swatch you paint with | `hexmap/ui/swatch_strip.py, SwatchStrip.draw_item()` |
| `tag-chip-pin` | Pinned tag chip (blue corner) | 46 x 24 | Tag brush's strip: the small blue corner on a pinned tag's chip | `hexmap/ui/tag_strip.py, TagStrip.draw_item()` |
| `icon-thumb-dot` | Icon thumb, keeps-position dot | 24 x 24 | Icon Stamp's strip and Edit > Icon Palettes: the hex behind each icon, and the blue dot on an icon that keeps its position | `hexmap/ui/icon_strip.py, draw_icon_thumb()` |

### Arrows, grips and corners

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `chevron-down` | Fold arrow, open | 14 x 14 | Left of every section title (open); Hex details sections | `hexmap/ui/widgets.py, Chevron("down")` |
| `chevron-right` | Fold arrow, folded / scroll right | 14 x 14 | Left of a folded section's title; the Layers section's Advanced fold; a strip's right scroll arrow; the right panel's fold strip | `hexmap/ui/widgets.py, Chevron("right")` |
| `chevron-left` | Panel fold arrow / scroll left | 14 x 14 | The left panel's fold strip; a strip's left scroll arrow | `hexmap/ui/widgets.py, Chevron("left")` |
| `grip-row` | Grip, two rows of three dots | 20 x 14 | Header of the hover window and of every floating panel (drag to move) | `hexmap/ui/floating.py, draw_grip(); the hover window draws its own in hexmap/ui/hover.py` |
| `grip-column` | Grip, two columns of three dots | 14 x 22 | Left end of Annotate's floating toolbar and of the Levels and Scales bar | `hexmap/ui/mode_widgets.py, Grip; hexmap/ui/floating.py, Floater(side_grip=True)` |
| `resize-corner` | Resize corner | 14 x 14 | Bottom right corner of a floating pop-out (drag to size it) | `hexmap/ui/floating.py, Floater(resizable=True)` |

### Layers section

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `eye-shown` | Eye, Level shown | 18 x 11 | Left of each Level's row in the Layers list | `hexmap/ui/eye.py, eye_image() (drawn pixel by pixel)` |
| `eye-hidden` | Eye, Level hidden | 18 x 11 | Left of each Level's row in the Layers list | `hexmap/ui/eye.py, eye_image() (drawn pixel by pixel)` |
| `eye-working` | Eye, the working Level | 18 x 11 | Left of each Level's row in the Layers list | `hexmap/ui/eye.py, eye_image() (drawn pixel by pixel)` |

### Checkboxes, color swatches and chips

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `check-off` | Checkbox: Off | 14 x 14 | Hex details > Tags checklist: tag not on the hex | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `check-on` | Checkbox: On | 14 x 14 | Hex details > Tags checklist: tag on the hex | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `check-mixed` | Checkbox: Mixed | 14 x 14 | Hex details > Tags checklist: on some of the selected hexes | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `check-implied` | Checkbox: Implied | 14 x 14 | Hex details > Tags checklist: not on the hex, but a child tag is | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `check-auto` | Checkbox: Auto | 14 x 14 | Hex details > Tags checklist: a rule adds it | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `check-kept` | Checkbox: Kept | 14 x 14 | Hex details > Tags checklist: a rule tag kept on this hex | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `check-blocked` | Checkbox: Blocked | 14 x 14 | Hex details > Tags checklist: blocked on this hex | `hexmap/ui/widgets.py, checkbox_images() (drawn pixel by pixel)` |
| `tag-swatch` | Tag color swatch | 14 x 14 | Beside a tag with a color in the Tags tree, Tag priority and the checklist | `hexmap/ui/widgets.py, swatch_image() (drawn pixel by pixel)` |
| `tag-swatch-inherited` | Tag color swatch, inherited (hollow) | 14 x 14 | Beside a tag that takes its color from a parent tag | `hexmap/ui/widgets.py, swatch_image(hollow=True)` |
| `legend-hex` | Overlay legend hexagon | 16 x 16 | Beside each checkbox in the Overlays on selected hex section, in that overlay's color | `hexmap/ui/widgets.py, legend_hex()` |
| `no-color-chip` | No color chip | 22 x 22 | The icon editor's Fill and Outline color chips when the color is none | `hexmap/ui/icon_editor.py, the color chips (self.swatches)` |

### Map handles

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `image-handles` | Image frame, handles, knob | 170 x 130 | On the map, round a picked image layer (Paint); the second picture is a locked image | `hexmap/ui/image_handles.py, ImageHandles.draw()` |
| `icon-editor-handles` | Icon editor box, handles, knob | 120 x 120 | The icon editor (and the swatch editor): round the icon layer being edited, over the hex's outline | `hexmap/ui/icon_editor.py, the editor canvas's redraw (draws the same handles as image_handles.py)` |

### App icon

| id | Icon | Size | Where | Drawn by |
|---|---|---|---|---|
| `app-icon` | App icon | 64 x 64 (ico: 16, 24, 32, 48, 64) | Title bar, taskbar, `Click here to start.exe` | `assets/icon.png`, `launcher/hexmap.ico` (built from it) |