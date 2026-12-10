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
        for name in ("find.js", "imagehandles.js"):
            self.assertIn("export const BUILT = false", read("hexmap", "screen", name))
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


if __name__ == "__main__":
    unittest.main()
