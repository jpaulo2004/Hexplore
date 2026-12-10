"""Image layers' handles and crop mode in the new screen (Stage 14b, built by Gemini;
14.01 made this file): tests in Google Chrome, skipped where Chrome isn't installed.
Gemini adds its tests here.

The word test (`as_today`: the picked image's controls under the Layers list,
docs/planning/legacy-inventory/section-layers-image-picked) is skipped until
imagehandles.js says it is built (`export const BUILT = true`)."""

import os
import re
import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, inventory_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "hexmap", "screen", "imagehandles.js"), encoding="utf-8") as _f:
    BUILT = bool(re.search(r"^export const BUILT = true", _f.read(), re.M))
NOT_BUILT = "Image layers' handles aren't built yet (Stage 14b)"


@unittest.skipIf(CHROME is None, NO_CHROME)
class ImagesHookupsTest(ScreenCase):
    """14.01: the hook-ups imagehandles.js is given (docs/planning/stage-14-gemini.md)."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        self.image = engine.doc.images[0].id

    def test_the_hook_ups(self):
        p = self.page
        self.assertEqual(p.eval("hexplore.pieces.images.built"), BUILT)
        file = [i[0] for i in p.eval("hexplore.frame.menubar.read(['File'])") if i != "-"]
        self.assertEqual("Import Image..." in file, BUILT)   # only what works shows
        self.assertEqual(p.eval("!!hexplore.pieces.images.piece"), BUILT)
        # Picking an image without the Layers section (the tests' way in).
        p.eval(f"hexplore.pieces.images.pick({self.image!r})")
        self.assertEqual(p.eval("hexplore.pieces.images.picked()"), self.image)
        p.eval("hexplore.pieces.images.pick(null)")
        self.assertIsNone(p.eval("hexplore.pieces.images.picked()"))
        # The handles' canvas: over the map's tiles, under the marks.
        order = p.eval("[...hexplore.map.el.children].map(c => c.className)")
        self.assertLess(order.index("hx-map-base"), order.index("hx-map-handles"))
        self.assertLess(order.index("hx-map-handles"), order.index("hx-map-marks"))
        self.assertTrue(p.eval("hexplore.pieces.images.box instanceof HTMLElement"))


@unittest.skipIf(CHROME is None, NO_CHROME)
@unittest.skipUnless(BUILT, NOT_BUILT)
class ImagesWordsTest(ScreenCase):
    """The word test: the picked image's controls say what today's say."""

    def prepare(self, engine):
        inventory_map(engine.doc)
        self.image = engine.doc.images[0].id

    def test_the_picked_images_controls_as_today(self):
        p = self.page
        p.eval("(() => { hexplore.frame.stash.unstash('section:Layers'); return true; })()")
        p.eval(f"hexplore.pieces.images.pick({self.image!r})")
        p.settle()
        as_today(p, "section-layers-image-picked", "[data-section='Layers']")


if __name__ == "__main__":
    unittest.main()
