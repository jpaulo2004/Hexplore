"""One-time updates to the user's global tag library (user_data/tag_library.json).
No tkinter here.

Each update has a name. The names that have run are kept in the settings
("library_updates"), so each one runs once. Before the first one changes the
file, the file is copied to tag_library.before-stage7.json.

Stage 7's update brings an existing library in line with the new starter set:
- it adds the new starter tags (meadow, jungle, hazardous, the factions...),
  matched by id, after the tags already there;
- it removes the "ruler" field from settlement (values on hexes stay stored, hidden);
- it switches the Advanced section off on the starter tags, keeping their colors.
Tags the user made, and starter tags the user renamed, are left alone. A starter
tag the user deleted stays deleted, and so do new ones whose parent was deleted.

The second part (7.23) gives ocean, beach, coast, hills and mountain their starter
elevations and switches their Advanced section on, again leaving renamed ones alone.

Stage 9's update (9.09) adds the starter tags of the new overworld swatches (coral reef,
mudflats, savanna...) under "biome", and (9.11) "underground" with the Underground
swatches' tags, as the Stage 7 one added tags, and (9.10) gives
every terrain swatch's starter tag its Elevation and Obstructed View?, leaving renamed
tags alone and keeping a value a tag has already. Before a stage's first update changes
the file, it is copied to tag_library.before-stage<N>.json.

Stage 11's first update (11.01) renames ocean, deep ocean and shallow ocean to water,
deep water and shallow water where they still have their starter names (a rename that
would give two tags the same name under one parent is skipped, and said so in Python's
output: the launcher's log), and deletes warm ocean and cold ocean with every tag under
them, whatever they are called. Its second (11.15) gives each terrain and underground
swatch's starter tag, found by id whatever it is called, its swatch's pattern as its
icon and switches its Advanced section on, unless the tag has an icon of its own.

Stage 13's update (13.02) adds the landmark icons' tags: a "landmark" tag at the top with
the 37 landmark names under it, in the palettes' order, as the starter library has them.
A "landmark" tag already at the top of the library (whatever its id) is used rather than
doubled, and so is a tag of the same name already under it (names compared without
case); a landmark icon finds such a tag by its path (Document.carried_tags).
"""

import functools
import os
import shutil
import sys

from .icon_palettes import LANDMARK_TAG, LANDMARK_TAGS, PATTERN_TAGS, pattern_tag_icon
from .patterns import LANDMARK
from .model import (REMOVED_TAGS, STAGE9_BIOMES, STARTER_ELEVATION, STARTER_TERRAIN,
                    UNDERGROUND_TAGS, WATER_NAMES, starter_library)

BACKUP_NAME = "tag_library.before-stage7.json"
STARTER_TAGS = "stage7-starter-tags"
ELEVATIONS = "stage7-elevations"
STAGE9_TAGS = "stage9-terrain-tags"
WATER = "stage11-water"
PATTERNS = "stage11-patterns"
LANDMARKS = "stage13-landmarks"

# The starter tags of Stages 1 to 6 (id -> name). A tag with one of these ids and
# another name was renamed by the user; one that is missing was deleted.
OLD_STARTER = {
    "t_settlement": "settlement", "t_village": "village", "t_town": "town",
    "t_city": "city", "t_capital": "capital", "t_dungeon": "dungeon", "t_biome": "biome",
    "t_ocean": "ocean", "t_warm_ocean": "warm ocean", "t_cold_ocean": "cold ocean",
    "t_grassland": "grassland", "t_forest": "forest", "t_desert": "desert",
    "t_tundra": "tundra", "t_mountain": "mountain", "t_swamp": "swamp", "t_faction": "faction",
}


@functools.lru_cache(maxsize=1)
def _current_names():
    return {s.id: s.name for s in starter_library()}


def _starter_names(tid):
    """Every name a starter tag has had (Stages 1 to 11): a tag with one of them was not
    renamed by the user."""
    out = {_current_names().get(tid), OLD_STARTER.get(tid), WATER_NAMES.get(tid, (None,))[0]}
    out.discard(None)
    return out


def _starter_tags(tags):
    """Update the library to the Stage 7 starter set (see the module docstring).
    Changes `tags` in place and returns it."""
    by_id = {t.id: t for t in tags}
    for s in starter_library():
        t = by_id.get(s.id)
        if t is not None:
            if t.name not in _starter_names(s.id):
                continue   # renamed by the user: theirs now
            t.advanced = False
            if t.id == "t_settlement":
                t.fields = [f for f in t.fields if f.id != "f_ruler"]
            continue
        if s.id in OLD_STARTER or (s.parent and s.parent not in by_id):
            continue   # the user deleted it, or the branch it belongs in
        siblings = [x for x in tags if x.parent == s.parent]
        if any(x.name.lower() == s.name.lower() for x in siblings):
            continue   # the user already has a tag of that name there
        s.position = 1 + max((x.position for x in siblings), default=-1)
        tags.append(s)
        by_id[s.id] = s
    return tags


def _elevations(tags):
    """Give the starter tags with an elevation (model.STARTER_ELEVATION) that value and
    their switch on, unless the user renamed the tag or gave it an elevation already.
    Their children (ocean's) take the value from them."""
    for t in tags:
        if t.id in STARTER_ELEVATION and t.name in _starter_names(t.id) and t.elevation is None:
            t.elevation, t.advanced = STARTER_ELEVATION[t.id], True
    return tags


def _add_new(tags, ids):
    """Add the starter tags with these ids that the library doesn't have, after the tags
    already there in their branch; not where the user deleted the branch or already has
    a tag of the same name. Changes `tags` in place and returns it."""
    by_id = {t.id: t for t in tags}
    for s in starter_library():
        if s.id not in ids or s.id in by_id or (s.parent and s.parent not in by_id):
            continue
        siblings = [x for x in tags if x.parent == s.parent]
        if any(x.name.lower() == s.name.lower() for x in siblings):
            continue
        s.position = 1 + max((x.position for x in siblings), default=-1)
        tags.append(s)
        by_id[s.id] = s
    return tags


def _terrain_values(tags):
    """Give the terrain swatches' starter tags their Elevation and Obstructed View?
    (model.STARTER_TERRAIN), unless the user renamed the tag; a value the tag has
    already stays. The Advanced switch goes on where it was off on a plain tag; a tag
    the user switched off with values of its own stays off."""
    for t in tags:
        if t.id not in STARTER_TERRAIN or t.name not in _starter_names(t.id):
            continue
        height, blocked = STARTER_TERRAIN[t.id]
        plain = not t.has_advanced_values()
        gave = False
        if t.elevation is None:
            t.elevation, gave = height, True
        if t.obstructed is None:
            t.obstructed, gave = blocked, True
        if gave and plain:
            t.advanced = True
    return tags


def _stage9_tags(tags):
    """The starter tags of the overworld swatches new in 9.09 and of the Underground
    ones (9.11), and the terrain values of 9.10."""
    names = STAGE9_BIOMES + ("underground",) + UNDERGROUND_TAGS
    _add_new(tags, {"t_" + n.replace(" ", "_") for n in names})
    return _terrain_values(tags)


def _water(tags):
    """11.01: "ocean" becomes "water" (and deep and shallow water), and warm and cold
    ocean go, as the module docstring says. Changes `tags` in place and returns it."""
    by_id = {t.id: t for t in tags}
    for tid, (old, new) in WATER_NAMES.items():
        t = by_id.get(tid)
        if t is None or t.name != old:
            continue   # deleted, or renamed by the user
        if any(x is not t and x.parent == t.parent and x.name.lower() == new.lower()
               for x in tags):
            print(f"Hexplore: your tag “{old}” keeps its name: a tag named “{new}” is "
                  "already beside it.", file=sys.stderr)
            continue
        t.name = new
    gone = set(t for t in REMOVED_TAGS if t in by_id)
    stack = list(gone)
    while stack:
        parent = stack.pop()
        for t in tags:
            if t.parent == parent and t.id not in gone:
                gone.add(t.id)
                stack.append(t.id)
    tags[:] = [t for t in tags if t.id not in gone]
    return tags


def _patterns(tags):
    """11.15: the swatches' patterns on their starter tags (see the module's text)."""
    for t in tags:
        if t.id in PATTERN_TAGS and t.icon is None:
            t.icon, t.advanced = pattern_tag_icon(PATTERN_TAGS[t.id]), True
    return tags


def _landmarks(tags):
    """13.02: the landmark tags (see the module's text). Changes `tags` in place and
    returns it."""
    starter = {t.id: t for t in starter_library()}
    root = next((t for t in tags if t.id == LANDMARK_TAG), None)
    if root is None:
        root = next((t for t in tags if t.parent is None and t.name.lower() == LANDMARK), None)
    if root is None:
        root = starter[LANDMARK_TAG]
        root.position = 1 + max((x.position for x in tags if x.parent is None), default=-1)
        tags.append(root)
    ids = {t.id for t in tags}
    for tid, name in LANDMARK_TAGS.items():
        siblings = [x for x in tags if x.parent == root.id]
        if tid in ids or any(x.name.lower() == name.lower() for x in siblings):
            continue
        t = starter[tid]
        t.parent = root.id
        t.position = 1 + max((x.position for x in siblings), default=-1)
        tags.append(t)
        ids.add(tid)
    return tags


# (name, function) in the order they run.
UPDATES = [(STARTER_TAGS, _starter_tags), (ELEVATIONS, _elevations),
           (STAGE9_TAGS, _stage9_tags), (WATER, _water), (PATTERNS, _patterns),
           (LANDMARKS, _landmarks)]
# The copy of the library made before a stage's first update changes it.
BACKUPS = {STARTER_TAGS: BACKUP_NAME, ELEVATIONS: BACKUP_NAME,
           STAGE9_TAGS: "tag_library.before-stage9.json",
           WATER: "tag_library.before-stage11.json",
           PATTERNS: "tag_library.before-stage11.json",
           LANDMARKS: "tag_library.before-stage13.json"}


def pending(done):
    return [name for name, _ in UPDATES if name not in (done or ())]


def run_updates(tags, done, library_path):
    """Run the updates not in `done` on the library's tags. The library file (if any)
    is first copied next to it (BACKUPS, by the first update to run), unless that copy
    already exists. Returns (tags, names of the updates that ran)."""
    todo = pending(done)
    if not todo:
        return tags, []
    backup = os.path.join(os.path.dirname(os.path.abspath(library_path)), BACKUPS[todo[0]])
    if os.path.exists(library_path) and not os.path.exists(backup):
        shutil.copyfile(library_path, backup)
    for name, fn in UPDATES:
        if name in todo:
            tags = fn(tags)
    return tags, todo
