"""Erase's legend (8.12): what a click with Erase takes right now, in the options row
where the Paintbrush's strip sits. It follows Shift, Ctrl (Cmd) and Alt (Option) as
they go down and up, before any click: a short name for the mode ("Erase paint",
"Erase everything") and every part of a hex, lit in the hover outline's color when it
goes. The modes are map_view.ERASE_MODES (7.09)."""

import tkinter as tk
from tkinter import ttk

from ..model import ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_TAGS
from .map_view import ALT, MULTI
from .tag_strip import text_on
from .theme import BORDER, FIELD, MUTED
from .widgets import Tooltip

# The parts of a hex, as the legend names them, and what takes each.
PARTS = (("Paint", ERASE_PAINT), ("Icons", ERASE_ICONS), ("Tags", ERASE_TAGS),
         ("Name and notes", ERASE_ALL), ("Fields", ERASE_ALL), ("Attachment", ERASE_ALL),
         ("Keep and Block", ERASE_ALL), ("Links", ERASE_ALL))
TIPS = {"Paint": "Its hand paint, with the tags and icons its color brings",
        "Icons": "Its own icons",
        "Tags": "Its hand tags (rule tags come back while a rule matches)",
        "Keep and Block": "Rule tags kept or blocked on it",
        "Links": "Its links, from both ends"}
KEYS = (f"Shift: icons   {MULTI}: tags   Shift+{MULTI}: both   {ALT}: paint, tags and icons   "
        f"{MULTI}+{ALT}: everything")


def mode_name(label):
    """The legend's name for a mode: its undo label, "Erase paint" for a plain click."""
    return "Erase paint" if label == "Erase" else label


def erased(parts):
    """The legend's parts (names) the mode's `parts` take."""
    if ERASE_ALL in parts:
        return [name for name, _p in PARTS]
    return [name for name, p in PARTS if p in parts]


class EraseLegend(ttk.Frame):
    """The mode's name and the parts' chips in a row, and the keys that change the mode
    at the right of it, or (keys_below, for Annotate's small toolbar) under it."""

    def __init__(self, parent, app, keys_below=False, style="Toolbar.TFrame"):
        super().__init__(parent, style=style)
        self.app = app
        px = app.px
        row = ttk.Frame(self, style=style)
        row.pack(side="top", fill="x")
        self.name = ttk.Label(row, text="", style="Title.TLabel", width=24)
        self.name.pack(side="left", padx=(0, px(8)))
        self.chips = {}
        for name, _part in PARTS:
            chip = tk.Label(row, text=name, font=app.fonts.small, padx=px(6), pady=px(2),
                            bd=0, highlightthickness=1, highlightbackground=BORDER)
            chip.pack(side="left", padx=(0, px(3)))
            if name in TIPS:
                Tooltip(chip, TIPS[name])
            self.chips[name] = chip
        keys = ttk.Label(self if keys_below else row, text=KEYS, style="Hint.TLabel")
        if keys_below:
            keys.pack(side="top", anchor="w", pady=(px(4), 0))
        else:
            keys.pack(side="left", padx=(px(10), 0))
        self.mode = None   # shown once the tools are set up (app._on_tool_change)

    def show(self, state):
        """Show the mode for the modifier keys in event `state`."""
        parts, label, color = self.app.map_view.erase_mode(state)
        mode = (label, color)
        if mode == self.mode:
            return
        self.mode = mode
        self.name.configure(text=mode_name(label))
        on = set(erased(parts))
        for name, chip in self.chips.items():
            if name in on:
                chip.configure(bg=color, fg=text_on(color), highlightbackground=color)
            else:
                chip.configure(bg=FIELD, fg=MUTED, highlightbackground=BORDER)
