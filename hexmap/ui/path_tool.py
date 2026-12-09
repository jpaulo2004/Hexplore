"""The Route Tool (9.13, 10.08): draw rivers, roads and trails over the map. It only
draws: routes are erased with Erase (10.09).

Drag across the map: a Between route snaps corner to corner along the hexes' edges, a
Through route center to center. Going back over the last point takes it off; letting go
finishes the route (one undo step). A drag that starts on a route's end (within its
click zone) extends it, in its own kind and style; one that ends on another route's end
joins them. Esc while dragging cancels. Right-click a route for its name, Rename... and
Change style. The route under the pointer lights up. The options row has the route
palette dropdown and the strip of its styles (10.07, then the + that makes a new style)
and the Between hexes / Through hexes switch, which starts at the picked style's own
placement. The document does the editing (Document.draw_path...).

The click zone (10.08): a route is under the pointer within a quarter of a hex of its
line's edge, never less than 10 px at 100% display scale; where zones overlap the
nearer line wins. Only the routes touching hexes near the pointer are looked at."""

import math
import tkinter as tk
from tkinter import ttk

from ..colors import ERASE
from ..model import EDIT_PATHS
from ..path_draw import MISSING_STYLE
from ..paths import BETWEEN, THROUGH, segments
from ..render import stroke_path
# The geometry and the words are route_hits' (13.04: the engine uses them too); the old
# screen's other modules and tests import them from here as before.
from ..route_hits import (KIND_NAMES, KIND_TIPS, MAX_ROUTE, candidates,  # noqa: F401
                          click_zone, corner_point, end_at, end_near, point_xy, route,
                          route_at, route_reach, routes_near, sections_near, snap,
                          style_text)
from .icon_images import icon_image, scale_of
from .swatch_strip import Strip
from .tips import tip
from . import theme


class PathStrip(Strip):
    """The styles of the route palette on show (10.07); the + makes a new one (9.14),
    and right-click offers Edit style..., Rename... and Delete."""

    def __init__(self, parent, app, tooltips=False, on_add=None, max_width=None):
        super().__init__(parent, app, tooltips, on_add, "Make a new route style", max_width)
        for b in ("<Button-3>",) + (("<Button-2>",) if app.is_mac else ()):
            self.canvas.bind(b, lambda e: app.path_style_menu(self, e))

    def items(self):
        return self.app.route_styles()

    def draw_item(self, i, st, x, tag):
        c, s = self.canvas, self.s
        w = int(s * 1.5)
        if st.id == self.app.path_style:   # the picked one, framed (icon path-picked, 9.17)
            c.create_image(x, 0, anchor="nw", tags=(tag,), image=icon_image(
                "path-picked", scale_of(self.app.px), master=c, bg=c.cget("bg")))
        pts = [(x + s * 0.2, s * 0.68), (x + w * 0.45, s * 0.32), (x + w - s * 0.2, s * 0.62)]
        stroke_path(c, pts, st, s * 0.6, (tag,))
        return w

    def text(self, st):
        return style_text(self.app.doc, st)

    def pick(self, i, st):
        self.app.set_path_style(st.id)


class PathBar(ttk.Frame):
    """The Route Tool's options row (10.07), like the Swatch Tool's: the route palette
    dropdown (Paint's ends with Edit route palettes...), the strip of its styles with the
    + at the end, a divider and the placement switch."""

    def __init__(self, parent, app, style="Toolbar.TFrame", tooltips=True, edit_entry=True,
                 width=11):
        super().__init__(parent, style=style)
        px = app.px
        self.app = app
        self.edit_entry = edit_entry
        self._ids = []
        self.palette_cb = ttk.Combobox(self, state="readonly", width=width, takefocus=0)
        self.palette_cb.pack(side="left", padx=(0, px(6)))
        self.palette_cb.bind("<<ComboboxSelected>>", self._pick)
        tip(self.palette_cb, "The route palette the strip shows" + (
            "; Edit route palettes... is at the end of the list" if edit_entry else ""))
        for kind in (THROUGH, BETWEEN):   # packed from the right
            b = ttk.Radiobutton(self, text=KIND_NAMES[kind], value=kind,
                                variable=app.path_kind_var, takefocus=0)
            b.pack(side="right", padx=(px(8), 0))
            tip(b, KIND_TIPS[kind])
        ttk.Separator(self, orient="vertical").pack(side="right", fill="y", padx=(px(6), 0))
        self.strip = PathStrip(self, app, tooltips=tooltips, on_add=app.new_path_style)
        self.strip.pack(side="left")

    def refresh(self):
        """The dropdown's palettes and the one on show, and the strip."""
        app = self.app
        pals = app.doc.all_route_palettes()
        self._ids = [p.id for p in pals]
        self.palette_cb.configure(values=[p.name for p in pals] + (
            ["Edit route palettes..."] if self.edit_entry else []))
        if app.route_palette in self._ids:
            self.palette_cb.current(self._ids.index(app.route_palette))
        self.strip.redraw()

    def _pick(self, e):
        self.palette_cb.selection_clear()
        i = self.palette_cb.current()
        self.app.map_view.canvas.focus_set()
        if 0 <= i < len(self._ids):
            self.app.use_route_palette(self._ids[i])
        else:   # Edit route palettes...: the name on show goes back
            self.refresh()
            self.app.open_route_palettes()


# ------------------------------------------------------------ gestures
class PathGesture:
    """Drawing one route: the points so far, drawn as a draft in the style's look. A
    press on a route near its end extends that route, in its kind and style."""

    def __init__(self, view, e):
        self.view = view
        app = view.app
        self.kind = app.path_kind_var.get()
        self.style = app.path_style
        on_end = end_near(view, e.x, e.y)
        if on_end is not None:
            p, i = on_end
            self.kind, self.style = p.kind, p.style
            self.points, self.start = [p.points[i]], (p.id, i)
        else:
            p0 = snap(view, e.x, e.y, self.kind)
            self.points = [p0] if p0 is not None else []
            self.start = end_at(app.doc, self.kind, p0) if p0 is not None else None
            if self.start is not None:
                # Extending a route keeps its own style and draws in it.
                self.style = app.doc.paths[self.start[0]].style
        self._draw()

    def drag(self, e):
        p = snap(self.view, e.x, e.y, self.kind)
        if p is None:
            return
        if not self.points:
            self.points = [p]
            self.start = end_at(self.view.app.doc, self.kind, p)
            self._draw()
            return
        if p == self.points[-1]:
            return
        for q in route(self.view, self.kind, self.points[-1], p):
            if len(self.points) >= 2 and q == self.points[-2]:
                self.points.pop()   # going back over the last point takes it off
            elif q != self.points[-1]:
                self.points.append(q)
        self._draw()

    def _draw(self):
        c = self.view.canvas
        c.delete("path-draft")
        if not self.points:
            return
        doc = self.view.app.doc
        st = doc.path_style(self.style) or MISSING_STYLE
        pts = [point_xy(self.view, self.kind, p) for p in self.points]
        if len(pts) >= 2:
            stroke_path(c, pts, st, self.view.size, ("world", "path-draft"))
        r = self.view.px(4)
        x, y = pts[-1]
        c.create_oval(x - r, y - r, x + r, y + r, outline=theme.ACCENT, width=2,
                      tags=("world", "path-draft"))
        c.tag_raise("path-draft")
        c.tag_raise("hud")

    def end(self):
        self.view.canvas.delete("path-draft")

    def drop(self, e):
        self.end()
        app = self.view.app
        doc = app.doc
        if len(self.points) < 2:
            return None
        end = end_at(doc, self.kind, self.points[-1],
                     skip=self.start[0] if self.start else None)
        pid = doc.draw_path(self.kind, self.points, self.style, self.start, end)
        if pid is not None:
            app.flash_status(f"{doc.next_undo().label}: {doc.path_label(doc.paths[pid])}",
                             ms=2500)
        return pid


class RouteEraseGesture:
    """Erase with Alt held (10.09): routes only. A press and release on one spot (moving
    less than DRAG_SLOP) deletes the whole route under the pointer ("Delete route");
    anything longer is a drag that marks, in the erase color, every section whose line
    is within the click zone of its track, and takes them off on release ("Erase route
    sections"), splitting a route where a middle part goes. Esc cancels. Hexes are left
    alone."""

    DRAG_SLOP = 4   # px at 100% display scale, as the Select tool's click and drag

    def __init__(self, view, e):
        self.view = view
        self.start = (e.x, e.y)
        self.last = (e.x, e.y)
        self.dragging = False
        self.steps = set()
        self._drawn = 0   # how many marked sections are drawn

    def drag(self, e):
        view = self.view
        if not self.dragging:
            if math.hypot(e.x - self.start[0], e.y - self.start[1]) < view.px(self.DRAG_SLOP):
                return
            self.dragging = True
            view.renderer.light_route(None, ERASE)
            self.steps |= sections_near(view, *self.start)
        # Every few pixels along the track, so a fast drag misses nothing.
        lx, ly = self.last
        n = max(1, int(math.hypot(e.x - lx, e.y - ly) / view.px(4)))
        for i in range(1, n + 1):
            self.steps |= sections_near(view, lx + (e.x - lx) * i / n,
                                        ly + (e.y - ly) * i / n)
        self.last = (e.x, e.y)
        if len(self.steps) != self._drawn:
            self._draw()

    def _draw(self):
        """The marked sections, in the erase color, over the routes."""
        view, doc = self.view, self.view.app.doc
        c = view.canvas
        c.delete("path-draft")
        for p in doc.sheet_paths():
            pts = view.renderer.path_screen(p)
            st = doc.path_style(p.style) or MISSING_STYLE
            w = max(view.px(3), 2 * route_reach(st, view.size))
            for step, a, b in zip(segments(p.kind, p.points), pts, pts[1:]):
                if step in self.steps:
                    c.create_line(*a, *b, fill=ERASE, width=w, capstyle="round",
                                  tags=("world", "path-draft"))
        c.tag_raise("path-draft")
        c.tag_raise("hud")
        self._drawn = len(self.steps)

    def end(self):
        self.view.canvas.delete("path-draft")

    def drop(self, e):
        self.end()
        app = self.view.app
        if self.dragging:
            if self.steps and app.doc.cut_paths(self.steps):
                app.flash_status("Erase route sections", ms=2000)
            return
        p = route_at(self.view, *self.start)
        if p is None:
            app.flash_status("No route under the pointer", ms=2500)
        elif app.doc.delete_path(p.id):
            app.flash_status(f"Delete route: {app.doc.path_label(p)}", ms=2500)


def can_draw(app):
    """Whether the mode allows drawing paths; says why not if it doesn't."""
    if app.doc.allows(EDIT_PATHS):
        return True
    app.explain_blocked(EDIT_PATHS)
    return False


def path_menu(view, p, e):
    """Right-click a route: its name, Rename... and Change style (routes are deleted with
    Erase, 10.08)."""
    app, doc = view.app, view.app.doc
    on = "normal" if doc.allows(EDIT_PATHS) else "disabled"
    menu = tk.Menu(view.canvas, tearoff=False)
    menu.add_command(label=doc.path_label(p), state="disabled")
    menu.add_separator()
    menu.add_command(label="Rename...", command=lambda: app.rename_path(p.id), state=on)
    styles = tk.Menu(menu, tearoff=False)
    choice = tk.StringVar(value=p.style)
    menu._choice = choice   # keep the variable alive while the menu is up
    for pal in doc.all_route_palettes():   # a submenu per route palette (10.06)
        sub = tk.Menu(styles, tearoff=False)
        for st in pal.styles:
            sub.add_radiobutton(label=st.name, value=st.id, variable=choice,
                                command=lambda sid=st.id: doc.restyle_path(p.id, sid))
        styles.add_cascade(label=pal.name, menu=sub,
                           state="normal" if pal.styles else "disabled")
    menu.add_cascade(label="Change style", menu=styles, state=on)
    menu.tk_popup(e.x_root, e.y_root)
    return menu

