# AGENTS.md: for AIs working on Hexplore

Read this first. It is for Gemini and any other AI that works on this repo from outside
the user's Claude project.

## What Hexplore is

A map-making app for worldbuilding, tabletop RPG hex crawls, and board or war game design
(internally the Hex Map app, package `hexmap`). It is an **engine** (plain Python 3.9 or
newer, the standard library only, Pillow optional: `hexmap/` outside `hexmap/legacy_ui/`)
and a **screen** (HTML, CSS and JavaScript in `hexmap/screen/`, served by the engine,
with no build step and nothing from the internet). `py main.py` opens it.

The **old screen** (tkinter, `hexmap/legacy_ui/`) is frozen: nothing is built, changed
or tested in it. It is the specification. When a task says **"as today"**, the new
screen does what the old one does: its behavior from the code in `hexmap/legacy_ui/`
(`py main.py --legacy` opens it), its words from `docs/planning/legacy-inventory/`
(each piece's texts in screen order, tooltips included, and a picture).

The user's Claude project (every `claude/...` path the docs name) can't be read from
outside it. What you need from it is copied into the repo.

## The rules

`docs/planning/standing-rules.md` is a copy of the project's standing rules, which the
director keeps in step. Section 0 says which rules each AI follows; sections 3 and 5 are
the app's own rules.

## The files each piece owns (Stage 14b, Gemini)

`docs/planning/stage-14-gemini.md` has every file and hook-up in full.
- **Find** (branch `gemini-14-find`): `hexmap/door_find.py`, `hexmap/screen/find.js`,
  `hexmap/screen/find.css`, `tests/test_find_stage14.py`, `tests/test_screen_find.py`.
- **Image layers' handles and crop mode, with File > Import Image...** (branch
  `gemini-14-images`): `hexmap/door_images.py`, `hexmap/screen/imagehandles.js`,
  `hexmap/screen/imagehandles.css`, `hexmap/screen/images.js`,
  `tests/test_images_stage14.py`, `tests/test_screen_images.py`.

A piece changes **no other file**. A change it needs in another (the request table in
`hexmap/door.py`, `main.js`, `map.js`, `commands.js`, `keys.js`, `hexmap/shortcuts.py`,
`hexmap/model.py`, the tests' helpers, the README...) goes in its reply to the director,
who has it made.

## Git

- In the clone's own config: `git config user.name jpaulo2004` and
  `git config user.email 330095434+jpaulo2004@users.noreply.github.com`.
- Work on the piece's own branch, made from `main`; push it and open a pull request to
  `main`. **Never push to `main` and never merge:** only Claude merges pull requests.

## The tests

- On Windows: `py -m unittest discover tests` from the repo's top folder (on macOS and
  Linux, `python3 -m unittest discover tests`). The whole suite takes several minutes.
- The new screen's tests run in a headless browser that `tests/chrome.py` finds: Google
  Chrome, Chromium or Microsoft Edge where the app window would find them
  (`hexmap/app_window.find_browser`; on Windows, Edge first). Set `HEXPLORE_CHROME` to a
  browser's full path to use that one. Without a browser they are skipped.
- The old screen's tests (`tests/legacy_test_*.py`) no longer run.
- Each piece adds its tests to its own two test files: the engine's (no browser) and the
  screen's (in the browser). A piece built "as today" passes its **word test**:
  `as_today(page, piece, root, differs=None)` in `tests/stage12_helpers.py` checks that the
  new element shows every text of `docs/planning/legacy-inventory/<piece>.json`, in the
  same order, tooltips included, and no text of its own; `differs` lists each difference
  made on purpose, with its reason. The word tests are in the piece's screen test file,
  skipped until its module says `export const BUILT = true`.

## House rules a piece most often trips on

- **The tools' names:** on the toolbar Select, Swatches, Icons, Move, Erase, Routes,
  Portals; everywhere else the Swatch Tool, the Icon Tool, the Route Tool, the Portal Tool.
  What the Route Tool draws are routes; what the Portal Tool makes are portals. Nothing
  the user sees says Paintbrush, Icon Stamp, Tag Stamp, Tag Tool, brush, path or link
  (internal names such as `tool.path` stay).
- **No taglines:** no explanatory lines, hints or captions under controls unless the task
  gives their exact words. Tooltips are fine.
- **Keys:** every shortcut has an Orthodox key and its Southpaw mirror
  (`hexmap/shortcuts.py`); no new shortcuts unless the task names them.
- **Colors from the theme** (the `--hx-...` variables in `hexmap/screen/screen.css`),
  never fixed colors, in dark and light themes.
- **The engine does the work:** every change to the map is a request the engine runs
  (`Document.begin` and `commit`, so undo and the modes' refusals work); the words the
  old screen shows come from the engine. The screen draws what it is sent.
- **Only what works shows:** nothing stands in for what isn't built yet.
- **Writing:** no em dashes, and never the words "genuine" or "genuinely", in replies,
  docs, code comments and new app text; words copied "as today" stay as they are.
- **The standard library only,** no build step, nothing from the internet while Hexplore
  runs; code that runs on Python 3.9.
- **Ask before deleting anything** outside your own clone and branch.
