"""Engine requests for tokens, the Token Tool (R), and File > Clear Player Layer... (16.04)."""

import os

from .deps import pillow_available
from .icons import IMAGE, PATTERN, Icon
from .model import EDIT_TOKENS, TagError
from .photos import MAP_PREFIX, import_picture
from . import patterns


def _req(msg):
    from .door import RequestError
    return RequestError(msg)


def _token_entry(doc, screen, tok, icon_table=None):
    """Serialize one token and register its icon in `icon_table` (screen.icons by default)."""
    table = icon_table if icon_table is not None else screen.icons
    ghost = bool(screen.sight.everything and tok.hidden)
    ref = table.ref(tok.icon, doc.pointy, ghost=ghost)
    d = {
        "id": tok.id,
        "q": tok.h[0],
        "r": tok.h[1],
        "ref": ref,
        "owners": [] if tok.everyone else list(tok.owners),
        "everyone": bool(tok.everyone),
    }
    if tok.icon.shape == PATTERN and not tok.icon.fill:
        d["c"] = patterns.mark_color("#303846", tok.icon.side)
    # A token's name is the hover window's to tell (its Name section).
    if screen.sight.hover_section("name", doc):
        d["name"] = tok.name
    if screen.sight.everything:
        d["hidden"] = bool(tok.hidden)
        d["look"] = tok.icon.to_dict()
    return d


def tokens_of(engine, screen):
    """All tokens visible to `screen` on its active (level, scale)."""
    doc = engine.doc_for(screen)
    vdoc = doc.for_sight(screen.sight)
    return [_token_entry(doc, screen, tok) for tok in vdoc.tokens_on_sheet(screen.sheet[:2])]


def tokens_sig(doc, sight, sheet_key):
    """Comparable signature of the tokens visible on `(level, scale)`."""
    if not doc.tokens_on_sheet(sheet_key[:2]):
        return ()
    vdoc = doc.for_sight(sight)
    return (sight.hover_section("name", doc),) + tuple(
        (t.id, t.name, t.h, t.hidden, tuple(t.owners), t.everyone, t.icon.look_key())
        for t in vdoc.tokens_on_sheet(sheet_key[:2])
    )


def _palette_choices(doc, screen):
    out = []
    for pal in doc.all_icon_palettes():
        items = []
        for ic in pal.icons:
            ref = screen.icons.ref(ic, doc.pointy)
            entry = {"id": ic.id, "label": ic.name or ic.label(), "ref": ref, "look": ic.to_dict()}
            if ic.shape == PATTERN and not ic.fill:
                entry["c"] = patterns.mark_color("#303846", ic.side)
            items.append(entry)
        out.append([pal.id, pal.name, items])
    return out


def op_token_window(engine, screen, args):
    """Data for Place token / Edit token dialog: players list, palette icons, and
    current token if editing."""
    doc = engine.doc
    tid = args.get("id")
    tok_data = None
    if tid:
        tok = doc.token(tid)
        if tok is None:
            raise _req("That token isn't on this map.")
        tok_data = {
            "id": tok.id,
            "name": tok.name,
            "owners": list(tok.owners),
            "everyone": bool(tok.everyone),
            "look": tok.icon.to_dict(),
            "ref": screen.icons.ref(tok.icon, doc.pointy),
        }
    palettes = _palette_choices(doc, screen)
    return {
        "players": list(doc.player_view["players"]),
        "palettes": palettes,
        "token": tok_data,
        "icons": screen.icons.take_new(),
        "pillow": pillow_available(),
    }


def op_token_choose_picture(engine, screen, args):
    """Choose a picture file for a token's look (mirroring op_choose_picture)."""
    if not pillow_available():
        return {"needPillow": True}
    path = args.get("path")
    if not path:
        if engine.native is None:
            raise _req("A file is needed.")
        path = engine.native.ask_photo_path()
        if not path:
            return None
    try:
        name, data, transparent = import_picture(path)
        if engine.files is not None:
            engine.files.photo_store.write(name, data)
        else:
            engine.doc.assets[MAP_PREFIX + name] = data
    except (OSError, ValueError) as exc:
        return {"tell": {"title": "Image", "text": f"Could not use this image:\n{exc}"}}
    ic = Icon(
        shape=IMAGE,
        picture=name,
        picture_name=os.path.basename(path),
        picture_transparent=transparent,
        name=os.path.basename(path),
    )
    ref = screen.icons.ref(ic, engine.doc.pointy)
    return {"look": ic.to_dict(), "ref": ref, "icons": screen.icons.take_new()}


def _hex(args):
    try:
        h = args["h"]
        return (int(h[0]), int(h[1]))
    except (KeyError, TypeError, ValueError, IndexError):
        raise _req("A hex coordinate (h) is required.")


def _look(args):
    look = args.get("look")
    if not isinstance(look, dict):
        raise _req("A token look is required.")
    return Icon.from_dict(look)


def op_token_place(engine, screen, args):
    try:
        tid = engine.doc.place_token(
            name=args.get("name"),
            icon=_look(args),
            h=_hex(args),
            owners=args.get("owners") or (),
            everyone=args.get("everyone", True),
            hidden=bool(args.get("hidden", False)),
        )
    except TagError as exc:
        raise _req(str(exc))
    return {"id": tid}


def op_token_edit(engine, screen, args):
    try:
        engine.doc.edit_token(
            args.get("id"),
            name=args.get("name"),
            owners=args.get("owners"),
            everyone=args.get("everyone"),
            icon=_look(args) if "look" in args else None,
            hidden=args.get("hidden") if "hidden" in args else None,
        )
    except TagError as exc:
        raise _req(str(exc))
    return {"ok": True}


def op_token_move(engine, screen, args):
    tid = args.get("id")
    nh = _hex(args)
    if not screen.sight.everything:
        vis_doc = engine.doc_for(screen)
        vtok = vis_doc.for_sight(screen.sight).token(tid)
        if vtok is None or engine.doc.token(tid) is None:
            raise _req("That token isn't here.")
        pname = screen.person.name
        if not vtok.everyone and pname not in vtok.owners:
            raise _req("You can only move tokens you own.")
        if (vtok.level, vtok.scale) != screen.sheet[:2]:
            raise _req("That token isn't on this sheet.")
        with vis_doc.on_sheet(screen.sheet):
            in_view = nh in vis_doc.view_set
        if not in_view or not screen.sight.hex(screen.sheet, nh, vis_doc):
            raise _req("You can't move that token there.")
    try:
        engine.doc.move_token(tid, nh)
    except TagError as exc:
        raise _req(str(exc))
    return {"ok": True}


def op_token_hidden(engine, screen, args):
    try:
        engine.doc.set_token_hidden(args.get("id"), bool(args.get("hidden")))
    except TagError as exc:
        raise _req(str(exc))
    return {"ok": True}


def op_token_delete(engine, screen, args):
    if not engine.doc.delete_token(args.get("id")):
        raise _req("That token isn't on this map.")
    return {"ok": True}


def op_player_layer_clear(engine, screen, args):
    changed = engine.doc.clear_player_layer()
    return {"cleared": bool(changed)}


OPS = {
    "token.window": op_token_window,
    "token.choose_picture": op_token_choose_picture,
    "token.place": op_token_place,
    "token.edit": op_token_edit,
    "token.move": op_token_move,
    "token.hidden": op_token_hidden,
    "token.delete": op_token_delete,
    "player_layer.clear": op_player_layer_clear,
}
