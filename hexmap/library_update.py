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
"""

import os
import shutil

from .model import STARTER_ELEVATION, starter_library

BACKUP_NAME = "tag_library.before-stage7.json"
STARTER_TAGS = "stage7-starter-tags"
ELEVATIONS = "stage7-elevations"

# The starter tags of Stages 1 to 6 (id -> name). A tag with one of these ids and
# another name was renamed by the user; one that is missing was deleted.
OLD_STARTER = {
    "t_settlement": "settlement", "t_village": "village", "t_town": "town",
    "t_city": "city", "t_capital": "capital", "t_dungeon": "dungeon", "t_biome": "biome",
    "t_ocean": "ocean", "t_warm_ocean": "warm ocean", "t_cold_ocean": "cold ocean",
    "t_grassland": "grassland", "t_forest": "forest", "t_desert": "desert",
    "t_tundra": "tundra", "t_mountain": "mountain", "t_swamp": "swamp", "t_faction": "faction",
}


def _starter_tags(tags):
    """Update the library to the Stage 7 starter set (see the module docstring).
    Changes `tags` in place and returns it."""
    by_id = {t.id: t for t in tags}
    for s in starter_library():
        t = by_id.get(s.id)
        if t is not None:
            if t.name != OLD_STARTER.get(s.id, s.name):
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
    names = {t.id: t.name for t in starter_library()}
    names.update(OLD_STARTER)
    for t in tags:
        if t.id in STARTER_ELEVATION and t.name == names[t.id] and t.elevation is None:
            t.elevation, t.advanced = STARTER_ELEVATION[t.id], True
    return tags


# (name, function) in the order they run.
UPDATES = [(STARTER_TAGS, _starter_tags), (ELEVATIONS, _elevations)]


def pending(done):
    return [name for name, _ in UPDATES if name not in (done or ())]


def run_updates(tags, done, library_path):
    """Run the updates not in `done` on the library's tags. The library file (if any)
    is first copied next to it as BACKUP_NAME, unless that copy already exists.
    Returns (tags, names of the updates that ran)."""
    todo = pending(done)
    if not todo:
        return tags, []
    backup = os.path.join(os.path.dirname(os.path.abspath(library_path)), BACKUP_NAME)
    if os.path.exists(library_path) and not os.path.exists(backup):
        shutil.copyfile(library_path, backup)
    for name, fn in UPDATES:
        if name in todo:
            tags = fn(tags)
    return tags, todo
