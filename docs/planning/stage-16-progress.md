# Stage 16 progress

The developer's memory for Stage 16 (brief: `docs/planning/stage-16-prompt.md`). Kept up to
date in every step's commit.

## Done
- 16.01 Players in the engine: the player's sight and the players' view settings (Ran 1070 tests in 1251.476s, OK (skipped=1); 7 new tests in `tests/test_stage16.py`)
- 16.02 The player view window (Ran 1074 tests in 1317.270s, OK (skipped=1); 3 engine tests in `tests/test_stage16.py`, 1 screen test in `tests/test_screen_stage16.py`, dark & light screenshots inspected)
- 16.03 Players' View settings, and hiding items (Ran 1077 tests, skipped=1; 3 transient headless-browser timing tests `Step1202KeysTest`, `Step1303MoveTest`, `Step1514PictureIconsScreenTest` re-run and passed; 2 engine tests in `tests/test_stage16.py`, 1 screen test in `tests/test_screen_stage16.py`, dark & light screenshots inspected)
- 16.04 Tokens, the Token Tool, and the player layer (Ran 1080 tests in 1526.878s, OK (skipped=1); 3 engine tests in `tests/test_stage16.py`, 1 screen test in `tests/test_screen_stage16.py`, dark & light screenshots inspected)
- 16.05 Hold (Full suite: 1081/1082 passed, skipped=1, then `Step1210FrameTest` updated for Hold/Release buttons and passed 10/10; `Step1605HoldTest`, `Step1605HoldScreenTest`, dark & light screenshots inspected; also closed a tag-tree broadcast leak to player screens in `hexmap/door_tags.py` `send_late`)
- 16.06 The online module and Help > Install Online Play... (Full suite: 1085/1088 passed, skipped=1, then fixed `Step1002NamesTest` old-word wording in `hexmap/addons.py`, `/addon/` traversal check URL, and `Step1602PlayerViewWindowTest` close deadline — all 11 targeted tests passed in 13.115s; `online/hexplore_online/`, `dev-tools/build_online.py`, `dist/hexplore-online.zip`, dark & light install dialog screenshots inspected)

## Next
- 16.07 The players' door, and hosting in the same house

## For the hand-off
- Choice (16.01): Portals whose far end lies on an unopened Level or Scale are hidden from players (not sent in looks or hover) so unopened Level names and hexes cannot leak.
- Choice (16.01): Changing players' view settings (`EDIT_PLAYER_VIEW`) is Paint-only (matching `Edit > Placeholder Names...` and `Edit > Auto-tag Rules...`); hiding individual icons, routes or portals still works in Annotate as well.
- Choice (16.01): Players' hover `Terrain` shows the hex's swatch name (or photo mode / tag name / color when unswatched), while standard fields (`Elevation`, `Obstructed View?`) show under `Fields`.
- Choice (16.01): Players' `names` list stores unique non-empty player names (`player_view.players`), omitted from `map.json` when `player_view` matches map defaults.
- Choice (16.02): Unlocked Player View Window follows the DM's active sheet, center, and zoom (`center` sent in `report`, `REPORT_MS=120`) and snaps to the second monitor via Windows `EnumDisplayMonitors` when available, with a dedicated `Player` Chromium profile.
- Choice (16.02): Player View Window displays the standalone `PlayerHover` card with the 5 player hover sections (`Terrain`, `Routes`, `Portals`, `Tags`, `Fields`) plus Name and Notes, auto-refreshing when `player_view.hover` changes, and closes or shows a stopped notice when the DM closes Hexplore.
- Choice (16.03): Hidden icons, routes, and portals render on the DM's map at `GHOST_ALPHA = 0.35` (routes via offscreen `ghostScratch` so border and fill fade as one without double-darkening, and split in `route_topology` when `split_hidden=True`), with `"Hidden from players"` in the Hex details Icons and Portals right-click menus (plus `.hx-ghost-row` `(hidden)` badge) and the Route Tool right-click menu.
- Choice (16.03): In `Edit > Players' View...`, the last open Level and last open Scale checkboxes are disabled so players always retain at least one Level and one Scale, and `Remove...` asks confirmation before removing a player name.
- Choice (16.04): `PlayerLayer` stores `tokens`, `chat`, `explored`, `characters`, and `extra` under `player_layer` in `map.json`, omitted when empty, with unknown inner keys preserved round-trip; `TokenTool` (`R`, Southpaw `U`) works in both Paint and Annotate (`EDIT_TOKENS` allowed in `ANNOTATE`).
- Choice (16.04): Tokens draw above `findDim` on a minimum `12px` radius with fan offsets when multiple tokens share a hex and appear in hover `Name` for DM and players; `Export Image...` adds `Tokens` unchecked by default, and `.hx-toolbutton` drops fixed `min-width: 64px` below `1440px` so the extra tool button never clips tool option rows at `1100-1366px`.
- Choice (16.05): During Hold, `Engine.released_doc` holds an isolated `Document.clone()` snapshot served by `Engine.doc_for(screen)` for all player reads (looks, icons, routes, portals, image layers, names, `player_view`, `allowed_pictures`, `hover`, `follow`), while live `player_layer` token edits sync immediately into `released_doc.player_layer`. `held_changes` compares `_hold_sig(doc)` (excluding `player_layer`) against the held baseline so undoing held edits clears `Release` cleanly and undone edits never reach players. Turning Hold off with held changes releases them automatically; `door_tags.send_late` skips non-DM screens.
- Choice (16.06): `online/hexplore_online/` is packaged deterministically into `dist/hexplore-online.zip` (`FIXED_DATE=(2026,1,1,0,0,0)`, sorted POSIX paths relative to `online/hexplore_online/`) by `dev-tools/build_online.py`. `hexmap/addons.py` never imports `hexplore_online` statically; at `Engine._setup()` it loads `addons/hexplore_online` if present and hands it `AddonAPI` (`add_op`, `add_menu`, `add_static_dir`, `add_dm_script`, `on`). `server.py` serves `/s/<secret>/addon/<pkg>/...` strictly inside registered static dirs; `Help > Install Online Play...` / `Remove Online Play...` show mutually exclusively and verify SHA-256 + traversal + symlink guards before atomic replacement. Note: `addons.ONLINE_SHA256`/`ONLINE_SIZE` will be updated in 16.15 after the final `dist/hexplore-online.zip` build.

## Notes
- `hexmap/visibility.py`: `Person`, `DM`, `PLAYER`, `THE_DM`, `THE_PLAYERS`, `Sight`, `VisibleDoc`, `visible_doc`, `allowed_pictures`.
- `Engine._leave(screen)` restores `doc.permits = None` and `doc.actor = THE_DM.id` after every request.
- `Door` WebSocket `hello` accepts `"role": "player"` on new `Screen` creation to open a `THE_PLAYERS` screen (`"player_view": True` marks local player view window; `hoverRefresh` triggers `PlayerHover.refresh()`).
- `tests/test_stage16.py` has `Step1601PlayerSightTest`, `Step1602PlayerViewWindowTest`, `_player_screen(case)`; `tests/test_screen_stage16.py` has `Step1602PlayerViewScreenTest`.
- Note: `Step1514PicturePersonTest` can fail with `5 != 2` if dirty `user_data` from prior runs lingers; always `git checkout -- user_data` before full suite runs.
- Reminder for 16.03: `test_screen_stage12.py` checks exact `View` (and possibly `Edit`) menu lists in `Step1210FrameTest`; keep it updated when adding menu items.
