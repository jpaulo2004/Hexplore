# Stage 15 progress

The developer's memory for Stage 15 (brief: `docs/planning/stage-15-prompt.md`). Kept up to
date in every step's commit.

## Done
- **15.01 Set up: Pillow, and the tests that fail only on Windows**: `Ran 1012 tests in 787.316s` -> `OK (skipped=1)` (`Step1202RealKeysTest` skipped without XTest/Xvfb).
  - Baseline before edits (`c1ed370`): `Ran 1012 tests in 1373.120s`, `FAILED (failures=5, skipped=1)`: `test_keys_mouse_and_wheel_reach_the_page`, `test_save_with_ctrl_s_says_so`, `Step1212OrthodoxTest.test_every_stage_12_key`, `Step1212SouthpawTest.test_every_stage_12_key`, and `Step1401GeminiSetupTest.test_agents_md_and_the_setup_notes`.
  - Keys/wheel (`Step1203BenchTest`), `test_save_with_ctrl_s_says_so`, `Step1212OrthodoxTest`, `Step1212SouthpawTest`: all 4 failed in headless Edge on `Ctrl+Shift+S` (Edge's browser-tab Web Capture accelerator); verified the real `--app` window (`app_window.py`) passes real Windows `Ctrl+Shift+S`, so fixed `tests/chrome.py` (`Browser` headless `--app=data:text/html,` with `BackForwardCache` off).
  - Tab kept from the browser (`Step1202KeysTest`): passed on Windows as-is.
  - Two clicks making a portal (`test_screen_stage13.Step1306PortalToolTest.test_two_clicks_make_a_portal`): failed intermittently when `start` arrived before `portal.click`'s reply flashed the status bar; added `p.settle()` after `p.wait("!!(hexplore.portalTool.data.start)")`.
  - Launcher's icon (`test_stage12.Step1217LauncherTest`): passed on Windows as-is.
  - Setup doc test (`test_stage14.Step1401GeminiSetupTest.test_agents_md_and_the_setup_notes`): commit `c1ed370` updated `AGENTS.md` for Stage 15 and moved Stage 14b's file list pointer to `docs/planning/stage-14-gemini.md`; updated the test to check `AGENTS.md` points there and `stage-14-gemini.md` lists all paths.
- **15.02 The window piece, and the Help menu**: `Ran 1020 tests in 1102.911s` -> `OK (skipped=1)` (8 new tests in `test_stage15.py` and `test_screen_stage15.py`). Built `ToolWindow` and `WindowManager` in `hexmap/screen/windows.js` over `Floater` (`inApp` fixed over app window), `hexmap/door_help.py`, `controls_text` / `light_keys` in `hexmap/shortcuts.py`, key-table broadcast in `hexmap/door.py`, and `hexmap/screen/help.js` with the `Help` menu. Checked dark and light theme screenshots at 1,280 x 720.
- **15.03 Edit > Shortcuts...**: `Ran 1023 tests in 807.478s` -> `OK (skipped=1)` (3 new tests in `test_stage15.py` and `test_screen_stage15.py`). Built `hexmap/door_shortcuts.py`, `hexmap/screen/shortcuts.js` (`Shortcuts` window, `captureKey`, `askConflict`), `Tab` capture exception in `hexmap/screen/guard.js`, and `Edit > Shortcuts...` (`edit.shortcuts`) in `hexmap/screen/main.js`. `as_today` passed with zero `differs`; checked dark and light theme screenshots at 1,280 x 720.
- **15.04 View > Elevation Shading...**: `Ran 1026 tests in 807.774s` -> `OK (skipped=1)` (3 new tests in `test_stage15.py` and `test_screen_stage15.py`). Built `hexmap/door_shading.py` (`PREVIEW`, `picker_data`, `preview_data`, `shading.state`, `shading.set`), `SHADING_SETTINGS` checks in `hexmap/door.py`, `hexmap/screen/shading.js` (`LightPicker` + `openShading` with single-in-flight coalesced updates), and `View > Elevation Shading...` in `hexmap/screen/main.js` / `screen.css`. `as_today` passed (1 `differs` for the preview tooltip row in flex layout); checked dark, expanded Unique, and light theme screenshots at 1,280 x 720.
- **15.05 View > Theme > Edit Themes...**: `Ran 1029 tests in 1111.412s` -> `OK (skipped=1)` (3 new tests in `test_stage15.py` and `test_screen_stage15.py`). Updated `Theme.colors()` in `hexmap/themes.py` so `light_rules=None` selects light worked-out rules whenever `luminance(background) > luminance(text)`. Built `hexmap/door_themes.py`, `sent_theme` / `sent_themes` broadcasts in `hexmap/door.py`, `hexmap/screen/themes.js` (`Themes` window under Dark/Light sections + `ThemeEditor` dialog with coalesced `themes.preview`, live miniature canvas sketch, Advanced fold, Worked out checkboxes, readability warning), and `View > Theme > Edit Themes...` in `hexmap/screen/main.js`. Updated `Step1213ThemesScreenTest` (`test_screen_stage12.py`). Checked dark, light, and Theme Editor (Advanced expanded) screenshots at 1,280 x 720.

## Next
- 15.06 Edit > Placeholder Names...

## For the hand-off
- `tests/chrome.py` runs headless browsers with `--app=data:text/html,` and `BackForwardCache` disabled so Microsoft Edge behaves like the real `--app` window for `Ctrl+Shift+S` and closes its WebSocket on `Page.close()`.
- `tests/test_screen_stage13.py` (`test_two_clicks_make_a_portal`) calls `p.settle()` after `start` appears so the status-bar flash from the `portal.click` reply has arrived.
- `tests/test_stage14.py` (`test_agents_md_and_the_setup_notes`) checks `docs/planning/stage-14-gemini.md` for the Stage 14b file paths and checks `AGENTS.md` references that doc.
- Help > Controls omits the old screen's `"type here"` tooltip on the read-only text box; every line of `help_text` stays true for the new screen. Help > Install Pillow... ends at `"Pillow <version> is installed."` instead of `"PNG export is ready."`.
- Non-blocking Stage 15 windows (`ToolWindow` in `windows.js`) live in the app window (`position: fixed` over `Floater`) rather than inside the map host, so they keep full size at 1,280 x 720 even with both side panels open and keep their dragged place while the app is open.

## Notes
- `.venv` has Python 3.13.17 with `pillow`, `pefile`, `ziglang`; `.venv/` and `.test-out/` are listed in `.git/info/exclude`.
- Microsoft Edge (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`) is picked first by `app_window.find_browser()`. Full suite takes ~13 minutes on this PC.
- `WindowManager` (`hexplore.windows`) handles `ToolWindow` registration, mode closing (`allowModes`), `Esc` on the topmost window, and `onMap` / `onSettings` / `onTheme` / `onKeys` refreshes. `windows.js` exports `el(tag, cls, text)`.
- `Theme.__init__` in `hexmap/themes.py` defaults `light_rules=None` so user-created and duplicated light themes compute their worked-out colors using light rules (`work_out(..., True)`), including reload from `themes.json`. `View > Theme` ends with `Edit Themes...` (`Step1213ThemesScreenTest` updated).
- `guard.js` intercepts `Tab` when focus is inside `.hx-key-capture` so `KeyCapture` captures `Tab` without moving dialog focus. `test_screen_stage12.py` (`Step1210FrameTest`) was updated for `Help`, `Shortcuts...`, and `Elevation Shading...` in the menus.
