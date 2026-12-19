"""perf12.py N [rows...] [--theme ID] [--out FILE]: the new screen's timings in headless
Google Chrome (12.03), on the map perf11.py times the old screen on (an N x N map,
biome tags with their Stage 6 colors, so every hex is patterned by its tag (11.15), a
star icon on every 7th hex, labels on), with drop shadows and hex borders on, in a
1366 x 768 window, fitted and zoomed in to 42 px. Run it beside
`perf11.py APP_DIR N plain` (and the other rows) on the same machine; 2,500 hexes is
N=50, 10,000 is N=100.

Rows (each the median of several, in ms; the screen measures them itself, from the
event to the frame drawn, `hexplore.perf` in hexmap/screen/perf.js):
- start: from the engine starting (user_data and the map loaded) to the map drawn in
  the page (the browser already running);
- open: opening the map again (File > Open's work: the engine loads it, the screen
  gets the snapshot and draws it);
- pan, zoom, hover, paint, stroke: a pan step (14 pixels), a zoom step, the pointer
  moved to another hex, painting one hex, and one hex of a stroke (12.04 on);
- palette, strip: switching the Swatch Tool's palette, and scrolling its strip (12.16);
- stamp, stampstroke, iconpalette: stamping one hex with the Icon Tool, one hex of an
  Icon Tool stroke, and switching the icon palette (13.01);
- routehover, routepoint: the pointer moved onto another route with the Route Tool, to
  the route lit up (the map never drawn again), and a drawn route's next point, to the
  draft drawn (13.04; 300 routes are put on the map before them and taken off after);
- card: a swatch's preview card opened, from asking the engine to the card laid out
  (13.07);
- landmarkpan: a pan step zoomed in with a landmark on every hex (13.02; the landmarks
  are put on the map just before it, so run it last).
- levels: the working Level switched by a click on its row in the Layers list, on the
  map with 20 Levels, to its map drawn (14.03; the Levels are added before the row)
- modes: Annotate, Showcase and Paint in turn, from the request to the map drawn in the
  mode (14.09)
- details100: Hex details for a selection of 100 hexes, from the selection's request to
  the right panel's form drawn (14.12; the right panel open)
- find: a search typed into Find, with Dim others and Highlight on, from Find asking the
  engine to its results listed (the first 1,000) and the map drawn with them; "pause" is
  the wait for the typing to stop before it, counted apart (14b)
- imagedrag: one step of dragging a picked image's corner, the image over 60% of the
  view, to the picture, its handles and its number boxes drawn; "first" is the step that
  starts the drag, which draws the map under the image again, once, and "drawn" counts
  the parts of the map drawn by all the steps after it (0: never the map) (14b; the image
  is put on the map just before it)
- picturepan: a pan step with 1,000 picture icons on the map (15.16; the picture icons
  are placed just before it)
- editordrag: one step of dragging an icon in the icon editor, from the pointer move to
  the frame after it (15.16); "drawn" is the step's own work, from the pointer move to
  the canvas and number boxes drawn (the screen draws a drag alone, so a step waits for
  no engine reply: "step" is then mostly the wait for the next frame)
- export: exporting the whole map to PNG (at N=50, 2,500 hexes; 15.16): "draw" is chunked
  offscreen rendering + PNG encode, "total" includes engine export.start and HTTP upload
A row the screen can't measure yet prints "-".
"""

import os
import shutil
import statistics
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from chrome import CHROME, Browser  # noqa: E402

CLASSIC_LOOKS = {"t_ocean": "#3d6fb0", "t_grassland": "#9cc35b", "t_forest": "#3e8a45",
                 "t_desert": "#e0c27a", "t_mountain": "#8c7b6b", "t_swamp": "#6b7a45"}
ROWS = ("start", "open", "pan", "zoom", "hover", "paint", "stroke", "palette", "strip",
        "stamp", "stampstroke", "iconpalette", "routehover", "routepoint", "card", "landmarkpan",
        "levels", "modes", "details100", "find", "imagedrag", "picturepan", "editordrag", "export")
ROUTE_ROWS = ("routehover", "routepoint")


def make_map(n, path):
    """perf11.py's map, saved as a .hexmap."""
    from hexmap import storage
    from hexmap.model import Document, GridSpec, starter_library
    doc = Document(starter_library())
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
    doc.place_icon([h for i, h in enumerate(hexes) if i % 7 == 0], doc.palette_icon("p_star"))
    storage.write_map(path, doc)


def classic_looks(engine):
    """The biome tags' Stage 6 colors, as perf11.py switches them on in the app (a map
    takes its library tags' looks from the library, so they are set in the engine)."""
    from hexmap.model import Change

    def run(e):
        doc = e.doc
        for tid, color in CLASSIC_LOOKS.items():
            doc.tags[tid].color, doc.tags[tid].advanced = color, True
        doc._invalidate_tags()
        doc._emit(Change(tags=True))
    engine.call(run)


def routes_everywhere(engine, n):
    """300 routes (13.04's rows): on every third row of hexes, ten Through routes of
    eight hexes each, in the River palette's styles in turn. Gives back their ids."""
    from hexmap.hexmath import offset_to_axial

    def run(e):
        doc = e.doc
        styles = [st.id for st in doc.route_palette_of("ps_river").styles]
        ids = []
        rows = max(1, min(30, n // 3))
        per = max(1, min(10, n // 10))
        while rows * per < 300 and per < n // 9:
            per += 1
        for i in range(rows):
            for j in range(per):
                pts = [offset_to_axial(10 * j + 1 + c, 3 * i + 1, doc.pointy) for c in range(8)]
                pts = [h for h in pts if h in doc.view_set]
                if len(pts) >= 2:
                    ids.append(doc.draw_path("through", pts, styles[len(ids) % len(styles)]))
        return [i for i in ids if i]
    return engine.call(run)


def routes_gone(engine, ids):
    def run(e):
        for pid in ids:
            e.doc.delete_path(pid)
    engine.call(run)


def twenty_levels(engine):
    """19 Levels more (14.03's row), each with paint on every tenth hex."""
    def run(e):
        doc = e.doc
        order = list(doc.view_order)
        for i in range(19):
            doc.add_level(f"Level {i + 2}", len(doc.levels))
            for h in order[i::10]:
                doc.set_paint(h, "#%02x6040" % (40 + 10 * i))
        doc.show_level(doc.levels[0].id)
    engine.call(run)


def an_image(engine):
    """An image layer under the working Level (14b's drag row)."""
    from helpers import tiny_png
    from hexmap.images import image_name
    data = tiny_png(1500, 1000, (200, 180, 140, 255))
    engine.call(lambda e: e.doc.add_image("Perf", image_name(data, ".png"), data, (1500, 1000),
                                          (5.0, 5.0, 6.0, 4.0, 0.0)))


def landmarks_everywhere(engine):
    """A landmark on every hex, the 37 in turn (13.02's pan row)."""
    def run(e):
        doc = e.doc
        icons = [i for p in doc.all_icon_palettes() if p.id in (
            "ipal_where_people_live", "ipal_wonders_and_monuments", "ipal_danger_and_mystery")
            for i in p.icons]
        hexes = list(doc.grid_order)
        for k, icon in enumerate(icons):
            doc.place_icon(hexes[k::len(icons)], icon)
    engine.call(run)


def picture_icons(engine):
    """1,000 picture icons placed across the map (15.16's picturepan row)."""
    import io
    from PIL import Image
    from hexmap import photos
    from hexmap.icons import IMAGE, Icon

    pics = []
    for rgb in ((210, 90, 60, 220), (70, 160, 210, 220), (140, 190, 75, 220), (195, 145, 70, 220)):
        im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        im.paste(rgb, (10, 10, 54, 54))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        buf.seek(0)
        pid, data, alpha = photos.import_picture(buf)
        pics.append((pid, data, alpha))

    def run(e):
        doc = e.doc
        for pid, data, _alpha in pics:
            e.files.photo_store.write(pid, data)
        hexes = list(doc.grid_order)
        total = len(hexes)
        picked = [hexes[(i * total) // 1000] for i in range(min(1000, total))]
        for idx, (pid, _, alpha) in enumerate(pics):
            batch = picked[idx::len(pics)]
            if batch:
                doc.place_icon(batch, Icon(shape=IMAGE, picture=pid, picture_name=pid,
                                           picture_transparent=alpha))
    engine.call(run)


def main():
    args = sys.argv[1:]
    out = None
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
    theme = None
    if "--theme" in args:
        i = args.index("--theme")
        theme = args[i + 1]
        del args[i:i + 2]
    n = int(args[0])
    rows = [r for r in args[1:] if r in ROWS] or list(ROWS)
    if CHROME is None:
        sys.exit("perf12 needs Google Chrome")
    tmp = tempfile.mkdtemp(prefix="perf12-")
    os.environ["HEXMAP_USER_DATA"] = os.path.join(tmp, "user_data")
    os.makedirs(os.environ["HEXMAP_USER_DATA"])
    from hexmap.settings import Settings
    s = Settings()
    s.set("elevation_shading", True)
    s.set("gaps", {"paint": True, "annotate": False, "showcase": False})
    # The paint and stroke rows time painting: a stroke starting at the map's edge would
    # otherwise grow the map (Auto-expand Canvas) and time that too.
    s.set("auto_expand", False)
    if theme:
        s.set("theme", theme)
    s.save()
    map_path = os.path.join(tmp, f"perf{n}.hexmap")
    make_map(n, map_path)
    from hexmap.door import Engine
    from hexmap.server import Door
    browser = Browser()
    results = {}
    try:
        t0 = time.perf_counter()
        engine = Engine(path=map_path).start()
        classic_looks(engine)
        door = Door(engine).start()
        page = browser.new_page(door.url, (1366, 768))
        page.wait("hexplore.ready && hexplore.ready()", timeout=120)
        page.settle(120)
        results["start"] = [(time.perf_counter() - t0) * 1000]
        page.eval("hexplore.perf && hexplore.perf.setup && hexplore.perf.setup({labels: true})")
        page.settle(60)
        route_ids = None
        for row in rows:
            if row == "start":
                continue
            if row == "open":   # opening takes the library's looks again: put them back after
                got = page.eval("hexplore.perf.run('open')", timeout=300)
                results[row] = got
                classic_looks(engine)
                page.settle(120)
                continue
            if row in ROUTE_ROWS and route_ids is None:
                route_ids = routes_everywhere(engine, n)
                # The engine sends them unasked: wait for them to come.
                page.wait(f"hexplore.routes.data && hexplore.routes.data.units.length >= {len(route_ids)}",
                          timeout=120)
                page.settle(120)
            if row not in ROUTE_ROWS and route_ids is not None:
                routes_gone(engine, route_ids)
                route_ids = []
                page.settle(120)
            if row == "landmarkpan":
                landmarks_everywhere(engine)
                page.settle(120)
            if row == "levels":
                twenty_levels(engine)
                page.wait("hexplore.layersSection.data.rows.length >= 20", timeout=120)
                page.settle(120)
            if row == "imagedrag":
                an_image(engine)
                page.wait("hexplore.images.entries.length > 0", timeout=120)
                page.settle(120)
            if row == "picturepan":
                picture_icons(engine)
                page.wait("hexplore.map.pictures && [...hexplore.map.pictures.items.values()].some(i => i.ready)",
                          timeout=120)
                page.settle(120)
            if row == "export":
                class _ExportNative:
                    @staticmethod
                    def ask_export_path(_initial, _fmt="png", _start=None):
                        return os.path.join(tmp, "perf-export.png")
                engine.native = _ExportNative()
            got = page.eval(f"hexplore.perf && hexplore.perf.has('{row}') ? "
                            f"hexplore.perf.run('{row}') : null", timeout=300)
            if got is not None:
                results[row] = got
        errors = list(page.errors)
        page.close()
        door.stop()
        engine.stop()
    finally:
        browser.close()
        shutil.rmtree(tmp, ignore_errors=True)
    lines = []
    for row in rows:
        got = results.get(row)
        if got is None:
            lines.append(f"{n * n:>6} {row:8} -")
        elif isinstance(got, dict):   # {view: [ms...]}
            parts = [f"{view} {statistics.median(v):6.1f}/{max(v):6.1f}"
                     for view, v in got.items() if v]
            lines.append(f"{n * n:>6} {row:8} " + "  ".join(parts) + " ms (median/max)")
        else:
            lines.append(f"{n * n:>6} {row:8} {statistics.median(got):7.1f} ms")
    text = "\n".join(lines)
    print(text, flush=True)
    if errors:
        print("console errors:", errors, file=sys.stderr)
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
