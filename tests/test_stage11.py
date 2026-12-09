"""Unit tests for Stage 11, a class per step."""

import json
import math
import os
import re
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap import storage  # noqa: E402
from hexmap.model import Document, GridSpec, Tag, starter_library  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def source(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def visible_strings():
    """(file, line, text) of every string literal in hexmap/ that isn't a docstring:
    the texts the user can read (labels, messages, tooltips) and the data they read
    (starter tag names), with ids and keys among them."""
    import ast
    out = []
    for root, _dirs, files in os.walk(os.path.join(ROOT, "hexmap")):
        for fn in sorted(files):
            if not fn.endswith(".py"):
                continue
            path = os.path.join(root, fn)
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            docs = set()
            for n in ast.walk(tree):
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body \
                        and isinstance(n.body[0], ast.Expr) \
                        and isinstance(n.body[0].value, ast.Constant):
                    docs.add(id(n.body[0].value))
            for n in ast.walk(tree):
                if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs:
                    out.append((os.path.relpath(path, ROOT), n.lineno, n.value))
    return out


def stage10_library():
    """The starter library as Stage 10 had it: ocean, warm ocean, cold ocean, deep ocean
    and shallow ocean."""
    from hexmap.model import WATER_NAMES
    tags = starter_library()
    for t in tags:
        if t.id in WATER_NAMES:
            t.name = WATER_NAMES[t.id][0]
        if t.parent == "t_ocean":
            t.position += 2
    tags += [Tag("t_warm_ocean", "warm ocean", "t_ocean", position=0),
             Tag("t_cold_ocean", "cold ocean", "t_ocean", position=1)]
    for t in tags:
        t.icon = None   # nor 11.15's patterns
    return tags


class Step1101WaterTest(unittest.TestCase):
    """11.01: "ocean" becomes "water"; warm and cold ocean go."""

    # Tag names as data, for files and maps of earlier stages (the old starter names and
    # the tags that went): the user doesn't read these.
    OLD_NAMES = {"ocean", "warm ocean", "cold ocean", "deep ocean", "shallow ocean"}
    OLD_DATA = {"hexmap/model.py", "hexmap/library_update.py"}

    def test_the_starter_tags(self):
        d = Document(starter_library())
        self.assertEqual(d.tags["t_ocean"].name, "water")
        self.assertEqual([d.tags[t].name for t in d.children("t_ocean")],
                         ["deep water", "shallow water"])
        self.assertNotIn("t_warm_ocean", d.tags)
        self.assertNotIn("t_cold_ocean", d.tags)
        self.assertEqual(d.path("t_deep_ocean"), "biome > water > deep water")
        # The swatches keep their tags: deep water and shallow water.
        from hexmap.palettes import BUILTIN_PALETTES
        terrain = next(p for p in BUILTIN_PALETTES if p.id == "pal_terrain")
        self.assertEqual(terrain.swatches[0].tags, ["t_deep_ocean"])
        # The example rules name water.
        from hexmap.rules import example_rules
        self.assertEqual({r.tag_names.get("t_ocean") for r in example_rules()}, {"water"})

    def test_no_visible_string_says_ocean(self):
        found = [(f, line, text) for f, line, text in visible_strings()
                 if re.search(r"ocean", text, re.I)
                 and not re.fullmatch(r"t_\w*ocean", text)
                 and not (f in self.OLD_DATA and text in self.OLD_NAMES)]
        self.assertEqual(found, [])

    def test_the_library_update(self):
        from hexmap.library_update import WATER, pending, run_updates
        tags = stage10_library()
        # A tag of the user's under warm ocean goes with it; a tag they renamed stays.
        tags.append(Tag("t_my_warm_reef", "reef", "t_warm_ocean"))
        next(t for t in tags if t.id == "t_shallow_ocean").name = "shoals"
        done = ["stage7-starter-tags", "stage7-elevations", "stage9-terrain-tags",
                "stage11-patterns",   # 11.15's is tested in Step1115
                "stage13-landmarks"]   # and 13.02's in test_stage13
        self.assertEqual(pending(done), [WATER])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tag_library.json")
            with open(path, "w") as f:
                f.write("{}")
            tags, ran = run_updates(tags, done, path)
            self.assertEqual(ran, [WATER])
            self.assertTrue(os.path.exists(os.path.join(tmp, "tag_library.before-stage11.json")),
                            "the usual backup")
            got = {t.id: t for t in tags}
            self.assertEqual(got["t_ocean"].name, "water")
            self.assertEqual(got["t_deep_ocean"].name, "deep water")
            self.assertEqual(got["t_shallow_ocean"].name, "shoals", "renamed: theirs")
            for tid in ("t_warm_ocean", "t_cold_ocean", "t_my_warm_reef"):
                self.assertNotIn(tid, got)
            self.assertEqual(got["t_deep_ocean"].elevation, 0, "values kept")
            # Once only.
            self.assertEqual(run_updates(tags, done + ran, path), (tags, []))

    def test_a_clash_is_skipped(self):
        from hexmap.library_update import _water
        tags = stage10_library()
        tags.append(Tag("t_my_water", "Water", "t_biome", position=50))
        old = sys.stderr
        try:
            import io
            sys.stderr = io.StringIO()
            got = {t.id: t for t in _water(tags)}
            said = sys.stderr.getvalue()
        finally:
            sys.stderr = old
        self.assertEqual(got["t_ocean"].name, "ocean", "a water beside it already")
        self.assertIn("keeps its name", said)
        self.assertEqual(got["t_deep_ocean"].name, "deep water")

    def test_the_users_own_library(self):
        """The user's tag library (user_data): whatever has run on it, Stage 11's update
        leaves water and no warm or cold ocean."""
        from hexmap.library_update import _water
        tags, _notice = storage.LibraryFile(os.path.join(ROOT, "user_data",
                                                         "tag_library.json")).load()
        got = {t.id: t for t in _water(tags)}
        self.assertNotIn("t_warm_ocean", got)
        self.assertNotIn("t_cold_ocean", got)
        self.assertEqual(got["t_ocean"].name, "water")
        self.assertEqual(got["t_deep_ocean"].name, "deep water")
        self.assertEqual(got["t_shallow_ocean"].name, "shallow water")

    def stage10_map(self, path, rule=True):
        """Write a map as Stage 10 made it: warm and cold ocean on hexes (by hand, kept and
        blocked), a field warm ocean gives, an icon carrying cold ocean, a map palette's
        swatch and a map route style giving warm ocean, and a rule testing it."""
        from hexmap.icons import ICON_TAGS, Icon
        from hexmap.model import FieldDef
        from hexmap.palettes import Palette, Swatch
        from hexmap.rules import Condition, Group, Rule
        d = Document(stage10_library())
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        d.update_tag("t_warm_ocean", fields=[FieldDef("f_temp", "temperature", "number")])
        d.assign_tag([(1, 1), (2, 1)], "t_warm_ocean")
        d.assign_tag([(2, 1)], "t_hills")
        d.assign_tag([(3, 1)], "t_cold_ocean")
        d.set_field([(1, 1)], "f_temp", 25)
        cell = d.cells[(3, 1)]
        cell.keep, cell.block = ["t_warm_ocean"], ["t_cold_ocean"]
        cell.icons = [Icon("circle", extra={ICON_TAGS: ["t_cold_ocean", "t_forest"]})]
        d.palettes.append(Palette("p_mine", "Mine", [Swatch("#123456", "sea",
                                                            tags=["t_warm_ocean"])],
                                  scope="map"))
        d.map_palettes = {"p_mine"}
        if rule:
            d.rules.append(Rule("r_warm", "Warm", True,
                                Group("and", [Condition("tag", "t_warm_ocean")]), "t_coast",
                                tag_names={"t_coast": "coast"}))
        d._normalize_membership(d.priority)
        storage.write_map(path, d)
        return d

    def test_maps_are_updated_when_opened(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "old.hexmap")
            self.stage10_map(path)
            data, _notice = storage.read_map(path)
            self.assertIn("t_warm_ocean", [t.id for t in data.tags])
            d = Document(starter_library())
            d.load(data)
        for tid in ("t_warm_ocean", "t_cold_ocean"):
            self.assertNotIn(tid, d.tags)
            self.assertNotIn(tid, d.priority)
        self.assertNotIn((1, 1), d.cells, "a hex with only warm ocean is left with nothing")
        self.assertEqual(d.cells[(2, 1)].tags, ["t_hills"])
        c = d.cells[(3, 1)]
        self.assertEqual((c.tags, c.keep, c.block), ([], [], []))
        self.assertEqual(c.icons[0].carried_tags, ["t_forest"])
        sw = d.palette("p_mine").swatches[0]
        self.assertEqual(sw.tags, [])
        # The map counts as changed, and undo doesn't reach back past opening it.
        self.assertTrue(d.dirty)
        self.assertIsNone(d.next_undo())
        # The rule names the tag it tests, which shows as missing.
        r = d.rules[0]
        self.assertEqual(r.tag_names.get("t_warm_ocean"), "warm ocean")
        self.assertNotIn("t_warm_ocean", d.tags)
        # Saved, it opens without them and unchanged.
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "new.hexmap")
            storage.write_map(path, d)
            data, _ = storage.read_map(path)
            self.assertNotIn("t_warm_ocean", [t.id for t in data.tags])
            d2 = Document(starter_library())
            d2.load(data)
            self.assertFalse(d2.dirty)

    def test_a_map_without_them_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "plain.hexmap")
            d = Document(stage10_library())
            d.new_map(GridSpec("Rectangle", True, 8, 6))
            d.assign_tag([(1, 1)], "t_deep_ocean")
            storage.write_map(path, d)
            d2 = Document(starter_library())
            d2.load(storage.read_map(path)[0])
        self.assertFalse(d2.dirty)
        self.assertEqual(d2.tags["t_deep_ocean"].name, "deep water", "the library's name")

    def test_your_palettes(self):
        from hexmap.palettes import Palette, Swatch
        from hexmap.paths import PathStyle
        from hexmap.route_palettes import RoutePalette
        mine = Palette("p_yours", "Yours", [Swatch("#123456", "sea", tags=["t_cold_ocean",
                                                                          "t_forest"])])
        routes = RoutePalette("rp_yours", "Yours", [PathStyle("ps_y", "Y",
                                                               tags=["t_warm_ocean"])])
        d = Document(starter_library(), palettes=[mine], route_palettes=[routes])
        self.assertFalse(d.drop_removed_tags(), "only the map's, unless asked")
        self.assertEqual(d.palette("p_yours").swatches[0].tags, ["t_cold_ocean", "t_forest"])
        self.assertTrue(d.drop_removed_tags(yours=True))
        self.assertEqual(d.palette("p_yours").swatches[0].tags, ["t_forest"])
        self.assertEqual(d.path_style("ps_y").tags, [])
        self.assertFalse(d.drop_removed_tags(yours=True), "nothing left to do")
        self.assertFalse(d.dirty)
        # A map's own route palette loses them when the map is opened.
        d.route_palettes.append(RoutePalette("rp_map", "Map's", [PathStyle(
            "ps_m", "M", tags=["t_cold_ocean", "t_hills"])], scope="map"))
        d._style_index = None
        self.assertTrue(d.drop_removed_tags())
        self.assertEqual(d.path_style("ps_m").tags, ["t_hills"])

    def test_kept_while_the_library_has_them(self):
        d = Document(stage10_library())
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        d.assign_tag([(1, 1)], "t_warm_ocean")
        self.assertFalse(d.drop_removed_tags())
        self.assertEqual(d.cells[(1, 1)].tags, ["t_warm_ocean"])


class Step1102MoveCostAndLedgeTest(unittest.TestCase):
    """11.02: the Default move cost box is hidden; upper ledge leaves the Underground
    palettes."""

    def test_no_move_cost_box(self):
        app = source("hexmap", "ui", "app.py")
        self.assertNotIn('text="Default move cost"', app)
        self.assertNotIn("default_cost_var", app)

    def test_the_maps_default_cost_still_counts_and_is_kept(self):
        from hexmap.movement import reachable
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        self.assertEqual(d.default_cost(), 1)
        before = len(reachable(d, (3, 3), 2))
        d.set_default_cost(0.5)   # as an older version's box set it
        self.assertGreater(len(reachable(d, (3, 3), 2)), before)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            d2 = Document(starter_library())
            d2.load(storage.read_map(path)[0])
        self.assertEqual(d2.default_cost(), 0.5, "read and written as before")

    def test_upper_ledge_leaves_both_palettes(self):
        from hexmap.palettes import BUILTIN_PALETTES
        by_id = {p.id: p for p in BUILTIN_PALETTES}
        under, muted = by_id["pal_underground"], by_id["pal_muted_underground"]
        names = ["cavern", "rubble", "old mine", "stalagmite forest", "fungal grove",
                 "crystal grotto", "ice cave", "salt cavern", "flooded passage",
                 "mineral pools", "foul air", "webbed tunnels", "chasm", "solid rock"]
        self.assertEqual([s.name for s in under.swatches], names)
        self.assertEqual([s.name for s in muted.swatches], names, "the muted twin mirrors it")
        self.assertEqual([s.id for s in under.swatches if s.name == "rubble"],
                         ["sw_underground_rubble"], "the others keep their ids")

    def test_its_hexes_and_tag_stay(self):
        d = Document(starter_library())
        self.assertEqual(d.tags["t_upper_ledge"].parent, "t_underground", "the tag stays")
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        for pid, color in (("pal_underground", "#7a6a58"), ("pal_muted_underground", "#897964")):
            link = (pid, pid.replace("pal_", "sw_") + "_upper_ledge")
            d.set_paint((1, 1), color, link=link)
            self.assertEqual(d.cells[(1, 1)].swatch, link, "its link")
            self.assertEqual(d.effective_fill((1, 1)), color, "its color")
            self.assertIn("t_upper_ledge", d.all_tags((1, 1)), "and so its tag")
            self.assertEqual(d.swatch_name((1, 1)), "upper ledge")

    def test_a_maps_own_copy_keeps_it(self):
        from hexmap.palettes import BUILTIN_PALETTES
        under = next(p for p in BUILTIN_PALETTES if p.id == "pal_underground")
        copy = under.copy()
        copy.id, copy.name, copy.builtin, copy.scope = "pal_mine", "Underground (copy)", False, "map"
        from hexmap.palettes import Swatch
        copy.swatches.insert(1, Swatch("#7a6a58", "upper ledge", "sw_mine_ledge",
                                       tags=["t_upper_ledge"]))
        d = Document(starter_library())
        d.palettes.append(copy)
        self.assertIn("upper ledge", [s.name for s in d.palette("pal_mine").swatches])


def edge_line(doc, row, start, count):
    """Corners along the top edges of `count` hexes of a screen row: a route between
    hexes zigzagging left to right."""
    from hexmap.hexmath import hex_to_pixel
    from hexmap.paths import corner_xy, hex_corners

    def xy(c):
        return corner_xy(c, lambda h: hex_to_pixel(h[0], h[1], 1.0, doc.grid.pointy))
    hexes = sorted((h for h in doc.grid_set
                    if abs(hex_to_pixel(h[0], h[1], 1.0, True)[1] - 1.5 * row) < 0.1),
                   key=lambda h: hex_to_pixel(h[0], h[1], 1.0, True)[0])[start:start + count]
    corners = {c for h in hexes for c in sorted(hex_corners(h), key=lambda c: xy(c)[1])[:3]}
    return sorted(corners, key=lambda c: xy(c)[0])


def down_line(doc, corner, steps):
    """A route between hexes going down from a corner, edge by edge."""
    from hexmap.hexmath import hex_to_pixel
    from hexmap.paths import corner_neighbors, corner_xy

    def xy(c):
        return corner_xy(c, lambda h: hex_to_pixel(h[0], h[1], 1.0, True))
    out = [corner]
    for _ in range(steps):
        nbs = [c for c in corner_neighbors(out[-1]) if c not in out
               and xy(c)[1] > xy(out[-1])[1] + 0.1]
        out.append(min(nbs, key=lambda c: abs(xy(c)[0] - xy(corner)[0])))
    return out


class Step1103JointsTest(unittest.TestCase):
    """11.03: route joints drawn as one line or a confluence."""

    SIZE = 40

    def doc(self):
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 16, 10))
        return d

    def draws(self, d):
        from hexmap.route_joints import geometry, style_lookup
        topo = d.route_topology(True)
        paths = {p.id: p for p in d.sheet_paths()}
        return topo, geometry(topo, paths, style_lookup(d), self.SIZE, True)

    @staticmethod
    def turns(pts):
        """The turn at each inner point of a polyline, in degrees."""
        import math
        out = []
        for a, b, c in zip(pts, pts[1:], pts[2:]):
            u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
            lu, lv = math.hypot(*u), math.hypot(*v)
            if lu and lv:
                cos = max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (lu * lv)))
                out.append(math.degrees(math.acos(cos)))
        return out

    def test_a_lone_route_draws_as_before(self):
        from hexmap.path_draw import shaped, widths, world_points
        d = self.doc()
        pid = d.draw_path("between", edge_line(d, 1, 0, 4), "ps_road")
        _topo, draws = self.draws(d)
        self.assertEqual(len(draws), 1)
        st = d.path_style("ps_road")
        border, fill = draws[0].strokes
        want = shaped(world_points(d.paths[pid], self.SIZE, True), st, self.SIZE)
        self.assertEqual(len(fill.pts), len(want))
        for (x, y), (wx, wy) in zip(fill.pts, want):
            self.assertAlmostEqual(x, wx, places=6)
            self.assertAlmostEqual(y, wy, places=6)
        self.assertEqual((fill.width, border.width), widths(st, self.SIZE))
        self.assertTrue(fill.round0 and fill.round1 and border.round0 and border.round1)

    def test_end_to_end_same_style_is_one_line(self):
        d = self.doc()
        line = edge_line(d, 1, 0, 6)
        a = d.draw_path("between", line[:7], "ps_stream")
        b = d.draw_path("between", line[6:], "ps_stream")
        topo, draws = self.draws(d)
        self.assertEqual(len(topo.units), 1)
        self.assertEqual([pid for pid, _r in topo.units[0].members], [a, b])
        (fill,) = draws[0].strokes
        self.assertTrue(fill.round0 and fill.round1, "round caps at the free ends only")
        self.assertLess(max(self.turns(fill.pts)), 40, "no kink at the joint")
        # Each route's own part of the line (for the outline of the route lit).
        self.assertEqual(set(draws[0].shapes), {a, b})
        self.assertEqual(draws[0].shapes[a][-1], draws[0].shapes[b][0])

    def test_end_to_end_styles_blend(self):
        d = self.doc()
        line = edge_line(d, 1, 0, 6)
        d.draw_path("between", line[:7], "ps_river")
        d.draw_path("between", line[6:], "ps_stream")
        topo, draws = self.draws(d)
        self.assertEqual(len(topo.units), 1)
        strokes = draws[0].strokes
        fills = [s for s in strokes if not s.band]
        bands = [s for s in strokes if s.band]
        self.assertEqual(len(fills), 2)
        self.assertEqual(len(bands), 6, "width and color blend in six pieces")
        self.assertLessEqual(fills[0].width, fills[1].width, "the wider on top")
        river = next(s for s in fills if s.color == d.path_style("ps_river").color)
        stream = next(s for s in fills if s.color == d.path_style("ps_stream").color)
        self.assertTrue(river.round0 and not river.round1, "flat at the joint")
        self.assertTrue(stream.round1 and not stream.round0)
        self.assertEqual(bands[0].color, "#" + "".join(
            f"{round(x + (y - x) / 12):02x}" for x, y in zip(
                *[[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in
                  (d.path_style("ps_river").color, d.path_style("ps_stream").color)])))

    def test_dashed_keeps_its_dashes(self):
        d = self.doc()
        line = edge_line(d, 1, 0, 6)
        d.draw_path("between", line[:7], "ps_road")
        d.draw_path("between", line[6:], "ps_trail")
        _topo, draws = self.draws(d)
        strokes = draws[0].strokes
        self.assertFalse([s for s in strokes if s.band], "no blend with a dashed line")
        trail = [s for s in strokes if s.color == d.path_style("ps_trail").color]
        self.assertTrue(trail and all(s.dash for s in trail))

    def test_end_on_the_middle_is_a_confluence(self):
        import math
        d = self.doc()
        line = edge_line(d, 1, 8, 6)
        river = d.draw_path("between", line, "ps_river")
        stream = d.draw_path("between", down_line(d, line[6], 4)[::-1], "ps_stream")
        topo, draws = self.draws(d)
        self.assertEqual(len(topo.units), 2)
        order = [u.members[0][0] for u in topo.units]
        self.assertEqual(order, [stream, river], "the joining route under the one it joins")
        conf = topo.units[0].joins[1]
        self.assertEqual(conf[:2], ("conf", river))
        fill = draws[0].strokes[-1]
        self.assertTrue(fill.round0 and not fill.round1)
        # It ends on the river's drawn center line.
        from hexmap.route_joints import _nearest
        end = fill.pts[-1]
        _i, on, _t = _nearest(draws[1].shapes[river], end)
        self.assertLess(math.hypot(end[0] - on[0], end[1] - on[1]), 0.01)

    def test_a_fork_of_three(self):
        d = self.doc()
        line = edge_line(d, 5, 0, 6)
        a = d.draw_path("between", line[:7], "ps_stream")
        b = d.draw_path("between", line[6:], "ps_stream")
        c = d.draw_path("between", down_line(d, line[6], 4)[::-1], "ps_stream")
        topo, draws = self.draws(d)
        units = {tuple(pid for pid, _r in u.members): u for u in topo.units}
        self.assertIn((a, b), units, "the straightest (here: the oldest) pair is one line")
        self.assertEqual(units[(c,)].joins[1][0], "conf")
        free_caps = sum(s.round0 + s.round1 for dr in draws for s in dr.strokes)
        self.assertEqual(free_caps, 3, "round caps at the three free ends only")

    def test_nothing_is_stored(self):
        d = self.doc()
        line = edge_line(d, 1, 0, 6)
        a = d.draw_path("between", line[:7], "ps_river")
        d.draw_path("between", line[6:], "ps_stream")
        before = {pid: (p.points[:], p.style) for pid, p in d.paths.items()}
        self.draws(d)
        self.assertEqual({pid: (p.points, p.style) for pid, p in d.paths.items()}, before)
        self.assertEqual(len(d.paths), 2)
        self.assertEqual(d.paths[a].points, line[:7])

    def test_joints_are_found_when_routes_change(self):
        d = self.doc()
        line = edge_line(d, 1, 0, 6)
        d.draw_path("between", line[:7], "ps_river")
        t1 = d.route_topology(True)
        self.assertIs(d.route_topology(True), t1, "kept while nothing changes")
        d.draw_path("between", line[6:], "ps_stream")
        t2 = d.route_topology(True)
        self.assertIsNot(t2, t1)
        self.assertEqual(len(t2.units), 1)
        d.undo()
        self.assertEqual(len(d.route_topology(True).units), 1)
        self.assertEqual(len(d.sheet_paths()), 1)

    def test_a_closed_ring(self):
        from hexmap.paths import hex_corners
        d = self.doc()
        ring = hex_corners((5, 3))
        d.draw_path("between", ring + [ring[0]], "ps_stream")
        topo, draws = self.draws(d)
        self.assertTrue(topo.units[0].closed)
        self.assertFalse([s for s in draws[0].strokes if s.round0 or s.round1], "no caps")


class Step1104OtherLevelsTest(unittest.TestCase):
    """11.04: other Levels' routes and portal markers on the working Level: how strong."""

    def setUp(self):
        from hexmap.photos import AIR
        d = self.d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 10, 8))
        self.surface = d.sheet.level
        line = edge_line(d, 1, 0, 6)
        self.river = d.draw_path("between", line, "ps_river")
        self.sky = d.add_level("Sky", 0)   # above, and on screen
        for h in d.grid_set:
            d.set_paint(h, AIR)
        self.AIR = AIR

    def renderer(self):
        """A renderer with the stack as the app gives it (App.update_stack)."""
        from hexmap.render import LevelFills, Renderer, View
        d = self.d
        r = Renderer(None, d, View(30.0, True), None, lambda v: v)
        r.stack = [(None, op) if lid == d.sheet.level else
                   (LevelFills(lambda lid=lid: d.level_fills(lid)), op)
                   for lid, op in d.stack()]
        r.stack_levels = [lid for lid, _op in d.stack()]
        return r

    def test_seen_through_air(self):
        r = self.renderer()
        got = r.other_strengths()
        self.assertEqual(list(got), [self.surface])
        self.assertAlmostEqual(got[self.surface], 0.28, msg="Air's fade (S7-65)")

    def test_the_eye_and_the_stronger_one(self):
        d = self.d
        d.set_level_view(self.surface, shown=True, opacity=40)
        self.assertAlmostEqual(self.renderer().other_strengths()[self.surface], 0.4)
        d.set_level_view(self.surface, opacity=10)
        self.assertAlmostEqual(self.renderer().other_strengths()[self.surface], 0.28,
                               msg="Air's fade is stronger than 10%")

    def test_hidden_or_zero_and_not_through_air_gives_none(self):
        d = self.d
        for h in d.grid_set:
            d.set_paint(h, "#8c7b6b")   # no air left on the Sky
        self.assertEqual(self.renderer().other_strengths(), {})
        d.set_level_view(self.surface, shown=True, opacity=0)
        self.assertEqual(self.renderer().other_strengths(), {}, "0% draws none")
        d.set_level_view(self.surface, opacity=60)
        self.assertEqual(self.renderer().other_strengths(), {self.surface: 0.6})

    def test_air_looks_down_to_the_first_level_with_a_fill(self):
        d = self.d
        mid = d.add_level("Clouds", 1)   # between the Sky and the Surface
        for h in list(d.grid_set)[5:]:
            d.set_paint(h, self.AIR)   # air but on five hexes, which are blank
        d.show_level(self.sky)
        got = self.renderer().other_strengths()
        self.assertIn(mid, got)
        self.assertIn(self.surface, got, "where the Clouds are air, the Surface shows")
        self.assertAlmostEqual(got[mid], 0.28, msg="a blank hex still shows its Level")
        d.show_level(mid)
        for h in d.grid_set:
            d.set_paint(h, "#ffffff")
        d.show_level(self.sky)
        got = self.renderer().other_strengths()
        self.assertEqual(set(got), {mid}, "covered by the Clouds everywhere")

    def test_a_level_above_shows_by_its_eye_only(self):
        d = self.d
        d.show_level(self.surface)
        self.assertEqual(self.renderer().other_strengths(), {}, "the Sky is hidden")
        d.set_level_view(self.sky, shown=True, opacity=50)
        self.assertEqual(self.renderer().other_strengths(), {self.sky: 0.5})

    def test_display_only(self):
        """Erase, the click zone and the hit tests see the working Level's routes only."""
        from hexmap.model import ERASE_ROUTES
        d = self.d
        hexes = set(d.paths[self.river].touched())
        self.assertEqual(d.paths_touching(hexes), [], "none on the Sky")
        h = sorted(hexes)[0]
        d.erase(h, (ERASE_ROUTES,))
        self.assertIn(self.river, d.paths, "the Surface's route stays")


class Step1105OtherLevelsSwitchesTest(unittest.TestCase):
    """11.05: the two switches, Showcase and export."""

    def test_settings_and_commands(self):
        from hexmap import shortcuts
        from hexmap.settings import DEFAULTS
        self.assertIs(DEFAULTS["other_routes"], True)
        self.assertIs(DEFAULTS["other_portals"], True)
        labels = {c[0]: (c[1], c[2], c[3]) for c in shortcuts.COMMANDS}
        self.assertEqual(labels["view.other_routes"], ("Routes from other Levels", "View", ()))
        self.assertEqual(labels["view.other_portals"],
                         ("Portals from other Levels", "View", ()), "no default keys")
        sc = shortcuts.Shortcuts({}, "southpaw")
        self.assertEqual(sc.keys("view.other_routes"), [])

    def test_the_export_dialog_doesnt_remember_them(self):
        from hexmap.ui.export_dialog import DEFAULTS, export_choices
        self.assertNotIn("other_routes", DEFAULTS)
        self.assertNotIn("other_routes", export_choices({"other_routes": False}))

    def test_export_draws_them_faded(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        from hexmap import export
        from hexmap.photos import AIR
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        for h in d.grid_set:
            d.set_paint(h, "#6fa64a")
        surface = d.sheet.level
        d.draw_path("between", edge_line(d, 1, 0, 6), "ps_river")
        d.add_level("Sky", 0)
        for h in d.grid_set:
            d.set_paint(h, AIR)
        with tempfile.TemporaryDirectory() as tmp:
            out = []
            for others in ((), [(surface, 0.28)], [(surface, 0.28)]):
                path = os.path.join(tmp, f"{len(out)}.png")
                parts = (True, True) if len(out) < 2 else (False, True)
                # "As shown": the Sky's air shows the Surface faded (the app's mix).
                export.export_png(path, d, 30, False, "Axial", mix=lambda h, own: "#2f4a2a",
                                  others=others, other_parts=parts)
                out.append(Image.open(path).convert("RGB"))
        plain, faded, off = out
        diff = [xy for xy in ((x, y) for x in range(plain.width) for y in range(plain.height))
                if plain.getpixel(xy) != faded.getpixel(xy)]
        self.assertTrue(diff, "the Surface's river shows in the Sky's export")
        self.assertEqual(plain.tobytes(), off.tobytes(), "routes switched off")


class Step1106HoverRoutesTest(unittest.TestCase):
    """11.06: the hover window's Routes and Portals folds: which routes a hex lists."""

    def doc(self):
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 12, 10))
        return d

    def middle(self, d):
        """A hex two steps inside the map every way."""
        from hexmap.hexmath import DIRECTIONS
        for h in sorted(d.grid_set):
            if all((h[0] + 2 * dq, h[1] + 2 * dr) in d.grid_set for dq, dr in DIRECTIONS):
                return h
        raise AssertionError("no middle hex")

    def away(self, d, c, avoid):
        """A route between hexes from corner c, its first edge between the two hexes at c
        other than `avoid`, then on away from `avoid`: it ends at one of avoid's corners
        without running along any of its sides."""
        from hexmap.paths import corner_hexes, corner_neighbors, edge_hexes, hex_corners
        out = [c]
        while len(out) < 4:
            nxt = [n for n in corner_neighbors(out[-1]) if n not in out
                   and avoid not in (edge_hexes(out[-1], n) or ())
                   and n not in hex_corners(avoid)]
            out.append(nxt[0])
        self.assertNotIn(avoid, {h for a, b in zip(out, out[1:]) for h in edge_hexes(a, b)})
        self.assertIn(avoid, corner_hexes(c))
        return out

    def test_crossing_bordering_and_endpoints(self):
        from hexmap.paths import corner_hexes, hex_corners
        d = self.doc()
        x = self.middle(d)
        c0 = hex_corners(x)[0]
        end_route = d.draw_path("between", self.away(d, c0, x), "ps_trail", name="Goat path")
        side = d.draw_path("between", hex_corners(x)[2:5], "ps_river")
        q, r = x
        cross = d.draw_path("through", [(q - 1, r), x, (q + 1, r)], "ps_sea_route")
        crossing, bordering, ends = d.hex_routes(x)
        self.assertEqual([p.id for p in crossing], [cross])
        self.assertEqual([p.id for p in bordering], [side])
        self.assertEqual([p.id for p in ends], [end_route], "ends at a corner only")
        # The route's other hexes at that corner have it along a side; Through routes are
        # listed on their first and last hex too.
        for h in corner_hexes(c0):
            if h != x:
                self.assertIn(end_route, [p.id for p in d.hex_routes(h)[1]])
        self.assertEqual([p.id for p in d.hex_routes((q - 1, r))[0]], [cross])
        self.assertEqual([p.id for p in d.hex_routes((q + 1, r))[0]], [cross])
        self.assertNotIn(end_route, [p.id for p in d.path_tag_sources(x, "t_village")])
        self.assertNotIn(x, d.paths[end_route].touched(), "no tags from an endpoint route")

    def test_a_route_passing_a_corner_is_never_an_endpoint(self):
        from hexmap.paths import corner_hexes
        d = self.doc()
        pts = edge_line(d, 4, 1, 5)
        pid = d.draw_path("between", pts, "ps_river")
        for c in pts[1:-1]:
            for h in corner_hexes(c):
                if h in d.grid_set:
                    crossing, bordering, ends = d.hex_routes(h)
                    self.assertIn(pid, [p.id for p in bordering])
                    self.assertNotIn(pid, [p.id for p in ends])
        # Each route is listed once, oldest first within each kind.
        a = d.draw_path("between", pts[:3], "ps_stream")
        h = next(iter(set(corner_hexes(pts[1])) & d.grid_set))
        lists = d.hex_routes(h)
        ids = [p.id for kind in lists for p in kind]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual([p.id for p in lists[1]], [pid, a])

    def test_the_lists_follow_route_changes(self):
        from hexmap.paths import hex_corners
        d = self.doc()
        x = self.middle(d)
        self.assertEqual(d.hex_routes(x), ([], [], []))
        first = d.draw_path("between", self.away(d, hex_corners(x)[1], x), "ps_road")
        self.assertEqual([p.id for p in d.hex_routes(x)[2]], [first])
        second = d.draw_path("between", self.away(d, hex_corners(x)[3], x), "ps_wall")
        self.assertEqual([p.id for p in d.hex_routes(x)[2]], [first, second])
        d.delete_path(first)
        self.assertEqual([p.id for p in d.hex_routes(x)[2]], [second])
        d.undo()
        self.assertEqual([p.id for p in d.hex_routes(x)[2]], [first, second])

    def test_the_working_level_only(self):
        from hexmap.paths import hex_corners
        d = self.doc()
        x = self.middle(d)
        d.draw_path("between", hex_corners(x)[:3], "ps_river")
        d.draw_path("between", self.away(d, hex_corners(x)[4], x), "ps_road")
        self.assertTrue(all(d.hex_routes(x)[1:]))
        d.add_level("Sky", 0)
        self.assertEqual(d.hex_routes(x), ([], [], []), "routes of other Levels aren't listed")

    def test_samples(self):
        try:
            from hexmap.ui.hover import SECTIONS, SAMPLE_MAX, route_sample
        except ImportError:
            self.skipTest("tkinter is not available")
        self.assertEqual([k for k, _n in SECTIONS],
                         ["coords", "routes", "portals", "tags", "icons"])
        px = lambda v: int(round(v))   # noqa: E731
        pts, w, b, dash = route_sample(("#d2b27c", 0.12, "solid", True, "#3b2f22"), px)
        self.assertGreater(b, w, "a border is wider than its line")
        self.assertIsNone(dash)
        self.assertEqual(len(pts), 4, "one short straight stroke")
        _pts, w, b, dash = route_sample(("#b08d5e", 0.06, "dashed", False, "#000000"), px)
        self.assertEqual(b, 0)
        self.assertTrue(dash)
        pts, w, _b, _d = route_sample(("#1f7a80", 0.14, "wavy", False, "#000000"), px)
        self.assertGreater(len(pts), 4, "a wave")
        self.assertTrue(any(v != 0 for v in pts[1::2]))
        _pts, w, _b, _d = route_sample(("#ffffff", 0.6, "solid", False, "#000000"), px)
        self.assertLessEqual(w, SAMPLE_MAX, "as wide as a line of text allows")


class Step1107HoverRouteKindsTest(unittest.TestCase):
    """11.07: View > Routes in the Hover Window."""

    def test_settings_and_commands(self):
        from hexmap import shortcuts
        from hexmap.settings import DEFAULTS
        for kind in ("crossing", "bordering", "endpoints"):
            self.assertIs(DEFAULTS[f"hover_{kind}"], True, "all three on to start")
        commands = {c[0]: (c[2], c[3]) for c in shortcuts.COMMANDS}
        for kind in ("crossing", "bordering", "endpoints"):
            self.assertEqual(commands[f"view.hover_{kind}"], ("View", ()), "no default keys")
            for layout in ("orthodox", "southpaw"):
                self.assertEqual(shortcuts.Shortcuts({}, layout).keys(f"view.hover_{kind}"), [])
        try:
            from hexmap.ui.hover import ROUTE_KINDS
        except ImportError:
            self.skipTest("tkinter is not available")
        self.assertEqual(ROUTE_KINDS, (("crossing", "Crossing"), ("bordering", "Bordering"),
                                       ("endpoints", "Endpoints")))


class Step1108FieldRulesTest(unittest.TestCase):
    """11.08: a new hex field on other hexes: the model."""

    def setUp(self):
        from hexmap.palettes import BUILTIN_PALETTES
        self.d = d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 10, 8))
        self.terrain = BUILTIN_PALETTES[0]
        self.hexes = sorted(d.grid_set)

    def paint(self, h, name):
        sw = next(s for s in self.terrain.swatches if s.name == name)
        self.d.set_paint(h, sw.fill, link=(self.terrain.id, sw.id))

    def names(self, h):
        return [f.name for f, _owner in self.d.hex_fields(h)]

    def field(self, name="Explored"):
        from hexmap.model import FieldDef, new_id
        return FieldDef(new_id("f"), name, "bool")

    def test_no_is_this_hex_only(self):
        from hexmap.model import FIELD_NO
        d, hs = self.d, self.hexes
        self.paint(hs[1], "meadow")
        d.add_hex_field([hs[0]], self.field(), FIELD_NO)
        self.assertEqual(d.field_rules, [])
        self.assertIn("Explored", self.names(hs[0]))
        self.assertNotIn("Explored", self.names(hs[1]))
        self.assertEqual(d.cells[hs[0]].local_fields[0].name, "Explored")

    def test_all_reaches_every_painted_hex_now_and_later(self):
        from hexmap.model import FIELD_ALL
        from hexmap.photos import AIR, VOID
        d, hs = self.d, self.hexes
        for h in hs[1:6]:
            self.paint(h, "meadow")
        d.set_paint(hs[6], AIR)
        d.set_paint(hs[7], VOID)
        d.assign_tag([hs[8]], "t_village")   # tagged, not painted
        reach = d.field_reach([hs[0]])
        self.assertEqual(reach.count(FIELD_ALL), 5, "the painted hexes, not this one")
        f = self.field()
        d.add_hex_field([hs[0]], f, FIELD_ALL)
        for h in hs[:6]:
            self.assertIn("Explored", self.names(h))
        for h in hs[6:10]:
            self.assertNotIn("Explored", self.names(h), "Air, Void, blank and unpainted")
        self.paint(hs[9], "forest")
        self.assertIn("Explored", self.names(hs[9]), "a hex painted later gets it")
        # Each hex keeps its own value; a new one starts with none (the field's default).
        d.set_field([hs[1]], f.id, True)
        self.assertEqual(d.cells[hs[1]].fields[f.id], True)
        self.assertNotIn(f.id, d.cells[hs[2]].fields)
        # Other Levels and Scales.
        sky = d.add_level("Sky", 0)
        self.paint(hs[3], "meadow")
        self.assertIn("Explored", self.names(hs[3]), "each Level")
        d.show_sheet((d.levels[-1].id, 0))
        self.assertNotEqual(d.sheet.level, sky)
        d.add_scale("Street", 5)
        d.dive(hs[2])
        small = next(iter(d.focus_hexes()))
        self.assertIn("Explored", self.names(small), "a small hex under a painted one")

    def test_this_level_only(self):
        from hexmap.model import FIELD_ALL
        d, hs = self.d, self.hexes
        surface = d.sheet.level
        self.paint(hs[1], "meadow")
        sky = d.add_level("Sky", 0)
        self.assertEqual(d.sheet.level, sky)
        self.paint(hs[1], "meadow")
        self.paint(hs[2], "meadow")
        d.add_hex_field([hs[0]], self.field(), FIELD_ALL, level=sky)
        self.assertIn("Explored", self.names(hs[1]))
        self.assertEqual(d.field_reach([hs[0]]).count(FIELD_ALL, level=sky), 2)
        self.assertEqual(d.field_reach([hs[0]]).count(FIELD_ALL), 3)
        d.show_sheet((surface, 0))
        self.assertNotIn("Explored", self.names(hs[1]), "this Level only")
        # Deleting the Level takes its field rules with it (undoably).
        d.delete_level(sky)
        self.assertEqual(d.field_rules, [])
        d.undo()
        self.assertEqual(len(d.field_rules), 1)

    def test_some_counts_children_however_the_hex_got_them(self):
        from hexmap.model import FIELD_SOME, Change
        from hexmap.rules import Condition, Group, Rule
        d, hs = self.d, self.hexes
        d.assign_tag([hs[1]], "t_village")          # by hand, a child of settlement
        self.paint(hs[2], "forest")                 # from the swatch
        self.paint(hs[3], "meadow")
        d.rules.append(Rule("r_t", "Town", True, Group("and", [Condition("tag", "t_meadow")]),
                            "t_town", tag_names={"t_town": "town"}))
        d._normalize_membership(d.priority)
        d._emit(Change(rules=True, tags=True))
        self.assertIn("t_town", d.all_tags(hs[3]), "from a rule")
        reach = d.field_reach([hs[0]])
        self.assertEqual(reach.count(FIELD_SOME, ["t_settlement"]), 2, "village and town")
        self.assertEqual(reach.count(FIELD_SOME, ["t_forest"]), 1)
        self.assertEqual(reach.count(FIELD_SOME, ["t_forest", "t_settlement"]), 3)
        self.assertEqual(reach.count(FIELD_SOME, []), 0)
        d.add_hex_field([hs[0]], self.field(), FIELD_SOME, ["t_settlement"])
        self.assertIn("Explored", self.names(hs[0]), "the hex it was made for")
        self.assertIn("Explored", self.names(hs[1]))
        self.assertIn("Explored", self.names(hs[3]))
        self.assertNotIn("Explored", self.names(hs[2]))
        d.assign_tag([hs[4]], "t_city")
        self.assertIn("Explored", self.names(hs[4]), "a hex tagged later gets it")

    def test_one_undo_step_and_removing(self):
        from hexmap.model import FIELD_ALL
        d, hs = self.d, self.hexes
        for h in hs[1:4]:
            self.paint(h, "meadow")
        d.seal_history()
        f = self.field()
        d.add_hex_field([hs[0]], f, FIELD_ALL)
        d.set_field([hs[2]], f.id, True)
        d.undo()
        d.undo()
        self.assertEqual(d.field_rules, [])
        self.assertNotIn(hs[0], d.cells, "one step: the hex it was made for is clean again")
        d.redo()
        self.assertTrue(d.field_rules and d.cells[hs[0]].rule_fields == [f.id])
        d.redo()
        # Off one hex: it stays off, though it still qualifies.
        d.remove_hex_field([hs[1]], f.id)
        self.assertNotIn("Explored", self.names(hs[1]))
        self.assertEqual(d.cells[hs[1]].no_fields, [f.id])
        self.paint(hs[1], "forest")
        self.assertNotIn("Explored", self.names(hs[1]))
        # Off the one it was made for.
        d.remove_hex_field([hs[0]], f.id)
        self.assertNotIn("Explored", self.names(hs[0]))
        # Off every hex: the rule and its values go; undo brings them back.
        d.remove_hex_field([hs[2]], f.id, everywhere=True)
        self.assertEqual(d.field_rules, [])
        self.assertNotIn(f.id, d.cells[hs[2]].fields)
        self.assertNotIn(hs[0], d.cells)
        d.undo()
        self.assertEqual(d.cells[hs[2]].fields[f.id], True)
        self.assertIn("Explored", self.names(hs[3]))

    def test_changing_a_rule_and_the_tag_editor_list(self):
        from hexmap.model import FIELD_ALL, FIELD_SOME, FieldDef
        d, hs = self.d, self.hexes
        self.paint(hs[1], "forest")
        f = self.field()
        d.add_hex_field([hs[0]], f, FIELD_SOME, ["t_forest"])
        self.assertEqual([r.id for r in d.tag_field_rules("t_forest")], [f.id])
        self.assertEqual(d.tag_field_rules("t_meadow"), [])
        child = next(t for t, tag in d.tags.items() if tag.parent == "t_forest") \
            if any(tag.parent == "t_forest" for tag in d.tags.values()) else None
        if child:
            self.assertEqual([r.id for r in d.tag_field_rules(child)], [f.id], "its children")
        d.set_field_rule(f.id, field=FieldDef("other", "Visited", "bool"), reach=FIELD_ALL)
        rule = d.field_rule(f.id)
        self.assertEqual((rule.field.id, rule.field.name, rule.reach), (f.id, "Visited", "all"))
        self.assertIn("Visited", self.names(hs[1]))
        d.undo()
        self.assertEqual(d.field_rule(f.id).field.name, "Explored")

    def test_saved_and_kept_by_older_builds(self):
        from hexmap import storage
        from hexmap.model import FIELD_SOME, Cell
        d, hs = self.d, self.hexes
        self.paint(hs[1], "forest")
        f = self.field()
        d.add_hex_field([hs[0]], f, FIELD_SOME, ["t_forest"], level=d.sheet.level)
        d.remove_hex_field([hs[1]], f.id)
        data = storage.map_to_dict(d)
        again = Document(starter_library())
        again.load(storage.dict_to_mapdata(json.loads(json.dumps(data))))
        self.assertEqual([r.to_dict() for r in again.field_rules],
                         [r.to_dict() for r in d.field_rules])
        self.assertEqual(again.cells[hs[0]].rule_fields, [f.id])
        self.assertEqual(again.cells[hs[1]].no_fields, [f.id])
        # An older build knows neither key: they ride along as unknown keys.
        from hexmap.model import FieldRule
        old_map, old_cell = storage.KNOWN_MAP_KEYS, Cell.KNOWN
        old_read = FieldRule.__dict__["from_dict"]
        try:
            storage.KNOWN_MAP_KEYS = tuple(k for k in old_map if k != "field_rules")
            Cell.KNOWN = tuple(k for k in old_cell if k not in ("rule_fields", "no_fields"))
            FieldRule.from_dict = classmethod(lambda cls, x: None)
            older = Document(starter_library())
            older.load(storage.dict_to_mapdata(json.loads(json.dumps(data))))
            self.assertEqual(older.field_rules, [])
            self.assertIn("field_rules", older.extra)
            self.assertEqual(older.cells[hs[0]].extra.get("rule_fields"), [f.id])
            kept = json.loads(json.dumps(storage.map_to_dict(older)))
        finally:
            storage.KNOWN_MAP_KEYS, Cell.KNOWN = old_map, old_cell
            FieldRule.from_dict = old_read
        back = Document(starter_library())
        back.load(storage.dict_to_mapdata(kept))
        self.assertEqual(len(back.field_rules), 1)
        self.assertEqual(back.cells[hs[1]].no_fields, [f.id])

    def test_the_count_is_fast(self):
        from hexmap.model import FIELD_ALL, FIELD_SOME
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 100, 100))
        hs = sorted(d.grid_set)
        terrain = self.terrain
        sws = [s for s in terrain.swatches][:6]
        for i, h in enumerate(hs):
            sw = sws[i % len(sws)]
            d.set_paint(h, sw.fill, link=(terrain.id, sw.id))
        surface = d.sheet.level
        d.add_level("Sky", 0)
        d.show_sheet((surface, 0))
        reach = d.field_reach([hs[0]])
        reach.count(FIELD_SOME, ["t_forest"])   # works each Level out once
        start = time.perf_counter()
        for tags in (["t_forest"], ["t_forest", "t_meadow"], ["t_biome"], ["t_hills"]):
            reach.count(FIELD_SOME, tags)
            reach.count(FIELD_ALL)
        each = (time.perf_counter() - start) / 4
        self.assertLess(each, 0.05, f"{each * 1000:.1f} ms a tick")
        self.assertEqual(reach.count(FIELD_ALL), 9999)


class Step1110CropTest(unittest.TestCase):
    """11.10: cropping image layers: the model and drawing."""

    ASSET = "0123456789abcdef.png"

    def setUp(self):
        sys.path.insert(0, os.path.dirname(__file__))
        from helpers import tiny_png
        self.d = Document(starter_library())
        self.d.new_map(GridSpec("Rectangle", True, 10, 8))
        self.iid = self.d.add_image("Ref", self.ASSET, tiny_png(40, 20), (40, 20),
                                    (2.0, 3.0, 8.0, 4.0))

    def im(self):
        return self.d.image_layer(self.iid)

    def near(self, a, b, places=6):
        self.assertEqual(len(a), len(b))
        for x, y in zip(a, b):
            self.assertAlmostEqual(x, y, places=places)

    def test_the_numbers_on_a_rotated_image(self):
        from hexmap.images import ImageLayer
        im = ImageLayer("a", "A", "x", (400, 200), 1.0, 2.0, 8.0, 4.0, 30)
        whole = im.full_corners()
        im.set_crop((0.25, 0.0, 0.0, 0.5))
        # The part left: 6 by 2, its centre 1 right and 1 up in the picture's own frame.
        self.near(im.place, (1 + math.cos(math.radians(30)) + 0.5,
                             2 + 0.5 - math.cos(math.radians(30)), 6.0, 2.0, 30.0))
        self.near(im.full_place(), (1.0, 2.0, 8.0, 4.0, 30.0))   # the picture stays put
        # Its corners lie on the whole picture's sides: top right and bottom right are
        # a quarter and half way along them.
        tl, tr, br, bl = im.corners()
        wtl, wtr, wbr, wbl = whole
        self.near(tr, wtr)
        self.near(tl, (wtl[0] + 0.25 * (wtr[0] - wtl[0]), wtl[1] + 0.25 * (wtr[1] - wtl[1])))
        self.near(br, (wtr[0] + 0.5 * (wbr[0] - wtr[0]), wtr[1] + 0.5 * (wbr[1] - wtr[1])))
        # Moving, resizing and turning act on the part left; the shares stay.
        im.set_place(5.0, 5.0, 12.0, 4.0, 30.0)
        self.assertEqual(im.crop, (0.25, 0.0, 0.0, 0.5))
        self.near(im.full_place()[2:4], (16.0, 8.0))
        # Reset brings the whole picture back where it lies.
        full = im.full_place()
        im.set_crop((0, 0, 0, 0))
        self.near(im.place, full)
        self.assertFalse(im.cropped)

    def test_crops_are_kept_sane(self):
        from hexmap.images import MIN_LEFT, clean_crop, crop_box
        self.assertEqual(clean_crop("nonsense"), (0.0, 0.0, 0.0, 0.0))
        left, top, right, bottom = clean_crop((0.8, -1, 0.8, 0.2))
        self.assertAlmostEqual(left + right, 1 - MIN_LEFT)
        self.assertEqual((top, bottom), (0.0, 0.2))
        self.assertEqual(crop_box((40, 20), (0.25, 0.0, 0.0, 0.5)), (10, 0, 40, 10))
        self.assertEqual(crop_box((4, 2), (0.49, 0.0, 0.5, 0.0)), (2, 0, 3, 2), "a pixel")

    def test_one_undo_step_each_and_locked_images(self):
        d = self.d
        d.seal_history()
        self.assertTrue(d.set_image_crop(self.iid, (0.1, 0.2, 0.3, 0.0)))
        self.assertEqual(d.next_undo().label, "Crop image")
        self.assertFalse(d.set_image_crop(self.iid, (0.1, 0.2, 0.3, 0.0)), "no change")
        self.assertTrue(d.set_image_crop(self.iid, (0, 0, 0, 0)))
        self.assertEqual(d.next_undo().label, "Reset crop")
        d.undo()
        self.assertEqual(self.im().crop, (0.1, 0.2, 0.3, 0.0))
        d.undo()
        self.assertFalse(self.im().cropped)
        self.near(self.im().place, (2.0, 3.0, 8.0, 4.0, 0.0))
        d.set_image_locked(self.iid, True)
        self.assertFalse(d.set_image_crop(self.iid, (0.1, 0, 0, 0)), "locked")

    def test_saved_and_kept_by_older_builds(self):
        from hexmap.images import ImageLayer
        d = self.d
        d.set_image_crop(self.iid, (0.25, 0.0, 0.0, 0.5))
        data = storage.map_to_dict(d)
        saved = next(x for x in data["image_layers"] if x["id"] == self.iid)
        # The file has the whole picture's place, so an older build draws it whole.
        self.assertEqual((saved["x"], saved["y"], saved["width"], saved["height"]),
                         (2.0, 3.0, 8.0, 4.0))
        self.assertEqual(saved["crop"], [0.25, 0.0, 0.0, 0.5])
        again = Document(starter_library())
        again.load(storage.dict_to_mapdata(json.loads(json.dumps(data))))
        self.assertEqual(again.image_layer(self.iid).crop, (0.25, 0.0, 0.0, 0.5))
        self.near(again.image_layer(self.iid).place, self.im().place, 4)
        known = ImageLayer.KNOWN
        try:
            ImageLayer.KNOWN = tuple(k for k in known if k != "crop")
            old = ImageLayer.from_dict(dict(saved, crop=None))
            old.extra["crop"] = saved["crop"]   # what an older build keeps
            self.assertEqual(old.place, (2.0, 3.0, 8.0, 4.0, 0.0))
            kept = old.to_dict()
        finally:
            ImageLayer.KNOWN = known
        self.assertEqual(kept["crop"], [0.25, 0.0, 0.0, 0.5])
        back = ImageLayer.from_dict(kept)
        self.assertEqual(back.crop, (0.25, 0.0, 0.0, 0.5))

    def test_only_the_cropped_part_is_kept_and_drawn(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        import io
        from hexmap.image_render import transformed
        from hexmap.ui.image_tiles import ImageTiles
        # Left half red, right half blue.
        pic = Image.new("RGB", (40, 20), (255, 0, 0))
        pic.paste((0, 0, 255), (20, 0, 40, 20))
        buf = io.BytesIO()
        pic.save(buf, "PNG")
        tiles = ImageTiles(None, lambda asset: buf.getvalue())
        whole = tiles.mips_of("a.png")
        half = tiles.mips_of("a.png", (0.5, 0.0, 0.0, 0.0))
        self.assertEqual(whole.levels[0].size, (40, 20))
        self.assertEqual(half.levels[0].size, (20, 20), "only the part left is kept")
        self.assertIs(tiles.mips_of("a.png", (0.5, 0.0, 0.0, 0.0)), half)
        d = self.d
        d.set_image_crop(self.iid, (0.5, 0.0, 0.0, 0.0))
        im = self.im()
        f = 10.0
        x0, y0 = (im.x - im.width / 2) * f, (im.y - im.height / 2) * f
        out, cover = transformed(half.levels[0], im, f, int(x0) - 5, int(y0) - 5,
                                 int(im.width * f) + 10, int(im.height * f) + 10)
        box = cover.getbbox()
        self.assertLessEqual(abs((box[2] - box[0]) - im.width * f), 2, "the part left only")
        colors = {out.getpixel((x, y)) for x in range(box[0] + 2, box[2] - 2)
                  for y in range(box[1] + 2, box[3] - 2)}
        self.assertEqual(colors, {(0, 0, 255)}, "the blue half, where it lay")
        self.assertAlmostEqual(im.x, 4.0)   # the right half of a picture 8 wide at x 2


class Step1111CropModeTest(unittest.TestCase):
    """11.11: crop mode's drags."""

    def test_sides_corners_and_sliding(self):
        try:
            from hexmap.ui.image_handles import crop_drag
        except ImportError:
            self.skipTest("tkinter is not available")
        from hexmap.images import MIN_LEFT
        start = (0.1, 0.2, 0.3, 0.0)
        # A side moves that side only; past the far side it stops at the minimum.
        self.assertEqual(crop_drag("side", 3, start, (0.1, 0.5), (0.25, 0.9)),
                         (0.25, 0.2, 0.3, 0.0))
        left = crop_drag("side", 3, start, (0.1, 0.5), (0.95, 0.5))[0]
        self.assertAlmostEqual(left, 1 - 0.3 - MIN_LEFT)
        self.assertEqual(crop_drag("side", 1, start, (0.7, 0.5), (1.4, 0.5)),
                         (0.1, 0.2, 0.0, 0.0), "no further than the picture's edge")
        # A corner moves its two sides.
        self.assertEqual(crop_drag("corner", 2, start, (0.7, 1.0), (0.6, 0.75)),
                         (0.1, 0.2, 0.4, 0.25))
        self.assertEqual(crop_drag("corner", 0, start, (0.1, 0.2), (0.0, 0.1)),
                         (0.0, 0.1, 0.3, 0.0))
        # Sliding keeps the frame's size and stays inside the picture.
        got = crop_drag("slide", None, start, (0.5, 0.5), (0.6, 0.4))
        self.assertAlmostEqual(got[0], 0.2)
        self.assertAlmostEqual(got[2], 0.2)
        self.assertAlmostEqual(got[1], 0.1)
        self.assertAlmostEqual(got[3], 0.1)
        self.assertEqual(crop_drag("slide", None, start, (0.5, 0.5), (2.0, -2.0)),
                         (0.4, 0.0, 0.0, 0.2))


class Step1112ShadowsTest(unittest.TestCase):
    """11.12: drop shadows: the model."""

    def heights(self, me=(0, 0.0), around=(1, 1.0)):
        from hexmap.hexmath import DIRECTIONS
        table = {(0, 0): me}
        for dq, dr in DIRECTIONS:
            table[(dq, dr)] = around
        return table.get

    def test_which_sides_for_each_light(self):
        from hexmap.shadows import ABOVE, FACING, LIGHTS, ShadowSettings, bands, sides
        for pointy in (True, False):
            for light in LIGHTS:
                got = {k for k, _w in bands((0, 0), self.heights(), pointy,
                                             ShadowSettings(light))}
                if light == ABOVE:
                    self.assertEqual(got, set(range(6)), "from above: every side")
                    continue
                a = math.radians(30 * light)
                v = (math.sin(a), -math.cos(a))
                want = {k for k, (_d, out) in enumerate(sides(pointy))
                        if out[0] * v[0] + out[1] * v[1] > FACING}
                self.assertEqual(got, want, (pointy, light))
                # On pointy-top maps Top is a corner (two sides face it), on flat-top a
                # side (three do: it and the two beside it).
                corner = (light % 2 == 0) == pointy
                self.assertEqual(len(got), 2 if corner else 3, (pointy, light))
        # The neighbors match the sides: the hex beside side k is the one that way.
        from hexmap.hexmath import hex_to_pixel
        for pointy in (True, False):
            for (dq, dr), out in sides(pointy):
                x, y = hex_to_pixel(dq, dr, 1.0, pointy)
                d = math.hypot(x, y)
                self.assertAlmostEqual(x / d, out[0], places=6)
                self.assertAlmostEqual(y / d, out[1], places=6)

    def test_heights_and_trees(self):
        from hexmap.shadows import ABOVE, ShadowSettings, bands, height
        self.assertIsNone(height(None, True, True), "no elevation: casts and takes none")
        self.assertEqual(height(1, True, True), (1, 1.5))
        self.assertEqual(height(1, True, False), (1, 1.0), "tree shadows off")
        self.assertEqual(bands((0, 0), self.heights(around=None), True, ShadowSettings()), [])
        # Flat ground has none; higher ground casts onto lower; a chasm gets the shadow
        # of the ground around it.
        self.assertEqual(bands((0, 0), self.heights((1, 1.0), (1, 1.0)), True,
                               ShadowSettings(ABOVE)), [])
        self.assertEqual(bands((0, 0), self.heights((1, 1.0), (0, 0.0)), True,
                               ShadowSettings(ABOVE)), [])
        self.assertEqual(len(bands((0, 0), self.heights((-1, -1.0), (0, 0.0)), True,
                                   ShadowSettings(ABOVE))), 6)
        # Higher only by the half level: a tree shadow, with its own light when Unique.
        trees = self.heights((0, 0.0), (0, 0.5))
        self.assertEqual({w for _k, w in bands((0, 0), trees, True, ShadowSettings(ABOVE))},
                         {0.09})
        both = ShadowSettings(0, tree_light=ABOVE, tree_width="same")
        self.assertEqual(len(bands((0, 0), trees, True, both)), 6)
        self.assertEqual({w for _k, w in bands((0, 0), trees, True, both)}, {0.16})
        self.assertEqual(len(bands((0, 0), self.heights((0, 0.0), (1, 1.0)), True, both)), 2,
                         "elevation shadows keep the main light")
        # A drop of one and a half (half a level of it from trees) is an elevation one.
        self.assertEqual({round(w, 6) for _k, w in bands((0, 0), self.heights((0, 0.0),
                                                                             (1, 1.5)), True,
                                                          ShadowSettings(ABOVE))}, {0.19})

    def test_widths(self):
        from hexmap.shadows import GROWS, SAME, width_share
        self.assertEqual([round(width_share(d, GROWS), 6) for d in (0.5, 1, 2, 3, 9)],
                         [0.09, 0.14, 0.24, 0.34, 0.45])
        self.assertEqual({width_share(d, SAME) for d in (0.5, 1, 4)}, {0.16})

    def test_band_shapes_join_and_miter(self):
        from hexmap.hexmath import corner_offsets
        from hexmap.shadows import band_shapes
        self.assertEqual(band_shapes(0, 0, 10, True, []), [])
        # Two sides side by side: one shape, so their corner doesn't darken twice.
        two = band_shapes(0, 0, 10, True, [(4, 0.2), (5, 0.2)])
        self.assertEqual(len(two), 1)
        pts = list(zip(two[0][0::2], two[0][1::2]))
        self.assertEqual(len(pts), 6, "three outer corners, three inner")
        # The inner corner between them is on the corner's miter, w / sin 60 in.
        corner = corner_offsets(10, True)[5]
        inner = pts[4]
        self.assertAlmostEqual(math.hypot(inner[0] - corner[0], inner[1] - corner[1]),
                               2 / math.sin(math.radians(60)), places=6)
        self.assertAlmostEqual(math.atan2(inner[1], inner[0]),
                               math.atan2(corner[1], corner[0]), places=6)
        # A free end keeps its full width and lies along the next side (12.06; Stage 11
        # narrowed it into the corner on the miter).
        one = band_shapes(0, 0, 10, True, [(0, 0.2)])
        p = list(zip(one[0][0::2], one[0][1::2]))
        c = corner_offsets(10, True)
        for outer, inner, side_end in ((p[0], p[-1], c[5]), (p[1], p[2], c[2])):
            # inner lies on the line from the outer corner along the unbanded side
            dx, dy = side_end[0] - outer[0], side_end[1] - outer[1]
            ix, iy = inner[0] - outer[0], inner[1] - outer[1]
            self.assertAlmostEqual(dx * iy - dy * ix, 0.0, places=6)
            self.assertAlmostEqual(math.hypot(ix, iy), 2 / math.sin(math.radians(60)), places=6)
        # Apart: a shape each; all round: two shapes meeting at their ends.
        self.assertEqual(len(band_shapes(0, 0, 10, True, [(0, .1), (2, .1), (4, .1)])), 3)
        ring = band_shapes(0, 0, 10, False, [(k, 0.1 + 0.02 * k) for k in range(6)])
        self.assertEqual(len(ring), 2)
        a = list(zip(ring[0][0::2], ring[0][1::2]))
        b = list(zip(ring[1][0::2], ring[1][1::2]))
        for x, y in (a[0], a[-1], a[3], a[4]):
            self.assertTrue(any(math.hypot(x - u, y - v) < 1e-9 for u, v in b))

    def test_clip_for_split_hexes(self):
        from hexmap.shadows import clip
        square = [0, 0, 10, 0, 10, 10, 0, 10]
        self.assertEqual(clip(square, [(20, 20), (30, 20), (30, 30)]), [])
        half = clip(square, [(5, -5), (20, -5), (20, 20), (5, 20)])
        xs = half[0::2]
        self.assertEqual((min(xs), max(xs)), (5.0, 10))

    def test_on_once_and_remembered(self):
        from hexmap.settings import DEFAULTS, SHADING_UPDATE, Settings, run_view_updates
        self.assertIs(DEFAULTS["elevation_shading"], True)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "settings.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"elevation_shading": False}, f)   # however it got there
            s = Settings(path)
            self.assertTrue(run_view_updates(s))
            self.assertIs(s.get("elevation_shading"), True)
            self.assertEqual(s.get("view_updates"), [SHADING_UPDATE])
            s.set("elevation_shading", False)   # turned off later: kept
            self.assertFalse(run_view_updates(s))
            self.assertIs(s.get("elevation_shading"), False)

    def test_lightness_shading_is_gone(self):
        from hexmap import colors
        self.assertFalse(hasattr(colors, "elevation_shade"))
        self.assertFalse(hasattr(colors, "SHADE_STEP"))


class Step1113ShadingMenuTest(unittest.TestCase):
    """The Elevation Shading window's pieces that need no window: the lights' names,
    stepping, where a click goes, the keys and the preview's cluster."""

    POINTY = ["Top", "Upper right side", "Upper right corner", "Right", "Lower right corner",
              "Lower right side", "Bottom", "Lower left side", "Lower left corner", "Left",
              "Upper left corner", "Upper left side"]

    def test_names_follow_the_orientation(self):
        from hexmap.shadows import ABOVE, is_corner, light_name
        self.assertEqual([light_name(k, True) for k in range(12)], self.POINTY)
        flat = [light_name(k, False) for k in range(12)]
        swap = {"corner": "side", "side": "corner"}
        self.assertEqual(flat, [" ".join(n.split()[:-1] + [swap[n.split()[-1]]])
                                if n.split()[-1] in swap else n for n in self.POINTY])
        for pointy in (True, False):
            names = [light_name(k, pointy) for k in list(range(12)) + [ABOVE]]
            self.assertEqual(len(set(names)), 13)
            self.assertEqual(names[-1], "All sides (from above)")
        self.assertTrue(is_corner(0, True), "on pointy-top maps Top is a corner")
        self.assertFalse(is_corner(0, False), "on flat-top maps it is a side")
        self.assertFalse(is_corner(ABOVE, True))

    def test_stepping(self):
        from hexmap.shadows import ABOVE, step_light
        self.assertEqual(step_light(0, 1), 1)
        self.assertEqual(step_light(0, -1), 11)
        self.assertEqual(step_light(11, 1), 0)
        self.assertEqual(step_light(ABOVE, 1), 0, "from the middle back to Top")
        self.assertEqual(step_light(ABOVE, -1), 0)

    def test_where_a_click_goes(self):
        from hexmap.shadows import ABOVE
        from hexmap.ui.shading_panel import MIDDLE, light_at, spot
        r = 34
        self.assertEqual(light_at(0, 0, r), ABOVE)
        self.assertEqual(light_at(r * MIDDLE - 1, 0, r), ABOVE)
        self.assertEqual(light_at(0, -50, r), 0)
        self.assertEqual(light_at(50, 0, r), 3)
        self.assertEqual(light_at(0, 50, r), 6)
        self.assertEqual(light_at(-50, 0, r), 9)
        for pointy in (True, False):
            for k in range(12):
                x, y = spot(k, r, pointy)
                self.assertEqual(light_at(x, y, r), k, "each spot picks itself")
                corner = math.hypot(x, y) > r - 0.01
                self.assertEqual(corner, k % 2 == (0 if pointy else 1))
        self.assertEqual(spot(ABOVE, r, True), (0.0, 0.0))

    def test_keys_mirror(self):
        from hexmap.shortcuts import ORTHODOX, SOUTHPAW
        from hexmap.ui.shading_panel import picker_keys
        self.assertEqual(picker_keys(ORTHODOX), ("a", "d"))
        self.assertEqual(picker_keys(SOUTHPAW), ("k", "semicolon"))

    def test_the_preview_cluster(self):
        from hexmap.hexmath import hex_neighbors
        from hexmap.shadows import ShadowSettings, bands, height
        from hexmap.ui.shading_panel import PREVIEW, preview_looks
        self.assertEqual(len(PREVIEW), 19)
        kinds = set(PREVIEW.values())
        self.assertEqual(kinds, {"meadow", "forest", "hills", "mountain", "high peaks"})
        for kind in kinds:   # each touches all four others
            touching = {PREVIEW[n] for h, k in PREVIEW.items() if k == kind
                        for n in hex_neighbors(h) if n in PREVIEW}
            self.assertEqual(touching - {kind}, kinds - {kind}, kind)
        looks = preview_looks()
        self.assertEqual(looks["mountain"], ("#8c7b6b", (2, False)))
        self.assertEqual(looks["forest"], ("#3e8a45", (0, True)))
        self.assertEqual(looks["high peaks"][1], (3, False))
        settings = ShadowSettings()
        heights = {h: height(*looks[k][1], settings.trees) for h, k in PREVIEW.items()}
        self.assertEqual(bands((0, 0), heights.get, True, settings), [],
                         "the high peaks are the highest")
        below = bands((0, 1), heights.get, True, settings)
        self.assertTrue(below, "the meadow below the peaks takes their shadow")


class Step1114PatternIconsTest(unittest.TestCase):
    """11.14: pattern icons: the files, the marks, the colors, the icon and its file
    form, the two icon palettes, cutting to the hex and export."""

    def pattern_icon(self, key="mountain", **kw):
        from hexmap.icons import PATTERN, Icon
        return Icon(shape=PATTERN, pattern=key, fill=None, outline=None, **kw)

    def test_both_files_load_whole(self):
        from hexmap.patterns import FILES, HERE, LINE_SHARE, PATTERNS
        raw = {}
        for name in FILES:
            with open(os.path.join(HERE, name), encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["line_width"], 3.4)
            for key, p in data["patterns"].items():
                raw.setdefault(key, p)
        # The swatch patterns (13.02's landmarks are pattern icons too, "landmark/...").
        swatch_patterns = {k: p for k, p in PATTERNS.items() if not k.startswith("landmark/")}
        self.assertEqual(len(swatch_patterns), 34)
        with_marks = [k for k, p in swatch_patterns.items() if p.marks]
        self.assertEqual(len(with_marks), 33)
        self.assertEqual([k for k, p in PATTERNS.items() if not p.marks], ["solid-rock"])
        self.assertEqual(PATTERNS["chasm"].group, "overworld", "one chasm for both")
        self.assertAlmostEqual(LINE_SHARE, 0.017)
        for key, p in swatch_patterns.items():
            self.assertEqual(p.side, raw[key]["side"], key)
            self.assertEqual(p.name, raw[key]["name"], key)
            # Every mark is read, and lies inside the pattern's hex.
            self.assertGreaterEqual(len(p.marks), len(raw[key]["marks"]), key)
            for m in p.marks:
                for x, y in m.points:
                    self.assertLess(math.hypot(x, y), 1.0, key)
        dots = [m for m in PATTERNS["beach"].marks if m.filled]
        self.assertEqual(len(dots), 44, "beach's sand dots are filled")
        self.assertTrue(all(m.closed for m in dots))

    def test_path_data(self):
        from hexmap.patterns import parse_path
        (pts, closed), = parse_path("M0 0 L10 0 L10 10")
        self.assertEqual(pts, [(0, 0), (10, 0), (10, 10)])
        self.assertFalse(closed)
        (pts, closed), = parse_path("M 1 1 l 2 0 v 3 Z")
        self.assertEqual(pts, [(1, 1), (3, 1), (3, 4)])
        self.assertTrue(closed)
        (pts, _), = parse_path("M0 0 C0 10 10 10 10 0")
        self.assertEqual(pts[-1], (10, 0))
        self.assertAlmostEqual(max(y for _x, y in pts), 7.5, places=1)
        (pts, _), = parse_path("M0 0 Q5 10 10 0")
        self.assertAlmostEqual(max(y for _x, y in pts), 5.0, places=1)
        (pts, _), = parse_path("M-5 0 A5 5 0 1 0 5 0")   # half a circle, below (y down)
        self.assertEqual(pts[-1], (5, 0))
        for x, y in pts:
            self.assertAlmostEqual(math.hypot(x, y), 5.0, places=6)
        self.assertGreater(max(y for _x, y in pts), 4.9)
        self.assertEqual(len(parse_path("M0 0 L1 1 M5 5 L6 6")), 2, "two subpaths")

    def test_worked_out_colors(self):
        from hexmap.patterns import DARKER, LIGHTER, mark_color
        self.assertEqual(mark_color("#8c7b6b", DARKER), "#766250")   # mountain
        self.assertEqual(mark_color("#8f7f6c", DARKER), "#786651")   # Muted Terrain's
        self.assertEqual(mark_color("#2d4f86", LIGHTER), "#587fc0")  # deep water
        self.assertEqual(mark_color("#5b6f7a", LIGHTER), "#8ca3b0")  # Muted Terrain's
        # Under 0.3 brightness the lighter side adds 0.28.
        self.assertEqual(mark_color("#2b2424", LIGHTER), "#726363")  # chasm

    def test_the_icon_and_its_file_form(self):
        from hexmap.icons import PATTERN, Icon, hit_test, unit_box
        icon = self.pattern_icon(name="mountain")
        self.assertEqual((icon.shape, icon.pattern, icon.side), (PATTERN, "mountain", "darker"))
        d = icon.to_dict()
        # Older builds see an empty text icon (drawn as nothing) and keep the two keys.
        self.assertEqual((d["shape"], d["text"]), ("text", ""))
        self.assertEqual((d["pattern"], d["side"]), ("mountain", "darker"))
        back = Icon.from_dict(json.loads(json.dumps(d)))
        self.assertEqual(back, icon)
        self.assertEqual(back.shape, PATTERN)
        self.assertEqual(Icon.from_dict(dict(d, side="lighter")).side, "lighter")
        self.assertEqual(Icon.from_dict(dict(d, side="sideways")).side, "darker")
        plain = Icon(shape="circle").to_dict()
        self.assertNotIn("pattern", plain, "other icons' files are as before")
        self.assertNotIn("side", plain)
        self.assertEqual(self.pattern_icon().label(), "mountain")
        # Its box is the square round its hex: a click anywhere on the hex finds it.
        (x0, y0), _, (x1, y1), _ = unit_box(icon)
        self.assertGreater(x1, 2.2)
        self.assertTrue(hit_test(icon, 0, 0, 40, 30, 15))
        # A pattern of a later build is kept, and draws nothing.
        later = Icon.from_dict(dict(d, pattern="lava-flow"))
        self.assertEqual((later.shape, later.pattern), (PATTERN, "lava-flow"))

    def test_placing_scaling_and_flat_top(self):
        from hexmap.patterns import FLAT_TURN, PATTERNS, line_width, placed
        icon = self.pattern_icon()
        marks = placed(icon, True)
        src = PATTERNS["mountain"].marks
        self.assertEqual(marks[0].points[0], src[0].points[0], "scale 1: the map hex")
        big = placed(self.pattern_icon(scale=2.0, x=0.5), True)
        self.assertAlmostEqual(big[0].points[0][0], src[0].points[0][0] * 2 + 0.5)
        flat = placed(icon, False)
        a = math.radians(FLAT_TURN)
        x, y = src[0].points[0]
        self.assertAlmostEqual(flat[0].points[0][0], x * math.cos(a) - y * math.sin(a))
        self.assertAlmostEqual(flat[0].points[0][1], x * math.sin(a) + y * math.cos(a))
        mirrored = placed(self.pattern_icon(flip_h=True), True)
        self.assertAlmostEqual(mirrored[0].points[0][0], -x)
        self.assertAlmostEqual(line_width(icon, 100), 1.7)
        self.assertEqual(line_width(icon, 20), 1.0, "never under a pixel")

    def test_cut_to_the_hex(self):
        from hexmap.patterns import clip_line, clipped, hex_points
        window = hex_points(1.0, True)
        runs = clip_line([(-2, 0), (2, 0)], window)
        self.assertEqual(len(runs), 1)
        self.assertAlmostEqual(runs[0][0][0], -math.sqrt(3) / 2)
        self.assertAlmostEqual(runs[0][-1][0], math.sqrt(3) / 2)
        self.assertEqual(clip_line([(2, 2), (3, 3)], window), [])
        self.assertEqual(clip_line([(-0.1, 0), (0, 0), (0.1, 0)], window),
                         [[(-0.1, 0), (0, 0), (0.1, 0)]], "inside: one run")
        for pointy in (True, False):
            big = self.pattern_icon(scale=3.0)
            edge = hex_points(0.985, pointy)
            for shape, filled in clipped(big, pointy, 0.985):
                pts = shape if filled else [p for run in shape for p in run]
                for x, y in pts:
                    for i in range(6):   # inside every side of the hex
                        (ax, ay), (bx, by) = edge[i], edge[(i + 1) % 6]
                        self.assertGreaterEqual((bx - ax) * (y - ay) - (by - ay) * (x - ax),
                                                -1e-9)

    def test_the_two_icon_palettes(self):
        from hexmap.icon_palettes import BUILTIN_ICON_PALETTES
        from hexmap.icons import PATTERN
        from hexmap.palettes import BUILTIN_PALETTES
        pals = {p.id: p for p in BUILTIN_ICON_PALETTES}
        terrain, under = pals["ipal_terrain_patterns"], pals["ipal_underground_patterns"]
        self.assertEqual((terrain.name, under.name), ("Terrain Patterns", "Underground Patterns"))
        self.assertTrue(terrain.builtin and under.builtin)
        swatches = {p.id: [s.name for s in p.swatches] for p in BUILTIN_PALETTES}
        self.assertEqual([i.name for i in terrain.icons], swatches["pal_terrain"])
        self.assertEqual(len(terrain.icons), 21)
        self.assertEqual([i.name for i in under.icons],
                         [n for n in swatches["pal_underground"] if n != "solid rock"])
        self.assertNotIn("upper ledge", [i.name for i in under.icons])
        self.assertEqual(len(under.icons), 13)
        for icon in terrain.icons + under.icons:
            self.assertEqual(icon.shape, PATTERN)
            self.assertIsNone(icon.fill, "worked out from the paint")
            self.assertEqual(icon.scale, 1.0)
        ids = [i.id for p in BUILTIN_ICON_PALETTES for i in p.icons]
        self.assertEqual(len(ids), len(set(ids)), "chasm has an id in each palette")

    def test_export_draws_them(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        from hexmap import export
        from hexmap.icon_palettes import BUILTIN_ICON_PALETTES
        mountain = next(i for p in BUILTIN_ICON_PALETTES for i in p.icons
                        if i.id == "p_pattern_mountain")
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 3, 3))
        for h in d.grid_set:
            d.set_paint(h, "#8c7b6b")
        d.place_icon(list(d.grid_set), mountain)
        with tempfile.TemporaryDirectory() as tmp:
            out = []
            for icons in (True, False):
                path = os.path.join(tmp, f"{icons}.png")
                export.export_png(path, d, 40, False, "Axial", icons=icons)
                out.append(Image.open(path).convert("RGB"))
        on, off = out
        colors = {c for _n, c in on.getcolors(1 << 20)}
        self.assertIn((0x76, 0x62, 0x50), colors, "the marks, darker than the paint")
        self.assertNotIn((0x76, 0x62, 0x50), {c for _n, c in off.getcolors(1 << 20)})
        # Cut to the hexes: nothing of them on the map's background between hexes.
        bg = on.getpixel((1, 1))
        diff = [xy for xy in ((x, y) for x in range(on.width) for y in range(on.height))
                if on.getpixel(xy) != off.getpixel(xy)]
        self.assertTrue(diff)
        self.assertTrue(all(off.getpixel(xy) != bg for xy in diff))


class Step1115PatternsOnTagsTest(unittest.TestCase):
    """11.15: the terrain and underground swatches' tags carry their patterns; which
    icons a hex shows; the library update."""

    def setUp(self):
        self.d = Document(starter_library())
        self.d.new_map(GridSpec("Rectangle", True, 8, 8))
        self.hexes = sorted(self.d.grid_set)

    def pattern_of(self, h):
        icon = self.d.tag_pattern_info(h)[0]
        return icon.pattern if icon is not None else None

    def test_the_starter_tags(self):
        from hexmap.icon_palettes import PATTERN_TAGS
        from hexmap.icons import PATTERN
        from hexmap.palettes import TERRAIN, UNDERGROUND
        from hexmap.patterns import key_of
        lib = {t.id: t for t in starter_library()}
        for name, tags, _i in TERRAIN + UNDERGROUND:
            t = lib[tags[0]]
            if name == "solid rock":
                self.assertIsNone(t.icon)
                continue
            self.assertEqual((t.icon.shape, t.icon.pattern), (PATTERN, key_of(name)), name)
            self.assertIsNone(t.icon.fill, "worked out from each hex's paint")
            self.assertTrue(t.advanced, "its icon look on")
        self.assertEqual(len(PATTERN_TAGS), 33)
        self.assertIsNone(lib["t_upper_ledge"].icon)
        self.assertIsNone(lib["t_hazardous"].icon, "only the swatch's own tag")
        again = {t.id: t for t in starter_library()}
        self.assertEqual(again["t_mountain"].icon, lib["t_mountain"].icon, "the same icon")

    def test_every_swatch_shows_its_pattern(self):
        from hexmap.palettes import BUILTIN_PALETTES
        from hexmap.patterns import key_of, mark_color
        from hexmap.render import pattern_color
        d = self.d
        pals = {p.id: p for p in BUILTIN_PALETTES}
        for pid in ("pal_terrain", "pal_parchment", "pal_underground",   # and the muted twins
                    "pal_muted_underground"):
            for i, sw in enumerate(pals[pid].swatches):
                h = self.hexes[i]
                d.set_paint(h, sw.fill, link=(pid, sw.id))
                want = None if sw.name == "solid rock" else key_of(sw.name)
                self.assertEqual(self.pattern_of(h), want, (pid, sw.name))
                if want:
                    icon = d.tag_pattern_info(h)[0]
                    self.assertEqual(pattern_color(icon, sw.fill), mark_color(sw.fill, icon.side))
        # The muted twin colors it from its own paint.
        muted = next(s for s in pals["pal_parchment"].swatches if s.name == "mountain")
        h = self.hexes[0]
        d.set_paint(h, muted.fill, link=("pal_parchment", muted.id))
        self.assertEqual(pattern_color(d.tag_pattern_info(h)[0], muted.fill), "#786651")
        # Basic's swatches bring none.
        basic = pals["pal_default"].swatches[0]
        d.set_paint(h, basic.fill, link=("pal_default", basic.id))
        self.assertIsNone(self.pattern_of(h))

    def test_any_way_the_tag_comes(self):
        from hexmap.rules import Condition, Group, Rule
        d = self.d
        a, b, c = self.hexes[:3]
        d.assign_tag([a], "t_desert")
        self.assertEqual(self.pattern_of(a), "desert", "by hand")
        d.set_paint(b, "#123456")
        d.set_rules([Rule(name="R", when=Group("and", [Condition("tag", "t_village")]),
                          add="t_hills")])
        d.assign_tag([b], "t_village")
        self.assertIn("t_hills", d.all_tags(b))
        self.assertEqual(self.pattern_of(b), "hills", "by a rule")
        self.assertEqual(self.pattern_of(c), None)
        # A hex with several shows the highest-priority tag's.
        d.assign_tag([c], "t_mountain")
        d.assign_tag([c], "t_forest")
        first = min(("t_mountain", "t_forest"), key=d.priority_rank)
        self.assertEqual(self.pattern_of(c), first[2:])

    def test_which_icons_a_hex_shows(self):
        from hexmap.icons import Icon
        d = self.d
        h = self.hexes[5]
        sw = next(s for s in d.palette("pal_terrain").swatches if s.name == "mountain")
        sw.icons = [Icon(shape="circle", name="cairn")]   # the swatch's own icon (S7-24)
        d.set_paint(h, sw.fill, link=("pal_terrain", sw.id))
        village = d.tags["t_village"]
        village.icon, village.advanced = Icon(shape="square", name="house"), True
        d._invalidate_tags()
        d.assign_tag([h], "t_village")
        d.place_icon([h], d.palette_icon("p_star"))
        shown = [(i.label(), src) for i, src in d.shown_icons(h)]
        self.assertEqual(shown, [("mountain", "tag"), ("cairn", "color"), ("house", "tag"),
                                 ("Star", "own")],
                         "tag patterns, the swatch's icons, the tag icon, the hex's own")
        self.assertEqual(d.tag_icon_info(h), (village.icon, "t_village"),
                         "the settlement's icon isn't hidden by the pattern")
        # A tag icon that is a pattern of the user's own counts as a pattern.
        self.assertEqual(d.tag_pattern_info(h)[1], "t_mountain")

    def test_the_library_update(self):
        from hexmap.icons import Icon
        from hexmap.library_update import PATTERNS, pending, run_updates
        tags = stage10_library()
        by_id = {t.id: t for t in tags}
        by_id["t_forest"].icon = Icon(shape="triangle", name="my tree")   # theirs: kept
        by_id["t_hills"].name = "knolls"   # renamed: found by id
        by_id["t_swamp"].advanced = False   # switched off: switched on with its icon
        done = ["stage7-starter-tags", "stage7-elevations", "stage9-terrain-tags",
                "stage11-water", "stage13-landmarks"]   # 13.02's is tested in test_stage13
        self.assertEqual(pending(done), [PATTERNS])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tag_library.json")
            with open(path, "w") as f:
                f.write("{}")
            tags, ran = run_updates(tags, done, path)
            self.assertEqual(ran, [PATTERNS])
            self.assertTrue(os.path.exists(os.path.join(tmp, "tag_library.before-stage11.json")),
                            "the usual backup")
            got = {t.id: t for t in tags}
            self.assertEqual(got["t_mountain"].icon.pattern, "mountain")
            self.assertEqual(got["t_forest"].icon.name, "my tree")
            self.assertEqual(got["t_hills"].icon.pattern, "hills")
            self.assertEqual((got["t_swamp"].icon.pattern, got["t_swamp"].advanced),
                             ("swamp", True))
            self.assertEqual(got["t_cavern"].icon.pattern, "cavern")
            self.assertIsNone(got["t_solid_rock"].icon)
            self.assertEqual(run_updates(tags, done + ran, path), (tags, []), "once")


class Step1116InheritedIconsTest(unittest.TestCase):
    """11.16: inherited icons with Erase's icon keys, the box ticked and unticked; kept off
    a hex, saved, brought back; undo; Levels and Scales."""

    def setUp(self):
        from hexmap.icons import Icon
        d = self.d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 8, 8))
        self.hexes = sorted(d.grid_set)
        self.mountain = next(s for s in d.palette("pal_terrain").swatches
                             if s.name == "mountain")
        self.mountain.icons = [Icon(shape="circle", name="cairn")]   # the swatch's own (S7-24)
        village = d.tags["t_village"]
        village.icon, village.advanced = Icon(shape="square", name="house"), True
        d._invalidate_tags()

    def paint(self, h):
        self.d.set_paint(h, self.mountain.fill, link=("pal_terrain", self.mountain.id))

    def full(self, h):
        """A hex with all three kinds: the mountain swatch (its pattern, its cairn), the
        village tag's house, and an icon of its own."""
        self.paint(h)
        self.d.assign_tag([h], "t_village")
        self.d.place_icon([h], self.d.palette_icon("p_star"))
        return h

    def shown(self, h):
        return [i.label() for i, _src in self.d.shown_icons(h)]

    def test_the_icon_keys_with_the_box(self):
        from hexmap.model import ERASE_ICONS, ERASE_INHERITED, ERASE_PAINT
        from hexmap.ui.map_view import ERASE_MODES
        d = self.d
        a, b = self.full(self.hexes[0]), self.full(self.hexes[1])
        self.assertEqual(self.shown(a), ["mountain", "cairn", "house", "Star"])
        # Ticked (Shift): the hex's own icons go, inherited ones stay.
        d.erase(a, (ERASE_ICONS,))
        self.assertEqual(self.shown(a), ["mountain", "cairn", "house"])
        # Unticked: they go too, on this hex only; the tags, swatch and color stay.
        d.erase(a, (ERASE_ICONS, ERASE_INHERITED))
        self.assertEqual(self.shown(a), [])
        self.assertEqual(d.cells[a].paint, self.mountain.fill)
        self.assertIn("t_mountain", d.all_tags(a))
        self.assertIn("t_village", d.all_tags(a))
        self.assertEqual(self.shown(b), ["mountain", "cairn", "house", "Star"], "this hex only")
        self.assertEqual(len(d.cells[a].hidden_icons), 3)
        # Undo, one step each.
        d.undo()
        self.assertEqual(self.shown(a), ["mountain", "cairn", "house"])
        # Ctrl+Alt (paint and icons): the paint goes with its icons; what is left
        # inherited (the village's house) goes when unticked.
        d.erase(b, (ERASE_PAINT, ERASE_ICONS, ERASE_INHERITED))
        self.assertEqual(self.shown(b), [])
        self.assertIn("t_village", d.all_tags(b))
        # The icon keys are Shift, Ctrl+Shift, Ctrl+Alt and Ctrl+Shift+Alt.
        icon_keys = [k for k, (parts, _l, _c) in ERASE_MODES.items()
                     if ERASE_ICONS in parts or "all" in parts]
        self.assertEqual(sorted(icon_keys), sorted([(False, False, True), (True, False, True),
                                                    (True, True, False), (True, True, True)]))

    def test_everything_and_route_tags(self):
        from hexmap.model import ERASE_ALL, ERASE_INHERITED, ERASE_ROUTES
        from hexmap.rules import Condition, Group, Rule
        d = self.d
        h = self.full(self.hexes[2])
        # A rule's tag brings an icon too (as a route style's tags do): Ctrl+Shift+Alt
        # takes the hand tags, and with the box unticked what still comes.
        d.set_rules([Rule(name="R", when=Group("and", [Condition("tag", "t_mountain")]),
                          add="t_desert")])
        d.erase(h, (ERASE_ALL, ERASE_ROUTES))
        self.assertEqual(self.shown(h), [], "a blank tile")
        n = self.hexes[3]
        d.assign_tag([n], "t_desert")
        self.assertEqual(self.shown(n), ["desert"])
        d.erase(n, (ERASE_ALL, ERASE_ROUTES, ERASE_INHERITED))
        self.assertEqual(self.shown(n), [])
        d.set_rules([Rule(name="R", when=Group("and", [Condition("tag", "t_hills")]),
                          add="t_desert")])
        d.assign_tag([n], "t_hills")
        self.assertEqual(self.shown(n), ["hills"],
                         "the hills tag just put on brings its pattern; desert's stays off")

    def test_kept_off_after_saving_and_brought_back(self):
        from hexmap import storage
        from hexmap.model import ERASE_ICONS, ERASE_INHERITED, MapData
        d = self.d
        h = self.full(self.hexes[4])
        d.erase(h, (ERASE_ICONS, ERASE_INHERITED))
        raw = json.loads(json.dumps(storage.map_to_dict(d)))
        cell = next(c for c in raw["cells"] if (c["q"], c["r"]) == h)
        self.assertEqual(sorted(cell["hidden_icons"]), sorted(d.cells[h].hidden_icons))
        md = storage.dict_to_mapdata(raw)
        self.assertIsInstance(md, MapData)
        d2 = Document(starter_library())
        d2.load(md)
        self.assertEqual(sorted(d2.cells[h].hidden_icons), sorted(d.cells[h].hidden_icons))
        self.assertEqual([i.label() for i, _s in d2.shown_icons(h)], [], "kept off")
        # Putting the tag on again brings back its icon only.
        d.assign_tag([h], "t_village")
        self.assertEqual(self.shown(h), ["house"])
        d.undo()
        self.assertEqual(self.shown(h), [])
        # Repainting with a swatch brings back everything taken off.
        self.paint(h)
        self.assertEqual(self.shown(h), ["mountain", "cairn", "house"])
        d.undo()
        self.assertEqual(self.shown(h), [])
        # A plain color doesn't.
        d.set_paint(h, "#123456")
        self.assertEqual(self.shown(h), [])

    def test_one_at_a_time(self):
        d = self.d
        h = self.full(self.hexes[5])
        pattern = d.tag_pattern_info(h)[0]
        self.assertTrue(d.hide_inherited_icon(h, pattern.id))
        self.assertEqual(self.shown(h), ["cairn", "house", "Star"])
        self.assertFalse(d.hide_inherited_icon(h, pattern.id), "already off")
        self.assertTrue(d.icon_hidden(h, pattern))
        self.assertEqual([x[0].label() for x in d.inherited_icons(h)],
                         ["mountain", "cairn", "house"], "still listed, as taken off")
        self.assertEqual(d.history.undo_stack[-1].label, "Take icon off this hex")
        self.assertTrue(d.hide_inherited_icon(h, pattern.id, False))
        self.assertEqual(self.shown(h)[0], "mountain")
        self.assertEqual(d.history.undo_stack[-1].label, "Bring icon back")
        d.undo()
        self.assertEqual(self.shown(h)[0], "cairn")
        # A hex with nothing else keeps a cell just for that.
        g = self.hexes[6]
        d.assign_tag([g], "t_desert")
        d.unassign_tag([g], "t_desert")
        self.assertNotIn(g, d.cells)

    def test_levels_and_scales(self):
        from hexmap.model import ERASE_ICONS, ERASE_INHERITED
        d = self.d
        h = self.hexes[9]
        surface = d.sheet.level
        self.paint(h)
        sky = d.add_level("Sky", 0)
        self.assertEqual(d.sheet.level, sky)
        self.paint(h)
        d.erase(h, (ERASE_ICONS, ERASE_INHERITED))
        self.assertEqual(self.shown(h), [])
        d.show_sheet((surface, 0))
        self.assertEqual(self.shown(h), ["mountain", "cairn"], "the Surface keeps them")
        d.add_scale("Street", 5)
        d.dive(h)
        small = next(iter(d.focus_hexes()))
        self.assertIn("mountain", self.shown(small), "a small hex under the mountain")
        d.erase(small, (ERASE_ICONS, ERASE_INHERITED))
        self.assertNotIn("mountain", self.shown(small))
        other = next(x for x in d.focus_hexes() if x != small)
        self.assertIn("mountain", self.shown(other))


class Step1117LauncherTest(unittest.TestCase):
    """11.17: the launcher rebuilt for its stage, and what a saved map says it came from
    (Stage 12 checks which, 12.17)."""

    EXE = os.path.join(ROOT, "Click here to start.exe")

    def test_the_source_names_a_stage(self):
        rc = source("launcher", "launcher.rc")
        for needed in ("FILEVERSION ", "PRODUCTVERSION ",
                       '"FileDescription", "Hexplore launcher (Stage ',
                       '"FileVersion", "', '"ProductVersion", "Stage '):
            self.assertIn(needed, rc)
        self.assertIn('name="Hexplore.Launcher" version="',
                      source("launcher", "launcher.manifest"))
        self.assertIn('LOG_NAME L"Hexplore.log"', source("launcher", "launcher.c"))

    @unittest.skipUnless(os.path.exists(EXE), "the launcher isn't built here")
    def test_the_built_program(self):
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        pe = pefile.PE(self.EXE)
        self.assertEqual(pe.FILE_HEADER.Machine, 0x8664)        # x64
        self.assertEqual(pe.OPTIONAL_HEADER.Subsystem, 2)        # Windows GUI, no console
        strings = {}
        for info in getattr(pe, "FileInfo", []):
            for entry in info:
                for table in getattr(entry, "StringTable", []):
                    strings.update({k.decode(): v.decode() for k, v in table.entries.items()})
        self.assertTrue(strings.get("FileDescription", "").startswith("Hexplore launcher (Stage "))
        self.assertTrue(strings.get("ProductVersion", "").startswith("Stage "))

    def test_a_saved_map_names_its_stage(self):
        self.assertTrue(storage.APP_NAME.startswith("Hexplore (stage "))
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 4, 3))
        raw = json.loads(storage.map_json_bytes(d).decode("utf-8"))
        self.assertEqual((raw["app"], raw["version"]), (storage.APP_NAME, 2))


if __name__ == "__main__":
    unittest.main()
