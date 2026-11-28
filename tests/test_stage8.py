"""Unit tests for Stage 8 (no tkinter), one class per step."""

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import zipfile

from helpers import make_doc, three_scales, tiny_png

from hexmap import storage
from hexmap.icon_palettes import BUILTIN_ICON_PALETTES, DEFAULT_ICON_PALETTE, MY_ICONS
from hexmap.icons import Icon
from hexmap import deps
from hexmap.hexmath import pixel_to_hex
from hexmap.images import IMAGE_PREFIX, MAX_SIDE, UNIT, drag_place, fit_place, import_image
from hexmap.model import (DUPLICATE, EDIT_ICON_PALETTES, EDIT_LEVELS, EDIT_MOVE, SWAP, FieldDef,
                          TagError)
from hexmap.rules import Condition, Group, Rule
from hexmap.sheets import SURFACE
from hexmap.palettes import BUILTIN_PALETTES, DEFAULT_PALETTE
from hexmap.panel_layout import (DEFAULT_SECTION_ORDER, DEFAULT_STASHED_SECTIONS, SCALES_SECTION,
                                 STAGE8_LAYOUT, run_layout_updates,
                                 with_default_section_stashes)
from hexmap.settings import Settings
from hexmap.shortcuts import COMMAND_IDS, LABELS, Shortcuts
from hexmap.ui import place


class PanelLayoutTest(unittest.TestCase):
    """8.01: the left panel's default order and stashes, applied once over Stage 7's."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hexmap-s8-")
        self.path = os.path.join(self.tmp, "settings.json")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, values):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(values, f)

    def test_default_order(self):
        self.assertEqual(DEFAULT_SECTION_ORDER, [   # Scales since 10.11
            "Find", "View", "Overlays on selected hex", "Layers", "Scales", "Grid", "Icons",
            "Tags", "Tag priority"])
        self.assertEqual(DEFAULT_STASHED_SECTIONS, ["Find", "Overlays on selected hex",
                                                    "Tag priority"])

    def test_a_new_setup_gets_the_defaults(self):
        s = Settings(self.path)
        self.assertTrue(run_layout_updates(s))
        self.assertEqual(s.get("section_order"), DEFAULT_SECTION_ORDER)
        self.assertEqual(s.get("stashed"), ["section:Find", "section:Overlays on selected hex",
                                            "section:Tag priority"])
        self.assertEqual(s.get("layout_updates"), [STAGE8_LAYOUT, SCALES_SECTION])

    def test_a_stage7_setup_is_changed_once(self):
        # The user's own Stage 7 settings, as saved on 2026-11-12 (the parts that matter).
        self.write({
            "collapsed_sections": ["Grid", "Tags", "Icons", "Find"],
            "section_order": ["Layers", "Grid", "View", "Overlays on selected hex", "Tags",
                              "Tag priority", "Icons", "Find"],
            "stashed": ["card", "section:View", "section:Tag priority",
                        "section:Overlays on selected hex"],
            "floating": {"stash": {"x": 58, "y": 57, "anchor": "top", "side": "left"}},
        })
        s = Settings(self.path)
        self.assertTrue(run_layout_updates(s))
        self.assertEqual(s.get("section_order"), DEFAULT_SECTION_ORDER)
        self.assertEqual(s.get("stashed"), ["card", "section:Find",
                                            "section:Overlays on selected hex",
                                            "section:Tag priority"],
                         "View comes back; the card stays stashed")
        self.assertEqual(s.get("collapsed_sections"), ["Grid", "Tags", "Icons", "Find"],
                         "folds are the user's and stay")
        self.assertIn("stash", s.get("floating"), "floating places stay")
        s.save()

        # The user's changes after that are kept: it doesn't run again.
        s = Settings(self.path)
        s.set("section_order", ["Tags"] + DEFAULT_SECTION_ORDER[:-2] + ["Tag priority"])
        s.set("stashed", [])
        self.assertFalse(run_layout_updates(s))
        self.assertEqual(s.get("section_order")[0], "Tags")
        self.assertEqual(s.get("stashed"), [])

    def test_unreadable_values(self):
        self.write({"stashed": "nonsense", "layout_updates": {"x": 1}})
        s = Settings(self.path)
        self.assertTrue(run_layout_updates(s))
        self.assertEqual(s.get("stashed"), ["section:" + t for t in DEFAULT_STASHED_SECTIONS])
        self.assertEqual(s.get("layout_updates"), [STAGE8_LAYOUT, SCALES_SECTION])

    def test_other_panels_keep_their_stash(self):
        self.assertEqual(with_default_section_stashes(["hover", "section:Grid", "details", 3]),
                         ["hover", "details", "section:Find",
                          "section:Overlays on selected hex", "section:Tag priority"])


class FakeRoot:
    """What place.py asks of the main window, without Tk."""

    def __init__(self, screen, window):
        self.screen, self.window = screen, window

    def update_idletasks(self):
        pass

    def winfo_screenwidth(self):
        return self.screen[0]

    def winfo_screenheight(self):
        return self.screen[1]

    def winfo_rootx(self):
        return self.window[0]

    def winfo_rooty(self):
        return self.window[1]

    def winfo_width(self):
        return self.window[2]

    def winfo_height(self):
        return self.window[3]


@unittest.skipIf(sys.platform.startswith("win"), "Windows asks the monitor itself")
class PlacementTest(unittest.TestCase):
    """8.04: windows open centered on the main window's screen."""

    def test_one_screen(self):
        root = FakeRoot((1920, 1080), (100, 50, 1400, 900))
        self.assertEqual(place.screen_area(root), (0, 0, 1920, 1080))
        self.assertEqual(place.centered(root, 400, 300), (400, 300, 760, 390))
        self.assertEqual(place.centered(root, 3000, 2000), (1920, 1080, 0, 0),
                         "too big for the screen: made to fit")

    def test_monitors_side_by_side(self):
        """Tk sees two monitors as one wide screen: center on the main window there."""
        root = FakeRoot((3840, 1080), (2000, 100, 1200, 800))
        self.assertEqual(place.screen_area(root), (2000, 100, 1200, 800))
        self.assertEqual(place.centered(root, 400, 200)[2:], (2400, 400))

    def test_remembered_places(self):
        root = FakeRoot((1920, 1080), (0, 0, 1920, 1080))
        self.assertTrue(place.on_screen(root, 100, 100, 500, 400))
        self.assertFalse(place.on_screen(root, 2500, 100, 500, 400), "a monitor unplugged")
        self.assertFalse(place.on_screen(root, -800, 100, 500, 400))
        self.assertTrue(place.on_screen(root, -400, 100, 500, 400), "partly on screen")
        self.assertEqual(place.parse_geometry("640x480+-1200+30"), (640, 480, -1200, 30))
        self.assertIsNone(place.parse_geometry("nonsense"))
        self.assertIsNone(place.parse_geometry(None))


class ToolKeysTest(unittest.TestCase):
    """8.07: the number keys follow the new tool order; Fill's key is dropped."""

    def test_defaults(self):
        s = Shortcuts()
        # 9.02: the Orthodox layout; 10.01: Move is 4, Erase Q, the Route Tool W, the
        # Portal Tool E.
        for key, cid in (("1", "tool.select"), ("2", "tool.paint"), ("3", "tool.stamp"),
                         ("4", "tool.move"), ("q", "tool.erase"), ("w", "tool.path"),
                         ("e", "tool.link")):
            self.assertEqual(s.lookup(key), cid, key)
        self.assertIsNone(s.lookup("r"), "R is free (10.01)")
        self.assertEqual(LABELS["tool.paint"], "Swatch Tool")   # 10.02
        self.assertEqual(LABELS["tool.stamp"], "Icon Tool")
        self.assertNotIn("tool.fill", COMMAND_IDS)

    def test_the_users_keys(self):
        """The user's own changes stay; a key they gave Fill is dropped for good."""
        s = Shortcuts({"tool.paint": ["p"], "tool.fill": ["f", "4"], "later.thing": ["k"]})
        self.assertEqual(s.keys("tool.paint"), ["p"])
        self.assertIsNone(s.lookup("2"))
        self.assertEqual(s.lookup("4"), "tool.move", "4 isn't Fill's any more")
        self.assertEqual(s.lookup("f"), "view.fit")
        self.assertEqual(s.to_settings(), {"tool.paint": ["p"], "later.thing": ["k"]})


class PalettesTest(unittest.TestCase):
    """8.08: Terrain & Biomes is the default, Default is Basic, new swatches in a step."""

    def test_names_order_and_ids(self):
        self.assertEqual([(p.id, p.name) for p in BUILTIN_PALETTES], [
            ("pal_terrain", "Terrain & Biomes"), ("pal_parchment", "Muted Terrain"),
            ("pal_underground", "Underground"), ("pal_muted_underground", "Muted Underground"),
            ("pal_default", "Basic"), ("pal_political", "Political")])   # 9.11 added two
        self.assertEqual(DEFAULT_PALETTE, "pal_terrain")
        self.assertEqual(make_doc().active_palette, "pal_terrain", "new maps use it")

    def test_old_maps_keep_their_palette(self):
        d = make_doc()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            d.use_palette("pal_default")   # a Stage 7 map on the old Default
            storage.write_map(path, d)
            data, _ = storage.read_map(path)
            d2 = make_doc()
            d2.load(data)
            self.assertEqual(d2.active_palette, "pal_default")
            self.assertEqual(d2.palette("pal_default").name, "Basic")
        # A map with no palette chosen gets Terrain & Biomes.
        raw = storage.map_to_dict(d)
        del raw["active_palette"]
        d3 = make_doc()
        d3.load(storage.dict_to_mapdata(raw))
        self.assertEqual(d3.active_palette, "pal_terrain")

    def test_a_new_swatch_is_one_step(self):
        d = make_doc()
        pid = d.duplicate_palette("pal_terrain", name="Terrain & Biomes (copy)")
        self.assertEqual(d.palette(pid).name, "Terrain & Biomes (copy)")
        steps = len(d.history.undo_stack)
        star = d.palette_icon("p_star")
        sid = d.add_swatch(pid, "#123456", "ash plain", tags=["t_desert", "t_gone"],
                           icons=[star.placed_copy()], label="New swatch")
        sw = d.palette(pid).swatches[-1]
        self.assertEqual(sw.id, sid)
        self.assertEqual((sw.fill, sw.name, sw.tags), ("#123456", "ash plain", ["t_desert"]))
        self.assertEqual(len(sw.icons), 1)
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        self.assertEqual(d.next_undo().label, "New swatch")
        d.undo()
        self.assertNotIn(sid, [s.id for s in d.palette(pid).swatches])
        with self.assertRaises(TagError):
            d.add_swatch("pal_terrain", "#000000")   # built-in: read-only (S3-1)



class IconPalettesTest(unittest.TestCase):
    """8.09: icon palettes for the Icon Stamp; presets become "My icons"."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hexmap-s8-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_built_in_icon_palettes(self):
        # 11.14 added Terrain Patterns and Underground Patterns after these.
        self.assertEqual([(p.id, p.name) for p in BUILTIN_ICON_PALETTES][:5], [
            ("ipal_shapes", "Shapes"), ("ipal_arrows", "Arrows"), ("ipal_mono", "Monochrome"),
            ("ipal_letters", "Letters & Numbers"), ("ipal_symbols", "Symbols")])
        self.assertEqual(DEFAULT_ICON_PALETTE, "ipal_shapes")
        d = make_doc()
        self.assertEqual(d.active_icon_palette, "ipal_shapes", "new maps show Shapes")
        ids = [i.id for p in BUILTIN_ICON_PALETTES for i in p.icons]
        self.assertEqual(len(ids), len(set(ids)), "every icon has its own id")
        # The Stage 2 starter presets keep their ids, so old stamps stay linked.
        for old in ("circle", "square", "triangle", "diamond", "hexagon", "star", "plus", "x",
                    "ring", "crescent", "arrow", "double_arrow", "line", "text", "number"):
            self.assertIsNotNone(d.palette_icon(f"p_{old}"), old)
        arrows = {i.name: i.rotation for i in d.icon_palette("ipal_arrows").icons}
        self.assertEqual((arrows["Arrow to 12 o'clock"], arrows["Arrow to 3 o'clock"],
                          arrows["Arrow to 6 o'clock"]), (270.0, 0.0, 90.0))
        mono = d.icon_palette("ipal_mono").icons
        self.assertEqual({i.fill for i in mono}, {"#ffffff", "#15171c"}, "no color")
        letters = [i.text for i in d.icon_palette("ipal_letters").icons]
        self.assertEqual(letters[:3] + letters[-2:], ["A", "B", "C", "8", "9"])
        self.assertEqual(len(letters), 36)
        self.assertTrue(all(i.link is None for p in BUILTIN_ICON_PALETTES for i in p.icons))

    def write_presets(self, presets):
        old = os.path.join(self.tmp, "icon_library.json")
        with open(old, "w", encoding="utf-8") as f:
            json.dump({"format": "hexmap-icon-library", "version": 1,
                       "presets": [p.to_dict() for p in presets]}, f)
        return old

    def test_presets_become_my_icons(self):
        corner = Icon(id="p_abc", shape="ring", x=0.4, y=0.3, name="Corner ring",
                      extra={"keep_position": True})
        plain = Icon(id="p_def", shape="star", fill="#00ff00", name="Green star")
        old = self.write_presets([corner, plain])
        new = os.path.join(self.tmp, "icon_palettes.json")
        f = storage.IconPaletteFile(new, old)
        [mine], notice, write_back = f.load()
        self.assertIsNone(notice)
        self.assertTrue(write_back, "the new file is written straight away")
        self.assertEqual(mine.name, MY_ICONS)
        self.assertEqual([(i.id, i.name, i.keeps_position) for i in mine.icons],
                         [("p_abc", "Corner ring", True), ("p_def", "Green star", False)])
        f.save([mine])
        with open(old, encoding="utf-8") as fh:
            self.assertEqual(len(json.load(fh)["presets"]), 2, "the old file stays")
        again, notice, write_back = storage.IconPaletteFile(new, old).load()
        self.assertFalse(write_back)
        self.assertEqual([i.id for i in again[0].icons], ["p_abc", "p_def"])
        # Icons stamped from a preset stay linked to it (and so, 8.10, to its tags).
        from hexmap.model import Document, starter_library
        d = Document(starter_library(), again)
        [(h, iid)] = d.place_icon([(1, 1)], d.palette_icon("p_def"))
        self.assertEqual(d.find_icon(h, iid)[1].link, "p_def")
        self.assertEqual(d.palette_of_icon("p_def").name, MY_ICONS)
        # No presets: no palette is made, and nothing needs writing.
        empty = self.write_presets([])
        self.assertEqual(storage.IconPaletteFile(os.path.join(self.tmp, "x.json"), empty).load(),
                         ([], None, False))
        # An icon stored without an id gets one, and the file should be written back.
        with open(new, "w", encoding="utf-8") as fh:
            json.dump({"palettes": [{"id": "ipal_x", "name": "X",
                                     "icons": [{"shape": "circle"}]}]}, fh)
        [pal], _notice, write_back = storage.IconPaletteFile(new).load()
        self.assertTrue(write_back)
        self.assertTrue(pal.icons[0].id.startswith("p_"))

    def test_editing_icon_palettes(self):
        d = make_doc()
        steps = len(d.history.undo_stack)
        pid = d.create_icon_palette("Ruins")
        self.assertEqual(d.active_icon_palette, pid)
        iid = d.add_palette_icon(pid, Icon(id="p_ruin", shape="triangle", name="Ruin"))
        d.update_palette_icon(pid, iid, {"rotation": 30, "x": 0.5})
        icon = d.palette_icon(iid)
        self.assertEqual((icon.rotation, icon.x), (30.0, 0.0), "no position unless kept")
        d.update_palette_icon(pid, iid, {"keep_position": True, "x": 0.5})
        self.assertEqual((d.palette_icon(iid).x, d.palette_icon(iid).keeps_position), (0.5, True))
        d.update_palette_icon(pid, iid, {"keep_position": False})
        self.assertNotIn("keep_position", d.palette_icon(iid).to_dict())
        second = d.add_palette_icon(pid, Icon(id="p_tower", shape="square", name="Tower"))
        d.move_palette_icon(pid, second, -1)
        self.assertEqual([i.name for i in d.icon_palette(pid).icons], ["Tower", "Ruin"])
        d.rename_icon_palette(pid, "Old places")
        other = d.create_icon_palette("Second")
        d.move_icon_palette(other, -1)
        self.assertEqual([p.name for p in d.icon_palettes], ["Second", "Old places"])
        copy = d.duplicate_icon_palette(pid)
        self.assertEqual(d.icon_palette(copy).name, "Old places copy")
        self.assertFalse({i.id for i in d.icon_palette(copy).icons} &
                         {i.id for i in d.icon_palette(pid).icons}, "the copy's icons are new")
        d.remove_palette_icon(pid, iid)
        d.delete_icon_palette(pid)
        self.assertIsNone(d.icon_palette(pid))
        self.assertTrue(all(e.kind == EDIT_ICON_PALETTES
                            for e in d.history.undo_stack[steps:]))
        while len(d.history.undo_stack) > steps:
            d.undo()
        self.assertEqual(d.icon_palettes, [])
        for edit in (lambda: d.add_palette_icon("ipal_shapes", Icon()),
                     lambda: d.rename_icon_palette("ipal_shapes", "Mine"),
                     lambda: d.delete_icon_palette("ipal_arrows")):
            with self.assertRaises(TagError):   # built-in: read-only, like palettes
                edit()

    def test_maps_carry_the_icon_palettes_they_use(self):
        d = make_doc()
        plain = storage.map_to_dict(d)
        self.assertNotIn("icon_palettes", plain)
        self.assertNotIn("active_icon_palette", plain, "a plain map is written as before")
        pid, iid = d.save_icon_to_palette(Icon(shape="hexagon", fill="#aa3355"), "Shrine")
        self.assertEqual(d.icon_palette(pid).name, MY_ICONS)
        d.use_icon_palette("ipal_arrows")
        d.map_icon_palettes.clear()   # used only through the icon stamped below
        d.add_level("Caves", 1)
        d.place_icon([(2, 2)], d.palette_icon(iid))   # on another Level
        d.show_level(SURFACE)
        raw = storage.map_to_dict(d)
        self.assertEqual([p["name"] for p in raw["icon_palettes"]], [MY_ICONS])
        self.assertEqual(raw["active_icon_palette"], "ipal_arrows")
        # On another computer the map brings its icon palette along ("this map only").
        from hexmap.model import Document, starter_library
        other = Document(starter_library())
        other.load(storage.dict_to_mapdata(json.loads(json.dumps(raw))))
        pal = other.icon_palette(pid)
        self.assertEqual((pal.name, pal.scope), (MY_ICONS, "map"))
        self.assertEqual(other.palette_icon(iid).name, "Shrine")
        self.assertEqual(other.active_icon_palette, "ipal_arrows")
        other.promote_icon_palette(pid)
        self.assertEqual(other.icon_palette(pid).scope, "global")
        # Your own copy wins over the map's.
        d.rename_icon_palette(pid, "Mine now")
        d.load(storage.dict_to_mapdata(json.loads(json.dumps(raw))))
        self.assertEqual(d.icon_palette(pid).name, "Mine now")
        # A missing icon palette falls back to Shapes; older keys still ride along.
        raw["active_icon_palette"] = "ipal_gone"
        raw["future_key"] = {"x": 1}
        d.load(storage.dict_to_mapdata(raw))
        self.assertEqual(d.active_icon_palette, "ipal_shapes")
        self.assertEqual(storage.map_to_dict(d)["future_key"], {"x": 1})



class IconTagsTest(unittest.TestCase):
    """8.10: icons carry tags; a hex has its icons' tags live."""

    def setUp(self):
        d = self.d = make_doc()
        self.pid = d.create_icon_palette("Places")
        self.town = d.add_palette_icon(self.pid, Icon(id="p_town", shape="square",
                                                      fill="#e57373", name="Town"))
        d.set_palette_icon_tags(self.pid, self.town, ["t_city"])

    def stamp(self, h, iid=None):
        return self.d.place_icon([h], self.d.palette_icon(iid or self.town))[0][1]

    def test_live_inheritance(self):
        d = self.d
        a = self.stamp((2, 2))
        self.stamp((5, 5))
        self.assertEqual(d.all_tags((2, 2)), ["t_city"])
        self.assertEqual(d.tag_state((2, 2), "t_city"), "icon")
        self.assertIn("t_city", d.in_map, "the icon's tags join the map")
        placed = d.find_icon((2, 2), a)[1]
        self.assertNotIn("tags", placed.to_dict(), "placed icons don't carry the tags")
        # Change the icon's tags: every hex with it follows; undo puts them back.
        d.set_palette_icon_tags(self.pid, self.town, ["t_village", "t_dungeon"])
        for h in ((2, 2), (5, 5)):
            self.assertEqual(d.all_tags(h), ["t_village", "t_dungeon"])
        d.undo()
        self.assertEqual(d.all_tags((5, 5)), ["t_city"])
        # Removing the icon, or unlinking it from its copies (S2-6), ends the link.
        d.remove_icons([((2, 2), a)])
        self.assertEqual(d.all_tags((2, 2)), ())
        d.update_icons(d.icon_targets((5, 5), d.cells[(5, 5)].icons[0].id), {"link": "i_new"})
        self.assertEqual(d.all_tags((5, 5)), ())

    def test_missing_palette_icon_keeps_the_icon(self):
        d = self.d
        self.stamp((3, 3))
        d.delete_icon_palette(self.pid)
        self.assertEqual(len(d.cells[(3, 3)].icons), 1, "the hex keeps the icon")
        self.assertEqual(d.all_tags((3, 3)), (), "and inherits nothing")
        d.undo()
        self.assertEqual(d.all_tags((3, 3)), ["t_city"])

    def test_icon_tags_are_tags_everywhere(self):
        d = self.d
        self.stamp((3, 2))
        d.set_rules([Rule(name="Market", when=Group("and", [Condition("tag", "t_settlement")]),
                          add="t_dungeon")])
        self.assertIn("t_dungeon", d.all_tags((3, 2)), "rules see them")
        self.assertEqual(d.search("", ["t_settlement"]), [(3, 2)], "and Find's filter")
        d.update_tag("t_city", fields=[FieldDef("f_walls", "walls", "bool")])
        self.assertIn("walls", [f.name for f, _ in d.hex_fields((3, 2))])
        d.update_tag("t_city", movement={"walk": {"cost": 3}}, elevation=2, advanced=True)
        self.assertEqual((d.hex_cost((3, 2)), d.elevation((3, 2))), (3, 2))
        d.set_global_naming({"template": "{settlement:2} | Hex"})
        self.assertEqual(d.placeholder((3, 2))[0], "City")
        # Block on this hex, as for a color tag.
        d.set_rule_override([(3, 2)], "t_city", "block")
        self.assertNotIn("t_city", d.all_tags((3, 2)))
        self.assertEqual(d.tag_state((3, 2), "t_city"), "blocked")
        d.set_rule_override([(3, 2)], "t_city", None)
        self.assertEqual(d.tag_state((3, 2), "t_city"), "icon")

    def test_linking_hexes_that_already_have_the_icon(self):
        d = self.d
        # A star stamped from Shapes, on the Surface and on another Level, and one
        # rotated (a different look).
        d.place_icon([(1, 1)], d.palette_icon("p_star"))
        d.add_level("Caves", 1)
        d.place_icon([(4, 4)], d.palette_icon("p_star"))
        d.show_level(SURFACE)
        [(h, spun)] = d.place_icon([(6, 6)], d.palette_icon("p_star"))
        d.update_icons([(h, spun)], {"rotation": 30})
        copy = d.duplicate_icon_palette("ipal_shapes", name="Shapes (copy)")
        star = next(i for i in d.icon_palette(copy).icons if i.name == "Star")
        link = d.unlinked_icons(star.id)
        self.assertEqual(sorted(h for _layer, h, _i in link), [(1, 1), (4, 4)])
        steps = len(d.history.undo_stack)
        d.set_palette_icon_tags(copy, star.id, ["t_capital"], link)
        self.assertEqual(len(d.history.undo_stack), steps + 1, "one undo step")
        self.assertEqual(d.cells[(1, 1)].icons[0].link, star.id)
        self.assertIn("t_capital", d.all_tags((1, 1)))
        self.assertEqual(d.all_tags((6, 6)), (), "another look isn't this icon")
        d.show_level(d.levels[-1].id if d.levels[-1].id != SURFACE else d.levels[0].id)
        self.assertIn("t_capital", d.all_tags((4, 4)), "on every Level")
        d.show_level(SURFACE)
        d.undo()
        self.assertEqual(d.cells[(1, 1)].icons[0].link, "p_star")
        self.assertEqual(d.all_tags((1, 1)), ())

    def test_small_hexes_dont_take_the_big_hexs_icon_tags(self):
        d = self.d
        three_scales(d)
        self.stamp((2, 2))
        d.dive((2, 2))
        small = d.focus_hexes()[0]
        self.assertEqual(d.icon_tags(small), ())
        self.assertNotIn("t_city", d.all_tags(small))
        # A small hex's own icon gives its tags there.
        self.stamp(small)
        self.assertEqual(d.all_tags(small), ["t_city"])

    def test_saved_and_opened_elsewhere(self):
        d = self.d
        self.stamp((2, 3))
        raw = json.loads(json.dumps(storage.map_to_dict(d)))
        [pal] = raw["icon_palettes"]
        self.assertEqual(pal["icons"][0]["tags"], ["t_city"])
        from hexmap.model import Document, starter_library
        other = Document(starter_library())
        other.load(storage.dict_to_mapdata(raw))
        self.assertEqual(other.all_tags((2, 3)), ["t_city"])



class MoveTest(unittest.TestCase):
    """8.13: moving, swapping and duplicating hexes, with their links."""

    def setUp(self):
        d = self.d = make_doc()
        self.caves = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        self.S = (SURFACE, 0)
        self.C = (self.caves, 0)

    def fill(self, h):
        """Give hex h one of everything a hex can hold."""
        d = self.d
        pid = d.create_icon_palette("Places")
        town = d.add_palette_icon(pid, Icon(id="p_mv_town", shape="square", name="Town"))
        d.set_palette_icon_tags(pid, town, ["t_city"])
        d.set_paint(h, "#2d4f86", link=("pal_terrain", "sw_terrain_0"))
        d.assign_tag([h], "t_village")
        d.place_icon([h], d.palette_icon(town))
        d.set_name([h], "Oakmoor")
        d.set_notes([h], "Mill by the river")
        d.update_tag("t_village", fields=[FieldDef("f_pop", "population", "number")])
        d.set_field([h], "f_pop", 300)
        d.add_local_field([h], FieldDef("f_loot", "loot"))
        d.set_attachment([h], "https://example.com/oakmoor")
        d.set_rule_override([h], "t_coast", "block")
        return town

    def test_everything_a_hex_holds_moves(self):
        d = self.d
        town = self.fill((2, 2))
        before = d.cells[(2, 2)].to_dict((0, 0))
        steps = len(d.history.undo_stack)
        plan = d.move_hexes([(2, 2)], (3, 1))
        self.assertEqual(plan.mapping, {(2, 2): (5, 3)})
        self.assertNotIn((2, 2), d.cells, "the place it leaves is blank")
        self.assertEqual(d.cells[(5, 3)].to_dict((0, 0)), before)
        self.assertEqual(d.cells[(5, 3)].swatch, ("pal_terrain", "sw_terrain_0"))
        self.assertEqual(d.cells[(5, 3)].icons[0].link, town)
        self.assertIn("t_city", d.all_tags((5, 3)), "the icon's tags come too")
        self.assertIn("t_deep_ocean", d.all_tags((5, 3)), "and the color's")
        self.assertEqual(len(d.history.undo_stack), steps + 1, "one undo step")
        self.assertEqual(d.next_undo().label, "Move hexes")
        self.assertEqual(d.next_undo().kind, EDIT_MOVE)
        d.undo()
        self.assertEqual(d.cells[(2, 2)].to_dict((0, 0)), before)
        self.assertNotIn((5, 3), d.cells)

    def test_rule_tags_are_worked_out_again(self):
        d = self.d
        d.set_rules([Rule(name="Big", when=Group("and", [Condition("tag", "t_city")]),
                          add="t_dungeon")])
        d.assign_tag([(1, 1)], "t_city")
        self.assertIn("t_dungeon", d.all_tags((1, 1)))
        d.move_hexes([(1, 1)], (2, 0))
        self.assertNotIn("t_dungeon", d.all_tags((1, 1)))
        self.assertIn("t_dungeon", d.all_tags((3, 1)))

    def test_links_follow(self):
        d, S, C = self.d, self.S, self.C
        a, b, c, e = (2, 2), (6, 2), (2, 5), (8, 8)
        d.add_link((S, a), (S, b))                  # two-way, same Level
        d.add_link((S, a), (C, c), one_way=True)    # one-way out, to another Level
        d.add_link((C, e), (S, a), one_way=True)    # one-way in, from another Level
        d.add_link((S, (3, 2)), (S, a))             # a hex that moves with it
        d.move_hexes([a, (3, 2)], (0, 1))
        na, n3 = (2, 3), (3, 3)
        self.assertEqual(d.links(a), [])
        self.assertEqual(d.link_between((S, na), (S, b)).way, "both")
        self.assertIsNotNone(d.link_between((S, b), (S, na)))
        self.assertEqual(d.link_between((S, na), (C, c)).way, "out")
        self.assertEqual(d.link_between((C, c), (S, na)).way, "in")
        self.assertEqual(d.link_between((C, e), (S, na)).way, "out")
        self.assertEqual(d.link_between((S, na), (C, e)).way, "in")
        self.assertIsNotNone(d.link_between((S, n3), (S, na)), "moved together")
        self.assertIsNotNone(d.link_between((S, na), (S, n3)))
        self.assertFalse(any(link.end == (S, a) for _l, _h, cell in d.all_layer_cells()
                             for link in cell.links), "nothing points at the old place")
        # Saved and opened again.
        raw = json.loads(json.dumps(storage.map_to_dict(d)))
        d2 = make_doc()
        d2.load(storage.dict_to_mapdata(raw))
        self.assertIsNotNone(d2.link_between((C, c), (S, na)))
        # Undo puts every end back, on every Level.
        d.undo()
        self.assertIsNotNone(d.link_between((C, c), (S, a)))
        self.assertIsNotNone(d.link_between((C, e), (S, a)))
        self.assertIsNotNone(d.link_between((S, b), (S, a)))
        self.assertIsNone(d.link_between((S, b), (S, na)))

    def test_move_overwrites_and_drops_its_links(self):
        d, S, C = self.d, self.S, self.C
        d.set_name([(4, 4)], "Here")
        d.set_name([(5, 4)], "There")
        d.add_link((S, (5, 4)), (C, (1, 1)))
        plan = d.move_plan([(4, 4)], (1, 0))
        self.assertEqual(plan.overwritten, [(5, 4)])
        d.move_hexes([(4, 4)], (1, 0))
        self.assertEqual(d.cells[(5, 4)].name, "Here")
        self.assertIsNone(d.link_between((C, (1, 1)), (S, (5, 4))),
                          "the overwritten hex's link goes from its far end")
        self.assertNotIn((1, 1), d.layers[C])

    def test_swap(self):
        d, S = self.d, self.S
        for h, name in (((1, 1), "A"), ((2, 1), "B"), ((3, 1), "C")):
            d.set_name([h], name)
        d.add_link((S, (3, 1)), (S, (6, 6)))
        # A and B move one hex over: C slides into the place A leaves.
        plan = d.move_plan([(1, 1), (2, 1)], (1, 0), SWAP)
        self.assertEqual(plan.overwritten, [])
        d.move_hexes([(1, 1), (2, 1)], (1, 0), SWAP)
        self.assertEqual([d.cells[(q, 1)].name for q in (1, 2, 3)], ["C", "A", "B"])
        self.assertIsNotNone(d.link_between((S, (6, 6)), (S, (1, 1))), "its link follows")
        self.assertIsNotNone(d.link_between((S, (1, 1)), (S, (6, 6))))
        # Far apart, it is a plain swap.
        d.set_name([(8, 8)], "D")
        d.move_hexes([(2, 1)], (6, 7), SWAP)
        self.assertEqual((d.cells[(8, 8)].name, d.cells[(2, 1)].name), ("A", "D"))
        self.assertEqual(d.next_undo().label, "Swap hexes")

    def test_duplicate(self):
        d, S = self.d, self.S
        d.set_name([(1, 1)], "Original")
        d.assign_tag([(1, 1)], "t_town")
        d.add_link((S, (1, 1)), (S, (6, 6)))
        d.set_name([(2, 2)], "Lost")
        d.add_link((S, (2, 2)), (S, (7, 7)))
        plan = d.move_plan([(1, 1)], (1, 1), DUPLICATE)
        self.assertEqual(plan.overwritten, [(2, 2)])
        d.move_hexes([(1, 1)], (1, 1), DUPLICATE)
        self.assertEqual((d.cells[(1, 1)].name, d.cells[(2, 2)].name), ("Original", "Original"))
        self.assertEqual(d.cells[(2, 2)].tags, ["t_town"])
        self.assertEqual(d.links((2, 2)), [], "a copy takes no links")
        self.assertIsNotNone(d.link_between((S, (6, 6)), (S, (1, 1))), "the original keeps it")
        self.assertIsNone(d.link_between((S, (7, 7)), (S, (2, 2))), "the lost hex's goes")
        self.assertEqual(d.next_undo().label, "Duplicate hexes")

    def test_off_the_map_is_refused(self):
        d = self.d
        d.set_name([(1, 1)], "Edge")
        steps = len(d.history.undo_stack)
        plan = d.move_plan([(1, 1), (2, 1)], (-40, 0))
        self.assertEqual(len(plan.outside), 2)
        with self.assertRaises(TagError):
            d.move_hexes([(1, 1)], (-40, 0))
        self.assertEqual(d.cells[(1, 1)].name, "Edge")
        self.assertEqual(len(d.history.undo_stack), steps)
        # Dropping on its own place does nothing.
        self.assertEqual(d.move_hexes([(1, 1)], (0, 0)).mapping, {})
        self.assertEqual(len(d.history.undo_stack), steps)

    def test_on_another_level_and_scale(self):
        d, C = self.d, self.C
        three_scales(d)
        d.show_level(self.caves)
        d.set_name([(1, 1)], "Deep")
        d.move_hexes([(1, 1)], (1, 0))
        self.assertEqual(d.layers[C][(2, 1)].name, "Deep")
        # Below the base the small hexes move on their own sheet; a big hex's small
        # hexes stay where they are (they belong to the land there).
        d.show_level(SURFACE)
        d.set_name([(3, 3)], "Big")
        d.dive((3, 3))
        small = d.focus_hexes()[0]
        d.set_name([small], "Small")
        d.scale_up()
        d.move_hexes([(3, 3)], (1, 0))
        self.assertEqual(d.layers[self.S][(4, 3)].name, "Big")
        self.assertEqual(d.layers[(SURFACE, 1)][small].name, "Small")
        # A small hex moves within what the dive shows.
        d.dive((4, 3))
        a, b = d.focus_hexes()[:2]
        d.set_name([a], "Hut")
        d.move_hexes([a], (b[0] - a[0], b[1] - a[1]))
        self.assertEqual(d.cells[b].name, "Hut")
        self.assertNotIn(a, d.cells)
        self.assertTrue(d.move_plan([a], (40, 0)).outside, "outside the dive is off the map")


APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET = "0123456789abcdef.png"


class ImageLayersTest(unittest.TestCase):
    """8.15: image layers in the Level stack, stored in the map."""

    def setUp(self):
        self.d = make_doc()
        self.png = tiny_png(8, 4)
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def add(self, name="Ref", place=(5.0, 3.0, 8.0, 4.0)):
        return self.d.add_image(name, ASSET, self.png, (8, 4), place)

    def rows(self):
        return [obj.id if kind == "level" else obj.name for kind, obj in self.d.layer_rows()]

    def test_added_under_the_working_level(self):
        d = self.d
        sky = d.add_level("Sky", 0)   # on screen now
        steps = len(d.history.undo_stack)
        iid = self.add()
        self.assertEqual(self.rows(), [sky, "Ref", SURFACE])
        im = d.image_layer(iid)
        self.assertEqual((im.place, im.scale, im.locked), ((5.0, 3.0, 8.0, 4.0, 0.0), 0, False))
        self.assertEqual((d.next_undo().label, d.next_undo().kind), ("Add image Ref", EDIT_LEVELS))
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        # It draws over the Surface and under Sky; it is never a Level of the stack.
        self.assertEqual([(x.id, op, below) for x, op, below in d.image_stack()],
                         [(iid, 1.0, 1)])
        self.assertEqual([lid for lid, _op in d.stack()], [SURFACE, sky])
        # Its eye and opacity change the view, not the map.
        d.set_image_view(iid, opacity=40)
        self.assertEqual(d.image_stack()[0][1], 0.4)
        d.set_image_view(iid, shown=False)
        self.assertEqual(d.image_stack(), [])
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        d.rename_image(iid, "Old map")
        self.assertEqual(d.next_undo().label, "Rename image")
        d.undo()
        d.undo()
        self.assertEqual(d.images, [])
        d.redo()
        self.assertEqual(self.rows(), [sky, "Ref", SURFACE])
        d.delete_image(iid)
        self.assertEqual(self.rows(), [sky, SURFACE])
        d.undo()
        self.assertEqual(self.rows(), [sky, "Ref", SURFACE])

    def test_stack_order_with_levels(self):
        d = self.d
        caves = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        iid = self.add()
        self.assertEqual(self.rows(), [SURFACE, "Ref", caves])
        # "Add below" puts a Level right under the one on screen, over the image;
        # added above the Level under the image, it goes under the image.
        mid = d.add_level("Mid", 1, above_images=True)
        self.assertEqual(self.rows(), [SURFACE, mid, "Ref", caves])
        d.undo()
        mid = d.add_level("Mid", 1)
        self.assertEqual(self.rows(), [SURFACE, "Ref", mid, caves])
        d.undo()
        d.show_level(SURFACE)
        # One row at a time, past images and Levels alike; one undo step each.
        d.move_layer(iid, -1)
        self.assertEqual(self.rows(), ["Ref", SURFACE, caves])
        self.assertEqual(d.next_undo().label, "Move image")
        self.assertEqual(d.image_stack()[0][2], 2, "over both Levels")
        d.move_layer(caves, -1)
        self.assertEqual(self.rows(), ["Ref", caves, SURFACE])
        self.assertEqual(d.next_undo().label, "Move level")
        d.move_layer_to(iid, 2)
        self.assertEqual(self.rows(), [caves, SURFACE, "Ref"])
        self.assertEqual(d.image_stack()[0][2], 0, "under every Level")
        self.assertFalse(d.move_layer(iid, 1), "already at the bottom")
        for _ in range(3):
            d.undo()
        self.assertEqual(self.rows(), [SURFACE, "Ref", caves])
        # Deleting a Level keeps the image among the others; undo puts it back.
        d.delete_level(caves)
        self.assertEqual(self.rows(), [SURFACE, "Ref"])
        d.undo()
        self.assertEqual(self.rows(), [SURFACE, "Ref", caves])
        # Two images with the same neighbours keep their own order.
        two = self.add("Two")
        self.assertEqual(self.rows(), [SURFACE, "Two", "Ref", caves])
        d.move_layer(two, 1)
        self.assertEqual(self.rows(), [SURFACE, "Ref", "Two", caves])

    def test_save_and_reopen(self):
        d = self.d
        iid = self.add()
        d.set_image_view(iid, opacity=35)
        path = os.path.join(self.tmp, "m.hexmap")
        storage.write_map(path, d)
        with zipfile.ZipFile(path) as zf:
            self.assertEqual(zf.read(IMAGE_PREFIX + ASSET), self.png)
            raw = json.loads(zf.read("map.json"))
        entry = raw["image_layers"][0]
        self.assertEqual((entry["name"], entry["asset"], entry["pixels"], entry["opacity"],
                          entry["slot"]), ("Ref", ASSET, [8, 4], 35, 1))
        self.assertNotIn("shown", entry, "shown is the default")
        # Keys from a newer version ride along, in the layer and at the top.
        entry["glow"] = {"radius": 3}
        raw["image_layers"].append(dict(entry, id="im_second", name="Two", slot=0))
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("map.json", json.dumps(raw))
            zf.writestr(IMAGE_PREFIX + ASSET, self.png)
        data, _notice = storage.read_map(path)
        d2 = make_doc()
        d2.load(data)
        self.assertEqual([im.name for im in d2.images], ["Ref", "Two"])
        self.assertEqual(self.rows_of(d2), ["Two", SURFACE, "Ref"])
        self.assertEqual(d2.image_view(iid).opacity, 35)
        self.assertEqual(d2.image_data, {ASSET: self.png})
        storage.write_map(path, d2)
        data, _notice = storage.read_map(path)
        self.assertEqual(data.images[0].extra, {"glow": {"radius": 3}})
        # A deleted image's picture is left out of the next save; undo finds it again.
        d2.delete_image(iid)
        d2.delete_image("im_second")
        storage.write_map(path, d2)
        with zipfile.ZipFile(path) as zf:
            self.assertFalse([n for n in zf.namelist() if n.startswith(IMAGE_PREFIX)])
            self.assertNotIn("image_layers", json.loads(zf.read("map.json")))
        d2.undo()
        storage.write_map(path, d2)
        with zipfile.ZipFile(path) as zf:
            self.assertEqual(zf.read(IMAGE_PREFIX + ASSET), self.png)

    @staticmethod
    def rows_of(d):
        return [obj.id if kind == "level" else obj.name for kind, obj in d.layer_rows()]

    def test_older_versions_keep_them(self):
        """An older version knows neither the "image_layers" key nor assets/images/: it
        keeps unknown keys and any asset outside assets/photos/ as it found them."""
        d = self.d
        self.add()
        path = os.path.join(self.tmp, "m.hexmap")
        storage.write_map(path, d)
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json"))
            names = zf.namelist()
        known = [k for k in storage.KNOWN_MAP_KEYS if k != "image_layers"]
        image_keys = [k for k in raw if k not in known]
        self.assertEqual(image_keys, ["image_layers"], "one top-level key, new in 8.15")
        self.assertEqual([n for n in names if n.startswith("assets/") and n != "assets/"],
                         [IMAGE_PREFIX + ASSET])
        self.assertFalse(IMAGE_PREFIX.startswith("assets/photos/"))

    def test_opens_without_pillow(self):
        """A map with an image opens, edits and saves where Pillow can't be imported,
        and keeps the image layer and its picture."""
        d = self.d
        iid = self.add()
        path = os.path.join(self.tmp, "m.hexmap")
        storage.write_map(path, d)
        script = textwrap.dedent(f"""
            import sys
            sys.modules["PIL"] = None   # import PIL fails
            sys.path.insert(0, {APP_DIR!r})
            from hexmap import deps, storage
            from hexmap.model import Document, starter_library
            data, _ = storage.read_map({path!r})
            d = Document(starter_library())
            d.load(data)
            d.set_name([(1, 1)], "Here")
            d.rename_image({iid!r}, "Renamed")
            storage.write_map({path!r}, d)
            print(len(d.images))
        """)
        out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                             timeout=60)
        self.assertEqual(out.stdout.strip(), "1", out.stderr)
        data, _notice = storage.read_map(path)
        self.assertEqual([im.name for im in data.images], ["Renamed"])
        self.assertEqual(data.assets[IMAGE_PREFIX + ASSET], self.png)
        self.assertEqual(data.cells[(1, 1)].name, "Here")

    def test_fit_place(self):
        # 8 x 4 pixels in a 10 x 10 box: as wide as the box, half as tall, centred.
        self.assertEqual(fit_place((8, 4), (0, 0, 10, 10)), (5.0, 5.0, 10.0, 5.0))
        self.assertEqual(fit_place((2, 4), (-4, 0, 4, 2)), (0.0, 1.0, 1.0, 2.0))

    @unittest.skipUnless(deps.pillow_available(), "needs Pillow")
    def test_import_sizes_and_formats(self):
        from PIL import Image
        def save(name, im, fmt):
            path = os.path.join(self.tmp, name)
            im.save(path, fmt)
            return path
        # A PNG or JPEG that fits is kept byte for byte.
        path = save("a.png", Image.new("RGB", (30, 20), (1, 2, 3)), "PNG")
        name, data, pixels = import_image(path)
        with open(path, "rb") as f:
            self.assertEqual(data, f.read())
        self.assertEqual((name[-4:], pixels), (".png", (30, 20)))
        # A big JPEG is shrunk to MAX_SIDE and stays a JPEG.
        path = save("b.jpg", Image.new("RGB", (MAX_SIDE + 904, 100), (9, 9, 9)), "JPEG")
        name, data, pixels = import_image(path)
        self.assertEqual((name[-4:], pixels), (".jpg", (MAX_SIDE, 82)))
        self.assertEqual(Image.open(io.BytesIO(data)).format, "JPEG")
        # Anything else becomes a PNG, with its transparency.
        path = save("c.gif", Image.new("RGBA", (10, 10), (0, 0, 0, 0)), "GIF")
        name, data, pixels = import_image(path)
        im = Image.open(io.BytesIO(data))
        self.assertEqual((name[-4:], im.format, im.mode), (".png", "PNG", "RGBA"))


class ImagePlacingTest(unittest.TestCase):
    """8.16: where an image lies, how drags change it, and the Scales it shows on."""

    START = (10.0, 5.0, 8.0, 4.0, 0.0)

    def corners(self, place):
        from hexmap.images import ImageLayer
        im = ImageLayer("im_x", "x", "a.png", (8, 4), *place)
        return [(round(x, 6), round(y, 6)) for x, y in im.corners()]

    def test_move_resize_rotate(self):
        # Move: by the drag, nothing else.
        self.assertEqual(drag_place("move", self.START, None, (0, 0), (1.5, -2), False),
                         (11.5, 3.0, 8.0, 4.0, 0.0))
        # Resize from the bottom right corner (2): the top left one stays put.
        place = drag_place("resize", self.START, 2, (14, 7), (16, 8), False)
        self.assertEqual(self.corners(place)[0], self.corners(self.START)[0])
        self.assertEqual(place[2:4], (10.0, 5.0))
        # Shift keeps the proportions: the larger stretch wins.
        place = drag_place("resize", self.START, 2, (14, 7), (22, 8), True)
        self.assertEqual(place[2:4], (16.0, 8.0))
        self.assertEqual(self.corners(place)[0], self.corners(self.START)[0])
        # Dragged past the opposite corner, it stops at the smallest size.
        place = drag_place("resize", self.START, 0, (6, 3), (30, 30), False)
        self.assertEqual(place[2:4], (0.05, 0.05))
        # Turned, a corner drag still keeps the opposite corner.
        turned = (10.0, 5.0, 8.0, 4.0, 30.0)
        place = drag_place("resize", turned, 1, (0, 0), (0, 0), False)
        self.assertEqual(self.corners(place)[3], self.corners(turned)[3])
        # Rotate: the knob is above the top edge, so dragged to the right of the
        # centre the top faces right; Shift snaps to 15 degrees.
        self.assertAlmostEqual(drag_place("rotate", self.START, None, (10, 0), (13, 5),
                                          False)[4], 90.0)
        self.assertAlmostEqual(drag_place("rotate", self.START, None, (10, 0), (15, 4),
                                          False)[4] % 360, 78.69, places=2)
        self.assertEqual(drag_place("rotate", self.START, None, (10, 0), (15, 4), True)[4],
                         75.0)

    def test_tied_to_the_land_on_every_scale(self):
        """The image's centre lands on the same spot of land on every Scale: a point in
        base hexes is at hex_point's place on any Scale (both fits)."""
        d = make_doc()
        three_scales(d)
        h = (3, 2)
        x, y = d.hex_point(0, h)
        iid = d.add_image("Ref", ASSET, tiny_png(8, 4), (8, 4), (x / UNIT, y / UNIT, 4, 2))
        im = d.image_layer(iid)
        for k in (d.top_scale, 0, 1, d.bottom_scale):
            size = d.hex_size_of(k)
            # The hex of Scale k whose centre is that spot, found from its position
            # (pointy hexes have (1, 0) level with (0, 0)).
            pointy = d.hex_point(k, (1, 0))[1] == 0
            hk = pixel_to_hex(x, y, size, pointy)
            px, py = d.hex_point(k, hk)
            self.assertAlmostEqual(px, im.x * UNIT, places=6, msg=f"Scale {k}")
            self.assertAlmostEqual(py, im.y * UNIT, places=6, msg=f"Scale {k}")

    def test_other_scales_setting(self):
        d = make_doc()
        three_scales(d)
        iid = d.add_image("Ref", ASSET, tiny_png(8, 4), (8, 4), (1, 1, 4, 2))
        self.assertEqual(d.image_layer(iid).scale, 0)
        self.assertEqual(len(d.image_stack()), 1)
        d.images_other_scales = False
        self.assertEqual(len(d.image_stack()), 1, "its own Scale")
        d.dive((0, 0))
        self.assertEqual(d.sheet.scale, 1)
        self.assertEqual(d.image_stack(), [])
        d.images_other_scales = True
        self.assertEqual(len(d.image_stack()), 1)
        # Added below the base, its home is that Scale.
        two = d.add_image("Small", ASSET, tiny_png(8, 4), (8, 4), (1, 1, 4, 2))
        self.assertEqual(d.image_layer(two).scale, 1)

    def test_place_and_lock_are_undo_steps(self):
        d = make_doc()
        iid = d.add_image("Ref", ASSET, tiny_png(8, 4), (8, 4), (1, 1, 4, 2))
        self.assertTrue(d.set_image_place(iid, (2, 1, 4, 2, 0), label="Move image"))
        self.assertEqual(d.next_undo().label, "Move image")
        self.assertFalse(d.set_image_place(iid, (2, 1, 4, 2, 360)), "the same place")
        # Number boxes: typing in one box joins up into one step.
        d.set_image_place(iid, (3, 1, 4, 2, 0), label="Place image", merge_key="x")
        d.set_image_place(iid, (4, 1, 4, 2, 0), label="Place image", merge_key="x")
        d.undo()
        self.assertEqual(d.image_layer(iid).place, (2.0, 1.0, 4.0, 2.0, 0.0))
        d.set_image_locked(iid, True)
        self.assertEqual(d.next_undo().label, "Lock image")
        self.assertTrue(d.image_layer(iid).locked)
        d.undo()
        self.assertFalse(d.image_layer(iid).locked)
        d.undo()
        self.assertEqual(d.image_layer(iid).place, (1.0, 1.0, 4.0, 2.0, 0.0))


class LauncherTest(unittest.TestCase):
    """8.17: Click here to start.exe, built from launcher/ (see launcher/build.md)."""

    EXE = os.path.join(APP_DIR, "Click here to start.exe")

    def test_source_names_its_resources(self):
        with open(os.path.join(APP_DIR, "launcher", "launcher.rc"), encoding="utf-8") as f:
            rc = f.read()
        for needed in ('ICON "hexmap.ico"', 'RT_MANIFEST "launcher.manifest"',
                       '"Hexplore launcher (Stage '):   # the stage's name (9.20, 10.16)
            self.assertIn(needed, rc)
        with open(os.path.join(APP_DIR, "launcher", "launcher.manifest"),
                  encoding="utf-8") as f:
            self.assertIn('level="asInvoker"', f.read())
        with open(os.path.join(APP_DIR, "launcher", "launcher.c"), encoding="utf-8") as f:
            c = f.read()
        # As the C source spells them (its backslashes doubled).
        for needed in ("pythonw.exe", "pyw.exe", r"\\Python\\bin\\pythonw.exe",
                       r"Software\\Python\\PythonCore", "WindowedExecutablePath",
                       "CREATE_NO_WINDOW", "Hexplore.log", "30000"):
            self.assertIn(needed, c, needed)

    @unittest.skipUnless(os.path.exists(EXE), "the launcher isn't built here")
    def test_built_for_64_bit_windows_without_a_console(self):
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        pe = pefile.PE(self.EXE)
        self.assertEqual(pe.FILE_HEADER.Machine, 0x8664)        # x64
        self.assertEqual(pe.OPTIONAL_HEADER.Subsystem, 2)        # Windows GUI
        kinds = {pefile.RESOURCE_TYPE.get(e.id) for e in pe.DIRECTORY_ENTRY_RESOURCE.entries}
        self.assertTrue({"RT_ICON", "RT_VERSION", "RT_MANIFEST"} <= kinds)


if __name__ == "__main__":
    unittest.main()
