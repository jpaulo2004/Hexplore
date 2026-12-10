"""GUI test for Stage 13's one change to the old screen besides 13.00 and 13.02: its
Edit > Shortcuts... lists "Hold to freeze hover" (13.09), so its key can be changed
there, and holding the key does nothing in the old screen.

Runs under Xvfb on Linux; skipped without a display.
"""

import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui13-")

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage13GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        cls.old_data = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.legacy_ui import app as app_module
        try:
            cls.root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"no display: {exc}")
        cls.root.geometry("1280x800+0+0")
        cls.app = app_module.HexMapApp(cls.root)
        app_module.ask_save_changes = lambda *a: "discard"
        cls.pump(60)

    @classmethod
    def tearDownClass(cls):
        from hexmap import themes
        from hexmap.legacy_ui import theme
        theme.use(themes.CLASSIC)
        try:
            cls.root.destroy()
        except tk.TclError:
            pass
        if cls.old_data is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = cls.old_data
        shutil.rmtree(TMP, ignore_errors=True)

    @classmethod
    def pump(cls, n=10):
        for _ in range(n):
            cls.root.update()
            time.sleep(0.005)

    def test_hold_to_freeze_hover_is_listed_and_does_nothing(self):
        app = self.app
        app.open_shortcuts()
        self.pump(20)
        win = app.shortcuts_window
        tree = win.tree
        rows = {}

        def walk(item):
            for child in tree.get_children(item):
                rows[tree.item(child, "text")] = tree.item(child, "values")
                walk(child)
        walk("")
        self.assertIn("Hold to freeze hover", rows)
        self.assertEqual(rows["Hold to freeze hover"][0], "Space")
        win.destroy()
        app.shortcuts_window = None
        self.pump(5)
        # Holding the key changes nothing here: the tool, the view and the selection.
        mv = app.map_view
        before = (app.tool_var.get(), mv.view.size, sorted(app.selection.hexes))
        self.assertEqual(app.run_command("view.freeze_hover"), "break")
        self.root.focus_force()
        self.root.event_generate("<KeyPress-space>")
        self.root.event_generate("<KeyRelease-space>")
        self.pump(10)
        self.assertEqual((app.tool_var.get(), mv.view.size, sorted(app.selection.hexes)), before)


if __name__ == "__main__":
    unittest.main()
