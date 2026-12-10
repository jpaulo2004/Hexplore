"""GUI test for Stage 3: palettes in the toolbar, photo swatches (cropped and tiled),
the editor's photo layer, embedded photos, and the fallback without Pillow.
Needs a display and Pillow; skipped otherwise."""

import importlib.util
import os
import shutil
import sys
import tempfile
import time
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TMP = tempfile.mkdtemp(prefix="hexmap-gui3-")

try:
    import tkinter as tk
except ImportError:
    tk = None


class Event:
    def __init__(self, **kw):
        self.state = 0
        self.__dict__.update(kw)


class PaletteGuiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if tk is None or importlib.util.find_spec("PIL") is None:
            raise unittest.SkipTest("needs tkinter and Pillow")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(TMP, "user_data")
        from hexmap.legacy_ui import app as app_module
        cls.app_module = app_module
        try:
            cls.root = tk.Tk()
        except tk.TclError as exc:
            raise unittest.SkipTest(f"no display: {exc}")
        cls.app = app_module.HexMapApp(cls.root)
        cls.root.geometry("1440x860+0+0")
        cls.pump(60)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TMP, ignore_errors=True)

    @classmethod
    def pump(cls, n=10):
        for _ in range(n):
            cls.root.update()
            time.sleep(0.005)

    def stroke(self, hexes):
        c = self.app.map_view.canvas
        pts = [self.app.map_view.view.center(h) for h in hexes]
        c.event_generate("<ButtonPress-1>", x=int(pts[0][0]), y=int(pts[0][1]))
        for x, y in pts[1:]:
            c.event_generate("<B1-Motion>", x=int(x), y=int(y), state=0x100)
        c.event_generate("<ButtonRelease-1>", x=int(pts[-1][0]), y=int(pts[-1][1]))
        self.pump(3)
        time.sleep(0.6)

    def test_palettes_and_photos(self):
        from PIL import Image, ImageDraw
        app, doc = self.app, self.app.doc
        mod = self.app_module

        # The toolbar dropdown lists the built-in palettes, then "Edit palettes...".
        values = list(app.palette_cb.cget("values"))
        self.assertEqual(values[0], "Terrain & Biomes")   # first since 8.08
        self.assertEqual(values[-1], "Edit palettes...")
        app.palette_cb.current(0)
        app.palette_cb.event_generate("<<ComboboxSelected>>")
        self.pump(10)
        self.assertEqual(app.strip.palette.name, "Terrain & Biomes")
        # Click the fourth swatch in the strip (after Air and Void, from 7.17).
        s = app.strip.s
        app.strip._click(Event(x=2 + 5 * (s + 2) + s // 2, y=s // 2))
        self.assertEqual(app.current_fill, "#e6d39a")   # beach (9.09: coral reef before it)
        self.assertEqual(app.tool_var.get(), "paint")

        # A photo swatch, made from a generated image (no downloaded pictures).
        img_path = os.path.join(TMP, "stripes.png")
        im = Image.new("RGB", (120, 90), (40, 120, 60))
        for x in range(0, 120, 20):
            ImageDraw.Draw(im).rectangle((x, 0, x + 9, 90), fill=(200, 220, 90))
        im.save(img_path)
        orig = mod.filedialog.askopenfilename
        mod.filedialog.askopenfilename = lambda **k: img_path
        try:
            fill, path = app.import_photo_file(self.root)
        finally:
            mod.filedialog.askopenfilename = orig
        self.assertTrue(os.path.exists(app.photo_store.path(fill.asset)))
        pid = doc.create_palette("Photos")
        doc.add_swatch(pid, fill, "stripes")
        doc.add_swatch(pid, fill.with_changes(mode="tile"), "stripes, tiled")
        app.use_palette(pid)
        self.pump(10)
        self.assertEqual(app.palette_var.get(), "Photos")
        app.strip._click(Event(x=2 + 2 * (s + 2) + s // 2, y=s // 2))
        self.assertEqual(app.current_fill, fill)

        # Paint with the cropped photo: each hex gets its own photo image.
        self.stroke([(2, 2), (3, 2), (4, 2)])
        self.assertEqual(doc.cells[(3, 2)].paint, fill)
        self.assertIn((3, 2), app.renderer.photo_items)
        # Paint with the tiled photo: one texture image covers those hexes.
        app.strip._click(Event(x=2 + 3 * (s + 2) + s // 2, y=s // 2))
        self.stroke([(2, 6), (3, 6), (4, 6)])
        self.pump(20)
        time.sleep(0.15)
        self.pump(10)
        self.assertEqual(doc.cells[(3, 6)].paint.mode, "tile")
        self.assertIn((3, 6), app.renderer.photo_items)
        # Tiled pieces differ from hex to hex (they are cut from one pattern).
        imgs = {str(app.map_view.canvas.itemcget(app.renderer.photo_items[h], "image"))
                for h in [(2, 6), (3, 6), (4, 6)]}
        self.assertEqual(len(imgs), 3)
        # Cropped hexes share one image per sub-pixel position on screen.
        from hexmap.photos import photo_box
        mv = app.map_view
        row = [(2, 2), (3, 2), (4, 2)]
        phases = {photo_box(*mv.view.center(h), mv.size, mv.view.pointy,
                            app.renderer._photo_gap())[4] for h in row}
        crops = {str(mv.canvas.itemcget(app.renderer.photo_items[h], "image")) for h in row}
        self.assertEqual(len(crops), len(phases), "cropped hexes share images")

        # The editor shows the photo as the bottom layer; dragging moves the photo.
        app.open_icon_editor((3, 2))
        self.pump(10)
        ed = app.icon_editor
        from hexmap.legacy_ui.icon_editor import PHOTO_ID
        self.assertEqual(ed.selected, PHOTO_ID)
        self.assertEqual(ed.layers.get(0), "Photo (base fill)")
        cx, cy = ed._center()
        ed.scope_var.set("copies")
        ed._on_press(Event(x=cx, y=cy))
        ed._on_drag(Event(x=cx + ed.radius * 0.2, y=cy))
        ed._on_release(Event(x=0, y=0))
        for h in [(2, 2), (3, 2), (4, 2)]:
            self.assertAlmostEqual(doc.cells[h].paint.x, 0.2, places=2)
        self.assertEqual(doc.cells[(3, 6)].paint.x, 0.0, "the tiled photo isn't a copy")
        ed.vars["rotation"].set("45")
        ed._spun("rotation")
        self.assertEqual(doc.cells[(2, 2)].paint.rotation, 45.0)
        ed.mode_cb.set("Tile across hexes")
        ed._on_mode(Event())
        self.assertEqual(doc.cells[(4, 2)].paint.mode, "tile")
        doc.undo()
        self.assertEqual(doc.cells[(4, 2)].paint.mode, "crop")
        ed.close()

        # A tag photo shows on every hex with the tag.
        doc.update_tag("t_desert", photo=fill.with_changes(rotation=90), advanced=True)
        doc.assign_tag([(8, 8), (9, 8)], "t_desert")
        self.pump(10)
        self.assertIn((8, 8), app.renderer.photo_items)

        # Save: the photo goes inside the map. Reopen from a clean photo folder.
        path = os.path.join(TMP, "photos.hexmap")
        self.assertTrue(app._write(path))
        with zipfile.ZipFile(path) as zf:
            self.assertIn("assets/photos/" + fill.asset, zf.namelist())
        os.remove(app.photo_store.path(fill.asset))
        app.photos.reset()
        self.assertTrue(app.load_path(path))
        self.pump(20)
        self.assertIn((3, 2), app.renderer.photo_items, "drawn from the map's own copy")
        self.assertEqual(doc.active_palette, pid)

        # Without Pillow, photo hexes fall back to the photo's average color.
        app.photos._available = False
        app.map_view.redraw()
        self.assertEqual(app.renderer.photo_items, {})
        item = app.renderer.cell_items[(3, 2)]
        self.assertEqual(app.map_view.canvas.itemcget(item, "fill"), fill.avg)
        app.photos.reset()
        app.map_view.redraw()

        # The palette manager lists every palette.
        app.open_palette_manager()
        self.pump(5)
        pm = app.palette_manager
        self.assertEqual(len(pm._ids), 7, "six built-ins (7.01 dropped Colorblind; 9.11 added "
                                          "Underground and Muted Underground) and Photos")
        self.assertEqual(pm.selected().name, "Photos")
        pm.close()

        # PNG export includes the photos.
        from hexmap.export import export_png
        out = os.path.join(TMP, "photos.png")
        export_png(out, doc, 30, False, "Axial", True, app.photos.source)
        with Image.open(out) as png:
            self.assertGreater(png.size[0], 400)

        mod.ask_save_changes = lambda *a: "discard"
        app.quit()


if __name__ == "__main__":
    unittest.main()
