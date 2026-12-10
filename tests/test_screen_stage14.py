"""Stage 14: the new screen's panels in Google Chrome. One class per step, in order, then
a restart test; skipped where Chrome isn't installed."""

import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

import helpers  # noqa: F401
import stage12_helpers
from chrome import CHROME, NO_CHROME, ScreenCase
from stage12_helpers import as_today, new_words


@unittest.skipIf(CHROME is None, NO_CHROME)
class Step1400AsTodayTest(ScreenCase):
    """14.00: the word test, on a small page of its own and a made-up piece."""

    PAGE = """(() => {
      const box = document.createElement('div');
      box.id = 'wt'; box.style.cssText = 'position:fixed;left:10px;top:10px;width:300px;z-index:99';
      box.innerHTML = `<h3>Layers</h3>
        <div style="display:flex;gap:8px"><button id="wt-a">Add above</button><button>Delete</button></div>
        <label><input type="checkbox"> Show images</label>
        <div style="display:none">Hidden away</div>
        <input type="text" value="Surface">`;
      document.body.appendChild(box);
      const a = document.getElementById('wt-a');
      a.hxTip = 'Add a Level above this one'; a.dataset.tip = '';
      return true; })()"""

    def setUp(self):
        super().setUp()
        self.inv = tempfile.mkdtemp(prefix="hexplore14-inv-")
        self.patch = mock.patch.object(stage12_helpers, "INVENTORY", self.inv)
        self.patch.start()
        self.page.eval(self.PAGE)

    def tearDown(self):
        self.patch.stop()
        shutil.rmtree(self.inv, ignore_errors=True)
        super().tearDown()

    def piece(self, texts, name="made-up"):
        words = [{"text": t, "kind": "tooltip" if t.startswith("Add a") else "label"}
                 for t in texts]
        with open(os.path.join(self.inv, name + ".json"), "w", encoding="utf-8") as f:
            json.dump({"piece": name, "words": words, "menus": {}}, f)
        return name

    TODAY = ["Layers", "Add above", "Add a Level above this one", "Delete", "Show images",
             "Surface"]

    def test_screen_order_with_tooltips_and_hidden_left_out(self):
        self.assertEqual(new_words(self.page, "#wt"), self.TODAY)

    def test_the_same_words_pass(self):
        as_today(self.page, self.piece(self.TODAY), "#wt")

    def test_a_missing_text_fails(self):
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece(self.TODAY + ["Rename..."]), "#wt")

    def test_a_text_of_its_own_fails(self):
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece([t for t in self.TODAY if t != "Delete"]), "#wt")

    def test_another_order_fails(self):
        moved = ["Layers", "Delete", "Add above", "Add a Level above this one",
                 "Show images", "Surface"]
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece(moved), "#wt")

    def test_a_missing_tooltip_fails(self):
        with self.assertRaises(AssertionError):
            as_today(self.page, self.piece([t for t in self.TODAY if not t.startswith("Add a")]),
                     "#wt")

    def test_differences_on_purpose_pass(self):
        today = ["Layers", "Add above", "Add a Level above this one", "Rename...", "Show images",
                 "Surface"]
        as_today(self.page, self.piece(today), "#wt",
                 differs={"Rename...": "left out (a line of the brief)",
                          "Delete": "its own (a line of the brief)"})

    def test_whitespace_is_one_space(self):
        as_today(self.page, self.piece(["Layers", "Add  above", "Add a Level\nabove this one",
                                        "Delete", "Show images", "Surface"]), "#wt")


if __name__ == "__main__":
    unittest.main()
