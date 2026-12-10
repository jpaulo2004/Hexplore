"""The marks both screens and export draw the same way (14.00): taken out of the old
screen's canvas drawing (now `hexmap/legacy_ui/render.py`) when the old screen was frozen,
so the engine, export and the new screen keep them. `looks.py` mirrors some of them for
the new screen.

Portal markers (7.18), coordinate labels, pattern icons' colors, and the fades the map
uses (Dim others, air, the big hexes around a dived-into one).
"""

from .hexmath import axial_to_offset
from .icons import Icon
from .model import LINK_IN
from .patterns import mark_color
from .colors import CELL

COORD_MODES = ("Axial", "Cube", "Offset")
DIM_AMOUNT = 0.72
AIR_FADE = 0.72   # how far a Level seen through air fades toward an empty hex (S6-11's ghost)
LINK_MARK = "#ffd54f"   # the yellow ring of a link from before 7.18 (no marker of its own)
MARKER_INSIDE = "#15171c"   # a marker's dark rim, or a hollow marker's inside
MARKER_SCALE = 0.4          # a link marker's size as an icon scale: 0.18 hex radii
# Where a hex's link markers go, in hex radii from its centre: three along the top, then
# a second row (a hex with more links than spots stacks the rest on the last).
MARKER_SPOTS = tuple((x, y) for y in (-0.56, -0.2) for x in (0.36, 0.0, -0.36))
AROUND_AMOUNT = 0.45    # how much dimmer the big hexes around the one dived into are
ICON_MIN_SIZE = 11.0  # below this hex radius (pixels) icons are too small to read


def pattern_color(icon, base):
    """A pattern icon's color on a hex showing `base`: its own fill, or worked out from
    the color it sits on (11.14), darker or lighter as its side says."""
    return icon.fill or mark_color(base or CELL, icon.side)


def marker_icon(shape, color, way, x=0.0, y=0.0, scale=MARKER_SCALE):
    """An Icon that draws a link's marker (7.18): filled with its color with a dark rim,
    or, at the far end of a one-way link, hollow: dark inside a thick rim in its color."""
    if way == LINK_IN:
        return Icon(shape=shape, x=x, y=y, scale=scale, fill=MARKER_INSIDE, outline=color,
                    outline_width=4.5)
    return Icon(shape=shape, x=x, y=y, scale=scale, fill=color, outline=MARKER_INSIDE,
                outline_width=1.5)


def label_text(h, mode, pointy):
    q, r = h
    if mode == "Cube":
        return f"{q},{r},{-q - r}"
    if mode == "Offset":
        col, row = axial_to_offset(q, r, pointy)
        return f"{col},{row}"
    return f"{q},{r}"


def label_px(texts, size, max_px):
    """Font size that fits the longest label inside a hex of the given size."""
    chars = max((len(t) for t in texts), default=3)
    return min(max_px, 2.4 * size / max(3, chars))
