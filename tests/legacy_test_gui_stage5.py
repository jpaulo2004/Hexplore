"""GUI test for Stage 5: shortcuts, placeholder names, auto-expand, the rule builder
and the range-by-movement overlay.

Rebinding a tool key in the Shortcuts window (with a conflict swap) and the menus,
tooltips and Help following; the keys in Paint and Annotate, ignored in Showcase,
never taken from a text box; muted italic placeholders in the hover window, details
panel and Find results; painting to the edge growing the map without moving the
view; building the Coast rule in the builder with the map updating live; and the
range overlay by movement points.

Runs under Xvfb on Linux; skipped without a display. The tests run in order on one
window, like a person using the app.
"""

import json
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui5-")
SHIFT, CAPS = 0x1, 0x2
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage5GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.model import GridSpec
        from hexmap.modes import ANNOTATE, PAINT, SHOWCASE
        from hexmap.legacy_ui import app as app_module
        cls.GridSpec = GridSpec
        cls.PAINT, cls.ANNOTATE, cls.SHOWCASE = PAINT, ANNOTATE, SHOWCASE
        try:
            cls.root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"no display: {exc}")
        cls.root.geometry("1280x800+0+0")
        cls.app = app_module.HexMapApp(cls.root)
        from helpers import stage7_panels
        stage7_panels(cls.app)   # these tests know Stage 7's left panel (8.01)
        app_module.ask_save_changes = lambda *a: "discard"
        cls.pump(60)

    @classmethod
    def tearDownClass(cls):
        try:
            cls.root.destroy()
        except tk.TclError:
            pass
        shutil.rmtree(TMP, ignore_errors=True)

    @classmethod
    def pump(cls, n=10):
        for _ in range(n):
            cls.root.update()
            time.sleep(0.005)

    def wait(self, seconds=SETTLE):
        end = time.time() + seconds
        while time.time() < end:
            self.root.update()
            time.sleep(0.01)

    @property
    def canvas(self):
        return self.app.map_view.canvas

    def key(self, widget, keysym, state=0):
        widget.focus_force()
        self.pump(2)
        widget.event_generate(f"<KeyPress-{keysym}>", state=state)
        self.pump(3)

    def xy(self, h):
        x, y = self.app.map_view.view.center(h)
        return int(round(x)), int(round(y))

    def drag(self, hexes, state=0):
        c = self.canvas
        x, y = self.xy(hexes[0])
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        for h in hexes[1:]:
            x, y = self.xy(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=state | 0x100)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(3)
        time.sleep(0.5)

    def mode(self, mode):
        self.app.set_mode(mode)
        self.wait(SETTLE if self.SHOWCASE in (mode, self.app._showcase_from) else 0.2)

    def fresh_map(self, spec=None):
        app = self.app
        self.mode(self.PAINT)
        app.new_map()
        d = app.doc
        if spec is not None:
            d.new_map(spec)
            app._sync_grid_controls()
        d.seal_history()
        app.selection.clear()
        app.selection_changed()
        app.tool_var.set("select")
        app._on_tool_change()
        app.fit_view()
        self.pump(10)
        return d

    # ------------------------------------------------------------ 1. shortcuts
    def test_1_shortcuts(self):
        from hexmap.legacy_ui import shortcuts_window
        app = self.app
        self.fresh_map()
        tool = app.tool_var
        # 9.02: the Orthodox keys.
        for keysym, state, expected in (("2", 0, "paint"), ("1", 0, "select"),
                                        ("Q", CAPS, "erase"), ("W", SHIFT, "path"),
                                        ("3", 0, "stamp"), ("1", 0, "select")):
            self.key(self.canvas, keysym, state)
            self.assertEqual(tool.get(), expected, (keysym, state))

        # Rebind Paint to 1 in the Shortcuts window: Select has 1, so swap.
        app.open_shortcuts()
        self.pump(5)
        win = app.shortcuts_window
        win.tree.selection_set("tool.paint")
        self.pump(2)
        asked = []
        real_key, real_conflict = shortcuts_window.ask_key, shortcuts_window.ask_conflict
        shortcuts_window.ask_key = lambda *a: "1"
        shortcuts_window.ask_conflict = lambda parent, app_, key, other, can_swap, old: (
            asked.append((key, other, can_swap, old)) or "swap")
        try:
            win.set_key()
        finally:
            shortcuts_window.ask_key, shortcuts_window.ask_conflict = real_key, real_conflict
        self.pump(3)
        self.assertEqual(asked, [("1", "tool.select", True, "2")])
        self.assertEqual(win.tree.set("tool.paint", "key"), "1")
        self.assertEqual(win.tree.set("tool.select", "key"), "2")
        self.assertIn("now runs", win.message.cget("text"))
        # Keys, the tooltip, the Help list and settings.json follow.
        self.key(self.canvas, "1")
        self.assertEqual(tool.get(), "paint")
        self.key(self.canvas, "2")
        self.assertEqual(tool.get(), "select")
        self.assertEqual(app.tool_buttons["paint"].tooltip.current_text(),
                         "Swatch Tool (1)")   # renamed in 8.07 and 10.02
        self.assertIn("1: Swatch Tool", app.help_text())
        with open(os.path.join(TMP, "user_data", "settings.json"), encoding="utf-8") as f:
            stored = json.load(f)["shortcuts"]
        self.assertEqual(stored["tool.paint"], ["1"])
        # A menu accelerator follows a change at once.
        win.tree.selection_set("edit.undo")
        self.pump(2)
        shortcuts_window.ask_key = lambda *a: "Ctrl+u"
        try:
            win.set_key()
        finally:
            shortcuts_window.ask_key = real_key
        self.assertEqual(app.edit_menu.entrycget(0, "accelerator"), "Ctrl+U")
        win.close()

        # A letter typed in a text box is text.
        tool.set("select")
        self.key(app.find.entry, "q")
        self.assertEqual(tool.get(), "select")
        self.assertEqual(app.find.search_var.get(), "q")
        app.find.search_var.set("")

        # Annotate: the same keys, and its floating toolbar's tooltips show them.
        self.mode(self.ANNOTATE)
        self.key(self.canvas, "4")
        self.assertEqual(tool.get(), "move")   # 10.01
        self.key(self.canvas, "1")   # Paint's since the swap above
        self.assertEqual(tool.get(), "paint")
        # Showcase ignores tool keys.
        self.mode(self.SHOWCASE)
        before = tool.get()
        self.key(self.canvas, "w")
        self.assertEqual(tool.get(), before)
        self.mode(self.PAINT)
        app.shortcuts.reset_all()
        self.pump(2)
        self.assertEqual(app.edit_menu.entrycget(0, "accelerator"), "Ctrl+Z")

    # ------------------------------------------------------------ 2. placeholders
    def test_2_placeholders(self):
        app = self.app
        d = self.fresh_map()
        d.assign_tag([(2, 2)], "t_shallow_ocean")
        d.assign_tag([(4, 2)], "t_swamp")
        self.pump(5)
        # The hover window: muted italic, the placeholder text.
        mv = app.map_view
        x, y = self.xy((2, 2))
        self.canvas.event_generate("<Motion>", x=x, y=y)
        self.pump(5)
        card, c = mv.hover_card, self.canvas
        self.assertEqual(c.itemcget(card.title, "text"), "Shallow Water")
        self.assertEqual(c.itemcget(card.title, "font"), str(app.fonts.bold_italic))
        x, y = self.xy((6, 6))
        self.canvas.event_generate("<Motion>", x=x, y=y)
        self.pump(5)
        self.assertEqual(c.itemcget(card.title, "text"), "Hex")
        # The details panel: an empty name box with grey hint text.
        app.selection.set_many({(4, 2)}, anchor=(4, 2))
        app.selection_changed()
        self.wait(0.2)
        box = app.details.name
        self.assertTrue(box.hinting)
        self.assertEqual(box.var.get(), "Swamp")
        self.assertEqual(box.value(), "")
        self.assertEqual(str(box.entry.cget("style")), "Mixed.TEntry")
        self.assertNotIn((4, 2), [h for h, cell in d.cells.items() if cell.name])
        box.entry.focus_force()
        self.pump(3)
        self.assertEqual(box.var.get(), "")
        box.var.set("Mire")
        self.pump(3)
        self.assertEqual(d.cells[(4, 2)].name, "Mire")
        # Find: "shallow water" finds the unnamed hex, listed muted.
        app.find.search_var.set("shallow water")
        self.wait(0.4)
        self.assertEqual(app.find.results, [(2, 2)])
        self.assertTrue(app.find.result_list.get(0).startswith("Shallow Water"))
        from hexmap.legacy_ui.theme import MUTED
        self.assertEqual(str(app.find.result_list.itemcget(0, "foreground")), MUTED)
        app.find.search_var.set("")
        self.wait(0.3)

    # ------------------------------------------------------------ 3. auto-expand
    def test_3_auto_expand(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 8))
        self.assertTrue(app.auto_expand_var.get())
        mv = app.map_view
        before = self.xy((5, 4))
        app.tool_var.set("paint")
        app._on_tool_change()
        app.current_fill = "#cc4444"
        self.drag([(1, 3), (0, 3)])    # along the left edge
        self.assertEqual(d.grid.origin, (-3, 0))
        self.assertEqual(d.grid.columns, 15)
        self.assertEqual(self.xy((5, 4)), before, "the view must not jump")
        added = [h for h in d.grid_order if h not in self.GridSpec(
            "Rectangle", True, 12, 8).hexes()]
        self.assertTrue(added)
        self.assertTrue(all(h in mv.renderer.cell_items for h in added), "new hexes are drawn")
        self.assertEqual(app.width_var.get(), 15)
        d.undo()
        self.pump(5)
        self.assertEqual((d.grid.origin, d.grid.columns), ((0, 0), 12))
        # Erase never grows the map; Annotate strokes do; Showcase never paints.
        app.tool_var.set("erase")
        self.drag([(1, 3), (0, 3)])
        self.assertEqual(d.grid.columns, 12)
        self.mode(self.ANNOTATE)
        app.tool_var.set("paint")
        self.drag([(1, 3), (0, 3)])
        self.assertEqual(d.grid.columns, 15)
        self.mode(self.PAINT)
        # A hexagon becomes free-form; the Shape dropdown says so.
        d = self.fresh_map(self.GridSpec("Hexagon", True, radius=4))
        app.tool_var.set("paint")
        self.drag([(3, 0), (4, 0)])
        self.assertEqual(d.grid.shape, "Free-form")
        self.assertEqual(app.shape_var.get(), "Free-form")
        self.assertIn("disabled", app.spin_r.state())
        # Off: nothing grows.
        app.toggle_auto_expand()
        n = len(d.grid_order)
        self.drag([(7, 0), (8, 0)] if (8, 0) in d.grid_set else [(7, 0)])
        self.assertEqual(len(d.grid_order), n)
        app.toggle_auto_expand()
        self.assertTrue(app.auto_expand_var.get())

    # ------------------------------------------------------------ 4. rule builder
    def test_4_rule_builder(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        d.assign_tag([(3, 3), (4, 3)], "t_ocean")
        d.assign_tag([(5, 3), (6, 3), (2, 3)], "t_grassland")
        # Stage 7: coast is a starter tag (the one the example Coast rule adds).
        coast = "t_coast"
        d.update_tag(coast, color="#ffd54f", advanced=True)
        d.seal_history()
        app.open_rules_editor()
        self.pump(5)
        rw = app.rules_window
        rw.new_rule()
        self.pump(5)
        rw.name_var.set("Coast")

        def rows():
            # The top group: its heading, one frame per condition, then the add buttons.
            return rw.cond_frame.winfo_children()[0].winfo_children()[1:-1]

        def choose(box, value):
            box.set(value)
            box.event_generate("<<ComboboxSelected>>")
            self.pump(5)

        # WHEN this hex has biome
        r0 = rows()[0].winfo_children()
        choose(r0[1], "has")
        choose(r0[2], "biome")
        # AND this hex doesn't have water
        add_buttons = rw.cond_frame.winfo_children()[0].winfo_children()[-1].winfo_children()
        add_buttons[0].invoke()
        self.pump(5)
        r1 = rows()[1].winfo_children()
        choose(r1[1], "doesn't have")
        choose(r1[2], "biome > water")
        # AND any neighbor has water
        add_buttons = rw.cond_frame.winfo_children()[0].winfo_children()[-1].winfo_children()
        add_buttons[0].invoke()
        self.pump(5)
        choose(rows()[2].winfo_children()[0], "Neighbors")
        r2 = rows()[2].winfo_children()
        self.assertEqual(r2[1].get(), "any")
        choose(r2[4], "biome > water")
        self.assertEqual(d.auto, {}, "no tag to add yet")
        # THEN add coast: the map updates live.
        choose(rw.then_cb, "coast")
        self.wait(0.4)
        self.assertEqual(set(d.auto), {(2, 3), (5, 3)})
        self.assertEqual(d.fill_info((5, 3)), ("#ffd54f", coast))
        self.assertEqual(app.renderer.canvas.itemcget(app.renderer.cell_items[(5, 3)], "fill"),
                         app.renderer.display_colors((5, 3))[0])
        self.assertIn("Adds “coast” to 2 hexes", rw.status.cget("text"))
        # Live: painting water next to (6, 3) makes it coast too.
        d.assign_tag([(7, 3)], "t_ocean")
        self.pump(5)
        self.assertIn((6, 3), d.auto)
        # Stage 7: closing asks "Commit these changes?"; Yes keeps them.
        from hexmap.legacy_ui import rules_window
        ask = rules_window.messagebox.askyesnocancel
        rules_window.messagebox.askyesnocancel = lambda *a, **k: True
        try:
            rw.close()
        finally:
            rules_window.messagebox.askyesnocancel = ask
        self.pump(3)
        self.assertEqual(d.rules[0].name, "Coast")
        # The details checklist marks the rule tag, and Block takes it off one hex.
        app.selection.set_many({(5, 3)}, anchor=(5, 3))
        app.selection_changed()
        self.wait(0.2)
        self.assertIn(coast, app.details._rule_rows)
        self.assertIn("Coast", app.details._rule_rows[coast])
        app.details._override(coast, "block")
        self.pump(3)
        self.assertNotIn((5, 3), d.auto)
        d.undo()
        self.assertIn((5, 3), d.auto)
        # The Showcase card shows the badge.
        self.mode(self.SHOWCASE)
        app.selection.set_many({(5, 3)}, anchor=(5, 3))
        app.selection_changed()
        self.wait(0.3)
        self.assertIn("coast auto", app.column.card.tag_text())
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 5. range by movement
    def test_5_range_by_movement(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        d.update_tag("t_swamp", movement={"walk": {"cost": 3}}, advanced=True)
        d.update_tag("t_mountain", movement={"walk": {"impassable": True}}, advanced=True)
        d.assign_tag([(4, 2)], "t_swamp")
        d.assign_tag([(2, 3)], "t_mountain")
        app.selection.set_many({(3, 3)}, anchor=(3, 3))
        app.selection_changed()
        app.range_radius_var.set(2)
        app.range_var.set(True)
        app._sync_overlays()
        self.pump(5)
        from hexmap.hexmath import hex_range
        from hexmap.movement import reachable
        steps = [h for h in hex_range((3, 3), 2) if h in d.grid_set]
        sel_items = len(self.canvas.find_withtag("sel"))
        app.range_mode_var.set("By movement")
        app._sync_overlays()
        self.pump(5)
        by_move = reachable(d, (3, 3), 2)
        self.assertNotIn((4, 2), by_move)
        self.assertNotIn((2, 3), by_move)
        self.assertLess(len(by_move), len(steps))
        self.assertEqual(sel_items - len(self.canvas.find_withtag("sel")),
                         len(steps) - len(by_move))
        # Costs follow the map: a cheaper default reaches further. (The Overlays
        # section's Default move cost box is parked from 11.02; the map's value counts.)
        d.set_default_cost(0.5)
        self.pump(10)
        self.assertGreater(len(reachable(d, (3, 3), 2)), len(by_move))
        app.range_var.set(False)
        app.range_mode_var.set("Steps")
        app._sync_overlays()


if __name__ == "__main__":
    unittest.main()
