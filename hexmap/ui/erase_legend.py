"""Erase's legend (8.12, one row since 9.03): what a click with Erase takes right now,
in the options row where the Paintbrush's strip sits. It follows Shift, Ctrl (Cmd) and
Alt (Option) as they go down and up, before any click: the chips Paint, Icons and Tags,
and "& everything else" for the rest of a hex, lit in the hover outline's color when
they go, then the keys that change the mode. The modes are map_view.ERASE_MODES (7.09)."""

import tkinter as tk
from tkinter import ttk

from ..model import ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_TAGS
from .map_view import ALT, MULTI
from .tag_strip import text_on
from .theme import BORDER, FIELD, MUTED, TOOLBAR
from .widgets import FitText, Tooltip

# The parts of a hex, and what takes each.
PARTS = (("Paint", ERASE_PAINT), ("Icons", ERASE_ICONS), ("Tags", ERASE_TAGS),
         ("Name and notes", ERASE_ALL), ("Fields", ERASE_ALL), ("Attachment", ERASE_ALL),
         ("Keep and Block", ERASE_ALL), ("Links", ERASE_ALL))
# The chips (9.03): the parts a plain or Shift/Ctrl/Alt click can take, then one chip for
# everything only Ctrl+Alt takes.
EVERYTHING_ELSE = "& everything else"
CHIPS = ("Paint", "Icons", "Tags", EVERYTHING_ELSE)
TIPS = {"Paint": "Its hand paint, with the tags and icons its color brings",
        "Icons": "Its own icons",
        "Tags": "Its hand tags (rule tags come back while a rule matches)",
        EVERYTHING_ELSE: (f"Name and notes, fields, the attachment, Keep and Block, and links "
                          f"(from both ends): only with {MULTI}+{ALT}")}
KEYS = (f"Shift: icons  {MULTI}: tags  Shift+{MULTI}: both  {ALT}: paint, tags and icons  "
        f"{MULTI}+{ALT}: everything")


def erased(parts):
    """The chips the mode's `parts` light."""
    if ERASE_ALL in parts:
        return list(CHIPS)
    return [name for name, p in PARTS[:3] if p in parts]


class EraseLegend(ttk.Frame):
    """The chips in a row, then a divider and the keys that change the mode, or
    (keys_below, for Annotate's small toolbar) the keys under the chips."""

    def __init__(self, parent, app, keys_below=False, style="Toolbar.TFrame"):
        super().__init__(parent, style=style)
        self.app = app
        px = app.px
        row = ttk.Frame(self, style=style)
        row.pack(side="top", fill="x")
        self.chips = {}
        for name in CHIPS:
            chip = tk.Label(row, text=name, font=app.fonts.small, padx=px(6), pady=px(2),
                            bd=0, highlightthickness=1, highlightbackground=BORDER)
            chip.pack(side="left", padx=(0, px(3)))
            Tooltip(chip, TIPS[name])
            self.chips[name] = chip
        if keys_below:
            keys = ttk.Label(self, text=KEYS, style="Hint.TLabel")
            keys.pack(side="top", anchor="w", pady=(px(4), 0))
            Tooltip(keys, "Hold these keys while you click to choose what Erase takes")
        else:   # in the room Paint's one row leaves (9.03); the tooltip has it all
            ttk.Separator(row, orient="vertical").pack(side="left", fill="y", padx=px(8))
            keys = FitText(row, KEYS, app.fonts.small, TOOLBAR)
            keys.pack(side="left", fill="x", expand=True)
        self.keys = keys
        # (undo label, color) of the mode shown; set once the tools are set up
        # (app._on_tool_change). The lit chips say the mode; the label names it in Undo.
        self.mode = None

    def show(self, state):
        """Show the mode for the modifier keys in event `state`."""
        parts, label, color = self.app.map_view.erase_mode(state)
        mode = (label, color)
        if mode == self.mode:
            return
        self.mode = mode
        on = set(erased(parts))
        for name, chip in self.chips.items():
            if name in on:
                chip.configure(bg=color, fg=text_on(color), highlightbackground=color)
            else:
                chip.configure(bg=FIELD, fg=MUTED, highlightbackground=BORDER)
