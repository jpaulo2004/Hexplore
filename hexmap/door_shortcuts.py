"""Edit > Shortcuts... requests (15.03): layout, Set, Add, Clear, Reset, Reset all."""

import sys

from .door_tools import ToolError as RequestError
from .shortcuts import (COMMANDS, GROUPS, LABELS, LAYOUT_NAMES, LAYOUTS, RESERVED, TOOL_OF,
                        Shortcuts, display, is_valid_spec)

LAYOUT_TIPS = {
    "orthodox": "Orthodox: the keys under the left hand, for the mouse in the right hand",
    "southpaw": "Southpaw: every key at its mirror place on the right of the keyboard, "
                "for the mouse in the left hand",
}


def _shortcuts(engine):
    return Shortcuts(engine.settings.get("shortcuts"), engine.settings.get("shortcut_layout"))


def _save(engine, sc):
    engine.set_setting("shortcut_layout", sc.layout)
    engine.set_setting("shortcuts", sc.to_settings())


def _state(engine, sc=None):
    sc = sc or _shortcuts(engine)
    mac = sys.platform == "darwin"
    groups = []
    for g in GROUPS:
        cmds = []
        for cid, label, grp, _ in COMMANDS:
            if grp != g:
                continue
            keys = sc.keys(cid)
            cmds.append({
                "id": cid,
                "label": label,
                "shortcut": display(keys[0], mac) if keys else "",
                "also": ", ".join(display(k, mac) for k in keys[1:]),
                "hasKeys": bool(keys),
            })
        groups.append({"name": g, "commands": cmds})
    reserved = ", ".join(sorted({display(k, mac) for k in RESERVED}))
    return {
        "layout": sc.layout,
        "layouts": [{"id": lid, "name": LAYOUT_NAMES[lid], "tip": LAYOUT_TIPS[lid]}
                    for lid in LAYOUTS],
        "isDefault": sc.is_default(),
        "groups": groups,
        "reserved": f"Kept free for commands still to come: {reserved}." if reserved else "",
    }


def _require_cmd(cid):
    if cid not in LABELS:
        raise RequestError(f"Unknown command: {cid}")
    return cid


def op_state(engine, screen, args):
    return _state(engine)


def op_layout(engine, screen, args):
    layout = args.get("layout")
    if layout not in LAYOUTS:
        raise RequestError("Orthodox or Southpaw.")
    sc = _shortcuts(engine)
    msg = ""
    if layout != sc.layout:
        sc.set_layout(layout)
        _save(engine, sc)
        own = " Keys you set yourself stay as they are." if not sc.is_default() else ""
        msg = f"The {LAYOUT_NAMES[layout]} layout: every default key changed.{own}"
    return {"state": _state(engine, sc), "message": msg}


def op_check(engine, screen, args):
    cid = _require_cmd(args.get("cid"))
    spec = args.get("spec")
    if not is_valid_spec(spec):
        raise RequestError("That key can't be used as a shortcut.")
    replace = bool(args.get("replace"))
    sc = _shortcuts(engine)
    mac = sys.platform == "darwin"
    scope = TOOL_OF.get(cid)
    reserved = None
    if spec in RESERVED and sc.owner(spec, scope) is None:
        reserved = {
            "title": "Reserved key",
            "text": f"{display(spec, mac)} is kept free for \u201c{RESERVED[spec]}\u201d in a "
                    "later version. Use it anyway?",
        }
    conflict = None
    other = sc.owner(spec, scope)
    if other is not None and other != cid:
        mine = sc.keys(cid)
        old = mine[0] if replace and mine else None
        can_swap = old is not None and old not in sc.keys(other)
        text = f"{display(spec, mac)} is already used by \u201c{LABELS[other]}\u201d."
        if can_swap:
            detail = (f"Swap gives \u201c{LABELS[other]}\u201d {display(old, mac)} instead. "
                      "Move takes the key away from it.")
        else:
            detail = f"Move takes the key away from \u201c{LABELS[other]}\u201d."
        conflict = {"title": "Key in use", "text": text, "detail": detail, "canSwap": can_swap}
    return {"spec": spec, "reserved": reserved, "conflict": conflict}


def op_assign(engine, screen, args):
    cid = _require_cmd(args.get("cid"))
    spec = args.get("spec")
    if not is_valid_spec(spec):
        raise RequestError("That key can't be used as a shortcut.")
    replace = bool(args.get("replace"))
    swap = bool(args.get("swap"))
    sc = _shortcuts(engine)
    mac = sys.platform == "darwin"
    scope = TOOL_OF.get(cid)
    other = sc.owner(spec, scope)
    sc.assign(cid, spec, replace=replace, swap=swap)
    _save(engine, sc)
    if other is not None and other != cid:
        gave = sc.keys(other)
        msg = (f"{display(spec, mac)} now runs \u201c{LABELS[cid]}\u201d. "
               f"\u201c{LABELS[other]}\u201d: "
               f"{', '.join(display(k, mac) for k in gave) or 'no key'}.")
    else:
        msg = f"{display(spec, mac)} now runs \u201c{LABELS[cid]}\u201d."
    return {"state": _state(engine, sc), "message": msg}


def op_clear(engine, screen, args):
    cid = _require_cmd(args.get("cid"))
    sc = _shortcuts(engine)
    sc.clear(cid)
    _save(engine, sc)
    return {
        "state": _state(engine, sc),
        "message": f"\u201c{LABELS[cid]}\u201d has no key now. Reset brings its default back.",
    }


def op_reset(engine, screen, args):
    cid = _require_cmd(args.get("cid"))
    sc = _shortcuts(engine)
    losers = sc.reset(cid)
    _save(engine, sc)
    if losers:
        msg = ("Default restored. It took its keys back from: "
               + ", ".join(f"\u201c{LABELS[c]}\u201d" for c in losers) + ".")
    else:
        msg = f"\u201c{LABELS[cid]}\u201d is back to its default."
    return {"state": _state(engine, sc), "message": msg}


def op_reset_all(engine, screen, args):
    sc = _shortcuts(engine)
    if sc.is_default():
        return {"state": _state(engine, sc), "message": "All shortcuts are already the defaults."}
    sc.reset_all()
    _save(engine, sc)
    return {"state": _state(engine, sc), "message": "All shortcuts are back to their defaults."}


OPS = {
    "shortcuts.state": op_state,
    "shortcuts.layout": op_layout,
    "shortcuts.check": op_check,
    "shortcuts.assign": op_assign,
    "shortcuts.clear": op_clear,
    "shortcuts.reset": op_reset,
    "shortcuts.reset_all": op_reset_all,
}
