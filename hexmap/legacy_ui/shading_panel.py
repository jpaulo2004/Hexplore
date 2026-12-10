"""View > Elevation Shading... (11.13): the drop shadows' window (shadows.py draws them).

A window of its own, centered on the main window as dialogs are (8.04) but not modal:
every change is drawn on the map at once and kept in the settings, and Close (or Esc)
only closes it. Top to bottom on the left: Show elevation shading (the View menu's
Elevation Shading tick, the same variable), the light's name, the light picker, Shadow
width, a divider, Obstructed View shading? and, when ticked, Same as elevation or
Unique; Unique adds the tree shadows' own light name, picker and Shadow width, the
picker lined up under the first. On the right, a preview of 19 hexes drawn with these
settings.

`LightPicker` is a hexagon in the map's orientation whose six sides, six corners and
middle are the 13 lights (shadows.LIGHTS). The picked one is lit in the accent color
with the sun outside it (in the middle for All sides). A click picks the spot nearest
the pointer, and dragging moves the sun from spot to spot; with the picker focused, A
and D (Southpaw K and ;) step it counterclockwise and clockwise. The keys belong to
the picker alone: they are bound on it, not in Edit > Shortcuts.
"""

import math
import tkinter as tk
from tkinter import ttk

from .. import shadows
from ..hexmath import corner_offsets, hex_to_pixel
from ..model import STARTER_TERRAIN
from ..palettes import BUILTIN_PALETTES, DEFAULT_PALETTE, TERRAIN
from ..shortcuts import SOUTHPAW, display, event_spec, mirror_spec
from .place import center_window, screen_area
from .tips import tip
from . import theme

# The picker, in design pixels: the canvas, the hexagon's corners, the ring the sun
# goes round, the sun and its rays.
PICKER_SIZE, HEX_RADIUS, SUN_RING, SUN, RAYS = 140, 34, 54, 7, 12
MIDDLE = 0.5   # a click this share of the hexagon's radius from its middle picks it

# The preview (the user's cluster, axial q, r): meadow, forest, hills, mountain and high
# peaks, each touching all four others.
PREVIEW = {
    (0, 0): "high peaks",
    **{h: "mountain" for h in ((1, -1), (0, -1))},
    **{h: "hills" for h in ((1, 0), (-1, 0), (1, -2), (-2, 0))},
    **{h: "forest" for h in ((-1, 1), (0, -2), (-1, -1), (-1, 2), (-2, 2))},
    **{h: "meadow" for h in ((0, 1), (2, -2), (2, -1), (2, 0), (1, 1), (0, 2), (-2, 1))}}
PREVIEW_SIZE = 24   # its hexes' size, design pixels


def light_at(dx, dy, radius):
    """The light a click picks at (dx, dy) from the picker's middle: the middle (ABOVE)
    near it, else the nearest of the twelve clock positions."""
    if math.hypot(dx, dy) < radius * MIDDLE:
        return shadows.ABOVE
    return int(round(math.degrees(math.atan2(dx, -dy)) / 30.0)) % 12


def spot(light, radius, pointy):
    """A light's spot on the hexagon, from its middle: a corner, a side's middle, or
    the middle itself."""
    v = shadows.light_vector(light)
    if v is None:
        return (0.0, 0.0)
    r = radius if shadows.is_corner(light, pointy) else radius * math.sqrt(3) / 2
    return (v[0] * r, v[1] * r)


def preview_looks():
    """{name: (color, (elevation, Obstructed View?))} for the preview's five swatches:
    Terrain & Biomes' colors and their starter tags' values."""
    palette = next(p for p in BUILTIN_PALETTES if p.id == DEFAULT_PALETTE)
    colors = {s.name: s.fill for s in palette.swatches}
    tags = {name: tags[0] for name, tags, _i in TERRAIN}
    return {name: (colors[name], STARTER_TERRAIN[tags[name]])
            for name in set(PREVIEW.values())}


def picker_keys(layout):
    """(counterclockwise, clockwise) key specs in the picker for a keyboard layout."""
    keys = ("a", "d")
    if layout == SOUTHPAW:
        keys = tuple(mirror_spec(k, directional=True) for k in keys)
    return keys


class LightPicker(tk.Canvas):
    """The light picker (see the module's text). `on_change(light)` runs when the user
    picks another light."""

    def __init__(self, master, app, light, on_change):
        px = app.px
        size = px(PICKER_SIZE)
        super().__init__(master, width=size, height=size, bd=0, takefocus=1,
                         highlightthickness=px(1), cursor="hand2")
        self.app = app
        self.light = light if light in shadows.LIGHTS else 0
        self.on_change = on_change
        self.enabled = True
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._drag)
        self.bind("<Key>", self._key)
        self.draw()

    def _pointy(self):
        return self.app.map_view.view.pointy

    def set_enabled(self, on):
        self.enabled = bool(on)
        self.configure(takefocus=1 if on else 0, cursor="hand2" if on else "")
        self.draw()

    def pick(self, light):
        if light == self.light or not self.enabled:
            return
        self.light = light
        self.draw()
        self.on_change(light)

    def _at(self, e):
        m = self.winfo_reqwidth() / 2.0
        return light_at(e.x - m, e.y - m, self.app.px(HEX_RADIUS))

    def _press(self, e):
        tooltip = getattr(self, "_tooltip", None)
        if tooltip is not None:   # its <ButtonPress> binding gives way to this one
            tooltip.hide()
        if not self.enabled:
            return
        self.focus_set()
        self.pick(self._at(e))

    def _drag(self, e):
        if self.enabled:
            self.pick(self._at(e))   # the sun jumps to the spot nearest the pointer

    def _key(self, e):
        if not self.enabled:
            return None
        ccw, cw = picker_keys(self.app.shortcuts.layout)
        # As the shortcuts read keys: a letter in either case, ";" by either name.
        key = event_spec(e.keysym, e.state, self.app.platform, e.char)
        if key not in (ccw, cw):
            return None
        self.pick(shadows.step_light(self.light, 1 if key == cw else -1))
        return "break"

    def draw(self):
        """Draw it in the theme's colors, as they are now."""
        px = self.app.px
        pointy = self._pointy()
        m = self.winfo_reqwidth() / 2.0
        r = px(HEX_RADIUS)
        line = theme.MUTED if self.enabled else theme.DISABLED
        lit = theme.ACCENT if self.enabled else theme.DISABLED
        self.configure(bg=theme.PANEL, highlightbackground=theme.PANEL,
                       highlightcolor=theme.ACCENT)
        self.delete("all")
        corners = [(m + dx, m + dy) for dx, dy in corner_offsets(r, pointy)]
        self.create_polygon([v for p in corners for v in p], fill=theme.FIELD,
                            outline=line, width=px(2))
        dot = px(2)
        for light in shadows.LIGHTS:   # every spot, so it shows where a click goes
            x, y = spot(light, r, pointy)
            self.create_oval(m + x - dot, m + y - dot, m + x + dot, m + y + dot,
                             fill=line, outline="")
        light = self.light
        if light == shadows.ABOVE:
            self._sun(m, m, lit)
            return
        if shadows.is_corner(light, pointy):
            x, y = spot(light, r, pointy)
            d = px(5)
            self.create_oval(m + x - d, m + y - d, m + x + d, m + y + d, fill=lit, outline="")
        else:   # the side between the corners either side of it
            ends = [spot((light + k) % 12, r, pointy) for k in (-1, 1)]
            self.create_line(*[v for x, y in ends for v in (m + x, m + y)], fill=lit,
                             width=px(4), capstyle="round")
        vx, vy = shadows.light_vector(light)
        ring = px(SUN_RING)
        self._sun(m + vx * ring, m + vy * ring, lit)

    def _sun(self, x, y, color):
        px = self.app.px
        s, inner, outer = px(SUN), px(SUN) + px(3), px(RAYS)
        for k in range(8):
            a = math.radians(45 * k)
            ca, sa = math.cos(a), math.sin(a)
            self.create_line(x + ca * inner, y + sa * inner, x + ca * outer, y + sa * outer,
                             fill=color, width=px(2), capstyle="round", tags=("sun",))
        self.create_oval(x - s, y - s, x + s, y + s, fill=color, outline="", tags=("sun",))


class ShadingWindow(tk.Toplevel):
    """View > Elevation Shading... (see the module's text)."""

    def __init__(self, app):
        super().__init__(app.root)
        self.app = app
        px = app.px
        s = app.settings
        self.title("Elevation Shading")
        self.configure(bg=theme.PANEL)
        self.transient(app.root)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda e: self.close())
        outer = ttk.Frame(self, padding=(px(16), px(14)))
        outer.pack(fill="both", expand=True)
        left = self.left = ttk.Frame(outer)
        left.grid(row=0, column=0, sticky="nw")
        right = ttk.Frame(outer)
        right.grid(row=0, column=1, sticky="n", padx=(px(18), 0))
        keys = self._keys_text()

        self.show_box = ttk.Checkbutton(left, text="Show elevation shading",
                                        variable=app.elevation_var,
                                        command=app._on_elevation_shading)
        tip(self.show_box, "Drop shadows where the ground drops, on the map, in Showcase "
                           "and in exports (View > Elevation Shading too)")
        self.light_label = ttk.Label(left, style="Sub.TLabel")
        tip(self.light_label, "Where the light comes from")
        self.picker = LightPicker(left, app, s.get("shadow_light"),
                                  lambda v: self._set("shadow_light", v))
        tip(self.picker, "Where the light comes from: click a side, a corner or the "
                         f"middle, or drag the sun there; {keys} step it round")
        self.width_var = tk.StringVar(value=self._width(s.get("shadow_width")))
        width_label = ttk.Label(left, text="Shadow width")
        tip(width_label, "How wide the shadows are")
        grows, same = self._width_radios(left, self.width_var, "shadow_width", "")
        divider = ttk.Separator(left)
        self.trees_var = tk.BooleanVar(value=bool(s.get("tree_shadows")))
        self.trees_box = ttk.Checkbutton(left, text="Obstructed View shading?",
                                         variable=self.trees_var, command=self._on_trees)
        tip(self.trees_box, "Hexes whose Obstructed View? is Yes (forests and the like) "
                            "stand half a level higher, so they cast shadows")
        self.tree_kind_var = tk.StringVar(
            value="unique" if s.get("tree_shading") == "unique" else "same")
        kinds = ttk.Frame(left)
        same_kind = ttk.Radiobutton(kinds, text="Same as elevation", value="same",
                                    variable=self.tree_kind_var, command=self._on_tree_kind)
        unique_kind = ttk.Radiobutton(kinds, text="Unique", value="unique",
                                      variable=self.tree_kind_var, command=self._on_tree_kind)
        same_kind.pack(side="left")
        unique_kind.pack(side="left", padx=(px(12), 0))
        tip(same_kind, "Shadows of Obstructed View? hexes take the light and width above")
        tip(unique_kind, "Shadows of Obstructed View? hexes take a light and width of "
                         "their own")
        self.tree_label = ttk.Label(left, style="Sub.TLabel")
        tip(self.tree_label, "Where the light for the shadows of Obstructed View? hexes "
                             "comes from")
        self.tree_picker = LightPicker(left, app, s.get("tree_light"),
                                       lambda v: self._set("tree_light", v))
        tip(self.tree_picker, "Where the light for the shadows of Obstructed View? hexes "
                              "comes from: click a side, a corner or the middle, or drag "
                              f"the sun there; {keys} step it round")
        self.tree_width_var = tk.StringVar(value=self._width(s.get("tree_width")))
        tree_width_label = ttk.Label(left, text="Shadow width")
        tip(tree_width_label, "How wide the shadows of Obstructed View? hexes are")
        tree_grows, tree_same = self._width_radios(left, self.tree_width_var, "tree_width",
                                                   " of Obstructed View? hexes")
        # One column, every row at its left edge, so the two pickers line up (the
        # Unique set's picker under the first, the same size).
        rows = [(self.show_box, 0), (self.light_label, px(8)), (self.picker, px(2)),
                (width_label, px(6)), (grows, 0), (same, 0), (divider, px(10)),
                (self.trees_box, 0), (kinds, px(4)), (self.tree_label, px(8)),
                (self.tree_picker, px(2)), (tree_width_label, px(6)), (tree_grows, 0),
                (tree_same, 0)]
        for i, (w, pad) in enumerate(rows):
            w.grid(row=i, column=0, sticky="ew" if w is divider else "w", pady=(pad, 0))
        self.tree_rows = [kinds]
        self.unique_rows = [self.tree_label, self.tree_picker, tree_width_label,
                            tree_grows, tree_same]
        self.controls = [self.picker, grows, same, self.trees_box, same_kind, unique_kind,
                         self.tree_picker, tree_grows, tree_same]

        self.preview = tk.Canvas(right, bd=0, highlightthickness=1, takefocus=0)
        self.preview.pack()
        tip(self.preview, "Meadow, forest, hills, mountain and high peaks, shaded as these "
                          "settings shade the map")
        close = ttk.Button(outer, text="Close", command=self.close)
        close.grid(row=1, column=0, columnspan=2, sticky="e", pady=(px(12), 0))
        tip(close, "Close this window: what you chose is kept")
        self.refresh()
        center_window(self, app.root)

    # ------------------------------------------------------------ pieces
    def _keys_text(self):
        mac = getattr(self.app, "is_mac", False)
        ccw, cw = (display(k, mac) for k in picker_keys(self.app.shortcuts.layout))
        return f"{ccw} and {cw}"

    @staticmethod
    def _width(value):
        return shadows.SAME if value == shadows.SAME else shadows.GROWS

    def _width_radios(self, master, var, key, whose):
        out = []
        for text, value, hint in (
                ("Grows with the drop", shadows.GROWS,
                 f"Shadows{whose} widen where the ground drops further"),
                ("Same everywhere", shadows.SAME, f"Every shadow{whose} as wide")):
            b = ttk.Radiobutton(master, text=text, value=value, variable=var,
                                command=lambda: self._set(key, var.get()))
            tip(b, hint)
            out.append(b)
        return out

    # ------------------------------------------------------------ changes
    def _set(self, key, value):
        """A setting changed: kept, drawn on the map and in the preview at once."""
        self.app.settings.set(key, value)
        self.app.apply_shadow_settings()
        self.refresh()

    def _on_trees(self):
        self._set("tree_shadows", bool(self.trees_var.get()))

    def _on_tree_kind(self):
        self._set("tree_shading", self.tree_kind_var.get())

    def refresh(self):
        """Show the settings as they are: names, what shows, what is greyed, both
        pickers and the preview, in the map's orientation and the theme's colors."""
        app = self.app
        pointy = app.map_view.view.pointy
        on = bool(app.elevation_var.get())
        trees = bool(self.trees_var.get())
        unique = trees and self.tree_kind_var.get() == "unique"
        self.configure(bg=theme.PANEL)
        for rows, shown in ((self.tree_rows, trees), (self.unique_rows, unique)):
            for w in rows:
                if shown:
                    w.grid()   # back in its row, as it was laid out
                else:
                    w.grid_remove()
        self.light_label.configure(text=shadows.light_name(self.picker.light, pointy))
        self.tree_label.configure(text=shadows.light_name(self.tree_picker.light, pointy))
        for w in self.controls:
            if isinstance(w, LightPicker):
                w.set_enabled(on)
            else:
                w.state(["!disabled"] if on else ["disabled"])
        self.draw_preview()
        self._keep_on_screen()

    def draw_preview(self):
        app = self.app
        px = app.px
        c = self.preview
        pointy = app.map_view.view.pointy
        size = px(PREVIEW_SIZE)
        looks = preview_looks()
        centers = {h: hex_to_pixel(h[0], h[1], size, pointy) for h in PREVIEW}
        corners = corner_offsets(size, pointy)
        xs = [x + dx for x, _y in centers.values() for dx, _dy in corners]
        ys = [y + dy for _x, y in centers.values() for _dx, dy in corners]
        margin = px(10)
        w, h = max(xs) - min(xs) + 2 * margin, max(ys) - min(ys) + 2 * margin
        ox, oy = margin - min(xs), margin - min(ys)
        c.configure(width=int(math.ceil(w)), height=int(math.ceil(h)), bg=theme.MAP_BG,
                    highlightbackground=theme.BORDER, highlightcolor=theme.BORDER)
        c.delete("all")
        gap = max(2, px(2))   # as the map's hex borders at this size (Renderer.gap_width)
        for hx, (x, y) in centers.items():
            color = looks[PREVIEW[hx]][0]
            c.create_polygon([v for dx, dy in corners for v in (x + ox + dx, y + oy + dy)],
                             fill=color, outline=theme.MAP_BG, width=gap, tags=("hex",))
        if not app.elevation_var.get():
            return
        settings = app.shadow_settings()
        heights = {hx: shadows.height(*looks[PREVIEW[hx]][1], settings.trees)
                   for hx in PREVIEW}
        for hx, (x, y) in centers.items():
            banded = shadows.bands(hx, heights.get, pointy, settings)
            fill = shadows.darkened(looks[PREVIEW[hx]][0])
            for shape in shadows.band_shapes(x + ox, y + oy, size, pointy, banded):
                c.create_polygon(shape, fill=fill, outline="", tags=("shadow",))

    def _keep_on_screen(self):
        """It grows when Unique shows its set: moved up if that would take it off the
        screen (it keeps its left edge)."""
        if not self.winfo_viewable():
            return
        self.update_idletasks()
        ax, ay, aw, ah = screen_area(self.app.root)
        h = self.winfo_reqheight()
        x, y = self.winfo_rootx(), self.winfo_rooty()
        bottom = ay + ah - self.app.px(40)   # room for the title bar and a taskbar
        if y + h > bottom:
            self.geometry(f"+{x}+{max(ay, bottom - h)}")

    def close(self):
        self.app.shading_window = None
        self.destroy()
