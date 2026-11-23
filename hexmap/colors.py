"""Map colors and color helpers shared by the model, renderer, PNG export and UI. No tkinter here."""

import colorsys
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


# Elevation shading (7.23): a hex's color keeps its hue and saturation and takes a
# lightness set by its height, so higher reads lighter at a glance and the same height
# looks the same everywhere: 0 (sea level) fairly dark, each level up 9% lighter.
SHADE_ZERO, SHADE_STEP, SHADE_MIN, SHADE_MAX = 0.30, 0.09, 0.06, 0.94
_shades = {}


def elevation_shade(color, elevation):
    """`color` (#rrggbb) at the lightness of `elevation` (a whole number)."""
    key = (color, elevation)
    got = _shades.get(key)
    if got is None:
        r, g, b = (int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
        hue, _light, sat = colorsys.rgb_to_hls(r, g, b)
        light = max(SHADE_MIN, min(SHADE_MAX, SHADE_ZERO + SHADE_STEP * elevation))
        r, g, b = colorsys.hls_to_rgb(hue, light, sat)
        got = _shades[key] = "#" + "".join(f"{round(x * 255):02x}" for x in (r, g, b))
    return got
