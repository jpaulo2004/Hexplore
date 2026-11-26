"""Erase's legend (8.12, one row since 9.03): what a click with Erase takes right now,
in the options row where the Swatch Tool's strip sits. It follows Shift, Ctrl (Cmd) and
Alt (Option) as they go down and up, before any click: the chips Paint, Icons, Tags,
Routes and "& everything else" for the rest of a hex, lit in the hover outline's color
when they go (the erase color for routes), then the keys that change the mode. The
modes are map_view.ERASE_MODES (7.09, 10.09)."""

import colorsys
import tkinter as tk
from tkinter import ttk

from ..model import ERASE_ALL, ERASE_ICONS, ERASE_PAINT, ERASE_ROUTES
from .map_view import ALT, MULTI
from .widgets import FitText, Tooltip
from . import theme

DARK_TEXT, LIGHT_TEXT = "#15171c", "#f2efe6"


def text_on(color):
    """Dark or light text, whichever reads better on `color` (a lit chip)."""
    r, g, b = (int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    return DARK_TEXT if colorsys.rgb_to_hls(r, g, b)[1] > 0.55 else LIGHT_TEXT


# The chips (9.03, 10.09): the parts of a hex a click can take, the routes, then one chip
# for everything only Ctrl+Shift+Alt takes. Hand tags go only with everything; the tags
# a color, icon or route brings go with it.
EVERYTHING_ELSE = "& everything else"
CHIPS = ("Paint", "Icons", "Tags", "Routes", EVERYTHING_ELSE)
TIPS = {"Paint": "Its hand paint, with the tags and icons its color brings",
        "Icons": "Its own icons, with the tags they bring",
        "Tags": (f"The tags added to it by hand: only with {MULTI}+Shift+{ALT}. Tags a color, "
                 "icon or route brings go with it (rule tags come back while a rule "
                 "matches)"),
        "Routes": (f"{ALT}: click a route to delete it whole, drag to erase the sections you "
                   f"cross; hexes stay. {MULTI}+Shift+{ALT}: every route touching an erased "
                   "hex, whole"),
        EVERYTHING_ELSE: (f"Name and notes, fields, the attachment, Keep and Block, and portals "
                          f"(from both ends): only with {MULTI}+Shift+{ALT}")}
KEYS = (f"Shift: icons  {ALT}: routes (click whole, drag sections)  {MULTI}+{ALT}: paint "
        f"and icons  {MULTI}+Shift+{ALT}: everything")


def erased(parts):
    """The chips the mode's `parts` light."""
    if ERASE_ALL in parts:
        return list(CHIPS)
    return [name for name, p in (("Paint", ERASE_PAINT), ("Icons", ERASE_ICONS),
                                 ("Routes", ERASE_ROUTES)) if p in parts]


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
                            bd=0, highlightthickness=1, highlightbackground=theme.BORDER)
            chip.pack(side="left", padx=(0, px(3)))
            Tooltip(chip, TIPS[name])
            self.chips[name] = chip
        if keys_below:
            keys = ttk.Label(self, text=KEYS, style="Hint.TLabel")
            keys.pack(side="top", anchor="w", pady=(px(4), 0))
            Tooltip(keys, "Hold these keys while you click to choose what Erase takes")
        else:   # in the room Paint's one row leaves (9.03); the tooltip has it all
            ttk.Separator(row, orient="vertical").pack(side="left", fill="y", padx=px(8))
            keys = FitText(row, KEYS, app.fonts.small, theme.TOOLBAR)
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
                chip.configure(bg=theme.FIELD, fg=theme.MUTED, highlightbackground=theme.BORDER)
