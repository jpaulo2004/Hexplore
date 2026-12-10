"""The old screen's tests from `test_stage10.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import json
import os
import unittest
from hexmap import shortcuts

import test_stage10
from test_stage10 import ROOT, settings_with, source  # noqa: F401


class Step1001ToolKeysTest(test_stage10.Step1001ToolKeysTest):
    """Step1001ToolKeysTest's tests of the old screen (moved here in 14.00)."""

    def test_the_tag_tool_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "hexmap", "legacy_ui", "tag_strip.py")))
        icons = json.loads(source("assets", "ui-icons", "icons.json"))
        self.assertNotIn("tag-chip-pin", icons)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "assets", "ui-icons", "svg",
                                                     "tag-chip-pin.svg")))
        from hexmap import settings
        self.assertNotIn("brush_pins", settings.DEFAULTS)
        self.assertNotIn("brush_recent", settings.DEFAULTS)
        try:
            from hexmap.legacy_ui.map_view import TOOLS, TOOL_HINTS
        except ImportError:   # no tkinter
            return
        self.assertEqual([t for t, _n in TOOLS],
                         ["select", "paint", "stamp", "move", "erase", "path", "link"])
        self.assertNotIn("tags", TOOL_HINTS)


class Step1002NamesTest(test_stage10.Step1002NamesTest):
    """Step1002NamesTest's tests of the old screen (moved here in 14.00)."""

    def test_the_tools_names(self):
        try:
            from hexmap.legacy_ui.map_view import TOOL_NAMES, TOOLS
        except ImportError:   # no tkinter
            self.skipTest("tkinter is not available")
        self.assertEqual([n for _t, n in TOOLS],
                         ["Select", "Swatches", "Icons", "Move", "Erase", "Routes", "Portals"])
        self.assertEqual(TOOL_NAMES["paint"], "Swatch Tool")
        self.assertEqual(TOOL_NAMES["stamp"], "Icon Tool")
        self.assertEqual(TOOL_NAMES["path"], "Route Tool")
        self.assertEqual(TOOL_NAMES["link"], "Portal Tool")
        labels = dict((c[0], c[1]) for c in shortcuts.COMMANDS)
        self.assertEqual([labels[c] for c in ("tool.paint", "tool.stamp", "tool.path",
                                              "tool.link", "edit.path_styles")],
                         ["Swatch Tool", "Icon Tool", "Route Tool", "Portal Tool",
                          "Route palettes..."])   # Route styles... until 10.07

    def test_a_saved_hex_details_layout_keeps_its_places(self):
        try:
            from hexmap.legacy_ui.details import DETAILS_SECTIONS, details_layout
        except ImportError:   # no tkinter
            self.skipTest("tkinter is not available")
        self.assertIn("Portals", DETAILS_SECTIONS)
        self.assertNotIn("Links", DETAILS_SECTIONS)
        # The user's own saved order (Stage 9): Links third, and folded.
        st = settings_with({"details_sections": {
            "order": ["Coordinates", "Name", "Links", "Fields", "Icons", "Tags"],
            "folded": ["Links"]}})
        order, folded = details_layout(st)
        self.assertEqual(order, ["Coordinates", "Name", "Portals", "Fields", "Icons", "Tags"])
        self.assertEqual(folded, {"Portals"})


class Step1003TagsByHandTest(test_stage10.Step1003TagsByHandTest):
    """Step1003TagsByHandTest's tests of the old screen (moved here in 14.00)."""

    def test_only_the_tags_section_makes_tags(self):
        # Every window that makes a tag goes through the Tags section's new_tag (Hex
        # details' New... and Child... call it too); the rules window doesn't any more.
        callers = []
        for fn in sorted(os.listdir(os.path.join(ROOT, "hexmap", "legacy_ui"))):
            if fn.endswith(".py") and ".create_tag" in source("hexmap", "legacy_ui", fn):
                callers.append(fn)
        self.assertEqual(callers, ["tag_panel.py"])
        rules = source("hexmap", "legacy_ui", "rules_window.py")
        self.assertFalse("New tag..." in rules or "new_target_tag" in rules,
                         "the rules window has no New tag... button")


class Step1004MenuIconsTest(unittest.TestCase):
    """10.04: the pictures' coverage, worked out without Tk."""

    def setUp(self):
        try:
            from hexmap.legacy_ui import menu_icons
        except ImportError:   # no tkinter
            self.skipTest("tkinter is not available")
        self.m = menu_icons

    def test_a_square_fills_its_middle_and_leaves_its_edges(self):
        m = self.m
        square = [[(2.0, 2.0), (14.0, 2.0), (14.0, 14.0), (2.0, 14.0)]]
        counts = m._counts(m._fill_samples(square, 16), 16)
        full = m.SUB * m.SUB
        self.assertEqual(counts[8 * 16 + 8], full)
        self.assertEqual(counts[0], 0)
        self.assertEqual(sum(counts), 12 * 12 * full)

    def test_holes_stay_open_and_edges_are_partly_covered(self):
        m = self.m
        ring = [[(1.0, 1.0), (15.0, 1.0), (15.0, 15.0), (1.0, 15.0)],
                [(5.0, 5.0), (11.0, 5.0), (11.0, 11.0), (5.0, 11.0)]]
        counts = m._counts(m._fill_samples(ring, 16), 16)
        self.assertEqual(counts[8 * 16 + 8], 0, "the hole")
        self.assertEqual(counts[2 * 16 + 2], m.SUB * m.SUB)
        tilted = [[(8.0, 0.5), (15.5, 8.0), (8.0, 15.5), (0.5, 8.0)]]
        counts = m._counts(m._fill_samples(tilted, 16), 16)
        self.assertTrue(any(0 < c < m.SUB * m.SUB for c in counts), "smooth edges")
        line = m._counts(m._band_samples([[(2.0, 8.0), (14.0, 8.0)]], 16, 2.0), 16)
        self.assertTrue(line[8 * 16 + 8] > 0 and line[2 * 16 + 8] == 0, "the outline band")

    def test_fitted(self):
        fitted, k = self.m._fitted([[(-1.0, -1.0), (1.0, -1.0), (1.0, 1.0)]], 16)
        xs = [p[0] for p in fitted[0]]
        self.assertAlmostEqual(max(xs) - min(xs), 16 * self.m.FIT)
        self.assertAlmostEqual(k, 16 * self.m.FIT / 2)


class Step1007RoutePaletteBarTest(test_stage10.Step1007RoutePaletteBarTest):
    """Step1007RoutePaletteBarTest's tests of the old screen (moved here in 14.00)."""

    def test_the_command_and_the_setting(self):
        from hexmap.settings import DEFAULTS
        self.assertEqual(DEFAULTS["route_palette"], "rp_overworld")
        names = {c[0]: c[1] for c in shortcuts.COMMANDS}
        self.assertEqual(names["edit.path_styles"], "Route palettes...")
        app = source("hexmap", "legacy_ui", "app.py")
        self.assertIn('label="Route Palettes..."', app)
        self.assertNotIn("Route Styles...", app)
        self.assertNotIn("PathStylesWindow", source("hexmap", "legacy_ui", "path_styles.py"))

    def test_look_text(self):
        from hexmap.route_palettes import BUILTIN_ROUTE_PALETTES
        from hexmap.legacy_ui.path_styles import look_text
        over, _m, under, _mu = BUILTIN_ROUTE_PALETTES
        self.assertEqual(look_text(over.style("ps_road")), "solid, straight, 12%, border")
        self.assertEqual(look_text(under.style("ps_underground_river")),
                         "wavy, gently curved, 14%")


class Step1008ClickZoneTest(unittest.TestCase):
    """10.08: the Route Tool only draws; the click zone; only routes near are looked at."""

    def view(self, d, size, scale=1.0):
        from types import SimpleNamespace
        from hexmap.path_draw import world_points
        from hexmap.legacy_ui.render import View
        v = View(size, d.pointy)
        v.origin = [40.0, 40.0]

        def path_screen(p):
            return [(x + v.origin[0], y + v.origin[1])
                    for x, y in world_points(p, v.size, v.pointy)]
        return SimpleNamespace(app=SimpleNamespace(doc=d), view=v, size=size,
                               renderer=SimpleNamespace(path_screen=path_screen),
                               px=lambda n: n * scale)

    def setUp(self):
        from tests.helpers import make_doc
        from hexmap.model import GridSpec
        self.d = make_doc()
        self.d.new_map(GridSpec("Rectangle", True, 20, 14))

    def test_the_zone(self):
        from hexmap.legacy_ui.path_tool import click_zone
        d = self.d
        self.assertEqual(click_zone(self.view(d, 80)), 20, "a quarter of a hex up close")
        self.assertEqual(click_zone(self.view(d, 20)), 10, "never less than 10 px")
        self.assertEqual(click_zone(self.view(d, 20, scale=1.5)), 15, "at 150% display")

    def test_hits_misses_and_the_nearer_line(self):
        import math
        from hexmap.paths import THROUGH
        from hexmap.legacy_ui.path_tool import click_zone, route_at, route_reach, routes_near
        d = self.d
        for size in (80, 20, 8):
            v = self.view(d, size)
            road = d.draw_path(THROUGH, [(3, 5), (4, 5), (5, 5)], "ps_road")
            (ax, ay), (bx, by) = v.renderer.path_screen(d.paths[road])[:2]
            mx = (ax + bx) / 2   # a horizontal line (pointy hexes in one row)
            edge = route_reach(d.path_style("ps_road"), size)
            zone = click_zone(v)
            self.assertIs(route_at(v, mx, ay + edge + zone - 0.5), d.paths[road], size)
            self.assertIsNone(route_at(v, mx, ay + edge + zone + 0.5), size)
            self.assertIs(route_at(v, mx, ay - edge - zone + 0.5), d.paths[road], size)
            d.delete_path(road)
        # Two routes meeting at a hex: where their zones overlap, the nearer line wins.
        from hexmap.path_draw import near_segment
        v = self.view(d, 30)
        a = d.draw_path(THROUGH, [(3, 5), (4, 5), (5, 5)], "ps_trail")
        b = d.draw_path(THROUGH, [(4, 5), (4, 6), (4, 7)], "ps_trail")
        cx, cy = v.view.center((4, 5))

        def dist(pid, x, y):
            pts = v.renderer.path_screen(d.paths[pid])
            return min(near_segment(x, y, *p, *q) for p, q in zip(pts, pts[1:]))
        both = 0
        for dx, dy in ((4, 6), (9, 3), (12, 8), (2, 9), (14, 11), (6, 12)):
            x, y = cx + dx, cy + dy
            hits = [p for _d, p in routes_near(v, x, y)]
            if len(hits) == 2:
                both += 1
                nearer = a if dist(a, x, y) < dist(b, x, y) else b
                self.assertIs(route_at(v, x, y), d.paths[nearer], (dx, dy))
        self.assertGreaterEqual(both, 3, "zones overlap there")
        self.assertTrue(math.isclose(routes_near(v, cx - 20, cy)[0][0], 0.0))
        # On both lines at once (one drawn over the other): the newest, on top, wins.
        c = d.draw_path(THROUGH, [(3, 5), (4, 5)], "ps_river")
        (x0, y0), (x1, y1) = v.renderer.path_screen(d.paths[c])
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        self.assertEqual([p.id for _d, p in routes_near(v, x, y)][:2], [c, a])

    def test_only_routes_near_are_looked_at(self):
        import time
        from hexmap.paths import THROUGH
        from hexmap.legacy_ui.path_tool import candidates, click_zone, route_at
        d = self.d
        d.new_map(__import__("hexmap.model", fromlist=["x"]).GridSpec("Rectangle", True, 60, 40))
        n = 0
        for r in range(0, 40, 2):
            for q0 in range(0, 60, 4):
                if n == 300:
                    break
                q = q0 - r // 2
                d.draw_path(THROUGH, [(q, r), (q + 1, r), (q + 2, r)], "ps_road")
                n += 1
        self.assertEqual(len(d.paths), 300)
        v = self.view(d, 20)
        x, y = v.view.center((20 - 10 // 2, 10))
        near = candidates(v, x, y, click_zone(v))
        self.assertLess(len(near), 12, "a few routes, not 300")
        start = time.perf_counter()
        for i in range(200):
            route_at(v, x + i % 7, y + i % 5)
        self.assertLess((time.perf_counter() - start) / 200, 0.002)
        self.assertEqual(d.paths_touching([(-50, -50)]), [])

    def test_the_route_tool_only_draws(self):
        tool = source("hexmap", "legacy_ui", "path_tool.py")
        self.assertNotIn("CutGesture", tool)
        self.assertNotIn("delete_path", tool.split("def path_menu", 1)[1],
                         "no Delete in the route's menu (Erase's Alt deletes, 10.09)")
        self.assertNotIn("Shift+drag cuts", source("hexmap", "legacy_ui", "map_view.py"))


class Step1009EraseTest(test_stage10.Step1009EraseTest):
    """Step1009EraseTest's tests of the old screen (moved here in 14.00)."""

    def test_the_table(self):
        try:
            from hexmap.legacy_ui.map_view import ERASE_MODES, ROUTES_ONLY
        except ImportError:
            self.skipTest("tkinter is not available")
        from hexmap.model import ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_ROUTES
        want = {(False, False, False): (ERASE_PAINT,), (True, False, False): (ERASE_PAINT,),
                (False, False, True): (ERASE_ICONS,), (True, False, True): (ERASE_ICONS,),
                (False, True, False): ROUTES_ONLY, (False, True, True): ROUTES_ONLY,
                (True, True, False): (ERASE_PAINT, ERASE_ICONS),
                (True, True, True): (ERASE_ALL, ERASE_ROUTES)}
        self.assertEqual({k: v[0] for k, v in ERASE_MODES.items()}, want)
        colors = {k: v[2] for k, v in ERASE_MODES.items()}
        self.assertEqual(colors[(True, True, True)], "#ffffff", "everything keeps white")
        self.assertEqual(colors[(True, True, False)], "#ff5252")
        self.assertNotIn("#b39ddb", colors.values(), "Ctrl's lilac went")
        self.assertNotIn("#f48fb1", colors.values(), "Shift+Ctrl's pink went")


class Step1010HoverTest(unittest.TestCase):
    """10.10: the hover window's order and folds."""

    def test_the_folds_and_the_setting(self):
        from hexmap.settings import DEFAULTS
        self.assertEqual(DEFAULTS["hover_folds"], [])
        try:
            from hexmap.legacy_ui.hover import SECTIONS
        except ImportError:
            self.skipTest("tkinter is not available")
        # 11.06 put Routes and Portals after Coordinates.
        self.assertEqual(SECTIONS, (("coords", "Coordinates"), ("routes", "Routes"),
                                    ("portals", "Portals"), ("tags", "Tags & Fields"),
                                    ("icons", "Icons")))
        app = source("hexmap", "legacy_ui", "app.py")
        # Folds are kept in the order of SECTIONS whatever order they were clicked in.
        self.assertIn('self.hover_folds = [k for k, _name in HOVER_SECTIONS if k in folded]',
                      app)
        # The Showcase card keeps its own layout (describe_hex's full form; 11.06 lists
        # its routes and portals apart).
        self.assertIn("describe_hex(h, brief=False, with_tags=False,",
                      source("hexmap", "legacy_ui", "overlay_column.py"))


class Step1011ScalesTest(test_stage10.Step1011ScalesTest):
    """Step1011ScalesTest's tests of the old screen (moved here in 14.00)."""

    def test_the_stash_symbol(self):
        with open(os.path.join(ROOT, "assets", "ui-icons", "icons.json"), encoding="utf-8") as f:
            sizes = json.load(f)
        self.assertEqual(sizes["stash-scales"], [24, 24])
        for name in ("stash-scales.svg", "stash-scales--state2.svg"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "ui-icons", "svg", name)))
        self.assertIn('"Scales": "scales"', source("hexmap", "legacy_ui", "app.py"))
        self.assertIn('"scales"', source("hexmap", "legacy_ui", "symbols.py"))
        # The Layers section no longer builds the Scales.
        self.assertNotIn("scale_tree", source("hexmap", "legacy_ui", "layers_panel.py"))
        self.assertIn('self.adv_head.configure(text="Advanced")',
                      source("hexmap", "legacy_ui", "scales_panel.py"))


class Step1012FitTest(unittest.TestCase):
    """10.12: rows of buttons that wrap, padding read right, the minimum widths."""

    def test_flow_places(self):
        from hexmap.legacy_ui.fit import flow_places
        sizes = [(50, 20, 0, 4), (60, 24, 6, 4), (70, 20, 6, 0)]
        # Wide enough: one line, each after the one before with its pads.
        spots, height = flow_places(sizes, 400, 3)
        self.assertEqual(spots, [(0, 0), (60, 0), (130, 0)])
        self.assertEqual(height, 24)
        # Narrower: the third goes to a new line, at the left edge without its pad,
        # under the tallest of the first line plus the gap.
        spots, height = flow_places(sizes, 150, 3)
        self.assertEqual(spots, [(0, 0), (60, 0), (0, 27)])
        self.assertEqual(height, 47)
        # One to a line, in order, when nothing fits beside anything.
        spots, height = flow_places(sizes, 40, 2)
        self.assertEqual([x for x, _y in spots], [0, 0, 0])
        self.assertEqual([y for _x, y in spots], [0, 22, 48])
        self.assertEqual(flow_places([], 100, 4), ([], 0))

    def test_pads(self):
        from hexmap.legacy_ui.fit import _ints, _pair
        self.assertEqual(_pair(4), (4, 4))
        self.assertEqual(_pair("0 6"), (0, 6))
        self.assertEqual(_pair((3, 5)), (3, 5))
        self.assertEqual(_pair(""), (0, 0))
        self.assertEqual(_ints("{2 4} 6"), [2, 4, 6])

    def test_minimum_widths_and_order(self):
        from hexmap.legacy_ui import app
        self.assertEqual(app.MIN_PANEL_WIDTHS, {"left": 200, "right": 180})
        self.assertNotIn("MIN_PANEL_WIDTH,", source("hexmap", "legacy_ui", "app.py"))
        # Scroll bars are packed before their lists, so a narrow panel keeps them.
        for parts in (("find_panel.py",), ("layers_panel.py",), ("tag_panel.py",)):
            text = source("hexmap", "legacy_ui", *parts)
            for bar in [i for i in range(len(text)) if text.startswith('sb.pack(side="right"', i)]:
                self.assertNotIn('.pack(side="left"', text[bar - 120:bar], parts)
        text = source("hexmap", "legacy_ui", "widgets.py")
        self.assertIn('self._vbar.pack(side="right", fill="y", before=self._canvas)', text)
        # A section's header buttons are packed before its title, which wraps.
        self.assertLess(text.index("            tools(self.header)\n        self.label.pack"),
                        text.index("self.label.wraps_in_row = True"))


class Step1013ThemesTest(test_stage10.Step1013ThemesTest):
    """Step1013ThemesTest's tests of the old screen (moved here in 14.00)."""

    def test_claude_classic_is_stage9(self):
        from hexmap import themes
        from hexmap.colors import CANVAS_BG, FG
        from hexmap.legacy_ui import theme
        theme.use(themes.CLASSIC)
        for name, color in self.STAGE9.items():
            self.assertEqual(getattr(theme, name), color, name)
        self.assertEqual(themes.work_out(themes.CLASSIC_COLORS), themes.CLASSIC_COLORS)
        self.assertEqual((theme.MAP_BG, theme.FG), (CANVAS_BG, FG))
        self.assertTrue(theme.is_classic())
        self.assertEqual(themes.CLASSIC_ID, "claude-classic")
        self.assertEqual(themes.ROLE_KEYS[:3], ("background", "map", "panels"))
        self.assertEqual(len(themes.ROLES), 16)

    def test_every_color_read_from_the_theme(self):
        """No interface module takes a theme color by value: none imports one, and none
        reads one when it is imported (a default argument, a module or class value)."""
        import ast
        colors = {"BG", "PANEL", "TOOLBAR", "FIELD", "BUTTON", "BUTTON_HOVER", "BORDER",
                  "MUTED", "DISABLED", "ACCENT", "ACCENT_HOVER", "WARNING", "MAP_TAG", "FG",
                  "MAP_BG", "ON_ACCENT"}
        ui = os.path.join(ROOT, "hexmap", "legacy_ui")
        for fn in sorted(os.listdir(ui)):
            if not fn.endswith(".py") or fn == "theme.py":
                continue
            tree = ast.parse(source("hexmap", "legacy_ui", fn))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module in ("theme", "colors"):
                    names = {a.name for a in node.names}
                    bad = names & (colors if node.module == "theme" else {"FG", "CANVAS_BG"})
                    self.assertFalse(bad, f"{fn} imports {bad}")

            def read_now(body):
                for st in body:
                    if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        nodes = [d for d in st.args.defaults + st.args.kw_defaults if d]
                    elif isinstance(st, ast.ClassDef):
                        yield from read_now(st.body)
                        continue
                    else:
                        nodes = [st]
                    for n in nodes:
                        for a in ast.walk(n):
                            if (isinstance(a, ast.Attribute) and isinstance(a.value, ast.Name)
                                    and a.value.id == "theme" and a.attr in colors):
                                yield a
            got = [f"{fn}:{a.lineno}" for a in read_now(tree.body)]
            self.assertEqual(got, [], "a theme color read at import time")

    def test_icons_recolored(self):
        from hexmap import themes
        from hexmap.legacy_ui.recolor import EXTRA, FIXED, ColorMap, read_png, recolored, write_png
        png = os.path.join(ROOT, "assets", "ui-icons", "png", "stash-scales@100.png")
        if not os.path.exists(png):
            self.skipTest("the icon PNGs aren't built")
        with open(png, "rb") as f:
            w, h, px = read_png(f.read())
        self.assertEqual(read_png(write_png(w, h, px)), (w, h, px))
        self.assertTrue(ColorMap(themes.CLASSIC.colors()).identity)
        probe = themes.Theme("probe", "Probe", self.PROBE).colors()
        cmap = ColorMap(probe)
        self.assertFalse(cmap.identity)

        def rgb(c):
            return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
        self.assertEqual(cmap(rgb("#8b93a3")), rgb(probe["muted"]))
        self.assertEqual(cmap(rgb("#5b8cff")), rgb(probe["accent"]))
        # A pixel halfway between two roles' colors takes the theme's halfway color.
        half = rgb(themes.blend("#8b93a3", "#e6e9ef", 0.5))
        want = rgb(themes.blend(probe["muted"], probe["text"], 0.5))
        self.assertTrue(all(abs(a - b) <= 2 for a, b in zip(cmap(half), want)))
        self.assertEqual(cmap((143, 193, 227)), (143, 193, 227), "Air's blue is no role's")
        self.assertIn("#3a5aa8", EXTRA)
        self.assertEqual(FIXED, ("air", "void"))
        # The stash symbol, drawn in the muted grey, comes out in the theme's.
        w2, h2, px2 = read_png(recolored(png, cmap))
        self.assertEqual((w2, h2), (w, h))
        opaque = {tuple(px2[i:i + 3]) for i in range(0, len(px2), 4) if px2[i + 3] == 255}
        self.assertEqual(opaque, {rgb(probe["muted"])})
        self.assertEqual([px2[i + 3] for i in range(0, len(px2), 4)],
                         [px[i + 3] for i in range(0, len(px), 4)], "the same see-through")
