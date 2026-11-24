"""The Path tool (9.13): draw rivers, roads and trails over the map.

Drag across the map: a Between path snaps corner to corner along the hexes' edges, a
Through path center to center. Going back over the last point takes it off; letting go
finishes the path (one undo step). A drag that starts on a path's end extends it, one
that ends on another path's end joins them. Shift+drag takes off the parts of paths it
crosses. Esc while dragging cancels. Right-click a path for Rename..., Change style and
Delete. The options row has the style strip (River, Stream, Road and Trail, then your
own, then the + that makes a new style) and the Between hexes / Through hexes switch,
which starts at the picked style's own placement. The document does the editing
(Document.draw_path, cut_paths...)."""

import math
import tkinter as tk
from tkinter import ttk

from ..colors import ERASE
from ..hexmath import hex_line
from ..model import EDIT_PATHS
from ..path_draw import MISSING_STYLE, near_segment
from ..paths import BETWEEN, THROUGH, corner_hexes, corner_neighbors, hex_corners, segments
from ..render import stroke_path
from .icon_images import icon_image, scale_of
from .swatch_strip import Strip
from .theme import ACCENT
from .tips import tip

KIND_NAMES = {BETWEEN: "Between hexes", THROUGH: "Through hexes"}
KIND_TIPS = {BETWEEN: "The next path runs along the hexes' edges, corner to corner, and "
                      "gives its tags to the hexes on both sides",
             THROUGH: "The next path runs through the hexes, center to center, and gives "
                      "its tags to the hexes it crosses"}
MAX_ROUTE = 60   # corners walked toward the pointer in one motion event, at most


def style_text(doc, st):
    """A style for the status bar and tooltips: its name, placement and tags."""
    tags = [doc.tags[t].name for t in st.tags if t in doc.tags]
    text = f"{st.name}  ({KIND_NAMES[st.placement].lower()}"
    text += ", built in)" if st.builtin else ")"
    return text + ("    tags: " + ", ".join(tags) if tags else "")


class PathStrip(Strip):
    """The path styles: the four built in, then yours and the map's; the + makes a new
    one (9.14), and right-click offers Edit style..., Rename... and Delete."""

    def __init__(self, parent, app, tooltips=False, on_add=None, max_width=None):
        super().__init__(parent, app, tooltips, on_add, "Make a new path style", max_width)
        for b in ("<Button-3>",) + (("<Button-2>",) if app.is_mac else ()):
            self.canvas.bind(b, lambda e: app.path_style_menu(self, e))

    def items(self):
        return self.app.doc.all_path_styles()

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
    """The Path tool's options row: the style strip, a divider and the placement switch."""

    def __init__(self, parent, app, style="Toolbar.TFrame", tooltips=True):
        super().__init__(parent, style=style)
        px = app.px
        for kind in (THROUGH, BETWEEN):   # packed from the right
            b = ttk.Radiobutton(self, text=KIND_NAMES[kind], value=kind,
                                variable=app.path_kind_var, takefocus=0)
            b.pack(side="right", padx=(px(8), 0))
            tip(b, KIND_TIPS[kind])
        ttk.Separator(self, orient="vertical").pack(side="right", fill="y", padx=(px(6), 0))
        self.strip = PathStrip(self, app, tooltips=tooltips, on_add=app.new_path_style)
        self.strip.pack(side="left")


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


def path_near(view, x, y, slack=None):
    """The newest path on the sheet whose line passes within a few pixels of (x, y)."""
    renderer, doc = view.renderer, view.app.doc
    for p in reversed(doc.sheet_paths()):
        pts = renderer.path_screen(p)
        st = doc.path_style(p.style) or MISSING_STYLE
        tol = (slack or view.px(6)) + st.width * view.size / 2
        if any(near_segment(x, y, *a, *b) <= tol for a, b in zip(pts, pts[1:])):
            return p
    return None


# ------------------------------------------------------------ gestures
class PathGesture:
    """Drawing one path: the points so far, drawn as a draft in the style's look."""

    def __init__(self, view, e):
        self.view = view
        app = view.app
        self.kind = app.path_kind_var.get()
        self.style = app.path_style
        p0 = snap(view, e.x, e.y, self.kind)
        self.points = [p0] if p0 is not None else []
        self.start = end_at(app.doc, self.kind, p0) if p0 is not None else None
        if self.start is not None:
            # Extending a path keeps its own style and draws in it.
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
        c.create_oval(x - r, y - r, x + r, y + r, outline=ACCENT, width=2,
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


class CutGesture:
    """Shift+drag: the steps of paths the pointer crosses are marked, and taken off
    when you let go (one undo step)."""

    def __init__(self, view, e):
        self.view = view
        self.last = (e.x, e.y)
        self.steps = set()
        self._mark(e.x, e.y)

    def _mark(self, x, y):
        view, doc = self.view, self.view.app.doc
        lx, ly = self.last
        n = max(1, int(math.hypot(x - lx, y - ly) / view.px(4)))
        samples = [(lx + (x - lx) * i / n, ly + (y - ly) * i / n) for i in range(n + 1)]
        added = False
        for p in doc.sheet_paths():
            pts = view.renderer.path_screen(p)
            st = doc.path_style(p.style) or MISSING_STYLE
            tol = view.px(6) + st.width * view.size / 2
            for step, a, b in zip(segments(p.kind, p.points), pts, pts[1:]):
                if step not in self.steps and any(
                        near_segment(sx, sy, *a, *b) <= tol for sx, sy in samples):
                    self.steps.add(step)
                    added = True
        self.last = (x, y)
        if added:
            self._draw()

    def drag(self, e):
        self._mark(e.x, e.y)

    def _draw(self):
        c, view, doc = self.view.canvas, self.view, self.view.app.doc
        c.delete("path-draft")
        w = max(2.0, view.px(3))
        for p in doc.sheet_paths():
            pts = view.renderer.path_screen(p)
            for step, a, b in zip(segments(p.kind, p.points), pts, pts[1:]):
                if step in self.steps:
                    c.create_line(*a, *b, fill=ERASE, width=w, capstyle="round",
                                  tags=("world", "path-draft"))
        c.tag_raise("path-draft")
        c.tag_raise("hud")

    def end(self):
        self.view.canvas.delete("path-draft")

    def drop(self, e):
        self.end()
        if self.steps:
            changed = self.view.app.doc.cut_paths(self.steps)
            if changed:
                self.view.app.flash_status("Cut path", ms=2000)


def can_draw(app):
    """Whether the mode allows drawing paths; says why not if it doesn't."""
    if app.doc.allows(EDIT_PATHS):
        return True
    app.explain_blocked(EDIT_PATHS)
    return False


def path_menu(view, p, e):
    """Right-click a path: Rename..., Change style, Delete."""
    app, doc = view.app, view.app.doc
    on = "normal" if doc.allows(EDIT_PATHS) else "disabled"
    menu = tk.Menu(view.canvas, tearoff=False)
    menu.add_command(label=doc.path_label(p), state="disabled")
    menu.add_separator()
    menu.add_command(label="Rename...", command=lambda: app.rename_path(p.id), state=on)
    styles = tk.Menu(menu, tearoff=False)
    choice = tk.StringVar(value=p.style)
    menu._choice = choice   # keep the variable alive while the menu is up
    for st in doc.all_path_styles():
        styles.add_radiobutton(label=st.name, value=st.id, variable=choice,
                               command=lambda sid=st.id: doc.restyle_path(p.id, sid))
    menu.add_cascade(label="Change style", menu=styles, state=on)
    menu.add_command(label="Delete", command=lambda: doc.delete_path(p.id), state=on)
    menu.tk_popup(e.x_root, e.y_root)
    return menu

