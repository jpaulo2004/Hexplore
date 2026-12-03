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
