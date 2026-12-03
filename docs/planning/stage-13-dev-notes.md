# Stage 13 dev notes (work branch only)

## Environment
- Python 3.9.25 and 3.12.13 (uv, python-build-standalone, Tk 8.6 / 9.0), venvs with and without Pillow; pefile in all.
- Run the suite from the repo: `xvfb-run -a python -m unittest discover tests` (Xvfb's default 1280x1024 screen: at 1600x1000 two Stage 7 GUI tests fail, the map fits differently).
- HEXPLORE_STARTER_MAP set to the project's Starter Map copied out.
- Baseline (3.12 + Pillow, Starter Map set): 860 run, all passed.

## 13.00
- shadows.bands returns `Banded` (a list with `.along`: corners where a stopping end lies along the next side). band_shapes: corners not in `along` end on the miter. A plain list keeps 12.06's ends (every end along).
- The picture's spot differs from tests' shadow_spot: the savanna is the 5th hex of the top row (col 4), not the 6th. `picture_spot` in tests/test_screen_stage13.py; A at (549, 206) of the map at 143 px matches the picture (found by a difference search).
- Difference image: only antialiasing along edges and pattern lines, and the white hex outline at the picture's bottom right (the old screen's hover outline in your screenshot; not a shadow).

## Choices you might notice
- 13.00: the white outline at the bottom right of your picture is the old screen's hover outline; the new screen's shot has no pointer over the map, so it isn't there (the only spot the difference image shows besides antialiasing).
