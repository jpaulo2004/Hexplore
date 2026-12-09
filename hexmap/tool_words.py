"""The words the screens show for the tools (10.02): their names, the status bar's
hints, the strips' lines. No tkinter here: the old screen (ui/map_view.py, app.py, the
strips) and the engine, which sends them to the new screen (13.01), read them from
this one place."""

import sys

IS_MAC = sys.platform == "darwin"   # as ui/theme.IS_MAC

# The tools, left to right (8.07), as the toolbar names them. The Fill tool went:
# Shift+click with the Swatch Tool fills instead. The Tag Stamp went in 10.01: tags go
# on hexes by hand in Hex details. 10.02 named them as the user reads them; their ids
# (paint, stamp, path, link) stay, so settings and shortcuts carry on.
TOOLS = (("select", "Select"), ("paint", "Swatches"), ("stamp", "Icons"),
         ("move", "Move"), ("erase", "Erase"), ("path", "Routes"), ("link", "Portals"))
# A tool's name everywhere else the user reads it (tooltips, hints, Help, messages):
# "the Swatch Tool", so it isn't taken for the left panel's Icons section (10.02).
TOOL_NAMES = {"select": "Select", "paint": "Swatch Tool", "stamp": "Icon Tool",
              "move": "Move", "erase": "Erase", "path": "Route Tool", "link": "Portal Tool"}
# Strokes with these tools grow the map near its edge (auto-expand); Erase, Select and
# the Paintbrush's Shift+click fill never do.
EXPANDING_TOOLS = ("paint", "stamp")
TOOL_CURSORS = {"select": "arrow", "paint": "pencil", "erase": "dotbox", "stamp": "plus",
                "move": "fleur", "path": "crosshair", "link": "target"}
MULTI = "Cmd" if IS_MAC else "Ctrl"
ALT = "Option" if IS_MAC else "Alt"
TOOL_HINTS = {
    "select": f"Click a hex to select it, {MULTI}+click to add more, {MULTI}+drag to add every "
              "hex you pass over, Shift+drag to box-select. Drag to pan, scroll to zoom.",
    "paint": "Click or drag to paint. Shift+click fills the connected area of the same color. "
             "Shift+scroll picks the next or previous swatch. Right-drag to pan.",
    "erase": f"Click or drag to erase paint. Shift: icons. {ALT}: routes (click a route to "
             f"delete it, drag to erase the sections you cross). {MULTI}+{ALT}: paint and "
             f"icons. {MULTI}+Shift+{ALT}: everything, and the routes touching it.",
    "stamp": "Click or drag to stamp the icon picked in the strip. Shift+click removes an "
             "icon. Shift+scroll picks the next or previous icon. Right-drag to pan.",
    "move": f"Drag a hex, or the selection, to a new place. Let go with Shift held to swap "
            f"with the hexes there, {MULTI} to duplicate. Esc cancels. Right-drag to pan.",
    "path": "Drag to draw a route (Between: corner to corner; Through: center to center); "
            "go back to take a point off. Start on a route's end to extend it, end on "
            "another's to join. Right-click a route to rename or restyle it; Erase deletes "
            "routes. Shift+scroll: next style. Esc cancels.",
    # The Level keys are added after this (app.tool_hint).
    "link": "Click a hex, then another, for a portal between them (Two-way or One-way, "
            "with the marker in the options). Esc cancels. Right-drag to pan.",
}


def tool_hint(tool, level_keys=None):
    """The status bar's hint for a tool (app.tool_hint): the Portal Tool's says the
    Level keys as they are now, `level_keys` ("Z / X"), or, without keys, in words."""
    hint = TOOL_HINTS.get(tool, "")
    if tool == "link":
        hint += (f" {level_keys} between the clicks: a portal across Levels." if level_keys else
                 " Change Level between the clicks for a portal across Levels.")
    return hint


def icon_text(doc, icon):
    """A palette icon for the status bar: its name, whether it keeps its position, and the
    tags it carries (8.10)."""
    text = icon.name or icon.label()
    if icon.keeps_position:
        text += "  (keeps its position: it goes to its saved spot in the hex)"
    tags = [doc.tags[t].name for t in doc.carried_tags(icon)]
    return text + ("    tags: " + ", ".join(tags) if tags else "")


# ---------------------------------------------------------------- Move (8.14, 13.03)
# Each drop mode's name and the color of its ghost (Move's is the theme's accent: None);
# a drop that would land off the map. ui/move_tool.py and the engine read them here.
MOVE_MODE, SWAP_MODE, DUPLICATE_MODE = "move", "swap", "duplicate"   # model.MOVE, SWAP, DUPLICATE
MOVE_NAMES = {MOVE_MODE: ("Move", None), SWAP_MODE: ("Swap", "#ffb74d"),
              DUPLICATE_MODE: ("Duplicate", "#81c784")}
REFUSED_DROP = ("Can't drop here", "#ff8a80")   # colors.ERASE
IDLE_MOVE_TEXT = (f"Drag a hex, or the selection, to a new place. Hold Shift when you let "
                  f"go to swap, {MULTI} to duplicate. Esc cancels.")


def hexes_text(n):
    return f"{n} hex" if n == 1 else f"{n} hexes"


def plan_text(doc, plan):
    """What a drop with this plan does, for the options row."""
    n = len(plan.moved)
    if plan.outside:
        return f"{hexes_text(len(plan.outside))} would land off the map"
    if not plan.mapping:
        return f"{hexes_text(n)} over their own place: nothing moves"
    if plan.mode == SWAP_MODE:
        moved = set(plan.moved)
        there = sum(1 for h in plan.mapping if h not in moved and doc.cells.get(h) is not None
                    and not doc.cells[h].is_empty())
        return f"Swap {hexes_text(n)}" + (f" with the {hexes_text(there)} there" if there
                                          else ": nothing is there")
    verb = "Move" if plan.mode == MOVE_MODE else "Duplicate"
    lost = len(plan.overwritten)
    return f"{verb} {hexes_text(n)}" + (f": {lost} will be overwritten" if lost else "")


def done_text(plan):
    """What a drop did, for the status bar."""
    verb = {MOVE_MODE: "Moved", SWAP_MODE: "Swapped", DUPLICATE_MODE: "Duplicated"}[plan.mode]
    lost = len(plan.overwritten)
    return f"{verb} {hexes_text(len(plan.moved))}" + (f" ({lost} overwritten)." if lost
                                                      else ".")
