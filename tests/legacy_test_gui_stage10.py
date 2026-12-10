"""GUI test for Stage 10, one test per step (in order, on one window, like a person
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

TMP = tempfile.mkdtemp(prefix="hexmap-gui10-")
SETTLE = 0.9

try:
    import tkinter as tk
except ImportError:
    tk = None


class Stage10GuiTest(unittest.TestCase):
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

    def pick_tool(self, tool):
        self.app.tool_var.set(tool)
        self.app._on_tool_change()
        self.pump(3)

    def drag(self, hexes, state=0):
        """Press on the first hex, move through the others, let go on the last."""
        c = self.canvas
        x, y = self.xy(hexes[0])
        c.event_generate("<ButtonPress-1>", x=x, y=y, state=state)
        self.pump(2)
        for h in hexes[1:]:
            x, y = self.xy(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=state | 0x100)
            self.pump(2)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(4)

    # ------------------------------------------------------------ 10.01
    def test_10_01_tag_tool_gone_keys_and_gather(self):
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        # Seven tools, in order, in both toolbars; no Tag Tool row anywhere.
        self.assertEqual(list(app.tool_buttons),
                         ["select", "paint", "stamp", "move", "erase", "path", "link"])
        self.assertNotIn("tags", app.option_rows)
        self.assertNotIn("tags", app.annotate_bar.contexts)
        # The keys.
        for keysym, tool in (("2", "paint"), ("3", "stamp"), ("4", "move"), ("q", "erase"),
                             ("w", "path"), ("e", "link"), ("1", "select")):
            self.press(keysym)
            self.assertEqual(app.tool_var.get(), tool, keysym)
        self.press("r")
        self.assertEqual(app.tool_var.get(), "select", "R is free")
        self.press("W", state=0x1)   # Shift+W: the plain W's tool (S5-4)
        self.assertEqual(app.tool_var.get(), "path")
        self.pick_tool("select")
        # Picking a tag in the Tags tree picks no tool.
        app.tag_panel.select("t_forest")
        self.pump(3)
        self.assertEqual(app.tool_var.get(), "select")
        # Select: Ctrl+click toggles; Ctrl+drag adds every hex it passes over.
        self.click((1, 1))
        self.assertEqual(app.selection.hexes, {(1, 1)})
        self.click((2, 1), state=0x4)
        self.assertEqual(app.selection.hexes, {(1, 1), (2, 1)})
        origin = list(app.map_view.view.origin)
        self.drag([(1, 3), (2, 3), (5, 3)], state=0x4)   # a fast step skips (3, 3), (4, 3)
        self.assertEqual(app.selection.hexes,
                         {(1, 1), (2, 1), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3)})
        self.assertEqual(app.selection.anchor, (5, 3))
        self.assertEqual(list(app.map_view.view.origin), origin, "Ctrl+drag doesn't pan")
        # Hex details shows them all, so they can be tagged at once.
        self.assertEqual(len(app.details.targets()), 7)
        # A plain drag still pans.
        self.drag([(6, 5), (7, 5)])
        self.assertNotEqual(list(app.map_view.view.origin), origin)
        self.assertEqual(len(app.selection.hexes), 7)
        # Ctrl+Shift+drag still adds a box.
        c = self.canvas
        x0, y0 = self.xy((6, 5))
        x1, y1 = self.xy((7, 6))
        c.event_generate("<ButtonPress-1>", x=x0 - 3, y=y0 - 3, state=0x5)
        c.event_generate("<B1-Motion>", x=x1 + 3, y=y1 + 3, state=0x105)
        c.event_generate("<ButtonRelease-1>", x=x1 + 3, y=y1 + 3, state=0x5)
        self.pump(3)
        self.assertGreater(len(app.selection.hexes), 7)
        self.assertIn("drag to add every hex", app.tool_hint("select"))
        self.assertIn("drag with Select: add every hex", app.help_text())
        # At 1280 px: one row, every tool shows, and the Swatch Tool's strip has room.
        geometry = self.root.geometry()
        self.root.geometry("1280x800+0+0")
        app.use_palette("pal_terrain")
        self.pick_tool("paint")
        self.wait(0.4)
        try:
            row = app.tools_row
            right = max(w.winfo_x() + w.winfo_width() for w in row.winfo_children())
            self.assertLessEqual(right, row.winfo_width())
            self.assertGreaterEqual(app.strip.canvas.winfo_width(), app.strip.s * 3)
        finally:
            self.root.geometry(geometry)
            self.wait(0.4)
        self.pick_tool("select")

    # ------------------------------------------------------------ 10.02
    def test_10_02_the_new_names(self):
        from hexmap.paths import THROUGH
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        # The toolbar says Swatches, Icons, Routes and Portals; everywhere else "Tool".
        self.assertEqual([b.cget("text") for b in app.tool_buttons.values()],
                         ["Select", "Swatches", "Icons", "Move", "Erase", "Routes", "Portals"])
        for tool, tip in (("paint", "Swatch Tool (2)"), ("stamp", "Icon Tool (3)"),
                          ("path", "Route Tool (W)"), ("link", "Portal Tool (E)")):
            self.assertEqual(app.tool_buttons[tool].tooltip.current_text(), tip)
        self.mode(self.ANNOTATE)
        self.pick_tool("path")
        self.assertIn("ROUTE TOOL", app.annotate_bar.title.cget("text"))
        self.mode(self.PAINT)
        help_text = app.help_text()
        for words in ("2: Swatch Tool", "3: Icon Tool", "W: Route Tool", "E: Portal Tool",
                      "Route Tool: drag to draw a route", "Portal Tool: click a hex"):
            self.assertIn(words, help_text)
        labels = [app.edit_menu.entrycget(i, "label") for i in range(app.edit_menu.index("end") + 1)
                  if app.edit_menu.type(i) == "command"]
        self.assertIn("Route Palettes...", labels)   # Route Styles... until 10.07
        self.assertIn("Icon Tool", app.icon_panel.stamp_title.cget("text"))
        # A route's tags: the "route" badge and the hover window's "[route: ...]".
        sid = d.create_path_style("Lava flow", color="#e0502a", placement=THROUGH,
                                  tags=["t_hazardous"])
        d.draw_path(THROUGH, [(2, 2), (3, 2)], sid, name="Ashrun")
        d.seal_history()
        self.assertEqual(d.next_undo().label, "Draw route")
        app.go_to_hex((2, 2))
        self.wait(0.3)
        form = app.details
        self.assertIn("route", form.tag_tree.item("t_hazardous", "text"))
        self.assertIn("hazardous  [route: Ashrun (Lava flow)]", app.describe_hex((2, 2))[2])
        # Hex details' Portals section and its Portal... button; portal lines.
        self.assertIn("Portals", form.sections)
        self.assertNotIn("Links", form.sections)
        self.assertEqual(form.link_buttons[0].cget("text"), "Portal...")
        S = d.sheet.layer
        d.add_link((S, (2, 2)), (S, (5, 4)), one_way=True)
        self.wait(0.3)
        self.assertEqual(d.next_undo().label, "Make portal")
        self.assertEqual(form.link_list.get(0, "end"), ("Portal (one-way): Surface (5, 4)",))
        app.go_to_hex((5, 4))
        self.wait(0.3)
        self.assertEqual(form.link_list.get(0, "end"), ("Portal from Surface (2, 2)",))
        # The Portal Tool says portal too.
        self.pick_tool("link")
        self.click((1, 1))
        self.assertIn("Portal from", app.status_var.get())
        self.press("Escape")
        self.pick_tool("select")

    # ------------------------------------------------------------ 10.03
    def in_dialog(self, act, log):
        """Later, run act(window) on the newest window of the app (a modal dialog that
        is open by then), noting its class; errors are noted, not raised."""
        def go():
            wins = [w for w in self.root.winfo_children() if isinstance(w, tk.Toplevel)
                    and w.winfo_exists()]
            win = wins[-1] if wins else None
            log.append(type(win).__name__)
            try:
                act(win)
            except Exception as exc:   # noqa: BLE001 - shown by the test's assertions
                log.append(repr(exc))
                win.destroy()
        self.root.after(400, go)

    def test_10_03_one_tag_checklist(self):
        from hexmap.legacy_ui import tag_panel
        from hexmap.legacy_ui.icon_palette_dialog import IconTagsDialog
        from hexmap.legacy_ui.path_styles import PathStyleDialog
        from hexmap.legacy_ui.tag_checklist import WHERE_NOTE, TagChecklist, TagPicker
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        # Hex details' checklist is the shared widget, with its six buttons.
        self.assertIsInstance(app.details.checklist, TagChecklist)
        self.assertEqual([b.cget("text") for b in app.details.tag_buttons],
                         ["New...", "Child...", "Rename...", "Edit...", "Move...", "Delete..."])
        # Link icon to tag: the checklist, ticks only; the ticks apply on OK.
        from hexmap.icons import Icon
        icon = d.add_palette_icon(d.create_icon_palette("Mine"),
                                  Icon(id="p_mine10", shape="ring", name="Ring"))
        log = []

        def tick_and(ok):
            def act(win):
                picker = win.picker
                self.assertIsInstance(picker, TagPicker)
                self.assertEqual(picker.note.cget("text"), WHERE_NOTE)
                # No buttons beside it: ticks only.
                self.assertFalse([w for w in picker.winfo_children()
                                  if w.winfo_class() == "TButton"])
                tree = picker.tree
                tree.see("t_city")
                self.pump(2)
                x, y, w, h = tree.bbox("t_city")
                tree.event_generate("<Button-1>", x=x + w // 2, y=y + h // 2)
                self.pump(2)
                log.append(picker.value())
                log.append(str(tree.item("t_settlement", "image")[0]) ==
                           str(picker.checklist.images["implied"]))
                (win.ok if ok else win.cancel)()
            return act
        self.in_dialog(tick_and(False), log)
        app.link_icon_to_tags(icon)
        self.assertEqual(log[:3], ["IconTagsDialog", ["t_city"], True])
        self.assertEqual(d.palette_icon(icon).carried_tags, [], "Cancel changes nothing")
        log.clear()
        self.in_dialog(tick_and(True), log)
        app.link_icon_to_tags(icon)
        self.assertEqual(log[:3], ["IconTagsDialog", ["t_city"], True])
        self.assertEqual(d.palette_icon(icon).carried_tags, ["t_city"])
        # New route style: the same checklist.
        dlg = PathStyleDialog(app, "New route style", d.path_style("ps_road"))
        self.pump(3)
        self.assertIsInstance(dlg.tag_picker, TagPicker)
        dlg.tag_picker._toggle("t_hazardous")
        dlg.ok()
        self.assertEqual(dlg.result["tags"], ["t_hazardous"])
        # The palette editor: ticks on the selected swatch, each one undo step.
        pid = d.create_palette("Mine")
        sid = d.add_swatch(pid, "#336699", "blue")
        app.open_palette_manager()
        self.pump(5)
        pm = app.palette_manager
        pm.refresh(select=pid)
        pm.tree.selection_set(sid)
        self.pump(3)
        self.assertIsInstance(pm.tag_picker, TagPicker)
        pm.tag_picker._toggle("t_forest")
        self.assertEqual(d.swatches_by_link()[(pid, sid)].tags, ["t_forest"])
        self.assertEqual(d.next_undo().label, "Swatch tags")
        pm.close()
        self.pump(3)

        # A new tag nothing shows: the warning, its "Give it a look...", and Don't ask
        # again.
        answers = {"name": "explored", "advanced": False, "color": None}
        seen = []

        class FakeTagDialog:
            def __init__(self, parent, app, tag_id=None, parent_id=None, tick_text=None,
                         give_look=False):
                seen.append(("tag dialog", tag_id is not None, give_look))
                self.tag_id = tag_id

            def show(self):
                if self.tag_id is not None:   # Give it a look...: Cancel
                    return None
                return {"name": answers["name"], "scope": "library", "parent": None,
                        "color": answers["color"], "fields": [], "icon": None,
                        "photo": None, "movement": {}, "advanced": answers["advanced"],
                        "elevation": None, "obstructed": None}
        real = tag_panel.TagDialog
        tag_panel.TagDialog = FakeTagDialog
        try:
            def look(win):
                seen.append(win.title())
                win._answer("alt")
            self.in_dialog(look, seen)
            app.tag_panel.new_tag(None)
            explored = next(t for t in d.tags if d.tags[t].name == "explored")
            self.assertTrue(d.tag_is_quiet(explored))
            self.assertEqual(seen[1:3], ["NoticeDialog", "This tag won't show on the map"])
            self.assertEqual(seen[3], ("tag dialog", True, True), "the tag editor, Advanced")
            # A tag with a look: no warning.
            seen.clear()
            answers.update(name="faction", advanced=True, color="#aa3355")
            app.tag_panel.new_tag(None)
            self.assertEqual(seen, [("tag dialog", False, False)])
            # Don't ask again.
            seen.clear()
            answers.update(name="visited", advanced=False, color=None)

            def skip(win):
                win.skip_var.set(True)
                win.ok()
            self.in_dialog(skip, seen)
            app.tag_panel.new_tag(None)
            self.assertIn("quiet_tag", app.settings.get("dont_ask"))
            seen.clear()
            answers["name"] = "rumoured"
            app.tag_panel.new_tag(None)
            self.assertEqual(seen, [("tag dialog", False, False)], "asked no more")
            app.show_warnings_again()
            self.assertNotIn("quiet_tag", app.settings.get("dont_ask"))
        finally:
            tag_panel.TagDialog = real

    # ------------------------------------------------------------ 10.04
    def test_10_04_icon_pictures_in_menus(self):
        from hexmap.legacy_ui.menu_icons import icon_menu_image
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        app.set_stamp_icon("p_star")
        self.pick_tool("select")
        # The Icons section's Link icon to tag menu: its first item and every palette's
        # icons have their pictures, about the text's height, left of the name.
        m = app.icon_panel.link_menu
        start = time.perf_counter()
        app.icon_panel._fill_menu()
        first = time.perf_counter() - start
        self.assertTrue(m.entrycget(0, "label").startswith("The Icon Tool's icon (Star)"))
        self.assertTrue(m.entrycget(0, "image"))
        self.assertEqual(m.entrycget(0, "compound"), "left")
        subs = [m.nametowidget(m.entrycget(i, "menu")) for i in range(m.index("end") + 1)
                if m.type(i) == "cascade"]
        self.assertEqual(len(subs), len(d.all_icon_palettes()))
        for sub in subs:
            for i in range(sub.index("end") + 1):
                name = sub.entrycget(i, "image")
                self.assertTrue(name, sub.entrycget(i, "label"))
                size = (int(self.root.tk.call("image", "width", name)),
                        int(self.root.tk.call("image", "height", name)))
                self.assertEqual(size, (round(app.px(16)), round(app.px(16))))
        # Made once and kept: opening the menu again is quick.
        start = time.perf_counter()
        app.icon_panel._fill_menu()
        self.assertLess(time.perf_counter() - start, max(0.05, first / 2))
        star = d.palette_icon("p_star")
        self.assertIs(icon_menu_image(star, app.px, self.root),
                      icon_menu_image(star.copy(), app.px, self.root), "kept per look")
        # Around the icon the picture is see-through (the menu's row shows through), in
        # its middle it isn't.
        img = icon_menu_image(star, app.px, self.root)
        self.assertTrue(img.transparency_get(0, 0))
        mid = img.width() // 2
        self.assertFalse(img.transparency_get(mid, mid))
        # The icon editor's Add icon menu, too.
        h = (2, 2)
        d.set_paint(h, "#336699")
        app.go_to_hex(h)
        self.pump(3)
        app.open_icon_editor(h)
        self.pump(5)
        ed = app.icon_editor
        ed._fill_add_menu()
        sub = ed.add_menu.nametowidget(ed.add_menu.entrycget(0, "menu"))
        self.assertTrue(sub.entrycget(0, "image"))
        self.assertEqual(sub.entrycget(0, "compound"), "left")
        ed.close()
        self.pump(3)

    # ------------------------------------------------------------ 10.05
    def test_10_05_every_swatch_names_its_hexes(self):
        from hexmap.legacy_ui.tag_checklist import TagPicker
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        d.set_paint((3, 3), "#3a3a3a", link=("pal_underground", "sw_underground_cavern"))
        d.set_paint((4, 3), "air")
        self.pump(3)
        # The hover window and Hex details name them.
        self.assertEqual(app.describe_hex((3, 3))[0], "Cavern")
        self.assertEqual(app.describe_hex((4, 3))[0], "Air")
        app.go_to_hex((3, 3))
        self.wait(0.3)
        self.assertEqual(d.hex_title((3, 3)), ("Cavern", False))
        # The Placeholder Names window knows {swatch}: help, live example and test hex.
        app.open_placeholder_dialog()
        self.pump(5)
        win = app.naming_dialog
        self.assertIn("{swatch}", win.text_var.get())
        from hexmap.legacy_ui.naming_dialog import SYNTAX
        self.assertIn("{swatch} is the name of the swatch", SYNTAX)
        self.assertEqual(str(win.sel_name.cget("text")), "Cavern")
        win.text_var.set("Deep {swatch} | Hex")
        self.wait(0.4)
        self.assertEqual(str(win.sel_name.cget("text")), "Deep Cavern")
        win.text_var.set("{biome:2} | {swatch:1}")
        self.wait(0.4)
        self.assertIn("one category per template", str(win.error.cget("text")))   # {swatch:1}: a tag
        win.text_var.set("{biome:2}| Hex")
        self.wait(0.4)
        self.assertIsInstance(win.test_picker, TagPicker)
        win.test_picker._toggle("t_swamp")
        self.wait(0.3)
        self.assertEqual(str(win.test_name.cget("text")), "Swamp")
        win.close()
        self.pump(3)

    # ------------------------------------------------------------ 10.06
    def test_10_06_route_palettes(self):
        import json
        import tkinter as tk
        from types import SimpleNamespace
        from hexmap.paths import THROUGH
        from hexmap.legacy_ui.path_tool import path_menu
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.pick_tool("path")
        self.pump(3)
        # The strip shows the route palette on show (10.07): Overworld Routes to start.
        names = [st.name for st in app.path_bar.strip.items()]
        self.assertEqual(names, ["River", "Stream", "Road", "Trail", "Canal", "Sea route",
                                 "Wall"])
        app.set_path_style("ps_tunnel")
        self.assertIn("Collapsed passage", [st.name for st in app.path_bar.strip.items()])
        self.assertEqual(app.path_kind_var.get(), THROUGH, "the tunnel runs through hexes")
        # A new style goes to yours, saved in user_data/route_palettes.json.
        sid = d.create_path_style("Lava flow", tags=["t_hazardous"])
        self.pump(3)
        with open(app.route_palette_file.path, encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved["format"], "hexmap-route-palettes")
        self.assertIn("Lava flow", [st["name"] for p in saved["palettes"] for st in p["styles"]])
        # Right-click a route: Change style has a submenu for each route palette.
        pid = d.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_tunnel")
        self.pump(3)
        menus = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: menus.append(m)
        try:
            path_menu(app.map_view, d.paths[pid], SimpleNamespace(x_root=0, y_root=0))
        finally:
            tk.Menu.tk_popup = real_popup
        menu = menus[0]
        i = next(i for i in range(menu.index("end") + 1)
                 if menu.type(i) == "cascade" and menu.entrycget(i, "label") == "Change style")
        styles = menu.nametowidget(menu.entrycget(i, "menu"))
        subs = [styles.entrycget(j, "label") for j in range(styles.index("end") + 1)]
        self.assertEqual(subs[:4], ["Overworld Routes", "Muted Overworld Routes",
                                    "Underground Routes", "Muted Underground Routes"])
        self.assertIn("My Routes", subs)
        under = styles.nametowidget(styles.entrycget(2, "menu"))
        self.assertEqual(under.entrycget(1, "label"), "Tunnel")
        under.invoke(2)   # Mine track
        self.pump(2)
        self.assertEqual(d.paths[pid].style, "ps_mine_track")
        menu.destroy()
        # Annotate draws routes but leaves route palettes to Paint.
        self.mode(self.ANNOTATE)
        n = len(d.all_path_styles())
        app.new_path_style()
        self.assertEqual(len(d.all_path_styles()), n)
        self.mode(self.PAINT)
        d.delete_path(pid)
        d.delete_path_style(sid)
        app.set_path_style("ps_river")
        self.pick_tool("select")
        self.pump(3)

    # ------------------------------------------------------------ 10.07
    def test_10_07_route_palettes_in_the_toolbar(self):
        import tkinter as tk
        from types import SimpleNamespace
        from hexmap.paths import THROUGH
        from hexmap.legacy_ui import path_styles
        from hexmap.legacy_ui.dialogs import StringDialog
        from hexmap.legacy_ui.path_styles import PathStyleDialog
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        self.pick_tool("path")
        app.use_route_palette("rp_overworld")
        app.set_path_style("ps_river")
        self.pump(3)
        bar = app.path_bar
        values = list(bar.palette_cb.cget("values"))
        self.assertEqual(values[:4], ["Overworld Routes", "Muted Overworld Routes",
                                      "Underground Routes", "Muted Underground Routes"])
        self.assertEqual(values[-1], "Edit route palettes...")
        self.assertEqual(bar.palette_cb.get(), "Overworld Routes")
        self.assertEqual(len(bar.strip.items()), 7)
        # Picking a route palette: the strip follows, its River twin is picked, the swatch
        # palette stays, and the choice is kept in the settings.
        swatches = d.active_palette
        bar.palette_cb.current(1)
        bar.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(3)
        self.assertEqual(app.route_palette, "rp_muted_overworld")
        self.assertEqual(app.settings.get("route_palette"), "rp_muted_overworld")
        self.assertEqual(app.path_style, "ps_muted_river")
        self.assertEqual([st.id for st in bar.strip.items()][0], "ps_muted_river")
        self.assertEqual(d.active_palette, swatches, "picked apart from the swatch palette")
        self.assertEqual(app.annotate_bar.path_bar.palette_cb.get(), "Muted Overworld Routes")
        # Shift+wheel steps through the strip on show, wrapping round.
        app.step_path_style(-1)
        self.assertEqual(app.path_style, "ps_muted_wall")
        app.step_path_style(1)
        self.assertEqual(app.path_style, "ps_muted_river")
        # The + on a built-in palette offers an editable copy first, then New route style.
        asked = []
        real_ask, real_show = path_styles.messagebox.askyesno, PathStyleDialog.show
        path_styles.messagebox.askyesno = lambda title, text, **kw: asked.append(text) or True
        PathStyleDialog.show = lambda self: {
            "name": "Lava flow", "color": "#e0502a", "width": 0.2, "line": "wavy",
            "shape": "curved", "border": False, "border_color": "#2b2f36",
            "placement": THROUGH, "tags": ["t_hazardous"]}
        try:
            bar.strip.plus._click(SimpleNamespace(x=2, y=2))
        finally:
            path_styles.messagebox.askyesno, PathStyleDialog.show = real_ask, real_show
        self.pump(3)
        self.assertIn("Muted Overworld Routes (copy)", asked[0])
        copy = d.route_palette(app.route_palette)
        self.assertEqual(copy.name, "Muted Overworld Routes (copy)")
        self.assertEqual(copy.styles[-1].name, "Lava flow")
        self.assertEqual(app.path_style, copy.styles[-1].id, "picked")
        self.assertEqual(bar.palette_cb.get(), "Muted Overworld Routes (copy)")
        self.assertEqual(d.next_undo().label, "New route style")
        # On your own palette the + goes straight to New route style.
        asked.clear()
        path_styles.messagebox.askyesno = lambda title, text, **kw: asked.append(text) or True
        PathStyleDialog.show = lambda self: dict(self.values(), name="Cinder path")
        try:
            bar.strip.plus._click(SimpleNamespace(x=2, y=2))
        finally:
            path_styles.messagebox.askyesno, PathStyleDialog.show = real_ask, real_show
        self.pump(3)
        self.assertEqual(asked, [])
        self.assertEqual(copy.styles[-1].name, "Cinder path")
        # Editing a built-in style edits it in your copy of its palette (reused).
        app.use_route_palette("rp_muted_overworld")
        self.pump(2)
        real_confirm = app.confirm
        app.confirm = lambda *a: asked.append(a) or True
        PathStyleDialog.show = lambda self: dict(self.values(), width=0.3)
        try:
            path_styles.edit_style(app, "ps_muted_river")
        finally:
            app.confirm, PathStyleDialog.show = real_confirm, real_show
        self.pump(3)
        self.assertEqual(asked, [], "the copy you have is used")
        self.assertEqual(copy.style(app.path_style).name, "River")
        self.assertEqual(copy.style(app.path_style).width, 0.3)
        self.assertEqual(d.path_style("ps_muted_river").width, 0.16, "the built-in stays")
        self.assertEqual(app.route_palette, copy.id)
        # Right-click a style: Edit style..., Rename..., Delete.
        menus = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: menus.append(
            [(m.entrycget(i, "label"), m.entrycget(i, "state")) for i in range(3)])
        try:
            a, b = bar.strip._spans[0]
            app.path_style_menu(bar.strip, SimpleNamespace(x=(a + b) / 2 - bar.strip.canvas
                                                           .canvasx(0), y=5, x_root=0,
                                                           y_root=0))
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertEqual(menus[0], [("Edit style...", "normal"), ("Rename...", "normal"),
                                    ("Delete", "normal")])
        # Edit > Route Palettes...: from the dropdown's last entry.
        bar.palette_cb.current(len(values))
        bar.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(5)
        win = app.route_palettes_window
        self.assertIsNotNone(win)
        self.assertEqual(bar.palette_cb.get(), "Muted Overworld Routes (copy)", "name back")
        self.assertIn("▸ Muted Overworld Routes (copy)", win.list.get(0, "end"))
        self.assertIn("(built-in)", win.list.get(0))
        self.assertEqual(win.title_label.cget("text"), "Muted Overworld Routes (copy)")
        self.assertEqual(win.tree.get_children()[-1], copy.styles[-1].id)
        # New..., Rename..., Up and Delete.
        names = iter(["Lava lands", "Fire lands"])
        real_string = StringDialog.show
        StringDialog.show = lambda self: next(names)
        try:
            win._new()
            self.pump(3)
            self.assertEqual(win.selected().name, "Lava lands")
            win._rename()
            self.pump(3)
        finally:
            StringDialog.show = real_string
        fire = win.selected()
        self.assertEqual(fire.name, "Fire lands")
        self.assertEqual(d.next_undo().label, "Rename route palette")
        win._move(-1)
        self.pump(3)
        self.assertEqual([p.name for p in d.all_route_palettes()][-2:],
                         ["Fire lands", "Muted Overworld Routes (copy)"])
        self.assertTrue(win.buttons["style New style..."].instate(["!disabled"]))
        win._use()
        self.pump(3)
        self.assertEqual(app.route_palette, fire.id)
        self.assertEqual(bar.strip.items(), [])
        app.confirm = lambda *a: True
        try:
            win._delete()
        finally:
            app.confirm = real_confirm
        self.pump(3)
        self.assertIsNone(d.route_palette(fire.id))
        self.assertEqual(app.route_palette, d.route_palette_of(app.path_style).id,
                         "the picked style's palette comes on show")
        # A built-in palette: read-only.
        win.list.selection_clear(0, "end")
        win.list.selection_set(2)
        win._show()
        for name in ("Rename...", "Delete", "style New style..."):
            self.assertTrue(win.buttons[name].instate(["disabled"]), name)
        # Annotate picks route palettes (no Edit entry) and the manager closes.
        self.mode(self.ANNOTATE)
        self.assertIsNone(app.route_palettes_window)
        abar = app.annotate_bar.path_bar
        self.assertNotIn("Edit route palettes...", abar.palette_cb.cget("values"))
        abar.palette_cb.current(2)
        abar.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(3)
        self.assertEqual(app.route_palette, "rp_underground")
        n = len(d.all_path_styles())
        app.new_path_style()
        self.assertEqual(len(d.all_path_styles()), n, "made in Paint only")
        self.mode(self.PAINT)
        d.delete_route_palette(copy.id)
        app.use_route_palette("rp_overworld")
        app.set_path_style("ps_river")
        self.pick_tool("select")
        self.pump(3)

    # ------------------------------------------------------------ 10.08
    def test_10_08_the_route_tool_only_draws(self):
        import tkinter as tk
        from types import SimpleNamespace
        from hexmap.colors import HOVER
        from hexmap.paths import BETWEEN, THROUGH
        from hexmap.legacy_ui.path_tool import click_zone, route_reach
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        mv, c = app.map_view, self.canvas
        self.pick_tool("path")
        app.use_route_palette("rp_overworld")
        app.set_path_style("ps_road")
        app.path_kind_var.set(THROUGH)
        self.drag([(2, 3), (3, 3), (4, 3), (5, 3)])
        [road] = d.sheet_paths()
        (x0, y0), (x1, y1) = mv.renderer.path_screen(road)[1:3]
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        zone = click_zone(mv)
        edge = route_reach(d.path_style("ps_road"), mv.size)
        self.assertGreaterEqual(zone, app.px(10))

        def move(x, y, state=0):
            c.event_generate("<Motion>", x=int(round(x)), y=int(round(y)), state=state)
            self.pump(2)
        def shown():   # the outline is one line, hidden when no route is lit
            return [i for i in c.find_withtag("route-lit") if c.itemcget(i, "state") != "hidden"]
        # The route under the pointer lights up, within its click zone.
        move(mx, my + edge + zone - 2)
        self.assertEqual(mv.renderer.lit_route, road.id)
        self.assertTrue(shown())
        self.assertEqual(c.itemcget(shown()[0], "fill"), HOVER)
        self.assertLess(c.find_all().index(shown()[0]),
                        c.find_all().index(c.find_withtag("paths")[0]),
                        "under the route's own line")
        move(mx, my + edge + zone + 6)
        self.assertIsNone(mv.renderer.lit_route)
        self.assertFalse(shown())
        move(mx, my + 3)
        self.pick_tool("select")
        self.assertFalse(shown(), "only with the Route Tool")
        self.pick_tool("path")
        self.assertTrue(shown())
        # Right-click within the zone: its name, Rename... and Change style; no Delete.
        labels = []
        real_popup = tk.Menu.tk_popup
        tk.Menu.tk_popup = lambda m, x, y: labels.extend(
            m.entrycget(i, "label") for i in range(m.index("end") + 1)
            if m.type(i) in ("command", "cascade"))
        try:
            ev = SimpleNamespace(x=mx, y=my + edge + zone - 2, x_root=0, y_root=0,
                                 num=2 if app.is_mac else 3)
            mv._on_pan_press(ev)
            mv._on_pan_release(ev)
        finally:
            tk.Menu.tk_popup = real_popup
        self.assertEqual(labels, ["Road", "Rename...", "Change style"])
        # Shift+drag across it draws (Erase deletes routes now): nothing is cut.
        app.path_kind_var.set(BETWEEN)
        self.drag([(3, 2), (3, 4)], state=0x1)
        self.assertEqual(d.paths[road.id].points, [(2, 3), (3, 3), (4, 3), (5, 3)])
        self.assertNotIn("Cut route", [e.label for e in d.history.undo_stack])
        # A drag starting near the road's end (within its zone, off its point) extends it
        # in its own kind and style, whatever the switch says.
        ex, ey = mv.renderer.path_screen(d.paths[road.id])[-1]
        n = len(d.paths)
        c.event_generate("<ButtonPress-1>", x=int(ex + zone - 3), y=int(ey))
        self.pump(2)
        for h in ((6, 3), (7, 3)):
            x, y = self.xy(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=0x100)
            self.pump(2)
        c.event_generate("<ButtonRelease-1>", x=x, y=y)
        self.pump(4)
        self.assertEqual(len(d.paths), n)
        self.assertEqual(d.paths[road.id].points[-2:], [(6, 3), (7, 3)])
        self.assertEqual(d.next_undo().label, "Extend route")
        # Annotate lights routes up too; Showcase doesn't.
        self.mode(self.ANNOTATE)
        # Away from the Between route drawn above; the view may have moved.
        (x0, y0), (x1, y1) = mv.renderer.path_screen(road)[3:5]
        move((x0 + x1) / 2, (y0 + y1) / 2 + 2)
        self.assertEqual(mv.renderer.lit_route, road.id)
        self.mode(self.SHOWCASE)
        (x0, y0), (x1, y1) = mv.renderer.path_screen(road)[3:5]
        move((x0 + x1) / 2, (y0 + y1) / 2 + 2)
        self.assertIsNone(mv.renderer.lit_route)
        self.mode(self.PAINT)
        self.pick_tool("select")
        self.pump(3)

    # ------------------------------------------------------------ 10.09
    def test_10_09_erase_routes_on_alt(self):
        from hexmap.colors import ERASE
        from hexmap.paths import BETWEEN, THROUGH, hex_corners
        from hexmap.legacy_ui.erase_legend import CHIPS
        from hexmap.legacy_ui.path_tool import corner_point
        from hexmap.legacy_ui.theme import FIELD
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        mv, c, r = app.map_view, self.canvas, app.renderer
        alt, ctrl, shift = 0x8, 0x4, 0x1   # X11's bits
        ring = hex_corners((4, 4))
        river = d.draw_path(BETWEEN, ring[:5], "ps_river")
        road = d.draw_path(THROUGH, [(1, 2), (2, 2), (3, 2), (4, 2), (5, 2)], "ps_road")
        d.set_paint((7, 5), "#3e8a45")
        d.seal_history()
        self.pick_tool("erase")
        legend = app.erase_legend

        def lit():
            return [n for n in CHIPS if str(legend.chips[n].cget("bg")) != FIELD]

        def move(x, y, state):
            c.event_generate("<Motion>", x=int(round(x)), y=int(round(y)), state=state)
            self.pump(2)
        # Alt held over the road: no hex outline; the road lit in the erase color.
        (ax, ay), (bx, by) = self.xy((2, 2)), self.xy((3, 2))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        move(mx, my + 3, alt)
        self.assertEqual((legend.mode[0], lit()), ("Delete route", ["Routes"]))
        self.assertIsNone(r.hover_color)
        self.assertFalse([i for i in c.find_withtag("hover") if c.type(i) == "polygon"])
        self.assertEqual((r.lit_route, r.lit_color), (road, ERASE))
        move(*self.xy((7, 6)), alt)
        self.assertIsNone(r.lit_route, "nothing lights where no route is near")
        move(mx, my + 3, 0)
        self.assertIsNone(r.lit_route, "only with Alt")
        self.assertEqual(r.hover_color, ERASE)
        # Alt+click on the road: the whole route goes, one undo step; hexes stay.
        c.event_generate("<ButtonPress-1>", x=int(mx), y=int(my + 3), state=alt)
        c.event_generate("<ButtonRelease-1>", x=int(mx), y=int(my + 3), state=alt)
        self.pump(3)
        self.assertNotIn(road, d.paths)
        self.assertEqual(d.next_undo().label, "Delete route")
        self.assertEqual(d.cells[(7, 5)].paint, "#3e8a45")
        d.undo()
        self.assertIn(road, d.paths)
        # Alt+drag across the road's middle: only the sections it touches, split in two.
        c.event_generate("<ButtonPress-1>", x=int(mx), y=int(my - 25), state=alt)
        for dy in (-12, 0, 12, 25):
            c.event_generate("<B1-Motion>", x=int(mx), y=int(my + dy), state=alt | 0x100)
            self.pump(1)
        self.assertTrue(c.find_withtag("path-draft"), "marked in the erase color")
        self.assertEqual(c.itemcget(c.find_withtag("path-draft")[0], "fill"), ERASE)
        c.event_generate("<ButtonRelease-1>", x=int(mx), y=int(my + 25), state=alt)
        self.pump(3)
        self.assertEqual(d.next_undo().label, "Erase route sections")
        pieces = sorted(p.points for p in d.sheet_paths() if p.kind == THROUGH)
        self.assertEqual(pieces, [[(1, 2), (2, 2)], [(3, 2), (4, 2), (5, 2)]])
        d.undo()
        # Esc cancels an Alt+drag.
        c.event_generate("<ButtonPress-1>", x=int(mx), y=int(my - 25), state=alt)
        c.event_generate("<B1-Motion>", x=int(mx), y=int(my + 25), state=alt | 0x100)
        self.pump(2)
        app.escape()
        c.event_generate("<ButtonRelease-1>", x=int(mx), y=int(my + 25), state=alt)
        self.pump(3)
        self.assertEqual(len(d.paths[road].points), 5)
        self.assertFalse(c.find_withtag("path-draft"))
        # Alt+drag along the river (Between): its sections near the track go.
        pts = [corner_point(mv, x) for x in ring[1:3]]
        c.event_generate("<ButtonPress-1>", x=int(pts[0][0]), y=int(pts[0][1]), state=alt)
        c.event_generate("<B1-Motion>", x=int(pts[1][0]), y=int(pts[1][1]), state=alt | 0x100)
        c.event_generate("<ButtonRelease-1>", x=int(pts[1][0]), y=int(pts[1][1]), state=alt)
        self.pump(3)
        self.assertNotEqual(sum(len(p.points) for p in d.sheet_paths() if p.kind == BETWEEN), 5)
        d.undo()
        # Ctrl+Shift+Alt+click on a hex the river runs along: everything, and the river.
        self.click((4, 4), state=ctrl | shift | alt)
        self.assertNotIn(river, d.paths)
        self.assertIn(road, d.paths)
        self.assertEqual(d.next_undo().label, "Erase everything")
        d.undo()
        self.assertIn(river, d.paths)
        # Annotate erases routes too; Showcase doesn't.
        self.mode(self.ANNOTATE)
        self.pick_tool("erase")
        (ax, ay), (bx, by) = self.xy((2, 2)), self.xy((3, 2))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        c.event_generate("<ButtonPress-1>", x=int(mx), y=int(my + 2), state=alt)
        c.event_generate("<ButtonRelease-1>", x=int(mx), y=int(my + 2), state=alt)
        self.pump(3)
        self.assertNotIn(road, d.paths)
        d.undo()
        self.mode(self.PAINT)
        self.pick_tool("select")
        self.pump(3)

    # ------------------------------------------------------------ 10.10
    def test_10_10_the_hover_window(self):
        from hexmap.model import FieldDef
        from hexmap.legacy_ui.hover import SECTIONS
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        mv, c, card = app.map_view, self.canvas, app.map_view.hover_card
        h = (4, 3)
        d.set_paint(h, "#3a3a3a", link=("pal_underground", "sw_underground_cavern"))
        d.set_notes([h], "Damp, and the walls echo.")
        d.set_attachment([h], "https://example.com/caves")
        d.assign_tag([h], "t_village")
        d.add_local_field([h], FieldDef("f_depth", "Depth", "number"))
        d.set_field([h], "f_depth", 40)
        d.place_icon([h], d.palette_icon("p_star"))
        # 11.06 put Routes and Portals between Coordinates and Tags & Fields.
        self.assertEqual([k for k, _n in SECTIONS],
                         ["coords", "routes", "portals", "tags", "icons"])
        for key in list(app.hover_folds):   # start unfolded
            app.toggle_hover_fold(key)
        x, y = self.xy(h)
        c.event_generate("<Motion>", x=x, y=y)
        self.pump(3)
        # The order: the name, the notes and attachment, then the three folds.
        self.assertEqual(c.itemcget(card.title, "text"), "Cavern")
        self.assertEqual(c.itemcget(card.body, "text"),
                         "Damp, and the walls echo.\nAttachment: https://example.com/caves")
        tags = card.section_text("tags").split("\n")
        self.assertEqual(tags[:2], ["settlement > village",
                                    "underground > cavern  [color: cavern (Underground)]"])
        self.assertEqual(tags[2:], ["Elevation: 0", "Obstructed View?: No", "Depth: 40"],
                         "Elevation, Obstructed View?, then the other fields")
        # 11.15: the cavern tag's pattern, under the Star.
        self.assertEqual(card.section_text("icons"), "Star, cavern (from cavern)")
        self.assertTrue(card.section_text("coords").startswith("axial 4,3"))
        ys = [c.coords(card.sections[k][1])[1] for k in ("coords", "tags", "icons")]
        self.assertEqual(ys, sorted(ys), "Coordinates, Tags & Fields, Icons")
        self.assertLess(c.bbox(card.body)[3], ys[0], "the notes come before the folds")
        # A click on a fold row folds it: just its title; it never reaches the map.
        self.pick_tool("paint")
        app.set_fill("#e57373")
        self.pick_tool("paint")
        sel = set(app.selection.hexes)
        x0, y0, x1, y1 = card._rows["tags"]
        rx, ry = int(x0 + 30), int((y0 + y1) / 2)
        c.event_generate("<Motion>", x=rx, y=ry)
        self.pump(2)
        self.assertEqual(c.itemcget(card.title, "text"), "Cavern", "it keeps its hex")
        under = mv.view.hex_at(rx, ry)
        before = d.cells.get(under).paint if d.cells.get(under) else None
        n = len(d.history.undo_stack)
        c.event_generate("<ButtonPress-1>", x=rx, y=ry)
        c.event_generate("<ButtonRelease-1>", x=rx, y=ry)
        self.pump(3)
        self.assertEqual(app.hover_folds, ["tags"])
        self.assertEqual(c.itemcget(card.sections["tags"][2], "state"), "hidden")
        self.assertEqual(c.itemcget(card.sections["tags"][1], "state"), "normal",
                         "a folded one shows its title")
        self.assertEqual(len(d.history.undo_stack), n, "the Swatch Tool didn't paint")
        self.assertEqual(d.cells.get(under).paint if d.cells.get(under) else None, before)
        self.assertEqual(set(app.selection.hexes), sel)
        self.assertEqual(app.settings.get("hover_folds"), ["tags"])
        # Icons fold too, separately.
        x0, y0, x1, y1 = card._rows["icons"]
        c.event_generate("<ButtonPress-1>", x=int(x0 + 30), y=int((y0 + y1) / 2))
        c.event_generate("<ButtonRelease-1>", x=int(x0 + 30), y=int((y0 + y1) / 2))
        self.pump(2)
        self.assertEqual(app.hover_folds, ["tags", "icons"])
        # Docked: the same folds; a click on its row folds both.
        app.dock_hover()
        self.pump(5)
        panel = app.hover_panel
        self.assertEqual(panel.folded, {"tags", "icons"})
        self.assertFalse(panel.sections["tags"][2].winfo_ismapped())
        self.assertTrue(panel.sections["tags"][0].winfo_ismapped())
        self.assertTrue(panel.sections["coords"][2].winfo_ismapped())
        panel.sections["coords"][0].event_generate("<Button-1>")
        self.pump(3)
        self.assertEqual(app.hover_folds, ["coords", "tags", "icons"])
        self.assertEqual(card.folded, {"coords", "tags", "icons"})
        self.assertFalse(panel.sections["coords"][2].winfo_ismapped())
        app.undock_hover()
        self.pump(5)
        for key in ("coords", "icons"):
            app.toggle_hover_fold(key)
        self.assertEqual(app.hover_folds, ["tags"])
        self.pick_tool("select")
        self.pump(3)

    # ------------------------------------------------------------ 10.11
    def test_10_11_scales_section_and_unstashing(self):
        from hexmap.legacy_ui.popout import FLOAT
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 9, 7))
        app.reset_panel_layout()
        self.pump(5)
        order = app.section_order
        self.assertEqual(order.index("Scales"), order.index("Layers") + 1)
        sec = app.sections["Scales"]
        self.assertFalse(sec.collapsed, "open by default")
        self.assertIn("Scales", app.docked_sections())
        panel = app.scales_panel
        self.assertTrue(str(panel.scale_tree).startswith(str(sec.body)))
        self.assertEqual(len(panel.scale_tree.get_children()), len(d.scales))
        self.assertFalse(hasattr(app.layers_panel, "scale_tree"))
        texts = []
        for w in (sec.body,) + tuple(sec.body.winfo_children()):
            for c in w.winfo_children():
                try:
                    texts.append(str(c.cget("text")))
                except Exception:
                    pass
        for want in ("Rename...", "Size...", "Add larger", "Add smaller", "Remove largest",
                     "Remove smallest"):
            self.assertIn(want, texts)
        self.assertIn("Alt+click a hex", panel.scale_note.full)
        # The Advanced fold says just "Advanced", on or off.
        panel.around_var.set(True)
        panel._around_changed()
        self.assertEqual(panel.adv_head.cget("text"), "Advanced")
        panel.around_var.set(False)
        panel._around_changed()
        self.assertEqual(panel.adv_head.cget("text"), "Advanced")
        # Its own stash button and symbol.
        app.stash.stash("section:Scales")
        self.pump(3)
        from hexmap.legacy_ui.symbols import symbol_icon
        b = app.stash.buttons["section:Scales"]
        self.assertEqual(symbol_icon(b.symbol, b.boxed), "stash-scales")
        app.stash.unstash("section:Scales")
        self.pump(3)
        self.assertEqual(app.docked_sections().index("Scales"),
                         app.docked_sections().index("Layers") + 1)
        # Stashed while popped out (how the user's Overlays was saved): unstashing puts
        # it back in the left panel, never floating; the same for Find and Tag priority.
        for title in ("Overlays on selected hex", "Find", "Tag priority"):
            key = "section:" + title
            if app.stash.is_stashed(key):
                app.stash.unstash(key)
            pop = app.popouts[key]
            pop.pop(FLOAT)
            self.pump(3)
            app.stash.stash(key)
            self.pump(3)
            self.assertIsNone(pop.kind, title)
            app.stash.unstash(key)
            self.pump(3)
            self.assertIsNone(pop.kind, title)
            self.assertFalse(pop.floater.visible, title)
            self.assertIn(title, app.docked_sections())
        app.reset_panel_layout()
        self.pump(5)

    # ------------------------------------------------------------ 10.12
    def drag_divider(self, div, dx):
        x0, y0 = div.winfo_rootx() + 2, div.winfo_rooty() + 40
        div.event_generate("<ButtonPress-1>", x=2, y=40, rootx=x0, rooty=y0)
        div.event_generate("<B1-Motion>", x=2 + dx, y=40, rootx=x0 + dx, rooty=y0,
                           state=0x100)
        div.event_generate("<ButtonRelease-1>", x=2 + dx, y=40, rootx=x0 + dx, rooty=y0,
                           state=0x100)
        self.pump(5)

    def hidden_in(self, panel):
        """Every widget of a side panel that sticks out past the panel's visible width,
        got less width than it asks for (its text or picture cut), or got no room at
        all; as (kind, widget) pairs."""
        out = []

        def viewable(w):
            try:
                return bool(w.winfo_viewable())
            except tk.TclError:
                return False

        def check(root, x0, x1):
            todo = [root]
            while todo:
                w = todo.pop()
                todo.extend(w.winfo_children())
                if w is root:
                    continue
                if not viewable(w):
                    if (w.winfo_manager() in ("pack", "grid") and viewable(w.master)
                            and not w.winfo_ismapped()):
                        out.append(("no room", w))
                    continue
                left, width = w.winfo_rootx(), w.winfo_width()
                if width <= 1:
                    continue
                # A list inside a scrolling frame: its own visible part counts.
                lo, hi = x0, x1
                p = w.master
                while p is not None and p is not root:
                    if p.winfo_class() == "Canvas" and getattr(p.master, "_canvas", None) is p:
                        lo, hi = max(lo, p.winfo_rootx()), min(hi, p.winfo_rootx() + p.winfo_width())
                    p = p.master
                if left < lo - 1 or left + width > hi + 1:
                    out.append(("outside", w))
                elif (w.winfo_class() in ("TLabel", "Label", "TButton", "TCheckbutton",
                                          "TRadiobutton", "TMenubutton")
                      and width + 1 < w.winfo_reqwidth()):
                    out.append(("cut", w))

        col = panel.column
        check(col, col.winfo_rootx(), col.winfo_rootx() + col.winfo_width())
        cv = panel.body._canvas   # the sections, packed into the scrolling part
        for m in panel.body.members:
            if m.winfo_manager() == "pack" and m.winfo_ismapped():
                check(m, cv.winfo_rootx(), cv.winfo_rootx() + cv.winfo_width())
        return [(kind, str(w), str(w.cget("text")) if "text" in w.keys() else "")
                for kind, w in out]

    def test_10_12_side_panels_hide_nothing(self):
        from hexmap.model import FieldDef
        from hexmap.legacy_ui.app import MIN_PANEL_WIDTHS
        from hexmap.legacy_ui.fit import Flow, Wrap
        from hexmap.legacy_ui.widgets import list_row_cut
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from helpers import tiny_png
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 12, 9))
        app.reset_panel_layout()
        self.pump(5)
        # Every section shown and open, the hover window docked, and a hex with a long
        # name and notes, long tags, fields, icons and a portal, hovered and selected.
        for title in list(app.sections):
            if app.stash.is_stashed("section:" + title):
                app.stash.unstash("section:" + title)
        if not app.hover_docked:
            app.dock_hover()
        self.pump(5)
        for sec in app.sections.values():
            if sec.collapsed:
                sec.toggle()
        hexes = sorted(d.grid_set)
        h, h2 = hexes[40], hexes[3]
        d.set_name([h], "The Whispering Marsh of Long Names")
        d.set_notes([h], "Notes " * 40)
        long = d.create_tag("a remarkably long tag name for the side panels", fields=[
            FieldDef("f_s1012a", "a field with a long name", "text"),
            FieldDef("f_s1012b", "explored?", "bool")])
        d.create_tag("its child with quite a long name too", parent=long)
        for tid in [long] + list(d.tags)[:8]:
            d.assign_tag([h], tid)
        pal = d.all_icon_palettes()[0]
        d.place_icon([h], pal.icons[0])
        sheet = (d.sheet.level, d.sheet.scale)
        d.add_link((sheet, h), (sheet, h2))
        app.add_image_layer("A reference image with a long name", "0123456789abcdef.png",
                            tiny_png(40, 20), (40, 20))
        if not app.scales_panel.adv_open:
            app.scales_panel.toggle_advanced()
        app.settings.set("details_more", True)
        app.selection.set_many({h}, anchor=h)
        app.selection_changed()
        app.map_view.hovered = h
        app.update_hover_card()
        app.find.search_var.set("e")
        for form in app.details_forms:
            for sec in form.sections.values():
                if sec.collapsed:
                    sec.toggle()
        self.wait(0.6)
        self.assertEqual(self.hidden_in(app.left), [], "at the default width")
        self.assertEqual(self.hidden_in(app.right), [], "at the default width")
        # Drag each divider as far as it goes: it stops at the panel's minimum, and
        # nothing is cut off, hidden or pushed out there.
        widths = {}
        for side, panel, dx in (("left", app.left, -2000), ("right", app.right, 2000)):
            widths[side] = panel.width()
            self.drag_divider(app.dividers[side], dx)
            self.wait(2.5)
            self.assertEqual(panel.width(), app.px(MIN_PANEL_WIDTHS[side]), side)
            self.assertEqual(self.hidden_in(panel), [], side)
        # There, the Scales' buttons wrap onto more lines, in their order...
        row = app.scales_panel.scale_buttons[0].master
        self.assertIsInstance(getattr(row, "flow", None), Flow)
        buttons = app.scales_panel.scale_buttons
        self.assertGreater(buttons[-1].winfo_y(), buttons[-2].winfo_y(),
                           "Remove smallest under Remove largest")
        self.assertEqual(buttons[-1].winfo_x(), 0)
        # ...a long checkbox wraps, and so does a section's title beside its buttons...
        grid_box = next(w for w in app.sections["Grid"].body.winfo_children()
                        if w.winfo_class() == "TCheckbutton")
        self.assertIsInstance(getattr(grid_box, "wrap", None), Wrap)
        self.assertTrue(grid_box.wrap.length)
        title = app.sections["Overlays on selected hex"].label
        self.assertTrue(title.wrap.length, "OVERLAYS ON SELECTED HEX wraps")
        # ...and a list row too long for the list shows whole in its tooltip.
        lst = app.find.tag_list
        cut = [i for i in range(lst.size()) if list_row_cut(lst, i)]
        self.assertTrue(cut)
        self.assertIn(lst.get(cut[0]), lst._tooltip.row_text(cut[0]))
        # Back to the widths before: the wrapping undoes itself.
        for side, panel, sign in (("left", app.left, 1), ("right", app.right, -1)):
            self.drag_divider(app.dividers[side], sign * (widths[side] - panel.width()))
            self.wait(2.5)
            self.assertEqual(panel.width(), widths[side])
        self.assertEqual(grid_box.wrap.length, 0, "one line again")
        self.assertEqual(title.wrap.length, 0)
        self.assertEqual({b.winfo_y() for b in buttons}, {0}, "two to a line, as before")
        self.assertEqual(self.hidden_in(app.left), [])
        app.reset_panel_layout()
        self.pump(5)

    # ------------------------------------------------------------ 10.13
    def classic_colors_left(self, classic):
        """Every color of the main window (widgets, ttk styles and their state maps, the
        panels' canvases and the hover window on the map, every icon's pixels but Air's
        and Void's) that is in `classic`."""
        from tkinter import ttk
        from hexmap.legacy_ui.recolor import FIXED
        root, app = self.root, self.app
        st = ttk.Style(root)
        found = []

        def norm(v):
            v = str(v).lower()
            if v.startswith("#") and len(v) == 7:
                return v
            try:
                r, g, b = root.winfo_rgb(v)
            except tk.TclError:
                return v
            return "#%02x%02x%02x" % (r >> 8, g >> 8, b >> 8)

        def walk(w):
            yield w
            for c in w.winfo_children():
                if not isinstance(c, tk.Toplevel):
                    yield from walk(c)
        styles, images = {"."}, set()
        tk_opts = ("background", "foreground", "highlightbackground", "highlightcolor",
                   "insertbackground", "selectbackground", "selectforeground",
                   "activebackground", "activeforeground", "disabledforeground", "troughcolor",
                   "readonlybackground", "selectcolor")
        for w in walk(root):
            cls, keys = w.winfo_class(), tk.Misc.keys(w)
            if "image" in keys and str(w.cget("image")):
                images.add(str(w.cget("image")).split()[0])
            if cls.startswith("T") and "style" in keys:
                styles.add(str(w.cget("style")) or cls)
                continue
            for o in tk_opts:
                if o in keys and norm(w.cget(o)) in classic:
                    found.append((str(w), o, norm(w.cget(o))))
            if cls == "Canvas":
                items = (w.find_withtag("hud") if w is app.map_view.canvas else w.find_all())
                for item in items:
                    for o in ("fill", "outline", "image"):
                        try:
                            v = str(w.itemcget(item, o))
                        except tk.TclError:
                            continue
                        if o == "image":
                            if v:
                                images.add(v)
                        elif norm(v) in classic:
                            found.append((str(w), "item " + o, norm(v)))
        for s in styles:
            for o in ("background", "foreground", "fieldbackground", "bordercolor",
                      "lightcolor", "darkcolor", "troughcolor", "arrowcolor",
                      "selectbackground", "selectforeground", "insertcolor",
                      "indicatorbackground", "indicatorforeground", "focuscolor"):
                values = [st.lookup(s, o)] + [spec[-1] for spec in st.map(s, o) or [] if spec]
                found += [(s, o, norm(v)) for v in values if norm(v) in classic]
        cache = root.__dict__.get("_hexplore_icons", {})
        fixed = {str(img) for key, img in cache.items() if key[0] in FIXED}
        for name in images - fixed:
            w, h = (int(root.tk.call("image", d, name)) for d in ("width", "height"))
            seen = set()
            for y in range(h):
                for x in range(w):
                    rgb = tuple(int(v) for v in root.tk.splitlist(root.tk.call(name, "get", x, y)))
                    seen.add("#%02x%02x%02x" % rgb)
            found += [(name, "pixel", v) for v in seen & classic]
        return found

    def test_10_13_themes_switch_the_whole_window(self):
        from tkinter import ttk
        from hexmap import themes
        from hexmap.legacy_ui import theme
        app = self.app
        d = self.fresh_map(self.GridSpec("Rectangle", True, 10, 8))
        app.set_theme("claude-classic")   # the default is Color No. 216-190-216 (10.14)
        self.wait(0.3)
        self.assertEqual(theme.current.id, "claude-classic")
        self.assertEqual(app.settings.get("theme"), "claude-classic")
        # Claude Classic is Stage 9's look: the panels, a button, the map behind the hexes.
        self.assertEqual(app.left.cget("bg"), "#1a1d24")
        self.assertEqual(str(ttk.Style(self.root).lookup("TButton", "background")), "#2a303b")
        self.assertEqual(app.map_view.canvas.cget("bg"), "#0d0f13")
        # A theme whose every role differs from Claude Classic's.
        probe = {k: "#%02x%02x%02x" % (40 + i * 7, 20 + i * 3, 90 + i * 5)
                 for i, k in enumerate(themes.ROLE_KEYS)}
        probe.update(text="#f4e6d0", muted="#b0a090", accent="#e07030", on_accent="#101010",
                     warning="#f0d000", map_tag="#80e0a0", disabled="#706050")
        app.user_themes.append(themes.Theme("t_probe", "Probe", probe))
        h = sorted(d.grid_set)[12]
        d.set_paint(h, "#4caf50")
        app.selection.set_many({h}, anchor=h)
        app.selection_changed()
        self.pick_tool("path")
        mv = app.map_view
        mv._auto_fit = False
        mv.set_size(30)
        self.pump(5)
        origin, size = list(mv.view.origin), mv.size
        app.find.search_var.set("x")
        self.pump(3)
        self.assertTrue(app.set_theme("t_probe"))
        self.wait(0.8)
        self.assertEqual(app.settings.get("theme"), "t_probe")
        self.assertEqual(theme.ACCENT, "#e07030")
        # The window kept what it showed.
        mv = app.map_view
        self.assertEqual(app.tool_var.get(), "path")
        self.assertEqual(app.selection.hexes, {h})
        self.assertEqual(app.find.search_var.get(), "x")
        self.assertAlmostEqual(mv.size, size)
        self.assertTrue(all(abs(a - b) < 2 for a, b in zip(mv.view.origin, origin)))
        # No color of Claude Classic's (or clam's own) is left anywhere in it.
        classic = ({v for v in themes.CLASSIC_COLORS.values()}
                   | {"#9e9a91", "#4a6984", "#999999", "#dcdad5", "#eeebe7"}) - set(probe.values())
        self.assertEqual(self.classic_colors_left(classic), [])
        # The map: its background is the theme's, and so are the hex borders; the hex's
        # paint is the user's, as it was.
        self.assertEqual(mv.canvas.cget("bg"), probe["map"])
        self.assertEqual(app.renderer.bg, probe["map"])
        item = app.renderer.cell_items[h]
        self.assertEqual(mv.canvas.itemcget(item, "fill"), "#4caf50")
        self.assertEqual(mv.canvas.itemcget(item, "outline"), probe["map"])
        # Switching to the same colors again draws nothing again.
        self.assertFalse(app.set_theme("t_probe"))
        # Back to Claude Classic: Stage 9's look again, clam's state colors included.
        self.assertTrue(app.set_theme("claude-classic"))
        self.wait(0.5)
        self.assertEqual(app.left.cget("bg"), "#1a1d24")
        st = ttk.Style(self.root)
        self.assertEqual(str(st.lookup("TButton", "background")), "#2a303b")
        self.assertIn(("focus", "#4a6984"), [tuple(str(x) for x in spec)
                                              for spec in st.map("TCombobox", "bordercolor")])
        self.assertEqual(app.map_view.canvas.cget("bg"), "#0d0f13")
        app.user_themes.remove(app.theme_by_id("t_probe"))
        app.find.search_var.set("")
        self.pick_tool("select")

    # ------------------------------------------------------------ 10.14
    def test_10_14_view_theme(self):
        from hexmap import themes
        from hexmap.legacy_ui import theme
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.set_theme(themes.DEFAULT_THEME)
        self.wait(0.3)
        vm = app.view_menu
        labels = [vm.entrycget(i, "label") for i in range(vm.index("end") + 1)
                  if vm.type(i) == "cascade"]
        self.assertIn("Theme", labels)
        tm = app.theme_menu
        entries = [(tm.type(i), tm.entrycget(i, "label")) for i in range(tm.index("end") + 1)
                   if tm.type(i) != "separator"]
        self.assertEqual([lbl for kind, lbl in entries if kind == "radiobutton"],
                         [t.name for t in themes.BUILTIN_THEMES])
        self.assertEqual(app.theme_var.get(), themes.DEFAULT_THEME, "the current one is marked")
        # Picking one switches at once (once the menu has closed), in Paint and Annotate.
        for mode, name in ((self.PAINT, "Mann Co. Orange"), (self.ANNOTATE, "Team Spirit")):
            self.mode(mode)
            tm = app.theme_menu
            i = next(j for j in range(tm.index("end") + 1)
                     if tm.type(j) != "separator" and tm.entrycget(j, "label") == name)
            tm.invoke(i)
            self.wait(0.6)
            t = next(t for t in themes.BUILTIN_THEMES if t.name == name)
            self.assertEqual(theme.current.id, t.id)
            self.assertEqual(app.settings.get("theme"), t.id)
            self.assertEqual(app.theme_var.get(), t.id)
            self.assertEqual(app.mode, mode)
            self.assertEqual(app.left.cget("bg"), t.colors()["panels"])
            # Tk's own check boxes follow too (found by 10.16's screenshots): the
            # ticked box is in this theme's accent, not the theme the app started in.
            prefix = f"hx{round(app.ui_scale * 100)}."
            img = self.root.__dict__["_hexplore_element_images"][(prefix, "ttk-check-on")]
            seen = set()
            for x in range(img.width()):
                for y in range(img.height()):
                    px = img.get(x, y)
                    seen.add("#%02x%02x%02x" % tuple(int(v) for v in (
                        px.split() if isinstance(px, str) else px)[:3]))
            self.assertIn(t.colors()["accent"], seen, name)
            self.assertNotIn(themes.builtin(themes.DEFAULT_THEME).colors()["accent"], seen)
        self.mode(self.PAINT)
        # A theme of the user's (10.15) comes after the built-ins.
        app.user_themes.append(themes.Theme("t_mine", "Mine", {"accent": "#ff00ff"}))
        app._fill_theme_menu()
        tm = app.theme_menu
        kinds = [tm.type(i) for i in range(tm.index("end") + 1)]
        self.assertEqual(kinds[12], "separator")
        self.assertEqual(tm.entrycget(13, "label"), "Mine")
        app.user_themes.pop()
        app.set_theme(themes.DEFAULT_THEME)
        self.wait(0.4)

    # ------------------------------------------------------------ 10.15
    def test_10_15_theme_editor(self):
        import json as jsonlib
        from hexmap import themes
        from hexmap.legacy_ui import theme, theme_editor
        app = self.app
        self.fresh_map(self.GridSpec("Rectangle", True, 8, 6))
        app.set_theme(themes.DEFAULT_THEME)
        self.wait(0.3)
        # View > Theme ends with Edit Themes..., which opens the manager.
        tm = app.theme_menu
        last = tm.index("end")
        self.assertEqual(tm.entrycget(last, "label"), "Edit Themes...")
        tm.invoke(last)
        self.pump(5)
        win = app.themes_window
        self.assertIsNotNone(win)
        rows = win.list.get(0, "end")
        self.assertEqual(len(rows), 12)
        self.assertTrue(rows[0].startswith("▸ Color No. 216-190-216"), "the one in use")
        self.assertTrue(all("(built-in)" in r for r in rows))
        # A built-in one: no Rename or Delete; Edit... offers a copy first.
        win.list.selection_clear(0, "end")
        win.list.selection_set(2)   # Pink as Hell (Dark), its name from Stage 12 (12.13)
        win._sync()
        self.assertIn("disabled", win.buttons["Rename..."].state())
        self.assertIn("disabled", win.buttons["Delete"].state())
        asked = []
        real_confirm = app.confirm

        def confirm(qid, title, text, yes):
            asked.append((qid, text))
            return True
        app.confirm = confirm
        seen = {}

        class AutoEditor(theme_editor.ThemeEditor):
            """The real editor, used as a person would, without waiting for them."""

            def show(self):
                seen["title"] = self.title()
                seen["name"] = self.name_var.get()
                self.set_color("accent", "#ff8800")
                picked = self.preview.find_withtag("tool-picked")[0]   # drawn again
                seen["preview accent"] = self.preview.itemcget(picked, "fill")
                self.toggle_advanced()
                seen["advanced"] = self.adv.winfo_manager()
                self.set_worked_out("map_tag", False)
                seen["map_tag given"] = "map_tag" in self.given
                self.set_worked_out("map_tag", True)
                seen["map_tag back"] = "map_tag" not in self.given
                self.set_color("text", self.colors()["panels"])   # unreadable
                seen["warning"] = self.warning.cget("text")
                self.set_color("text", "#f4e6d0")
                seen["no warning"] = self.warning.cget("text")
                self.name_var.set("Hot pink")
                self.ok()
                return self.result
        real_editor = theme_editor.ThemeEditor
        theme_editor.ThemeEditor = AutoEditor
        try:
            win.edit()
            self.wait(0.6)
        finally:
            theme_editor.ThemeEditor = real_editor
        self.assertEqual(asked[0][0], "theme_copy")
        self.assertIn("“Pink as Hell (Dark) (copy)”", asked[0][1])
        self.assertEqual(seen["name"], "Pink as Hell (Dark) (copy)")
        self.assertEqual(seen["preview accent"], "#ff8800", "the preview follows")
        self.assertEqual(seen["advanced"], "pack")
        self.assertTrue(seen["map_tag given"] and seen["map_tag back"])
        self.assertIn("hard to read", seen["warning"])
        self.assertEqual(seen["no warning"], "")
        # OK saved it, among yours, and it is in use.
        mine = app.user_themes[-1]
        self.assertEqual(mine.name, "Hot pink")
        self.assertFalse(mine.builtin)
        self.assertEqual(theme.current.id, mine.id)
        self.assertEqual(theme.ACCENT, "#ff8800")
        self.assertEqual(app.settings.get("theme"), mine.id)
        with open(app.theme_file.path, encoding="utf-8") as f:
            stored = jsonlib.load(f)["themes"]
        self.assertEqual([t["name"] for t in stored], ["Hot pink"])
        self.assertEqual(stored[0]["colors"]["accent"], "#ff8800")
        self.assertEqual(stored[0]["colors"]["background"], "#0f0d1a", "the copy's colors")
        tm = app.theme_menu
        labels = [tm.entrycget(i, "label") for i in range(tm.index("end") + 1)
                  if tm.type(i) != "separator"]
        self.assertEqual(labels[12:], ["Hot pink", "Edit Themes..."])
        # Duplicate, Rename..., then Delete the one in use: the default takes its place.
        win = app.themes_window
        win.refresh(select=mine.id)
        self.assertNotIn("disabled", win.buttons["Rename..."].state())
        win.duplicate()
        self.assertEqual(app.user_themes[-1].name, "Hot pink (copy)")
        self.assertEqual(app.user_themes[-1].given, mine.given)
        real_string = theme_editor.StringDialog

        class Named:
            def __init__(self, *a, **k):
                pass

            def show(self):
                return "Sunset"
        theme_editor.StringDialog = Named
        try:
            win.rename()
        finally:
            theme_editor.StringDialog = real_string
        self.assertEqual(app.user_themes[-1].name, "Sunset")
        win.refresh(select=mine.id)
        win.delete()
        self.wait(0.5)
        self.assertEqual([t.name for t in app.user_themes], ["Sunset"])
        self.assertEqual(theme.current.id, themes.DEFAULT_THEME)
        # New... starts from the theme in use, under a name of its own.
        theme_editor.ThemeEditor = type("Plain", (real_editor,), {
            "show": lambda self: (self.ok(), self.result)[1]})
        try:
            app.themes_window.new()
            self.wait(0.5)
        finally:
            theme_editor.ThemeEditor = real_editor
        new = app.user_themes[-1]
        self.assertEqual(new.name, "My theme")
        lav = themes.builtin(themes.DEFAULT_THEME).colors()
        self.assertEqual({k: new.given[k] for k in themes.MAIN_ROLES},
                         {k: lav[k] for k in themes.MAIN_ROLES})
        app.confirm = real_confirm
        app.themes_window.close()
        app.set_theme(themes.DEFAULT_THEME)
        self.wait(0.4)

    # ------------------------------------------------------------ 10.16
    def test_10_16_started_as_the_launcher_starts_it(self):
        """The launcher starts main.py with what it is given (10.16): a Stage 9 map dropped
        on it opens, with its route in Stage 9's style, in the default theme a new user
        gets; saved again, the map says its stage."""
        import json as jsonlib
        import subprocess
        import textwrap
        import zipfile
        from hexmap import storage
        old = {"format": "hexmap", "version": 2, "app": "Hexplore (stage 9)",
               "grid": {"shape": "Rectangle", "pointy": True, "cols": 8, "rows": 6},
               "paths": [{"id": "p_1", "kind": "through", "points": [[2, 2], [3, 2]],
                          "style": "ps_road", "level": "surface", "scale": 0}]}
        path = os.path.join(TMP, "Stage 9 map.hexmap")
        with zipfile.ZipFile(path, "w") as zf:   # a .hexmap is a zip with map.json
            zf.writestr(storage.MAP_ENTRY, jsonlib.dumps(old))
        app_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # main.py as the launcher starts it (8.17), with Tk's main loop stopped after a
        # moment so the window can be read.
        script = textwrap.dedent(f"""
            import sys, time, tkinter
            sys.path.insert(0, {app_dir!r})
            sys.argv = ["main.py", {path!r}]
            from hexmap.legacy_ui import app as app_module, theme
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
                doc = made[0].doc
                print("title:", self.title())
                print("theme:", theme.current.id)
                print("routes:", [(p.style, doc.path_style(p.style).name)
                                  for p in doc.sheet_paths()])
                self.destroy()
            tkinter.Tk.mainloop = mainloop
            import main
            main.main()
        """)
        env = dict(os.environ, HEXMAP_USER_DATA=os.path.join(TMP, "user_data_1016"))
        out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True,
                             timeout=120, env=env, cwd=app_dir)
        self.assertIn("title: Stage 9 map.hexmap - Hexplore", out.stdout, out.stderr)
        self.assertIn("theme: color-no-216-190-216", out.stdout, out.stderr)
        self.assertIn("routes: [('ps_road', 'Road')]", out.stdout, out.stderr)
        # Saved from this window, a map names its stage (the file stays version 2;
        # Stage 11 checks which, 11.17).
        self.fresh_map(self.GridSpec("Rectangle", True, 4, 3))
        saved = os.path.join(TMP, "Stage 10 map.hexmap")
        storage.write_map(saved, self.app.doc)
        with zipfile.ZipFile(saved) as zf:
            raw = jsonlib.loads(zf.read(storage.MAP_ENTRY).decode("utf-8"))
        self.assertEqual((raw["app"], raw["version"]), (storage.APP_NAME, 2))

    # ------------------------------------------------------------ the end
    def test_10_99_settings_survive_a_restart(self):
        """Quit and start again: what Stage 10 remembers comes back."""
        import tkinter as tk
        app = self.app
        self.mode(self.PAINT)
        app.use_route_palette("rp_underground")
        folds = list(app.hover_folds)
        self.assertTrue(folds)
        # 10.11: a section saved popped out and stashed (the user's Overlays) starts in
        # the panel, its pop-out forgotten.
        app.set_theme("mann-co-orange")   # 10.14: the theme picked comes back
        self.wait(0.4)
        app.popouts["section:Overlays on selected hex"].pop()
        self.pump(3)
        app.settings.set("popouts", {"section:Overlays on selected hex":
                                     {"kind": "float", "geometry": None}})
        app.stash.stashed.append("section:Overlays on selected hex")
        app.settings.set("stashed", list(app.stash.stashed))
        app.quit()
        root = tk.Tk()
        root.geometry("1280x800+0+0")
        try:
            app2 = self.app_module.HexMapApp(root)
            for _ in range(40):
                root.update()
                time.sleep(0.005)
            # 10.07: the route palette on show; 10.10: the hover window's folds.
            self.assertEqual(app2.route_palette, "rp_underground")
            self.assertEqual(app2.path_bar.palette_cb.get(), "Underground Routes")
            self.assertEqual(app2.hover_folds, folds)
            self.assertEqual(app2.map_view.hover_card.folded, set(folds))
            from hexmap.legacy_ui import theme
            self.assertEqual(theme.current.id, "mann-co-orange")   # 10.14
            # 10.15: your themes come back.
            self.assertEqual([t.name for t in app2.user_themes], ["Sunset", "My theme"])
            overlays = app2.popouts["section:Overlays on selected hex"]
            self.assertIsNone(overlays.kind)
            self.assertNotIn("section:Overlays on selected hex", app2.settings.get("popouts"))
            app2.stash.unstash("section:Overlays on selected hex")
            for _ in range(10):
                root.update()
            self.assertIn("Overlays on selected hex", app2.docked_sections())
            self.assertFalse(overlays.floater.visible)
            app2.quit()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


if __name__ == "__main__":
    unittest.main()
