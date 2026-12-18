"""Edit > Placeholder Names... (15.06): live template preview, examples, and saving."""

from .door_tools import ToolError as RequestError
from .looks import Fills, parse_hex
from .modes import EDIT_LIBRARY, allows, blocked_message
from .naming import Template
from .photos import fill_color, is_special

SAMPLES = 5


def _naming_dict(raw):
    if raw is None:
        return None
    return {"template": str(raw.get("template", "")), "title": bool(raw.get("title", True))}


def _problems(doc, tpl):
    if tpl.error:
        return tpl.error
    unknown = tpl.unknown(doc.find_category)
    if unknown:
        names = ", ".join(f"\u201c{c}\u201d" for c in unknown)
        return (f"No top-level tag is called {names}. A category is a top-level tag "
                "(like biome), matched without regard to capitals.")
    return ""


def _samples(doc, anchor, tpl):
    out = []
    if anchor in doc.view_set:
        out.append(anchor)
    seen = {doc.resolve_template(tpl, h)[0] for h in out}
    for h in doc.view_order:
        if len(out) > SAMPLES:
            break
        if not doc.all_tags(h) and doc.swatch_name(h) is None:
            continue
        name = doc.resolve_template(tpl, h)[0]
        if name not in seen:
            seen.add(name)
            out.append(h)
    blank = next((h for h in doc.view_order
                  if not doc.all_tags(h) and doc.swatch_name(h) is None), None)
    if blank is not None and len(out) <= SAMPLES and blank not in out:
        out.append(blank)
    return out


def _selected_preview(engine, screen, doc, anchor, tpl, problem):
    if anchor not in doc.view_set:
        return None
    builder = engine.builder(screen, doc.sheet.key, Fills())
    look = builder.look(anchor)
    fill = None
    if look is not None:
        c = look.get("c")
        fill = c if isinstance(c, str) else None
    else:
        raw_fill = doc.cells[anchor].fill if anchor in doc.cells else None
        if isinstance(raw_fill, str) and not is_special(raw_fill):
            fill = fill_color(raw_fill) or raw_fill
    name, named = doc.hex_title(anchor)
    if named:
        title_text = f"{name}  (typed name)"
        title_muted = False
    elif problem:
        title_text = "Fix the template first."
        title_muted = True
    else:
        title_text = doc.resolve_template(tpl, anchor)[0]
        title_muted = False
    tags = ", ".join(doc.tags[t].name for t in doc.all_tags(anchor) if t in doc.tags)
    return {
        "q": anchor[0],
        "r": anchor[1],
        "fill": fill,
        "hole": look is not None and look.get("s") == "H",
        "icons": list(look.get("i", ())) if look is not None else [],
        "titleText": title_text,
        "titleMuted": title_muted,
        "tagsText": f"Hex ({anchor[0]}, {anchor[1]}): " + (tags or "no tags"),
    }


def op_state(engine, screen, _args):
    """Initial state for Placeholder names: scopes, current templates, and orientation."""
    if not allows(screen.mode, EDIT_LIBRARY):
        raise RequestError(blocked_message(screen.mode, EDIT_LIBRARY))
    doc = engine.doc
    own = _naming_dict(doc.naming)
    return {
        "scope": "map" if own is not None else "all",
        "globalNaming": _naming_dict(doc.global_naming),
        "mapNaming": own,
        "pointy": doc.pointy,
    }


def op_preview(engine, screen, args):
    """Compute template problems, live selected hex, test hex name, and sample rows."""
    doc = engine.doc
    text = str(args.get("template") or "")
    title = bool(args.get("title", True))
    tpl = Template(text, title)
    problem = _problems(doc, tpl)

    anchor = None
    if args.get("anchor") is not None:
        try:
            cand = parse_hex(args["anchor"])
            if cand in doc.view_set:
                anchor = cand
        except (TypeError, ValueError):
            anchor = None
    if anchor is None and screen.selection.anchor in doc.view_set:
        anchor = screen.selection.anchor

    selected = _selected_preview(engine, screen, doc, anchor, tpl, problem)

    test_tags = [t for t in (args.get("testTags") or ()) if t in doc.tags]
    if problem:
        test_name = "Fix the template first."
        test_muted = True
    else:
        test_name = doc.resolve_template(tpl, None, tags=test_tags)[0]
        test_muted = False

    rows = []
    if not problem:
        for h in _samples(doc, anchor, tpl):
            tags = ", ".join(doc.tags[t].name for t in doc.all_tags(h) if t in doc.tags)
            who = "Selected " if h == anchor else ""
            name, named = doc.hex_title(h)
            resolved = doc.resolve_template(tpl, h)[0]
            if named:
                resolved = f"{name}  (typed name; placeholder {resolved})"
            rows.append({
                "hex": f"{who}{h[0]}, {h[1]}",
                "tags": tags or "no tags",
                "placeholder": resolved,
            })

    new_icons = screen.icons.take_new()
    out = {
        "problem": problem,
        "pointy": doc.pointy,
        "selected": selected,
        "testName": test_name,
        "testMuted": test_muted,
        "samples": rows,
    }
    if new_icons:
        out["icons"] = new_icons
    return out


def op_save(engine, screen, args):
    """Save the placeholder template to settings (`placeholder`) or this map (undo step)."""
    if not allows(screen.mode, EDIT_LIBRARY):
        raise RequestError(blocked_message(screen.mode, EDIT_LIBRARY))
    doc = engine.doc
    text = str(args.get("template") or "")
    title = bool(args.get("title", True))
    tpl = Template(text, title)
    problem = _problems(doc, tpl)
    if problem:
        raise RequestError(problem)
    value = {"template": tpl.text, "title": tpl.title}
    scope = "map" if args.get("scope") == "map" else "all"
    if scope == "all":
        engine.set_setting("placeholder", value)
        doc.set_global_naming(value)
        if doc.naming is not None:
            doc.set_naming(None, label="Use the default placeholder names")
    else:
        doc.set_naming(value)
    return {"scope": scope, "naming": value}


OPS = {
    "naming.state": op_state,
    "naming.preview": op_preview,
    "naming.save": op_save,
}
