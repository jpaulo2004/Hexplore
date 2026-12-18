"""View > Elevation Shading... requests (15.04): light picker spots, preview via
shadows.band_shapes, and setting updates."""

import math
import sys

from . import shadows
from .door_tools import ToolError as RequestError
from .hexmath import corner_offsets, hex_to_pixel
from .model import STARTER_TERRAIN
from .palettes import BUILTIN_PALETTES, DEFAULT_PALETTE, TERRAIN
from .shortcuts import Shortcuts, display, light_keys

PREVIEW = {
    (0, 0): "high peaks",
    **{h: "mountain" for h in ((1, -1), (0, -1))},
    **{h: "hills" for h in ((1, 0), (-1, 0), (1, -2), (-2, 0))},
    **{h: "forest" for h in ((-1, 1), (0, -2), (-1, -1), (-1, 2), (-2, 2))},
    **{h: "meadow" for h in ((0, 1), (2, -2), (2, -1), (2, 0), (1, 1), (0, 2), (-2, 1))},
}
PREVIEW_SIZE = 24
SHADING_KEYS = ("elevation_shading", "shadow_light", "shadow_width",
                "tree_shadows", "tree_shading", "tree_light", "tree_width")


def _preview_looks():
    palette = next(p for p in BUILTIN_PALETTES if p.id == DEFAULT_PALETTE)
    colors = {s.name: s.fill for s in palette.swatches}
    tags = {name: tags[0] for name, tags, _i in TERRAIN}
    return {name: (colors[name], STARTER_TERRAIN[tags[name]])
            for name in set(PREVIEW.values())}


def picker_data(pointy):
    """Geometry and labels for LightPicker (from shadows.py and hexmath.py)."""
    corners = [[dx, dy] for dx, dy in corner_offsets(1.0, pointy)]
    spots = []
    for light in shadows.LIGHTS:
        v = shadows.light_vector(light)
        if v is None:
            sx, sy, vx, vy = 0.0, 0.0, 0.0, 0.0
        else:
            r = 1.0 if shadows.is_corner(light, pointy) else math.sqrt(3) / 2.0
            sx, sy = v[0] * r, v[1] * r
            vx, vy = v[0], v[1]
        spots.append({
            "light": light,
            "name": shadows.light_name(light, pointy),
            "corner": shadows.is_corner(light, pointy),
            "x": sx, "y": sy,
            "vx": vx, "vy": vy,
        })
    return corners, spots


def preview_data(engine):
    """19-hex preview cluster and its shadow band polygons from shadows.band_shapes."""
    pointy = engine.doc.pointy
    size = PREVIEW_SIZE
    looks = _preview_looks()
    centers = {h: hex_to_pixel(h[0], h[1], size, pointy) for h in PREVIEW}
    corners = corner_offsets(size, pointy)
    xs = [x + dx for x, _y in centers.values() for dx, _dy in corners]
    ys = [y + dy for _x, y in centers.values() for _dx, dy in corners]
    margin = 10
    w = int(math.ceil(max(xs) - min(xs) + 2 * margin))
    h = int(math.ceil(max(ys) - min(ys) + 2 * margin))
    ox, oy = margin - min(xs), margin - min(ys)
    hexes = [
        {"pts": [[x + ox + dx, y + oy + dy] for dx, dy in corners],
         "color": looks[PREVIEW[hx]][0]}
        for hx, (x, y) in centers.items()
    ]
    bands_out = []
    ss = engine.shading()
    if ss is not None:
        heights = {hx: shadows.height(*looks[PREVIEW[hx]][1], ss.trees) for hx in PREVIEW}
        for hx, (x, y) in centers.items():
            banded = shadows.bands(hx, heights.get, pointy, ss)
            fill = shadows.darkened(looks[PREVIEW[hx]][0])
            for shape in shadows.band_shapes(x + ox, y + oy, size, pointy, banded):
                pts = [[shape[i], shape[i + 1]] for i in range(0, len(shape), 2)]
                bands_out.append({"pts": pts, "color": fill})
    return {"width": w, "height": h, "hexes": hexes, "shadows": bands_out}


def _state(engine):
    pointy = engine.doc.pointy
    sc = Shortcuts(engine.settings.get("shortcuts"), engine.settings.get("shortcut_layout"))
    mac = sys.platform == "darwin"
    k_specs = list(light_keys(sc.layout))
    k_labels = [display(k, mac) for k in k_specs]
    corners, spots = picker_data(pointy)
    s = engine.settings
    return {
        "pointy": pointy,
        "settings": {k: s.get(k) for k in SHADING_KEYS},
        "pickerKeys": {"specs": k_specs, "text": f"{k_labels[0]} and {k_labels[1]}"},
        "hexCorners": corners,
        "spots": spots,
        "preview": preview_data(engine),
    }


def op_state(engine, screen, args):
    return _state(engine)


def op_set(engine, screen, args):
    key = args.get("key")
    if key not in SHADING_KEYS:
        raise RequestError(f"Not a shading setting: {key}")
    value = args.get("value")
    from . import door
    check = door.SETTING_CHECKS.get(key)
    if check is not None and not check(value):
        raise RequestError(f"Not a value for {key}.")
    engine.set_setting(key, value)
    return {
        "settings": {k: engine.settings.get(k) for k in SHADING_KEYS},
        "preview": preview_data(engine),
    }


OPS = {
    "shading.state": op_state,
    "shading.set": op_set,
}
