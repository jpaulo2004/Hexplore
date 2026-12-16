"""The Icons section's Link icon to tag (14.06), worked out and run by the engine, as the
old screen's (legacy_ui/icon_panel.py's menu, icon_palette_dialog.IconTagsDialog and
set_icon_tags, app.link_icon_to_tags): the menu of icons to pick from, the window's
words, and the change, one undo step (two when a built-in icon palette is copied first,
as today).
"""

from .door_tools import ToolError as RequestError, icon_item, stamp_of
from .model import EDIT_ICON_PALETTES, EditBlocked, TagError

TITLE = "Link icon to tag"
TAGS_NOTE = "Every hex with this icon has its tags, and follows when they change."


def _icon(doc, args):
    iid = args.get("icon")
    pal, icon = doc.palette_of_icon(iid), doc.palette_icon(iid)
    if pal is None or icon is None:
        raise RequestError("That icon isn't in its palette.")
    return iid, pal, icon


def _allowed(doc):
    """Link icon to tag changes an icon palette: refused where the mode doesn't allow it,
    before its window opens (app.link_icon_to_tags)."""
    if not doc.allows(EDIT_ICON_PALETTES):
        raise EditBlocked(EDIT_ICON_PALETTES)


def _defs(screen):
    """The shapes of icons the screen hasn't been sent, for the pictures in a reply."""
    return screen.icons.take_new()


def op_menu(engine, screen, args):
    """The menu (IconPanel._fill_menu): the Icon Tool's icon first, then every icon
    palette's icons, each with its picture."""
    doc = engine.doc
    stamp = doc.palette_icon(stamp_of(engine, screen))
    out = {"stamp": None, "palettes": []}
    if stamp is not None:
        item = icon_item(engine, screen, stamp)
        item["label"] = f"The Icon Tool's icon ({stamp.name or stamp.label()})..."
        out["stamp"] = item
    for pal in doc.all_icon_palettes():
        items = []
        for icon in pal.icons:
            item = icon_item(engine, screen, icon)
            tags = " (has tags)" if icon.carried_tags else ""
            item["label"] = f"{icon.name or icon.label()}{tags}..."
            items.append(item)
        out["palettes"].append({"id": pal.id, "name": pal.name, "items": items})
    out["defs"] = _defs(screen)
    return out


def op_window(engine, screen, args):
    """What the window shows (IconTagsDialog): the icon, "Tags ... carries:", the tags it
    carries, and its note."""
    doc = engine.doc
    _allowed(doc)
    iid, pal, icon = _icon(doc, args)
    name = icon.name or icon.label()
    note = TAGS_NOTE
    if pal.builtin:
        note += (f" “{pal.name}” is built in, so OK first makes an editable copy, "
                 f"“{pal.name} (copy)”, and gives its “{name}” these tags.")
    item = icon_item(engine, screen, icon)
    return {"title": TITLE, "head": f"Tags “{name}” ({pal.name}) carries:",
            "tags": [t for t in icon.carried_tags if t in doc.tags], "note": note,
            "item": item, "defs": _defs(screen)}


def _unlinked(doc, look, iid):
    """[(layer, hex, icon id)] of the icons that look like `look` but aren't linked to
    palette icon `iid` (Document.unlinked_icons, for an icon whose copy is still to be
    made)."""
    return [(layer, h, i.id) for layer, h, c in doc.all_layer_cells() for i in c.icons
            if i.link != iid and i.look_key() == look]


def op_link(engine, screen, args):
    """OK (app.link_icon_to_tags, set_icon_tags): the icon carries the tags ticked. A
    built-in icon can't change: its palette is copied first ("Shapes (copy)", reused if
    you have one) and the copy's icon gets them; the Icon Tool moves to it if it held the
    built-in one. When the map has hexes with an icon that looks like it but isn't linked
    to it, the answer is first today's question, {"question": {title, text}}; `link` (yes
    or no) is the answer to it."""
    doc = engine.doc
    _allowed(doc)
    iid, pal, icon = _icon(doc, args)
    tags = [t for t in dict.fromkeys(args.get("tags") or ()) if t in doc.tags]
    copy = same = None
    target = iid
    if pal.builtin:
        if not tags:
            return None   # nothing to give it
        name = f"{pal.name} (copy)"
        copy = next((p for p in doc.icon_palettes if p.name == name), None)
        same = next((i for i in copy.icons if i.look_key() == icon.look_key()), None) \
            if copy is not None else None
        target = same.id if same is not None else None
    old = doc.palette_icon(target).carried_tags if target else icon.carried_tags
    new = [t for t in tags if t not in old]
    link = _unlinked(doc, icon.look_key(), target)
    if link and new and "link" not in args:
        n = len({(layer, h) for layer, h, _i in link})
        names = ", ".join(f"“{doc.tags[t].name}”" for t in new)
        return {"question": {
            "title": "Icon tags",
            "text": f"Also add {names} to the {n} hex{'es' if n != 1 else ''} that already "
                    "have this icon?\n\nYes links them to this icon, so they get all its tags. "
                    "You can undo this."}}
    if pal.builtin:
        if same is None:
            pid = doc.duplicate_icon_palette(pal.id, name=f"{pal.name} (copy)")
            copy = doc.icon_palette(pid)
            same = copy.icons[pal.icons.index(icon)]
        if stamp_of(engine, screen) == iid:   # without picking the Icon Tool
            doc.use_icon_palette(copy.id)
            screen.stamp_icon = same.id
            screen.tools_dirty = True
        pal, target = copy, same.id
        link = _unlinked(doc, icon.look_key(), target)
    try:
        doc.set_palette_icon_tags(pal.id, target, tags, link if args.get("link") else [])
    except TagError as exc:
        return {"tell": {"title": "Icon tags", "text": str(exc)}}
    return {"icon": target}


OPS = {
    "icons.link_menu": op_menu,
    "icons.link_window": op_window,
    "icons.link": op_link,
}
