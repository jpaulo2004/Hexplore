"""Engine requests for Edit > Players' View... (16.03)."""

from .model import TagError


HIDE_ITEMS = (
    ("routes", "Routes"),
    ("icons", "Icons"),
    ("portals", "Portals"),
    ("image_layers", "Image layers"),
)

HOVER_ITEMS = (
    ("name", "Name"),
    ("terrain", "Terrain"),
    ("tags", "Tags"),
    ("fields", "Fields"),
    ("notes", "Notes"),
    ("routes", "Routes"),
    ("portals", "Portals"),
)


class _Bad(Exception):
    pass


def _req(msg):
    from .door import RequestError
    return RequestError(msg)


def state_of(doc):
    """The current Players' View settings, Levels and Scales for the window."""
    pv = doc.player_view
    open_levels = set(pv["levels"])
    open_scales = set(pv["scales"])
    return {
        "hide": list(pv["hide"]),
        "hover": list(pv["hover"]),
        "levels": [[lv.id, lv.name, lv.id in open_levels] for lv in doc.levels],
        "scales": [[i, doc.scale_of(i).name or f"Scale {i}", i in open_scales]
                   for i in range(doc.top_scale, doc.bottom_scale + 1)],
        "players": list(pv["players"]),
    }


def op_state(engine, screen, args):
    return state_of(engine.doc)


def op_hide(engine, screen, args):
    try:
        engine.doc.set_player_hide(args.get("kind"), bool(args.get("hidden")))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


def op_hover(engine, screen, args):
    try:
        engine.doc.set_player_hover(args.get("section"), bool(args.get("shown")))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


def op_level(engine, screen, args):
    try:
        engine.doc.set_player_level(args.get("level"), bool(args.get("open")))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


def op_scale(engine, screen, args):
    try:
        scale = int(args.get("scale"))
    except (TypeError, ValueError):
        raise _req("A valid Scale is required.")
    try:
        engine.doc.set_player_scale(scale, bool(args.get("open")))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


def op_player_add(engine, screen, args):
    try:
        engine.doc.add_player(args.get("name"))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


def op_player_rename(engine, screen, args):
    try:
        engine.doc.rename_player(args.get("old"), args.get("name"))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


def op_player_remove(engine, screen, args):
    try:
        engine.doc.remove_player(args.get("name"))
    except TagError as exc:
        raise _req(str(exc))
    return state_of(engine.doc)


OPS = {
    "player_view.state": op_state,
    "player_view.hide": op_hide,
    "player_view.hover": op_hover,
    "player_view.level": op_level,
    "player_view.scale": op_scale,
    "player_view.player_add": op_player_add,
    "player_view.player_rename": op_player_rename,
    "player_view.player_remove": op_player_remove,
}
