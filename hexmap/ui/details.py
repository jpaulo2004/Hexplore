"""Hex details: the form used in the right panel and in the pop-up window.

Edits take effect as you type. Each keystroke is applied to the model as an
edit with a merge key, so typing into one field becomes a single undo step;
leaving the field seals that step. Both views listen to the same document, so
they stay in sync.
"""

import os
import re
import tkinter as tk
from tkinter import filedialog, ttk

from ..hexmath import axial_to_offset, hex_neighbors, hex_range
from ..model import (EDIT_LIBRARY, FIELD_ALL, LINK_BOTH, LINK_IN, MARKER_DEFAULT,
                     STANDARD_FIELDS, Cell, FieldRule, TagError, format_field_value,
                     format_number, parse_number)
from ..modes import blocked_message
from ..photos import SPECIAL_NAMES, PhotoFill, is_special
from ..render import LINK_MARK, label_text
from .dialogs import HexFieldDialog, MarkerDialog, ask_remove_field
from ..tool_words import MARKER_ONE_NOTE, MARKER_ONE_TITLE
from .drag_reorder import DragReorder, merged_order
from .fit import fit_panel
from .link_dialog import LinkDialog
from .place import center_window
from .tips import DETAILS_KEYS, SECTION_TIPS, apply_tips, tip
from .tag_checklist import TagChecklist
from .widgets import (Description, Divider, ScrollableFrame, Section, Tooltip, TreeTooltip,
                      make_listbox, make_text)
from . import theme

MIXED = "(mixed)"
# Hex details' sections, in their default order (8.05). The notes are apart (8.06).
DETAILS_SECTIONS = ("Coordinates", "Name", "Portals", "Fields", "Icons", "Tags")
# Sections renamed since a layout may have been saved: Links is Portals (10.02).
RENAMED_SECTIONS = {"Links": "Portals"}
NOTES = "Notes"
# Hex details splits into two sides, the notes at the right, when at least this wide
# (design pixels): two columns of about 270 pixels, as wide as the docked panel's
# content. Narrower, the notes go below the sections (8.06).
SPLIT_WIDTH = 560
MIN_SIDE = 200       # what dragging the divider leaves each side, at least
DEFAULT_SPLIT = 0.5  # the sections' share of the width: down the middle
# What a field is: the user's text "E3423444", word for word, shown over the Fields
# section's header and its empty-state text. A blank line before "Examples:", none after
# it (9.05).
FIELDS_HELP = (
    "A field is a labeled box that a tag adds to every hex carrying it, so you can fill in, "
    "search and compare the same fact across hexes.\n"
    "\n"
    "Examples:\n"
    "* An \"Explored\" yes/no field on every biome hex lets a rule mark unexplored hexes so "
    "the party's progress shows on the map.\n"
    "* A \"Controlled by\" pick-from-a-list field holding your factions lets Find show every "
    "hex the Cult of Kurtulmak holds.")
URL_RE = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.\-]*://|mailto:|www\.)")
# The standard fields (9.10): what they mean, on their heading and boxes.
STANDARD_HELP = (
    "Every hex whose tags give an Elevation or an Obstructed View? has both (a terrain "
    "swatch's tag gives them). Grey or plain: from its tags. Type or tick to give this "
    "hex its own (a clearing in a forest, a lone rise); x goes back to its tags'.")
STANDARD_TIPS = {
    "f_elevation": "Elevation: the height of the ground in whole levels (0 sea level, 1 hills, "
                   "2 mountains, 3 high peaks; water is 0)",
    "f_obstructed": "Obstructed View?: ticked, a party here sees only the six hexes around "
                    "it, and the hex blocks sight past it"}


def fill_label(fill):
    """A fill for the readout: a color code, "photo (crop)", "Air" or "Void", or None."""
    if isinstance(fill, PhotoFill):
        return f"photo ({fill.mode})"
    return SPECIAL_NAMES[fill] if is_special(fill) else fill


def is_url(target):
    return bool(URL_RE.match(target))


def details_layout(settings):
    """The order of Hex details' sections and the folded ones (8.05): one setting,
    "details_sections", shared by every place Hex details shows."""
    saved = settings.get("details_sections")
    saved = saved if isinstance(saved, dict) else {}
    order = saved.get("order")
    if isinstance(order, list):
        order = [RENAMED_SECTIONS.get(t, t) for t in order]
    order = merged_order(order, list(DETAILS_SECTIONS))
    folded = saved.get("folded")
    foldable = DETAILS_SECTIONS + (NOTES,)
    folded = ({RENAMED_SECTIONS.get(t, t) for t in folded} & set(foldable)
              if isinstance(folded, list) else set())
    return order, folded


def details_split(settings):
    """The sections' share of Hex details' width while it is split (8.06)."""
    try:
        share = float(settings.get("details_split"))
    except (TypeError, ValueError):
        share = DEFAULT_SPLIT
    return max(0.1, min(0.9, share))


class BoundEntry:
    """An Entry tied to a per-hex value, showing "(mixed)" when the selected hexes differ."""

    def __init__(self, parent, on_change, on_done, width=24, parse=None):
        self.var = tk.StringVar()
        # How typed text maps to the stored value. While the entry has focus, a
        # refresh only replaces the text if it stands for a different value, so
        # "1." stays as typed even though the model stores 1.
        self.parse = parse or (lambda text: text)
        self.entry = ttk.Entry(parent, textvariable=self.var, width=width)
        self.on_change = on_change
        self.on_done = on_done
        self.mixed = False
        self.hint = ""          # grey text shown while the box is empty (a placeholder name)
        self.hinting = False
        self.hint_font = None   # set by the owner: the muted italic font
        self._font = self.entry.cget("font")
        self._loading = False
        self.var.trace_add("write", self._changed)
        self.entry.bind("<FocusIn>", self._focus_in)
        self.entry.bind("<FocusOut>", lambda e: self._focus_out())
        self.entry.bind("<Return>", lambda e: self.on_done())

    def has_focus(self):
        return self.entry.focus_get() is self.entry

    def _same(self, text):
        try:
            return self.parse(self.var.get()) == self.parse(text)
        except ValueError:
            return True  # half-typed input: leave it alone

    def load(self, value, mixed, hint=""):
        """Show a value; "(mixed)" when the selected hexes differ. `hint` is grey text
        shown while the value is empty and the box isn't being typed in: it is never
        stored."""
        self.hint = hint
        focus = self.has_focus()
        if focus and not mixed and not self.mixed and not self.hinting and self._same(value):
            return  # don't disturb the text (or the cursor) while typing
        self._loading = True
        self.mixed = mixed and not focus
        self.hinting = not self.mixed and not focus and not value and bool(hint)
        self.var.set(MIXED if self.mixed else (hint if self.hinting else value))
        self.entry.configure(style="Mixed.TEntry" if self.mixed or self.hinting else "TEntry")
        if self.hint_font is not None:
            self.entry.configure(font=self.hint_font if self.hinting else self._font)
        self._loading = False

    def value(self):
        """The text as typed (empty while the hint or "(mixed)" shows)."""
        return "" if self.mixed or self.hinting else self.var.get()

    def _plain(self):
        self._loading = True
        self.mixed = self.hinting = False
        self.var.set("")
        self.entry.configure(style="TEntry")
        if self.hint_font is not None:
            self.entry.configure(font=self._font)
        self._loading = False

    def _focus_in(self, e):
        if self.mixed or self.hinting:
            self._plain()

    def _focus_out(self):
        self.on_done()
        if not self.var.get() and self.hint and not self.mixed:
            self.load("", False, self.hint)

    def _changed(self, *args):
        if self._loading:
            return
        if self.hinting or self.mixed:
            # Text set while the hint shows (by code, before the focus arrived): it is a
            # real value, not the hint.
            if self.var.get() in (self.hint, MIXED):
                return
            self.mixed = self.hinting = False
            self.entry.configure(style="TEntry")
            if self.hint_font is not None:
                self.entry.configure(font=self._font)
        self.on_change(self.var.get())


class BoundText:
    """A multi-line notes box with the same behavior as BoundEntry."""

    def __init__(self, parent, fonts, height, on_change, on_done):
        self.frame = ttk.Frame(parent)
        self.text = make_text(self.frame, fonts, height=height, width=30)
        sb = ttk.Scrollbar(self.frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")   # first, so it keeps its room (10.12)
        self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_configure("placeholder", foreground=theme.MUTED)
        self.on_change = on_change
        self.on_done = on_done
        self.mixed = False
        self._loading = False
        self.text.bind("<<Modified>>", self._modified)
        self.text.bind("<FocusIn>", self._focus_in)
        self.text.bind("<FocusOut>", lambda e: self.on_done())

    def value(self):
        return self.text.get("1.0", "end-1c")

    def has_focus(self):
        return self.text.focus_get() is self.text

    def load(self, value, mixed):
        if self.has_focus() and not mixed and not self.mixed and self.value() == value:
            return
        self._loading = True
        self.mixed = mixed and not self.has_focus()
        self.text.delete("1.0", "end")
        if self.mixed:
            self.text.insert("1.0", MIXED, ("placeholder",))
        else:
            self.text.insert("1.0", value)
        self.text.edit_modified(False)
        self._loading = False

    def _focus_in(self, e):
        if self.mixed:
            self._loading = True
            self.mixed = False
            self.text.delete("1.0", "end")
            self.text.edit_modified(False)
            self._loading = False

    def _modified(self, e):
        if not self.text.edit_modified():
            return
        self.text.edit_modified(False)
        if not self._loading and not self.mixed:
            self.on_change(self.value())


class DetailsForm(ttk.Frame):
    """Name, tags, fields, notes and attachment for the target hexes.

    With `targets=None` the form follows the app's selection; the pop-up window
    passes the hexes it was opened for.
    """

    def __init__(self, parent, app, big=False, targets=None):
        super().__init__(parent)
        self.app = app
        self.doc = app.doc
        self.big = big
        self.fixed = list(targets) if targets is not None else None
        px = app.px
        self._field_sig = None
        self._field_widgets = {}
        # Every Hex details on screen follows one order and the same folds (8.05).
        app.details_forms.append(self)
        self.bind("<Destroy>", self._on_destroy, add="+")

        # Two sides (8.06), each scrolling on its own: the sections, in the order the user
        # dragged them to (8.05), and the notes. Too narrow, the notes go below.
        self.left = ScrollableFrame(self, theme.PANEL, (0, 0, px(4), 0), height=1)
        self.divider = Divider(self, px, self._split_press, self._split_drag, self._split_drop,
                               bg=theme.PANEL)
        self._sides = None   # (editing, split) as laid out
        self.sections_box = ttk.Frame(self.left.inner)
        self.sections_box.pack(fill="x")
        self.sections = {}
        for title in DETAILS_SECTIONS:
            self.sections[title] = Section(self.sections_box, title, px,
                                           on_toggle=self._section_toggled)

        # Coordinates: one line naming the hex, and a More toggle for the full lines
        # (coordinates in every style, paint, neighbors, range) underneath.
        c = self.sections["Coordinates"].body
        self._head = head = tk.Frame(c, bg=theme.FIELD)
        head.pack(fill="x")
        self.readout = ttk.Label(head, style="Info.TLabel", justify="left", anchor="nw")
        self.readout.pack(side="left", fill="x", expand=True)
        self.readout.wraps_in_row = True   # beside More, it wraps (10.12)
        self.more_btn = ttk.Button(head, style="Small.TButton", takefocus=0,
                                   command=self._toggle_more)
        Tooltip(self.more_btn, "Show more about the hex, or less")
        self.summary = ttk.Label(c, style="InfoMore.TLabel", justify="left", anchor="nw")
        if not big:
            ttk.Button(c, text="Open in window", style="Small.TButton", takefocus=0,
                       command=self._pop_out).pack(anchor="e", pady=(px(6), 0))
        self.placeholder = ttk.Label(self.left.inner, text="", style="Muted.TLabel",
                                     wraplength=px(280), justify="left")

        # Name, with the attachment under the name box.
        b = self.sections["Name"].body
        self.name = BoundEntry(b, self._set_name, self._seal, width=30)
        self.name.hint_font = app.fonts.italic
        self.name.entry.pack(fill="x")
        self._label(b, "Attachment (file or link)")
        self.attachment = BoundEntry(b, self._set_attachment, self._seal, width=30,
                                     parse=str.strip)
        self.attachment.entry.pack(fill="x")
        row = ttk.Frame(b)
        row.pack(fill="x", pady=(px(4), 0))
        for text, cmd in (("Browse...", self._browse), ("Open", self._open),
                          ("Clear", self._clear_attachment)):
            ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0).pack(
                side="left", padx=(0, px(4)))
        self.att_warning = ttk.Label(b, text="", style="Warn.TLabel", wraplength=px(280),
                                     justify="left")
        self.att_warning.pack(anchor="w", pady=(px(2), 0))

        b = self.sections["Portals"].body
        self.link_list = make_listbox(b, app.fonts, height=3, selectmode="browse", width=30)
        Tooltip(self.link_list, "The hex's portals: pick one, then Go, Marker... or Remove")
        self.link_list.pack(fill="x")
        self.link_list.bind("<Double-1>", lambda e: self._follow_link())
        self.link_list.bind("<<ListboxSelect>>", lambda e: self._sync_link_buttons())
        row = ttk.Frame(b)
        row.pack(fill="x", pady=(px(4), 0))
        self.link_buttons = []
        for text, cmd in (("Portal...", self._add_link), ("Go", self._follow_link),
                          ("Marker...", self._edit_marker), ("Remove", self._remove_link)):
            btn = ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0)
            btn.pack(side="left", padx=(0, px(4)))
            self.link_buttons.append(btn)
        row = ttk.Frame(b)
        row.pack(fill="x", pady=(px(4), 0))
        # The marker every new link gets (a setting, not part of the map).
        self.default_marker_btn = ttk.Button(row, text="Default marker...",
                                             style="Small.TButton", takefocus=0,
                                             command=lambda: app.choose_default_marker(self))
        self.default_marker_btn.pack(side="left")
        # The notes under the lists fold away like descriptions (9.07).
        self.links_note = Description(b, app, "details.links", wrap=px(280))
        self.links_note.pack(anchor="w")
        self._link_ends = []

        sec = self.sections["Fields"]
        b = sec.body
        self.fields_frame = ttk.Frame(b)
        self.fields_frame.pack(fill="x")
        self.fields_note = Description(b, app, "details.fields", wrap=px(280))
        self.fields_note.pack(anchor="w")
        ttk.Button(b, text="+ Field for this hex", style="Small.TButton", takefocus=0,
                   command=self._add_local_field).pack(anchor="w", pady=(px(4), 0))
        # What a field is, on the header and the empty-state text (the user's E3423444).
        for w in (sec.header, sec.label, self.fields_note, self.fields_note.label):
            Tooltip(w, FIELDS_HELP, wrap=px(380))

        b = self.sections["Icons"].body
        # "Top first" is in the list's tooltip (9.07).
        self.icon_list = make_listbox(b, app.fonts, height=4, selectmode="browse", width=30)
        Tooltip(self.icon_list, "The hex's icons, top first (the first is drawn on top); "
                                "double-click to edit them")
        self.icon_list.pack(fill="x")
        self.icon_list.bind("<Double-1>", lambda e: self._edit_icons())
        self.icon_list.bind("<<ListboxSelect>>", lambda e: self._sync_icon_buttons())
        row = ttk.Frame(b)
        row.pack(fill="x", pady=(px(4), 0))
        self.icon_buttons = []
        for text, cmd in (("Edit icons...", self._edit_icons), ("Up", lambda: self._move_icon(1)),
                          ("Down", lambda: self._move_icon(-1)), ("Delete", self._delete_icon)):
            btn = ttk.Button(row, text=text, style="Small.TButton", command=cmd, takefocus=0)
            btn.pack(side="left", padx=(0, px(4)))
            self.icon_buttons.append(btn)
        # Delete takes an inherited icon off this hex only, and on one taken off reads
        # "Bring back" (11.16).
        self.delete_icon_button = self.icon_buttons[-1]
        Tooltip(self.delete_icon_button, self._delete_icon_tip)
        self.icons_note = Description(b, app, "details.icons", wrap=px(280))
        self.icons_note.pack(anchor="w")
        self._icon_ids = []
        self._icon_rows = []   # per list row: (icon id, inherited?, taken off?)

        b = self.sections["Tags"].body
        tf = ttk.Frame(b)
        tf.pack(fill="x")
        # Managing the tags themselves (7.11), on the row chosen in the checklist: the
        # last one clicked, right-clicked or reached with the arrow keys. Paint only.
        bf = ttk.Frame(tf)
        bf.pack(side="right", anchor="n", padx=(px(6), 0))
        self.tag_buttons = []
        for text, tip_text, cmd in (
                ("New...", "New top-level tag", lambda: self._new_tag(False)),
                ("Child...", "New child tag under the chosen tag", lambda: self._new_tag(True)),
                ("Rename...", "Rename the chosen tag", lambda: self._manage("rename")),
                ("Edit...", "Edit the chosen tag (name, fields, Advanced)",
                 lambda: self._manage("edit")),
                ("Move...", "Change the chosen tag's parent", lambda: self._manage("move")),
                ("Delete...", "Delete the chosen tag", lambda: self._manage("delete"))):
            btn = ttk.Button(bf, text=text, style="Small.TButton", takefocus=0, command=cmd,
                             width=9)
            btn.pack(fill="x", pady=(0, px(2)))
            Tooltip(btn, tip_text)
            self.tag_buttons.append(btn)
        # The checklist every tag window shares (10.03); only here and in the Tags
        # section does it have the six buttons beside it.
        self.checklist = TagChecklist(tf, app, height=8 if big else 7,
                                      on_toggle=self._on_tag_toggle)
        self.checklist.pack(side="left", fill="x", expand=True)
        self.tag_tree = self.checklist.tree
        # Rule tags: right-click for Keep / Block; the pointer over one names its rule.
        for seq in ("<Button-3>",) + (("<Button-2>", "<Control-Button-1>") if app.is_mac else ()):
            self.tag_tree.bind(seq, self._on_tag_menu)
        self.tag_tree.tag_configure("rule", foreground=theme.ACCENT_HOVER)
        self.tag_tree.tag_configure("blocked", foreground=theme.MUTED)
        self._rule_rows = {}   # tag id -> tooltip text, for the rows a rule is behind
        TreeTooltip(self.tag_tree, lambda iid: self._rule_rows.get(iid, ""))
        self.rule_note = Description(b, app, "details.rules", wrap=px(280))
        self.rule_note.pack(anchor="w")
        self.library_note = Description(b, app, "details.library", wrap=px(280))
        # Below the top Scale: hexes with paint or tags of their own can show their big
        # hex's again.
        self.inherit_btn = ttk.Button(b, text="Use the big hex's paint and tags",
                                      style="Small.TButton", takefocus=0,
                                      command=self._inherit_again)
        self._inherit_shown = False

        # The notes fill their side; below the sections they are six lines tall.
        self.notes_section = Section(self, NOTES, px, on_toggle=self._section_toggled,
                                     grow=True)
        self.notes = BoundText(self.notes_section.body, app.fonts, 6, self._set_notes,
                               self._seal)
        self.notes.frame.pack(fill="both", expand=True)
        app.bind_shortcuts(self.notes.text)

        handles = [w for sec in self.sections.values() for w in sec.handles()]
        self.section_drag = DragReorder(
            self.sections_box, self._section_extents, self._move_section, px=px,
            order=lambda: list(self.order), handles=handles, view=self.left,
            scroll=self.left.scroll)
        self.order, self.folded = details_layout(app.settings)
        self.bind("<Configure>", lambda e: self._place_sides(), add="+")
        # Tooltips (9.06), by each control's text or the label beside it.
        for title, sec in self.sections.items():
            apply_tips(sec.body, SECTION_TIPS.get(DETAILS_KEYS.get(title, title), {}), app)
        self.apply_layout()
        self.refresh()

    def _label(self, parent, text):
        ttk.Label(parent, text=text, style="Sub.TLabel").pack(anchor="w", pady=(self.app.px(10),
                                                                                self.app.px(3)))

    def _on_destroy(self, e):
        if e.widget is self and self in self.app.details_forms:
            self.app.details_forms.remove(self)

    # ------------------------------------------------------------ sections (8.05)
    def apply_layout(self):
        """Show the sections in the shared order, folded as the user left them; with no
        hex to edit, only Coordinates."""
        self.order, self.folded = details_layout(self.app.settings)
        editing = bool(self.targets())
        for title in self.order:
            self.sections[title].frame.pack_forget()
        for title in self.order:
            sec = self.sections[title]
            if sec.collapsed != (title in self.folded):
                sec._set(title in self.folded)
            if editing or title == "Coordinates":
                sec.frame.pack(in_=self.sections_box, fill="x")
        notes = self.notes_section
        if notes.collapsed != (NOTES in self.folded):
            notes._set(NOTES in self.folded)
        self._place_sides()

    # ------------------------------------------------------------ two sides (8.06)
    def _place_sides(self):
        """The notes at the right when the form is wide enough for two useful columns,
        with the divider between; below the sections when it isn't; not at all without
        a hex to edit."""
        px = self.app.px
        width = self.winfo_width()
        editing = bool(self.targets())
        split = editing and width >= px(SPLIT_WIDTH)
        if (editing, split) != self._sides:
            self._sides = (editing, split)
            notes = self.notes_section.frame
            for part in (self.left, self.divider, notes):
                part.pack_forget()
            if split:
                self.left.pack_propagate(False)   # its width is the divider's to set
                self.left.pack(side="left", fill="y")
                self.divider.pack(side="left", fill="y", padx=(0, px(6)))
                notes.pack(side="left", fill="both", expand=True)
            else:
                self.left.pack_propagate(True)
                if editing:
                    notes.pack(side="bottom", fill="x")
                self.left.pack(side="top", fill="both", expand=True)
        if split:
            room = self._split_room()
            self.left.configure(width=max(px(MIN_SIDE), min(
                room - px(MIN_SIDE), round(room * details_split(self.app.settings)))))

    def _split_room(self):
        """The width the two sides share (the divider and its gap left out)."""
        return max(1, self.winfo_width() - self.divider.winfo_reqwidth() - self.app.px(6))

    def _split_press(self):
        self._split_from = self.left.winfo_width()

    def _split_drag(self, dx):
        px, room = self.app.px, self._split_room()
        width = max(px(MIN_SIDE), min(room - px(MIN_SIDE), self._split_from + dx))
        self.left.configure(width=width)
        self.app.settings.set("details_split", round(width / room, 4))

    def _split_drop(self):
        for form in list(self.app.details_forms):
            if form is not self:
                form._place_sides()

    def _section_extents(self):
        top = self.sections_box.winfo_rooty()
        return [(t, f.winfo_rooty() - top, f.winfo_rooty() - top + f.winfo_height())
                for t, f in ((t, self.sections[t].frame) for t in self.order)
                if f.winfo_manager() == "pack"]

    def _move_section(self, title, index):
        order = [t for t in self.order if t != title]
        order.insert(index, title)
        self._save_layout(order, self.folded)

    def _section_toggled(self, sec):
        """A header was clicked: the section (or the notes) folds or opens everywhere."""
        folded = set(self.folded)
        (folded.add if sec.collapsed else folded.discard)(sec.title)
        self._save_layout(self.order, folded)

    def _save_layout(self, order, folded):
        """Remember the order and folds, and lay out every Hex details on screen."""
        self.app.settings.set("details_sections", {"order": list(order),
                                                   "folded": sorted(folded)})
        for form in list(self.app.details_forms):
            form.apply_layout()

    # ------------------------------------------------------------ targets
    def targets(self):
        grid = self.doc.view_set
        hexes = self.fixed if self.fixed is not None else self.app.selection.hexes
        return sorted((h for h in hexes if h in grid), key=lambda h: (h[1], h[0]))

    def retarget(self, hexes):
        self.fixed = list(hexes)
        self.refresh()

    def _cells(self, targets):
        return [self.doc.cells.get(h) or Cell() for h in targets]

    def _seal(self):
        self.doc.seal_history()

    # ------------------------------------------------------------ refresh
    def refresh(self):
        targets = self.targets()
        self._update_summary(targets)
        if bool(targets) != any(self.sections[t].frame.winfo_manager() == "pack"
                                for t in DETAILS_SECTIONS if t != "Coordinates"):
            self.apply_layout()   # the sections show only with hexes to edit
        self._place_sides()   # the notes only with hexes to edit
        if not targets:
            self.placeholder.configure(
                text="The hex this window was opened for is no longer in the grid."
                if self.fixed is not None else
                "Select a hex to see and edit its details. Ctrl+click, Ctrl+drag or "
                "Shift+drag selects several at once.")
            self.placeholder.pack(anchor="w", pady=(self.app.px(10), 0))
            return
        self.placeholder.pack_forget()
        cells = self._cells(targets)

        def common(attr):
            values = {getattr(c, attr) for c in cells}
            return (values.pop(), False) if len(values) == 1 else ("", True)

        self.name.load(*common("name"), hint=self._name_hint(targets))
        self.notes.load(*common("notes"))
        att, att_mixed = common("attachment")
        self.attachment.load(att, att_mixed)
        missing = att and not att_mixed and not is_url(att) and not os.path.exists(att)
        self.att_warning.configure(text=f"File not found: {att}" if missing else "")
        self._refresh_tags(targets, cells)
        self._refresh_fields(targets, cells)
        self._refresh_icons(targets, cells)
        self._refresh_links(targets, cells)

    def _name_hint(self, targets):
        """The placeholder the name box shows in grey: the hexes' shared placeholder."""
        names = {self.doc.placeholder(h)[0] for h in targets}
        return names.pop() if len(names) == 1 else ""

    def _toggle_more(self):
        settings = self.app.settings
        settings.set("details_more", not settings.get("details_more"))
        self.app.refresh_details()

    def _update_summary(self, targets):
        doc = self.doc
        more = []
        if not targets:
            lines = ["Nothing selected."]
        elif len(targets) == 1:
            h = targets[0]
            q, r = h
            pointy = doc.pointy
            col, row = axial_to_offset(q, r, pointy)
            color, src = doc.fill_info(h)
            cell = doc.cells.get(h)
            paint = cell.paint if cell else None
            color, paint = fill_label(color), fill_label(paint)
            shown = doc.source_label(src, h) or "default"
            n_in = sum(1 for n in hex_neighbors(h) if n in doc.grid_set)
            k = self.app.range_radius()
            in_range = sum(1 for x in hex_range(h, k) if x in doc.grid_set and x != h)
            style = self.app.coord_mode_var.get()
            lines = [f"Hex ({label_text(h, style, pointy).replace(',', ', ')})"]
            if doc.shared_note(h):   # a hex two or three big hexes share (7.21)
                lines.append(doc.shared_note(h))
            more = [
                f"axial    ({q}, {r})",
                f"cube     ({q}, {r}, {-q - r})",
                f"offset   ({col}, {row}) {'odd-r' if pointy else 'odd-q'}",
                f"paint    {paint or 'none'}",
                f"shown    {color or 'default'} ({shown})",
                f"neighbors {n_in} of 6 in grid",
                f"in range {in_range} within {k}",
            ]
        else:
            anchor = self.app.selection.anchor if self.fixed is None else None
            lines = [f"{len(targets)} hexes selected"]
            if anchor is not None and anchor in targets:
                lines.append(f"last clicked ({anchor[0]}, {anchor[1]})")
            lines.append("Edits apply to all of them.")
        self.readout.configure(text="\n".join(lines))
        self.summary.configure(text="\n".join(more))
        shown = bool(self.app.settings.get("details_more"))
        if more:
            self.more_btn.configure(text="Less" if shown else "More")
            # Before the text, so a narrow panel wraps the text, not the button (10.12).
            self.more_btn.pack(side="right", anchor="n", padx=self.app.px(6),
                               pady=self.app.px(5), before=self.readout)
        else:
            self.more_btn.pack_forget()
        if more and shown:
            self.summary.pack(fill="x", after=self._head)
        else:
            self.summary.pack_forget()

    # ------------------------------------------------------------ tags
    def _refresh_tags(self, targets, cells):
        doc = self.doc
        self.checklist.rebuild()
        n = len(cells)
        assigned, implied, ruled, inherited, colored, iconed = {}, set(), {}, {}, {}, {}
        pathed = {}
        sub = doc.has_above()   # its hexes may show their big hex's tags
        for h, c in zip(targets, cells):
            for t in c.tags:
                assigned[t] = assigned.get(t, 0) + 1
            if sub and not (c.tags or "tags" in c.own):
                for t in doc.hand_tags(h):
                    inherited[t] = inherited.get(t, 0) + 1
            for t in doc.color_tags(h):
                colored.setdefault(t, []).append(doc.swatch_label(doc.color_link(h)))
            for t in doc.icon_tags(h):   # from the hex's icons (8.10): one entry per hex
                iconed.setdefault(t, []).append(
                    [doc.palette_icon_label(i.id) for i in doc.icon_tag_sources(h, t)])
            for t in doc.path_tags(h):   # from paths crossing it or along it (9.12)
                pathed.setdefault(t, []).append(
                    [doc.path_label(p) for p in doc.path_tag_sources(h, t)])
            implied.update(doc.effective_tags(c, h))
            for t in c.keep + list(doc.auto.get(h, ())) + c.block:
                ruled.setdefault(t, []).append(doc.tag_state(h, t))
        self._rule_rows = {}
        above = doc.scale_name(doc.sheet.scale - 1) if sub else ""
        for tid in self.checklist.items():
            count = assigned.get(tid, 0)
            states = [x for x in ruled.get(tid, ()) if x in ("auto", "kept", "blocked")]
            label = ""   # what follows the name: "   route", "   from World"
            row_tags = ()
            if count == n:
                state = "on"
            elif count:
                state = "mixed"
            elif tid in inherited:
                # From the big hex: ticked, muted, with a note on hover.
                state = "on" if inherited[tid] == n else "mixed"
                row_tags = ("rule",)
                label += f"   from {above}"
                self._rule_rows[tid] = (
                    f"From the {above} hex one Scale up. This hex shows its big hex's tags "
                    "until it has its own; ticking or unticking a tag gives it its own copy.")
                states = []
            elif tid in colored and not states:
                # From the swatch the paint came from: ticked, muted, like a rule tag.
                state = "on" if len(colored[tid]) == n else "mixed"
                row_tags = ("rule",)
                label += "   color"
                names = ", ".join(f"\u201c{x}\u201d" for x in dict.fromkeys(colored[tid]))
                self._rule_rows[tid] = (f"From the color {names}. Right-click to block it "
                                        "on " + ("this hex." if n == 1 else "these hexes."))
            elif tid in iconed and not states:
                # From an icon on the hex (8.10): shown like a color tag.
                state = "on" if len(iconed[tid]) == n else "mixed"
                row_tags = ("rule",)
                label += "   icon"
                names = ", ".join(f"\u201c{x}\u201d" for x in
                                  dict.fromkeys(x for xs in iconed[tid] for x in xs))
                self._rule_rows[tid] = (f"From the icon {names}. Right-click to block it on "
                                        + ("this hex." if n == 1 else "these hexes."))
            elif tid in pathed and not states:
                # From a path (9.12): shown like a color tag.
                state = "on" if len(pathed[tid]) == n else "mixed"
                row_tags = ("rule",)
                label += "   route"
                names = ", ".join(f"\u201c{x}\u201d" for x in
                                  dict.fromkeys(x for xs in pathed[tid] for x in xs))
                self._rule_rows[tid] = (f"From the route {names}. Right-click to block it on "
                                        + ("this hex." if n == 1 else "these hexes."))
            elif states and all(x == "blocked" for x in states):
                state, row_tags = "blocked", ("blocked",)
                label += "   blocked"
            elif states:
                state = "kept" if all(x == "kept" for x in states) else "auto"
                row_tags = ("rule",)
                label += "   kept" if state == "kept" else "   auto"
            elif tid in implied:
                state = "implied"
            else:
                state = "off"
            if states and count < n:
                self._rule_rows[tid] = self._rule_tip(tid, states, n)
            self.checklist.set_row(tid, state, label, row_tags)
            if (count or states or tid in inherited or tid in colored or tid in iconed
                    or tid in pathed):
                self.checklist.open_to(tid)
        notes = []
        if any(x in ("auto", "kept", "blocked") for xs in ruled.values() for x in xs):
            notes.append("Right-click a rule tag to keep or block it on "
                         + ("this hex." if n == 1 else "these hexes."))
        if inherited:
            notes.append(f"Tags marked \u201cfrom {above}\u201d come from the big hex.")
        if colored:
            notes.append("Tags marked \u201ccolor\u201d come with the paint's swatch.")
        if iconed:
            notes.append("Tags marked \u201cicon\u201d come with an icon on the hex.")
        if pathed:
            notes.append("Tags marked \u201croute\u201d come with a route through or along it.")
        self.rule_note.configure(text=" ".join(notes))
        self._refresh_tag_buttons()
        own = sub and any(c.own or c.tags or c.paint is not None for c in cells)
        if own != self._inherit_shown:
            self._inherit_shown = own
            if own:
                self.inherit_btn.pack(anchor="w", pady=(self.app.px(4), 0),
                                      after=self.rule_note)
            else:
                self.inherit_btn.pack_forget()

    def _refresh_tag_buttons(self):
        """The tag buttons work in Paint only; elsewhere they are greyed, with the note
        Annotate gives for the tag library."""
        library = self.doc.allows(EDIT_LIBRARY)
        chosen = self._chosen_tag() is not None
        for i, btn in enumerate(self.tag_buttons):
            btn.state(["!disabled"] if library and (i == 0 or chosen) else ["disabled"])
        if library:
            self.library_note.pack_forget()
        else:
            self.library_note.configure(text=blocked_message(self.app.mode, EDIT_LIBRARY))
            self.library_note.pack(anchor="w", after=self.rule_note)

    def _chosen_tag(self):
        return self.checklist.chosen()

    def _new_tag(self, child):
        if not self.doc.allows(EDIT_LIBRARY):
            self.app.explain_blocked(EDIT_LIBRARY)
            return
        parent = self._chosen_tag() if child else None
        if child and parent is None:
            return
        tid = self.app.tag_panel.new_tag(parent, window=self.winfo_toplevel(),
                                         hexes=self.targets())
        if tid in self.doc.tags:
            self.refresh()
            self._choose_row(tid)

    def _manage(self, what, tid=None):
        """Rename, edit, move (change parent) or delete a tag, as the Tags panel does."""
        tid = tid or self._chosen_tag()
        if tid is None:
            return
        if not self.doc.allows(EDIT_LIBRARY):
            self.app.explain_blocked(EDIT_LIBRARY)
            return
        panel, window = self.app.tag_panel, self.winfo_toplevel()
        {"rename": panel.rename, "edit": panel.edit, "move": panel.change_parent,
         "delete": panel.delete}[what](tid, window=window)
        if tid in self.doc.tags:
            self._choose_row(tid)

    def _choose_row(self, tid):
        self.checklist.choose(tid)
        self._refresh_tag_buttons()

    def _inherit_again(self):
        targets = self.targets()
        if targets:
            self.doc.inherit_again(targets)

    def _rule_tip(self, tid, states, n):
        """Tooltip for a rule tag's row: which rule adds it, and any override."""
        rules = self.doc.rules_adding(tid)
        if not rules and all(x == "blocked" for x in states):
            return "Blocked: the paint's color would add it."
        names = ", ".join(f"\u201c{r.name}\u201d" for r in rules) or "a rule that no longer exists"
        if all(x == "blocked" for x in states):
            text = f"Blocked: rule {names} would add it."
        elif all(x == "kept" for x in states):
            text = f"Kept from rule {names}, even if the rule stops matching."
        else:
            text = f"Added by rule {names}."
        if n > 1:
            text += f" ({len(states)} of {n} selected hexes)"
        return text

    def _on_tag_menu(self, e):
        tree = self.tag_tree
        tid = tree.identify_row(e.y)
        targets = self.targets()
        if not tid or not targets or tid not in self.doc.tags:
            return "break"
        doc = self.doc
        self._choose_row(tid)
        states = {doc.tag_state(h, tid) for h in targets}
        menu = tk.Menu(tree, tearoff=False)
        if states & {"auto", "kept", "blocked", "color", "icon", "path"} \
                and not doc.rules_adding(tid):
            # A tag from the paint's swatch, an icon (8.10) or a route (9.12): it can only
            # be blocked here, or let back.
            src = "icon" if any(tid in doc.palette_icon_tags(i.link) for h in targets
                                for i in (doc.cells[h].icons if h in doc.cells else ())) \
                else "route" if any(tid in doc.path_style_tags(p.style) for h in targets
                                   for p in doc.paths_at(h)) else "color"
            menu.add_command(label=f"Block on this hex (its {src} doesn't add it here)",
                             command=lambda: self._override(tid, "block"),
                             state="disabled" if states == {"blocked"} else "normal")
            menu.add_command(label=f"Let its {src} add it again",
                             command=lambda: self._override(tid, None),
                             state="normal" if "blocked" in states else "disabled")
            menu.add_separator()
        elif states & {"auto", "kept", "blocked", "color", "icon", "path"}:
            menu.add_command(label="Keep (stays even if the rule stops matching)",
                             command=lambda: self._override(tid, "keep"),
                             state="disabled" if states == {"kept"} else "normal")
            menu.add_command(label="Block (the rule never adds it here)",
                             command=lambda: self._override(tid, "block"),
                             state="disabled" if states == {"blocked"} else "normal")
            menu.add_command(label="Let the rules decide",
                             command=lambda: self._override(tid, None),
                             state="disabled" if states <= {"auto", None} else "normal")
            menu.add_separator()
        # Managing the tag itself, as in the Tags panel (Paint only).
        on = "normal" if doc.allows(EDIT_LIBRARY) else "disabled"
        menu.add_command(label="New top-level tag...", command=lambda: self._new_tag(False),
                         state=on)
        menu.add_command(label=f"New child tag under \u201c{doc.tags[tid].name}\u201d...",
                         command=lambda: self._new_tag(True), state=on)
        menu.add_command(label="Rename...", command=lambda: self._manage("rename", tid),
                         state=on)
        menu.add_command(label="Edit tag...", command=lambda: self._manage("edit", tid),
                         state=on)
        menu.add_command(label="Change parent...", command=lambda: self._manage("move", tid),
                         state=on)
        menu.add_command(label="Delete...", command=lambda: self._manage("delete", tid),
                         state=on)
        try:
            menu.tk_popup(e.x_root, e.y_root)
        finally:
            menu.grab_release()
        return "break"

    def _override(self, tid, mode):
        targets = self.targets()
        if targets:
            self.doc.set_rule_override(targets, tid, mode)

    def _on_tag_toggle(self, tid):
        """A click or Space on a checklist row (it is the chosen row now)."""
        self._refresh_tag_buttons()
        self._toggle_tag(tid)

    def _toggle_tag(self, tid):
        targets = self.targets()
        if not targets or tid not in self.doc.tags:
            return
        # A small hex's tags may be its big hex's: what it shows is what counts.
        if all(tid in self.doc.hand_tags(h) for h in targets):
            self.doc.unassign_tag(targets, tid, label="Untag hexes")
        else:
            self.doc.assign_tag(targets, tid, label="Tag hexes")

    # ------------------------------------------------------------ fields
    def _refresh_fields(self, targets, cells):
        doc = self.doc
        per_cell = [doc.cell_fields(c, h) for h, c in zip(targets, cells)]
        shared_ids = set.intersection(*[{f.id for f, _ in fl} for fl in per_cell])
        fields = [(f, o) for f, o in per_cell[0] if f.id in shared_ids]
        others = len(set().union(*[{f.id for f, _ in fl} for fl in per_cell])) - len(shared_ids)
        # The standard fields (9.10) show when every hex picked has them.
        standard = [doc.standard_fields(h) for h in targets]
        std = all(standard)
        sig = (std,) + tuple((f.id, f.name, f.type, tuple(f.options), o) for f, o in fields)
        if sig != self._field_sig:
            self._field_sig = sig
            self._build_fields(fields, len(targets), std)
        if std:
            for i, f in enumerate(STANDARD_FIELDS):
                self._load_standard(f, targets, [s[i] for s in standard])
        for f, _owner in fields:
            values = [c.fields.get(f.id) for c in cells]
            mixed = any(v != values[0] for v in values)
            self._field_widgets[f.id].load(values[0], mixed)
        if not fields and not std:
            note = "No fields yet. Tags with fields add them here."
        else:
            note = ""
        if others:
            note = (note + " " if note else "") + \
                f"{others} more field{'s' if others != 1 else ''} not shared by all selected hexes."
        self.fields_note.configure(text=note)

    def _load_standard(self, fdef, targets, rows):
        """Show a standard field's value for the hexes picked: rows are their
        (FieldDef, value, own). A value from their tags is grey in the box (Elevation)
        or plain (Obstructed View?); their own shows as typed, with x to take it away."""
        values = [v for _f, v, _own in rows]
        owns = [own for _f, _v, own in rows]
        mixed = any(v != values[0] for v in values)
        widget = self._field_widgets[fdef.id]
        if fdef.type == "bool":
            widget.load(values[0], mixed)
        elif any(owns):
            widget.load(values[0], mixed or not all(owns))
        else:
            widget.bound.load("", False, MIXED if mixed else format_field_value(fdef, values[0]))
        clear = self._standard_clear[fdef.id]
        if any(owns):
            clear.grid()
        else:
            clear.grid_remove()
        doc = self.doc
        get = doc.tags_elevation if fdef.id == "f_elevation" else doc.tags_obstructed
        froms = [get(h) for h in targets]
        if all(src is None for _v, src in froms):
            where = "Its tags give none."
        elif len(set(froms)) == 1:
            value, src = froms[0]
            where = f"Its tags give {format_field_value(fdef, value)} (from {doc.tags[src].name})."
        else:
            where = "Their tags give different values."
        self._standard_tips[fdef.id] = where + (
            " Set here: x goes back to the tags'." if any(owns) else
            (" Type another to give it its own." if fdef.type != "bool" else
             " Tick or untick it to give it its own."))

    def _build_fields(self, fields, n_targets, std=False):
        px = self.app.px
        for w in self.fields_frame.winfo_children():
            w.destroy()
        self._field_widgets = {}
        self._standard_clear, self._standard_tips = {}, {}
        g = self.fields_frame
        # In a narrow panel the boxes get narrower and the names wrap (10.12).
        g.columnconfigure(1, weight=1)
        row = 0
        if std:
            head = ttk.Label(g, text="Standard fields", style="Hint.TLabel")
            head.grid(row=row, column=0, columnspan=3, sticky="w", pady=(px(4), 0))
            tip(head, STANDARD_HELP, wrap=px(380))
            row += 1
            for f in STANDARD_FIELDS:
                label = ttk.Label(g, text=f.name)
                label.grid(row=row, column=0, sticky="w", padx=(0, px(8)), pady=px(2))
                widget = FieldWidget(g, self, f, standard=True)
                widget.grid(row=row, column=1)
                self._field_widgets[f.id] = widget
                clear = ttk.Button(g, text="x", width=2, style="Small.TButton", takefocus=0,
                                   command=lambda fid=f.id: self.doc.set_standard(
                                       self.targets(), fid, None, merge=False))
                clear.grid(row=row, column=2, padx=(px(4), 0))
                self._standard_clear[f.id] = clear
                text = (lambda fid=f.id: STANDARD_TIPS[fid] + ". " + self._standard_tips[fid])
                for w in (label, widget.widget):
                    tip(w, text, wrap=px(380))
                tip(clear, lambda fid=f.id: "Take this hex's own value away: " +
                    self._standard_tips[fid].split(" Set here")[0], wrap=px(380))
                row += 1
        last_owner = object()
        for f, owner in fields:
            if owner != last_owner:
                last_owner = owner
                # A tag's fields under its path; the map's field rules (11.08) under
                # the hexes they reach; a hex's own under "This hex only".
                title = field_rule_text(self.doc, owner) if isinstance(owner, FieldRule) \
                    else self.doc.path(owner) if owner else \
                    ("This hex only" if n_targets == 1 else "These hexes only")
                if isinstance(owner, FieldRule):   # with Edit... beside it (11.09)
                    head = ttk.Frame(g)
                    head.grid(row=row, column=0, columnspan=3, sticky="ew", pady=(px(4), 0))
                    edit = ttk.Button(head, text="Edit...", style="Small.TButton", takefocus=0,
                                      command=lambda fid=f.id: self._edit_rule_field(fid))
                    edit.pack(side="right", padx=(px(4), 0))
                    tip(edit, "Change this field and the hexes it goes on")
                    label = ttk.Label(head, text=title, style="Hint.TLabel", justify="left")
                    label.pack(side="left", anchor="w")
                    label.wraps_in_row = True   # beside its button, it wraps (10.12)
                else:
                    ttk.Label(g, text=title, style="Hint.TLabel").grid(
                        row=row, column=0, columnspan=3, sticky="w", pady=(px(4), 0))
                row += 1
            ttk.Label(g, text=f.name).grid(row=row, column=0, sticky="w", padx=(0, px(8)),
                                           pady=px(2))
            widget = FieldWidget(g, self, f)
            widget.grid(row=row, column=1)
            self._field_widgets[f.id] = widget
            if owner is None or isinstance(owner, FieldRule):
                rule = owner is not None
                x = ttk.Button(g, text="x", width=2, style="Small.TButton", takefocus=0,
                               command=(lambda fid=f.id: self._remove_rule_field(fid)) if rule
                               else (lambda fid=f.id: self._remove_local_field(fid)))
                x.grid(row=row, column=2, padx=(px(4), 0))
                tip(x, "Remove this field: from the hexes picked, or from every hex it was "
                    "given to" if rule else "Remove this field")
            row += 1
        fit_panel([g], px(4))

    def _add_local_field(self):
        targets = self.targets()
        if not targets:
            return
        got = HexFieldDialog(self, self.app, targets).show()
        if got is not None:
            fdef, reach, tags, level = got
            self.doc.add_hex_field(targets, fdef, reach, tags, level)

    def _remove_local_field(self, fid):
        self.doc.remove_local_field(self.targets(), fid)

    def _edit_rule_field(self, fid):
        """Change a field the map gives other hexes (11.09): the Edit hex field window."""
        rule = self.doc.field_rule(fid)
        if rule is None:
            return
        got = HexFieldDialog(self, self.app, self.targets(), rule).show()
        if got is not None:
            fdef, reach, tags, level = got
            self.doc.set_field_rule(fid, fdef, reach, tags, level)

    def _remove_rule_field(self, fid):
        """A field the map gave other hexes too (11.08): off every hex, or these only."""
        targets = self.targets()
        rule = self.doc.field_rule(fid)
        if not targets or rule is None:
            return
        got = ask_remove_field(self, self.app.px, rule.field.name, len(targets))
        if got is not None:
            self.doc.remove_hex_field(targets, fid, everywhere=got == "every")

    # ------------------------------------------------------------ icons
    def _refresh_icons(self, targets, cells):
        lb = self.icon_list
        keep = self._selected_row()
        lb.delete(0, "end")
        self._icon_ids, self._icon_rows = [], []
        single = len(targets) == 1
        for b in self.icon_buttons:
            b.state(["!disabled"] if single else ["disabled"])
        if not single:
            self.icons_note.configure(text="Select a single hex to edit its icons.")
            return
        for icon in reversed(cells[0].icons):
            lb.insert("end", icon.label())
            self._icon_ids.append(icon.id)
            self._icon_rows.append((icon.id, False, False))
        # Then, muted, what its tags and swatch give it, top first (11.15), those taken
        # off it saying so (11.16).
        h = targets[0]
        inherited = self.doc.inherited_icons(h)
        for icon, src, tag in reversed(inherited):
            off = self.doc.icon_hidden(h, icon)
            where = f"tag {self.doc.tags[tag].name}" if src == "tag" else "color"
            lb.insert("end", f"{icon.label()} (from {where}{', taken off' if off else ''})")
            lb.itemconfigure("end", foreground=theme.MUTED)
            self._icon_rows.append((icon.id, True, off))
        for i, row in enumerate(self._icon_rows):
            if keep is not None and row[:2] == keep[:2]:
                lb.selection_set(i)
        self._sync_icon_buttons()
        self.icons_note.configure(text="" if cells[0].icons or inherited else
                                  "No icons. Use the Icon Tool "
                                  f"({self.app.shortcut_text('tool.stamp') or 'no key'}), "
                                  "drag one from its strip, or Edit icons.")

    def _selected_row(self):
        """(icon id, inherited?, taken off?) of the chosen row, or None."""
        sel = self.icon_list.curselection()
        if sel and sel[0] < len(self._icon_rows):
            return self._icon_rows[sel[0]]
        return None

    def _sync_icon_buttons(self):
        row = self._selected_row()
        inherited = row is not None and row[1]
        self.delete_icon_button.configure(
            text="Bring back" if inherited and row[2] else "Delete")
        if len(self.targets()) == 1:
            for b in self.icon_buttons[1:3]:   # Up and Down: the hex's own icons only
                b.state(["disabled"] if inherited else ["!disabled"])

    def _delete_icon_tip(self):
        row = self._selected_row()
        if row is not None and row[1]:
            return ("Show this icon on this hex again" if row[2] else
                    "Take this icon off this hex only: its tag, swatch and color stay")
        return "Delete the chosen icon from this hex"

    # ------------------------------------------------------------ links
    def _refresh_links(self, targets, cells):
        lb = self.link_list
        lb.delete(0, "end")
        single = len(targets) == 1
        # The hex's links (Link values): each line in its marker's color.
        self._link_ends = list(cells[0].links) if single else []
        for i, link in enumerate(self._link_ends):
            lb.insert("end", self.app.link_line(link))
            lb.itemconfigure(i, foreground=link.color or LINK_MARK)
        if not single:
            text = "Select a single hex to give it a portal."
        elif any(not link.can_go for link in self._link_ends):
            text = ("Go (or double-click) goes through a portal. \"Portal from\" is a "
                    "one-way portal from that hex to this one: it can't be used from here.")
        elif self._link_ends:
            text = "Go (or double-click) goes to the hex at the portal's other end."
        else:
            text = ("A portal joins this hex to another, on this Level or another: stairs, "
                    "a cave mouth, a magic gate.")
        self.links_note.configure(text=text)
        self._sync_link_buttons()

    def _sync_link_buttons(self):
        """Link... needs one hex; Go, Marker... and Remove need a link (Go one that can be
        followed from this hex)."""
        link = self._selected_link()
        single = len(self.targets()) == 1
        for b, ok in zip(self.link_buttons, (single, link is not None and link.can_go,
                                             link is not None, link is not None)):
            b.state(["!disabled"] if ok else ["disabled"])

    def _selected_link(self):
        sel = self.link_list.curselection()
        if sel and sel[0] < len(self._link_ends):
            return self._link_ends[sel[0]]
        return self._link_ends[0] if len(self._link_ends) == 1 else None

    def _add_link(self):
        targets = self.targets()
        if len(targets) != 1:
            return
        h = targets[0]
        got = LinkDialog(self, self.app, h).show()
        if got is None:
            return
        end, way = got
        here = (self.doc.sheet.layer, h)
        # A one-way link "from the chosen one to this hex" starts at the far end.
        a, b = (end, here) if way == LINK_IN else (here, end)
        try:
            if not self.doc.add_link(a, b, one_way=way != LINK_BOTH):
                self.app.flash_status("Those hexes have a portal between them already.")
        except TagError as exc:
            self.app.flash_status(str(exc))

    def _follow_link(self):
        link = self._selected_link()
        if link is None:
            return
        if not link.can_go:
            self.app.flash_status(f"This one-way portal goes from {self.app.link_text(link.end)} "
                                  "to here: it can't be used from this hex.")
            return
        self.app.follow_link(link.end)

    def _edit_marker(self):
        targets, link = self.targets(), self._selected_link()
        if len(targets) != 1 or link is None:
            return
        got = MarkerDialog(self, self.app, MARKER_ONE_TITLE, link.shape or MARKER_DEFAULT["shape"],
                           link.color or LINK_MARK, link.way, note=MARKER_ONE_NOTE).show()
        if got is not None:
            self.doc.set_link_marker((self.doc.sheet.layer, targets[0]), link.end, got["shape"],
                                     got["color"])

    def _remove_link(self):
        targets, link = self.targets(), self._selected_link()
        if len(targets) == 1 and link is not None:
            self.doc.remove_link((self.doc.sheet.layer, targets[0]), link.end)

    def _selected_icon(self):
        sel = self.icon_list.curselection()
        if sel and sel[0] < len(self._icon_ids):
            return self._icon_ids[sel[0]]
        return None

    def _edit_icons(self):
        targets = self.targets()
        if len(targets) == 1:
            self.app.open_icon_editor(targets[0])
            iid = self._selected_icon()
            if iid and self.app.icon_editor is not None:
                self.app.icon_editor.selected = iid
                self.app.icon_editor.refresh()

    def _move_icon(self, delta):
        targets, iid = self.targets(), self._selected_icon()
        if len(targets) == 1 and iid:
            self.doc.move_icon(targets[0], iid, delta)

    def _delete_icon(self):
        targets, row = self.targets(), self._selected_row()
        if len(targets) != 1 or row is None:
            return
        iid, inherited, off = row
        if inherited:   # off this hex only, or back (11.16)
            self.doc.hide_inherited_icon(targets[0], iid, not off)
        else:
            self.doc.remove_icons([(targets[0], iid)])

    # ------------------------------------------------------------ simple values
    def _set_name(self, value):
        self.doc.set_name(self.targets(), value)

    def _set_notes(self, value):
        self.doc.set_notes(self.targets(), value)

    def _set_attachment(self, value):
        self.doc.set_attachment(self.targets(), value)

    def _browse(self):
        targets = self.targets()
        if not targets:
            return
        path = filedialog.askopenfilename(parent=self, title="Attach a file")
        if path:
            self.doc.set_attachment(targets, os.path.normpath(path), merge=False)

    def _clear_attachment(self):
        self.doc.set_attachment(self.targets(), "", merge=False)

    def _open(self):
        self.app.open_attachment(self.attachment.var.get().strip()
                                 if not self.attachment.mixed else "")

    def _pop_out(self):
        targets = self.targets()
        if targets:
            self.app.open_details_window(targets)


def join_or(names):
    """ "a", "a or b", "a, b or c"."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]


def field_rule_text(doc, rule):
    """The hexes a field rule (11.08) reaches, as Hex details heads its field: "Every
    painted hex" or "Hexes with forest or hills", then " on Surface" for one Level."""
    if rule.reach == FIELD_ALL:
        text = "Every painted hex"
    else:
        names = [doc.tags[t].name for t in rule.tags if t in doc.tags]
        text = "Hexes with " + (join_or(names) if names else "missing tags")
    lv = doc.level(rule.level) if rule.level is not None else None
    return text + (f" on {lv.name}" if lv is not None else "")


class FieldWidget:
    """The input for one field, matching its type. A standard field's (9.10) gives the
    hexes their own value (Document.set_standard): emptying its box, or ticking it back
    to what the tags say, makes them follow their tags again."""

    def __init__(self, parent, form, fdef, standard=False):
        self.form = form
        self.fdef = fdef
        self.standard = standard
        self._loading = False
        t = fdef.type
        if t == "bool":
            self.var = tk.IntVar(value=0)
            self.widget = ttk.Checkbutton(parent, variable=self.var, command=self._toggled,
                                          takefocus=0)
        elif t == "choice":
            self.var = tk.StringVar()
            self.widget = ttk.Combobox(parent, textvariable=self.var, state="readonly",
                                       values=[""] + list(fdef.options), width=20)
            self.widget.bind("<<ComboboxSelected>>", self._picked)
        else:
            self.bound = BoundEntry(parent, self._typed, form._seal, width=20,
                                    parse=parse_number if t == "number" else None)
            self.bound.hint_font = form.app.fonts.italic
            self.widget = self.bound.entry

    def grid(self, row, column):
        sticky = "w" if self.fdef.type == "bool" else "ew"
        self.widget.grid(row=row, column=column, sticky=sticky, pady=self.form.app.px(2))

    def load(self, value, mixed):
        t = self.fdef.type
        if t == "bool":
            self.var.set(1 if value and not mixed else 0)
            self.widget.state(["alternate"] if mixed else ["!alternate"])
        elif t == "choice":
            self.var.set(MIXED if mixed else ("" if value is None else str(value)))
        else:
            text = format_number(value) if t == "number" and value is not None else \
                ("" if value is None else str(value))
            self.bound.load(text, mixed)

    def _set(self, value, merge):
        doc, targets = self.form.doc, self.form.targets()
        if not self.standard:
            doc.set_field(targets, self.fdef.id, value, merge=merge)
        elif self.fdef.type == "bool":
            doc.set_standard(targets, self.fdef.id, value, merge=merge, drop_same=True)
        else:
            doc.set_standard(targets, self.fdef.id, value, merge=merge)

    def _toggled(self):
        self.widget.state(["!alternate"])
        self._set(bool(self.var.get()), merge=False)

    def _picked(self, e):
        self.widget.selection_clear()
        value = self.var.get()
        self._set(value or None, merge=False)

    def _typed(self, text):
        if self.fdef.type == "number":
            try:
                value = parse_number(text)
                if self.standard and value is not None and value != int(value):
                    raise ValueError("an elevation is a whole number")
            except ValueError:
                self.widget.configure(style="Invalid.TEntry")
                return
            self.widget.configure(style="TEntry")
            self._set(value, merge=True)
        else:
            self._set(text if text else None, merge=True)


class DetailsWindow(tk.Toplevel):
    """The pop-up details window with a large notes editor."""

    def __init__(self, app, targets):
        super().__init__(app.root)
        self.app = app
        self.configure(bg=theme.PANEL)
        px = app.px
        self.minsize(px(640), px(480))
        outer = ttk.Frame(self, padding=(px(16), px(12)))
        outer.pack(fill="both", expand=True)
        # Close stays in view under the part that scrolls.
        foot = ttk.Frame(outer)
        foot.pack(side="bottom", fill="x", pady=(px(10), 0))
        ttk.Button(foot, text="Close", command=self.close).pack(side="right")
        self.scroll = ScrollableFrame(outer, theme.PANEL, (0, 0, px(6), 0), stretch=True)
        self.scroll.pack(fill="both", expand=True)
        self.form = DetailsForm(self.scroll.inner, app, big=True, targets=targets)
        self.form.pack(fill="both", expand=True)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        app.bind_shortcuts(self)
        self.update_title()
        height = min(px(760), int(app.root.winfo_screenheight() * 0.85))
        center_window(self, app.root, (px(860), height))

    def retarget(self, targets):
        self.form.retarget(targets)
        self.update_title()
        self.deiconify()
        self.lift()

    def update_title(self):
        targets = self.form.targets()
        if len(targets) == 1:
            h = targets[0]
            name = self.app.doc.hex_title(h)[0]
            self.title(f"{name} ({h[0]}, {h[1]}) - Hex details")
        else:
            self.title(f"{len(targets)} hexes - Hex details")

    def refresh(self):
        self.form.refresh()
        self.update_title()

    def close(self):
        self.app.doc.seal_history()
        self.app.details_window = None
        self.destroy()

