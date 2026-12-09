"""Stage 13: the engine's side of the new screen's tools. One class per step."""

import math
import os
import tempfile
import unittest

import helpers  # noqa: F401
from stage12_helpers import EngineCase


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


def first_hexes(doc, n):
    return list(doc.view_order)[:n]


class Step1301IconToolTest(EngineCase, unittest.TestCase):
    """13.01: the Icon Tool's row, stamping (a stroke as one undo step), Shift+click
    removing, a drop from the strip placing freely, refusals leaving the map as it was,
    and the old screen's words."""

    def test_the_row_comes_with_the_snapshot(self):
        c = self.screen()
        snap = c.numbered[0]
        strip = snap["iconStrip"]
        doc = self.doc
        names = self.on_engine(lambda e: [p.name for p in e.doc.all_icon_palettes()])
        self.assertEqual([n for _id, n in strip["palettes"]], names)
        self.assertEqual(strip["active"], self.on_engine(lambda e: e.doc.active_icon_palette))
        self.assertEqual(strip["stamp"], "p_star")
        self.assertTrue(strip["items"])
        for it in strip["items"]:
            self.assertIn(it["ref"], snap["icons"])   # the chip's icon came with it
        from hexmap.tool_words import icon_text
        first = strip["items"][0]
        want = self.on_engine(lambda e: icon_text(e.doc, e.doc.palette_icon(first["id"])))
        self.assertEqual(first["text"], want)
        del doc

    def test_the_hints_are_the_old_screens(self):
        from hexmap.ui.map_view import TOOL_HINTS
        c = self.screen()
        hints = c.numbered[0]["hints"]
        for tool, words in TOOL_HINTS.items():
            if tool == "link":
                self.assertTrue(hints[tool].startswith(words))
                self.assertIn("between the clicks: a portal across Levels.", hints[tool])
            else:
                self.assertEqual(hints[tool], words)

    def test_picking_a_palette_and_an_icon(self):
        c = self.screen()
        pals = c.numbered[0]["iconStrip"]["palettes"]
        other = pals[1][0]
        n = c.n
        r = c.request("icon_palette", {"id": other})
        self.assertTrue(r["ok"])
        got = [m for m in c.since(n) if "iconStrip" in m]
        self.assertTrue(got)
        self.assertEqual(got[-1]["iconStrip"]["active"], other)
        self.assertNotIn("looks", got[-1])   # only the strip changed
        iid = got[-1]["iconStrip"]["items"][0]["id"]
        n = c.n
        r = c.request("stamp_icon", {"id": iid})
        self.assertTrue(r["ok"])
        got = [m for m in c.since(n) if "iconStrip" in m]
        self.assertEqual(got[-1]["iconStrip"]["stamp"], iid)
        r = c.request("stamp_icon", {"id": "nope"})
        self.assertFalse(r["ok"])

    def test_a_stroke_is_one_undo_step(self):
        c = self.screen()
        hexes = self.on_engine(lambda e: first_hexes(e.doc, 4))
        r = c.request("stroke.begin", {"h": list(hexes[0]), "tool": "stamp"})
        self.assertTrue(r["ok"], r)
        for h in hexes[1:3]:
            c.request("stroke.hex", {"h": list(h)})
        c.request("stroke.hex", {"h": list(hexes[2])})   # the same hex again: once
        c.request("stroke.end")

        def icons(e):
            return {h: [i.link for i in e.doc.cells[h].icons] for h in hexes[:3] if h in e.doc.cells}
        got = self.on_engine(icons)
        self.assertEqual(got, {h: ["p_star"] for h in hexes[:3]})
        self.assertEqual(self.on_engine(lambda e: e.doc.history.undo_label()), "Stamp icon")
        c.request("undo")
        self.assertEqual(self.on_engine(lambda e: sum(len(e.doc.cells[h].icons)
                                                      for h in hexes[:3] if h in e.doc.cells)), 0)

    def test_shift_click_removes_the_stamped_icon_first(self):
        c = self.screen()
        h = self.on_engine(lambda e: first_hexes(e.doc, 1)[0])

        def two(e):
            d = e.doc
            d.place_icon([h], d.palette_icon("p_star"))
            other = next(i for p in d.all_icon_palettes() for i in p.icons if i.id != "p_star")
            d.place_icon([h], other)
            return other.id
        other = self.on_engine(two)
        r = c.request("unstamp", {"h": list(h)})
        self.assertTrue(r["ok"])
        self.assertEqual(self.on_engine(lambda e: [i.link for i in e.doc.cells[h].icons]), [other])
        self.assertEqual(self.on_engine(lambda e: e.doc.history.undo_label()), "Remove icon")

    def test_a_drop_places_freely(self):
        c = self.screen()
        h = self.on_engine(lambda e: first_hexes(e.doc, 1)[0])
        r = c.request("drop_icon", {"id": "p_star", "h": list(h), "at": [0.25, -0.1]})
        self.assertTrue(r["ok"], r)
        icon = self.on_engine(lambda e: e.doc.cells[h].icons[-1])
        self.assertAlmostEqual(icon.x, 0.25)
        self.assertAlmostEqual(icon.y, -0.1)
        self.assertEqual(self.on_engine(lambda e: e.doc.history.undo_label()), "Drop icon")

    def test_refused_in_showcase_leaves_the_map(self):
        from hexmap.modes import SHOWCASE
        c = self.screen()
        h = self.on_engine(lambda e: first_hexes(e.doc, 1)[0])
        before = self.on_engine(lambda e: e.doc.cells.get(h) and len(e.doc.cells[h].icons))

        def showcase(e):
            for s in e.screens.values():
                s.mode = SHOWCASE
        self.on_engine(showcase)
        r = c.request("stroke.begin", {"h": list(h), "tool": "stamp"})
        self.assertFalse(r["ok"])
        self.assertEqual(r.get("blocked"), "icons")
        c.request("stroke.end")
        self.assertEqual(self.on_engine(lambda e: e.doc.cells.get(h) and len(e.doc.cells[h].icons)),
                         before)

    def test_no_icon_to_stamp(self):
        c = self.screen()
        h = self.on_engine(lambda e: first_hexes(e.doc, 1)[0])

        def gone(e):
            for s in e.screens.values():
                s.stamp_icon = "gone"
        self.on_engine(gone)
        r = c.request("stroke.begin", {"h": list(h), "tool": "stamp"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "Choose an icon in the Icon Tool's strip first.")

    def test_the_map_opens_in_the_old_screen(self):
        """A map stamped by the new screen saves and opens in the old one with nothing
        lost (storage both ways)."""
        from hexmap import storage
        from hexmap.model import Document, starter_library
        c = self.screen()
        hexes = self.on_engine(lambda e: first_hexes(e.doc, 3))
        c.request("stroke.begin", {"h": list(hexes[0]), "tool": "stamp"})
        c.request("stroke.hex", {"h": list(hexes[2])})
        c.request("stroke.end")
        c.request("drop_icon", {"id": "p_star", "h": list(hexes[1]), "at": [0.3, 0.1]})
        path = os.path.join(tempfile.mkdtemp(), "m.hexmap")
        self.on_engine(lambda e: e.save(path))
        data, _notice = storage.read_map(path)
        d = Document(starter_library())
        d.load(data)
        for h in hexes:
            self.assertEqual([i.link for i in d.cells[h].icons],
                             self.on_engine(lambda e, h=h: [i.link for i in e.doc.cells[h].icons]))


WHERE = ["city", "village", "castle", "frontier outpost", "camp", "igloo", "inn",
         "trading post", "harbor", "lighthouse", "windmill", "signpost"]
WONDERS = ["temple", "ziggurat", "pyramid", "colossal statue", "beacon", "stone circle",
           "volcano", "waterfall", "geyser", "crater", "whirlpool", "oasis", "blank signpost"]
DANGER = ["evil tower", "monster", "battlefield", "shipwreck", "ruins", "graveyard", "dungeon",
          "cave", "crystal outcrop", "rune stone 1", "rune stone 2", "rune stone 3"]


def _inside_evenodd(pt, poly):
    x, y = pt
    inside = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


class Step1303MoveTest(EngineCase, unittest.TestCase):
    """13.03: Move's requests: the hex or the selection, the row's words for move, swap,
    duplicate and off the map, one undo step, the selection following, refusals."""

    def setUp(self):
        super().setUp()

        def paint(e):
            d = e.doc
            pal = d.palette("pal_terrain")
            sw = {x.name: x for x in pal.swatches}
            hexes = list(d.view_order)
            for h, name in zip(hexes[20:23], ("desert", "forest", "badlands")):
                d.set_paint(h, sw[name].fill, link=(pal.id, sw[name].id))
            return hexes
        self.hexes = self.on_engine(paint)

    def fill(self, h):
        return self.on_engine(lambda e: e.doc.effective_fill(h))

    def test_a_move_is_one_undo_step(self):
        from hexmap.hexmath import hex_neighbors
        c = self.screen()
        a = self.hexes[20]
        to = next(n for n in hex_neighbors(a) if n in self.hexes and n not in self.hexes[20:23])
        delta = [to[0] - a[0], to[1] - a[1]]
        was = self.fill(a)
        r = c.request("move.begin", {"h": list(a)})
        self.assertEqual(r["value"]["hexes"], [list(a)])
        self.assertEqual(len(r["value"]["fills"]), 1)
        plan = c.request("move.plan", {"delta": delta, "mode": "move"})["value"]
        self.assertEqual((plan["name"], plan["text"], plan["color"]), ("Move", "Move 1 hex", None))
        r = c.request("move.drop", {"delta": delta, "mode": "move"})
        self.assertEqual(r["value"]["note"], "Moved 1 hex.")
        self.assertEqual(self.fill(to), was)
        self.assertIsNone(self.fill(a))
        self.assertEqual(self.on_engine(lambda e: e.doc.history.undo_label()), "Move hexes")
        c.request("undo")
        self.assertEqual(self.fill(a), was)

    def test_swap_and_duplicate(self):
        c = self.screen()
        a, b = self.hexes[20], self.hexes[21]
        fa, fb = self.fill(a), self.fill(b)
        delta = [b[0] - a[0], b[1] - a[1]]
        c.request("move.begin", {"h": list(a)})
        plan = c.request("move.plan", {"delta": delta, "mode": "swap"})["value"]
        self.assertEqual((plan["name"], plan["color"]), ("Swap", "#ffb74d"))
        self.assertEqual(plan["text"], "Swap 1 hex with the 1 hex there")
        c.request("move.drop", {"delta": delta, "mode": "swap"})
        self.assertEqual((self.fill(a), self.fill(b)), (fb, fa))
        c.request("move.begin", {"h": list(b)})
        plan = c.request("move.plan", {"delta": [-delta[0], -delta[1]], "mode": "duplicate"})["value"]
        self.assertEqual((plan["name"], plan["color"]), ("Duplicate", "#81c784"))
        self.assertEqual(plan["text"], "Duplicate 1 hex: 1 will be overwritten")
        r = c.request("move.drop", {"delta": [-delta[0], -delta[1]], "mode": "duplicate"})
        self.assertEqual(r["value"]["note"], "Duplicated 1 hex (1 overwritten).")
        self.assertEqual((self.fill(a), self.fill(b)), (fa, fa))

    def test_the_selection_goes_with_it(self):
        c = self.screen()
        sel = [list(h) for h in self.hexes[20:23]]
        c.request("select", {"how": "set", "hexes": sel, "add": False, "anchor": sel[0]})
        r = c.request("move.begin", {"h": sel[1]})
        self.assertEqual(sorted(r["value"]["hexes"]), sorted(sel))
        # one row down: every hex lands on the map
        delta = [0, 1]
        c.request("move.plan", {"delta": delta, "mode": "move"})
        c.request("move.drop", {"delta": delta, "mode": "move"})
        got = self.on_engine(lambda e: sorted(list(h) for h in e.screens[c.screen].selection.hexes))
        self.assertEqual(got, sorted([h[0], h[1] + 1] for h in sel))
        sent = [m["selection"] for m in c.numbered if "selection" in m][-1]
        self.assertEqual(sorted(sent["hexes"]), got)

    def test_off_the_map_and_over_its_own_place(self):
        c = self.screen()
        a = self.hexes[0]
        c.request("move.begin", {"h": list(a)})
        plan = c.request("move.plan", {"delta": [-40, 0], "mode": "move"})["value"]
        self.assertEqual((plan["name"], plan["color"], plan["outside"]),
                         ("Can't drop here", "#ff8a80", True))
        self.assertEqual(plan["text"], "1 hex would land off the map")
        r = c.request("move.drop", {"delta": [-40, 0], "mode": "move"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "Can't drop here: 1 hex would land off the map.")
        c.request("move.begin", {"h": list(a)})
        plan = c.request("move.plan", {"delta": [0, 0], "mode": "move"})["value"]
        self.assertEqual(plan["text"], "1 hex over their own place: nothing moves")
        undo = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        r = c.request("move.drop", {"delta": [0, 0], "mode": "move"})
        self.assertTrue(r["ok"])
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), undo)

    def test_refused_where_the_mode_doesnt_allow_it(self):
        from hexmap.modes import SHOWCASE
        c = self.screen()

        def showcase(e):
            for x in e.screens.values():
                x.mode = SHOWCASE
        self.on_engine(showcase)
        r = c.request("move.begin", {"h": list(self.hexes[20])})
        self.assertFalse(r["ok"])
        self.assertEqual(r.get("blocked"), "move")

    def test_the_words_are_the_old_screens(self):
        from hexmap.ui import move_tool
        c = self.screen()
        self.assertEqual(c.numbered[0]["moveIdle"], move_tool.IDLE_TEXT)
        self.assertEqual(move_tool.MODES["swap"][:2], ("Swap", "#ffb74d"))


class Step1302LandmarksTest(unittest.TestCase):
    """13.02: the landmark icons: the three files whole, even-odd fills, the three
    palettes, their tags (the starter library, and the user's library once), their
    color, pointy-top and flat-top, the old screen's drawing, older builds."""

    def test_the_files_load_whole(self):
        import json
        from hexmap import patterns
        names = []
        for fname, want in zip(patterns.LANDMARK_FILES, (WHERE, WONDERS, DANGER)):
            with open(os.path.join(patterns.LANDMARK_HERE, fname), encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual([v["name"] for v in data["icons"].values()], want)
            for key, v in data["icons"].items():
                p = patterns.PATTERNS["landmark/" + key]
                self.assertTrue(p.marks, key)
                self.assertEqual(p.share, 3.6 / 200)   # every line the same width
                self.assertEqual(p.group, "landmark")
                n_lines = sum(len(patterns.parse_path(m if isinstance(m, str) else m[0]))
                              for m in v["marks"] if isinstance(m, str) or not m[1])
                self.assertEqual(sum(1 for m in p.marks if not m.filled), n_lines, key)
                self.assertEqual(sum(1 for m in p.marks if m.filled),
                                 sum(1 for m in v["marks"] if isinstance(m, list) and m[1]), key)
            names += want
        self.assertEqual(len(names), 37)
        self.assertEqual(len(set(names)), 37)

    def test_filled_shapes_keep_their_holes(self):
        """A filled shape is one even-odd polygon: a hole stays open."""
        from hexmap import patterns
        marks = patterns._landmark_marks([["M-50 -50 L50 -50 L50 50 L-50 50 Z "
                                           "M-20 -20 L20 -20 L20 20 L-20 20 Z", 1, "note"],
                                          ["M0 0 L10 10", 0, "fine"], "M1 1 L2 2"])
        filled = [m for m in marks if m.filled]
        self.assertEqual(len(filled), 1)
        self.assertTrue(filled[0].evenodd)
        poly = list(filled[0].points)
        self.assertTrue(_inside_evenodd((-0.35, 0.0), poly))   # the ring
        self.assertFalse(_inside_evenodd((0.0, 0.0), poly))    # the hole
        self.assertEqual(sum(1 for m in marks if not m.filled), 2)
        # The waterfall's shape with three subpaths is one polygon too.
        w = patterns.PATTERNS["landmark/waterfall"]
        self.assertEqual(sum(1 for m in w.marks if m.filled), 2)
        self.assertTrue(all(m.evenodd for m in w.marks if m.filled))

    def test_three_palettes_after_the_patterns(self):
        from hexmap.icon_palettes import BUILTIN_ICON_PALETTES
        from hexmap.icons import PATTERN
        names = [p.name for p in BUILTIN_ICON_PALETTES]
        i = names.index("Underground Patterns")
        self.assertEqual(names[i + 1:], ["Where People Live", "Wonders & Monuments",
                                         "Danger & Mystery"])
        for pal, want in zip(BUILTIN_ICON_PALETTES[i + 1:], (WHERE, WONDERS, DANGER)):
            self.assertTrue(pal.builtin)
            self.assertEqual([icon.name for icon in pal.icons], want)
            for icon in pal.icons:
                self.assertEqual(icon.shape, PATTERN)
                self.assertTrue(icon.pattern.startswith("landmark/"))
                self.assertEqual(icon.fill, "#1a1a1a")   # its own color
                self.assertEqual(icon.side, "darker")
                self.assertEqual(icon.scale, 1.0)

    def test_each_carries_its_tag(self):
        from hexmap.model import Document, starter_library
        doc = Document(starter_library())
        root = doc.tags["t_landmark"]
        self.assertEqual((root.name, root.parent), ("landmark", None))
        kids = sorted((t for t in doc.tags.values() if t.parent == "t_landmark"),
                      key=lambda t: t.position)
        self.assertEqual([t.name for t in kids], WHERE + WONDERS + DANGER)
        self.assertTrue(all(t.icon is None and t.color is None for t in kids))   # no look
        castle = doc.palette_icon("p_landmark_castle")
        got = [(doc.tags[doc.tags[t].parent].name, doc.tags[t].name)
               for t in doc.carried_tags(castle)]
        self.assertEqual(got, [("landmark", "castle")])
        h = next(iter(doc.view_order))
        doc.place_icon([h], doc.palette_icon("p_landmark_rune_stone_1"))
        self.assertIn("t_landmark_rune_stone_1", doc.icon_tags(h))

    def test_the_users_library_gets_them_once(self):
        from hexmap.library_update import LANDMARKS, run_updates
        from hexmap.model import Tag, starter_library
        def before_stage13():
            return [t for t in starter_library()
                    if t.id != "t_landmark" and t.parent != "t_landmark"]
        old = before_stage13()
        tmp = tempfile.mkdtemp()
        lib = os.path.join(tmp, "tag_library.json")
        with open(lib, "w") as f:
            f.write("{}")
        done = ["stage7-starter-tags", "stage7-elevations", "stage9-terrain-tags",
                "stage11-water", "stage11-patterns"]
        tags, ran = run_updates(old, done, lib)
        self.assertEqual(ran, [LANDMARKS])
        self.assertTrue(os.path.exists(os.path.join(tmp, "tag_library.before-stage13.json")))
        kids = [t for t in tags if t.parent == "t_landmark"]
        self.assertEqual([t.name for t in sorted(kids, key=lambda t: t.position)],
                         WHERE + WONDERS + DANGER)
        # Once: run again, nothing more.
        again, ran = run_updates(tags, done + ran, lib)
        self.assertEqual(ran, [])
        self.assertEqual(len(again), len(tags))
        # A library with its own "landmark" > "castle": used, not doubled.
        mine = before_stage13() + [Tag("t_mine", "Landmark", None),
                                   Tag("t_my_castle", "Castle", "t_mine")]
        tags, _ran = run_updates(mine, done, lib)
        self.assertFalse(any(t.id == "t_landmark" for t in tags))
        under = [t for t in tags if t.parent == "t_mine"]
        self.assertEqual(len(under), 37)
        self.assertEqual(sum(1 for t in under if t.name.lower() == "castle"), 1)
        # and the castle icon carries the user's own castle tag.
        from hexmap.model import Document
        doc = Document(tags)
        self.assertEqual(doc.carried_tags(doc.palette_icon("p_landmark_castle")), ("t_my_castle",))

    def test_pointy_and_flat(self):
        from hexmap import patterns
        from hexmap.model import Document, starter_library
        icon = Document(starter_library()).palette_icon("p_landmark_temple")
        pointy = patterns.placed(icon, True)
        flat = patterns.placed(icon, False)
        a, b = pointy[0].points[0], flat[0].points[0]
        t = math.radians(30)
        self.assertAlmostEqual(b[0], a[0] * math.cos(t) - a[1] * math.sin(t))
        self.assertAlmostEqual(b[1], a[0] * math.sin(t) + a[1] * math.cos(t))
        # Every mark inside the map hex at size 1, on both.
        for marks in (pointy, flat):
            for m in marks:
                for x, y in m.points:
                    self.assertLess(math.hypot(x, y), 1.0)

    def test_the_line_width_scales_and_keeps_a_pixel(self):
        from hexmap import patterns
        from hexmap.model import Document, starter_library
        icon = Document(starter_library()).palette_icon("p_landmark_city").copy()
        self.assertAlmostEqual(patterns.line_width(icon, 100.0), 1.8)
        icon.scale = 2.0
        self.assertAlmostEqual(patterns.line_width(icon, 100.0), 3.6)
        self.assertEqual(patterns.line_width(icon, 5.0), 1.0)   # never under a pixel

    def test_the_color_is_its_own(self):
        from hexmap.render import pattern_color
        from hexmap.model import Document, starter_library
        icon = Document(starter_library()).palette_icon("p_landmark_cave").placed_copy()
        self.assertEqual(pattern_color(icon, "#2e7d32"), "#1a1a1a")
        icon.fill = None   # Worked out (darker), as the icon editor offers
        self.assertNotEqual(pattern_color(icon, "#2e7d32"), "#1a1a1a")

    def test_the_screens_get_them(self):
        """The new screen's icon description: its marks, 3.6 of 200 wide, even-odd
        shapes marked 2; the old screen's menus and strips show it on a light hex."""
        from hexmap import looks, patterns
        from hexmap.model import Document, starter_library
        icon = Document(starter_library()).palette_icon("p_landmark_waterfall")
        d = looks.icon_def(icon, True)
        self.assertEqual(d["k"], "p")
        self.assertAlmostEqual(d["w"], 0.018)
        self.assertEqual(d["f"], "#1a1a1a")
        self.assertEqual(sorted({m[2] for m in d["m"]}), [0, 2])
        self.assertEqual(patterns.swatch_color(icon.pattern), patterns.LANDMARK_CHIP)

    def test_older_builds_keep_them(self):
        """Written as an empty text icon with the pattern's key: a build that doesn't know
        the key (Stage 12 and before) reads it back and writes it out unchanged."""
        from hexmap import patterns
        from hexmap.icons import Icon
        from hexmap.model import Document, starter_library
        icon = Document(starter_library()).palette_icon("p_landmark_inn").placed_copy()
        d = icon.to_dict()
        self.assertEqual((d["shape"], d["text"], d["pattern"]), ("text", "", "landmark/inn"))
        saved = patterns.PATTERNS.pop("landmark/inn")
        try:   # a build without the landmarks
            back = Icon.from_dict(d)
            self.assertEqual(back.to_dict(), d)
        finally:
            patterns.PATTERNS["landmark/inn"] = saved


class Step1302OldScreenTest(unittest.TestCase):
    """13.02: the old screen draws landmarks with its own pattern drawing: Pillow's
    picture (the map, Showcase, export) with the hole of an even-odd shape open, and
    canvas items without Pillow."""

    def landmark(self, key):
        from hexmap.model import Document, starter_library
        return Document(starter_library()).palette_icon(key).placed_copy()

    def test_the_picture(self):
        from hexmap import deps
        if not deps.pillow_available():
            self.skipTest("needs Pillow")
        from hexmap.pattern_render import picture
        icon = self.landmark("p_landmark_dark_tower")
        pic = picture(icon, 100.0, True, 0.985, "#1a1a1a")
        self.assertEqual(pic.getpixel((pic.width // 2, pic.height // 2 - 40))[3], 255)  # the tower
        # The door: inside the tower's outline, left open by its even-odd fill... the
        # evil tower's door is cut into its outline, so the middle of the door is clear.
        cx, cy = pic.width // 2, pic.height // 2
        self.assertLess(pic.getpixel((cx, cy + 43))[3], 128)

    def test_canvas_items_without_pillow(self):
        try:
            import tkinter as tk
            root = tk.Tk()
        except Exception as exc:   # no display
            self.skipTest(f"needs a display: {exc}")
        try:
            from hexmap import pattern_draw
            canvas = tk.Canvas(root, width=200, height=200)
            saved = pattern_draw._pillow
            pattern_draw._pillow = False
            try:
                items = pattern_draw.draw_pattern(canvas, self.landmark("p_landmark_cave"),
                                                  100, 100, 80.0, True, "#1a1a1a", "#e0c27a", ())
            finally:
                pattern_draw._pillow = saved
            self.assertTrue(items)
            kinds = {canvas.type(i) for i in items}
            self.assertEqual(kinds, {"line", "polygon"})   # the cave mouth is filled
            widths = {round(float(canvas.itemcget(i, "width")), 6) for i in items
                      if canvas.type(i) == "line"}
            self.assertEqual(widths, {round(0.018 * 80.0, 6)})
        finally:
            root.destroy()


def a_row(doc, n, skip=1):
    """n hexes of the map in a row (one r, q going up), away from the map's edge."""
    rows = {}
    for q, r in doc.view_order:
        rows.setdefault(r, []).append(q)
    r = sorted(rows)[len(rows) // 2]
    qs = sorted(rows[r])[skip:skip + n]
    return [(q, r) for q in qs]


class Step1304RouteToolTest(EngineCase, unittest.TestCase):
    """13.04: the Route Tool's requests: its options row (palettes, styles, chips, the
    placement switch), drawing (one undo step), extending, joining, Esc, Between and
    Through, the route under the pointer, the right-click menu, refusals."""

    SIZE = 40.0

    def xy(self, h, dx=0.0, dy=0.0):
        from hexmap.hexmath import hex_to_pixel
        x, y = hex_to_pixel(h[0], h[1], self.SIZE, self.doc.pointy)
        return {"x": x + dx, "y": y + dy, "size": self.SIZE}

    def draw(self, c, hexes, kind="through"):
        c.request("route_kind", {"kind": kind})
        r = c.request("route.begin", self.xy(hexes[0]))
        self.assertTrue(r["ok"], r)
        for h in hexes[1:]:
            a = self.xy(h)
            r = c.request("route.drag", {"x": a["x"], "y": a["y"]})
        return c.request("route.end")

    def paths(self):
        return self.on_engine(lambda e: {pid: (p.kind, list(p.points), p.style, p.name)
                                         for pid, p in e.doc.paths.items()})

    def test_the_options_row(self):
        from hexmap import route_hits
        from hexmap.paths import BETWEEN, THROUGH
        c = self.screen()
        strip = c.numbered[0]["routeStrip"]
        doc = self.doc
        self.assertEqual(strip["palettes"], self.on_engine(
            lambda e: [[p.id, p.name] for p in e.doc.all_route_palettes()]))
        pal = self.on_engine(lambda e: e.doc.route_palette(strip["active"]))
        self.assertEqual([s["id"] for s in strip["styles"]], [st.id for st in pal.styles])
        self.assertEqual(strip["style"], "ps_river")
        self.assertEqual(strip["kind"], doc.path_style("ps_river").placement)
        self.assertEqual(strip["kinds"], [[BETWEEN, "Between hexes", route_hits.KIND_TIPS[BETWEEN]],
                                          [THROUGH, "Through hexes", route_hits.KIND_TIPS[THROUGH]]])
        river = next(s for s in strip["styles"] if s["id"] == "ps_river")
        self.assertEqual(river["text"], self.on_engine(
            lambda e: route_hits.style_text(e.doc, e.doc.path_style("ps_river"))))
        # Each chip: a short line in the style (its border first, if it has one), in a
        # chip 36 x 24 px.
        self.assertTrue(river["chip"])
        for flat, w, color, dash, ends, band in river["chip"]:
            self.assertTrue(all(0 <= v <= 36 for v in flat[0::2]))
            self.assertTrue(all(0 <= v <= 24 for v in flat[1::2]))
        self.assertEqual(river["chip"][-1][2], doc.path_style("ps_river").color)

    def test_style_palette_and_placement(self):
        c = self.screen()
        strip = c.numbered[0]["routeStrip"]
        other = next(s for s in strip["styles"] if s["id"] != strip["style"])
        c.request("route_style", {"id": other["id"]})
        got = [m["routeStrip"] for m in c.numbered if "routeStrip" in m][-1]
        self.assertEqual(got["style"], other["id"])
        self.assertEqual(got["kind"], other["placement"])
        self.assertEqual(self.on_engine(lambda e: e.settings.get("path_style")), other["id"])
        # Between or Through for the next route only (the style keeps its own).
        flip = "between" if got["kind"] == "through" else "through"
        c.request("route_kind", {"kind": flip})
        got = [m["routeStrip"] for m in c.numbered if "routeStrip" in m][-1]
        self.assertEqual(got["kind"], flip)
        # Another palette: its style of the same name, else its first.
        pals = [p for p in strip["palettes"] if p[0] != strip["active"]]
        if pals:
            c.request("route_palette", {"id": pals[0][0]})
            got = [m["routeStrip"] for m in c.numbered if "routeStrip" in m][-1]
            self.assertEqual(got["active"], pals[0][0])
            self.assertIn(got["style"], [s["id"] for s in got["styles"]])
        r = c.request("route_style", {"id": "nope"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "That route style isn't here.")

    def test_drawing_a_route_is_one_undo_step(self):
        c = self.screen()
        c.request("routes", {"size": self.SIZE})   # the screen's routes at its zoom
        row = a_row(self.doc, 4)
        before = self.paths()
        undo = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        c.request("route_kind", {"kind": "through"})
        r = c.request("route.begin", dict(self.xy(row[0])))
        d = r["value"]
        self.assertEqual(d["n"], 1)
        self.assertEqual(d["strokes"], [])
        a = self.xy(row[0])
        self.assertEqual(d["last"], [round(a["x"], 2), round(a["y"], 2)])
        for h in row[1:]:
            a = self.xy(h)
            d = c.request("route.drag", {"x": a["x"], "y": a["y"]})["value"]
        self.assertEqual(d["n"], 4)
        self.assertTrue(d["strokes"])
        r = c.request("route.end")
        pid = r["value"]["id"]
        self.assertEqual(r["value"]["note"], "Draw route: River")
        self.assertEqual(r["value"]["ms"], 2500)
        after = self.paths()
        self.assertEqual(set(after) - set(before), {pid})
        self.assertEqual(after[pid][:3], ("through", [tuple(h) for h in row], "ps_river"))
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), undo + 1)
        self.assertEqual(self.on_engine(lambda e: e.doc.history.undo_label()), "Draw route")
        # The routes on screen follow.
        self.assertEqual(len([u for u in [m for m in c.numbered if m.get("routes")][-1]["routes"]["units"]]), 1)
        c.request("undo")
        self.assertEqual(self.paths(), before)

    def test_going_back_takes_points_off(self):
        c = self.screen()
        row = a_row(self.doc, 4)
        c.request("route_kind", {"kind": "through"})
        c.request("route.begin", self.xy(row[0]))
        a = self.xy(row[3])
        self.assertEqual(c.request("route.drag", {"x": a["x"], "y": a["y"]})["value"]["n"], 4)
        a = self.xy(row[1])
        self.assertEqual(c.request("route.drag", {"x": a["x"], "y": a["y"]})["value"]["n"], 2)

    def test_extending_and_joining(self):
        c = self.screen()
        row = a_row(self.doc, 9)
        pid = self.draw(c, row[:3])["value"]["id"]
        # Start on its end: the route grows, in its own style.
        c.request("route_style", {"id": "ps_road"})
        r = self.draw(c, row[2:5])
        self.assertEqual(r["value"]["id"], pid)
        self.assertEqual(r["value"]["note"], "Extend route: River")
        self.assertEqual(self.paths()[pid][1], [tuple(h) for h in row[:5]])
        # Another route further on; then one from this one's end to that one's: joined.
        other = self.draw(c, row[6:9])["value"]["id"]
        n = len(self.paths())
        r = self.draw(c, row[4:7])
        self.assertEqual(r["value"]["note"].split(":")[0], "Join routes")
        paths = self.paths()
        self.assertEqual(len(paths), n - 1)
        joined = paths[r["value"]["id"]]
        self.assertEqual(sorted(joined[1]), sorted(tuple(h) for h in row))
        self.assertIn(r["value"]["id"], (pid, other))

    def test_esc_cancels(self):
        c = self.screen()
        row = a_row(self.doc, 3)
        before = self.paths()
        c.request("route.begin", self.xy(row[0]))
        a = self.xy(row[2])
        c.request("route.drag", {"x": a["x"], "y": a["y"]})
        c.request("route.cancel")
        self.assertIsNone(c.request("route.end").get("value"))
        self.assertEqual(self.paths(), before)
        # A press without a drag draws nothing either.
        c.request("route.begin", self.xy(row[0]))
        self.assertIsNone(c.request("route.end").get("value"))
        self.assertEqual(self.paths(), before)

    def test_between_runs_corner_to_corner(self):
        from hexmap.paths import corner_hexes
        c = self.screen()
        row = a_row(self.doc, 4)
        r = self.draw(c, row, kind="between")
        p = self.paths()[r["value"]["id"]]
        self.assertEqual(p[0], "between")
        self.assertGreaterEqual(len(p[1]), 2)
        for corner in p[1]:
            self.assertEqual(len(corner_hexes(corner)), 3)

    def test_the_route_under_the_pointer(self):
        c = self.screen()
        row = a_row(self.doc, 4)
        pid = self.draw(c, row)["value"]["id"]
        # On the line, and a quarter of a hex off its edge: that route, its line as drawn.
        mid = self.xy(row[1], dx=self.SIZE * 0.5)
        got = c.request("route.at", mid)["value"]
        self.assertEqual(got["id"], pid)
        a, b = self.xy(row[0]), self.xy(row[3])
        self.assertAlmostEqual(got["line"][0], a["x"], delta=1)
        self.assertAlmostEqual(got["line"][-2], b["x"], delta=1)
        from hexmap.path_draw import widths
        w, border = widths(self.doc.path_style("ps_river"), self.SIZE)
        self.assertAlmostEqual(got["w"], max(w, border), places=2)
        edge = got["w"] / 2
        off = 0.25 * self.SIZE
        flat = not self.doc.pointy
        # straight across the row's line (pointy: rows are horizontal; flat: zig-zag)
        if not flat:
            near = self.xy(row[1], dx=self.SIZE * 0.5, dy=edge + off - 1)
            far = self.xy(row[1], dx=self.SIZE * 0.5, dy=edge + off + 3)
            self.assertEqual(c.request("route.at", near)["value"]["id"], pid)
            self.assertIsNone(c.request("route.at", far).get("value"))
        self.assertIsNone(c.request("route.at", self.xy(a_row(self.doc, 1, skip=1)[0], dy=self.SIZE * 3)).get("value"))

    def test_the_lit_line_grows_with_the_size(self):
        c = self.screen()
        row = a_row(self.doc, 3)
        self.draw(c, row)
        a = self.xy(row[1])
        small = c.request("route.at", a)["value"]
        big = c.request("route.at", {"x": a["x"] * 2, "y": a["y"] * 2, "size": self.SIZE * 2})["value"]
        self.assertAlmostEqual(big["line"][0], small["line"][0] * 2, delta=0.1)
        self.assertAlmostEqual(big["w"], small["w"] * 2, delta=0.1)

    def test_the_menu_rename_and_restyle(self):
        c = self.screen()
        row = a_row(self.doc, 3)
        pid = self.draw(c, row)["value"]["id"]
        m = c.request("route.menu", self.xy(row[1]))["value"]
        self.assertEqual((m["id"], m["label"], m["name"], m["style"], m["allowed"]),
                         (pid, "River", "", "ps_river", True))
        self.assertEqual([p[0] for p in m["palettes"]], self.on_engine(
            lambda e: [p.id for p in e.doc.all_route_palettes()]))
        self.assertIsNone(c.request("route.menu", self.xy(row[1], dy=self.SIZE * 3)).get("value"))
        c.request("route.rename", {"id": pid, "name": "Silverrun"})
        self.assertEqual(self.paths()[pid][3], "Silverrun")
        self.assertEqual(c.request("route.menu", {"id": pid})["value"]["label"], "Silverrun (River)")
        c.request("route.rename", {"id": pid, "name": ""})
        self.assertEqual(self.paths()[pid][3], "")
        c.request("route.restyle", {"id": pid, "style": "ps_road"})
        self.assertEqual(self.paths()[pid][2], "ps_road")
        c.request("undo")
        self.assertEqual(self.paths()[pid][2], "ps_river")
        r = c.request("route.rename", {"id": "nope", "name": "x"})
        self.assertEqual(r["error"], "That route isn't here.")

    def test_refused_where_the_mode_doesnt_allow_it(self):
        from hexmap.modes import SHOWCASE
        c = self.screen()
        row = a_row(self.doc, 3)
        pid = self.draw(c, row)["value"]["id"]

        def showcase(e):
            for x in e.screens.values():
                x.mode = SHOWCASE
        self.on_engine(showcase)
        r = c.request("route.begin", self.xy(row[0]))
        self.assertFalse(r["ok"])
        self.assertEqual(r.get("blocked"), "paths")
        self.assertFalse(c.request("route.menu", {"id": pid})["value"]["allowed"])
        # The light still shows where the route is.
        self.assertEqual(c.request("route.at", self.xy(row[1]))["value"]["id"], pid)


class Step1305EraseTest(EngineCase, unittest.TestCase):
    """13.05: Erase's requests: its row (four chips, the modes by the keys held), each row
    of the Erase table as one undo step, Make inherited icons permanent?, Alt's route
    click and drag, refusals."""

    SIZE = 40.0

    def keys(self, combo):
        return {"ctrl": "c" in combo, "alt": "a" in combo, "shift": "s" in combo}

    def full_hex(self):
        """A hex with paint (a swatch whose tag brings an icon), an icon of its own, a hand
        tag, a name, and a route through it; and a hex beside it, the same."""
        from hexmap.icons import Icon

        def run(e):
            d = e.doc
            row = a_row(d, 4)
            mountain = next(sw for sw in d.palette("pal_terrain").swatches if sw.name == "mountain")
            mountain.icons = [Icon(shape="circle", name="cairn")]
            for h in row[1:3]:
                d.set_paint(h, mountain.fill, link=("pal_terrain", mountain.id))
                d.assign_tag([h], "t_village")
                d.place_icon([h], d.palette_icon("p_star"))
                d.set_name([h], "Here")
            pid = d.draw_path("through", row, "ps_road")
            d.seal_history()
            return row, pid
        return self.on_engine(run)

    def state(self, h):
        def run(e):
            d = e.doc
            c = d.cells.get(h)
            return {"paint": c.paint if c else None,
                    "own": len(c.icons) if c else 0,
                    "shown": [i.label() for i, _src in d.shown_icons(h)],
                    "village": "t_village" in d.all_tags(h),
                    "name": c.name if c else "",
                    "routes": len(d.paths)}
        return self.on_engine(run)

    def erase(self, c, h, combo, more=()):
        r = c.request("stroke.begin", {"h": list(h), "tool": "erase", "keys": self.keys(combo)})
        for x in more:
            c.request("stroke.hex", {"h": list(x)})
        c.request("stroke.end")
        return r

    def undo_label(self):
        return self.on_engine(lambda e: e.doc.next_undo().label if e.doc.next_undo() else None)

    def test_the_row(self):
        from hexmap.colors import ERASE, HOVER
        from hexmap.tool_words import KEEP_TEXT, KEYS, TIPS
        c = self.screen()
        row = c.numbered[0]["eraseRow"]
        self.assertEqual([n for n, _t in row["chips"]], ["Paint", "Icons", "Routes", "& everything else"])
        tips = dict(row["chips"])
        # The Tags chip's words about tags are in "& everything else"'s tooltip now.
        self.assertIn("The tags added to it by hand", tips["& everything else"])
        self.assertIn("Tags a color, icon or route brings go with it", tips["& everything else"])
        self.assertIn("Name and notes, fields, the attachment",
                      tips["& everything else"].replace("name and notes", "Name and notes"))
        self.assertEqual((tips["Paint"], tips["Icons"], tips["Routes"]),
                         (TIPS["Paint"], TIPS["Icons"], TIPS["Routes"]))
        self.assertEqual((row["keys"], row["keepText"], row["keep"]), (KEYS, KEEP_TEXT, True))
        m = row["modes"]
        self.assertEqual({k: (v["lit"], v["label"], v["outline"]) for k, v in m.items()}, {
            "000": (["Paint"], "Erase", ERASE), "100": (["Paint"], "Erase", ERASE),
            "001": (["Icons"], "Erase icons", "#ffb74d"), "101": (["Icons"], "Erase icons", "#ffb74d"),
            "010": (["Routes"], "Delete route", None), "011": (["Routes"], "Delete route", None),
            "110": (["Paint", "Icons"], "Erase paint and icons", "#ff5252"),
            "111": (["Paint", "Icons", "Routes", "& everything else"], "Erase everything", HOVER)})
        self.assertTrue(m["010"]["routes"])
        self.assertEqual((m["010"]["color"], m["010"]["ink"]), (ERASE, "#15171c"))
        self.assertEqual(row["erase"], ERASE)

    def test_each_row_of_the_table(self):
        c = self.screen()
        row, pid = self.full_hex()
        a, b = row[1], row[2]
        full = {"paint": self.state(a)["paint"], "own": 1, "shown": ["mountain", "cairn", "Star"],
                "village": True, "name": "Here", "routes": 1}
        self.assertEqual({k: v for k, v in self.state(a).items() if k != "shown"},
                         {k: v for k, v in full.items() if k != "shown"})
        # Nothing held (Ctrl alone the same): the paint, with what its color brings.
        for combo in ("", "c"):
            self.erase(c, a, combo)
            got = self.state(a)
            self.assertEqual((got["paint"], got["own"], got["village"], got["routes"]),
                             (None, 1, True, 1), combo)
            self.assertEqual(self.undo_label(), "Erase")
            c.request("undo")
        # Shift (Shift+Ctrl the same): its own icons; inherited ones stay (the box ticked).
        for combo in ("s", "cs"):
            self.erase(c, a, combo)
            got = self.state(a)
            self.assertEqual((got["own"], got["shown"], got["paint"] is not None), (0, ["mountain", "cairn"], True))
            self.assertEqual(self.undo_label(), "Erase icons")
            c.request("undo")
        # Ctrl+Alt: paint and icons; the hand tag, name and route stay.
        self.erase(c, a, "ca")
        got = self.state(a)
        self.assertEqual((got["paint"], got["own"], got["village"], got["name"], got["routes"]),
                         (None, 0, True, "Here", 1))
        self.assertEqual(self.undo_label(), "Erase paint and icons")
        c.request("undo")
        # Ctrl+Shift+Alt: everything, hand tags included, and the route touching it.
        self.erase(c, a, "csa")
        got = self.state(a)
        self.assertEqual((got["paint"], got["own"], got["village"], got["name"], got["routes"]),
                         (None, 0, False, "", 0))
        self.assertEqual(self.undo_label(), "Erase everything")
        c.request("undo")
        self.assertEqual(self.state(a)["routes"], 1)
        self.assertEqual(self.state(b)["name"], "Here")
        # Alt alone isn't a stroke: it's the route gesture.
        r = c.request("stroke.begin", {"h": list(a), "tool": "erase", "keys": self.keys("a")})
        self.assertFalse(r["ok"])

    def test_a_drag_is_one_undo_step(self):
        c = self.screen()
        row, _pid = self.full_hex()
        undo = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        self.erase(c, row[1], "", more=[row[2], row[3]])
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), undo + 1)
        self.assertEqual((self.state(row[1])["paint"], self.state(row[2])["paint"]), (None, None))
        c.request("undo")
        self.assertIsNotNone(self.state(row[2])["paint"])

    def test_make_inherited_icons_permanent(self):
        c = self.screen()
        row, _pid = self.full_hex()
        self.assertTrue(self.on_engine(lambda e: e.settings.get("keep_inherited_icons")))
        c.request("erase_keep", {"on": False})
        self.assertFalse(self.on_engine(lambda e: e.settings.get("keep_inherited_icons")))
        got = [m["eraseRow"] for m in c.numbered if "eraseRow" in m][-1]
        self.assertFalse(got["keep"])
        self.assertTrue(got["modes"]["001"]["icons"])
        # Unticked, Shift also takes the icons the hex inherits, on that hex only.
        self.erase(c, row[1], "s")
        self.assertEqual(self.state(row[1])["shown"], [])
        self.assertEqual(self.state(row[2])["shown"], ["mountain", "cairn", "Star"])
        self.assertTrue(self.state(row[1])["village"])
        c.request("erase_keep", {"on": True})
        self.assertTrue([m["eraseRow"] for m in c.numbered if "eraseRow" in m][-1]["keep"])

    def test_alt_click_deletes_a_route_whole(self):
        from hexmap.hexmath import hex_to_pixel
        c = self.screen()
        row, pid = self.full_hex()
        x, y = hex_to_pixel(row[1][0], row[1][1], self.SIZE, self.doc.pointy)
        x += self.SIZE * 0.5
        # Away from it: nothing goes.
        c.request("route.erase.begin", {"x": x, "y": y + self.SIZE * 3, "size": self.SIZE})
        r = c.request("route.erase.end")
        self.assertEqual(r["value"], {"note": "No route under the pointer", "ms": 2500})
        c.request("route.erase.begin", {"x": x, "y": y + 2, "size": self.SIZE})
        self.assertIsNone(c.request("route.erase.drag", {"x": x + 2, "y": y + 2}).get("value"))
        r = c.request("route.erase.end")
        self.assertEqual(r["value"], {"note": "Delete route: Road", "ms": 2500})
        self.assertNotIn(pid, self.paths())
        self.assertIsNotNone(self.state(row[1])["paint"], "hexes stay")
        self.assertEqual(self.undo_label(), "Delete route")
        c.request("undo")
        self.assertIn(pid, self.paths())

    def test_alt_drag_erases_the_sections_crossed(self):
        from hexmap.hexmath import hex_to_pixel
        c = self.screen()
        row, pid = self.full_hex()
        before = self.paths()[pid]
        # Across the line between the 2nd and 3rd hexes: that section goes, the route
        # splits in two.
        ax, ay = hex_to_pixel(row[1][0], row[1][1], self.SIZE, self.doc.pointy)
        bx, by = hex_to_pixel(row[2][0], row[2][1], self.SIZE, self.doc.pointy)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        nx, ny = -(by - ay), (bx - ax)
        d = (nx * nx + ny * ny) ** 0.5
        nx, ny = nx / d, ny / d
        c.request("route.erase.begin", {"x": mx + nx * 30, "y": my + ny * 30, "size": self.SIZE})
        got = c.request("route.erase.drag", {"x": mx, "y": my})["value"]
        self.assertTrue(got["dragging"])
        self.assertEqual(len(got["strokes"]), 1)
        flat, w, color = got["strokes"][0][:3]
        self.assertEqual(color, "#ff8a80")
        self.assertEqual([round(v) for v in flat], [round(ax), round(ay), round(bx), round(by)])
        c.request("route.erase.drag", {"x": mx - nx * 30, "y": my - ny * 30})
        r = c.request("route.erase.end")
        self.assertEqual(r["value"], {"note": "Erase route sections", "ms": 2000})
        paths = self.paths()
        self.assertEqual(sorted(len(p[1]) for p in paths.values()), [2, 2])
        self.assertEqual(self.undo_label(), "Erase route sections")
        c.request("undo")
        self.assertEqual(self.paths()[pid], before)
        # Esc: nothing goes.
        c.request("route.erase.begin", {"x": mx + nx * 30, "y": my + ny * 30, "size": self.SIZE})
        c.request("route.erase.drag", {"x": mx - nx * 30, "y": my - ny * 30})
        c.request("route.erase.cancel")
        self.assertIsNone(c.request("route.erase.end").get("value"))
        self.assertEqual(self.paths()[pid], before)

    def paths(self):
        return self.on_engine(lambda e: {i: (p.kind, list(p.points), p.style, p.name)
                                         for i, p in e.doc.paths.items()})

    def test_refused_where_the_mode_doesnt_allow_it(self):
        from hexmap.modes import SHOWCASE
        c = self.screen()
        row, pid = self.full_hex()

        def showcase(e):
            for x in e.screens.values():
                x.mode = SHOWCASE
        self.on_engine(showcase)
        r = self.erase(c, row[1], "")
        self.assertFalse(r["ok"])
        self.assertEqual(r.get("blocked"), "paint")
        self.assertIsNotNone(self.state(row[1])["paint"])
        r = c.request("route.erase.begin", {"x": 0, "y": 0, "size": self.SIZE})
        self.assertEqual(r.get("blocked"), "paths")
        self.assertIn(pid, self.paths())


class Step1306PortalToolTest(EngineCase, unittest.TestCase):
    """13.06: the Portal Tool's requests: its row (Two-way / One-way, the marker chip),
    two clicks on one Level and across Levels, the refusals, Esc, the marker window's
    look and the default marker kept in the settings, refusals by the mode."""

    def link(self, a, b):
        def run(e):
            d = e.doc
            got = d.link_between(a, b)
            return None if got is None else (got.way, got.shape, got.color)
        return self.on_engine(run)

    def layer(self):
        return self.on_engine(lambda e: e.doc.sheet.layer)

    def rows(self, c):
        return [m["portalRow"] for m in c.numbered if "portalRow" in m]

    def test_the_row(self):
        from hexmap.tool_words import MARKER_DEFAULT_TITLE, MARKER_TIP, MARKER_WORDS, WAY_TIPS
        c = self.screen()
        row = c.numbered[0]["portalRow"]
        self.assertEqual(row["ways"], [["Two-way", False, WAY_TIPS[False]], ["One-way", True, WAY_TIPS[True]]])
        self.assertFalse(row["oneWay"])
        self.assertEqual((row["markerLabel"], row["markerTip"]), ("Marker", MARKER_TIP))
        self.assertEqual(row["marker"], {"shape": "circle", "color": "#4fc3f7", "random": True})
        self.assertEqual(len(row["chip"]), 3, "random hues: three markers")
        icons = c.numbered[0]["icons"]
        self.assertTrue(all(i in icons for i in row["chip"]))
        self.assertIsNone(row["start"])
        w = row["window"]
        self.assertEqual((w["title"], w["words"]), (MARKER_DEFAULT_TITLE, MARKER_WORDS))
        self.assertNotIn("text", [k for k, _l in w["shapes"]])
        self.assertEqual(w["shapes"][0], ["circle", "Circle"])
        c.request("link_way", {"one_way": True})
        self.assertTrue(self.rows(c)[-1]["oneWay"])
        self.assertTrue(self.on_engine(lambda e: e.settings.get("link_one_way")))

    def test_two_clicks_make_a_portal(self):
        from hexmap.tool_words import PORTAL_SAME_HEX
        c = self.screen()
        a, b = a_row(self.doc, 2, skip=2)
        layer = self.layer()
        r = c.request("portal.click", {"h": list(a)})["value"]
        self.assertTrue(r["note"].startswith(f"Portal from {self.on_engine(lambda e: __import__('hexmap.describe', fromlist=['x']).link_text(e.doc, (layer, a)))}: click the hex it leads to, on this Level or another ("))
        self.assertTrue(r["note"].endswith("). Esc cancels."))
        self.assertEqual(r["ms"], 8000)
        self.assertEqual(self.rows(c)[-1]["start"], {"h": list(a), "other": False, "show": True,
                                                     "from": f"from {self.on_engine(lambda e: e.doc.level(layer[0]).name)}"})
        # The same hex: said, and the first stays.
        self.assertEqual(c.request("portal.click", {"h": list(a)})["value"]["note"], PORTAL_SAME_HEX)
        undo = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        r = c.request("portal.click", {"h": list(b)})["value"]
        self.assertTrue(r["note"].startswith("Portal between "))
        self.assertTrue(r["made"])
        self.assertEqual(self.link((layer, a), (layer, b))[0], "both")
        self.assertEqual(self.link((layer, b), (layer, a))[0], "both")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), undo + 1)
        self.assertEqual(self.on_engine(lambda e: e.doc.next_undo().label), "Make portal")
        self.assertIsNone(self.rows(c)[-1]["start"])
        # Again: they have one already.
        c.request("portal.click", {"h": list(a)})
        r = c.request("portal.click", {"h": list(b)})["value"]
        self.assertTrue(r["note"].endswith("have a portal between them already."))
        self.assertFalse(r["made"])
        c.request("undo")
        self.assertIsNone(self.link((layer, a), (layer, b)))

    def test_one_way_and_esc(self):
        c = self.screen()
        a, b = a_row(self.doc, 2, skip=2)
        layer = self.layer()
        c.request("link_way", {"one_way": True})
        c.request("portal.click", {"h": list(a)})
        c.request("portal.cancel")
        self.assertIsNone(self.rows(c)[-1]["start"])
        # Esc forgot the first: this click is a first one again.
        r = c.request("portal.click", {"h": list(b)})["value"]
        self.assertTrue(r["note"].startswith("Portal from "))
        r = c.request("portal.click", {"h": list(a)})["value"]
        self.assertTrue(r["note"].startswith("One-way portal from "))
        self.assertEqual(self.link((layer, b), (layer, a))[0], "out")
        self.assertEqual(self.link((layer, a), (layer, b))[0], "in")

    def test_across_levels(self):
        c = self.screen()

        def two_levels(e):
            e.doc.add_level("Caves", len(e.doc.levels))
            e.doc.seal_history()
            return [lv.id for lv in e.doc.levels]
        ids = self.on_engine(two_levels)
        a = a_row(self.doc, 1, skip=2)[0]
        c.request("level.show", {"level": ids[0]})
        top = (ids[0], 0)
        c.request("portal.click", {"h": list(a)})
        r = c.request("level.show", {"level": ids[1]})
        self.assertTrue(r["ok"], r)
        low = (ids[1], 0)
        start = [m for m in c.numbered if "portalRow" in m][-1]["portalRow"]["start"]
        self.assertEqual(start, {"h": list(a), "other": True, "show": True,
                                 "from": f"from {self.on_engine(lambda e: e.doc.level(top[0]).name)}"})
        r = c.request("portal.click", {"h": list(a)})["value"]
        self.assertTrue(r["note"].startswith("Portal between "))
        self.assertEqual(self.link((top, a), (low, a))[0], "both")

    def test_the_default_marker(self):
        c = self.screen()
        r = c.request("marker.look", {"shape": "star", "color": "#ff0000", "way": "both"})["value"]
        self.assertEqual(r["def"]["f"], "#ff0000")
        self.assertIn("c", r["def"])
        self.assertFalse(c.request("marker.look", {"shape": "text", "color": "#ff0000"})["ok"])
        self.assertFalse(c.request("marker.look", {"shape": "star", "color": "red-ish"})["ok"])
        c.request("link_marker", {"shape": "star", "color": "#ff0000", "random": False})
        self.assertEqual(self.on_engine(lambda e: e.settings.get("link_marker")),
                         {"shape": "star", "color": "#ff0000", "random": False})
        row = self.rows(c)[-1]
        self.assertEqual(row["marker"], {"shape": "star", "color": "#ff0000", "random": False})
        self.assertEqual(len(row["chip"]), 1)
        # New portals get it.
        a, b = a_row(self.doc, 2, skip=2)
        layer = self.layer()
        c.request("portal.click", {"h": list(a)})
        c.request("portal.click", {"h": list(b)})
        self.assertEqual(self.link((layer, a), (layer, b))[1:], ("star", "#ff0000"))

    def test_refused_where_the_mode_doesnt_allow_it(self):
        from hexmap.modes import SHOWCASE
        c = self.screen()
        a = a_row(self.doc, 1, skip=2)[0]

        def showcase(e):
            for x in e.screens.values():
                x.mode = SHOWCASE
        self.on_engine(showcase)
        r = c.request("portal.click", {"h": list(a)})
        self.assertFalse(r["ok"])
        self.assertEqual(r.get("blocked"), "details")
        self.assertIsNone(self.rows(c)[-1]["start"])


class Step1307PreviewCardTest(EngineCase, unittest.TestCase):
    """13.07: a swatch's preview card says what a hex painted with it shows in the hover
    window (its tags with where they come from, the standard fields, the icons with
    their sources); Air, Void and photos; the folds' setting."""

    def test_the_card_says_what_a_painted_hex_shows(self):
        from hexmap import describe

        def run(e):
            d = e.doc
            out = []
            for pid in ("pal_terrain", "pal_underground"):
                pal = d.palette(pid)
                for sw in pal.swatches:
                    h = a_row(d, 1, skip=1)[0]
                    d.set_paint(h, sw.fill, link=(pid, sw.id))
                    parts = describe.hex_parts(d, h, brief=False)
                    card = describe.swatch_card(d, pid, sw)
                    lines = {s["key"]: s["lines"] for s in card["sections"]}
                    icons = parts["icons"][0][len("Icons: "):].split(", ") if parts["icons"] else []
                    out.append((sw.name, card["title"], lines.get("tags", []), parts["tags"] + parts["fields"],
                                lines.get("icons", []), icons))
                    d.undo()
            return out
        got = self.on_engine(run)
        self.assertGreater(len(got), 20)
        for name, title, card_tags, hex_tags, card_icons, hex_icons in got:
            self.assertEqual(card_tags, hex_tags, name)
            self.assertEqual(card_icons, hex_icons, name)
        badlands = next(g for g in got if g[0] == "badlands")
        self.assertEqual(badlands[1], "badlands (#b8643f)")
        self.assertEqual(badlands[2], ["biome > badlands  [color: badlands (Terrain & Biomes)]",
                                       "Elevation: 1", "Obstructed View?: No"])
        self.assertEqual(badlands[4], ["badlands (from badlands)"])

    def test_requests(self):
        c = self.screen()
        sid = self.on_engine(lambda e: e.doc.palette("pal_terrain").swatches[0].id)
        r = c.request("card.swatch", {"palette": "pal_terrain", "swatch": sid})["value"]
        self.assertEqual([s["title"] for s in r["sections"]], ["Inherited Tags & Fields", "Inherited Icons"])
        self.assertEqual(c.request("card.swatch", {"special": "void"})["value"], {"title": "Void", "sections": []})
        self.assertEqual(c.request("card.swatch", {"palette": "pal_terrain", "swatch": "nope"})["error"],
                         "That swatch isn't in its palette.")
        # The folds are the new screen's own setting.
        self.assertTrue(c.request("setting", {"key": "screen_card_folds", "value": ["icons"]})["ok"])
        self.assertEqual(self.on_engine(lambda e: e.settings.get("screen_card_folds")), ["icons"])
        self.assertFalse(c.request("setting", {"key": "screen_card_folds", "value": ["coords"]})["ok"])

    def test_a_photo_swatch(self):
        from hexmap import describe
        from hexmap.photos import PhotoFill

        def run(e):
            d = e.doc
            pid = d.create_palette("Mine")
            sid = d.add_swatch(pid, PhotoFill("p1.png", avg="#808080"), "my photo", tags=["t_forest"])
            sw = next(s for s in d.palette(pid).swatches if s.id == sid)
            return describe.swatch_card(d, pid, sw)
        card = self.on_engine(run)
        self.assertEqual(card["title"], "my photo (photo)")
        self.assertEqual(card["sections"][0]["lines"][0], "biome > forest  [color: my photo (Mine)]")


class Step1308PreviewCardTest(EngineCase, unittest.TestCase):
    """13.08: an icon's and a route style's preview cards say what a hex stamped with
    the icon, or crossed by a route in the style, shows in the hover window; the route
    card's picture is drawn in the style."""

    def test_an_icon_card_says_what_a_stamped_hex_shows(self):
        from hexmap import describe
        from hexmap.icons import Icon

        def run(e):
            d = e.doc
            pal = d.create_icon_palette("Mine icons", [Icon(shape="ring", name="Ring")])
            ring = d.icon_palette(pal).icons[0]
            d.set_palette_icon_tags(pal, ring.id, ["t_dungeon", "t_hazardous"])
            out = []
            ids = [ring.id, "p_star"] + [i.id for p in d.all_icon_palettes() if p.id.startswith("ipal_")
                                         and "where" in p.id or "danger" in p.id for i in p.icons]
            for iid in ids:
                icon = d.palette_icon(iid)
                h = a_row(d, 1, skip=1)[0]
                d.place_icon([h], icon)
                parts = describe.hex_parts(d, h, brief=False)
                card = describe.icon_card(d, icon)
                lines = {s["key"]: s["lines"] for s in card["sections"]}
                icons = parts["icons"][0][len("Icons: "):].split(", ") if parts["icons"] else []
                out.append((iid, card["title"], lines.get("tags", []), parts["tags"] + parts["fields"],
                            lines.get("icons", []), icons))
                d.undo()
            return out
        got = self.on_engine(run)
        self.assertGreater(len(got), 20)
        for iid, title, card_tags, hex_tags, card_icons, hex_icons in got:
            self.assertEqual(card_tags, hex_tags, iid)
            self.assertEqual(card_icons, hex_icons, iid)
        castle = next(g for g in got if g[0] == "p_landmark_castle")
        self.assertEqual((castle[1], castle[2], castle[4]),
                         ("castle", ["landmark > castle  [icon: castle (Where People Live)]"], ["castle"]))

    def test_a_route_card_says_what_a_crossed_hex_shows(self):
        from hexmap import describe

        def run(e):
            d = e.doc
            lava = d.create_path_style("Lava flow", tags=["t_hazardous", "t_village"])
            out = []
            for sid in (lava, "ps_river"):
                row = a_row(d, 3, skip=1)
                d.draw_path("through", row, sid)
                parts = describe.hex_parts(d, row[1], brief=False)
                card = describe.route_card(d, d.path_style(sid))
                lines = {s["key"]: s["lines"] for s in card["sections"]}
                icons = parts["icons"][0][len("Icons: "):].split(", ") if parts["icons"] else []
                out.append((card["title"], lines.get("tags", []), parts["tags"] + parts["fields"],
                            lines.get("icons", []), icons))
                d.undo()
            return out
        lava, river = self.on_engine(run)
        self.assertEqual(lava[0], "Lava flow")
        self.assertEqual(lava[1], lava[2])
        self.assertEqual(lava[3], lava[4])
        self.assertIn("hazardous  [route: Lava flow]", lava[1])
        self.assertEqual((river[0], river[1], river[3]), ("River", [], []))

    def test_requests(self):
        c = self.screen()
        r = c.request("card.icon", {"id": "p_landmark_castle"})["value"]
        self.assertEqual(r["title"], "castle")
        self.assertEqual(c.request("card.icon", {"id": "nope"})["error"], "That icon isn't in its palette.")
        r = c.request("card.route", {"id": "ps_road"})["value"]
        pic = r["picture"]
        self.assertEqual((pic["w"], pic["h"], len(pic["hexes"])), (280, 150, 5))
        road = self.on_engine(lambda e: e.doc.path_style("ps_road"))
        self.assertEqual(pic["strokes"][-1][2], road.color)
        flat = pic["strokes"][-1][0]
        self.assertLess(flat[0], pic["hexes"][0][0])
        self.assertGreater(flat[-2], pic["hexes"][-1][0])
        self.assertEqual(c.request("card.route", {"id": "nope"})["error"], "That route style isn't here.")


class Step13BothScreensTest(EngineCase, unittest.TestCase):
    """Every tool's work, done through the new screen's requests, saved and opened as the
    old screen opens a map (storage.read_map, Document.load): nothing lost."""

    def test_a_map_from_every_tool_opens_whole(self):
        from hexmap import storage
        from hexmap.hexmath import hex_to_pixel
        from hexmap.model import Document, starter_library
        c = self.screen()
        row = a_row(self.doc, 8, skip=1)
        size = 40.0

        def xy(h):
            x, y = hex_to_pixel(h[0], h[1], size, self.doc.pointy)
            return {"x": x, "y": y}
        fill = self.on_engine(lambda e: e.doc.palette(e.doc.active_palette).swatches[3].fill)
        self.on_engine(lambda e: [e.doc.set_paint(h, fill) for h in row])
        # The Icon Tool: a landmark stamped, a stroke, one placed freely.
        c.request("icon_palette", {"id": "ipal_danger_and_mystery"})
        c.request("stamp_icon", {"id": "p_landmark_rune_stone_2"})
        c.request("stroke.begin", {"h": list(row[0]), "tool": "stamp"})
        c.request("stroke.hex", {"h": list(row[1])})
        c.request("stroke.end")
        c.request("drop_icon", {"h": list(row[2]), "id": "p_star", "at": [0.2, -0.1]})
        # Move: duplicate a hex.
        c.request("move.begin", {"h": list(row[0])})
        from hexmap.model import DUPLICATE
        r = c.request("move.drop", {"delta": [row[5][0] - row[0][0], row[5][1] - row[0][1]],
                                    "mode": DUPLICATE})
        self.assertTrue(r["ok"], r)
        # The Route Tool: a route, renamed.
        c.request("route_kind", {"kind": "through"})
        c.request("route.begin", dict(xy(row[2]), size=size))
        c.request("route.drag", xy(row[4]))
        pid = c.request("route.end")["value"]["id"]
        c.request("route.rename", {"id": pid, "name": "Old road"})
        # Erase: icons off one hex.
        c.request("stroke.begin", {"h": list(row[1]), "tool": "erase", "keys": {"shift": True}})
        c.request("stroke.end")
        # The Portal Tool: a one-way portal with the default marker.
        c.request("link_way", {"one_way": True})
        c.request("portal.click", {"h": list(row[6])})
        c.request("portal.click", {"h": list(row[7])})

        def save_and_open(e):
            path = os.path.join(tempfile.mkdtemp(), "every tool.hexmap")
            storage.write_map(path, e.doc)
            data, _notice = storage.read_map(path)
            other = Document(starter_library())
            other.load(data)
            return storage.map_to_dict(e.doc), storage.map_to_dict(other), len(e.doc.paths)
        mine, theirs, routes = self.on_engine(save_and_open)
        self.assertEqual(theirs, mine)
        self.assertEqual(routes, 1)
        text = repr(mine)
        for word in ("rune-stone-2", "Old road"):
            self.assertIn(word, text)


class Step1309ShortcutTest(EngineCase, unittest.TestCase):
    """13.09: "Hold to freeze hover" is a command with Space in both layouts, for every
    tool, changeable as any other; the screen gets its keys."""

    def test_the_command(self):
        from hexmap import shortcuts
        cid = "view.freeze_hover"
        self.assertIn(cid, shortcuts.COMMAND_IDS)
        self.assertEqual((shortcuts.LABELS[cid], shortcuts.GROUP_OF[cid], shortcuts.DEFAULTS[cid]),
                         ("Hold to freeze hover", "View", ("space",)))
        self.assertNotIn(cid, shortcuts.TOOL_OF)
        self.assertEqual(shortcuts.Shortcuts(None, shortcuts.SOUTHPAW).keys(cid), ["space"])
        self.assertEqual(shortcuts.Shortcuts(None, shortcuts.ORTHODOX).lookup("space"), cid)
        sc = shortcuts.Shortcuts({cid: ["f"]})
        self.assertEqual(sc.keys(cid), ["f"])
        c = self.screen()
        table = c.numbered[0]["keys"]
        self.assertEqual(table["keys"][cid], ["space"])
        self.assertEqual(table["owner"]["|space"], cid)


class Step1310LaunchersTest(unittest.TestCase):
    """13.10: both launchers rebuilt from the one source, naming Stage 13, and a saved map
    naming it too."""

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def test_the_source_names_stage_13(self):
        with open(os.path.join(self.ROOT, "launcher", "launcher.rc"), encoding="utf-8") as f:
            rc = f.read()
        for needed in ("FILEVERSION 13,0,0,0", "PRODUCTVERSION 13,0,0,0",
                       '"FileDescription", "Hexplore launcher (Stage 13)"',
                       '"FileDescription", "Hexplore launcher (Stage 13, new screen)"',
                       '"FileVersion", "13.0 (Stage 13)"', '"ProductVersion", "Stage 13"'):
            self.assertIn(needed, rc)
        with open(os.path.join(self.ROOT, "launcher", "launcher.manifest"), encoding="utf-8") as f:
            self.assertIn('version="13.0.0.0"', f.read())

    def test_the_built_launchers_name_stage_13(self):
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        for name, desc in (("Click here to start.exe", "Hexplore launcher (Stage 13)"),
                           ("Click here to start (new screen).exe",
                            "Hexplore launcher (Stage 13, new screen)")):
            exe = os.path.join(self.ROOT, name)
            if not os.path.exists(exe):
                self.skipTest("the launchers aren't built here")
            pe = pefile.PE(exe)
            strings = {}
            for info in getattr(pe, "FileInfo", []):
                for entry in info:
                    for table in getattr(entry, "StringTable", []):
                        strings.update({k.decode(): v.decode() for k, v in table.entries.items()})
            self.assertEqual((pe.FILE_HEADER.Machine, pe.OPTIONAL_HEADER.Subsystem), (0x8664, 2))
            self.assertEqual(pe.VS_FIXEDFILEINFO[0].FileVersionMS >> 16, 13)
            self.assertEqual((strings.get("FileDescription"), strings.get("ProductVersion")),
                             (desc, "Stage 13"))

    def test_a_saved_map_names_stage_13(self):
        import json
        from hexmap import storage
        from hexmap.model import Document, GridSpec, starter_library
        self.assertEqual(storage.APP_NAME, "Hexplore (stage 13)")
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 4, 3))
        raw = json.loads(storage.map_json_bytes(d).decode("utf-8"))
        self.assertEqual((raw["app"], raw["version"]), ("Hexplore (stage 13)", 2))


if __name__ == "__main__":
    unittest.main()
