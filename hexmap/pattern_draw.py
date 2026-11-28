"""Pattern icons on a Tk canvas (11.14): the map, Showcase, the icon editor, strips.

With Pillow each pattern is drawn once per look (its transform, the hex size, the cut,
its color and the color under it) as a picture (pattern_render) and kept, so a hex
shows it as one canvas image: a map with every hex patterned costs one image item per
hex, and the pictures are shared by every hex that looks the same. The marks' edges
are mixed with the color under them, so no pixel is partly see-through (Tk draws those
several times slower); over a drop shadow the edges keep the unshaded color, which
shows little at one pixel. The pictures are kept per Tk root, the last CACHE of them.

Without Pillow the marks are canvas lines (cut to the hex by patterns.clipped), and
only on hexes at least LINE_MIN_SIZE pixels across the middle, as a pattern can have
about 50 marks and a map thousands of hexes.
"""

from collections import OrderedDict

from . import deps, patterns

CACHE = 1200          # pictures kept per Tk root
LINE_MIN_SIZE = 24.0  # without Pillow: hex radius (pixels) under which none are drawn

_pillow = None


def pillow():
    """Whether Pillow is installed (looked up once; `reset` after installing it)."""
    global _pillow
    if _pillow is None:
        _pillow = deps.pillow_available()
    return _pillow


def reset():
    global _pillow
    _pillow = None


def _picture(canvas, icon, size, pointy, clip, color, base):
    """(Tk image, width, height) of the pattern, from the root's cache or made now."""
    root = canvas._root()
    cache = root.__dict__.get("_hexplore_patterns")
    if cache is None:
        cache = root.__dict__["_hexplore_patterns"] = OrderedDict()
    key = patterns.transform_key(icon, pointy) + (round(size, 2), round(clip, 4), color,
                                                  base)
    got = cache.get(key)
    if got is not None:
        cache.move_to_end(key)
        return got
    from PIL import ImageTk
    from .pattern_render import picture
    pic = picture(icon, size, pointy, clip, color, base)
    got = cache[key] = (ImageTk.PhotoImage(pic, master=root), pic.width, pic.height)
    while len(cache) > CACHE:
        cache.popitem(last=False)
    return got


def draw_pattern(canvas, icon, cx, cy, size, pointy, color, base, tags, clip=0.985):
    """Draw pattern icon `icon` on the hex of radius `size` at (cx, cy), in `color` over
    `base` (the color it sits on), cut to the hex of radius clip x size. Returns the new
    item ids."""
    if not patterns.PATTERNS.get(icon.pattern) or not patterns.PATTERNS[icon.pattern].marks:
        return []
    if pillow():
        img, w, h = _picture(canvas, icon, size, pointy, clip, color, base)
        return [canvas.create_image(int(round(cx - w / 2.0)), int(round(cy - h / 2.0)),
                                    image=img, anchor="nw", tags=tags)]
    if size < LINE_MIN_SIZE:
        return []
    width = patterns.line_width(icon, size)
    items = []
    for shape, filled in patterns.clipped(icon, pointy, clip):
        if filled:
            items.append(canvas.create_polygon(
                [v for x, y in shape for v in (cx + x * size, cy + y * size)], fill=color,
                outline="", tags=tags))
            continue
        for run in shape:
            items.append(canvas.create_line(
                [v for x, y in run for v in (cx + x * size, cy + y * size)], fill=color,
                width=width, capstyle="round", joinstyle="round", tags=tags))
    return items
