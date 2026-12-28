# Stage 15: check Gemini's whole stage, and put it on main

For one Claude Code session at claude.ai/code (the repo `jpaulo2004/Hexplore`, the branch
`main`). Written by the director on 2026-12-18. The owner chose this check on 2026-12-16:
"Claude checks at the end (Recommended)".

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser screen
in `hexmap/screen/`. You have no earlier context: everything you need is here and in the repo.
Another AI, Gemini, built all of Stage 15 on its own branch. Your job: check it, fix what is
listed here and what breaks the house rules, test it the way a person uses it, and put it on
`main`.

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply. Ask me first only before deleting anything that isn't named here.
- "As today" means what the old tkinter screen does, with its exact words. Its code,
  `hexmap/legacy_ui/`, is the specification: read it, never change it, and don't remove it in
  this check (I review Stage 15 first).
- Where this file and another doc disagree, this file wins.

## The stage

- **Branch** `gemini-stage-15`: 17 commits by Gemini, "15.01 ..." (`9ae024f`) to "Stage 15:
  the reply" (`7e59f50`), made from `main` at `c1ed370`.
- **Its brief:** `ai-docs/planning/stage-15-prompt.md`. **Its hand-off:** `ai-docs/handoffs/stage-15-handoff.md`.
  **Its reply and memory:** `ai-docs/planning/stage-15-reply.md`,
  `ai-docs/planning/stage-15-progress.md`.
- **Gemini's test run:** Windows 11, Python 3.13 with Pillow, headless Edge: 1,058 tests, all
  passed, 1 skipped (the real-keys test, which needs X). Nobody has run it on Linux, on
  Python 3.9, or without Pillow.
- **What the director checked** (2026-12-18): every commit's author is
  `330095434+jpaulo2004@users.noreply.github.com`; nothing in `hexmap/legacy_ui/` changed, and
  nothing outside it imports it; the menus are in the old screen's order; the colors written
  in the new code are fallbacks for theme variables, or the map's and themes' own data; the
  export upload checks the Host, the Origin and the secret, takes a single-use token, caps the
  size at 64 MB, and writes only to the path the Save window gave. Screenshots 06, 07, 08, 13
  and 14 match the old windows and the map. The director ran no tests.

## 1. Set up and read

- Read `CLAUDE.md`, `AGENTS.md`, the brief down to "The steps" (then each step's section as
  you check it), `ai-docs/handoffs/stage-15-handoff.md`, and `ai-docs/planning/standing-rules.md` sections 0, 3
  and 5.
- Fetch the branch with enough history (`git fetch --depth=60 origin
  +refs/heads/gemini-stage-15:refs/remotes/origin/gemini-stage-15`), check it out as
  `gemini-stage-15`, and work on it.
- Pythons: `uv python install 3.9 3.12`, and four venvs outside the repo: each Python with
  and without Pillow (pefile in all four). Chrome: `HEXPLORE_CHROME=/usr/bin/google-chrome`.
  Run under `xvfb-run -a` if Xvfb is there.
- The suite: `python -m unittest discover tests` from the top folder, about 15 minutes. Send
  the output to a file outside the repo and read the summary and the failures only.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`.

## 2. Run the suite four ways, before changing anything

Python 3.12 with Pillow, 3.12 without, 3.9 with, 3.9 without. Write down each summary line
and every failure, error and skip by name. Then fix what fails (section 3 and on).

## 3. Fix what is known

1. **Dragging in the icon editor is slow:** 166 to 172 ms a step (Gemini's `editordrag` row),
   because every pointer move asks the engine (`editor.drag_move`) and waits. Make a drag draw
   on the screen alone, as the image handles do (`hexmap/screen/imagehandles.js`), with the
   number boxes following it, and send one request at the drop: one undo step. Target: a step
   under about 16 ms at 2,500 hexes and 33 ms at 10,000 (standing rules section 3, Speed).
   Measure it again with the same row.
2. **A file of mine got into the branch:** `user_data/tag_library.before-stage9.json` (in
   15.10). Something run from the repo set the tag library aside in the repo's `user_data/`.
   Remove the file, find what wrote it, and make sure no test writes to the repo's
   `user_data/` (use a temporary folder, as the other tests do).
3. **Em dashes:** one in a docstring in `tests/test_stage15.py` ("Icon editor engine
   session"), one in `ai-docs/handoffs/stage-15-handoff.md`. Search all the text the branch adds for others.
4. **The toolbar between 1,100 and 1,280 px:** 15.11's + and Custom... made the Swatch Tool's
   row wider, and Gemini moved `test_the_strip_scrolls_when_narrow` from 1,100 to 1,200 px.
   Check at 1,100 px and at 1,280 px, in Paint and in Annotate, that nothing in the toolbar
   overlaps, is cut off or can't be reached. Fix the layout if it does, and put the test back
   at 1,100 px if the row fits there.
5. **The Palettes window:** with a built-in palette picked, View..., Rename and Delete are
   greyed out, where today's window has them enabled (screenshot 08 beside the old picture).
   Do what today's does (`hexmap/legacy_ui/palette_dialog.py`).
6. **In a light theme,** the icon editor's "Underneath: icon from tag ..." line over its
   picture is hard to read (screenshot 13, bottom right). Make it readable in every theme, as
   today's is.

## 4. Test what a person does

Gemini wrote one long test for each window. Add the tests below where they aren't there
already, in `tests/test_stage15.py` and `tests/test_screen_stage15.py`, by doing what a person
does (clicking, typing, undoing, closing, opening again). Fix what fails. Never skip, loosen
or delete a test to make it pass.
- **Auto-tag Rules,** the worst thing this window can do is lose a person's rules: with
  changes not kept, every way out (Close, Esc, switching to Annotate, New Map, Open Map...,
  Quit), each with each answer. Yes keeps them as one undo step; No puts the rules, the map
  and the rule library back as they were; Cancel keeps the window open and changes nothing.
- **The icon editor:** each of the three "Apply edits to" choices changes what it should and
  undoes in one step; a drag is one undo step; the tag window's Set... with OK and with
  Cancel.
- **Export:** open the saved PNG and JPEG with Pillow and compare the colors at hex centers
  with the map on screen: pointy-top and flat-top, the whole map and the visible area, this
  Level only and As shown, the smallest size and the largest allowed. A PNG is see-through
  over Air and Void. The map on screen doesn't move or change during an export.
- **Picture icons:** choose one (with Pillow), save the map, open it in an engine with empty
  user data, and see the same picture; the same through an icon palette; the map file still
  opens in an engine that doesn't know picture icons, keeping the icon.
- **Palettes:** Export... then Import... of a `.hexpalette` gives the same palette, photos
  included.
- **Shortcuts:** a changed key works at once in the menus, a tooltip, Help > Controls and its
  tool; Swap and Move on a key that is taken.
- **Every window** opens and closes with the modes as today (`_close_windows` and each
  `open_...` in `hexmap/legacy_ui/app.py`).

## 5. Check what no test does

- **House rules:** no fixed colors in the new CSS and JavaScript other than fallbacks for
  `--hx-...` variables and data; no new keyboard shortcuts; the engine does the work and the
  screen shows what it is sent; no lines of explanation under controls and no words of its own
  beyond today's; code that runs on Python 3.9 with the standard library only; no dead code;
  nothing outside `hexmap/legacy_ui/` imports it.
- **Speed:** run `dev-tools/perf12.py` at N=50 and N=100 and compare every row with
  `ai-docs/handoffs/stage-14-handoff.md`, "Performance", and with `ai-docs/planning/stage-14b-check-reply.md` for
  the Find and image rows (both measured on Linux in Chrome, as you will). List each row more
  than about a quarter slower, and fix what Stage 15 made slower.
- **Screenshots:** run `dev-tools/shot15.py all`, look at every picture beside the old one,
  in the dark and the light theme, and fix and remake what is wrong.

## 6. Put it on main

- Commit your fixes on `gemini-stage-15`, a commit for each kind of fix, each named
  "Stage 15: checked, <what>".
- `main` has moved (this file). Merge `origin/main` into the branch (no rebase or squash:
  Gemini's commits stay in the history), then run the suite again on Python 3.12 with Pillow.
- Add a section "Claude's check" to `ai-docs/handoffs/stage-15-handoff.md`: what you fixed, the four test runs,
  speed compared, and what is still untried on Windows. In `CLAUDE.md` and `AGENTS.md`, the
  lines that say Stage 15 is being built now say it is built and checked, and that nothing
  else is under way.
- Push the branch, then `git push origin gemini-stage-15:main` (a fast-forward). Check with
  `git ls-remote origin`. If a push to `main` is refused, don't work around it: leave the work
  on the branch and say so.
- Don't delete branches (the director does), don't rebuild the launcher unless its code
  changed, and don't change `hexmap/legacy_ui/`.
- If you run short partway, push what works and say in your reply what is left.

## 7. Your reply

Save it as `ai-docs/planning/stage-15-check-reply.md` in a last commit of its own ("Stage 15: the
check's reply"), pushed to `main` (to the branch if `main` refuses). The director reads it
there, so I don't have to copy anything. Then end your reply in the chat with the same text
in one box fenced with four tildes (~~~~) on their own lines, and nothing after it. In it, in
this order:
1. "Claude Code: the check of Stage 15".
2. The branch's last commit, and `main`'s commit now.
3. The four test summaries as printed, with every failure, error and skip by name, before and
   after your fixes.
4. Each fix, one line, with its file.
5. The tests you added, one line each.
6. Speed: the rows that changed, Stage 14 beside Stage 15.
7. Choices I would notice when using the app, one line each, with Gemini's that still hold.
8. What is still untried on Windows (the system's Open and Save windows, the color chooser,
   anything else), and anything you couldn't do.
9. The link to GitHub's zip of `main`'s last commit before the one that adds this reply:
   `https://github.com/jpaulo2004/Hexplore/archive/<commit>.zip`.
