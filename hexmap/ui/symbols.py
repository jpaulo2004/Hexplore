"""The buttons that show a symbol (7.25 to 7.28): the panel header buttons (close,
stash, the pop-outs, dock), the stash buttons that bring a panel back (7.27) and the
strips' + hexagon (8.08).

Since 9.17 each symbol is an image from the icon set (icon_images.py): grey, and its
second state (near-white) under the pointer.
"""

import tkinter as tk

from .icon_images import NORMAL, STATE2, icon_image, scale_of
from .widgets import Tooltip
from . import theme

# A header button's symbol -> its icon id. A stash button (boxed) shows "stash-<symbol>".
HEADER_ICONS = {"close": "close", "stash": "stash", "popout": "popout",
                "window": "popout-window", "float": "popout-float", "dock": "dock",
                "undock": "undock", "plushex": "plus-hexagon"}
STASH_ICONS = {"find", "layers", "scales", "grid", "view", "overlays", "tags", "priority",
               "icons", "details", "hover", "levels"}   # scales: 10.11


def symbol_icon(symbol, boxed):
    """The icon id a SymbolButton shows for `symbol`."""
    if boxed:
        symbol = "details" if symbol == "card" else symbol
        return f"stash-{symbol}" if symbol in STASH_ICONS else "stash-square"
    return HEADER_ICONS.get(symbol, "stash-square")


class SymbolButton(tk.Canvas):
    """A small button showing a symbol. `boxed` makes the square stash buttons (a
    border, a little bigger); otherwise it is a bare symbol for a panel header.
    `size` (pixels) overrides either size (the strips' + hexagon, 8.08)."""

    def __init__(self, parent, px, symbol, command, tip="", bg=None, boxed=False, size=None):
        s = size or (px(24) if boxed else px(18))
        bg = bg or theme.BUTTON   # the current theme's (10.13)
        super().__init__(parent, width=s, height=s, bg=bg, highlightthickness=1 if boxed else 0,
                         highlightbackground=theme.BORDER, highlightcolor=theme.BORDER, bd=0,
                         cursor="hand2")
        self.px, self.size, self.command, self.boxed = px, s, command, boxed
        self.symbol = None
        self._state = NORMAL
        self._item = self.create_image(s / 2, s / 2)
        self.set_symbol(symbol)
        self.bind("<Enter>", lambda e: self._shade(STATE2))
        self.bind("<Leave>", lambda e: self._shade(NORMAL))
        self.bind("<ButtonRelease-1>", self._click)
        self.tooltip = Tooltip(self, tip) if tip else None

    def _image(self):
        return icon_image(symbol_icon(self.symbol, self.boxed), scale_of(self.px), self._state,
                          self, self.cget("bg"))

    def _shade(self, state):
        self._state = state
        self.itemconfigure(self._item, image=self._image())

    def _click(self, e):
        if 0 <= e.x < self.size and 0 <= e.y < self.size:
            self.command()

    def set_symbol(self, symbol):
        self.symbol = symbol
        self.itemconfigure(self._item, image=self._image())
