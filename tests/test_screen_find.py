"""Find in the new screen (Stage 14b, built by Gemini; 14.01 made this file): tests in
Google Chrome, skipped where Chrome isn't installed. Gemini adds its tests here.

The word tests (`as_today`, docs/planning/legacy-inventory/) are skipped until find.js
says it is built (`export const BUILT = true`)."""

import os
import re
import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, inventory_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "hexmap", "screen", "find.js"), encoding="utf-8") as _f:
    BUILT = bool(re.search(r"^export const BUILT = true", _f.read(), re.M))
NOT_BUILT = "Find isn't built yet (Stage 14b)"


@unittest.skipIf(CHROME is None, NO_CHROME)
class FindHookupsTest(ScreenCase):
    """14.01: the hook-ups find.js is given (docs/planning/stage-14-gemini.md)."""

    def test_the_hook_ups(self):
        p = self.page
        self.assertEqual(p.eval("hexplore.pieces.find.built"), BUILT)
        edit = [i[0] for i in p.eval("hexplore.frame.menubar.read(['Edit'])") if i != "-"]
        self.assertEqual("Find..." in edit, BUILT)   # only what works shows
        self.assertEqual(p.eval("!!document.querySelector('[data-section=\"Find\"]')"), BUILT)
        self.assertEqual(p.eval("!!hexplore.pieces.find.piece"), BUILT)
        # The Find bar: a floating panel over the map, hidden until shown (14.09, tests).
        self.assertFalse(p.eval("hexplore.pieces.find.bar.visible"))
        p.eval("hexplore.pieces.find.showBar(true)")
        self.assertEqual(p.eval("hexplore.pieces.find.bar.visible"), BUILT)
        p.eval("hexplore.pieces.find.showBar(false)")
        self.assertFalse(p.eval("hexplore.pieces.find.bar.visible"))


@unittest.skipIf(CHROME is None, NO_CHROME)
@unittest.skipUnless(BUILT, NOT_BUILT)
class FindWordsTest(ScreenCase):
    """The word tests: the Find section and the Find bar say what today's say."""

    def prepare(self, engine):
        inventory_map(engine.doc)

    def test_the_find_section_as_today(self):
        p = self.page
        p.eval("(() => { hexplore.frame.stash.unstash('section:Find'); return true; })()")
        p.settle()
        as_today(p, "section-find", "[data-section='Find']")

    def test_the_find_bar_as_today(self):
        p = self.page
        p.eval("hexplore.pieces.find.showBar(true)")
        p.settle()
        as_today(p, "find-bar", ".hx-float[data-panel='find']")


if __name__ == "__main__":
    unittest.main()
