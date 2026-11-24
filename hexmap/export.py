"""PNG and JPEG export with Pillow. No tkinter here.

Only import this module after checking that Pillow is installed.
"""

import math

from PIL import Image, ImageDraw, ImageFont

from .hexmath import SQRT3, corner_offsets, hex_to_pixel
from .icons import SHADOW_OFFSET, icon_contours, keyhole, outline_pixels, text_pixel_size
from .image_render import paste_images
from .images import UNIT
from .path_draw import MISSING_STYLE, dash, dashes, shaped, widths, world_points
from .photo_render import hex_box, photo_layer, render_tile
from .photos import PhotoFill, fill_color, is_special
from .render import (ICON_MIN_SIZE, LINK_MARK, MARKER_SPOTS, label_px, label_text,
                     marker_icon)
from .colors import CANVAS_BG, CELL, elevation_shade, label_color_for
from .export_area import MAX_PIXELS, MIN_HEX, export_area


_FONT_CANDIDATES = ("DejaVuSans.ttf", "arial.ttf", "Arial.ttf", "segoeui.ttf",
                    "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf",
                    "/System/Library/Fonts/Supplemental/Arial.ttf")


def _font(px):
    for name in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, px)
        except (OSError, IOError):
            continue
    try:
        return ImageFont.load_default(size=px)
    except TypeError:  # Pillow older than 10.1 has no sized default font
        return None


def _rgba(color, alpha):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5)) + (alpha,)


def _paste_polygons(img, contours, color, alpha, outline=None, width=0):
    """Draw contours (with holes) onto a small transparent tile and composite it,
    so opacity blends with whatever is underneath."""
    pts = [p for c in contours for p in c]
    pad = int(width) + 2
    x0 = int(min(p[0] for p in pts)) - pad
    y0 = int(min(p[1] for p in pts)) - pad
    x1 = int(max(p[0] for p in pts)) + pad + 1
    y1 = int(max(p[1] for p in pts)) + pad + 1
    if x1 <= 0 or y1 <= 0 or x0 >= img.width or y0 >= img.height:
        return
    tile = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    shifted = [[(x - x0, y - y0) for x, y in c] for c in contours]
    if color:
        draw.polygon(keyhole(shifted), fill=_rgba(color, alpha))
    if outline and width:
        for c in shifted:
            draw.line(c + [c[0]], fill=_rgba(outline, alpha), width=max(1, int(round(width))),
                      joint="curve")
    img.alpha_composite(tile, dest=(x0, y0))


def _paste_text(img, icon, x, y, px, color, alpha, outline=None, width=0):
    font = _font(px)
    if font is None:
        return
    stroke = int(round(width)) if outline else 0
    box = ImageDraw.Draw(img).textbbox((0, 0), icon.text, font=font, stroke_width=stroke)
    w, h = box[2] - box[0] + 4, box[3] - box[1] + 4
    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((2 - box[0], 2 - box[1]), icon.text, font=font,
                              fill=_rgba(color or outline, alpha), stroke_width=stroke,
                              stroke_fill=_rgba(outline, alpha) if outline else None)
    if icon.rotation:
        tile = tile.rotate(-icon.rotation, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(tile, dest=(int(x - tile.width / 2), int(y - tile.height / 2)))


def _paste_icon(img, icon, cx, cy, size, pointy):
    alpha = int(round(255 * icon.opacity))
    width = outline_pixels(icon, size)
    shadow_alpha = int(round(255 * 0.55 * icon.opacity))
    if icon.shape == "text":
        if not icon.text:
            return
        px = text_pixel_size(icon, size)
        x, y = cx + icon.x * size, cy + icon.y * size
        if icon.shadow:
            _paste_text(img, icon, x + SHADOW_OFFSET[0] * size, y + SHADOW_OFFSET[1] * size, px,
                        "#000000", shadow_alpha)
        _paste_text(img, icon, x, y, px, icon.fill, alpha, icon.outline, width)
        return
    if icon.shadow:
        sc = icon_contours(icon, cx, cy, size, pointy, SHADOW_OFFSET)
        if sc:
            _paste_polygons(img, sc, "#000000", shadow_alpha)
    contours = icon_contours(icon, cx, cy, size, pointy)
    if contours:
        _paste_polygons(img, contours, icon.fill, alpha, icon.outline, width)


def _paste_photos(img, doc, cells, centers, size, pointy, corners, origin, photo_source,
                  plain=()):
    """Draw photo fills inside the same hex outlines as the colored hexes, so the two
    line up exactly: cropped photos hex by hex (each fill's picture made once), tiled
    ones as one texture per fill over the whole image. Hexes in `plain` keep their
    color (split or shaded, as on screen)."""
    w, h = hex_box(size, pointy)
    w, h = w + 2, h + 2   # room for the outline's rounding
    crops, tiles = {}, {}
    for hx in cells:
        fill = doc.effective_fill(hx)
        if not isinstance(fill, PhotoFill) or hx in plain:
            continue
        src = photo_source(fill.asset)
        if src is None:
            continue
        cx, cy = centers[hx]
        poly = [(cx + dx, cy + dy) for dx, dy in corners]
        if fill.mode == "tile":
            tiles.setdefault(fill, (src, []))[1].append(poly)
            continue
        if fill not in crops:
            crops[fill] = photo_layer(src, fill, size, pointy, w, h, w / 2, h / 2)
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).polygon([(x - x0, y - y0) for x, y in poly], fill=255)
        img.paste(crops[fill], (x0, y0), mask)
    for fill, (src, polys) in tiles.items():
        tile = render_tile(src, fill, (0, 0, img.width, img.height), origin, size, polys)
        img.alpha_composite(tile)


def _this_level(_h, own):
    """The mix for "This Level only" (7.24): the hex's own color; Air and Void are
    see-through, so air shows nothing under it."""
    if is_special(own):
        return None
    return own or CELL


def export_png(path, doc, hex_size, show_labels, coord_mode, show_gaps=True, photo_source=None,
               shading=False, fmt="png", quality=90, icons=True, markers=False, mix=None,
               covered=None, clip=None, images=()):
    """Draw the hexes shown as on screen: colors and photos, icons and labels.

    `photo_source(name)` returns a photo as a Pillow image (or None). `mix(h, own)` is
    the color a hex shows with the Levels drawn (7.24, "As shown"), given its own (a
    color, AIR, VOID or None), or None where only the bare background shows; without
    it, only this Level is drawn. `covered(h)` says where a photo can't show as it is
    (something is mixed into it). Bare hexes (Air and Void, 7.17) are left as
    see-through pixels in a PNG, the whole hex, gap included; a PNG without them is
    saved without transparency, as before; a JPEG (`fmt` "jpeg", at `quality`) has the
    background color there. With `shading`, hexes with an elevation are shaded as on
    screen (7.23). `icons` and `markers` (link markers, 7.18) can be left out. `clip`
    limits the image to a rectangle of the map (in hex-size-1 units). `images` are the
    image layers drawn (8.16, "As shown"): (layer, opacity, Mips, cover, under), as
    image_render.paste_images takes them, over the hexes and under the icons. The
    sheet's paths (9.13) come over those and under the icons, as on screen."""
    ss = 2  # draw at 2x and downsample for smooth edges
    pointy = doc.pointy
    mix = mix or _this_level
    cells, (bx0, by0, bx1, by1), pad = export_area(doc, clip)
    size = max(MIN_HEX, hex_size) * ss
    pad *= ss
    est = ((bx1 - bx0) * size + 2 * pad) * ((by1 - by0) * size + 2 * pad)
    if est > MAX_PIXELS:   # the dialog stays under it; this is a last guard
        size *= math.sqrt(MAX_PIXELS / est)
    width = max(1, int((bx1 - bx0) * size + 2 * pad))
    height = max(1, int((by1 - by0) * size + 2 * pad))
    offx, offy = pad - bx0 * size, pad - by0 * size

    img = Image.new("RGBA", (width, height), CANVAS_BG)
    draw = ImageDraw.Draw(img)
    gap = ((2 if size / ss >= 14 else 1) * ss) if show_gaps else 0
    # Shrink each hex a little instead of stroking an outline, to leave the gap.
    inset = max(0.0, 1.0 - gap / (SQRT3 * size))
    corners = [(dx * inset, dy * inset) for dx, dy in corner_offsets(size, pointy)]

    font, texts = None, None
    if show_labels:
        texts = {h: label_text(h, coord_mode, pointy) for h in cells}
        font_px = label_px(texts.values(), size, 15 * ss)
        if font_px >= 8 * ss:
            font = _font(int(font_px))

    def own_of(fill):
        return fill if fill is None or is_special(fill) else fill_color(fill)

    centers, colors, plain = {}, {}, set()
    holes = False
    full = corner_offsets(size, pointy)
    for h in cells:
        cx, cy = hex_to_pixel(h[0], h[1], size, pointy)
        cx, cy = centers[h] = cx + offx, cy + offy
        fill = doc.effective_fill(h)
        color = mix(h, own_of(fill))
        if color is None:
            # Drawing replaces pixels, so a clear polygon cuts a see-through hole.
            draw.polygon([(cx + dx, cy + dy) for dx, dy in full], fill=(0, 0, 0, 0))
            holes = True
            continue
        rise = doc.elevation(h) if shading else None

        def shade(color, rise=rise):
            return color if rise is None else elevation_shade(color, rise)
        colors[h] = shade(color)
        draw.polygon([(cx + dx, cy + dy) for dx, dy in corners], fill=colors[h])
        pieces = doc.wedge_shapes(h)
        for piece, paint in pieces or ():   # a shared hex drawn split (7.21)
            mixed = mix(h, own_of(paint))
            color = CANVAS_BG if mixed is None else shade(mixed)
            draw.polygon([(cx + x * size * inset, cy + y * size * inset) for x, y in piece],
                         fill=color)
        if pieces or rise is not None or (covered is not None and covered(h)):
            plain.add(h)
    if photo_source is not None:
        _paste_photos(img, doc, cells, centers, size, pointy, corners, (offx, offy),
                      photo_source, plain | {h for h in cells if h not in colors})
    if images:   # drawn into img in place, so `draw` still draws on it
        paste_images(img, images, centers, size, pointy, (offx, offy),
                     UNIT * size / doc.hex_size_of(doc.sheet.scale), doc.sheet.scale > 0,
                     gap)
    if doc.sheet_paths():
        _draw_paths(ImageDraw.Draw(img), doc, size, pointy, (offx, offy))

    # Icons go above every hex (they may reach over a neighbor), labels on top.
    if size / ss >= ICON_MIN_SIZE and (icons or markers):
        for h in cells:
            if icons:
                for icon, _source in doc.shown_icons(h):
                    _paste_icon(img, icon, *centers[h], size, pointy)
            if markers:
                for icon in _marker_icons(doc, h):
                    _paste_icon(img, icon, *centers[h], size, pointy)
        draw = ImageDraw.Draw(img)

    for h in cells:
        cx, cy = centers[h]
        if font is not None:
            try:
                draw.text((cx, cy), texts[h], fill=label_color_for(colors.get(h, CELL)),
                          font=font, anchor="mm")
            except (TypeError, ValueError):  # very old Pillow without anchor support
                font = None

    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
    img = img.resize((max(1, width // ss), max(1, height // ss)), resample)
    if fmt == "jpeg":
        flat = Image.new("RGB", img.size, CANVAS_BG)
        flat.paste(img, mask=img.getchannel("A"))
        flat.save(path, "JPEG", quality=max(1, min(95, int(quality))))
        return
    (img if holes else img.convert("RGB")).save(path, "PNG")


def _draw_paths(draw, doc, size, pointy, offset):
    """The sheet's paths, each in its style (path_draw), with round ends and joins."""
    ox, oy = offset
    for p in doc.sheet_paths():
        style = doc.path_style(p.style) or MISSING_STYLE
        pts = shaped([(x + ox, y + oy) for x, y in world_points(p, size, pointy)], style, size)
        w, border = widths(style, size)
        pattern = dash(style, w)
        runs = dashes(pts, *pattern) if pattern else [pts]
        for width, color in ((border, style.border_color), (w, style.color)):
            if not width:
                continue
            for run in runs:
                draw.line(run, fill=color, width=max(1, int(round(width))), joint="curve")
                r = width / 2.0
                for x, y in (run[0], run[-1]):
                    draw.ellipse((x - r, y - r, x + r, y + r), fill=color)


def _marker_icons(doc, h):
    """The Icons of a hex's link markers (7.18), placed as on screen. A link from before
    7.18 (no marker) shows Stage 6's yellow ring as a hollow yellow circle."""
    cell = doc.cells.get(h)
    out = []
    for i, link in enumerate(cell.links if cell is not None else ()):
        spot = MARKER_SPOTS[min(i, len(MARKER_SPOTS) - 1)]
        if link.shape is None:
            out.append(marker_icon("circle", LINK_MARK, "in", *spot))
        else:
            out.append(marker_icon(link.shape, link.color, link.way, *spot))
    return out
