"""Shortcuts: keys from events, lookup, storage, conflicts and swaps, reset."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap.shortcuts import (COMMAND_IDS, DEFAULTS, RESERVED, Shortcuts, display, event_spec,
                              make_spec)


class KeySpecTest(unittest.TestCase):
    def test_letters_ignore_case_and_caps_lock(self):
        self.assertEqual(make_spec("Q"), "q")
        self.assertEqual(event_spec("Q", 0x2, "win"), "q")        # Caps Lock
        self.assertEqual(event_spec("Q", 0x1, "x11"), "Shift+q")  # Shift
        self.assertEqual(event_spec("Z", 0x4 | 0x2, "win"), "Ctrl+z")

    def test_modifiers_per_platform(self):
        self.assertEqual(event_spec("s", 0x20000, "win"), "Alt+s")
        self.assertEqual(event_spec("s", 0x8, "x11"), "Alt+s")
        self.assertEqual(event_spec("s", 0x10, "mac"), "Alt+s")
        self.assertEqual(event_spec("o", 0x8, "mac"), "Ctrl+o")     # Command
        self.assertEqual(event_spec("s", 0x10, "x11"), "s")          # Num Lock is ignored

    def test_special_keys(self):
        self.assertEqual(make_spec("ISO_Left_Tab"), "Shift+Tab")
        self.assertEqual(make_spec("plus", shift=True), "plus")     # Shift is part of "+"
        self.assertEqual(make_spec("Prior", shift=True), "Shift+Prior")
        self.assertIsNone(make_spec("Shift_L"))
        self.assertIsNone(make_spec("Control_R", ctrl=True))

    def test_display(self):
        self.assertEqual(display("Ctrl+Shift+z"), "Ctrl+Shift+Z")
        self.assertEqual(display("Ctrl+o", mac=True), "Cmd+O")
        self.assertEqual(display("Next"), "Page Down")
        self.assertEqual(display("Alt+w"), "Alt+W")
        self.assertEqual(display("plus"), "+")


class ShortcutTableTest(unittest.TestCase):
    def test_defaults(self):
        s = Shortcuts()
        # 9.02: the Orthodox layout, one key each (the user's own keys); Stage 10's tool
        # keys (10.01): Move 4, Erase Q, the Route Tool W, the Portal Tool E; 16.04: Token Tool R.
        for key, cid in (("1", "tool.select"), ("2", "tool.paint"), ("3", "tool.stamp"),
                         ("4", "tool.move"), ("q", "tool.erase"), ("w", "tool.path"),
                         ("e", "tool.link"), ("r", "tool.token"),
                         ("c", "view.labels"), ("f", "view.fit"),
                         ("Escape", "edit.clear_selection"),
                         ("Tab", "mode.next"), ("Shift+Tab", "mode.previous"),
                         ("F3", "mode.showcase"), ("Ctrl+f", "find.focus"),
                         ("Ctrl+y", "edit.redo")):
            self.assertEqual(s.lookup(key), cid, key)
        # T is free; R was bound to tool.token in 16.04.
        for key in ("Home", "Ctrl+Shift+z", "Ctrl+o", "Ctrl+r", "t"):
            self.assertIsNone(s.lookup(key), key)
        # Reserved for Levels and Scales: not bound.
        for key in RESERVED:
            self.assertIsNone(s.owner(key), key)
        # Every command's default keys are distinct.
        keys = [k for cid in COMMAND_IDS for k in DEFAULTS[cid]]
        self.assertEqual(len(keys), len(set(keys)))

    def test_shift_letter_falls_back_to_the_letter(self):
        s = Shortcuts()
        self.assertEqual(s.lookup("Shift+q"), "tool.erase")
        s.assign("view.fit", "Shift+q", replace=False)
        self.assertEqual(s.lookup("Shift+q"), "view.fit")   # its own binding wins
        self.assertEqual(s.lookup("q"), "tool.erase")

    def test_conflict_swap_and_move(self):
        s = Shortcuts()
        self.assertEqual(s.owner("1"), "tool.select")
        other = s.assign("tool.paint", "1", replace=True, swap=True)
        self.assertEqual(other, "tool.select")
        self.assertEqual(s.keys("tool.paint"), ["1"])
        self.assertEqual(s.keys("tool.select"), ["2"])   # got Paint's old key
        # Move: the other command just loses the key.
        s.assign("tool.stamp", "2", replace=False, swap=False)
        self.assertEqual(s.keys("tool.select"), [])
        self.assertEqual(s.keys("tool.stamp"), ["3", "2"])
        self.assertEqual(s.lookup("2"), "tool.stamp")

    def test_storage_round_trip_keeps_unknown_commands(self):
        s = Shortcuts({"tool.erase": ["x"], "stage9.teleport": ["Ctrl+p"], "bad": "nope"})
        self.assertEqual(s.keys("tool.erase"), ["x"])
        stored = s.to_settings()
        self.assertEqual(stored["stage9.teleport"], ["Ctrl+p"])
        self.assertNotIn("bad", stored)
        self.assertEqual(Shortcuts(stored).keys("tool.erase"), ["x"])
        # Only changed commands are stored.
        self.assertEqual(set(stored), {"tool.erase", "stage9.teleport"})

    def test_a_stored_key_beats_another_commands_default(self):
        s = Shortcuts({"view.fit": ["q"]})
        self.assertEqual(s.lookup("q"), "view.fit")
        self.assertEqual(s.keys("tool.erase"), [])

    def test_clear_and_reset(self):
        s = Shortcuts()
        changes = []
        s.listeners.append(lambda: changes.append(1))
        s.clear("tool.paint")
        self.assertEqual(s.keys("tool.paint"), [])
        self.assertIsNone(s.lookup("2"))
        s.assign("view.fit", "2", replace=False)
        losers = s.reset("tool.paint")   # takes 2 back from Fit
        self.assertEqual(losers, ["view.fit"])
        self.assertEqual(s.keys("tool.paint"), ["2"])
        self.assertEqual(s.keys("view.fit"), ["f"])
        s.assign("tool.erase", "z")
        s.reset_all()
        self.assertTrue(s.is_default())
        self.assertEqual(s.to_settings(), {})
        self.assertGreaterEqual(len(changes), 4)

    def test_labels(self):
        s = Shortcuts()
        self.assertEqual(s.label("tool.paint"), "2")
        s.assign("tool.paint", "p", replace=False)
        self.assertEqual(s.label("tool.paint"), "2 or P")
        self.assertEqual(s.accelerator("edit.redo"), "Ctrl+Y")
        self.assertEqual(s.accelerator("file.save", mac=True), "Cmd+S")
        self.assertEqual(s.accelerator("file.open"), "")
        self.assertEqual(s.label("edit.shortcuts"), "")


if __name__ == "__main__":
    unittest.main()
