"""Edit > Route Palettes..., New/Edit route style, and Route Tool + / right-click
(15.13; legacy_ui/path_styles.py), run by the engine using hexmap/route_joints.py.
"""

from . import door_tools, route_hits, route_joints
from .door_tools import ToolError as RequestError
from .hexmath import corner_offsets, hex_to_pixel
from .model import EDIT_PATH_STYLES, TagError
from .modes import allows, blocked_message
from .paths import (BETWEEN, CURVED, DASHED, MAX_WIDTH, MIN_WIDTH, SCOPE_GLOBAL, SOLID,
                    STRAIGHT, THROUGH, WAVY, Path, PathStyle, corner_hexes,
                    corner_neighbors, corner_xy, hex_corners)
from .route_hits import KIND_NAMES

LINE_NAMES = {SOLID: "Solid", DASHED: "Dashed", WAVY: "Wavy"}
SHAPE_NAMES = {CURVED: "Gently curved", STRAIGHT: "Straight"}
RADIO_TIPS = {
    SOLID: "An unbroken line",
    DASHED: "A broken line, like a trail",
    WAVY: "A line that waves along the route",
    CURVED: "The route's corners rounded off, like a river",
    STRAIGHT: "Straight from point to point, like a road",
    BETWEEN: "New routes in this style run along the hexes' edges (the toolbar's switch can still change it)",
    THROUGH: "New routes in this style run through the hexes' centers (the toolbar's switch can still change it)",
}

PREVIEW_HEXES = ((0, 1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (0, 2), (1, 2), (2, 2), (3, 1))
PREVIEW_THROUGH = ((0, 1), (1, 1), (2, 0), (3, 0))
PREVIEW_W, PREVIEW_H, PREVIEW_SIZE = 230, 150, 26.0


def look_text(st):
    out = (f"{LINE_NAMES[st.line].lower()}, {SHAPE_NAMES[st.shape].lower()}, "
           f"{round(st.width * 100)}%")
    return out + (", border" if st.border else "")


def _require_paint(screen):
    if not allows(screen.mode, EDIT_PATH_STYLES):
        raise RequestError(blocked_message(screen.mode, EDIT_PATH_STYLES))


def _palette(doc, args):
    pid = args.get("paletteId") or doc.all_route_palettes()[0].id
    pal = doc.route_palette(pid)
    if pal is None:
        raise RequestError("That route palette isn't here.")
    return pal


def _note_for(pal):
    if pal.builtin:
        return ("Built-in route palettes can't be changed. Duplicate this one to make your "
                "own copy.")
    if pal.scope != SCOPE_GLOBAL:
        return ("This route palette came with the map and isn't among yours yet. "
                "'Keep in my route palettes' adds it.")
    return ("Your route palette. It is kept for every map, and maps whose routes use it "
            "carry a copy.")


def _preview_points_corners():
    inside = set(PREVIEW_HEXES)
    corners = {c for h in PREVIEW_HEXES for c in hex_corners(h)
               if sum(x in inside for x in corner_hexes(c)) >= 2}
    def center(h):
        return hex_to_pixel(h[0], h[1], 1.0, False)
    # Build corner sequence along x (pointy passed later in world_points)
    cur = min(corners, key=lambda c: corner_xy(c, center))
    path = [cur]
    while True:
        ahead = [c for c in corner_neighbors(cur) if c in corners and c not in path
                 and corner_xy(c, center)[0] > corner_xy(cur, center)[0]]
        if not ahead:
            return path
        cur = max(ahead, key=lambda c: corner_xy(c, center)[0])
        path.append(cur)


def _preview_corners_for(pointy):
    inside = set(PREVIEW_HEXES)
    corners = {c for h in PREVIEW_HEXES for c in hex_corners(h)
               if sum(x in inside for x in corner_hexes(c)) >= 2}
    def center(h):
        return hex_to_pixel(h[0], h[1], PREVIEW_SIZE, pointy)
    cur = min(corners, key=lambda c: corner_xy(c, center))
    path = [cur]
    while True:
        ahead = [c for c in corner_neighbors(cur) if c in corners and c not in path
                 and corner_xy(c, center)[0] > corner_xy(cur, center)[0]]
        if not ahead:
            return path
        cur = max(ahead, key=lambda c: corner_xy(c, center)[0])
        path.append(cur)


def _clean_style_values(raw, fallback=None):
    base = fallback or PathStyle("_tmp", "Route")
    name = str(raw.get("name") if raw.get("name") is not None else base.name).strip() or "Route"
    color = str(raw.get("color") or base.color).lower()
    width = max(MIN_WIDTH, min(MAX_WIDTH, float(raw.get("width") if raw.get("width") is not None else base.width)))
    line = raw.get("line") if raw.get("line") in LINE_NAMES else base.line
    shape = raw.get("shape") if raw.get("shape") in SHAPE_NAMES else base.shape
    border = bool(raw["border"]) if "border" in raw else bool(base.border)
    border_color = str(raw.get("border_color") or base.border_color).lower()
    placement = raw.get("placement") if raw.get("placement") in KIND_NAMES else base.placement
    tags = [str(t) for t in (raw.get("tags") if "tags" in raw else base.tags)]
    return {
        "name": name, "color": color, "width": round(width, 3), "line": line,
        "shape": shape, "border": border, "border_color": border_color,
        "placement": placement, "tags": tags,
    }


def _style_dict(st, doc):
    return {
        "name": st.name,
        "color": st.color,
        "width": st.width,
        "line": st.line,
        "shape": st.shape,
        "border": bool(st.border),
        "border_color": st.border_color,
        "placement": st.placement,
        "tags": [t for t in st.tags if t in doc.tags],
    }


def preview_data(values, pointy):
    """Render the live PathStyle preview through `hexmap.route_joints` geometry."""
    vals = _clean_style_values(values or {})
    st = PathStyle("ps_preview", vals.pop("name"), **vals)
    size = PREVIEW_SIZE
    corners = corner_offsets(size, pointy)
    centers = [hex_to_pixel(h[0], h[1], size, pointy) for h in PREVIEW_HEXES]
    polys = [[(x + dx, y + dy) for dx, dy in corners] for x, y in centers]
    xs = [x for poly in polys for x, _ in poly]
    ys = [y for poly in polys for _, y in poly]
    ox = (PREVIEW_W - (max(xs) + min(xs))) / 2.0
    oy = (PREVIEW_H - (max(ys) + min(ys))) / 2.0
    pts = list(PREVIEW_THROUGH) if st.placement == THROUGH else _preview_corners_for(pointy)
    path = Path("pv_route", st.placement, pts, st.id)
    topo = route_joints.topology([path], lambda _p: st, pointy)
    units = route_joints.geometry(topo, {path.id: path}, lambda _p: st, size, pointy)
    strokes = []
    for ud in units:
        for sk in ud.strokes:
            strokes.append([
                [round(v, 2) for p in sk.pts for v in (p[0] + ox, p[1] + oy)],
                round(sk.width, 3),
                sk.color,
                list(sk.dash) if sk.dash else None,
                (1 if sk.round0 else 0) | (2 if sk.round1 else 0),
                1 if sk.band else 0,
            ])
    return {
        "w": PREVIEW_W,
        "h": PREVIEW_H,
        "r": size,
        "pointy": pointy,
        "hexes": [[round(x + ox, 2), round(y + oy, 2)] for x, y in centers],
        "strokes": strokes,
    }


def _state(engine, screen, selected_pid=None, selected_sid=None):
    doc = engine.doc
    palettes = doc.all_route_palettes()
    active_pid = door_tools.route_palette_of(engine, screen)
    active_sid = door_tools.path_style_of(engine, screen)
    pid = selected_pid if (selected_pid and doc.route_palette(selected_pid)) else active_pid
    pal = doc.route_palette(pid) or (palettes[0] if palettes else None)
    pid = pal.id if pal else None

    styles = []
    for st in (pal.styles if pal else ()):
        n = doc.path_style_usage(st.id)
        styles.append({
            "id": st.id,
            "name": st.name,
            "color": st.color,
            "look": look_text(st),
            "runs": KIND_NAMES[st.placement],
            "tags": ", ".join(doc.tags[t].name for t in st.tags if t in doc.tags),
            "count": str(n) if n else "",
            "builtin": bool(st.builtin),
        })
    style_ids = [s["id"] for s in styles]
    if selected_sid in style_ids:
        sid = selected_sid
    elif active_sid in style_ids:
        sid = active_sid
    else:
        sid = style_ids[0] if style_ids else None

    return {
        "palettes": [
            {
                "id": p.id,
                "name": p.name,
                "builtin": bool(p.builtin),
                "scope": p.scope,
                "active": p.id == active_pid,
            }
            for p in palettes
        ],
        "selectedPaletteId": pid,
        "selectedStyleId": sid,
        "title": pal.name if pal else "",
        "note": _note_for(pal) if pal else "",
        "builtin": bool(pal.builtin) if pal else True,
        "canKeep": bool(pal and not pal.builtin and pal.scope != SCOPE_GLOBAL),
        "styles": styles,
    }


def _skipped(engine, key):
    got = engine.settings.get("dont_ask")
    return isinstance(got, list) and key in got


def _remember_skip(engine, key):
    got = engine.settings.get("dont_ask")
    skipped = list(got) if isinstance(got, list) else []
    if key not in skipped:
        engine.set_setting("dont_ask", skipped + [key])


def op_open(engine, screen, args):
    _require_paint(screen)
    return _state(engine, screen, args.get("paletteId"), args.get("styleId"))


def op_state(engine, screen, args):
    return _state(engine, screen, args.get("paletteId"), args.get("styleId"))


def op_use(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    door_tools.op_route_palette(engine, screen, {"id": pal.id})
    return _state(engine, screen, pal.id, args.get("styleId"))


def op_new(engine, screen, args):
    _require_paint(screen)
    name = str(args.get("name") or "").strip()
    if not name:
        return _state(engine, screen, args.get("paletteId"), args.get("styleId"))
    try:
        pid = engine.doc.create_route_palette(name)
    except TagError as exc:
        return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, pid, None)


def op_duplicate(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    try:
        pid = engine.doc.duplicate_route_palette(pal.id)
    except TagError as exc:
        return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, pid, None)


def op_rename(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in route palettes can't be changed.")
    name = str(args.get("name") or "").strip()
    if name:
        try:
            engine.doc.rename_route_palette(pal.id, name)
        except TagError as exc:
            return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, pal.id, args.get("styleId"))


def op_delete(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        raise RequestError("Built-in route palettes can't be changed.")
    key = "delete_route_palette"
    if not args.get("confirmed") and not _skipped(engine, key):
        n = engine.doc.route_palette_usage(pal.id)
        what = (f"{'1 route uses' if n == 1 else f'{n} routes use'} its styles; they will be "
                "drawn as River (built in) from then on. " if n else "")
        return {
            "askConfirm": {
                "key": key,
                "title": "Delete route palette",
                "text": f"Delete \u201c{pal.name}\u201d? {what}Undo puts it back.",
                "okLabel": "Delete",
            }
        }
    if args.get("dontAsk"):
        _remember_skip(engine, key)
    try:
        engine.doc.delete_route_palette(pal.id)
    except TagError as exc:
        return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, None, None)


def op_move_palette(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    if pal.builtin:
        return _state(engine, screen, pal.id, args.get("styleId"))
    try:
        engine.doc.move_route_palette(pal.id, int(args.get("delta") or 0))
    except TagError as exc:
        return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, pal.id, args.get("styleId"))


def op_keep(engine, screen, args):
    _require_paint(screen)
    pal = _palette(engine.doc, args)
    try:
        engine.doc.promote_route_palette(pal.id)
    except TagError as exc:
        return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, pal.id, args.get("styleId"))


def op_move_style(engine, screen, args):
    _require_paint(screen)
    sid = args.get("styleId")
    pal = _palette(engine.doc, args)
    if pal.builtin or not sid:
        return _state(engine, screen, pal.id, sid)
    try:
        engine.doc.move_path_style(sid, int(args.get("delta") or 0))
    except TagError as exc:
        return {"tell": {"title": "Route palettes", "text": str(exc)}}
    return _state(engine, screen, pal.id, sid)


def _set_active_palette(engine, screen, pid):
    screen.route_palette = pid
    engine.settings.set("route_palette", pid)
    screen.tools_dirty = True


def _set_active_style(engine, screen, st):
    screen.path_style = st.id
    screen.path_kind = st.placement
    engine.settings.set("path_style", st.id)
    pal = engine.doc.route_palette_of(st.id)
    if pal is not None:
        screen.route_palette = pal.id
        engine.settings.set("route_palette", pal.id)
    screen.tools_dirty = True


def op_start_new_style(engine, screen, args):
    _require_paint(screen)
    doc = engine.doc
    pid = args.get("paletteId") or door_tools.route_palette_of(engine, screen)
    pal = doc.route_palette(pid)
    if pal is None:
        raise RequestError("That route palette isn't here.")
    if pal.builtin and not args.get("copyBuiltin"):
        copy_name = f"{pal.name} (copy)"
        return {
            "askBuiltin": {
                "title": "New route style",
                "text": (f"\u201c{pal.name}\u201d is built in, so it can't change.\n\n"
                         f"Make an editable copy, \u201c{copy_name}\u201d, and add the new style there?"),
            }
        }
    if pal.builtin and args.get("copyBuiltin"):
        copy_name = f"{pal.name} (copy)"
        pid = doc.duplicate_route_palette(pal.id, name=copy_name)
        _set_active_palette(engine, screen, pid)
        pal = doc.route_palette(pid)
    base = doc.path_style(door_tools.path_style_of(engine, screen)) or doc.all_path_styles()[0]
    vals = _style_dict(base, doc)
    vals["name"] = "New style"
    vals["tags"] = []
    return {
        "mode": "new",
        "title": "New route style",
        "paletteId": pal.id,
        "values": vals,
        "preview": preview_data(vals, doc.pointy),
        "meta": {
            "lines": [[k, LINE_NAMES[k], RADIO_TIPS[k]] for k in (SOLID, DASHED, WAVY)],
            "shapes": [[k, SHAPE_NAMES[k], RADIO_TIPS[k]] for k in (CURVED, STRAIGHT)],
            "placements": [[k, KIND_NAMES[k], RADIO_TIPS[k]] for k in (BETWEEN, THROUGH)],
            "minWidth": MIN_WIDTH,
            "maxWidth": MAX_WIDTH,
        },
    }


def op_save_new_style(engine, screen, args):
    _require_paint(screen)
    doc = engine.doc
    pid = args.get("paletteId") or door_tools.route_palette_of(engine, screen)
    pal = doc.route_palette(pid)
    if pal is None or pal.builtin:
        raise RequestError("Pick one of your route palettes first.")
    vals = _clean_style_values(args.get("values") or {})
    vals["tags"] = [t for t in vals["tags"] if t in doc.tags]
    name = vals.pop("name")
    sid = doc.create_path_style(name, pal.id, **vals)
    st = doc.path_style(sid)
    if st is not None:
        _set_active_style(engine, screen, st)
    out = _state(engine, screen, pal.id, sid)
    out["createdStyleId"] = sid
    return out


def op_start_edit_style(engine, screen, args):
    _require_paint(screen)
    doc = engine.doc
    sid = args.get("styleId")
    st = doc.path_style(sid)
    pal = doc.route_palette_of(sid) if st else None
    if st is None or pal is None:
        raise RequestError("That route style isn't here.")
    if pal.builtin:
        name = f"{pal.name} (copy)"
        twin = None
        copy = None
        for mine in doc.route_palettes:
            if mine.name == name:
                found = next((x for x in mine.styles if x.name == st.name), None)
                if found is not None:
                    copy, twin = mine, found
                    break
        key = "path_style_copy"
        if twin is None:
            if not args.get("copyBuiltin") and not _skipped(engine, key):
                return {
                    "askConfirm": {
                        "key": key,
                        "title": "Built-in style",
                        "text": (f"\u201c{st.name}\u201d is in {pal.name}, which is built in and can't "
                                 f"change. Make an editable copy, \u201c{name}\u201d, and edit its "
                                 f"{st.name} there?"),
                        "okLabel": "Make a copy",
                    }
                }
            if args.get("dontAsk"):
                _remember_skip(engine, key)
            pid = doc.duplicate_route_palette(pal.id, name=name)
            copy = doc.route_palette(pid)
            twin = copy.styles[pal.styles.index(st)]
        _set_active_palette(engine, screen, copy.id)
        if door_tools.path_style_of(engine, screen) == sid:
            screen.path_style = twin.id
            screen.path_kind = twin.placement
            engine.settings.set("path_style", twin.id)
            screen.tools_dirty = True
        pal, st, sid = copy, twin, twin.id
    vals = _style_dict(st, doc)
    return {
        "mode": "edit",
        "title": "Edit route style",
        "paletteId": pal.id,
        "styleId": sid,
        "values": vals,
        "preview": preview_data(vals, doc.pointy),
        "meta": {
            "lines": [[k, LINE_NAMES[k], RADIO_TIPS[k]] for k in (SOLID, DASHED, WAVY)],
            "shapes": [[k, SHAPE_NAMES[k], RADIO_TIPS[k]] for k in (CURVED, STRAIGHT)],
            "placements": [[k, KIND_NAMES[k], RADIO_TIPS[k]] for k in (BETWEEN, THROUGH)],
            "minWidth": MIN_WIDTH,
            "maxWidth": MAX_WIDTH,
        },
    }


def op_save_edit_style(engine, screen, args):
    _require_paint(screen)
    doc = engine.doc
    sid = args.get("styleId")
    st = doc.path_style(sid)
    if st is None or st.builtin:
        raise RequestError("That route style can't be edited.")
    vals = _clean_style_values(args.get("values") or {}, st)
    vals["tags"] = [t for t in vals["tags"] if t in doc.tags]
    doc.update_path_style(sid, **vals)
    pal = doc.route_palette_of(sid)
    return _state(engine, screen, pal.id if pal else None, sid)


def op_preview_style(engine, screen, args):
    return preview_data(args.get("values") or {}, engine.doc.pointy)


def op_rename_style(engine, screen, args):
    _require_paint(screen)
    sid = args.get("styleId")
    st = engine.doc.path_style(sid)
    if st is None or st.builtin:
        return _state(engine, screen, args.get("paletteId"), sid)
    name = str(args.get("name") or "").strip()
    if name:
        try:
            engine.doc.rename_path_style(sid, name)
        except TagError as exc:
            return {"tell": {"title": "Route palettes", "text": str(exc)}}
    pal = engine.doc.route_palette_of(sid)
    return _state(engine, screen, pal.id if pal else None, sid)


def op_delete_style(engine, screen, args):
    _require_paint(screen)
    doc = engine.doc
    sid = args.get("styleId")
    st = doc.path_style(sid)
    if st is None or st.builtin:
        return _state(engine, screen, args.get("paletteId"), sid)
    pal = doc.route_palette_of(sid)
    key = "delete_path_style"
    n = doc.path_style_usage(sid)
    if n and not args.get("confirmed") and not _skipped(engine, key):
        what = "1 route uses" if n == 1 else f"{n} routes use"
        return {
            "askConfirm": {
                "key": key,
                "title": "Delete route style",
                "text": (f"{what} \u201c{st.name}\u201d. Delete it? They will be drawn "
                         "as River (built in) from then on, without its tags. Undo puts "
                         "it back."),
                "okLabel": "Delete",
            }
        }
    if args.get("dontAsk"):
        _remember_skip(engine, key)
    doc.delete_path_style(sid)
    return _state(engine, screen, pal.id if pal else None, None)


OPS = {
    "route_palettes.open": op_open,
    "route_palettes.state": op_state,
    "route_palettes.use": op_use,
    "route_palettes.new": op_new,
    "route_palettes.duplicate": op_duplicate,
    "route_palettes.rename": op_rename,
    "route_palettes.delete": op_delete,
    "route_palettes.move_palette": op_move_palette,
    "route_palettes.keep": op_keep,
    "route_palettes.move_style": op_move_style,
    "route_palettes.start_new_style": op_start_new_style,
    "route_palettes.save_new_style": op_save_new_style,
    "route_palettes.start_edit_style": op_start_edit_style,
    "route_palettes.save_edit_style": op_save_edit_style,
    "route_palettes.preview_style": op_preview_style,
    "route_palettes.rename_style": op_rename_style,
    "route_palettes.delete_style": op_delete_style,
}
