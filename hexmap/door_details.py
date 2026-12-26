"""Hex details (14.07), worked out and run by the engine, as the old screen's form
(legacy_ui/details.py's DetailsForm): what it shows for the hexes it edits (the right
panel's follow the selection) and the edits it makes. Typing in a box is one undo step,
sealed when the box is left (`details.seal`), as today.

Its sections: Coordinates, Name (with the attachment), Tags and Notes (14.07); Portals,
Fields and Icons, and Open in window's title (14.08).
"""

import os
import subprocess
import sys
import webbrowser

from .door_tools import ToolError as RequestError
from .hexmath import axial_to_offset, hex_neighbors, hex_range
from .marks import COORD_MODES, label_text
from .describe import link_line, link_text
from .model import (EDIT_LIBRARY, FIELD_ALL, FIELD_NO, FIELD_SOME, FIELD_TYPE_LABELS,
                    FIELD_TYPES, LINK_BOTH, LINK_IN, LINK_OUT, MARKER_DEFAULT, STANDARD_FIELDS,
                    Cell, FieldDef, FieldRule, TagError, format_field_value, format_number,
                    new_id, parse_number)
from .marks import LINK_MARK
from .modes import allows, blocked_message
from .photos import SPECIAL_NAMES, PhotoFill, is_special

MIXED = "(mixed)"
NOTHING = ("Select a hex to see and edit its details. Ctrl+click, Ctrl+drag or Shift+drag "
           "selects several at once.")
GONE = "The hex this window was opened for is no longer in the grid."


def fill_label(fill):
    """A fill for the readout: a color code, "photo (crop)", "Air" or "Void", or None."""
    if isinstance(fill, PhotoFill):
        return f"photo ({fill.mode})"
    return SPECIAL_NAMES[fill] if is_special(fill) else fill


def is_url(target):
    import re
    return bool(re.match(r"^(?:[a-zA-Z][a-zA-Z0-9+.\-]*://|mailto:|www\.)", target))


def targets_of(engine, args):
    """The hexes the form edits that are in the grid, row by row (DetailsForm.targets)."""
    grid = engine.doc.view_set
    hexes = set()
    for h in args.get("hexes") or ():
        try:
            h = (int(h[0]), int(h[1]))
        except (TypeError, ValueError, IndexError):
            continue
        if h in grid:
            hexes.add(h)
    return sorted(hexes, key=lambda h: (h[1], h[0]))


def _readout(engine, targets, args):
    """The Coordinates section's lines and its More lines (DetailsForm._update_summary)."""
    doc = engine.doc
    if not targets:
        return ["Nothing selected."], []
    if len(targets) > 1:
        lines = [f"{len(targets)} hexes selected"]
        anchor = args.get("anchor")
        anchor = tuple(anchor) if isinstance(anchor, (list, tuple)) and len(anchor) == 2 else None
        if anchor is not None and anchor in targets:
            lines.append(f"last clicked ({anchor[0]}, {anchor[1]})")
        lines.append("Edits apply to all of them.")
        return lines, []
    h = targets[0]
    q, r = h
    pointy = doc.pointy
    col, row = axial_to_offset(q, r, pointy)
    color, src = doc.fill_info(h)
    cell = doc.cells.get(h)
    paint = cell.paint if cell else None
    color, paint = fill_label(color), fill_label(paint)
    shown = doc.source_label(src, h) or "default"
    n_in = sum(1 for n in hex_neighbors(h) if n in doc.grid_set)
    try:
        k = max(1, int(args.get("radius") or 2))
    except (TypeError, ValueError):
        k = 2
    in_range = sum(1 for x in hex_range(h, k) if x in doc.grid_set and x != h)
    style = args.get("style") if args.get("style") in COORD_MODES else "Axial"
    lines = [f"Hex ({label_text(h, style, pointy).replace(',', ', ')})"]
    if doc.shared_note(h):   # a hex two or three big hexes share (7.21)
        lines.append(doc.shared_note(h))
    more = [
        f"axial    ({q}, {r})",
        f"cube     ({q}, {r}, {-q - r})",
        f"offset   ({col}, {row}) {'odd-r' if pointy else 'odd-q'}",
        f"paint    {paint or 'none'}",
        f"shown    {color or 'default'} ({shown})",
        f"neighbors {n_in} of 6 in grid",
        f"in range {in_range} within {k}",
    ]
    return lines, more


def _rule_tip(doc, tid, states, n):
    """A rule tag's row tooltip: which rule adds it, and any override (_rule_tip)."""
    rules = doc.rules_adding(tid)
    if not rules and all(x == "blocked" for x in states):
        return "Blocked: the paint's color would add it."
    names = ", ".join(f"“{r.name}”" for r in rules) or "a rule that no longer exists"
    if all(x == "blocked" for x in states):
        text = f"Blocked: rule {names} would add it."
    elif all(x == "kept" for x in states):
        text = f"Kept from rule {names}, even if the rule stops matching."
    else:
        text = f"Added by rule {names}."
    if n > 1:
        text += f" ({len(states)} of {n} selected hexes)"
    return text


def _tags(doc, targets, cells):
    """Each tag's row in the checklist for the hexes (DetailsForm._refresh_tags): its
    tick, what follows its name, its look and tooltip; the rows to open; the note."""
    n = len(cells)
    assigned, implied, ruled, inherited, colored, iconed, pathed = {}, set(), {}, {}, {}, {}, {}
    sub = doc.has_above()   # its hexes may show their big hex's tags
    for h, c in zip(targets, cells):
        for t in c.tags:
            assigned[t] = assigned.get(t, 0) + 1
        if sub and not (c.tags or "tags" in c.own):
            for t in doc.hand_tags(h):
                inherited[t] = inherited.get(t, 0) + 1
        for t in doc.color_tags(h):
            colored.setdefault(t, []).append(doc.swatch_label(doc.color_link(h)))
        for t in doc.icon_tags(h):   # from the hex's icons (8.10): one entry per hex
            iconed.setdefault(t, []).append(
                [doc.palette_icon_label(i.id) for i in doc.icon_tag_sources(h, t)])
        for t in doc.path_tags(h):   # from routes crossing it or along it (9.12)
            pathed.setdefault(t, []).append(
                [doc.path_label(p) for p in doc.path_tag_sources(h, t)])
        implied.update(doc.effective_tags(c, h))
        for t in c.keep + list(doc.auto.get(h, ())) + c.block:
            ruled.setdefault(t, []).append(doc.tag_state(h, t))
    above = doc.scale_name(doc.sheet.scale - 1) if sub else ""
    where = "this hex." if n == 1 else "these hexes."
    rows, opened = {}, []
    for tid in doc.walk():
        count = assigned.get(tid, 0)
        states = [x for x in ruled.get(tid, ()) if x in ("auto", "kept", "blocked")]
        note, look, tip = "", "", ""
        if count == n:
            state = "on"
        elif count:
            state = "mixed"
        elif tid in inherited:
            state = "on" if inherited[tid] == n else "mixed"
            look, note = "rule", f"   from {above}"
            tip = (f"From the {above} hex one Scale up. This hex shows its big hex's tags "
                   "until it has its own; ticking or unticking a tag gives it its own copy.")
            states = []
        elif tid in colored and not states:
            state = "on" if len(colored[tid]) == n else "mixed"
            look, note = "rule", "   color"
            names = ", ".join(f"“{x}”" for x in dict.fromkeys(colored[tid]))
            tip = f"From the color {names}. Right-click to block it on {where}"
        elif tid in iconed and not states:
            state = "on" if len(iconed[tid]) == n else "mixed"
            look, note = "rule", "   icon"
            names = ", ".join(f"“{x}”" for x in
                              dict.fromkeys(x for xs in iconed[tid] for x in xs))
            tip = f"From the icon {names}. Right-click to block it on {where}"
        elif tid in pathed and not states:
            state = "on" if len(pathed[tid]) == n else "mixed"
            look, note = "rule", "   route"
            names = ", ".join(f"“{x}”" for x in
                              dict.fromkeys(x for xs in pathed[tid] for x in xs))
            tip = f"From the route {names}. Right-click to block it on {where}"
        elif states and all(x == "blocked" for x in states):
            state, look, note = "blocked", "blocked", "   blocked"
        elif states:
            state = "kept" if all(x == "kept" for x in states) else "auto"
            look, note = "rule", "   kept" if state == "kept" else "   auto"
        elif tid in implied:
            state = "implied"
        else:
            state = "off"
        if states and count < n:
            tip = _rule_tip(doc, tid, states, n)
        if state != "off" or note:
            rows[tid] = {"state": state, "note": note, "look": look, "tip": tip}
        if count or states or tid in inherited or tid in colored or tid in iconed \
                or tid in pathed:
            opened.append(tid)
    notes = []
    if any(x in ("auto", "kept", "blocked") for xs in ruled.values() for x in xs):
        notes.append("Right-click a rule tag to keep or block it on " + where)
    if inherited:
        notes.append(f"Tags marked “from {above}” come from the big hex.")
    if colored:
        notes.append("Tags marked “color” come with the paint's swatch.")
    if iconed:
        notes.append("Tags marked “icon” come with an icon on the hex.")
    if pathed:
        notes.append("Tags marked “route” come with a route through or along it.")
    own = sub and any(c.own or c.tags or c.paint is not None for c in cells)
    return {"rows": rows, "open": opened, "note": " ".join(notes), "inherit": bool(own)}


def details_of(engine, screen, args):
    """What a Hex details shows for `hexes` (DetailsForm.refresh): `fixed` for a window
    opened for its hexes. `style` and `radius` are the screen's coordinate style and
    Range (for the More lines); `anchor` the selection's last clicked hex."""
    doc = engine.doc
    targets = targets_of(engine, args)
    lines, more = _readout(engine, targets, args)
    out = {"targets": [list(h) for h in targets], "lines": lines, "more": more}
    library = allows(screen.mode, EDIT_LIBRARY)
    out["library"] = "" if library else blocked_message(screen.mode, EDIT_LIBRARY)
    if not targets:
        out["placeholder"] = GONE if args.get("fixed") else NOTHING
        return out
    cells = [doc.cells.get(h) or Cell() for h in targets]

    def common(attr):
        values = {getattr(c, attr) for c in cells}
        return [values.pop(), False] if len(values) == 1 else ["", True]

    names = {doc.placeholder(h)[0] for h in targets}
    out["name"] = common("name")
    out["nameHint"] = names.pop() if len(names) == 1 else ""
    out["notes"] = common("notes")
    att, mixed = common("attachment")
    out["attachment"] = [att, mixed]
    missing = att and not mixed and not is_url(att) and not os.path.exists(att)
    out["attWarning"] = f"File not found: {att}" if missing else ""
    out["tags"] = _tags(doc, targets, cells)
    out["fields"] = _fields(doc, targets, cells)
    out["icons"] = _icons(engine, targets, cells, args)
    out["portals"] = _portals(doc, targets, cells)
    out["title"] = _title(doc, targets)
    return out


def _title(doc, targets):
    """Open in window's title (DetailsWindow.update_title)."""
    if len(targets) == 1:
        h = targets[0]
        return f"{doc.hex_title(h)[0]} ({h[0]}, {h[1]}) - Hex details"
    return f"{len(targets)} hexes - Hex details"


# ------------------------------------------------------------------ Fields (14.08)
FIELDS_HELP = (
    "A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, "
    "search and compare the same fact across hexes.\n"
    "\n"
    "Examples:\n"
    "* An \"Explored\" yes/no field on every biome hex lets a rule mark unexplored hexes so "
    "the party's progress shows on the map.\n"
    "* A \"Controlled by\" pick-from-a-list field holding your factions lets Find show every "
    "hex the Cult of Kurtulmak holds.")
STANDARD_HELP = (
    "Every hex whose tags give an Elevation or an Obstructed View? has both (a terrain "
    "swatch's tag gives them). Grey or plain: from its tags. Type or tick to give this "
    "hex its own (a clearing in a forest, a lone rise); x goes back to its tags'.")
STANDARD_TIPS = {
    "f_elevation": "Elevation: the height of the ground in whole levels (0 sea level, 1 hills, "
                   "2 mountains, 3 high peaks; water is 0)",
    "f_obstructed": "Obstructed View?: ticked, a party here sees only the six hexes around "
                    "it, and the hex blocks sight past it"}


def join_or(names):
    """ "a", "a or b", "a, b or c"."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]


def field_rule_text(doc, rule):
    """The hexes a field rule (11.08) reaches, as Hex details heads its field."""
    if rule.reach == FIELD_ALL:
        text = "Every painted hex"
    else:
        names = [doc.tags[t].name for t in rule.tags if t in doc.tags]
        text = "Hexes with " + (join_or(names) if names else "missing tags")
    lv = doc.level(rule.level) if rule.level is not None else None
    return text + (f" on {lv.name}" if lv is not None else "")


def _shown(fdef, value):
    """A field's value as its box shows it."""
    if fdef.type == "bool":
        return bool(value)
    if fdef.type == "number":
        return format_number(value) if value is not None else ""
    return "" if value is None else str(value)


def _fields(doc, targets, cells):
    """The Fields section (DetailsForm._refresh_fields, _build_fields, _load_standard):
    the standard fields when every hex has them, then each owner's fields under its
    heading (a tag's path, the hexes a field rule reaches with Edit..., or "This hex
    only"), each with its value or "(mixed)", and the note."""
    n = len(targets)
    per_cell = [doc.cell_fields(c, h) for h, c in zip(targets, cells)]
    shared = set.intersection(*[{f.id for f, _ in fl} for fl in per_cell])
    fields = [(f, o) for f, o in per_cell[0] if f.id in shared]
    others = len(set().union(*[{f.id for f, _ in fl} for fl in per_cell])) - len(shared)
    standard = [doc.standard_fields(h) for h in targets]
    out = {"help": FIELDS_HELP, "standard": None, "groups": []}
    if all(standard):
        rows = []
        for i, f in enumerate(STANDARD_FIELDS):
            got = [st[i] for st in standard]
            values = [v for _f, v, _own in got]
            owns = [own for _f, _v, own in got]
            mixed = any(v != values[0] for v in values)
            get = doc.tags_elevation if f.id == "f_elevation" else doc.tags_obstructed
            froms = [get(h) for h in targets]
            if all(src is None for _v, src in froms):
                where = "Its tags give none."
            elif len(set(froms)) == 1:
                value, src = froms[0]
                where = f"Its tags give {format_field_value(f, value)} (from {doc.tags[src].name})."
            else:
                where = "Their tags give different values."
            tip = where + (" Set here: x goes back to the tags'." if any(owns) else
                           (" Type another to give it its own." if f.type != "bool" else
                            " Tick or untick it to give it its own."))
            row = {"id": f.id, "name": f.name, "type": f.type, "own": any(owns),
                   "tip": STANDARD_TIPS[f.id] + ". " + tip,
                   "clearTip": "Take this hex's own value away: " + where}
            if f.type == "bool":
                row.update(value=bool(values[0]) and not mixed, mixed=mixed)
            elif any(owns):
                row.update(value=_shown(f, values[0]), mixed=mixed or not all(owns), hint="")
            else:   # from the tags: grey in the box
                row.update(value="", mixed=False,
                           hint=MIXED if mixed else format_field_value(f, values[0]))
            rows.append(row)
        out["standard"] = {"title": "Standard fields", "help": STANDARD_HELP, "rows": rows}
    last = object()
    for f, owner in fields:
        if owner != last:
            last = owner
            if isinstance(owner, FieldRule):
                title, rule = field_rule_text(doc, owner), f.id
            else:
                title = doc.path(owner) if owner else ("This hex only" if n == 1
                                                       else "These hexes only")
                rule = None
            out["groups"].append({"title": title, "rule": rule, "fields": []})
        values = [c.fields.get(f.id) for c in cells]
        mixed = any(v != values[0] for v in values)
        item = {"id": f.id, "name": f.name, "type": f.type, "options": list(f.options),
                "value": _shown(f, values[0]), "mixed": mixed,
                "remove": "rule" if isinstance(owner, FieldRule) else ("local" if owner is None
                                                                       else None)}
        out["groups"][-1]["fields"].append(item)
    note = "" if fields or all(standard) else "No fields yet. Tags with fields add them here."
    if others:
        note = (note + " " if note else "") + \
            f"{others} more field{'s' if others != 1 else ''} not shared by all selected hexes."
    out["note"] = note
    return out


# ------------------------------------------------------------------ Icons (14.08)
def _icons(engine, targets, cells, args):
    """The Icons section (DetailsForm._refresh_icons): the hex's own icons, top first,
    then, muted, those its tags and color give it, top first, those taken off it saying
    so (11.16). One hex only."""
    doc = engine.doc
    if len(targets) != 1:
        return {"single": False, "rows": [], "note": "Select a single hex to edit its icons."}
    h = targets[0]
    rows = [{"id": i.id, "label": i.label(), "inherited": False, "off": False,
             "hidden": bool(i.hidden)}
            for i in reversed(cells[0].icons)]
    inherited = doc.inherited_icons(h)
    for icon, src, tag in reversed(inherited):
        off = doc.icon_hidden(h, icon)
        where = f"tag {doc.tags[tag].name}" if src == "tag" else "color"
        rows.append({"id": icon.id, "label": f"{icon.label()} (from {where}"
                                             f"{', taken off' if off else ''})",
                     "inherited": True, "off": bool(off), "hidden": False})
    keys = str(args.get("stampKeys") or "") or "no key"
    note = "" if rows else (f"No icons. Use the Icon Tool ({keys}), drag one from its strip, "
                            "or Edit icons.")
    return {"single": True, "rows": rows, "note": note}


# ------------------------------------------------------------------ Portals (14.08)
def _portals(doc, targets, cells):
    """The Portals section (DetailsForm._refresh_links): the hex's portals, each line in
    its marker's color, and the note."""
    if len(targets) != 1:
        return {"single": False, "rows": [], "note": "Select a single hex to give it a portal."}
    links = list(cells[0].links)
    rows = [{"text": link_line(doc, k), "color": k.color or LINK_MARK, "canGo": bool(k.can_go),
             "end": [list(k.end[0]), list(k.end[1])], "hidden": bool(k.hidden)} for k in links]
    if any(not k.can_go for k in links):
        note = ("Go (or double-click) goes through a portal. \"Portal from\" is a one-way "
                "portal from that hex to this one: it can't be used from here.")
    elif links:
        note = "Go (or double-click) goes to the hex at the portal's other end."
    else:
        note = ("A portal joins this hex to another, on this Level or another: stairs, a cave "
                "mouth, a magic gate.")
    return {"single": True, "rows": rows, "note": note}


# ------------------------------------------------------------------ the requests
def op_of(engine, screen, args):
    return details_of(engine, screen, args)


def _targets(engine, args):
    targets = targets_of(engine, args)
    if not targets:
        raise RequestError("Select a hex first.")
    return targets


def op_set(engine, screen, args):
    """Typing in the Name, Attachment or Notes box (DetailsForm._set_*): the hexes get
    it at once, one undo step while the box keeps the keyboard; `merge` false makes a
    step of its own (Browse..., Clear)."""
    doc = engine.doc
    targets = _targets(engine, args)
    what = args.get("what")
    value = str(args.get("value") or "")
    merge = args.get("merge", True) is not False
    if what == "name":
        doc.set_name(targets, value, merge=merge)
    elif what == "notes":
        doc.set_notes(targets, value, merge=merge)
    elif what == "attachment":
        doc.set_attachment(targets, value, merge=merge)
    else:
        raise RequestError("Name, notes or attachment.")


def op_seal(engine, screen, args):
    """A box was left: the typing in it is one undo step, done."""
    engine.doc.seal_history()


def op_tag(engine, screen, args):
    """A click or Space on a checklist row (DetailsForm._toggle_tag): the tag goes on the
    hexes, or off when every one shows it (a small hex's may be its big hex's)."""
    doc = engine.doc
    targets = _targets(engine, args)
    tid = args.get("tag")
    if tid not in doc.tags:
        raise RequestError("Pick a tag first.")
    if all(tid in doc.hand_tags(h) for h in targets):
        doc.unassign_tag(targets, tid, label="Untag hexes")
    else:
        doc.assign_tag(targets, tid, label="Tag hexes")


def op_tag_menu(engine, screen, args):
    """The right-click menu of a checklist row (DetailsForm._on_tag_menu): Keep, Block
    and Let the rules decide for a rule tag; Block and Let ... add it again for one its
    color, icon or route gives; then the tag's own items."""
    doc = engine.doc
    targets = _targets(engine, args)
    tid = args.get("tag")
    if tid not in doc.tags:
        raise RequestError("Pick a tag first.")
    states = {doc.tag_state(h, tid) for h in targets}
    items = []
    if states & {"auto", "kept", "blocked", "color", "icon", "path"} and not doc.rules_adding(tid):
        icon = any(tid in doc.palette_icon_tags(i.link) for h in targets
                   for i in (doc.cells[h].icons if h in doc.cells else ()))
        route = any(tid in doc.path_style_tags(p.style) for h in targets for p in doc.paths_at(h))
        src = "icon" if icon else "route" if route else "color"
        items += [{"label": f"Block on this hex (its {src} doesn't add it here)",
                   "override": "block", "enabled": states != {"blocked"}},
                  {"label": f"Let its {src} add it again", "override": None,
                   "enabled": "blocked" in states},
                  {"sep": True}]
    elif states & {"auto", "kept", "blocked", "color", "icon", "path"}:
        items += [{"label": "Keep (stays even if the rule stops matching)", "override": "keep",
                   "enabled": states != {"kept"}},
                  {"label": "Block (the rule never adds it here)", "override": "block",
                   "enabled": states != {"blocked"}},
                  {"label": "Let the rules decide", "override": None,
                   "enabled": not states <= {"auto", None}},
                  {"sep": True}]
    on = allows(screen.mode, EDIT_LIBRARY)
    name = doc.tags[tid].name
    items += [{"label": "New top-level tag...", "run": "new", "enabled": on},
              {"label": f"New child tag under “{name}”...", "run": "child", "enabled": on},
              {"label": "Rename...", "run": "rename", "enabled": on},
              {"label": "Edit tag...", "run": "edit", "enabled": on},
              {"label": "Change parent...", "run": "move", "enabled": on},
              {"label": "Delete...", "run": "delete", "enabled": on}]
    return {"items": items}


def op_override(engine, screen, args):
    """Keep, Block or let the rules decide (set_rule_override)."""
    doc = engine.doc
    targets = _targets(engine, args)
    tid = args.get("tag")
    if tid not in doc.tags:
        raise RequestError("Pick a tag first.")
    mode = args.get("mode") if args.get("mode") in ("keep", "block") else None
    doc.set_rule_override(targets, tid, mode)


def op_inherit(engine, screen, args):
    """Use the big hex's paint and tags (DetailsForm._inherit_again)."""
    engine.doc.inherit_again(_targets(engine, args))


def op_browse(engine, screen, args):
    """Browse... (DetailsForm._browse): a file picked in the system's window becomes the
    attachment, a step of its own."""
    targets = _targets(engine, args)
    if engine.native is None:
        raise RequestError("A file is needed.")
    path = engine.native.ask_attachment_path()
    if path:
        engine.doc.set_attachment(targets, os.path.normpath(path), merge=False)


def op_open(engine, screen, args):
    """Open (app.open_attachment): a web link in the browser, a file with the program the
    system has for it. Today's words when there is none, or the file has gone."""
    target = str(args.get("target") or "").strip()
    if not target:
        return {"note": "There is no attachment to open."}
    if is_url(target):
        webbrowser.open(target if "://" in target or target.startswith("mailto:")
                        else "https://" + target)
        return None
    if not os.path.exists(target):
        return {"tell": {"title": "File not found",
                         "text": f"The linked file can't be found:\n\n{target}\n\nIt may have "
                                 "been moved, renamed or deleted."}}
    try:
        if sys.platform.startswith("win"):
            os.startfile(target)   # noqa (Windows only)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", target])
        else:
            subprocess.Popen(["xdg-open", target])
    except OSError as exc:
        return {"tell": {"title": "Could not open", "text": str(exc)}}
    return None


# ------------------------------------------------------------------ Fields' requests
def _field_value(fdef, args, standard):
    """The value typed or picked, as stored; ValueError for a number that isn't one (or,
    for a standard field, a whole one)."""
    value = args.get("value")
    if fdef.type == "bool":
        return bool(value)
    if fdef.type == "number":
        v = parse_number(str(value or ""))
        if standard and v is not None and v != int(v):
            raise ValueError("an elevation is a whole number")
        return v
    return str(value) if value not in (None, "") else None


def op_field(engine, screen, args):
    """A field's box typed in, ticked or picked from (FieldWidget._set): the hexes get
    it, typing one undo step until the box is left. {"invalid": True} for a number that
    isn't one (the box shows it)."""
    doc = engine.doc
    targets = _targets(engine, args)
    fid = args.get("field")
    standard = next((f for f in STANDARD_FIELDS if f.id == fid), None)
    fdef = standard or next((f for f, _o in doc.cell_fields(doc.cells.get(targets[0]) or Cell(),
                                                            targets[0]) if f.id == fid), None)
    if fdef is None:
        raise RequestError("That field isn't on the hexes picked.")
    try:
        value = _field_value(fdef, args, standard is not None)
    except ValueError:
        return {"invalid": True}
    merge = fdef.type not in ("bool", "choice") and args.get("merge", True) is not False
    if standard is None:
        doc.set_field(targets, fid, value, merge=merge)
    else:
        doc.set_standard(targets, fid, value, merge=merge, drop_same=fdef.type == "bool")
    return None


def op_standard_clear(engine, screen, args):
    """A standard field's x: the hexes follow their tags again."""
    engine.doc.set_standard(_targets(engine, args), args.get("field"), None, merge=False)


def op_field_remove(engine, screen, args):
    """A field's x (_remove_local_field, _remove_rule_field). A field the map gave other
    hexes too asks first, with today's window: from every hex (`how` "every") or these
    only ("these")."""
    doc = engine.doc
    targets = _targets(engine, args)
    fid = args.get("field")
    rule = doc.field_rule(fid)
    if rule is None:
        doc.remove_local_field(targets, fid)
        return None
    how = args.get("how")
    if how not in ("every", "these"):
        n = len(targets)
        return {"choose": {
            "title": "Remove hex field",
            "text": f"Remove “{rule.field.name}” from every hex it was given to?",
            "buttons": [["Cancel", None, "Close without changing anything"],
                        ["Only this hex" if n == 1 else "Only these hexes", "these",
                         "Take it off the hex picked only: it stays off it" if n == 1 else
                         "Take it off the hexes picked only: it stays off them"],
                        ["Every hex", "every", "Take the field off every hex, with every value "
                                               "given to it"]]}}
    doc.remove_hex_field(targets, fid, everywhere=how == "every")
    return None


REACHES = ((FIELD_NO, "No"), (FIELD_ALL, "All"), (FIELD_SOME, "Some"))


def op_field_window(engine, screen, args):
    """The New hex field window (dialogs.HexFieldDialog), or with `field` a field rule's
    Edit hex field window (without No): its words and what it starts with."""
    doc = engine.doc
    targets = _targets(engine, args)
    rule = doc.field_rule(args.get("field")) if args.get("field") else None
    n = len(targets)
    hints = {FIELD_NO: "This hex only" if n == 1 else "These hexes only",
             FIELD_ALL: "Every painted hex, now and later: not blank hexes, Air or Void",
             FIELD_SOME: "Every hex with one of the tags ticked (or a tag under one), now "
                         "and later"}
    level = rule.level if rule else None
    here = doc.level(level) if level is not None else doc.level(doc.sheet.level)
    return {
        "title": "Edit hex field" if rule else "New hex field",
        "field": rule.field.to_dict() if rule else None,
        "types": [[t, FIELD_TYPE_LABELS[t]] for t in FIELD_TYPES],
        "reaches": [[v, t, hints[v]] for v, t in REACHES if not (rule and v == FIELD_NO)],
        "reach": rule.reach if rule else FIELD_NO,
        "levels": [["this", "This Level", "Only hexes on " + (here.name if here else "this Level")],
                   ["each", "Each Level", "Hexes on every Level"]],
        "level": "this" if level is not None else "each",
        "tags": list(rule.tags) if rule else [],
        "apply": "Apply to other hexes?",
    }


def _level_of(doc, args):
    if args.get("level") != "this":
        return None
    rule = doc.field_rule(args.get("field")) if args.get("field") else None
    if rule is not None and rule.level is not None:
        return rule.level
    return doc.sheet.level


def op_field_count(engine, screen, args):
    """The window's line as its choices change (HexFieldDialog._sync_count)."""
    doc = engine.doc
    targets = _targets(engine, args)
    reach = args.get("reach") if args.get("reach") in (FIELD_ALL, FIELD_SOME) else FIELD_NO
    if reach == FIELD_NO:
        return {"apply": "Apply to other hexes?"}
    tags = [t for t in args.get("tags") or () if t in doc.tags]
    n = doc.field_reach(targets).count(reach, tags, _level_of(doc, args))
    return {"apply": f"Apply to {n} other {'hex' if n == 1 else 'hexes'}?"}


def op_field_add(engine, screen, args):
    """The window's OK (HexFieldDialog.ok, _add_local_field and _edit_rule_field):
    checked as today ({"error": why}); Some with nothing ticked is this hex only."""
    doc = engine.doc
    targets = _targets(engine, args)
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
    rule = doc.field_rule(args.get("field")) if args.get("field") else None
    reach = args.get("reach") if args.get("reach") in (FIELD_ALL, FIELD_SOME) else FIELD_NO
    tags = [t for t in args.get("tags") or () if t in doc.tags]
    if reach == FIELD_SOME and not tags and rule is None:
        reach = FIELD_NO   # Some with nothing ticked: this hex only
    level = _level_of(doc, args) if reach != FIELD_NO else None
    if rule is not None:
        old = rule.field
        fdef = FieldDef(old.id, name, ftype, options, old.extra)
        doc.set_field_rule(rule.id, fdef, reach, tags if reach == FIELD_SOME else [], level)
    else:
        fdef = FieldDef(new_id("f"), name, ftype, options)
        doc.add_hex_field(targets, fdef, reach, tags if reach == FIELD_SOME else [], level)
    return {"field": fdef.id}


# ------------------------------------------------------------------ Icons' requests
def op_icon_move(engine, screen, args):
    """Up and Down: the hex's own icon drawn higher or lower (move_icon)."""
    targets = _targets(engine, args)
    if len(targets) != 1:
        raise RequestError("Select a single hex to edit its icons.")
    engine.doc.move_icon(targets[0], args.get("icon"), 1 if int(args.get("delta", 1)) > 0 else -1)


def op_icon_delete(engine, screen, args):
    """Delete: the hex's own icon goes; an inherited one is taken off this hex only, or
    brought back (11.16)."""
    doc = engine.doc
    targets = _targets(engine, args)
    if len(targets) != 1:
        raise RequestError("Select a single hex to edit its icons.")
    if args.get("inherited"):
        doc.hide_inherited_icon(targets[0], args.get("icon"), not args.get("off"))
    else:
        doc.remove_icons([(targets[0], args.get("icon"))])


def op_icon_hidden(engine, screen, args):
    """Hide or show one placed icon for players (16.03)."""
    targets = _targets(engine, args)
    if len(targets) != 1:
        raise RequestError("Select a single hex to edit its icons.")
    engine.doc.set_icon_hidden(targets[0], args.get("icon"), bool(args.get("hidden")))


# ------------------------------------------------------------------ Portals' requests
def _end(args):
    try:
        (lid, scale), h = args["end"]
        return (str(lid), int(scale)), (int(h[0]), int(h[1]))
    except (KeyError, TypeError, ValueError, IndexError):
        raise RequestError("Not a portal's end.")


def _one(engine, args):
    targets = _targets(engine, args)
    if len(targets) != 1:
        raise RequestError("Select a single hex to give it a portal.")
    return targets[0]


def _link(doc, h, end):
    cell = doc.cells.get(h)
    link = next((k for k in (cell.links if cell else ()) if k.end == end), None)
    if link is None:
        raise RequestError("That portal isn't here any more.")
    return link


def op_portal_go(engine, screen, args):
    """Go (DetailsForm._follow_link): a one-way portal that comes in says so; else the
    hover window's portal.go."""
    from .door import op_portal_go as go
    doc = engine.doc
    h, end = _one(engine, args), _end(args)
    link = _link(doc, h, end)
    if not link.can_go:
        return {"note": f"This one-way portal goes from {link_text(doc, end)} to here: it "
                        "can't be used from this hex."}
    return go(engine, screen, {"end": [list(end[0]), list(end[1])]})


def op_portal_remove(engine, screen, args):
    doc = engine.doc
    h, end = _one(engine, args), _end(args)
    doc.remove_link((doc.sheet.layer, h), end)


def op_portal_hidden(engine, screen, args):
    """Hide or show one portal for players (16.03)."""
    doc = engine.doc
    h, end = _one(engine, args), _end(args)
    _link(doc, h, end)
    doc.set_link_hidden((doc.sheet.layer, h), end, bool(args.get("hidden")))


def op_marker_window(engine, screen, args):
    """Marker... (DetailsForm._edit_marker): Stage 13's marker window for this portal."""
    from .door_tools import portal_row_of
    from .tool_words import MARKER_ONE_NOTE, MARKER_ONE_TITLE
    doc = engine.doc
    h, end = _one(engine, args), _end(args)
    link = _link(doc, h, end)
    window = dict(portal_row_of(engine, screen)["window"])
    window.update(title=MARKER_ONE_TITLE, note=MARKER_ONE_NOTE,
                  shape=link.shape or MARKER_DEFAULT["shape"], color=link.color or LINK_MARK,
                  way=link.way, random=None)
    return window


def op_marker_set(engine, screen, args):
    """The marker window's OK: both ends show it (set_link_marker), one undo step."""
    from .door_tools import _marker_args
    doc = engine.doc
    h, end = _one(engine, args), _end(args)
    shape, color = _marker_args(args)
    doc.set_link_marker((doc.sheet.layer, h), end, shape, color)


COORD_HINTS = {"Axial": "axial q, r", "Cube": "cube q, r, s", "Offset": "offset column, row"}


def op_portal_window(engine, screen, args):
    """Portal... (LinkDialog): the window's words, the Levels to pick from (the one
    below suggested, stairs down), and the advanced view's box."""
    doc = engine.doc
    h = _one(engine, args)
    style = args.get("style") if args.get("style") in COORD_MODES else "Axial"
    levels = list(doc.levels)
    i = doc.level_index(doc.sheet.level)
    below = i + 1 if i + 1 < len(levels) else (i - 1 if i else 0)
    scale = doc.sheet.scale
    where = doc.level(doc.sheet.level).name + (f", {doc.scale_name()}" if scale else "")
    name = label_text(h, style, doc.pointy).replace(",", ", ")
    return {"title": "Portal from this hex",
            "head": f"A portal from hex ({name}) on {where} to:",
            "levels": [[lv.id, lv.name] for lv in levels], "level": levels[below].id,
            "here": doc.sheet.level, "advanced": bool(engine.settings.get("link_dialog_advanced")),
            "coords": name, "coordHint": f"{COORD_HINTS[style]}, as the View section's labels",
            "help": ["Click a hex to choose it.",
                     "Drag to move the map, scroll to zoom. The white outline is the hex the "
                     "portal starts from."],
            "place": ["This hex's own place is suggested (stairs straight down, say).",
                      "Every Level has the same grid."]}


def op_portal_map(engine, screen, args):
    """The window's map of a Level (LinkMap.show): its hexes at the Scale and place on
    screen in their fill colors (Air and Void as the map's background), the hexes around
    dimmed, and the portals already there as dots."""
    from .photos import AIR, VOID
    doc = engine.doc
    lid = args.get("level")
    if doc.level(lid) is None:
        raise RequestError("That Level no longer exists.")
    fills = doc.level_fills(lid)
    around = doc.context_hexes()
    hexes = []
    for hx in doc.view_order:
        v = fills.get(hx)
        hexes.append([hx[0], hx[1], None if v in (AIR, VOID) else (v or ""), hx in around])
    dots = []
    for hx, cell in doc.layers.get((lid, doc.sheet.scale), {}).items():
        if not cell.links or hx not in doc.view_set:
            continue
        for i, k in enumerate(cell.links[:3]):
            dots.append([hx[0], hx[1], i, k.color or LINK_MARK, k.way == LINK_IN or k.color is None])
    return {"hexes": hexes, "dots": dots, "fit": [list(hx) for hx in doc.focus_hexes()],
            "pointy": doc.pointy}


def op_portal_chosen(engine, screen, args):
    """The line under the window's map: "Chosen: Caves (8, 1)"."""
    doc = engine.doc
    try:
        h = (int(args["h"][0]), int(args["h"][1]))
    except (KeyError, TypeError, ValueError, IndexError):
        return {"text": "Click a hex on the map."}
    return {"text": f"Chosen: {link_text(doc, ((args.get('level'), doc.sheet.scale), h))}"}


def op_portal_add(engine, screen, args):
    """Make portal (LinkDialog.ok, DetailsForm._add_link): the hex chosen on the map, or
    typed in the advanced view's box, checked as today ({"error": why})."""
    import re
    from .hexmath import offset_to_axial
    doc = engine.doc
    h = _one(engine, args)
    lid = args.get("level")
    if doc.level(lid) is None:
        return {"error": "That Level no longer exists."}
    if args.get("advanced") is not None:
        engine.settings.set("link_dialog_advanced", bool(args.get("advanced")))
    if "coords" in args:
        style = args.get("style") if args.get("style") in COORD_MODES else "Axial"
        parts = [p for p in re.split(r"[\s,;]+", str(args["coords"]).strip().strip("()")) if p]
        try:
            nums = [int(p) for p in parts]
        except ValueError:
            nums = None
        want = 3 if style == "Cube" else 2
        if not nums or len(nums) not in (2, want):
            example = {"Cube": "3, -1, -2", "Offset": "4, 2"}.get(style, "3, -1")
            return {"error": f"Type {COORD_HINTS[style]} as whole numbers, like {example}."}
        if style == "Cube" and len(nums) == 3 and sum(nums) != 0:
            return {"error": "Cube coordinates add up to 0."}
        far = offset_to_axial(nums[0], nums[1], doc.pointy) if style == "Offset" else (nums[0], nums[1])
    else:
        try:
            far = (int(args["chosen"][0]), int(args["chosen"][1]))
        except (KeyError, TypeError, ValueError, IndexError):
            return {"error": "Click the hex the portal leads to on the map."}
    scale = doc.sheet.scale
    if not doc.hex_exists(scale, far):
        col, row = axial_to_offset(far[0], far[1], doc.pointy)
        return {"error": f"Hex ({far[0]}, {far[1]}) isn't on the map (offset {col}, {row})."}
    end = ((lid, scale), far)
    here = (doc.sheet.layer, h)
    if end == here:
        return {"error": "Choose another hex: a portal can't lead from a hex to itself."}
    way = args.get("way") if args.get("way") in (LINK_OUT, LINK_IN) else LINK_BOTH
    a, b = (end, here) if way == LINK_IN else (here, end)
    try:
        if not doc.add_link(a, b, one_way=way != LINK_BOTH):
            return {"note": "Those hexes have a portal between them already."}
    except TagError as exc:
        return {"note": str(exc)}
    return {"made": True}

OPS = {
    "details.of": op_of,
    "details.set": op_set,
    "details.seal": op_seal,
    "details.tag": op_tag,
    "details.tag_menu": op_tag_menu,
    "details.override": op_override,
    "details.inherit": op_inherit,
    "details.browse": op_browse,
    "details.open": op_open,
    "details.field": op_field,
    "details.standard_clear": op_standard_clear,
    "details.field_remove": op_field_remove,
    "details.field_window": op_field_window,
    "details.field_count": op_field_count,
    "details.field_add": op_field_add,
    "details.icon_move": op_icon_move,
    "details.icon_delete": op_icon_delete,
    "details.icon_hidden": op_icon_hidden,
    "details.portal_go": op_portal_go,
    "details.portal_remove": op_portal_remove,
    "details.portal_hidden": op_portal_hidden,
    "details.marker_window": op_marker_window,
    "details.marker_set": op_marker_set,
    "details.portal_window": op_portal_window,
    "details.portal_map": op_portal_map,
    "details.portal_chosen": op_portal_chosen,
    "details.portal_add": op_portal_add,
}
