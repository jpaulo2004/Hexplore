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

## Next
- 15.02 The window piece, and the Help menu

## For the hand-off
- `tests/chrome.py` runs headless browsers with `--app=data:text/html,` and `BackForwardCache` disabled so Microsoft Edge behaves like the real `--app` window for `Ctrl+Shift+S` and closes its WebSocket on `Page.close()`.
- `tests/test_screen_stage13.py` (`test_two_clicks_make_a_portal`) calls `p.settle()` after `start` appears so the status-bar flash from the `portal.click` reply has arrived.
- `tests/test_stage14.py` (`test_agents_md_and_the_setup_notes`) checks `docs/planning/stage-14-gemini.md` for the Stage 14b file paths and checks `AGENTS.md` references that doc.

## Notes
- `.venv` has Python 3.13.17 with `pillow`, `pefile`, `ziglang`; `.venv/` and `.test-out/` are listed in `.git/info/exclude`.
- Microsoft Edge (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`) is picked first by `app_window.find_browser()`. Full suite takes ~13 minutes on this PC.
