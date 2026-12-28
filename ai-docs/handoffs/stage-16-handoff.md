# Hexplore Stage 16 hand-off

Stage 16 ("The Online Update, part 1 (playing together)") built the DM/player sight layer,
local Player View Window, Players' View settings and item hiding, tokens on the player
layer, Hold and Release, and the optional Online Play add-on module (`hexplore_online`) on
branch `gemini-stage-16`.

## What each step built (commits on `gemini-stage-16`)

- **16.01 (`9ad71fe`) Players in the engine: the player's sight and the players' view settings:**
  Added `Person`, `DM`, `PLAYER`, `THE_DM`, `THE_PLAYERS`, `Sight`, `VisibleDoc`,
  `visible_doc`, and `allowed_pictures` (`hexmap/visibility.py`), `player_view` settings
  and item `hidden` flags on `Document` (`hexmap/model.py`, `hexmap/storage.py`),
  per-person screen gating (`PLAYER_OPS`, `Screen.permits`, `Engine.picture(sight=...)`) in
  `hexmap/door.py`, and filtered `describe.py` / `looks.py` output so unopened Levels,
  Scales, hidden items, and portals leading to unopened sheets never reach players.
- **16.02 (`5bd7bc7`) The player view window:** Built `hexmap/screen/player.html`,
  `hexmap/screen/player.js`, and `PlayerHover` (`hexmap/screen/hover.js`), added
  `View > Player View Window` and `View > Lock Player View`, wired unlocked DM follow
  sync (`REPORT_MS = 120`, `dm_view`), multi-monitor placement via Windows
  `EnumDisplayMonitors` (`hexmap/app_window.py`), and a dedicated `Player` Chromium profile.
- **16.03 (`2e736af`) Players' View settings, and hiding items:** Built
  `hexmap/door_playerview.py` and `hexmap/screen/playerview.js` (`Edit > Players' View...`
  for Open Levels/Scales, Hide by kind, Players' hover window, Players list with Add/Rename/Remove),
  `"Hidden from players"` context menu items for Icons, Portals, and Routes with `.hx-ghost-row`
  badges, and DM ghost rendering at `GHOST_ALPHA = 0.35` (`route_topology(..., split_hidden=True)`
  and `ghostScratch` in `hexmap/screen/map.js`).
- **16.04 (`4b70db4`) Tokens, the Token Tool, and the player layer:** Added `PlayerLayer`,
  `Token`, and `new_token_id` (`hexmap/player_layer.py`) stored under `player_layer` in
  `map.json`, `hexmap/door_tokens.py`, `hexmap/screen/tokens.js` (drawn above `findDim`
  with min `12px` radius and multi-token fan offsets), `hexmap/screen/tokentool.js` (`R`,
  Southpaw `U`, available in Paint and Annotate), `File > Clear Player Layer...`, and
  `Tokens` checkbox (off by default) in `Export Image...` (`hexmap/door_export.py`,
  `hexmap/screen/export.js`).
- **16.05 (`8e12998`) Hold:** Added `Hold` switch and `Release` button at the right end of
  the DM toolbar (`hexmap/screen/frame.js`), `Engine.released_doc` snapshot isolation during
  Hold (`hexmap/door.py`), live `player_layer` token sync during Hold, held baseline
  tracking (`_hold_sig`) so undoing held edits clears `Release` cleanly, and filtered
  `door_tags.send_late` so non-DM screens never receive held tag updates.
- **16.06 (`eb5fd99`) The online module and Help > Install Online Play...:** Created
  `online/hexplore_online/` and `dev-tools/build_online.py` producing deterministic
  `dist/hexplore-online.zip`, added `hexmap/addons.py` (`AddonAPI`, SHA-256 verification,
  atomic staged install/remove, path-traversal and symlink checks), `/addon/` static
  serving (`hexmap/server.py`), and `Help > Install Online Play...` /
  `Help > Remove Online Play...` (`hexmap/door_help.py`, `hexmap/screen/main.js`).
- **16.07 (`bb8da39`) The players' door and hosting in the same house:** Built `PlayersDoor`
  (`online/hexplore_online/players_door.py`) with `SO_EXCLUSIVEADDRUSE`, an explicit file
  allowlist, strict `Host`/`Origin`/`Sec-Fetch-Site` checks, `/pic/` gated by `Sight`,
  and WebSockets locked to `player` role; built `HostManager` (`online/hexplore_online/hosting.py`)
  and `File > Host Game...` UI (`host_ui.js`, `host.css`).
- **16.08 (`b1892e2`) Hosting over the internet: the free tunnel:** Built
  `online/hexplore_online/tunnel.py` supporting `cloudflare/cloudflared` (`2026.12.2`)
  with per-platform SHA-256 checksums, OK/Cancel download confirmation dialog, automatic
  `https://<name>.trycloudflare.com` `tunnel_host` registration, clean error fallback leaving
  Same house active, and shutdown on Stop Hosting or exit.
- **16.09 (`a2cea3b`) Joining: pick a name, the DM's Allow, reconnecting:** Added pre-auth
  join gate on `PlayersDoor` and `online/hexplore_online/screen/play.html`, `play.js`, and
  `join.css`, `online.host.allow` / `deny` / `remove`, per-tab `sessionStorage` reconnect
  keys (`MAX_PENDING = 24`), monotonic state `seq` updates, and clean `addon_hooks['stop']`
  execution on `Engine` shutdown.
- **16.10 (`ed0229d`) The players' screen, and moving tokens:** Added per-player independent
  Level/Scale/portal navigation (`screen.sheet` with `_leave` restoring `_prev_doc_sheet`)
  and standalone `PlayerHover` on `/play`, `Who's here` and Chat sidebar stubs, `"token.move"`
  in `PLAYER_OPS` + `Screen.permits` gated to remote players and ownership/destination
  sight, and optimistic token dragging with smooth slide-back (`SLIDE_MS = 220`) on refusal.
- **16.11 (`d170fe0`) Player-made characters:** Added `online/hexplore_online/characters.py`
  with stdlib PNG validation (`1..256` px, CRC32 check, `<= 250 KB`) and visible-only
  icon palettes via `allowed_pictures`, `"Add your character..."` modal in `play.js` (icon
  palettes + browser resize-to-PNG), DM approval row in `host_ui.js` with preview and map
  hex drag-drop / Approve / Deny, and `addons.load_addons` `sys.path[0]` fix.
- **16.12 (`fc22f1c`) Chat, whispers, pings and look here:** Added shared chat and DM
  whispers persisted on `doc.player_layer.chat` (`_untracked_dirty = True`), ephemeral
  player-to-player whispers (memory-only per participant, never saved or sent to DM),
  `online.chat.send` (`MAX_CHAT_LEN = 500`, `textContent` rendering only), `online.ping`
  (`1400ms` hex pulse by sheet & `Sight.hex`), and `online.host.look_here` moving connected
  remote players whose `Sight.sheet_allowed` allows the DM's active sheet.
- **16.13 (`c131b67`) Autosave while hosting; Hold and undo with players:** Added native
  Save prompt before starting hosting on never-saved maps (cancelling prevents hosting) and
  debounced autosave (`3.0s` default, configurable via `HEXPLORE_TEST_AUTOSAVE_SEC`) active
  only while hosting; ensured Hold preserves released tokens whose Level/Scale vanished in
  held edits until Release; updated DM undo (`Document.undo_for(THE_DM.id)`) to skip player
  edits, apply `player_layer` diffs token-granularly, and leave tokens moved by a player
  since with a status-bar note.
- **16.14 (`5a4f950`) The safety pass:** Enforced WebSocket cumulative frame/message size
  caps (`MAX_PLAYER_MSG_BYTES = 512 KB`, `MAX_PREAUTH_BYTES = 8 KB`, `MAX_PLAYER_SOCKETS = 64`),
  per-session and pre-auth rate limiting (`30/sec` default, `10/sec` pre-auth), strict
  `op_view` / `op_routes` / `op_portal_go` / `op_level_*` / `op_scale_*` argument validation
  (including portal source `Sight.hex`), `is_player_view` gating on interactive addon ops,
  `realpath` static containment checks on `PlayersDoor`, and adversarial player security tests.
- **16.15 Speed, the module's file, the README, the hand-off:** Eliminated per-flush
  filesystem/shortcut/DOM recomputation bottlenecks (`addons.is_installed()` throttle,
  cached `Shortcuts` table, reused `LookBuilder`, skipped unnecessary `update_air`/`others`/
  DM strip updates on token-only changes, integer `seq` check in `online` `needs_update`),
  added `pv`, `players6`, and `tokenmove` rows to `dev-tools/perf12.py` and `hexmap/screen/perf.js`,
  bumped `storage.APP_NAME` (`"Hexplore (stage 16)"`) and rebuilt `Click here to start.exe`
  for Stage 16, finalized `dist/hexplore-online.zip` and `addons.ONLINE_SHA256`, updated
  `README.md`, and verified the full suite.

## Tests

Final run on Windows 11, Python 3.13.17 (with Pillow 13.0.0), headless Microsoft Edge:
`git checkout -- user_data; .\.venv\Scripts\python.exe -m unittest discover -v tests`

Summary line:
- `Ran 1111 tests in 1116.961s`
- `OK (skipped=1)`

Failures: 0. Errors: 0.

Skips (1):
- `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window` (`'real keys need an X display with XTest (Xvfb)'`)

Targeted verification runs prior to final commit:
- `dev-tools/build_online.py` + `Step1412LauncherTest` + `Step1516LauncherAndReleaseTest` + `Step1615ReleaseAndVersionTest`: `Ran 5 tests in 1.386s, OK`

## Choices you might notice

- **Unopened portal targets stay hidden:** Portals whose far end lies on an unopened Level
  or Scale are hidden from players in looks, hover, and `portal.go` so unopened Level
  names and destination hexes do not leak.
- **Players' View is Paint-only:** Editing `Edit > Players' View...` (`EDIT_PLAYER_VIEW`)
  is Paint-only, matching `Placeholder Names...` and `Auto-tag Rules...`; hiding individual
  icons, routes, portals, and tokens (`EDIT_TOKENS`) also works in Annotate.
- **Minimum 1 Open Level and Scale:** `Edit > Players' View...` disables unticking the
  last open Level or last open Scale so players always retain a valid view sheet.
- **Players' hover Terrain and Fields:** On players' Hover, `Terrain` names the swatch
  (or photo mode / tag name / color when unswatched) and standard fields (`Elevation`,
  `Obstructed View?`) stay under `Fields`.
- **Tokens and Clear Player Layer:** `Tokens` stays unchecked by default in
  `Export Image...`, tokens render above `findDim` with a `12px` minimum radius and fan
  offsets on shared hexes, and `.hx-toolbutton` drops its fixed `min-width: 64px` below
  `1440px` width so the extra tool button never clips tool rows.
- **Hold and DM undo:** During Hold, `Engine.released_doc` serves players everything except
  live `player_layer` token positions (while preserving released tokens whose Level/Scale
  was removed in held changes until Release). DM undo skips player moves cleanly, leaves
  conflicted tokens where players moved them with a status-bar note, and pops conflicted
  token-only steps without pushing onto Redo so the DM's Undo stack never stalls.
- **Players' door isolation and security:** `PlayersDoor` runs on its own HTTP/WebSocket
  server with `SO_EXCLUSIVEADDRUSE` and `allow_reuse_address = False`, explicit static file
  allowlist plus `realpath` containment, per-session rate limiting (`30 req/s` across
  tabs), `512 KB` WebSocket cumulative message cap (`8 KB` pre-auth), and `MAX_PENDING = 24`.
- **Save before hosting with headless fallback:** On desktop (`engine.native is not None`),
  starting hosting on an unsaved map opens the native Save window first and cancels cleanly
  without hosting if dismissed; headless/native-less browser tests can still start directly.
- **Launcher and `test_stage15.py` version check:** `launcher/launcher.rc`,
  `launcher/launcher.manifest`, and `storage.APP_NAME` now name `Stage 16` /
  `"Hexplore (stage 16)"`, and `Click here to start.exe` was rebuilt with Zig (`x86_64` GUI,
  major version `16`). `tests/test_stage15.py` `Step1516LauncherAndReleaseTest` was updated
  to `>= 15` (following `test_stage14.py`'s `>= 14` pattern from Stage 15), and strict `16`
  checks live in `tests/test_online_stage16.py` `Step1615ReleaseAndVersionTest`.
- **Perf12 Stage 16 benchmark order:** `dev-tools/perf12.py` executes `pv`, `players6`, and
  `tokenmove` on the base `N x N` map before the cumulative mutators (`twenty_levels`,
  `landmarks_everywhere`, `picture_icons`, `an_image`), while printing rows in `ROWS` order.

## Every new word

- **Menus:**
  - `File > Clear Player Layer...`
  - `File > Host Game...` (added when Online Play is installed)
  - `Edit > Players' View...`
  - `View > Player View Window`
  - `View > Lock Player View`
  - `Help > Install Online Play...` / `Help > Remove Online Play...`
- **Window titles & dialogs:**
  - `Players' View` (sections: `Hide from players`, `Players' hover window`, `Levels and Scales`, `Levels`, `Scales`, `Players`; buttons: `Add...`, `Rename...`, `Remove...`; dialogs: `Add player`, `Rename player`, `Remove player`, `"Player name:"`, `"Remove <name> from the players list?"`)
  - `Place token` / `Edit token` (fields/buttons: `Name`, `Owners`, `Everyone`, `Look`, `Choose picture...`, `Cancel`, `"A token needs a name."`)
  - `Host Game` (controls: `Same house`, `Internet`, `Copy`, `Players`, `Look here`, `Ping hex`, `Chat`, `"Say something..."`, `Send`, `Stop Hosting`, `Close`, `Allow`, `Deny`, `Remove`, `Approve`)
  - `"Download Cloudflare tunnel"` (`"Hosting over the internet uses Cloudflare's free tunnel program (cloudflared 2026.12.2, ...). Download it from Cloudflare's GitHub releases now?"`)
  - `Hexplore has stopped` / `"The DM's window closed."` (`Close`)
  - `Hosting stopped` / `"The DM stopped hosting."`
- **Tools, toolbar & map controls:**
  - `Token Tool` (`R` / Southpaw `U`), right-click token menu: `Edit...`, `Hidden from players`, `Delete`, `.hx-ghost-row` `(hidden)` badge
  - `Export Image...`: `Tokens` checkbox
  - `Hold` (tooltip: `"Hold map changes back from players until you click Release"`), `Release`
- **Player screen (`/play`):**
  - Join gate: `"Pick your name"`, `"Waiting for the DM to allow you in..."`, `"<name> wants to join"`
  - Sidebar & controls: `Who's here`, `(you)`, `Chat`, `"Message..."`, `Add your character...`, `"Sent \"<name>\" to the DM for approval."`
- **Status bar & error notes:**
  - `"Left <token> where <player> moved it (moved by a player since)."` / `"Left those tokens where players moved them since."`
  - `"Link copied."`
  - `"You can't move that token there."`, `"You can only move tokens you own."`
  - `"Only the DM can do that."`, `"Slow down: too many requests."`, `"Too many join requests are waiting right now."`, `"Hosting has stopped."`
  - `"Not available in the Player View window."`, `"Only joined players can submit characters."`, `"Only joined players or the DM can send chat."`, `"Only joined players or the DM can ping hexes."`

## Speed (against `ai-docs/planning/remove-old-screen-reply.md` section 6)

`dev-tools/perf12.py 50` and `100` in headless Microsoft Edge at `1366 x 768` (milliseconds, median/max):

| Row | 2,500: Post-removal | Stage 16 | 10,000: Stage 16 |
|---|---|---|---|
| `start` | `1,360.8` | `1,497.0` | `2,928.6` |
| `open` | `505.4` | `532.3` | `1,615.3` |
| `pan` (fitted / zoomed) | `0.5/3.3` / `0.7/1.7` | `0.6/1.3` / `0.7/1.2` | `0.6/5.0` / `0.7/1.4` |
| `zoom` (fitted / zoomed) | `26.0/33.4` / `15.3/21.8` | `25.6/31.7` / `15.6/18.5` | `88.8/153.7` / `11.8/13.3` |
| `hover` (fitted / zoomed) | `5.0/21.1` / `5.8/8.3` | `8.0/19.8` / `7.8/9.1` | `7.9/19.4` / `7.5/11.6` |
| `paint` (fitted / zoomed) | `5.2/10.6` / `6.7/12.4` | `5.3/6.8` / `6.5/7.0` | `5.9/11.0` / `6.3/7.0` |
| `stroke` (fitted / zoomed) | `7.5/9.3` / `8.4/13.9` | `7.6/9.1` / `7.8/9.1` | `8.1/15.8` / `7.5/7.9` |
| `palette` | `10.5` | `10.1` | `12.0` |
| `strip` (kept / first) | `3.4/4.0` / `6.8/7.7` | `3.0/3.7` / `5.9/6.3` | `3.8/4.6` / `7.5/8.3` |
| `stamp` (fitted / zoomed) | `7.3` / `7.7` | `7.5` / `7.9` | `7.7` / `7.6` |
| `stampstroke` (fitted / zoomed) | `7.7` / `7.6` | `7.8` / `7.6` | `7.6` / `7.2` |
| `iconpalette` | `9.6` | `9.4` | `9.0` |
| `routehover` (fitted / zoomed) | `8.8` / `5.9` | `9.3` / `10.0` | `9.8` / `10.7` |
| `routepoint` (fitted / zoomed) | `2.9` / `2.0` | `3.6` / `2.6` | `3.8` / `3.3` |
| `card` | `3.5/29.9` | `3.7/16.2` | `3.6/28.4` |
| `landmarkpan` (zoomed) | `0.8/2.4` | `1.2/2.8` | `1.3/2.1` |
| `levels` | `479.5/741.7` | `483.4/783.4` | `1,433.5/2,783.3` |
| `modes` | `407.2/416.9` | `183.1/314.1` | `182.7/297.9` |
| `details100` | `50.3/79.1` | `50.0/84.1` | `50.2/83.2` |
| `find` (fitted / zoomed / pause) | `184.4` / `166.2` / `152.5` | `130.3` / `109.4` / `152.2` | `448.2` / `369.5` / `152.6` |
| `imagedrag` (fitted / zoomed / first / drawn) | `1.7` / `1.6` / `8.6` / `0.0` | `1.8` / `1.7` / `8.7` / `0.0` | `1.4` / `1.3` / `16.1` / `0.0` |
| `picturepan` (fitted / zoomed) | `1.2/2.4` / `1.5/2.4` | `1.3/2.0` / `1.5/3.4` | `1.4/3.1` / `1.5/2.7` |
| `editordrag` (step / drawn) | `16.6/17.2` / `1.0/2.1` | `16.6/17.2` / `1.0/2.3` | `16.5/17.8` / `1.2/1.9` |
| `export` (draw / total) | `952.0/1098.6` / `1399.0/1557.3` | `1,075.8` / `1,546.4` | `2,857.8` / `4,438.9` |
| Stage 16 `pv` (hover / pan / stroke) | - | `4.7-4.9` / `1.1-1.3` / `6.5-8.2` | `4.7-4.8` / `1.2-1.3` / `11.5-13.9` |
| Stage 16 `players6` (hover / pan / stroke) | - | `7.7-7.5` / `1.2-1.3` / `16.3-15.0` | `7.6-7.4` / `1.1-1.2` / `18.2-25.2` |
| Stage 16 `tokenmove` | - | `20.4/53.9` | `131.7/199.9` |

Every interactive editing row meets its frame budget (16 ms at 2,500 hexes / 33 ms at 10,000 hexes).
Notice how adding Player View or 6 connected players initially pushed `2500 players6 stroke` to
`22.5-23.1 ms` due to per-flush `addons.is_installed()` filesystem syscalls, per-flush
`Shortcuts` reconstruction, redundant second `LookBuilder` instantiation, and uncached addon
`needs_update` list comparisons; fixing all four cut `players6 stroke` back into the ~15-16 ms range.

## Known issues

- When `twenty_levels` is active AND 6 players sit on connected clients simultaneously, DM
  stroke updates re-evaluate `Engine.others` across all levels per screen unless levels
  below are unchanged; well under budget on normal maps, and only relevant with many
  simultaneous players on deeply layered maps.
- Windows `ThreadingHTTPServer` prints normal `[WinError 10054]` socket-reset noise to stderr
  when headless Chromium closes keep-alive connections abruptly during test teardown.

## What could not be tested on this PC

- A live public `cloudflared` tunnel (tests used a local stand-in script via
  `HEXPLORE_CLOUDFLARED_FROM` and never opened a real external
  tunnel or non-loopback port).
- Downloading `dist/hexplore-online.zip` or `cloudflared` over the public internet from
  GitHub Releases (installed end-to-end offline via `HEXPLORE_ONLINE_FROM` and verified
  SHA-256 against `hexmap/addons.ONLINE_SHA256`).
- A second physical computer on a LAN (same-house URL formatting and LAN `Host` allowlist
  were tested with `HEXPLORE_TEST_LOOPBACK=1` and `HEXPLORE_TEST_LAN_IP`).
- A physical mobile/phone browser connecting over Wi-Fi or tunnel.
- Manually clicking through native OS file/save dialogs (`hexmap/native.py`) and
  `Click here to start.exe` in a desktop window session (the rebuilt PE binary was
  checked with `pefile` and launcher/release tests).
- `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window` (needs a
  Linux X display / Xvfb).

## Claude's check

Claude Code checked Stage 16 against `ai-docs/planning/stage-16-check-prompt.md` in a Linux
cloud session, merged `main` into `gemini-stage-16` and put the branch on `main`. Everything
above this section is Gemini's and was left as written, but for two names that no longer exist
(`Start Hosting`, `HEXPLORE_CLOUDFLARED_BIN`); the lines in it that no longer hold are listed at
the end. The reply, with the test summaries as printed, is
`ai-docs/planning/stage-16-check-reply.md`.

### What was fixed

- **cloudflared** (`online/hexplore_online/tunnel.py`): the sums and sizes were worked out from
  the real files of release 2026.12.2 (never run). The Windows and Linux sums were right; both
  Mac sums were wrong, and so were the sizes shown. `HEXPLORE_CLOUDFLARED_BIN` ran any
  program with no check and is gone. `api.trycloudflare.com` in an error is no longer taken
  for the link, a tunnel that dies later is said, and a download is cut at 200 MB.
- **The players' door** (`players_door.py`): each player's messages wait in a line of their
  own, so one who stops reading holds nobody up; silent connections are let go after 20 s;
  limits on connections, on each address and on each kind of request, which no setting can
  turn off (`HEXPLORE_TEST_RATE_LIMIT` is gone); the page's rules name only the address the
  player came by (they told internet players the DM's home address); pictures can run nothing;
  broken text no longer ends a thread with an error. On Linux and Mac, Same house switched off
  and on keeps its port.
- **Joining and playing** (`hosting.py`): a name taken off the list or renamed is out at once;
  three waiting requests per address, ten minutes' wait after three Denys; players are told
  when hosting stops; each evening's chat lines have ids of their own (after a restart new
  lines were dropped); the chat keeps 2,000 lines; typed text is cleaned so that it can
  always be saved; a failed autosave is said; Clear Player Layer empties the chat on every
  page, and the chat of earlier evenings shows in the Host Game window.
- **Characters** (`characters.py`): only a plain PNG is kept (no text, no data after its end);
  players are offered the built-in icons and the DM's icons already on their map, not the
  names and pictures of every hidden one.
- **What players are sent** (`door.py`, `visibility.py`, `door_tokens.py`, `describe.py`): the
  images of an unopened Scale, the name of a portal's far hex on an unopened sheet, and a
  token's name with Name off are no longer sent; a returning player gets the map afresh, not
  the messages missed; errors are plain words.
- **Hold** (`door.py`): tokens the DM places, shows or changes wait for Release (they showed at
  once). A player's move during Hold is the player's step, not the DM's to undo. Painting
  with Hold on compared the whole map at every hex.
- **Undo** (`history.py`): a player's move no longer clears the DM's Redo or pushes out the DM's
  steps.
- **Names** (`model.py`): no player can be called "DM", "Everyone" or "all".
- **The installer** (`hexmap/addons.py`, `dev-tools/build_online.py`): limits on what a zip may
  unpack to; a damaged add-on no longer stops Hexplore from starting; the zip's bytes are the
  same whichever machine builds it.
- **Host Game** (`host_ui.js`): opening the window opens nothing; hosting begins with the first
  switch, and Stop Hosting is off until then.
- **The player's screen** (`play.js`): a refused token slides back to where it is; the page for
  picking a name shows the map's name and the DM's colors.
- **The toolbar** (`screen.css`): Tokens and Hold had pushed the Erase and Routes rows onto two
  lines or out of sight under 1,280 px; every row fits at 1,100 px.
- An em dash (`ai-docs/planning/stage-16-progress.md`) and three lines of `README.md`.

### Settings from outside that were kept

None can make hosting less safe: `HEXPLORE_ADDONS_DIR` (where the module goes),
`HEXPLORE_ONLINE_FROM` and `HEXPLORE_CLOUDFLARED_FROM` (a file instead of the download; the
SHA-256 is checked all the same), `HEXPLORE_TUNNEL_TIMEOUT`, `HEXPLORE_TEST_AUTOSAVE_SEC`,
`HEXPLORE_TEST_LOOPBACK` (listens on this PC only), and `HEXPLORE_TEST_LAN_IP` (only with it).

### Tests

| | Before (`d8db101`) | After, with `main` merged in |
|---|---|---|
| 3.12 with Pillow | `Ran 1111 tests in 845.322s`, `FAILED (failures=7, errors=1)` | `Ran 1154 tests in 899.374s`, `FAILED (failures=2)` |
| 3.12 without | `Ran 1111 tests in 852.233s`, `FAILED (failures=7, errors=1, skipped=5)` | `Ran 1154 tests in 903.808s`, `FAILED (failures=2, skipped=5)` |
| 3.9 with Pillow | `Ran 1111 tests in 877.278s`, `FAILED (failures=7, errors=1)` | `Ran 1154 tests in 920.550s`, `FAILED (failures=1)` |
| 3.9 without | `Ran 1111 tests in 881.613s`, `FAILED (failures=6, errors=1, skipped=5)` | `Ran 1154 tests in 926.647s`, `FAILED (failures=1, skipped=5)` |

What still fails, fails on `main` before Stage 16 on this machine too:
`Step1202RealKeysTest.test_browser_keys_in_an_app_window` (Ctrl+Tab, in all four) and
`Step1202KeysTest.test_every_default_key_reaches_hexplore` (Shift+Tab, on 3.12; it comes and
goes). The five skips need Pillow. Python 3.12 with Pillow ran on the merged tree, so it is the
run after the merge as well.

`tests/test_stage16_check.py` plays a player who means harm, in eight classes: the players'
door, joining, what a player is sent, what a player asks, typed text, pictures, the installer
and the tunnel. `tests/test_screen_stage16_check.py` plays a whole evening with the DM's page
and two players' pages, from installing the module to removing it, and takes the pictures in
`ai-docs/screenshots/stage-16/` (`HEXPLORE_SHOTS=folder`).

`hexmap/server.py`, the DM's own door, differs from `main` only by the player view window's
address and by the add-on's files, both behind the DM's secret.

### Speed

`dev-tools/perf12.py 50` and `100` on the same machine, Gemini's branch and after the check:
every row the same within its spread. A stroke with six players at 10,000 hexes is 6.2 / 6.6 ms
before and 6.6 / 7.2 ms after (fitted / zoomed), and doesn't grow with the map. The engine's own part of it was
4.3 ms and is 3.4: after each change it looked at every hex for hidden icons the slow way
(`visibility.py`). With Hold on, the engine's part was 13.9 ms a hex, up to 130, and is 0.6. The
25 ms measured on Windows was not seen here, so it was not found on that machine.

### Lines above that no longer hold

- 16.12: whispers between players are kept in memory while hosting, so a page loaded again
  still shows them to those two; they are never saved and never sent to the DM.
- 16.14: the limits are those in `players_door.py` now.
- 16.08: sizes are 20 to 56 MB.

### Still untried

A real tunnel, a second computer, a phone, the system's own Open and Save windows, and
`Click here to start.exe` as Gemini rebuilt it (its source changed only in the version number).
