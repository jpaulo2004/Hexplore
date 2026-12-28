# Stage 17 - The Online Update, part 2 (the Online menu)

The brief for the whole stage. One AI, Google's Gemini in Antigravity on the owner's Windows
PC, builds all of it, starting with no context. Written by the director on 2026-12-28. Lines
marked "(confirmed 2026-12-28)" are the owner's own picks or lines they approved.

**How to read this file:** read everything down to "The steps" now. Then read each step's own
section when you start that step, and the last two sections at the end. After your context
has been compacted, or in a new conversation, read `ai-docs/planning/stage-17-progress.md`
and this opening again before you go on.

---

## What Hexplore is, and what this stage does

Hexplore is a hex-map maker for worldbuilding, tabletop role-playing hex crawls and board
games. You paint hexes with swatches, stamp icons, draw routes, tag hexes and write notes.

- **The engine** is the Python package `hexmap/`: it holds the map and does all the work.
- **The screen** is `hexmap/screen/`: HTML, CSS and JavaScript files the engine serves to an
  app window on the same PC. There is no build step.
- **Stage 16** began online play. In Hexplore itself: the player view window, Players'
  View..., tokens, the player layer and Hold. In the **online module**
  (`online/hexplore_online/`, which people install with Help > Install Online Play...):
  hosting, joining with the DM's Allow, the players' screens, player-made characters the DM
  approves, chat, pings and autosave while hosting.

**This stage gathers everything for playing into one menu, Online,** and adds a **bell** to
the toolbar, where the DM sees and answers who wants to join and which characters wait for
approval. The bell comes with a new version of the online module, version 2, and Hexplore
offers that update to anyone who has version 1. It also makes the owner's **Starter Map**, and
the panel layout of their picture, what a fresh install starts with. Permissions by tag and
fog of war are later stages (now parts 3 and 4), not this one (confirmed 2026-12-28).

**The background:** `ai-docs/handoffs/stage-16-handoff.md` (what Stage 16 built, its "Every
new word" and "Claude's check") and `ai-docs/planning/online-play-notes.md`. Where they and
this file differ, this file wins.

## What the owner decided (confirmed 2026-12-28)

The owner's words: "make a prompt to move all 'network based play' into one tab up here maybe
make an online section?" (with a picture of the menu bar: File, Edit, View, Mode, Help), then
"next to the 'hold' page over here add a little bell icon that lets the dm view all
'notifications' either players joining and submitting their tokens" (with a picture of the
toolbar's right end: Redo, Clear paint, Hold). Then their picks, word for word:

- **What goes in the menu:** "Everything for playing (Recommended)": Host Game..., Players'
  View..., Player View Window, Lock Player View, Clear Player Layer... and Install/Remove
  Online Play....
- **Its name:** "Online (Recommended)".
- **The bell's list:** "Waiting, then earlier (Recommended)": joins and characters waiting,
  with Allow/Deny and Approve/Deny right there, then this session's earlier ones; a number on
  the bell while any wait.
- **When the bell shows:** "When Online Play is installed": always there once the module is
  in, hosting or not.
- **Who builds it:** "Gemini, then Claude checks (Recommended)".
- **The stage:** "Stage 17, part 2 (Recommended)": this name; permissions by tag becomes
  part 3 and fog of war part 4.
- **Getting version 2:** "Hexplore offers the update (Recommended)": Online > Update Online
  Play... appears, and Hexplore asks once when it starts; checked the same way as installing.
- **The director's readings:** "All fine as written (Recommended)". They were:
  - **The Online menu**, between Mode and Help, in this order: Host Game... (once Online Play
    is installed); Players' View..., Player View Window, Lock Player View; Clear Player
    Layer...; Install Online Play... or Remove Online Play..., whichever applies. Lines
    between the groups, as in the other menus. These leave File, Edit, View and Help;
    anything that only works in Paint now still only works in Paint.
  - **The bell** sits just right of Hold (and of Release, when it shows) whenever Online Play
    is installed. It shows a number while anything is waiting, and no number when nothing is.
    Clicking it drops a list under it. Waiting items come first, newest on top: "<name> wants
    to join", with Allow and Deny; "<player> made a character: <name>", with its picture,
    Approve and Deny. Approve places the character the same way Host Game's Approve does: on
    the selected hex, or in the middle of the map. Dragging a character onto a hex stays in
    the Host Game window. Under a line come this session's earlier ones, greyed, each with
    what the DM did (Allowed, Denied, Approved). They clear when hosting stops and aren't saved
    in the map. When nothing's there, it says "Nothing waiting." The status bar notes stay as
    they are. The icon is a plain bell drawn like the other toolbar icons, to be swapped for
    the owner's when their icon set comes.
  - **The online module** becomes version 2. The director makes the tag `online-v2` on GitHub
    after Claude's check, and Hexplore's installer downloads that version instead. While
    version 1 is still installed, its Host Game... shows in the Online menu too, but the bell
    waits for version 2.

**Added the same day: the fresh install** (confirmed 2026-12-28). The owner's words: "have
'beginner map' (the one in the project context) be the map that automatically shows up with
any install of the app.", then, with a picture of the left panel (its sections folded) and
the hover window at the map's top left, "have this be the set up that appears at first on a
fresh install", and "(left panel should still be minimized on start up)". Their picks,
word for word: shipping the map in the public repo, "Yes, ship it (Recommended)"; who builds
it, "Add it to Stage 17 (Recommended)"; the director's readings, "All fine as written
(Recommended)". They were:
- The first time Hexplore starts in a new folder, it opens the owner's Starter Map. Every
  start after that works as today, and a Hexplore that has started before keeps its settings.
- The map ships with the app as `maps/Starter Map.hexmap`, exactly as the owner made it, and
  opens as an untitled copy: Save asks for a name, the copy in the app folder never changes,
  and an update never overwrites the owner's work.
- The panels, as the owner's picture: the left panel starts minimized; opened, every section
  is folded, with the stashed sections' buttons along its top; the hover window floats at the
  top left of the map, showing "Hover over a hex".
- The tests that use the owner's Starter Map use the shipped copy.

This is an exception to "Simple on start-up" (standing rules section 3), for a fresh install's
first start only.

**The director's calls** (not asked; list each under Choices you might notice):
- **Update Online Play...** sits just above Remove Online Play..., and shows only while the
  installed module is older than the one this Hexplore expects.
- **"Asks once when it starts"** means once for each new version: the answer (Update or Not
  now) is remembered in the settings, so Hexplore never asks again about that version. The
  menu item stays until the module is updated.
- **Update and Remove are greyed while hosting** (both end with a restart).
- **An update replaces the module only after the new file passes its check;** a failed or
  refused update leaves the installed module exactly as it was.
- **The bell's list is a drop-down,** like a menu: it closes on Esc, a click outside or the
  bell; answering an item keeps it open. It isn't a panel, so it doesn't float or stash.
- **The bell's tooltip:** "Players waiting to join and characters to approve".
- **The earlier items** are this hosting session's join requests and characters only. A join
  request whose player leaves before the DM answers drops off the list. Chat, pings and
  players leaving aren't in it.
- **The number** counts waiting items: join requests plus characters.
- **The bell is the module's.** Without the module there is no bell and none of its code:
  Hexplore gives the module one hook to put a control just right of Hold and Release.

**Working names:** Online (the menu), Update Online Play..., and the start-up question:
title "Update Online Play", text "A newer Online Play is ready (version 2.0). Update it
now?", buttons Update and Not now. Where this file gives no words, pick short plain ones.
List every new or moved menu item, window title, button and message in the hand-off: the
owner reviews them all. **No lines of explanation, hints or captions under controls,
anywhere.**

## How you work

**On your own, to the end.** Don't ask questions. Where something isn't covered, make the
sensible choice and write it down for the hand-off. Stop only for what "When to stop" lists.

**Where.** Everything happens in the clone you are in (`C:\Users\jpaul\Documents\hexplore-gemini`)
and on the branch `gemini-stage-17`. You run commands without asking, so this is a promise you
keep: change, move or delete nothing outside that folder, and install nothing outside its
`.venv`. Never start a real tunnel or open a real port to the network on this PC: tests use
stand-ins.

**Git.**
- One commit for each step, named "17.NN <the step's title>", pushed at once to
  `origin gemini-stage-17`.
- Never push to `main`, never merge into it, never force-push, never rewrite pushed commits,
  never delete a branch, never push a tag. A Claude session checks the stage and puts it on
  `main` (confirmed 2026-12-28).
- Commit as `jpaulo2004 <330095434+jpaulo2004@users.noreply.github.com>` (set in the clone's
  own config).
- Keep out of commits: `.venv`, `addons/`, test output, browser profiles, `__pycache__`, any
  `cloudflared` program, and changes to `user_data/` (running the app from the clone writes
  there: `git checkout -- user_data` before you commit).

**Each step:**
1. Read its section, and the code it names.
2. Build the engine's half with its tests, then the screen's half with its tests.
3. Open what you built in the headless browser, take a screenshot, and **look at it**: nothing
   cut off, nothing overlapping, readable in a dark and a light theme.
4. Run the whole test suite (below). Fix what this step broke.
5. Add the step's line to `ai-docs/planning/stage-17-progress.md`, commit, push, go on.

**The progress note,** `ai-docs/planning/stage-17-progress.md`, is your memory. Keep it short:
- "Done": one line a step, with its tests' summary line. Leave commit hashes out.
- "Next": the step you are on, and what is half done.
- "For the hand-off": choices the owner would notice, every new word, and every older test
  you changed, as you go.
- "Notes": what you learned that the next steps need (helpers you made, traps).

**Tests.**
- Python: `.venv\Scripts\python -m unittest discover tests` from the top folder. It takes
  about 20 minutes. Send the output to a file outside git and read only the summary and the
  failures, so it doesn't fill your context.
- **Before 17.01,** run the whole suite once and write its summary line in the progress note:
  that is your baseline. On `main` there are 1,154 tests (Claude's check of Stage 16, on
  Linux). A test that already fails in your baseline isn't yours: note it and leave it.
  `Step1514PicturePersonTest` fails now and then on this PC: run it again alone and note it.
- While you build, run only your own test files. Every step ends with nothing failing that
  passed in your baseline.
- The screen's tests start Microsoft Edge or Chrome headless by themselves (`tests/chrome.py`).
- Name your files `tests/test_stage17.py` (the engine), `tests/test_screen_stage17.py` (the
  screen), `tests/test_online_stage17.py` and `tests/test_screen_online_stage17.py` (the
  module); a class per step. Write them like `tests/test_stage16.py`,
  `tests/test_screen_stage16.py` and Stage 16's module tests.
- **Older tests that check where a moved menu item was** change with this stage: change only
  the place they expect, keep everything else they check, and list each one in the hand-off's
  "Tests changed".
- **Test what a person does,** not only that something shows: open the menu and pick each
  item, click the bell, Allow and Approve from it with a player's page open beside the DM's,
  stop hosting, restart Hexplore. **Test what a player must never get:** the notifications are
  the DM's alone; read the raw messages a player's page receives and check none of it is
  there.
- A skipped test proves nothing. Never skip, loosen or delete a test to make it pass.

## When to stop

Stop only if: git asks for a sign-in you don't have; the branch `gemini-stage-17` on GitHub
has commits your progress note doesn't know; a step would need deleting or changing something
outside your folder, or a real tunnel or open port; or the same problem has beaten three
different tries and the next steps depend on it. Otherwise work around it, write it down, and
go on.

If you stop, or run out of room or quota, first push what works and bring the progress note up
to date. The owner pastes the same prompt into a new conversation, and it carries on from the
note.

## The rules

`AGENTS.md` (read it now) and `ai-docs/planning/standing-rules.md`, sections 3 and 5 (read
them now). Those sections were written for Claude's own chats: where they talk about pushing
to `main`, briefs or hand-offs, follow this file. The ones that matter most here:

- **The engine has the final say,** and what a person may see is decided in one place
  (`hexmap/visibility.py`'s `Sight`). The notifications go to the DM's screen only.
- **The module stays apart.** Nothing in `hexmap/` imports `online/hexplore_online/`; Hexplore
  reaches it only through the hooks in `hexmap/addons.py`. Without the module, Hexplore has
  no hosting, no bell and none of the module's code.
- **Colors come from the theme** (the `--hx-...` variables in `hexmap/screen/screen.css`),
  never fixed, in dark and light themes.
- **Words:** no lines of explanation, hints or captions of your own, anywhere. No em dashes,
  and never the words "genuine" or "genuinely", in code comments, docs or new text.
- **Keys:** no new keys this stage. The moved menu items keep their commands' ids, so nothing
  a user set in Edit > Shortcuts... is lost.
- **The engine** uses the standard library only (Pillow optional) and runs on Python 3.9: no
  `match`, no `X | Y` types at run time. **The screen** has no build step. **The module**
  follows the same rules.
- **Speed:** panning, zooming and hovering stay smooth at 2,500 hexes and usable at 10,000
  (standing rules section 3), on the DM's screen with six players connected.
- **Clear names, comments where the logic isn't obvious, no dead code.**

## What you build on

- **The menus:** `hexmap/screen/main.js` builds File, Edit, View, Mode and Help with
  `frame.menubar.add(...)`. The items this stage moves are there: Clear Player Layer... in
  File (`file.clear_player_layer`), Players' View... in Edit (`edit.player_view`), Player
  View Window and Lock Player View in View, Install Online Play... and Remove Online Play...
  in Help (shown by `onlineInstalled`). `hexmap/screen/menus.js` has `insertItem`, which the
  add-on loader in `main.js` (`loadAddons`) uses for an add-on's menu items.
- **The module's hooks:** `hexmap/addons.py`: `AddonAPI` (`add_op`, `add_menu`,
  `add_static_dir`, `add_dm_script`), `install_online`, `install_from_bytes`, `remove_online`,
  `install_info`, and `ONLINE_URL`, `ONLINE_SHA256`, `ONLINE_SIZE`. The module's `register`
  is in `online/hexplore_online/__init__.py` (today `api.add_menu("File", "Host Game...",
  after="Clear Player Layer...")`, and `VERSION = "1.0"`).
- **Installing from the Help menu:** `hexmap/screen/help.js` (`installOnline`,
  `removeOnline`): the model for Update Online Play....
- **Hosting:** `online/hexplore_online/hosting.py` (`HostManager`: the waiting joins,
  `pending_chars`, `approve_character` and where it places a character, `dm_notices`, `stop`).
  **The Host Game window:** `online/hexplore_online/screen/host_ui.js` (its Players section
  with join requests and character requests, `syncState`, the notices to the status bar).
- **The toolbar:** `hexmap/screen/frame.js`: the right end is Undo, Redo, Clear paint, a
  divider, Hold and Release (`applyHold`).
- **Interface icons:** `assets/ui-icons/` (read its `README.md`): `svg/<id>.svg`,
  `icons.json`, and PNGs at six scales made by `dev-tools/build_ui_icons.py`;
  `uiIcon(id)` in `hexmap/screen/uiicons.js`.
- **Settings:** find how Stage 16 keeps a setting of its own (the player view's lock, say)
  and keep the start-up question's answer the same way.
- **The module's file:** `dev-tools/build_online.py` builds `dist/hexplore-online.zip`, the
  same bytes every time; its SHA-256 and size go in `hexmap/addons.py`. **The real version 1
  file** is `git show online-v1:dist/hexplore-online.zip` (SHA-256 `5bf37278...`, the value
  in `hexmap/addons.py` on `main` today).

---

## The steps

| Step | What it builds |
|---|---|
| 17.01 | The Online menu |
| 17.02 | Online Play's version, and updating it |
| 17.03 | The module, version 2: Host Game... in Online, and the notifications |
| 17.04 | The bell |
| 17.05 | The Starter Map and the fresh-install setup |
| 17.06 | Speed, the module's file, the README, the hand-off |

### 17.01 The Online menu

- A new top menu **Online**, between Mode and Help, built in Hexplore itself, in this order:
  Host Game... (the module's, when it is installed); a line; Players' View..., Player View
  Window, Lock Player View; a line; Clear Player Layer...; a line; Install Online Play... or
  Remove Online Play..., whichever applies (and Update Online Play..., from 17.02). Never two
  lines together, and no line at the top or bottom: without the module, Online starts with
  Players' View....
- These items leave File, Edit, View and Help, with nothing else changed: the same commands
  and ids, the same ticks, the same windows, and the same greying outside Paint as today.
- **Hexplore puts an add-on's Host Game... at the top of Online,** whatever menu the add-on
  names, so version 1 of the module, which asks for File, shows it there too.
- The menu bar is File, Edit, View, Mode, Online, Help in Paint and Annotate; Showcase has no
  menu bar, as today. Online opens and moves with the keys and the pointer as the other menus
  do.
- Tests: the menu bar's order; each item in Online and gone from its old menu; each one works
  from Online (opens its window, toggles its tick, clears the player layer after asking); the
  greying in Annotate; Online with no module, with version 1 installed (Host Game... at the
  top), and with version 2. Change the older tests that expected the old places, as "Tests"
  says.

### 17.02 Online Play's version, and updating it

- `hexmap/addons.py` says which version of the module this Hexplore expects
  (`ONLINE_VERSION = "2.0"`), beside `ONLINE_URL`, which now points to
  `https://raw.githubusercontent.com/jpaulo2004/Hexplore/online-v2/dist/hexplore-online.zip`,
  `ONLINE_SHA256` and `ONLINE_SIZE`. Hexplore knows which version is installed from the
  loaded module's `VERSION` (a module without one counts as "1.0").
- **Online > Update Online Play...** shows just above Remove Online Play... while the installed
  module is older than `ONLINE_VERSION`. It asks first (OK/Cancel, with the download's size),
  downloads from `ONLINE_URL` (or `HEXPLORE_ONLINE_FROM` in tests), checks the SHA-256 exactly
  as installing does, and only then replaces `addons/hexplore_online/`: unpack into a new
  folder beside it, then swap the two, so a failed download, a wrong file or a full disk
  leaves the installed module as it was and says why. Then it asks to restart Hexplore, as
  installing does.
- **Asked once at start-up:** when Hexplore starts with an older module installed, it asks
  "Update Online Play" / "A newer Online Play is ready (version 2.0). Update it now?" with
  Update and Not now, once for each expected version. Update does what the menu item does.
  Either answer is remembered in the settings, so it never asks again about that version.
- Update Online Play... and Remove Online Play... are greyed while hosting.
- Keep a copy of the real version 1 file for the tests (`tests/data/hexplore-online-v1.zip`,
  or beside the other test data if there is a place for it).
- Tests: with version 1 installed, Update shows and Install doesn't; updating from a version 2
  file (`HEXPLORE_ONLINE_FROM`) installs version 2, with nothing of version 1 left; a wrong
  file is refused and version 1 still loads; the start-up question is asked once, not again
  after a restart, and again when the expected version is newer; Update and Remove greyed
  while hosting; a fresh install gets version 2.

### 17.03 The module, version 2: Host Game... in Online, and the notifications

- In `online/hexplore_online/`: `VERSION = "2.0"`, and Host Game... asks for the Online menu.
- **The notifications,** in `HostManager`: every join request and every character request
  of this hosting session, with when it came, who sent it, the character's name and picture,
  and what became of it: waiting, Allowed, Denied (a join), Approved, Denied (a character). A
  join request whose player leaves before the DM answers drops off the list.
- The DM's screen gets them, newest first, with the host state it already receives, so the
  Host Game window and the bell always agree: answering in one shows in the other at once.
- They clear when hosting stops, and are never saved: not in the map, not on the player layer.
- Players never receive any of it (check the raw messages of two players' pages).
- Allow, Deny, Approve and Deny still go through the requests the Host Game window uses today,
  with the same checks.
- Tests: a join waiting, then Allowed; one Denied; one whose player leaves; a character
  Approved (placed as Host Game's Approve places it) and one Denied; the order; cleared when
  hosting stops; not in a saved map; not in a player's messages.

### 17.04 The bell

- **A hook in Hexplore:** an add-on's DM script can put one control on the toolbar just right
  of Hold and Release. Without an add-on that uses it, nothing is there and the toolbar looks
  as today.
- **The bell,** put there by the module's DM script whenever version 2 is installed, hosting
  or not, wherever Hold shows. A new interface icon `bell` in `assets/ui-icons/`, drawn plain
  like the others (its SVG at its size, a second look under the pointer if the toolbar's
  other icon buttons have one, its PNGs made by `dev-tools/build_ui_icons.py`, its size in
  `icons.json`). Tooltip: "Players waiting to join and characters to approve".
- **The number:** how many items wait (join requests plus characters), on the bell's corner,
  in the theme's colors; no number at zero.
- **The list:** clicking the bell drops it open under the bell, kept inside the window.
  - Waiting items first, newest on top: "<name> wants to join", with Allow and Deny;
    "<player> made a character: <name>", with its picture as the Host Game window shows it,
    Approve and Deny. Approve places the character as Host Game's Approve does (the selected
    hex, or the middle of the map); dragging a character onto a hex stays in the Host Game
    window.
  - Under a line, this session's earlier items, greyed, newest on top, each with what was
    done: Allowed, Denied, Approved.
  - With nothing at all: "Nothing waiting."
  - It closes on Esc, a click outside or the bell. Answering an item keeps it open, and the
    item moves down to the earlier ones.
  - A long name is cut short with an ellipsis, and its tooltip gives it whole.
- The status bar notes stay as they are.
- Tests: no bell without the module or with version 1; the bell with version 2, hosting or
  not; the number following joins and characters as they come and are answered; Allow from
  the bell lets a player's page in; Deny; Approve placing the character on the selected hex;
  the bell and the Host Game window agreeing both ways; the earlier items after answering, and
  gone after Stop Hosting; Esc and a click outside closing it; dark and light screenshots;
  nothing of it in a player's messages.

### 17.05 The Starter Map and the fresh-install setup

- **The map:** `maps/Starter Map.hexmap`, put in the repo by the director exactly as the owner
  made it. Don't change it, re-save it or tidy it.
- **The first start:** the first time Hexplore starts in a folder, it opens a copy of
  `maps/Starter Map.hexmap` as an untitled map: Save asks for a name, and the file in `maps/`
  never changes. Then it records in the settings that the first start has happened, so every
  later start is as today, a new empty map. A map file given at the first start (dropped on
  the launcher, or `py main.py <file>`) opens that file instead, as today, and counts as the
  first start.
- **What counts as a folder's first start:** the repo ships `user_data/settings.json`, so the
  file being there can't be the sign. A setting it doesn't have (`first_start_done`, say) is.
  A folder that has started before (an owner's own, with that setting missing because it
  predates this stage) must not get the Starter Map: tell the two apart by settings only a
  started Hexplore writes (its window's size, say), and write the reason in a comment.
- **The panels on a fresh install, as the owner's picture**
  `ai-docs/mockups/stage-17/fresh-install-layout.png` (taken with the left panel opened; the
  owner: "(left panel should still be minimized on start up)"): the left panel starts
  minimized; opened, its sections are folded, in the picture's order, with the stashed
  sections' buttons along its top as in the picture; the hover window floats at the top left
  of the map, showing "Hover over a hex". Set this in what a fresh install starts with (the
  repo's `user_data/settings.json`, and the code's defaults where a key is missing). A folder
  that has started before keeps its own layout.
- **Check it against the picture** as standing rules section 3 ("Mockups and the user's
  pictures") says: your build at the picture's size with the left panel opened, a difference
  image, and every spot that still differs listed under Choices you might notice.
- **The tests** that use the owner's map (`HEXPLORE_STARTER_MAP`) use `maps/Starter
  Map.hexmap` when the variable isn't set, so they run everywhere now.
- **The README:** getting started says the Starter Map opens the first time.
- Tests: a fresh folder (the repo's `user_data/` copied) opens the Starter Map untitled, with
  the left panel minimized and the panels as the picture; Save asks for a name and leaves
  `maps/` unchanged; the second start opens a new empty map; a file given at the first start
  opens that file; a settings file from a folder that has started before starts as it did.

### 17.06 Speed, the module's file, the README, the hand-off

- **Speed:** `dev-tools/perf12.py` at 50 and 100, compared with the numbers in
  `ai-docs/handoffs/stage-16-handoff.md` ("Claude's check" where it has newer ones); add a row
  for the bell's number and list following six players joining. Fix what is over the targets.
- **The module's file:** run `dev-tools/build_online.py`, commit `dist/hexplore-online.zip`,
  and write its SHA-256 and size in `hexmap/addons.py`. Check with `HEXPLORE_ONLINE_FROM` that
  installing it fresh, and updating to it from the real version 1 file, work end to end. The
  tag `online-v2` doesn't exist yet: Claude's check publishes the module, so a real download
  of version 2 fails until then.
- **The README:** the Online menu (and where its items were before), the bell, and updating
  Online Play.
- The launcher's version says Stage 17; rebuild it only if its code changes.
- **Screenshots** in `ai-docs/screenshots/stage-17/`, looked at by you, dark and light: the
  Online menu with no module, with version 1 and with version 2; the bell with its number;
  its list with join requests, a character's picture and earlier items; "Nothing waiting.";
  Update Online Play... and the start-up question; a fresh install's first start (the Starter
  Map, the left panel minimized), and the left panel opened beside the owner's picture with
  the difference image.
- Write the hand-off and your reply (below).

---

## The hand-off: `ai-docs/handoffs/stage-17-handoff.md`

In the folder with the earlier stages' hand-offs, like `ai-docs/handoffs/stage-16-handoff.md`:
what was built, step by step; the tests (the last summary line, and every skip by name);
**Choices you might notice**; **Every new word** (menu items, where each moved from, window
titles, buttons, messages, in one list); **Tests changed** (each older test you changed, and
what it expected before); **For the icon redesign** (the new id `bell`); speed against the
previous numbers; known issues; and what you couldn't test on this PC (a real download of
version 2 before its tag exists, a real second computer, a phone).

## Your reply

Save it as `ai-docs/planning/stage-17-reply.md` in the stage's last commit ("Hexplore Stage
17"), pushed to `gemini-stage-17`. In it, in this order: where it is (the branch and its last
commit); the tests, your baseline and the last run's summary lines, and every failure, error
and skip by name; what you built that differs from this file, and why; what you didn't do or
couldn't test; the speed rows; and the SHA-256 of `dist/hexplore-online.zip`. Then tell the
owner in one short message that Stage 17 is done.
