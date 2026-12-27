"""What a person may see: decided here, in one place (12.01, 16.01). No tkinter here.

Every snapshot and change the engine sends a screen is built through the Sight of that
screen's person, so players are never sent what they may not see, and hidden things are
rebuilt from what they may see rather than deleted after the fact.
"""

from .icons import IMAGE
from .naming import HEX
from .photos import PhotoFill
from .route_joints import style_lookup, topology
from .rules import RuleEngine
from .sheets import sheet_key

DM = "dm"
PLAYER = "player"

HIDE_KINDS = ("routes", "icons", "portals", "image_layers")
HOVER_SECTIONS = ("name", "terrain", "tags", "fields", "notes", "routes", "portals")
DEFAULT_HOVER = ("name",)


class Person:
    """Someone with a screen: an id, the name others see, and a role (DM or player)."""

    def __init__(self, id, name, role=DM):
        self.id = id
        self.name = name
        self.role = role if role in (DM, PLAYER) else PLAYER

    def __repr__(self):
        return f"Person({self.id!r}, role={self.role!r})"


THE_DM = Person(DM, "DM", DM)
THE_PLAYERS = Person("players", "Players", PLAYER)


class Sight:
    """What one person may see. Builders of looks, routes, hover and snapshots ask it
    before putting anything in a message."""

    def __init__(self, person, doc=None):
        self.person = person
        self.doc = doc

    @property
    def everything(self):
        """True when nothing is held back (the DM)."""
        return self.person.role == DM

    def _doc(self, doc=None):
        return doc if doc is not None else self.doc

    def hides_kind(self, kind, doc=None):
        """Whether all items of `kind` ("routes", "icons", "portals", "image_layers")
        are hidden from this person."""
        if self.everything:
            return False
        d = self._doc(doc)
        return bool(d is not None and kind in d.player_view["hide"])

    def level(self, lid, doc=None):
        """Whether Level `lid` is open to this person."""
        if self.everything:
            return True
        d = self._doc(doc)
        return bool(d is not None and lid in d.player_view["levels"])

    def scale(self, k, doc=None):
        """Whether Scale `k` is open to this person."""
        if self.everything:
            return True
        d = self._doc(doc)
        return bool(d is not None and k in d.player_view["scales"])

    def sheet_allowed(self, key, doc=None):
        """Whether sheet `key` ((level, scale) or (level, scale, focus)) may be viewed."""
        if self.everything:
            return True
        d = self._doc(doc)
        if d is None:
            return False
        lid, k = key[0], key[1]
        focus = key[2] if len(key) > 2 else None
        if not (self.level(lid, d) and self.scale(k, d)):
            return False
        if d.level(lid) is None or not d.has_scale(k):
            return False
        return k <= 0 or (focus is not None and d.hex_exists(k - 1, focus))

    def hex(self, sheet_key_val, h, doc=None):
        """Whether hex h of the sheet `sheet_key_val` may be shown."""
        if self.everything:
            return True
        return self.sheet_allowed(sheet_key_val, doc)

    def icon(self, icon, doc=None):
        """Whether placed icon `icon` may be shown."""
        if self.everything:
            return True
        if self.hides_kind("icons", doc):
            return False
        return not getattr(icon, "hidden", False)

    def route(self, path, doc=None):
        """Whether route `path` may be shown."""
        if self.everything:
            return True
        if self.hides_kind("routes", doc):
            return False
        return not getattr(path, "hidden", False)

    def portal(self, link, doc=None):
        """Whether portal `link` may be shown (not hidden by kind or item, and its far
        end is on an opened Level and Scale)."""
        if self.everything:
            return True
        if self.hides_kind("portals", doc) or getattr(link, "hidden", False):
            return False
        d = self._doc(doc)
        if d is not None:
            lid, sc = link.end[0]
            if not (self.level(lid, d) and self.scale(sc, d)):
                return False
        return True

    def image(self, im, doc=None):
        """Whether image layer `im` may be shown."""
        if self.everything:
            return True
        if self.hides_kind("image_layers", doc):
            return False
        # "Show Images on Other Scales" brings a picture from another Scale here: never
        # one from a Scale this person can't open.
        d = self._doc(doc)
        return d is None or self.scale(d.image_home(im), d)

    def token(self, tok, doc=None):
        """Whether token `tok` may be shown."""
        if self.everything:
            return True
        if getattr(tok, "hidden", False):
            return False
        d = self._doc(doc)
        if d is not None:
            return self.level(tok.level, d) and self.scale(tok.scale, d)
        return True

    def hover_section(self, name, doc=None):
        """Whether hover section `name` is shown to this person."""
        if self.everything:
            return True
        d = self._doc(doc)
        if d is None:
            return name in DEFAULT_HOVER
        return name in d.player_view["hover"]

    def hover_sections(self, doc=None):
        """Set of hover section names allowed for this person."""
        if self.everything:
            return set(HOVER_SECTIONS)
        d = self._doc(doc)
        if d is None:
            return set(DEFAULT_HOVER)
        return set(d.player_view["hover"])


def sight_for(person, doc=None):
    return Sight(person, doc)


def _sight_cache_key(doc, sight):
    pv = doc.player_view
    return ("vdoc", doc.sheet.key,
            "routes" in pv["hide"], "icons" in pv["hide"], "portals" in pv["hide"],
            tuple(pv["levels"]), tuple(pv["scales"]))


def visible_doc(doc, sight):
    """A Document-compatible view of the active sheet rebuilt from what `sight` may see.

    Returns `doc` directly for the DM so the DM pays zero overhead. For players, caches
    the view on `doc._vis_cache` until the map or player view settings change.
    """
    if sight.everything:
        return doc
    key = _sight_cache_key(doc, sight)
    got = doc._vis_cache.get(key)
    if got is None:
        got = doc._vis_cache[key] = VisibleDoc(doc, sight)
    return got


class VisibleDoc:
    """Rebuilt sheet view for a player's `Sight`.

    Filters icons, routes and portals, and recomputes every derived value (tags, fills,
    tag icons/patterns, elevation, obstruction, fields, auto-tags and placeholder names)
    from only what the player may see.
    """

    def __init__(self, doc, sight):
        self.doc = doc
        self.sight = sight
        self._sheet_key = doc.sheet.key
        self._path_index = {}
        self._end_index = {}
        self._joints = {}
        self._joint_px = {}
        self._fill_cache = {}
        self._icon_cache = {}
        self._names = {}
        self._hide_icons = sight.hides_kind("icons", doc)
        self._hide_routes = sight.hides_kind("routes", doc)
        self._has_hidden_sources = self._detect_hidden_tag_sources()
        has_rules = any(r.enabled and r.add in doc.tags for r in doc.rules)
        if self._has_hidden_sources and has_rules:
            self.auto = {}
            RuleEngine(self).refresh(force=True)
        else:
            self.auto = doc.auto

    def __getattr__(self, name):
        return getattr(self.doc, name)

    def _detect_hidden_tag_sources(self):
        # Every hex is looked at after each change, so the test is Sight.icon's, written out:
        # asking it hex by hex was a quarter of a stroke's time at 10,000 hexes.
        doc, sight, every = self.doc, self.sight, self._hide_icons
        for cell in doc.cells.values():
            if cell.icons:
                for ic in cell.icons:
                    if (every or ic.hidden) and doc.palette_icon_tags(ic.link):
                        return True
        for p in doc.sheet_paths():
            if not sight.route(p, doc) and doc.path_style_tags(p.style):
                return True
        return False

    # ------------------------------------------------------------ routes & portals
    def sheet_paths(self, layer=None):
        doc, sight = self.doc, self.sight
        return [p for p in doc.sheet_paths(layer) if sight.route(p, doc)]

    def _paths_here(self):
        layer = self.doc.sheet.layer
        index = self._path_index.get(layer)
        if index is None:
            index = self._path_index[layer] = {}
            for p in self.sheet_paths(layer):
                for h in p.touched():
                    index.setdefault(h, []).append(p.id)
        return index

    def paths_at(self, h):
        return [self.doc.paths[pid] for pid in self._paths_here().get(h, ())]

    def hex_routes(self, h):
        from .paths import BETWEEN, THROUGH, hex_corners
        here = self.paths_at(h)
        crossing = [p for p in here if p.kind == THROUGH]
        bordering = [p for p in here if p.kind == BETWEEN]
        layer = self.doc.sheet.layer
        ends = self._end_index.get(layer)
        if ends is None:
            ends = self._end_index[layer] = {}
            for p in self.sheet_paths(layer):
                if p.kind == BETWEEN:
                    for c in set(p.ends()):
                        ends.setdefault(c, []).append(p.id)
        seen = {p.id for p in here}
        corner = []
        for c in hex_corners(h):
            for pid in ends.get(c, ()):
                if pid not in seen:
                    seen.add(pid)
                    corner.append(self.doc.paths[pid])
        if len(corner) > 1:
            order = {p.id: i for i, p in enumerate(self.sheet_paths(layer))}
            corner.sort(key=lambda p: order[p.id])
        return crossing, bordering, corner

    def path_tags(self, h):
        pids = self._paths_here().get(h)
        if not pids:
            return ()
        doc = self.doc
        cell = doc.cells.get(h)
        block = cell.block if cell is not None else ()
        out = []
        for pid in pids:
            for t in doc.path_style_tags(doc.paths[pid].style):
                if t not in out and t not in block:
                    out.append(t)
        return tuple(out)

    def path_tag_sources(self, h, tid):
        doc = self.doc
        return [p for p in self.paths_at(h) if tid in doc.path_style_tags(p.style)]

    def route_topology(self, pointy, layer=None, split_hidden=False):
        doc = self.doc
        layer = layer or doc.sheet.layer
        paths = self.sheet_paths(layer)
        styles = {p.style for p in paths}
        looks = tuple(sorted((sid,) + ((st.width, st.shape, st.line, st.color, st.border,
                                        st.border_color) if st is not None else ())
                             for sid in styles for st in (doc.path_style(sid),)))
        key = (pointy, doc._paths_rev, looks, bool(split_hidden))
        got = self._joints.get(layer)
        if got is None or got[0] != key:
            got = self._joints[layer] = (
                key, topology(paths, style_lookup(doc), pointy,
                              self._joint_px.setdefault(layer, {}),
                              split_hidden=bool(split_hidden)))
        return got[1]

    def links(self, h):
        doc, sight = self.doc, self.sight
        return [link for link in doc.links(h) if sight.portal(link, doc)]

    def token(self, tid):
        t = self.doc.token(tid)
        return t if (t is not None and self.sight.token(t, self.doc)) else None

    def tokens_on_sheet(self, layer=None):
        doc, sight = self.doc, self.sight
        return [t for t in doc.tokens_on_sheet(layer) if sight.token(t, doc)]

    def tokens_at(self, h, layer=None):
        doc, sight = self.doc, self.sight
        return [t for t in doc.tokens_at(h, layer) if sight.token(t, doc)]

    # ------------------------------------------------------------ icons & tags
    def icon_tags(self, h):
        if self._hide_icons:
            return ()
        doc, sight = self.doc, self.sight
        cell = doc.cells.get(h)
        if cell is None or not cell.icons:
            return ()
        block = cell.block
        out = []
        for icon in cell.icons:
            if not sight.icon(icon, doc):
                continue
            for t in doc.palette_icon_tags(icon.link):
                if t not in out and t not in block:
                    out.append(t)
        return tuple(out)

    def icon_tag_sources(self, h, tid):
        if self._hide_icons:
            return []
        doc, sight = self.doc, self.sight
        cell = doc.cells.get(h)
        out = []
        for icon in cell.icons if cell is not None else ():
            if sight.icon(icon, doc) and tid in doc.palette_icon_tags(icon.link):
                out.append(doc.palette_icon(icon.link))
        return out

    def all_tags(self, h):
        if not self._has_hidden_sources:
            return self.doc.all_tags(h)
        doc = self.doc
        cell = doc.cells.get(h)
        auto = self.auto.get(h, ())
        hand = doc.hand_tags(h)
        color = doc.color_tags(h)
        icon = self.icon_tags(h)
        path = self.path_tags(h)
        keep = cell.keep if cell is not None else ()
        if not hand and not keep and not color and not icon and not path:
            return auto
        if not auto and not keep and not color and not icon and not path:
            return hand
        out = list(hand)
        out += [t for t in color if t not in out]
        out += [t for t in icon if t not in out]
        out += [t for t in path if t not in out]
        out += [t for t in keep if t not in out]
        out += [t for t in auto if t not in out]
        return out

    def effective_tags(self, cell, h=None):
        doc = self.doc
        out = set()
        for tid in (self.all_tags(h) if h is not None else cell.tags):
            if tid in doc.tags:
                out.update(doc.lineage(tid))
        return out

    def tag_state(self, h, tid):
        if not self._has_hidden_sources:
            return self.doc.tag_state(h, tid)
        doc = self.doc
        cell = doc.cells.get(h)
        if cell is not None and tid in cell.tags:
            return "hand"
        if cell is not None and tid in cell.keep:
            return "kept"
        if doc.has_above() and tid in doc.hand_tags(h):
            return "inherited"
        if tid in doc.color_tags(h):
            return "color"
        if tid in self.icon_tags(h):
            return "icon"
        if tid in self.path_tags(h):
            return "path"
        if tid in self.auto.get(h, ()):
            return "auto"
        if cell is not None and tid in cell.block:
            return "blocked"
        return None

    # ------------------------------------------------------------ derived visuals & names
    def fill_info(self, h):
        if not self._has_hidden_sources:
            return self.doc.fill_info(h)
        got = self._fill_cache.get(h)
        if got is None:
            doc = self.doc
            cell = doc.cells.get(h)
            got = (None, None)
            paint, src = doc.own_paint(h)
            if paint is not None:
                got = (paint, src)
            elif cell is not None or h in self.auto or doc.has_above():
                best = None
                for tid in self.all_tags(h):
                    if tid not in doc.tags:
                        continue
                    src = doc.fill_source(tid)
                    if src is not None:
                        rank = doc.priority_rank(src[0])
                        if best is None or rank < best[0]:
                            best = (rank, src)
                if best is not None:
                    got = (best[1][1], best[1][0])
            self._fill_cache[h] = got
        return got

    def effective_fill(self, h):
        return self.fill_info(h)[0]

    def _tag_icons(self, h):
        if not self._has_hidden_sources:
            return self.doc._tag_icons(h)
        got = self._icon_cache.get(h)
        if got is None:
            doc = self.doc
            best = [None, None]
            if h in doc.cells or h in self.auto or doc.has_above():
                for tid in self.all_tags(h):
                    if tid not in doc.tags:
                        continue
                    for kind in (0, 1):
                        src = doc.icon_source(tid, bool(kind))
                        if src is not None:
                            rank = doc.priority_rank(src[0])
                            if best[kind] is None or rank < best[kind][0]:
                                best[kind] = (rank, src)
            got = tuple((b[1][1], b[1][0]) if b is not None else (None, None) for b in best)
            self._icon_cache[h] = got
        return got

    def tag_icon_info(self, h):
        return self._tag_icons(h)[0]

    def tag_pattern_info(self, h):
        return self._tag_icons(h)[1]

    def inherited_icons(self, h):
        doc = self.doc
        pattern, ptag = self.tag_pattern_info(h)
        out = [(pattern, "tag", ptag)] if pattern is not None else []
        out += [(i, "color", None) for i in doc.color_icons(h)]
        tag_icon, tag = self.tag_icon_info(h)
        if tag_icon is not None:
            out.append((tag_icon, "tag", tag))
        return out

    def shown_icons(self, h):
        if self._hide_icons:
            return []
        doc, sight = self.doc, self.sight
        cell = doc.cells.get(h)
        hidden = cell.hidden_icons if cell is not None else ()
        out = [(i, src) for i, src, _t in self.inherited_icons(h) if i.id not in hidden]
        if cell is not None:
            out += [(i, "own") for i in cell.icons if sight.icon(i, doc)]
        return out

    # ------------------------------------------------------------ elevation, fields, names
    def tags_elevation(self, h):
        if not self._has_hidden_sources:
            return self.doc.tags_elevation(h)
        doc = self.doc
        best, src = None, None
        for t in self.all_tags(h):
            e = doc.tag_elevation(t) if t in doc.tags else None
            if e is not None and (best is None or e > best):
                best, src = e, t
        return best, src

    def tags_obstructed(self, h):
        if not self._has_hidden_sources:
            return self.doc.tags_obstructed(h)
        doc = self.doc
        got = (None, None)
        for t in self.all_tags(h):
            o = doc.tag_obstructed(t) if t in doc.tags else None
            if o:
                return True, t
            if o is not None and got[0] is None:
                got = (False, t)
        return got

    def elevation(self, h):
        if not self._has_hidden_sources:
            return self.doc.elevation(h)
        own = self.doc.own_value(h, "f_elevation")
        return own if own is not None else self.tags_elevation(h)[0]

    def obstructed(self, h):
        if not self._has_hidden_sources:
            return self.doc.obstructed(h)
        own = self.doc.own_value(h, "f_obstructed")
        return own if own is not None else self.tags_obstructed(h)[0]

    def standard_fields(self, h):
        if not self._has_hidden_sources:
            return self.doc.standard_fields(h)
        from .model import STANDARD_FIELDS
        tags = (self.tags_elevation(h)[0], self.tags_obstructed(h)[0])
        owns = (self.doc.own_value(h, "f_elevation"), self.doc.own_value(h, "f_obstructed"))
        if all(v is None for v in tags + owns):
            return []
        return [(f, own if own is not None else t, own is not None)
                for f, t, own in zip(STANDARD_FIELDS, tags, owns)]

    def rule_reaches(self, rule, h):
        if not self._has_hidden_sources:
            return self.doc.rule_reaches(rule, h)
        from .model import FIELD_ALL
        doc = self.doc
        if rule.level is not None and rule.level != doc.sheet.level:
            return False
        if rule.reach == FIELD_ALL:
            return doc._painted(h)
        group = doc.rule_group(rule)
        return bool(group) and any(t in group for t in self.all_tags(h))

    def cell_fields(self, cell, h=None):
        if not self._has_hidden_sources:
            return self.doc.cell_fields(cell, h)
        doc = self.doc
        out, seen = [], set()
        for tid in (self.all_tags(h) if h is not None else cell.tags):
            if tid not in doc.tags:
                continue
            for f, owner in doc.tag_fields(tid):
                if f.id not in seen:
                    seen.add(f.id)
                    out.append((f, owner))
        for f in cell.local_fields:
            if f.id not in seen:
                seen.add(f.id)
                out.append((f, None))
        for rule in doc.field_rules:
            if rule.id in seen:
                continue
            if rule.id in cell.rule_fields or (h is not None and rule.id not in cell.no_fields
                                               and self.rule_reaches(rule, h)):
                seen.add(rule.id)
                out.append((rule.field, rule))
        return out

    def hex_fields(self, h):
        if not self._has_hidden_sources:
            return self.doc.hex_fields(h)
        from .model import Cell
        cell = self.doc.cells.get(h)
        return self.cell_fields(cell if cell is not None else Cell(), h)

    def category_branch(self, h, cat, tags=None):
        doc = self.doc
        have = self.all_tags(h) if tags is None else tags
        found = [t for t in have if t in doc.tags and doc.lineage(t)[-1] == cat]
        if len(found) > 1:
            covered = set()
            for t in found:
                covered.update(doc.lineage(t)[1:])
            found = [t for t in found if t not in covered] or found
            return min(found, key=lambda t: (doc.priority_rank(t), doc._tree_rank(t)))
        return found[0] if found else None

    def resolve_template(self, tpl, h, categories=None, tags=None):
        if tpl.empty:
            return HEX, False
        doc = self.doc
        categories = {} if categories is None else categories
        branches = {}

        def pick(category, depth):
            key = category.casefold()
            if key not in categories:
                categories[key] = doc.find_category(category)
            cat = categories[key]
            if cat is None:
                return None
            if cat not in branches:
                branches[cat] = self.category_branch(h, cat, tags)
            tid = branches[cat]
            if tid is None:
                return None
            chain = doc.lineage(tid)[::-1]
            return doc.tags[chain[depth - 1]].name if depth <= len(chain) else None
        return tpl.resolve(pick, (lambda: doc.swatch_name(h)) if tags is None else None)

    def placeholder(self, h):
        if not self._has_hidden_sources:
            return self.doc.placeholder(h)
        got = self._names.get(h)
        if got is None:
            got = self._names[h] = self.resolve_template(self.doc.template(), h,
                                                         self.doc._categories)
        return got

    def hex_title(self, h):
        if not self._has_hidden_sources:
            return self.doc.hex_title(h)
        cell = self.doc.cells.get(h)
        if cell is not None and cell.name:
            return cell.name, True
        return self.placeholder(h)[0], False


def allowed_pictures(doc, sight):
    """Names of every picture (photo fill, image layer, icon picture) that `sight` may
    fetch, or None when everything is allowed (the DM)."""
    if sight.everything:
        return None
    pv = doc.player_view
    cache_key = ("pics", bool(doc.images_other_scales),
                 "icons" in pv["hide"], "routes" in pv["hide"], "image_layers" in pv["hide"],
                 tuple(pv["levels"]), tuple(pv["scales"]))
    got = doc._vis_cache.get(cache_key)
    if got is not None:
        return got
    names = set()
    open_scales = [k for k in pv["scales"] if doc.has_scale(k)]
    for im in doc.images:
        if sight.image(im, doc):
            names.add(im.asset.rsplit("/", 1)[-1])
    hide_icons = sight.hides_kind("icons", doc)
    has_rules = any(r.enabled and r.add in doc.tags for r in doc.rules)
    for lid in pv["levels"]:
        if doc.level(lid) is None:
            continue
        for sc in open_scales:
            if sc <= 0:
                with doc.on_sheet(sheet_key(lid, sc, None)):
                    vdoc = visible_doc(doc, sight)
                    if vdoc.has_above() or has_rules:
                        hexes = vdoc.view_order
                    else:
                        hexes = set(vdoc.cells) | set(vdoc._paths_here())
                    for h in hexes:
                        fill = vdoc.effective_fill(h)
                        if isinstance(fill, PhotoFill):
                            names.add(fill.asset)
                        if not hide_icons:
                            for ic, _src in vdoc.shown_icons(h):
                                if ic.shape == IMAGE and ic.picture:
                                    names.add(ic.picture)
            else:
                # Below the base Scale, hexes inherit paint and hand tags from Scales above.
                for k in range(doc.top_scale, sc + 1):
                    for cell in doc.layers.get((lid, k), {}).values():
                        if isinstance(cell.paint, PhotoFill):
                            names.add(cell.paint.asset)
                if not hide_icons:
                    for cell in doc.layers.get((lid, sc), {}).values():
                        for ic in cell.icons:
                            if sight.icon(ic, doc) and ic.shape == IMAGE and ic.picture:
                                names.add(ic.picture)
                # Also check focuses that have cells or active sheets at this Scale.
                focuses = {doc.owner(sc, h) for h in doc.layers.get((lid, sc), {})}
                for key in doc.sheets:
                    if key[0] == lid and key[1] == sc and len(key) > 2 and key[2] is not None:
                        focuses.add(key[2])
                for focus in focuses:
                    if not doc.hex_exists(sc - 1, focus):
                        continue
                    with doc.on_sheet(sheet_key(lid, sc, focus)):
                        vdoc = visible_doc(doc, sight)
                        for h in vdoc.view_order:
                            fill = vdoc.effective_fill(h)
                            if isinstance(fill, PhotoFill):
                                names.add(fill.asset)
                            if not hide_icons:
                                for ic, _src in vdoc.shown_icons(h):
                                    if ic.shape == IMAGE and ic.picture:
                                        names.add(ic.picture)
    for tok in doc.player_layer.tokens:
        if tok.icon.shape == IMAGE and tok.icon.picture and sight.token(tok, doc):
            names.add(tok.icon.picture)
    doc._vis_cache[cache_key] = frozenset(names)
    return doc._vis_cache[cache_key]
