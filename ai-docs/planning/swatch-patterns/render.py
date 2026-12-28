"""Hexplore swatch patterns, final set (2026-11-28): build hexplore-swatch-patterns.zip's files.

overworld.json and underground.json (next to this file) hold every pattern's marks as SVG path data
(hex 200 units tall, pointy top, centered on 0,0) and its side (darker or lighter than the paint).
Run: python render.py OUT  (needs resvg_py 0.5.0 and Pillow)."""
import io, json, os, sys, colorsys, math
import resvg_py
from PIL import Image, ImageDraw, ImageFont

SW = 3.4
VIEW = "-90 -104 180 208"
OVER = [("deep-water", "deep water", "#2d4f86", "#5b6f7a"), ("shallow-water", "shallow water", "#3fa7c9", "#8fa6a8"),
        ("coral-reef", "coral reef", "#4cc2a8", "#96baa3"), ("beach", "beach", "#e6d39a", "#e6d6ae"),
        ("mudflats", "mudflats", "#7a6a55", "#897962"), ("meadow", "meadow", "#6fa64a", "#a6ad80"),
        ("savanna", "savanna", "#c9b85a", "#cbb480"), ("farmland", "farmland", "#d6cf6e", "#d9c690"),
        ("forest", "forest", "#3e8a45", "#7d8a5e"), ("jungle", "jungle", "#2f6b3a", "#66754f"),
        ("taiga", "taiga", "#2f5d52", "#636d5c"), ("swamp", "swamp", "#6b7a45", "#7f7d5a"),
        ("tundra", "tundra", "#c7d5db", "#c9c6b4"), ("glacier", "glacier", "#a3d3e6", "#c2cdc5"),
        ("desert", "desert", "#e0c27a", "#d9c08f"), ("badlands", "badlands", "#b8643f", "#a37658"),
        ("blighted-land", "blighted land", "#7a5a6e", "#836f68"), ("hills", "hills", "#b5a26a", "#b59f74"),
        ("mountain", "mountain", "#8c7b6b", "#8f7f6c"), ("high-peaks", "high peaks", "#5d5664", "#746a62"),
        ("chasm", "chasm", "#2b2424", "#4c4135")]
UNDER = [("cavern", "cavern", "#4a4038", "#645847"), ("rubble", "rubble", "#8f8270", "#9c8d76"),
         ("old-mine", "old mine", "#8a6d4e", "#927c61"), ("stalagmite-forest", "stalagmite forest", "#7a6450", "#87755e"),
         ("fungal-grove", "fungal grove", "#8a5fa0", "#8b767f"), ("crystal-grotto", "crystal grotto", "#9b8fd6", "#a59ba7"),
         ("ice-cave", "ice cave", "#9cc0cc", "#b8beb3"), ("salt-cavern", "salt cavern", "#d8d2c4", "#dacdb6"),
         ("flooded-passage", "flooded passage", "#3f6f7a", "#717c73"), ("mineral-pools", "mineral pools", "#3d8a78", "#7a8f7b"),
         ("foul-air", "foul air", "#8f9a5a", "#a59d75"), ("webbed-tunnels", "webbed tunnels", "#8c8a94", "#9d9489"),
         ("chasm", "chasm", "#2b2424", "#4c4135"), ("solid-rock", "solid rock", "#57524c", "#706656")]
LIGHT = {"deep-water", "shallow-water", "jungle", "taiga", "high-peaks", "chasm", "cavern", "stalagmite-forest",
         "crystal-grotto", "flooded-passage", "mineral-pools", "webbed-tunnels", "solid-rock", "blighted-land", "mudflats"}


def mark_color(fill, light):
    h, s, v = colorsys.rgb_to_hsv(*(int(fill[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    if light:
        v2, s2 = (min(1.0, v * 1.32 + 0.06) if v >= 0.3 else v + 0.28), s * 0.82
    else:
        v2, s2 = v * 0.84, min(1.0, s * 1.22 + 0.03)
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c * 255))) for c in colorsys.hsv_to_rgb(h, s2, v2))


def hexpts():
    return " ".join("%.1f,%.1f" % (100 * math.cos(math.radians(-90 + 60 * i)), 100 * math.sin(math.radians(-90 + 60 * i))) for i in range(6))


HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        'viewBox="%s" width="360" height="416">' % VIEW)


def marks(items, color):
    rows = ['  <g id="marks" inkscape:groupmode="layer" inkscape:label="Marks" fill="none" stroke="%s" '
            'stroke-width="%s" stroke-linecap="round" stroke-linejoin="round">' % (color, SW)]
    for it in items:
        rows.append('    <path d="%s" fill="%s" stroke="none"/>' % (it["d"], color) if it.get("fill") else '    <path d="%s"/>' % it["d"])
    rows.append("  </g>")
    return "\n".join(rows)


def editable(name, items, color):
    return "\n".join([HEAD, "  <title>%s</title>" % name,
                      '  <g id="guide" inkscape:groupmode="layer" inkscape:label="Hex guide" style="display:none">',
                      '    <polygon points="%s" fill="none" stroke="#888888" stroke-width="0.6"/>' % hexpts(), "  </g>",
                      marks(items, color), "</svg>", ""])


def preview(name, items, fill, color):
    return "\n".join([HEAD, "  <title>%s</title>" % name, '  <g id="swatch" inkscape:groupmode="layer" inkscape:label="Swatch">',
                      '    <polygon points="%s" fill="%s"/>' % (hexpts(), fill), "  </g>", marks(items, color), "</svg>", ""])


def png(svg, w=360):
    return Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=w)))).convert("RGBA")


def build(out, pats):
    sheets = {"n": [], "m": []}
    for group, rows, (pn, pm) in (("overworld", OVER, ("terrain-and-biomes", "muted-terrain")),
                                  ("underground", UNDER, ("underground", "muted-underground"))):
        for i, (key, name, col, muted) in enumerate(rows, 1):
            items = pats[key]
            fn = "%02d-%s" % (i, key)
            light = key in LIGHT
            if items and not (group == "underground" and key == "chasm"):
                os.makedirs(os.path.join(out, "editable", group), exist_ok=True)
                open(os.path.join(out, "editable", group, fn + ".svg"), "w").write(editable(name, items, mark_color(col, light)))
            for kind, folder, fill in (("n", pn, col), ("m", pm, muted)):
                svg = preview(name, items, fill, mark_color(fill, light))
                im = png(svg)
                if items:
                    os.makedirs(os.path.join(out, "on-swatch", folder), exist_ok=True)
                    open(os.path.join(out, "on-swatch", folder, fn + ".svg"), "w").write(svg)
                    im.save(os.path.join(out, "on-swatch", folder, fn + ".png"))
                sheets[kind].append((name, group, im))
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    hfont = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
    for kind, fname, titles in (("n", "contact-sheet.png", ("Terrain & Biomes", "Underground")),
                                ("m", "contact-sheet-muted.png", ("Muted Terrain", "Muted Underground"))):
        cols, tw, th = 7, 170, 196
        groups = [[t for t in sheets[kind] if t[1] == "overworld"], [t for t in sheets[kind] if t[1] == "underground"]]
        H = 10 + sum(34 + ((len(g) + cols - 1) // cols) * (th + 30) + 16 for g in groups)
        img = Image.new("RGB", (cols * (tw + 14) + 20, H), (28, 26, 35))
        d = ImageDraw.Draw(img)
        y = 10
        for title, g in zip(titles, groups):
            d.text((14, y), title, fill=(239, 236, 246), font=hfont)
            y += 34
            for k, (name, _, im) in enumerate(g):
                r, c = divmod(k, cols)
                x0, y0 = 14 + c * (tw + 14), y + r * (th + 30)
                t = im.resize((tw, int(tw * 416 / 360)), Image.LANCZOS)
                img.paste(t, (x0, y0), t)
                w = d.textlength(name, font=font)
                d.text((x0 + (tw - w) / 2, y0 + th + 2), name, fill=(173, 166, 192), font=font)
            y += ((len(g) + cols - 1) // cols) * (th + 30) + 16
        img.save(os.path.join(out, fname))


def load(here):
    """Both pattern files as {key: [{"d": path, "fill": bool}]}; sides from the files."""
    pats = {}
    for name in ("overworld.json", "underground.json"):
        with open(os.path.join(here, name), encoding="utf-8") as fh:
            for key, p in json.load(fh)["patterns"].items():
                pats[key] = [{"d": m[0], "fill": True} if isinstance(m, list) else {"d": m} for m in p["marks"]]
                if p["side"] == "lighter":
                    LIGHT.add(key)
                else:
                    LIGHT.discard(key)
    return pats


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    build(sys.argv[1] if len(sys.argv) > 1 else "out", load(here))
