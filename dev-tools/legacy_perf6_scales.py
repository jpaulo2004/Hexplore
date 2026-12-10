"""perf6_scales.py APP_DIR: time diving into a hex of a 100 x 100 map, the redraw and
pan at Region, painting and tagging a small hex there, and backing up. Xvfb, 1366 x 768."""
import os, statistics, sys, tempfile, time
sys.path.insert(0, sys.argv[1])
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
def timed(fn):
    t = time.perf_counter(); fn(); root.update_idletasks(); return (time.perf_counter() - t) * 1000
settle(0.5)
app.settings.set("expand_maximum", 250)
doc.new_map(GridSpec("Rectangle", True, 100, 100))
biomes = ["t_ocean", "t_forest", "t_grassland", "t_desert", "t_mountain", "t_swamp"]
doc.begin("setup", kind="tags")
for h in list(doc.grid_order):
    doc.assign_tag([h], biomes[(h[0] // 3 + h[1] // 4) % len(biomes)])
doc.commit()
app.labels_var.set(True)
settle(1.0)
mv = app.map_view
dives, ups, redraws, pans, paint, tag = [], [], [], [], [], []
for i, big in enumerate([(50, 50), (20, 30), (70, 60), (40, 80), (10, 10)]):
    dives.append(timed(lambda: app.dive_at(big))); settle(0.3)
    redraws.append(statistics.median(timed(mv.redraw) for _ in range(3)))
    pans += [timed(lambda: mv.pan_by(14 if j < 15 else -14, 0)) for j in range(30)]
    small = doc.focus_hexes()
    doc.begin("Paint", kind="paint")
    paint += [timed(lambda: doc.set_paint(h, "#ff00ff")) for h in small[:10]]
    doc.commit()
    doc.begin("Tag", kind="tags")
    tag += [timed(lambda: doc.assign_tag([h], "t_village")) for h in small[10:20]]
    doc.commit(); settle(0.3)
    ups.append(timed(app.scale_up)); settle(0.3)
print(f"drawn at Region {len(app.renderer.cell_items) if doc.sheet.scale else '-'}; "
      f"dive {statistics.median(dives):.1f}/{max(dives):.1f}  back up {statistics.median(ups):.1f}/{max(ups):.1f}  "
      f"Region redraw {statistics.median(redraws):.1f}  pan {statistics.median(pans):.1f}/{max(pans):.1f}  "
      f"paint {statistics.median(paint):.1f}/{max(paint):.1f}  tag {statistics.median(tag):.1f}/{max(tag):.1f} ms")
root.destroy()
