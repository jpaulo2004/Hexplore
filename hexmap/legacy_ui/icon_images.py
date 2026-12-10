"""The system icons as smooth images (9.17).

Every fixed-color icon of the app (the panel header and stash buttons, the + hexagon,
chevrons, grips, the resize corner, Air and Void, the swatch ring, the icon thumbnail's
hex and dot, the Layers eyes, the checklist boxes, the
handles' knob, the no-color chip, the descriptions' "i"...) is a PNG in
assets/ui-icons/png, rendered from assets/ui-icons/svg by dev-tools/build_ui_icons.py at
100, 125, 150, 175, 200 and 250%. Tk 8.6 reads PNG with partial transparency without
Pillow, so the edges are smooth. `icon_image(id, scale)` gives the image for the UI
scale nearest the one asked for, made once per Tk window and kept. A missing PNG falls
back to the nearest scale there is, then to a plain grey box of the icon's size, and
is logged; it never fails. Redesigning an icon is replacing its SVG and running the
script: no code changes.

The icons follow the theme (10.13): with any theme but Claude Classic, whose colors the
PNGs are drawn in, each is recolored as it is read (recolor.py) and kept per theme."""

import base64
import json
import logging
import os
import tkinter as tk

from ..settings import ASSETS_DIR
from .recolor import FIXED, ColorMap, recolored

ICON_DIR = os.path.join(ASSETS_DIR, "ui-icons")
PNG_DIR = os.path.join(ICON_DIR, "png")
SCALES = (100, 125, 150, 175, 200, 250)
APP_ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)   # app-icon-<size>.png (9.18)
NORMAL, STATE2 = "normal", "state2"   # state2: pointer over, chosen or locked
PLACEHOLDER = "#6b7280"

log = logging.getLogger(__name__)
_sizes = None
_reported = set()
_cmap = None   # the current theme's recoloring, None for Claude Classic's own colors


def use_colors(colors):
    """The current theme's roles (theme.use): icons read from now on take its colors."""
    global _cmap
    cmap = ColorMap(colors)
    _cmap = None if cmap.identity else cmap


def sizes():
    """{icon id: (width, height)} at 100%, from assets/ui-icons/icons.json."""
    global _sizes
    if _sizes is None:
        try:
            with open(os.path.join(ICON_DIR, "icons.json"), "r", encoding="utf-8") as f:
                _sizes = {k: tuple(v) for k, v in json.load(f).items()}
        except (OSError, ValueError) as exc:
            log.warning("icons.json could not be read: %s", exc)
            _sizes = {}
    return _sizes


def scale_of(px):
    """The UI scale behind an app's px() function."""
    return px(1000) / 1000.0


def nearest(scale):
    """The PNG scale (a percentage) closest to `scale`."""
    return min(SCALES, key=lambda p: (abs(p - scale * 100.0), p))


def _path(icon_id, state, percent):
    suffix = "--state2" if state == STATE2 else ""
    return os.path.join(PNG_DIR, f"{icon_id}{suffix}@{percent}.png")


def icon_image(icon_id, scale=1.0, state=NORMAL, master=None, bg=None):
    """The icon's tk.PhotoImage for the UI scale `scale` (1.0 is 100%), kept per Tk
    window, so asking again costs nothing. With `bg` (the color it is shown on), its
    see-through parts are filled with that color: Tk draws an image whose edges are
    partly see-through more slowly, each time what is under it is drawn again."""
    root = master._root() if master is not None else tk._default_root
    cache = root.__dict__.setdefault("_hexplore_icons", {})
    want = nearest(scale)
    cmap = None if icon_id in FIXED else _cmap
    key = (icon_id, state, want, bg, cmap.key if cmap else None)
    img = cache.get(key)
    if img is not None:
        return img
    if bg is not None:
        src = icon_image(icon_id, scale, state, root)
        img = tk.PhotoImage(master=root, width=src.width(), height=src.height())
        img.put(bg, to=(0, 0, src.width(), src.height()))
        img.tk.call(img.name, "copy", src.name)   # laid over the color
        cache[key] = img
        return img
    for percent in sorted(SCALES, key=lambda p: (abs(p - want), p)):
        path = _path(icon_id, state, percent)
        if os.path.exists(path):
            if percent != want:
                _report(f"{os.path.basename(_path(icon_id, state, want))} is missing: "
                        f"using {percent}%")
            try:
                if cmap is None:
                    img = tk.PhotoImage(master=root, file=path)
                else:
                    img = tk.PhotoImage(master=root, data=base64.b64encode(
                        recolored(path, cmap)).decode("ascii"))
                break
            except (tk.TclError, OSError, ValueError) as exc:
                _report(f"{os.path.basename(path)} could not be read: {exc}")
    if img is None:
        if state == STATE2:   # no second state: the icon itself
            img = icon_image(icon_id, scale, NORMAL, root)
        else:
            _report(f"no PNG for the icon {icon_id}: a grey box stands in")
            img = _placeholder(root, icon_id, want)
    cache[key] = img
    return img


def _placeholder(root, icon_id, percent):
    w, h = sizes().get(icon_id, (16, 16))
    w, h = max(1, round(w * percent / 100)), max(1, round(h * percent / 100))
    img = tk.PhotoImage(master=root, width=w, height=h)
    img.put(PLACEHOLDER, to=(0, 0, w, h))
    return img


def _report(text):
    if text not in _reported:
        _reported.add(text)
        log.warning(text)
