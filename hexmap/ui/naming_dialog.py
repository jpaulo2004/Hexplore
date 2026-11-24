"""Edit > Placeholder Names...: the template that names unnamed hexes from their tags.

The default template (for every map) is kept in user_data/settings.json; a map can
have its own, saved in the map. Paint mode only. The preview follows the template as
you type: the selected hex, then a few hexes that come out differently.

The live example (7.15) shows the selected hex drawn with its fill and icons, its tags
and its placeholder, following the selection on the map; and a test hex: tick tags in
its tree and see what such a hex would be called.
"""

import math
import tkinter as tk
from tkinter import ttk

from ..colors import CELL
from ..naming import Template
from ..photos import fill_color
from ..render import draw_icon
from .place import center_window
from .theme import FIELD, MUTED, PANEL
from .widgets import Description, checkbox_images, take_typing

SYNTAX = (
    "{category:N} is the hex's tag at depth N in that category (the category itself is 1). "
    "Alternatives are separated by |; the first one whose placeholders all have a tag is "
    "used. Write \\{ \\} \\| \\: or \\\\ for those characters as plain text, also inside a "
    "category name. One category per template."
)
SAMPLES = 5


class NamingDialog(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.doc = app.doc
        px = app.px
        self.title("Placeholder names")
        self.configure(bg=PANEL)
        self.transient(app.root)
        self.minsize(px(520), px(440))
        # Wide enough for long templates and the preview columns (about 900 pixels at
        # 100% scaling), but never wider than the screen.
        width = min(px(900), self.winfo_screenwidth() - px(40))
        wrap = width - px(40)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._job = None

        own = self.doc.naming
        current = own if own is not None else self.doc.global_naming
        self.scope_var = tk.StringVar(value="map" if own is not None else "all")
        self.text_var = tk.StringVar(value=current.get("template", ""))
        self.title_var = tk.BooleanVar(value=bool(current.get("title", True)))

        f = ttk.Frame(self, padding=px(14))
        f.pack(fill="both", expand=True)
        Description(f, app, "names.help", wrap=wrap,
                    text="Unnamed hexes are called by this template.",
                    more="A name you type always wins, and placeholders are never stored "
                         "as names.").pack(anchor="w", fill="x")

        row = ttk.Frame(f)
        row.pack(anchor="w", pady=(px(10), px(4)))
        ttk.Label(row, text="Use for").pack(side="left", padx=(0, px(10)))
        ttk.Radiobutton(row, text="All maps (the default)", value="all", variable=self.scope_var,
                        command=self._scope_changed).pack(side="left")
        ttk.Radiobutton(row, text="This map only", value="map", variable=self.scope_var,
                        command=self._scope_changed).pack(side="left", padx=(px(10), 0))

        ttk.Label(f, text="Template", style="Sub.TLabel").pack(anchor="w", pady=(px(8), px(3)))
        self.entry = ttk.Entry(f, textvariable=self.text_var, font=app.fonts.mono)
        self.entry.pack(fill="x")
        self.text_var.trace_add("write", lambda *a: self._schedule())
        Description(f, app, "names.syntax", text=SYNTAX, wrap=wrap).pack(
            anchor="w", fill="x", pady=(px(4), 0))
        caps = ttk.Frame(f)
        caps.pack(anchor="w", pady=(px(8), 0))
        ttk.Label(caps, text="Capitalization").pack(side="left", padx=(0, px(10)))
        ttk.Radiobutton(caps, text="Title Case", value=True, variable=self.title_var,
                        command=self._schedule).pack(side="left")
        ttk.Radiobutton(caps, text="As typed", value=False, variable=self.title_var,
                        command=self._schedule).pack(side="left", padx=(px(10), 0))
        self.error = ttk.Label(f, text="", style="Warn.TLabel", wraplength=wrap,
                               justify="left")
        self.error.pack(anchor="w", pady=(px(8), 0))
        self._build_example(f, wrap)

        ttk.Label(f, text="Preview", style="Sub.TLabel").pack(anchor="w", pady=(px(8), px(3)))
        self.preview = ttk.Treeview(f, columns=("hex", "tags", "name"), show="headings",
                                    height=SAMPLES + 1, selectmode="none")
        for col, text, share in (("hex", "Hex", 0.2), ("tags", "Tags", 0.45),
                                 ("name", "Placeholder", 0.35)):
            self.preview.heading(col, text=text, anchor="w")
            self.preview.column(col, width=int(wrap * share), anchor="w")
        self.preview.pack(fill="both", expand=True)

        foot = ttk.Frame(f)
        foot.pack(fill="x", pady=(px(12), 0))
        ttk.Button(foot, text="Cancel", command=self.close).pack(side="right")
        self.save_button = ttk.Button(foot, text="Save", style="Accent.TButton",
                                      command=self.save)
        self.save_button.pack(side="right", padx=(0, px(6)))
        self.bind("<Escape>", lambda e: self.close())
        self.bind("<Return>", lambda e: self.save())
        self.update_preview()
        self.update_idletasks()
        center_window(self, app.root, (width, max(self.winfo_reqheight(), px(440))))
        take_typing(self.entry)

    # ------------------------------------------------------------ live example (7.15)
    def _build_example(self, parent, wrap):
        px = self.app.px
        ttk.Label(parent, text="Live example", style="Sub.TLabel").pack(anchor="w",
                                                                    pady=(px(8), px(3)))
        box = ttk.Frame(parent)
        box.pack(fill="x")
        half = wrap // 2 - px(10)
        # The selected hex, as on the map.
        sel = ttk.Frame(box)
        sel.pack(side="left", fill="both", expand=True, padx=(0, px(10)))
        ttk.Label(sel, text="The selected hex", style="Muted.TLabel").pack(anchor="w")
        row = ttk.Frame(sel)
        row.pack(fill="x", pady=(px(4), 0))
        self.hex_size = px(96)
        self.hex_canvas = tk.Canvas(row, width=self.hex_size, height=self.hex_size, bg=PANEL,
                                    highlightthickness=0)
        self.hex_canvas.pack(side="left", anchor="n")
        words = ttk.Frame(row)
        words.pack(side="left", fill="both", expand=True, padx=(px(10), 0))
        self.sel_name = ttk.Label(words, text="", font=self.app.fonts.big, wraplength=half -
                                  self.hex_size - px(20), justify="left")
        self.sel_name.pack(anchor="w")
        self.sel_tags = ttk.Label(words, text="", style="Muted.TLabel",
                                  wraplength=half - self.hex_size - px(20), justify="left")
        self.sel_tags.pack(anchor="w", pady=(px(4), 0))
        # A test hex: whatever tags are ticked here.
        test = ttk.Frame(box)
        test.pack(side="left", fill="both", expand=True)
        ttk.Label(test, text="A test hex: tick its tags", style="Muted.TLabel").pack(anchor="w")
        tf = ttk.Frame(test)
        tf.pack(fill="x", pady=(px(4), 0))
        self.test_tree = ttk.Treeview(tf, show="tree", style="Check.Treeview", height=5,
                                      selectmode="none")
        sb = ttk.Scrollbar(tf, orient="vertical", command=self.test_tree.yview)
        self.test_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.test_tree.pack(side="left", fill="x", expand=True)
        self.test_tree.bind("<Button-1>", self._on_test_click)
        self._checks = checkbox_images(px)
        self.test_tags = []
        doc = self.doc
        for tid in doc.walk():
            self.test_tree.insert(doc.tags[tid].parent or "", "end", iid=tid,
                                  text=" " + doc.tags[tid].name, image=self._checks["off"])
        self.test_name = ttk.Label(test, text="", font=self.app.fonts.big, wraplength=half,
                                   justify="left")
        self.test_name.pack(anchor="w", pady=(px(4), 0))

    def _on_test_click(self, e):
        tree = self.test_tree
        iid = tree.identify_row(e.y)
        if not iid or "indicator" in tree.identify_element(e.x, e.y):
            return None   # the arrow opens and closes as usual
        if iid in self.test_tags:
            self.test_tags.remove(iid)
        else:
            self.test_tags.append(iid)
        tree.item(iid, image=self._checks["on" if iid in self.test_tags else "off"])
        self.update_example()
        return "break"

    def update_example(self, tpl=None):
        """Draw the selected hex and name both hexes under the template being edited."""
        if tpl is None:
            tpl = self.template()
        problem = self.problems(tpl)
        doc = self.doc
        c, s = self.hex_canvas, self.hex_size
        c.delete("all")
        h = self.app.selection.anchor
        if h not in doc.view_set:
            self.sel_name.configure(text="No hex selected", foreground=MUTED)
            self.sel_tags.configure(text="Select a hex on the map to see it here.")
        else:
            cx = cy = s / 2.0
            r = s * 0.46
            pointy = doc.pointy
            pts = []
            for i in range(6):
                a = math.radians(60 * i - (30 if pointy else 0))
                pts += [cx + r * math.cos(a), cy + r * math.sin(a)]
            fill = self.app.renderer.display_colors(h)[0] if h in doc.view_set else CELL
            c.create_polygon(pts, fill=fill_color(fill) or fill or CELL, outline=FIELD, width=2)
            family = self.app.fonts.ui.actual("family")
            for icon, _src in doc.shown_icons(h):
                draw_icon(c, icon, cx, cy, r, pointy, fill, family, ())
            name, named = doc.hex_title(h)
            if named:
                self.sel_name.configure(text=f"{name}  (typed name)", foreground="")
            elif problem:
                self.sel_name.configure(text="Fix the template first.", foreground=MUTED)
            else:
                self.sel_name.configure(text=doc.resolve_template(tpl, h)[0], foreground="")
            tags = ", ".join(doc.tags[t].name for t in doc.all_tags(h) if t in doc.tags)
            self.sel_tags.configure(text=f"Hex ({h[0]}, {h[1]}): " + (tags or "no tags"))
        if problem:
            self.test_name.configure(text="Fix the template first.", foreground=MUTED)
        else:
            self.test_name.configure(text=doc.resolve_template(tpl, None,
                                                               tags=list(self.test_tags))[0],
                                     foreground="")

    # ------------------------------------------------------------ preview
    def _scope_changed(self):
        """Switching to the other scope shows that scope's template to edit."""
        doc = self.doc
        if self.scope_var.get() == "all":
            src = doc.global_naming
        else:
            src = doc.naming if doc.naming is not None else doc.global_naming
        self.text_var.set(src.get("template", ""))
        self.title_var.set(bool(src.get("title", True)))
        self._schedule()

    def _schedule(self):
        if self._job is not None:
            self.after_cancel(self._job)
        self._job = self.after(120, self.update_preview)

    def template(self):
        return Template(self.text_var.get(), self.title_var.get())

    def problems(self, tpl):
        """What is wrong with the template, for the user ("" when nothing)."""
        if tpl.error:
            return tpl.error
        unknown = tpl.unknown(self.doc.find_category)
        if unknown:
            names = ", ".join(f"“{c}”" for c in unknown)
            return (f"No top-level tag is called {names}. A category is a top-level tag "
                    "(like biome), matched without regard to capitals.")
        return ""

    def samples(self, tpl):
        """The selected hex, then hexes whose placeholders differ from each other."""
        doc = self.doc
        out = []
        sel = self.app.selection
        if sel.anchor in doc.view_set:
            out.append(sel.anchor)
        seen = {doc.resolve_template(tpl, h)[0] for h in out}
        for h in doc.view_order:
            if len(out) > SAMPLES:
                break
            if not doc.all_tags(h):
                continue
            name = doc.resolve_template(tpl, h)[0]
            if name not in seen:
                seen.add(name)
                out.append(h)
        blank = next((h for h in doc.view_order if not doc.all_tags(h)), None)
        if blank is not None and len(out) <= SAMPLES and blank not in out:
            out.append(blank)
        return out

    def update_preview(self):
        self._job = None
        tpl = self.template()
        problem = self.problems(tpl)
        self.error.configure(text=problem)
        self.save_button.state(["disabled"] if problem else ["!disabled"])
        tree = self.preview
        tree.delete(*tree.get_children())
        self.update_example(tpl)
        if problem:
            return
        doc = self.doc
        for h in self.samples(tpl):
            tags = ", ".join(doc.tags[t].name for t in doc.all_tags(h) if t in doc.tags)
            who = "Selected " if h == self.app.selection.anchor else ""
            name, named = doc.hex_title(h)
            text = doc.resolve_template(tpl, h)[0]
            if named:
                text = f"{name}  (typed name; placeholder {text})"
            tree.insert("", "end", values=(f"{who}{h[0]}, {h[1]}", tags or "no tags", text))

    # ------------------------------------------------------------ saving
    def save(self):
        tpl = self.template()
        if self.problems(tpl):
            return
        value = {"template": tpl.text, "title": tpl.title}
        app, doc = self.app, self.doc
        if self.scope_var.get() == "all":
            app.set_default_naming(value)
            if doc.naming is not None:
                doc.set_naming(None, label="Use the default placeholder names")
        else:
            doc.set_naming(value)
        self.close()

    def close(self):
        if self._job is not None:
            self.after_cancel(self._job)
        self.app.naming_dialog = None
        self.destroy()
