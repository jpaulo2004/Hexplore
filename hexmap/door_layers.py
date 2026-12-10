"""The left panel's sections (14.03 Layers and Scales, 14.04 Grid and Overlays' Range),
worked out by the engine: what they show (the old screen's legacy_ui/layers_panel.py,
scales_panel.py and app.py's Grid, with their words) and their requests, each one request
and one undo step where it changes the map (Document's own steps, so the modes' refusals
and undo work as today).

`panels_of(engine, screen)` is sent in the snapshot and again in a change when it looks
different ("panels"); `OPS` is merged into door.OPS.
"""

from .door_tools import ToolError as RequestError   # the door answers it as a refusal
from .hexmath import (FREEFORM, HARD_MAX_DIM, MAX_ACROSS, MAX_DIM, MAX_RADIUS, SHAPES,
                      hex_range)
from .looks import parse_hex
from .model import SURFACE, GridSpec, TagError
from .movement import reachable
from .sheets import DEFAULT_ACROSS, FIT_ONE, FIT_SHARED, FITS

# The suggested names of a new Scale, biggest first (scales_panel.SCALE_NAMES).
SCALE_NAMES = ("World", "Continent", "Kingdom", "Region", "Local", "Town", "Street",
               "Building", "Room")
# The Scale window's fits (dialogs.ScaleDialog.FIT_TEXT).
FIT_TEXT = {
    FIT_ONE: "One owner: each small hex is in one big hex",
    FIT_SHARED: "Shared rows: big hexes share their edge rows and are turned 30 degrees "
                "(odd sizes only)",
}
LEVEL_ROW_TIP = ("A Level. Eye: show or hide it (the one you work on always shows). %: drag "
                 "sideways or click to set how strongly it shows. Click the name to work on "
                 "it; double-click to rename it; drag the row to move it.")
IMAGE_ROW_TIP = ("An image layer. Eye: show or hide it. %: drag sideways or click to set "
                 "how strongly it shows. Click the name to place it on the map; drag the "
                 "row to move it among the Levels.")


def _plural(n):
    return f"{n} hex{'es' if n != 1 else ''}"


def _keys(engine, cid):
    return engine.key_name(cid) or ""


# ------------------------------------------------------------------ what they show
def layers_of(engine):
    """The Layers section (LayersPanel.refresh and refresh_stack): the rows, top of the
    stack first, and the words under and over them."""
    doc = engine.doc
    work = doc.sheet.level
    missing = {im.asset for im in doc.images if im.asset not in doc.image_data}
    rows = []
    for kind, obj in doc.layer_rows():
        if kind == "image":
            v = doc.image_view(obj.id)
            rows.append({"id": obj.id, "image": True, "name": obj.name,
                         "note": "picture missing" if obj.asset in missing else "image",
                         "eye": "shown" if v.shown else "hidden", "pct": v.opacity,
                         "ask": f"How strongly the image {obj.name} draws (0 to 100%):"})
            continue
        n = len(doc.layers.get((obj.id, 0), ()))
        v = doc.view_of(obj.id)
        working = obj.id == work
        rows.append({
            "id": obj.id, "image": False, "name": obj.name,
            "note": _plural(n) if n else "empty", "empty": not n, "working": working,
            "eye": "working" if working else ("shown" if v.shown else "hidden"),
            "pct": v.work_opacity if working else v.opacity,
            "ask": (f"How strongly {obj.name} draws over the Levels under it while you work "
                    "on it (0 to 100%):") if working else
                   (f"How strongly {obj.name} shows while you work on another Level "
                    "(0 to 100%):")})
    down, up = _keys(engine, "level.down"), _keys(engine, "level.up")
    keys = f" {down} goes down, {up} up." if down or up else ""
    ghost = _keys(engine, "level.ghost")
    one = len(doc.levels) < 2
    if one:
        stack = ["Add a Level to stack it over or under this one.",
                 "Its eye shows or hides it, and its % says how strongly it draws."]
    else:
        stack = ["The bold Level is the one you work on: it always shows.",
                 "Click an eye to show or hide another Level; drag a % sideways, or click it, "
                 "to set how strongly a Level draws."
                 + (f" {ghost} hides the other Levels or brings them back." if ghost else "")]
    others = {}
    for what, cid in (("routes", "view.other_routes"), ("portal markers", "view.other_portals")):
        k = _keys(engine, cid)
        tip = (f"Show the {what} of the other Levels on this one, as faded as those Levels' "
               f"colors" + (f" ({k})" if k else ""))
        if one:
            tip += ". The map has one Level, so there are none to show."
        others[cid] = tip
    return {
        "rows": rows, "work": work, "surface": SURFACE,
        "hint": ["Levels: sky islands above the Surface, caves below.",
                 f"Each Level has its own hexes on the same grid.{keys} Drag a Level to move it."],
        "stack": stack,
        "images": ["Images sit among the Levels but have no hexes.",
                   "So an image is never the Level you work on. Click one to pick it."]
        if doc.images else ["", ""],
        "others": others,
    }


def scales_of(engine):
    """The Scales section (ScalesPanel.refresh): biggest first."""
    doc = engine.doc
    k = doc.sheet.scale
    many = len(doc.scales) > 1
    rows = []
    for i in range(doc.top_scale, doc.bottom_scale + 1):
        sc = doc.scale_of(i)
        text = sc.name
        if i != doc.top_scale:
            text += f"    {sc.across} across"
            if sc.fit == FIT_SHARED:
                text += ", shared rows"
        if i == 0 and many:
            text += "    (base)"
        rows.append({"scale": i, "text": text, "shown": i == k})
    back = _keys(engine, "scale.up")
    return {
        "rows": rows, "shown": k, "top": doc.top_scale, "bottom": doc.bottom_scale,
        "note": ["Alt+click a hex to see it at the next smaller Scale.",
                 "The base Scale holds the grid. It and the Scales above it are shown whole: "
                 f"click one here. {back + ' or ' if back else ''}A Scale higher in this list "
                 "goes back up. Hexes show their big hex's paint and tags until you give "
                 "them their own."],
        "around": bool(engine.settings.get("show_around")),
    }


def grid_of(engine):
    """The Grid section (14.04): the grid as it is, and Expand maximum with its note."""
    doc = engine.doc
    g = doc.grid
    top = engine.expand_maximum()
    return {
        "shape": g.shape, "pointy": doc.pointy, "columns": g.columns, "rows": g.rows,
        "radius": g.radius, "shapes": list(SHAPES), "maxRadius": MAX_RADIUS,
        "top": max(top, g.columns, g.rows), "expandMax": top, "minExpand": MAX_DIM,
        "hardMax": HARD_MAX_DIM,
        "note": (f"Maps above 100 \u00d7 100 ({top} \u00d7 {top} allowed) can get slow to draw "
                 "and edit.") if top > MAX_DIM else "",
    }


def panels_of(engine, screen):
    return {"layers": layers_of(engine), "scales": scales_of(engine), "grid": grid_of(engine)}


def snapshot_parts(engine, screen, msg):
    msg["panels"] = screen.sent_panels = panels_of(engine, screen)


def update_parts(engine, screen, msg):
    """A change carries the sections again when they look different."""
    got = panels_of(engine, screen)
    if got != getattr(screen, "sent_panels", None):
        screen.sent_panels = msg["panels"] = got


# ------------------------------------------------------------------ the Layers requests
def _row(doc, rid):
    if doc.image_layer(rid) is not None or doc.level(rid) is not None:
        return rid
    raise RequestError("That Level or image isn't on this map.")


def op_eye(engine, screen, args):
    """A row's eye (LayersPanel.toggle_eye): shows or hides a Level or an image."""
    doc = engine.doc
    rid = _row(doc, args.get("id"))
    if doc.image_layer(rid) is not None:
        shown = not doc.image_view(rid).shown
        doc.set_image_view(rid, shown=shown)
        name = doc.image_layer(rid).name
        return {"note": f"{name} shown at {doc.image_view(rid).opacity}%." if shown
                else f"{name} hidden."}
    name = doc.level(rid).name
    if rid == doc.sheet.level:
        return {"note": f"{name} is the Level you work on, so it is always drawn."}
    shown = not doc.view_of(rid).shown
    doc.set_level_view(rid, shown=shown)
    return {"note": f"{name} shown at {doc.view_of(rid).opacity}%." if shown
            else f"{name} hidden."}


def op_opacity(engine, screen, args):
    """A row's %: dragged, or typed (LayersPanel.set_opacity, ask_opacity)."""
    doc = engine.doc
    rid = _row(doc, args.get("id"))
    try:
        value = int(round(float(str(args.get("value")).strip().rstrip("%"))))
    except ValueError:
        raise RequestError("Type a number from 0 to 100.")
    value = max(0, min(100, value))
    if doc.image_layer(rid) is not None:
        doc.set_image_view(rid, opacity=value)
    elif rid == doc.sheet.level:
        doc.set_level_view(rid, work_opacity=value)
    else:
        doc.set_level_view(rid, opacity=value)


def op_suggest(engine, screen, args):
    """The name a new Level gets at first (LayersPanel.add): above the Surface is sky,
    below it caves."""
    doc = engine.doc
    at = doc.level_index(doc.sheet.level) + (1 if args.get("below") else 0)
    base = "Sky" if at <= doc.level_index(SURFACE) else "Underground"
    taken = {lv.name for lv in doc.levels}
    name, n = base, 2
    while name in taken:
        name, n = f"{base} {n}", n + 1
    return {"name": name}


def op_add(engine, screen, args):
    """Add above or Add below: a new Level just above or below the one on screen."""
    doc = engine.doc
    name = str(args.get("name") or "").strip()
    if not name:
        return None
    below = bool(args.get("below"))
    doc.add_level(name, doc.level_index(doc.sheet.level) + (1 if below else 0),
                  above_images=below)


def op_rename(engine, screen, args):
    """Rename...: the image picked, else the Level you work on."""
    doc = engine.doc
    rid = _row(doc, args.get("id"))
    name = str(args.get("name") or "")
    if doc.image_layer(rid) is not None:
        doc.rename_image(rid, name)
    else:
        doc.rename_level(rid, name)


def op_move(engine, screen, args):
    """Move up and Move down: the image picked, else the Level you work on."""
    doc = engine.doc
    doc.move_layer(_row(doc, args.get("id")), -1 if int(args.get("delta", 1)) < 0 else 1)


def op_drop(engine, screen, args):
    """A Level (or image) dragged to another place in the stack (7.12)."""
    doc = engine.doc
    doc.move_layer_to(_row(doc, args.get("id")), int(args.get("index", 0)))


def op_delete(engine, screen, args):
    """Delete: the image picked, else the Level you work on, asking first as today (the
    answer {"ask": {title, text}} until the screen sends `sure`)."""
    doc = engine.doc
    rid = _row(doc, args.get("id"))
    im = doc.image_layer(rid)
    if im is not None:
        if not args.get("sure"):
            return {"ask": {"title": "Delete image",
                            "text": f"Delete the image “{im.name}”? You can undo this."}}
        doc.delete_image(rid)
        return None
    lv = doc.level(rid)
    n = len(doc.layers.get((lv.id, 0), ()))
    if n and not args.get("sure"):
        return {"ask": {"title": "Delete level",
                        "text": f"Delete the Level “{lv.name}” and its {_plural(n)}? "
                                "You can undo this."}}
    try:
        doc.delete_level(rid)
    except TagError as exc:
        raise RequestError(str(exc))


# ------------------------------------------------------------------ the Scales requests
def _scale(doc, args):
    k = int(args.get("scale", doc.sheet.scale))
    if not doc.top_scale <= k <= doc.bottom_scale:
        raise RequestError("That Scale isn't on this map.")
    return k


def op_scale_rename(engine, screen, args):
    doc = engine.doc
    doc.rename_scale(_scale(doc, args), str(args.get("name") or ""))


def _suggest_scale(doc, larger):
    """ScalesPanel._suggest_name: the next name up (or down) the ladder, else Region (or
    Local); never one in use."""
    end = doc.scale_name(doc.top_scale if larger else doc.bottom_scale)
    name = "Region" if larger else "Local"
    if end in SCALE_NAMES:
        i = SCALE_NAMES.index(end) + (-1 if larger else 1)
        name = SCALE_NAMES[i] if 0 <= i < len(SCALE_NAMES) else name
    taken = {sc.name for sc in doc.scales}
    base, n = name, 2
    while name in taken:
        name, n = f"{base} {n}", n + 1
    return name


def _window(title, prompt, name, across, size, fit):
    """What the Scale window shows (dialogs.ScaleDialog)."""
    return {"window": {"title": title, "prompt": prompt, "name": name, "across": across,
                       "size": size, "fit": fit, "max": MAX_ACROSS,
                       "fits": [[f, FIT_TEXT[f]] for f in FITS]}}


def op_scale_size(engine, screen, args):
    """Size...: without `across`, what its window asks (or why it can't); with it, the
    Scale's size and fit (Document.set_across)."""
    doc = engine.doc
    k = _scale(doc, args)
    if k == doc.top_scale:
        return {"tell": {"title": "Scale size", "text": (
            f"{doc.scale_name(k)} is the biggest Scale, so it has no size of its own: each "
            "Scale's size says how many of its hexes fit across one of the Scale above. The "
            "grid is set in the Grid section.")}}
    if args.get("across") is None:
        name, above, sc = doc.scale_name(k), doc.scale_name(k - 1), doc.scale_of(k)
        return _window("Scale size and fit", f"How {name} hexes sit in {above} hexes:", None,
                       sc.across, f"How many {name} hexes fit across one {above} hex (2 to "
                       f"{MAX_ACROSS}).", sc.fit)
    try:
        doc.set_across(k, int(args["across"]), args.get("fit") if args.get("fit") in FITS else FIT_ONE)
    except TagError as exc:
        return {"tell": {"title": "Scale size", "text": str(exc)}}
    return None


def op_scale_add(engine, screen, args):
    """Add larger and Add smaller: without `name`, what the New scale window asks; with
    it, the new Scale (the fit is kept for next time, "scale_fit", 7.21)."""
    doc = engine.doc
    larger = bool(args.get("larger"))
    if args.get("name") is None:
        if larger:
            end = doc.scale_name(doc.top_scale)
            prompt, size = (f"A Scale above {end}, with bigger hexes:",
                            f"How many {end} hexes fit across one hex of the new Scale.")
        else:
            end = doc.scale_name(doc.bottom_scale)
            prompt, size = (f"A Scale below {end}, with smaller hexes:",
                            f"How many hexes of the new Scale fit across one {end} hex.")
        fit = engine.settings.get("scale_fit")
        return _window("New scale", prompt, _suggest_scale(doc, larger), DEFAULT_ACROSS, size,
                       fit if fit in FITS else FIT_ONE)
    name = str(args["name"]).strip()
    fit = args.get("fit") if args.get("fit") in FITS else FIT_ONE
    engine.set_setting("scale_fit", fit)
    got = (name, int(args.get("across", DEFAULT_ACROSS)), fit)
    if larger:
        doc.add_larger_scale(*got)
    else:
        doc.add_scale(*got)
    return None


def op_scale_remove(engine, screen, args):
    """Remove largest and Remove smallest, asking first when it has hexes."""
    doc = engine.doc
    end = "top" if args.get("end") == "top" else "bottom"
    k = doc.bottom_scale if end == "bottom" else doc.top_scale
    if k == 0:
        return {"tell": {"title": "Remove scale",
                         "text": "The base Scale holds the map's grid; it stays."}}
    n = sum(len(cells) for (_lid, s), cells in doc.layers.items() if s == k)
    if n and not args.get("sure"):
        return {"ask": {"title": "Remove scale",
                        "text": f"Remove the {doc.scale_name(k)} Scale and its {_plural(n)} "
                                "on every Level? You can undo this."}}
    try:
        doc.remove_scale(end)
    except TagError as exc:
        return {"tell": {"title": "Remove scale", "text": str(exc)}}
    return None


def op_scale_around(engine, screen, args):
    """Advanced > Show the big hexes around (app.set_show_around): a view setting."""
    engine.set_setting("show_around", bool(args.get("on")))


# ------------------------------------------------------------------ the Grid requests
def _whole(value, default, lo, hi):
    try:
        return max(lo, min(hi, int(str(value).strip())))
    except ValueError:
        return default


def op_grid(engine, screen, args):
    """Shape, Orientation, Columns, Rows or Radius changed (app._apply_grid): the grid
    remade (not an undo step, as today); every screen's selection follows its hexes."""
    doc = engine.doc
    old = doc.grid
    shape = args.get("shape") if args.get("shape") in SHAPES else old.shape
    pointy = bool(args.get("pointy", doc.pointy))
    top = max(engine.expand_maximum(), old.columns, old.rows)
    w = _whole(args.get("columns", old.columns), 16, 1, top)
    h = _whole(args.get("rows", old.rows), 11, 1, top)
    r = _whole(args.get("radius", old.radius), 6, 1 if shape == "Triangle" else 0, MAX_RADIUS)
    if shape == FREEFORM:   # keeps exactly the hexes the grid has now
        cells = old.cells if old.shape == FREEFORM else frozenset(doc.grid_set)
        spec = GridSpec(FREEFORM, pointy, old.columns, old.rows, old.radius, cells=cells)
    else:   # a rectangle that grew left or up keeps its origin when resized
        origin = old.origin if shape == "Rectangle" and old.shape == "Rectangle" else (0, 0)
        spec = GridSpec(shape, pointy, w, h, r, origin=origin)
    if spec == old:
        return None
    remap = doc.set_grid(spec)
    for other in engine.screens.values():
        if remap is not None:
            other.selection.remap(remap)
        other.selection.retain(doc.view_set)
    return None


def op_expand_max(engine, screen, args):
    """Expand maximum (app._on_expand_max): the most columns and rows auto-expand grows
    the map to."""
    engine.set_setting("expand_maximum", _whole(args.get("value"), MAX_DIM, MAX_DIM, HARD_MAX_DIM))


def op_range(engine, screen, args):
    """Overlays on selected hex, Range (legacy_ui/render.draw_selection): the hexes within
    `radius` steps of `h`, or those `radius` movement points reach (By movement)."""
    doc = engine.doc
    h = parse_hex(args["h"])
    radius = _whole(args.get("radius"), 2, 1, 30)
    area = reachable(doc, h, radius) if args.get("movement") else hex_range(h, radius)
    cells = doc.view_set
    return {"hexes": [list(x) for x in area if x != h and x in cells]}


OPS = {
    "grid.set": op_grid,
    "grid.expand_max": op_expand_max,
    "range.reach": op_range,
    "layers.eye": op_eye,
    "layers.opacity": op_opacity,
    "layers.suggest": op_suggest,
    "layers.add": op_add,
    "layers.rename": op_rename,
    "layers.move": op_move,
    "layers.drop": op_drop,
    "layers.delete": op_delete,
    "scales.rename": op_scale_rename,
    "scales.size": op_scale_size,
    "scales.add": op_scale_add,
    "scales.remove": op_scale_remove,
    "scales.around": op_scale_around,
}
