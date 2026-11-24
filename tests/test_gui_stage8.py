"""GUI test for Stage 8, one test per step (in order, on one window, like a person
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

TMP = tempfile.mkdtemp(prefix="hexmap-gui8-")
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage8GuiTest(unittest.TestCase):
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

    def key(self, keysym, state=0, widget=None):
        widget = widget or self.canvas
        widget.focus_force()
        self.pump(2)
        widget.event_generate(f"<KeyPress-{keysym}>", state=state)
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

    def docked(self):
        return self.app.docked_sections()

    # ------------------------------------------------------------ 8.01
    def test_8_01_left_panel_defaults(self):
        from hexmap.panel_layout import DEFAULT_SECTION_ORDER
        app = self.app
        self.fresh_map()
        self.assertEqual(app.section_order, DEFAULT_SECTION_ORDER)
        self.assertEqual(self.docked(), ["View", "Layers", "Grid", "Icons", "Tags"])
        for title in ("Find", "Overlays on selected hex", "Tag priority"):
            self.assertTrue(app.stash.is_stashed("section:" + title), title)
            self.assertIn("section:" + title, app.stash.buttons, "its button shows")
        self.assertTrue(app.stash.row.winfo_ismapped(), "at the top of the left panel")

        # A stashed section comes back into its place in the order.
        app.stash.unstash("section:Find")
        self.pump(3)
        self.assertEqual(self.docked()[0], "Find")
        app.stash.unstash("section:Overlays on selected hex")
        self.pump(3)
        self.assertEqual(self.docked()[:4], ["Find", "View", "Overlays on selected hex",
                                             "Layers"])

        # Hex borders (Gaps between hexes until 9.16), in the View section, is the View
        # menu's setting.
        check = app.gaps_check
        self.assertTrue(app.gaps_var.get() and app.renderer.show_gaps)
        check.invoke()
        self.pump(3)
        self.assertFalse(app.gaps_var.get())
        self.assertFalse(app.renderer.show_gaps)
        app.view_menu.invoke("Hex Borders")
        self.pump(3)
        self.assertTrue(app.gaps_var.get(), "the menu item and the box are one setting")
        self.assertTrue(app.renderer.show_gaps)
        self.mode(self.ANNOTATE)
        # 9.16: Annotate has its own setting (off to start), not greyed.
        self.assertFalse(check.instate(["disabled"]))
        self.assertEqual(app.view_menu.entrycget("Hex Borders", "state"), "normal")
        self.assertFalse(app.gaps_var.get())
        self.mode(self.PAINT)
        self.assertTrue(app.gaps_var.get())

        # Change things, then View > Reset Panel Layout puts the defaults back.
        app.move_section("Tags", 0)
        app.sections["Grid"].toggle()
        app.stash.stash("section:View")
        app.popouts["section:Layers"].pop()
        find = app.column.find_float
        find.spot = find.default.copy()
        find.spot.x += 200
        hover = app.map_view.hover_card
        hover.spot.x += 300
        self.pump(5)
        self.assertEqual(self.docked()[0], "Tags")
        app.view_menu.invoke("Reset Panel Layout")
        self.pump(10)
        self.assertEqual(app.section_order, DEFAULT_SECTION_ORDER)
        self.assertEqual(self.docked(), ["View", "Layers", "Grid", "Icons", "Tags"])
        self.assertFalse(app.sections["Grid"].collapsed, "every section open")
        self.assertIsNone(app.popouts["section:Layers"].kind, "pop-outs back in the panel")
        self.assertIsNone(find.spot, "floating panels at their default places")
        self.assertEqual(hover.spot, hover.default)
        self.assertEqual(app.settings.get("floating"), {})
        self.assertEqual(app.settings.get("section_order"), DEFAULT_SECTION_ORDER)
        self.assertEqual([k for k in app.stash.stashed if k.startswith("section:")],
                         ["section:Find", "section:Overlays on selected hex",
                          "section:Tag priority"])

    # ------------------------------------------------------------ 8.02
    def drag_divider(self, div, dx):
        x0 = div.winfo_rootx() + 2
        y0 = div.winfo_rooty() + 40
        div.event_generate("<ButtonPress-1>", x=2, y=40, rootx=x0, rooty=y0)
        div.event_generate("<B1-Motion>", x=2 + dx, y=40, rootx=x0 + dx, rooty=y0,
                           state=0x100)
        div.event_generate("<ButtonRelease-1>", x=2 + dx, y=40, rootx=x0 + dx, rooty=y0,
                           state=0x100)
        self.pump(5)

    def test_8_02_window_keeps_its_size(self):
        app = self.app
        self.fresh_map()
        for title in app.sections:
            app.stash.unstash("section:" + title)
        self.pump(5)

        def sizes():
            self.pump(5)
            return (self.root.winfo_width(), self.root.winfo_height(), app.left.winfo_width(),
                    app.right.winfo_width(), self.canvas.winfo_width())
        before = sizes()
        self.assertTrue(app.left.body._bar_shown, "the sections are taller than the panel")
        for sec in app.sections.values():
            sec.toggle()
            self.assertEqual(sizes(), before, sec.title)
        self.assertFalse(app.left.body._bar_shown)
        for sec in app.sections.values():
            sec.toggle()
            self.assertEqual(sizes(), before, sec.title)
        app.stash.stash("section:Icons")
        self.assertEqual(sizes(), before)
        app.stash.unstash("section:Icons")

        # The dividers set the panels' widths; the map takes the rest.
        left, right = app.dividers["left"], app.dividers["right"]
        self.assertTrue(left.winfo_ismapped() and right.winfo_ismapped())
        lx, mx = left.winfo_rootx(), self.canvas.winfo_rootx()
        self.assertLess(app.left.winfo_rootx() + app.left.winfo_width(), mx,
                        "the divider stands between the panel and the map")
        self.assertLessEqual(lx + left.winfo_width(), mx)
        w0 = app.left.width()
        self.drag_divider(left, 60)
        self.assertEqual(app.left.width(), w0 + 60)
        root_w, root_h, _l, _r, map_w = sizes()
        self.assertEqual((root_w, root_h), before[:2], "the window keeps its size")
        self.assertEqual(map_w, before[4] - 60)
        self.assertEqual(app.settings.get("left_width"), round((w0 + 60) / app.ui_scale))
        r0 = app.right.width()
        self.drag_divider(right, -40)
        self.assertEqual(app.right.width(), r0 + 40, "dragged left, the right panel widens")
        self.assertEqual(app.settings.get("right_width"), round((r0 + 40) / app.ui_scale))
        self.assertEqual(sizes()[:2], before[:2])
        self.drag_divider(left, -5000)
        self.assertEqual(app.left.width(), app.px(200), "never narrower than 200")
        self.drag_divider(left, 5000)
        self.assertGreaterEqual(self.canvas.winfo_width(), app.px(240) - 2,
                                "the map keeps some room")

        # Hex details at the right keeps its width whatever it shows.
        now = sizes()
        app.doc.set_name([(2, 2)], "A very long name " * 8)
        self.click((2, 2))
        self.assertEqual(sizes(), now)

        # Folding a panel hides its divider; Annotate hides both.
        app.left.toggle()
        self.pump(3)
        self.assertFalse(left.winfo_ismapped())
        app.left.toggle()
        self.pump(3)
        self.assertTrue(left.winfo_ismapped())
        self.mode(self.ANNOTATE)
        self.assertFalse(left.winfo_ismapped() or right.winfo_ismapped())
        self.mode(self.PAINT)
        self.assertTrue(left.winfo_ismapped() and right.winfo_ismapped())
        app.reset_panel_layout()
        self.pump(5)
        self.assertEqual((app.left.width(), app.right.width()), (w0, r0),
                         "Reset Panel Layout puts the widths back too")
        self.assertIsNone(app.settings.get("left_width"))

    # ------------------------------------------------------------ 8.03
    def test_8_03_dock_the_hover_window(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        card = app.map_view.hover_card
        self.assertFalse(app.hover_docked, "it floats by default")
        self.assertTrue(card.visible and card.dock_shown)
        self.assertNotIn("Hover", app.sections)
        self.assertFalse(app.hover_section.frame.winfo_ismapped())
        card.spot.x += 40   # a floating place of its own, to come back to
        card.layout()
        floating_spot = card.spot.copy()

        # The dock button in its header puts it at the very top of the left panel.
        x0, y0, x1, y1 = card._dock_rect
        x, y = int((x0 + x1) / 2), int((y0 + y1) / 2)
        self.canvas.event_generate("<ButtonPress-1>", x=x, y=y)
        self.canvas.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.pump(5)
        self.assertTrue(app.hover_docked)
        self.assertTrue(app.settings.get("hover_docked"))
        self.assertEqual(self.docked()[0], "Hover")
        self.assertFalse(card.visible, "not over the map while docked")
        self.assertTrue(app.hover_section.frame.winfo_ismapped())
        app.stash.unstash("section:Find")
        self.pump(3)
        self.assertEqual(self.docked()[:2], ["Hover", "Find"], "above Find")

        # It still shows the hex under the pointer.
        d.set_name([(3, 2)], "Brightwater")
        app.map_view.set_hover((3, 2))
        self.pump(3)
        self.assertEqual(app.hover_panel.title.cget("text"), "Brightwater")
        app.map_view.set_hover(None)
        self.pump(2)
        self.assertEqual(app.hover_panel.title.cget("text"), "Hover over a hex")

        # The standard section rules: fold, drag, stash, pop out.
        sec = app.hover_section
        sec.toggle()
        self.assertTrue(sec.collapsed)
        sec.toggle()
        app.move_section("Hover", 2)
        self.assertEqual(self.docked().index("Hover"), 2)
        app.stash.stash("hover")
        self.pump(3)
        self.assertNotIn("Hover", self.docked())
        self.assertFalse(app.hover_visible_var.get(), "View > Hover Window follows")
        self.assertFalse(card.visible)
        app.view_menu.invoke("Hover Window")
        self.pump(3)
        self.assertEqual(self.docked().index("Hover"), 2, "back in its place")
        pop = app.popouts["hover"]
        pop.pop()
        self.pump(5)
        self.assertEqual(pop.kind, "float")
        self.assertNotIn("Hover", self.docked())
        app.map_view.set_hover((3, 2))
        self.pump(2)
        self.assertEqual(app.hover_panel.title.cget("text"), "Brightwater")
        pop.close()
        self.pump(3)
        self.assertIn("Hover", self.docked())

        # Annotate and Showcase have no left panel: there it floats as before.
        self.mode(self.ANNOTATE)
        self.assertTrue(card.visible)
        self.assertFalse(card.dock_shown, "docking is Paint's")
        self.mode(self.PAINT)
        self.assertFalse(card.visible)
        self.assertTrue(card.dock_shown)

        # Undocking from the section's header floats it at its last floating place.
        app.undock_hover()
        self.pump(3)
        self.assertFalse(app.hover_docked)
        self.assertTrue(card.visible)
        self.assertEqual(card.spot, floating_spot)
        self.assertNotIn("Hover", app.section_order)
        self.assertFalse(app.settings.get("hover_docked"))
        app.dock_hover()
        self.pump(3)
        self.assertEqual(self.docked()[0], "Hover", "docked again: at the very top")
        app.reset_panel_layout()
        self.pump(3)
        self.assertFalse(app.hover_docked, "Reset Panel Layout floats it")
        app.dock_hover()   # docked for the restart test (8_99)
        self.pump(3)

    # ------------------------------------------------------------ 8.04
    def assert_centered(self, win):
        from hexmap.ui.place import screen_area
        self.pump(5)
        ax, ay, aw, ah = screen_area(self.root)
        cx = win.winfo_rootx() + win.winfo_width() / 2
        cy = win.winfo_rooty() + win.winfo_height() / 2
        self.assertAlmostEqual(cx, ax + aw / 2, delta=12, msg=win.title())
        self.assertAlmostEqual(cy, ay + ah / 2, delta=12, msg=win.title())

    def answer(self, find, act, ms=150):
        """Run `act(window)` on the dialog `find()` returns, once it is open."""
        seen = {}

        def go():
            win = find()
            if win is None:
                self.root.after(50, go)
                return
            seen["win"] = win
            act(win)
        self.root.after(ms, go)
        return seen

    def dialog(self, cls):
        for w in self.root.winfo_children():
            if isinstance(w, cls) and w.winfo_ismapped():
                return w
        return None

    def test_8_04_centered_dialogs_and_clear_paint(self):
        from hexmap.ui import dialogs
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.root.geometry("900x700+40+20")   # the window off-center, smaller than the screen
        self.wait(0.3)

        # A dialog, and the bigger windows, open centered on the screen.
        def check_and_cancel(win):
            self.assert_centered(win)
            win.cancel()
        seen = self.answer(lambda: self.dialog(dialogs.StringDialog), check_and_cancel)
        dialogs.StringDialog(self.root, app.px, "Rename", "Name:", "x").show()
        self.assertIn("win", seen)
        app.open_palette_manager()
        self.assert_centered(app.palette_manager)
        app.palette_manager.close()
        app.open_shortcuts()
        self.assert_centered(app.shortcuts_window)
        app.shortcuts_window.close()
        app.show_help()
        self.assert_centered(app.help_window)
        app.help_window.close()
        app.open_details_window([(1, 1)])
        self.assert_centered(app.details_window)
        app.details_window.close()

        # Clear Paint asks first; Cancel keeps the paint.
        d.set_paint((1, 1), "#aa3344")
        d.set_paint((2, 2), "#aa3344")
        d.seal_history()
        asked = {}

        def read_and_cancel(w):
            asked["title"] = w.title()
            asked["texts"] = [c.cget("text") for c in w.body.winfo_children()
                              if c.winfo_class() in ("TLabel", "TCheckbutton")]
            asked["buttons"] = [b.cget("text") for b in w.buttons.winfo_children()]
            w.cancel()
        self.answer(lambda: self.dialog(dialogs.ConfirmDialog), read_and_cancel)
        app.clear_paint()
        self.assertEqual(asked["title"], "Clear Paint")
        self.assertEqual(asked["texts"], [
            "Clear all paint on this Level and Scale? You can undo this.", "Don't ask again"])
        self.assertEqual(asked["buttons"], ["Cancel", "Clear"])
        self.assertEqual(d.cells[(1, 1)].paint, "#aa3344")

        # Clear, with "Don't ask again" ticked: cleared, and not asked next time.
        def tick_and_clear(w):
            self.assert_centered(w)
            w.skip_var.set(True)
            w.yes_button.invoke()
        self.answer(lambda: self.dialog(dialogs.ConfirmDialog), tick_and_clear)
        bar_button = next(b for b in app.tools_row.winfo_children()   # 8.09: the top row
                          if b.winfo_class() == "TButton" and b.cget("text") == "Clear paint")
        bar_button.invoke()
        self.assertFalse(d._has_paint((1, 1)))
        self.assertEqual(app.settings.get("dont_ask"), ["clear_paint"])
        app.undo()
        self.assertTrue(d._has_paint((1, 1)), "undoable")
        app.edit_menu.invoke("Clear Paint")   # no question now
        self.assertFalse(d._has_paint((1, 1)))

        # Help > Show Warnings Again asks again.
        help_menu = self.root.nametowidget(self.root.nametowidget(self.root.cget("menu"))
                                           .entrycget("Help", "menu"))
        help_menu.invoke("Show Warnings Again")
        self.assertEqual(app.settings.get("dont_ask"), [])
        app.undo()
        seen = self.answer(lambda: self.dialog(dialogs.ConfirmDialog), lambda w: w.cancel())
        app.clear_paint()
        self.assertIn("win", seen)
        self.assertTrue(d._has_paint((1, 1)))
        # Where clearing is refused (Annotate), it says so instead of asking.
        self.mode(self.ANNOTATE)
        app.clear_paint()
        self.assertIsNone(self.dialog(dialogs.ConfirmDialog))
        self.assertTrue(d._has_paint((1, 1)))
        self.mode(self.PAINT)
        self.root.geometry("1280x800+0+0")
        self.wait(0.3)

    # ------------------------------------------------------------ 8.05
    def shown_sections(self, form):
        return [t for t in form.order if form.sections[t].frame.winfo_manager() == "pack"]

    def drag_header(self, form, title, onto, below=False):
        """Drag a Hex details section by its header onto another's top (or bottom)."""
        src, dst = form.sections[title].label, form.sections[onto].frame
        self.pump(3)
        x, y = src.winfo_rootx() + 4, src.winfo_rooty() + 4
        ty = dst.winfo_rooty() + (dst.winfo_height() - 2 if below else 2)
        src.event_generate("<ButtonPress-1>", x=4, y=4, rootx=x, rooty=y)
        for yy in (y + (8 if ty > y else -8), ty):
            src.event_generate("<B1-Motion>", x=4, y=4 + yy - y, rootx=x, rooty=yy, state=0x100)
        src.event_generate("<ButtonRelease-1>", x=4, y=4 + ty - y, rootx=x, rooty=ty,
                           state=0x100)
        self.pump(5)

    def test_8_05_hex_details_sections(self):
        from hexmap.ui.details import DETAILS_SECTIONS, FIELDS_HELP, details_layout
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        form = app.details
        self.assertEqual(self.shown_sections(form), ["Coordinates"], "nothing selected")
        self.click((2, 2))
        self.assertEqual(list(DETAILS_SECTIONS),
                         ["Coordinates", "Name", "Links", "Fields", "Icons", "Tags"])
        self.assertEqual(self.shown_sections(form), list(DETAILS_SECTIONS))
        self.assertIs(form.attachment.entry.master, form.sections["Name"].body,
                      "the attachment is in Name, under the name box")
        self.assertNotIn("Notes", form.sections, "the notes are apart")

        # Folding is shared by every Hex details, the pop-up included, and remembered.
        app.open_details_window([(2, 2)])
        win = app.details_window.form
        form.sections["Name"].toggle()
        self.pump(3)
        self.assertTrue(win.sections["Name"].collapsed)
        self.assertEqual(app.settings.get("details_sections")["folded"], ["Name"])
        win.sections["Name"].toggle()
        self.pump(3)
        self.assertFalse(form.sections["Name"].collapsed)

        # Dragging a header moves the section, everywhere; a click still folds.
        self.drag_header(form, "Tags", "Coordinates")
        self.assertEqual(form.order[0], "Tags")
        self.assertEqual(self.shown_sections(win)[0], "Tags")
        self.assertEqual(self.shown_sections(app.column.details)[0], "Tags", "Annotate's too")
        self.assertFalse(form.sections["Tags"].collapsed, "a drag doesn't fold")
        self.drag_header(win, "Name", "Tags", below=True)
        self.assertEqual(form.order[:3], ["Tags", "Name", "Coordinates"])
        self.assertEqual(app.settings.get("details_sections")["order"][:2], ["Tags", "Name"])
        app.details_window.close()

        # The Fields section explains fields, on its header and its empty-state text.
        fields = form.sections["Fields"]
        self.assertEqual(form.fields_note.cget("text"),
                         "No fields yet. Tags with fields add them here.")
        for w in (fields.label, form.fields_note):
            w.event_generate("<Enter>")
            self.wait(0.8)
            shown = [c for c in w.winfo_children() if c.winfo_class() == "Toplevel"]
            self.assertTrue(shown, w)
            label = shown[0].winfo_children()[0]
            self.assertEqual(label.cget("text"), FIELDS_HELP)
            self.assertEqual(int(label.cget("wraplength")), app.px(380))
            w.event_generate("<Leave>")
            self.pump(2)
        self.assertEqual(FIELDS_HELP, (
            "A field is a labeled box that a tag adds to every hex carrying it, so you can "
            "fill in, search and compare the same fact across hexes.\n\nExamples:\n"   # 9.05
            "* An \"Explored\" yes/no field on every biome hex lets a rule mark unexplored "
            "hexes so the party's progress shows on the map.\n"
            "* A \"Controlled by\" pick-from-a-list field holding your factions lets Find "
            "show every hex the Cult of Kurtulmak holds."))
        # Hand-edited settings: unknown titles go, missing sections keep their places.
        app.settings.set("details_sections", {"order": ["Tags", "Bogus", "Name", "Tags"],
                                              "folded": ["Bogus", "Icons", 3]})
        order, folded = details_layout(app.settings)
        self.assertEqual(sorted(order), sorted(DETAILS_SECTIONS))
        self.assertLess(order.index("Tags"), order.index("Name"))
        self.assertEqual(folded, {"Icons"})
        app.settings.set("details_sections", "nonsense")
        self.assertEqual(details_layout(app.settings), (list(DETAILS_SECTIONS), set()))
        form._save_layout(list(DETAILS_SECTIONS), set())

    # ------------------------------------------------------------ 8.06
    def test_8_06_notes_on_their_own_side(self):
        from types import SimpleNamespace
        from hexmap.ui.details import MIXED, SPLIT_WIDTH
        from hexmap.ui.widgets import ScrollableFrame
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.set_notes([(2, 2)], "A walled market town.\n" * 40)
        d.set_notes([(3, 2)], "Ruins.")
        d.seal_history()
        self.click((2, 2))
        panel = app.details

        # Paint's docked panel is narrow: one column, the notes below the sections.
        self.assertLess(panel.winfo_width(), app.px(SPLIT_WIDTH))
        self.assertEqual(panel._sides, (True, False))
        self.assertFalse(panel.divider.winfo_ismapped())
        notes = panel.notes_section.frame
        self.assertGreater(notes.winfo_rooty(), panel.left.winfo_rooty())
        self.assertAlmostEqual(notes.winfo_rootx(), panel.left.winfo_rootx(), delta=2)

        # The pop-up is wide: the notes fill the right side, the divider between.
        app.open_details_window([(2, 2)])
        win = app.details_window
        win.geometry(f"{app.px(860)}x{app.px(480)}")
        self.wait(0.4)
        form = win.form
        self.assertEqual(form._sides, (True, True))
        self.assertTrue(form.divider.winfo_ismapped())
        notes = form.notes_section.frame
        self.assertGreater(notes.winfo_rootx(), form.left.winfo_rootx() + form.left.winfo_width())
        self.assertAlmostEqual(notes.winfo_rooty(), form.left.winfo_rooty(), delta=2)
        self.assertGreater(notes.winfo_height(), form.winfo_height() * 0.8, "the whole side")
        room = form._split_room()
        self.assertAlmostEqual(form.left.winfo_width(), room / 2, delta=3, msg="the middle")

        # Each side scrolls on its own.
        self.assertTrue(form.left._bar_shown)
        text = form.notes.text
        before = (form.left._canvas.yview()[0], text.yview()[0])
        ScrollableFrame._dispatch(SimpleNamespace(x_root=text.winfo_rootx() + 20,
                                                  y_root=text.winfo_rooty() + 20, delta=-120))
        self.pump(3)
        self.assertEqual(form.left._canvas.yview()[0], before[0], "the wheel over the notes")
        name = form.name.entry
        ScrollableFrame._dispatch(SimpleNamespace(x_root=name.winfo_rootx() + 5,
                                                  y_root=name.winfo_rooty() + 5, delta=-120))
        self.pump(3)
        self.assertGreater(form.left._canvas.yview()[0], before[0])
        text.yview_moveto(1.0)
        self.pump(2)
        self.assertGreater(text.yview()[0], 0, "the notes scroll in their own box")

        # The divider sets the share, remembered, and kept clear of the edges.
        self.drag_divider(form.divider, 80)
        self.assertAlmostEqual(form.left.winfo_width(), room / 2 + 80, delta=3)
        self.assertAlmostEqual(app.settings.get("details_split"),
                               form.left.winfo_width() / room, delta=0.01)
        self.drag_divider(form.divider, 5000)
        self.assertLessEqual(form.left.winfo_width(), room - app.px(200) + 1)

        # The notes fold like a section, in both layouts and everywhere.
        form.notes_section.toggle()
        self.pump(3)
        self.assertTrue(panel.notes_section.collapsed)
        self.assertFalse(panel.notes.text.winfo_ismapped())
        self.assertIn("Notes", app.settings.get("details_sections")["folded"])
        panel.notes_section.toggle()
        self.pump(3)
        self.assertFalse(form.notes_section.collapsed)
        win.close()

        # Several hexes: the notes side shows that they differ.
        app.selection.set_many({(2, 2), (3, 2)}, anchor=(3, 2))
        app.selection_changed()
        self.pump(3)
        self.assertEqual(panel.notes.text.get("1.0", "end-1c"), MIXED)
        # Nothing selected: no notes, the hint instead.
        app.clear_selection()
        self.pump(3)
        self.assertEqual(panel._sides, (False, False))
        self.assertFalse(panel.notes_section.frame.winfo_ismapped())
        self.assertTrue(panel.placeholder.winfo_ismapped())

        # Popped out, Hex details opens wide enough for two sides; sized narrower it goes
        # to one column, and wider it splits again.
        self.click((2, 2))
        pop = app.popouts["details"]
        pop.pop()
        self.wait(0.4)
        self.assertEqual(panel._sides, (True, True))
        pop.floater.resize(app.px(420), app.px(500))
        self.wait(0.4)
        self.assertEqual(panel._sides, (True, False))
        pop.floater.resize(app.px(700), app.px(500))
        self.wait(0.4)
        self.assertEqual(panel._sides, (True, True))
        pop.floater.size = None
        pop.close()
        self.pump(5)
        self.assertEqual(panel._sides, (True, False))
        app.settings.set("details_split", 0.5)

    # ------------------------------------------------------------ 8.07
    def press(self, keysym):
        self.canvas.focus_force()
        self.canvas.event_generate("<Key>", keysym=keysym)
        self.pump(2)

    def test_8_07_toolbar_order_and_shift_click_fill(self):
        from hexmap.ui.map_view import TOOL_HINTS
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        # 8.14 puts Move at place 5; 9.13 adds Path after Erase, 9.15 Link after Path.
        names = ["Select", "Paintbrush", "Icon Stamp", "Tag Stamp", "Move", "Erase", "Path",
                 "Link"]
        self.assertEqual([b.cget("text") for b in app.tool_buttons.values()], names)
        bar = [b.cget("text") for b in app.annotate_bar.tools.winfo_children()
               if b.winfo_class() == "TRadiobutton"]
        self.assertEqual(bar, names, "Annotate's toolbar too")
        # 9.02: the Orthodox keys.
        self.assertEqual(app.tool_buttons["paint"].tooltip.current_text(), "Paintbrush (2)")
        self.assertEqual(app.tool_buttons["stamp"].tooltip.current_text(), "Icon Stamp (3)")
        for keysym, tool in (("2", "paint"), ("3", "stamp"), ("4", "tags"), ("w", "erase"),
                             ("q", "move"), ("1", "select")):
            self.press(keysym)
            self.assertEqual(app.tool_var.get(), tool, keysym)
        for keysym in ("5", "6"):   # 5 and 6 went in 9.02 (R, Fill's, is Link's since 9.15)
            self.press(keysym)
            self.assertEqual(app.tool_var.get(), "select", keysym)
        help_text = app.help_text()
        self.assertIn("2: Paintbrush tool", help_text)
        self.assertIn("3: Icon Stamp tool", help_text)
        self.assertNotIn("Fill", help_text)
        self.assertIn("Shift+click with the Paintbrush: fill", help_text)
        self.assertIn("Shift+click fills", TOOL_HINTS["paint"])
        self.assertNotIn("fill", TOOL_HINTS)

        # Shift+click with the Paintbrush fills from the clicked hex, as one undo step.
        for h in ((2, 2), (3, 2), (4, 2)):
            d.set_paint(h, "#335577")
        d.set_paint((5, 2), "#aa0000")
        d.seal_history()
        app.set_fill("#e0c27a")
        self.assertEqual(app.tool_var.get(), "paint")
        steps = len(d.history.undo_stack)
        x, y = self.xy((3, 2))
        x2, y2 = self.xy((1, 4))
        c = self.canvas
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=0x1)
        c.event_generate("<B1-Motion>", x=x2, y=y2, state=0x101)   # the drag does nothing more
        c.event_generate("<ButtonRelease-1>", x=x2, y=y2, state=0x1)
        self.pump(3)
        for h in ((2, 2), (3, 2), (4, 2)):
            self.assertEqual(d.cells[h].paint, "#e0c27a", h)
        self.assertEqual(d.cells[(5, 2)].paint, "#aa0000", "another color stops the fill")
        self.assertNotIn((1, 4), d.cells, "only the first hex of a Shift+drag fills")
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        self.assertEqual(d.history.undo_stack[-1].label, "Fill")
        app.undo()
        self.assertEqual(d.cells[(3, 2)].paint, "#335577")
        # A plain click still paints one hex.
        self.click((1, 1))
        self.assertEqual(d.cells[(1, 1)].paint, "#e0c27a")
        self.assertNotIn((1, 2), d.cells)
        app.tool_var.set("select")
        app._on_tool_change()

    # ------------------------------------------------------------ 8.08
    def test_8_08_palettes_and_the_plus_hexagon(self):
        from hexmap.ui.icon_editor import IconEditor
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.tool_var.set("paint")   # 9.03: the strip shows with the Paintbrush only
        app._on_tool_change()
        self.pump(3)
        values = list(app.palette_cb.cget("values"))
        self.assertEqual(values[:6], ["Terrain & Biomes", "Muted Terrain", "Underground",
                                      "Muted Underground", "Basic", "Political"])   # 9.11
        self.assertEqual(d.active_palette, "pal_terrain", "a new map uses Terrain & Biomes")
        self.assertEqual(app.strip.palette.name, "Terrain & Biomes")
        self.assertEqual([sw.name for sw in app.strip.items()[:2]], ["Air", "Void"])

        # The + hexagon sits at the far right of the strip, in Paint and in Annotate.
        plus = app.strip.plus
        self.assertTrue(plus.winfo_ismapped())
        self.assertGreaterEqual(plus.winfo_rootx(),
                                app.strip.canvas.winfo_rootx() + app.strip.canvas.winfo_width())
        self.assertIsNotNone(app.annotate_bar.strip.plus)

        def editor():
            for w in self.root.winfo_children():
                if isinstance(w, IconEditor) and w.winfo_ismapped():
                    return w
            return None

        # On a built-in palette it first offers an editable copy.
        asked = []
        real = self.app_module.messagebox.askyesno
        self.app_module.messagebox.askyesno = lambda title, msg, **kw: asked.append(msg) or False
        try:
            plus.command()
            self.assertIn("“Terrain & Biomes (copy)”", asked[0])
            self.assertEqual(d.active_palette, "pal_terrain", "No: nothing changes")
            self.assertIsNone(editor())
            self.app_module.messagebox.askyesno = lambda title, msg, **kw: True

            def make_it(win):
                session = win.session
                self.assertEqual(win.title(), "New swatch in Terrain & Biomes (copy)")
                session.draft.fill = "#7a4b8c"
                session.draft.tags.append("t_swamp")
                session.add(d.palette_icon("p_star"))
                session.name_var.set("blight")
                win.ok_button.invoke()
            self.answer(editor, make_it)
            steps = len(d.history.undo_stack)
            plus.command()
        finally:
            self.app_module.messagebox.askyesno = real
        pal = d.palette(d.active_palette)
        self.assertEqual(pal.name, "Terrain & Biomes (copy)")
        self.assertFalse(pal.builtin)
        sw = pal.swatches[-1]
        self.assertEqual((sw.fill, sw.name, sw.tags), ("#7a4b8c", "blight", ["t_swamp"]))
        self.assertEqual(len(sw.icons), 1)
        self.assertEqual(app.current_link, (pal.id, sw.id), "picked for painting")
        self.assertEqual(app.strip.palette.id, pal.id)
        self.assertEqual(d.next_undo().label, "New swatch")
        self.assertEqual(len(d.history.undo_stack), steps + 2, "the copy, then the swatch")
        self.assertEqual(d.history.undo_stack[-2].label, "New palette")
        self.click((2, 2))
        self.assertIn("t_swamp", d.color_tags((2, 2)), "it carries its tags")

        # Cancel leaves the palette as it was; Undo takes the swatch back.
        n = len(pal.swatches)
        self.answer(editor, lambda win: win.finish(False))
        plus.command()
        self.assertEqual(len(pal.swatches), n)
        app.undo()   # the paint
        app.undo()   # the new swatch
        self.assertEqual(len(d.palette(pal.id).swatches), n - 1)

        # Annotate shows the + too, but palettes are Paint's (S4-17): it says so.
        self.mode(self.ANNOTATE)
        app.annotate_bar.strip.plus.command()
        self.assertIsNone(editor())
        self.assertIn("Paint", app._flash)
        self.mode(self.PAINT)
        app.use_palette("pal_terrain")

    def test_8_09_icon_palettes(self):
        from types import SimpleNamespace as E
        from hexmap.ui.icon_editor import IconEditor
        from hexmap.ui.icon_palette_dialog import PaletteIconSession
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))

        # The Icon Stamp's options row: an icon palette and its strip, in place of the
        # color palette, under the tools (8.09).
        app.tool_var.set("stamp")
        app._on_tool_change()
        self.pump(5)
        self.assertTrue(app.icon_strip.winfo_ismapped())
        self.assertFalse(app.strip.winfo_ismapped())
        values = list(app.icon_palette_cb.cget("values"))
        self.assertEqual(values[:5], ["Shapes", "Arrows", "Monochrome", "Letters & Numbers",
                                      "Symbols"])
        self.assertEqual(values[-1], "Edit icon palettes...")
        self.assertEqual(app.icon_strip.palette.id, "ipal_shapes")
        self.assertGreater(app.icon_strip.winfo_rooty(), app.tool_buttons["stamp"].winfo_rooty())
        # The left Icons section no longer holds the icons; it keeps "Stamp at the hex
        # center".
        body = app.sections["Icons"].body
        kids = body.winfo_children()
        self.assertFalse([w for w in kids if w.winfo_class() == "Canvas"])
        self.assertIn("Stamp at the hex center",
                      [str(w.cget("text")) for w in kids if w.winfo_class() == "TCheckbutton"])
        # Clicking an icon picks it; pointing at one names it in the status bar.
        strip = app.icon_strip
        i = strip.index_of("p_ring")
        x = strip._spans[i][0] + strip.s // 2
        strip._motion(E(x=x, y=4))
        self.assertEqual(app.status_var.get(), "Ring")
        strip._press(E(x=x, y=4, x_root=0, y_root=0))
        strip._release(E(x_root=0, y_root=0))
        self.assertEqual(app.stamp_icon, "p_ring")
        self.click((2, 2))
        self.assertEqual(d.cells[(2, 2)].icons[0].link, "p_ring")
        app.use_icon_palette("ipal_arrows")
        self.wait(0.2)
        self.assertEqual(app.icon_strip.palette.id, "ipal_arrows")
        self.assertEqual(app.icon_palette_var.get(), "Arrows")

        def editor():
            for w in self.root.winfo_children():
                if isinstance(w, IconEditor) and w.winfo_ismapped():
                    return w
            return None

        # The + hexagon: on a built-in palette it first offers an editable copy; then
        # the icon editor's single-icon mode makes the icon, and OK adds and picks it.
        asked = []
        real = self.app_module.messagebox.askyesno
        self.app_module.messagebox.askyesno = lambda t, msg, **kw: asked.append(msg) or True
        try:
            def make_it(win):
                self.assertEqual(win.title(), "New icon in Arrows (copy)")
                self.assertFalse(win.session.editable_layers)
                win.session.update(None, {"shape": "diamond", "fill": "#4fc3f7"})
                win.session.name_var.set("Waypoint")
                win.ok_button.invoke()
            self.answer(editor, make_it)
            steps = len(d.history.undo_stack)
            strip.plus.command()
        finally:
            self.app_module.messagebox.askyesno = real
        self.assertIn("“Arrows (copy)”", asked[0])
        pal = d.icon_palette(d.active_icon_palette)
        self.assertEqual((pal.name, pal.builtin), ("Arrows (copy)", False))
        icon = pal.icons[-1]
        self.assertEqual((icon.name, icon.shape, icon.fill), ("Waypoint", "diamond", "#4fc3f7"))
        self.assertEqual(app.stamp_icon, icon.id, "picked for stamping")
        self.assertEqual([e.label for e in d.history.undo_stack[steps:]],
                         ["New icon palette", "New palette icon"])
        self.wait(0.2)
        self.assertEqual(app.icon_strip.palette.id, pal.id)
        self.click((3, 3))
        self.assertEqual(d.cells[(3, 3)].icons[0].link, icon.id)
        self.assertEqual(d.cells[(3, 3)].icons[0].fill, "#4fc3f7", "it carries its whole look")
        # Dragging an icon from the strip onto the map drops it there.
        c = self.canvas
        hx, hy = self.xy((4, 4))
        # In window pixels: the strip may be scrolled (9.03 made it narrower).
        sx = strip._spans[strip.index_of(icon.id)][0] + strip.s // 2 - strip.canvas.canvasx(0)
        strip._press(E(x=sx, y=4, x_root=0, y_root=0))
        strip._drag_motion(E(x_root=c.winfo_rootx() + hx, y_root=c.winfo_rooty() + hy))
        strip._release(E(x_root=c.winfo_rootx() + hx, y_root=c.winfo_rooty() + hy))
        self.pump(3)
        self.assertEqual(d.cells[(4, 4)].icons[0].link, icon.id)
        # Cancel adds nothing.
        n = len(pal.icons)
        self.answer(editor, lambda win: win.finish(False))
        strip.plus.command()
        self.assertEqual(len(d.icon_palette(pal.id).icons), n)

        # Edit > Icon Palettes...: the palettes, their icons drawn, and an icon opens in
        # the icon editor, where each change is an undo step.
        app.open_icon_palette_manager()
        self.pump(5)
        pm = app.icon_palette_manager
        names = [pm.list.get(k).strip(" ▸") for k in range(pm.list.size())]
        self.assertEqual(names[:2], ["Shapes  (built-in)", "Arrows  (built-in)"])
        self.assertIn("Arrows (copy)", names)
        self.assertEqual(pm.selected().id, pal.id, "it opens on the palette on show")
        self.assertTrue(pm.canvas.find_all())
        pm.selected_icon = icon.id
        pm._edit()
        self.pump(5)
        ed = pm.icon_editor
        self.assertIsInstance(ed.session, PaletteIconSession)
        ed._set({"rotation": 45.0}, merge=False)
        self.assertEqual(d.palette_icon(icon.id).rotation, 45.0)
        self.assertEqual(d.next_undo().label, "Edit palette icon")
        self.assertEqual(d.cells[(3, 3)].icons[0].rotation, 0.0, "stamps keep their own look")
        app.undo()
        self.assertEqual(d.palette_icon(icon.id).rotation, 0.0)
        # A built-in icon opens read-only.
        pm.list.selection_clear(0, "end")
        pm.list.selection_set(0)
        pm._show()
        self.assertEqual(str(pm.edit_btn.cget("text")), "View...")
        self.assertIn("disabled", pm.palette_buttons["Rename"].state())
        pm._edit()
        self.pump(5)
        self.assertIn("read-only", pm.icon_editor.title())
        pm.close()
        self.pump(3)
        self.assertIsNone(app.icon_palette_manager)

        # Annotate stamps with the same strip; its + says icon palettes are Paint's.
        self.mode(self.ANNOTATE)
        bar = app.annotate_bar
        self.assertTrue(bar.icon_strip.winfo_ismapped())
        self.assertEqual(bar.icon_strip.palette.id, pal.id)
        bar.icon_strip.plus.command()
        self.assertIsNone(editor())
        self.assertIn("Paint", app._flash)
        self.mode(self.PAINT)
        app.use_icon_palette("ipal_shapes")
        app.set_stamp_icon("p_star")
        app.tool_var.set("select")
        app._on_tool_change()

    def test_8_10_icons_carry_tags(self):
        from types import SimpleNamespace as E
        from hexmap.icons import Icon
        from hexmap.ui import icon_palette_dialog as ipd
        from hexmap.ui.icon_editor import IconEditor
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        pid = d.create_icon_palette("Places")
        town = d.add_palette_icon(pid, Icon(id="p_town8", shape="square", fill="#e57373",
                                            name="Town"))

        # The icon editor's Tags area (Edit icon... in the strip, Edit... in the manager).
        ed = app.edit_palette_icon(pid, town)
        self.pump(5)
        real_pick = ipd.pick_tag
        ipd.pick_tag = lambda *a: "t_city"
        try:
            ed.session._add_tag()
        finally:
            ipd.pick_tag = real_pick
        self.assertEqual(d.palette_icon(town).carried_tags, ["t_city"])
        self.assertEqual(d.next_undo().label, "Icon tags")
        self.wait(0.2)
        self.assertEqual(ed.session.tag_list.get(0, "end"), ("settlement > city",))
        ed.close()

        # Stamped, the hex has the tag: marked "icon" in Hex details, named in the hover
        # window, and it can be blocked on the hex.
        app.use_icon_palette(pid)
        app.set_stamp_icon(town)
        self.click((2, 2))
        self.assertEqual(d.all_tags((2, 2)), ["t_city"])
        app.tool_var.set("select")
        app._on_tool_change()
        app.go_to_hex((2, 2))
        self.wait(0.3)
        form = app.details
        self.assertIn("icon", form.tag_tree.item("t_city", "text"))
        self.assertIn("From the icon “Town (Places)”", form._rule_rows["t_city"])
        self.assertIn(("settlement > city", "icon", "Town (Places)"), app.tag_rows((2, 2)))
        labels = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: labels.extend(
            m.entrycget(i, "label") for i in range(m.index("end") + 1)
            if m.type(i) == "command")
        try:
            tree = form.tag_tree
            tree.see("t_city")
            self.pump(2)
            x, y, _w, _h = tree.bbox("t_city")
            form._on_tag_menu(E(x=x + 4, y=y + 2, x_root=0, y_root=0))
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertIn("Block on this hex (its icon doesn't add it here)", labels)
        self.assertIn("Let its icon add it again", labels)
        form._override("t_city", "block")
        self.wait(0.3)
        self.assertNotIn("t_city", d.all_tags((2, 2)))
        self.assertIn("blocked", form.tag_tree.item("t_city", "text"))
        d.undo()

        # Link icon to tag, on a built-in icon: its palette is copied, the copy's icon gets
        # the tags, and the hexes that already have the icon can be linked to it.
        d.place_icon([(4, 4)], d.palette_icon("p_star"))
        app.stamp_icon = "p_star"
        menu = app.icon_panel.link_menu
        app.icon_panel._fill_menu()
        entries = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)
                   if menu.type(i) != "separator"]
        self.assertEqual(entries[0], "The Icon Stamp's icon (Star)...")
        self.assertIn("Shapes", entries)
        self.assertIn("Places", entries)
        asked = []
        real_show, real_ask = ipd.IconTagsDialog.show, ipd.messagebox.askyesno
        ipd.IconTagsDialog.show = lambda self: ["t_capital"]
        ipd.messagebox.askyesno = lambda t, msg, **kw: asked.append(msg) or True
        try:
            app.link_icon_to_tags("p_star")
            copy = next(p for p in d.icon_palettes if p.name == "Shapes (copy)")
            star = next(i for i in copy.icons if i.name == "Star")
            self.assertEqual(star.carried_tags, ["t_capital"])
            self.assertIn("Also add “capital” to the 1 hex that already have this icon?",
                          asked[0])
            self.assertEqual(d.cells[(4, 4)].icons[0].link, star.id)
            self.assertIn("t_capital", d.all_tags((4, 4)))
            self.assertEqual(app.stamp_icon, star.id, "the Icon Stamp moves to the copy")
            self.assertEqual(app.tool_var.get(), "select", "without picking the Icon Stamp")
            # Again: the copy is reused.
            ipd.IconTagsDialog.show = lambda self: ["t_capital", "t_city"]
            app.link_icon_to_tags("p_star")
            self.assertEqual([p.name for p in d.icon_palettes].count("Shapes (copy)"), 1)
            self.assertEqual(d.palette_icon(star.id).carried_tags, ["t_capital", "t_city"])
        finally:
            ipd.IconTagsDialog.show, ipd.messagebox.askyesno = real_show, real_ask
        self.wait(0.2)
        strip = app.icon_strip
        self.assertIn("tags: capital, city", strip.text_at(strip.index_of(star.id)))

        # The + hexagon's editor has the Tags area too: the new icon carries them.
        def make_it(win):
            win.session._set_tags(["t_town"])
            win.session.name_var.set("Hamlet")
            win.ok_button.invoke()

        def editor():
            for w in self.root.winfo_children():
                if isinstance(w, IconEditor) and w.winfo_ismapped():
                    return w
            return None
        self.answer(editor, make_it)
        strip.plus.command()
        made = d.palette_icon(app.stamp_icon)
        self.assertEqual((made.name, made.carried_tags), ("Hamlet", ["t_town"]))
        app.use_icon_palette("ipal_shapes")
        app.stamp_icon = "p_star"
        app._refresh_icon_marks()

    def test_8_11_tag_brush_strip(self):
        from types import SimpleNamespace as E
        from hexmap.ui.tag_strip import RECENT
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.brush_pins, app.brush_recent = [], []
        app.tool_var.set("tags")
        app._on_tool_change()
        self.pump(5)
        strip = app.tag_strip
        self.assertTrue(strip.winfo_ismapped())
        self.assertFalse(app.strip.winfo_ismapped() or app.icon_strip.winfo_ismapped())
        self.assertEqual(strip.items(), [], "nothing pinned or used yet")

        # A tag picked in the tree shows as the brush tag; brushing makes it recent.
        app.tag_panel.select("t_forest")
        app.tag_panel._on_select()
        self.assertEqual(strip.items(), [("t_forest", "brush")])
        self.click((2, 2))
        self.assertIn("t_forest", d.cells[(2, 2)].tags)
        self.assertEqual(app.brush_recent[0], "t_forest")
        self.assertEqual(app.settings.get("brush_recent")[0], "t_forest")
        self.assertEqual(strip.items(), [("t_forest", "brush")], "shown once")

        # Pins come first, are kept in the settings, and a chip picks the brush tag (the
        # tree's selection follows, and the Tag brush is picked).
        app.pin_brush_tag("t_city")
        app.pin_brush_tag("t_gone")   # a tag this map doesn't have: skipped
        self.assertEqual(app.settings.get("brush_pins"), ["t_city", "t_gone"])
        self.assertEqual(strip.items(), [("t_city", "pinned"), ("t_forest", "brush")])
        app.tool_var.set("select")
        app._on_tool_change()
        x = strip._spans[strip.index_of("t_city")][0] + 4
        strip._motion(E(x=x, y=8))
        self.assertIn("settlement > city", app.status_var.get())
        self.assertIn("pinned", app.status_var.get())
        strip._click(E(x=x, y=8))
        self.assertEqual((app.brush_tag, app.tool_var.get()), ("t_city", "tags"))
        self.assertEqual(app.tag_panel.selected(), "t_city")
        self.assertEqual(strip.items(), [("t_city", "pinned"), ("t_forest", "recent")])
        # Shift+W/A/S/D still walk the tree.
        self.key("S", 0x1)
        self.assertNotEqual(app.brush_tag, "t_city")
        self.assertEqual(strip.items()[1], (app.brush_tag, "brush"))

        # Right-click pins or unpins.
        labels, menus = [], []

        def popup(m, x, y):
            menus.append(m)
            labels.extend(m.entrycget(i, "label") for i in range(m.index("end") + 1)
                          if m.type(i) in ("command", "cascade"))
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = popup
        try:
            strip._context(E(x=strip._spans[0][0] + 4, y=8, x_root=0, y_root=0))
            self.assertEqual(labels, ["Unpin “city”"])
            menus[0].invoke(0)
            self.assertNotIn("t_city", app.brush_pins)
            del labels[:], menus[:]
            # The + hexagon: New tag..., then the tag tree; a tag chosen is pinned.
            strip.plus.command()
            self.assertEqual(labels[0], "New tag...")
            self.assertIn("settlement", labels)
            self.assertIn("dungeon", labels)
            menus[0].invoke(labels.index("dungeon") + 1)   # after the separator
            self.assertIn("t_dungeon", app.brush_pins)
            self.assertEqual(app.brush_tag, "t_dungeon")
        finally:
            tk.Menu.tk_popup = real_popup

        # Only the most recent few show.
        for tid in list(d.tags)[:RECENT + 3]:
            app.note_brush_use(tid)
        self.assertEqual(len([k for _t, k in strip.items() if k == "recent"]), RECENT)
        # A chip is in its tag's look color.
        d.update_tag("t_dungeon", color="#7a4b8c", advanced=True)
        self.wait(0.2)
        c = strip.canvas
        fills = [c.itemcget(i, "fill") for i in c.find_withtag("it0")
                 if c.type(i) == "rectangle"]
        self.assertEqual(fills, ["#7a4b8c"])

        # Annotate shows the same strip in place of its tag menu; its + can't make a tag.
        self.mode(self.ANNOTATE)
        bar = app.annotate_bar
        app.tool_var.set("tags")
        app._on_tool_change()
        self.pump(3)
        self.assertTrue(bar.tag_strip.winfo_ismapped())
        self.assertEqual(bar.tag_strip.items(), strip.items())
        states = []
        tk.Menu.tk_popup = lambda m, x, y: states.append(m.entrycget(0, "state"))
        try:
            bar.tag_strip.plus.command()
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertEqual(states, ["disabled"])
        self.mode(self.PAINT)
        app.tool_var.set("select")
        app._on_tool_change()

    def test_8_12_erase_shows_what_it_erases(self):
        from hexmap.colors import ERASE
        from hexmap.ui.erase_legend import CHIPS, KEYS
        from hexmap.ui.map_view import ALT, MULTI
        from hexmap.ui.theme import FIELD
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.tool_var.set("erase")
        app._on_tool_change()
        self.pump(5)
        legend = app.erase_legend
        self.assertTrue(legend.winfo_ismapped())
        self.assertFalse(app.strip.winfo_ismapped())

        def lit():
            return [name for name in CHIPS if str(legend.chips[name].cget("bg")) != FIELD]

        def name():   # 9.03: the chips say the mode; this is its undo label
            return legend.mode[0]
        self.assertEqual((name(), lit()), ("Erase", ["Paint"]))
        self.assertEqual(str(legend.chips["Paint"].cget("bg")), ERASE)
        self.assertIn(f"{MULTI}+{ALT}: everything", KEYS)
        # It follows the keys as they go down and up, before any click and wherever the
        # pointer is (here, not over a hex).
        app.map_view.set_hover(None)
        alt = 0x8   # Alt's state bit under X11 (Option on macOS, 0x20000 on Windows)
        c = self.canvas
        steps = [("KeyPress-Shift_L", 0, "Erase icons", ["Icons"]),
                 ("KeyPress-Control_L", 0x1, "Erase icons and tags", ["Icons", "Tags"]),
                 ("KeyRelease-Shift_L", 0x5, "Erase tags", ["Tags"]),
                 ("KeyPress-Alt_L", 0x4, "Erase everything", list(CHIPS)),
                 ("KeyPress-Shift_L", 0x4 | alt, "Erase everything", list(CHIPS)),
                 ("KeyRelease-Control_L", 0x5 | alt, "Erase paint, tags and icons",
                  ["Paint", "Icons", "Tags"]),
                 ("KeyRelease-Alt_L", 0x1 | alt, "Erase icons", ["Icons"]),
                 ("KeyRelease-Shift_L", 0x1, "Erase", ["Paint"])]
        for event, state, want_name, want_lit in steps:
            c.focus_force()
            c.event_generate(f"<{event}>", state=state)
            self.pump(2)
            self.assertEqual((name(), lit()), (want_name, want_lit), event)
        # The hover outline still shows the mode in its color (7.09).
        d.set_paint((2, 2), "#e57373")
        x, y = self.xy((2, 2))
        c.event_generate("<Motion>", x=x, y=y, state=0x4)
        self.pump(2)
        self.assertEqual(name(), "Erase tags")
        self.assertEqual(app.renderer.hover_color, str(legend.chips["Tags"].cget("bg")))
        # A stroke keeps the mode it began with.
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=0)
        c.event_generate("<KeyPress-Control_L>", state=0x100)
        self.pump(2)
        self.assertEqual(name(), "Erase")
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=0x104)
        c.event_generate("<KeyRelease-Control_L>", state=0x4)
        self.pump(2)
        self.assertNotIn((2, 2), d.cells)

        # Annotate's toolbar shows the same legend.
        self.mode(self.ANNOTATE)
        bar = app.annotate_bar
        app.tool_var.set("erase")
        app._on_tool_change()
        self.pump(3)
        self.assertTrue(bar.erase_legend.winfo_ismapped())
        c.focus_force()
        c.event_generate("<KeyPress-Shift_L>", state=0)
        self.pump(2)
        self.assertEqual(bar.erase_legend.mode[0], "Erase icons")
        c.event_generate("<KeyRelease-Shift_L>", state=0x1)
        self.mode(self.PAINT)
        app.tool_var.set("select")
        app._on_tool_change()

    def test_8_13_moving_hexes_on_screen(self):
        """8.13 adds moving to the document; the map follows it, and the modes allow it
        as they allow other hex edits (Annotate yes, Showcase no)."""
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        r = app.renderer
        d.set_paint((1, 1), "#e57373")
        d.set_name([(1, 1)], "Camp")
        self.pump(5)
        d.move_hexes([(1, 1)], (2, 1))
        self.wait(0.3)
        self.assertEqual(r.canvas.itemcget(r.cell_items[(3, 2)], "fill"), "#e57373")
        self.assertNotEqual(r.canvas.itemcget(r.cell_items[(1, 1)], "fill"), "#e57373")
        self.key("z", 0x4)
        self.wait(0.3)
        self.assertEqual(d.cells[(1, 1)].name, "Camp")
        self.mode(self.ANNOTATE)
        d.move_hexes([(1, 1)], (1, 0))
        self.assertEqual(d.cells[(2, 1)].name, "Camp")
        self.mode(self.SHOWCASE)
        with self.assertRaises(self.app_module.EditBlocked):
            d.move_hexes([(2, 1)], (1, 0))
        self.mode(self.PAINT)

    def test_8_14_move_tool(self):
        from hexmap.ui.move_tool import IDLE_TEXT, MODES
        from hexmap.model import DUPLICATE, MOVE, SWAP
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        c = self.canvas
        for h, name in (((2, 2), "A"), ((3, 2), "B"), ((2, 3), "C"), ((5, 3), "X")):
            d.set_name([h], name)
        self.press("q")   # Q since 9.02
        self.assertEqual(app.tool_var.get(), "move")
        self.press("1")
        self.press("q")
        self.assertEqual(app.tool_var.get(), "move")
        self.assertEqual(app.tool_buttons["move"].tooltip.current_text(), "Move (Q)")
        bar = app.move_bar
        self.assertTrue(bar.winfo_ismapped())
        self.assertEqual(bar.line, IDLE_TEXT)
        self.assertIn("Move tool: drag a hex", app.help_text())
        self.assertIn("Shift held to swap", app.tool_hint("move"))

        def at(h):
            return self.xy(h)

        def press(h, state=0):
            x, y = at(h)
            c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
            self.pump(2)

        def drag(h, state=0):
            x, y = at(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=state | 0x100)
            self.pump(2)

        def drop(h, state=0):
            x, y = at(h)
            c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state | 0x100)
            self.pump(3)

        def mode_name():
            return str(bar.name.cget("text"))

        # A hex in the selection takes the whole selection along; a ghost follows the
        # pointer, and the row says what the drop will do.
        app.selection.set_many({(2, 2), (3, 2), (2, 3)}, anchor=(2, 2))
        app.selection_changed()
        press((2, 2))
        self.assertEqual(len(c.find_withtag("move_ghost")), 3)
        drag((5, 2))
        self.assertEqual((mode_name(), bar.line),
                         ("Move", "Move 3 hexes: 1 will be overwritten"))
        ghost = c.find_withtag("move_ghost")[0]
        self.assertEqual(c.itemcget(ghost, "outline"), MODES[MOVE][1])
        # Keys change the mode as they go down and up, before the drop.
        c.event_generate("<KeyPress-Shift_L>", state=0x100)
        self.pump(2)
        self.assertEqual(mode_name(), "Swap")
        self.assertEqual(bar.line, "Swap 3 hexes with the 1 hex there")
        self.assertEqual(c.itemcget(ghost, "outline"), MODES[SWAP][1])
        self.assertEqual(str(c.cget("cursor")), MODES[SWAP][2])
        c.event_generate("<KeyRelease-Shift_L>", state=0x101)
        c.event_generate("<KeyPress-Control_L>", state=0x100)
        self.pump(2)
        self.assertEqual(mode_name(), "Duplicate")
        self.assertEqual(c.itemcget(ghost, "outline"), MODES[DUPLICATE][1])
        c.event_generate("<KeyRelease-Control_L>", state=0x104)
        self.pump(2)
        self.assertEqual(mode_name(), "Move")
        # Esc cancels: nothing moves, the selection stays.
        self.key("Escape")
        self.assertFalse(c.find_withtag("move_ghost"))
        self.assertEqual(bar.line, IDLE_TEXT)
        self.assertEqual(d.cells[(2, 2)].name, "A")
        self.assertEqual(app.selection.hexes, {(2, 2), (3, 2), (2, 3)})
        drop((5, 2))
        self.assertEqual(d.cells[(2, 2)].name, "A", "the cancelled drag drops nothing")

        # The keys held when you let go seal it: Ctrl duplicates.
        steps = len(d.history.undo_stack)
        press((2, 2))
        drag((5, 2))
        drop((5, 2), 0x4)
        self.assertEqual(d.next_undo().label, "Duplicate hexes")
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        self.assertEqual([d.cells[h].name for h in ((2, 2), (5, 2), (6, 2), (5, 3))],
                         ["A", "A", "B", "C"])
        self.assertEqual(app.selection.hexes, {(5, 2), (6, 2), (5, 3)}, "the copies")
        self.assertEqual(app.status_var.get(), "Duplicated 3 hexes (1 overwritten).")
        app.undo()
        self.assertEqual(d.cells[(5, 3)].name, "X")
        # A hex outside the selection moves on its own; plain drop moves it.
        app.selection.set_many({(3, 2)}, anchor=(3, 2))
        app.selection_changed()
        press((2, 3))
        drag((4, 4))
        drop((4, 4))
        self.assertNotIn((2, 3), d.cells)
        self.assertEqual(d.cells[(4, 4)].name, "C")
        self.assertEqual(app.selection.hexes, {(3, 2)}, "not part of it, so it stays")
        # Shift swaps.
        press((4, 4))
        drag((5, 3))
        drop((5, 3), 0x1)
        self.assertEqual((d.cells[(5, 3)].name, d.cells[(4, 4)].name), ("C", "X"))
        # Over its own place, nothing happens; off the map, nothing moves.
        steps = len(d.history.undo_stack)
        press((5, 3))
        drop((5, 3))
        self.assertEqual(len(d.history.undo_stack), steps)
        press((2, 2))
        x, y = at((2, 2))
        c.event_generate("<B1-Motion>", x=x - 400, y=y, state=0x100)
        self.pump(2)
        self.assertEqual(mode_name(), "Can't drop here")
        c.event_generate("<ButtonRelease-1>", x=x - 400, y=y, state=0x100)
        self.pump(2)
        self.assertEqual(d.cells[(2, 2)].name, "A")
        self.assertIn("Can't drop here", app.status_var.get())

        # Annotate has the tool too, with the same row.
        self.mode(self.ANNOTATE)
        app.tool_var.set("move")
        app._on_tool_change()
        self.pump(3)
        self.assertTrue(app.annotate_bar.move_bar.winfo_ismapped())
        press((2, 2))
        drag((2, 4))
        self.assertEqual(app.annotate_bar.move_bar.line, "Move 1 hex")
        drop((2, 4))
        self.assertEqual(d.cells[(2, 4)].name, "A")
        self.mode(self.PAINT)
        app.tool_var.set("select")
        app._on_tool_change()

    # ------------------------------------------------------------ 8.15
    def test_8_15_image_layers(self):
        from tkinter import filedialog
        from hexmap import deps
        from hexmap.sheets import SURFACE
        from hexmap.ui import layers_panel as lp_module
        from helpers import tiny_png
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 7))
        panel, tree, c = app.layers_panel, app.layers_panel.tree, self.canvas
        pillow = deps.pillow_available()
        menu = app.file_menu
        labels = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)
                  if menu.type(i) == "command"]
        self.assertIn("Import Image...", labels)
        self.assertIn("Add image...", [b.cget("text") for b in panel.buttons])
        path = os.path.join(TMP, "Old map.png")
        with open(path, "wb") as f:
            f.write(tiny_png(40, 20))
        if pillow:
            ask = filedialog.askopenfilename
            filedialog.askopenfilename = lambda **kw: path
            try:
                [b for b in panel.buttons if b.cget("text") == "Add image..."][0].invoke()
            finally:
                filedialog.askopenfilename = ask
        else:   # the import needs Pillow (the app offers to install it)
            app.add_image_layer("Old map", "0123456789abcdef.png", tiny_png(40, 20), (40, 20))
        self.pump(5)
        self.assertEqual(len(d.images), 1)
        iid = d.images[0].id
        im = d.image_layer(iid)
        self.assertEqual(im.name, "Old map")
        # A row of its own under the Level on screen, picked; never the working Level.
        self.assertEqual(list(tree.get_children()), [SURFACE, iid])
        self.assertEqual(tree.selection(), (iid,))
        self.assertEqual(d.sheet.level, SURFACE)
        self.assertIn("Old map    image", tree.item(iid, "text"))
        self.assertEqual(tree.item(iid, "values")[0], "100%")
        # Fitted over the map on screen, keeping its proportions.
        x0, y0, x1, y1 = app.visible_map_box()
        self.assertAlmostEqual(im.width / im.height, 2.0)
        self.assertTrue(abs(im.width - (x1 - x0)) < 1e-6 or abs(im.height - (y1 - y0)) < 1e-6)
        self.assertAlmostEqual(im.x, (x0 + x1) / 2)
        # Drawn over the hexes: tiles with Pillow, an outline and a note without.
        if pillow:
            self.assertTrue(c.find_withtag("images"))
            self.assertIn("never the Level you work on", panel.image_note.more)   # 9.07
        else:
            self.assertEqual(len(c.find_withtag("images")), 2)   # outline and its name
            self.assertIn("Install Pillow", panel.image_note.cget("text"))
        r = app.renderer
        # Under the Surface, a painted hex hides it and an empty one shows it.
        d.set_paint((3, 3), "#2e7d32")
        self.pump(3)
        below = d.image_stack()[0][2]
        self.assertEqual((r.image_cover((3, 3), below), r.image_cover((4, 3), below)), (0.0, 1.0))
        # Its eye and % work like a Level's; they aren't undo steps.
        steps = len(d.history.undo_stack)
        panel.toggle_eye(iid)
        self.pump(3)
        self.assertFalse(c.find_withtag("images"))
        self.assertIn("hidden", app.status_var.get())
        panel.toggle_eye(iid)
        panel.set_opacity(iid, 45)
        self.pump(3)
        self.assertEqual(tree.item(iid, "values")[0], "45%")
        self.assertTrue(c.find_withtag("images"))
        self.assertEqual(len(d.history.undo_stack), steps)
        # Move up acts on the picked image: over the Surface, its paint no longer hides it.
        panel.move(-1)
        self.pump(3)
        self.assertEqual(list(tree.get_children()), [iid, SURFACE])
        self.assertEqual(d.next_undo().label, "Move image")
        self.assertEqual(r.image_cover((3, 3), d.image_stack()[0][2]), 1.0)
        # Dragging the Surface's row back over it (7.12's drag, one undo step).
        panel._dropped(SURFACE, 0)
        self.pump(3)
        self.assertEqual(list(tree.get_children()), [SURFACE, iid])
        app.undo()
        self.pump(3)
        self.assertEqual(list(tree.get_children()), [iid, SURFACE])
        # Delete asks first; undo brings it back.
        ask = lp_module.messagebox.askyesno
        lp_module.messagebox.askyesno = lambda *a, **k: True
        try:
            panel.delete()
        finally:
            lp_module.messagebox.askyesno = ask
        self.pump(3)
        self.assertEqual(list(tree.get_children()), [SURFACE])
        self.assertFalse(c.find_withtag("images"))
        app.undo()
        self.pump(3)
        self.assertEqual(list(tree.get_children()), [iid, SURFACE])
        # Picking the Surface's row goes back to the working Level.
        tree.selection_set(SURFACE)
        self.pump(3)
        self.assertIsNone(panel.image)
        # Paint only, like Levels (S6-4).
        self.mode(self.ANNOTATE)
        self.assertEqual(menu.entrycget("Import Image...", "state"), "disabled")
        app.import_image()
        self.assertIn("only available in Paint", app.status_var.get())
        self.mode(self.PAINT)
        self.assertEqual(menu.entrycget("Import Image...", "state"), "normal")

    # ------------------------------------------------------------ 8.16
    def test_8_16_placing_images(self):
        from hexmap import deps
        from hexmap.images import UNIT
        from helpers import tiny_png
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 7))
        c, panel, handles = self.canvas, app.layers_panel, app.map_view.handles
        pillow = deps.pillow_available()
        self.press("1")   # Select
        iid = app.add_image_layer("Ref", "0123456789abcdef.png", tiny_png(40, 20), (40, 20))
        self.pump(5)

        def im():
            return d.image_layer(iid)

        def near(a, b, tol=1.5):
            self.assertLess(abs(a[0] - b[0]), tol, (a, b))
            self.assertLess(abs(a[1] - b[1]), tol, (a, b))

        def drag(x0, y0, x1, y1, state=0, end=True):
            c.event_generate("<ButtonPress-1>", x=int(x0), y=int(y0), state=state)
            self.pump(1)
            for t in (0.5, 1.0):
                c.event_generate("<B1-Motion>", x=int(x0 + (x1 - x0) * t),
                                 y=int(y0 + (y1 - y0) * t), state=state | 0x100)
                self.pump(1)
            if end:
                c.event_generate("<ButtonRelease-1>", x=int(x1), y=int(y1),
                                 state=state | 0x100)
                self.pump(3)

        # Picked: its frame, four corners, the knob and its line on the map; the boxes.
        self.assertEqual(panel.image, iid)
        self.assertEqual(len(c.find_withtag("imghandle")), 7)
        self.assertTrue(panel.place_box.winfo_ismapped())
        self.assertEqual(panel.place_vars["rotation"].get(), "0")
        self.assertIn("drag it on the map", app.status_var.get())
        self.assertIn("An image picked in Layers: drag it", app.help_text())
        # Tied to the land: centred on hex (4, 3), it is drawn there.
        x, y = d.hex_point(0, (4, 3))
        d.set_image_place(iid, (x / UNIT, y / UNIT, 4, 2, 0))
        self.pump(3)
        near(handles.to_canvas(im().x, im().y), self.xy((4, 3)))
        self.assertEqual(panel.place_vars["width"].get(), "4")
        f = app.image_tiles.px_per_hex()
        # Drag inside to move: one undo step.
        cx, cy = handles.to_canvas(im().x, im().y)
        drag(cx, cy, cx + f, cy)
        self.assertEqual(d.next_undo().label, "Move image")
        self.assertAlmostEqual(im().x, x / UNIT + 1, delta=0.05)
        # A corner with Shift keeps its proportions; the opposite corner stays put.
        top_left = im().corners()[0]
        bx, by = handles.to_canvas(*im().corners()[2])
        drag(bx, by, bx + 2 * f, by + 0.2 * f, state=0x1)
        self.assertEqual(d.next_undo().label, "Resize image")
        self.assertAlmostEqual(im().width / im().height, 2.0, places=3)
        self.assertAlmostEqual(im().width, 6.0, delta=0.1)
        near(im().corners()[0], top_left, 0.01)
        # The knob with Shift turns in 15 degree steps.
        pts = [handles.to_canvas(*p) for p in im().corners()]
        _top, (kx, ky) = handles._knob(pts)
        cx, cy = handles.to_canvas(im().x, im().y)
        drag(kx, ky, cx + 3 * f, cy - 0.9 * f, state=0x1)   # about 73 degrees
        self.assertEqual(d.next_undo().label, "Rotate image")
        self.assertEqual(im().rotation, 75.0)
        self.assertEqual(panel.place_vars["rotation"].get(), "75")
        # Esc while dragging leaves it where it was.
        before = im().place
        steps = len(d.history.undo_stack)
        cx, cy = handles.to_canvas(im().x, im().y)
        drag(cx, cy, cx + 2 * f, cy + f, end=False)
        app.escape()
        c.event_generate("<ButtonRelease-1>", x=int(cx), y=int(cy), state=0x100)
        self.pump(3)
        self.assertEqual((im().place, len(d.history.undo_stack)), (before, steps))
        self.assertEqual(panel.image, iid, "Esc while dragging keeps it picked")
        # A number box: typed, one undo step.
        panel.place_vars["width"].set("5")
        panel._place_typed("width")
        self.assertEqual((im().width, d.next_undo().label), (5.0, "Place image"))
        # Locked: the frame without handles; a press inside goes to the tool.
        panel.lock_var.set(True)
        panel._lock_changed()
        self.pump(2)
        self.assertTrue(im().locked)
        self.assertEqual(len(c.find_withtag("imghandle")), 2)   # the frame and "Locked"
        self.assertTrue(panel.place_spins["x"].instate(["disabled"]))
        app.clear_selection()
        self.click((4, 3))
        self.assertEqual(set(app.selection.hexes), {(4, 3)})
        app.undo()
        self.pump(2)
        self.assertFalse(im().locked)
        # Esc goes back to the Level: no handles, no boxes.
        app.escape()
        self.pump(2)
        self.assertIsNone(panel.image)
        self.assertFalse(c.find_withtag("imghandle"))
        self.assertFalse(panel.place_box.winfo_ismapped())
        # Every Scale: dived into hex (4, 3), it is drawn over the same land.
        d.set_image_place(iid, (x / UNIT, y / UNIT, 1, 0.5, 0))
        d.add_scale("Region")
        self.pump(3)
        app.dive_at((4, 3))
        self.pump(5)
        self.assertEqual(d.sheet.scale, 1)
        drawn = c.find_withtag(f"img:{iid}") if pillow else c.find_withtag("images")
        self.assertTrue(drawn)
        bx, by = d.hex_point(0, (4, 3))
        centre = min(d.view_set, key=lambda h: (d.hex_point(1, h)[0] - bx) ** 2
                     + (d.hex_point(1, h)[1] - by) ** 2)
        near(handles.to_canvas(im().x, im().y), self.xy(centre))
        # "Show images on other Scales": View section and View menu, one setting.
        vm = app.view_menu
        self.assertEqual(str(vm.entrycget("Show Images on Other Scales", "variable")),
                         str(app.images_other_var))
        app.images_other_var.set(False)
        app._on_images_other_scales()
        self.pump(3)
        self.assertFalse(c.find_withtag("images"))
        self.assertFalse(app.settings.get("images_other_scales"))
        app.scale_up()
        self.pump(5)
        self.assertTrue(c.find_withtag("images"), "on its own Scale")
        app.images_other_var.set(True)
        app._on_images_other_scales()
        # Showcase shows it as set, without handles.
        panel.pick_image(iid)
        self.mode(self.SHOWCASE)
        self.assertTrue(c.find_withtag("images"))
        self.assertFalse(c.find_withtag("imghandle"))
        self.mode(self.PAINT)
        self.assertTrue(c.find_withtag("imghandle"))
        if pillow:   # export: "As shown" has it, "This Level only" doesn't
            from PIL import Image
            from hexmap.ui import app as app_module
            from hexmap.ui.export_dialog import export_choices
            d.set_image_place(iid, (x / UNIT, y / UNIT, 20, 10, 0))
            d.set_paint((4, 3), "#000000")
            info = app_module.messagebox.showinfo
            app_module.messagebox.showinfo = lambda *a, **k: None
            try:
                for levels in ("shown", "level"):
                    app._export_png(os.path.join(TMP, f"{levels}.png"),
                                    dict(export_choices({}), levels=levels, shading=False))
            finally:
                app_module.messagebox.showinfo = info
            def picture_pixels(name):   # the picture's color, its gaps and hex aside
                im = Image.open(os.path.join(TMP, name)).convert("RGB")
                return dict((rgb, n) for n, rgb in im.getcolors(1 << 20)).get((200, 120, 40), 0)
            shown, level = picture_pixels("shown.png"), picture_pixels("level.png")
            self.assertGreater(shown, 1000)
            self.assertEqual(level, 0)

    # ------------------------------------------------------------ 8.17
    def test_8_17_a_map_given_at_start_opens(self):
        """The launcher passes along what it is given, so a .hexmap dropped on it reaches
        main.py, which opens it (`py main.py mymap.hexmap`)."""
        import subprocess
        import textwrap
        from hexmap import storage
        d = self.fresh_map(self.GridSpec("Rectangle", True, 6, 5))
        d.set_name([(1, 1)], "Dropped here")
        path = os.path.join(TMP, "Dropped map.hexmap")
        storage.write_map(path, d)
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # main.py as the launcher starts it, with Tk's main loop stopped after a moment
        # so the window's title can be read.
        script = textwrap.dedent(f"""
            import sys, time, tkinter
            sys.path.insert(0, {app_dir!r})
            sys.argv = ["main.py", {path!r}]
            def mainloop(self, n=0):
                end = time.time() + 3
                while time.time() < end:
                    self.update()
                    time.sleep(0.01)
                print(self.title())
                self.destroy()
            tkinter.Tk.mainloop = mainloop
            import main
            main.main()
        """)
        env = dict(os.environ, HEXMAP_USER_DATA=os.path.join(TMP, "user_data_817"))
        out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                             timeout=120, env=env, cwd=app_dir)
        self.assertIn("Dropped map.hexmap", out.stdout, out.stderr)
        # The launcher's source is part of the app.
        for name in ("launcher.c", "launcher.rc", "launcher.manifest", "hexmap.ico",
                     "build.md"):
            self.assertTrue(os.path.isfile(os.path.join(app_dir, "launcher", name)), name)

    # ------------------------------------------------------------ restart (last)
    def test_8_99_settings_survive_a_restart(self):
        """Quit and start again: what Stage 8 remembers comes back."""
        app = self.app
        self.mode(self.PAINT)
        app.left.set_width(app.px(280))
        app._divider_drop(app.left)
        self.assertTrue(app.hover_docked)
        app.images_other_var.set(False)   # images only on their own Scale (8.16)
        app._on_images_other_scales()
        app.quit()
        root = tk.Tk()
        root.geometry("1280x800+0+0")
        try:
            app2 = self.app_module.HexMapApp(root)
            for _ in range(40):
                root.update()
                time.sleep(0.005)
            self.assertEqual(app2.left.width(), app2.px(280))
            self.assertTrue(app2.hover_docked)
            self.assertEqual(app2.docked_sections()[0], "Hover")
            self.assertFalse(app2.map_view.hover_card.visible)
            self.assertEqual(app2.settings.get("layout_updates"), ["stage8-left-panel"])
            # The Paintbrush starts on the default palette's first swatch (8.08).
            terrain = app2.doc.palette("pal_terrain")
            self.assertEqual(app2.current_link, ("pal_terrain", terrain.swatches[0].id))
            # The Tag brush's pins (8.11).
            self.assertIn("t_dungeon", app2.brush_pins)
            # Your icon palettes are kept in user_data (8.09).
            self.assertIn("Arrows (copy)", [p.name for p in app2.doc.icon_palettes])
            # "Show images on other Scales" (8.16).
            self.assertFalse(app2.images_other_var.get())
            self.assertFalse(app2.doc.images_other_scales)
            app2.quit()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


if __name__ == "__main__":
    unittest.main()
