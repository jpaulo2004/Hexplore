"""Erase's legend (8.12, one row since 9.03): what a click with Erase takes right now,
in the options row where the Swatch Tool's strip sits. It follows Shift, Ctrl (Cmd) and
Alt (Option) as they go down and up, before any click: the chips Paint, Icons, Tags,
Routes and "& everything else" for the rest of a hex, lit in the hover outline's color
when they go (the erase color for routes), then the keys that change the mode. The
modes are map_view.ERASE_MODES (7.09, 10.09). Then "Make inherited icons
permanent?" (11.16), at the row's end: unticked, the icon keys also take the icons a hex
gets from its tags and swatch, on that hex only, and the lit Icons chip's tooltip says
so."""

import tkinter as tk
from tkinter import ttk

from ..model import ERASE_ICONS, ERASE_ALL
from .widgets import FitText, Tooltip
from . import theme

# The legend's words and chips live in tool_words (13.05: the engine sends them to the
# new screen too).
from ..tool_words import (ALT, CHIPS, DARK_TEXT, EVERYTHING_ELSE, KEEP_TEXT,  # noqa: F401
                          KEEP_TIP, KEYS, KEYS_TIP, LIGHT_TEXT, MULTI, TIPS, erased, text_on)


class EraseLegend(ttk.Frame):
    """The chips in a row, then a divider and the keys that change the mode, or
    (keys_below, for Annotate's small toolbar) the keys under the chips."""

    def __init__(self, parent, app, keys_below=False, style="Toolbar.TFrame"):
        super().__init__(parent, style=style)
        self.app = app
        px = app.px
        row = ttk.Frame(self, style=style)
        row.pack(side="top", fill="x")
        # "Make inherited icons permanent?" (11.16) at the row's end. It is packed first so
        # that a narrow window cuts the chips' end and the keys, not the box; in the main
        # toolbar its words take two short lines.
        self.keep_box = ttk.Checkbutton(
            row, text=KEEP_TEXT if keys_below else KEEP_TEXT.replace(" icons ", "\nicons ", 1),
            variable=app.keep_inherited_var,
            command=self._on_keep, takefocus=0,
            style="Toolbar.TCheckbutton" if style == "Toolbar.TFrame" else "TCheckbutton")
        self.keep_box.pack(side="right", padx=(px(6), 0))
        self.chips = {}
        for name in CHIPS:
            chip = tk.Label(row, text=name, font=app.fonts.small, padx=px(6), pady=px(2),
                            bd=0, highlightthickness=1, highlightbackground=theme.BORDER)
            chip.pack(side="left", padx=(0, px(3)))
            Tooltip(chip, self._icons_tip if name == "Icons" else TIPS[name])
            self.chips[name] = chip
        Tooltip(self.keep_box, KEEP_TIP)
        if keys_below:
            keys = ttk.Label(self, text=KEYS, style="Hint.TLabel")
            keys.pack(side="top", anchor="w", pady=(px(4), 0))
            Tooltip(keys, KEYS_TIP)
        else:   # in the room Paint's one row leaves (9.03); the tooltip has it all
            ttk.Separator(row, orient="vertical").pack(side="left", fill="y", padx=px(8))
            keys = FitText(row, KEYS, app.fonts.small, theme.TOOLBAR)
            keys.pack(side="left", fill="x", expand=True)
        self.keys = keys
        # (undo label, color, icons go?) of the mode shown; set once the tools are set up
        # (app._on_tool_change). The lit chips say the mode; the label names it in Undo.
        self.mode = None

    def _icons_tip(self):
        """The Icons chip's tooltip: with the box unticked and icons going, the inherited
        ones go too (11.16)."""
        lit = self.mode is not None and self.mode[2]
        return TIPS["Icons+" if lit and not self.app.keep_inherited_var.get() else "Icons"]

    def _on_keep(self):
        self.app._on_keep_inherited()
        self.mode = None   # shown again with the box as it is now
        self.show(0)

    def show(self, state):
        """Show the mode for the modifier keys in event `state`."""
        parts, label, color = self.app.map_view.erase_mode(state)
        mode = (label, color, ERASE_ICONS in parts or ERASE_ALL in parts)
        if mode == self.mode:
            return
        self.mode = mode
        on = set(erased(parts))
        for name, chip in self.chips.items():
            if name in on:
                chip.configure(bg=color, fg=text_on(color), highlightbackground=color)
            else:
                chip.configure(bg=theme.FIELD, fg=theme.MUTED, highlightbackground=theme.BORDER)
