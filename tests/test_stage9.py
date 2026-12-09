"""Unit tests for Stage 9, a class per step."""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap import shortcuts, storage  # noqa: E402
from tests.helpers import make_doc  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def source(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class Step901NameTest(unittest.TestCase):
    """9.01: the app is Hexplore; the Tag brush is the Tag Stamp."""

    def test_the_name_the_user_sees(self):
        self.assertIn('APP_TITLE = "Hexplore"', source("hexmap", "ui", "app.py"))
        self.assertIn("Hexplore needs Python 3.9", source("main.py"))
        self.assertTrue(storage.APP_NAME.startswith("Hexplore"))

    def test_internal_names_stay(self):
        # The package, the map files and the ids stay, so nothing saved breaks. (The Tag
        # Stamp's ids went with it in 10.01: their saved keys are dropped, REMOVED.)
        self.assertTrue(os.path.isdir(os.path.join(ROOT, "hexmap")))
        ids = [c[0] for c in shortcuts.COMMANDS]
        for cid in ("tool.paint", "tool.stamp", "tool.path", "tool.link"):
            self.assertIn(cid, ids)
        for cid in ("tool.tags", "brush.up", "brush.down", "brush.collapse", "brush.expand"):
            self.assertIn(cid, shortcuts.REMOVED)

    def test_maps_still_save_and_open(self):
        d = make_doc()
        d.set_paint((1, 1), "#123456")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            self.assertTrue(json.loads(storage.map_json_bytes(d))["app"].startswith("Hexplore"))
            data, notice = storage.read_map(path)
            self.assertIsNone(notice)
            d2 = make_doc()
            d2.load(data)
            self.assertEqual(d2.cells[(1, 1)].paint, "#123456")



class Step902ShortcutsTest(unittest.TestCase):
    """9.02: the Orthodox defaults, the Southpaw mirror and the one-time update."""

    # Stage 10's tool keys (10.01): the Tag Stamp went; Move 4, Erase Q, the Route
    # Tool W, the Portal Tool E.
    ORTHODOX = {
        "tool.select": "1", "tool.paint": "2", "tool.stamp": "3", "tool.move": "4",
        "tool.erase": "q", "tool.path": "w", "tool.link": "e",
        "view.gaps": "v",   # Hex borders: 9.16
        "view.fit": "f",
        "view.labels": "c", "view.pan_left": "Alt+a", "view.pan_right": "Alt+d",
        "view.pan_up": "Alt+w", "view.pan_down": "Alt+s", "level.down": "z",
        "level.up": "x", "level.ghost": "g", "scale.up": "b", "mode.paint": "F1",
        "mode.annotate": "F2", "mode.showcase": "F3", "mode.next": "Tab",
        "mode.previous": "Shift+Tab", "find.focus": "Ctrl+f", "file.save": "Ctrl+s",
        "file.save_as": "Ctrl+Shift+s", "file.export": "Ctrl+e", "edit.undo": "Ctrl+z",
        "edit.redo": "Ctrl+y", "edit.clear_selection": "Escape",
        "view.freeze_hover": "space",   # 13.09: Hold to freeze hover (no mirror place)
    }
    # The brief's Southpaw table, key by key.
    SOUTHPAW = dict(ORTHODOX, **{
        "tool.select": "0", "tool.paint": "9", "tool.stamp": "8", "tool.move": "7",
        "tool.erase": "p", "tool.path": "o", "tool.link": "i",
        "view.gaps": "m",
        "view.pan_left": "Alt+k", "view.pan_right": "Alt+semicolon", "view.pan_up": "Alt+o",
        "view.pan_down": "Alt+l", "view.fit": "j", "view.labels": "comma",
        "level.down": "slash", "level.up": "period", "level.ghost": "h", "scale.up": "n",
        "mode.paint": "F12", "mode.annotate": "F11", "mode.showcase": "F10",
        "mode.next": "backslash", "mode.previous": "Shift+backslash",
    })

    def test_orthodox_defaults(self):
        s = shortcuts.Shortcuts()
        self.assertEqual(s.layout, "orthodox")
        for cid in shortcuts.COMMAND_IDS:
            want = self.ORTHODOX.get(cid)
            self.assertEqual(s.keys(cid), [want] if want else [], cid)

    def test_old_second_keys_are_gone(self):
        s = shortcuts.Shortcuts()
        for spec in ("Home", "Left", "Right", "Up", "Down", "Prior", "Next", "plus", "minus",
                     "equal", "underscore", "KP_Add", "KP_Subtract", "Ctrl+n", "Ctrl+t",
                     "Ctrl+o", "Ctrl+r", "Ctrl+Shift+z", "t", "s", "5", "6", "r"):   # R: 10.01
            self.assertIsNone(s.lookup(spec), spec)

    def test_southpaw_mirrors_every_default(self):
        s = shortcuts.Shortcuts(layout="southpaw")
        for cid in shortcuts.COMMAND_IDS:
            want = self.SOUTHPAW.get(cid)
            self.assertEqual(s.keys(cid), [want] if want else [], cid)
        # The mirror is its own reverse, so switching back gives Orthodox again.
        for cid, spec in self.ORTHODOX.items():
            d = cid in shortcuts.DIRECTIONAL
            self.assertEqual(shortcuts.mirror_spec(shortcuts.mirror_spec(spec, d), d), spec)
        self.assertEqual(shortcuts.display("Shift+semicolon"), "Shift+;")
        self.assertEqual(shortcuts.display("Shift+backslash"), "Shift+\\")
        self.assertEqual(shortcuts.display("comma"), ",")
        self.assertEqual(shortcuts.display("slash"), "/")
        self.assertEqual(shortcuts.display("period"), ".")

    def test_the_mirror_mapping_for_new_keys(self):
        m = shortcuts.mirror_spec
        for a, b in zip("12345qwertasdfgzxcvb", ["0", "9", "8", "7", "6", "p", "o", "i", "u",
                                                 "y", "semicolon", "l", "k", "j", "h", "slash",
                                                 "period", "comma", "m", "n"]):
            self.assertEqual(m(a), b)
            self.assertEqual(m(b), a)
        self.assertEqual(m("e"), "i")    # Path (9.13)
        self.assertEqual(m("r"), "u")    # Link (9.15)
        self.assertEqual(m("v"), "m")    # Hex borders (9.16)
        self.assertEqual(m("F4"), "F9")
        self.assertEqual(m("Ctrl+e"), "Ctrl+e")

    def test_shifted_punctuation_matches(self):
        self.assertEqual(shortcuts.make_spec("colon", shift=True), "Shift+semicolon")
        self.assertEqual(shortcuts.make_spec("bar", shift=True), "Shift+backslash")
        self.assertEqual(shortcuts.make_spec("colon"), "colon")   # no Shift (AZERTY)
        # Tk 9 names punctuation keys by their character.
        self.assertEqual(shortcuts.make_spec("\\"), "backslash")
        self.assertEqual(shortcuts.make_spec(":", shift=True), "Shift+semicolon")
        self.assertEqual(shortcuts.make_spec(",", alt=True), "Alt+comma")
        s = shortcuts.Shortcuts(layout="southpaw")
        self.assertIsNone(s.lookup("Shift+semicolon"), "the Tag Stamp's key went (10.01)")
        self.assertEqual(s.lookup("Shift+backslash"), "mode.previous")
        self.assertEqual(s.lookup("backslash"), "mode.next")

    def test_switching_keeps_your_own_keys(self):
        s = shortcuts.Shortcuts()
        s.assign("view.hover", "y")             # a key the user set
        s.assign("tool.paint", "Shift+p")       # a changed default
        s.set_layout("southpaw")
        self.assertEqual(s.keys("view.hover"), ["y"])
        self.assertEqual(s.keys("tool.paint"), ["Shift+p"])
        self.assertEqual(s.keys("tool.select"), ["0"])
        s.set_layout("orthodox")
        self.assertEqual(s.keys("tool.select"), ["1"])
        self.assertEqual(s.keys("view.hover"), ["y"])
        # Reset follows the layout in use.
        s.set_layout("southpaw")
        s.reset("tool.paint")
        self.assertEqual(s.keys("tool.paint"), ["9"])
        self.assertEqual(shortcuts.Shortcuts(layout="sideways").layout, "orthodox")

    def test_saved_keys_equal_to_the_new_defaults_are_dropped(self):
        # The user's own settings.json of 2026-11-23: every entry is a new default.
        saved = {"tool.erase": ["w"], "tool.stamp": ["3"], "tool.tags": ["4"],
                 "tool.move": ["q"], "tool.select": ["1"], "tool.paint": ["2"],
                 "view.fit": ["f"], "view.zoom_in": [], "view.zoom_out": [],
                 "view.pan_left": ["Alt+a"], "view.pan_right": ["Alt+d"],
                 "view.pan_up": ["Alt+w"], "view.pan_down": ["Alt+s"], "level.down": ["z"],
                 "level.up": ["x"], "edit.redo": ["Ctrl+y"], "file.new": [], "file.open": []}
        self.assertEqual(shortcuts.drop_new_defaults(saved), {})
        mixed = {"tool.select": ["1"], "tool.paint": ["p", "2"], "view.labels": [],
                 "level.ghost": ["g"], "later.command": ["k"], "tool.erase": "junk"}
        self.assertEqual(shortcuts.drop_new_defaults(mixed),
                         {"tool.paint": ["p", "2"], "view.labels": [],
                          "later.command": ["k"], "tool.erase": "junk"})
        self.assertEqual(shortcuts.drop_new_defaults(None), {})
        # After dropping, the switch moves every one of them.
        s = shortcuts.Shortcuts(shortcuts.drop_new_defaults(saved), layout="southpaw")
        self.assertEqual(s.keys("tool.erase"), ["p"], "Stage 10's Southpaw key (10.01)")



class Step903ToolbarTest(unittest.TestCase):
    """9.03: one toolbar row; Erase's chips; text that fits the room left."""

    def test_erase_chips(self):
        from hexmap.model import ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_ROUTES
        try:
            from hexmap.ui.erase_legend import CHIPS, KEYS, erased
        except ImportError:   # no tkinter
            self.skipTest("tkinter is not available")
        # 10.09: a Routes chip; hand tags go only with everything.
        self.assertEqual(CHIPS, ("Paint", "Icons", "Tags", "Routes", "& everything else"))
        self.assertEqual(erased((ERASE_PAINT,)), ["Paint"])
        self.assertEqual(erased((ERASE_PAINT, ERASE_ICONS)), ["Paint", "Icons"])
        self.assertEqual(erased((ERASE_ROUTES,)), ["Routes"])
        self.assertEqual(erased((ERASE_ALL,)), list(CHIPS))
        if sys.platform != "darwin":
            self.assertEqual(KEYS, "Shift: icons  Alt: routes (click whole, drag sections)  "
                                   "Ctrl+Alt: paint and icons  Ctrl+Shift+Alt: everything")

    def test_fit_lines(self):
        try:
            from hexmap.ui.widgets import fit_lines
        except ImportError:
            self.skipTest("tkinter is not available")

        class Font:   # every character 10 pixels wide
            def measure(self, text):
                return 10 * len(text)
        f = Font()
        self.assertEqual(fit_lines("one two three", f, 200, 2), "one two three")
        self.assertEqual(fit_lines("one two three four", f, 100, 2), "one two\nthree four")
        self.assertEqual(fit_lines("one two three four five six", f, 100, 2),
                         "one two\nthree …")
        self.assertEqual(fit_lines("abcdefghijkl", f, 50, 1), "abc …")



class Step905TooltipTest(unittest.TestCase):
    """9.05: tooltips stay on screen; the Fields tooltip's text."""

    def test_tip_position(self):
        from hexmap.ui.place import tip_position
        area = (0, 0, 1000, 800)
        self.assertEqual(tip_position(area, 200, 50, 100, 100, 80), (100, 100))
        # Past the right edge: it slides in from the edge.
        self.assertEqual(tip_position(area, 300, 50, 900, 100, 80), (700, 100))
        # Past the bottom: it flips above the widget or pointer.
        self.assertEqual(tip_position(area, 200, 50, 100, 780, 760), (100, 710))
        # Both at once, in the corner.
        self.assertEqual(tip_position(area, 300, 50, 950, 790, 770), (700, 720))
        # Bigger than the area, or flipped past the top: kept at the top left.
        self.assertEqual(tip_position(area, 300, 900, 10, 10, 0), (10, 0))
        # A monitor that doesn't start at 0 (a second screen on the left).
        self.assertEqual(tip_position((-1920, 0, 1920, 1040), 300, 50, -100, 10, 0),
                         (-300, 10))

    def test_fields_tooltip_text(self):
        try:
            from hexmap.ui.details import FIELDS_HELP
        except ImportError:
            self.skipTest("tkinter is not available")
        self.assertEqual(FIELDS_HELP, (
            "A field is a labeled box that a tag adds to every hex carrying it, so you can "
            "fill in, search and compare the same fact across hexes.\n"
            "\n"
            "Examples:\n"
            "* An \"Explored\" yes/no field on every biome hex lets a rule mark unexplored "
            "hexes so the party's progress shows on the map.\n"
            "* A \"Controlled by\" pick-from-a-list field holding your factions lets Find "
            "show every hex the Cult of Kurtulmak holds."))



class Step906TipsTest(unittest.TestCase):
    """9.06: tooltip texts name keys in the layout in use."""

    def test_resolve_keys(self):
        try:
            from hexmap.ui.tips import resolve
        except ImportError:
            self.skipTest("tkinter is not available")

        class App:
            def __init__(self, layout):
                self.shortcuts = shortcuts.Shortcuts(layout=layout)

            def shortcut_text(self, cid):
                return self.shortcuts.label(cid)
        self.assertEqual(resolve("Labels{key:view.labels}", App("orthodox")), "Labels (C)")
        self.assertEqual(resolve("Labels{key:view.labels}", App("southpaw")), "Labels (,)")
        self.assertEqual(resolve("Zoom{key:view.zoom_in}", App("orthodox")), "Zoom")



class Step909OverworldTest(unittest.TestCase):
    """9.09: the overworld palettes' swatches; their starter tags; old hexes."""

    NAMES = ["deep water", "shallow water", "coral reef", "beach", "mudflats", "meadow",
             "savanna", "farmland", "forest", "jungle", "taiga", "swamp", "tundra", "glacier",
             "desert", "badlands", "blighted land", "hills", "mountain", "high peaks", "chasm"]
    TERRAIN = ["#2d4f86", "#3fa7c9", "#4cc2a8", "#e6d39a", "#7a6a55", "#6fa64a", "#c9b85a",
               "#d6cf6e", "#3e8a45", "#2f6b3a", "#2f5d52", "#6b7a45", "#c7d5db", "#a3d3e6",
               "#e0c27a", "#b8643f", "#7a5a6e", "#b5a26a", "#8c7b6b", "#5d5664", "#2b2424"]
    MUTED = ["#5b6f7a", "#8fa6a8", "#96baa3", "#e6d6ae", "#897962", "#a6ad80", "#cbb480",
             "#d9c690", "#7d8a5e", "#66754f", "#636d5c", "#7f7d5a", "#c9c6b4", "#c2cdc5",
             "#d9c08f", "#a37658", "#836f68", "#b59f74", "#8f7f6c", "#746a62", "#4c4135"]

    def palettes(self):
        from hexmap.palettes import BUILTIN_PALETTES
        by_id = {p.id: p for p in BUILTIN_PALETTES}
        return by_id["pal_terrain"], by_id["pal_parchment"]

    def test_the_swatches(self):
        terrain, muted = self.palettes()
        self.assertEqual([sw.name for sw in terrain.swatches], self.NAMES)
        self.assertEqual([sw.fill for sw in terrain.swatches], self.TERRAIN)
        self.assertEqual([sw.fill for sw in muted.swatches], self.MUTED)
        # Muted Terrain mirrors it: names, order, tags; only the colors differ.
        self.assertEqual([sw.name for sw in muted.swatches], self.NAMES)
        self.assertEqual([sw.tags for sw in muted.swatches], [sw.tags for sw in terrain.swatches])
        tags = {sw.name: sw.tags for sw in terrain.swatches}
        self.assertEqual(tags["blighted land"], ["t_blighted_land", "t_hazardous"])
        self.assertEqual(tags["coral reef"], ["t_coral_reef"])
        self.assertEqual(tags["deep water"], ["t_deep_ocean"])
        for gone in ("lava", "snow", "grassland"):
            self.assertNotIn(gone, tags)

    def test_starter_tags(self):
        from hexmap.model import starter_library
        lib = {t.id: t for t in starter_library()}
        for name in self.NAMES[2:]:
            tid = "t_" + name.replace(" ", "_")
            if tid in ("t_deep_water", "t_shallow_water"):
                continue
            self.assertIn(tid, lib, name)
        for tid in ("t_coral_reef", "t_savanna", "t_chasm", "t_high_peaks", "t_blighted_land"):
            self.assertEqual(lib[tid].parent, "t_biome")
        for tid in ("t_lava", "t_snow", "t_grassland"):   # they stay in the library
            self.assertIn(tid, lib)

    def test_kept_swatches_keep_their_ids(self):
        terrain, muted = self.palettes()
        ids = {sw.name: sw.id for sw in terrain.swatches}
        self.assertEqual((ids["deep water"], ids["beach"], ids["meadow"], ids["tundra"]),
                         ("sw_terrain_0", "sw_terrain_2", "sw_terrain_4", "sw_terrain_12"))
        self.assertEqual(ids["coral reef"], "sw_terrain_coral_reef")
        self.assertEqual(len(set(ids.values())), 21)
        self.assertEqual({sw.name: sw.id for sw in muted.swatches}["beach"], "sw_parchment_2")

    def test_hexes_painted_with_a_removed_swatch(self):
        # A Stage 8 map: a hex painted grassland, one lava, linked to their swatches.
        d = make_doc()
        def cell(q, color, link):
            return {"q": q, "r": 1, "paint": {"type": "color", "color": color},
                    "swatch": {"palette": link[0], "swatch": link[1]}}
        old = {"format": "hexmap", "version": 2, "app": "Hex Map (stage 6)",
               "grid": {"shape": "Rectangle", "orientation": "pointy", "columns": 6,
                        "rows": 4},
               "tags": [], "palettes": [], "active_palette": "pal_terrain",
               "cells": [cell(1, "#9cc35b", ["pal_terrain", "sw_terrain_3"]),
                         cell(2, "#a5614a", ["pal_parchment", "sw_parchment_13"]),
                         cell(3, "#3e8a45", ["pal_terrain", "sw_terrain_5"])]}
        d.load(self._data(old))
        self.assertEqual(d.cells[(1, 1)].paint, "#9cc35b", "the color stays")
        self.assertEqual(d.color_tags((1, 1)), ("t_grassland",), "and the swatch's tags")
        self.assertEqual(set(d.color_tags((2, 1))), {"t_lava", "t_hazardous"})
        self.assertEqual(d.color_tags((3, 1)), ("t_forest",), "forest is still forest")
        self.assertEqual(d.swatch_label(("pal_terrain", "sw_terrain_3")).split(" (")[0],
                         "grassland")

    def _data(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "old.hexmap")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(raw, f)
            data, _notice = storage.read_map(path)
        return data

    def test_the_library_update(self):
        from hexmap.library_update import STAGE9_TAGS, pending, run_updates
        from hexmap.model import starter_library
        old = [t for t in starter_library()
               if t.id not in {"t_" + n.replace(" ", "_") for n in self.NAMES}]
        # The user's own "savanna" is there already, under biome.
        mine = next(t for t in starter_library() if t.id == "t_savanna")
        mine.id, mine.position = "t_my_savanna", 40
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tag_library.json")
            with open(path, "w") as f:
                f.write("{}")
            done = ["stage7-starter-tags", "stage7-elevations", "stage11-water",
                    "stage11-patterns", "stage13-landmarks"]
            self.assertEqual(pending(done), [STAGE9_TAGS])
            tags, ran = run_updates(old + [mine], done, path)
            self.assertEqual(ran, [STAGE9_TAGS])
            self.assertTrue(os.path.exists(os.path.join(tmp, "tag_library.before-stage9.json")))
            ids = [t.id for t in tags]
            for tid in ("t_coral_reef", "t_mudflats", "t_blighted_land", "t_chasm"):
                self.assertEqual(ids.count(tid), 1)
            self.assertNotIn("t_savanna", ids, "the user's own savanna is left as it is")
            names = [t.name for t in tags if t.parent == "t_biome"]
            self.assertEqual(names.count("savanna"), 1)
            # Once only.
            self.assertEqual(run_updates(tags, done + ran, path), (tags, []))
            # A library without "biome" gets none of them.
            bare = [t for t in old if t.id != "t_biome" and t.parent != "t_biome"]
            tags, ran = run_updates(bare, done, path)
            self.assertFalse({"t_coral_reef", "t_chasm"} & {t.id for t in tags})


class Step910TerrainValuesTest(unittest.TestCase):
    """9.10: Elevation and Obstructed View? on the swatches' tags, on hexes, in rules,
    search and the library update."""

    # The brief's table: swatch -> (Elevation, Obstructed View?).
    TABLE = {**{n: (0, False) for n in ("deep water", "shallow water", "coral reef", "beach",
                                        "mudflats", "meadow", "savanna", "farmland", "desert",
                                        "tundra", "blighted land")},
             **{n: (0, True) for n in ("forest", "jungle", "taiga", "swamp")},
             **{n: (1, False) for n in ("hills", "badlands", "glacier")},
             "mountain": (2, False), "high peaks": (3, False), "chasm": (-1, False)}

    def setUp(self):
        from hexmap.model import GridSpec
        from hexmap.palettes import BUILTIN_PALETTES
        self.d = make_doc()
        self.d.new_map(GridSpec("Rectangle", True, 8, 6))
        self.terrain = {p.id: p for p in BUILTIN_PALETTES}["pal_terrain"]

    def paint(self, h, name, pal=None):
        pal = pal or self.terrain
        sw = next(s for s in pal.swatches if s.name == name)
        self.d.set_paint(h, sw.fill, link=(pal.id, sw.id))

    def test_every_swatch_has_its_values(self):
        from hexmap.palettes import BUILTIN_PALETTES
        d = self.d
        muted = {p.id: p for p in BUILTIN_PALETTES}["pal_parchment"]
        self.assertEqual(set(self.TABLE), {s.name for s in self.terrain.swatches})
        for pal in (self.terrain, muted):
            for i, sw in enumerate(pal.swatches):
                h = (i % 8, i // 8)
                self.paint(h, sw.name, pal)
                self.assertEqual((d.elevation(h), d.obstructed(h)), self.TABLE[sw.name], sw.name)
                tid = sw.tags[0]
                self.assertEqual((d.tag_elevation(tid), d.tag_obstructed(tid)),
                                 self.TABLE[sw.name], sw.name)
                self.assertTrue(d.tags[tid].advanced, sw.name)

    def test_the_tag_property(self):
        from hexmap.model import Tag
        d = self.d
        self.assertIsNone(d.tag_obstructed("t_village"))
        self.assertNotIn("obstructed", d.tags["t_village"].to_dict())
        self.assertIs(d.tags["t_forest"].to_dict()["obstructed"], True)
        # Saved and read back; anything but True or False reads as none.
        tid = d.create_tag("thicket", "t_forest", obstructed=False, advanced=True)
        self.assertIs(Tag.from_dict(d.tags[tid].to_dict()).obstructed, False)
        self.assertIsNone(Tag.from_dict({"id": "t_x", "name": "x", "obstructed": "yes"}).obstructed)
        self.assertIs(d.tag_obstructed(tid), False, "its own beats its parent's")
        d.update_tag(tid, obstructed=None)
        self.assertIs(d.tag_obstructed(tid), True, "blank: the parent's")
        d.update_tag("t_forest", advanced=False)
        self.assertIsNone(d.tag_obstructed("t_forest"), "only while the switch is on")
        self.assertEqual(d.tag_terrain("t_hills"), {"f_elevation", "f_obstructed"})
        self.assertEqual(d.tag_terrain("t_village"), frozenset())

    def test_a_hex_combines_its_tags(self):
        d = self.d
        self.paint((1, 1), "meadow")
        self.assertEqual((d.elevation((1, 1)), d.obstructed((1, 1))), (0, False))
        d.assign_tag([(1, 1)], "t_forest")   # any Yes makes it Yes
        d.assign_tag([(1, 1)], "t_hills")    # the highest elevation
        self.assertEqual((d.elevation((1, 1)), d.obstructed((1, 1))), (1, True))
        self.assertEqual(d.tags_obstructed((1, 1)), (True, "t_forest"))
        self.assertEqual(d.tags_elevation((1, 1)), (1, "t_hills"))
        self.assertEqual(d.standard_fields((2, 2)), [], "a plain hex has none")
        self.assertIsNone(d.obstructed((2, 2)))
        d.assign_tag([(2, 2)], "t_village")
        self.assertEqual(d.standard_fields((2, 2)), [])

    def test_a_hex_overrides_its_tags(self):
        d = self.d
        self.paint((1, 1), "forest")
        d.seal_history()
        d.set_standard([(1, 1)], "f_obstructed", False)   # a clearing in the forest
        self.assertIs(d.obstructed((1, 1)), False)
        d.seal_history()
        d.set_standard([(1, 1)], "f_elevation", 1)   # a lone rise
        self.assertEqual(d.elevation((1, 1)), 1)
        self.assertEqual([(f.name, v, own) for f, v, own in d.standard_fields((1, 1))],
                         [("Elevation", 1, True), ("Obstructed View?", False, True)])
        d.undo()
        self.assertEqual(d.elevation((1, 1)), 0, "one undo step each")
        d.redo()
        # None takes it away: the hex follows its tags again.
        d.set_standard([(1, 1)], "f_elevation", None)
        self.assertEqual(d.standard_fields((1, 1))[0][1:], (0, False))
        # drop_same (the checkbox): the tags' own value isn't kept as the hex's.
        d.set_standard([(1, 1)], "f_obstructed", True, drop_same=True)
        self.assertNotIn("f_obstructed", d.cells[(1, 1)].fields)
        # Only whole numbers and Yes / No count.
        d.set_standard([(1, 1)], "f_elevation", 2.5)
        self.assertEqual(d.elevation((1, 1)), 0)
        d.cells[(1, 1)].fields["f_obstructed"] = "yes"   # as a newer build might write
        self.assertIs(d.obstructed((1, 1)), True)

    def test_overrides_are_saved(self):
        from hexmap.model import Document
        d = self.d
        self.paint((1, 1), "forest")
        d.set_standard([(1, 1)], "f_elevation", 2)
        d.set_standard([(1, 1)], "f_obstructed", False)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            data, _notice = storage.read_map(path)
        again = Document()
        again.load(data)
        self.assertEqual((again.elevation((1, 1)), again.obstructed((1, 1))), (2, False))
        self.assertEqual(again.cells[(1, 1)].fields, {"f_elevation": 2, "f_obstructed": False})

    def test_smaller_scales_take_the_tags_not_the_override(self):
        d = self.d
        self.paint((2, 2), "forest")
        d.set_standard([(2, 2)], "f_elevation", 1)
        d.add_scale("Street", 5)
        d.dive((2, 2))
        h = next(iter(d.focus_hexes()))
        self.assertEqual((d.elevation(h), d.obstructed(h)), (0, True))
        d.set_standard([h], "f_obstructed", False)
        self.assertIs(d.obstructed(h), False, "a small hex can override too")

    def test_rules_and_search(self):
        from hexmap.rule_text import parse_rule, rule_to_text
        from hexmap.rules import Condition, Group, Rule, rule_cycles
        d = self.d
        self.paint((1, 1), "forest")
        self.paint((2, 1), "meadow")
        self.paint((3, 1), "jungle")
        d.set_standard([(3, 1)], "f_obstructed", False)
        d.set_standard([(2, 1)], "f_elevation", 1)
        d.set_rules([Rule(name="Hidden", when=Group("and", [
            Condition("field", field="f_obstructed", op="eq", value=True)]), add="t_hazardous")])
        self.assertEqual(sorted(d.auto), [(1, 1)])
        d.set_rules([Rule(name="High", when=Group("and", [
            Condition("elevation", op="ge", value=1)]), add="t_hazardous")])
        self.assertEqual(sorted(d.auto), [(2, 1)], "the hex's own elevation counts")
        # In rule text, by name; and in the loop check, a tag with the value feeds it.
        text = 'RULE R\nWHEN field "Obstructed View?" equals yes\nTHEN add tag hazardous\n'
        rule, errors = parse_rule(text, d)
        self.assertEqual(errors, [])
        self.assertEqual(rule.when.items[0].field, "f_obstructed")
        self.assertIn('field "Obstructed View?" equals yes', rule_to_text(rule, d))
        feed = Rule(name="Feed", when=Group("and", [Condition("tag", "t_hazardous")]),
                    add="t_forest")
        loops = rule_cycles([rule, feed], d.lineage, d.tag_terrain)
        self.assertEqual(len(loops), 1)
        # Find: by name and value.
        self.assertEqual(d.search("obstructed view? yes"), [(1, 1)])
        self.assertEqual(d.search("elevation: 1"), [(2, 1)])
        self.assertEqual(d.search("elevation 0"), [(1, 1), (3, 1)])

    def test_the_library_update_gives_the_values(self):
        from hexmap.library_update import STAGE9_TAGS, run_updates
        from hexmap.model import starter_library
        # A Stage 8 library: the starter tags without 9.10's values (hills, mountain and
        # beach kept Stage 7's elevations); the user renamed swamp, set jungle's own
        # Obstructed View? and switched desert off with a color.
        tags = [t for t in starter_library() if t.id not in
                {"t_" + n.replace(" ", "_") for n in self.TABLE}
                or t.id in ("t_forest", "t_jungle", "t_swamp", "t_desert", "t_hills",
                            "t_mountain", "t_beach", "t_meadow", "t_tundra")]
        stage7 = {"t_hills": 1, "t_mountain": 2, "t_beach": 0, "t_ocean": 0, "t_coast": 0}
        for t in tags:
            t.obstructed = None
            t.elevation = stage7.get(t.id)
            t.advanced = t.id in stage7
            t.icon = None   # nor 11.15's patterns
        by_id = {t.id: t for t in tags}
        by_id["t_swamp"].name = "bog"
        by_id["t_jungle"].obstructed, by_id["t_jungle"].advanced = False, True
        by_id["t_desert"].color, by_id["t_desert"].advanced = "#e0c27a", False
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tag_library.json")
            tags, ran = run_updates(tags, ["stage7-starter-tags", "stage7-elevations",
                                           "stage11-water", "stage11-patterns",
                                           "stage13-landmarks"], path)
        self.assertEqual(ran, [STAGE9_TAGS])
        got = {t.id: t for t in tags}
        for tid, want in (("t_forest", (0, True, True)), ("t_meadow", (0, False, True)),
                          ("t_hills", (1, False, True)), ("t_mountain", (2, False, True)),
                          ("t_jungle", (0, False, True)), ("t_coral_reef", (0, False, True)),
                          ("t_chasm", (-1, False, True)), ("t_swamp", (None, None, False)),
                          ("t_desert", (0, False, False))):
            t = got[tid]
            self.assertEqual((t.elevation, t.obstructed, t.advanced), want, tid)


class Step911UndergroundTest(unittest.TestCase):
    """9.11: the Underground and Muted Underground palettes and their starter tags."""

    # The brief's table: name, Underground, Muted Underground, Elevation, Obstructed View?
    TABLE = [("cavern", "#4a4038", "#645847", 0, False),
             ("upper ledge", "#7a6a58", "#897964", 1, False),
             ("rubble", "#8f8270", "#9c8d76", 1, False),
             ("old mine", "#8a6d4e", "#927c61", 0, False),
             ("stalagmite forest", "#7a6450", "#87755e", 0, True),
             ("fungal grove", "#8a5fa0", "#8b767f", 0, True),
             ("crystal grotto", "#9b8fd6", "#a59ba7", 0, False),
             ("ice cave", "#9cc0cc", "#b8beb3", 0, False),
             ("salt cavern", "#d8d2c4", "#dacdb6", 0, False),
             ("flooded passage", "#3f6f7a", "#717c73", 0, False),
             ("mineral pools", "#3d8a78", "#7a8f7b", 0, False),
             ("foul air", "#8f9a5a", "#a59d75", 0, True),
             ("webbed tunnels", "#8c8a94", "#9d9489", 0, True),
             ("chasm", "#2b2424", "#4c4135", -1, False),
             ("solid rock", "#57524c", "#706656", 3, True)]

    # Upper ledge left both palettes in 11.02; its tag stays.
    IN_PALETTES = [row for row in TABLE if row[0] != "upper ledge"]

    def palettes(self):
        from hexmap.palettes import BUILTIN_PALETTES
        by_id = {p.id: p for p in BUILTIN_PALETTES}
        return by_id["pal_underground"], by_id["pal_muted_underground"], by_id["pal_terrain"]

    def test_the_palettes(self):
        from hexmap.palettes import BUILTIN_PALETTES
        under, muted, terrain = self.palettes()
        self.assertEqual([p.name for p in BUILTIN_PALETTES][2:4],
                         ["Underground", "Muted Underground"])
        self.assertTrue(under.builtin and muted.builtin, "read-only, like the other built-ins")
        self.assertEqual([(s.name, s.fill) for s in under.swatches],
                         [(n, c) for n, c, _m, _e, _o in self.IN_PALETTES])
        self.assertEqual([(s.name, s.fill) for s in muted.swatches],
                         [(n, m) for n, _c, m, _e, _o in self.IN_PALETTES])
        self.assertEqual([s.tags for s in muted.swatches], [s.tags for s in under.swatches])
        tags = {s.name: s.tags for s in under.swatches}
        for name in ("mineral pools", "foul air", "webbed tunnels"):
            self.assertIn("t_hazardous", tags[name])
        self.assertEqual(sum("t_hazardous" in t for t in tags.values()), 3)
        # Chasm: the same swatch as the overworld's, with its one tag.
        chasm = next(s for s in terrain.swatches if s.name == "chasm")
        self.assertEqual((tags["chasm"], under.swatches[12].fill), (chasm.tags, chasm.fill))
        self.assertEqual(len({s.id for s in under.swatches}), 14)

    def test_starter_tags_and_values(self):
        d = make_doc()
        under = self.palettes()[0]
        self.assertEqual([d.tags[t].name for t in d.children("t_underground")],
                         [n for n, *_ in self.TABLE if n != "chasm"])
        self.assertEqual(d.tags["t_chasm"].parent, "t_biome", "one chasm tag, under biome")
        for sw, (name, _c, _m, elev, blocked) in zip(under.swatches, self.IN_PALETTES):
            tid = sw.tags[0]
            self.assertEqual((d.tag_elevation(tid), d.tag_obstructed(tid)), (elev, blocked), name)
        from hexmap.model import GridSpec
        d.new_map(GridSpec("Rectangle", True, 6, 4))
        rock = under.swatches[-1]
        d.set_paint((1, 1), rock.fill, link=(under.id, rock.id))
        self.assertEqual((d.elevation((1, 1)), d.obstructed((1, 1))), (3, True))
        self.assertIn("t_underground", d.effective_tags(d.cells[(1, 1)], (1, 1)))

    def test_the_library_update_adds_them(self):
        from hexmap.library_update import run_updates
        from hexmap.model import UNDERGROUND_TAGS, starter_library
        new = {"t_underground"} | {"t_" + n.replace(" ", "_") for n in UNDERGROUND_TAGS}
        old = [t for t in starter_library() if t.id not in new]
        last = max(t.position for t in old if t.parent is None)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tag_library.json")
            tags, _ran = run_updates(old, ["stage7-starter-tags", "stage7-elevations"], path)
        got = {t.id: t for t in tags}
        self.assertTrue(new <= set(got))
        self.assertEqual((got["t_solid_rock"].elevation, got["t_solid_rock"].obstructed,
                          got["t_solid_rock"].parent), (3, True, "t_underground"))
        self.assertEqual(got["t_underground"].position, last + 1,
                         "after the top-level tags there")
        # A user's own "Underground" tag: none are added (the children need their parent).
        mine = [t for t in starter_library() if t.id not in new]
        own = next(t for t in starter_library() if t.id == "t_underground")
        own.id, own.name = "t_my_caves", "Underground"
        with tempfile.TemporaryDirectory() as tmp:
            tags, _ran = run_updates(mine + [own], [], os.path.join(tmp, "lib.json"))
        self.assertFalse(new & {t.id for t in tags})


class Step912PathsTest(unittest.TestCase):
    """9.12: paths in the document: corners, drawing, tags, files, Levels, Move."""

    def setUp(self):
        from hexmap.model import Document, GridSpec, starter_library
        from hexmap.paths import PathStyle
        from hexmap.route_palettes import RoutePalette
        # A style of your own that gives "hazardous" (9.14 makes them in a window), in a
        # route palette of yours (10.06).
        lava = PathStyle("ps_lava", "Lava flow", "#e0502a", tags=["t_hazardous"])
        self.d = Document(starter_library(), route_palettes=[RoutePalette("rp_mine", "Mine",
                                                                          [lava])])
        self.d.new_map(GridSpec("Rectangle", True, 10, 8))

    def test_corners(self):
        from hexmap.paths import (corner_hexes, corner_neighbors, corner_of, edge_hexes,
                                  hex_corners, touched, BETWEEN, THROUGH)
        corners = hex_corners((4, 4))
        self.assertEqual(len(set(corners)), 6)
        for c in corners:
            self.assertIn((4, 4), corner_hexes(c))
            self.assertEqual(corner_of(corner_hexes(c)), c, "one name per corner")
            self.assertEqual(len(set(corner_neighbors(c))), 3)
            for n in corner_neighbors(c):
                self.assertIsNotNone(edge_hexes(c, n))
        # Going round a hex, every edge has the hex on one side.
        for a, b in zip(corners, corners[1:] + corners[:1]):
            self.assertIn((4, 4), edge_hexes(a, b))
        self.assertIsNone(corner_of([(0, 0), (5, 5), (1, 1)]))
        self.assertIsNone(edge_hexes(corners[0], corners[3]))
        self.assertEqual(touched(BETWEEN, corners[:2]), list(edge_hexes(*corners[:2])))
        self.assertEqual(touched(THROUGH, [(1, 1), (2, 1), (1, 1)]), [(1, 1), (2, 1)])

    def test_drawing_is_one_step_each(self):
        from hexmap.paths import BETWEEN, THROUGH, hex_corners, segments
        d = self.d
        ring = hex_corners((4, 4))
        pid = d.draw_path(BETWEEN, ring[:3], "ps_river")
        self.assertEqual(d.next_undo().label, "Draw route")
        self.assertEqual(d.paths[pid].layer, d.sheet.layer)
        self.assertIsNone(d.draw_path(BETWEEN, ring[:1], "ps_river"), "one point: nothing")
        self.assertIsNone(d.draw_path(BETWEEN, [ring[0], ring[3]], "ps_river"),
                          "points must follow on")
        # Extending from its last point, then from its first.
        self.assertEqual(d.draw_path(BETWEEN, ring[2:4], "ps_river", start=(pid, -1)), pid)
        self.assertEqual(d.next_undo().label, "Extend route")
        self.assertEqual(d.paths[pid].points, ring[:4])
        d.draw_path(BETWEEN, [ring[0], ring[5]], "ps_river", start=(pid, 0))
        self.assertEqual(d.paths[pid].points, [ring[5]] + ring[:4])
        # Drawing onto another path's end joins them into one.
        far = hex_corners((7, 4))
        other = d.draw_path(BETWEEN, far[:2], "ps_road")
        d.delete_path(pid)
        pid = d.draw_path(BETWEEN, far[3:5], "ps_river")
        d.draw_path(BETWEEN, far[1:4], "ps_river", start=(other, -1), end=(pid, 0))
        self.assertEqual(d.next_undo().label, "Join routes")
        self.assertEqual(d.paths[other].points, far[:5])
        self.assertNotIn(pid, d.paths)
        pid = other
        # Cutting a step in the middle splits it; renaming, restyling, deleting.
        steps = segments(BETWEEN, d.paths[pid].points)
        d.cut_paths([steps[2]])
        self.assertEqual(d.next_undo().label, "Erase route sections")   # Erase's (10.09)
        self.assertEqual([p.points for p in d.sheet_paths()], [far[:3], far[3:5]])
        d.rename_path(pid, "  Silverrun ")
        self.assertEqual((d.next_undo().label, d.paths[pid].name), ("Rename route", "Silverrun"))
        self.assertEqual(d.path_label(d.paths[pid]), "Silverrun (Road)")
        d.restyle_path(pid, "ps_lava")
        self.assertIn("t_hazardous", d.in_map, "a style's tags join the map")
        self.assertEqual(d.next_undo().label, "Change route style")
        d.delete_path(pid)
        self.assertEqual(d.next_undo().label, "Delete route")
        while d.next_undo() is not None:
            d.undo()
        self.assertEqual(d.paths, {})
        tid = d.draw_path(THROUGH, [(1, 1), (2, 1), (3, 1)], "ps_road")
        self.assertEqual(d.paths[tid].touched(), [(1, 1), (2, 1), (3, 1)])

    def test_paths_give_tags_live(self):
        from hexmap.paths import BETWEEN, THROUGH, hex_corners
        from hexmap.rules import Condition, Group, Rule
        d = self.d
        lava = d.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_lava")
        self.assertIn("t_hazardous", d.all_tags((2, 2)))
        self.assertEqual(d.tag_state((3, 2), "t_hazardous"), "path")
        self.assertEqual(d.path_tag_sources((2, 2), "t_hazardous"), [d.paths[lava]])
        self.assertNotIn("t_hazardous", d.all_tags((4, 2)))
        d.draw_path(THROUGH, [(3, 2), (4, 2)], "ps_lava", start=(lava, -1))
        self.assertIn("t_hazardous", d.all_tags((4, 2)), "the path changed: the hexes follow")
        # Between: the hexes on both sides of its edges.
        ring = hex_corners((6, 5))
        d.draw_path(BETWEEN, ring[:2], "ps_lava")
        from hexmap.paths import edge_hexes
        for h in edge_hexes(ring[0], ring[1]):
            self.assertIn("t_hazardous", d.all_tags(h))
        # Like any tag: search, the Find filter, rules, and Block on this hex.
        self.assertIn((2, 2), d.search(tag_ids=["t_hazardous"]))
        self.assertIn((2, 2), d.search("hazardous"))
        d.set_rules([Rule(name="Danger", when=Group("and", [Condition("tag", "t_hazardous")]),
                          add="t_dungeon")])
        self.assertIn("t_dungeon", d.all_tags((3, 2)))
        d.set_rule_override([(2, 2)], "t_hazardous", "block")
        self.assertNotIn("t_hazardous", d.all_tags((2, 2)))
        self.assertEqual(d.tag_state((2, 2), "t_hazardous"), "blocked")
        self.assertNotIn("t_dungeon", d.all_tags((2, 2)), "rules see the block")
        self.assertGreaterEqual(d.tag_usage("t_hazardous"), 3)
        # The built-ins give none.
        d.draw_path(THROUGH, [(7, 1), (8, 1)], "ps_river")
        self.assertEqual(d.path_tags((7, 1)), ())

    def test_saved_and_kept_by_older_versions(self):
        from hexmap.model import Document
        from hexmap.paths import BETWEEN, THROUGH, Path, hex_corners
        d = self.d
        a = d.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_lava", name="Ashrun")
        b = d.draw_path(BETWEEN, hex_corners((5, 5))[:3], "ps_road")
        d.paths[b].extra["glow"] = 3   # a newer version's key rides along
        raw = storage.map_to_dict(d)
        self.assertEqual([p["id"] for p in raw["paths"]], [a, b])
        self.assertEqual([s["id"] for s in raw["path_styles"]], ["ps_lava"],
                         "only the styles used that aren't built in")
        self.assertIn("paths", storage.KNOWN_MAP_KEYS)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            data, _notice = storage.read_map(path)
        again = Document()   # another computer: no "Lava flow" of its own
        again.load(data)
        self.assertEqual(again.paths, d.paths)
        self.assertEqual(again.path_style("ps_lava").scope, "map")
        self.assertIn("t_hazardous", again.all_tags((2, 2)))
        self.assertEqual(again.paths[b].to_dict()["glow"], 3)
        # Damaged points: the first good run stays; nothing usable, no path.
        p = Path.from_dict({"kind": "through", "points": [[0, 0], [1, 0], [5, 5], "x"]})
        self.assertEqual(p.points, [(0, 0), (1, 0)])
        self.assertIsNone(Path.from_dict({"kind": "between", "points": [[0, 0, 7]]}))

    def test_levels_and_scales(self):
        from hexmap.paths import THROUGH
        from hexmap.sheets import SURFACE
        d = self.d
        d.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_lava")
        cave = d.add_level("Caves", 1)
        d.show_level(cave)
        self.assertEqual(d.sheet_paths(), [])
        self.assertNotIn("t_hazardous", d.all_tags((2, 2)), "paths are per Level")
        d.draw_path(THROUGH, [(5, 5), (6, 5)], "ps_lava")
        self.assertIn("t_hazardous", d.all_tags((5, 5)))
        d.show_level(SURFACE)
        self.assertNotIn("t_hazardous", d.all_tags((5, 5)))
        d.delete_level(cave)
        self.assertEqual(len(d.paths), 1, "a deleted Level's paths go with it")
        d.undo()
        self.assertEqual(len(d.paths), 2)
        # Smaller Scales: small hexes don't take their big hex's path tags.
        d.show_level(SURFACE)
        d.add_scale("Street", 5)
        d.dive((2, 2))
        h = next(iter(d.focus_hexes()))
        self.assertNotIn("t_hazardous", d.all_tags(h))

    def test_move_takes_paths_wholly_inside(self):
        from hexmap.model import DUPLICATE, SWAP
        from hexmap.paths import THROUGH
        d = self.d
        inside = d.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_lava")
        partly = d.draw_path(THROUGH, [(3, 2), (4, 2)], "ps_road")
        d.move_hexes([(2, 2), (3, 2)], (0, 3))
        self.assertEqual(d.paths[inside].points, [(2, 5), (3, 5)])
        self.assertEqual(d.paths[partly].points, [(3, 2), (4, 2)], "partly inside: stays")
        self.assertIn("t_hazardous", d.all_tags((2, 5)))
        self.assertNotIn("t_hazardous", d.all_tags((2, 2)))
        d.undo()
        self.assertEqual(d.paths[inside].points, [(2, 2), (3, 2)])
        d.move_hexes([(2, 2), (3, 2)], (0, 3), DUPLICATE)
        self.assertEqual(len([p for p in d.paths.values() if p.style == "ps_lava"]), 2)
        d.undo()
        d.move_hexes([(2, 5), (3, 5)], (0, -3), SWAP)   # the path's hexes are the far side
        self.assertEqual(d.paths[inside].points, [(2, 5), (3, 5)])

    def test_turning_the_grid_turns_paths(self):
        from hexmap.model import GridSpec
        from hexmap.paths import BETWEEN, THROUGH, hex_corners, runs
        d = self.d
        t = d.draw_path(THROUGH, [(2, 2), (3, 2), (4, 2)], "ps_road")
        b = d.draw_path(BETWEEN, hex_corners((5, 4))[:4], "ps_river")
        before = {h for p in d.paths.values() for h in p.touched()}
        cells = {h: d.cells.get(h) for h in before}
        spec = d.grid.copy() if hasattr(d.grid, "copy") else GridSpec("Rectangle", False, 10, 8)
        spec.pointy = False
        d.set_grid(spec)
        for p in d.paths.values():
            self.assertEqual(len(runs(p.kind, p.points)), 1)
            self.assertTrue(all(h in d.grid_set for h in p.touched()))
        self.assertTrue(t in d.paths or b in d.paths)
        self.assertEqual(len(cells), len(before))


class Step913PathDrawingTest(unittest.TestCase):
    """9.13: how paths are drawn (shared by the map, the strips and exports)."""

    def test_shapes(self):
        from hexmap.path_draw import chaikin, dashes, shaped, wavy, widths, dash
        from hexmap.route_palettes import BUILTIN_ROUTE_PALETTES   # 10.06
        pts = [(0, 0), (10, 0), (10, 10)]
        smooth = chaikin(pts)
        self.assertEqual((smooth[0], smooth[-1]), (pts[0], pts[-1]), "the ends stay")
        self.assertGreater(len(smooth), len(pts))
        self.assertEqual(chaikin(pts[:2]), pts[:2])
        wave = wavy([(0, 0), (100, 0)], 3, 20)
        self.assertGreater(max(abs(y) for _x, y in wave), 2.5)
        self.assertEqual(wave[-1], (100, 0))
        runs = dashes([(0, 0), (100, 0)], 10, 5)
        self.assertEqual(len(runs), 7)
        self.assertTrue(all(abs(r[-1][0] - r[0][0]) <= 10.0001 for r in runs))
        river, stream, road, trail = BUILTIN_ROUTE_PALETTES[0].styles[:4]
        self.assertEqual(widths(river, 50), (8.0, 0.0))
        self.assertGreater(widths(road, 50)[1], widths(road, 50)[0], "a border around it")
        self.assertIsNone(dash(road, 6))
        self.assertIsNotNone(dash(trail, 3))
        self.assertEqual(shaped(pts, road, 30), pts, "straight: through the points")

    @unittest.skipUnless(__import__("hexmap.deps", fromlist=["x"]).pillow_available(),
                         "needs Pillow")
    def test_exports_draw_paths(self):
        from PIL import Image
        from hexmap.export import export_png
        from hexmap.model import GridSpec
        from hexmap.paths import THROUGH
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 6, 4))

        def blue_pixels(path):
            raw = Image.open(path).convert("RGB").tobytes()
            return sum(1 for r, g, b in zip(raw[0::3], raw[1::3], raw[2::3])
                       if abs(r - 0x3f) < 30 and abs(g - 0x86) < 30 and abs(b - 0xc9) < 30)
        with tempfile.TemporaryDirectory() as tmp:
            before = os.path.join(tmp, "a.png")
            export_png(before, d, 30, False, "Axial")
            d.draw_path(THROUGH, [(1, 1), (2, 1), (3, 1)], "ps_river")
            after = os.path.join(tmp, "b.png")
            export_png(after, d, 30, False, "Axial")
            self.assertEqual(blue_pixels(before), 0)
            self.assertGreater(blue_pixels(after), 100)


class Step914PathStylesTest(unittest.TestCase):
    """9.14: making, editing and deleting path styles; yours kept for every map."""

    def setUp(self):
        from hexmap.model import GridSpec
        self.d = make_doc()
        self.d.new_map(GridSpec("Rectangle", True, 8, 6))

    def test_make_edit_and_the_hexes_follow(self):
        from hexmap.model import TagError
        from hexmap.paths import THROUGH
        from hexmap.rules import Condition, Group, Rule
        d = self.d
        sid = d.create_path_style("Lava flow", color="#e0502a", tags=["t_hazardous", "t_nope"])
        self.assertEqual(d.next_undo().label, "New route style")
        self.assertEqual(d.all_path_styles()[-1].id, sid, "at the end of the strip")
        self.assertEqual(d.path_style(sid).tags, ["t_hazardous"], "existing tags only")
        pid = d.draw_path(THROUGH, [(2, 2), (3, 2)], sid)
        d.set_rules([Rule(name="Danger", when=Group("and", [Condition("tag", "t_hazardous")]),
                          add="t_dungeon")])
        self.assertIn("t_dungeon", d.all_tags((2, 2)))
        # Editing the style changes every path drawn with it, and their hexes' tags.
        d.update_path_style(sid, tags=["t_village"], width=0.3)
        self.assertEqual(d.next_undo().label, "Edit route style")
        self.assertEqual(d.path_tags((2, 2)), ("t_village",))
        self.assertNotIn("t_dungeon", d.all_tags((2, 2)), "rules see it at once")
        self.assertIn("t_village", d.in_map)
        d.undo()
        self.assertEqual(d.path_tags((2, 2)), ("t_hazardous",))
        self.assertIn("t_dungeon", d.all_tags((2, 2)))
        self.assertEqual(d.paths[pid].style, sid)
        # Names stay apart in a palette (10.06); the built-ins can't be changed, but copied.
        self.assertEqual(d.path_style(d.create_path_style("lava flow")).name, "lava flow 2")
        with self.assertRaises(TagError):
            d.update_path_style("ps_river", width=0.5)
        copy = d.duplicate_path_style("ps_river")
        st = d.path_style(copy)
        self.assertEqual((st.name, st.builtin, st.color), ("River (copy)", False, "#3f86c9"))
        d.rename_path_style(copy, "Big river")
        self.assertEqual(d.next_undo().label, "Rename route style")
        self.assertEqual(d.path_style(copy).name, "Big river")
        mine = d.route_palette_of(sid)   # yours: "My Routes" (10.06)
        ids = [x.id for x in mine.styles]
        d.move_path_style(copy, -1)
        self.assertEqual([x.id for x in mine.styles], ids[:-2] + [ids[-1], ids[-2]])
        self.assertFalse(d.move_path_style(sid, -1), "already the first of yours")

    def test_delete_draws_its_paths_as_river(self):
        from hexmap.paths import THROUGH
        d = self.d
        sid = d.create_path_style("Lava flow", tags=["t_hazardous"])
        pid = d.draw_path(THROUGH, [(2, 2), (3, 2)], sid)
        self.assertEqual(d.path_style_usage(sid), 1)
        self.assertEqual(d.delete_path_style(sid), 1)
        self.assertEqual(d.next_undo().label, "Delete route style")
        self.assertEqual(d.paths[pid].style, "ps_river")
        self.assertEqual(d.path_tags((2, 2)), ())
        d.undo()
        self.assertEqual(d.paths[pid].style, sid)
        self.assertEqual(d.path_tags((2, 2)), ("t_hazardous",))

    def test_yours_are_kept_and_maps_carry_copies(self):
        from hexmap.model import Document
        from hexmap.paths import THROUGH
        d = self.d
        used = d.create_path_style("Lava flow", tags=["t_hazardous"])
        d.create_path_style("Unused")
        d.draw_path(THROUGH, [(2, 2), (3, 2)], used)
        with tempfile.TemporaryDirectory() as tmp:
            # Yours are route palettes since 10.06.
            f = storage.RoutePaletteFile(os.path.join(tmp, "route_palettes.json"))
            f.save(d.global_route_palettes_for_save())
            palettes, notice, _write = f.load()
            self.assertIsNone(notice)
            self.assertEqual([s.name for s in palettes[0].styles], ["Lava flow", "Unused"])
            raw = storage.map_to_dict(d)
            self.assertEqual([s["name"] for s in raw["path_styles"]], ["Lava flow"])
            # Another computer: no styles of its own; the map's copy comes with it.
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            data, _ = storage.read_map(path)
            other = Document()
            other.load(data)
            self.assertEqual(other.path_style(used).scope, "map")
            self.assertEqual(other.global_route_palettes_for_save(), [])
            # Here, yours win over the map's copy.
            mine = Document(route_palettes=palettes)
            mine.load(data)
            self.assertEqual(mine.path_style(used).scope, "global")
            with open(os.path.join(tmp, "bad.json"), "w") as fh:
                fh.write("{")
            _pals, notice, _w = storage.RoutePaletteFile(os.path.join(tmp, "bad.json")).load()
            self.assertIn("could not be read", notice)


class Step917IconSetTest(unittest.TestCase):
    """9.17: the system icons as an image set: SVG sources, PNGs at six scales."""

    def setUp(self):
        self.icons = os.path.join(ROOT, "assets", "ui-icons")
        with open(os.path.join(self.icons, "icons.json"), encoding="utf-8") as f:
            self.sizes = json.load(f)

    def test_every_icon_has_its_svg_and_pngs(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "build_ui_icons", os.path.join(ROOT, "dev-tools", "build_ui_icons.py"))
        build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(build)
        svgs = sorted(f[:-4] for f in os.listdir(os.path.join(self.icons, "svg"))
                      if f.endswith(".svg"))
        ids = {name.split("--")[0] for name in svgs}
        self.assertEqual(ids - {"app-icon"}, set(self.sizes))
        pngs = set(os.listdir(os.path.join(self.icons, "png")))
        for name in svgs:
            if name.startswith("app-icon"):
                continue
            w, h = build.svg_size(os.path.join(self.icons, "svg", name + ".svg"))
            self.assertEqual([round(w), round(h)], self.sizes[name.split("--")[0]], name)
            for p in build.SCALES:
                self.assertIn(f"{name}@{p}.png", pngs)
        # The ids of the icon pack (claude/system-icons.md) that are images now.
        for icon_id in ("close", "stash", "popout", "popout-window", "popout-float", "dock",
                        "undock", "stash-find", "stash-levels", "stash-square",
                        "plus-hexagon", "air", "void", "icon-thumb-dot",
                        "chevron-down", "chevron-right", "chevron-left", "grip-row",
                        "grip-column", "resize-corner", "eye-shown", "eye-hidden",
                        "eye-working", "check-off", "check-blocked", "no-color-chip"):
            self.assertIn(icon_id, self.sizes)
        self.assertNotIn("tag-chip-pin", self.sizes, "it went with the Tag Stamp (10.01)")
        self.assertEqual(self.sizes["close"], [18, 18])
        self.assertEqual(self.sizes["stash-find"], [24, 24])
        self.assertEqual(self.sizes["eye-shown"], [18, 11])
        self.assertEqual(self.sizes["grip-column"], [14, 22])

    def test_the_old_drawing_code_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "hexmap", "ui", "eye.py")))
        from hexmap.ui import floating, mode_widgets, symbols, swatch_strip, widgets
        self.assertFalse(hasattr(symbols, "draw_symbol"))
        self.assertFalse(hasattr(widgets, "_thick_line"))
        with open(os.path.join(ROOT, "hexmap", "ui", "hover.py"), encoding="utf-8") as f:
            self.assertNotIn("create_oval", f.read())
        for mod in (floating, mode_widgets, swatch_strip):
            with open(mod.__file__, encoding="utf-8") as f:
                self.assertNotIn("create_oval", f.read(), mod.__name__)

    def test_nearest_scale(self):
        from hexmap.ui.icon_images import nearest
        self.assertEqual([nearest(s) for s in (0.8, 1.0, 1.12, 1.13, 1.5, 1.85, 3.0)],
                         [100, 100, 100, 125, 150, 175, 250])


class Step918SmoothShapesTest(unittest.TestCase):
    """9.18: hexagons in any color drawn at run time as PNG (zlib), no Pillow needed."""

    def test_coverage_and_png(self):
        import math
        import struct
        import zlib
        from hexmap.ui import smooth
        size, r = 24, 24 * 0.42
        alpha = smooth._alpha(size, r)
        self.assertEqual(len(alpha), size * size)
        self.assertEqual(alpha[12 * size + 12], 255)       # the middle
        self.assertEqual(alpha[0], 0)                      # a corner
        partial = [a for a in alpha if 0 < a < 255]
        self.assertTrue(partial, "the edge is smooth")
        area = sum(alpha) / 255.0
        self.assertAlmostEqual(area, 3 * math.sqrt(3) / 2 * r * r, delta=2.0)
        ring = smooth._alpha(size, r, r - 3)
        self.assertEqual(ring[12 * size + 12], 0)          # hollow
        data = smooth.png(2, 1, [b"\x10\x20", b"\x30\x40", b"\x50\x60", b"\xff\x80"])
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        w, h, depth, kind = struct.unpack(">IIBB", data[16:26])
        self.assertEqual((w, h, depth, kind), (2, 1, 8, 6))
        idat = data.index(b"IDAT")
        n = struct.unpack(">I", data[idat - 4:idat])[0]
        raw = zlib.decompress(data[idat + 4:idat + 4 + n])
        self.assertEqual(raw, b"\x00\x10\x30\x50\xff\x20\x40\x60\x80")

    def test_the_old_icon_and_pixel_code_are_gone(self):
        import struct
        from hexmap.ui import swatch_strip, widgets
        self.assertFalse(os.path.exists(os.path.join(ROOT, "assets", "icon.png")))
        self.assertFalse(hasattr(widgets, "_hex_span"))
        self.assertFalse(hasattr(swatch_strip, "hex_points"))
        for size in (16, 24, 32, 48, 64, 128, 256):
            self.assertTrue(os.path.exists(os.path.join(
                ROOT, "assets", "ui-icons", "png", f"app-icon-{size}.png")))
        with open(os.path.join(ROOT, "launcher", "hexmap.ico"), "rb") as f:
            head = f.read(6)
        self.assertEqual(struct.unpack("<HHH", head), (0, 1, 7), "seven sizes in the .ico")


class Step919MonitorScaleTest(unittest.TestCase):
    """Per-monitor DPI (9.19): main.py's awareness calls, and the window drawn again
    at a monitor's scale once it settles there."""

    def _awareness(self, context=None, shcore=None):
        """Run main.py's awareness setup against a stand-in Windows API: `context` and
        `shcore` give what SetProcessDpiAwarenessContext / SetProcessDpiAwareness
        return (an exception class: the call doesn't exist). Returns the calls made."""
        import ctypes
        import importlib
        from unittest import mock
        calls = []

        def api(name, result):
            def call(*args):
                calls.append((name,) + tuple(getattr(a, "value", a) for a in args))
                if isinstance(result, type) and issubclass(result, Exception):
                    raise result(name)
                return result
            return call
        windll = mock.Mock()
        windll.user32.SetProcessDpiAwarenessContext = api("context", context)
        windll.user32.SetProcessDPIAware = api("system", 1)
        windll.shcore.SetProcessDpiAwareness = api("awareness", shcore)
        windll.shell32.SetCurrentProcessExplicitAppUserModelID = api("app id", 0)
        sys.path.insert(0, ROOT)
        try:
            main = importlib.import_module("main")
        finally:
            sys.path.remove(ROOT)
        with mock.patch.object(ctypes, "windll", windll, create=True), \
                mock.patch.object(sys, "platform", "win32"):
            main._enable_windows_dpi_awareness()
        return [c for c in calls if c[0] != "app id"]

    def test_per_monitor_v2_first_then_the_older_calls(self):
        import ctypes
        minus4 = ctypes.c_void_p(-4).value
        self.assertEqual(self._awareness(context=1), [("context", minus4)])
        self.assertEqual(self._awareness(context=AttributeError, shcore=0),
                         [("context", minus4), ("awareness", 2)])
        # Neither per-monitor call works: as before Stage 9 (the main monitor's scale).
        self.assertEqual(self._awareness(context=0, shcore=-2147024891),
                         [("context", minus4), ("awareness", 2), ("awareness", 1)])
        self.assertEqual(self._awareness(context=AttributeError, shcore=OSError),
                         [("context", minus4), ("awareness", 2), ("awareness", 1),
                          ("system",)])

    def test_no_monitor_watching_off_windows(self):
        from hexmap.ui import dpi
        if not sys.platform.startswith("win"):
            self.assertIsNone(dpi.window_scale(None))

    def test_it_waits_until_the_window_is_still_and_no_dialog_is_open(self):
        from unittest import mock
        from hexmap.ui import dpi

        class Root:
            grab = None

            def grab_current(self):
                return self.grab

        class App:
            def __init__(self):
                self.root, self.jobs, self.scales = Root(), [], []

            def later(self, key, ms, fn, restart=False):
                self.jobs.append((key, ms, restart))

            def rescale(self, scale):
                self.scales.append(scale)
        app = App()
        watch = dpi.MonitorScale.__new__(dpi.MonitorScale)
        watch.app = app
        watch._on_configure(None)
        watch._on_configure(None)
        self.assertEqual(app.jobs, [("monitor_scale", dpi.WAIT, True)] * 2,
                         "each move starts the wait again")
        with mock.patch.object(dpi, "window_scale", return_value=1.5):
            app.root.grab = object()   # a dialog holds the app: later
            watch.check()
            self.assertEqual(app.scales, [])
            self.assertEqual(app.jobs[-1], ("monitor_scale", dpi.RETRY, False))
            app.root.grab = None
            watch.check()
        self.assertEqual(app.scales, [1.5])
        with mock.patch.object(dpi, "window_scale", return_value=None):
            watch.check()
        self.assertEqual(app.scales, [1.5], "nothing where Windows can't say")

    def test_each_ui_scale_has_its_own_image_elements(self):
        from hexmap.ui import theme
        self.assertEqual(theme._original("hx150.Spinbox.uparrow"), "Spinbox.uparrow")
        self.assertEqual(theme._original("Checkbutton.padding"), "Checkbutton.padding")
        self.assertFalse(any(e[0].startswith("hx") for e in theme.IMAGE_ELEMENTS),
                         "the table names clam's elements; the scale names the new ones")


class Step920LauncherTest(unittest.TestCase):
    """9.20: the launcher names Hexplore and its stage (Stage 10 checks which, 10.16), logs
    to Hexplore.log, and carries the seven-size icon."""

    def test_its_names_and_log(self):
        with open(os.path.join(ROOT, "launcher", "launcher.c"), encoding="utf-8") as f:
            c = f.read()
        self.assertIn('LOG_NAME L"Hexplore.log"', c)
        self.assertIn('TITLE L"Hexplore"', c)
        self.assertNotIn("Hex Map", c)
        with open(os.path.join(ROOT, "launcher", "launcher.rc"), encoding="utf-8") as f:
            rc = f.read()
        for needed in ('"ProductName", "Hexplore"', '"ProductVersion", "Stage ',
                       "FILEVERSION "):
            self.assertIn(needed, rc)
        with open(os.path.join(ROOT, "launcher", "launcher.manifest"), encoding="utf-8") as f:
            self.assertIn('name="Hexplore.Launcher"', f.read())

    def test_the_built_program(self):
        exe = os.path.join(ROOT, "Click here to start.exe")
        if not os.path.exists(exe):
            self.skipTest("the launcher isn't built here")
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        pe = pefile.PE(exe)
        strings = {}
        for info in getattr(pe, "FileInfo", []):
            for entry in info:
                for table in getattr(entry, "StringTable", []):
                    strings.update({k.decode(): v.decode() for k, v in table.entries.items()})
        self.assertEqual(strings.get("ProductName"), "Hexplore")
        self.assertTrue(strings.get("FileDescription", "").startswith("Hexplore launcher (Stage "))
        for e in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if pefile.RESOURCE_TYPE.get(e.id) == "RT_GROUP_ICON":
                d = e.directory.entries[0].directory.entries[0].data.struct
                self.assertEqual(pe.get_data(d.OffsetToData, d.Size)[4], 7, "seven icons")


if __name__ == "__main__":
    unittest.main()
