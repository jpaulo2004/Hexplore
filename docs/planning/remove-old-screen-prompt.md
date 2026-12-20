# After Stage 15: remove the old (LEGACY) screen

For one Claude Code session at claude.ai/code (the repo `jpaulo2004/Hexplore`, the branch
`main`). Written by the director on 2026-12-20, to run only after the owner has reviewed
Stage 15 (the owner, 2026-12-20: "After my review (Recommended)").

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser screen
in `hexmap/screen/`. You have no earlier context: everything you need is here and in the repo.
Stages 12 to 15 rebuilt the old tkinter screen (`hexmap/legacy_ui/`) as the browser screen,
and Stage 15, checked, is on `main`. The rebuild plan ends with this job: once the new screen
does everything the old one did and I've reviewed it, the old screen and its tests go.

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply. Ask me first only before deleting anything that isn't named here.
- Where this file and another doc disagree, this file wins.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`. No em dashes, and
  never the words "genuine" or "genuinely", anywhere you write.

## 1. Set up, mark the old screen, run the suite

- Read `CLAUDE.md`, `AGENTS.md` and `docs/planning/standing-rules.md` sections 0, 3 and 5.
- Note the commit `main` is at: the last one with the old screen. Tag it `old-screen` and push
  the tag (`git push origin old-screen`). If the push is refused, don't work around it: use
  that commit's id wherever this file says the tag.
- Pythons: `uv python install 3.9 3.12`, and two venvs outside the repo: 3.12 with Pillow and
  3.9 without (pefile in both). On Linux: `HEXPLORE_CHROME=/usr/bin/google-chrome`, and run
  under `xvfb-run -a` if Xvfb is there.
- The suite: `python -m unittest discover tests` from the top folder. Send the output to a
  file outside the repo and read the summary and the failures only.
- Run it both ways before changing anything, and write down each summary line and every
  failure, error and skip by name. Stage 15 has only been tested on Windows: if you're on
  Linux, fix what fails there first, a commit for each, named "After Stage 15: <what>, on
  Linux".

## 2. Find what depends on the old screen

Search before you delete (`git grep`), and remove these:
- `hexmap/legacy_ui/` (54 files, its `render.py` canvas drawing among them).
- `tests/legacy_test_*.py` (19 files, already outside the run).
- `dev-tools/legacy_*.py`, and the old halves of `dev-tools/shot13.py` and
  `dev-tools/shot15.py`. Where a shot pairs a new window with the old one, use the old
  picture saved in `docs/planning/legacy-inventory/` if there is one; otherwise drop the old
  half.
- `main.py`'s `--legacy` and what only it needs. Pick what an old shortcut that still passes
  `--legacy` does, and list it in your reply.
- `hexmap/export.py`, the old Pillow export (the new screen draws exports since 15.15), if
  nothing left in the engine needs it.
- In `tests/test_stage14.py`, the tests whose subject is the old screen being there and
  frozen. Keep one check that nothing imports `legacy_ui`.
- Anything else the search finds that only the old screen used.

Keep:
- `hexmap/native.py`: the system's Open and Save windows, which use tkinter.
- `docs/planning/legacy-inventory/`: the old screen's words and pictures, which the word test
  `as_today` reads.
- The `HANDOFF_STAGE*.md` files, and `docs/planning/` as history.
- Pillow: photos and pictures still use it on import.

A test goes only when its subject is deleted. Never delete, skip or loosen a test to make it
pass, and list each test you remove in your reply, with why.

## 3. Remove it

- Work on a branch `remove-old-screen`, a commit for each kind of change, each named "After
  Stage 15: <what>".
- About 114 comments in `hexmap/` and `dev-tools/` name a file in `legacy_ui/` as where a
  behavior comes from. Don't reword them one by one: add one line to `CLAUDE.md` and
  `AGENTS.md` saying that a `legacy_ui/...` path in a comment means the old screen at the tag
  `old-screen`.
- In `CLAUDE.md`, `AGENTS.md`, `README.md` and `launcher/build.md`, say that the old screen
  was removed after Stage 15, that its code is at the tag `old-screen`, and that its words and
  pictures are in `docs/planning/legacy-inventory/`. "As today" from now on means what the
  new screen on `main` does.
- Don't change `docs/planning/standing-rules.md`. List its lines that name the old screen in
  your reply, each with the wording you'd suggest; the director changes it and its copy.
- Rebuild the launcher only if its code changes.
- Add a section "After Stage 15: the old screen removed" at the end of `HANDOFF_STAGE15.md`.

## 4. Check it

- Run the suite again both ways. The difference in the test count must equal the tests you
  removed.
- `git grep` finds no import of `legacy_ui` and no tkinter outside `hexmap/native.py` and
  `main.py`'s check that tkinter is there.
- Open the app once headless as the tests do, and see that it starts with no error.
- Run `dev-tools/perf12.py` at N=50 and compare its rows with section 5 of
  `docs/planning/stage-15-check-reply.md`: start-up shouldn't be slower.

## 5. Put it on main

- Push the branch, then `git push origin remove-old-screen:main` (a fast-forward). Check
  with `git ls-remote origin`. If a push to `main` is refused, don't work around it: leave
  the work on the branch and say so.
- Don't delete branches (the director does). If you run short partway, push what works to
  the branch and say in your reply what is left.

## 6. Your reply

Save it as `docs/planning/remove-old-screen-reply.md` in a last commit of its own ("After
Stage 15: the reply"), pushed to `main` (to the branch if `main` refuses). The director reads
it there. Then end your reply in the chat with the same text in one box fenced with four
tildes (~~~~) on their own lines, and nothing after it. In it, in this order:

1. **Where it is:** `main`'s commit, the tag (or the commit, if the tag was refused), and the
   branch to delete.
2. **Tests:** each run's summary line, before and after, and every failure by name; then the
   tests you removed, each with why.
3. **What went and what stayed:** files removed (a count and the folders), and anything you
   kept that this file didn't name.
4. **Choices I might notice,** `--legacy` among them.
5. **The standing rules' lines** that name the old screen, with your suggested wording.
6. **Speed:** the rows you compared.
7. **Left, or not done,** and what is untried on Windows (or on Linux, if you ran on
   Windows).
8. **The zip:** `https://github.com/jpaulo2004/Hexplore/archive/<main's last commit>.zip`.
