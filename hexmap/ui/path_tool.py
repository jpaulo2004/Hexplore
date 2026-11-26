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
from ..hexmath import hex_line, hex_range
from ..model import EDIT_PATHS
from ..path_draw import MISSING_STYLE, near_segment, widths
from ..paths import (BETWEEN, MAX_WIDTH, THROUGH, WAVY, corner_hexes, corner_neighbors,
                     hex_corners, segments)
from ..render import stroke_path
from .icon_images import icon_image, scale_of
from .swatch_strip import Strip
from .tips import tip
from . import theme

KIND_NAMES = {BETWEEN: "Between hexes", THROUGH: "Through hexes"}
KIND_TIPS = {BETWEEN: "The next route runs along the hexes' edges, corner to corner, and "
                      "gives its tags to the hexes on both sides",
             THROUGH: "The next route runs through the hexes, center to center, and gives "
                      "its tags to the hexes it crosses"}
MAX_ROUTE = 60   # corners walked toward the pointer in one motion event, at most


def style_text(doc, st):
    """A style for the status bar and tooltips: its name, placement and tags."""
    tags = [doc.tags[t].name for t in st.tags if t in doc.tags]
    text = f"{st.name}  ({KIND_NAMES[st.placement].lower()}"
    text += ", built in)" if st.builtin else ")"
    return text + ("    tags: " + ", ".join(tags) if tags else "")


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


# ------------------------------------------------------------ snapping
def snap(view, x, y, kind):
    """The point a pointer at canvas (x, y) snaps to: the hex under it (Through), or the
    nearest of that hex's corners (Between). None off the map."""
    doc = view.app.doc
    h = view.view.hex_at(x, y)
    if kind == THROUGH:
        return h if h in doc.view_set else None
    best = None
    for c in hex_corners(h):
        if not any(n in doc.view_set for n in corner_hexes(c)):
            continue
        cx, cy = corner_point(view, c)
        d = (cx - x) ** 2 + (cy - y) ** 2
        if best is None or d < best[0]:
            best = (d, c)
    return best[1] if best else None


def corner_point(view, c):
    pts = [view.view.center(h) for h in corner_hexes(c)]
    return sum(p[0] for p in pts) / 3.0, sum(p[1] for p in pts) / 3.0


def point_xy(view, kind, p):
    return view.view.center(p) if kind == THROUGH else corner_point(view, p)


def route(view, kind, a, b):
    """The points from a to b one step at a time (not counting a), for a fast drag."""
    if kind == THROUGH:
        return [h for h in hex_line(a, b)[1:] if h in view.app.doc.view_set]
    doc = view.app.doc
    tx, ty = corner_point(view, b)
    out, cur = [], a
    for _ in range(MAX_ROUTE):
        if cur == b:
            break
        here = corner_point(view, cur)
        dist = math.hypot(here[0] - tx, here[1] - ty)
        options = [n for n in corner_neighbors(cur)
                   if any(x in doc.view_set for x in corner_hexes(n))]
        if not options:
            break
        nxt = min(options, key=lambda n: math.hypot(corner_point(view, n)[0] - tx,
                                                    corner_point(view, n)[1] - ty))
        nx, ny = corner_point(view, nxt)
        if math.hypot(nx - tx, ny - ty) >= dist:
            break
        out.append(nxt)
        cur = nxt
    return out


def end_at(doc, kind, point, skip=None):
    """(path id, 0 or -1) of the newest path of this kind on the sheet with an end at
    `point`, or None."""
    for p in reversed(doc.sheet_paths()):
        if p.kind != kind or p.id == skip:
            continue
        if p.points[-1] == point:
            return (p.id, -1)
        if p.points[0] == point:
            return (p.id, 0)
    return None


# ------------------------------------------------------------ the click zone (10.08)
def click_zone(view):
    """How far from a route's line (its edge) the pointer may be and still be on the
    route: a quarter of a hex (the hex size), never less than 10 px at 100% display
    scale."""
    return max(view.px(10), view.size * 0.25)


def route_reach(style, size):
    """Half the width a route's line takes on screen (its border included), plus the
    swing of a wavy one: where its edge is, from the middle of the line."""
    w, border = widths(style, size)
    half = max(w, border) / 2.0
    return half + (max(1.0, size * 0.08) if style.line == WAVY else 0.0)


def candidates(view, x, y, zone):
    """The sheet's routes that could be within `zone` of (x, y): the ones touching the
    hexes around the pointer (`Document.paths_touching`), not every route on the map."""
    size = view.size
    # The widest a line's edge can be from its middle, and how many hexes away (by steps)
    # a route touching them could still pass that near: hex centers n steps apart are at
    # least 1.5 n sizes apart, and a touched hex's center is within a size of its line.
    reach = zone + MAX_WIDTH * size * 0.8 + 2 + size * 0.08
    rings = int(math.ceil(reach / (1.5 * size) + 1.34))
    return view.app.doc.paths_touching(hex_range(view.view.hex_at(x, y), rings))


def routes_near(view, x, y, zone=None):
    """[(distance from the line's edge, route)] for the routes on the sheet whose click
    zone (x, y) is in, the nearest first; among equals (the pointer on both lines) the
    newest, drawn on top, first."""
    doc, renderer = view.app.doc, view.renderer
    zone = click_zone(view) if zone is None else zone
    out = []
    for rank, p in enumerate(candidates(view, x, y, zone)):
        st = doc.path_style(p.style) or MISSING_STYLE
        reach = route_reach(st, view.size)
        far = zone + reach   # segments whose box is farther than this can't count
        best = None
        pts = renderer.path_screen(p)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            if (x < min(ax, bx) - far or x > max(ax, bx) + far
                    or y < min(ay, by) - far or y > max(ay, by) + far):
                continue
            d = near_segment(x, y, ax, ay, bx, by)
            if best is None or d < best:
                best = d
        if best is not None and best - reach <= zone:
            out.append((max(0.0, best - reach), -rank, p))
    out.sort(key=lambda t: (t[0], t[1]))
    return [(d, p) for d, _r, p in out]


def sections_near(view, x, y, zone=None):
    """The steps (frozensets of two points, as `paths.segments`) of the sheet's routes
    whose line is within the click zone of (x, y): what Erase's Alt+drag marks (10.09)."""
    doc, renderer = view.app.doc, view.renderer
    zone = click_zone(view) if zone is None else zone
    out = set()
    for p in candidates(view, x, y, zone):
        reach = route_reach(doc.path_style(p.style) or MISSING_STYLE, view.size)
        pts = renderer.path_screen(p)
        for step, (ax, ay), (bx, by) in zip(segments(p.kind, p.points), pts, pts[1:]):
            if near_segment(x, y, ax, ay, bx, by) - reach <= zone:
                out.add(step)
    return out


def route_at(view, x, y):
    """The route under the pointer (the nearer line where click zones overlap), or None."""
    hits = routes_near(view, x, y)
    return hits[0][1] if hits else None


def end_near(view, x, y):
    """(route, 0 or -1) when the pointer is on a route (its click zone) near one of its
    ends: within the zone of that end's point. Used to start extending it (10.08)."""
    zone = click_zone(view)
    for d, p in routes_near(view, x, y, zone):
        pts = view.renderer.path_screen(p)
        reach = zone + route_reach(view.app.doc.path_style(p.style) or MISSING_STYLE,
                                   view.size)
        ends = [(math.hypot(x - pts[i][0], y - pts[i][1]), i) for i in (-1, 0)]
        dist, i = min(ends)
        if dist <= reach:
            return p, i
    return None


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

