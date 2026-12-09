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

from . import patterns
from .icon_palettes import DEFAULT_STAMP_ICON
from .icons import PATTERN
from .looks import parse_hex
from .model import DUPLICATE, EDIT_ICONS, EDIT_MOVE, MOVE, SWAP, EditBlocked, TagError
from .photos import fill_color, is_special
from .tool_words import (IDLE_MOVE_TEXT, MOVE_NAMES, REFUSED_DROP, TOOL_HINTS, done_text,
                         icon_text, plan_text)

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
    items = []
    for icon in (pal.icons if pal else ()):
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
        items.append(item)
    return {"palettes": [[p.id, p.name] for p in doc.all_icon_palettes()],
            "active": pal.id if pal else None, "items": items, "stamp": stamp_of(engine, screen)}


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


# ------------------------------------------------------------ strokes
STROKES = {
    # tool: (undo label, edit kind, one hex)
    "stamp": ("Stamp icon", EDIT_ICONS, stamp_hex),
}


def stroke_setup(engine, screen, tool, args):
    """Before a stroke with `tool` opens: its undo label and edit kind, and what the
    stroke keeps ({"at": ...}); ToolError when it can't start (no icon to stamp)."""
    if tool not in STROKES:
        raise ToolError("Unknown tool.")
    label, kind, _one = STROKES[tool]
    extra = {}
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


def update_parts(engine, screen, changes, msg, theme_changed):
    """What a change carries for the tools: a row that looks different now."""
    if (theme_changed or getattr(screen, "sent_icon_strip", None) is None
            or any(ch.icon_palettes or ch.tags or ch.library or ch.reset for _at, ch in changes)
            or (screen.sent_icon_strip or {}).get("stamp") != stamp_of(engine, screen)):
        strip = icon_strip_of(engine, screen)
        if strip != screen.sent_icon_strip:
            screen.sent_icon_strip = msg["iconStrip"] = strip
    got = hints(engine)
    if got != getattr(screen, "sent_hints", None):
        screen.sent_hints = msg["hints"] = got

