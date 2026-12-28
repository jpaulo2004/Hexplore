# Stage 15 - The New Screen Update, part 4 (the windows)

The brief for the whole stage. One AI, Google's Gemini in Antigravity on the owner's Windows
PC, builds all of it, starting with no context. Written by the director on 2026-12-16. Lines
marked "(confirmed 2026-12-16)" are the owner's own picks or lines they approved.

**How to read this file:** read everything down to "The steps" now. Then read each step's own
section when you start that step, and the last two sections at the end. After your context
has been compacted, or in a new conversation, read `ai-docs/planning/stage-15-progress.md` and
this opening again before you go on.

---

## What Hexplore is, and what this stage does

Hexplore is a hex-map maker for worldbuilding, tabletop role-playing hex crawls and board
games. You paint hexes with swatches, stamp icons, draw routes, tag hexes and write notes.

- **The engine** is the Python package `hexmap/`: it holds the map and does all the work.
- **The new screen** is `hexmap/screen/`: HTML, CSS and JavaScript files the engine serves to
  an app window on the same PC. There is no build step, and nothing comes from the internet.
- **The old screen** is `hexmap/legacy_ui/` (tkinter), frozen. It is the specification.

The new screen has been built over three stages: the map, the tools, the panels. **This stage
builds the windows the old screen has and the new one doesn't:** Help, Shortcuts, Elevation
Shading, Themes, Placeholder Names, Auto-tag Rules, the icon editor, the swatch editor, the
three palette windows, Export, and what opens them. It adds one new thing: your own pictures
as icons.

**"As today" means:** do what the old screen does, with its exact words. Take a window's words
from `tests/legacy-inventory/<name>.json` (every text in screen order, tooltips and
menus included) with its picture `<name>.png` beside it, and its behavior from the code in
`hexmap/legacy_ui/`. Every window in this stage is as today unless its step says otherwise
(confirmed 2026-12-16).

## How you work

**On your own, to the end.** Don't ask questions. Where something isn't covered, do what the
old screen does; if it doesn't say either, make the sensible choice and write it down for the
hand-off. Stop only for what "When to stop" lists.

**Where.** Everything happens in the clone you are in (`C:\Users\jpaul\Documents\hexplore-gemini`)
and on the branch `gemini-stage-15`. You run commands without asking, so this is a promise you
keep: change, move or delete nothing outside that folder, and install nothing outside its
`.venv`.

**Git.**
- One commit for each step, named "15.NN <the step's title>", pushed at once to
  `origin gemini-stage-15`.
- Never push to `main`, never merge into it, never force-push, never rewrite pushed commits,
  never delete a branch. A Claude session checks the stage and puts it on `main` (confirmed
  2026-12-16).
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>` (set in the clone's
  own config).
- Keep out of commits: `.venv`, test output, browser profiles, `__pycache__`, and changes to
  `user_data/` (running the app from the clone writes there: `git checkout -- user_data`
  before you commit).

**Each step:**
1. Read its section, its inventory files and pictures, and the old code it names.
2. Build the engine's half with its tests, then the screen's half with its tests.
3. Open the new window in the headless browser, take a screenshot, and **look at it** beside
   the old picture: the same parts in the same order, nothing cut off, nothing overlapping.
   Look at a light theme too.
4. Run the whole test suite (below). Fix what this step broke.
5. Add the step's line to `ai-docs/planning/stage-15-progress.md`, commit, push, go on.

**The progress note,** `ai-docs/planning/stage-15-progress.md`, is your memory. Keep it short:
- "Done": one line a step, with its tests' summary line. A commit can't hold its own hash, so
  leave the hash out: `git log` has it.
- "Next": the step you are on, and what is half done.
- "For the hand-off": choices the owner would notice, as you make them.
- "Notes": what you learned that the next steps need (helpers you made, traps).

**Tests.**
- Python: `.venv\Scripts\python -m unittest discover tests` from the top folder. It takes
  about 15 minutes. Send the output to a file outside git and read only the summary and the
  failures, so it doesn't fill your context.
- While you build, run only your own test file.
- On `main` before this stage: 1,012 tests pass on Linux. On this PC a few failed before you
  came; step 15.01 deals with them. From then on every step ends with no failure.
- The screen's tests start Microsoft Edge or Chrome headless by themselves
  (`tests/chrome.py`). `HEXPLORE_CHROME` names another browser.
- Name your files `tests/test_stage15.py` (the engine) and `tests/test_screen_stage15.py` (the
  screen), a class per step. Write them like `tests/test_stage14.py` and
  `tests/test_screen_stage14.py`.
- **The word test:** every window built as today passes
  `as_today(page, "<inventory name>", "<css selector>", differs={...})` from
  `tests/stage12_helpers.py`, on the map `inventory_map` makes. `differs` lists each text left
  out, added or changed on purpose, with its reason. Never put a text there to make a test
  pass: fix the window.
- **Test what a person does,** not only that the window opens: click the buttons, type, undo,
  close, open it again. The last piece built here passed its tests, yet its Import Image...
  failed every time: the one test that really imported a picture had been skipped, because
  Pillow wasn't installed. A skipped test proves nothing.

## When to stop

Stop only if: git asks for a sign-in you don't have; the branch `gemini-stage-15` on GitHub
has commits your progress note doesn't know; a step would need deleting or changing something
outside your folder; or the same problem has beaten three different tries and the next steps
depend on it. Otherwise work around it, write it down, and go on.

If you stop, or run out of room or quota, first push what works and bring the progress note up
to date. The owner pastes the same prompt into a new conversation, and it carries on from the
note.

## The rules

`AGENTS.md` (read it now) and `ai-docs/planning/standing-rules.md`, sections 3 and 5 (read them
now). Those sections were written for Claude's own chats: where they talk about pushing to
`main`, briefs or hand-offs, follow this file. The ones that matter most here:

- **Nothing outside `hexmap/legacy_ui/` may import from it.** That folder is removed after this
  stage. When you need its logic (a session class, a help text, a check), write it in the
  engine as a plain module with no tkinter. Never change `hexmap/legacy_ui/`, and don't remove
  it in this stage (confirmed 2026-12-16).
- **The engine does the work.** The screen sends a request; the engine checks it, changes the
  map or the settings, and tells every screen what changed. The words the old screen shows
  come from the engine where they depend on the map. Refuse with `door.RequestError("words")`.
- **Every change to the map is one undo step,** with today's undo label, and a drag or a
  spinner held down is one step, not fifty (`merge_key`, `Document.begin` and `commit`).
  Settings (shortcuts, themes, shading, export's choices) are not undo steps, as today.
- **Modes:** each window opens and closes with the modes as today
  (`hexmap/legacy_ui/app.py`: `set_mode`, `_close_windows`, and each `open_...`; what a mode
  allows is `hexmap/modes.py`). A window the mode doesn't allow says today's message.
- **Colors come from the theme** (the `--hx-...` variables in `hexmap/screen/screen.css`),
  never fixed, in dark and light themes. A map's, icon's or theme's own colors are data, not
  fixed colors.
- **Words:** no lines of explanation, hints or captions of your own, anywhere. No em dashes,
  and never the words "genuine" or "genuinely", in code comments, docs or new text. Words
  copied as today stay exactly as they are.
- **No new shortcuts.** Every key this stage needs exists in `hexmap/shortcuts.py`.
- **The engine** uses the standard library only (Pillow optional) and runs on Python 3.9: no
  `match`, no `X | Y` types at run time. **The screen** has no build step.
- **Speed:** hovering, dragging and typing in a window never draw the whole map again, unless
  what is dragged changes the whole map (the shadows' light, for example).
- **Clear names, comments where the logic isn't obvious, no dead code.**
- **Every tag checklist** has the six tag buttons, New..., Child..., Rename..., Edit...,
  Move..., Delete..., and the line "New tags are made in Hex details or the Tags section." is
  gone, with nothing in its place (confirmed 2026-12-16). `TagPicker` in `tags.js` does both.

## What you build on

- **Requests:** `hexmap/door.py`'s `OPS` merges a table from each `door_*.py`:
  `OPS = {"name": fn(engine, screen, args)}`. Copy the style of `hexmap/door_tags.py`. Give
  each window its own `door_<window>.py`.
- **The user's files** are `engine.files` (`hexmap/session.py`, `UserFiles`): `settings`,
  `user_themes` and `theme_file`, `rule_library` and `rule_library_file`, `photo_store`, and
  the palette files, which save themselves after a change (`save_after`).
- **The document** (`hexmap/model.py`) already has nearly every edit you need: palettes and
  swatches, icon palettes, route palettes and styles, icons on hexes, rules and rule sessions
  (`start_rule_session`, `end_rule_session`), names (`set_naming`, `resolve_template`).
- **Windows on the screen:**
  - `messageBox` in `dialogs.js`: a window that blocks the rest until it is answered. `body`
    gives it any content, `before` checks before it closes. `markerwindow.js` is a small
    example, the tag window in `tags.js` a big one.
  - `Floater` in `floating.js`: a panel over the map that you can drag and that doesn't block.
    `DetailsWindow` in `details.js` is the example: no stash button, a Close at the bottom.
- **Pieces to reuse:** `TagPicker` and `hexplore.tagPiece` (`tags.js`), `dragReorder`
  (`panels.js`), `Description` (the line that folds to one line), `frame.checkbox` and
  `frame.radio`, `menus.popup`, `askText`, `tellBox`, `confirmBox`, `frame.tips.add`,
  `needPillow` (`pillow.js`: asks to install Pillow, then runs the request again),
  `PreviewCard`, the strips' chip drawing (`swatches.js`, `icontool.js`, `routetool.js`),
  `IconLayer` (`icons.js`), and the picture tools in `dev-tools/shot14.py`.
- **The system's Open and Save windows** are `hexmap/native.py` (`Native`): add a method for
  each new one, written like `ask_photo_path` and `ask_save_path`, so it opens in front.
- **Menus and commands** are in `hexmap/screen/main.js`: `frame.menubar.add(...)` and
  `commands.add(cid, fn)`. The old menus' order is in `hexmap/legacy_ui/app.py`,
  `_build_menu` and around it.
- **Texts that older tests expect to be missing:** `ANNOTATE_LATER` and `DETAILS_1408` in
  `tests/test_screen_stage14.py`, and others whose reason says "Stage 15". Take each out when
  you build its piece. `grep -rn "Stage 15" hexmap tests README.md` finds them.

---

## The steps

| Step | What it builds |
|---|---|
| 15.01 | Set up: Pillow, and the tests that fail only on Windows |
| 15.02 | The window piece, and the Help menu |
| 15.03 | Edit > Shortcuts... |
| 15.04 | View > Elevation Shading... |
| 15.05 | View > Theme > Edit Themes... |
| 15.06 | Edit > Placeholder Names... |
| 15.07 | Edit > Auto-tag Rules...: the builder |
| 15.08 | Auto-tag Rules: the library, Advanced mode, the commit question |
| 15.09 | The icon editor, on a hex and for a tag |
| 15.10 | Edit > Palettes... and the swatch editor |
| 15.11 | The Swatch Tool's +, Edit palettes... and Custom... |
| 15.12 | Edit > Icon Palettes..., and the Icon Tool's + and right-click |
| 15.13 | Edit > Route Palettes..., the style window, and the Route Tool's + and right-click |
| 15.14 | Your own pictures as icons |
| 15.15 | File > Export Image... |
| 15.16 | Speed, the launcher, the README, the hand-off |

### 15.01 Set up: Pillow, and the tests that fail only on Windows

- Make the virtual environment in the clone: `py -3 -m venv .venv`, then
  `.venv\Scripts\python -m pip install pillow pefile ziglang`. Add `.venv/` and your test output
  folder to `.git/info/exclude` (not to `.gitignore`).
- Run the whole suite once before changing anything, and write the summary and every failure
  in the progress note.
- **Fix what fails only here** (confirmed 2026-12-16). Known from earlier runs on this PC, all
  in `tests/test_screen_stage12.py` unless named: the keys and wheel reaching the page
  (`Step1203BenchTest`), Ctrl+S saying so (`test_save_with_ctrl_s_says_so`), every Stage 12 key
  in both layouts (`Step1212OrthodoxTest`, `Step1212SouthpawTest`), Tab kept from the browser
  (`Step1202KeysTest`), two clicks making a portal (`tests/test_screen_stage13.py`), and the
  launcher's icon (`tests/test_stage12.py`). Some may pass by now.
- For each, find out whether **the app** is wrong on Windows or **the test** is. The owner uses
  Windows, so a fault in the app matters more than the test: fix the app. Never skip or loosen
  a test to make it pass. Write one line on each in the progress note.

### 15.02 The window piece, and the Help menu

**The window piece:** one class in a new `hexmap/screen/windows.js` that every window of this
stage that doesn't block the map is built on, over `Floater`: a title, a body, a row of
buttons at the bottom, dragged by its header, kept inside the app window, as tall as its
content needs and scrolling inside when the app window is too small (1,280 x 720 must do), Esc
closes it, its place kept while the app is open. Opening it again brings it to the front. One
of each at a time. It knows its mode (closed as today when the mode changes), and it is told
when the map, the settings or the theme change so it can refresh.

**Help,** the last menu (as today):
- **Controls** (`help_text` in `hexmap/legacy_ui/app.py`; inventory `help-window`): the mouse
  controls and every current shortcut. It follows shortcut and layout changes while open. The
  text is worked out in the engine. Where a line is no longer true of the new screen, correct
  that line only, and list it for the hand-off.
- **Auto-tag Rule Syntax:** `SYNTAX_HELP` in `hexmap/rule_text.py`, in the same window.
- **Install Pillow...** (`menu_install_pillow`), with `needPillow`'s install window. Today's
  last message says "PNG export is ready.": after this stage Export doesn't need Pillow, so
  end it at "Pillow <version> is installed."
- **Show Warnings Again** (`show_warnings_again`) and **About** (`show_about`).

### 15.03 Edit > Shortcuts...

`hexmap/legacy_ui/shortcuts_window.py` (`ShortcutsWindow`, `KeyCapture`, `ask_conflict`);
`hexmap/shortcuts.py` does the work; inventory `shortcuts-window`. Command `edit.shortcuts`.
- The layout (Orthodox, Southpaw), the grouped list with Shortcut and Also, Set..., Add...,
  Clear, Reset, Reset all to defaults, and the question when a key is taken (Swap, Move or
  Cancel).
- The key press window takes the key as the app would: use `keys.js`'s spec, so Tab, F-keys and
  Ctrl combinations are captured and don't run their command or reach the browser. Esc cancels.
- A change works at once, everywhere: the menus' keys, the tooltips, Help > Controls, the tools.
  It is kept in the settings the old screen uses (`shortcuts`, `shortcut_layout`).
- The old list shows commands the new screen had no window for until now: every command in it
  must work by the end of the stage.

### 15.04 View > Elevation Shading...

`hexmap/legacy_ui/shading_panel.py` (its docstring describes the window, `LightPicker` the
picker); `hexmap/shadows.py`; inventory `elevation-shading-window`. It sits right under the
Elevation Shading tick in the View menu.
- The light picker: a hexagon in the map's orientation with thirteen places for the light. Click
  the nearest, drag the sun from place to place, A and D (Southpaw K and ;) step it while the
  picker has the focus.
- Every change shows on the map at once and is kept in the settings (`shadow_light`,
  `shadow_width`, `tree_shadows`, `tree_shading`, `tree_light`, `tree_width`). While the sun is
  dragged the map may redraw its shadows, but the window must not lag: send the latest place, not
  every one.
- The preview of hexes on the right uses the engine's shadow bands (`shadows.band_shapes`), not a
  second copy of the geometry.

### 15.05 View > Theme > Edit Themes...

`hexmap/legacy_ui/theme_editor.py` (`ThemesWindow`, `ThemeEditor`); `hexmap/themes.py`;
inventory `theme-editor-window`. It goes at the end of the Theme menu, after a line.
- The list shows all 23 built-in themes, under **Dark** and **Light** headings as the Theme menu
  does, then the user's own. The first line changes from today's "The window's colors: twelve
  themes built in, then yours." to **"The window's colors: the built-in themes, then yours."**
  (confirmed 2026-12-16).
- A theme of the user's goes under Dark or Light, in the menu too, by how light its background is
  (`Theme.is_light`; confirmed 2026-12-16).
- The editor: the name, the five main colors, the Advanced fold with every role and its "worked
  out" box, the live preview, and the readability warning, which never stops OK. Light themes are
  made and edited as well as dark ones; check that a light theme's worked-out colors come from
  the light rules.
- Changing a color changes only the preview until OK. OK saves the theme and uses it.

### 15.06 Edit > Placeholder Names...

`hexmap/legacy_ui/naming_dialog.py`; `hexmap/naming.py`; inventory `placeholder-names-window`.
Paint only.
- All maps or this map only, the template, the capitalization, the two live examples (the
  selected hex, following the selection on the map, and a test hex whose tags you tick), the
  preview list, the problems a template has, Save and Cancel.
- The default for all maps is the setting `placeholder`; a map's own is an undo step.
- The test hex's checklist is a `TagPicker` with its six buttons.
- Typing previews after a short pause; only the last answer is shown.

### 15.07 Edit > Auto-tag Rules...: the builder

`hexmap/legacy_ui/rules_window.py` (read its docstring first); `hexmap/rules.py`; inventory
`auto-tag-rules-window`. Paint only.
- This map's rules (New, Duplicate, Delete, Up, Down, the On column), and the builder for the one picked: Rule, On, WHEN with groups ("all of", "any of",
  "none of", "not all of") and the four kinds of condition (This hex, Neighbors, Field,
  Elevation) with every control each one has, THEN add tag, and the line that says how many
  hexes the rule tags.
- Every change shows on the map at once, inside a rule session: `start_rule_session` when the
  window opens, and nothing is an undo step until it is kept.
- The tag is picked from a list, as today. Its tooltip ends after "The tag this rule adds."

### 15.08 Auto-tag Rules: the library, Advanced mode, the commit question

The same window.
- **The library for all maps:** Add to map, Save rule to library, Remove
  (`engine.files.rule_library`, saved with `rule_library_file`).
- **Advanced mode?:** the rule as text (`hexmap/rule_text.py`), checked as you type, with today's
  message where it is wrong. A rule the builder can't show stays in text.
- **Apply,** and the question "Commit these changes?" when the window closes with changes: Yes
  keeps them as one undo step, No puts the rules, the map and the library back, Cancel keeps the
  window open. The same question comes when the mode changes, and before opening another map, a
  new map or quitting. Test each of those ways out: losing a person's rules is the worst thing
  this window can do.

### 15.09 The icon editor, on a hex and for a tag

`hexmap/legacy_ui/icon_editor.py` (`IconEditor`, `HexSession`, `ValueSession`,
`TagChoiceDialog`); inventory `icon-editor-window`.

This is the biggest window, and 15.10, 15.12 and 15.14 use it again. Build it once as
`hexmap/screen/iconeditor.js` with the old design: the window knows nothing of what it edits, and
a "session" on the engine's side (`hexmap/door_editor.py`) says what the icons are, what can
change and how a change is made.
- The picture: the hex with its paint and neighbors, the icons, and on the picked one a frame,
  corners to scale it and a round knob to turn it (Shift snaps to 15 degrees). Drag to move. One
  drag is one undo step.
- Every control in the inventory: layers (Add from the icon palettes, Duplicate, Delete, Up,
  Down), Shape, Text, Move X and Y, Scale, Rotate, Reflect, Fill, Outline, Outline width,
  Opacity, Plain background, Drop shadow, Clip to hex, and for pattern icons Color in place of
  Fill and Outline. Which controls show for which icon is in `_load_props`.
- Inherited icons (from tags, colors, the big hex) are listed and can be hidden but not edited, as
  today.
- "Apply edits to": this hex, all copies, or all hexes with chosen tags. Save to icon palette...,
  the same with its position, and Unlink from copies.
- **It opens from** Hex details' **Edit icons...** and a double-click in its Icons list, and from
  **Set...** beside Icon in the tag window (one icon held in memory, OK or Cancel).
- The icon shapes come from the engine (`looks.icon_def`), drawn with `IconLayer`: no second copy.

### 15.10 Edit > Palettes... and the swatch editor

`hexmap/legacy_ui/palette_dialog.py` (`PaletteManager`, `SwatchSession`, `DraftSwatchSession`,
`set_swatch_tags`); inventories `palettes-window` and `swatch-editor-window`. Command
`edit.palettes`, Paint only.
- The window: the palettes (built-in first, then the user's and the map's), each swatch as its
  chip draws it (pattern, inherited icons, photo), its Kind and Tags, and every button in the
  inventory. "Tags of the selected swatch" is a `TagPicker`. Built-in palettes can't change:
  Duplicate makes a copy.
- **Import... and Export...** of `.hexpalette` files (`storage.import_palette`,
  `export_palette`), with Open and Save windows in `native.py`.
- **The swatch editor** is the icon editor of 15.09 with a swatch session: the swatch's icons over
  its color, and under the picture its Name, Color, Photo... and Tags. Changing a swatch's tags
  asks what today asks (`set_swatch_tags`).
- Photos need Pillow: use `needPillow`.

### 15.11 The Swatch Tool's +, Edit palettes... and Custom...

- **The + at the end of the swatch strip** (`new_swatch` in `hexmap/legacy_ui/app.py`): a draft in
  the swatch editor; OK adds it at the end and picks it. On a built-in palette it first offers an
  editable copy, in today's words.
- **Edit palettes...** at the end of the palette picker's list.
- **Custom...** beside the current color: a paint color of your own (`choose_color`).
- All three in the toolbar's row and in Annotate's toolbar, which is the same row. In Annotate the
  + and Edit palettes... say today's message, as palettes are Paint's.

### 15.12 Edit > Icon Palettes..., and the Icon Tool's + and right-click

`hexmap/legacy_ui/icon_palette_dialog.py`, `icon_strip.py`, and `new_palette_icon`,
`edit_palette_icon` in `app.py`; inventory `icon-palettes-window`. Command `edit.icon_palettes`.
- The window, with its drawn thumbnails and every button. View... opens a built-in icon read-only.
- A palette's icon in the icon editor has its name, Keep its position and Tags under the picture.
  Changing its tags offers to link the icons already on the map (`ask_to_link`).
- The **+** at the strip's end, **Edit icon palettes...** at the end of the picker, and a
  **right-click** on one of your own icons: Edit icon..., Rename..., Remove from palette.

### 15.13 Edit > Route Palettes..., the style window, and the Route Tool's + and right-click

`hexmap/legacy_ui/path_styles.py` (`RoutePalettesWindow`, `PathStyleDialog`, `editable_palette`),
`path_tool.py`; inventory `route-palettes-window`. Command `edit.path_styles`.
- The window, and the **New route style** and **Edit route style** windows with their live preview
  over a few hexes, drawn with the engine's route geometry (`hexmap/route_joints.py`), and a
  `TagPicker`. The style window has no inventory file: take its words from the code, and write a
  test that lists them.
- The **+** at the strip's end, **Edit route palettes...** at the end of the picker, and a
  **right-click** on a style: Edit style..., Rename..., Delete, with today's questions about the
  routes that use it.

### 15.14 Your own pictures as icons

New: the old screen doesn't have it. The owner approved a mockup and these words on 2026-11-29.
- **"Image" joins the icon editor's Shape list,** last. With it picked:
  - under Shape, an **Image** row: the file's name and **Choose...** (the types photos take);
  - under that, two lines, word for word: **"Make sure to download a transparent image!"** and
    **"Pictures draw a little slower than shapes, so many on one map can slow panning."**
  - when the picture has no see-through pixels, the first line becomes, in the warning color,
    **"This picture has no transparent background, so it shows as a box. Make sure to download a
    transparent image!"**
  - Move X and Y, Scale, Rotate, Reflect, Opacity, Drop shadow and Clip to hex work as for any
    icon; Fill, Outline and Outline width are hidden, as for pattern icons.
- **Pictures are kept once, by their content,** as photos are (`hexmap/photos.py`): in the user's
  data and inside each map file that uses them, so a map carries its pictures. Shrink big ones as
  photos are shrunk, keeping transparency. Icon palettes in the user's data keep theirs too.
- **In a file,** write a picture icon so an older Hexplore keeps it without drawing it, the way a
  pattern icon is written (`Icon.to_dict`): an empty text icon with a key of its own.
- Choosing one needs Pillow (`needPillow`); drawing one doesn't.
- It works wherever icons do: stamped, saved to icon palettes, on swatches and tags, in menus, the
  strips, the preview card, Hex details, Showcase and Export.
- **Speed:** draw each picture once per size, turn and reflection, and reuse it. Measure a pan with
  1,000 picture icons on the map.
- Test a round trip: choose, save the map, open it in an engine with empty user data, and see the
  same picture.

### 15.15 File > Export Image...

`hexmap/legacy_ui/export_dialog.py`, and `export_image` and `_export_what` in `app.py`; inventory
`export-window`; the README's "Exporting". Command `file.export` (Ctrl+E), right after
Import Image... in the File menu.
- The window is as today: format, quality, area, Levels, what to show, the size and its last line,
  the same limit of 10 million pixels, and the choices remembered (`export` in the settings).
- **The new screen draws the picture** (confirmed 2026-12-16), with the same drawing code as the
  map on screen, so it matches it exactly. No Pillow. Draw it off screen, in pieces if it is
  large: the map you are looking at must not move, flash or change. Wait for every photo and
  picture to load first.
- What the picture holds is as today: no selection, hover, handles or Find marks; a PNG is
  see-through where Air and Void leave the background bare; a JPEG has the background color.
- The engine asks where to save (the system's Save window, first), then takes the finished file
  from the screen and writes it. Check the request like every other one (the secret, the Host and
  Origin), cap its size, and write only to the path the person just picked: the page never names
  a path.
- `hexmap/export.py` stays for now: older tests use it. Say in the hand-off that nothing in the
  new screen does.
- Test with real files: open the PNG and the JPEG with Pillow in the tests, and compare hexes'
  colors with the map on screen, on pointy-top and flat-top maps, the whole map and the visible
  area, this Level and all Levels, a small size and the largest.

### 15.16 Speed, the launcher, the README, the hand-off

- **Speed:** add rows to `hexmap/screen/perf.js` and `dev-tools/perf12.py` for a pan with 1,000
  picture icons, a step of dragging an icon in the icon editor, and an export of a 2,500-hex map.
  Run `dev-tools/perf12.py` at N=50 and N=100. The rows that were there before must be where they
  were (`ai-docs/handoffs/stage-14-handoff.md`, "Performance").
- **The launcher:** rebuild `Click here to start.exe` naming Stage 15, as `launcher/build.md` says
  (ziglang is in your `.venv`), and update the test that names the stage. It must still start the
  app here: double-click it once, see the window open, and close it.
- **Screenshots** in `ai-docs/screenshots/stage-15/`, made with a `dev-tools/shot15.py` written like
  `shot14.py`: each window beside the old picture, each in one light theme too, the picture-icon
  editor with both lines, and an exported picture beside the map. Look at every one.
- **The README:** every part this stage changes, "Still to come" first. Add what is new to Setup,
  Features and Exporting. It describes the app as it is, not the stage.
- **Every "Stage 15" left** in code, tests and the README is either done or removed, except the old
  screen's removal.
- Then "The hand-off" and "Your reply" below. Commit this step as "Hexplore Stage 15".

---

## The hand-off: `ai-docs/handoffs/stage-15-handoff.md`

At the top of the repo, shaped like `ai-docs/handoffs/stage-14-handoff.md`: what each step built; what is in the new
screen now beside the old one's windows; the test results; speed; **Try it** (a list the owner can
follow, one line each); **Choices you might notice** (every difference from the old screen, with its
screenshot); known issues; and "For the next stage" (what you made that others can reuse, and what
is left in `hexmap/legacy_ui/` that nothing needs any more).

Be exact about what you did not do or could not test. A gap you name costs the owner nothing; one
you hide costs them a day.

## Your reply

Save it as `ai-docs/planning/stage-15-reply.md` on the branch, in a last commit "Stage 15: the reply",
and push it. Nothing needs copying: the director reads it there. Two pages at most:
1. The branch and its last commit.
2. The test summary as printed, and every failure or skip by name.
3. Each step: done, or what is missing.
4. Choices the owner would notice, one line each.
5. Anything you changed outside the new windows, and why.
6. What you could not do, test or finish.

Then tell the owner in one short message that Stage 15 is done and that they can tell the director.
