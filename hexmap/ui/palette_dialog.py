"""The palette manager: create, duplicate, rename, delete, import and export
palettes, and add, edit, reorder and remove their swatches (colors or photos)."""

import os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from .. import storage
from ..colors import CELL
from ..hexmath import DIRECTIONS
from ..icons import Icon, new_icon_id
from ..model import EDIT_PALETTES, TagError
from ..palettes import SCOPE_GLOBAL, Swatch
from ..settings import ASSETS_DIR
from ..photos import MODE_LABELS, PhotoFill, fill_color
from .dialogs import ChoiceDialog, StringDialog
from .icon_editor import PHOTO_ID, PHOTO_PROPS, IconEditor
from .place import center_window
from .theme import BORDER, MUTED, PANEL
from .widgets import make_listbox, take_typing

PALETTE_FILES = [("Hex palette", "*.hexpalette"), ("All files", "*.*")]


def add_swatch_tag(window, app, pid, sid):
    """Ask for a tag and give it to the swatch. If the map has hexes painted with the
    swatch's color that aren't linked to it, offer to link them too (one undo step)."""
    doc = app.doc
    sw = doc.swatches_by_link().get((pid, sid))
    if sw is None:
        return
    choices = [t for t in doc.walk() if t not in sw.tags]
    paths = [doc.path(t) for t in choices]
    got = ChoiceDialog(window, app.px, "Add tag to swatch",
                       f"Tag for “{sw.label()}”:", paths,
                       paths[0] if paths else "").show()
    if not got or got not in paths:
        return
    tid = choices[paths.index(got)]
    link = doc.unlinked_hexes(pid, sid)
    if link and not messagebox.askyesno(
            "Add tag", f"Also add “{doc.tags[tid].name}” to the {len(link)} "
            f"hex{'es' if len(link) != 1 else ''} already painted with this color?\n\n"
            "Yes links them to this swatch, so they get all its tags. You can undo this.",
            parent=window):
        link = []
    doc.set_swatch_tags(pid, sid, sw.tags + [tid], link)


class SwatchSession:
    """A palette swatch in the hex editor (icon_editor.IconEditor): its color or photo
    (with the photo's position, rotation, scale and flips), name, tags and icon layers.

    Edits apply as they are made, as in the hex editor: every hex linked to the swatch,
    on every Level and Scale, follows at once, and each edit is an undo step.
    Built-in swatches open read-only."""

    editable_layers = True
    scopes = False   # a swatch is one thing: no "Apply edits to" choice

    def __init__(self, app, pid, sid):
        self.app = app
        self.doc = app.doc
        self.pid, self.sid = pid, sid
        self.editor = None

    @property
    def swatch(self):
        return self.doc.swatches_by_link().get((self.pid, self.sid))

    def exists(self):
        return self.swatch is not None

    def _builtin(self):
        pal = self.doc.palette(self.pid)
        return pal is None or pal.builtin

    def title(self):
        lock = " (built-in, read-only)" if self._builtin() else ""
        return f"Swatch: {self.swatch.label()} in {self.doc.palette(self.pid).name}{lock}"

    def icons(self):
        return list(self.swatch.icons)

    def tag_icon(self):
        return (None, None)

    def color_icons(self):
        return ()

    def base(self):
        return fill_color(self.swatch.fill) or CELL

    def neighbors(self):
        """The hexes around show the swatch too: a patch painted with it."""
        icons = list(self.swatch.icons)
        return [(d, self.base(), icons) for d in DIRECTIONS]

    def photo(self):
        fill = self.swatch.fill
        return (fill, "paint") if isinstance(fill, PhotoFill) else (None, None)

    def hex_world(self):
        return (0.0, 0.0)

    def pointy(self):
        return self.doc.pointy

    def kind(self, iid):
        return EDIT_PALETTES

    def can_edit(self, iid):
        return not self._builtin() and self.doc.allows(EDIT_PALETTES)

    def explain(self, iid):
        if self._builtin():
            self.app.flash_status("Built-in palettes can't be changed. Duplicate the palette "
                                  "in Edit > Palettes... to edit a copy.")
        else:
            self.app.explain_blocked(EDIT_PALETTES)

    def begin(self, label, iid):
        self.doc.begin(label, kind=EDIT_PALETTES)

    def commit(self):
        self.doc.commit()

    def copies(self, iid):
        return 0

    # ------------------------------------------------ the layers, on the swatch's list
    def _set_icons(self, icons, label, merge_key=None):
        self.doc.set_swatch_icons(self.pid, self.sid, icons, label, merge_key)

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        if iid == PHOTO_ID:
            changes = {k: v for k, v in props.items() if k in PHOTO_PROPS}
            self.doc.update_swatch(self.pid, self.sid,
                                   fill=self.swatch.fill.with_changes(**changes),
                                   label="Adjust swatch photo", merge_key=merge_key)
            return
        icons = self.icons()
        for i, icon in enumerate(icons):
            if icon.id == iid:
                d = icon.to_dict()
                d.update(props)
                icons[i] = Icon.from_dict(d)
        self._set_icons(icons, "Edit swatch icon", merge_key)

    def add(self, palette_icon):
        icon = palette_icon.placed_copy()
        self._set_icons(self.icons() + [icon], "Add swatch icon")
        return icon.id

    def remove(self, iid):
        self._set_icons([i for i in self.icons() if i.id != iid], "Remove swatch icon")

    def duplicate(self, iid):
        icons = self.icons()
        source = next(i for i in icons if i.id == iid)
        icon = source.placed_copy(source.x + 0.12, source.y + 0.12)
        self._set_icons(icons + [icon], "Duplicate swatch icon")
        return icon.id

    def move(self, iid, delta):
        """Move an icon up (+1) or down (-1) in the layer order."""
        icons = self.icons()
        i = next(k for k, icon in enumerate(icons) if icon.id == iid)
        if 0 <= i + delta < len(icons):
            icons[i], icons[i + delta] = icons[i + delta], icons[i]
            self._set_icons(icons, "Reorder swatch icons")

    def save_to_palette(self, iid, name, keep_position=False):
        icon = next(i for i in self.icons() if i.id == iid)
        _pid, new = self.doc.save_icon_to_palette(icon, name, keep_position,
                                                  self.doc.active_icon_palette)
        self.update(iid, {"link": new})

    def unlink(self, iid):
        self.update(iid, {"link": new_icon_id()})

    # ------------------------------------------------ name, color and tags, above the layers
    def build_extra(self, parent, editor):
        px = self.app.px
        self.editor = editor
        g = ttk.Frame(parent)
        g.pack(fill="x", pady=(px(12), 0))
        g.columnconfigure(1, weight=1)
        ttk.Label(g, text="Name").grid(row=0, column=0, sticky="w", padx=(0, px(10)))
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(g, textvariable=self.name_var, width=24)
        self.name_entry.grid(row=0, column=1, sticky="w", pady=px(2))
        for ev in ("<Return>", "<FocusOut>"):
            self.name_entry.bind(ev, lambda e: self._rename())
        ttk.Label(g, text="Color").grid(row=1, column=0, sticky="w", padx=(0, px(10)))
        cf = ttk.Frame(g)
        cf.grid(row=1, column=1, sticky="w", pady=px(2))
        self.chip = tk.Canvas(cf, width=px(40), height=px(20), bg=PANEL, highlightthickness=0)
        self.chip.pack(side="left")
        self.color_button = ttk.Button(cf, text="Choose...", style="Small.TButton",
                                       takefocus=0, command=self._choose_color)
        self.color_button.pack(side="left", padx=(px(6), 0))
        self.color_hint = ttk.Label(cf, text="", style="Hint.TLabel")
        self.color_hint.pack(side="left", padx=(px(6), 0))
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
        self.note = ttk.Label(g, text="", style="Hint.TLabel", wraplength=editor.canvas_size,
                              justify="left")
        self.note.grid(row=3, column=0, columnspan=2, sticky="w", pady=(px(4), 0))
        self._tag_ids = []

    def refresh_extra(self):
        sw, doc, px = self.swatch, self.doc, self.app.px
        if self.editor.focus_get() is not self.name_entry:
            self.name_var.set(sw.name)
        self.chip.delete("all")
        self.chip.create_rectangle(1, 1, px(40) - 1, px(20) - 1, fill=self.base(),
                                   outline=BORDER)
        self._tag_ids = [t for t in sw.tags if t in doc.tags]
        self.tag_list.delete(0, "end")
        for t in self._tag_ids:
            self.tag_list.insert("end", doc.path(t))
        editable = self.can_edit(None)
        photo = isinstance(sw.fill, PhotoFill)
        self.name_entry.state(["!disabled"] if editable else ["disabled"])
        self.color_button.state(["!disabled"] if editable and not photo else ["disabled"])
        self.color_hint.configure(text="photo: adjust it in the layers below" if photo else "")
        self.tag_buttons[0].state(["!disabled"] if editable else ["disabled"])
        self.tag_buttons[1].state(["!disabled"] if editable and self._tag_ids
                                  else ["disabled"])
        if self._builtin():
            text = "Built-in palettes are read-only. Duplicate the palette to edit a copy."
        else:
            text = ("Hexes painted with this swatch follow each change at once: its color "
                    "or photo, its tags and its icons. Undo takes a change back.")
        self.note.configure(text=text)

    def _rename(self):
        sw = self.swatch
        if sw is not None and self.can_edit(None) and \
                self.name_var.get().strip() != sw.name:
            self.doc.update_swatch(self.pid, self.sid, name=self.name_var.get(),
                                   label="Rename swatch")

    def _choose_color(self):
        if not self.can_edit(None) or isinstance(self.swatch.fill, PhotoFill):
            return
        got = colorchooser.askcolor(color=self.swatch.fill, parent=self.editor,
                                    title="Swatch color")
        if got and got[1]:
            self.doc.update_swatch(self.pid, self.sid, fill=str(got[1]).lower(),
                                   label="Swatch color")

    def _add_tag(self):
        if self.can_edit(None):
            try:
                add_swatch_tag(self.editor, self.app, self.pid, self.sid)
            except TagError as exc:
                messagebox.showerror("Swatch", str(exc), parent=self.editor)

    def _remove_tag(self):
        sel = self.tag_list.curselection()
        if self._tag_ids and self.can_edit(None):
            tid = self._tag_ids[sel[0] if sel else 0]
            self.doc.set_swatch_tags(self.pid, self.sid,
                                     [t for t in self.swatch.tags if t != tid])


class DraftSwatchSession(SwatchSession):
    """A new swatch for a palette (8.08: the + hexagon at the end of the swatch strip),
    made in the swatch editor before it exists: its color or photo, name, tags and icon
    layers are kept here, and OK adds the swatch, all of it as one undo step. Cancel
    leaves the palette as it was."""

    def __init__(self, app, pid, fill):
        super().__init__(app, pid, None)
        self.draft = Swatch(fill)
        self.added = None   # the new swatch's id, once OK added it

    @property
    def swatch(self):
        return self.draft

    def exists(self):
        return True

    def _builtin(self):
        return False

    def title(self):
        return f"New swatch in {self.doc.palette(self.pid).name}"

    def _changed(self):
        if self.editor is not None and self.editor.winfo_exists():
            self.editor.refresh()

    def begin(self, label, iid):
        pass

    def commit(self):
        pass

    def _set_icons(self, icons, label, merge_key=None):
        self.draft.icons = list(icons)
        self._changed()

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        if iid == PHOTO_ID:
            changes = {k: v for k, v in props.items() if k in PHOTO_PROPS}
            self.draft.fill = self.draft.fill.with_changes(**changes)
            self._changed()
            return
        super().update(iid, props, scope, tag_ids, merge_key)

    def build_extra(self, parent, editor):
        super().build_extra(parent, editor)
        take_typing(self.name_entry)   # a new swatch: its name takes the typing (9.08)
        # A photo instead of a color (it needs Pillow, as photo swatches always have).
        ttk.Button(self.color_button.master, text="Photo...", style="Small.TButton",
                   takefocus=0, command=self._choose_photo).pack(
            side="left", padx=(self.app.px(6), 0), before=self.color_hint)

    def refresh_extra(self):
        super().refresh_extra()
        self.note.configure(text="OK adds this swatch at the end of the palette and picks "
                                 "it for painting. Cancel leaves the palette as it was.")

    def _rename(self):
        self.draft.name = self.name_var.get().strip()

    def _choose_color(self):
        start = self.draft.fill if isinstance(self.draft.fill, str) else None
        got = colorchooser.askcolor(color=start, parent=self.editor, title="Swatch color")
        if got and got[1]:
            self.draft.fill = str(got[1]).lower()
            self._changed()

    def _choose_photo(self):
        self.app.require_pillow(self._pick_photo)

    def _pick_photo(self):
        fill, path = self.app.import_photo_file(self.editor)
        if fill is not None:
            self.draft.fill = fill
            if not self.draft.name:
                self.draft.name = os.path.splitext(os.path.basename(path))[0]
                self.name_var.set(self.draft.name)
            self._changed()

    def _add_tag(self):
        doc = self.doc
        choices = [t for t in doc.walk() if t not in self.draft.tags]
        paths = [doc.path(t) for t in choices]
        got = ChoiceDialog(self.editor, self.app.px, "Add tag to swatch", "Tag for the new swatch:",
                           paths, paths[0] if paths else "").show()
        if got in paths:
            self.draft.tags.append(choices[paths.index(got)])
            self._changed()

    def _remove_tag(self):
        sel = self.tag_list.curselection()
        if self._tag_ids:
            tid = self._tag_ids[sel[0] if sel else 0]
            self.draft.tags = [t for t in self.draft.tags if t != tid]
            self._changed()

    def finish(self, ok):
        if ok:
            self._rename()
            d = self.draft
            self.added = self.doc.add_swatch(self.pid, d.fill, d.name, tags=d.tags,
                                             icons=d.icons, label="New swatch")


class PaletteManager(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.doc = app.doc
        px = app.px
        self.title("Palettes")
        self.configure(bg=PANEL)
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        app.bind_shortcuts(self)
        self._ids = []
        self._swatch_ids = []
        self._images = []
        self.swatch_editor = None   # the selected swatch, open in the hex editor

        outer = ttk.Frame(self, padding=(px(16), px(14)))
        outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="Palettes", style="Sub.TLabel").pack(anchor="w")
        self.list = make_listbox(left, app.fonts, height=14, width=30, selectmode="browse")
        self.list.pack(fill="y", expand=True, pady=(px(3), px(6)))
        self.list.bind("<<ListboxSelect>>", lambda e: self._show())
        self.list.bind("<Double-1>", lambda e: self._use())
        grid = ttk.Frame(left)
        grid.pack(fill="x")
        buttons = (("Use", self._use), ("New", self._new), ("Duplicate", self._duplicate),
                   ("Rename", self._rename), ("Delete", self._delete), ("Import...", self._import),
                   ("Export...", self._export))
        for i, (text, cmd) in enumerate(buttons):
            ttk.Button(grid, text=text, style="Small.TButton", command=cmd, takefocus=0).grid(
                row=i // 4, column=i % 4, sticky="ew", padx=(0, px(4)), pady=(0, px(4)))
        self.keep_btn = ttk.Button(left, text="Keep in my palettes", style="Small.TButton",
                                   command=self._keep, takefocus=0)
        self.keep_btn.pack(anchor="w")

        right = ttk.Frame(outer)
        right.pack(side="left", fill="both", expand=True, padx=(px(18), 0))
        self.title_label = ttk.Label(right, text="", style="Title.TLabel")
        self.title_label.pack(anchor="w")
        self.note = ttk.Label(right, text="", style="Hint.TLabel", wraplength=px(340),
                              justify="left")
        self.note.pack(anchor="w", pady=(px(2), px(6)))
        tf = ttk.Frame(right)
        tf.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tf, columns=("kind", "tags"), show="tree headings", height=12,
                                 selectmode="browse")
        self.tree.heading("#0", text="Swatch", anchor="w")
        self.tree.heading("kind", text="Kind", anchor="w")
        self.tree.heading("tags", text="Tags", anchor="w")
        self.tree.column("#0", width=px(170))
        self.tree.column("kind", width=px(130))
        self.tree.column("tags", width=px(170))
        sb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self._edit())
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._show_tags())
        row = ttk.Frame(right)
        row.pack(fill="x", pady=(px(6), 0))
        self.swatch_buttons = []
        for text, cmd in (("Add color...", self._add_color), ("Add photo...", self._add_photo),
                          ("Edit...", self._edit), ("Remove", self._remove),
                          ("Up", lambda: self._move(-1)), ("Down", lambda: self._move(1))):
            b = ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0)
            b.pack(side="left", padx=(0, px(4)))
            if cmd == self._edit:
                self.edit_btn = b   # also opens built-in swatches, read-only ("View...")
            else:
                self.swatch_buttons.append(b)

        # The selected swatch's tags: every hex painted with it has them.
        ttk.Label(right, text="Tags of the selected swatch", style="Sub.TLabel").pack(
            anchor="w", pady=(px(12), px(3)))
        tags_row = ttk.Frame(right)
        tags_row.pack(fill="x")
        self.tag_list = make_listbox(tags_row, app.fonts, height=3, selectmode="browse")
        self.tag_list.pack(side="left", fill="x", expand=True)
        tag_buttons = ttk.Frame(tags_row)
        tag_buttons.pack(side="left", anchor="n", padx=(px(6), 0))
        self.tag_buttons = []
        for text, cmd in (("Add tag...", self._add_tag), ("Remove", self._remove_tag)):
            b = ttk.Button(tag_buttons, text=text, style="Small.TButton", command=cmd,
                           takefocus=0)
            b.pack(fill="x", pady=(0, px(4)))
            self.tag_buttons.append(b)
        self.tag_note = ttk.Label(right, text="", style="Hint.TLabel", wraplength=px(440),
                                  justify="left")
        self.tag_note.pack(anchor="w", pady=(px(2), 0))
        ttk.Button(right, text="Close", command=self.close).pack(anchor="e", pady=(px(12), 0))
        self.refresh(select=self.doc.active_palette)
        center_window(self, app.root)

    # ------------------------------------------------------------ state
    def selected(self):
        sel = self.list.curselection()
        if sel and sel[0] < len(self._ids):
            return self.doc.palette(self._ids[sel[0]])
        return None

    def refresh(self, select=None):
        if not self.winfo_exists():
            return
        keep = select or (self.selected().id if self.selected() else self.doc.active_palette)
        self.list.delete(0, "end")
        self._ids = []
        for p in self.doc.all_palettes():
            suffix = "  (built-in)" if p.builtin else ("" if p.scope == SCOPE_GLOBAL
                                                       else "  (this map only)")
            mark = "▸ " if p.id == self.doc.active_palette else "   "
            self.list.insert("end", f"{mark}{p.name}{suffix}")
            if p.builtin:
                self.list.itemconfigure("end", foreground=MUTED)
            self._ids.append(p.id)
        if keep in self._ids:
            self.list.selection_set(self._ids.index(keep))
            self.list.see(self._ids.index(keep))
        self._show()
        ed = self.swatch_editor
        if ed is not None:
            # Undo, Delete or Remove can take the swatch away; then its editor goes too.
            if ed.session.exists():
                ed.refresh()
            else:
                ed.close()

    def _show(self):
        pal = self.selected()
        tree = self.tree
        keep = self._selected_swatch()
        tree.delete(*tree.get_children())
        self._images = []
        self._swatch_ids = []
        if pal is None:
            return
        self.title_label.configure(text=pal.name)
        if pal.builtin:
            self.note.configure(text="Built-in palettes can't be changed. Duplicate this one to "
                                     "make your own copy.")
        elif pal.scope != SCOPE_GLOBAL:
            self.note.configure(text="This palette came with the map and isn't in your palettes "
                                     "yet. 'Keep in my palettes' adds it.")
        else:
            self.note.configure(text="Your palette. It is saved in your palettes and with every "
                                     "map you use it in.")
        state = ["disabled"] if pal.builtin else ["!disabled"]
        for b in self.swatch_buttons:
            b.state(state)
        self.edit_btn.configure(text="View..." if pal.builtin else "Edit...")
        self.keep_btn.state(["!disabled"] if not pal.builtin and pal.scope != SCOPE_GLOBAL
                            else ["disabled"])
        px = self.app.px
        for sw in pal.swatches:
            if isinstance(sw.fill, PhotoFill):
                img = self.app.photos.thumb(sw.fill, px(18)) or \
                    self.app.swatches.get(sw.fill.avg)
                kind = f"photo, {MODE_LABELS[sw.fill.mode].lower()}"
            else:
                img = self.app.swatches.get(sw.fill)
                kind = sw.fill
            self._images.append(img)
            tags = ", ".join(self.doc.tags[t].name for t in sw.tags if t in self.doc.tags)
            tree.insert("", "end", iid=sw.id, text=" " + (sw.name or ""), image=img,
                        values=(kind, tags))
            self._swatch_ids.append(sw.id)
        if keep and tree.exists(keep):
            tree.selection_set(keep)
        self._show_tags()

    # ------------------------------------------------------------ swatch tags
    def _swatch(self):
        pal, sid = self.selected(), self._selected_swatch()
        if pal is None or sid is None:
            return pal, None
        return pal, next((s for s in pal.swatches if s.id == sid), None)

    def _show_tags(self):
        pal, sw = self._swatch()
        self.tag_list.delete(0, "end")
        self._tag_ids = [t for t in (sw.tags if sw else ()) if t in self.doc.tags]
        for t in self._tag_ids:
            self.tag_list.insert("end", self.doc.path(t))
        editable = sw is not None and not pal.builtin
        self.tag_buttons[0].state(["!disabled"] if editable else ["disabled"])
        self.tag_buttons[1].state(["!disabled"] if editable and self._tag_ids else ["disabled"])
        if sw is None:
            self.tag_note.configure(text="Pick a swatch to see its tags.")
        else:
            self.tag_note.configure(text="Hexes painted with this swatch have these tags, and "
                                         "follow when they change.")

    def _add_tag(self):
        pal, sw = self._swatch()
        if sw is not None and not pal.builtin:
            self._run(add_swatch_tag, self, self.app, pal.id, sw.id)

    def _remove_tag(self):
        pal, sw = self._swatch()
        sel = self.tag_list.curselection()
        if sw is None or pal.builtin or not self._tag_ids:
            return
        tid = self._tag_ids[sel[0] if sel else 0]
        self._run(self.doc.set_swatch_tags, pal.id, sw.id, [t for t in sw.tags if t != tid])

    def _run(self, fn, *args):
        try:
            return fn(*args)
        except TagError as exc:
            messagebox.showerror("Palette", str(exc), parent=self)
            return None

    # ------------------------------------------------------------ palettes
    def _use(self):
        pal = self.selected()
        if pal is not None:
            self.app.use_palette(pal.id)

    def _new(self):
        name = StringDialog(self, self.app.px, "New palette", "Palette name:", "My palette").show()
        if name is not None:
            pid = self.doc.create_palette(name)
            self.app.use_palette(pid)
            self.refresh(select=pid)

    def _duplicate(self):
        pal = self.selected()
        if pal is not None:
            pid = self.doc.duplicate_palette(pal.id)
            self.app.use_palette(pid)
            self.refresh(select=pid)

    def _rename(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        name = StringDialog(self, self.app.px, "Rename palette", "Palette name:", pal.name).show()
        if name is not None:
            self._run(self.doc.rename_palette, pal.id, name)

    def _delete(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        if messagebox.askyesno("Delete palette", f"Delete the palette '{pal.name}'?\n\nPaint "
                               "already on maps stays. You can undo this.", parent=self):
            self._run(self.doc.delete_palette, pal.id)
            self.app.use_palette(self.doc.active_palette)

    def _keep(self):
        pal = self.selected()
        if pal is not None:
            for name in pal.photos():
                data = self.app.photo_store.read(name)
                if data is not None:
                    self.app.photo_store.write(name, data)
            self._run(self.doc.promote_palette, pal.id)

    def _import(self):
        # Start in the palettes that ship with the app (Colorblind-friendly lives there).
        path = filedialog.askopenfilename(parent=self, title="Import palette",
                                          filetypes=PALETTE_FILES,
                                          initialdir=os.path.join(ASSETS_DIR, "palettes"))
        if not path:
            return
        try:
            palette, photos = storage.import_palette(path)
        except storage.MapFileError as exc:
            messagebox.showerror("Import failed", str(exc), parent=self)
            return
        for name, data in photos.items():
            self.app.photo_store.write(name, data)
        pid = self.doc.add_palette(palette)
        self.app.use_palette(pid)
        self.refresh(select=pid)

    def _export(self):
        pal = self.selected()
        if pal is None:
            return
        path = filedialog.asksaveasfilename(parent=self, title="Export palette",
                                            defaultextension=".hexpalette",
                                            initialfile=f"{pal.name}.hexpalette",
                                            filetypes=PALETTE_FILES)
        if path:
            try:
                storage.export_palette(path, pal, self.app.photo_store.read)
            except storage.MapFileError as exc:
                messagebox.showerror("Export failed", str(exc), parent=self)

    # ------------------------------------------------------------ swatches
    def _selected_swatch(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def _add_color(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        got = colorchooser.askcolor(color=self.app.current_color(), parent=self,
                                    title="Add a color")
        if got and got[1]:
            self._run(self.doc.add_swatch, pal.id, str(got[1]).lower())

    def _add_photo(self):
        pal = self.selected()
        if pal is None or pal.builtin:
            return
        self.app.require_pillow(lambda: self._pick_photo(pal.id))

    def _pick_photo(self, pid):
        fill, path = self.app.import_photo_file(self)
        if fill is not None:
            name = os.path.splitext(os.path.basename(path))[0]
            self._run(self.doc.add_swatch, pid, fill, name)

    def _edit(self):
        """Open the swatch in the hex editor (read-only for a built-in palette)."""
        pal, sid = self.selected(), self._selected_swatch()
        if pal is None or sid is None:
            return
        if self.swatch_editor is not None:
            self.swatch_editor.close()
        self.swatch_editor = IconEditor(self.app, SwatchSession(self.app, pal.id, sid),
                                        on_close=self._swatch_editor_closed)

    def _swatch_editor_closed(self):
        self.swatch_editor = None

    def _remove(self):
        pal, sid = self.selected(), self._selected_swatch()
        if pal is not None and not pal.builtin and sid is not None:
            self._run(self.doc.remove_swatch, pal.id, sid)

    def _move(self, delta):
        pal, sid = self.selected(), self._selected_swatch()
        if pal is not None and not pal.builtin and sid is not None:
            self._run(self.doc.move_swatch, pal.id, sid, delta)

    def close(self):
        if self.swatch_editor is not None:
            self.swatch_editor.close()
        self.app.palette_manager = None
        self.destroy()
