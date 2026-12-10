"""GUI test for Stage 2: the stamp tool, dragging icons from the strip, the icon
editor's handles and scopes, tag icons and icon rendering. Runs under Xvfb on Linux;
skipped without a display."""

import json
import math
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui2-")

try:
    import tkinter as tk
except ImportError:
    tk = None


class Event:
    """Stands in for a tkinter event in direct handler calls."""

    def __init__(self, **kw):
        self.state = 0
        self.__dict__.update(kw)


class IconGuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None:
            raise unittest.SkipTest("tkinter is not available")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.legacy_ui import app as app_module
        cls.app_module = app_module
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

    def xy(self, h):
        x, y = self.app.map_view.view.center(h)
        return int(round(x)), int(round(y))

    def stroke(self, hexes, state=0, offset=(0, 0)):
        c = self.app.map_view.canvas
        x, y = self.xy(hexes[0])
        c.event_generate("<ButtonPress-1>", x=x + offset[0], y=y + offset[1], state=state)
        for h in hexes[1:]:
            x, y = self.xy(h)
            c.event_generate("<B1-Motion>", x=x, y=y, state=state | 0x100)
        c.event_generate("<ButtonRelease-1>", x=x, y=y, state=state)
        self.pump(3)
        time.sleep(0.6)  # keep the next press from counting as a double-click

    def test_icons(self):
        app, doc = self.app, self.app.doc
        # Click an icon in the Icon Stamp's strip (8.09; it was the Icons panel's
        # library): it becomes the stamp and the Icon Stamp is chosen.
        app.set_stamp_icon("p_circle")
        app.tool_var.set("select")
        app._on_tool_change()
        strip = app.icon_strip
        x = strip._spans[strip.index_of("p_star")][0] + strip.s // 2
        strip._press(Event(x=x, y=4, x_root=10, y_root=10))
        strip._release(Event(x_root=10, y_root=10))
        self.assertEqual(app.stamp_icon, "p_star")
        self.assertEqual(app.tool_var.get(), "stamp")
        self.assertIn("Star", app.icon_panel.stamp_label.cget("text"))

        # Drag-stamp across hexes: one star each, one undo step.
        before = len(doc.history.undo_stack)
        self.stroke([(2, 2), (3, 2), (5, 2)])
        for h in [(2, 2), (3, 2), (4, 2), (5, 2)]:
            self.assertEqual([i.link for i in doc.cells[h].icons], ["p_star"])
        self.assertEqual(len(doc.history.undo_stack), before + 1)
        self.assertTrue(app.renderer.icon_items.get((3, 2)), "the star is drawn")
        # Shift+click removes it again.
        self.stroke([(3, 2)], state=0x1)
        self.assertNotIn((3, 2), doc.cells)

        # Free placement: the icon lands where you click inside the hex.
        app.stamp_center_var.set(False)
        size = app.map_view.view.size
        self.stroke([(7, 4)], offset=(int(size * 0.4), 0))
        icon = doc.cells[(7, 4)].icons[0]
        self.assertAlmostEqual(icon.x, 0.4, delta=0.1)
        app.stamp_center_var.set(True)

        # Drag an icon from the Icon Stamp's strip onto the map.
        c = app.map_view.canvas
        x, y = self.xy((9, 6))
        rx, ry = c.winfo_rootx() + x + 4, c.winfo_rooty() + y
        sx = strip._spans[strip.index_of("p_crescent")][0] + strip.s // 2
        strip._press(Event(x=sx, y=4, x_root=strip.canvas.winfo_rootx() + sx, y_root=10))
        strip._drag_motion(Event(x_root=rx - 40, y_root=ry))
        strip._drag_motion(Event(x_root=rx, y_root=ry))
        self.assertEqual(app.map_view.hovered, (9, 6), "the target hex is outlined")
        strip._release(Event(x_root=rx, y_root=ry))
        self.pump(3)
        self.assertEqual(doc.cells[(9, 6)].icons[0].link, "p_crescent")
        self.assertAlmostEqual(doc.cells[(9, 6)].icons[0].x, 4 / size, delta=0.05)

        # The icon editor: drag to move, corner to scale, knob to rotate with Shift.
        app.selection.set_many({(2, 2)}, anchor=(2, 2))
        app.selection_changed()
        app.details._edit_icons()
        self.pump(10)
        ed = app.icon_editor
        self.assertIsNotNone(ed)
        cx, cy = ed._center()
        r = ed.radius
        star_id = ed.selected
        n_hist = len(doc.history.undo_stack)
        ed._on_press(Event(x=cx, y=cy))
        ed._on_drag(Event(x=cx + 10, y=cy))
        ed._on_drag(Event(x=cx + 30, y=cy + 15))
        ed._on_release(Event(x=cx + 30, y=cy + 15))
        moved = doc.find_icon((2, 2), star_id)[1]
        self.assertAlmostEqual(moved.x, 30 / r, places=3)
        self.assertAlmostEqual(moved.y, 15 / r, places=3)
        self.assertEqual(len(doc.history.undo_stack), n_hist + 1, "a drag is one undo step")
        self.assertEqual(doc.history.undo_label(), "Move icon")

        from hexmap.icons import screen_box
        corner = screen_box(moved, cx, cy, r)[2]
        ox, oy = cx + moved.x * r, cy + moved.y * r
        ed._on_press(Event(x=corner[0], y=corner[1]))
        ed._on_drag(Event(x=ox + (corner[0] - ox) * 2, y=oy + (corner[1] - oy) * 2))
        ed._on_release(Event(x=0, y=0))
        self.assertAlmostEqual(doc.find_icon((2, 2), star_id)[1].scale, 2.0, places=2)

        kx, ky = ed._knob(doc.find_icon((2, 2), star_id)[1])
        ed._on_press(Event(x=kx, y=ky))
        ang = math.radians(-90 + 37)  # point the knob at 37 degrees
        ed._on_drag(Event(x=ox + 80 * math.cos(ang), y=oy + 80 * math.sin(ang), state=0x1))
        ed._on_release(Event(x=0, y=0))
        self.assertEqual(doc.find_icon((2, 2), star_id)[1].rotation, 30.0, "Shift snaps to 15")

        # Number boxes, style and clip.
        ed.vars["rotation"].set("100")
        ed._spun("rotation")
        self.assertEqual(doc.find_icon((2, 2), star_id)[1].rotation, 100.0)
        ed.vars["clip"].set(True)
        ed._toggled("clip")
        self.assertTrue(doc.find_icon((2, 2), star_id)[1].clip)
        ed.vars["flip_h"].set(True)
        ed._toggled("flip_h")
        self.assertTrue(doc.find_icon((2, 2), star_id)[1].flip_h)

        # Scope: "all copies" reaches the other stars, not the crescent.
        ed.scope_var.set("copies")
        ed._set({"fill": "#00aaff"}, merge=False)
        for h in [(4, 2), (5, 2), (7, 4)]:
            self.assertEqual(doc.cells[h].icons[0].fill, "#00aaff", h)
        self.assertNotEqual(doc.cells[(9, 6)].icons[0].fill, "#00aaff")
        doc.undo()
        self.assertNotEqual(doc.cells[(4, 2)].icons[0].fill, "#00aaff")
        # Scope: tags.
        doc.assign_tag([(5, 2)], "t_forest")
        ed.scope_tags = ["t_biome"]
        ed.scope_var.set("tags")
        ed._set({"opacity": 0.5}, merge=False)
        self.assertEqual(doc.cells[(5, 2)].icons[0].opacity, 0.5)
        self.assertEqual(doc.cells[(4, 2)].icons[0].opacity, 1.0)
        self.assertEqual(doc.find_icon((2, 2), star_id)[1].opacity, 0.5)
        ed.scope_var.set("hex")

        # Layers: add from an icon palette inside the editor, reorder, save the icon to
        # an icon palette (8.09: Shapes is built in, so it goes to a new "My icons").
        ed._add(doc.palette_icon("p_text"))
        self.assertEqual(len(doc.cells[(2, 2)].icons), 2)
        ed._move(-1)
        self.assertEqual(doc.cells[(2, 2)].icons[0].shape, "text")
        ed.session.save_to_palette(star_id, "Blue star")
        self.pump(5)
        [mine] = doc.icon_palettes
        self.assertEqual((mine.name, [i.name for i in mine.icons]), ("My icons", ["Blue star"]))
        self.assertEqual(doc.find_icon((2, 2), star_id)[1].link, mine.icons[0].id)
        with open(os.path.join(TMP, "user_data", "icon_palettes.json")) as f:
            self.assertEqual(json.load(f)["palettes"][0]["icons"][0]["name"], "Blue star")
        ed.close()
        self.assertIsNone(app.icon_editor)

        # Tag icons show on every hex with the tag (or a child tag), once the tag's
        # Advanced switch is on (Stage 7).
        from hexmap.icons import Icon
        doc.update_tag("t_settlement", icon=Icon(shape="square", fill="#e57373"), advanced=True)
        doc.assign_tag([(10, 8), (11, 8)], "t_town")
        self.pump(10)
        self.assertTrue(app.renderer.icon_items.get((10, 8)))
        app.update_hover_card()
        app.map_view.set_hover((10, 8))
        body = app.map_view.hover_card.section_text("icons")   # the Icons fold (10.10)
        self.assertIn("Square (from settlement)", body)

        # Very small hexes skip icons.
        app.map_view.zoom_to(6)
        app.map_view.redraw()
        self.assertEqual(app.renderer.icon_items, {})
        app.fit_view()
        self.assertTrue(app.renderer.icon_items)

        # PNG export draws icons (only where Pillow is installed).
        import importlib.util
        if importlib.util.find_spec("PIL") is not None:
            from hexmap.export import export_png
            out = os.path.join(TMP, "icons.png")
            export_png(out, doc, 30, True, "Axial")
            from PIL import Image
            with Image.open(out) as img:
                self.assertGreater(img.size[0], 500)

        # Close without saving.
        self.app_module.ask_save_changes = lambda *a: "discard"
        app.quit()


if __name__ == "__main__":
    unittest.main()
