"""GUI test for Stage 9, one test per step (in order, on one window, like a person
using the app).

Runs under Xvfb on Linux; skipped without a display.
"""

import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui9-")
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage9GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.model import GridSpec
        from hexmap.modes import ANNOTATE, PAINT, SHOWCASE
        from hexmap.ui import app as app_module
        cls.app_module = app_module
        cls.GridSpec = GridSpec
        cls.PAINT, cls.ANNOTATE, cls.SHOWCASE = PAINT, ANNOTATE, SHOWCASE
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

    def press(self, keysym, state=0, widget=None):
        widget = widget or self.canvas
        widget.focus_force()
        self.pump(2)
        widget.event_generate("<Key>", keysym=keysym, state=state)
        self.pump(3)

    def xy(self, h):
        x, y = self.app.map_view.view.center(h)
        return int(round(x)), int(round(y))

    def click(self, h, state=0):
        x, y = self.xy(h)
        c = self.canvas
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(5)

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

    def pick_tool(self, tool):
        self.app.tool_var.set(tool)
        self.app._on_tool_change()
        self.pump(3)

    # ------------------------------------------------------------ 9.01
    def test_9_01_hexplore_and_the_tag_stamp(self):
        from hexmap.ui.map_view import TOOL_HINTS
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.assertIn("Hexplore", self.root.title())
        self.assertNotIn("Hex Map", self.root.title())
        self.assertEqual(app.tool_buttons["tags"].cget("text"), "Tag Stamp")
        self.assertTrue(app.tool_buttons["tags"].tooltip.current_text().startswith("Tag Stamp"))
        self.assertIn("Tag Stamp", app.tag_panel.brush_title.cget("text"))
        self.assertIn("the current tag", TOOL_HINTS["tags"])
        help_text = app.help_text()
        self.assertIn("Tag Stamp tool", help_text)
        self.assertNotIn("brush tag", help_text.lower())
        self.assertNotIn("tag brush", help_text.lower())
        # A Tag Stamp stroke's undo step says Tag Stamp.
        app.set_brush_tag("t_forest")
        self.pick_tool("tags")
        self.click((2, 2))
        self.assertIn("t_forest", d.cells[(2, 2)].tags)
        self.assertEqual(d.history.undo_stack[-1].label, "Tag Stamp")
        # The strip's tooltip calls it the current tag.
        strip = app.tag_strip
        i = strip.index_of("t_forest")
        self.assertIsNotNone(i)
        self.assertNotIn("brush", strip.text(strip.items()[i]))
        self.pick_tool("select")


    # ------------------------------------------------------------ 9.02
    def test_9_02_orthodox_and_southpaw(self):
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        for keysym, tool in (("2", "paint"), ("3", "stamp"), ("4", "tags"), ("q", "move"),
                             ("w", "erase"), ("1", "select")):
            self.press(keysym)
            self.assertEqual(app.tool_var.get(), tool, keysym)
        for keysym in ("5", "6", "t", "s"):   # gone, or no tool (e: 9.13, r: 9.15, v: 9.16)
            self.press(keysym)
            self.assertEqual(app.tool_var.get(), "select", keysym)
        self.assertEqual(app.tool_buttons["paint"].tooltip.current_text(), "Paintbrush (2)")
        # The layout switch at the top of Edit > Shortcuts.
        app.open_shortcuts()
        self.pump(5)
        win = app.shortcuts_window
        self.assertEqual(win.layout_var.get(), "orthodox")
        self.assertEqual(sorted(win.layout_buttons), ["orthodox", "southpaw"])
        win.layout_var.set("southpaw")
        win._on_layout()
        self.pump(3)
        self.assertEqual(win.tree.set("tool.paint", "key"), "9")
        self.assertEqual(win.tree.set("brush.expand", "key"), "Shift+;")
        self.assertIn("Southpaw", win.message.cget("text"))
        for keysym, tool in (("9", "paint"), ("8", "stamp"), ("7", "tags"), ("p", "move"),
                             ("o", "erase"), ("0", "select")):
            self.press(keysym)
            self.assertEqual(app.tool_var.get(), tool, keysym)
        self.press("2")
        self.assertEqual(app.tool_var.get(), "select", "Orthodox keys are off now")
        self.assertEqual(app.tool_buttons["paint"].tooltip.current_text(), "Paintbrush (9)")
        self.assertIn("Southpaw layout", app.help_text())
        self.assertIn("9: Paintbrush tool", app.help_text())
        self.assertEqual(app.settings.get("shortcut_layout"), "southpaw")
        # Backslash is Next mode, Shift+backslash (Tk's "bar") Previous mode. Xvfb's
        # keyboard can't type every punctuation key, so these go to the key handler as
        # Tk 8.6 and Tk 9 report them.
        from types import SimpleNamespace as Ev

        def key(keysym, state=0, widget=None):
            app._on_key(Ev(keysym=keysym, state=state, char="", widget=widget or self.canvas))
            self.pump(3)
        key("backslash")
        self.assertEqual(app.mode, self.ANNOTATE)
        key("bar", 0x1)
        self.assertEqual(app.mode, self.PAINT)
        key("\\")   # Tk 9's name for it
        self.assertEqual(app.mode, self.ANNOTATE)
        key("|", 0x1)
        self.assertEqual(app.mode, self.PAINT)
        # Typed in a text box, the Southpaw keys are text, as Orthodox letters are.
        entry = app.find.entry
        key("backslash", widget=entry)
        key("9", widget=entry)
        self.assertEqual(app.mode, self.PAINT)
        self.assertEqual(app.tool_var.get(), "select")
        # Back to Orthodox.
        win.layout_var.set("orthodox")
        win._on_layout()
        self.press("2")
        self.assertEqual(app.tool_var.get(), "paint")
        win.close()
        self.pick_tool("select")


    # ------------------------------------------------------------ 9.03
    def test_9_03_one_toolbar_row(self):
        from hexmap.ui.annotate_toolbar import SELECT_HINT
        from hexmap.ui.erase_legend import CHIPS, KEYS
        from hexmap.ui.map_view import TOOLS
        from hexmap.ui.theme import FIELD
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        # The options sit in the top row, between the tools and Undo.
        self.assertIs(app.tool_options.master, app.tools_row)
        self.assertEqual(app.toolbar.pack_slaves(), [app.tools_row])
        # Every tool has its own row; none falls back to the colors.
        for tool, _label in TOOLS:
            self.assertIn(app.TOOL_ROWS[tool], app.option_rows, tool)
        self.assertEqual([t for t, r in app.TOOL_ROWS.items() if r == "colors"], ["paint"])
        # Select: its hint, no palette or colors.
        self.pick_tool("select")
        row = app.option_rows["select"]
        self.assertTrue(row.winfo_ismapped())
        self.assertEqual(row.full, SELECT_HINT)
        for w in (app.palette_cb, app.strip, app.current_swatch):
            self.assertFalse(w.winfo_ismapped())
        # Paintbrush: the dropdown, the strip and its +, Custom... and the chip by Undo.
        self.pick_tool("paint")
        for w in (app.palette_cb, app.strip, app.strip.plus, app.current_swatch):
            self.assertTrue(w.winfo_ismapped())
        chip_right = app.current_swatch.winfo_rootx() + app.current_swatch.winfo_width()
        self.assertLessEqual(chip_right, app.undo_btn.winfo_rootx())
        self.assertGreater(app.undo_btn.winfo_rootx() - chip_right, -1)
        self.assertLess(app.undo_btn.winfo_rootx() - chip_right, app.px(20), "just left of Undo")
        # Icon Stamp and Tag Stamp.
        self.pick_tool("stamp")
        for w in (app.icon_palette_cb, app.icon_strip, app.current_icon):
            self.assertTrue(w.winfo_ismapped())
        self.pick_tool("tags")
        self.assertTrue(app.tag_strip.winfo_ismapped())
        # Move: its live line.
        self.pick_tool("move")
        self.assertTrue(app.move_bar.winfo_ismapped())
        # Erase: Paint, Icons, Tags and "& everything else", then the keys; no mode name.
        self.pick_tool("erase")
        legend = app.erase_legend
        self.assertEqual(list(legend.chips), list(CHIPS))
        self.assertEqual(legend.keys.full, KEYS)
        self.assertFalse(hasattr(legend, "name"))

        def lit():
            return [n for n in CHIPS if str(legend.chips[n].cget("bg")) != FIELD]
        self.assertEqual(lit(), ["Paint"])
        legend.show(0x4 | 0x8)   # Ctrl+Alt (X11 bits)
        self.assertEqual(lit(), list(CHIPS))
        legend.show(0)
        # At 1280 pixels wide everything fits: nothing passes Undo or the window's edge.
        self.root.geometry("1280x800+0+0")
        self.wait(0.4)
        right = self.root.winfo_rootx() + self.root.winfo_width()
        for b in (app.undo_btn, app.redo_btn):
            self.assertLessEqual(b.winfo_rootx() + b.winfo_width(), right)
        for tool, _label in TOOLS:
            self.pick_tool(tool)
            self.wait(0.1)
            row = app.option_rows[app.TOOL_ROWS[tool]]
            self.assertLessEqual(row.winfo_rootx() + row.winfo_width(),
                                 app.undo_btn.winfo_rootx(), tool)
        self.pick_tool("paint")
        self.wait(0.1)
        self.assertGreater(app.strip.canvas.winfo_width(), app.strip.s, "some swatches show")
        self.root.geometry("1280x800+0+0")
        self.pick_tool("select")

    # ------------------------------------------------------------ 9.04
    def wheel(self, down, shift=True):
        x, y = self.xy((3, 3))
        self.canvas.event_generate("<MouseWheel>", x=x, y=y, delta=-120 if down else 120,
                                   state=0x1 if shift else 0)
        self.pump(3)

    def test_9_04_shift_wheel_and_annotate_resizes(self):
        from types import SimpleNamespace as Ev
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        # The Icon Stamp: through the icons of the icon palette on show, picked and named.
        app.use_icon_palette("ipal_shapes")
        icons = app.icon_strip.items()
        app.set_stamp_icon(icons[0].id)
        self.wheel(down=True)
        self.assertEqual(app.stamp_icon, icons[1].id)
        self.assertIn(icons[1].name, app.status_var.get())
        self.wheel(down=False)
        self.wheel(down=False)   # wraps round to the last
        self.assertEqual(app.stamp_icon, icons[-1].id)
        self.assertEqual(app.tool_var.get(), "stamp")
        # The Tag Stamp: through its strip only (pinned, then recent).
        app.brush_pins[:] = ["t_forest", "t_desert"]
        app.brush_recent[:] = ["t_swamp"]
        app.set_brush_tag("t_forest")
        self.pick_tool("tags")
        self.assertEqual([t for t, _k in app.tag_strip.items()],
                         ["t_forest", "t_desert", "t_swamp"])
        self.wheel(down=True)
        self.assertEqual(app.brush_tag, "t_desert")
        self.assertIn("Current tag:", app.status_var.get())
        self.wheel(down=True)
        self.wheel(down=True)
        self.assertEqual(app.brush_tag, "t_forest", "wraps round")
        self.assertEqual(app.tag_panel.selected(), "t_forest")
        # Without Shift the wheel still zooms.
        size = app.map_view.size
        self.wheel(down=False, shift=False)
        self.assertGreater(app.map_view.size, size)
        self.assertEqual(app.brush_tag, "t_forest")
        # Annotate: the same, named in its note.
        self.mode(self.ANNOTATE)
        self.pick_tool("stamp")
        self.wheel(down=True)
        self.assertEqual(app.stamp_icon, icons[0].id)
        self.assertIn(icons[0].name, app.toast.label.cget("text"))
        # Annotate's toolbar: a corner widens it, down to what its top row needs.
        bar = app.annotate_bar
        self.pick_tool("paint")
        self.wait(0.3)
        least = bar.min_width()
        self.assertEqual(bar.frame.winfo_width(), least)
        before = bar.strip.canvas.winfo_width()
        self.assertTrue(bar.corner.winfo_ismapped())
        bar._size_press(Ev(x_root=500))
        bar._size_motion(Ev(x_root=500 + app.px(300)))
        self.wait(0.2)
        self.assertGreater(bar.frame.winfo_width(), least + app.px(250))
        self.assertGreater(bar.strip.canvas.winfo_width(), before, "wider shows more strip")
        bar._size_motion(Ev(x_root=0))   # narrower than its top row: it stops there
        self.wait(0.2)
        self.assertEqual(bar.frame.winfo_width(), least)
        bar._size_motion(Ev(x_root=500 + app.px(200)))
        self.assertIsNotNone(bar.state()["width"])
        app.annotate_bar.toggle()   # folded: no corner
        self.pump(3)
        self.assertFalse(bar.corner.winfo_ismapped())
        app.annotate_bar.toggle()
        self.mode(self.PAINT)
        self.pick_tool("select")

    # ------------------------------------------------------------ 9.05
    def shown_tip(self, widget):
        """Point at `widget` and wait for its tooltip; its window, or None."""
        from hexmap.ui.widgets import Tooltip
        widget.event_generate("<Enter>", x=2, y=2)
        self.wait(Tooltip.DELAY / 1000 + 0.3)
        tips = [w for w in widget.winfo_children() if isinstance(w, tk.Toplevel)]
        return tips[-1] if tips else None

    def test_9_05_tooltips_stay_on_screen(self):
        from hexmap.ui.details import FIELDS_HELP
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        # The window in the screen's bottom right corner, as in the user's screenshot.
        self.root.geometry(f"1280x800+{max(0, sw - 1280)}+{max(0, sh - 800)}")
        self.wait(0.5)
        app.selection.click((2, 2))
        app.selection_changed()
        self.wait(0.3)
        header = app.details.sections["Fields"].header
        tip = self.shown_tip(header)
        self.assertIsNotNone(tip)
        label = tip.winfo_children()[0]
        self.assertEqual(label.cget("text"), FIELDS_HELP)
        tip.update_idletasks()
        x, y, w, h = tip.winfo_rootx(), tip.winfo_rooty(), tip.winfo_width(), tip.winfo_height()
        self.assertGreaterEqual(x, 0)
        self.assertLessEqual(x + w, sw, "inside the screen's right edge")
        self.assertLessEqual(y + h, sh)
        self.assertLessEqual(label.winfo_reqwidth(), w, "the text fits its box")
        header.event_generate("<Leave>")
        self.pump(3)
        # A tooltip on something at the bottom of the screen flips above it.
        b = app.redo_btn
        self.root.geometry(f"1280x800+0+{max(0, sh - app.toolbar.winfo_height() - 2)}")
        self.wait(0.5)
        tip = self.shown_tip(b)
        self.assertIsNotNone(tip)
        tip.update_idletasks()
        self.assertLessEqual(tip.winfo_rooty() + tip.winfo_height(), sh)
        b.event_generate("<Leave>")
        self.root.geometry("1280x800+0+0")
        self.wait(0.3)
        app.selection.clear()
        app.selection_changed()

    # ------------------------------------------------------------ 9.06
    def test_9_06_tooltips_on_everything(self):
        from hexmap.ui.tips import CONTROLS, walk
        from hexmap.ui.widgets import Tooltip
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.selection.click((2, 2))
        app.selection_changed()
        self.pump(5)

        def untipped(top):
            return [w for w in walk(top)
                    if w.winfo_class() in CONTROLS and not hasattr(w, "_tooltip")]
        # The toolbar, every left section and Hex details: every control has one.
        self.assertEqual(untipped(app.toolbar), [])
        for title, sec in app.sections.items():
            self.assertEqual(untipped(sec.body), [], title)
            self.assertTrue(hasattr(sec.header, "_tooltip"), title)
        for title, sec in app.details.sections.items():
            self.assertEqual(untipped(sec.body), [], title)
        self.assertEqual(untipped(app.annotate_bar.frame), [])
        for strip in (app.strip, app.icon_strip, app.tag_strip):
            self.assertIsNotNone(strip.tooltip, "the strips' items")
        # A tooltip names its key, in the layout in use.
        fit = next(w for w in walk(app.sections["View"].body)
                   if w.winfo_class() == "TButton" and str(w.cget("text")) == "Fit grid to window")
        self.assertEqual(fit._tooltip.current_text(), "Fit the whole grid in the window (F)")
        app.shortcuts.set_layout("southpaw")
        self.assertEqual(fit._tooltip.current_text(), "Fit the whole grid in the window (J)")
        app.shortcuts.set_layout("orthodox")
        # List columns: the Tags tree's headings.
        tree = app.tag_panel.tree
        tt = tree._tooltip
        tt._row = ("heading", "#2")
        self.assertEqual(tt.current_text(), "How many hexes have it on this Level and Scale")
        tt._row = "t_forest"
        self.assertIn("current tag", tt.current_text())
        tt._row = None
        # Any other control gets one the first time the pointer rests on it.
        app.open_shortcuts()
        self.pump(5)
        win = app.shortcuts_window
        b = next(w for w in walk(win) if w.winfo_class() == "TButton"
                 and str(w.cget("text")) == "Reset all to defaults")
        self.assertFalse(hasattr(b, "_tooltip"))
        b.event_generate("<Enter>", x=2, y=2)
        self.wait(Tooltip.DELAY / 1000 + 0.3)
        self.assertEqual(b._tooltip.current_text(),
                         "Put every key back to its default in the layout in use")
        self.assertTrue([w for w in b.winfo_children() if isinstance(w, tk.Toplevel)])
        b.event_generate("<Leave>")
        win.close()
        # A later tooltip replaces an earlier one.
        lbl = tk.Label(self.root, text="x")
        first = Tooltip(lbl, "one")
        second = Tooltip(lbl, "two")
        self.assertTrue(first.disabled)
        self.assertIs(lbl._tooltip, second)
        lbl.destroy()
        app.selection.clear()
        app.selection_changed()

    # ------------------------------------------------------------ 9.07
    def test_9_07_descriptions_fold_away(self):
        from hexmap.ui.tips import walk
        from hexmap.ui.widgets import Description
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.pump(5)
        hint = app.layers_panel.hint
        self.assertIsInstance(hint, Description)
        self.assertEqual(hint.cget("text"), "Levels: sky islands above the Surface, caves below.")
        self.assertIn("Drag a Level to move it.", hint.more)
        self.assertEqual(hint.label._tooltip.current_text(), hint.more, "the rest is in its tooltip")
        # The "i" folds it to one line, remembered in the settings.
        hint.icon.event_generate("<Button-1>")
        self.pump(3)
        self.assertTrue(hint.folded())
        self.assertIn("layers.levels", app.settings.get("folded_descriptions"))
        self.assertNotIn("\n", str(hint.label.cget("text")))
        self.assertIn(hint.cget("text"), hint.label._tooltip.current_text())
        hint.toggle()
        self.assertFalse(hint.folded())
        self.assertEqual(str(hint.label.cget("text")), hint.cget("text"))
        # Every description with the same key folds together (Hex details in Paint and in
        # Annotate), and one with no text shows nothing.
        notes = [d for d in Description._all if d.key == "details.links" and d.app is app]
        self.assertGreaterEqual(len(notes), 2)
        notes[0].set("A note")
        notes[0].toggle()
        self.assertTrue(all(d.folded() for d in notes))
        notes[0].toggle()
        empty = Description(self.root, app, "test.empty")
        self.assertFalse(empty.icon.winfo_manager())
        empty.destroy()
        # Merged into tooltips: Shift on the Tag Stamp, the big hexes around, "Top first".
        labels = [str(w.cget("text")) for w in walk(self.root)
                  if w.winfo_class() in ("TLabel", "Label")]
        for gone in ("Hold Shift while stamping to remove.", "Top first",
                     "When you look closer at a big hex, also show the six big hexes around "
                     "it, dimmed. You can paint and tag them too."):
            self.assertNotIn(gone, labels)
        around = next(w for w in walk(app.sections["Layers"].body)
                      if w.winfo_class() == "TCheckbutton"
                      and str(w.cget("text")) == "Show the big hexes around")
        self.assertIn("dimmed", around._tooltip.current_text())
        hint.toggle()   # left folded: the restart test checks it comes back so

    # ------------------------------------------------------------ 9.08
    def type_into_focus(self, text, log, enter=True):
        """Later, type `text` into whatever has the keyboard focus, as keys, without
        clicking anything; note what had the focus and what was selected."""
        def go():
            w = self.root.focus_get()
            try:
                sel = w.selection_present() and w.selection_get()
            except (tk.TclError, AttributeError):
                sel = None
            log.append((w.winfo_class() if w is not None else None, sel))
            if w is None:
                return
            for ch in text:
                w.event_generate("<KeyPress>", keysym=ch)
            if enter:
                w.event_generate("<Return>")
        self.root.after(400, go)

    def test_9_08_new_text_boxes_take_the_typing(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        panel = app.layers_panel
        # A new Level's name: the box has the focus and its text is selected.
        log = []
        self.type_into_focus("Caves", log)
        panel.add(below=True)
        self.pump(5)
        self.assertEqual(log[0][0], "TEntry")
        self.assertEqual(log[0][1], "Underground", "the suggested name is selected")
        self.assertIn("Caves", [lv.name for lv in d.levels])
        # Rename...: the same.
        log = []
        self.type_into_focus("Deeps", log)
        panel.rename()
        self.pump(5)
        self.assertEqual(log[0], ("TEntry", "Caves"))
        self.assertIn("Deeps", [lv.name for lv in d.levels])
        # "+ Field for this hex": the new field's name box.
        app.selection.click((2, 2))
        app.selection_changed()
        self.pump(3)
        log = []
        self.type_into_focus("Gold", log)
        app.details._add_local_field()
        self.pump(5)
        self.assertEqual(log[0][0], "TEntry")
        self.assertIn("Gold", [f.name for f in d.cells[(2, 2)].local_fields])
        # A Level's % (a click on it asks): the same.
        log = []
        self.type_into_focus("40", log)
        panel.ask_opacity(d.sheet.level)
        self.pump(5)
        self.assertEqual(log[0][0], "TEntry")
        self.assertTrue(log[0][1])
        # Find: the box takes the typing, its old search selected.
        app.find.search_var.set("old")
        app.focus_find()
        self.wait(0.3)
        self.assertIs(self.root.focus_get(), app.find.entry)
        self.assertEqual(app.find.entry.selection_get(), "old")
        app.find.search_var.set("")
        app.selection.clear()
        app.selection_changed()

    # ------------------------------------------------------------ 9.10
    def test_9_10_elevation_and_obstructed_view(self):
        from hexmap.palettes import BUILTIN_PALETTES
        from hexmap.ui.dialogs import TagDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        terrain = {p.id: p for p in BUILTIN_PALETTES}["pal_terrain"]
        forest = next(s for s in terrain.swatches if s.name == "forest")
        d.set_paint((2, 2), forest.fill, link=(terrain.id, forest.id))
        d.seal_history()
        app.selection.click((2, 2))
        app.selection_changed()
        self.pump(5)
        form = app.details
        elev, sight = form._field_widgets["f_elevation"], form._field_widgets["f_obstructed"]
        # From the swatch's tag: the elevation grey in its box, Obstructed View? ticked.
        self.assertTrue(elev.bound.hinting)
        self.assertEqual(elev.bound.var.get(), "0")
        self.assertEqual(sight.var.get(), 1)
        clear = form._standard_clear
        self.assertFalse(clear["f_elevation"].winfo_ismapped())
        self.assertIn("from forest", elev.widget._tooltip.current_text())
        # Typing gives the hex its own elevation (a lone rise); x takes it away.
        elev.widget.focus_force()
        self.pump(3)
        elev.bound.var.set("1")
        form._seal()
        self.pump(5)
        self.assertEqual(d.elevation((2, 2)), 1)
        self.assertTrue(clear["f_elevation"].winfo_ismapped())
        self.canvas.focus_force()
        self.pump(3)
        self.assertEqual(elev.bound.var.get(), "1")
        self.assertFalse(elev.bound.hinting, "its own value shows as typed")
        clear["f_elevation"].invoke()
        self.pump(5)
        self.assertEqual(d.elevation((2, 2)), 0)
        self.assertNotIn("f_elevation", d.cells[(2, 2)].fields)
        # Unticking makes a clearing; ticking it back follows the tags again.
        sight.widget.invoke()
        self.pump(5)
        self.assertIs(d.obstructed((2, 2)), False)
        self.assertTrue(clear["f_obstructed"].winfo_ismapped())
        lines = app.describe_hex((2, 2))[2]
        self.assertIn("Obstructed View?: No (set here)", lines)
        self.assertIn("Elevation: 0", lines)
        sight.widget.invoke()
        self.pump(5)
        self.assertNotIn("f_obstructed", d.cells[(2, 2)].fields)
        self.assertIn("Obstructed View?: Yes", app.describe_hex((2, 2))[2])
        # A plain hex has neither.
        app.selection.click((5, 4))
        app.selection_changed()
        self.pump(5)
        self.assertNotIn("f_elevation", form._field_widgets)
        # The tag editor: Obstructed View? beside elevation, in Advanced.
        dlg = TagDialog(self.root, app, tag_id="t_forest")
        self.pump(3)
        self.assertEqual(dlg.obstructed_var.get(), "Yes")
        self.assertIn("Comes to Yes.", dlg.obstructed_note.cget("text"))
        self.assertTrue(hasattr(dlg.obstructed_cb, "_tooltip"))
        dlg.obstructed_cb.set("No")
        dlg.obstructed_cb.event_generate("<<ComboboxSelected>>")
        self.pump(2)
        self.assertIn("Comes to No.", dlg.obstructed_note.cget("text"))
        dlg.ok()
        self.assertIs(dlg.result["obstructed"], False)
        child = TagDialog(self.root, app, parent_id="t_forest")
        self.pump(3)
        self.assertIn("Comes to Yes, from the parent.", child.obstructed_note.cget("text"))
        child.cancel()
        # The rule builder offers both as fields.
        app.open_rules_editor()
        self.pump(5)
        labels = [label for _f, label in app.rules_window.field_choices()]
        self.assertEqual(labels[:2], ["Elevation (standard)", "Obstructed View? (standard)"])
        app.rules_window.close()
        self.pump(3)
        app.selection.clear()
        app.selection_changed()
        self.wait(0.5)   # let what the edits scheduled run before the restart test

    # ------------------------------------------------------------ 9.11
    def test_9_11_underground_palettes(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.pick_tool("paint")
        values = list(app.palette_cb.cget("values"))
        self.assertEqual(values[2:4], ["Underground", "Muted Underground"])
        app.palette_cb.set("Underground")
        app.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(5)
        self.assertEqual(d.active_palette, "pal_underground")
        names = [sw.name for sw in app.strip.items()]
        self.assertEqual(names[2:5], ["cavern", "upper ledge", "rubble"])   # after Air, Void
        self.assertIn("solid rock", names)
        rock = next(sw for sw in d.palette("pal_underground").swatches if sw.name == "solid rock")
        d.set_paint((3, 3), rock.fill, link=("pal_underground", rock.id))
        d.seal_history()
        self.pick_tool("select")
        app.selection.click((3, 3))
        app.selection_changed()
        self.pump(5)
        self.assertIn("Elevation: 3", app.describe_hex((3, 3))[2])
        self.assertEqual(app.details._field_widgets["f_obstructed"].var.get(), 1)
        app.palette_cb.set("Terrain & Biomes")
        app.palette_cb.event_generate("<<ComboboxSelected>>")
        app.selection.clear()
        app.selection_changed()
        self.wait(0.3)

    # ------------------------------------------------------------ 9.12
    def test_9_12_path_tags_in_hex_details(self):
        import tkinter as tk
        from types import SimpleNamespace
        from hexmap.paths import THROUGH, PathStyle
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.path_styles.append(PathStyle("ps_test_lava", "Lava flow", "#e0502a",
                                       tags=["t_hazardous"]))
        pid = d.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_test_lava", name="Ashrun")
        d.seal_history()
        app.go_to_hex((2, 2))
        self.wait(0.3)
        form = app.details
        self.assertIn("path", form.tag_tree.item("t_hazardous", "text"))
        self.assertIn("From the path \u201cAshrun (Lava flow)\u201d", form._rule_rows["t_hazardous"])
        self.assertIn(("hazardous", "path", "Ashrun (Lava flow)"), app.tag_rows((2, 2)))
        self.assertIn("hazardous  [path: Ashrun (Lava flow)]", app.describe_hex((2, 2))[2])
        labels = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: labels.extend(
            m.entrycget(i, "label") for i in range(m.index("end") + 1)
            if m.type(i) == "command")
        try:
            tree = form.tag_tree
            tree.see("t_hazardous")
            self.pump(2)
            x, y, _w, _h = tree.bbox("t_hazardous")
            form._on_tag_menu(SimpleNamespace(x=x + 4, y=y + 2, x_root=0, y_root=0))
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertIn("Block on this hex (its path doesn't add it here)", labels)
        form._override("t_hazardous", "block")
        self.wait(0.3)
        self.assertNotIn("t_hazardous", d.all_tags((2, 2)))
        self.assertIn("t_hazardous", d.all_tags((3, 2)))
        d.undo()
        d.delete_path(pid)
        d.path_styles.pop()
        app.selection.clear()
        app.selection_changed()
        self.wait(0.3)

    # ------------------------------------------------------------ 9.13
    def drag_through(self, points, state=0):
        """Press at the first canvas point, drag through the rest, let go at the last."""
        c = self.canvas
        (x, y), rest = points[0], points[1:]
        c.event_generate("<ButtonPress-1>", x=int(x), y=int(y), state=state)
        for x, y in rest:
            c.event_generate("<Motion>", x=int(x), y=int(y), state=state | 0x100)
        x, y = points[-1]
        c.event_generate("<ButtonRelease-1>", x=int(x), y=int(y), state=state | 0x100)
        self.pump(5)

    def test_9_13_the_path_tool(self):
        import tkinter as tk
        from types import SimpleNamespace
        from hexmap.paths import BETWEEN, THROUGH, hex_corners
        from hexmap.ui.path_tool import corner_point
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        mv = app.map_view
        self.assertEqual(list(app.tool_buttons)[6], "path", "tool 7, after Erase")
        self.press("e")
        self.assertEqual(app.tool_var.get(), "path")
        self.assertIs(app._shown_options, app.path_bar)
        self.assertEqual([st.name for st in app.path_bar.strip.items()],
                         ["River", "Stream", "Road", "Trail"])
        app.set_path_style("ps_river")
        self.assertEqual(app.path_kind_var.get(), BETWEEN)

        # Between: corner to corner; going back takes the last point off.
        ring = hex_corners((4, 3))
        pts = [corner_point(mv, c) for c in ring]
        self.drag_through([pts[0], pts[1], pts[2], pts[3], pts[2]])
        [p] = d.sheet_paths()
        self.assertEqual((p.kind, p.style, p.points), (BETWEEN, "ps_river", ring[:3]))
        self.assertEqual(d.next_undo().label, "Draw path")
        self.assertTrue(self.canvas.find_withtag("paths"), "drawn on the map")
        # A drag from its end extends it.
        self.drag_through([pts[2], pts[3], pts[4]])
        self.assertEqual(d.paths[p.id].points, ring[:5])
        self.assertEqual(d.next_undo().label, "Extend path")
        # Esc while dragging cancels.
        c = self.canvas
        x, y = pts[4]
        c.event_generate("<ButtonPress-1>", x=int(x), y=int(y))
        x, y = pts[5]
        c.event_generate("<Motion>", x=int(x), y=int(y), state=0x100)
        app.escape()
        c.event_generate("<ButtonRelease-1>", x=int(x), y=int(y), state=0x100)
        self.pump(3)
        self.assertEqual(d.paths[p.id].points, ring[:5])
        self.assertFalse(c.find_withtag("path-draft"))

        # Through, and Shift+wheel to the next style.
        mv._wheel(SimpleNamespace(state=0x1, x=10, y=10), -1.0)
        self.assertEqual(app.path_style, "ps_stream")
        app.set_path_style("ps_road")
        app.path_kind_var.set(THROUGH)
        self.drag_through([self.xy((1, 5)), self.xy((2, 5)), self.xy((3, 5)), self.xy((4, 5))])
        road = next(q for q in d.sheet_paths() if q.kind == THROUGH)
        self.assertEqual(road.points, [(1, 5), (2, 5), (3, 5), (4, 5)])
        self.assertEqual(road.style, "ps_road")

        # Shift+drag across the road's middle step takes it off: two pieces.
        (ax, ay), (bx, by) = self.xy((2, 5)), self.xy((3, 5))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        self.drag_through([(mx, my - 20), (mx, my), (mx, my + 20)], state=0x1)
        self.assertEqual(d.next_undo().label, "Cut path")
        self.assertEqual(sorted(len(q.points) for q in d.sheet_paths() if q.kind == THROUGH),
                         [2, 2])

        # Right-click a path: its menu.
        labels = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: labels.extend(
            m.entrycget(i, "label") for i in range(m.index("end") + 1)
            if m.type(i) in ("command", "cascade"))
        try:
            (ax, ay), (bx, by) = pts[0], pts[1]
            ev = SimpleNamespace(x=(ax + bx) / 2, y=(ay + by) / 2, x_root=0, y_root=0,
                                 num=2 if app.is_mac else 3)
            mv._on_pan_press(ev)
            mv._on_pan_release(ev)
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertEqual(labels[1:], ["Rename...", "Change style", "Delete"])

        # Annotate draws paths too, with its own options row; Showcase doesn't.
        self.mode(self.ANNOTATE)
        bar = app.annotate_bar
        self.assertIs(bar._shown_context, bar.path_bar)
        app.path_kind_var.set(THROUGH)
        self.drag_through([self.xy((6, 1)), self.xy((7, 1))])
        self.assertTrue(any(q.points == [(6, 1), (7, 1)] for q in d.sheet_paths()))
        self.mode(self.SHOWCASE)
        n = len(d.paths)
        self.drag_through([self.xy((6, 3)), self.xy((7, 3))])
        self.assertEqual(len(d.paths), n)
        self.assertTrue(self.canvas.find_withtag("paths"), "Showcase shows them")
        self.mode(self.PAINT)
        self.assertIn("Path tool", app.help_text())
        self.pick_tool("select")
        self.wait(0.3)

    # ------------------------------------------------------------ 9.14
    def test_9_14_path_styles(self):
        import tkinter as tk
        from types import SimpleNamespace
        from hexmap.paths import THROUGH, WAVY
        from hexmap.ui import path_styles
        from hexmap.ui.path_styles import PathStyleDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.pick_tool("path")
        before = list(d.path_styles)
        # The window: its fields drive the live preview; OK gives the values.
        dlg = PathStyleDialog(app, "New path style", d.path_style("ps_river"))
        self.pump(3)
        self.assertTrue(dlg.preview.find_all(), "a preview over a few hexes")
        dlg.name_var.set("Lava flow")
        dlg.color = "#e0502a"
        dlg.line_var.set(WAVY)
        dlg.placement_var.set(THROUGH)
        dlg._take_tag("t_hazardous")
        dlg._changed()
        self.assertEqual(dlg.tag_list.get(0), "hazardous")
        dlg.ok()
        got = dlg.result
        self.assertEqual((got["name"], got["line"], got["placement"], got["tags"]),
                         ("Lava flow", WAVY, THROUGH, ["t_hazardous"]))
        # The strip's +: OK adds the style at the end and picks it (one undo step).
        real_show = PathStyleDialog.show
        PathStyleDialog.show = lambda self: dict(got)
        try:
            plus = app.path_bar.strip.plus
            plus._click(SimpleNamespace(x=2, y=2))
        finally:
            PathStyleDialog.show = real_show
        self.pump(3)
        lava = d.path_styles[-1]
        self.assertEqual(len(d.path_styles), len(before) + 1)
        self.assertEqual((lava.name, app.path_style, app.path_kind_var.get()),
                         ("Lava flow", lava.id, THROUGH))
        self.assertEqual(d.next_undo().label, "New path style")
        self.assertIn("Lava flow", [st.name for st in app.path_bar.strip.items()])
        # Right-click a style in the strip.
        labels = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: labels.append(
            [(m.entrycget(i, "label"), m.entrycget(i, "state"))
             for i in range(m.index("end") + 1)])
        try:
            strip = app.path_bar.strip
            for i in (0, len(strip.items()) - 1):
                a, b = strip._spans[i]
                x = (a + b) / 2 - strip.canvas.canvasx(0)   # the strip may be scrolled
                app.path_style_menu(strip, SimpleNamespace(x=x, y=5, x_root=0, y_root=0))
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertEqual(labels[0], [("Edit style...", "normal"), ("Rename...", "disabled"),
                                     ("Delete", "disabled")], "a built-in one")
        self.assertEqual([s for _l, s in labels[1]], ["normal"] * 3)
        # Edit > Path Styles... lists them all with how many paths use each.
        pid = d.draw_path(THROUGH, [(2, 2), (3, 2)], lava.id)
        app.open_path_styles()
        self.pump(5)
        win = app.path_styles_window
        self.assertEqual(win.list.size(), len(d.all_path_styles()))
        self.assertIn("(1 path)", win.list.get("end"))
        win.list.selection_clear(0, "end")
        win.list.selection_set(0)
        win._sync()
        self.assertTrue(win.buttons["Delete"].instate(["disabled"]), "River stays")
        # Deleting a used style asks first; its paths are drawn as River.
        real_confirm = app.confirm
        asked = []
        app.confirm = lambda qid, title, text, yes: asked.append(text) or True
        try:
            path_styles.delete_style(app, lava.id)
        finally:
            app.confirm = real_confirm
        self.pump(3)
        self.assertIn("1 path uses", asked[0])
        self.assertEqual(d.paths[pid].style, "ps_river")
        self.assertEqual(app.path_style, "ps_river", "the strip picks River again")
        d.undo()
        self.pump(3)
        self.assertEqual(d.paths[pid].style, lava.id)
        # Annotate draws but doesn't edit styles; the window closes there.
        self.mode(self.ANNOTATE)
        self.assertIsNone(app.path_styles_window)
        n = len(d.path_styles)
        app.new_path_style()
        self.assertEqual(len(d.path_styles), n)
        self.mode(self.PAINT)
        self.pick_tool("select")
        self.wait(0.3)

    # ------------------------------------------------------------ 9.15
    def test_9_15_the_link_tool(self):
        from hexmap.model import LINK_IN, LINK_OUT, MARKER_SHAPES
        from hexmap.ui.dialogs import MarkerDialog
        from hexmap.ui.link_tool import DRAFT
        app, c = self.app, self.canvas
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        mv = app.map_view
        surface = d.sheet.layer
        self.assertEqual(list(app.tool_buttons)[7], "link", "tool 8, after Path")
        self.press("r")
        self.assertEqual(app.tool_var.get(), "link")
        self.assertIs(app._shown_options, app.link_bar)
        self.assertIn("between the clicks", app.tool_hint("link"))
        self.assertIn("Link tool: click a hex, then another", app.help_text())
        # The one-row toolbar at 1280 px with all eight tools (9.03): everything shows,
        # and the Paintbrush's strip still has room for two swatches (S9-10). (The app
        # opens at 94% of the screen's width, so the window is put at 1280 for this.)
        geometry = self.root.geometry()
        self.root.geometry("1280x800+0+0")
        app.use_palette("pal_terrain")
        self.pick_tool("paint")
        self.wait(0.4)
        try:
            self.assertTrue(all(b.winfo_ismapped() for b in app.tool_buttons.values()))
            row = app.tools_row
            right = max(w.winfo_x() + w.winfo_width() for w in row.winfo_children())
            self.assertLessEqual(right, row.winfo_width())
            self.assertGreaterEqual(app.strip.canvas.winfo_width(), app.strip.s * 2)
        finally:
            self.root.geometry(geometry)
            self.wait(0.4)
        self.pick_tool("link")
        # First click: the hex is marked and a line follows the pointer.
        self.click((2, 2))
        self.assertEqual(mv.link.start, (surface, (2, 2)))
        self.assertIn("Linking from", app.status_var.get())
        x, y = self.xy((5, 3))
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        kinds = {c.type(i) for i in c.find_withtag(DRAFT)}
        self.assertEqual(kinds, {"polygon", "oval", "line"})
        self.click((2, 2))   # the same hex: nothing, it says why
        self.assertIn("can't link to itself", app.status_var.get())
        self.click((5, 3))
        a, b = (surface, (2, 2)), (surface, (5, 3))
        self.assertIsNotNone(d.link_between(a, b))
        self.assertEqual(d.next_undo().label, "Link hexes")
        self.assertIsNone(mv.link.start)
        self.assertEqual(c.find_withtag(DRAFT), ())
        self.assertIn("Linked Surface (2, 2) and Surface (5, 3)", app.status_var.get())
        # Already linked: nothing changes, and the status bar says so.
        steps = len(d.history.undo_stack)
        self.click((5, 3))
        self.click((2, 2))
        self.assertEqual(len(d.history.undo_stack), steps)
        self.assertIn("are linked already", app.status_var.get())
        # One-way, kept for next time; from the first click to the second.
        app.link_one_way_var.set(True)
        app.on_link_way()
        self.assertTrue(app.settings.get("link_one_way"))
        self.click((1, 1))
        self.click((4, 4))
        self.assertEqual(d.link_between((surface, (1, 1)), (surface, (4, 4))).way, LINK_OUT)
        self.assertEqual(d.link_between((surface, (4, 4)), (surface, (1, 1))).way, LINK_IN)
        app.link_one_way_var.set(False)
        app.on_link_way()
        # Across Levels: Z between the clicks; the first hex stays marked.
        caves = d.add_level("Caves", 1)
        d.show_level(surface[0])
        self.pump(5)
        self.click((3, 3))
        self.press("z")
        self.assertEqual(d.sheet.level, caves)
        self.assertEqual(mv.link.start, (surface, (3, 3)))
        texts = [c.itemcget(i, "text") for i in c.find_withtag(DRAFT) if c.type(i) == "text"]
        self.assertEqual(texts, ["from Surface"])
        self.click((3, 3))
        self.assertIsNotNone(d.link_between((surface, (3, 3)), ((caves, 0), (3, 3))))
        # Esc and another tool cancel.
        self.click((1, 2))
        app.escape()
        self.assertIsNone(mv.link.start)
        self.assertIn("Link cancelled", app.status_var.get())
        self.click((1, 2))
        self.pick_tool("select")
        self.assertIsNone(mv.link.start)
        # The marker: the chip opens the default marker; new links get it.
        real_show = MarkerDialog.show
        MarkerDialog.show = lambda dlg: {"shape": MARKER_SHAPES[1], "color": "#ff8800",
                                         "random": False}
        try:
            app.link_bar.chip.event_generate("<Button-1>", x=5, y=5)
            self.pump(3)
        finally:
            MarkerDialog.show = real_show
        self.assertEqual(d.link_marker["shape"], MARKER_SHAPES[1])
        self.assertTrue(app.link_bar.chip.find_all())
        # Annotate links too; Showcase doesn't.
        self.mode(self.ANNOTATE)
        self.pick_tool("link")
        self.assertIs(app.annotate_bar._shown_context, app.annotate_bar.link_bar)
        self.click((6, 2))
        self.click((6, 4))
        link = d.link_between((d.sheet.layer, (6, 2)), (d.sheet.layer, (6, 4)))
        self.assertEqual((link.shape, link.color), (MARKER_SHAPES[1], "#ff8800"))
        self.mode(self.SHOWCASE)
        self.click((0, 2))
        self.assertIsNone(mv.link.start)
        self.mode(self.PAINT)
        d.link_marker = {"shape": "circle", "color": "#4fc3f7", "random": True}
        app.settings.set("link_marker", None)
        self.pick_tool("select")
        self.wait(0.3)

    # ------------------------------------------------------------ 9.16
    def test_9_16_hex_borders_in_every_mode(self):
        from hexmap.shortcuts import mirror_spec
        from hexmap.ui.export_dialog import DEFAULTS, ExportDialog
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        r, check = app.renderer, app.gaps_check
        self.assertEqual(check.cget("text"), "Hex borders")
        self.assertIn("Hex borders", app.help_text())
        self.assertEqual(app.shortcuts.keys("view.gaps"), ["v"])
        self.assertEqual(mirror_spec("v"), "m", "Southpaw: M")
        # Paint: on to start; V turns them off and on, kept per mode in the settings.
        self.assertTrue(app.gaps_var.get() and r.show_gaps)
        self.press("v")
        self.assertFalse(app.gaps_var.get() or r.show_gaps)
        self.assertEqual(app.settings.get("gaps")["paint"], False)
        self.assertIn("Hex borders off", app.status_var.get())
        item = r.cell_items[(2, 2)]
        c = self.canvas
        self.assertEqual(c.itemcget(item, "outline"), c.itemcget(item, "fill"))
        self.press("v")
        self.assertTrue(r.show_gaps)
        # Annotate: its own setting, off to start; the menu item and the box work.
        self.mode(self.ANNOTATE)
        self.assertFalse(app.gaps_var.get() or r.show_gaps)
        self.assertFalse(check.instate(["disabled"]))
        self.assertEqual(app.view_menu.entrycget("Hex Borders", "state"), "normal")
        app.view_menu.invoke("Hex Borders")
        self.pump(3)
        self.assertTrue(r.show_gaps)
        self.assertEqual(app.settings.get("gaps"),
                         {"paint": True, "annotate": True, "showcase": False})
        self.mode(self.PAINT)
        self.assertTrue(r.show_gaps)
        check.invoke()
        self.pump(3)
        self.mode(self.ANNOTATE)
        self.assertTrue(r.show_gaps, "Annotate kept its own")
        self.mode(self.PAINT)
        self.assertFalse(r.show_gaps, "and Paint its own")
        check.invoke()
        self.pump(3)
        # Showcase: off to start; V shows a note that fades.
        self.mode(self.SHOWCASE)
        self.assertFalse(r.show_gaps)
        self.press("v")
        self.assertTrue(r.show_gaps)
        self.assertEqual(app.toast.label.cget("text"), "Hex borders on")
        self.assertTrue(app.toast.visible)
        self.wait(1.2 + 0.04 * 8 + 0.4)
        self.assertFalse(app.toast.visible, "the note faded")
        self.press("v")
        self.mode(self.PAINT)
        self.assertEqual(app.settings.get("gaps"),
                         {"paint": True, "annotate": True, "showcase": False})
        # Exports keep their own choice, under the new name.
        dlg = ExportDialog(self.root, app, dict(DEFAULTS), app.visible_area(),
                           app._export_what(), False)
        self.pump(2)
        texts = []

        def walk(w):
            for ch in w.winfo_children():
                if ch.winfo_class() == "TCheckbutton":
                    texts.append(ch.cget("text"))
                walk(ch)
        walk(dlg)
        dlg.destroy()
        self.assertIn("Hex borders", texts)
        self.assertNotIn("Lines between hexes", texts)
        app.settings.set("gaps", None)
        self.mode(self.ANNOTATE)
        self.mode(self.PAINT)
        self.wait(0.3)

    # ------------------------------------------------------------ 9.17
    def test_9_17_system_icons_are_images(self):
        from hexmap.ui import icon_images
        from hexmap.ui.icon_images import STATE2, icon_image, scale_of
        from hexmap.ui.symbols import SymbolButton
        from hexmap.ui.widgets import Chevron
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        scale = scale_of(app.px)
        # A header button: its icon, brighter under the pointer.
        b = SymbolButton(self.root, app.px, "stash", lambda: None)
        item = b.find_all()[0]
        self.assertEqual(b.type(item), "image")
        normal = b.itemcget(item, "image")
        b._shade(STATE2)   # what <Enter> does
        self.assertNotEqual(b.itemcget(item, "image"), normal)
        b.set_symbol("window")
        self.assertEqual(b.symbol, "window")
        box = SymbolButton(self.root, app.px, "layers", lambda: None, boxed=True)
        self.assertTrue(box.itemcget(box.find_all()[0], "image"))
        # A chevron at each size.
        for size in (10, 12, 14):
            ch = Chevron(self.root, app.px, size, "right")
            first = ch.itemcget(ch.find_all()[0], "image")
            ch.set("down")
            self.assertNotEqual(ch.itemcget(ch.find_all()[0], "image"), first)
            width = int(self.root.tk.call("image", "width", first))
            self.assertEqual(width, int(size * icon_images.nearest(scale) / 100 + 0.5))
            ch.destroy()
        b.destroy()
        box.destroy()
        # Flattened on a color: no see-through pixels.
        red = icon_image("close", scale, master=self.root, bg="#ff0000")
        self.assertEqual(tuple(red.get(0, 0)), (255, 0, 0))
        # The Layers eyes, the hover window's buttons and Air in the strip.
        self.assertEqual(app.layers_panel.eyes["shown"],
                         icon_image("eye-shown", scale, master=self.root))
        c = self.canvas
        self.assertEqual(c.type(app.map_view.hover_card.stash_mark), "image")
        self.assertEqual(c.type(app.map_view.hover_card.grip), "image")
        # A missing PNG: another scale, then a grey box of the icon's size; logged.
        real = icon_images.PNG_DIR
        kept = self.root.__dict__.pop("_hexplore_icons")   # the app's images stay alive
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy(os.path.join(real, "close@100.png"), tmp)
            icon_images.PNG_DIR = tmp
            try:
                with self.assertLogs("hexmap.ui.icon_images", "WARNING") as logs:
                    got = icon_image("close", 2.0, master=self.root)
                    self.assertEqual((got.width(), got.height()), (18, 18))
                    box_img = icon_image("eye-shown", 1.0, master=self.root, bg="#000000")
                    self.assertEqual((box_img.width(), box_img.height()), (18, 11))
                    again = icon_image("close", 2.0, STATE2, master=self.root)
                    self.assertEqual(again.width(), 18)
                self.assertTrue(any("missing" in m for m in logs.output))
                self.assertTrue(any("grey box" in m for m in logs.output))
            finally:
                icon_images.PNG_DIR = real
                self.root.__dict__["_hexplore_icons"] = kept
        self.wait(0.2)

    # ------------------------------------------------------------ 9.18
    def test_9_18_smooth_colored_shapes_and_widgets(self):
        from tkinter import ttk
        from hexmap.ui.smooth import hex_image
        from hexmap.ui.widgets import swatch_image
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        img = hex_image("#ff0000", 24, 0.42, master=self.root)
        self.assertEqual((img.width(), img.height()), (24, 24))
        self.assertEqual(tuple(img.get(12, 12))[:3], (255, 0, 0))
        self.assertTrue(img.transparency_get(0, 0))
        self.assertIs(hex_image("#ff0000", 24, 0.42, master=self.root), img, "kept")
        flat = hex_image("#ff0000", 24, 0.42, bg="#0000ff", master=self.root)
        self.assertEqual(tuple(flat.get(0, 0))[:3], (0, 0, 255))
        self.assertFalse(flat.transparency_get(0, 0))
        self.assertEqual(tuple(hex_image("red", 24, master=self.root).get(12, 12))[:3],
                         (255, 0, 0), "a color by name")
        ring = swatch_image(14, "#00ff00", hollow=True)
        self.assertTrue(ring.transparency_get(7, 7))
        # The strip's swatches and the current-color chip are images now.
        app.use_palette("pal_terrain")
        self.pick_tool("paint")
        self.pump(5)
        c = app.strip.canvas
        kinds = {c.type(i) for i in c.find_all()}
        self.assertNotIn("polygon", kinds)
        self.assertIn("image", kinds)
        # Tk's own widgets: image elements from the icon set in clam's layouts.
        st = ttk.Style(self.root)
        hx = f"hx{round(app.ui_scale * 100)}."   # each UI scale has its own (9.19)
        for name in ("Checkbutton.indicator", "Radiobutton.indicator", "Combobox.downarrow",
                     "Vertical.Scrollbar.uparrow", "Horizontal.Scrollbar.rightarrow",
                     "Spinbox.downarrow"):
            self.assertIn(hx + name, st.element_names())
        self.assertIn(hx + "Checkbutton.indicator", str(st.layout("TCheckbutton")))
        self.assertNotIn("'Checkbutton.indicator'", str(st.layout("TCheckbutton")))
        self.assertIn(hx + "Spinbox.uparrow", str(st.layout("TSpinbox")))
        # The window icon at seven sizes.
        self.assertEqual(sorted(i.width() for i in app._icon), [16, 24, 32, 48, 64, 128, 256])
        self.wait(0.2)

    # ------------------------------------------------------------ 9.19
    def test_9_19_another_monitor_scale_and_solid_outlines(self):
        """The window settles on a monitor at another scale: it is drawn again at that
        scale (on Windows dpi.MonitorScale finds it; here it is given), keeping what
        it showed. And the rubber band is a solid line."""
        from tkinter import ttk
        from hexmap.ui import dpi
        from hexmap.ui.icon_images import nearest
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 12, 10))
        if not sys.platform.startswith("win"):
            self.assertNotIn(dpi.TAG, self.root.bindtags(), "no watching off Windows")
        # The rubber band: solid now (dashes come out rough on Windows).
        x, y = self.xy((1, 1))
        c = self.canvas
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=0x1)
        c.event_generate("<B1-Motion>", x=x + 60, y=y + 40, state=0x101)
        self.pump(3)
        rubber = c.find_withtag("rubber")
        self.assertEqual(len(rubber), 1)
        self.assertEqual(c.itemcget(rubber[0], "dash"), "")
        c.event_generate("<ButtonRelease-1>", x=x + 60, y=y + 40, state=0x101)
        self.pump(3)
        # What the window shows before: a view of its own, a selection, a search, a
        # pop-out, Annotate.
        errors = []
        report = self.root.report_callback_exception
        self.root.report_callback_exception = lambda *a: errors.append(a)
        try:
            mv = app.map_view
            mv.zoom_to(36.0)
            mv.center_on((5, 5))
            self.pump(5)
            app.selection.set_many([(2, 2), (3, 3)])
            app.selection_changed()
            app.find.search_var.set("Hex")
            app.popouts["section:Grid"].pop()
            self.mode(self.ANNOTATE)
            base, size = app.ui_scale, mv.size
            w, h = mv.canvas.winfo_width(), mv.canvas.winfo_height()
            middle = mv.view.hex_at(w / 2.0, h / 2.0)
            width = self.root.winfo_width()
            self.assertFalse(app.rescale(base), "the same scale: nothing to do")
            scale = base * 1.5
            self.assertTrue(app.rescale(scale))
            self.wait(1.0)
            mv = app.map_view
            self.assertIsNot(mv, None)
            self.assertEqual(app.mode, self.ANNOTATE)
            self.assertAlmostEqual(app.ui_scale, scale)
            self.assertEqual(app.px(10), round(10 * scale))
            self.assertAlmostEqual(float(self.root.tk.call("tk", "scaling")), scale * 96 / 72,
                                   places=2)
            self.assertAlmostEqual(mv.size, size * 1.5, places=3)
            w, h = mv.canvas.winfo_width(), mv.canvas.winfo_height()
            self.assertEqual(mv.view.hex_at(w / 2.0, h / 2.0), middle, "the same place")
            self.assertEqual(sorted(app.selection.hexes), [(2, 2), (3, 3)])
            self.assertEqual(app.find.search_var.get(), "Hex")
            self.assertEqual(app.popouts["section:Grid"].kind, "float")
            self.assertGreaterEqual(self.root.winfo_width(), min(width, 1300))
            hx = f"hx{round(scale * 100)}."
            self.assertIn(hx + "Checkbutton.indicator", str(ttk.Style(self.root).layout(
                "TCheckbutton")))
            pct = nearest(scale)
            self.assertTrue(any(k[2] == pct for k in self.root.__dict__["_hexplore_icons"]),
                            "icon images at the new scale")
            # It still works: paint a hex in Paint, undo it.
            self.mode(self.PAINT)
            self.pick_tool("paint")
            self.click((6, 6))
            self.assertIsNotNone(app.doc.effective_fill((6, 6)))
            app.undo()
            self.pump(3)
            # And back.
            self.assertTrue(app.rescale(base))
            self.wait(0.8)
            self.assertEqual(app.px(100), round(100 * base))
            self.assertEqual(errors, [])
        finally:
            self.root.report_callback_exception = report
            app.popouts["section:Grid"].close()
            app.find.clear()
            self.root.geometry("1280x800+0+0")
            self.wait(0.5)

    # ------------------------------------------------------------ the end
    def test_9_99_settings_survive_a_restart(self):
        """Quit and start again: what Stage 9 remembers comes back."""
        app = self.app
        self.mode(self.PAINT)
        app.shortcuts.set_layout("southpaw")
        width = app.annotate_bar.width
        self.assertIsNotNone(width)
        app.quit()
        root = tk.Tk()
        root.geometry("1280x800+0+0")
        try:
            app2 = self.app_module.HexMapApp(root)
            for _ in range(40):
                root.update()
                time.sleep(0.005)
            # 9.02: the layout, and the one-time key update ran once.
            self.assertEqual(app2.shortcuts.layout, "southpaw")
            self.assertEqual(app2.shortcuts.keys("tool.paint"), ["9"])
            self.assertEqual(app2.settings.get("shortcut_updates"), ["stage9-orthodox-keys"])
            # 9.04: Annotate's toolbar keeps its width.
            self.assertEqual(app2.annotate_bar.width, width)
            # 9.07: a folded description stays folded.
            self.assertTrue(app2.layers_panel.hint.folded())
            app2.quit()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


if __name__ == "__main__":
    unittest.main()
