"""View > Theme > Edit Themes... (10.15): the themes manager and the theme editor.

`ThemesWindow` lists the themes, the twelve built in (read-only) then yours, with Use,
New..., Duplicate, Rename..., Edit... and Delete; editing a built-in theme offers an
editable copy first ("<name> (copy)", as 8.08 does for palettes). Yours are kept in
user_data/themes.json for every map (maps don't carry themes); they are settings, so no
undo steps.

`ThemeEditor` edits one theme: its name, the five main colors (Background, Panels, Text,
Accent, Borders) from which every other role is worked out (themes.work_out), an
Advanced fold listing every role, each with Choose... and, for the worked-out ones, a
box that puts it back to worked out, and a live preview: a small sketch of the app in
the theme, drawn again as the colors change. It warns, without stopping OK, when text
would be hard to read (themes.Theme.readability). OK saves the theme and uses it.
"""

import tkinter as tk
import uuid
from tkinter import colorchooser, ttk

from ..colors import CELL, HOVER, SELECT, normalize_color
from ..hexmath import corner_offsets
from ..themes import MAIN_ROLES, ROLE_KEYS, ROLE_NAMES, ROLES, Theme
from .dialogs import Dialog, StringDialog
from .place import center_window, screen_area
from .tips import tip
from .widgets import Chevron, Description, make_listbox
from . import theme

PREVIEW_W, PREVIEW_H = 340, 230   # design pixels
# What the preview paints on its hexes (paint isn't the theme's: it stays the same).
PREVIEW_PAINT = ("#4caf50", "#7cb342", "#2e7d32", "#8d6e63", "#4fc3f7")
ROLE_TIPS = {k: what for k, _name, what in ROLES}


def new_theme_id():
    return "t_" + uuid.uuid4().hex[:12]


def unique_name(app, name):
    """`name`, or "name 2", "name 3"..., so no two themes share a name."""
    taken = {t.name for t in app.all_themes()}
    base, n, out = name, 2, name
    while out in taken:
        out, n = f"{base} {n}", n + 1
    return out


class ThemeEditor(Dialog):
    """Edit a theme (one of the user's, or a new one): result is the Theme on OK."""

    def __init__(self, app, t, title="Edit theme"):
        super().__init__(app.root, title, app.px)
        self.app = app
        self.theme_id = t.id
        self.given = dict(t.given)
        for k in MAIN_ROLES:   # the five main colors are always given
            self.given.setdefault(k, t.colors()[k])
        px = app.px
        b = self.body
        Description(b, app, "theme_editor", "Pick the five main colors; every other color is "
                    "worked out from them.", wrap=px(560),
                    more="Advanced lists every color the window uses, to set any of them "
                         "yourself; untick Worked out to keep your own. Your paint, tags, "
                         "routes and icons keep their colors in every theme.").pack(
            anchor="w", pady=(0, px(8)))
        cols = ttk.Frame(b)
        cols.pack(fill="both", expand=True)
        left = ttk.Frame(cols)
        left.pack(side="left", fill="y", anchor="n")
        right = ttk.Frame(cols)
        right.pack(side="left", fill="both", expand=True, padx=(px(18), 0), anchor="n")

        ttk.Label(left, text="Name").pack(anchor="w")
        self.name_var = tk.StringVar(value=t.name)
        self.name_entry = ttk.Entry(left, textvariable=self.name_var, width=28)
        self.name_entry.pack(anchor="w", fill="x", pady=(px(3), px(10)))
        tip(self.name_entry, "The theme's name in View > Theme")
        self.main_head = ttk.Label(left, text="Main colors", style="Sub.TLabel")
        self.main_head.pack(anchor="w")
        self.rows = {}   # role -> (chip canvas, value label, worked-out var or None)
        self.main = ttk.Frame(left)
        self.main.pack(anchor="w", fill="x", pady=(px(3), px(8)))
        for i, k in enumerate(MAIN_ROLES):
            self._row(self.main, i, k, worked=False)

        # Advanced: every role, folded at first (a fold like Scales' Advanced, 7.22).
        self.adv_open = False
        self.adv_bar = ttk.Frame(left, cursor="hand2")
        self.adv_bar.pack(anchor="w", fill="x")
        self.adv_chevron = Chevron(self.adv_bar, px, 10, "right")
        self.adv_chevron.pack(side="left", padx=(0, px(3)))
        self.adv_head = ttk.Label(self.adv_bar, text="Advanced", style="Sub.TLabel",
                                  cursor="hand2")
        self.adv_head.pack(side="left")
        for w in (self.adv_bar, self.adv_chevron, self.adv_head):
            w.bind("<Button-1>", lambda e: self.toggle_advanced())
        tip(self.adv_head, "Every color the window uses, to set any of them yourself")
        self.adv = ttk.Frame(left)
        for i, k in enumerate(ROLE_KEYS):
            self._row(self.adv, i, k, worked=k not in MAIN_ROLES, key=("adv", k))

        ttk.Label(right, text="Preview", style="Sub.TLabel").pack(anchor="w")
        self.preview = tk.Canvas(right, width=px(PREVIEW_W), height=px(PREVIEW_H),
                                 highlightthickness=1, highlightbackground=theme.BORDER, bd=0)
        self.preview.pack(anchor="w", pady=(px(3), px(6)))
        tip(self.preview, "The app in this theme: a toolbar, a panel, the map and the hover "
                          "window")
        self.warning = ttk.Label(right, text="", style="Warn.TLabel", wraplength=px(PREVIEW_W),
                                 justify="left")
        self.warning.pack(anchor="w")
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.initial_focus = self.name_entry
        self.refresh()

    # ------------------------------------------------------------ rows
    def _row(self, parent, i, role, worked, key=None):
        px = self.app.px
        s = px(18)
        chip = tk.Canvas(parent, width=s, height=s, highlightthickness=1,
                         highlightbackground=theme.BORDER, bd=0, cursor="hand2")
        chip.grid(row=i, column=0, padx=(0, px(6)), pady=px(2))
        ttk.Label(parent, text=ROLE_NAMES[role]).grid(row=i, column=1, sticky="w")
        value = ttk.Label(parent, text="", style="Muted.TLabel", width=8)
        value.grid(row=i, column=2, sticky="w", padx=(px(8), px(6)))
        choose = ttk.Button(parent, text="Choose...", style="Small.TButton", takefocus=0,
                            command=lambda r=role: self.choose(r))
        choose.grid(row=i, column=3, sticky="w")
        chip.bind("<Button-1>", lambda e, r=role: self.choose(r))
        what = ROLE_TIPS[role]
        tip(chip, f"{ROLE_NAMES[role]}: {what}. Click to choose it")
        tip(choose, f"Choose the color for: {what}")
        var = None
        if worked:
            var = tk.BooleanVar(value=role not in self.given)
            box = ttk.Checkbutton(parent, text="Worked out", variable=var, takefocus=0,
                                  command=lambda r=role, v=var: self.set_worked_out(r, v.get()))
            box.grid(row=i, column=4, sticky="w", padx=(px(8), 0))
            tip(box, "Ticked: worked out from the main colors. Untick to keep your own")
        self.rows[key or role] = (chip, value, var)

    def toggle_advanced(self):
        """Open or close Advanced. Open, it lists the five main colors too, so their own
        rows step aside (the window stays short enough for a small screen), and the
        window moves up if it would now reach past the screen's bottom."""
        px = self.app.px
        self.adv_open = not self.adv_open
        if self.adv_open:
            self.main_head.pack_forget()
            self.main.pack_forget()
            self.adv.pack(anchor="w", fill="x", after=self.adv_bar, pady=px(4))
        else:
            self.adv.pack_forget()
            self.main_head.pack(anchor="w", before=self.adv_bar)
            self.main.pack(anchor="w", fill="x", pady=(px(3), px(8)), before=self.adv_bar)
        self.adv_chevron.set("down" if self.adv_open else "right")
        if self.winfo_viewable():
            self.update_idletasks()
            ax, ay, aw, ah = screen_area(self.app.root)
            x, y = self.winfo_x(), self.winfo_y()
            w, h = self.winfo_reqwidth(), self.winfo_reqheight()
            nx = max(ax, min(x, ax + aw - w))
            ny = max(ay, min(y, ay + ah - h - px(40)))   # room for the title bar
            if (nx, ny) != (x, y):
                self.geometry(f"+{nx}+{ny}")

    # ------------------------------------------------------------ colors
    def colors(self):
        return Theme(self.theme_id, self.name_var.get(), self.given).colors()

    def choose(self, role):
        got = colorchooser.askcolor(color=self.colors()[role], parent=self,
                                    title=ROLE_NAMES[role])
        color = normalize_color(str(got[1])) if got and got[1] else None
        if color:
            self.set_color(role, color)

    def set_color(self, role, color):
        """Give `role` its own color (the main colors are always given)."""
        self.given[role] = color
        self.refresh()

    def set_worked_out(self, role, on):
        if role in MAIN_ROLES:
            return
        if on:
            self.given.pop(role, None)
        else:
            self.given[role] = self.colors()[role]
        self.refresh()

    def refresh(self):
        c = self.colors()
        for key, (chip, value, var) in self.rows.items():
            role = key[1] if isinstance(key, tuple) else key
            chip.configure(bg=c[role])
            value.configure(text=c[role])
            if var is not None:
                var.set(role not in self.given)
        self.warning.configure(text=self.readability_text(c))
        self.draw_preview(c)

    def readability_text(self, c=None):
        """A line per text that is hard to read in the theme, or "" (a warning: OK still
        saves it)."""
        t = Theme(self.theme_id, "", self.given)
        lines = []
        for fg, bg, ratio, need in t.readability():
            lines.append(f"{ROLE_NAMES[fg]} on {ROLE_NAMES[bg].lower()} is hard to read: "
                         f"{ratio:.1f}:1 (at least {need:g}:1 reads easily).")
        return "\n".join(lines)

    # ------------------------------------------------------------ preview
    def draw_preview(self, c):
        """A small sketch of the app in colors `c`: the toolbar with a picked tool, a
        panel with a section header, a ticked box, a text box and a button, the map
        with a few hexes and a selected one, and the hover window."""
        cv, px = self.preview, self.app.px
        cv.delete("all")
        w, h = px(PREVIEW_W), px(PREVIEW_H)
        small = self.app.fonts.small
        cv.configure(bg=c["background"])
        # The toolbar: a picked tool, two others.
        tb = px(28)
        cv.create_rectangle(0, 0, w, tb, fill=c["toolbar"], outline="", tags=("toolbar",))
        cv.create_line(0, tb, w, tb, fill=c["borders"])
        x = px(6)
        for i, name in enumerate(("Select", "Swatches", "Routes")):
            tw = px(58)
            fill, fg = ((c["accent"], c["on_accent"]) if i == 0 else (c["buttons"], c["text"]))
            cv.create_rectangle(x, px(5), x + tw, tb - px(5), fill=fill, outline="",
                                tags=("tool-picked",) if i == 0 else ("tool",))
            cv.create_text(x + tw / 2, tb / 2, text=name, fill=fg, font=small,
                           tags=("tool-text",))
            x += tw + px(4)
        # The panel at the left.
        pw = px(118)
        cv.create_rectangle(0, tb + 1, pw, h, fill=c["panels"], outline="", tags=("panel",))
        cv.create_line(pw, tb + 1, pw, h, fill=c["borders"])
        y = tb + px(12)
        cv.create_text(px(8), y, text="▾ LAYERS", anchor="w", fill=c["muted"],
                       font=self.app.fonts.header, tags=("header",))
        y += px(20)
        b = px(12)
        cv.create_rectangle(px(8), y - b / 2, px(8) + b, y + b / 2, fill=c["accent"],
                            outline=c["borders"], tags=("tick-box",))
        cv.create_line(px(10), y, px(13), y + px(3), px(18), y - px(3), fill=c["on_accent"],
                       width=2, tags=("tick",))
        cv.create_text(px(26), y, text="Hex borders", anchor="w", fill=c["text"], font=small,
                       tags=("text",))
        y += px(20)
        cv.create_rectangle(px(8), y - px(9), pw - px(8), y + px(9), fill=c["fields"],
                            outline=c["borders"], tags=("field",))
        cv.create_text(px(13), y, text="Marsh", anchor="w", fill=c["text"], font=small)
        y += px(26)
        cv.create_rectangle(px(8), y - px(10), px(70), y + px(10), fill=c["buttons"],
                            outline=c["borders"], tags=("button",))
        cv.create_text(px(39), y, text="Rename...", fill=c["text"], font=small)
        y += px(22)
        cv.create_text(px(8), y, text="A muted hint.", anchor="w", fill=c["muted"], font=small)
        y += px(16)
        cv.create_text(px(8), y, text="Disabled", anchor="w", fill=c["disabled"], font=small)
        # The map: a few hexes on its background, one selected.
        cv.create_rectangle(pw + 1, tb + 1, w, h, fill=c["map"], outline="", tags=("map",))
        size = px(15)
        corners = corner_offsets(size, True)
        sx, sy = pw + px(28), tb + px(26)
        k = 0
        for row in range(5):
            for col in range(7):
                cx = sx + col * size * 1.732 + (size * 0.866 if row % 2 else 0)
                cy = sy + row * size * 1.5
                fill = PREVIEW_PAINT[k % len(PREVIEW_PAINT)] if (row + col) % 3 == 0 else CELL
                k += 1
                cv.create_polygon([v for dx, dy in corners for v in (cx + dx, cy + dy)],
                                  fill=fill, outline=c["map"], width=2, tags=("hex",))
                if (row, col) == (2, 3):
                    cv.create_polygon([v for dx, dy in corners for v in (cx + dx, cy + dy)],
                                      fill="", outline=SELECT, width=2, tags=("selected",))
                if (row, col) == (1, 5):
                    cv.create_polygon([v for dx, dy in corners for v in (cx + dx, cy + dy)],
                                      fill="", outline=HOVER, width=1.5)
        # The hover window, floating over the map.
        hx, hy, hw, hh = w - px(124), h - px(64), px(116), px(56)
        cv.create_rectangle(hx, hy, hx + hw, hy + hh, fill=c["panels"], outline=c["borders"],
                            tags=("hover",))
        cv.create_rectangle(hx + 1, hy + 1, hx + hw, hy + px(14), fill=c["buttons"], outline="")
        cv.create_text(hx + px(6), hy + px(8), text="HOVER", anchor="w", fill=c["muted"],
                       font=self.app.fonts.header)
        cv.create_text(hx + px(6), hy + px(26), text="The Marsh", anchor="w",
                       fill=c["text"], font=self.app.fonts.bold)
        cv.create_text(hx + px(6), hy + px(43), text="Portal: Caves", anchor="w",
                       fill=c["accent"], font=small)

    # ------------------------------------------------------------ OK
    def ok(self):
        name = self.name_var.get().strip() or "My theme"
        self.result = Theme(self.theme_id, name, self.given)
        self.close()


class ThemesWindow(tk.Toplevel):
    """Edit Themes...: the themes, built in then yours, and what can be done to them."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        px = app.px
        self.title("Themes")
        self.configure(bg=theme.PANEL)
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        self._ids = []
        outer = ttk.Frame(self, padding=(px(16), px(14)))
        outer.pack(fill="both", expand=True)
        Description(outer, app, "themes_window", "The window's colors: twelve themes built in, "
                    "then yours.", wrap=px(420),
                    more="Yours are kept for every map. Built-in themes can't change: "
                         "Duplicate makes a copy, and Edit... on one offers a copy. A theme "
                         "colors everything but your paint.").pack(anchor="w",
                                                                   pady=(0, px(8)))
        self.list = make_listbox(outer, app.fonts, height=16, width=40, selectmode="browse")
        self.list.pack(fill="both", expand=True)
        self.list.bind("<<ListboxSelect>>", lambda e: self._sync())
        self.list.bind("<Double-1>", lambda e: self.use())
        tip(self.list, "Double-click a theme to use it")
        row = ttk.Frame(outer)
        row.pack(fill="x", pady=(px(8), 0))
        self.buttons = {}
        for i, (text, cmd, hint) in enumerate((
                ("Use", self.use, "Use the chosen theme"),
                ("New...", self.new, "Make a theme of your own, from the one in use"),
                ("Duplicate", self.duplicate, "Make an editable copy of the chosen theme"),
                ("Rename...", self.rename, "Rename the chosen theme"),
                ("Edit...", self.edit, "Edit the chosen theme's colors (a built-in one offers "
                                       "a copy)"),
                ("Delete", self.delete, "Delete the chosen theme"))):
            b = ttk.Button(row, text=text, style="Small.TButton", takefocus=0, command=cmd)
            b.grid(row=i // 3, column=i % 3, sticky="ew", padx=(0, px(4)), pady=(0, px(4)))
            tip(b, hint)
            self.buttons[text] = b
        ttk.Button(outer, text="Close", command=self.close).pack(anchor="e", pady=(px(6), 0))
        self.refresh(select=theme.current.id)
        center_window(self, app.root)

    # ------------------------------------------------------------ the list
    def refresh(self, select=None):
        lb = self.list
        keep = select or self.selected_id()
        lb.delete(0, "end")
        self._ids = []
        for t in self.app.all_themes():
            mark = "▸ " if t.id == theme.current.id else "   "
            lb.insert("end", mark + t.name + ("  (built-in)" if t.builtin else ""))
            if t.builtin:
                lb.itemconfigure("end", foreground=theme.MUTED)
            self._ids.append(t.id)
        if keep in self._ids:
            i = self._ids.index(keep)
            lb.selection_set(i)
            lb.see(i)
        self._sync()

    def selected_id(self):
        sel = self.list.curselection()
        return self._ids[sel[0]] if sel else None

    def selected(self):
        return self.app.theme_by_id(self.selected_id())

    def _sync(self):
        t = self.selected()
        own = t is not None and not t.builtin
        for name in ("Rename...", "Delete"):
            self.buttons[name].state(["!disabled"] if own else ["disabled"])
        for name in ("Use", "Duplicate", "Edit..."):
            self.buttons[name].state(["!disabled"] if t is not None else ["disabled"])

    # ------------------------------------------------------------ actions
    def use(self):
        t = self.selected()
        if t is not None:
            self.app.set_theme(t.id)
            self.refresh(select=t.id)

    def new(self):
        """A new theme from the one in use's main colors, in the editor."""
        current = theme.current.colors()
        t = Theme(new_theme_id(), unique_name(self.app, "My theme"),
                  {k: current[k] for k in MAIN_ROLES})
        self._edit_and_keep(t, "New theme")

    def duplicate(self):
        t = self.selected()
        if t is None:
            return
        copy = t.copy(new_theme_id(), unique_name(self.app, f"{t.name} (copy)"))
        copy.given = dict(t.colors()) if t.builtin else dict(t.given)
        self.app.add_user_theme(copy)
        self.refresh(select=copy.id)

    def rename(self):
        t = self.selected()
        if t is None or t.builtin:
            return
        name = StringDialog(self, self.app.px, "Rename theme", "Theme name:", t.name).show()
        if name is not None and name.strip():
            renamed = Theme(t.id, name.strip(), t.given)
            self.app.replace_user_theme(renamed)
            if theme.current.id == t.id:
                theme.use(renamed)   # the same colors: nothing to draw again
            self.refresh(select=t.id)

    def edit(self):
        """Edit the chosen theme; a built-in one offers an editable copy first (8.08)."""
        t = self.selected()
        if t is None:
            return
        if t.builtin:
            name = unique_name(self.app, f"{t.name} (copy)")
            if not self.app.confirm(
                    "theme_copy", "Built-in theme",
                    f"“{t.name}” is built in, so it can't change. Make an editable copy, "
                    f"“{name}”, and edit it?", "Make a copy"):
                return
            t = Theme(new_theme_id(), name, t.colors())
        self._edit_and_keep(t, "Edit theme")

    def _edit_and_keep(self, t, title):
        """Open the editor on `t`; on OK keep it among yours and use it."""
        got = ThemeEditor(self.app, t, title).show()
        if got is None:
            return
        if self.app.theme_by_id(got.id) is None:
            self.app.add_user_theme(got)
        else:
            self.app.replace_user_theme(got)
        self.app.set_theme(got.id)
        if self.winfo_exists():
            self.refresh(select=got.id)

    def delete(self):
        t = self.selected()
        if t is None or t.builtin:
            return
        if not self.app.confirm("delete_theme", "Delete theme",
                                f"Delete “{t.name}”? It can't be undone.", "Delete"):
            return
        self.app.delete_user_theme(t.id)
        self.refresh()

    def close(self):
        self.app.themes_window = None
        self.destroy()

