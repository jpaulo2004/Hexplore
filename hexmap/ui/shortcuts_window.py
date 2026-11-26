"""Edit > Shortcuts...: every main-window shortcut, grouped, with Set, Add, Clear and
Reset. Changes apply at once (menus, tooltips and Help follow) and are kept in
settings.json, not in maps."""

import tkinter as tk
from tkinter import messagebox, ttk

from ..shortcuts import (COMMANDS, GROUPS, LABELS, LAYOUT_NAMES, LAYOUTS, RESERVED, TOOL_OF,
                         display, event_spec, is_valid_spec)
from .place import center_window
from .widgets import Description, Tooltip
from . import theme

# The layout switch's tooltips (9.02).
LAYOUT_TIPS = {
    "orthodox": "Orthodox: the keys under the left hand, for the mouse in the right hand",
    "southpaw": "Southpaw: every key at its mirror place on the right of the keyboard, "
                "for the mouse in the left hand",
}


class KeyCapture(tk.Toplevel):
    """A small modal window that waits for one key press. Esc cancels."""

    def __init__(self, parent, app, title, prompt):
        super().__init__(parent)
        self.app = app
        self.result = None
        self.title(title)
        self.configure(bg=theme.PANEL)
        self.transient(parent)
        self.resizable(False, False)
        px = app.px
        f = ttk.Frame(self, padding=px(16))
        f.pack(fill="both", expand=True)
        ttk.Label(f, text=prompt, style="Title.TLabel").pack(anchor="w")
        ttk.Label(f, text="Press the new key or key combination. Esc cancels.",
                  style="Muted.TLabel").pack(anchor="w", pady=(px(4), px(10)))
        ttk.Button(f, text="Cancel", command=self.destroy, takefocus=0).pack(anchor="e")
        # Bind on the window and stop the event, so Tab and the app's own keys don't act.
        self.bind("<Key>", self._on_key)
        center_window(self, app.root)
        self.focus_force()
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _on_key(self, e):
        if e.keysym == "Escape":
            self.destroy()
            return "break"
        spec = event_spec(e.keysym, e.state, self.app.platform, e.char)
        if spec is not None and is_valid_spec(spec):
            self.result = spec
            self.destroy()
        return "break"


def ask_key(parent, app, title, prompt):
    win = KeyCapture(parent, app, title, prompt)
    parent.wait_window(win)
    return win.result


def ask_conflict(parent, app, key, other, can_swap, old_key):
    """Ask what to do when a key is taken: "swap", "move" or None (cancel)."""
    answer = {"value": None}
    win = tk.Toplevel(parent)
    win.title("Key in use")
    win.configure(bg=theme.PANEL)
    win.transient(parent)
    win.resizable(False, False)
    px = app.px
    f = ttk.Frame(win, padding=px(16))
    f.pack(fill="both", expand=True)
    mac = app.is_mac
    text = f"{display(key, mac)} is already used by “{LABELS[other]}”."
    ttk.Label(f, text=text, style="Title.TLabel").pack(anchor="w")
    if can_swap:
        detail = (f"Swap gives “{LABELS[other]}” {display(old_key, mac)} instead. "
                  f"Move takes the key away from it.")
    else:
        detail = f"Move takes the key away from “{LABELS[other]}”."
    ttk.Label(f, text=detail, style="Muted.TLabel", wraplength=px(360)).pack(
        anchor="w", pady=(px(4), px(12)))
    row = ttk.Frame(f)
    row.pack(anchor="e")

    def done(value):
        answer["value"] = value
        win.destroy()
    ttk.Button(row, text="Cancel", command=lambda: done(None)).pack(side="right")
    ttk.Button(row, text="Move", command=lambda: done("move")).pack(side="right", padx=px(6))
    if can_swap:
        ttk.Button(row, text="Swap", style="Accent.TButton",
                   command=lambda: done("swap")).pack(side="right")
    win.bind("<Escape>", lambda e: done(None))
    center_window(win, app.root)
    try:
        win.grab_set()
    except tk.TclError:
        pass
    parent.wait_window(win)
    return answer["value"]


class ShortcutsWindow(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        self.shortcuts = app.shortcuts
        px = app.px
        self.title("Shortcuts")
        self.configure(bg=theme.PANEL)
        self.transient(app.root)
        self.minsize(px(480), px(360))
        self.protocol("WM_DELETE_WINDOW", self.close)

        outer = ttk.Frame(self, padding=px(12))
        outer.pack(fill="both", expand=True)
        # Layout: Orthodox / Southpaw (9.02). It swaps every default at once; keys you
        # set yourself stay as you set them.
        top = ttk.Frame(outer)
        top.pack(fill="x", pady=(0, px(8)))
        ttk.Label(top, text="Layout:").pack(side="left", padx=(0, px(8)))
        self.layout_var = tk.StringVar(value=self.shortcuts.layout)
        self.layout_buttons = {}
        for layout in LAYOUTS:
            b = ttk.Radiobutton(top, text=LAYOUT_NAMES[layout], value=layout,
                                variable=self.layout_var, command=self._on_layout)
            b.pack(side="left", padx=(0, px(10)))
            Tooltip(b, LAYOUT_TIPS[layout], wrap=px(320))
            self.layout_buttons[layout] = b
        Description(outer, app, "shortcuts.help", wrap=px(580),
                    text="Select a command, then Set a new key or Add another one.",
                    more="Set replaces the first key. A tool's own commands work only while "
                         "that tool is active, and come first then.").pack(
            anchor="w", fill="x", pady=(0, px(8)))

        body = ttk.Frame(outer)
        body.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(body, columns=("key", "also"), selectmode="browse")
        self.tree.heading("#0", text="Command")
        self.tree.heading("key", text="Shortcut")
        self.tree.heading("also", text="Also")
        self.tree.column("#0", width=px(260))
        self.tree.column("key", width=px(130))
        self.tree.column("also", width=px(170))
        bar = ttk.Scrollbar(body, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        for group in GROUPS:
            self.tree.insert("", "end", iid=f"group:{group}", text=group, open=True)
        for cid, label, group, _ in COMMANDS:
            self.tree.insert(f"group:{group}", "end", iid=cid, text=label)
        self.tree.bind("<<TreeviewSelect>>", lambda e: self._update_buttons())
        self.tree.bind("<Double-1>", lambda e: self.set_key())

        buttons = ttk.Frame(outer)
        buttons.pack(fill="x", pady=(px(8), 0))
        self.b_set = ttk.Button(buttons, text="Set...", command=self.set_key)
        self.b_add = ttk.Button(buttons, text="Add...", command=self.add_key)
        self.b_clear = ttk.Button(buttons, text="Clear", command=self.clear_key)
        self.b_reset = ttk.Button(buttons, text="Reset", command=self.reset_key)
        for b in (self.b_set, self.b_add, self.b_clear, self.b_reset):
            b.pack(side="left", padx=(0, px(6)))
        self.message = ttk.Label(outer, text="", style="Muted.TLabel", wraplength=px(580))
        self.message.pack(anchor="w", pady=(px(8), 0))
        if RESERVED:
            reserved = ", ".join(sorted({display(k) for k in RESERVED}))
            ttk.Label(outer, text=f"Kept free for commands still to come: {reserved}.",
                      style="Muted.TLabel", wraplength=px(580)).pack(anchor="w", pady=(px(4), 0))

        foot = ttk.Frame(outer)
        foot.pack(fill="x", pady=(px(10), 0))
        ttk.Button(foot, text="Close", command=self.close).pack(side="right")
        ttk.Button(foot, text="Reset all to defaults", command=self.reset_all).pack(side="left")

        self.shortcuts.listeners.append(self.refresh)
        self.bind("<Escape>", lambda e: self.close())
        self.refresh()
        first = COMMANDS[0][0]
        self.tree.selection_set(first)
        self.tree.focus(first)
        center_window(self, app.root, (px(620), px(600)))

    # ------------------------------------------------------------ display
    def refresh(self):
        mac = self.app.is_mac
        self.layout_var.set(self.shortcuts.layout)
        for cid in LABELS:
            keys = self.shortcuts.keys(cid)
            self.tree.set(cid, "key", display(keys[0], mac) if keys else "")
            self.tree.set(cid, "also", ", ".join(display(k, mac) for k in keys[1:]))
        self._update_buttons()

    def selected(self):
        sel = self.tree.selection()
        return sel[0] if sel and sel[0] in LABELS else None

    def _update_buttons(self):
        cid = self.selected()
        on = ["!disabled"] if cid else ["disabled"]
        for b in (self.b_set, self.b_add, self.b_reset):
            b.state(on)
        self.b_clear.state(on if cid and self.shortcuts.keys(cid) else ["disabled"])

    def say(self, text):
        self.message.configure(text=text)

    # ------------------------------------------------------------ actions
    def _on_layout(self):
        layout = self.layout_var.get()
        if layout == self.shortcuts.layout:
            return
        self.shortcuts.set_layout(layout)
        own = " Keys you set yourself stay as they are." if not self.shortcuts.is_default() else ""
        self.say(f"The {LAYOUT_NAMES[layout]} layout: every default key changed.{own}")

    def set_key(self):
        self._assign(replace=True)

    def add_key(self):
        self._assign(replace=False)

    def _assign(self, replace):
        cid = self.selected()
        if cid is None:
            return
        verb = "Set" if replace else "Add"
        spec = ask_key(self, self.app, f"{verb} shortcut", LABELS[cid])
        if spec is None:
            return
        mac = self.app.is_mac
        scope = TOOL_OF.get(cid)
        if spec in RESERVED and self.shortcuts.owner(spec, scope) is None:
            if not messagebox.askyesno(
                    "Reserved key",
                    f"{display(spec, mac)} is kept free for “{RESERVED[spec]}” in a "
                    "later version. Use it anyway?", parent=self):
                return
        other = self.shortcuts.owner(spec, scope)
        swap = False
        if other is not None and other != cid:
            mine = self.shortcuts.keys(cid)
            old = mine[0] if replace and mine else None
            can_swap = old is not None and old not in self.shortcuts.keys(other)
            choice = ask_conflict(self, self.app, spec, other, can_swap, old)
            if choice is None:
                return
            swap = choice == "swap"
        self.shortcuts.assign(cid, spec, replace=replace, swap=swap)
        if other is not None and other != cid:
            gave = self.shortcuts.keys(other)
            self.say(f"{display(spec, mac)} now runs “{LABELS[cid]}”. "
                     f"“{LABELS[other]}”: "
                     f"{', '.join(display(k, mac) for k in gave) or 'no key'}.")
        else:
            self.say(f"{display(spec, mac)} now runs “{LABELS[cid]}”.")

    def clear_key(self):
        cid = self.selected()
        if cid is not None:
            self.shortcuts.clear(cid)
            self.say(f"“{LABELS[cid]}” has no key now. Reset brings its default back.")

    def reset_key(self):
        cid = self.selected()
        if cid is None:
            return
        losers = self.shortcuts.reset(cid)
        if losers:
            self.say("Default restored. It took its keys back from: "
                     + ", ".join(f"“{LABELS[c]}”" for c in losers) + ".")
        else:
            self.say(f"“{LABELS[cid]}” is back to its default.")

    def reset_all(self):
        if self.shortcuts.is_default():
            self.say("All shortcuts are already the defaults.")
            return
        if messagebox.askyesno("Reset all shortcuts", "Put every shortcut back to its default?",
                               parent=self):
            self.shortcuts.reset_all()
            self.say("All shortcuts are back to their defaults.")

    def close(self):
        if self.refresh in self.shortcuts.listeners:
            self.shortcuts.listeners.remove(self.refresh)
        self.app.shortcuts_window = None
        self.destroy()
