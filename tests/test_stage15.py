"""Unit tests for Stage 15 (the engine, no browser), one class per step."""

import os
import unittest
from unittest import mock

import helpers  # noqa: F401
from stage12_helpers import EngineCase

from hexmap import deps
from hexmap.rule_text import SYNTAX_HELP
from hexmap.shortcuts import Shortcuts, controls_text


class Step1502HelpEngineTest(EngineCase, unittest.TestCase):
    """15.02: Help menu requests (Controls, Auto-tag Rule Syntax, Install Pillow,
    Show Warnings Again, About) and key-table broadcasts on shortcut changes."""

    def test_controls_and_syntax(self):
        c = self.screen()
        r = c.request("help.controls")
        self.assertTrue(r["ok"])
        v = r["value"]
        self.assertEqual(v["title"], "Controls")
        self.assertEqual(v["text"], controls_text(Shortcuts()))
        self.assertIn("Orthodox layout", v["text"])
        self.assertIn("1: Select tool", v["text"])
        self.assertIn("A and D step", v["text"])

        r2 = c.request("help.syntax")
        self.assertTrue(r2["ok"])
        self.assertEqual(r2["value"], {"title": "Auto-tag rule syntax", "text": SYNTAX_HELP})

    def test_controls_follows_layout_and_key_changes_and_pushes_keys(self):
        c = self.screen()
        n = c.n
        self.on_engine(lambda e: (e.set_setting("shortcut_layout", "southpaw"),
                                  e.set_setting("shortcuts", {"view.fit": ["r"]})))
        c.pump(lambda m: m.get("n", 0) > n and "keys" in m)
        keys_msg = next(m["keys"] for m in reversed(c.since(n)) if "keys" in m)
        self.assertEqual(keys_msg["layout"], "southpaw")
        self.assertEqual(keys_msg["keys"]["view.fit"], ["r"])
        r = c.request("help.controls")
        self.assertIn("Southpaw layout", r["value"]["text"])
        self.assertIn("K and ; step", r["value"]["text"])
        self.assertIn("R: Fit grid to window", r["value"]["text"])
        self.assertIn("0: Select tool", r["value"]["text"])

    def test_pillow_warnings_and_about(self):
        c = self.screen()
        with mock.patch.object(deps, "pillow_available", return_value=True), \
                mock.patch.object(deps, "pillow_version", return_value="13.0.0"):
            r = c.request("help.pillow")
            self.assertEqual(r["value"], {
                "installed": True,
                "version": "13.0.0",
                "title": "Pillow",
                "text": "Pillow is already installed (13.0.0).",
            })
        with mock.patch.object(deps, "pillow_available", return_value=False):
            self.assertEqual(c.request("help.pillow")["value"], {"installed": False})

        self.on_engine(lambda e: e.set_setting("dont_ask", ["clear_paint"]))
        rw = c.request("help.warnings")
        self.assertEqual(rw["value"]["note"], "Questions you chose not to see will be asked again.")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("dont_ask")), [])

        ra = c.request("help.about")
        self.assertEqual(ra["value"]["title"], "About")
        folder = self.on_engine(lambda e: os.path.dirname(e.files.library.path))
        self.assertTrue(ra["value"]["text"].startswith("Hexplore\n\n"))
        self.assertIn("odd-r for pointy-top and odd-q for flat-top", ra["value"]["text"])
        self.assertIn(folder, ra["value"]["text"])


if __name__ == "__main__":
    unittest.main()
