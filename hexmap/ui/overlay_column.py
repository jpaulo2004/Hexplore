"""The panels over the map in Annotate and Showcase.

The side panels are hidden in those modes, so these panels carry what they did: a
Find bar (search, tag highlighting, "Dim others" and a list of matches) and the
selected hex's details: a read-only card in Showcase, the editable details form in
Annotate. Each floats on its own (7.25): dragged by its header, kept inside the map
and remembered. At their default places they stand at the top right, the details
below the Find bar.
"""

import math
import tkinter as tk
from tkinter import ttk

from ..modes import ANNOTATE, PAINT, SHOWCASE
from .details import DetailsForm
from .find_panel import MAX_RESULTS, fill_results
from .floating import Floater
from .hover import sample_canvas
from .tips import SECTION_TIPS, apply_tips
from .widgets import ScrollableFrame, Tooltip, make_listbox, make_text, take_typing
from . import theme

WIDTH = 370      # design pixels


class FindBar(ttk.Frame):
    """Search and tag highlighting over the map. It shares the Find panel's search
    text, tag filter and "Dim others", so a search carries across the modes."""

    def __init__(self, parent, app, on_resize):
        px = app.px
        super().__init__(parent, padding=(px(12), px(8), px(12), px(10)))
        self.app = app
        self.find = app.find
        self.on_resize = on_resize
        self.results = []
        self.index = -1
        self._tag_vars = []

        self.entry = ttk.Entry(self, textvariable=self.find.search_var)
        self.entry.pack(fill="x", pady=(0, px(6)))
        self.entry.bind("<Return>", lambda e: self.step(1))
        self.entry.bind("<Escape>", self._escape)

        row = ttk.Frame(self)
        row.pack(fill="x")
        self.tags_button = ttk.Menubutton(row, text="Tags", takefocus=0)
        self.tag_menu = tk.Menu(self.tags_button, tearoff=False, postcommand=self._fill_tags)
        self.tags_button.configure(menu=self.tag_menu)
        self.tags_button.pack(side="left")
        ttk.Checkbutton(row, text="Dim others", variable=app.dim_var, command=self.find.run,
                        takefocus=0).pack(side="left", padx=(px(10), 0))
        ttk.Checkbutton(row, text="Highlight", variable=app.highlight_var,
                        command=self.find.run, takefocus=0).pack(side="left", padx=(px(8), 0))
        ttk.Button(row, text="Clear", style="Small.TButton", takefocus=0,
                   command=self.find.clear).pack(side="right")

        nav = ttk.Frame(self)
        nav.pack(fill="x", pady=(px(6), 0))
        self.count = ttk.Label(nav, text="", style="Muted.TLabel")
        self.count.pack(side="left")
        self.next_button = ttk.Button(nav, text="Next", style="Small.TButton", takefocus=0,
                                      command=lambda: self.step(1))
        self.next_button.pack(side="right")
        self.prev_button = ttk.Button(nav, text="Prev", style="Small.TButton", takefocus=0,
                                      command=lambda: self.step(-1))
        self.prev_button.pack(side="right", padx=(0, px(4)))

        self.list_frame = ttk.Frame(self)
        self.result_list = make_listbox(self.list_frame, app.fonts, height=6, selectmode="browse")
        sb = ttk.Scrollbar(self.list_frame, orient="vertical", command=self.result_list.yview)
        self.result_list.configure(yscrollcommand=sb.set)
        self.result_list.pack(side="left", fill="x", expand=True)
        sb.pack(side="right", fill="y")
        self.result_list.bind("<<ListboxSelect>>", self._on_pick)
        self._fill([])

    def focus(self):
        take_typing(self.entry)

    def _escape(self, e):
        self.app.map_view.canvas.focus_set()   # back to the map, where Esc works as usual
        return "break"

    def _fill_tags(self):
        m = self.tag_menu
        m.delete(0, "end")
        chosen = set(self.find.selected_tags())
        self._tag_vars = []
        choices = self.find.tag_choices()
        if not choices:
            m.add_command(label="No tags are used in this map yet", state="disabled")
        for tid, path in choices:
            var = tk.BooleanVar(value=tid in chosen)
            self._tag_vars.append(var)   # Tk forgets variables nobody holds
            m.add_checkbutton(label=path, variable=var,
                              command=lambda t=tid, v=var: self.find.set_tag(t, v.get()))

    def show_results(self, results):
        self._fill(results)
        self.on_resize()

    def _fill(self, results):
        self.results = list(results)
        self.index = -1
        fill_results(self.result_list, self.find, self.results[:MAX_RESULTS])
        self.count.configure(text=self.find.count_text() or "Type to search, or pick tags.")
        n_tags = len(self.find.selected_tags())
        self.tags_button.configure(text=f"Tags ({n_tags})" if n_tags else "Tags")
        state = ["!disabled"] if self.results else ["disabled"]
        for b in (self.prev_button, self.next_button):
            b.state(state)
        if self.results:
            self.list_frame.pack(fill="x", pady=(self.app.px(6), 0))
        else:
            self.list_frame.pack_forget()

    def step(self, delta):
        """Go to the next (or previous) match: select it and center the map on it."""
        if not self.results:
            return
        shown = min(len(self.results), MAX_RESULTS)
        self.index = (self.index + delta) % shown
        self.result_list.selection_clear(0, "end")
        self.result_list.selection_set(self.index)
        self.result_list.see(self.index)
        self.app.go_to_hex(self.results[self.index])

    def _on_pick(self, e):
        sel = self.result_list.curselection()
        if sel and sel[0] < len(self.results):
            self.index = sel[0]
            self.app.go_to_hex(self.results[sel[0]])


class ShowcaseCard(ttk.Frame):
    """The selected hex's full details, read-only: name, coordinates, tags, field
    values, icons, the attachment (which can be opened) and the whole notes."""

    def __init__(self, parent, app):
        px = app.px
        super().__init__(parent, padding=(px(14), px(8), px(12), px(12)))
        self.app = app
        self.target = None
        wrap = px(WIDTH - 50)
        self.title = ttk.Label(self, text="", style="Big.TLabel", wraplength=wrap,
                               justify="left")
        self.title.pack(anchor="w")
        self.coords = ttk.Label(self, style="Hint.TLabel")
        self.note = ttk.Label(self, style="Hint.TLabel", wraplength=wrap, justify="left")
        # The routes and portals, as the hover window lists them (11.06).
        self.routes_frame = ttk.Frame(self)
        self.portals_frame = ttk.Frame(self)
        self.tags_frame = ttk.Frame(self)   # one row per tag; rule tags get a badge
        self.body = ttk.Label(self, wraplength=wrap, justify="left")
        self.attach_row = ttk.Frame(self)
        self.attachment = ttk.Label(self.attach_row, wraplength=wrap - px(60), justify="left")
        self.attachment.pack(side="left", anchor="w")
        ttk.Button(self.attach_row, text="Open", style="Small.TButton", takefocus=0,
                   command=self._open).pack(side="right")
        self.notes_label = ttk.Label(self, text="Notes", style="Sub.TLabel")
        self.notes_frame = ttk.Frame(self)
        self.notes = make_text(self.notes_frame, app.fonts, height=4, width=36)
        sb = ttk.Scrollbar(self.notes_frame, orient="vertical", command=self.notes.yview)
        self.notes.configure(yscrollcommand=sb.set, state="disabled")
        self.notes.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def show(self, h, count):
        """Fill the card for hex `h`; `count` is how many hexes are selected."""
        app = self.app
        self.target = h
        title, named, lines, coords = app.describe_hex(h, brief=False, with_tags=False,
                                                       with_links=False)
        cell = app.doc.cells.get(h)
        notes = cell.notes if cell is not None else ""
        attachment = cell.attachment if cell is not None else ""
        for w in (self.coords, self.note, self.routes_frame, self.portals_frame,
                  self.tags_frame, self.body, self.attach_row, self.notes_label,
                  self.notes_frame):
            w.pack_forget()
        px = app.px
        # A placeholder name (nothing typed) is muted and italic.
        self.title.configure(text=title, foreground="" if named else theme.MUTED,
                             font=app.fonts.big_italic if not named else app.fonts.big)
        self.coords.configure(text=coords)
        self.coords.pack(anchor="w", pady=(px(2), 0))
        if count > 1:
            self.note.configure(text=f"{count} hexes selected. This is the last one clicked.")
            self.note.pack(anchor="w", pady=(px(4), 0))
        # After the coordinates, as in the hover window: its routes, then its portals.
        if self._show_routes(app.route_lines(h)):
            self.routes_frame.pack(anchor="w", fill="x", pady=(px(8), 0))
        if self._show_portals(app.portal_lines(h)):
            self.portals_frame.pack(anchor="w", fill="x", pady=(px(8), 0))
        rows = app.tag_rows(h)
        self._show_tags(rows)
        if rows:
            self.tags_frame.pack(anchor="w", fill="x", pady=(px(8), 0))
        if lines:
            self.body.configure(text="\n".join(lines))
            self.body.pack(anchor="w", fill="x", pady=(px(4) if rows else px(8), 0))
        if attachment:
            self.attachment.configure(text="Attachment: " + attachment)
            self.attach_row.pack(fill="x", pady=(px(8), 0))
        if notes:
            # As tall as the notes need, within reason; the column shrinks it further
            # when the screen is short, and the notes then scroll.
            rows = sum(max(1, math.ceil(len(line) / 40)) for line in notes.split("\n"))
            self.notes.configure(state="normal", height=max(2, min(16, rows)))
            self.notes.delete("1.0", "end")
            self.notes.insert("1.0", notes)
            self.notes.configure(state="disabled")
            self.notes_label.pack(anchor="w", pady=(px(10), px(3)))
            self.notes_frame.pack(fill="both", expand=True)

    def _show_routes(self, lines):
        """A line per route: its style's sample and its name. Returns whether any."""
        for w in self.routes_frame.winfo_children():
            w.destroy()
        line_h = self.app.fonts.ui.metrics("linespace")
        for look, name in lines:
            row = ttk.Frame(self.routes_frame)
            row.pack(anchor="w", fill="x")
            sample_canvas(row, look, self.app.px, line_h).pack(side="left", anchor="n")
            ttk.Label(row, text=name, wraplength=self.app.px(WIDTH - 90),
                      justify="left").pack(side="left")
        return bool(lines)

    def _show_portals(self, lines):
        """A line per portal, in its marker's color; a click goes through one that can
        be gone through. Returns whether any."""
        for w in self.portals_frame.winfo_children():
            w.destroy()
        for text, color, end in lines:
            lbl = tk.Label(self.portals_frame, text=text, bg=theme.PANEL, anchor="w",
                           fg=color if end is not None else theme.FG, font=self.app.fonts.ui,
                           justify="left", wraplength=self.app.px(WIDTH - 60),
                           cursor="hand2" if end is not None else "")
            lbl.pack(anchor="w", fill="x")
            if end is not None:
                lbl.bind("<Button-1>", lambda e, end=end: self.app.follow_link(end))
                Tooltip(lbl, "Go through this portal")
        return bool(lines)

    def route_text(self):
        """The route names, one a line (for tests and screen readers)."""
        return "\n".join(w.cget("text") for row in self.routes_frame.winfo_children()
                         for w in row.winfo_children() if isinstance(w, ttk.Label))

    def portal_text(self):
        return "\n".join(w.cget("text") for w in self.portals_frame.winfo_children())

    def _show_tags(self, rows):
        for w in self.tags_frame.winfo_children():
            w.destroy()
        px = self.app.px
        for path, state, rule in rows:
            row = ttk.Frame(self.tags_frame)
            row.pack(anchor="w", fill="x")
            ttk.Label(row, text=path).pack(side="left")
            if state:
                # The badge says "route" for a route's tag (its state is "path", 10.02).
                badge = tk.Label(row, text="route" if state == "path" else state, bg=theme.PANEL,
                                 fg=theme.ACCENT, font=self.app.fonts.small, highlightthickness=1,
                                 highlightbackground=theme.ACCENT, padx=px(4), pady=0, bd=0)
                badge.pack(side="left", padx=(px(6), 0))
                if state == "from":
                    badge.configure(text=f"from {rule}")
                    Tooltip(badge, f"This hex shows its {rule} hex's tags (one Scale up).")
                elif state == "color":
                    Tooltip(badge, f"From the color \u201c{rule}\u201d")
                elif state == "icon":
                    Tooltip(badge, f"From the icon \u201c{rule}\u201d")
                elif state == "path":
                    Tooltip(badge, f"From the route \u201c{rule}\u201d")
                else:
                    verb = "Kept from" if state == "kept" else "Added by"
                    Tooltip(badge, f"{verb} rule \u201c{rule}\u201d")

    def tag_text(self):
        """The tag rows as text (for tests and screen readers)."""
        out = []
        for row in self.tags_frame.winfo_children():
            out.append(" ".join(w.cget("text") for w in row.winfo_children()))
        return "\n".join(out)

    def _open(self):
        cell = self.app.doc.cells.get(self.target)
        if cell is not None:
            self.app.open_attachment(cell.attachment.strip())


class OverlayPanels:
    """The Find bar and the details over the map, each a floating panel."""

    def __init__(self, app):
        self.app = app
        px = app.px
        self.mode = PAINT
        self.find_open = False
        self.card_dismissed = False
        stash = app.stash
        self.find_float = Floater(app, "find", "Find", width=WIDTH, on_close=self.close_find,
                                  on_stash=lambda: stash.stash("find"))
        self.find_bar = FindBar(self.find_float.body, app, self.relayout)
        self.find_bar.pack(fill="both", expand=True)
        apply_tips(self.find_bar, SECTION_TIPS["Find"], app)   # 9.06
        self.card_float = Floater(app, "card", "Hex details", width=WIDTH,
                                  on_close=self.dismiss_card,
                                  on_stash=lambda: stash.stash("card"))
        self.card = ShowcaseCard(self.card_float.body, app)
        self.card.pack(fill="both", expand=True)
        self.details_float = Floater(app, "details", "Hex details", width=WIDTH, fill=True,
                                     on_close=lambda: app.set_annotate_details(False),
                                     on_stash=lambda: stash.stash("details"))
        # Stretched: Hex details scrolls inside itself (8.06), so it gets the whole height.
        self.editor = ScrollableFrame(self.details_float.body, theme.PANEL,
                                      (px(14), px(8), px(14), px(12)), stretch=True)
        self.editor.pack(fill="both", expand=True)
        self.details = DetailsForm(self.editor.inner, app)
        self.details.pack(fill="both", expand=True)
        for f in (self.card_float, self.details_float):
            f.stack_below = self.find_float   # at their default places, below the Find bar
        self.find_float.on_moved = self.relayout
        self.details_float.on_moved = self._update_cover
        # Stashed (7.27), they stay hidden until their button is clicked ("details" is
        # the app's: it also stashes Paint's right panel).
        stash.add("find", "Find", "find", (ANNOTATE, SHOWCASE), self.relayout, self.relayout)
        stash.add("card", "Hex details", "card", (SHOWCASE,), self.relayout, self.relayout)
        app.map_view.canvas.bind("<Configure>", lambda e: self.relayout(), add="+")

    # ------------------------------------------------------------ state
    def set_mode(self, mode):
        self.mode = mode
        # A search that is already highlighting hexes keeps its box open.
        self.find_open = mode != PAINT and self.app.find.active
        self.card_dismissed = False
        self.refresh()
        self.relayout()

    def open_find(self):
        self.app.stash.unstash("find")
        self.find_open = True
        self.relayout()
        self.find_bar.focus()

    def close_find(self):
        self.find_open = False
        self.relayout()
        self.app.map_view.canvas.focus_set()

    def dismiss_card(self):
        self.card_dismissed = True
        self.relayout()

    def show_selection(self):
        """The selection changed: show it (a new selection brings the card back)."""
        self.card_dismissed = False
        self.refresh()
        self.relayout()

    def _card_hex(self):
        sel = self.app.selection
        grid = self.app.doc.view_set
        if sel.anchor in grid:
            return sel.anchor
        hexes = sorted((h for h in sel.hexes if h in grid), key=lambda h: (h[1], h[0]))
        return hexes[-1] if hexes else None

    def details_visible(self):
        if self.mode == SHOWCASE:
            return not self.card_dismissed and self._card_hex() is not None
        if self.mode == ANNOTATE:
            return self.app.annotate_details_var.get()
        return False

    def refresh(self):
        """Bring the visible details up to date."""
        if self.mode == SHOWCASE:
            h = self._card_hex()
            if h is not None:
                self.card.show(h, len(self.app.selection.hexes))
        elif self.mode == ANNOTATE and self.details_visible():
            self.details.refresh()

    # ------------------------------------------------------------ layout
    def relayout(self):
        details = self.details_visible()
        stashed = self.app.stash.is_stashed
        # The Find bar goes first, so a panel at its default place can stand below it.
        for panel, shown in ((self.find_float, self.mode != PAINT and self.find_open),
                             (self.card_float, details and self.mode == SHOWCASE),
                             (self.details_float, details and self.mode == ANNOTATE)):
            if shown and not stashed(panel.key):
                panel.show()
            else:
                panel.hide()
        self._update_cover()

    def _update_cover(self):
        """Only Annotate's details panel makes the map refit (Showcase's card and the
        Find bar come and go): fitting uses the map left of it while it is in the
        right half of the map."""
        d, cover = self.details_float, 0
        if d.visible:
            cw = self.app.map_view.canvas.winfo_width()
            x0, _y0, x1, _y1 = d.rect
            if (x0 + x1) / 2 > cw / 2:
                cover = max(0, round(cw - x0))
        self.app.map_view.set_cover_right(cover)
