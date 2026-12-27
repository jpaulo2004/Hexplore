"""Map data model: tags, fields, hexes, the document and the selection.

Plain Python with no tkinter, so it can be tested on its own. Every edit goes
through the Document, which records undo snapshots in its History and tells
listeners what changed.
"""

import collections
import colorsys
import copy
import functools
import math
import random
import uuid
from contextlib import contextmanager

from .colors import normalize_color
from .hexmath import (EXPAND_REACH, FREEFORM, HARD_MAX_DIM, MAX_ACROSS, MAX_RADIUS, SHAPES,
                      SQRT3, add_within_limit, build_grid, convert_orientation, edge_distance,
                      expand_freeform, expand_rectangle, expand_rectangle_to, hex_distance,
                      hex_neighbors, hex_range, hex_to_pixel, offset_bounds, owner_hex, patch_hexes,
                      shared_centre, shared_owners, shared_patch, shared_radius, wedge_shapes)
from .history import Edit, History, snapshot
from .movement import DEFAULT_COST, MovementCache
from .naming import DEFAULT_TEMPLATE, HEX, Template
from .paths import (SCOPE_GLOBAL as STYLE_GLOBAL, SCOPE_MAP as STYLE_MAP, BETWEEN, THROUGH,
                    Path, PathStyle, corner_hexes, corner_of, hex_corners, new_path_id,
                    new_style_id, runs, segments, touched)
from .route_joints import style_lookup, topology
from .route_palettes import (BUILTIN_ROUTE_IDS, BUILTIN_ROUTE_PALETTES, DEFAULT_STYLE,
                             MAP_ROUTES, MY_ROUTES, STAGE9_STYLE_IDS, RoutePalette,
                             new_route_palette_id)
from .rules import F_ELEVATION, F_OBSTRUCTED, RuleEngine, new_rule_id
from .icons import SHAPES as ICON_SHAPES
from .icons import IMAGE, ICON_TAGS, KEEP_POSITION, PATTERN, Icon
from .player_layer import PlayerLayer, Token, new_token_id
from .icon_palettes import (BUILTIN_ICON_IDS, BUILTIN_ICON_PALETTES, DEFAULT_ICON_PALETTE,
                            LANDMARK_TAG, LANDMARK_TAGS, MY_ICONS, PATTERN_TAGS,
                            IconPalette, new_icon_palette_id, new_palette_icon_id,
                            make_palette_icon, pattern_tag_icon)
from .patterns import LANDMARK
from .palettes import (BUILTIN_IDS, BUILTIN_PALETTES, DEFAULT_PALETTE, SCOPE_GLOBAL,
                       SPECIAL_SWATCHES, Palette, Swatch, new_palette_id, parse_fill,
                       retired_swatches)
from .images import (IMAGE_PREFIX, ImageLayer, ImageView, new_image_id, split_rows,
                     stack_rows)
from .photos import PhotoFill, fill_color, fill_to_dict, is_special, special_from_dict
from .sheets import (DEFAULT_ACROSS, FIT_ONE, FIT_SHARED, FITS, SURFACE, Level, LevelView,
                     Scale, Sheet, default_levels, default_scales, new_level_id, odd_across,
                     sheet_key)

SCOPE_LIBRARY = "library"
SCOPE_MAP = "map"

FIELD_TYPES = ("text", "number", "bool", "choice")
FIELD_TYPE_LABELS = {"text": "Text", "number": "Number", "bool": "Yes/No", "choice": "Pick from list"}

PATH_SEP = " > "
# The placeholder template a new user starts with (Edit > Placeholder Names...). It
# suits the starter tags: "deep water" under "water" under "biome".
DEFAULT_NAMING = {"template": DEFAULT_TEMPLATE, "title": True}   # S5-19; {swatch}: 10.05

# What an undo step changes. The modes allow some kinds and not others (see modes.py).
EDIT_PAINT = "paint"          # hand paint: paint, erase, fill, adjusting a painted photo
EDIT_CLEAR = "clear paint"    # Clear paint, which erases the whole map at once
EDIT_TAGS = "tags"            # adding tags to hexes and taking them off
EDIT_DETAILS = "details"      # names, notes, attachments, field values, hex-only fields
EDIT_ICONS = "icons"          # icons placed on hexes
EDIT_ICON_PALETTES = "icon palettes"   # icon palettes and their icons (8.09)
EDIT_PALETTES = "palettes"    # palettes and their swatches
EDIT_LIBRARY = "library"      # tag definitions, the tag tree, the map's tags and their priority
EDIT_GRID = "grid"            # the grid's shape, orientation and size
EDIT_LEVELS = "levels"        # adding, renaming, moving and deleting Levels and Scales,
                              # and image layers (8.15)
EDIT_MOVE = "move"            # moving, swapping and duplicating hexes (8.13)
EDIT_PATHS = "paths"          # drawing, changing and deleting paths (9.12)
EDIT_PATH_STYLES = "path styles"   # route palettes and their styles (9.14, 10.06)
EDIT_PLAYER_VIEW = "player view"   # players' view settings (16.01)
EDIT_TOKENS = "tokens"             # placing, moving, editing and clearing tokens (16.04)
# What the Erase tool takes off a hex (Document.erase).
ERASE_PAINT, ERASE_ICONS, ERASE_TAGS, ERASE_ALL = "paint", "icons", "tags", "all"
ERASE_ROUTES = "routes"   # every whole route touching the hex (10.09)
# With the icons (or everything): the icons the hex gets from its tags and swatch too,
# on this hex only (11.16, Erase's "Make inherited icons permanent?" unticked).
ERASE_INHERITED = "inherited"
EDIT_KINDS = (EDIT_PAINT, EDIT_CLEAR, EDIT_TAGS, EDIT_DETAILS, EDIT_ICONS, EDIT_ICON_PALETTES,
              EDIT_PALETTES, EDIT_LIBRARY, EDIT_GRID, EDIT_LEVELS, EDIT_MOVE, EDIT_PATHS,
              EDIT_PATH_STYLES, EDIT_PLAYER_VIEW, EDIT_TOKENS)
# What dropping moved hexes does (8.13): see Document.move_hexes.
MOVE, SWAP, DUPLICATE = "move", "swap", "duplicate"
MOVE_LABELS = {MOVE: "Move hexes", SWAP: "Swap hexes", DUPLICATE: "Duplicate hexes"}


def new_id(prefix):
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def normalize_fill(value):
    """A base fill: a color string, a PhotoFill, Air or Void, or None."""
    if isinstance(value, PhotoFill) or is_special(value):
        return value
    return normalize_color(value)


# ---------------------------------------------------------------------------
# Fields
# ---------------------------------------------------------------------------
class FieldDef:
    """A custom field definition, owned by a tag or by a single hex."""

    KNOWN = ("id", "name", "type", "options")

    def __init__(self, id, name, type="text", options=(), extra=None):
        self.id = id
        self.name = name
        self.type = type if type in FIELD_TYPES else "text"
        self.options = [str(o) for o in options]
        self.extra = extra or {}

    def copy(self):
        return FieldDef(self.id, self.name, self.type, list(self.options), copy.deepcopy(self.extra))

    def __eq__(self, other):
        return isinstance(other, FieldDef) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"FieldDef({self.id!r}, {self.name!r}, {self.type!r})"

    def to_dict(self):
        d = {"id": self.id, "name": self.name, "type": self.type}
        if self.type == "choice":
            d["options"] = list(self.options)
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        return cls(str(d.get("id") or new_id("f")), str(d.get("name", "field")),
                   d.get("type", "text"), d.get("options") or (), extra)


# How far a new hex field reaches (11.08): this hex only, every painted hex, or every
# hex carrying some tags.
FIELD_NO, FIELD_ALL, FIELD_SOME = "no", "all", "some"


class FieldRule:
    """A field the map gives other hexes too (11.08), now and later: with reach
    FIELD_ALL every hex with paint of its own (a color or a photo; below the top Scale,
    its big hex's), not blank hexes, Air or Void; with FIELD_SOME every hex carrying one
    of `tags`, however it got it (a tag counts its children). On Level `level`, or on
    each Level (None), at every Scale. The hex it was made for has it whatever it
    carries (Cell.rule_fields); a hex can be left out (Cell.no_fields). It is known by
    its field's id."""

    KNOWN = ("field", "reach", "tags", "level")

    def __init__(self, field, reach=FIELD_ALL, tags=(), level=None, extra=None):
        self.field = field
        self.reach = reach if reach in (FIELD_ALL, FIELD_SOME) else FIELD_ALL
        self.tags = list(dict.fromkeys(str(t) for t in tags))
        self.level = level
        self.extra = extra or {}

    @property
    def id(self):
        return self.field.id

    def copy(self):
        return FieldRule(self.field.copy(), self.reach, self.tags, self.level,
                         copy.deepcopy(self.extra))

    def __eq__(self, other):
        return isinstance(other, FieldRule) and self.to_dict() == other.to_dict()

    def __hash__(self):
        return hash(self.id)

    def to_dict(self):
        d = {"field": self.field.to_dict(), "reach": self.reach}
        if self.reach == FIELD_SOME:
            d["tags"] = list(self.tags)
        if self.level is not None:
            d["level"] = self.level
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        """A rule from its dict, or None without a usable field."""
        if not isinstance(d.get("field"), dict):
            return None
        level = d.get("level")
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        return cls(FieldDef.from_dict(d["field"]), d.get("reach"), d.get("tags") or (),
                   str(level) if level is not None else None, extra)


def format_number(value):
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return str(value)


def parse_number(text):
    """Parse a number typed by the user. Returns None for empty text; raises ValueError."""
    s = text.strip().replace(" ", "")
    if not s:
        return None
    try:
        return int(s)
    except ValueError:
        v = float(s)
    if math.isnan(v) or math.isinf(v):
        raise ValueError("not a finite number")
    return v


def format_field_value(fdef, value):
    if value is None:
        return ""
    if fdef.type == "bool":
        return "Yes" if value else "No"
    if fdef.type == "number":
        return format_number(value)
    return str(value)


# The standard fields (9.10). Every hex whose tags give an elevation or an Obstructed
# View? has both, in Hex details > Fields and wherever fields show. Its value is its
# tags' (Document.elevation and .obstructed say how they combine) unless it has its own,
# kept in its fields under these ids like any field value (old builds keep it as data).
STANDARD_FIELDS = (FieldDef(F_ELEVATION, "Elevation", "number"),
                   FieldDef(F_OBSTRUCTED, "Obstructed View?", "bool"))
STANDARD = "standard"   # what they are called where a field is named with its owner


def clean_standard(fid, raw):
    """A hex's own value for a standard field as it counts: a whole number for
    Elevation, True or False for Obstructed View?; None for anything else."""
    if fid == F_ELEVATION:
        return clean_elevation(raw)
    return raw if isinstance(raw, bool) else None


# ---------------------------------------------------------------------------
# Tags
# ---------------------------------------------------------------------------
class Tag:
    """A node in the tag tree.

    A tag's advanced features are an optional look (a photo, or else a color, and an
    icon), movement, elevation (7.23) and Obstructed View? (9.10). They count only while
    the tag's "advanced" switch is on; the values are kept while it is off. Each is
    inherited from the nearest ancestor that has one with its switch on. Keys from newer
    versions ride along in `extra`, which is written back unchanged.
    """

    KNOWN = ("id", "name", "parent", "color", "photo", "icon", "fields", "position", "scope",
             "movement", "advanced", "elevation", "obstructed")

    def __init__(self, id, name, parent=None, color=None, fields=(), scope=SCOPE_LIBRARY,
                 position=0, extra=None, in_library=True, icon=None, photo=None, movement=None,
                 advanced=False, elevation=None, obstructed=None):
        self.id = id
        self.name = name
        self.parent = parent
        self.color = normalize_color(color)
        self.photo = photo
        self.icon = icon
        self.fields = list(fields)
        self.scope = scope
        self.position = position
        self.extra = extra or {}
        # Only meaningful for library-scope tags: False when this computer's
        # library does not have the tag and it was loaded from a map file.
        self.in_library = in_library
        # Movement per travel type: {"walk": {"cost": 3, "impassable": False}}. A key
        # that is missing is inherited from the parent (see movement.py).
        self.movement = clean_movement(movement)
        # "Use advanced features for this tag": its own look, movement and elevation
        # count only while this is on (parents still pass theirs down).
        self.advanced = bool(advanced)
        # A whole number, or None: blank, so the parent's applies (7.23).
        self.elevation = clean_elevation(elevation)
        # Obstructed View? (9.10): True (a party here sees only the hexes around it, and
        # the hex blocks sight past it), False, or None: the parent's applies.
        self.obstructed = obstructed if isinstance(obstructed, bool) else None

    def copy(self):
        return Tag(self.id, self.name, self.parent, self.color, [f.copy() for f in self.fields],
                   self.scope, self.position, copy.deepcopy(self.extra), self.in_library,
                   self.icon.copy() if self.icon else None,
                   self.photo.copy() if self.photo else None, copy.deepcopy(self.movement),
                   self.advanced, self.elevation, self.obstructed)

    def has_advanced_values(self):
        return bool(self.color or self.photo is not None or self.icon is not None
                    or self.movement or self.elevation is not None
                    or self.obstructed is not None)

    def __eq__(self, other):
        return (isinstance(other, Tag) and self.to_dict(True) == other.to_dict(True)
                and self.in_library == other.in_library)

    def __repr__(self):
        return f"Tag({self.id!r}, {self.name!r}, parent={self.parent!r})"

    def to_dict(self, include_scope=False):
        d = {"id": self.id, "name": self.name, "parent": self.parent, "color": self.color,
             "photo": self.photo.to_dict() if self.photo else None,
             "icon": self.icon.to_dict() if self.icon else None,
             "fields": [f.to_dict() for f in self.fields], "position": self.position,
             "advanced": self.advanced}
        if self.movement:
            d["movement"] = copy.deepcopy(self.movement)
        if self.elevation is not None:
            d["elevation"] = self.elevation
        if self.obstructed is not None:
            d["obstructed"] = self.obstructed
        if include_scope:
            d["scope"] = self.scope
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d, default_scope=SCOPE_LIBRARY):
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        scope = d.get("scope", default_scope)
        if scope not in (SCOPE_LIBRARY, SCOPE_MAP):
            scope = default_scope
        try:
            position = int(d.get("position", 0))
        except (TypeError, ValueError):
            position = 0
        parent = d.get("parent")
        icon = Icon.from_dict(d["icon"]) if isinstance(d.get("icon"), dict) else None
        photo = parse_fill(d.get("photo"))
        tag = cls(str(d["id"]), str(d.get("name") or "tag"), str(parent) if parent else None,
                  d.get("color"), [FieldDef.from_dict(f) for f in d.get("fields") or ()
                                   if isinstance(f, dict)],
                  scope, position, extra, icon=icon,
                  photo=photo if isinstance(photo, PhotoFill) else None,
                  movement=d.get("movement"), elevation=d.get("elevation"),
                  obstructed=d.get("obstructed"))
        # A tag saved before the switch existed keeps working as it did: on when it
        # has a look or movement of its own.
        advanced = d.get("advanced")
        tag.advanced = advanced if isinstance(advanced, bool) else tag.has_advanced_values()
        return tag


def clean_elevation(raw):
    """A tag's elevation as stored: a whole number (negatives allowed), else None."""
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        return None
    if isinstance(raw, float) and not (math.isfinite(raw) and raw == int(raw)):
        return None
    return int(raw)


def clean_movement(raw):
    """Movement settings as stored: {travel type: {"cost": number, "impassable": bool}},
    keeping only well-formed values (and any keys a newer version added)."""
    out = {}
    if not isinstance(raw, dict):
        return out
    for travel, d in raw.items():
        if not isinstance(d, dict):
            continue
        entry = {}
        for k, v in d.items():
            if k == "cost":
                if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) \
                        and v >= 0:
                    entry[k] = v
            elif k == "impassable":
                if isinstance(v, bool):
                    entry[k] = v
            else:
                entry[k] = copy.deepcopy(v)
        if entry:
            out[str(travel)] = entry
    return out


# The biome tags of the overworld swatches new in 9.09, under "biome".
STAGE9_BIOMES = ("coral reef", "mudflats", "savanna", "farmland", "taiga", "glacier",
                 "badlands", "blighted land", "high peaks", "chasm")
# The Underground swatches' starter tags (9.11), under "underground" (chasm is the
# overworld's, under "biome").
UNDERGROUND_TAGS = ("cavern", "upper ledge", "rubble", "old mine", "stalagmite forest",
                    "fungal grove", "crystal grotto", "ice cave", "salt cavern",
                    "flooded passage", "mineral pools", "foul air", "webbed tunnels",
                    "solid rock")
# Starter elevations (7.23): water's children take water's. These tags have their
# Advanced switch on; library_update gives an existing library the same.
STARTER_ELEVATION = {"t_ocean": 0, "t_beach": 0, "t_coast": 0, "t_hills": 1, "t_mountain": 2}
# Every terrain swatch's starter tag: (Elevation, Obstructed View?) (9.10), with the
# Advanced switch on. Stage 9's library update gives an existing library the same.
STARTER_TERRAIN = {
    **{t: (0, False) for t in ("t_deep_ocean", "t_shallow_ocean", "t_coral_reef", "t_beach",
                               "t_mudflats", "t_meadow", "t_savanna", "t_farmland", "t_desert",
                               "t_tundra", "t_blighted_land")},
    **{t: (0, True) for t in ("t_forest", "t_jungle", "t_taiga", "t_swamp")},
    **{t: (1, False) for t in ("t_hills", "t_badlands", "t_glacier")},
    "t_mountain": (2, False), "t_high_peaks": (3, False), "t_chasm": (-1, False),
    # Underground (9.11): elevation counts from the Level's floor.
    **{t: (0, False) for t in ("t_cavern", "t_old_mine", "t_crystal_grotto", "t_ice_cave",
                               "t_salt_cavern", "t_flooded_passage", "t_mineral_pools")},
    **{t: (0, True) for t in ("t_stalagmite_forest", "t_fungal_grove", "t_foul_air",
                              "t_webbed_tunnels")},
    "t_upper_ledge": (1, False), "t_rubble": (1, False), "t_solid_rock": (3, True)}


# 11.01: warm ocean and cold ocean left the starter tags (the user: "remove warm and
# cold oceans as tags"). Their ids and the names they had: the user's library loses them
# once (library_update), and maps lose them when opened (Document.load).
REMOVED_TAGS = {"t_warm_ocean": "warm ocean", "t_cold_ocean": "cold ocean"}
# 11.01: "ocean" became "water" in the starter names (id: (old name, new name)).
WATER_NAMES = {"t_ocean": ("ocean", "water"), "t_deep_ocean": ("deep ocean", "deep water"),
               "t_shallow_ocean": ("shallow ocean", "shallow water")}


def starter_library():
    """Tags that fill the global library on first run. Ids are fixed so maps made
    on different computers agree on them. They start plain: no looks, and the
    Advanced switch off except on the tags with an elevation (STARTER_ELEVATION) or
    terrain values (STARTER_TERRAIN). The terrain and underground swatches' tags carry
    their swatch's pattern as their icon (11.15, PATTERN_TAGS)."""
    tags = []

    def add(tid, name, parent=None, fields=()):
        pos = sum(1 for t in tags if t.parent == parent)
        tags.append(Tag(tid, name, parent, None, fields, SCOPE_LIBRARY, pos))

    def tid_of(name):
        return "t_" + name.lower().replace(" ", "_")

    add("t_settlement", "settlement", fields=[FieldDef("f_population", "population", "number")])
    for name in ("village", "town", "city", "capital"):
        add(tid_of(name), name, "t_settlement")
    add("t_dungeon", "dungeon")
    add("t_biome", "biome")
    # "ocean" is "water" from 11.01 (the ids stay); warm and cold ocean went.
    add("t_ocean", "water", "t_biome")
    add("t_deep_ocean", "deep water", "t_ocean")
    add("t_shallow_ocean", "shallow water", "t_ocean")
    for name in ("grassland", "meadow", "forest", "jungle", "hills", "mountain", "snow",
                 "desert", "swamp", "tundra", "beach", "lava"):
        add(tid_of(name), name, "t_biome")
    # The overworld swatches new in 9.09 (grassland, snow and lava left the palettes but
    # stay here, as you may use them).
    for name in STAGE9_BIOMES:
        add(tid_of(name), name, "t_biome")
    add("t_underground", "underground")   # 9.11, for cave and dungeon Levels
    for name in UNDERGROUND_TAGS:
        add(tid_of(name), name, "t_underground")
    add("t_hazardous", "hazardous")
    add("t_faction", "faction")
    for name in ("Church of Moradin", "Cult of Kurtulmak", "Primordial Conclave"):
        add(tid_of(name), name, "t_faction")
    # The tag the example Coast rule adds (rules.example_rules).
    add("t_coast", "coast")
    # 13.02: the landmark icons' tags, "landmark" > each icon's name, in the palettes'
    # order. Plain: no look of their own.
    add(LANDMARK_TAG, LANDMARK)
    for tid, name in LANDMARK_TAGS.items():
        add(tid, name, LANDMARK_TAG)
    by_id = {t.id: t for t in tags}
    for tid, height in STARTER_ELEVATION.items():   # 7.23, with the switch on
        by_id[tid].elevation, by_id[tid].advanced = height, True
    for tid, (height, blocked) in STARTER_TERRAIN.items():   # 9.10, the same
        tag = by_id[tid]
        tag.elevation, tag.obstructed, tag.advanced = height, blocked, True
    for tid, key in PATTERN_TAGS.items():   # 11.15: the swatch's pattern, its look on
        by_id[tid].icon, by_id[tid].advanced = pattern_tag_icon(key), True
    return tags


def clean_naming(raw):
    """A placeholder setting as stored, {"template": text, "title": bool}, or None."""
    if not isinstance(raw, dict) or not isinstance(raw.get("template"), str):
        return None
    out = {k: copy.deepcopy(v) for k, v in raw.items() if k not in ("template", "title")}
    out["template"] = raw["template"]
    out["title"] = bool(raw.get("title", True))
    return out


def clean_map_movement(raw):
    """Map movement settings: {"default_cost": number >= 0} plus any newer keys."""
    if not isinstance(raw, dict):
        return {}
    out = {k: copy.deepcopy(v) for k, v in raw.items() if k != "default_cost"}
    v = raw.get("default_cost")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0:
        out["default_cost"] = v
    return out


_HIDE_KINDS = ("routes", "icons", "portals", "image_layers")
_HOVER_SECTIONS = ("name", "terrain", "tags", "fields", "notes", "routes", "portals")
_PV_KNOWN = ("hide", "hover", "levels", "scales", "players")


def default_player_view(levels, top_scale):
    """Default players' view settings: nothing hidden, name-only hover, first Level at
    top Scale, no players listed."""
    first = levels[0].id if levels else SURFACE
    return {"hide": [], "hover": ["name"], "levels": [first], "scales": [top_scale],
            "players": []}


MAX_PLAYER_NAME = 60
# Names that mean someone else in the players' list, the chat and a token's owners.
_NOT_PLAYERS = ("dm", "everyone", "all")


def clean_player_name(name):
    """A player's name on one line, without the characters that don't show."""
    text = "".join(c if c.isprintable() else " " for c in str(name or ""))
    return " ".join(text.split())


def clean_player_view(raw, levels, top_scale, bottom_scale):
    """Normalize saved players' view settings against the map's Levels and Scales."""
    base = default_player_view(levels, top_scale)
    if not isinstance(raw, dict):
        return base
    out = {k: copy.deepcopy(v) for k, v in raw.items() if k not in _PV_KNOWN}
    hide_raw = raw.get("hide") if isinstance(raw.get("hide"), list) else ()
    hide_set = {k for k in hide_raw if k in _HIDE_KINDS}
    out["hide"] = [k for k in _HIDE_KINDS if k in hide_set]

    if "hover" in raw and isinstance(raw.get("hover"), list):
        hover_set = {k for k in raw["hover"] if k in _HOVER_SECTIONS}
        out["hover"] = [k for k in _HOVER_SECTIONS if k in hover_set]
    else:
        out["hover"] = list(base["hover"])

    valid_levels = [lv.id for lv in levels]
    level_set = set(valid_levels)
    if "levels" in raw and isinstance(raw.get("levels"), list):
        kept = [lid for lid in dict.fromkeys(str(x) for x in raw["levels"]) if lid in level_set]
    else:
        kept = []
    out["levels"] = kept or list(base["levels"])

    valid_scales = set(range(top_scale, bottom_scale + 1))
    if "scales" in raw and isinstance(raw.get("scales"), list):
        kept_sc = [s for s in dict.fromkeys(raw["scales"])
                   if isinstance(s, int) and not isinstance(s, bool) and s in valid_scales]
    else:
        kept_sc = []
    out["scales"] = kept_sc or list(base["scales"])

    players_raw = raw.get("players") if isinstance(raw.get("players"), list) else ()
    players = []
    seen = set()
    for p in players_raw:
        if isinstance(p, str):
            name = clean_player_name(p)
            if (name and name not in seen and len(name) <= MAX_PLAYER_NAME
                    and name.casefold() not in _NOT_PLAYERS):
                seen.add(name)
                players.append(name)
    out["players"] = players
    return out


# ---------------------------------------------------------------------------
# Hexes
# ---------------------------------------------------------------------------
class Cell:
    """Everything stored for one hex. Hexes with nothing stored have no Cell."""

    KNOWN = ("q", "r", "paint", "tags", "name", "notes", "fields", "local_fields", "attachment",
             "icons", "keep", "block", "links", "own", "swatch", "rule_fields", "no_fields",
             "hidden_icons")

    def __init__(self, paint=None, tags=(), name="", notes="", fields=None, local_fields=(),
                 attachment="", extra=None, icons=(), keep=(), block=(), links=(), own=(),
                 swatch=None, rule_fields=(), no_fields=(), hidden_icons=()):
        self.paint = paint                       # hand paint (color or PhotoFill); beats tag looks
        # The swatch the paint came from, (palette id, swatch id), or None for a custom
        # color. The hex has that swatch's tags while the link lasts.
        self.swatch = tuple(swatch) if swatch else None
        self.tags = list(tags)                   # assigned tag ids (parents are implied)
        self.name = name
        self.notes = notes
        self.fields = dict(fields or {})         # field id -> value
        self.local_fields = list(local_fields)   # FieldDefs that belong to this hex only
        self.attachment = attachment             # file path or URL
        self.icons = list(icons)                 # Icon layers, bottom first
        self.keep = list(keep)                   # rule tags kept even if the rule stops matching
        self.block = list(block)                 # rule and color tags never added to this hex
        # The hexes this one is linked to, as Links (far end, which way, marker). A link
        # is stored on both of its hexes.
        self.links = list(links)
        # Below the top Scale: what this hex has of its own even when it is empty
        # ("paint", "tags"), so it stops showing its big hex's. A small hex with no
        # paint or tags of its own shows the big hex's.
        self.own = sorted(set(own) & {"paint", "tags"})
        # The map's field rules (11.08) by field id: those given to this hex whatever it
        # carries (the hex they were made for), and those kept off it.
        self.rule_fields = list(rule_fields)
        self.no_fields = list(no_fields)
        # Inherited icons (from its tags or swatch) taken off this hex only (11.16), by
        # icon id: kept off as Block keeps a tag off.
        self.hidden_icons = list(hidden_icons)
        self.extra = extra or {}                 # keys from newer versions, written back as-is

    def copy(self):
        paint = self.paint.copy() if isinstance(self.paint, PhotoFill) else self.paint
        return Cell(paint, self.tags, self.name, self.notes, copy.deepcopy(self.fields),
                    [f.copy() for f in self.local_fields], self.attachment, copy.deepcopy(self.extra),
                    [i.copy() for i in self.icons], self.keep, self.block, self.links,
                    self.own, self.swatch, self.rule_fields, self.no_fields, self.hidden_icons)

    def __eq__(self, other):
        return isinstance(other, Cell) and self.to_dict((0, 0)) == other.to_dict((0, 0))

    def is_empty(self):
        return not (self.paint or self.tags or self.name or self.notes or self.fields
                    or self.local_fields or self.attachment or self.icons or self.keep
                    or self.block or self.links or self.own or self.rule_fields
                    or self.no_fields or self.hidden_icons or self.extra)

    def to_dict(self, h):
        d = {"q": h[0], "r": h[1]}
        if self.paint:
            d["paint"] = fill_to_dict(self.paint)
        if self.swatch:
            d["swatch"] = {"palette": self.swatch[0], "swatch": self.swatch[1]}
        if self.tags:
            d["tags"] = list(self.tags)
        if self.name:
            d["name"] = self.name
        if self.notes:
            d["notes"] = self.notes
        if self.fields:
            d["fields"] = copy.deepcopy(self.fields)
        if self.local_fields:
            d["local_fields"] = [f.to_dict() for f in self.local_fields]
        if self.attachment:
            d["attachment"] = {"target": self.attachment}
        if self.icons:
            d["icons"] = [i.to_dict() for i in self.icons]
        if self.keep:
            d["keep"] = list(self.keep)
        if self.block:
            d["block"] = list(self.block)
        if self.links:
            d["links"] = [link.to_dict() for link in self.links]
        if self.own:
            d["own"] = list(self.own)
        if self.rule_fields:
            d["rule_fields"] = list(self.rule_fields)
        if self.no_fields:
            d["no_fields"] = list(self.no_fields)
        if self.hidden_icons:
            d["hidden_icons"] = list(self.hidden_icons)
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        """Return ((q, r), Cell). Raises KeyError/TypeError/ValueError on bad data."""
        h = (int(d["q"]), int(d["r"]))
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        raw_paint = d.get("paint")
        paint = parse_fill(raw_paint) or special_from_dict(raw_paint)
        if paint is None and raw_paint is not None:
            extra["paint"] = copy.deepcopy(raw_paint)  # a fill type from a newer version
        att = d.get("attachment")
        attachment = att.get("target", "") if isinstance(att, dict) else (att or "")
        fields = d.get("fields") if isinstance(d.get("fields"), dict) else {}
        cell = cls(paint, [str(t) for t in d.get("tags") or ()], str(d.get("name") or ""),
                   str(d.get("notes") or ""), copy.deepcopy(fields),
                   [FieldDef.from_dict(f) for f in d.get("local_fields") or () if isinstance(f, dict)],
                   str(attachment), extra,
                   [Icon.from_dict(i) for i in d.get("icons") or () if isinstance(i, dict)],
                   [str(t) for t in d.get("keep") or ()], [str(t) for t in d.get("block") or ()],
                   [Link.from_dict(e) for e in d.get("links") or () if isinstance(e, dict)],
                   [str(x) for x in d.get("own") or ()], None,
                   [str(x) for x in d.get("rule_fields") or ()],
                   [str(x) for x in d.get("no_fields") or ()],
                   [str(x) for x in d.get("hidden_icons") or ()])
        sw = d.get("swatch")
        if isinstance(sw, dict) and sw.get("palette") and sw.get("swatch") and paint is not None:
            cell.swatch = (str(sw["palette"]), str(sw["swatch"]))
        return h, cell


LINK_BOTH, LINK_OUT, LINK_IN = "both", "out", "in"
MARKER_SHAPES = tuple(k for k, _label in ICON_SHAPES if k not in ("text", IMAGE))   # what a marker can be
MARKER_DEFAULT = {"shape": "circle", "color": "#4fc3f7", "random": True}


class Link:
    """One end of a link, as a hex stores it (7.18). `end` is the far hex, ((level id,
    scale), (q, r)); `way` is LINK_BOTH, LINK_OUT (from this hex to the far one) or
    LINK_IN (from the far one to this hex); the marker, a shape from the starter icon
    shapes and a color, is stored on both ends so they match. A link from before 7.18
    has no marker (shape and color None) and shows Stage 6's yellow ring. Treated as a
    value: changes make a new one."""

    __slots__ = ("end", "way", "shape", "color", "hidden", "extra")

    def __init__(self, end, way=LINK_BOTH, shape=None, color=None, hidden=False, extra=None):
        self.end = (tuple(end[0]), tuple(end[1]))
        self.way = way if way in (LINK_OUT, LINK_IN) else LINK_BOTH
        self.shape = shape if shape in MARKER_SHAPES else None
        self.color = normalize_color(color) if self.shape else None
        if self.color is None:
            self.shape = None
        self.hidden = bool(hidden)
        self.extra = extra or {}

    def replace(self, **kw):
        d = {k: getattr(self, k) for k in self.__slots__}
        d.update(kw)
        return Link(**d)

    def mirrored(self, here):
        """The same link as the far hex stores it: its far end is `here`."""
        way = {LINK_OUT: LINK_IN, LINK_IN: LINK_OUT}.get(self.way, LINK_BOTH)
        return self.replace(end=here, way=way, extra=copy.deepcopy(self.extra))

    @property
    def can_go(self):
        """Whether the link can be followed from this end (not an incoming one)."""
        return self.way != LINK_IN

    def __eq__(self, other):
        return isinstance(other, Link) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"Link({self.end!r}, {self.way!r}, {self.shape!r}, {self.color!r})"

    def to_dict(self):
        """In a file: {"level", "q", "r"}, plus "scale" below the top Scale, "way" for a
        one-way link and "marker": {"shape", "color"}."""
        (lid, scale), (q, r) = self.end
        d = {"level": lid, "q": q, "r": r}
        if scale:
            d["scale"] = scale
        if self.way != LINK_BOTH:
            d["way"] = self.way
        if self.shape:
            d["marker"] = {"shape": self.shape, "color": self.color}
        if self.hidden:
            d["hidden"] = True
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        end = (str(d["level"]), int(d.get("scale") or 0)), (int(d["q"]), int(d["r"]))
        marker = d.get("marker") if isinstance(d.get("marker"), dict) else {}
        extra = {k: copy.deepcopy(v) for k, v in d.items()
                 if k not in ("level", "scale", "q", "r", "way", "marker", "hidden")}
        return cls(end, d.get("way"), marker.get("shape"), marker.get("color"),
                   bool(d.get("hidden")), extra)


class GridSpec:
    """The grid's shape and size. A rectangle has an `origin` (its first offset column
    and row), so it can grow left or up without changing any hex's axial coordinates.
    A Free-form grid is an explicit set of hexes (`cells`); it keeps the last regular
    sizes so choosing a regular shape again starts from them."""

    KNOWN = ("shape", "orientation", "columns", "rows", "radius", "origin", "cells")

    def __init__(self, shape="Rectangle", pointy=True, columns=16, rows=11, radius=6, extra=None,
                 origin=(0, 0), cells=()):
        self.shape = shape if shape in SHAPES else "Rectangle"
        self.pointy = bool(pointy)
        self.columns = max(1, min(HARD_MAX_DIM, int(columns)))
        self.rows = max(1, min(HARD_MAX_DIM, int(rows)))
        lo = 1 if self.shape == "Triangle" else 0
        self.radius = max(lo, min(MAX_RADIUS, int(radius)))
        self.origin = (int(origin[0]), int(origin[1])) if self.shape == "Rectangle" else (0, 0)
        self.cells = frozenset(cells) if self.shape == FREEFORM else frozenset()
        self.extra = extra or {}

    def key(self):
        return (self.shape, self.pointy, self.columns, self.rows, self.radius)

    def full_key(self):
        return self.key() + (self.origin, self.cells)

    def __eq__(self, other):
        return isinstance(other, GridSpec) and self.full_key() == other.full_key()

    def copy(self):
        return GridSpec(self.shape, self.pointy, self.columns, self.rows, self.radius,
                        copy.deepcopy(self.extra), self.origin, self.cells)

    def hexes(self):
        return build_grid(self.shape, self.pointy, self.columns, self.rows, self.radius,
                          self.origin, self.cells)

    def to_dict(self):
        d = {"shape": self.shape, "orientation": "pointy" if self.pointy else "flat",
             "columns": self.columns, "rows": self.rows, "radius": self.radius}
        if self.origin != (0, 0):
            d["origin"] = list(self.origin)
        if self.shape == FREEFORM:
            d["cells"] = [[q, r] for q, r in sorted(self.cells, key=lambda h: (h[1], h[0]))]
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        orientation = d.get("orientation", "pointy")
        if orientation not in ("pointy", "flat"):
            raise ValueError(f"unknown orientation {orientation!r}")
        shape = d.get("shape", "Rectangle")
        if shape not in SHAPES:
            raise ValueError(f"unknown shape {shape!r}")
        origin = d.get("origin") or (0, 0)
        cells = [(int(c[0]), int(c[1])) for c in d.get("cells") or ()] if shape == FREEFORM else ()
        if shape == FREEFORM and not cells:
            raise ValueError("a free-form grid needs at least one hex")
        return cls(shape, orientation == "pointy", d.get("columns", 16), d.get("rows", 11),
                   d.get("radius", 6), extra, (int(origin[0]), int(origin[1])), cells)


class MapData:
    """A map as read from a file, before it is loaded into a Document."""

    def __init__(self, grid=None, cells=None, tags=(), priority=(), extra=None, assets=None,
                 palettes=(), active_palette=None, rules=(), naming=None, movement=None,
                 levels=None, layers=None, scales=None, level_views=None, base=0,
                 icon_palettes=(), active_icon_palette=None, images=(), image_views=None,
                 paths=(), path_styles=(), route_palettes=(), field_rules=(),
                 player_view=None, player_layer=None):
        # The Level stack, top first. `cells` are the Surface's; `layers` holds the
        # other Levels' cells, keyed by (level id, scale). `level_views` holds how they
        # show in the stack: {level id: LevelView}.
        self.levels = list(levels) if levels else default_levels()
        self.level_views = dict(level_views or {})
        self.layers = dict(layers or {})
        self.scales = list(scales) if scales else default_scales()
        self.base = base              # the base Scale's place in `scales` (7.20)
        self.rules = list(rules)
        self.naming = naming          # the map's own placeholder template, or None
        self.movement = movement or {}
        self.palettes = list(palettes)
        self.active_palette = active_palette
        self.icon_palettes = list(icon_palettes)   # the icon palettes the map carries (8.09)
        self.active_icon_palette = active_icon_palette
        # Image layers (8.15), top first, and how they show: {image id: ImageView}.
        self.images = list(images)
        self.image_views = dict(image_views or {})
        # Paths (9.12), each with its Level and Scale; copies of the route palettes they
        # use that aren't built in (10.06, S3-2); and Stage 9's copies of their styles.
        self.paths = list(paths)
        self.route_palettes = list(route_palettes)
        self.path_styles = list(path_styles)
        self.field_rules = list(field_rules)   # fields given to other hexes too (11.08)
        self.grid = grid or GridSpec()
        self.cells = cells or {}
        self.tags = list(tags)
        self.priority = list(priority)
        self.extra = extra or {}
        self.assets = assets or {}
        self.player_view = player_view
        self.player_layer = (player_layer.copy() if isinstance(player_layer, PlayerLayer)
                             else PlayerLayer.from_dict(player_layer))


class Change:
    """What an edit touched, so the UI can refresh only what it needs to."""

    def __init__(self, cells=(), tags=False, priority=False, library=False, grid=False,
                 reset=False, history=False, icon_palettes=False, palettes=False, rules=False,
                 names=False, sheet=False, levels=False, stack=False, images=False,
                 paths=False, route_palettes=False, player_view=False, tokens=False):
        self.cells = set(cells)     # hexes of the Level on screen
        self.paths = paths          # paths or route styles changed (redraw the paths)
        self.route_palettes = route_palettes   # route palettes changed (save yours, 10.06)
        self.images = images        # image layers were added, changed, moved or deleted
        self.sheet = sheet          # another Level (or Scale) came on screen
        self.stack = stack          # a Level's eye or opacity changed (not an edit)
        self.levels = levels        # Levels were added, renamed, moved or deleted
        self.rules = rules          # the map's rules changed (auto-tags were worked out again)
        self.names = names          # placeholder names may have changed everywhere
        self.palettes = palettes    # palettes changed (save the palette library, redraw swatches)
        self.icon_palettes = icon_palettes   # icon palettes changed (save them, redraw the strip)
        self.tags = tags            # tag definitions or the tag tree changed
        self.priority = priority
        self.library = library      # the global library file needs saving
        self.grid = grid
        self.reset = reset          # a different map was loaded
        self.history = history      # undo/redo state or dirty flag may have changed
        self.player_view = player_view   # players' view settings changed (16.01)
        self.tokens = tokens        # tokens or player layer changed (16.04)


class TagError(ValueError):
    """Raised when a tag edit would break the tag tree's rules."""


class EditBlocked(Exception):
    """Raised when the current mode doesn't allow this kind of edit. It is raised
    before anything changes, so the map is left as it was."""

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


_UNSET = object()


class FieldReach:
    """How many hexes a field rule would reach now (11.08), for the New hex field
    window's count: each Level's painted hexes and tagged hexes at the Scale on screen
    are worked out once, when first needed, so each choice or tick counts fast. The
    hexes the field is made for (`origins`, on the sheet on screen) don't count."""

    def __init__(self, doc, origins=()):
        self.doc = doc
        self.here, self.scale, self.focus = doc.sheet.level, doc.sheet.scale, doc.sheet.focus
        self.origins = set(origins)
        self._levels = {}   # level id -> (painted hexes, [(hex, frozenset of tags)])

    def _level(self, lid):
        got = self._levels.get(lid)
        if got is None:
            doc = self.doc
            skip = self.origins if lid == self.here else ()
            with doc.on_sheet(sheet_key(lid, self.scale, self.focus)):
                grid = doc.view_set
                order = doc.view_order if doc.has_above() else doc.cells
                painted = {h for h in order if h in grid and h not in skip and doc._painted(h)}
                tagged = [(h, frozenset(tags)) for h, tags in doc._tagged_hexes()
                          if h not in skip]
            got = self._levels[lid] = (painted, tagged)
        return got

    def count(self, reach, tags=(), level=None):
        """The hexes reached on Level `level` (None: every Level) at the Scale on screen."""
        doc = self.doc
        if reach == FIELD_NO:
            return 0
        lids = [level] if level is not None else [lv.id for lv in doc.levels]
        if reach == FIELD_ALL:
            return sum(len(self._level(lid)[0]) for lid in lids)
        group = doc.rule_group(FieldRule(FieldDef("", ""), FIELD_SOME, tags))
        if not group:
            return 0
        return sum(1 for lid in lids for _h, ts in self._level(lid)[1]
                   if not ts.isdisjoint(group))


MISSING = object()   # a cache lookup that found nothing (None is a value there)


def _on_sheet(name):
    """A Document attribute that is really the active sheet's."""
    return property(lambda self: getattr(self.sheet, name),
                    lambda self, value: setattr(self.sheet, name, value))


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------

# What moving hexes would do (Document.move_plan): `mapping` is {from hex: to hex} for
# every hex whose content changes place (in a swap, the hexes at the destination too);
# `moved` the hexes being moved, `overwritten` the hexes at the destination whose content
# is lost, `outside` the destinations off the map (then nothing can move).
MovePlan = collections.namedtuple("MovePlan", "mode delta mapping moved overwritten outside")

# What a hex takes from the Scales above (Document._inherited): its hand tags, the
# paint it shows and the swatch that paint came from, and for a shared hex whose big
# hexes show different paints (7.21) `parts`, one (scale, big hex, paint, swatch) per
# big hex, and `ctags`, the tags all those swatches give (else None).
Inherit = collections.namedtuple("Inherit", "tags paint link parts ctags")
NO_INHERIT = Inherit((), None, None, None, None)

class Document:
    """The open map plus the global tag library it draws on."""

    def __init__(self, library_tags=(), icon_palettes=(), palettes=(), route_palettes=()):
        self.history = History()
        # Paths (9.12), {path id: Path}, each on its Level and Scale (Path.layer); which
        # hexes they touch, {layer: {hex: [path ids]}}, worked out when needed; and the
        # route palettes (10.06): yours (global) and this map's own, the built-ins apart
        # (route_palettes.BUILTIN_ROUTE_PALETTES); every style by id, when needed.
        self.paths = {}
        self._path_index = {}
        self._path_rank = None   # (index, {path id: place}) for paths_touching (10.08)
        self._end_index = {}     # {layer: {corner: [path ids]}}: Between routes' ends (11.06)
        # Route joints (11.03): {layer: (key, Topology)}, and a count that moves on
        # whenever routes change (_forget_path_index), part of the key.
        self._joints = {}
        self._paths_rev = 0
        self._joint_px = {}   # each route's points at hex size 1, while unchanged
        self.route_palettes = []
        for p in route_palettes:
            p = p.copy()
            p.scope = STYLE_GLOBAL
            self.route_palettes.append(p)
        self._style_index = None
        # Custom icon palettes (8.09), as `palettes` below: yours, then this map's own.
        self.icon_palettes = []
        for p in icon_palettes:
            p = p.copy()
            p.scope = SCOPE_GLOBAL
            self.icon_palettes.append(p)
        self.map_icon_palettes = set()   # custom icon palette ids used with this map
        self.active_icon_palette = DEFAULT_ICON_PALETTE
        self._icon_index = None          # palette icon id -> (palette, icon)
        self._icon_sig = ()              # the palette icons' tags when last worked out
        self.palettes = []          # custom palettes: yours (global) and this map's own
        for p in palettes:
            p = p.copy()
            p.scope = SCOPE_GLOBAL
            self.palettes.append(p)
        self.map_palettes = set()   # custom palette ids used with this map (saved in it)
        self.active_palette = DEFAULT_PALETTE
        self.listeners = []
        self.tags = {}          # every known tag: the library's plus this map's
        self.in_map = set()     # library tag ids that belong to this map
        self.priority = []      # in-map tag ids, highest visual priority first
        # Every Level's hexes, keyed by (level id, scale); the Level stack, top first; and
        # the sheets worked out from them (see sheets.py). doc.cells, doc.auto and the
        # caches below are the active sheet's.
        self.levels = default_levels()
        # How each Level shows in the stack, {level id: LevelView} (7.16); Levels not
        # in it have the defaults. Not part of the undo history.
        self.level_views = {}
        self._hidden_others = []   # the Levels G hid, to bring back on the next press
        # Image layers (8.15), top first, each with its place in the stack (its slot);
        # how they show, {image id: ImageView}, apart from the undo history as for
        # Levels; and the stored pictures, {asset name: bytes}, kept for the whole
        # session so undoing a deleted image finds its picture again.
        self.images = []
        self.image_views = {}
        self.image_data = {}
        # "Show images on other Scales" (8.16, a View setting the app keeps): off, each
        # image shows only on the Scale it was added on.
        self.images_other_scales = True
        # The marker new links get (7.18): the app sets it from the settings.
        self.link_marker = dict(MARKER_DEFAULT)
        self._random = random.Random()   # for new markers' hues
        # The Scales, biggest hexes first, and the base Scale's place among them. Scales
        # are numbered from the base (see sheets.py): `top_scale` is the biggest's
        # number, `bottom_scale` the smallest's.
        self.scales = default_scales()
        self.base = 0
        self._larger = {}   # scale number -> (hexes, set) of a Scale above the base
        self._frames = None   # scale number -> (hex size, pointy), see _frame
        # Diving shows only the big hex dived into (7.22). The view's setting "Show the
        # big hexes around" turns this off; it isn't part of the map.
        self.hide_around = True
        self.layers = {(SURFACE, 0): {}}
        self.sheets = {}
        self.sheet = self._sheet((SURFACE, 0))
        self.sheet.stale = False
        self.grid = GridSpec()
        self.extra = {}         # unknown top-level keys from the map file
        self.assets = {}        # files in the .hexmap zip, kept for later stages
        self._grid_order = []   # the top Scale's hexes (grid_order is the active sheet's)
        self._grid_set = set()
        self.rules = []         # this map's auto-tag rules (copies of library rules included)
        self.field_rules = []   # fields the map gives other hexes too (FieldRule, 11.08)
        self._rule_groups = {}  # a Some rule's tags with their children, while unchanged
        self.naming = None      # this map's own placeholder template, or None for the default
        self.global_naming = dict(DEFAULT_NAMING)   # the app's default, kept in user_data
        self.movement = {}      # map movement settings: {"default_cost": 1}
        self.player_view = default_player_view(self.levels, self.top_scale)
        self.player_layer = PlayerLayer()
        self._vis_cache = {}
        # Swatches by (palette id, swatch id), and what their tags were when the hexes'
        # tags were last worked out (see _update_auto).
        self._swatch_index = None
        self._swatch_sig = ()
        self._swatch_names = ()   # every swatch's name when the {swatch} names were made
        self._path_sig = ()   # the path styles' tags when the hexes' tags were worked out
        self._template = None
        self._tree_index = None
        self._tx = None
        self._rule_session = None   # the Auto-tag rules window's pending step (7.13)
        self._saved_id = 0
        self._untracked_dirty = False
        # The UI sets this to a function(kind) -> bool so that a mode can refuse edits
        # (Showcase refuses all of them). None allows everything.
        self.permits = None
        # Who is editing (12.01): every Edit records it. The engine sets it to the
        # person whose request is running; the old screen leaves it as the DM.
        self.actor = "dm"
        for t in library_tags:
            t.scope, t.in_library = SCOPE_LIBRARY, True
            self.tags[t.id] = t
        self._fix_parents()
        self._invalidate_tags()
        self._rebuild_grid()

    # ------------------------------------------------------------ sheets
    # What belongs to one Level lives on its Sheet; these read and write the active one.
    @property
    def cells(self):
        return self.layers[self.sheet.layer]

    @cells.setter
    def cells(self, value):
        self.layers[self.sheet.layer] = value

    @property
    def grid_order(self):
        """The hexes on show: the whole grid on the base Scale, the whole of a larger
        Scale, or a few big hexes' small hexes below the base."""
        return self._grid_order if self.sheet.scale == 0 else self.sheet.grid_order

    @property
    def grid_set(self):
        return self._grid_set if self.sheet.scale == 0 else self.sheet.grid_set

    @property
    def view_order(self):
        """The hexes shown, which can be clicked, found and counted: the sheet's hexes,
        or below the base, while diving hides the big hexes around (7.22), only the
        small hexes of the big hex dived into. Rules still see the whole sheet."""
        s = self.sheet
        return s.focus_order if s.scale > 0 and self.hide_around else self.grid_order

    @property
    def view_set(self):
        s = self.sheet
        return s.focus_set if s.scale > 0 and self.hide_around else self.grid_set

    auto = _on_sheet("auto")                    # hex -> tag ids rules add (never stored)
    _fill_cache = _on_sheet("fill_cache")
    _icon_cache = _on_sheet("icon_cache")
    _names = _on_sheet("names")                 # hex -> (placeholder, from tags)
    rule_engine = _on_sheet("rule_engine")
    movement_cache = _on_sheet("movement_cache")

    def _sheet(self, key):
        """The Sheet for a layer key, made on first use."""
        sheet = self.sheets.get(key)
        if sheet is None:
            sheet = self.sheets[key] = Sheet(key[0], key[1], key[2] if len(key) > 2 else None)
            self.layers.setdefault(sheet.layer, {})
            # Both read the document, so they work on whichever sheet is active.
            sheet.rule_engine = RuleEngine(self)
            sheet.movement_cache = MovementCache(self)
        return sheet

    def _activate(self, key):
        """Make another sheet the active one. One that missed changes while it was
        away (stale) starts its caches and rule tags afresh. Doesn't notify."""
        sheet = self._sheet(key)
        self.sheet = sheet
        if sheet.stale:
            sheet.stale = False
            if sheet.scale != 0:
                self._build_sheet_grid(sheet)
            sheet.clear_caches()
            sheet.rule_engine.grid_changed()
            sheet.rule_engine.refresh(force=True)

    def _build_sheet_grid(self, sheet):
        """A sheet below the base Scale shows the small hexes of its focus and of the
        six big hexes around it (those that are on the map); one above it shows the
        whole Scale."""
        if sheet.scale < 0:
            order = self._larger_grid(sheet.scale)[0]
            sheet.grid_order, sheet.grid_set = list(order), set(order)
            sheet.focus_set, sheet.focus_order = sheet.grid_set, sheet.grid_order
            return
        k, focus = sheet.scale, sheet.focus
        found = set()   # with shared rows (7.21) the big hexes' patches overlap
        for big in [focus] + hex_neighbors(focus):
            if self.hex_exists(k - 1, big):
                found.update(self.patch(k, big))
        sheet.grid_order = sorted(found, key=lambda h: (h[1], h[0]))
        sheet.grid_set = found
        sheet.focus_set = set(self.patch(k, focus)) & found
        sheet.focus_order = sorted(sheet.focus_set, key=lambda h: (h[1], h[0]))

    # ------------------------------------------------------------ scale numbers
    @property
    def top_scale(self):
        """The number of the biggest Scale: 0 when the base is the top, else -1, -2..."""
        return -self.base

    @property
    def bottom_scale(self):
        """The number of the smallest Scale."""
        return len(self.scales) - 1 - self.base

    def scale_of(self, k):
        """The Scale numbered k (0 is the base)."""
        return self.scales[k + self.base]

    def has_scale(self, k):
        return self.top_scale <= k <= self.bottom_scale

    def has_above(self):
        """Whether the Scale on screen has a Scale above it, whose big hexes its hexes
        take paint and tags from until they have their own."""
        return self.sheet.scale > self.top_scale

    def _larger_grid(self, k):
        """(hexes, set) of Scale k above the base: every big hex that holds a hex of
        the Scale below it, so the larger Scales cover the whole grid and grow with it."""
        got = self._larger.get(k)
        if got is None:
            below = self._grid_order if k == -1 else self._larger_grid(k + 1)[0]
            found = {b for h in below for b in self.owners(k + 1, h)}
            hexes = sorted(found, key=lambda h: (h[1], h[0]))
            got = self._larger[k] = (hexes, found)
        return got

    def _forget_scale_shapes(self):
        """The grid or the Scales changed: the larger Scales' hexes and every Scale's
        size and orientation are worked out again when next needed."""
        self._larger = {}
        self._frames = None

    def _frame(self, k):
        """(hex size, pointy) of Scale k, its hexes' size counted in base hexes. Every
        Scale has the same origin: small hex (q, r) of a One owner Scale sits where big
        hex (q / across, r / across) would, and a shared-rows Scale's centre hexes sit
        under the centres of their big hexes, which are turned 30 degrees (7.21)."""
        if self._frames is None:
            frames = {0: (1.0, self.grid.pointy)}
            for j in range(1, self.bottom_scale + 1):   # going down: smaller hexes
                size, pointy = frames[j - 1]
                sc = self.scale_of(j)
                if sc.fit == FIT_SHARED:
                    frames[j] = (size / (SQRT3 * shared_radius(sc.across)), not pointy)
                else:
                    frames[j] = (size / sc.across, pointy)
            for j in range(-1, self.top_scale - 1, -1):   # going up: bigger hexes
                size, pointy = frames[j + 1]
                sc = self.scale_of(j + 1)
                if sc.fit == FIT_SHARED:
                    frames[j] = (size * SQRT3 * shared_radius(sc.across), not pointy)
                else:
                    frames[j] = (size * sc.across, pointy)
            self._frames = frames
        return self._frames[k]

    def scale_pointy(self, k):
        """Whether Scale k's hexes are pointy-top: the base's are the grid's, and each
        shared-rows fit turns the Scale above it the other way (7.21)."""
        return self._frame(k)[1]

    @property
    def pointy(self):
        """The orientation of the hexes on screen, which draw, label and export with it."""
        return self._frame(self.sheet.scale)[1]

    def hex_size_of(self, k):
        """The size of Scale k's hexes, counted in base hexes."""
        return self._frame(k)[0]

    def hex_point(self, k, h):
        """Where the centre of hex h of Scale k lies, in base hexes from base hex (0, 0)."""
        size, pointy = self._frame(k)
        return hex_to_pixel(h[0], h[1], size, pointy)

    def fit_of(self, k):
        """How Scale k's hexes sit in the Scale above: FIT_ONE or FIT_SHARED."""
        return self.scale_of(k).fit

    def owners(self, k, h):
        """The big hexes, one Scale up, that hex h of Scale k belongs to: one, or with
        shared rows two on a big hex's edge and three at its corner (7.21). The first
        is the one its centre falls in."""
        sc = self.scale_of(k)
        if sc.fit == FIT_SHARED:
            return shared_owners(h, shared_radius(sc.across), self.scale_pointy(k))
        return (owner_hex(h, sc.across),)

    def owner(self, scale, h):
        """The first big hex, one Scale up, that small hex h of `scale` belongs to."""
        return self.owners(scale, h)[0]

    def owners_on_map(self, k, h):
        """The big hexes of hex h of Scale k that lie on the map (always at least the
        first): a hex on the map's edge may share a row with a big hex off it."""
        owners = self.owners(k, h)
        if len(owners) == 1:
            return owners
        return tuple(b for b in owners if self.hex_exists(k - 1, b)) or owners[:1]

    def patch(self, k, big):
        """The hexes of Scale k inside big hex `big` of the Scale above."""
        sc = self.scale_of(k)
        if sc.fit == FIT_SHARED:
            return shared_patch(big, shared_radius(sc.across), self.scale_pointy(k))
        return patch_hexes(big, sc.across)

    def centre_of(self, k, big):
        """The hex of Scale k at the centre of big hex `big` of the Scale above."""
        sc = self.scale_of(k)
        if sc.fit == FIT_SHARED:
            return shared_centre(big, shared_radius(sc.across), self.scale_pointy(k))
        return big[0] * sc.across, big[1] * sc.across

    def hex_exists(self, scale, h):
        """Whether hex h of a Scale lies on the map: in the grid, in a larger Scale's
        hexes, or (below the base) inside a big hex that does."""
        if scale < 0:
            return h in self._larger_grid(scale)[1]
        if scale == 0:
            return h in self._grid_set
        return any(self.hex_exists(scale - 1, b) for b in self.owners(scale, h))

    def small_hexes(self, scale, h, down_to=0):
        """The hexes of Scale `down_to` inside hex h of `scale` (a bigger Scale)."""
        hexes = [h]
        for k in range(scale + 1, down_to + 1):
            # dict.fromkeys drops the hexes two big hexes share (7.21), keeping the order
            hexes = list(dict.fromkeys(x for big in hexes for x in self.patch(k, big)))
        return hexes

    def centre_hex(self, scale, h, down_to=0):
        """The hex of Scale `down_to` at the centre of hex h of `scale` (a bigger Scale)."""
        for k in range(scale + 1, down_to + 1):
            h = self.centre_of(k, h)
        return h

    def shared_by(self, h):
        """The big hexes, one Scale up, that a hex on screen belongs to, when there are
        two or three of them on the map (shared rows, 7.21); else ()."""
        k = self.sheet.scale
        if not self.has_above() or self.fit_of(k) != FIT_SHARED:
            return ()
        owners = self.owners_on_map(k, h)
        return owners if len(owners) > 1 else ()

    def shared_note(self, h):
        """"Shared by 2 Kingdom hexes" for a shared hex on screen, else ""."""
        n = len(self.shared_by(h))
        return f"Shared by {n} {self.scale_name(self.sheet.scale - 1)} hexes" if n else ""

    def focus_hexes(self):
        """The hexes a view fits to: the whole Scale, or below the base the focus's own."""
        return self.grid_order if self.sheet.scale <= 0 else self.sheet.focus_order

    def context_hexes(self):
        """Below the base Scale, the hexes shown around the focus (drawn dimmer)."""
        sheet = self.sheet
        return sheet.grid_set - sheet.focus_set if sheet.scale > 0 else set()

    def _others_stale(self):
        """Something every sheet depends on changed: the inactive ones catch up when
        they are next shown."""
        for sheet in self.sheets.values():
            if sheet is not self.sheet:
                sheet.stale = True

    def show_sheet(self, key):
        """Put another sheet on screen. Not an undo step: it changes the view, not the
        map."""
        if key == self.sheet.key:
            return
        self.commit()
        self._activate(key)
        self._emit(Change(sheet=True))

    def level(self, lid):
        return next((lv for lv in self.levels if lv.id == lid), None)

    def level_index(self, lid):
        return next(i for i, lv in enumerate(self.levels) if lv.id == lid)

    def show_level(self, lid):
        """Put a Level on screen, at the Scale and place on screen now."""
        self.show_sheet(sheet_key(lid, self.sheet.scale, self.sheet.focus))

    # ------------------------------------------------------------ scales
    def scale_name(self, k=None):
        return self.scale_of(self.sheet.scale if k is None else k).name

    def can_dive(self, h):
        return self.sheet.scale < self.bottom_scale and h in self.grid_set

    def dive(self, h):
        """Show the next smaller Scale: below the base, centred on hex h; the base or a
        larger Scale is shown whole (the app fits the view to h's small hexes).
        Returns the new key or None."""
        if not self.can_dive(h):
            return None
        key = sheet_key(self.sheet.level, self.sheet.scale + 1, h)
        self.show_sheet(key)
        return key

    def scale_up(self):
        """Back up one Scale. Returns the big hex the view was in below the base, or
        None (at the top, or from a Scale shown whole)."""
        s = self.sheet
        if s.scale <= self.top_scale:
            return None
        k = s.scale - 1
        self.show_sheet(sheet_key(s.level, k, self.owner(k, s.focus) if k > 0 else None))
        return s.focus

    def sheet_key_for(self, layer, h):
        """The key of the sheet that shows hex h of a layer (centred on its big hex
        below the base)."""
        level, k = layer
        return sheet_key(level, k, self.owner(k, h) if k > 0 else None)

    def breadcrumb(self):
        """[(scale, focus)] from the top Scale down to the one on screen; focus is the
        big hex each Scale below the base is centred on (None for the Scales shown
        whole)."""
        s = self.sheet
        out = [(k, None) for k in range(self.top_scale, min(s.scale, 0) + 1)]
        chain, focus = [], s.focus
        for k in range(s.scale, 0, -1):
            chain.append((k, focus))
            focus = self.owner(k - 1, focus) if k > 1 else None
        return out + chain[::-1]

    def _layers_with_hexes(self, scales):
        return any(cells for (lid, scale), cells in self.layers.items() if scale in scales)

    @staticmethod
    def _size_for(across, fit):
        """A Scale's size for its fit: 2 to MAX_ACROSS, or odd from 3 for shared rows
        (TagError for an even one, which shared rows can't have)."""
        if fit not in FITS:
            raise TagError(f"Unknown fit {fit!r}.")
        across = max(2, min(MAX_ACROSS, int(across)))
        if fit == FIT_SHARED and odd_across(across) != across:
            raise TagError("With shared rows a big hex is a hexagon of small hexes with one "
                           "in the middle, so its size is odd: 3, 5, 7... up to "
                           f"{MAX_ACROSS}.")
        return across

    def add_scale(self, name, across=DEFAULT_ACROSS, fit=FIT_ONE):
        """Add a smaller Scale below the smallest, its hexes sitting in the Scale above
        by `fit` (7.21). Returns its number."""
        name = (name or "").strip() or "Scale"
        across = self._size_for(across, fit)
        with self._step(f"Add scale {name}", kind=EDIT_LEVELS):
            self._touch_state("scales")
            self.scales.append(Scale(name, across, fit=fit))
            self._forget_scale_shapes()
        self._emit(Change(levels=True))
        return self.bottom_scale

    def add_larger_scale(self, name, across=DEFAULT_ACROSS, fit=FIT_ONE):
        """Add a bigger Scale above the biggest (7.20): `across` of the old top Scale's
        hexes fit across one of its hexes, sitting in it by `fit` (7.21; both are kept
        on the old top Scale). No hex of any Scale moves. Hexes of the old top Scale
        with paint or tags keep both as their own, so they don't start following the
        new big hexes; blank ones do. Returns its number."""
        name = (name or "").strip() or "Scale"
        across = self._size_for(across, fit)
        with self._step(f"Add scale {name}", kind=EDIT_LEVELS):
            self._touch_state("scales")
            self._touch_state("base")
            top = self.top_scale
            for layer in [x for x in self.layers if x[1] == top]:
                for h, c in list(self.layers[layer].items()):
                    if (c.paint is not None or c.tags) and set(c.own) != {"paint", "tags"}:
                        self._writable_cell(h, layer).own = ["paint", "tags"]
            self.scales[0].across, self.scales[0].fit = across, fit
            self.scales.insert(0, Scale(name))
            self.base += 1
            self._scales_changed()
        self._emit(Change(levels=True, sheet=True))
        return self.top_scale

    def rename_scale(self, k, name):
        name = (name or "").strip()
        if not name or name == self.scale_of(k).name:
            return False
        with self._step("Rename scale", kind=EDIT_LEVELS):
            self._touch_state("scales")
            self.scale_of(k).name = name
        self._emit(Change(levels=True))
        return True

    def set_across(self, k, across, fit=None):
        """How many hexes of Scale k fit across one of the Scale above, and how they
        sit in it (`fit`, 7.21; None keeps it). Below the base, only while Scale k and
        the ones below it are empty (their hexes would land in other big hexes); at or
        above the base, only while the Scales above it are empty (their big hexes would
        cover other hexes)."""
        sc = self.scale_of(k)
        fit = sc.fit if fit is None else fit
        if k == self.top_scale:
            return False
        across = self._size_for(across, fit)
        if (across, fit) == (sc.across, sc.fit):
            return False
        name = sc.name
        if k > 0 and self._layers_with_hexes(range(k, self.bottom_scale + 1)):
            raise TagError(f"The {name} Scale (or one below it) already has hexes, which "
                           "would move to other big hexes. Erase them first.")
        if k <= 0 and self._layers_with_hexes(range(self.top_scale, k)):
            raise TagError(f"The Scale above {name} (or one above that) already has hexes, "
                           f"which would cover other {name} hexes. Erase them first.")
        with self._step("Change scale size", kind=EDIT_LEVELS):
            self._touch_state("scales")
            self.scale_of(k).across, self.scale_of(k).fit = across, fit
            self._scales_changed()
        self._emit(Change(levels=True, sheet=True))
        return True

    def remove_scale(self, end="bottom"):
        """Remove the smallest ("bottom") or the biggest ("top") Scale and its hexes on
        every Level (undoable). The base Scale stays: it holds the grid."""
        k = self.bottom_scale if end == "bottom" else self.top_scale
        if k == 0:
            raise TagError("The base Scale holds the map's grid; it stays.")
        with self._step(f"Remove scale {self.scale_of(k).name}", kind=EDIT_LEVELS):
            self._touch_state("scales")
            self._touch_state("base")
            for layer in [x for x in self.layers if x[1] == k]:
                for h in list(self.layers[layer]):
                    self._touch_cell(h, layer)
                self.layers[layer] = {}
            self._drop_paths(lambda layer: layer[1] == k)
            linked = self._drop_links(lambda end: end[0][1] == k)
            if k > 0:
                self.scales.pop()
            else:
                self.scales.pop(0)
                self.base -= 1
                self.scales[0].across, self.scales[0].fit = None, FIT_ONE   # the new top
            if k in self.player_view["scales"]:
                self._touch_state("player_view")
                kept = [s for s in self.player_view["scales"] if s != k]
                self.player_view["scales"] = kept or [self.top_scale]
            if any(t.scale == k for t in self.player_layer.tokens):
                self._touch_state("player_layer")
                self.player_layer.tokens = [t for t in self.player_layer.tokens if t.scale != k]
            self._scales_changed()
        self._invalidate_cells(linked)
        self._emit(Change(levels=True, sheet=True, cells=linked))
        return True

    def _scales_changed(self):
        """Scales were added, removed, resized or given another fit: drop the sheets
        off the base Scale (the base ones work out again what they take from above),
        and if the one on screen is gone, show the nearest Scale still there (below
        the base, its big hex one Scale up)."""
        s = self.sheet
        self._forget_scale_shapes()
        self.sheets = {key: sh for key, sh in self.sheets.items() if sh.scale == 0}
        for sh in self.sheets.values():
            sh.stale = True
        if s.scale == 0:
            self._activate(s.key)
            return
        if self.has_scale(s.scale):
            self._activate(s.key)   # worked out again with the new size
        elif s.scale > 0:
            k = s.scale - 1
            self._activate(sheet_key(s.level, k, self.owner(k, s.focus) if k > 0 else None))
        else:
            self._activate(sheet_key(s.level, self.top_scale))

    def step_level(self, delta):
        """Go up (-1) or down (+1) the stack. Returns the Level now on screen, or None
        at the top or bottom."""
        i = self.level_index(self.sheet.level) + delta
        if not 0 <= i < len(self.levels):
            return None
        self.show_level(self.levels[i].id)
        return self.levels[i]

    def add_level(self, name, index, above_images=False):
        """Insert a new, empty Level at `index` among the Levels (0 is the top) and show
        it. Returns its id. Image layers right above the Level now at `index` stay
        above the new one, unless `above_images` puts it over them (8.15): "Add below"
        puts a Level right under the one on screen."""
        name = (name or "").strip() or "Level"
        lid = new_level_id()
        index = max(0, min(len(self.levels), index))
        with self._step(f"Add level {name}", kind=EDIT_LEVELS):
            self._touch_state("levels")
            self.levels.insert(index, Level(lid, name))
            self.layers.setdefault((lid, 0), {})
            self._shift_images(lambda slot: slot > index or above_images and slot == index,
                               1)
        self._emit(Change(levels=True))
        self.show_level(lid)
        return lid

    def rename_level(self, lid, name):
        name = (name or "").strip()
        lv = self.level(lid)
        if not name or lv is None or name == lv.name:
            return False
        with self._step("Rename level", kind=EDIT_LEVELS):
            self._touch_state("levels")
            self.level(lid).name = name
        self._emit(Change(levels=True))
        return True

    def move_level(self, lid, delta):
        """Move a Level up (-1) or down (+1) the stack."""
        return self.move_level_to(lid, self.level_index(lid) + delta)

    def move_level_to(self, lid, index):
        """Move a Level to place `index` in the stack, top first (dragging it in the
        Layers list). The Surface moves like any other Level. One undo step."""
        i = self.level_index(lid)
        if not 0 <= index < len(self.levels) or index == i:
            return False
        with self._step("Move level", kind=EDIT_LEVELS):
            self._touch_state("levels")
            order = list(self.levels)
            order.insert(index, order.pop(i))
            self.levels = order
        self._emit(Change(levels=True))
        return True

    def delete_level(self, lid):
        """Delete a Level and its hexes (undoable). The Surface stays: it is the Level
        older versions of the app show. If the Level is on screen, the one below it
        (or above, at the bottom) comes on screen."""
        if lid == SURFACE:
            raise TagError("The Surface can't be deleted. Rename it if you like.")
        lv = self.level(lid)
        if lv is None:
            return False
        i = self.level_index(lid)
        shown = self.sheet.level == lid
        with self._step(f"Delete level {lv.name}", kind=EDIT_LEVELS):
            self._touch_state("levels")
            for layer in [k for k in self.layers if k[0] == lid]:
                for h in list(self.layers[layer]):
                    self._touch_cell(h, layer)
                self.layers[layer] = {}
            self.levels = [x for x in self.levels if x.id != lid]
            if lid in self.player_view["levels"]:
                self._touch_state("player_view")
                kept = [x for x in self.player_view["levels"] if x != lid]
                self.player_view["levels"] = kept or [self.levels[0].id]
            if any(t.level == lid for t in self.player_layer.tokens):
                self._touch_state("player_layer")
                self.player_layer.tokens = [t for t in self.player_layer.tokens if t.level != lid]
            if any(r.level == lid for r in self.field_rules):   # its own field rules (11.08)
                self._touch_state("field_rules")
                self.field_rules = [r for r in self.field_rules if r.level != lid]
            self._drop_paths(lambda layer: layer[0] == lid)
            self._shift_images(lambda slot: slot > i, -1)   # images keep their place
            if shown:
                other = self.levels[min(i, len(self.levels) - 1)].id
                self._activate(sheet_key(other, self.sheet.scale, self.sheet.focus))
            linked = self._drop_links(lambda end: end[0][0] == lid)
        for key in [k for k in self.sheets if k[0] == lid]:
            del self.sheets[key]
        self._invalidate_cells(linked)
        self._emit(Change(levels=True, sheet=shown, cells=linked))
        return True

    @contextmanager
    def on_sheet(self, key):
        """Read another sheet's worked-out values (fills, rule tags) without putting
        it on screen. Nothing may be edited meanwhile."""
        old = self.sheet
        self._activate(key)
        try:
            yield
        finally:
            self.sheet = old

    # ------------------------------------------------------------ the stack (7.16)
    def view_of(self, lid):
        """How Level `lid` shows in the stack (a LevelView; the defaults if unset)."""
        v = self.level_views.get(lid)
        if v is None:
            v = self.level_views[lid] = LevelView()
        return v

    def set_level_view(self, lid, shown=None, opacity=None, work_opacity=None):
        """Change a Level's eye or opacity (percent). Not an undo step and doesn't mark
        the map as changed: it changes the view, like choosing a palette. Returns
        whether anything changed."""
        v = self.view_of(lid)
        old = v.copy()
        if shown is not None:
            v.shown = bool(shown)
        if opacity is not None:
            v.opacity = max(0, min(100, int(opacity)))
        if work_opacity is not None:
            v.work_opacity = max(0, min(100, int(work_opacity)))
        if v == old:
            return False
        if shown:
            self._hidden_others = []   # an eye opened by hand: G starts afresh
        self._emit(Change(stack=True))
        return True

    def stack(self):
        """Every Level, bottom first, as (level id, opacity 0 to 1, or None when it
        isn't drawn): the working Level is drawn always, at its working opacity; another
        Level when its eye is open, at its own opacity (0% draws nothing). Levels not
        drawn still count for air looking down through them (7.17)."""
        out = []
        work = self.sheet.level
        for lv in reversed(self.levels):
            v = self.view_of(lv.id)
            if lv.id == work:
                out.append((lv.id, v.work_opacity / 100.0))
            else:
                out.append((lv.id, v.opacity / 100.0 if v.shown and v.opacity else None))
        return out

    def others_shown(self):
        """The other Levels whose eye is open, top first."""
        return [lv.id for lv in self.levels
                if lv.id != self.sheet.level and self.view_of(lv.id).shown]

    def toggle_other_levels(self):
        """G, "Show other Levels": hide every other Level that is shown, or bring back
        the ones the last press hid. If none were shown and none are waiting to come
        back, show the Level just below the working one (above it at the bottom), as
        Stage 6's ghost did. Returns (what, level ids): what is "hidden", "back",
        "next" or "alone" (the map has one Level)."""
        shown = self.others_shown()
        if shown:
            for lid in shown:
                self.view_of(lid).shown = False
            self._hidden_others = shown
            self._emit(Change(stack=True))
            return "hidden", shown
        back = [lid for lid in self._hidden_others
                if self.level(lid) is not None and lid != self.sheet.level]
        self._hidden_others = []
        if back:
            for lid in back:
                self.view_of(lid).shown = True
            self._emit(Change(stack=True))
            return "back", back
        i = self.level_index(self.sheet.level)
        for j in (i + 1, i - 1):
            if 0 <= j < len(self.levels):
                lid = self.levels[j].id
                self.view_of(lid).shown = True
                self._emit(Change(stack=True))
                return "next", [lid]
        return "alone", []

    def level_fills(self, lid):
        """{hex: plain color, AIR or VOID} for the hexes of Level `lid` that show a fill
        (a photo gives its average color) at the Scale and place on screen, for drawing
        it in the stack under or over the working Level."""
        out = {}
        with self.on_sheet(sheet_key(lid, self.sheet.scale, self.sheet.focus)):
            hexes = self.view_order if self.has_above() else set(self.cells) | set(self.auto)
            for h in hexes:
                f = self.effective_fill(h)
                if f is not None:
                    out[h] = f if is_special(f) else fill_color(f)
        return out

    # ------------------------------------------------------------ image layers (8.15)
    def image_layer(self, iid):
        return next((im for im in self.images if im.id == iid), None)

    def layer_rows(self):
        """The Layers list, top first: ("level", Level) and ("image", ImageLayer)."""
        return stack_rows(self.levels, self.images)

    def layer_ids(self):
        return [obj.id for _kind, obj in self.layer_rows()]

    def _shift_images(self, which, by):
        """Move the slot of every image layer whose slot passes `which` by `by` (a
        Level was added or deleted above it), noting them for undo."""
        for im in self.images:
            if which(im.slot):
                self._touch_state("images")
                im.slot = max(0, im.slot + by)

    def image_view(self, iid):
        """How image `iid` shows in the stack (an ImageView; the defaults if unset)."""
        v = self.image_views.get(iid)
        if v is None:
            v = self.image_views[iid] = ImageView()
        return v

    def set_image_view(self, iid, shown=None, opacity=None):
        """Change an image's eye or opacity (percent). Like a Level's (set_level_view),
        not an undo step and not a change to the map. Returns whether anything changed."""
        v = self.image_view(iid)
        old = v.copy()
        if shown is not None:
            v.shown = bool(shown)
        if opacity is not None:
            v.opacity = max(0, min(100, int(opacity)))
        if v == old:
            return False
        self._emit(Change(stack=True))
        return True

    def image_home(self, im):
        """The Scale an image was added on (the base, if that Scale is gone)."""
        return im.scale if self.has_scale(im.scale) else 0

    def image_on_scale(self, im):
        """Whether an image shows on the Scale on screen: on every Scale, or with "Show
        images on other Scales" off only on its own (8.16)."""
        return self.images_other_scales or self.image_home(im) == self.sheet.scale

    def image_stack(self):
        """The image layers drawn on the Scale on screen, bottom first, as (ImageLayer,
        opacity 0 to 1, below): `below` is how many Levels of the stack (Document.stack)
        are under it, so it draws over those and under the rest."""
        out = []
        n = len(self.levels)
        for kind, im in reversed(self.layer_rows()):
            if kind != "image" or not self.image_on_scale(im):
                continue
            v = self.image_view(im.id)
            if v.shown and v.opacity:
                out.append((im, v.opacity / 100.0, n - min(im.slot, n)))
        return out

    def image_refs(self):
        """The stored pictures the map's image layers use."""
        return {im.asset for im in self.images}

    def add_image(self, name, asset, data, pixels, place):
        """Add an image layer, `place` (x, y, width, height) in hexes, right under the
        Level on screen, so its paint draws over the picture and its empty hexes show
        it. Returns its id."""
        name = (name or "").strip() or "Image"
        self.image_data[asset] = data
        slot = self.level_index(self.sheet.level) + 1
        iid = new_image_id()
        with self._step(f"Add image {name}", kind=EDIT_LEVELS):
            self._touch_state("images")
            im = ImageLayer(iid, name, asset, pixels, *place, scale=self.sheet.scale,
                            slot=slot)
            at = next((i for i, x in enumerate(self.images) if x.slot == slot),
                      len(self.images))
            self.images.insert(at, im)
        self._emit(Change(images=True))
        return iid

    def rename_image(self, iid, name):
        name = (name or "").strip()
        im = self.image_layer(iid)
        if not name or im is None or name == im.name:
            return False
        with self._step("Rename image", kind=EDIT_LEVELS):
            self._touch_state("images")
            self.image_layer(iid).name = name
        self._emit(Change(images=True))
        return True

    def delete_image(self, iid):
        im = self.image_layer(iid)
        if im is None:
            return False
        with self._step(f"Delete image {im.name}", kind=EDIT_LEVELS):
            self._touch_state("images")
            self.images = [x for x in self.images if x.id != iid]
        self._emit(Change(images=True))
        return True

    def move_layer_to(self, row_id, index):
        """Move a Level or an image layer to place `index` of the Layers list, top first
        (dragging a row, 7.12). One undo step."""
        rows = self.layer_rows()
        ids = [obj.id for _kind, obj in rows]
        if row_id not in ids or not 0 <= index < len(rows):
            return False
        i = ids.index(row_id)
        if index == i:
            return False
        kind = rows[i][0]
        with self._step("Move level" if kind == "level" else "Move image", kind=EDIT_LEVELS):
            self._touch_state("levels")
            self._touch_state("images")
            rows.insert(index, rows.pop(i))
            levels, images = split_rows(rows)
            self.levels, self.images = levels, images
        self._emit(Change(levels=kind == "level", images=True))
        return True

    def move_layer(self, row_id, delta):
        """Move a Level or an image layer up (-1) or down (+1) the Layers list, one row:
        past an image or a Level alike."""
        ids = self.layer_ids()
        return row_id in ids and self.move_layer_to(row_id, ids.index(row_id) + delta)

    def set_image_place(self, iid, place, label="Place image", merge_key=None):
        """Put an image somewhere else: `place` is (x, y, width, height, rotation), in
        hexes and degrees (8.16). One undo step (`merge_key` joins steps, as the
        number boxes do while typing)."""
        im = self.image_layer(iid)
        if im is None:
            return False
        new = im.copy()
        new.set_place(*place)
        if new.place == im.place:
            return False
        with self._step(label, merge_key=merge_key, kind=EDIT_LEVELS):
            self._touch_state("images")
            self.image_layer(iid).set_place(*place)
        self._emit(Change(images=True))
        return True

    def set_image_crop(self, iid, crop, label=None):
        """Crop an image layer (11.10): (left, top, right, bottom), shares of the whole
        picture cut off each side in its own frame; images.NO_CROP uncrops it ("Reset
        crop"). The whole picture stays where it lies. One undo step; a locked image
        can't be cropped."""
        im = self.image_layer(iid)
        if im is None or im.locked:
            return False
        new = im.copy()
        new.set_crop(crop)
        if new.crop == im.crop:
            return False
        if label is None:
            label = "Crop image" if new.cropped else "Reset crop"
        with self._step(label, kind=EDIT_LEVELS):
            self._touch_state("images")
            self.image_layer(iid).set_crop(crop)
        self._emit(Change(images=True))
        return True

    def set_image_locked(self, iid, locked):
        """Lock an image so it can't be moved by accident (8.16), or unlock it."""
        im = self.image_layer(iid)
        if im is None or im.locked == bool(locked):
            return False
        with self._step("Lock image" if locked else "Unlock image", kind=EDIT_LEVELS):
            self._touch_state("images")
            self.image_layer(iid).locked = bool(locked)
        self._emit(Change(images=True))
        return True

    def all_layer_cells(self):
        """(layer key, hex, Cell) for every stored hex on every Level."""
        for layer, cells in self.layers.items():
            for h, c in cells.items():
                yield layer, h, c

    # ------------------------------------------------------------ links
    def links(self, h):
        """The links of a hex on the sheet on screen: [Link], outgoing, incoming and
        two-way ones."""
        cell = self.cells.get(h)
        return list(cell.links) if cell is not None else []

    def link_between(self, a, b):
        """The Link that hex a stores for its link with hex b (ends as ((level id,
        scale), hex)), or None."""
        c = self.layers.get(a[0], {}).get(a[1])
        return next((link for link in c.links if link.end == b), None) if c else None

    def add_link(self, a, b, one_way=False, marker=None, label="Make portal"):
        """Link hex a to hex b, on the same Level or another (7.18), at the same Scale.
        Each end is ((level id, scale), hex). Two-way, or with `one_way` from a to b.
        `marker` is (shape, color); by default a new one (new_link_marker). Returns
        False if the two hexes are linked already."""
        if a == b:
            raise TagError("A portal can't lead from a hex to itself.")
        if a[0][1] != b[0][1]:
            raise TagError("A portal joins hexes at the same Scale.")
        if self.level(a[0][0]) is None or self.level(b[0][0]) is None:
            raise TagError("That Level no longer exists.")
        if self.link_between(a, b) is not None or self.link_between(b, a) is not None:
            return False
        shape, color = marker or self.new_link_marker()
        link = Link(b, LINK_OUT if one_way else LINK_BOTH, shape, color)
        with self._step(label, kind=EDIT_DETAILS):
            self._writable_cell(a[1], a[0]).links.append(link)
            self._writable_cell(b[1], b[0]).links.append(link.mirrored(a))
        self._links_changed((a, b))
        return True

    def remove_link(self, a, b, label="Remove portal"):
        """Remove the link between hexes a and b from both of them, whichever way it goes."""
        with self._step(label, kind=EDIT_DETAILS):
            for x, y in ((a, b), (b, a)):
                if self.link_between(x, y) is None:
                    continue
                cell = self._writable_cell(x[1], x[0])
                cell.links = [link for link in cell.links if link.end != y]
                self._drop_if_empty(x[1], x[0])
        self._links_changed((a, b))

    def set_link_marker(self, a, b, shape, color):
        """Give the link between hexes a and b a new marker, on both of its ends."""
        with self._step("Portal marker", kind=EDIT_DETAILS):
            for x, y in ((a, b), (b, a)):
                old = self.link_between(x, y)
                if old is None:
                    continue
                cell = self._writable_cell(x[1], x[0])
                cell.links = [link.replace(shape=shape, color=color) if link.end == y else link
                              for link in cell.links]
        self._links_changed((a, b))

    def new_link_marker(self):
        """(shape, color) for a new link, from the default marker (`link_marker`, set by
        the app from the settings): with "random" on, a hue as far as can be from the
        hues of the links already on the map, so they stay easy to tell apart."""
        d = self.link_marker
        shape = d.get("shape") if d.get("shape") in MARKER_SHAPES else MARKER_DEFAULT["shape"]
        if not d.get("random", True):
            return shape, normalize_color(d.get("color")) or MARKER_DEFAULT["color"]
        used = {link.color for _layer, _h, c in self.all_layer_cells() for link in c.links
                if link.color}
        hues = [colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255.0 for i in (1, 3, 5)))[0]
                for c in used]
        start = self._random.random() / 36.0
        candidates = [(start + k / 36.0) % 1.0 for k in range(36)]
        if hues:
            def spread(hue):
                return min(min(abs(hue - x), 1.0 - abs(hue - x)) for x in hues)
            best = max(spread(hue) for hue in candidates)
            candidates = [hue for hue in candidates if spread(hue) >= best - 1e-9]
        r, g, b = colorsys.hsv_to_rgb(self._random.choice(candidates), 0.62, 0.95)
        return shape, "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))

    def set_link_hidden(self, a, b, hidden):
        """Hide or show the portal between hexes a and b for players, on both ends."""
        hidden = bool(hidden)
        cur = self.link_between(a, b)
        if cur is None or cur.hidden == hidden:
            return False
        with self._step("Hide portal from players" if hidden else "Show portal to players",
                        kind=EDIT_DETAILS):
            for x, y in ((a, b), (b, a)):
                old = self.link_between(x, y)
                if old is None:
                    continue
                cell = self._writable_cell(x[1], x[0])
                cell.links = [link.replace(hidden=hidden) if link.end == y else link
                              for link in cell.links]
        self._links_changed((a, b))
        return True

    def _links_changed(self, ends):
        here = {h for layer, h in ends if layer == self.sheet.layer}
        if here:
            self._cells_changed(here)

    def _drop_links(self, gone):
        """Take links whose far end is going away (gone(end) is True: its Level or Scale
        is being deleted) off the hexes that keep them, whichever way they go. Returns
        the hexes on screen that lost one."""
        here = set()
        for layer, h, c in list(self.all_layer_cells()):
            if c.links and any(gone(link.end) for link in c.links) and not gone((layer, h)):
                cell = self._writable_cell(h, layer)
                cell.links = [link for link in cell.links if not gone(link.end)]
                self._drop_if_empty(h, layer)
                if layer == self.sheet.layer:
                    here.add(h)
        return here

    # ------------------------------------------------------------ listeners
    def _emit(self, change):
        self._vis_cache.clear()
        self._update_auto(change)
        for fn in list(self.listeners):
            fn(change)

    def _swatch_signature(self):
        """What the swatches give their hexes: tags and icons."""
        return tuple((key, tuple(sw.tags), [i.to_dict() for i in sw.icons])
                     for key, sw in self.swatches_by_link().items() if sw.tags or sw.icons)

    def _icon_tag_signature(self):
        """What the palette icons give their hexes: tags (8.10)."""
        return tuple((icon.id, tuple(icon.carried_tags)) for pal in self.all_icon_palettes()
                     for icon in pal.icons if icon.carried_tags)

    def _update_auto(self, change):
        """Bring rule tags up to date before the UI hears about a change; the hexes whose
        rule tags changed join change.cells, so they are redrawn too."""
        eng = self.rule_engine
        force = change.reset
        if change.icon_palettes or change.reset:
            self._icon_index = None
            sig = self._icon_tag_signature()
            if sig != self._icon_sig:
                # A palette icon's tags changed: every hex with that icon changes, so
                # everything that reads tags is worked out again (as for swatches).
                self._icon_sig = sig
                self._invalidate_tags()
                change.tags = force = True
        if change.paths or change.reset:
            sig = tuple((st.id, tuple(st.tags)) for pal in self.route_palettes
                        for st in pal.styles if st.tags)
            if sig != self._path_sig:
                # A path style's tags changed (9.14): every hex its paths touch changes.
                self._path_sig = sig
                self._invalidate_tags()
                change.tags = force = True
        if change.palettes or change.reset:
            self._swatch_index = None
            names = tuple((key, sw.name) for key, sw in self.swatches_by_link().items())
            if names != self._swatch_names:
                # A swatch was renamed (or one came or went): {swatch} names (10.05)
                # follow it, here and on the other sheets when they are next shown.
                self._swatch_names = names
                self._names = {}
                self._others_stale()
            sig = self._swatch_signature()
            if sig != self._swatch_sig:
                # A swatch's tags or icons changed: every hex painted with it changes.
                # Rare, so everything that reads tags is worked out again.
                self._swatch_sig = sig
                self._invalidate_tags()
                change.tags = force = True
        if change.tags or change.rules or change.grid:
            self._others_stale()   # the other Levels catch up when they are shown
        left = set()
        if change.grid:
            eng.grid_changed()
            left = {h for h in self.auto if h not in self.grid_set}
            for h in left:
                del self.auto[h]
        if force or (change.grid and (left or not change.cells)):
            moved = eng.refresh(force=True) | left
        elif change.tags or change.grid or change.rules:
            moved = eng.refresh()
            if change.cells:
                moved |= eng.changed_cells(change.cells)
        elif change.cells:
            moved = eng.changed_cells(change.cells)
        else:
            return
        if moved:
            self._invalidate_cells(moved)
            change.cells |= moved

    # ------------------------------------------------------------ dirty state
    @property
    def dirty(self):
        return self._untracked_dirty or self.history.top_id() != self._saved_id

    def mark_saved(self):
        self.history.seal()
        self._saved_id = self.history.top_id()
        self._untracked_dirty = False
        self._emit(Change(history=True))

    # ------------------------------------------------------------ caches
    def _invalidate_tags(self):
        self._vis_cache.clear()
        self._children = None
        self._rule_groups = {}
        self._lineage = {}
        self._elevations = {}
        self._obstructions = {}
        self._forget_path_index()
        self._color_src = {}
        self._icon_src = {}
        self._prio_index = None
        self._fill_cache = {}
        self._icon_cache = {}
        self._names = {}
        self._template = None
        self._tree_index = None
        self.movement_cache.clear()
        self._others_stale()

    def _invalidate_cells(self, hexes):
        self._vis_cache.clear()
        for h in hexes:
            self._fill_cache.pop(h, None)
            self._icon_cache.pop(h, None)
            self._names.pop(h, None)
        self.movement_cache.forget(hexes)

    def _rebuild_grid(self):
        self._grid_order = self.grid.hexes()
        self._grid_set = set(self._grid_order)
        self._forget_scale_shapes()   # the larger Scales grow with the grid
        if self.sheet.scale != 0:
            self._build_sheet_grid(self.sheet)
            self.sheet.rule_engine.grid_changed()

    def _fix_parents(self):
        """Make tags with a missing parent top-level, and break any parent cycles."""
        for t in self.tags.values():
            if t.parent is not None and t.parent not in self.tags:
                t.parent = None
        for t in self.tags.values():
            seen, p = {t.id}, t.parent
            while p is not None:
                if p in seen:
                    t.parent = None
                    break
                seen.add(p)
                p = self.tags[p].parent

    # ------------------------------------------------------------ tag tree
    def children(self, parent_id=None):
        if self._children is None:
            groups = {}
            for t in self.tags.values():
                groups.setdefault(t.parent, []).append(t)
            self._children = {
                pid: [t.id for t in sorted(ts, key=lambda t: (t.position, t.name.casefold()))]
                for pid, ts in groups.items()}
        return self._children.get(parent_id, [])

    def tag_elevation(self, tid):
        """A tag's elevation (7.23): its own while its switch is on, else the nearest
        ancestor's that has one with its switch on (as movement does); None for none."""
        got = self._elevations.get(tid, MISSING)
        if got is MISSING:
            got = next((self.tags[t].elevation for t in self.lineage(tid)
                        if self.tags[t].advanced and self.tags[t].elevation is not None), None)
            self._elevations[tid] = got
        return got

    def tag_obstructed(self, tid):
        """A tag's Obstructed View? (9.10), True or False, found as its elevation is;
        None for none."""
        got = self._obstructions.get(tid, MISSING)
        if got is MISSING:
            got = next((self.tags[t].obstructed for t in self.lineage(tid)
                        if self.tags[t].advanced and self.tags[t].obstructed is not None), None)
            self._obstructions[tid] = got
        return got

    def tag_is_quiet(self, tid):
        """Whether nothing on the map shows or uses the tag (10.03): with the Advanced
        switch on, neither it nor an ancestor gives a look (a color, photo or icon), an
        Elevation, an Obstructed View? or a movement cost or impassable. Its hexes are
        still found by Find's tag filter, the hover window and Hex details."""
        if tid not in self.tags:
            return False
        from .movement import tag_movement   # movement.py needs no model: imported here
        cost, impassable = tag_movement(self, tid)
        return (self.fill_source(tid) is None and self.icon_source(tid) is None
                and self.tag_elevation(tid) is None and self.tag_obstructed(tid) is None
                and cost is None and not impassable)

    def tag_terrain(self, tid):
        """The standard fields a tag gives hexes a value for (F_ELEVATION, F_OBSTRUCTED)."""
        if tid not in self.tags:
            return frozenset()
        return frozenset(f for f, v in ((F_ELEVATION, self.tag_elevation(tid)),
                                        (F_OBSTRUCTED, self.tag_obstructed(tid)))
                         if v is not None)

    def tags_elevation(self, h):
        """(elevation, tag id) a hex has from its tags (7.23): the highest of its tags'
        (by hand or from the big hex, from its color, kept, and from rules), with the
        tag it comes from; (None, None) when none has one."""
        best, src = None, None
        for t in self.all_tags(h):
            e = self.tag_elevation(t) if t in self.tags else None
            if e is not None and (best is None or e > best):
                best, src = e, t
        return best, src

    def tags_obstructed(self, h):
        """(Obstructed View?, tag id) a hex has from its tags (9.10): Yes when any of
        them says Yes, else No when any says No; (None, None) when none says."""
        got = (None, None)
        for t in self.all_tags(h):
            o = self.tag_obstructed(t) if t in self.tags else None
            if o:
                return True, t
            if o is not None and got[0] is None:
                got = (False, t)
        return got

    def own_value(self, h, fid):
        """A hex's own value for a standard field (9.10), which beats its tags', or None."""
        cell = self.cells.get(h)
        if cell is None or not cell.fields:
            return None
        return clean_standard(fid, cell.fields.get(fid))

    def elevation(self, h):
        """A hex's elevation on screen: its own (9.10), else its tags' (`tags_elevation`),
        or None when it has none. Everything that uses elevation reads it here (fog of
        war will too)."""
        own = self.own_value(h, F_ELEVATION)
        return own if own is not None else self.tags_elevation(h)[0]

    def obstructed(self, h):
        """A hex's Obstructed View? (9.10): its own, else its tags' (`tags_obstructed`);
        None when it has none, which counts as No. The fog of war will read it here."""
        own = self.own_value(h, F_OBSTRUCTED)
        return own if own is not None else self.tags_obstructed(h)[0]

    def standard_fields(self, h):
        """[(FieldDef, value, own)] for hex h's standard fields (9.10): both when its
        tags give either a value or it has one of its own, else []. `value` is the one
        that counts (None: none), `own` whether it is the hex's own."""
        tags = (self.tags_elevation(h)[0], self.tags_obstructed(h)[0])
        owns = (self.own_value(h, F_ELEVATION), self.own_value(h, F_OBSTRUCTED))
        if all(v is None for v in tags + owns):
            return []
        return [(f, own if own is not None else t, own is not None)
                for f, t, own in zip(STANDARD_FIELDS, tags, owns)]

    def lineage(self, tid):
        """The tag followed by its ancestors, nearest first."""
        got = self._lineage.get(tid)
        if got is None:
            out, t = [], tid
            while t is not None and t in self.tags:
                out.append(t)
                t = self.tags[t].parent
            got = self._lineage[tid] = tuple(out)
        return got

    def ancestors(self, tid):
        return self.lineage(tid)[1:]

    def descendants(self, tid):
        out, stack = set(), list(self.children(tid))
        while stack:
            t = stack.pop()
            out.add(t)
            stack.extend(self.children(t))
        return out

    def walk(self, parent_id=None):
        """All tag ids in tree order (parents before children)."""
        out = []
        for t in self.children(parent_id):
            out.append(t)
            out.extend(self.walk(t))
        return out

    def path(self, tid):
        return PATH_SEP.join(self.tags[t].name for t in reversed(self.lineage(tid)))

    def is_in_map(self, tid):
        t = self.tags.get(tid)
        return t is not None and (t.scope == SCOPE_MAP or tid in self.in_map)

    def is_library_tag(self, tid):
        t = self.tags[tid]
        return t.scope == SCOPE_LIBRARY and t.in_library

    def all_tags(self, h):
        """The tags hex h has: assigned by hand (or, below the top Scale, taken from its
        big hex), then from the swatch its paint came from, then from its icons (8.10),
        then from paths (9.12), then kept from rules, then added by rules. Every visual,
        search, field, name and cost reads this."""
        cell = self.cells.get(h)
        auto = self.auto.get(h, ())
        hand = self.hand_tags(h)
        color = self.color_tags(h)
        icon = self.icon_tags(h)
        path = self.path_tags(h)
        keep = cell.keep if cell is not None else ()
        if not hand and not keep and not color and not icon and not path:
            return auto
        if not auto and not keep and not color and not icon and not path:
            return hand
        out = list(hand)
        out += [t for t in color if t not in out]
        out += [t for t in icon if t not in out]
        out += [t for t in path if t not in out]
        out += [t for t in keep if t not in out]
        out += [t for t in auto if t not in out]
        return out

    def hand_tags(self, h):
        """A hex's own tags, or below the top Scale its big hex's while it has none."""
        cell = self.cells.get(h)
        if cell is not None and (cell.tags or "tags" in cell.own) or not self.has_above():
            return cell.tags if cell is not None else ()
        return self._inherited(h).tags

    def _inherited(self, h):
        """What a hex on screen takes from the Scales above (an Inherit): the tags of
        the nearest big hex (going up) that has tags of its own, and the paint (and the
        swatch it came from) of the nearest that has paint of its own. A shared hex
        (7.21) takes the tags all its big hexes show, and their paints as parts. Worked
        out once per sheet."""
        got = self.sheet.inherit.get(h)
        if got is None:
            got = self.sheet.inherit[h] = self._from_above(self.sheet.level,
                                                           self.sheet.scale, h)
        return got

    def _from_above(self, level, k, h):
        """What hex h of Scale k (on the sheet's Level) takes from the Scale above.
        With one big hex, that big hex's look (the part of it h sits in, if it is a
        split shared hex itself). With two or three (shared rows), the tags they all
        show; their paints, if they differ, as parts, one per big hex, and then the
        tags all those paints' swatches give."""
        if k <= self.top_scale:
            return NO_INHERIT
        owners = self.owners_on_map(k, h)
        looks = [self._part_at(self._look(level, k - 1, b), k, h) for b in owners]
        first = looks[0]
        if len(looks) == 1:
            return first
        tags = tuple(t for t in first.tags if all(t in x.tags for x in looks[1:]))
        if all((x.paint, x.link) == (first.paint, first.link) for x in looks[1:]):
            return Inherit(tags, first.paint, first.link, None, None)
        parts = tuple((k - 1, b, x.paint, x.link) for b, x in zip(owners, looks))
        given = [set(self.swatch_tags(x.link)) for x in looks[1:]]
        ctags = tuple(t for t in self.swatch_tags(first.link) if all(t in g for g in given))
        # One paint stands for the hex where one color is wanted (other Levels in the
        # stack, the Link dialog's map, Find...): the first big hex's that has any.
        main = next((x for x in looks if x.paint is not None), first)
        return Inherit(tags, main.paint, main.link, parts, ctags)

    def _look(self, level, k, b):
        """The tags and paint hex b of Scale k shows to the hexes inside it: its own,
        else what it takes from above. Kept on the sheet while it is on screen."""
        memo = self.sheet.looks_above
        got = memo.get((k, b))
        if got is None:
            c = self.layers.get((level, k), {}).get(b)
            tagged = c is not None and bool(c.tags or "tags" in c.own)
            painted = c is not None and (c.paint is not None or "paint" in c.own)
            if tagged and painted:
                got = Inherit(tuple(c.tags), c.paint, c.swatch, None, None)
            else:
                up = self._from_above(level, k, b)
                if painted:
                    up = Inherit(up.tags, c.paint, c.swatch, None, None)
                got = up._replace(tags=tuple(c.tags)) if tagged else up
            memo[(k, b)] = got
        return got

    def _part_at(self, look, k, h):
        """A big hex's look as hex h of Scale k (inside it) sees it: a split shared
        hex gives the part of the big hex h's centre lies in, the nearest one."""
        if not look.parts:
            return look
        x, y = self.hex_point(k, h)

        def away(part):
            px, py = self.hex_point(part[0], part[1])
            return (px - x) ** 2 + (py - y) ** 2
        _scale, _big, paint, link = min(look.parts, key=away)
        return Inherit(look.tags, paint, link, None, None)

    def wedges(self, h):
        """For a shared hex (7.21) that shows its big hexes' paints and they differ:
        [(centre, paint)] for each big hex, centre being the hex of this Scale at the
        big hex's centre (so its shape can be drawn) and paint its paint or None. Else
        None: the hex has paint of its own, or shows one paint."""
        if not self.has_above() or self.fit_of(self.sheet.scale) != FIT_SHARED:
            return None
        cell = self.cells.get(h)
        if cell is not None and (cell.paint is not None or "paint" in cell.own):
            return None
        parts = self._inherited(h).parts
        if not parts:
            return None
        k = self.sheet.scale
        return [(self.centre_of(k, big), paint) for _scale, big, paint, _link in parts]

    def wedge_shapes(self, h):
        """[(piece, paint)] for a shared hex drawn split (see wedges), each piece a
        polygon [(x, y)] about the hex's centre at hex size 1, in the orientation on
        screen; None when the hex isn't split."""
        parts = self.wedges(h)
        if not parts:
            return None
        pointy = self.pointy
        radius = shared_radius(self.scale_of(self.sheet.scale).across)
        hx, hy = hex_to_pixel(h[0], h[1], 1.0, pointy)
        offsets = []
        for (q, r), _paint in parts:
            x, y = hex_to_pixel(q, r, 1.0, pointy)
            offsets.append((x - hx, y - hy))
        return list(zip(wedge_shapes(offsets, radius, pointy), [p for _c, p in parts]))

    def own_paint(self, h):
        """(paint, source) a hex shows when no tag colors it: its own ("paint"), or
        below the top Scale its big hex's ("inherited"), or (None, None)."""
        cell = self.cells.get(h)
        if cell is not None and (cell.paint is not None or "paint" in cell.own):
            return cell.paint, ("paint" if cell.paint is not None else None)
        if self.has_above():
            paint = self._inherited(h).paint
            return paint, ("inherited" if paint is not None else None)
        return None, None

    def color_link(self, h):
        """The swatch (palette id, swatch id) the paint a hex shows came from: its own
        paint's, or below the top Scale the big hex's paint's. None for no paint or a
        custom color."""
        cell = self.cells.get(h)
        if cell is not None and (cell.paint is not None or "paint" in cell.own):
            return cell.swatch
        if self.has_above():
            return self._inherited(h).link
        return None

    def swatches_by_link(self):
        """{(palette id, swatch id): Swatch} for every palette, built once per palette
        change."""
        if self._swatch_index is None:
            # The built-in swatches taken out (9.09) first: hexes painted with them keep
            # their tags; a palette's own swatches win.
            self._swatch_index = retired_swatches()
            self._swatch_index.update({(p.id, sw.id): sw for p in self.all_palettes()
                                       for sw in p.swatches})
        return self._swatch_index

    def swatch_tags(self, link):
        """The tags a swatch gives the hexes painted with it (existing tags only). A
        missing swatch or palette gives none."""
        sw = self.swatches_by_link().get(link) if link else None
        if sw is None or not sw.tags:
            return ()
        return tuple(t for t in sw.tags if t in self.tags)

    def swatch_label(self, link):
        """A swatch for people: "deep water (Terrain / biomes)", or its color code."""
        sw = self.swatches_by_link().get(link) if link else None
        if sw is None:
            return "a missing swatch"
        pal = self.palette(link[0])
        return f"{sw.label()} ({pal.name})" if pal is not None else sw.label()

    def color_icons(self, h):
        """The icon layers (bottom first) hex h shows from the swatch its own paint came
        from; the hexes share the swatch's list. A small hex that only shows its big
        hex's paint doesn't repeat them (that would be 25 copies at Region)."""
        cell = self.cells.get(h)
        if cell is None or cell.swatch is None or cell.paint is None:
            return ()
        sw = self.swatches_by_link().get(cell.swatch)
        return tuple(sw.icons) if sw is not None else ()

    def inherited_icons(self, h):
        """[(icon, source, tag id or None)] the icons hex h gets from its tags and swatch,
        bottom first (11.15): its tags' pattern ("tag"), its color's icons ("color"), its
        tag icon ("tag"); those taken off it (11.16) included. A route style's tags give
        their icons as any tag does."""
        pattern, ptag = self.tag_pattern_info(h)
        out = [(pattern, "tag", ptag)] if pattern is not None else []
        out += [(i, "color", None) for i in self.color_icons(h)]
        tag_icon, tag = self.tag_icon_info(h)
        if tag_icon is not None:
            out.append((tag_icon, "tag", tag))
        return out

    def icon_hidden(self, h, icon):
        """Whether inherited icon `icon` was taken off hex h (11.16)."""
        cell = self.cells.get(h)
        return cell is not None and icon.id in cell.hidden_icons

    def shown_icons(self, h):
        """[(icon, source)] a hex shows, bottom first: the icons it inherits (its tags'
        pattern and its color's icons, then its tag icon; `inherited_icons`) but those
        taken off it, then its own layers ("own")."""
        cell = self.cells.get(h)
        hidden = cell.hidden_icons if cell is not None else ()
        out = [(i, src) for i, src, _t in self.inherited_icons(h) if i.id not in hidden]
        if cell is not None:
            out += [(i, "own") for i in cell.icons]
        return out

    def hide_inherited_icon(self, h, iid, hidden=True):
        """Take an inherited icon off hex h only, or bring it back (11.16: Hex details and
        the icon editor), as one undo step. Returns True if it changed."""
        cell = self.cells.get(h)
        if hidden == (cell is not None and iid in cell.hidden_icons):
            return False
        with self._step("Take icon off this hex" if hidden else "Bring icon back",
                        kind=EDIT_ICONS):
            cell = self._writable_cell(h)
            if hidden:
                cell.hidden_icons = cell.hidden_icons + [iid]
            else:
                cell.hidden_icons = [i for i in cell.hidden_icons if i != iid]
            self._drop_if_empty(h)
        self._cells_changed({h})
        return True

    def _bring_back_icons(self, h, ids=None):
        """Inherited icons taken off hex h come back: those in `ids`, or all (11.16)."""
        cell = self.cells.get(h)
        if cell is None or not cell.hidden_icons:
            return False
        keep = [i for i in cell.hidden_icons if ids is not None and i not in ids]
        if keep == cell.hidden_icons:
            return False
        self._writable_cell(h).hidden_icons = keep
        return True

    def color_tags(self, h):
        """The tags hex h has from the swatch its paint came from, without any blocked
        on it. A shared hex showing its big hexes' different paints (7.21) has the
        tags all their swatches give."""
        cell = self.cells.get(h)
        own = cell is not None and (cell.paint is not None or "paint" in cell.own)
        split = None if own or not self.has_above() else self._inherited(h).ctags
        tags = split if split is not None else self.swatch_tags(self.color_link(h))
        if tags:
            if cell is not None and cell.block:
                tags = tuple(t for t in tags if t not in cell.block)
        return tags

    def palette_icon_tags(self, iid):
        """The tags a palette icon gives the hexes with icons linked to it (existing tags
        only). A missing palette icon gives none: the hex keeps the icon, without tags."""
        icon = self.palette_icon(iid) if iid else None
        if icon is None:
            return ()
        return self.carried_tags(icon)

    def carried_tags(self, icon):
        """The library's tags an icon carries (8.10): those that exist. A landmark's tag
        (13.02) that isn't there by its id is found by its path, "landmark" > its name,
        so a library that had its own landmark tags before the starter ones came uses
        those."""
        out = []
        for t in icon.carried_tags:
            if t not in self.tags and t in LANDMARK_TAGS:
                t = self._landmark_tag(LANDMARK_TAGS[t])
            if t in self.tags and t not in out:
                out.append(t)
        return tuple(out)

    def _landmark_tag(self, name):
        """The id of the tag "landmark" > name here (case ignored), or None."""
        roots = [t for t in self.tags.values() if t.parent is None
                 and t.name.lower() == LANDMARK]
        roots.sort(key=lambda t: t.id != LANDMARK_TAG)   # the starter one first
        for root in roots:
            for t in self.tags.values():
                if t.parent == root.id and t.name.lower() == name.lower():
                    return t.id
        return None

    def icon_tags(self, h):
        """The tags hex h has from its own icons' palette icons (8.10), without any
        blocked on it. A small hex doesn't take them from its big hex's icons: icons
        aren't inherited (S6-22), and an icon marks one spot, not every small hex."""
        cell = self.cells.get(h)
        if cell is None or not cell.icons:
            return ()
        out = []
        for icon in cell.icons:
            for t in self.palette_icon_tags(icon.link):
                if t not in out and t not in cell.block:
                    out.append(t)
        return tuple(out)

    def icon_tag_sources(self, h, tid):
        """The palette icons (bottom first) that give hex h the tag tid."""
        cell = self.cells.get(h)
        out = []
        for icon in cell.icons if cell is not None else ():
            if tid in self.palette_icon_tags(icon.link):
                out.append(self.palette_icon(icon.link))
        return out

    def palette_icon_label(self, iid):
        """A palette icon for people: "Star (Shapes)"."""
        icon, pal = self.palette_icon(iid), self.palette_of_icon(iid)
        if icon is None:
            return "a missing icon"
        return f"{icon.name or icon.label()} ({pal.name})"

    def effective_tags(self, cell, h=None):
        """Assigned tags plus all their ancestors. With h, rule tags count too."""
        out = set()
        for tid in (self.all_tags(h) if h is not None else cell.tags):
            if tid in self.tags:
                out.update(self.lineage(tid))
        return out

    def tag_state(self, h, tid):
        """How a hex has a tag: "hand", "kept", "inherited" (from the big hex), "color"
        (from its paint's swatch), "icon" (from an icon on it, 8.10), "path" (from a path,
        9.12), "auto", "blocked" (a rule, its color, an icon or a path would add it but it
        is blocked here) or None."""
        cell = self.cells.get(h)
        if cell is not None and tid in cell.tags:
            return "hand"
        if cell is not None and tid in cell.keep:
            return "kept"
        if self.has_above() and tid in self.hand_tags(h):
            return "inherited"
        if tid in self.color_tags(h):
            return "color"
        if tid in self.icon_tags(h):
            return "icon"
        if tid in self.path_tags(h):
            return "path"
        if tid in self.auto.get(h, ()):
            return "auto"
        if cell is not None and tid in cell.block:
            return "blocked"
        return None

    def _tagged_hexes(self):
        """(hex, tags) for every hex with tags, rule tags included (and below the top
        Scale, the tags hexes take from their big hexes)."""
        if self.has_above():
            for h in self.view_order:
                tags = self.all_tags(h)
                if tags:
                    yield h, tags
            return
        seen = set()
        for h in self.cells:
            seen.add(h)
            yield h, self.all_tags(h)
        for h, tags in self.auto.items():
            if h not in seen:
                seen.add(h)
                yield h, self.all_tags(h) if h in self._paths_here() else tags
        for h in self._paths_here():   # hexes whose only tags come from paths (9.12)
            if h not in seen and h in self.grid_set:
                tags = self.all_tags(h)
                if tags:
                    yield h, tags

    def tag_usage(self, tid):
        """Number of hexes that have this tag or one of its descendants: on the Level
        on screen (rule tags included), and by hand or kept on every other Level."""
        group = {tid} | self.descendants(tid)
        here = sum(1 for _h, tags in self._tagged_hexes() if any(t in group for t in tags))
        return here + sum(1 for layer, _h, c in self.all_layer_cells()
                          if layer != self.sheet.layer
                          and any(t in group for t in c.tags + c.keep))

    def tag_use_counts(self):
        counts = {}
        for _h, tags in self._tagged_hexes():
            seen = set()
            for tid in tags:
                if tid in self.tags:
                    seen.update(self.lineage(tid))
            for t in seen:
                counts[t] = counts.get(t, 0) + 1
        return counts

    def valid_parents(self, tid, scope=None, in_library=True):
        """Tags that could become the parent of `tid` (None means a new tag)."""
        blocked = set()
        if tid is not None:
            blocked = {tid} | self.descendants(tid)
            scope, in_library = self.tags[tid].scope, self.tags[tid].in_library
        out = []
        for t in self.walk():
            if t in blocked:
                continue
            if scope == SCOPE_LIBRARY and in_library and not self.is_library_tag(t):
                continue  # library tags may only sit under library tags
            out.append(t)
        return out

    # ------------------------------------------------------------ visuals
    def fill_source(self, tid):
        """(tag id that supplies the base fill, fill) for a tag, or None. A tag's own
        photo beats its own color. Only tags with their advanced switch on supply one."""
        if tid not in self._color_src:
            found = None
            for t in self.lineage(tid):
                tag = self.tags[t]
                if tag.advanced and (tag.photo is not None or tag.color):
                    found = (t, tag.photo or tag.color)
                    break
            self._color_src[tid] = found
        return self._color_src[tid]

    def priority_rank(self, tid):
        if self._prio_index is None:
            self._prio_index = {t: i for i, t in enumerate(self.priority)}
        return self._prio_index.get(tid, len(self.priority))

    def fill_info(self, h):
        """(fill or None, source) for a hex. The fill is a color or a PhotoFill; the
        source is a tag id, "paint" or None.

        Hand paint (or, below the top Scale, the big hex's paint) wins. A hex with
        none shows a tag's look, chosen by the priority of the tag that supplies it
        (the tag itself or the ancestor it inherits from).
        """
        got = self._fill_cache.get(h)
        if got is None:
            cell = self.cells.get(h)
            got = (None, None)
            paint, src = self.own_paint(h)
            if paint is not None:
                got = (paint, src)
            elif cell is not None or h in self.auto or self.has_above():
                best = None
                for tid in self.all_tags(h):
                    if tid not in self.tags:
                        continue
                    src = self.fill_source(tid)
                    if src is not None:
                        rank = self.priority_rank(src[0])
                        if best is None or rank < best[0]:
                            best = (rank, src)
                if best is not None:
                    got = (best[1][1], best[1][0])
            self._fill_cache[h] = got
        return got

    def effective_fill(self, h):
        return self.fill_info(h)[0]

    def source_label(self, src, h=None):
        """Where a hex's fill comes from, for people: "hand paint", "from forest"...
        With hex h, a shared hex (7.21) says its fill is from its big hexes."""
        if src == "paint":
            return "hand paint"
        if src == "inherited":
            many = "es" if h is not None and self.shared_by(h) else ""
            return f"from its {self.scale_name(self.sheet.scale - 1)} hex{many}"
        return f"from {self.tags[src].name}" if src in self.tags else ""

    def icon_source(self, tid, pattern=None):
        """(tag id that supplies the icon, Icon) for a tag, or None: the nearest of it
        and its ancestors with an icon (Advanced on). With `pattern` True only pattern
        icons count, with False only the others (11.15: a hex shows one of each)."""
        key = (tid, pattern)
        if key not in self._icon_src:
            found = None
            for t in self.lineage(tid):
                tag = self.tags[t]
                if (tag.advanced and tag.icon is not None
                        and (pattern is None or (tag.icon.shape == PATTERN) == pattern)):
                    found = (t, tag.icon)
                    break
            self._icon_src[key] = found
        return self._icon_src[key]

    def _tag_icons(self, h):
        """((icon, tag), (pattern icon, tag)) a hex shows from its tags, (None, None)
        for none. Each is chosen like the fill: by the priority of the tag that supplies
        it, separately from the color, so a city icon can sit on a forest-colored hex;
        and a pattern and another icon apart, so neither hides the other (11.15)."""
        got = self._icon_cache.get(h)
        if got is None:
            best = [None, None]
            if h in self.cells or h in self.auto or self.has_above():
                for tid in self.all_tags(h):
                    if tid not in self.tags:
                        continue
                    for kind in (0, 1):
                        src = self.icon_source(tid, bool(kind))
                        if src is not None:
                            rank = self.priority_rank(src[0])
                            if best[kind] is None or rank < best[kind][0]:
                                best[kind] = (rank, src)
            got = tuple((b[1][1], b[1][0]) if b is not None else (None, None) for b in best)
            self._icon_cache[h] = got
        return got

    def tag_icon_info(self, h):
        """(Icon or None, supplying tag): the hex's icon from its tags, not a pattern."""
        return self._tag_icons(h)[0]

    def tag_pattern_info(self, h):
        """(pattern Icon or None, supplying tag): the pattern from the hex's tags, drawn
        under its other icons (11.15)."""
        return self._tag_icons(h)[1]

    # ------------------------------------------------------------ fields
    def tag_fields(self, tid):
        """(FieldDef, owner tag id) for a tag, inherited fields first."""
        out = []
        for t in reversed(self.lineage(tid)):
            out.extend((f, t) for f in self.tags[t].fields)
        return out

    def hex_fields(self, h):
        """(FieldDef, owner) for every field that applies to hex h, rule tags included."""
        cell = self.cells.get(h)
        return self.cell_fields(cell if cell is not None else Cell(), h)

    def cell_fields(self, cell, h=None):
        """(FieldDef, owner) for every field that applies to a hex. Owner None = hex only.
        With h, fields from rule tags count too."""
        out, seen = [], set()
        for tid in (self.all_tags(h) if h is not None else cell.tags):
            if tid not in self.tags:
                continue
            for f, owner in self.tag_fields(tid):
                if f.id not in seen:
                    seen.add(f.id)
                    out.append((f, owner))
        for f in cell.local_fields:
            if f.id not in seen:
                seen.add(f.id)
                out.append((f, None))
        # The map's field rules (11.08): their owner is the FieldRule.
        for rule in self.field_rules:
            if rule.id in seen:
                continue
            if rule.id in cell.rule_fields or (h is not None and rule.id not in cell.no_fields
                                               and self.rule_reaches(rule, h)):
                seen.add(rule.id)
                out.append((rule.field, rule))
        return out

    def rule_group(self, rule):
        """A Some rule's tags and every tag under them, that exist (11.08)."""
        key = tuple(rule.tags)
        got = self._rule_groups.get(key)
        if got is None:
            got = set()
            for t in rule.tags:
                if t in self.tags:
                    got.add(t)
                    got |= self.descendants(t)
            got = self._rule_groups[key] = frozenset(got)
        return got

    def _painted(self, h):
        """Whether hex h on the sheet on screen has paint of its own (below the top Scale,
        its big hex's): a color or a photo, not Air or Void (11.08)."""
        paint, _src = self.own_paint(h)
        return paint is not None and not is_special(paint)

    def rule_reaches(self, rule, h):
        """Whether a field rule reaches hex h on the sheet on screen now (11.08)."""
        if rule.level is not None and rule.level != self.sheet.level:
            return False
        if rule.reach == FIELD_ALL:
            return self._painted(h)
        group = self.rule_group(rule)
        return bool(group) and any(t in group for t in self.all_tags(h))

    def field_rule(self, fid):
        """The field rule with this field id, or None."""
        return next((r for r in self.field_rules if r.id == fid), None)

    def tag_field_rules(self, tid):
        """The field rules whose tags name tid or one of its parents: the fields this
        map gives hexes with tid (for the tag editor)."""
        line = set(self.lineage(tid)) if tid in self.tags else {tid}
        return [r for r in self.field_rules
                if r.reach == FIELD_SOME and line & set(r.tags)]

    def add_hex_field(self, hexes, fdef, reach=FIELD_NO, tags=(), level=None):
        """Add a field to hexes (Hex details' + Field for this hex), as one undo step:
        with FIELD_NO to them only (a local field, as before 11.08); with FIELD_ALL or
        FIELD_SOME (with `tags`) as a field rule (11.08) on Level `level` or each Level
        (None), which these hexes have whatever they carry."""
        hexes = list(hexes)
        if reach == FIELD_NO:
            return self.add_local_field(hexes, fdef)
        with self._step("Add hex field", kind=EDIT_DETAILS):
            self._touch_state("field_rules")
            self.field_rules = self.field_rules + [FieldRule(fdef.copy(), reach, tags, level)]
            for h in hexes:
                self._writable_cell(h).rule_fields.append(fdef.id)
        self._invalidate_tags()
        self._emit(Change(cells=set(hexes), tags=True))
        return set(hexes)

    def remove_hex_field(self, hexes, fid, everywhere=False):
        """Take a field rule's field (11.08) off hexes, as one undo step: off every hex
        (the rule goes, with every hex's value for it), or off these hexes only (they
        keep it off, Cell.no_fields, until it is put back)."""
        rule = self.field_rule(fid)
        if rule is None:
            return set()
        changed = set()
        with self._step("Remove hex field", kind=EDIT_DETAILS):
            if everywhere:
                self._touch_state("field_rules")
                self.field_rules = [r for r in self.field_rules if r.id != fid]
                for layer, h, c in list(self.all_layer_cells()):
                    if fid in c.fields or fid in c.rule_fields or fid in c.no_fields:
                        cell = self._writable_cell(h, layer)
                        cell.fields.pop(fid, None)
                        cell.rule_fields = [x for x in cell.rule_fields if x != fid]
                        cell.no_fields = [x for x in cell.no_fields if x != fid]
                        self._drop_if_empty(h, layer)
                        if layer == self.sheet.layer:
                            changed.add(h)
                        else:
                            self._layer_changed(layer)
            else:
                for h in hexes:
                    cell = self._writable_cell(h)
                    cell.fields.pop(fid, None)
                    cell.rule_fields = [x for x in cell.rule_fields if x != fid]
                    if fid not in cell.no_fields:
                        cell.no_fields.append(fid)
                    changed.add(h)
        if everywhere:
            self._invalidate_tags()
            self._emit(Change(cells=changed, tags=True))
        else:
            self._cells_changed(changed)
        return changed

    def set_field_rule(self, fid, field=None, reach=None, tags=None, level=_UNSET):
        """Change a field rule (11.08): its field (name, type, options; the id stays),
        its reach, its tags or its Level (None: each Level), as one undo step."""
        rule = self.field_rule(fid)
        if rule is None:
            return False
        new = rule.copy()
        if field is not None:
            new.field = FieldDef(fid, field.name, field.type, field.options, rule.field.extra)
        if reach is not None:
            new.reach = reach
        if tags is not None:
            new.tags = list(dict.fromkeys(tags))
        if level is not _UNSET:
            new.level = level
        if new == rule:
            return False
        with self._step("Edit hex field", kind=EDIT_DETAILS):
            self._touch_state("field_rules")
            self.field_rules = [new if r.id == fid else r for r in self.field_rules]
        self._invalidate_tags()
        self._emit(Change(tags=True))
        return True

    def field_reach(self, origins=()):
        """A FieldReach for the New hex field window (11.08): how many hexes, other than
        `origins` on the sheet on screen, a field rule would reach now."""
        return FieldReach(self, origins)

    # ------------------------------------------------------------ search
    def cell_matches_text(self, cell, needle, h=None):
        """Whether a hex matches search text. With h, rule tags count, and an unnamed
        hex matches its placeholder name (when the placeholder came from its tags)."""
        if needle in cell.name.casefold() or needle in cell.notes.casefold():
            return True
        if h is not None and not cell.name:
            text, from_tags = self.placeholder(h)
            if from_tags and needle in text.casefold():
                return True
        for t in self.effective_tags(cell, h):
            if needle in self.tags[t].name.casefold():
                return True
        tags = self.all_tags(h) if h is not None else cell.tags
        if PATH_SEP.strip() in needle:
            if any(needle in self.path(t).casefold() for t in tags if t in self.tags):
                return True
        for f, _owner in self.cell_fields(cell, h):
            v = cell.fields.get(f.id)
            if v is not None and needle in format_field_value(f, v).casefold():
                return True
        if h is not None:
            # The standard fields (9.10) match by name and value ("elevation 2",
            # "obstructed view? yes"), as nearly every terrain hex has a value.
            for f, v, _own in self.standard_fields(h):
                if v is not None:
                    text = format_field_value(f, v)
                    if any(needle in f"{f.name}{sep}{text}".casefold() for sep in (" ", ": ")):
                        return True
        return False

    def search(self, text="", tag_ids=()):
        """Hexes in the grid matching the text (case-insensitive) and any of the tags.

        Tag matches include descendants: a hex tagged "deep water" matches "water".
        Returns [] when there is nothing to search for.
        """
        needle = text.strip().casefold()
        want = set(tag_ids)
        if not needle and not want:
            return []
        out = []
        blank = Cell()
        paths = self._paths_here()
        for h in self.view_order:
            cell = self.cells.get(h)
            if cell is None:
                if h not in self.auto and h not in paths and not self.has_above():
                    continue
                cell = blank   # a hex whose only tags come from rules, paths or its big hex
            if want and not (self.effective_tags(cell, h) & want):
                continue
            if needle and not self.cell_matches_text(cell, needle, h):
                continue
            out.append(h)
        return out

    # ------------------------------------------------------------ permissions
    def allows(self, kind):
        """Whether the current mode allows an edit of this kind (one of EDIT_KINDS)."""
        return self.permits is None or self.permits(kind)

    def _check(self, kind):
        if not self.allows(kind):
            raise EditBlocked(kind)

    # ------------------------------------------------------------ transactions
    def begin(self, label, merge_key=None, kind=None):
        """Start an undo step that spans several calls (for example a brush stroke).
        `kind` says what it changes; raises EditBlocked if the mode doesn't allow that."""
        self._check(kind)
        if self._tx is not None:
            self.commit()
        self._tx = Edit(label, merge_key, kind, who=self.actor)
        self._tx.view = self.sheet.key

    def commit(self):
        tx, self._tx = self._tx, None
        if tx is None:
            return
        if tx is self._rule_session:
            # The rules window's pending step stays open until the window ends it.
            self._tx = tx
            return
        for (layer, h), pair in tx.cells.items():
            pair[1] = snapshot(self.layers.get(layer, {}).get(h))
        for key, pair in tx.tags.items():
            pair[1] = snapshot(self.tags.get(key))
        for name, pair in tx.state.items():
            pair[1] = snapshot(getattr(self, name))
        tx.drop_noops()
        if not tx.is_empty():
            self.history.push(tx)
        self._emit(Change(library=self._touches_library(tx), history=True,
                          icon_palettes=self._touches_icon_palettes(tx),
                          palettes="palettes" in tx.state or "map_palettes" in tx.state))

    # ------------------------------------------------------------ rule sessions
    # Edit > Auto-tag Rules... (7.13): what the window changes shows on the map at once
    # but gathers in one pending step, kept apart from other edits made meanwhile.
    # Closing the window keeps it (one undo step) or puts everything back.
    def start_rule_session(self):
        self.commit()
        self._rule_session = Edit("Edit auto-tag rules", None, EDIT_LIBRARY, who=self.actor)
        self._rule_session.view = self.sheet.key

    @contextmanager
    def in_rule_session(self):
        """Run the window's edits into its pending step (their own steps fold into it)."""
        if self._rule_session is None:
            yield
            return
        self.commit()   # an edit still open elsewhere becomes its own step first
        self._tx = self._rule_session
        try:
            yield
        finally:
            self._tx = None

    def rule_session_pending(self):
        """Whether the window's pending step changes anything yet."""
        s = self._rule_session
        if s is None:
            return False
        return (any(snapshot(self.layers.get(layer, {}).get(h)) != pair[0]
                    for (layer, h), pair in s.cells.items())
                or any(snapshot(self.tags.get(key)) != pair[0] for key, pair in s.tags.items())
                or any(snapshot(getattr(self, name)) != pair[0]
                       for name, pair in s.state.items()))

    def end_rule_session(self, keep):
        """Keep the window's changes as one undo step, or put back what it changed (the
        rules, tags it made, and so the rule tags on the map) without a step."""
        s, self._rule_session = self._rule_session, None
        if s is None:
            return
        self.commit()
        if keep:
            self._tx = s
            self.commit()
        elif not s.is_empty():
            self._apply(s, 0)

    @contextmanager
    def _step(self, label, merge_key=None, kind=None):
        if self._tx is not None:
            # Part of a longer step: still check, so a stroke can't smuggle in an
            # edit its mode doesn't allow.
            self._check(kind)
            yield
            return
        self.begin(label, merge_key, kind)
        try:
            yield
        finally:
            self.commit()

    def _touch_cell(self, h, layer=None):
        """Note a hex before it changes (on the active Level unless `layer` says)."""
        layer = layer or self.sheet.layer
        self._layer_changed(layer)
        key = (layer, h)
        if self._tx is not None and key not in self._tx.cells:
            self._tx.cells[key] = [snapshot(self.layers.get(layer, {}).get(h)), None]

    def _layer_changed(self, layer):
        """Hexes of a layer changed. The other sheets that show them, or inherit from
        them (smaller Scales of the Level), catch up when they are next shown; if the
        sheet on screen inherits from them, it forgets what it inherited."""
        self._vis_cache.clear()
        level, scale = layer
        for sheet in self.sheets.values():
            if sheet.level == level and sheet.scale >= scale and sheet is not self.sheet:
                sheet.stale = True
        if self.sheet.level == level and self.sheet.scale > scale:
            self.sheet.clear_caches()

    def _touch_tag(self, tid):
        if self._tx is not None and tid not in self._tx.tags:
            self._tx.tags[tid] = [snapshot(self.tags.get(tid)), None]

    def _touch_state(self, name):
        if self._tx is not None and name not in self._tx.state:
            self._tx.state[name] = [snapshot(getattr(self, name)), None]

    @staticmethod
    def _touches_icon_palettes(edit):
        return "icon_palettes" in edit.state or "map_icon_palettes" in edit.state

    @staticmethod
    def _touches_library(edit):
        for pair in edit.tags.values():
            for t in pair:
                if t is not None and t.scope == SCOPE_LIBRARY and t.in_library:
                    return True
        return False

    def seal_history(self):
        self.history.seal()

    def next_undo(self, who=None):
        """The step Undo would take back, or None."""
        if who is None:
            stack = self.history.undo_stack
            return stack[-1] if stack else None
        _idx, edit = self.history.find_undo(who)
        return edit

    def next_redo(self, who=None):
        if who is None:
            stack = self.history.redo_stack
            return stack[-1] if stack else None
        _idx, edit = self.history.find_redo(who)
        return edit

    @staticmethod
    def _player_layer_touched_tokens(before_pl, after_pl):
        """Return token ids added, removed, or modified between two PlayerLayers."""
        bmap = {t.id: t.to_dict() for t in before_pl.tokens} if before_pl is not None else {}
        amap = {t.id: t.to_dict() for t in after_pl.tokens} if after_pl is not None else {}
        return {tid for tid in bmap.keys() | amap.keys() if bmap.get(tid) != amap.get(tid)}

    @staticmethod
    def _apply_player_layer_diff(cur_pl, before_pl, after_pl, side, skip_tokens=()):
        """Apply only the token delta from `from_pl` -> `to_pl` onto `cur_pl`, preserving
        unrelated tokens (e.g. player moves) and non-token fields like chat."""
        from_pl = after_pl if side == 0 else before_pl
        to_pl = before_pl if side == 0 else after_pl
        out = cur_pl.copy()
        touched = Document._player_layer_touched_tokens(from_pl, to_pl)
        skip = set(skip_tokens or ())
        to_map = {t.id: t for t in to_pl.tokens} if to_pl is not None else {}
        by_id = {t.id: i for i, t in enumerate(out.tokens)}
        for tid in touched:
            if tid in skip:
                continue
            target = to_map.get(tid)
            pos = by_id.get(tid)
            if target is None:
                if pos is not None:
                    out.tokens[pos] = None
            elif pos is not None:
                out.tokens[pos] = target.copy()
            else:
                out.tokens.append(target.copy())
        out.tokens = [t for t in out.tokens if t is not None]
        # Clear player layer -> Undo restores non-token fields only if empty now.
        if to_pl is not None:
            if to_pl.explored and not out.explored:
                out.explored = snapshot(to_pl.explored)
            if to_pl.characters and not out.characters:
                out.characters = snapshot(to_pl.characters)
            if to_pl.chat and not out.chat:
                out.chat = snapshot(to_pl.chat)
            if to_pl.extra and not out.extra:
                out.extra = snapshot(to_pl.extra)
        return out

    @staticmethod
    def _conflict_note(conflicts, edit, cur_pl, moved_by):
        names = []
        for tid in conflicts:
            tok = cur_pl.token(tid) if cur_pl is not None else None
            if tok is None and "player_layer" in edit.state:
                b, a = edit.state["player_layer"]
                tok = (a.token(tid) if a is not None else None) or (b.token(tid) if b is not None else None)
            names.append(tok.name if tok is not None else "that token")
        if len(names) == 1:
            tid = next(iter(conflicts))
            who = moved_by.get(tid) or "a player"
            return f"Left {names[0]} where {who} moved it (moved by a player since)."
        return "Left those tokens where players moved them since."

    def undo_for(self, actor=None):
        """Take back the latest step by `actor` (or anyone when None).
        Returns `(edit, note)`: `note` is set when a player moved a touched token since."""
        self.commit()
        if actor is None:
            idx = len(self.history.undo_stack) - 1
            top = self.history.undo_stack[idx] if idx >= 0 else None
        else:
            idx, top = self.history.find_undo(actor)
        if top is None:
            return None, None
        self._check(top.kind)
        note = None
        skip_tokens = set()
        if actor is not None and "player_layer" in top.state:
            before_pl, after_pl = top.state["player_layer"]
            dm_tokens = self._player_layer_touched_tokens(before_pl, after_pl)
            moved_by = {}
            for later in self.history.undo_stack[idx + 1:]:
                if later.who == actor or "player_layer" not in later.state:
                    continue
                who_name = later.who.split(":", 1)[1] if str(later.who).startswith("player:") else str(later.who)
                lb, la = later.state["player_layer"]
                for tid in self._player_layer_touched_tokens(lb, la):
                    moved_by[tid] = who_name
            conflicts = dm_tokens & moved_by.keys()
            if conflicts:
                note = self._conflict_note(conflicts, top, self.player_layer, moved_by)
                only_conflicted = (
                    not top.cells
                    and not top.tags
                    and set(top.state) <= {"player_layer"}
                    and dm_tokens <= conflicts
                )
                if only_conflicted:
                    was_below = idx < len(self.history.undo_stack) - 1
                    self.history.pop_undo_at(idx, push_redo=False)
                    if was_below:
                        self._untracked_dirty = True
                    self._emit(Change(history=True))
                    return top, note
                skip_tokens = conflicts
        was_below = idx < len(self.history.undo_stack) - 1
        edit = self.history.pop_undo_at(idx, push_redo=True)
        if was_below:
            self._untracked_dirty = True
        self._apply(edit, 0, skip_tokens=skip_tokens)
        return edit, note

    def undo(self, actor=None):
        """Take back the last step (optionally filtered to `actor`)."""
        edit, _note = self.undo_for(actor=actor)
        return edit

    def redo(self, actor=None):
        self.commit()
        if actor is None:
            idx = len(self.history.redo_stack) - 1
            top = self.history.redo_stack[idx] if idx >= 0 else None
        else:
            idx, top = self.history.find_redo(actor)
        if top is None:
            return None
        self._check(top.kind)
        edit = self.history.pop_redo_at(idx)
        self._apply(edit, 1)
        return edit

    def _apply(self, edit, side, skip_tokens=()):
        # Undo shows where the step happened: a step on another Level brings it on
        # screen first.
        view = getattr(edit, "view", None)
        if ((edit.cells or "paths" in edit.state or "player_layer" in edit.state)
                and view is not None and view != self.sheet.key
                and self.level(view[0]) is not None and self.has_scale(view[1])):
            self.show_sheet(view)
        here = set()
        for (layer, h), pair in edit.cells.items():
            target = self.layers.setdefault(layer, {})
            value = pair[side]
            if value is None:
                target.pop(h, None)
            else:
                target[h] = value.copy()
            if layer == self.sheet.layer:
                here.add(h)
            else:
                self._layer_changed(layer)
        for key, pair in edit.tags.items():
            value = pair[side]
            if value is None:
                self.tags.pop(key, None)
            else:
                self.tags[key] = value.copy()
        pathed = "paths" in edit.state
        if pathed:   # the hexes the sheet's paths touch before and after (9.12)
            touched_before = {h for p in self.sheet_paths() for h in p.touched()}
        for name, pair in edit.state.items():
            if name == "player_layer":
                self.player_layer = self._apply_player_layer_diff(
                    self.player_layer, pair[0], pair[1], side, skip_tokens=skip_tokens,
                )
            else:
                setattr(self, name, snapshot(pair[side]))
        if "route_palettes" in edit.state:
            self._style_index = None
        if pathed:
            self._forget_path_index()
            touched_before.update(h for p in self.sheet_paths() for h in p.touched())
            here |= touched_before & self.grid_set
        levels = "levels" in edit.state or "scales" in edit.state
        sheet = False
        if "scales" in edit.state:
            self._scales_changed()
            sheet = True
        if levels and self.level(self.sheet.level) is None:
            # Undoing "Add level" while that Level is on screen: back to the Surface.
            self._activate(sheet_key(SURFACE, self.sheet.scale, self.sheet.focus))
            sheet = True
        grid = "grid" in edit.state   # a stroke that grew the map
        if grid:
            self._rebuild_grid()
        # Image layers have no tags (8.15): undoing them needn't work out the tags again.
        skip = {"images", "player_view", "player_layer"}
        if edit.tags or set(edit.state) - skip:
            self._invalidate_tags()
        else:
            self._invalidate_cells(here)
        self._emit(Change(cells=here, tags=bool(edit.tags or set(edit.state) - skip),
                          grid=grid,
                          rules="rules" in edit.state, names="naming" in edit.state,
                          priority="priority" in edit.state,
                          library=self._touches_library(edit), history=True,
                          icon_palettes=self._touches_icon_palettes(edit),
                          palettes="palettes" in edit.state or "map_palettes" in edit.state,
                          sheet=sheet, levels=levels, images="images" in edit.state,
                          paths="paths" in edit.state or "route_palettes" in edit.state,
                          route_palettes="route_palettes" in edit.state,
                          player_view="player_view" in edit.state,
                          tokens="player_layer" in edit.state))

    # ------------------------------------------------------------ hex edits
    def _writable_cell(self, h, layer=None):
        self._touch_cell(h, layer)
        cells = self.layers.setdefault(layer or self.sheet.layer, {})
        cell = cells.get(h)
        if cell is None:
            cell = cells[h] = Cell()
        return cell

    def _drop_if_empty(self, h, layer=None):
        cells = self.layers.get(layer or self.sheet.layer, {})
        cell = cells.get(h)
        if cell is not None and cell.is_empty():
            del cells[h]

    def _cells_changed(self, hexes):
        self._invalidate_cells(hexes)
        self._emit(Change(cells=hexes))

    def _has_paint(self, h):
        c = self.cells.get(h)
        return c is not None and (c.paint is not None or "paint" in c.extra)

    def _paint(self, h, color, link=None):
        """Change a hex's hand paint without notifying. Returns True if it changed.
        `color` is any base fill (a color or a PhotoFill), or None to erase; `link` is
        the swatch it comes from, (palette id, swatch id), or None for a custom color.
        Erasing, or painting another color, ends the old link."""
        c = self.cells.get(h)
        link = tuple(link) if link and color is not None else None
        if self.has_above():
            # Below the top Scale, erasing a hex that shows its big hex's paint makes
            # it blank (paint of its own: none) instead of doing nothing.
            own = c is not None and (c.paint is not None or "paint" in c.own)
            if color is None and (own and c.paint is None and "paint" not in c.extra
                                  or not own and self._inherited(h)[1] is None):
                return False
            if color is not None and own and c.paint == color and c.swatch == link:
                return False
            cell = self._writable_cell(h)
            cell.paint, cell.swatch = color, link
            cell.extra.pop("paint", None)
            mine = set(cell.own) - {"paint"}
            cell.own = sorted(mine | ({"paint"} if color is None else set()))
            return True
        if ((c.paint if c else None) == color and (c.swatch if c else None) == link
                and (color is not None or not self._has_paint(h))):
            return False
        cell = self._writable_cell(h)
        cell.paint, cell.swatch = color, link
        cell.extra.pop("paint", None)  # an unknown fill type from a newer version
        self._drop_if_empty(h)
        return True

    def _link_tags_in_map(self, link):
        """A swatch's tags join the map once a hex is painted with it, so the map
        carries them (and they get a place in the priority list)."""
        for t in self.swatch_tags(link):
            self._ensure_in_map(t)

    def set_paint(self, h, color, label="Paint", link=None):
        """Set (or with None, erase) a hex's hand paint. `link` is the swatch the color
        comes from (palette id, swatch id), if any. Returns True if it changed."""
        color = normalize_fill(color)
        with self._step(label, kind=EDIT_PAINT):
            changed = self._paint(h, color, link)
            if changed and link and color is not None:
                self._link_tags_in_map(link)
            if link and color is not None:   # repainting with a swatch (11.16)
                changed = self._bring_back_icons(h) or changed
        if changed:
            self._cells_changed({h})
        return changed

    def flood_fill(self, start, color, link=None):
        """Paint the connected area that shows the same color as `start` (linked to the
        swatch `link`, if any).

        Returns the hexes painted. Connectivity follows what is on screen.
        """
        color = normalize_fill(color)
        target = self.effective_fill(start)
        if target == color and self.color_link(start) == (tuple(link) if link else None):
            return []
        stack, seen, changed = [start], {start}, set()
        with self._step("Fill", kind=EDIT_PAINT):
            if link:
                self._link_tags_in_map(link)
            while stack:
                h = stack.pop()
                if self._paint(h, color, link):
                    changed.add(h)
                if link and color is not None and self._bring_back_icons(h):   # 11.16
                    changed.add(h)
                for n in hex_neighbors(h):
                    # Painted hexes are already in `seen`, so their cached fills
                    # (refreshed once at the end) are never read here.
                    if n in self.view_set and n not in seen and self.effective_fill(n) == target:
                        seen.add(n)
                        stack.append(n)
        self._cells_changed(changed)
        return changed

    def clear_paint(self):
        changed = set()
        with self._step("Clear paint", kind=EDIT_CLEAR):
            if self.has_above():
                # Below the top Scale: the hexes on show go back to their big hex's paint.
                for h in [h for h in self.view_set if h in self.cells]:
                    c = self.cells[h]
                    if c.paint is None and "paint" not in c.own and not self._has_paint(h):
                        continue
                    cell = self._writable_cell(h)
                    cell.paint, cell.swatch = None, None
                    cell.extra.pop("paint", None)
                    cell.own = [x for x in cell.own if x != "paint"]
                    self._drop_if_empty(h)
                    changed.add(h)
            for h in [h for h in self.cells if self._has_paint(h) and not self.has_above()]:
                if self._paint(h, None):
                    changed.add(h)
        if changed:
            self._cells_changed(changed)

    def assign_tag(self, hexes, tid, label="Add tag"):
        if tid not in self.tags:
            raise TagError("unknown tag")
        changed = set()
        # Putting a tag on brings back the icons it (or a parent) gives that were taken
        # off the hex (11.16), whether or not it had the tag already.
        back = {self.tags[t].icon.id for t in self.lineage(tid) if self.tags[t].icon}
        with self._step(label, kind=EDIT_TAGS):
            for h in hexes:
                if self._bring_back_icons(h, back):
                    changed.add(h)
                if tid in self.hand_tags(h):
                    continue
                self._tags_cell(h).tags.append(tid)
                changed.add(h)
            if changed:
                self._ensure_in_map(tid)
        if changed:
            self._cells_changed(changed)
        return changed

    def unassign_tag(self, hexes, tid, with_descendants=False, label="Remove tag"):
        """Remove a tag from hexes. Field values are kept, so re-adding the tag restores them."""
        drop = {tid} | (self.descendants(tid) if with_descendants else set())
        changed = set()
        with self._step(label, kind=EDIT_TAGS):
            for h in hexes:
                if not any(t in drop for t in self.hand_tags(h)):
                    continue
                cell = self._tags_cell(h)
                cell.tags = [t for t in cell.tags if t not in drop]
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def _tags_cell(self, h):
        """A hex about to get its own tags. Below the top Scale a hex still showing its
        big hex's tags starts from a copy of them, so tagging a forest hex "village"
        keeps it forest; from then on its tags are its own."""
        cell = self._writable_cell(h)
        if self.has_above() and not cell.tags and "tags" not in cell.own:
            cell.tags = list(self._inherited(h)[0])
            cell.own = sorted(set(cell.own) | {"tags"})
        return cell

    def inherit_again(self, hexes):
        """Below the top Scale: let hexes show their big hex's paint and tags again,
        dropping their own."""
        changed = set()
        with self._step("Use the big hex's paint and tags", kind=EDIT_PAINT):
            self._check(EDIT_TAGS)
            for h in hexes:
                c = self.cells.get(h)
                if c is None or not (c.own or c.tags or c.paint is not None):
                    continue
                cell = self._writable_cell(h)
                cell.tags, cell.paint, cell.swatch, cell.own = [], None, None, []
                cell.extra.pop("paint", None)
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def erase(self, h, parts=(ERASE_PAINT,), label="Erase"):
        """The Erase tool on one hex of the sheet on show (7.09). `parts` holds any of:
        ERASE_PAINT, its hand paint (the tags and icons its color brings go with it);
        ERASE_ICONS, its own icons; ERASE_TAGS, its hand tags (rule tags stay with the
        rules and come back while a rule matches); ERASE_ALL, a blank tile: all of those
        and also its name, notes, field values, hex-only fields, attachment, Keep and
        Block overrides, links (from both ends) and keys from newer versions.

        Below the top Scale, erased paint or tags leave the hex with none of its own, so
        it stops showing its big hex's (a blank tile always does). ERASE_ROUTES (10.09,
        with ERASE_ALL for Erase's "everything") also deletes, whole, every route of the
        sheet that touches the hex (`paths_at`), in the same undo step. Returns True if
        the hex changed."""
        parts = set(parts)
        if ERASE_ALL in parts:
            parts |= {ERASE_PAINT, ERASE_ICONS, ERASE_TAGS}
        changed = False
        routed = set()
        with self._step(label, kind=EDIT_PAINT):
            if ERASE_ROUTES in parts and self.paths_at(h):
                self._check(EDIT_PATHS)
                self._touch_state("paths")
                for p in self.paths_at(h):
                    routed |= set(p.touched())
                    del self.paths[p.id]
                self._forget_path_index(self.sheet.layer)
                changed = True
            if ERASE_PAINT in parts:
                changed = self._paint(h, None)
            c = self.cells.get(h)
            if ERASE_ICONS in parts and c is not None and c.icons:
                self._writable_cell(h).icons = []
                changed = True
            if ERASE_TAGS in parts and self.hand_tags(h):
                # hand_tags() includes a small hex's inherited tags: erasing those
                # leaves it with no tags of its own, as unticking one does.
                cell = self._writable_cell(h)
                cell.tags = []
                if self.has_above():
                    cell.own = sorted(set(cell.own) | {"tags"})
                changed = True
            if ERASE_ALL in parts:
                c = self.cells.get(h)
                for link in list(c.links) if c is not None else ():   # incoming ones too
                    self.remove_link((self.sheet.layer, h), link.end)
                c = self.cells.get(h)
                blank = Cell(own=("paint", "tags") if self.has_above() else ())
                if c is not None and c.to_dict(h) != blank.to_dict(h):
                    cell = self._writable_cell(h)
                    cell.name = cell.notes = cell.attachment = ""
                    cell.fields, cell.local_fields, cell.extra = {}, [], {}
                    cell.keep, cell.block, cell.hidden_icons = [], [], []
                    cell.own = list(blank.own)
                    changed = True
                elif c is None and self.has_above():
                    self._writable_cell(h).own = list(blank.own)
                    changed = True
            if ERASE_INHERITED in parts:
                # After the rest: what it still inherits goes, on this hex only.
                c = self.cells.get(h)
                hidden = c.hidden_icons if c is not None else []
                more = [i.id for i, _src, _t in self.inherited_icons(h) if i.id not in hidden]
                if more:
                    cell = self._writable_cell(h)
                    cell.hidden_icons = hidden + more
                    changed = True
            self._drop_if_empty(h)
        if routed:   # the routes' hexes lost their tags too
            self._paths_changed(self.sheet.layer, routed | {h})
        elif changed:
            self._cells_changed({h})
        return changed

    def _set_attr(self, hexes, attr, value, label, merge):
        hexes = list(hexes)
        merge_key = (attr, frozenset(hexes)) if merge else None
        changed = set()
        with self._step(label, merge_key, EDIT_DETAILS):
            for h in hexes:
                c = self.cells.get(h)
                if (getattr(c, attr) if c else "") == value:
                    continue
                setattr(self._writable_cell(h), attr, value)
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def set_name(self, hexes, name, merge=True):
        return self._set_attr(hexes, "name", name, "Edit name", merge)

    def set_notes(self, hexes, notes, merge=True):
        return self._set_attr(hexes, "notes", notes, "Edit notes", merge)

    def set_attachment(self, hexes, target, merge=True):
        return self._set_attr(hexes, "attachment", target.strip(), "Edit attachment", merge)

    def set_field(self, hexes, fid, value, merge=True):
        """Set a field value on hexes; None removes it."""
        hexes = list(hexes)
        changed = set()
        with self._step("Edit field", ("field", fid, frozenset(hexes)) if merge else None,
                        EDIT_DETAILS):
            for h in hexes:
                c = self.cells.get(h)
                if (c.fields.get(fid) if c else None) == value and (value is not None or c is None
                                                                     or fid not in c.fields):
                    continue
                cell = self._writable_cell(h)
                if value is None:
                    cell.fields.pop(fid, None)
                else:
                    cell.fields[fid] = value
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def set_standard(self, hexes, fid, value, merge=True, drop_same=False):
        """Give hexes their own value for a standard field (9.10), or with None, take it
        away so they follow their tags again. With `drop_same`, a hex whose tags give
        that value follows them instead. One undo step."""
        name = next(f.name for f in STANDARD_FIELDS if f.id == fid)
        value = clean_standard(fid, value)
        from_tags = self.tags_elevation if fid == F_ELEVATION else self.tags_obstructed
        hexes = list(hexes)
        changed = set()
        with self._step(f"Edit {name}", ("field", fid, frozenset(hexes)) if merge else None,
                        EDIT_DETAILS):
            for h in hexes:
                want = None if drop_same and value == from_tags(h)[0] else value
                c = self.cells.get(h)
                have = c.fields.get(fid, MISSING) if c is not None else MISSING
                if have is MISSING and want is None or type(have) is type(want) and have == want:
                    continue
                cell = self._writable_cell(h)
                if want is None:
                    cell.fields.pop(fid, None)
                else:
                    cell.fields[fid] = want
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def add_local_field(self, hexes, fdef):
        """Add a field that belongs only to these hexes (they share one field id)."""
        changed = set()
        with self._step("Add hex field", kind=EDIT_DETAILS):
            for h in hexes:
                c = self.cells.get(h)
                if c is not None and any(f.id == fdef.id for f in c.local_fields):
                    continue
                self._writable_cell(h).local_fields.append(fdef.copy())
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def remove_local_field(self, hexes, fid):
        changed = set()
        with self._step("Remove hex field", kind=EDIT_DETAILS):
            for h in hexes:
                c = self.cells.get(h)
                if c is None or not any(f.id == fid for f in c.local_fields):
                    continue
                cell = self._writable_cell(h)
                cell.local_fields = [f for f in cell.local_fields if f.id != fid]
                cell.fields.pop(fid, None)
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    # ------------------------------------------------------------ icons
    def palette_icon(self, iid):
        """The palette icon with this id, in any icon palette, or None."""
        got = self._icons_by_id().get(iid)
        return got[1] if got else None

    def palette_of_icon(self, iid):
        """The icon palette holding this palette icon, or None."""
        got = self._icons_by_id().get(iid)
        return got[0] if got else None

    def _icons_by_id(self):
        """{palette icon id: (palette, icon)}, built once per icon palette change. An id
        found in two palettes (a map's copy and yours) is your own palette's."""
        if self._icon_index is None:
            index = {}
            for pal in reversed(self.all_icon_palettes()):
                for icon in pal.icons:
                    index[icon.id] = (pal, icon)
            self._icon_index = index
        return self._icon_index

    def find_icon(self, h, icon_id):
        """(layer index, Icon) of an icon on a hex, or (None, None)."""
        cell = self.cells.get(h)
        if cell is not None:
            for i, icon in enumerate(cell.icons):
                if icon.id == icon_id:
                    return i, icon
        return None, None

    def place_icon(self, hexes, template, at=None, label="Add icon"):
        """Put a linked copy of `template` (a palette icon or another icon) on top of each
        hex's icons, optionally at an offset (in hex radii). Returns [(hex, icon id)]."""
        placed = []
        with self._step(label, kind=EDIT_ICONS):
            for h in hexes:
                icon = template.placed_copy(*(at if at is not None else (None, None)))
                self._writable_cell(h).icons.append(icon)
                placed.append((h, icon.id))
            if placed:
                # The tags its palette icon carries join the map, as a swatch's do.
                for t in self.palette_icon_tags(icon.link):
                    self._ensure_in_map(t)
        if placed:
            self._cells_changed({h for h, _ in placed})
        return placed

    def remove_icons(self, targets, label="Remove icon"):
        changed = set()
        with self._step(label, kind=EDIT_ICONS):
            for h, iid in targets:
                if self.find_icon(h, iid)[1] is None:
                    continue
                cell = self._writable_cell(h)
                cell.icons = [i for i in cell.icons if i.id != iid]
                self._drop_if_empty(h)
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def update_icons(self, targets, props, label="Edit icon", merge_key=None):
        """Set icon properties (for example {"rotation": 30}) on every target icon."""
        changed = set()
        with self._step(label, merge_key, EDIT_ICONS):
            for h, iid in targets:
                i, icon = self.find_icon(h, iid)
                if icon is None:
                    continue
                d = icon.to_dict()
                d.update(props)
                new = Icon.from_dict(d)  # keeps values in range
                if new == icon:
                    continue
                self._writable_cell(h).icons[i] = new
                changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def set_icon_hidden(self, h, iid, hidden):
        """Hide or show a single placed icon for players."""
        hidden = bool(hidden)
        label = "Hide icon from players" if hidden else "Show icon to players"
        return bool(self.update_icons([(h, iid)], {"hidden": hidden}, label=label))

    def move_icon(self, h, iid, delta):
        """Move an icon up (+1) or down (-1) in its hex's layer order."""
        i, icon = self.find_icon(h, iid)
        if icon is None or not 0 <= i + delta < len(self.cells[h].icons):
            return False
        with self._step("Reorder icons", kind=EDIT_ICONS):
            icons = self._writable_cell(h).icons
            icons[i], icons[i + delta] = icons[i + delta], icons[i]
        self._cells_changed({h})
        return True

    def update_photo_paint(self, hexes, changes, merge_key=None):
        """Adjust the photo painted on hexes (offset, scale, rotation, reflection, mode)."""
        changed = set()
        with self._step("Adjust photo", merge_key, EDIT_PAINT):
            for h in hexes:
                c = self.cells.get(h)
                if c is None or not isinstance(c.paint, PhotoFill):
                    continue
                new = c.paint.with_changes(**changes)
                if new != c.paint and self._paint(h, new):
                    changed.add(h)
        if changed:
            self._cells_changed(changed)
        return changed

    def icon_targets(self, h, iid, scope="hex", tag_ids=()):
        """The icons an edit reaches. scope is "hex" (just this icon), "copies" (every
        icon linked to it) or "tags" (linked icons on hexes with any of tag_ids; the
        icon being edited is always included)."""
        icon = self.find_icon(h, iid)[1]
        if icon is None:
            return []
        if scope == "hex" or not icon.link:
            return [(h, iid)]
        want = set(tag_ids)
        out = []
        for hh, cell in self.cells.items():
            if scope == "tags" and hh != h and not (self.effective_tags(cell, hh) & want):
                continue
            out.extend((hh, i.id) for i in cell.icons if i.link == icon.link)
        return out

    # ------------------------------------------------------------ icon palettes (8.09)
    def all_icon_palettes(self):
        """Built-in icon palettes, then your own, then those that came with this map."""
        mine = [p for p in self.icon_palettes if p.scope == SCOPE_GLOBAL]
        theirs = [p for p in self.icon_palettes if p.scope != SCOPE_GLOBAL]
        return list(BUILTIN_ICON_PALETTES) + mine + theirs

    def icon_palette(self, pid):
        return next((p for p in self.all_icon_palettes() if p.id == pid), None)

    def _custom_icons(self, pid):
        if pid in BUILTIN_ICON_IDS:
            raise TagError("Built-in icon palettes can't be changed. Duplicate one to edit it.")
        for p in self.icon_palettes:
            if p.id == pid:
                return p
        raise TagError("That icon palette no longer exists.")

    def _icon_palettes_step(self):
        """Start an icon palette edit: snapshot the icon palettes for undo."""
        self._touch_state("icon_palettes")
        self._touch_state("map_icon_palettes")
        self._icon_index = None

    def use_icon_palette(self, pid):
        """Show an icon palette's icons in the Icon Stamp's strip. Your own palettes are
        saved with the map. Not an undo step, as choosing a color palette isn't."""
        if self.icon_palette(pid) is None:
            pid = DEFAULT_ICON_PALETTE
        self.active_icon_palette = pid
        if pid not in BUILTIN_ICON_IDS:
            self.map_icon_palettes.add(pid)
        self._emit(Change(icon_palettes=True))

    def create_icon_palette(self, name, icons=(), label="New icon palette"):
        pid = new_icon_palette_id()
        with self._step(label, kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            self.icon_palettes.append(IconPalette(pid, name.strip() or MY_ICONS,
                                                  [i.copy() for i in icons]))
            self.map_icon_palettes.add(pid)
        self.active_icon_palette = pid
        return pid

    def duplicate_icon_palette(self, pid, name=None):
        """An editable copy (named "<name> copy" unless `name` says). Its icons get new
        ids: they are new icons, which carry what the originals carry."""
        src = self.icon_palette(pid)
        icons = []
        for icon in src.icons:
            icon = icon.copy()
            icon.id = new_palette_icon_id()
            icons.append(icon)
        return self.create_icon_palette(name or f"{src.name} copy", icons)

    def rename_icon_palette(self, pid, name):
        pal = self._custom_icons(pid)
        if not name.strip():
            return
        with self._step("Rename icon palette", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            pal.name = name.strip()

    def delete_icon_palette(self, pid):
        """Delete one of your icon palettes. Icons already stamped stay as they are (they
        carry their whole look, S2-14)."""
        self._custom_icons(pid)
        with self._step("Delete icon palette", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            self.icon_palettes = [p for p in self.icon_palettes if p.id != pid]
            self.map_icon_palettes.discard(pid)
        if self.active_icon_palette == pid:
            self.use_icon_palette(DEFAULT_ICON_PALETTE)

    def move_icon_palette(self, pid, delta):
        """Move one of your icon palettes up (-1) or down (+1) among the others of the
        same kind (yours, or this map's), so the strip's list shows them in your order."""
        pal = self._custom_icons(pid)
        same = [p for p in self.icon_palettes if p.scope == pal.scope]
        i = same.index(pal)
        if not 0 <= i + delta < len(same):
            return False
        other = same[i + delta]
        with self._step("Reorder icon palettes", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            pals = self.icon_palettes
            a, b = pals.index(pal), pals.index(other)
            pals[a], pals[b] = pals[b], pals[a]
        return True

    def promote_icon_palette(self, pid):
        """Keep an icon palette that came with this map among your own."""
        pal = self._custom_icons(pid)
        with self._step("Add icon palette to my icon palettes", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            pal.scope = SCOPE_GLOBAL

    def add_palette_icon(self, pid, icon, index=None, label="Add icon to palette"):
        """Add an icon (already made for a palette: see icon_palettes.make_palette_icon) to one
        of your icon palettes. Returns its id."""
        pal = self._custom_icons(pid)
        icon = icon.copy()
        with self._step(label, kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            pal.icons.insert(len(pal.icons) if index is None else index, icon)
        return icon.id

    def save_icon_to_palette(self, icon, name, keep_position=False, pid=None):
        """Keep a copy of an icon (from a hex or a swatch) in an icon palette: `pid`, or
        when that is built in or None, the palette "My icons", made if you have none.
        One undo step. Returns (palette id, new icon id)."""
        pal = self.icon_palette(pid) if pid else None
        if pal is None or pal.builtin:
            pal = next((p for p in self.icon_palettes
                        if p.name == MY_ICONS and p.scope == SCOPE_GLOBAL), None)
        new = make_palette_icon(icon, name, keep_position)
        label = "Save icon to palette with position" if keep_position else "Save icon to palette"
        with self._step(label, kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            if pal is None:
                pal = IconPalette(new_icon_palette_id(), MY_ICONS)
                self.icon_palettes.append(pal)
            pal.icons.append(new)
            self.map_icon_palettes.add(pal.id)
        return pal.id, new.id

    def update_palette_icon(self, pid, iid, props, label="Edit palette icon", merge_key=None):
        """Change a palette icon (for example {"rotation": 30}). Icons already stamped
        keep their own look. One that doesn't keep its position stays at the center."""
        pal = self._custom_icons(pid)
        i = next(k for k, icon in enumerate(pal.icons) if icon.id == iid)
        d = pal.icons[i].to_dict()
        d.update(props)
        if not d.get(KEEP_POSITION):
            d.pop(KEEP_POSITION, None)
        new = Icon.from_dict(d)
        new.link = None
        if not new.keeps_position:
            new.x = new.y = 0.0
        if new == pal.icons[i]:
            return False
        with self._step(label, merge_key, kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            pal.icons[i] = new
        return True

    def unlinked_icons(self, iid):
        """[(layer, hex, icon id)] on every Level and Scale for the icons that look like
        palette icon iid but aren't linked to it: the hexes "Also add the tag" would link
        (8.10), as unlinked_hexes finds them for a swatch."""
        icon = self.palette_icon(iid)
        if icon is None:
            return []
        look = icon.look_key()
        return [(layer, h, i.id) for layer, h, c in self.all_layer_cells() for i in c.icons
                if i.link != iid and i.look_key() == look]

    def set_palette_icon_tags(self, pid, iid, tags, link=()):
        """Give a palette icon these tags (8.10): every hex with an icon linked to it has
        them, and follows when they change. `link` is [(layer, hex, icon id)] of icons
        that look like it and should be linked to it too (see unlinked_icons). One undo
        step."""
        pal = self._custom_icons(pid)
        k = next(i for i, icon in enumerate(pal.icons) if icon.id == iid)
        tags = [t for t in dict.fromkeys(tags) if t in self.tags]
        here = set()
        with self._step("Icon tags", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            icon = pal.icons[k].copy()
            if tags:
                icon.extra[ICON_TAGS] = tags
            else:
                icon.extra.pop(ICON_TAGS, None)
            pal.icons[k] = icon
            for layer, h, placed in link:
                cell = self._writable_cell(h, layer)
                cell.icons = [i.copy() if i.id != placed else self._relinked(i, iid)
                              for i in cell.icons]
                if layer == self.sheet.layer:
                    here.add(h)
            if any(i.link == iid for _l, _h, c in self.all_layer_cells() for i in c.icons):
                for t in tags:
                    self._ensure_in_map(t)
        if here:
            self._cells_changed(here)

    @staticmethod
    def _relinked(icon, iid):
        out = icon.copy()
        out.link = iid
        return out

    def remove_palette_icon(self, pid, iid):
        pal = self._custom_icons(pid)
        with self._step("Remove icon from palette", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            pal.icons = [i for i in pal.icons if i.id != iid]

    def move_palette_icon(self, pid, iid, delta):
        """Move an icon earlier (-1) or later (+1) in its palette's strip."""
        pal = self._custom_icons(pid)
        ids = [i.id for i in pal.icons]
        k = ids.index(iid)
        if not 0 <= k + delta < len(ids):
            return False
        with self._step("Reorder palette icons", kind=EDIT_ICON_PALETTES):
            self._icon_palettes_step()
            icons = pal.icons
            icons[k], icons[k + delta] = icons[k + delta], icons[k]
        return True

    def map_icon_palettes_for_save(self):
        """Copies of the custom icon palettes the map file carries: those used with it,
        and those holding an icon a hex's icon is linked to."""
        used = set(self.map_icon_palettes)
        for _layer, _h, cell in self.all_layer_cells():
            for icon in cell.icons:
                pal = self.palette_of_icon(icon.link) if icon.link else None
                if pal is not None:
                    used.add(pal.id)
        return [p.copy() for p in self.icon_palettes if p.id in used]

    def global_icon_palettes_for_save(self):
        return [p.copy() for p in self.icon_palettes if p.scope == SCOPE_GLOBAL]

    # ------------------------------------------------------------ palettes
    def all_palettes(self):
        """Built-in palettes, then your own, then palettes that came with this map."""
        mine = [p for p in self.palettes if p.scope == SCOPE_GLOBAL]
        theirs = [p for p in self.palettes if p.scope != SCOPE_GLOBAL]
        return list(BUILTIN_PALETTES) + mine + theirs

    def palette(self, pid):
        for p in self.all_palettes():
            if p.id == pid:
                return p
        return None

    def _custom(self, pid):
        if pid in BUILTIN_IDS:
            raise TagError("Built-in palettes can't be changed. Duplicate one to edit it.")
        for p in self.palettes:
            if p.id == pid:
                return p
        raise TagError("That palette no longer exists.")

    def use_palette(self, pid):
        """Show a palette's swatches. Custom palettes you use are saved with the map.
        Not an undo step: choosing a palette doesn't change the map."""
        if self.palette(pid) is None:
            pid = DEFAULT_PALETTE
        self.active_palette = pid
        if pid not in BUILTIN_IDS:
            self.map_palettes.add(pid)
        self._emit(Change(palettes=True))

    def _palettes_step(self):
        """Start a palette edit: snapshot the palette list for undo."""
        self._touch_state("palettes")
        self._touch_state("map_palettes")

    def create_palette(self, name, swatches=()):
        pid = new_palette_id()
        with self._step("New palette", kind=EDIT_PALETTES):
            self._palettes_step()
            self.palettes.append(Palette(pid, name.strip() or "My palette",
                                         [s.copy() for s in swatches]))
            self.map_palettes.add(pid)
        self.active_palette = pid
        return pid

    def duplicate_palette(self, pid, name=None):
        """An editable copy of a palette (named "<name> copy" unless `name` says)."""
        src = self.palette(pid)
        swatches = []
        for s in src.swatches:
            s = s.copy()
            s.id = new_id("sw")
            swatches.append(s)
        return self.create_palette(name or f"{src.name} copy", swatches)

    def rename_palette(self, pid, name):
        pal = self._custom(pid)
        if not name.strip():
            return
        with self._step("Rename palette", kind=EDIT_PALETTES):
            self._palettes_step()
            pal.name = name.strip()

    def delete_palette(self, pid):
        self._custom(pid)
        with self._step("Delete palette", kind=EDIT_PALETTES):
            self._palettes_step()
            self.palettes = [p for p in self.palettes if p.id != pid]
            self.map_palettes.discard(pid)
        if self.active_palette == pid:
            self.active_palette = DEFAULT_PALETTE

    def add_palette(self, palette):
        """Add an imported palette (as one of your own). Returns its id."""
        palette = palette.copy()
        palette.builtin, palette.scope = False, SCOPE_GLOBAL
        if self.palette(palette.id) is not None:
            palette.id = new_palette_id()
        with self._step("Import palette", kind=EDIT_PALETTES):
            self._palettes_step()
            self.palettes.append(palette)
            self.map_palettes.add(palette.id)
        return palette.id

    def promote_palette(self, pid):
        """Keep a palette that came with this map among your own palettes."""
        pal = self._custom(pid)
        with self._step("Add palette to my palettes", kind=EDIT_PALETTES):
            self._palettes_step()
            pal.scope = SCOPE_GLOBAL

    def add_swatch(self, pid, fill, name="", index=None, tags=(), icons=(), label="Add swatch"):
        """Add a swatch, with any tags and icon layers it carries, as one undo step."""
        if is_special(fill):
            raise TagError("Air and Void belong to no palette.")
        pal = self._custom(pid)
        sw = Swatch(normalize_fill(fill), name.strip(), tags=[t for t in tags if t in self.tags],
                    icons=[i.copy() for i in icons])
        with self._step(label, kind=EDIT_PALETTES):
            self._palettes_step()
            if index is None:
                pal.swatches.append(sw)
            else:
                pal.swatches.insert(index, sw)
        return sw.id

    def update_swatch(self, pid, sid, fill=_UNSET, name=_UNSET, label="Edit swatch",
                      merge_key=None):
        """Change a swatch's color or photo and name. Hexes linked to it (on every Level
        and Scale) are repainted with the new color or photo, and stay linked."""
        if is_special(fill):
            raise TagError("Air and Void belong to no palette.")
        pal = self._custom(pid)
        here, inherited = set(), False
        with self._step(label, merge_key, kind=EDIT_PALETTES):
            self._palettes_step()
            for sw in pal.swatches:
                if sw.id == sid:
                    if fill is not _UNSET:
                        sw.fill = normalize_fill(fill)
                        for layer, h, c in list(self.all_layer_cells()):
                            if c.swatch == (pid, sid) and c.paint != sw.fill:
                                self._writable_cell(h, layer).paint = sw.fill
                                if layer == self.sheet.layer:
                                    here.add(h)
                                elif layer[0] == self.sheet.level and \
                                        layer[1] < self.sheet.scale:
                                    inherited = True   # a big hex the screen inherits from
                    if name is not _UNSET:
                        sw.name = name.strip()
        if inherited:
            # Small hexes on screen show their big hex's new paint: redraw them all.
            self._invalidate_tags()
            self._emit(Change(tags=True))
        elif here:
            self._cells_changed(here)

    def unlinked_hexes(self, pid, sid):
        """[(layer, hex)] on every Level and Scale painted with this swatch's color (or
        photo) but not linked to it: the hexes "Also add the tag" would link."""
        sw = self.swatches_by_link().get((pid, sid))
        if sw is None:
            return []
        return [(layer, h) for layer, h, c in self.all_layer_cells()
                if c.paint is not None and c.paint == sw.fill and c.swatch != (pid, sid)]

    def set_swatch_tags(self, pid, sid, tags, link=()):
        """Give a swatch these tags: every hex painted with it has them. `link` is
        [(layer, hex)] painted with its color that should be linked to it too (see
        unlinked_hexes). One undo step."""
        pal = self._custom(pid)
        sw = next(s for s in pal.swatches if s.id == sid)
        here = set()
        with self._step("Swatch tags", kind=EDIT_PALETTES):
            self._palettes_step()
            sw.tags = [t for t in dict.fromkeys(tags) if t in self.tags]
            self._swatch_index = None
            for layer, h in link:
                self._writable_cell(h, layer).swatch = (pid, sid)
                if layer == self.sheet.layer:
                    here.add(h)
            if any(c.swatch == (pid, sid) for _l, _h, c in self.all_layer_cells()):
                self._link_tags_in_map((pid, sid))
        if here:
            self._cells_changed(here)

    def set_swatch_icons(self, pid, sid, icons, label="Swatch icons", merge_key=None):
        """Give a swatch these icon layers (bottom first); every hex linked to it shows
        them. One undo step (steps with the same merge key, like a drag, join up)."""
        pal = self._custom(pid)
        sw = next(s for s in pal.swatches if s.id == sid)
        with self._step(label, merge_key, kind=EDIT_PALETTES):
            self._palettes_step()
            sw.icons = [i.copy() for i in icons]
            self._swatch_index = None

    def remove_swatch(self, pid, sid):
        pal = self._custom(pid)
        with self._step("Remove swatch", kind=EDIT_PALETTES):
            self._palettes_step()
            pal.swatches = [s for s in pal.swatches if s.id != sid]

    def move_swatch(self, pid, sid, delta):
        pal = self._custom(pid)
        ids = [s.id for s in pal.swatches]
        i = ids.index(sid)
        if not 0 <= i + delta < len(ids):
            return False
        with self._step("Reorder swatches", kind=EDIT_PALETTES):
            self._palettes_step()
            sw = pal.swatches
            sw[i], sw[i + delta] = sw[i + delta], sw[i]
        return True

    def map_palettes_for_save(self):
        return [p.copy() for p in self.palettes if p.id in self.map_palettes]

    def global_palettes_for_save(self):
        return [p.copy() for p in self.palettes if p.scope == SCOPE_GLOBAL]

    def photo_refs(self):
        """Names of every photo or icon picture this map needs: in hex paint, placed
        icons, in-map tags, and the palettes saved with it."""
        names = set()
        for _layer, _h, cell in self.all_layer_cells():
            if isinstance(cell.paint, PhotoFill):
                names.add(cell.paint.asset)
            for ic in cell.icons:
                if ic.shape == IMAGE and ic.picture:
                    names.add(ic.picture)
        for t in self.walk():
            tag = self.tags[t]
            if self.is_in_map(t):
                if tag.photo is not None:
                    names.add(tag.photo.asset)
                if tag.icon is not None and tag.icon.shape == IMAGE and tag.icon.picture:
                    names.add(tag.icon.picture)
        for p in self.palettes:
            if p.id in self.map_palettes:
                names.update(p.photos())
        for p in self.map_icon_palettes_for_save():
            names.update(p.photos())
        for tok in self.player_layer.tokens:
            if tok.icon.shape == IMAGE and tok.icon.picture:
                names.add(tok.icon.picture)
        return names

    # ------------------------------------------------------------ tag edits
    def _tags_changed(self, priority=False):
        self._invalidate_tags()
        self._emit(Change(tags=True, priority=priority))

    def _ensure_in_map(self, tid):
        """Make a tag and its ancestors part of this map. New ones go to the top of the
        priority list, children above their parents."""
        added = False
        for t in reversed(self.lineage(tid)):
            tag = self.tags[t]
            if tag.scope == SCOPE_LIBRARY and t not in self.in_map:
                self._touch_state("in_map")
                self.in_map.add(t)
                added = True
            if t not in self.priority:
                self._touch_state("priority")
                self.priority.insert(0, t)
                added = True
        if added:
            self._tags_changed(priority=True)

    def _check_name(self, name):
        name = (name or "").strip()
        if not name:
            raise TagError("A tag needs a name.")
        if PATH_SEP.strip() in name:
            raise TagError(f"Tag names can't contain '{PATH_SEP.strip()}'.")
        return name

    def _check_parent(self, tid, parent, scope, in_library=True):
        if parent is None:
            return
        if parent not in self.tags:
            raise TagError("The chosen parent tag no longer exists.")
        if parent not in self.valid_parents(tid, scope, in_library):
            if tid is not None and (parent == tid or parent in self.descendants(tid)):
                raise TagError("A tag can't be placed under itself or one of its children.")
            raise TagError("Library tags can only be placed under other library tags.")

    def _next_position(self, parent, exclude=None):
        sibs = [t for t in self.children(parent) if t != exclude]
        return 1 + max((self.tags[t].position for t in sibs), default=-1)

    def create_tag(self, name, parent=None, scope=SCOPE_LIBRARY, color=None, fields=(), icon=None,
                   photo=None, movement=None, advanced=False, elevation=None, obstructed=None):
        name = self._check_name(name)
        self._check_parent(None, parent, scope)
        tid = new_id("t")
        with self._step("New tag", kind=EDIT_LIBRARY):
            self._touch_tag(tid)
            self.tags[tid] = Tag(tid, name, parent, color, [f.copy() for f in fields], scope,
                                 self._next_position(parent), icon=icon.copy() if icon else None,
                                 photo=photo, movement=movement, advanced=advanced,
                                 elevation=elevation, obstructed=obstructed)
            self._tags_changed()
            self._ensure_in_map(tid)
        return tid

    def update_tag(self, tid, name=_UNSET, color=_UNSET, fields=_UNSET, parent=_UNSET,
                   icon=_UNSET, photo=_UNSET, movement=_UNSET, advanced=_UNSET,
                   elevation=_UNSET, obstructed=_UNSET, label="Edit tag"):
        tag = self.tags[tid]
        if name is not _UNSET:
            name = self._check_name(name)
        if parent is not _UNSET and parent != tag.parent:
            self._check_parent(tid, parent, tag.scope, tag.in_library)
        else:
            parent = _UNSET
        with self._step(label, kind=EDIT_LIBRARY):
            self._touch_tag(tid)
            if name is not _UNSET:
                tag.name = name
            if color is not _UNSET:
                tag.color = normalize_color(color)
            if icon is not _UNSET:
                tag.icon = icon.copy() if icon else None
            if photo is not _UNSET:
                tag.photo = photo
            if fields is not _UNSET:
                tag.fields = [f.copy() for f in fields]
            if movement is not _UNSET:
                tag.movement = clean_movement(movement)
            if advanced is not _UNSET:
                tag.advanced = bool(advanced)
            if elevation is not _UNSET:
                tag.elevation = clean_elevation(elevation)
            if obstructed is not _UNSET:
                tag.obstructed = obstructed if isinstance(obstructed, bool) else None
            if parent is not _UNSET:
                tag.position = self._next_position(parent, exclude=tid)
                tag.parent = parent
            self._tags_changed()
            if parent is not _UNSET and self.is_in_map(tid):
                self._ensure_in_map(tid)

    def move_tag(self, tid, delta):
        """Move a tag up (-1) or down (+1) among its siblings."""
        sibs = list(self.children(self.tags[tid].parent))
        i = sibs.index(tid)
        j = i + delta
        if not 0 <= j < len(sibs):
            return False
        sibs[i], sibs[j] = sibs[j], sibs[i]
        with self._step("Reorder tags", kind=EDIT_LIBRARY):
            for pos, t in enumerate(sibs):
                if self.tags[t].position != pos:
                    self._touch_tag(t)
                    self.tags[t].position = pos
            self._tags_changed()
        return True

    def delete_tag(self, tid):
        """Delete a tag and its children, removing them (and their field values) from hexes."""
        group = {tid} | self.descendants(tid)
        field_ids = {f.id for t in group for f in self.tags[t].fields}
        changed = set()
        with self._step("Delete tag", kind=EDIT_LIBRARY):
            # Every Level loses the tag, not just the one on screen.
            for layer, h, c in list(self.all_layer_cells()):
                if not (any(t in group for t in c.tags) or field_ids & set(c.fields)):
                    continue
                cell = self._writable_cell(h, layer)
                cell.tags = [t for t in cell.tags if t not in group]
                for f in field_ids:
                    cell.fields.pop(f, None)
                self._drop_if_empty(h, layer)
                if layer == self.sheet.layer:
                    changed.add(h)
            for t in group:
                self._touch_tag(t)
                del self.tags[t]
            if self.in_map & group:
                self._touch_state("in_map")
                self.in_map -= group
            if any(t in group for t in self.priority):
                self._touch_state("priority")
                self.priority = [t for t in self.priority if t not in group]
            self._invalidate_tags()
            self._emit(Change(cells=changed, tags=True, priority=True))

    def include_in_map(self, tid):
        with self._step("Add tag to map", kind=EDIT_LIBRARY):
            self._ensure_in_map(tid)

    def can_remove_from_map(self, tid):
        """A library tag can leave the map when no hex uses it or its children, none of
        its children are map-only, and it does not exist only in this map."""
        if tid not in self.in_map or not self.is_library_tag(tid):
            return False
        group = {tid} | self.descendants(tid)
        if any(self.tags[t].scope == SCOPE_MAP or not self.tags[t].in_library for t in group):
            return False
        if any(r.add in group for r in self.rules):
            return False
        return not any(any(t in group for t in c.tags + c.keep)
                       for _layer, _h, c in self.all_layer_cells())

    def remove_from_map(self, tid):
        if not self.can_remove_from_map(tid):
            return False
        group = {tid} | self.descendants(tid)
        with self._step("Remove tag from map", kind=EDIT_LIBRARY):
            self._touch_state("in_map")
            self._touch_state("priority")
            self.in_map -= group
            self.priority = [t for t in self.priority if t not in group]
            self._tags_changed(priority=True)
        return True

    def promote(self, tid):
        """Put a map-only tag (and any map-only ancestors) into the global library.
        Also adds library tags that came from a map file to this computer's library."""
        with self._step("Add tag to library", kind=EDIT_LIBRARY):
            for t in reversed(self.lineage(tid)):
                tag = self.tags[t]
                if tag.scope == SCOPE_MAP or not tag.in_library:
                    self._touch_tag(t)
                    tag.scope, tag.in_library = SCOPE_LIBRARY, True
                if t not in self.in_map:
                    self._touch_state("in_map")
                    self.in_map.add(t)
            self._tags_changed()

    def move_priority(self, tid, delta):
        if tid not in self.priority:
            return False
        order = list(self.priority)
        i = order.index(tid)
        j = i + delta
        if not 0 <= j < len(order):
            return False
        order[i], order[j] = order[j], order[i]
        self.set_priority(order)
        return True

    def move_priority_to(self, tid, index):
        """Move a tag to place `index` in the priority list (dragging it). One undo step."""
        if tid not in self.priority or not 0 <= index < len(self.priority):
            return False
        order = [t for t in self.priority if t != tid]
        order.insert(index, tid)
        if order == self.priority:
            return False
        self.set_priority(order)
        return True

    def set_priority(self, order):
        if sorted(order) != sorted(self.priority):
            raise TagError("The priority list must contain the same tags.")
        with self._step("Change tag priority", kind=EDIT_LIBRARY):
            self._touch_state("priority")
            self.priority = list(order)
            self._tags_changed(priority=True)

    # ------------------------------------------------------------ grid
    def set_grid(self, spec):
        """Change the grid. Not undoable (as before), but marks the map as changed.

        Flipping the orientation of a rectangle keeps every hex at the same
        column and row. Returns the coordinate mapping used, or None.
        """
        old = self.grid
        if spec == old:
            return None
        self._check(EDIT_GRID)
        if self.sheet.scale != 0:
            # The grid is the base Scale's: change it from there.
            self.commit()
            self._activate((self.sheet.level, 0))
            self._emit(Change(sheet=True))
        remap = None
        if spec.shape in ("Rectangle", FREEFORM) and spec.pointy != old.pointy:
            remap = functools.partial(convert_orientation, old_pointy=old.pointy,
                                      new_pointy=spec.pointy)
            self.commit()
            at = self._flip_mapping(remap)

            def move_links(cell):
                if cell is not None and cell.links:
                    cell = cell.copy()
                    cell.links = [link.replace(end=(link.end[0], at(link.end[0][1], link.end[1])))
                                  for link in cell.links]
                return cell
            for layer in list(self.layers):
                self.layers[layer] = {at(layer[1], h): move_links(c)
                                      for h, c in self.layers[layer].items()}
            self.history.remap_cells(lambda key: (key[0], at(key[0][1], key[1])), move_links)
            # Paths turn with their hexes (9.12), in the undo history too.
            self.paths = self._remap_paths(self.paths, at)
            for edit in self.history.undo_stack + self.history.redo_stack:
                if "paths" in edit.state:
                    edit.state["paths"] = [None if v is None else self._remap_paths(v, at)
                                           for v in edit.state["paths"]]
            self._forget_path_index()
            self.sheets = {key: sh for key, sh in self.sheets.items() if sh.scale == 0}
            if spec.shape == FREEFORM:
                spec.cells = frozenset(remap(h) for h in spec.cells)
        spec.extra = old.extra
        self.grid = spec
        self._rebuild_grid()
        self._fill_cache = {}
        self._icon_cache = {}
        self._others_stale()
        self._untracked_dirty = True
        self._emit(Change(grid=True, history=True))
        return remap

    def _flip_mapping(self, remap):
        """at(scale, hex) -> where a hex of any Scale goes when the base grid's
        orientation flips and its hexes move by `remap` (keeping their column and row).
        Every Scale turns with the base; called before the grid changes, so
        scale_pointy gives the old orientation and its opposite the new one.

        A small hex (below the base) keeps its place in its big hex (with shared rows
        the first of them, 7.21), wherever the big hex goes. A big hex (above the base)
        goes where its centre hex goes; the hexes of a Scale's old grid are placed one
        by one, and one whose place is taken goes to the nearest free hex, so no two
        big hexes land in one (7.21: a turned grid doesn't line up exactly)."""
        placed = {}   # scale (above the base) -> {old big hex: new big hex}

        def centre_and_owner(k, h):
            # (moved centre hex on Scale k + 1, the new big hex holding it, its centre)
            sc = self.scale_of(k + 1)   # how Scale k + 1 sits in Scale k
            if sc.fit == FIT_SHARED:
                n, p = shared_radius(sc.across), self.scale_pointy(k + 1)
                moved = at(k + 1, shared_centre(h, n, p))
                return moved, shared_owners(moved, n, not p)[0], lambda b: shared_centre(
                    b, n, not p)
            n = sc.across
            moved = at(k + 1, (h[0] * n, h[1] * n))
            return moved, owner_hex(moved, n), lambda b: (b[0] * n, b[1] * n)

        def place_scale(k):
            got, used = {}, set()
            hexes = set(self._larger_grid(k)[0])
            hexes.update(h for (lid, s), cells in self.layers.items() if s == k for h in cells)
            for h in sorted(hexes, key=lambda x: (x[1], x[0])):
                moved, target, centre = centre_and_owner(k, h)
                ring = 1
                while target in used:
                    free = [b for b in hex_range(target, ring) if b not in used]
                    if free:
                        target = min(free, key=lambda b: (hex_distance(centre(b), moved),
                                                          b[1], b[0]))
                    ring += 1
                used.add(target)
                got[h] = target
            return got

        def at(k, h):
            if k == 0:
                return remap(h)
            if k < 0:
                if k not in placed:
                    placed[k] = place_scale(k)
                got = placed[k].get(h)
                return got if got is not None else centre_and_owner(k, h)[1]
            sc = self.scale_of(k)
            if sc.fit == FIT_SHARED:
                n, p = shared_radius(sc.across), self.scale_pointy(k)
                big = shared_owners(h, n, p)[0]
                c = shared_centre(big, n, p)
                moved = shared_centre(at(k - 1, big), n, not p)
                return moved[0] + h[0] - c[0], moved[1] + h[1] - c[1]
            n = sc.across
            big = owner_hex(h, n)
            moved = at(k - 1, big)
            return moved[0] * n + h[0] - big[0] * n, moved[1] * n + h[1] - big[1] * n
        return at

    def expand_near(self, h, limit):
        """Grow the grid when a stroke reaches h within two hexes of the edge: a
        rectangle by three rows or columns on that side (its origin moves, so no hex
        changes coordinates), any other shape by the hexes around h, which makes it
        Free-form. Part of the stroke's undo step. Returns "grew", "limit" (the grid
        is at limit x limit and could not grow, or not all the way) or None.

        On a Scale above the base (7.20), a stroke near that Scale's edge grows the grid
        by all the hexes of the big hexes within reach, so the Scale gains a ring."""
        g = self.grid
        k = self.sheet.scale
        if self._tx is None or h not in self.grid_set or k > 0:
            return None   # the grid is the base Scale's; smaller Scales follow it
        if k < 0:
            if edge_distance(h, self.grid_set) > EXPAND_REACH:
                return None
            want = [x for big in hex_range(h, EXPAND_REACH) for x in self.small_hexes(k, big)]
            if not set(want) - self._grid_set:
                return None
            if g.shape == "Rectangle":
                (origin, cols, rows), capped = expand_rectangle_to(
                    g.origin, g.columns, g.rows, g.pointy, want, limit)
                new = g.copy()
                new.origin, new.columns, new.rows = origin, cols, rows
                if (origin, cols, rows) == (g.origin, g.columns, g.rows):
                    return "limit" if capped else None
            else:
                cells = g.cells if g.shape == FREEFORM else frozenset(self.grid_set)
                added, capped = add_within_limit(cells, g.pointy, want,
                                                 self.centre_hex(k, h), limit)
                if not added:
                    return "limit" if capped else None
                new = GridSpec(FREEFORM, g.pointy, g.columns, g.rows, g.radius,
                               copy.deepcopy(g.extra), cells=cells | set(added))
        elif g.shape == "Rectangle":
            (origin, cols, rows), capped = expand_rectangle(g.origin, g.columns, g.rows,
                                                            g.pointy, h, limit)
            if (origin, cols, rows) == (g.origin, g.columns, g.rows):
                return "limit" if capped else None
            new = g.copy()
            new.origin, new.columns, new.rows = origin, cols, rows
        else:
            cells = g.cells if g.shape == FREEFORM else frozenset(self.grid_set)
            added, capped = expand_freeform(cells, g.pointy, h, limit)
            if not added:
                return "limit" if capped else None
            new = GridSpec(FREEFORM, g.pointy, g.columns, g.rows, g.radius,
                           copy.deepcopy(g.extra), cells=cells | set(added))
        before = self.grid_set
        self._touch_state("grid")
        self.grid = new
        self._rebuild_grid()
        self._others_stale()   # every Level shares the grid
        self._emit(Change(grid=True, cells=self.grid_set - before))
        return "limit" if capped else "grew"

    def grid_size(self):
        """(columns, rows) the size limit applies to: a free-form grid's bounding box."""
        g = self.grid
        if g.shape == "Rectangle":
            return g.columns, g.rows
        return offset_bounds(self.grid_order, g.pointy)

    # ------------------------------------------------------------ placeholder names
    def naming_settings(self):
        """The placeholder template in use: the map's own, or the app's default."""
        return self.naming if self.naming is not None else self.global_naming

    def template(self):
        if self._template is None:
            n = self.naming_settings()
            self._template = Template(n.get("template", ""), n.get("title", True))
            self._categories = {}
        return self._template

    def find_category(self, name):
        """The top-level tag called `name`, ignoring case (one in this map first)."""
        key = name.strip().casefold()
        found = [t for t in self.children(None) if self.tags[t].name.casefold() == key]
        found.sort(key=lambda t: (not self.is_in_map(t), self._tree_rank(t)))
        return found[0] if found else None

    def _tree_rank(self, tid):
        if self._tree_index is None:
            self._tree_index = {t: i for i, t in enumerate(self.walk())}
        return self._tree_index.get(tid, len(self._tree_index))

    def category_branch(self, h, cat, tags=None):
        """The hex's tag in category `cat` that its placeholder reads. Of the deepest
        tag on each branch it has there, the one highest in the priority list wins;
        tags the list doesn't have come after the ones it has, in tag-tree order.
        `tags` stands in for the hex's own (the Placeholder Names test hex)."""
        have = self.all_tags(h) if tags is None else tags
        tags = [t for t in have if t in self.tags and self.lineage(t)[-1] == cat]
        if len(tags) > 1:
            covered = set()
            for t in tags:
                covered.update(self.lineage(t)[1:])
            tags = [t for t in tags if t not in covered] or tags
            return min(tags, key=lambda t: (self.priority_rank(t), self._tree_rank(t)))
        return tags[0] if tags else None

    def placeholder(self, h):
        """(text, from_tags): what an unnamed hex is called. from_tags is False for a
        plain-text alternative or the "Hex" fallback."""
        got = self._names.get(h)
        if got is None:
            tpl = self.template()
            got = self._names[h] = self.resolve_template(tpl, h, self._categories)
        return got

    def resolve_template(self, tpl, h, categories=None, tags=None):
        """(text, from_tags) for hex h under any template (the dialog's live preview
        uses this before a template is saved). With `tags`, for a made-up hex that has
        just those tags (h is then not used)."""
        if tpl.empty:
            return HEX, False
        categories = {} if categories is None else categories
        branches = {}

        def pick(category, depth):
            key = category.casefold()
            if key not in categories:
                categories[key] = self.find_category(category)
            cat = categories[key]
            if cat is None:
                return None
            if cat not in branches:
                branches[cat] = self.category_branch(h, cat, tags)
            tid = branches[cat]
            if tid is None:
                return None
            chain = self.lineage(tid)[::-1]
            return self.tags[chain[depth - 1]].name if depth <= len(chain) else None
        # {swatch}: a made-up hex (`tags`) has no paint, so no swatch.
        return tpl.resolve(pick, (lambda: self.swatch_name(h)) if tags is None else None)

    def swatch_name(self, h):
        """{swatch} (10.05): the name of the swatch the paint hex h shows came from (its
        own, or below the top Scale its big hex's), in any palette, retired built-ins
        included; "Air" or "Void" for those. None for no paint, a custom color, or a
        swatch whose palette is missing."""
        paint, _source = self.own_paint(h)
        if paint is None:
            return None
        if is_special(paint):
            return next(sw.name for sw in SPECIAL_SWATCHES if sw.fill == paint)
        sw = self.swatches_by_link().get(self.color_link(h))
        return sw.name if sw is not None and sw.name else None

    def hex_title(self, h):
        """(text, named): the hex's name, or its placeholder with named False."""
        cell = self.cells.get(h)
        if cell is not None and cell.name:
            return cell.name, True
        return self.placeholder(h)[0], False

    def set_naming(self, naming, label="Change placeholder names"):
        """Give this map its own template ({"template": .., "title": bool}), or with None
        go back to the app's default. Undoable."""
        naming = clean_naming(naming)
        if naming == self.naming:
            return
        with self._step(label, kind=EDIT_LIBRARY):
            self._touch_state("naming")
            self.naming = naming
            self._forget_names()
        self._emit(Change(names=True))

    def set_global_naming(self, naming):
        """The app's default template (kept in user_data, not in maps)."""
        self.global_naming = clean_naming(naming) or dict(DEFAULT_NAMING)
        self._forget_names()
        self._emit(Change(names=True))

    def _forget_names(self):
        self._template = None
        for sheet in self.sheets.values():
            sheet.names = {}

    # ------------------------------------------------------------ rules
    def set_rules(self, rules, label="Edit rules", merge_key=None):
        """Replace this map's rules (a list of Rule). Undoable (edits with the same
        merge_key, like typing a rule's name, make one step); the rule tags are worked
        out again before the UI hears about it."""
        rules = [r.copy() for r in rules]
        if rules == self.rules:
            return
        with self._step(label, merge_key, kind=EDIT_LIBRARY):
            self._touch_state("rules")
            self.rules = rules
            for r in rules:
                if r.add in self.tags:
                    self._ensure_in_map(r.add)
        self._emit(Change(rules=True))

    def add_rule_copy(self, rule):
        """Add a copy of a library rule to this map. If its tag is missing here (an
        example rule's "coast"), a top-level tag of that name is used, or made as a map
        tag. Returns the copy."""
        r = rule.copy()
        r.source, r.id = rule.source or rule.id, new_rule_id()
        with self._step(f"Add rule {r.name}", kind=EDIT_LIBRARY):
            if r.add not in self.tags:
                name = r.tag_names.get(r.add) or r.name.lower()
                tid = self.find_category(name) or self.create_tag(name, scope=SCOPE_MAP)
                r.tag_names[tid] = r.tag_names.pop(r.add, name)
                r.add = tid
            self._touch_state("rules")
            self.rules.append(r)
            self._ensure_in_map(r.add)
        self._emit(Change(rules=True))
        return r

    def rule(self, rid):
        return next((r for r in self.rules if r.id == rid), None)

    def rules_adding(self, tid):
        return [r for r in self.rules if r.add == tid]

    def set_rule_override(self, hexes, tid, mode, label=None):
        """Keep a rule tag on hexes even if its rule stops matching ("keep"), never let a
        rule add it there ("block"), or let the rules decide again (None)."""
        labels = {"keep": "Keep rule tag", "block": "Block tag on hex", None: "Unblock tag"}
        changed = set()
        with self._step(label or labels[mode], kind=EDIT_TAGS):
            for h in hexes:
                c = self.cells.get(h)
                has_keep, has_block = (tid in c.keep, tid in c.block) if c else (False, False)
                if has_keep == (mode == "keep") and has_block == (mode == "block"):
                    continue
                cell = self._writable_cell(h)
                keep = [t for t in cell.keep if t != tid]
                block = [t for t in cell.block if t != tid]
                cell.keep = keep + [tid] if mode == "keep" else keep
                cell.block = block + [tid] if mode == "block" else block
                self._drop_if_empty(h)
                changed.add(h)
            if mode == "keep" and changed:
                self._ensure_in_map(tid)
        if changed:
            self._cells_changed(changed)
        return changed

    # ------------------------------------------------------------ moving hexes (8.13)
    def move_plan(self, hexes, delta, mode=MOVE):
        """What moving `hexes` of the sheet on screen by `delta` (axial dq, dr) would do,
        as a MovePlan, without doing it. Destinations must be hexes shown on screen.

        Move: the hexes go, the places they leave are blank (below the top Scale they
        show their big hex again) and what was at the destination is lost. Swap: the
        hexes at the destination slide into the places the moved ones leave, along the
        move (a block moved one hex over rotates), so nothing is lost. Duplicate: copies
        go to the destination, the originals stay, and what was there is lost."""
        moved = [h for h in dict.fromkeys(hexes) if h in self.view_set]
        dq, dr = delta
        if not moved or (dq, dr) == (0, 0):
            return MovePlan(mode, (dq, dr), {}, moved, [], [])
        to = {h: (h[0] + dq, h[1] + dr) for h in moved}
        outside = [d for d in to.values() if d not in self.view_set]
        if outside:
            return MovePlan(mode, (dq, dr), {}, moved, [], outside)
        mapping = dict(to)
        src = set(moved)
        if mode == SWAP:
            # A hex at the destination goes back along the move to where the run of
            # moved hexes in front of it starts: that place is left empty.
            for d in to.values():
                if d in src:
                    continue
                a = (d[0] - dq, d[1] - dr)
                while (a[0] - dq, a[1] - dr) in src:
                    a = (a[0] - dq, a[1] - dr)
                mapping[d] = a
            lost = []
        else:
            dests = set(to.values())
            lost = sorted(d for d in dests if (mode == DUPLICATE or d not in src)
                          and self._holds_something(d))
        return MovePlan(mode, (dq, dr), mapping, moved, lost, [])

    def _holds_something(self, h):
        c = self.cells.get(h)
        return c is not None and not c.is_empty()

    def move_hexes(self, hexes, delta, mode=MOVE):
        """Move, swap or duplicate hexes of the sheet on screen (see move_plan), as one
        undo step. Everything a hex holds goes with it: paint and its swatch, hand tags,
        icons, name, notes, fields, attachment, Keep and Block, its "own" flags and its
        links, whose far ends (on any Level) follow it. Rule tags are worked out again
        at both places. A duplicate takes no links (a link joins exactly two hexes).
        Links to a hex whose content is overwritten go from both ends. Returns the
        plan; raises TagError (moving nothing) if a destination is off the map."""
        plan = self.move_plan(hexes, delta, mode)
        if plan.outside:
            raise TagError("Some of the hexes would land off the map, so nothing moved.")
        if not plan.mapping:
            return plan
        layer = self.sheet.layer
        old = {h: self.cells.get(h) for h in set(plan.mapping) | set(plan.mapping.values())}
        if mode == DUPLICATE:
            ends, cleared = {}, set(plan.mapping.values())
        else:
            # Where every link end at a moved hex goes; in a move, links to the hexes
            # overwritten go.
            ends = {(layer, a): (layer, b) for a, b in plan.mapping.items()}
            cleared = set() if mode == SWAP else set(plan.mapping.values()) - set(plan.moved)
        gone = {(layer, h) for h in cleared}

        def relinked(links):
            return [link.replace(end=ends.get(link.end, link.end)) for link in links
                    if link.end not in gone]
        here = set(old)
        with self._step(MOVE_LABELS[mode], kind=EDIT_MOVE):
            # The far ends, on every Level, of links to hexes that move or are lost.
            for lay, h, c in list(self.all_layer_cells()):
                if (lay == layer and h in old) or not any(
                        link.end in ends or link.end in gone for link in c.links):
                    continue
                cell = self._writable_cell(h, lay)
                cell.links = relinked(cell.links)
                self._drop_if_empty(h, lay)
                if lay == layer:
                    here.add(h)
            new = dict(old)
            if mode == MOVE:
                for h in plan.moved:
                    new[h] = None
            for a, b in plan.mapping.items():
                c = old[a].copy() if old[a] is not None else None
                if c is not None and mode == DUPLICATE:
                    c.links = []
                new[b] = c
            cells = self.cells
            for h, c in new.items():
                self._touch_cell(h)
                if c is None:
                    cells.pop(h, None)
                    continue
                c = c.copy()
                c.links = relinked(c.links)
                cells[h] = c
                self._drop_if_empty(h)
            pathed = self._move_paths(layer, plan)
        if pathed:
            self._emit(Change(paths=True))
        self._cells_changed(here | {h for h in pathed if h in self.grid_set})
        return plan

    # ------------------------------------------------------------ paths (9.12)
    def _styles(self):
        """{style id: (route palette, style)}, worked out when needed. A style is found by
        its id in any palette: built in, yours, then the map's, the first one winning."""
        if self._style_index is None:
            index = {}
            for pal in self.all_route_palettes():
                for st in pal.styles:
                    index.setdefault(st.id, (pal, st))
            self._style_index = index
        return self._style_index

    def path_style(self, sid):
        """A route style by id, in any route palette; None if unknown (it is drawn as a
        missing style, path_draw.MISSING_STYLE)."""
        hit = self._styles().get(sid)
        return hit[1] if hit is not None else None

    def route_palette_of(self, sid):
        """The route palette a style is in, or None."""
        hit = self._styles().get(sid)
        return hit[0] if hit is not None else None

    def all_path_styles(self):
        """Every route palette's styles, the palettes in their order."""
        return [st for pal in self.all_route_palettes() for st in pal.styles]

    def path_style_tags(self, sid):
        """The tags a style gives the hexes its paths touch (existing tags only)."""
        st = self.path_style(sid)
        return tuple(t for t in st.tags if t in self.tags) if st is not None else ()

    def _forget_path_index(self, layer=None):
        """Routes changed (of one layer, or any): their index of touched hexes is made
        again when next needed, and their joints (11.03) too."""
        self._vis_cache.clear()
        if layer is None:
            self._path_index = {}
            self._end_index = {}
        else:
            self._path_index.pop(layer, None)
            self._end_index.pop(layer, None)
        self._paths_rev += 1

    def route_topology(self, pointy, layer=None, split_hidden=False):
        """The joints of a layer's routes (route_joints.topology; the sheet on screen's
        by default), kept until its routes or their styles change."""
        layer = layer or self.sheet.layer
        paths = self.sheet_paths(layer)
        styles = {p.style for p in paths}
        looks = tuple(sorted((sid,) + ((st.width, st.shape, st.line, st.color, st.border,
                                        st.border_color) if st is not None else ())
                             for sid in styles for st in (self.path_style(sid),)))
        key = (pointy, self._paths_rev, looks, bool(split_hidden))
        got = self._joints.get(layer)
        if got is None or got[0] != key:
            got = self._joints[layer] = (key, topology(paths, style_lookup(self), pointy,
                                                       self._joint_px.setdefault(layer, {}),
                                                       split_hidden=bool(split_hidden)))
        return got[1]

    def sheet_paths(self, layer=None):
        """The paths of a layer (the sheet on screen's by default), oldest first: the
        order they draw in."""
        layer = layer or self.sheet.layer
        return [p for p in self.paths.values() if p.layer == layer]

    def _paths_here(self):
        """{hex: [path ids]} for the paths of the sheet on screen that touch it."""
        layer = self.sheet.layer
        index = self._path_index.get(layer)
        if index is None:
            index = self._path_index[layer] = {}
            for p in self.sheet_paths(layer):
                for h in p.touched():
                    index.setdefault(h, []).append(p.id)
        return index

    def paths_at(self, h):
        """The paths touching hex h on the sheet on screen (oldest first)."""
        return [self.paths[pid] for pid in self._paths_here().get(h, ())]

    def hex_routes(self, h):
        """The routes of the sheet on screen on hex h, as the hover window lists them
        (11.06): (crossing, bordering, endpoints), each oldest first and each route in
        one list only. Crossing: routes through hexes that cross it, its first and last
        hex included. Bordering: routes between hexes that run along any of its sides
        (the hexes that get a route's tags, S9-39). Endpoints: routes between hexes that
        end at one of its corners without running along any of its sides; a route that
        passes a corner runs along a side of each hex there, so only an end can do this.
        They give the hex no tags."""
        here = self.paths_at(h)
        crossing = [p for p in here if p.kind == THROUGH]
        bordering = [p for p in here if p.kind == BETWEEN]
        layer = self.sheet.layer
        ends = self._end_index.get(layer)
        if ends is None:
            ends = self._end_index[layer] = {}
            for p in self.sheet_paths(layer):
                if p.kind == BETWEEN:
                    for c in set(p.ends()):
                        ends.setdefault(c, []).append(p.id)
        seen = {p.id for p in here}
        corner = []
        for c in hex_corners(h):
            for pid in ends.get(c, ()):
                if pid not in seen:
                    seen.add(pid)
                    corner.append(self.paths[pid])
        if len(corner) > 1:
            order = {p.id: i for i, p in enumerate(self.sheet_paths(layer))}
            corner.sort(key=lambda p: order[p.id])
        return crossing, bordering, corner

    def paths_touching(self, hexes):
        """The paths on the sheet on screen touching any of these hexes, oldest first
        (10.08: the routes near the pointer, without looking at every route)."""
        index = self._paths_here()
        ids = set()
        for h in hexes:
            ids.update(index.get(h, ()))
        if not ids:
            return []
        rank = self._path_rank
        if rank is None or rank[0] is not index:   # worked out with the index
            rank = self._path_rank = (index, {p.id: i for i, p in enumerate(self.sheet_paths())})
        return [self.paths[pid] for pid in sorted(ids, key=rank[1].get)]

    def path_tags(self, h):
        """The tags hex h has from paths that cross it or run along its edges, without
        any blocked on it. Small hexes don't take them from their big hex's paths: a
        path runs along one line, not through every small hex (as icons, 8.10)."""
        pids = self._paths_here().get(h)
        if not pids:
            return ()
        cell = self.cells.get(h)
        block = cell.block if cell is not None else ()
        out = []
        for pid in pids:
            for t in self.path_style_tags(self.paths[pid].style):
                if t not in out and t not in block:
                    out.append(t)
        return tuple(out)

    def path_tag_sources(self, h, tid):
        """The paths that give hex h the tag tid."""
        return [p for p in self.paths_at(h) if tid in self.path_style_tags(p.style)]

    def path_label(self, path):
        """A path for people: its name and style, "Silverrun (River)", or the style's."""
        st = self.path_style(path.style)
        style = st.name if st is not None else "a missing style"
        return f"{path.name} ({style})" if path.name else style

    def _paths_changed(self, layer, hexes):
        """Paths of a layer changed: the hexes they touched or touch now have new tags."""
        self._forget_path_index(layer)
        if layer == self.sheet.layer:
            here = {h for h in hexes if h in self.grid_set}
            self._invalidate_cells(here)
            self._emit(Change(cells=here, paths=True))
        else:
            self._layer_changed(layer)
            self._emit(Change(paths=True))

    def draw_path(self, kind, points, style, start=None, end=None, name=""):
        """Add a path drawn on the sheet on screen, as one undo step. `start` is
        (path id, 0 or -1) when the drag began on that path's first or last point:
        the new points extend it. `end` is the same for where the drag finished: the
        path there is joined on (one path of the same kind). Returns the path's id, or
        None if there is nothing to draw (fewer than two points)."""
        layer = self.sheet.layer
        points = list(points)
        base = self.paths.get(start[0]) if start else None
        other = self.paths.get(end[0]) if end else None
        if base is not None and (base.kind != kind or base.layer != layer):
            base = None
        if other is not None and (other.kind != kind or other.layer != layer or other is base):
            other = None
        label = "Join routes" if other is not None and (base is not None or len(points) > 1) \
            else "Extend route" if base is not None or other is not None else "Draw route"
        if base is None and other is not None:
            # Drawn onto a path's end from elsewhere: that path is extended.
            base, other, start = other, None, end
            points.reverse()
        if base is not None:
            old = list(base.points)
            joined = old + points[1:] if start[1] == -1 else list(reversed(points))[:-1] + old
        else:
            old, joined = [], points
        if other is not None:
            tail = other.points if end[1] == 0 else list(reversed(other.points))
            if base is not None and start[1] == 0:
                joined = list(reversed(joined))
            joined = joined + tail[1:]
        if len(runs(kind, joined)) != 1 or len(joined) < 2 or joined == old:
            return None
        hexes = set(touched(kind, old)) | set(touched(kind, joined))
        with self._step(label, kind=EDIT_PATHS):
            self._touch_state("paths")
            self._style_tags_in_map(style if base is None else base.style)
            if base is None:
                base = Path(new_path_id(), kind, joined, style, name, layer)
                self.paths[base.id] = base
            else:
                base.points = joined
            if other is not None:
                hexes |= set(other.touched())
                del self.paths[other.id]
        self._paths_changed(layer, hexes)
        return base.id

    def cut_paths(self, steps, label="Erase route sections"):
        """Take these steps (frozensets of two points) off the sheet's paths, as one
        undo step (Erase's Alt+drag, 10.09; Stage 9's "Cut route"). A path cut in the
        middle becomes two; a piece of one step or less goes. Returns the paths changed."""
        steps = set(steps)
        layer = self.sheet.layer
        hit = [p for p in self.sheet_paths(layer) if steps & set(segments(p.kind, p.points))]
        if not hit:
            return []
        hexes = set()
        with self._step(label, kind=EDIT_PATHS):
            self._touch_state("paths")
            for p in hit:
                hexes |= set(p.touched())
                pieces, cur = [], [p.points[0]]
                for a, b in zip(p.points, p.points[1:]):
                    if frozenset((a, b)) in steps:
                        pieces.append(cur)
                        cur = [b]
                    else:
                        cur.append(b)
                pieces.append(cur)
                pieces = [x for x in pieces if len(x) > 1]
                if not pieces:
                    del self.paths[p.id]
                    continue
                p.points = pieces[0]
                for extra in pieces[1:]:
                    q = Path(new_path_id(), p.kind, extra, p.style, p.name, layer,
                             hidden=p.hidden)
                    self.paths[q.id] = q
        self._paths_changed(layer, hexes)
        return [p.id for p in hit]

    def _edit_path(self, pid, label, **values):
        p = self.paths[pid]
        if all(getattr(p, k) == v for k, v in values.items()):
            return False
        with self._step(label, kind=EDIT_PATHS):
            self._touch_state("paths")
            for k, v in values.items():
                setattr(p, k, v)
        self._paths_changed(p.layer, set(p.touched()))
        return True

    def rename_path(self, pid, name):
        return self._edit_path(pid, "Rename route", name=(name or "").strip())

    def restyle_path(self, pid, style):
        if self.paths[pid].style == style:
            return False
        with self._step("Change route style", kind=EDIT_PATHS):
            self._style_tags_in_map(style)
            return self._edit_path(pid, "Change route style", style=style)

    def set_path_hidden(self, pid, hidden):
        """Hide or show a single route for players."""
        hidden = bool(hidden)
        label = "Hide route from players" if hidden else "Show route to players"
        return self._edit_path(pid, label, hidden=hidden)

    def _style_tags_in_map(self, sid):
        """A style's tags become part of the map that uses it, as a swatch's do."""
        for t in self.path_style_tags(sid):
            self._ensure_in_map(t)

    def delete_path(self, pid):
        p = self.paths.get(pid)
        if p is None:
            return False
        with self._step("Delete route", kind=EDIT_PATHS):
            self._touch_state("paths")
            del self.paths[pid]
        self._paths_changed(p.layer, set(p.touched()))
        return True

    def _drop_paths(self, gone):
        """Delete the paths whose layer `gone(layer)` says goes (inside an undo step)."""
        drop = [pid for pid, p in self.paths.items() if p.layer is not None and gone(p.layer)]
        if drop:
            self._touch_state("paths")
            for pid in drop:
                del self.paths[pid]
            self._forget_path_index()

    def _move_paths(self, layer, plan):
        """Paths with the hexes Move takes (8.13, 9.12): a path all of whose touched
        hexes move goes with them (Duplicate copies it); any other stays as it is. In
        a swap, a path wholly in the hexes at the destination goes the other way.
        Returns the hexes whose path tags changed (inside the undo step)."""
        dq, dr = plan.delta
        moved = set(plan.moved)
        back = set(plan.mapping) - moved if plan.mode == SWAP else set()
        hexes = set()
        for p in self.sheet_paths(layer):
            hit = set(p.touched())
            step = (dq, dr) if hit <= moved else (-dq, -dr) if back and hit <= back else None
            if step is None:
                continue
            self._touch_state("paths")
            pts = [(pt[0] + step[0], pt[1] + step[1]) + tuple(pt[2:]) for pt in p.points]
            if plan.mode == DUPLICATE:
                q = Path(new_path_id(), p.kind, pts, p.style, p.name, layer, hidden=p.hidden)
                self.paths[q.id] = q
            else:
                p.points = pts
            hexes |= hit | set(touched(p.kind, pts))
        if hexes:
            self._forget_path_index(layer)
        return hexes

    def _remap_paths(self, paths, at):
        """Paths after the grid turned (`at(scale, hex)` says where a hex went): a
        corner is where its three hexes went, when they still meet; a path whose
        points no longer follow on is split, and pieces too short go."""
        out = {}
        for p in paths.values():
            scale = p.layer[1] if p.layer else 0
            if p.kind == THROUGH:
                pts = [at(scale, pt) for pt in p.points]
            else:
                pts = [corner_of([at(scale, h) for h in corner_hexes(pt)]) for pt in p.points]
            pieces = runs(p.kind, [pt for pt in pts if pt is not None])
            for i, piece in enumerate(pieces):
                q = p.copy()
                q.points = piece
                if i:
                    q.id = new_path_id()
                out[q.id] = q
        return out

    # ------------------------------------------------------------ route palettes (10.06)
    def all_route_palettes(self):
        """The built-in route palettes, then yours, then the ones that came with this map."""
        mine = [p for p in self.route_palettes if p.scope == STYLE_GLOBAL]
        theirs = [p for p in self.route_palettes if p.scope != STYLE_GLOBAL]
        return list(BUILTIN_ROUTE_PALETTES) + mine + theirs

    def route_palette(self, pid):
        return next((p for p in self.all_route_palettes() if p.id == pid), None)

    def _own_route_palette(self, pid):
        if pid in BUILTIN_ROUTE_IDS:
            raise TagError("Built-in route palettes can't be changed. Copy one to edit it.")
        pal = next((p for p in self.route_palettes if p.id == pid), None)
        if pal is None:
            raise TagError("That route palette no longer exists.")
        return pal

    def _own_style(self, sid):
        """(palette, style) for a style you can change: yours, or the map's."""
        pal = self.route_palette_of(sid)
        if pal is None or pal.builtin:
            raise TagError("The built-in route styles can't be changed. Duplicate one to "
                           "make a copy you can edit.")
        return pal, pal.style(sid)

    def _routes_step(self):
        """Start a route palette edit: note them for undo (the style index goes too)."""
        self._touch_state("route_palettes")
        self._style_index = None

    def _routes_changed(self, sid=None):
        """Route palettes changed: their styles' tags may have too, so the hexes' tags
        are worked out again; the routes are drawn again, and yours saved. A style's
        tags join the map when its routes are in it."""
        self._style_index = None
        if sid is not None and any(p.style == sid for p in self.paths.values()):
            self._style_tags_in_map(sid)
        self._emit(Change(paths=True, route_palettes=True))

    def _default_route_palette(self):
        """Where a style goes when no palette is named: the first of your route palettes,
        or a new "My Routes" (inside the undo step)."""
        pal = next((p for p in self.route_palettes if p.scope == STYLE_GLOBAL), None)
        if pal is None:
            pal = RoutePalette(new_route_palette_id(), MY_ROUTES)
            self.route_palettes.append(pal)
        return pal

    @staticmethod
    def _style_name(pal, name, skip=None):
        """A style's name, made unique in its palette ("River 2"). Twins and copies in
        other palettes may share names (Muted Overworld Routes has a River too)."""
        name = (name or "").strip() or "Route"
        taken = {st.name.casefold() for st in pal.styles if st.id != skip}
        base, n = name, 2
        while name.casefold() in taken:
            name, n = f"{base} {n}", n + 1
        return name

    def _fresh_styles(self, styles):
        """Copies of styles for a palette of yours: new ids, so routes drawn with the
        originals keep them; tags that no longer exist dropped."""
        out = []
        for st in styles:
            st = st.copy()
            st.id, st.builtin, st.scope = new_style_id(), False, STYLE_GLOBAL
            st.tags = [t for t in st.tags if t in self.tags]
            out.append(st)
        return out

    def create_route_palette(self, name, styles=(), label="New route palette"):
        """A route palette of yours (one undo step), holding copies of `styles` with new
        ids. Returns its id."""
        pid = new_route_palette_id()
        with self._step(label, kind=EDIT_PATH_STYLES):
            self._routes_step()
            self.route_palettes.append(RoutePalette(pid, (name or "").strip() or MY_ROUTES,
                                                    self._fresh_styles(styles)))
        self._routes_changed()
        return pid

    def duplicate_route_palette(self, pid, name=None):
        """An editable copy of a route palette, built in or not: "Overworld Routes
        (copy)" unless `name` says. Its styles get new ids."""
        src = self.route_palette(pid)
        return self.create_route_palette(name or f"{src.name} (copy)", src.styles,
                                         "Duplicate route palette")

    def rename_route_palette(self, pid, name):
        pal = self._own_route_palette(pid)
        name = (name or "").strip()
        if not name or name == pal.name:
            return False
        with self._step("Rename route palette", kind=EDIT_PATH_STYLES):
            self._routes_step()
            pal.name = name
        self._routes_changed()
        return True

    def move_route_palette(self, pid, delta):
        """Move one of your route palettes up or down among yours (the built-ins stay
        first; the map's stay last)."""
        pal = self._own_route_palette(pid)
        same = [p for p in self.route_palettes if p.scope == pal.scope]
        i = same.index(pal)
        if not 0 <= i + delta < len(same):
            return False
        with self._step("Reorder route palettes", kind=EDIT_PATH_STYLES):
            self._routes_step()
            other = same[i + delta]
            a, b = self.route_palettes.index(pal), self.route_palettes.index(other)
            self.route_palettes[a], self.route_palettes[b] = other, pal
        self._routes_changed()
        return True

    def route_palette_usage(self, pid):
        """How many routes, on every Level and Scale, are drawn with a palette's styles."""
        pal = self.route_palette(pid)
        ids = {st.id for st in pal.styles} if pal is not None else set()
        return sum(1 for p in self.paths.values() if p.style in ids)

    def delete_route_palette(self, pid, replacement=DEFAULT_STYLE):
        """Delete one of your route palettes, or one that came with this map. Routes drawn
        with its styles are drawn with `replacement` (River) from then on, as when a
        style is deleted (S9-48). One undo step; returns how many routes changed."""
        pal = self._own_route_palette(pid)
        ids = {st.id for st in pal.styles}
        used = [p for p in self.paths.values() if p.style in ids]
        with self._step("Delete route palette", kind=EDIT_PATH_STYLES):
            self._routes_step()
            if used:
                self._touch_state("paths")
                for p in used:
                    p.style = replacement
                self._forget_path_index()
            self.route_palettes.remove(pal)
        if used:
            self._invalidate_cells({h for p in used for h in p.touched()})
        self._routes_changed()
        return len(used)

    def promote_route_palette(self, pid):
        """Keep a route palette that came with this map among your own."""
        pal = self._own_route_palette(pid)
        if pal.scope == STYLE_GLOBAL:
            return False
        with self._step("Add route palette to mine", kind=EDIT_PATH_STYLES):
            self._routes_step()
            self.route_palettes.remove(pal)
            pal.scope = STYLE_GLOBAL
            for st in pal.styles:
                st.scope = STYLE_GLOBAL
            self.route_palettes.append(pal)
        self._routes_changed()
        return True

    def create_path_style(self, name, pid=None, index=None, label="New route style",
                          **values):
        """Add a style to one of your route palettes (one undo step), at the end of its
        strip unless `index` says; with no palette named, to the first of yours (a new
        "My Routes" if you have none). `values` are PathStyle's: color, width, line,
        shape, border, border_color, placement, tags. Returns its id."""
        pal = self._own_route_palette(pid) if pid is not None else None
        with self._step(label, kind=EDIT_PATH_STYLES):
            self._routes_step()
            pal = pal or self._default_route_palette()
            st = PathStyle(new_style_id(), self._style_name(pal, name), **values)
            st.tags = [t for t in st.tags if t in self.tags]
            if index is None:
                pal.styles.append(st)
            else:
                pal.styles.insert(index, st)
        self._routes_changed()
        return st.id

    def update_path_style(self, sid, label="Edit route style", **values):
        """Change one of your styles: every route drawn with it changes (one undo step)."""
        pal, st = self._own_style(sid)
        merged = dict(st.to_dict(), **values)
        if "name" in values:
            merged["name"] = self._style_name(pal, values["name"], skip=sid)
        new = PathStyle.from_dict(merged, scope=st.scope)
        new.tags = [t for t in new.tags if t in self.tags]
        if new == st:
            return False
        with self._step(label, kind=EDIT_PATH_STYLES):
            self._routes_step()
            pal.styles[pal.styles.index(st)] = new
        self._routes_changed(sid)
        return True

    def rename_path_style(self, sid, name):
        return self.update_path_style(sid, "Rename route style", name=name)

    def duplicate_path_style(self, sid, pid=None):
        """An editable copy of a style, built in or not ("River (copy)"), at the end of
        palette `pid`; with none named, of the style's own palette when it is yours,
        else of the first of yours (a new "My Routes" if you have none)."""
        src = self.path_style(sid)
        home = self.route_palette_of(sid)
        pal = self._own_route_palette(pid) if pid is not None else \
            home if home is not None and not home.builtin else None
        with self._step("Duplicate route style", kind=EDIT_PATH_STYLES):
            self._routes_step()
            pal = pal or self._default_route_palette()
            st = self._fresh_styles([src])[0]
            st.name = self._style_name(pal, f"{src.name} (copy)")
            pal.styles.append(st)
        self._routes_changed()
        return st.id

    def move_path_style(self, sid, delta):
        """Move one of your styles along its palette's strip."""
        pal, st = self._own_style(sid)
        i = pal.styles.index(st)
        if not 0 <= i + delta < len(pal.styles):
            return False
        with self._step("Reorder route styles", kind=EDIT_PATH_STYLES):
            self._routes_step()
            sts = pal.styles
            sts[i], sts[i + delta] = sts[i + delta], sts[i]
        self._routes_changed()
        return True

    def path_style_usage(self, sid):
        """How many routes, on every Level and Scale, are drawn with a style."""
        return sum(1 for p in self.paths.values() if p.style == sid)

    def delete_path_style(self, sid, replacement=DEFAULT_STYLE):
        """Delete one of your styles; the routes drawn with it are drawn with
        `replacement` (River) from then on. One undo step."""
        pal, st = self._own_style(sid)
        used = [p for p in self.paths.values() if p.style == sid]
        with self._step("Delete route style", kind=EDIT_PATH_STYLES):
            self._routes_step()
            if used:
                self._touch_state("paths")
                for p in used:
                    p.style = replacement
                self._forget_path_index()
            pal.styles.remove(st)
        if used:
            self._invalidate_cells({h for p in used for h in p.touched()})
        self._routes_changed()
        return len(used)

    def global_route_palettes_for_save(self):
        return [p.copy() for p in self.route_palettes if p.scope == STYLE_GLOBAL]

    def map_route_palettes_for_save(self):
        """Copies of the route palettes, not built in, whose styles this map's routes use
        (S3-2)."""
        used = {p.style for p in self.paths.values()}
        return [p.copy() for p in self.route_palettes if any(st.id in used for st in p.styles)]

    def map_path_styles_for_save(self):
        """Stage 9's "path_styles": copies of every style the routes use but Stage 9's
        four built-ins, so Stage 9 draws the map the same (10.06)."""
        used = {p.style for p in self.paths.values()}
        out = []
        for sid in sorted(used):
            st = self.path_style(sid)
            if st is not None and sid not in STAGE9_STYLE_IDS:
                st = st.copy()
                st.scope = STYLE_MAP
                out.append(st)
        return out

    # ------------------------------------------------------------ movement
    def default_cost(self):
        """What a hex costs to enter when none of its tags sets a cost."""
        return self.movement.get("default_cost", DEFAULT_COST)

    def set_default_cost(self, value):
        value = clean_map_movement({"default_cost": value}).get("default_cost", DEFAULT_COST)
        if value == self.default_cost():
            return
        with self._step("Change default movement cost", kind=EDIT_LIBRARY):
            self._touch_state("movement")
            self.movement = dict(self.movement, default_cost=value)
            for sheet in self.sheets.values():
                sheet.movement_cache.clear()
        self._emit(Change(tags=True))

    def hex_cost(self, h):
        """The cost of entering h, or None if it is impassable."""
        return self.movement_cache.cost(h)

    # ------------------------------------------------------------ load / save
    def load(self, data):
        """Replace the map with `data`. The global library stays loaded.

        For library tags that this computer's library already has, the library's
        definition wins; the copy in the map is only used when the library lacks it.
        """
        self._tx = self._rule_session = None
        self.tags = {tid: t for tid, t in self.tags.items()
                     if t.scope == SCOPE_LIBRARY and t.in_library}
        in_map = set()
        for t in data.tags:
            if t.id in self.tags:
                in_map.add(t.id)
                # Keep keys a newer version stored on the map's copy (a Stage 2 icon,
                # say) so they are written back when this map is saved.
                local = self.tags[t.id]
                for k, v in t.extra.items():
                    local.extra.setdefault(k, v)
                continue
            if t.scope == SCOPE_LIBRARY:
                t.in_library = False
                in_map.add(t.id)
            self.tags[t.id] = t
        self._fix_parents()
        self.in_map = in_map
        self.palettes = [p for p in self.palettes if p.scope == SCOPE_GLOBAL]
        known = {p.id for p in self.palettes}
        self.map_palettes = set()
        for p in data.palettes:
            if p.id in BUILTIN_IDS:
                continue
            if p.id not in known:   # a palette from another computer: keep it with the map
                p.scope = "map"
                self.palettes.append(p)
            self.map_palettes.add(p.id)
        active = data.active_palette
        self.active_palette = active if self.palette(active) is not None else DEFAULT_PALETTE
        # Icon palettes the same way (8.09): yours win over the map's copies.
        self.icon_palettes = [p for p in self.icon_palettes if p.scope == SCOPE_GLOBAL]
        known = {p.id for p in self.icon_palettes}
        self.map_icon_palettes = set()
        for p in data.icon_palettes:
            if p.id in BUILTIN_ICON_IDS:
                continue
            if p.id not in known:
                p.scope = "map"
                self.icon_palettes.append(p)
            self.map_icon_palettes.add(p.id)
        self._icon_index = None
        active = data.active_icon_palette
        self.active_icon_palette = active if self.icon_palette(active) is not None \
            else DEFAULT_ICON_PALETTE
        self.levels = [lv.copy() for lv in data.levels]
        self.level_views = {lid: v.copy() for lid, v in data.level_views.items()}
        self._hidden_others = []
        self.images = [im.copy() for im in data.images]
        self.image_views = {iid: v.copy() for iid, v in data.image_views.items()}
        # Paths (9.12): a path without a Level is the Surface's. Path styles as palettes:
        # yours win over the map's copies; a style only the map has comes with it.
        self.paths = {}
        for p in data.paths:
            p = p.copy()
            p.layer = p.layer or (SURFACE, 0)
            self.paths[p.id] = p
        self._forget_path_index()
        # Route palettes (10.06) as palettes: yours win over the map's copies; one only
        # the map has comes with it. A Stage 9 map's style copies ("path_styles") that no
        # palette has (from another computer) come in one palette of the map's own.
        self.route_palettes = [p for p in self.route_palettes if p.scope == STYLE_GLOBAL]
        known = {p.id for p in self.route_palettes} | BUILTIN_ROUTE_IDS
        for p in data.route_palettes:
            if p.id not in known:
                p = p.copy()
                p.scope = STYLE_MAP
                self.route_palettes.append(p)
                known.add(p.id)
        self._style_index = None
        loose = {}
        for st in data.path_styles:
            if st.id not in self._styles():
                loose.setdefault(st.id, st.copy())
        if loose:
            self.route_palettes.append(RoutePalette(new_route_palette_id(), MAP_ROUTES,
                                                    list(loose.values()), scope=STYLE_MAP))
            self._style_index = None
        self.image_data = {name[len(IMAGE_PREFIX):]: b for name, b in data.assets.items()
                           if name.startswith(IMAGE_PREFIX)}
        self.scales = [sc.copy() for sc in data.scales]
        self.base = max(0, min(len(self.scales) - 1, data.base))
        self._forget_scale_shapes()
        self.layers = {(lv.id, 0): {} for lv in self.levels}
        self.layers.update((key, dict(cells)) for key, cells in data.layers.items())
        self.layers[(SURFACE, 0)] = dict(data.cells)
        self.sheets = {}
        self.sheet = self._sheet((SURFACE, 0))
        self.sheet.stale = False
        self.grid = data.grid
        self.rules = [r.copy() for r in data.rules]
        self.field_rules = [r.copy() for r in data.field_rules]
        self.naming = clean_naming(data.naming)
        self.movement = clean_map_movement(data.movement)
        self.player_view = clean_player_view(data.player_view, self.levels, self.top_scale,
                                             self.bottom_scale)
        self.player_layer = data.player_layer.copy()
        self._vis_cache = {}
        self.extra = dict(data.extra)
        self.assets = dict(data.assets)
        self._invalidate_tags()
        # Warm and cold ocean come off the map (11.01); the map counts as changed, so
        # saving keeps that, and undo doesn't reach back past opening it.
        dropped = self.drop_removed_tags()
        self._rebuild_grid()
        self._normalize_membership(data.priority)
        self.history.clear()
        self._saved_id = 0
        self._untracked_dirty = dropped
        self._emit(Change(reset=True, tags=True, priority=True, history=True, palettes=True,
                          icon_palettes=True))

    def new_map(self, grid=None):
        self.load(MapData(grid=grid or GridSpec()))

    def clone(self):
        """Return an isolated copy of this Document for Hold mode (16.05)."""
        from . import storage
        lib_tags = [t.copy() for t in self.tags.values()
                    if t.scope == SCOPE_LIBRARY and t.in_library]
        ipals = [p for p in self.icon_palettes if p.scope == SCOPE_GLOBAL]
        pals = [p for p in self.palettes if p.scope == SCOPE_GLOBAL]
        rpals = [p for p in self.route_palettes if p.scope == STYLE_GLOBAL]
        copy_doc = Document(lib_tags, ipals, pals, rpals)
        copy_doc.global_naming = dict(self.global_naming)
        copy_doc.images_other_scales = self.images_other_scales
        copy_doc.hide_around = self.hide_around
        copy_doc.image_data = dict(self.image_data)
        md = storage.dict_to_mapdata(storage.map_to_dict(self), dict(self.assets))
        copy_doc.load(md)
        copy_doc._activate(self.sheet.key)
        return copy_doc

    def _normalize_membership(self, priority):
        """Make in_map and priority consistent after loading: every tag used on a hex,
        every ancestor of an in-map tag, and every map-only tag is in the map, and the
        priority list holds exactly the in-map tags."""
        wanted = set(self.in_map) | {t for t, tag in self.tags.items() if tag.scope == SCOPE_MAP}
        for _layer, _h, c in self.all_layer_cells():
            wanted.update(t for t in c.tags + c.keep if t in self.tags)
        wanted.update(r.add for r in self.rules if r.add in self.tags)
        for t in list(wanted):
            wanted.update(self.lineage(t))
        self.in_map = {t for t in wanted if self.tags[t].scope == SCOPE_LIBRARY}
        order, seen = [], set()
        for t in priority:
            if t in wanted and t not in seen:
                order.append(t)
                seen.add(t)
        order.extend(t for t in self.walk() if t in wanted and t not in seen)
        self.priority = order
        self._prio_index = None

    def drop_removed_tags(self, yours=False):
        """Take the tags that left the starter set in 11.01 (REMOVED_TAGS: warm and cold
        ocean), and every tag under them, off what this document holds, unless this
        computer's library still has them: the map's copies of the tags, every hex on
        every Level and Scale (their tags, kept and blocked rule tags, the values of the
        fields those tags gave, and the tags their icons carry), the tags of the map's
        own swatch, icon and route palettes, and with `yours` also of your own palettes.
        Rules keep naming them, so they show as missing tags. Not an undo step: it is
        run when a map is opened (Document.load) and on your palettes at start. Returns
        whether anything changed."""
        gone = {t for t in REMOVED_TAGS
                if not (t in self.tags and self.tags[t].scope == SCOPE_LIBRARY
                        and self.tags[t].in_library)}
        under = {}
        for tid, tag in self.tags.items():
            under.setdefault(tag.parent, []).append(tid)
        stack = [t for t in gone if t in self.tags]
        while stack:
            for child in under.get(stack.pop(), ()):
                if child not in gone:
                    gone.add(child)
                    stack.append(child)
        if not gone:
            return False
        changed = False
        fields = {f.id for t in gone if t in self.tags for f in self.tags[t].fields}
        for t in gone:
            if self.tags.pop(t, None) is not None:
                changed = True
        self.in_map -= gone

        def strip(ids):
            kept = [t for t in ids if t not in gone]
            return kept, len(kept) != len(ids)

        def strip_icons(icons):
            out, any_cut = [], False
            for icon in icons:
                kept, cut = strip(icon.carried_tags)
                if cut:
                    icon = icon.copy()
                    if kept:
                        icon.extra[ICON_TAGS] = kept
                    else:
                        icon.extra.pop(ICON_TAGS, None)
                    any_cut = True
                out.append(icon)
            return out, any_cut

        for key, cells in self.layers.items():
            for h, c in list(cells.items()):
                tags, a = strip(c.tags)
                keep, b = strip(c.keep)
                block, d = strip(c.block)
                icons, e = strip_icons(c.icons)
                f = bool(fields & set(c.fields))
                if not (a or b or d or e or f):
                    continue
                c = c.copy()   # the cells may be shared with the MapData read
                c.tags, c.keep, c.block, c.icons = tags, keep, block, icons
                for fid in fields:
                    c.fields.pop(fid, None)
                if c.is_empty():
                    del cells[h]
                else:
                    cells[h] = c
                changed = True
        scopes = {"map", SCOPE_GLOBAL} if yours else {"map"}
        for pal in self.palettes:
            if pal.builtin or pal.scope not in scopes:
                continue
            for i, sw in enumerate(pal.swatches):
                tags, a = strip(sw.tags)
                icons, b = strip_icons(sw.icons)
                if a or b:
                    sw = sw.copy()
                    sw.tags, sw.icons = tags, icons
                    pal.swatches[i] = sw
                    changed = True
        for pal in self.icon_palettes:
            if pal.builtin or pal.scope not in scopes:
                continue
            icons, cut = strip_icons(pal.icons)
            if cut:
                pal.icons = icons
                self._icon_index = None
                changed = True
        for pal in self.route_palettes:
            if pal.builtin or pal.scope not in {STYLE_MAP} | ({STYLE_GLOBAL} if yours else set()):
                continue
            for i, st in enumerate(pal.styles):
                tags, cut = strip(st.tags)
                if cut:
                    st = st.copy()
                    st.tags = tags
                    pal.styles[i] = st
                    self._style_index = None
                    changed = True
        # A rule testing one of them names it (the rules window lists it as missing).
        for r in self.rules:
            for t in r.tags():
                if t in REMOVED_TAGS and t not in r.tag_names:
                    r.tag_names[t] = REMOVED_TAGS[t]
        if changed:
            self._invalidate_tags()
        return changed

    def map_tags_for_save(self):
        """Copies of every tag the map file should carry: map-only tags and the
        library tags that belong to this map, in tree order."""
        return [self.tags[t].copy() for t in self.walk() if self.is_in_map(t)]

    def library_tags_for_save(self):
        return [self.tags[t].copy() for t in self.walk() if self.is_library_tag(t)]

    # ------------------------------------------------------------ players' view (16.01)
    def for_sight(self, sight):
        """This document's active sheet rebuilt for `sight` (returns self for the DM)."""
        if sight.everything:
            return self
        from .visibility import visible_doc
        return visible_doc(self, sight)

    def player_view_for_save(self):
        """Players' view settings for map.json, or None when equal to map defaults."""
        pv = clean_player_view(self.player_view, self.levels, self.top_scale, self.bottom_scale)
        if pv == default_player_view(self.levels, self.top_scale):
            return None
        return pv

    def _edit_player_view(self, label, fn):
        with self._step(label, kind=EDIT_PLAYER_VIEW):
            self._touch_state("player_view")
            pv = copy.deepcopy(self.player_view)
            changed = fn(pv)
            if not changed:
                return False
            self.player_view = pv
        self._emit(Change(player_view=True))
        return True

    def set_player_hide(self, kind, hidden):
        """Hide or show all routes, icons, portals or image layers for players."""
        if kind not in _HIDE_KINDS:
            raise TagError(f"Unknown kind: {kind}")
        hidden = bool(hidden)
        names = {"routes": "routes", "icons": "icons", "portals": "portals",
                 "image_layers": "image layers"}
        label = f"{'Hide' if hidden else 'Show'} {names[kind]} {'from' if hidden else 'to'} players"

        def apply(pv):
            cur = set(pv["hide"])
            if (kind in cur) == hidden:
                return False
            if hidden:
                cur.add(kind)
            else:
                cur.discard(kind)
            pv["hide"] = [k for k in _HIDE_KINDS if k in cur]
            return True
        return self._edit_player_view(label, apply)

    def set_player_hover(self, section, shown):
        """Turn a players' hover window section on or off."""
        if section not in _HOVER_SECTIONS:
            raise TagError(f"Unknown hover section: {section}")
        shown = bool(shown)
        label = f"{'Show' if shown else 'Hide'} {section} in players' hover"

        def apply(pv):
            cur = set(pv["hover"])
            if (section in cur) == shown:
                return False
            if shown:
                cur.add(section)
            else:
                cur.discard(section)
            pv["hover"] = [k for k in _HOVER_SECTIONS if k in cur]
            return True
        return self._edit_player_view(label, apply)

    def set_player_level(self, lid, opened):
        """Open or close a Level for players."""
        if self.level(lid) is None:
            raise TagError("That Level isn't on this map.")
        opened = bool(opened)
        lv = self.level(lid)
        label = f"{'Open' if opened else 'Close'} {lv.name} for players"

        def apply(pv):
            cur = list(pv["levels"])
            if (lid in cur) == opened:
                return False
            if opened:
                order = {x.id: i for i, x in enumerate(self.levels)}
                cur.append(lid)
                pv["levels"] = sorted(set(cur), key=lambda x: order.get(x, 0))
            else:
                if len(cur) <= 1:
                    raise TagError("At least one Level must stay open to players.")
                pv["levels"] = [x for x in cur if x != lid]
            return True
        return self._edit_player_view(label, apply)

    def set_player_scale(self, scale, opened):
        """Open or close a Scale for players."""
        if not self.has_scale(scale):
            raise TagError("That Scale isn't on this map.")
        opened = bool(opened)
        sc = self.scale_of(scale)
        label = f"{'Open' if opened else 'Close'} {sc.name} for players"

        def apply(pv):
            cur = list(pv["scales"])
            if (scale in cur) == opened:
                return False
            if opened:
                pv["scales"] = sorted(set(cur) | {scale})
            else:
                if len(cur) <= 1:
                    raise TagError("At least one Scale must stay open to players.")
                pv["scales"] = [x for x in cur if x != scale]
            return True
        return self._edit_player_view(label, apply)

    @staticmethod
    def _player_name(name):
        clean = clean_player_name(name)
        if not clean:
            raise TagError("A player needs a name.")
        if len(clean) > MAX_PLAYER_NAME:
            raise TagError(f"A player's name can be at most {MAX_PLAYER_NAME} characters.")
        if clean.casefold() in _NOT_PLAYERS:
            raise TagError(f"A player can't be named {clean}.")
        return clean

    def add_player(self, name):
        """Add a player name to the map's players list."""
        clean = self._player_name(name)
        if any(p.casefold() == clean.casefold() for p in self.player_view["players"]):
            raise TagError(f"There is already a player named {clean}.")

        def apply(pv):
            pv["players"].append(clean)
            return True
        return self._edit_player_view(f"Add player {clean}", apply)

    def rename_player(self, old_name, new_name):
        """Rename a player in the map's players list."""
        clean = self._player_name(new_name)
        players = self.player_view["players"]
        if old_name not in players:
            raise TagError("That player isn't on this map.")
        if old_name == clean:
            return False
        if any(p != old_name and p.casefold() == clean.casefold() for p in players):
            raise TagError(f"There is already a player named {clean}.")

        tokens_touched = False
        with self._step(f"Rename player {old_name}", kind=EDIT_PLAYER_VIEW):
            self._touch_state("player_view")
            pv = copy.deepcopy(self.player_view)
            i = pv["players"].index(old_name)
            pv["players"][i] = clean
            self.player_view = pv
            if any(old_name in t.owners for t in self.player_layer.tokens):
                self._touch_state("player_layer")
                pl = self.player_layer.copy()
                for t in pl.tokens:
                    if old_name in t.owners:
                        t.owners = [clean if o == old_name else o for o in t.owners]
                self.player_layer = pl
                tokens_touched = True
        self._emit(Change(player_view=True, tokens=tokens_touched))
        return True

    def remove_player(self, name):
        """Remove a player name from the map's players list."""
        if name not in self.player_view["players"]:
            return False
        tokens_touched = False
        with self._step(f"Remove player {name}", kind=EDIT_PLAYER_VIEW):
            self._touch_state("player_view")
            pv = copy.deepcopy(self.player_view)
            pv["players"] = [p for p in pv["players"] if p != name]
            self.player_view = pv
            if any(name in t.owners for t in self.player_layer.tokens):
                self._touch_state("player_layer")
                pl = self.player_layer.copy()
                for t in pl.tokens:
                    if name in t.owners:
                        t.owners = [o for o in t.owners if o != name]
                self.player_layer = pl
                tokens_touched = True
        self._emit(Change(player_view=True, tokens=tokens_touched))
        return True

    # ------------------------------------------------------------ tokens & player layer (16.04)
    def tokens_on_sheet(self, layer=None):
        """All tokens on `layer` (level, scale), oldest first."""
        level, scale = layer if layer is not None else self.sheet.layer
        return self.player_layer.tokens_on(level, scale)

    def tokens_at(self, h, layer=None):
        """All tokens at hex `h` on `layer` (level, scale)."""
        level, scale = layer if layer is not None else self.sheet.layer
        return self.player_layer.tokens_at(level, scale, h)

    def token(self, tid):
        return self.player_layer.token(tid)

    def place_token(self, name, icon, h, owners=(), everyone=True, hidden=False,
                    level=None, scale=None):
        """Place a new token on the map and return its id."""
        clean = (name or "").strip()
        if not clean:
            raise TagError("A token needs a name.")
        level = self.sheet.level if level is None else str(level)
        scale = self.sheet.scale if scale is None else int(scale)
        h = (int(h[0]), int(h[1]))
        if isinstance(icon, dict):
            icon = Icon.from_dict(icon)
        if not isinstance(icon, Icon):
            raise TagError("A token needs a look.")
        tok = Token(new_token_id(), clean, icon, level, scale, h,
                    owners=owners, everyone=everyone, hidden=hidden)
        with self._step(f"Place token {clean}", kind=EDIT_TOKENS):
            self._touch_state("player_layer")
            pl = self.player_layer.copy()
            pl.tokens.append(tok)
            self.player_layer = pl
        self._emit(Change(tokens=True))
        return tok.id

    def move_token(self, tid, h):
        """Move token `tid` to hex `h` on its Level and Scale."""
        cur = self.player_layer.token(tid)
        if cur is None:
            raise TagError("That token isn't on this map.")
        nh = (int(h[0]), int(h[1]))
        if cur.h == nh:
            return False
        with self._step(f"Move token {cur.name}", kind=EDIT_TOKENS):
            self._touch_state("player_layer")
            pl = self.player_layer.copy()
            pl.token(tid).h = nh
            self.player_layer = pl
        self._emit(Change(tokens=True))
        return True

    def edit_token(self, tid, name=None, owners=None, everyone=None, icon=None, hidden=None):
        """Edit a token's name, owners, look, or hidden state."""
        cur = self.player_layer.token(tid)
        if cur is None:
            raise TagError("That token isn't on this map.")
        new_name = cur.name if name is None else (name or "").strip()
        if not new_name:
            raise TagError("A token needs a name.")
        new_owners = cur.owners if owners is None else list(dict.fromkeys(str(o) for o in owners if o))
        new_every = cur.everyone if everyone is None else bool(everyone)
        new_hidden = cur.hidden if hidden is None else bool(hidden)
        if icon is None:
            new_icon = cur.icon.copy()
        elif isinstance(icon, dict):
            new_icon = Icon.from_dict(icon)
        elif isinstance(icon, Icon):
            new_icon = icon.copy()
        else:
            raise TagError("A token needs a look.")
        if (new_name == cur.name and new_owners == cur.owners and new_every == cur.everyone
                and new_hidden == cur.hidden and new_icon.to_dict() == cur.icon.to_dict()):
            return False
        with self._step(f"Edit token {new_name}", kind=EDIT_TOKENS):
            self._touch_state("player_layer")
            pl = self.player_layer.copy()
            tok = pl.token(tid)
            tok.name = new_name
            tok.owners = new_owners
            tok.everyone = new_every
            tok.hidden = new_hidden
            tok.icon = new_icon
            self.player_layer = pl
        self._emit(Change(tokens=True))
        return True

    def set_token_hidden(self, tid, hidden):
        """Hide or show a token for players."""
        cur = self.player_layer.token(tid)
        if cur is None:
            raise TagError("That token isn't on this map.")
        hidden = bool(hidden)
        if cur.hidden == hidden:
            return False
        label = "Hide token from players" if hidden else "Show token to players"
        with self._step(label, kind=EDIT_TOKENS):
            self._touch_state("player_layer")
            pl = self.player_layer.copy()
            pl.token(tid).hidden = hidden
            self.player_layer = pl
        self._emit(Change(tokens=True))
        return True

    def delete_token(self, tid):
        """Remove a token from the map."""
        cur = self.player_layer.token(tid)
        if cur is None:
            return False
        with self._step(f"Delete token {cur.name}", kind=EDIT_TOKENS):
            self._touch_state("player_layer")
            pl = self.player_layer.copy()
            pl.tokens = [t for t in pl.tokens if t.id != tid]
            self.player_layer = pl
        self._emit(Change(tokens=True))
        return True

    def clear_player_layer(self):
        """Remove everything on the player layer (tokens, chat, explored, characters)."""
        if self.player_layer.is_empty():
            return False
        with self._step("Clear player layer", kind=EDIT_TOKENS):
            self._touch_state("player_layer")
            self.player_layer = PlayerLayer()
        self._emit(Change(tokens=True))
        return True


# ---------------------------------------------------------------------------
# Selection
# ---------------------------------------------------------------------------
class Selection:
    """Selected hexes, plus the anchor: the hex clicked last, which the
    neighbor/line/range overlays use."""

    def __init__(self):
        self.hexes = set()
        self.anchor = None

    def __len__(self):
        return len(self.hexes)

    def clear(self):
        self.hexes = set()
        self.anchor = None

    def click(self, h):
        """Plain click: select only this hex, or deselect it if it is the only one."""
        if self.hexes == {h}:
            self.clear()
        else:
            self.hexes = {h}
            self.anchor = h

    def toggle(self, h):
        if h in self.hexes:
            self.hexes.discard(h)
            if self.anchor == h:
                self.anchor = None
        else:
            self.hexes.add(h)
            self.anchor = h

    def set_many(self, hexes, add=False, anchor=None):
        self.hexes = (self.hexes | set(hexes)) if add else set(hexes)
        if anchor in self.hexes:
            self.anchor = anchor
        elif self.anchor not in self.hexes:
            self.anchor = None

    def retain(self, valid):
        self.hexes &= valid
        if self.anchor not in self.hexes:
            self.anchor = None

    def remap(self, fn):
        self.hexes = {fn(h) for h in self.hexes}
        if self.anchor is not None:
            self.anchor = fn(self.anchor)
