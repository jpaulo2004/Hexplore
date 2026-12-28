"""shot14.py NAME [OUT_DIR]: Stage 14's screenshots of the new screen, by name (headless
Chrome; ai-docs/screenshots/stage-14/ unless given). `python dev-tools/shot14.py list` lists
them, `all` takes every one. Each shot starts an engine on a fresh user_data, as the tests
do (shot13.py's Session); HEXPLORE_STARTER_MAP names the user's map for the shots on it."""

import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from shot13 import (CHROME, Session, difference, png, rect, side_by_side, stack,  # noqa: E402
                    tool)
from stage12_helpers import INVENTORY, inventory_map  # noqa: E402

STARTER = os.environ.get("HEXPLORE_STARTER_MAP")
LIGHT = "a-color-similar-to-slate"
SHOTS = {}
HEXES = {}


def shot(fn):
    SHOTS[fn.__name__.replace("_", "-")] = fn
    return fn


def inventory(e):
    HEXES["hs"] = inventory_map(e.doc)


def element(page, sel, pad=0):
    x, y, w, h = rect(page, sel)
    return png(page, (max(0, x - pad), max(0, y - pad), w + 2 * pad, h + 2 * pad))


def old(name):
    from PIL import Image
    return Image.open(os.path.join(INVENTORY, f"{name}.png")).convert("RGB")


def labelled(pairs, width=None):
    """Rows of (old picture, new picture), each pair side by side, stacked."""
    return stack([side_by_side([a, b], gap=24) for a, b in pairs], gap=28)


def pick(page, hexes, anchor=True):
    a = json.dumps(hexes[-1] if anchor else None)
    page.eval(f"hexplore.link.request('select', {{how: 'set', hexes: {json.dumps(hexes)}, anchor: {a}}})"
              ".then(r => hexplore.select.load(r.value))")
    page.wait(f"hexplore.details.data && hexplore.details.data.targets.length === {len(hexes)}")
    page.settle()


def every_section_out(page):
    """Every section of the left panel brought back and open."""
    page.eval("""(() => { const f = hexplore.frame;
        for (const k of f.stash.stashed()) if (k.startsWith('section:')) f.stash.unstash(k);
        f.setSetting('collapsed_sections', []);
        for (const s of hexplore.sections()) s.place(); })()""")
    page.settle()


def save(img, out, name):
    img.save(os.path.join(out, name))
    print("saved", name)


# ------------------------------------------------------------ the shots
@shot
def levels_bar(out):
    """The floating Levels and Scales bar in Paint and in Annotate (14.02, 14.09)."""
    s = Session((1366, 768), prepare=inventory)
    try:
        p = s.page
        shots = []
        for key in ("F1", "F2"):
            p.key(key)
            p.settle()
            time.sleep(0.2)
            shots.append(element(p, ".hx-float[data-panel='levels']", pad=24))
        save(side_by_side(shots, gap=24), out, "01-levels-bar-in-paint-and-in-annotate.png")
    finally:
        s.close()


def erase_toolbar(prepare):
    s = Session((1280, 760), prepare=prepare)
    try:
        tool(s.page, "q", "erase")
        time.sleep(0.2)
        return png(s.page, (0, 0, 1280, 72))
    finally:
        s.close()


@shot
def erase_row(out):
    """Erase's row at 1,280 pixels with three Levels and with one, and the difference
    image (14.02: the Level control left the toolbar)."""
    several = erase_toolbar(inventory)
    one = erase_toolbar(None)
    diff, n = difference(several, one)
    save(stack([several, one, diff], gap=16), out,
         "02-erase-row-at-1280-three-levels-one-level-and-the-difference.png")
    print("differing pixels:", n)


@shot
def left_panel(out):
    """The left panel with every section open, in a dark and a light theme."""
    shots = []
    for theme in (None, LIGHT):
        s = Session((1366, 2600), settings={"theme": theme} if theme else {}, prepare=inventory)
        try:
            p = s.page
            p.eval("hexplore.frame.showLeft(true)")
            every_section_out(p)
            p.eval("hexplore.frame.left.body.style.overflow = 'visible'")
            p.settle()
            x, y, w, h = rect(p, ".hx-side-left")
            body = p.eval("hexplore.frame.left.body.scrollHeight")
            shots.append(png(p, (x, y, w, min(2600 - y, body + 60))))
        finally:
            s.close()
    save(side_by_side(shots, gap=24), out, "03-left-panel-every-section-open-dark-and-light.png")


@shot
def hex_details(out):
    """Hex details for one hex and for several (the Starter Map), and the details window."""
    s = Session((1366, 900), map_path=STARTER)
    try:
        p = s.page
        hexes = p.eval("""(() => { const m = hexplore.map;
            return m.hexes.filter((h) => m.looks.has(h[0] + ',' + h[1])).slice(10, 14)
              .map((h) => [h[0], h[1]]); })()""")
        pick(p, hexes[:1])
        one = element(p, ".hx-side-right")
        pick(p, hexes, anchor=False)
        several = element(p, ".hx-side-right")
        save(side_by_side([one, several], gap=24), out, "04-hex-details-one-hex-and-several.png")
        pick(p, hexes[:1])
        p.eval("hexplore.openDetailsWindow(); true")
        p.wait("!!document.querySelector('.hx-details-window.hx-shown, .hx-float[data-panel=\"details-window\"].hx-shown')")
        p.settle()
        save(png(p), out, "05-the-details-window.png")
    finally:
        s.close()


@shot
def annotate_and_showcase(out):
    """Annotate with its toolbar and Hex details over the map, and Showcase's card (the
    Starter Map)."""
    s = Session((1366, 768), map_path=STARTER)
    try:
        p = s.page
        hexes = p.eval("""(() => { const m = hexplore.map;
            return m.hexes.filter((h) => m.looks.has(h[0] + ',' + h[1])).slice(12, 13)
              .map((h) => [h[0], h[1]]); })()""")
        pick(p, hexes)
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        tool(p, "2", "paint")
        time.sleep(0.3)
        save(png(p), out, "06-annotate-with-its-toolbar-and-hex-details.png")
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase' && !!document.querySelector('.hx-showcase-card .hx-sc-title')")
        p.settle()
        time.sleep(0.3)
        save(png(p), out, "07-showcase-and-its-card.png")
    finally:
        s.close()


@shot
def popouts(out):
    """A section popped out floating over the map, and as a separate window."""
    s = Session((1366, 768), settings={"screen_left_collapsed": False}, prepare=inventory)
    try:
        p = s.page
        p.click_element(".hx-section[data-section='View'] [data-tool='popout']")
        p.wait("!!document.querySelector(\".hx-popout[data-popout='section:View'].hx-shown\")")
        p.settle()
        save(png(p), out, "08-a-section-popped-out-floating.png")
        p.click_element(".hx-popout[data-popout='section:View'] [data-tool='popout-window']")
        p.wait("!!hexplore.frame.popouts.get('section:View').win")
        time.sleep(0.8)
        main = png(p)
        target = next(t for t in s.browser.targets()
                      if t.get("type") == "page" and t["targetId"] != p.target)
        win = s.browser.attach(target["targetId"], size=(360, 300))
        time.sleep(0.5)
        own = io.BytesIO(win.screenshot())
        from PIL import Image
        save(side_by_side([main, Image.open(own).convert("RGB")], gap=24), out,
             "09-a-section-as-a-separate-window-beside-the-main-window.png")
    finally:
        s.close()


def section_pairs(p):
    pairs = []
    for title, name in (("Layers", "section-layers"), ("Scales", "section-scales"),
                        ("View", "section-view"), ("Grid", "section-grid"),
                        ("Overlays on selected hex", "section-overlays-on-selected-hex"),
                        ("Tags", "section-tags"), ("Tag priority", "section-tag-priority"),
                        ("Icons", "section-icons")):
        p.eval(f"document.querySelector(\"[data-section='{title}']\").scrollIntoView()")
        p.settle()
        pairs.append((old(name), element(p, f".hx-side-body > [data-section='{title}']")))
    return pairs


@shot
def beside_the_old(out):
    """Each piece this stage builds beside the old screen's picture of it (no difference
    image: the two screens draw differently)."""
    s = Session((1366, 1400), settings={"screen_left_collapsed": False}, prepare=inventory)
    try:
        p = s.page
        every_section_out(p)
        save(labelled(section_pairs(p)), out, "10-left-panel-sections-old-and-new.png")
        hs = HEXES["hs"]
        pick(p, [list(hs[20])])
        one = element(p, ".hx-side-right")
        pick(p, [list(hs[i]) for i in (20, 30, 40)], anchor=False)
        several = element(p, ".hx-side-right")
        save(labelled([(old("hex-details-one-hex"), one), (old("hex-details-several-hexes"), several)]),
             out, "11-hex-details-old-and-new.png")
        # The Levels and Scales bar, Annotate's toolbar for each tool, its Hex details,
        # the Stashed tray, and Showcase's card.
        pick(p, [list(hs[20])])
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.settle()
        pairs = [(old("levels-and-scales-bar"), element(p, ".hx-float[data-panel='levels']"))]
        for key, name in (("1", "select"), ("2", "paint"), ("3", "stamp"), ("4", "move"),
                          ("q", "erase"), ("w", "path"), ("e", "link")):
            tool(p, key, name)
            pairs.append((old(f"annotate-toolbar-{name}"), element(p, ".hx-annotate-toolbar")))
        save(labelled(pairs), out, "12-levels-bar-and-annotate-toolbar-old-and-new.png")
        pairs = [(old("annotate-hex-details"), element(p, ".hx-annotate-details"))]
        p.click_element(".hx-annotate-details [data-tool='stash']")
        p.wait("!!document.querySelector('.hx-stash-tray.hx-shown')")
        p.settle()
        pairs.append((old("stash-tray"), element(p, ".hx-stash-tray")))
        p.eval("hexplore.frame.stash.unstash('details')")
        p.key("F3")
        p.wait("hexplore.modes.mode === 'showcase' && !!document.querySelector('.hx-showcase-card .hx-sc-title')")
        p.settle()
        time.sleep(0.3)
        pairs.append((old("showcase-card"), element(p, ".hx-card-float")))
        save(labelled(pairs), out, "13-annotate-hex-details-stash-tray-and-showcase-card-old-and-new.png")
    finally:
        s.close()


def tag_window(p, call, sel):
    p.eval(f"{call}; true")
    p.wait(f"!!document.querySelector({json.dumps(sel)})")
    p.settle()
    time.sleep(0.2)
    img = element(p, sel)
    # Cancel (No for Delete...), as a person would.
    p.eval("""(() => { const bs = [...document.querySelectorAll('.hx-shade button')];
        const b = bs.find((x) => ['Cancel', 'No'].includes(x.textContent.trim())); if (b) b.click(); })()""")
    p.wait("!document.querySelector('.hx-shade')")
    return img


@shot
def windows_beside_the_old(out):
    """The windows this stage builds beside the old screen's: the tag windows, and the
    details window."""
    s = Session((1366, 900), settings={"screen_left_collapsed": False}, prepare=inventory)
    try:
        p = s.page
        hs = HEXES["hs"]
        h = json.dumps(list(hs[3]))
        sid = p.eval("hexplore.tagPiece.rows().find((r) => r.path === 'settlement').id")
        pairs = []
        for call, sel, name in (
                (f"hexplore.tagPiece.newTag(null, {{hexes: [{h}]}})", ".hx-tag-dialog", "tag-window-new"),
                (f"hexplore.tagPiece.newTag('{sid}', {{hexes: [{h}]}})", ".hx-tag-dialog", "tag-window-child"),
                (f"hexplore.tagPiece.rename('{sid}')", ".hx-dialog", "tag-window-rename"),
                (f"hexplore.tagPiece.edit('{sid}')", ".hx-tag-dialog", "tag-window-edit"),
                (f"hexplore.tagPiece.move('{sid}')", ".hx-dialog", "tag-window-move"),
                (f"hexplore.tagPiece.remove('{sid}')", ".hx-dialog", "tag-window-delete")):
            pairs.append((old(name), tag_window(p, call, sel)))
        save(labelled(pairs), out, "14-tag-windows-old-and-new.png")
        pick(p, [list(hs[20])])
        p.eval("hexplore.openDetailsWindow(); true")
        p.wait("!!document.querySelector('.hx-float[data-panel=\"details-window\"].hx-shown')")
        p.settle()
        save(labelled([(old("details-window"), element(p, ".hx-float[data-panel='details-window']"))]),
             out, "15-details-window-old-and-new.png")
    finally:
        s.close()


# ------------------------------------------------------------ Find and image layers (14b)
def find_search(p, text):
    p.eval("""((t) => { const i = document.querySelector('.hx-find-section .hx-find-input');
        i.value = t; i.dispatchEvent(new Event('input', { bubbles: true })); })""" + f"({json.dumps(text)})")
    p.wait("document.querySelector('.hx-find-count').textContent !== ''")
    p.settle()


def themed(theme, size=(1366, 768), prepare=inventory, **settings):
    """A Session with the left panel open and the right one folded, in `theme`."""
    settings = dict({"screen_left_collapsed": False, "right_collapsed": True}, **settings)
    return Session(size, settings=dict(settings, theme=theme) if theme else settings, prepare=prepare)


@shot
def find_beside_the_old(out):
    """The Find section and the Find bar beside the old screen's pictures."""
    s = themed(None)
    try:
        p = s.page
        p.eval("hexplore.frame.stash.unstash('section:Find'); true")
        p.settle()
        section = element(p, "[data-section='Find']")
        p.key("F2")
        p.wait("hexplore.modes.mode === 'annotate'")
        p.key("Ctrl+f")
        p.settle()
        save(labelled([(old("section-find"), section),
                       (old("find-bar"), element(p, ".hx-float[data-panel='find']"))]),
             out, "17-find-section-and-find-bar-old-and-new.png")
    finally:
        s.close()


@shot
def find_on_the_map(out):
    """Find with a search, Dim others and Highlight: in Paint (the default theme) and in
    Annotate, its bar above Hex details (a light theme)."""
    shots = []
    for theme, mode in ((None, None), (LIGHT, "F2")):
        s = themed(theme)
        try:
            p = s.page
            p.eval("hexplore.frame.stash.unstash('section:Find'); true")
            find_search(p, "water")
            p.click_element(".hx-find-section .hx-find-row .hx-check:nth-of-type(2)")
            p.eval("document.activeElement.blur(); true")
            if mode:
                p.key(mode)
                p.wait("hexplore.modes.mode === 'annotate'")
            p.settle()
            time.sleep(0.3)
            shots.append(png(p))
        finally:
            s.close()
    save(stack(shots, gap=24), out, "18-find-with-dim-others-in-paint-and-in-annotate.png")


def sketch():
    """A picture to trace, as a person's scan: an island on squared paper."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (900, 600), "#efe6cf")
    d = ImageDraw.Draw(img)
    for x in range(0, 900, 30):
        d.line([(x, 0), (x, 600)], fill="#dccfae")
    for y in range(0, 600, 30):
        d.line([(0, y), (900, y)], fill="#dccfae")
    coast = [(150, 330), (190, 220), (300, 140), (430, 120), (560, 160), (700, 150), (780, 250),
             (740, 380), (620, 470), (470, 450), (360, 500), (230, 450)]
    d.polygon(coast, fill="#d9c48f")
    d.line(coast + coast[:2], fill="#4a3b2a", width=6, joint="curve")
    d.line([(420, 190), (450, 280), (420, 360), (470, 450)], fill="#3f6f9f", width=7, joint="curve")
    for x, y in ((540, 260), (590, 230), (630, 280)):
        d.line([(x - 26, y + 30), (x, y - 20), (x + 26, y + 30)], fill="#4a3b2a", width=5)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def with_a_sketch(e):
    """The inventory's map without its image, and the sketch under its empty hexes."""
    from hexmap.images import image_name
    inventory(e)
    d = e.doc
    for im in list(d.images):
        d.delete_image(im.id)
    data = sketch()
    HEXES["image"] = d.add_image("Coast sketch", image_name(data, ".png"), data, (900, 600),
                                 (6.5, 5.6, 8.4, 5.6, 8.0))


def image_shots(out, name, then=None):
    shots = []
    for theme in (None, LIGHT):
        s = themed(theme, prepare=with_a_sketch)
        try:
            p = s.page
            p.eval(f"hexplore.pieces.images.pick({HEXES['image']!r}); true")
            p.settle()
            if then:
                then(p)
            time.sleep(0.3)
            shots.append(png(p))
        finally:
            s.close()
    save(stack(shots, gap=24), out, name)


def in_crop_mode(p):
    """Crop mode, its top left corner and its right side drawn in."""
    p.eval("[...document.querySelectorAll('.hx-image-box button')].find(b => b.textContent === 'Crop').click(); true")
    p.settle()
    for (hu, hv), (du, dv) in (((-0.5, -0.5), (0.16, 0.18)), ((0.5, 0.09), (-0.12, 0.0))):
        a, b = p.eval(f"""(() => {{ const m = hexplore.map, e = hexplore.images.entries[0];
            const f = e.f * m.size, t = e.rot * Math.PI / 180;
            const at = (u, v) => [(e.x + u * e.w * Math.cos(t) - v * e.h * Math.sin(t)) * f + m.ox,
              (e.y + u * e.w * Math.sin(t) + v * e.h * Math.cos(t)) * f + m.oy];
            return [at({hu}, {hv}), at({hu + du}, {hv + dv})]; }})()""")
        p.drag([tuple(a), tuple(b)], step_wait=0.03)
        p.settle()
    p.move(600, -40)   # off the map: no hover outline over the picture
    p.settle()


@shot
def image_handles(out):
    """A picked image with its frame, handles and knob, in a dark and a light theme."""
    image_shots(out, "19-a-picked-image-with-its-handles-dark-and-light.png")


@shot
def image_crop(out):
    """The same image in crop mode, part of it cut away."""
    image_shots(out, "20-an-image-in-crop-mode-dark-and-light.png", in_crop_mode)


@shot
def image_controls_beside_the_old(out):
    """The Layers section with an image picked: its controls beside the old picture."""
    s = themed(None, size=(1366, 1000))
    try:
        p = s.page
        p.eval("hexplore.pieces.images.pick(hexplore.images.entries[0].id); true")
        p.settle()
        save(labelled([(old("section-layers-image-picked"), element(p, "[data-section='Layers']"))]),
             out, "21-a-picked-images-controls-old-and-new.png")
    finally:
        s.close()


@shot
def pillow_offer(out):
    """Import Image... without Pillow: the question, and the window that follows the
    install (pip's stand-in: nothing is installed)."""
    from test_pillow_offer import StandInPip
    shots = []
    for theme in (None, LIGHT):
        s = themed(theme)
        pip = StandInPip(s.tmp)
        try:
            p = s.page
            p.eval("hexplore.commands.run('file.import_image'); true")
            p.wait("!!document.querySelector('.hx-shade')")
            p.settle()
            ask = png(p)
            p.eval("[...document.querySelectorAll('.hx-shade button')].find(b => b.textContent === 'Yes').click(); true")
            p.wait("(document.querySelector('.hx-install-line') || {}).textContent === 'Collecting pillow'")
            time.sleep(0.6)
            shots.append(side_by_side([ask, png(p)], gap=24))
            pip.go()
            p.wait("!document.querySelector('.hx-install')")
        finally:
            pip.stop()
            s.close()
    save(stack(shots, gap=24), out, "22-the-offer-to-install-pillow-and-its-window.png")


def main():
    args = sys.argv[1:]
    if not args or args[0] == "list":
        print("\n".join(SHOTS))
        return
    if CHROME is None:
        sys.exit("shot14 needs Google Chrome")
    out = args[1] if len(args) > 1 else os.path.join(ROOT, "ai-docs", "screenshots", "stage-14")
    os.makedirs(out, exist_ok=True)
    names = list(SHOTS) if args[0] == "all" else [args[0]]
    for name in names:
        SHOTS[name](out)


if __name__ == "__main__":
    main()
