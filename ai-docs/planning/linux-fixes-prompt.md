# After Stage 15: three tests that fail on Linux

For one Claude Code session at claude.ai/code, in the cloud (the repo `jpaulo2004/Hexplore`,
the branch `main`). Written by the director on 2026-12-20.

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser screen
in `hexmap/screen/`. You have no earlier context: everything you need is here and in the repo.
Stage 15 and the old screen's removal were only tested on Windows. The director then ran the
suite on Linux, and three tests failed there. They fail the same way at `8a93f16`, before the
removal, so they come from Stage 15 or earlier.

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply. Ask me first only before deleting anything.
- Where this file and another doc disagree, this file wins.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`. No em dashes, and
  never the words "genuine" or "genuinely", anywhere you write.

## 1. Set up and run the suite

- Read `CLAUDE.md`, `AGENTS.md` and `ai-docs/planning/standing-rules.md` sections 0, 3 and 5.
- Pythons: `uv python install 3.9 3.12`, and two venvs outside the repo: 3.12 with Pillow and
  3.9 without (pefile in both). `HEXPLORE_CHROME=/usr/bin/google-chrome`, and run under
  `xvfb-run -a`.
- The suite: `python -m unittest discover tests` from the top folder, about 16 minutes. Send
  the output to a file outside the repo and read the summary and the failures only.
- Run it both ways before changing anything. The director's runs at `22c576b`: 1,063 tests;
  3.12 with Pillow "FAILED (failures=2, errors=1)", 3.9 without "FAILED (failures=2,
  skipped=5)".

## 2. Fix the three

1. **`test_screen_stage15.Step1511ToolbarWidthsTest.test_paint_and_annotate`** (Paint, the
   Erase tool, 1,100 px), with both Pythons: Erase's "Make inherited icons permanent?" is cut
   off. Linux's fonts are wider than Windows'. Make the row fit at 1,100 px here as it does on
   Windows, without changing its words, and look at screenshots at 1,100 and 1,280 px in the
   dark and the light theme.
2. **`test_screen_stage15.Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere`**:
   "5 != 2", five icons with the same picture where the test expects two. It fails here every
   time with 3.12, and on Windows now and then
   (`ai-docs/planning/remove-old-screen-reply.md`). Find whether the app adds the picture more
   than once, which a person would hit, or the test clicks more than once, and fix the cause.
3. **`test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window`**: "Ctrl+Tab"
   is not kept by the page. It skips on Windows, and it passed on Linux in the Stage 14b
   check (2026-12-16, `ai-docs/planning/stage-14b-check-reply.md`). Find whether the app or
   Chrome changed. If this Chrome no longer lets a page keep Ctrl+Tab in an app window, show
   it with the smallest page that does nothing else, and say so in your reply instead of
   changing the test.

Never skip, loosen or delete a test to make it pass.

## 3. Put it on main

- Work on a branch `linux-fixes`, a commit for each fix, each named "After Stage 15: <what>,
  on Linux".
- Run the suite again both ways. Then push the branch and `git push origin linux-fixes:main`
  (a fast-forward). Check with `git ls-remote origin`. If a push to `main` is refused, don't
  work around it: leave the work on the branch and say so.
- Don't delete branches (the director does). If you run short partway, push what works to
  the branch and say in your reply what is left.

## 4. Your reply

Save it as `ai-docs/planning/linux-fixes-reply.md` in a last commit of its own ("After Stage 15:
the Linux fixes' reply"), pushed to `main` (to the branch if `main` refuses). The director
reads it there. Then end your reply in the chat with the same text in one box fenced with
four tildes (~~~~) on their own lines, and nothing after it. In it, in this order:

1. **Where it is:** `main`'s commit, and the branch to delete.
2. **Tests:** each run's summary line, before and after, and every failure by name.
3. **Each fix:** what caused it and what changed.
4. **Choices I might notice.**
5. **Left, or not done,** and what is untried on Windows.
6. **The zip:** `https://github.com/jpaulo2004/Hexplore/archive/<main's last commit>.zip`.
