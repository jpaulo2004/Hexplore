"""GUI smoke test: launch the app, drive the main interactions in code, close cleanly.

Needs a display. On Linux it runs headless under Xvfb:
    xvfb-run -a python3 -m unittest tests.test_gui_smoke
It is skipped when no display is available. Set HEXMAP_SCREENSHOTS to a folder
to save screenshots along the way (Linux, needs ImageMagick's `import`).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui-")
os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")

try:
    import tkinter as tk
except ImportError:  # a Python built without tkinter: nothing to test here
    tk = None
else:
    from hexmap import deps
    from hexmap.legacy_ui import app as app_module
    from hexmap.legacy_ui import dialogs, tag_panel

SHOTS = os.environ.get("HEXMAP_SCREENSHOTS")


class GuiSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        try:
            cls.root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"no display: {exc}")
        cls.root.geometry("1440x860+0+0")
        cls.app = app_module.HexMapApp(cls.root)
        cls.pump(60)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TMP, ignore_errors=True)

    @classmethod
    def pump(cls, n=10):
        for _ in range(n):
            cls.root.update()
            time.sleep(0.005)

    def shot(self, name):
        if SHOTS and shutil.which("import"):
            os.makedirs(SHOTS, exist_ok=True)
            self.pump(10)
            subprocess.run(["import", "-window", "root", os.path.join(SHOTS, name)], check=False)

    def xy(self, h):
        x, y = self.app.map_view.view.center(h)
        return int(round(x)), int(round(y))

    def click(self, h, state=0):
        c = self.app.map_view.canvas
        x, y = self.xy(h)
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(2)

    def drag(self, hexes, state=0):
        c = self.app.map_view.canvas
        x, y = self.xy(hexes[0])
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        for h in hexes[1:]:
            x, y = self.xy(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=state | 0x100)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(2)

    def key(self, keysym, state=0):
        self.app.map_view.canvas.focus_force()
        self.app.map_view.canvas.event_generate("<Key>", keysym=keysym, state=state)
        self.pump(2)

    def item_fill(self, h):
        mv = self.app.map_view
        return mv.canvas.itemcget(mv.renderer.cell_items[h], "fill")

    # The steps run in order and share one window, like a person using the app.
    def test_main_interactions(self):
        app, doc = self.app, self.app.doc
        self.assertTrue(os.path.exists(os.path.join(TMP, "user_data", "tag_library.json")))
        fitted = app.map_view.size
        app.map_view.fit_view()
        self.assertAlmostEqual(app.map_view.size, fitted, delta=0.5,
                               msg="the grid should be fitted to the settled window")
        self.shot("01_start.png")

        # Paint a stroke, with a skipped hex in the middle (interpolation fills it).
        self.key("2")
        self.assertEqual(app.tool_var.get(), "paint")
        app.set_fill("#e57373")
        self.drag([(2, 3), (3, 3), (5, 3)])
        for h in [(2, 3), (3, 3), (4, 3), (5, 3)]:
            self.assertEqual(doc.cells[h].paint, "#e57373")
        self.assertEqual(self.item_fill((4, 3)), "#e57373")
        self.assertTrue(root_title(self).startswith("*"))
        self.key("z", 0x4)  # Ctrl+Z, handled through the root binding
        self.assertNotIn((4, 3), doc.cells)
        self.key("y", 0x4)
        self.assertEqual(doc.cells[(4, 3)].paint, "#e57373")

        # Forest on the painted stroke and around it (the Tag brush went in 10.01: tags go
        # on hexes in Hex details, which calls the same model). Stage 7: tag looks are
        # opt-in (the Advanced switch) and hand paint wins, so forest's color shows only
        # where the stroke wasn't painted.
        doc.update_tag("t_forest", color="#3e8a45", advanced=True)
        doc.assign_tag([(1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3)], "t_forest")
        self.pump(4)
        forest = doc.tags["t_forest"].color
        for h in [(1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3)]:
            self.assertIn("t_forest", doc.cells[h].tags)
        self.assertEqual(self.item_fill((3, 3)), "#e57373", "hand paint wins")
        self.assertEqual(self.item_fill((1, 3)), forest, "the tag's look on unpainted hexes")
        doc.unassign_tag([(6, 3)], "t_forest", with_descendants=True)
        self.pump(4)
        self.assertNotIn("t_forest", doc.cells[(6, 3)].tags if (6, 3) in doc.cells else ())
        self.assertNotEqual(self.item_fill((6, 3)), forest)
        self.assertIn("t_forest", doc.priority)

        # Select, Ctrl+click and box selection.
        self.key("1")
        self.click((8, 5))
        self.assertEqual(app.selection.hexes, {(8, 5)})
        self.click((9, 5), state=0x4)
        self.assertEqual(app.selection.hexes, {(8, 5), (9, 5)})
        self.assertEqual(app.selection.anchor, (9, 5))
        self.click((9, 5), state=0x4)
        self.assertEqual(app.selection.hexes, {(8, 5)})
        c = app.map_view.canvas
        x0, y0 = self.xy((2, 7))
        x1, y1 = self.xy((4, 8))
        c.event_generate("<ButtonPress-1>", x=x0 - 3, y=y0 - 3, state=0x1)
        c.event_generate("<B1-Motion>", x=x1 + 3, y=y1 + 3, state=0x101)
        c.event_generate("<ButtonRelease-1>", x=x1 + 3, y=y1 + 3, state=0x1)
        self.pump(2)
        self.assertGreaterEqual(len(app.selection.hexes), 4)
        self.key("Escape")
        self.assertEqual(len(app.selection.hexes), 0)

        # A plain drag with Select pans and leaves the selection alone.
        before = list(app.map_view.view.origin)
        x, y = self.xy((8, 5))
        c.event_generate("<ButtonPress-1>", x=x, y=y)
        c.event_generate("<B1-Motion>", x=x + 40, y=y + 10, state=0x100)
        c.event_generate("<ButtonRelease-1>", x=x + 40, y=y + 10)
        self.pump(5)
        self.assertAlmostEqual(app.map_view.view.origin[0] - before[0], 40, delta=1)
        self.assertEqual(len(app.selection.hexes), 0)

        # Details panel: name, tags, fields and notes for one hex.
        self.click((8, 5))
        form = app.details
        form.name.entry.focus_force()
        self.pump(2)
        for text in ("I", "Ir", "Iron", "Ironhold"):
            form.name.var.set(text)
        form.name.on_done()
        self.assertEqual(doc.cells[(8, 5)].name, "Ironhold")
        self.assertEqual(doc.history.undo_label(), "Edit name")
        form._toggle_tag("t_city")
        self.pump(5)
        self.assertIn("t_city", doc.cells[(8, 5)].tags)
        form.refresh()
        self.assertIn("f_population", form._field_widgets)
        pop = form._field_widgets["f_population"]
        pop.bound.var.set("12")
        pop.bound.var.set("1200")
        self.assertEqual(doc.cells[(8, 5)].fields["f_population"], 1200)
        pop.bound.var.set("12x")  # not a number: not stored, entry marked invalid
        self.assertEqual(doc.cells[(8, 5)].fields["f_population"], 1200)
        self.assertEqual(str(pop.widget.cget("style")), "Invalid.TEntry")
        pop.bound.var.set("1200")
        form.notes.text.insert("1.0", "Old dwarf hold.\nTrades iron.")
        self.pump(3)
        self.assertEqual(doc.cells[(8, 5)].notes, "Old dwarf hold.\nTrades iron.")
        app.map_view.canvas.focus_force()
        self.pump(3)
        self.shot("02_details.png")

        # Hover window shows the hex under the cursor and does not block the map.
        x, y = self.xy((8, 5))
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        card = app.map_view.hover_card
        self.assertEqual(c.itemcget(card.title, "text"), "Ironhold")
        # 10.10: the notes in the body, tags and fields in their fold.
        body = c.itemcget(card.body, "text") + "\n" + card.section_text("tags")
        self.assertIn("settlement > city", body)
        self.assertIn("population: 1200", body)
        self.assertIn("Old dwarf hold.", body)
        hx0, hy0, hx1, hy1 = card._rect
        under = app.map_view.view.hex_at((hx0 + hx1) / 2, hy1 - 5)
        c.event_generate("<Motion>", x=int((hx0 + hx1) / 2), y=int(hy1 - 5))
        self.pump(2)
        if under in doc.grid_set:
            self.assertEqual(app.map_view.hovered, under)
        # Drag it by its header (the card resized for the new hex, so measure again).
        hx0, hy0, hx1, hy1 = card._rect
        c.event_generate("<ButtonPress-1>", x=int(hx0 + 30), y=int(hy0 + 8))
        c.event_generate("<B1-Motion>", x=int(hx0 + 130), y=int(hy0 - 92), state=0x100)
        c.event_generate("<ButtonRelease-1>", x=int(hx0 + 130), y=int(hy0 - 92))
        self.pump(2)
        self.assertAlmostEqual(card._rect[0], hx0 + 100, delta=2)
        self.assertEqual(app.settings.get("hover_position"), card.position())
        self.assertEqual(app.selection.hexes, {(8, 5)}, "dragging the card is not a map click")

        # Multi-select editing shows mixed values and edits all at once.
        self.click((9, 5), state=0x4)
        form.refresh()
        self.assertTrue(form.name.mixed)
        self.assertEqual(form.name.var.get(), "(mixed)")
        form._toggle_tag("t_grassland")
        self.assertIn("t_grassland", doc.cells[(9, 5)].tags)
        self.assertIn("t_grassland", doc.cells[(8, 5)].tags)
        self.assertEqual(str(form.tag_tree.item("t_city", "image")[0]),
                         str(form.checklist.images["mixed"]))
        self.assertEqual(str(form.tag_tree.item("t_settlement", "image")[0]),
                         str(form.checklist.images["implied"]))
        doc.undo()
        self.assertNotIn("t_grassland", doc.cells[(9, 5)].tags if (9, 5) in doc.cells else [])

        # Double-click opens the pop-up details window; it stays in sync with the panel.
        self.click((8, 5))
        x, y = self.xy((8, 5))
        for _ in range(2):  # two quick clicks; Tk turns the second into a double-click
            c.event_generate("<ButtonPress-1>", x=x, y=y)
            c.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.pump(5)
        self.assertEqual(app.selection.hexes, {(8, 5)})
        win = app.details_window
        self.assertIsNotNone(win)
        win.form.name.var.set("Ironhold Keep")
        self.pump(5)
        self.assertEqual(form.name.var.get(), "Ironhold Keep")
        win.close()
        self.assertIsNone(app.details_window)

        # Find: search text, tag filter, dim, click a result. Find starts stashed (8.01).
        app.stash.unstash("section:Find")
        self.pump(3)
        find = app.find
        find.search_var.set("forest")
        find.run()
        self.assertEqual(len(find.results), 5)
        find.search_var.set("")
        idx = find._tag_ids.index("t_biome")
        find.tag_list.selection_set(idx)
        app.dim_var.set(True)
        find.run()
        self.assertEqual(len(find.results), 5, "biome finds hexes tagged with its children")
        self.assertTrue(app.renderer.find_hexes)
        self.assertNotEqual(self.item_fill((8, 8)), "#262b35", "unmatched hexes are dimmed")
        self.shot("03_find.png")
        find.result_list.selection_set(0)
        find.result_list.event_generate("<<ListboxSelect>>")
        self.pump(3)
        self.assertEqual(app.selection.hexes, {find.results[0]})
        find.clear()
        self.assertFalse(app.renderer.find_hexes)
        self.assertEqual(self.item_fill((8, 8)), "#262b35")

        # Tag manager: create, recolor, reprioritize, delete with undo.
        tid = doc.create_tag("ruins", None, "map", "#aa66cc", advanced=True)
        self.pump(20)
        self.assertTrue(app.tag_panel.tree.exists(tid))
        doc.assign_tag([(8, 5)], tid)
        self.assertEqual(doc.priority[0], tid)
        self.assertEqual(doc.effective_fill((8, 5)), "#aa66cc")
        app.priority_panel.refresh()
        app.priority_panel.tree.selection_set(tid)
        app.priority_panel.move(1)
        self.assertEqual(doc.priority[1], tid)
        orig_ask = tag_panel.messagebox.askyesno
        asked = []
        tag_panel.messagebox.askyesno = lambda *a, **k: asked.append(a[1]) or True
        try:
            app.tag_panel.select(tid)
            self.pump(2)
            app.tag_panel.delete()
        finally:
            tag_panel.messagebox.askyesno = orig_ask
        self.assertIn("1 hex in this map has it", asked[0])
        self.assertNotIn(tid, doc.tags)
        doc.undo()
        self.assertIn(tid, doc.cells[(8, 5)].tags)
        self.pump(5)

        # Collapsing panels gives the map more room.
        w_before = app.map_view.canvas.winfo_width()
        app.left.toggle()
        app.right.toggle()
        self.pump(10)
        self.assertGreater(app.map_view.canvas.winfo_width(), w_before + 300)
        self.shot("04_collapsed.png")
        app.left.toggle()
        app.right.toggle()
        self.pump(10)

        # Read-only input (for Stage 4): editing tools behave like Select.
        app.map_view.read_only = True
        self.key("2")
        n = len(doc.cells)
        self.drag([(10, 9), (11, 9)])
        self.assertEqual(len(doc.cells), n)
        app.map_view.read_only = False

        # Flipping the orientation keeps data at the same column/row.
        name_cell = doc.cells[(8, 5)].name
        app.orient_var.set("flat")
        app._on_orientation_change()
        self.pump(5)
        moved = [h for h, cell in doc.cells.items() if cell.name == name_cell]
        self.assertEqual(len(moved), 1)
        app.orient_var.set("pointy")
        app._on_orientation_change()
        self.pump(5)
        self.assertEqual(doc.cells[(8, 5)].name, name_cell)

        # Save, start a new map, reopen.
        path = os.path.join(TMP, "test.hexmap")
        orig_save, orig_open = app_module.filedialog.asksaveasfilename, \
            app_module.filedialog.askopenfilename
        app_module.filedialog.asksaveasfilename = lambda **k: path
        app_module.filedialog.askopenfilename = lambda **k: path
        try:
            self.assertTrue(app.save())
            self.assertFalse(doc.dirty)
            self.assertFalse(root_title(self).startswith("*"))
            app.new_map()
            self.assertEqual(len(doc.cells), 0)
            app.open_map()
            self.pump(5)
            self.assertEqual(doc.cells[(8, 5)].name, name_cell)
            self.assertIn("t_forest", doc.cells[(1, 3)].tags)
            self.assertEqual(doc.cells[(8, 5)].fields["f_population"], 1200)

            # Unsaved-changes prompt: Cancel keeps the map open; Don't Save discards.
            doc.set_paint((0, 0), "#ffffff")
            answers = iter([None, "discard"])
            orig_prompt = app_module.ask_save_changes
            app_module.ask_save_changes = lambda *a: next(answers)
            try:
                app.new_map()
                self.assertIn((0, 0), doc.cells)
                app.new_map()
                self.assertNotIn((0, 0), doc.cells)
            finally:
                app_module.ask_save_changes = orig_prompt

            # A version 1 map from the original app opens too.
            v1 = os.path.join(TMP, "old.json")
            with open(v1, "w") as f:
                json.dump({"format": "hex-grid-viewer", "version": 1, "shape": "Hexagon",
                           "orientation": "flat", "columns": 16, "rows": 11, "radius": 4,
                           "cells": [{"q": 0, "r": 0, "color": "#81c784"}]}, f)
            self.assertTrue(app.load_path(v1))
            self.pump(5)
            self.assertEqual(doc.grid.shape, "Hexagon")
            self.assertEqual(doc.cells[(0, 0)].paint, "#81c784")
            self.assertIn("old.json (imported)", root_title(self))
            self.assertIsNone(app.current_path)
        finally:
            app_module.filedialog.asksaveasfilename = orig_save
            app_module.filedialog.askopenfilename = orig_open

        # Pillow install flow with a stand-in pip command.
        ran = []
        orig_job, orig_avail = deps.InstallJob, deps.pillow_available
        deps.InstallJob = lambda: orig_job([sys.executable, "-c", "print('Successfully installed')"])
        deps.pillow_available = lambda: bool(ran) or False
        try:
            app.install_pillow(lambda: ran.append("done"))
            dlg = app._install_dialog
            self.pump(2)
            dlg.job._thread.join(10)
            # Only the main thread touches tkinter: the dialog notices via after().
            self.assertFalse(ran)
            deps.pillow_available = lambda: True
            for _ in range(50):
                self.pump(2)
                if ran:
                    break
            self.assertEqual(ran, ["done"])
            # A failing install shows the manual command.
            errors = []
            orig_err = dialogs.messagebox.showerror
            dialogs.messagebox.showerror = lambda title, msg, **k: errors.append(msg)
            deps.pillow_available = lambda: False
            deps.InstallJob = lambda: orig_job([sys.executable, "-c",
                                                "import sys; print('ERROR: no network'); sys.exit(1)"])
            try:
                app.install_pillow(lambda: ran.append("again"))
                app._install_dialog.job._thread.join(10)
                for _ in range(50):
                    self.pump(2)
                    if errors:
                        break
            finally:
                dialogs.messagebox.showerror = orig_err
            self.assertTrue(errors)
            self.assertIn("ERROR: no network", errors[0])
            self.assertIn(deps.manual_command(), errors[0])
        finally:
            deps.InstallJob, deps.pillow_available = orig_job, orig_avail

        # Closing saves settings and destroys the window.
        app.left.toggle()
        app.quit()
        with open(os.path.join(TMP, "user_data", "settings.json")) as f:
            saved = json.load(f)
        self.assertTrue(saved["left_collapsed"])
        self.assertEqual(saved["hover_position"], card.position())
        with self.assertRaises(tk.TclError):
            self.root.winfo_exists()


def root_title(test):
    return test.root.title()


if __name__ == "__main__":
    unittest.main()
