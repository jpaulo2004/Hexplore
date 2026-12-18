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
        out = []
        for s in self.swatches:
            out.extend(photos_in_fill(s.fill))
            for ic in s.icons:
                if ic.picture:
                    out.append(ic.picture)
        return out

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


def _builtin(key, name, colors, ids=None):
    """A built-in palette. Each entry is a color, (color, name) or (color, name, tags).
    A swatch's id is "sw_<key>_<n>" by place, or "sw_<key>_<ids[n]>" when given."""
    swatches = []
    for i, c in enumerate(colors):
        if isinstance(c, tuple):
            color, label, tags = c[0], c[1], (c[2] if len(c) > 2 else ())
        else:
            color, label, tags = c, "", ()
        sid = f"sw_{key}_{ids[i] if ids else i}"
        swatches.append(Swatch(color, label, sid, tags=tags))
    return Palette(f"pal_{key}", name, swatches, builtin=True)


# The overworld swatches (9.09): name, tags (starter tag ids) and id, shared by Terrain &
# Biomes and Muted Terrain, in their order. A tag the user deleted is simply skipped.
# Swatches kept from Stage 8 keep their ids (their place then), so painted hexes stay
# linked to them; the new ones are named by their swatch.
TERRAIN = (("deep water", ("t_deep_ocean",), "0"), ("shallow water", ("t_shallow_ocean",), "1"),
           ("coral reef", ("t_coral_reef",), "coral_reef"), ("beach", ("t_beach",), "2"),
           ("mudflats", ("t_mudflats",), "mudflats"), ("meadow", ("t_meadow",), "4"),
           ("savanna", ("t_savanna",), "savanna"), ("farmland", ("t_farmland",), "farmland"),
           ("forest", ("t_forest",), "5"), ("jungle", ("t_jungle",), "6"),
           ("taiga", ("t_taiga",), "taiga"), ("swamp", ("t_swamp",), "11"),
           ("tundra", ("t_tundra",), "12"), ("glacier", ("t_glacier",), "glacier"),
           ("desert", ("t_desert",), "10"), ("badlands", ("t_badlands",), "badlands"),
           ("blighted land", ("t_blighted_land", "t_hazardous"), "blighted_land"),
           ("hills", ("t_hills",), "7"), ("mountain", ("t_mountain",), "8"),
           ("high peaks", ("t_high_peaks",), "high_peaks"), ("chasm", ("t_chasm",), "chasm"))
# The swatches 9.09 took out (grassland, snow, lava), and upper ledge (11.02), by palette.
# They no longer show in the strip, but hexes painted with them keep their color, their
# link and so their tags.
RETIRED = {"terrain": (("#9cc35b", "grassland", ("t_grassland",), "3"),
                       ("#e8eef0", "snow", ("t_snow",), "9"),
                       ("#c2452d", "lava", ("t_lava", "t_hazardous"), "13")),
           "parchment": (("#b8b88a", "grassland", ("t_grassland",), "3"),
                         ("#efe8d8", "snow", ("t_snow",), "9"),
                         ("#a5614a", "lava", ("t_lava", "t_hazardous"), "13")),
           "underground": (("#7a6a58", "upper ledge", ("t_upper_ledge",), "upper_ledge"),),
           "muted_underground": (("#897964", "upper ledge", ("t_upper_ledge",),
                                  "upper_ledge"),)}


# The Underground swatches (9.11), shared by Underground and Muted Underground in the
# same way: name, tags and id, each named by its swatch. Three also carry hazardous.
# Chasm is the overworld's chasm: the same name, colors and one starter tag. Upper ledge
# left both palettes in 11.02 (RETIRED); the rest keep their order (S9-34).
_CAVES = ("cavern", "rubble", "old mine", "stalagmite forest", "fungal grove",
          "crystal grotto", "ice cave", "salt cavern", "flooded passage", "mineral pools",
          "foul air", "webbed tunnels", "chasm", "solid rock")
_HAZARDOUS = ("mineral pools", "foul air", "webbed tunnels")
UNDERGROUND = tuple((n, ("t_" + n.replace(" ", "_"),) + (("t_hazardous",) if n in _HAZARDOUS
                                                         else ()), n.replace(" ", "_"))
                    for n in _CAVES)


def _terrain(key, name, colors, table=TERRAIN):
    return _builtin(key, name, [(color, n, tags) for color, (n, tags, _i) in zip(colors, table)],
                    [i for _n, _t, i in table])


def retired_swatches():
    """{(palette id, swatch id): Swatch} for the built-in swatches taken out (9.09)."""
    return {(f"pal_{key}", f"sw_{key}_{i}"): Swatch(color, name, f"sw_{key}_{i}", tags=tags)
            for key, rows in RETIRED.items() for color, name, tags, i in rows}


# In the order the palette lists show them (8.08). The ids never change, so maps that
# chose a palette find it again whatever it is called now.
BUILTIN_PALETTES = [
    # The default (8.08; it was "Terrain / biomes").
    _terrain("terrain", "Terrain & Biomes", [
        "#2d4f86", "#3fa7c9", "#4cc2a8", "#e6d39a", "#7a6a55", "#6fa64a", "#c9b85a",
        "#d6cf6e", "#3e8a45", "#2f6b3a", "#2f5d52", "#6b7a45", "#c7d5db", "#a3d3e6",
        "#e0c27a", "#b8643f", "#7a5a6e", "#b5a26a", "#8c7b6b", "#5d5664", "#2b2424"]),
    # Was "Parchment / old map"; the id stays, so maps that chose it still find it. It
    # mirrors Terrain & Biomes: the same swatches, names, order and tags (the standing
    # rule); only the colors differ.
    _terrain("parchment", "Muted Terrain", [
        "#5b6f7a", "#8fa6a8", "#96baa3", "#e6d6ae", "#897962", "#a6ad80", "#cbb480",
        "#d9c690", "#7d8a5e", "#66754f", "#636d5c", "#7f7d5a", "#c9c6b4", "#c2cdc5",
        "#d9c08f", "#a37658", "#836f68", "#b59f74", "#8f7f6c", "#746a62", "#4c4135"]),
    # For cave and dungeon Levels (9.11); Muted Underground mirrors it as Muted Terrain
    # mirrors Terrain & Biomes.
    _terrain("underground", "Underground", [
        "#4a4038", "#8f8270", "#8a6d4e", "#7a6450", "#8a5fa0", "#9b8fd6", "#9cc0cc",
        "#d8d2c4", "#3f6f7a", "#3d8a78", "#8f9a5a", "#8c8a94", "#2b2424", "#57524c"],
             UNDERGROUND),
    _terrain("muted_underground", "Muted Underground", [
        "#645847", "#9c8d76", "#927c61", "#87755e", "#8b767f", "#a59ba7", "#b8beb3",
        "#dacdb6", "#717c73", "#7a8f7b", "#a59d75", "#9d9489", "#4c4135", "#706656"],
             UNDERGROUND),
    # The original 12 colors (8.08; it was "Default" and first).
    # Named in 10.05, so {swatch} names their hexes too.
    _builtin("default", "Basic", [
        ("#e57373", "red"), ("#f06292", "pink"), ("#ba68c8", "purple"),
        ("#7986cb", "indigo"), ("#4fc3f7", "light blue"), ("#4db6ac", "teal"),
        ("#81c784", "green"), ("#dce775", "lime"), ("#ffd54f", "amber"),
        ("#ffb74d", "orange"), ("#a1887f", "brown"), ("#90a4ae", "blue grey")]),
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
