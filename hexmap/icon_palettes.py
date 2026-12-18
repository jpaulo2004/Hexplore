"""Icon palettes (8.09): named lists of icons for the Icon Stamp, as color palettes are
for the Paintbrush. No tkinter here.

Built-in icon palettes ship with the app and can't change (copy one to edit it). Your
own are global, kept in user_data/icon_palettes.json, and every map carries copies of
the ones used with it, as it does color palettes (S3-2).

Every icon in a palette has an id that never changes. Stamping an icon links the placed
copy to it: the copy's `link` is the palette icon's id. That is also how "All copies"
finds the icons stamped from the same one, as it found a preset's copies before.
"""

import copy
import uuid

from .icons import DEFAULT_FILL, DEFAULT_OUTLINE, ICON_TAGS, KEEP_POSITION, PATTERN, Icon
from .palettes import TERRAIN, UNDERGROUND
from .patterns import DARKER, LANDMARK_COLOR, LANDMARK_PALETTES, LANDMARKS, PATTERNS, key_of

SCOPE_GLOBAL = "global"   # in your icon palettes
SCOPE_MAP = "map"         # came with the open map only


def new_icon_palette_id():
    return f"ipal_{uuid.uuid4().hex[:12]}"


def new_palette_icon_id():
    return f"p_{uuid.uuid4().hex[:12]}"


class IconPalette:
    KNOWN = ("id", "name", "icons", "scope")

    def __init__(self, id, name, icons=(), builtin=False, scope=SCOPE_GLOBAL, extra=None):
        self.id = id
        self.name = name
        self.icons = list(icons)   # Icons, in strip order; each id is the palette icon's
        self.builtin = builtin
        self.scope = scope
        self.extra = extra or {}

    def copy(self):
        return IconPalette(self.id, self.name, [i.copy() for i in self.icons], self.builtin,
                           self.scope, copy.deepcopy(self.extra))

    def __eq__(self, other):
        return (isinstance(other, IconPalette) and self.builtin == other.builtin
                and self.to_dict(True) == other.to_dict(True))

    def __repr__(self):
        return f"IconPalette({self.name!r}, {len(self.icons)} icons)"

    def icon(self, iid):
        return next((i for i in self.icons if i.id == iid), None)

    def photos(self):
        return [i.picture for i in self.icons if i.picture]

    def to_dict(self, include_scope=False):
        d = {"id": self.id, "name": self.name, "icons": [i.to_dict() for i in self.icons]}
        if include_scope:
            d["scope"] = self.scope
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d, scope=SCOPE_GLOBAL):
        """A palette from its file form. An icon stored without an id is given one
        (`given_ids` says how many), so it can be linked to; the file should then be
        written back so the id lasts."""
        icons, given = [], 0
        for raw in d.get("icons") or ():
            if not isinstance(raw, dict):
                continue
            if not raw.get("id"):
                raw = dict(raw, id=new_palette_icon_id())
                given += 1
            icon = Icon.from_dict(raw)
            icon.link = None   # a palette icon is what copies link to, never a copy
            icons.append(icon)
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        pal = cls(str(d.get("id") or new_icon_palette_id()), str(d.get("name") or "Icons"),
                  icons, False, d.get("scope", scope), extra)
        pal.given_ids = given
        return pal


def make_palette_icon(icon, name=None, keep_position=False):
    """A copy of `icon` to keep in a palette: its own new id, no link, and its X and Y
    only when it keeps its position (stamping puts it there, 7.08)."""
    out = icon.copy()
    out.id, out.link = new_palette_icon_id(), None
    if name is not None:
        out.name = name.strip() or icon.label()
    if keep_position:
        out.extra[KEEP_POSITION] = True
    else:
        out.x = out.y = 0.0
        out.extra.pop(KEEP_POSITION, None)
    return out


# ---------------------------------------------------------------------------
# The built-in icon palettes. Every shape is generic. The ids are fixed, so a link made
# on one computer still finds its icon on another; the Stage 2 starter presets keep
# theirs ("p_star"...), so icons stamped from them before Stage 8 stay linked.
# ---------------------------------------------------------------------------
def _icon(key, name, **kw):
    return Icon(id=f"p_{key}", name=name, **kw)


def _clock(hour):
    """The rotation that points an arrow (which points right) at `hour` o'clock."""
    return (hour * 30 - 90) % 360


_SHAPES = [
    _icon("circle", "Circle", shape="circle"),
    _icon("square", "Square", shape="square"),
    _icon("triangle", "Triangle", shape="triangle"),
    _icon("diamond", "Diamond", shape="diamond"),
    _icon("hexagon", "Hexagon", shape="hexagon"),
    _icon("star", "Star", shape="star", fill="#ffd54f"),
    _icon("plus", "Cross", shape="plus"),
    _icon("x", "X", shape="x", fill="#ff8a80"),
    _icon("ring", "Ring", shape="ring"),
    _icon("crescent", "Crescent", shape="crescent", fill="#dce775"),
    _icon("line", "Line", shape="line", scale=1.4),
]

# Every 30 degrees, so both hex orientations have an arrow through each side and each
# corner. Named by the clock: 12 o'clock is straight up.
_ARROWS = [_icon("arrow" if h == 3 else f"arrow_{h}", f"Arrow to {h} o'clock",
                 shape="arrow", rotation=_clock(h)) for h in (12, 1, 2, 3, 4, 5, 6, 7, 8, 9,
                                                              10, 11)]
_ARROWS += [_icon("double_arrow" if a == 3 else f"double_arrow_{a}",
                  f"Double arrow, {a} and {b} o'clock", shape="double_arrow",
                  rotation=_clock(a))
            for a, b in ((12, 6), (1, 7), (2, 8), (3, 9), (4, 10), (5, 11))]

_MONO_SHAPES = ("circle", "square", "triangle", "diamond", "hexagon", "star", "plus", "x",
                "ring", "crescent")
_SHAPE_NAMES = {"plus": "cross"}
_MONO = [_icon(f"mono_{tone}_{s}", f"{tone.capitalize()} {_SHAPE_NAMES.get(s, s)}", shape=s,
               fill=fill, outline=outline)
         for tone, fill, outline in (("white", "#ffffff", DEFAULT_OUTLINE),
                                     ("black", "#15171c", "#f2efe6"))
         for s in _MONO_SHAPES]

_LETTERS = [_icon("text" if c == "A" else f"letter_{c.lower()}", f"Letter {c}", shape="text",
                  text=c, fill=DEFAULT_FILL) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
_LETTERS += [_icon("number" if c == "1" else f"digit_{c}", f"Number {c}", shape="text", text=c,
                   fill="#ffffff") for c in "0123456789"]

# Plain ASCII, so every system's font has them.
_SYMBOLS = [_icon(f"sym_{key}", name, shape="text", text=ch) for key, ch, name in (
    ("question", "?", "Question mark"), ("exclamation", "!", "Exclamation mark"),
    ("dollar", "$", "Dollar sign"), ("hash", "#", "Hash"), ("ampersand", "&", "Ampersand"),
    ("at", "@", "At sign"), ("asterisk", "*", "Asterisk"), ("percent", "%", "Percent sign"),
    ("equals", "=", "Equals sign"), ("tilde", "~", "Tilde"))]


# The pattern icons (11.14): one per swatch with a pattern, named after it, in its
# palette's order (Terrain & Biomes; Underground without upper ledge, which left it in
# 11.02, and solid rock, which has none). Their color is worked out from the hex's paint.
# Ids "p_pattern_<swatch>" and "p_underground_pattern_<swatch>" (chasm is in both).
def _patterns(table, prefix):
    out = []
    for name, _tags, _i in table:
        key = key_of(name)
        p = PATTERNS.get(key)
        if p is not None and p.marks:
            out.append(_icon(f"{prefix}_{key.replace('-', '_')}", name, shape=PATTERN,
                             pattern=key, side=p.side, fill=None, outline=None))
    return out


def _builtin(key, name, icons):
    return IconPalette(f"ipal_{key}", name, icons, builtin=True)


# The landmark icons (13.02): three palettes in the files' order, each icon a pattern
# icon ("landmark/<key>") in its own color, #1a1a1a to start (so Worked out darker or
# lighter is a choice in the icon editor, as for the swatch patterns), carrying its one
# tag, "landmark" > its name. Ids "p_landmark_<key>" and "t_landmark_<key>".
LANDMARK_TAG = "t_landmark"


def landmark_tag_id(key):
    """The starter tag id of landmark pattern `key` ("landmark/rune-stone-1" ->
    "t_landmark_rune_stone_1")."""
    return LANDMARK_TAG + "_" + key.split("/", 1)[1].replace("-", "_")


def _landmarks(keys):
    out = []
    for key in keys:
        name, _path = LANDMARKS[key]
        out.append(_icon(f"landmark_{key.split('/', 1)[1].replace('-', '_')}", name,
                         shape=PATTERN, pattern=key, side=DARKER, fill=LANDMARK_COLOR,
                         outline=None, extra={ICON_TAGS: [landmark_tag_id(key)]}))
    return out


# Every landmark tag id -> its name, in the palettes' order.
LANDMARK_TAGS = {landmark_tag_id(key): LANDMARKS[key][1][-1]
                 for _name, keys in LANDMARK_PALETTES for key in keys}

LANDMARK_PALETTE_IDS = {name: "ipal_" + name.lower().replace(" & ", "_and_").replace(" ", "_")
                        for name, _keys in LANDMARK_PALETTES}


# 11.15: the starter tag each pattern goes on (its swatch's first tag) -> pattern key.
# Muted Terrain and Muted Underground give the same tags; solid rock has no pattern and
# upper ledge's tag none (it left the palettes in 11.02).
PATTERN_TAGS = {}
for _name, _tags, _i in TERRAIN + UNDERGROUND:
    if key_of(_name) in PATTERNS and PATTERNS[key_of(_name)].marks:
        PATTERN_TAGS.setdefault(_tags[0], key_of(_name))


BUILTIN_ICON_PALETTES = [
    _builtin("shapes", "Shapes", _SHAPES),
    _builtin("arrows", "Arrows", _ARROWS),
    _builtin("mono", "Monochrome", _MONO),
    _builtin("letters", "Letters & Numbers", _LETTERS),
    _builtin("symbols", "Symbols", _SYMBOLS),
    _builtin("terrain_patterns", "Terrain Patterns", _patterns(TERRAIN, "pattern")),
    _builtin("underground_patterns", "Underground Patterns",
             _patterns(UNDERGROUND, "underground_pattern")),
] + [IconPalette(LANDMARK_PALETTE_IDS[name], name, _landmarks(keys), builtin=True)
     for name, keys in LANDMARK_PALETTES]
BUILTIN_ICON_IDS = {p.id for p in BUILTIN_ICON_PALETTES}
# New maps, and maps with no icon palette chosen (or one that is gone), show this one.
DEFAULT_ICON_PALETTE = "ipal_shapes"
DEFAULT_STAMP_ICON = "p_star"   # what the Icon Stamp starts with
# The palette "Save to icon palette" makes when the one on show is built in.
MY_ICONS = "My icons"


def pattern_tag_icon(key):
    """A tag's pattern icon (11.15): a copy of the pattern icon palettes' icon, with a
    fixed id (so every starter library and the library update give the same one)."""
    src = next(i for p in BUILTIN_ICON_PALETTES if p.id.endswith("_patterns")
               for i in p.icons if i.pattern == key)
    icon = src.placed_copy()
    icon.id = f"ti_{src.id}"
    return icon


def default_tag_icon():
    """The icon a tag starts with when you give it one: a copy of the plain circle."""
    return _SHAPES[0].placed_copy()
