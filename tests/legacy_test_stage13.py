"""The old screen's tests from `test_stage13.py` (14.00): moved here when the old screen
was frozen. Named legacy_test_*, so `unittest discover` doesn't run them; kept as a
record of how the old screen behaved, with hexmap/legacy_ui/."""

import helpers

import test_stage13


class Step1301IconToolTest(test_stage13.Step1301IconToolTest):
    """Step1301IconToolTest's tests of the old screen (moved here in 14.00)."""

    def test_the_hints_are_the_old_screens(self):
        from hexmap.legacy_ui.map_view import TOOL_HINTS
        c = self.screen()
        hints = c.numbered[0]["hints"]
        for tool, words in TOOL_HINTS.items():
            if tool == "link":
                self.assertTrue(hints[tool].startswith(words))
                self.assertIn("between the clicks: a portal across Levels.", hints[tool])
            else:
                self.assertEqual(hints[tool], words)


class Step1303MoveTest(test_stage13.Step1303MoveTest):
    """Step1303MoveTest's tests of the old screen (moved here in 14.00)."""

    def test_the_words_are_the_old_screens(self):
        from hexmap.legacy_ui import move_tool
        c = self.screen()
        self.assertEqual(c.numbered[0]["moveIdle"], move_tool.IDLE_TEXT)
        self.assertEqual(move_tool.MODES["swap"][:2], ("Swap", "#ffb74d"))


class Step1302OldScreenTest(test_stage13.Step1302OldScreenTest):
    """Step1302OldScreenTest's tests of the old screen (moved here in 14.00)."""

    def test_canvas_items_without_pillow(self):
        try:
            import tkinter as tk
            root = tk.Tk()
        except Exception as exc:   # no display
            self.skipTest(f"needs a display: {exc}")
        try:
            from hexmap import pattern_draw
            canvas = tk.Canvas(root, width=200, height=200)
            saved = pattern_draw._pillow
            pattern_draw._pillow = False
            try:
                items = pattern_draw.draw_pattern(canvas, self.landmark("p_landmark_cave"),
                                                  100, 100, 80.0, True, "#1a1a1a", "#e0c27a", ())
            finally:
                pattern_draw._pillow = saved
            self.assertTrue(items)
            kinds = {canvas.type(i) for i in items}
            self.assertEqual(kinds, {"line", "polygon"})   # the cave mouth is filled
            widths = {round(float(canvas.itemcget(i, "width")), 6) for i in items
                      if canvas.type(i) == "line"}
            self.assertEqual(widths, {round(0.018 * 80.0, 6)})
        finally:
            root.destroy()
