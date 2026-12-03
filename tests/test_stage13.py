"""Stage 13: the engine's side of the new screen's tools. One class per step."""

import math
import unittest

import helpers  # noqa: F401


def _pts(poly):
    return list(zip(poly[0::2], poly[1::2]))


def _near(p, q, eps=1e-6):
    return math.hypot(p[0] - q[0], p[1] - q[1]) < eps


class Step1300BandEndsTest(unittest.TestCase):
    """13.00: where a band stops at a corner, the hex across the next side decides its
    end: higher than this hex, or with a band of its own along the higher hex's side,
    and the end lies along the next side (12.06); otherwise it follows the miter, in
    line with the higher hex's side. Pointy-top and flat-top, both widths, every light,
    and Obstructed View shading."""

    def ends(self, h, height, pointy, settings, size=1.0):
        """[(corner j, inner end point, side width)] for each end where a band of hex h
        (at 0, 0) stops, with the band shapes' points."""
        from hexmap import shadows
        banded = shadows.bands(h, height, pointy, settings)
        widths = dict(banded)
        shapes = shadows.band_shapes(0, 0, size, pointy, banded)
        pts = [p for poly in shapes for p in _pts(poly)]
        out = []
        for k, w in banded:
            for j, nxt in (((k + 1) % 6, (k + 1) % 6), (k, (k - 1) % 6)):
                if nxt in widths:
                    continue
                out.append((j, k, nxt, w, banded, pts))
        return out

    def check_end(self, j, k, nxt, w, pts, pointy, along, size=1.0):
        """The end at corner j of side k's band: along side nxt, or on the miter."""
        from hexmap.hexmath import corner_offsets
        c = corner_offsets(size, pointy)
        corner = c[j % 6]
        depth = w * size / math.sin(math.radians(60))
        if along:
            other = c[(nxt + 1) % 6] if nxt == j % 6 else c[nxt]   # the next side's far end
            d = (other[0] - corner[0], other[1] - corner[1])
            n = math.hypot(*d)
            want = (corner[0] + d[0] / n * depth, corner[1] + d[1] / n * depth)
        else:
            # on the line from the corner to the centre (the miter), w / sin 60 in
            n = math.hypot(*corner)
            want = (corner[0] - corner[0] / n * depth, corner[1] - corner[1] / n * depth)
        return any(_near(p, want) for p in pts)

    def test_every_end_round_a_higher_hex_for_every_light(self):
        """One high hex in a ring of lower ones: each ring hex's band ends lie along the
        shared side where the ring hex beside it has a band too (the V), and on the
        miter where it doesn't."""
        from hexmap import shadows
        from hexmap.hexmath import hex_neighbors
        counts = {True: 0, False: 0}
        for pointy in (True, False):
            for width in (shadows.GROWS, shadows.SAME):
                for light in shadows.LIGHTS:
                    st = shadows.ShadowSettings(light, width, False)
                    heights = {(0, 0): 2}
                    ring = hex_neighbors((0, 0))
                    for h in ring:
                        heights[h] = 0
                        for n in hex_neighbors(h):
                            heights.setdefault(n, 0)

                    def height_at(at):
                        def height(h):
                            e = heights.get((h[0] + at[0], h[1] + at[1]))
                            return None if e is None else (e, e)
                        return height
                    banded_ring = {h for h in ring
                                   if shadows.bands(h, lambda x: (heights[x], heights[x])
                                                    if x in heights else None, pointy, st)}
                    for a in ring:
                        for j, k, nxt, w, banded, pts in self.ends((0, 0), height_at(a), pointy, st):
                            # the hex across the next side
                            nd = shadows.sides(pointy)[nxt][0]
                            n = (a[0] + nd[0], a[1] + nd[1])
                            along = n in banded_ring
                            self.assertEqual(j in banded.along, along, (pointy, width, light, a, j))
                            self.assertTrue(self.check_end(j, k, nxt, w, pts, pointy, along),
                                            (pointy, width, light, a, j, along))
                            counts[along] += 1
        self.assertGreater(counts[True], 40)
        self.assertGreater(counts[False], 40)

    def test_an_end_against_a_higher_side_lies_along_it(self):
        """The next side's hex is higher than this one (but not toward the light): the
        end lies along that side (12.06's left case), for every light that bands the
        first side and not the second."""
        from hexmap import shadows
        checked = 0
        for pointy in (True, False):
            six = shadows.sides(pointy)
            for width in (shadows.GROWS, shadows.SAME):
                for light in shadows.LIGHTS:
                    st = shadows.ShadowSettings(light, width, False)
                    for k in range(6):
                        nxt = (k + 1) % 6
                        heights = {(0, 0): 0, six[k][0]: 2, six[nxt][0]: 1}

                        def height(h):
                            e = heights.get(h)
                            return None if e is None else (e, e)
                        for j, kk, n2, w, banded, pts in self.ends((0, 0), height, pointy, st):
                            if kk == k and n2 == nxt:
                                self.assertIn(j, banded.along)
                                self.assertTrue(self.check_end(j, kk, n2, w, pts, pointy, True))
                                checked += 1
        self.assertGreater(checked, 20)

    def test_the_pictures_two_spots(self):
        """The two spots of Stage 12's screenshot 03 (pointy-top, light from Top): the
        foot of the lower V's right arm and the end under the green hex follow the
        miter; the V between two lower hexes and the end against a higher side lie
        along the next side."""
        from hexmap import shadows
        from test_screen_stage13 import picture_heights
        heights, names = picture_heights()
        st = shadows.ShadowSettings(0, shadows.GROWS, False)
        get = heights.get
        foot, under_green, a, b = names["foot"], names["under_green"], names["A"], names["B"]

        def end_corners(h):
            banded = shadows.bands(h, get, True, st)
            ks = {k for k, _w in banded}
            free = set()
            for k in ks:
                for j, nxt in (((k + 1) % 6, (k + 1) % 6), (k, (k - 1) % 6)):
                    if nxt not in ks:
                        free.add(j)
            return banded, free
        for h in (foot, under_green):
            banded, free = end_corners(h)
            self.assertTrue(banded, h)
            # one end stops against nothing that carries on: on the miter
            self.assertTrue(free - banded.along, (h, free, banded.along))
        # A's two ends: the V with B (along) and against the higher hex on its left (along)
        banded, free = end_corners(a)
        self.assertEqual(free, set(banded.along))
        banded, free = end_corners(b)
        self.assertIn(True, [j in banded.along for j in free])

    def test_tree_shadows_with_their_own_light(self):
        """Obstructed View shading: where the higher hex is higher only by the half
        level (a tree), whether the next hex has a band along its side follows the tree
        light (Unique), or the elevation light (Same as elevation)."""
        from hexmap import shadows
        checked = 0
        for pointy in (True, False):
            six = shadows.sides(pointy)
            n_d, h_d = six[1][0], six[0][0]
            m = next(i for i, (d, _o) in enumerate(six)
                     if d == (h_d[0] - n_d[0], h_d[1] - n_d[1]))
            heights = {(0, 0): (0, 0.0), h_d: (0, 0.5), n_d: (0, 0.0)}
            for tree_light in shadows.LIGHTS:
                for unique in (True, False):
                    # The elevation light is from above when Unique: every side faces it,
                    # so only the tree light can leave the next hex without its band.
                    st = (shadows.ShadowSettings(shadows.ABOVE, shadows.GROWS, True,
                                                 tree_light=tree_light) if unique
                          else shadows.ShadowSettings(tree_light, shadows.GROWS, True))
                    banded = shadows.bands((0, 0), heights.get, pointy, st)
                    if [k for k, _w in banded] != [0]:
                        continue
                    theirs = shadows.faces(six[m][1], tree_light)
                    self.assertEqual(1 in banded.along, theirs, (pointy, tree_light, unique))
                    checked += 1
        self.assertGreater(checked, 10)

    def test_a_plain_list_keeps_12_06s_ends(self):
        """band_shapes given a plain [(side, share)] (no `along`): every free end lies
        along the next side, as 12.06 drew them; given a Banded with no corners along,
        every free end follows the miter, as Stage 11 drew it."""
        from hexmap import shadows
        for pointy in (True, False):
            plain = shadows.band_shapes(0, 0, 10, pointy, [(0, 0.2)])
            miter = shadows.band_shapes(0, 0, 10, pointy, shadows.Banded([(0, 0.2)]))
            self.assertNotEqual(plain, miter)
            p = _pts(miter[0])
            from hexmap.hexmath import corner_offsets
            c = corner_offsets(10, pointy)
            for outer, inner in ((p[0], p[-1]), (p[1], p[2])):
                self.assertTrue(_near(outer, c[0]) or _near(outer, c[1]))
                # the inner point is on the line from the corner to the centre
                self.assertAlmostEqual(outer[0] * inner[1] - outer[1] * inner[0], 0.0, places=6)
                self.assertAlmostEqual(math.hypot(inner[0] - outer[0], inner[1] - outer[1]),
                                       2 / math.sin(math.radians(60)), places=6)

    def test_every_caller_passes_bands_straight_to_band_shapes(self):
        """The old screen's renderer, Showcase and export, the Elevation Shading
        window's preview and the new screen's looks get the ends by themselves: each
        hands `shadows.bands`' answer to `band_shapes` as it is."""
        import os
        import re
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hexmap")
        for name in ("render.py", "export.py", "looks.py", os.path.join("ui", "shading_panel.py")):
            with open(os.path.join(root, name), encoding="utf-8") as f:
                text = f.read()
            self.assertTrue(re.search(r"banded = (self\._bands\[h\] = )?shadows\.bands\(", text), name)
            self.assertRegex(text, r"shadows\.band_shapes\([^)]*banded\)", name)


if __name__ == "__main__":
    unittest.main()
