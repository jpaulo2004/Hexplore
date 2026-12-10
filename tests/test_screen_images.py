"""Image layers' handles and crop mode in the new screen (Stage 14b, built by Gemini;
14.01 made this file): tests in Google Chrome, skipped where Chrome isn't installed.
Gemini adds its tests here.

The word test (`as_today`: the picked image's controls under the Layers list,
docs/planning/legacy-inventory/section-layers-image-picked) is skipped until
imagehandles.js says it is built (`export const BUILT = true`)."""

import os
import re
import unittest

import helpers  # noqa: F401
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, inventory_map

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "hexmap", "screen", "imagehandles.js"), encoding="utf-8") as _f:
    BUILT = bool(re.search(r"^export const BUILT = true", _f.read(), re.M))
NOT_BUILT = "Image layers' handles aren't built yet (Stage 14b)"


@unittest.skipIf(CHROME is None, NO_CHROME)
class ImagesHookupsTest(ScreenCase):
    """14.01: the hook-ups imagehandles.js is given (docs/planning/stage-14-gemini.md)."""

    def prepare(self, engine):
        self.hs = inventory_map(engine.doc)
        self.image = engine.doc.images[0].id

    def test_the_hook_ups(self):
        p = self.page
        self.assertEqual(p.eval("hexplore.pieces.images.built"), BUILT)
        file = [i[0] for i in p.eval("hexplore.frame.menubar.read(['File'])") if i != "-"]
        self.assertEqual("Import Image..." in file, BUILT)   # only what works shows
        self.assertEqual(p.eval("!!hexplore.pieces.images.piece"), BUILT)
        # Picking an image without the Layers section (the tests' way in).
        p.eval(f"hexplore.pieces.images.pick({self.image!r})")
        self.assertEqual(p.eval("hexplore.pieces.images.picked()"), self.image)
        p.eval("hexplore.pieces.images.pick(null)")
        self.assertIsNone(p.eval("hexplore.pieces.images.picked()"))
        # The handles' canvas: over the map's tiles, under the marks.
        order = p.eval("[...hexplore.map.el.children].map(c => c.className)")
        self.assertLess(order.index("hx-map-base"), order.index("hx-map-handles"))
        self.assertLess(order.index("hx-map-handles"), order.index("hx-map-marks"))
        self.assertTrue(p.eval("hexplore.pieces.images.box instanceof HTMLElement"))


@unittest.skipIf(CHROME is None, NO_CHROME)
@unittest.skipUnless(BUILT, NOT_BUILT)
class ImagesWordsTest(ScreenCase):
    """The word test: the picked image's controls say what today's say."""

    def prepare(self, engine):
        inventory_map(engine.doc)
        self.image = engine.doc.images[0].id

    def test_the_picked_images_controls_as_today(self):
        p = self.page
        p.eval("(() => { hexplore.frame.stash.unstash('section:Layers'); return true; })()")
        p.eval(f"hexplore.pieces.images.pick({self.image!r})")
        p.settle()
        as_today(p, "section-layers-image-picked", "[data-section='Layers']")


# Tooltips on the Layers section's own header and rows (from 14.03 and 14.11), outside
# the picked image's controls box.
LAYERS_OWN_DIFFERS = {
    "Click to fold or unfold it; drag it up or down to move it": "dragging sections: 14.11",
    "Pop out: its own window, floating over the map or anywhere else; closing it puts it back here":
        "popping out: 14.11",
    "Click to fold or unfold it": "the header's tooltip until dragging comes (14.11)",
    "A Level. Eye: show or hide it (the one you work on always shows). %: drag sideways or click "
    "to set how strongly it shows. Click the name to work on it; double-click to rename it; drag "
    "the row to move it.": "the rows' tooltips (14.03)",
    "An image layer. Eye: show or hide it. %: drag sideways or click to set how strongly it shows. "
    "Click the name to place it on the map; drag the row to move it among the Levels.":
        "the rows' tooltips (14.03)",
}


@unittest.skipIf(CHROME is None, NO_CHROME)
class ImageControlsWordsTest(ScreenCase):
    """The picked image's controls under the Layers list match section-layers-image-picked
    word for word when the left panel is open."""

    def prepare(self, engine):
        inventory_map(engine.doc)
        self.image = engine.doc.images[0].id

    def test_controls_words_as_today(self):
        p = self.page
        p.eval("(hexplore.frame.showLeft(true), true)")
        p.eval(f"hexplore.pieces.images.pick({self.image!r})")
        p.settle()
        as_today(p, "section-layers-image-picked", "[data-section='Layers']",
                 differs=LAYERS_OWN_DIFFERS)


@unittest.skipIf(CHROME is None, NO_CHROME)
class ImageHandlesTest(ScreenCase):
    """Image layers' handles, crop mode, controls, Space freeze, mode hiding and
    Import Image... in the browser (pointy-top hexes)."""

    size = (1366, 760)
    pointy = True

    def prepare(self, engine):
        from helpers import tiny_png
        from hexmap.images import image_name
        from hexmap.model import GridSpec
        d = engine.doc
        d.new_map(GridSpec("Rectangle", self.pointy, 12, 9))
        data = tiny_png(4, 4, (220, 60, 60, 255))
        self.image = d.add_image("RefMap", image_name(data, ".png"), data, (4, 4),
                                 (4.0, 4.0, 4.0, 2.0, 0.0))
        self.hs = list(d.view_order)

    def setUp(self):
        super().setUp()
        p = self.page
        p.eval("(hexplore.frame.showLeft(true), true)")
        p.settle()

    def im(self):
        return self.on_engine(lambda e: e.doc.image_layer(self.image).copy())

    def pick_row(self):
        p = self.page
        p.click_element(f"[data-section='Layers'] .hx-layer-row[data-id='{self.image}'] .hx-layer-name")
        p.wait(f"hexplore.pieces.images.picked() === {self.image!r}")
        p.settle()

    def map_point(self, hx, hy):
        return self.page.eval(f"""(() => {{
            const m = hexplore.map, e = hexplore.images.entries.find(x => x.id === {self.image!r});
            const f = e.f * m.size;
            return [{hx} * f + m.ox, {hy} * f + m.oy];
        }})()""")

    def corner_point(self, i):
        c = self.im().corners()[i]
        return self.map_point(c[0], c[1])

    def knob_point(self):
        pts = [self.corner_point(i) for i in range(4)]
        tx = (pts[0][0] + pts[1][0]) / 2
        ty = (pts[0][1] + pts[1][1]) / 2
        cx = sum(q[0] for q in pts) / 4
        cy = sum(q[1] for q in pts) / 4
        import math
        d = math.hypot(tx - cx, ty - cy) or 1.0
        return [tx + (tx - cx) / d * 26, ty + (ty - cy) / d * 26]

    def dblclick_map(self, x, y):
        p = self.page
        o = p._origin()
        p.move(x, y, origin=o)
        p._mouse("mousePressed", x, y, "left", 1, 1, 0, o)
        p._mouse("mouseReleased", x, y, "left", 0, 1, 0, o)
        p._mouse("mousePressed", x, y, "left", 1, 2, 0, o)
        p._mouse("mouseReleased", x, y, "left", 0, 2, 0, o)

    def test_pick_in_layers_and_esc_back_to_level(self):
        p = self.page
        self.pick_row()
        self.assertFalse(p.eval("hexplore.pieces.images.box.classList.contains('hx-hidden')"))
        # Handles canvas has non-transparent accent pixels at corner 0.
        x0, y0 = self.corner_point(0)
        alpha = p.eval(f"hexplore.map.handlesCanvas.getContext('2d').getImageData("
                       f"Math.round({x0}), Math.round({y0}), 1, 1).data[3]")
        self.assertGreater(alpha, 200)
        # Esc goes back to the working Level.
        p.key("Escape")
        p.wait("hexplore.pieces.images.picked() === null")
        p.settle()
        self.assertTrue(p.eval("hexplore.pieces.images.box.classList.contains('hx-hidden')"))

    def test_move_handle_and_preview_without_whole_map_redraw(self):
        p = self.page
        self.pick_row()
        x0, y0 = self.map_point(4.0, 4.0)
        x1, y1 = self.map_point(6.0, 5.0)
        worlds_before = p.eval("hexplore.map.stats.worlds")
        o = p._origin()
        p.move(x0, y0, origin=o)
        p.press(x0, y0, "left", 0, o)
        p.move((x0 + x1) / 2, (y0 + y1) / 2, buttons=1, origin=o)
        p.settle()
        regions_mid = p.eval("hexplore.map.stats.regions")
        p.move(x1, y1, buttons=1, origin=o)
        p.settle()
        # Dragging preview updates handlesCanvas without redrawing map tiles on motion,
        # and never invalidates the whole map world.
        self.assertEqual(p.eval("hexplore.map.stats.regions"), regions_mid)
        self.assertEqual(p.eval("hexplore.map.stats.worlds"), worlds_before)
        # Number boxes follow the drag live before drop.
        self.assertAlmostEqual(float(p.eval("document.querySelectorAll('.hx-image-num')[0].value")),
                               6.0, delta=0.15)
        p.release_mouse(x1, y1, "left", 0, o)
        p.wait("Math.abs(hexplore.images.entries[0].x - 6.0) < 0.15")
        p.settle()
        self.assertAlmostEqual(self.im().x, 6.0, delta=0.15)
        self.assertAlmostEqual(self.im().y, 5.0, delta=0.15)
        # One undo step.
        p.key("Ctrl+z")
        p.wait("Math.abs(hexplore.images.entries[0].x - 4.0) < 0.05")

    def test_resize_with_and_without_shift(self):
        p = self.page
        self.pick_row()
        top_left = self.im().corners()[0]
        x0, y0 = self.corner_point(2)   # (6.0, 5.0)
        x1, y1 = self.map_point(8.0, 5.5)  # +2 width, +0.5 height
        p.drag([(x0, y0), (x1, y1)], step_wait=0.02)
        p.wait("hexplore.images.entries[0].w > 5.0")
        p.settle()
        im1 = self.im()
        self.assertAlmostEqual(im1.corners()[0][0], top_left[0], delta=0.1)
        self.assertAlmostEqual(im1.corners()[0][1], top_left[1], delta=0.1)
        self.assertNotAlmostEqual(im1.width / im1.height, 2.0, delta=0.1)

        p.key("Ctrl+z")
        p.wait("Math.abs(hexplore.images.entries[0].w - 4.0) < 0.05")
        p.settle()

        # With Shift (MOD_BITS["Shift"] = 8): keeps 2:1 proportions.
        x0, y0 = self.corner_point(2)
        x1, y1 = self.map_point(8.0, 5.5)
        p.drag([(x0, y0), (x1, y1)], mods=8, step_wait=0.02)
        p.wait("hexplore.images.entries[0].w > 5.0")
        p.settle()
        im2 = self.im()
        self.assertAlmostEqual(im2.width / im2.height, 2.0, delta=0.1)
        self.assertAlmostEqual(im2.corners()[0][0], top_left[0], delta=0.1)
        self.assertAlmostEqual(im2.corners()[0][1], top_left[1], delta=0.1)

    def test_rotate_knob_with_and_without_shift(self):
        p = self.page
        self.pick_row()
        kx, ky = self.knob_point()
        tx, ty = self.map_point(5.0, 3.3)   # around ~35 deg
        p.drag([(kx, ky), (tx, ty)], step_wait=0.02)
        p.wait("hexplore.images.entries[0].rot > 10")
        p.settle()
        rot_free = self.im().rotation
        self.assertGreater(rot_free, 10)
        self.assertNotEqual(rot_free % 15, 0)

        p.key("Ctrl+z")
        p.wait("Math.abs(hexplore.images.entries[0].rot) < 0.1")
        p.settle()

        # With Shift: snaps to 15 degrees.
        kx, ky = self.knob_point()
        p.drag([(kx, ky), (tx, ty)], mods=8, step_wait=0.02)
        p.wait("hexplore.images.entries[0].rot > 10")
        p.settle()
        self.assertAlmostEqual(self.im().rotation % 15, 0, delta=0.01)

    def test_locked_image_shows_frame_only_and_passes_clicks_to_tool(self):
        p = self.page
        self.pick_row()
        p.click_element("[data-section='Layers'] .hx-image-box .hx-check")
        p.wait("document.querySelector('[data-section=\"Layers\"] .hx-image-box .hx-check').getAttribute('aria-checked') === 'true'")
        p.settle()
        self.assertTrue(self.im().locked)
        # Switch to Swatch Tool and click inside the locked image: hex gets painted.
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")
        h = self.hs[len(self.hs) // 2]
        hx, hy = p.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        p.click(hx, hy)
        p.settle()
        self.assertIsNotNone(self.on_engine(lambda e: e.doc.effective_fill(h)))

    def test_crop_mode_bars_enter_esc_and_outside_click(self):
        p = self.page
        self.pick_row()
        # Double-click inside the image starts crop mode.
        cx, cy = self.map_point(4.0, 4.0)
        self.dblclick_map(cx, cy)
        p.wait("document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        p.settle()
        # Drag top side bar down.
        sx, sy = self.map_point(4.0, 3.0)
        sx2, sy2 = self.map_point(4.0, 3.5)
        p.drag([(sx, sy), (sx2, sy2)], step_wait=0.02)
        p.settle()
        # Esc puts back the crop it started with.
        p.key("Escape")
        p.wait("!document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        p.settle()
        self.assertFalse(self.im().cropped)

        # Start crop via Crop button, drag corner 0 inward, keep with Enter (1 undo step).
        p.click_element(".hx-image-box .hx-button")
        p.wait("document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        p.settle()
        c0x, c0y = self.corner_point(0)   # (2.0, 3.0)
        c1x, c1y = self.map_point(3.0, 3.5)
        p.drag([(c0x, c0y), (c1x, c1y)], step_wait=0.02)
        p.settle()
        p.key("Return")
        p.wait("hexplore.images.entries[0].crop[0] > 0.1")
        p.settle()
        self.assertTrue(self.im().cropped)
        self.assertAlmostEqual(self.im().crop[0], 0.25, delta=0.08)

        # Click outside the picture keeps a crop; Reset crop resets it.
        p.click_element(".hx-image-box .hx-button")
        p.wait("document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        p.settle()
        rx, ry = self.map_point(6.0, 4.0)   # right side of remaining crop
        rx2, ry2 = self.map_point(5.5, 4.0)
        p.drag([(rx, ry), (rx2, ry2)], step_wait=0.02)
        out_x, out_y = self.map_point(7.5, 4.0)
        p.click(out_x, out_y)
        p.wait("!document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        p.settle()
        self.assertGreater(self.im().crop[2], 0.05)

        # Reset crop restores whole picture.
        p.click_element(".hx-image-box .hx-button:last-of-type")
        p.wait("hexplore.images.entries[0].crop.every(v => v === 0)")
        p.settle()
        self.assertFalse(self.im().cropped)

        # Slide crop frame inside picture and keep with Crop button again.
        p.click_element(".hx-image-box .hx-button")
        p.wait("document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        c0x, c0y = self.corner_point(0)
        c1x, c1y = self.map_point(3.0, 3.5)
        p.drag([(c0x, c0y), (c1x, c1y)], step_wait=0.02)
        sx0, sy0 = self.map_point(4.0, 4.0)
        sx1, sy1 = self.map_point(3.5, 3.75)
        p.drag([(sx0, sy0), (sx1, sy1)], step_wait=0.02)
        p.click_element(".hx-image-box .hx-button")
        p.wait("!document.querySelector('.hx-image-box .hx-button').classList.contains('hx-pressed')")
        p.settle()
        self.assertTrue(self.im().cropped)
        self.assertGreater(self.im().crop[2], 0.05)

    def test_number_boxes_and_rotation_wrap(self):
        p = self.page
        self.pick_row()
        # Type X = 5.5
        p.eval("""(() => {
            const box = document.querySelectorAll('.hx-image-num')[0];
            box.value = '5.5';
            box.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("Math.abs(hexplore.images.entries[0].x - 5.5) < 0.01")
        # Rotation wrap: 359 -> ArrowUp wraps to 0.
        p.eval("""(() => {
            const rot = document.querySelectorAll('.hx-image-num')[4];
            rot.value = '359';
            rot.dispatchEvent(new Event('change'));
            return true;
        })()""")
        p.wait("Math.abs(hexplore.images.entries[0].rot - 359) < 0.1")
        p.eval("""(() => {
            const rot = document.querySelectorAll('.hx-image-num')[4];
            rot.focus();
            rot.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true }));
            return true;
        })()""")
        p.wait("Math.abs(hexplore.images.entries[0].rot) < 0.1")

    def test_no_handles_in_annotate_or_showcase(self):
        p = self.page
        self.pick_row()
        x0, y0 = self.corner_point(0)
        for mode in ("annotate", "showcase"):
            p.eval(f"hexplore.pieces.images.piece.modeChanged({mode!r})")
            p.settle()
            alpha = p.eval(f"hexplore.map.handlesCanvas.getContext('2d').getImageData("
                           f"Math.round({x0}), Math.round({y0}), 1, 1).data[3]")
            self.assertEqual(alpha, 0, mode)
        p.eval("hexplore.pieces.images.piece.modeChanged('paint')")
        p.settle()
        alpha = p.eval(f"hexplore.map.handlesCanvas.getContext('2d').getImageData("
                       f"Math.round({x0}), Math.round({y0}), 1, 1).data[3]")
        self.assertGreater(alpha, 200)

    def test_hover_while_space_held(self):
        p = self.page
        self.pick_row()
        # Move outside the image first so cursor is default, then hold Space and move onto knob.
        ox, oy = self.map_point(7.5, 4.0)
        p.move(ox, oy)
        p.settle()
        self.assertEqual(p.eval("hexplore.map.el.style.cursor"), "")
        p.hold("space")
        p.wait("hexplore.map.frozen")
        kx, ky = self.knob_point()
        p.move(kx, ky)
        p.settle()
        self.assertEqual(p.eval("hexplore.map.el.style.cursor"), "")
        p.release("space")
        p.wait("!hexplore.map.frozen")

    def test_import_image_command(self):
        from hexmap import deps
        p = self.page
        if not deps.pillow_available():
            # Without Pillow: command opens today's Pillow needed dialog.
            p.eval("hexplore.commands.run('file.import_image')")
            p.wait("!!document.querySelector('.hx-dialog')")
            self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"),
                             "Pillow needed")
            self.assertIn("This feature needs Pillow.",
                          p.eval("document.querySelector('.hx-dialog-text').textContent"))
            p.key("Escape")
            p.wait("!document.querySelector('.hx-dialog')")
        else:
            import os
            import tempfile
            from PIL import Image
            fd, img_path = tempfile.mkstemp(prefix="hexplore-screen-imp-", suffix=".png")
            os.close(fd)
            try:
                Image.new("RGBA", (32, 32), (20, 180, 90, 255)).save(img_path)

                class PickNative:
                    def ask_image_path(self, start=None):
                        return img_path

                self.on_engine(lambda e: setattr(e, "native", PickNative()))
                p.eval("hexplore.commands.run('file.import_image')")
                p.wait("hexplore.images.entries.length === 2")
                p.settle()
                self.assertEqual(self.on_engine(lambda e: len(e.doc.images)), 2)
            finally:
                if os.path.exists(img_path):
                    os.remove(img_path)


@unittest.skipIf(CHROME is None, NO_CHROME)
class FlatImageHandlesTest(ImageHandlesTest):
    """Same handles, crop mode and controls on a flat-top hex map."""

    pointy = False


if __name__ == "__main__":
    unittest.main()
