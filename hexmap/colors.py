"""Map colors and color helpers shared by the model, renderer, PNG export and UI. No tkinter here."""

import re

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

FG = "#e6e9ef"
CANVAS_BG = "#0d0f13"
CELL = "#262b35"
LABEL_ON_CELL = "#7f8899"
HOVER = "#ffffff"
SELECT = "#ffc940"
NEIGH = "#4fd1c5"
RANGE = "#a78bfa"
LINE = "#ff7a7a"
ERASE = "#ff8a80"
FIND = "#ff7ad9"


def normalize_color(value):
    """Return a lower-case #rrggbb string, or None if value is not a valid color."""
    if isinstance(value, str) and COLOR_RE.match(value):
        return value.lower()
    return None


def blend(color, other, t):
    """Mix two #rrggbb colors; t=0 gives `color`, t=1 gives `other`."""
    a = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(other[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


_label_colors = {}


def label_color_for(fill):
    """A readable label color on top of a hex fill (cached per color)."""
    got = _label_colors.get(fill)
    if got is None:
        if fill == CELL:
            got = LABEL_ON_CELL
        else:
            try:
                r, g, b = (int(fill[i:i + 2], 16) for i in (1, 3, 5))
                lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0
                got = "#15171c" if lum > 0.55 else "#f4f6fa"
            except ValueError:
                got = FG
        _label_colors[fill] = got
    return got
