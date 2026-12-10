"""Image layers' handles and crop mode, the engine's side (Stage 14b, built by Gemini;
14.01 made this file): the requests in hexmap/door_images.py, tested without a browser.
Gemini adds its tests here."""

import unittest

import helpers  # noqa: F401  (puts the app on the path)


class ImagesHookupsTest(unittest.TestCase):
    """14.01: the image layers' requests are part of the engine's request table."""

    def test_its_requests_are_the_engines(self):
        from hexmap import door, door_images
        self.assertIsInstance(door_images.OPS, dict)
        for name, fn in door_images.OPS.items():
            self.assertIs(door.OPS.get(name), fn, name)


if __name__ == "__main__":
    unittest.main()
