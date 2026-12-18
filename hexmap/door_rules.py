"""Edit > Auto-tag Rules... (15.07, 15.08): live rule session, builder, library, and Advanced mode."""

from .door_tools import ToolError as RequestError
from .model import STANDARD, STANDARD_FIELDS
from .modes import EDIT_LIBRARY, allows, blocked_message
from .rule_text import fits_builder, parse_rule, rule_to_text
from .rules import (
    ELEV_LABELS,
    ELEV_OPS,
    OP_LABELS,
    OPS_FOR_TYPE,
    Condition,
    Group,
    Rule,
    elevation_value,
    rule_cycles,
)

GROUP_MODES = (
    ("all of", "and", False),
    ("any of", "or", False),
    ("none of", "or", True),
    ("not all of", "and", True),
)
TYPES = (
    ("tag", "This hex"),
    ("neighbors", "Neighbors"),
    ("field", "Field"),
    ("elevation", "Elevation"),
)
QUANTS = (("any", "any"), ("all", "all"), ("atleast", "at least"))


def _sess(engine):
    s = getattr(engine, "_rules_session", None)
    if s is None or s.get("doc_id") != id(engine.doc):
        s = {
            "doc_id": id(engine.doc),
            "active": False,
            "applied": False,
            "lib_working": [r.copy() for r in engine.files.rule_library],
            "lib_start": [r.to_dict() for r in engine.files.rule_library],
        }
        engine._rules_session = s
    return s


def _ensure_paint(screen):
    if not allows(screen.mode, EDIT_LIBRARY):
        raise RequestError(blocked_message(screen.mode, EDIT_LIBRARY))


def _unique_name(doc, base):
    names = {r.name for r in doc.rules}
    if base not in names:
        return base
    i = 2
    while f"{base} {i}" in names:
        i += 1
    return f"{base} {i}"


def _tag_label(doc, tid, rule=None):
    if tid in doc.tags:
        return doc.path(tid)
    if tid is None:
        return ""
    name = (rule.tag_names.get(tid) if rule else None) or tid
    return f"(missing tag: {name})"


def _field_choices(doc):
    out = []
    seen = set()
    for f in STANDARD_FIELDS:
        seen.add(f.id)
        out.append((f, f"{f.name} ({STANDARD})"))
    for t in doc.walk():
        for f in doc.tags[t].fields:
            if f.id not in seen:
                seen.add(f.id)
                out.append((f, f"{f.name} ({doc.tags[t].name})"))
    return [
        {
            "id": f.id,
            "name": f.name,
            "label": label,
            "type": f.type,
            "options": list(f.options),
            "ops": [[o, OP_LABELS[o]] for o in OPS_FOR_TYPE.get(f.type, ("eq",))],
        }
        for f, label in out
    ]


def _status_and_warnings(doc, selected_id):
    eng = doc.rule_engine
    parts = []
    r = doc.rule(selected_id) if selected_id else None
    if r is not None:
        if not r.enabled:
            parts.append("This rule is off.")
        elif r.add not in doc.tags:
            parts.append("Choose the tag this rule adds.")
        else:
            n = sum(1 for tags in doc.auto.values() if r.add in tags)
            parts.append(f"Adds \u201c{doc.tags[r.add].name}\u201d to {n} "
                         f"hex{'es' if n != 1 else ''} now.")
    parts.append(f"All rules checked {len(doc.grid_order):,} hexes in "
                 f"{eng.last_seconds * 1000:.0f} ms.")

    warn = []
    loops = rule_cycles(doc.rules, doc.lineage, doc.tag_terrain)
    for ids, flips in loops:
        names = " and ".join(f"\u201c{doc.rule(i).name}\u201d" for i in ids if doc.rule(i))
        if len(ids) == 1:
            text = f"Rule {names} depends on its own tag"
        else:
            text = f"Rules {names} depend on each other in a loop"
        text += (": they can keep undoing each other, so checking stops after a few "
                 "passes." if flips else ". That's fine while they only add tags; they "
                 "spread until nothing changes.")
        warn.append(text)
    if eng.unstable:
        warn.append(f"{len(eng.unstable)} hexes never settled (rules kept changing them); "
                    "they were left as the last pass had them.")
    for rule in doc.rules:
        gone = [t for t in rule.tags() if t and t not in doc.tags]
        if gone:
            names = ", ".join(f"\u201c{rule.tag_names.get(t) or t}\u201d" for t in gone)
            warn.append(f"Rule \u201c{rule.name}\u201d uses "
                        + (f"a tag that no longer exists: {names}." if len(gone) == 1
                           else f"tags that no longer exist: {names}."))
    loop_ids = {rid for ids, _ in loops for rid in ids}
    return " ".join(parts), "\n".join(warn), loop_ids


def _lib_changed(s):
    return [r.to_dict() for r in s["lib_working"]] != s["lib_start"]


def state_data(engine, selected_id=None):
    doc = engine.doc
    s = _sess(engine)
    if selected_id is None and doc.rules:
        selected_id = doc.rules[0].id
    if selected_id is not None and doc.rule(selected_id) is None:
        selected_id = doc.rules[0].id if doc.rules else None
    status, warning, loop_ids = _status_and_warnings(doc, selected_id)
    rules_out = []
    for r in doc.rules:
        d = r.to_dict()
        d["addLabel"] = _tag_label(doc, r.add, r)
        d["fitsBuilder"] = fits_builder(r)
        d["loop"] = r.id in loop_ids
        rules_out.append(d)
    pending = doc.rule_session_pending() or _lib_changed(s)
    return {
        "selectedId": selected_id,
        "rules": rules_out,
        "tags": [[t, doc.path(t)] for t in doc.walk()],
        "fields": _field_choices(doc),
        "groupModes": [{"label": l, "op": op, "negate": neg} for l, op, neg in GROUP_MODES],
        "types": [{"type": t, "label": l} for t, l in TYPES],
        "quants": [{"quant": q, "label": l} for q, l in QUANTS],
        "elevOps": [[o, ELEV_LABELS[o]] for o in ELEV_OPS],
        "status": status,
        "warning": warning,
        "pending": pending,
        "applied": s["applied"],
        "library": [
            {
                "id": r.id,
                "name": r.name,
                "inMap": any(m.source == r.id for m in doc.rules),
            }
            for r in s["lib_working"]
        ],
    }


def _clean_when(raw):
    if not isinstance(raw, dict):
        return Group("and", [Condition("tag")])
    return Group.from_dict(raw)


def _normalize_cond_values(cond):
    if cond.type == "elevation":
        cond.value = elevation_value(cond.value)


def _normalize_group(group):
    for item in group.items:
        if isinstance(item, Group):
            _normalize_group(item)
        else:
            _normalize_cond_values(item)


def op_open(engine, screen, _args):
    _ensure_paint(screen)
    doc = engine.doc
    s = _sess(engine)
    if not s["active"]:
        doc.start_rule_session()
        s["active"] = True
        s["applied"] = False
        s["lib_working"] = [r.copy() for r in engine.files.rule_library]
        s["lib_start"] = [r.to_dict() for r in s["lib_working"]]
    return state_data(engine)


def op_state(engine, screen, args):
    _ensure_paint(screen)
    return state_data(engine, args.get("selectedId"))


def op_new(engine, screen, _args):
    _ensure_paint(screen)
    doc = engine.doc
    _sess(engine)
    r = Rule(name=_unique_name(doc, "New rule"), when=Group("and", [Condition("tag")]))
    with doc.in_rule_session():
        doc.set_rules(doc.rules + [r], label="New rule")
    return state_data(engine, r.id)


def op_duplicate(engine, screen, args):
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("Choose a rule first.")
    c = Rule.from_dict(dict(r.to_dict(), id=None))
    c.name = _unique_name(doc, r.name + " copy")
    c.source = None
    rules = list(doc.rules)
    rules.insert(rules.index(r) + 1, c)
    with doc.in_rule_session():
        doc.set_rules(rules, label="Duplicate rule")
    return state_data(engine, c.id)


def op_delete(engine, screen, args):
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("Choose a rule first.")
    rules = [x for x in doc.rules if x.id != r.id]
    with doc.in_rule_session():
        doc.set_rules(rules, label=f"Delete rule {r.name}")
    next_id = rules[0].id if rules else None
    return state_data(engine, next_id)


def op_move(engine, screen, args):
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("Choose a rule first.")
    delta = int(args.get("delta") or 0)
    rules = list(doc.rules)
    i = rules.index(r)
    j = max(0, min(len(rules) - 1, i + delta))
    if i != j:
        rules.insert(j, rules.pop(i))
        with doc.in_rule_session():
            doc.set_rules(rules, label="Reorder rules")
    return state_data(engine, r.id)


def op_toggle(engine, screen, args):
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("That rule isn't here.")
    updated = r.copy()
    updated.enabled = not updated.enabled
    rules = [updated if x.id == r.id else x for x in doc.rules]
    label = f"{'Switch on' if updated.enabled else 'Switch off'} rule {updated.name}"
    with doc.in_rule_session():
        doc.set_rules(rules, label=label, merge_key=("rule", r.id))
    return state_data(engine, args.get("selectedId") or r.id)


def op_update(engine, screen, args):
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("That rule isn't here.")
    updated = r.copy()
    if "name" in args:
        updated.name = str(args["name"] or "").strip() or "Rule"
    if "enabled" in args:
        updated.enabled = bool(args["enabled"])
    if "add" in args:
        add = args["add"]
        updated.add = add if (add is None or add in doc.tags) else updated.add
    if "when" in args:
        when = _clean_when(args["when"])
        _normalize_group(when)
        updated.when = when
    updated.tag_names = {t: doc.tags[t].name for t in updated.tags() if t in doc.tags}
    rules = [updated if x.id == r.id else x for x in doc.rules]
    with doc.in_rule_session():
        doc.set_rules(rules, label=f"Edit rule {updated.name}", merge_key=("rule", updated.id))
    return state_data(engine, updated.id)


def op_apply(engine, screen, args):
    """Commit pending rule + library changes now and open a fresh rule session."""
    _ensure_paint(screen)
    doc = engine.doc
    s = _sess(engine)
    if _lib_changed(s):
        engine.files.rule_library[:] = [r.copy() for r in s["lib_working"]]
        try:
            engine.files.rule_library_file.save(engine.files.rule_library)
        except OSError as exc:
            raise RequestError(f"The rule library could not be saved ({exc}).") from exc
        s["lib_start"] = [r.to_dict() for r in s["lib_working"]]
    doc.end_rule_session(True)
    doc.start_rule_session()
    s["active"] = True
    s["applied"] = True
    return state_data(engine, args.get("selectedId"))


def op_lib_add(engine, screen, args):
    """Copy a rule from the working library into this map."""
    _ensure_paint(screen)
    doc = engine.doc
    s = _sess(engine)
    lid = args.get("libId")
    r = next((x for x in s["lib_working"] if x.id == lid), None)
    if r is None:
        raise RequestError("Choose a rule in the library list first.")
    with doc.in_rule_session():
        copy = doc.add_rule_copy(r)
    return state_data(engine, copy.id)


def op_lib_save(engine, screen, args):
    """Save the picked map rule into the working library."""
    _ensure_paint(screen)
    doc = engine.doc
    s = _sess(engine)
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("Choose a rule first.")
    entry = r.copy()
    entry.id = r.source or r.id
    entry.source = None
    entry.tag_names = {t: doc.tags[t].name for t in r.tags() if t in doc.tags}
    lib = s["lib_working"]
    existing_idx = next((i for i, old in enumerate(lib) if old.id == entry.id), None)
    if existing_idx is not None:
        if not args.get("confirmed"):
            return {"confirm": f"Replace \u201c{lib[existing_idx].name}\u201d in the library with this version?"}
        lib[existing_idx] = entry
    else:
        lib.append(entry)
    if r.source != entry.id:
        linked = r.copy()
        linked.source = entry.id
        rules = [linked if x.id == r.id else x for x in doc.rules]
        with doc.in_rule_session():
            doc.set_rules(rules, label="Link rule to library")
    return state_data(engine, r.id)


def op_lib_remove(engine, screen, args):
    """Remove a rule from the working library."""
    _ensure_paint(screen)
    s = _sess(engine)
    lid = args.get("libId")
    r = next((x for x in s["lib_working"] if x.id == lid), None)
    if r is None:
        raise RequestError("Choose a rule in the library list first.")
    if not args.get("confirmed"):
        return {"confirm": f"Remove \u201c{r.name}\u201d from the library? Maps that use it keep their own copy."}
    s["lib_working"] = [x for x in s["lib_working"] if x.id != lid]
    return state_data(engine, args.get("selectedId"))


def op_text_of(engine, screen, args):
    """Serialize rule `id` to rule text for Advanced mode."""
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("That rule isn't here.")
    return {"id": r.id, "text": rule_to_text(r, doc)}


def op_parse_text(engine, screen, args):
    """Parse edited rule text: return line errors, or apply valid changes inside the session."""
    _ensure_paint(screen)
    doc = engine.doc
    r = doc.rule(args.get("id"))
    if r is None:
        raise RequestError("That rule isn't here.")
    rule, errors = parse_rule(str(args.get("text") or ""), doc, base=r)
    if rule is None:
        return {
            "ok": False,
            "fitsBuilder": False,
            "errors": [[ln, msg] for ln, msg in errors],
            "errorText": "\n".join(f"Line {ln}: {msg}" for ln, msg in errors),
        }
    if rule != r:
        rules = [rule if x.id == r.id else x for x in doc.rules]
        with doc.in_rule_session():
            doc.set_rules(rules, label=f"Edit rule {rule.name}", merge_key=("rule", rule.id))
    return {
        "ok": True,
        "fitsBuilder": fits_builder(rule),
        "errors": [],
        "errorText": "",
        "state": state_data(engine, rule.id),
    }


def op_end(engine, screen, args):
    """Commit (`keep=True`) or discard (`keep=False`) pending rule and library changes."""
    doc = engine.doc
    s = _sess(engine)
    keep = bool(args.get("keep"))
    if keep and _lib_changed(s):
        engine.files.rule_library[:] = [r.copy() for r in s["lib_working"]]
        try:
            engine.files.rule_library_file.save(engine.files.rule_library)
        except OSError as exc:
            raise RequestError(f"The rule library could not be saved ({exc}).") from exc
    doc.end_rule_session(keep)
    s["active"] = False
    s["applied"] = False
    s["lib_working"] = [r.copy() for r in engine.files.rule_library]
    s["lib_start"] = [r.to_dict() for r in s["lib_working"]]
    return {"kept": keep, "dirty": doc.dirty}


OPS = {
    "rules.open": op_open,
    "rules.state": op_state,
    "rules.new": op_new,
    "rules.duplicate": op_duplicate,
    "rules.delete": op_delete,
    "rules.move": op_move,
    "rules.toggle": op_toggle,
    "rules.update": op_update,
    "rules.apply": op_apply,
    "rules.lib_add": op_lib_add,
    "rules.lib_save": op_lib_save,
    "rules.lib_remove": op_lib_remove,
    "rules.text_of": op_text_of,
    "rules.parse_text": op_parse_text,
    "rules.end": op_end,
}
