"""The icon editor: a pop-up window with a hexagonal frame for placing, styling
and transforming icons.

It edits either the icons of one hex (live, through the document, so every
change is undoable and shows on the map at once) or a single icon held in
memory (a tag's icon, returned to the tag dialog). Both cases go through a
small "session" object, so the window itself doesn't care which it is.
"""

import math
import tkinter as tk
from tkinter import colorchooser, ttk

from ..colors import CELL, blend
from ..hexmath import DIRECTIONS, hex_to_pixel
from ..icon_palettes import MY_ICONS
from ..icons import (ICON_BASE, MAX_SCALE, MIN_SCALE, PATTERN, SHAPES, SHAPE_LABELS, Icon,
                     hit_test, new_icon_id, screen_box)
from ..patterns import DARKER, LIGHTER, name_of
from ..model import EDIT_ICON_PALETTES, EDIT_ICONS, EDIT_LIBRARY, EDIT_PAINT
from ..photos import MODES, PhotoFill, fill_color
from ..render import draw_icon, pattern_color
from .dialogs import Dialog, StringDialog
from .icon_images import icon_image, scale_of
from .menu_icons import icon_menu_image
from .place import center_window
from .tips import tip
from .widgets import Description, make_listbox
from . import theme

SCOPES = (("hex", "This hex only"), ("copies", "All copies"),
          ("tags", "All hexes with these tags:"))
PHOTO_ID = "__photo__"   # the base photo, shown as the bottom layer
NEIGHBOR_FADE = 0.6      # how faint the hexes around are drawn
CLIPPED_FADE = 0.75      # how faint the cut-off part of a clipped icon is
COLOR_PREFIX = "color:"  # layers from the hex's color: listed, but edited in the swatch editor
TAG_PREFIX = "tag:"      # from its tags (11.16): listed, edited in the tag's Advanced section
PHOTO_PROPS = ("x", "y", "scale", "rotation", "flip_h", "flip_v", "mode")
# A pattern icon's color (11.14): worked out from the hex's paint, or one of its own.
WORKED = {DARKER: "Worked out (darker)", LIGHTER: "Worked out (lighter)"}
OWN_COLOR = "Your own color"


class HexSession:
    """The icons of one hex in the document.

    The editor asks its session for everything it shows and changes, so it can edit
    other things the same way: a tag's icon (ValueSession) or a palette swatch
    (palette_dialog.SwatchSession)."""

    editable_layers = True
    scopes = True        # "Apply edits to": this hex, all copies, hexes with tags

    def __init__(self, app, h):
        self.app = app
        self.doc = app.doc
        self.h = h

    def title(self):
        name = self.doc.hex_title(self.h)[0]
        return f"Icons: {name} ({self.h[0]}, {self.h[1]})"

    def icons(self):
        cell = self.doc.cells.get(self.h)
        return list(cell.icons) if cell is not None else []

    def inherited(self):
        """[(icon, source, tag, taken off?)] the icons the hex gets from its tags and
        swatch, bottom first (11.15, 11.16)."""
        return [(i, src, tag, self.doc.icon_hidden(self.h, i))
                for i, src, tag in self.doc.inherited_icons(self.h)]

    def set_hidden(self, iid, hidden):
        """Take an inherited icon off this hex, or bring it back (11.16)."""
        self.doc.hide_inherited_icon(self.h, iid, hidden)

    def base(self):
        return fill_color(self.doc.effective_fill(self.h)) or CELL

    def neighbors(self):
        """[(direction, fill color, icons)] for the six hexes around, as they look on
        the map (photos by their average color); hexes off the grid are left out."""
        doc, out = self.doc, []
        for dq, dr in DIRECTIONS:
            n = (self.h[0] + dq, self.h[1] + dr)
            if n in doc.view_set:
                out.append(((dq, dr), fill_color(doc.effective_fill(n)) or CELL,
                            [i for i, _src in doc.shown_icons(n)]))
        return out

    def photo(self):
        """(PhotoFill, source) if the hex shows a photo, else (None, None)."""
        fill, src = self.doc.fill_info(self.h)
        # A photo from the big hex one Scale up is changed there, not here.
        return (fill, src) if isinstance(fill, PhotoFill) and src != "inherited" else (None, None)

    def photo_targets(self, scope, tag_ids=()):
        """Hexes a photo adjustment reaches. "Copies" are hexes painted with the
        same photo in the same mode."""
        fill, src = self.photo()
        if fill is None or src != "paint":
            return []
        if scope == "hex":
            return [self.h]
        want = set(tag_ids)
        out = []
        for h, cell in self.doc.cells.items():
            p = cell.paint
            if isinstance(p, PhotoFill) and p.asset == fill.asset and p.mode == fill.mode:
                if scope == "tags" and h != self.h and not (self.doc.effective_tags(cell) & want):
                    continue
                out.append(h)
        return out

    def hex_world(self):
        return hex_to_pixel(self.h[0], self.h[1], 1.0, self.doc.pointy)

    def pointy(self):
        return self.doc.pointy

    def kind(self, iid):
        """What editing this layer changes: a painted photo is hand paint, a tag's
        photo belongs to the tag library, anything else is an icon."""
        if iid == PHOTO_ID:
            return EDIT_PAINT if self.photo()[1] == "paint" else EDIT_LIBRARY
        return EDIT_ICONS

    def can_edit(self, iid):
        return self.doc.allows(self.kind(iid))

    def explain(self, iid):
        """Say why an edit was refused."""
        self.app.explain_blocked(self.kind(iid))

    def build_extra(self, parent, editor):
        """Controls of the session's own above the layers (none for a hex)."""

    def refresh_extra(self):
        pass

    def begin(self, label, iid):
        self.doc.begin(label, kind=self.kind(iid))

    def commit(self):
        self.doc.commit()

    def copies(self, iid):
        if iid == PHOTO_ID:
            return len(self.photo_targets("copies"))
        return len(self.doc.icon_targets(self.h, iid, "copies"))

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        if iid == PHOTO_ID:
            changes = {k: v for k, v in props.items() if k in PHOTO_PROPS}
            fill, src = self.photo()
            if fill is None:
                return
            if src == "paint":
                self.doc.update_photo_paint(self.photo_targets(scope, tag_ids), changes,
                                            merge_key)
            else:  # the photo comes from a tag: adjust the tag's photo
                self.doc.update_tag(src, photo=fill.with_changes(**changes),
                                    label="Adjust tag photo")
            return
        targets = self.doc.icon_targets(self.h, iid, scope, tag_ids)
        self.doc.update_icons(targets, props, merge_key=merge_key)

    def add(self, palette_icon):
        return self.doc.place_icon([self.h], palette_icon, label="Add icon")[0][1]

    def remove(self, iid):
        self.doc.remove_icons([(self.h, iid)])

    def duplicate(self, iid):
        icon = self.doc.find_icon(self.h, iid)[1]
        return self.doc.place_icon([self.h], icon, at=(icon.x + 0.12, icon.y + 0.12),
                                   label="Duplicate icon")[0][1]

    def move(self, iid, delta):
        self.doc.move_icon(self.h, iid, delta)

    def save_to_palette(self, iid, name, keep_position=False):
        """Keep the icon in an icon palette (see Document.save_icon_to_palette); the hex's
        icon becomes a copy of it."""
        icon = self.doc.find_icon(self.h, iid)[1]
        _pid, new = self.doc.save_icon_to_palette(icon, name, keep_position,
                                                  self.doc.active_icon_palette)
        self.doc.update_icons([(self.h, iid)], {"link": new}, label="Link icon to palette icon")

    def unlink(self, iid):
        self.doc.update_icons([(self.h, iid)], {"link": new_icon_id()}, label="Unlink icon")


class ValueSession:
    """A single icon edited in memory (a tag's icon). `icon` holds the result."""

    editable_layers = False

    def __init__(self, icon, base, pointy, title):
        self.icon = icon
        self._base = base
        self._pointy = pointy
        self._title = title

    def title(self):
        return self._title

    def icons(self):
        return [self.icon]

    def neighbors(self):
        return []

    def photo(self):
        return (None, None)

    def base(self):
        return self._base

    def pointy(self):
        return self._pointy

    def kind(self, iid):
        return EDIT_LIBRARY   # a tag's icon

    def can_edit(self, iid):
        return True   # the tag dialog that opened this editor decides

    def begin(self, label, iid):
        pass

    def commit(self):
        pass

    def copies(self, iid):
        return 1

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        d = self.icon.to_dict()
        d.update(props)
        self.icon = Icon.from_dict(d)


class IconEditor(tk.Toplevel):
    def __init__(self, app, session, modal=False, on_close=None):
        super().__init__(app.root)
        self.app = app
        self.session = session
        self.modal = modal
        self.on_close = on_close   # who forgets this window when it closes
        self.configure(bg=theme.PANEL)
        px = self.px = app.px
        self.radius = px(165)
        size = self.canvas_size = px(430)
        self.selected = None
        self.scope_var = tk.StringVar(value="hex")
        self.scope_tags = []
        self._drag = None
        self._loading = False
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        if not modal:
            app.bind_shortcuts(self)

        outer = ttk.Frame(self, padding=(px(14), px(12)))
        outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer)
        left.pack(side="left", fill="y")
        self.canvas = tk.Canvas(left, width=size, height=size, bg=theme.FIELD, highlightthickness=1,
                                highlightbackground=theme.BORDER, bd=0)
        self.canvas.pack()
        # The hexes around are drawn faintly, as on the map, unless this is on.
        self.plain_var = tk.BooleanVar(value=bool(app.settings.get("editor_plain")))
        ttk.Checkbutton(left, text="Plain background", variable=self.plain_var, takefocus=0,
                        command=self._on_plain).pack(anchor="w", pady=(px(6), 0))
        Description(left, app, "icon_editor.help", wrap=size,
                    text="Drag an icon to move it, a corner to scale it, the knob to turn it.",
                    more="Hold Shift while turning to snap to 15°.").pack(
            anchor="w", fill="x", pady=(px(6), 0))
        if hasattr(session, "build_extra"):
            # A swatch's name, color and tags, or a palette icon's name: under the
            # picture, so the window stays short enough for small screens.
            session.build_extra(left, self)
        self.right = ttk.Frame(outer)
        self.right.pack(side="left", fill="both", expand=True, padx=(px(16), 0))
        self._build_controls(self.right)

        c = self.canvas
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        icons = session.icons()
        if icons:
            self.selected = icons[-1].id
        self.refresh()
        center_window(self, app.root)

    # ------------------------------------------------------------ controls
    def _build_controls(self, r):
        px = self.px
        pad = px(3)
        s = self.session
        if s.editable_layers:
            ttk.Label(r, text="Layers (top first)", style="Sub.TLabel").pack(anchor="w")
            self.layers = make_listbox(r, self.app.fonts, height=6, selectmode="browse", width=30)
            self.layers.pack(fill="x", pady=(px(3), px(4)))
            self.layers.bind("<<ListboxSelect>>", self._on_layer)
            row = ttk.Frame(r)
            row.pack(fill="x")
            add = ttk.Menubutton(row, text="Add")
            # One submenu per icon palette, made when it opens so it is up to date.
            self.add_menu = tk.Menu(add, tearoff=False, postcommand=self._fill_add_menu)
            add.configure(menu=self.add_menu)
            add.pack(side="left", padx=(0, px(4)))
            self.layer_buttons = {}
            for text, cmd in (("Duplicate", self._duplicate), ("Delete", self._delete),
                              ("Up", lambda: self._move(1)), ("Down", lambda: self._move(-1))):
                b = self.layer_buttons[text] = ttk.Button(row, text=text, style="Small.TButton",
                                                          command=cmd, takefocus=0)
                b.pack(side="left", padx=(0, px(4)))
            # On an icon from the hex's tags or swatch, Delete takes it off this hex only,
            # and on one taken off reads "Bring back" (11.16).
            tip(self.layer_buttons["Delete"], self._delete_tip)

        g = self.props = ttk.Frame(r)
        g.pack(fill="x", pady=(px(10), 0))
        g.columnconfigure(1, weight=1)
        self.vars = {}
        row = 0

        def label(text):
            ttk.Label(g, text=text).grid(row=row, column=0, sticky="w", padx=(0, px(10)), pady=pad)

        self._shape_row = row
        label("Shape")
        self.shape_var = tk.StringVar()
        cb = self.shape_cb = ttk.Combobox(g, textvariable=self.shape_var,
                                          values=[lbl for _, lbl in SHAPES], state="readonly",
                                          width=16)
        cb.grid(row=row, column=1, columnspan=2, sticky="w", pady=pad)
        cb.bind("<<ComboboxSelected>>", self._on_shape)
        row += 1
        self.text_label = ttk.Label(g, text="Text")
        self.text_label.grid(row=row, column=0, sticky="w", padx=(0, px(10)), pady=pad)
        self.text_var = tk.StringVar()
        self.text_entry = ttk.Entry(g, textvariable=self.text_var, width=18)
        self.text_entry.grid(row=row, column=1, columnspan=2, sticky="w", pady=pad)
        self.text_var.trace_add("write", lambda *a: self._typed_text())
        row += 1
        self.mode_label = ttk.Label(g, text="Photo")
        self.mode_label.grid(row=row, column=0, sticky="w", padx=(0, px(10)), pady=pad)
        self.mode_cb = ttk.Combobox(g, values=[t for _, t in MODES], state="readonly", width=18)
        self.mode_cb.grid(row=row, column=1, columnspan=2, sticky="w", pady=pad)
        self.mode_cb.bind("<<ComboboxSelected>>", self._on_mode)
        row += 1

        def spin(text, prop, lo, hi, step, fmt):
            nonlocal row
            label(text)
            var = tk.StringVar()
            sp = ttk.Spinbox(g, from_=lo, to=hi, increment=step, textvariable=var, width=8,
                             format=fmt, command=lambda: self._spun(prop))
            sp.grid(row=row, column=1, sticky="w", pady=pad)
            for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
                sp.bind(ev, lambda e, p=prop: self._spun(p))
            self.vars[prop] = var
            row += 1

        spin("Move X", "x", -2, 2, 0.05, "%.2f")
        spin("Move Y", "y", -2, 2, 0.05, "%.2f")
        spin("Scale %", "scale", MIN_SCALE * 100, MAX_SCALE * 100, 5, "%.0f")
        spin("Rotate °", "rotation", -360, 360, 15, "%.1f")
        label("Reflect")
        ff = ttk.Frame(g)
        ff.grid(row=row, column=1, columnspan=2, sticky="w", pady=pad)
        for prop, text in (("flip_h", "Left-right"), ("flip_v", "Up-down")):
            var = tk.BooleanVar()
            ttk.Checkbutton(ff, text=text, variable=var, takefocus=0,
                            command=lambda p=prop: self._toggled(p)).pack(side="left",
                                                                           padx=(0, px(8)))
            self.vars[prop] = var
        row += 1

        self._style_row = row
        # A pattern icon's color instead of Fill, Outline, Outline width and the two
        # boxes, which don't apply to it (11.14).
        self.pattern_label = ttk.Label(g, text="Color")
        self.pattern_label.grid(row=row, column=0, sticky="w", padx=(0, px(10)), pady=pad)
        pf = ttk.Frame(g)
        pf.grid(row=row, column=1, columnspan=2, sticky="w", pady=pad)
        self.pattern_cb = ttk.Combobox(pf, values=list(WORKED.values()) + [OWN_COLOR],
                                       state="readonly", width=20)
        self.pattern_cb.pack(side="left")
        self.pattern_cb.bind("<<ComboboxSelected>>", self._on_pattern_color)
        tip(self.pattern_cb, "The pattern's color: worked out from the hex's paint, darker or "
                             "lighter, or a color of your own")
        self.pattern_swatch = tk.Canvas(pf, width=px(22), height=px(22), bg=theme.PANEL,
                                        highlightthickness=0, cursor="hand2")
        self.pattern_swatch.pack(side="left", padx=(px(6), 0))
        self.pattern_swatch.bind("<Button-1>", lambda e: self._choose_color("fill"))
        tip(self.pattern_swatch, "The color it has here; click to choose one of your own")
        self.pattern_rows = [self.pattern_label, pf]
        row += 1
        plain_from = row
        self.swatches = {}
        for prop, text in (("fill", "Fill"), ("outline", "Outline")):
            label(text)
            f = ttk.Frame(g)
            f.grid(row=row, column=1, columnspan=2, sticky="w", pady=pad)
            sw = tk.Canvas(f, width=px(22), height=px(22), bg=theme.PANEL, highlightthickness=0,
                           cursor="hand2")
            sw.pack(side="left")
            sw.bind("<Button-1>", lambda e, p=prop: self._choose_color(p))
            self.swatches[prop] = sw
            ttk.Button(f, text="Choose...", style="Small.TButton", takefocus=0,
                       command=lambda p=prop: self._choose_color(p)).pack(side="left",
                                                                          padx=(px(6), 0))
            ttk.Button(f, text="None", style="Small.TButton", takefocus=0,
                       command=lambda p=prop: self._set({p: None}, merge=False)).pack(
                side="left", padx=(px(4), 0))
            row += 1
        spin("Outline width", "outline_width", 0, 5, 0.5, "%.1f")
        plain_rows = (plain_from, row - 1)
        label("Opacity")
        of = ttk.Frame(g)
        of.grid(row=row, column=1, columnspan=2, sticky="ew", pady=pad)
        self.opacity_var = tk.DoubleVar()
        ttk.Scale(of, from_=0, to=100, variable=self.opacity_var, orient="horizontal",
                  command=lambda v: self._opacity()).pack(side="left", fill="x", expand=True)
        self.opacity_label = ttk.Label(of, text="", style="Muted.TLabel", width=5, anchor="e")
        self.opacity_label.pack(side="left")
        row += 1
        ef = ttk.Frame(g)
        ef.grid(row=row, column=0, columnspan=3, sticky="w", pady=pad)
        for prop, text in (("shadow", "Drop shadow"), ("clip", "Clip to hex")):
            var = tk.BooleanVar()
            ttk.Checkbutton(ef, text=text, variable=var, takefocus=0,
                            command=lambda p=prop: self._toggled(p)).pack(side="left",
                                                                           padx=(0, px(12)))
            self.vars[prop] = var
        row += 1
        self.plain_rows = [w for w in g.grid_slaves()
                           if plain_rows[0] <= int(w.grid_info()["row"]) <= plain_rows[1]
                           or int(w.grid_info()["row"]) == row - 1]

        # Shape and style (fill to clip) don't apply to a base photo: those rows hide.
        self.icon_only_rows = [w for w in g.grid_slaves()
                               if int(w.grid_info()["row"]) == self._shape_row
                               or int(w.grid_info()["row"]) >= self._style_row]
        self.scope_buttons = {}
        if s.editable_layers and s.scopes:
            ttk.Label(r, text="Apply edits to", style="Sub.TLabel").pack(anchor="w",
                                                                         pady=(px(12), px(2)))
            for value, text in SCOPES:
                b = ttk.Radiobutton(r, text=text, value=value, variable=self.scope_var,
                                    takefocus=0, command=self.refresh)
                b.pack(anchor="w")
                self.scope_buttons[value] = b
            tf = ttk.Frame(r)
            tf.pack(fill="x", padx=(px(22), 0))
            ttk.Button(tf, text="Choose tags...", style="Small.TButton", takefocus=0,
                       command=self._choose_tags).pack(side="left")
            self.tags_label = ttk.Label(tf, text="", style="Hint.TLabel", wraplength=px(200),
                                        justify="left")
            self.tags_label.pack(side="left", padx=(px(6), 0))
        if s.editable_layers:
            self.photo_note = ttk.Label(r, text="", style="Warn.TLabel", wraplength=px(300),
                                        justify="left")
            self.photo_note.pack(anchor="w", pady=(px(4), 0))
            row_b = ttk.Frame(r)
            row_b.pack(fill="x", pady=(px(12), 0))
            ttk.Button(row_b, text="Save to icon palette...", style="Small.TButton",
                       takefocus=0, command=self._save_to_palette).pack(side="left",
                                                                       padx=(0, px(4)))
            if s.scopes:
                ttk.Button(row_b, text="Unlink from copies", style="Small.TButton",
                           takefocus=0, command=self._unlink).pack(side="left")
            ttk.Button(r, text="Save to icon palette (including position)...",
                       style="Small.TButton", takefocus=0,
                       command=lambda: self._save_to_palette(keep_position=True)).pack(
                anchor="w", pady=(px(4), 0))
        if hasattr(s, "finish"):
            # Something new made here (a swatch from the strip's +, 8.08): OK adds it,
            # Cancel (or closing the window) drops it.
            row = ttk.Frame(r)
            row.pack(side="bottom", anchor="e", pady=(px(12), 0))
            ttk.Button(row, text="Cancel", command=lambda: self.finish(False)).pack(side="right")
            self.ok_button = ttk.Button(row, text="OK", style="Accent.TButton",
                                        command=lambda: self.finish(True))
            self.ok_button.pack(side="right", padx=(0, px(6)))
            self.protocol("WM_DELETE_WINDOW", lambda: self.finish(False))
            self.bind("<Escape>", lambda e: self.finish(False))
        else:
            ttk.Button(r, text="Done" if self.modal else "Close", command=self.close,
                       style="Accent.TButton" if self.modal else "TButton").pack(
                side="bottom", anchor="e", pady=(px(12), 0))

    # ------------------------------------------------------------ state
    def _own_selected(self):
        """Is the selected layer one of the hex's own icons (not its photo, and not an
        icon from its color or tags, which is only shown here)?"""
        return (self.selected is not None and self.selected != PHOTO_ID
                and not self.selected.startswith((COLOR_PREFIX, TAG_PREFIX)))

    def _inherited(self):
        """[(icon, source, tag, taken off?)] bottom first: what a hex gets from its tags
        and swatch (none for a palette's or a swatch's icons)."""
        s = self.session
        return s.inherited() if hasattr(s, "inherited") else []

    @staticmethod
    def _inherited_id(icon, src):
        return (COLOR_PREFIX if src == "color" else TAG_PREFIX) + icon.id

    def icon(self):
        if self.selected == PHOTO_ID:
            fill = self.session.photo()[0]
            if fill is None:
                return None
            # A stand-in "icon" whose box is the photo's frame, so the same handles,
            # number boxes and hit testing work for the photo.
            return Icon(id=PHOTO_ID, shape="square", x=fill.x, y=fill.y,
                        scale=fill.scale / ICON_BASE, rotation=fill.rotation,
                        flip_h=fill.flip_h, flip_v=fill.flip_v, fill=None, outline=None)
        for icon in self.session.icons():
            if icon.id == self.selected:
                return icon
        return None

    def _layer_ids(self):
        """Layer ids top first: the hex's own, then (read-only) its color's as
        "color:<id>", with the base photo (if any) at the bottom."""
        ids = [i.id for i in reversed(self.session.icons())]
        ids += [self._inherited_id(i, src) for i, src, _t, _off in reversed(self._inherited())]
        if self.session.photo()[0] is not None:
            ids.append(PHOTO_ID)
        return ids

    def refresh(self):
        s = self.session
        if not self.winfo_exists():
            return
        self.title(s.title())
        icons = s.icons()
        ids = self._layer_ids()
        if self.selected not in ids:
            self.selected = ids[0] if ids else None
        if s.editable_layers:
            self.layers.delete(0, "end")
            labels = {i.id: i.label() for i in icons}
            doc = self.app.doc
            labels.update(
                (self._inherited_id(i, src),
                 f"{i.label()} (from {'color' if src == 'color' else 'tag ' + doc.tags[t].name}"
                 f"{', taken off' if off else ''})")
                for i, src, t, off in self._inherited())
            for i, iid in enumerate(ids):
                self.layers.insert("end", labels.get(iid, "Photo (base fill)"))
                if iid == PHOTO_ID or iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
                    self.layers.itemconfigure("end", foreground=theme.MUTED)
                if iid == self.selected:
                    self.layers.selection_set(i)
            got = self._selected_inherited()
            self.layer_buttons["Delete"].configure(
                text="Bring back" if got is not None and got[1] else "Delete")
            if self.scope_buttons and (self._own_selected() or self.selected == PHOTO_ID):
                n = s.copies(self.selected)
                self.scope_buttons["copies"].configure(text=f"All copies ({n} on this map)")
            fill, src = s.photo()
            from_tag = self.selected == PHOTO_ID and src not in (None, "paint")
            for b in self.scope_buttons.values():
                b.state(["disabled"] if from_tag else ["!disabled"])
            where = ("Changes here change it on every hex with that tag."
                     if self.app.doc.allows(EDIT_LIBRARY) else "Adjust it in Paint mode (F1).")
            self.photo_note.configure(
                text=f"This photo comes from the tag '{self.app.doc.tags[src].name}'. {where}"
                if from_tag else
                "This icon comes with the hex's color. Edit it in Edit > Palettes..., in "
                "the swatch." if self.selected and self.selected.startswith(COLOR_PREFIX) else
                     ("Tiled photos only line up across hexes that share the same settings; "
                      + ("'All copies' keeps them together." if self.scope_buttons else
                         "hexes painted with this swatch share them.")
                      if self.selected == PHOTO_ID and fill is not None and fill.mode == "tile"
                      else ""))
            if self.scope_buttons:
                names = ", ".join(self.app.doc.tags[t].name for t in self.scope_tags
                                  if t in self.app.doc.tags)
                self.tags_label.configure(text=names or "(none chosen)")
        if hasattr(s, "refresh_extra"):
            s.refresh_extra()
        self._load_props()
        self.draw()

    def _load_props(self):
        icon = self.icon()
        state = "!disabled" if icon else "disabled"
        for w in self._all_children(self.props):
            try:
                w.state([state])
            except (AttributeError, tk.TclError):
                pass
        if icon is None:
            return
        self._loading = True
        photo = self.selected == PHOTO_ID
        for w in self.icon_only_rows:
            if photo:
                w.grid_remove()
            else:
                w.grid()
        if photo:
            fill = self.session.photo()[0]
            self.mode_label.grid()
            self.mode_cb.grid()
            self.mode_cb.set(dict(MODES)[fill.mode])
            for prop, fmt in (("x", "%.2f"), ("y", "%.2f"), ("rotation", "%.1f")):
                self.vars[prop].set(fmt % getattr(fill, prop))
            self.vars["scale"].set("%.0f" % (fill.scale * 100))
            for prop in ("flip_h", "flip_v"):
                self.vars[prop].set(getattr(fill, prop))
            self.text_label.grid_remove()
            self.text_entry.grid_remove()
            self._loading = False
            return
        self.mode_label.grid_remove()
        self.mode_cb.grid_remove()
        self.shape_var.set(SHAPE_LABELS[icon.shape])
        pattern = icon.shape == PATTERN
        for w in self.pattern_rows + self.plain_rows:
            if pattern == (w in self.pattern_rows):
                w.grid()
            else:
                w.grid_remove()
        if pattern:   # a pattern stays one: its shape can't change
            self.shape_var.set(f"Pattern: {name_of(icon.pattern)}")
            self.shape_cb.state(["disabled"])
            self.pattern_cb.set(WORKED[icon.side] if not icon.fill else OWN_COLOR)
            sw = self.pattern_swatch
            sw.delete("all")
            s = int(sw.cget("width"))
            sw.create_rectangle(2, 2, s - 2, s - 2, fill=pattern_color(icon, self.session.base()),
                                outline=theme.BORDER)
        if icon.shape == "text":
            self.text_label.grid()
            self.text_entry.grid()
            if self.text_var.get() != icon.text:
                self.text_var.set(icon.text)
        else:
            self.text_label.grid_remove()
            self.text_entry.grid_remove()
        for prop, fmt in (("x", "%.2f"), ("y", "%.2f"), ("rotation", "%.1f"),
                          ("outline_width", "%.1f")):
            self.vars[prop].set(fmt % getattr(icon, prop))
        self.vars["scale"].set("%.0f" % (icon.scale * 100))
        for prop in ("flip_h", "flip_v", "shadow", "clip"):
            self.vars[prop].set(getattr(icon, prop))
        self.opacity_var.set(icon.opacity * 100)
        self.opacity_label.configure(text=f"{icon.opacity * 100:.0f}%")
        for prop, sw in self.swatches.items():
            sw.delete("all")
            color = getattr(icon, prop)
            s = int(sw.cget("width"))
            if color:
                sw.create_rectangle(2, 2, s - 2, s - 2, fill=color, outline=theme.BORDER)
            else:   # icon no-color-chip (9.17)
                sw.create_image(s / 2, s / 2, image=icon_image(
                    "no-color-chip", scale_of(self.px), master=sw, bg=sw.cget("bg")))
        self._loading = False

    @staticmethod
    def _all_children(w):
        out, stack = [], list(w.winfo_children())
        while stack:
            x = stack.pop()
            out.append(x)
            stack.extend(x.winfo_children())
        return out

    # ------------------------------------------------------------ editing
    def _set(self, props, merge=True, prop_key=None):
        if (self._loading or not (self._own_selected() or self.selected == PHOTO_ID)
                or not self._may_edit(self.selected)):
            return
        key = ("icon", self.selected, prop_key or tuple(sorted(props)), self.scope_var.get()) \
            if merge else None
        self.session.update(self.selected, props, self.scope_var.get(), self.scope_tags, key)
        self.refresh()

    def _spun(self, prop):
        if self._loading:
            return
        try:
            value = float(self.vars[prop].get())
        except ValueError:
            self._load_props()
            return
        if prop == "scale":
            value /= 100.0
        self._set({prop: value})

    def _toggled(self, prop):
        self._set({prop: bool(self.vars[prop].get())}, merge=False)

    def _opacity(self):
        if not self._loading:
            self._set({"opacity": round(self.opacity_var.get()) / 100.0}, prop_key="opacity")

    def _on_shape(self, e):
        e.widget.selection_clear()
        key = {lbl: k for k, lbl in SHAPES}[self.shape_var.get()]
        props = {"shape": key}
        icon = self.icon()
        if key == "text" and icon is not None and not icon.text:
            props["text"] = "A"
        self._set(props, merge=False)

    def _on_pattern_color(self, e):
        """Worked out (darker or lighter), or a color of your own (asked for at once)."""
        self.pattern_cb.selection_clear()
        choice = self.pattern_cb.get()
        side = next((k for k, v in WORKED.items() if v == choice), None)
        if side is not None:
            self._set({"fill": None, "side": side}, merge=False)
            return
        self._choose_color("fill")
        self._load_props()   # cancelled: shows what it still is

    def _typed_text(self):
        if not self._loading:
            self._set({"text": self.text_var.get()[:12]}, prop_key="text")

    def _choose_color(self, prop):
        icon = self.icon()
        if icon is None:
            return
        start = getattr(icon, prop) or "#ffffff"
        if icon.shape == PATTERN:   # starts from the color it has now
            start = pattern_color(icon, self.session.base())
        got = colorchooser.askcolor(color=start, parent=self,
                                    title="Pattern color" if icon.shape == PATTERN
                                    else f"Icon {prop}")
        if got and got[1]:
            self._set({prop: str(got[1]).lower()}, merge=False)

    def _on_layer(self, e):
        sel = self.layers.curselection()
        ids = self._layer_ids()
        if sel and sel[0] < len(ids):
            self.selected = ids[sel[0]]
            self.refresh()

    def _on_mode(self, e):
        self.mode_cb.selection_clear()
        mode = {t: k for k, t in MODES}[self.mode_cb.get()]
        self._set({"mode": mode}, merge=False)

    def _fill_add_menu(self):
        m = self.add_menu
        m.delete(0, "end")
        for pal in self.app.doc.all_icon_palettes():
            sub = tk.Menu(m, tearoff=False)
            for icon in pal.icons:   # each with its picture (10.04)
                sub.add_command(label=icon.name or icon.label(), compound="left",
                                image=icon_menu_image(icon, self.app.px, sub),
                                command=lambda i=icon: self._add(i))
            m.add_cascade(label=pal.name, menu=sub)

    def _add(self, palette_icon):
        if self._may_edit(None):
            self.selected = self.session.add(palette_icon)
            self.refresh()

    def _duplicate(self):
        if self._own_selected() and self._may_edit(self.selected):
            self.selected = self.session.duplicate(self.selected)
            self.refresh()

    def _selected_inherited(self):
        """(icon, taken off?) of the selected inherited layer, or None."""
        for i, src, _t, off in self._inherited():
            if self._inherited_id(i, src) == self.selected:
                return i, off
        return None

    def _delete_tip(self):
        got = self._selected_inherited()
        if got is not None:
            return ("Show this icon on this hex again" if got[1] else
                    "Take this icon off this hex only: its tag, swatch and color stay")
        return "Delete the selected icon"

    def _delete(self):
        got = self._selected_inherited()
        if got is not None and hasattr(self.session, "set_hidden"):
            self.session.set_hidden(got[0].id, not got[1])
            self.refresh()
            return
        if self._own_selected() and self._may_edit(self.selected):
            self.session.remove(self.selected)
            self.selected = None
            self.refresh()

    def _move(self, delta):
        if self._own_selected() and self._may_edit(self.selected):
            self.session.move(self.selected, delta)
            self.refresh()

    def _save_to_palette(self, keep_position=False):
        """Keep the selected icon in an icon palette (8.09): its look, or (keep_position)
        its look and its place in the hex. It goes to the Icon Stamp's palette, or to "My
        icons" when that one is built in."""
        icon = self.icon()
        if icon is None or not self._own_selected():
            return
        doc = self.app.doc
        if not doc.allows(EDIT_ICON_PALETTES):
            self.app.explain_blocked(EDIT_ICON_PALETTES)
            return
        if not self._may_edit(self.selected):   # saving links the icon to the palette's
            return
        pal = doc.icon_palette(doc.active_icon_palette)
        where = MY_ICONS if pal is None or pal.builtin else pal.name
        title = "Save icon with its position" if keep_position else "Save icon to palette"
        name = StringDialog(self, self.px, title, f"Icon name (it goes in “{where}”):",
                            icon.name or icon.label()).show()
        if name is not None:
            self.session.save_to_palette(self.selected, name, keep_position)
            self.refresh()

    def _unlink(self):
        if self._own_selected() and self._may_edit(self.selected):
            self.session.unlink(self.selected)
            self.refresh()

    def _choose_tags(self):
        doc = self.app.doc
        tags = [t for t in doc.walk() if doc.is_in_map(t)]
        got = TagChoiceDialog(self, self.px, self.app.fonts, [(t, doc.path(t)) for t in tags],
                              self.scope_tags).show()
        if got is not None:
            self.scope_tags = got
            if got:
                self.scope_var.set("tags")
            self.refresh()

    # ------------------------------------------------------------ drawing
    def _center(self):
        return self.canvas_size / 2.0, self.canvas_size / 2.0

    def _on_plain(self):
        self.app.settings.set("editor_plain", self.plain_var.get())
        self.draw()

    @staticmethod
    def _corners(cx, cy, r, pointy):
        start = 30 if pointy else 0
        pts = []
        for i in range(6):
            a = math.radians(60 * i - start)
            pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
        return pts

    def _draw_neighbors(self, cx, cy, r, pointy):
        """The six hexes around, faint: all their fills first, then their icons (which
        may reach into this hex, as on the map)."""
        around = []
        for (dq, dr), fill, icons in self.session.neighbors():
            nx, ny = hex_to_pixel(dq, dr, r, pointy)
            around.append((cx + nx, cy + ny, fill, icons))
            self.canvas.create_polygon(self._corners(cx + nx, cy + ny, r * 0.985, pointy),
                                       fill=blend(fill, theme.FIELD, NEIGHBOR_FADE), outline="",
                                       tags=("around",))
        return around

    def draw(self):
        c = self.canvas
        c.delete("all")
        cx, cy = self._center()
        r = self.radius
        pointy = self.session.pointy()
        family = self.app.fonts.ui.actual("family")
        around = [] if self.plain_var.get() else self._draw_neighbors(cx, cy, r, pointy)
        pts = self._corners(cx, cy, r, pointy)
        base = self.session.base()
        photo = self.session.photo()[0]
        shown = None
        if photo is not None and self.app.photos.available:
            hx, hy = self.session.hex_world()
            shown = self.app.photos.hex_image(photo, r, pointy, 0.0, (cx, cy), (hx * r, hy * r))
        self._photo_img = shown[0] if shown else None   # Tk forgets images nobody holds
        c.create_polygon(pts, fill=base, outline="")
        if shown:
            c.create_image(shown[1], shown[2], image=self._photo_img)
        for nx, ny, fill, icons in around:
            for icon in icons:
                draw_icon(c, icon, nx, ny, r, pointy, fill, family, ("around",), NEIGHBOR_FADE)
        # Icons clipped to the hex: the part that is cut off shows faintly, so it can
        # still be placed with care.
        for icon in self.session.icons():
            if icon.shape == PATTERN:   # always cut to the hex: drawn whole, faintly
                draw_icon(c, icon, cx, cy, r, pointy, base, family, ("clipped",), CLIPPED_FADE,
                          clip=math.hypot(icon.x, icon.y) + icon.scale * 1.05)
            elif icon.clip:
                whole = icon.copy()
                whole.clip = whole.shadow = False
                whole.outline = None
                draw_icon(c, whole, cx, cy, r, pointy, base, family, ("clipped",), CLIPPED_FADE)
        # Read-only underneath: the tags' pattern (11.15), the color's icons (edited in the
        # swatch editor), the tag icon; not those taken off the hex (11.16).
        names = []
        for icon, src, tag, off in self._inherited():
            if off:
                continue
            draw_icon(c, icon, cx, cy, r, pointy, base, family,
                      ("coloricon",) if src == "color" else ("tagicon",))
            if tag is not None:
                names.append(f"'{self.app.doc.tags[tag].name}'")
        if names:
            c.create_text(self.px(8), self.canvas_size - self.px(8), anchor="sw",
                          text=f"Underneath: icon{'s' if len(names) > 1 else ''} from "
                               f"tag{'s' if len(names) > 1 else ''} {' and '.join(names)}",
                          fill=theme.MUTED, font=self.app.fonts.small)
        for icon in self.session.icons():
            draw_icon(c, icon, cx, cy, r, pointy, base, family, ("icon",))
        # The hex itself: a see-through outline on top, so nothing hides it.
        c.create_polygon(pts, fill="", outline=theme.BORDER, width=2)
        icon = self.icon()
        if icon is not None:
            box = screen_box(icon, cx, cy, r)
            c.create_polygon([v for p in box for v in p], fill="", outline=theme.ACCENT, width=1.5)
            hs = self.px(5)
            for x, y in box:
                c.create_rectangle(x - hs, y - hs, x + hs, y + hs, fill=theme.ACCENT,
                                   outline=theme.ON_ACCENT)
            kx, ky = self._knob(icon)
            tx, ty = (box[0][0] + box[1][0]) / 2, (box[0][1] + box[1][1]) / 2
            c.create_line(tx, ty, kx, ky, fill=theme.ACCENT, width=1.5)
            c.create_image(kx, ky, image=icon_image("knob", scale_of(self.px), master=c))

    def _knob(self, icon):
        """The rotation knob sits beyond the middle of the box's top edge."""
        cx, cy = self._center()
        box = screen_box(icon, cx, cy, self.radius)
        tx, ty = (box[0][0] + box[1][0]) / 2, (box[0][1] + box[1][1]) / 2
        ox, oy = cx + icon.x * self.radius, cy + icon.y * self.radius
        d = math.hypot(tx - ox, ty - oy) or 1.0
        ext = self.px(26)
        return tx + (tx - ox) / d * ext, ty + (ty - oy) / d * ext

    # ------------------------------------------------------------ mouse
    def _on_press(self, e):
        cx, cy = self._center()
        r = self.radius
        icon = self.icon()
        grab = self.px(9)
        if icon is not None:
            kx, ky = self._knob(icon)
            ox, oy = cx + icon.x * r, cy + icon.y * r
            if math.hypot(e.x - kx, e.y - ky) <= grab:
                self._start("rotate", icon, e, ox=ox, oy=oy)
                return
            for x, y in screen_box(icon, cx, cy, r):
                if math.hypot(e.x - x, e.y - y) <= grab:
                    self._start("scale", icon, e, ox=ox, oy=oy,
                                d0=max(1.0, math.hypot(e.x - ox, e.y - oy)))
                    return
        for cand in reversed(self.session.icons()):
            if hit_test(cand, cx, cy, r, e.x, e.y):
                self.selected = cand.id
                self.refresh()
                self._start("move", cand, e)
                return
        if self.session.photo()[0] is not None and math.hypot(e.x - cx, e.y - cy) <= r:
            self.selected = PHOTO_ID   # empty space inside the hex: the base photo
            self.refresh()
            self._start("move", self.icon(), e)
            return
        self.selected = None
        self.refresh()

    def _may_edit(self, iid):
        """Whether the mode allows editing this layer; if not, say why."""
        if self.session.can_edit(iid):
            return True
        self.session.explain(iid)
        self._load_props()
        return False

    def _start(self, kind, icon, e, **kw):
        if not self._may_edit(icon.id):
            return
        labels = {"move": "Move icon", "scale": "Scale icon", "rotate": "Rotate icon"}
        what = "photo" if icon.id == PHOTO_ID else "icon"
        self.session.begin(labels[kind].replace("icon", what), icon.id)
        self._drag = dict(kind=kind, x0=e.x, y0=e.y, icon=icon.copy(), **kw)

    def _on_drag(self, e):
        d = self._drag
        if d is None:
            return
        icon = d["icon"]
        r = self.radius
        if d["kind"] == "move":
            props = {"x": icon.x + (e.x - d["x0"]) / r, "y": icon.y + (e.y - d["y0"]) / r}
        elif d["kind"] == "scale":
            f = math.hypot(e.x - d["ox"], e.y - d["oy"]) / d["d0"]
            props = {"scale": max(MIN_SCALE, min(MAX_SCALE, icon.scale * f))}
            if icon.id == PHOTO_ID:
                props["scale"] = icon.scale * f * ICON_BASE  # back to the photo's own scale
        else:
            angle = math.degrees(math.atan2(e.y - d["oy"], e.x - d["ox"])) + 90.0
            if icon.flip_v:
                angle += 180.0
            if e.state & 0x1:  # Shift snaps to 15 degree steps
                angle = round(angle / 15.0) * 15.0
            props = {"rotation": angle % 360.0}
        self.session.update(self.selected, props, self.scope_var.get(), self.scope_tags)
        self.refresh()

    def _on_release(self, e):
        if self._drag is not None:
            self._drag = None
            self.session.commit()
            self.refresh()

    # ------------------------------------------------------------ closing
    def show(self):
        """For the modal (tag icon) editor: wait until closed."""
        previous = self.grab_current()  # the tag dialog that opened it
        self.grab_set()
        self.wait_window()
        if previous is not None:
            try:
                previous.grab_set()
            except tk.TclError:
                pass

    def finish(self, ok):
        """OK or Cancel for something new being made (see the session's `finish`)."""
        self.session.finish(ok)
        self.close()

    def close(self):
        if self._drag is not None:
            self.session.commit()
        if not self.modal:
            self.app.doc.seal_history()
            if self.on_close is not None:
                self.on_close()
            else:
                self.app.icon_editor = None
        self.destroy()


class TagChoiceDialog(Dialog):
    """Pick any number of tags (for the "All hexes with these tags" scope)."""

    def __init__(self, parent, px, fonts, choices, chosen):
        super().__init__(parent, "Choose tags", px)
        self.ids = [t for t, _ in choices]
        ttk.Label(self.body, text="Edits reach linked copies on hexes with any of:").pack(
            anchor="w", pady=(0, px(6)))
        self.lb = make_listbox(self.body, fonts, height=10, width=40, selectmode="multiple")
        self.lb.pack(fill="both", expand=True)
        for i, (tid, path) in enumerate(choices):
            self.lb.insert("end", path)
            if tid in chosen:
                self.lb.selection_set(i)
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)

    def ok(self):
        self.result = [self.ids[i] for i in self.lb.curselection()]
        self.close()

