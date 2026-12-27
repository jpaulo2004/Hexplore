"""What the hover window and the status bar say about a hex, for the new screen (12.14):
the old screen's words, built the same way (legacy_ui/app.py: hex_parts, hover_content,
route_lines, portal_lines, tag_rows, link_text, link_line, update_status_left), with
no tkinter, so the engine can say them. tests/test_stage12.py checks that both give
the same for every hex of a map with everything on it.

The route samples are legacy_ui/hover.route_sample's, at the design size (one CSS pixel is one
design pixel in the new screen).
"""

import os
import re

from .hexmath import axial_to_offset, hex_distance
from .model import LINK_IN, LINK_OUT, format_field_value
from .path_draw import MISSING_STYLE, dash, shaped, widths
from .paths import STRAIGHT, PathStyle
from .photos import SPECIAL_NAMES, PhotoFill, is_special
from .marks import LINK_MARK

# The hover window's folds, in their order (legacy_ui/hover.SECTIONS) and the kinds of route
# its Routes fold lists, each switched on or off in View > Routes in the Hover Window
# (legacy_ui/hover.ROUTE_KINDS).
SECTIONS = (("coords", "Coordinates"), ("routes", "Routes"), ("portals", "Portals"),
            ("tags", "Tags & Fields"), ("icons", "Icons"))
ROUTE_KINDS = (("crossing", "Crossing"), ("bordering", "Bordering"), ("endpoints", "Endpoints"))
STATE_WORDS = {"path": "route"}   # app.STATE_WORDS
URL_RE = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.\-]*://|mailto:|www\.)")   # details.URL_RE
SAMPLE_W, SAMPLE_SIZE, SAMPLE_MAX = 30, 24, 7   # legacy_ui/hover's


def is_url(target):
    return bool(URL_RE.match(target))


def link_text(doc, end, named=True):
    """How a link's far end is named: "Caves (3, 4)", with the hex's name if it has one
    (and `named`)."""
    (lid, scale), (q, r) = end
    lv = doc.level(lid)
    cell = doc.layers.get(end[0], {}).get((q, r))
    name = f": {cell.name}" if named and cell is not None and cell.name else ""
    where = lv.name if lv else "missing Level"
    if scale and doc.has_scale(scale):
        where += f", {doc.scale_name(scale)}"
    return f"{where} ({q}, {r}){name}"


def link_line(doc, link, named=True):
    """"Portal: Caves (3, 4)", "Portal (one-way): ..." or "Portal from ..." (10.02)."""
    far = link_text(doc, link.end, named)
    if link.way == LINK_IN:
        return f"Portal from {far}"
    return f"Portal (one-way): {far}" if link.way == LINK_OUT else f"Portal: {far}"


def tag_rows(doc, h):
    """[(path, state, rule name)] for a hex's tags (app.tag_rows)."""
    out = []
    for t in doc.all_tags(h):
        if t not in doc.tags:
            continue
        state = doc.tag_state(h, t)
        if state == "inherited":
            out.append((doc.path(t), "from", doc.scale_name(doc.sheet.scale - 1)))
            continue
        if state == "color":
            out.append((doc.path(t), "color", doc.swatch_label(doc.color_link(h))))
            continue
        if state == "icon":
            names = [doc.palette_icon_label(i.id) for i in doc.icon_tag_sources(h, t)]
            out.append((doc.path(t), "icon", ", ".join(dict.fromkeys(names))))
            continue
        if state == "path":
            names = [doc.path_label(p) for p in doc.path_tag_sources(h, t)]
            out.append((doc.path(t), "path", ", ".join(dict.fromkeys(names))))
            continue
        state = state if state in ("auto", "kept") else ""
        rule = ""
        if state:
            rules = doc.rules_adding(t)
            rule = rules[0].name if rules else "rule removed"
        out.append((doc.path(t), state, rule))
    return out


def hex_parts(doc, h, brief=True, sources=True):
    """The parts of a hex's description, as lists of lines (app.hex_parts). Without
    `sources`, a tag's line leaves out where it comes from (a rule, a swatch, a route)."""
    cell = doc.cells.get(h)
    out = {"tags": [], "fields": [], "notes": [], "paint": [], "shared": [], "icons": []}
    paths = [path + (f"  [from {rule}]" if state == "from" else
                     f"  [{STATE_WORDS.get(state, state)}: {rule}]" if state else "")
             for path, state, rule in tag_rows(doc, h)]
    if not sources:
        paths = [doc.path(t) for t in doc.all_tags(h) if t in doc.tags]
    out["tags"] = paths[:4] if brief else paths
    if brief and len(paths) > 4:
        out["tags"].append(f"+{len(paths) - 4} more tags")
    fields = out["fields"]
    fields += [f"{f.name}: {format_field_value(f, v)}" + (" (set here)" if own else "")
               for f, v, own in doc.standard_fields(h) if v is not None]
    if cell is not None or h in doc.auto or doc.has_above() or doc.paths_at(h):
        values = [(f, cell.fields.get(f.id) if cell else None) for f, _ in doc.hex_fields(h)]
        shown = [f"{f.name}: {format_field_value(f, v)}" for f, v in values if v is not None]
        fields += shown[:5] if brief else shown
        if brief and len(shown) > 5:
            fields.append(f"+{len(shown) - 5} more fields")
    if cell is not None:
        if cell.notes:
            note = " ".join(cell.notes.split())
            out["notes"].append(note if len(note) <= 150 or not brief
                                else note[:147].rstrip() + "...")
        if cell.attachment:
            out["notes"].append("Attachment: " + (
                cell.attachment if is_url(cell.attachment)
                else os.path.basename(cell.attachment)))
    fill, src = doc.fill_info(h)
    if isinstance(fill, PhotoFill):
        where = doc.source_label(src, h)
        out["paint"].append(f"Photo, {'tiled' if fill.mode == 'tile' else 'cropped'} ({where})")
    elif is_special(fill):
        out["paint"].append(f"{SPECIAL_NAMES[fill]} ({doc.source_label(src, h)})")
    shared = doc.shared_note(h)
    if shared:
        out["shared"].append(shared)
    icon_names = [i.label() for i in reversed(cell.icons)] if cell is not None else []
    tag_icon = doc.tag_icon_info(h)
    if tag_icon[0] is not None:
        icon_names.append(f"{tag_icon[0].label()} (from {doc.tags[tag_icon[1]].name})")
    icon_names += [f"{i.label()} (from color)" for i in reversed(doc.color_icons(h))]
    pattern = doc.tag_pattern_info(h)
    if pattern[0] is not None:
        icon_names.append(f"{pattern[0].label()} (from {doc.tags[pattern[1]].name})")
    if icon_names:
        if brief and len(icon_names) > 4:
            shown = ", ".join(icon_names[:4]) + f", +{len(icon_names) - 4} more"
        else:
            shown = ", ".join(icon_names)
        out["icons"].append(f"Icons: {shown}")
    q, r = h
    col, row = axial_to_offset(q, r, doc.pointy)
    out["coords"] = f"axial {q},{r}   offset {col},{row}"
    return out


def route_sample(look):
    """A route's style sample (legacy_ui/hover.route_sample at the design size): (points flat,
    line width, border width or 0, dash pattern or None), from x 0 across, on y 0."""
    color, width, line, border, border_color = look
    st = PathStyle("ps_sample", "", color, width, line, STRAIGHT, border, border_color)
    w, b = widths(st, SAMPLE_SIZE)
    if w > SAMPLE_MAX:
        w = float(SAMPLE_MAX)
        b = w + 2 * max(1.0, w * 0.3) if border else 0.0
    inset = max(w, b) / 2 + 1
    pts = shaped([(inset, 0.0), (SAMPLE_W - 6 - inset, 0.0)], st, SAMPLE_SIZE)
    pattern = dash(st, w)
    return [round(v, 2) for xy in pts for v in xy], w, b, list(pattern) if pattern else None


def route_lines(doc, h, kinds, brief=False):
    """The routes on hex h, on the working Level (app.route_lines): [(look, name)], the
    kinds in `kinds` (a set of "crossing", "bordering", "endpoints")."""
    out = []
    for (kind, _label), routes in zip(ROUTE_KINDS, doc.hex_routes(h)):
        if kind not in kinds:
            continue
        for path in routes:
            st = doc.path_style(path.style) or MISSING_STYLE
            look = (st.color, st.width, st.line, st.border, st.border_color)
            out.append((look, path.name or st.name))
    if brief and len(out) > 6:
        out[5:] = [(None, f"+{len(out) - 5} more routes")]
    return out


def portal_lines(doc, h, named=True):
    """The portals of hex h (app.portal_lines): [(text, color, far end or None)]."""
    return [(link_line(doc, link, named), link.color or LINK_MARK,
             link.end if link.can_go else None) for link in doc.links(h)]


def hover_content(doc, h, kinds):
    """What the hover window shows for hex h (app.hover_content), as set_content's
    keywords; for no hex, "Hover over a hex"."""
    if h is None:
        return dict(title="Hover over a hex", muted_title=True)
    p = hex_parts(doc, h)
    title, named = doc.hex_title(h)
    icons = p["icons"][0][len("Icons: "):] if p["icons"] else ""
    return dict(title=title, muted_title=not named, body="\n".join(p["notes"]),
                routes=route_lines(doc, h, kinds, brief=True), portals=portal_lines(doc, h),
                sections={"coords": "\n".join([p["coords"]] + p["shared"]),
                          "tags": "\n".join(p["tags"] + p["fields"] + p["paint"]),
                          "icons": icons})


def hover_status(doc, h, anchor):
    """The status bar's left side over hex h (app.update_status_left), `anchor` the
    selected hex the distance is from (or None)."""
    q, r = h
    col, row = axial_to_offset(q, r, doc.pointy)
    text = f"Hover   axial ({q}, {r})    cube ({q}, {r}, {-q - r})    offset ({col}, {row})"
    if anchor is not None and anchor in doc.view_set:
        text += f"    distance from selected: {hex_distance(h, anchor)}"
    fill = doc.effective_fill(h)
    if is_special(fill):
        text += f"    {SPECIAL_NAMES[fill]}"
    shared = doc.shared_note(h)
    if shared:
        text += f"    {shared}"
    return text


def player_terrain(doc, h):
    """Short terrain label for a hex in the players' hover window."""
    swatch = doc.swatch_name(h)
    if swatch:
        return swatch
    fill, src = doc.fill_info(h)
    if isinstance(fill, PhotoFill):
        return f"Photo, {'tiled' if fill.mode == 'tile' else 'cropped'}"
    if src in doc.tags:
        return doc.tags[src].name
    if fill:
        return str(fill)
    return ""


def _route_entries(doc, h, kinds):
    out = []
    for look, name in route_lines(doc, h, kinds, brief=True):
        if look is None:
            out.append({"name": name})
        else:
            pts, w, b, pattern = route_sample(look)
            out.append({"name": name, "color": look[0], "border": look[4],
                        "pts": pts, "w": w, "b": b, "dash": pattern})
    return out


def _portal_entries(doc, h, named=True):
    return [{"text": text, "color": color,
             "end": [list(end[0]), list(end[1])] if end is not None else None}
            for text, color, end in portal_lines(doc, h, named)]


def for_screen(doc, h, kinds, anchor, sight=None):
    """The hover window's content and the status bar's text as the screen takes them:
    routes with their samples, portals with their far ends as lists. When `sight` is
    not the DM's, rebuilds from what that person may see and omits unticked sections."""
    if sight is not None and not sight.everything:
        sections = sight.hover_sections(doc)
        if h is None:
            return {"title": "Hover over a hex" if "name" in sections else "",
                    "muted": "name" in sections, "body": "",
                    "sections": {}, "routes": [], "portals": [], "status": None}
        vdoc = doc.for_sight(sight)
        # Where a tag comes from would name the DM's rules, and routes and swatches whose
        # own sections may be off.
        p = hex_parts(vdoc, h, sources=False)
        if "name" in sections:
            title, named = vdoc.hex_title(h)
            muted = not named
            tok_names = [t.name for t in vdoc.tokens_at(h) if t.name]
            if tok_names:
                joined = ", ".join(tok_names)
                title = f"{title} ({joined})" if named else joined
                if not named:
                    muted = False
        else:
            title, muted = "", False
        body = "\n".join(p["notes"]) if "notes" in sections else ""
        sec = {}
        if "terrain" in sections:
            terrain = player_terrain(vdoc, h)
            if terrain:
                sec["terrain"] = terrain
        if "tags" in sections and p["tags"]:
            sec["tags"] = "\n".join(p["tags"])
        if "fields" in sections and p["fields"]:
            sec["fields"] = "\n".join(p["fields"])
        routes = _route_entries(vdoc, h, {"crossing", "bordering", "endpoints"}) \
            if "routes" in sections else []
        portals = _portal_entries(vdoc, h, "name" in sections) if "portals" in sections else []
        return {"title": title, "muted": muted, "body": body, "sections": sec,
                "routes": routes, "portals": portals, "status": None}
    c = hover_content(doc, h, kinds)
    title = c["title"]
    if h is not None:
        tok_names = [t.name for t in doc.tokens_at(h) if t.name]
        if tok_names:
            title = f"{title} ({', '.join(tok_names)})"
    return {"title": title, "muted": bool(c.get("muted_title")), "body": c.get("body", ""),
            "sections": c.get("sections", {}),
            "routes": _route_entries(doc, h, kinds) if h is not None else [],
            "portals": _portal_entries(doc, h) if h is not None else [],
            "status": hover_status(doc, h, anchor) if h is not None else None}


# ------------------------------------------------------------ the Swatch Tool's strip
SPECIAL_HINTS = {"air": "see-through: shows the Levels below, or the next one down faded",
                 "void": "a hole: the bare background, hiding the Levels below"}
AIR_MARK, VOID_MARK = "#8fc1e3", "#6b7280"   # legacy_ui/swatch_strip's


def swatch_text(doc, sw):
    """A swatch for the status bar and its tooltip (legacy_ui/swatch_strip.swatch_text): its name,
    color code (or "photo") and tags."""
    if is_special(sw.fill):
        return f"{sw.name}  ({SPECIAL_HINTS[sw.fill]})"
    kind = "photo" if isinstance(sw.fill, PhotoFill) else sw.fill
    text = f"{sw.name}  ({kind})" if sw.name else kind
    tags = [doc.tags[t].name for t in sw.tags if t in doc.tags]
    return text + ("    tags: " + ", ".join(tags) if tags else "")


def special_color(fill):
    """The color that stands for Air or Void (the hover outline while painting with it)."""
    return AIR_MARK if fill == "air" else VOID_MARK


def swatch_icons(doc, sw):
    """The icons a hex painted with swatch `sw` shows from it, bottom first, as
    Document.inherited_icons orders a hex's: its tags' pattern, the swatch's own icons,
    its tag icon (each tag icon chosen by the tags' priority, as on the map)."""
    best = [None, None]   # (rank, (tag, icon)): the icon, the pattern
    for tid in sw.tags:
        if tid not in doc.tags:
            continue
        for kind in (0, 1):
            src = doc.icon_source(tid, bool(kind))
            if src is not None:
                rank = doc.priority_rank(src[0])
                if best[kind] is None or rank < best[kind][0]:
                    best[kind] = (rank, src)
    out = [best[1][1][1]] if best[1] is not None else []
    out += list(sw.icons)
    if best[0] is not None:
        out.append(best[0][1][1])
    return out


# ------------------------------------------------------------ the preview card (13.07)
# The user's design (Stage 12 future list, sections 5 and 6): a title, a large hex, and
# two folds under these headers.
CARD_SECTIONS = (("tags", "Inherited Tags & Fields"), ("icons", "Inherited Icons"))


def _card(title, tags, icons):
    lines = {"tags": tags, "icons": icons}
    return {"title": title,
            "sections": [{"key": k, "title": t, "lines": lines[k]} for k, t in CARD_SECTIONS
                         if lines[k]]}


def _tag_fields(doc, tids):
    """The standard fields' lines a hex with these tags shows (Document.standard_fields:
    the highest elevation, Obstructed View? Yes when any says Yes): "Elevation: 1"."""
    from .model import STANDARD_FIELDS
    elevation, obstructed = None, None
    for t in tids:
        e = doc.tag_elevation(t)
        if e is not None and (elevation is None or e > elevation):
            elevation = e
        o = doc.tag_obstructed(t)
        if o is not None:
            obstructed = bool(obstructed) or o
    return [f"{f.name}: {format_field_value(f, v)}"
            for f, v in zip(STANDARD_FIELDS, (elevation, obstructed)) if v is not None]


def _best_icons(doc, tids):
    """(tag icon, pattern) as (tag id, Icon), each chosen by the tags' priority, as a hex
    shows one of each (swatch_icons)."""
    best = [None, None]
    for tid in tids:
        if tid not in doc.tags:
            continue
        for kind in (0, 1):
            src = doc.icon_source(tid, bool(kind))
            if src is not None:
                rank = doc.priority_rank(src[0])
                if best[kind] is None or rank < best[kind][0]:
                    best[kind] = (rank, src)
    return [b[1] if b is not None else None for b in best]


def swatch_card(doc, pal_id, sw):
    """A swatch's preview card: "Name (#rrggbb)"; under Inherited Tags & Fields each tag
    a hex painted with it gets, as its path with where it comes from (as the hover
    window writes it, "biome > badlands  [color: badlands (Terrain & Biomes)]"), then the
    standard fields its tags give; under Inherited Icons each icon with its source, in
    the hover window's order ("badlands (from badlands)"). Air and Void: their names."""
    if is_special(sw.fill):
        return _card(sw.name or SPECIAL_NAMES[sw.fill], [], [])
    code = "photo" if isinstance(sw.fill, PhotoFill) else sw.fill
    title = f"{sw.name} ({code})" if sw.name else code
    tids = [t for t in sw.tags if t in doc.tags]
    source = doc.swatch_label((pal_id, sw.id))
    tags = [f"{doc.path(t)}  [color: {source}]" for t in tids] + _tag_fields(doc, tids)
    tag_icon, pattern = _best_icons(doc, tids)
    icons = []
    if tag_icon is not None:
        icons.append(f"{tag_icon[1].label()} (from {doc.tags[tag_icon[0]].name})")
    icons += [f"{i.label()} (from color)" for i in reversed(sw.icons)]
    if pattern is not None:
        icons.append(f"{pattern[1].label()} (from {doc.tags[pattern[0]].name})")
    return _card(title, tags, icons)


def _carried(doc, tids, source, word):
    """The card's lines for tags something carries: each as its path with where it
    comes from ("landmark > castle  [icon: castle (Where People Live)]"), then the
    standard fields they give; and the icons they bring, each with its tag."""
    tags = [f"{doc.path(t)}  [{word}: {source}]" for t in tids] + _tag_fields(doc, tids)
    tag_icon, pattern = _best_icons(doc, tids)
    icons = []
    if tag_icon is not None:
        icons.append(f"{tag_icon[1].label()} (from {doc.tags[tag_icon[0]].name})")
    if pattern is not None:
        icons.append(f"{pattern[1].label()} (from {doc.tags[pattern[0]].name})")
    return tags, icons


def icon_card(doc, icon):
    """An icon's preview card (13.08), as the hover window describes a hex stamped with
    it: its name; the tags it carries (8.10), from the icon, and their fields; under
    Inherited Icons the icon itself, then what its tags bring."""
    tids = [t for t in doc.carried_tags(icon) if t in doc.tags]
    tags, icons = _carried(doc, tids, doc.palette_icon_label(icon.id), "icon")
    return _card(icon.name or icon.label(), tags, [icon.label()] + icons)


def route_card(doc, style):
    """A route style's preview card (13.08), as the hover window describes a hex a route
    in it crosses: its name; the tags it carries, from the route, and their fields; and
    any icons they bring."""
    tids = [t for t in style.tags if t in doc.tags]
    tags, icons = _carried(doc, tids, style.name, STATE_WORDS["path"])
    return _card(style.name, tags, icons)
