"""The Scales section of the left panel (10.11; part of Layers until then): the map's
Scales, biggest hexes first, with Rename..., Size..., Add larger, Add smaller, Remove
largest and Remove smallest, a note on Alt+click, and a small Advanced fold (7.22).

Click a Scale to see it. Changing the Scales changes the map (Paint only, like the tag
library); showing another Scale doesn't.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from ..hexmath import MAX_ACROSS
from ..model import EDIT_LEVELS, TagError
from ..sheets import DEFAULT_ACROSS, FIT_ONE, FIT_SHARED, FITS
from .dialogs import ScaleDialog, StringDialog
from .tips import tip
from .widgets import Chevron, Description
from . import theme

# Names suggested for new Scales, biggest first (7.20): a larger Scale gets the next
# name up from the top one, a smaller the next down from the smallest.
SCALE_NAMES = ("World", "Continent", "Kingdom", "Region", "Local", "Town", "Street",
               "Building", "Room")


class ScalesPanel:
    def __init__(self, parent, app):
        self.app = app
        self.doc = app.doc
        px = app.px
        self.scale_tree = ttk.Treeview(parent, show="tree", height=3, selectmode="browse")
        self.scale_tree.tag_configure("shown", foreground=theme.ACCENT, font=app.fonts.bold)
        self.scale_tree.pack(fill="x")
        self.scale_tree.bind("<<TreeviewSelect>>", self._on_pick_scale)
        tip(self.scale_tree, "The Scales, biggest first: click one to see it")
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
        # closed; its header says just "Advanced" (10.11).
        self.adv_bar = ttk.Frame(parent, cursor="hand2")
        self.adv_bar.pack(anchor="w", pady=(px(8), 0))
        self.adv_chevron = Chevron(self.adv_bar, px, 10, "right")
        self.adv_chevron.pack(side="left", padx=(0, px(3)))
        self.adv_head = ttk.Label(self.adv_bar, text="", style="Sub.TLabel", cursor="hand2")
        self.adv_head.pack(side="left")
        for w in (self.adv_bar, self.adv_chevron, self.adv_head):
            w.bind("<Button-1>", lambda e: self.toggle_advanced())
        tip(self.adv_head, "Options few will need: click to fold or unfold them")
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
        # Just "Advanced", with "Show the big hexes around" on or off (10.11: the user,
        # "we're just trying to declutter here").
        self.adv_chevron.set("down" if self.adv_open else "right")
        self.adv_head.configure(text="Advanced")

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

    # ------------------------------------------------------------ the list
    def refresh(self):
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
                self.refresh()

    def _picked_scale(self):
        sel = self.scale_tree.selection()
        return int(sel[0]) if sel else self.doc.sheet.scale

    def rename_scale(self):
        if not self._allowed():
            return
        k = self._picked_scale()
        name = StringDialog(self.scale_tree, self.app.px, "Rename scale", "New name:",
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
                                "is set in the Grid section.", parent=self.scale_tree)
            return
        name, above, sc = doc.scale_name(k), doc.scale_name(k - 1), doc.scale_of(k)
        got = ScaleDialog(self.scale_tree, self.app.px, "Scale size and fit",
                          f"How {name} hexes sit in {above} hexes:", None, sc.across,
                          f"How many {name} hexes fit across one {above} hex (2 to "
                          f"{MAX_ACROSS}).", sc.fit).show()
        if got is None:
            return
        try:
            doc.set_across(k, got[1], got[2])
        except TagError as exc:
            messagebox.showinfo("Scale size", str(exc), parent=self.scale_tree)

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
        got = ScaleDialog(self.scale_tree, self.app.px, "New scale", prompt,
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
                                "stays.", parent=self.scale_tree)
            return
        n = sum(len(cells) for (lid, s), cells in doc.layers.items() if s == k)
        if n and not messagebox.askyesno(
                "Remove scale", f"Remove the {doc.scale_name(k)} Scale and its {n} "
                f"hex{'es' if n != 1 else ''} on every Level? You can undo this.",
                parent=self.scale_tree):
            return
        try:
            doc.remove_scale(end)
        except TagError as exc:
            messagebox.showinfo("Remove scale", str(exc), parent=self.scale_tree)

    def _allowed(self):
        if not self.doc.allows(EDIT_LEVELS):
            self.app.explain_blocked(EDIT_LEVELS)
            return False
        return True
