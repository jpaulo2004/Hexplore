"""The words the screens show for the tools (10.02): their names, the status bar's
hints, the strips' lines. No tkinter here: the old screen (legacy_ui/map_view.py, app.py, the
strips) and the engine, which sends them to the new screen (13.01), read them from
this one place."""

import colorsys
import sys

from .colors import ERASE, HOVER
from .model import ERASE_ALL, ERASE_ICONS, ERASE_INHERITED, ERASE_PAINT, ERASE_ROUTES

IS_MAC = sys.platform == "darwin"   # as legacy_ui/theme.IS_MAC

# The tools, left to right (8.07), as the toolbar names them. The Fill tool went:
# Shift+click with the Swatch Tool fills instead. The Tag Stamp went in 10.01: tags go
# on hexes by hand in Hex details. 10.02 named them as the user reads them; their ids
# (paint, stamp, path, link) stay, so settings and shortcuts carry on.
TOOLS = (("select", "Select"), ("paint", "Swatches"), ("stamp", "Icons"),
         ("move", "Move"), ("erase", "Erase"), ("path", "Routes"), ("link", "Portals"),
         ("token", "Tokens"))
# A tool's name everywhere else the user reads it (tooltips, hints, Help, messages):
# "the Swatch Tool", so it isn't taken for the left panel's Icons section (10.02).
TOOL_NAMES = {"select": "Select", "paint": "Swatch Tool", "stamp": "Icon Tool",
              "move": "Move", "erase": "Erase", "path": "Route Tool", "link": "Portal Tool"}
# Strokes with these tools grow the map near its edge (auto-expand); Erase, Select and
# the Paintbrush's Shift+click fill never do.
EXPANDING_TOOLS = ("paint", "stamp")
TOOL_CURSORS = {"select": "arrow", "paint": "pencil", "erase": "dotbox", "stamp": "plus",
                "move": "fleur", "path": "crosshair", "link": "target", "token": "hand2"}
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
    "token": "Click a hex to place a token, drag a token to move it, or right-click a "
             "token for more. Right-drag to pan.",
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
# a drop that would land off the map. legacy_ui/move_tool.py and the engine read them here.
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


# ------------------------------------------------------------ Erase (moved here in 13.05)
# The Erase tool's modifier keys (7.09, 10.09): (Ctrl, Alt, Shift) -> what goes, the undo
# label, and the hover outline color that shows it. Ctrl is Cmd and Alt is Option on
# macOS. Ctrl alone and Shift with Alt change nothing; hand tags go only with
# everything. Alt alone is routes only (ROUTES_ONLY): no hex outline, the route under the
# pointer lit in the erase color instead (path_tool.RouteEraseGesture).
ROUTES_ONLY = (ERASE_ROUTES,)
ERASE_MODES = {
    (False, False, False): ((ERASE_PAINT,), "Erase", ERASE),
    (True, False, False): ((ERASE_PAINT,), "Erase", ERASE),
    (False, False, True): ((ERASE_ICONS,), "Erase icons", "#ffb74d"),
    (True, False, True): ((ERASE_ICONS,), "Erase icons", "#ffb74d"),
    (False, True, False): (ROUTES_ONLY, "Delete route", ERASE),
    (False, True, True): (ROUTES_ONLY, "Delete route", ERASE),
    (True, True, False): ((ERASE_PAINT, ERASE_ICONS), "Erase paint and icons", "#ff5252"),
    (True, True, True): ((ERASE_ALL, ERASE_ROUTES), "Erase everything", HOVER),
}


def erase_mode(ctrl, alt, shift, keep_inherited=True):
    """Erase's (parts, undo label, hover color) for the keys held (map_view.erase_mode).
    With "Make inherited icons permanent?" unticked (11.16), the icon keys take the
    icons the hex inherits too (ERASE_INHERITED)."""
    parts, label, color = ERASE_MODES[(bool(ctrl), bool(alt), bool(shift))]
    if (ERASE_ICONS in parts or ERASE_ALL in parts) and not keep_inherited:
        parts = parts + (ERASE_INHERITED,)
    return parts, label, color


# Erase's legend (erase_legend.py, 9.03, 10.09): the parts of a hex a click can take, the
# routes, then one chip for everything only Ctrl+Shift+Alt takes. Hand tags go only with
# everything; the tags a color, icon or route brings go with it.
EVERYTHING_ELSE = "& everything else"
CHIPS = ("Paint", "Icons", "Tags", "Routes", EVERYTHING_ELSE)
TIPS = {"Paint": "Its hand paint, with the tags and icons its color brings",
        "Icons": "Its own icons, with the tags they bring",
        "Icons+": ("Its own icons, with the tags they bring, and the icons its tags, swatch "
                   "and routes give it: those on this hex only (its tags, swatch and color "
                   "stay)"),
        "Tags": (f"The tags added to it by hand: only with {MULTI}+Shift+{ALT}. Tags a color, "
                 "icon or route brings go with it (rule tags come back while a rule "
                 "matches)"),
        "Routes": (f"{ALT}: click a route to delete it whole, drag to erase the sections you "
                   f"cross; hexes stay. {MULTI}+Shift+{ALT}: every route touching an erased "
                   "hex, whole"),
        EVERYTHING_ELSE: (f"Name and notes, fields, the attachment, Keep and Block, and portals "
                          f"(from both ends): only with {MULTI}+Shift+{ALT}")}
KEEP_TEXT = "Make inherited icons permanent?"   # 11.16
KEEP_TIP = ("Ticked, Erase's icon keys leave the icons a hex gets from its tags, swatch and "
            "routes; unticked, they take those off that hex too")
KEYS = (f"Shift: icons  {ALT}: routes (click whole, drag sections)  {MULTI}+{ALT}: paint "
        f"and icons  {MULTI}+Shift+{ALT}: everything")
KEYS_TIP = "Hold these keys while you click to choose what Erase takes"


DARK_TEXT, LIGHT_TEXT = "#15171c", "#f2efe6"


def text_on(color):
    """Dark or light text, whichever reads better on `color` (a lit chip)."""
    r, g, b = (int(color[i:i + 2], 16) / 255.0 for i in (1, 3, 5))
    return DARK_TEXT if colorsys.rgb_to_hls(r, g, b)[1] > 0.55 else LIGHT_TEXT


def erased(parts):
    """The chips the mode's `parts` light."""
    if ERASE_ALL in parts:
        return list(CHIPS)
    return [name for name, p in (("Paint", ERASE_PAINT), ("Icons", ERASE_ICONS),
                                 ("Routes", ERASE_ROUTES)) if p in parts]


# The new screen's legend (13.05, the user's picture: "removing the tag thing"): four
# chips, no Tags chip. What each key takes doesn't change: hand tags still go only with
# Ctrl+Shift+Alt, which lights all four, and the Tags chip's words about tags move into
# "& everything else"'s tooltip.
LEGEND_CHIPS = ("Paint", "Icons", "Routes", EVERYTHING_ELSE)
LEGEND_TIPS = {
    "Paint": TIPS["Paint"],
    "Icons": TIPS["Icons"],
    "Icons+": TIPS["Icons+"],
    "Routes": TIPS["Routes"],
    EVERYTHING_ELSE: (f"The tags added to it by hand, name and notes, fields, the attachment, "
                      f"Keep and Block, and portals (from both ends): only with "
                      f"{MULTI}+Shift+{ALT}. Tags a color, icon or route brings go with it "
                      "(rule tags come back while a rule matches)"),
}


def legend_lit(parts):
    """The new screen's chips the mode's `parts` light."""
    return [name for name in erased(parts) if name in LEGEND_CHIPS]


# ------------------------------------------------------------ the Portal Tool (moved here in 13.06)
# Its options row (link_tool.LinkBar, 9.15): Two-way / One-way, a divider and the marker
# new portals get.
WAY_NAMES = (("Two-way", False), ("One-way", True))
WAY_TIPS = {False: "The next portal can be used from both hexes",
            True: "The next portal goes from the first hex you click to the second"}
MARKER_LABEL = "Marker"
MARKER_TIP = ("The marker new portals get: click to choose its shape and color (or random "
              "hues, each portal its own color). Hex details' Marker... changes one "
              "portal's.")
# The chip shows random hues as three markers in these colors.
RANDOM_HUES = ("#4fc3f7", "#f48fb1", "#aed581")
# Its clicks (link_tool.LinkPicker.click): the status bar's words.
PORTAL_SAME_HEX = ("Click another hex: a portal can't lead from a hex to itself. "
                   "Esc cancels.")


def portal_first_text(where, down, up):
    """The first hex is marked: where it is, and how to go on."""
    keys = f" ({down} / {up})" if down and up else ""
    return (f"Portal from {where}: click the hex it leads to, on this Level or another"
            f"{keys}. Esc cancels.")


def portal_made_text(a, b, made, one_way):
    """The second click: the portal made, or the two have one already."""
    if not made:
        return f"{a} and {b} have a portal between them already."
    if one_way:
        return f"One-way portal from {a} to {b}."
    return f"Portal between {a} and {b}."


# The marker window (legacy_ui/dialogs.MarkerDialog, 7.18): for the marker new portals get (the
# Portal Tool's Marker chip, app.choose_default_marker) and one portal's (Hex details'
# Marker...).
MARKER_DEFAULT_TITLE = "Default portal marker"
MARKER_DEFAULT_NOTE = ("New portals get this marker. Change one portal's marker with "
                       "Marker... under Portals in Hex details.")
MARKER_ONE_TITLE = "Portal marker"
MARKER_ONE_NOTE = "Both ends of the portal show it."
MARKER_WORDS = {"shape": "Shape", "color": "Color", "choose": "Choose...",
                "random": "Random hues (each new portal gets its own color)",
                "newHue": "a new hue each time", "chooser": "Marker color"}
