"""Image layers' requests (Stage 14b): the picked image's handles, crop mode,
controls and File > Import Image..., run by the engine (`images.py`, `model.py`).

`OPS` maps each request name to fn(engine, screen, args), merged into `door.OPS`.
"""

import math
import os

from . import deps
from .door_tools import ToolError as RequestError
from .hexmath import hex_to_pixel
from .images import (MIN_LEFT, NO_CROP, UNIT, clean_crop, drag_place, fit_place,
                     import_image as read_image_file)
from .model import EDIT_LEVELS, EditBlocked
from .photos import PHOTO_TYPES

LABELS = {"move": "Move image", "resize": "Resize image", "rotate": "Rotate image"}
PLACE_KEYS = ("x", "y", "width", "height", "rotation")


def _image_dict(engine, im):
    """Everything the screen needs for one image layer on the screen's Scale."""
    doc = engine.doc
    f = UNIT / doc.hex_size_of(doc.sheet.scale)
    v = doc.image_view(im.id)
    return {
        "id": im.id,
        "name": im.name,
        "pic": im.asset.rsplit("/", 1)[-1],
        "x": im.x,
        "y": im.y,
        "w": im.width,
        "h": im.height,
        "rot": im.rotation,
        "crop": list(im.crop),
        "px": list(im.pixels),
        "locked": bool(im.locked),
        "cropped": bool(im.cropped),
        "onScale": bool(doc.image_on_scale(im)),
        "homeScale": doc.scale_name(doc.image_home(im)),
        "shown": bool(v.shown),
        "op": v.opacity / 100.0,
        "f": f,
    }


def _require_paint(engine):
    if not engine.doc.allows(EDIT_LEVELS):
        raise EditBlocked(EDIT_LEVELS)


def _image(engine, args):
    im = engine.doc.image_layer(args.get("id"))
    if im is None:
        raise RequestError("That image isn't on this map.")
    return im


def _point2(val, name):
    try:
        x, y = float(val[0]), float(val[1])
    except (TypeError, ValueError, IndexError):
        raise RequestError(f"A point is needed ({name}).")
    if not (math.isfinite(x) and math.isfinite(y)):
        raise RequestError(f"A point is needed ({name}).")
    return (x, y)


def _place_tuple(val):
    try:
        parts = tuple(float(v) for v in val)
    except (TypeError, ValueError):
        raise RequestError("A place is needed (x, y, width, height, rotation).")
    if len(parts) != 5 or not all(math.isfinite(v) for v in parts):
        raise RequestError("A place is needed (x, y, width, height, rotation).")
    return parts


def _crop_tuple(val):
    try:
        parts = tuple(float(v) for v in val)
    except (TypeError, ValueError):
        raise RequestError("A crop is needed (left, top, right, bottom).")
    if len(parts) != 4 or not all(math.isfinite(v) for v in parts):
        raise RequestError("A crop is needed (left, top, right, bottom).")
    return clean_crop(parts)


def crop_drag(kind, index, start, p0, p):
    """The crop a crop-mode drag gives (`legacy_ui/image_handles.py`): `kind` is
    "corner" (0..3: top left, top right, bottom right, bottom left), "side" (0..3:
    top, right, bottom, left) or "slide"; `start` is the crop when the drag began;
    p0 and p are (u, v) in the whole picture, 0 to 1 across and down."""
    left, top, right, bottom = start
    u, v = p
    if kind == "slide":
        du, dv = u - p0[0], v - p0[1]
        new_left = max(0.0, min(left + right, left + du))
        new_top = max(0.0, min(top + bottom, top + dv))
        return (new_left, new_top, left + right - new_left, top + bottom - new_top)
    if kind == "corner":
        table = (("left", "top"), ("right", "top"), ("right", "bottom"), ("left", "bottom"))
    elif kind == "side":
        table = (("top",), ("right",), ("bottom",), ("left",))
    else:
        raise RequestError("Unknown crop drag kind.")
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < 4:
        raise RequestError("A crop handle index is needed (0 to 3).")
    for side in table[index]:
        if side == "left":
            left = max(0.0, min(1.0 - right - MIN_LEFT, u))
        elif side == "right":
            right = max(0.0, min(1.0 - left - MIN_LEFT, 1.0 - u))
        elif side == "top":
            top = max(0.0, min(1.0 - bottom - MIN_LEFT, v))
        else:
            bottom = max(0.0, min(1.0 - top - MIN_LEFT, 1.0 - v))
    return (left, top, right, bottom)


def _visible_map_box(doc, view, size):
    """The part of the map on screen, in base Scale hexes (app.visible_map_box)."""
    f = UNIT * size / doc.hex_size_of(doc.sheet.scale)
    sx0, sy0, sx1, sy1 = view
    pts = [hex_to_pixel(q, r, size, doc.pointy) for q, r in doc.view_set]
    if pts:
        gx0 = min(p[0] for p in pts) - size
        gy0 = min(p[1] for p in pts) - size
        gx1 = max(p[0] for p in pts) + size
        x0, y0 = max(sx0, gx0), max(sy0, gy0)
        x1, y1 = min(sx1, gx1), min(sy1, gy1)
        if x1 > x0 and y1 > y0:
            sx0, sy0, sx1, sy1 = x0, y0, x1, y1
    return (sx0 / f, sy0 / f, sx1 / f, sy1 / f)


def op_image_state(engine, screen, args):
    """All image layers with their place, crop, lock and scale state."""
    return {"images": [_image_dict(engine, im) for im in engine.doc.images]}


def op_image_drag(engine, screen, args):
    """A handle drag (move, resize or rotate) via `images.drag_place`.
    With `commit`, sets the image's place as one undo step."""
    _require_paint(engine)
    im = _image(engine, args)
    if im.locked:
        raise RequestError("This image is locked: untick Lock in Layers to move it.")
    kind = args.get("kind")
    if kind not in LABELS:
        raise RequestError("Unknown drag kind.")
    corner = args.get("corner")
    if kind == "resize":
        if not isinstance(corner, int) or isinstance(corner, bool) or not 0 <= corner < 4:
            raise RequestError("A corner is needed (0 to 3).")
    start = _place_tuple(args["start"]) if args.get("start") is not None else im.place
    p0 = _point2(args.get("p0"), "p0")
    p = _point2(args.get("p"), "p")
    place = drag_place(kind, start, corner, p0, p, bool(args.get("shift")))
    if args.get("commit"):
        engine.doc.set_image_place(im.id, place, label=LABELS[kind])
        im = engine.doc.image_layer(im.id)
        return {"place": list(im.place), "image": _image_dict(engine, im)}
    return {"place": list(place)}


def op_image_place(engine, screen, args):
    """Set the picked image's place, either all five values or one box field."""
    _require_paint(engine)
    im = _image(engine, args)
    if im.locked:
        raise RequestError("This image is locked: untick Lock in Layers to move it.")
    key = args.get("key")
    if key is not None:
        if key not in PLACE_KEYS:
            raise RequestError("Unknown place field.")
        try:
            value = float(args.get("value"))
        except (TypeError, ValueError):
            raise RequestError("Type a number.")
        if not math.isfinite(value):
            raise RequestError("Type a number.")
        place_map = dict(zip(PLACE_KEYS, im.place))
        place_map[key] = value
        place = tuple(place_map[k] for k in PLACE_KEYS)
        label = "Place image"
        merge_key = ("image box", screen.id, im.id, key)
    else:
        place = _place_tuple(args.get("place"))
        label = LABELS.get(args.get("kind"), "Place image")
        merge_key = None
    engine.doc.set_image_place(im.id, place, label=label, merge_key=merge_key)
    im = engine.doc.image_layer(im.id)
    return {"image": _image_dict(engine, im)}


def op_image_crop_drag(engine, screen, args):
    """Preview crop shares while dragging a crop bar or sliding the crop frame."""
    _require_paint(engine)
    im = _image(engine, args)
    if im.locked:
        raise RequestError("A locked image can't be cropped: untick Lock first.")
    start = _crop_tuple(args["start"]) if args.get("start") is not None else im.crop
    p0 = _point2(args.get("p0"), "p0")
    p = _point2(args.get("p"), "p")
    crop = crop_drag(args.get("kind"), args.get("index"), start, p0, p)
    return {"crop": list(crop)}


def op_image_crop(engine, screen, args):
    """Keep a crop or reset it to the whole picture (one undo step)."""
    _require_paint(engine)
    im = _image(engine, args)
    if im.locked:
        raise RequestError("A locked image can't be cropped: untick Lock first.")
    crop = NO_CROP if args.get("reset") else _crop_tuple(args.get("crop"))
    engine.doc.set_image_crop(im.id, crop)
    im = engine.doc.image_layer(im.id)
    return {"image": _image_dict(engine, im)}


def op_image_lock(engine, screen, args):
    """Lock or unlock an image layer (one undo step)."""
    _require_paint(engine)
    im = _image(engine, args)
    if "locked" not in args:
        raise RequestError("A lock value is needed.")
    engine.doc.set_image_locked(im.id, bool(args["locked"]))
    im = engine.doc.image_layer(im.id)
    return {"image": _image_dict(engine, im)}


def _ask_image_path(engine):
    start = os.path.dirname(engine.current_path) if engine.current_path else None
    if hasattr(engine.native, "ask_image_path"):
        return engine.native.ask_image_path(start)

    # Fallback until Native.ask_image_path is added in hexmap/native.py.
    def _run(root):
        from tkinter import filedialog
        return filedialog.askopenfilename(
            parent=root, title="Import Image", initialdir=start or None,
            filetypes=PHOTO_TYPES) or None
    return engine.native.ask(_run)


def op_image_import(engine, screen, args):
    """File > Import Image... and Add image...: import a picture as an image layer."""
    _require_paint(engine)
    if not deps.pillow_available():
        raise RequestError("This feature needs Pillow.")
    path = args.get("path")
    if path is None:
        if engine.native is None:
            raise RequestError("A file is needed.")
        path = _ask_image_path(engine)
        if not path:
            return None
    path = str(path)
    try:
        asset, data, pixels = read_image_file(path)
    except Exception as exc:
        raise RequestError(f"Could not use this image:\n{exc}")
    doc = engine.doc
    if args.get("box") is not None:
        try:
            box = tuple(float(v) for v in args["box"][:4])
            if len(box) != 4 or not all(math.isfinite(v) for v in box):
                raise ValueError
        except (TypeError, ValueError):
            raise RequestError("A box is needed (x0, y0, x1, y1).")
    elif args.get("view") is not None and args.get("size") is not None:
        try:
            view = tuple(float(v) for v in args["view"][:4])
            size = float(args["size"])
            if len(view) != 4 or not all(math.isfinite(v) for v in view) or size <= 0:
                raise ValueError
        except (TypeError, ValueError):
            raise RequestError("A valid view and size are needed.")
        box = _visible_map_box(doc, view, size)
    else:
        box = _visible_map_box(doc, (-500.0, -400.0, 500.0, 400.0), UNIT)
    name = os.path.splitext(os.path.basename(path))[0]
    iid = doc.add_image(name, asset, data, pixels, fit_place(pixels, box))
    im = doc.image_layer(iid)
    under = doc.level(doc.sheet.level).name
    note = (f"Added the image \u201c{im.name}\u201d under {under}, "
            "whose paint draws over it. To place it, drag it on the map (a "
            "corner resizes it, the round knob turns it). Esc goes back to the "
            "Level.")
    return {"id": iid, "image": _image_dict(engine, im), "note": note}


OPS = {
    "image.state": op_image_state,
    "image.drag": op_image_drag,
    "image.place": op_image_place,
    "image.crop_drag": op_image_crop_drag,
    "image.crop": op_image_crop,
    "image.lock": op_image_lock,
    "image.import": op_image_import,
}
