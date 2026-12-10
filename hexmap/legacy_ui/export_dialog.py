"""The Export dialog (7.24, Ctrl+E): what an image of the map holds and how big it
is. The choices are remembered in the settings ("export"); Elevation shading starts
as the View menu has it, and Routes from other Levels and Portals from other Levels
(11.05) as the Layers section's boxes are.

The image is of the Level and Scale on screen: the whole map, or the visible area,
with the Levels as shown (the stack, 7.16) or this Level alone.
"""

import tkinter as tk
from tkinter import ttk

from ..export_area import MAX_IMAGE, hex_size_for_width, image_size
from .dialogs import Dialog
from .widgets import Description

DEFAULTS = {"format": "png", "quality": 90, "area": "whole", "levels": "shown", "gaps": True,
            "labels": False, "icons": True, "markers": False, "size_by": "hex", "hex_px": 30,
            "width_px": 2000}
CHOICES = {"format": ("png", "jpeg"), "area": ("whole", "visible"), "levels": ("shown", "this"),
           "size_by": ("hex", "width")}
RANGES = {"quality": (1, 95), "hex_px": (4, 400), "width_px": (64, 20000)}


def export_choices(saved):
    """The dialog's choices: those saved last, each checked, else the defaults."""
    out = dict(DEFAULTS)
    if not isinstance(saved, dict):
        return out
    for key, default in DEFAULTS.items():
        v = saved.get(key)
        if key in CHOICES:
            ok = v in CHOICES[key]
        elif key in RANGES:
            ok = isinstance(v, int) and not isinstance(v, bool) and \
                RANGES[key][0] <= v <= RANGES[key][1]
        else:
            ok = isinstance(v, bool)
        if ok:
            out[key] = v
    return out


def export_hex_size(doc, choices, clip=None):
    """The hex size an export with these choices draws at."""
    if choices["size_by"] == "width":
        return hex_size_for_width(doc, choices["width_px"], clip)
    return choices["hex_px"]


class ExportDialog(Dialog):
    """Ask what to export. `clip` is the visible area (see App.visible_area), `what`
    says which Level and Scale the image shows. The result is the choices, with
    "shading", "other_routes" and "other_portals" added (not remembered: they follow
    the View menu and the Layers section)."""

    def __init__(self, parent, app, choices, clip, what, shading, others=(True, True)):
        px = app.px
        super().__init__(parent, "Export image", px)
        self.doc, self.clip = app.doc, clip
        g = self.body
        self.vars = {}
        for key, value in choices.items():
            kind = tk.BooleanVar if isinstance(value, bool) else (
                tk.IntVar if isinstance(value, int) else tk.StringVar)
            self.vars[key] = kind(value=value)
        self.shading_var = tk.BooleanVar(value=shading)
        self.other_vars = [tk.BooleanVar(value=v) for v in others]
        Description(g, None, "export.what", text=what, wrap=px(380)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, px(8)))
        row = 1

        def label(text):
            ttk.Label(g, text=text).grid(row=row, column=0, sticky="nw", padx=(0, px(14)),
                                         pady=px(4))

        def radios(parent, key, options):
            for value, text in options:
                ttk.Radiobutton(parent, text=text, value=value, variable=self.vars[key],
                                command=self._update).pack(side="left", padx=(0, px(10)))

        label("Format")
        f = ttk.Frame(g)
        f.grid(row=row, column=1, sticky="w", pady=px(4))
        radios(f, "format", (("png", "PNG"), ("jpeg", "JPEG")))
        ttk.Label(f, text="Quality").pack(side="left", padx=(px(6), px(4)))
        self.quality = ttk.Spinbox(f, from_=1, to=95, width=4, textvariable=self.vars["quality"],
                                   command=self._update)
        self.quality.pack(side="left")
        row += 1
        label("Area")
        f = ttk.Frame(g)
        f.grid(row=row, column=1, sticky="w", pady=px(4))
        radios(f, "area", (("whole", "The whole map"), ("visible", "The visible area")))
        row += 1
        label("Levels")
        f = ttk.Frame(g)
        f.grid(row=row, column=1, sticky="w", pady=px(4))
        radios(f, "levels", (("shown", "As shown"), ("this", "This Level only")))
        row += 1
        label("Show")
        f = ttk.Frame(g)
        f.grid(row=row, column=1, sticky="w", pady=px(4))
        for key, text in (("gaps", "Hex borders"), ("labels", "Coordinate labels"),   # 9.16
                          ("icons", "Icons"), ("markers", "Portal markers")):
            ttk.Checkbutton(f, text=text, variable=self.vars[key]).pack(anchor="w")
        ttk.Checkbutton(f, text="Elevation shading", variable=self.shading_var).pack(anchor="w")
        # 11.05: drawn with Levels "As shown"; "This Level only" leaves them out.
        self.other_boxes = []
        for text, var in zip(("Routes from other Levels", "Portals from other Levels"),
                             self.other_vars):
            box = ttk.Checkbutton(f, text=text, variable=var)
            box.pack(anchor="w")
            self.other_boxes.append(box)
        row += 1
        label("Image size")
        f = ttk.Frame(g)
        f.grid(row=row, column=1, sticky="w", pady=px(4))
        for key, spin_key, text, lo, hi, step in (
                ("hex", "hex_px", "Hex size", 4, 400, 1),
                ("width", "width_px", "Image width", 64, 20000, 100)):
            line = ttk.Frame(f)
            line.pack(anchor="w", pady=(0, px(2)))
            ttk.Radiobutton(line, text=text, value=key, variable=self.vars["size_by"],
                            command=self._update, width=12).pack(side="left")
            spin = ttk.Spinbox(line, from_=lo, to=hi, increment=step, width=7,
                               textvariable=self.vars[spin_key], command=self._update)
            spin.pack(side="left")
            ttk.Label(line, text="px").pack(side="left", padx=(px(4), 0))
            spin.bind("<KeyRelease>", lambda e: self._update())
        row += 1
        self.size_line = ttk.Label(g, text="", wraplength=px(380), justify="left")
        self.size_line.grid(row=row, column=0, columnspan=2, sticky="w", pady=(px(8), 0))
        self.add_button("Cancel", self.cancel)
        self.export_button = self.add_button("Export...", self.ok, default=True)
        self.bind("<Return>", lambda e: self.ok())
        self._update()

    def choices(self):
        """The choices as set, or None while a number box holds something else."""
        out = {}
        for key, var in self.vars.items():
            try:
                out[key] = var.get()
            except (tk.TclError, ValueError):
                return None
        for key, (lo, hi) in RANGES.items():
            if not lo <= out[key] <= hi:
                return None
        return out

    def _update(self):
        """Show the image's size in pixels, and refuse one over the limit."""
        self.quality.state(["!disabled"] if self.vars["format"].get() == "jpeg" else
                           ["disabled"])
        for box in getattr(self, "other_boxes", ()):
            box.state(["!disabled"] if self.vars["levels"].get() == "shown" else ["disabled"])
        got = self.choices()
        if got is None:
            self.size_line.configure(text="Type whole numbers: quality 1 to 95, hex size 4 "
                                          "to 400, width 64 to 20,000.", style="Warn.TLabel")
            self.export_button.state(["disabled"])
            return
        clip = self.clip if got["area"] == "visible" else None
        w, h = image_size(self.doc, export_hex_size(self.doc, got, clip), clip)
        if w * h > MAX_IMAGE:
            self.size_line.configure(
                text=f"That is {w:,} × {h:,} pixels, more than the {MAX_IMAGE // 1_000_000} "
                     "million pixels an image can have. Make the hexes or the width smaller.",
                style="Warn.TLabel")
            self.export_button.state(["disabled"])
        else:
            self.size_line.configure(text=f"The image will be {w:,} × {h:,} pixels.",
                                     style="TLabel")
            self.export_button.state(["!disabled"])

    def ok(self):
        got = self.choices()
        if got is None or self.export_button.instate(["disabled"]):
            return
        got["shading"] = self.shading_var.get()
        got["other_routes"], got["other_portals"] = (v.get() for v in self.other_vars)
        self.result = got
        self.close()
