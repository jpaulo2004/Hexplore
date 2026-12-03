"""Stage 13: the new screen's tools in Google Chrome. One class per step, in order, then
a restart test; skipped where Chrome isn't installed."""

import json
import math
import os
import time
import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, ScreenCase, close_colors, pixel, png_pixels  # noqa: F401


def picture_spot(doc, pointy=True):
    """The spot of the user's picture (docs/mockups/stage-12/1-shadow-ends.png) as the
    picture lays it out: higher badlands over lower desert, the savanna at the top
    right, light from Top. Returns {name: hex}: A and B the two lower hexes of the upper
    V (B under the savanna's corner), foot the lower V's right arm, under_green B."""
    from hexmap.hexmath import offset_to_axial
    from hexmap.model import GridSpec
    doc.new_map(GridSpec("Rectangle", pointy, 6, 4))
    pal = doc.palette("pal_terrain")
    sw = {s.name: s for s in pal.swatches}

    def paint(col, row, name):
        h = offset_to_axial(col, row, pointy)
        doc.set_paint(h, sw[name].fill, link=(pal.id, sw[name].id))
        return h
    for row in range(4):
        for col in range(6):
            paint(col, row, "desert")
    for col in range(4):
        paint(col, 0, "badlands")
    paint(4, 0, "savanna")
    paint(5, 0, "savanna")
    paint(0, 1, "badlands")
    paint(1, 1, "badlands")
    paint(0, 2, "badlands")
    a, b = offset_to_axial(2, 1, pointy), offset_to_axial(3, 1, pointy)
    return {"A": a, "B": b, "H": offset_to_axial(3, 0, pointy), "under_green": b,
            "foot": offset_to_axial(2, 2, pointy), "low": offset_to_axial(1, 1, pointy)}


def picture_heights(pointy=True):
    """({hex: (elevation, height)}, names) of picture_spot, with tree shadows off."""
    from hexmap.model import Document, starter_library
    doc = Document(starter_library())
    names = picture_spot(doc, pointy)
    heights = {}
    for h in doc.view_order:
        e = doc.elevation(h)
        if e is not None:
            heights[h] = (e, e)
    return heights, names


SHADOW_SETTINGS = {"elevation_shading": True, "shadow_light": 0,
                   "gaps": {"paint": False, "annotate": False, "showcase": False},
                   "view_updates": ["stage11-shading-on"]}


def write_settings(folder, values):
    from hexmap.settings import Settings
    os.makedirs(folder, exist_ok=True)
    s = Settings(os.path.join(folder, "settings.json"))
    for k, v in values.items():
        s.set(k, v)
    s.save()


class Step1300ShadowEndsTest(ScreenCase):
    """13.00: drop shadow ends as the user's picture shows them: where a band stops and
    nothing carries on, it ends on the miter, in line with the higher hex's side; the V
    between two lower hexes and an end against a higher side lie along the next side."""

    size = (1200, 700)
    pointy = True

    def prepare_user_data(self, folder):
        write_settings(folder, SHADOW_SETTINGS)

    def prepare(self, e):
        self.spot = picture_spot(e.doc, self.pointy)

    def setUp(self):
        super().setUp()
        p = self.page
        a = self.spot["A"]
        p.eval(f"""(() => {{ const m = hexplore.map; m.zoomTo(143, 0, 0); m.endGlide(); m.frameNow();
            const [x, y] = m.centerOf({a[0]}, {a[1]}); m.panBy(549 - x, 206 - y); }})()""")
        p.settle()

    def at(self, h, ux, uy):
        x, y = self.page.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        s = self.page.eval("hexplore.map.size")
        return int(round(x + ux * s)), int(round(y + uy * s))

    def dark(self, color):
        from hexmap.colors import blend
        return close_colors(color, blend("#e0c27a", "#000000", 0.45), 6)

    def desert(self, color):
        return close_colors(color, "#e0c27a", 8)

    def test_the_miter_end_where_nothing_carries_on(self):
        """Both spots of Stage 12's screenshot 03: just past the top corner's miter, on
        the next side's side of it, the lower hex's own paint shows (Stage 12 ran the
        band on along that side); just before it, the band."""
        p = self.page
        for name in ("foot", "under_green"):
            h = self.spot[name]
            # pointy-top: the top corner is at (0, -1); the miter runs straight down
            past = p.pixel(*self.at(h, 0.09, -0.93))
            before = p.pixel(*self.at(h, -0.09, -0.93))
            self.assertFalse(self.dark(past), (name, past))
            self.assertTrue(self.dark(before), (name, before))

    def test_the_v_and_the_end_against_a_higher_side(self):
        p = self.page
        a, b = self.spot["A"], self.spot["B"]
        # the V under H: both sides of the shared side by H's corner are dark
        self.assertTrue(self.dark(p.pixel(*self.at(a, 0.84, -0.46))))
        self.assertTrue(self.dark(p.pixel(*self.at(b, -0.84, -0.46))))
        # A's left end against the higher badlands: the band runs right up to its side
        self.assertTrue(self.dark(p.pixel(*self.at(a, -0.84, -0.46))))

    def test_the_screen_draws_the_engines_shapes(self):
        """The bands come from the engine (shadows.band_shapes) as they are."""
        from hexmap import shadows
        from test_screen_stage13 import picture_heights
        heights, _names = picture_heights(self.pointy)
        looks = self.looks()
        st = shadows.ShadowSettings(0, shadows.GROWS, True)
        for h, look in looks.items():
            banded = shadows.bands(h, heights.get, self.pointy, st)
            want = [[round(v, 5) for v in poly]
                    for poly in shadows.band_shapes(0.0, 0.0, 1.0, self.pointy, banded)]
            self.assertEqual(look.get("b"), want or None, h)


class Step1300FlatShadowEndsTest(Step1300ShadowEndsTest):
    """13.00 on a flat-top map: the engine's shapes, miter ends included."""

    pointy = False

    def test_the_miter_end_where_nothing_carries_on(self):
        looks = self.looks()
        from hexmap import shadows
        from test_screen_stage13 import picture_heights
        heights, _names = picture_heights(False)
        st = shadows.ShadowSettings(0, shadows.GROWS, True)
        mitered = [h for h in looks if "b" in looks[h] and
                   set(self._free(shadows.bands(h, heights.get, False, st)))
                   - shadows.bands(h, heights.get, False, st).along]
        self.assertTrue(mitered)

    @staticmethod
    def _free(banded):
        ks = {k for k, _w in banded}
        for k in ks:
            for j, nxt in (((k + 1) % 6, (k + 1) % 6), (k, (k - 1) % 6)):
                if nxt not in ks:
                    yield j

    def test_the_v_and_the_end_against_a_higher_side(self):
        """(Flat-top: covered by the engine's tests for every light.)"""


if __name__ == "__main__":
    unittest.main()
