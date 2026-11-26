"""The Move tool (8.14): press on a hex and drag it, or the selection it is part of, to
a new place. A ghost of the hexes follows the pointer, snapped to the grid, outlined in
the mode's color. The keys held when you let go choose what the drop does (Shift: swap,
Ctrl or Cmd: duplicate, neither: move); the options row says it as the keys go down and
up. Esc cancels; letting go over their own place does nothing. The document does the
moving (Document.move_hexes, 8.13)."""

from tkinter import ttk

from ..colors import CELL, ERASE
from ..hexmath import hex_to_pixel
from ..icons import hex_corners
from ..model import DUPLICATE, EDIT_MOVE, MOVE, SWAP, TagError
from ..photos import fill_color, is_special
from ..shortcuts import modifiers
from .theme import IS_MAC
from .widgets import FitText
from . import theme

MULTI = "Cmd" if IS_MAC else "Ctrl"
# Each mode's name, the color of its ghost, and the pointer over the map while it holds.
# Move's is the theme's accent (None here: read when it is drawn, 10.13).
MODES = {MOVE: ("Move", None, "fleur"), SWAP: ("Swap", "#ffb74d", "exchange"),
         DUPLICATE: ("Duplicate", "#81c784", "plus")}
REFUSED = ("Can't drop here", ERASE, "X_cursor")
IDLE_TEXT = (f"Drag a hex, or the selection, to a new place. Hold Shift when you let go to "
             f"swap, {MULTI} to duplicate. Esc cancels.")


def mode_of(state, platform):
    """The drop mode for the keys held: Ctrl (Cmd) duplicates, Shift swaps, else move.
    Alt is left out: Alt+click dives into a Scale (S6-27)."""
    ctrl, _alt, shift = modifiers(state, platform)
    return DUPLICATE if ctrl else (SWAP if shift else MOVE)


def hexes_text(n):
    return f"{n} hex" if n == 1 else f"{n} hexes"


def plan_text(doc, plan):
    """What a drop with this plan does, for the options row."""
    n = len(plan.moved)
    if plan.outside:
        return f"{hexes_text(len(plan.outside))} would land off the map"
    if not plan.mapping:
        return f"{hexes_text(n)} over their own place: nothing moves"
    if plan.mode == SWAP:
        moved = set(plan.moved)
        there = sum(1 for h in plan.mapping if h not in moved and doc.cells.get(h) is not None
                    and not doc.cells[h].is_empty())
        return f"Swap {hexes_text(n)}" + (f" with the {hexes_text(there)} there" if there
                                          else ": nothing is there")
    verb = "Move" if plan.mode == MOVE else "Duplicate"
    lost = len(plan.overwritten)
    return f"{verb} {hexes_text(n)}" + (f": {lost} will be overwritten" if lost else "")


def done_text(plan):
    """What a drop did, for the status bar."""
    verb = {MOVE: "Moved", SWAP: "Swapped", DUPLICATE: "Duplicated"}[plan.mode]
    lost = len(plan.overwritten)
    return f"{verb} {hexes_text(len(plan.moved))}" + (f" ({lost} overwritten)." if lost
                                                      else ".")


class MoveBar(ttk.Frame):
    """The Move tool's options row (Paint's toolbar and Annotate's): the mode and what
    the drop will do."""

    def __init__(self, parent, app, style="Toolbar.TFrame", wrap=0):
        super().__init__(parent, style=style)
        self.name = ttk.Label(self, text="Move", style="Title.TLabel")
        self.name.pack(side="left", padx=(0, app.px(8)))
        if wrap:   # Annotate's toolbar: wrapped at `wrap`
            self.text = ttk.Label(self, text=IDLE_TEXT, wraplength=wrap, justify="left")
            self.text.pack(side="left")
        else:      # Paint's one-row toolbar (9.03): in the room the row leaves it
            self.text = FitText(self, IDLE_TEXT, app.fonts.ui, theme.TOOLBAR, fg=theme.FG)
            self.text.pack(side="left", fill="x", expand=True)
        self.line = IDLE_TEXT   # the whole line, however it is shown

    def show(self, name, text):
        self.name.configure(text=name)
        self.line = text
        if isinstance(self.text, FitText):
            self.text.set(text)
        else:
            self.text.configure(text=text)


class MoveGesture:
    """One drag with the Move tool, from the press to the drop (or Esc)."""

    def __init__(self, view, h, state):
        self.mv = view
        self.app = view.app
        doc = self.app.doc
        sel = self.app.selection.hexes
        self.hexes = sorted(sel) if h in sel else [h]
        self.start = h
        self.delta = (0, 0)
        self.mode = mode_of(state, self.app.platform)
        self.plan = doc.move_plan(self.hexes, self.delta, self.mode)
        self._ghost(doc)
        self._show()

    # ------------------------------------------------ the ghost
    def _ghost(self, doc):
        """The moving hexes' looks over the map, with their outlines; moved as a whole."""
        c, v = self.mv.canvas, self.mv.view
        color = MODES[self.mode][1] or theme.ACCENT
        for h in self.hexes:
            fill = doc.effective_fill(h)
            fill = CELL if fill is None or is_special(fill) else fill_color(fill)
            x, y = v.center(h)
            pts = [p for xy in hex_corners(x, y, v.size * 0.97, v.pointy) for p in xy]
            c.create_polygon(pts, fill=fill, stipple="gray50", outline=color, width=2,
                             tags=("move_ghost",))
        self._offset = (0.0, 0.0)

    def _recolor(self):
        _name, color, cursor = REFUSED if self.plan.outside else MODES[self.mode]
        self.mv.canvas.itemconfigure("move_ghost", outline=color or theme.ACCENT)
        self.mv._set_cursor(cursor)

    def _show(self):
        self._recolor()
        name = REFUSED[0] if self.plan.outside else MODES[self.mode][0]
        self.app.show_move_text(name, plan_text(self.app.doc, self.plan))

    # ------------------------------------------------ dragging
    def drag(self, e):
        h = self.mv.view.hex_at(e.x, e.y)
        delta = (h[0] - self.start[0], h[1] - self.start[1])
        if delta == self.delta:
            return
        self.delta = delta
        v = self.mv.view
        x, y = hex_to_pixel(delta[0], delta[1], v.size, v.pointy)
        self.mv.canvas.move("move_ghost", x - self._offset[0], y - self._offset[1])
        self._offset = (x, y)
        self.plan = self.app.doc.move_plan(self.hexes, delta, self.mode)
        self._show()

    def keys(self, state):
        """Shift or Ctrl went down or up: the mode the drop would use now."""
        mode = mode_of(state, self.app.platform)
        if mode != self.mode:
            self.mode = mode
            self.plan = self.app.doc.move_plan(self.hexes, self.delta, mode)
            self._show()

    # ------------------------------------------------ the end
    def end(self):
        self.mv.canvas.delete("move_ghost")
        self.mv.restore_cursor()
        self.app.show_move_text(MODES[self.mode][0], IDLE_TEXT)

    def drop(self, e):
        """Let go: the keys held now decide the mode (the drop seals it)."""
        self.keys(e.state)
        self.end()
        app, plan = self.app, self.plan
        if plan.outside:
            app.flash_status(f"Can't drop here: {plan_text(app.doc, plan)}.")
            return
        if not plan.mapping:
            return
        try:
            app.doc.move_hexes(self.hexes, self.delta, self.mode)
        except TagError as exc:
            app.flash_status(str(exc))
            return
        # The selection goes with the hexes (to the copies, for a duplicate).
        if set(self.hexes) <= app.selection.hexes:
            app.selection.set_many([plan.mapping[h] for h in self.hexes],
                                   anchor=plan.mapping[self.start])
            app.selection_changed()
        app.flash_status(done_text(plan))


def can_start(app):
    """Whether the mode allows moving hexes; if not, say why."""
    if app.doc.allows(EDIT_MOVE):
        return True
    app.explain_blocked(EDIT_MOVE)
    return False

