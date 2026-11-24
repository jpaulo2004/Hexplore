"""Annotate's small floating toolbar.

The top row has the tools Annotate allows (all of them), Undo and Redo, and buttons
for the details panel and Find. The row below shows the current tool's options:
the palette and its swatches for the Paintbrush, the icon palette and its icons for the
Icon Stamp (8.09), the tag strip for the Tag Stamp (8.11), what a click takes for Erase
(8.12), the style strip and Between / Through for the Path tool (9.13), Two-way /
One-way and the marker for the Link tool (9.15). Drag the
toolbar by its grip; the "–" button folds it down to a single line. The corner at its
bottom right makes it wider, so its strips show more, or narrower down to
what its top row needs, where they scroll (9.04). Its place, width and folded state are
remembered.
"""

import tkinter as tk
from tkinter import ttk

from .erase_legend import EraseLegend
from .move_tool import MoveBar
from .path_tool import PathBar
from .link_tool import LinkBar
from .icon_strip import IconStrip
from .map_view import TOOLS
from .tag_strip import TagStrip
from .mode_widgets import Grip
from .swatch_strip import SwatchStrip
from .floating import draw_resize_corner
from .theme import BORDER, PANEL
from .tips import TOOLBAR_TIPS, apply_tips, tip
from .widgets import Tooltip

MARGIN = 12
TOOL_NAMES = dict(TOOLS)
SELECT_HINT = "Click a hex to select it. Double-click opens it in a window."


class AnnotateToolbar:
    def __init__(self, parent, app):
        self.app = app
        self.parent = parent
        px = app.px
        saved = app.settings.get("annotate_toolbar")
        saved = saved if isinstance(saved, dict) else {}
        self.x = int(saved.get("x", px(MARGIN)))
        self.y = int(saved.get("y", px(MARGIN)))
        self.collapsed = bool(saved.get("collapsed"))
        # The width set with the corner (design pixels), or None for the narrowest.
        try:
            self.width = max(1, int(saved["width"])) if saved.get("width") else None
        except (TypeError, ValueError):
            self.width = None
        self._size_from = None
        self.visible = False
        self._drag_from = None

        f = self.frame = tk.Frame(parent, bg=PANEL, highlightthickness=1,
                                  highlightbackground=BORDER)
        top = self.top = ttk.Frame(f, padding=(px(4), px(6), px(6), px(6)))
        top.pack(fill="x")
        Grip(top, px, self._drag, self._drop).pack(side="left", padx=(0, px(6)))
        self.title = ttk.Label(top, text="", style="Sub.TLabel")
        self.fold_button = ttk.Button(top, text="–", width=2, style="Small.TButton",
                                      takefocus=0, command=self.toggle)
        self.fold_button.pack(side="right")
        self.tools = ttk.Frame(top)
        # Same tools and keys as Paint's toolbar; the tooltips show the current keys.
        for key, label in TOOLS:
            b = ttk.Radiobutton(self.tools, text=label, value=key, variable=app.tool_var,
                                style="Small.Toolbutton", takefocus=0,
                                command=app._on_tool_change)
            b.pack(side="left", padx=1)
            Tooltip(b, lambda k=key, t=label: app.tip(f"tool.{k}", t))
        ttk.Separator(self.tools, orient="vertical").pack(side="left", fill="y", padx=px(8))
        self.undo_button = ttk.Button(self.tools, text="Undo", style="Small.TButton",
                                      takefocus=0, command=app.undo)
        self.undo_button.pack(side="left", padx=1)
        Tooltip(self.undo_button, lambda: app.tip("edit.undo", "Undo"))
        self.redo_button = ttk.Button(self.tools, text="Redo", style="Small.TButton",
                                      takefocus=0, command=app.redo)
        self.redo_button.pack(side="left", padx=1)
        Tooltip(self.redo_button, lambda: app.tip("edit.redo", "Redo"))
        ttk.Separator(self.tools, orient="vertical").pack(side="left", fill="y", padx=px(8))
        ttk.Checkbutton(self.tools, text="Details", variable=app.annotate_details_var,
                        style="Small.Toolbutton", takefocus=0,
                        command=lambda: app.set_annotate_details(
                            app.annotate_details_var.get())).pack(side="left", padx=1)
        ttk.Button(self.tools, text="Find", style="Small.TButton", takefocus=0,
                   command=app.focus_find).pack(side="left", padx=(1, px(6)))

        self.options = ttk.Frame(f, padding=(px(10), 0, px(10), px(8)))
        self.contexts = {}
        ctx = self.contexts["select"] = ttk.Frame(self.options)
        ttk.Label(ctx, text=SELECT_HINT, style="Hint.TLabel", justify="left").pack(side="left")
        # The same legend as Paint's (8.12), its keys under it to keep the toolbar small.
        self.erase_legend = EraseLegend(self.options, app, keys_below=True, style="TFrame")
        self.contexts["erase"] = self.erase_legend
        self.move_bar = self.contexts["move"] = MoveBar(self.options, app, style="TFrame",
                                                        wrap=px(420))
        self.path_bar = self.contexts["path"] = PathBar(self.options, app, style="TFrame")
        self.link_bar = self.contexts["link"] = LinkBar(self.options, app, style="TFrame",
                                                        bg=PANEL)

        paint = ttk.Frame(self.options)
        self.palette_cb = ttk.Combobox(paint, state="readonly", width=16, takefocus=0)
        self.palette_cb.pack(side="left", padx=(0, px(6)))
        self.palette_cb.bind("<<ComboboxSelected>>", self._pick_palette)
        self.current_swatch = tk.Canvas(paint, width=px(24), height=px(24), bg=PANEL,
                                        highlightthickness=0, bd=0)
        self.current_swatch.pack(side="right", padx=(px(6), 0))
        ttk.Button(paint, text="Custom...", style="Small.TButton", takefocus=0,
                   command=app.choose_color).pack(side="right", padx=(px(6), 0))
        # The strips ask for all their items; the toolbar's width decides what shows.
        self.strip = SwatchStrip(paint, app, tooltips=True,   # no status bar in Annotate
                                 on_add=app.new_swatch)
        self.strip.pack(side="left")
        self.contexts["paint"] = paint
        self._palette_ids = []

        tags = ttk.Frame(self.options)
        for text, value in (("Remove tag", "remove"), ("Add tag", "add")):
            ttk.Radiobutton(tags, text=text, value=value, variable=app.brush_mode_var,
                            command=app.on_brush_mode, takefocus=0).pack(side="right",
                                                                         padx=(px(8), 0))
        # The same strip as Paint's (8.11), in place of the tag menu.
        self.tag_strip = TagStrip(tags, app, tooltips=True)
        self.tag_strip.pack(side="left")
        self.contexts["tags"] = tags

        stamp = ttk.Frame(self.options)
        self.icon_palette_cb = ttk.Combobox(stamp, state="readonly", width=16, takefocus=0)
        self.icon_palette_cb.pack(side="left", padx=(0, px(6)))
        self.icon_palette_cb.bind("<<ComboboxSelected>>", self._pick_icon_palette)
        ttk.Checkbutton(stamp, text="At the hex center", variable=app.stamp_center_var,
                        takefocus=0).pack(side="right", padx=(px(6), 0))
        # Its + says icon palettes are edited in Paint, as the swatch strip's does.
        self.icon_strip = IconStrip(stamp, app, tooltips=True, on_add=app.new_palette_icon)
        self.icon_strip.pack(side="left")
        self.contexts["stamp"] = stamp
        self._icon_palette_ids = []
        self._shown_context = None
        # The corner to size it by (9.04), like a pop-out's.
        c = self.corner = tk.Canvas(f, width=px(14), height=px(14), bg=PANEL,
                                    highlightthickness=0, bd=0, cursor="bottom_right_corner")
        draw_resize_corner(c, px)
        Tooltip(c, "Drag to make the toolbar wider (its strip shows more) or narrower")
        c.bind("<ButtonPress-1>", self._size_press)
        c.bind("<B1-Motion>", self._size_motion)
        c.bind("<ButtonRelease-1>", lambda e: setattr(self, "_size_from", None))
        self._apply_fold()
        # Tooltips (9.06): by their text, as in Paint's toolbar.
        tip(self.palette_cb, "The palette the strip shows")
        tip(self.icon_palette_cb, "The icon palette the strip shows")
        tip(self.current_swatch, "The color the Paintbrush paints with")
        apply_tips(f, TOOLBAR_TIPS, app)

    # ------------------------------------------------------------ contents
    def sync(self):
        """Follow the current tool."""
        app = self.app
        tool = app.tool_var.get()
        ctx = self.contexts.get(tool)
        if ctx is not self._shown_context:
            if self._shown_context is not None:
                self._shown_context.pack_forget()
            ctx.pack(fill="x")
            self._shown_context = ctx
        self.title.configure(text=f"ANNOTATE · {TOOL_NAMES[tool].upper()}")

    def refresh_palettes(self, palettes, active_id):
        """The palettes to pick from (Annotate paints with them but doesn't edit them)."""
        self._palette_ids = [p.id for p in palettes]
        self.palette_cb.configure(values=[p.name for p in palettes])
        if active_id in self._palette_ids:
            self.palette_cb.current(self._palette_ids.index(active_id))

    def refresh_icon_palettes(self, palettes, active_id):
        """The icon palettes to pick from (Annotate stamps with them but doesn't edit them)."""
        self._icon_palette_ids = [p.id for p in palettes]
        self.icon_palette_cb.configure(values=[p.name for p in palettes])
        if active_id in self._icon_palette_ids:
            self.icon_palette_cb.current(self._icon_palette_ids.index(active_id))

    def _pick_icon_palette(self, e):
        self.icon_palette_cb.selection_clear()
        i = self.icon_palette_cb.current()
        self.app.map_view.canvas.focus_set()
        if 0 <= i < len(self._icon_palette_ids):
            self.app.use_icon_palette(self._icon_palette_ids[i])

    def _pick_palette(self, e):
        self.palette_cb.selection_clear()
        i = self.palette_cb.current()
        self.app.map_view.canvas.focus_set()
        if 0 <= i < len(self._palette_ids):
            self.app.use_palette(self._palette_ids[i])

    # ------------------------------------------------------------ folding and placing
    def toggle(self):
        self.collapsed = not self.collapsed
        self._apply_fold()
        self.place()

    def _apply_fold(self):
        if self.collapsed:
            self.tools.pack_forget()
            self.options.pack_forget()
            self.title.pack(side="left", padx=(0, self.app.px(8)))
            self.fold_button.configure(text="+")
        else:
            self.title.pack_forget()
            self.tools.pack(side="left")
            self.options.pack(fill="x")
            self.fold_button.configure(text="–")

    def set_visible(self, visible):
        self.visible = visible
        if visible:
            self.sync()
            self.place()
        else:
            self.frame.place_forget()

    def min_width(self):
        """The narrowest it gets: what its top row needs (every tool shows)."""
        self.top.update_idletasks()
        return self.top.winfo_reqwidth() + 2 * int(self.frame.cget("highlightthickness"))

    def shown_width(self):
        """Its width now: folded, its one line; else the width set, at least min_width."""
        if self.collapsed:
            return self.frame.winfo_reqwidth()
        least = self.min_width()
        return max(least, self.app.px(self.width)) if self.width else least

    def place(self):
        """Put the toolbar at its position, kept inside the map."""
        if not self.visible:
            return
        f = self.frame
        f.update_idletasks()
        pw, ph = self.parent.winfo_width(), self.parent.winfo_height()
        w = min(self.shown_width(), max(1, pw))
        self.x = max(0, min(self.x, pw - w))
        self.y = max(0, min(self.y, ph - f.winfo_reqheight()))
        f.place(x=self.x, y=self.y, width=w)
        if self.collapsed:
            self.corner.place_forget()
        else:
            # Made after the rows, so it stays above them.
            self.corner.place(relx=1.0, rely=1.0, anchor="se")
        f.lift()

    def _size_press(self, e):
        self._size_from = (e.x_root, self.frame.winfo_width())

    def _size_motion(self, e):
        """Drag the corner: wider or narrower (the height follows the content)."""
        if self._size_from is None:
            return
        x0, w0 = self._size_from
        w = max(self.min_width(), w0 + e.x_root - x0)
        self.width = max(1, round(w / self.app.ui_scale))
        self.place()

    def _drag(self, dx, dy):
        if self._drag_from is None:
            self._drag_from = (self.x, self.y)
        self.x, self.y = self._drag_from[0] + dx, self._drag_from[1] + dy
        self.place()

    def _drop(self):
        self._drag_from = None

    def state(self):
        return {"x": self.x, "y": self.y, "collapsed": self.collapsed, "width": self.width}

    def reset(self):
        """Back to its default place, the map's top left, at its narrowest."""
        self.x = self.y = self.app.px(MARGIN)
        self.width = None
        self.place()
