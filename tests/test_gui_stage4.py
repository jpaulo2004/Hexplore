"""GUI test for Stage 4: the Paint, Annotate and Showcase modes.

Switching by the toolbar switch, the Mode menu, Tab, Shift+Tab and F1 to F3; Tab
keeping its usual job in text boxes and dialogs; Showcase refusing every edit route
while pan, zoom, hover, details, search and selection overlays keep working;
Annotate allowing exactly its list; leaving full screen restoring the window;
unsaved changes and undo carrying across; and the settings that are remembered.

Runs under Xvfb on Linux (with or without a window manager); skipped without a
display. The tests run in order on one window, like a person using the app.
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from helpers import doc_state  # noqa: E402

TMP = tempfile.mkdtemp(prefix="hexmap-gui4-")
HAS_PIL = importlib.util.find_spec("PIL") is not None
SHIFT, CTRL = 0x1, 0x4
SETTLE = 0.9   # seconds: longer than full screen's settling time (fullscreen.SETTLE_MS)

try:
    import tkinter as tk
except ImportError:
    tk = None


class ModesGuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.model import EditBlocked
        from hexmap.modes import ANNOTATE, PAINT, SHOWCASE
        from hexmap.ui import app as app_module
        cls.EditBlocked = EditBlocked
        cls.PAINT, cls.ANNOTATE, cls.SHOWCASE = PAINT, ANNOTATE, SHOWCASE
        cls.app_module = app_module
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
        shutil.rmtree(TMP, ignore_errors=True)

    # ------------------------------------------------------------ helpers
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

    def click(self, h, state=0):
        x, y = self.xy(h)
        self.canvas.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        self.canvas.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(3)
        time.sleep(0.5)   # keep the next press from counting as a double-click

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

    def toast(self):
        t = self.app.toast
        return t.label.cget("text") if t.visible else ""

    def fresh_map(self):
        """Back to Paint with a new map holding a little of everything."""
        app = self.app
        self.mode(self.PAINT)
        app.new_map()
        d = app.doc
        d.set_paint((1, 1), "#e57373")
        d.assign_tag([(2, 2), (3, 2)], "t_forest")
        d.assign_tag([(3, 2)], "t_city")
        d.set_name([(3, 2)], "Ironhold")
        d.set_notes([(3, 2)], "An old dwarf hold.\nTrades iron and salt.")
        d.set_field([(3, 2)], "f_population", 1200)
        d.place_icon([(3, 2)], d.palette_icon("p_star"))
        d.seal_history()
        app.selection.clear()
        app.selection_changed()
        app.tool_var.set("select")
        app._on_tool_change()
        app.fit_view()
        self.pump(10)
        return d

    def ismapped(self, w):
        return bool(w.winfo_ismapped())

    # ------------------------------------------------------------ 1. switching
    def test_1_switching(self):
        app = self.app
        P, A, S = self.PAINT, self.ANNOTATE, self.SHOWCASE
        self.fresh_map()
        self.assertEqual(app.mode, P)
        self.assertTrue(self.ismapped(app.mode_switch))

        # The toolbar switch.
        app.mode_switch.buttons[A].invoke()
        self.pump(5)
        self.assertEqual(app.mode, A)
        self.assertFalse(self.ismapped(app.toolbar), "Annotate hides the toolbar")
        self.assertTrue(self.ismapped(app.annotate_bar.frame))
        self.mode(P)
        app.mode_switch.buttons[S].invoke()
        self.wait()
        self.assertEqual(app.mode, S)
        self.mode(P)

        # Tab cycles forward, Shift+Tab back, and neither moves the focus anywhere
        # but the map: Tk's own Tab handling would move it on to the next widget.
        for expected in (A, S, P):
            self.key(self.canvas, "Tab")
            self.wait(0.2 if expected == A else SETTLE)
            self.assertEqual(app.mode, expected)
            self.assertIs(self.root.focus_get(), self.canvas)
        self.key(self.canvas, "Tab", SHIFT)
        self.wait()
        self.assertEqual(app.mode, S, "Shift+Tab goes backwards")
        self.key(self.canvas, "Tab", SHIFT)
        self.wait()
        self.assertEqual(app.mode, A)
        self.mode(P)
        tree = app.tag_panel.tree
        tree.focus_force()
        self.pump(3)
        following = tree.tk_focusNext()
        self.key(tree, "Tab")
        self.assertEqual(app.mode, A, "Tab from a list switches modes too")
        self.assertIsNot(self.root.focus_get(), following, "and doesn't move to the next widget")
        self.assertIs(self.root.focus_get(), self.canvas)

        # F1, F2, F3 jump straight to a mode, from anywhere, even a text box.
        for keysym, expected in (("F3", S), ("F2", A), ("F1", P), ("F2", A), ("F1", P)):
            self.key(self.canvas, keysym)
            self.wait(SETTLE if S in (expected, app._showcase_from) else 0.2)
            self.assertEqual(app.mode, expected, keysym)
            self.assertEqual(app.mode_var.get(), expected, "the switch follows")
        self.key(app.find.entry, "F2")
        self.assertEqual(app.mode, A)
        self.mode(P)

        # The Mode menu.
        menu = self.root.nametowidget(self.root.nametowidget(self.root.cget("menu"))
                                      .entrycget("Mode", "menu"))
        menu.invoke("Annotate")
        self.pump(5)
        self.assertEqual(app.mode, A)
        menu.invoke("Next Mode")
        self.wait()
        self.assertEqual(app.mode, S)
        self.mode(P)

    # ------------------------------------------------------------ 2. Tab in text
    def test_2_tab_keeps_its_job_in_text_boxes_and_dialogs(self):
        app = self.app
        d = self.fresh_map()
        # An entry: Tab moves to the next widget, the mode stays.
        entry = app.find.entry
        entry.focus_force()
        self.pump(3)
        following = entry.tk_focusNext()
        self.key(entry, "Tab")
        self.assertEqual(app.mode, self.PAINT)
        self.assertIs(self.root.focus_get(), following)
        # A spin box (grid columns) too.
        spin = app.spin_w
        spin.focus_force()
        self.pump(3)
        following = spin.tk_focusNext()
        self.key(spin, "Tab")
        self.assertEqual(app.mode, self.PAINT)
        self.assertIs(self.root.focus_get(), following)
        # The notes box: Tab types a tab.
        self.click((3, 2))
        text = app.details.notes.text
        text.mark_set("insert", "end")
        self.key(text, "Tab")
        self.assertEqual(app.mode, self.PAINT)
        self.assertTrue(d.cells[(3, 2)].notes.endswith("\t"), "Tab typed into the notes")
        d.seal_history()
        d.undo()
        self.assertFalse(d.cells[(3, 2)].notes.endswith("\t"))
        # The details window is a dialog of its own: Tab moves focus inside it, from an
        # entry or from a button, and never switches modes.
        app.open_details_window([(3, 2)])
        self.pump(10)
        win = app.details_window
        for widget in (win.form.name.entry, win.form.icon_buttons[0]):
            widget.focus_force()
            self.pump(3)
            following = widget.tk_focusNext()
            self.key(widget, "Tab")
            self.assertEqual(app.mode, self.PAINT)
            self.assertIs(self.root.focus_get(), following)
        win.close()
        # The Find bar over the map in Annotate.
        self.mode(self.ANNOTATE)
        app.focus_find()
        self.pump(5)
        bar = app.column.find_bar
        self.assertIs(self.root.focus_get(), bar.entry)
        following = bar.entry.tk_focusNext()
        self.key(bar.entry, "Tab")
        self.assertEqual(app.mode, self.ANNOTATE)
        self.assertIs(self.root.focus_get(), following)
        app.column.close_find()
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 3. Showcase
    def test_3_showcase(self):
        app, root, c = self.app, self.root, self.canvas
        d = self.fresh_map()
        # Labels start off (7.01); turn them on to see Showcase hide them and bring them back.
        app.labels_var.set(True)
        app._on_labels()
        if HAS_PIL:
            from PIL import Image
            from hexmap.photos import import_photo
            path = os.path.join(TMP, "grain.png")
            im = Image.new("RGB", (64, 64))
            im.putdata([((x * 7) % 256, (y * 5) % 256, 90) for y in range(64) for x in range(64)])
            im.save(path)
            name, data, avg = import_photo(path)
            app.photo_store.write(name, data)
            from hexmap.photos import PhotoFill
            d.set_paint((5, 5), PhotoFill(name, "crop", avg=avg))
            d.set_paint((6, 5), PhotoFill(name, "tile", avg=avg))
        # Windows that edit are open, and the right panel is folded: Showcase closes
        # the windows, and leaving puts the panels back as they were.
        app.right.toggle()
        app.open_details_window([(3, 2)])
        app.open_icon_editor((3, 2))
        self.pump(10)
        before_window = (root.winfo_width(), root.winfo_height(), root.winfo_rootx(),
                         root.winfo_rooty())
        menu = root.cget("menu")
        self.key(c, "F3")
        self.wait()
        self.assertEqual(app.mode, self.SHOWCASE)

        # Full screen, no menu bar, toolbar, panels or status bar.
        self.assertEqual((root.winfo_width(), root.winfo_height()),
                         (root.winfo_screenwidth(), root.winfo_screenheight()))
        self.assertEqual(str(root.cget("menu")), "")
        for w in (app.toolbar, app.statusbar, app.left, app.right, app.annotate_bar.frame):
            self.assertFalse(self.ismapped(w), w)
        self.assertIsNone(app.details_window, "the details window closed")
        self.assertIsNone(app.icon_editor, "the icon editor closed")
        self.assertIn("Esc", self.toast(), "a hint on how to leave")
        # No labels and no gaps: each hex's outline is its fill.
        r = app.renderer
        self.assertEqual(r.label_items, {})
        self.assertFalse(r.show_gaps)
        item = r.cell_items[(1, 1)]
        self.assertEqual(c.itemcget(item, "outline"), c.itemcget(item, "fill"))
        if HAS_PIL:
            self.assertEqual(r._photo_gap(), 0, "photos are drawn edge to edge")
            self.assertIn((5, 5), r.photo_items)
            self.assertIn((6, 5), r.photo_items)

        # Every edit route is refused, and the map doesn't change.
        before = doc_state(d)
        self.key(c, "2")
        self.assertEqual(app.tool_var.get(), "select", "tool keys do nothing")
        self.assertIn("view-only", self.toast())
        app.tool_var.set("paint")   # even with an editing tool chosen, the map is read-only
        self.drag([(7, 7), (8, 7)])
        self.assertEqual(app.map_view.tool(), "select")
        app.tool_var.set("select")
        for keysym, state in (("z", CTRL), ("y", CTRL), ("z", CTRL | SHIFT), ("n", CTRL),
                              ("o", CTRL), ("s", CTRL), ("e", CTRL)):
            self.key(c, keysym, state)
        app.drop_icon("p_star", c.winfo_rootx() + self.xy((7, 7))[0],
                      c.winfo_rooty() + self.xy((7, 7))[1])
        app.open_palette_manager()
        self.assertIsNone(app.palette_manager)
        # The menus are gone in Showcase; their commands are refused even if run.
        for index in (0, 1, "Clear Paint"):   # Undo, Redo, Clear Paint
            app.edit_menu.entryconfigure(index, state="normal")
            app.edit_menu.invoke(index)
        app._update_undo_ui()
        app._update_menus()
        for edit in (lambda: d.set_name([(3, 2)], "x"), lambda: d.assign_tag([(7, 7)], "t_desert"),
                     lambda: d.create_tag("x"), lambda: d.place_icon([(7, 7)], d.palette_icon("p_x"))):
            with self.assertRaises(self.EditBlocked):
                edit()
        self.pump(5)
        self.assertEqual(doc_state(d), before, "nothing changed")
        self.assertFalse(app.column.editor.winfo_ismapped(), "no editable details here")

        # Pan, zoom and hover still work.
        origin = list(app.map_view.view.origin)
        x, y = self.xy((8, 6))
        c.event_generate("<ButtonPress-1>", x=x, y=y)
        c.event_generate("<B1-Motion>", x=x + 60, y=y + 20, state=0x100)
        c.event_generate("<ButtonRelease-1>", x=x + 60, y=y + 20)
        self.pump(5)
        time.sleep(0.5)
        self.assertAlmostEqual(app.map_view.view.origin[0] - origin[0], 60, delta=1)
        size = app.map_view.size
        x, y = self.xy((8, 6))
        c.event_generate("<Button-4>", x=x, y=y)
        self.pump(10)
        self.assertGreater(app.map_view.size, size)
        self.wait(0.2)
        x, y = self.xy((3, 2))
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(5)
        self.assertEqual(c.itemcget(app.map_view.hover_card.title, "text"), "Ironhold")

        # Click for full details: a read-only card; selection overlays show.
        self.click((3, 2))
        card = app.column.card
        self.assertTrue(self.ismapped(card))
        self.assertEqual(card.title.cget("text"), "Ironhold")
        self.assertIn("settlement > city", card.tag_text())
        self.assertIn("population: 1200", card.body.cget("text"))
        self.assertEqual(card.notes.get("1.0", "end-1c"), d.cells[(3, 2)].notes)
        self.assertEqual(str(card.notes.cget("state")), "disabled")
        self.assertTrue(c.find_withtag("sel"), "selection overlays stay")
        # Double-click opens the same card, never the editing window.
        x, y = self.xy((2, 2))
        for _ in range(2):
            c.event_generate("<ButtonPress-1>", x=x, y=y)
            c.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.pump(5)
        self.assertIsNone(app.details_window)
        # Stage 5: an unnamed hex shows its placeholder (or "Hex"), not "Unnamed hex".
        self.assertEqual(card.title.cget("text"), app.doc.placeholder((2, 2))[0])
        time.sleep(0.5)
        self.click((3, 2))

        # Search and highlighting, with Ctrl+F.
        self.key(c, "f", CTRL)
        self.assertTrue(self.ismapped(app.column.find_bar))
        self.assertIs(root.focus_get(), app.column.find_bar.entry)
        app.find.search_var.set("forest")
        app.find.run()
        self.pump(5)
        self.assertEqual(r.find_hexes, {(2, 2), (3, 2)})
        self.assertFalse(c.find_withtag("find"), "no outline until Highlight is on (7.01)")
        app.highlight_var.set(True)
        app.find.run()
        self.assertTrue(c.find_withtag("find"))
        app.dim_var.set(True)
        app.find.run()
        self.pump(5)
        self.assertNotEqual(c.itemcget(r.cell_items[(1, 1)], "fill"), "#e57373", "others dim")
        bar = app.column.find_bar
        self.assertIn("2 matches", bar.count.cget("text"))
        bar.step(1)
        self.assertEqual(app.selection.hexes, {(2, 2)}, "Next goes to a match")
        app.find.set_tag("t_city", True)
        self.assertEqual(r.find_hexes, {(3, 2)}, "the tag filter from the Find bar")
        app.find.clear()
        self.assertEqual(doc_state(d), before, "still nothing changed")

        # Esc: the first clears the selection, the second leaves Showcase.
        self.key(c, "Escape")
        self.assertEqual(app.mode, self.SHOWCASE)
        self.assertFalse(app.selection.hexes)
        self.key(c, "Escape")
        self.wait()
        self.assertEqual(app.mode, self.PAINT)

        # Back exactly as before: window, menu, toolbar, panels, status bar, labels.
        self.assertEqual((root.winfo_width(), root.winfo_height(), root.winfo_rootx(),
                          root.winfo_rooty()), before_window)
        self.assertEqual(str(root.cget("menu")), str(menu))
        for w in (app.toolbar, app.statusbar, app.left, app.right):
            self.assertTrue(self.ismapped(w), w)
        self.assertTrue(app.right.collapsed, "the folded panel is still folded")
        self.assertFalse(app.left.collapsed)
        self.assertTrue(r.label_items, "labels are back")
        self.assertTrue(r.show_gaps)
        app.right.toggle()
        self.pump(5)

    # ------------------------------------------------------------ 4. Annotate
    def test_4_annotate(self):
        app, c = self.app, self.canvas
        d = self.fresh_map()
        self.key(c, "F2")
        self.wait(0.3)
        self.assertEqual(app.mode, self.ANNOTATE)
        self.assertNotEqual(str(self.root.cget("menu")), "", "Annotate keeps the menu bar")
        self.assertFalse(app.fullscreen.active)
        for w in (app.toolbar, app.statusbar, app.left, app.right):
            self.assertFalse(self.ismapped(w), w)
        self.assertTrue(self.ismapped(app.annotate_bar.frame))
        self.assertEqual(app.renderer.label_items, {}, "the Showcase look: no labels")
        self.assertFalse(app.renderer.show_gaps, "and no gaps")
        bar = app.annotate_bar
        # Fitting keeps the map clear of the details panel floating at the right.
        app.fit_view()
        self.pump(5)
        cover = app.map_view.cover_right
        self.assertGreater(cover, 0)
        right = max(app.map_view.view.center(h)[0] for h in d.grid_order)
        self.assertLess(right, c.winfo_width() - cover)

        # Allowed: paint fills, tags on hexes, names, notes, fields, icons.
        app.set_fill("#81c784")
        self.assertEqual(app.tool_var.get(), "paint")
        self.pump(5)
        self.assertTrue(self.ismapped(bar.strip), "the swatches are in the toolbar")
        self.drag([(6, 6), (7, 6)])
        self.assertEqual(d.cells[(7, 6)].paint, "#81c784")
        x, y = self.xy((12, 2))   # Shift+click with the Paintbrush fills (8.07)
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=0x1)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=0x1)
        self.pump(3)
        time.sleep(0.5)
        self.assertEqual(d.cells[(12, 2)].paint, "#81c784")
        d.undo()
        app.tool_var.set("erase")
        app._on_tool_change()
        self.drag([(7, 6)])
        self.assertNotIn((7, 6), d.cells)
        # 8.11: a chip in the tag strip (it was a menu of tags) picks the brush tag.
        app.pin_brush_tag("t_desert")
        strip = bar.tag_strip
        strip.pick(0, strip.items()[strip.index_of("t_desert")])
        self.assertEqual(app.tool_var.get(), "tags")
        self.assertEqual(app.brush_tag, "t_desert")
        app.unpin_brush_tag("t_desert")
        self.drag([(6, 7), (7, 7)])
        self.assertIn("t_desert", d.cells[(7, 7)].tags)
        app.set_stamp_icon("p_ring")
        self.pump(2)
        # 8.09: the icon strip (it was a menu of icons) marks the stamp's icon.
        self.assertTrue(bar.icon_strip.winfo_ismapped())
        self.assertIn("Ring", bar.icon_strip.text_at(bar.icon_strip.index_of("p_ring")))
        self.click((8, 7))
        self.assertEqual(d.cells[(8, 7)].icons[0].link, "p_ring")
        app.tool_var.set("select")
        app._on_tool_change()
        self.click((3, 2))
        form = app.column.details
        self.assertTrue(self.ismapped(app.column.editor))
        form.name.entry.focus_force()
        self.pump(2)
        form.name.var.set("Ironhold Keep")
        form.name.on_done()
        self.assertEqual(d.cells[(3, 2)].name, "Ironhold Keep")
        form._field_widgets["f_population"].bound.var.set("1500")
        self.assertEqual(d.cells[(3, 2)].fields["f_population"], 1500)
        form._toggle_tag("t_town")
        self.assertIn("t_town", d.cells[(3, 2)].tags)
        form.notes.text.insert("end", " Busy.")
        self.pump(3)
        self.assertTrue(d.cells[(3, 2)].notes.endswith("Busy."))
        self.canvas.focus_force()
        form._edit_icons()
        self.pump(10)
        ed = app.icon_editor
        self.assertIsNotNone(ed, "the icon editor works in Annotate")
        cx, cy = ed._center()
        star = ed.selected

        class Event:
            state = 0

            def __init__(self, x, y):
                self.x, self.y = x, y
        ed._on_press(Event(cx, cy))
        ed._on_drag(Event(cx + 30, cy))
        ed._on_release(Event(cx + 30, cy))
        self.assertAlmostEqual(d.find_icon((3, 2), star)[1].x, 30 / ed.radius, places=3)
        self.key(c, "z", CTRL)
        self.assertEqual(d.find_icon((3, 2), star)[1].x, 0.0, "undo works for allowed steps")
        self.key(c, "y", CTRL)
        # Saving to an icon palette is Paint's: refused from the editor.
        palettes = [p.to_dict() for p in d.icon_palettes]
        ed._save_to_palette()
        self.assertEqual([p.to_dict() for p in d.icon_palettes], palettes)
        self.assertIn("icon palettes", self.toast())
        ed.close()

        # Refused: the tag library and priority, palettes, icon palettes, the grid, Clear
        # paint.
        before = doc_state(d)
        app.open_palette_manager()
        self.assertIsNone(app.palette_manager)
        self.assertIn("palettes", self.toast())
        for label in ("Clear Paint", "Palettes...", "Icon Palettes..."):
            self.assertEqual(str(app.edit_menu.entrycget(label, "state")), "disabled", label)
        for label in ("Coordinate Labels", "Left Panel", "Axial Coordinates"):
            self.assertEqual(str(app.view_menu.entrycget(label, "state")), "disabled", label)
        # Hex borders (Gaps Between Hexes until 9.16) work in Annotate, its own setting.
        self.assertEqual(str(app.view_menu.entrycget("Hex Borders", "state")), "normal")
        for edit in (lambda: d.create_tag("ruins"), lambda: d.update_tag("t_forest", name="w"),
                     lambda: d.move_priority(d.priority[1], -1), lambda: d.clear_paint(),
                     lambda: d.create_palette("P"), lambda: d.create_icon_palette("Mine"),
                     lambda: d.save_icon_to_palette(d.palette_icon("p_x"), "X"),
                     lambda: d.include_in_map("t_tundra")):
            with self.assertRaises(self.EditBlocked):
                edit()
        app.labels_var.set(False)
        self.key(c, "c")
        self.assertEqual(app.renderer.label_items, {}, "C doesn't bring labels back here")
        self.assertFalse(app.labels_var.get())
        app.labels_var.set(True)
        self.assertEqual(doc_state(d), before)

        # Undo stops at a step Annotate couldn't have made.
        self.mode(self.PAINT)
        d.update_tag("t_dungeon", name="crypt")
        self.mode(self.ANNOTATE)
        self.assertEqual(str(app.edit_menu.entrycget(0, "state")), "disabled")
        self.assertIn("disabled", bar.undo_button.state())
        self.key(c, "z", CTRL)
        self.assertEqual(d.tags["t_dungeon"].name, "crypt")
        self.assertIn("Paint mode", self.toast())
        self.mode(self.PAINT)
        self.key(c, "z", CTRL)
        self.assertEqual(d.tags["t_dungeon"].name, "dungeon")

        # Folding the toolbar.
        self.mode(self.ANNOTATE)
        bar.toggle()
        self.pump(5)
        self.assertFalse(self.ismapped(bar.tools))
        self.assertIn("ANNOTATE", bar.title.cget("text"))
        bar.toggle()
        self.pump(5)
        self.assertTrue(self.ismapped(bar.tools))
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 5. history and dirty
    def test_5_unsaved_changes_and_undo_carry_across(self):
        app, c = self.app, self.canvas
        mod = self.app_module
        d = self.fresh_map()
        path = os.path.join(TMP, "modes.hexmap")
        orig = mod.filedialog.asksaveasfilename
        mod.filedialog.asksaveasfilename = lambda **k: path
        try:
            self.assertTrue(app.save())
        finally:
            mod.filedialog.asksaveasfilename = orig
        for mode in (self.ANNOTATE, self.SHOWCASE, self.PAINT):
            self.mode(mode)
            self.assertFalse(d.dirty, mode)
            self.assertFalse(self.root.title().startswith("*"), mode)
        self.mode(self.ANNOTATE)
        app.set_fill("#ffd54f")
        self.drag([(9, 9), (10, 9)])
        self.assertTrue(d.dirty)
        steps = len(d.history.undo_stack)
        for mode in (self.SHOWCASE, self.PAINT, self.ANNOTATE, self.PAINT):
            self.mode(mode)
            self.assertTrue(d.dirty, mode)
            self.assertTrue(self.root.title().startswith("*"), mode)
            self.assertEqual(len(d.history.undo_stack), steps, mode)
        self.assertEqual(d.history.undo_label(), "Paint")
        self.key(c, "z", CTRL)
        self.assertFalse(d.dirty, "undoing the Annotate stroke in Paint gets back to saved")
        self.mode(self.ANNOTATE)
        self.key(c, "y", CTRL)
        self.assertTrue(d.dirty)
        self.assertEqual(d.cells[(10, 9)].paint, "#ffd54f")
        # A stroke still in progress when the mode changes is kept as one step.
        app.tool_var.set("paint")
        x, y = self.xy((11, 9))
        c.event_generate("<ButtonPress-1>", x=x, y=y)
        self.key(c, "F1")
        self.assertEqual(app.mode, self.PAINT)
        self.assertEqual(d.history.undo_label(), "Paint")
        self.assertEqual(d.cells[(11, 9)].paint, "#ffd54f")
        c.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.pump(3)

    # ------------------------------------------------------------ 6. settings
    def test_6_settings_are_remembered(self):
        app = self.app
        self.fresh_map()
        self.mode(self.ANNOTATE)
        bar = app.annotate_bar
        bar._drag(150, 90)
        bar._drop()
        bar.toggle()
        place = (bar.x, bar.y)
        app.set_annotate_details(False)
        self.pump(5)
        self.assertFalse(self.ismapped(app.column.details_float.frame), "details panel hidden")
        self.assertEqual(app.map_view.cover_right, 0, "the whole width is free again")
        app.quit()
        with open(os.path.join(TMP, "user_data", "settings.json")) as f:
            saved = json.load(f)
        self.assertEqual(saved["mode"], "annotate")
        self.assertEqual(saved["annotate_toolbar"], {"x": place[0], "y": place[1],
                                                     "collapsed": True,
                                                     "width": None})   # 9.04
        self.assertFalse(saved["annotate_details"])

        # Reopening: Annotate, with the toolbar where it was, folded.
        root = tk.Tk()
        app2 = self.app_module.HexMapApp(root)
        try:
            for _ in range(40):
                root.update()
                time.sleep(0.005)
            self.assertEqual(app2.mode, self.ANNOTATE)
            self.assertTrue(app2.annotate_bar.collapsed)
            self.assertEqual((app2.annotate_bar.x, app2.annotate_bar.y), place)
            # Quitting from Showcase stores the mode it was entered from, and the
            # window size from before full screen.
            size = [root.winfo_width(), root.winfo_height()]
            app2.set_mode(self.SHOWCASE)
            end = time.time() + SETTLE
            while time.time() < end:
                root.update()
                time.sleep(0.01)
            app2.quit()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass
        with open(os.path.join(TMP, "user_data", "settings.json")) as f:
            saved = json.load(f)
        self.assertEqual(saved["mode"], "annotate")
        self.assertEqual(saved["window_size"], size)


if __name__ == "__main__":
    unittest.main()
