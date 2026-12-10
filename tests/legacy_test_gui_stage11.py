"""GUI test for Stage 11, one test per step (in order, on one window, like a person
using the app), then a restart that checks what Stage 11 remembers.

Runs under Xvfb on Linux; skipped without a display.
"""

import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui11-")
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage11GuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.model import GridSpec
        from hexmap.modes import ANNOTATE, PAINT, SHOWCASE
        from hexmap.legacy_ui import app as app_module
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
        from hexmap import themes
        from hexmap.legacy_ui import theme
        theme.use(themes.CLASSIC)   # the modules after this one draw in Classic (10.13)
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

    # ------------------------------------------------------------ 11.01
    def test_11_01_water(self):
        from tests.test_stage11 import Step1101WaterTest
        app = self.app
        self.fresh_map()
        path = os.path.join(TMP, "stage10.hexmap")
        Step1101WaterTest.stage10_map(None, path)
        self.assertTrue(app.load_path(path))
        self.pump(10)
        d = app.doc
        self.assertNotIn("t_warm_ocean", d.tags)
        self.assertEqual(d.tags["t_ocean"].name, "water")
        app.update_title()
        self.assertTrue(self.root.title().startswith("*stage10.hexmap"),
                        "the map counts as changed")
        # The rules window says which rule tests a tag that went.
        app.open_rules_editor()
        self.wait(0.4)
        rw = app.rules_window
        rw._update_status()
        self.assertIn("Rule “Warm” uses a tag that no longer exists: “warm ocean”.",
                      str(rw.warning.cget("text")))
        # Saved and opened again, it is as Stage 11 left it and unchanged.
        rw.close()
        self.pump(5)
        out = os.path.join(TMP, "stage11.hexmap")
        self.assertTrue(app._write(out))
        self.assertTrue(app.load_path(out))
        self.pump(5)
        self.assertFalse(app.doc.dirty)

    # ------------------------------------------------------------ 11.02
    def test_11_02_move_cost_and_ledge(self):
        from tests.test_gui_stage10 import Stage10GuiTest
        from hexmap.legacy_ui.app import MIN_PANEL_WIDTHS
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        app.reset_panel_layout()
        self.pump(5)
        sec = app.sections["Overlays on selected hex"]
        if app.stash.is_stashed("section:Overlays on selected hex"):
            app.stash.unstash("section:Overlays on selected hex")
        if sec.collapsed:
            sec.toggle()
        self.pump(5)
        kids = [w for w in sec.body.winfo_children()]
        self.assertFalse([w for w in kids if w.winfo_class() == "TSpinbox"
                          and str(w.cget("textvariable")) != str(app.range_radius_var)],
                         "only Range's box is left")
        self.assertFalse([w for w in kids if "text" in w.keys()
                          and "move cost" in str(w.cget("text"))])
        # By movement still works, with the map's default cost.
        app.selection.set_many({(4, 4)}, anchor=(4, 4))
        app.selection_changed()
        app.range_var.set(True)
        app.range_mode_var.set("By movement")
        app._sync_overlays()
        self.pump(5)
        self.assertTrue(self.canvas.find_withtag("sel"))
        app.range_var.set(False)
        app.range_mode_var.set("Steps")
        app._sync_overlays()
        # At the left panel's minimum width nothing in it is cut or hidden (10.12's test).
        width = app.left.width()
        Stage10GuiTest.drag_divider(self, app.dividers["left"], -2000)
        self.wait(2.5)
        self.assertEqual(app.left.width(), app.px(MIN_PANEL_WIDTHS["left"]))
        self.assertEqual(Stage10GuiTest.hidden_in(self, app.left), [])
        Stage10GuiTest.drag_divider(self, app.dividers["left"], width - app.left.width())
        self.wait(2.5)
        # Underground's strip: no upper ledge.
        app.palette_cb.set("Underground")
        app.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(5)
        names = [sw.name for sw in app.strip.items()]
        self.assertNotIn("upper ledge", names)
        self.assertEqual(names[2:4], ["cavern", "rubble"])
        app.palette_cb.set("Terrain & Biomes")
        app.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(5)
        app.reset_panel_layout()
        self.pump(5)

    # ------------------------------------------------------------ 11.03
    def test_11_03_route_joints(self):
        from tests.test_stage11 import down_line, edge_line
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 16, 10))
        line = edge_line(d, 1, 0, 6)
        d.draw_path("between", line[:7], "ps_river")
        stream = d.draw_path("between", line[6:], "ps_stream")
        line2 = edge_line(d, 5, 8, 6)
        river2 = d.draw_path("between", line2, "ps_river")
        joiner = d.draw_path("between", down_line(d, line2[6], 3)[::-1], "ps_stream")
        d.seal_history()
        app.fit_view()
        self.pump(10)
        c = self.canvas
        items = c.find_withtag("paths")
        kinds = [c.type(i) for i in items]
        self.assertEqual(kinds.count("polygon"), 6, "the river-to-stream blend")
        self.assertEqual(kinds.count("oval"), 3, "round ends where routes end free")
        lines = [i for i in items if c.type(i) == "line" and not c.itemcget(i, "dash")]
        self.assertTrue(any(c.itemcget(i, "capstyle") == "butt" for i in lines),
                        "flat ends at joints")
        # The joining stream is drawn under the river it joins.
        r = app.renderer
        draws = r.route_draws()
        topo = d.route_topology(app.map_view.view.pointy)
        self.assertLess(topo.unit_of[joiner], topo.unit_of[river2])
        # The lit route follows its line as drawn, and lights just that route.
        r.light_route(stream, "#ffffff")
        self.pump(3)
        lit = c.find_withtag("route-lit")
        self.assertEqual(len(lit), 1)
        ox, oy = app.map_view.view.origin
        shape = draws[topo.unit_of[stream]].shapes[stream]
        coords = c.coords(lit[0])
        self.assertAlmostEqual(coords[0], shape[0][0] + ox, places=0)
        self.assertEqual(len(coords), 2 * len(shape))
        r.light_route(None, "#ffffff")
        # Showcase draws them the same way.
        self.mode(self.SHOWCASE)
        kinds = [c.type(i) for i in c.find_withtag("paths")]
        self.assertEqual(kinds.count("polygon"), 6)
        self.mode(self.PAINT)
        # Exports too (with Pillow).
        import importlib.util
        if importlib.util.find_spec("PIL") is None:
            return
        from hexmap import export
        out = os.path.join(TMP, "joints.png")
        export.export_png(out, d, 30, False, "offset")
        self.assertTrue(os.path.getsize(out) > 0)

    # ------------------------------------------------------------ 11.04
    def test_11_04_other_levels_drawn(self):
        from tests.test_stage11 import edge_line
        from hexmap.colors import blend
        from hexmap.photos import AIR
        from hexmap.legacy_ui.path_tool import route_at
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        surface = d.sheet.level
        for h in d.grid_set:
            d.set_paint(h, "#6fa64a")
        river = d.draw_path("between", edge_line(d, 1, 0, 6), "ps_river")
        hexes = sorted(d.grid_set)
        sheet = (surface, 0)
        d.add_link((sheet, hexes[20]), (sheet, hexes[30]))
        d.add_level("Sky", 0)
        for h in d.grid_set:
            d.set_paint(h, AIR)
        own = d.draw_path("between", edge_line(d, 3, 0, 6), "ps_road")
        d.seal_history()
        app.fit_view()
        self.pump(10)
        c, r = self.canvas, app.renderer
        others = c.find_withtag("others")
        self.assertTrue(others, "the Surface's route and markers show on the Sky")
        self.assertAlmostEqual(r.other_layers()[0][1], 0.28)
        lines = [i for i in others if c.type(i) == "line"]
        river_color = d.path_style("ps_river").color
        base = r._under_cache[(surface, ((river, False),))]
        self.assertEqual(c.itemcget(lines[0], "fill"), blend(river_color, base, 0.72),
                         "faded like the Surface through air")
        # Under the working Level's own routes.
        order = c.find_all()
        self.assertLess(max(order.index(i) for i in others),
                        min(order.index(i) for i in c.find_withtag("paths")))
        # Display only: the Route Tool's hit test sees the Sky's road only.
        mid = d.route_topology(app.map_view.view.pointy, (surface, 0))
        self.assertTrue(mid.units)
        line = r.other_route_draws(surface)[0].strokes[-1].pts
        px, py = line[len(line) // 2]
        ox, oy = app.map_view.view.origin
        self.assertNotEqual(getattr(route_at(app.map_view, px + ox, py + oy), "id", None), river)
        # The Surface's eye at 40%: stronger than air's fade.
        d.set_level_view(surface, shown=True, opacity=40)
        self.pump(5)
        self.assertAlmostEqual(r.other_layers()[0][1], 0.4)
        # Hidden and not seen through air: none.
        d.set_level_view(surface, shown=False)
        for h in d.grid_set:
            d.set_paint(h, "#8c7b6b")
        self.pump(5)
        self.assertFalse(c.find_withtag("others"), "gone as soon as the air is painted over")
        self.assertTrue(c.find_withtag("paths"), "the Sky's own road")
        d.show_level(surface)
        self.pump(5)
        self.assertIn(own, d.paths)

    # ------------------------------------------------------------ 11.05
    def test_11_05_other_levels_switches(self):
        from tests.test_stage11 import edge_line
        from hexmap.photos import AIR
        from hexmap.legacy_ui.export_dialog import ExportDialog, export_choices
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        surface = d.sheet.level
        lp = app.layers_panel
        routes_box, portals_box = lp.other_boxes
        # Right under the Level list, above Add above / Add below / Rename...
        kids = lp.tree.master.master.pack_slaves()
        self.assertLess(kids.index(routes_box), kids.index(lp.buttons[0].master))
        self.assertEqual(kids.index(routes_box), kids.index(lp.tree.master) + 1)
        self.assertTrue(app.other_routes_var.get() and app.other_portals_var.get(),
                        "ticked to start")
        self.assertIn("The map has one Level", lp._other_tip("routes", "view.other_routes"))
        for h in d.grid_set:
            d.set_paint(h, "#6fa64a")
        d.draw_path("between", edge_line(d, 1, 0, 6), "ps_river")
        hexes = sorted(d.grid_set)
        d.add_link(((surface, 0), hexes[20]), ((surface, 0), hexes[30]))
        d.add_level("Sky", 0)
        for h in d.grid_set:
            d.set_paint(h, AIR)
        d.seal_history()
        self.pump(10)
        self.assertNotIn("The map has one Level", lp._other_tip("routes", "view.other_routes"))
        c = self.canvas

        def kinds():
            return [c.type(i) for i in c.find_withtag("others")]
        self.assertIn("line", kinds())
        self.assertIn("polygon", kinds(), "the portal markers")
        # The box: routes off, markers stay; the View menu's item follows.
        routes_box.invoke()
        self.pump(5)
        self.assertFalse(app.other_routes_var.get())
        self.assertNotIn("line", kinds())
        self.assertIn("polygon", kinds())
        self.assertFalse(app.settings.get("other_routes"))
        vm = app.view_menu
        i = next(k for k in range(vm.index("end") + 1) if vm.type(k) == "checkbutton"
                 and vm.entrycget(k, "label") == "Portals from Other Levels")
        vm.invoke(i)
        self.pump(5)
        self.assertFalse(app.other_portals_var.get())
        self.assertEqual(kinds(), [])
        vm.invoke(i - 1)   # Routes from Other Levels
        self.pump(5)
        self.assertTrue(app.other_routes_var.get())
        self.assertIn("line", kinds())
        # Showcase draws them as the boxes say.
        self.mode(self.SHOWCASE)
        self.assertIn("line", kinds())
        self.assertNotIn("polygon", kinds())
        self.mode(self.PAINT)
        portals_box.invoke()
        self.pump(5)
        # The Export dialog starts as the boxes are, and greys them for This Level only.
        app.other_routes_var.set(False)
        app._on_other_levels()
        dlg = ExportDialog(self.root, app, export_choices({}), app.visible_area(),
                           app._export_what(), False,
                           (app.other_routes_var.get(), app.other_portals_var.get()))
        self.pump(3)
        self.assertEqual([v.get() for v in dlg.other_vars], [False, True])
        self.assertEqual([b.cget("text") for b in dlg.other_boxes],
                         ["Routes from other Levels", "Portals from other Levels"])
        dlg.vars["levels"].set("this")
        dlg._update()
        self.assertTrue(dlg.other_boxes[0].instate(["disabled"]))
        dlg.cancel()
        app.other_routes_var.set(True)
        app._on_other_levels()
        self.pump(3)

    # ------------------------------------------------------------ 11.06
    def test_11_06_hover_routes_and_portals(self):
        from tests.test_stage11 import Step1106HoverRoutesTest
        from hexmap.paths import hex_corners
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 10))
        helper = Step1106HoverRoutesTest()
        x = helper.middle(d)
        q, r = x
        surface = (d.sheet.level, 0)
        d.draw_path("through", [(q - 1, r), x, (q + 1, r)], "ps_sea_route", name="Salt run")
        d.draw_path("between", hex_corners(x)[2:5], "ps_road")
        d.draw_path("between", helper.away(d, hex_corners(x)[0], x), "ps_trail")
        d.add_link((surface, x), (surface, (q, r + 2)))
        d.add_link((surface, (q + 2, r)), (surface, x), one_way=True)
        d.seal_history()
        for key in list(app.hover_folds):   # start unfolded
            app.toggle_hover_fold(key)
        card, c = app.map_view.hover_card, self.canvas
        hx, hy = self.xy(x)
        c.event_generate("<Motion>", x=hx, y=hy)
        self.pump(3)
        # Crossing, then along a side, then at a corner: the route's name, or its style's.
        self.assertEqual(card.section_text("routes").split("\n"), ["Salt run", "Road", "Trail"])
        border, line, _text = card._route_rows[1]
        road = d.path_style("ps_road")
        self.assertEqual(c.itemcget(line, "fill"), road.color)
        self.assertEqual(c.itemcget(border, "fill"), road.border_color)
        self.assertEqual(c.itemcget(border, "state"), "normal", "the Road's border")
        self.assertEqual(c.itemcget(card._route_rows[0][0], "state"), "hidden", "no border")
        self.assertTrue(c.itemcget(card._route_rows[2][1], "dash"), "the Trail's dashes")
        # The portals: in the marker's color, the incoming one plain and not clickable.
        lines = card.section_text("portals").split("\n")
        self.assertEqual(len(lines), 2)
        self.assertTrue(lines[0].startswith("Portal: "))
        self.assertTrue(lines[1].startswith("Portal from "))
        link = d.links(x)[0]
        self.assertEqual(c.itemcget(card._portal_rows[0], "fill"), link.color)
        self.assertEqual([end for _i, end in card._links], [link.end])
        # The order: name, notes, Coordinates, Routes, Portals, Tags & Fields, Icons.
        ys = {k: c.coords(card.sections[k][1])[1] for k in card._rows}
        self.assertEqual(sorted(ys, key=ys.get), ["coords", "routes", "portals"])
        # Hovering stays light: the hex beside it (the same crossing route, the Trail along
        # a side there, no portals) configures only what changed.
        calls = []
        real = c.itemconfigure
        c.itemconfigure = lambda item, *a, **kw: (calls.append((item, kw)), real(item, *a, **kw))[1]
        try:
            hx2, hy2 = self.xy((q + 1, r))
            c.event_generate("<Motion>", x=hx2, y=hy2)
            self.pump(3)
            c.event_generate("<Motion>", x=hx2 + 1, y=hy2)
            self.pump(3)
        finally:
            del c.itemconfigure
        touched = {item for item, _kw in calls}
        self.assertNotIn(card._route_rows[0][1], touched, "Salt run's sample is unchanged")
        self.assertEqual(card.section_text("routes").split("\n"), ["Salt run", "Trail"])
        self.assertEqual(card.section_text("portals"), "")
        # Folds: a click folds Routes; remembered; the docked window follows.
        c.event_generate("<Motion>", x=hx, y=hy)
        self.pump(3)
        x0, y0, x1, y1 = card._rows["routes"]
        rx, ry = int(x0 + 30), int((y0 + y1) / 2)
        c.event_generate("<Motion>", x=rx, y=ry)
        c.event_generate("<ButtonPress-1>", x=rx, y=ry)
        c.event_generate("<ButtonRelease-1>", x=rx, y=ry)
        self.pump(3)
        self.assertEqual(app.settings.get("hover_folds"), ["routes"])
        self.assertEqual(c.itemcget(card._route_rows[0][2], "state"), "hidden")
        self.assertEqual(c.itemcget(card.sections["routes"][1], "state"), "normal")
        app.dock_hover()
        self.pump(5)
        panel = app.hover_panel
        self.assertEqual(panel.section_text("routes").split("\n"), ["Salt run", "Road", "Trail"])
        self.assertFalse(panel.sections["routes"][2].winfo_ismapped())
        self.assertTrue(panel.sections["portals"][2].winfo_ismapped())
        panel.sections["routes"][0].event_generate("<Button-1>")
        self.pump(3)
        self.assertEqual(app.hover_folds, [])
        self.assertTrue(panel.sections["routes"][2].winfo_ismapped())
        app.undock_hover()
        self.pump(5)
        # The Showcase card lists them the same way.
        self.mode(self.SHOWCASE)
        self.click(x)
        sc = app.column.card
        self.assertEqual(sc.route_text().split("\n"), ["Salt run", "Road", "Trail"])
        self.assertEqual(len(sc.portal_text().split("\n")), 2)
        self.assertNotIn("Portal", sc.body.cget("text"), "the portals aren't in the body")
        self.mode(self.PAINT)

    # ------------------------------------------------------------ 11.07
    def test_11_07_routes_in_the_hover_window(self):
        from tests.test_stage11 import Step1106HoverRoutesTest
        from hexmap.paths import hex_corners
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 10))
        helper = Step1106HoverRoutesTest()
        x = helper.middle(d)
        q, r = x
        d.draw_path("through", [(q - 1, r), x, (q + 1, r)], "ps_sea_route", name="Salt run")
        d.draw_path("between", hex_corners(x)[2:5], "ps_road")
        d.draw_path("between", helper.away(d, hex_corners(x)[0], x), "ps_trail")
        d.seal_history()
        for key in list(app.hover_folds):   # start unfolded
            app.toggle_hover_fold(key)
        vm = app.view_menu
        i = next(k for k in range(vm.index("end") + 1) if vm.type(k) == "cascade"
                 and vm.entrycget(k, "label") == "Routes in the Hover Window")
        self.assertEqual(vm.entrycget(i - 1, "label"), "Hover Window", "right after it")
        hm = app.hover_routes_menu
        self.assertEqual([(hm.type(k), hm.entrycget(k, "label")) for k in range(3)],
                         [("checkbutton", "Crossing"), ("checkbutton", "Bordering"),
                          ("checkbutton", "Endpoints")])
        self.assertTrue(all(v.get() for v in app.hover_route_vars.values()), "all on")
        card, c = app.map_view.hover_card, self.canvas
        hx, hy = self.xy(x)

        def hover():
            c.event_generate("<Motion>", x=hx + 1, y=hy)
            c.event_generate("<Motion>", x=hx, y=hy)
            self.pump(3)
            return card.section_text("routes").split("\n") if card.section_text("routes") \
                else []
        self.assertEqual(hover(), ["Salt run", "Road", "Trail"])
        hm.invoke(0)   # Crossing off
        self.pump(3)
        self.assertEqual(hover(), ["Road", "Trail"])
        self.assertFalse(app.settings.get("hover_crossing"))
        hm.invoke(2)   # Endpoints off
        self.assertEqual(hover(), ["Road"])
        # The command (no default key; Edit > Shortcuts can give one) does the same.
        app.run_command("view.hover_bordering")
        self.pump(3)
        self.assertFalse(app.hover_route_vars["bordering"].get())
        self.assertEqual(hover(), [])
        self.assertNotIn("routes", card._rows, "with all three off the fold doesn't show")
        # The Showcase card follows the same switches.
        hm.invoke(2)   # Endpoints on
        self.mode(self.SHOWCASE)
        self.click(x)
        self.assertEqual(app.column.card.route_text(), "Trail")
        hm.invoke(0)
        self.pump(3)
        self.assertEqual(app.column.card.route_text().split("\n"), ["Salt run", "Trail"])
        self.mode(self.PAINT)
        hm.invoke(1)
        self.pump(3)
        self.assertEqual(hover(), ["Salt run", "Road", "Trail"])
        self.assertTrue(all(app.settings.get(f"hover_{k}")
                            for k in ("crossing", "bordering", "endpoints")))

    # ------------------------------------------------------------ 11.08
    def test_11_08_field_rules_in_hex_details_and_the_tag_editor(self):
        from tkinter import ttk
        from hexmap.model import FIELD_ALL, FIELD_SOME, FieldDef
        from hexmap.palettes import BUILTIN_PALETTES
        from hexmap.legacy_ui import details as details_module
        from hexmap.legacy_ui.dialogs import TagDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        terrain = {p.id: p for p in BUILTIN_PALETTES}["pal_terrain"]
        forest = next(s for s in terrain.swatches if s.name == "forest")
        for h in ((2, 2), (3, 2)):
            d.set_paint(h, forest.fill, link=(terrain.id, forest.id))
        d.add_hex_field([(1, 1)], FieldDef("f_seen", "Explored", "bool"), FIELD_SOME,
                        ["t_forest"])
        d.add_hex_field([(1, 1)], FieldDef("f_safe", "Safe", "bool"), FIELD_ALL,
                        level=d.sheet.level)
        d.seal_history()
        app.selection.click((2, 2))
        app.selection_changed()
        self.pump(5)
        form = app.details
        self.assertIn("f_seen", form._field_widgets)
        self.assertIn("f_safe", form._field_widgets)
        kids = form.fields_frame.winfo_children()
        kids += [k for w in kids if isinstance(w, ttk.Frame) for k in w.winfo_children()]
        heads = [w.cget("text") for w in kids
                 if isinstance(w, ttk.Label) and str(w.cget("style")) == "Hint.TLabel"]
        self.assertIn("Hexes with forest", heads)
        self.assertIn(f"Every painted hex on {d.level(d.sheet.level).name}", heads)
        # Its x asks: every hex, or only this one.
        asked = []
        real = details_module.ask_remove_field
        details_module.ask_remove_field = lambda parent, px, name, count=1: (
            asked.append((name, count)), "these")[1]
        try:
            form._remove_rule_field("f_seen")
        finally:
            details_module.ask_remove_field = real
        self.pump(5)
        self.assertEqual(asked, [("Explored", 1)])
        self.assertNotIn("f_seen", app.details._field_widgets)
        self.assertEqual(d.cells[(2, 2)].no_fields, ["f_seen"])
        self.assertIn("Explored", [f.name for f, _o in d.hex_fields((3, 2))], "only that hex")
        # The tag editor lists it under the tag's own fields, muted and read-only here.
        dlg = TagDialog(self.root, app, tag_id="t_forest")
        self.pump(3)
        rows = dlg.field_tree.get_children()
        self.assertIn("map:f_seen", rows)
        self.assertEqual(dlg.field_tree.item("map:f_seen", "values")[0], "Explored")
        self.assertIn("map", dlg.field_tree.item("map:f_seen", "tags"))
        dlg.field_tree.selection_set("map:f_seen")
        self.assertIsNone(dlg._selected_field())
        dlg.cancel()
        self.pump(3)
        app.selection.clear()
        app.selection_changed()

    # ------------------------------------------------------------ 11.09
    def test_11_09_the_new_hex_field_window(self):
        from tkinter import ttk
        from hexmap.model import FIELD_ALL, FIELD_NO, FIELD_SOME
        from hexmap.palettes import BUILTIN_PALETTES
        from hexmap.legacy_ui import details as details_module
        from hexmap.legacy_ui.dialogs import HexFieldDialog
        from hexmap.legacy_ui.place import center_window, screen_area
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        terrain = {p.id: p for p in BUILTIN_PALETTES}["pal_terrain"]
        sw = {s.name: s for s in terrain.swatches}
        hexes = sorted(d.grid_set)
        for i, h in enumerate(hexes[1:31]):
            name = ("forest", "meadow", "hills")[i % 3]
            d.set_paint(h, sw[name].fill, link=(terrain.id, sw[name].id))
        d.seal_history()
        origin = hexes[0]
        dlg = HexFieldDialog(self.root, app, [origin])
        self.pump(3)
        self.assertEqual(dlg.title(), "New hex field")
        self.assertIsInstance(dlg.initial_focus, ttk.Entry, "Name takes the typing")
        # No explanatory lines: the only labels are Name, Type, the options' label, the
        # "Apply to" line and the (empty) error line.
        texts = [w.cget("text") for w in dlg.body.winfo_children() if isinstance(w, ttk.Label)]
        self.assertEqual(sorted(t for t in texts if t),
                         sorted(["Name", "Type", "Options\n(one per line)",
                                 "Apply to other hexes?"]))
        self.assertEqual(dlg.reach_var.get(), FIELD_NO)
        self.assertEqual([b.cget("text") for b in dlg.reach_buttons.values()],
                         ["No", "All", "Some"])
        self.assertFalse(dlg.level_row.winfo_ismapped())
        self.assertFalse(dlg.picker.winfo_ismapped())
        self.assertIsNone(dlg.picker.note, "the picker without its note")
        dlg.name_var.set("Explored")
        dlg.reach_buttons[FIELD_ALL].invoke()
        self.pump(3)
        self.assertEqual(dlg.level_var.get(), "each", "Each Level to start")
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to 30 other hexes?")
        self.assertFalse(dlg.picker.winfo_ismapped())
        dlg.reach_buttons[FIELD_SOME].invoke()
        self.pump(3)
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to 0 other hexes?")
        dlg.picker._toggle("t_forest")
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to 10 other hexes?")
        dlg.picker._toggle("t_hills")
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to 20 other hexes?")
        # This Level: the map has one Level, so the count is the same.
        dlg.picker._toggle("t_hills")
        dlg.picker._toggle("t_forest")
        dlg.picker._toggle("t_meadow")
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to 10 other hexes?")
        dlg.level_var.set("this")
        dlg._sync_count()
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to 10 other hexes?")
        dlg.reach_buttons[FIELD_NO].invoke()
        self.assertEqual(dlg.apply_label.cget("text"), "Apply to other hexes?")
        self.assertFalse(dlg.picker.winfo_ismapped())
        dlg.reach_buttons[FIELD_SOME].invoke()
        # It grows to fit the checklist and stays on screen.
        center_window(dlg, self.root)
        ax, ay, aw, ah = screen_area(self.root)
        dlg.geometry(f"+{ax + 10}+{ay + ah - dlg.px(120)}")
        self.pump(3)
        dlg._sync_reach()
        self.pump(3)
        self.assertLessEqual(dlg.winfo_rooty() + dlg.winfo_reqheight(), ay + ah)
        dlg.ok()
        self.assertEqual(dlg.result[1:], (FIELD_SOME, ["t_meadow"], d.sheet.level))
        self.assertEqual(dlg.result[0].name, "Explored")
        # Hex details' + Field for this hex adds it as one undo step.
        app.selection.click(origin)
        app.selection_changed()
        self.pump(5)

        class Fake:
            answer = None

            def __init__(self, parent, app_, origins, rule=None):
                Fake.made = (list(origins), rule)

            def show(self):
                return Fake.answer
        real = details_module.HexFieldDialog
        details_module.HexFieldDialog = Fake
        try:
            Fake.answer = dlg.result
            app.details._add_local_field()
            self.wait(0.2)   # Hex details is refreshed a moment later
            fid = dlg.result[0].id
            self.assertEqual(Fake.made, ([origin], None))
            self.assertIsNotNone(d.field_rule(fid))
            self.assertIn(fid, app.details._field_widgets)
            meadow = hexes[2]
            self.assertIn("Explored", [f.name for f, _o in d.hex_fields(meadow)])
            # Edit... opens the same window for the rule, and changes it.
            rule = d.field_rule(fid)
            edit = HexFieldDialog(self.root, app, [origin], rule)
            self.assertEqual(edit.title(), "Edit hex field")
            self.assertNotIn(FIELD_NO, edit.reach_buttons)
            self.assertEqual(edit.picker.value(), ["t_meadow"])
            self.assertEqual(edit.level_var.get(), "this")
            edit.name_var.set("Visited")
            edit.reach_buttons[FIELD_ALL].invoke()
            edit.level_var.set("each")
            edit.ok()
            Fake.answer = edit.result
            app.details._edit_rule_field(fid)
            self.pump(5)
            self.assertEqual(Fake.made, ([origin], rule))
            rule = d.field_rule(fid)
            self.assertEqual((rule.field.name, rule.reach, rule.level), ("Visited", FIELD_ALL,
                                                                         None))
            d.undo()
            d.undo()
            self.assertIsNone(d.field_rule(fid), "adding was one step")
            self.assertNotIn(origin, d.cells)
        finally:
            details_module.HexFieldDialog = real
        # Cancel leaves everything as it was.
        cancel = HexFieldDialog(self.root, app, [origin])
        cancel.name_var.set("Nothing")
        cancel.reach_buttons[FIELD_ALL].invoke()
        cancel.cancel()
        self.assertIsNone(cancel.result)
        self.assertEqual(d.field_rules, [])
        app.selection.clear()
        app.selection_changed()

    # ------------------------------------------------------------ 11.10
    def test_11_10_cropped_images_draw_the_part_left(self):
        from hexmap import deps
        from hexmap.images import UNIT
        sys.path.insert(0, os.path.dirname(__file__))
        from helpers import tiny_png
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 7))
        c, panel = self.canvas, app.layers_panel
        pillow = deps.pillow_available()
        iid = app.add_image_layer("Ref", "0123456789abcdef.png", tiny_png(40, 20, (20, 200, 40)),
                                  (40, 20))
        self.pump(5)
        x, y = d.hex_point(0, (4, 3))
        d.set_image_place(iid, (x / UNIT, y / UNIT, 6, 3, 0))
        self.pump(5)

        def drawn_box():
            boxes = [c.bbox(i) for i in c.find_withtag(f"img:{iid}")] if pillow else \
                [c.bbox(i) for i in c.find_withtag("images")]
            boxes = [b for b in boxes if b]
            return (min(b[0] for b in boxes), min(b[1] for b in boxes),
                    max(b[2] for b in boxes), max(b[3] for b in boxes)) if boxes else None

        whole = drawn_box()
        self.assertIsNotNone(whole)
        d.set_image_crop(iid, (0.5, 0.0, 0.0, 0.5))
        self.pump(5)
        im = d.image_layer(iid)
        f = app.image_tiles.px_per_hex()
        ox, oy = app.renderer.view.origin
        left, top = (im.x - im.width / 2) * f + ox, (im.y - im.height / 2) * f + oy
        # The Layers boxes show the part left; the picture stays where it lay.
        self.assertEqual(panel.place_vars["width"].get(), "3")
        self.assertEqual(panel.place_vars["height"].get(), "1.5")
        self.assertAlmostEqual(im.full_place()[0], x / UNIT, places=6)
        if pillow:
            # Only the part left is drawn: its tiles' pixels lie in the cropped frame.
            for key, (item, photo) in app.image_tiles.drawn.items():
                if item is None or key[0] != iid:
                    continue
                tx, ty = c.coords(item)
                pil = app.image_tiles._compose((im, 1.0, 0), key[1:])
                bb = pil.getchannel("A").point(lambda v: 255 if v > 2 else 0).getbbox()
                if bb:
                    self.assertGreaterEqual(tx + bb[0], left - 2)
                    self.assertGreaterEqual(ty + bb[1], top - 2)
                    self.assertLessEqual(tx + bb[2], left + im.width * f + 2)
                    self.assertLessEqual(ty + bb[3], top + im.height * f + 2)
            # The export draws the cropped image too.
            from PIL import Image
            from hexmap.legacy_ui import app as app_module
            from hexmap.legacy_ui.export_dialog import export_choices
            boxes = app_module.messagebox.showinfo, app_module.messagebox.showerror
            failed = []
            app_module.messagebox.showinfo = lambda *a, **k: None
            app_module.messagebox.showerror = lambda *a, **k: failed.append(a)
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, "crop.png")
                    choices = dict(export_choices({}), levels="shown", area="all",
                                   shading=False)
                    app._export_png(path, choices)
                    self.assertEqual(failed, [])
                    with Image.open(path) as out:
                        pixels = {color for _n, color in
                                  out.convert("RGB").getcolors(1 << 24)}
            finally:
                app_module.messagebox.showinfo, app_module.messagebox.showerror = boxes
            self.assertTrue(any(p[1] > 150 and p[0] < 80 for p in pixels), "the green part")
        else:
            # Without Pillow the outline shows the cropped frame.
            poly = next(i for i in c.find_withtag("images") if c.type(i) == "polygon")
            pts = c.coords(poly)
            self.assertAlmostEqual(min(pts[0::2]), left, delta=1)
            self.assertAlmostEqual(min(pts[1::2]), top, delta=1)
        # Reset crop: the whole picture again, where it was.
        d.set_image_crop(iid, (0, 0, 0, 0))
        self.pump(5)
        self.assertEqual(drawn_box(), whole)
        self.assertEqual(panel.place_vars["width"].get(), "6")
        d.undo()
        d.undo()
        self.pump(3)

    # ------------------------------------------------------------ 11.11
    def test_11_11_crop_mode(self):
        from hexmap.images import UNIT
        sys.path.insert(0, os.path.dirname(__file__))
        from helpers import tiny_png
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 9))
        c, panel = self.canvas, app.layers_panel
        handles = app.map_view.handles
        self.press("1")   # Select
        iid = app.add_image_layer("Ref", "0123456789abcdef.png", tiny_png(40, 20), (40, 20))
        self.pump(5)
        x, y = d.hex_point(0, (5, 4))
        d.set_image_place(iid, (x / UNIT, y / UNIT, 6, 3, 20))
        d.seal_history()
        self.pump(5)
        im = lambda: d.image_layer(iid)   # noqa: E731
        # Crop and Reset crop sit beside Lock; nothing to reset yet.
        kids = panel.crop_button.master.winfo_children()
        lock = next(w for w in kids if w.winfo_class() == "TCheckbutton"
                    and str(w.cget("text")) == "Lock")
        self.assertEqual(kids.index(panel.crop_button), kids.index(lock) + 1)
        self.assertEqual(kids.index(panel.reset_crop_button), kids.index(lock) + 2)
        self.assertTrue(panel.reset_crop_button.instate(["disabled"]))
        self.assertIn("Crop the picture", panel._crop_tip("crop"))

        def drag(p0, p1, end=True):
            c.event_generate("<ButtonPress-1>", x=int(p0[0]), y=int(p0[1]))
            self.pump(1)
            for t in (0.5, 1.0):
                c.event_generate("<B1-Motion>", x=int(p0[0] + (p1[0] - p0[0]) * t),
                                 y=int(p0[1] + (p1[1] - p0[1]) * t), state=0x100)
                self.pump(1)
            if end:
                c.event_generate("<ButtonRelease-1>", x=int(p1[0]), y=int(p1[1]), state=0x100)
                self.pump(2)

        def frame():
            return handles._crop_points(im())

        def double(x, y):
            """Two quick clicks: Tk sends the second to <Double-Button-1>."""
            time.sleep(0.6)   # not part of an earlier click
            for _ in range(2):
                c.event_generate("<ButtonPress-1>", x=int(x), y=int(y))
                c.event_generate("<ButtonRelease-1>", x=int(x), y=int(y))
            self.pump(3)

        def key(name):
            c.focus_set()
            c.event_generate("<KeyPress>", keysym=name)
            self.pump(3)

        # Crop: the whole picture, the bars, the button pressed.
        panel.crop_button.invoke()
        self.pump(3)
        self.assertIsNotNone(handles.crop)
        self.assertTrue(panel.crop_button.instate(["pressed"]))
        self.assertEqual(app.image_tiles.cropping, iid)
        lines = [i for i in c.find_withtag("imghandle") if c.type(i) == "line"]
        self.assertEqual(len(lines), 16, "8 bars, each a black bar over a light rim")
        self.assertIn("#000000", {c.itemcget(i, "fill") for i in lines})
        self.assertTrue(all(w.instate(["disabled"]) for w in panel.place_spins.values()))
        # Drag the right side's bar in; Esc puts the crop back, with no undo step.
        tl, tr, br, bl = frame()
        mid = ((tr[0] + br[0]) / 2, (tr[1] + br[1]) / 2)
        drag(mid, (mid[0] - (tr[0] - tl[0]) / 3, mid[1] - (tr[1] - tl[1]) / 3))
        self.assertAlmostEqual(handles.crop["crop"][2], 1 / 3, delta=0.03)
        self.assertFalse(im().cropped, "nothing changes until crop mode ends")
        key("Escape")
        self.assertIsNone(handles.crop)
        self.assertFalse(im().cropped)
        self.assertNotEqual(d.next_undo() and d.next_undo().label, "Crop image")
        self.assertFalse(panel.crop_button.instate(["pressed"]))
        # A double-click on the picture starts it too (no hex window); a corner, then
        # Enter keeps the crop: one undo step.
        cx, cy = handles.to_canvas(im().x, im().y)
        double(cx, cy)
        self.assertIsNotNone(handles.crop)
        self.assertIsNone(app.details_window, "no hex window")
        tl, tr, br, bl = frame()
        drag(tl, (tl[0] + (br[0] - tl[0]) / 4, tl[1] + (br[1] - tl[1]) / 4))
        key("Return")
        self.assertIsNone(handles.crop)
        crop = im().crop
        self.assertAlmostEqual(crop[0], 0.25, delta=0.03)
        self.assertAlmostEqual(crop[1], 0.25, delta=0.03)
        self.assertEqual(d.next_undo().label, "Crop image")
        self.assertTrue(panel.reset_crop_button.instate(["!disabled"]))
        # Cropping again shows the parts cut away: slide the frame, then a click
        # outside the picture keeps it.
        panel.crop_button.invoke()
        self.pump(3)
        tl, tr, br, bl = frame()
        inside = ((tl[0] + br[0]) / 2, (tl[1] + br[1]) / 2)
        drag(inside, (inside[0] - 200, inside[1] - 200))
        slid = handles.crop["crop"]
        self.assertAlmostEqual(slid[0], 0.0, places=6)
        self.assertAlmostEqual(slid[2], crop[0] + crop[2], places=6)
        out = self.xy(sorted(d.grid_set)[0])   # a corner of the map, off the picture
        c.event_generate("<ButtonPress-1>", x=int(out[0]), y=int(out[1]))
        c.event_generate("<ButtonRelease-1>", x=int(out[0]), y=int(out[1]))
        self.pump(3)
        self.assertIsNone(handles.crop)
        self.assertAlmostEqual(im().crop[0], 0.0, places=6)
        # Reset crop: the whole picture.
        panel.reset_crop_button.invoke()
        self.pump(3)
        self.assertFalse(im().cropped)
        self.assertEqual(d.next_undo().label, "Reset crop")
        # Locked: Crop greyed, saying why; the double-click does nothing.
        d.set_image_locked(iid, True)
        self.pump(3)
        self.assertTrue(panel.crop_button.instate(["disabled"]))
        self.assertIn("locked image can't be cropped", panel._crop_tip("crop"))
        cx, cy = handles.to_canvas(im().x, im().y)
        double(cx, cy)
        self.assertIsNone(handles.crop)
        self.assertIsNone(app.details_window)
        self.assertFalse(handles.start_crop())
        d.set_image_locked(iid, False)
        # A mode change in crop mode keeps the crop.
        panel.crop_button.invoke()
        self.pump(2)
        tl, tr, br, bl = frame()
        drag(br, ((tl[0] + br[0]) / 2 + 5, (tl[1] + br[1]) / 2 + 5))
        self.mode(self.ANNOTATE)
        self.assertIsNone(handles.crop)
        self.assertTrue(im().cropped)
        self.mode(self.PAINT)
        panel.pick_image(None)
        self.pump(3)

    # ------------------------------------------------------------ 11.12
    def test_11_12_drop_shadows(self):
        from hexmap.colors import blend
        from hexmap.hexmath import hex_neighbors
        from hexmap.palettes import BUILTIN_PALETTES
        from hexmap.photos import VOID
        from hexmap.shadows import DARKNESS
        app = self.app
        r, c = app.renderer, self.canvas
        self.assertTrue(r.elevation_shading, "on to start")
        self.assertTrue(app.elevation_var.get())
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        terrain = {p.id: p for p in BUILTIN_PALETTES}["pal_terrain"]
        sw = {s.name: s for s in terrain.swatches}

        def paint(h, name):
            d.set_paint(h, sw[name].fill, link=(terrain.id, sw[name].id))
        hexes = sorted(d.grid_set)
        mid = hexes[len(hexes) // 2]
        for h in hex_neighbors(mid):
            paint(h, "meadow")
        paint(mid, "mountain")
        self.pump(5)
        q, rr = mid
        below_left, below_right = (q - 1, rr + 1), (q, rr + 1)   # pointy-top
        above = (q, rr - 1)
        # Light from the top: the hexes below the mountain take its shadow.
        self.assertIn(below_left, r.shadow_items)
        self.assertIn(below_right, r.shadow_items)
        self.assertNotIn(above, r.shadow_items)
        self.assertNotIn(mid, r.shadow_items)
        fill = c.itemcget(r.cell_items[below_left], "fill")
        self.assertEqual(fill, r._shown[below_left][0], "colors stay true")
        self.assertEqual({c.itemcget(i, "fill") for i in r.shadow_items[below_left]},
                         {blend(fill, "#000000", DARKNESS)}, "one darkness")
        # Painting a hex draws the shadows of it and the six around it again, only (once
        # the swatch's tag is in the map: a tag joining it redraws everything).
        paint(hexes[0], "high peaks")
        self.wait(0.3)   # and what it set going a moment later
        seen = []
        real = r._draw_shadows
        r._draw_shadows = lambda hexes, centers=None: (seen.extend(hexes),
                                                       real(hexes, centers))[1]
        try:
            paint(above, "high peaks")
            self.pump(3)
        finally:
            r._draw_shadows = real
        self.assertTrue(set(seen) <= {above} | set(hex_neighbors(above)))
        self.assertIn(mid, r.shadow_items, "the mountain is under the high peaks now")
        # Void takes none, even with an elevation of its own.
        d.set_paint(below_right, VOID)
        d.set_standard([below_right], "f_elevation", 0)
        self.pump(3)
        self.assertNotIn(below_right, r.shadow_items)
        # Shadows sit over the hexes, under the image layers and icons.
        layers = __import__("hexmap.legacy_ui.render", fromlist=["OVERLAY_LAYERS"]).OVERLAY_LAYERS
        self.assertEqual(layers[0], "shadows")
        cell_top = max(c.find_withtag("cell"))
        lowest = min(c.find_withtag("shadow"))
        order = c.find_all()
        self.assertGreater(order.index(lowest), order.index(cell_top))
        # View > Elevation Shading switches them off, remembered.
        app.elevation_var.set(False)
        app._on_elevation_shading()
        self.pump(3)
        self.assertEqual(r.shadow_items, {})
        self.assertFalse(c.find_withtag("shadow"))
        self.assertIs(app.settings.get("elevation_shading"), False)
        app.elevation_var.set(True)
        app._on_elevation_shading()
        self.pump(3)
        self.assertIn(mid, r.shadow_items)
        self.assertIs(app.settings.get("elevation_shading"), True)

    def test_11_13_the_elevation_shading_menu(self):
        from hexmap import shadows
        from hexmap.shortcuts import ORTHODOX, SOUTHPAW
        from hexmap.legacy_ui import theme
        from hexmap.legacy_ui.shading_panel import HEX_RADIUS, PREVIEW, spot
        app, r = self.app, self.app.renderer
        s = app.settings
        app.set_mode(self.PAINT)
        self.pump(3)
        # View > Elevation Shading... after the Elevation Shading tick, which stays.
        vm = app.view_menu
        labels = [vm.entrycget(i, "label") if vm.type(i) not in ("separator", "tearoff")
                  else None for i in range(vm.index("end") + 1)]
        tick = labels.index("Elevation Shading")
        self.assertEqual(vm.type(tick), "checkbutton")
        self.assertEqual(labels[tick + 1], "Elevation Shading...")
        vm.invoke(tick + 1)
        self.pump(5)
        w = app.shading_window
        self.assertIsNotNone(w)
        self.assertTrue(w.winfo_viewable())
        vm.invoke(tick + 1)   # a second time: the same window
        self.assertIs(app.shading_window, w)
        pointy = app.map_view.view.pointy
        # Every control has a tooltip.
        for widget in (w.show_box, w.light_label, w.picker, w.trees_box, w.tree_picker,
                       w.preview, *w.controls):
            self.assertIsNotNone(getattr(widget, "_tooltip", None), widget)
        self.assertEqual(w.light_label.cget("text"), "Top")
        self.assertEqual(w.light_label.cget("style"), "Sub.TLabel")

        def click(picker, light, motion=False):
            m = picker.winfo_reqwidth() / 2.0
            x, y = spot(light, app.px(HEX_RADIUS), pointy)
            if light != shadows.ABOVE:   # out by the sun
                vx, vy = shadows.light_vector(light)
                x, y = x + vx * app.px(12), y + vy * app.px(12)
            event = "<B1-Motion>" if motion else "<ButtonPress-1>"
            picker.event_generate(event, x=int(round(m + x)), y=int(round(m + y)))
            self.pump(2)

        # A click on a spot picks it: kept, on the map and named.
        click(w.picker, 3)
        self.assertEqual(s.get("shadow_light"), 3)
        self.assertEqual(r.shadow_settings.light, 3)
        self.assertEqual(w.light_label.cget("text"), "Right")
        # Dragging the sun jumps from spot to spot.
        click(w.picker, 4, motion=True)
        self.assertEqual(s.get("shadow_light"), 4)
        click(w.picker, shadows.ABOVE, motion=True)
        self.assertEqual(s.get("shadow_light"), shadows.ABOVE)
        self.assertEqual(w.light_label.cget("text"), "All sides (from above)")
        self.assertEqual(r.shadow_settings.light, shadows.ABOVE)
        # A and D step it, in the picker only (Southpaw: K and ;).
        w.picker.focus_force()
        self.pump(2)
        for key, want in (("d", 0), ("d", 1), ("a", 0), ("a", 11), ("k", 11)):
            w.picker.event_generate("<Key>", keysym=key)
            self.pump(1)
            self.assertEqual(w.picker.light, want, key)
        self.assertEqual(w.light_label.cget("text"),
                         "Upper left side" if pointy else "Upper left corner")
        app.shortcuts.set_layout(SOUTHPAW)
        try:
            for key, want in (("semicolon", 0), ("k", 11), ("d", 11)):
                w.picker.event_generate("<Key>", keysym=key)
                self.pump(1)
                self.assertEqual(w.picker.light, want, key)
        finally:
            app.shortcuts.set_layout(ORTHODOX)
        w.picker.event_generate("<Key>", keysym="d")
        self.pump(1)
        self.assertEqual(s.get("shadow_light"), 0, "back to Top")
        # Shadow width.
        grows, same = w.controls[1:3]
        same.invoke()
        self.assertEqual(s.get("shadow_width"), "same")
        self.assertEqual(r.shadow_settings.width, "same")
        grows.invoke()
        self.assertEqual(r.shadow_settings.width, "grows")
        # The preview: 19 hexes in the theme's border, with shadows.
        p = w.preview
        self.assertEqual(len(p.find_withtag("hex")), len(PREVIEW))
        self.assertTrue(p.find_withtag("shadow"))
        self.assertEqual(p.cget("highlightbackground"), theme.BORDER)
        self.assertEqual(p.cget("bg"), theme.MAP_BG)
        # Obstructed View shading?: unticked, nothing more shows and trees cast none.
        kinds = w.tree_rows[0]
        self.assertTrue(kinds.winfo_ismapped())
        self.assertFalse(w.tree_picker.winfo_ismapped(), "Same as elevation to start")
        w.trees_box.invoke()
        self.pump(3)
        self.assertIs(s.get("tree_shadows"), False)
        self.assertFalse(r.shadow_settings.trees)
        self.assertFalse(kinds.winfo_ismapped())
        w.trees_box.invoke()
        self.pump(3)
        self.assertTrue(r.shadow_settings.trees)
        # Unique: the tree shadows' own light and width, the pickers lined up.
        unique = w.controls[5]
        unique.invoke()
        self.pump(3)
        self.assertEqual(s.get("tree_shading"), "unique")
        self.assertTrue(w.tree_picker.winfo_ismapped())
        self.assertEqual(w.tree_picker.winfo_rootx(), w.picker.winfo_rootx())
        self.assertEqual(w.tree_picker.winfo_reqwidth(), w.picker.winfo_reqwidth())
        click(w.tree_picker, 6)
        self.assertEqual(s.get("tree_light"), 6)
        self.assertEqual(r.shadow_settings.tree_light, 6)
        self.assertEqual(r.shadow_settings.light, 0)
        w.controls[-1].invoke()   # the tree shadows' Same everywhere
        self.assertEqual(r.shadow_settings.tree_width, "same")
        self.assertEqual(r.shadow_settings.width, "grows")
        w.controls[4].invoke()   # Same as elevation again
        self.pump(3)
        self.assertEqual(r.shadow_settings.tree_light, 0)
        self.assertFalse(w.tree_picker.winfo_ismapped())
        # Show elevation shading is the View menu's tick: off greys the rest.
        w.show_box.invoke()
        self.pump(3)
        self.assertFalse(app.elevation_var.get())
        self.assertFalse(r.elevation_shading)
        self.assertFalse(w.picker.enabled)
        self.assertIn("disabled", same.state())
        self.assertFalse(p.find_withtag("shadow"))
        click(w.picker, 3)
        self.assertEqual(s.get("shadow_light"), 0, "greyed: no change")
        vm.invoke(tick)   # the tick turns it on again, and the window follows
        self.pump(3)
        self.assertTrue(w.picker.enabled)
        self.assertNotIn("disabled", same.state())
        self.assertTrue(p.find_withtag("shadow"))
        self.assertIs(s.get("elevation_shading"), True)
        # Esc closes it; the settings stay.
        w.event_generate("<Escape>")
        self.pump(3)
        self.assertIsNone(app.shading_window)
        self.assertEqual(s.get("tree_shading"), "same")

    def test_11_14_pattern_icons(self):
        from hexmap import pattern_draw
        from hexmap.icons import PATTERN
        from hexmap.patterns import mark_color
        from hexmap.legacy_ui import icon_editor as editor_module
        from hexmap.legacy_ui.menu_icons import icon_menu_image
        app, r = self.app, self.app.renderer
        app.set_mode(self.PAINT)
        d = app.doc
        d.new_map(self.GridSpec("Rectangle", True, 8, 6))
        app._sync_grid_controls()
        self.pump(3)
        h = sorted(d.grid_set)[len(d.grid_set) // 2]
        d.set_paint(h, "#8c7b6b")   # mountain's color, without its tag (11.15's pattern)
        mountain = d.palette_icon("p_pattern_mountain")
        self.assertEqual(mountain.shape, PATTERN)
        d.place_icon([h], mountain)
        app.map_view.zoom_to(60)
        app.map_view.center_on(h)
        self.pump(5)
        c = app.map_view.canvas
        items = r.icon_items.get(h, [])
        kinds = [c.type(i) for i in items]
        pillow = pattern_draw.pillow()
        if pillow:   # one picture per hex
            self.assertEqual(kinds, ["image"])
            name = c.itemcget(items[0], "image")
            w, hh = (int(c.tk.call("image", "width", name)),
                     int(c.tk.call("image", "height", name)))
            seen = {tuple(int(v) for v in c.tk.splitlist(c.tk.call(name, "get", x, y)))
                    for x in range(w) for y in range(hh)
                    if not int(c.tk.call(name, "transparency", "get", x, y))}
            self.assertIn((0x76, 0x62, 0x50), seen, "the marks, worked out darker")
            self.assertTrue(int(c.tk.call(name, "transparency", "get", 0, 0)),
                            "cut to the hex: its corner box is see-through")
        else:   # canvas lines on hexes this big
            self.assertTrue(kinds and set(kinds) <= {"line", "polygon"})
            self.assertEqual(c.itemcget(items[0], "fill"), "#766250")
        # Without Pillow: lines, and none on small hexes.
        pattern_draw._pillow = False
        try:
            r.redraw()
            self.pump(2)
            self.assertIn("line", [c.type(i) for i in r.icon_items[h]])
            app.map_view.zoom_to(20)
            self.wait(0.3)
            r.redraw()
            self.pump(2)
            self.assertLess(app.map_view.size, 24)
            self.assertNotIn(h, r.icon_items)
        finally:
            pattern_draw.reset()
        app.map_view.zoom_to(60)
        app.map_view.center_on(h)
        self.pump(5)
        # The icon editor: Color instead of Fill and Outline; worked out or your own.
        app.open_icon_editor(h)
        self.pump(5)
        ed = app.icon_editor
        try:
            self.assertEqual(ed.icon().shape, PATTERN)
            self.assertTrue(ed.pattern_cb.winfo_ismapped())
            self.assertFalse(any(w.winfo_ismapped() for w in ed.plain_rows))
            self.assertIn("disabled", ed.shape_cb.state())
            self.assertEqual(ed.shape_var.get(), "Pattern: mountain")
            self.assertEqual(ed.pattern_cb.get(), "Worked out (darker)")
            ed.pattern_cb.set("Worked out (lighter)")
            ed._on_pattern_color(None)
            self.pump(3)
            icon = d.cells[h].icons[0]
            self.assertEqual((icon.side, icon.fill), ("lighter", None))
            real = editor_module.colorchooser.askcolor
            editor_module.colorchooser.askcolor = lambda **kw: ((1, 2, 3), "#123456")
            try:
                ed.pattern_cb.set("Your own color")
                ed._on_pattern_color(None)
                self.pump(3)
            finally:
                editor_module.colorchooser.askcolor = real
            self.assertEqual(d.cells[h].icons[0].fill, "#123456")
            self.assertEqual(ed.pattern_cb.get(), "Your own color")
            ed.pattern_cb.set("Worked out (darker)")
            ed._on_pattern_color(None)
            self.pump(3)
            self.assertEqual((d.cells[h].icons[0].fill, d.cells[h].icons[0].side),
                             (None, "darker"))
            # Moved, sized, turned and mirrored like any icon.
            ed.vars["rotation"].set("30")
            ed._spun("rotation")
            ed.vars["flip_h"].set(True)
            ed._toggled("flip_h")
            self.pump(3)
            icon = d.cells[h].icons[0]
            self.assertEqual((icon.rotation, icon.flip_h, icon.shape), (30.0, True, PATTERN))
            # Other icons still show Fill and Outline.
            d.place_icon([h], d.palette_icon("p_star"))
            self.pump(3)
            ed.selected = d.cells[h].icons[-1].id
            ed.refresh()
            self.pump(2)
            self.assertFalse(ed.pattern_cb.winfo_ismapped())
            self.assertTrue(all(w.winfo_ismapped() for w in ed.plain_rows))
            self.assertNotIn("disabled", ed.shape_cb.state())
        finally:
            ed.close()
            self.pump(3)
        # The Icon Tool's strip and menus show the patterns on their swatches' colors.
        app.use_icon_palette("ipal_terrain_patterns")
        app.refresh_icon_palette_ui()
        self.pump(3)
        strip = app.icon_strip
        fills = {strip.canvas.itemcget(i, "fill") for i in strip.canvas.find_all()
                 if strip.canvas.type(i) == "polygon"}
        self.assertIn("#8c7b6b", fills, "mountain on its swatch")
        img = icon_menu_image(mountain, app.px, app.root)
        size = img.width()
        self.assertEqual(img.height(), size)
        mid = tuple(img.get(size // 2, size // 2))
        self.assertNotEqual(mid, (0, 0, 0))
        self.assertFalse(img.transparency_get(size // 2, size // 2))
        self.assertTrue(img.transparency_get(0, 0), "a hex: its corner is see-through")
        self.assertEqual(mark_color("#8c7b6b", "darker"), "#766250")
        app.use_icon_palette("ipal_shapes")
        app.refresh_icon_palette_ui()
        self.pump(2)

    def test_11_15_patterns_come_with_the_tags(self):
        from hexmap import pattern_draw
        app, r = self.app, self.app.renderer
        app.set_mode(self.PAINT)
        d = app.doc
        d.new_map(self.GridSpec("Rectangle", True, 8, 6))
        app._sync_grid_controls()
        self.pump(3)
        a, b, c = sorted(d.grid_set)[17:20]
        for h, pid in ((a, "pal_terrain"), (b, "pal_parchment")):   # mountain, and muted
            sw = next(s for s in d.palette(pid).swatches if s.name == "mountain")
            d.set_paint(h, sw.fill, link=(pid, sw.id))
        d.assign_tag([c], "t_village")
        d.assign_tag([c], "t_forest")   # by hand
        d.seal_history()
        app.map_view.zoom_to(60)
        app.map_view.center_on(b)
        self.pump(5)
        cv = app.map_view.canvas
        want = {a: (0x76, 0x62, 0x50), b: (0x78, 0x66, 0x51)}   # each from its own paint
        for h in (a, b, c):
            items = r.icon_items.get(h, [])
            self.assertTrue(items, h)
            if not pattern_draw.pillow():
                continue
            self.assertEqual([cv.type(i) for i in items], ["image"])
            if h in want:
                name = cv.itemcget(items[0], "image")
                w = int(cv.tk.call("image", "width", name))
                hh = int(cv.tk.call("image", "height", name))
                seen = {tuple(int(v) for v in cv.tk.splitlist(cv.tk.call(name, "get", x, y)))
                        for x in range(w) for y in range(hh)}
                self.assertIn(want[h], seen, h)
        # Hex details and the hover window name it, under the hex's own icons.
        app.selection.click(a)
        app.selection_changed()
        self.wait(0.3)
        lines = app.details.icon_list.get(0, "end")
        self.assertEqual(lines[-1], "mountain (from tag mountain)")
        self.assertIn("mountain (from mountain)", app.hex_parts(a)["icons"][0])
        self.assertIn("forest (from forest)", app.hex_parts(c)["icons"][0])
        # Undo takes the hand tag, and its pattern, away.
        d.undo()
        self.pump(3)
        self.assertIsNone(d.tag_pattern_info(c)[0])

    def test_11_16_inherited_icons(self):
        from hexmap.model import ERASE_INHERITED
        from hexmap.legacy_ui.map_view import SHIFT
        app, r = self.app, self.app.renderer
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        a, b = sorted(d.grid_set)[17:19]
        sw = next(s for s in d.palette("pal_terrain").swatches if s.name == "mountain")
        for h in (a, b):
            d.set_paint(h, sw.fill, link=("pal_terrain", sw.id))
        d.place_icon([a], d.palette_icon("p_star"))
        d.seal_history()
        app.map_view.zoom_to(50)
        app.map_view.center_on(a)
        self.pump(5)
        # Erase's options row: the box, ticked to start.
        app.tool_var.set("erase")
        app._on_tool_change()
        self.pump(3)
        legend = app.erase_legend
        box = legend.keep_box
        self.assertTrue(box.winfo_ismapped())
        self.assertEqual(" ".join(str(box.cget("text")).split()),
                         "Make inherited icons permanent?")
        self.assertTrue(app.keep_inherited_var.get())
        self.assertIsNotNone(getattr(box, "_tooltip", None))
        icons_tip = legend.chips["Icons"]._tooltip
        legend.show(SHIFT)
        self.assertNotIn("this hex only", icons_tip.current_text())
        # Ticked: Shift+click takes the hex's own icon; the mountain's pattern stays.
        self.click(a, state=SHIFT)
        self.assertEqual(d.cells[a].icons, [])
        self.assertEqual([i.label() for i, _s in d.shown_icons(a)], ["mountain"])
        # Unticked: it takes the pattern off this hex too, and the chip says so.
        box.invoke()
        self.pump(2)
        self.assertIs(app.settings.get("keep_inherited_icons"), False)
        self.assertIn(ERASE_INHERITED, app.map_view.erase_mode(SHIFT)[0])
        legend.show(SHIFT)
        self.assertIn("this hex only", icons_tip.current_text())
        self.click(a, state=SHIFT)
        self.assertEqual(d.shown_icons(a), [])
        self.assertNotIn(a, r.icon_items)
        self.assertIn(b, r.icon_items, "the other mountain keeps its pattern")
        self.assertEqual(d.cells[a].paint, sw.fill, "the paint and its tag stay")
        # Hex details lists it as taken off; Bring back shows it again (one step).
        app.tool_var.set("select")
        app._on_tool_change()
        app.selection.click(a)
        app.selection_changed()
        self.wait(0.3)
        form = app.details
        lines = form.icon_list.get(0, "end")
        self.assertEqual(lines, ("mountain (from tag mountain, taken off)",))
        form.icon_list.selection_set(0)
        form._sync_icon_buttons()
        self.assertEqual(form.delete_icon_button.cget("text"), "Bring back")
        form.delete_icon_button.invoke()
        self.wait(0.3)
        self.assertEqual([i.label() for i, _s in d.shown_icons(a)], ["mountain"])
        self.assertIn(a, r.icon_items)
        form.icon_list.selection_set(0)
        form._sync_icon_buttons()
        self.assertEqual(form.delete_icon_button.cget("text"), "Delete")
        self.assertIn("this hex only", form.delete_icon_button._tooltip.current_text())
        # The icon editor lists it with where it comes from, and takes it off too.
        app.open_icon_editor(a)
        self.pump(5)
        ed = app.icon_editor
        try:
            self.assertEqual(ed.layers.get(0, "end"), ("mountain (from tag mountain)",))
            ed.selected = ed._layer_ids()[0]
            ed.refresh()
            ed._delete()
            self.pump(3)
            self.assertEqual(d.shown_icons(a), [])
            self.assertEqual(ed.layers.get(0, "end"), ("mountain (from tag mountain, taken off)",))
            self.assertEqual(ed.layer_buttons["Delete"].cget("text"), "Bring back")
        finally:
            ed.close()
            self.pump(3)
        # Repainting with the swatch brings it back.
        d.set_paint(a, sw.fill, link=("pal_terrain", sw.id))
        self.pump(3)
        self.assertEqual([i.label() for i, _s in d.shown_icons(a)], ["mountain"])
        box.invoke()   # ticked again for the tests after this one
        self.pump(2)
        self.assertIs(app.settings.get("keep_inherited_icons"), True)

    # ------------------------------------------------------------ 11.17
    def test_11_17_started_as_the_launcher_starts_it(self):
        """The launcher starts main.py with what it is given (11.17): a Stage 10 map with
        warm ocean on a hex and a mountain hex, dropped on it, opens updated (changed, so
        the title has its *), the mountain showing its pattern and drop shadows on for a
        new user; saved again, the map says Stage 11."""
        import json as jsonlib
        import subprocess
        import textwrap
        import zipfile
        from hexmap import storage
        from hexmap.model import Document, starter_library
        d = Document(starter_library())
        d.new_map(self.GridSpec("Rectangle", True, 8, 6))
        sw = next(x for x in d.palette("pal_terrain").swatches if x.name == "mountain")
        d.set_paint((3, 2), sw.fill, link=("pal_terrain", sw.id))
        d.assign_tag([(2, 2)], "t_ocean")
        raw = storage.map_to_dict(d)
        raw["app"] = "Hexplore (stage 10)"
        for cell in raw["cells"]:
            if (cell["q"], cell["r"]) == (2, 2):
                cell["tags"] = ["t_warm_ocean"]   # a Stage 10 tag that went (11.01)
        path = os.path.join(TMP, "Stage 10 map.hexmap")
        with zipfile.ZipFile(path, "w") as zf:   # a .hexmap is a zip with map.json
            zf.writestr(storage.MAP_ENTRY, jsonlib.dumps(raw))
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # main.py as the launcher starts it (8.17), with Tk's main loop stopped after a
        # moment so the window can be read.
        script = textwrap.dedent(f"""
            import sys, time, tkinter
            sys.path.insert(0, {app_dir!r})
            sys.argv = ["main.py", {path!r}]
            from hexmap.legacy_ui import app as app_module
            made = []
            real_init = app_module.HexMapApp.__init__
            def init(self, *a, **k):
                real_init(self, *a, **k)
                made.append(self)
            app_module.HexMapApp.__init__ = init
            def mainloop(self, n=0):
                end = time.time() + 3
                while time.time() < end:
                    self.update()
                    time.sleep(0.01)
                app = made[0]
                doc = app.doc
                print("title:", self.title())
                print("tags:", sorted(doc.all_tags((2, 2))))
                print("icons:", [i.label() for i, _s in doc.shown_icons((3, 2))])
                print("shading:", app.elevation_var.get(), app.renderer.elevation_shading)
                self.destroy()
            tkinter.Tk.mainloop = mainloop
            import main
            main.main()
        """)
        env = dict(os.environ, HEXMAP_USER_DATA=os.path.join(TMP, "user_data_1117"))
        out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                             timeout=120, env=env, cwd=app_dir)
        self.assertIn("title: *Stage 10 map.hexmap - Hexplore", out.stdout, out.stderr)
        self.assertIn("tags: []", out.stdout, out.stderr)
        self.assertIn("icons: ['mountain']", out.stdout, out.stderr)
        self.assertIn("shading: True True", out.stdout, out.stderr)
        # Saved from this window, a map names its stage (the file stays version 2;
        # Stage 12 checks which, 12.17).
        self.fresh_map(self.GridSpec("Rectangle", True, 4, 3))
        saved = os.path.join(TMP, "Stage 11 map.hexmap")
        storage.write_map(saved, self.app.doc)
        with zipfile.ZipFile(saved) as zf:
            got = jsonlib.loads(zf.read(storage.MAP_ENTRY).decode("utf-8"))
        self.assertEqual((got["app"], got["version"]), (storage.APP_NAME, 2))

    # ------------------------------------------------------------ the end
    def test_11_99_settings_survive_a_restart(self):
        """Quit and start again: what Stage 11 remembers comes back, and the one-time
        updates don't run again."""
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 6, 5))
        self.mode(self.PAINT)
        # 11.05: Routes from other Levels off (Portals stay on).
        app.other_routes_var.set(False)
        app._on_other_levels()
        # 11.07: Bordering off in View > Routes in the Hover Window.
        app.hover_route_vars["bordering"].set(False)
        app._on_hover_routes()
        # 11.06: the Routes fold folded.
        if "routes" not in app.hover_folds:
            app.toggle_hover_fold("routes")
        folds = list(app.hover_folds)
        # 11.13: the Elevation Shading window's choices; 11.12: shading off is kept
        # (its one-time update ran already).
        app.open_shading_window()
        self.pump(5)
        win = app.shading_window
        win.picker.pick(4)
        win.width_var.set("same")
        win._set("shadow_width", "same")
        win.tree_kind_var.set("unique")
        win._on_tree_kind()
        self.pump(3)
        win.tree_picker.pick("above")
        win.close()
        self.pump(3)
        app.elevation_var.set(False)
        app._on_elevation_shading()
        # 11.16: Make inherited icons permanent? unticked.
        app.keep_inherited_var.set(False)
        app._on_keep_inherited()
        done_view = list(app.settings.get("view_updates"))
        done_library = list(app.settings.get("library_updates"))
        self.assertIn("stage11-shading-on", done_view)
        self.assertTrue({"stage11-water", "stage11-patterns"} <= set(done_library))
        app.quit()
        root = tk.Tk()
        root.geometry("1280x800+0+0")
        try:
            app2 = self.app_module.HexMapApp(root)
            for _ in range(40):
                root.update()
                time.sleep(0.005)
            s = app2.settings
            self.assertFalse(app2.other_routes_var.get())
            self.assertTrue(app2.other_portals_var.get())
            self.assertFalse(app2.renderer.other_routes)
            self.assertEqual({k: v.get() for k, v in app2.hover_route_vars.items()},
                             {"crossing": True, "bordering": False, "endpoints": True})
            self.assertEqual(app2.hover_folds, folds)
            self.assertFalse(app2.elevation_var.get(), "shading stays off")
            self.assertFalse(app2.renderer.elevation_shading)
            self.assertEqual((s.get("shadow_light"), s.get("shadow_width"),
                              s.get("tree_shading"), s.get("tree_light")),
                             (4, "same", "unique", "above"))
            settings = app2.shadow_settings()
            self.assertEqual((settings.light, settings.tree_light), (4, "above"))
            self.assertFalse(app2.keep_inherited_var.get())
            self.assertEqual(s.get("view_updates"), done_view)
            self.assertEqual(s.get("library_updates"), done_library)
            app2.open_shading_window()
            for _ in range(5):
                root.update()
            win2 = app2.shading_window
            self.assertEqual((win2.picker.light, win2.tree_picker.light), (4, "above"))
            self.assertEqual(win2.width_var.get(), "same")
            self.assertTrue(win2.tree_picker.winfo_ismapped())
            win2.close()
            app2.tool_var.set("erase")
            app2._on_tool_change()
            for _ in range(5):
                root.update()
            self.assertFalse(app2.erase_legend.keep_box.instate(["selected"]))
            app2.quit()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


if __name__ == "__main__":
    unittest.main()
