# Stage 14 dev notes

Working notes for Stage 14 (the brief is `claude/stage-14a-prompt.md` in the user's
project). Short; the hand-off is written from them at the end.

## 14.00 The old screen frozen

- **Renames:** `hexmap/ui/` is `hexmap/legacy_ui/` (git mv); the old screen's window title
  says "LEGACY Hexplore". `hexmap/render.py` was split: what the engine, export and the
  new screen share (portal markers, coordinate labels, pattern colors, the fades:
  `LINK_MARK`, `MARKER_SPOTS`, `MARKER_SCALE`, `MARKER_INSIDE`, `marker_icon`,
  `label_text`, `label_px`, `pattern_color`, `COORD_MODES`, `DIM_AMOUNT`, `AIR_FADE`,
  `AROUND_AMOUNT`, `ICON_MIN_SIZE`) is `hexmap/marks.py`; the canvas drawing went to
  `hexmap/legacy_ui/render.py`. Dev tools only the old screen uses are
  `dev-tools/legacy_perf6.py` to `legacy_perf11.py`, `legacy_perf6_scales.py` and
  `legacy_shot.py`.
- **Imports of the old screen** outside `hexmap/legacy_ui/`, `tests/legacy_test_*.py` and
  `dev-tools/legacy_*.py`: only `main.py` (`--legacy`) and `dev-tools/shot13.py`'s
  `old_erase_row` (Stage 13's screenshot 07, kept as a record of that stage's shots).
  `Step1400FreezeTest` checks it.
- **`py main.py --legacy`** opened the Starter Map under Xvfb (tried by hand, Python 3.9
  and Tk 8.6), with one error on start in the console (`tagOrId "shadows" doesn't match
  any items`, from `update_stack`), which Stage 13's own code shows the same way here:
  left as it is (frozen).
- **The inventory** (`dev-tools/legacy_inventory.py`, run once under Xvfb with Python 3.9
  and Tk 8.6): `docs/planning/legacy-inventory/`, a `.json` and a `.png` per piece; the
  pieces it couldn't open are in `_missing.json` and below. It ran after the renames
  (they change no words: only the window title, which no piece shows). Texts with a
  digit, coordinates and the map's names are marked `"map": true`.

### Tests that left the run (14.00)

The old screen's GUI files were renamed whole; its classes and methods in the engine's
files moved to `tests/legacy_test_<file>.py` (a class whose tests touch the old screen
only in some methods keeps the others in place). 189 tests:

| File | Tests |
|---|---|
| `legacy_test_gui_smoke.py` | 1 |
| `legacy_test_gui_stage2.py` to `stage6.py` | 1, 1, 6, 5, 7 |
| `legacy_test_gui_stage7.py` | 27 |
| `legacy_test_gui_stage8.py` | 18 |
| `legacy_test_gui_stage9.py` | 19 |
| `legacy_test_gui_stage10.py` | 17 |
| `legacy_test_gui_stage11.py` | 18 |
| `legacy_test_gui_stage13.py` | 1 |
| `legacy_test_stage7.py` | 6 |
| `legacy_test_stage8.py` | 3 |
| `legacy_test_stage9.py` | 13 |
| `legacy_test_stage10.py` | 22 |
| `legacy_test_stage11.py` | 15 |
| `legacy_test_stage12.py` | 6 |
| `legacy_test_stage13.py` | 3 |

### Tests changed (14.00)

- `test_stage12` Step1206ShadingLooksTest.test_the_old_screen_draws_the_new_ends and
  `test_stage13` Step1300BandEndsTest.test_every_caller_passes_bands_straight_to_band_shapes:
  they read the old screen's `render.py` and `shading_panel.py` too; now only the engine's
  files (`export.py`, `looks.py`).

## Choices you might notice

- **14.00:** the old screen is named "LEGACY Hexplore" in its window title.
