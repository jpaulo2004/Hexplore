# Stage 16 progress

The developer's memory for Stage 16 (brief: `docs/planning/stage-16-prompt.md`). Kept up to
date in every step's commit.

## Done
- 16.01 Players in the engine: the player's sight and the players' view settings (Ran 1070 tests in 1251.476s, OK (skipped=1); 7 new tests in `tests/test_stage16.py`)

## Next
- 16.02 The player view window

## For the hand-off
- Choice (16.01): Portals whose far end lies on an unopened Level or Scale are hidden from players (not sent in looks or hover) so unopened Level names and hexes cannot leak.
- Choice (16.01): Changing players' view settings (`EDIT_PLAYER_VIEW`) is Paint-only (matching `Edit > Placeholder Names...` and `Edit > Auto-tag Rules...`); hiding individual icons, routes or portals still works in Annotate as well.
- Choice (16.01): Players' hover `Terrain` shows the hex's swatch name (or photo mode / tag name / color when unswatched), while standard fields (`Elevation`, `Obstructed View?`) show under `Fields`.
- Choice (16.01): Players' `names` list stores unique non-empty player names (`player_view.players`), omitted from `map.json` when `player_view` matches map defaults.

## Notes
- `hexmap/visibility.py`: `Person`, `DM`, `PLAYER`, `THE_DM`, `THE_PLAYERS`, `Sight`, `VisibleDoc`, `visible_doc`, `allowed_pictures`.
- `Engine._leave(screen)` restores `doc.permits = None` and `doc.actor = THE_DM.id` after every request.
- `Door` WebSocket `hello` accepts `"role": "player"` on new `Screen` creation to open a `THE_PLAYERS` screen.
- `tests/test_stage16.py` has `Step1601PlayerSightTest` and `_player_screen(case)` helper.
