"""Palettes: named lists of swatches (colors or photos). No tkinter here.

Built-in palettes ship with the app and can't be changed (duplicate one to edit
it). Your own palettes are global, kept in user_data/palettes.json, and every
map also carries copies of the palettes used with it.
"""

import copy
import re
import uuid

from .icons import Icon
from .photos import AIR, VOID, PhotoFill, fill_to_dict, photos_in_fill

COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
SCOPE_GLOBAL = "global"
SCOPE_MAP = "map"


def _id(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def parse_fill(d):
    """A fill from its file form: {"type": "color", ...} or {"type": "photo", ...}."""
    if isinstance(d, dict):
        if d.get("type") == "color" and isinstance(d.get("color"), str) \
                and COLOR_RE.match(d["color"]):
            return d["color"].lower()
        if d.get("type") == "photo" and d.get("asset"):
            return PhotoFill.from_dict(d)
    return None


class Swatch:
    """A palette entry: a color or photo, an optional name, and tags and icon layers
    that every hex painted with it (and so linked to it) has."""

    KNOWN = ("id", "fill", "name", "tags", "icons")

    def __init__(self, fill, name="", id=None, extra=None, tags=(), icons=()):
        self.id = id or _id("sw")
        self.fill = fill          # "#rrggbb" or a PhotoFill
        self.name = name
        self.tags = list(tags)    # tag ids
        self.icons = list(icons)  # Icon layers, bottom first, shared by the linked hexes
        self.extra = extra or {}

    def copy(self):
        fill = self.fill.copy() if isinstance(self.fill, PhotoFill) else self.fill
        return Swatch(fill, self.name, self.id, copy.deepcopy(self.extra), self.tags,
                      [i.copy() for i in self.icons])

    def __eq__(self, other):
        return isinstance(other, Swatch) and self.to_dict() == other.to_dict()

    def label(self):
        if self.name:
            return self.name
        return "photo" if isinstance(self.fill, PhotoFill) else self.fill

    def to_dict(self):
        d = {"id": self.id, "fill": fill_to_dict(self.fill), "name": self.name}
        if self.tags:
            d["tags"] = list(self.tags)
        if self.icons:
            d["icons"] = [i.to_dict() for i in self.icons]
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        fill = parse_fill(d.get("fill"))
        if fill is None:
            return None
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        tags = d.get("tags") if isinstance(d.get("tags"), list) else ()
        icons = [Icon.from_dict(i) for i in d.get("icons") or () if isinstance(i, dict)]
        return cls(fill, str(d.get("name") or ""), d.get("id"), extra, [str(t) for t in tags],
                   icons)


# The special swatches at the start of every palette's strip (7.17): Air and Void.
# They belong to no palette, can't be edited and carry no tags or icons; painting with
# one links the hex to nothing.
SPECIAL_SWATCHES = (Swatch(AIR, "Air", id="sw_air"), Swatch(VOID, "Void", id="sw_void"))


class Palette:
    KNOWN = ("id", "name", "swatches", "scope")

    def __init__(self, id, name, swatches=(), builtin=False, scope=SCOPE_GLOBAL, extra=None):
        self.id = id
        self.name = name
        self.swatches = list(swatches)
        self.builtin = builtin
        self.scope = scope        # "global" (in your palettes) or "map" (only in this map)
        self.extra = extra or {}

    def copy(self):
        return Palette(self.id, self.name, [s.copy() for s in self.swatches], self.builtin,
                       self.scope, copy.deepcopy(self.extra))

    def __eq__(self, other):
        return (isinstance(other, Palette) and self.to_dict(True) == other.to_dict(True)
                and self.builtin == other.builtin)

    def __repr__(self):
        return f"Palette({self.name!r}, {len(self.swatches)} swatches)"

    def photos(self):
        return [a for s in self.swatches for a in photos_in_fill(s.fill)]

    def to_dict(self, include_scope=False):
        d = {"id": self.id, "name": self.name, "swatches": [s.to_dict() for s in self.swatches]}
        if include_scope:
            d["scope"] = self.scope
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d, scope=SCOPE_GLOBAL):
        swatches = [s for s in (Swatch.from_dict(x) for x in d.get("swatches") or ()
                                if isinstance(x, dict)) if s is not None]
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        return cls(str(d.get("id") or _id("pal")), str(d.get("name") or "Palette"), swatches,
                   False, d.get("scope", scope), extra)


def new_palette_id():
    return _id("pal")


def _builtin(key, name, colors):
    """A built-in palette. Each entry is a color, (color, name) or (color, name, tags)."""
    swatches = []
    for i, c in enumerate(colors):
        if isinstance(c, tuple):
            color, label, tags = c[0], c[1], (c[2] if len(c) > 2 else ())
        else:
            color, label, tags = c, "", ()
        swatches.append(Swatch(color, label, f"sw_{key}_{i}", tags=tags))
    return Palette(f"pal_{key}", name, swatches, builtin=True)


# The terrain swatches' names and tags (starter tag ids), shared by Terrain and Muted
# Terrain. A tag the user deleted is simply skipped.
TERRAIN = (("deep water", ("t_deep_ocean",)), ("shallow water", ("t_shallow_ocean",)),
           ("beach", ("t_beach",)), ("grassland", ("t_grassland",)), ("meadow", ("t_meadow",)),
           ("forest", ("t_forest",)), ("jungle", ("t_jungle",)), ("hills", ("t_hills",)),
           ("mountain", ("t_mountain",)), ("snow", ("t_snow",)), ("desert", ("t_desert",)),
           ("swamp", ("t_swamp",)), ("tundra", ("t_tundra",)),
           ("lava", ("t_lava", "t_hazardous")))


def _terrain(colors):
    return [(color, name, tags) for color, (name, tags) in zip(colors, TERRAIN)]


# In the order the palette lists show them (8.08). The ids never change, so maps that
# chose a palette find it again whatever it is called now.
BUILTIN_PALETTES = [
    # The default (8.08; it was "Terrain / biomes").
    _builtin("terrain", "Terrain & Biomes", _terrain([
        "#2d4f86", "#3fa7c9", "#e6d39a", "#9cc35b", "#6fa64a", "#3e8a45", "#2f6b3a",
        "#b5a26a", "#8c7b6b", "#e8eef0", "#e0c27a", "#6b7a45", "#c7d5db", "#c2452d"])),
    # Was "Parchment / old map"; the id stays, so maps that chose it still find it.
    _builtin("parchment", "Muted Terrain", _terrain([
        "#5b6f7a", "#8fa6a8", "#e6d6ae", "#b8b88a", "#a6ad80", "#7d8a5e", "#66754f",
        "#b59f74", "#8f7f6c", "#efe8d8", "#d9c08f", "#7f7d5a", "#c9c6b4", "#a5614a"])),
    # The original 12 colors (8.08; it was "Default" and first).
    _builtin("default", "Basic", [
        "#e57373", "#f06292", "#ba68c8", "#7986cb", "#4fc3f7", "#4db6ac",
        "#81c784", "#dce775", "#ffd54f", "#ffb74d", "#a1887f", "#90a4ae"]),
    # Names only: the user's factions. No tags are made for them.
    _builtin("political", "Political", [
        ("#e15759", "T'Msozuet Camp"), ("#4e79a7", "Byberil Haunting"),
        ("#f28e2b", "Ebezyn Terrain"), ("#76b7b2", "Qimuchakpok Port"),
        ("#59a14f", "Krik't'kat Colony"), ("#edc948", "Bruwap Circle"),
        ("#b07aa1", "Greakra Roost"), ("#ff9da7", "Uthiñ Coven"),
        ("#9c755f", "Wol Nest"), ("#bab0ac", "Safeguard"),
        ("#8cd17d", "Kaklizikai Mycelium"), ("#499894", "Throshugtuy Vents")]),
]
BUILTIN_IDS = {p.id for p in BUILTIN_PALETTES}
# New maps, and maps with no palette chosen (or one that is gone), use this one.
DEFAULT_PALETTE = "pal_terrain"
