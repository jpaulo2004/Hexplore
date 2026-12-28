# Stage 14b: check Gemini's Find and image layers, and put them on main

For one Claude Code session at claude.ai/code (the repo `jpaulo2004/Hexplore`, the branch
`main`). Written by the director on 2026-12-16. Lines marked "(confirmed 2026-12-16)" are
the user's picks.

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser
screen in `hexmap/screen/`. You have no earlier context: everything you need is here and in
the repo. Another AI, Gemini, built two pieces of the app, each on its own branch. Your job:
check each one, fix what is listed here and what breaks the house rules, and put it on
`main`. One session does both (confirmed 2026-12-16).

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply box. The one thing to ask me first: before you delete anything.
- "As today" means what the old tkinter screen does, with its exact words. Its code,
  `hexmap/legacy_ui/`, is the specification: read it, never change it.
- Where this file and another doc disagree, this file wins.

## The two pieces

| | Find (first) | Image layers (second) |
|---|---|---|
| Branch | `gemini-14-find`, commit `4b3221e` | `gemini-14-images`, commit `d378fb9` |
| Made from | `main` at 14.02 (`18c0386`) | `main` at 14.04 (`df96d43`) |
| Its files | `hexmap/door_find.py`, `hexmap/screen/find.js`, `hexmap/screen/find.css`, `tests/test_find_stage14.py`, `tests/test_screen_find.py` | `hexmap/door_images.py`, `hexmap/screen/imagehandles.js`, `hexmap/screen/imagehandles.css`, `hexmap/screen/images.js`, `tests/test_images_stage14.py`, `tests/test_screen_images.py` |
| Pull request | none | none |

The director checked on 2026-12-16: each branch holds one commit by
`330095434+jpaulo2004@users.noreply.github.com`, changes only its own files, and merges into
`main` (`1b8c8a7`, "Hexplore Stage 14") without a conflict. Nobody has run either piece
together with the finished Stage 14 yet, so expect some tests to need a change.

## 1. Set up and read

- Read `AGENTS.md`, `ai-docs/planning/stage-14-gemini.md`, sections 0, 3 and 5 of
  `ai-docs/planning/standing-rules.md`, and in `ai-docs/handoffs/stage-14-handoff.md` the part "Gemini's hook-ups
  and how the split went".
- Python 3.12 with Pillow and pefile (`uv python install 3.12`, a venv outside the repo,
  `uv pip install pillow pefile`). Set `HEXPLORE_CHROME` to Chrome (`/usr/bin/google-chrome`
  if it is there).
- Run the suite with `python -m unittest discover tests` (about 10 minutes), under
  `xvfb-run -a` if Xvfb is there. `main` at `1b8c8a7` gave 939 tests: 936 passed and 3
  skipped, the 3 being Gemini's word tests. Without Xvfb the real-keys test skips too.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`.

## 2. Find

1. Check out `gemini-14-find` and merge `origin/main` into it (no rebase or squash:
   Gemini's commit stays in the history).
2. Make the changes below, then section 4's checks.
3. Run the whole suite. Fix what fails because of this piece, and run it again if you
   changed code.
4. Commit as "Stage 14b: Find, checked", push the branch, then put it on `main` (section 5).

**In its own files:**
- **Coordinate style:** the results shown change at once when the coordinate style changes.
  Gemini asked for a new "coordMode" event; none is needed. `map.setCoordMode` already tells
  the map's "view" listeners, so use `ctx.map.on("view", ...)` and compare the style with the
  last one, as `main.js` does for Hex details (`detailsCtx.lastStyle`). That event also fires
  for other things: draw the rows again only when the style changed, and never search again.
- **Two tooltips come back, as today** (confirmed 2026-12-16; `find_panel.py` lines 60 and
  61): on the results, "The hexes found: click one to go to it"; on the tag list, "Find hexes
  with any of the tags picked (click to pick several)". Gemini left them out because the
  inventory doesn't list them. List them in the word test's `differs` with that reason, as
  `LAYER_ROW_TIPS` in `tests/test_screen_stage14.py` does for the Layers rows.
- **The Find section's word test** (`test_the_find_section_as_today`) failed on Gemini's PC:
  it leaves the left panel folded. Unfold it first (`hexplore.frame.showLeft(true)`). The
  section headers say today's words since 14.11, so they need no `differs`.
- **`focus()`** opens the Find bar with `ctx.bar.show()`, which the app doesn't know about,
  so the bar closes at the next mode switch. Use the `showBar` below instead.
- **Popped out (14.11 came after Gemini's branch):** when the Find section is popped out,
  Ctrl+F puts the cursor in its box where it is, without unfolding the left panel, as today
  (`focus_find` in `hexmap/legacy_ui/app.py`).

**In other files (confirmed 2026-12-16):**
- `hexmap/screen/main.js`: give `find.start` a `showBar` that runs `showFindBar(true)`, so
  the bar stays open from Annotate to Showcase and back. Add it to the hook-ups' table in
  `ai-docs/planning/stage-14-gemini.md`.
- `tests/test_screen_stage12.py`: two tests still expect no Find. `test_the_menus` needs
  Edit > Find... while `hexplore.pieces.find.built` is true (as it already does for Import
  Image...), and `test_keys_of_panels_this_screen_hasnt_are_kept` uses "section:Find" as its
  example of a panel this screen doesn't have: give it a key that no panel has.
- **A test of your own:** in Annotate, Ctrl+F opens the Find bar; it is still open in
  Showcase; its close button closes it; in Paint, Ctrl+F opens the Find section.

## 3. Image layers

The same four steps on `gemini-14-images`, after Find is on `main` (so you merge a `main`
that has Find). Commit as "Stage 14b: image layers, checked".

**In its own files:**
- **The word test** `ImagesWordsTest.test_the_picked_images_controls_as_today` needs the left
  panel unfolded and the two Layers row tooltips as its `differs`. Gemini's
  `LAYERS_OWN_DIFFERS` also lists three header tooltips: take those out, as the headers say
  today's words now. Once this test passes, `ImageControlsWordsTest` says the same thing:
  keep one of the two.
- **The crop bars stay black** (confirmed 2026-12-16): `BAR_COLOR = "#000000"` is today's
  (`hexmap/legacy_ui/image_handles.py`), with a rim from the theme. It is the one fixed color
  allowed in this piece; say so in a comment there.
- `imagehandles.js` picks an image through `window.hexplore.pieces.images.pick` in two
  places: use the `pickImage` below instead.
- `door_images.py`: remove the fallback in `_ask_image_path` once the method below exists.

**In other files (confirmed 2026-12-16):**
- `hexmap/native.py`: add `Native.ask_image_path(self, start=None)`, written like
  `ask_photo_path` (the title "Import Image", `PHOTO_TYPES`, `_in_front`), so the Open window
  comes up in front of the app on Windows.
- `hexmap/screen/main.js`: give `imageHandles.start` a `pickImage: (id) => pickImage(id)`,
  and add it to the hook-ups' table in `ai-docs/planning/stage-14-gemini.md`.
- `tests/test_screen_stage14.py`, `test_layers_words_as_today`: its `differs` says Add
  image... "shows once it is built". It shows now, so take those two lines out.

**Offer to install Pillow, as today** (confirmed 2026-12-16: "Offer the install now"). My PC
has no Pillow, and Gemini's piece only says "This feature needs Pillow."
- **The specification:** `require_pillow`, `after_pillow_installed` and `install_pillow` in
  `hexmap/legacy_ui/app.py`, and `PillowInstallDialog` in `hexmap/legacy_ui/dialogs.py`. The
  engine's half exists: `hexmap/deps.py` (`InstallJob`, `refresh_import_paths`,
  `manual_command`).
- **The words, exactly:**
  - The question: title "Pillow needed", text "This feature needs Pillow. Install it now?",
    with Yes and No.
  - The window: title "Installing Pillow"; "Installing Pillow with pip..."; "You can keep
    working while this runs."; a moving bar; pip's last line ("Starting..." at first, cut to
    70 characters as today); Cancel ("Cancelling..." once clicked).
  - A failure: title "Pillow install failed", with the summary, the command to run by hand
    and "Then restart the app.", as today's code puts them.
- **How it works:** once Pillow is in, what I asked for goes on by itself (the Open window
  comes up). The map can be used meanwhile. One install at a time: asking again shows the
  window already open. Cancel stops pip. Closing Hexplore during an install doesn't hang.
- **Where it goes:** one piece that other windows can use, not code inside
  `imagehandles.js`. Use it for Import Image..., Add image... and the tag window's photo
  Choose... (`tags.photo` in `hexmap/door_tags.py`), where today's screen asks the same
  question (the last one is the director's choice).
- **Safety:** the page can only ask to start, follow or cancel the install. The command is
  `deps.INSTALL_COMMAND` and nothing from the page goes into it. The requests keep the same
  checks as every other request. The install runs in the background, so the engine keeps
  answering.
- **Tests:** never run a real pip in the suite: give `InstallJob` a stand-in command. Cover
  yes, no, a success that goes on to the Open window, a failure, Cancel, and a second request
  while one runs.

**Once both pieces are in:**
- `README.md`: take both out of "Still to come", and check that what it says of Find, Import
  Image... and installing Pillow is true of the new screen.
- **Speed rows** in `hexmap/screen/perf.js` and `dev-tools/perf12.py`, described in its
  docstring like the others: a search typed into Find, from the key to its results and
  highlight drawn, with the pause before searching counted apart; and one step of dragging a
  picked image's handle. Measure both at 2,500 and 10,000 hexes (N=50 and N=100). The
  target for a drag step: under about 16 ms at 2,500 hexes and 33 ms at 10,000, and it never
  draws the whole map. Dim others may draw the map once per search, never on hover.
- **Screenshots** in `ai-docs/screenshots/stage-14/`, as new shots in `dev-tools/shot14.py`, from
  number 17 on: the Find section and the Find bar beside the old screen's pictures; Find with
  a search and Dim others on the map; a picked image with its handles, and in crop mode; its
  controls beside the old picture; the install question and window. Each in the default theme,
  and the handles and crop mode in a light theme too. Look at every picture yourself, and fix
  what looks wrong.

## 4. Check, for each piece, what no test does

- No fixed colors in its CSS or JavaScript (`#`, `rgb(` or `hsl(`), apart from the crop bars.
- No new keyboard shortcuts.
- The engine does the work, and the screen shows what it is sent. Every change to the map is
  one undo step, and a refused request leaves the map as it was.
- No lines of explanation under controls, and no words of its own beyond today's.
- No em dashes, and not the words "genuine" or "genuinely", in comments and new text. Words
  copied as today stay as they are.
- Code that runs on Python 3.9, the standard library only, no dead code left behind.
- Hovering and dragging never draw the whole map again, and holding Space freezes hover
  effects.

## 5. Put it on main

- Push the branch, then `git push origin <branch>:main`, a fast-forward. If `main` has moved,
  merge it into the branch and run the suite again first. Check with `git ls-remote origin`.
- If a push to `main` is refused, don't work around it: leave the finished work on the
  branch, start the next piece from that branch, and say so in your box.
- Don't delete the branches: the director does, once `main` holds them.
- Don't change `ai-docs/handoffs/stage-14-handoff.md`, the launchers or `hexmap/legacy_ui/`.
- If you run short partway, finish and push the piece you are on, and say in your box what
  is left.

## 6. Your reply

First save it in the repo as `ai-docs/planning/stage-14b-check-reply.md`, in a last commit of its
own ("Stage 14b: the check's reply"), pushed to `main` (if `main` refuses, to the branch you
are on). The director reads it there, so I don't have to copy anything. Save it as well if you
stop early, with what is left. Then end your reply in the chat with the same text in one box
fenced with four tildes (~~~~) on their own lines, and nothing after it. It must stand on its
own. In it, in this order:
1. "Claude Code: the check of Stage 14b, Find and image layers".
2. For each piece: its branch, its last commit, and whether `main` holds it; then `main`'s
   commit now.
3. The test summary as printed, for each piece, with every failure, error and skip by name,
   and whether the word tests ran and passed.
4. What you fixed or changed, one line each, with its file.
5. Choices I would notice when using the app, one line each, with Gemini's that still hold.
6. The speed rows' numbers.
7. The screenshots' names.
8. Anything you couldn't do or that is left.
9. The link to GitHub's zip of `main`'s last commit before the one that adds this reply:
   `https://github.com/jpaulo2004/Hexplore/archive/<commit>.zip`.
