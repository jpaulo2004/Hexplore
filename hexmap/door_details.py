"""Hex details (14.07), worked out and run by the engine, as the old screen's form
(legacy_ui/details.py's DetailsForm): what it shows for the hexes it edits (the right
panel's follow the selection) and the edits it makes. Typing in a box is one undo step,
sealed when the box is left (`details.seal`), as today.

This step's sections: Coordinates, Name (with the attachment), Tags and Notes; 14.08 adds
Portals, Fields and Icons, and Open in window.
"""

import os
import subprocess
import sys
import webbrowser

from .door_tools import ToolError as RequestError
from .hexmath import axial_to_offset, hex_neighbors, hex_range
from .marks import COORD_MODES, label_text
from .model import EDIT_LIBRARY, Cell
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
    return out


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
}
