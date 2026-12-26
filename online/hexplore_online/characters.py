"""Player-made characters: visible icon palettes, PNG validation, and upload helpers (16.11)."""

import base64
import binascii
import struct
import zlib

from hexmap import patterns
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


def validate_png(raw):
    """Verify `raw` is a valid framed PNG up to 256x256 px and 250 KB.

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
            width, height, _depth, color_type, comp, flt, _inter = struct.unpack(
                ">IIBBBBB", chunk_data,
            )
            if comp != 0 or flt != 0:
                raise CharacterError("Unsupported PNG format.")
            if not (1 <= width <= MAX_PNG_SIDE and 1 <= height <= MAX_PNG_SIDE):
                raise CharacterError("Picture must be at most 256 by 256 pixels.")
            transparent = color_type in (4, 6)
            saw_ihdr = True
        elif ctype == b"tRNS":
            transparent = True
        elif ctype == b"IDAT":
            saw_idat = True
        elif ctype == b"IEND":
            if length != 0:
                raise CharacterError("Invalid PNG ending.")
            saw_iend = True
            pos = end + 4
            break
        pos = end + 4
    if not (saw_ihdr and saw_idat and saw_iend) or pos != n:
        raise CharacterError("Invalid PNG file.")
    return width, height, transparent


def visible_icon_palettes(doc, screen):
    """Return icon palettes filtered to icons this player's Sight may see."""
    allowed = None if screen.sight.everything else allowed_pictures(doc, screen.sight)
    out = []
    for pal in doc.all_icon_palettes():
        items = []
        for ic in pal.icons:
            if allowed is not None and ic.shape == IMAGE:
                if not ic.picture or ic.picture not in allowed:
                    continue
            ref = screen.icons.ref(ic, doc.pointy)
            entry = {
                "id": ic.id,
                "label": ic.name or ic.label(),
                "ref": ref,
                "look": ic.to_dict(),
            }
            if ic.shape == PATTERN and not ic.fill:
                entry["c"] = patterns.mark_color("#303846", ic.side)
            items.append(entry)
        if items:
            out.append([pal.id, pal.name, items])
    return out


def parse_submitted_character(engine, screen, args):
    """Validate and build (char_name, Icon, pic_name_or_None) for a player submission."""
    doc = engine.doc_for(screen)
    raw_name = args.get("name")
    if not isinstance(raw_name, str):
        raise CharacterError("A character needs a name.")
    char_name = " ".join(raw_name.split())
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
        return char_name, ic, pic_name

    pal_id = args.get("paletteId")
    icon_id = args.get("iconId")
    pal = doc.icon_palette(pal_id) if isinstance(pal_id, str) else None
    if pal is None:
        raise CharacterError("Choose an icon or picture.")
    src = next((i for i in pal.icons if i.id == icon_id), None)
    if src is None:
        raise CharacterError("Choose an icon from the palette.")
    if src.shape == IMAGE and not screen.sight.everything:
        allowed = allowed_pictures(doc, screen.sight)
        if not src.picture or src.picture not in allowed:
            raise CharacterError("That icon isn't available to players.")
    ic = src.placed_copy()
    ic.name = char_name
    return char_name, ic, (ic.picture if ic.shape == IMAGE else None)
