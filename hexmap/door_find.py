"""Find's requests (Stage 14b, built by Gemini): search hexes by text and tags,
as the old screen's Find section and Find bar do (`hexmap/legacy_ui/find_panel.py`,
`overlay_column.FindBar`, `Document.search`).

`OPS` maps each request name to fn(engine, screen, args) and is merged into
`door.OPS`.
"""

MAX_RESULTS = 1000


def _request_error(message):
    from . import door
    raise door.RequestError(message)


def _tags_in_map(doc):
    """[[tag_id, path], ...] of the tags in this map, in tree order."""
    return [[tid, doc.path(tid)] for tid in doc.walk() if doc.is_in_map(tid)]


def op_find_tags(engine, screen, args):
    """Return the map's tag filter choices in tree order."""
    doc = engine.doc
    with doc.on_sheet(screen.sheet):
        return {"tags": _tags_in_map(doc)}


def op_find_search(engine, screen, args):
    """Search hexes on `screen.sheet` by text and tag ids (Document.search).

    Returns all matching coordinates (`hexes`) for map highlighting and dimming,
    plus the first MAX_RESULTS entries (`items`) with name, named flag, and
    coordinates for the results list, along with the current tag list.
    """
    raw_text = args.get("text", "")
    text = "" if raw_text is None else raw_text
    if not isinstance(text, str):
        _request_error("Search text must be text.")
    raw_tags = args.get("tags")
    if raw_tags is None:
        tag_ids = []
    elif isinstance(raw_tags, (list, tuple)):
        tag_ids = [t for t in raw_tags if isinstance(t, str)]
    else:
        _request_error("Tags must be a list of tag ids.")

    screen.find_used = True
    doc = engine.doc
    with doc.on_sheet(screen.sheet):
        matches = [h for h in doc.search(text, tag_ids) if screen.sight.hex(screen.sheet, h)]
        hexes = [[h[0], h[1]] for h in matches]
        items = []
        for h in matches[:MAX_RESULTS]:
            name, named = doc.hex_title(h)
            items.append({"h": [h[0], h[1]], "name": name, "named": bool(named)})
        tags = _tags_in_map(doc)
    return {
        "hexes": hexes,
        "items": items,
        "total": len(matches),
        "max": MAX_RESULTS,
        "tags": tags,
    }


def update_parts(screen, msg, changes):
    """Tell a screen that has searched that what Find looks through changed, so it
    searches again: a name, notes or a field leaves every hex looking as it did, and
    nothing else in the message would say so."""
    if getattr(screen, "find_used", False) and any(
            ch.cells or ch.tags or ch.names or ch.rules or ch.paths for _at, ch in changes):
        msg["find"] = True


OPS = {
    "find.search": op_find_search,
    "find.tags": op_find_tags,
}
