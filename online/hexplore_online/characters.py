"""Player-made characters: visible icon palettes, PNG validation, and upload helpers (16.11)."""

import base64
import binascii
import struct
import unicodedata
import zlib

from hexmap import patterns
from hexmap.icon_palettes import BUILTIN_ICON_IDS
from hexmap.icons import IMAGE, PATTERN, Icon
from hexmap.photos import MAP_PREFIX, photo_name
from hexmap.visibility import allowed_pictures

PNG_SIG = b"\x89PNG\r\n\x1a\n"
MAX_PNG_BYTES = 250 * 1024
MAX_PNG_SIDE = 256
MAX_B64_CHARS = 360_000
MAX_CHAR_NAME = 60
MAX_PENDING_CHARS = 24


class CharacterError(ValueError):
    """Invalid player-made character request."""


def plain_text(text):
    """Text a player typed, on one line, without the characters that don't show: controls,
    halves of a character (they can't be saved) and the ones that turn text around. The
    joiner inside emoji stays."""
    kept = "".join(
        c if c == "\u200d" or unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Zl", "Zp") else " "
        for c in text
    )
    return " ".join(kept.split())


# The parts a character's picture may have. The page makes it anew from what the player
# chose, so a part that could carry something else (text, camera data, a profile) is refused.
_FIXED_CHUNKS = {b"sRGB": 1, b"gAMA": 4, b"cHRM": 32, b"pHYs": 9}
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}


def validate_png(raw):
    """Check that `raw` is a PNG up to 256x256 pixels and 250 KB, with nothing in it but
    the picture.

    Returns (width, height, transparent). Raises CharacterError on anything else.
    """
    if not isinstance(raw, (bytes, bytearray)) or not raw:
        raise CharacterError("A PNG picture is required.")
    if len(raw) > MAX_PNG_BYTES:
        raise CharacterError("The picture is larger than 250 KB.")
    if len(raw) < 33 or raw[:8] != PNG_SIG:
        raise CharacterError("Only PNG or JPEG pictures are allowed.")
    pos = 8
    width = height = 0
    color_type = 0
    transparent = False
    saw_ihdr = False
    saw_idat = False
    saw_iend = False
    n = len(raw)
    seen = set()
    data = []
    row = 0
    while pos + 12 <= n:
        length = struct.unpack(">I", raw[pos:pos + 4])[0]
        ctype = raw[pos + 4:pos + 8]
        end = pos + 8 + length
        if end + 4 > n:
            raise CharacterError("That picture file is incomplete.")
        chunk_data = raw[pos + 8:end]
        crc_expected = struct.unpack(">I", raw[end:end + 4])[0]
        crc_actual = zlib.crc32(ctype + chunk_data) & 0xffffffff
        if crc_actual != crc_expected:
            raise CharacterError("That PNG file is damaged.")
        if not saw_ihdr:
            if ctype != b"IHDR" or length != 13:
                raise CharacterError("Invalid PNG header.")
            width, height, depth, color_type, comp, flt, inter = struct.unpack(
                ">IIBBBBB", chunk_data,
            )
            if comp or flt or inter or depth not in _DEPTHS.get(color_type, ()):
                raise CharacterError("Unsupported PNG format.")
            if not (1 <= width <= MAX_PNG_SIDE and 1 <= height <= MAX_PNG_SIDE):
                raise CharacterError("Picture must be at most 256 by 256 pixels.")
            transparent = color_type in (4, 6)
            row = 1 + (width * _CHANNELS[color_type] * depth + 7) // 8
            saw_ihdr = True
        elif ctype == b"IDAT":
            saw_idat = True
            data.append(chunk_data)
        elif ctype == b"IEND":
            if length != 0:
                raise CharacterError("Invalid PNG ending.")
            saw_iend = True
            pos = end + 4
            break
        else:
            if ctype == b"tRNS":
                transparent = True
                fits = not saw_idat and length <= (256 if color_type == 3 else 6)
            elif ctype == b"PLTE":
                fits = not saw_idat and 0 < length <= 768 and length % 3 == 0
            else:
                fits = _FIXED_CHUNKS.get(ctype) == length
            if not fits or ctype in seen:
                raise CharacterError("That PNG has more in it than a picture.")
            seen.add(ctype)
        pos = end + 4
    if not (saw_ihdr and saw_idat and saw_iend) or pos != n:
        raise CharacterError("Invalid PNG file.")
    inflate = zlib.decompressobj()
    try:   # never more than the picture's own size, whatever the file unpacks to
        rows = inflate.decompress(b"".join(data), row * height + 1)
    except zlib.error as exc:
        raise CharacterError("That PNG file is damaged.") from exc
    if (len(rows) != row * height or not inflate.eof or inflate.unused_data
            or any(b > 4 for b in rows[::row])):
        raise CharacterError("That PNG file is damaged.")
    return width, height, transparent


def _open_icons(doc, sight):
    """What tells a player may see a palette's icon: every icon of the built-in palettes,
    and of the DM's own those they can already see on the map (the others can name or show
    what the DM is keeping back). None for the DM."""
    if sight.everything:
        return None
    pv = doc.player_view
    links = set()
    if not sight.hides_kind("icons", doc):
        for (lid, k), cells in doc.layers.items():
            if lid in pv["levels"] and k in pv["scales"]:
                links.update(ic.link for cell in cells.values() for ic in cell.icons
                             if ic.link and sight.icon(ic, doc))
    return links, allowed_pictures(doc, sight)


def _may_use(pal, ic, opened):
    if opened is None:
        return True
    links, pictures = opened
    if pal.id not in BUILTIN_ICON_IDS and ic.id not in links:
        return False
    return ic.shape != IMAGE or bool(ic.picture and ic.picture in pictures)


def visible_icon_palettes(doc, screen):
    """Return icon palettes filtered to icons this player's Sight may see."""
    opened = _open_icons(doc, screen.sight)
    out = []
    for pal in doc.all_icon_palettes():
        items = []
        for ic in pal.icons:
            if not _may_use(pal, ic, opened):
                continue
            ref = screen.icons.ref(ic, doc.pointy)
            entry = {
                "id": ic.id,
                "label": ic.name or ic.label(),
                "ref": ref,
            }
            if ic.shape == PATTERN and not ic.fill:
                entry["c"] = patterns.mark_color("#303846", ic.side)
            items.append(entry)
        if items:
            out.append([pal.id, pal.name, items])
    return out


def parse_submitted_character(engine, screen, args):
    """Validate and build (char_name, Icon, pic_name_or_None, keep_picture_or_None) for a
    player submission. `keep_picture()` writes the picture: nothing is written before the
    character is accepted."""
    doc = engine.doc_for(screen)
    raw_name = args.get("name")
    if not isinstance(raw_name, str):
        raise CharacterError("A character needs a name.")
    char_name = plain_text(raw_name)
    if not char_name:
        raise CharacterError("A character needs a name.")
    if len(char_name) > MAX_CHAR_NAME:
        raise CharacterError(f"Character name must be at most {MAX_CHAR_NAME} characters.")

    b64 = args.get("imageBase64")
    if b64 is not None:
        if not isinstance(b64, str) or not b64 or len(b64) > MAX_B64_CHARS:
            raise CharacterError("Picture upload is too large or invalid.")
        if b64.startswith("data:"):
            head, _sep, tail = b64.partition(",")
            if not head.lower().startswith("data:image/png;base64"):
                raise CharacterError("Only PNG pictures may be uploaded.")
            b64 = tail
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise CharacterError("Invalid picture upload.") from exc
        _w, _h, transparent = validate_png(raw)
        pic_name = photo_name(raw)

        def keep_picture():
            if engine.files is not None:
                engine.files.photo_store.write(pic_name, raw)
            else:
                engine.doc.assets[MAP_PREFIX + pic_name] = raw

        ic = Icon(
            shape=IMAGE,
            picture=pic_name,
            picture_name=char_name,
            picture_transparent=transparent,
            name=char_name,
        )
        return char_name, ic, pic_name, keep_picture

    pal_id = args.get("paletteId")
    icon_id = args.get("iconId")
    pal = doc.icon_palette(pal_id) if isinstance(pal_id, str) else None
    if pal is None:
        raise CharacterError("Choose an icon or picture.")
    src = next((i for i in pal.icons if i.id == icon_id), None)
    if src is None:
        raise CharacterError("Choose an icon from the palette.")
    if not _may_use(pal, src, _open_icons(doc, screen.sight)):
        raise CharacterError("Choose an icon from the palette.")
    ic = src.placed_copy()
    ic.name = char_name
    return char_name, ic, (ic.picture if ic.shape == IMAGE else None), None
