"""perf6.py APP_DIR N: time a pan step, painting one hex and tagging one hex on an
N x N map (tag colors, icons on every 7th hex, labels on), window 1366 x 768, fitted
and zoomed to 42 px. Prints one line per view. Run under xvfb-run."""
import os, statistics, sys, tempfile, time
app_dir, n = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, app_dir)
os.environ["HEXMAP_USER_DATA"] = tempfile.mkdtemp()
import tkinter as tk
from hexmap.legacy_ui.app import HexMapApp
from hexmap.model import GridSpec
root = tk.Tk(); root.geometry("1366x768+0+0")
app = HexMapApp(root); doc = app.doc
def settle(t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update(); time.sleep(0.005)
settle(0.5)
app.settings.set("expand_maximum", 250)
doc.new_map(GridSpec("Rectangle", True, n, n))
biomes = ["t_ocean", "t_forest", "t_grassland", "t_desert", "t_mountain", "t_swamp"]
hexes = list(doc.grid_order)
doc.begin("setup", kind="tags")
for i, h in enumerate(hexes):
    doc.assign_tag([h], biomes[(h[0] // 3 + h[1] // 4) % len(biomes)])
doc.commit()
star = doc.preset("p_star")
doc.place_icon([h for i, h in enumerate(hexes) if i % 7 == 0], star)
app.labels_var.set(True); app._on_labels() if hasattr(app, "_on_labels") else None
settle(1.0)
mv = app.map_view
def timed(fn):
    t = time.perf_counter(); fn(); root.update_idletasks(); return (time.perf_counter() - t) * 1000
for view in ("fitted", "zoomed"):
    app.fit_view(); settle(0.5)
    if view == "zoomed":
        mv.set_size(42.0); mv.center_view(); settle(0.5)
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
    print(f"{n*n:>6} {view:6} size {mv.size:5.1f}px drawn {len(app.renderer.cell_items):5} "
          f"redraw {redraw:6.1f}  pan {statistics.median(pans):5.1f}/{max(pans):5.1f}  "
          f"paint {statistics.median(paint):5.1f}/{max(paint):5.1f}  "
          f"tag {statistics.median(tag):5.1f}/{max(tag):5.1f} ms", flush=True)
    doc.undo(); doc.undo(); settle(0.3)
root.destroy()
