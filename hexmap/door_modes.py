"""The modes (14.09): Paint, Annotate and Showcase, as the old screen's (app.set_mode,
modes.py). What each mode allows is `modes.allows`, asked by the Document before every
undo step (a screen's mode is its own: `Screen.permits`); the mode is remembered
("mode", shared with the old screen: Showcase is never restored, so quitting from it
keeps the mode it was entered from). And Showcase's card (overlay_column.ShowcaseCard):
the selected hex's details, read-only.
"""

from . import describe
from .door_tools import ToolError as RequestError
from .looks import parse_hex
from .panel_layout import DEFAULT_SECTION_ORDER, DEFAULT_STASHED_SECTIONS
from .modes import (EDIT_CLEAR, EDIT_ICON_PALETTES, EDIT_LIBRARY, EDIT_PALETTES, EDIT_PATH_STYLES,
                    ORDER, PAINT, SHOWCASE, allows, blocked_message, command_allowed,
                    startup_mode)

# The commands a mode turns off, by the names modes.command_allowed knows them by (the
# old screen's _MODE_NAMES), and the ones only Paint has (its _update_menus and
# toggle_labels). The screen holds them back at once and asks `mode.refused` for the
# words.
MODE_NAMES = {"file.new": "new", "file.open": "open", "file.save": "save",
              "file.save_as": "save_as", "file.export": "export", "edit.undo": "undo",
              "edit.redo": "redo"}
PAINT_ONLY = ("view.labels", "edit.clear_paint", "edit.palettes", "edit.icon_palettes",
              "edit.path_styles", "edit.placeholder", "edit.rules")


def start_mode(engine):
    """The mode a new screen opens in: the one last worked in (Paint or Annotate)."""
    return startup_mode(engine.settings.get("mode"))


def update_parts(engine, screen, msg):
    if getattr(screen, "sent_mode", None) != screen.mode:
        screen.sent_mode = msg["mode"] = screen.mode


def snapshot_parts(engine, screen, msg):
    screen.sent_mode = msg["mode"] = screen.mode
    # The left panel's default order and stashes, for View > Reset Panel Layout (14.11).
    msg["layoutDefaults"] = {"sectionOrder": list(DEFAULT_SECTION_ORDER),
                             "stashedSections": list(DEFAULT_STASHED_SECTIONS)}
    msg["modeRules"] = {
        "paintOnly": list(PAINT_ONLY),
        "showcaseOff": sorted(c for c, n in MODE_NAMES.items() if not command_allowed(SHOWCASE, n)),
    }


def refused(engine, screen, cid):
    """Why the screen's mode turns off command `cid`, or None when it works there: the
    old screen's run_command, toggle_labels and clear_paint."""
    mode = screen.mode
    if cid == "view.labels" and mode != PAINT:
        return "Coordinate labels are hidden in Annotate and Showcase."
    if cid == "edit.clear_paint" and not allows(mode, EDIT_CLEAR):
        return blocked_message(mode, EDIT_CLEAR)
    if cid == "edit.palettes" and not allows(mode, EDIT_PALETTES):
        return blocked_message(mode, EDIT_PALETTES)
    if cid == "edit.icon_palettes" and not allows(mode, EDIT_ICON_PALETTES):
        return blocked_message(mode, EDIT_ICON_PALETTES)
    if cid == "edit.path_styles" and not allows(mode, EDIT_PATH_STYLES):
        return blocked_message(mode, EDIT_PATH_STYLES)
    if cid == "edit.placeholder" and not allows(mode, EDIT_LIBRARY):
        return blocked_message(mode, EDIT_LIBRARY)
    if cid == "edit.rules" and not allows(mode, EDIT_LIBRARY):
        return blocked_message(mode, EDIT_LIBRARY)
    if mode != SHOWCASE:
        return None
    if cid.startswith("tool.") and cid != "tool.select":
        return blocked_message(mode, None)
    name = MODE_NAMES.get(cid)
    if name is None or command_allowed(mode, name):
        return None
    if name in ("undo", "redo"):
        return blocked_message(mode, None)
    key = engine.key_name("edit.clear_selection") or "Esc"
    return f"File commands are back when you leave Showcase ({key})."


def op_refused(engine, screen, args):
    """A command the mode held back: its words, as a note (None when it works)."""
    note = refused(engine, screen, str(args.get("cid") or ""))
    return {"note": note} if note else None


def op_mode(engine, screen, args):
    """Paint, Annotate or Showcase (F1, F2, F3; Tab, Shift+Tab; the Mode menu and the
    switch): a gesture under way ends, the typing in a box is sealed, and the map itself
    is untouched (unsaved changes, undo, the selection carry across). Showcase's note
    names its keys, as today."""
    mode = args.get("mode")
    if mode not in ORDER:
        raise RequestError("Paint, Annotate or Showcase.")
    old = screen.mode
    if mode == old:
        return {"mode": mode}
    if screen.stroke is not None:
        engine._end_stroke(screen)
    screen.link_start = None   # the Portal Tool's first hex
    doc = engine.doc
    doc.commit()
    doc.seal_history()
    if mode == SHOWCASE:
        screen.showcase_from = old
    screen.mode = mode
    screen.tools_dirty = True
    keep = mode if mode != SHOWCASE else getattr(screen, "showcase_from", PAINT)
    engine.set_setting("mode", keep if keep in ORDER else PAINT)
    out = {"mode": mode}
    if mode == SHOWCASE:
        keys = [(engine.key_name(c), what) for c, what in (
            ("edit.clear_selection", "leaves"), ("mode.next", "goes to the next mode"),
            ("find.focus", "finds"))]
        out["note"] = "Showcase: " + ", ".join(f"{k} {w}" for k, w in keys if k) + "."
        out["ms"] = 6000
    return out


def op_leave_showcase(engine, screen, args):
    """Esc in Showcase (Clear selection there): back to the mode it was entered from."""
    if screen.mode != SHOWCASE:
        return None
    return op_mode(engine, screen, {"mode": getattr(screen, "showcase_from", PAINT)})


def op_card(engine, screen, args):
    """Showcase's card for hex `h` (ShowcaseCard.show): the title (muted and italic for
    a placeholder name), the coordinates, a note when several hexes are picked, the
    routes and portals as the hover window lists them, the tags with their badges, the
    fields and the rest, the attachment and the whole notes."""
    doc = engine.doc
    try:
        h = parse_hex(args.get("h"))
    except (TypeError, ValueError):
        raise RequestError("A hex is needed.")
    if h not in doc.view_set:
        return None
    count = int(args.get("count") or 1)
    p = describe.hex_parts(doc, h, brief=False)
    title, named = doc.hex_title(h)
    cell = doc.cells.get(h)
    lines = p["fields"] + p["paint"] + p["shared"] + p["icons"]
    tags = []
    for path, state, rule in describe.tag_rows(doc, h):
        badge, tip = "", ""
        if state == "from":
            badge, tip = f"from {rule}", f"This hex shows its {rule} hex's tags (one Scale up)."
        elif state == "color":
            badge, tip = "color", f"From the color “{rule}”"
        elif state == "icon":
            badge, tip = "icon", f"From the icon “{rule}”"
        elif state == "path":
            badge, tip = "route", f"From the route “{rule}”"
        elif state:
            badge = state
            tip = f"{'Kept from' if state == 'kept' else 'Added by'} rule “{rule}”"
        tags.append({"path": path, "badge": badge, "tip": tip})
    kinds = {k for k in ("crossing", "bordering", "endpoints")
             if engine.settings.get(f"hover_{k}")}
    routes = []
    for look, name in describe.route_lines(doc, h, kinds):   # every one, as today
        pts, w, b, pattern = describe.route_sample(look)
        routes.append({"name": name, "color": look[0], "border": look[4], "pts": pts, "w": w,
                       "b": b, "dash": pattern})
    portals = [{"text": text, "color": color,
                "end": [list(end[0]), list(end[1])] if end is not None else None}
               for text, color, end in describe.portal_lines(doc, h)]
    return {"h": list(h), "title": title, "muted": not named, "coords": p["coords"],
            "note": f"{count} hexes selected. This is the last one clicked." if count > 1 else "",
            "routes": routes, "portals": portals,
            "tags": tags, "lines": lines,
            "attachment": ("Attachment: " + cell.attachment) if cell and cell.attachment else "",
            "target": cell.attachment.strip() if cell and cell.attachment else "",
            "notes": cell.notes if cell else ""}


OPS = {
    "mode.refused": op_refused,
    "mode.set": op_mode,
    "mode.leave_showcase": op_leave_showcase,
    "card.hex": op_card,
}
