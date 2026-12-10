"""Edit > Auto-tag Rules...: build WHEN / THEN rules without typing code.

Left: this map's rules, each switched on or off, plus the global rule library. Right:
the selected rule. Every change shows on the map at once, so you see the result as
you build, but nothing is committed until you press Apply or close the window, which
asks "Commit these changes?" (7.13). Yes keeps them as one undo step; No puts the
rules, the map and the rule library back as they were. Paint mode only, like the
other map-wide settings.

Grouping: the top group holds conditions and groups, and a group holds conditions.
Each group is "all of", "any of", "none of" or "not all of", which covers AND, OR
and NOT. "Advanced mode?" swaps the builder for the rule as text (rule_text.py),
checked as you type; that text can hold groups inside groups, which the builder
can't show, so such a rule stays in text.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from ..model import STANDARD, STANDARD_FIELDS, format_field_value
from ..rule_text import fits_builder, parse_rule, rule_to_text
from ..rules import (ELEV_LABELS, ELEV_OPS, FIELD_OPS, OP_LABELS, OPS_FOR_TYPE, Condition,
                     Group, Rule, elevation_value, rule_cycles)
from .place import center_window
from .tips import tip
from .widgets import make_listbox
from . import theme

GROUP_MODES = (("all of", "and", False), ("any of", "or", False), ("none of", "or", True),
               ("not all of", "and", True))
MODE_LABELS = [m[0] for m in GROUP_MODES]
TYPES = (("tag", "This hex"), ("neighbors", "Neighbors"), ("field", "Field"),
         ("elevation", "Elevation"))
TYPE_LABELS = [t[1] for t in TYPES]
QUANT_LABELS = (("any", "any"), ("all", "all"), ("atleast", "at least"))
LIVE_DELAY = 250   # ms after typing before the map is updated


def group_mode(g):
    for label, op, neg in GROUP_MODES:
        if g.op == op and g.negate == neg:
            return label
    return MODE_LABELS[0]


class RulesWindow(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.doc = app.doc
        px = app.px
        self.title("Auto-tag rules")
        self.configure(bg=theme.PANEL)
        self.transient(app.root)
        self.minsize(px(760), px(480))
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.selected = None      # rule id
        self.draft = None         # the selected rule being edited (a copy)
        self._job = None
        self._building = False
        # The changes since the window opened (or since Apply) are pending: the map's in
        # the document's rule session, the library's in this working copy.
        self.doc.start_rule_session()
        self.library = [r.copy() for r in app.rule_library]
        self._library_at_start = [r.to_dict() for r in self.library]
        self._applied = False

        outer = ttk.Frame(self, padding=px(12))
        outer.pack(fill="both", expand=True)
        left = ttk.Frame(outer)
        left.pack(side="left", fill="y")
        ttk.Label(left, text="THIS MAP'S RULES", style="Header.TLabel").pack(anchor="w")
        self.list = ttk.Treeview(left, columns=("on", "adds"), show="tree headings",
                                 selectmode="browse", height=14)
        self.list.heading("#0", text="Rule")
        self.list.heading("on", text="On")
        self.list.heading("adds", text="Adds")
        self.list.column("#0", width=px(150))
        self.list.column("on", width=px(36), anchor="center")
        self.list.column("adds", width=px(110))
        self.list.pack(fill="y", expand=True, pady=(px(4), 0))
        self.list.bind("<<TreeviewSelect>>", self._on_pick)
        self.list.bind("<Button-1>", self._on_list_click, add="+")
        row = ttk.Frame(left)
        row.pack(fill="x", pady=(px(6), 0))
        for text, cmd in (("New", self.new_rule), ("Duplicate", self.duplicate),
                          ("Delete", self.delete), ("Up", lambda: self.move(-1)),
                          ("Down", lambda: self.move(1))):
            ttk.Button(row, text=text, style="Small.TButton", command=cmd).pack(
                side="left", padx=(0, px(3)))
        ttk.Label(left, text="RULE LIBRARY (ALL MAPS)", style="Header.TLabel").pack(
            anchor="w", pady=(px(14), 0))
        self.lib_list = make_listbox(left, app.fonts, height=5, exportselection=False)
        self.lib_list.pack(fill="x", pady=(px(4), 0))
        row = ttk.Frame(left)
        row.pack(fill="x", pady=(px(6), 0))
        ttk.Button(row, text="Add to map", style="Small.TButton",
                   command=self.add_from_library).pack(side="left", padx=(0, px(3)))
        ttk.Button(row, text="Save rule to library", style="Small.TButton",
                   command=self.save_to_library).pack(side="left", padx=(0, px(3)))
        ttk.Button(row, text="Remove", style="Small.TButton",
                   command=self.remove_from_library).pack(side="left")

        right = self.right = ttk.Frame(outer)
        right.pack(side="left", fill="both", expand=True, padx=(px(16), 0))
        self.empty = ttk.Label(right, text="Choose a rule on the left, or make a New one.",
                               style="Muted.TLabel")
        self.editor = ttk.Frame(right)
        top = ttk.Frame(self.editor)
        top.pack(fill="x")
        self.name_label = ttk.Label(top, text="Rule")
        self.name_label.pack(side="left")
        self.name_var = tk.StringVar()
        self.name_entry = ttk.Entry(top, textvariable=self.name_var, width=28)
        self.name_entry.pack(side="left", padx=(app.px(8), app.px(12)))
        self.name_var.trace_add("write", lambda *a: self._edited(live=False))
        self.on_var = tk.BooleanVar()
        self.on_check = ttk.Checkbutton(top, text="On", variable=self.on_var,
                                        command=lambda: self._edited())
        self.on_check.pack(side="left")
        self.advanced_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="Advanced mode?", variable=self.advanced_var,
                        command=self._toggle_advanced).pack(side="right")

        when_label = ttk.Label(self.editor, text="WHEN", style="Header.TLabel")
        when_label.pack(anchor="w", pady=(px(12), px(4)))
        canvas_frame = ttk.Frame(self.editor)
        canvas_frame.pack(fill="both", expand=True)
        self.cond_canvas = tk.Canvas(canvas_frame, bg=theme.PANEL, highlightthickness=0, bd=0)
        sb = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.cond_canvas.yview)
        self.cond_canvas.configure(yscrollcommand=sb.set)
        self.cond_canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.cond_frame = ttk.Frame(self.cond_canvas)
        self.cond_canvas.create_window(0, 0, window=self.cond_frame, anchor="nw")
        self.cond_frame.bind("<Configure>", lambda e: self.cond_canvas.configure(
            scrollregion=self.cond_canvas.bbox("all")))

        then = ttk.Frame(self.editor)
        then.pack(fill="x", pady=(px(10), 0))
        ttk.Label(then, text="THEN add tag", style="Header.TLabel").pack(side="left")
        self.then_var = tk.StringVar()
        self.then_cb = ttk.Combobox(then, textvariable=self.then_var, state="readonly", width=34)
        self.then_cb.pack(side="left", padx=(px(8), px(6)))
        self.then_cb.bind("<<ComboboxSelected>>", lambda e: self._edited())
        # Rules pick existing tags (S7-52); new tags are made only in Hex details and the
        # Tags section (10.03).
        tip(self.then_cb, "The tag this rule adds. New tags are made in Hex details or the "
                          "Tags section.")
        # What the builder shows, packed again in this order when it comes back.
        self.builder_parts = ((when_label, dict(anchor="w", pady=(px(12), px(4)))),
                              (canvas_frame, dict(fill="both", expand=True)),
                              (then, dict(fill="x", pady=(px(10), 0))))

        # Advanced mode: the rule as text, checked as it is typed (7.14).
        self.text_part = ttk.Frame(self.editor)
        tf = ttk.Frame(self.text_part)
        tf.pack(fill="both", expand=True)
        self.text = tk.Text(tf, wrap="none", undo=True, font=app.fonts.mono, bg=theme.FIELD,
                            fg=theme.FG, insertbackground=theme.FG, relief="flat",
                            highlightthickness=0,
                            padx=px(8), pady=px(6), height=12)
        tsb = ttk.Scrollbar(tf, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=tsb.set)
        tsb.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_configure("error", background="#5a2a2a")
        self.text.bind("<<Modified>>", self._text_modified)
        row = ttk.Frame(self.text_part)
        row.pack(fill="x", pady=(px(6), 0))
        ttk.Button(row, text="Syntax help", style="Small.TButton",
                   command=app.show_rule_syntax).pack(side="right")
        self.text_note = ttk.Label(row, text="", style="Hint.TLabel", wraplength=px(520),
                                   justify="left")
        self.text_note.pack(side="left", anchor="w")
        self.text_errors = ttk.Label(self.text_part, text="", style="Warn.TLabel",
                                     wraplength=px(640), justify="left")
        self.text_errors.pack(anchor="w", pady=(px(4), 0))
        self._text_job = None
        self._filling = False

        self.status = ttk.Label(self.editor, text="", style="Hint.TLabel", wraplength=px(640),
                                justify="left")
        self.status.pack(anchor="w", pady=(px(10), 0))
        self.warning = ttk.Label(right, text="", style="Warn.TLabel", wraplength=px(640),
                                 justify="left")
        self.warning.pack(side="bottom", anchor="w", pady=(px(8), 0))
        foot = ttk.Frame(right)
        foot.pack(side="bottom", fill="x", pady=(px(8), 0))
        ttk.Button(foot, text="Close", command=self.close).pack(side="right")
        ttk.Button(foot, text="Apply", command=self.apply).pack(side="right", padx=(0, px(6)))
        self.pending_note = ttk.Label(foot, text="", style="Hint.TLabel")
        self.pending_note.pack(side="left")

        self.bind("<Escape>", lambda e: self.close())
        app.bind_shortcuts(self)
        self.refresh()
        if self.doc.rules:
            self.select(self.doc.rules[0].id)
        else:
            self._show_editor(False)
        center_window(self, app.root, (px(980), px(640)))

    # ------------------------------------------------------------ choices
    def tag_choices(self):
        doc = self.doc
        return [(t, doc.path(t)) for t in doc.walk()]

    def tag_label(self, tid, rule=None):
        doc = self.doc
        if tid in doc.tags:
            return doc.path(tid)
        if tid is None:
            return ""
        name = (rule.tag_names.get(tid) if rule else None) or tid
        return f"(missing tag: {name})"

    def tag_from_label(self, label):
        for t, path in self.tag_choices():
            if path == label:
                return t
        return None

    def field_choices(self):
        """(field def, label) for the standard fields (9.10), then every field a tag
        defines, once each."""
        out = [(f, f"{f.name} ({STANDARD})") for f in STANDARD_FIELDS]
        seen = {f.id for f in STANDARD_FIELDS}
        doc = self.doc
        for t in doc.walk():
            for f in doc.tags[t].fields:
                if f.id not in seen:
                    seen.add(f.id)
                    out.append((f, f"{f.name} ({doc.tags[t].name})"))
        return out

    # ------------------------------------------------------------ list
    def refresh(self):
        """Rebuild the rule list and the library list (keeping the selection)."""
        doc = self.doc
        loops = {rid for ids, _ in rule_cycles(doc.rules, doc.lineage, doc.tag_terrain)
                 for rid in ids}
        self.list.delete(*self.list.get_children())
        for r in doc.rules:
            text = r.name + ("  (loop)" if r.id in loops else "")
            self.list.insert("", "end", iid=r.id, text=text,
                             values=("on" if r.enabled else "off", self.tag_label(r.add, r)))
        if self.selected is not None and doc.rule(self.selected) is not None:
            self.list.selection_set(self.selected)
        self.lib_list.delete(0, "end")
        for r in self.library:
            used = any(m.source == r.id for m in doc.rules)
            self.lib_list.insert("end", r.name + ("  (in this map)" if used else ""))
        self._update_status()
        self._update_pending()

    def _on_list_click(self, e):
        # A click in the On column switches the rule on or off.
        if self.list.identify_column(e.x) != "#1":
            return None
        rid = self.list.identify_row(e.y)
        r = self.doc.rule(rid)
        if r is None:
            return None
        r = r.copy()
        r.enabled = not r.enabled
        self._replace(r, f"{'Switch on' if r.enabled else 'Switch off'} rule {r.name}")
        return None

    def _on_pick(self, e=None):
        sel = self.list.selection()
        if sel and sel[0] != self.selected:
            self.select(sel[0])

    def select(self, rid):
        self._flush()
        r = self.doc.rule(rid)
        if r is None:
            self.selected = self.draft = None
            self._show_editor(False)
            return
        self.selected = rid
        self.draft = r.copy()
        if tuple(self.list.selection()) != (rid,):
            self.list.selection_set(rid)
        self._show_editor(True)
        self._load()

    def _show_editor(self, on):
        if on:
            self.empty.pack_forget()
            self.editor.pack(fill="both", expand=True)
        else:
            self.editor.pack_forget()
            self.empty.pack(anchor="w")
            self._update_status()

    # ------------------------------------------------------------ list commands
    def new_rule(self):
        self._flush()
        r = Rule(name=self._unique_name("New rule"), when=Group("and", [Condition("tag")]))
        self._doc(self.doc.set_rules, self.doc.rules + [r], label="New rule")
        self.refresh()
        self.select(r.id)

    def _unique_name(self, base):
        names = {r.name for r in self.doc.rules}
        if base not in names:
            return base
        i = 2
        while f"{base} {i}" in names:
            i += 1
        return f"{base} {i}"

    def duplicate(self):
        r = self.doc.rule(self.selected)
        if r is None:
            return
        self._flush()
        c = Rule.from_dict(dict(r.to_dict(), id=None))
        c.name, c.source = self._unique_name(r.name + " copy"), None
        rules = list(self.doc.rules)
        rules.insert(rules.index(r) + 1, c)
        self._doc(self.doc.set_rules, rules, label="Duplicate rule")
        self.refresh()
        self.select(c.id)

    def delete(self):
        r = self.doc.rule(self.selected)
        if r is None:
            return
        self._flush()
        self._doc(self.doc.set_rules, [x for x in self.doc.rules if x.id != r.id],
                  label=f"Delete rule {r.name}")
        self.selected = None
        self.refresh()
        if self.doc.rules:
            self.select(self.doc.rules[0].id)
        else:
            self._show_editor(False)

    def move(self, delta):
        r = self.doc.rule(self.selected)
        if r is None:
            return
        self._flush()
        rules = list(self.doc.rules)
        i = rules.index(r)
        j = max(0, min(len(rules) - 1, i + delta))
        if i == j:
            return
        rules.insert(j, rules.pop(i))
        self._doc(self.doc.set_rules, rules, label="Reorder rules")
        self.refresh()

    # ------------------------------------------------------------ library
    def _library_pick(self):
        sel = self.lib_list.curselection()
        lib = self.library
        return lib[sel[0]] if sel and sel[0] < len(lib) else None

    def add_from_library(self):
        r = self._library_pick()
        if r is None:
            self.warning.configure(text="Choose a rule in the library list first.")
            return
        self._flush()
        copy = self._doc(self.doc.add_rule_copy, r)
        self.refresh()
        self.select(copy.id)

    def save_to_library(self):
        r = self.doc.rule(self.selected)
        if r is None:
            return
        self._flush()
        r = self.doc.rule(self.selected)
        lib = self.library
        entry = r.copy()
        entry.id = r.source or r.id
        entry.source = None
        entry.tag_names = {t: self.doc.tags[t].name for t in r.tags() if t in self.doc.tags}
        for i, old in enumerate(lib):
            if old.id == entry.id:
                if not messagebox.askyesno("Rule library", f"Replace “{old.name}” in "
                                           "the library with this version?", parent=self):
                    return
                lib[i] = entry
                break
        else:
            lib.append(entry)
        if r.source != entry.id:
            linked = r.copy()
            linked.source = entry.id
            self._replace(linked, "Link rule to library")
        self.refresh()

    def remove_from_library(self):
        r = self._library_pick()
        if r is None:
            return
        if messagebox.askyesno("Rule library", f"Remove “{r.name}” from the library? "
                               "Maps that use it keep their own copy.", parent=self):
            self.library.remove(r)
            self.refresh()

    # ------------------------------------------------------------ editor
    def _load(self):
        """Show the draft in the builder, or as text in Advanced mode. A rule with groups
        inside groups can only be shown as text."""
        d = self.draft
        if not self.advanced_var.get() and not fits_builder(d):
            self._set_advanced(True, "This rule has groups inside groups, which the builder "
                                     "can't show: edit it here, in Advanced mode.")
            return
        if self.advanced_var.get():
            self._building = True
            self.on_var.set(d.enabled)
            self._building = False
            self._fill_text()
            self._update_status()
            return
        self._building = True
        self.name_var.set(d.name)
        self.on_var.set(d.enabled)
        choices = self.tag_choices()
        self.then_cb.configure(values=[p for _, p in choices])
        self.then_var.set(self.tag_label(d.add, d))
        self._build_conditions()
        self._building = False
        self._update_status()

    def _build_conditions(self):
        for w in self.cond_frame.winfo_children():
            w.destroy()
        self._group_frame(self.cond_frame, self.draft.when, top=True).pack(fill="x", anchor="w")

    def _group_frame(self, parent, group, top=False):
        px = self.app.px
        f = ttk.Frame(parent, padding=(0 if top else px(14), px(2), 0, px(4)))
        head = ttk.Frame(f)
        head.pack(fill="x", anchor="w")
        ttk.Label(head, text="Match" if top else "Group:").pack(side="left")
        mode = tk.StringVar(value=group_mode(group))
        cb = ttk.Combobox(head, textvariable=mode, values=MODE_LABELS, state="readonly", width=10)
        cb.pack(side="left", padx=px(6))

        def set_mode(e=None):
            for label, op, neg in GROUP_MODES:
                if label == mode.get():
                    group.op, group.negate = op, neg
            self._edited()
        cb.bind("<<ComboboxSelected>>", set_mode)
        ttk.Label(head, text="these conditions" if top else "").pack(side="left")
        if not top:
            ttk.Button(head, text="× Remove group", style="Small.TButton",
                       command=lambda: self._remove(parent_group_of(self.draft.when, group),
                                                    group)).pack(side="left", padx=px(8))
        for item in group.items:
            if isinstance(item, Group):
                self._group_frame(f, item).pack(fill="x", anchor="w")
            else:
                self._condition_row(f, group, item).pack(fill="x", anchor="w", pady=px(2))
        add = ttk.Frame(f)
        add.pack(anchor="w", pady=(px(4), 0))
        ttk.Button(add, text="+ Condition", style="Small.TButton",
                   command=lambda: self._add(group, Condition("tag"))).pack(side="left")
        if top:
            ttk.Button(add, text="+ Group", style="Small.TButton",
                       command=lambda: self._add(group, Group("or", [Condition("tag")]))).pack(
                side="left", padx=(px(4), 0))
        return f

    def _condition_row(self, parent, group, c):
        px = self.app.px
        row = ttk.Frame(parent)
        kind = tk.StringVar(value=dict(TYPES)[c.type])
        cb = ttk.Combobox(row, textvariable=kind, values=TYPE_LABELS, state="readonly", width=10)
        cb.pack(side="left")

        def set_type(e=None):
            c.type = {label: t for t, label in TYPES}[kind.get()]
            if c.type == "elevation" and c.op not in ELEV_OPS:   # 7.23
                c.op, c.value = "ge", elevation_value(c.value)
            elif c.type == "field" and c.op not in FIELD_OPS:
                c.op = "eq"
            self._edited()
            self._rebuild_soon()
        cb.bind("<<ComboboxSelected>>", set_type)
        tags = [p for _, p in self.tag_choices()]

        def tag_box(width=26):
            var = tk.StringVar(value=self.tag_label(c.tag, self.draft))
            box = ttk.Combobox(row, textvariable=var, values=tags, state="readonly", width=width)
            box.pack(side="left", padx=(px(4), 0))

            def pick(e=None):
                c.tag = self.tag_from_label(var.get())
                self._edited()
            box.bind("<<ComboboxSelected>>", pick)

        def has_box(words):
            var = tk.StringVar(value=words[1] if c.negate else words[0])
            box = ttk.Combobox(row, textvariable=var, values=words, state="readonly",
                               width=max(len(w) for w in words) + 1)
            box.pack(side="left", padx=(px(4), 0))

            def pick(e=None):
                c.negate = var.get() == words[1]
                self._edited()
            box.bind("<<ComboboxSelected>>", pick)

        if c.type == "tag":
            has_box(("has", "doesn't have"))
            tag_box()
        elif c.type == "neighbors":
            qvar = tk.StringVar(value=dict(QUANT_LABELS)[c.quant])
            qbox = ttk.Combobox(row, textvariable=qvar, values=[q[1] for q in QUANT_LABELS],
                                state="readonly", width=8)
            qbox.pack(side="left", padx=(px(4), 0))
            nvar = tk.IntVar(value=c.count)
            spin = ttk.Spinbox(row, from_=1, to=6, textvariable=nvar, width=3)

            def pick_quant(e=None):
                c.quant = {label: q for q, label in QUANT_LABELS}[qvar.get()]
                self._edited()
                self._rebuild_soon()

            def set_count(e=None):
                try:
                    c.count = max(1, min(6, int(nvar.get())))
                except (tk.TclError, ValueError):
                    return
                self._edited()
            qbox.bind("<<ComboboxSelected>>", pick_quant)
            spin.configure(command=set_count)
            spin.bind("<KeyRelease>", set_count)
            if c.quant == "atleast":
                spin.pack(side="left", padx=(px(4), 0))
            has_box(("have", "don't have"))
            tag_box(22)
        elif c.type == "elevation":
            self._elevation_widgets(row, c)
        else:
            self._field_widgets(row, c)
        ttk.Button(row, text="×", width=2, style="Small.TButton",
                   command=lambda: self._remove(group, c)).pack(side="left", padx=(px(6), 0))
        return row

    def _elevation_widgets(self, row, c):
        """is / is not / is at least / is at most a whole number, or is set (7.23)."""
        px = self.app.px
        ovar = tk.StringVar(value=ELEV_LABELS[c.op])
        obox = ttk.Combobox(row, textvariable=ovar, values=[ELEV_LABELS[o] for o in ELEV_OPS],
                            state="readonly", width=11)
        obox.pack(side="left", padx=(px(4), 0))

        def pick_op(e=None):
            c.op = {ELEV_LABELS[o]: o for o in ELEV_OPS}[ovar.get()]
            self._edited()
            self._rebuild_soon()
        obox.bind("<<ComboboxSelected>>", pick_op)
        if c.op == "set":
            return
        vvar = tk.StringVar(value="" if c.value is None else str(c.value))
        ttk.Entry(row, textvariable=vvar, width=6).pack(side="left", padx=(px(4), 0))
        note = ttk.Label(row, text="", style="Muted.TLabel")
        note.pack(side="left", padx=(px(4), 0))

        def typed(*a):
            c.value = elevation_value(vvar.get())
            bad = vvar.get().strip() and c.value is None
            note.configure(text="a whole number" if bad else "")
            self._edited(live=False)
        vvar.trace_add("write", typed)

    def _field_widgets(self, row, c):
        px = self.app.px
        fields = self.field_choices()   # never empty: the standard fields come first
        labels = [label for _, label in fields]
        by_label = {label: f for f, label in fields}
        current = next((label for f, label in fields if f.id == c.field), "")
        fdef = by_label.get(current)
        fvar = tk.StringVar(value=current)
        fbox = ttk.Combobox(row, textvariable=fvar, values=labels, state="readonly", width=20)
        fbox.pack(side="left", padx=(px(4), 0))

        def pick_field(e=None):
            f = by_label[fvar.get()]
            c.field = f.id
            if c.op not in OPS_FOR_TYPE.get(f.type, ()):
                c.op = OPS_FOR_TYPE.get(f.type, ("eq",))[0]
            self._edited()
            self._rebuild_soon()
        fbox.bind("<<ComboboxSelected>>", pick_field)
        if fdef is None:
            return
        ops = OPS_FOR_TYPE.get(fdef.type, ("eq",))
        ovar = tk.StringVar(value=OP_LABELS[c.op if c.op in ops else ops[0]])
        obox = ttk.Combobox(row, textvariable=ovar, values=[OP_LABELS[o] for o in ops],
                            state="readonly", width=13)
        obox.pack(side="left", padx=(px(4), 0))

        def pick_op(e=None):
            c.op = {OP_LABELS[o]: o for o in ops}[ovar.get()]
            self._edited()
            self._rebuild_soon()
        obox.bind("<<ComboboxSelected>>", pick_op)
        if c.op == "set":
            return
        if fdef.type in ("bool", "choice"):
            values = ["Yes", "No"] if fdef.type == "bool" else list(fdef.options)
            shown = format_field_value(fdef, c.value) if c.value is not None else ""
            vvar = tk.StringVar(value=shown)
            vbox = ttk.Combobox(row, textvariable=vvar, values=values, state="readonly", width=12)
            vbox.pack(side="left", padx=(px(4), 0))

            def pick_value(e=None):
                c.value = (vvar.get() == "Yes") if fdef.type == "bool" else vvar.get()
                self._edited()
            vbox.bind("<<ComboboxSelected>>", pick_value)
        else:
            vvar = tk.StringVar(value="" if c.value is None else str(c.value))
            ent = ttk.Entry(row, textvariable=vvar, width=12)
            ent.pack(side="left", padx=(px(4), 0))

            def typed(*a):
                c.value = vvar.get()
                self._edited(live=False)
            vvar.trace_add("write", typed)

    def _add(self, group, item):
        group.items.append(item)
        self._edited()
        self._build_conditions()

    def _remove(self, group, item):
        if group is not None and item in group.items:
            group.items.remove(item)
            self._edited()
            self._build_conditions()

    def _rebuild_soon(self):
        # Rebuild after the combobox's own event handling has finished.
        self.after_idle(self._build_conditions)

    # ------------------------------------------------------------ applying
    def _edited(self, live=True):
        """The builder changed the draft. Apply it now, or shortly after typing stops."""
        if self._building or self.draft is None:
            return
        d = self.draft
        d.enabled = self.on_var.get()
        if not self.advanced_var.get():   # in Advanced mode the text holds the rest
            d.name = self.name_var.get().strip() or "Rule"
            picked = self.tag_from_label(self.then_var.get())
            if picked is not None:
                d.add = picked
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
        if live:
            self._apply()
        else:
            self._job = self.after(LIVE_DELAY, self._apply)

    def _flush(self):
        """Apply a pending typed change before doing something else."""
        if self._text_job is not None:
            self.after_cancel(self._text_job)
            self._text_job = None
            self._check_text()
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None
            self._apply()

    def _apply(self):
        self._job = None
        d = self.draft
        if d is None or self.doc.rule(d.id) is None:
            return
        self._replace(d, f"Edit rule {d.name}")

    def _replace(self, rule, label):
        """Put a changed rule in the map (set_rules stores copies). The builder's widgets
        edit the draft itself, so it stays the same object; a change made elsewhere (the
        On column) reloads the builder."""
        rules = [rule if r.id == rule.id else r for r in self.doc.rules]
        self._doc(self.doc.set_rules, rules, label=label, merge_key=("rule", rule.id))
        if self.draft is not None and rule.id == self.draft.id and rule is not self.draft:
            self.draft = rule.copy()
            self._load()
        self.refresh()

    def on_doc_change(self):
        """Undo or redo changed the rules: show what the map has now."""
        if self._job is not None:
            return
        self.refresh()
        r = self.doc.rule(self.selected) if self.selected else None
        if r is None:
            if self.doc.rules:
                self.select(self.doc.rules[0].id)
            else:
                self.selected = self.draft = None
                self._show_editor(False)
        elif r != self.draft:
            self.draft = r.copy()
            self._load()

    def _update_status(self):
        doc = self.doc
        eng = doc.rule_engine
        parts = []
        r = doc.rule(self.selected) if self.selected else None
        if r is not None:
            if not r.enabled:
                parts.append("This rule is off.")
            elif r.add not in doc.tags:
                parts.append("Choose the tag this rule adds.")
            else:
                n = sum(1 for tags in doc.auto.values() if r.add in tags)
                parts.append(f"Adds “{doc.tags[r.add].name}” to {n} "
                             f"hex{'es' if n != 1 else ''} now.")
        parts.append(f"All rules checked {len(doc.grid_order):,} hexes in "
                     f"{eng.last_seconds * 1000:.0f} ms.")
        self.status.configure(text=" ".join(parts))
        warn = []
        for ids, flips in rule_cycles(doc.rules, doc.lineage, doc.tag_terrain):
            names = " and ".join(f"“{doc.rule(i).name}”" for i in ids)
            if len(ids) == 1:
                text = f"Rule {names} depends on its own tag"
            else:
                text = f"Rules {names} depend on each other in a loop"
            text += (": they can keep undoing each other, so checking stops after a few "
                     "passes." if flips else ". That's fine while they only add tags; they "
                     "spread until nothing changes.")
            warn.append(text)
        if eng.unstable:
            warn.append(f"{len(eng.unstable)} hexes never settled (rules kept changing them); "
                        "they were left as the last pass had them.")
        # A rule whose tags were deleted (warm and cold ocean went in 11.01) says which.
        for r in doc.rules:
            gone = [t for t in r.tags() if t and t not in doc.tags]
            if gone:
                names = ", ".join(f"“{r.tag_names.get(t) or t}”" for t in gone)
                warn.append(f"Rule “{r.name}” uses "
                            + (f"a tag that no longer exists: {names}." if len(gone) == 1
                               else f"tags that no longer exist: {names}."))
        self.warning.configure(text="\n".join(warn))

    # ------------------------------------------------------------ Advanced mode (7.14)
    def _set_advanced(self, on, note=""):
        """Show the rule as text (on) or in the builder."""
        self.advanced_var.set(on)
        if on:
            for w, _opts in self.builder_parts:
                w.pack_forget()
            self.name_label.pack_forget()
            self.name_entry.pack_forget()
            self.text_part.pack(fill="both", expand=True, pady=(self.app.px(10), 0),
                                before=self.status)
            if self.draft is not None:
                self._load()
        else:
            self.text_part.pack_forget()
            self.name_label.pack(side="left", before=self.on_check)
            self.name_entry.pack(side="left", padx=(self.app.px(8), self.app.px(12)),
                                 before=self.on_check)
            for w, opts in self.builder_parts:
                w.pack(before=self.status, **opts)
            if self.draft is not None:
                self._load()
        self.text_note.configure(text=note)

    def _toggle_advanced(self):
        if self.advanced_var.get():
            self._flush()
            self._set_advanced(True)
            return
        if self.draft is None:
            self._set_advanced(False)
            return
        # Back to the builder only once the text is right and the builder can show it.
        rule = self._check_text()
        if rule is None:
            self.advanced_var.set(True)
            self.text_note.configure(text="Fix the errors below first; then the builder can "
                                          "show the rule.")
        elif not fits_builder(rule):
            self.advanced_var.set(True)
            self.text_note.configure(text="This rule has groups inside groups, which the "
                                          "builder can't show: keep editing it here.")
        else:
            self._set_advanced(False)

    def _fill_text(self):
        self._filling = True
        self.text.delete("1.0", "end")
        self.text.insert("1.0", rule_to_text(self.draft, self.doc))
        self.text.edit_modified(False)
        self.text.edit_reset()
        self.text.tag_remove("error", "1.0", "end")
        self.text_errors.configure(text="")
        self._filling = False

    def _text_modified(self, e=None):
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if self._filling or self.draft is None:
            return
        if self._text_job is not None:
            self.after_cancel(self._text_job)
        self._text_job = self.after(LIVE_DELAY, self._check_text)

    def _check_text(self):
        """Read the text: show its errors by line, or put the rule on the map (as the
        builder does). Returns the rule read, or None. While there are errors the map
        keeps the last version that worked."""
        self._text_job = None
        if self.draft is None:
            return None
        rule, errors = parse_rule(self.text.get("1.0", "end-1c"), self.doc, base=self.draft)
        self.text.tag_remove("error", "1.0", "end")
        for line, _msg in errors:
            self.text.tag_add("error", f"{line}.0", f"{line}.end")
        self.text_errors.configure(text="\n".join(f"Line {n}: {m}" for n, m in errors))
        if rule is None:
            return None
        if rule != self.draft:
            self.draft = rule
            self._apply()
        return rule

    # ------------------------------------------------------------ committing (7.13)
    def _doc(self, fn, *args, **kw):
        """Make a change to the map as part of the window's pending step."""
        with self.doc.in_rule_session():
            return fn(*args, **kw)

    def _library_changed(self):
        return [r.to_dict() for r in self.library] != self._library_at_start

    def has_changes(self):
        self._flush()
        return self.doc.rule_session_pending() or self._library_changed()

    def _update_pending(self):
        self.pending_note.configure(
            text="Changes not committed yet: Apply, or Close to choose."
            if self.doc.rule_session_pending() or self._library_changed() else "")

    def _finish(self, keep):
        """Commit the pending changes (one undo step, the library saved) or drop them."""
        self.doc.end_rule_session(keep)
        if keep and self._library_changed():
            self.app.rule_library[:] = self.library
            self.app.save_rule_library()

    def apply(self):
        """Commit what is pending now and carry on editing (a new pending step)."""
        self._flush()
        self._finish(True)
        self.doc.start_rule_session()
        self.library = [r.copy() for r in self.app.rule_library]
        self._library_at_start = [r.to_dict() for r in self.library]
        self._applied = True
        self.refresh()

    def close(self):
        """Close, asking first whether to commit any changes. Returns False if the user
        chose Cancel (the window stays open)."""
        if self.has_changes():
            answer = messagebox.askyesnocancel(
                "Auto-tag rules", "Commit these changes?\n\nYes keeps them (one undo step). "
                "No puts the rules, the map and the rule library back as they were "
                + ("when you last pressed Apply." if self._applied else
                   "when this window opened."), parent=self)
            if answer is None:
                self.lift()
                return False
            self._finish(answer)
        else:
            self.doc.end_rule_session(False)
        self.app.rules_window = None
        self.destroy()
        return True

    def say_pending(self):
        """Undo and Redo wait while changes here are pending: say so where it is seen."""
        self.lift()
        self.warning.configure(text="Undo and Redo wait until these rule changes are "
                                    "committed: press Apply, or Close and choose.")


def parent_group_of(root, target):
    """The group that holds `target`, searching from `root`."""
    for item in root.items:
        if item is target:
            return root
        if isinstance(item, Group):
            got = parent_group_of(item, target)
            if got is not None:
                return got
    return None
