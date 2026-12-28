1. **Where it is:**
   - Branch: `remove-old-screen` (never pushed to `main` or deleted).
   - Last code/docs commit on `remove-old-screen`: `d90f100e2a9920f4895a38bd03ed2e3a655ac542` (followed by the commit that adds this reply).
   - Tag: `old-screen` at `8a93f1673ce99ba58db6063ada112c4f32a58cc0` (the last commit on `origin/main` with the old screen), pushed to `origin`.

2. **Tests:** (`python -u -m unittest discover -v tests`, Windows 11, Python 3.13.17, headless Microsoft Edge):
   - Before, at `8a93f16`:
     - `.venv` (Python 3.13.17 with Pillow 13.0.0): `Ran 1081 tests in 1152.923s`, `FAILED (failures=1, skipped=1)`.
       - Failure: `test_screen_stage15.Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` (`AssertionError: 5 != 2`).
       - Skip (1): `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window`.
     - `nopillow-venv` (Python 3.13.17 without Pillow, `pefile` 2024.8.26 installed): `Ran 1081 tests in 1155.837s`, `FAILED (errors=1, skipped=20)`.
       - Error: `test_screen_stage15.Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` (`KeyError` inside `importlib.invalidate_caches()` in `hexmap/deps.py:21` while both baseline suites ran concurrently).
       - Skips (20): `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window`; `test_images_stage14.ImageRequestsTest.test_import_with_pillow_adds_image_fitted_one_undo_step`; `test_palettes_photos.PhotoRenderTest` (`test_crop_is_hex_shaped`, `test_import_photo`, `test_neighboring_photo_hexes_meet_with_an_even_gap`, `test_screen_masks_follow_the_hex_outline`, `test_tiled_pieces_line_up_on_screen`, `test_tiles_join_up_across_regions`); `test_screen_images.FlatImageHandlesTest.test_import_image_command`; `test_screen_images.ImageHandlesTest.test_import_image_command`; `test_stage11.Step1105OtherLevelsSwitchesTest.test_export_draws_them_faded`; `test_stage11.Step1114PatternIconsTest.test_export_draws_them`; `test_stage13.Step1302OldScreenTest.test_the_picture`; `test_stage7` (`AirVoidTest.test_png_export_leaves_them_see_through`, `ColorIconsTest.test_export_draws_them`, `ElevationTest.test_export_shades_as_shown`, `ExportOptionsTest.test_formats_levels_and_area`, `ExportOptionsTest.test_icons_and_markers`); `test_stage8.ImageLayersTest.test_import_sizes_and_formats`; `test_stage9.Step913PathDrawingTest.test_exports_draw_paths`.
   - After, at `c80a360`:
     - `.venv` (Python 3.13.17 with Pillow 13.0.0): `Ran 1063 tests in 982.477s`, `OK (skipped=1)`.
       - Skip (1): `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window`.
     - `nopillow-venv` (Python 3.13.17 without Pillow, `pefile` 2024.8.26 installed): `Ran 1063 tests in 1011.826s`, `FAILED (failures=1, skipped=6)`.
       - Failure: `test_screen_stage15.Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` (`AssertionError: 5 != 2`, same pre-existing intermittent failure also seen before removal in the Pillow baseline run).
       - Skips (6): `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window`; `test_images_stage14.ImageRequestsTest.test_import_with_pillow_adds_image_fitted_one_undo_step`; `test_palettes_photos.PhotoRenderTest.test_import_photo`; `test_screen_images.FlatImageHandlesTest.test_import_image_command`; `test_screen_images.ImageHandlesTest.test_import_image_command`; `test_stage8.ImageLayersTest.test_import_sizes_and_formats`.
   - Test count difference: `1081 - 1063 = 18` tests removed.
   - Tests removed (18, each with why):
     - `test_stage7.ColorIconsTest.test_export_draws_them`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage7.AirVoidTest.test_png_export_leaves_them_see_through`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage7.ElevationTest.test_export_shades_as_shown`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage7.ExportOptionsTest.test_formats_levels_and_area`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage7.ExportOptionsTest.test_icons_and_markers`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage9.Step913PathDrawingTest.test_exports_draw_paths`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage11.Step1105OtherLevelsSwitchesTest.test_export_draws_them_faded`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage11.Step1114PatternIconsTest.test_export_draws_them`: tested deleted `hexmap/export.py` (`export_png`).
     - `test_stage12.Step1206ShadingLooksTest.test_the_old_screen_draws_the_new_ends`: inspected deleted `hexmap/export.py` for `shadows.band_shapes(`.
     - `test_stage13.Step1302OldScreenTest.test_the_picture`: tested deleted `hexmap/pattern_render.py` (`picture`) for the old screen's pattern drawing.
     - `test_palettes_photos.PhotoRenderTest` (5 methods: `test_crop_is_hex_shaped`, `test_screen_masks_follow_the_hex_outline`, `test_neighboring_photo_hexes_meet_with_an_even_gap`, `test_tiled_pieces_line_up_on_screen`, `test_tiles_join_up_across_regions`): tested deleted `hexmap/photo_render.py` (Tk/Pillow photo rendering; `test_import_photo` in that class was kept).
     - `test_stage14.Step1400FreezeTest.test_legacy_reaches_the_old_screen`: asserted `main.py` had `--legacy` and `hexmap/legacy_ui/app.py` existed.
     - `test_stage14.Step1400FreezeTest.test_the_old_screen_names_itself_legacy`: read deleted `hexmap/legacy_ui/app.py`.
     - `test_stage14.Step1400FreezeTest.test_the_old_screens_tests_leave_the_run`: asserted deleted `tests/legacy_test_gui_*.py` existed.
     - (Updated in place without removing the test: `test_stage13.Step1300ShadowEndsTest.test_every_caller_passes_bands_straight_to_band_shapes` now checks `("looks.py",)` instead of `("export.py", "looks.py")`; `test_stage14.Step1400FreezeTest.test_nothing_else_imports_the_old_screen` now checks `hexmap/legacy_ui` does not exist and no `.py` file imports `legacy_ui`; `test_stage14.Step1400FreezeTest.test_shared_marks_keep_their_place` now checks `("export_area.py", "rule_text.py")`; `test_stage14.Step1402LevelsBarTest.test_its_settings_are_the_shared_ones` dropped its read of deleted `hexmap/legacy_ui/level_control.py` while keeping its `door` setting checks.)

3. **What went and what stayed:**
   - Removed: **87 files** across four folders (`hexmap/legacy_ui/`: 54; `tests/legacy_test_*.py`: 19; `dev-tools/legacy_*.py`: 9; `hexmap/`: 5, namely `export.py`, `image_render.py`, `pattern_draw.py`, `pattern_render.py`, `photo_render.py`), plus `old_erase_row` in `dev-tools/shot13.py` and the `--legacy` launch code in `main.py`.
   - Kept that the prompt did not explicitly name:
     - `dev-tools/shot15.py` unchanged (it already uses `tests/legacy-inventory/` PNGs via `shot14.old` rather than importing `legacy_ui`).
     - `dev-tools/build_ui_icons.py` and `assets/ui-icons/png/` (still checked by `tests/test_stage9.py` `Step917IconSetTest`, and `app-icon-*.png` are served by `hexmap/server.py` and used to build `launcher/hexmap.ico`).
     - `hexmap/photos.py` (`photo_box`, `photo_reach`) and `hexmap/patterns.py` (`placed`, `hex_points`, `line_width`, `clipped`), still imported/tested by `test_stage11.py` and `test_stage13.py`.
     - `hexmap/settings.py` shared `DEFAULTS` keys (for `user_data/settings.json` compatibility) and the `legacy_ui/...` origin comments in `hexmap/` and `dev-tools/` (explained in `CLAUDE.md` and `AGENTS.md`).
     - `launcher/` and `Click here to start.exe` (unchanged, not rebuilt).
     - `main.py`'s `--new-screen` flag and `import tkinter` startup check.

4. **Choices I might notice:**
   - `--legacy` in `main.py`: strips `--legacy` alongside `--new-screen`, prints `"Note: --legacy was removed after Stage 15; opening Hexplore."` to stderr, and opens the app with any `.hexmap` argument passed, so an old shortcut still opens Hexplore instead of failing silently under `pythonw`.
   - Also deleted `hexmap/image_render.py`, `hexmap/pattern_draw.py`, `hexmap/pattern_render.py`, and `hexmap/photo_render.py` along with `hexmap/export.py`, because `git grep` showed nothing left in the engine or new screen used them.
   - Kept `test_palettes_photos.PhotoRenderTest.test_import_photo` while removing the 5 `photo_render` tests in that class.
   - In `dev-tools/shot13.py`, dropped `old_erase_row` and kept only `new_erase_row` in `erase_rows` (since `tests/legacy-inventory/` has `annotate-toolbar-erase.png`, not Paint's 1280/1600 Erase row).
   - `uv` was not installed on this PC, so the no-Pillow run used a new venv outside the repo built from Python 3.13.17 (with `pefile` installed), not Python 3.9 via `uv`.

5. **The standing rules' lines** (`ai-docs/planning/standing-rules.md`, untouched) that name the old screen, with suggested wording:
   - Line 27: change `words copied "as today" from the old screen stay exactly as they are` to `words copied "as today" from the Stage 15 screen (or \`tests/legacy-inventory/\`) stay as they are`.
   - Line 55: keep `or one without tkinter`, optionally noting `(for the system's Open, Save, and closing dialogs)`.
   - Line 82: replace the last sentence with `**From Stage 14 \`Click here to start.exe\` opens the screen**, and the second launcher is gone; after Stage 15 the old tkinter screen was removed (its code is at tag \`old-screen\`).`
   - Line 137: change `tkinter for the old screen until it was frozen (Stage 14, section 5) and for the system's Open and Save windows.` to `tkinter for the system's Open, Save, and closing windows (the old tkinter screen was removed after Stage 15; its code is at tag \`old-screen\`).`
   - Line 138: change `the old screen's GUI tests ran under Xvfb on Linux until Stage 13 (frozen from Stage 14).` to `the old screen's GUI tests ran under Xvfb on Linux until Stage 13 and were removed after Stage 15.`
   - Line 139: change `From Stage 12 the new screen is measured in Chrome (beside the old screen's numbers in Stages 12 and 13).` to `From Stage 12 the screen is measured in Chrome (or Edge on Windows); Stages 12 and 13 also compared against the old screen.`
   - Line 156: change `Hexplore is an **engine** (the plain-Python model: \`hexmap/\` outside the old screen's folder, with its tests)` to `Hexplore is an **engine** (the plain-Python model in \`hexmap/\`, with its tests)`.
   - Lines 164-170: update to past tense: note that Stages 12 and 13 kept the old tkinter screen as the default, Stage 14 froze it under `LEGACY` names, and after Stage 15 it was removed (code at tag `old-screen`). Keep `tests/legacy-inventory/` as history and for existing `as_today` word tests, state that `"as today"` now means the new screen on `main`, and keep line 170's note that maps stay version 2 so Stage 13's old screen still opens them.

6. **Speed** (`dev-tools/perf12.py 50` in headless Microsoft Edge at `1366 x 768` vs `ai-docs/planning/stage-15-check-reply.md` section 5 in Chrome on this PC; `ai-docs/handoffs/stage-15-handoff.md` also lists Gemini's Edge run `start 1862.0 ms`, `open 599.8 ms`):
   - `2500 start`: `1360.8 ms` (vs `2,906 ms` in `stage-15-check-reply.md`, `1862.0 ms` in `ai-docs/handoffs/stage-15-handoff.md`; start-up is faster)
   - `2500 open`: `505.4 ms` (vs `598 ms`)
   - `2500 pan` (fitted / zoomed): `0.5/3.3` / `0.7/1.7 ms` (vs `0.8` / `0.9`)
   - `2500 zoom` (fitted / zoomed): `26.0/33.4` / `15.3/21.8 ms` (vs `32.7` / `24.5`)
   - `2500 hover` (fitted / zoomed): `5.0/21.1` / `5.8/8.3 ms` (vs `8.9` / `6.1`)
   - `2500 paint` (fitted / zoomed): `5.2/10.6` / `6.7/12.4 ms` (vs `6.2` / `11.4`)
   - `2500 stroke` (fitted / zoomed): `7.5/9.3` / `8.4/13.9 ms` (vs `8.5` / `9.8`)
   - `2500 palette`: `10.5 ms` (vs `20.0`)
   - `2500 strip` (kept / first): `3.4/4.0` / `6.8/7.7 ms`
   - `2500 stamp` / `stampstroke` (fitted / zoomed): `7.3` / `7.7 ms` and `7.7` / `7.6 ms` (vs `8.3` / `10.5` and `8.0` / `10.0`)
   - `2500 iconpalette`: `9.6 ms` (vs `19.3`)
   - `2500 routehover` / `routepoint` (fitted / zoomed): `8.8` / `5.9 ms` and `2.9` / `2.0 ms` (vs `10.7` / `7.5` and `3.8` / `3.2`)
   - `2500 card`: `3.5/29.9 ms` (vs `4.3`)
   - `2500 landmarkpan`: `0.8/2.4 ms`
   - `2500 levels`: `479.5/741.7 ms`
   - `2500 modes`: `407.2/416.9 ms`
   - `2500 details100`: `50.3/79.1 ms` (vs `50`)
   - `2500 find` (fitted / zoomed / pause): `184.4` / `166.2` / `152.5 ms` (vs `184` / `151`)
   - `2500 imagedrag` (fitted / zoomed / first / drawn): `1.7` / `1.6` / `8.6` / `0.0 ms` (vs `2.3` / `10.6`)
   - `2500 picturepan` (fitted / zoomed): `1.2/2.4` / `1.5/2.4 ms` (vs `1.5` / `1.9`)
   - `2500 editordrag` (step / drawn): `16.6/17.2` / `1.0/2.1 ms` (vs `16.7` / `1.0`)
   - `2500 export` (draw / total): `952.0/1098.6` / `1399.0/1557.3 ms` (vs `1,346` / `1,881`)

7. **Left, or not done:**
   - Nothing stashed in step 1 (working tree was clean).
   - Python 3.9 was not tested (`uv` is not installed on this PC).
   - Untried: Linux (`test_browser_keys_in_an_app_window` skipped for lack of an X display), `perf12.py 100` (prompt asked for N=50), interactive OS file/confirm dialogs in `hexmap/native.py`, and clicking through `main.py --legacy` in a visible window (verified via mocked `newscreen.run` and headless startup).
   - In the post-removal no-Pillow run, `test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` failed (`5 != 2`), the same intermittent Stage 15 failure seen on `origin/main` before removal (it passed in the post-removal Pillow run).

8. **The zip:**
   https://github.com/jpaulo2004/Hexplore/archive/d90f100e2a9920f4895a38bd03ed2e3a655ac542.zip
