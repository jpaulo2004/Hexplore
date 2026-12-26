"""The tools' requests (Stage 13): the Icon Tool, Move, the Route Tool, Erase and the
Portal Tool, as the old screen's map_view and its tools do them, run by the engine
through the Document (`Document.begin` and `commit`, so undo, `allows(kind)` and
`EditBlocked` work as they do there). No tkinter here.

A drag is one undo step, the `stroke.*` pattern of 12.16: `stroke.begin` with the
tool ("paint", "stamp" or "erase"), `stroke.hex` for each hex the pointer reaches
(the hexes on the line from the last one too), `stroke.end`. The other tools' gestures
are one request each when they end (a move's drop, a route, a portal).

The screen is sent, besides the hexes' looks: each tool's options row (the icon
strip, the route styles...), worked out here, and the tools' words (`hints`), from
tool_words, the old screen's.
"""

from types import SimpleNamespace

from . import patterns, route_hits
from .hexmath import hex_to_pixel, pixel_to_hex
from .icon_palettes import DEFAULT_STAMP_ICON
from .path_draw import MISSING_STYLE, dash, shaped, widths, world_points
from .paths import BETWEEN, THROUGH
from .route_palettes import DEFAULT_STYLE
from .icons import PATTERN
from .looks import parse_hex
from .colors import ERASE
from .model import (DUPLICATE, EDIT_DETAILS, EDIT_ICONS, EDIT_MOVE, EDIT_PAINT, EDIT_PATHS,
                    ERASE_ICONS, ERASE_ALL, LINK_BOTH, MARKER_DEFAULT, MARKER_SHAPES, MOVE,
                    SWAP, EditBlocked, TagError)
from .paths import segments
from .photos import fill_color, is_special
from .tool_words import (EVERYTHING_ELSE, IDLE_MOVE_TEXT, KEEP_TEXT, KEEP_TIP, KEYS, KEYS_TIP,
                         LEGEND_CHIPS, LEGEND_TIPS, MARKER_DEFAULT_NOTE, MARKER_DEFAULT_TITLE,
                         MARKER_LABEL, MARKER_TIP, MARKER_WORDS, MOVE_NAMES, PORTAL_SAME_HEX,
                         RANDOM_HUES, REFUSED_DROP, ROUTES_ONLY, WAY_NAMES, WAY_TIPS,
                         portal_first_text, portal_made_text,
                         TOOL_HINTS, done_text, erase_mode, icon_text, legend_lit, plan_text,
                         text_on)

CHOOSE_ICON = "Choose an icon in the Icon Tool's strip first."   # map_view's flash


class ToolError(Exception):
    """A request a tool turns down, with the words to show (door.RequestError's twin,
    raised here so this module needn't import door)."""


def _hex(args, name="h"):
    try:
        return parse_hex(args[name])
    except (KeyError, TypeError, ValueError):
        raise ToolError(f"A hex is needed ({name}).")


# ------------------------------------------------------------ the words
def hints(engine):
    """The status bar's hint for each tool (app.tool_hint), the Portal Tool's with the
    Level keys as they are now."""
    keys = " / ".join(k for k in (engine.key_name("level.down"), engine.key_name("level.up")) if k)
    from .tool_words import tool_hint
    return {tool: tool_hint(tool, keys) for tool in TOOL_HINTS}


# ------------------------------------------------------------ the Icon Tool (13.01)
def stamp_of(engine, screen):
    """The palette icon the screen's Icon Tool stamps (app.stamp_icon): the default star
    until one is picked, kept per screen."""
    iid = getattr(screen, "stamp_icon", None)
    return iid if iid is not None else DEFAULT_STAMP_ICON


def icon_strip_of(engine, screen):
    """The Icon Tool's options row (app's icons row, icon_strip.IconStrip): the icon
    palettes to pick from, the one on show, its icons with what each chip shows, and
    the icon stamped. A chip shows the icon at the hex's centre, at most 1.2 times its
    size (icon_strip.draw_icon_thumb); a pattern icon fills a hex of its swatch's color
    ("bg") with its marks in `color`."""
    doc = engine.doc
    pal = doc.icon_palette(doc.active_icon_palette)
    items = [icon_item(engine, screen, icon) for icon in (pal.icons if pal else ())]
    stamp = doc.palette_icon(stamp_of(engine, screen))
    text = (stamp.name or stamp.label()) if stamp is not None else "none"
    if stamp is not None and stamp.keeps_position:
        text += " (keeps its position)"
    return {"palettes": [[p.id, p.name] for p in doc.all_icon_palettes()],
            "active": pal.id if pal else None, "builtin": bool(pal.builtin) if pal else False,
            "items": items, "stamp": stamp_of(engine, screen),
            "stampText": text, "about": ICONS_ABOUT}


# The Icons section's description (icon_panel.IconPanel, 14.06): [text, the longer part].
ICONS_ABOUT = ["Pick icons in the Icon Tool's strip, or drag one onto the map.",
               "Make your own with the strip's + or in Edit > Icon Palettes.... Click or drag "
               "across hexes to stamp; Shift+click removes. An icon dragged from the strip goes "
               "exactly where you drop it. An icon's tags go to every hex with that icon."]


def icon_item(engine, screen, icon):
    """A palette icon as a chip shows it (the strip, Link icon to tag's menu and window):
    at the hex's centre, at most 1.2 times its size (icon_strip.draw_icon_thumb); a
    pattern icon fills a hex of its swatch's color ("bg") with its marks in `color`."""
    doc = engine.doc
    shown = icon.copy()
    shown.x = shown.y = 0.0
    item = {"id": icon.id, "name": icon.name or icon.label(), "text": icon_text(doc, icon),
            "keeps": bool(icon.keeps_position)}
    if icon.shape == PATTERN:
        shown.scale = 1.0
        bg = patterns.swatch_color(icon.pattern)
        item["kind"] = "pattern"
        item["bg"] = bg
        item["color"] = icon.fill or patterns.mark_color(bg, icon.side)
    else:
        shown.scale = min(shown.scale, 1.2)
        item["kind"] = "icon"
    item["ref"] = screen.icons.ref(shown, True)
    return item


def op_icon_palette(engine, screen, args):
    """The Icon Tool's palette picker (app.use_icon_palette): the strip shows that
    palette. Only the strip changes."""
    doc = engine.doc
    if doc.icon_palette(args.get("id")) is None:
        raise ToolError("That icon palette isn't here.")
    doc.use_icon_palette(args["id"])


def op_stamp_icon(engine, screen, args):
    """A click on the strip, or Shift+wheel (app.set_stamp_icon): the icon stamped."""
    iid = args.get("id")
    if engine.doc.palette_icon(iid) is None:
        raise ToolError("That icon isn't in its palette.")
    screen.stamp_icon = iid
    screen.tools_dirty = True


def stamp_hex(engine, screen, h):
    """One hex of an Icon Tool stroke (map_view._stroke_at): the map grows near its
    edge first with auto-expand, then the icon goes on the hex, once per hex per
    stroke. Stamped at the hex's spot for it ("Stamp at the hex center", on until the
    left panel's Icons section comes in Stage 14), or where the press was when the
    stroke says `at` (then on its first hex only)."""
    doc = engine.doc
    stroke = screen.stroke
    if h not in doc.view_set:
        return
    icon = doc.palette_icon(stamp_of(engine, screen))
    if icon is None:
        return
    at = stroke.get("at")
    fixed = at is None or icon.keeps_position
    stamped = stroke.setdefault("stamped", set())
    if h in stamped or (not fixed and stamped):
        return
    stamped.add(h)
    engine.expand_at(screen, h)
    doc.place_icon([h], icon, at=None if fixed else at, label="Stamp icon")


def op_unstamp(engine, screen, args):
    """Shift+click with the Icon Tool (map_view._unstamp): the top icon of the hex goes,
    a copy of the stamped icon first. One undo step."""
    doc = engine.doc
    h = _hex(args)
    if doc.palette_icon(stamp_of(engine, screen)) is None:
        raise ToolError(CHOOSE_ICON)
    cell = doc.cells.get(h)
    if h not in doc.view_set or cell is None or not cell.icons:
        return
    iid = stamp_of(engine, screen)
    same = [i for i in cell.icons if i.link == iid]
    victim = (same or cell.icons)[-1]
    doc.remove_icons([(h, victim.id)], label="Remove icon")


def op_drop_icon(engine, screen, args):
    """An icon dragged from the strip and let go over the map (map_view.drop_icon_at):
    placed where it was let go, `at` in hex radii from hex `h`'s centre; one saved with
    its position goes to its saved spot."""
    doc = engine.doc
    h = _hex(args)
    icon = doc.palette_icon(args.get("id"))
    if icon is None:
        raise ToolError("That icon isn't in its palette.")
    if h not in doc.view_set:
        return None
    at = None
    if not icon.keeps_position:
        try:
            at = (float(args["at"][0]), float(args["at"][1]))
        except (KeyError, TypeError, ValueError, IndexError):
            raise ToolError("Where it goes is needed (at).")
    doc.place_icon([h], icon, at=at, label="Drop icon")
    return None


# ------------------------------------------------------------ Move (13.03)
MOVE_MODES = (MOVE, SWAP, DUPLICATE)


def _mode(args):
    mode = args.get("mode", MOVE)
    if mode not in MOVE_MODES:
        raise ToolError("Unknown drop mode.")
    return mode


def _delta(args):
    try:
        return (int(args["delta"][0]), int(args["delta"][1]))
    except (KeyError, TypeError, ValueError, IndexError):
        raise ToolError("How far is needed (delta).")


def op_move_begin(engine, screen, args):
    """A press with Move (move_tool.MoveGesture): the hex pressed, or the selection it is
    part of. Refused where the mode doesn't allow moving (move_tool.can_start). The
    ghost: each hex and its color (the paint's, the empty hex's for none, Air or Void)."""
    doc = engine.doc
    h = _hex(args)
    if not doc.allows(EDIT_MOVE):
        raise EditBlocked(EDIT_MOVE)
    if h not in doc.view_set:
        raise ToolError("Press on a hex of the map.")
    sel = screen.selection.hexes
    hexes = sorted(sel) if h in sel else [h]
    screen.move = {"hexes": hexes, "start": h}
    fills = []
    for x in hexes:
        fill = doc.effective_fill(x)
        fills.append(None if fill is None or is_special(fill) else fill_color(fill))
    return {"hexes": [list(x) for x in hexes], "fills": fills, "idle": IDLE_MOVE_TEXT}


def _plan(engine, screen, args):
    move = getattr(screen, "move", None)
    if not move:
        raise ToolError("No move is under way.")
    return move, engine.doc.move_plan(move["hexes"], _delta(args), _mode(args))


def op_move_plan(engine, screen, args):
    """The drop as it would be now (MoveGesture._show): the options row's name and line,
    and the ghost's color (None: the theme's accent)."""
    _move, plan = _plan(engine, screen, args)
    name, color = REFUSED_DROP if plan.outside else MOVE_NAMES[plan.mode]
    return {"name": name, "text": plan_text(engine.doc, plan), "color": color,
            "outside": bool(plan.outside), "nothing": not plan.mapping}


def op_move_drop(engine, screen, args):
    """Let go (MoveGesture.drop): the keys held then chose the mode. One undo step; the
    selection goes with the hexes (to the copies, for a duplicate)."""
    doc = engine.doc
    move, plan = _plan(engine, screen, args)
    screen.move = None
    if plan.outside:
        raise ToolError(f"Can't drop here: {plan_text(doc, plan)}.")
    if not plan.mapping:
        return None
    hexes, delta = move["hexes"], _delta(args)
    try:
        doc.move_hexes(hexes, delta, plan.mode)
    except TagError as exc:
        raise ToolError(str(exc))
    sel = screen.selection
    if set(hexes) <= sel.hexes:
        sel.set_many([plan.mapping[h] for h in hexes], anchor=plan.mapping[move["start"]])
    return {"note": done_text(plan)}


def op_move_cancel(engine, screen, args):
    """Esc, or a press that ended without a drop."""
    screen.move = None


# ------------------------------------------------------------ the Route Tool (13.04)
CHIP = 24   # a style chip's height (the strips' slot); 1.5 times as wide (PathStrip)


class RouteView:
    """route_hits' view for a screen: the hex size in the screen's CSS pixels (100%
    display scale), map pixels relative to hex (0, 0)'s centre."""

    def __init__(self, engine, size):
        self.size = float(size)
        self.pointy = engine.doc.pointy
        self.app = SimpleNamespace(doc=engine.doc)
        self.renderer = self.view = self

    def px(self, n):
        return n

    def hex_at(self, x, y):
        return pixel_to_hex(x, y, self.size, self.pointy)

    def center(self, h):
        return hex_to_pixel(h[0], h[1], self.size, self.pointy)

    def path_screen(self, p):
        return world_points(p, self.size, self.pointy)


def _strokes(pts, style, size, ox=0.0, oy=0.0):
    """A line through `pts` in a style, as the screen strokes routes (legacy_ui/render.stroke_path:
    its border, then the line): [[flat, width, color, dash, ends, band]]."""
    pts = shaped(pts, style, size)
    if len(pts) < 2:
        return []
    flat = [round(v, 2) for x, y in pts for v in (x + ox, y + oy)]
    w, border = widths(style, size)
    pattern = dash(style, w)
    out = []
    if border:
        out.append([flat, round(border, 3), style.border_color, list(pattern) if pattern else None,
                    3, 0])
    out.append([flat, round(w, 3), style.color, list(pattern) if pattern else None, 3, 0])
    return out


def path_style_of(engine, screen):
    doc = engine.doc
    sid = getattr(screen, "path_style", None) or engine.settings.get("path_style")
    return sid if doc.path_style(sid) is not None else DEFAULT_STYLE


def route_palette_of(engine, screen):
    doc = engine.doc
    pid = getattr(screen, "route_palette", None) or engine.settings.get("route_palette")
    if doc.route_palette(pid) is None:
        pid = doc.route_palette_of(path_style_of(engine, screen)).id
    return pid


def path_kind_of(engine, screen):
    kind = getattr(screen, "path_kind", None)
    if kind in (BETWEEN, THROUGH):
        return kind
    return engine.doc.path_style(path_style_of(engine, screen)).placement


def route_strip_of(engine, screen):
    """The Route Tool's options row (path_tool.PathBar): the route palettes, the one on
    show and its styles, each with its chip's strokes (PathStrip.draw_item: a short line
    in the style, in chip pixels) and its line for the status bar; the style picked and
    the placement switch."""
    doc = engine.doc
    pal = doc.route_palette(route_palette_of(engine, screen))
    s = CHIP
    w = s * 1.5
    pts = [(s * 0.2, s * 0.68), (w * 0.45, s * 0.32), (w - s * 0.2, s * 0.62)]
    styles = [{"id": st.id, "name": st.name, "builtin": bool(st.builtin),
               "text": route_hits.style_text(doc, st),
               "placement": st.placement, "chip": _strokes(pts, st, s * 0.6)}
              for st in (pal.styles if pal else ())]
    return {"palettes": [[p.id, p.name] for p in doc.all_route_palettes()],
            "active": pal.id if pal else None, "styles": styles,
            "style": path_style_of(engine, screen), "kind": path_kind_of(engine, screen),
            "kinds": [[k, route_hits.KIND_NAMES[k], route_hits.KIND_TIPS[k]]
                      for k in (BETWEEN, THROUGH)]}


def op_route_style(engine, screen, args):
    """A click on a style (app.set_path_style): the next route is drawn in it, Between
    or Through as it says; a style of another palette brings its palette on show.
    Kept in the settings, as the old screen keeps it."""
    doc = engine.doc
    st = doc.path_style(args.get("id"))
    if st is None:
        raise ToolError("That route style isn't here.")
    screen.path_style = st.id
    screen.path_kind = st.placement
    engine.settings.set("path_style", st.id)
    pal = doc.route_palette_of(st.id)
    if pal is not None and pal.id != route_palette_of(engine, screen):
        screen.route_palette = pal.id
        engine.settings.set("route_palette", pal.id)
    screen.tools_dirty = True


def op_route_palette(engine, screen, args):
    """The route palette picker (app.use_route_palette): its style of the same name as
    the one picked (a muted twin's River for River) is picked, else its first."""
    doc = engine.doc
    pal = doc.route_palette(args.get("id"))
    if pal is None:
        raise ToolError("That route palette isn't here.")
    screen.route_palette = pal.id
    engine.settings.set("route_palette", pal.id)
    cur = path_style_of(engine, screen)
    if pal.styles and cur not in {st.id for st in pal.styles}:
        old = doc.path_style(cur)
        same = next((st for st in pal.styles if old is not None and st.name == old.name),
                    pal.styles[0])
        screen.path_style, screen.path_kind = same.id, same.placement
        engine.settings.set("path_style", same.id)
    screen.tools_dirty = True


def op_route_kind(engine, screen, args):
    """The placement switch: Between hexes or Through hexes, for the next route."""
    kind = args.get("kind")
    if kind not in (BETWEEN, THROUGH):
        raise ToolError("Between or Through is needed.")
    screen.path_kind = kind
    screen.tools_dirty = True


def _point(args):
    try:
        return float(args["x"]), float(args["y"])
    except (KeyError, TypeError, ValueError):
        raise ToolError("Where the pointer is is needed (x, y).")


def _size(args):
    try:
        size = float(args["size"])
    except (KeyError, TypeError, ValueError):
        raise ToolError("The hex size is needed.")
    if size <= 0:
        raise ToolError("The hex size is needed.")
    return size


def lit_line(engine, screen, p, size):
    """The lit route's outline (Renderer._lit_line): its line as drawn, joints too, at
    this size in map pixels, and the route's own width; the screen adds two of its
    marks' line widths."""
    from .route_joints import geometry, style_lookup
    doc = engine.doc
    style = doc.path_style(p.style) or MISSING_STYLE
    cache = getattr(screen, "hit_cache", None)
    if cache is None or cache.get("size") != size:
        cache = screen.hit_cache = {"size": size, "units": {}}
    topo = doc.route_topology(doc.pointy)
    paths = {q.id: q for q in doc.sheet_paths()}
    pts = None
    for ud in geometry(topo, paths, style_lookup(doc), size, doc.pointy, cache["units"]):
        if p.id in ud.shapes:
            pts = ud.shapes[p.id]
            break
    if not pts:
        pts = shaped(world_points(p, size, doc.pointy), style, size)
    w, border = widths(style, size)
    return [round(v, 2) for x, y in pts for v in (x, y)], round(max(w, border), 3)


def op_route_at(engine, screen, args):
    """The route under the pointer (path_tool.route_at, 10.08: within a quarter of a hex
    of its line, the nearer where zones overlap), to light up; None when there is none."""
    x, y = _point(args)
    size = _size(args)
    hit = route_hits.route_at(RouteView(engine, size), x, y)
    if hit is None:
        return None
    line, w = lit_line(engine, screen, hit, size)
    return {"id": hit.id, "line": line, "w": w}


def _draft(engine, screen):
    """The route being drawn, as the screen shows it (PathGesture._draw): its line in its
    style, and the last point, which gets a ring in the accent color."""
    d = screen.route_draft
    doc = engine.doc
    view = RouteView(engine, d["size"])
    st = doc.path_style(d["style"]) or MISSING_STYLE
    pts = [route_hits.point_xy(view, d["kind"], p) for p in d["points"]]
    return {"strokes": _strokes(pts, st, d["size"]) if len(pts) >= 2 else [],
            "last": [round(v, 2) for v in pts[-1]] if pts else None, "n": len(pts)}


def op_route_begin(engine, screen, args):
    """A press with the Route Tool (path_tool.PathGesture): on a route's end it extends
    that route, in its kind and style; else the route starts at the hex, or its nearest
    corner, under the pointer. Refused where the mode doesn't allow drawing routes."""
    doc = engine.doc
    if not doc.allows(EDIT_PATHS):
        raise EditBlocked(EDIT_PATHS)
    x, y = _point(args)
    size = _size(args)
    view = RouteView(engine, size)
    kind, style = path_kind_of(engine, screen), path_style_of(engine, screen)
    on_end = route_hits.end_near(view, x, y)
    if on_end is not None:
        p, i = on_end
        kind, style = p.kind, p.style
        points, start = [p.points[i]], (p.id, i)
    else:
        p0 = route_hits.snap(view, x, y, kind)
        points = [p0] if p0 is not None else []
        start = route_hits.end_at(doc, kind, p0) if p0 is not None else None
        if start is not None:
            style = doc.paths[start[0]].style   # extending keeps the route's own style
    screen.route_draft = {"size": size, "kind": kind, "style": style, "points": points,
                          "start": start}
    return _draft(engine, screen)


def op_route_drag(engine, screen, args):
    """The pointer moved while drawing (PathGesture.drag): the points walk to it one step
    at a time; going back over the last point takes it off."""
    d = getattr(screen, "route_draft", None)
    if not d:
        raise ToolError("No route is being drawn.")
    x, y = _point(args)
    view = RouteView(engine, d["size"])
    p = route_hits.snap(view, x, y, d["kind"])
    if p is None:
        return _draft(engine, screen)
    pts = d["points"]
    if not pts:
        d["points"] = [p]
        d["start"] = route_hits.end_at(engine.doc, d["kind"], p)
        return _draft(engine, screen)
    if p != pts[-1]:
        for q in route_hits.route(view, d["kind"], pts[-1], p):
            if len(pts) >= 2 and q == pts[-2]:
                pts.pop()
            elif q != pts[-1]:
                pts.append(q)
    return _draft(engine, screen)


def op_route_end(engine, screen, args):
    """Let go (PathGesture.drop): the route is drawn, one undo step; ending on another
    route's end joins them. The status bar names it."""
    doc = engine.doc
    d = getattr(screen, "route_draft", None)
    screen.route_draft = None
    if not d or len(d["points"]) < 2:
        return None
    start = d["start"]
    end = route_hits.end_at(doc, d["kind"], d["points"][-1], skip=start[0] if start else None)
    pid = doc.draw_path(d["kind"], d["points"], d["style"], start, end)
    if pid is None:
        return None
    return {"note": f"{doc.next_undo().label}: {doc.path_label(doc.paths[pid])}", "ms": 2500,
            "id": pid}


def op_route_cancel(engine, screen, args):
    """Esc while drawing: the route is let go."""
    screen.route_draft = None


def op_route_menu(engine, screen, args):
    """Right-click a route (path_tool.path_menu): its name, Rename... and Change style
    with a submenu per route palette, the route's style ticked."""
    doc = engine.doc
    if "id" in args:
        p = doc.paths.get(args.get("id"))
    else:
        x, y = _point(args)
        p = route_hits.route_at(RouteView(engine, _size(args)), x, y)
    if p is None:
        return None
    return {"id": p.id, "label": doc.path_label(p), "name": p.name, "style": p.style,
            "hidden": bool(p.hidden), "allowed": doc.allows(EDIT_PATHS),
            "palettes": [[pal.id, pal.name, [[st.id, st.name] for st in pal.styles]]
                         for pal in doc.all_route_palettes()]}


def op_route_rename(engine, screen, args):
    """Rename... (app.rename_path): an empty name takes it off."""
    doc = engine.doc
    if args.get("id") not in doc.paths:
        raise ToolError("That route isn't here.")
    name = args.get("name")
    if not isinstance(name, str):
        raise ToolError("A name is needed.")
    doc.rename_path(args["id"], name)


def op_route_restyle(engine, screen, args):
    """Change style: the route in another style, one undo step."""
    doc = engine.doc
    if args.get("id") not in doc.paths or doc.path_style(args.get("style")) is None:
        raise ToolError("That route or style isn't here.")
    doc.restyle_path(args["id"], args["style"])


def op_route_hidden(engine, screen, args):
    """Hide or show a single route for players (16.03)."""
    doc = engine.doc
    if args.get("id") not in doc.paths:
        raise ToolError("That route isn't here.")
    doc.set_path_hidden(args["id"], bool(args.get("hidden")))


# ------------------------------------------------------------ strokes
# ------------------------------------------------------------ Erase (13.05)
def keep_inherited(engine):
    """Erase's "Make inherited icons permanent?" (11.16): the setting the old screen keeps."""
    return bool(engine.settings.get("keep_inherited_icons"))


def _keys(args):
    """The modifier keys held: (Ctrl or Cmd, Alt or Option, Shift)."""
    keys = args.get("keys") or {}
    if not isinstance(keys, dict):
        raise ToolError("The keys held are needed (keys).")
    return bool(keys.get("ctrl")), bool(keys.get("alt")), bool(keys.get("shift"))


def erase_row_of(engine):
    """Erase's options row for the new screen (erase_legend.EraseLegend, 13.05): the four
    chips with their tooltips, the keys line, the box, and what each of the eight key
    combinations does (the lit chips, the undo label, the hover outline: none with Alt
    alone, where the route under the pointer lights instead), so the row and the outline
    follow the keys at once as they go down and up."""
    keep = keep_inherited(engine)
    modes = {}
    for ctrl in (False, True):
        for alt in (False, True):
            for shift in (False, True):
                parts, label, color = erase_mode(ctrl, alt, shift, keep)
                routes = parts == ROUTES_ONLY
                modes[f"{int(ctrl)}{int(alt)}{int(shift)}"] = {
                    "lit": legend_lit(parts), "label": label, "color": color,
                    "ink": text_on(color),
                    "outline": None if routes else color, "routes": routes,
                    "icons": ERASE_ICONS in parts or ERASE_ALL in parts}
    return {"chips": [[name, LEGEND_TIPS[name]] for name in LEGEND_CHIPS],
            "iconsTip": LEGEND_TIPS["Icons+"], "everything": EVERYTHING_ELSE,
            "keys": KEYS, "keysTip": KEYS_TIP, "keep": keep, "keepText": KEEP_TEXT,
            "keepTip": KEEP_TIP, "erase": ERASE, "modes": modes}


def op_erase_keep(engine, screen, args):
    """The box ticked or unticked (EraseLegend._on_keep): remembered."""
    engine.settings.set("keep_inherited_icons", bool(args.get("on")))
    engine.settings.save()
    for s in engine.screens.values():
        s.tools_dirty = True


def erase_hex(engine, screen, h):
    """One hex of an Erase stroke (map_view._stroke_at): what the keys held at the press
    take (Document.erase). Erase never grows the map."""
    doc = engine.doc
    if h in doc.view_set:
        doc.erase(h, screen.stroke["erase"])


# Erase with Alt alone (path_tool.RouteEraseGesture, 10.09): routes only; hexes stay.
DRAG_SLOP = 4   # px, as the old gesture's


def _section_strokes(engine, view, steps):
    """The marked sections' lines, in the erase color over the routes (_draw): one stroke
    per step, as wide as twice the route's reach, never under 3 px."""
    doc = engine.doc
    out = []
    for p in doc.sheet_paths():
        pts = view.path_screen(p)
        st = doc.path_style(p.style) or MISSING_STYLE
        w = max(3.0, 2 * route_hits.route_reach(st, view.size))
        for step, a, b in zip(segments(p.kind, p.points), pts, pts[1:]):
            if step in steps:
                out.append([[round(a[0], 2), round(a[1], 2), round(b[0], 2), round(b[1], 2)],
                            round(w, 2), ERASE, None, 3, 0])
    return out


def op_route_erase_begin(engine, screen, args):
    """A press with Erase and Alt alone: where the mode allows routes to be drawn
    (path_tool.can_draw), the gesture starts; nothing changes until it ends."""
    if not engine.doc.allows(EDIT_PATHS):
        raise EditBlocked(EDIT_PATHS)
    x, y = _point(args)
    screen.route_erase = {"view": RouteView(engine, _size(args)), "start": (x, y),
                          "last": (x, y), "dragging": False, "steps": set(), "sent": -1}


def op_route_erase_drag(engine, screen, args):
    """The pointer moved (RouteEraseGesture.drag): past the slop it is a drag, and every
    section within the click zone of the track is marked (every few pixels along it, so a
    fast drag misses nothing). Gives the marked sections' lines when they changed."""
    g = getattr(screen, "route_erase", None)
    if g is None:
        return None
    view = g["view"]
    x, y = _point(args)
    if not g["dragging"]:
        sx, sy = g["start"]
        if ((x - sx) ** 2 + (y - sy) ** 2) ** 0.5 < DRAG_SLOP:
            return None
        g["dragging"] = True
        g["steps"] |= route_hits.sections_near(view, sx, sy)
    lx, ly = g["last"]
    n = max(1, int(((x - lx) ** 2 + (y - ly) ** 2) ** 0.5 / 4))
    for i in range(1, n + 1):
        g["steps"] |= route_hits.sections_near(view, lx + (x - lx) * i / n, ly + (y - ly) * i / n)
    g["last"] = (x, y)
    if len(g["steps"]) == g["sent"]:
        return {"dragging": True}
    g["sent"] = len(g["steps"])
    return {"dragging": True, "strokes": _section_strokes(engine, view, g["steps"])}


def op_route_erase_end(engine, screen, args):
    """Let go (RouteEraseGesture.drop): a drag takes the marked sections off ("Erase route
    sections", splitting a route where a middle part goes); a click deletes the route
    under the pointer whole. One undo step. The status bar says which."""
    g = getattr(screen, "route_erase", None)
    screen.route_erase = None
    if g is None:
        return None
    doc = engine.doc
    if g["dragging"]:
        if g["steps"] and doc.cut_paths(g["steps"]):
            return {"note": "Erase route sections", "ms": 2000}
        return None
    p = route_hits.route_at(g["view"], *g["start"])
    if p is None:
        return {"note": "No route under the pointer", "ms": 2500}
    label = doc.path_label(p)
    if doc.delete_path(p.id):
        return {"note": f"Delete route: {label}", "ms": 2500}
    return None


def op_route_erase_cancel(engine, screen, args):
    """Esc during the gesture: nothing goes."""
    screen.route_erase = None


# ------------------------------------------------------------ the Portal Tool (13.06)
def one_way_of(engine):
    """The next portal goes one way (link_one_way, remembered as the old screen does)."""
    return bool(engine.settings.get("link_one_way"))


def marker_of(engine):
    """The marker new portals get (Document.link_marker, from the settings): shape,
    color, random."""
    d = engine.doc.link_marker
    return {"shape": d.get("shape") if d.get("shape") in MARKER_SHAPES else MARKER_DEFAULT["shape"],
            "color": d.get("color") or MARKER_DEFAULT["color"],
            "random": bool(d.get("random", True))}


def marker_ref(screen, shape, color, way=LINK_BOTH, scale=1.4):
    """A marker as an icon the screen draws (marks.marker_icon), by its look's id."""
    from .marks import marker_icon
    return screen.icons.ref(marker_icon(shape, color, way, scale=scale), True)


def portal_start_of(engine, screen):
    """The first hex clicked, as the screen marks it (LinkPicker.draw): its hex, whether
    it is on another Level than the one on show (then dashed, with "from <Level>"), and
    whether it is at this Scale at all (else nothing is drawn)."""
    s = screen.link_start
    if s is None:
        return None
    (lid, scale), h = s
    sheet = screen.sheet or engine.doc.sheet.key
    lv = engine.doc.level(lid)
    return {"h": list(h), "other": lid != sheet[0], "show": scale == sheet[1],
            "from": f"from {lv.name if lv else '?'}"}


def portal_row_of(engine, screen):
    """The Portal Tool's options row (LinkBar): Two-way / One-way, the marker chip (one
    marker, or three in RANDOM_HUES for random hues), the first hex if one is marked,
    and the marker window's words and shapes."""
    from .icons import SHAPES
    m = marker_of(engine)
    colors = RANDOM_HUES if m["random"] else (m["color"],)
    labels = dict(SHAPES)
    return {"ways": [[text, one, WAY_TIPS[one]] for text, one in WAY_NAMES],
            "oneWay": one_way_of(engine), "markerLabel": MARKER_LABEL, "markerTip": MARKER_TIP,
            "marker": m, "chip": [marker_ref(screen, m["shape"], c) for c in colors],
            "start": portal_start_of(engine, screen),
            "window": {"title": MARKER_DEFAULT_TITLE, "note": MARKER_DEFAULT_NOTE,
                       "words": MARKER_WORDS,
                       "shapes": [[k, labels.get(k, k)] for k in MARKER_SHAPES]}}


def op_link_way(engine, screen, args):
    """Two-way or One-way (app.on_link_way): kept for next time."""
    engine.settings.set("link_one_way", bool(args.get("one_way")))
    engine.settings.save()
    for s in engine.screens.values():
        s.tools_dirty = True


def op_portal_click(engine, screen, args):
    """A click with the Portal Tool (LinkPicker.click): the first marks the hex; the
    second, on this Level or another, makes the portal (one undo step) or says why not.
    Gives the status bar's words."""
    from .describe import link_text
    doc = engine.doc
    if not doc.allows(EDIT_DETAILS):
        raise EditBlocked(EDIT_DETAILS)
    h = _hex(args)
    if h not in doc.view_set:
        return None
    here = (doc.sheet.layer, h)
    screen.tools_dirty = True
    if screen.link_start is None:
        screen.link_start = here
        down, up = engine.key_name("level.down"), engine.key_name("level.up")
        return {"note": portal_first_text(link_text(doc, here), down, up), "ms": 8000}
    if here == screen.link_start:
        return {"note": PORTAL_SAME_HEX, "ms": 4500}
    a, b = screen.link_start, here
    one_way = one_way_of(engine)
    try:
        made = doc.add_link(a, b, one_way=one_way)
    except TagError as exc:   # another Scale, or the first hex's Level went
        if doc.level(a[0][0]) is None:
            screen.link_start = None
        return {"note": f"{exc} Esc cancels.", "ms": 4500}
    screen.link_start = None
    return {"note": portal_made_text(link_text(doc, a), link_text(doc, b), made, one_way),
            "ms": 4500, "made": bool(made)}


def op_portal_cancel(engine, screen, args):
    """Esc, or another tool: the first hex is forgotten."""
    if screen.link_start is not None:
        screen.link_start = None
        screen.tools_dirty = True


def _marker_args(args):
    shape = args.get("shape")
    if shape not in MARKER_SHAPES:
        raise ToolError("That marker shape isn't here.")
    from .colors import normalize_color
    color = normalize_color(args.get("color") or "")
    if color is None:
        raise ToolError("A marker color is needed (#rrggbb).")
    return shape, color


def op_marker_look(engine, screen, args):
    """The marker window's preview (MarkerDialog._draw): a marker as an icon, its look
    with it so the window can draw it at once."""
    shape, color = _marker_args(args)
    way = args.get("way") if args.get("way") in ("both", "out", "in") else LINK_BOTH
    ref = marker_ref(screen, shape, color, way, scale=1.2)
    from .looks import icon_def
    from .marks import marker_icon
    return {"id": ref, "def": icon_def(marker_icon(shape, color, way, scale=1.2), True)}


def op_link_marker(engine, screen, args):
    """The marker window's OK for the marker new portals get (app.choose_default_marker):
    kept in the settings, so it applies to every map on this computer."""
    shape, color = _marker_args(args)
    got = {"shape": shape, "color": color, "random": bool(args.get("random"))}
    engine.doc.link_marker = dict(got)
    engine.settings.set("link_marker", dict(got))
    engine.settings.save()
    for s in engine.screens.values():
        s.tools_dirty = True


# ------------------------------------------------------------ the preview card (13.07)
def op_card_swatch(engine, screen, args):
    """A swatch's preview card (describe.swatch_card): its title and folds' lines; the
    screen draws its hex from the strip's item."""
    from . import describe
    from .palettes import SPECIAL_SWATCHES
    doc = engine.doc
    special = args.get("special")
    if special is not None:
        sw = next((s for s in SPECIAL_SWATCHES if s.fill == special), None)
        if sw is None:
            raise ToolError("That swatch isn't here.")
        return describe.swatch_card(doc, None, sw)
    pal = doc.palette(args.get("palette"))
    sw = next((s for s in pal.swatches if s.id == args.get("swatch")), None) if pal else None
    if sw is None:
        raise ToolError("That swatch isn't in its palette.")
    return describe.swatch_card(doc, pal.id, sw)


# The route style card's picture (13.08): five hexes zigzagging across two rows, the
# route through them (so a curved or wavy style shows its shape).
CARD_ROUTE_W, CARD_ROUTE_H, CARD_ROUTE_R, CARD_ROUTE_N = 280, 150, 40, 5


def op_card_icon(engine, screen, args):
    """A palette icon's preview card (describe.icon_card); the screen draws the icon on
    its hex from the strip's item."""
    from . import describe
    icon = engine.doc.palette_icon(args.get("id"))
    if icon is None:
        raise ToolError("That icon isn't in its palette.")
    return describe.icon_card(engine.doc, icon)


def op_card_route(engine, screen, args):
    """A route style's preview card (describe.route_card), with its picture: a stretch of
    the route in its style (its shape, border, wave and dashes, as the map draws a route)
    through five hexes zigzagging across two rows, in the picture's pixels."""
    from . import describe
    from .hexmath import SQRT3
    style = engine.doc.path_style(args.get("id"))
    if style is None:
        raise ToolError("That route style isn't here.")
    card = describe.route_card(engine.doc, style)
    r, w, h, n = CARD_ROUTE_R, CARD_ROUTE_W, CARD_ROUTE_H, CARD_ROUTE_N
    half = SQRT3 * r / 2   # neighbors down-right and up-right are this far across
    x0 = w / 2 - half * (n - 1) / 2
    y0 = h / 2 - 0.75 * r
    hexes = [[round(x0 + i * half, 2), round(y0 + (i % 2) * 1.5 * r, 2)] for i in range(n)]
    (ax, ay), (bx, by) = hexes[0], hexes[1]
    (cx, cy), (dx, dy) = hexes[-2], hexes[-1]
    pts = ([(ax - (bx - ax) * 0.5, ay - (by - ay) * 0.5)] + [tuple(c) for c in hexes]
           + [(dx + (dx - cx) * 0.5, dy + (dy - cy) * 0.5)])
    card["picture"] = {"w": w, "h": h, "r": r, "hexes": hexes, "strokes": _strokes(pts, style, r)}
    return card


STROKES = {
    # tool: (undo label, edit kind, one hex); Erase's label is its mode's
    "stamp": ("Stamp icon", EDIT_ICONS, stamp_hex),
    "erase": ("Erase", EDIT_PAINT, erase_hex),
}


def stroke_setup(engine, screen, tool, args):
    """Before a stroke with `tool` opens: its undo label and edit kind, and what the
    stroke keeps ({"at": ...}); ToolError when it can't start (no icon to stamp)."""
    if tool not in STROKES:
        raise ToolError("Unknown tool.")
    label, kind, _one = STROKES[tool]
    extra = {}
    if tool == "erase":
        # The keys held at the press decide what the whole stroke erases.
        parts, label, _color = erase_mode(*_keys(args), keep_inherited(engine))
        if parts == ROUTES_ONLY:
            raise ToolError("With Alt alone, Erase takes routes (route.erase.begin).")
        extra["erase"] = parts
    if tool == "stamp":
        if engine.doc.palette_icon(stamp_of(engine, screen)) is None:
            raise ToolError(CHOOSE_ICON)
        at = args.get("at")
        if at is not None:
            try:
                extra["at"] = (float(at[0]), float(at[1]))
            except (TypeError, ValueError, IndexError):
                raise ToolError("Where it goes is needed (at).")
    return label, kind, extra


def stroke_hex(engine, screen, h):
    """One hex of the open stroke, by its tool."""
    STROKES[screen.stroke["tool"]][2](engine, screen, h)


OPS = {
    "card.swatch": op_card_swatch,
    "card.icon": op_card_icon,
    "card.route": op_card_route,
    "link_way": op_link_way,
    "portal.click": op_portal_click,
    "portal.cancel": op_portal_cancel,
    "marker.look": op_marker_look,
    "link_marker": op_link_marker,
    "erase_keep": op_erase_keep,
    "route.erase.begin": op_route_erase_begin,
    "route.erase.drag": op_route_erase_drag,
    "route.erase.end": op_route_erase_end,
    "route.erase.cancel": op_route_erase_cancel,
    "route_style": op_route_style,
    "route_palette": op_route_palette,
    "route_kind": op_route_kind,
    "route.at": op_route_at,
    "route.begin": op_route_begin,
    "route.drag": op_route_drag,
    "route.end": op_route_end,
    "route.cancel": op_route_cancel,
    "route.menu": op_route_menu,
    "route.rename": op_route_rename,
    "route.restyle": op_route_restyle,
    "route.hidden": op_route_hidden,
    "move.begin": op_move_begin,
    "move.plan": op_move_plan,
    "move.drop": op_move_drop,
    "move.cancel": op_move_cancel,
    "icon_palette": op_icon_palette,
    "stamp_icon": op_stamp_icon,
    "unstamp": op_unstamp,
    "drop_icon": op_drop_icon,
}


def snapshot_parts(engine, screen, msg):
    """What a snapshot carries for the tools."""
    msg["hints"] = hints(engine)
    msg["moveIdle"] = IDLE_MOVE_TEXT
    msg["iconStrip"] = screen.sent_icon_strip = icon_strip_of(engine, screen)
    msg["routeStrip"] = screen.sent_route_strip = route_strip_of(engine, screen)
    msg["eraseRow"] = screen.sent_erase_row = erase_row_of(engine)
    msg["portalRow"] = screen.sent_portal_row = portal_row_of(engine, screen)


def update_parts(engine, screen, changes, msg, theme_changed):
    """What a change carries for the tools: a row that looks different now."""
    if (theme_changed or getattr(screen, "sent_icon_strip", None) is None
            or any(ch.icon_palettes or ch.tags or ch.library or ch.reset for _at, ch in changes)
            or (screen.sent_icon_strip or {}).get("stamp") != stamp_of(engine, screen)):
        strip = icon_strip_of(engine, screen)
        if strip != screen.sent_icon_strip:
            screen.sent_icon_strip = msg["iconStrip"] = strip
    if (theme_changed or screen.tools_dirty or getattr(screen, "sent_route_strip", None) is None
            or any(ch.route_palettes or ch.paths or ch.tags or ch.library or ch.reset
                   for _at, ch in changes)):
        strip = route_strip_of(engine, screen)
        if strip != getattr(screen, "sent_route_strip", None):
            screen.sent_route_strip = msg["routeStrip"] = strip
    if screen.tools_dirty or getattr(screen, "sent_erase_row", None) is None:
        row = erase_row_of(engine)
        if row != screen.sent_erase_row:
            screen.sent_erase_row = msg["eraseRow"] = row
    if (screen.tools_dirty or getattr(screen, "sent_portal_row", None) is None
            or any(ch.levels or ch.reset for _at, ch in changes)):
        row = portal_row_of(engine, screen)
        if row != screen.sent_portal_row:
            screen.sent_portal_row = msg["portalRow"] = row
    got = hints(engine)
    if got != getattr(screen, "sent_hints", None):
        screen.sent_hints = msg["hints"] = got

