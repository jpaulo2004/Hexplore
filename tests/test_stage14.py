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
        for path in self.FIND + self.IMAGES:
            self.assertIn(path, agents)
            self.assertIn(path.split("/")[-1], notes)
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


if __name__ == "__main__":
    unittest.main()
