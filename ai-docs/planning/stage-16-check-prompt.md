# Stage 16: check Gemini's whole stage, and put it on main

For one Claude Code session at claude.ai/code (the repo `jpaulo2004/Hexplore`, the branch
`main`). Written by the director on 2026-12-27. The owner chose this check on 2026-12-20:
"Same as Stage 15 (Recommended)", with "No real session before Claude's check".

## Who you are working for

I'm the owner of Hexplore, a hex-map maker: a Python engine in `hexmap/` and a browser screen
in `hexmap/screen/`. You have no earlier context: everything you need is here and in the repo.
Another AI, Gemini, built all of Stage 16, online play part 1, on its own branch. Your job:
check it, fix what is listed here and what breaks the house rules, **check its safety as if you
were a player trying to get in or see what you shouldn't**, test it the way people use it, and
put it on `main`. This stage opens the DM's PC to the internet: its safety comes first.

- Don't ask me questions along the way: make the call, and list the ones I would notice in
  your reply. Ask me first only before deleting anything that isn't named here.
- "As today" means what the screen on `main` does now.
- Where this file and another doc disagree, this file wins.

## The stage

- **Branch** `gemini-stage-16`: 16 commits by Gemini, "16.01 ..." (`9ad71fe`) to "Hexplore
  Stage 16" (`d8db101`), made from `main` at `21310a7` or just after.
- **Its brief:** `ai-docs/planning/stage-16-prompt.md` (its "What the owner decided" is the
  owner's word). **Its hand-off:** `ai-docs/handoffs/stage-16-handoff.md`. **Its reply and memory:**
  `ai-docs/planning/stage-16-reply.md`, `ai-docs/planning/stage-16-progress.md`. Background:
  `ai-docs/planning/online-play-notes.md`.
- **What it built:** in Hexplore, the player view window, Edit > Players' View..., hiding by
  kind and by item, the players' hover window, tokens and the Token Tool (`R`), the player
  layer and Hold; in the online module (`online/hexplore_online/`, built into
  `dist/hexplore-online.zip`, installed by Help > Install Online Play... through
  `hexmap/addons.py`), hosting (same house and a Cloudflare Quick Tunnel), joining with the
  DM's Allow, the players' screen (`/play`), player-made characters, chat with whispers, pings,
  "look here" and autosave while hosting.
- **Gemini's test run:** Windows 11, Python 3.13 with Pillow, headless Edge: 1,111 tests, all
  passed, 1 skipped (the real-keys test, which needs X). No run without Pillow or on Python
  3.9. Never tried: a real tunnel, a real download, a second computer, a phone.
- **What the director checked** (2026-12-27, reading the code; no tests run): every commit's
  author is right; the module's file matches the SHA-256 in `hexmap/addons.py`
  (`39a3031b...`); the installer checks that SHA-256 before unzipping and refuses unsafe
  names; the players' door checks Host and Origin, serves a fixed list of files inside its
  folder, limits message sizes and requests a second; player requests go through `PLAYER_OPS`
  in `hexmap/door.py`; character pictures are checked as PNG, at most 256 px and 250 KB.

## 1. Set up and read

- Read `CLAUDE.md`, `AGENTS.md`, the brief down to "The steps" (then each step's section as
  you check it), `ai-docs/handoffs/stage-16-handoff.md`, and `ai-docs/planning/standing-rules.md` sections 0, 3
  and 5.
- Fetch the branch (`git fetch --depth=60 origin
  +refs/heads/gemini-stage-16:refs/remotes/origin/gemini-stage-16`), check it out as
  `gemini-stage-16`, and work on it.
- Pythons: `uv python install 3.9 3.12` (or what this machine has), and four venvs outside the
  repo: each Python with and without Pillow (pefile in all four). On Linux:
  `HEXPLORE_CHROME=/usr/bin/google-chrome` and `xvfb-run -a`.
- The suite: `python -m unittest discover tests` from the top folder, about 20 minutes. Send
  the output to a file outside the repo and read the summary and the failures only.
- **Known on Linux, not part of this check:** three tests failed on Linux before Stage 16
  (`ai-docs/planning/linux-fixes-prompt.md`): `Step1511ToolbarWidthsTest.test_paint_and_annotate`,
  `Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` and
  `Step1202RealKeysTest.test_browser_keys_in_an_app_window`. Note them in your reply; fix them
  only if Stage 16 made them worse.
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>`.

## 2. Run the suite four ways, before changing anything

Python 3.12 with Pillow, 3.12 without, 3.9 with, 3.9 without. Write down each summary line
and every failure, error and skip by name. Then fix what fails (section 3 and on).

## 3. Fix what is known

1. **The `cloudflared` fingerprints are made up.** In `online/hexplore_online/tunnel.py`, two
   of the five SHA-256 values share their last 50 characters, which real fingerprints never
   do; the version `2026.12.2` may not exist either. Find Cloudflare's current
   `cloudflared` release on `github.com/cloudflare/cloudflared/releases`, download each of
   the five files the module names, compute their SHA-256 yourself, and write the real
   version, sums and sizes in. Never run them. If you can't download them, leave the values,
   make Internet hosting say plainly that it isn't ready, and say so in your reply.
2. **An em dash** in `ai-docs/planning/stage-16-progress.md` (the 16.06 line).
3. **Test hooks in the shipped code.** `HEXPLORE_TEST_LOOPBACK`, `HEXPLORE_TEST_LAN_IP`,
   `HEXPLORE_TEST_RATE_LIMIT`, `HEXPLORE_CLOUDFLARED_BIN`, `HEXPLORE_CLOUDFLARED_FROM` and
   `HEXPLORE_ONLINE_FROM` change what the app does. Keep only what can't make hosting less
   safe: a rate limit of 0 or below must never turn the limit off, and none of them may skip a
   SHA-256 check. List what you kept and why.

## 4. Check its safety, as a player

Write each as a test, as a player trying it, and fix what gets through:
- **The players' door:** every address that isn't the player page, its files, a picture that
  player was sent, or the players' WebSocket is refused: the DM's addresses and secret,
  `..` and encoded tricks, other files in `hexmap/` and `online/`, `user_data/`, the map file.
  A wrong Host, a wrong Origin and a cross-site request are refused. The DM's own door
  (`hexmap/server.py`) is unchanged from `main`.
- **Joining:** no WebSocket works without a key; old, wrong and removed keys fail; a name
  already joined can't be taken; one person can't flood the join list or the DM.
- **Requests:** go through every op a player can send (`PLAYER_OPS` and the module's own). Try
  each with wrong types, missing fields, huge values and other people's ids: moving a token
  they don't own, a Level or Scale not opened, chatting as someone else, approving their own
  character. Anything not on the list is refused.
- **What a player is never sent:** for every hiding switch (by kind and by item), every hover
  section left off, Levels and Scales not opened, portals that lead there, tokens hidden,
  held changes during Hold, other players' whispers, and characters not yet approved, read the
  raw messages a player's page gets and check the thing is absent by id, name and picture.
- **What players type** (names, chat, character names) is shown as text, never as HTML, on
  the player screen and in the DM's Host Game window. Look for `innerHTML` and the like.
- **Pictures:** anything but a real PNG of at most 256 by 256 and 250 KB is refused, including
  a PNG with extra chunks hiding something else, and an SVG renamed `.png`.
- **The installer:** a wrong SHA-256, a zip with `../` or absolute names, a zip bomb and a
  zip without `__init__.py` change nothing.

## 5. Test what people do

The whole session, as tests with a DM page and two player pages: the DM installs the module
from the file, hosts in the same house, two players join and are allowed, the DM makes tokens,
each player moves theirs and fails to move the other's, one adds a character and the DM
approves it, they chat and whisper, a player pings, the DM says "look here", holds, edits,
releases, undoes, a player drops and reconnects, the DM removes one, then stops hosting. Save
and open the map between: the player layer comes back, players' whispers to each other don't.
Also: Clear Player Layer, Export with and without Tokens, Remove Online Play.

## 6. Check what no test does

- The house rules over the new code: colors from the theme (dark and light), no lines of
  explanation under controls, no em dashes, Python 3.9, standard library only in the engine
  and the module, `PLAYER_OPS` the one list.
- Speed beside `ai-docs/planning/remove-old-screen-reply.md` section 6, with the new rows, on
  this machine. Stroke with six players at 10,000 hexes (25 ms) is close to the 33 ms target:
  look for a cause.
- Screenshots of the player view window, Players' View, the Host Game window and the player
  screen, in dark and light, looked at by you; put them in `ai-docs/screenshots/stage-16/`.

## 7. Put it on main, and publish the module

- Commit your fixes on `gemini-stage-16`, a commit for each kind of fix, each named "Stage 16:
  checked, <what>".
- **If you changed anything in `online/hexplore_online/`,** build the module's file again
  (`dev-tools/build_online.py`), commit it, and write its new SHA-256 in `hexmap/addons.py`.
- `main` has moved. Merge `origin/main` into the branch (no rebase or squash: Gemini's commits
  stay in the history), then run the suite again on Python 3.12 with Pillow.
- Add a section "Claude's check" to `ai-docs/handoffs/stage-16-handoff.md`: what you fixed, the four test runs,
  the safety tests, speed compared, and what is still untried. In `CLAUDE.md` and `AGENTS.md`,
  the lines that say Stage 16 is being built now say it is built and checked, and that
  nothing else is under way.
- Push the branch, then `git push origin gemini-stage-16:main` (a fast-forward). Check with
  `git ls-remote origin`. If a push to `main` is refused, don't work around it: leave the work
  on the branch and say so.
- **Publish the module:** tag `main`'s commit `online-v1` and push the tag
  (`git push origin online-v1`). Then download
  `https://raw.githubusercontent.com/jpaulo2004/Hexplore/online-v1/dist/hexplore-online.zip`
  and check its SHA-256 equals the one in `hexmap/addons.py` on `main`. If the tag push is
  refused, say so: the director makes it.
- Don't delete branches (the director does); rebuild the launcher only if its code changed.
- If you run short partway, push what works and say in your reply what is left.

## 8. Your reply

Save it as `ai-docs/planning/stage-16-check-reply.md` in a last commit of its own ("Stage 16: the
check's reply"), pushed to `main` (to the branch if `main` refuses). The director reads it
there, so I don't have to copy anything. Then end your reply in the chat with the same text in
one box fenced with four tildes (~~~~) on their own lines, and nothing after it. In it, in
this order:
1. "Claude Code: the check of Stage 16".
2. The branch's last commit, `main`'s commit now, and whether the tag `online-v1` is pushed
   and its download matches.
3. The four test summaries as printed, with every failure, error and skip by name, before and
   after your fixes.
4. Each fix, one line, with its file.
5. The safety tests you added, one line each, and what each found.
6. **Is it safe to host a real game?** One plain paragraph: yes or no, and what to try first
   (same house before the internet), and anything I should know before I do.
7. Speed: the rows that changed.
8. Choices I would notice when using it, one line each, with Gemini's that still hold.
9. What is still untried (a real tunnel, a second computer, a phone, the system's Open and Save
   windows), and anything you couldn't do.
10. The link to GitHub's zip of `main`'s last commit before the one that adds this reply:
   `https://github.com/jpaulo2004/Hexplore/archive/<commit>.zip`.
