"""Edit > Icon Palettes... (15.12): icon palette manager and icon tag linking helper
(legacy_ui/icon_palette_dialog.py), run by the engine for screen/iconpalettes.js and
screen/icontool.js.
"""

from . import door_tools
from .door_tools import ToolError as RequestError
from .icon_palettes import SCOPE_GLOBAL
from .icons import Icon
from .model import EDIT_ICON_PALETTES, TagError
from .modes import allows, blocked_message
from .tool_words import icon_text

BUILTIN_NOTE = ("Built-in icon palettes can't be changed. Duplicate this one to make your "
                "own copy.")


def set_icon_tags_req(doc, pid, iid, tags, link=None):
    """Give a palette icon `tags`. If adding tags matches unlinked icons on the map and
    `link` is None, return the confirmation prompt dict {"ask": ...}; otherwise apply."""
    icon = doc.palette_icon(iid)
    if icon is None:
        raise RequestError("That icon isn't in its palette.")
    added = [t for t in tags if t not in icon.carried_tags]
    unlinked = doc.unlinked_icons(iid) if added else []
    if unlinked and link is None:
        n = len({(layer, h) for layer, h, _i in unlinked})
        names = ", ".join(f"\u201c{doc.tags[t].name}\u201d" for t in added if t in doc.tags)
        return {
            "ask": {
                "title": "Icon tags",
                "text": (f"Also add {names} to the {n} hex{'es' if n != 1 else ''} that "
                         f"already have this icon?\n\nYes links them to this icon, so they "
                         f"get all its tags. You can undo this."),
            }
        }
    link_list = unlinked if link else []
    try:
        doc.set_palette_icon_tags(pid, iid, tags, link_list)
    except TagError as exc:
        return {"tell": {"title": "Icon tags", "text": str(exc)}}
    return {"ok": True}


def _require_paint(screen):
    if not allows(screen.mode, EDIT_ICON_PALETTES):
        raise RequestError(blocked_message(screen.mode, EDIT_ICON_PALETTES))


def _palette(doc, args):
    pid = args.get("paletteId") or doc.active_icon_palette
    pal = doc.icon_palette(pid)
    if pal is None:
        raise RequestError("That icon palette isn't here.")
    return pal


def _note_for(pal):
    if pal.builtin:
        return BUILTIN_NOTE
    if pal.scope != SCOPE_GLOBAL:
        return ("This icon palette came with the map and isn't in your icon palettes yet. "
                "'Keep in my icon palettes' adds it.")
    return ("Your icon palette. It is saved in your icon palettes and with every map you "
            "use it in. Icons already stamped keep their own look.")


def _state(engine, screen, selected_pid=None, selected_iid=None):
    doc = engine.doc
    palettes = doc.all_icon_palettes()
    pid = selected_pid if (selected_pid and doc.icon_palette(selected_pid)) else doc.active_icon_palette
    pal = doc.icon_palette(pid) or (palettes[0] if palettes else None)
    pid = pal.id if pal else None

    icons = [door_tools.icon_item(engine, screen, ic) for ic in (pal.icons if pal else ())]
    if pal and pal.icon(selected_iid or ""):
        iid = selected_iid
    else:
        iid = pal.icons[0].id if (pal and pal.icons) else None
    sel_icon = pal.icon(iid) if (pal and iid) else None

    return {
        "palettes": [
            {
                "id": p.id,
                "name": p.name,
                "builtin": bool(p.builtin),
                "scope": p.scope,
                "active": p.id == doc.active_icon_palette,
            }
            for p in palettes
        ],
        "selectedPaletteId": pid,
        "selectedIconId": iid,
        "title": pal.name if pal else "",
        "note": _note_for(pal) if pal else "",
        "builtin": bool(pal.builtin) if pal else True,
        "canKeep": bool(pal and not pal.builtin and pal.scope != SCOPE_GLOBAL),
        "icons": icons,
        "iconLabel": icon_text(doc, sel_icon) if sel_icon else "This palette has no icons yet.",
        "iconDefs": screen.icons.take_new(),
    }


def op_open(engine, screen, args):
    _require_paint(screen)
    return _state(engine, screen, args.get("paletteId"), args.get("iconId"))


def op_state(engine, screen, args):
    return _state(engine, screen, args.get("paletteId"), args.get("iconId"))


def op_use(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    before = len(engine._changes)
    engine.doc.use_icon_palette(pal.id)
    for _at, ch in engine._changes[before:]:
        ch.strip_only = True
    return _state(engine, screen, pal.id, args.get("iconId"))


def op_new(engine, screen, args):
    _require_paint(screen)
    name = str(args.get("name") or "").strip()
    if not name:
        return _state(engine, screen, args.get("paletteId"), args.get("iconId"))
    try:
        pid = engine.doc.create_icon_palette(name)
        engine.doc.use_icon_palette(pid)
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pid, None)


def _keep_pictures(engine, pal):
    if engine.files is None:
        return
    for name in pal.photos():
        data = engine.files.photo_store.read(name)
        if data is not None:
            engine.files.photo_store.write(name, data)


def op_duplicate(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    _keep_pictures(engine, pal)
    pid = engine.doc.duplicate_icon_palette(pal.id)
    engine.doc.use_icon_palette(pid)
    return _state(engine, screen, pid, None)


def op_rename(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in icon palettes can't be changed.")
    name = str(args.get("name") or "").strip()
    if name:
        try:
            engine.doc.rename_icon_palette(pal.id, name)
        except TagError as exc:
            return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pal.id, args.get("iconId"))


def op_delete(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in icon palettes can't be changed.")
    try:
        engine.doc.delete_icon_palette(pal.id)
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, None, None)


def op_move_palette(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        return _state(engine, screen, pal.id, args.get("iconId"))
    try:
        engine.doc.move_icon_palette(pal.id, int(args.get("delta") or 0))
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pal.id, args.get("iconId"))


def op_keep(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    _keep_pictures(engine, pal)
    try:
        engine.doc.promote_icon_palette(pal.id)
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pal.id, args.get("iconId"))


def op_remove_icon(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    iid = args.get("iconId")
    if pal.builtin or not iid:
        return _state(engine, screen, pal.id, iid)
    try:
        engine.doc.remove_palette_icon(pal.id, iid)
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pal.id, None)


def op_move_icon(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    iid = args.get("iconId")
    if pal.builtin or not iid:
        return _state(engine, screen, pal.id, iid)
    try:
        engine.doc.move_palette_icon(pal.id, iid, int(args.get("delta") or 0))
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pal.id, iid)


def op_rename_icon(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    iid = args.get("iconId")
    name = str(args.get("name") or "").strip()
    if pal.builtin or not iid or not name:
        return _state(engine, screen, pal.id, iid)
    try:
        engine.doc.update_palette_icon(pal.id, iid, {"name": name}, label="Rename palette icon")
    except TagError as exc:
        return {"tell": {"title": "Icon palette", "text": str(exc)}}
    return _state(engine, screen, pal.id, iid)


def op_new_icon(engine, screen, args):
    """The Icon Tool's + button or Icon Palettes' New icon... (app.new_palette_icon)."""
    _require_paint(screen)
    doc = engine.doc
    pal = _palette(doc, args)
    if pal.builtin and not args.get("copyBuiltin"):
        copy_name = f"{pal.name} (copy)"
        return {
            "askBuiltin": {
                "title": "New icon",
                "text": (f"\u201c{pal.name}\u201d is built in, so it can't change.\n\n"
                         f"Make an editable copy, \u201c{copy_name}\u201d, and add the new icon there?"),
            }
        }
    if pal.builtin and args.get("copyBuiltin"):
        copy_name = f"{pal.name} (copy)"
        pid = doc.duplicate_icon_palette(pal.id, name=copy_name)
        before = len(engine._changes)
        doc.use_icon_palette(pid)
        for _at, ch in engine._changes[before:]:
            ch.strip_only = True
        pal = doc.icon_palette(pid)
    start = doc.palette_icon(door_tools.stamp_of(engine, screen))
    draft = (start.copy() if start is not None else Icon()).placed_copy()
    draft.link = None
    draft.name = ""
    return {"paletteId": pal.id, "draft": draft.to_dict()}


OPS = {
    "icon_palettes.open": op_open,
    "icon_palettes.state": op_state,
    "icon_palettes.use": op_use,
    "icon_palettes.new": op_new,
    "icon_palettes.duplicate": op_duplicate,
    "icon_palettes.rename": op_rename,
    "icon_palettes.delete": op_delete,
    "icon_palettes.move_palette": op_move_palette,
    "icon_palettes.keep": op_keep,
    "icon_palettes.remove_icon": op_remove_icon,
    "icon_palettes.move_icon": op_move_icon,
    "icon_palettes.rename_icon": op_rename_icon,
    "icon_palettes.new_icon": op_new_icon,
}
