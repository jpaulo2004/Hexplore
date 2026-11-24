"""Path styles (9.14): the New path style window and Edit > Path Styles...

The window holds a style's name, color, width (a share of a hex), line (solid, dashed or
wavy), shape (gently curved or straight), border (on or off, in its own color),
placement (Between or Through hexes: where a new path in it runs) and the tags its
paths give the hexes they touch, with a live preview over a few hexes. Edit > Path
Styles... lists the styles: the four built in (read-only: editing one offers a copy, as
built-in palettes do, 8.08), then yours and the map's, to make, edit, rename,
duplicate, reorder and delete. Your styles are kept for every map; maps carry copies of
the ones they use. Making and editing styles is Paint's only, as palettes are."""

import tkinter as tk
from tkinter import colorchooser, ttk

from ..colors import CELL, CANVAS_BG
from ..hexmath import corner_offsets, hex_to_pixel
from ..model import EDIT_PATH_STYLES, TagError
from ..paths import (BETWEEN, CURVED, DASHED, MAX_WIDTH, MIN_WIDTH, SOLID, STRAIGHT, THROUGH, WAVY,
                     PathStyle, corner_hexes, corner_neighbors, corner_xy, hex_corners)
from ..render import stroke_path
from .dialogs import Dialog, StringDialog
from .path_tool import KIND_NAMES, style_text
from .place import center_window
from .tag_strip import fill_tag_menu
from .theme import PANEL
from .tips import tip
from .widgets import Description, make_listbox

LINE_NAMES = {SOLID: "Solid", DASHED: "Dashed", WAVY: "Wavy"}
SHAPE_NAMES = {CURVED: "Gently curved", STRAIGHT: "Straight"}
RADIO_TIPS = {SOLID: "An unbroken line", DASHED: "A broken line, like a trail",
              WAVY: "A line that waves along the path",
              CURVED: "The path's corners rounded off, like a river",
              STRAIGHT: "Straight from point to point, like a road",
              BETWEEN: "New paths in this style run along the hexes' edges (the toolbar's "
                       "switch can still change it)",
              THROUGH: "New paths in this style run through the hexes' centers (the "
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
        tf = ttk.Frame(form)
        tf.grid(row=row, column=1, sticky="w")
        self.tag_list = make_listbox(tf, app.fonts, height=3, width=24, selectmode="browse")
        self.tag_list.pack(side="left")
        tb = ttk.Frame(tf)
        tb.pack(side="left", anchor="n", padx=(px(6), 0))
        self.add_tag_btn = ttk.Button(tb, text="Add...", style="Small.TButton", takefocus=0,
                                      command=self._add_tag)
        self.add_tag_btn.pack(fill="x")
        ttk.Button(tb, text="Remove", style="Small.TButton", takefocus=0,
                   command=self._remove_tag).pack(fill="x", pady=(px(2), 0))
        row += 1
        Description(form, app, "path_style_tags",
                    "Tags its paths give the hexes they touch.",
                    wrap=px(300),
                    more="A path through hexes gives them to the hexes it crosses; one "
                         "between hexes to the hexes on both sides of its edges. Like any "
                         "tag they count for rules, Find, names, fields, movement and "
                         "elevation, and can be blocked on a hex.").grid(
            row=row, column=1, sticky="w", pady=(px(2), 0))

        side = ttk.Frame(b)
        side.pack(side="left", fill="y", padx=(px(16), 0))
        ttk.Label(side, text="Preview", style="Sub.TLabel").pack(anchor="w")
        self.preview = tk.Canvas(side, width=px(230), height=px(150), bg=CANVAS_BG,
                                 highlightthickness=0)
        self.preview.pack(pady=(px(4), 0))
        tip(self.preview, "The style over a few hexes, at about the size they show on the map")
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())
        self._refresh_tags()
        self._changed()

    # ------------------------------------------------------------ values
    def values(self):
        return {"name": self.name_var.get(), "color": self.color,
                "width": round(float(self.width_var.get()), 3), "line": self.line_var.get(),
                "shape": self.shape_var.get(), "border": bool(self.border_var.get()),
                "border_color": self.border_color, "placement": self.placement_var.get(),
                "tags": list(self.tags)}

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
                             outline=CANVAS_BG, width=2)
        st = self.style()
        pts = [(ox + x, oy + y) for x, y in preview_points(st.placement, size, pointy)]
        stroke_path(c, pts, st, size)

    # ------------------------------------------------------------ colors and tags
    def _choose_color(self):
        got = colorchooser.askcolor(color=self.color, parent=self, title="Path color")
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

    def _add_tag(self):
        menu = tk.Menu(self, tearoff=False)
        fill_tag_menu(menu, self.app.doc, self._take_tag)
        b = self.add_tag_btn
        menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def _take_tag(self, tid):
        if tid not in self.tags:
            self.tags.append(tid)
            self._refresh_tags()

    def _remove_tag(self):
        sel = self.tag_list.curselection()
        if sel:
            del self.tags[sel[0]]
            self._refresh_tags()

    def _refresh_tags(self):
        self.tag_list.delete(0, "end")
        for t in self.tags:
            self.tag_list.insert("end", self.app.doc.path(t))

    def ok(self):
        if not self.name_var.get().strip():
            self.name_var.set("Path")
        self.result = self.values()
        self.close()


# ------------------------------------------------------------ the app's actions
def new_style(app):
    """The + at the end of the style strip: the New path style window, starting from
    the style picked; OK adds it at the end of the strip and picks it."""
    if not _can_edit(app):
        return None
    base = app.doc.path_style(app.path_style) or app.doc.all_path_styles()[0]
    start = base.copy()
    start.name, start.tags = "New style", []
    got = PathStyleDialog(app, "New path style", start).show()
    if got is None:
        return None
    sid = app.doc.create_path_style(got.pop("name"), **got)
    app.set_path_style(sid)
    return sid


def edit_style(app, sid):
    """Edit a style: every path drawn with it changes. A built-in one offers an editable
    copy first, as built-in palettes do."""
    if not _can_edit(app):
        return
    doc = app.doc
    st = doc.path_style(sid)
    if st is None:
        return
    if st.builtin:
        if not app.confirm("path_style_copy", "Built-in style",
                           f"“{st.name}” is built in and can't be changed. Make an "
                           "editable copy of it?", "Make a copy"):
            return
        sid = doc.duplicate_path_style(sid)
        st = doc.path_style(sid)
    got = PathStyleDialog(app, "Edit path style", st).show()
    if got is not None:
        doc.update_path_style(sid, **got)


def rename_style(app, sid, parent=None):
    doc = app.doc
    st = doc.path_style(sid)
    if st is None or st.builtin or not _can_edit(app):
        return
    name = StringDialog(parent or app.root, app.px, "Rename path style", "Style name:",
                        st.name).show()
    if name is not None and name.strip():
        doc.rename_path_style(sid, name)


def delete_style(app, sid):
    """Delete one of your styles. When paths use it, it asks first: they are drawn as
    River from then on (one undo step)."""
    doc = app.doc
    st = doc.path_style(sid)
    if st is None or st.builtin or not _can_edit(app):
        return
    n = doc.path_style_usage(sid)
    if n:
        what = "1 path uses" if n == 1 else f"{n} paths use"
        if not app.confirm("delete_path_style", "Delete path style",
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


class PathStylesWindow(tk.Toplevel):
    """Edit > Path Styles...: every style, to make, edit, rename, duplicate, reorder
    and delete."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        px = app.px
        self.title("Path Styles")
        self.configure(bg=PANEL)
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        app.bind_shortcuts(self)
        outer = ttk.Frame(self, padding=(px(16), px(14)))
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Path styles", style="Sub.TLabel").pack(anchor="w")
        Description(outer, app, "path_styles_window",
                    "The Path tool's styles: four built in, then yours.", wrap=px(380),
                    more="Yours are kept for every map; a map carries copies of the styles "
                         "its paths use. Editing a style changes every path drawn with it. "
                         "The built-in ones can't be changed: Edit offers a copy.").pack(
            anchor="w", pady=(px(2), px(4)))
        self.list = make_listbox(outer, app.fonts, height=10, width=40, selectmode="browse")
        self.list.pack(fill="both", expand=True)
        self.list.bind("<<ListboxSelect>>", lambda e: self._sync())
        self.list.bind("<Double-1>", lambda e: self._edit())
        tip(self.list, "Double-click a style to edit it")
        grid = ttk.Frame(outer)
        grid.pack(fill="x", pady=(px(6), 0))
        self.buttons = {}
        for i, (text, cmd, hint) in enumerate((
                ("New...", lambda: new_style(app), "Make a new path style"),
                ("Edit...", self._edit, "Edit the chosen style"),
                ("Rename...", self._rename, "Rename the chosen style"),
                ("Duplicate", self._duplicate, "Make an editable copy of the chosen style"),
                ("Up", lambda: self._move(-1), "Move the chosen style left in the strip"),
                ("Down", lambda: self._move(1), "Move the chosen style right in the strip"),
                ("Delete", self._delete, "Delete the chosen style"),
                ("Use", self._use, "Pick the chosen style for the Path tool"))):
            b = ttk.Button(grid, text=text, style="Small.TButton", takefocus=0, command=cmd)
            b.grid(row=i // 4, column=i % 4, sticky="ew", padx=(0, px(4)), pady=(0, px(4)))
            tip(b, hint)
            self.buttons[text] = b
        self.refresh()
        center_window(self, app.root)

    def _ids(self):
        return [st.id for st in self.app.doc.all_path_styles()]

    def chosen(self):
        sel = self.list.curselection()
        ids = self._ids()
        return ids[sel[0]] if sel and sel[0] < len(ids) else None

    def refresh(self):
        keep = self.chosen() or self.app.path_style
        doc = self.app.doc
        self.list.delete(0, "end")
        for st in doc.all_path_styles():
            n = doc.path_style_usage(st.id)
            used = f"   ({n} path{'s' if n != 1 else ''})" if n else ""
            self.list.insert("end", style_text(doc, st) + used)
        ids = self._ids()
        if keep in ids:
            self.list.selection_set(ids.index(keep))
            self.list.see(ids.index(keep))
        self._sync()

    def _sync(self):
        sid = self.chosen()
        st = self.app.doc.path_style(sid) if sid else None
        own = st is not None and not st.builtin
        for name in ("Rename...", "Delete", "Up", "Down"):
            self.buttons[name].state(["!disabled"] if own else ["disabled"])
        for name in ("Edit...", "Duplicate", "Use"):
            self.buttons[name].state(["!disabled"] if st is not None else ["disabled"])

    def _edit(self):
        sid = self.chosen()
        if sid:
            edit_style(self.app, sid)

    def _rename(self):
        sid = self.chosen()
        if sid:
            rename_style(self.app, sid, self)

    def _duplicate(self):
        sid = self.chosen()
        if sid and _can_edit(self.app):
            self.app.set_path_style(self.app.doc.duplicate_path_style(sid))

    def _move(self, delta):
        sid = self.chosen()
        if sid:
            try:
                self.app.doc.move_path_style(sid, delta)
            except TagError as exc:
                self.app.flash_status(str(exc))

    def _delete(self):
        sid = self.chosen()
        if sid:
            delete_style(self.app, sid)

    def _use(self):
        sid = self.chosen()
        if sid:
            self.app.set_path_style(sid)

    def close(self):
        self.app.path_styles_window = None
        self.destroy()
