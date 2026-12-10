"""perf8.py APP_DIR N [plain|stack|colors|linkmap|image|image-over|move]: perf7.py's
measurements, which also run on Stage 7's folder (so both stages can be timed on the
same machine), plus Stage 8's. An N x N map (biome tags, a star icon on every 7th
hex, labels on), window 1366 x 768, fitted and zoomed to 42 px. Stage 7 and 8 start
the biome tags plain, so their Stage 6 colors are switched back on, for a map as
colorful as Stage 6's. Run under xvfb-run; prints one line per view.

- plain: as perf6.py: a redraw, a pan step (14 pixels), painting and tagging one hex.
- stack: two more Levels, every hex painted, shown over and under at 50%.
- colors: every hex painted from a palette copy whose colors carry a tag and a star
  icon (color tags and color icons, 7.04 and 7.05), and elevation shading on (7.23).
- linkmap: the link dialog's simplified map (7.19) of the whole map: opening it, a pan
  step and a zoom step.
- image (Stage 8): a 3000 x 2200 picture as an image layer, where a new one goes
  (under the Surface, 8.15), shown at 50%, fitted over the map; image-over: the same
  moved over the Surface.
- move (Stage 8): the Move tool dragging a 10 x 10 selection (100 hexes) one hex at a
  time across the map (a drag step), and the drop (the move itself, one undo step).
"""
import os
import statistics
import sys
import tempfile
import time

app_dir, n = sys.argv[1], int(sys.argv[2])
variant = sys.argv[3] if len(sys.argv) > 3 else "plain"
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

app.labels_var.set(True)
app._on_labels()
settle(1.0)
mv = app.map_view

if variant in ("image", "image-over"):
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
    if variant == "image-over":
        doc.move_layer(iid, -1)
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
          f"tag {statistics.median(tag):5.1f}/{max(tag):5.1f} ms", flush=True)
    doc.undo()
    doc.undo()
    settle(0.3)
root.destroy()
