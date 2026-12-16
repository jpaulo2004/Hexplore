# Stage 14: Gemini's pieces, their files and hook-ups

Made in 14.01 by the Stage 14 Claude developer. Read `AGENTS.md` first. Gemini builds two
pieces, one at a time, each on its own branch from `main`: **Find**, then **image layers'
handles and crop mode, with File > Import Image...**. Everything else in Stage 14 is
Claude's. Each piece fills only the files below; what the rest of the app gives it is
already there (the hook-ups). A change a piece needs elsewhere goes in its reply.

Until a piece's module says `export const BUILT = true`, nothing of it shows (Edit >
Find..., `Ctrl+F`, the Find section and bar, File > Import Image..., the Layers section's
Add image...). Setting it to true is the piece's last change.

## Piece 1: Find (branch `gemini-14-find`)

**What it is, as today:** the left panel's **Find** section and the **Find bar** that floats
over the map in Annotate and Showcase: search the hexes by text (name, notes, fields) and
tags, list what is found, go to a hex, highlight the found hexes and dim the others.

**Its files:**
- `hexmap/door_find.py`: its requests, `OPS = {name: fn(engine, screen, args)}`, merged
  into `hexmap/door.py`'s `OPS` (as `door_tools.OPS` is). A request runs on the engine's
  thread; `engine.doc` is the map (`Document`), `screen` the asking screen (its selection,
  its view). Raise `door.RequestError("words")` to refuse.
- `hexmap/screen/find.js`: `BUILT`, and `start(ctx)` (below).
- `hexmap/screen/find.css`: its styles (linked from `index.html`).
- `tests/test_find_stage14.py`: the engine's tests (no browser).
- `tests/test_screen_find.py`: the browser's tests, with the word tests of the Find section
  and the Find bar (skipped until built).

**The hook-ups** (`hexmap/screen/main.js`, "Gemini's pieces"): `start(ctx)` is called once,
as the screen starts, if `BUILT`; it returns `{focus(), clear(), active()}`.

| Hook-up | What it gives | How a test uses it |
|---|---|---|
| `ctx.section` | the Find section (a `Section` of `panels.js`): fill `ctx.section.body`. First in the default order, stashed at first (`panel_layout.py`), folds and stashes as every section | `hexplore.frame.stash.unstash('section:Find')`, then `[data-section='Find']` |
| `ctx.bar` | the Find bar's floating panel (a `Floater` of `floating.js`, key "find", title "Find", 370 px wide, top right): fill `ctx.bar.body`; its header has close and stash | `hexplore.pieces.find.showBar(true)` shows it (14.09 shows it in Annotate and Showcase); `.hx-float[data-panel='find']` |
| `ctx.showBar()` | opens the Find bar as the app does (`showFindBar(true)`), so it stays open from Annotate to Showcase and back until it is closed (added by the Stage 14b check) | `Ctrl+F` in Annotate |
| `clear()`, `active()` (yours) | the app clears the search when another map opens, and opens the Find bar when a mode starts with a search on (added by the Stage 14b check) | |
| `focus()` (yours) | run by `Ctrl+F` (command `find.focus`, Southpaw the same) and Edit > Find... | `hexplore.commands.run('find.focus')` |
| `ctx.setFind({hexes, dim, outline})` | what the map shows: `hexes` the found hexes `[[q, r], ...]` on the sheet shown; `dim` fades every other hex toward the background (drawn into the map's tiles once; never on hover); `outline` rings each found hex in pink on the marks canvas, under the selection (the old screen's `find_hexes`, `dim_others`, `find_outline`) | `hexplore.map.setFind({hexes: [[3, 4]], dim: true, outline: true})`; `hexplore.map.find` |
| `ctx.goToHex([q, r])` | selects the hex and centers the map on it (the old screen's `go_to_hex`); returns a promise | `hexplore.pieces.find.goToHex([3, 4])` |
| `ctx.coordMode()` | the coordinate style in use: "Axial", "Cube" or "Offset" | |
| `ctx.frozen()` | true while Space freezes hover effects (13.09): a hover effect of Find reads it | |
| `ctx.link`, `ctx.ask(op, args)` | the engine: `ask` sends a request and shows its answer's `note`, or its refusal, in the status bar; both return a promise of `{ok, value, error}` | |
| `ctx.onChange(fn)` | `fn(message, kind)` for each snapshot ("snapshot") and change ("change") the engine sends (`message.map`, `message.looks`...) | |
| `ctx.settings()`, `ctx.setSetting(k, v)` | the settings the screen has; a setting the screen may set must be in `door.SCREEN_SETTABLE` (ask the director for a new one) | |
| `ctx.theme()`, `ctx.mapInfo()`, `ctx.note(text)` | the theme, what the map is (Levels, Scales, undo), a line in the status bar | |
| `ctx.map`, `ctx.frame`, `ctx.tips` | the map, the frame (`frame.checkbox`, `frame.radio`...), tooltips: `ctx.tips.add(el, text)` | |

**The specification (as today):** `hexmap/legacy_ui/find_panel.py` (the section),
`hexmap/legacy_ui/overlay_column.py`'s `FindBar` (the bar), `set_find_results` and
`go_to_hex` in `hexmap/legacy_ui/app.py`, the old drawing's find layer and dimming
(`hexmap/legacy_ui/render.py`: `find_hexes`, `dim_others`, `find_outline`, `draw_find`,
`_dimmed`), and the engine's `Document.search(text="", tag_ids=())` in `hexmap/model.py`.

**Its words:** `docs/planning/legacy-inventory/section-find.json` and `find-bar.json` (with
their pictures). The word tests in `tests/test_screen_find.py` check them.

## Piece 2: image layers' handles and crop mode, with File > Import Image... (branch `gemini-14-images`)

**What it is, as today:** in Paint, the image layer picked in the Layers section's list
shows its frame and handles on the map: drag to move, the handles to size and turn, crop
mode to crop; under the list, the picked image's controls (X, Y, Width, Height, Rotation,
Lock, Crop, Reset crop, and their folding description); File > Import Image... and the
Layers section's Add image... add a picture as an image layer (Pillow needed for most
formats, as today).

**Its files:**
- `hexmap/door_images.py`: its requests (`OPS`, as above).
- `hexmap/screen/imagehandles.js`: `BUILT`, and `start(ctx)` (below).
- `hexmap/screen/imagehandles.css`: its styles (linked from `index.html`).
- `hexmap/screen/images.js`: Stage 12's drawing of image layers (`ImageLayer`), which the
  piece changes for its previews and crop mode.
- `tests/test_images_stage14.py`: the engine's tests.
- `tests/test_screen_images.py`: the browser's tests, with the word test of the picked
  image's controls (skipped until built).

**The hook-ups** (`main.js`, "Gemini's pieces"): `start(ctx)` is called once if `BUILT`; it
returns `{importImage(), pick(id), press(e, x, y), double(x, y), leaving(),
modeChanged(mode)}`.

| Hook-up | What it gives | How a test uses it |
|---|---|---|
| `importImage()` (yours) | run by File > Import Image... and the Layers section's Add image... (command `file.import_image`; no key, as today) | `hexplore.commands.run('file.import_image')` |
| `pick(id)` (yours) | called when the Layers section's image rows pick an image, or none (null) | `hexplore.pieces.images.pick(id)`: the same call without the Layers section |
| `ctx.picked()` | the image picked, or null | `hexplore.pieces.images.picked()` |
| `ctx.pickImage(id)` | picks an image, or none (null), as a click on its row does: the Layers rows follow, and `pick` is called (added by the Stage 14b check) | |
| `ctx.needPillow(question, then)` | offers to install Pillow with the engine's question (`door_pillow.needed`'s answer), and runs `then` once it is in (`hexmap/screen/pillow.js`, added by the Stage 14b check) | `pillow.start`, `pillow.follow` and `pillow.cancel` with `deps.INSTALL_COMMAND` a stand-in |
| `press(e, x, y)` (yours) | a left press on the map is offered to it first (map pixels from the map's top left); return true when it was on a handle or the picked image, and the tool doesn't get it | |
| `double(x, y)` (yours) | a double-click on the map is offered to it first, with any tool; return true when it was on the picked image (it starts crop mode, and the hex's window doesn't open) (added by the Stage 14b check) | |
| `leaving()` (yours) | called before another mode is asked for: crop mode keeps its crop, a drag stops (added by the Stage 14b check) | |
| `ctx.map.handles` | the handles' canvas (`ctx.map.handlesCanvas`), over the map's tiles and under the marks: push a drawer `fn(ctx2d)` (CSS pixels of the map); it is drawn with the marks (on hover and with the view, never with the map); `ctx.map.marksChanged()` draws it again | `hexplore.map.handles` |
| `ctx.box` | the box under the Layers section's list (14.03 puts it there) for the picked image's controls | `hexplore.pieces.images.box`; `[data-section='Layers']` |
| `ctx.mode()`, `modeChanged(mode)` (yours) | the mode ("paint", "annotate", "showcase"): handles show in Paint only (S6-4). 14.09 brings the modes and calls `modeChanged` | |
| `ctx.images` | the image layers as drawn (`images.js`'s `ImageLayer`) | |
| `ctx.link`, `ctx.ask`, `ctx.onChange`, `ctx.settings`, `ctx.setSetting`, `ctx.theme`, `ctx.mapInfo`, `ctx.note`, `ctx.map`, `ctx.frame`, `ctx.tips` | as for Find | |

The system's Open window for a picture is the engine's (`hexmap/native.py`, tkinter's, as
for Open Map...): ask the director for a request in `door.py` if one is needed beyond
`door_images.py`.

**The specification (as today):** `hexmap/legacy_ui/image_handles.py` (handles, crop mode),
`hexmap/legacy_ui/image_tiles.py`'s `preview` and `crop_preview`,
`hexmap/legacy_ui/layers_panel.py`'s place box (`_build_place_box`, `show_place`, Lock,
Crop, Reset crop), `import_image` and `require_pillow` in `hexmap/legacy_ui/app.py`, and the
engine's `hexmap/images.py` (`drag_place`...) and `hexmap/model.py`'s image functions
(`image_layer`, `set_image_view`, `add_image`, `set_image_place`, `set_image_crop`,
`set_image_locked`).

**Its words:** `docs/planning/legacy-inventory/section-layers-image-picked.json` (the Layers
section with an image picked: its controls are under the list). The word test in
`tests/test_screen_images.py` checks the whole section, so its `differs` lists what the
Layers section has that isn't the piece's, if anything.

## Before a piece goes on `main`

A Claude check (a Claude Code session the director starts, standing rules section 2) runs
the whole suite once, on Python 3.12 with Pillow, in Chrome, with the piece's word tests
passing, then merges the pull request onto `main`. Gemini's tests are part of the suite
from then on.
