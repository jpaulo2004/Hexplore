"""The three modes, Paint, Annotate and Showcase, and what each one allows. No tkinter here.

Paint is the full app. Annotate shows the map the way Showcase does but lets you
change what is on it: hand paint, the tags on hexes, hex details and icons.
Showcase is full screen and view-only.

Every undo step has a kind (model.EDIT_KINDS). The document asks `allows()` before
each step, so a mode refuses an edit the same way whichever button, key or window
it comes from.
"""

from .model import (EDIT_CLEAR, EDIT_DETAILS, EDIT_GRID, EDIT_ICONS, EDIT_LEVELS, EDIT_LIBRARY,
                    EDIT_MOVE, EDIT_PAINT, EDIT_PALETTES, EDIT_PATH_STYLES, EDIT_PATHS,
                    EDIT_ICON_PALETTES, EDIT_PLAYER_VIEW, EDIT_TAGS, EDIT_TOKENS)

PAINT = "paint"
ANNOTATE = "annotate"
SHOWCASE = "showcase"
ORDER = (PAINT, ANNOTATE, SHOWCASE)   # the order Tab cycles through
LABELS = {PAINT: "Paint", ANNOTATE: "Annotate", SHOWCASE: "Showcase"}
KEYS = {PAINT: "F1", ANNOTATE: "F2", SHOWCASE: "F3"}

# The edit kinds each mode allows; None means every kind.
_ALLOWED = {
    PAINT: None,
    # Moving hexes (8.13) and drawing paths (9.12) are hex edits, as the others Annotate
    # allows are (S4-16).
    ANNOTATE: frozenset({EDIT_PAINT, EDIT_TAGS, EDIT_DETAILS, EDIT_ICONS, EDIT_MOVE,
                         EDIT_PATHS, EDIT_TOKENS}),
    SHOWCASE: frozenset(),
}

# Commands Showcase turns off. It has no menu bar, and a file dialog can open behind a
# full-screen window on some systems, so the file commands wait until you leave it.
_SHOWCASE_OFF = frozenset({"new", "open", "save", "save_as", "export", "undo", "redo"})

# What Annotate leaves to Paint, for the message shown when you try it.
_PAINT_ONLY = {
    EDIT_CLEAR: "Clearing all paint",
    EDIT_LIBRARY: "Changing the tag library or tag priority",
    EDIT_PALETTES: "Editing palettes",
    EDIT_ICON_PALETTES: "Editing icon palettes",
    EDIT_PATH_STYLES: "Editing route palettes and their styles",
    EDIT_GRID: "Changing the grid",
    EDIT_LEVELS: "Changing the Levels, Scales or image layers",
    EDIT_PLAYER_VIEW: "Changing players' view settings",
}


def allows(mode, kind):
    """Whether `mode` allows an edit of `kind`."""
    allowed = _ALLOWED[mode]
    return allowed is None or kind in allowed


def command_allowed(mode, command):
    """Whether a menu command or shortcut ("save", "undo"...) works in `mode`."""
    return not (mode == SHOWCASE and command in _SHOWCASE_OFF)


def next_mode(mode, step=1):
    """The mode Tab (step 1) or Shift+Tab (step -1) goes to."""
    return ORDER[(ORDER.index(mode) + step) % len(ORDER)]


def startup_mode(stored):
    """The mode to open in: the one you last worked in. Showcase is never restored,
    so the app doesn't start full screen; quitting from Showcase stores the mode you
    entered it from."""
    return stored if stored in (PAINT, ANNOTATE) else PAINT


def blocked_message(mode, kind):
    """Why `mode` refused an edit of `kind`, for the user."""
    if mode == SHOWCASE:
        return "Showcase is view-only. Press Esc to leave it."
    what = _PAINT_ONLY.get(kind, "That")
    return f"{what} is only available in Paint mode (F1)."
