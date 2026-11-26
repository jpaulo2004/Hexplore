"""The Tags section (the tag manager tree) and the Tag priority section."""

import tkinter as tk
from tkinter import messagebox, ttk

from ..model import EDIT_LIBRARY, SCOPE_MAP, TagError
from ..photos import fill_color
from .dialogs import TOP_LEVEL, ChoiceDialog, StringDialog, TagDialog
from .drag_reorder import for_treeview
from .widgets import Description, TreeTooltip
from . import theme


def scope_text(doc, tid):
    tag = doc.tags[tid]
    if tag.scope == SCOPE_MAP:
        return "Map only"
    return "Library" if tag.in_library else "Other library"


class TagPanel:
    """Tag tree with every tag this map can use: the global library's plus the
    map's own. Tags are made, edited and deleted here (and in Hex details); they go on
    hexes in Hex details (10.01: picking one here picks no tool)."""

    def __init__(self, parent, app):
        self.app = app
        px = app.px
        self.doc = app.doc
        self._built = False

        frame = ttk.Frame(parent)
        frame.pack(fill="x")
        self.tree = ttk.Treeview(frame, columns=("scope", "count"), show="tree headings",
                                 height=10, selectmode="browse")
        self.tree.heading("#0", text="Tag", anchor="w")
        # Rows and headings have tooltips (9.06).
        TreeTooltip(self.tree, lambda iid: (f"{self.doc.path(iid)}: double-click to edit "
                                            "it; right-click for more")
                    if iid in self.doc.tags else "")
        self.tree.heading("scope", text="Saved in", anchor="w")
        self.tree.heading("count", text="Hexes", anchor="e")
        self.tree.column("#0", width=px(150), minwidth=px(90), stretch=True)
        self.tree.column("scope", width=px(78), minwidth=px(60), stretch=False)
        self.tree.column("count", width=px(46), minwidth=px(36), stretch=False, anchor="e")
        self.tree.tag_configure("map", foreground=theme.MAP_TAG)
        self.tree.tag_configure("outside", foreground=theme.MUTED)
        self.tree.tag_configure("foreign", foreground=theme.WARNING)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")   # first, so it keeps its room (10.12)
        self.tree.pack(side="left", fill="x", expand=True)

        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(px(6), 0))
        for text, cmd in (("+ Tag", self.add_top), ("+ Child", self.add_child),
                          ("Edit", self.edit), ("Delete", self.delete)):
            ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0).pack(
                side="left", padx=(0, px(4)))
        self.more = ttk.Menubutton(row, text="More", takefocus=0)
        self.more_menu = tk.Menu(self.more, tearoff=False, postcommand=self._fill_more)
        self.more.configure(menu=self.more_menu)
        self.more.pack(side="left")

        Description(parent, app, "tags.colors", wrap=px(300),
                    text="Blue: this map only. Grey: not in this map yet. Orange: from "
                         "another computer.",
                    more="Grey: library tags not in this map yet. Orange: library tags from "
                         "another computer.").pack(anchor="w", fill="x", pady=(px(6), 0))

        self.context = tk.Menu(self.tree, tearoff=False)
        self.tree.bind("<Double-1>", self._on_double)
        self.tree.bind("<Button-3>", self._on_context)
        if app.is_mac:
            self.tree.bind("<Button-2>", self._on_context)
        self.tree.bind("<Delete>", lambda e: self.delete())

    # ------------------------------------------------------------ refresh
    def selected(self):
        sel = self.tree.selection()
        return sel[0] if sel and sel[0] in self.doc.tags else None

    def refresh(self):
        tree, doc = self.tree, self.doc
        if self._built:
            opened = {iid for iid in self._all_items() if tree.item(iid, "open")}
        else:
            opened = set(doc.children(None))  # first build: show the top-level tags opened
            self._built = True
        keep = self.selected()
        y = tree.yview()[0]
        tree.delete(*tree.get_children())
        counts = doc.tag_use_counts()
        for tid in doc.walk():
            tag = doc.tags[tid]
            src = doc.fill_source(tid)
            image = self.app.swatches.get(fill_color(src[1]), hollow=src[0] != tid) if src else \
                self.app.swatches.blank
            if tag.scope == SCOPE_MAP:
                row_tag = "map"
            elif not tag.in_library:
                row_tag = "foreign"
            elif not doc.is_in_map(tid):
                row_tag = "outside"
            else:
                row_tag = ""
            tree.insert(tag.parent or "", "end", iid=tid, text=tag.name, image=image,
                        open=tid in opened, tags=(row_tag,) if row_tag else (),
                        values=(scope_text(doc, tid), counts.get(tid, "") or ""))
        tree.yview_moveto(y)
        if keep in doc.tags:
            tree.selection_set(keep)
            tree.see(keep)

    def refresh_counts(self):
        counts = self.doc.tag_use_counts()
        for tid in self._all_items():
            self.tree.set(tid, "count", counts.get(tid, "") or "")

    def _all_items(self):
        out, stack = [], list(self.tree.get_children())
        while stack:
            iid = stack.pop()
            out.append(iid)
            stack.extend(self.tree.get_children(iid))
        return out

    def select(self, tid):
        if self.tree.exists(tid):
            for t in self.doc.ancestors(tid):
                self.tree.item(t, open=True)
            self.tree.selection_set(tid)
            self.tree.see(tid)

    # ------------------------------------------------------------ events
    def _on_double(self, e):
        if self.tree.identify_row(e.y):
            self.edit()
            return "break"
        return None

    def _on_context(self, e):
        iid = self.tree.identify_row(e.y)
        if iid:
            self.tree.selection_set(iid)
        self._fill_menu(self.context)
        self.context.tk_popup(e.x_root, e.y_root)
        self.context.grab_release()

    def _fill_more(self):
        self._fill_menu(self.more_menu)

    def _fill_menu(self, menu):
        menu.delete(0, "end")
        tid = self.selected()
        doc = self.doc
        on = "normal" if tid else "disabled"
        menu.add_command(label="New top-level tag...", command=self.add_top)
        menu.add_command(label="New child tag...", command=self.add_child, state=on)
        menu.add_separator()
        menu.add_command(label="Edit tag...", command=self.edit, state=on)
        menu.add_command(label="Rename...", command=self.rename, state=on)
        menu.add_separator()
        menu.add_command(label="Move up", command=lambda: self.move(-1), state=on)
        menu.add_command(label="Move down", command=lambda: self.move(1), state=on)
        menu.add_command(label="Change parent...", command=self.change_parent, state=on)
        menu.add_separator()
        in_map = bool(tid and doc.is_in_map(tid))
        menu.add_command(label="Add to this map", command=self.add_to_map,
                         state="normal" if tid and not in_map else "disabled")
        menu.add_command(label="Remove from this map", command=self.remove_from_map,
                         state="normal" if tid and doc.can_remove_from_map(tid) else "disabled")
        tag = doc.tags.get(tid) if tid else None
        if tag is not None and tag.scope != SCOPE_MAP and not tag.in_library:
            menu.add_command(label="Add to my library", command=self.promote)
        else:
            menu.add_command(label="Add to the global library", command=self.promote,
                             state="normal" if tag is not None and tag.scope == SCOPE_MAP
                             else "disabled")
        menu.add_separator()
        menu.add_command(label="Delete...", command=self.delete, state=on)

    # ------------------------------------------------------------ actions
    # Each takes the tag and the window to put its dialogs over, so Hex details (7.11)
    # can run them on the tag chosen in its checklist; here they use the tree's choice.
    def _run(self, fn, *args, window=None, **kw):
        try:
            return fn(*args, **kw)
        except TagError as exc:
            messagebox.showerror("Tag", str(exc), parent=window or self.tree)
            return None

    def add_top(self):
        self.new_tag(None)

    def add_child(self):
        tid = self.selected()
        if tid is None:
            self.app.flash_status("Select a tag first, then add a child to it.")
            return
        self.new_tag(tid)

    def new_tag(self, parent_id, window=None, hexes=()):
        """Ask for a new tag under `parent_id` (None: top level). With `hexes`, the
        dialog offers to put it on them, in the same undo step. Returns its id."""
        n = len(hexes)
        tick = None if not n else ("Put it on this hex" if n == 1 else
                                   f"Put it on the {n} selected hexes")
        got = TagDialog(window or self.tree, self.app, parent_id=parent_id,
                        tick_text=tick).show()
        if not got:
            return None
        doc = self.doc
        doc.begin("New tag", kind=EDIT_LIBRARY)
        try:
            tid = self._run(doc.create_tag, got["name"], got["parent"], got["scope"],
                            got["color"], got["fields"], got["icon"], got["photo"],
                            got["movement"], got["advanced"], got["elevation"],
                            got["obstructed"], window=window)
            if tid and got.get("tick"):
                doc.assign_tag(list(hexes), tid)
        finally:
            doc.commit()
        if tid:
            self.refresh()
            self.select(tid)
            self.warn_if_quiet(tid, window)
        return tid

    def warn_if_quiet(self, tid, window=None):
        """A new tag that nothing on the map shows or uses (10.03, `doc.tag_is_quiet`):
        say so, and offer to give it a look. "Don't ask again" (Help > Show Warnings
        Again brings it back)."""
        doc = self.doc
        if tid not in doc.tags or not doc.tag_is_quiet(tid):
            return
        name = doc.tags[tid].name
        if self.app.notice("quiet_tag", "This tag won't show on the map",
                           f"“{name}” has no look (a color, photo or icon), no Elevation, "
                           "no Obstructed View? and no movement cost, so nothing on the map "
                           "shows it. You can still find its hexes with Find's tag filter, "
                           "and the hover window and Hex details list it.",
                           "Give it a look...") == "alt":
            self.edit(tid, window, give_look=True)

    def edit(self, tid=None, window=None, give_look=False):
        tid = tid or self.selected()
        if tid is None:
            return
        got = TagDialog(window or self.tree, self.app, tag_id=tid, give_look=give_look).show()
        if got:
            self._run(self.doc.update_tag, tid, name=got["name"], color=got["color"],
                      fields=got["fields"], parent=got["parent"], icon=got["icon"],
                      photo=got["photo"], movement=got["movement"], advanced=got["advanced"],
                      elevation=got["elevation"], obstructed=got["obstructed"],
                      window=window)

    def rename(self, tid=None, window=None):
        tid = tid or self.selected()
        if tid is None:
            return
        name = StringDialog(window or self.tree, self.app.px, "Rename tag", "New name:",
                            self.doc.tags[tid].name).show()
        if name is not None:
            self._run(self.doc.update_tag, tid, name=name, label="Rename tag", window=window)

    def move(self, delta):
        tid = self.selected()
        if tid is not None:
            self.doc.move_tag(tid, delta)

    def change_parent(self, tid=None, window=None):
        tid = tid or self.selected()
        if tid is None:
            return
        doc = self.doc
        options = doc.valid_parents(tid)
        labels = [TOP_LEVEL] + [doc.path(t) for t in options]
        current = doc.tags[tid].parent
        initial = doc.path(current) if current in options else TOP_LEVEL
        got = ChoiceDialog(window or self.tree, self.app.px, "Change parent",
                           f"Move '{doc.tags[tid].name}' under:", labels, initial).show()
        if got is None:
            return
        parent = None if got == TOP_LEVEL else options[labels.index(got) - 1]
        self._run(doc.update_tag, tid, parent=parent, label="Move tag", window=window)

    def add_to_map(self):
        tid = self.selected()
        if tid is not None:
            self.doc.include_in_map(tid)

    def remove_from_map(self):
        tid = self.selected()
        if tid is not None:
            self.doc.remove_from_map(tid)

    def promote(self):
        tid = self.selected()
        if tid is not None:
            self.doc.promote(tid)

    def delete(self, tid=None, window=None):
        tid = tid or self.selected()
        if tid is None:
            return
        doc = self.doc
        tag = doc.tags[tid]
        kids = len(doc.descendants(tid))
        uses = doc.tag_usage(tid)
        lines = [f"Delete the tag '{doc.path(tid)}'"
                 + (f" and its {kids} child tag{'s' if kids != 1 else ''}?" if kids else "?")]
        if uses:
            lines.append(f"{uses} hex{'es' if uses != 1 else ''} in this map "
                         f"{'have' if uses != 1 else 'has'} it. It will be removed from "
                         f"{'them' if uses != 1 else 'it'}, along with its field values.")
        if tag.scope != SCOPE_MAP and tag.in_library:
            lines.append("It will also be removed from your global library. Other maps keep "
                         "their own copy.")
        lines.append("You can undo this.")
        if messagebox.askyesno("Delete tag", "\n\n".join(lines), icon="warning",
                               parent=window or self.tree):
            doc.delete_tag(tid)


class PriorityPanel:
    """The ordered tag priority list: when a hex with no hand paint has several tags
    with a look, the one whose look comes from the tag highest in this list is shown."""

    def __init__(self, parent, app):
        self.app = app
        self.doc = app.doc
        px = app.px
        Description(parent, app, "priority.about", wrap=px(300),
                    text="The highest tag here gives a hex its look.",
                    more="When a hex with no hand paint has several tags with a look "
                         "(Advanced, in the tag editor), the highest one here is shown. "
                         "Drag a row, or use Move up and Move down.").pack(
            anchor="w", fill="x", pady=(0, px(6)))
        frame = ttk.Frame(parent)
        frame.pack(fill="x")
        self.tree = ttk.Treeview(frame, show="tree", height=6, selectmode="browse")
        self.tree.tag_configure("plain", foreground=theme.MUTED)
        TreeTooltip(self.tree, lambda iid: "Drag it, or use Move up and Move down: where a "
                                           "hex has several tags, the higher one's color "
                                           "and icon win")
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")   # first, so it keeps its room (10.12)
        self.tree.pack(side="left", fill="x", expand=True)
        # Rows drag up and down too (7.12); each drag is one undo step.
        self.drag = for_treeview(self.tree, self._dropped, self._may_drag, px)
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(px(6), 0))
        ttk.Button(row, text="Move up", style="Small.TButton", takefocus=0,
                   command=lambda: self.move(-1)).pack(side="left", padx=(0, px(4)))
        ttk.Button(row, text="Move down", style="Small.TButton", takefocus=0,
                   command=lambda: self.move(1)).pack(side="left")
        self.empty = ttk.Label(parent, text="", style="Hint.TLabel")
        self.empty.pack(anchor="w", pady=(px(4), 0))

    def refresh(self):
        tree, doc = self.tree, self.doc
        keep = tree.selection()
        tree.delete(*tree.get_children())
        for tid in doc.priority:
            tag = doc.tags[tid]
            color = tag.color if tag.advanced else None
            tree.insert("", "end", iid=tid, text=doc.path(tid),
                        image=self.app.swatches.get(color),
                        tags=() if color else ("plain",))
        if keep and tree.exists(keep[0]):
            tree.selection_set(keep[0])
            tree.see(keep[0])
        self.empty.configure(text="" if doc.priority else
                             "Tags appear here once they are used in this map.")

    def move(self, delta):
        sel = self.tree.selection()
        if sel and self.doc.move_priority(sel[0], delta):
            self.tree.selection_set(sel[0])
            self.tree.see(sel[0])

    def _may_drag(self, tid):
        if not self.doc.allows(EDIT_LIBRARY):
            self.app.explain_blocked(EDIT_LIBRARY)
            return False
        return True

    def _dropped(self, tid, index):
        if self.doc.move_priority_to(tid, index):
            self.tree.selection_set(tid)
            self.tree.see(tid)

