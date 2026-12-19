"""Shared helpers for the unit tests."""

import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from hexmap import storage  # noqa: E402
from hexmap.model import Document, starter_library  # noqa: E402


# The colors the starter biome tags had up to Stage 6. Stage 7 made tag looks opt-in
# (the tag editor's Advanced switch) and the starter tags plain, so tests about looks
# put these back with `classic_looks`.
CLASSIC_LOOKS = {
    "t_ocean": "#3d6fb0", "t_deep_ocean": "#3fa7c9", "t_shallow_ocean": "#2d4f86",
    "t_grassland": "#9cc35b", "t_forest": "#3e8a45", "t_desert": "#e0c27a",
    "t_tundra": "#c7d5db", "t_mountain": "#8c7b6b", "t_swamp": "#6b7a45",
}


def classic_looks(doc):
    """Give the starter biome tags their old colors, with the Advanced switch on, and
    switch it on for every other tag that has a look or movement. Not an undo step."""
    for tid, tag in doc.tags.items():
        if tid in CLASSIC_LOOKS:
            tag.color = CLASSIC_LOOKS[tid]
        if tag.has_advanced_values():
            tag.advanced = True
    doc._invalidate_tags()
    return doc


def three_scales(doc):
    """Give a document Stage 6's World, Region and Local, as a map from Stage 6 has
    (7.20 starts new maps with one Scale). Not an undo step."""
    from hexmap.model import Change
    from hexmap.sheets import stage6_scales
    doc.scales, doc.base = stage6_scales(), 0
    doc._scales_changed()
    doc._emit(Change(levels=True, sheet=True))
    return doc


def make_doc(looks=False):
    """A document on a 16x11 rectangle, using a fresh copy of the starter library.
    With looks, the starter biome tags have their classic colors (see classic_looks)."""
    doc = Document(starter_library())
    return classic_looks(doc) if looks else doc


class Recorder:
    """Collects the Change notifications a document sends."""

    def __init__(self, doc):
        self.changes = []
        doc.listeners.append(self.changes.append)

    def cells(self):
        out = set()
        for ch in self.changes:
            out |= ch.cells
        return out


def tiny_png(w, h, rgb=(200, 120, 40)):
    """The bytes of a plain w x h PNG in one color, made without Pillow (for image
    layers in tests that run without it)."""
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))
    rows = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def rgba_png(w, h, fill=(0, 0, 0, 0), box=None, box_color=None):
    """The bytes of a w x h RGBA PNG in `fill`, with the pixels in `box` (x0, y0, x1, y1,
    ends not included) in `box_color`, made without Pillow (for pictures in tests that
    run without it)."""
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff))
    plain = bytes(fill) * w
    rows = []
    for y in range(h):
        if box is not None and box[1] <= y < box[3]:
            row = bytes(fill) * box[0] + bytes(box_color) * (box[2] - box[0]) + bytes(fill) * (w - box[2])
        else:
            row = plain
        rows.append(b"\x00" + row)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def doc_state(d):
    """Everything an edit could change in a document, in a form that compares equal
    when nothing changed: the map, palettes, icon palettes, grid and the undo history."""
    return (storage.map_json_bytes(d), [p.to_dict() for p in d.palettes],
            [p.to_dict() for p in d.icon_palettes], sorted(d.map_palettes),
            sorted(d.map_icon_palettes), d.grid.key(),
            len(d.history.undo_stack), len(d.history.redo_stack))


# The left panel's order up to Stage 7, with no section stashed (8.01 starts Find,
# Overlays and Tag priority stashed, and Find at the top). Scales, part of Layers then,
# is its own section after it since 10.11.
STAGE7_SECTIONS = ["Layers", "Scales", "Grid", "View", "Overlays on selected hex", "Tags",
                   "Tag priority", "Icons", "Find"]


def stage7_panels(app):
    """Put the left panel back as Stage 7 laid it out, for tests of the old behavior."""
    for title in app.sections:
        app.stash.unstash("section:" + title)
    app.section_order = [t for t in STAGE7_SECTIONS if t in app.sections] + [
        t for t in app.section_order if t not in STAGE7_SECTIONS]
    app._pack_sections([t for t in app.section_order
                        if not app.stash.is_stashed("section:" + t)])
    app.settings.set("section_order", list(app.section_order))
