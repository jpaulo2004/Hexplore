# After Stage 15: remove the old (LEGACY) screen

For Gemini in Google Antigravity on PC p1, in the folder
`C:\Users\jpaul\Documents\hexplore-gemini` (the one Stage 15 was built in). Written by the
director, a Claude chat, on 2026-12-20; the owner chose Gemini for it the same day. Run only
after the owner has reviewed Stage 15 (the owner, 2026-12-20: "After my review
(Recommended)").

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser screen
in `hexmap/screen/`. You have no earlier context: everything you need is here and in the repo.
Stages 12 to 15 rebuilt the old tkinter screen (`hexmap/legacy_ui/`) as the browser screen,
and Stage 15, checked, is on `main`. The rebuild plan ends with this job: once the new screen
does everything the old one did and I've reviewed it, the old screen and its tests go.

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply. Ask me first only before deleting anything that isn't named here.
- Where this file and another doc disagree, this file wins.
- Only Claude puts work on `main`: you push your own branch, and a Claude session checks it
  and puts it on `main`.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`. No em dashes, and
  never the words "genuine" or "genuinely", anywhere you write.

## 1. Set up, mark the old screen, run the suite

- In the folder, run `git status`. If anything is changed or untracked, keep it with
  `git stash push -u -m "before remove-old-screen"` and say so in your reply. Then
  `git fetch origin` and `git switch -C remove-old-screen origin/main`.
- Read `AGENTS.md` (written for you), the house rules in `CLAUDE.md`, and
  `ai-docs/planning/standing-rules.md` sections 0, 3 and 5. The standing rules are written for
  Claude's chats: follow their house rules, not the roles they give.
- Note the commit `origin/main` is at: the last one with the old screen. Tag it `old-screen`
  and push the tag (`git push origin old-screen`). If the push is refused, don't work around
  it: use that commit's id wherever this file says the tag.
- Pythons: the `.venv` in this folder (Python with Pillow, from Stage 15), and one without
  Pillow: if `uv` is installed, `uv python install 3.9` and make a venv without Pillow
  outside this folder (pefile in it). If you can't, skip that run and say so.
- The browser: the same headless one as Stage 15 (`ai-docs/handoffs/stage-15-handoff.md` says how).
- The suite: `.\.venv\Scripts\python -u -m unittest discover tests` from the top folder.
  Send the output to a file outside the folder and read the summary and the failures only.
- Run it both ways before changing anything, and write down each summary line and every
  failure, error and skip by name.

## 2. Find what depends on the old screen

Search before you delete (`git grep`), and remove these:
- `hexmap/legacy_ui/` (54 files, its `render.py` canvas drawing among them).
- `tests/legacy_test_*.py` (19 files, already outside the run).
- `dev-tools/legacy_*.py`, and the old halves of `dev-tools/shot13.py` and
  `dev-tools/shot15.py`. Where a shot pairs a new window with the old one, use the old
  picture saved in `tests/legacy-inventory/` if there is one; otherwise drop the old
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
- `tests/legacy-inventory/`: the old screen's words and pictures, which the word test
  `as_today` reads.
- The `ai-docs/handoffs/stage-*-handoff.md` files, and `ai-docs/planning/` as history.
- Pillow: photos and pictures still use it on import.

A test goes only when its subject is deleted. Never delete, skip or loosen a test to make it
pass, and list each test you remove in your reply, with why.

## 3. Remove it

- Work on the branch `remove-old-screen`, a commit for each kind of change, each named "After
  Stage 15: <what>". Push the branch after each commit (`git push origin remove-old-screen`),
  so nothing is lost if you stop.
- About 114 comments in `hexmap/` and `dev-tools/` name a file in `legacy_ui/` as where a
  behavior comes from. Don't reword them one by one: add one line to `CLAUDE.md` and
  `AGENTS.md` saying that a `legacy_ui/...` path in a comment means the old screen at the tag
  `old-screen`.
- In `CLAUDE.md`, `AGENTS.md`, `README.md` and `launcher/build.md`, say that the old screen
  was removed after Stage 15, that its code is at the tag `old-screen`, and that its words and
  pictures are in `tests/legacy-inventory/`. "As today" from now on means what the
  new screen on `main` does.
- Don't change `ai-docs/planning/standing-rules.md`. List its lines that name the old screen in
  your reply, each with the wording you'd suggest; the director changes it and its copy.
- Rebuild the launcher only if its code changes.
- Add a section "After Stage 15: the old screen removed" at the end of `ai-docs/handoffs/stage-15-handoff.md`.

## 4. Check it

- Run the suite again both ways. The difference in the test count must equal the tests you
  removed.
- `git grep` finds no import of `legacy_ui` and no tkinter outside `hexmap/native.py` and
  `main.py`'s check that tkinter is there.
- Open the app once headless as the tests do, and see that it starts with no error.
- Run `dev-tools/perf12.py` at N=50 and compare its rows with section 5 of
  `ai-docs/planning/stage-15-check-reply.md` (timed on this PC): start-up shouldn't be slower.

## 5. When you stop

- Don't push to `main`, and don't delete branches: Claude does both.
- If you run short partway, push what works to the branch and say in your reply what is
  left. If I paste the prompt again in a new conversation, look at the branch's commits and
  carry on from there.

## 6. Your reply

Save it as `ai-docs/planning/remove-old-screen-reply.md` in a last commit of its own ("After
Stage 15: the reply"), pushed to the branch. Then end your reply in the chat with the same
text in one box fenced with four tildes (~~~~) on their own lines, and nothing after it. In
it, in this order:

1. **Where it is:** the branch, its last commit, and the tag (or the commit, if the tag was
   refused).
2. **Tests:** each run's summary line, before and after, and every failure by name; then the
   tests you removed, each with why.
3. **What went and what stayed:** files removed (a count and the folders), and anything you
   kept that this file didn't name.
4. **Choices I might notice,** `--legacy` among them.
5. **The standing rules' lines** that name the old screen, with your suggested wording.
6. **Speed:** the rows you compared.
7. **Left, or not done,** anything you stashed in step 1, and what is untried (nobody has run
   it on Linux).
8. **The zip:** `https://github.com/jpaulo2004/Hexplore/archive/<the branch's last commit>.zip`.
