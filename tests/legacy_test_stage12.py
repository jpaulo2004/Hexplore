"""The old screen's tests from `test_stage12.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import os
import shutil
import tempfile
import unittest
import helpers
from hexmap.photos import VOID


class Step1201SnapshotLooksTest(unittest.TestCase):
    """12.01: looks match what the old screen mixed (Renderer.stack_color)."""

    def test_mixed_colors_match_the_old_screen(self):
        from hexmap.looks import Colors, LookBuilder
        from hexmap.legacy_ui.render import Renderer
        from hexmap.visibility import THE_DM, sight_for
        doc = helpers.make_doc()
        doc.add_level("Below", len(doc.levels))
        below = doc.levels[-1].id
        hexes = list(doc.view_order)
        doc.set_paint(hexes[0], "#ff0000")
        doc.set_paint(hexes[1], "air")
        doc.set_paint(hexes[2], VOID)
        doc.show_level(below)
        doc.set_paint(hexes[0], "#0000ff")
        doc.set_paint(hexes[1], "#00ff00")
        doc.set_paint(hexes[3], "#777777")
        doc.show_level("surface")
        doc.set_level_view(below, shown=True, opacity=60)

        class Canvas:
            pass
        r = Renderer(Canvas(), doc, None, None, lambda n: n)
        from hexmap.legacy_ui.render import LevelFills
        r.stack = [(None if lid == doc.sheet.level else
                    LevelFills(lambda lid=lid: doc.level_fills(lid)), op)
                   for lid, op in doc.stack()]
        r.bg = "#0d0f13"
        b = LookBuilder(doc, doc.sheet.key, sight_for(THE_DM), Colors(bg="#0d0f13"))
        for h in hexes[:6]:
            look = b.look(h)
            want = r.stack_color(h, r._own(h), r.bg)
            self.assertEqual(look.get("c", "#262b35"), want, h)


class Step1211BothWaysTest(unittest.TestCase):
    """12.11: maps saved by the new screen open in the old one and the other way round:
    a map with a bit of everything Stage 11 can make, and the user's Starter Map (from
    the project; set HEXPLORE_STARTER_MAP to its path)."""

    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk
            cls.root = tk.Tk()
        except Exception as exc:
            raise unittest.SkipTest(f"no tkinter or display: {exc}")
        cls.tmp = tempfile.mkdtemp(prefix="hexplore12bw-")
        cls._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(cls.tmp, "user_data")
        from hexmap.legacy_ui import app as app_module
        cls.app = app_module.HexMapApp(cls.root)
        app_module.ask_save_changes = lambda *a: "discard"
        from hexmap.door import Engine
        cls.engine = Engine().start()

    @classmethod
    def tearDownClass(cls):
        cls.engine.stop()
        try:
            cls.root.destroy()
        except Exception:
            pass
        if cls._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = cls._env
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def both_ways(self, name, setup=None, path=None):
        from hexmap import storage
        e = self.engine
        if path is not None:
            self.assertIsNone(e.call(lambda e: e.load_path(path)))   # no "Newer map" notice
        else:
            e.call(lambda e: setup(e.doc))
        new_path = os.path.join(self.tmp, f"{name}-new.hexmap")
        self.assertTrue(e.call(lambda e: e.save(new_path)))
        want = e.call(lambda e: storage.map_json_bytes(e.doc))
        # The old screen opens what the new one saved...
        self.assertTrue(self.app.load_path(new_path))
        self.assertEqual(storage.map_json_bytes(self.app.doc), want)
        # ...and the new one what the old one saved.
        old_path = os.path.join(self.tmp, f"{name}-old.hexmap")
        self.assertTrue(self.app._write(old_path))
        e.call(lambda e: e.load_path(old_path))
        self.assertEqual(e.call(lambda e: storage.map_json_bytes(e.doc)), want)
        return want

    def test_a_map_with_everything(self):
        from stage12_helpers import build_everything
        self.both_ways("everything", setup=build_everything)

    def test_the_users_starter_map(self):
        path = os.environ.get("HEXPLORE_STARTER_MAP")
        if not path or not os.path.exists(path):
            self.skipTest("HEXPLORE_STARTER_MAP is not set")
        import hashlib
        with open(path, "rb") as f:
            before = hashlib.sha256(f.read()).hexdigest()
        got = self.both_ways("starter", path=path)
        self.assertGreater(len(got), 1000)
        with open(path, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), before)   # left as it was


class Step1213OldScreenTest(unittest.TestCase):
    """12.13: the old screen keeps its twelve themes; a light one picked in the new
    screen opens it in Color No. 216-190-216 and leaves the choice as it is."""

    def test_a_light_choice_opens_the_old_screen_in_the_default(self):
        try:
            import tkinter as tk
            root = tk.Tk()
        except Exception as exc:
            self.skipTest(f"no tkinter or display: {exc}")
        tmp = tempfile.mkdtemp(prefix="hexplore12old-")
        env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(tmp, "user_data")
        try:
            from hexmap import themes
            from hexmap.settings import Settings, settings_path
            from hexmap.legacy_ui import theme as ui_theme
            from hexmap.legacy_ui.app import HexMapApp
            os.makedirs(os.environ["HEXMAP_USER_DATA"], exist_ok=True)
            s = Settings(settings_path())
            s.set("theme", "a-manns-mint-light")
            s.set("theme_updates", [themes.THEME_UPDATE])
            s.save()
            app = HexMapApp(root)
            root.update()
            self.assertEqual(ui_theme.current.id, themes.DEFAULT_THEME)
            self.assertEqual(app.settings.get("theme"), "a-manns-mint-light")
            app._fill_theme_menu()
            tm = app.theme_menu
            labels = [tm.entrycget(i, "label") for i in range(tm.index("end") + 1)
                      if tm.type(i) == "radiobutton"]
            self.assertEqual(labels, [t.name for t in themes.BUILTIN_THEMES])
            self.assertNotIn("A Mann's Mint (Light)", labels)
            app._save_settings()
            self.assertEqual(Settings(settings_path()).get("theme"), "a-manns-mint-light")
        finally:
            ui_theme.use(themes.CLASSIC)
            root.destroy()
            if env is None:
                os.environ.pop("HEXMAP_USER_DATA", None)
            else:
                os.environ["HEXMAP_USER_DATA"] = env
            shutil.rmtree(tmp, ignore_errors=True)


class Step1214DescribeTest(unittest.TestCase):
    """12.14: the hover window and the status bar say what the old screen says, for every
    hex of a map with everything on it, on each of its Levels and Scales."""

    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk
            cls.root = tk.Tk()
        except Exception as exc:
            raise unittest.SkipTest(f"no tkinter or display: {exc}")
        cls.tmp = tempfile.mkdtemp(prefix="hexplore12desc-")
        cls._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(cls.tmp, "user_data")
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from hexmap.legacy_ui.app import HexMapApp
        from stage12_helpers import build_everything
        d = Document(starter_library())
        build_everything(d)
        d.set_notes([list(d.view_order)[33]], "A long note " * 20)
        cls.path = os.path.join(cls.tmp, "rich.hexmap")
        storage.write_map(cls.path, d)
        cls.app = HexMapApp(cls.root)
        cls.app.load_path(cls.path)
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        from hexmap import themes
        from hexmap.legacy_ui import theme
        theme.use(themes.CLASSIC)
        cls.root.destroy()
        if cls._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = cls._env
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check_sheet(self, kinds=("crossing", "bordering", "endpoints")):
        from hexmap import describe
        app, doc = self.app, self.app.doc
        for kind, var in app.hover_route_vars.items():
            var.set(kind in kinds)
        anchor = list(doc.view_order)[7]
        app.selection.set_many({anchor}, anchor=anchor)
        app._flash = None
        seen = 0
        for h in doc.view_order:
            want = app.hover_content(h)
            got = describe.hover_content(doc, h, set(kinds))
            self.assertEqual(got, want, h)
            app.map_view.hovered = h
            app.update_status_left()
            self.assertEqual(describe.hover_status(doc, h, anchor), app.status_var.get(), h)
            seen += 1
        self.assertEqual(describe.hover_content(doc, None, set(kinds)), {
            "title": "Hover over a hex", "muted_title": True})
        return seen

    def test_every_hex_every_sheet(self):
        from hexmap.sheets import sheet_key
        app, doc = self.app, self.app.doc
        self.assertGreater(self.check_sheet(), 50)
        self.check_sheet(("crossing",))
        caves = doc.levels[-1].id
        doc.show_level(caves)
        self.check_sheet()
        doc.show_sheet(sheet_key(doc.levels[0].id, 1, list(doc.grid_order)[20]))
        self.check_sheet()
        doc.show_sheet(sheet_key(doc.levels[0].id, doc.top_scale, None))
        self.check_sheet()

    def test_route_samples_as_today(self):
        from hexmap import describe
        from hexmap.legacy_ui.hover import route_sample
        from hexmap.route_palettes import BUILTIN_STYLES
        self.assertGreater(len(BUILTIN_STYLES), 10)
        for style in BUILTIN_STYLES:   # every line kind and border
            look = (style.color, style.width, style.line, style.border, style.border_color)
            pts, w, b, pattern = route_sample(look, lambda v: v)
            got = describe.route_sample(look)
            self.assertEqual(got[1:3], (w, b))
            self.assertEqual(got[3], list(pattern) if pattern else None)
            self.assertEqual(got[0], [round(v, 2) for v in pts])
