# Stage 15 reply

## 1. Branch and last commit

- **Branch:** `gemini-stage-15` (on `https://github.com/jpaulo2004/hexplore`)
- **Stage 15 build commit:** `66acba3` (`Hexplore Stage 15`), followed by `Stage 15: the reply` containing this file.

## 2. Test summary as printed

```
Ran 1058 tests in 1014.433s

OK (skipped=1)
```

- **Failures:** none (`0`).
- **Skipped (`1`):** `test_browser_keys_in_an_app_window` (`test_screen_stage12.Step1202RealKeysTest`), skipped because this Windows host has no X11 display / Xvfb / `xdotool`.
- Legacy tests (`tests/legacy_test_*.py`) stay excluded from `unittest discover tests`, as set up in 14.00.

## 3. Each step

- **15.01 (`9ae024f`)** Set up: Pillow, and the tests that fail only on Windows: done.
- **15.02 (`a2b8b75`)** The window piece, and the Help menu: done.
- **15.03 (`4138ec3`)** `Edit > Shortcuts...`: done.
- **15.04 (`e166b02`)** `View > Elevation Shading...`: done.
- **15.05 (`17bf692`)** `View > Theme > Edit Themes...`: done.
- **15.06 (`1f8122f`)** `Edit > Placeholder Names...`: done.
- **15.07 (`30558fd`)** `Edit > Auto-tag Rules...`: the builder: done.
- **15.08 (`4d4a3ac`)** Auto-tag Rules: the library, Advanced mode, the commit question: done.
- **15.09 (`64ea83f`)** The icon editor, on a hex and for a tag: done.
- **15.10 (`d28ab8c`)** `Edit > Palettes...` and the swatch editor: done.
- **15.11 (`774c719`)** The Swatch Tool's `+`, `Edit palettes...` and `Custom...`: done.
- **15.12 (`4c14b2e`)** `Edit > Icon Palettes...`, and the Icon Tool's `+` and right-click: done.
- **15.13 (`700d64b`)** `Edit > Route Palettes...`, the style window, and the Route Tool's `+` and right-click: done.
- **15.14 (`0b09cb1`)** Your own pictures as icons: done.
- **15.15 (`fe773bb`)** `File > Export Image...`: done.
- **15.16 (`66acba3`)** Speed, the launcher, the README, the hand-off: done.

## 4. Choices the owner would notice

- Stage 15 non-blocking windows (`Help`, `Shortcuts`, `Elevation Shading`, `Themes`, `Placeholder Names`, `Auto-tag Rules`, `Icon Editor`, `Palettes`, `Icon Palettes`, `Route Palettes`) float inside the app window over `Floater` rather than opening OS sub-windows outside the viewport (`ai-docs/screenshots/stage-15/01` to `11`).
- Theme changes apply live to every open Stage 15 window without reopening, and user light themes use light worked-out color rules by background-vs-text luminance.
- `Help > Controls` omits the old read-only Text box's `"type here"` tooltip, and `Help > Install Pillow...` ends at `"Pillow <version> is installed."` rather than `"PNG export is ready."`.
- Flex dialogs (`Icon Editor`, `Swatch Editor`, `Palettes`, `Icon Palettes`, `Route Palettes`) place controls beside the preview/table to fit `1,280 x 720`; the Swatch Editor canvas was sized to 330 px so its 5-row `TagPicker` and OK/Cancel fit without scrolling.
- `Custom...` and color pickers open the browser's `<input type="color">` chooser instead of tkinter's dialog.
- `File > Export Image...` (`Ctrl+E`) renders offscreen in `1024 x 1024` browser canvas chunks with Air/Void `"destination-out"` transparency holes (`12`, `14`) and posts bytes via a single-use `/export?token=...` upload rather than rendering on Python with Pillow.
- `Click here to start.exe` and saved maps (`storage.APP_NAME`) name Stage 15 (`"Hexplore (stage 15)"`).

## 5. Changes outside the new windows, and why

- **`tests/chrome.py`:** Run headless Edge/Chrome with `--app=data:text/html,` and `BackForwardCache` disabled (and `40s` goto wait) so `Ctrl+Shift+S` is not intercepted as browser Web Capture and pages tear down cleanly on Windows.
- **`hexmap/themes.py`:** Default `light_rules=None` in `Theme.__init__` so user/duplicated light themes pick light worked-out rules automatically on load and edit.
- **`hexmap/icons.py`, `photos.py`, `looks.py`, `palettes.py`, `icon_palettes.py`, `model.py`, `screen/icons.js`, `screen/pictures.js`:** Support `IMAGE` (`"k": "i"`) picture icons saved compatibly as empty text icons with `"picture"`, `RGBA` scaling, per-transform stamp/shadow caches, and full `.hexmap`/user-palette asset portability.
- **`hexmap/shortcuts.py`, `screen/guard.js`:** Provide `controls_text` / `light_keys` formatting for `Help > Controls` and allow `KeyCapture` to capture `Tab`.
- **`hexmap/screen/map.js`:** Add `transparentHoles` (`"destination-out"`) for Air/Void cutouts in offscreen PNG exports without affecting normal map rendering.
- **`hexmap/door.py`, `door_modes.py`, `door_tools.py`, `door_tags.py`, `native.py`, `server.py`:** Register Stage 15 ops, mode gates, live broadcasts, native Open/Save/Photo/Export path pickers, and the `POST /export` upload endpoint.
- **`hexmap/screen/swatches.js`, `icontool.js`, `routetool.js`, `details.js`, `tags.js`, `modes.js`, `main.js`, `screen.css`:** Wire toolbar strip `+`/`Custom...`/right-click actions, generalized flat-top `unitHex`, mode leave checks for uncommitted Auto-tag Rules, and Stage 15 styling.
- **`hexmap/storage.py`, `launcher/*`, `Click here to start.exe`, `README.md`, `dev-tools/perf12.py`, `hexmap/screen/perf.js`, `tests/test_stage12.py`, `test_stage13.py`, `test_stage14.py`, `test_screen_stage12.py`, `test_screen_stage13.py`, `test_screen_stage14.py`:** Bump Stage 15 metadata, add the 3 Stage 15 `perf12` rows, update Stage 12-14 tests that previously asserted pre-Stage-15 states (`COMMANDS_BUILT_LATER`, `Step1210FrameTest`, `Step1409ModesTest`, `Step1412LauncherTest`), and document the finished new screen in `README.md`.

## 6. What I could not do, test or finish

- **Linux / macOS / Pillow-absent runs:** All tests and benchmarks ran on Windows 11 with Python 3.13.17 (`.venv`, with Pillow installed) and Microsoft Edge; `test_browser_keys_in_an_app_window` (`Step1202RealKeysTest`) skipped because X11/Xvfb is Linux-only, and a separate Pillow-absent full suite run was not executed after 15.16.
- **Interactive OS pickers:** Native OS Save/Open/Photo dialogs in `hexmap/native.py` and browser `<input type="color">` popups were mocked or driven programmatically in tests rather than clicked by hand.
