# Stage 16 - The Online Update, part 1 (playing together)

The brief for the whole stage. One AI, Google's Gemini in Antigravity on the owner's Windows
PC, builds all of it, starting with no context. Written by the director on 2026-12-20. Lines
marked "(confirmed 2026-12-20)" are the owner's own picks or lines they approved.

**How to read this file:** read everything down to "The steps" now. Then read each step's own
section when you start that step, and the last two sections at the end. After your context
has been compacted, or in a new conversation, read `ai-docs/planning/stage-16-progress.md` and
this opening again before you go on.

---

## What Hexplore is, and what this stage does

Hexplore is a hex-map maker for worldbuilding, tabletop role-playing hex crawls and board
games. You paint hexes with swatches, stamp icons, draw routes, tag hexes and write notes.

- **The engine** is the Python package `hexmap/`: it holds the map and does all the work.
- **The screen** is `hexmap/screen/`: HTML, CSS and JavaScript files the engine serves to an
  app window on the same PC. There is no build step.
- Stages 12 to 15 rebuilt the screen with web tools; the old tkinter screen is gone (its code
  is at the git tag `old-screen`).

**This stage lets a DM play a session with their group:** a player view window for a second
monitor, players' view settings, tokens, a Hold switch, and an **online module** that people
install only if they host games: hosting, joining, players' own screens in a browser, chat,
pings and autosave while hosting. Permissions by tag and fog of war are later stages, not
this one (confirmed 2026-12-20).

**The background:** `ai-docs/planning/online-play-notes.md` is what the owner decided with a
networking adviser on 2026-12-01. Read its "In short" and sections 4, 5, 7 and 8 now. Where it
and this file differ, this file wins: it is newer.

## What the owner decided (confirmed 2026-12-20)

- **The group:** the DM and 2 to 6 players they know, playing live, free only. Players join
  from a browser and install nothing. Phones and tablets: not for now.
- **Two halves.** In Hexplore itself, useful at a table with a TV: the player view window,
  the players' view settings, tokens, the player layer and Hold. In the **online module**,
  only the internet parts: hosting, joining, players' screens, player-made characters, chat,
  pings, "look here" and autosave while hosting. Without the module, Hexplore has no hosting
  menus and none of its code.
- **Installing the module:** a built-in installer downloads the module's file for you, with
  your OK, and checks it before installing. It downloads from this repo, which is public
  again for this (the owner: "Make Hexplore public again").
- **The player view window** follows the DM's view (Level, Scale, pan, zoom), with a lock to
  keep it still. It shows the map only, like Showcase, plus a players' hover window.
- **Hiding from players:** switches by kind (all routes, all icons, all portals, all image
  layers) and one at a time (a "Hidden from players" switch on any single route, icon or
  portal). Hidden things are **never sent** to a player's screen, not merely hidden there.
- **The players' hover window:** the DM ticks which of its sections players get (name,
  terrain, tags, fields, notes, routes, portals). It starts with the hex's name only.
- **Levels and Scales:** players may visit only the Levels and Scales the DM opens to them,
  and switch freely among those. The rest never reach them.
- **Tokens:** the DM makes tokens (a name, owners, an icon or a picture), and players can add
  their own character, which **the DM must approve** before it appears. A player's character
  can be an icon or their own picture: the DM sees the picture when approving, and Hexplore
  shrinks it and caps its size. A party token belongs to everyone. Players move only the
  tokens they own; the DM moves any.
- **Moves:** a player's move shows at once on their screen and slides back if the engine
  refuses it.
- **The DM's edits** show live, with a **Hold** switch: while Hold is on, players keep seeing
  the last released version; one click releases everything held. Players' token moves stay
  live during Hold.
- **Undo:** the DM's Ctrl+Z undoes only the DM's own changes. Players' moves are not on it.
- **The player layer:** everything that comes from playing (tokens and their positions, what
  each player explored, chat history, player-made characters) is kept apart, in its own part
  of the `.hexmap` file. One command clears it; Export can leave it out.
- **Ways in:** a free Cloudflare Quick Tunnel (a new link each session) and same house (the
  local network). Hexplore downloads `cloudflared`, Cloudflare's tunnel program, the first
  time the DM hosts over the internet, with the DM's OK.
- **Joining:** one link for everyone; a player picks their name from the DM's list, and the
  DM clicks Allow. A dropped player reconnects within the session with no second Allow.
- **Chat:** one shared chat, and anyone can whisper to anyone. Chat history is saved on the
  player layer, **except players' whispers to each other**, which are never saved.
- **Pointing:** a ping on a hex that everyone who can see it notices, and the DM bringing
  everyone's view to a spot ("look here").
- **Saving:** autosave into the map file while hosting, a few seconds after changes stop; a
  never-saved map gets a name before hosting starts. This is the only autosave in Hexplore.

**The director's calls** (confirmed 2026-12-20, "All fine as written"):
- A player's move during Hold is checked against what that player can see (the released
  version), never against the DM's held changes.
- Pictures sent over the tunnel are cut to what each player may see and no bigger than their
  screen needs.
- **Safety:** players reach Hexplore only through a separate players' door, which serves the
  player screen and checks every request against that player. The DM's own window, its
  secret and its door stay as they are. Players can never save, export, edit the map or change
  settings. Same-house hosting stays off until the DM turns it on.
- Tests never touch the real internet: a DM screen and player screens run side by side, with
  a stand-in for `cloudflared`.
- **No real session before Claude's check.** A Claude session checks this stage before it goes
  on `main`, the safety of hosting above all.

**Working names.** Nothing in the old screen covers this stage, so its words are new. Use the
names this file gives; where it gives none, pick short plain ones. List every new menu item,
window title and button in the hand-off: the owner reviews them all. **No lines of
explanation, hints or captions under controls, anywhere.**

## How you work

**On your own, to the end.** Don't ask questions. Where something isn't covered, make the
sensible choice and write it down for the hand-off. Stop only for what "When to stop" lists.

**Where.** Everything happens in the clone you are in (`C:\Users\jpaul\Documents\hexplore-gemini`)
and on the branch `gemini-stage-16`. You run commands without asking, so this is a promise you
keep: change, move or delete nothing outside that folder, and install nothing outside its
`.venv`. Never start a real tunnel or open a real port to the network on this PC: tests use
stand-ins.

**Git.**
- One commit for each step, named "16.NN <the step's title>", pushed at once to
  `origin gemini-stage-16`.
- Never push to `main`, never merge into it, never force-push, never rewrite pushed commits,
  never delete a branch, never push a tag. A Claude session checks the stage and puts it on
  `main` (confirmed 2026-12-20).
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
5. Add the step's line to `ai-docs/planning/stage-16-progress.md`, commit, push, go on.

**The progress note,** `ai-docs/planning/stage-16-progress.md`, is your memory. Keep it short:
- "Done": one line a step, with its tests' summary line. Leave commit hashes out.
- "Next": the step you are on, and what is half done.
- "For the hand-off": choices the owner would notice, and every new word, as you make them.
- "Notes": what you learned that the next steps need (helpers you made, traps).

**Tests.**
- Python: `.venv\Scripts\python -m unittest discover tests` from the top folder. It takes
  about 20 minutes. Send the output to a file outside git and read only the summary and the
  failures, so it doesn't fill your context.
- While you build, run only your own test files.
- On `main` before this stage: 1,063 tests; on this PC they pass with Pillow, 1 skipped.
  `Step1514PicturePersonTest` fails now and then: if it fails, run it again alone and note
  it; don't change it. Every step ends with no other failure.
- The screen's tests start Microsoft Edge or Chrome headless by themselves (`tests/chrome.py`).
- Name your files `tests/test_stage16.py` (the engine), `tests/test_screen_stage16.py` (the
  screen), and for the module `tests/test_online_stage16.py` and
  `tests/test_screen_online_stage16.py`; a class per step. Write them like
  `tests/test_stage15.py` and `tests/test_screen_stage15.py`.
- **Two screens at once:** for players, open a second headless page on the players' door (and
  a third for a second player) beside the DM's, and check what each one shows and is sent.
- **Test what a person does,** not only that a window opens: click, type, drag, undo, close,
  open again, drop a connection. **Test what a player must never get:** for every hiding
  switch and every DM-only thing, read the raw messages a player's page receives and check
  the hidden thing is not in them, by id, name and picture.
- A skipped test proves nothing. Never skip, loosen or delete a test to make it pass.

## When to stop

Stop only if: git asks for a sign-in you don't have; the branch `gemini-stage-16` on GitHub
has commits your progress note doesn't know; a step would need deleting or changing something
outside your folder, or a real tunnel or open port; or the same problem has beaten three
different tries and the next steps depend on it. Otherwise work around it, write it down, and
go on.

If you stop, or run out of room or quota, first push what works and bring the progress note up
to date. The owner pastes the same prompt into a new conversation, and it carries on from the
note.

## The rules

`AGENTS.md` (read it now) and `ai-docs/planning/standing-rules.md`, sections 3 and 5 (read them
now). Those sections were written for Claude's own chats: where they talk about pushing to
`main`, briefs or hand-offs, follow this file. The ones that matter most here:

- **The engine has the final say.** A screen sends a request; the engine checks it, changes
  the map, and tells every screen what changed, through that screen's `Sight`
  (`hexmap/visibility.py`). What a person may see is decided there, in one place: every
  snapshot and change a screen is sent is built through it. Never build a player's message
  any other way, and never send something and hide it on the screen.
- **Rebuild, don't just delete.** Where a hex shows something worked out from what is hidden
  (a placeholder name built from a hidden icon's tag, say), build the player's version from
  what they may see. Until permissions by tag exist, hiding is by kind and by item only, so
  this is rare: write down each case you meet.
- **Every change to the map is one undo step,** with an undo label, and a drag is one step.
  Players' moves are not on the DM's undo. Settings are not undo steps.
- **Modes:** what each mode allows is `hexmap/modes.py`. New commands get a place there.
- **Colors come from the theme** (the `--hx-...` variables in `hexmap/screen/screen.css`),
  never fixed, in dark and light themes. A map's, icon's or theme's own colors are data.
- **Words:** no lines of explanation, hints or captions of your own, anywhere. No em dashes,
  and never the words "genuine" or "genuinely", in code comments, docs or new text.
- **Keys:** this stage adds one: the Token Tool on `R` (free in the Orthodox layout), with
  its Southpaw mirror as `hexmap/shortcuts.py` works it out. It belongs to the toolbar's
  tools like `1` to `4` and `Q W E`. No other new keys.
- **The engine** uses the standard library only (Pillow optional) and runs on Python 3.9: no
  `match`, no `X | Y` types at run time. **The screen** has no build step. **The module**
  follows the same rules.
- **Speed:** panning, zooming and hovering stay smooth at 2,500 hexes and usable at 10,000
  (standing rules section 3), on the DM's screen with six players connected and on theirs.
  Painting a stroke with six players connected stays under the same targets on the DM's
  screen.
- **Clear names, comments where the logic isn't obvious, no dead code.**

## What you build on

- **People and sight:** `hexmap/visibility.py` (`Person`, `Sight`, `THE_DM`): today the only
  person is the DM, who sees everything. Each open screen is a `door.Screen` with a `person`
  and a `sight` (`hexmap/door.py`).
- **Requests:** `hexmap/door.py`'s `OPS` merges a table from each `door_*.py`:
  `OPS = {"name": fn(engine, screen, args)}`. Copy the style of `hexmap/door_tags.py`.
  Refuse with `door.RequestError("words")`.
- **The DM's door:** `hexmap/server.py` (`Door`): 127.0.0.1 only, a secret in every address,
  Host and Origin checked. **Leave its safety as it is.** The players' door is a separate one
  (step 16.07).
- **The app window:** `hexmap/app_window.py` (`AppWindow`) and `hexmap/newscreen.py`. The
  player view window is a second `AppWindow`.
- **The map file:** `hexmap/storage.py`. A map keeps unknown keys and parts, so older Hexplore
  opens a map with a player layer and keeps it. The format stays version 2.
- **The document** (`hexmap/model.py`, `hexmap/history.py`): edits, undo, change notices.
- **The modes:** `hexmap/modes.py`, `hexmap/door_modes.py`; Showcase is the map alone.
- **The hover window:** the screen's hover window and `op_hover` in `hexmap/door.py`.
- **Windows on the screen:** `ToolWindow` (`hexmap/screen/windows.js`), `messageBox`
  (`dialogs.js`), `Floater` (`floating.js`). Pieces: `TagPicker` (`tags.js`), `IconLayer`
  (`icons.js`), `frame.checkbox`, `frame.radio`, `menus.popup`, `askText`, `tellBox`,
  `confirmBox`, `frame.tips.add`, `needPillow` (`pillow.js`), the tools' strips
  (`icontool.js`, `routetool.js`).
- **Menus and commands:** `hexmap/screen/main.js` (`frame.menubar.add(...)`,
  `commands.add(cid, fn)`), and `hexmap/shortcuts.py` for the key.
- **Pictures:** `engine.files.photo_store` (`hexmap/session.py`); the map's pictures are served
  by content name (`pic/<name>`).
- **Installing Pillow from inside the app** (`hexmap/door_pillow.py`, `pillow.js`): the model
  for the module's installer.

---

## The steps

| Step | What it builds |
|---|---|
| 16.01 | Players in the engine: the player's sight and the players' view settings |
| 16.02 | The player view window |
| 16.03 | Edit > Players' View...: hiding, the hover window, Levels and Scales, the players' names |
| 16.04 | Tokens, the Token Tool, and the player layer |
| 16.05 | Hold |
| 16.06 | The online module: its shape, and Help > Install Online Play... |
| 16.07 | The players' door, and hosting in the same house |
| 16.08 | Hosting over the internet: the free tunnel |
| 16.09 | Joining: pick a name, the DM's Allow, reconnecting |
| 16.10 | The players' screen |
| 16.11 | Player-made characters |
| 16.12 | Chat, whispers, pings and "look here" |
| 16.13 | Autosave while hosting; Hold and undo with players |
| 16.14 | The safety pass |
| 16.15 | Speed, the module's file, the README, the hand-off |

### 16.01 Players in the engine: the player's sight and the players' view settings

- Add the player role to `Person`, and a players' `Sight`: what all players may see (the
  player view window uses it), and later one per joined player.
- **The players' view settings**, saved in the map (map keys, so older maps open with the
  defaults): the kinds hidden (routes, icons, portals, image layers; all shown by default),
  the hover window's sections players get (name only by default), the Levels and Scales
  opened to players (the map's first Level at its top Scale by default), and the players'
  names list (empty by default).
- **"Hidden from players"** on a single icon, route or portal: a key on that item, kept by
  copies, undo and save.
- A player's sight never sends: hidden kinds or items, hover sections not ticked, Levels or
  Scales not opened, the DM's selection, tools, drafts, previews or settings, and anything in
  a message the player screen doesn't use. Pictures a player isn't sent can't be fetched.
- Tests: for each setting, the DM's messages are unchanged and a player's leave the thing
  out entirely.

### 16.02 The player view window

- **View > Player View Window** opens (and closes) a second app window, sized to a second
  monitor where there is one. It shows the map only, through the players' sight: no menus,
  toolbar, panels or status bar, like Showcase. Closing Hexplore closes it.
- It **follows the DM's view**: the Level, Scale, pan and zoom of the DM's screen, as they
  change. **View > Lock Player View** keeps it where it is until unlocked; unlocking brings
  it to the DM's view.
- **The players' hover window:** hovering a hex in the player view window shows the hover
  window with only the sections players get. Nothing appears when no section is ticked.
- Tokens show in it once 16.04 exists; held changes stay out once 16.05 exists.
- Tests: what it is sent, following and the lock, and the hover window per section.

### 16.03 Edit > Players' View...: hiding, the hover window, Levels and Scales, the players' names

- **Edit > Players' View...**, a `ToolWindow` with four parts:
  - **Hide from players:** Routes, Icons, Portals, Image layers.
  - **Players' hover window:** Name, Terrain, Tags, Fields, Notes, Routes, Portals.
  - **Levels and Scales:** a box for each Level and each Scale players may visit.
  - **Players:** the players' names, with Add..., Rename... and Remove....
- **One at a time:** "Hidden from players" on an icon, route or portal, where the DM already
  works on them (Hex details' lists and the right-click menus), and drawn faded on the DM's
  map, like a ghost of itself.
- Changes show at once in the player view window. Each change is one undo step.
- Tests: each switch by what a person does, and what the players' sight sends after it.

### 16.04 Tokens, the Token Tool, and the player layer

- **The player layer:** its own part of the `.hexmap` file, holding tokens and their
  positions, and (from the module) chat history, what each player explored and player-made
  characters. Older Hexplore keeps the part untouched.
- **A token:** a name, its owners (players from the names list, or "Everyone" for a party
  token), its look (an icon from the map's icon palettes, or a picture), and where it is
  (Level, Scale, hex). Drawn above icons and routes, at a size that reads at every zoom, with
  its name in the hover window's Name section.
- **The Token Tool** (`R`): click a hex to place a new token (a small window for its name,
  owners and look), drag a token to move it, right-click for Edit..., Hidden from players and
  Delete. The DM's token changes are undo steps.
- **File > Clear Player Layer...** asks first (Yes/Cancel), then removes everything on it.
- **File > Export Image...** gets a box, **Tokens**, off by default: tokens are drawn only when
  it's ticked.
- Tests: placing, moving, editing, deleting, undo, save and open, Clear, Export with and
  without.

### 16.05 Hold

- **Hold**, on the toolbar's right end (a switch), and **Release** beside it while anything
  is held. While Hold is on, the DM keeps working as usual, and every players' sight keeps
  the last released version of what changed: looks, icons, routes, portals, image layers,
  names, settings in Players' View. Release sends everything held at once.
- Token moves go out live during Hold. Undo of a held change before release never reaches
  players.
- Tests: hold, change, check the player view window still shows the old version, release,
  check it shows the new one; undo while held.

### 16.06 The online module: its shape, and Help > Install Online Play...

- **The module's code** lives in the repo as the package `online/hexplore_online/`, with its
  own `README.txt`. Nothing in `hexmap/` imports it. Hexplore finds it through one small door
  in `hexmap/addons.py`: if `addons/hexplore_online/` exists in the app folder, Hexplore loads
  it at start, and the module adds its menus, requests and pages through hooks this step
  makes (no module, no hosting menus, none of its code).
- **The module's file:** `dev-tools/build_online.py` builds `dist/hexplore-online.zip` from
  `online/hexplore_online/`, the same bytes every time for the same code (fixed dates, sorted
  names), and prints its SHA-256.
- **Help > Install Online Play...:** asks first (OK/Cancel, with the download's size), then
  downloads the module's file from
  `https://raw.githubusercontent.com/jpaulo2004/Hexplore/online-v1/dist/hexplore-online.zip`,
  checks its SHA-256 against the one written in `hexmap/addons.py`, unzips it into
  `addons/hexplore_online/` only if it matches (refusing any name that leaves that folder),
  and asks to restart Hexplore. A wrong file, no internet or a failed download says so and
  changes nothing. **Help > Remove Online Play...** asks, then removes `addons/hexplore_online/`
  and asks to restart. Show one of the two, never both.
- For development and tests only: the environment variable `HEXPLORE_ONLINE_FROM=<path to a
  zip>` installs from that file instead of downloading, with the same checks.
- The tag `online-v1` doesn't exist yet: Claude makes it when it puts this stage on `main`.
  Write the SHA-256 of your last build into `hexmap/addons.py` in 16.15.
- Add `addons/` to `.gitignore`.
- Tests: installing from a file, a wrong file refused, a zip with `../` names refused, removing,
  Hexplore with and without the module (no hosting menus without it).

### 16.07 The players' door, and hosting in the same house

- **The players' door** is a second server, in the module, apart from the DM's door. It serves
  only: the player screen's page and the screen files it needs, the pictures that player's
  sight has sent them (checked one by one), and a WebSocket for players. Nothing else,
  whatever the address.
- It listens on 127.0.0.1 on its own port. **Same house** makes it listen on the local network
  too, only while hosting with Same house on. Windows may ask once whether Hexplore may accept
  connections: that is Windows' own window.
- **File > Host Game...** (with the module): a window with **Same house** and **Internet**
  switches, the link for each (with Copy), the players list (16.09) and **Stop Hosting**.
  Closing the window keeps hosting; Stop Hosting or closing Hexplore ends it and closes every
  player's connection.
- Each request checks its Host and Origin: the link's own host only (the local address, or the
  tunnel's name from 16.08).
- Tests: the door serves only what it should (try the DM's addresses, other files, `..`, and
  pictures not sent), Host and Origin checks, stopping.

### 16.08 Hosting over the internet: the free tunnel

- **Internet** in the Host Game window starts a Cloudflare Quick Tunnel to the players' door:
  `cloudflared tunnel --url http://127.0.0.1:<port> --no-autoupdate`, reading the
  `https://<name>.trycloudflare.com` link from its output. It stops when hosting stops or
  Hexplore closes, and never runs otherwise.
- **The first time,** if `cloudflared` isn't in `addons/cloudflared/`, Hexplore asks first
  (OK/Cancel, naming Cloudflare and the size), downloads it from Cloudflare's own GitHub
  releases (`github.com/cloudflare/cloudflared/releases`), one pinned version for each system,
  and checks it against the SHA-256 written in the module for that version and system.
  Look the version and its sums up once, from the release page, and write them in.
- If the tunnel can't start or its link never comes, say so plainly; Same house still works.
- Tests use a stand-in `cloudflared` (a small script that prints a fake link and serves
  nothing): never the real one, never the internet.

### 16.09 Joining: pick a name, the DM's Allow, reconnecting

- A player opens the link and sees the names from the DM's list that aren't taken, picks
  theirs, and waits. The DM sees "<name> wants to join" in the Host Game window (and a short
  note on the status bar) with **Allow** and **Deny**.
- Allowed, the player's page gets a random session key, kept in that tab
  (`sessionStorage`); every connection needs it. A dropped tab reconnects with it and is
  recognized, with no second Allow, until hosting stops or the DM removes the player
  (**Remove** in the players list). Nobody can take a name already joined.
- Tests: join, deny, allow, two players, a dropped connection coming back, a removed player
  locked out, a wrong or old key refused.

### 16.10 The players' screen

- The player screen is the map through that player's sight, with: the players' hover window,
  a list of who's here, the chat (16.12), the Levels and Scales the DM opened (switching among
  them), and their own pan and zoom. No menus, toolbar, editing tools or windows of the DM's.
  The DM's theme.
- **Moving tokens:** a player drags a token they own; it moves at once on their screen, and
  slides back to where the engine says it is if the engine refuses the move. The DM sees it
  move live. A player can't move a token they don't own.
- Tests: what a player is sent and shown, moving, a refused move sliding back, two players
  seeing each other's moves.

### 16.11 Player-made characters

- **Add your character...** on the player screen: a name, and an icon from the map's icon
  palettes (only icons the player may see) or their own picture.
- **A picture:** PNG or JPEG only. The player's browser shrinks it to 256 pixels on its
  longer side and sends it as PNG; the engine checks it is a PNG of at most 256 by 256 and
  250 KB, and refuses anything else. It goes in the photo store like any picture.
- The DM sees "<name> made a character" with the picture and **Approve** / **Deny**. Approved,
  it becomes a token on the player layer owned by that player, placed where the DM drops it
  (or on the hex the DM chose last); the DM can edit or remove it like any token.
- Tests: an icon character, a picture character, a wrong file refused, deny, approve.

### 16.12 Chat, whispers, pings and "look here"

- **Chat:** a panel on the player screen and in the DM's Host Game window. One shared chat;
  a **Whisper to** list sends a line to one person (players to each other too). A line is at
  most 500 characters, shown as plain text, never as HTML.
- **Saved:** the shared chat and whispers to or from the DM, on the player layer. Players'
  whispers to each other are never saved and never shown to the DM.
- **Ping:** a player or the DM pings a hex; everyone who can see that hex sees a short pulse.
  Pings are never saved.
- **Look here** (the DM): brings every player's view to the DM's view.
- Tests: chat, whispers (who gets them, what is saved), pings by sight, look here.

### 16.13 Autosave while hosting; Hold and undo with players

- **Autosave while hosting:** a few seconds after changes stop, Hexplore saves the open map
  into its file. A never-saved map asks for a name (the Save window) before hosting starts.
  Never while not hosting.
- **Hold with players:** a player's move during Hold is checked against what that player can
  see (the released version). If the DM's held change touches a hex with a player's token,
  the token stays until release.
- **The DM's undo** undoes only the DM's own changes; if a player's move touched that token
  since, it says so (as a note on the status bar) and leaves it.
- Tests: autosave timing and never outside hosting, a move during Hold, undo with a player's
  move in between.

### 16.14 The safety pass

Go through the players' side as if you were a player trying to see or change what you
shouldn't, and fix what you find:
- Every player request is on one list of what players may do (`PLAYER_OPS`), each checked
  against that player. Anything else is refused.
- Size limits on every message and upload; a limit on how many requests a player sends a
  second; a limit on how many people can wait to join.
- Names, chat and anything a player types is shown as text, never as HTML, on every screen.
- No address on the players' door reaches the DM's door, the DM's secret, a file outside
  what it serves, or a picture that player wasn't sent.
- Tests for each, written as a player trying.

### 16.15 Speed, the module's file, the README, the hand-off

- **Speed:** `dev-tools/perf12.py` at 50 and 100, compared with
  `ai-docs/planning/remove-old-screen-reply.md` section 6; add rows for the player view window
  open, six players connected (hover, pan and a paint stroke on the DM's screen), and a
  player's token move. Fix what is over the targets.
- **The module's file:** run `dev-tools/build_online.py`, commit `dist/hexplore-online.zip`,
  and write its SHA-256 in `hexmap/addons.py`. Check that installing from it with
  `HEXPLORE_ONLINE_FROM` works end to end.
- **The README:** the player view window, Players' View, tokens, Hold, the player layer, and
  a section on the online module: installing it, hosting, joining.
- The launcher's version says Stage 16; rebuild it only if its code changes.
- Write the hand-off and your reply (below).

---

## The hand-off: `ai-docs/handoffs/stage-16-handoff.md`

At the top of the repo, like `ai-docs/handoffs/stage-15-handoff.md`: what was built, step by step; the tests
(the last summary line, and every skip by name); **Choices you might notice**; **Every new
word** (menu items, window titles, buttons, messages, in one list); speed against the previous
numbers; known issues; and what you couldn't test on this PC (a real tunnel, a real second
computer in the house, a real browser on a phone).

## Your reply

Save it as `ai-docs/planning/stage-16-reply.md` in the stage's last commit ("Hexplore Stage 16"),
pushed to `gemini-stage-16`. In it, in this order: where it is (the branch and its last
commit); the tests, the last run's summary line, and every failure, error and skip by name;
what you built that differs from this file, and why; what you didn't do or couldn't test;
the speed rows; and the SHA-256 of `dist/hexplore-online.zip`. Then tell the owner in one short
message that Stage 16 is done.
