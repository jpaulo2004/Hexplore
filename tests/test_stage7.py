"""Unit tests for Stage 7 (no tkinter), one class per step."""

import json
import os
import shutil
import tempfile
import unittest

from helpers import make_doc, three_scales

from hexmap import storage
from hexmap.icons import Icon
from hexmap.library_update import (BACKUP_NAME, ELEVATIONS, PATTERNS, STAGE9_TAGS,  # noqa: E402
                                    STARTER_TAGS, WATER, run_updates)
from hexmap.model import (ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_TAGS, STARTER_ELEVATION,
                          STARTER_TERRAIN, Document, FieldDef, GridSpec, Tag, starter_library)
from hexmap.rules import Condition, Group, Rule
from hexmap.sheets import SURFACE
from hexmap.palettes import BUILTIN_IDS, BUILTIN_PALETTES, DEFAULT_PALETTE
from hexmap.settings import ASSETS_DIR


class DefaultsAndPalettesTest(unittest.TestCase):
    """7.01: the Political names, and Colorblind-friendly as a file to import."""

    def test_political_palette(self):
        pal = next(p for p in BUILTIN_PALETTES if p.id == "pal_political")
        self.assertEqual(pal.name, "Political")
        self.assertEqual([(s.fill, s.name) for s in pal.swatches], [
            ("#e15759", "T'Msozuet Camp"), ("#4e79a7", "Byberil Haunting"),
            ("#f28e2b", "Ebezyn Terrain"), ("#76b7b2", "Qimuchakpok Port"),
            ("#59a14f", "Krik't'kat Colony"), ("#edc948", "Bruwap Circle"),
            ("#b07aa1", "Greakra Roost"), ("#ff9da7", "Uthiñ Coven"),
            ("#9c755f", "Wol Nest"), ("#bab0ac", "Safeguard"),
            ("#8cd17d", "Kaklizikai Mycelium"), ("#499894", "Throshugtuy Vents")])
        d = make_doc()
        self.assertFalse(any(t.name in ("Wol Nest", "Safeguard") for t in d.tags.values()),
                         "names only: no faction tags")

    def test_names_survive_a_palette_file(self):
        """The apostrophes and the "ñ" come back from a .hexpalette file and a map."""
        d = make_doc()
        pid = d.duplicate_palette("pal_political")
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.hexpalette")
            storage.export_palette(path, d.palette(pid), lambda name: None)
            pal, _ = storage.import_palette(path)
            self.assertEqual(pal.swatches[7].name, "Uthiñ Coven")
            mpath = os.path.join(tmp, "m.hexmap")
            d.use_palette(pid)
            storage.write_map(mpath, d)
            data, _ = storage.read_map(mpath)
            back = next(p for p in data.palettes if p.id == pid)
            self.assertEqual(back.swatches[0].name, "T'Msozuet Camp")

    def test_colorblind_is_a_file_now(self):
        self.assertNotIn("pal_colorblind", BUILTIN_IDS)
        path = os.path.join(ASSETS_DIR, "palettes", "Colorblind-friendly.hexpalette")
        pal, photos = storage.import_palette(path)
        self.assertEqual(pal.name, "Colorblind-friendly")
        self.assertEqual(len(pal.swatches), 9)
        self.assertEqual(pal.swatches[0].fill, "#e69f00")
        self.assertEqual(photos, {})

    def test_map_that_used_colorblind_falls_back(self):
        d = make_doc()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            d.set_paint((1, 1), "#e69f00")
            storage.write_map(path, d)
            data, _ = storage.read_map(path)
            data.active_palette = "pal_colorblind"
            d2 = make_doc()
            d2.load(data)
            self.assertEqual(d2.active_palette, DEFAULT_PALETTE)
            self.assertEqual(d2.cells[(1, 1)].paint, "#e69f00", "the paint is kept")
            # Imported again, it keeps its id, so the map finds it.
            pal, _ = storage.import_palette(
                os.path.join(ASSETS_DIR, "palettes", "Colorblind-friendly.hexpalette"))
            self.assertEqual(d2.add_palette(pal), "pal_colorblind")


class AdvancedTagsTest(unittest.TestCase):
    """7.02: tag looks and movement are opt-in, and hand paint beats tag looks."""

    def setUp(self):
        self.d = make_doc()

    def test_switch_off_keeps_values_but_they_dont_count(self):
        d = self.d
        tid = d.create_tag("ruins", None, "map", "#aa66cc", icon=Icon(shape="square"),
                           movement={"walk": {"cost": 3}})
        self.assertFalse(d.tags[tid].advanced, "new tags start with the switch off")
        d.assign_tag([(1, 1)], tid)
        self.assertEqual(d.fill_info((1, 1)), (None, None))
        self.assertEqual(d.tag_icon_info((1, 1)), (None, None))
        self.assertEqual(d.hex_cost((1, 1)), 1, "the map's default cost")
        d.update_tag(tid, advanced=True)
        self.assertEqual(d.fill_info((1, 1)), ("#aa66cc", tid))
        self.assertEqual(d.tag_icon_info((1, 1))[0].shape, "square")
        self.assertEqual(d.hex_cost((1, 1)), 3)
        d.update_tag(tid, advanced=False)
        self.assertEqual(d.tags[tid].color, "#aa66cc", "the values stay")
        self.assertEqual(d.effective_fill((1, 1)), None)
        d.undo()
        self.assertEqual(d.effective_fill((1, 1)), "#aa66cc", "switching is undoable")

    def test_switch_covers_own_values_only(self):
        """A plain child of water (switch off, own color) shows water's look when water is
        on. (Warm ocean until 11.01 took it away.)"""
        d = self.d
        lagoon = d.create_tag("lagoon", parent="t_ocean")
        d.update_tag("t_ocean", color="#3d6fb0", advanced=True)
        d.update_tag(lagoon, color="#3fa7c9", advanced=False)
        d.assign_tag([(2, 2)], lagoon)
        self.assertEqual(d.fill_info((2, 2)), ("#3d6fb0", "t_ocean"))
        d.update_tag(lagoon, advanced=True)
        self.assertEqual(d.fill_info((2, 2)), ("#3fa7c9", lagoon))
        d.update_tag("t_ocean", movement={"walk": {"cost": 2}})
        d.update_tag(lagoon, advanced=False)
        self.assertEqual(d.hex_cost((2, 2)), 2, "movement passes down the same way")

    def test_hand_paint_beats_tag_looks(self):
        d = self.d
        d.update_tag("t_forest", color="#3e8a45", advanced=True)
        d.update_tag("t_desert", color="#e0c27a", advanced=True)
        d.assign_tag([(3, 3), (4, 4)], "t_forest")
        d.set_paint((3, 3), "#123456")
        self.assertEqual(d.fill_info((3, 3)), ("#123456", "paint"))
        self.assertEqual(d.fill_info((4, 4)), ("#3e8a45", "t_forest"))
        # The priority list still chooses between several tag looks.
        d.assign_tag([(4, 4)], "t_desert")
        d.set_priority(["t_desert"] + [t for t in d.priority if t != "t_desert"])
        self.assertEqual(d.fill_info((4, 4))[1], "t_desert")
        d.set_paint((3, 3), None)
        self.assertEqual(d.fill_info((3, 3))[1], "t_forest", "erasing the paint shows the tag")

    def test_paint_from_the_big_hex_beats_tag_looks_too(self):
        d = self.d
        d.update_tag("t_forest", color="#3e8a45", advanced=True)
        d.set_paint((2, 2), "#123456")
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((2, 2))
        small = d.focus_hexes()[0]
        d.assign_tag([small], "t_forest")
        self.assertEqual(d.fill_info(small), ("#123456", "inherited"))

    def test_old_files(self):
        """A tag saved before the switch existed is on when it has a look or movement."""
        old = Tag.from_dict({"id": "t_x", "name": "x", "color": "#112233"})
        self.assertTrue(old.advanced)
        plain = Tag.from_dict({"id": "t_y", "name": "y"})
        self.assertFalse(plain.advanced)
        moving = Tag.from_dict({"id": "t_z", "name": "z", "movement": {"walk": {"cost": 2}}})
        self.assertTrue(moving.advanced)
        stored = Tag.from_dict({"id": "t_w", "name": "w", "color": "#112233",
                                "advanced": False})
        self.assertFalse(stored.advanced)
        self.assertIs(stored.to_dict()["advanced"], False)
        self.assertEqual(Tag.from_dict(stored.to_dict()), stored)


def stage6_library_file(path, drop=(), rename=None, extra=()):
    """Write a tag library as Stages 1 to 6 left it: the old starter tags with their
    colors, no "advanced" key, a ruler field. `drop` leaves tags out (deleted by the
    user), `rename` renames some, `extra` adds tag dicts of the user's own."""
    old = [("t_settlement", "settlement", None, None), ("t_village", "village", "t_settlement", None),
           ("t_town", "town", "t_settlement", None), ("t_city", "city", "t_settlement", None),
           ("t_capital", "capital", "t_settlement", None), ("t_dungeon", "dungeon", None, None),
           ("t_biome", "biome", None, None), ("t_ocean", "ocean", "t_biome", "#3d6fb0"),
           ("t_warm_ocean", "warm ocean", "t_ocean", "#3fa7c9"),
           ("t_cold_ocean", "cold ocean", "t_ocean", "#2d4f86"),
           ("t_grassland", "grassland", "t_biome", "#9cc35b"),
           ("t_forest", "forest", "t_biome", "#3e8a45"), ("t_desert", "desert", "t_biome", "#e0c27a"),
           ("t_tundra", "tundra", "t_biome", "#c7d5db"),
           ("t_mountain", "mountain", "t_biome", "#8c7b6b"), ("t_swamp", "swamp", "t_biome", "#6b7a45"),
           ("t_faction", "faction", None, None)]
    tags, pos = [], {}
    for tid, name, parent, color in old:
        if tid in drop:
            continue
        pos[parent] = pos.get(parent, -1) + 1
        d = {"id": tid, "name": (rename or {}).get(tid, name), "parent": parent, "color": color,
             "photo": None, "icon": None, "fields": [], "position": pos[parent]}
        if tid == "t_settlement":
            d["fields"] = [{"id": "f_population", "name": "population", "type": "number"},
                           {"id": "f_ruler", "name": "ruler", "type": "text"}]
        tags.append(d)
    tags += list(extra)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"format": storage.LIBRARY_FORMAT, "version": 1, "tags": tags}, f, indent=1)
    with open(path, "rb") as f:
        return f.read()


class LibraryUpdateTest(unittest.TestCase):
    """7.03: the new starter set, and the one-time update of an existing library."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "tag_library.json")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def load(self):
        return {t.id: t for t in storage.LibraryFile(self.path).load()[0]}

    def test_update(self):
        mine = {"id": "t_mine", "name": "ruins", "parent": None, "color": "#aa66cc",
                "photo": None, "icon": None, "fields": [], "position": 9}
        before = stage6_library_file(self.path, drop=("t_tundra",),
                                     rename={"t_forest": "woods"}, extra=[mine])
        tags = list(self.load().values())
        self.assertTrue(next(t for t in tags if t.id == "t_ocean").advanced,
                        "an old tag with a color reads as switched on")
        tags, ran = run_updates(tags, [ELEVATIONS, STAGE9_TAGS, WATER, PATTERNS,
                                       "stage13-landmarks"], self.path)   # 7.03's only
        self.assertEqual(ran, [STARTER_TAGS])
        with open(os.path.join(self.dir, BACKUP_NAME), "rb") as f:
            self.assertEqual(f.read(), before, "the old file was copied first")
        got = {t.id: t for t in tags}
        # New starter tags are added, after the user's tags of the same parent.
        for tid in ("t_meadow", "t_jungle", "t_hills", "t_snow", "t_beach", "t_lava",
                    "t_deep_ocean", "t_shallow_ocean", "t_hazardous", "t_church_of_moradin",
                    "t_cult_of_kurtulmak", "t_primordial_conclave", "t_coast"):
            self.assertIn(tid, got)
            # Off, but for new tags that come with an elevation (7.23: hills, beach, coast)
            # or terrain values (9.10: meadow, jungle...).
            self.assertEqual(got[tid].advanced,
                             tid in STARTER_ELEVATION or tid in STARTER_TERRAIN)
        self.assertEqual(got["t_deep_ocean"].parent, "t_ocean")
        self.assertGreater(got["t_meadow"].position, got["t_swamp"].position)
        self.assertNotIn("t_tundra", got, "a starter tag the user deleted stays deleted")
        # Starter tags: switched off, colors kept; settlement loses "ruler".
        self.assertFalse(got["t_ocean"].advanced)
        self.assertEqual(got["t_ocean"].color, "#3d6fb0")
        self.assertEqual([f.id for f in got["t_settlement"].fields], ["f_population"])
        # The user's own tag, and a starter tag they renamed, are untouched.
        self.assertTrue(got["t_mine"].advanced)
        self.assertEqual(got["t_forest"].name, "woods")
        self.assertTrue(got["t_forest"].advanced)
        # Once done, it doesn't run again.
        self.assertEqual(run_updates(tags, [STARTER_TAGS, ELEVATIONS, STAGE9_TAGS, WATER,
                                            PATTERNS, "stage13-landmarks"], self.path),
                         (tags, []))

    def test_elevations_part(self):
        stage6_library_file(self.path, rename={"t_mountain": "peaks"})
        tags = list(self.load().values())
        # Stages 7 to 9's updates (11.01's, which takes warm ocean away, and 11.15's are
        # tested in test_stage11).
        tags, ran = run_updates(tags, [WATER, PATTERNS, "stage13-landmarks"], self.path)
        self.assertEqual(ran, [STARTER_TAGS, ELEVATIONS, STAGE9_TAGS])   # 9.09 added one
        got = {t.id: t for t in tags}
        self.assertEqual((got["t_ocean"].elevation, got["t_ocean"].advanced), (0, True))
        self.assertEqual((got["t_hills"].elevation, got["t_hills"].advanced), (1, True))
        self.assertIsNone(got["t_warm_ocean"].elevation, "children take ocean's")
        self.assertIsNone(got["t_mountain"].elevation, "a renamed tag is the user's")
        # Only that part, on a library 7.03's part already updated.
        tags, ran = run_updates(list(self.load().values()),
                                [STARTER_TAGS, STAGE9_TAGS, WATER, PATTERNS,
                                 "stage13-landmarks"], self.path)
        self.assertEqual(ran, [ELEVATIONS])

    def test_deleted_branches_and_names_already_there(self):
        jungle = {"id": "t_my_jungle", "name": "Jungle", "parent": "t_biome", "color": None,
                  "photo": None, "icon": None, "fields": [], "position": 20}
        stage6_library_file(self.path, drop=("t_faction",), extra=[jungle])
        tags, _ = run_updates(list(self.load().values()), [], self.path)
        got = {t.id: t for t in tags}
        self.assertNotIn("t_church_of_moradin", got, "the faction branch was deleted")
        self.assertNotIn("t_jungle", got, "the user already has a jungle under biome")
        self.assertIn("t_hazardous", got)

    def test_app_runs_it_once_and_records_it(self):
        try:
            from hexmap.ui.app import HexMapApp
        except ImportError:
            self.skipTest("tkinter is not available")
        from hexmap.settings import Settings

        class Host:   # just what _load_library uses
            library = storage.LibraryFile(self.path)
            settings = Settings(os.path.join(self.dir, "settings.json"))

        stage6_library_file(self.path)
        host = Host()
        tags, notice = HexMapApp._load_library(host)
        self.assertIsNone(notice)
        self.assertIn("t_meadow", {t.id for t in tags})
        self.assertEqual(Settings(host.settings.path).get("library_updates"),
                         [STARTER_TAGS, ELEVATIONS, STAGE9_TAGS, WATER,
                          PATTERNS, "stage13-landmarks"])   # 11.01, 11.15, 13.02 added one each
        self.assertIn("t_meadow", self.load(), "the updated library was saved")
        # A user who switches ocean back on keeps it on: the update doesn't run again.
        lib = storage.LibraryFile(self.path)
        tags = lib.load()[0]
        next(t for t in tags if t.id == "t_ocean").advanced = True
        lib.save(tags)
        tags, _ = HexMapApp._load_library(host)
        self.assertTrue(next(t for t in tags if t.id == "t_ocean").advanced)
        # A first run (no library yet) gets the new starter set and needs no update.
        os.remove(self.path)
        host.settings.set("library_updates", [])
        tags, _ = HexMapApp._load_library(host)
        self.assertEqual(host.settings.get("library_updates"),
                         [STARTER_TAGS, ELEVATIONS, STAGE9_TAGS, WATER, PATTERNS,
                          "stage13-landmarks"])
        self.assertEqual(len(tags), len(starter_library()))


DEEP = ("pal_terrain", "sw_terrain_0")    # Terrain's "deep water": deep ocean
LAVA = ("pal_terrain", "sw_terrain_13")   # "lava": lava and hazardous


class ColorTagsTest(unittest.TestCase):
    """7.04: painting with a swatch links the hex to it, and the hex has its tags."""

    def setUp(self):
        self.d = make_doc()

    def test_painting_links_and_the_link_ends(self):
        d = self.d
        d.set_paint((1, 1), "#2d4f86", link=DEEP)
        self.assertEqual(d.cells[(1, 1)].swatch, DEEP)
        self.assertEqual(d.all_tags((1, 1)), ["t_deep_ocean"])
        self.assertEqual(d.tag_state((1, 1), "t_deep_ocean"), "color")
        self.assertIn("t_deep_ocean", d.in_map, "the map carries the tag")
        self.assertIn("t_ocean", d.effective_tags(d.cells[(1, 1)], (1, 1)), "parents count")
        d.set_paint((1, 1), "#c2452d", link=LAVA)
        self.assertEqual(d.all_tags((1, 1)), ["t_lava", "t_hazardous"])
        d.set_paint((1, 1), "#c2452d")   # the same color, from Custom...
        self.assertIsNone(d.cells[(1, 1)].swatch)
        self.assertEqual(d.all_tags((1, 1)), ())
        d.set_paint((1, 1), "#2d4f86", link=DEEP)
        d.set_paint((1, 1), None, "Erase")
        self.assertNotIn((1, 1), d.cells)
        d.undo()
        self.assertEqual(d.cells[(1, 1)].swatch, DEEP)

    def test_fill_links(self):
        d = self.d
        d.new_map(GridSpec("Rectangle", True, 4, 3))
        d.flood_fill((0, 0), "#2d4f86", link=DEEP)
        self.assertTrue(all(c.swatch == DEEP for c in d.cells.values()))
        self.assertEqual(len(d.cells), 12)
        # Filling the same color from Custom... ends the links.
        d.flood_fill((0, 0), "#2d4f86")
        self.assertTrue(all(c.swatch is None for c in d.cells.values()))

    def test_tags_follow_the_swatch_live_and_undo(self):
        d = self.d
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#123456", "bog")
        d.set_paint((2, 2), "#123456", link=(pid, sid))
        d.set_paint((3, 3), "#123456")            # same color, not linked
        d.set_paint((4, 4), "#123456")
        self.assertEqual(d.all_tags((2, 2)), ())
        self.assertEqual(d.unlinked_hexes(pid, sid), [((SURFACE, 0), (3, 3)),
                                                      ((SURFACE, 0), (4, 4))])
        d.set_swatch_tags(pid, sid, ["t_swamp"])
        self.assertEqual(d.all_tags((2, 2)), ["t_swamp"])
        self.assertEqual(d.all_tags((3, 3)), (), "not linked")
        self.assertIn("t_swamp", d.in_map)
        d.set_swatch_tags(pid, sid, ["t_swamp", "t_hazardous"], link=d.unlinked_hexes(pid, sid))
        self.assertEqual(d.all_tags((3, 3)), ["t_swamp", "t_hazardous"])
        d.undo()   # one step: the tag and the links
        self.assertEqual(d.all_tags((3, 3)), ())
        self.assertEqual(d.all_tags((2, 2)), ["t_swamp"])
        d.undo()
        self.assertEqual(d.all_tags((2, 2)), ())

    def test_missing_swatch_keeps_the_color(self):
        d = self.d
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#123456")
        d.set_swatch_tags(pid, sid, ["t_swamp"])
        d.set_paint((2, 2), "#123456", link=(pid, sid))
        d.delete_palette(pid)
        self.assertEqual(d.effective_fill((2, 2)), "#123456")
        self.assertEqual(d.all_tags((2, 2)), ())
        self.assertEqual(d.cells[(2, 2)].swatch, (pid, sid), "the link stays, for undo")
        d.undo()
        self.assertEqual(d.all_tags((2, 2)), ["t_swamp"])

    def test_color_tags_are_tags_everywhere(self):
        from hexmap.rules import Condition, Group, Rule
        d = self.d
        d.set_paint((2, 2), "#2d4f86", link=DEEP)
        d.set_paint((3, 2), "#9cc35b", link=("pal_terrain", "sw_terrain_3"))   # grassland
        # Rules
        d.set_rules([Rule(name="Coast", when=Group("and", [
            Condition("tag", "t_biome"), Condition("tag", "t_ocean", negate=True),
            Condition("neighbors", "t_ocean", quant="any")]), add="t_coast")])
        self.assertIn("t_coast", d.all_tags((3, 2)))
        # Search, placeholder names, fields, movement (switched on)
        self.assertEqual(d.search("deep water"), [(2, 2)])
        self.assertEqual(d.search("", ["t_ocean"]), [(2, 2)])
        d.set_global_naming({"template": "{biome:3} | {biome:2} | Hex"})
        self.assertEqual(d.placeholder((2, 2))[0], "Deep Water")
        d.update_tag("t_ocean", fields=[FieldDef("f_depth", "depth", "number")])
        self.assertEqual([f.name for f, _ in d.hex_fields((2, 2))], ["depth"])
        d.update_tag("t_deep_ocean", movement={"walk": {"cost": 5}}, advanced=True)
        self.assertEqual(d.hex_cost((2, 2)), 5)
        # Block on this hex, like a rule tag.
        d.set_rule_override([(2, 2)], "t_deep_ocean", "block")
        self.assertNotIn("t_deep_ocean", d.all_tags((2, 2)))
        self.assertEqual(d.tag_state((2, 2), "t_deep_ocean"), "blocked")
        d.set_rule_override([(2, 2)], "t_deep_ocean", None)
        self.assertEqual(d.tag_state((2, 2), "t_deep_ocean"), "color")

    def test_small_hexes_take_the_big_hexs_link(self):
        d = self.d
        d.set_paint((2, 2), "#2d4f86", link=DEEP)
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((2, 2))
        small = d.focus_hexes()[0]
        self.assertEqual(d.color_link(small), DEEP)
        self.assertIn("t_deep_ocean", d.all_tags(small))
        d.set_paint(small, "#c2452d", link=LAVA)
        self.assertEqual(d.all_tags(small), ["t_lava", "t_hazardous"], "its own link counts")

    def test_saved_and_opened_elsewhere(self):
        d = self.d
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#123456", "bog")
        d.set_swatch_tags(pid, sid, ["t_swamp"])
        d.set_paint((2, 2), "#123456", link=(pid, sid))
        d.set_paint((3, 3), "#2d4f86", link=DEEP)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "m.hexmap")
            storage.write_map(path, d)
            data, _ = storage.read_map(path)
        other = Document([])   # another computer: no library, no palettes
        other.load(data)
        self.assertEqual(other.cells[(2, 2)].swatch, (pid, sid))
        self.assertEqual(other.all_tags((2, 2)), ["t_swamp"], "the map's palette copy has tags")
        self.assertEqual(other.all_tags((3, 3)), ["t_deep_ocean"])

    def test_terrain_palettes(self):
        by_id = {p.id: p for p in BUILTIN_PALETTES}
        terrain, muted = by_id["pal_terrain"], by_id["pal_parchment"]
        self.assertEqual(muted.name, "Muted Terrain")
        self.assertEqual([s.name for s in muted.swatches], [s.name for s in terrain.swatches])
        self.assertEqual([s.tags for s in muted.swatches], [s.tags for s in terrain.swatches])
        self.assertNotEqual([s.fill for s in muted.swatches], [s.fill for s in terrain.swatches])
        # 9.09: blighted land carries hazardous, as lava did.
        self.assertEqual(terrain.swatches[16].tags, ["t_blighted_land", "t_hazardous"])
        starter = {t.id for t in starter_library()}
        self.assertTrue(all(t in starter for s in terrain.swatches for t in s.tags))
        self.assertTrue(all(not s.tags for p in BUILTIN_PALETTES if p.id in
                            ("pal_default", "pal_political") for s in p.swatches))
        # A starter tag the user deleted: the swatch simply has fewer tags.
        d = self.d
        d.delete_tag("t_hazardous")
        d.set_paint((1, 1), "#c2452d", link=LAVA)
        self.assertEqual(d.all_tags((1, 1)), ["t_lava"])


class ColorIconsTest(unittest.TestCase):
    """7.05: swatches hold icon layers that their hexes show, under their own icons."""

    def setUp(self):
        self.d = d = make_doc()
        self.pid = d.create_palette("Mine")
        self.sid = d.add_swatch(self.pid, "#556b2f", "bog")
        self.link = (self.pid, self.sid)
        d.set_swatch_icons(self.pid, self.sid, [Icon(shape="ring", fill="#ff0000", scale=2.0)])

    def test_order_and_sharing(self):
        d = self.d
        d.set_paint((2, 2), "#556b2f", link=self.link)
        d.set_paint((3, 3), "#556b2f", link=self.link)
        d.update_tag("t_city", icon=Icon(shape="square"), advanced=True)
        d.assign_tag([(2, 2)], "t_city")
        d.place_icon([(2, 2)], Icon(shape="star"))
        self.assertEqual([(i.shape, src) for i, src in d.shown_icons((2, 2))],
                         [("ring", "color"), ("square", "tag"), ("star", "own")])
        sw = d.palette(self.pid).swatches[0]
        self.assertIs(d.color_icons((2, 2))[0], d.color_icons((3, 3))[0], "one shared list")
        self.assertIs(d.color_icons((2, 2))[0], sw.icons[0])
        d.set_swatch_icons(self.pid, self.sid, [Icon(shape="x"), Icon(shape="plus")])
        self.assertEqual([i.shape for i in d.color_icons((3, 3))], ["x", "plus"], "live")
        d.undo()
        self.assertEqual([i.shape for i in d.color_icons((3, 3))], ["ring"])
        d.set_paint((3, 3), "#123456")
        self.assertEqual(d.color_icons((3, 3)), (), "another color ends the link")

    def test_small_hexes_dont_repeat_them(self):
        d = self.d
        d.set_paint((2, 2), "#556b2f", link=self.link)
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((2, 2))
        small = d.focus_hexes()[0]
        self.assertEqual(d.color_link(small), self.link, "the tags come along...")
        self.assertEqual(d.color_icons(small), (), "...but not 25 copies of the icons")
        d.set_paint(small, "#556b2f", link=self.link)
        self.assertEqual(len(d.color_icons(small)), 1, "its own paint shows them")

    def test_saved_with_the_palette(self):
        d = self.d
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "p.hexpalette")
            storage.export_palette(path, d.palette(self.pid), lambda name: None)
            pal, _ = storage.import_palette(path)
            d.set_paint((2, 2), "#556b2f", link=self.link)
            mpath = os.path.join(tmp, "m.hexmap")
            storage.write_map(mpath, d)
            data, _ = storage.read_map(mpath)
        self.assertEqual(pal.swatches[0].icons[0].shape, "ring")
        other = Document([])
        other.load(data)
        self.assertEqual(other.color_icons((2, 2))[0].fill, "#ff0000")

    def test_export_draws_them(self):
        try:
            from hexmap.export import export_png
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        d = self.d
        d.new_map(GridSpec("Rectangle", True, 1, 1))
        d.set_paint((0, 0), "#556b2f", link=self.link)
        d.set_swatch_icons(self.pid, self.sid, [Icon(shape="square", fill="#ff0000",
                                                     outline=None, scale=1.5)])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.png")
            export_png(path, d, 40, False, "Axial")
            img = Image.open(path).convert("RGB")
            self.assertEqual(img.getpixel((img.width // 2, img.height // 2)), (255, 0, 0))


class SwatchEditorTest(unittest.TestCase):
    """7.07: a swatch's color or photo reaches every hex linked to it, on every Level
    and Scale, and each change is one undo step."""

    def setUp(self):
        self.d = d = make_doc()
        self.pid = d.create_palette("Mine")
        self.sid = d.add_swatch(self.pid, "#556b2f", "bog")
        self.link = (self.pid, self.sid)

    def linked(self):
        return [c.paint for _l, _h, c in self.d.all_layer_cells() if c.swatch == self.link]

    def test_color_reaches_linked_hexes_everywhere(self):
        d, link = self.d, self.link
        d.set_paint((1, 1), "#556b2f", link=link)
        d.set_paint((3, 1), "#556b2f")              # the same color, not from the swatch
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((2, 2))
        d.set_paint(d.focus_hexes()[0], "#556b2f", link=link)
        d.scale_up()
        lid = d.add_level("Caves", 1)
        d.set_paint((1, 1), "#556b2f", link=link)
        d.show_level(SURFACE)
        d.update_swatch(self.pid, self.sid, fill="#112233")
        self.assertEqual(self.linked(), ["#112233"] * 3)
        self.assertEqual(d.cells[(1, 1)].swatch, link, "still linked")
        self.assertEqual(d.cells[(3, 1)].paint, "#556b2f", "a hand-picked color stays")
        d.undo()
        self.assertEqual(self.linked(), ["#556b2f"] * 3)
        self.assertEqual(d.swatches_by_link()[link].fill, "#556b2f")
        self.assertIsNotNone(d.level(lid))

    def test_small_hexes_on_screen_follow_their_big_hex(self):
        d, link = self.d, self.link
        d.set_paint((2, 2), "#556b2f", link=link)
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((2, 2))
        small = d.focus_hexes()[0]
        self.assertEqual(d.effective_fill(small), "#556b2f")
        heard = []
        d.listeners.append(heard.append)
        d.update_swatch(self.pid, self.sid, fill="#112233")
        self.assertEqual(d.effective_fill(small), "#112233")
        self.assertTrue(any(ch.tags for ch in heard), "the screen is told to redraw")

    def test_photo_and_merged_drags(self):
        from hexmap.photos import PhotoFill
        d, link = self.d, self.link
        pic = PhotoFill("abc.png", avg="#336699")
        sid = d.add_swatch(self.pid, pic, "rocks")
        d.set_paint((1, 1), pic, link=(self.pid, sid))
        for x in (0.1, 0.2, 0.3):   # a drag: one undo step
            sw = d.swatches_by_link()[(self.pid, sid)]
            d.update_swatch(self.pid, sid, fill=sw.fill.with_changes(x=x), merge_key="drag")
        self.assertEqual(d.cells[(1, 1)].paint.x, 0.3)
        d.undo()
        self.assertEqual(d.cells[(1, 1)].paint.x, 0.0)
        self.assertEqual(d.cells[(1, 1)].swatch, (self.pid, sid))
        d.update_swatch(self.pid, self.sid, name="  peat  ")
        self.assertEqual(d.swatches_by_link()[link].name, "peat")


class PositionPresetTest(unittest.TestCase):
    """7.08: icons saved with their position (8.09: into an icon palette, not presets)."""

    def test_look_only_or_with_position(self):
        d = make_doc()
        [(h, a)] = d.place_icon([(0, 0)], d.palette_icon("p_star"), at=(0.4, -0.3))
        d.update_icons([(h, a)], {"rotation": 45.0, "scale": 1.5})
        icon = d.find_icon(h, a)[1]
        look = d.palette_icon(d.save_icon_to_palette(icon, "Star")[1])
        spot = d.palette_icon(d.save_icon_to_palette(icon, "Corner star", keep_position=True)[1])
        self.assertEqual((look.x, look.y, look.keeps_position), (0.0, 0.0, False))
        self.assertEqual((spot.x, spot.y, spot.keeps_position), (0.4, -0.3, True))
        for p in (look, spot):
            self.assertEqual((p.rotation, p.scale), (45.0, 1.5), "rotation and scale are "
                                                                 "part of every look")
        self.assertEqual(d.history.undo_stack[-1].label, "Save icon to palette with position")
        [(h2, b)] = d.place_icon([(1, 1)], spot)
        placed = d.find_icon(h2, b)[1]
        self.assertEqual((placed.x, placed.y, placed.link), (0.4, -0.3, spot.id))
        self.assertFalse(placed.keeps_position, "placed icons don't carry the mark")
        self.assertNotIn("keep_position", placed.to_dict())
        d.undo()
        d.undo()
        self.assertIsNone(d.palette_icon(spot.id))

    def test_saved_in_the_icon_palettes(self):
        tmp = tempfile.mkdtemp()
        try:
            path = os.path.join(tmp, "icon_palettes.json")
            d = make_doc()
            d.save_icon_to_palette(Icon(shape="ring", x=0.5, y=0.5), "Ring", keep_position=True)
            d.save_icon_to_palette(Icon(shape="ring", x=0.5, y=0.5), "Plain ring")
            storage.IconPaletteFile(path).save(d.global_icon_palettes_for_save())
            with open(path, encoding="utf-8") as f:
                stored = json.load(f)["palettes"][0]["icons"]
            self.assertIs(stored[0]["keep_position"], True)
            self.assertNotIn("keep_position", stored[1])
            [pal], notice, write_back = storage.IconPaletteFile(path).load()
            self.assertEqual([(p.keeps_position, p.x) for p in pal.icons],
                             [(True, 0.5), (False, 0.0)])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class EraseTest(unittest.TestCase):
    """7.09: what each Erase key combination takes off a hex."""

    def setUp(self):
        self.d = d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        self.pid = d.create_palette("Mine")
        self.sid = d.add_swatch(self.pid, "#556b2f", "bog")
        d.set_swatch_tags(self.pid, self.sid, ["t_swamp"])
        d.set_swatch_icons(self.pid, self.sid, [Icon(shape="dot")])

    def full_hex(self, h=(2, 2)):
        """A hex with a bit of everything."""
        d = self.d
        d.set_paint(h, "#556b2f", link=(self.pid, self.sid))
        d.assign_tag([h], "t_village")
        d.place_icon([h], d.palette_icon("p_star"))
        d.set_name([h], "Mire")
        d.set_notes([h], "Smells")
        d.set_attachment([h], "mire.txt")
        d.add_local_field([h], FieldDef("f_depth", "Depth", "number"))
        d.set_field([h], "f_depth", 3)
        d.set_rule_override([h], "t_ocean", "block")
        return h

    def test_click_takes_paint_and_what_its_color_brings(self):
        d = self.d
        h = self.full_hex()
        self.assertIn("t_swamp", d.all_tags(h))
        d.erase(h, (ERASE_PAINT,))
        self.assertIsNone(d.cells[h].paint)
        self.assertNotIn("t_swamp", d.all_tags(h))
        self.assertEqual([i.link for i, _src in d.shown_icons(h)], ["p_star"])
        self.assertEqual(d.hand_tags(h), ["t_village"])

    def test_shift_icons_and_ctrl_tags(self):
        d = self.d
        h = self.full_hex()
        d.set_rules([Rule(name="R", when=Group("and", [Condition("tag", "t_swamp")]),
                          add="t_hazardous")])
        self.assertIn("t_hazardous", d.all_tags(h))
        d.erase(h, (ERASE_ICONS,))
        self.assertEqual(d.cells[h].icons, [])
        # The color's icon stays, over the swamp tag's pattern (11.15).
        self.assertEqual([src for _i, src in d.shown_icons(h)], ["tag", "color"])
        d.erase(h, (ERASE_TAGS,))
        tags = d.all_tags(h)
        self.assertNotIn("t_village", tags)
        self.assertIn("t_swamp", tags, "tags from the color stay")
        self.assertIn("t_hazardous", tags, "the rule still matches")
        self.assertEqual(d.cells[h].name, "Mire")
        d.undo()
        d.undo()
        self.assertEqual(len(d.cells[h].icons), 1)
        self.assertIn("t_village", d.all_tags(h))
        h2 = self.full_hex((4, 2))
        d.erase(h2, (ERASE_ICONS, ERASE_TAGS))
        self.assertEqual((d.cells[h2].icons, d.cells[h2].tags), ([], []))

    def test_alt_keeps_the_details(self):
        d = self.d
        h = self.full_hex()
        d.erase(h, (ERASE_PAINT, ERASE_TAGS, ERASE_ICONS))
        c = d.cells[h]
        self.assertEqual((c.paint, c.tags, c.icons), (None, [], []))
        self.assertEqual((c.name, c.notes, c.attachment, c.fields["f_depth"]),
                         ("Mire", "Smells", "mire.txt", 3))
        self.assertEqual(c.block, ["t_ocean"])

    def test_ctrl_alt_leaves_a_blank_tile(self):
        d = self.d
        h = self.full_hex()
        caves = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        far = ((caves, 0), (2, 2))
        d.add_link((d.sheet.layer, h), far)
        d.cells[h].extra["future"] = 1
        d.erase(h, (ERASE_ALL,))
        self.assertNotIn(h, d.cells, "nothing left: no cell")
        self.assertEqual(d.layers[(caves, 0)].get((2, 2)), None, "the far end lost it too")
        d.undo()
        c = d.cells[h]
        self.assertEqual((c.name, c.paint, len(c.links)), ("Mire", "#556b2f", 1))
        self.assertEqual([link.end for link in d.layers[(caves, 0)][(2, 2)].links],
                         [(d.sheet.layer, h)])

    def test_below_the_top_scale(self):
        d = self.d
        d.set_paint((2, 2), "#556b2f", link=(self.pid, self.sid))
        d.assign_tag([(2, 2)], "t_village")
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((2, 2))
        a, b = d.focus_hexes()[:2]
        self.assertIn("t_village", d.hand_tags(a))
        # Ctrl+click on a hex whose tags all come from its big hex removes them there.
        d.erase(a, (ERASE_TAGS,))
        self.assertEqual(d.hand_tags(a), [])
        self.assertEqual(d.effective_fill(a), "#556b2f", "its paint still follows")
        self.assertNotIn("t_village", d.all_tags(a))
        # Ctrl+Alt: a blank tile that shows nothing of its big hex.
        d.erase(b, (ERASE_ALL,))
        self.assertIsNone(d.fill_info(b)[0])
        self.assertFalse(d.all_tags(b))
        self.assertEqual(sorted(d.cells[b].own), ["paint", "tags"])
        d.inherit_again([a, b])
        self.assertEqual(d.effective_fill(b), "#556b2f")
        self.assertIn("t_village", d.all_tags(a))


class ToolShortcutTest(unittest.TestCase):
    """7.10: a tool's own keys sit in a scope of their own. Stage 9's only ones (the Tag
    Stamp's) went in 10.01, so the scope is tried with a stand-in tool command."""

    def test_tool_keys_come_first_only_for_their_tool(self):
        from unittest import mock
        from hexmap import shortcuts as sc
        self.assertEqual(sc.TOOL_OF, {}, "every command is universal in Stage 10")
        ids = sc.COMMAND_IDS + ("path.next",)
        with mock.patch.object(sc, "COMMAND_IDS", ids), \
                mock.patch.dict(sc.DEFAULTS, {"path.next": ("Shift+w",)}), \
                mock.patch.dict(sc.SOUTHPAW_DEFAULTS, {"path.next": ("Shift+o",)}), \
                mock.patch.dict(sc.TOOL_OF, {"path.next": "path"}):
            s = sc.Shortcuts()
            self.assertEqual(s.lookup("Shift+w", tool="path"), "path.next")
            self.assertEqual(s.lookup("Shift+w"), "tool.path", "S5-4 for other tools")
            self.assertEqual(s.lookup("Alt+w", tool="path"), "view.pan_up")
            self.assertEqual(s.lookup("w", tool="path"), "tool.path")
            # A tool key can repeat another command's key: neither loses it.
            self.assertIsNone(s.assign("path.next", "q"))
            self.assertEqual((s.owner("q"), s.owner("q", "path")), ("tool.erase", "path.next"))
            self.assertEqual(s.lookup("q", tool="path"), "path.next")
            self.assertEqual(s.lookup("q"), "tool.erase")
            again = sc.Shortcuts(s.to_settings())
            self.assertEqual(again.keys("path.next"), ["q"])
            self.assertEqual(again.owner("q"), "tool.erase")


class ReorderTest(unittest.TestCase):
    """7.12: moving a Level or a priority row to any place is one undo step."""

    def test_levels_and_priority(self):
        d = make_doc()
        sky = d.add_level("Sky", 0)
        caves = d.add_level("Caves", 2)
        self.assertEqual([lv.id for lv in d.levels], [sky, SURFACE, caves])
        steps = len(d.history.undo_stack)
        self.assertTrue(d.move_level_to(caves, 0))
        self.assertEqual([lv.id for lv in d.levels], [caves, sky, SURFACE])
        self.assertTrue(d.move_level_to(SURFACE, 0), "the Surface moves like any Level")
        self.assertEqual([lv.id for lv in d.levels], [SURFACE, caves, sky])
        self.assertEqual(len(d.history.undo_stack), steps + 2)
        self.assertFalse(d.move_level_to(SURFACE, 0))
        self.assertFalse(d.move_level_to(sky, 3))
        d.undo()
        self.assertEqual([lv.id for lv in d.levels], [caves, sky, SURFACE])
        for t in ("t_forest", "t_hills", "t_swamp", "t_desert"):
            d.assign_tag([(0, 0)], t)
        order = list(d.priority)
        self.assertTrue(d.move_priority_to(order[0], 3))
        self.assertEqual(d.priority, order[1:4] + [order[0]] + order[4:])
        self.assertFalse(d.move_priority_to(order[0], 3))
        d.undo()
        self.assertEqual(d.priority, order)


class RuleSessionTest(unittest.TestCase):
    """7.13: the rules window's changes wait in one pending step."""

    def setUp(self):
        self.d = d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        d.assign_tag([(2, 2)], "t_forest")
        self.rule = Rule(name="Woods", when=Group("and", [Condition("tag", "t_forest")]),
                         add="t_hazardous")

    def test_no_puts_everything_back(self):
        d = self.d
        steps = len(d.history.undo_stack)
        d.start_rule_session()
        self.assertFalse(d.rule_session_pending())
        with d.in_rule_session():
            tid = d.create_tag("thicket", scope="map")
            d.set_rules([self.rule], label="New rule")
            d.commit()   # a stray commit doesn't end the pending step
        self.assertIn((2, 2), d.auto, "the map shows it at once")
        self.assertTrue(d.rule_session_pending())
        d.set_paint((4, 4), "#123456")   # made meanwhile: its own step, kept
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        d.end_rule_session(False)
        self.assertEqual((d.rules, d.auto), ([], {}))
        self.assertNotIn(tid, d.tags)
        self.assertEqual(d.cells[(4, 4)].paint, "#123456")
        self.assertEqual(len(d.history.undo_stack), steps + 1)

    def test_yes_is_one_undo_step(self):
        d = self.d
        steps = len(d.history.undo_stack)
        d.start_rule_session()
        for name in ("Woods", "Deep woods", "Dark woods"):
            r = self.rule.copy()
            r.name = name
            with d.in_rule_session():
                d.set_rules([r], label="Edit rule")
        d.end_rule_session(True)
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        self.assertEqual(d.history.undo_stack[-1].label, "Edit auto-tag rules")
        self.assertEqual(d.rules[0].name, "Dark woods")
        d.undo()
        self.assertEqual((d.rules, d.auto), ([], {}))
        d.redo()
        self.assertIn((2, 2), d.auto)


class RuleTextTest(unittest.TestCase):
    """7.14: rules as text, and back, without losing anything."""

    def setUp(self):
        from hexmap.rule_text import parse_rule, rule_to_text
        self.d = d = make_doc()
        d.update_tag("t_settlement", fields=[FieldDef("f_pop", "population", "number"),
                                             FieldDef("f_ruler", "ruler", "text")])
        self.to_text = lambda r: rule_to_text(r, d)
        self.parse = lambda text, base=None: parse_rule(text, d, base)

    def round_trip(self, rule):
        text = self.to_text(rule)
        back, errors = self.parse(text, rule)
        self.assertEqual(errors, [], text)
        self.assertEqual(back, rule, text)
        return text

    def test_round_trips(self):
        from hexmap.rules import example_rules
        for r in example_rules():
            self.round_trip(r)
        deep = Rule(name="Deep", when=Group("and", [
            Condition("tag", "t_biome"),
            Group("or", [Condition("tag", "t_forest"),
                         Group("and", [Condition("neighbors", "t_ocean", negate=True,
                                                 quant="atleast", count=3)], negate=True)]),
            Condition("tag", None)]), add=None)
        text = self.round_trip(deep)
        self.assertIn("    NOT ALL OF:\n        at least 3 neighbors don't have water", text)
        self.assertIn("this hex has ?", text)
        for top in (Group("or", [Condition("tag", "t_forest")]),
                    Group("and", [Group("or", [Condition("tag", "t_hills")])]),
                    Group("or", [Condition("tag", "t_hills")], negate=True), Group("and", [])):
            self.round_trip(Rule(name="Top", when=top, add="t_coast"))
        fields = Group("and", [
            Condition("field", field="f_pop", op="gt", value=500),
            Condition("field", field="f_pop", op="lt", value=2.5),
            Condition("field", field="f_ruler", op="eq", value='Queen "Mab"'),
            Condition("field", field="f_ruler", op="ne", value="3"),
            Condition("field", field="f_ruler", op="contains", value=None),
            Condition("field", field="f_pop", op="set"),
            Condition("field", field="f_gone", op="eq", value=True)])
        text = self.round_trip(Rule(name="Fields and spaces", when=fields, add="t_shallow_ocean"))
        self.assertIn('field ruler equals "Queen \\"Mab\\""', text)
        self.assertIn("field @f_gone equals yes", text)
        self.assertIn('THEN add tag "shallow water"', text)
        self.round_trip(Rule(name="Gone", when=Group("and", [Condition("tag", "t_lost")]),
                             add="t_lost2"))

    def test_the_briefs_example_and_capitals(self):
        rule, errors = self.parse("rule Coast\nwhen this hex has biome\nand any NEIGHBOR has "
                                  "water\nAND NOT this hex has water\nThen Add Tag coast\n")
        self.assertEqual(errors, [])
        self.assertEqual(rule.name, "Coast")
        c = rule.when.items
        self.assertEqual([(x.type, x.tag, x.negate) for x in c],
                         [("tag", "t_biome", False), ("neighbors", "t_ocean", False),
                          ("tag", "t_ocean", True)])
        self.assertEqual(rule.add, "t_coast")

    def test_names_shared_by_two_tags_use_paths(self):
        d = self.d
        a = d.create_tag("ruin", parent="t_settlement")
        b = d.create_tag("ruin", parent="t_dungeon")
        r = Rule(name="R", when=Group("and", [Condition("tag", a)]), add=b)
        text = self.round_trip(r)
        self.assertIn('this hex has "settlement > ruin"', text)
        rule, errors = self.parse("RULE R\nWHEN this hex has ruin\nTHEN add tag coast")
        self.assertIn("more than one tag", errors[0][1])

    def test_errors_by_line(self):
        rule, errors = self.parse("RULE x\nWHEN this hex has shallow water\nAND foo bar\n"
                                  "OR this hex has biome\nTHEN add tag nowhere\n")
        self.assertIsNone(rule)
        self.assertEqual([n for n, _m in errors], [2, 3, 4, 5])
        self.assertIn('"shallow water"', errors[0][1])
        self.assertIn("AND or with OR", errors[2][1])
        self.assertIn("nowhere", errors[3][1])
        self.assertEqual(self.parse("RULE x\nWHEN this hex has biome\n")[1][0][0], 2)
        self.assertEqual(self.parse("WHEN x")[1][0][1], "Start with RULE and the rule's name.")

    def test_builder_fit_and_extras(self):
        from hexmap.rule_text import fits_builder
        flat = Rule(name="F", when=Group("and", [Group("or", [Condition("tag", "t_hills")])]))
        deep = Rule(name="D", when=Group("and", [Group("or", [Group("and", [])])]))
        self.assertTrue(fits_builder(flat))
        self.assertFalse(fits_builder(deep))
        flat.when.items[0].items[0].extra = {"future": 1}
        back, _e = self.parse(self.to_text(flat), flat)
        self.assertEqual(back.when.items[0].items[0].extra, {"future": 1})


class TestHexNameTest(unittest.TestCase):
    """7.15: a placeholder for a made-up hex with just the tags ticked."""

    def test_resolve_for_a_tag_list(self):
        from hexmap.naming import Template
        d = make_doc()
        tpl = Template("{biome:3}|{biome:2} lands", True)
        self.assertEqual(d.resolve_template(tpl, None, tags=["t_hills"])[0], "Hills lands")
        self.assertEqual(d.resolve_template(tpl, None, tags=["t_shallow_ocean"])[0],
                         "Shallow Water")
        self.assertEqual(d.resolve_template(tpl, None, tags=[])[0], "Hex")


class LevelStackTest(unittest.TestCase):
    """7.16: each Level's eye and opacity, and G's "Show other Levels"."""

    def three(self):
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        cave = d.add_level("Caves", 1)
        sky = d.add_level("Sky", 0)
        d.show_level(SURFACE)
        d.mark_saved()
        return d, sky, cave

    def test_defaults_and_the_stack(self):
        d, sky, cave = self.three()
        # Every Level starts hidden at 50%, and draws at 100% while you work on it.
        self.assertEqual([(v.shown, v.opacity, v.work_opacity)
                          for v in map(d.view_of, (sky, SURFACE, cave))], [(False, 50, 100)] * 3)
        # The stack lists every Level, bottom first; None: not drawn (7.17 looks down
        # through those).
        self.assertEqual(d.stack(), [(cave, None), (SURFACE, 1.0), (sky, None)])
        d.set_level_view(sky, shown=True, opacity=40)
        d.set_level_view(cave, shown=True)
        d.set_level_view(SURFACE, work_opacity=80)
        self.assertEqual(d.stack(), [(cave, 0.5), (SURFACE, 0.8), (sky, 0.4)])
        d.set_level_view(sky, opacity=0)   # 0% draws nothing
        self.assertEqual(d.stack(), [(cave, 0.5), (SURFACE, 0.8), (sky, None)])
        d.show_level(cave)   # the working Level is always drawn, eye or not
        d.set_level_view(cave, shown=False)
        self.assertEqual(d.stack(), [(cave, 1.0), (SURFACE, None), (sky, None)])
        self.assertEqual(d.set_level_view(cave, opacity=150), True)
        self.assertEqual(d.view_of(cave).opacity, 100)

    def test_not_an_edit(self):
        d, sky, cave = self.three()
        undo = d.next_undo()
        d.set_level_view(sky, shown=True, opacity=30)
        self.assertFalse(d.dirty)
        self.assertIs(d.next_undo(), undo)
        # Undoing a Level edit leaves the eyes as they are.
        d.rename_level(sky, "Clouds")
        d.set_level_view(sky, shown=False)
        d.undo()
        self.assertEqual(d.level(sky).name, "Sky")
        self.assertFalse(d.view_of(sky).shown)

    def test_saved_with_the_map(self):
        d, sky, cave = self.three()
        d.set_level_view(sky, shown=True, opacity=30)
        d.set_level_view(SURFACE, work_opacity=75)
        path = os.path.join(tempfile.mkdtemp(), "stack.hexmap")
        storage.write_map(path, d)
        entries = {e["name"]: e for e in storage.map_to_dict(d)["levels"]}
        self.assertEqual((entries["Sky"]["shown"], entries["Sky"]["opacity"]), (True, 30))
        self.assertEqual(entries["Surface"]["work_opacity"], 75)
        self.assertNotIn("shown", entries["Caves"])   # defaults are left out
        data, _ = storage.read_map(path)
        d2 = make_doc()
        d2.load(data)
        self.assertEqual(d2.view_of(sky).opacity, 30)
        self.assertTrue(d2.view_of(sky).shown)
        self.assertEqual(d2.view_of(SURFACE).work_opacity, 75)
        self.assertEqual(d2.level(sky).extra, {})   # not mistaken for a newer version's keys
        # A one-Level map is written as before, unless its view changed.
        d3 = make_doc()
        d3.new_map(GridSpec("Rectangle", True, 4, 4))
        self.assertNotIn("levels", storage.map_to_dict(d3))
        d3.set_level_view(SURFACE, work_opacity=60)
        self.assertEqual(storage.map_to_dict(d3)["levels"][0]["work_opacity"], 60)

    def test_show_other_levels(self):
        d, sky, cave = self.three()
        # None shown: G shows the Level just below the working one.
        self.assertEqual(d.toggle_other_levels(), ("next", [cave]))
        d.set_level_view(sky, shown=True)
        self.assertEqual(d.toggle_other_levels(), ("hidden", [sky, cave]))
        self.assertEqual(d.others_shown(), [])
        self.assertEqual(d.toggle_other_levels(), ("back", [sky, cave]))
        self.assertEqual(d.others_shown(), [sky, cave])
        d.toggle_other_levels()
        d.set_level_view(sky, opacity=20)   # an opacity change keeps G's memory
        d.show_level(cave)
        self.assertEqual(d.toggle_other_levels(), ("back", [sky]))   # the Caves are working
        d.toggle_other_levels()
        d.set_level_view(SURFACE, shown=True)   # an eye opened by hand starts afresh
        self.assertEqual(d.toggle_other_levels(), ("hidden", [SURFACE]))
        d2 = make_doc()
        self.assertEqual(d2.toggle_other_levels(), ("alone", []))


class AirVoidTest(unittest.TestCase):
    """7.17: Air and Void, two special paints that belong to no palette."""

    def test_they_are_paint(self):
        from hexmap.photos import AIR, VOID
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        self.assertTrue(d.set_paint((1, 1), AIR))
        d.set_paint((2, 1), VOID)
        self.assertEqual((d.cells[(1, 1)].paint, d.cells[(1, 1)].swatch), (AIR, None))
        self.assertEqual(d.cells[(1, 1)].to_dict((1, 1))["paint"], {"type": "air"})
        self.assertEqual(d.cells[(2, 1)].to_dict((2, 1))["paint"], {"type": "void"})
        d.erase((2, 1), (ERASE_PAINT,))
        self.assertNotIn((2, 1), d.cells)
        # Fill spreads them, and fills over them.
        d.set_paint((4, 4), "#ff0000")
        painted = d.flood_fill((5, 5), VOID)
        self.assertNotIn((4, 4), painted)
        self.assertEqual(d.effective_fill((5, 5)), VOID)
        self.assertEqual(len(d.flood_fill((5, 5), AIR)), len(painted))
        # Small hexes take them from their big hex.
        three_scales(d)   # new maps have one Scale (7.20)
        d.dive((1, 1))
        self.assertEqual(d.effective_fill(d.focus_hexes()[0]), AIR)
        d.scale_up()
        # Saved and opened again.
        path = os.path.join(tempfile.mkdtemp(), "air.hexmap")
        storage.write_map(path, d)
        data, _ = storage.read_map(path)
        d2 = make_doc()
        d2.load(data)
        self.assertEqual(d2.cells[(1, 1)].paint, AIR)
        self.assertEqual(d2.cells[(5, 5)].paint, AIR)

    def test_no_palette_holds_them(self):
        from hexmap.palettes import SPECIAL_SWATCHES, Swatch
        from hexmap.photos import AIR, VOID
        from hexmap.model import TagError
        d = make_doc()
        self.assertEqual([(sw.fill, sw.name) for sw in SPECIAL_SWATCHES],
                         [(AIR, "Air"), (VOID, "Void")])
        pid = d.create_palette("Mine")
        with self.assertRaises(TagError):
            d.add_swatch(pid, AIR)
        self.assertIsNone(Swatch.from_dict({"fill": {"type": "air"}}))

    def test_other_levels_fills_name_them(self):
        from hexmap.photos import AIR, VOID
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        d.set_paint((1, 1), AIR)
        d.set_paint((2, 1), VOID)
        d.set_paint((3, 1), "#123456")
        d.add_level("Caves", 1)
        self.assertEqual(d.level_fills(SURFACE), {(1, 1): AIR, (2, 1): VOID, (3, 1): "#123456"})

    def test_png_export_leaves_them_see_through(self):
        from hexmap import deps
        if not deps.pillow_available():
            self.skipTest("Pillow is not installed")
        from PIL import Image
        from hexmap.export import export_png
        from hexmap.hexmath import grid_bounds, hex_to_pixel
        from hexmap.photos import AIR, VOID
        d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 6, 4))
        d.set_paint((2, 1), "#ff0000")
        out = tempfile.mkdtemp()
        export_png(os.path.join(out, "plain.png"), d, 20, False, "Axial")
        with Image.open(os.path.join(out, "plain.png")) as img:
            self.assertEqual(img.mode, "RGB")
        d.set_paint((1, 1), AIR)
        d.set_paint((3, 2), VOID)
        export_png(os.path.join(out, "holes.png"), d, 20, False, "Axial")
        with Image.open(os.path.join(out, "holes.png")) as f:
            img = f.copy()
        self.assertEqual(img.mode, "RGBA")
        bx0, by0, _x1, _y1 = grid_bounds(d.grid_order, 1.0, True)

        def pixel(h):
            x, y = hex_to_pixel(h[0], h[1], 20, True)
            return img.getpixel((int(x - bx0 * 20 + 24), int(y - by0 * 20 + 24)))
        self.assertEqual(pixel((1, 1))[3], 0)
        self.assertEqual(pixel((3, 2))[3], 0)
        self.assertEqual(pixel((2, 1)), (255, 0, 0, 255))


class LinkMarkerTest(unittest.TestCase):
    """7.18: links on the same Level, one-way links, and markers."""

    def setUp(self):
        d = self.d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        self.caves = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        d._random.seed(7)

    def end(self, h, lid=SURFACE, scale=0):
        return ((lid, scale), h)

    def test_same_level_and_one_way(self):
        from hexmap.model import LINK_BOTH, LINK_IN, LINK_OUT, TagError
        d = self.d
        a, b = self.end((1, 1)), self.end((4, 3))
        self.assertTrue(d.add_link(a, b, one_way=True))
        la, lb = d.link_between(a, b), d.link_between(b, a)
        self.assertEqual((la.way, lb.way), (LINK_OUT, LINK_IN))
        self.assertTrue(la.can_go)
        self.assertFalse(lb.can_go)
        self.assertEqual((la.shape, la.color), (lb.shape, lb.color), "both ends match")
        self.assertEqual(la.shape, "circle")
        self.assertFalse(d.add_link(b, a), "linked already, either way")
        with self.assertRaises(TagError):
            d.add_link(a, a)
        with self.assertRaises(TagError):
            d.add_link(a, self.end((0, 0), scale=1))
        # Removing from the incoming end takes it off both hexes.
        d.remove_link(b, a)
        self.assertEqual((d.links((1, 1)), d.links((4, 3))), ([], []))
        d.undo()
        self.assertEqual(d.link_between(b, a).way, LINK_IN)
        d.add_link(a, self.end((2, 2), self.caves))
        self.assertEqual(d.link_between(a, self.end((2, 2), self.caves)).way, LINK_BOTH)

    def test_saved_with_both_ends(self):
        d = self.d
        a, b = self.end((1, 1)), self.end((2, 2), self.caves)
        d.add_link(a, b, one_way=True)
        saved = d.cells[(1, 1)].to_dict((1, 1))["links"][0]
        self.assertEqual(saved["way"], "out")
        self.assertEqual(set(saved["marker"]), {"shape", "color"})
        path = os.path.join(tempfile.mkdtemp(), "links.hexmap")
        storage.write_map(path, d)
        data, _ = storage.read_map(path)
        d2 = make_doc()
        d2.load(data)
        self.assertEqual(d2.link_between(b, a), d.link_between(b, a))
        # A link from before 7.18 has no marker; keys from newer versions ride along.
        from hexmap.model import Link
        old = Link.from_dict({"level": SURFACE, "q": 1, "r": 2, "future": [1]})
        self.assertIsNone(old.shape)
        self.assertEqual(old.to_dict(), {"level": SURFACE, "q": 1, "r": 2, "future": [1]})

    def test_erase_and_delete_take_every_link(self):
        d = self.d
        a, b, c = self.end((1, 1)), self.end((3, 3)), self.end((2, 2), self.caves)
        d.add_link(a, b, one_way=True)
        d.add_link(c, b, one_way=True)
        d.erase((3, 3), (ERASE_ALL,))   # incoming ones too, from both ends
        self.assertEqual(d.links((1, 1)), [])
        self.assertEqual(d.layers[(self.caves, 0)].get((2, 2)), None)
        d.undo()
        d.delete_level(self.caves)   # links into it, one-way included
        self.assertEqual([link.end for link in d.links((3, 3))], [a])

    def test_markers(self):
        import colorsys
        d = self.d
        hues = []
        for i in range(3):
            d.add_link(self.end((0, i)), self.end((5, i)))
            color = d.link_between(self.end((0, i)), self.end((5, i))).color
            hues.append(colorsys.rgb_to_hsv(*(int(color[k:k + 2], 16) / 255.0
                                              for k in (1, 3, 5)))[0])
        gap = min(min(abs(x - y), 1 - abs(x - y)) for i, x in enumerate(hues)
                  for y in hues[i + 1:])
        self.assertGreater(gap, 0.2, "new hues stay far from the ones on the map")
        # The default marker without random hues.
        d.link_marker = {"shape": "star", "color": "#ff00ff", "random": False}
        a, b = self.end((1, 4)), self.end((2, 4))
        d.add_link(a, b)
        self.assertEqual((d.link_between(b, a).shape, d.link_between(b, a).color),
                         ("star", "#ff00ff"))
        # Changing a link's marker changes both ends, as one undo step.
        d.set_link_marker(b, a, "diamond", "#00ff00")
        self.assertEqual(d.link_between(a, b).shape, "diamond")
        self.assertEqual(d.next_undo().label, "Portal marker")
        d.undo()
        self.assertEqual(d.link_between(a, b).color, "#ff00ff")


class LargerScaleTest(unittest.TestCase):
    """7.20: one Scale to start, and Scales added above it as well as below."""

    def setUp(self):
        d = self.d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 12, 10))

    def test_one_scale_to_start(self):
        d = self.d
        self.assertEqual([sc.name for sc in d.scales], ["Base"])
        self.assertEqual((d.top_scale, d.bottom_scale, d.base), (0, 0, 0))
        from hexmap.model import TagError
        for end in ("top", "bottom"):
            with self.assertRaises(TagError):
                d.remove_scale(end)
        self.assertIsNone(d.dive((2, 2)))
        self.assertIsNone(d.scale_up())

    def test_adding_a_larger_scale_moves_nothing(self):
        d = self.d
        d.set_paint((2, 2), "#ff0000")
        d.assign_tag([(3, 3)], "t_forest")
        d.set_name([(4, 4)], "Just a name")
        before = {h: c.to_dict(h) for h, c in d.cells.items()}
        self.assertEqual(d.add_larger_scale("Kingdom", 5), -1)
        self.assertEqual([sc.name for sc in d.scales], ["Kingdom", "Base"])
        self.assertEqual([sc.across for sc in d.scales], [None, 5])
        self.assertEqual((d.top_scale, d.base, d.sheet.key), (-1, 1, (SURFACE, 0)))
        self.assertEqual(set(d.cells), set(before), "no hex moved")
        # Painted or tagged hexes keep what they have as their own; the others follow.
        self.assertEqual(d.cells[(2, 2)].own, ["paint", "tags"])
        self.assertEqual(d.cells[(3, 3)].own, ["paint", "tags"])
        self.assertEqual(d.cells[(4, 4)].own, [])
        # The Kingdom's big hexes cover every Base hex; there are fewer of them.
        big = d._larger_grid(-1)[1]
        self.assertTrue(all(d.owner(0, h) in big for h in d.grid_order))
        self.assertLess(len(big), len(d.grid_order))
        # Painting a Kingdom hex: Base hexes in it show its paint until they have their own.
        k = d.owner(0, (4, 4))
        d.show_sheet((SURFACE, -1))
        self.assertEqual(d.grid_set, big)
        self.assertEqual(d.focus_hexes(), d.grid_order, "shown whole")
        self.assertEqual(d.context_hexes(), set())
        d.set_paint(k, "#00ff00")
        d.assign_tag([k], "t_desert")
        self.assertEqual(d.dive(k), (SURFACE, 0))
        self.assertEqual(d.effective_fill((4, 4)), "#00ff00")
        self.assertIn("t_desert", d.hand_tags((4, 4)))
        self.assertEqual(d.tag_state((4, 4), "t_desert"), "inherited")
        self.assertEqual(d.source_label(d.fill_info((4, 4))[1]), "from its Kingdom hex")
        for h in [(2, 2), (3, 3)]:
            if d.owner(0, h) == k:
                self.assertNotIn("t_desert", d.hand_tags(h))
        # Undo takes the Scale away again, with the own flags.
        for _ in range(2):
            d.undo()
        self.assertEqual(d.sheet.key, (SURFACE, -1))
        d.undo()
        self.assertEqual(([sc.name for sc in d.scales], d.base), (["Base"], 0))
        self.assertEqual(d.sheet.key, (SURFACE, 0))
        self.assertEqual(d.cells[(2, 2)].own, [])

    def test_going_up_and_down(self):
        d = self.d
        d.add_larger_scale("Region", 4)
        d.add_larger_scale("World", 3)
        d.add_scale("Local", 5)
        self.assertEqual((d.top_scale, d.bottom_scale), (-2, 1))
        self.assertEqual(d.breadcrumb(), [(-2, None), (-1, None), (0, None)])
        self.assertEqual(d.scale_up(), None)
        self.assertEqual(d.sheet.key, (SURFACE, -1))
        d.scale_up()
        self.assertEqual(d.sheet.key, (SURFACE, -2))
        self.assertIsNone(d.scale_up(), "the top")
        w = d.grid_order[0]
        self.assertEqual(d.dive(w), (SURFACE, -1))
        d.show_sheet((SURFACE, 0))
        self.assertEqual(d.dive((5, 5)), (SURFACE, 1, (5, 5)))
        self.assertEqual(d.breadcrumb(), [(-2, None), (-1, None), (0, None), (1, (5, 5))])
        self.assertEqual(d.scale_up(), (5, 5))
        self.assertEqual(d.sheet.key, (SURFACE, 0))
        self.assertEqual(len(d.small_hexes(-2, w, 0)), 9 * 16)
        self.assertEqual(d.owner(-1, d.owner(0, d.centre_hex(-2, w))), w)

    def test_removing_at_either_end(self):
        d = self.d
        d.add_larger_scale("Kingdom", 5)
        d.add_scale("Local", 5)
        k = d.owner(0, (3, 3))
        d.show_sheet((SURFACE, -1))
        d.set_paint(k, "#123456")
        d.add_link(((SURFACE, -1), k), ((SURFACE, -1), d.owner(0, (9, 8))))
        self.assertEqual(d.sheet_key_for((SURFACE, -1), k), (SURFACE, -1))
        d.show_sheet((SURFACE, 0))
        d.remove_scale("top")
        self.assertEqual(([sc.name for sc in d.scales], d.base), (["Base", "Local"], 0))
        self.assertIsNone(d.scales[0].across)
        self.assertEqual(d.layers.get((SURFACE, -1)), {})
        d.undo()
        self.assertEqual(d.layers[(SURFACE, -1)][k].paint, "#123456")
        d.remove_scale("bottom")
        self.assertEqual([sc.name for sc in d.scales], ["Kingdom", "Base"])

    def test_sizes_change_only_while_nothing_changes_hands(self):
        from hexmap.model import TagError
        d = self.d
        d.add_larger_scale("Kingdom", 5)
        d.set_paint((2, 2), "#ff0000")   # Base hexes don't stop it: they stay put
        self.assertTrue(d.set_across(0, 4))
        self.assertFalse(d.set_across(-1, 3), "the top Scale has no size")
        d.show_sheet((SURFACE, -1))
        d.set_paint(d.grid_order[0], "#00ff00")
        with self.assertRaises(TagError):
            d.set_across(0, 6)

    def test_saved_and_opened_again(self):
        d = self.d
        d.add_larger_scale("Kingdom", 5)
        d.show_sheet((SURFACE, -1))
        k = d.grid_order[3]
        d.set_paint(k, "#abcdef")
        raw = storage.map_to_dict(d)
        self.assertEqual(raw["base_scale"], 1)
        self.assertEqual([sc["name"] for sc in raw["scales"]], ["Kingdom", "Base"])
        sheets = raw["levels"][0]["sheets"]
        self.assertEqual(sheets[0]["scale"], -1)
        path = os.path.join(tempfile.mkdtemp(), "kingdom.hexmap")
        storage.write_map(path, d)
        data, _ = storage.read_map(path)
        d2 = make_doc()
        d2.load(data)
        self.assertEqual((d2.base, d2.top_scale), (1, -1))
        self.assertEqual(d2.layers[(SURFACE, -1)][k].paint, "#abcdef")
        # A new map's one Scale is written too, so it doesn't open with Stage 6's three.
        d3 = make_doc()
        d3.new_map(GridSpec("Rectangle", True, 4, 4))
        self.assertEqual(storage.map_to_dict(d3)["scales"], [{"name": "Base"}])
        self.assertNotIn("base_scale", storage.map_to_dict(d3))

    def test_painting_near_a_larger_scales_edge_grows_the_grid(self):
        d = self.d
        d.add_larger_scale("Kingdom", 5)
        d.show_sheet((SURFACE, -1))
        before = (d.grid.columns, d.grid.rows, len(d.grid_order))
        edge = d.grid_order[0]
        d.begin("Paint")
        d.set_paint(edge, "#ff0000")
        self.assertEqual(d.expand_near(edge, 200), "grew")
        d.commit()
        self.assertGreater(len(d.grid_order), before[2], "the Kingdom gained big hexes")
        self.assertGreater(d.grid.columns * d.grid.rows, before[0] * before[1])
        base = set(d.grid.hexes())
        for h in d.small_hexes(-1, edge):
            self.assertIn(h, base)
        d.undo()
        self.assertEqual((d.grid.columns, d.grid.rows), before[:2])

    def test_orientation_flip_keeps_big_hexes_over_their_place(self):
        d = self.d
        d.add_larger_scale("Kingdom", 5)
        d.show_sheet((SURFACE, -1))
        k = d.owner(0, (4, 4))
        d.set_paint(k, "#ff0000")
        d.show_sheet((SURFACE, 0))
        centre = d.centre_hex(-1, k)
        remap = d.set_grid(GridSpec("Rectangle", False, 12, 10))
        moved = d.owner(0, remap(centre))
        self.assertEqual(d.layers[(SURFACE, -1)][moved].paint, "#ff0000")


class SharedRowsTest(unittest.TestCase):
    """7.21: the "shared rows" fit."""

    def setUp(self):
        d = self.d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 16, 12))

    def test_the_mapping_both_ways(self):
        from hexmap.hexmath import (SQRT3, hex_distance, hex_range, hex_to_pixel,
                                    shared_big_frac, shared_centre, shared_owners,
                                    shared_patch)
        for pointy in (True, False):
            for r in range(1, 13):
                for big in [(0, 0), (1, 0), (0, 1), (-2, 3), (4, -1)]:
                    c = shared_centre(big, r, pointy)
                    # The big hex's centre lies over its centre hex: the big Scale is
                    # turned 30 degrees and SQRT3 * R small hexes in size.
                    x1, y1 = hex_to_pixel(c[0], c[1], 1.0, pointy)
                    x2, y2 = hex_to_pixel(big[0], big[1], SQRT3 * r, not pointy)
                    self.assertAlmostEqual(x1, x2)
                    self.assertAlmostEqual(y1, y2)
                    fq, fr = shared_big_frac(c, r, pointy)
                    self.assertAlmostEqual(fq, big[0])
                    self.assertAlmostEqual(fr, big[1])
                # Neighbouring centres are 2R apart, on the lattice (2R, -R), (R, R).
                self.assertEqual(hex_distance(shared_centre((1, 0), r, pointy), (0, 0)), 2 * r)
                self.assertIn(shared_centre((1, 0), r, pointy), [(2 * r, -r), (r, r)])
                # A small hex belongs to every big hex within R steps, and to no other.
                for h in hex_range((0, 0), 3 * r):
                    owners = shared_owners(h, r, pointy)
                    near = [b for b in hex_range(owners[0], 2)
                            if hex_distance(shared_centre(b, r, pointy), h) <= r]
                    self.assertEqual(set(owners), set(near))
                    self.assertIn(h, shared_patch(owners[0], r, pointy))
        # At 5 across: 19 small hexes, 7 of the big hex's own and 12 shared, the six
        # corners with three big hexes.
        patch = shared_patch((0, 0), 2, True)
        counts = sorted(len(shared_owners(h, 2, True)) for h in patch)
        self.assertEqual(len(patch), 19)
        self.assertEqual(counts, [1] * 7 + [2] * 6 + [3] * 6)

    def test_pieces_fill_the_hex(self):
        from hexmap.hexmath import (_polygon_area, corner_offsets, hex_to_pixel,
                                    shared_centre, shared_owners, wedge_shapes)
        whole = abs(_polygon_area(corner_offsets(1.0, True)))
        for h in [(2, 0), (2, -1), (1, 1)]:
            owners = shared_owners(h, 2, True)
            hx, hy = hex_to_pixel(h[0], h[1], 1.0, True)
            offsets = []
            for b in owners:
                x, y = hex_to_pixel(*shared_centre(b, 2, True), 1.0, True)
                offsets.append((x - hx, y - hy))
            pieces = wedge_shapes(offsets, 2, True)
            self.assertEqual(len(pieces), len(owners))
            self.assertAlmostEqual(sum(abs(_polygon_area(p)) for p in pieces), whole)

    def shared_pair(self):
        """A Kingdom over the base with shared rows; two neighbouring Kingdom hexes
        and the base hexes they share."""
        from hexmap.hexmath import hex_neighbors
        from hexmap.sheets import FIT_SHARED
        d = self.d
        self.assertEqual(d.add_larger_scale("Kingdom", 5, FIT_SHARED), -1)
        b1 = d.owner(0, (7, 6))
        b2 = next(b for b in hex_neighbors(b1) if b in d._larger_grid(-1)[1])
        shared = [h for h in d.patch(0, b1) if b2 in d.owners(0, h)]
        return b1, b2, shared

    def test_a_larger_scale_turns_and_covers_the_grid(self):
        from hexmap.sheets import FIT_SHARED
        d = self.d
        self.shared_pair()
        self.assertEqual(d.scale_of(0).fit, FIT_SHARED)
        self.assertEqual(d.scale_of(0).across, 5)
        self.assertTrue(d.pointy)
        self.assertFalse(d.scale_pointy(-1), "pointy-top hexes sit in flat-top big hexes")
        big = d._larger_grid(-1)[1]
        for h in d.grid_order:
            self.assertTrue(set(d.owners(0, h)) <= big)
        d.show_sheet((SURFACE, -1))
        self.assertFalse(d.pointy)

    def test_shared_hexes_take_what_all_their_big_hexes_show(self):
        d = self.d
        b1, b2, shared = self.shared_pair()
        self.assertEqual(len(shared), 3, "an edge: two corners and one between")
        d.show_sheet((SURFACE, -1))
        d.set_paint(b1, "#ff0000")
        d.set_paint(b2, "#0000ff")
        d.assign_tag([b1, b2], "t_forest")
        d.assign_tag([b1], "t_ocean")
        d.show_sheet((SURFACE, 0))
        middle = next(h for h in shared if len(d.owners_on_map(0, h)) == 2)
        # Forest and forest gives forest; ocean on one side only gives nothing.
        self.assertEqual(list(d.hand_tags(middle)), ["t_forest"])
        own = next(h for h in d.patch(0, b1) if len(d.owners(0, h)) == 1)
        self.assertEqual(set(d.hand_tags(own)), {"t_forest", "t_ocean"})
        # Different paints: drawn in pieces, one per big hex.
        pieces = d.wedges(middle)
        self.assertEqual(sorted(p for _c, p in pieces), ["#0000ff", "#ff0000"])
        self.assertEqual(len(d.wedge_shapes(middle)), 2)
        self.assertIsNone(d.wedges(own))
        self.assertEqual(d.shared_note(middle), "Shared by 2 Kingdom hexes")
        self.assertEqual(d.shared_note(own), "")
        self.assertEqual(d.source_label("inherited", middle), "from its Kingdom hexes")
        # Paint of its own: one hex again.
        d.set_paint(middle, "#00ff00")
        self.assertIsNone(d.wedges(middle))
        # The same paint on both: no pieces.
        d.show_sheet((SURFACE, -1))
        d.set_paint(b2, "#ff0000")
        d.show_sheet((SURFACE, 0))
        corner = next(h for h in shared if h != middle)
        if len(d.owners_on_map(0, corner)) == 2:
            self.assertIsNone(d.wedges(corner))

    def test_color_tags_of_a_split_hex(self):
        d = self.d
        b1, b2, shared = self.shared_pair()
        pid = d.create_palette("Mine")
        red = d.add_swatch(pid, "#aa0000", "red wood")
        blue = d.add_swatch(pid, "#0000aa", "blue wood")
        d.set_swatch_tags(pid, red, ["t_forest", "t_hills"])
        d.set_swatch_tags(pid, blue, ["t_forest"])
        d.show_sheet((SURFACE, -1))
        d.set_paint(b1, "#aa0000", link=(pid, red))
        d.set_paint(b2, "#0000aa", link=(pid, blue))
        d.show_sheet((SURFACE, 0))
        middle = next(h for h in shared if len(d.owners_on_map(0, h)) == 2)
        self.assertEqual(list(d.color_tags(middle)), ["t_forest"], "the tags both give")
        own = next(h for h in d.patch(0, b1) if len(d.owners(0, h)) == 1)
        self.assertEqual(list(d.color_tags(own)), ["t_forest", "t_hills"])

    def test_a_shared_hex_is_one_hex_below(self):
        from hexmap.hexmath import hex_neighbors
        from hexmap.sheets import FIT_SHARED
        d = self.d
        self.assertEqual(d.add_scale("Street", 5, FIT_SHARED), 1)
        a = (7, 6)
        b = hex_neighbors(a)[0]
        d.dive(a)
        self.assertFalse(d.pointy, "flat-top Street hexes in pointy-top Base hexes")
        self.assertEqual(len(d.focus_hexes()), 19, "the whole patch, shared hexes included")
        h = next(x for x in d.focus_hexes() if b in d.owners(1, x))
        d.set_paint(h, "#123456")
        d.show_sheet((SURFACE, 0))
        d.dive(b)
        self.assertIn(h, d.focus_hexes())
        self.assertEqual(d.effective_fill(h), "#123456", "painted once, shown from both")
        n = len(d.owners_on_map(1, h))
        self.assertGreaterEqual(n, 2)
        self.assertEqual(d.shared_note(h), f"Shared by {n} Base hexes")

    def test_a_hex_inside_a_split_hex_takes_its_part(self):
        from hexmap.sheets import FIT_ONE
        d = self.d
        b1, b2, shared = self.shared_pair()
        d.show_sheet((SURFACE, -1))
        d.set_paint(b1, "#ff0000")
        d.set_paint(b2, "#0000ff")
        d.show_sheet((SURFACE, 0))
        middle = next(h for h in shared if len(d.owners_on_map(0, h)) == 2)
        d.add_scale("Street", 5, FIT_ONE)
        d.dive(middle)
        x0, y0 = d.hex_point(-1, b1)
        x1, y1 = d.hex_point(-1, b2)
        for h in d.focus_hexes():
            x, y = d.hex_point(1, h)
            near_b1 = (x - x0) ** 2 + (y - y0) ** 2 < (x - x1) ** 2 + (y - y1) ** 2
            self.assertEqual(d.effective_fill(h), "#ff0000" if near_b1 else "#0000ff")
        self.assertIsNone(d.wedges(next(iter(d.focus_hexes()))))

    def test_sizes_fits_and_their_rule(self):
        from hexmap.model import TagError
        from hexmap.sheets import FIT_ONE, FIT_SHARED
        d = self.d
        with self.assertRaises(TagError):
            d.add_scale("Street", 4, FIT_SHARED)
        d.add_scale("Street", 5, FIT_ONE)
        self.assertTrue(d.set_across(1, 7, FIT_SHARED))
        self.assertEqual((d.scale_of(1).across, d.fit_of(1)), (7, FIT_SHARED))
        with self.assertRaises(TagError):
            d.set_across(1, 6)
        d.dive((3, 3))
        d.set_paint(sorted(d.focus_hexes())[0], "#ff0000")
        with self.assertRaises(TagError):   # a Street hex would change hands
            d.set_across(1, 5, FIT_ONE)
        d.undo()
        d.undo()
        self.assertEqual((d.scale_of(1).across, d.fit_of(1)), (5, FIT_ONE))

    def test_saved_and_opened(self):
        from hexmap.sheets import FIT_ONE, FIT_SHARED, Scale
        d = self.d
        self.shared_pair()
        d.add_scale("Street", 3, FIT_SHARED)
        data = storage.map_to_dict(d)
        self.assertEqual([s.get("fit") for s in data["scales"]], [None, "shared", "shared"])
        e = make_doc()
        e.load(storage.dict_to_mapdata(json.loads(json.dumps(data))))
        self.assertEqual([(s.across, s.fit) for s in e.scales],
                         [(None, FIT_ONE), (5, FIT_SHARED), (3, FIT_SHARED)])
        # Scales from before 7.21 are One owner; an even shared size gets the next odd.
        self.assertEqual(Scale.from_dict({"name": "Region", "across": 5}).fit, FIT_ONE)
        self.assertEqual(Scale.from_dict({"name": "R", "across": 4, "fit": "shared"}).across, 5)

    def test_flipping_keeps_every_hex(self):
        from hexmap.sheets import FIT_SHARED
        d = self.d
        d.add_larger_scale("Kingdom", 5, FIT_SHARED)
        d.add_scale("Street", 5, FIT_SHARED)
        d.show_sheet((SURFACE, -1))
        for h in d.grid_order:
            d.set_paint(h, "#123456")
        kingdom = len(d.layers[(SURFACE, -1)])
        d.show_sheet((SURFACE, 0))
        d.dive((7, 6))
        for h in d.grid_order:   # (7, 6)'s own Street hexes get a color of their own
            d.set_paint(h, "#111111" if d.owner(1, h) == (7, 6) else "#654321")
        street = len(d.layers[(SURFACE, 1)])
        d.show_sheet((SURFACE, 0))
        d.set_paint((7, 6), "#abcdef")
        d.set_grid(GridSpec("Rectangle", False, 16, 12))
        self.assertTrue(d.scale_pointy(-1))
        self.assertEqual(len(d.layers[(SURFACE, -1)]), kingdom, "no Kingdom hex lost")
        self.assertEqual(len(d.layers[(SURFACE, 1)]), street, "no Street hex lost")
        # The Street hexes of (7, 6) are still in it, wherever it went.
        moved = next(h for h, c in d.layers[(SURFACE, 0)].items() if c.paint == "#abcdef")
        mine = {h for h, c in d.layers[(SURFACE, 1)].items() if c.paint == "#111111"}
        self.assertTrue(mine)
        self.assertTrue(mine <= set(d.patch(1, moved)))



class HideAroundTest(unittest.TestCase):
    """7.22: diving shows only the big hex dived into."""

    def setUp(self):
        d = self.d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 12, 10))
        d.add_scale("Street", 5)
        d.dive((5, 5))

    def test_only_the_big_hex_is_shown(self):
        d = self.d
        self.assertTrue(d.hide_around)
        self.assertEqual(d.view_set, set(d.focus_hexes()))
        self.assertEqual(len(d.view_order), 25)
        self.assertGreater(len(d.grid_set), len(d.view_set), "the hexes around still exist")
        d.hide_around = False   # the advanced option: Stage 6's view
        self.assertEqual(d.view_set, d.grid_set)

    def test_hidden_hexes_still_count_for_rules_but_not_for_find_or_fill(self):
        from hexmap.hexmath import hex_neighbors
        d = self.d
        hidden = next(h for h in d.grid_order if h not in d.view_set and any(
            n in d.view_set for n in hex_neighbors(h)))
        edge = next(n for n in hex_neighbors(hidden) if n in d.view_set)
        d.assign_tag([hidden], "t_ocean")
        coast = "t_coast"
        d.set_rules([Rule(name="Coast", when=Group("and", [
            Condition("neighbors", "t_ocean")]), add=coast)])
        self.assertIn(coast, d.all_tags(edge), "a rule sees the hidden hex")
        self.assertEqual(d.search(tag_ids=["t_ocean"]), [], "Find covers what is shown")
        d.hide_around = False
        self.assertEqual(d.search(tag_ids=["t_ocean"]), [hidden])
        d.hide_around = True
        # Fill stays inside the big hex dived into.
        painted = d.flood_fill(edge, "#ff0000")
        self.assertTrue(painted)
        self.assertTrue(set(painted) <= d.view_set)
        self.assertIn(hidden, d.cells, "the hidden hex keeps its data")



class ElevationTest(unittest.TestCase):
    """7.23: elevation on tags, hexes, rules and the starter library."""

    def setUp(self):
        d = self.d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))

    def test_tag_values_inherit_and_need_the_switch(self):
        from hexmap.model import clean_elevation
        d = self.d
        self.assertEqual([clean_elevation(v) for v in (3, -2, 2.0, 2.5, True, "3", None)],
                         [3, -2, 2, None, None, None, None])
        # Starter values: ocean's children take its 0.
        self.assertEqual({t: d.tag_elevation(t) for t in ("t_ocean", "t_deep_ocean", "t_beach",
                                                          "t_coast", "t_hills", "t_mountain",
                                                          "t_forest")},
                         {"t_ocean": 0, "t_deep_ocean": 0, "t_beach": 0, "t_coast": 0,
                          "t_hills": 1, "t_mountain": 2, "t_forest": 0})   # 9.10: forest 0
        # Plain children of water (warm and cold ocean until 11.01).
        lagoon, bay = d.create_tag("lagoon", "t_ocean"), d.create_tag("bay", "t_ocean")
        d.update_tag(lagoon, elevation=-3)   # 9.10 switched deep ocean's on
        self.assertEqual(d.tag_elevation(lagoon), 0, "its own counts only when on")
        d.update_tag(lagoon, advanced=True)
        self.assertEqual(d.tag_elevation(lagoon), -3)
        d.update_tag("t_ocean", advanced=False)
        self.assertIsNone(d.tag_elevation(bay), "nothing left to inherit")
        tid = d.create_tag("peak", "t_mountain", elevation=5, advanced=True)
        self.assertEqual(d.tag_elevation(tid), 5)
        # Saved and read back with the tag; a tag without one writes nothing.
        self.assertEqual(Tag.from_dict(d.tags[tid].to_dict()).elevation, 5)
        self.assertNotIn("elevation", d.tags["t_village"].to_dict())

    def test_a_hex_has_the_highest_of_its_tags(self):
        d = self.d
        self.assertIsNone(d.elevation((1, 1)))
        d.assign_tag([(1, 1)], "t_village")   # 9.10 gave forest one
        self.assertIsNone(d.elevation((1, 1)), "no tag with a value: no elevation")
        d.assign_tag([(1, 1)], "t_hills")
        d.assign_tag([(1, 1)], "t_beach")
        self.assertEqual(d.elevation((1, 1)), 1)
        # Color tags and rule tags count too.
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#777777", "rock")
        d.set_swatch_tags(pid, sid, ["t_mountain"])
        d.set_paint((2, 2), "#777777", link=(pid, sid))
        self.assertEqual(d.elevation((2, 2)), 2)
        d.assign_tag([(3, 3)], "t_ocean")
        d.set_rules([Rule(name="Peak", when=Group("and", [Condition("tag", "t_ocean")]),
                          add="t_mountain")])
        self.assertEqual(d.elevation((3, 3)), 2)

    def test_rules_test_elevation(self):
        from hexmap.rules import elevation_test
        d = self.d
        self.assertEqual([elevation_test(op, 1, 2) for op in ("eq", "ne", "ge", "le", "set")],
                         [False, True, True, False, True])
        self.assertEqual([elevation_test(op, 1, None) for op in ("eq", "ne", "ge", "le", "set")],
                         [False, True, False, False, False])
        d.assign_tag([(1, 1)], "t_hills")
        d.assign_tag([(2, 1)], "t_mountain")
        d.assign_tag([(3, 1)], "t_ocean")
        d.set_rules([Rule(name="High", when=Group("and", [
            Condition("elevation", op="ge", value=1)]), add="t_hazardous")])
        self.assertEqual(sorted(d.auto), [(1, 1), (2, 1)])
        d.set_rules([Rule(name="Any", when=Group("and", [Condition("elevation", op="set")]),
                          add="t_hazardous")])
        self.assertEqual(sorted(d.auto), [(1, 1), (2, 1), (3, 1)])
        # A rule that adds a tag with an elevation can feed one that tests elevation.
        d.set_rules([Rule(name="Hilly", when=Group("and", [Condition("tag", "t_ocean")]),
                          add="t_hills"),
                     Rule(name="Wild", when=Group("and", [
                         Condition("elevation", op="eq", value=1)]), add="t_hazardous")])
        self.assertIn("t_hazardous", d.all_tags((3, 1)))

    def test_rule_text_and_loops(self):
        from hexmap.rule_text import parse_rule, rule_to_text
        from hexmap.rules import rule_cycles
        d = self.d
        for line, op, value in (("elevation is at least 1", "ge", 1),
                                ("elevation is at most -2", "le", -2),
                                ("elevation is not 0", "ne", 0), ("elevation is 2", "eq", 2),
                                ("NOT elevation is 2", "ne", 2), ("elevation is set", "set", None),
                                ("elevation is ?", "eq", None)):
            rule, errors = parse_rule(f"RULE R\nWHEN {line}\nTHEN add tag hazardous\n", d)
            self.assertEqual(errors, [], line)
            c = rule.when.items[0]
            self.assertEqual((c.type, c.op, c.value), ("elevation", op, value), line)
            again, _ = parse_rule(rule_to_text(rule, d), d, rule)
            self.assertEqual(again.to_dict(), rule.to_dict())
        for bad in ("elevation is high", "elevation is at least", "NOT elevation is at least 1",
                    "elevation is set 2"):
            rule, errors = parse_rule(f"RULE R\nWHEN {bad}\nTHEN add tag hazardous\n", d)
            self.assertIsNone(rule, bad)
            self.assertEqual([n for n, _msg in errors], [2], bad)
        # A loop through elevation is found: Up adds hills (elevation 1) where elevation
        # is at most 0, and Down adds beach (elevation 0) to hills.
        up = Rule(name="Up", when=Group("and", [Condition("elevation", op="le", value=0)]),
                  add="t_hills")
        down = Rule(name="Down", when=Group("and", [Condition("tag", "t_hills")]),
                    add="t_beach")
        self.assertEqual(rule_cycles([up, down], d.lineage), [])
        loops = rule_cycles([up, down], d.lineage, d.tag_terrain)
        self.assertEqual([ids for ids, _flips in loops], [[up.id, down.id]])

    def test_smaller_scales_take_the_elevation(self):
        # (Stage 7's lighter-when-higher shading went in 11.12: shading is drop shadows,
        # test_stage11 Step1112ShadowsTest.)
        d = self.d
        d.assign_tag([(2, 2)], "t_mountain")
        d.add_scale("Street", 5)
        d.dive((2, 2))
        h = next(iter(d.focus_hexes()))
        self.assertEqual(d.elevation(h), 2, "a small hex takes its big hex's tags")

    def test_export_shades_as_shown(self):
        # 11.12: drop shadows; the hexes' own colors stay true.
        from hexmap import deps
        if not deps.pillow_available():
            self.skipTest("Pillow is not installed")
        from PIL import Image
        from hexmap.colors import blend
        from hexmap.export import export_png
        from hexmap.hexmath import corner_offsets, grid_bounds, hex_to_pixel
        from hexmap.shadows import DARKNESS
        d = self.d
        d.set_paint((2, 1), "#3d6fb0")
        d.assign_tag([(2, 1)], "t_mountain")
        d.set_paint((2, 2), "#3d6fb0")   # below it, with elevation 0: in its shadow
        d.assign_tag([(2, 2)], "t_meadow")
        d.set_paint((4, 2), "#3d6fb0")   # no elevation: no shadow
        out = tempfile.mkdtemp()
        path = os.path.join(out, "shaded.png")
        export_png(path, d, 20, False, "Axial", shading=True)
        with Image.open(path) as f:
            img = f.convert("RGB")
        bx0, by0, _x1, _y1 = grid_bounds(d.grid_order, 1.0, True)

        def pixel(h, dx=0.0, dy=0.0):
            x, y = hex_to_pixel(h[0], h[1], 20, True)
            rgb = img.getpixel((int(x - bx0 * 20 + 24 + dx), int(y - by0 * 20 + 24 + dy)))
            return "#%02x%02x%02x" % rgb
        self.assertEqual(pixel((2, 1)), "#3d6fb0", "colors stay true")
        self.assertEqual(pixel((2, 2)), "#3d6fb0")
        # Just inside (2, 2)'s top left side, under the mountain: the band.
        (ax, ay), (bx, by) = corner_offsets(20, True)[4], corner_offsets(20, True)[5]
        mx, my = (ax + bx) / 2 * 0.76, (ay + by) / 2 * 0.76

        def near(a, b):   # the export is smoothed, so allow a little
            return all(abs(int(a[i:i + 2], 16) - int(b[i:i + 2], 16)) <= 6 for i in (1, 3, 5))
        dark = blend("#3d6fb0", "#000000", DARKNESS)
        self.assertTrue(near(pixel((2, 2), mx, my), dark), pixel((2, 2), mx, my))
        self.assertTrue(near(pixel((4, 2), mx, my), "#3d6fb0"), pixel((4, 2), mx, my))


class ExportOptionsTest(unittest.TestCase):
    """7.24: what an export holds, and how big it is."""

    def setUp(self):
        d = self.d = make_doc()
        d.new_map(GridSpec("Rectangle", True, 8, 6))
        d.set_paint((2, 1), "#ff0000")

    def test_choices_are_checked(self):
        from hexmap.ui.export_dialog import DEFAULTS, export_choices
        self.assertEqual(export_choices(None), DEFAULTS)
        got = export_choices({"format": "jpeg", "quality": 500, "area": "visible",
                              "levels": "nope", "gaps": "yes", "icons": False, "hex_px": 12,
                              "width_px": True, "other": 1})
        self.assertEqual((got["format"], got["quality"], got["area"], got["levels"],
                          got["gaps"], got["icons"], got["hex_px"], got["width_px"]),
                         ("jpeg", 90, "visible", "shown", True, False, 12, 2000))
        self.assertNotIn("other", got)

    def test_sizes(self):
        from hexmap.export_area import MAX_IMAGE, hex_size_for_width, image_size
        d = self.d
        w, h = image_size(d, 30)
        self.assertLessEqual(abs((image_size(d, 60)[0] - 48) - 2 * (w - 48)), 1,
                             "twice the hexes, twice as wide (rounded down)")
        size = hex_size_for_width(d, 1000)
        self.assertLessEqual(abs(image_size(d, size)[0] - 1000), 1)
        clip = (0.0, 0.0, 10.0, 5.0)   # a part of the map: no margin
        self.assertEqual(image_size(d, 20, clip), (200, 100))
        self.assertEqual(MAX_IMAGE, 10_000_000)

    def export(self, name, **kw):
        from PIL import Image
        from hexmap.export import export_png
        path = os.path.join(self.out, name)
        export_png(path, self.d, 20, False, "Axial", **kw)
        with Image.open(path) as f:
            return f.format, f.copy()

    def pixel(self, img, h, clip=None):
        from hexmap.hexmath import grid_bounds, hex_to_pixel
        x, y = hex_to_pixel(h[0], h[1], 20, True)
        if clip is None:
            bx0, by0, _x1, _y1 = grid_bounds(self.d.grid_order, 1.0, True)
            x, y = x - bx0 * 20 + 24, y - by0 * 20 + 24
        else:
            x, y = x - clip[0] * 20, y - clip[1] * 20
        return img.getpixel((int(x), int(y)))

    def test_formats_levels_and_area(self):
        from hexmap import deps
        if not deps.pillow_available():
            self.skipTest("Pillow is not installed")
        from hexmap.colors import CANVAS_BG
        from hexmap.photos import AIR
        d = self.d
        self.out = tempfile.mkdtemp()
        d.set_paint((3, 1), AIR)
        fmt, img = self.export("map.jpg", fmt="jpeg", quality=95)
        self.assertEqual((fmt, img.mode), ("JPEG", "RGB"))
        bg = tuple(int(CANVAS_BG[i:i + 2], 16) for i in (1, 3, 5))
        self.assertTrue(all(abs(a - b) < 12 for a, b in zip(self.pixel(img, (3, 1)), bg)),
                        "air has the background color in a JPEG")
        # "This Level only": air is see-through. "As shown" asks the stack.
        fmt, img = self.export("this.png")
        self.assertEqual(self.pixel(img, (3, 1))[3], 0)

        def mix(h, own):
            return "#00ff00" if own == AIR else own or "#262b35"
        fmt, img = self.export("shown.png", mix=mix)
        self.assertEqual(self.pixel(img, (3, 1))[:3], (0, 255, 0))
        # The visible area: a part of the map, no margin.
        clip = (1.0, 0.0, 9.0, 6.0)
        fmt, img = self.export("part.png", clip=clip)
        self.assertEqual(img.size, (160, 120))
        self.assertEqual(self.pixel(img, (2, 1), clip)[:3], (255, 0, 0))

    def test_icons_and_markers(self):
        from hexmap import deps
        if not deps.pillow_available():
            self.skipTest("Pillow is not installed")
        from hexmap.render import MARKER_SPOTS
        from hexmap.hexmath import grid_bounds, hex_to_pixel
        d = self.d
        self.out = tempfile.mkdtemp()
        layer = d.sheet.layer
        d.add_link((layer, (2, 1)), (layer, (5, 3)), marker=("circle", "#00ff00"))
        _f, plain = self.export("plain.png", markers=False)
        _f, marked = self.export("marked.png", markers=True)
        bx0, by0, _x1, _y1 = grid_bounds(d.grid_order, 1.0, True)
        x, y = hex_to_pixel(2, 1, 20, True)
        sx, sy = MARKER_SPOTS[0]
        spot = (int(x - bx0 * 20 + 24 + sx * 20), int(y - by0 * 20 + 24 + sy * 20))
        self.assertEqual(plain.getpixel(spot)[:3], (255, 0, 0))
        self.assertNotEqual(marked.getpixel(spot)[:3], (255, 0, 0), "the marker is drawn")


class FloatingSpotTest(unittest.TestCase):
    """7.25: where a floating panel sits, kept inside the map."""

    def test_reading_places(self):
        from hexmap.ui.floating import Spot
        default = Spot(12, 12, "right", "top")
        self.assertEqual(Spot.from_dict(None, default), default)
        self.assertEqual(Spot.from_dict({"x": "nope"}, default), default)
        # Stage 6 saved the hover window from the left, with an anchor only.
        old = Spot.from_dict({"x": 30, "y": 40, "anchor": "top"}, default)
        self.assertEqual((old.side, old.anchor, old.x, old.y), ("left", "top", 30, 40))
        spot = Spot(20, 30, "right", "bottom")
        self.assertEqual(Spot.from_dict(spot.to_dict(), default), spot)

    def test_boxes_stay_inside(self):
        from hexmap.ui.floating import Spot
        self.assertEqual(Spot(12, 12, "right", "top").box(800, 600, 100, 50), (688, 12))
        self.assertEqual(Spot(0, 74, "center", "bottom").box(800, 600, 200, 40), (300, 486))
        self.assertEqual(Spot(5000, -30, "left", "top").box(800, 600, 100, 50), (700, 0))
        # A box bigger than the map sits at its top left.
        self.assertEqual(Spot(10, 10, "right", "bottom").box(80, 60, 100, 70), (0, 0))

    def test_dropping_picks_the_nearer_side_and_edge(self):
        from hexmap.ui.floating import Spot
        spot = Spot.at(650, 500, 100, 50, 800, 600)
        self.assertEqual((spot.side, spot.x, spot.anchor, spot.y), ("right", 50, "bottom", 50))
        spot = Spot.at(-40, 90, 100, 50, 800, 600)
        self.assertEqual((spot.side, spot.x, spot.anchor, spot.y), ("left", 0, "top", 90))
        # A panel reaching down to the bottom keeps to the top.
        spot = Spot.at(10, 300, 100, 280, 800, 600, keep_top=True)
        self.assertEqual((spot.anchor, spot.y), ("top", 300))
        # The window grows: the panel keeps its distance from its corner.
        self.assertEqual(Spot.at(650, 500, 100, 50, 800, 600).box(1000, 700, 100, 50),
                         (850, 600))


class SectionOrderTest(unittest.TestCase):
    """7.26: the left panel's order, as remembered."""

    def test_merged_order(self):
        from hexmap.ui.drag_reorder import merged_order
        default = ["Layers", "Grid", "View", "Find"]
        self.assertEqual(merged_order(None, default), default)
        self.assertEqual(merged_order(["Find", "Layers", "Grid", "View"], default),
                         ["Find", "Layers", "Grid", "View"])
        # Unknown names go, doubles count once, and a missing section keeps its place.
        self.assertEqual(merged_order(["Find", "Old", "Find", "View", "Layers"], default),
                         ["Find", "Grid", "View", "Layers"])
        self.assertEqual(merged_order("nope", default), default)


if __name__ == "__main__":
    unittest.main()
