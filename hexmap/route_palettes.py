"""Route palettes (10.06): named lists of route styles, as palettes are of swatches.
No tkinter here.

Built-in route palettes ship with the app and can't be changed (copy one to edit it).
Your own are kept for every map in user_data/route_palettes.json, and every map carries
copies of the ones its routes use (S3-2). A route points at its style by the style's id,
which is unique across palettes: a copy of a palette, or of a style, gets new ids.

Stage 9 had route styles without palettes (user_data/path_styles.json, and a map's
"path_styles" copies): the first time Stage 10 starts, yours move into a palette of
your own, "My Routes", with the same ids, so the routes drawn with them keep their looks.
"""

import copy
import uuid

from .paths import (BETWEEN, CURVED, DASHED, SCOPE_GLOBAL, SOLID, STRAIGHT, THROUGH, WAVY,
                    PathStyle)

MY_ROUTES = "My Routes"          # where Stage 9's styles move to (10.06)
MAP_ROUTES = "This map's routes"   # a Stage 9 map's styles from another computer


def new_route_palette_id():
    return f"rp_{uuid.uuid4().hex[:12]}"


class RoutePalette:
    """A route palette: an id, a name and its styles in the strip's order."""

    KNOWN = ("id", "name", "styles", "scope")

    def __init__(self, id, name, styles=(), builtin=False, scope=SCOPE_GLOBAL, extra=None):
        self.id = id
        self.name = name
        self.styles = list(styles)
        self.builtin = builtin
        self.scope = scope        # "global" (yours, kept for every map) or "map" (this map's)
        self.extra = extra or {}

    def copy(self):
        return RoutePalette(self.id, self.name, [st.copy() for st in self.styles],
                            self.builtin, self.scope, copy.deepcopy(self.extra))

    def __eq__(self, other):
        return (isinstance(other, RoutePalette) and self.to_dict(True) == other.to_dict(True)
                and self.builtin == other.builtin)

    def __repr__(self):
        return f"RoutePalette({self.name!r}, {len(self.styles)} styles)"

    def style(self, sid):
        return next((st for st in self.styles if st.id == sid), None)

    def to_dict(self, include_scope=False):
        d = {"id": self.id, "name": self.name, "styles": [st.to_dict() for st in self.styles]}
        if include_scope:
            d["scope"] = self.scope
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d, scope=SCOPE_GLOBAL):
        styles, seen = [], set()
        for x in d.get("styles") or ():
            if isinstance(x, dict):
                st = PathStyle.from_dict(x, scope=scope)
                if st.id not in seen:   # a damaged file's repeated style is dropped
                    seen.add(st.id)
                    styles.append(st)
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        return cls(str(d.get("id") or new_route_palette_id()), str(d.get("name") or "Routes"),
                   styles, False, scope, extra)


# ------------------------------------------------------------------ the built-ins
# Each style: (key, name, look shared by the twins, placement, color, muted color). The
# look is width (a share of a hex), line, shape and the border's on or off; a bordered
# style's colors are (line, border). A style's id is "ps_<key>", or "ps_muted_<key>" in
# the muted twin; Stage 9's four keep their ids (ps_river...), so routes drawn with them
# keep their looks. No built-in style gives tags (the user's answer, as S9-41).
OVERWORLD = (
    ("river", "River", (0.16, SOLID, CURVED, False), BETWEEN, "#3f86c9", "#6a8ca3"),
    ("stream", "Stream", (0.08, SOLID, CURVED, False), BETWEEN, "#7fb7e6", "#9fb6c4"),
    ("road", "Road", (0.12, SOLID, STRAIGHT, True), BETWEEN,
     ("#d2b27c", "#3b2f22"), ("#cdb58c", "#4a3f31")),
    ("trail", "Trail", (0.06, DASHED, STRAIGHT, False), BETWEEN, "#b08d5e", "#a8916f"),
    ("canal", "Canal", (0.10, SOLID, STRAIGHT, False), BETWEEN, "#4b9be0", "#7c9db2"),
    ("sea_route", "Sea route", (0.05, DASHED, CURVED, False), THROUGH, "#cfe3ef", "#d3d8d4"),
    ("wall", "Wall", (0.18, SOLID, STRAIGHT, True), BETWEEN,
     ("#5a5e64", "#26282c"), ("#6e6a64", "#3a3632")),
)
UNDERGROUND = (
    ("underground_river", "Underground river", (0.14, WAVY, CURVED, False), BETWEEN,
     "#1f7a80", "#50777a"),
    ("tunnel", "Tunnel", (0.16, SOLID, CURVED, True), THROUGH,
     ("#8a7b6a", "#2e2822"), ("#8d816f", "#3e362d")),
    ("mine_track", "Mine track", (0.07, DASHED, STRAIGHT, False), THROUGH, "#a59f94", "#9d9282"),
    ("crawlway", "Crawlway", (0.04, DASHED, CURVED, False), THROUGH, "#c2b6a0", "#b9ad98"),
    ("rope_bridge", "Rope bridge", (0.06, DASHED, STRAIGHT, False), THROUGH,
     "#c8a76e", "#bfa77f"),
    ("collapsed_passage", "Collapsed passage", (0.10, DASHED, CURVED, False), THROUGH,
     "#85878b", "#8d8882"),
)


def _builtin(key, name, table, muted):
    styles = []
    for skey, sname, (width, line, shape, border), placement, color, muted_color in table:
        colors = muted_color if muted else color
        line_color, border_color = colors if isinstance(colors, tuple) else (colors, None)
        styles.append(PathStyle(f"ps_muted_{skey}" if muted else f"ps_{skey}", sname,
                                line_color, width, line, shape, border,
                                border_color or "#2b2f36", placement, builtin=True))
    return RoutePalette(f"rp_{key}", name, styles, builtin=True)


# In the dropdown's order. Each muted palette mirrors its twin (the standing rule): the
# same styles, names, order, tags, widths, lines, shapes, borders and placements; only
# the colors differ. The ids never change.
BUILTIN_ROUTE_PALETTES = [
    _builtin("overworld", "Overworld Routes", OVERWORLD, False),
    _builtin("muted_overworld", "Muted Overworld Routes", OVERWORLD, True),
    _builtin("underground", "Underground Routes", UNDERGROUND, False),
    _builtin("muted_underground", "Muted Underground Routes", UNDERGROUND, True),
]
BUILTIN_ROUTE_IDS = {p.id for p in BUILTIN_ROUTE_PALETTES}
DEFAULT_ROUTE_PALETTE = "rp_overworld"   # picked to start
BUILTIN_STYLES = [st for p in BUILTIN_ROUTE_PALETTES for st in p.styles]
BUILTIN_STYLE_IDS = {st.id for st in BUILTIN_STYLES}
DEFAULT_STYLE = "ps_river"   # the Route Tool's first style, and deleted styles' stand-in
# Stage 9's built-in styles: a map keeps copies of every other style its routes use under
# Stage 9's key "path_styles", so Stage 9 draws it the same.
STAGE9_STYLE_IDS = ("ps_river", "ps_stream", "ps_road", "ps_trail")


def stage9_palette(styles):
    """Stage 9's own route styles as one palette of yours, "My Routes", with the same
    ids (10.06, once); None when there are none."""
    styles = [st.copy() for st in styles if st.id not in BUILTIN_STYLE_IDS]
    if not styles:
        return None
    for st in styles:
        st.builtin, st.scope = False, SCOPE_GLOBAL
    return RoutePalette(new_route_palette_id(), MY_ROUTES, styles)
