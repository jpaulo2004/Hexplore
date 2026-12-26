"""Tags (14.05): the tag tree, Tag priority and the tag windows, worked out and run by the
engine, as the old screen's Tags section, Hex details' tag buttons and their windows
(legacy_ui/tag_panel.py, tag_checklist.py, dialogs.TagDialog). The screen's one tag piece
(screen/tags.js) uses them for the Tags section and every tag checklist, so a change
shows at once in each: the snapshot and changes carry `tags` when it looks different.

Each change is one request and one undo step (the Document's own), with today's questions
as {"ask": {title, text}} answers until the screen sends `sure`.
"""

import threading
import time

from . import deps, door_pillow
from .door_tools import ToolError as RequestError
from .icons import Icon
from .looks import icon_def
from .model import (EDIT_LIBRARY, FIELD_TYPE_LABELS, FIELD_TYPES, PATH_SEP, SCOPE_LIBRARY,
                    SCOPE_MAP, FieldDef, TagError, format_number, new_id, parse_number)
from .modes import allows, blocked_message
from .movement import TRAVEL, tag_movement
from .photos import MODES, PhotoFill, fill_color, import_photo

TOP_LEVEL = "(top level)"
PASS_CHOICES = ("Same as parent", "Impassable", "Passable")
SIGHT_CHOICES = ("Same as parent", "Yes", "No")   # Obstructed View? (9.10)
ADVANCED_ON = ("This tag's own color or photo shows on hexes with no hand paint, and its "
               "icon, movement, elevation and Obstructed View? count.")
ADVANCED_OFF = ("Off: this tag's own color, photo, icon, movement, elevation and Obstructed "
                "View? are kept but not used. What its parents pass down still applies.")

QUIET = "quiet_tag"   # the "won't show on the map" warning's key in "dont_ask"
# The sections' descriptions (TagPanel, PriorityPanel): [text, the longer part].
TAGS_ABOUT = ["Blue: this map only. Grey: not in this map yet. Orange: from another computer.",
              "Grey: library tags not in this map yet. Orange: library tags from another "
              "computer."]
PRIORITY_ABOUT = ["The highest tag here gives a hex its look.",
                  "When a hex with no hand paint has several tags with a look (Advanced, in the "
                  "tag editor), the highest one here is shown. Drag a row, or use Move up and "
                  "Move down."]
PRIORITY_EMPTY = "Tags appear here once they are used in this map."
MAP_FIELD_TIP = ("This map gives this field to hexes with this tag. Change or remove it in Hex "
                 "details.")


def scope_text(doc, tid):
    tag = doc.tags[tid]
    if tag.scope == SCOPE_MAP:
        return "Map only"
    return "Library" if tag.in_library else "Other library"


def _plural(n, one, many):
    return one if n == 1 else many


# ------------------------------------------------------------------ what it shows
def tags_of(engine, screen):
    """The tree (TagPanel.refresh), top first, children under their parent, and Tag
    priority (PriorityPanel.refresh); whether the screen's mode lets tags change, and the
    words it says when not (Hex details greys its tag buttons, 7.11)."""
    doc = engine.doc
    counts = getattr(engine, "tag_counts", None)
    if counts is None:   # kept until the hexes' tags change (counting them takes a while)
        counts = engine.tag_counts = doc.tag_use_counts()
    rows = []
    for tid in doc.walk():
        tag = doc.tags[tid]
        src = doc.fill_source(tid)
        if tag.scope == SCOPE_MAP:
            state = "map"
        elif not tag.in_library:
            state = "foreign"
        elif not doc.is_in_map(tid):
            state = "outside"
        else:
            state = ""
        rows.append({"id": tid, "name": tag.name, "parent": tag.parent, "path": doc.path(tid),
                     "depth": len(doc.ancestors(tid)), "scope": scope_text(doc, tid),
                     "count": counts.get(tid, 0) or 0, "state": state,
                     "inMap": doc.is_in_map(tid), "removable": doc.can_remove_from_map(tid),
                     "fill": fill_color(src[1]) if src else None,
                     "hollow": bool(src and src[0] != tid)})
    priority = []
    for tid in doc.priority:
        tag = doc.tags[tid]
        priority.append({"id": tid, "path": doc.path(tid),
                         "color": tag.color if tag.advanced else None})
    library = allows(screen.mode, EDIT_LIBRARY)
    return {"rows": rows, "priority": priority, "about": TAGS_ABOUT,
            "priorityAbout": PRIORITY_ABOUT, "priorityEmpty": "" if priority else PRIORITY_EMPTY,
            "library": library,
            "blocked": "" if library else blocked_message(screen.mode, EDIT_LIBRARY)}


# A change to hexes only (a stroke's next hex) sends the tree's counts once the hexes
# have stopped changing for this long (14.12): counting every hex's tags takes about 6 ms
# on 2,500 hexes and 22 ms on 10,000, which a stroke shouldn't wait for. A change to the
# tags themselves (a request of the Tags section, Hex details...) sends them at once.
LATER = 0.15


def update_parts(engine, screen, msg, changes=()):
    hexes = any(ch.cells or ch.paths or ch.images for _at, ch in changes)
    tags = any(ch.tags or ch.priority or ch.library or ch.reset or ch.rules or ch.grid
               or ch.levels or ch.sheet for _at, ch in changes)
    if hexes or tags:
        engine.tag_counts = None
    if not tags and (hexes or getattr(engine, "tag_counts", None) is None):
        # The hexes changed (now, or in this gesture's earlier steps: a stroke's end
        # commits without hexes of its own): the counts follow once they stop.
        later(engine)
        return
    got = tags_of(engine, screen)
    if got != getattr(screen, "sent_tags", None):
        screen.sent_tags = msg["tags"] = got


def later(engine):
    engine.tags_due = time.monotonic() + LATER
    if getattr(engine, "tags_timer", None) is None:
        engine.tags_timer = threading.Timer(LATER, lambda: engine.post("call_soon", send_late))
        engine.tags_timer.daemon = True
        engine.tags_timer.start()


def send_late(engine):
    """On the engine's thread, once the hexes have stopped changing: the tree to every
    screen that hasn't it."""
    engine.tags_timer = None
    wait = getattr(engine, "tags_due", 0) - time.monotonic()
    if wait > 0.01:   # changed again meanwhile: once they stop
        engine.tags_timer = threading.Timer(wait, lambda: engine.post("call_soon", send_late))
        engine.tags_timer.daemon = True
        engine.tags_timer.start()
        return
    for screen in list(engine.screens.values()):
        if screen.conn is None or screen.needs_snapshot or not screen.sight.everything:
            continue
        got = tags_of(engine, screen)
        if got != getattr(screen, "sent_tags", None):
            screen.sent_tags = got
            engine.send_change(screen, {"t": "change", "tags": got})


def snapshot_parts(engine, screen, msg):
    msg["tags"] = screen.sent_tags = tags_of(engine, screen)


def _tag(doc, args, key="tag"):
    tid = args.get(key)
    if tid not in doc.tags:
        raise RequestError("Pick a tag first.")
    return tid


def _run(fn, *args, **kw):
    """A tag change the library refuses (a name in use...) says why in its own window."""
    try:
        return fn(*args, **kw), None
    except TagError as exc:
        return None, {"tell": {"title": "Tag", "text": str(exc)}}


# ------------------------------------------------------------------ the tag window
def _parents(doc, tid, scope):
    options = doc.valid_parents(tid) if tid else doc.valid_parents(None, scope)
    return [[None, TOP_LEVEL]] + [[t, doc.path(t)] for t in options]


def notes(doc, parent, advanced, color=None, photo=None, icon=None, cost="", passable=0,
          elevation="", obstructed=0, screen=None):
    """The tag window's lines that follow what is set (TagDialog._sync_*), worked out
    from the parent it would have. `icon` is the tag's own icon (None: none); with
    `screen`, `iconShown` is the icon its preview draws, by the screen's icon id, and
    `iconDefs` its shape."""
    out = {"advanced": ADVANCED_ON if advanced else ADVANCED_OFF, "error": ""}
    inherited = doc.tag_fields(parent) if parent else []
    out["inherited"] = ("Also inherits: " + ", ".join(
        f"{f.name} ({doc.tags[o].name})" for f, o in inherited)) if inherited else ""
    src = doc.fill_source(parent) if parent else None
    if color:
        out["color"] = color
    elif src:
        what = "a photo" if isinstance(src[1], PhotoFill) else src[1]
        out["color"] = f"No color of its own; inherits {what} from {doc.tags[src[0]].name}"
    else:
        out["color"] = "No color. Hexes show their paint (or their other tags)."
    out["inheritedColor"] = fill_color(src[1]) if src else None
    out["photo"] = "The photo is shown instead of the color." if photo else "No photo."
    inherited = doc.icon_source(parent) if parent else None
    if icon is not None:
        out["icon"] = icon.label()
    elif inherited:
        out["icon"] = f"inherits from {doc.tags[inherited[0]].name}"
    else:
        out["icon"] = "no icon"
    shown = icon if icon is not None else (inherited[1] if inherited else None)
    out["iconShown"], out["iconDefs"] = None, {}
    if shown is not None and screen is not None:
        centered = shown.copy()
        centered.x = centered.y = 0.0
        ref = out["iconShown"] = screen.icons.ref(centered, True)
        out["iconDefs"] = {ref: icon_def(centered, True)}
    # Movement.
    try:
        own_cost = parse_number(str(cost).strip()) if str(cost).strip() else None
        if own_cost is not None and own_cost < 0:
            raise ValueError("negative")
        p_cost, p_imp = tag_movement(doc, parent) if parent else (None, False)
        imp = {0: None, 1: True, 2: False}[int(passable)]
        parts = []
        if own_cost is None:
            parts.append(f"Cost {format_number(p_cost)} from the parent." if p_cost is not None
                         else f"Costs the map default ({format_number(doc.default_cost())})"
                              " unless another tag on the hex sets one.")
        if imp is None and p_imp:
            parts.append("Impassable, like its parent.")
        elif imp:
            parts.append("Hexes with this tag can't be entered.")
        parts.append("A hex costs the highest cost among its tags.")
        out["movement"] = " ".join(parts)
    except ValueError:
        out["movement"] = "The cost must be a number, 0 or more (for example 3, or 0.5 for a road)."
    # Elevation (7.23).
    text = str(elevation).strip().replace("−", "-")
    try:
        own = int(text) if text else None
        p = doc.tag_elevation(parent) if parent else None
        if own is not None and advanced:
            line = f"Comes to {own}."
        elif p is not None:
            line = (f"Comes to {p}, from the parent." if own is None else
                    f"Comes to {p}, from the parent, while Advanced is off.")
        elif own is not None:
            line = "No elevation while Advanced is off."
        else:
            line = "No elevation (blank takes the parent's)."
        out["elevation"] = line + " A hex has the highest elevation among its tags."
    except ValueError:
        out["elevation"] = "A whole number, like 2, 0 or -1."
    # Obstructed View? (9.10).
    own_o = {0: None, 1: True, 2: False}[int(obstructed)]
    p_o = doc.tag_obstructed(parent) if parent else None
    word = {True: "Yes", False: "No"}
    if own_o is not None and advanced:
        line = f"Comes to {word[own_o]}."
    elif p_o is not None:
        line = (f"Comes to {word[p_o]}, from the parent." if own_o is None else
                f"Comes to {word[p_o]}, from the parent, while Advanced is off.")
    elif own_o is not None:
        line = "None while Advanced is off."
    else:
        line = "None (counts as No)."
    out["obstructed"] = line + (" Yes: a party there sees only the hexes around it. A hex is "
                                "Yes when any of its tags is.")
    return out


def op_window(engine, screen, args):
    """What the New tag or Edit tag window shows: for `tag` (Edit), or a new tag under
    `parent` (New... with none, Child... with the tag chosen), `hexes` the hexes the new
    tag can go on ("Put it on this hex")."""
    doc = engine.doc
    tid = args.get("tag")
    if tid is not None and tid not in doc.tags:
        raise RequestError("Pick a tag first.")
    tag = doc.tags[tid] if tid else None
    if tag:
        parent, scope = tag.parent, tag.scope
    else:
        parent = args.get("parent") if args.get("parent") in doc.tags else None
        scope = SCOPE_MAP if parent is not None and not doc.is_library_tag(parent) else SCOPE_LIBRARY
    n = int(args.get("hexes") or 0)
    tick = None if not n else ("Put it on this hex" if n == 1 else f"Put it on the {n} selected hexes")
    move = tag.movement.get(TRAVEL, {}) if tag else {}
    imp = move.get("impassable")
    obs = tag.obstructed if tag else None
    where = None
    if tag:
        where = "Library (all maps)" if tag.scope == SCOPE_LIBRARY else "This map only"
        if tag.scope == SCOPE_LIBRARY and not tag.in_library:
            where = "Library of another computer (only in this map)"
    map_fields = [r.field.to_dict() for r in doc.tag_field_rules(tid)] if tid else []
    data = {
        "title": "Edit tag" if tag else "New tag", "ok": "OK" if tag else "Create tag",
        "tag": tid, "name": tag.name if tag else "", "scope": scope,
        "scopes": [[SCOPE_LIBRARY, "Library (all maps)"], [SCOPE_MAP, "This map only"]],
        "scopeText": where, "parent": parent,
        "parents": {s: _parents(doc, tid, s) for s in (SCOPE_LIBRARY, SCOPE_MAP)},
        "tick": tick,
        "fields": [f.to_dict() for f in tag.fields] if tag else [],
        "mapFields": map_fields, "mapFieldTip": MAP_FIELD_TIP,
        "fieldTypes": [[t, FIELD_TYPE_LABELS[t]] for t in FIELD_TYPES],
        "look": bool(args.get("look")),
        "advanced": bool(args.get("look") or (tag and tag.advanced)),
        "color": tag.color if tag else None,
        "photo": tag.photo.to_dict() if tag and tag.photo else None,
        "photoModes": [list(m) for m in MODES],
        "hasIcon": bool(tag and tag.icon is not None),
        "icon": tag.icon.to_dict() if tag and tag.icon is not None else None,
        "cost": format_number(move["cost"]) if move.get("cost") is not None else "",
        "passable": 0 if imp is None else (1 if imp else 2),
        "passChoices": list(PASS_CHOICES),
        "elevation": "" if not tag or tag.elevation is None else str(tag.elevation),
        "obstructed": 0 if obs is None else (1 if obs else 2),
        "sightChoices": list(SIGHT_CHOICES),
    }
    data["notes"] = notes(doc, parent, data["advanced"], data["color"], data["photo"],
                          tag.icon if tag else None, data["cost"], data["passable"],
                          data["elevation"], data["obstructed"], screen)
    return data


def _own_icon(doc, args):
    """The icon the window keeps: the drafted one, the tag's own, or None."""
    if not args.get("hasIcon"):
        return None
    raw = args.get("icon")
    if isinstance(raw, dict):
        return Icon.from_dict(raw)
    tid = args.get("tag")
    if tid in doc.tags:
        return doc.tags[tid].icon
    return None


def op_notes(engine, screen, args):
    """The window's lines again, as its values change."""
    doc = engine.doc
    parent = args.get("parent") if args.get("parent") in doc.tags else None
    return notes(doc, parent, bool(args.get("advanced")), args.get("color"), args.get("photo"),
                 _own_icon(doc, args), args.get("cost", ""), int(args.get("passable", 0)),
                 args.get("elevation", ""), int(args.get("obstructed", 0)), screen)


def op_field(engine, screen, args):
    """The field window's answer (dialogs.FieldDialog.field), checked: {"field": ...,
    "row": its table row} or {"error": why}. `options` is the text typed, one option per
    line; `field` the one it changes (Edit), whose id stays."""
    name = str(args.get("name") or "").strip()
    if not name:
        return {"error": "A field needs a name."}
    ftype = args.get("type") if args.get("type") in FIELD_TYPES else "text"
    options = []
    if ftype == "choice":
        for line in str(args.get("options") or "").splitlines():
            line = line.strip()
            if line and line not in options:
                options.append(line)
        if not options:
            return {"error": "Add at least one option to pick from."}
    old = args.get("field") if isinstance(args.get("field"), dict) else None
    fid = str(old["id"]) if old and old.get("id") else new_id("f")
    extra = {k: v for k, v in old.items() if k not in FieldDef.KNOWN} if old else None
    return {"field": FieldDef(fid, name, ftype, options, extra).to_dict()}


def op_photo(engine, screen, args):
    """The Photo's Choose... (TagDialog._choose_photo, app.import_photo_file): a picture
    from a file, kept in the photo folder, as {"photo": ...} in `mode`; None when no file
    was picked. Without Pillow, the question that offers to install it."""
    if not deps.pillow_available():
        return door_pillow.needed(engine)
    if engine.native is None:
        raise RequestError("A file is needed.")
    path = engine.native.ask_photo_path()
    if not path:
        return None
    try:
        name, data, avg = import_photo(path)
        engine.files.photo_store.write(name, data)
    except (OSError, ValueError) as exc:
        return {"tell": {"title": "Photo", "text": f"Could not use this image:\n{exc}"}}
    mode = args.get("mode") if args.get("mode") in dict(MODES) else "crop"
    return {"photo": PhotoFill(name, mode, avg=avg).to_dict()}


def op_skip_quiet(engine, screen, args):
    """The "won't show on the map" warning's Don't ask again (app.notice; Help > Show
    Warnings Again brings it back)."""
    skipped = engine.settings.get("dont_ask")
    skipped = list(skipped) if isinstance(skipped, list) else []
    if QUIET not in skipped:
        engine.set_setting("dont_ask", skipped + [QUIET])


def _values(doc, args):
    """The window's answer, checked as TagDialog.ok checks it: (values, error)."""
    name = str(args.get("name") or "").strip()
    if not name:
        return None, "A tag needs a name."
    if PATH_SEP.strip() in name:
        return None, f"Tag names can't contain '{PATH_SEP.strip()}'."
    text = str(args.get("cost") or "").strip()
    try:
        cost = parse_number(text) if text else None
        if cost is not None and cost < 0:
            raise ValueError("negative")
    except ValueError:
        return None, "The movement cost must be a number, 0 or more."
    text = str(args.get("elevation") or "").strip().replace("−", "-")
    try:
        elevation = int(text) if text else None
    except ValueError:
        return None, "The elevation must be a whole number, like 2 or -1."
    tid = args.get("tag")
    old = doc.tags[tid].movement if tid in doc.tags else {}
    movement = {k: dict(v) for k, v in old.items()}   # other travel types stay
    own = movement.setdefault(TRAVEL, {})
    imp = {0: None, 1: True, 2: False}[int(args.get("passable", 0))]
    for key, value in (("cost", cost), ("impassable", imp)):
        if value is None:
            own.pop(key, None)
        else:
            own[key] = value
    if not own:
        del movement[TRAVEL]
    photo = args.get("photo")
    parent = args.get("parent") if args.get("parent") in doc.tags else None
    return {
        "name": name, "parent": parent,
        "scope": SCOPE_MAP if args.get("scope") == SCOPE_MAP else SCOPE_LIBRARY,
        "color": args.get("color") or None,
        "fields": [FieldDef.from_dict(f) for f in args.get("fields") or ()],
        "photo": PhotoFill.from_dict(photo) if photo else None,
        "movement": movement, "elevation": elevation,
        "obstructed": {0: None, 1: True, 2: False}[int(args.get("obstructed", 0))],
        "advanced": bool(args.get("advanced")),
    }, None


def op_create(engine, screen, args):
    """New... and Child...: the window's answer (TagPanel.new_tag), put on `hexes` too when
    its box is ticked, in the same undo step. The answer has the new tag's id."""
    doc = engine.doc
    v, error = _values(doc, args)
    if error:
        return {"error": error}
    hexes = [tuple(h) for h in args.get("hexes") or () if tuple(h) in doc.cells]
    doc.begin("New tag", kind=EDIT_LIBRARY)
    try:
        tid, told = _run(doc.create_tag, v["name"], v["parent"], v["scope"], v["color"],
                         v["fields"], _own_icon(doc, args), v["photo"], v["movement"],
                         v["advanced"], v["elevation"], v["obstructed"])
        if tid and args.get("tick") and hexes:
            doc.assign_tag(hexes, tid)
    finally:
        doc.commit()
    if told:
        return told
    out = {"tag": tid}
    skipped = engine.settings.get("dont_ask")
    if tid in doc.tags and doc.tag_is_quiet(tid) and not (
            isinstance(skipped, list) and QUIET in skipped):
        name = doc.tags[tid].name
        out["quiet"] = {"title": "This tag won't show on the map",
                        "text": f"“{name}” has no look (a color, photo or icon), no "
                                "Elevation, no Obstructed View? and no movement cost, so nothing "
                                "on the map shows it. You can still find its hexes with Find's "
                                "tag filter, and the hover window and Hex details list it.",
                        "alt": "Give it a look..."}
    return out


def op_update(engine, screen, args):
    """Edit...: the window's answer (TagPanel.edit)."""
    doc = engine.doc
    tid = _tag(doc, args)
    v, error = _values(doc, args)
    if error:
        return {"error": error}
    _, told = _run(doc.update_tag, tid, name=v["name"], color=v["color"], fields=v["fields"],
                   parent=v["parent"], icon=_own_icon(doc, args), photo=v["photo"],
                   movement=v["movement"], advanced=v["advanced"], elevation=v["elevation"],
                   obstructed=v["obstructed"])
    return told


# ------------------------------------------------------------------ the other buttons
def op_rename(engine, screen, args):
    doc = engine.doc
    tid = _tag(doc, args)
    if args.get("name") is None:
        return {"title": "Rename tag", "prompt": "New name:", "name": doc.tags[tid].name}
    _, told = _run(doc.update_tag, tid, name=str(args["name"]), label="Rename tag")
    return told


def op_parent(engine, screen, args):
    """Move... (Change parent...): without `parent` (and not `top`), what its window offers;
    with it, the move."""
    doc = engine.doc
    tid = _tag(doc, args)
    options = doc.valid_parents(tid)
    if "parent" not in args:
        current = doc.tags[tid].parent
        return {"title": "Change parent", "prompt": f"Move '{doc.tags[tid].name}' under:",
                "choices": [[None, TOP_LEVEL]] + [[t, doc.path(t)] for t in options],
                "current": current if current in options else None}
    parent = args.get("parent")
    if parent is not None and parent not in options:
        raise RequestError("That tag can't hold it.")
    _, told = _run(doc.update_tag, tid, parent=parent, label="Move tag")
    return told


def op_order(engine, screen, args):
    """More > Move up and Move down: among its brothers and sisters."""
    doc = engine.doc
    doc.move_tag(_tag(doc, args), -1 if int(args.get("delta", 1)) < 0 else 1)


def op_map(engine, screen, args):
    """More > Add to this map, Remove from this map, Add to my library / the global
    library."""
    doc = engine.doc
    tid = _tag(doc, args)
    what = args.get("what")
    if what == "add":
        doc.include_in_map(tid)
    elif what == "remove":
        doc.remove_from_map(tid)
    elif what == "promote":
        _, told = _run(doc.promote, tid)
        return told
    return None


def op_delete(engine, screen, args):
    """Delete...: asks first, with today's words (TagPanel.delete)."""
    doc = engine.doc
    tid = _tag(doc, args)
    if not args.get("sure"):
        tag = doc.tags[tid]
        kids = len(doc.descendants(tid))
        uses = doc.tag_usage(tid)
        lines = [f"Delete the tag '{doc.path(tid)}'"
                 + (f" and its {kids} child tag{_plural(kids, '', 's')}?" if kids else "?")]
        if uses:
            lines.append(f"{uses} hex{_plural(uses, '', 'es')} in this map "
                         f"{_plural(uses, 'has', 'have')} it. It will be removed from "
                         f"{_plural(uses, 'it', 'them')}, along with its field values.")
        if tag.scope != SCOPE_MAP and tag.in_library:
            lines.append("It will also be removed from your global library. Other maps keep "
                         "their own copy.")
        lines.append("You can undo this.")
        return {"ask": {"title": "Delete tag", "text": "\n\n".join(lines)}}
    doc.delete_tag(tid)
    return {"deleted": tid}


def op_priority(engine, screen, args):
    """Tag priority's Move up and Move down, and a drag (`index`)."""
    doc = engine.doc
    tid = args.get("tag")
    if tid not in doc.priority:
        raise RequestError("Pick a tag in the list first.")
    if "index" in args:
        doc.move_priority_to(tid, int(args["index"]))
    else:
        doc.move_priority(tid, -1 if int(args.get("delta", 1)) < 0 else 1)


OPS = {
    "tags.window": op_window,
    "tags.notes": op_notes,
    "tags.field": op_field,
    "tags.photo": op_photo,
    "tags.skip_quiet": op_skip_quiet,
    "tags.create": op_create,
    "tags.update": op_update,
    "tags.rename": op_rename,
    "tags.parent": op_parent,
    "tags.order": op_order,
    "tags.map": op_map,
    "tags.delete": op_delete,
    "tags.priority": op_priority,
}
