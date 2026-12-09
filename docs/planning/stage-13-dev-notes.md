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

## 13.01
- Engine: `hexmap/door_tools.py` holds the tools' requests (OPS merged into door.OPS); `stroke.begin` takes `tool` ("paint", "stamp"; "erase" at 13.05). The tools' words moved, unchanged, from ui/map_view.py to `hexmap/tool_words.py` (no tkinter), with `icon_text` from ui/icon_strip.py; the old screen imports them from there. The engine sends `hints` and `iconStrip` in the snapshot and on change.
- Screen: `StripRow` (swatches.js) is the strip row the Swatch, Icon and Route Tools share; `chipIcons` draws a chip's icons. `icontool.js`, `modkeys.js` (Shift/Ctrl/Alt held, for outlines and rows).
- A stroke also counts the hex under the pointer when it is let go (Chrome may fold the last move into the release).
- Tests: test_screen_stage12's Step1210 (the toolbar's tools) and Step1212 (unbuilt commands) read `TOOLS_BUILT` / `COMMANDS_BUILT_LATER`, which each step extends. Tool tests turn Auto-expand off (the map growing at the edge moves the hexes under the pointer).
- Perf (2,500 hexes, this machine): stamp 6.6 / 7.5 ms, a stroke's next hex 6.6 / 8.4 ms (fitted / zoomed medians), icon palette switch 9.8 ms.

## Choices you might notice
- 13.00: the white outline at the bottom right of your picture is the old screen's hover outline; the new screen's shot has no pointer over the map, so it isn't there (the only spot the difference image shows besides antialiasing).
- 13.01: the Icon Tool stamps at each hex's own spot, as the old screen does with the left panel's "Stamp at the hex center" ticked (its start-up value); the box itself comes with the Icons section in Stage 14.
- 13.01: the pointer over the map follows the tool in the new screen now: a pencil for the Swatch Tool (Stage 12 left the arrow), a plus for the Icon Tool.
