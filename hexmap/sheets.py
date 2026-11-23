"""Levels, Scales and the sheets a map is made of. No tkinter here.

A map is a stack of Levels: sky islands above the Surface, caves below it. Every
Level uses the map's one grid, so hexes line up from Level to Level.

Every Level also comes in Scales: the same land with bigger or smaller hexes (World,
Region, Local...). The base Scale (7.20) holds the map's grid: the Scale a map starts
on. Scales are numbered from it: 0 is the base, larger Scales above it are -1, -2...,
smaller ones below it 1, 2... Each Scale's hexes are `across` times smaller than the
hexes of the Scale above and sit in them by the Scale's fit (7.21): "one owner" nests
each small hex in one big hex (see hexmath.owner_hex); "shared rows" lets big hexes
share their edge rows and turns the bigger Scale 30 degrees (hexmath.shared_owners). A
hex shows its big hex's paint and tags until it is given its own.

The hexes of one Level at one Scale are a "layer": a dict of Cells keyed by axial
coordinates (each Scale has its own), which is what map files store. A Sheet is a
layer as the document works on it: on the base and larger Scales the whole Scale,
below the base the small hexes of one big hex (the focus) and of the six around it
(seen by diving into it). Besides its key a
Sheet holds what is worked out and never stored (rule tags, cached fills, icons,
placeholder names, movement costs, what it inherits). The document has one active
Sheet; `doc.cells`, `doc.auto` and the caches are the active Sheet's, so code that
edits "the map" edits the Level and Scale on screen.
"""

import copy
import uuid

from .hexmath import MAX_ACROSS

SURFACE = "surface"   # the Level every map starts with; older versions of the app show it


def new_level_id():
    return f"lv_{uuid.uuid4().hex[:12]}"


class Level:
    """One Level of the stack: its id and name. Keys from newer versions ride along.
    How the Level shows in the stack (its eye and opacity) is a LevelView, kept apart so
    undoing an edit to the Levels never changes what is shown."""

    KNOWN = ("id", "name", "cells", "surface", "sheets") + ("shown", "opacity", "work_opacity")

    def __init__(self, id, name, extra=None):
        self.id = id
        self.name = name
        self.extra = extra or {}

    def copy(self):
        return Level(self.id, self.name, copy.deepcopy(self.extra))

    def __eq__(self, other):
        return (isinstance(other, Level) and (self.id, self.name, self.extra)
                == (other.id, other.name, other.extra))

    def __repr__(self):
        return f"Level({self.id!r}, {self.name!r})"

    def to_dict(self):
        d = {"id": self.id, "name": self.name}
        if self.id == SURFACE:
            d["surface"] = True
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d):
        lid = SURFACE if d.get("surface") else str(d["id"])
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        return cls(lid, str(d.get("name") or "Level"), extra)


def default_levels():
    return [Level(SURFACE, "Surface")]


OPACITY = 50          # how strongly a Level shows when another one is the working Level
WORK_OPACITY = 100    # how strongly the working Level draws over the Levels under it


def _percent(value, default):
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return default


class LevelView:
    """How one Level shows in the stack (7.16), like a layer in a paint program:
    `shown` is its eye and `opacity` how strongly it draws (percent) when another Level
    is the working one. The working Level is always drawn, at `work_opacity`. Saved in
    the map, but not an edit: changing it isn't an undo step and doesn't mark the map
    as changed."""

    __slots__ = ("shown", "opacity", "work_opacity")

    def __init__(self, shown=False, opacity=OPACITY, work_opacity=WORK_OPACITY):
        self.shown = bool(shown)
        self.opacity = _percent(opacity, OPACITY)
        self.work_opacity = _percent(work_opacity, WORK_OPACITY)

    def copy(self):
        return LevelView(self.shown, self.opacity, self.work_opacity)

    def __eq__(self, other):
        return isinstance(other, LevelView) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"LevelView({self.shown!r}, {self.opacity!r}, {self.work_opacity!r})"

    def is_default(self):
        return not self.to_dict()

    def to_dict(self):
        """The keys a Level's entry in the map file gets: only the ones changed from the
        defaults, so a plain map is written as before."""
        d = {}
        if self.shown:
            d["shown"] = True
        if self.opacity != OPACITY:
            d["opacity"] = self.opacity
        if self.work_opacity != WORK_OPACITY:
            d["work_opacity"] = self.work_opacity
        return d

    @classmethod
    def from_dict(cls, d):
        return cls(d.get("shown") is True, d.get("opacity", OPACITY),
                   d.get("work_opacity", WORK_OPACITY))


DEFAULT_ACROSS = 5
FIT_ONE = "one"         # each small hex in one big hex (Stage 6's nesting)
FIT_SHARED = "shared"   # big hexes share their edge rows, turned 30 degrees (7.21)
FITS = (FIT_ONE, FIT_SHARED)


def odd_across(across):
    """The nearest size a shared-rows Scale can have: odd, 3 to MAX_ACROSS."""
    across = max(3, min(MAX_ACROSS, int(across)))
    return across if across % 2 else min(MAX_ACROSS, across + 1)


class Scale:
    """One Scale: its name, how many of its hexes fit across one hex of the Scale
    above (`across`) and how they sit in it (`fit`, 7.21). The top Scale has neither:
    its `across` is None and its fit is One owner."""

    KNOWN = ("name", "across", "fit")

    def __init__(self, name, across=None, extra=None, fit=FIT_ONE):
        self.name = name
        self.across = across
        self.fit = fit if across else FIT_ONE
        self.extra = extra or {}

    def copy(self):
        return Scale(self.name, self.across, copy.deepcopy(self.extra), self.fit)

    def __eq__(self, other):
        return (isinstance(other, Scale) and (self.name, self.across, self.fit, self.extra)
                == (other.name, other.across, other.fit, other.extra))

    def __repr__(self):
        return f"Scale({self.name!r}, {self.across!r}, fit={self.fit!r})"

    def to_dict(self):
        d = {"name": self.name}
        if self.across:
            d["across"] = self.across
        if self.fit != FIT_ONE:
            d["fit"] = self.fit
        for k, v in self.extra.items():
            d.setdefault(k, copy.deepcopy(v))
        return d

    @classmethod
    def from_dict(cls, d, top=False):
        """A Scale from a map file. Scales from before 7.21 are One owner; a shared
        one with an even size (only a hand-edited file has one) gets the next odd."""
        extra = {k: copy.deepcopy(v) for k, v in d.items() if k not in cls.KNOWN}
        across, fit = None, FIT_ONE
        if not top:
            try:
                across = max(2, min(MAX_ACROSS, int(d.get("across") or DEFAULT_ACROSS)))
            except (TypeError, ValueError):
                across = DEFAULT_ACROSS
            if d.get("fit") == FIT_SHARED:
                fit, across = FIT_SHARED, odd_across(across)
        return cls(str(d.get("name") or "Scale"), across, extra, fit)


BASE_NAME = "Base"   # the one Scale a new map starts with (7.20)


def default_scales():
    """New maps start with one Scale, the base (7.20); larger and smaller ones are
    added as the design grows."""
    return [Scale(BASE_NAME)]


def stage6_scales():
    """The Scales a map from Stage 6 (or before) has when its file names none."""
    return [Scale("World"), Scale("Region", DEFAULT_ACROSS), Scale("Local", DEFAULT_ACROSS)]


def sheet_key(level, scale=0, focus=None):
    """The key of a sheet: (level, scale) for a Scale shown whole (the base and those
    above it, scale <= 0), (level, scale, focus) below the base, where focus is the
    big hex (one Scale up) the sheet is centred on."""
    return (level, scale) if scale <= 0 else (level, scale, focus)


class Sheet:
    """A layer as the document works on it (see the module notes). `level` is the
    Level's id; `layer`, the key of its cells in doc.layers, is (level, scale), and
    the base Scale is 0. Below the base, `focus` is the big hex the sheet shows."""

    def __init__(self, level, scale=0, focus=None):
        self.level = level
        self.scale = scale
        self.focus = focus if scale > 0 else None
        self.layer = (level, scale)
        self.key = sheet_key(level, scale, focus)   # what undo comes back to
        # Off the base Scale: the hexes on show (below it, the focus's small hexes and
        # those of the six big hexes around it; above it, the whole Scale), and the
        # hexes the view fits to (the focus's own, or the whole Scale).
        self.grid_order = []
        self.grid_set = set()
        self.focus_set = set()
        self.focus_order = []    # focus_set in row order
        self.inherit = {}       # hex -> Inherit: what it takes from the Scales above
        self.looks_above = {}   # (scale, hex) -> Inherit: big hexes' looks (model._look)
        self.auto = {}          # hex -> tag ids rules add to it
        self.fill_cache = {}
        self.icon_cache = {}
        self.names = {}         # hex -> (placeholder, from tags)
        self.rule_engine = None     # made by the document, which they read through
        self.movement_cache = None
        # True when something this sheet depends on changed while it wasn't active
        # (the tag tree, the rules, the grid): its caches are rebuilt on the way in.
        self.stale = True

    def clear_caches(self):
        self.fill_cache = {}
        self.icon_cache = {}
        self.names = {}
        self.inherit = {}
        self.looks_above = {}
        if self.movement_cache is not None:
            self.movement_cache.clear()
