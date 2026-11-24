"""Edit > Icon Palettes... (8.09): make, rename, duplicate, reorder and delete icon
palettes, and add, edit, reorder and remove their icons. It has a window of its own
rather than a switch in Edit > Palettes..., because icons show as drawn thumbnails, not
as a list of colors.

An icon in a palette opens in the icon editor's single-icon mode (as a tag's icon does,
S2-16), through the sessions below, with its name, "Keep its position" and the tags it
carries (8.10) under the picture. `IconTagsDialog` is the Icons section's "Link icon to
tag" (8.10): tick the tags an icon carries.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from ..colors import CELL
from ..icons import ICON_TAGS, KEEP_POSITION, Icon
from ..icon_palettes import SCOPE_GLOBAL, make_palette_icon
from ..model import EDIT_ICON_PALETTES, TagError
from .dialogs import ChoiceDialog, Dialog, StringDialog
from .icon_strip import draw_icon_thumb, icon_text
from .place import center_window
from .theme import ACCENT, FIELD, MUTED, PANEL
from .widgets import Description, make_listbox, take_typing

BUILTIN_NOTE = ("Built-in icon palettes can't be changed. Duplicate this one to make your "
                "own copy.")
POSITION_NOTE = ("Its place in the hex counts only with “Keep its position”: stamping it "
                 "then puts it there instead of where you click.")
TAGS_NOTE = "Every hex with this icon has its tags, and follows when they change."


def ask_to_link(window, app, iid, new_tags):
    """When an icon gets tags and the map already has hexes with that icon (its look)
    that aren't linked to it, ask whether to link them (8.10). Returns the icons to link,
    [(layer, hex, icon id)], or []."""
    doc = app.doc
    link = doc.unlinked_icons(iid)
    if not link or not new_tags:
        return []
    n = len({(layer, h) for layer, h, _i in link})
    names = ", ".join(f"“{doc.tags[t].name}”" for t in new_tags)
    if messagebox.askyesno(
            "Icon tags", f"Also add {names} to the {n} hex{'es' if n != 1 else ''} that "
            "already have this icon?\n\nYes links them to this icon, so they get all its "
            "tags. You can undo this.", parent=window):
        return link
    return []


def set_icon_tags(window, app, pid, iid, tags):
    """Give a palette icon these tags, offering to link the hexes that already have it."""
    old = app.doc.palette_icon(iid).carried_tags
    new = [t for t in tags if t not in old]
    try:
        app.doc.set_palette_icon_tags(pid, iid, tags, ask_to_link(window, app, iid, new))
    except TagError as exc:
        messagebox.showerror("Icon tags", str(exc), parent=window)


def pick_tag(window, app, exclude, prompt):
    """Ask for one tag (not in `exclude`); its id, or None."""
    doc = app.doc
    choices = [t for t in doc.walk() if t not in exclude]
    paths = [doc.path(t) for t in choices]
    got = ChoiceDialog(window, app.px, "Add tag to icon", prompt, paths,
                       paths[0] if paths else "").show()
    return choices[paths.index(got)] if got in paths else None


class PaletteIconSession:
    """An icon of an icon palette in the icon editor. Edits apply as they are made, each
    an undo step; icons already stamped keep their own look. Built-in icons open
    read-only."""

    editable_layers = False

    def __init__(self, app, pid, iid):
        self.app = app
        self.doc = app.doc
        self.pid, self.iid = pid, iid
        self.editor = None

    @property
    def icon(self):
        return self.doc.palette_icon(self.iid)

    def exists(self):
        pal = self.doc.icon_palette(self.pid)
        return pal is not None and pal.icon(self.iid) is not None

    def _builtin(self):
        pal = self.doc.icon_palette(self.pid)
        return pal is None or pal.builtin

    def title(self):
        lock = " (built-in, read-only)" if self._builtin() else ""
        icon = self.icon
        return f"Icon: {icon.name or icon.label()} in {self.doc.icon_palette(self.pid).name}{lock}"

    def icons(self):
        return [self.icon]

    def tag_icon(self):
        return (None, None)

    def color_icons(self):
        return ()

    def neighbors(self):
        return []

    def photo(self):
        return (None, None)

    def base(self):
        return CELL

    def pointy(self):
        return self.doc.pointy

    def kind(self, iid):
        return EDIT_ICON_PALETTES

    def can_edit(self, iid):
        return not self._builtin() and self.doc.allows(EDIT_ICON_PALETTES)

    def explain(self, iid):
        if self._builtin():
            self.app.flash_status("Built-in icon palettes can't be changed. Duplicate the "
                                  "palette in Edit > Icon Palettes... to edit a copy.")
        else:
            self.app.explain_blocked(EDIT_ICON_PALETTES)

    def begin(self, label, iid):
        self.doc.begin(label, kind=EDIT_ICON_PALETTES)

    def commit(self):
        self.doc.commit()

    def copies(self, iid):
        return 1

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        self.doc.update_palette_icon(self.pid, self.iid, props, merge_key=merge_key)

    # ------------------------------------------------ name and position, under the picture
    def build_extra(self, parent, editor):
        px = self.app.px
        self.editor = editor
        g = self.extra_frame = ttk.Frame(parent)
        g.pack(fill="x", pady=(px(12), 0))
        g.columnconfigure(1, weight=1)
        ttk.Label(g, text="Name").grid(row=0, column=0, sticky="w", padx=(0, px(10)))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(g, textvariable=self.name_var, width=28)
        self.name_entry.grid(row=0, column=1, sticky="w", pady=px(2))
        for ev in ("<Return>", "<FocusOut>"):
            self.name_entry.bind(ev, lambda e: self._rename())
        self.keep_var = tk.BooleanVar()
        self.keep_check = ttk.Checkbutton(g, text="Keep its position", variable=self.keep_var,
                                          takefocus=0, command=self._on_keep)
        self.keep_check.grid(row=1, column=0, columnspan=2, sticky="w", pady=px(2))
        # The tags it carries (8.10): every hex with this icon has them.
        ttk.Label(g, text="Tags").grid(row=2, column=0, sticky="nw", padx=(0, px(10)),
                                       pady=px(2))
        tf = ttk.Frame(g)
        tf.grid(row=2, column=1, sticky="ew", pady=px(2))
        self.tag_list = make_listbox(tf, self.app.fonts, height=3, selectmode="browse",
                                     width=24)
        self.tag_list.pack(side="left", fill="x", expand=True)
        bf = ttk.Frame(tf)
        bf.pack(side="left", anchor="n", padx=(px(6), 0))
        self.tag_buttons = []
        for text, cmd in (("Add...", self._add_tag), ("Remove", self._remove_tag)):
            b = ttk.Button(bf, text=text, style="Small.TButton", takefocus=0, command=cmd)
            b.pack(fill="x", pady=(0, px(4)))
            self.tag_buttons.append(b)
        self._tag_ids = []
        self.note = ttk.Label(g, text="", style="Hint.TLabel", wraplength=editor.canvas_size,
                              justify="left")
        self.note.grid(row=3, column=0, columnspan=2, sticky="w", pady=(px(4), 0))

    def refresh_extra(self):
        icon, doc = self.icon, self.doc
        if self.editor.focus_get() is not self.name_entry:
            self.name_var.set(icon.name)
        self.keep_var.set(icon.keeps_position)
        editable = self.can_edit(None)
        state = ["!disabled"] if editable else ["disabled"]
        self.name_entry.state(state)
        self.keep_check.state(state)
        self._tag_ids = [t for t in icon.carried_tags if t in doc.tags]
        self.tag_list.delete(0, "end")
        for t in self._tag_ids:
            self.tag_list.insert("end", doc.path(t))
        self.tag_buttons[0].state(state)
        self.tag_buttons[1].state(["!disabled"] if editable and self._tag_ids else ["disabled"])
        self.note.configure(text=BUILTIN_NOTE if self._builtin() else
                            "Icons already stamped keep their own look. " + POSITION_NOTE
                            + " " + TAGS_NOTE)

    def _rename(self):
        icon = self.icon
        name = self.name_var.get().strip()
        if icon is not None and self.can_edit(None) and name and name != icon.name:
            self.doc.update_palette_icon(self.pid, self.iid, {"name": name},
                                         label="Rename palette icon")

    def _on_keep(self):
        if self.can_edit(None):
            self.doc.update_palette_icon(self.pid, self.iid,
                                         {KEEP_POSITION: self.keep_var.get()},
                                         label="Keep icon position")
        self.editor.refresh()

    def _add_tag(self):
        if self.can_edit(None):
            tid = pick_tag(self.editor, self.app, self._tag_ids,
                           f"Tag for “{self.icon.name or self.icon.label()}”:")
            if tid is not None:
                set_icon_tags(self.editor, self.app, self.pid, self.iid, self._tag_ids + [tid])

    def _remove_tag(self):
        sel = self.tag_list.curselection()
        if self._tag_ids and self.can_edit(None):
            tid = self._tag_ids[sel[0] if sel else 0]
            set_icon_tags(self.editor, self.app, self.pid, self.iid,
                          [t for t in self._tag_ids if t != tid])


class DraftPaletteIconSession(PaletteIconSession):
    """A new icon for an icon palette (the + hexagon at the end of the icon strip), made
    in the icon editor before it exists. OK adds it at the end of the palette, as one undo
    step; Cancel leaves the palette as it was."""

    def __init__(self, app, pid, icon):
        super().__init__(app, pid, icon.id)
        self.draft = icon
        self.added = None   # the new icon's id, once OK added it

    def build_extra(self, parent, editor):
        super().build_extra(parent, editor)
        take_typing(self.name_entry)   # a new icon: its name takes the typing (9.08)

    @property
    def icon(self):
        return self.draft

    def exists(self):
        return True

    def _builtin(self):
        return False

    def title(self):
        return f"New icon in {self.doc.icon_palette(self.pid).name}"

    def begin(self, label, iid):
        pass

    def commit(self):
        pass

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        d = self.draft.to_dict()
        d.update(props)
        self.draft = Icon.from_dict(d)
        if self.editor is not None and self.editor.winfo_exists():
            self.editor.refresh()

    def refresh_extra(self):
        super().refresh_extra()
        self.note.configure(text="OK adds this icon at the end of the palette and picks it "
                                 "for stamping. Cancel leaves the palette as it was. "
                                 + POSITION_NOTE)

    def _rename(self):
        self.draft.name = self.name_var.get().strip()

    def _on_keep(self):
        if self.keep_var.get():
            self.draft.extra[KEEP_POSITION] = True
        else:
            self.draft.extra.pop(KEEP_POSITION, None)
        self.editor.refresh()

    def _set_tags(self, tags):
        """The draft's tags: nothing has this icon yet, so there is nothing to link."""
        if tags:
            self.draft.extra[ICON_TAGS] = list(tags)
        else:
            self.draft.extra.pop(ICON_TAGS, None)
        self.editor.refresh()

    def _add_tag(self):
        tid = pick_tag(self.editor, self.app, self._tag_ids, "Tag for the new icon:")
        if tid is not None:
            self._set_tags(self._tag_ids + [tid])

    def _remove_tag(self):
        sel = self.tag_list.curselection()
        if self._tag_ids:
            tid = self._tag_ids[sel[0] if sel else 0]
            self._set_tags([t for t in self._tag_ids if t != tid])

    def finish(self, ok):
        if ok:
            self._rename()
            d = self.draft
            icon = make_palette_icon(d, d.name, d.keeps_position)
            if d.carried_tags:
                icon.extra[ICON_TAGS] = [t for t in d.carried_tags if t in self.doc.tags]
            self.added = self.doc.add_palette_icon(self.pid, icon, label="New palette icon")


class IconTagsDialog(Dialog):
    """Link icon to tag (8.10): tick the tags an icon carries. The result is the tag ids
    ticked, in tree order, or None."""

    def __init__(self, parent, app, iid):
        doc = app.doc
        icon, pal = doc.palette_icon(iid), doc.palette_of_icon(iid)
        px = app.px
        super().__init__(parent, "Link icon to tag", px)
        head = ttk.Frame(self.body)
        head.pack(fill="x", pady=(0, px(8)))
        size = px(40)
        thumb = tk.Canvas(head, width=size, height=size, bg=PANEL, highlightthickness=0)
        thumb.pack(side="left")
        draw_icon_thumb(thumb, icon, size / 2, size / 2, size * 0.48,
                        app.fonts.ui.actual("family"))
        ttk.Label(head, text=f"Tags “{icon.name or icon.label()}” ({pal.name}) carries:",
                  style="Sub.TLabel").pack(side="left", padx=(px(8), 0))
        self.ids = list(doc.walk())
        self.lb = make_listbox(self.body, app.fonts, height=14, width=44, selectmode="multiple")
        self.lb.pack(fill="both", expand=True)
        for i, t in enumerate(self.ids):
            self.lb.insert("end", doc.path(t))
            if t in icon.carried_tags:
                self.lb.selection_set(i)
        note = TAGS_NOTE
        if pal.builtin:
            note += (f" “{pal.name}” is built in, so OK first makes an editable copy, "
                     f"“{pal.name} (copy)”, and gives its “{icon.name or icon.label()}” "
                     "these tags.")
        Description(self.body, None, "icon_tags.note", text=note, wrap=px(380)).pack(
            anchor="w", fill="x", pady=(px(6), 0))
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)

    def ok(self):
        self.result = [self.ids[i] for i in self.lb.curselection()]
        self.close()


class IconPaletteManager(tk.Toplevel):
    PER_ROW = 8

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.doc = app.doc
        px = app.px
        self.title("Icon Palettes")
        self.configure(bg=PANEL)
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        app.bind_shortcuts(self)
        self._ids = []
        self.selected_icon = None
        self.icon_editor = None   # the selected icon, open in the icon editor
        self.thumb = px(40)

        outer = ttk.Frame(self, padding=(px(16), px(14)))
        outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Icon palettes", style="Sub.TLabel").pack(anchor="w")
        self.list = make_listbox(left, app.fonts, height=14, width=30, selectmode="browse")
        self.list.pack(fill="y", expand=True, pady=(px(3), px(6)))
        self.list.bind("<<ListboxSelect>>", lambda e: self._show())
        self.list.bind("<Double-1>", lambda e: self._use())
        grid = ttk.Frame(left)
        grid.pack(fill="x")
        self.palette_buttons = {}
        buttons = (("Use", self._use), ("New", self._new), ("Duplicate", self._duplicate),
                   ("Rename", self._rename), ("Delete", self._delete),
                   ("Up", lambda: self._move_palette(-1)),
                   ("Down", lambda: self._move_palette(1)))
        for i, (text, cmd) in enumerate(buttons):
            b = ttk.Button(grid, text=text, style="Small.TButton", command=cmd, takefocus=0)
            b.grid(row=i // 4, column=i % 4, sticky="ew", padx=(0, px(4)), pady=(0, px(4)))
            self.palette_buttons[text] = b
        self.keep_btn = ttk.Button(left, text="Keep in my icon palettes", style="Small.TButton",
                                   command=self._keep, takefocus=0)
        self.keep_btn.pack(anchor="w")

        right = ttk.Frame(outer)
        right.pack(side="left", fill="both", expand=True, padx=(px(18), 0))
        self.title_label = ttk.Label(right, text="", style="Title.TLabel")
        self.title_label.pack(anchor="w")
        self.note = ttk.Label(right, text="", style="Hint.TLabel", wraplength=px(380),
                              justify="left")
        self.note.pack(anchor="w", pady=(px(2), px(6)))
        gf = ttk.Frame(right)
        gf.pack(fill="both", expand=True)
        cols = self.PER_ROW
        self.canvas = tk.Canvas(gf, width=cols * (self.thumb + px(4)) + px(4),
                                height=5 * (self.thumb + px(4)) + px(4), bg=FIELD,
                                highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(gf, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.canvas.bind("<Button-1>", self._click)
        self.canvas.bind("<Double-1>", lambda e: self._edit())
        self.icon_label = ttk.Label(right, text="", style="Hint.TLabel")
        self.icon_label.pack(anchor="w", pady=(px(4), 0))
        row = ttk.Frame(right)
        row.pack(fill="x", pady=(px(6), 0))
        self.icon_buttons = []
        for text, cmd in (("New icon...", self._add), ("Edit...", self._edit),
                          ("Remove", self._remove), ("Earlier", lambda: self._move_icon(-1)),
                          ("Later", lambda: self._move_icon(1))):
            b = ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0)
            b.pack(side="left", padx=(0, px(4)))
            if cmd == self._edit:
                self.edit_btn = b   # also opens built-in icons, read-only ("View...")
            else:
                self.icon_buttons.append(b)
        ttk.Button(right, text="Close", command=self.close).pack(anchor="e", pady=(px(12), 0))
        self.refresh(select=self.doc.active_icon_palette)
        center_window(self, app.root)

    # ------------------------------------------------------------ state
    def selected(self):
        sel = self.list.curselection()
        if sel and sel[0] < len(self._ids):
            return self.doc.icon_palette(self._ids[sel[0]])
        return None

    def refresh(self, select=None):
        if not self.winfo_exists():
            return
        keep = select or (self.selected().id if self.selected() else
                          self.doc.active_icon_palette)
        self.list.delete(0, "end")
        self._ids = []
        for p in self.doc.all_icon_palettes():
            suffix = "  (built-in)" if p.builtin else ("" if p.scope == SCOPE_GLOBAL
                                                       else "  (this map only)")
            mark = "▸ " if p.id == self.doc.active_icon_palette else "   "
            self.list.insert("end", f"{mark}{p.name}{suffix}")
            if p.builtin:
                self.list.itemconfigure("end", foreground=MUTED)
            self._ids.append(p.id)
        if keep in self._ids:
            self.list.selection_set(self._ids.index(keep))
            self.list.see(self._ids.index(keep))
        self._show()
        ed = self.icon_editor
        if ed is not None:
            # Undo, Delete or Remove can take the icon away; then its editor goes too.
            if ed.session.exists():
                ed.refresh()
            else:
                ed.close()

    def _show(self):
        pal = self.selected()
        if pal is None:
            return
        self.title_label.configure(text=pal.name)
        if pal.builtin:
            self.note.configure(text=BUILTIN_NOTE)
        elif pal.scope != SCOPE_GLOBAL:
            self.note.configure(text="This icon palette came with the map and isn't in your "
                                     "icon palettes yet. 'Keep in my icon palettes' adds it.")
        else:
            self.note.configure(text="Your icon palette. It is saved in your icon palettes and "
                                     "with every map you use it in. Icons already stamped "
                                     "keep their own look.")
        own = not pal.builtin
        for text, b in self.palette_buttons.items():
            b.state(["!disabled"] if own or text in ("Use", "New", "Duplicate")
                    else ["disabled"])
        for b in self.icon_buttons:
            b.state(["!disabled"] if own else ["disabled"])
        self.edit_btn.configure(text="Edit..." if own else "View...")
        self.keep_btn.state(["!disabled"] if own and pal.scope != SCOPE_GLOBAL else ["disabled"])
        if pal.icon(self.selected_icon or "") is None:
            self.selected_icon = pal.icons[0].id if pal.icons else None
        self._draw()

    def _draw(self):
        pal, c, px = self.selected(), self.canvas, self.app.px
        c.delete("all")
        step = self.thumb + px(4)
        family = self.app.fonts.ui.actual("family")
        for i, icon in enumerate(pal.icons if pal else ()):
            x = px(4) + (i % self.PER_ROW) * step
            y = px(4) + (i // self.PER_ROW) * step
            draw_icon_thumb(c, icon, x + self.thumb / 2, y + self.thumb / 2, self.thumb * 0.48,
                            family)
            if icon.id == self.selected_icon:   # over the thumbnail's image (9.17)
                c.create_rectangle(x - px(2), y - px(2), x + self.thumb + px(2),
                                   y + self.thumb + px(2), outline=ACCENT, width=2)
        rows = (len(pal.icons) + self.PER_ROW - 1) // self.PER_ROW if pal else 0
        c.configure(scrollregion=(0, 0, self.PER_ROW * step, max(1, rows * step + px(4))))
        icon = pal.icon(self.selected_icon) if pal and self.selected_icon else None
        self.icon_label.configure(text=icon_text(self.doc, icon) if icon else
                                  "This palette has no icons yet.")

    def _click(self, e):
        pal = self.selected()
        if pal is None:
            return
        step = self.thumb + self.app.px(4)
        x, y = self.canvas.canvasx(e.x), self.canvas.canvasy(e.y)
        col, row = int(x // step), int(y // step)
        i = row * self.PER_ROW + col
        if 0 <= col < self.PER_ROW and 0 <= i < len(pal.icons):
            self.selected_icon = pal.icons[i].id
            self._draw()

    def _run(self, fn, *args):
        try:
            return fn(*args)
        except TagError as exc:
            messagebox.showerror("Icon palette", str(exc), parent=self)
            return None

    # ------------------------------------------------------------ palettes
    def _use(self):
        pal = self.selected()
        if pal is not None:
            self.app.use_icon_palette(pal.id)

    def _new(self):
        name = StringDialog(self, self.app.px, "New icon palette", "Palette name:",
                            "My icons").show()
        if name is not None:
            pid = self.doc.create_icon_palette(name)
            self.app.use_icon_palette(pid)
            self.refresh(select=pid)

    def _duplicate(self):
        pal = self.selected()
        if pal is not None:
            pid = self.doc.duplicate_icon_palette(pal.id)
            self.app.use_icon_palette(pid)
            self.refresh(select=pid)

    def _rename(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        name = StringDialog(self, self.app.px, "Rename icon palette", "Palette name:",
                            pal.name).show()
        if name is not None:
            self._run(self.doc.rename_icon_palette, pal.id, name)

    def _delete(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        if messagebox.askyesno("Delete icon palette", f"Delete the icon palette '{pal.name}'?"
                               "\n\nIcons already stamped on maps stay. You can undo this.",
                               parent=self):
            self._run(self.doc.delete_icon_palette, pal.id)

    def _move_palette(self, delta):
        pal = self.selected()
        if pal is not None and not pal.builtin:
            self._run(self.doc.move_icon_palette, pal.id, delta)

    def _keep(self):
        pal = self.selected()
        if pal is not None:
            self._run(self.doc.promote_icon_palette, pal.id)

    # ------------------------------------------------------------ icons
    def _add(self):
        pal = self.selected()
        if pal is not None and not pal.builtin:
            self.app.new_palette_icon(pal.id, parent=self)

    def _edit(self):
        pal = self.selected()
        if pal is None or self.selected_icon is None:
            return
        if self.icon_editor is not None:
            self.icon_editor.close()
        self.icon_editor = self.app.edit_palette_icon(pal.id, self.selected_icon,
                                                      on_close=self._editor_closed)

    def _editor_closed(self):
        self.icon_editor = None

    def _remove(self):
        pal = self.selected()
        if pal is not None and not pal.builtin and self.selected_icon is not None:
            self._run(self.doc.remove_palette_icon, pal.id, self.selected_icon)

    def _move_icon(self, delta):
        pal = self.selected()
        if pal is not None and not pal.builtin and self.selected_icon is not None:
            self._run(self.doc.move_palette_icon, pal.id, self.selected_icon, delta)

    def close(self):
        if self.icon_editor is not None:
            self.icon_editor.close()
        self.app.icon_palette_manager = None
        self.destroy()
