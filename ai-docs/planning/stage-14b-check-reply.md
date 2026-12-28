Claude Code: the check of Stage 14b, Find and image layers

1. WHERE EACH PIECE IS
- Find: branch `gemini-14-find`, last commit `b037137`. On `main`: yes.
- Image layers: branch `gemini-14-images`, last commit `54cd6ed`. On `main`: yes.
- `main` is `54cd6ed` (then the commit that adds this reply). Gemini's own commits, `4b3221e` and `d378fb9`, are in its history. Both branches can be deleted.

2. TESTS (Python 3.12.13, Pillow 13.0.0, Chrome 158, under Xvfb)
- `main` before: "Ran 939 tests in 549.479s", "OK (skipped=3)".
- Find: "Ran 958 tests in 595.176s", "OK (skipped=1)". Skipped: `ImagesWordsTest.test_the_picked_images_controls_as_today` (its piece wasn't there yet). Its first run had 2 failures, `Step1202KeysTest.test_every_default_key_reaches_hexplore` and `Step1202RealKeysTest.test_browser_keys_in_an_app_window`: Ctrl+F now puts the cursor in Find's box, so the keys after it counted as typing. The tests go back to the map after it.
- Image layers: "Ran 1012 tests in 662.588s", "OK". No failures, errors or skips.
- Word tests: all three ran and passed (the Find section, the Find bar, the picked image's controls).
- Outside the suite: the new engine tests also pass on Python 3.9 without Pillow, and a real pip install of Pillow went through the app's requests once, on Linux, with the import working right after it without a restart.

3. BUGS FOUND THAT YOUR LIST DIDN'T HAVE, ALL FIXED
- Import Image... failed every time once Pillow was there: a value was never set (`hexmap/door_images.py`). Gemini's PC has no Pillow, so it never got that far.
- Nothing told the image piece that the mode changed, so handles stayed on in Annotate and Showcase (`main.js`).
- A double-click on a picked image started crop mode and also opened the hex's window (`main.js`, `imagehandles.js`).
- A crop in progress wasn't kept when the mode, Level or Scale changed; it is now, as today (`imagehandles.js`, `modes.js`).
- Esc let go of the image before it ended a tool's gesture (`main.js`).
- The Find bar covered Hex details and Showcase's card; they stand below it again, as today (`modes.js`, `main.js`).
- A search didn't notice a second renaming in a row, or notes: the engine now says when to search again (`door_find.py`, `door.py`).
- Find searched again at every step of a stroke; it waits 0.25 s for the map to stop changing, as today (`find.js`).
- The empty handles' canvas was cleared at every hover and pan, undoing a 14.12 speed fix (`imagehandles.js`).

4. WHAT ELSE CHANGED, BY FILE
- `find.js`: the results follow the coordinate style at once, without a search; the two tooltips are back; `focus()` uses `showBar`; popped out, Ctrl+F puts the cursor in its box without unfolding the left panel.
- `door_find.py`: sends only hexes the person may see.
- `main.js`: `showBar`, `pickImage` and `needPillow` for the pieces; a search made in Paint opens the bar in the other modes, and another map clears it, both as today.
- `map.js`: Dim others fades everything but the hexes found in one piece (a route along the map's edge was half faded, and thin seams showed in light themes).
- `native.py`: `ask_image_path`.
- `door_images.py`: the fallback is gone, and two unused requests with it.
- `door_pillow.py`, `pillow.js` (new), `screen.css`: the offer to install Pillow, used by Import Image..., Add image... and the tag window's photo (`door_tags.py`, `tags.js`).
- `deps.py`: Cancel also works in the instant before pip has started.
- Tests: new `test_pillow_offer.py` and `test_screen_pillow.py`; the check's own tests in `test_screen_find.py`, `test_find_stage14.py`, `test_screen_images.py` and `test_images_stage14.py` (one of the two same word tests is gone); `test_screen_stage12.py`, `test_screen_stage14.py` and `test_stage14.py` brought up to date.
- `README.md`, `ai-docs/planning/stage-14-gemini.md` (the new hook-ups), `perf.js`, `perf12.py`, `shot14.py`.

5. CHOICES YOU MIGHT NOTICE
- The Find bar, once open, stays open from mode to mode until you close it, also without a search (today it closes without one).
- Dim others also fades routes and portals (today only hexes and icons).
- When the map changes under a search and the same hexes are found, the match you went to stays picked (today it starts over).
- Gemini's: while you drag an image to move it, the picture shows over the painted hexes until you let go (today it slides under them). Resizing and turning are as today.
- Gemini's: the handles' edges take the theme's color (today always white). The crop bars are black, with a rim from the theme.
- Edit > Clear Selection only clears the selection; Esc lets go of the picked image first.
- The Pillow window stays over everything, can be dragged by its title, and closes by Cancel (no x). If you close the tag window meanwhile, its photo's Open window doesn't come up at the end.

6. SPEED (ms, median/worst, nothing else running)
- Find, from asking the engine to results and highlight drawn: 2,500 hexes 68/74 fitted, 68/82 zoomed in; 10,000 hexes 191/205 and 148/181. The pause before it searches: 152.
- One step of dragging an image's corner: 2,500 hexes 0.6/1.3 fitted, 0.7/1.2 zoomed in; 10,000 hexes 0.9/5.1 and 0.7/2.8 (targets 16 and 33). It never draws the map. The step that starts a drag draws the part under the image once: 9/11 and 18/31.
- Pan and hover are as they were before the two pieces.

7. SCREENSHOTS (`ai-docs/screenshots/stage-14/`, all looked at)
- `17-find-section-and-find-bar-old-and-new.png`
- `18-find-with-dim-others-in-paint-and-in-annotate.png`
- `19-a-picked-image-with-its-handles-dark-and-light.png`
- `20-an-image-in-crop-mode-dark-and-light.png`
- `21-a-picked-images-controls-old-and-new.png`
- `22-the-offer-to-install-pillow-and-its-window.png`

8. LEFT, OR NOT DONE
- Not tried on Windows: that Import Image...'s Open window comes up in front, and the Pillow install there.
- `ai-docs/handoffs/stage-14-handoff.md` still says the two pieces aren't on `main` (left alone, as asked).
- For the director: the repo has no `CLAUDE.md`, though the standing rules describe one. GitHub serves the repo as public (it could be cloned without signing in), while the standing rules call it private. This check ran in a chat of the Hexplore project, not at claude.ai/code.

9. THE ZIP
https://github.com/jpaulo2004/Hexplore/archive/54cd6ed1e88e922d3cfa2f7e1175169d9633b226.zip
