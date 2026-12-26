"""File > Export Image... (15.15): options, size math, save-path selection, and off-screen
scene builder (mirroring legacy_ui/export_dialog.py and app.py export_image without
Pillow or tkinter). The browser draws the image with MapView's own layers and posts
its finished bytes back to the authenticated /export endpoint; the engine writes only
to the path just chosen in the system's Save window."""

import math
import os
import tempfile
import uuid

from .export_area import MAX_IMAGE, MIN_HEX, export_area, hex_size_for_width, image_size
from .looks import (AIR_FADE, AROUND_AMOUNT, DEFAULT_LOOK, HOLE, Fills, IconTable,
                    LookBuilder, hex_key, key_parts)
from .modes import SHOWCASE, command_allowed
from .photos import AIR
from .route_joints import geometry as route_geometry, style_lookup
from .sheets import sheet_key

DEFAULTS = {
    "format": "png",
    "quality": 90,
    "area": "whole",
    "levels": "shown",
    "gaps": True,
    "labels": False,
    "icons": True,
    "markers": False,
    "tokens": False,
    "size_by": "hex",
    "hex_px": 30,
    "width_px": 2000,
}
CHOICES = {
    "format": ("png", "jpeg"),
    "area": ("whole", "visible"),
    "levels": ("shown", "this"),
    "size_by": ("hex", "width"),
}
RANGES = {
    "quality": (1, 95),
    "hex_px": (4, 400),
    "width_px": (64, 20000),
}
MAX_UPLOAD_BYTES = 64 * 1024 * 1024
AIR_STRENGTH = 1.0 - AIR_FADE


class ExportError(Exception):
    pass


def export_choices(saved):
    """Saved dialog choices, validated against DEFAULTS / CHOICES / RANGES."""
    out = dict(DEFAULTS)
    if not isinstance(saved, dict):
        return out
    for key, default in DEFAULTS.items():
        v = saved.get(key)
        if key in CHOICES:
            ok = v in CHOICES[key]
        elif key in RANGES:
            ok = (isinstance(v, int) and not isinstance(v, bool)
                  and RANGES[key][0] <= v <= RANGES[key][1])
        else:
            ok = isinstance(v, bool)
        if ok:
            out[key] = v
    return out


def export_hex_size(doc, choices, clip=None):
    if choices["size_by"] == "width":
        return hex_size_for_width(doc, choices["width_px"], clip)
    return choices["hex_px"]


def _clean_clip(raw):
    if not (isinstance(raw, (list, tuple)) and len(raw) == 4):
        return None
    try:
        vals = tuple(float(v) for v in raw)
    except (TypeError, ValueError):
        return None
    if any(not math.isfinite(v) for v in vals):
        return None
    x0, y0, x1, y1 = vals
    if x1 <= x0 or y1 <= y0:
        return None
    return (x0, y0, x1, y1)


def _export_what(doc):
    """First line of the Export dialog (app._export_what)."""
    level = f"{doc.level(doc.sheet.level).name}, " if len(doc.levels) > 1 else ""
    if doc.sheet.scale > 0:
        f = doc.sheet.focus
        around = " and the six around it" if not doc.hide_around else ""
        return (f"Exports {level}{doc.scale_name()}: the "
                f"{doc.scale_name(doc.sheet.scale - 1)} hex ({f[0]}, {f[1]}){around}.")
    return f"Exports {level}the {doc.scale_name()} Scale, whole."


def _default_base_name(engine, doc):
    base = os.path.splitext(engine.display_name.replace(" (imported)", ""))[0]
    where = [doc.level(doc.sheet.level).name] if len(doc.levels) > 1 else []
    if doc.sheet.scale > 0:
        where.append(f"{doc.scale_name()} {doc.sheet.focus[0]},{doc.sheet.focus[1]}")
    elif doc.sheet.scale != doc.top_scale:
        where.append(doc.scale_name())
    if where:
        base += " - " + ", ".join(where)
    return base


class _SingleLevelBuilder(LookBuilder):
    """Working Level alone (Levels: 'This Level only'): Air and Void leave the
    background bare (HOLE) and no other Levels or image layers show."""

    def stack(self):
        return [(self.key[0], 1.0, True)]

    def _look_down(self, _h, _working_index, _own):
        return [[HOLE, 1.0]]

    def paint_layers(self, h, own):
        layers = LookBuilder.paint_layers(self, h, own)
        if own == AIR:
            return [[HOLE, 1.0]]
        return layers

    def air_sees(self, _h, _own):
        return None


def _stroke_list(topo, paths, styles, size, pointy):
    units = []
    for ud in route_geometry(topo, paths, styles, size, pointy, {}):
        if ud.box is None:
            continue
        units.append({
            "b": [round(v, 2) for v in ud.box],
            "s": [[[round(v, 2) for p in st.pts for v in p], round(st.width, 3),
                   st.color, list(st.dash) if st.dash else None,
                   (1 if st.round0 else 0) | (2 if st.round1 else 0),
                   1 if st.band else 0] for st in ud.strokes],
        })
    return {"size": size, "units": units}


def _export_others(doc, sight, key, builder, size, want_routes, want_portals):
    if not (want_routes or want_portals):
        return []
    strengths = {}
    for lid, op, working in builder.stack():
        if not working and op:
            strengths[lid] = op
    for h in doc.view_order:
        if h in doc.view_set:
            lid = builder.air_sees(h, doc.effective_fill(h))
            if lid is not None:
                strengths[lid] = max(strengths.get(lid, 0.0), AIR_STRENGTH)
    out = []
    _level, scale, focus = key_parts(key)
    view = doc.view_set
    styles = style_lookup(doc) if want_routes else None
    for lid, _op, working in builder.stack():
        k = strengths.get(lid)
        if working or not k:
            continue
        entry = {"id": lid, "k": round(k, 4)}
        if want_routes:
            layer = (lid, scale)
            topo = doc.route_topology(doc.pointy, layer)
            paths = {p.id: p for p in doc.sheet_paths(layer)}
            entry["routes"] = _stroke_list(topo, paths, styles, size, doc.pointy)
        if want_portals:
            marks = {}
            with doc.on_sheet(sheet_key(lid, scale, focus)):
                for h, cell in doc.cells.items():
                    if cell.links and h in view and sight.hex(key, h):
                        got = builder.markers(h)
                        if got:
                            marks[hex_key(h)] = got
            entry["markers"] = marks
        out.append(entry)
    return out


def _shading_settings(engine, on):
    if not on:
        return None
    from .shadows import ShadowSettings
    s = engine.settings
    unique = s.get("tree_shading") == "unique"
    return ShadowSettings(s.get("shadow_light"), s.get("shadow_width"),
                          s.get("tree_shadows"), s.get("tree_light") if unique else None,
                          s.get("tree_width") if unique else None)


def _build_scene(engine, screen, choices, shading, other_routes, other_portals,
                 clip, hex_px, width, height, pad, bounds):
    doc = engine.doc
    key = screen.sheet
    fills = Fills()
    icon_table = IconTable()
    colors = engine.colors(screen)
    shown_levels = choices["levels"] == "shown"
    draw_size = max(float(MIN_HEX), float(hex_px))

    with doc.on_sheet(key):
        images = engine.image_entries(screen) if shown_levels else []
        sh = _shading_settings(engine, shading)
        if shown_levels:
            builder = LookBuilder(doc, key, screen.sight, colors, fills, icon_table,
                                  sh, [e["below"] for e in images])
        else:
            builder = _SingleLevelBuilder(doc, key, screen.sight, colors, fills, icon_table, sh, ())
        order = [h for h in doc.view_order if screen.sight.hex(key, h)]
        looks = {}
        for h in order:
            got = builder.look(h)
            if not choices["icons"] and "i" in got:
                del got["i"]
            if not choices["markers"] and "m" in got:
                del got["m"]
            if got != DEFAULT_LOOK:
                looks[hex_key(h)] = got
        others = (_export_others(doc, screen.sight, key, builder, draw_size,
                                 other_routes, other_portals)
                  if shown_levels else [])
        topo = doc.route_topology(doc.pointy)
        paths = {p.id: p for p in doc.sheet_paths()}
        routes = _stroke_list(topo, paths, style_lookup(doc), draw_size, doc.pointy)
        stack = [[lid, op] for lid, op, _w in builder.stack()]
        work_alpha = (1.0 if not shown_levels else
                      next((op for lid, op in stack if lid == key[0]), 1.0))
        pointy = doc.pointy
        coord_mode = engine.settings.get("coord_mode") or "Axial"
        export_tokens = []
        if choices["tokens"]:
            from . import door_tokens
            vdoc = doc.for_sight(screen.sight)
            for tok in vdoc.tokens_on_sheet(key[:2]):
                if not tok.hidden:
                    export_tokens.append(door_tokens._token_entry(doc, screen, tok, icon_table))

    return {
        "sheet": list(key),
        "pointy": pointy,
        "hexes": [list(h) for h in order],
        "colors": {"empty": colors.empty, "bg": colors.bg},
        "looks": looks,
        "fills": fills.table,
        "icons": icon_table.take_new(),
        "images": images,
        "routes": routes,
        "tokens": export_tokens,
        "others": others if (other_routes or other_portals) and shown_levels else [],
        "workAlpha": work_alpha if work_alpha is not None else 1.0,
        "coordMode": coord_mode,
        "hexSize": draw_size,
        "width": width,
        "height": height,
        "pad": pad,
        "bounds": [list(bounds)[:2], list(bounds)[2:]],
        "format": choices["format"],
        "quality": choices["quality"],
        "gaps": choices["gaps"],
        "labels": choices["labels"],
        "transparent": choices["format"] == "png",
    }


def _require_export_allowed(screen):
    if not command_allowed(screen.mode, "export"):
        from .modes import blocked_message
        raise ExportError(blocked_message(screen.mode, SHOWCASE)
                          if screen.mode == SHOWCASE else "Cannot export here.")


def op_open(engine, screen, args):
    _require_export_allowed(screen)
    doc = engine.doc
    clip = _clean_clip(args.get("clip"))
    with doc.on_sheet(screen.sheet):
        what = _export_what(doc)
        _wc, whole_bounds, whole_pad = export_area(doc, None)
        if clip is not None:
            _vc, vis_bounds, vis_pad = export_area(doc, clip)
        else:
            vis_bounds, vis_pad = whole_bounds, whole_pad
    return {
        "title": "Export image",
        "what": what,
        "choices": export_choices(engine.settings.get("export")),
        "shading": bool(engine.settings.get("elevation_shading")),
        "others": [
            bool(engine.settings.get("other_routes")),
            bool(engine.settings.get("other_portals")),
        ],
        "areas": {
            "whole": {"bounds": list(whole_bounds), "pad": whole_pad},
            "visible": {"bounds": list(vis_bounds), "pad": vis_pad},
        },
        "maxImage": MAX_IMAGE,
        "minHex": MIN_HEX,
    }


def op_start(engine, screen, args):
    _require_export_allowed(screen)
    raw = args.get("choices")
    if not isinstance(raw, dict):
        raise ExportError("Invalid export choices.")
    choices = export_choices(raw)
    for k, vals in CHOICES.items():
        if raw.get(k) not in vals:
            raise ExportError("Invalid export choices.")
    for k, (lo, hi) in RANGES.items():
        v = raw.get(k)
        if not (isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi):
            raise ExportError("Invalid export size or quality.")
    shading = bool(args.get("shading"))
    other_routes = bool(args.get("other_routes"))
    other_portals = bool(args.get("other_portals"))

    doc = engine.doc
    clip = _clean_clip(args.get("clip")) if choices["area"] == "visible" else None
    with doc.on_sheet(screen.sheet):
        hex_px = export_hex_size(doc, choices, clip)
        _cells, bounds, pad = export_area(doc, clip)
        w, h = image_size(doc, hex_px, clip)
        if w < 1 or h < 1 or w * h > MAX_IMAGE:
            raise ExportError(f"Export image exceeds the {MAX_IMAGE // 1_000_000} million pixel limit.")
        initial = _default_base_name(engine, doc)

    engine.set_setting("export", choices)
    if engine.native is None:
        raise ExportError("A Save window is needed.")
    start_dir = os.path.dirname(engine.current_path) if engine.current_path else None
    path = engine.native.ask_export_path(initial, choices["format"], start_dir)
    if not path:
        return None
    jpeg = choices["format"] == "jpeg"
    low = path.lower()
    if jpeg and not low.endswith((".jpg", ".jpeg")):
        path += ".jpg"
    elif not jpeg and not low.endswith(".png"):
        path += ".png"

    token = uuid.uuid4().hex
    scene = _build_scene(engine, screen, choices, shading, other_routes, other_portals,
                         clip, hex_px, w, h, pad, bounds)
    engine._pending_exports[token] = {"path": path, "fmt": choices["format"]}
    return {"token": token, "scene": scene}


def op_cancel(engine, _screen, args):
    token = args.get("token")
    if isinstance(token, str):
        engine._pending_exports.pop(token, None)
    return {"ok": True}


def write_export(engine, token, data):
    """Verify the single-use export token and image header, and atomically write to
    the path selected in native.ask_export_path. Never trusts a client-supplied path."""
    rec = engine._pending_exports.pop(token, None)
    if rec is None:
        return False, 404, "Export token missing or expired."
    fmt = rec["fmt"]
    if fmt == "png":
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            return False, 400, "Invalid PNG data."
    elif fmt == "jpeg":
        if not data.startswith(b"\xff\xd8\xff"):
            return False, 400, "Invalid JPEG data."
    else:
        return False, 400, "Unsupported format."

    path = rec["path"]
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".hexplore-export-", dir=folder)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    except OSError as exc:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False, 500, f"Could not write the file: {exc}"
    return True, 200, os.path.basename(path)


OPS = {
    "export.open": op_open,
    "export.start": op_start,
    "export.cancel": op_cancel,
}
