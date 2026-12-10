"""The tag checklist (10.03): the tag tree with tick boxes, as Hex details' Tags section
shows it (7.11, S7-48), built once for every window that gives something a set of tags,
so they can't drift apart.

`TagChecklist` is the tree itself: every tag of the map with its branches folding, a
tick box per row (the icon set's check-off, -on, -mixed, -implied, -auto, -kept and
-blocked) and the tag's name; a click or Space on a row calls `on_toggle(tid)`. Hex
details works out each row's state from its hexes (hand tags, rules, colors, icons,
routes, the big hex) and keeps its six buttons (New..., Child..., Rename..., Edit...,
Move..., Delete...) beside it.

`TagPicker` is the ticks-only form every other window uses (Link icon to tag, the swatch
and palette editors, the icon editor, New route style): it holds the ticked tags itself,
shows a ticked tag's ancestors as implied (as Hex details does) and says where new tags
are made. It has no buttons and no right-click menu: tags are made only in Hex details
and the Tags section."""

from tkinter import ttk

from .widgets import Description, checkbox_images

# The line under every TagPicker.
WHERE_NOTE = "New tags are made in Hex details or the Tags section."


class TagChecklist(ttk.Frame):
    """The tree of tags with a tick box per row. `on_toggle(tid)` runs for a click on a
    row (not on its fold arrow) or Space on the focused row."""

    def __init__(self, parent, app, height=7, on_toggle=None):
        super().__init__(parent)
        self.app = app
        self.on_toggle = on_toggle
        self.images = checkbox_images(app.px)
        self.tree = ttk.Treeview(self, show="tree", style="Check.Treeview", height=height,
                                 selectmode="browse")
        sb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Button-1>", self._on_click)
        self.tree.bind("<space>", self._on_key)
        self._sig = None   # the tag tree it was built from: (id, parent, name) in order

    @property
    def doc(self):
        return self.app.doc

    def rebuild(self):
        """Build the rows again if the tags (or their names or parents) changed since
        last time, keeping which branches are open. True if it did."""
        doc, tree = self.doc, self.tree
        sig = tuple((t, doc.tags[t].parent, doc.tags[t].name) for t in doc.walk())
        if sig == self._sig:
            return False
        self._sig = sig
        opened = {iid for iid in self.items() if tree.item(iid, "open")}
        tree.delete(*tree.get_children())
        for tid, parent, name in sig:
            tree.insert(parent or "", "end", iid=tid, text=" " + name, open=tid in opened)
        return True

    def items(self):
        """Every row's tag id (the tree's order isn't kept: use doc.walk() for that)."""
        out, stack = [], list(self.tree.get_children())
        while stack:
            iid = stack.pop()
            out.append(iid)
            stack.extend(self.tree.get_children(iid))
        return out

    def set_row(self, tid, state, note="", row_tags=()):
        """Show tag `tid` ticked as `state` (a CHECK_STATES name), its name followed by
        `note` ("   route", "   from World"), in the look of `row_tags`."""
        self.tree.item(tid, image=self.images[state], text=" " + self.doc.tags[tid].name + note,
                       tags=row_tags)

    def open_to(self, tid):
        """Open the branches above `tid`, so its row shows."""
        for a in self.doc.ancestors(tid):
            self.tree.item(a, open=True)

    def choose(self, tid):
        """Make `tid` the chosen row (selected, focused, in view)."""
        if self.tree.exists(tid):
            self.open_to(tid)
            self.tree.selection_set(tid)
            self.tree.focus(tid)
            self.tree.see(tid)

    def chosen(self):
        sel = self.tree.selection()
        return sel[0] if sel and sel[0] in self.doc.tags else None

    def _on_click(self, e):
        iid = self.tree.identify_row(e.y)
        if not iid or "indicator" in self.tree.identify_element(e.x, e.y):
            return None   # let the fold arrow work
        self.choose(iid)
        if self.on_toggle is not None:
            self.on_toggle(iid)
        return "break"

    def _on_key(self, e):
        iid = self.tree.focus()
        if iid and self.on_toggle is not None:
            self.on_toggle(iid)
        return "break"


class TagPicker(ttk.Frame):
    """Ticks only (10.03): the tags a thing gives, ticked in the checklist. `tags` are
    the ones ticked to start; `on_change(tags)` runs after each tick with the ticked tags
    in tree order (windows that apply edits as they are made use it; the others read
    `value()` on OK). `wrap` is the note's width; `note=False` leaves the note out (the
    New hex field window has no explanatory lines, 11.09)."""

    def __init__(self, parent, app, tags=(), on_change=None, height=8, wrap=None, note=True):
        super().__init__(parent)
        self.app = app
        self.on_change = on_change
        self.enabled = True
        self.checklist = TagChecklist(self, app, height, on_toggle=self._toggle)
        self.checklist.pack(fill="both", expand=True)
        self.note = None
        if note:
            self.note = Description(self, app, "tags.where", text=WHERE_NOTE,
                                    wrap=wrap or app.px(300))
            self.note.pack(anchor="w", fill="x", pady=(app.px(4), 0))
        self._ticked = set()
        self.set_tags(tags)

    @property
    def tree(self):
        return self.checklist.tree

    def value(self):
        """The ticked tags, in tree order."""
        return [t for t in self.app.doc.walk() if t in self._ticked]

    def set_tags(self, tags):
        """Tick exactly `tags` (from the thing the window shows), opening their branches."""
        doc = self.app.doc
        self._ticked = {t for t in tags if t in doc.tags}
        self.refresh()
        for t in self._ticked:
            self.checklist.open_to(t)

    def set_enabled(self, on):
        """Off, the ticks show but can't change (a built-in thing, or another mode)."""
        self.enabled = bool(on)
        self.tree.state(["!disabled"] if on else ["disabled"])

    def refresh(self):
        doc = self.app.doc
        self.checklist.rebuild()
        self._ticked &= set(doc.tags)
        implied = {a for t in self._ticked for a in doc.ancestors(t)}
        for tid in self.checklist.items():
            state = "on" if tid in self._ticked else "implied" if tid in implied else "off"
            self.checklist.set_row(tid, state)

    def _toggle(self, tid):
        if not self.enabled or tid not in self.app.doc.tags:
            return
        self._ticked ^= {tid}
        self.refresh()
        if self.on_change is not None:
            self.on_change(self.value())
