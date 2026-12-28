Claude Code: the check of Stage 15

1. WHERE IT IS
- Branch `gemini-stage-15`, last commit `ef2fe39`. On `main`: yes (a fast-forward).
- `main` is `ef2fe39` (then the commit that adds this reply). The branch can be deleted.
- Two sessions did the check: the first did sections 3 and 4 (14 commits, to `2e57091`), the second sections 2, 5, 6 and 7.

2. TESTS (`python -m unittest discover -v tests`, Windows 11, Chrome 159, headless; Python 3.12.16 with Pillow 13.0.0, 3.9.25 with Pillow 11.3.0)
- Before, at Gemini's last commit `7e59f50`:
  - 3.12 with Pillow: "Ran 1058 tests in 1994.483s", "OK (skipped=1)".
  - 3.12 without Pillow: "FAILED (errors=4, skipped=20)". Errors: `test_stage15.Step1514PictureIconsEngineTest.test_choose_picture_pillow_gate_and_empty_user_data_round_trip`, `test_stage15.Step1514PictureIconsEngineTest.test_icon_shape_dict_compat_and_import`, `test_screen_stage15.Step1514PictureIconsScreenTest.test_image_shape_editor_warning_pixels_and_round_trip`, `test_screen_stage15.Step1515ExportScreenTest.test_words_limit_themes_and_exports_png_jpeg` (they made their pictures with Pillow).
  - 3.9 with Pillow: "Ran 1058 tests in 2032.555s", "OK (skipped=1)".
  - 3.9 without Pillow: "FAILED (failures=1, errors=4, skipped=20)". The same four errors; failure: `test_screen_stage14.Step1404ViewGridRangeTest.test_grid_changes`, once (it passed in every run since).
- At the first session's last fix `2e57091`:
  - 3.12 with Pillow: "Ran 1081 tests in 1318.905s", "OK (skipped=1)".
  - 3.12 without Pillow: "Ran 1081 tests in 1395.930s", "FAILED (failures=2, skipped=20)". Failures: `test_screen_stage15.Step1502WindowsAndModesPersonTest.test_opened_in_annotate`, `test_screen_stage15.Step1514PicturePersonTest.test_chosen_saved_to_a_palette_stamped_and_opened_elsewhere` (the check's own clicks landed before the button was drawn).
  - 3.9 with Pillow: "Ran 1081 tests in 1343.574s", "OK (skipped=1)".
  - 3.9 without Pillow: "Ran 1081 tests in 1390.593s", "OK (skipped=20)".
- After, with `main` merged, at `03097cc`:
  - 3.12 with Pillow: "Ran 1081 tests in 1866.790s", "OK (skipped=1)".
  - 3.12 without Pillow: "Ran 1081 tests in 1915.876s", "OK (skipped=20)".
  - 3.9 with Pillow: "Ran 1081 tests in 1884.908s", "OK (skipped=1)".
  - 3.9 without Pillow: "Ran 1081 tests in 1943.396s", "OK (skipped=20)".
  - No failures or errors (the four ran at once, so each took longer).
- The one skip everywhere: `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window` (real keys need an X display).
- The 19 more without Pillow, each needing it: `test_images_stage14.ImageRequestsTest.test_import_with_pillow_adds_image_fitted_one_undo_step`; `test_palettes_photos.PhotoRenderTest`: `test_crop_is_hex_shaped`, `test_import_photo`, `test_neighboring_photo_hexes_meet_with_an_even_gap`, `test_screen_masks_follow_the_hex_outline`, `test_tiled_pieces_line_up_on_screen`, `test_tiles_join_up_across_regions`; `test_screen_images.FlatImageHandlesTest.test_import_image_command`; `test_screen_images.ImageHandlesTest.test_import_image_command`; `test_stage11.Step1105OtherLevelsSwitchesTest.test_export_draws_them_faded`; `test_stage11.Step1114PatternIconsTest.test_export_draws_them`; `test_stage13.Step1302OldScreenTest.test_the_picture`; `test_stage7`: `AirVoidTest.test_png_export_leaves_them_see_through`, `ColorIconsTest.test_export_draws_them`, `ElevationTest.test_export_shades_as_shown`, `ExportOptionsTest.test_formats_levels_and_area`, `ExportOptionsTest.test_icons_and_markers`; `test_stage8.ImageLayersTest.test_import_sizes_and_formats`; `test_stage9.Step913PathDrawingTest.test_exports_draw_paths`.

3. FIXES
- `door_editor.py`, `iconeditor.js`, `perf.js`, `perf12.py`: the icon editor's drag moves the icon on the screen alone and sends one request at the drop (one undo step); a step went from 166 to 172 ms to one frame.
- `user_data/tag_library.before-stage9.json`: a backup left in `user_data/`, removed.
- `tests/test_stage15.py`, `ai-docs/handoffs/stage-15-handoff.md`: em dashes.
- `screen.css`, `test_screen_stage12.py`: between 1,100 and 1,280 px the strips' arrows and + covered what follows them and the Erase Tool's box was squeezed; every row fits at 1,100 px, and the old test is back at 1,100 px.
- `palettes.js`: on a built-in palette View..., Rename and Delete stay enabled, as today.
- `door_editor.py`, `iconeditor.js`: the icon editor's hexes around fade to the theme's field color, so the Underneath line reads in light themes.
- `iconeditor.js`: without Pillow, Choose... and Photo... threw "state.layers is not iterable"; the editor applies only replies for its own session.
- `tests/helpers.py`, `test_stage15.py`, `test_screen_stage15.py`: four tests made their pictures with Pillow; they use the standard library now.
- `main.js`: Route Palettes... stays enabled in Annotate and says why it doesn't open, and Showcase closes Hex details' window, as today.
- `door_route_palettes.py`, `export.js`, `iconeditor.js`, `main.js`, `palettes.js`, `swatches.js`, `themes.js`: no colors of the screen's own where the engine sends one; Add color... and Custom... start from the Swatch Tool's color; an unused copy of a path removed.
- `palettes.js`, `iconeditor.js`: four names nothing used; a comment naming the Paintbrush.
- `door.py`: the shortcut table and the theme list were made after every request; they are made again only when the keys or the themes change (painting one hex was 28 to 31% slower than Stage 14).
- `screen.css`: the Export window's Quality box was off with PNG picked but drawn as if on; a box that can't be used is greyed out, as today.
- `test_screen_stage15.py`: the check's clicks wait for the button to be drawn and uncovered (without it 7 runs in 12 failed, with it 0).
- `shot15.py`, `ai-docs/screenshots/stage-15/`: 04 and 09 pair the new window with the same old one; all 14 made again and looked at in dark and light.
- `CLAUDE.md`, `AGENTS.md`, `ai-docs/handoffs/stage-15-handoff.md` ("Claude's check"): Stage 15 built, checked and on `main`.

4. TESTS ADDED
- `Step1502WindowsAndModesPersonTest`: each window opened in Paint, then in Annotate, through Annotate and Showcase.
- `Step1503ShortcutsPersonTest`: a changed key works at once; Swap and Move on a taken key.
- `Step1508RulesEveryWayOutTest`: Auto-tag Rules left by Close, Esc, Annotate, New, Open and Quit.
- `Step1509EditorPersonTest`: This hex only, All copies, hexes with these tags, a drag as one undo step, the tag window's OK and Cancel.
- `Step1510PaletteFilePersonTest`: a palette exported, then imported.
- `Step1511ToolbarWidthsTest`: Paint's and Annotate's toolbars from 1,100 to 1,280 px.
- `Step1514PicturePersonTest`: a picture chosen, saved to a palette, stamped and opened elsewhere.
- `Step1515ExportPersonTest`: whole map PNG and JPEG, smallest and largest, visible area, Levels, flat-topped hexes.
- `Step1515ExportScreenTest`: the Quality box greyed out with PNG picked.

5. SPEED (`perf12.py 50` and `100` on this PC, Stage 14 `c1ed370` beside Stage 15, ms, the median of two or three runs taken in turn)
- The docs' Stage 14 numbers were taken on Linux, where this PC's own Stage 14 is slower at some rows (Find at 2,500 hexes 178 here, 68 there), so Stage 14 ran here too.
- Painting one hex fitted, before the fix: 6.7 / 8.8 at 2,500 hexes, 8.6 / 11.0 at 10,000. Fixed (`door.py`); the engine's time per paint, stroke and swatch pick is Stage 14's again.
- Still over 25% in the medians after it: hover fitted 5.4 / 8.9 and 7.7 / 11.0, zoomed 5.2 / 6.1 and 5.5 / 7.8; painting zoomed at 2,500 hexes 8.6 / 11.4, fitted at 10,000 8.0 / 10.1. The engine's work per hover is the same (0.75 to 1.0 against 0.85 to 1.1), and both stages swing between 4.5 and 12 from run to run (Stage 14's hover at 2,500 read 9.9 one time, 5.4 another). No Stage 15 cause found; all are inside the targets (16 and 33).
- Find: 178 / 184 fitted at 2,500, 525 / 553 at 10,000. Dragging an image's corner: 2.2 / 2.3 and 2.1 / 2.3. Start: 2,883 / 2,906 and 4,103 / 4,159. Every other row is within 25%.
- Stage 15's rows: pan with picture icons 1.5 to 1.9; the icon editor's drag 16.7 a step (Gemini's 166 to 172), 1.0 to 1.2 to the number boxes; Export Image 1,346 drawn and 1,881 to the file at 2,500 hexes, 3,955 and 5,945 at 10,000.

6. CHOICES YOU MIGHT NOTICE
- The icon editor's number boxes follow a drag at once; closing the window in the middle of a drag keeps the icon where it was shown.
- Below 1,200 px wide the tool buttons are only as wide as their names.
- Add color... and Custom... start from the Swatch Tool's color, then from their last one.
- Gemini's: the windows float inside the app's window, not as windows of their own; going to Annotate or Showcase closes the Paint-only ones (Auto-tag Rules asks "Commit these changes?" first).
- Gemini's: a theme change recolors open windows at once.
- Gemini's: Help > Controls has no "type here" tooltip; Help > Install Pillow... ends "Pillow <version> is installed." (today "PNG export is ready.").
- Gemini's: the editors sit in two columns beside their preview; the swatch editor's preview is 330 px so it fits 720 px tall.
- Gemini's: the color choosers are the browser's.
- Gemini's: Export Image draws in the browser, so it works without Pillow; Air and Void are see-through in a PNG.
- Gemini's: the launcher and saved maps say Stage 15.

7. LEFT, OR NOT DONE
- Not tried on Windows: the system's Open and Save windows (`native.py`: export, photo, palette open and save), the browser's color chooser, Help > Install Pillow..., and the launcher by hand. The tests stand in for the first two.
- `test_browser_keys_in_an_app_window` needs an X display, so it skipped in all eight runs.
- The launcher wasn't rebuilt: its code didn't change in the check.
- Hover and painting read slower in some medians (section 5); no cause was found in Stage 15.
- Gemini's `Step1412LauncherTest` now accepts Stage 14 or later; `Step1516LauncherAndReleaseTest` checks Stage 15 exactly, so it was left.

8. THE ZIP
https://github.com/jpaulo2004/Hexplore/archive/ef2fe397c2d0e41980149e6af5c317c7977b576c.zip
