"""shot13.py NAME [OUT_DIR]: Stage 13's screenshots of the new screen, by name (headless
Chrome; docs/stage13-screenshots/ unless given). `python dev-tools/shot13.py list` lists
them. Each shot starts an engine on a fresh user_data, as the tests do."""

import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from chrome import CHROME, Browser  # noqa: E402

SHOTS = {}


def shot(fn):
    SHOTS[fn.__name__.replace("_", "-")] = fn
    return fn


class Session:
    """An engine with its door and a page of the new screen."""

    def __init__(self, size=(1366, 768), settings=None, prepare=None, map_path=None):
        self.tmp = tempfile.mkdtemp(prefix="shot13-")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(self.tmp, "user_data")
        from hexmap.settings import Settings
        s = Settings()
        for k, v in (settings or {}).items():
            s.set(k, v)
        s.save()
        from hexmap.door import Engine
        from hexmap.server import Door
        self.engine = Engine(path=map_path).start()
        if prepare:
            self.engine.call(prepare)
        self.door = Door(self.engine).start()
        self.browser = Browser(size=size)
        self.page = self.browser.new_page(self.door.url, size)
        self.page.map_relative = True
        self.page.wait("hexplore.ready && hexplore.ready()", timeout=120)
        self.page.settle(60)

    def close(self):
        errors = list(self.page.errors)
        self.browser.close()
        self.door.stop()
        self.engine.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)
        if errors:
            print("console errors:", errors, file=sys.stderr)


def side_by_side(images, gap=16, bg=(255, 255, 255)):
    from PIL import Image
    w = sum(im.width for im in images) + gap * (len(images) - 1)
    h = max(im.height for im in images)
    out = Image.new("RGB", (w, h), bg)
    x = 0
    for im in images:
        out.paste(im.convert("RGB"), (x, 0))
        x += im.width + gap
    return out


SHADOW_SETTINGS = {"elevation_shading": True, "shadow_light": 0,
                   "gaps": {"paint": False, "annotate": False, "showcase": False},
                   "view_updates": ["stage11-shading-on"]}


def shadow_spot_png(size=143.0, at=(549.0, 206.0), pointy=True):
    """The user's picture's spot (13.00) drawn by the new screen at the picture's size:
    888 x 405 of the map, hex A's centre at `at` (found by matching the picture)."""
    import io
    from PIL import Image
    from test_screen_stage13 import picture_spot
    spot = {}

    def prepare(e):
        spot.update(picture_spot(e.doc, pointy))
    s = Session((1200, 700), SHADOW_SETTINGS, prepare)
    try:
        a = spot["A"]
        s.page.eval(f"""(() => {{ const m = hexplore.map; m.zoomTo({size}, 0, 0); m.endGlide();
            m.frameNow(); const [x, y] = m.centerOf({a[0]}, {a[1]});
            m.panBy({at[0]} - x, {at[1]} - y); }})()""")
        s.page.settle()
        return Image.open(io.BytesIO(s.page.screenshot(clip=(0, 0, 888, 405)))).convert("RGB")
    finally:
        s.close()


def picture_lower_half():
    from PIL import Image
    m = Image.open(os.path.join(ROOT, "docs", "mockups", "stage-12", "1-shadow-ends.png"))
    return m.convert("RGB").crop((17, 553, 905, 958))


def difference(a, b, threshold=24):
    """The difference image: grey where the two agree, red where they differ by more
    than `threshold` in any channel (antialiasing shows as thin red lines along edges),
    and the count of such pixels."""
    from PIL import Image, ImageChops
    d = ImageChops.difference(a, b)
    px = d.load()
    out = Image.blend(a, Image.new("RGB", a.size, (255, 255, 255)), 0.75)
    op = out.load()
    n = 0
    for y in range(a.height):
        for x in range(a.width):
            r, g, bb = px[x, y]
            if max(r, g, bb) > threshold:
                op[x, y] = (220, 0, 0)
                n += 1
    return out, n


@shot
def shadow_ends(out):
    pic = picture_lower_half()
    new = shadow_spot_png()
    diff, n = difference(pic, new)
    side_by_side([pic, new, diff]).save(
        os.path.join(out, "00-shadow-ends-your-picture-the-new-screen-and-the-difference.png"))
    print("differing pixels:", n)


# ------------------------------------------------------------ the rest of the stage
STARTER = os.environ.get("HEXPLORE_STARTER_MAP")
LIGHT = "a-color-similar-to-slate"


def png(page, clip=None):
    import io
    from PIL import Image
    data = page.screenshot(clip=clip, whole=True) if clip else page.screenshot(whole=True)
    return Image.open(io.BytesIO(data)).convert("RGB")


def stack(images, gap=12, bg=(255, 255, 255)):
    from PIL import Image
    w = max(im.width for im in images)
    h = sum(im.height for im in images) + gap * (len(images) - 1)
    out = Image.new("RGB", (w, h), bg)
    y = 0
    for im in images:
        out.paste(im, (0, y))
        y += im.height + gap
    return out


def rect(page, sel):
    return page.eval(f"""(() => {{ const e = document.querySelector({sel!r});
        if (!e) return null; const r = e.getBoundingClientRect();
        return [r.left, r.top, r.width, r.height]; }})()""")


def center(page, h):
    return page.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")


def mid_hexes(page, n, row=0.5):
    return [tuple(h) for h in page.eval(f"""(() => {{ const m = hexplore.map;
        const on = m.hexes.filter(([q, r]) => {{ const [x, y] = m.centerOf(q, r);
          return x > 80 && y > 80 && x < m.cssW - 80 && y < m.cssH - 80; }});
        const mid = on[Math.floor(on.length * {row})];
        return on.filter(([, r]) => r === mid[1]).sort((a, b) => a[0] - b[0]).slice(2, 2 + {n}); }})()""")]


def zoom(page, size):
    page.eval(f"(() => {{ const m = hexplore.map; m.zoomTo({size}, m.cssW / 2, m.cssH / 2); m.endGlide(); m.frameNow(); }})()")
    page.settle()


def tool(page, key, name):
    page.key(key)
    page.wait(f"hexplore.frame.tool === '{name}'")
    page.settle()


def toolbar(page):
    w = page.eval("window.innerWidth")
    return png(page, (0, 0, w, 72))


def keydown(page, key, code, vk, bits):
    page._modifier(key, True, bits) if key in ("Shift", "Ctrl", "Alt") else page.send(
        "Input.dispatchKeyEvent", {"type": "keyDown", "key": key, "code": code,
                                   "windowsVirtualKeyCode": vk, "text": key})


@shot
def icon_rows(out):
    """The Icon Tool's row with each landmark palette (13.01, 13.02)."""
    s = Session((1600, 900), map_path=STARTER)
    try:
        tool(s.page, "3", "stamp")
        rows = []
        for pid in ("ipal_where_people_live", "ipal_wonders_and_monuments", "ipal_danger_and_mystery"):
            s.page.eval(f"hexplore.link.request('icon_palette', {{id: '{pid}'}}); true")
            s.page.wait(f"hexplore.iconTool.strip.active === '{pid}'")
            s.page.settle()
            rows.append(toolbar(s.page))
        stack(rows).save(os.path.join(out, "01-icon-tool-row-with-each-landmark-palette.png"))
    finally:
        s.close()


def landmark_map(theme):
    def prepare(e):
        d = e.doc
        pals = ["ipal_where_people_live", "ipal_wonders_and_monuments", "ipal_danger_and_mystery"]
        icons = [i for pid in pals for i in d.icon_palette(pid).icons]
        hexes = [h for h in d.view_order if h in d.cells]
        step = max(1, len(hexes) // 200)
        for i, icon in enumerate(icons):
            h = hexes[(i * 7 * step + len(hexes) // 3) % len(hexes)]
            d.place_icon([h], icon)
        d.seal_history()
    s = Session((1200, 760), {"theme": theme}, prepare, map_path=STARTER)
    try:
        zoom(s.page, 46)
        return png(s.page)
    finally:
        s.close()


@shot
def landmark_maps(out):
    """The Starter Map with the 37 landmarks on it, dark and light (13.02)."""
    side_by_side([landmark_map("color-no-216-190-216"), landmark_map(LIGHT)]).save(
        os.path.join(out, "02-landmarks-on-a-map-dark-and-light.png"))


@shot
def move_modes(out):
    """Move while dragging: the ghost and the row, for move, Shift (swap) and Ctrl
    (duplicate) (13.03)."""
    shots = []
    for keys in ((), ("Shift",), ("Ctrl",)):
        s = Session((1366, 768), {"auto_expand": False}, map_path=STARTER)
        try:
            p = s.page
            zoom(p, 34)
            tool(p, "4", "move")
            # A hex of the yellow field, dragged right onto the grass.
            marked = s.engine.call(lambda e: [list(h) for h in e.doc.view_order
                                              if e.doc.cells.get(h) and e.doc.cells[h].icons])
            a = next(h for h in marked if 100 < center(p, h)[0] < 900 and 80 < center(p, h)[1] < 400)
            x, y = center(p, a)
            p.move(x, y)
            p.press(x, y)
            p.move(x + 90, y + 30, buttons=1)
            p.move(x + 200, y + 70, buttons=1)
            bits = 0
            for k in keys:
                bits |= {"Shift": 8, "Ctrl": 2}[k]
                p._modifier(k, True, bits)
            p.move(x + 201, y + 71, buttons=1, mods=bits)
            p.settle()
            import time
            time.sleep(0.3)
            img = png(p)
            shots.append(img.crop((0, 0, 1366, 470)))
            p._modifier(keys[0], False, 0) if keys else None
            p.key("Escape")
        finally:
            s.close()
    stack(shots).save(os.path.join(out, "03-move-while-dragging-move-swap-duplicate.png"))


@shot
def routes(out):
    """The Route Tool drawing a route, the lit route, and a route's right-click menu
    (13.04)."""
    import time
    s = Session((1366, 768), {"auto_expand": False}, map_path=STARTER)
    try:
        p = s.page
        zoom(p, 40)
        tool(p, "w", "path")
        hexes = mid_hexes(p, 6, 0.55)
        p.eval("hexplore.link.request('route_style', {id: 'ps_road'}); true")
        p.eval("hexplore.link.request('route_kind', {kind: 'through'}); true")
        p.settle()
        x, y = center(p, hexes[0])
        p.move(x, y)
        p.press(x, y)
        for h in hexes[1:5]:
            p.move(*center(p, h), buttons=1)
            time.sleep(0.05)
        p.wait("hexplore.routeTool.draft && hexplore.routeTool.draft.n >= 4")
        p.settle()
        png(p).save(os.path.join(out, "04-route-tool-drawing-a-route.png"))
        p.release_mouse(*center(p, hexes[4]))
        p.settle()
        (ax, ay), (bx, by) = center(p, hexes[1]), center(p, hexes[2])
        p.move(ax + (bx - ax) * 0.4, ay + (by - ay) * 0.4 + 8)
        p.wait("!!hexplore.routeTool.lit")
        p.settle()
        png(p).save(os.path.join(out, "05-the-lit-route.png"))
        p.press(ax + (bx - ax) * 0.4, ay + (by - ay) * 0.4, button="right")
        p.release_mouse(ax + (bx - ax) * 0.4, ay + (by - ay) * 0.4, button="right")
        p.wait("!!document.querySelector('.hx-menu')")
        r = rect(p, ".hx-menu .hx-menu-item:nth-child(4)") or rect(p, ".hx-menu")
        mi = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].findIndex(e => e.textContent.includes('Change style'))")
        items = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].map(e => e.getBoundingClientRect().toJSON())")
        it = items[mi]
        p.move(it["x"] + 20, it["y"] + it["height"] / 2, origin=(0, 0))
        time.sleep(0.6)
        p.settle()
        png(p).save(os.path.join(out, "06-a-routes-right-click-menu.png"))
        del r
    finally:
        s.close()


def old_erase_row(width):
    """The old screen's toolbar at `width`, Erase picked, Ctrl+Shift+Alt held."""
    import subprocess
    import tkinter as tk
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix="shot13-old-")
    os.environ["HEXMAP_USER_DATA"] = os.path.join(tmp, "user_data")
    from hexmap.legacy_ui import app as app_module
    root = tk.Tk()
    root.geometry(f"{width}x800+0+0")
    app = app_module.HexMapApp(root)
    if STARTER:
        app.load_path(STARTER)
    root.geometry(f"{width}x800+0+0")   # after the app sets its own size
    for _ in range(80):
        root.update()
    app.tool_var.set("erase")
    app._on_tool_change()
    app.show_erase_mode(0x1 | 0x4 | 0x8)
    for _ in range(40):
        root.update()
    path = os.path.join(tmp, "old.png")
    subprocess.run(["import", "-window", "root", "-crop", f"{width}x110+0+0", path], check=True)
    img = Image.open(path).convert("RGB")
    img.load()
    root.destroy()
    shutil.rmtree(tmp, ignore_errors=True)
    return img


def new_erase_row(width):
    s = Session((width, 800), map_path=STARTER)
    try:
        p = s.page
        tool(p, "q", "erase")
        p._modifier("Ctrl", True, 2)
        p._modifier("Shift", True, 10)
        p._modifier("Alt", True, 11)
        p.wait("[...document.querySelectorAll('.hx-erase-chip.hx-lit')].length === 4")
        p.settle()
        return toolbar(p)
    finally:
        s.close()


@shot
def erase_rows(out):
    """Erase's row at 1,280 and 1,600 pixels, the old screen's above the new one's,
    Ctrl+Shift+Alt held (13.05). Run it under Xvfb (the old screen draws there)."""
    shots = []
    for w in (1280, 1600):
        shots += [old_erase_row(w), new_erase_row(w)]
    stack(shots, gap=20).save(os.path.join(out, "07-erase-row-old-and-new-at-1280-and-1600-ctrl-shift-alt.png"))


@shot
def portals(out):
    """The Portal Tool's line across Levels, and the marker window (13.06)."""
    import time
    s = Session((1366, 768), {"auto_expand": False}, map_path=STARTER)
    try:
        p = s.page
        zoom(p, 40)
        tool(p, "e", "link")
        a = mid_hexes(p, 1, 0.4)[0]
        p.click(*center(p, a))
        p.wait("!!hexplore.portalTool.data.start")
        p.key("z")
        p.wait("hexplore.portalTool.data.start && hexplore.portalTool.data.start.other")
        p.settle()
        x, y = center(p, a)
        p.move(x + 230, y + 150)
        p.settle()
        time.sleep(0.3)
        png(p).save(os.path.join(out, "08-portal-tool-line-across-levels.png"))
        p.key("Escape")
        p.eval("(hexplore.portalTool.chooseMarker(), 1)")
        p.wait("!!document.querySelector('.hx-marker-grid')")
        time.sleep(0.4)
        p.settle()
        png(p).save(os.path.join(out, "09-the-marker-window.png"))
    finally:
        s.close()


def rest_on(page, sel, show=None):
    import time
    if show:
        page.eval(f"{show}.stripRow.show(+document.querySelector({sel!r}).dataset.index); true")
        page.settle()
        time.sleep(0.3)
    x, y, w, h = rect(page, sel)
    page.move(10, 700, origin=(0, 0))
    time.sleep(0.2)
    page.move(x + w / 2, y + h / 2, origin=(0, 0))
    page.wait("hexplore.card.shown() !== null", timeout=5)
    time.sleep(0.3)
    page.settle()


def card_png(page, pad=10):
    r = page.eval("hexplore.card.shown().rect")
    return png(page, (max(0, r["left"] - pad), 0, r["width"] + 2 * pad, r["bottom"] + pad))


def cards(theme):
    """A swatch's card, folds open and closed; a photo swatch's; Air's; a landmark's; a
    route style's."""
    def prepare(e):
        import io
        from PIL import Image
        from hexmap.photos import PhotoFill
        d = e.doc
        # A sandstone-like picture: warm bands across it.
        im = Image.new("RGB", (96, 96))
        px = im.load()
        for y in range(96):
            for x in range(96):
                t = (y + (x // 6) % 3 * 2) // 8 % 4
                px[x, y] = [(200, 120, 40), (226, 160, 82), (170, 92, 38), (236, 196, 120)][t]
        buf = io.BytesIO()
        im.save(buf, "PNG")
        d.assets["assets/photos/p1.png"] = buf.getvalue()
        pid = d.create_palette("My photos")
        d.add_swatch(pid, PhotoFill("p1.png", avg="#c87828"), "sandstone photo", tags=["t_desert"])
        d.use_palette("pal_terrain")
        d.seal_history()
    s = Session((1600, 900), {"theme": theme}, prepare, map_path=STARTER)
    got = {}
    try:
        p = s.page
        tool(p, "2", "paint")
        p.eval("hexplore.link.request('palette', {id: 'pal_terrain'}); true")
        p.settle()
        sid = s.engine.call(lambda e: next(x.id for x in e.doc.palette("pal_terrain").swatches if x.name == "badlands"))
        rest_on(p, f".hx-chip[data-swatch={sid}]", "hexplore.swatches")
        got["swatch"] = card_png(p)
        p.eval("document.querySelectorAll('.hx-card .hx-card-fold').forEach(f => f.click()); true")
        p.settle()
        got["folded"] = card_png(p)
        p.eval("document.querySelectorAll('.hx-card .hx-card-fold').forEach(f => f.click()); true")
        p.settle()
        rest_on(p, ".hx-chip[data-kind=air]", "hexplore.swatches")
        got["air"] = card_png(p)
        mine = s.engine.call(lambda e: next(x.id for x in e.doc.all_palettes() if x.name == "My photos"))
        p.eval(f"hexplore.link.request('palette', {{id: '{mine}'}}); true")
        p.wait("!!document.querySelector('.hx-chip[data-kind=photo]')")
        p.settle()
        rest_on(p, ".hx-chip[data-kind=photo]")
        got["photo"] = card_png(p)
        tool(p, "3", "stamp")
        p.eval("hexplore.link.request('icon_palette', {id: 'ipal_where_people_live'}); true")
        p.wait("hexplore.iconTool.strip.active === 'ipal_where_people_live'")
        p.settle()
        rest_on(p, ".hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon=p_landmark_castle]", "hexplore.iconTool")
        got["landmark"] = card_png(p)
        tool(p, "w", "path")
        rest_on(p, ".hx-tool-row[data-tool=path] .hx-route-chip[data-style=ps_river]", "hexplore.routeTool")
        got["route"] = card_png(p)
    finally:
        s.close()
    return got


@shot
def preview_cards(out):
    """The preview card for a swatch (folds open and closed), a photo swatch, Air, a
    landmark icon and a route style, in a dark and a light theme (13.07, 13.08)."""
    dark, light = cards("color-no-216-190-216"), cards(LIGHT)
    side_by_side([dark["swatch"], dark["folded"], dark["photo"], dark["air"]]).save(
        os.path.join(out, "10-preview-cards-swatch-open-and-folded-photo-and-air-dark.png"))
    side_by_side([dark["landmark"], dark["route"]]).save(
        os.path.join(out, "11-preview-cards-landmark-and-route-style-dark.png"))
    side_by_side([light["swatch"], light["photo"], light["air"], light["landmark"], light["route"]]).save(
        os.path.join(out, "12-preview-cards-light-theme.png"))


@shot
def holding_space(out):
    """Holding Space with the floating hover window's folds being clicked (13.09): the
    pointer has left the hex, and the window keeps it."""
    import time
    s = Session((1366, 768), map_path=STARTER)
    try:
        p = s.page
        zoom(p, 40)
        a = mid_hexes(p, 1, 0.35)[0]
        p.move(*center(p, a))
        p.wait(f"hexplore.hover.content && hexplore.hover.content.h && hexplore.hover.content.h[0] === {a[0]}")
        p.settle()
        p.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": " ", "code": "Space",
                                          "windowsVirtualKeyCode": 32, "text": " "})
        p.wait("hexplore.freeze.on")
        fold = ".hx-hover-float .hx-hover-fold"
        p.wait(f"!!document.querySelector({fold!r})")
        folds = p.eval(f"[...document.querySelectorAll({fold!r})].map(e => e.getBoundingClientRect().toJSON())")
        f = folds[1] if len(folds) > 1 else folds[0]
        for target in (f, ):
            p.move(target["x"] + 20, target["y"] + target["height"] / 2, origin=(0, 0))
            time.sleep(0.2)
            p.press(target["x"] + 20, target["y"] + target["height"] / 2, origin=(0, 0))
            p.release_mouse(target["x"] + 20, target["y"] + target["height"] / 2, origin=(0, 0))
        time.sleep(0.3)
        p.settle()
        png(p).save(os.path.join(out, "13-holding-space-clicking-the-hover-windows-folds.png"))
        p.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": " ", "code": "Space",
                                          "windowsVirtualKeyCode": 32})
    finally:
        s.close()


@shot
def launcher(out):
    """The new screen's launcher under Wine, its message box after a Python error
    (sh launcher/wine-test/run.sh first)."""
    from PIL import Image
    src = "/tmp/hexmap-wine-test/new-screen-fail.png"
    Image.open(src).convert("RGB").crop((480, 300, 900, 500)).save(
        os.path.join(out, "14-launcher-new-screen-python-error-under-wine.png"))


def main():
    args = sys.argv[1:]
    if not args or args[0] == "list":
        print("\n".join(SHOTS))
        return
    if CHROME is None:
        sys.exit("shot13 needs Google Chrome")
    out = args[1] if len(args) > 1 else os.path.join(ROOT, "docs", "stage13-screenshots")
    os.makedirs(out, exist_ok=True)
    names = list(SHOTS) if args[0] == "all" else [args[0]]
    for name in names:
        SHOTS[name](out)
        print("saved", name)


if __name__ == "__main__":
    main()
