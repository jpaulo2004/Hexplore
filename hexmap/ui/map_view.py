"""The map canvas: navigation, tools, selection gestures and the hover window."""

import math
import tkinter as tk

from ..hexmath import grid_bounds, hex_line
from ..render import Renderer, View
from .hover import HoverCard
from ..colors import ERASE, HOVER
from ..model import (EDIT_ICONS, EDIT_PAINT, ERASE_ALL, ERASE_ICONS, ERASE_INHERITED,
                     ERASE_PAINT, ERASE_ROUTES)
from ..shortcuts import modifiers
from .theme import IS_MAC
from .move_tool import MoveGesture, can_start
from .path_tool import PathGesture, RouteEraseGesture, can_draw, path_menu, route_at
from .link_tool import LinkPicker
from .image_handles import ImageHandles
from . import theme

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
STROKE_LABELS = {"paint": "Paint", "erase": "Erase", "stamp": "Stamp icon"}
STROKE_KINDS = {"paint": EDIT_PAINT, "erase": EDIT_PAINT, "stamp": EDIT_ICONS}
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

MIN_SIZE, MAX_SIZE = 5.0, 160.0
SHIFT = 0x1
MULTI_MASK = 0x8 if IS_MAC else 0x4   # Command on macOS, Control elsewhere


class MapView:
    def __init__(self, parent, app):
        self.app = app
        self.px = app.px
        self.canvas = tk.Canvas(parent, bg=theme.MAP_BG, highlightthickness=0, bd=0, takefocus=1)
        self.view = View(30.0 * app.ui_scale, app.doc.pointy)
        self.renderer = Renderer(self.canvas, app.doc, self.view, app.fonts, app.px)
        self.renderer.selection = app.selection
        self.hover_card = HoverCard(self.canvas, app.fonts, app.px,
                                    app.settings.get("hover_position"),
                                    bool(app.settings.get("hover_visible")))
        # Showcase mode sets this: editing tools then behave like Select.
        self.read_only = False
        self._over_card = False   # the pointer is over a hover window's links or folds
        self.handles = ImageHandles(self)   # the picked image layer's handles (8.16)
        self.link = LinkPicker(self)   # the Link tool's first hex (9.15)
        self.renderer.after_redraw = self.handles.draw
        self._over_handles = False
        self.hovered = None
        self._press = None
        self._pan_last = None
        self._pan_from = None   # where a right or middle press began
        self._redraw_job = None
        # Until the user pans or zooms, window and panel resizes re-fit the grid.
        self._auto_fit = True
        self._fit_job = None
        self._canvas_size = (1, 1)
        # Pixels at the right edge kept covered by Annotate's details panel, which
        # floats over the map. Fitting and centering use the part left uncovered.
        self.cover_right = 0
        self.frozen = False    # see freeze()
        self._missed = False   # a redraw was wanted while frozen
        self._pointer = None   # where the pointer last was on the map (10.08)
        self._keys = 0         # the modifier keys last seen held (event state)
        self._bind()

    # ------------------------------------------------------------ helpers
    @property
    def size(self):
        return self.view.size

    def tool(self):
        return "select" if self.read_only else self.app.tool_var.get()

    def _set_cursor(self, name):
        try:
            self.canvas.configure(cursor=name)
        except tk.TclError:
            self.canvas.configure(cursor="crosshair")

    def restore_cursor(self):
        self._set_cursor(TOOL_CURSORS.get(self.tool(), "arrow"))

    def _hex(self, e):
        return self.view.hex_at(e.x, e.y)

    def erase_mode(self, state):
        """The Erase tool's (parts, undo label, hover color) for the keys held. With
        Erase's "Make inherited icons permanent?" unticked (11.16), the icon keys take the
        icons the hex inherits too (ERASE_INHERITED)."""
        ctrl, alt, shift = modifiers(state, self.app.platform)
        parts, label, color = ERASE_MODES[(ctrl, alt, shift)]
        if ((ERASE_ICONS in parts or ERASE_ALL in parts)
                and not self.app.keep_inherited_var.get()):
            parts = parts + (ERASE_INHERITED,)
        return parts, label, color

    def hover_color(self, state=0):
        tool = self.tool()
        shift = bool(state & SHIFT)
        if tool == "paint":
            return self.app.current_color()
        if tool == "erase":
            parts, _label, color = self.erase_mode(state)
            return None if parts == ROUTES_ONLY else color   # Alt: the route lights instead
        if tool == "stamp":
            return ERASE if shift else theme.ACCENT
        return HOVER

    # ------------------------------------------------------------ events
    def _bind(self):
        c = self.canvas
        c.bind("<Configure>", self._on_configure)
        c.bind("<Motion>", self._on_motion)
        c.bind("<Leave>", self._on_leave)
        c.bind("<ButtonPress-1>", self._on_left_press)
        c.bind("<B1-Motion>", self._on_left_drag)
        c.bind("<ButtonRelease-1>", self._on_left_release)
        c.bind("<Double-Button-1>", self._on_double)
        for b in (2, 3):
            c.bind(f"<ButtonPress-{b}>", self._on_pan_press)
            c.bind(f"<B{b}-Motion>", self._on_pan_drag)
            c.bind(f"<ButtonRelease-{b}>", self._on_pan_release)
        c.bind("<MouseWheel>", self._on_wheel)
        # X11 sends the wheel as buttons 4 (up) and 5 (down).
        c.bind("<Button-4>", lambda e: self._wheel(e, 1.0))
        c.bind("<Button-5>", lambda e: self._wheel(e, -1.0))
        c.tag_bind("hud-head", "<Enter>", lambda e: self._set_cursor("fleur"))
        c.tag_bind("hud-head", "<Leave>",
                   lambda e: self.restore_cursor() if self._press is None else None)
        c.tag_bind("hud-stash", "<Enter>", lambda e: self._set_cursor("hand2"))
        c.tag_bind("hud-stash", "<Leave>", lambda e: self._set_cursor("fleur"))

    def _on_configure(self, e):
        if e.width < 50 or e.height < 50:
            return
        lw, lh = self._canvas_size
        self._canvas_size = (e.width, e.height)
        self.hover_card.layout()
        if self._auto_fit:
            self.schedule_refit()
            return
        dx, dy = (e.width - lw) / 2.0, (e.height - lh) / 2.0
        if self.frozen:   # keep the place; the redraw on thawing draws it there
            self.view.origin[0] += dx
            self.view.origin[1] += dy
            self._missed = True
            return
        self.renderer.move(dx, dy)
        self.schedule_redraw(30)

    def freeze(self):
        """Hold the map still while the Link dialog is open (7.19): nothing is redrawn
        until thaw(), which catches up if something wanted a redraw meanwhile."""
        self.frozen = True

    def thaw(self):
        self.frozen = False
        if self._missed:
            self._missed = False
            self.redraw()

    def _refit(self):
        self._fit_job = None
        if self._auto_fit:
            self.fit_view()

    def set_cover_right(self, width):
        if width != self.cover_right:
            self.cover_right = width
            if self._auto_fit:
                self.schedule_refit()

    def schedule_refit(self):
        if self._fit_job is not None:
            self.canvas.after_cancel(self._fit_job)
        self._fit_job = self.canvas.after(40, self._refit)

    def _open_width(self):
        """The canvas width not covered by a floating panel (never below half)."""
        w = self.canvas.winfo_width()
        return max(w // 2, w - self.cover_right)

    def _on_motion(self, e):
        card = self.hover_card
        fold = card.fold_at(e.x, e.y)
        if (card.has_links() and card.contains(e.x, e.y) or fold is not None) \
                and self._press is None:
            # Over a hover window that lists links, or over a fold row (10.10): it keeps
            # showing its hex, so a link or the row can be clicked. Anywhere else the
            # window lets the pointer through.
            over = card.link_at(e.x, e.y) is not None or fold is not None
            self._set_cursor("hand2" if over else "arrow")
            self._over_card = True
            return
        if self._over_card:
            self._over_card = False
            self.restore_cursor()
        if self._press is None and self._pan_last is None:
            self.set_hover(self._hex(e), state=e.state)
            self.light_route(e.x, e.y, state=e.state)
            self.link.motion(e.x, e.y)   # the line from the Link tool's first hex
            if self.tool() == "erase":   # in case keys changed while the map was away
                self.app.show_erase_mode(e.state)
            # Over the picked image's handles, the pointer says what a drag does (8.16).
            cursor = self.handles.cursor_at(e.x, e.y)
            if cursor is not None:
                self._set_cursor(cursor)
                self._over_handles = True
            elif self._over_handles:
                self._over_handles = False
                self.restore_cursor()

    def _on_leave(self, e):
        if self._press is None:
            self.set_hover(None)
            self._pointer = None
            self.light_route()

    def light_route(self, x=None, y=None, state=None):
        """Light up the route under the pointer, so a click's target shows: while the
        Route Tool is active (10.08), and with Erase while Alt alone is held, in the erase
        color (10.09); at (x, y), or where the pointer last was, with the keys in `state`
        (or the ones last seen)."""
        if x is not None:
            self._pointer = (x, y)
        if state is not None:
            self._keys = state
        tool, color = self.tool(), HOVER
        if tool == "erase" and self.erase_mode(self._keys)[0] == ROUTES_ONLY:
            tool, color = "path", ERASE
        hit = None
        if tool == "path" and self._press is None and self._pointer is not None:
            hit = route_at(self, *self._pointer)
        self.renderer.light_route(hit.id if hit is not None else None, color)

    def modifier_key(self, e, pressed):
        """A modifier key went down or up: redraw the hover outline, whose color shows
        what Erase would take with the keys now held, and Erase's legend (8.12)."""
        bit = _modifier_bit(e.keysym, self.app.platform)
        if not bit:
            return
        state = (e.state | bit) if pressed else (e.state & ~bit)
        if self._press is not None:
            if self._press["kind"] == "move":   # the drop's mode follows the keys
                self._press["gesture"].keys(state)
            return   # a stroke keeps the mode it began with
        if self.tool() == "erase":
            self.app.show_erase_mode(state)
        if self.hovered is not None:
            self.set_hover(self.hovered, state=state)
        self.light_route(state=state)   # Alt lights the route Erase would take (10.09)

    def set_hover(self, h, state=0, force=False):
        if h is not None and h not in self.app.doc.view_set:
            h = None
        color = self.hover_color(state)
        if h != self.hovered or color != self.renderer.hover_color or force:
            self.hovered = h
            self.renderer.hovered = h
            self.renderer.hover_color = color
            self.renderer.draw_hover()
            self.app.on_hover(h)

    def _on_left_press(self, e):
        self.canvas.focus_set()
        if self.hover_card.hit_stash(e.x, e.y):
            self.app.stash.stash("hover")
            self.restore_cursor()
            return
        if self.hover_card.hit_dock(e.x, e.y):   # into the left panel (8.03)
            self.app.dock_hover()
            self.restore_cursor()
            return
        end = self.hover_card.link_at(e.x, e.y)
        if end is not None:
            self.app.follow_link(end)
            return
        fold = self.hover_card.fold_at(e.x, e.y)
        if fold is not None:   # a fold row folds; it never reaches the map (10.10)
            self.app.toggle_hover_fold(fold)
            return
        if (modifiers(e.state, self.app.platform)[1] and self.tool() != "erase"
                and not self.hover_card.contains(e.x, e.y)):
            # Alt+click (Option+click on macOS), with any tool but Erase: the next
            # smaller Scale. With Erase, Alt picks what to erase.
            self.app.dive_at(self._hex(e))
            return
        if self.hover_card.hit_header(e.x, e.y):
            self.hover_card.drag_start(e.x, e.y)
            self._press = {"kind": "hud"}
            return
        if self.handles.press(e):   # the picked image layer's handles (8.16)
            self._press = {"kind": "image"}
            return
        tool = self.tool()
        h = self._hex(e)
        multi = bool(e.state & MULTI_MASK)
        if tool == "move":
            if h in self.app.doc.view_set and can_start(self.app):
                self._press = {"kind": "move", "gesture": MoveGesture(self, h, e.state)}
            return
        if tool == "path":
            if can_draw(self.app):
                # The Route Tool only draws (10.08): Shift+drag no longer cuts.
                self.renderer.light_route(None, HOVER)
                self._press = {"kind": "path", "gesture": PathGesture(self, e)}
            return
        if tool == "link":
            self.link.click(h)
            return
        if tool == "select":
            if e.state & SHIFT:
                # A solid line (9.19): dashes come out rough on Windows.
                rect = self.canvas.create_rectangle(e.x, e.y, e.x, e.y, outline=theme.ACCENT,
                                                    width=self.px(1), tags=("rubber",))
                self._press = {"kind": "box", "x0": e.x, "y0": e.y, "add": multi, "rect": rect,
                               "start": h}
            else:
                self._press = {"kind": "click", "x0": e.x, "y0": e.y, "x": e.x, "y": e.y,
                               "moved": False, "toggle": multi}
        elif tool in STROKE_LABELS:
            if tool == "paint" and e.state & SHIFT:
                # Shift+click fills (8.07, the Fill tool's job, S1-10): from the clicked
                # hex, one undo step. The rest of a Shift+drag does nothing.
                if h in self.app.doc.view_set:
                    self.app.doc.flood_fill(h, self.app.current_fill, link=self.app.current_link)
                return
            if tool == "stamp":
                if self.app.doc.palette_icon(self.app.stamp_icon) is None:
                    self.app.flash_status("Choose an icon in the Icon Tool's strip first.")
                    return
                if e.state & SHIFT:
                    self._unstamp(h)
                    return
            kind = STROKE_KINDS[tool]
            if not self.app.doc.allows(kind):
                self.app.explain_blocked(kind)
                return
            label, parts = STROKE_LABELS[tool], ()
            if tool == "erase":
                # The keys held at the press decide what the whole stroke erases.
                parts, label, _color = self.erase_mode(e.state)
                self.app.show_erase_mode(e.state)
                if parts == ROUTES_ONLY:
                    # Alt: routes only (10.09), where routes can be drawn; hexes stay.
                    if can_draw(self.app):
                        self.renderer.light_route(None, ERASE)
                        self._press = {"kind": "path", "gesture": RouteEraseGesture(self, e)}
                    return
            self.app.doc.begin(label, kind=kind)
            self._press = {"kind": "stroke", "tool": tool, "last": h, "erase": parts,
                           "stamped": set(), "limit_noted": False}
            self._stroke_at(h, e)

    def _stroke_at(self, h, e):
        doc = self.app.doc
        if h not in doc.view_set:
            return
        p = self._press
        tool = p["tool"]
        if tool in EXPANDING_TOOLS:
            self.app.expand_at(h)
        if tool == "paint":
            doc.set_paint(h, self.app.current_fill, link=self.app.current_link)
        elif tool == "erase":
            doc.erase(h, p["erase"])
        elif tool == "stamp":
            # One stamp per hex per stroke; free placement stamps only where you click.
            # An icon saved with its position goes to its saved spot, like "at the hex
            # center" goes to the center.
            icon = doc.palette_icon(self.app.stamp_icon)
            fixed = self.app.stamp_center_var.get() or icon.keeps_position
            if h in p["stamped"] or (not fixed and p["stamped"]):
                return
            p["stamped"].add(h)
            at = None
            if not fixed:
                cx, cy = self.view.center(h)
                at = ((e.x - cx) / self.view.size, (e.y - cy) / self.view.size)
            doc.place_icon([h], icon, at=at, label="Stamp icon")

    def _gather(self, h, p):
        """Select's Ctrl+drag reached hex h: it and the hexes on the line from the last
        one (a fast drag skips none) join the selection; the last becomes the anchor."""
        last = p["last"]
        line = hex_line(last, h) if last is not None and h != last else [h]
        p["last"] = h
        cells = self.app.doc.view_set
        new = [x for x in line if x in cells]
        if new:
            sel = self.app.selection
            sel.set_many(new, add=True, anchor=new[-1])
            self.renderer.draw_selection()

    def limit_noted(self):
        """True if this stroke already said the map is at its size limit (it says so
        once per stroke)."""
        p = self._press or {}
        noted = p.get("limit_noted", False)
        p["limit_noted"] = True
        return noted

    def _unstamp(self, h):
        """Remove the top icon from a hex, preferring a copy of the stamp icon."""
        doc = self.app.doc
        cell = doc.cells.get(h)
        if h not in doc.view_set or cell is None or not cell.icons:
            return
        iid = self.app.stamp_icon
        same = [i for i in cell.icons if i.link == iid]
        victim = (same or cell.icons)[-1]
        doc.remove_icons([(h, victim.id)], label="Remove icon")

    def drop_icon_at(self, icon, x, y):
        """Place a palette icon where it was dropped (free placement). One saved with its
        position goes to its saved spot in the hex it was dropped on."""
        h = self.view.hex_at(x, y)
        doc = self.app.doc
        if h not in doc.view_set:
            return None
        at = None
        if not icon.keeps_position:
            cx, cy = self.view.center(h)
            at = ((x - cx) / self.view.size, (y - cy) / self.view.size)
        doc.place_icon([h], icon, at=at, label="Drop icon")
        return h

    def _on_left_drag(self, e):
        p = self._press
        if p is None:
            return
        kind = p["kind"]
        if kind == "hud":
            self.hover_card.drag_to(e.x, e.y)
        elif kind == "box":
            self.canvas.coords(p["rect"], p["x0"], p["y0"], e.x, e.y)
        elif kind == "click":
            if not p["moved"] and abs(e.x - p["x0"]) + abs(e.y - p["y0"]) > 4:
                p["moved"] = True
                if p["toggle"]:
                    # Ctrl+drag (Cmd on macOS) gathers (10.01): every hex the drag passes
                    # over joins the selection, from the hex it started on.
                    p["kind"], p["last"] = "gather", None
                    self._gather(self.view.hex_at(p["x0"], p["y0"]), p)
                    self._gather(self._hex(e), p)
                    return
                self._set_cursor("fleur")
            if p["moved"]:
                self.pan_by(e.x - p["x"], e.y - p["y"])
                p["x"], p["y"] = e.x, e.y
        elif kind == "gather":
            self._gather(self._hex(e), p)
        elif kind in ("move", "path"):
            p["gesture"].drag(e)
        elif kind == "image":
            self.handles.motion(e)
        elif kind == "stroke":
            raw = self._hex(e)
            last = p["last"]
            # Interpolate along a hex line so fast drags don't skip hexes.
            path = hex_line(last, raw) if last is not None and raw != last else [raw]
            for h in path:
                self._stroke_at(h, e)
            p["last"] = raw
            self.set_hover(raw, state=e.state)

    def _on_left_release(self, e):
        p, self._press = self._press, None
        if p is None:
            return
        kind = p["kind"]
        sel = self.app.selection
        if kind == "hud":
            self.hover_card.drag_end()
            self.app.settings.set("hover_position", self.hover_card.position())
            self.restore_cursor()
        elif kind == "box":
            self.canvas.delete(p["rect"])
            x0, x1 = sorted((p["x0"], e.x))
            y0, y1 = sorted((p["y0"], e.y))
            inside = []
            for h in self.app.doc.view_order:
                cx, cy = self.view.center(h)
                if x0 <= cx <= x1 and y0 <= cy <= y1:
                    inside.append(h)
            sel.set_many(inside, add=p["add"], anchor=p["start"])
            self.app.selection_changed()
        elif kind == "click":
            if p["moved"]:
                self._end_pan()
                return
            h = self._hex(e)
            if h in self.app.doc.view_set:
                if p["toggle"]:
                    sel.toggle(h)
                else:
                    sel.click(h)
            elif not p["toggle"]:
                sel.clear()
            self.app.selection_changed()
        elif kind == "gather":
            self.app.selection_changed()
        elif kind == "stroke":
            self.app.doc.commit()
        elif kind in ("move", "path"):
            p["gesture"].drop(e)
        elif kind == "image":
            self.handles.release(e)

    def cancel_move(self):
        """Esc while dragging with the Move tool, an image's handle (8.16) or the Path
        tool (9.13): the hexes, the image or the paths stay. True if there was such a
        drag."""
        p = self._press
        if p is None or p["kind"] not in ("move", "image", "path"):
            return False
        self._press = None
        if p["kind"] in ("move", "path"):
            p["gesture"].end()
        else:
            self.handles.cancel()
        return True

    def cancel_gesture(self):
        """End a press or drag in progress, because the mode is changing: a stroke is
        kept as one undo step; a box selection or a drag of the hover window stops."""
        p, self._press = self._press, None
        self._pan_last = None
        self.handles.finish_crop()   # crop mode keeps its crop (11.11)
        if p is not None:
            if p["kind"] == "stroke":
                self.app.doc.commit()
            elif p["kind"] == "box":
                self.canvas.delete(p["rect"])
            elif p["kind"] == "gather":   # the hexes gathered so far stay selected
                self.app.selection_changed()
            elif p["kind"] == "hud":
                self.hover_card.drag_end()
            elif p["kind"] in ("move", "path"):
                p["gesture"].end()
            elif p["kind"] == "image":
                self.handles.cancel()
        self.restore_cursor()

    def _on_double(self, e):
        # Tk sends the second press of a quick double-click here instead of to
        # <ButtonPress-1>. On the picked image layer's picture it starts crop mode
        # (11.11), with any tool. Only a plain Select double-click opens the details
        # window; anything else is handled as an ordinary press.
        if (not self.hover_card.contains(e.x, e.y) and self.handles.double(e)):
            if self.handles.drag is not None:   # a press in crop mode
                self._press = {"kind": "image"}
            return
        if (self.tool() != "select" or e.state & (SHIFT | MULTI_MASK)
                or self.hover_card.hit_header(e.x, e.y)
                or self.hover_card.fold_at(e.x, e.y) is not None):
            self._on_left_press(e)
            return
        h = self._hex(e)
        if h in self.app.doc.view_set:
            # The first click of a double-click may have toggled the hex off.
            if h not in self.app.selection.hexes:
                self.app.selection.set_many({h}, anchor=h)
                self.app.selection_changed()
            self.app.open_details_window([h])

    def _on_pan_press(self, e):
        self.canvas.focus_set()
        self._pan_last = (e.x, e.y)
        self._pan_from = (e.x, e.y)
        self._set_cursor("fleur")

    def _on_pan_drag(self, e):
        if self._pan_last is None:
            return
        lx, ly = self._pan_last
        self.pan_by(e.x - lx, e.y - ly)
        self._pan_last = (e.x, e.y)

    def _on_pan_release(self, e):
        self._pan_last = None
        self._end_pan()
        start, self._pan_from = self._pan_from, None
        if (self.tool() == "path" and start is not None
                and e.num == (2 if self.app.is_mac else 3)
                and abs(e.x - start[0]) + abs(e.y - start[1]) <= 4):
            # A right-click (no drag) on a route with the Route Tool: its menu (9.13),
            # within the route's click zone (10.08).
            p = route_at(self, e.x, e.y)
            if p is not None:
                path_menu(self, p, e)

    def _end_pan(self):
        # Nothing to redraw: panning already drew whatever came into view.
        self.restore_cursor()

    def _on_wheel(self, e):
        d = e.delta
        if d == 0:
            return
        steps = d / 120.0 if abs(d) >= 120 else (1.0 if d > 0 else -1.0)
        self._wheel(e, max(-3.0, min(3.0, steps)))

    def _wheel(self, e, steps):
        """Wheel up (steps > 0) zooms in. With Shift it steps through the strip of the
        Paintbrush (7.10), the Icon Stamp (9.04), or the Path tool's styles (9.13)
        instead: up goes back, down forward."""
        step = {"paint": self.app.step_swatch, "stamp": self.app.step_icon,
                "path": self.app.step_path_style}.get(self.tool())
        if e.state & SHIFT and step is not None:
            step(-1 if steps > 0 else 1)
            return
        self.zoom_to(self.size * (1.12 ** steps), e.x, e.y)

    # ------------------------------------------------------------ view
    def schedule_redraw(self, delay=0):
        if self._redraw_job is None:
            self._redraw_job = self.canvas.after(delay, self.redraw)

    def redraw(self):
        if self._redraw_job is not None:
            try:
                self.canvas.after_cancel(self._redraw_job)
            except tk.TclError:
                pass
            self._redraw_job = None
        if self.frozen:
            self._missed = True
            return
        self.view.pointy = self.app.doc.pointy
        self.renderer.redraw()
        self.link.draw()
        self.app.update_status()

    def fit_view(self, redraw=True, hexes=None):
        """Fit the view to the Scale on show (below the base, the big hex dived into),
        or to `hexes` of it (the small hexes of a big hex, 7.20)."""
        c = self.canvas
        w, h = self._open_width(), c.winfo_height()
        doc = self.app.doc
        cells = [x for x in hexes if x in doc.view_set] if hexes else doc.focus_hexes()
        if w < 20 or h < 20 or not cells:
            return
        x0, y0, x1, y1 = grid_bounds(cells, 1.0, doc.pointy)
        # Below the base Scale, leave room to see the big hexes around the one dived into,
        # when they are shown (7.22).
        m = self.px(90 if doc.sheet.scale > 0 and not doc.hide_around else 36)
        size = min((w - 2 * m) / max(1e-6, x1 - x0), (h - 2 * m) / max(1e-6, y1 - y0))
        self.set_size(size)
        self.center_view(redraw, cells)
        self._auto_fit = not hexes

    def center_view(self, redraw=True, cells=None):
        c = self.canvas
        w, h = self._open_width(), c.winfo_height()
        cells = cells or self.app.doc.focus_hexes()
        if w < 20 or h < 20 or not cells:
            return
        x0, y0, x1, y1 = grid_bounds(cells, self.size, self.app.doc.pointy)
        self.view.origin = [w / 2.0 - (x0 + x1) / 2.0, h / 2.0 - (y0 + y1) / 2.0]
        if redraw:
            self.redraw()

    def center_on(self, h, redraw=True):
        self._auto_fit = False
        c = self.canvas
        x, y = self.view.center(h)
        self.view.origin[0] += self._open_width() / 2.0 - x
        self.view.origin[1] += c.winfo_height() / 2.0 - y
        if redraw:
            self.redraw()

    def set_size(self, size):
        self.view.size = max(MIN_SIZE, min(MAX_SIZE, size))
        self.app.on_zoom_changed()

    def zoom_to(self, new_size, ax=None, ay=None):
        self._auto_fit = False
        new_size = max(MIN_SIZE, min(MAX_SIZE, new_size))
        if abs(new_size - self.size) < 1e-6:
            return
        if ax is None:
            ax, ay = self.canvas.winfo_width() / 2.0, self.canvas.winfo_height() / 2.0
        f = new_size / self.size
        o = self.view.origin
        self.view.origin = [ax + (o[0] - ax) * f, ay + (o[1] - ay) * f]
        self.set_size(new_size)
        self.renderer.scale(f, ax, ay)
        self.schedule_redraw(30)

    def zoom_by(self, factor):
        self.zoom_to(self.size * factor)

    def pan_by(self, dx, dy):
        if dx == 0 and dy == 0:
            return
        self._auto_fit = False
        self.renderer.move(dx, dy)
        if self._redraw_job is None:   # a zoom's redraw is coming anyway
            self.renderer.extend()

    def size_from_slider(self, log_value):
        self.zoom_to(math.exp(log_value))


def _modifier_bit(keysym, platform):
    """The event-state bit a modifier key sets (as shortcuts.modifiers reads it), or 0."""
    if keysym in ("Shift_L", "Shift_R"):
        return SHIFT
    if keysym in ("Control_L", "Control_R"):
        return 0x4
    if keysym in ("Alt_L", "Alt_R", "Option_L", "Option_R"):
        return {"mac": 0x10, "win": 0x20000}.get(platform, 0x8)
    if platform == "mac" and keysym in ("Meta_L", "Meta_R", "Command_L", "Command_R"):
        return 0x8
    if platform == "x11" and keysym in ("Meta_L", "Meta_R"):
        return 0x8   # X11 can report the Alt key as Meta (both are Mod1), on release too
    return 0
