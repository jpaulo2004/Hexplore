"""Stash (7.27): put a panel away, and get it back with one click.

Stashing hides a panel (the hover window, a left-panel section, Hex details, or one
of the panels floating over the map) and adds a small square button showing its
symbol, with its name as a tooltip. Clicking the button brings the panel back exactly
as it was: its place in the panel, open or folded, its place over the map. Which
panels are stashed is remembered (settings.json, "stashed").

Where the buttons are: in Paint, at the top of the left panel, or down its slim strip
while the panel is folded away. Annotate and Showcase hide the side panels, so there
they sit in a small tray floating over the map, shown only while one of that mode's
panels is stashed. Each mode shows the buttons of the panels it has.
"""

import tkinter as tk

from ..modes import PAINT
from .floating import Floater, Spot
from .symbols import SymbolButton
from . import theme

PER_ROW = 8   # buttons in a row at the top of the left panel


class StashItem:
    """A panel that can be stashed: `hide()` and `show()` put it away and back;
    `modes` are the modes it belongs to."""

    def __init__(self, key, name, symbol, modes, hide, show):
        self.key, self.name, self.symbol = key, name, symbol
        self.modes, self.hide, self.show = set(modes), hide, show


class Stash:
    def __init__(self, app):
        self.app = app
        px = app.px
        self.items = {}
        saved = app.settings.get("stashed")
        # In the order they were stashed, so the newest button comes last.
        self.stashed = list(dict.fromkeys(k for k in saved if isinstance(k, str))) \
            if isinstance(saved, list) else []
        self.row = tk.Frame(app.left.top, bg=theme.PANEL)
        self.column = tk.Frame(app.left.strip, bg=theme.PANEL)
        self.tray = Floater(app, "stash", "Stashed", side_grip=True,
                            default=Spot(px(12), px(96), "left", "top"))
        self.buttons = {}

    def add(self, key, name, symbol, modes, hide, show):
        self.items[key] = StashItem(key, name, symbol, modes, hide, show)

    def is_stashed(self, key):
        return key in self.stashed

    def stash(self, key, quiet=False):
        """Put a panel away; unless `quiet`, the status bar says where its button went."""
        item = self.items.get(key)
        if item is None or key in self.stashed:
            return
        self.stashed.append(key)
        item.hide()
        self.refresh()
        self._save()
        if quiet:
            return
        where = ("at the top of the left panel" if self.app.mode == PAINT
                 else "in the Stashed tray over the map")
        self.app.flash_status(f"{item.name} is stashed. Its button {where} brings it back.")

    def unstash(self, key):
        if key not in self.stashed:
            return
        self.stashed.remove(key)
        item = self.items.get(key)
        if item is not None:
            item.show()
        self.refresh()
        self._save()

    def _save(self):
        self.app.settings.set("stashed", list(self.stashed))

    def shown_keys(self):
        """The stashed panels of the mode on screen, oldest first."""
        mode = self.app.mode
        return [k for k in self.stashed if k in self.items and mode in self.items[k].modes]

    def refresh(self):
        """Put the buttons where the mode and the left panel show them."""
        app, px = self.app, self.app.px
        for b in self.buttons.values():
            b.destroy()
        self.buttons = {}
        keys = self.shown_keys()
        paint = app.mode == PAINT
        holder = (self.tray.body if not paint else
                  self.column if app.left.collapsed else self.row)
        for i, key in enumerate(keys):
            item = self.items[key]
            b = SymbolButton(holder, px, item.symbol, lambda k=key: self.unstash(k),
                             f"{item.name} (stashed): click to bring it back", bg=theme.PANEL,
                             boxed=True)
            if holder is self.row:
                b.grid(row=i // PER_ROW, column=i % PER_ROW, padx=(0, px(4)), pady=(0, px(4)))
            elif holder is self.column:
                b.pack(side="top", pady=(px(6), 0))
            else:
                b.pack(side="left", padx=px(3), pady=px(4))
            self.buttons[key] = b
        if keys and holder is self.row:
            self.row.pack(side="top", anchor="w", padx=px(14), pady=(px(10), 0))
        else:
            self.row.pack_forget()
        if keys and holder is self.column:
            self.column.pack(side="top")
        else:
            self.column.pack_forget()
        if keys and holder is self.tray.body:
            self.tray.show()
        else:
            self.tray.hide()
