1. **Where it is:**
   - Branch: `gemini-stage-16`
   - Last commit: `"Hexplore Stage 16"` (parent pre-handoff commit `5a4f950` for Step 16.14, preceded by `c131b67` for 16.13 down through `9ad71fe` for 16.01).

2. **Tests:** (`git checkout -- user_data; .\.venv\Scripts\python.exe -m unittest discover -v tests`, Windows 11, Python 3.13.17 with Pillow 13.0.0, headless Microsoft Edge):
   - Summary line: `Ran 1111 tests in 1116.961s` -> `OK (skipped=1)`
   - Failures: none (`0`).
   - Errors: none (`0`).
   - Skips (`1`): `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window` (`'real keys need an X display with XTest (Xvfb)'`).

3. **What I built that differs from `ai-docs/planning/stage-16-prompt.md`, and why:**
   - In `tests/test_stage15.py`, updated `Step1516LauncherAndReleaseTest.test_stage_15_launcher_and_app_name`
     from exact `15` assertions to `>= 15` (following `tests/test_stage14.py`'s `>= 14` pattern
     from Stage 15), and rebuilt `Click here to start.exe` with `launcher/launcher.rc` and
     `launcher/launcher.manifest` naming `Stage 16` (`16.0.0.0`), alongside updating
     `hexmap/storage.APP_NAME = "Hexplore (stage 16)"` and adding strict `16` assertions in
     `Step1615ReleaseAndVersionTest`.
   - In `HostManager.start()`, the pre-hosting Save prompt on never-saved maps triggers when
     `engine.native is not None`, so headless/browser tests without a native dialog (`native=None`)
     can still host directly while real desktop runs enforce saving first before hosting starts.
   - `dev-tools/perf12.py` runs the Stage 16 rows (`pv`, `players6`, `tokenmove`) before the
     cumulative mutator setups (`twenty_levels`, `landmarks_everywhere`, `picture_icons`,
     `an_image`), and prints all rows in `ROWS` order.

4. **What I didn't do or couldn't test:**
   - Real `cloudflared` quick tunnel over the internet (tests used local stand-in binaries via
     `HEXPLORE_CLOUDFLARED_BIN` / `HEXPLORE_CLOUDFLARED_FROM`).
   - Downloading `hexplore-online.zip` or `cloudflared` from GitHub over the network
     (end-to-end installation verified locally via `HEXPLORE_ONLINE_FROM`).
   - A real second computer in the house or a mobile/phone browser connecting over LAN/WAN
     (tested via loopback with `HEXPLORE_TEST_LOOPBACK=1` and `HEXPLORE_TEST_LAN_IP`).
   - Clicking through native OS Save/Open dialogs (`hexmap/native.py`) and launching
     `Click here to start.exe` interactively by hand (verified PE headers and version `16`
     via `pefile` and automated launcher tests).
   - `test_screen_stage12.Step1202RealKeysTest.test_browser_keys_in_an_app_window` (skipped
     without an X display / Xvfb) and a separate no-Pillow run.

5. **The speed rows** (`dev-tools/perf12.py 50` and `dev-tools/perf12.py 100` in headless Microsoft Edge at `1366 x 768` vs `ai-docs/planning/remove-old-screen-reply.md` section 6):
   - `2500 start`: `1497.0 ms` (vs `1360.8 ms`; `10000`: `2928.6 ms`)
   - `2500 open`: `532.3 ms` (vs `505.4 ms`; `10000`: `1615.3 ms`)
   - `2500 pan` (fitted / zoomed): `0.6/1.3` / `0.7/1.2 ms` (vs `0.5/3.3` / `0.7/1.7 ms`; `10000`: `0.6/5.0` / `0.7/1.4 ms`)
   - `2500 zoom` (fitted / zoomed): `25.6/31.7` / `15.6/18.5 ms` (vs `26.0/33.4` / `15.3/21.8 ms`; `10000`: `88.8/153.7` / `11.8/13.3 ms`)
   - `2500 hover` (fitted / zoomed): `8.0/19.8` / `7.8/9.1 ms` (vs `5.0/21.1` / `5.8/8.3 ms`; `10000`: `7.9/19.4` / `7.5/11.6 ms`)
   - `2500 paint` (fitted / zoomed): `5.3/6.8` / `6.5/7.0 ms` (vs `5.2/10.6` / `6.7/12.4 ms`; `10000`: `5.9/11.0` / `6.3/7.0 ms`)
   - `2500 stroke` (fitted / zoomed): `7.6/9.1` / `7.8/9.1 ms` (vs `7.5/9.3` / `8.4/13.9 ms`; `10000`: `8.1/15.8` / `7.5/7.9 ms`)
   - `2500 palette`: `10.1 ms` (vs `10.5 ms`; `10000`: `12.0 ms`)
   - `2500 strip` (kept / first): `3.0/3.7` / `5.9/6.3 ms` (vs `3.4/4.0` / `6.8/7.7 ms`; `10000`: `3.8/4.6` / `7.5/8.3 ms`)
   - `2500 stamp` / `stampstroke`: `7.5 / 7.9 ms` and `7.8 / 7.6 ms` (vs `7.3 / 7.7 ms` and `7.7 / 7.6 ms`; `10000`: `7.7 / 7.6 ms` and `7.6 / 7.2 ms`)
   - `2500 iconpalette`: `9.4 ms` (vs `9.6 ms`; `10000`: `9.0 ms`)
   - `2500 routehover` / `routepoint`: `9.3 / 10.0 ms` and `3.6 / 2.6 ms` (vs `8.8 / 5.9 ms` and `2.9 / 2.0 ms`; `10000`: `9.8 / 10.7 ms` and `3.8 / 3.3 ms`)
   - `2500 card`: `3.7/16.2 ms` (vs `3.5/29.9 ms`; `10000`: `3.6/28.4 ms`)
   - `2500 landmarkpan`: `1.2/2.8 ms` (vs `0.8/2.4 ms`; `10000`: `1.3/2.1 ms`)
   - `2500 levels`: `483.4/783.4 ms` (vs `479.5/741.7 ms`; `10000`: `1433.5/2783.3 ms`)
   - `2500 modes`: `183.1/314.1 ms` (vs `407.2/416.9 ms`; `10000`: `182.7/297.9 ms`)
   - `2500 details100`: `50.0/84.1 ms` (vs `50.3/79.1 ms`; `10000`: `50.2/83.2 ms`)
   - `2500 find` (fitted / zoomed / pause): `130.3 / 109.4 / 152.2 ms` (vs `184.4 / 166.2 / 152.5 ms`; `10000`: `448.2 / 369.5 / 152.6 ms`)
   - `2500 imagedrag` (fitted / zoomed / first / drawn): `1.8 / 1.7 / 8.7 / 0.0 ms` (vs `1.7 / 1.6 / 8.6 / 0.0 ms`; `10000`: `1.4 / 1.3 / 16.1 / 0.0 ms`)
   - `2500 picturepan`: `1.3/2.0` / `1.5/3.4 ms` (vs `1.2/2.4` / `1.5/2.4 ms`; `10000`: `1.4/3.1` / `1.5/2.7 ms`)
   - `2500 editordrag` (step / drawn): `16.6/17.2` / `1.0/2.3 ms` (vs `16.6/17.2` / `1.0/2.1 ms`; `10000`: `16.5/17.8` / `1.2/1.9 ms`)
   - `2500 export` (draw / total): `1075.8/1546.4 ms` (vs `952.0/1399.0` draw / total `1557.3 ms`; `10000`: `2857.8/4438.9 ms`)
   - `2500 pv` (Player View open; hover_f/z, pan_f/z, stroke_f/z): `4.7/4.9`, `1.1/1.3`, `6.5/8.2 ms` (`10000`: `4.7/4.8`, `1.3/1.2`, `11.5/13.9 ms`)
   - `2500 players6` (6 connected players; hover_f/z, pan_f/z, stroke_f/z): `7.7/7.5`, `1.2/1.3`, `16.3/15.0 ms` (`10000`: `7.6/7.4`, `1.1/1.2`, `18.2/25.2 ms`)
   - `2500 tokenmove` (player token drag end-to-end): `20.4/53.9 ms` (`10000`: `131.7/199.9 ms`)

6. **The SHA-256 of `dist/hexplore-online.zip`:**
   - `39a3031bcb7ddab17d22481c65c170e0164c6ca0c4ef26c3db8f424ee9437145` (`36646` bytes)
