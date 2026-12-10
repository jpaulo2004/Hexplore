"""Image layers' handles and crop mode, the engine's side (Stage 14b):
the requests in hexmap/door_images.py, tested without a browser."""

import math
import os
import tempfile
import unittest
from unittest import mock

import helpers  # noqa: F401  (puts the app on the path)
from stage12_helpers import EngineCase, inventory_map

from hexmap import deps
from hexmap.images import MIN_LEFT, NO_CROP


class ImagesHookupsTest(unittest.TestCase):
    """14.01: the image layers' requests are part of the engine's request table."""

    def test_its_requests_are_the_engines(self):
        from hexmap import door, door_images
        self.assertIsInstance(door_images.OPS, dict)
        for name, fn in door_images.OPS.items():
            self.assertIs(door.OPS.get(name), fn, name)


class ImageRequestsTest(EngineCase, unittest.TestCase):
    """Every request in hexmap/door_images.py: move, resize, rotate, crop, lock,
    the number boxes, import with and without Pillow, undo steps, and Paint-only refusals."""

    def setUp(self):
        super().setUp()
        self.hs = self.on_engine(lambda e: inventory_map(e.doc))
        self.c = self.screen(hello=False)
        self.snap = self.c.hello()
        self.iid = self.on_engine(lambda e: e.doc.images[0].id)

    def ask(self, op, args=None):
        return self.c.request(op, args)

    def im(self):
        return self.on_engine(lambda e: e.doc.image_layer(self.iid).copy())

    def undo_len(self):
        return self.on_engine(lambda e: len(e.doc.history.undo_stack))

    def undo_label(self):
        return self.on_engine(lambda e: e.doc.history.undo_label())

    def test_state_lists_images_even_hidden_or_other_scale(self):
        r = self.ask("image.state")
        self.assertTrue(r["ok"])
        items = r["value"]["images"]
        self.assertEqual(len(items), 1)
        im0 = items[0]
        self.assertEqual(im0["id"], self.iid)
        self.assertEqual(im0["name"], "Reference")
        self.assertTrue(im0["onScale"])
        self.assertTrue(im0["cropped"])
        self.assertFalse(im0["locked"])
        # Hide the image, turn images_other_scales off, and switch to another Scale:
        # image.state still reports it with shown=False and onScale=False.
        self.ask("setting", {"key": "images_other_scales", "value": False})
        self.on_engine(lambda e: e.doc.set_image_view(self.iid, shown=False))
        self.ask("scale.dive", {"h": list(self.hs[20])})
        r3 = self.ask("image.state")
        self.assertTrue(r3["ok"])
        self.assertFalse(r3["value"]["images"][0]["shown"])
        self.assertFalse(r3["value"]["images"][0]["onScale"])

    def test_move_drag_preview_and_commit_one_undo_step(self):
        start = self.im().place
        before = self.undo_len()
        prev = self.ask("image.drag", {
            "id": self.iid, "kind": "move", "start": list(start),
            "p0": [1.0, 2.0], "p": [3.5, 4.0], "commit": False,
        })
        self.assertTrue(prev["ok"])
        self.assertEqual(tuple(prev["value"]["place"]),
                         (start[0] + 2.5, start[1] + 2.0, start[2], start[3], start[4]))
        self.assertEqual(self.im().place, start)
        self.assertEqual(self.undo_len(), before)

        done = self.ask("image.drag", {
            "id": self.iid, "kind": "move", "start": list(start),
            "p0": [1.0, 2.0], "p": [3.5, 4.0], "commit": True,
        })
        self.assertTrue(done["ok"])
        self.assertEqual(self.undo_len(), before + 1)
        self.assertEqual(self.undo_label(), "Move image")
        self.assertAlmostEqual(self.im().x, start[0] + 2.5)
        self.assertAlmostEqual(self.im().y, start[1] + 2.0)

        self.assertTrue(self.ask("undo")["ok"])
        self.assertEqual(self.im().place, start)

    def test_resize_with_and_without_shift(self):
        # Reset crop and set clean place so corners are exact.
        self.ask("image.crop", {"id": self.iid, "reset": True})
        self.ask("image.place", {"id": self.iid, "place": [4.0, 4.0, 2.0, 4.0, 0.0]})
        im0 = self.im()
        top_left = im0.corners()[0]  # (3.0, 2.0), opposite corner of bottom-right (corner 2)
        p0 = im0.corners()[2]        # (5.0, 6.0)
        p1 = [7.0, 7.0]              # dx=+2, dy=+1 (unequal stretch)

        # Without Shift: width and height change independently; opposite corner stays put.
        before = self.undo_len()
        r_free = self.ask("image.drag", {
            "id": self.iid, "kind": "resize", "corner": 2, "start": list(im0.place),
            "p0": list(p0), "p": p1, "shift": False, "commit": True,
        })
        self.assertTrue(r_free["ok"])
        self.assertEqual(self.undo_len(), before + 1)
        self.assertEqual(self.undo_label(), "Resize image")
        im_free = self.im()
        self.assertAlmostEqual(im_free.width, 4.0)
        self.assertAlmostEqual(im_free.height, 5.0)
        self.assertAlmostEqual(im_free.corners()[0][0], top_left[0])
        self.assertAlmostEqual(im_free.corners()[0][1], top_left[1])
        self.assertTrue(self.ask("undo")["ok"])

        # With Shift: proportions (2:4 = 1:2) stay; larger stretch (4/2 = 2x) wins -> 4 x 8.
        r_prop = self.ask("image.drag", {
            "id": self.iid, "kind": "resize", "corner": 2, "start": list(im0.place),
            "p0": list(p0), "p": p1, "shift": True, "commit": True,
        })
        self.assertTrue(r_prop["ok"])
        im_prop = self.im()
        self.assertAlmostEqual(im_prop.width, 4.0)
        self.assertAlmostEqual(im_prop.height, 8.0)
        self.assertAlmostEqual(im_prop.corners()[0][0], top_left[0])
        self.assertAlmostEqual(im_prop.corners()[0][1], top_left[1])

    def test_rotate_with_and_without_shift(self):
        self.ask("image.place", {"id": self.iid, "place": [4.0, 4.0, 2.0, 2.0, 0.0]})
        start = self.im().place
        # Pointer at (5.0, 3.0) from center (4.0, 4.0): atan2(-1, 1) = -45 deg -> +90 = 45 deg.
        # Slightly off 45 deg: (4.9, 3.0) -> atan2(-1, 0.9) + 90 ~ 41.987 deg.
        before = self.undo_len()
        r_free = self.ask("image.drag", {
            "id": self.iid, "kind": "rotate", "start": list(start),
            "p0": [4.0, 2.0], "p": [4.9, 3.0], "shift": False, "commit": True,
        })
        self.assertTrue(r_free["ok"])
        self.assertEqual(self.undo_len(), before + 1)
        self.assertEqual(self.undo_label(), "Rotate image")
        expected = (math.degrees(math.atan2(-1.0, 0.9)) + 90.0) % 360.0
        self.assertAlmostEqual(self.im().rotation, expected, places=4)
        self.assertTrue(self.ask("undo")["ok"])

        # With Shift: snaps to 15 degrees -> 45.0.
        r_snap = self.ask("image.drag", {
            "id": self.iid, "kind": "rotate", "start": list(start),
            "p0": [4.0, 2.0], "p": [4.9, 3.0], "shift": True, "commit": True,
        })
        self.assertTrue(r_snap["ok"])
        self.assertAlmostEqual(self.im().rotation, 45.0)

    def test_crop_drag_kept_and_put_back(self):
        self.ask("image.crop", {"id": self.iid, "reset": True})
        whole = self.im().full_place()
        start_crop = self.im().crop
        self.assertEqual(start_crop, NO_CROP)

        # Drag corner 0 (top-left) inward to (0.2, 0.25), then slide, and clamp MIN_LEFT.
        r_c = self.ask("image.crop_drag", {
            "id": self.iid, "kind": "corner", "index": 0, "start": list(start_crop),
            "p0": [0.0, 0.0], "p": [0.2, 0.25],
        })
        self.assertTrue(r_c["ok"])
        self.assertEqual(tuple(r_c["value"]["crop"]), (0.2, 0.25, 0.0, 0.0))

        # Drag right side past left -> leaves at least MIN_LEFT.
        r_clamp = self.ask("image.crop_drag", {
            "id": self.iid, "kind": "side", "index": 1, "start": r_c["value"]["crop"],
            "p0": [1.0, 0.5], "p": [0.1, 0.5],
        })
        self.assertTrue(r_clamp["ok"])
        left, top, right, bottom = r_clamp["value"]["crop"]
        self.assertAlmostEqual(1.0 - left - right, MIN_LEFT)

        # Slide stays inside [0, 1].
        r_slide = self.ask("image.crop_drag", {
            "id": self.iid, "kind": "slide", "start": [0.2, 0.2, 0.3, 0.3],
            "p0": [0.5, 0.5], "p": [5.0, -5.0],
        })
        self.assertTrue(r_slide["ok"])
        self.assertAlmostEqual(r_slide["value"]["crop"][0], 0.5)
        self.assertAlmostEqual(r_slide["value"]["crop"][2], 0.0)
        self.assertAlmostEqual(r_slide["value"]["crop"][1], 0.0)
        self.assertAlmostEqual(r_slide["value"]["crop"][3], 0.5)

        # Keep crop: one undo step, whole picture stays where it lies.
        before = self.undo_len()
        r_keep = self.ask("image.crop", {"id": self.iid, "crop": [0.2, 0.1, 0.1, 0.2]})
        self.assertTrue(r_keep["ok"])
        self.assertEqual(self.undo_len(), before + 1)
        self.assertEqual(self.undo_label(), "Crop image")
        for got, want in zip(self.im().full_place(), whole):
            self.assertAlmostEqual(got, want)

        # Reset crop (put back): one undo step.
        r_reset = self.ask("image.crop", {"id": self.iid, "reset": True})
        self.assertTrue(r_reset["ok"])
        self.assertEqual(self.undo_len(), before + 2)
        self.assertEqual(self.undo_label(), "Reset crop")
        self.assertEqual(self.im().crop, NO_CROP)
        self.assertTrue(self.ask("undo")["ok"])
        self.assertTrue(self.im().cropped)

    def test_lock_and_refusals_when_locked(self):
        before = self.undo_len()
        r_lock = self.ask("image.lock", {"id": self.iid, "locked": True})
        self.assertTrue(r_lock["ok"])
        self.assertTrue(self.im().locked)
        self.assertEqual(self.undo_len(), before + 1)
        self.assertEqual(self.undo_label(), "Lock image")

        place_before = self.im().place
        crop_before = self.im().crop
        for op, args in (
            ("image.place", {"id": self.iid, "key": "x", "value": 9.0}),
            ("image.drag", {"id": self.iid, "kind": "move", "p0": [0, 0], "p": [1, 1], "commit": True}),
            ("image.crop_drag", {"id": self.iid, "kind": "side", "index": 0, "p0": [0, 0], "p": [0, 0.2]}),
            ("image.crop", {"id": self.iid, "reset": True}),
        ):
            refused = self.ask(op, args)
            self.assertFalse(refused["ok"], op)
            self.assertEqual(self.im().place, place_before)
            self.assertEqual(self.im().crop, crop_before)
            self.assertEqual(self.undo_len(), before + 1)

        r_unlock = self.ask("image.lock", {"id": self.iid, "locked": False})
        self.assertTrue(r_unlock["ok"])
        self.assertFalse(self.im().locked)
        self.assertEqual(self.undo_label(), "Unlock image")

    def test_number_boxes_values_and_undo(self):
        before = self.undo_len()
        for key, val, attr in (
            ("x", 5.5, "x"),
            ("y", -2.25, "y"),
            ("width", 4.5, "width"),
            ("height", 6.0, "height"),
            ("rotation", 359.0, "rotation"),
        ):
            r = self.ask("image.place", {"id": self.iid, "key": key, "value": val})
            self.assertTrue(r["ok"], (key, r))
            self.assertAlmostEqual(getattr(self.im(), attr), val)
        self.assertEqual(self.undo_len(), before + 5)

        # Rotation wraps 360 -> 0 and -1 -> 359.
        self.assertTrue(self.ask("image.place", {"id": self.iid, "key": "rotation", "value": 360})["ok"])
        self.assertAlmostEqual(self.im().rotation, 0.0)
        self.assertTrue(self.ask("image.place", {"id": self.iid, "key": "rotation", "value": -1})["ok"])
        self.assertAlmostEqual(self.im().rotation, 359.0)

        # Bad number is refused without touching the map.
        bad = self.ask("image.place", {"id": self.iid, "key": "x", "value": "abc"})
        self.assertFalse(bad["ok"])
        self.assertAlmostEqual(self.im().x, 5.5)

    def test_import_without_pillow_refuses_with_todays_message(self):
        before_count = self.on_engine(lambda e: len(e.doc.images))
        before_undo = self.undo_len()
        with mock.patch("hexmap.deps.pillow_available", return_value=False):
            r = self.ask("image.import", {"path": "map.png"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["error"], "This feature needs Pillow.")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.images)), before_count)
        self.assertEqual(self.undo_len(), before_undo)

    @unittest.skipUnless(deps.pillow_available(), "needs Pillow")
    def test_import_with_pillow_adds_image_fitted_one_undo_step(self):
        from PIL import Image
        fd, img_path = tempfile.mkstemp(prefix="hexplore-import-", suffix=".png")
        os.close(fd)
        bad_fd, bad_path = tempfile.mkstemp(prefix="hexplore-bad-", suffix=".png")
        os.close(bad_fd)
        try:
            Image.new("RGBA", (80, 40), (30, 120, 220, 255)).save(img_path)
            with open(bad_path, "wb") as f:
                f.write(b"not an image")
            before_undo = self.undo_len()
            r = self.ask("image.import", {"path": img_path, "box": [0.0, 0.0, 10.0, 10.0]})
            self.assertTrue(r["ok"], r)
            new_id = r["value"]["id"]
            im = self.on_engine(lambda e: e.doc.image_layer(new_id))
            self.assertIsNotNone(im)
            self.assertEqual(im.name, os.path.splitext(os.path.basename(img_path))[0])
            self.assertAlmostEqual(im.width, 10.0)
            self.assertAlmostEqual(im.height, 5.0)
            self.assertEqual(self.undo_len(), before_undo + 1)

            # Unreadable file shows today's error message without changing the map.
            bad = self.ask("image.import", {"path": bad_path})
            self.assertFalse(bad["ok"])
            self.assertTrue(bad["error"].startswith("Could not use this image:\n"), bad)
            self.assertEqual(self.undo_len(), before_undo + 1)

            self.assertTrue(self.ask("undo")["ok"])
            self.assertIsNone(self.on_engine(lambda e: e.doc.image_layer(new_id)))
        finally:
            for p in (img_path, bad_path):
                if os.path.exists(p):
                    os.remove(p)

    def test_refused_outside_paint(self):
        for mode in ("annotate", "showcase"):
            self.on_engine(lambda e, m=mode: setattr(next(iter(e.screens.values())), "mode", m))
            before_undo = self.undo_len()
            before_place = self.im().place
            before_crop = self.im().crop
            before_locked = self.im().locked
            for op, args in (
                ("image.drag", {"id": self.iid, "kind": "move", "p0": [0, 0], "p": [1, 1], "commit": True}),
                ("image.place", {"id": self.iid, "key": "x", "value": 9.0}),
                ("image.crop_drag", {"id": self.iid, "kind": "side", "index": 0, "p0": [0, 0], "p": [0, 0.2]}),
                ("image.crop", {"id": self.iid, "reset": True}),
                ("image.lock", {"id": self.iid, "locked": True}),
                ("image.import", {"path": "map.png"}),
            ):
                r = self.ask(op, args)
                self.assertFalse(r["ok"], (mode, op))
                self.assertTrue(r.get("blocked"), (mode, op, r))
            self.assertEqual(self.undo_len(), before_undo)
            self.assertEqual(self.im().place, before_place)
            self.assertEqual(self.im().crop, before_crop)
            self.assertEqual(self.im().locked, before_locked)


if __name__ == "__main__":
    unittest.main()
