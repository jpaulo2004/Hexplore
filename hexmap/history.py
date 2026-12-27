"""Undo/redo command stack. No tkinter here.

Every undoable step is an Edit holding before/after snapshots of whatever it
touched: hexes, tag definitions, and map-level values such as the priority
list. The Document records the snapshots and applies them on undo/redo; this
module only manages the stacks.
"""

import copy
import itertools

_edit_ids = itertools.count(1)


def by_player(edit):
    """Whether a player made this step (a token they moved)."""
    return isinstance(edit.who, str) and edit.who.startswith("player:")


def _tokens_touched(edit):
    """The ids of the tokens a step changed."""
    before, after = edit.state.get("player_layer", (None, None))
    was = {t.id: t.to_dict() for t in before.tokens} if before is not None else {}
    now = {t.id: t.to_dict() for t in after.tokens} if after is not None else {}
    return {tid for tid in was.keys() | now.keys() if was.get(tid) != now.get(tid)}


class Edit:
    """One undoable step."""

    def __init__(self, label, merge_key=None, kind=None, who=None):
        self.id = next(_edit_ids)
        # The person who made it (12.01): every Edit records it, ready for online play,
        # where the DM's Ctrl+Z undoes only the DM's own changes.
        self.who = who
        self.label = label
        self.merge_key = merge_key
        self.kind = kind  # what the step changes (model.EDIT_KINDS); modes allow some kinds
        self.cells = {}   # (layer key, hex) -> [before, after]; each a Cell copy or None
        self.view = None  # the sheet on screen when the step was made (model.Sheet.key)
        self.tags = {}    # tag id -> [before, after]; each a Tag copy or None
        self.state = {}   # document attribute name -> [before, after]

    def is_empty(self):
        return not (self.cells or self.tags or self.state)

    def drop_noops(self):
        for table in (self.cells, self.tags, self.state):
            for key in [k for k, (before, after) in table.items() if before == after]:
                del table[key]

    def absorb(self, later):
        """Fold a later edit into this one: keep our 'before', take its 'after'."""
        for mine, theirs in ((self.cells, later.cells), (self.tags, later.tags),
                             (self.state, later.state)):
            for key, (before, after) in theirs.items():
                if key in mine:
                    mine[key][1] = after
                else:
                    mine[key] = [before, after]

    def remap_cells(self, fn, cell_fn=None):
        """Move the recorded hexes: fn maps a (layer key, hex) key to its new key, and
        cell_fn (if given) the recorded Cells, whose links name hexes too."""
        if cell_fn is None:
            self.cells = {fn(key): pair for key, pair in self.cells.items()}
        else:
            self.cells = {fn(key): [cell_fn(b), cell_fn(a)] for key, (b, a) in self.cells.items()}


class History:
    def __init__(self, limit=300):
        self.limit = limit
        self.undo_stack = []
        self.redo_stack = []
        # While unsealed, a push with the same merge key as the top edit is folded
        # into it, so typing in one field becomes a single undo step.
        self._sealed = True

    def push(self, edit):
        if by_player(edit):
            self._push_players(edit)
            return
        # Players' moves made meanwhile don't come between two parts of the DM's step.
        top = next((e for e in reversed(self.undo_stack) if not by_player(e)), None)
        if (top is not None and not self._sealed and edit.merge_key is not None
                and edit.merge_key == top.merge_key):
            top.absorb(edit)
        else:
            self.undo_stack.append(edit)
            self._trim()
        self.redo_stack.clear()
        self._sealed = edit.merge_key is None

    def _push_players(self, edit):
        """A player's move is kept only so the DM's undo knows of it: the DM's steps
        stay undoable however often players move, and Redo stays, unless it would move
        a token this player has just moved."""
        self.undo_stack.append(edit)
        self._trim()
        moved = _tokens_touched(edit)
        if any(moved & _tokens_touched(e) for e in self.redo_stack):
            self.redo_stack.clear()

    def _trim(self):
        """At most `limit` steps of the DM's, and as many of the players'."""
        for theirs in (False, True):
            steps = [e for e in self.undo_stack if by_player(e) == theirs]
            if len(steps) > self.limit:
                gone = {id(e) for e in steps[:-self.limit]}
                self.undo_stack = [e for e in self.undo_stack if id(e) not in gone]

    def seal(self):
        """Stop the next push from merging into the current top edit."""
        self._sealed = True

    def pop_undo(self):
        self._sealed = True
        if not self.undo_stack:
            return None
        edit = self.undo_stack.pop()
        self.redo_stack.append(edit)
        return edit

    def pop_redo(self):
        self._sealed = True
        if not self.redo_stack:
            return None
        edit = self.redo_stack.pop()
        self.undo_stack.append(edit)
        return edit

    def find_undo(self, who):
        """Return (index, edit) for the latest undoable step by `who`, or (-1, None)."""
        for idx in range(len(self.undo_stack) - 1, -1, -1):
            if self.undo_stack[idx].who == who:
                return idx, self.undo_stack[idx]
        return -1, None

    def find_redo(self, who):
        """Return (index, edit) for the latest redoable step by `who`, or (-1, None)."""
        for idx in range(len(self.redo_stack) - 1, -1, -1):
            if self.redo_stack[idx].who == who:
                return idx, self.redo_stack[idx]
        return -1, None

    def pop_undo_at(self, idx, push_redo=True):
        """Pop the undo step at `idx` (sealing merges). Optionally push it to redo."""
        self._sealed = True
        edit = self.undo_stack.pop(idx)
        if push_redo:
            self.redo_stack.append(edit)
        return edit

    def pop_redo_at(self, idx):
        self._sealed = True
        edit = self.redo_stack.pop(idx)
        self.undo_stack.append(edit)
        return edit

    def undo_label(self, who=None):
        if who is None:
            return self.undo_stack[-1].label if self.undo_stack else None
        _idx, edit = self.find_undo(who)
        return edit.label if edit is not None else None

    def redo_label(self, who=None):
        if who is None:
            return self.redo_stack[-1].label if self.redo_stack else None
        _idx, edit = self.find_redo(who)
        return edit.label if edit is not None else None

    def top_id(self):
        return self.undo_stack[-1].id if self.undo_stack else 0

    def clear(self):
        self.undo_stack.clear()
        self.redo_stack.clear()
        self._sealed = True

    def remap_cells(self, fn, cell_fn=None):
        for edit in itertools.chain(self.undo_stack, self.redo_stack):
            edit.remap_cells(fn, cell_fn)


def snapshot(value):
    """Copy a document value for an Edit (objects provide .copy(); lists/sets get deep-copied)."""
    if value is None:
        return None
    if hasattr(value, "copy") and not isinstance(value, (list, set, dict)):
        return value.copy()
    return copy.deepcopy(value)
