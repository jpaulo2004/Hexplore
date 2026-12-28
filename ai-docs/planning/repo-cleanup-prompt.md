# Repo cleanup: everything for AIs in one folder, and put it on main

For one Claude Code session at claude.ai/code (the repo `jpaulo2004/Hexplore`, the branch
`main`). Written by the director on 2026-12-28. The owner asked for it that day: "put all
handoffs into one folder on the github", then "matter of fact, merge everything that's only
really for llms and agent developers into one folder, you can clean it up more". The layout
below is the director's choice.

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser screen
in `hexmap/screen/`. You have no earlier context: everything you need is here and in the repo.
Your job: move the files listed below, change every path that names them (the tests read some
of these files, so the tests change too), run the suite, and put it on `main`. Nothing in the
app itself changes: no behavior, no words on screen.

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply. Ask me first only before deleting anything that isn't named here.
- Where this file and another doc disagree, this file wins.
- The director won't push to `main` while you work.

## The new layout

At the top of the repo, only these stay: `README.md`, `CLAUDE.md`, `AGENTS.md` (Claude Code
and Antigravity look for these two at the top, so they stay there), `Click here to start.exe`,
`main.py`, `requirements.txt`, and the folders `assets/`, `dev-tools/`, `dist/`, `hexmap/`,
`launcher/`, `online/`, `tests/`, `user_data/`, and the new `ai-docs/`.

| Now | Moves to |
|---|---|
| `HANDOFF_STAGE5.md` to `HANDOFF_STAGE16.md` (top of the repo) | `ai-docs/handoffs/stage-5-handoff.md` to `stage-16-handoff.md` |
| `docs/planning/stage-1-handoff.md` to `stage-4-handoff.md` | `ai-docs/handoffs/` (same names) |
| `docs/planning/stage-5-handoff.md` to `stage-11-handoff.md` | nowhere: each is the same, byte for byte, as its `HANDOFF_STAGEN.md`; check with `cmp`, then `git rm` them (named here, so no need to ask) |
| `docs/planning/stage-12-handoff.md` | `ai-docs/handoffs/stage-12-handoff.md`: this copy is the later one (it names the Stage 12 commit); `HANDOFF_STAGE12.md` is removed in its place |
| `docs/planning/director-handoff.md` (2026-11-22) | `ai-docs/handoffs/director-handoff-2026-11-22.md` |
| `docs/planning/director-handoff-history.md` (2026-12-01) | `ai-docs/handoffs/director-handoff-2026-12-01.md` |
| `docs/planning/legacy-inventory/` | `tests/legacy-inventory/` (only the word tests read it) |
| everything else in `docs/planning/` (briefs, prompts, progress notes, check prompts and replies, dev notes, future lists, `decisions-S1-S11.md`, `standing-rules.md`, `online-play-notes.md`, `parked-tasks.md`, `system-icons.md`, `swatch-patterns/`, this file) | `ai-docs/planning/` (same names) |
| `docs/planning/README.md` | removed: `ai-docs/README.md` replaces it |
| `docs/stage5-screenshots/` to `docs/stage16-screenshots/` | `ai-docs/screenshots/stage-5/` to `stage-16/` |
| `docs/mockups/` | `ai-docs/mockups/` |
| `docs/briefs/` | `ai-docs/briefs/` |

Nothing is left in `docs/`, so it goes. Check `git ls-files docs` and the top of the repo for
anything this table doesn't name; if you find something, put it where it fits and say so in
your reply.

## 1. Set up

- Read `CLAUDE.md`, and `docs/planning/standing-rules.md` sections 0 and 2.
- Work on a branch `repo-cleanup` made from `main`; push it as you go.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`.
- No em dashes, and never the words "genuine" or "genuinely", in anything you write.

## 2. Move, then change the paths

1. **First commit, moves only** ("Repo cleanup: move everything for AIs into ai-docs/"): every
   move above with `git mv`, and the removals with `git rm`, so Git keeps each file's history.
   No file's text changes in this commit.
2. **Second commit, the paths** ("Repo cleanup: the new paths"): change every path that names a
   moved file, in every text file of the repo (Markdown, Python, JavaScript, HTML, CSS, JSON,
   the launcher's source, `README.md`, `CLAUDE.md`, `AGENTS.md`), so links and references point
   to the new places:
   - `docs/planning/legacy-inventory` to `tests/legacy-inventory`
   - `docs/planning/stage-N-handoff.md` and `HANDOFF_STAGEN.md` (with a number, and the
     pattern `HANDOFF_STAGEN.md` itself where a rule says it) to
     `ai-docs/handoffs/stage-N-handoff.md`
   - the two director hand-offs to their new names
   - `docs/planning/` (anything else) to `ai-docs/planning/`
   - `docs/stageN-screenshots/` to `ai-docs/screenshots/stage-N/`
   - `docs/mockups/` to `ai-docs/mockups/`, `docs/briefs/` to `ai-docs/briefs/`
   - Paths built in code, which a text search misses: `os.path.join(ROOT, "docs", "planning",
     ...)`, `read("docs", "planning", ...)` and the like in `tests/stage12_helpers.py`,
     `tests/test_stage14.py` and any others, and the default screenshot folders in
     `dev-tools/shot13.py`, `shot14.py`, `shot15.py` (and any other shot or perf script).
     `git grep -n '"docs"'` finds them.
   - **Change paths and nothing else.** Where the owner's own words are quoted word for word,
     leave them as they are. Old docs keep their old wording otherwise: this is a move, not an
     edit.
   - `tests/test_stage14.py` checks that `AGENTS.md` names certain paths and that
     `ai-docs/planning/standing-rules.md` starts with "> **A copy**": keep both true with the
     new paths.
3. **`ai-docs/README.md`**, new and short (in the same commit): what this folder is (the
   working docs of the AIs that plan, build and check Hexplore, kept for them and for whoever
   develops it next; nothing in the app reads them), one line per subfolder, which docs are
   kept up to date (`planning/standing-rules.md` and `planning/online-play-notes.md`, copies of
   the director's docs; `planning/stage-N-progress.md` while a stage is built), that the rest is
   history, and a table of old paths to new ones (from the table above), since older chats and
   docs outside the repo still name the old ones.
4. **`README.md`**: its folder list (near the end) gets `ai-docs/` ("the AIs' working docs:
   hand-offs, briefs, notes, screenshots") in place of the `docs/planning/` line, and
   `tests/` says that `legacy-inventory/` has the old screen's words and pictures for the word
   tests. Its other paths change as in step 2.
5. When you're done, `git grep -n -I -E 'docs/(planning|stage[0-9]+-screenshots|mockups|briefs)|HANDOFF_STAGE'`
   should find nothing but the owner's quoted words (list any in your reply), and
   `git ls-files docs` nothing at all.

## 3. Run the suite

- Pythons: `uv python install 3.9 3.12`, and two venvs outside the repo: 3.12 with Pillow and
  3.9 without (pefile in both). On Linux: `HEXPLORE_CHROME=/usr/bin/google-chrome` and
  `xvfb-run -a`. `python -u -m unittest discover tests` from the top folder, both runs side by
  side, about 20 minutes; send the output to files outside the repo and read the summary and
  the failures only.
- **Known on Linux, not part of this job:** `Step1202RealKeysTest` (Ctrl+Tab) fails, and
  `Step1202KeysTest` (Shift+Tab) fails now and then, on `main` too. If anything else fails, it
  is this job's: fix the path, not the test's meaning, and run again. Never skip, loosen or
  delete a test.

## 4. Put it on main

- Push the branch, then `git push origin repo-cleanup:main` (a fast-forward). Check with
  `git ls-remote origin`. If the push to `main` is refused, don't work around it: leave the work
  on the branch and say so.
- Leave the branch: deleting branches is refused from here, and the director deletes it.

## 5. Your reply

Save it as `ai-docs/planning/repo-cleanup-reply.md` in a last commit of its own ("Repo cleanup:
the reply"), pushed to `main` (to the branch if `main` refuses). The director reads it there,
so I don't have to copy anything. In the chat, end with the same text. In plain words:

1. "Claude Code: the repo cleanup".
2. `main`'s commit now, and the branch's.
3. What moved (counts are fine), what was removed, and anything you found that the table
   didn't name, with where you put it.
4. The code and test files whose paths you changed.
5. Both test runs: the summary lines, and every failure with a line on why.
6. Anything left, and the owner's quoted words that still name an old path.
