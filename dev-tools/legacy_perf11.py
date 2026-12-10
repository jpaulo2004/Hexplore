"""perf11.py APP_DIR N [plain|stack|colors|linkmap|image|image-over|image-crop|move|rubber|ui|paths|
paths50|hover|theme|others|shade-on|shade-off|patterns] [--theme ID]:
perf10.py's measurements, which also run on Stage 7's to Stage 10's folders (so the
stages can be timed on the same machine), plus Stage 11's. An N x N map (biome tags, a star
icon on every 7th hex, labels on), window 1366 x 768, fitted and zoomed to 42 px.
Stage 7 and later start the biome tags plain, so their Stage 6 colors are switched back
on, for a map as colorful as Stage 6's. Run under xvfb-run; prints one line per view.

Stage 10 starts in its default theme, Color No. 216-190-216; `--theme claude-classic`
(or any theme id) measures in another. Before Stage 10 there are no themes: the option
is ignored and the look is Claude Classic's. Stage 10's tools keep their internal ids
(paint is the Swatch Tool, stamp the Icon Tool, path the Route Tool, link the Portal
Tool), so the same calls reach the same tools.

- plain: as perf6.py: a redraw, a pan step (14 pixels), painting and tagging one hex.
- stack: two more Levels, every hex painted, shown over and under at 50%.
- colors: every hex painted from a palette copy whose colors carry a tag and a star
  icon (color tags and color icons, 7.04 and 7.05), and elevation shading on (7.23).
- linkmap: the portal dialog's simplified map (7.19) of the whole map: opening it, a pan
  step and a zoom step.
- image (Stage 8): a 3000 x 2200 picture as an image layer, where a new one goes
  (under the Surface, 8.15), shown at 50%, fitted over the map; image-over: the same
  moved over the Surface; image-crop (Stage 11, 11.10): image-over with a quarter cut
  from each side and a fifth from top and bottom (before Stage 11 there are no crops:
  the whole picture, as image-over).
- move (Stage 8): the Move tool dragging a 10 x 10 selection (100 hexes) one hex at a
  time across the map (a drag step), and the drop (the move itself, one undo step).
- rubber (Stage 9, 9.19): the Select tool's Shift+drag box (the rubber band) growing
  from near the top left to near the bottom right in 12 steps (a drag step), and the
  release (the hexes inside it selected).
- ui (Stage 9, 9.17 to 9.19): the toolbar and panel redraws the icon images touch: the
  Swatch Tool's strip (Air, Void and the palette's swatches; from 9.18 also its first
  draw, before its hexagons are kept), the current-color chip with it, the stash
  buttons (four panels stashed), the Layers list (its eyes), the Tags tree (its
  swatches), Hex details with the tag checklist (one hex picked), a section folding and
  unfolding (its chevron) and switching through the tools (their options rows); from
  Stage 10 also the Route Tool's strip (routes). Run it once per theme (--theme).
- paths (Stage 9): 300 River routes of 20 steps each on the sheet, then the redraw and
  pan of `plain`, and drawing one more route (one undo step). From Stage 10 the routes
  are drawn with an editable copy of River, and `style` is changing its width (every
  route drawn again; in Stage 11 with its joints, 11.03), the redraw included.
- paths50 (Stage 9): `plain`'s measurements with 50 such routes on the map.
- hover (Stage 10, 10.08 and 10.09): 300 River routes on the map, then the pointer moved
  to 200 places on the map (a <Motion> event each, its drawing included) with the
  Select tool, the Route Tool (from 10.08 the route under the pointer lights up) and
  Erase with Alt held (from 10.09 the route under the pointer lights up in the erase
  color; before, Alt was Erase's "everything" hex outline).
- others (Stage 11, 11.04): 300 River routes on the Surface, then a Sky Level above it,
  all air, put on screen: the Surface's routes show through the Sky's air (before Stage
  11 they don't). A redraw, a pan step, and hovering with the Select tool.
- shade-on, shade-off (Stage 11, 11.12): `plain`'s measurements with View > Elevation
  Shading switched on or off (Stage 11: drop shadows, on by default; before: Stage 7's
  lighter-when-higher colors, off by default). The biome tags give elevations (9.10).
- patterns (Stage 11, 11.14): every hex also carries a pattern icon (the Terrain Patterns
  palette's, one per biome region, colored from each hex's paint), over `plain`. Before
  Stage 11 there are none: compare with `plain` there.
- --bare (Stage 11): any row with the tags' pattern icons taken off and Elevation Shading
  off (unless the row sets it), so Stage 11 draws what Stage 10 draws: the same work,
  for comparing like with like. Without it, Stage 11's biome tags bring their patterns
  (11.15) and shading is on (11.12), as a user sees it.
- theme (Stage 10, 10.13): switching the theme (the whole main window drawn again, the
  map included): to a theme for the first time (its icons recolored) and again, from
  Color No. 216-190-216 to Claude Classic and back, and to Pink as Hell.
"""
import os
import statistics
import sys
import tempfile
import time

args = sys.argv[1:]
theme_id = None
bare = "--bare" in args   # Stage 11 drawing only what Stage 10 draws (see the docstring)
if bare:
    args.remove("--bare")
if "--theme" in args:
    i = args.index("--theme")
    theme_id = args[i + 1]
    del args[i:i + 2]
app_dir, n = args[0], int(args[1])
variant = args[2] if len(args) > 2 else "plain"
sys.path.insert(0, app_dir)
os.environ["HEXMAP_USER_DATA"] = tempfile.mkdtemp()
import tkinter as tk  # noqa: E402
from hexmap.legacy_ui.app import HexMapApp  # noqa: E402
from hexmap.model import GridSpec  # noqa: E402

CLASSIC_LOOKS = {"t_ocean": "#3d6fb0", "t_grassland": "#9cc35b", "t_forest": "#3e8a45",
                 "t_desert": "#e0c27a", "t_mountain": "#8c7b6b", "t_swamp": "#6b7a45"}
root = tk.Tk()
root.geometry("1366x768+0+0")
app = HexMapApp(root)
doc = app.doc


def settle(t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update()
        time.sleep(0.005)


def timed(fn):
    t = time.perf_counter()
    fn()
    root.update_idletasks()
    return (time.perf_counter() - t) * 1000


settle(0.5)
HAS_THEMES = hasattr(app, "set_theme")   # Stage 10 on
HAS_JOINTS = hasattr(doc, "route_topology")   # Stage 11 on (11.03)
if HAS_THEMES and theme_id:
    app.set_theme(theme_id)
    settle(0.5)
look = __import__("hexmap.legacy_ui.theme", fromlist=["current"]).current.name if HAS_THEMES \
    else "Claude Classic"
app.settings.set("expand_maximum", 250)
doc.new_map(GridSpec("Rectangle", True, n, n))
for tid, color in CLASSIC_LOOKS.items():
    doc.tags[tid].color, doc.tags[tid].advanced = color, True
doc._invalidate_tags()
biomes = list(CLASSIC_LOOKS)
hexes = list(doc.grid_order)
doc.begin("setup", kind="tags")
for h in hexes:
    doc.assign_tag([h], biomes[(h[0] // 3 + h[1] // 4) % len(biomes)])
doc.commit()
# Stage 8 calls presets palette icons (8.09).
star = (doc.palette_icon if hasattr(doc, "palette_icon") else doc.preset)("p_star")
doc.place_icon([h for i, h in enumerate(hexes) if i % 7 == 0], star)

if variant == "stack":
    from hexmap.sheets import SURFACE
    for name, index, color in (("Sky", 0, "#88aaff"), ("Caves", 2, "#553322")):
        lid = doc.add_level(name, index)
        doc.show_level(lid)
        doc.begin("fill", kind="paint")
        for h in hexes[::2]:
            doc.set_paint(h, color)
        doc.commit()
        doc.set_level_view(lid, shown=True, opacity=0.5)
    doc.show_level(SURFACE)
elif variant == "colors":
    pal = doc.palette(doc.duplicate_palette("pal_terrain"))
    swatches = [s for s in pal.swatches if isinstance(s.fill, str)][:6]
    for sw, tid in zip(swatches, biomes):
        doc.set_swatch_tags(pal.id, sw.id, [tid])
        doc.set_swatch_icons(pal.id, sw.id, [star.placed_copy(None, None)])
    doc.begin("paint", kind="paint")
    for i, h in enumerate(hexes):
        sw = swatches[(h[0] // 4 + h[1] // 3) % len(swatches)]
        doc.set_paint(h, sw.fill, link=(pal.id, sw.id))
    doc.commit()
    app.elevation_var.set(True)
    app._on_elevation_shading()
elif variant == "patterns":
    pats = doc.icon_palette("ipal_terrain_patterns").icons
    groups = {}
    for h in hexes:
        groups.setdefault(pats[(h[0] // 3 + h[1] // 4) % len(pats)].id, []).append(h)
    for iid, group in groups.items():
        doc.place_icon(group, doc.palette_icon(iid))
elif variant in ("shade-on", "shade-off"):
    app.elevation_var.set(variant == "shade-on")
    app._on_elevation_shading()

if bare and HAS_JOINTS:
    # Stage 11's tags bring pattern icons (11.15) and shading starts on (11.12): off,
    # the map draws what Stage 10's draws, so the two can be compared like for like.
    for t in doc.tags.values():
        if t.icon is not None and t.icon.shape == "pattern":
            t.icon = None
    doc._invalidate_tags()
    if variant not in ("shade-on", "shade-off"):
        app.elevation_var.set(False)
        app._on_elevation_shading()
app.labels_var.set(True)
app._on_labels()
settle(1.0)
mv = app.map_view

if variant in ("image", "image-over", "image-crop"):
    from PIL import Image, ImageDraw
    from hexmap.images import import_image
    pic = Image.new("RGB", (3000, 2200), (40, 90, 160))
    draw = ImageDraw.Draw(pic)
    for x in range(0, 3000, 60):
        draw.line([(x, 0), (x, 2200)], fill=(250, 250, 250), width=4)
    path = os.path.join(tempfile.mkdtemp(), "reference.jpg")
    pic.save(path, "JPEG")
    app.fit_view()
    settle(0.5)
    iid = app.add_image_layer("Reference", *import_image(path))
    if variant in ("image-over", "image-crop"):
        doc.move_layer(iid, -1)
    if variant == "image-crop" and hasattr(doc, "set_image_crop"):   # Stage 11 (11.10)
        doc.set_image_crop(iid, (0.25, 0.2, 0.25, 0.2))
    doc.set_image_view(iid, opacity=50)
    app.layers_panel.pick_image(None)
    settle(1.0)


class Ev:
    """A stand-in for a Tk mouse event (button 1 held)."""

    def __init__(self, x, y):
        self.x, self.y, self.state = x, y, 0x100


if variant == "move":
    from hexmap.legacy_ui.move_tool import MoveGesture
    for view in ("fitted", "zoomed"):
        app.fit_view()
        settle(0.5)
        if view == "zoomed":
            mv.set_size(42.0)
            mv.center_view()
            settle(0.5)
        on_screen = [h for h in hexes if h in app.renderer.cell_items]
        qs = sorted({h[0] for h in on_screen})
        rs = sorted({h[1] for h in on_screen})
        q0, r0 = qs[len(qs) // 2 - 8], rs[len(rs) // 2 - 5]
        block = [(q0 + i, r0 + j) for i in range(10) for j in range(10)]
        app.selection.set_many(block)
        app.selection_changed()
        settle(0.3)
        start = block[55]
        steps = []
        gesture = MoveGesture(mv, start, 0)
        for i in range(1, 9):
            x, y = mv.view.center((start[0] + i, start[1]))
            steps.append(timed(lambda: gesture.drag(Ev(x, y))))
        drop = timed(lambda: gesture.drop(Ev(x, y)))
        settle(0.3)
        print(f"{n*n:>6} move   {view:6} size {mv.size:5.1f}px drawn "
              f"{len(app.renderer.cell_items):5} drag {statistics.median(steps):5.1f}/"
              f"{max(steps):5.1f}  drop {drop:6.1f} ms", flush=True)
        doc.undo()
        settle(0.3)
    root.destroy()
    sys.exit()

if variant == "rubber":
    app.tool_var.set("select")
    app._on_tool_change()
    for view in ("fitted", "zoomed"):
        app.fit_view()
        settle(0.5)
        if view == "zoomed":
            mv.set_size(42.0)
            mv.center_view()
            settle(0.5)
        w, h = mv.canvas.winfo_width(), mv.canvas.winfo_height()
        x0, y0 = w * 0.1, h * 0.1
        press = Ev(x0, y0)
        press.state = 0x1   # Shift
        mv._on_left_press(press)
        steps = []
        for i in range(1, 13):
            x, y = x0 + w * 0.8 * i / 12, y0 + h * 0.8 * i / 12
            steps.append(timed(lambda: mv._on_left_drag(Ev(x, y))))
        drop = timed(lambda: mv._on_left_release(Ev(x, y)))
        print(f"{n*n:>6} rubber {view:6} size {mv.size:5.1f}px drawn "
              f"{len(app.renderer.cell_items):5} drag {statistics.median(steps):5.1f}/"
              f"{max(steps):5.1f}  release {drop:6.1f} ms  ({len(app.selection.hexes)} picked)",
              flush=True)
        app.clear_selection()
        settle(0.3)
    root.destroy()
    sys.exit()

if variant == "ui":
    def many(fn, k=40):
        return statistics.median(timed(fn) for _ in range(k))
    app.use_palette("pal_terrain")
    app.tool_var.set("paint")
    app._on_tool_change()
    settle(0.5)
    strip = many(app.strip.redraw)
    routes = many(app.path_bar.strip.redraw)
    cold = ""
    if hasattr(root, "_hexplore_shapes"):   # Stage 9.18 on: the strip's first draw,
        def first():                        # before its colors' hexagons are kept
            root.__dict__.pop("_hexplore_shapes", None)
            app.strip.redraw()
        cold = f"  first {many(first, 5):5.1f}"
    swatches = many(app._refresh_swatches)
    for key in ("section:Find", "section:Grid", "section:Tags", "section:Icons"):
        app.stash.stash(key)
    settle(0.3)
    stash = many(app.stash.refresh)
    layers = many(app.layers_panel.refresh, 200)
    tags = many(app.tag_panel.refresh)
    app.selection.set_many([hexes[len(hexes) // 2]])
    app.selection_changed()
    settle(0.5)
    details = many(app.details.refresh)
    section = app.sections["View"]
    fold = many(section.toggle)
    tools = [key for key, _ in __import__("hexmap.legacy_ui.map_view", fromlist=["TOOLS"]).TOOLS]

    def cycle():
        for key in tools:
            app.tool_var.set(key)
            app._on_tool_change()
    switch = many(cycle) / len(tools)
    print(f"{n*n:>6} ui     strip {strip:5.1f}{cold}  routes {routes:5.1f}  "
          f"swatches {swatches:5.1f}  stash {stash:5.1f}  layers {layers:5.1f}  "
          f"tags {tags:5.1f}  details {details:5.1f}  fold {fold:5.1f}  "
          f"tool {switch:5.1f} ms  ({look})", flush=True)
    root.destroy()
    sys.exit()

def add_paths(count, style="ps_river"):
    """`count` River paths of 20 steps, wandering from random corners."""
    from hexmap.paths import BETWEEN, hex_corners, corner_neighbors
    import random
    rnd = random.Random(9)
    for _ in range(count):
        cur = hex_corners(rnd.choice(hexes))[0]
        pts = [cur]
        while len(pts) < 21:
            nxt = [c for c in corner_neighbors(cur) if c not in pts]
            if not nxt:
                break
            cur = rnd.choice(nxt)
            pts.append(cur)
        doc.draw_path(BETWEEN, pts, style)
    settle(1.0)


if variant == "paths50":   # plain's measurements with 50 paths on the map
    add_paths(50)

if variant == "paths":
    from hexmap.paths import BETWEEN, hex_corners, corner_neighbors
    # An editable copy of River (Stage 10 on), so its width can change.
    styles_of_yours = hasattr(doc, "duplicate_path_style")
    river = doc.duplicate_path_style("ps_river") if styles_of_yours else "ps_river"
    add_paths(300, river)
    for view in ("fitted", "zoomed"):
        app.fit_view()
        settle(0.5)
        if view == "zoomed":
            mv.set_size(42.0)
            mv.center_view()
            settle(0.5)
        redraw = statistics.median(timed(mv.redraw) for _ in range(3))
        pans = [timed(lambda: mv.pan_by(14 if (i // 30) == 0 else -14, 0)) for i in range(60)]
        style = ""
        if styles_of_yours:   # wider and back, twice
            widths, first = [], doc.path_style(river).width
            for w in (first * 1.5, first, first * 1.5, first):
                widths.append(timed(lambda: (doc.update_path_style(river, width=w),
                                             root.update())))
                settle(0.2)
            style = f"  style {statistics.median(widths):6.1f}"
        start = hex_corners(hexes[len(hexes) // 2])[0]
        draw = timed(lambda: doc.draw_path(BETWEEN, [start, corner_neighbors(start)[0]],
                                           "ps_road"))
        settle(0.3)
        print(f"{n*n:>6} paths  {view:6} size {mv.size:5.1f}px redraw {redraw:6.1f}  "
              f"pan {statistics.median(pans):5.1f}/{max(pans):5.1f}  draw {draw:5.1f}"
              f"{style} ms", flush=True)
        doc.undo()
        settle(0.3)
    root.destroy()
    sys.exit()

if variant == "hover":
    add_paths(300)
    c = mv.canvas
    alt = 0x8   # Alt's bit in an X11 event (Linux, where this runs)
    for view in ("fitted", "zoomed"):
        app.fit_view()
        settle(0.5)
        if view == "zoomed":
            mv.set_size(42.0)
            mv.center_view()
            settle(0.5)
        w, h = c.winfo_width(), c.winfo_height()
        row = []
        for tool, state, name in (("select", 0, "select"), ("path", 0, "routes"),
                                  ("erase", alt, "erase+alt")):
            app.tool_var.set(tool)
            app._on_tool_change()
            settle(0.3)
            ts = []
            for i in range(200):
                x, y = 50 + (i * 37) % (w - 100), 50 + (i * 53) % (h - 100)
                ts.append(timed(lambda: c.event_generate("<Motion>", x=x, y=y,
                                                         state=state)))
            row.append(f"{name} {statistics.median(ts):5.2f}/{sorted(ts)[180]:5.2f}")
        print(f"{n*n:>6} hover  {view:6} size {mv.size:5.1f}px  " + "  ".join(row)
              + "  ms (median/p90)", flush=True)
    root.destroy()
    sys.exit()

if variant == "others":
    from hexmap.photos import AIR
    add_paths(300)
    doc.add_level("Sky", 0)
    for h in doc.grid_order:
        doc.set_paint(h, AIR)
    doc.seal_history() if hasattr(doc, "seal_history") else None
    settle(1.0)
    c = mv.canvas
    for view in ("fitted", "zoomed"):
        app.fit_view()
        settle(0.5)
        if view == "zoomed":
            mv.set_size(42.0)
            mv.center_view()
            settle(0.5)
        redraw = statistics.median(timed(mv.redraw) for _ in range(3))
        pans = [timed(lambda: mv.pan_by(14 if (i // 30) == 0 else -14, 0)) for i in range(60)]
        w, h = c.winfo_width(), c.winfo_height()
        ts = []
        for i in range(200):
            x, y = 50 + (i * 37) % (w - 100), 50 + (i * 53) % (h - 100)
            ts.append(timed(lambda: c.event_generate("<Motion>", x=x, y=y)))
        drawn = len(c.find_withtag("others"))
        print(f"{n*n:>6} others {view:6} size {mv.size:5.1f}px redraw {redraw:6.1f}  "
              f"pan {statistics.median(pans):5.1f}/{max(pans):5.1f}  hover "
              f"{statistics.median(ts):5.2f}/{sorted(ts)[180]:5.2f} ms  ({drawn} items)",
              flush=True)
    root.destroy()
    sys.exit()

if variant == "theme":
    if not HAS_THEMES:
        print(f"{n*n:>6} theme  (no themes before Stage 10)", flush=True)
        root.destroy()
        sys.exit()
    for view in ("fitted", "zoomed"):
        mv = app.map_view   # a switch builds the main window again, map view included
        app.fit_view()
        settle(0.5)
        if view == "zoomed":
            # Zoomed in by hand (center_view would make the view fit itself again, and
            # a switch would fit it).
            mv.set_size(42.0)
            mv.center_on(sorted(doc.grid_set)[len(doc.grid_set) // 2])
            settle(0.5)
        row = []
        for target in ("claude-classic", "color-no-216-190-216", "claude-classic",
                       "color-no-216-190-216", "pink-as-hell", "color-no-216-190-216"):
            t = time.perf_counter()
            app.set_theme(target)
            root.update()
            row.append((time.perf_counter() - t) * 1000)
            settle(0.3)
        mv = app.map_view
        print(f"{n*n:>6} theme  {view:6} size {mv.size:5.1f}px drawn "
              f"{len(app.renderer.cell_items):5} first {row[0]:6.1f}  "
              f"again {statistics.median(row[1:4]):6.1f}  pink {row[4]:6.1f}  "
              f"back {row[5]:6.1f} ms", flush=True)
    root.destroy()
    sys.exit()

if variant == "linkmap":
    from hexmap.legacy_ui.link_dialog import LinkMap
    win = tk.Toplevel(root)
    times = []
    for _ in range(3):
        m = LinkMap(win, app, 440, 300, lambda h: None)
        m.canvas.pack()
        times.append(timed(lambda: m.show(doc.sheet.level)))
        m.canvas.destroy()
    m = LinkMap(win, app, 440, 300, lambda h: None)
    m.canvas.pack()
    m.show(doc.sheet.level)
    settle(0.3)

    pans, zooms = [], []
    m._on_press(Ev(200, 150))
    for i in range(40):
        x = 200 + (i + 1) * 6
        pans.append(timed(lambda: m._on_drag(Ev(x, 150))))
    for i in range(10):
        zooms.append(timed(lambda: m.zoom(1 if i % 2 == 0 else -1, 220, 150)))
    print(f"{n*n:>6} linkmap open {statistics.median(times):6.1f}/{max(times):6.1f}  "
          f"pan {statistics.median(pans):5.1f}/{max(pans):5.1f}  "
          f"zoom {statistics.median(zooms):5.1f}/{max(zooms):5.1f} ms", flush=True)
    root.destroy()
    sys.exit()

for view in ("fitted", "zoomed"):
    app.fit_view()
    settle(0.5)
    if view == "zoomed":
        mv.set_size(42.0)
        mv.center_view()
        settle(0.5)
    redraw = statistics.median(timed(mv.redraw) for _ in range(3))
    pans = []
    for i in range(60):
        pans.append(timed(lambda: mv.pan_by(14 if (i // 30) == 0 else -14, 0)))
    settle(0.3)
    on_screen = [h for h in hexes if h in app.renderer.cell_items][:400]
    paint, tag = [], []
    doc.begin("Paint", kind="paint")
    for h in on_screen[:40]:
        paint.append(timed(lambda: doc.set_paint(h, "#ff00ff")))
    doc.commit()
    doc.begin("Tag", kind="tags")
    for h in on_screen[40:80]:
        tag.append(timed(lambda: doc.assign_tag([h], "t_village")))
    doc.commit()
    settle(0.6)
    print(f"{n*n:>6} {variant:6} {view:6} size {mv.size:5.1f}px drawn "
          f"{len(app.renderer.cell_items):5} redraw {redraw:6.1f}  "
          f"pan {statistics.median(pans):5.1f}/{max(pans):5.1f}  "
          f"paint {statistics.median(paint):5.1f}/{max(paint):5.1f}  "
          f"tag {statistics.median(tag):5.1f}/{max(tag):5.1f} ms  ({look})", flush=True)
    doc.undo()
    doc.undo()
    settle(0.3)
root.destroy()
