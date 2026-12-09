"""Modal dialogs: unsaved changes, Pillow install, tag and field editors, and link
markers (the Link dialog is link_dialog.py)."""

import math
import tkinter as tk
from tkinter import colorchooser, messagebox, ttk

from .. import deps
from ..model import (FIELD_ALL, FIELD_NO, FIELD_SOME, FIELD_TYPE_LABELS, FIELD_TYPES,
                     LINK_BOTH, MARKER_SHAPES, PATH_SEP, SCOPE_LIBRARY, SCOPE_MAP, FieldDef,
                     format_number, new_id, normalize_color, parse_number)
from ..colors import CELL
from ..hexmath import MAX_ACROSS
from ..sheets import FIT_ONE, FIT_SHARED, FITS, odd_across
from ..icon_palettes import default_tag_icon
from ..icons import SHAPES
from ..movement import TRAVEL, tag_movement
from ..photos import MODES, PhotoFill, fill_color
from ..render import draw_icon, marker_icon
from .place import center_window, screen_area
from .theme import PALETTE
from .tag_checklist import TagPicker
from .tips import tip
from .widgets import (Description, Section, TreeTooltip, first_text_box, is_text_box,
                      make_text, swatch_image, take_typing)
from . import theme

TOP_LEVEL = "(top level)"


class Dialog(tk.Toplevel):
    """A modal dialog centered on the main window's screen (8.04). Subclasses fill
    `self.body` and set `self.result` before calling `self.close()`."""

    def __init__(self, parent, title, px):
        super().__init__(parent)
        self.withdraw()
        self.px = px
        self.result = None
        self.title(title)
        self.configure(bg=theme.PANEL)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.body = ttk.Frame(self, padding=(px(18), px(16), px(18), px(8)))
        self.body.pack(fill="both", expand=True)
        self.buttons = ttk.Frame(self, padding=(px(18), px(8), px(18), px(16)))
        self.buttons.pack(fill="x")
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())
        # What gets the keyboard when the dialog shows (9.08): set by a dialog that
        # wants something else than its first text box (a button, a dropdown).
        self.initial_focus = None

    def add_button(self, text, command, default=False):
        b = ttk.Button(self.buttons, text=text, command=command,
                       style="Accent.TButton" if default else "TButton")
        b.pack(side="right", padx=(self.px(8), 0))
        return b

    def show(self):
        """Center on the main window's screen, wait until closed and return the result."""
        center_window(self, self._root())
        self.lift()
        previous = self.grab_current()  # a dialog that opened this one
        try:
            self.grab_set()
        except tk.TclError:  # another window holds the grab; stay non-modal
            pass
        # Its first text box (or the one it names) takes the typing at once (9.08).
        box = self.initial_focus or first_text_box(self.body)
        if box is not None and is_text_box(box):
            take_typing(box)
        elif box is not None:
            box.focus_force()
        else:
            self.focus_set()
        self.wait_window()
        if previous is not None:
            try:
                previous.grab_set()
            except tk.TclError:
                pass
        return self.result

    def close(self):
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

    def cancel(self):
        self.result = None
        self.close()


# ---------------------------------------------------------------------------
# Save / Don't Save / Cancel
# ---------------------------------------------------------------------------
class SaveChangesDialog(Dialog):
    def __init__(self, parent, px, name):
        super().__init__(parent, "Unsaved changes", px)
        ttk.Label(self.body, text=f"Save changes to {name}?", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.body, text="Your changes will be lost if you don't save them.",
                  style="Muted.TLabel").pack(anchor="w", pady=(px(6), 0))
        self.add_button("Cancel", self.cancel)
        self.add_button("Don't Save", lambda: self._done("discard"))
        save = self.add_button("Save", lambda: self._done("save"), default=True)
        self.initial_focus = save
        self.bind("<Return>", lambda e: self._done("save"))

    def _done(self, result):
        self.result = result
        self.close()


def ask_save_changes(parent, px, name):
    """Returns "save", "discard" or None (cancel)."""
    return SaveChangesDialog(parent, px, name).show()


class RemoveFieldDialog(Dialog):
    """Removing a field the map gave other hexes too (11.08): from every hex it was
    given to, or from these hexes only."""

    def __init__(self, parent, px, name, count):
        super().__init__(parent, "Remove hex field", px)
        ttk.Label(self.body, text=f"Remove \u201c{name}\u201d from every hex it was given to?",
                  style="Title.TLabel").pack(anchor="w")
        self.add_button("Cancel", self.cancel)
        only = self.add_button("Only this hex" if count == 1 else "Only these hexes",
                               lambda: self._done("these"))
        tip(only, "Take it off the hex picked only: it stays off it" if count == 1 else
            "Take it off the hexes picked only: it stays off them")
        every = self.add_button("Every hex", lambda: self._done("every"), default=True)
        tip(every, "Take the field off every hex, with every value given to it")
        self.initial_focus = every

    def _done(self, result):
        self.result = result
        self.close()


def ask_remove_field(parent, px, name, count=1):
    """Returns "every", "these" or None (cancel)."""
    return RemoveFieldDialog(parent, px, name, count).show()


# ---------------------------------------------------------------------------
# Pillow install
# ---------------------------------------------------------------------------
class PillowInstallDialog(tk.Toplevel):
    """Shows progress while pip runs in a background thread. The dialog polls the
    job with after(), so tkinter is only ever touched from the main thread."""

    POLL_MS = 120

    def __init__(self, parent, px, on_success):
        super().__init__(parent)
        self.withdraw()
        self.on_success = on_success
        self.job = deps.InstallJob()
        self.title("Installing Pillow")
        self.configure(bg=theme.PANEL)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        body = ttk.Frame(self, padding=(px(18), px(16)))
        body.pack(fill="both", expand=True)
        ttk.Label(body, text="Installing Pillow with pip...", style="Title.TLabel").pack(anchor="w")
        ttk.Label(body, text="You can keep working while this runs.",
                  style="Muted.TLabel").pack(anchor="w", pady=(px(4), px(10)))
        self.bar = ttk.Progressbar(body, mode="indeterminate", length=px(380))
        self.bar.pack(fill="x")
        self.line = ttk.Label(body, text="Starting...", style="Hint.TLabel", width=58)
        self.line.pack(anchor="w", pady=(px(8), px(12)))
        self.cancel_btn = ttk.Button(body, text="Cancel", command=self.cancel)
        self.cancel_btn.pack(anchor="e")
        self.protocol("WM_DELETE_WINDOW", self.cancel)

    def start(self):
        center_window(self, self._root())
        self.bar.start(12)
        self.job.start()
        self.after(self.POLL_MS, self._poll)

    def _poll(self):
        if not self.winfo_exists():
            return
        last = self.job.last_line()
        if last:
            self.line.configure(text=last if len(last) <= 70 else last[:67] + "...")
        if not self.job.done:
            self.after(self.POLL_MS, self._poll)
            return
        self.bar.stop()
        parent = self.master
        self.destroy()
        if self.job.cancelled:
            return
        if self.job.succeeded:
            deps.refresh_import_paths()
            if deps.pillow_available():
                self.on_success()
                return
            summary = "pip finished, but Pillow still can't be imported."
        else:
            summary = self.job.summary()
        messagebox.showerror(
            "Pillow install failed",
            f"{summary}\n\nYou can install it yourself from a terminal with:\n\n"
            f"    {deps.manual_command()}\n\nThen restart the app.",
            parent=parent)

    def cancel(self):
        self.job.cancel()
        self.line.configure(text="Cancelling...")


# ---------------------------------------------------------------------------
# Simple prompts
# ---------------------------------------------------------------------------
class StringDialog(Dialog):
    def __init__(self, parent, px, title, prompt, initial=""):
        super().__init__(parent, title, px)
        ttk.Label(self.body, text=prompt).pack(anchor="w", pady=(0, px(6)))
        self.var = tk.StringVar(value=initial)
        e = ttk.Entry(self.body, textvariable=self.var, width=36)
        e.pack(fill="x")
        self.initial_focus = e
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda ev: self.ok())

    def ok(self):
        self.result = self.var.get()
        self.close()


class ConfirmDialog(Dialog):
    """A question before something big, with a "Don't ask again" box (8.04). The
    result is (True, don't ask again) for `yes`, None for Cancel."""

    def __init__(self, parent, px, title, text, yes):
        super().__init__(parent, title, px)
        ttk.Label(self.body, text=text, wraplength=px(380), justify="left").pack(anchor="w")
        self.skip_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.body, text="Don't ask again", variable=self.skip_var).pack(
            anchor="w", pady=(px(14), 0))
        self.add_button("Cancel", self.cancel)
        self.yes_button = self.add_button(yes, self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())

    def ok(self):
        self.result = (True, self.skip_var.get())
        self.close()


class NoticeDialog(Dialog):
    """A warning that lets you carry on (10.03), with "Don't ask again" (8.04): OK, or
    `alt` for something to do about it. The result is ("ok" or "alt", don't ask again);
    closing the window is OK."""

    def __init__(self, parent, px, title, text, alt):
        super().__init__(parent, title, px)
        ttk.Label(self.body, text=text, wraplength=px(380), justify="left").pack(anchor="w")
        self.skip_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.body, text="Don't ask again", variable=self.skip_var).pack(
            anchor="w", pady=(px(14), 0))
        self.add_button(alt, lambda: self._answer("alt"))
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())

    def _answer(self, what):
        self.result = (what, self.skip_var.get())
        self.close()

    def ok(self):
        self._answer("ok")

    def cancel(self):
        self._answer("ok")


class ChoiceDialog(Dialog):
    def __init__(self, parent, px, title, prompt, choices, initial):
        super().__init__(parent, title, px)
        ttk.Label(self.body, text=prompt).pack(anchor="w", pady=(0, px(6)))
        self.var = tk.StringVar(value=initial)
        cb = ttk.Combobox(self.body, textvariable=self.var, values=choices, state="readonly",
                          width=42)
        cb.pack(fill="x")
        self.initial_focus = cb
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda ev: self.ok())

    def ok(self):
        self.result = self.var.get()
        self.close()


class ScaleDialog(Dialog):
    """A Scale's name, size and fit (7.20, 7.21): how many of the smaller Scale's
    hexes fit across one of the bigger's, and how they sit in it. With name None
    there is no name box (changing an existing Scale's size and fit). The result is
    (name, across, fit)."""

    FIT_TEXT = {
        FIT_ONE: "One owner: each small hex is in one big hex",
        FIT_SHARED: "Shared rows: big hexes share their edge rows and are turned 30 "
                    "degrees (odd sizes only)",
    }

    def __init__(self, parent, px, title, prompt, name, across, size_prompt, fit=FIT_ONE):
        super().__init__(parent, title, px)
        g = self.body
        ttk.Label(g, text=prompt).grid(row=0, column=0, columnspan=2, sticky="w",
                                       pady=(0, px(6)))
        self.name_var = tk.StringVar(value=name or "")
        self.asks_name = name is not None
        e = None
        if self.asks_name:
            ttk.Label(g, text="Name").grid(row=1, column=0, sticky="w", padx=(0, px(10)),
                                           pady=px(3))
            e = ttk.Entry(g, textvariable=self.name_var, width=28)
            e.grid(row=1, column=1, sticky="w", pady=px(3))
        ttk.Label(g, text="Size").grid(row=2, column=0, sticky="w", padx=(0, px(10)),
                                       pady=px(3))
        self.across_var = tk.StringVar(value=str(across))
        self.spin = ttk.Spinbox(g, from_=2, to=MAX_ACROSS, textvariable=self.across_var,
                                width=6)
        self.spin.grid(row=2, column=1, sticky="w", pady=px(3))
        Description(g, None, "scale.size", text=size_prompt, wrap=px(320)).grid(
            row=3, column=0, columnspan=2, sticky="w")
        ttk.Label(g, text="Fit").grid(row=4, column=0, sticky="nw", padx=(0, px(10)),
                                      pady=(px(8), 0))
        self.fit_var = tk.StringVar(value=fit)
        box = ttk.Frame(g)
        box.grid(row=4, column=1, sticky="w", pady=(px(8), 0))
        for f in FITS:
            ttk.Radiobutton(box, text=self.FIT_TEXT[f], value=f, variable=self.fit_var,
                            command=self._fit_changed).pack(anchor="w")
        self.error = ttk.Label(g, text="", style="Warn.TLabel", wraplength=px(320),
                               justify="left")
        self.error.grid(row=5, column=0, columnspan=2, sticky="w", pady=(px(4), 0))
        self._fit_changed()
        self.initial_focus = e or self.spin
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda ev: self.ok())

    def _fit_changed(self):
        """Shared rows step through the odd sizes; an even one becomes the next odd."""
        if self.fit_var.get() == FIT_SHARED:
            self.spin.configure(from_=3, increment=2)
            try:
                self.across_var.set(str(odd_across(int(self.across_var.get()))))
            except ValueError:
                pass
        else:
            self.spin.configure(from_=2, increment=1)

    def ok(self):
        name = self.name_var.get().strip()
        fit = self.fit_var.get()
        try:
            across = int(self.across_var.get().strip())
        except ValueError:
            across = 0
        if self.asks_name and not name:
            self.error.configure(text="Give the Scale a name.")
        elif not 2 <= across <= MAX_ACROSS:
            self.error.configure(text=f"The size is a whole number from 2 to {MAX_ACROSS}.")
        elif fit == FIT_SHARED and odd_across(across) != across:
            self.error.configure(text="With shared rows a big hex has one small hex in the "
                                      "middle, so its size is odd: 3, 5, 7...")
        else:
            self.result = (name or None, across, fit)
            self.close()


# The marker window's words live in tool_words (13.06: the new screen's window too).
from ..tool_words import MARKER_WORDS  # noqa: E402


class MarkerDialog(Dialog):
    """Choose a link marker (7.18): a shape from the starter icon shapes and a color.
    For the default marker of new links (`random` not None) there is also "Random
    hues". The result is {"shape", "color"} (plus "random")."""

    def __init__(self, parent, app, title, shape, color, way=LINK_BOTH, random=None,
                 note=""):
        px = app.px
        super().__init__(parent, title, px)
        self.color = color
        self.way = way
        g = self.body
        labels = dict(SHAPES)
        self.shapes = list(MARKER_SHAPES)
        ttk.Label(g, text=MARKER_WORDS["shape"]).grid(row=0, column=0, sticky="w", padx=(0, px(10)),
                                        pady=px(3))
        self.shape_cb = ttk.Combobox(g, values=[labels[k] for k in self.shapes],
                                     state="readonly", width=16)
        self.shape_cb.current(self.shapes.index(shape) if shape in self.shapes else 0)
        self.shape_cb.grid(row=0, column=1, sticky="w", pady=px(3))
        self.shape_cb.bind("<<ComboboxSelected>>", lambda e: self._draw())
        ttk.Label(g, text=MARKER_WORDS["color"]).grid(row=1, column=0, sticky="w",
                                                      padx=(0, px(10)), pady=px(3))
        row = ttk.Frame(g)
        row.grid(row=1, column=1, sticky="w", pady=px(3))
        ttk.Button(row, text=MARKER_WORDS["choose"], style="Small.TButton",
                   command=self._choose).pack(side="left")
        self.code = ttk.Label(row, text="")
        self.code.pack(side="left", padx=(px(8), 0))
        s = px(56)
        self.preview = tk.Canvas(g, width=s, height=s, bg=theme.PANEL, highlightthickness=0)
        self.preview.grid(row=0, column=2, rowspan=2, padx=(px(14), 0))
        self.random_var = None
        if random is not None:
            self.random_var = tk.BooleanVar(value=bool(random))
            ttk.Checkbutton(g, text=MARKER_WORDS["random"],
                            variable=self.random_var, command=self._draw).grid(
                row=2, column=0, columnspan=3, sticky="w", pady=(px(6), 0))
        if note:
            Description(g, None, "marker.note", text=note, wrap=px(300)).grid(
                row=3, column=0, columnspan=3, sticky="w", pady=(px(6), 0))
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())
        self._draw()

    def _shape(self):
        return self.shapes[max(0, self.shape_cb.current())]

    def _choose(self):
        got = colorchooser.askcolor(color=self.color, parent=self, title=MARKER_WORDS["chooser"])
        if got and got[1]:
            self.color = normalize_color(str(got[1])) or self.color
            self._draw()

    def _draw(self):
        c = self.preview
        c.delete("all")
        s = int(c.cget("width"))
        angles = [math.radians(60 * i - 30) for i in range(6)]
        c.create_polygon([v for a in angles for v in (s / 2 + s * 0.46 * math.cos(a),
                                                      s / 2 + s * 0.46 * math.sin(a))],
                         fill=CELL, outline="")
        random = self.random_var is not None and self.random_var.get()
        self.code.configure(text=MARKER_WORDS["newHue"] if random else self.color)
        icon = marker_icon(self._shape(), self.color, self.way, scale=1.2)
        draw_icon(c, icon, s / 2, s / 2, s * 0.46, True, CELL, "TkDefaultFont", ())

    def ok(self):
        self.result = {"shape": self._shape(), "color": self.color}
        if self.random_var is not None:
            self.result["random"] = bool(self.random_var.get())
        self.close()


# ---------------------------------------------------------------------------
# Field editor
# ---------------------------------------------------------------------------
class FieldDialog(Dialog):
    """Edit one field definition: name, type and (for pick-from-a-list) options."""

    def __init__(self, parent, px, fonts, fdef=None, title="Field"):
        super().__init__(parent, title, px)
        self.fdef = fdef
        g = self.body
        g.columnconfigure(1, weight=1)
        ttk.Label(g, text="Name").grid(row=0, column=0, sticky="w", padx=(0, px(10)), pady=px(3))
        self.name_var = tk.StringVar(value=fdef.name if fdef else "")
        name = ttk.Entry(g, textvariable=self.name_var, width=30)
        name.grid(row=0, column=1, sticky="ew", pady=px(3))
        ttk.Label(g, text="Type").grid(row=1, column=0, sticky="w", padx=(0, px(10)), pady=px(3))
        labels = [FIELD_TYPE_LABELS[t] for t in FIELD_TYPES]
        self.type_var = tk.StringVar(value=FIELD_TYPE_LABELS[fdef.type if fdef else "text"])
        cb = ttk.Combobox(g, textvariable=self.type_var, values=labels, state="readonly", width=18)
        cb.grid(row=1, column=1, sticky="w", pady=px(3))
        cb.bind("<<ComboboxSelected>>", lambda e: self._sync())
        self.opt_label = ttk.Label(g, text="Options\n(one per line)")
        self.opt_text = make_text(g, fonts, width=30, height=5)
        if fdef and fdef.options:
            self.opt_text.insert("1.0", "\n".join(fdef.options))
        self.error = ttk.Label(g, text="", style="Warn.TLabel")
        self.error.grid(row=3, column=0, columnspan=2, sticky="w", pady=(px(4), 0))
        self.add_button("Cancel", self.cancel)
        self.add_button("OK", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok() if e.widget is not self.opt_text else None)
        self._sync()
        self.initial_focus = name

    def _type(self):
        return {v: k for k, v in FIELD_TYPE_LABELS.items()}[self.type_var.get()]

    def _sync(self):
        if self._type() == "choice":
            self.opt_label.grid(row=2, column=0, sticky="nw", padx=(0, self.px(10)), pady=self.px(3))
            self.opt_text.grid(row=2, column=1, sticky="ew", pady=self.px(3))
        else:
            self.opt_label.grid_remove()
            self.opt_text.grid_remove()

    def field(self):
        """The field as filled in, or None (with the error shown)."""
        name = self.name_var.get().strip()
        if not name:
            self.error.configure(text="A field needs a name.")
            return None
        ftype = self._type()
        options = []
        if ftype == "choice":
            for line in self.opt_text.get("1.0", "end").splitlines():
                line = line.strip()
                if line and line not in options:
                    options.append(line)
            if not options:
                self.error.configure(text="Add at least one option to pick from.")
                return None
        fid = self.fdef.id if self.fdef else new_id("f")
        extra = self.fdef.extra if self.fdef else None
        return FieldDef(fid, name, ftype, options, extra)

    def ok(self):
        f = self.field()
        if f is not None:
            self.result = f
            self.close()


class HexFieldDialog(FieldDialog):
    """The New hex field window (11.09): Name and Type, then "Apply to other hexes?"
    with No, All and Some; with All or Some the line names how many other hexes that
    reaches now and This Level / Each Level shows under it; Some shows the tags to tick.
    No explanatory lines. Given a field rule (Hex details' Edit...), it is the Edit hex
    field window for it, without No. The result is (field, reach, tags, level), level
    None for each Level."""

    def __init__(self, parent, app, origins, rule=None):
        super().__init__(parent, app.px, app.fonts, rule.field if rule else None,
                         title="Edit hex field" if rule else "New hex field")
        px = self.px
        self.app, self.doc, self.rule = app, app.doc, rule
        self.origins = list(origins)
        self._reach = None   # the FieldReach, made when first needed
        g = self.body
        self.apply_label = ttk.Label(g, text="Apply to other hexes?")
        self.apply_label.grid(row=3, column=0, columnspan=2, sticky="w", pady=(px(10), px(2)))
        self.reach_var = tk.StringVar(value=rule.reach if rule else FIELD_NO)
        reach_row = ttk.Frame(g)
        reach_row.grid(row=4, column=0, columnspan=2, sticky="w")
        self.reach_buttons = {}
        for value, text, hint in (
                (FIELD_NO, "No", "This hex only" if len(self.origins) == 1
                 else "These hexes only"),
                (FIELD_ALL, "All", "Every painted hex, now and later: not blank hexes, Air "
                                   "or Void"),
                (FIELD_SOME, "Some", "Every hex with one of the tags ticked (or a tag "
                                     "under one), now and later")):
            if rule and value == FIELD_NO:
                continue   # a field given to other hexes stays one (remove it instead)
            b = ttk.Radiobutton(reach_row, text=text, value=value, variable=self.reach_var,
                                command=self._sync_reach)
            b.pack(side="left", padx=(0, px(12)))
            tip(b, hint)
            self.reach_buttons[value] = b
        level = rule.level if rule else None
        self.level_var = tk.StringVar(value="this" if level is not None else "each")
        self.level_row = ttk.Frame(g)
        here = self.doc.level(level) if level is not None else self.doc.level(
            self.doc.sheet.level)
        for value, text, hint in (("this", "This Level", "Only hexes on "
                                   + (here.name if here else "this Level")),
                                  ("each", "Each Level", "Hexes on every Level")):
            b = ttk.Radiobutton(self.level_row, text=text, value=value,
                                variable=self.level_var, command=self._sync_count)
            b.pack(side="left", padx=(0, px(12)))
            tip(b, hint)
        self._level_id = here.id if here else self.doc.sheet.level
        self.picker = TagPicker(g, app, rule.tags if rule else (), height=8,
                                on_change=lambda tags: self._sync_count(), note=False)
        self.error.grid(row=7, column=0, columnspan=2, sticky="w", pady=(px(4), 0))
        self._sync_reach()

    def _reach_now(self):
        if self._reach is None:
            self._reach = self.doc.field_reach(self.origins)
        return self._reach

    def _level(self):
        return self._level_id if self.level_var.get() == "this" else None

    def _sync_reach(self):
        """Show what the reach chosen asks for, then the count."""
        reach, px = self.reach_var.get(), self.px
        if reach == FIELD_NO:
            self.level_row.grid_remove()
        else:
            self.level_row.grid(row=5, column=0, columnspan=2, sticky="w", pady=(px(4), 0))
        if reach == FIELD_SOME:
            self.picker.grid(row=6, column=0, columnspan=2, sticky="nsew", pady=(px(6), 0))
        else:
            self.picker.grid_remove()
        self._sync_count()
        self._keep_on_screen()

    def count(self):
        """How many other hexes the choices reach now (0 with No)."""
        reach = self.reach_var.get()
        if reach == FIELD_NO:
            return 0
        return self._reach_now().count(reach, self.picker.value(), self._level())

    def _sync_count(self):
        if self.reach_var.get() == FIELD_NO:
            text = "Apply to other hexes?"
        else:
            n = self.count()
            text = f"Apply to {n} other {'hex' if n == 1 else 'hexes'}?"
        self.apply_label.configure(text=text)

    def _keep_on_screen(self):
        """It grows to fit the checklist: moved up if that would take it off the screen."""
        if not self.winfo_viewable():
            return
        self.update_idletasks()
        ax, ay, aw, ah = screen_area(self._root())
        h = self.winfo_reqheight()
        x, y = self.winfo_rootx(), self.winfo_rooty()
        bottom = ay + ah - self.px(40)   # room for the title bar and a taskbar
        if y + h > bottom:
            self.geometry(f"+{x}+{max(ay, bottom - h)}")

    def ok(self):
        f = self.field()
        if f is None:
            return
        reach, tags = self.reach_var.get(), self.picker.value()
        if reach == FIELD_SOME and not tags and self.rule is None:
            reach = FIELD_NO   # Some with nothing ticked: this hex only
        self.result = (f, reach, tags if reach == FIELD_SOME else [],
                       self._level() if reach != FIELD_NO else None)
        self.close()


# ---------------------------------------------------------------------------
# Tag editor
# ---------------------------------------------------------------------------
PASS_CHOICES = ("Same as parent", "Impassable", "Passable")
SIGHT_CHOICES = ("Same as parent", "Yes", "No")   # Obstructed View? (9.10)


class TagDialog(Dialog):
    """Create or edit a tag: name, where it lives, parent and fields, and in a folded
    Advanced section its look (color, photo, icon) and movement, behind a switch.

    For a new tag pass tag_id=None and the suggested parent. The result is a dict
    with name, scope, parent, fields, color, photo, icon, movement and advanced. A new
    tag made from Hex details passes `tick_text`: a ticked box under Parent ("Put it
    on this hex"), whose answer is the result's "tick". `give_look` opens the Advanced
    section with its switch on (the quiet-tag warning's "Give it a look...", 10.03).
    """

    def __init__(self, parent, app, tag_id=None, parent_id=None, tick_text=None,
                 give_look=False):
        px = app.px
        doc = app.doc
        self.app = app
        self.doc = doc
        self.tag_id = tag_id
        tag = doc.tags[tag_id] if tag_id else None
        super().__init__(parent, "Edit tag" if tag else "New tag", px)
        if tag:
            parent_id = tag.parent
            scope = tag.scope
        else:
            scope = SCOPE_LIBRARY
            if parent_id is not None and not doc.is_library_tag(parent_id):
                scope = SCOPE_MAP
        self.color = tag.color if tag else None
        self.icon = tag.icon.copy() if tag and tag.icon else None
        self.photo = tag.photo if tag else None
        self.fields = [f.copy() for f in tag.fields] if tag else []
        self.movement = dict(tag.movement) if tag else {}

        g = self.body
        g.columnconfigure(1, weight=1)
        row = 0

        def label(text):
            ttk.Label(g, text=text).grid(row=row, column=0, sticky="nw", padx=(0, px(12)),
                                         pady=px(4))

        label("Name")
        self.name_var = tk.StringVar(value=tag.name if tag else "")
        name = ttk.Entry(g, textvariable=self.name_var, width=34)
        name.grid(row=row, column=1, sticky="ew", pady=px(4))
        row += 1

        label("Saved in")
        self.scope_var = tk.StringVar(value=scope)
        sf = ttk.Frame(g)
        sf.grid(row=row, column=1, sticky="w", pady=px(4))
        if tag:
            where = "Library (all maps)" if tag.scope == SCOPE_LIBRARY else "This map only"
            if tag.scope == SCOPE_LIBRARY and not tag.in_library:
                where = "Library of another computer (only in this map)"
            ttk.Label(sf, text=where, style="Muted.TLabel").pack(side="left")
        else:
            self.scope_buttons = [
                ttk.Radiobutton(sf, text="Library (all maps)", value=SCOPE_LIBRARY,
                                variable=self.scope_var, command=self._fill_parents),
                ttk.Radiobutton(sf, text="This map only", value=SCOPE_MAP,
                                variable=self.scope_var, command=self._fill_parents)]
            self.scope_buttons[0].pack(side="left")
            self.scope_buttons[1].pack(side="left", padx=(px(10), 0))
        row += 1

        label("Parent")
        self.parent_var = tk.StringVar()
        self.parent_cb = ttk.Combobox(g, textvariable=self.parent_var, state="readonly", width=40)
        self.parent_cb.grid(row=row, column=1, sticky="ew", pady=px(4))
        self._initial_parent = parent_id
        row += 1
        self.tick_var = tk.BooleanVar(value=bool(tick_text) and not tag)
        if tick_text and not tag:
            ttk.Checkbutton(g, text=tick_text, variable=self.tick_var).grid(
                row=row, column=1, sticky="w", pady=(0, px(4)))
            row += 1

        label("Fields")
        ff = ttk.Frame(g)
        ff.grid(row=row, column=1, sticky="ew", pady=px(4))
        self.field_tree = ttk.Treeview(ff, columns=("name", "type", "options"), show="headings",
                                       height=4, selectmode="browse")
        for col, text, w in (("name", "Name", 110), ("type", "Type", 100), ("options", "Options", 140)):
            self.field_tree.heading(col, text=text)
            self.field_tree.column(col, width=px(w), stretch=True)
        self.field_tree.pack(fill="x")
        self.field_tree.bind("<Double-1>", lambda e: self._edit_field())
        # Under the tag's own fields, muted, the fields this map gives hexes with the tag
        # (its field rules, 11.08): shown here so they can be found, changed in Hex details.
        self.field_tree.tag_configure("map", foreground=theme.MUTED)
        TreeTooltip(self.field_tree, lambda iid: (
            "This map gives this field to hexes with this tag. Change or remove it in Hex "
            "details." if iid.startswith("map:") else ""))
        fb = ttk.Frame(ff)
        fb.pack(fill="x", pady=(px(4), 0))
        for text, cmd in (("Add", self._add_field), ("Edit", self._edit_field),
                          ("Remove", self._remove_field), ("Up", lambda: self._move_field(-1)),
                          ("Down", lambda: self._move_field(1))):
            ttk.Button(fb, text=text, style="Small.TButton", command=cmd).pack(
                side="left", padx=(0, px(4)))
        row += 1
        self.inherited = ttk.Label(g, text="", style="Hint.TLabel", wraplength=px(360),
                                   justify="left")
        self.inherited.grid(row=row, column=1, sticky="w")
        row += 1

        # Advanced: the tag's look and movement, opt-in. Off, they are kept (greyed out)
        # but don't count; values the tag inherits from its parents still apply.
        advf = ttk.Frame(g)
        advf.grid(row=row, column=0, columnspan=2, sticky="ew")
        self.advanced_section = Section(advf, "Advanced", px, collapsed=not give_look)
        a = self.advanced_section.body
        a.columnconfigure(1, weight=1)
        arow = 0

        def alabel(text):
            ttk.Label(a, text=text).grid(row=arow, column=0, sticky="nw", padx=(0, px(12)),
                                         pady=px(4))

        self.advanced_var = tk.BooleanVar(value=bool(tag and tag.advanced) or give_look)
        self.advanced_check = ttk.Checkbutton(a, text="Use advanced features for this tag",
                                              variable=self.advanced_var,
                                              command=self._sync_advanced)
        self.advanced_check.grid(row=arow, column=0, columnspan=2, sticky="w", pady=(0, px(2)))
        arow += 1
        self.advanced_note = ttk.Label(a, text="", style="Hint.TLabel", wraplength=px(420),
                                       justify="left")
        self.advanced_note.grid(row=arow, column=0, columnspan=2, sticky="w", pady=(0, px(4)))
        arow += 1
        alabel("Color")
        cf = ttk.Frame(a)
        cf.grid(row=arow, column=1, sticky="w", pady=px(4))
        s = px(22)
        self.color_canvas = tk.Canvas(cf, width=s, height=s, bg=theme.PANEL, highlightthickness=0)
        self.color_canvas.pack(side="left")
        ttk.Button(cf, text="Choose...", style="Small.TButton", command=self._choose_color).pack(
            side="left", padx=(px(8), 0))
        ttk.Button(cf, text="None", style="Small.TButton", command=self._clear_color).pack(
            side="left", padx=(px(4), 0))
        arow += 1
        quick = ttk.Frame(a)
        quick.grid(row=arow, column=1, sticky="w")
        self._quick_images = []
        for col in PALETTE:
            img = swatch_image(px(18), col)
            self._quick_images.append(img)
            b = tk.Label(quick, image=img, bg=theme.PANEL, cursor="hand2", bd=0)
            b.pack(side="left", padx=1)
            b.bind("<Button-1>", lambda e, c=col: self.advanced_var.get() and self._set_color(c))
        arow += 1
        self.color_note = ttk.Label(a, text="", style="Hint.TLabel")
        self.color_note.grid(row=arow, column=1, sticky="w", pady=(px(2), px(4)))
        arow += 1

        alabel("Photo")
        phf = ttk.Frame(a)
        phf.grid(row=arow, column=1, sticky="w", pady=px(4))
        self.photo_canvas = tk.Canvas(phf, width=px(34), height=px(34), bg=theme.PANEL,
                                      highlightthickness=0)
        self.photo_canvas.pack(side="left")
        ttk.Button(phf, text="Choose...", style="Small.TButton", command=self._choose_photo).pack(
            side="left", padx=(px(8), 0))
        ttk.Button(phf, text="None", style="Small.TButton", command=self._clear_photo).pack(
            side="left", padx=(px(4), 0))
        self.photo_mode = tk.StringVar(value=self.photo.mode if self.photo else "crop")
        self.photo_mode_cb = ttk.Combobox(phf, values=[t for _, t in MODES], state="readonly",
                                          width=17)
        self.photo_mode_cb.set(dict(MODES)[self.photo_mode.get()])
        self.photo_mode_cb.pack(side="left", padx=(px(8), 0))
        self.photo_mode_cb.bind("<<ComboboxSelected>>", self._photo_mode_changed)
        arow += 1
        self.photo_note = ttk.Label(a, text="", style="Hint.TLabel")
        self.photo_note.grid(row=arow, column=1, sticky="w")
        arow += 1

        alabel("Icon")
        icf = ttk.Frame(a)
        icf.grid(row=arow, column=1, sticky="w", pady=px(4))
        s2 = px(34)
        self.icon_canvas = tk.Canvas(icf, width=s2, height=s2, bg=theme.PANEL, highlightthickness=0)
        self.icon_canvas.pack(side="left")
        ttk.Button(icf, text="Set...", style="Small.TButton", command=self._edit_icon).pack(
            side="left", padx=(px(8), 0))
        ttk.Button(icf, text="None", style="Small.TButton", command=self._clear_icon).pack(
            side="left", padx=(px(4), 0))
        self.icon_note = ttk.Label(icf, text="", style="Hint.TLabel")
        self.icon_note.pack(side="left", padx=(px(8), 0))
        arow += 1

        # Movement: empty / "Same as parent" means the parent's value applies.
        alabel("Movement")
        mf = ttk.Frame(a)
        mf.grid(row=arow, column=1, sticky="w", pady=px(4))
        own = self.movement.get(TRAVEL, {})
        ttk.Label(mf, text="Cost").pack(side="left")
        self.cost_var = tk.StringVar(value=format_number(own["cost"]) if "cost" in own else "")
        cost = ttk.Entry(mf, textvariable=self.cost_var, width=6)
        cost.pack(side="left", padx=(px(6), px(14)))
        self.cost_var.trace_add("write", lambda *a: self._sync_movement())
        self.pass_var = tk.StringVar(value=PASS_CHOICES[{None: 0, True: 1, False: 2}[
            own.get("impassable")]])
        self.pass_cb = ttk.Combobox(mf, textvariable=self.pass_var, values=PASS_CHOICES,
                                    state="readonly", width=16)
        self.pass_cb.pack(side="left")
        self.pass_cb.bind("<<ComboboxSelected>>", lambda e: self._sync_movement())
        arow += 1
        self.movement_note = ttk.Label(a, text="", style="Hint.TLabel", wraplength=px(360),
                                       justify="left")
        self.movement_note.grid(row=arow, column=1, sticky="w")
        arow += 1

        # Elevation (7.23): a whole number; blank takes the parent's.
        alabel("Elevation")
        own_e = tag.elevation if tag is not None else None
        self.elevation_var = tk.StringVar(value="" if own_e is None else str(own_e))
        ttk.Entry(a, textvariable=self.elevation_var, width=6).grid(
            row=arow, column=1, sticky="w", pady=px(4))
        self.elevation_var.trace_add("write", lambda *a: self._sync_elevation())
        arow += 1
        self.elevation_note = ttk.Label(a, text="", style="Hint.TLabel", wraplength=px(360),
                                        justify="left")
        self.elevation_note.grid(row=arow, column=1, sticky="w")
        arow += 1

        # Obstructed View? (9.10), beside elevation: Yes, No, or the parent's.
        alabel("Obstructed View?")
        own_o = tag.obstructed if tag is not None else None
        self.obstructed_var = tk.StringVar(value=SIGHT_CHOICES[{None: 0, True: 1, False: 2}[own_o]])
        self.obstructed_cb = ttk.Combobox(a, textvariable=self.obstructed_var,
                                          values=SIGHT_CHOICES, state="readonly", width=16)
        self.obstructed_cb.grid(row=arow, column=1, sticky="w", pady=px(4))
        self.obstructed_cb.bind("<<ComboboxSelected>>", lambda e: self._sync_obstructed())
        tip(self.obstructed_cb, "Yes: a party in a hex with this tag sees only the six hexes "
                                "around it, and the hex blocks sight past it (forest, jungle). "
                                "Same as parent: its parent's")
        arow += 1
        self.obstructed_note = ttk.Label(a, text="", style="Hint.TLabel", wraplength=px(360),
                                         justify="left")
        self.obstructed_note.grid(row=arow, column=1, sticky="w")
        arow += 1
        row += 1
        self.error = ttk.Label(g, text="", style="Warn.TLabel")
        self.error.grid(row=row, column=0, columnspan=2, sticky="w", pady=(px(6), 0))

        self.parent_cb.bind("<<ComboboxSelected>>", lambda e: self._sync_inherited())
        self.add_button("Cancel", self.cancel)
        self.add_button("Create tag" if tag is None else "OK", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())
        self._fill_parents()
        self._draw_color()
        self._fill_fields()
        self._sync_advanced()
        self.initial_focus = name

    # ------------------------------------------------------------ advanced
    def _sync_advanced(self):
        """Grey the Advanced controls out while the switch is off (the values stay)."""
        on = self.advanced_var.get()
        stack = list(self.advanced_section.body.winfo_children())
        while stack:
            w = stack.pop()
            stack.extend(w.winfo_children())
            if w.winfo_class() in ("TButton", "TEntry", "TCombobox"):
                w.state(["!disabled"] if on else ["disabled"])
        self._draw_photo()   # the photo's mode menu also needs a photo
        self.advanced_section.label.configure(
            text="ADVANCED: ON" if on else "ADVANCED: OFF")
        self.advanced_note.configure(text=(
            "This tag's own color or photo shows on hexes with no hand paint, and its "
            "icon, movement, elevation and Obstructed View? count." if on else
            "Off: this tag's own color, photo, icon, movement, elevation and Obstructed "
            "View? are kept but not used. What its parents pass down still applies."))
        self._sync_elevation()   # what they come to depends on the switch
        self._sync_obstructed()

    # ------------------------------------------------------------ parent
    def _fill_parents(self):
        doc = self.doc
        if self.tag_id:
            options = doc.valid_parents(self.tag_id)
        else:
            options = doc.valid_parents(None, self.scope_var.get())
        self._parent_ids = [None] + options
        labels = [TOP_LEVEL] + [doc.path(t) for t in options]
        self.parent_cb.configure(values=labels)
        current = self._initial_parent if self._initial_parent in options else None
        self.parent_var.set(labels[self._parent_ids.index(current)])
        self._sync_inherited()

    def _parent(self):
        values = list(self.parent_cb.cget("values"))
        return self._parent_ids[values.index(self.parent_var.get())]

    def _sync_inherited(self):
        self._initial_parent = self._parent()
        parent = self._initial_parent
        inherited = self.doc.tag_fields(parent) if parent else []
        if inherited:
            names = ", ".join(f"{f.name} ({self.doc.tags[o].name})" for f, o in inherited)
            self.inherited.configure(text=f"Also inherits: {names}")
        else:
            self.inherited.configure(text="")
        self._draw_color()
        self._draw_icon()
        self._sync_movement()
        self._sync_elevation()
        self._sync_obstructed()

    def _own_elevation(self):
        """The elevation typed, or None when blank; raises ValueError for one that isn't
        a whole number."""
        text = self.elevation_var.get().strip().replace("\u2212", "-")
        return int(text) if text else None

    def _sync_elevation(self):
        """Say what the tag's elevation comes to (7.23), as the map will use it."""
        if not hasattr(self, "elevation_note"):
            return   # still being built
        try:
            own = self._own_elevation()
        except ValueError:
            self.elevation_note.configure(text="A whole number, like 2, 0 or -1.")
            return
        parent = self._parent()
        p = self.doc.tag_elevation(parent) if parent else None
        if own is not None and self.advanced_var.get():
            text = f"Comes to {own}."
        elif p is not None:
            text = (f"Comes to {p}, from the parent." if own is None else
                    f"Comes to {p}, from the parent, while Advanced is off.")
        elif own is not None:
            text = "No elevation while Advanced is off."
        else:
            text = "No elevation (blank takes the parent's)."
        self.elevation_note.configure(
            text=text + " A hex has the highest elevation among its tags.")

    def _own_obstructed(self):
        return {0: None, 1: True, 2: False}[SIGHT_CHOICES.index(self.obstructed_var.get())]

    def _sync_obstructed(self):
        """Say what the tag's Obstructed View? comes to (9.10), as the map will use it."""
        if not hasattr(self, "obstructed_note"):
            return   # still being built
        own = self._own_obstructed()
        parent = self._parent()
        p = self.doc.tag_obstructed(parent) if parent else None
        word = {True: "Yes", False: "No"}
        if own is not None and self.advanced_var.get():
            text = f"Comes to {word[own]}."
        elif p is not None:
            text = (f"Comes to {word[p]}, from the parent." if own is None else
                    f"Comes to {word[p]}, from the parent, while Advanced is off.")
        elif own is not None:
            text = "None while Advanced is off."
        else:
            text = "None (counts as No)."
        self.obstructed_note.configure(
            text=text + " Yes: a party there sees only the hexes around it. A hex is Yes "
                        "when any of its tags is.")

    def _own_movement(self):
        """(cost or None, impassable or None) as set in the dialog; raises ValueError for
        a cost that isn't a number of 0 or more."""
        text = self.cost_var.get().strip()
        cost = parse_number(text) if text else None
        if cost is not None and cost < 0:
            raise ValueError("negative")
        return cost, {0: None, 1: True, 2: False}[PASS_CHOICES.index(self.pass_var.get())]

    def _sync_movement(self):
        """Say what the tag's movement comes to, including what it inherits."""
        try:
            cost, imp = self._own_movement()
        except ValueError:
            self.movement_note.configure(text="The cost must be a number, 0 or more "
                                              "(for example 3, or 0.5 for a road).")
            return
        parent = self._parent()
        p_cost, p_imp = tag_movement(self.doc, parent) if parent else (None, False)
        parts = []
        if cost is None:
            parts.append(f"Cost {format_number(p_cost)} from the parent." if p_cost is not None
                         else f"Costs the map default ({format_number(self.doc.default_cost())})"
                              " unless another tag on the hex sets one.")
        if imp is None and p_imp:
            parts.append("Impassable, like its parent.")
        elif imp:
            parts.append("Hexes with this tag can't be entered.")
        parts.append("A hex costs the highest cost among its tags.")
        self.movement_note.configure(text=" ".join(parts))

    # ------------------------------------------------------------ color
    def _draw_color(self):
        c = self.color_canvas
        c.delete("all")
        s = int(c.cget("width"))
        parent = self._parent()
        inherited = self.doc.fill_source(parent) if parent else None
        color = self.color or (fill_color(inherited[1]) if inherited else None)
        r = s * 0.46
        pts = []
        for i in range(6):
            a = math.radians(60 * i - 30)
            pts += [s / 2 + r * math.cos(a), s / 2 + r * math.sin(a)]
        if color and self.color:
            c.create_polygon(pts, fill=color, outline="")
        elif color:
            c.create_polygon(pts, fill="", outline=color, width=3)
        else:
            c.create_polygon(pts, fill="", outline=theme.BORDER, width=2)
        if self.color:
            self.color_note.configure(text=self.color)
        elif inherited:
            what = "a photo" if isinstance(inherited[1], PhotoFill) else inherited[1]
            self.color_note.configure(
                text=f"No color of its own; inherits {what} from {self.doc.tags[inherited[0]].name}")
        else:
            self.color_note.configure(text="No color. Hexes show their paint (or their other tags).")

    def _set_color(self, color):
        self.color = normalize_color(color)
        self._draw_color()

    # ------------------------------------------------------------ photo
    def _draw_photo(self):
        c = self.photo_canvas
        c.delete("all")
        s = int(c.cget("width"))
        self._photo_thumb = self.app.photos.thumb(self.photo, s) if self.photo else None
        if self._photo_thumb is not None:
            c.create_image(s / 2, s / 2, image=self._photo_thumb)
        else:
            pts = []
            for i in range(6):
                a = math.radians(60 * i - 30)
                pts += [s / 2 + s * 0.46 * math.cos(a), s / 2 + s * 0.46 * math.sin(a)]
            c.create_polygon(pts, fill=self.photo.avg if self.photo else "",
                             outline=theme.BORDER, width=1 if self.photo else 2)
        self.photo_mode_cb.state(["!disabled"] if self.photo and self.advanced_var.get()
                                 else ["disabled"])
        self.photo_note.configure(text="The photo is shown instead of the color." if self.photo
                                  else "No photo.")

    def _choose_photo(self):
        def pick():
            fill, _path = self.app.import_photo_file(self)
            if fill is not None:
                self.photo = fill.with_changes(mode=self.photo_mode.get())
                self._draw_photo()
        self.app.require_pillow(pick)

    def _clear_photo(self):
        self.photo = None
        self._draw_photo()

    def _photo_mode_changed(self, e):
        self.photo_mode_cb.selection_clear()
        self.photo_mode.set({t: k for k, t in MODES}[self.photo_mode_cb.get()])
        if self.photo is not None:
            self.photo = self.photo.with_changes(mode=self.photo_mode.get())

    # ------------------------------------------------------------ icon
    def _draw_icon(self):
        c = self.icon_canvas
        c.delete("all")
        s = int(c.cget("width"))
        parent = self._parent()
        inherited = self.doc.icon_source(parent) if parent else None
        icon = self.icon or (inherited[1] if inherited else None)
        pts = []
        for i in range(6):
            a = math.radians(60 * i - 30)
            pts += [s / 2 + s * 0.47 * math.cos(a), s / 2 + s * 0.47 * math.sin(a)]
        base = (self.photo.avg if self.photo else self.color) or CELL
        c.create_polygon(pts, fill=base, outline=theme.BORDER)
        if icon is not None:
            shown = icon.copy()
            shown.x = shown.y = 0.0
            draw_icon(c, shown, s / 2, s / 2, s * 0.47, True, base,
                      self.app.fonts.ui.actual("family"), ())
        if self.icon:
            self.icon_note.configure(text=self.icon.label())
        elif inherited:
            self.icon_note.configure(text=f"inherits from {self.doc.tags[inherited[0]].name}")
        else:
            self.icon_note.configure(text="no icon")

    def _edit_icon(self):
        start = self.icon.copy() if self.icon else default_tag_icon()
        name = self.name_var.get().strip() or "new tag"
        self.icon = self.app.edit_icon_value(start, self.color or CELL, f"Icon for tag '{name}'")
        self._draw_icon()

    def _clear_icon(self):
        self.icon = None
        self._draw_icon()

    def _choose_color(self):
        got = colorchooser.askcolor(color=self.color or "#5b8cff", parent=self,
                                    title="Tag color")
        if got and got[1]:
            self._set_color(str(got[1]))

    def _clear_color(self):
        self._set_color(None)

    # ------------------------------------------------------------ fields
    def _fill_fields(self):
        tree = self.field_tree
        tree.delete(*tree.get_children())
        for i, f in enumerate(self.fields):
            opts = ", ".join(f.options) if f.type == "choice" else ""
            tree.insert("", "end", iid=str(i), values=(f.name, FIELD_TYPE_LABELS[f.type], opts))
        for rule in self.doc.tag_field_rules(self.tag_id) if self.tag_id else ():
            f = rule.field
            opts = ", ".join(f.options) if f.type == "choice" else ""
            tree.insert("", "end", iid="map:" + f.id, tags=("map",),
                        values=(f.name, FIELD_TYPE_LABELS[f.type], opts))

    def _selected_field(self):
        """The picked one of the tag's own fields; None for none or a map's field."""
        sel = self.field_tree.selection()
        return int(sel[0]) if sel and sel[0].isdigit() else None

    def _add_field(self):
        f = FieldDialog(self, self.px, self.app.fonts, title="New field").show()
        if f is not None:
            self.fields.append(f)
            self._fill_fields()

    def _edit_field(self):
        i = self._selected_field()
        if i is None:
            return
        f = FieldDialog(self, self.px, self.app.fonts, self.fields[i], title="Edit field").show()
        if f is not None:
            self.fields[i] = f
            self._fill_fields()

    def _remove_field(self):
        i = self._selected_field()
        if i is not None:
            del self.fields[i]
            self._fill_fields()

    def _move_field(self, delta):
        i = self._selected_field()
        if i is None or not 0 <= i + delta < len(self.fields):
            return
        self.fields[i], self.fields[i + delta] = self.fields[i + delta], self.fields[i]
        self._fill_fields()
        self.field_tree.selection_set(str(i + delta))

    # ------------------------------------------------------------ result
    def ok(self):
        name = self.name_var.get().strip()
        if not name:
            self.error.configure(text="A tag needs a name.")
            return
        if PATH_SEP.strip() in name:
            self.error.configure(text=f"Tag names can't contain '{PATH_SEP.strip()}'.")
            return
        try:
            cost, imp = self._own_movement()
        except ValueError:
            self.error.configure(text="The movement cost must be a number, 0 or more.")
            return
        try:
            elevation = self._own_elevation()
        except ValueError:
            self.error.configure(text="The elevation must be a whole number, like 2 or -1.")
            return
        movement = {k: dict(v) for k, v in self.movement.items()}   # other travel types stay
        own = movement.setdefault(TRAVEL, {})
        for key, value in (("cost", cost), ("impassable", imp)):
            if value is None:
                own.pop(key, None)
            else:
                own[key] = value
        if not own:
            del movement[TRAVEL]
        self.result = {"name": name, "scope": self.scope_var.get(), "parent": self._parent(),
                       "color": self.color, "fields": self.fields, "icon": self.icon,
                       "photo": self.photo, "movement": movement, "elevation": elevation,
                       "obstructed": self._own_obstructed(),
                       "advanced": self.advanced_var.get(), "tick": self.tick_var.get()}
        self.close()

