"""The icon editor on the engine's side (15.09; reused by 15.10, 15.12, 15.14).

The screen (`hexmap/screen/iconeditor.js`) knows nothing about hexes, tags, swatches,
or palettes: it edits an open editor session (`sid`), whose subclass implements what the
icons are, what can change, and how edits land.
"""

import math
import os
import uuid

from . import deps, door_icon_palettes, door_palettes, door_pillow
from .colors import CELL, blend
from .door_tools import ToolError as RequestError
from .hexmath import DIRECTIONS, hex_to_pixel
from .icon_palettes import MY_ICONS, default_tag_icon, make_palette_icon
from .icons import (
    ICON_BASE,
    ICON_TAGS,
    IMAGE,
    KEEP_POSITION,
    MAX_SCALE,
    MIN_SCALE,
    PATTERN,
    SHAPES,
    SHAPE_LABELS,
    Icon,
    hit_test,
    new_icon_id,
    screen_box,
)
from .looks import icon_def
from .marks import pattern_color
from .model import EDIT_ICON_PALETTES, EDIT_ICONS, EDIT_LIBRARY, EDIT_PAINT, EDIT_PALETTES, TagError
from .modes import allows, blocked_message
from .palettes import Swatch
from .patterns import DARKER, LIGHTER, name_of
from .photos import MAP_PREFIX, MODES, PhotoFill, fill_color, import_photo, import_picture
from .themes import empty_hex

CANVAS_SIZE = 430
EDITOR_RADIUS = 165.0
PHOTO_ID = "__photo__"
COLOR_PREFIX = "color:"
TAG_PREFIX = "tag:"
PHOTO_PROPS = ("x", "y", "scale", "rotation", "flip_h", "flip_v", "mode")
WORKED = ((DARKER, "Worked out (darker)"), (LIGHTER, "Worked out (lighter)"))
OWN_COLOR = "Your own color"


def _sessions(engine):
    d = getattr(engine, "_editor_sessions", None)
    if d is None or getattr(engine, "_editor_doc_id", None) != id(engine.doc):
        d = {}
        engine._editor_sessions = d
        engine._editor_doc_id = id(engine.doc)
    return d


def _knob_pos(icon, cx, cy, r):
    box = screen_box(icon, cx, cy, r)
    tx = (box[0][0] + box[1][0]) / 2.0
    ty = (box[0][1] + box[1][1]) / 2.0
    ox = cx + icon.x * r
    oy = cy + icon.y * r
    d = math.hypot(tx - ox, ty - oy) or 1.0
    ext = 26.0
    return [tx + (tx - ox) / d * ext, ty + (ty - oy) / d * ext]


def _def_with_pattern_color(icon, base, pointy):
    d = icon_def(icon, pointy)
    if icon.shape == PATTERN:
        d["f"] = pattern_color(icon, base)
    return d


def _clip_preview_def(icon, base, pointy):
    """Faint unclipped geometry for clipped/pattern icons in the editor."""
    if icon.shape == PATTERN:
        return None
    whole = icon.copy()
    whole.clip = False
    whole.shadow = False
    whole.outline = None
    return icon_def(whole, pointy)


class BaseEditorSession:
    """Interface implemented by every icon-editor target (Hex, Value, Swatch, Palette)."""

    editable_layers = True
    scopes = True
    finishable = False
    allow_modes = ("paint", "annotate")
    canvas_size = CANVAS_SIZE
    editor_radius = EDITOR_RADIUS

    def __init__(self, engine):
        self.engine = engine
        self.doc = engine.doc
        self.selected = None
        self.scope = "hex"
        self.scope_tags = []
        self._drag_kind = None
        self._drag_iid = None

    def title(self):
        return "Icons"

    def icons(self):
        return []

    def inherited(self):
        return []

    def set_hidden(self, iid, hidden):
        pass

    def base(self):
        return empty_hex(self.engine.theme())

    def neighbors(self):
        return []

    def photo(self):
        return (None, None)

    def hex_world(self):
        return (0.0, 0.0)

    def pointy(self):
        return self.doc.pointy

    def kind(self, iid):
        return EDIT_ICONS

    def can_edit(self, mode, iid):
        return allows(mode, self.kind(iid))

    def refusal(self, mode, iid):
        return blocked_message(mode, self.kind(iid))

    def copies(self, iid):
        return 1

    def begin(self, label, iid):
        pass

    def commit(self):
        pass

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        pass

    def add(self, palette_icon):
        return None

    def remove(self, iid):
        pass

    def duplicate(self, iid):
        return None

    def move(self, iid, delta):
        pass

    def save_to_palette(self, iid, name, keep_position=False):
        pass

    def unlink(self, iid):
        pass

    def photo_note(self, selected_iid, mode):
        return ""

    def finish(self, ok):
        return None

    def exists(self):
        return True

    def extra_state(self):
        return None

    def _inherited_id(self, icon, src):
        return (COLOR_PREFIX if src == "color" else TAG_PREFIX) + icon.id

    def _find_inherited(self, iid):
        for icon, src, _t, off in self.inherited():
            if self._inherited_id(icon, src) == iid:
                return icon, off
        return None

    def icon_by_id(self, iid):
        if iid == PHOTO_ID:
            fill = self.photo()[0]
            if fill is None:
                return None
            return Icon(
                id=PHOTO_ID,
                shape="square",
                x=fill.x,
                y=fill.y,
                scale=fill.scale / ICON_BASE,
                rotation=fill.rotation,
                flip_h=fill.flip_h,
                flip_v=fill.flip_v,
                fill=None,
                outline=None,
            )
        return next((i for i in self.icons() if i.id == iid), None)

    def layer_ids(self):
        ids = [i.id for i in reversed(self.icons())]
        ids += [self._inherited_id(i, src) for i, src, _t, _off in reversed(self.inherited())]
        if self.photo()[0] is not None:
            ids.append(PHOTO_ID)
        return ids

    def _add_palettes(self, pointy):
        out = []
        for pal in self.doc.all_icon_palettes():
            items = []
            for ic in pal.icons:
                c = ic.copy()
                c.x = c.y = 0.0
                c.scale = 0.72 if c.shape == PATTERN else 1.0
                items.append({
                    "id": ic.id,
                    "label": ic.name or ic.label(),
                    "def": icon_def(c, pointy),
                    "fill": pattern_color(c, CELL) if c.shape == PATTERN else c.fill,
                })
            out.append({"id": pal.id, "name": pal.name, "icons": items})
        return out

    def state(self, mode):
        doc = self.doc
        pointy = self.pointy()
        base = self.base()
        ids = self.layer_ids()
        if self.selected not in ids:
            self.selected = ids[0] if ids else None
        if not self.can_edit(mode, None) and self.editable_layers:
            pass

        cx = cy = self.canvas_size / 2.0
        r = self.editor_radius

        own_by_id = {i.id: i for i in self.icons()}
        inherited_list = self.inherited()
        inh_map = {self._inherited_id(i, src): (i, src, tag, off)
                   for i, src, tag, off in inherited_list}
        fill_photo, photo_src = self.photo()

        layers = []
        for iid in ids:
            if iid == PHOTO_ID:
                layers.append({
                    "id": PHOTO_ID,
                    "kind": "photo",
                    "label": "Photo (base fill)",
                    "hidden": False,
                })
            elif iid in inh_map:
                ic, src, tag, off = inh_map[iid]
                from_text = "color" if src == "color" else f"tag {doc.tags[tag].name}"
                lbl = f"{ic.label()} (from {from_text}{', taken off' if off else ''})"
                layers.append({
                    "id": iid,
                    "kind": "color" if src == "color" else "tag",
                    "label": lbl,
                    "hidden": off,
                    "def": _def_with_pattern_color(ic, base, pointy),
                })
            elif iid in own_by_id:
                ic = own_by_id[iid]
                layers.append({
                    "id": ic.id,
                    "kind": "own",
                    "label": ic.label(),
                    "hidden": False,
                    "icon": ic.to_dict(),
                    "shapeLabel": (f"Pattern: {name_of(ic.pattern)}" if ic.shape == PATTERN
                                   else SHAPE_LABELS[ic.shape]),
                    "patternColor": pattern_color(ic, base) if ic.shape == PATTERN else None,
                    "workedChoice": ((DARKER if ic.side == DARKER else LIGHTER)
                                     if ic.shape == PATTERN and not ic.fill else "own"),
                    "picture": ic.picture,
                    "pictureName": ic.picture_name,
                    "pictureTransparent": ic.picture_transparent,
                    "def": _def_with_pattern_color(ic, base, pointy),
                    "rawDef": _clip_preview_def(ic, base, pointy) if ic.clip else None,
                    "unclippedR": (math.hypot(ic.x, ic.y) + ic.scale * 1.05
                                   if ic.shape == PATTERN else None),
                })

        # Underneath label for shown inherited tag icons (icon_editor.py:911-923).
        tag_names = [f"'{doc.tags[tag].name}'" for _i, _src, tag, off in inherited_list
                     if not off and tag is not None and tag in doc.tags]
        underneath = ""
        if tag_names:
            pl = "s" if len(tag_names) > 1 else ""
            underneath = f"Underneath: icon{pl} from tag{pl} {' and '.join(tag_names)}"

        sel_icon = self.icon_by_id(self.selected) if self.selected else None
        is_photo = self.selected == PHOTO_ID and fill_photo is not None
        is_own = self.selected is not None and self.selected in own_by_id
        handles = None
        if sel_icon is not None:
            box = screen_box(sel_icon, cx, cy, r)
            handles = {
                "box": [[round(x, 2), round(y, 2)] for x, y in box],
                "knob": [round(v, 2) for v in _knob_pos(sel_icon, cx, cy, r)],
                "ox": round(cx + sel_icon.x * r, 2),
                "oy": round(cy + sel_icon.y * r, 2),
            }

        neighbors_out = []
        for (dq, dr), nfill, nicons in self.neighbors():
            nx, ny = hex_to_pixel(dq, dr, r, pointy)
            neighbors_out.append({
                "dx": nx,
                "dy": ny,
                "fill": blend(nfill, "#252a33", 0.6),
                "rawFill": nfill,
                "icons": [_def_with_pattern_color(ic, nfill, pointy) for ic in nicons],
            })

        photo_out = None
        if fill_photo is not None:
            hx, hy = self.hex_world()
            photo_out = {
                "asset": fill_photo.asset,
                "mode": fill_photo.mode,
                "x": fill_photo.x,
                "y": fill_photo.y,
                "scale": fill_photo.scale,
                "rotation": fill_photo.rotation,
                "flip_h": fill_photo.flip_h,
                "flip_v": fill_photo.flip_v,
                "avg": fill_photo.avg,
                "hx": hx,
                "hy": hy,
            }

        pal = doc.icon_palette(doc.active_icon_palette)
        save_where = MY_ICONS if pal is None or pal.builtin else pal.name

        scope_tags = [t for t in self.scope_tags if t in doc.tags]
        self.scope_tags = scope_tags
        chosen_names = ", ".join(doc.tags[t].name for t in scope_tags) or "(none chosen)"
        copy_count = self.copies(self.selected) if (is_own or is_photo) else 0

        selected_data = None
        if is_photo:
            selected_data = {
                "id": PHOTO_ID,
                "kind": "photo",
                "mode": fill_photo.mode,
                "x": round(fill_photo.x, 4),
                "y": round(fill_photo.y, 4),
                "scale": round((fill_photo.scale / ICON_BASE) * 100.0, 2),
                "rotation": round(fill_photo.rotation, 2),
                "flip_h": fill_photo.flip_h,
                "flip_v": fill_photo.flip_v,
            }
        elif is_own:
            ic = own_by_id[self.selected]
            selected_data = {
                "id": ic.id,
                "kind": "own",
                "shape": ic.shape,
                "shapeLabel": (f"Pattern: {name_of(ic.pattern)}" if ic.shape == PATTERN
                               else SHAPE_LABELS[ic.shape]),
                "text": ic.text,
                "x": round(ic.x, 4),
                "y": round(ic.y, 4),
                "scale": round(ic.scale * 100.0, 2),
                "rotation": round(ic.rotation, 2),
                "flip_h": ic.flip_h,
                "flip_v": ic.flip_v,
                "fill": ic.fill,
                "outline": ic.outline,
                "outline_width": round(ic.outline_width, 2),
                "opacity": round(ic.opacity * 100.0),
                "shadow": ic.shadow,
                "clip": ic.clip,
                "patternColor": pattern_color(ic, base) if ic.shape == PATTERN else None,
                "workedChoice": ((DARKER if ic.side == DARKER else LIGHTER)
                                 if ic.shape == PATTERN and not ic.fill else "own"),
                "picture": ic.picture,
                "pictureName": ic.picture_name,
                "pictureTransparent": ic.picture_transparent,
            }

        return {
            "title": self.title(),
            "editableLayers": self.editable_layers,
            "scopes": self.scopes,
            "finishable": self.finishable,
            "allowModes": list(self.allow_modes),
            "pointy": pointy,
            "base": base,
            "plain": bool(self.engine.settings.get("editor_plain")),
            "canvasSize": self.canvas_size,
            "radius": self.editor_radius,
            "layers": layers,
            "selectedId": self.selected,
            "selected": selected_data,
            "handles": handles,
            "neighbors": neighbors_out,
            "photo": photo_out,
            "underneath": underneath,
            "photoNote": self.photo_note(self.selected, mode),
            "scope": self.scope,
            "copyCount": copy_count,
            "scopeTags": scope_tags,
            "chosenTagNames": chosen_names,
            "mapTags": [[t, doc.path(t)] for t in doc.walk() if doc.is_in_map(t)],
            "shapes": [[k, lbl] for k, lbl in SHAPES],
            "photoModes": [[k, lbl] for k, lbl in MODES],
            "workedChoices": [[k, lbl] for k, lbl in WORKED] + [["own", OWN_COLOR]],
            "addPalettes": self._add_palettes(pointy) if self.editable_layers else [],
            "savePaletteWhere": save_where,
            "inheritedHidden": (self._find_inherited(self.selected)[1]
                                if self._find_inherited(self.selected) else False),
            "exists": self.exists(),
            "extra": self.extra_state(),
        }


class HexSession(BaseEditorSession):
    """Edit the icons of one hex `h` live on the Document."""

    def __init__(self, engine, h):
        super().__init__(engine)
        self.h = h
        icons = self.icons()
        if icons:
            self.selected = icons[-1].id

    def title(self):
        return f"Icons: {self.doc.hex_title(self.h)[0]} ({self.h[0]}, {self.h[1]})"

    def icons(self):
        cell = self.doc.cells.get(self.h)
        return list(cell.icons) if cell is not None else []

    def inherited(self):
        return [(i, src, tag, self.doc.icon_hidden(self.h, i))
                for i, src, tag in self.doc.inherited_icons(self.h)]

    def set_hidden(self, iid, hidden):
        self.doc.hide_inherited_icon(self.h, iid, hidden)

    def base(self):
        return fill_color(self.doc.effective_fill(self.h)) or empty_hex(self.engine.theme())

    def neighbors(self):
        doc = self.doc
        empty = empty_hex(self.engine.theme())
        out = []
        for dq, dr in DIRECTIONS:
            n = (self.h[0] + dq, self.h[1] + dr)
            if n in doc.view_set:
                out.append(((dq, dr), fill_color(doc.effective_fill(n)) or empty,
                            [i for i, _src in doc.shown_icons(n)]))
        return out

    def photo(self):
        fill, src = self.doc.fill_info(self.h)
        return (fill, src) if isinstance(fill, PhotoFill) and src != "inherited" else (None, None)

    def photo_targets(self, scope, tag_ids=()):
        fill, src = self.photo()
        if fill is None or src != "paint":
            return []
        if scope == "hex":
            return [self.h]
        want = set(tag_ids)
        out = []
        for h, cell in self.doc.cells.items():
            p = cell.paint
            if isinstance(p, PhotoFill) and p.asset == fill.asset and p.mode == fill.mode:
                if scope == "tags" and h != self.h and not (self.doc.effective_tags(cell) & want):
                    continue
                out.append(h)
        return out

    def hex_world(self):
        return hex_to_pixel(self.h[0], self.h[1], 1.0, self.doc.pointy)

    def kind(self, iid):
        if iid == PHOTO_ID:
            return EDIT_PAINT if self.photo()[1] == "paint" else EDIT_LIBRARY
        return EDIT_ICONS

    def copies(self, iid):
        if iid == PHOTO_ID:
            return len(self.photo_targets("copies"))
        return len(self.doc.icon_targets(self.h, iid, "copies"))

    def begin(self, label, iid):
        self.doc.begin(label, kind=self.kind(iid))

    def commit(self):
        self.doc.commit()

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        if iid == PHOTO_ID:
            changes = {k: v for k, v in props.items() if k in PHOTO_PROPS}
            fill, src = self.photo()
            if fill is None:
                return
            if src == "paint":
                self.doc.update_photo_paint(self.photo_targets(scope, tag_ids), changes,
                                            merge_key)
            else:
                self.doc.update_tag(src, photo=fill.with_changes(**changes),
                                    label="Adjust tag photo")
            return
        targets = self.doc.icon_targets(self.h, iid, scope, tag_ids)
        self.doc.update_icons(targets, props, merge_key=merge_key)

    def add(self, palette_icon):
        return self.doc.place_icon([self.h], palette_icon, label="Add icon")[0][1]

    def remove(self, iid):
        self.doc.remove_icons([(self.h, iid)])

    def duplicate(self, iid):
        icon = self.doc.find_icon(self.h, iid)[1]
        return self.doc.place_icon([self.h], icon, at=(icon.x + 0.12, icon.y + 0.12),
                                   label="Duplicate icon")[0][1]

    def move(self, iid, delta):
        self.doc.move_icon(self.h, iid, delta)

    def save_to_palette(self, iid, name, keep_position=False):
        icon = self.doc.find_icon(self.h, iid)[1]
        _pid, new = self.doc.save_icon_to_palette(icon, name, keep_position,
                                                  self.doc.active_icon_palette)
        self.doc.update_icons([(self.h, iid)], {"link": new}, label="Link icon to palette icon")

    def unlink(self, iid):
        self.doc.update_icons([(self.h, iid)], {"link": new_icon_id()}, label="Unlink icon")

    def photo_note(self, selected_iid, mode):
        fill, src = self.photo()
        from_tag = selected_iid == PHOTO_ID and src not in (None, "paint")
        if from_tag:
            where = ("Changes here change it on every hex with that tag."
                     if self.doc.allows(EDIT_LIBRARY) else "Adjust it in Paint mode (F1).")
            return f"This photo comes from the tag '{self.doc.tags[src].name}'. {where}"
        if selected_iid and selected_iid.startswith(COLOR_PREFIX):
            return ("This icon comes with the hex's color. Edit it in Edit > Palettes..., in "
                    "the swatch.")
        if selected_iid == PHOTO_ID and fill is not None and fill.mode == "tile":
            return ("Tiled photos only line up across hexes that share the same settings; "
                    "'All copies' keeps them together.")
        return ""


class ValueSession(BaseEditorSession):
    """Single in-memory icon edited for a tag dialog (OK returns the Icon dict)."""

    editable_layers = False
    scopes = False
    finishable = True
    allow_modes = ("paint",)

    def __init__(self, engine, icon_dict, base, title):
        super().__init__(engine)
        self.icon = (Icon.from_dict(icon_dict) if isinstance(icon_dict, dict)
                     else default_tag_icon())
        if self.icon is None:
            self.icon = default_tag_icon()
        self._base = base or empty_hex(engine.theme())
        self._title = title or "Icon"
        self.selected = self.icon.id

    def title(self):
        return self._title

    def icons(self):
        return [self.icon]

    def base(self):
        return self._base

    def kind(self, iid):
        return EDIT_LIBRARY

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        d = self.icon.to_dict()
        d.update(props)
        updated = Icon.from_dict(d)
        if updated is not None:
            self.icon = updated
            self.selected = self.icon.id

    def finish(self, ok):
        return self.icon.to_dict() if ok else None


class SwatchSession(BaseEditorSession):
    """Edit a palette swatch live in the icon editor (layers, photo/color, name, tags)."""

    editable_layers = True
    scopes = False
    allow_modes = ("paint",)
    canvas_size = 330
    editor_radius = 128.0

    def __init__(self, engine, pid, sid):
        super().__init__(engine)
        self.pid = pid
        self.swatch_id = sid
        icons = self.icons()
        if icons:
            self.selected = icons[-1].id
        elif self.photo()[0] is not None:
            self.selected = PHOTO_ID

    @property
    def swatch(self):
        return self.doc.swatches_by_link().get((self.pid, self.swatch_id))

    def exists(self):
        return self.swatch is not None

    def _builtin(self):
        pal = self.doc.palette(self.pid)
        return pal is None or pal.builtin

    def title(self):
        sw = self.swatch
        if sw is None:
            return "Swatch"
        lock = " (built-in, read-only)" if self._builtin() else ""
        pal = self.doc.palette(self.pid)
        return f"Swatch: {sw.label()} in {pal.name}{lock}"

    def icons(self):
        sw = self.swatch
        return list(sw.icons) if sw is not None else []

    def base(self):
        sw = self.swatch
        return (fill_color(sw.fill) if sw is not None else None) or CELL

    def neighbors(self):
        icons = self.icons()
        return [(d, self.base(), icons) for d in DIRECTIONS]

    def photo(self):
        sw = self.swatch
        fill = sw.fill if sw is not None else None
        return (fill, "paint") if isinstance(fill, PhotoFill) else (None, None)

    def kind(self, iid):
        return EDIT_PALETTES

    def can_edit(self, mode, iid):
        return allows(mode, EDIT_PALETTES) and not self._builtin() and self.exists()

    def refusal(self, mode, iid):
        if self._builtin():
            return ("Built-in palettes can't be changed. Duplicate the palette in "
                    "Edit > Palettes... to edit a copy.")
        return blocked_message(mode, EDIT_PALETTES)

    def copies(self, iid):
        return 0

    def begin(self, label, iid):
        self.doc.begin(label, kind=EDIT_PALETTES)

    def commit(self):
        self.doc.commit()

    def _set_icons(self, icons, label, merge_key=None):
        self.doc.set_swatch_icons(self.pid, self.swatch_id, icons, label, merge_key)

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        sw = self.swatch
        if sw is None:
            return
        if iid == PHOTO_ID:
            changes = {k: v for k, v in props.items() if k in PHOTO_PROPS}
            if isinstance(sw.fill, PhotoFill):
                self.doc.update_swatch(self.pid, self.swatch_id,
                                       fill=sw.fill.with_changes(**changes),
                                       label="Adjust swatch photo", merge_key=merge_key)
            return
        icons = self.icons()
        for i, icon in enumerate(icons):
            if icon.id == iid:
                d = icon.to_dict()
                d.update(props)
                updated = Icon.from_dict(d)
                if updated is not None:
                    icons[i] = updated
        self._set_icons(icons, "Edit swatch icon", merge_key)

    def add(self, palette_icon):
        icon = palette_icon.placed_copy()
        self._set_icons(self.icons() + [icon], "Add swatch icon")
        return icon.id

    def remove(self, iid):
        self._set_icons([i for i in self.icons() if i.id != iid], "Remove swatch icon")

    def duplicate(self, iid):
        icons = self.icons()
        source = next((i for i in icons if i.id == iid), None)
        if source is None:
            return None
        icon = source.placed_copy(source.x + 0.12, source.y + 0.12)
        self._set_icons(icons + [icon], "Duplicate swatch icon")
        return icon.id

    def move(self, iid, delta):
        icons = self.icons()
        i = next((k for k, icon in enumerate(icons) if icon.id == iid), None)
        if i is not None and 0 <= i + delta < len(icons):
            icons[i], icons[i + delta] = icons[i + delta], icons[i]
            self._set_icons(icons, "Reorder swatch icons")

    def save_to_palette(self, iid, name, keep_position=False):
        icon = next((i for i in self.icons() if i.id == iid), None)
        if icon is None:
            return
        _pid, new = self.doc.save_icon_to_palette(icon, name, keep_position,
                                                  self.doc.active_icon_palette)
        self.update(iid, {"link": new})

    def unlink(self, iid):
        self.update(iid, {"link": new_icon_id()})

    def extra_state(self):
        sw = self.swatch
        if sw is None:
            return None
        is_photo = isinstance(sw.fill, PhotoFill)
        editable = self.can_edit("paint", None)
        if self._builtin():
            note = "Built-in palettes are read-only. Duplicate the palette to edit a copy."
        else:
            note = ("Hexes painted with this swatch follow each change at once: its color "
                    "or photo, its tags and its icons. Undo takes a change back.")
        return {
            "mode": "swatch",
            "draft": False,
            "paletteId": self.pid,
            "swatchId": self.swatch_id,
            "name": sw.name or "",
            "base": self.base(),
            "isPhoto": is_photo,
            "colorHint": "photo: adjust it in the layers below" if is_photo else "",
            "tags": list(sw.tags),
            "editable": editable,
            "note": note,
        }


class DraftSwatchSession(SwatchSession):
    """New swatch draft edited in memory; OK adds it to the palette as one undo step."""

    finishable = True

    def __init__(self, engine, pid, fill):
        self.draft = Swatch(fill)
        self.added = None
        super().__init__(engine, pid, None)

    @property
    def swatch(self):
        return self.draft

    def exists(self):
        return self.doc.palette(self.pid) is not None

    def _builtin(self):
        return False

    def title(self):
        pal = self.doc.palette(self.pid)
        return f"New swatch in {pal.name}" if pal else "New swatch"

    def can_edit(self, mode, iid):
        return allows(mode, EDIT_PALETTES)

    def begin(self, label, iid):
        pass

    def commit(self):
        pass

    def _set_icons(self, icons, label, merge_key=None):
        self.draft.icons = list(icons)

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        if iid == PHOTO_ID:
            changes = {k: v for k, v in props.items() if k in PHOTO_PROPS}
            if isinstance(self.draft.fill, PhotoFill):
                self.draft.fill = self.draft.fill.with_changes(**changes)
            return
        super().update(iid, props, scope, tag_ids, merge_key)

    def extra_state(self):
        d = super().extra_state()
        if d is None:
            return None
        d["draft"] = True
        d["note"] = ("OK adds this swatch at the end of the palette and picks it for "
                     "painting. Cancel leaves the palette as it was.")
        return d

    def finish(self, ok):
        if not ok:
            return None
        d = self.draft
        if self.doc.palette(self.pid) is None:
            return None
        self.added = self.doc.add_swatch(self.pid, d.fill, d.name, tags=d.tags,
                                         icons=d.icons, label="New swatch")
        return {"palette": self.pid, "swatch": self.added}


class PaletteIconSession(BaseEditorSession):
    """Edit a palette icon live in the icon editor (layers locked, name/keep/tags)."""

    editable_layers = False
    scopes = False
    allow_modes = ("paint",)
    canvas_size = 330
    editor_radius = 128.0

    def __init__(self, engine, pid, iid):
        super().__init__(engine)
        self.pid = pid
        self.iid = iid
        self.selected = iid

    @property
    def icon(self):
        pal = self.doc.icon_palette(self.pid)
        return pal.icon(self.iid) if pal is not None else None

    def exists(self):
        return self.icon is not None

    def _builtin(self):
        pal = self.doc.icon_palette(self.pid)
        return pal is None or pal.builtin

    def title(self):
        ic = self.icon
        if ic is None:
            return "Icon"
        lock = " (built-in, read-only)" if self._builtin() else ""
        pal = self.doc.icon_palette(self.pid)
        return f"Icon: {ic.name or ic.label()} in {pal.name}{lock}"

    def icons(self):
        ic = self.icon
        return [ic] if ic is not None else []

    def kind(self, iid):
        return EDIT_ICON_PALETTES

    def can_edit(self, mode, iid):
        return allows(mode, EDIT_ICON_PALETTES) and not self._builtin() and self.exists()

    def refusal(self, mode, iid):
        if self._builtin():
            return ("Built-in icon palettes can't be changed. Duplicate the palette in "
                    "Edit > Icon Palettes... to edit a copy.")
        return blocked_message(mode, EDIT_ICON_PALETTES)

    def begin(self, label, iid):
        self.doc.begin(label, kind=EDIT_ICON_PALETTES)

    def commit(self):
        self.doc.commit()

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        if not self.exists():
            return
        self.doc.update_palette_icon(self.pid, self.iid, props, merge_key=merge_key)

    def extra_state(self):
        ic = self.icon
        if ic is None:
            return None
        editable = self.can_edit("paint", None)
        pos_note = ("Its place in the hex counts only with \u201cKeep its position\u201d: "
                    "stamping it then puts it there instead of where you click.")
        tags_note = "Every hex with this icon has its tags, and follows when they change."
        note = (door_icon_palettes.BUILTIN_NOTE if self._builtin() else
                "Icons already stamped keep their own look. " + pos_note + " " + tags_note)
        return {
            "mode": "icon",
            "draft": False,
            "paletteId": self.pid,
            "iconId": self.iid,
            "name": ic.name or "",
            "keep": bool(ic.keeps_position),
            "tags": list(ic.carried_tags),
            "editable": editable,
            "note": note,
        }


class DraftPaletteIconSession(PaletteIconSession):
    """New icon draft edited in memory; OK adds it at the end of the icon palette."""

    finishable = True

    def __init__(self, engine, pid, draft):
        self.draft = draft
        self.added = None
        super().__init__(engine, pid, draft.id)

    @property
    def icon(self):
        return self.draft

    def exists(self):
        return self.doc.icon_palette(self.pid) is not None

    def _builtin(self):
        return False

    def title(self):
        pal = self.doc.icon_palette(self.pid)
        return f"New icon in {pal.name}" if pal else "New icon"

    def can_edit(self, mode, iid):
        return allows(mode, EDIT_ICON_PALETTES)

    def begin(self, label, iid):
        pass

    def commit(self):
        pass

    def update(self, iid, props, scope="hex", tag_ids=(), merge_key=None):
        d = self.draft.to_dict()
        d.update(props)
        updated = Icon.from_dict(d)
        if updated is not None:
            self.draft = updated
            self.selected = self.draft.id

    def extra_state(self):
        d = super().extra_state()
        if d is None:
            return None
        pos_note = ("Its place in the hex counts only with \u201cKeep its position\u201d: "
                    "stamping it then puts it there instead of where you click.")
        d["draft"] = True
        d["note"] = ("OK adds this icon at the end of the palette and picks it for stamping. "
                     "Cancel leaves the palette as it was. " + pos_note)
        return d

    def finish(self, ok):
        if not ok:
            return None
        if self.doc.icon_palette(self.pid) is None:
            return None
        d = self.draft
        icon = make_palette_icon(d, d.name.strip(), d.keeps_position)
        if d.carried_tags:
            icon.extra[ICON_TAGS] = [t for t in d.carried_tags if t in self.doc.tags]
        self.added = self.doc.add_palette_icon(self.pid, icon, label="New palette icon")
        return {"palette": self.pid, "icon": self.added}


def _require_session(engine, args):
    sid = args.get("sid")
    sess = _sessions(engine).get(sid)
    if sess is None:
        raise RequestError("That editor session has closed.")
    return sid, sess


def _clean_props(props):
    out = {}
    for k, v in (props or {}).items():
        if k == "text":
            out[k] = str(v or "")[:12]
        elif k in ("x", "y", "scale", "rotation", "outline_width", "opacity"):
            out[k] = float(v)
        elif k in ("flip_h", "flip_v", "shadow", "clip", "picture_transparent"):
            out[k] = bool(v)
        elif k in ("shape", "fill", "outline", "side", "mode", "picture", "picture_name"):
            out[k] = v
    return out


def op_open_hex(engine, screen, args):
    h_raw = args.get("h")
    try:
        h = (int(h_raw[0]), int(h_raw[1]))
    except (TypeError, ValueError, IndexError) as exc:
        raise RequestError("A hex is needed.") from exc
    if h not in engine.doc.view_set:
        raise RequestError("That hex is not in this view.")
    # Only one live hex editor session needed; replace stale hex session if desired.
    sid = "ed_" + uuid.uuid4().hex[:10]
    sess = HexSession(engine, h)
    _sessions(engine)[sid] = sess
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_open_value(engine, screen, args):
    sid = "ed_" + uuid.uuid4().hex[:10]
    sess = ValueSession(
        engine,
        args.get("icon"),
        args.get("base"),
        args.get("title") or "Icon",
    )
    _sessions(engine)[sid] = sess
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_open_swatch(engine, screen, args):
    pid, sw_id = args.get("paletteId"), args.get("swatchId")
    if engine.doc.swatches_by_link().get((pid, sw_id)) is None:
        raise RequestError("That swatch isn't in its palette.")
    sid = "ed_" + uuid.uuid4().hex[:10]
    sess = SwatchSession(engine, pid, sw_id)
    _sessions(engine)[sid] = sess
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_open_swatch_draft(engine, screen, args):
    if not allows(screen.mode, EDIT_PALETTES):
        raise RequestError(blocked_message(screen.mode, EDIT_PALETTES))
    pid = args.get("paletteId") or engine.doc.active_palette
    pal = engine.doc.palette(pid)
    if pal is None or pal.builtin:
        raise RequestError("Pick one of your palettes first.")
    fill = args.get("fill") or "#6aa84f"
    if isinstance(fill, dict):
        fill = PhotoFill.from_dict(fill) or "#9e9e9e"
    sid = "ed_" + uuid.uuid4().hex[:10]
    sess = DraftSwatchSession(engine, pid, fill)
    _sessions(engine)[sid] = sess
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_open_palette_icon(engine, screen, args):
    if not allows(screen.mode, EDIT_ICON_PALETTES):
        raise RequestError(blocked_message(screen.mode, EDIT_ICON_PALETTES))
    pid, iid = args.get("paletteId"), args.get("iconId")
    pal = engine.doc.icon_palette(pid)
    if pal is None or pal.icon(iid or "") is None:
        raise RequestError("That icon isn't in its palette.")
    sid = "ed_" + uuid.uuid4().hex[:10]
    sess = PaletteIconSession(engine, pid, iid)
    _sessions(engine)[sid] = sess
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_open_palette_icon_draft(engine, screen, args):
    if not allows(screen.mode, EDIT_ICON_PALETTES):
        raise RequestError(blocked_message(screen.mode, EDIT_ICON_PALETTES))
    pid = args.get("paletteId") or engine.doc.active_icon_palette
    pal = engine.doc.icon_palette(pid)
    if pal is None or pal.builtin:
        raise RequestError("Pick one of your icon palettes first.")
    raw = args.get("draft")
    draft = Icon.from_dict(raw) if isinstance(raw, dict) else None
    if draft is None:
        draft = Icon().placed_copy()
        draft.name = ""
    sid = "ed_" + uuid.uuid4().hex[:10]
    sess = DraftPaletteIconSession(engine, pid, draft)
    _sessions(engine)[sid] = sess
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_state(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not sess.exists():
        return {"sid": sid, "exists": False}
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_select(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id")
    if iid in sess.layer_ids() or iid is None:
        sess.selected = iid
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_scope(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if args.get("scope") in ("hex", "copies", "tags"):
        sess.scope = args["scope"]
    if "tagIds" in args and isinstance(args["tagIds"], list):
        sess.scope_tags = [str(t) for t in args["tagIds"] if str(t) in engine.doc.tags]
        if sess.scope_tags and args.get("autoTagsScope"):
            sess.scope = "tags"
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_set(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id") or sess.selected
    if iid is None:
        return {**sess.state(screen.mode), "sid": sid}
    if not sess.can_edit(screen.mode, iid):
        raise RequestError(sess.refusal(screen.mode, iid))
    props = _clean_props(args.get("props"))
    if iid == PHOTO_ID and "scale" in props:
        props["scale"] = float(props["scale"]) / 100.0 * ICON_BASE
    elif "scale" in props and args.get("percent", True):
        props["scale"] = float(props["scale"]) / 100.0
    if "opacity" in props and args.get("percent", True):
        props["opacity"] = float(props["opacity"]) / 100.0
    if props.get("shape") == "text":
        ic = sess.icon_by_id(iid)
        if ic is not None and not ic.text and "text" not in props:
            props["text"] = "A"
    if "shape" in props and props["shape"] in SHAPE_LABELS:
        ic = sess.icon_by_id(iid)
        if ic is not None and ic.name and ic.name == SHAPE_LABELS.get(ic.shape):
            props["name"] = SHAPE_LABELS[props["shape"]]
        if props["shape"] != IMAGE:
            props.setdefault("picture", None)
            props.setdefault("picture_name", None)
            props.setdefault("picture_transparent", True)
    merge = bool(args.get("merge", True))
    key_name = args.get("propKey") or tuple(sorted(props))
    merge_key = ("icon", iid, key_name, sess.scope) if merge else None
    sess.update(iid, props, sess.scope, sess.scope_tags, merge_key=merge_key)
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_add(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    pid, iid = args.get("paletteId"), args.get("iconId")
    pal = engine.doc.icon_palette(pid)
    icon = next((ic for ic in (pal.icons if pal else ()) if ic.id == iid), None)
    if icon is None:
        raise RequestError("That palette icon is gone.")
    sess.selected = sess.add(icon)
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_duplicate(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id") or sess.selected
    if not iid or iid == PHOTO_ID or iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
        return {**sess.state(screen.mode), "sid": sid}
    if not sess.can_edit(screen.mode, iid):
        raise RequestError(sess.refusal(screen.mode, iid))
    sess.selected = sess.duplicate(iid)
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_delete(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id") or sess.selected
    got = sess._find_inherited(iid)
    if got is not None:
        sess.set_hidden(got[0].id, not got[1])
    elif iid and iid != PHOTO_ID and not iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
        if not sess.can_edit(screen.mode, iid):
            raise RequestError(sess.refusal(screen.mode, iid))
        sess.remove(iid)
        sess.selected = None
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_move(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id") or sess.selected
    if not iid or iid == PHOTO_ID or iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
        return {**sess.state(screen.mode), "sid": sid}
    if not sess.can_edit(screen.mode, iid):
        raise RequestError(sess.refusal(screen.mode, iid))
    sess.move(iid, int(args.get("delta") or 0))
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_save_palette(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id") or sess.selected
    if not iid or iid == PHOTO_ID or iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
        return {**sess.state(screen.mode), "sid": sid}
    if not allows(screen.mode, EDIT_ICON_PALETTES):
        raise RequestError(blocked_message(screen.mode, EDIT_ICON_PALETTES))
    if not sess.can_edit(screen.mode, iid):
        raise RequestError(sess.refusal(screen.mode, iid))
    name = str(args.get("name") or "").strip()
    ic = sess.icon_by_id(iid)
    if ic is not None and ic.picture and engine.files is not None:
        data = engine.files.photo_store.read(ic.picture)
        if data is not None:
            engine.files.photo_store.write(ic.picture, data)
    sess.save_to_palette(iid, name, keep_position=bool(args.get("keepPosition")))
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_unlink(engine, screen, args):
    sid, sess = _require_session(engine, args)
    iid = args.get("id") or sess.selected
    if not iid or iid == PHOTO_ID or iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
        return {**sess.state(screen.mode), "sid": sid}
    if not sess.can_edit(screen.mode, iid):
        raise RequestError(sess.refusal(screen.mode, iid))
    sess.unlink(iid)
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_press(engine, screen, args):
    """Click on canvas: hit-test knob, corner, icon, or base photo, and begin drag if editable."""
    sid, sess = _require_session(engine, args)
    x = float(args.get("x") or 0)
    y = float(args.get("y") or 0)
    cx = cy = sess.canvas_size / 2.0
    r = sess.editor_radius
    grab = 9.0

    cur = sess.icon_by_id(sess.selected) if sess.selected else None
    drag_kind = None
    extra = {}
    if cur is not None:
        kx, ky = _knob_pos(cur, cx, cy, r)
        ox, oy = cx + cur.x * r, cy + cur.y * r
        if math.hypot(x - kx, y - ky) <= grab:
            drag_kind = "rotate"
            extra = {"ox": ox, "oy": oy, "flip_v": cur.flip_v}
        else:
            for bx, by in screen_box(cur, cx, cy, r):
                if math.hypot(x - bx, y - by) <= grab:
                    drag_kind = "scale"
                    extra = {"ox": ox, "oy": oy, "d0": max(1.0, math.hypot(x - ox, y - oy)),
                             "scale0": cur.scale}
                    break

    if drag_kind is None:
        for cand in reversed(sess.icons()):
            if hit_test(cand, cx, cy, r, x, y):
                sess.selected = cand.id
                drag_kind = "move"
                extra = {"x0": x, "y0": y, "ix": cand.x, "iy": cand.y}
                break

    if drag_kind is None and sess.photo()[0] is not None and math.hypot(x - cx, y - cy) <= r:
        sess.selected = PHOTO_ID
        ph_ic = sess.icon_by_id(PHOTO_ID)
        drag_kind = "move"
        extra = {"x0": x, "y0": y, "ix": ph_ic.x, "iy": ph_ic.y}

    if drag_kind is None:
        sess.selected = None
        return {**sess.state(screen.mode), "sid": sid, "drag": None}

    if not sess.can_edit(screen.mode, sess.selected):
        err = sess.refusal(screen.mode, sess.selected)
        return {**sess.state(screen.mode), "sid": sid, "drag": None, "note": err}

    labels = {"move": "Move icon", "scale": "Scale icon", "rotate": "Rotate icon"}
    what = "photo" if sess.selected == PHOTO_ID else "icon"
    sess.begin(labels[drag_kind].replace("icon", what), sess.selected)
    sess._drag_kind = drag_kind
    sess._drag_iid = sess.selected
    # The screen draws the drag by itself (iconeditor.js, dragView) from where the icon
    # starts; the engine hears of it again only at the drop (editor.drag_end).
    held = sess.icon_by_id(sess.selected)
    drag = {"kind": drag_kind, "id": sess.selected, "r": r, **extra,
            "start": {"x": held.x, "y": held.y, "scale": held.scale,
                      "rotation": held.rotation}}
    if held.clip and held.shape not in (PATTERN, IMAGE, "text") and sess.selected != PHOTO_ID:
        # A clipped shape comes cut to the hex at its old place: the drag moves it whole
        # and the screen cuts it where it is.
        whole = held.copy()
        whole.clip = False
        drag["def"] = _def_with_pattern_color(whole, sess.base(), sess.pointy())
    return {**sess.state(screen.mode), "sid": sid, "drag": drag}


def op_drag_end(engine, screen, args):
    """The drop: the drag's last place (`props`: x, y, scale or rotation, as the screen
    worked it out) goes on the icon or photo, and the press's undo step is committed."""
    sid, sess = _require_session(engine, args)
    iid = sess._drag_iid
    if sess._drag_kind is not None:
        given = args.get("props") or {}
        props = {k: float(given[k]) for k in ("x", "y", "scale", "rotation") if k in given}
        if "scale" in props:
            props["scale"] = max(MIN_SCALE, min(MAX_SCALE, props["scale"]))
            if iid == PHOTO_ID:
                props["scale"] *= ICON_BASE
        if "rotation" in props:
            props["rotation"] = props["rotation"] % 360.0
        if props and iid is not None and sess.can_edit(screen.mode, iid):
            sess.update(iid, props, sess.scope, sess.scope_tags)
        sess._drag_kind = None
        sess._drag_iid = None
        sess.commit()
    data = sess.state(screen.mode)
    data["sid"] = sid
    return data


def op_swatch_rename(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, SwatchSession) or not sess.exists():
        return {"sid": sid, "exists": False}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    name = str(args.get("name") or "").strip()
    if isinstance(sess, DraftSwatchSession):
        sess.draft.name = name
    elif name != (sess.swatch.name or ""):
        engine.doc.update_swatch(sess.pid, sess.swatch_id, name=name, label="Rename swatch")
    return {**sess.state(screen.mode), "sid": sid}


def op_swatch_color(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, SwatchSession) or not sess.exists():
        return {"sid": sid, "exists": False}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    color = str(args.get("color") or "").lower().strip()
    if not color:
        return {**sess.state(screen.mode), "sid": sid}
    if isinstance(sess, DraftSwatchSession):
        sess.draft.fill = color
        if sess.selected == PHOTO_ID:
            sess.selected = None
    elif not isinstance(sess.swatch.fill, PhotoFill):
        engine.doc.update_swatch(sess.pid, sess.swatch_id, fill=color, label="Swatch color")
    return {**sess.state(screen.mode), "sid": sid}


def op_swatch_photo(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, DraftSwatchSession):
        return {**sess.state(screen.mode), "sid": sid}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    if not deps.pillow_available():
        return door_pillow.needed(engine)
    path = args.get("path")
    if not path:
        if engine.native is None:
            raise RequestError("A file is needed.")
        path = engine.native.ask_photo_path()
        if not path:
            return None
    try:
        name, data, avg = import_photo(path)
        if engine.files is not None:
            engine.files.photo_store.write(name, data)
    except (OSError, ValueError) as exc:
        return {"tell": {"title": "Photo", "text": f"Could not use this image:\n{exc}"}}
    sess.draft.fill = PhotoFill(name, "crop", avg=avg)
    if not sess.draft.name:
        sess.draft.name = os.path.splitext(os.path.basename(path))[0]
    sess.selected = PHOTO_ID
    return {**sess.state(screen.mode), "sid": sid}


def op_choose_picture(engine, screen, args):
    """Choose a picture file for an icon with shape 'image' (15.14)."""
    sid, sess = _require_session(engine, args)
    if not sess.exists():
        return {"sid": sid, "exists": False}
    iid = args.get("id") or sess.selected
    if not iid or iid == PHOTO_ID or iid.startswith((COLOR_PREFIX, TAG_PREFIX)):
        return {**sess.state(screen.mode), "sid": sid}
    if not sess.can_edit(screen.mode, iid):
        raise RequestError(sess.refusal(screen.mode, iid))
    if not deps.pillow_available():
        return door_pillow.needed(engine)
    path = args.get("path")
    if not path:
        if engine.native is None:
            raise RequestError("A file is needed.")
        path = engine.native.ask_photo_path()
        if not path:
            return None
    try:
        name, data, transparent = import_picture(path)
        if engine.files is not None:
            engine.files.photo_store.write(name, data)
        else:
            engine.doc.assets[MAP_PREFIX + name] = data
    except (OSError, ValueError) as exc:
        return {"tell": {"title": "Image", "text": f"Could not use this image:\n{exc}"}}
    ic = sess.icon_by_id(iid)
    props = {
        "shape": IMAGE,
        "picture": name,
        "picture_name": os.path.basename(path),
        "picture_transparent": transparent,
    }
    if ic is not None and ic.name and (
        ic.name == SHAPE_LABELS.get(ic.shape) or (ic.picture_name and ic.name == ic.picture_name)
    ):
        props["name"] = props["picture_name"]
    sess.update(iid, props, sess.scope, sess.scope_tags, merge_key=None)
    return {**sess.state(screen.mode), "sid": sid}


def op_swatch_tags(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, SwatchSession) or not sess.exists():
        return {"sid": sid, "exists": False}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    tags = [str(t) for t in args.get("tags") or () if str(t) in engine.doc.tags]
    if isinstance(sess, DraftSwatchSession):
        sess.draft.tags = tags
        return {**sess.state(screen.mode), "sid": sid}
    res = door_palettes.set_swatch_tags(
        engine.doc, sess.pid, sess.swatch_id, tags, link=args.get("link"))
    if "ask" in res or "tell" in res:
        return res
    return {**sess.state(screen.mode), "sid": sid}


def op_icon_rename(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, PaletteIconSession) or not sess.exists():
        return {"sid": sid, "exists": False}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    name = str(args.get("name") or "").strip()
    if isinstance(sess, DraftPaletteIconSession):
        sess.draft.name = name
    elif name and sess.icon is not None and name != sess.icon.name:
        engine.doc.update_palette_icon(sess.pid, sess.iid, {"name": name}, label="Rename palette icon")
    return {**sess.state(screen.mode), "sid": sid}


def op_icon_keep(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, PaletteIconSession) or not sess.exists():
        return {"sid": sid, "exists": False}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    keep = bool(args.get("keep"))
    if isinstance(sess, DraftPaletteIconSession):
        if keep:
            sess.draft.extra[KEEP_POSITION] = True
        else:
            sess.draft.extra.pop(KEEP_POSITION, None)
    else:
        engine.doc.update_palette_icon(sess.pid, sess.iid, {KEEP_POSITION: keep}, label="Keep icon position")
    return {**sess.state(screen.mode), "sid": sid}


def op_icon_tags(engine, screen, args):
    sid, sess = _require_session(engine, args)
    if not isinstance(sess, PaletteIconSession) or not sess.exists():
        return {"sid": sid, "exists": False}
    if not sess.can_edit(screen.mode, None):
        raise RequestError(sess.refusal(screen.mode, None))
    tags = [str(t) for t in args.get("tags") or () if str(t) in engine.doc.tags]
    if isinstance(sess, DraftPaletteIconSession):
        if tags:
            sess.draft.extra[ICON_TAGS] = tags
        else:
            sess.draft.extra.pop(ICON_TAGS, None)
        return {**sess.state(screen.mode), "sid": sid}
    res = door_icon_palettes.set_icon_tags_req(
        engine.doc, sess.pid, sess.iid, tags, link=args.get("link"))
    if "ask" in res or "tell" in res:
        return res
    return {**sess.state(screen.mode), "sid": sid}


def op_close(engine, _screen, args):
    sid = args.get("sid")
    sess = _sessions(engine).pop(sid, None)
    if sess is None:
        return {"result": None}
    if sess._drag_kind is not None:
        sess._drag_kind = None
        sess.commit()
    if not sess.finishable:
        engine.doc.seal_history()
    res = sess.finish(bool(args.get("ok")))
    return {"result": res}


OPS = {
    "editor.open_hex": op_open_hex,
    "editor.open_value": op_open_value,
    "editor.open_swatch": op_open_swatch,
    "editor.open_swatch_draft": op_open_swatch_draft,
    "editor.swatch_rename": op_swatch_rename,
    "editor.swatch_color": op_swatch_color,
    "editor.swatch_photo": op_swatch_photo,
    "editor.swatch_tags": op_swatch_tags,
    "editor.choose_picture": op_choose_picture,
    "editor.open_palette_icon": op_open_palette_icon,
    "editor.open_palette_icon_draft": op_open_palette_icon_draft,
    "editor.icon_rename": op_icon_rename,
    "editor.icon_keep": op_icon_keep,
    "editor.icon_tags": op_icon_tags,
    "editor.state": op_state,
    "editor.select": op_select,
    "editor.scope": op_scope,
    "editor.set": op_set,
    "editor.add": op_add,
    "editor.duplicate": op_duplicate,
    "editor.delete": op_delete,
    "editor.move": op_move,
    "editor.save_palette": op_save_palette,
    "editor.unlink": op_unlink,
    "editor.press": op_press,
    "editor.drag_end": op_drag_end,
    "editor.close": op_close,
}
