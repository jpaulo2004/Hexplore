"""The Find section: text search, tag filter, dimming and the results list."""

import tkinter as tk
from tkinter import ttk

from ..render import label_text
from .tips import SECTION_TIPS, apply_tips
from .widgets import Tooltip, make_listbox
from . import theme

MAX_RESULTS = 1000


class FindPanel:
    def __init__(self, parent, app):
        self.app = app
        self.doc = app.doc
        px = app.px
        self.results = []
        self._tag_ids = []
        self._job = None

        ttk.Label(parent, text="Search names, tags, notes and field values").pack(anchor="w")
        self.search_var = tk.StringVar()
        self.entry = ttk.Entry(parent, textvariable=self.search_var)
        self.entry.pack(fill="x", pady=(px(3), px(8)))
        self.search_var.trace_add("write", lambda *a: self.schedule(150))
        self.entry.bind("<Return>", lambda e: self.run())

        ttk.Label(parent, text="Hexes with any of these tags").pack(anchor="w")
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(px(3), px(4)))
        self.tag_list = make_listbox(frame, app.fonts, height=5, selectmode="multiple")
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tag_list.yview)
        self.tag_list.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")   # first, so it keeps its room (10.12)
        self.tag_list.pack(side="left", fill="x", expand=True)
        self.tag_list.bind("<<ListboxSelect>>", lambda e: self.run())

        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(px(2), px(6)))
        ttk.Checkbutton(row, text="Dim others", variable=app.dim_var, command=self.run,
                        takefocus=0).pack(side="left")
        ttk.Checkbutton(row, text="Highlight", variable=app.highlight_var, command=self.run,
                        takefocus=0).pack(side="left", padx=(px(8), 0))
        ttk.Button(row, text="Clear", style="Small.TButton", command=self.clear,
                   takefocus=0).pack(side="right")

        self.count = ttk.Label(parent, text="", style="Muted.TLabel")
        self.count.pack(anchor="w")
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=(px(3), 0))
        self.result_list = make_listbox(frame, app.fonts, height=7, selectmode="browse")
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.result_list.yview)
        self.result_list.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")   # first, so it keeps its room (10.12)
        self.result_list.pack(side="left", fill="x", expand=True)
        self.result_list.bind("<<ListboxSelect>>", self._on_result)
        # Tooltips (9.06).
        Tooltip(self.result_list, "The hexes found: click one to go to it")
        Tooltip(self.tag_list, "Find hexes with any of the tags picked (click to pick several)")
        apply_tips(parent, SECTION_TIPS["Find"], app)

    @property
    def active(self):
        return bool(self.search_var.get().strip() or self.selected_tags())

    def selected_tags(self):
        return [self._tag_ids[i] for i in self.tag_list.curselection() if i < len(self._tag_ids)]

    def refresh_tags(self):
        """Rebuild the tag filter list, keeping the chosen tags chosen."""
        keep = set(self.selected_tags())
        doc = self.doc
        self._tag_ids = [t for t in doc.walk() if doc.is_in_map(t)]
        self.tag_list.delete(0, "end")
        for i, tid in enumerate(self._tag_ids):
            self.tag_list.insert("end", doc.path(tid))
            if tid in keep:
                self.tag_list.selection_set(i)

    def schedule(self, delay=200):
        if self._job is not None:
            self.entry.after_cancel(self._job)
        self._job = self.entry.after(delay, self.run)

    def run(self):
        if self._job is not None:
            self.entry.after_cancel(self._job)
            self._job = None
        self.results = self.doc.search(self.search_var.get(), self.selected_tags())
        self.app.set_find_results(self.results)
        fill_results(self.result_list, self, self.results[:MAX_RESULTS])
        self.count.configure(text=self.count_text())

    def result_label(self, h):
        """How a match is listed: its name (or placeholder) and coordinates."""
        name = self.doc.hex_title(h)[0]
        return f"{name}   ({label_text(h, self.app.coord_mode_var.get(), self.doc.pointy)})"

    def count_text(self):
        n = len(self.results)
        if not self.active:
            return ""
        if n > MAX_RESULTS:
            return f"{n} matches (showing the first {MAX_RESULTS})"
        return f"{n} match{'es' if n != 1 else ''}"

    def set_tag(self, tid, chosen):
        """Add a tag to the filter or take it off (used by the Find bar over the map)."""
        if tid in self._tag_ids:
            i = self._tag_ids.index(tid)
            if chosen:
                self.tag_list.selection_set(i)
            else:
                self.tag_list.selection_clear(i)
            self.run()

    def tag_choices(self):
        """[(tag id, path)] of the tags the filter offers: the tags in this map."""
        return [(t, self.doc.path(t)) for t in self._tag_ids]

    def clear(self):
        self.search_var.set("")
        self.tag_list.selection_clear(0, "end")
        self.run()

    def _on_result(self, e):
        sel = self.result_list.curselection()
        if sel and sel[0] < len(self.results):
            self.app.go_to_hex(self.results[sel[0]])


def fill_results(listbox, panel, hexes):
    """List matches; placeholder names are muted (a listbox can't show italics)."""
    listbox.delete(0, "end")
    for i, h in enumerate(hexes):
        listbox.insert("end", panel.result_label(h))
        if not panel.doc.hex_title(h)[1]:
            listbox.itemconfigure(i, foreground=theme.MUTED)
