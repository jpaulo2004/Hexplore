"""View > Theme > Edit Themes... (15.05): themes manager and theme editor operations."""

import uuid

from .colors import HOVER, SELECT, normalize_color
from .door_tools import ToolError as RequestError
from .themes import (
    CLASSIC_COLORS,
    DEFAULT_THEME,
    EVERY_BUILTIN_IDS,
    MAIN_ROLES,
    ROLE_KEYS,
    ROLE_NAMES,
    ROLES,
    Theme,
    empty_hex,
)

PREVIEW_PAINT = ["#4caf50", "#7cb342", "#2e7d32", "#8d6e63", "#4fc3f7"]
CONFIRM_KEYS = ("theme_copy", "delete_theme")


def _new_theme_id():
    return "t_" + uuid.uuid4().hex[:12]


def _unique_name(engine, name):
    """`name`, or "name 2", "name 3"..., so no two themes share a name."""
    taken = {t.name for t in engine.all_themes()}
    base, n, out = name, 2, name
    while out in taken:
        out, n = f"{base} {n}", n + 1
    return out


def _find_theme(engine, tid):
    return next((t for t in engine.all_themes() if t.id == tid), None)


def _find_user_theme(engine, tid):
    return next((t for t in engine.files.user_themes if t.id == tid), None)


def _save_user_themes(engine):
    try:
        engine.files.theme_file.save(engine.files.user_themes)
    except OSError as exc:
        raise RequestError(f"Could not save your themes: {exc}") from exc


def _record_skip(engine, key):
    if key not in CONFIRM_KEYS:
        return
    skipped = engine.settings.get("dont_ask")
    skipped = list(skipped) if isinstance(skipped, list) else []
    if key not in skipped:
        engine.set_setting("dont_ask", skipped + [key])


def _clean_given(raw, fallback=None):
    """Normalize color values in `raw` and ensure all five main roles exist."""
    if not isinstance(raw, dict):
        raw = {}
    out = {}
    for k, v in raw.items():
        if k in ROLE_KEYS:
            c = normalize_color(str(v)) if v else None
            if c:
                out[k] = c
    fb = fallback or CLASSIC_COLORS
    for k in MAIN_ROLES:
        out.setdefault(k, fb[k])
    return out


def preview_data(t):
    """Colors, readability warnings and preview palette for `t` (Theme)."""
    c = t.colors()
    lines = [
        f"{ROLE_NAMES[fg]} on {ROLE_NAMES[bg].lower()} is hard to read: "
        f"{ratio:.1f}:1 (at least {need:g}:1 reads easily)."
        for fg, bg, ratio, need in t.readability()
    ]
    return {
        "colors": c,
        "light": t.is_light(),
        "empty": empty_hex(t),
        "warningText": "\n".join(lines),
        "select": SELECT,
        "hover": HOVER,
        "paint": list(PREVIEW_PAINT),
    }


def _theme_entry(engine, t):
    return {
        "id": t.id,
        "name": t.name,
        "light": t.is_light(),
        "builtin": t.builtin,
        "given": dict(t.colors()) if t.builtin else dict(t.given),
        "copyName": _unique_name(engine, f"{t.name} (copy)"),
    }


def op_state(engine, _screen, _args):
    """Every theme, the current id, and the role catalog for Edit Themes."""
    return {
        "currentId": engine.theme().id,
        "themes": [_theme_entry(engine, t) for t in engine.all_themes()],
        "roles": [{"key": k, "name": n, "what": w} for k, n, w in ROLES],
        "mainRoles": list(MAIN_ROLES),
    }


def op_use(engine, _screen, args):
    """Switch to theme `id`."""
    tid = args.get("id")
    if not isinstance(tid, str) or _find_theme(engine, tid) is None:
        raise RequestError("That theme isn't here.")
    engine.set_setting("theme", tid)
    return {"id": tid}


def op_new_draft(engine, _screen, _args):
    """Initial draft for New...: the current theme's five main colors."""
    c = engine.theme().colors()
    given = {k: c[k] for k in MAIN_ROLES}
    tid = _new_theme_id()
    name = _unique_name(engine, "My theme")
    t = Theme(tid, name, given)
    out = preview_data(t)
    out.update({"id": tid, "name": name, "given": given, "isNew": True})
    return out


def op_editor_draft(engine, _screen, args):
    """Initial draft for Edit... on `id` (new id & copyName if built-in)."""
    tid = args.get("id")
    t = _find_theme(engine, tid) if isinstance(tid, str) else None
    if t is None:
        raise RequestError("That theme isn't here.")
    if t.builtin:
        name = _unique_name(engine, f"{t.name} (copy)")
        draft_id = _new_theme_id()
        given = dict(t.colors())
        is_new = True
    else:
        name = t.name
        draft_id = t.id
        given = _clean_given(t.given, t.colors())
        is_new = False
    draft = Theme(draft_id, name, given)
    out = preview_data(draft)
    out.update({"id": draft_id, "name": name, "given": given, "isNew": is_new})
    return out


def op_duplicate(engine, _screen, args):
    """Make an editable copy of theme `id` and save user themes."""
    tid = args.get("id")
    t = _find_theme(engine, tid) if isinstance(tid, str) else None
    if t is None:
        raise RequestError("That theme isn't here.")
    copy = t.copy(_new_theme_id(), _unique_name(engine, f"{t.name} (copy)"))
    copy.given = dict(t.colors()) if t.builtin else dict(t.given)
    engine.files.user_themes.append(copy)
    _save_user_themes(engine)
    return {"id": copy.id, "name": copy.name}


def op_rename(engine, _screen, args):
    """Rename one of the user's themes."""
    tid = args.get("id")
    t = _find_user_theme(engine, tid) if isinstance(tid, str) else None
    if t is None:
        raise RequestError("Only your own themes can be renamed.")
    name = str(args.get("name") or "").strip()
    if not name:
        return {"id": t.id, "name": t.name}
    renamed = Theme(t.id, name, t.given)
    engine.files.user_themes = [
        renamed if u.id == t.id else u for u in engine.files.user_themes
    ]
    _save_user_themes(engine)
    return {"id": t.id, "name": renamed.name}


def op_delete(engine, _screen, args):
    """Delete one of the user's themes (falling back to default if in use)."""
    if args.get("dont_ask"):
        _record_skip(engine, "delete_theme")
    tid = args.get("id")
    t = _find_user_theme(engine, tid) if isinstance(tid, str) else None
    if t is None:
        raise RequestError("Only your own themes can be deleted.")
    engine.files.user_themes = [u for u in engine.files.user_themes if u.id != tid]
    _save_user_themes(engine)
    if engine.settings.get("theme") == tid:
        engine.set_setting("theme", DEFAULT_THEME)
    return {"id": tid}


def op_preview(engine, _screen, args):
    """Compute worked-out colors, readability warnings and preview palette for a draft."""
    given = _clean_given(args.get("given"), engine.theme().colors())
    t = Theme(str(args.get("id") or "preview"), str(args.get("name") or ""), given)
    out = preview_data(t)
    out["given"] = given
    return out


def op_save(engine, _screen, args):
    """Save a new or edited user theme and switch to it."""
    if args.get("dont_ask"):
        _record_skip(engine, "theme_copy")
    tid = args.get("id")
    if not isinstance(tid, str) or not tid or tid in EVERY_BUILTIN_IDS:
        raise RequestError("Give the theme its own id.")
    name = str(args.get("name") or "").strip() or "My theme"
    given = _clean_given(args.get("given"), engine.theme().colors())
    saved = Theme(tid, name, given)
    if _find_user_theme(engine, tid) is not None:
        engine.files.user_themes = [
            saved if u.id == tid else u for u in engine.files.user_themes
        ]
    else:
        engine.files.user_themes.append(saved)
    _save_user_themes(engine)
    engine.set_setting("theme", saved.id)
    return {"id": saved.id, "name": saved.name, "light": saved.is_light()}


OPS = {
    "themes.state": op_state,
    "themes.use": op_use,
    "themes.new_draft": op_new_draft,
    "themes.editor_draft": op_editor_draft,
    "themes.duplicate": op_duplicate,
    "themes.rename": op_rename,
    "themes.delete": op_delete,
    "themes.preview": op_preview,
    "themes.save": op_save,
}
