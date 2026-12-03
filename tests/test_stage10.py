"""Unit tests for Stage 10, a class per step."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap import shortcuts  # noqa: E402
from hexmap.settings import Settings  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def source(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


def settings_with(values):
    """A Settings object read from a settings.json holding `values`."""
    tmp = tempfile.mkdtemp(prefix="hexmap-s10-")
    path = os.path.join(tmp, "settings.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(values, f)
    return Settings(path)


class Step1001ToolKeysTest(unittest.TestCase):
    """10.01: the Tag Tool goes; the new tool keys; the one-time key update."""

    ORTHODOX = {"tool.select": "1", "tool.paint": "2", "tool.stamp": "3", "tool.move": "4",
                "tool.erase": "q", "tool.path": "w", "tool.link": "e"}
    SOUTHPAW = {"tool.select": "0", "tool.paint": "9", "tool.stamp": "8", "tool.move": "7",
                "tool.erase": "p", "tool.path": "o", "tool.link": "i"}

    def test_the_tool_keys_in_both_layouts(self):
        for layout, table in (("orthodox", self.ORTHODOX), ("southpaw", self.SOUTHPAW)):
            s = shortcuts.Shortcuts(layout=layout)
            for cid, key in table.items():
                self.assertEqual(s.keys(cid), [key], (layout, cid))
                self.assertEqual(s.lookup(key), cid, (layout, key))
        self.assertIsNone(shortcuts.Shortcuts().lookup("r"), "R is free")
        self.assertIsNone(shortcuts.Shortcuts(layout="southpaw").lookup("u"), "U is free")
        for cid in ("tool.tags", "brush.up", "brush.down", "brush.collapse", "brush.expand"):
            self.assertNotIn(cid, shortcuts.COMMAND_IDS)
        self.assertNotIn("Tag Stamp tool", shortcuts.GROUPS)
        self.assertEqual(shortcuts.TOOL_OF, {})

    def test_shift_letter_after_the_tag_tools_commands(self):
        """Shift+W, S, A, D (Southpaw Shift+O, L, K, ;) fall back to the plain letter's
        command (S5-4): W is the Route Tool's, S, A and D have none."""
        o = shortcuts.Shortcuts()
        self.assertEqual(o.lookup("Shift+w"), "tool.path")
        for spec in ("Shift+s", "Shift+a", "Shift+d"):
            self.assertIsNone(o.lookup(spec), spec)
        p = shortcuts.Shortcuts(layout="southpaw")
        self.assertEqual(p.lookup("Shift+o"), "tool.path")
        for spec in ("Shift+l", "Shift+k", "Shift+semicolon"):
            self.assertIsNone(p.lookup(spec), spec)

    def test_saved_stage9_defaults_follow_stage10s(self):
        saved = {"tool.move": ["q"], "tool.erase": ["w"], "tool.path": ["e"],
                 "tool.link": ["r"], "tool.select": ["1"],     # Stage 9's defaults
                 "tool.paint": ["p"],                          # the user's own
                 "view.hover": ["y"],                          # the user's own
                 "tool.tags": ["4"], "brush.up": ["Shift+w"],  # the Tag Stamp's
                 "brush.down": ["Shift+x"],                    # changed, but gone too
                 "later.command": ["k"]}                       # from a newer version
        out = shortcuts.drop_stage9_defaults(saved)
        self.assertEqual(out, {"tool.paint": ["p"], "view.hover": ["y"],
                               "later.command": ["k"]})
        s = shortcuts.Shortcuts(out)
        self.assertEqual(s.keys("tool.move"), ["4"])
        self.assertEqual(s.keys("tool.erase"), ["q"])
        self.assertEqual(s.keys("tool.paint"), ["p"])
        # A Southpaw user's saved Stage 9 Southpaw keys follow too.
        self.assertEqual(shortcuts.drop_stage9_defaults({"tool.move": ["p"],
                                                         "tool.link": ["u"]}), {})
        self.assertEqual(shortcuts.drop_stage9_defaults(None), {})

    def test_the_update_runs_once_and_is_recorded(self):
        # The user's own settings.json (Stage 8's, the Stage 9 update not run yet).
        st = settings_with({
            "shortcuts": {"tool.erase": ["w"], "tool.stamp": ["3"], "tool.tags": ["4"],
                          "tool.move": ["q"], "tool.select": ["1"], "tool.paint": ["2"],
                          "view.fit": ["f"], "view.zoom_in": [], "view.pan_left": ["Alt+a"],
                          "level.down": ["z"], "edit.redo": ["Ctrl+y"], "file.new": []},
            "brush_pins": ["t_dungeon", "t_hazardous"], "brush_recent": []})
        shortcuts.run_shortcut_updates(st)
        self.assertEqual(st.get("shortcuts"), {})
        self.assertEqual(st.get("shortcut_updates"),
                         [shortcuts.STAGE9_KEYS, shortcuts.STAGE10_KEYS])
        self.assertNotIn("brush_pins", st.values)
        self.assertNotIn("brush_recent", st.values)
        # After Stage 9's update ran: Stage 10's runs alone; keys set later stay.
        st = settings_with({"shortcuts": {"tool.move": ["q"], "tool.erase": ["x"]},
                            "shortcut_updates": [shortcuts.STAGE9_KEYS]})
        shortcuts.run_shortcut_updates(st)
        self.assertEqual(st.get("shortcuts"), {"tool.erase": ["x"]})
        # Once only: a key the user sets to Stage 9's default afterwards stays.
        st.set("shortcuts", {"tool.move": ["q"]})
        shortcuts.run_shortcut_updates(st)
        self.assertEqual(st.get("shortcuts"), {"tool.move": ["q"]})

    def test_the_tag_tool_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "hexmap", "ui", "tag_strip.py")))
        icons = json.loads(source("assets", "ui-icons", "icons.json"))
        self.assertNotIn("tag-chip-pin", icons)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "assets", "ui-icons", "svg",
                                                     "tag-chip-pin.svg")))
        from hexmap import settings
        self.assertNotIn("brush_pins", settings.DEFAULTS)
        self.assertNotIn("brush_recent", settings.DEFAULTS)
        try:
            from hexmap.ui.map_view import TOOLS, TOOL_HINTS
        except ImportError:   # no tkinter
            return
        self.assertEqual([t for t, _n in TOOLS],
                         ["select", "paint", "stamp", "move", "erase", "path", "link"])
        self.assertNotIn("tags", TOOL_HINTS)


def visible_strings():
    """(file, line, text) of every string literal in hexmap/ that isn't a docstring and
    has a space in it: the texts the user can read (labels, messages, tooltips)."""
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
                if (isinstance(n, ast.Constant) and isinstance(n.value, str)
                        and id(n) not in docs and " " in n.value):
                    out.append((os.path.relpath(path, ROOT), n.lineno, n.value))
    return out


class Step1002NamesTest(unittest.TestCase):
    """10.02: Swatches, Icons, Routes, Portals; routes and portals everywhere."""

    # Other senses of "link" the user reads (icons and swatches linked to tags or
    # palette icons, rules to the library, files and web links), and the map file's own
    # internal field list.
    OTHER_LINKS = ("Link icon to", "Link rule to library", "linked file", "web link",
                   "links them to", "linked copies", "file or link", "paint link parts")
    # model.EDIT_PATH_STYLES, an edit kind's id; Windows' registry key where Edge's
    # place is found (app_window.py, Stage 12), which nobody reads.
    INTERNAL = {"path styles", "SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\"}

    def test_no_old_words(self):
        import re
        old = re.compile(r"paintbrush|icon stamp|tag stamp|tag tool|\bbrush|\bpaths?\b|"
                         r"\blinks?\b|\blinked\b|\blinking\b|path tool|link tool", re.I)
        found = [(f, line, text) for f, line, text in visible_strings()
                 if old.search(text) and not any(o in text for o in self.OTHER_LINKS)
                 and text not in self.INTERNAL]
        self.assertEqual(found, [])

    def test_the_tools_names(self):
        try:
            from hexmap.ui.map_view import TOOL_NAMES, TOOLS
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

    def test_undo_labels(self):
        from tests.helpers import make_doc
        from hexmap.paths import BETWEEN, hex_corners
        d = make_doc()
        ring = hex_corners((4, 4))
        pid = d.draw_path(BETWEEN, ring[:3], "ps_river")
        self.assertEqual(d.next_undo().label, "Draw route")
        d.rename_path(pid, "Silverrun")
        self.assertEqual(d.next_undo().label, "Rename route")
        d.restyle_path(pid, "ps_road")
        self.assertEqual(d.next_undo().label, "Change route style")
        sid = d.create_path_style("Lava flow")
        self.assertEqual(d.next_undo().label, "New route style")
        d.delete_path(pid)
        self.assertEqual(d.next_undo().label, "Delete route")
        a, b = (d.sheet.layer, (1, 1)), (d.sheet.layer, (3, 3))
        d.add_link(a, b)
        self.assertEqual(d.next_undo().label, "Make portal")
        d.remove_link(a, b)
        self.assertEqual(d.next_undo().label, "Remove portal")
        self.assertIsNotNone(sid)

    def test_a_saved_hex_details_layout_keeps_its_places(self):
        try:
            from hexmap.ui.details import DETAILS_SECTIONS, details_layout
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


class Step1003TagsByHandTest(unittest.TestCase):
    """10.03: tags are made only in Hex details and the Tags section; the quiet-tag
    check."""

    def test_only_the_tags_section_makes_tags(self):
        # Every window that makes a tag goes through the Tags section's new_tag (Hex
        # details' New... and Child... call it too); the rules window doesn't any more.
        callers = []
        for fn in sorted(os.listdir(os.path.join(ROOT, "hexmap", "ui"))):
            if fn.endswith(".py") and ".create_tag" in source("hexmap", "ui", fn):
                callers.append(fn)
        self.assertEqual(callers, ["tag_panel.py"])
        rules = source("hexmap", "ui", "rules_window.py")
        self.assertFalse("New tag..." in rules or "new_target_tag" in rules,
                         "the rules window has no New tag... button")

    def test_quiet_tags(self):
        from tests.helpers import make_doc
        from hexmap.icons import Icon
        d = make_doc()
        plain = d.create_tag("explored")
        self.assertTrue(d.tag_is_quiet(plain))
        # A look only counts with the Advanced switch on.
        looks = d.create_tag("faction", color="#aa3355")
        self.assertTrue(d.tag_is_quiet(looks), "a color with Advanced off shows nothing")
        d.update_tag(looks, advanced=True)
        self.assertFalse(d.tag_is_quiet(looks))
        self.assertFalse(d.tag_is_quiet(d.create_tag("east", parent=looks)),
                         "a child shows its parent's look")
        for values in ({"icon": Icon(id="x", shape="star")}, {"elevation": 2},
                       {"obstructed": True}, {"movement": {"walk": {"cost": 3}}},
                       {"movement": {"walk": {"impassable": True}}}):
            tid = d.create_tag("t", **values)
            self.assertTrue(d.tag_is_quiet(tid), values)
            d.update_tag(tid, advanced=True)
            self.assertFalse(d.tag_is_quiet(tid), values)
            d.delete_tag(tid)
        self.assertFalse(d.tag_is_quiet("t_nope"))


class Step1004MenuIconsTest(unittest.TestCase):
    """10.04: the pictures' coverage, worked out without Tk."""

    def setUp(self):
        try:
            from hexmap.ui import menu_icons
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


class Step1005SwatchNamesTest(unittest.TestCase):
    """10.05: {swatch} names hexes by their swatch."""

    def test_the_default_template(self):
        from hexmap.model import DEFAULT_NAMING
        self.assertEqual(DEFAULT_NAMING["template"], "{biome:3} | {biome:2} | {swatch} | Hex")

    def test_every_built_in_swatch_names_its_hexes(self):
        from tests.helpers import make_doc
        from hexmap.palettes import BUILTIN_PALETTES, SPECIAL_SWATCHES
        from hexmap.naming import title_case
        d = make_doc()
        stage9 = make_doc()
        stage9.set_global_naming({"template": "{biome:3} | {biome:2} | Hex", "title": True})
        h = (2, 2)
        for pal in BUILTIN_PALETTES:
            for sw in pal.swatches:
                for doc in (d, stage9):
                    doc.set_paint(h, sw.fill, link=(pal.id, sw.id))
                name, from_tags = d.placeholder(h)
                old = stage9.placeholder(h)[0]
                if old != "Hex":
                    self.assertEqual(name, old, "overworld names stay as they were")
                else:
                    self.assertEqual(name, title_case(sw.name), (pal.name, sw.name))
                self.assertTrue(from_tags)
        # Air and Void.
        for sw in SPECIAL_SWATCHES:
            d.set_paint(h, sw.fill)
            self.assertEqual(d.placeholder(h)[0], sw.name)
        # A custom color, or no paint, falls through to the next alternative.
        d.set_paint(h, "#123456")
        self.assertEqual(d.placeholder(h), ("Hex", False))
        d.set_paint(h, None)
        self.assertEqual(d.placeholder(h), ("Hex", False))
        # An underground hex is named by its swatch (Stage 9's cave tags are under
        # "underground", not "biome").
        d.set_paint(h, "#3a3a3a", link=("pal_underground", "sw_underground_cavern"))
        self.assertEqual(d.placeholder(h)[0], "Cavern")

    def test_titles_names_and_find(self):
        from tests.helpers import make_doc
        d = make_doc()
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#336699", "blue lagoon")
        d.set_paint((1, 1), "#336699", link=(pid, sid))
        self.assertEqual(d.placeholder((1, 1)), ("Blue Lagoon", True))
        self.assertEqual(d.hex_title((1, 1)), ("Blue Lagoon", False))
        self.assertIn((1, 1), d.search("lagoon"), "Find matches {swatch} names")
        d.set_global_naming({"template": "{swatch} | Hex", "title": False})
        self.assertEqual(d.placeholder((1, 1))[0], "blue lagoon")
        # Renaming the swatch renames its hexes.
        d.update_swatch(pid, sid, name="reef")
        self.assertEqual(d.placeholder((1, 1))[0], "reef")
        # A swatch whose palette is gone names nothing.
        d.delete_palette(pid)
        self.assertEqual(d.placeholder((1, 1))[0], "Hex")

    def test_the_parser(self):
        from hexmap.naming import SwatchSlot, Template
        tpl = Template("Isle of {swatch} | {Swatch} | Hex")
        self.assertIsNone(tpl.error)
        self.assertIsInstance(tpl.alternatives[0][1], SwatchSlot)
        self.assertIsInstance(tpl.alternatives[1][1], SwatchSlot)
        self.assertEqual(tpl.resolve(lambda c, n: None, lambda: "reef"), ("Isle of Reef", True))
        self.assertEqual(tpl.resolve(lambda c, n: None, lambda: None), ("Hex", False))
        self.assertIsNone(Template("{biome:2} {swatch} | Hex").error, "not a second category")
        self.assertIn("{swatch} needs none", Template("{bio}").error)

    def test_the_saved_template_once(self):
        from hexmap.naming import SWATCH_UPDATE, update_saved_template, with_swatch
        self.assertEqual(with_swatch("{biome:3} | {biome:2} | Hex"),
                         "{biome:3} | {biome:2} | {swatch} | Hex")
        self.assertEqual(with_swatch("{region:2} | Unknown land"),
                         "{region:2} | {swatch} | Unknown land")
        for kept in ("{biome:2}", "{biome:2} | {region:1}", "Hex", "{swatch} | Hex",
                     "{biome:2} | {swatch} | Hex"):
            self.assertEqual(with_swatch(kept), kept)
        st = settings_with({"placeholder": {"template": "{biome:3} | {biome:2} | Hex",
                                            "title": False}})
        update_saved_template(st)
        self.assertEqual(st.get("placeholder"),
                         {"template": "{biome:3} | {biome:2} | {swatch} | Hex", "title": False})
        self.assertEqual(st.get("placeholder_updates"), [SWATCH_UPDATE])
        st.set("placeholder", {"template": "{biome:2} | Hex", "title": True})
        update_saved_template(st)
        self.assertEqual(st.get("placeholder")["template"], "{biome:2} | Hex", "once only")
        # The user's settings (no template of their own): the default follows Stage 10.
        st = settings_with({})
        update_saved_template(st)
        self.assertIsNone(st.get("placeholder"))
        self.assertEqual(st.get("placeholder_updates"), [SWATCH_UPDATE])


class Step1006RoutePalettesTest(unittest.TestCase):
    """10.06: route palettes, the four built-ins, yours, maps' copies, Stage 9's styles."""

    def setUp(self):
        from tests.helpers import make_doc
        from hexmap.model import GridSpec
        self.d = make_doc()
        self.d.new_map(GridSpec("Rectangle", True, 10, 8))

    def test_the_four_built_ins(self):
        from hexmap.paths import BETWEEN, THROUGH
        from hexmap.route_palettes import BUILTIN_ROUTE_PALETTES, DEFAULT_ROUTE_PALETTE
        d = self.d
        self.assertEqual([p.name for p in d.all_route_palettes()],
                         ["Overworld Routes", "Muted Overworld Routes", "Underground Routes",
                          "Muted Underground Routes"])
        self.assertEqual(DEFAULT_ROUTE_PALETTE, BUILTIN_ROUTE_PALETTES[0].id)
        over, muted_over, under, muted_under = BUILTIN_ROUTE_PALETTES
        self.assertEqual([(s.name, s.placement) for s in over.styles], [
            ("River", BETWEEN), ("Stream", BETWEEN), ("Road", BETWEEN), ("Trail", BETWEEN),
            ("Canal", BETWEEN), ("Sea route", THROUGH), ("Wall", BETWEEN)])
        self.assertEqual([(s.name, s.placement) for s in under.styles], [
            ("Underground river", BETWEEN), ("Tunnel", THROUGH), ("Mine track", THROUGH),
            ("Crawlway", THROUGH), ("Rope bridge", THROUGH), ("Collapsed passage", THROUGH)])
        # Stage 9's four as they were (S9-41), with their ids.
        self.assertEqual([s.to_dict() for s in over.styles[:4]], [
            {"id": "ps_river", "name": "River", "color": "#3f86c9", "width": 0.16,
             "line": "solid", "shape": "curved", "border": False, "border_color": "#2b2f36",
             "placement": "between", "tags": []},
            {"id": "ps_stream", "name": "Stream", "color": "#7fb7e6", "width": 0.08,
             "line": "solid", "shape": "curved", "border": False, "border_color": "#2b2f36",
             "placement": "between", "tags": []},
            {"id": "ps_road", "name": "Road", "color": "#d2b27c", "width": 0.12,
             "line": "solid", "shape": "straight", "border": True, "border_color": "#3b2f22",
             "placement": "between", "tags": []},
            {"id": "ps_trail", "name": "Trail", "color": "#b08d5e", "width": 0.06,
             "line": "dashed", "shape": "straight", "border": False,
             "border_color": "#2b2f36", "placement": "between", "tags": []}])
        looks = {s.name: (s.line, s.shape, s.border) for p in (over, under) for s in p.styles}
        self.assertEqual(looks["Canal"][1], "straight")
        self.assertEqual(looks["Sea route"][0], "dashed")
        self.assertEqual(looks["Wall"][1], "straight")
        self.assertEqual(looks["Underground river"][0], "wavy")
        self.assertTrue(looks["Tunnel"][2], "a border")
        self.assertEqual(looks["Mine track"][:2], ("dashed", "straight"))
        self.assertEqual(looks["Rope bridge"][:2], ("dashed", "straight"))
        self.assertEqual(looks["Collapsed passage"][0], "dashed")
        wall = over.style("ps_wall")
        self.assertGreater(wall.width, over.style("ps_river").width, "thick")
        self.assertLess(under.style("ps_crawlway").width, under.style("ps_tunnel").width)
        # The muted twins: the same but for colors; every color differs.
        for pal, twin in ((over, muted_over), (under, muted_under)):
            for a, b in zip(pal.styles, twin.styles):
                da, db = a.to_dict(), b.to_dict()
                self.assertEqual(db["id"], a.id.replace("ps_", "ps_muted_", 1))
                self.assertNotEqual(da["color"], db["color"], a.name)
                for key in ("id", "color", "border_color"):
                    del da[key], db[key]
                self.assertEqual(da, db, a.name)
            self.assertEqual(len(pal.styles), len(twin.styles))
        # No built-in style gives tags; every style id is unique; all read-only.
        ids = [s.id for p in BUILTIN_ROUTE_PALETTES for s in p.styles]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(not s.tags and s.builtin for p in BUILTIN_ROUTE_PALETTES
                            for s in p.styles))
        self.assertEqual(len(d.all_path_styles()), 26)
        self.assertIs(d.route_palette_of("ps_muted_wall"), muted_over)

    def test_built_ins_are_read_only(self):
        from hexmap.model import TagError
        d = self.d
        for act in (lambda: d.create_path_style("X", "rp_overworld"),
                    lambda: d.update_path_style("ps_tunnel", width=0.3),
                    lambda: d.rename_route_palette("rp_underground", "Caves"),
                    lambda: d.delete_route_palette("rp_overworld"),
                    lambda: d.move_path_style("ps_canal", -1),
                    lambda: d.delete_path_style("ps_wall")):
            with self.assertRaises(TagError):
                act()
        self.assertIsNone(d.next_undo())

    def test_yours_one_undo_step_each(self):
        from hexmap.model import EDIT_PATH_STYLES
        from hexmap.paths import THROUGH
        d = self.d

        def step(label):
            self.assertEqual((d.next_undo().label, d.next_undo().kind), (label, EDIT_PATH_STYLES))
        pid = d.create_route_palette("Lava lands")
        step("New route palette")
        sid = d.create_path_style("Lava flow", pid, color="#e0502a", tags=["t_hazardous"])
        step("New route style")
        self.assertEqual(d.route_palette(pid).styles[0].id, sid)
        d.rename_route_palette(pid, "Fire lands")
        step("Rename route palette")
        copy = d.duplicate_route_palette(pid)
        step("Duplicate route palette")
        twin = d.route_palette(copy)
        self.assertEqual(twin.name, "Fire lands (copy)")
        self.assertNotEqual(twin.styles[0].id, sid, "a copy's styles have ids of their own")
        self.assertEqual(twin.styles[0].tags, ["t_hazardous"])
        mine = d.duplicate_route_palette("rp_underground")
        self.assertEqual(d.route_palette(mine).name, "Underground Routes (copy)")
        self.assertFalse(any(s.builtin for s in d.route_palette(mine).styles))
        d.move_route_palette(mine, -1)
        step("Reorder route palettes")
        self.assertEqual([p.id for p in d.all_route_palettes()][4:], [pid, mine, copy])
        # A palette's routes: deleting it draws them as River (S9-48's rule); undo.
        r = d.draw_path(THROUGH, [(2, 2), (3, 2)], sid)
        self.assertIn("t_hazardous", d.all_tags((2, 2)))
        self.assertEqual(d.route_palette_usage(pid), 1)
        self.assertEqual(d.delete_route_palette(pid), 1)
        step("Delete route palette")
        self.assertEqual(d.paths[r].style, "ps_river")
        self.assertNotIn("t_hazardous", d.all_tags((2, 2)))
        d.undo()
        self.assertEqual(d.paths[r].style, sid)
        self.assertEqual(d.path_style(sid).name, "Lava flow", "the style index follows undo")
        self.assertIn("t_hazardous", d.all_tags((2, 2)))
        # Editing a style's tags: its routes' hexes follow; undo.
        d.update_path_style(sid, tags=["t_village"])
        self.assertEqual(d.path_tags((2, 2)), ("t_village",))
        d.undo()
        self.assertEqual(d.path_tags((2, 2)), ("t_hazardous",))
        # No palette named: the first of yours, or a new "My Routes".
        fresh = __import__("tests.helpers", fromlist=["x"]).make_doc()
        lone = fresh.create_path_style("Lava flow")
        self.assertEqual(fresh.route_palette_of(lone).name, "My Routes")
        self.assertEqual(fresh.next_undo().label, "New route style", "one step for both")
        fresh.undo()
        self.assertEqual(fresh.route_palettes, [])
        # A copy of a built-in style goes to yours, named "(copy)".
        c = fresh.duplicate_path_style("ps_tunnel")
        self.assertEqual((fresh.path_style(c).name, fresh.route_palette_of(c).name),
                         ("Tunnel (copy)", "My Routes"))

    def test_paint_only(self):
        from hexmap import modes
        from hexmap.model import EditBlocked
        d = self.d
        pid = d.create_route_palette("Mine")
        d.permits = lambda k: modes.allows(modes.ANNOTATE, k)
        for act in (lambda: d.create_route_palette("More"),
                    lambda: d.create_path_style("X", pid),
                    lambda: d.rename_route_palette(pid, "Y"),
                    lambda: d.delete_route_palette(pid)):
            with self.assertRaises(EditBlocked):
                act()

    def test_maps_carry_copies(self):
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from hexmap.paths import THROUGH
        d = self.d
        pid = d.create_route_palette("Mine")
        lava = d.create_path_style("Lava flow", pid, tags=["t_hazardous"])
        d.create_route_palette("Unused")
        d.draw_path(THROUGH, [(2, 2), (3, 2)], lava)
        d.draw_path(THROUGH, [(5, 5), (6, 5)], "ps_canal")
        d.draw_path(THROUGH, [(5, 6), (6, 6)], "ps_road")
        raw = storage.map_to_dict(d)
        self.assertEqual([p["name"] for p in raw["route_palettes"]], ["Mine"])
        self.assertIn("route_palettes", storage.KNOWN_MAP_KEYS)
        # Stage 9's key: every style used but Stage 9's four, so Stage 9 draws it too.
        self.assertEqual(sorted(s["id"] for s in raw["path_styles"]), sorted([lava, "ps_canal"]))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            data, _notice = storage.read_map(path)
            other = Document(starter_library())   # another computer
            other.load(data)
            pal = other.route_palette_of(lava)
            self.assertEqual((pal.name, pal.scope), ("Mine", "map"))
            self.assertEqual(len(other.route_palettes), 1, "no second palette for the copies")
            self.assertIn("t_hazardous", other.all_tags((2, 2)))
            self.assertEqual(other.global_route_palettes_for_save(), [])
            other.promote_route_palette(pal.id)
            self.assertEqual(other.route_palette(pal.id).scope, "global")
            # Here, yours win over the map's copy.
            mine = Document(starter_library(), route_palettes=d.global_route_palettes_for_save())
            mine.load(data)
            self.assertEqual(mine.route_palette_of(lava).scope, "global")
            self.assertEqual(len(mine.route_palettes), 2)

    def test_stage9_maps_and_styles(self):
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from hexmap.route_palettes import MAP_ROUTES, MY_ROUTES
        lava = {"id": "ps_old_lava", "name": "Lava flow", "color": "#e0502a", "width": 0.2,
                "line": "wavy", "shape": "curved", "border": False, "border_color": "#2b2f36",
                "placement": "through", "tags": ["t_hazardous"], "scope": "global"}
        raw = {"format": "hexmap", "version": 2, "app": "Hexplore (stage 9)",
               "grid": {"shape": "Rectangle", "pointy": True, "cols": 8, "rows": 6},
               "paths": [{"id": "p_1", "kind": "through", "points": [[2, 2], [3, 2]],
                          "style": "ps_old_lava", "level": "surface", "scale": 0},
                         {"id": "p_2", "kind": "through", "points": [[4, 4], [5, 4]],
                          "style": "ps_trail", "level": "surface", "scale": 0}],
               "path_styles": [lava]}
        # On another computer: the copies come in one palette of the map's own.
        d = Document(starter_library())
        d.load(storage.dict_to_mapdata(raw))
        pal = d.route_palette_of("ps_old_lava")
        self.assertEqual((pal.name, pal.scope), (MAP_ROUTES, "map"))
        self.assertEqual(d.path_style("ps_old_lava").color, "#e0502a")
        self.assertIn("t_hazardous", d.all_tags((2, 2)))
        self.assertEqual(d.path_style("ps_trail").name, "Trail")
        # Here, after the move: found in "My Routes"; no palette for the map.
        with tempfile.TemporaryDirectory() as tmp:
            old = os.path.join(tmp, "path_styles.json")
            with open(old, "w", encoding="utf-8") as f:
                json.dump({"format": "hexmap-path-styles", "version": 1, "styles": [lava]}, f)
            def read(path):
                with open(path, "rb") as fh:
                    return fh.read()
            before = read(old)
            new = os.path.join(tmp, "route_palettes.json")
            f9 = storage.RoutePaletteFile(new, old)
            palettes, notice, write = f9.load()
            self.assertIsNone(notice)
            self.assertTrue(write, "written at once")
            self.assertEqual([(p.name, [s.id for s in p.styles]) for p in palettes],
                             [(MY_ROUTES, ["ps_old_lava"])])
            f9.save(palettes)
            again, notice, write = storage.RoutePaletteFile(new, old).load()
            self.assertFalse(write, "once only")
            self.assertEqual([p.id for p in again], [p.id for p in palettes])
            self.assertEqual(read(old), before, "Stage 9's file is left as it was")
            here = Document(starter_library(), route_palettes=again)
            here.load(storage.dict_to_mapdata(raw))
            self.assertEqual(here.route_palette_of("ps_old_lava").name, MY_ROUTES)
            self.assertEqual(len(here.route_palettes), 1)
            # No Stage 9 file: nothing to move, nothing written.
            self.assertEqual(storage.RoutePaletteFile(os.path.join(tmp, "x.json"),
                                                      os.path.join(tmp, "none.json")).load(),
                             ([], None, False))
        # The user's own user_data (from GitHub) has no path_styles.json.
        self.assertFalse(os.path.exists(os.path.join(ROOT, "user_data", "path_styles.json")))


class Step1007RoutePaletteBarTest(unittest.TestCase):
    """10.07: the Route Tool's palette dropdown and Edit > Route Palettes..."""

    def test_the_command_and_the_setting(self):
        from hexmap.settings import DEFAULTS
        self.assertEqual(DEFAULTS["route_palette"], "rp_overworld")
        names = {c[0]: c[1] for c in shortcuts.COMMANDS}
        self.assertEqual(names["edit.path_styles"], "Route palettes...")
        app = source("hexmap", "ui", "app.py")
        self.assertIn('label="Route Palettes..."', app)
        self.assertNotIn("Route Styles...", app)
        self.assertNotIn("PathStylesWindow", source("hexmap", "ui", "path_styles.py"))

    def test_the_route_palette_is_picked_apart(self):
        # Only the app keeps the route palette on show: choosing a swatch palette never
        # touches it, and the document has no "active" route palette.
        from tests.helpers import make_doc
        d = make_doc()
        d.use_palette("pal_parchment")
        self.assertFalse(hasattr(d, "active_route_palette"))
        self.assertNotIn("route_palette", source("hexmap", "model.py").split(
            "def use_palette", 1)[1].split("def ", 1)[0])

    def test_look_text(self):
        from hexmap.route_palettes import BUILTIN_ROUTE_PALETTES
        from hexmap.ui.path_styles import look_text
        over, _m, under, _mu = BUILTIN_ROUTE_PALETTES
        self.assertEqual(look_text(over.style("ps_road")), "solid, straight, 12%, border")
        self.assertEqual(look_text(under.style("ps_underground_river")),
                         "wavy, gently curved, 14%")


class Step1008ClickZoneTest(unittest.TestCase):
    """10.08: the Route Tool only draws; the click zone; only routes near are looked at."""

    def view(self, d, size, scale=1.0):
        from types import SimpleNamespace
        from hexmap.path_draw import world_points
        from hexmap.render import View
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
        from hexmap.ui.path_tool import click_zone
        d = self.d
        self.assertEqual(click_zone(self.view(d, 80)), 20, "a quarter of a hex up close")
        self.assertEqual(click_zone(self.view(d, 20)), 10, "never less than 10 px")
        self.assertEqual(click_zone(self.view(d, 20, scale=1.5)), 15, "at 150% display")

    def test_hits_misses_and_the_nearer_line(self):
        import math
        from hexmap.paths import THROUGH
        from hexmap.ui.path_tool import click_zone, route_at, route_reach, routes_near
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
        from hexmap.ui.path_tool import candidates, click_zone, route_at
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
        tool = source("hexmap", "ui", "path_tool.py")
        self.assertNotIn("CutGesture", tool)
        self.assertNotIn("delete_path", tool.split("def path_menu", 1)[1],
                         "no Delete in the route's menu (Erase's Alt deletes, 10.09)")
        self.assertNotIn("Shift+drag cuts", source("hexmap", "ui", "map_view.py"))


class Step1009EraseTest(unittest.TestCase):
    """10.09: Erase's keys; routes on Alt; everything takes the routes touching a hex."""

    def setUp(self):
        from tests.helpers import make_doc
        from hexmap.model import GridSpec
        self.d = make_doc()
        self.d.new_map(GridSpec("Rectangle", True, 12, 9))

    def test_the_table(self):
        try:
            from hexmap.ui.map_view import ERASE_MODES, ROUTES_ONLY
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

    def prepare(self):
        from hexmap.icons import Icon
        from hexmap.paths import BETWEEN, THROUGH, hex_corners
        d = self.d
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#336699", "reef", tags=["t_coral_reef"])
        h = (4, 4)
        d.set_paint(h, "#336699", link=(pid, sid))
        d.assign_tag([h], "t_village")
        icon_pal = d.create_icon_palette("Mine icons", [Icon(shape="ring", name="Ring")])
        ring = d.icon_palette(icon_pal).icons[0]
        d.set_palette_icon_tags(icon_pal, ring.id, ["t_dungeon"])
        d.place_icon([h], d.palette_icon(ring.id))
        d.set_name([h], "Here")
        lava = d.create_path_style("Lava flow", tags=["t_hazardous"])
        river = d.draw_path(BETWEEN, hex_corners(h)[:3], "ps_river")
        road = d.draw_path(THROUGH, [(3, 4), (4, 4), (5, 4)], lava)
        far = d.draw_path(THROUGH, [(8, 1), (9, 1)], "ps_road")
        d.seal_history()
        return h, river, road, far

    def test_paint_and_icons_keep_hand_tags(self):
        from hexmap.model import ERASE_ICONS, ERASE_PAINT
        d = self.d
        h, river, road, far = self.prepare()
        self.assertTrue({"t_coral_reef", "t_dungeon", "t_hazardous", "t_village"}
                        <= set(d.all_tags(h)))
        d.erase(h, (ERASE_PAINT, ERASE_ICONS), "Erase paint and icons")
        tags = set(d.all_tags(h))
        self.assertNotIn("t_coral_reef", tags, "a color's tags go with its paint")
        self.assertNotIn("t_dungeon", tags, "an icon's tags go with the icon")
        self.assertTrue({"t_village", "t_hazardous"} <= tags, "hand and route tags stay")
        self.assertEqual(d.cells[h].name, "Here")
        self.assertEqual(len(d.paths), 3)

    def test_everything_takes_touching_routes_whole(self):
        from hexmap.model import ERASE_ALL, ERASE_ROUTES
        d = self.d
        h, river, road, far = self.prepare()
        before = {pid: p.copy() for pid, p in d.paths.items()}
        d.begin("Erase everything", kind="paint")
        d.erase(h, (ERASE_ALL, ERASE_ROUTES), "Erase everything")
        d.commit()
        self.assertNotIn(h, d.cells)
        self.assertEqual(set(d.paths), {far}, "the Between and Through routes went whole")
        self.assertNotIn("t_hazardous", d.all_tags((3, 4)), "with their tags")
        self.assertEqual(d.next_undo().label, "Erase everything")
        d.undo()
        self.assertEqual(d.paths, before)
        self.assertEqual(d.cells[h].name, "Here")
        self.assertIn("t_hazardous", d.all_tags((3, 4)))

    def test_routes_on_levels_and_scales(self):
        from hexmap.model import ERASE_ALL, ERASE_ROUTES
        from hexmap.paths import THROUGH
        from hexmap.sheets import SURFACE
        d = self.d
        h, river, road, far = self.prepare()
        cave = d.add_level("Caves", 1)
        d.show_level(cave)
        tunnel = d.draw_path(THROUGH, [(3, 4), (4, 4)], "ps_tunnel")
        d.erase(h, (ERASE_ALL, ERASE_ROUTES), "Erase everything")
        self.assertNotIn(tunnel, d.paths)
        self.assertIn(road, d.paths, "the Surface's routes stay")
        d.show_level(SURFACE)
        # A smaller Scale: its own routes only.
        d.add_scale("Local")
        d.dive(h)
        self.assertEqual(d.sheet.scale, 1)
        a = next(iter(d.view_order))
        b = next(n for n in d.view_order if n != a and abs(n[0] - a[0]) + abs(n[1] - a[1]) == 1
                 and (n[0] - a[0], n[1] - a[1]) in ((1, 0), (0, 1)))
        small = d.draw_path(THROUGH, [a, b], "ps_trail")
        d.erase(a, (ERASE_ALL, ERASE_ROUTES), "Erase everything")
        self.assertNotIn(small, d.paths)
        self.assertEqual({road, river, far} & set(d.paths), {road, river, far})

    def test_sections(self):
        from hexmap.paths import segments
        d = self.d
        h, river, road, far = self.prepare()
        steps = segments("through", d.paths[road].points)
        d.cut_paths([steps[0]])
        self.assertEqual(d.next_undo().label, "Erase route sections")
        self.assertEqual(d.paths[road].points, [(4, 4), (5, 4)])
        d.undo()
        self.assertEqual(len(d.paths[road].points), 3)


class Step1010HoverTest(unittest.TestCase):
    """10.10: the hover window's order and folds."""

    def test_the_folds_and_the_setting(self):
        from hexmap.settings import DEFAULTS
        self.assertEqual(DEFAULTS["hover_folds"], [])
        try:
            from hexmap.ui.hover import SECTIONS
        except ImportError:
            self.skipTest("tkinter is not available")
        # 11.06 put Routes and Portals after Coordinates.
        self.assertEqual(SECTIONS, (("coords", "Coordinates"), ("routes", "Routes"),
                                    ("portals", "Portals"), ("tags", "Tags & Fields"),
                                    ("icons", "Icons")))
        app = source("hexmap", "ui", "app.py")
        # Folds are kept in the order of SECTIONS whatever order they were clicked in.
        self.assertIn('self.hover_folds = [k for k, _name in HOVER_SECTIONS if k in folded]',
                      app)
        # The Showcase card keeps its own layout (describe_hex's full form; 11.06 lists
        # its routes and portals apart).
        self.assertIn("describe_hex(h, brief=False, with_tags=False,",
                      source("hexmap", "ui", "overlay_column.py"))


class Step1011ScalesTest(unittest.TestCase):
    """10.11: Scales as its own section, after Layers, once; its stash symbol."""

    def test_the_default_order_and_the_update(self):
        from hexmap.panel_layout import (DEFAULT_SECTION_ORDER, SCALES_SECTION, STAGE8_LAYOUT,
                                         run_layout_updates, with_scales)
        self.assertEqual(DEFAULT_SECTION_ORDER.index("Scales"),
                         DEFAULT_SECTION_ORDER.index("Layers") + 1)
        # The user's own settings (Stage 8's, from GitHub): Scales after Layers, once.
        with open(os.path.join(ROOT, "user_data", "settings.json"), encoding="utf-8") as f:
            raw = json.load(f)
        st = settings_with(raw)
        if SCALES_SECTION in (raw.get("layout_updates") or []):
            # The user has run Stage 10 since, so the update is recorded: it doesn't run
            # again, and their order stays (Stage 11 found their settings this way).
            self.assertFalse(run_layout_updates(st))
            self.assertEqual(st.get("section_order"), raw["section_order"])
            st = settings_with({"section_order": ["Hover", "Find", "View",
                                                  "Overlays on selected hex", "Layers",
                                                  "Grid", "Icons", "Tags", "Tag priority"],
                                "layout_updates": [STAGE8_LAYOUT], "stashed": ["card"]})
            raw = {"stashed": ["card"]}
        self.assertTrue(run_layout_updates(st))
        order = st.get("section_order")
        self.assertEqual(order, ["Hover", "Find", "View", "Overlays on selected hex", "Layers",
                                 "Scales", "Grid", "Icons", "Tags", "Tag priority"])
        self.assertEqual(st.get("layout_updates"), [STAGE8_LAYOUT, SCALES_SECTION])
        self.assertEqual(st.get("stashed"), raw["stashed"], "the stashes stay")
        # Their own arrangement afterwards is kept.
        st.set("section_order", ["Scales"] + [t for t in order if t != "Scales"])
        self.assertFalse(run_layout_updates(st))
        self.assertEqual(st.get("section_order")[0], "Scales")
        self.assertEqual(with_scales(["Grid"]), ["Grid", "Scales"], "no Layers: at the end")
        self.assertEqual(with_scales("nonsense"), ["Scales"])

    def test_the_stash_symbol(self):
        with open(os.path.join(ROOT, "assets", "ui-icons", "icons.json"), encoding="utf-8") as f:
            sizes = json.load(f)
        self.assertEqual(sizes["stash-scales"], [24, 24])
        for name in ("stash-scales.svg", "stash-scales--state2.svg"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "assets", "ui-icons", "svg", name)))
        self.assertIn('"Scales": "scales"', source("hexmap", "ui", "app.py"))
        self.assertIn('"scales"', source("hexmap", "ui", "symbols.py"))
        # The Layers section no longer builds the Scales.
        self.assertNotIn("scale_tree", source("hexmap", "ui", "layers_panel.py"))
        self.assertIn('self.adv_head.configure(text="Advanced")',
                      source("hexmap", "ui", "scales_panel.py"))


class Step1012FitTest(unittest.TestCase):
    """10.12: rows of buttons that wrap, padding read right, the minimum widths."""

    def test_flow_places(self):
        from hexmap.ui.fit import flow_places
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
        from hexmap.ui.fit import _ints, _pair
        self.assertEqual(_pair(4), (4, 4))
        self.assertEqual(_pair("0 6"), (0, 6))
        self.assertEqual(_pair((3, 5)), (3, 5))
        self.assertEqual(_pair(""), (0, 0))
        self.assertEqual(_ints("{2 4} 6"), [2, 4, 6])

    def test_minimum_widths_and_order(self):
        from hexmap.ui import app
        self.assertEqual(app.MIN_PANEL_WIDTHS, {"left": 200, "right": 180})
        self.assertNotIn("MIN_PANEL_WIDTH,", source("hexmap", "ui", "app.py"))
        # Scroll bars are packed before their lists, so a narrow panel keeps them.
        for parts in (("find_panel.py",), ("layers_panel.py",), ("tag_panel.py",)):
            text = source("hexmap", "ui", *parts)
            for bar in [i for i in range(len(text)) if text.startswith('sb.pack(side="right"', i)]:
                self.assertNotIn('.pack(side="left"', text[bar - 120:bar], parts)
        text = source("hexmap", "ui", "widgets.py")
        self.assertIn('self._vbar.pack(side="right", fill="y", before=self._canvas)', text)
        # A section's header buttons are packed before its title, which wraps.
        self.assertLess(text.index("            tools(self.header)\n        self.label.pack"),
                        text.index("self.label.wraps_in_row = True"))


class Step1013ThemesTest(unittest.TestCase):
    """10.13: themes, Claude Classic, every color read from the theme, icons recolored."""

    STAGE9 = {"BG": "#111318", "PANEL": "#1a1d24", "TOOLBAR": "#1a1d24", "FIELD": "#252a33",
              "BUTTON": "#2a303b", "BUTTON_HOVER": "#363d4b", "BORDER": "#2e3440",
              "MUTED": "#8b93a3", "DISABLED": "#555c69", "ACCENT": "#5b8cff",
              "ACCENT_HOVER": "#7aa2ff", "WARNING": "#ffb454", "MAP_TAG": "#8fb3ff",
              "FG": "#e6e9ef", "MAP_BG": "#0d0f13", "ON_ACCENT": "#ffffff"}
    PROBE = {"background": "#201a10", "panels": "#2a2418", "text": "#f4e6d0",
             "accent": "#e07030", "borders": "#4a3e2c", "muted": "#b0a090"}

    def test_claude_classic_is_stage9(self):
        from hexmap import themes
        from hexmap.colors import CANVAS_BG, FG
        from hexmap.ui import theme
        theme.use(themes.CLASSIC)
        for name, color in self.STAGE9.items():
            self.assertEqual(getattr(theme, name), color, name)
        self.assertEqual(themes.work_out(themes.CLASSIC_COLORS), themes.CLASSIC_COLORS)
        self.assertEqual((theme.MAP_BG, theme.FG), (CANVAS_BG, FG))
        self.assertTrue(theme.is_classic())
        self.assertEqual(themes.CLASSIC_ID, "claude-classic")
        self.assertEqual(themes.ROLE_KEYS[:3], ("background", "map", "panels"))
        self.assertEqual(len(themes.ROLES), 16)

    def test_worked_out_roles(self):
        from hexmap.themes import MAIN_ROLES, ROLE_KEYS, blend, contrast, work_out
        given = {"background": "#1c1a23", "panels": "#25222e", "text": "#efecf6",
                 "accent": "#b59cff", "borders": "#3f394f"}
        c = work_out(given)
        self.assertEqual(tuple(c), ROLE_KEYS)
        for k in MAIN_ROLES:
            self.assertEqual(c[k], given[k])
        self.assertEqual(c["toolbar"], "#25222e")
        self.assertEqual(c["map"], blend("#1c1a23", "#000000", 0.25))
        self.assertEqual(c["fields"], blend("#25222e", "#efecf6", 0.06))
        self.assertEqual(c["buttons"], blend("#25222e", "#efecf6", 0.09))
        self.assertEqual(c["muted"], blend("#efecf6", "#25222e", 0.45))
        self.assertEqual(c["accent_hover"], blend("#b59cff", "#ffffff", 0.2))
        self.assertEqual(c["on_accent"], "#1c1a23", "a light accent takes dark text")
        self.assertEqual(work_out(dict(given, accent="#3050c0"))["on_accent"], "#ffffff")
        self.assertEqual(work_out(dict(given, muted="#123456"))["muted"], "#123456",
                         "a given color wins")
        self.assertEqual(work_out({})["panels"], "#1a1d24", "Claude Classic's stand in")
        self.assertAlmostEqual(contrast("#ffffff", "#000000"), 21.0)
        self.assertAlmostEqual(contrast("#777777", "#777777"), 1.0)

    def test_theme_round_trip(self):
        from hexmap.themes import Theme
        t = Theme("t_x", "Mine", {"background": "#1C1A23", "accent": "#b59cff",
                                  "bogus": "#000000", "text": "red"})
        self.assertEqual(t.given, {"background": "#1c1a23", "accent": "#b59cff"})
        back = Theme.from_dict(t.to_dict())
        self.assertEqual((back.id, back.name, back.given), ("t_x", "Mine", t.given))
        self.assertFalse(back.builtin)
        self.assertIsNone(Theme.from_dict({"name": "no id"}))
        self.assertEqual(t.copy("t_y", "Copy").colors(), t.colors())

    def test_every_color_read_from_the_theme(self):
        """No interface module takes a theme color by value: none imports one, and none
        reads one when it is imported (a default argument, a module or class value)."""
        import ast
        colors = {"BG", "PANEL", "TOOLBAR", "FIELD", "BUTTON", "BUTTON_HOVER", "BORDER",
                  "MUTED", "DISABLED", "ACCENT", "ACCENT_HOVER", "WARNING", "MAP_TAG", "FG",
                  "MAP_BG", "ON_ACCENT"}
        ui = os.path.join(ROOT, "hexmap", "ui")
        for fn in sorted(os.listdir(ui)):
            if not fn.endswith(".py") or fn == "theme.py":
                continue
            tree = ast.parse(source("hexmap", "ui", fn))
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
        from hexmap.ui.recolor import EXTRA, FIXED, ColorMap, read_png, recolored, write_png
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


class Step1014BuiltinThemesTest(unittest.TestCase):
    """10.14: the twelve built-in themes, readable; the default, once."""

    # Stage 12 (12.13) names five of them "(Dark)", beside their light twins.
    NAMES = ["Color No. 216-190-216", "Claude Classic", "Pink as Hell (Dark)",
             "Balaclavas Are Forever", "Waterlogged Lab Coat (Dark)", "The Value of Teamwork",
             "Mann Co. Orange", "Team Spirit", "The Bitter Taste of Defeat and Lime",
             "A Distinctive Lack of Hue (Dark)", "Peculiarly Drab Tincture (Dark)",
             "A Mann's Mint (Dark)"]

    def test_the_twelve_in_order(self):
        from hexmap import themes
        self.assertEqual([t.name for t in themes.BUILTIN_THEMES], self.NAMES)
        self.assertTrue(all(t.builtin for t in themes.BUILTIN_THEMES))
        self.assertEqual(len(set(themes.BUILTIN_IDS)), 12)
        self.assertEqual(themes.DEFAULT_THEME, "color-no-216-190-216")
        self.assertEqual(themes.BUILTIN_THEMES[0].id, themes.DEFAULT_THEME)
        # Color No. 216-190-216 (Lavender fog) as pitched, eleven roles.
        lav = themes.builtin(themes.DEFAULT_THEME).colors()
        for role, color in (("background", "#1c1a23"), ("panels", "#25222e"),
                            ("fields", "#312d3c"), ("buttons", "#393446"),
                            ("button_hover", "#463f57"), ("borders", "#3f394f"),
                            ("text", "#efecf6"), ("muted", "#ada6c0"), ("accent", "#b59cff"),
                            ("accent_hover", "#c9b7ff"), ("on_accent", "#1c1a23")):
            self.assertEqual(lav[role], color, role)
        # The other ten: the pitch table's eight columns.
        pink = themes.builtin("pink-as-hell")
        self.assertEqual(pink.given, dict(zip(themes.PITCHED_ROLES, (
            "#0f0d1a", "#171427", "#211c37", "#282241", "#2f284e", "#ece8fb", "#9a92c4",
            "#ff6ec7"))))
        self.assertEqual(themes.builtin("a-manns-mint").given["accent"], "#3ee0a9")
        self.assertEqual(themes.PITCH_NAMES["a-distinctive-lack-of-hue"], "High contrast")
        for t in themes.BUILTIN_THEMES[2:]:
            self.assertEqual(set(t.given), set(themes.PITCHED_ROLES), t.name)

    def test_readable_in_every_theme(self):
        from hexmap import themes
        from hexmap.colors import FIND, HOVER, SELECT
        for t in themes.BUILTIN_THEMES:
            self.assertEqual(t.readability(), [], t.name)
            c = t.colors()
            # Text on the accent reads at least as well as the other choice would.
            other = "#ffffff" if c["on_accent"] != "#ffffff" else c["background"]
            if t.id != themes.CLASSIC_ID:
                self.assertGreaterEqual(themes.contrast(c["on_accent"], c["accent"]),
                                        themes.contrast(other, c["accent"]), t.name)
            # The map's own marks stay readable on its background.
            for mark in (SELECT, FIND, HOVER):
                self.assertGreaterEqual(themes.contrast(mark, c["map"]),
                                        themes.MIN_MARK_CONTRAST, (t.name, mark))
        # Dark text on the light accents the brief names.
        for tid in ("color-no-216-190-216", "a-distinctive-lack-of-hue",
                    "the-bitter-taste-of-defeat-and-lime", "waterlogged-lab-coat",
                    "a-manns-mint", "peculiarly-drab-tincture"):
            c = themes.builtin(tid).colors()
            self.assertEqual(c["on_accent"], c["background"], tid)
        self.assertEqual(themes.CLASSIC.colors()["on_accent"], "#ffffff")

    def test_the_default_once(self):
        from hexmap.themes import DEFAULT_THEME, THEME_UPDATE, run_theme_update
        st = settings_with({})
        self.assertTrue(run_theme_update(st))
        self.assertEqual(st.get("theme"), DEFAULT_THEME)
        self.assertEqual(st.get("theme_updates"), [THEME_UPDATE])
        st = settings_with({"theme": "claude-classic"})
        run_theme_update(st)
        self.assertEqual(st.get("theme"), DEFAULT_THEME, "Classic's look takes the default")
        st = settings_with({"theme": "pink-as-hell"})
        run_theme_update(st)
        self.assertEqual(st.get("theme"), "pink-as-hell", "a theme picked stays")
        # Once: Claude Classic picked afterwards stays.
        st.set("theme", "claude-classic")
        self.assertFalse(run_theme_update(st))
        self.assertEqual(st.get("theme"), "claude-classic")
        # The user's own settings (Stage 8's look, from GitHub): the default, once.
        with open(os.path.join(ROOT, "user_data", "settings.json"), encoding="utf-8") as f:
            raw = json.load(f)
        if THEME_UPDATE in (raw.get("theme_updates") or []):
            # The user has run Stage 10 since: the update is recorded and doesn't run again.
            st = settings_with(raw)
            self.assertFalse(run_theme_update(st))
            self.assertEqual(st.get("theme"), raw.get("theme"))
            raw = {k: v for k, v in raw.items() if k not in ("theme", "theme_updates")}
        self.assertNotIn("theme", raw)
        st = settings_with(raw)
        self.assertTrue(run_theme_update(st))
        self.assertEqual(st.get("theme"), DEFAULT_THEME)


class Step1015ThemeFileTest(unittest.TestCase):
    """10.15: your themes in user_data/themes.json."""

    def test_round_trip(self):
        from hexmap import storage
        from hexmap.settings import themes_path, user_data_dir
        from hexmap.themes import Theme
        self.assertEqual(os.path.dirname(themes_path()), user_data_dir())
        self.assertEqual(os.path.basename(themes_path()), "themes.json")
        path = os.path.join(tempfile.mkdtemp(prefix="hexmap-th-"), "themes.json")
        f = storage.ThemeFile(path)
        self.assertEqual(f.load(), ([], None), "no file yet: none")
        mine = [Theme("t_a", "Dusk", {"background": "#101018", "accent": "#ff8800"}),
                Theme("t_b", "Dawn", {"panels": "#202030", "muted": "#9090a0"})]
        f.save(mine)
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        self.assertEqual(d["format"], "hexmap-themes")
        d["themes"].append({"id": "claude-classic", "name": "Not mine", "colors": {}})
        d["themes"].append({"id": "t_a", "name": "Twice", "colors": {}})
        d["themes"].append({"name": "No id"})
        d["later"] = {"kept": True}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(d, fh)
        f2 = storage.ThemeFile(path)
        got, notice = f2.load()
        self.assertIsNone(notice)
        self.assertEqual([(t.id, t.name, t.given) for t in got],
                         [(t.id, t.name, t.given) for t in mine])
        f2.save(got)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["later"], {"kept": True}, "unknown keys ride along")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("{ not json")
        got, notice = storage.ThemeFile(path).load()
        self.assertEqual(got, [])
        self.assertIn("could not be read", notice)


class Step1016LauncherTest(unittest.TestCase):
    """10.16: the launcher rebuilt for its stage, and what a saved map says it came from
    (Stage 11 checks which, 11.17)."""

    EXE = os.path.join(ROOT, "Click here to start.exe")

    def test_the_source_names_a_stage(self):
        rc = source("launcher", "launcher.rc")
        for needed in ("FILEVERSION ", "PRODUCTVERSION ",
                       '"FileDescription", "Hexplore launcher (Stage ',
                       '"FileVersion", "', '"ProductVersion", "Stage '):
            self.assertIn(needed, rc)
        self.assertIn('name="Hexplore.Launcher" version="',
                      source("launcher", "launcher.manifest"))
        c = source("launcher", "launcher.c")
        self.assertIn('LOG_NAME L"Hexplore.log"', c)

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
        from hexmap import storage
        from hexmap.model import Document, GridSpec, starter_library
        self.assertTrue(storage.APP_NAME.startswith("Hexplore (stage "))
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 4, 3))
        raw = json.loads(storage.map_json_bytes(d).decode("utf-8"))
        self.assertEqual((raw["app"], raw["version"]), (storage.APP_NAME, 2))


if __name__ == "__main__":
    unittest.main()
