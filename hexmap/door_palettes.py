"""Edit > Palettes... (15.10): palette manager and shared swatch tag helper
(legacy_ui/palette_dialog.py), run by the engine for screen/palettes.js.
"""

import os

from . import deps, describe, door_pillow, patterns, storage
from .door_tools import ToolError as RequestError
from .icons import PATTERN
from .looks import photo_dict
from .model import EDIT_PALETTES, TagError
from .modes import allows, blocked_message
from .palettes import SCOPE_GLOBAL
from .photos import MODE_LABELS, PhotoFill, import_photo, is_special


def set_swatch_tags(doc, pid, sid, tags, link=None):
    """Give a swatch `tags`. If adding tags matches unlinked hexes on the map and `link` is
    None, return the confirmation prompt dict {"ask": ...}; otherwise apply and return."""
    sw = doc.swatches_by_link().get((pid, sid))
    if sw is None:
        raise RequestError("Pick a swatch first.")
    added = [t for t in tags if t not in sw.tags]
    unlinked = doc.unlinked_hexes(pid, sid) if added else []
    if unlinked and link is None:
        n = len(unlinked)
        names = ", ".join(f"“{doc.tags[t].name}”" for t in added if t in doc.tags)
        return {"ask": {
            "title": "Add tag",
            "text": f"Also add {names} to the {n} hex{'es' if n != 1 else ''} already "
                    "painted with this color?\n\nYes links them to this swatch, so they "
                    "get all its tags. You can undo this.",
        }}
    try:
        doc.set_swatch_tags(pid, sid, list(tags), unlinked if link else ())
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return {"done": True}


def _require_paint(screen):
    if not allows(screen.mode, EDIT_PALETTES):
        raise RequestError(blocked_message(screen.mode, EDIT_PALETTES))


def _use_palette_strip_only(engine, doc, pid):
    before = len(engine._changes)
    doc.use_palette(pid)
    for _at, ch in engine._changes[before:]:
        ch.strip_only = True


def _palette(doc, args):
    pid = args.get("paletteId")
    pal = doc.palette(pid)
    if pal is None:
        raise RequestError("Pick a palette first.")
    return pal


def _swatch_item(doc, screen, sw):
    """Chip description matching door.strip_of so swatches.chip draws it identically."""
    if isinstance(sw.fill, PhotoFill):
        kind, fill, color = "photo", photo_dict(sw.fill), sw.fill.avg
        kind_text = f"photo, {MODE_LABELS[sw.fill.mode].lower()}"
    else:
        kind, fill, color = "color", sw.fill, sw.fill
        kind_text = sw.fill
    icons = []
    for icon in describe.swatch_icons(doc, sw):
        ref = screen.icons.ref(icon, True)
        if icon.shape == PATTERN and not icon.fill:
            icons.append([ref, patterns.mark_color(color, icon.side)])
        else:
            icons.append([ref])
    tags_text = ", ".join(doc.tags[t].name for t in sw.tags if t in doc.tags)
    return {
        "id": sw.id,
        "name": sw.name or "",
        "kindText": kind_text,
        "tagsText": tags_text,
        "tags": list(sw.tags),
        "chip": {"id": sw.id, "name": sw.name, "kind": kind, "fill": fill, "icons": icons},
    }


def _state(doc, screen, selected_pid=None, selected_sid=None):
    all_pals = doc.all_palettes()
    ids = [p.id for p in all_pals]
    if selected_pid not in ids:
        selected_pid = doc.active_palette if doc.active_palette in ids else (ids[0] if ids else None)
    pal = doc.palette(selected_pid) if selected_pid else None
    palettes_out = []
    for p in all_pals:
        suffix = "  (built-in)" if p.builtin else ("" if p.scope == SCOPE_GLOBAL
                                                   else "  (this map only)")
        mark = "▸ " if p.id == doc.active_palette else "   "
        palettes_out.append({
            "id": p.id,
            "name": p.name,
            "label": f"{mark}{p.name}{suffix}",
            "builtin": p.builtin,
            "scope": p.scope,
            "active": p.id == doc.active_palette,
        })

    swatches_out = []
    note = ""
    can_keep = False
    if pal is not None:
        if pal.builtin:
            note = "Built-in palettes can't be changed. Duplicate this one to make your own copy."
        elif pal.scope != SCOPE_GLOBAL:
            note = ("This palette came with the map and isn't in your palettes yet. "
                    "'Keep in my palettes' adds it.")
        else:
            note = ("Your palette. It is saved in your palettes and with every map you use it in.")
        can_keep = (not pal.builtin) and (pal.scope != SCOPE_GLOBAL)
        swatches_out = [_swatch_item(doc, screen, sw) for sw in pal.swatches]

    sw_ids = [s["id"] for s in swatches_out]
    if selected_sid not in sw_ids:
        selected_sid = None
    sel_sw = next((s for s in swatches_out if s["id"] == selected_sid), None)
    tag_note = ("Hexes painted with this swatch have these tags, and follow when they change."
                if sel_sw else "Pick a swatch to see its tags.")

    return {
        "palettes": palettes_out,
        "selectedPaletteId": selected_pid,
        "paletteName": pal.name if pal else "",
        "paletteBuiltin": bool(pal and pal.builtin),
        "note": note,
        "canKeep": can_keep,
        "swatches": swatches_out,
        "selectedSwatchId": selected_sid,
        "selectedTags": sel_sw["tags"] if sel_sw else [],
        "tagNote": tag_note,
        "canEditSwatchTags": bool(sel_sw and pal and not pal.builtin),
        "allowModes": ["paint"],
    }


def op_open(engine, screen, args):
    _require_paint(screen)
    return _state(engine.doc, screen, engine.doc.active_palette, None)


def op_state(engine, screen, args):
    return _state(engine.doc, screen, args.get("paletteId"), args.get("swatchId"))


def op_use(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    _use_palette_strip_only(engine, engine.doc, pal.id)
    return _state(engine.doc, screen, pal.id, args.get("swatchId"))


def op_new(engine, screen, args):
    _require_paint(screen)
    name = str(args.get("name") or "").strip() or "My palette"
    doc = engine.doc
    pid = doc.create_palette(name)
    _use_palette_strip_only(engine, doc, pid)
    return _state(doc, screen, pid, None)


def op_duplicate(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    doc = engine.doc
    pid = doc.duplicate_palette(pal.id)
    _use_palette_strip_only(engine, doc, pid)
    return _state(doc, screen, pid, None)


def op_rename(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in palettes can't be changed.")
    name = str(args.get("name") or "").strip()
    if name:
        try:
            engine.doc.rename_palette(pal.id, name)
        except TagError as exc:
            return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(engine.doc, screen, pal.id, args.get("swatchId"))


def op_delete(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in palettes can't be changed.")
    doc = engine.doc
    try:
        doc.delete_palette(pal.id)
        _use_palette_strip_only(engine, doc, doc.active_palette)
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(doc, screen, doc.active_palette, None)


def op_keep(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    doc = engine.doc
    if engine.files is not None:
        for name in pal.photos():
            data = engine.files.photo_store.read(name)
            if data is not None:
                engine.files.photo_store.write(name, data)
    try:
        doc.promote_palette(pal.id)
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(doc, screen, pal.id, args.get("swatchId"))


def op_import(engine, screen, args):
    _require_paint(screen)
    path = args.get("path")
    if not path:
        if engine.native is None:
            raise RequestError("A file is needed.")
        path = engine.native.ask_palette_open_path()
        if not path:
            return None
    try:
        palette, photos = storage.import_palette(path)
    except storage.MapFileError as exc:
        return {"tell": {"title": "Import failed", "text": str(exc)}}
    if engine.files is not None:
        for name, data in photos.items():
            engine.files.photo_store.write(name, data)
    doc = engine.doc
    pid = doc.add_palette(palette)
    _use_palette_strip_only(engine, doc, pid)
    return _state(doc, screen, pid, None)


def op_export(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    path = args.get("path")
    if not path:
        if engine.native is None:
            raise RequestError("A file is needed.")
        path = engine.native.ask_palette_save_path(f"{pal.name}.hexpalette")
        if not path:
            return None
    read_photo = engine.files.photo_store.read if engine.files is not None else (lambda _n: None)
    try:
        storage.export_palette(path, pal, read_photo)
    except storage.MapFileError as exc:
        return {"tell": {"title": "Export failed", "text": str(exc)}}
    return {"exported": True}


def op_add_color(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in palettes can't be changed.")
    color = str(args.get("color") or "").lower().strip()
    if not color:
        return _state(engine.doc, screen, pal.id, args.get("swatchId"))
    try:
        sid = engine.doc.add_swatch(pal.id, color)
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(engine.doc, screen, pal.id, sid)


def op_add_photo(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in palettes can't be changed.")
    if not deps.pillow_available():
        return door_pillow.needed(engine)
    path = args.get("path")
    if not path:
        if engine.native is None:
            raise RequestError("A file is needed.")
        path = engine.native.ask_photo_path()
        if not path:
            return None
    try:
        name, data, avg = import_photo(path)
        if engine.files is not None:
            engine.files.photo_store.write(name, data)
    except (OSError, ValueError) as exc:
        return {"tell": {"title": "Photo", "text": f"Could not use this image:\n{exc}"}}
    swatch_name = os.path.splitext(os.path.basename(path))[0]
    try:
        sid = engine.doc.add_swatch(pal.id, PhotoFill(name, "crop", avg=avg), swatch_name)
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(engine.doc, screen, pal.id, sid)


def op_remove(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    sid = args.get("swatchId")
    if pal.builtin or not sid:
        return _state(engine.doc, screen, pal.id, sid)
    try:
        engine.doc.remove_swatch(pal.id, sid)
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(engine.doc, screen, pal.id, None)


def op_move(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    sid = args.get("swatchId")
    if pal.builtin or not sid:
        return _state(engine.doc, screen, pal.id, sid)
    try:
        engine.doc.move_swatch(pal.id, sid, int(args.get("delta") or 0))
    except TagError as exc:
        return {"tell": {"title": "Palette", "text": str(exc)}}
    return _state(engine.doc, screen, pal.id, sid)


def op_set_tags(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    sid = args.get("swatchId")
    if pal.builtin or not sid:
        return _state(engine.doc, screen, pal.id, sid)
    res = set_swatch_tags(engine.doc, pal.id, sid, args.get("tags") or [],
                          link=args.get("link"))
    if "ask" in res or "tell" in res:
        return res
    return _state(engine.doc, screen, pal.id, sid)


def op_new_swatch(engine, screen, args):
    """The Swatch Tool's + button (app.new_swatch): check Paint mode and built-in palette copy."""
    _require_paint(screen)
    doc = engine.doc
    pal = doc.palette(doc.active_palette)
    if pal is None:
        raise RequestError("That palette isn't here.")
    if pal.builtin and not args.get("copyBuiltin"):
        copy_name = f"{pal.name} (copy)"
        return {
            "askBuiltin": {
                "title": "New swatch",
                "text": (f"\u201c{pal.name}\u201d is built in, so it can't change.\n\n"
                         f"Make an editable copy, \u201c{copy_name}\u201d, and add the new swatch there?"),
            }
        }
    if pal.builtin and args.get("copyBuiltin"):
        copy_name = f"{pal.name} (copy)"
        pid = doc.duplicate_palette(pal.id, name=copy_name)
        before = len(engine._changes)
        doc.use_palette(pid)
        for _at, ch in engine._changes[before:]:
            ch.strip_only = True
        pal = doc.palette(pid)
    fill = screen.fill
    if isinstance(fill, PhotoFill):
        start = fill.to_dict()
    elif is_special(fill) or fill is None:
        start = "#9e9e9e"
    else:
        start = str(fill)
    return {"paletteId": pal.id, "fill": start}


OPS = {
    "palettes.open": op_open,
    "palettes.state": op_state,
    "palettes.new_swatch": op_new_swatch,
    "palettes.use": op_use,
    "palettes.new": op_new,
    "palettes.duplicate": op_duplicate,
    "palettes.rename": op_rename,
    "palettes.delete": op_delete,
    "palettes.keep": op_keep,
    "palettes.import": op_import,
    "palettes.export": op_export,
    "palettes.add_color": op_add_color,
    "palettes.add_photo": op_add_photo,
    "palettes.remove": op_remove,
    "palettes.move": op_move,
    "palettes.set_tags": op_set_tags,
}
