"""Route styles and route palettes (9.14, 10.07): the New route style window and
Edit > Route Palettes...

The window holds a style's name, color, width (a share of a hex), line (solid, dashed or
wavy), shape (gently curved or straight), border (on or off, in its own color),
placement (Between or Through hexes: where a new route in it runs) and the tags its
routes give the hexes they touch, with a live preview over a few hexes. Edit > Route
Palettes... is the manager, like Edit > Palettes: the four built-in route palettes
(read-only: Duplicate copies one, and editing one of their styles offers an editable
copy of the palette, as built-in palettes do, 8.08), then yours and the map's. Your
route palettes are kept for every map; maps carry copies of the ones their routes use.
Making and editing them is Paint's only, as palettes are."""

import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

from ..colors import CELL
from ..hexmath import corner_offsets, hex_to_pixel
from ..model import EDIT_PATH_STYLES, TagError
from ..paths import (BETWEEN, CURVED, DASHED, MAX_WIDTH, MIN_WIDTH, SCOPE_GLOBAL, SOLID, STRAIGHT,
                     THROUGH, WAVY, PathStyle, corner_hexes, corner_neighbors, corner_xy,
                     hex_corners)
from ..render import stroke_path
from .dialogs import Dialog, StringDialog
from .path_tool import KIND_NAMES
from .place import center_window
from .tag_checklist import TagPicker
from .tips import tip
from .widgets import Description, make_listbox
from . import theme

LINE_NAMES = {SOLID: "Solid", DASHED: "Dashed", WAVY: "Wavy"}
SHAPE_NAMES = {CURVED: "Gently curved", STRAIGHT: "Straight"}
RADIO_TIPS = {SOLID: "An unbroken line", DASHED: "A broken line, like a trail",
              WAVY: "A line that waves along the route",
              CURVED: "The route's corners rounded off, like a river",
              STRAIGHT: "Straight from point to point, like a road",
              BETWEEN: "New routes in this style run along the hexes' edges (the toolbar's "
                       "switch can still change it)",
              THROUGH: "New routes in this style run through the hexes' centers (the "
                       "toolbar's switch can still change it)"}
PREVIEW_HEXES = ((0, 1), (1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (0, 2), (1, 2), (2, 2),
                 (3, 1))
PREVIEW_THROUGH = ((0, 1), (1, 1), (2, 0), (3, 0))


def preview_points(kind, size, pointy):
    """A path across the preview's hexes, left to right, in map pixels: through their
    centers, or along their edges from corner to corner."""
    def center(h):
        return hex_to_pixel(h[0], h[1], size, pointy)
    if kind == THROUGH:
        return [center(h) for h in PREVIEW_THROUGH]
    inside = set(PREVIEW_HEXES)
    corners = {c for h in PREVIEW_HEXES for c in hex_corners(h)
               if sum(x in inside for x in corner_hexes(c)) >= 2}
    cur = min(corners, key=lambda c: corner_xy(c, center))
    path = [cur]
    while True:
        ahead = [c for c in corner_neighbors(cur) if c in corners and c not in path
                 and corner_xy(c, center)[0] > corner_xy(cur, center)[0]]
        if not ahead:
            return [corner_xy(c, center) for c in path]
        cur = max(ahead, key=lambda c: corner_xy(c, center)[0])
        path.append(cur)


class PathStyleDialog(Dialog):
    """New path style / Edit path style. The result is a dict of the style's values."""

    def __init__(self, app, title, style):
        super().__init__(app.root, title, app.px)
        self.app = app
        px = app.px
        doc = app.doc
        b = self.body
        self.name_var = tk.StringVar(value=style.name)
        self.color = style.color
        self.border_color = style.border_color
        self.width_var = tk.DoubleVar(value=style.width)
        self.line_var = tk.StringVar(value=style.line)
        self.shape_var = tk.StringVar(value=style.shape)
        self.border_var = tk.BooleanVar(value=style.border)
        self.placement_var = tk.StringVar(value=style.placement)
        self.tags = [t for t in style.tags if t in doc.tags]

        form = ttk.Frame(b)
        form.pack(side="left", fill="y")
        row = 0

        def label(text):
            ttk.Label(form, text=text).grid(row=row, column=0, sticky="w", padx=(0, px(10)),
                                            pady=px(3))
        label("Name")
        self.name_entry = ttk.Entry(form, textvariable=self.name_var, width=24)
        self.name_entry.grid(row=row, column=1, sticky="w")
        self.initial_focus = self.name_entry
        row += 1
        label("Color")
        cf = ttk.Frame(form)
        cf.grid(row=row, column=1, sticky="w")
        self.color_chip = tk.Canvas(cf, width=px(22), height=px(16), bg=self.color,
                                    highlightthickness=1, highlightbackground="#555")
        self.color_chip.pack(side="left")
        choose = ttk.Button(cf, text="Choose...", style="Small.TButton", takefocus=0,
                            command=self._choose_color)
        choose.pack(side="left", padx=(px(6), 0))
        tip(choose, "Pick the line's color")
        row += 1
        label("Width")
        wf = ttk.Frame(form)
        wf.grid(row=row, column=1, sticky="w")
        self.width_scale = ttk.Scale(wf, from_=MIN_WIDTH, to=MAX_WIDTH, length=px(140),
                                     variable=self.width_var, command=lambda v: self._changed())
        self.width_scale.pack(side="left")
        self.width_label = ttk.Label(wf, text="", width=11)
        self.width_label.pack(side="left", padx=(px(6), 0))
        tip(self.width_scale, "How wide the line is, as a share of a hex: it grows and "
                              "shrinks with the zoom")
        row += 1
        for text, var, names in (("Line", self.line_var, LINE_NAMES),
                                 ("Shape", self.shape_var, SHAPE_NAMES),
                                 ("Placement", self.placement_var, KIND_NAMES)):
            label(text)
            rf = ttk.Frame(form)
            rf.grid(row=row, column=1, sticky="w")
            for value, name in names.items():
                r = ttk.Radiobutton(rf, text=name, value=value, variable=var, takefocus=0,
                                    command=self._changed)
                r.pack(side="left", padx=(0, px(8)))
                tip(r, RADIO_TIPS[value])
            row += 1
        label("Border")
        bf = ttk.Frame(form)
        bf.grid(row=row, column=1, sticky="w")
        ttk.Checkbutton(bf, text="On", variable=self.border_var, takefocus=0,
                        command=self._changed).pack(side="left")
        self.border_chip = tk.Canvas(bf, width=px(22), height=px(16), bg=self.border_color,
                                     highlightthickness=1, highlightbackground="#555")
        self.border_chip.pack(side="left", padx=(px(8), 0))
        choose = ttk.Button(bf, text="Choose...", style="Small.TButton", takefocus=0,
                            command=self._choose_border)
        choose.pack(side="left", padx=(px(6), 0))
        tip(choose, "Pick the border's color (it turns the border on)")
        row += 1
        label("Tags")
        # The tag checklist, ticks only (10.03); the ticks apply on OK.
        self.tag_picker = TagPicker(form, app, self.tags, height=6, wrap=px(300))
        self.tag_picker.grid(row=row, column=1, sticky="ew")
        row += 1
        Description(form, app, "path_style_tags",
                    "Tags its routes give the hexes they touch.",
                    wrap=px(300),
                    more="A route through hexes gives them to the hexes it crosses; one "
                         "between hexes to the hexes on both sides of its edges. Like any "
                         "tag they count for rules, Find, names, fields, movement and "
                         "elevation, and can be blocked on a hex.").grid(
            row=row, column=1, sticky="w", pady=(px(2), 0))

        side = ttk.Frame(b)
        side.pack(side="left", fill="y", padx=(px(16), 0))
        ttk.Label(side, text="Preview", style="Sub.TLabel").pack(anchor="w")
        self.preview = tk.Canvas(side, width=px(230), height=px(150), bg=theme.MAP_BG,
                                 highlightthickness=0)
        self.preview.pack(pady=(px(4), 0))
        tip(self.preview, "The style over a few hexes, at about the size they show on the map")
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())
        self._changed()

    # ------------------------------------------------------------ values
    def values(self):
        return {"name": self.name_var.get(), "color": self.color,
                "width": round(float(self.width_var.get()), 3), "line": self.line_var.get(),
                "shape": self.shape_var.get(), "border": bool(self.border_var.get()),
                "border_color": self.border_color, "placement": self.placement_var.get(),
                "tags": self.tag_picker.value()}

    def style(self):
        v = self.values()
        return PathStyle("ps_preview", v.pop("name"), **v)

    def _changed(self):
        self.width_label.configure(text=f"{float(self.width_var.get()):.2f} of a hex")
        self.color_chip.configure(bg=self.color)
        self.border_chip.configure(bg=self.border_color)
        self._draw_preview()

    def _draw_preview(self):
        c, px = self.preview, self.px
        c.delete("all")
        size, pointy = px(26), self.app.doc.pointy
        corners = corner_offsets(size, pointy)
        polys = [[(x + dx, y + dy) for dx, dy in corners]
                 for x, y in (hex_to_pixel(h[0], h[1], size, pointy) for h in PREVIEW_HEXES)]
        xs = [x for poly in polys for x, _ in poly]
        ys = [y for poly in polys for _, y in poly]
        # The hexes in the middle of the preview.
        ox = (int(c.cget("width")) - (max(xs) + min(xs))) / 2
        oy = (int(c.cget("height")) - (max(ys) + min(ys))) / 2
        for poly in polys:
            c.create_polygon([v for x, y in poly for v in (ox + x, oy + y)], fill=CELL,
                             outline=theme.MAP_BG, width=2)
        st = self.style()
        pts = [(ox + x, oy + y) for x, y in preview_points(st.placement, size, pointy)]
        stroke_path(c, pts, st, size)

    # ------------------------------------------------------------ colors and tags
    def _choose_color(self):
        got = colorchooser.askcolor(color=self.color, parent=self, title="Route color")
        if got and got[1]:
            self.color = str(got[1]).lower()
            self._changed()

    def _choose_border(self):
        got = colorchooser.askcolor(color=self.border_color, parent=self,
                                    title="Border color")
        if got and got[1]:
            self.border_color = str(got[1]).lower()
            self.border_var.set(True)
            self._changed()

    def ok(self):
        if not self.name_var.get().strip():
            self.name_var.set("Route")
        self.result = self.values()
        self.close()


# ------------------------------------------------------------ the app's actions
def editable_palette(app, pid, title, what):
    """The route palette `pid` if it is yours; for a built-in one, an editable copy
    (8.08), made after asking ("Overworld Routes (copy)") and put on show. None if the
    user says no."""
    doc = app.doc
    pal = doc.route_palette(pid)
    if pal is None or not pal.builtin:
        return pal
    name = f"{pal.name} (copy)"
    if not messagebox.askyesno(title, f"“{pal.name}” is built in, so it can't change.\n\n"
                                      f"Make an editable copy, “{name}”, and {what} there?",
                               parent=app.root):
        return None
    copy = doc.duplicate_route_palette(pal.id, name=name)
    app.use_route_palette(copy, pick=False)
    return doc.route_palette(copy)


def new_style(app, pid=None):
    """The + at the end of the style strip (or New style... in Edit > Route Palettes...):
    the New route style window for the palette on show (or `pid`), starting from the
    style picked; OK adds it at the end of that palette's strip and picks it. A built-in
    palette first offers an editable copy (10.07)."""
    if not _can_edit(app):
        return None
    doc = app.doc
    pal = editable_palette(app, pid or app.route_palette, "New route style",
                           "add the new style")
    if pal is None:
        return None
    base = doc.path_style(app.path_style) or doc.all_path_styles()[0]
    start = base.copy()
    start.name, start.tags = "New style", []
    got = PathStyleDialog(app, "New route style", start).show()
    if got is None:
        return None
    sid = doc.create_path_style(got.pop("name"), pal.id, **got)
    app.use_route_palette(pal.id, pick=False)
    app.set_path_style(sid)
    app.show_path_style(sid)
    return sid


def _copy_of(app, pal, st):
    """A built-in style's twin in an editable copy of its palette: the copy you made
    before ("Overworld Routes (copy)", when it still has a style of that name), or a new
    one, made after asking. None if the user says no."""
    doc = app.doc
    name = f"{pal.name} (copy)"
    for mine in doc.route_palettes:
        if mine.name == name:
            same = next((x for x in mine.styles if x.name == st.name), None)
            if same is not None:
                return mine, same
    if not app.confirm("path_style_copy", "Built-in style",
                       f"“{st.name}” is in {pal.name}, which is built in and can't "
                       f"change. Make an editable copy, “{name}”, and edit its "
                       f"{st.name} there?", "Make a copy"):
        return None
    copy = doc.route_palette(doc.duplicate_route_palette(pal.id, name=name))
    return copy, copy.styles[pal.styles.index(st)]


def edit_style(app, sid):
    """Edit a style: every route drawn with it changes. A built-in one is edited in an
    editable copy of its palette (8.08), which goes on show; the copy's twin is picked
    if the built-in one was."""
    if not _can_edit(app):
        return
    doc = app.doc
    st, pal = doc.path_style(sid), doc.route_palette_of(sid)
    if st is None:
        return
    if pal.builtin:
        got = _copy_of(app, pal, st)
        if got is None:
            return
        pal, twin = got
        app.use_route_palette(pal.id, pick=False)
        if app.path_style == sid:
            app.set_path_style(twin.id, pick_tool=False)
        sid, st = twin.id, twin
    got = PathStyleDialog(app, "Edit route style", st).show()
    if got is not None:
        doc.update_path_style(sid, **got)


def rename_style(app, sid, parent=None):
    doc = app.doc
    st = doc.path_style(sid)
    if st is None or st.builtin or not _can_edit(app):
        return
    name = StringDialog(parent or app.root, app.px, "Rename route style", "Style name:",
                        st.name).show()
    if name is not None and name.strip():
        doc.rename_path_style(sid, name)


def delete_style(app, sid):
    """Delete one of your styles. When routes use it, it asks first: they are drawn as
    River from then on (one undo step)."""
    doc = app.doc
    st = doc.path_style(sid)
    if st is None or st.builtin or not _can_edit(app):
        return
    n = doc.path_style_usage(sid)
    if n:
        what = "1 route uses" if n == 1 else f"{n} routes use"
        if not app.confirm("delete_path_style", "Delete route style",
                           f"{what} “{st.name}”. Delete it? They will be drawn "
                           "as River (built in) from then on, without its tags. Undo puts "
                           "it back.", "Delete"):
            return
    doc.delete_path_style(sid)


def _can_edit(app):
    if app.doc.allows(EDIT_PATH_STYLES):
        return True
    app.explain_blocked(EDIT_PATH_STYLES)
    return False


def style_menu(app, strip, e):
    """Right-click a style in the strip: Edit style..., Rename..., Delete."""
    i = strip._index(e)
    if i is None:
        return
    st = strip.items()[i]
    on = "normal" if app.doc.allows(EDIT_PATH_STYLES) else "disabled"
    own = on if not st.builtin else "disabled"
    menu = tk.Menu(strip, tearoff=False)
    menu.add_command(label="Edit style...", command=lambda: edit_style(app, st.id), state=on)
    menu.add_command(label="Rename...", command=lambda: rename_style(app, st.id), state=own)
    menu.add_command(label="Delete", command=lambda: delete_style(app, st.id), state=own)
    menu.tk_popup(e.x_root, e.y_root)
    return menu


def look_text(st):
    """A style's look in words, for the manager: "wavy, gently curved, 14%, border"."""
    out = f"{LINE_NAMES[st.line].lower()}, {SHAPE_NAMES[st.shape].lower()}, " \
          f"{round(st.width * 100)}%"
    return out + (", border" if st.border else "")


class RoutePalettesWindow(tk.Toplevel):
    """Edit > Route Palettes... (10.07), a manager like Edit > Palettes: the route
    palettes at the left (the four built in, read-only; then yours; then the ones that
    came with the map) to use, make, duplicate, rename, reorder and delete; the chosen
    one's styles at the right to add, edit, rename, reorder and remove. Paint only."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.doc = app.doc
        px = app.px
        self.title("Route Palettes")
        self.configure(bg=theme.PANEL)
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        app.bind_shortcuts(self)
        self._ids = []
        self._images = []
        outer = ttk.Frame(self, padding=(px(16), px(14)))
        outer.pack(fill="both", expand=True)
        Description(outer, app, "route_palettes_window",
                    "The Route Tool's palettes: four built in, then yours.", wrap=px(620),
                    more="Yours are kept for every map; a map carries copies of the route "
                         "palettes its routes use. Editing a style changes every route drawn "
                         "with it. Built-in palettes can't change: Duplicate makes a copy, "
                         "and editing one of their styles offers one.").pack(
            anchor="w", pady=(0, px(8)))
        body = ttk.Frame(outer)
        body.pack(fill="both", expand=True)

        left = ttk.Frame(body)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Route palettes", style="Sub.TLabel").pack(anchor="w")
        self.list = make_listbox(left, app.fonts, height=12, width=34, selectmode="browse")
        self.list.pack(fill="y", expand=True, pady=(px(3), px(6)))
        self.list.bind("<<ListboxSelect>>", lambda e: self._show())
        self.list.bind("<Double-1>", lambda e: self._use())
        tip(self.list, "Double-click a route palette to show it in the Route Tool's strip")
        grid = ttk.Frame(left)
        grid.pack(fill="x")
        self.buttons = {}
        for i, (text, cmd, hint) in enumerate((
                ("Use", self._use, "Show the chosen route palette in the Route Tool's strip"),
                ("New...", self._new, "Make an empty route palette of your own"),
                ("Duplicate", self._duplicate, "Make an editable copy of the chosen palette"),
                ("Rename...", self._rename, "Rename the chosen palette"),
                ("Up", lambda: self._move(-1), "Move the chosen palette up the list"),
                ("Down", lambda: self._move(1), "Move the chosen palette down the list"),
                ("Delete", self._delete, "Delete the chosen palette"))):
            b = ttk.Button(grid, text=text, style="Small.TButton", takefocus=0, command=cmd)
            b.grid(row=i // 4, column=i % 4, sticky="ew", padx=(0, px(4)), pady=(0, px(4)))
            tip(b, hint)
            self.buttons[text] = b
        self.keep_btn = ttk.Button(left, text="Keep in my route palettes",
                                   style="Small.TButton", command=self._keep, takefocus=0)
        self.keep_btn.pack(anchor="w")
        tip(self.keep_btn, "This palette came with the map: keep it among yours, for every map")

        right = ttk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(px(18), 0))
        self.title_label = ttk.Label(right, text="", style="Title.TLabel")
        self.title_label.pack(anchor="w")
        self.note = ttk.Label(right, text="", style="Hint.TLabel", wraplength=px(440),
                              justify="left")
        self.note.pack(anchor="w", pady=(px(2), px(6)))
        tf = ttk.Frame(right)
        tf.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tf, columns=("look", "runs", "tags", "routes"),
                                 show="tree headings", height=12, selectmode="browse")
        for col, text, width in (("#0", "Style", 150), ("look", "Look", 170),
                                 ("runs", "Runs", 110), ("tags", "Tags", 120),
                                 ("routes", "Routes", 60)):
            self.tree.heading(col, text=text, anchor="w")
            self.tree.column(col, width=px(width), stretch=col in ("#0", "tags"))
        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self._edit())
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._sync())
        tip(self.tree, "Double-click a style to edit it")
        row = ttk.Frame(right)
        row.pack(fill="x", pady=(px(6), 0))
        for text, cmd, hint in (
                ("New style...", lambda: new_style(self.app, self._pid()),
                 "Make a new route style at the end of this palette"),
                ("Edit...", self._edit, "Edit the chosen style (a built-in one offers a copy)"),
                ("Rename...", self._rename_style, "Rename the chosen style"),
                ("Remove", self._remove, "Delete the chosen style"),
                ("Up", lambda: self._move_style(-1), "Move the chosen style left in the strip"),
                ("Down", lambda: self._move_style(1),
                 "Move the chosen style right in the strip")):
            b = ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0)
            b.pack(side="left", padx=(0, px(4)))
            tip(b, hint)
            self.buttons["style " + text] = b
        close = ttk.Button(outer, text="Close", command=self.close)
        close.pack(anchor="e", pady=(px(12), 0))
        tip(close, "Close this window (Esc)")
        self.refresh(select=app.route_palette)
        center_window(self, app.root)

    # ------------------------------------------------------------ state
    def _pid(self):
        sel = self.list.curselection()
        return self._ids[sel[0]] if sel and sel[0] < len(self._ids) else None

    def selected(self):
        pid = self._pid()
        return self.doc.route_palette(pid) if pid else None

    def chosen(self):
        """The chosen style's id, or None."""
        sel = self.tree.selection()
        return sel[0] if sel else None

    def refresh(self, select=None):
        if not self.winfo_exists():
            return
        doc = self.doc
        keep = select or self._pid() or self.app.route_palette
        self.list.delete(0, "end")
        self._ids = []
        for p in doc.all_route_palettes():
            suffix = "  (built-in)" if p.builtin else ("" if p.scope == SCOPE_GLOBAL
                                                       else "  (this map only)")
            mark = "▸ " if p.id == self.app.route_palette else "   "
            self.list.insert("end", f"{mark}{p.name}{suffix}")
            if p.builtin:
                self.list.itemconfigure("end", foreground=theme.MUTED)
            self._ids.append(p.id)
        if keep in self._ids:
            self.list.selection_set(self._ids.index(keep))
            self.list.see(self._ids.index(keep))
        self._show()

    def _show(self):
        pal = self.selected()
        tree = self.tree
        keep = self.chosen() or self.app.path_style
        tree.delete(*tree.get_children())
        self._images = []
        if pal is None:
            self._sync()
            return
        doc = self.doc
        self.title_label.configure(text=pal.name)
        if pal.builtin:
            note = ("Built-in route palettes can't be changed. Duplicate this one to make "
                    "your own copy.")
        elif pal.scope != SCOPE_GLOBAL:
            note = ("This route palette came with the map and isn't among yours yet. "
                    "'Keep in my route palettes' adds it.")
        else:
            note = ("Your route palette. It is kept for every map, and maps whose routes "
                    "use it carry a copy.")
        self.note.configure(text=note)
        for st in pal.styles:
            img = self.app.swatches.get(st.color)
            self._images.append(img)
            tags = ", ".join(doc.tags[t].name for t in st.tags if t in doc.tags)
            n = doc.path_style_usage(st.id)
            tree.insert("", "end", iid=st.id, text=" " + st.name, image=img,
                        values=(look_text(st), KIND_NAMES[st.placement], tags, n or ""))
        if keep and tree.exists(keep):
            tree.selection_set(keep)
            tree.see(keep)
        self._sync()

    def _sync(self):
        pal = self.selected()
        own = pal is not None and not pal.builtin
        st = self.doc.path_style(self.chosen()) if self.chosen() else None
        for name in ("Rename...", "Up", "Down", "Delete"):
            self.buttons[name].state(["!disabled"] if own else ["disabled"])
        self.buttons["Use"].state(["!disabled"] if pal is not None else ["disabled"])
        self.buttons["Duplicate"].state(["!disabled"] if pal is not None else ["disabled"])
        self.keep_btn.state(["!disabled"] if own and pal.scope != SCOPE_GLOBAL
                            else ["disabled"])
        self.buttons["style New style..."].state(["!disabled"] if own else ["disabled"])
        self.buttons["style Edit..."].state(["!disabled"] if st is not None else ["disabled"])
        for name in ("Rename...", "Remove", "Up", "Down"):
            self.buttons["style " + name].state(["!disabled"] if own and st is not None
                                                else ["disabled"])

    def _run(self, fn, *args):
        try:
            return fn(*args)
        except TagError as exc:
            messagebox.showerror("Route palettes", str(exc), parent=self)
            return None

    # ------------------------------------------------------------ palettes
    def _use(self):
        pid = self._pid()
        if pid:
            self.app.use_route_palette(pid)
            self.refresh()

    def _new(self):
        name = StringDialog(self, self.app.px, "New route palette", "Palette name:",
                            "My routes").show()
        if name is not None and name.strip():
            pid = self._run(self.doc.create_route_palette, name)
            if pid:
                self.refresh(select=pid)

    def _duplicate(self):
        pid = self._pid()
        if pid:
            new = self._run(self.doc.duplicate_route_palette, pid)
            if new:
                self.refresh(select=new)

    def _rename(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        name = StringDialog(self, self.app.px, "Rename route palette", "Palette name:",
                            pal.name).show()
        if name is not None and name.strip():
            self._run(self.doc.rename_route_palette, pal.id, name)

    def _move(self, delta):
        pid = self._pid()
        if pid:
            self._run(self.doc.move_route_palette, pid, delta)
            self.refresh(select=pid)

    def _delete(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        n = self.doc.route_palette_usage(pal.id)
        what = (f"{'1 route uses' if n == 1 else f'{n} routes use'} its styles; they will be "
                "drawn as River (built in) from then on. " if n else "")
        if not self.app.confirm("delete_route_palette", "Delete route palette",
                                f"Delete “{pal.name}”? {what}Undo puts it back.", "Delete"):
            return
        self._run(self.doc.delete_route_palette, pal.id)

    def _keep(self):
        pid = self._pid()
        if pid:
            self._run(self.doc.promote_route_palette, pid)

    # ------------------------------------------------------------ styles
    def _edit(self):
        sid = self.chosen()
        if sid:
            edit_style(self.app, sid)

    def _rename_style(self):
        sid = self.chosen()
        if sid:
            rename_style(self.app, sid, self)

    def _remove(self):
        sid = self.chosen()
        if sid:
            delete_style(self.app, sid)

    def _move_style(self, delta):
        sid = self.chosen()
        if sid:
            self._run(self.doc.move_path_style, sid, delta)

    def close(self):
        self.app.route_palettes_window = None
        self.destroy()
