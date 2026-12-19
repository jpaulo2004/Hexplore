"""Unit tests for Stage 14 (the engine, no browser), one class per step."""

import ast
import glob
import json
import os
import re
import sys
import unittest
from unittest import mock

import helpers  # noqa: F401  (puts the app on the path)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class Step1400FreezeTest(unittest.TestCase):
    """14.00: the old screen frozen and renamed LEGACY; `py main.py` opens the new screen."""

    def run_main(self, argv):
        import main
        seen = []
        with mock.patch.object(sys, "argv", ["main.py"] + argv), \
                mock.patch("hexmap.newscreen.run", lambda path: seen.append(path) or 0):
            with self.assertRaises(SystemExit):
                main.main()
        return seen

    def test_main_opens_the_new_screen(self):
        self.assertEqual(self.run_main([]), [None])
        self.assertEqual(self.run_main(["my.hexmap"]), ["my.hexmap"])

    def test_new_screen_is_still_accepted(self):
        # Stage 13's launchers pass it; it does nothing now.
        self.assertEqual(self.run_main(["--new-screen"]), [None])
        self.assertEqual(self.run_main(["--new-screen", "my.hexmap"]), ["my.hexmap"])

    def test_legacy_reaches_the_old_screen(self):
        # Checked by reading the code: no test imports the old screen.
        tree = ast.parse(read("main.py"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        src = ast.get_source_segment(read("main.py"), main)
        self.assertIn('"--legacy" not in args', src)
        self.assertIn("from hexmap.legacy_ui.app import HexMapApp", src)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "hexmap", "legacy_ui", "app.py")))
        self.assertFalse(os.path.exists(os.path.join(ROOT, "hexmap", "ui")))

    def test_the_old_screen_names_itself_legacy(self):
        self.assertIn('APP_TITLE = "LEGACY Hexplore"', read("hexmap", "legacy_ui", "app.py"))

    def test_nothing_else_imports_the_old_screen(self):
        # The old screen's own files, its tests and dev tools (legacy_...), main.py's
        # --legacy, and Stage 13's screenshot of the old Erase row (dev-tools/shot13.py).
        allowed = {"main.py", os.path.join("dev-tools", "shot13.py")}
        found = []
        for path in glob.glob(os.path.join(ROOT, "**", "*.py"), recursive=True):
            rel = os.path.relpath(path, ROOT)
            name = os.path.basename(rel)
            if rel.startswith(os.path.join("hexmap", "legacy_ui")) or rel in allowed or \
                    name.startswith(("legacy_test_", "legacy_")):
                continue
            text = read(rel)
            if re.search(r"^\s*(from|import)\s+(hexmap\.)?(legacy_ui|ui)\b|"
                         r"^\s*from\s+\.+(legacy_ui|ui)\b|"
                         r"^\s*from hexmap import .*\b(legacy_ui|ui)\b", text, re.M):
                found.append(rel)
        self.assertEqual(found, [])

    def test_shared_marks_keep_their_place(self):
        # What the engine and export share with the old screen's drawing (portal markers,
        # labels, fades) moved out of render.py, which went to the old screen.
        from hexmap import marks
        for name in ("LINK_MARK", "MARKER_SPOTS", "marker_icon", "label_text", "label_px",
                     "AIR_FADE", "AROUND_AMOUNT", "COORD_MODES"):
            self.assertTrue(hasattr(marks, name), name)
        self.assertFalse(os.path.exists(os.path.join(ROOT, "hexmap", "render.py")))
        for name in ("export.py", "export_area.py", "image_render.py", "photo_render.py",
                     "rule_text.py"):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "hexmap", name)), name)

    def test_the_old_screens_tests_leave_the_run(self):
        tests = os.path.join(ROOT, "tests")
        self.assertEqual(glob.glob(os.path.join(tests, "test_gui_*.py")), [])
        self.assertTrue(glob.glob(os.path.join(tests, "legacy_test_gui_*.py")))
        for path in glob.glob(os.path.join(tests, "test*.py")):
            if os.path.basename(path) == "test_stage14.py":   # this file names them
                continue
            text = read(path)
            self.assertNotRegex(text, r"^\s*(import tkinter|from tkinter)", path)
            self.assertNotIn("legacy_ui", text, path)

    def test_the_inventory_has_every_piece(self):
        folder = os.path.join(ROOT, "docs", "planning", "legacy-inventory")
        with open(os.path.join(folder, "_missing.json"), encoding="utf-8") as f:
            missing = {m["piece"] for m in json.load(f)}
        notes = read("docs", "planning", "stage-14-dev-notes.md")
        pieces = (
            ["section-" + s for s in ("find", "layers", "scales", "grid", "view",
                                      "overlays-on-selected-hex", "tags", "tag-priority",
                                      "icons")] +
            ["hex-details-one-hex", "hex-details-several-hexes", "right-panel",
             "levels-and-scales-bar", "showcase-card", "stash-tray", "find-bar",
             "details-window", "link-icon-to-tag-window", "new-hex-field-window"] +
            ["annotate-toolbar-" + t for t in ("select", "paint", "stamp", "move", "erase",
                                               "path", "link")] +
            ["tag-window-" + t for t in ("new", "child", "rename", "edit", "move", "delete")] +
            [w + "-window" for w in ("palettes", "icon-palettes", "icon-editor",
                                     "swatch-editor", "route-palettes", "auto-tag-rules",
                                     "placeholder-names", "shortcuts", "theme-editor",
                                     "elevation-shading", "export", "portal-dialog",
                                     "help")])
        for piece in pieces:
            if piece in missing:   # the dev notes say why
                self.assertIn(piece, notes)
                continue
            for ext in (".json", ".png"):
                self.assertTrue(os.path.isfile(os.path.join(folder, piece + ext)), piece + ext)
            with open(os.path.join(folder, piece + ".json"), encoding="utf-8") as f:
                data = json.load(f)
            self.assertTrue(data["words"], piece)
            for w in data["words"]:
                self.assertIn(w["kind"], ("label", "button", "check box", "radio button",
                                          "heading", "field", "list", "tooltip"), piece)



class Step1401GeminiSetupTest(unittest.TestCase):
    """14.01: Gemini's files, its requests merged into the engine's, AGENTS.md and the
    setup notes naming every file and hook-up."""

    FIND = ["hexmap/door_find.py", "hexmap/screen/find.js", "hexmap/screen/find.css",
            "tests/test_find_stage14.py", "tests/test_screen_find.py"]
    IMAGES = ["hexmap/door_images.py", "hexmap/screen/imagehandles.js",
              "hexmap/screen/imagehandles.css", "hexmap/screen/images.js",
              "tests/test_images_stage14.py", "tests/test_screen_images.py"]
    HOOKUPS = ["ctx.section", "ctx.bar", "focus()", "ctx.setFind", "ctx.goToHex",
               "ctx.coordMode()", "ctx.frozen()", "ctx.onChange", "importImage()", "pick(id)",
               "ctx.picked()", "press(e, x, y)", "ctx.map.handles", "ctx.box", "ctx.mode()",
               "modeChanged(mode)", "ctx.images", "hexplore.pieces.find.showBar",
               "hexplore.pieces.images.pick", "file.import_image", "find.focus"]

    def test_the_files_are_there(self):
        for path in self.FIND + self.IMAGES:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, *path.split("/"))), path)
        for name in ("find.js", "imagehandles.js"):   # false until the piece is built
            self.assertRegex(read("hexmap", "screen", name), r"export const BUILT = (true|false);")
        html = read("hexmap", "screen", "index.html")
        self.assertIn('href="find.css"', html)
        self.assertIn('href="imagehandles.css"', html)

    def test_their_requests_are_the_engines(self):
        from hexmap import door, door_find, door_images, door_tools
        for ops in (door_find.OPS, door_images.OPS, door_tools.OPS):
            for name, fn in ops.items():
                self.assertIs(door.OPS[name], fn)

    def test_agents_md_and_the_setup_notes(self):
        agents = read("AGENTS.md")
        notes = read("docs", "planning", "stage-14-gemini.md")
        self.assertIn("docs/planning/stage-14-gemini.md", agents)
        for path in self.FIND + self.IMAGES:
            self.assertIn(path, notes)
        for hook in self.HOOKUPS:
            self.assertIn(hook, notes)
        for text in ("docs/planning/standing-rules.md", "330095434+jpaulo2004@users.noreply.github.com",
                     "py -m unittest discover tests", "HEXPLORE_CHROME", "as_today",
                     "docs/planning/legacy-inventory/", "hexmap/legacy_ui/", "Southpaw"):
            self.assertIn(text, agents)
        self.assertTrue(read("docs", "planning", "standing-rules.md").startswith("> **A copy**"))
        self.assertIn("## 0. Who follows what", read("docs", "planning", "standing-rules.md"))

    def test_section_order_reaches_the_screen(self):
        # The screen orders the left panel's sections by it (shared with the old screen).
        from hexmap import door
        self.assertIn("section_order", door.SCREEN_SETTINGS)
        self.assertIn("section_order", door.SCREEN_SETTABLE)
        self.assertTrue(door.SETTING_CHECKS["section_order"](["Find", "View"]))
        self.assertFalse(door.SETTING_CHECKS["section_order"]("Find"))



class Step1402LevelsBarTest(unittest.TestCase):
    """14.02: the Levels and Scales bar keeps its place and stash in the settings both
    screens share ("floating" and "stashed", key "levels", as the old screen's)."""

    def test_its_settings_are_the_shared_ones(self):
        from hexmap import door
        for key in ("floating", "stashed"):
            self.assertIn(key, door.SCREEN_SETTABLE)
        self.assertTrue(door.SETTING_CHECKS["floating"](
            {"levels": {"x": 0, "y": 224, "side": "center", "anchor": "bottom"}}))
        self.assertTrue(door.SETTING_CHECKS["stashed"](["levels"]))
        old = read("hexmap", "legacy_ui", "level_control.py")
        self.assertIn('Floater(app, "levels", "Levels and Scales"', old)
        self.assertIn('app.stash.stash("levels")', old)



from stage12_helpers import EngineCase, inventory_map  # noqa: E402


class Step1403LayersScalesTest(EngineCase, unittest.TestCase):
    """14.03: the Layers and Scales sections, worked out and run by the engine."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.c = self.screen(hello=False)
        self.snap = self.c.hello()

    def panels(self):
        return self.on_engine(lambda e: __import__("hexmap.door_layers").door_layers.panels_of(e, None))

    def ask(self, op, args=None):
        return self.c.request(op, args)

    def test_the_rows_and_words_as_today(self):
        layers = self.panels()["layers"]
        self.assertEqual([(r["name"], r["note"], r["pct"]) for r in layers["rows"]], [
            ("Surface", "62 hexes", 100), ("Reference", "image", 100), ("Caves", "20 hexes", 40),
            ("Deep caves", "empty", 50)])
        self.assertTrue(layers["rows"][0]["working"])
        self.assertEqual(layers["hint"][0], "Levels: sky islands above the Surface, caves below.")
        self.assertIn("Z goes down, X up.", layers["hint"][1])
        self.assertEqual(layers["stack"][0], "The bold Level is the one you work on: it always shows.")
        scales = self.panels()["scales"]
        self.assertEqual([r["text"] for r in scales["rows"]],
                         ["Region", "Base    5 across    (base)", "Local    5 across"])
        # The snapshot carries them.
        self.assertEqual(self.snap["panels"]["scales"]["rows"][1]["text"], "Base    5 across    (base)")

    def test_each_change_is_one_undo_step(self):
        doc = self.doc
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        for op, args in (("layers.add", {"below": True, "name": "Mines"}),
                         ("layers.rename", {"id": caves, "name": "Grottoes"}),
                         ("layers.move", {"id": caves, "delta": 1}),
                         ("layers.drop", {"id": caves, "index": 0})):
            before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
            r = self.ask(op, args)
            self.assertTrue(r["ok"], (op, r))
            self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1, op)
        self.assertIn("Mines", [lv.name for lv in doc.levels])

    def test_delete_asks_first_with_hexes(self):
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        r = self.ask("layers.delete", {"id": caves})
        self.assertEqual(r["value"]["ask"]["text"],
                         "Delete the Level \u201cCaves\u201d and its 20 hexes? You can undo this.")
        self.assertIn(caves, [lv.id for lv in self.doc.levels])
        self.assertTrue(self.ask("layers.delete", {"id": caves, "sure": True})["ok"])
        self.assertNotIn(caves, [lv.id for lv in self.doc.levels])

    def test_eye_and_opacity(self):
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        r = self.ask("layers.eye", {"id": caves})
        self.assertEqual(r["value"]["note"], "Caves hidden.")
        r = self.ask("layers.opacity", {"id": caves, "value": "65%"})
        self.assertTrue(r["ok"])
        self.assertEqual(self.on_engine(lambda e: e.doc.view_of(caves).opacity), 65)
        r = self.ask("layers.opacity", {"id": caves, "value": "lots"})
        self.assertEqual(r["error"], "Type a number from 0 to 100.")
        work = self.on_engine(lambda e: e.doc.sheet.level)
        self.assertEqual(self.ask("layers.eye", {"id": work})["value"]["note"],
                         "Surface is the Level you work on, so it is always drawn.")

    def test_refused_outside_paint(self):
        self.on_engine(lambda e: setattr(self.c_screen(e), "mode", "annotate"))
        levels = len(self.doc.levels)
        r = self.ask("layers.add", {"below": False, "name": "Sky"})
        self.assertFalse(r["ok"])
        self.assertTrue(r.get("blocked"))
        self.assertEqual(len(self.doc.levels), levels)

    def c_screen(self, e):
        return next(iter(e.screens.values()))

    def test_scales(self):
        r = self.ask("scales.add", {"larger": False})
        w = r["value"]["window"]
        self.assertEqual((w["title"], w["prompt"], w["name"]),
                         ("New scale", "A Scale below Local, with smaller hexes:", "Town"))
        self.assertTrue(self.ask("scales.add", {"larger": False, "name": "Town", "across": 3,
                                                "fit": "one"})["ok"])
        self.assertEqual(self.on_engine(lambda e: e.doc.scale_name(e.doc.bottom_scale)), "Town")
        r = self.ask("scales.size", {"scale": self.on_engine(lambda e: e.doc.top_scale)})
        self.assertIn("is the biggest Scale", r["value"]["tell"]["text"])
        r = self.ask("scales.remove", {"end": "bottom"})
        self.assertTrue(r["ok"])
        self.assertEqual(self.on_engine(lambda e: e.doc.scale_name(e.doc.bottom_scale)), "Local")



class Step1404GridRangeTest(EngineCase, unittest.TestCase):
    """14.04: the Grid section's requests and Overlays' Range, run by the engine."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.c = self.screen(hello=False)
        self.snap = self.c.hello()

    def test_the_grid_as_today(self):
        g = self.snap["panels"]["grid"]
        self.assertEqual((g["shape"], g["columns"], g["rows"]), ("Rectangle", 12, 9))
        self.assertEqual(g["note"], "")
        r = self.c.request("grid.set", {"columns": 14})
        self.assertTrue(r["ok"])
        self.assertEqual(self.on_engine(lambda e: e.doc.grid.columns), 14)
        self.c.request("grid.set", {"shape": "Hexagon", "radius": 3})
        self.assertEqual(self.on_engine(lambda e: (e.doc.grid.shape, e.doc.grid.radius)), ("Hexagon", 3))
        self.c.request("grid.set", {"pointy": False})
        self.assertFalse(self.on_engine(lambda e: e.doc.pointy))

    def test_expand_maximum_and_its_note(self):
        self.c.request("grid.expand_max", {"value": "160"})
        g = self.on_engine(lambda e: __import__("hexmap.door_layers").door_layers.grid_of(e))
        self.assertEqual(g["expandMax"], 160)
        self.assertEqual(g["note"], "Maps above 100 \u00d7 100 (160 \u00d7 160 allowed) can get slow "
                                    "to draw and edit.")
        self.c.request("grid.expand_max", {"value": "999"})
        self.assertEqual(self.on_engine(lambda e: e.settings.get("expand_maximum")), 250)

    def test_range_by_steps_and_by_movement(self):
        from hexmap.hexmath import hex_distance
        h = self.hs[40]
        r = self.c.request("range.reach", {"h": list(h), "radius": 2})
        hexes = [tuple(x) for x in r["value"]["hexes"]]
        self.assertTrue(hexes)
        self.assertNotIn(tuple(h), hexes)
        self.assertTrue(all(hex_distance(h, x) <= 2 for x in hexes))
        r = self.c.request("range.reach", {"h": list(h), "radius": 2, "movement": True})
        self.assertTrue(r["ok"])


class Step1405TagsTest(EngineCase, unittest.TestCase):
    """14.05: the Tags and Tag priority sections and the tag windows, worked out and run by
    the engine (door_tags.py), each change one undo step."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.c = self.screen(hello=False)
        self.snap = self.c.hello()
        self.ids = {r["path"]: r["id"] for r in self.snap["tags"]["rows"]}

    def ask(self, op, args=None):
        r = self.c.request(op, args or {})
        self.assertTrue(r["ok"], (op, r))
        return r.get("value")

    def steps(self):
        return self.on_engine(lambda e: len(e.doc.history.undo_stack))

    def one_step(self, op, args):
        before = self.steps()
        got = self.ask(op, args)
        self.assertEqual(self.steps(), before + 1, op)
        return got

    def tags(self):
        from hexmap import door_tags
        return self.on_engine(lambda e: door_tags.tags_of(e, e.screens[self.c.screen]))

    def test_the_tree_and_priority_as_today(self):
        t = self.snap["tags"]
        rows = t["rows"]
        self.assertEqual([(r["name"], r["depth"], r["scope"], r["count"]) for r in rows[:5]], [
            ("settlement", 0, "Library", 1), ("village", 1, "Library", 0), ("town", 1, "Library", 0),
            ("city", 1, "Library", 1), ("capital", 1, "Library", 0)])
        self.assertEqual(rows[1]["state"], "outside")   # not in this map yet: grey
        self.assertEqual(rows[0]["state"], "")
        self.assertEqual([p["path"] for p in t["priority"]], [
            "ruins", "settlement > city", "settlement", "biome > water > deep water", "biome > water",
            "biome"])
        self.assertIsNone(t["priority"][0]["color"])   # ruins' color, with Advanced off
        self.assertEqual(t["about"][0], "Blue: this map only. Grey: not in this map yet. Orange: "
                                        "from another computer.")
        self.assertEqual(t["priorityAbout"][0], "The highest tag here gives a hex its look.")
        self.assertTrue(t["library"])
        self.assertEqual(t["priorityEmpty"], "")

    def test_new_and_child_with_the_tick_in_one_step(self):
        h = list(self.hs[3])
        w = self.ask("tags.window", {"parent": self.ids["settlement"], "hexes": 1})
        self.assertEqual((w["title"], w["ok"], w["tick"]), ("New tag", "Create tag", "Put it on this hex"))
        self.assertEqual(w["notes"]["inherited"], "Also inherits: population (settlement)")
        self.assertEqual(self.ask("tags.window", {"hexes": 2})["tick"], "Put it on the 2 selected hexes")
        self.assertIsNone(self.ask("tags.window", {})["tick"])
        got = self.one_step("tags.create", {"name": "hamlet", "parent": self.ids["settlement"],
                                            "scope": "library", "tick": True, "hexes": [h]})
        tid = got["tag"]
        self.assertEqual(self.on_engine(lambda e: (e.doc.path(tid), tid in e.doc.cells[tuple(h)].tags)),
                         ("settlement > hamlet", True))
        # Nothing on the map shows it: today's warning, with Give it a look...
        self.assertEqual(got["quiet"]["title"], "This tag won't show on the map")
        self.assertEqual(got["quiet"]["alt"], "Give it a look...")
        self.assertIn("settlement > hamlet", [r["path"] for r in self.tags()["rows"]])
        undo = self.c.request("undo")
        self.assertTrue(undo["ok"])
        self.assertFalse(self.on_engine(lambda e: tid in e.doc.tags))
        # Don't ask again keeps the warning away.
        self.ask("tags.skip_quiet")
        self.assertNotIn("quiet", self.ask("tags.create", {"name": "hamlet"}))

    def test_the_window_checks_as_today(self):
        for args, why in (({"name": " "}, "A tag needs a name."),
                          ({"name": "a > b"}, "Tag names can't contain '>'."),
                          ({"name": "x", "cost": "-1"}, "The movement cost must be a number, 0 or more."),
                          ({"name": "x", "elevation": "1.5"},
                           "The elevation must be a whole number, like 2 or -1.")):
            self.assertEqual(self.ask("tags.create", args), {"error": why})
        local = self.ask("tags.create", {"name": "local", "scope": "map"})["tag"]
        told = self.ask("tags.create", {"name": "x", "parent": local, "scope": "library"})
        self.assertEqual(told["tell"], {"title": "Tag", "text": "Library tags can only be placed "
                                                               "under other library tags."})
        self.assertEqual(self.ask("tags.field", {"name": ""}), {"error": "A field needs a name."})
        self.assertEqual(self.ask("tags.field", {"name": "kind", "type": "choice", "options": " \n"}),
                         {"error": "Add at least one option to pick from."})
        f = self.ask("tags.field", {"name": "kind", "type": "choice", "options": "a\nb\na"})["field"]
        self.assertEqual((f["name"], f["type"], f["options"]), ("kind", "choice", ["a", "b"]))
        again = self.ask("tags.field", {"name": "sort", "type": "text", "field": f})["field"]
        self.assertEqual(again["id"], f["id"])

    def test_edit_keeps_its_scope_and_its_icon(self):
        sid = self.ids["settlement"]
        w = self.ask("tags.window", {"tag": sid})
        self.assertEqual((w["title"], w["ok"], w["scopeText"]), ("Edit tag", "OK", "Library (all maps)"))
        self.assertEqual([(f["name"], f["type"]) for f in w["fields"]], [("population", "number")])
        args = dict(tag=sid, name="settlement", parent=None, fields=w["fields"], advanced=True,
                    color="#336699", cost="2", passable=1, elevation="3", obstructed=1,
                    hasIcon=w["hasIcon"])
        self.one_step("tags.update", args)
        tag = self.on_engine(lambda e: e.doc.tags[sid])
        self.assertEqual((tag.color, tag.advanced, tag.elevation, tag.obstructed),
                         ("#336699", True, 3, True))
        from hexmap.movement import TRAVEL
        self.assertEqual(tag.movement[TRAVEL], {"cost": 2, "impassable": True})
        n = self.ask("tags.notes", {"tag": sid, "parent": None, "advanced": True, "elevation": "3",
                                    "obstructed": 1, "cost": "x"})
        self.assertEqual(n["elevation"], "Comes to 3. A hex has the highest elevation among its tags.")
        self.assertTrue(n["obstructed"].startswith("Comes to Yes."))
        self.assertEqual(n["movement"], "The cost must be a number, 0 or more (for example 3, or 0.5 "
                                        "for a road).")
        # A child's window says what it inherits.
        city = self.ids["settlement > city"]
        n = self.ask("tags.notes", {"parent": sid, "advanced": False})
        self.assertEqual(n["color"], "No color of its own; inherits #336699 from settlement")
        self.assertEqual(n["elevation"], "Comes to 3, from the parent. A hex has the highest elevation "
                                         "among its tags.")
        self.assertIn("Impassable, like its parent.", n["movement"])
        self.assertTrue(self.ask("tags.window", {"tag": city})["parents"])

    def test_rename_move_and_order(self):
        sid = self.ids["settlement"]
        self.assertEqual(self.ask("tags.rename", {"tag": sid}),
                         {"title": "Rename tag", "prompt": "New name:", "name": "settlement"})
        self.one_step("tags.rename", {"tag": sid, "name": "towns"})
        self.assertEqual(self.on_engine(lambda e: e.doc.tags[sid].name), "towns")
        w = self.ask("tags.parent", {"tag": sid})
        self.assertEqual((w["title"], w["prompt"], w["current"]), ("Change parent", "Move 'towns' under:", None))
        self.assertEqual(w["choices"][0], [None, "(top level)"])
        self.assertNotIn(self.ids["settlement > city"], [c[0] for c in w["choices"]])   # not under itself
        biome = self.ids["biome"]
        self.one_step("tags.parent", {"tag": sid, "parent": biome})
        self.assertEqual(self.on_engine(lambda e: e.doc.path(sid)), "biome > towns")
        self.one_step("tags.parent", {"tag": sid, "parent": None})
        first = self.on_engine(lambda e: list(e.doc.walk())[0])
        self.one_step("tags.order", {"tag": first, "delta": 1})
        self.assertNotEqual(self.on_engine(lambda e: list(e.doc.walk())[0]), first)

    def test_delete_asks_first_with_todays_words(self):
        sid = self.ids["settlement"]
        today = json.loads(read("docs", "planning", "legacy-inventory",
                                "tag-window-delete.json"))["words"][0]["text"]
        got = self.ask("tags.delete", {"tag": sid})
        self.assertEqual((got["ask"]["title"], got["ask"]["text"]), ("Delete tag", today))
        self.assertTrue(self.on_engine(lambda e: sid in e.doc.tags))
        self.one_step("tags.delete", {"tag": sid, "sure": True})
        self.assertFalse(self.on_engine(lambda e: sid in e.doc.tags))

    def test_this_map_and_the_library(self):
        dungeon = self.ids["dungeon"]
        self.one_step("tags.map", {"tag": dungeon, "what": "add"})
        self.assertTrue(self.on_engine(lambda e: e.doc.is_in_map(dungeon)))
        self.one_step("tags.map", {"tag": dungeon, "what": "remove"})
        self.assertFalse(self.on_engine(lambda e: e.doc.is_in_map(dungeon)))
        tid = self.ask("tags.create", {"name": "local", "scope": "map"})["tag"]
        self.assertEqual([r["state"] for r in self.tags()["rows"] if r["id"] == tid], ["map"])
        self.one_step("tags.map", {"tag": tid, "what": "promote"})
        self.assertEqual(self.on_engine(lambda e: e.doc.tags[tid].scope), "library")

    def test_priority_moves_and_drags(self):
        city = self.ids["settlement > city"]
        self.one_step("tags.priority", {"tag": city, "delta": -1})
        self.assertEqual(self.on_engine(lambda e: e.doc.priority[0]), city)
        self.one_step("tags.priority", {"tag": city, "index": 3})
        self.assertEqual(self.on_engine(lambda e: e.doc.priority.index(city)), 3)
        self.assertEqual(self.tags()["priority"][3]["id"], city)

    def test_other_modes_refuse_as_today(self):
        from hexmap.modes import ANNOTATE
        self.on_engine(lambda e: setattr(e.screens[self.c.screen], "mode", ANNOTATE))
        t = self.tags()
        self.assertFalse(t["library"])
        self.assertTrue(t["blocked"])
        r = self.c.request("tags.create", {"name": "x"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], t["blocked"])
        r = self.c.request("tags.priority", {"tag": self.ids["biome"], "delta": -1})
        self.assertFalse(r["ok"])

    def test_a_photo_needs_pillow_and_a_file(self):
        from hexmap import deps
        with mock.patch.object(deps, "pillow_available", return_value=False):
            r = self.c.request("tags.photo", {})
        # The question that offers to install it (14b, tests/test_pillow_offer.py).
        self.assertEqual(r["value"]["pillow"]["text"], "This feature needs Pillow. Install it now?")


class Step1406IconsTest(EngineCase, unittest.TestCase):
    """14.06: the Icons section and Link icon to tag, worked out and run by the engine."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.c = self.screen(hello=False)
        self.snap = self.c.hello()
        self.ruins = self.on_engine(lambda e: next(t for t in e.doc.walk() if e.doc.tags[t].name == "ruins"))

    def ask(self, op, args=None):
        r = self.c.request(op, args or {})
        self.assertTrue(r["ok"], (op, r))
        return r.get("value")

    def test_the_section_and_the_menu_as_today(self):
        strip = self.snap["iconStrip"]
        self.assertEqual(strip["stampText"], "Star")
        self.assertEqual(strip["about"][0], "Pick icons in the Icon Tool's strip, or drag one onto the map.")
        today = json.loads(read("docs", "planning", "legacy-inventory", "section-icons.json"))["menus"]
        m = self.ask("icons.link_menu")
        self.assertEqual([m["stamp"]["label"]] + [p["name"] for p in m["palettes"]],
                         today["Link icon to tag"])
        self.assertTrue(m["defs"])   # the pictures' shapes come with it
        self.assertEqual(m["palettes"][0]["items"][0]["label"][-3:], "...")

    def test_the_window_as_today(self):
        today = json.loads(read("docs", "planning", "legacy-inventory",
                                "link-icon-to-tag-window.json"))["words"]
        w = self.ask("icons.link_window", {"icon": self.snap["iconStrip"]["stamp"]})
        self.assertEqual(w["head"], today[0]["text"])
        self.assertEqual(w["note"], today[-5]["text"])
        self.assertEqual((w["title"], w["tags"]), ("Link icon to tag", []))

    def test_a_built_in_icon_is_copied_and_the_hexes_asked_about(self):
        star = self.snap["iconStrip"]["stamp"]
        got = self.ask("icons.link", {"icon": star, "tags": [self.ruins]})
        self.assertEqual(got["question"]["text"], "Also add “ruins” to the 2 hexes that already have this "
                         "icon?\n\nYes links them to this icon, so they get all its tags. You can undo this.")
        self.assertFalse(self.on_engine(lambda e: any(p.name == "Shapes (copy)" for p in e.doc.icon_palettes)))
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        copy = self.ask("icons.link", {"icon": star, "tags": [self.ruins], "link": True})["icon"]
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 2)   # as today
        self.assertEqual(self.on_engine(lambda e: (e.doc.palette_of_icon(copy).name,
                                                   e.doc.palette_icon(copy).carried_tags)),
                         ("Shapes (copy)", [self.ruins]))
        # The Icon Tool held the built-in star: it holds the copy's now.
        self.assertEqual(self.on_engine(lambda e: e.screens[self.c.screen].stamp_icon), copy)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.unlinked_icons(copy))), 0)
        # Ticking nothing on a built-in icon changes nothing.
        self.assertIsNone(self.ask("icons.link", {"icon": star, "tags": []}))

    def test_no_keeps_the_hexes_as_they_are(self):
        star = self.snap["iconStrip"]["stamp"]
        copy = self.ask("icons.link", {"icon": star, "tags": [self.ruins], "link": False})["icon"]
        self.assertEqual(self.on_engine(lambda e: len(e.doc.unlinked_icons(copy))), 2)

    def test_showcase_refuses_it(self):
        from hexmap.modes import SHOWCASE
        self.on_engine(lambda e: setattr(e.screens[self.c.screen], "mode", SHOWCASE))
        r = self.c.request("icons.link_window", {"icon": self.snap["iconStrip"]["stamp"]})
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"])


class Step1407DetailsTest(EngineCase, unittest.TestCase):
    """14.07: Hex details' Coordinates, Name, Tags and Notes, worked out and run by the
    engine (door_details.py)."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.h = list(self.hs[20])
        self.c = self.screen(hello=False)
        self.c.hello()

    def ask(self, op, args=None):
        r = self.c.request(op, args or {})
        self.assertTrue(r["ok"], (op, r))
        return r.get("value")

    def of(self, hexes, **kw):
        return self.ask("details.of", dict(hexes=hexes, **kw))

    def steps(self):
        return self.on_engine(lambda e: len(e.doc.history.undo_stack))

    def test_one_hex_as_today(self):
        d = self.of([self.h], style="Axial", radius=2)
        self.assertEqual(d["lines"], ["Hex (8, 1)"])
        self.assertEqual(d["more"][0], "axial    (8, 1)")
        self.assertEqual(d["more"][-1].split(" within ")[1], "2")
        self.assertEqual(d["name"], ["Ironhold (Château du Nord)", False])
        self.assertEqual(d["attachment"], ["https://example.com/ironhold", False])
        self.assertEqual(d["notes"], ["Line one\nLine two", False])
        city = self.on_engine(lambda e: next(t for t in e.doc.walk() if e.doc.path(t) == "settlement > city"))
        settlement = self.on_engine(lambda e: e.doc.tags[city].parent)
        self.assertEqual(d["tags"]["rows"][city]["state"], "on")
        self.assertEqual(d["tags"]["rows"][settlement]["state"], "implied")
        self.assertIn(city, d["tags"]["open"])
        self.assertTrue(d["tags"]["inherit"])   # a Scale above: Use the big hex's paint and tags
        self.assertEqual(d["library"], "")
        self.assertEqual(self.of([self.h], style="Offset")["lines"][0].startswith("Hex ("), True)

    def test_several_hexes_and_none(self):
        hexes = [list(self.hs[i]) for i in (18, 19, 20)]
        d = self.of(hexes, anchor=hexes[0])
        self.assertEqual(d["lines"], ["3 hexes selected", f"last clicked ({hexes[0][0]}, {hexes[0][1]})",
                                      "Edits apply to all of them."])
        self.assertEqual(d["name"], ["", True])
        self.assertEqual(self.of([])["placeholder"],
                         "Select a hex to see and edit its details. Ctrl+click, Ctrl+drag or "
                         "Shift+drag selects several at once.")
        self.assertEqual(self.of([], fixed=True)["placeholder"],
                         "The hex this window was opened for is no longer in the grid.")

    def test_typing_is_one_undo_step(self):
        before = self.steps()
        for text in ("I", "Ir", "Iron"):
            self.ask("details.set", {"hexes": [self.h], "what": "name", "value": text})
        self.ask("details.seal")
        self.assertEqual(self.steps(), before + 1)
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[tuple(self.h)].name), "Iron")
        self.ask("details.set", {"hexes": [self.h], "what": "notes", "value": "x"})
        self.ask("details.seal")
        self.assertEqual(self.steps(), before + 2)
        self.ask("details.set", {"hexes": [self.h], "what": "attachment", "value": "", "merge": False})
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[tuple(self.h)].attachment), "")

    def test_ticking_a_tag(self):
        dungeon = self.on_engine(lambda e: next(t for t in e.doc.walk() if e.doc.tags[t].name == "dungeon"))
        self.ask("details.tag", {"hexes": [self.h], "tag": dungeon})
        self.assertIn(dungeon, self.on_engine(lambda e: e.doc.cells[tuple(self.h)].tags))
        self.assertEqual(self.of([self.h])["tags"]["rows"][dungeon]["state"], "on")
        self.ask("details.tag", {"hexes": [self.h], "tag": dungeon})
        self.assertNotIn(dungeon, self.on_engine(lambda e: e.doc.cells[tuple(self.h)].tags))
        items = self.ask("details.tag_menu", {"hexes": [self.h], "tag": dungeon})["items"]
        self.assertEqual([i["label"] for i in items][:2], ["New top-level tag...",
                                                          "New child tag under “dungeon”..."])

    def test_the_big_hex_and_the_attachment(self):
        before = self.steps()
        self.ask("details.inherit", {"hexes": [self.h]})
        self.assertEqual(self.steps(), before + 1)
        self.assertEqual(self.ask("details.open", {"target": ""}), {"note": "There is no attachment to open."})
        got = self.ask("details.open", {"target": "/no/such/file.pdf"})
        self.assertEqual(got["tell"]["title"], "File not found")

    def test_the_settings_it_keeps(self):
        for key, value in (("details_sections", {"order": ["Tags", "Name"], "folded": ["Notes"]}),
                           ("details_split", 0.4), ("details_more", True),
                           ("right_collapsed", True), ("right_width", 420)):
            r = self.c.request("setting", {"key": key, "value": value})
            self.assertTrue(r["ok"], (key, r))
        self.assertFalse(self.c.request("setting", {"key": "details_split", "value": 3})["ok"])


class Step1408DetailsTest(EngineCase, unittest.TestCase):
    """14.08: Hex details' Fields, Icons and Portals, and Open in window's title, worked out
    and run by the engine (door_details.py)."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.h = list(self.hs[20])
        self.c = self.screen(hello=False)
        self.c.hello()

    def ask(self, op, args=None):
        r = self.c.request(op, args or {})
        self.assertTrue(r["ok"], (op, r))
        return r.get("value")

    def of(self, hexes=None):
        return self.ask("details.of", {"hexes": hexes or [self.h]})

    def steps(self):
        return self.on_engine(lambda e: len(e.doc.history.undo_stack))

    def test_fields_as_today(self):
        f = self.of()["fields"]
        self.assertEqual([(g["title"], [(x["name"], x["value"]) for x in g["fields"]]) for g in f["groups"]],
                         [("settlement", [("population", "1200")])])
        self.assertEqual(f["note"], "")
        hexes = [list(self.hs[i]) for i in (20, 30, 40)]   # the inventory's
        self.assertEqual(self.of(hexes)["fields"]["note"], "No fields yet. Tags with fields add them "
                         "here. 3 more fields not shared by all selected hexes.")
        self.assertEqual(self.of()["title"], "Ironhold (Château du Nord) (8, 1) - Hex details")

    def test_typing_a_field(self):
        fid = self.of()["fields"]["groups"][0]["fields"][0]["id"]
        before = self.steps()
        self.ask("details.field", {"hexes": [self.h], "field": fid, "value": "15"})
        self.ask("details.field", {"hexes": [self.h], "field": fid, "value": "1500"})
        self.assertEqual(self.ask("details.field", {"hexes": [self.h], "field": fid, "value": "x"}),
                         {"invalid": True})
        self.ask("details.seal")
        self.assertEqual(self.steps(), before + 1)
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[tuple(self.h)].fields[fid]), 1500)

    def test_new_hex_field_this_hex_and_some(self):
        w = self.ask("details.field_window", {"hexes": [self.h]})
        self.assertEqual((w["title"], w["apply"]), ("New hex field", "Apply to other hexes?"))
        self.assertEqual([r[1] for r in w["reaches"]], ["No", "All", "Some"])
        self.assertEqual(w["levels"][0][2], "Only hexes on Surface")
        self.assertEqual(self.ask("details.field_add", {"hexes": [self.h], "name": ""}),
                         {"error": "A field needs a name."})
        fid = self.ask("details.field_add", {"hexes": [self.h], "name": "guards", "type": "number"})["field"]
        groups = self.of()["fields"]["groups"]
        self.assertEqual((groups[-1]["title"], groups[-1]["fields"][0]["remove"]), ("This hex only", "local"))
        self.ask("details.field_remove", {"hexes": [self.h], "field": fid})
        self.assertNotIn("This hex only", [g["title"] for g in self.of()["fields"]["groups"]])
        n = self.ask("details.field_count", {"hexes": [self.h], "reach": "all", "level": "each"})["apply"]
        self.assertRegex(n, r"^Apply to \d+ other hex(es)?\?$")
        biome = self.on_engine(lambda e: next(t for t in e.doc.walk() if e.doc.tags[t].name == "biome"))
        fid = self.ask("details.field_add", {"hexes": [self.h], "name": "season", "type": "choice",
                                             "options": "wet\ndry", "reach": "some", "tags": [biome],
                                             "level": "each"})["field"]
        got = self.ask("details.field_remove", {"hexes": [self.h], "field": fid})
        self.assertEqual(got["choose"]["text"], "Remove “season” from every hex it was given to?")
        self.assertEqual([b[0] for b in got["choose"]["buttons"]], ["Cancel", "Only this hex", "Every hex"])
        self.ask("details.field_remove", {"hexes": [self.h], "field": fid, "how": "every"})
        self.assertIsNone(self.on_engine(lambda e: e.doc.field_rule(fid)))

    def test_icons_own_and_inherited(self):
        h = list(self.hs[3])
        ic = self.of([h])["icons"]
        self.assertTrue(ic["single"])
        self.assertEqual(self.of([self.h, h])["icons"]["note"], "Select a single hex to edit its icons.")
        own = [r for r in ic["rows"] if not r["inherited"]]
        if own:
            before = self.steps()
            self.ask("details.icon_delete", {"hexes": [h], "icon": own[0]["id"]})
            self.assertEqual(self.steps(), before + 1)

    def test_portals_made_marked_and_removed(self):
        caves = self.on_engine(lambda e: e.doc.levels[1].id)
        w = self.ask("details.portal_window", {"hexes": [self.h], "style": "Axial"})
        self.assertEqual(w["head"], "A portal from hex (8, 1) on Surface to:")
        self.assertEqual(w["level"], caves)
        m = self.ask("details.portal_map", {"level": caves})
        self.assertTrue(m["hexes"])
        self.assertEqual(self.ask("details.portal_chosen", {"level": caves, "h": self.h})["text"],
                         "Chosen: Caves (8, 1)")
        here = self.on_engine(lambda e: e.doc.sheet.level)
        self.assertEqual(self.ask("details.portal_add", {"hexes": [self.h], "level": here,
                                                         "chosen": self.h})["error"],
                         "Choose another hex: a portal can't lead from a hex to itself.")
        self.assertEqual(self.ask("details.portal_add", {"hexes": [self.h], "level": caves,
                                                         "coords": "x", "style": "Axial"})["error"],
                         "Type axial q, r as whole numbers, like 3, -1.")
        self.assertTrue(self.ask("details.portal_add", {"hexes": [self.h], "level": caves,
                                                        "chosen": self.h})["made"])
        p = self.of()["portals"]
        self.assertEqual([r["text"] for r in p["rows"]], ["Portal: Caves (8, 1)"])
        self.assertEqual(p["note"], "Go (or double-click) goes to the hex at the portal's other end.")
        end = p["rows"][0]["end"]
        mw = self.ask("details.marker_window", {"hexes": [self.h], "end": end})
        self.assertEqual((mw["title"], mw["note"], mw["random"]),
                         ("Portal marker", "Both ends of the portal show it.", None))
        before = self.steps()
        self.ask("details.marker_set", {"hexes": [self.h], "end": end, "shape": mw["shape"], "color": "#ff0000"})
        self.assertEqual(self.steps(), before + 1)
        self.assertEqual(self.of()["portals"]["rows"][0]["color"], "#ff0000")
        went = self.ask("details.portal_go", {"hexes": [self.h], "end": end})
        self.assertEqual(went["center"], self.h)
        self.assertEqual(self.on_engine(lambda e: e.doc.sheet.level), caves)


class Step1409ModesTest(EngineCase, unittest.TestCase):
    """14.09: the modes, what each allows, the mode remembered, and Showcase's card."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.h = list(self.hs[20])
        self.c = self.screen(hello=False)
        self.snap = self.c.hello()

    def ask(self, op, args=None):
        r = self.c.request(op, args or {})
        self.assertTrue(r["ok"], (op, r))
        return r.get("value")

    def mode(self):
        return self.on_engine(lambda e: e.screens[self.c.screen].mode)

    def test_the_modes_and_what_each_allows(self):
        self.assertEqual(self.snap["mode"], "paint")
        self.assertEqual(self.ask("mode.set", {"mode": "annotate"}), {"mode": "annotate"})
        self.assertEqual(self.mode(), "annotate")
        r = self.c.request("layers.add", {"below": True, "name": "Mines"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "Changing the Levels, Scales or image layers is only available "
                                     "in Paint mode (F1).")
        self.assertTrue(self.c.request("details.set", {"hexes": [self.h], "what": "name",
                                                       "value": "Keep"})["ok"])
        got = self.ask("mode.set", {"mode": "showcase"})
        self.assertEqual(got["note"], "Showcase: Esc leaves, Tab goes to the next mode, Ctrl+F finds.")
        r = self.c.request("details.set", {"hexes": [self.h], "what": "name", "value": "x"})
        self.assertEqual((r["ok"], r["error"]), (False, "Showcase is view-only. Press Esc to leave it."))
        # Esc leaves Showcase for the mode it came from.
        self.assertEqual(self.ask("mode.leave_showcase"), {"mode": "annotate"})
        self.assertIsNone(self.ask("mode.leave_showcase"))
        self.assertFalse(self.c.request("mode.set", {"mode": "nowhere"})["ok"])

    def test_what_each_mode_holds_back(self):
        self.assertEqual(self.snap["modeRules"], {
            "paintOnly": ["view.labels", "edit.clear_paint", "edit.palettes", "edit.icon_palettes",
                          "edit.path_styles", "edit.placeholder", "edit.rules"],
            "showcaseOff": ["edit.redo", "edit.undo", "file.export", "file.new", "file.open",
                            "file.save", "file.save_as"]})
        self.assertIsNone(self.ask("mode.refused", {"cid": "view.labels"}))
        self.ask("mode.set", {"mode": "annotate"})
        self.assertEqual(self.ask("mode.refused", {"cid": "view.labels"}),
                         {"note": "Coordinate labels are hidden in Annotate and Showcase."})
        self.assertEqual(self.ask("mode.refused", {"cid": "edit.clear_paint"}),
                         {"note": "Clearing all paint is only available in Paint mode (F1)."})
        self.assertIsNone(self.ask("mode.refused", {"cid": "file.save"}))
        self.assertIsNone(self.ask("mode.refused", {"cid": "tool.erase"}))
        self.ask("mode.set", {"mode": "showcase"})
        self.assertEqual(self.ask("mode.refused", {"cid": "file.save"}),
                         {"note": "File commands are back when you leave Showcase (Esc)."})
        self.assertEqual(self.ask("mode.refused", {"cid": "tool.erase"}),
                         {"note": "Showcase is view-only. Press Esc to leave it."})
        self.assertEqual(self.ask("mode.refused", {"cid": "edit.undo"}),
                         {"note": "Showcase is view-only. Press Esc to leave it."})
        self.assertIsNone(self.ask("mode.refused", {"cid": "tool.select"}))
        self.assertIsNone(self.ask("mode.refused", {"cid": "find.focus"}))
        # The engine refuses an undo in Showcase too.
        r = self.c.request("undo")
        self.assertEqual((r["ok"], r["error"]), (False, "Showcase is view-only. Press Esc to leave it."))

    def test_the_mode_is_remembered_but_not_showcase(self):
        self.ask("mode.set", {"mode": "annotate"})
        self.assertEqual(self.on_engine(lambda e: e.settings.get("mode")), "annotate")
        self.ask("mode.set", {"mode": "showcase"})
        self.assertEqual(self.on_engine(lambda e: e.settings.get("mode")), "annotate")
        from hexmap import door_modes
        self.assertEqual(self.on_engine(door_modes.start_mode), "annotate")
        self.on_engine(lambda e: e.settings.set("mode", "showcase"))
        self.assertEqual(self.on_engine(door_modes.start_mode), "paint")

    def test_the_change_says_the_mode(self):
        self.c.request("mode.set", {"mode": "annotate"})
        got = [m for m in self.c.numbered if "mode" in m] or [
            self.c.pump(lambda m: m.get("t") == "change" and "mode" in m)]
        self.assertEqual(got[-1]["mode"], "annotate")

    def test_showcases_card_as_today(self):
        today = json.loads(read("docs", "planning", "legacy-inventory", "showcase-card.json"))["words"]
        words = [w["text"] for w in today]
        card = self.ask("card.hex", {"h": self.h, "count": 1})
        self.assertEqual(card["title"], words[3])
        self.assertEqual(card["coords"], words[4])
        self.assertEqual([t["path"] for t in card["tags"]], [words[5]])
        self.assertEqual(card["lines"], [words[6]])
        self.assertEqual(card["attachment"], words[7])
        self.assertEqual(card["notes"], words[11])
        self.assertEqual(self.ask("card.hex", {"h": self.h, "count": 3})["note"],
                         "3 hexes selected. This is the last one clicked.")


class Step1410AnnotateToolbarTest(EngineCase, unittest.TestCase):
    """14.10: Annotate's toolbar and Hex details remembered, under the old screen's keys."""

    def setUp(self):
        super().setUp()
        self.c = self.screen(hello=False)
        self.c.hello()

    def test_its_place_fold_and_width_are_kept(self):
        ok = {"x": 40, "y": 30, "collapsed": True, "width": 620}
        self.assertTrue(self.c.request("setting", {"key": "annotate_toolbar", "value": ok})["ok"])
        self.assertEqual(self.on_engine(lambda e: e.settings.get("annotate_toolbar")), ok)
        self.assertTrue(self.c.request("setting", {"key": "annotate_toolbar",
                                                   "value": {"collapsed": False}})["ok"])
        for bad in ({"x": "40", "y": 0}, {"x": 1, "y": 2, "collapsed": "yes"},
                    {"x": 1, "y": 2, "width": -5}, {"x": 1, "y": 2, "z": 3}, [1, 2]):
            self.assertFalse(self.c.request("setting", {"key": "annotate_toolbar", "value": bad})["ok"],
                             bad)
        self.assertTrue(self.c.request("setting", {"key": "annotate_details", "value": False})["ok"])
        self.assertIs(self.on_engine(lambda e: e.settings.get("annotate_details")), False)
        self.assertFalse(self.c.request("setting", {"key": "annotate_details", "value": 0})["ok"])



class Step1411PanelsTest(EngineCase, unittest.TestCase):
    """14.11: the pop-outs kept under the old screen's key; the layout's defaults sent."""

    def test_pop_outs_and_the_defaults(self):
        c = self.screen(hello=False)
        snap = c.hello()
        from hexmap.panel_layout import DEFAULT_SECTION_ORDER, DEFAULT_STASHED_SECTIONS
        self.assertEqual(snap["layoutDefaults"], {"sectionOrder": list(DEFAULT_SECTION_ORDER),
                                                  "stashedSections": list(DEFAULT_STASHED_SECTIONS)})
        ok = {"section:View": {"kind": "float", "geometry": None},
              "details": {"kind": "window", "geometry": "640x480+20+30"}}
        self.assertTrue(c.request("setting", {"key": "popouts", "value": ok})["ok"])
        self.assertEqual(self.on_engine(lambda e: e.settings.get("popouts")), ok)
        for bad in ({"x": {"kind": "docked"}}, {"x": {"kind": "float", "where": 1}},
                    {"x": {"kind": "window", "geometry": 5}}, ["x"]):
            self.assertFalse(c.request("setting", {"key": "popouts", "value": bad})["ok"], bad)
        # A floating panel's size rides with its place, as the old screen keeps it.
        place = {"popout:section:View": {"x": 12, "y": 12, "side": "left", "anchor": "top",
                                         "w": 320, "h": 400}}
        self.assertTrue(c.request("setting", {"key": "floating", "value": place})["ok"])



class Step1412LauncherTest(unittest.TestCase):
    """14.12: one launcher, naming Stage 14 or later (15.16 names Stage 15, test_stage15's
    Step1516LauncherTest) and opening the new screen; a saved map names the stage too."""

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def test_stage_14_or_later(self):
        with open(os.path.join(self.ROOT, "launcher", "launcher.rc"), encoding="utf-8") as f:
            rc = f.read()
        n = int(re.search(r"FILEVERSION (\d+),0,0,0", rc).group(1))
        self.assertGreaterEqual(n, 14)
        for needed in (f"FILEVERSION {n},0,0,0", f'"FileDescription", "Hexplore launcher (Stage {n})"',
                       f'"ProductVersion", "Stage {n}"'):
            self.assertIn(needed, rc)
        from hexmap import storage
        m = re.match(r"^Hexplore \(stage (\d+)\)$", storage.APP_NAME)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(int(m.group(1)), 14)
        self.assertFalse(os.path.exists(os.path.join(self.ROOT, "Click here to start (new screen).exe")))
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        exe = os.path.join(self.ROOT, "Click here to start.exe")
        if not os.path.exists(exe):
            self.skipTest("the launcher isn't built here")
        self.assertGreaterEqual(pefile.PE(exe).VS_FIXEDFILEINFO[0].FileVersionMS >> 16, 14)


if __name__ == "__main__":
    unittest.main()
