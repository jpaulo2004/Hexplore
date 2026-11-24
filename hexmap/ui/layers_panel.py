"""The Layers section of the left panel: the map's Levels, top of the stack first,
and its Scales, biggest hexes first.

Click a Level to work on it. Adding, renaming, moving and deleting Levels and
changing the Scales change the map (Paint only, like the tag library); showing
another Level or Scale doesn't.

Like layers in a paint program (7.16), each Level's row has an eye, which shows or
hides it under or over the working Level, and an opacity (the % on the right):
drag it sideways, or click it to type a number. These change the view, not the map.

Image layers (8.15) are rows of their own among the Levels, with an eye and an
opacity too. Clicking one picks it (to rename, move or delete it) without changing
the working Level: an image has no hexes to work on. A picked image shows handles on
the map, and number boxes here for its exact place and a Lock box (8.16).
"""

import tkinter as tk
from tkinter import messagebox, ttk

from ..images import MIN_SIZE
from ..model import EDIT_LEVELS, TagError
from ..hexmath import MAX_ACROSS
from ..sheets import DEFAULT_ACROSS, FIT_ONE, FIT_SHARED, FITS, SURFACE
from .dialogs import ScaleDialog, StringDialog
from .drag_reorder import THRESHOLD, for_treeview
from .icon_images import icon_image, scale_of
from .widgets import Chevron, Description, TreeTooltip
from .theme import ACCENT, MUTED

IMAGE_FG = "#c9b98f"   # image layers' rows: a warm grey, apart from the Levels

SCRUB_PX = 2   # pixels (before scaling) of a sideways drag per 1% of opacity
# Names suggested for new Scales, biggest first (7.20): a larger Scale gets the next
# name up from the top one, a smaller the next down from the smallest.
SCALE_NAMES = ("World", "Continent", "Kingdom", "Region", "Local", "Town", "Street",
               "Building", "Room")


class LayersPanel:
    def __init__(self, parent, app):
        self.app = app
        self.doc = app.doc
        px = app.px
        # Descriptions fold away (9.07); the longer part of each is in its tooltip.
        self.hint = Description(parent, app, "layers.levels", wrap=px(300))
        self.hint.pack(anchor="w", pady=(0, px(6)))
        frame = ttk.Frame(parent)
        frame.pack(fill="x")
        self.tree = ttk.Treeview(frame, show="tree", height=4, selectmode="browse",
                                 style="Levels.Treeview", columns=("opacity",))
        self.tree.column("#0", stretch=True)
        self.tree.column("opacity", width=px(46), anchor="e", stretch=False)
        self.tree.tag_configure("shown", foreground=ACCENT, font=app.fonts.bold)
        self.tree.tag_configure("empty", foreground=MUTED)
        self.tree.tag_configure("image", foreground=IMAGE_FG)
        self.tree.tag_configure("picked", foreground=ACCENT)
        # Each row's eye, % and name say what they do (9.06).
        TreeTooltip(self.tree, self._row_tip)
        self.image = None   # the image layer picked in the list, or None (8.15)
        # The eyes (icons eye-shown, eye-hidden, eye-working, 9.17): open, closed, and
        # the working Level's, in the selected row's white since it is always drawn.
        self.eyes = {k: icon_image(f"eye-{k}", scale_of(px), master=self.tree)
                     for k in ("shown", "hidden", "working")}
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_pick)
        self.tree.bind("<Double-1>", self._on_double)
        # The eye and the % come first, so a press on them neither picks the row nor
        # starts dragging it.
        self._scrub = None
        self.tree.bind("<ButtonPress-1>", self._on_press, add="+")
        self.tree.bind("<B1-Motion>", self._on_motion, add="+")
        self.tree.bind("<ButtonRelease-1>", self._on_release, add="+")
        self.tree.bind("<Motion>", self._on_hover, add="+")
        # Drag a Level above or below another (7.12): one undo step, Paint only.
        self.drag = for_treeview(self.tree, self._dropped, lambda lid: self._allowed(), px)
        self.buttons = []
        for row in ((("Add above", lambda: self.add(0)), ("Add below", lambda: self.add(1)),
                     ("Rename...", self.rename)),
                    (("Move up", lambda: self.move(-1)), ("Move down", lambda: self.move(1)),
                     ("Delete", self.delete)),
                    (("Add image...", app.import_image),)):
            f = ttk.Frame(parent)
            f.pack(fill="x", pady=(px(6), 0))
            for text, cmd in row:
                b = ttk.Button(f, text=text, style="Small.TButton", takefocus=0, command=cmd)
                b.pack(side="left", padx=(0, px(4)))
                self.buttons.append(b)
        self._build_place_box(parent, f)
        self.stack_note = Description(parent, app, "layers.stack", wrap=px(300))
        self.stack_note.pack(anchor="w", pady=(px(6), 0))
        self.image_note = Description(parent, app, "layers.images", wrap=px(300))
        self.image_note.pack(anchor="w", pady=(px(4), 0))

        ttk.Label(parent, text="Scales", style="Sub.TLabel").pack(anchor="w",
                                                                  pady=(px(12), px(3)))
        self.scale_tree = ttk.Treeview(parent, show="tree", height=3, selectmode="browse")
        self.scale_tree.tag_configure("shown", foreground=ACCENT, font=app.fonts.bold)
        self.scale_tree.pack(fill="x")
        self.scale_tree.bind("<<TreeviewSelect>>", self._on_pick_scale)
        self.scale_buttons = []
        for row in ((("Rename...", self.rename_scale), ("Size...", self.resize_scale)),
                    (("Add larger", lambda: self.add_scale(larger=True)),
                     ("Add smaller", self.add_scale)),
                    (("Remove largest", lambda: self.remove_scale("top")),
                     ("Remove smallest", self.remove_scale))):
            f = ttk.Frame(parent)
            f.pack(fill="x", pady=(px(6), 0))
            for text, cmd in row:
                b = ttk.Button(f, text=text, style="Small.TButton", takefocus=0, command=cmd)
                b.pack(side="left", padx=(0, px(4)))
                self.scale_buttons.append(b)
        self.scale_note = Description(parent, app, "layers.scales", wrap=px(300))
        self.scale_note.pack(anchor="w", pady=(px(4), 0))
        # A small fold under the Scales for options few will need (7.22). It starts
        # closed; its header says when an option in it is on.
        self.adv_bar = ttk.Frame(parent, cursor="hand2")
        self.adv_bar.pack(anchor="w", pady=(px(8), 0))
        self.adv_chevron = Chevron(self.adv_bar, px, 10, "right")
        self.adv_chevron.pack(side="left", padx=(0, px(3)))
        self.adv_head = ttk.Label(self.adv_bar, text="", style="Sub.TLabel", cursor="hand2")
        self.adv_head.pack(side="left")
        for w in (self.adv_bar, self.adv_chevron, self.adv_head):
            w.bind("<Button-1>", lambda e: self.toggle_advanced())
        self.adv_body = ttk.Frame(parent)
        self.around_var = tk.BooleanVar(value=bool(app.settings.get("show_around")))
        ttk.Checkbutton(self.adv_body, text="Show the big hexes around",
                        variable=self.around_var, takefocus=0,
                        command=self._around_changed).pack(anchor="w", pady=(px(4), 0))
        self.adv_open = False
        self._advanced_head()
        self._refreshing = False

    # ------------------------------------------------------------ advanced fold (7.22)
    def _advanced_head(self):
        self.adv_chevron.set("down" if self.adv_open else "right")
        on = "    big hexes around shown" if self.around_var.get() else ""
        self.adv_head.configure(text=f"Advanced{on}")

    def toggle_advanced(self):
        self.adv_open = not self.adv_open
        if self.adv_open:
            self.adv_body.pack(anchor="w", fill="x", after=self.adv_bar)
        else:
            self.adv_body.pack_forget()
        self._advanced_head()

    def _around_changed(self):
        self.app.set_show_around(self.around_var.get())
        self._advanced_head()

    # ------------------------------------------------------------ eyes and opacity
    def refresh_stack(self):
        """Put each row's eye and % in step with the map (Document.view_of)."""
        doc, tree = self.doc, self.tree
        work = doc.sheet.level
        for lid in tree.get_children():
            if doc.image_layer(lid) is not None:
                v = doc.image_view(lid)
                tree.item(lid, image=self.eyes["shown" if v.shown else "hidden"],
                          values=(f"{v.opacity}%",))
                continue
            v = doc.view_of(lid)
            if lid == work:
                eye, pct = "working", v.work_opacity
            else:
                eye, pct = ("shown" if v.shown else "hidden"), v.opacity
            tree.item(lid, image=self.eyes[eye], values=(f"{pct}%",))
        keys = self.app.shortcut_text("level.ghost")
        if len(doc.levels) < 2:
            self.stack_note.set("Add a Level to stack it over or under this one.",
                                "Its eye shows or hides it, and its % says how strongly it "
                                "draws.")
        else:
            self.stack_note.set(
                "The bold Level is the one you work on: it always shows.",
                "Click an eye to show or hide another Level; drag a % sideways, or click "
                "it, to set how strongly a Level draws."
                + (f" {keys} hides the other Levels or brings them back." if keys else ""))

    def _part(self, x, y):
        """Which part of a row is at (x, y): "eye", "opacity" or None."""
        tree = self.tree
        if tree.identify_column(x) == "#1":
            return "opacity"
        element = tree.identify_element(x, y)
        return "eye" if "image" in element or "indicator" in element else None

    def opacity_of(self, lid):
        """The % on a row: an image's opacity, the working Level's working opacity, or
        how strongly another Level shows."""
        if self.doc.image_layer(lid) is not None:
            return self.doc.image_view(lid).opacity
        v = self.doc.view_of(lid)
        return v.work_opacity if lid == self.doc.sheet.level else v.opacity

    def _row_tip(self, lid):
        """A row's tooltip (9.06): what its eye, its % and its name do."""
        if self.doc.image_layer(lid) is not None:
            return ("An image layer. Eye: show or hide it. %: drag sideways or click to set "
                    "how strongly it shows. Click the name to place it on the map; drag the "
                    "row to move it among the Levels.")
        if self.doc.level(lid) is None:
            return ""
        return ("A Level. Eye: show or hide it (the one you work on always shows). %: drag "
                "sideways or click to set how strongly it shows. Click the name to work on "
                "it; double-click to rename it; drag the row to move it.")

    def _name(self, lid):
        im = self.doc.image_layer(lid)
        return im.name if im is not None else self.doc.level(lid).name

    def _shown(self, lid):
        """Whether a row's eye is open (the working Level's always is)."""
        doc = self.doc
        if doc.image_layer(lid) is not None:
            return doc.image_view(lid).shown
        return lid == doc.sheet.level or doc.view_of(lid).shown

    def set_opacity(self, lid, value):
        if self.doc.image_layer(lid) is not None:
            self.doc.set_image_view(lid, opacity=value)
        elif lid == self.doc.sheet.level:
            self.doc.set_level_view(lid, work_opacity=value)
        else:
            self.doc.set_level_view(lid, opacity=value)

    def toggle_eye(self, lid):
        doc = self.doc
        if doc.image_layer(lid) is not None:
            shown = not doc.image_view(lid).shown
            doc.set_image_view(lid, shown=shown)
            name = doc.image_layer(lid).name
            self.app.flash_status(f"{name} shown at {doc.image_view(lid).opacity}%." if shown
                                  else f"{name} hidden.")
            return
        name = doc.level(lid).name
        if lid == doc.sheet.level:
            self.app.flash_status(f"{name} is the Level you work on, so it is always drawn.")
            return
        shown = not doc.view_of(lid).shown
        doc.set_level_view(lid, shown=shown)
        self.app.flash_status(f"{name} shown at {doc.view_of(lid).opacity}%." if shown
                              else f"{name} hidden.")

    def ask_opacity(self, lid):
        doc = self.doc
        name = self._name(lid)
        if doc.image_layer(lid) is not None:
            prompt = f"How strongly the image {name} draws (0 to 100%):"
        elif lid == doc.sheet.level:
            prompt = (f"How strongly {name} draws over the Levels under it while you work "
                      "on it (0 to 100%):")
        else:
            prompt = (f"How strongly {name} shows while you work on another Level "
                      "(0 to 100%):")
        text = StringDialog(self.tree, self.app.px, "Opacity", prompt,
                            str(self.opacity_of(lid))).show()
        if text is None:
            return
        try:
            value = int(round(float(text.strip().rstrip("%"))))
        except ValueError:
            messagebox.showinfo("Opacity", "Type a number from 0 to 100.", parent=self.tree)
            return
        self.set_opacity(lid, value)

    def _on_press(self, e):
        lid = self.tree.identify_row(e.y)
        part = self._part(e.x, e.y) if lid else None
        if part == "eye":
            self.toggle_eye(lid)
            return "break"
        if part == "opacity":
            self._scrub = {"lid": lid, "x": e.x, "start": self.opacity_of(lid), "moved": False}
            return "break"
        return None

    def _on_motion(self, e):
        sc = self._scrub
        if sc is None:
            return None
        dx = e.x - sc["x"]
        if not sc["moved"]:
            if abs(dx) < THRESHOLD:
                return "break"
            sc["moved"] = True
            lid = sc["lid"]
            if not self._shown(lid):
                self.app.flash_status(f"{self._name(lid)} is hidden: click its eye to see it.")
        self.set_opacity(sc["lid"], sc["start"] + int(dx / max(1, self.app.px(SCRUB_PX))))
        return "break"

    def _on_release(self, e):
        sc, self._scrub = self._scrub, None
        if sc is None:
            return None
        if not sc["moved"]:
            self.ask_opacity(sc["lid"])
        return "break"

    def _on_double(self, e):
        # A double-click on the eye or the % is two quick clicks there, not a rename.
        if self._part(e.x, e.y) is None and self.tree.identify_row(e.y):
            self.rename()

    def _on_hover(self, e):
        part = self._part(e.x, e.y) if self.tree.identify_row(e.y) else None
        cursor = {"opacity": "sb_h_double_arrow", "eye": "hand2"}.get(part, "")
        if not (self.drag.dragging or str(self.tree.cget("cursor")) == cursor):
            self.tree.configure(cursor=cursor)

    # ------------------------------------------------------------ showing
    def refresh(self):
        doc, tree = self.doc, self.tree
        self._refreshing = True
        tree.delete(*tree.get_children())
        shown = doc.sheet.level
        if self.image is not None and doc.image_layer(self.image) is None:
            self.image = None
        missing = self.app.missing_images()
        rows = doc.layer_rows()
        for kind, obj in rows:
            if kind == "image":
                note = "picture missing" if obj.asset in missing else "image"
                tags = ("image", "picked") if obj.id == self.image else ("image",)
                tree.insert("", "end", iid=obj.id, text=f" {obj.name}    {note}", tags=tags)
                continue
            lv = obj
            n = len(doc.layers.get((lv.id, 0), ()))
            text = f"{lv.name}    {n} hex{'es' if n != 1 else ''}" if n else f"{lv.name}    empty"
            text = " " + text   # clear of the eye
            tags = ("shown",) if lv.id == shown else (() if n else ("empty",))
            tree.insert("", "end", iid=lv.id, text=text, tags=tags)
        picked = self.image or shown
        tree.selection_set(picked)
        tree.see(picked)
        self._refreshing = False
        self.tree.configure(height=max(3, min(8, len(rows))))
        self.refresh_stack()
        app = self.app
        down, up = app.shortcut_text("level.down"), app.shortcut_text("level.up")
        keys = f" {down} goes down, {up} up." if down or up else ""
        self.hint.set("Levels: sky islands above the Surface, caves below.",
                      f"Each Level has its own hexes on the same grid.{keys} Drag a Level "
                      "to move it.")
        self.buttons[5].state(["disabled"] if shown == SURFACE and self.image is None
                              else ["!disabled"])
        self.refresh_images_note()
        self.show_place()
        self.refresh_scales()

    # ------------------------------------------------------------ an image's place (8.16)
    PLACE_FIELDS = (("X", "x", 0.5), ("Y", "y", 0.5), ("Width", "width", 0.5),
                    ("Height", "height", 0.5), ("Rotation", "rotation", 1.0))

    def _build_place_box(self, parent, after):
        """Number boxes for the picked image's centre, size and rotation, and its Lock
        box; shown (after the buttons) only while an image is picked."""
        px = self.app.px
        box = self.place_box = ttk.Frame(parent)
        self._place_after = after
        self.place_vars, self.place_spins, self._shown_text = {}, {}, {}
        for i, (label, key, step) in enumerate(self.PLACE_FIELDS):
            row, col = divmod(i, 2)
            var = self.place_vars[key] = tk.StringVar()
            ttk.Label(box, text=label).grid(row=row, column=2 * col, sticky="w",
                                            padx=(0 if col == 0 else px(10), px(4)), pady=px(2))
            if key == "rotation":
                sp = ttk.Spinbox(box, textvariable=var, from_=0, to=359, increment=step,
                                 wrap=True, width=7, command=lambda k=key: self._place_typed(k))
            else:
                low = MIN_SIZE if key in ("width", "height") else -1e6
                sp = ttk.Spinbox(box, textvariable=var, from_=low, to=1e6, increment=step,
                                 width=7, command=lambda k=key: self._place_typed(k))
            sp.grid(row=row, column=2 * col + 1, sticky="w", pady=px(2))
            for ev in ("<Return>", "<KP_Enter>", "<FocusOut>"):
                sp.bind(ev, lambda e, k=key: self._place_typed(k))
            self.place_spins[key] = sp
        self.lock_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(box, text="Lock", variable=self.lock_var, takefocus=0,
                        command=self._lock_changed).grid(row=2, column=2, columnspan=2,
                                                         sticky="w", padx=(px(10), 0))
        Description(box, self.app, "layers.place", wrap=px(300),
                    text="Center and size in base Scale hexes, rotation in degrees.",
                    more="On the map: drag the picture to move it, a corner to resize it "
                         "(Shift keeps its shape), the round knob to turn it (Shift: 15° "
                         "steps).").grid(row=3, column=0, columnspan=4, sticky="w",
                                         pady=(px(3), 0))

    def show_place(self, place=None):
        """Show the picked image's place in the number boxes (`place` while it is being
        dragged), or hide them when no image is picked."""
        im = self.doc.image_layer(self.image) if self.image else None
        if im is None:
            self.place_box.pack_forget()
            return
        if not self.place_box.winfo_ismapped():
            self.place_box.pack(after=self._place_after, fill="x", pady=(self.app.px(6), 0))
        values = dict(zip(("x", "y", "width", "height", "rotation"), place or im.place))
        for key, var in self.place_vars.items():
            text = f"{values[key]:.2f}".rstrip("0").rstrip(".") if key != "rotation" else \
                f"{values[key]:.1f}".rstrip("0").rstrip(".")
            if text in ("-0", ""):
                text = "0"
            self._shown_text[key] = text
            var.set(text)
            self.place_spins[key].state(["disabled"] if im.locked else ["!disabled"])
        self.lock_var.set(im.locked)

    def _place_typed(self, key):
        """A number box was changed (typed and Enter, left, or its arrows): one undo
        step; the arrows' and the typing's steps in one box join up."""
        im = self.doc.image_layer(self.image) if self.image else None
        if im is None:
            return
        text = self.place_vars[key].get().strip()
        if text == self._shown_text.get(key):
            return   # unchanged (a rounded number shown is not a change)
        try:
            value = float(text)
        except ValueError:
            self.show_place()
            return
        if not self._allowed():
            self.show_place()
            return
        place = dict(zip(("x", "y", "width", "height", "rotation"), im.place))
        place[key] = value
        self.doc.set_image_place(im.id, tuple(place[k] for k in ("x", "y", "width", "height",
                                                                  "rotation")),
                                 label="Place image", merge_key=("image box", im.id, key))
        self.show_place()

    def _lock_changed(self):
        im = self.doc.image_layer(self.image) if self.image else None
        if im is None:
            return
        if not self._allowed():
            self.lock_var.set(im.locked)
            return
        self.doc.set_image_locked(im.id, self.lock_var.get())

    def refresh_images_note(self):
        """Under the list: what an image row is, or that images need Pillow."""
        doc = self.doc
        if not doc.images:
            self.image_note.set("", "")
        elif not self.app.image_tiles.available:
            self.image_note.set("Images need Pillow to show (Help > Install Pillow...).",
                                "Until then each shows as an outline on the map.")
        else:
            self.image_note.set("Images sit among the Levels but have no hexes.",
                                "So an image is never the Level you work on. Click one to "
                                "pick it.")

    # ------------------------------------------------------------ scales
    def refresh_scales(self):
        """The Scales, biggest first, numbered from the base (iids are the numbers)."""
        doc, tree = self.doc, self.scale_tree
        self._refreshing = True
        tree.delete(*tree.get_children())
        k = doc.sheet.scale
        many = len(doc.scales) > 1
        for i in range(doc.top_scale, doc.bottom_scale + 1):
            sc = doc.scale_of(i)
            text = sc.name
            if i != doc.top_scale:
                text += f"    {sc.across} across"
                if sc.fit == FIT_SHARED:
                    text += ", shared rows"
            if i == 0 and many:
                text += "    (base)"
            tree.insert("", "end", iid=str(i), text=text, tags=("shown",) if i == k else ())
        tree.selection_set(str(k))
        tree.configure(height=max(2, min(6, len(doc.scales))))
        self._refreshing = False
        back = self.app.shortcut_text("scale.up")
        self.scale_note.set(
            "Alt+click a hex to see it at the next smaller Scale.",
            "The base Scale holds the grid. It and the Scales above it are shown whole: "
            f"click one here. {back + ' or ' if back else ''}A Scale higher in this list goes "
            "back up. Hexes show their big hex's paint and tags until you give them their "
            "own.")
        self.scale_buttons[-2].state(["disabled"] if doc.top_scale == 0 else ["!disabled"])
        self.scale_buttons[-1].state(["disabled"] if doc.bottom_scale == 0 else ["!disabled"])

    def _on_pick_scale(self, e):
        if self._refreshing:
            return
        sel = self.scale_tree.selection()
        if not sel:
            return
        k = int(sel[0])
        if k != self.doc.sheet.scale:
            self.app.show_scale(k)
            if self.doc.sheet.scale != k:
                self.refresh_scales()

    def _picked_scale(self):
        sel = self.scale_tree.selection()
        return int(sel[0]) if sel else self.doc.sheet.scale

    def rename_scale(self):
        if not self._allowed():
            return
        k = self._picked_scale()
        name = StringDialog(self.tree, self.app.px, "Rename scale", "New name:",
                            self.doc.scale_name(k)).show()
        if name is not None:
            self.doc.rename_scale(k, name)

    def resize_scale(self):
        if not self._allowed():
            return
        doc = self.doc
        k = self._picked_scale()
        if k == doc.top_scale:
            messagebox.showinfo("Scale size", f"{doc.scale_name(k)} is the biggest Scale, so "
                                "it has no size of its own: each Scale's size says how many "
                                "of its hexes fit across one of the Scale above. The grid "
                                "is set in the Grid section.", parent=self.tree)
            return
        name, above, sc = doc.scale_name(k), doc.scale_name(k - 1), doc.scale_of(k)
        got = ScaleDialog(self.tree, self.app.px, "Scale size and fit",
                          f"How {name} hexes sit in {above} hexes:", None, sc.across,
                          f"How many {name} hexes fit across one {above} hex (2 to "
                          f"{MAX_ACROSS}).", sc.fit).show()
        if got is None:
            return
        try:
            doc.set_across(k, got[1], got[2])
        except TagError as exc:
            messagebox.showinfo("Scale size", str(exc), parent=self.tree)

    def _suggest_name(self, larger):
        """A name for a new Scale: the next up (or down) from the end it joins, if that
        name is on the SCALE_NAMES ladder, else Region (or Local); never one in use."""
        doc = self.doc
        end = doc.scale_name(doc.top_scale if larger else doc.bottom_scale)
        step = -1 if larger else 1
        name = "Region" if larger else "Local"
        if end in SCALE_NAMES:
            i = SCALE_NAMES.index(end) + step
            name = SCALE_NAMES[i] if 0 <= i < len(SCALE_NAMES) else name
        taken = {sc.name for sc in doc.scales}
        base, n = name, 2
        while name in taken:
            name, n = f"{base} {n}", n + 1
        return name

    def add_scale(self, larger=False):
        """Add a Scale above the biggest (larger) or below the smallest: asks its name
        and size."""
        if not self._allowed():
            return
        doc = self.doc
        if larger:
            end = doc.scale_name(doc.top_scale)
            prompt = f"A Scale above {end}, with bigger hexes:"
            size = f"How many {end} hexes fit across one hex of the new Scale."
        else:
            end = doc.scale_name(doc.bottom_scale)
            prompt = f"A Scale below {end}, with smaller hexes:"
            size = f"How many hexes of the new Scale fit across one {end} hex."
        settings = self.app.settings
        fit = settings.get("scale_fit")   # the fit chosen last time (7.21)
        got = ScaleDialog(self.tree, self.app.px, "New scale", prompt,
                          self._suggest_name(larger), DEFAULT_ACROSS, size,
                          fit if fit in FITS else FIT_ONE).show()
        if got is None:
            return
        settings.set("scale_fit", got[2])
        if larger:
            doc.add_larger_scale(*got)
        else:
            doc.add_scale(*got)

    def remove_scale(self, end="bottom"):
        if not self._allowed():
            return
        doc = self.doc
        k = doc.bottom_scale if end == "bottom" else doc.top_scale
        if k == 0:
            messagebox.showinfo("Remove scale", "The base Scale holds the map's grid; it "
                                "stays.", parent=self.tree)
            return
        n = sum(len(cells) for (lid, s), cells in doc.layers.items() if s == k)
        if n and not messagebox.askyesno(
                "Remove scale", f"Remove the {doc.scale_name(k)} Scale and its {n} "
                f"hex{'es' if n != 1 else ''} on every Level? You can undo this.",
                parent=self.tree):
            return
        try:
            doc.remove_scale(end)
        except TagError as exc:
            messagebox.showinfo("Remove scale", str(exc), parent=self.tree)

    def _on_pick(self, e):
        if self._refreshing:
            return
        sel = self.tree.selection()
        if not sel:
            return
        if self.doc.image_layer(sel[0]) is not None:
            self.pick_image(sel[0])
            return
        was = self.image
        self.image = None
        if sel[0] != self.doc.sheet.level:
            self.app.show_level(sel[0])
        elif was is not None:
            self.refresh()
            self.app.image_picked(None)

    def pick_image(self, iid):
        """Pick an image layer in the list (None: back to the working Level)."""
        if iid == self.image:
            return
        self.image = iid
        self.refresh()
        self.app.image_picked(iid)

    # ------------------------------------------------------------ editing
    def _allowed(self):
        if not self.doc.allows(EDIT_LEVELS):
            self.app.explain_blocked(EDIT_LEVELS)
            return False
        return True

    def add(self, below):
        """Add a Level just above (0) or below (1) the one on screen."""
        if not self._allowed():
            return
        doc = self.doc
        i = doc.level_index(doc.sheet.level)
        surface = doc.level_index(SURFACE)
        # Suggest a name for where it goes: above the Surface is sky, below it caves.
        at = i + below
        base = "Sky" if at <= surface else "Underground"
        taken = {lv.name for lv in doc.levels}
        name, n = base, 2
        while name in taken:
            name, n = f"{base} {n}", n + 1
        name = StringDialog(self.tree, self.app.px, "New level", "Name of the new Level:",
                            name).show()
        if name is not None and name.strip():
            doc.add_level(name, at, above_images=bool(below))

    def rename(self):
        if not self._allowed():
            return
        im = self.doc.image_layer(self.image) if self.image else None
        if im is not None:
            name = StringDialog(self.tree, self.app.px, "Rename image", "New name:",
                                im.name).show()
            if name is not None:
                self.doc.rename_image(im.id, name)
            return
        lv = self.doc.level(self.doc.sheet.level)
        name = StringDialog(self.tree, self.app.px, "Rename level", "New name:", lv.name).show()
        if name is not None:
            self.doc.rename_level(lv.id, name)

    def move(self, delta):
        """Move the picked row (an image, else the working Level) one row up or down."""
        if self._allowed():
            self.doc.move_layer(self.image or self.doc.sheet.level, delta)

    def _dropped(self, lid, index):
        self.doc.move_layer_to(lid, index)

    def delete(self):
        if not self._allowed():
            return
        doc = self.doc
        im = doc.image_layer(self.image) if self.image else None
        if im is not None:
            if messagebox.askyesno("Delete image", f"Delete the image “{im.name}”? You can "
                                   "undo this.", parent=self.tree):
                doc.delete_image(im.id)
            return
        lv = doc.level(doc.sheet.level)
        n = len(doc.layers.get((lv.id, 0), ()))
        if n and not messagebox.askyesno(
                "Delete level", f"Delete the Level “{lv.name}” and its {n} "
                f"hex{'es' if n != 1 else ''}? You can undo this.", parent=self.tree):
            return
        try:
            doc.delete_level(lv.id)
        except TagError as exc:
            messagebox.showinfo("Delete level", str(exc), parent=self.tree)
