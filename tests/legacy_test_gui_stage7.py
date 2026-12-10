"""GUI test for Stage 7, one test per step (in order, on one window, like a person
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

TMP = tempfile.mkdtemp(prefix="hexmap-gui7-")
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage7GuiTest(unittest.TestCase):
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

    def shown_fill(self, h):
        item = self.app.renderer.cell_items[h]
        return self.canvas.itemcget(item, "fill")

    # ------------------------------------------------------------ 7.01
    def test_7_01_defaults_find_and_readout(self):
        from hexmap.colors import CELL
        app, c = self.app, self.canvas
        r = app.renderer
        # A new map starts plain: no labels, no overlays; Find dims but doesn't outline.
        self.assertFalse(app.labels_var.get())
        self.assertFalse(r.show_labels, "the map is drawn without labels from the start")
        self.assertEqual(r.label_items, {})
        self.assertFalse(app.neigh_var.get() or app.line_var.get() or app.range_var.get())
        self.assertTrue(app.dim_var.get())
        self.assertFalse(app.highlight_var.get())
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.key("c")
        self.assertTrue(r.label_items, "C still turns the labels on")
        self.key("c")
        self.assertEqual(r.label_items, {})

        # Selecting a hex draws no neighbor or line overlays.
        from hexmap.colors import NEIGH
        self.click((2, 2))
        outlines = {c.itemcget(i, "outline") for i in c.find_withtag("sel")}
        self.assertNotIn(NEIGH, outlines, "no neighbor overlay")
        self.assertFalse(c.find_withtag("line"))

        # Find: matches stand out by dimming the rest; Highlight adds the outline, in the
        # side panel and in the floating Find bar.
        d.set_paint((3, 3), "#e57373")
        d.set_name([(3, 3)], "Harbor")
        app.find.search_var.set("harbor")
        app.find.run()
        self.pump(5)
        self.assertEqual(r.find_hexes, {(3, 3)})
        self.assertNotEqual(self.shown_fill((1, 1)), CELL, "the others are dimmed")
        self.assertFalse(c.find_withtag("find"))
        app.highlight_var.set(True)
        app.find.run()
        self.assertTrue(c.find_withtag("find"))
        def descendants(w):
            for child in w.winfo_children():
                yield child
                yield from descendants(child)
        bar_checks = [w.cget("text") for w in descendants(app.column.find_bar)
                      if w.winfo_class() == "TCheckbutton"]
        self.assertEqual(bar_checks, ["Dim others", "Highlight"])
        app.find.clear()
        self.assertTrue(app.dim_var.get(), "Clear keeps the toggles")
        app.highlight_var.set(False)
        app.find.run()

        # Hex details: one line in the View section's coordinate style, More for the rest.
        form = app.details
        h = (3, 1)
        app.go_to_hex(h)
        self.pump(5)
        self.assertEqual(form.readout.cget("text"), f"Hex ({h[0]}, {h[1]})")
        self.assertFalse(form.summary.winfo_ismapped())
        self.assertEqual(form.more_btn.cget("text"), "More")
        app.coord_mode_var.set("Cube")
        app._on_coord_mode()
        self.pump(3)
        self.assertEqual(form.readout.cget("text"), f"Hex ({h[0]}, {h[1]}, {-h[0] - h[1]})")
        app.coord_mode_var.set("Axial")
        app._on_coord_mode()
        app.labels_var.set(False)
        app._on_labels()
        form.more_btn.invoke()
        self.pump(3)
        self.assertTrue(form.summary.winfo_ismapped())
        self.assertIn("axial", form.summary.cget("text"))
        self.assertIn("in range", form.summary.cget("text"))
        self.assertTrue(app.settings.get("details_more"), "remembered in the settings")
        form.more_btn.invoke()
        self.pump(3)
        self.assertFalse(form.summary.winfo_ismapped())
        self.assertFalse(app.settings.get("details_more"))
        # Several hexes keep the "N hexes selected" lines, with no More.
        app.selection.set_many({(1, 1), (2, 2)}, anchor=(2, 2))
        app.selection_changed()
        self.pump(3)
        self.assertTrue(form.readout.cget("text").startswith("2 hexes selected"))
        self.assertFalse(form.more_btn.winfo_ismapped())

        # The Placeholder Names window is about 900 pixels wide (never wider than the
        # screen).
        app.open_placeholder_dialog()
        self.pump(10)
        win = app.naming_dialog
        want = min(app.px(900), win.winfo_screenwidth() - app.px(40))
        self.assertLessEqual(abs(win.winfo_width() - want), app.px(4))
        win.close()
        self.pump(3)

    # ------------------------------------------------------------ 7.02
    def test_7_02_tag_editor_advanced_section(self):
        from hexmap.legacy_ui.dialogs import TagDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        tid = d.create_tag("ruins", None, "map", "#aa66cc")
        d.assign_tag([(2, 2)], tid)
        self.pump(5)
        self.assertNotEqual(self.shown_fill((2, 2)), "#aa66cc", "no look while off")

        dlg = TagDialog(app.root, app, tag_id=tid)
        self.pump(3)
        self.assertTrue(dlg.advanced_section.collapsed, "the Advanced section starts folded")
        self.assertFalse(dlg.advanced_var.get())
        self.assertIn("OFF", dlg.advanced_section.label.cget("text"))
        cost = next(w for w in dlg.advanced_section.body.winfo_children()
                    for w in [w] + list(w.winfo_children()) if w.winfo_class() == "TEntry")
        self.assertTrue(cost.instate(["disabled"]), "greyed out while off")
        self.assertEqual(dlg.color, "#aa66cc", "the value is kept")
        dlg.advanced_section.toggle()
        dlg.advanced_var.set(True)
        dlg._sync_advanced()
        self.assertFalse(cost.instate(["disabled"]))
        dlg.ok()
        self.pump(3)
        app.doc.update_tag(tid, **{k: v for k, v in dlg.result.items()
                                   if k in ("color", "advanced")})
        self.pump(5)
        self.assertTrue(d.tags[tid].advanced)
        self.assertEqual(self.shown_fill((2, 2)), "#aa66cc")
        # Hand paint wins over the tag's look.
        d.set_paint((2, 2), "#123456")
        self.pump(5)
        self.assertEqual(self.shown_fill((2, 2)), "#123456")

        # The tag menu no longer sets colors directly; the priority list explains.
        menu = app.tag_panel.context
        app.tag_panel._fill_menu(menu)
        labels = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)
                  if menu.type(i) == "command"]
        self.assertNotIn("Set color...", labels)
        self.assertIn("Edit tag...", labels)

    # ------------------------------------------------------------ 7.04
    def test_7_04_colors_carry_tags(self):
        from hexmap.legacy_ui import palette_dialog
        app, c = self.app, self.canvas
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.use_palette("pal_terrain")
        app.tool_var.set("paint")   # 9.03: the strip shows with the Paintbrush only
        app._on_tool_change()
        self.wait(0.3)
        # Pointing at a swatch names its tags in the status bar.
        strip = app.strip
        # The first swatch after Air and Void. With eight tools (9.15) the strip shows
        # two or three swatches at 1280 px (S9-10) and none much narrower: the test
        # window opens at 94% of the screen, so it is put at 1280 for this, and the
        # swatch scrolled into view.
        geometry = self.root.geometry()
        self.root.geometry("1280x800+0+0")
        self.wait(0.4)
        strip.show_index(2)
        self.pump(1)
        a, b = strip._spans[2]
        x = int((a + b) / 2 - strip.canvas.canvasx(0))
        strip.canvas.event_generate("<Motion>", x=x, y=strip.s // 2)
        self.pump(2)
        self.assertIn("tags: deep water", app.status_var.get())
        # Clicking it, then painting, links the hex: it has the swatch's tags.
        strip.canvas.event_generate("<Button-1>", x=x, y=strip.s // 2)
        self.pump(2)
        self.root.geometry(geometry)
        self.wait(0.4)
        self.assertEqual(app.current_link, ("pal_terrain", "sw_terrain_0"))
        app.tool_var.set("paint")
        app._on_tool_change()
        self.click((2, 2))
        self.assertEqual(d.cells[(2, 2)].swatch, ("pal_terrain", "sw_terrain_0"))
        self.assertEqual(d.tag_state((2, 2), "t_deep_ocean"), "color")
        # Custom... links to nothing.
        app.set_fill("#123456")
        self.assertIsNone(app.current_link)

        # Hex details marks it "color", with the swatch in the tooltip.
        app.tool_var.set("select")
        app._on_tool_change()
        app.go_to_hex((2, 2))
        self.pump(5)
        form = app.details
        self.assertIn("color", form.tag_tree.item("t_deep_ocean", "text"))
        self.assertIn("deep water", form._rule_rows["t_deep_ocean"])
        # The hover window says where it comes from.
        x, y = self.xy((2, 2))
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        app.update_hover_card()
        body = app.map_view.hover_card.section_text("tags")   # Tags & Fields (10.10)
        self.assertIn("[color: deep water (Terrain & Biomes)]", body)
        # Block on this hex.
        form._override("t_deep_ocean", "block")
        self.wait(0.3)
        self.assertNotIn("t_deep_ocean", d.all_tags((2, 2)))
        self.assertIn("blocked", form.tag_tree.item("t_deep_ocean", "text"))
        d.undo()

        # The palette editor: a swatch's Tags area, and the "also add" question.
        pid = d.create_palette("Bog")
        sid = d.add_swatch(pid, "#556b2f", "bog")
        d.set_paint((4, 4), "#556b2f")
        d.set_paint((5, 4), "#556b2f")
        app.open_palette_manager()
        self.pump(5)
        pm = app.palette_manager
        pm.refresh(select=pid)
        pm.tree.selection_set(sid)
        self.pump(3)
        asked = []
        # 10.03: the tag checklist (ticks only) in place of Add tag...
        orig = palette_dialog.messagebox.askyesno
        palette_dialog.messagebox.askyesno = lambda *a, **k: asked.append(a[1]) or True
        try:
            pm.tag_picker._toggle("t_swamp")
        finally:
            palette_dialog.messagebox.askyesno = orig
        self.wait(0.3)
        self.assertIn("to the 2 hexes already painted with this color", asked[0])
        self.assertEqual(d.all_tags((4, 4)), ["t_swamp"])
        self.assertEqual(pm.tag_picker.value(), ["t_swamp"])
        self.assertEqual(pm.tree.set(sid, "tags"), "swamp")
        d.undo()
        self.assertEqual(d.all_tags((4, 4)), ())
        pm.close()
        self.pump(3)

    # ------------------------------------------------------------ 7.05
    def test_7_05_colors_carry_icons(self):
        from hexmap.icons import Icon
        app, c = self.app, self.canvas
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        pid = d.create_palette("Marks")
        sid = d.add_swatch(pid, "#556b2f", "bog")
        d.set_swatch_icons(pid, sid, [Icon(shape="ring", fill="#ff0000")])
        d.set_paint((2, 2), "#556b2f", link=(pid, sid))
        d.place_icon([(2, 2)], Icon(shape="star"))
        self.wait(0.3)
        r = app.renderer
        both = len(r.icon_items.get((2, 2), ()))
        # Changing the swatch's icons updates the hex at once.
        d.set_swatch_icons(pid, sid, [])
        self.wait(0.3)
        star = len(r.icon_items.get((2, 2), ()))
        self.assertTrue(0 < star < both, "the color's ring was drawn under the star")
        d.undo()
        self.wait(0.3)
        # Hex details and the hover window list it "from color".
        app.go_to_hex((2, 2))
        self.pump(5)
        names = app.details.icon_list.get(0, "end")
        self.assertIn("Ring (from color)", names)
        x, y = self.xy((2, 2))
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        app.update_hover_card()
        self.assertIn("Ring (from color)",   # the Icons fold (10.10)
                      app.map_view.hover_card.section_text("icons"))
        # The icon editor shows it, read-only.
        app.open_icon_editor((2, 2))
        self.pump(5)
        ed = app.icon_editor
        rows = ed.layers.get(0, "end")
        self.assertIn("Ring (from color)", rows)
        ed.layers.selection_clear(0, "end")
        ed.layers.selection_set(rows.index("Ring (from color)"))
        ed._on_layer(None)
        self.assertIsNone(ed.icon(), "nothing to edit here")
        self.assertIn("Edit > Palettes", ed.photo_note.cget("text"))
        ed.close()
        self.pump(3)

    # ------------------------------------------------------------ 7.06
    def test_7_06_hex_editor_look(self):
        from hexmap.icons import Icon
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.set_paint((4, 3), "#2d4f86")
        d.place_icon([(4, 3)], Icon(shape="star"))
        d.place_icon([(3, 3)], Icon(shape="circle", x=-0.6, clip=True))
        app.open_icon_editor((3, 3))
        self.pump(5)
        ed = app.icon_editor
        c = ed.canvas
        self.assertFalse(ed.plain_var.get(), "the hexes around show by default")
        self.assertGreater(len(c.find_withtag("around")), 6, "six faint hexes and the star")
        self.assertTrue(c.find_withtag("clipped"), "the cut-off part of a clipped icon")
        # The hex is an outline on top of its icons.
        outline = [i for i in c.find_all() if c.type(i) == "polygon"
                   and c.itemcget(i, "fill") == "" and c.itemcget(i, "width") == "2.0"]
        self.assertTrue(outline)
        self.assertGreater(outline[-1], max(c.find_withtag("icon")))
        ed.plain_var.set(True)
        ed._on_plain()
        self.assertFalse(c.find_withtag("around"))
        self.assertTrue(app.settings.get("editor_plain"), "remembered")
        ed.close()
        app.open_icon_editor((3, 3))
        self.pump(5)
        self.assertTrue(app.icon_editor.plain_var.get())
        app.icon_editor.plain_var.set(False)
        app.icon_editor._on_plain()
        app.icon_editor.close()
        self.pump(3)


    # ------------------------------------------------------------ 7.07
    def test_7_07_swatch_editor(self):
        from hexmap.legacy_ui import palette_dialog
        app, r = self.app, self.app.renderer
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        pid = d.create_palette("Bog")
        sid = d.add_swatch(pid, "#556b2f", "bog")
        d.set_paint((2, 2), "#556b2f", link=(pid, sid))
        app.open_palette_manager()
        self.pump(5)
        pm = app.palette_manager
        pm.refresh(select=pid)
        pm.tree.selection_set(sid)
        self.pump(3)
        self.assertEqual(str(pm.edit_btn.cget("text")), "Edit...")
        pm._edit()
        self.pump(5)
        ed = pm.swatch_editor
        s = ed.session
        self.assertIsInstance(s, palette_dialog.SwatchSession)
        self.assertIn("Swatch: bog in Bog", ed.title())
        self.assertFalse(ed.scope_buttons, "a swatch has no 'Apply edits to'")
        self.assertEqual(len(ed.canvas.find_withtag("around")), 6, "a patch of the swatch")
        # Icons added here show on the linked hex at once, and undo.
        ed._add(d.palette_icon("p_circle"))
        self.wait(0.3)
        self.assertEqual(len(d.color_icons((2, 2))), 1)
        self.assertTrue(r.icon_items.get((2, 2)))
        ed._set({"rotation": 30.0})
        self.wait(0.3)
        self.assertEqual(d.color_icons((2, 2))[0].rotation, 30.0)
        d.undo()
        self.wait(0.3)
        self.assertEqual(d.color_icons((2, 2))[0].rotation, 0.0)
        # The color: the picker repaints the linked hex.
        orig = palette_dialog.colorchooser.askcolor
        palette_dialog.colorchooser.askcolor = lambda **k: ((17, 34, 51), "#112233")
        try:
            s._choose_color()
        finally:
            palette_dialog.colorchooser.askcolor = orig
        self.wait(0.3)
        self.assertEqual(d.cells[(2, 2)].paint, "#112233")
        self.assertEqual(self.shown_fill((2, 2)), "#112233")
        s.name_var.set("peat")
        s._rename()
        self.wait(0.3)
        self.assertEqual(pm.tree.item(sid, "text").strip(), "peat")
        self.assertIn("Swatch: peat", ed.title())
        d.undo()
        d.undo()
        self.wait(0.3)
        self.assertEqual(d.cells[(2, 2)].paint, "#556b2f")
        # Removing the swatch closes its editor.
        d.remove_swatch(pid, sid)
        self.wait(0.3)
        self.assertIsNone(pm.swatch_editor)
        self.assertFalse(ed.winfo_exists())
        d.undo()
        self.wait(0.3)

        # A built-in swatch opens read-only.
        pm.refresh(select="pal_terrain")
        first = pm.tree.get_children()[0]
        pm.tree.selection_set(first)
        self.pump(3)
        self.assertEqual(str(pm.edit_btn.cget("text")), "View...")
        pm._edit()
        self.pump(5)
        ed = pm.swatch_editor
        self.assertIn("read-only", ed.title())
        self.assertIn("disabled", ed.session.name_entry.state())
        before = len(d.history.undo_stack)
        ed._add(d.palette_icon("p_circle"))
        self.pump(3)
        self.assertEqual(len(d.history.undo_stack), before, "nothing changed")
        self.assertIn("Duplicate", app.status_var.get())
        pm.close()
        self.pump(3)
        self.assertFalse(ed.winfo_exists(), "closing the palettes closes the swatch too")


    # ------------------------------------------------------------ 7.08
    def test_7_08_presets_that_keep_their_position(self):
        from hexmap.icons import Icon
        from hexmap.legacy_ui import icon_editor
        app, c = self.app, self.canvas
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 7))
        d.place_icon([(3, 3)], Icon(shape="star", x=-0.5, y=0.4, rotation=30.0))
        app.open_icon_editor((3, 3))
        self.pump(5)
        ed = app.icon_editor
        buttons = [w for w in ed._all_children(ed.right) if w.winfo_class() == "TButton"]
        texts = [str(b.cget("text")) for b in buttons]
        # 8.09: presets became icons in icon palettes.
        self.assertIn("Save to icon palette...", texts)
        self.assertIn("Save to icon palette (including position)...", texts)
        orig = icon_editor.StringDialog

        class Named:
            def __init__(self, *a):
                pass

            def show(self):
                return "Corner star"
        icon_editor.StringDialog = Named
        try:
            ed._save_to_palette(keep_position=True)
        finally:
            icon_editor.StringDialog = orig
        ed.close()
        self.wait(0.3)
        mine = d.icon_palettes[-1]
        pid = mine.icons[-1].id
        self.assertTrue(d.palette_icon(pid).keeps_position)
        # The icon strip says so where it names the icon (8.09: it was the Icons panel's
        # tooltip); the stamp line says so too.
        app.use_icon_palette(mine.id)
        app.set_stamp_icon(pid)
        self.wait(0.3)
        panel, strip = app.icon_panel, app.icon_strip
        self.assertIn("keeps its position", strip.text_at(strip.index_of(pid)))
        self.assertIn("(keeps its position)", str(panel.stamp_label.cget("text")))
        # Stamping it puts it at its saved spot, even with "at the hex center" off,
        # and a drag across hexes stamps each one.
        app.stamp_center_var.set(False)
        size = app.map_view.view.size
        x, y = self.xy((6, 3))
        c.event_generate("<ButtonPress-1>", x=x + int(size * 0.3), y=y)
        for h in ((7, 3), (8, 3)):
            hx, hy = self.xy(h)
            c.event_generate("<B1-Motion>", x=hx, y=hy, state=0x100)
        c.event_generate("<ButtonRelease-1>", x=hx, y=hy)
        self.wait(0.7)
        for h in ((6, 3), (7, 3), (8, 3)):
            [icon] = d.cells[h].icons
            self.assertEqual((icon.x, icon.y, icon.rotation), (-0.5, 0.4, 30.0))
        app.stamp_center_var.set(True)
        # Dropped onto the map, it lands at its saved spot in that hex.
        x, y = self.xy((5, 5))
        app.drop_icon(pid, c.winfo_rootx() + x + 6, c.winfo_rooty() + y + 6)
        self.pump(3)
        [icon] = d.cells[(5, 5)].icons
        self.assertEqual((icon.x, icon.y), (-0.5, 0.4))
        self.assertIn("at its saved spot", app.status_var.get())
        app.set_stamp_icon("p_star")
        app.use_icon_palette("ipal_shapes")
        app.tool_var.set("select")
        app._on_tool_change()
        self.pump(3)


    # ------------------------------------------------------------ 7.09
    def test_7_09_erase_with_modifier_keys(self):
        from types import SimpleNamespace
        from helpers import three_scales
        from hexmap.colors import ERASE
        from hexmap.legacy_ui.map_view import TOOL_HINTS
        app, c, r = self.app, self.canvas, self.app.renderer
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 7))
        three_scales(d)   # new maps have one Scale (7.20)
        plat = app.platform
        ctrl = 0x8 if plat == "mac" else 0x4
        alt = {"mac": 0x10, "win": 0x20000}.get(plat, 0x8)
        row = [(2, 3), (3, 3), (4, 3)]
        for h in row + [(6, 3), (7, 3)]:
            d.set_paint(h, "#3e8a45")
            d.assign_tag([h], "t_village")
            d.place_icon([h], d.palette_icon("p_star"))
            d.set_name([h], "Here")
        app.tool_var.set("erase")
        app._on_tool_change()
        self.pump(3)
        self.assertIn("everything", TOOL_HINTS["erase"])
        # The hover outline shows what would go.
        x, y = self.xy((6, 3))
        c.event_generate("<Motion>", x=x, y=y, state=0)
        self.pump(2)
        self.assertEqual(r.hover_color, ERASE)
        c.event_generate("<Motion>", x=x, y=y, state=ctrl | alt | 0x1)   # 10.09's keys
        self.pump(2)
        self.assertEqual(r.hover_color, "#ffffff")
        c.event_generate("<Motion>", x=x, y=y, state=0)
        self.pump(2)
        app.map_view.modifier_key(SimpleNamespace(keysym="Shift_L", state=0), True)
        self.assertEqual(r.hover_color, "#ffb74d")
        app.map_view.modifier_key(SimpleNamespace(keysym="Shift_L", state=0x1), False)
        self.assertEqual(r.hover_color, ERASE)
        # Shift+drag: the icons of three hexes, one undo step.
        x0, y0 = self.xy(row[0])
        c.event_generate("<ButtonPress-1>", x=x0, y=y0, state=0x1)
        for h in row[1:]:
            hx, hy = self.xy(h)
            c.event_generate("<B1-Motion>", x=hx, y=hy, state=0x101)
        c.event_generate("<ButtonRelease-1>", x=hx, y=hy, state=0x1)
        self.pump(3)
        self.assertEqual([d.cells[h].icons for h in row], [[], [], []])
        self.assertEqual(d.cells[row[0]].paint, "#3e8a45")
        self.assertEqual(d.history.undo_stack[-1].label, "Erase icons")
        d.undo()
        self.assertTrue(all(d.cells[h].icons for h in row))
        # Ctrl+click: since 10.09 Ctrl changes nothing (paint, hand tags stay).
        self.click((2, 3), state=ctrl)
        self.assertEqual(d.cells[(2, 3)].tags, ["t_village"])
        self.assertIsNone(d.cells[(2, 3)].paint)
        self.assertEqual(len(d.cells[(2, 3)].icons), 1)
        # Alt+click is routes only since 10.09 (no diving); here there is none.
        sheet = d.sheet.key
        n = len(d.history.undo_stack)
        self.click((6, 3), state=alt)
        self.assertEqual(d.sheet.key, sheet, "Erase's Alt+click doesn't dive")
        self.assertEqual(len(d.history.undo_stack), n, "no route: nothing erased")
        # Ctrl+Alt+click (10.09): paint and icons; name and hand tags stay.
        self.click((6, 3), state=ctrl | alt)
        cell = d.cells[(6, 3)]
        self.assertEqual((cell.paint, cell.tags, cell.icons, cell.name),
                         (None, ["t_village"], [], "Here"))
        self.assertEqual(d.history.undo_stack[-1].label, "Erase paint and icons")
        # Ctrl+Shift+Alt+click (10.09; Ctrl+Alt until then): a blank hex.
        self.click((7, 3), state=ctrl | alt | 0x1)
        self.assertNotIn((7, 3), d.cells)
        empty = next(h for h in d.grid_order if h not in d.cells and h != (7, 3))
        self.assertEqual(self.shown_fill((7, 3)), self.shown_fill(empty))
        # Plain click: paint only.
        self.click((4, 3))
        self.assertIsNone(d.cells[(4, 3)].paint)
        self.assertEqual(d.cells[(4, 3)].tags, ["t_village"])
        # With other tools, Alt+click still dives.
        app.tool_var.set("select")
        app._on_tool_change()
        self.click((3, 3), state=alt)
        self.assertNotEqual(d.sheet.key, sheet)
        app.scale_up()
        self.pump(3)
        self.assertIn("+click: everything, leaving a blank hex", app.help_text())


    # ------------------------------------------------------------ 7.10
    def test_7_10_scroll_through_colors_and_tags(self):
        from types import SimpleNamespace
        app, c = self.app, self.canvas
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.use_palette("pal_terrain")
        pal = d.palette("pal_terrain")
        app.set_fill("#123456")
        app.tool_var.set("paint")
        app._on_tool_change()
        self.pump(3)
        x, y = self.xy((3, 3))
        size = app.map_view.size

        def wheel(down, state=0x1):
            app.map_view._wheel(SimpleNamespace(state=state, x=x, y=y), -1.0 if down else 1.0)
            self.pump(2)
        wheel(True)
        self.assertEqual(app.current_link, ("pal_terrain", pal.swatches[0].id))
        self.assertIn(pal.swatches[0].name, app.status_var.get())
        wheel(True)
        self.assertEqual(app.current_link[1], pal.swatches[1].id)
        wheel(False)
        wheel(False)   # Air and Void come first in the strip (7.17)
        self.assertEqual((app.current_fill, app.current_link), ("void", None))
        wheel(False)
        wheel(False)   # wraps round to the last
        self.assertEqual(app.current_link[1], pal.swatches[-1].id)
        strip = app.strip
        left = strip.canvas.canvasx(0)
        a, b = strip._spans[2 + len(pal.swatches) - 1]   # Air and Void come first (7.17)
        # The strip can be narrow (two or three swatches at 1280 px, 9.15): the last
        # swatch is the one in view at its right.
        self.assertTrue(left <= b <= left + strip.canvas.winfo_width() + 1,
                        "the strip scrolled to the last swatch")
        self.assertEqual(app.map_view.size, size, "Shift+wheel doesn't zoom")
        c.event_generate("<MouseWheel>", x=x, y=y, delta=-120, state=0x1)
        self.pump(2)
        self.assertEqual(app.current_fill, "air")   # round to the start of the strip
        wheel(True)   # (8.07: the Fill tool went; the Paintbrush steps on)
        wheel(True)
        wheel(True)
        self.assertEqual(app.current_link[1], pal.swatches[1].id)
        wheel(True, state=0)
        self.assertNotEqual(app.map_view.size, size, "a plain wheel still zooms")
        # Annotate: the same, and its own strip follows.
        self.mode(self.ANNOTATE)
        app.tool_var.set("paint")
        app._on_tool_change()
        wheel(True)
        self.assertEqual(app.current_link[1], pal.swatches[2].id)
        self.mode(self.PAINT)

        # The Tag brush and its walk through the tag tree went in 10.01: Shift+W/S/A/D
        # fall back to the plain letters (S5-4), so Shift+W picks W's tool, the Route
        # Tool, and Shift+S, A and D do nothing.
        def key(k):
            app._on_key(SimpleNamespace(keysym=k.upper(), state=0x1, char=k.upper(),
                                        widget=c))
            self.pump(2)
        app.tool_var.set("select")
        app._on_tool_change()
        for k in "sad":
            key(k)
            self.assertEqual(app.tool_var.get(), "select", k)
        key("w")
        self.assertEqual(app.tool_var.get(), "path")
        self.assertNotIn("Tag Stamp", app.help_text())
        app.open_shortcuts()
        self.pump(3)
        win = app.shortcuts_window
        self.assertFalse(win.tree.exists("group:Tag Stamp tool"))
        self.assertFalse(win.tree.exists("brush.up"))
        win.close()
        self.pump(2)


    # ------------------------------------------------------------ 7.11
    def test_7_11_hex_details_scrolling_and_tags(self):
        from types import SimpleNamespace
        from hexmap.legacy_ui import tag_panel
        from hexmap.legacy_ui.widgets import ScrollableFrame
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        h = (3, 3)
        d.assign_tag([h], "t_village")
        app.selection.set_many({h}, anchor=h)
        app.selection_changed()
        self.pump(3)
        # The pop-up scrolls, and its Close button stays in view.
        app.open_details_window([h])
        self.pump(5)
        win = app.details_window
        win.geometry("700x420")
        self.wait(0.5)
        # Since 8.06 the sections' side scrolls by itself (the notes have the other side).
        self.assertTrue(win.form.left._bar_shown)
        close = [w for w in win.winfo_children()[0].winfo_children()[0].winfo_children()
                 if w.winfo_class() == "TButton"][0]
        self.assertEqual(str(close.cget("text")), "Close")
        self.assertLessEqual(close.winfo_rooty() + close.winfo_height(),
                             win.winfo_rooty() + win.winfo_height())
        name = win.form.name.entry
        before = win.form.left._canvas.yview()[0]
        ScrollableFrame._dispatch(SimpleNamespace(x_root=name.winfo_rootx() + 5,
                                                  y_root=name.winfo_rooty() + 5, delta=-120))
        self.pump(3)
        self.assertGreater(win.form.left._canvas.yview()[0], before)
        win.close()
        self.pump(3)
        # Managing tags from the side panel's details.
        form = app.details
        texts = [str(b.cget("text")) for b in form.tag_buttons]
        self.assertEqual(texts, ["New...", "Child...", "Rename...", "Edit...", "Move...",
                                 "Delete..."])
        self.assertIn("disabled", form.tag_buttons[1].state(), "no row chosen yet")
        answers = {}

        class FakeTagDialog:
            def __init__(self, parent, app, tag_id=None, parent_id=None, tick_text=None):
                answers["tick_text"], answers["parent"] = tick_text, parent_id

            def show(self):
                return {"name": answers["name"], "scope": "library",
                        "parent": answers["parent"], "color": None, "fields": [],
                        "icon": None, "photo": None, "movement": {}, "advanced": False,
                        "elevation": None, "obstructed": None,
                        "tick": True}
        orig = tag_panel.TagDialog
        tag_panel.TagDialog = FakeTagDialog
        # 10.03: a new tag with no look warns that it won't show; carry on.
        app.notice = lambda *a: "ok"
        try:
            answers["name"] = "ruins"
            undo_len = len(d.history.undo_stack)
            before = set(d.tags)
            form._new_tag(False)
            self.pump(3)
            # The new tag (13.02's landmarks have a "ruins" of their own).
            ruins = next(t for t in d.tags if t not in before and d.tags[t].name == "ruins")
            self.assertEqual(answers["tick_text"], "Put it on this hex")
            self.assertIn(ruins, d.hand_tags(h), "ticked on the hex at once")
            self.assertEqual(len(d.history.undo_stack), undo_len + 1, "one undo step")
            self.assertEqual(form.tag_tree.selection(), (ruins,))
            form._choose_row("t_village")
            answers["name"] = "hamlet"
            form._new_tag(True)
            self.pump(3)
            hamlet = next(t for t in d.tags if d.tags[t].name == "hamlet")
            self.assertEqual(d.tags[hamlet].parent, "t_village")
        finally:
            tag_panel.TagDialog = orig
            del app.notice
        d.undo()
        self.assertNotIn(hamlet, d.tags)
        self.assertIn(ruins, d.tags)
        orig_s, orig_c, orig_ask = (tag_panel.StringDialog, tag_panel.ChoiceDialog,
                                    tag_panel.messagebox.askyesno)

        class Answer:
            def __init__(self, *a, **k):
                pass

            def show(self):
                return answers["value"]
        tag_panel.StringDialog = tag_panel.ChoiceDialog = Answer
        tag_panel.messagebox.askyesno = lambda *a, **k: True
        try:
            form._choose_row(ruins)
            answers["value"] = "old ruins"
            form._manage("rename")
            self.assertEqual(d.tags[ruins].name, "old ruins")
            answers["value"] = d.path("t_settlement")
            form._manage("move")
            self.assertEqual(d.tags[ruins].parent, "t_settlement")
            form._manage("delete")
            self.assertNotIn(ruins, d.tags)
        finally:
            tag_panel.StringDialog, tag_panel.ChoiceDialog = orig_s, orig_c
            tag_panel.messagebox.askyesno = orig_ask
        # Annotate: greyed, with the usual note.
        self.mode(self.ANNOTATE)
        app.set_annotate_details(True)
        self.pump(5)
        aform = app.column.details
        aform.refresh()
        self.pump(2)
        self.assertTrue(all("disabled" in b.state() for b in aform.tag_buttons))
        self.assertIn("only available in Paint", str(aform.library_note.cget("text")))
        self.mode(self.PAINT)


    # ------------------------------------------------------------ 7.12
    def test_7_12_drag_to_reorder(self):
        from hexmap.sheets import SURFACE
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        for t in ("t_forest", "t_hills", "t_swamp"):
            d.assign_tag([(1, 1)], t)
        def only(title):
            """Fold the other side panel sections so this one is in view."""
            for t, sec in app.sections.items():
                if sec.collapsed != (t != title):
                    sec.toggle()
            self.wait(0.3)
        only("Tag priority")
        panel = app.priority_panel
        tree = panel.tree
        tree.see(tree.get_children()[0])
        self.pump(3)

        clock = [10 ** 6]

        def drag(tree, src, dst, below=False):
            # Generated events carry a time; presses far apart in it aren't a
            # double-click (which would open Rename on the Levels list).
            clock[0] += 5000
            x0, y0, _w, h0 = tree.bbox(src)
            x1, y1, _w, h1 = tree.bbox(dst)
            tree.event_generate("<ButtonPress-1>", x=x0 + 20, y=y0 + h0 // 2, time=clock[0])
            tree.event_generate("<B1-Motion>", x=x0 + 20, y=y0 + h0 // 2 + 8)
            y = y1 + (h1 - 2 if below else 2)
            tree.event_generate("<B1-Motion>", x=x0 + 20, y=y)
            self.pump(2)
            shown = drag_line.winfo_ismapped()
            tree.event_generate("<ButtonRelease-1>", x=x0 + 20, y=y)
            self.pump(3)
            return shown
        order = list(d.priority)
        drag_line = panel.drag.line
        steps = len(d.history.undo_stack)
        self.assertTrue(drag(tree, order[0], order[2], below=True), "a line shows the place")
        self.assertEqual(d.priority, order[1:3] + [order[0]] + order[3:])
        self.assertEqual(len(d.history.undo_stack), steps + 1)
        self.assertFalse(drag_line.winfo_ismapped())
        d.undo()
        self.assertEqual(d.priority, order)
        # Levels: the Surface can move too.
        only("Layers")
        sky = d.add_level("Sky", 0)
        caves = d.add_level("Caves", 2)
        app.show_level(SURFACE)
        self.pump(5)
        lt = app.layers_panel.tree
        drag_line = app.layers_panel.drag.line
        drag(lt, caves, sky)
        self.assertEqual([lv.id for lv in d.levels], [caves, sky, SURFACE])
        drag(lt, SURFACE, caves)
        self.assertEqual([lv.id for lv in d.levels], [SURFACE, caves, sky])
        self.assertEqual(d.history.undo_stack[-1].label, "Move level")
        for t, sec in app.sections.items():
            if sec.collapsed:
                sec.toggle()


    # ------------------------------------------------------------ 7.13
    def test_7_13_rules_commit_when_closing(self):
        from hexmap.legacy_ui import rules_window
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.assign_tag([(2, 2)], "t_forest")
        d.seal_history()
        steps = len(d.history.undo_stack)
        saved = []
        orig_save = app.save_rule_library
        app.save_rule_library = lambda: saved.append(True)
        ask = rules_window.messagebox.askyesnocancel
        answers = []
        rules_window.messagebox.askyesnocancel = lambda *a, **k: answers.pop(0)
        try:
            app.open_rules_editor()
            self.pump(5)
            rw = app.rules_window
            rw.new_rule()
            self.pump(3)
            self.assertEqual(len(d.rules), 1)
            self.assertEqual(len(d.history.undo_stack), steps, "not committed yet")
            self.assertIn("not committed", str(rw.pending_note.cget("text")))
            app.undo()
            self.assertEqual(len(d.rules), 1, "Undo waits")
            self.assertIn("Undo and Redo wait", str(rw.warning.cget("text")))
            # Leaving Paint asks too; Cancel stays.
            answers.append(None)
            app.set_mode(self.ANNOTATE)
            self.pump(3)
            self.assertEqual(app.mode, self.PAINT)
            self.assertIs(app.rules_window, rw)
            # No: the rules and the map go back.
            answers.append(False)
            self.assertTrue(rw.close())
            self.pump(3)
            self.assertIsNone(app.rules_window)
            self.assertEqual(d.rules, [])
            self.assertEqual(len(d.history.undo_stack), steps)
            # Apply commits and carries on; library changes save only on commit.
            app.open_rules_editor()
            self.pump(5)
            rw = app.rules_window
            rw.new_rule()
            rw.save_to_library()
            self.pump(3)
            self.assertEqual(saved, [], "the library waits as well")
            rw.apply()
            self.pump(3)
            self.assertEqual(len(d.history.undo_stack), steps + 1)
            self.assertEqual(d.history.undo_stack[-1].label, "Edit auto-tag rules")
            self.assertEqual(saved, [True])
            self.assertEqual(str(rw.pending_note.cget("text")), "")
            # Yes on close keeps the next change as one more step.
            rw.duplicate()
            answers.append(True)
            rw.close()
            self.pump(3)
            self.assertEqual(len(d.rules), 2)
            self.assertEqual(len(d.history.undo_stack), steps + 2)
            # Quitting (here: New map) with changes asks first; Cancel keeps the map.
            app.open_rules_editor()
            self.pump(5)
            app.rules_window.new_rule()
            answers.append(None)
            self.assertFalse(app.confirm_discard())
            self.assertIsNotNone(app.rules_window)
            answers.append(False)
            app.rules_window.close()
            self.pump(3)
            self.assertEqual(len(d.rules), 2)
        finally:
            rules_window.messagebox.askyesnocancel = ask
            app.save_rule_library = orig_save
            app.rule_library[:] = [r for r in app.rule_library if r.name != "New rule"]


    # ------------------------------------------------------------ 7.14
    def test_7_14_rules_advanced_mode(self):
        from hexmap.rules import Condition, Group
        from hexmap.legacy_ui import rules_window
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.assign_tag([(3, 3)], "t_ocean")
        d.assign_tag([(2, 3), (4, 3)], "t_grassland")
        app.open_rules_editor()
        self.pump(5)
        rw = app.rules_window
        rw.new_rule()
        self.pump(3)
        rw.advanced_var.set(True)
        rw._toggle_advanced()
        self.pump(3)
        self.assertTrue(rw.text_part.winfo_ismapped())
        self.assertFalse(rw.name_entry.winfo_ismapped())
        self.assertTrue(rw.text.get("1.0", "end").startswith("RULE New rule\nWHEN this hex has ?"))

        def type_text(text):
            rw.text.delete("1.0", "end")
            rw.text.insert("1.0", text)
            self.wait(0.5)   # checked a moment after typing stops
        type_text("RULE Coast\nWHEN this hex has biome\nAND any neighbor has water\n"
                  "AND NOT this hex has water\nTHEN add tag coast\n")
        self.assertEqual(d.rules[0].name, "Coast")
        self.assertEqual(set(d.auto), {(2, 3), (4, 3)}, "the map follows the text")
        self.assertEqual(str(rw.text_errors.cget("text")), "")
        # Errors are listed by line and marked; the map keeps the last good version.
        type_text("RULE Coast\nWHEN this hex has shallow water\nTHEN add tag coast\n")
        self.assertIn("Line 2:", str(rw.text_errors.cget("text")))
        self.assertTrue(rw.text.tag_ranges("error"))
        self.assertEqual(set(d.auto), {(2, 3), (4, 3)})
        rw.advanced_var.set(False)
        rw._toggle_advanced()
        self.assertTrue(rw.advanced_var.get(), "no builder while the text has errors")
        # Groups inside groups stay in text.
        type_text("RULE Deep\nWHEN this hex has biome\nAND ANY OF:\n    ALL OF:\n"
                  "        any neighbor has water\nTHEN add tag coast\n")
        self.assertEqual(d.rules[0].name, "Deep")
        rw.advanced_var.set(False)
        rw._toggle_advanced()
        self.assertTrue(rw.advanced_var.get())
        self.assertIn("groups inside groups", str(rw.text_note.cget("text")))
        # A valid, flat rule goes back to the builder, unchanged.
        type_text("RULE Flat\nWHEN this hex has biome\nAND ANY OF:\n    any neighbor has "
                  "water\n    this hex has hills\nTHEN add tag coast\n")
        before = d.rules[0].copy()
        rw.advanced_var.set(False)
        rw._toggle_advanced()
        self.pump(3)
        self.assertFalse(rw.advanced_var.get())
        self.assertTrue(rw.name_entry.winfo_ismapped())
        self.assertEqual(rw.name_var.get(), "Flat")
        self.assertEqual(d.rules[0], before, "switching changes nothing")
        # Choosing a rule the builder can't show opens it as text, with a note.
        deep = d.rules[0].copy()
        deep.when = Group("and", [Group("or", [Group("and", [Condition("tag", "t_hills")])])])
        rw._replace(deep, "Deep rule")
        self.pump(3)
        self.assertTrue(rw.advanced_var.get())
        self.assertIn("edit it here", str(rw.text_note.cget("text")))
        app.show_rule_syntax()
        self.pump(3)
        self.assertIn("ANY OF:", app.syntax_window.text.get("1.0", "end"))
        app.syntax_window.close()
        ask = rules_window.messagebox.askyesnocancel
        rules_window.messagebox.askyesnocancel = lambda *a, **k: False
        try:
            rw.close()
        finally:
            rules_window.messagebox.askyesnocancel = ask
        self.pump(3)
        self.assertEqual(d.rules, [])


    # ------------------------------------------------------------ 7.15
    def test_7_15_placeholder_live_example(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        d.assign_tag([(2, 2)], "t_forest")
        d.assign_tag([(4, 2)], "t_hills")
        d.place_icon([(2, 2)], d.palette_icon("p_star"))
        app.selection.set_many({(2, 2)}, anchor=(2, 2))
        app.selection_changed()
        app.open_placeholder_dialog()
        self.pump(5)
        win = app.naming_dialog
        win.text_var.set("{biome:2} lands")
        self.wait(0.4)
        self.assertEqual(str(win.sel_name.cget("text")), "Forest lands")
        self.assertIn("forest", str(win.sel_tags.cget("text")))
        self.assertTrue(win.hex_canvas.find_all(), "the hex and its icon are drawn")
        polygons = len(win.hex_canvas.find_all())
        self.assertGreater(polygons, 1)
        # The selection on the map moves: the example follows.
        app.selection.set_many({(4, 2)}, anchor=(4, 2))
        app.selection_changed()
        self.pump(3)
        self.assertEqual(str(win.sel_name.cget("text")), "Hills lands")
        # Its tags change: so does the example.
        d.assign_tag([(4, 2)], "t_village")
        d.unassign_tag([(4, 2)], "t_hills")
        d.assign_tag([(4, 2)], "t_desert")
        self.wait(0.3)
        self.assertEqual(str(win.sel_name.cget("text")), "Desert lands")
        # The test hex: tick tags in its tree.
        tree = win.test_tree
        self.assertIn("Hex", str(win.test_name.cget("text")))
        for t in d.ancestors("t_swamp"):
            tree.item(t, open=True)
        tree.see("t_swamp")
        self.pump(3)
        x, y, w, h = tree.bbox("t_swamp")
        tree.event_generate("<Button-1>", x=x + w // 2, y=y + h // 2)
        self.pump(3)
        self.assertEqual(win.test_tags, ["t_swamp"])
        self.assertEqual(str(win.test_name.cget("text")), "Swamp lands")
        win.text_var.set("Isle of {biome:2}")
        self.wait(0.4)
        self.assertEqual(str(win.test_name.cget("text")), "Isle of Swamp")
        win.text_var.set("{nothing:2}")
        self.wait(0.4)
        self.assertEqual(str(win.test_name.cget("text")), "Fix the template first.")
        win.close()
        self.pump(2)

    # ------------------------------------------------------------ 7.16
    def test_7_16_level_eyes_and_opacity(self):
        from hexmap.colors import CELL, blend
        from hexmap.legacy_ui.render import _mix
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import layers_panel
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        for t, sec in app.sections.items():   # only the Layers section open
            if sec.collapsed != (t != "Layers"):
                sec.toggle()
        self.wait(0.3)
        panel, tree = app.layers_panel, app.layers_panel.tree
        clock = [2 * 10 ** 6]

        def at(lid, part):
            tree.see(lid)
            self.pump(3)
            x, y, w, h = tree.bbox(lid, "#0")
            y += h // 2
            if part == "opacity":
                bx, _y, bw, _h = tree.bbox(lid, "opacity")
                return bx + bw // 2, y
            return next(x for x in range(x, x + w) if panel._part(x, y) == part), y

        def press(lid, part, dx=0):
            x, y = at(lid, part)
            clock[0] += 1000
            tree.event_generate("<ButtonPress-1>", x=x, y=y, time=clock[0])
            if dx:
                for step in (dx // 2, dx):
                    tree.event_generate("<B1-Motion>", x=x + step, y=y, state=0x100)
            tree.event_generate("<ButtonRelease-1>", x=x + dx, y=y, time=clock[0] + 10)
            self.pump(5)

        def eye(lid):
            return str(tree.item(lid, "image")[0])

        # One Level: drawn as before; its row has the working eye and 100%.
        d.set_paint((2, 2), "#ff0000")
        self.pump(3)
        self.assertEqual(self.shown_fill((2, 2)), "#ff0000")
        self.assertEqual(tree.set(SURFACE, "opacity"), "100%")
        self.assertEqual(eye(SURFACE), str(panel.eyes["working"]))
        cave = d.add_level("Caves", 1)
        d.set_paint((3, 3), "#0000ff")
        self.pump(5)
        # A new Level is the working one; the Surface is hidden, at 50%.
        self.assertEqual(self.shown_fill((2, 2)), CELL)
        self.assertEqual(tree.set(SURFACE, "opacity"), "50%")
        self.assertEqual(eye(SURFACE), str(panel.eyes["hidden"]))
        self.assertIn("Caves", tree.item(cave, "text"))
        undo = d.next_undo()

        # Its eye shows it, over the Caves, at 50%; empty hexes are see-through.
        press(SURFACE, "eye")
        self.assertTrue(d.view_of(SURFACE).shown)
        self.assertEqual(eye(SURFACE), str(panel.eyes["shown"]))
        self.assertEqual(d.sheet.level, cave, "the eye doesn't pick the row")
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, 0.5))
        self.assertEqual(self.shown_fill((3, 3)), "#0000ff")
        self.assertIs(d.next_undo(), undo, "not an undo step")
        self.assertTrue(app.others_var.get())

        # Drag its % sideways: 1% per few pixels. Click it to type a number.
        step = app.px(layers_panel.SCRUB_PX)
        press(SURFACE, "opacity", dx=-20 * step)
        self.assertEqual(d.view_of(SURFACE).opacity, 30)
        self.assertEqual(tree.set(SURFACE, "opacity"), "30%")
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, 0.7))
        answers = iter(["75", "40"])

        class FakeDialog:
            def __init__(self, *a):
                pass

            def show(self):
                return next(answers)
        real = layers_panel.StringDialog
        layers_panel.StringDialog = FakeDialog
        try:
            press(SURFACE, "opacity")
            self.assertEqual(d.view_of(SURFACE).opacity, 75)
            # The working Level's % is how strongly it draws over the Levels under it.
            press(cave, "opacity")
        finally:
            layers_panel.StringDialog = real
        self.assertEqual(d.view_of(cave).work_opacity, 40)
        self.assertEqual(d.view_of(cave).opacity, 50, "its other opacity is kept apart")
        self.assertEqual(self.shown_fill((3, 3)), blend("#0000ff", CELL, 0.6))
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, 0.25))
        # Its icons fade with it; photos can't be mixed, so they show their average color.
        d.place_icon([(3, 3)], d.palette_icon("p_star"))
        self.pump(5)
        r = app.renderer
        icon = d.cells[(3, 3)].icons[-1]
        fills = {self.canvas.itemcget(i, "fill") for i in r.icon_items[(3, 3)]}
        self.assertIn(_mix(icon.fill, r._base((3, 3)), icon.opacity * 0.4, 0), fills)
        self.assertTrue(r.covered((3, 3)))
        # The working Level's eye can't hide it.
        press(cave, "eye")
        self.assertIn("always drawn", app.status_var.get())
        self.assertEqual(self.shown_fill((3, 3)), blend("#0000ff", CELL, 0.6))

        # G hides the other Levels, then brings them back.
        undo = d.next_undo()
        self.key("g")
        self.assertFalse(d.view_of(SURFACE).shown)
        self.assertFalse(app.others_var.get())
        self.assertEqual(self.shown_fill((2, 2)), CELL)
        self.assertIn("Press again", app.status_var.get())
        self.key("g")
        self.assertTrue(d.view_of(SURFACE).shown)
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, 0.25))
        self.assertIs(d.next_undo(), undo)

        # Showcase draws the same stack, and its bar has "Show other Levels".
        self.mode(self.SHOWCASE)
        bar = app.level_control
        self.assertEqual(str(bar.others.cget("text")), "Show other Levels")
        self.assertTrue(app.others_var.get())
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, 0.25))
        bar.others.invoke()
        self.pump(3)
        self.assertEqual(self.shown_fill((2, 2)), CELL)
        bar.others.invoke()
        self.pump(3)
        self.mode(self.PAINT)
        # Working on the Surface: its own 100%, with the Caves hidden under it.
        tree.selection_set(SURFACE)
        self.pump(5)
        self.assertEqual(self.shown_fill((2, 2)), "#ff0000")
        self.assertEqual(self.shown_fill((3, 3)), CELL)
        self.assertEqual(tree.set(cave, "opacity"), "50%")

    # ------------------------------------------------------------ 7.17
    def test_7_17_air_and_void(self):
        from hexmap.colors import CELL, blend
        from hexmap.photos import AIR, VOID
        from hexmap.legacy_ui.render import AIR_FADE
        from hexmap.sheets import SURFACE
        app = self.app
        HOLE = app.renderer.bg   # Void shows the theme's map background (10.13)
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        # Air and Void open every palette's strip, in Paint and in Annotate.
        for strip in (app.strip, app.annotate_bar.strip):
            self.assertEqual([sw.name for sw in strip.items()[:2]], ["Air", "Void"])
        strip = app.strip
        strip.canvas.xview_moveto(0)
        self.pump(2)
        strip._click(type("E", (), {"x": 2 + strip.s // 2, "y": 4})())
        self.assertEqual((app.current_fill, app.current_link), (AIR, None))
        self.assertEqual(app.tool_var.get(), "paint")
        strip._motion(type("E", (), {"x": 2 + strip.s + 2 + strip.s // 2, "y": 4})())
        self.assertIn("Void", app.status_var.get())
        self.pump(3)
        # Painting with Air: on a map with one Level it shows nothing, like Void.
        self.click((2, 2))
        self.assertEqual(d.cells[(2, 2)].paint, AIR)
        self.assertIsNone(d.cells[(2, 2)].swatch)
        self.assertEqual(self.shown_fill((2, 2)), HOLE)
        d.set_paint((3, 2), VOID)
        self.pump(3)
        self.assertEqual(self.shown_fill((3, 2)), HOLE)
        # Shift+wheel steps through them too: back from the palette's first swatch.
        pal = d.palette(d.active_palette)
        app.set_fill(pal.swatches[0].fill, (pal.id, pal.swatches[0].id))
        app.step_swatch(-1)
        self.assertEqual((app.current_fill, app.current_link), (VOID, None))
        app.step_swatch(-1)
        self.assertEqual(app.current_fill, AIR)

        # Below the Surface, the Caves; deeper still, the Deep.
        cave = d.add_level("Caves", 1)
        d.set_paint((2, 2), "#ff0000")
        d.set_paint((4, 2), AIR)
        deep = d.add_level("Deep", 2)
        d.set_paint((4, 2), "#00ff00")
        d.set_paint((3, 2), "#0000ff")
        d.show_level(SURFACE)
        self.pump(5)
        # The Caves are hidden: air still shows them, faded like Stage 6's ghost; where
        # they are air too, it looks further down; a blank hex below stays blank.
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, AIR_FADE))
        d.set_paint((4, 2), AIR)
        self.pump(3)
        self.assertEqual(self.shown_fill((4, 2)), blend("#00ff00", CELL, AIR_FADE))
        d.set_paint((5, 2), AIR)
        self.pump(3)
        self.assertEqual(self.shown_fill((5, 2)), CELL)
        # Shown, the Caves show through air as through an empty hex.
        d.set_level_view(cave, shown=True)
        self.pump(3)
        self.assertEqual(self.shown_fill((2, 2)), blend("#ff0000", CELL, 0.5))
        # Void hides what is under it, shown or not.
        d.set_level_view(deep, shown=True)
        self.pump(3)
        self.assertEqual(self.shown_fill((3, 2)), HOLE)
        # A Level above draws over Void.
        sky = d.add_level("Sky", 0)
        d.set_paint((3, 2), "#ffffff")
        d.show_level(SURFACE)
        d.set_level_view(sky, shown=True)
        self.pump(5)
        self.assertEqual(self.shown_fill((3, 2)), blend("#ffffff", HOLE, 0.5))

        # The status bar, the hover window and Hex details name them.
        app.map_view.hovered = (2, 2)
        app.update_status_left()
        self.assertIn("Air", app.status_var.get())
        lines = app.describe_hex((2, 2))[2]
        self.assertIn("Air (hand paint)", lines)
        self.assertIn("Void (hand paint)", app.describe_hex((3, 2), brief=False)[2])
        app.selection.set_many({(2, 2)}, anchor=(2, 2))
        app.selection_changed()
        self.pump(3)
        self.assertIn("paint    Air", app.details.summary.cget("text"))
        app.selection.clear()
        app.selection_changed()

    # ------------------------------------------------------------ 7.18
    def test_7_18_links_one_way_and_markers(self):
        from hexmap.marks import LINK_MARK
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import app as app_module
        from hexmap.legacy_ui import details
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        S = d.sheet.layer
        app.go_to_hex((1, 1))
        self.pump(5)
        form = app.details

        class Fake:
            answer = None

            def __init__(self, *a, **k):
                pass

            def show(self):
                return Fake.answer
        real_link, real_marker = details.LinkDialog, details.MarkerDialog
        details.LinkDialog = details.MarkerDialog = Fake
        try:
            # A map with one Level: link two of its hexes.
            Fake.answer = ((S, (4, 3)), "both")
            form.link_buttons[0].invoke()
            self.pump(5)
            self.assertEqual(form.link_list.get(0, "end"), ("Portal: Surface (4, 3)",))
            link = d.link_between((S, (1, 1)), (S, (4, 3)))
            self.assertEqual(link.shape, "circle")
            self.assertEqual(form.link_list.itemcget(0, "foreground"), link.color)
            # Both ends draw the marker in its color.
            for h in ((1, 1), (4, 3)):
                fills = {self.canvas.itemcget(i, "fill") for i in app.renderer.icon_items[h]}
                self.assertIn(link.color, fills)
            # Marker... changes it on both ends.
            Fake.answer = {"shape": "star", "color": "#ff00ff"}
            form.link_buttons[2].invoke()
            self.pump(5)
            self.assertEqual(d.link_between((S, (4, 3)), (S, (1, 1))).shape, "star")
            self.assertEqual(d.link_between((S, (4, 3)), (S, (1, 1))).color, "#ff00ff")
        finally:
            details.LinkDialog, details.MarkerDialog = real_link, real_marker

        # A one-way link from (2, 4) to (1, 1): (1, 1) lists it as incoming, with no Go.
        d.add_link((S, (2, 4)), (S, (1, 1)), one_way=True)
        app.go_to_hex((1, 1))
        self.pump(5)
        lines = form.link_list.get(0, "end")
        self.assertEqual(lines[1], "Portal from Surface (2, 4)")
        form.link_list.selection_clear(0, "end")
        form.link_list.selection_set(1)
        form._sync_link_buttons()
        self.assertTrue(form.link_buttons[1].instate(["disabled"]), "no Go")
        form._follow_link()
        self.assertIn("can't be used", app.status_var.get())
        self.assertEqual(app.selection.hexes, {(1, 1)})
        # The hover window: the incoming line isn't clickable; the Showcase card lists it.
        x, y = self.xy((1, 1))
        self.canvas.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        card = app.map_view.hover_card
        self.assertEqual([end for _item, end in card._links], [(S, (4, 3))])
        # (11.06: in the Portals fold.)
        self.assertIn("Portal from Surface (2, 4)", card.section_text("portals"))
        self.assertIn("Portal from Surface (2, 4)", app.describe_hex((1, 1), brief=False)[2])
        self.assertIn("Portal (one-way): Surface (1, 1)", app.describe_hex((2, 4))[2])
        # Its marker is hollow at (1, 1): dark inside a rim of its color.
        color = d.link_between((S, (1, 1)), (S, (2, 4))).color
        outlines = {self.canvas.itemcget(i, "outline") for i in app.renderer.icon_items[(1, 1)]
                    if self.canvas.type(i) == "polygon"}
        self.assertIn(color, outlines)

        # The default marker for new links lives in the settings.
        real = app_module.MarkerDialog
        app_module.MarkerDialog = Fake
        Fake.answer = {"shape": "diamond", "color": "#00ff00", "random": False}
        try:
            form.default_marker_btn.invoke()
        finally:
            app_module.MarkerDialog = real
        self.assertEqual(app.settings.get("link_marker")["shape"], "diamond")
        cave = d.add_level("Caves", 1)
        d.show_level(SURFACE)
        d.add_link((S, (5, 5)), ((cave, 0), (5, 5)))
        self.assertEqual(d.link_between((S, (5, 5)), ((cave, 0), (5, 5))).color, "#00ff00")
        # A link from before 7.18 keeps Stage 6's yellow ring.
        d.add_link((S, (6, 1)), (S, (6, 2)), marker=(None, None))
        self.pump(3)
        rings = [i for i in app.renderer.icon_items[(6, 1)] if self.canvas.type(i) == "oval"]
        self.assertEqual(self.canvas.itemcget(rings[0], "outline"), LINK_MARK)
        app.settings.set("link_marker", None)
        d.link_marker = {"shape": "circle", "color": "#4fc3f7", "random": True}

    # ------------------------------------------------------------ 7.19
    def test_7_19_link_dialog(self):
        from hexmap.model import LINK_BOTH, LINK_IN
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import details, link_dialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        S = d.sheet.layer
        d.set_paint((3, 3), "#ff0000")
        cave = d.add_level("Caves", 1)
        d.set_paint((2, 2), "#00ff00")
        d.show_level(SURFACE)
        app.settings.set("link_dialog_advanced", False)
        self.pump(3)
        win = link_dialog.LinkDialog(self.root, app, (1, 1))
        win.deiconify()
        self.pump(5)
        try:
            # Every Level, this one included; the Level below is suggested, with the
            # same hex chosen.
            self.assertEqual(list(win.level_cb.cget("values")), ["Surface", "Caves"])
            self.assertEqual(win._level(), cave)
            self.assertEqual(win.chosen, (1, 1))
            m = win.map
            c = m.canvas
            self.assertEqual(len(c.find_withtag("hex")), len(d.grid_order))
            fills = {c.itemcget(i, "fill") for i in c.find_withtag("hex")}
            self.assertIn("#00ff00", fills, "the Caves' colors")
            self.assertNotIn("#ff0000", fills)
            # Click a hex to choose it; a drag moves the map instead.
            x, y = (int(v) for v in m.center((4, 3)))
            c.event_generate("<ButtonPress-1>", x=x, y=y)
            c.event_generate("<ButtonRelease-1>", x=x, y=y)
            self.pump(2)
            self.assertEqual(win.chosen, (4, 3))
            self.assertIn("Caves (4, 3)", str(win.chosen_label.cget("text")))
            before = list(m.origin)
            c.event_generate("<ButtonPress-1>", x=x, y=y)
            c.event_generate("<B1-Motion>", x=x + 30, y=y + 10, state=0x100)
            c.event_generate("<ButtonRelease-1>", x=x + 30, y=y + 10)
            self.pump(2)
            self.assertEqual(win.chosen, (4, 3))
            self.assertEqual((m.origin[0] - before[0], m.origin[1] - before[1]), (30, 10))
            size = m.size
            m.zoom(2, 50, 50)
            self.assertGreater(m.size, size)
            self.assertEqual(m.hex_at(*m.center((4, 3))), (4, 3), "clicks still find hexes")
            # This Level: no hex chosen at first, and the hex itself can't be chosen.
            win.level_cb.current(0)
            win._level_changed()
            self.assertIsNone(win.chosen)
            fills = {c.itemcget(i, "fill") for i in c.find_withtag("hex")}
            self.assertIn("#ff0000", fills)
            win._choose((1, 1))
            win.ok()
            self.assertIn("can't lead from a hex to itself", str(win.error.cget("text")))
            # One way, from the chosen hex to this one.
            win._choose((5, 4))
            win.one_way_var.set(True)
            win._sync_ways()
            win.way_var.set(LINK_IN)
            win.ok()
            self.assertEqual(win.result, ((S, (5, 4)), LINK_IN))
        finally:
            if win.winfo_exists():
                win.destroy()

        # The advanced view: one box, in the View section's coordinates; remembered.
        app.coord_mode_var.set("Offset")
        win = link_dialog.LinkDialog(self.root, app, (1, 1))
        try:
            win.advanced_var.set(True)
            win._toggle_view()
            self.assertTrue(app.settings.get("link_dialog_advanced"))
            self.assertEqual(win.coords_var.get(), "1, 1")   # offset of axial (1, 1)
            win.coords_var.set("3, 2")
            win.ok()
            self.assertEqual(win.result, (((cave, 0), (2, 2)), LINK_BOTH))
        finally:
            if win.winfo_exists():
                win.destroy()
        parse = link_dialog.parse_coords
        self.assertEqual(parse("3, -1", "Axial", True), ((3, -1), None))
        self.assertEqual(parse("(3 -1 -2)", "Cube", True), ((3, -1), None))
        self.assertIn("add up to 0", parse("3, 1, 1", "Cube", True)[1])
        self.assertIn("whole numbers", parse("x", "Axial", True)[1])
        app.coord_mode_var.set("Axial")
        app.settings.set("link_dialog_advanced", False)

        # Opened from Hex details: the main map holds still until it closes, and a
        # link "from the chosen one to this hex" starts at the far end.
        mv = app.map_view
        seen, opened = [], []

        class Recorded(link_dialog.LinkDialog):
            def __init__(self, *a):
                super().__init__(*a)
                opened.append(self)

        def check_and_close():
            seen.append(mv.frozen)
            mv.redraw()   # wanted meanwhile: it waits
            opened[0].result = (((cave, 0), (2, 2)), LINK_IN)
            opened[0].close()
        real_redraw = mv.renderer.redraw
        app.go_to_hex((1, 1))
        self.pump(3)
        mv.renderer.redraw = lambda: seen.append("redraw")
        details.LinkDialog = Recorded
        try:
            self.root.after(300, check_and_close)
            app.details.link_buttons[0].invoke()
        finally:
            details.LinkDialog = link_dialog.LinkDialog
            mv.renderer.redraw = real_redraw
        self.pump(5)
        self.assertEqual(seen, [True, "redraw"], "frozen while open; one redraw after")
        self.assertFalse(mv.frozen)
        self.assertEqual(d.link_between(((cave, 0), (2, 2)), (S, (1, 1))).way, "out")
        self.assertEqual(app.details.link_list.get(0, "end"), ("Portal from Caves (2, 2)",))
        mv.redraw()

    # ------------------------------------------------------------ 7.20
    def test_7_20_scales_grow_both_ways(self):
        from hexmap.sheets import SURFACE
        from hexmap.legacy_ui import scales_panel   # its own section since 10.11
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 10))
        for t, sec in app.sections.items():   # only the Scales section open (10.11)
            if sec.collapsed != (t != "Scales"):
                sec.toggle()
        self.wait(0.2)
        panel = app.scales_panel
        tree = panel.scale_tree
        # One Scale to start: no breadcrumb, nothing to remove.
        self.assertEqual([tree.item(i, "text") for i in tree.get_children()], ["Base"])
        self.assertFalse(app.crumbs.shown)
        buttons = {b.cget("text"): b for b in panel.scale_buttons}
        self.assertTrue(buttons["Remove largest"].instate(["disabled"]))
        self.assertTrue(buttons["Remove smallest"].instate(["disabled"]))
        d.set_paint((5, 5), "#ff0000")

        asked = []

        class FakeDialog:
            def __init__(self, parent, px, title, prompt, name, across, size, fit):
                asked.append((prompt, name, across))

            def show(self):
                return asked[-1][1], 4, "one"
        real = scales_panel.ScaleDialog
        scales_panel.ScaleDialog = FakeDialog
        try:
            buttons["Add larger"].invoke()
        finally:
            scales_panel.ScaleDialog = real
        self.pump(5)
        self.assertEqual(asked[0][:2], ("A Scale above Base, with bigger hexes:", "Region"))
        self.assertEqual([tree.item(i, "text") for i in tree.get_children()],
                         ["Region", "Base    4 across    (base)"])
        self.assertEqual(d.sheet.key, (SURFACE, 0), "the view stays on the base")
        self.assertTrue(app.crumbs.shown)
        self.assertIn("Scale: Base", app.status_right_var.get())
        self.assertTrue(buttons["Remove largest"].instate(["!disabled"]))
        # Pick the larger Scale in the list: shown whole, with the selected hex's big hex.
        app.go_to_hex((5, 5))
        self.pump(3)
        tree.selection_set("-1")
        self.pump(5)
        big = d.owner(0, (5, 5))
        self.assertEqual(d.sheet.key, (SURFACE, -1))
        self.assertEqual(set(app.renderer.cell_items), d.grid_set)
        self.assertEqual(app.selection.hexes, {big})
        self.assertFalse(app.crumbs.shown, "the top Scale looks as before")
        self.key("b")
        self.assertIn("Already on the top Scale", app.status_var.get())
        # Alt+click a big hex: the base, whole, with the view on that hex's small hexes.
        app.dive_at(big)
        self.pump(5)
        self.assertEqual(d.sheet.key, (SURFACE, 0))
        self.assertEqual(set(app.renderer.cell_items), d.grid_set)
        mv = app.map_view
        for h in d.small_hexes(-1, big):
            if h in d.grid_set:
                x, y = mv.view.center(h)
                self.assertTrue(0 <= x <= self.canvas.winfo_width())
                self.assertTrue(0 <= y <= self.canvas.winfo_height())
        self.assertEqual(self.shown_fill((5, 5)), "#ff0000")
        labels = [w.cget("text") for w in app.crumbs.trail.winfo_children()
                  if w.cget("text") != ">"]
        self.assertEqual(labels, ["Region", "Base"])
        # Paint the big hex: blank Base hexes in it follow it; (5, 5) keeps its red.
        tree.selection_set("-1")
        self.pump(5)
        d.set_paint(big, "#00ff00")
        tree.selection_set("0")
        self.pump(5)
        other = next(h for h in d.small_hexes(-1, big) if h in d.grid_set and h != (5, 5))
        self.assertEqual(self.shown_fill(other), "#00ff00")
        self.assertEqual(self.shown_fill((5, 5)), "#ff0000")
        # Remove the larger Scale (it has hexes, so it asks); Undo brings it back.
        real = scales_panel.messagebox.askyesno
        scales_panel.messagebox.askyesno = lambda *a, **k: True
        try:
            buttons["Remove largest"].invoke()
        finally:
            scales_panel.messagebox.askyesno = real
        self.pump(5)
        self.assertEqual([sc.name for sc in d.scales], ["Base"])
        self.assertFalse(app.crumbs.shown)
        app.undo()
        self.pump(5)
        self.assertEqual([sc.name for sc in d.scales], ["Region", "Base"])

    # ------------------------------------------------------------ 7.21
    def test_7_21_shared_rows(self):
        from hexmap.sheets import FIT_ONE, FIT_SHARED, SURFACE
        from hexmap.legacy_ui import scales_panel   # its own section since 10.11
        from hexmap.legacy_ui.dialogs import ScaleDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 10))
        app.settings.set("scale_fit", FIT_ONE)
        # The dialog: shared rows turn an even size into the next odd one.
        dlg = ScaleDialog(self.root, app.px, "New scale", "Prompt", "Kingdom", 4, "Size",
                          FIT_ONE)
        dlg.fit_var.set(FIT_SHARED)
        dlg._fit_changed()
        self.assertEqual(dlg.across_var.get(), "5")
        dlg.ok()
        self.assertEqual(dlg.result, ("Kingdom", 5, FIT_SHARED))
        for t, sec in app.sections.items():   # only the Scales section open (10.11)
            if sec.collapsed != (t != "Scales"):
                sec.toggle()
        self.wait(0.2)
        panel = app.scales_panel
        buttons = {b.cget("text"): b for b in panel.scale_buttons}
        asked = []

        class FakeDialog:
            def __init__(self, parent, px, title, prompt, name, across, size, fit):
                asked.append(fit)

            def show(self):
                return "Kingdom", 5, FIT_SHARED
        real = scales_panel.ScaleDialog
        scales_panel.ScaleDialog = FakeDialog
        try:
            buttons["Add larger"].invoke()
        finally:
            scales_panel.ScaleDialog = real
        self.pump(5)
        self.assertEqual(asked, [FIT_ONE], "the fit chosen last, One owner at first")
        self.assertEqual(app.settings.get("scale_fit"), FIT_SHARED, "remembered")
        tree = panel.scale_tree
        self.assertEqual([tree.item(i, "text") for i in tree.get_children()],
                         ["Kingdom", "Base    5 across, shared rows    (base)"])
        # Two Kingdom hexes painted differently: the hexes they share are drawn split.
        middle = next(h for h in d.grid_order if len(d.owners_on_map(0, h)) == 2)
        b1, b2 = d.owners_on_map(0, middle)
        tree.selection_set("-1")
        self.pump(5)
        self.assertFalse(app.map_view.view.pointy, "the Kingdom is turned 30 degrees")
        d.set_paint(b1, "#ff0000")
        d.set_paint(b2, "#0000ff")
        tree.selection_set("0")
        self.pump(5)
        self.assertTrue(app.map_view.view.pointy)
        items = app.renderer.wedge_items.get(middle)
        self.assertEqual(len(items), 2)
        fills = sorted(self.canvas.itemcget(i, "fill") for i in items)
        self.assertEqual(fills, ["#0000ff", "#ff0000"])
        # Painting the hex makes it one hex again; Undo splits it again.
        d.set_paint(middle, "#00ff00")
        self.pump(3)
        self.assertNotIn(middle, app.renderer.wedge_items)
        app.undo()
        self.pump(3)
        self.assertEqual(len(app.renderer.wedge_items.get(middle, ())), 2)
        # Pointing at it says it is shared.
        app.clear_flash()
        app.map_view.hovered = middle
        app.update_status_left()
        self.assertIn("Shared by 2 Kingdom hexes", app.status_var.get())
        app.map_view.hovered = None
        self.assertEqual(d.sheet.key, (SURFACE, 0))

    # ------------------------------------------------------------ 7.22
    def test_7_22_diving_hides_the_big_hexes_around(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 10))
        for t, sec in app.sections.items():   # only the Scales section open (10.11)
            if sec.collapsed != (t != "Scales"):
                sec.toggle()
        self.wait(0.2)
        d.add_scale("Street", 5)
        self.pump(3)
        app.dive_at((5, 5))
        self.pump(5)
        r, mv = app.renderer, app.map_view
        self.assertEqual(set(r.cell_items), set(d.focus_hexes()), "only the big hex")
        self.assertNotIn("dimmed", app.status_var.get())
        # The view fits the big hex without the wider margin: it fills the map's width or
        # its height.
        xs = [mv.view.center(h)[0] for h in d.focus_hexes()]
        ys = [mv.view.center(h)[1] for h in d.focus_hexes()]
        filled = max((max(xs) - min(xs)) / mv._open_width(),
                     (max(ys) - min(ys)) / self.canvas.winfo_height())
        self.assertGreater(filled, 0.6)   # 0.4 or so with the wider margin
        # The advanced option, in a fold under the Scales that starts closed (in the
        # Scales section since 10.11).
        panel = app.scales_panel
        self.assertEqual(panel.adv_head.cget("text"), "Advanced")
        self.assertFalse(panel.adv_body.winfo_ismapped())
        panel.toggle_advanced()
        self.pump(2)
        self.assertTrue(panel.adv_body.winfo_ismapped())
        panel.around_var.set(True)
        panel._around_changed()
        self.pump(5)
        self.assertTrue(app.settings.get("show_around"))
        self.assertEqual(panel.adv_head.cget("text"), "Advanced", "just that (10.11)")
        self.assertEqual(set(r.cell_items), d.grid_set, "Stage 6's view: the six around too")
        self.assertTrue(r.around)
        panel.around_var.set(False)
        panel._around_changed()
        panel.toggle_advanced()
        self.pump(5)
        self.assertFalse(app.settings.get("show_around"))
        self.assertEqual(set(r.cell_items), set(d.focus_hexes()))

    # ------------------------------------------------------------ 7.23
    def test_7_23_elevation(self):
        from hexmap.colors import CELL
        from hexmap.legacy_ui import rules_window
        from hexmap.legacy_ui.dialogs import TagDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        # The tag editor says what a tag's elevation comes to.
        # A plain child of water (warm ocean until 11.01; 9.10 gave deep water its own 0).
        lagoon = d.create_tag("lagoon", parent="t_ocean")
        dlg = TagDialog(self.root, app, tag_id=lagoon)
        self.pump(2)
        self.assertEqual(dlg.elevation_var.get(), "")
        self.assertIn("Comes to 0, from the parent.", dlg.elevation_note.cget("text"))
        dlg.advanced_var.set(True)
        dlg.elevation_var.set("-2")
        dlg._sync_advanced()
        self.assertIn("Comes to -2.", dlg.elevation_note.cget("text"))
        dlg.elevation_var.set("deep")
        self.assertIn("whole number", dlg.elevation_note.cget("text"))
        dlg.elevation_var.set("-2")
        dlg.ok()
        self.assertEqual(dlg.result["elevation"], -2)
        hills = TagDialog(self.root, app, tag_id="t_hills")
        self.pump(2)
        self.assertEqual(hills.elevation_var.get(), "1")
        hills.cancel()
        # A rule from the builder: elevation is at least 1.
        d.assign_tag([(1, 1)], "t_hills")
        d.assign_tag([(2, 1)], "t_mountain")
        d.assign_tag([(3, 1)], "t_village")   # no elevation (9.10 gave forest 0)
        d.seal_history()
        app.open_rules_editor()
        self.pump(5)
        rw = app.rules_window

        def rows():
            return rw.cond_frame.winfo_children()[0].winfo_children()[1:-1]

        def choose(box, value):
            box.set(value)
            box.event_generate("<<ComboboxSelected>>")
            self.pump(5)
        rw.new_rule()
        self.pump(5)
        choose(rows()[0].winfo_children()[0], "Elevation")
        r0 = rows()[0].winfo_children()
        choose(r0[1], "is at least")
        r0 = rows()[0].winfo_children()
        r0[2].delete(0, "end")
        r0[2].insert(0, "1")
        choose(rw.then_cb, "hazardous")
        self.wait(0.4)
        self.assertEqual(sorted(h for h, tags in d.auto.items() if "t_hazardous" in tags),
                         [(1, 1), (2, 1)])
        ask = rules_window.messagebox.askyesnocancel
        rules_window.messagebox.askyesnocancel = lambda *a, **k: True
        try:
            rw.close()
        finally:
            rules_window.messagebox.askyesnocancel = ask
        self.pump(5)
        # View > Elevation Shading (drop shadows since 11.12): colors stay true; the hills
        # beside the mountain get a band from above, the hex without elevation none.
        r = app.renderer
        light = app.settings.get("shadow_light")
        app.settings.set("shadow_light", "above")
        app.elevation_var.set(True)
        app._on_elevation_shading()
        self.pump(5)

        def fill(h):
            return self.canvas.itemcget(r.cell_items[h], "fill")
        self.assertEqual(fill((1, 1)), CELL)
        self.assertEqual(fill((2, 1)), CELL)
        self.assertIn((1, 1), r.shadow_items)
        self.assertNotIn((2, 1), r.shadow_items)
        self.assertNotIn((3, 1), r.shadow_items)
        app.elevation_var.set(False)
        app._on_elevation_shading()
        self.pump(5)
        self.assertEqual(r.shadow_items, {})
        self.assertEqual(fill((2, 1)), CELL)
        app.settings.set("shadow_light", light)
        app.elevation_var.set(True)
        app._on_elevation_shading()

    # ------------------------------------------------------------ 7.24
    def test_7_24_export_dialog(self):
        from hexmap.export_area import image_size
        from hexmap.legacy_ui import app as app_module
        from hexmap.legacy_ui.export_dialog import DEFAULTS, ExportDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        d.set_paint((3, 3), "#ff0000")
        self.pump(3)
        # The dialog: the size in pixels, and nothing over the limit.
        dlg = ExportDialog(self.root, app, dict(DEFAULTS), app.visible_area(),
                           app._export_what(), False)
        self.pump(2)
        w, h = image_size(d, 30)
        self.assertEqual(dlg.size_line.cget("text"), f"The image will be {w:,} × {h:,} pixels.")
        self.assertTrue(dlg.quality.instate(["disabled"]), "quality is for JPEG")
        dlg.vars["format"].set("jpeg")
        dlg._update()
        self.assertTrue(dlg.quality.instate(["!disabled"]))
        dlg.vars["size_by"].set("width")
        dlg.vars["width_px"].set(20000)
        dlg._update()
        self.assertIn("more than the 10 million", dlg.size_line.cget("text"))
        self.assertTrue(dlg.export_button.instate(["disabled"]))
        dlg.vars["width_px"].set(1000)
        dlg._update()
        self.assertTrue(dlg.export_button.instate(["!disabled"]))
        dlg.shading_var.set(True)
        dlg.ok()
        self.assertEqual((dlg.result["format"], dlg.result["size_by"], dlg.result["shading"]),
                         ("jpeg", "width", True))
        self.assertEqual(app._export_what(), "Exports the Base Scale, whole.")
        # Ctrl+E: the dialog's choices are remembered, then the file is written.
        path = os.path.join(TMP, "export.png")
        # 11.05 added Routes from other Levels and Portals from other Levels.
        answers = dict(DEFAULTS, levels="shown", shading=False, other_routes=True,
                       other_portals=True)

        class FakeDialog:
            def __init__(self, parent, app, choices, clip, what, shading, others=None):
                answers["asked"] = choices

            def show(self):
                return {k: v for k, v in answers.items() if k != "asked"}
        real_dialog, real_save = app_module.ExportDialog, app_module.filedialog.asksaveasfilename
        real_info, real_ask = app_module.messagebox.showinfo, app_module.messagebox.askyesno
        app_module.ExportDialog = FakeDialog
        app_module.filedialog.asksaveasfilename = lambda **k: path
        app_module.messagebox.showinfo = lambda *a, **k: None
        app_module.messagebox.askyesno = lambda *a, **k: False   # without Pillow: no install
        try:
            app.export_image()   # Ctrl+E
            self.pump(3)
            self._export_checks(app, d, path, dict(DEFAULTS))
        finally:
            app_module.ExportDialog = real_dialog
            app_module.filedialog.asksaveasfilename = real_save
            app_module.messagebox.showinfo, app_module.messagebox.askyesno = real_info, real_ask

    def _export_checks(self, app, d, path, defaults):
        """The rest of test_7_24, with the save and info boxes answered."""
        from hexmap import deps
        saved = app.settings.get("export")
        self.assertEqual(saved["levels"], "shown")
        self.assertNotIn("shading", saved, "shading follows the View menu")
        if not deps.pillow_available():
            return
        from PIL import Image
        from hexmap.hexmath import grid_bounds, hex_to_pixel
        self.assertTrue(os.path.exists(path))
        # "As shown" mixes the other Levels in: a Level above at 50% over the red hex.
        from hexmap.sheets import SURFACE
        sky = d.add_level("Sky", 0)
        d.set_paint((3, 3), "#0000ff")
        d.show_level(SURFACE)
        d.set_level_view(sky, shown=True)
        self.pump(5)
        app._export_png(path, dict(defaults, shading=False))
        with Image.open(path) as f:
            img = f.convert("RGB")
        bx0, by0, _x1, _y1 = grid_bounds(d.view_order, 1.0, True)
        x, y = hex_to_pixel(3, 3, 30, True)
        got = "#%02x%02x%02x" % img.getpixel((int(x - bx0 * 30 + 24), int(y - by0 * 30 + 24)))
        self.assertEqual(got, app.renderer.stack_color((3, 3), "#ff0000"))
        self.assertNotEqual(got, "#ff0000")
        app._export_png(path, dict(defaults, levels="this", shading=False))
        with Image.open(path) as f:
            img = f.convert("RGB")
        self.assertEqual(img.getpixel((int(x - bx0 * 30 + 24), int(y - by0 * 30 + 24))),
                         (255, 0, 0))

    # ------------------------------------------------------------ 7.25
    def test_7_25_floating_panels(self):
        from hexmap.legacy_ui.floating import MARGIN, Floater, Spot
        app = self.app
        px = app.px
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 8))
        d.add_level("Caves", 1)
        col, bar = app.column, app.level_control
        finder, card, form = col.find_float, col.card_float, col.details_float
        # Showcase stays clean: only what the user opens shows (the bar names the Levels).
        self.mode(self.SHOWCASE)
        self.assertFalse(finder.visible or card.visible or form.visible)
        self.assertTrue(bar.float.visible)
        self.click((3, 3))
        app.focus_find()
        self.pump(5)
        self.assertTrue(card.visible and finder.visible)
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        m = px(MARGIN)
        self.assertEqual(round(finder.rect[2]), cw - m, "the Find bar starts at the top right")
        self.assertGreater(card.rect[1], finder.rect[3], "the card stands below it")

        class Press:
            def __init__(self, x, y):
                self.x_root, self.y_root = x, y
        # Drag the Find bar by its header: the card goes back up to the top.
        finder._press(Press(500, 50))
        finder._motion(Press(200, 250))
        finder._release(Press(200, 250))
        self.pump(3)
        self.assertEqual(round(finder.rect[0]), cw - m - px(370) - 300)
        self.assertEqual(round(card.rect[1]), m)
        saved = app.settings.get("floating")["find"]
        self.assertEqual((saved["side"], saved["anchor"]), ("right", "top"))
        # It stays inside the map, and its place comes back next time.
        finder.move_to(-500, 5000)
        finder.save()
        self.assertEqual((round(finder.rect[0]), round(finder.rect[3])), (0, ch))
        again = Floater(app, "find", "Find")
        self.assertEqual(again.spot, finder.spot)
        again.frame.destroy()
        # The Level and Scale bar drags by the grip at its left.
        bar.float.move_to(10, 10)
        bar.float.save()
        self.assertEqual(app.settings.get("floating")["levels"]["anchor"], "top")
        self.assertEqual((round(bar.float.rect[0]), round(bar.float.rect[1])), (10, 10))
        # Annotate: the details panel reaches down the map, and Fit keeps clear of it
        # while it is in the right half.
        self.mode(self.ANNOTATE)
        app.set_annotate_details(True)
        self.pump(5)
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()   # not full screen
        self.assertTrue(form.visible)
        self.assertEqual(round(form.rect[3]), ch - m)
        self.assertEqual(app.map_view.cover_right, round(cw - form.rect[0]))
        form.move_to(20, 100)
        self.assertEqual((round(form.rect[0]), round(form.rect[1])), (20, 100))
        self.assertEqual(round(form.rect[3]), ch - m)
        self.assertEqual(app.map_view.cover_right, 0)
        # The hover window shares the places: it keeps to its nearer side too.
        hover = app.map_view.hover_card
        x0, y0, x1, y1 = hover._rect
        hover.drag_start(x0 + 5, y0 + 5)
        hover.drag_to(cw - 10, y0 + 5)
        hover.drag_end()
        self.assertEqual(hover.position()["side"], "right")
        # Back to the default places for the tests that follow.
        app.settings.set("floating", {})
        for f in (finder, card, form, bar.float):
            f.spot = None
        hover.spot = Spot(px(12), px(12), "left", "bottom")
        col.close_find()
        app.set_annotate_details(False)
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 7.26
    def test_7_26_reorder_sections(self):
        app = self.app
        self.fresh_map()
        self.assertEqual(app.section_order[0], "Layers")
        start = list(app.section_order)
        find, layers = app.sections["Find"], app.sections["Layers"]
        drag = app.section_drag

        class Ev:
            def __init__(self, w, dy=0):
                self.x_root = w.winfo_rootx() + 5
                self.y_root = w.winfo_rooty() + 3 + dy
        # A click on a header folds the section...
        was = find.collapsed
        find._press(Ev(find.label))
        find._release(Ev(find.label))
        self.assertNotEqual(find.collapsed, was)
        find.toggle()
        # ...and a drag moves it instead: Find goes above Layers.
        here, there = Ev(find.label), Ev(layers.frame, -2)
        find._press(here)
        drag._on_press(here)
        drag._on_motion(there)
        self.pump(2)
        self.assertTrue(drag.line.winfo_ismapped(), "a line shows where it lands")
        drag._on_release(there)
        find._release(there)
        self.pump(3)
        self.assertEqual(find.collapsed, was, "a drag doesn't fold it")
        self.assertEqual(app.section_order[:2], ["Find", "Layers"])
        self.assertEqual(app.left.inner.pack_slaves()[:2], [find.frame, layers.frame])
        self.assertEqual(app.settings.get("section_order"), app.section_order)
        # The wheel over a section scrolls the panel (its widgets are made elsewhere).
        self.assertTrue(app.left.body._wheel_target(Ev(layers.label)))
        app.move_section("Find", len(start) - 1)
        self.assertEqual(app.section_order, start)
        app.settings.set("section_order", [])

    # ------------------------------------------------------------ 7.27
    def test_7_27_stash(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        d.add_level("Caves", 1)
        st = app.stash
        grid = app.sections["Grid"]
        folded, before = grid.collapsed, app.docked_sections()
        # A section: hidden, with a button at the top of the left panel...
        st.stash("section:Grid")
        self.pump(3)
        self.assertNotIn("Grid", app.docked_sections())
        self.assertIs(st.buttons["section:Grid"].master, st.row)
        self.assertTrue(st.row.winfo_ismapped())
        self.assertEqual(app.settings.get("stashed"), ["section:Grid"])
        # ...down the strip while the panel is folded away...
        app.left.toggle()
        self.pump(3)
        self.assertIs(st.buttons["section:Grid"].master, st.column)
        app.left.toggle()
        self.pump(3)
        # ...and back exactly as it was, in its place.
        st.buttons["section:Grid"].command()
        self.pump(3)
        self.assertEqual((app.docked_sections(), grid.collapsed), (before, folded))
        self.assertFalse(st.row.winfo_ismapped())
        # Hex details goes in Paint (the right panel) and Annotate (its floating panel).
        st.stash("details")
        self.pump(3)
        self.assertFalse(app.right.winfo_ismapped())
        self.mode(self.ANNOTATE)
        app.annotate_details_var.set(True)
        app.column.relayout()
        self.assertFalse(app.column.details_float.visible)
        app.level_control.float.stash_button.command()
        self.pump(3)
        self.assertFalse(app.level_control.visible)
        self.assertEqual(list(st.buttons), ["details", "levels"])
        self.assertTrue(st.tray.visible, "Annotate keeps the buttons in a tray over the map")
        # A stashed Find bar comes back with Ctrl+F.
        app.focus_find()
        app.column.find_float.stash_button.command()
        self.assertFalse(app.column.find_float.visible)
        app.focus_find()
        self.pump(3)
        self.assertTrue(app.column.find_float.visible)
        app.column.close_find()
        # Showcase shows only its own panels' buttons.
        self.mode(self.SHOWCASE)
        self.assertEqual(list(st.buttons), ["levels"])
        # The hover window's header has a stash button too.
        x0, y0, x1, y1 = app.map_view.hover_card._stash_rect
        x, y = int((x0 + x1) / 2), int((y0 + y1) / 2)
        self.canvas.event_generate("<ButtonPress-1>", x=x, y=y)
        self.canvas.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.pump(3)
        self.assertTrue(st.is_stashed("hover"))
        self.assertFalse(app.hover_visible_var.get())
        self.assertEqual(list(st.buttons), ["levels", "hover"])
        st.buttons["hover"].command()
        self.assertTrue(app.hover_visible_var.get())
        # Back to nothing stashed.
        self.mode(self.PAINT)
        for key in list(st.stashed):
            st.unstash(key)
        self.pump(3)
        self.assertTrue(app.right.winfo_ismapped())
        self.assertEqual(app.settings.get("stashed"), [])
        app.annotate_details_var.set(False)

    # ------------------------------------------------------------ 7.28
    def test_7_28_pop_outs(self):
        from hexmap.legacy_ui.popout import FLOAT, WINDOW
        app = self.app
        self.fresh_map()
        grid, pop = app.sections["Grid"], app.popouts["section:Grid"]
        if not grid.collapsed:
            grid.toggle()
        before = app.docked_sections()
        # Out of the panel, floating over the map: its body shows though it was folded.
        pop.pop()
        self.pump(5)
        self.assertEqual(pop.kind, FLOAT)
        self.assertNotIn("Grid", app.docked_sections())
        self.assertTrue(grid.frame.winfo_ismapped() and grid.body.winfo_ismapped())
        self.assertFalse(grid.header.winfo_ismapped(), "the pop-out's header replaces it")
        self.assertGreaterEqual(grid.frame.winfo_width(), app.left.inner.winfo_reqwidth())
        self.assertFalse(app.left.body._wheel_target(_At(grid.body)), "it isn't the panel's")
        # Dragged, sized, remembered.
        f = pop.floater
        f.move_to(60, 120)
        f.resize(300, 200)
        f.save()
        self.pump(3)
        self.assertEqual((round(f.rect[0]), round(f.rect[1])), (60, 120))
        self.assertEqual((f.size, grid.frame.winfo_width()), ((300, 200), 300))
        saved = app.settings.get("floating")["popout:section:Grid"]
        self.assertEqual((saved["w"], saved["h"]), (300, 200))
        self.assertEqual(app.settings.get("popouts")["section:Grid"]["kind"], FLOAT)
        # A separate window, and back to floating where it was.
        pop.toggle_kind()
        self.pump(5)
        self.assertEqual(pop.kind, WINDOW)
        self.assertEqual(str(grid.frame.winfo_toplevel()), str(grid.frame))
        self.assertIn("x", app.settings.get("popouts")["section:Grid"]["geometry"])
        pop.toggle_kind()
        self.pump(5)
        self.assertEqual((pop.kind, round(f.rect[0]), round(f.rect[1])), (FLOAT, 60, 120))
        self.assertIs(grid.frame.winfo_toplevel(), self.root)
        # Stashed while out, it goes back into the panel, and unstashing puts it there
        # (10.11: until then it came back out, floating). Annotate hides a pop-out,
        # Paint shows it again.
        app.stash.stash("section:Grid")
        self.pump(3)
        self.assertFalse(f.visible)
        self.assertIsNone(pop.kind)
        self.assertNotIn("section:Grid", app.settings.get("popouts"))
        app.stash.unstash("section:Grid")
        self.pump(3)
        self.assertFalse(f.visible)
        self.assertEqual(app.docked_sections(), before)
        pop.pop()
        self.pump(5)
        self.assertTrue(f.visible)
        self.mode(self.ANNOTATE)
        self.assertFalse(f.visible)
        self.mode(self.PAINT)
        self.assertTrue(f.visible)
        # Closing puts it back in its place, folded as it was.
        pop.close()
        self.pump(5)
        self.assertEqual((app.docked_sections(), grid.collapsed), (before, True))
        self.assertTrue(grid.header.winfo_ismapped())
        self.assertNotIn("section:Grid", app.settings.get("popouts"))
        # Hex details pops out the whole right panel, and goes back to the right.
        details = app.popouts["details"]
        details.pop()
        self.pump(5)
        self.assertFalse(app.right.strip.winfo_ismapped())
        self.assertTrue(details.floater.visible)
        self.assertEqual(app.right.winfo_manager(), "place")
        details.close()
        self.pump(5)
        self.assertEqual(app.right.winfo_manager(), "pack")
        self.assertTrue(app.right.strip.winfo_ismapped() and app.details_head.winfo_ismapped())
        app.settings.set("floating", {})
        f.spot, f.size = None, None


class _At:
    """A pointer event over the middle of a widget (for the wheel's target)."""

    def __init__(self, w):
        self.x_root = w.winfo_rootx() + w.winfo_width() // 2
        self.y_root = w.winfo_rooty() + w.winfo_height() // 2


if __name__ == "__main__":
    unittest.main()
