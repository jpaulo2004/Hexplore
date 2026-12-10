"""GUI test for Stage 6: Levels and Scales.

The Layers section (adding, renaming, moving and deleting Levels, clicking one to
show it), Z / X and Page Down / Page Up in every mode, the title and status bar
naming the Level, and undo bringing back the Level a step was made on.

Runs under Xvfb on Linux; skipped without a display. The tests run in order on one
window, like a person using the app.
"""

import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui6-")
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage6GuiTest(unittest.TestCase):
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

    def drag(self, hexes, state=0):
        c = self.canvas
        x, y = self.xy(hexes[0])
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        for h in hexes[1:]:
            x, y = self.xy(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=state | 0x100)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(3)
        time.sleep(0.3)
        self.pump(3)

    def mode(self, mode):
        self.app.set_mode(mode)
        self.wait(SETTLE if self.SHOWCASE in (mode, self.app._showcase_from) else 0.2)

    def fresh_map(self, spec=None):
        """A new map with Stage 6's three Scales (new maps have one since 7.20), and
        Stage 6's dive that shows the big hexes around (an advanced option since 7.22)."""
        from helpers import three_scales
        app = self.app
        app.set_show_around(True)
        self.mode(self.PAINT)
        app.new_map()
        d = app.doc
        if spec is not None:
            d.new_map(spec)
            app._sync_grid_controls()
        three_scales(d)
        d.seal_history()
        app.selection.clear()
        app.selection_changed()
        app.tool_var.set("select")
        app._on_tool_change()
        app.fit_view()
        self.pump(10)
        return d

    def shown_fill(self, h):
        item = self.app.renderer.cell_items[h]
        return self.canvas.itemcget(item, "fill")

    def press(self, panel, text):
        button = next(b for b in panel.buttons if b.cget("text") == text)
        button.invoke()
        self.pump(5)

    # ------------------------------------------------------------ 1. levels
    def test_1_layers_panel_and_keys(self):
        from hexmap.colors import CELL
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import layers_panel
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        panel = app.layers_panel
        self.assertEqual(panel.tree.get_children(), (SURFACE,))
        names = iter(["Caves", "Sky islands", "Deep caves"])

        class FakeDialog:
            def __init__(self, *a):
                pass

            def show(self):
                return next(names)
        real_dialog, real_ask = layers_panel.StringDialog, layers_panel.messagebox.askyesno
        layers_panel.StringDialog = FakeDialog
        layers_panel.messagebox.askyesno = lambda *a, **k: True
        try:
            self.press(panel, "Add below")
            cave = d.sheet.level
            self.assertEqual([lv.name for lv in d.levels], ["Surface", "Caves"])
            self.assertIn("(Caves)", self.root.title())
            self.assertEqual(panel.tree.selection(), (cave,))
            self.assertIn("shown", panel.tree.item(cave, "tags"))

            # Paint on the Caves: the Surface stays as it was.
            app.tool_var.set("paint")
            app.set_fill("#ff0000")
            self.drag([(2, 2), (3, 2)])
            self.assertEqual(self.shown_fill((2, 2)), "#ff0000")
            self.key("x")
            self.assertEqual(d.sheet.level, SURFACE)
            self.assertEqual(self.shown_fill((2, 2)), CELL)
            self.assertIn("Level: Surface", app.status_var.get())
            self.key("x")   # the top already
            self.assertIn("top Level", app.status_var.get())
            self.key("z")   # Level down (Page Down went in 9.02)
            self.assertEqual(d.sheet.level, cave)
            self.assertEqual(self.shown_fill((2, 2)), "#ff0000")
            self.assertIn("Level: Caves", app.status_right_var.get())

            # Clicking a row shows that Level; Add above puts one above it.
            panel.tree.selection_set(SURFACE)
            self.pump(5)
            self.assertEqual(d.sheet.level, SURFACE)
            self.press(panel, "Add above")
            sky = d.sheet.level
            self.assertEqual([lv.name for lv in d.levels], ["Sky islands", "Surface", "Caves"])
            self.assertEqual(panel.tree.get_children(), (sky, SURFACE, cave))

            # Undo from another Level brings the painted Level back on screen.
            self.key("z")
            self.assertEqual(d.sheet.level, SURFACE)
            app.undo()   # the Sky islands
            app.undo()   # the paint, made on the Caves
            self.pump(5)
            self.assertEqual(d.sheet.level, cave)
            self.assertEqual(self.shown_fill((2, 2)), CELL)
            app.redo()
            self.pump(5)
            self.assertEqual(self.shown_fill((2, 2)), "#ff0000")

            # Rename, move and delete (with undo); the Surface can't be deleted.
            self.press(panel, "Rename...")
            self.assertEqual(d.level(cave).name, "Deep caves")
            self.press(panel, "Move up")
            self.assertEqual(panel.tree.get_children(), (cave, SURFACE))
            self.press(panel, "Delete")
            self.assertIsNone(d.level(cave))
            self.assertEqual(d.sheet.level, SURFACE)
            # 8.15 adds "Add image..." after Delete.
            delete = next(b for b in panel.buttons if b.cget("text") == "Delete")
            self.assertTrue(delete.instate(["disabled"]))
            app.undo()
            self.pump(5)
            self.assertEqual(panel.tree.get_children(), (cave, SURFACE))
        finally:
            layers_panel.StringDialog = real_dialog
            layers_panel.messagebox.askyesno = real_ask

        # Annotate and Showcase switch Levels too (it changes the view, not the map),
        # but don't add them.
        self.mode(self.ANNOTATE)
        self.key("z")
        self.assertEqual(d.sheet.level, SURFACE)
        self.key("x")
        self.assertEqual(d.sheet.level, cave)
        n = len(d.levels)
        panel.add(1)
        self.assertEqual(len(d.levels), n)
        self.assertIn("Paint mode", app.status_var.get())
        self.mode(self.SHOWCASE)
        self.key("z")
        self.assertEqual(d.sheet.level, SURFACE)
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 2. other Levels
    # Stage 6's ghost became "Show other Levels" in 7.16 (G shows the Level below the
    # working one, at its opacity, when none is shown).
    def test_2_ghost(self):
        from hexmap.colors import CELL, blend
        from hexmap.sheets import SURFACE
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        d.set_paint((1, 1), "#ff0000")
        d.set_paint((2, 2), "#00ff00")
        d.add_level("Caves", 1)
        d.set_paint((2, 2), "#0000ff")
        self.pump(5)
        self.assertEqual(self.shown_fill((1, 1)), CELL)
        # On the Caves (the bottom), G shows the Surface above, at 50%: over the Caves'
        # paint too, as a Level above does.
        self.key("g")
        self.assertTrue(app.others_var.get())
        self.assertIn("Surface", app.status_var.get())
        self.assertEqual(self.shown_fill((1, 1)), blend("#ff0000", CELL, 0.5))
        self.assertEqual(self.shown_fill((2, 2)), blend("#00ff00", "#0000ff", 0.5))
        self.assertEqual(self.shown_fill((3, 3)), CELL)
        self.key("g")
        self.assertFalse(app.others_var.get())
        self.assertEqual(self.shown_fill((1, 1)), CELL)
        self.key("x")
        self.assertEqual(d.sheet.level, SURFACE)
        self.assertEqual(self.shown_fill((1, 1)), "#ff0000")
        self.assertEqual(self.shown_fill((3, 3)), CELL)
        self.assertEqual(d.sheet.level, SURFACE)

    # ------------------------------------------------------------ 3. links
    def test_3_links(self):
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import details
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        cave = d.add_level("Caves", 1)
        d.set_name([(5, 5)], "Flooded cistern")
        d.show_level(SURFACE)
        app.go_to_hex((4, 3))
        self.pump(5)
        form = app.details

        class FakeLink:
            def __init__(self, *a):
                pass

            def show(self):   # 7.19: the far end and which way the link goes
                return ((cave, 0), (5, 5)), "both"
        real = details.LinkDialog
        details.LinkDialog = FakeLink
        try:
            form.link_buttons[0].invoke()   # Link...
        finally:
            details.LinkDialog = real
        self.pump(5)
        # 7.18: lines say "Link:" ("Portal:" since 10.02), and the links are Link values
        # with a marker.
        self.assertEqual(form.link_list.get(0, "end"), ("Portal: Caves (5, 5): Flooded cistern",))
        self.assertEqual([link.end for link in d.layers[(cave, 0)][(5, 5)].links],
                         [((SURFACE, 0), (4, 3))])
        self.assertIn((4, 3), app.renderer.icon_items)   # the link mark

        # The hover window lists the link; moving onto it keeps it, and a click follows it.
        c = self.canvas
        x, y = self.xy((4, 3))
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        card = app.map_view.hover_card
        self.assertTrue(card.has_links())
        item, end = card._links[0]
        x0, y0, x1, y1 = c.bbox(item)
        lx, ly = (x0 + x1) // 2, (y0 + y1) // 2
        c.event_generate("<Motion>", x=lx, y=ly)
        self.pump(3)
        self.assertEqual(app.map_view.hovered, (4, 3))
        c.event_generate("<ButtonPress-1>", x=lx, y=ly)
        c.event_generate("<ButtonRelease-1>", x=lx, y=ly)
        self.pump(5)
        self.assertEqual(d.sheet.level, cave)
        self.assertEqual(app.selection.hexes, {(5, 5)})
        self.assertIn("Went through the portal", app.status_var.get())
        # Go in the details panel jumps back; Remove takes the link off both hexes.
        self.assertEqual(form.link_list.get(0, "end"), ("Portal: Surface (4, 3)",))
        form.link_buttons[1].invoke()
        self.pump(5)
        self.assertEqual(d.sheet.level, SURFACE)
        self.assertEqual(app.selection.hexes, {(4, 3)})
        form.link_buttons[3].invoke()   # Remove (7.18 put Marker... before it)
        self.pump(5)
        self.assertEqual(d.links((4, 3)), [])
        self.assertNotIn((5, 5), [h for h, c in d.layers[(cave, 0)].items() if c.links])
        app.undo()
        self.pump(5)
        self.assertEqual([link.end for link in d.links((4, 3))], [((cave, 0), (5, 5))])
        # Links work in Annotate too (they are hex details).
        self.mode(self.ANNOTATE)
        d.remove_link(((SURFACE, 0), (4, 3)), ((cave, 0), (5, 5)))
        self.assertEqual(d.links((4, 3)), [])
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 4. Showcase control
    def test_4_level_control(self):
        from hexmap.sheets import SURFACE
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        bar = app.level_control
        self.mode(self.SHOWCASE)
        self.assertTrue(bar.visible)                # the Scales part
        self.assertFalse(bar.levels.winfo_ismapped())   # one Level: nothing to switch
        self.mode(self.PAINT)
        sky = d.add_level("Sky islands", 0)
        self.assertFalse(bar.visible)               # Paint has the Layers section
        self.mode(self.SHOWCASE)
        self.assertTrue(bar.frame.winfo_ismapped())
        self.assertEqual(bar.name.cget("text"), "Sky islands")
        self.assertTrue(bar.up.instate(["disabled"]))
        bar.down.invoke()
        self.pump(5)
        self.assertEqual(d.sheet.level, SURFACE)
        self.assertEqual(bar.name.cget("text"), "Surface")
        self.assertIn("2 of 2", bar.where.cget("text"))
        self.key("x")
        self.assertEqual(d.sheet.level, sky)
        bar.others.invoke()
        self.pump(3)
        self.assertTrue(app.others_var.get())
        bar.others.invoke()
        self.pump(3)
        self.assertFalse(app.others_var.get())
        self.mode(self.ANNOTATE)
        self.assertTrue(bar.visible)
        self.mode(self.PAINT)
        self.assertFalse(bar.frame.winfo_ismapped())

    # ------------------------------------------------------------ 5. scales
    def alt_click(self, h):
        x, y = self.xy(h)
        alt = 0x20000 if self.app.platform == "win" else (0x10 if self.app.platform == "mac"
                                                          else 0x8)
        self.canvas.event_generate("<ButtonPress-1>", x=x, y=y, state=alt)
        self.canvas.event_generate("<ButtonRelease-1>", x=x, y=y, state=alt)
        self.pump(8)

    def test_5_scales(self):
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import scales_panel   # its own section since 10.11
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.set_paint((3, 3), "#ff0000")
        self.pump(3)
        self.assertFalse(app.crumbs.shown)
        self.alt_click((3, 3))
        self.assertEqual(d.sheet.key, (SURFACE, 1, (3, 3)))
        self.assertTrue(app.crumbs.shown)
        self.assertIn("Region", self.root.title())
        self.assertIn("Scale: Region", app.status_right_var.get())
        small = d.focus_hexes()[0]
        self.assertEqual(self.shown_fill(small), "#ff0000")      # from its World hex
        self.assertTrue(app.renderer.around)
        around = next(iter(app.renderer.around))
        self.assertNotEqual(self.shown_fill(around), "#262b35")  # dimmed, not plain
        # Paint a small hex: only it changes, and the World hex stays red.
        app.tool_var.set("paint")
        app.set_fill("#0000ff")
        self.drag([small])
        self.assertEqual(self.shown_fill(small), "#0000ff")
        real_redraw, calls = app.renderer.redraw, []
        app.renderer.redraw = lambda *a, **k: (calls.append(1), real_redraw(*a, **k))
        try:
            self.key("b")
        finally:
            del app.renderer.redraw
        self.assertEqual(len(calls), 1)               # the map is drawn once, already there
        self.assertEqual(d.sheet.key, (SURFACE, 0))
        self.assertEqual(app.selection.hexes, {(3, 3)})
        self.assertEqual(self.shown_fill((3, 3)), "#ff0000")
        self.assertFalse(app.crumbs.shown)
        # Two Scales down, then the breadcrumb's first entry goes back to the top.
        self.alt_click((3, 3))
        self.alt_click(small)
        self.assertEqual(d.sheet.scale, 2)
        self.assertEqual(self.shown_fill(d.focus_hexes()[0]), "#0000ff")
        labels = [w for w in app.crumbs.trail.winfo_children()
                  if w.cget("text") not in (">",)]
        self.assertEqual([w.cget("text").split(" (")[0] for w in labels],
                         ["World", "Region", "Local"])
        self.alt_click(d.focus_hexes()[0])            # Local is the smallest
        self.assertEqual(d.sheet.scale, 2)
        self.assertIn("smallest", app.status_var.get())
        labels[0].event_generate("<Button-1>")
        self.pump(5)
        self.assertEqual(d.sheet.scale, 0)
        # Undo from the top goes back down to the paint.
        app.undo()
        self.pump(5)
        self.assertEqual(d.sheet.key, (SURFACE, 1, (3, 3)))
        app.redo()
        self.key("b")
        # The Scales list: add a smaller one, remove it.
        panel = app.scales_panel
        self.assertEqual(len(panel.scale_tree.get_children()), 3)

        class FakeDialog:
            def __init__(self, *a):
                pass

            def show(self):   # 7.20: the name and the size; 7.21: the fit
                return "Site", 5, "one"
        real = scales_panel.ScaleDialog
        scales_panel.ScaleDialog = FakeDialog
        try:
            next(b for b in panel.scale_buttons if b.cget("text") == "Add smaller").invoke()
        finally:
            scales_panel.ScaleDialog = real
        self.pump(3)
        self.assertEqual([s.name for s in d.scales], ["World", "Region", "Local", "Site"])
        self.assertEqual(len(panel.scale_tree.get_children()), 4)
        next(b for b in panel.scale_buttons if b.cget("text") == "Remove smallest").invoke()
        self.pump(3)
        self.assertEqual(len(d.scales), 3)
        # Showcase: Alt+click and Back up work there too.
        self.mode(self.SHOWCASE)
        bar = app.level_control
        self.assertTrue(bar.back.instate(["disabled"]))
        self.alt_click((3, 3))
        self.assertEqual(d.sheet.scale, 1)
        self.assertEqual(bar.scale_name.cget("text"), "Region")
        self.assertIn("In World hex (3, 3)", bar.scale_hint.cget("text"))
        self.assertFalse(app.crumbs.shown)            # the bar names the big hex instead
        bar.back.invoke()
        self.pump(5)
        self.assertEqual(d.sheet.scale, 0)
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 6. inheritance shown
    def test_6_inheritance_shown(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.set_paint((3, 3), "#9cc35b")
        d.assign_tag([(3, 3)], "t_village")
        self.alt_click((3, 3))
        small = d.focus_hexes()[5]
        app.go_to_hex(small)
        self.pump(5)
        form = app.details
        tree = form.tag_tree
        self.assertIn("from World", tree.item("t_village", "text"))
        self.assertIn("from the big hex", form.rule_note.cget("text"))
        self.assertIn("World hex", form._rule_rows["t_village"])
        self.assertIn("from its World hex", form.summary.cget("text"))
        self.assertFalse(form.inherit_btn.winfo_ismapped())
        # The hover window marks it too.
        x, y = self.xy(small)
        self.canvas.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        title, named, lines, coords = app.describe_hex(small)
        self.assertIn("settlement > village  [from World]", lines)
        # Ticking forest gives the hex its own tags: village (copied) and forest.
        form._toggle_tag("t_forest")
        self.wait(0.2)
        self.assertEqual(d.cells[small].tags, ["t_village", "t_forest"])
        self.assertNotIn("from World", tree.item("t_village", "text"))
        self.assertTrue(form.inherit_btn.winfo_ismapped())
        # Unticking an inherited tag on another hex leaves it with no tags.
        other = d.focus_hexes()[6]
        app.go_to_hex(other)
        self.pump(5)
        form._toggle_tag("t_village")
        self.wait(0.2)
        self.assertEqual(list(d.all_tags(other)), [])
        # "Use the big hex's paint and tags" brings the inherited ones back.
        form.inherit_btn.invoke()
        self.wait(0.2)
        self.assertEqual(list(d.all_tags(other)), ["t_village"])
        self.assertFalse(form.inherit_btn.winfo_ismapped())
        # Erase on a hex showing its big hex's paint makes it blank.
        app.tool_var.set("erase")
        app._on_tool_change()
        self.drag([other])
        self.assertEqual(self.shown_fill(other), "#262b35")
        # The Showcase card badges the inherited tag.
        app.go_to_hex(d.focus_hexes()[7])
        self.mode(self.SHOWCASE)
        card = app.column.card
        self.assertIn("from World", card.tag_text())
        self.mode(self.PAINT)
        self.key("b")

    # ------------------------------------------------------------ 7. smaller Scales
    def test_7_links_ghost_export_below_the_top(self):
        from hexmap import deps
        from hexmap.colors import CELL, blend
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import details
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.set_paint((3, 3), "#ff0000")
        cave = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        self.pump(3)
        self.alt_click((3, 3))
        a, b = d.focus_hexes()[0], d.focus_hexes()[1]
        app.go_to_hex(a)
        self.pump(5)

        class FakeLink:
            def __init__(self, *args):
                pass

            def show(self):   # 7.19: the far end and which way the link goes
                return ((cave, 1), b), "both"
        real = details.LinkDialog
        details.LinkDialog = FakeLink
        try:
            app.details.link_buttons[0].invoke()
        finally:
            details.LinkDialog = real
        self.pump(5)
        self.assertEqual(app.details.link_list.get(0, "end"),
                         (f"Portal: Caves, Region ({b[0]}, {b[1]})",))
        app.details.link_buttons[1].invoke()   # Go
        self.pump(5)
        self.assertEqual(d.sheet.key, (cave, 1, (3, 3)))
        self.assertEqual(app.selection.hexes, {b})
        # Showing the Surface at the Region Scale shows its inherited red (7.16: at 50%).
        self.key("g")
        self.assertEqual(self.shown_fill(d.focus_hexes()[2]), blend("#ff0000", CELL, 0.5))
        self.key("g")
        # Export makes the image of the hexes on show.
        if deps.pillow_available():
            from tkinter import messagebox
            path = os.path.join(TMP, "region.png")
            real_info = messagebox.showinfo
            messagebox.showinfo = lambda *a, **k: None
            try:
                app._export_png(path)
            finally:
                messagebox.showinfo = real_info
            self.assertTrue(os.path.getsize(path) > 0)
        self.key("b")
        self.assertEqual(d.sheet.key, (cave, 0))


if __name__ == "__main__":
    unittest.main()
