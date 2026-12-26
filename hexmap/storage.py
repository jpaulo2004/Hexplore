"""Reading and writing map files and the global tag library. No tkinter here.

A .hexmap file is a zip archive holding `map.json` (format version 2) and an
`assets/` folder. Stage 1 writes no assets, but any files found in the archive
are kept and written back, ready for the embedded images of Stages 2 and 3.
Plain .json files from the original app (version 1) can still be opened.
"""

import json
import os
import tempfile
import time
import zipfile

from .icon_palettes import DEFAULT_ICON_PALETTE, MY_ICONS, IconPalette, new_icon_palette_id
from .icons import Icon
from .images import IMAGE_PREFIX, ImageLayer, ImageView
from .palettes import Palette
from .paths import Path, PathStyle
from .route_palettes import RoutePalette, stage9_palette
from .themes import EVERY_BUILTIN_IDS, Theme
from .photos import MAP_PREFIX
from .model import (SCOPE_LIBRARY, SCOPE_MAP, Cell, FieldRule, GridSpec, MapData, Tag,
                    normalize_color, starter_library)
from .rules import Rule, example_rules
from .sheets import SURFACE, Level, LevelView, Scale, default_levels, stage6_scales

MAP_FORMAT = "hexmap"
MAP_VERSION = 2
MAP_ENTRY = "map.json"
ASSETS_PREFIX = "assets/"
KNOWN_MAP_KEYS = ("format", "version", "app", "grid", "tags", "priority", "cells", "palettes",
                  "active_palette", "rules", "placeholder", "movement", "levels", "scales",
                  "base_scale", "icon_palettes", "active_icon_palette", "image_layers", "paths",
                  "path_styles", "route_palettes", "field_rules", "player_view", "player_layer")
APP_NAME = "Hexplore (stage 15)"
RULE_LIBRARY_FORMAT = "hexmap-rule-library"
PALETTE_FORMAT = "hexmap-palette"
PALETTE_LIBRARY_FORMAT = "hexmap-palette-library"
ROUTE_PALETTES_FORMAT = "hexmap-route-palettes"
THEMES_FORMAT = "hexmap-themes"

LIBRARY_FORMAT = "hexmap-tag-library"
LIBRARY_VERSION = 1
ICON_PALETTES_FORMAT = "hexmap-icon-palettes"


class MapFileError(Exception):
    """A map file could not be read or written. The message is meant for the user."""


# ---------------------------------------------------------------------------
# Map files
# ---------------------------------------------------------------------------
def _cells_list(cells):
    return [cells[h].to_dict(h) for h in sorted(cells, key=lambda h: (h[1], h[0]))]


def levels_to_list(doc):
    """The "levels" key: the Level stack, top first, each with its hexes. The Surface's
    hexes stay in the top-level "cells", where versions before Levels find them."""
    out = []
    for lv in doc.levels:
        d = lv.to_dict()
        d.update(doc.view_of(lv.id).to_dict())   # its eye and opacity (7.16)
        if lv.id != SURFACE:
            d["cells"] = _cells_list(doc.layers.get((lv.id, 0), {}))
        # The other Scales' hexes: [{"scale": 1, "cells": [...]}, ...], numbered from
        # the base Scale (larger ones are -1, -2..., 7.20).
        sheets = [{"scale": k, "cells": _cells_list(doc.layers[(lv.id, k)])}
                  for k in range(doc.top_scale, doc.bottom_scale + 1)
                  if k and doc.layers.get((lv.id, k))]
        if sheets:
            d["sheets"] = sheets
        out.append(d)
    return out


def map_to_dict(doc):
    d = {
        "format": MAP_FORMAT,
        "version": MAP_VERSION,
        "app": APP_NAME,
        "grid": doc.grid.to_dict(),
        "tags": [t.to_dict(include_scope=True) for t in doc.map_tags_for_save()],
        "priority": list(doc.priority),
        "palettes": [p.to_dict(include_scope=True) for p in doc.map_palettes_for_save()],
        "active_palette": doc.active_palette,
        "cells": _cells_list(doc.layers.get((SURFACE, 0), {})),
    }
    # Stage 5 keys, written only when used so a plain map stays as Stage 4 wrote it.
    if doc.rules:
        d["rules"] = [r.to_dict() for r in doc.rules]
    if doc.naming is not None:
        d["placeholder"] = dict(doc.naming)
    if doc.movement:
        d["movement"] = dict(doc.movement)
    # Stage 6: written only when the map has more than the Surface, so a one-Level
    # map stays as Stage 5 wrote it.
    others = any(cells for (lid, k), cells in doc.layers.items()
                 if k and doc.has_scale(k))
    views = any(not doc.view_of(lv.id).is_default() for lv in doc.levels)
    if doc.levels != default_levels() or others or views:
        d["levels"] = levels_to_list(doc)
    # A map without "scales" has Stage 6's three, so a map that still has them is
    # written as Stage 6 wrote it; any other (a new map's one Scale, too) is written.
    if doc.scales != stage6_scales() or doc.base:
        d["scales"] = [sc.to_dict() for sc in doc.scales]
    if doc.base:
        d["base_scale"] = doc.base   # the base Scale's place in "scales" (7.20)
    # Stage 8: the icon palettes used with the map (8.09), and the one on show.
    icon_palettes = doc.map_icon_palettes_for_save()
    if icon_palettes:
        d["icon_palettes"] = [p.to_dict(include_scope=True) for p in icon_palettes]
    if doc.active_icon_palette != DEFAULT_ICON_PALETTE:
        d["active_icon_palette"] = doc.active_icon_palette
    # Image layers (8.15), top first, each with its eye and opacity; their pictures go
    # in assets/images/. Older versions keep both as they found them.
    if doc.images:
        d["image_layers"] = [dict(im.to_dict(), **doc.image_view(im.id).to_dict())
                             for im in doc.images]
    # Stage 9: paths, each with its Level and Scale (9.12). Stage 10: copies of the
    # route palettes they use that aren't built in (10.06), and, for Stage 9, copies of
    # the styles they use under its key "path_styles". Older versions keep what they
    # don't know as they found it.
    if doc.paths:
        d["paths"] = [p.to_dict() for p in doc.paths.values()]
    route_palettes = doc.map_route_palettes_for_save()
    if route_palettes:
        d["route_palettes"] = [p.to_dict(include_scope=True) for p in route_palettes]
    styles = doc.map_path_styles_for_save()
    if styles:
        d["path_styles"] = [st.to_dict(include_scope=True) for st in styles]
    # Stage 11: fields given to other hexes too (11.08). Older versions keep them, and
    # the hexes' "rule_fields" and "no_fields", as they found them.
    if doc.field_rules:
        d["field_rules"] = [r.to_dict() for r in doc.field_rules]
    pv = doc.player_view_for_save()
    if pv is not None:
        d["player_view"] = pv
    if not doc.player_layer.is_empty():
        d["player_layer"] = doc.player_layer.to_dict()
    for k, v in doc.extra.items():
        d.setdefault(k, v)
    return d


def dict_to_mapdata(d, assets=None):
    """Build MapData from a version 2 map.json dictionary."""
    if not isinstance(d, dict):
        raise MapFileError("The map data is not a JSON object.")
    try:
        grid = GridSpec.from_dict(d.get("grid") or {})
        tags = [Tag.from_dict(t, default_scope=SCOPE_MAP) for t in d.get("tags") or ()]
        cells = {}
        for raw in d.get("cells") or ():
            h, cell = Cell.from_dict(raw)
            cells[h] = cell
        priority = [str(t) for t in d.get("priority") or ()]
        palettes = [Palette.from_dict(p, scope="map") for p in d.get("palettes") or ()
                    if isinstance(p, dict)]
        icon_palettes = [IconPalette.from_dict(p, scope="map")
                         for p in d.get("icon_palettes") or () if isinstance(p, dict)]
        rules = [Rule.from_dict(r) for r in d.get("rules") or () if isinstance(r, dict)]
        scales = scales_from_list(d.get("scales"))
        base = d.get("base_scale")
        base = max(0, min(len(scales) - 1, base)) if isinstance(base, int) else 0
        levels, layers = levels_from_list(d.get("levels"), len(scales), base)
        views = level_views_from_list(d.get("levels"))
        images, image_views = images_from_list(d.get("image_layers"))
        paths = [p for p in (Path.from_dict(x) for x in d.get("paths") or ()
                             if isinstance(x, dict)) if p is not None]
        path_styles = [PathStyle.from_dict(x, scope="map") for x in d.get("path_styles") or ()
                       if isinstance(x, dict)]
        route_palettes = [RoutePalette.from_dict(x, scope="map")
                          for x in d.get("route_palettes") or () if isinstance(x, dict)]
        field_rules = [r for r in (FieldRule.from_dict(x) for x in d.get("field_rules") or ()
                                   if isinstance(x, dict)) if r is not None]
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise MapFileError(f"The map data is damaged ({exc}).") from exc
    extra = {k: v for k, v in d.items() if k not in KNOWN_MAP_KEYS}
    active = d.get("active_palette")
    active_icons = d.get("active_icon_palette")
    return MapData(grid, cells, tags, priority, extra, assets, palettes,
                   active if isinstance(active, str) else None, rules, d.get("placeholder"),
                   d.get("movement"), levels, layers, scales, views, base, icon_palettes,
                   active_icons if isinstance(active_icons, str) else None, images,
                   image_views, paths, path_styles, route_palettes, field_rules,
                   d.get("player_view"), d.get("player_layer"))


def images_from_list(raw):
    """(image layers, {image id: ImageView}) from the "image_layers" key, top first.
    Repeated ids are dropped."""
    images, views = [], {}
    for item in raw or ():
        if not isinstance(item, dict):
            continue
        im = ImageLayer.from_dict(item)
        if im.id in views:
            continue
        images.append(im)
        views[im.id] = ImageView.from_dict(item)
    return images, views


def scales_from_list(raw):
    """The Scales, top first. A map without the key has the three Stage 6 gave every
    map (new maps start with one, 7.20, and always write the key)."""
    items = [x for x in raw or () if isinstance(x, dict)]
    if not items:
        return stage6_scales()
    return [Scale.from_dict(x, top=(i == 0)) for i, x in enumerate(items)]


def levels_from_list(raw, n_scales=3, base=0):
    """(levels, layers) from the "levels" key. A map without it has just the Surface.
    Repeated ids are dropped, and a list without the Surface gets it at the top.
    Hexes of a Scale the map doesn't have are dropped (Scales are numbered from the
    base, the `base`th of the `n_scales`)."""
    levels, layers = [], {}
    for item in raw or ():
        if not isinstance(item, dict):
            continue
        lv = Level.from_dict(item)
        if any(x.id == lv.id for x in levels):
            continue
        levels.append(lv)
        if lv.id != SURFACE:
            cells = {}
            for c in item.get("cells") or ():
                h, cell = Cell.from_dict(c)
                cells[h] = cell
            layers[(lv.id, 0)] = cells
        for sheet in item.get("sheets") or ():
            k = int(sheet.get("scale") or 0) if isinstance(sheet, dict) else 0
            if k and -base <= k < n_scales - base:
                cells = {}
                for c in sheet.get("cells") or ():
                    h, cell = Cell.from_dict(c)
                    cells[h] = cell
                layers[(lv.id, k)] = cells
    if not any(lv.id == SURFACE for lv in levels):
        levels.insert(0, default_levels()[0])
    return levels, layers


def level_views_from_list(raw):
    """{level id: LevelView} from the "levels" key: each Level's eye and opacity."""
    views = {}
    for item in raw or ():
        if isinstance(item, dict):
            lid = Level.from_dict(item).id
            views.setdefault(lid, LevelView.from_dict(item))
    return views


def import_v1(d):
    """Convert a version 1 map (the original single-file app) to MapData."""
    try:
        grid = GridSpec.from_dict({k: d[k] for k in GridSpec.KNOWN if k in d})
        cells = {}
        for raw in d.get("cells", []):
            color = normalize_color(str(raw.get("color", "")))
            if color:
                cells[(int(raw["q"]), int(raw["r"]))] = Cell(paint=color)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise MapFileError(f"This version 1 map is damaged ({exc}).") from exc
    return MapData(grid, cells, scales=stage6_scales())   # as Stage 6 opened it


def read_map(path):
    """Read a map file. Returns (MapData, notice); notice is None or a message for the user."""
    try:
        if zipfile.is_zipfile(path):
            with zipfile.ZipFile(path) as zf:
                try:
                    raw = zf.read(MAP_ENTRY)
                except KeyError:
                    raise MapFileError("This file has no map.json inside.") from None
                assets = {n: zf.read(n) for n in zf.namelist()
                          if n != MAP_ENTRY and not n.endswith("/")}
            d = json.loads(raw.decode("utf-8"))
        else:
            assets = {}
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
    except MapFileError:
        raise
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        raise MapFileError(f"Could not read this map file:\n{exc}") from exc

    if not isinstance(d, dict):
        raise MapFileError("This is not a map file.")
    version = d.get("version", 1)
    if not isinstance(version, int):
        raise MapFileError("This map file has an unreadable version number.")
    if version <= 1:
        return import_v1(d), None
    notice = None
    if version > MAP_VERSION:
        notice = ("This map was made with a newer version of the app. Features this version "
                  "doesn't know about are kept, but not shown.")
    return dict_to_mapdata(d, assets), notice


def _atomic_write(path, write_fn):
    """Write via a temporary file in the same folder, then swap it into place, so a
    failed save never leaves a half-written map behind."""
    folder = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(prefix=".hexmap-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "wb") as f:
            write_fn(f)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def map_json_bytes(doc):
    return json.dumps(map_to_dict(doc), indent=1, ensure_ascii=False).encode("utf-8")


def map_assets(doc, read_photo=None):
    """The files to put in the map's assets folder: every photo and picture of an
    image layer the map uses, plus any files from a newer version. Photos and pictures
    the map no longer uses are left out. Returns (assets, names of photos that couldn't
    be found)."""
    out = {k: v for k, v in doc.assets.items()
           if not k.startswith(MAP_PREFIX) and not k.startswith(IMAGE_PREFIX)}
    for name in sorted(doc.image_refs()):
        data = doc.image_data.get(name)
        if data is not None:
            out[IMAGE_PREFIX + name] = data
    missing = []
    for name in sorted(doc.photo_refs()):
        data = doc.assets.get(MAP_PREFIX + name)
        if data is None and read_photo is not None:
            data = read_photo(name)
        if data is None:
            missing.append(name)
        else:
            out[MAP_PREFIX + name] = data
    return out, missing


def write_map(path, doc, read_photo=None):
    """Save the map. `read_photo(name)` supplies bytes for photos that aren't in the
    map yet (from the global photo folder). Returns the names of missing photos."""
    data = map_json_bytes(doc)
    assets, missing = map_assets(doc, read_photo)

    def write(f):
        with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(MAP_ENTRY, data)
            zf.writestr(zipfile.ZipInfo(ASSETS_PREFIX), b"")
            for name in sorted(assets):
                # PNG and JPEG data is already compressed.
                kind = (zipfile.ZIP_STORED if name.startswith((MAP_PREFIX, IMAGE_PREFIX))
                        else zipfile.ZIP_DEFLATED)
                zf.writestr(name, assets[name], compress_type=kind)

    try:
        _atomic_write(path, write)
    except OSError as exc:
        raise MapFileError(f"Could not save the map:\n{exc}") from exc
    doc.assets = assets
    return missing


# ---------------------------------------------------------------------------
# Global tag library
# ---------------------------------------------------------------------------
class LibraryFile:
    """The global tag library, stored as user_data/tag_library.json."""

    KNOWN = ("format", "version", "tags")

    def __init__(self, path):
        self.path = path
        self.extra = {}

    def load(self):
        """Return (tags, notice). Creates the file with starter tags on first run.

        A damaged file is renamed rather than overwritten, and the starter tags
        are used instead; `notice` then explains what happened.
        """
        if not os.path.exists(self.path):
            tags = starter_library()
            self.save(tags)
            return tags, None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            tags = [Tag.from_dict(t, default_scope=SCOPE_LIBRARY) for t in d["tags"]]
            for t in tags:
                t.scope = SCOPE_LIBRARY
            self.extra = {k: v for k, v in d.items() if k not in self.KNOWN}
            return tags, None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            where = _set_aside(self.path)
            tags = starter_library()
            self.save(tags)
            return tags, (f"The tag library could not be read ({exc}). {where}\n\n"
                          "The starter tags are being used instead.")

    def save(self, tags):
        d = {"format": LIBRARY_FORMAT, "version": LIBRARY_VERSION,
             "tags": [t.to_dict() for t in tags]}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        data = json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        _atomic_write(self.path, lambda f: f.write(data))


def _set_aside(path):
    """Rename a damaged file instead of overwriting it. Returns a sentence for the user."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    broken = f"{os.path.splitext(path)[0]}.damaged-{stamp}.json"
    try:
        os.replace(path, broken)
        return f"It was renamed to:\n{broken}"
    except OSError:
        return "It could not be renamed, so it was left as it is."


class IconPaletteFile:
    """Your own icon palettes (8.09), stored as user_data/icon_palettes.json. (The
    built-in ones ship with the app and are not stored.)

    Before Stage 8 your icons were presets in user_data/icon_library.json. The first
    time there is no icon palette file, those presets become one palette, "My icons",
    with the same ids, so icons stamped from them stay linked. The old file is left as
    it was, for older versions."""

    KNOWN = ("format", "version", "palettes")

    def __init__(self, path, old_presets_path=None):
        self.path = path
        self.old_presets_path = old_presets_path
        self.extra = {}

    def load(self):
        """Return (palettes, notice, write_back): write_back says the file should be
        written now (the presets just moved in, or an icon was given an id)."""
        if not os.path.exists(self.path):
            return self._from_presets()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            palettes = [IconPalette.from_dict(p) for p in d["palettes"] if isinstance(p, dict)]
            self.extra = {k: v for k, v in d.items() if k not in self.KNOWN}
            return palettes, None, any(p.given_ids for p in palettes)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [], (f"Your icon palettes could not be read ({exc}). "
                        f"{_set_aside(self.path)}"), False

    def _from_presets(self):
        path = self.old_presets_path
        if not path or not os.path.exists(path):
            return [], None, False
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            presets = [Icon.from_dict(p) for p in d["presets"] if isinstance(p, dict)]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [], f"Your old icon presets could not be read ({exc}).", False
        if not presets:
            return [], None, False
        for p in presets:
            p.link = None
        return [IconPalette(new_icon_palette_id(), MY_ICONS, presets)], None, True

    def save(self, palettes):
        d = {"format": ICON_PALETTES_FORMAT, "version": 1,
             "palettes": [p.to_dict() for p in palettes]}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        data = json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        _atomic_write(self.path, lambda f: f.write(data))


class PaletteLibraryFile:
    """Your own palettes, stored as user_data/palettes.json (photos in user_data/photos)."""

    KNOWN = ("format", "version", "palettes")

    def __init__(self, path):
        self.path = path
        self.extra = {}

    def load(self):
        """Return (palettes, notice)."""
        if not os.path.exists(self.path):
            return [], None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            palettes = [Palette.from_dict(p) for p in d["palettes"] if isinstance(p, dict)]
            self.extra = {k: v for k, v in d.items() if k not in self.KNOWN}
            return palettes, None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [], (f"Your palettes could not be read ({exc}). {_set_aside(self.path)}")

    def save(self, palettes):
        d = {"format": PALETTE_LIBRARY_FORMAT, "version": 1,
             "palettes": [p.to_dict() for p in palettes]}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        data = json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        _atomic_write(self.path, lambda f: f.write(data))


class RoutePaletteFile:
    """Your own route palettes (10.06), stored as user_data/route_palettes.json. (The
    built-in ones ship with the app and are not stored.)

    Stage 9 kept your route styles, without palettes, in user_data/path_styles.json. The
    first time there is no route palette file, those styles become one palette, "My
    Routes", with the same ids, so routes drawn with them keep their looks. The old
    file is left as it was, for older versions."""

    KNOWN = ("format", "version", "palettes")

    def __init__(self, path, stage9_path=None):
        self.path = path
        self.stage9_path = stage9_path
        self.extra = {}

    def load(self):
        """Return (palettes, notice, write_back): write_back says the file should be
        written now (Stage 9's styles just moved in)."""
        if not os.path.exists(self.path):
            return self._from_stage9()
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            palettes = [RoutePalette.from_dict(p) for p in d["palettes"] if isinstance(p, dict)]
            self.extra = {k: v for k, v in d.items() if k not in self.KNOWN}
            return palettes, None, False
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [], (f"Your route palettes could not be read ({exc}). "
                        f"{_set_aside(self.path)}"), False

    def _from_stage9(self):
        path = self.stage9_path
        if not path or not os.path.exists(path):
            return [], None, False
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            styles = [PathStyle.from_dict(s) for s in d["styles"] if isinstance(s, dict)]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [], f"Your Stage 9 route styles could not be read ({exc}).", False
        pal = stage9_palette(styles)
        return ([pal], None, True) if pal is not None else ([], None, False)

    def save(self, palettes):
        d = {"format": ROUTE_PALETTES_FORMAT, "version": 1,
             "palettes": [p.to_dict() for p in palettes]}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        data = json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        _atomic_write(self.path, lambda f: f.write(data))


class ThemeFile:
    """Your own themes (10.15), stored as user_data/themes.json: each one's id, name and
    the colors it gives (the rest are worked out, themes.work_out). The built-in themes
    ship with the app and are not stored. Themes are settings: no undo steps."""

    KNOWN = ("format", "version", "themes")

    def __init__(self, path):
        self.path = path
        self.extra = {}

    def load(self):
        """Return (themes, notice). A theme without an id, or with a built-in's or an
        earlier one's id, is left out."""
        if not os.path.exists(self.path):
            return [], None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            themes, seen = [], set(EVERY_BUILTIN_IDS)
            for item in d["themes"]:
                t = Theme.from_dict(item)
                if t is not None and t.id not in seen:
                    seen.add(t.id)
                    themes.append(t)
            self.extra = {k: v for k, v in d.items() if k not in self.KNOWN}
            return themes, None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            return [], f"Your themes could not be read ({exc}). {_set_aside(self.path)}"

    def save(self, themes):
        d = {"format": THEMES_FORMAT, "version": 1, "themes": [t.to_dict() for t in themes]}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        data = json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        _atomic_write(self.path, lambda f: f.write(data))


def export_palette(path, palette, read_photo):
    """Write a .hexpalette file: a zip with palette.json and the photos it uses."""
    data = json.dumps({"format": PALETTE_FORMAT, "version": 1, "palette": palette.to_dict()},
                      indent=1, ensure_ascii=False).encode("utf-8")

    def write(f):
        with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("palette.json", data)
            for name in sorted(set(palette.photos())):
                photo = read_photo(name)
                if photo is not None:
                    zf.writestr("photos/" + name, photo, compress_type=zipfile.ZIP_STORED)

    try:
        _atomic_write(path, write)
    except OSError as exc:
        raise MapFileError(f"Could not export the palette:\n{exc}") from exc


def import_palette(path):
    """Read a .hexpalette file. Returns (Palette, {photo name: bytes})."""
    try:
        with zipfile.ZipFile(path) as zf:
            d = json.loads(zf.read("palette.json").decode("utf-8"))
            photos = {n[len("photos/"):]: zf.read(n) for n in zf.namelist()
                      if n.startswith("photos/") and not n.endswith("/")}
        if d.get("format") != PALETTE_FORMAT:
            raise ValueError("not a palette file")
        return Palette.from_dict(d["palette"]), photos
    except (OSError, ValueError, KeyError, TypeError, AttributeError, zipfile.BadZipFile) as exc:
        raise MapFileError(f"Could not read this palette file:\n{exc}") from exc


# ---------------------------------------------------------------------------
# Global rule library
# ---------------------------------------------------------------------------
class RuleLibraryFile:
    """Auto-tag rules you can add to any map, stored as user_data/rules.json. It starts
    with the example rules (switched off)."""

    KNOWN = ("format", "version", "rules")

    def __init__(self, path):
        self.path = path
        self.extra = {}

    def load(self):
        """Return (rules, notice)."""
        if not os.path.exists(self.path):
            rules = example_rules()
            try:
                self.save(rules)
            except OSError:
                pass
            return rules, None
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                d = json.load(f)
            rules = [Rule.from_dict(r) for r in d["rules"] if isinstance(r, dict)]
            self.extra = {k: v for k, v in d.items() if k not in self.KNOWN}
            return rules, None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            where = _set_aside(self.path)
            return example_rules(), (f"The rule library could not be read ({exc}). {where}")

    def save(self, rules):
        d = {"format": RULE_LIBRARY_FORMAT, "version": 1, "rules": [r.to_dict() for r in rules]}
        for k, v in self.extra.items():
            d.setdefault(k, v)
        data = json.dumps(d, indent=1, ensure_ascii=False).encode("utf-8")
        os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        _atomic_write(self.path, lambda f: f.write(data))
