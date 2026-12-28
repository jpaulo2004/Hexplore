"""shot15.py NAME [OUT_DIR]: Stage 15's screenshots of the new screen's windows, by name
(headless Edge/Chrome; ai-docs/screenshots/stage-15/ unless given). `python dev-tools/shot15.py
list` lists them, `all` takes every one. Each shot starts an engine on a fresh user_data
(shot13.py's Session)."""

import base64
import io
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from PIL import Image, ImageDraw  # noqa: E402
from chrome import CHROME  # noqa: E402
from shot13 import Session, png, rect, side_by_side, stack  # noqa: E402
from shot14 import LIGHT, element, inventory, old, pick, save, themed, HEXES  # noqa: E402

SHOTS = {}


def shot(fn):
    SHOTS[fn.__name__.replace("_", "-")] = fn
    return fn


def dark_and_light(open_fn, sel, wait_expr, size=(1280, 820), prepare=inventory, settings=None):
    """The new window in the default dark theme and in a light theme (`LIGHT`)."""
    shots = []
    for theme in (None, LIGHT):
        s = themed(theme, size=size, prepare=prepare, **(settings or {}))
        try:
            p = s.page
            open_fn(p)
            p.wait(wait_expr)
            p.settle()
            time.sleep(0.2)
            shots.append(element(p, sel, pad=6))
        finally:
            s.close()
    return shots


def pair_dark_and_light(old_name, open_fn, sel, wait_expr, **kw):
    """Capture `old_name` beside the new window in default dark theme, stacked over the new
    window in a light theme (`LIGHT`)."""
    dark, light = dark_and_light(open_fn, sel, wait_expr, **kw)
    top = side_by_side([old(old_name), dark], gap=24)
    return stack([top, light], gap=24)


def make_test_png(path, size=(64, 64), shape="transparent"):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    if shape == "transparent":
        d = ImageDraw.Draw(im)
        d.polygon([(32, 6), (56, 46), (8, 46)], fill=(45, 165, 85, 255))
        d.rectangle([(27, 46), (37, 58)], fill=(125, 80, 45, 255))
    else:
        im.paste((215, 115, 45, 255), (0, 0, size[0], size[1]))
        d = ImageDraw.Draw(im)
        d.rectangle([(10, 10), (54, 54)], outline=(60, 35, 15, 255), width=4)
    im.save(path, "PNG")
    return path


@shot
def help_window(out):
    """Help > Controls beside the old picture, dark and light (15.02)."""
    img = pair_dark_and_light(
        "help-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['Help', 'Controls']); true"),
        ".hx-controls-window",
        "!!document.querySelector('.hx-controls-window .hx-help-box') && "
        "document.querySelector('.hx-controls-window .hx-help-box').value.length > 0",
    )
    save(img, out, "01-help-window-old-and-new.png")


@shot
def shortcuts_window(out):
    """Edit > Shortcuts... beside the old picture, dark and light (15.03)."""
    img = pair_dark_and_light(
        "shortcuts-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['Edit', 'Shortcuts...']); true"),
        ".hx-shortcuts-window",
        "!!document.querySelector('.hx-shortcuts-window .hx-sc-cmd')",
    )
    save(img, out, "02-shortcuts-window-old-and-new.png")


@shot
def elevation_shading_window(out):
    """View > Elevation Shading... beside the old picture, dark and light (15.04)."""
    img = pair_dark_and_light(
        "elevation-shading-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['View', 'Elevation Shading...']); true"),
        ".hx-shading-window",
        "!!document.querySelector('.hx-shading-window .hx-light-picker')",
    )
    save(img, out, "03-elevation-shading-window-old-and-new.png")


@shot
def theme_editor_window(out):
    """View > Theme > Edit Themes... beside the old picture (the old inventory's
    "theme-editor-window" is that window), dark and light; under them New...'s theme editor,
    dark and light, which the old inventory has no picture of (15.05)."""
    def open_themes(p):
        p.eval("hexplore.frame.menubar.invoke(['View', 'Theme', 'Edit Themes...']); true")
        p.wait("!!document.querySelector('.hx-themes-window .hx-themes-list')")

    def open_editor(p):
        open_themes(p)
        p.eval("""(() => { [...document.querySelectorAll('.hx-themes-actions button')]
            .find(b => b.textContent === 'New...').click(); return true; })()""")

    themes = pair_dark_and_light(
        "theme-editor-window",
        open_themes,
        ".hx-themes-window",
        "!!document.querySelector('.hx-themes-window .hx-themes-item')",
        size=(1280, 900),
    )
    editors = dark_and_light(
        open_editor,
        ".hx-theme-editor-dialog",
        "!!document.querySelector('.hx-theme-editor-dialog .hx-te-preview')",
        size=(1280, 900),
    )
    save(stack([themes, side_by_side(editors, gap=24)], gap=28), out,
         "04-theme-editor-window-old-and-new.png")


@shot
def placeholder_names_window(out):
    """Edit > Placeholder Names... beside the old picture, dark and light (15.06)."""
    def open_naming(p):
        pick(p, [list(HEXES["hs"][20])])
        p.eval("hexplore.frame.menubar.invoke(['Edit', 'Placeholder Names...']); true")

    img = pair_dark_and_light(
        "placeholder-names-window",
        open_naming,
        ".hx-naming-window",
        "!!document.querySelector('.hx-naming-window .hx-nm-entry')",
    )
    save(img, out, "05-placeholder-names-window-old-and-new.png")


@shot
def auto_tag_rules_window(out):
    """Edit > Auto-tag Rules... beside the old picture, dark and light (15.07, 15.08)."""
    img = pair_dark_and_light(
        "auto-tag-rules-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['Edit', 'Auto-tag Rules...']); true"),
        ".hx-rules-window",
        "!!document.querySelector('.hx-rules-window .hx-rules-row')",
        size=(1280, 900),
    )
    save(img, out, "06-auto-tag-rules-window-old-and-new.png")


@shot
def icon_editor_window(out):
    """Hex icon editor beside the old picture, dark and light (15.09)."""
    def open_ed(p):
        pick(p, [list(HEXES["hs"][40])])
        p.eval("""(() => { [...document.querySelectorAll('.hx-details-section[data-section="Icons"] button')]
            .find(b => b.textContent === 'Edit icons...').click(); return true; })()""")

    img = pair_dark_and_light(
        "icon-editor-window",
        open_ed,
        ".hx-icon-editor-window",
        "!!document.querySelector('.hx-icon-editor-window .hx-ed-canvas')",
        size=(1280, 900),
        settings={"right_collapsed": False},
    )
    save(img, out, "07-icon-editor-window-old-and-new.png")


@shot
def palettes_window(out):
    """Edit > Palettes... beside the old picture, dark and light (15.10)."""
    img = pair_dark_and_light(
        "palettes-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['Edit', 'Palettes...']); true"),
        ".hx-palettes-window",
        "!!document.querySelector('.hx-palettes-window .hx-pal-item')",
    )
    save(img, out, "08-palettes-window-old-and-new.png")


@shot
def swatch_editor_window(out):
    """The Swatch Tool's + (Yes to the built-in palette's copy) beside the old picture (the
    old inventory's "swatch-editor-window" is that window: legacy_inventory.py,
    app.new_swatch), dark and light; under them the same editor on a swatch already in a
    palette (Edit palettes > Edit...), dark and light (15.10, 15.11)."""
    def open_new(p):
        p.eval("hexplore.frame.setTool('paint'); true")
        p.settle()
        p.click_element(".hx-tool-row[data-tool=paint] .hx-strip-plus")
        p.wait("!!document.querySelector('.hx-dialog') || !!document.querySelector('.hx-draft-editor')")
        p.eval("""(() => { const yes = [...document.querySelectorAll('.hx-dialog-buttons button')]
            .find(b => b.textContent === 'Yes'); if (yes) yes.click(); return true; })()""")

    def open_swatch(p):
        p.eval("hexplore.frame.menubar.invoke(['Edit', 'Palettes...']); true")
        p.wait("!!document.querySelector('.hx-palettes-window .hx-pal-row')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-pal-btns button')]
            .find(b => b.textContent === 'Duplicate').click(); return true; })()""")
        p.wait("document.querySelector('.hx-pal-title').textContent.includes('copy')")
        p.click_element(".hx-palettes-window .hx-pal-row")
        p.wait("!!document.querySelector('.hx-pal-row.hx-selected')")
        p.eval("""(() => { [...document.querySelectorAll('.hx-pal-sw-btns button')]
            .find(b => b.textContent === 'Edit...').click(); return true; })()""")

    new = pair_dark_and_light(
        "swatch-editor-window",
        open_new,
        ".hx-draft-editor",
        "!!document.querySelector('.hx-draft-editor .hx-ed-sw-name')",
        size=(1280, 900),
    )
    kept = dark_and_light(
        open_swatch,
        ".hx-icon-editor-window",
        "!!document.querySelector('.hx-icon-editor-window .hx-ed-sw-name')",
        size=(1280, 900),
    )
    save(stack([new, side_by_side(kept, gap=24)], gap=28), out,
         "09-swatch-editor-window-old-and-new.png")


@shot
def icon_palettes_window(out):
    """Edit > Icon Palettes... beside the old picture, dark and light (15.12)."""
    img = pair_dark_and_light(
        "icon-palettes-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['Edit', 'Icon Palettes...']); true"),
        ".hx-icon-palettes-window",
        "!!document.querySelector('.hx-icon-palettes-window .hx-pal-list') && "
        "document.querySelectorAll('.hx-icon-palettes-window .hx-pal-item').length > 0",
        size=(1280, 900),
    )
    save(img, out, "10-icon-palettes-window-old-and-new.png")


@shot
def route_palettes_window(out):
    """Edit > Route Palettes... (and New route style) beside the old picture, dark and light (15.13)."""
    def open_rp(p):
        p.eval("hexplore.frame.menubar.invoke(['Edit', 'Route Palettes...']); true")

    img = pair_dark_and_light(
        "route-palettes-window",
        open_rp,
        ".hx-route-palettes-window",
        "!!document.querySelector('.hx-route-palettes-window .hx-pal-tbody') && "
        "document.querySelector('.hx-route-palettes-window .hx-pal-tbody').children.length > 0",
    )
    style_shots = []
    for theme in (None, LIGHT):
        s = themed(theme, size=(1280, 820))
        try:
            p = s.page
            p.key("w")
            p.wait("hexplore.frame.tool === 'path'")
            p.click_element(".hx-tool-row[data-tool=path] .hx-strip-plus")
            p.wait("!!document.querySelector('.hx-dialog')")
            p.eval("""(() => { [...document.querySelectorAll('.hx-dialog-buttons button')]
                .find(b => b.textContent === 'Yes').click(); return true; })()""")
            p.wait("!!document.querySelector('.hx-rstyle-dialog')")
            p.settle()
            time.sleep(0.2)
            style_shots.append(element(p, ".hx-rstyle-dialog", pad=6))
        finally:
            s.close()
    img = stack([img, side_by_side(style_shots, gap=24)], gap=24)
    save(img, out, "11-route-palettes-window-old-and-new.png")


@shot
def export_window(out):
    """File > Export Image... beside the old picture, dark and light (15.15)."""
    img = pair_dark_and_light(
        "export-window",
        lambda p: p.eval("hexplore.frame.menubar.invoke(['File', 'Export Image...']); true"),
        ".hx-export-window",
        "!!document.querySelector('.hx-export-window .hx-export-body')",
    )
    save(img, out, "12-export-window-old-and-new.png")


@shot
def picture_icon_editor(out):
    """Picture-icon editor with both image lines: transparent PNG note and opaque PNG
    warning (15.14), plus light theme."""
    tmp = tempfile.mkdtemp(prefix="shot15-pics-")
    trans_path = make_test_png(os.path.join(tmp, "pine.png"), shape="transparent")
    opaque_path = make_test_png(os.path.join(tmp, "crate.png"), shape="opaque")

    def prep_pics(e):
        inventory(e)
        from hexmap.icons import IMAGE, Icon
        from hexmap.photos import import_picture
        for h_idx, path, name in ((0, trans_path, "pine.png"), (1, opaque_path, "crate.png")):
            hx = HEXES["hs"][h_idx]
            pid, data, alpha = import_picture(path)
            e.files.photo_store.write(pid, data)
            e.doc.place_icon([hx], Icon(shape=IMAGE, picture=pid, picture_name=name,
                                         picture_transparent=alpha, shadow=alpha))

    shots = []
    try:
        for theme in (None, LIGHT):
            s = themed(theme, size=(1280, 900), prepare=prep_pics, right_collapsed=False)
            try:
                p = s.page
                pair = []
                for h_idx, want_opaque in ((0, False), (1, True)):
                    hx = HEXES["hs"][h_idx]
                    pick(p, [list(hx)])
                    p.eval("""(() => { [...document.querySelectorAll('.hx-details-section[data-section="Icons"] button')]
                        .find(b => b.textContent === 'Edit icons...').click(); return true; })()""")
                    p.wait("!!document.querySelector('.hx-icon-editor-window .hx-ed-img-note')")
                    if want_opaque:
                        p.wait("document.querySelector('.hx-icon-editor-window .hx-ed-img-note').textContent.includes('no transparent')")
                    p.settle()
                    time.sleep(0.2)
                    pair.append(element(p, ".hx-icon-editor-window", pad=6))
                    p.eval("hexplore.windows.close('icon-editor'); true")
                    p.wait("!document.querySelector('.hx-icon-editor-window')")
                shots.append(side_by_side(pair, gap=24))
            finally:
                s.close()
        save(stack(shots, gap=24), out, "13-picture-icon-editor-both-lines.png")
    finally:
        for p_file in (trans_path, opaque_path):
            if os.path.exists(p_file):
                os.remove(p_file)
        if os.path.exists(tmp):
            os.rmdir(tmp)


@shot
def exported_beside_the_map(out):
    """A decorated map beside the PNG exported from it (15.15)."""
    tmp = tempfile.mkdtemp(prefix="shot15-exp-")
    pic_path = make_test_png(os.path.join(tmp, "crest.png"), shape="transparent")

    def prep_map(e):
        inventory(e)
        from hexmap.icons import IMAGE, Icon
        from hexmap.photos import import_picture
        pid, data, alpha = import_picture(pic_path)
        e.files.photo_store.write(pid, data)
        e.doc.place_icon([HEXES["hs"][42]], Icon(shape=IMAGE, picture=pid, picture_name="crest.png",
                                                picture_transparent=alpha, shadow=True, scale=1.2))
        class _ShotNative:
            @staticmethod
            def ask_export_path(_initial, _fmt="png", _start=None):
                return os.path.join(tmp, "shot-export.png")
        e.native = _ShotNative()

    s = Session((1280, 720), settings={"screen_left_collapsed": True, "right_collapsed": True,
                                       "elevation_shading": True,
                                       "gaps": {"paint": True, "annotate": False, "showcase": False}},
                prepare=prep_map)
    try:
        p = s.page
        p.eval("hexplore.map.setLabels(true); hexplore.map.fit(); true")
        p.settle(60)
        time.sleep(0.3)
        map_img = png(p, (20, 70, 1240, 620))
        b64 = p.eval("""(async () => {
            const { renderExportBlob } = await import('./export.js');
            const choices = { format: 'png', quality: 90, area: 'whole', levels: 'shown',
                gaps: true, labels: true, icons: true, markers: true, size_by: 'hex', hex_px: 36, width_px: 1200 };
            const r = await hexplore.link.request('export.start', {
                choices, shading: true, other_routes: true, other_portals: true });
            if (!r.ok) return r;
            const blob = await renderExportBlob(r.value.scene, hexplore.map.pictures);
            const buf = await blob.arrayBuffer();
            await hexplore.link.request('export.cancel', { token: r.value.token });
            let bin = '';
            const bytes = new Uint8Array(buf);
            for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
            return btoa(bin);
        })()""", timeout=60)
        if not isinstance(b64, str):
            raise RuntimeError(f"Unexpected export response: {b64!r}")
        raw_exp = Image.open(io.BytesIO(base64.b64decode(b64)))
        # Composite transparent Air/Void holes over a checkerboard so transparency is visible!
        bg = Image.new("RGB", raw_exp.size, (220, 225, 232))
        if raw_exp.mode == "RGBA":
            tile = 16
            draw = ImageDraw.Draw(bg)
            for y in range(0, raw_exp.height, tile):
                for x in range(0, raw_exp.width, tile):
                    if ((x // tile) + (y // tile)) % 2:
                        draw.rectangle([x, y, x + tile - 1, y + tile - 1], fill=(200, 206, 214))
            bg.paste(raw_exp, (0, 0), raw_exp.split()[3])
        else:
            bg = raw_exp.convert("RGB")
        # Scale exported preview neatly to match the map height for clear side-by-side comparison.
        scale = map_img.height / max(1, bg.height)
        exp_img = bg.resize((max(1, int(round(bg.width * scale))), map_img.height), Image.LANCZOS)
        save(side_by_side([map_img, exp_img], gap=24), out, "14-exported-picture-beside-the-map.png")
    finally:
        s.close()
        if os.path.exists(pic_path):
            os.remove(pic_path)
        if os.path.exists(tmp):
            os.rmdir(tmp)


def main():
    args = sys.argv[1:]
    if not args or args[0] == "list":
        print("\n".join(SHOTS))
        return
    if CHROME is None:
        sys.exit("shot15 needs Chrome or Edge")
    out = args[1] if len(args) > 1 else os.path.join(ROOT, "ai-docs", "screenshots", "stage-15")
    os.makedirs(out, exist_ok=True)
    names = list(SHOTS) if args[0] == "all" else [args[0]]
    for name in names:
        SHOTS[name](out)


if __name__ == "__main__":
    main()
