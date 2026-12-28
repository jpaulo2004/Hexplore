"""Stage 13: the new screen's tools in Google Chrome. One class per step, in order, then
a restart test; skipped where Chrome isn't installed."""

import json
import math
import os
import time
import unittest

import helpers  # noqa: F401
import test_screen_stage12 as s12
from chrome import CHROME, NO_CHROME, ScreenCase, close_colors, pixel, png_pixels  # noqa: F401


def picture_spot(doc, pointy=True):
    """The spot of the user's picture (ai-docs/mockups/stage-12/1-shadow-ends.png) as the
    picture lays it out: higher badlands over lower desert, the savanna at the top
    right, light from Top. Returns {name: hex}: A and B the two lower hexes of the upper
    V (B under the savanna's corner), foot the lower V's right arm, under_green B."""
    from hexmap.hexmath import offset_to_axial
    from hexmap.model import GridSpec
    doc.new_map(GridSpec("Rectangle", pointy, 6, 4))
    pal = doc.palette("pal_terrain")
    sw = {s.name: s for s in pal.swatches}

    def paint(col, row, name):
        h = offset_to_axial(col, row, pointy)
        doc.set_paint(h, sw[name].fill, link=(pal.id, sw[name].id))
        return h
    for row in range(4):
        for col in range(6):
            paint(col, row, "desert")
    for col in range(4):
        paint(col, 0, "badlands")
    paint(4, 0, "savanna")
    paint(5, 0, "savanna")
    paint(0, 1, "badlands")
    paint(1, 1, "badlands")
    paint(0, 2, "badlands")
    a, b = offset_to_axial(2, 1, pointy), offset_to_axial(3, 1, pointy)
    return {"A": a, "B": b, "H": offset_to_axial(3, 0, pointy), "under_green": b,
            "foot": offset_to_axial(2, 2, pointy), "low": offset_to_axial(1, 1, pointy)}


def picture_heights(pointy=True):
    """({hex: (elevation, height)}, names) of picture_spot, with tree shadows off."""
    from hexmap.model import Document, starter_library
    doc = Document(starter_library())
    names = picture_spot(doc, pointy)
    heights = {}
    for h in doc.view_order:
        e = doc.elevation(h)
        if e is not None:
            heights[h] = (e, e)
    return heights, names


SHADOW_SETTINGS = {"elevation_shading": True, "shadow_light": 0,
                   "gaps": {"paint": False, "annotate": False, "showcase": False},
                   "view_updates": ["stage11-shading-on"]}


def write_settings(folder, values):
    from hexmap.settings import Settings
    os.makedirs(folder, exist_ok=True)
    s = Settings(os.path.join(folder, "settings.json"))
    for k, v in values.items():
        s.set(k, v)
    s.save()


class Step1300ShadowEndsTest(ScreenCase):
    """13.00: drop shadow ends as the user's picture shows them: where a band stops and
    nothing carries on, it ends on the miter, in line with the higher hex's side; the V
    between two lower hexes and an end against a higher side lie along the next side."""

    size = (1200, 700)
    pointy = True

    def prepare_user_data(self, folder):
        write_settings(folder, SHADOW_SETTINGS)

    def prepare(self, e):
        self.spot = picture_spot(e.doc, self.pointy)

    def setUp(self):
        super().setUp()
        p = self.page
        a = self.spot["A"]
        p.eval(f"""(() => {{ const m = hexplore.map; m.zoomTo(143, 0, 0); m.endGlide(); m.frameNow();
            const [x, y] = m.centerOf({a[0]}, {a[1]}); m.panBy(549 - x, 206 - y); }})()""")
        p.settle()

    def at(self, h, ux, uy):
        x, y = self.page.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        s = self.page.eval("hexplore.map.size")
        return int(round(x + ux * s)), int(round(y + uy * s))

    def dark(self, color):
        from hexmap.colors import blend
        return close_colors(color, blend("#e0c27a", "#000000", 0.45), 6)

    def desert(self, color):
        return close_colors(color, "#e0c27a", 8)

    def test_the_miter_end_where_nothing_carries_on(self):
        """Both spots of Stage 12's screenshot 03: just past the top corner's miter, on
        the next side's side of it, the lower hex's own paint shows (Stage 12 ran the
        band on along that side); just before it, the band."""
        p = self.page
        for name in ("foot", "under_green"):
            h = self.spot[name]
            # pointy-top: the top corner is at (0, -1); the miter runs straight down
            past = p.pixel(*self.at(h, 0.09, -0.93))
            before = p.pixel(*self.at(h, -0.09, -0.93))
            self.assertFalse(self.dark(past), (name, past))
            self.assertTrue(self.dark(before), (name, before))

    def test_the_v_and_the_end_against_a_higher_side(self):
        p = self.page
        a, b = self.spot["A"], self.spot["B"]
        # the V under H: both sides of the shared side by H's corner are dark
        self.assertTrue(self.dark(p.pixel(*self.at(a, 0.84, -0.46))))
        self.assertTrue(self.dark(p.pixel(*self.at(b, -0.84, -0.46))))
        # A's left end against the higher badlands: the band runs right up to its side
        self.assertTrue(self.dark(p.pixel(*self.at(a, -0.84, -0.46))))

    def test_the_screen_draws_the_engines_shapes(self):
        """The bands come from the engine (shadows.band_shapes) as they are."""
        from hexmap import shadows
        from test_screen_stage13 import picture_heights
        heights, _names = picture_heights(self.pointy)
        looks = self.looks()
        st = shadows.ShadowSettings(0, shadows.GROWS, True)
        for h, look in looks.items():
            banded = shadows.bands(h, heights.get, self.pointy, st)
            want = [[round(v, 5) for v in poly]
                    for poly in shadows.band_shapes(0.0, 0.0, 1.0, self.pointy, banded)]
            self.assertEqual(look.get("b"), want or None, h)


class Step1300FlatShadowEndsTest(Step1300ShadowEndsTest):
    """13.00 on a flat-top map: the engine's shapes, miter ends included."""

    pointy = False

    def test_the_miter_end_where_nothing_carries_on(self):
        looks = self.looks()
        from hexmap import shadows
        from test_screen_stage13 import picture_heights
        heights, _names = picture_heights(False)
        st = shadows.ShadowSettings(0, shadows.GROWS, True)
        mitered = [h for h in looks if "b" in looks[h] and
                   set(self._free(shadows.bands(h, heights.get, False, st)))
                   - shadows.bands(h, heights.get, False, st).along]
        self.assertTrue(mitered)

    @staticmethod
    def _free(banded):
        ks = {k for k, _w in banded}
        for k in ks:
            for j, nxt in (((k + 1) % 6, (k + 1) % 6), (k, (k - 1) % 6)):
                if nxt not in ks:
                    yield j

    def test_the_v_and_the_end_against_a_higher_side(self):
        """(Flat-top: covered by the engine's tests for every light.)"""


class ToolCase(s12.FrameCase):
    """A Stage 13 tool's tests: the map's hexes, a press on a hex's centre, its pixels."""

    size = (1366, 760)
    tool_key = None
    tool = None

    def prepare_user_data(self, folder):
        # The tools' tests press near the view's edge: the map growing there (Auto-expand
        # Canvas) would move the hexes under the pointer.
        write_settings(folder, {"auto_expand": False})

    def prepare(self, e):
        self.hexes = list(e.doc.view_order)

    def setUp(self):
        super().setUp()
        if self.tool_key:
            self.page.key(self.tool_key)
            self.page.wait(f"hexplore.frame.tool === '{self.tool}'")
            self.page.settle()

    def center(self, h):
        x, y = self.page.eval(f"hexplore.map.centerOf({h[0]}, {h[1]})")
        return x, y

    def mid_hexes(self, n):
        """n hexes side by side in a row in the middle of the view."""
        p = self.page
        return [tuple(h) for h in p.eval(f"""(() => {{ const m = hexplore.map;
            const on = m.hexes.filter(([q, r]) => {{ const [x, y] = m.centerOf(q, r);
              return x > 60 && y > 60 && x < m.cssW - 60 && y < m.cssH - 60; }});
            const mid = on[Math.floor(on.length / 2)];
            return on.filter(([, r]) => r === mid[1]).sort((a, b) => a[0] - b[0]).slice(0, {n}); }})()""")]

    def undo_label(self):
        return self.on_engine(lambda e: e.doc.history.undo_label())

    def outline_pixel(self, h):
        """The color on the hover outline of hex h, at the middle of its left side."""
        p = self.page
        x, y = self.center(h)
        size = p.eval("hexplore.map.size")
        return p.pixel(int(round(x - size * 0.97 * math.sqrt(3) / 2)), int(round(y)))


class Step1301IconToolTest(ToolCase):
    """13.01: the Icon Tool: its row, stamping (a drag is one undo step), Shift+click
    removing, a drop from the strip placing freely, the hover outline with and without
    Shift, the pointer, Shift+wheel."""

    tool_key = "3"
    tool = "stamp"

    def test_the_row_as_today(self):
        p = self.page
        row = ".hx-tool-row[data-tool=stamp]"
        self.assertFalse(p.eval(f"document.querySelector('{row}').classList.contains('hx-hidden')"))
        active = self.on_engine(lambda e: e.doc.icon_palette(e.doc.active_icon_palette))
        self.assertEqual(p.eval(f"document.querySelector('{row} .hx-combo-text').textContent"), active.name)
        self.assertEqual(p.eval(f"document.querySelectorAll('{row} .hx-strip .hx-icon-chip').length"),
                         len(active.icons))
        self.assertEqual(self.rect(f"{row} .hx-strip .hx-icon-chip")[2:], [24, 24])
        # The icon in use is on its second look, and at the row's end.
        self.assertTrue(p.eval(f"!!document.querySelector('{row} .hx-icon-chip.hx-chosen[data-icon=p_star]')"))
        self.assertTrue(p.eval(f"!!document.querySelector('{row} .hx-current-icon canvas')"))
        # The hint and the pointer.
        from hexmap.tool_words import TOOL_HINTS
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"), TOOL_HINTS["stamp"])
        self.assertEqual(p.eval("getComputedStyle(hexplore.map.el).cursor"), "cell")
        # The picker lists every icon palette; picking one shows its icons.
        names = self.on_engine(lambda e: [q.name for q in e.doc.all_icon_palettes()])
        p.click_element(f"{row} .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        got = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)")
        self.assertEqual(got, names + ["", "Edit icon palettes..."])
        self.menu_item(names[1])
        p.wait(f"document.querySelector('{row} .hx-combo-text').textContent === {json.dumps(names[1])}")
        # Pointing at a chip names it in the status bar.
        self.point_at(f"{row} .hx-icon-chip")
        text = p.eval("document.querySelector('.hx-status-left').textContent")
        first = p.eval("hexplore.iconTool.items()[0].text")
        self.assertEqual(text, first)

    def test_a_drag_stamps_as_one_undo_step(self):
        p = self.page
        hexes = self.mid_hexes(3)
        p.drag([self.center(h) for h in hexes])
        p.settle()
        for h in hexes:
            self.assertTrue(p.eval(f"(hexplore.map.look('{h[0]},{h[1]}').i || []).length") > 0, h)
        self.assertEqual(self.undo_label(), "Stamp icon")
        self.assertEqual(p.eval("hexplore.mapInfo.undo"), "Stamp icon")
        p.key("Ctrl+z")
        p.settle()
        for h in hexes:
            self.assertFalse(p.eval(f"(hexplore.map.look('{h[0]},{h[1]}').i || []).length"), h)

    def test_shift_click_removes_an_icon(self):
        p = self.page
        h = self.mid_hexes(1)[0]
        p.click(*self.center(h))
        p.settle()
        self.assertEqual(p.eval(f"hexplore.map.look('{h[0]},{h[1]}').i.length"), 1)
        p.click(*self.center(h), mods=8)   # Shift
        p.settle()
        self.assertFalse(p.eval(f"(hexplore.map.look('{h[0]},{h[1]}').i || []).length"))
        self.assertEqual(self.undo_label(), "Remove icon")

    def test_a_drop_from_the_strip_places_freely(self):
        p = self.page
        h = self.mid_hexes(1)[0]
        cx, cy = self.center(h)
        size = p.eval("hexplore.map.size")
        chip = self.rect(".hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon=p_square]")
        box = p.map_box()
        sx, sy = chip[0] + chip[2] / 2, chip[1] + chip[3] / 2
        tx, ty = box[0] + cx + size * 0.3, box[1] + cy - size * 0.2
        p.move(sx, sy, origin=(0, 0))
        p.press(sx, sy, origin=(0, 0))
        for k in range(1, 8):
            p.move(sx + (tx - sx) * k / 7, sy + (ty - sy) * k / 7, buttons=1, origin=(0, 0))
        p.release_mouse(tx, ty, origin=(0, 0))
        p.settle()
        icon = self.on_engine(lambda e: e.doc.cells[h].icons[-1])
        self.assertEqual(icon.link, "p_square")
        self.assertAlmostEqual(icon.x, 0.3, places=1)
        self.assertAlmostEqual(icon.y, -0.2, places=1)
        self.assertEqual(self.undo_label(), "Drop icon")
        # A drag that isn't a click doesn't pick the icon.
        self.assertEqual(p.eval("hexplore.iconTool.strip.stamp"), "p_star")

    def test_the_outline_with_and_without_shift(self):
        p = self.page
        h = self.mid_hexes(1)[0]
        p.move(*self.center(h))
        p.settle()
        accent = p.eval("getComputedStyle(document.documentElement).getPropertyValue('--hx-accent').trim()")
        self.assertTrue(close_colors(self.outline_pixel(h), accent, 40), (self.outline_pixel(h), accent))
        p._modifier("Shift", True, 8)
        p.settle()
        self.assertTrue(close_colors(self.outline_pixel(h), "#ff8a80", 40), self.outline_pixel(h))
        p._modifier("Shift", False, 0)
        p.settle()
        self.assertTrue(close_colors(self.outline_pixel(h), accent, 40))

    def test_shift_wheel_picks_the_next_icon(self):
        p = self.page
        items = p.eval("hexplore.iconTool.items().map(i => i.id)")
        i = items.index("p_star")
        x, y = self.center(self.mid_hexes(1)[0])
        p.wheel(x, y, 120, mods=8)
        p.wait(f"hexplore.iconTool.strip.stamp === {json.dumps(items[(i + 1) % len(items)])}")
        text = p.eval("hexplore.iconTool.items()[%d].text" % ((i + 1) % len(items)))
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"), text)

    def test_its_key_in_both_layouts(self):
        """`3` picks the Icon Tool (Southpaw `8`), from any tool."""
        p = self.page
        p.key("1")
        p.wait("hexplore.frame.tool === 'select'")
        p.key("3")
        p.wait("hexplore.frame.tool === 'stamp'")
        self.on_engine(lambda e: e.settings.set("shortcut_layout", "southpaw"))
        self.open_screen()
        p = self.page
        p.key("8")
        p.wait("hexplore.frame.tool === 'stamp'")

    def test_clicking_a_chip_picks_it(self):
        p = self.page
        p.click_element(".hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon=p_circle]")
        p.wait("hexplore.iconTool.strip.stamp === 'p_circle'")
        h = self.mid_hexes(1)[0]
        p.click(*self.center(h))
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[h].icons[-1].link), "p_circle")


class Step1303MoveTest(ToolCase):
    """13.03: Move: the row as the keys go down and up, the ghost on the marks canvas
    (never the map), move, swap and duplicate, Esc."""

    tool_key = "4"
    tool = "move"

    def prepare(self, e):
        super().prepare(e)
        pal = e.doc.palette("pal_terrain")
        sw = {x.name: x for x in pal.swatches}
        for h in self.hexes:
            e.doc.set_paint(h, sw["desert"].fill, link=(pal.id, sw["desert"].id))

    def row(self):
        return self.page.eval("[document.querySelector('.hx-move-name').textContent, "
                              "document.querySelector('.hx-move-text').textContent]")

    def paint_at(self, h):
        return self.on_engine(lambda e: e.doc.effective_fill(h))

    def start_drag(self, a, b):
        p = self.page
        p.move(*self.center(a))
        p.press(*self.center(a))
        p.wait("hexplore.moveTool.drag && hexplore.moveTool.drag.ready")
        p.move(*self.center(b), buttons=1)
        p.wait("hexplore.moveTool.drag.seq > 0")
        p.settle()

    def test_the_row_and_the_pointer(self):
        from hexmap.tool_words import IDLE_MOVE_TEXT, TOOL_HINTS
        p = self.page
        self.assertEqual(self.row(), ["Move", IDLE_MOVE_TEXT])
        self.assertEqual(p.eval("getComputedStyle(hexplore.map.el).cursor"), "move")
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"),
                         TOOL_HINTS["move"])

    def test_move_with_its_ghost(self):
        p = self.page
        a, b = self.mid_hexes(2)
        self.on_engine(lambda e: e.doc.set_paint(a, "#2e7d32"))
        p.settle()
        before = p.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]")
        self.start_drag(a, b)
        self.assertEqual(self.row(), ["Move", "Move 1 hex: 1 will be overwritten"])
        # The ghost: the hex's green, half see-through, over b; the map isn't drawn again.
        x, y = self.center(b)
        self.assertTrue(close_colors(p.pixel(int(x), int(y)), "#87a051", 40), p.pixel(int(x), int(y)))
        self.assertEqual(p.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]"), before)
        # Shift: swap; Ctrl: duplicate; as the keys go down and up.
        p._modifier("Shift", True, 8)
        p.wait("document.querySelector('.hx-move-name').textContent === 'Swap'")
        self.assertEqual(self.row()[1], "Swap 1 hex with the 1 hex there")
        p._modifier("Shift", False, 0)
        p._modifier("Ctrl", True, 2)
        p.wait("document.querySelector('.hx-move-name').textContent === 'Duplicate'")
        p._modifier("Ctrl", False, 0)
        p.wait("document.querySelector('.hx-move-name').textContent === 'Move'")
        p.release_mouse(*self.center(b))
        p.settle()
        self.assertEqual(self.paint_at(b), "#2e7d32")
        self.assertIsNone(self.paint_at(a))
        self.assertEqual(self.undo_label(), "Move hexes")
        self.assertEqual(self.row()[0], "Move")
        p.key("Ctrl+z")
        p.settle()
        self.assertEqual(self.paint_at(a), "#2e7d32")

    def test_swap_and_duplicate_by_the_keys_on_letting_go(self):
        p = self.page
        a, b = self.mid_hexes(2)
        self.on_engine(lambda e: e.doc.set_paint(a, "#2e7d32"))
        desert = self.paint_at(b)
        self.start_drag(a, b)
        p.release_mouse(*self.center(b), mods=8)   # Shift held on letting go
        p.settle()
        self.assertEqual((self.paint_at(a), self.paint_at(b)), (desert, "#2e7d32"))
        self.assertEqual(self.undo_label(), "Swap hexes")
        self.start_drag(b, a)
        p.release_mouse(*self.center(a), mods=2)   # Ctrl: duplicate
        p.settle()
        self.assertEqual((self.paint_at(a), self.paint_at(b)), ("#2e7d32", "#2e7d32"))
        self.assertEqual(self.undo_label(), "Duplicate hexes")

    def test_esc_cancels(self):
        from hexmap.tool_words import IDLE_MOVE_TEXT
        p = self.page
        a, b = self.mid_hexes(2)
        self.on_engine(lambda e: e.doc.set_paint(a, "#2e7d32"))
        self.start_drag(a, b)
        p.key("Escape")
        p.wait("hexplore.moveTool.drag === null")
        self.assertEqual(self.row(), ["Move", IDLE_MOVE_TEXT])
        p.release_mouse(*self.center(b))
        p.settle()
        self.assertEqual(self.paint_at(a), "#2e7d32")
        self.assertNotEqual(self.undo_label(), "Move hexes")


class Step1304RouteToolTest(ToolCase):
    """13.04: the Route Tool: its row, drawing (one undo step, the draft on the marks
    canvas), Esc, the lit route (a hover never draws the map), the right-click menu
    with Rename... in a question box."""

    tool_key = "w"
    tool = "path"

    def row_sel(self):
        return ".hx-tool-row[data-tool=path]"

    def a_route(self, n=4):
        """A River through n hexes in the middle of the view, drawn by the engine."""
        hexes = self.mid_hexes(n)
        self.on_engine(lambda e: e.doc.draw_path("through", hexes, "ps_river"))
        self.page.settle()
        return hexes

    def beside(self, a, b, off, t=0.3):
        """The point `off` px off the line from a's centre to b's, at `t` of the way
        (clear of the hexes' shared side, where the hover outline runs)."""
        (ax, ay), (bx, by) = self.center(a), self.center(b)
        mx, my = ax + (bx - ax) * t, ay + (by - ay) * t
        d = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / d, (bx - ax) / d
        return mx + nx * off, my + ny * off

    def stats(self):
        return self.page.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]")

    def test_the_row_as_today(self):
        from hexmap import route_hits
        from hexmap.tool_words import TOOL_HINTS
        p = self.page
        row = self.row_sel()
        self.assertFalse(p.eval(f"document.querySelector('{row}').classList.contains('hx-hidden')"))
        strip = p.eval("hexplore.routeTool.strip")
        pal = self.on_engine(lambda e: e.doc.route_palette(strip["active"]))
        self.assertEqual(p.eval(f"document.querySelector('{row} .hx-combo-text').textContent"), pal.name)
        self.assertEqual(p.eval(f"document.querySelectorAll('{row} .hx-route-chip').length"), len(pal.styles))
        self.assertEqual(self.rect(f"{row} .hx-route-chip")[2:], [36, 24])
        # The picked style framed (path-picked); its chip a short line in the style.
        self.assertTrue(p.eval(f"!!document.querySelector('{row} .hx-route-chip.hx-chosen[data-style=ps_river] .hx-icon')"))
        # A divider, then the placement switch at the row's end, the next route's ticked.
        self.assertEqual(p.eval(f"[...document.querySelectorAll('{row} .hx-radio')].map(b => [b.textContent, b.getAttribute('aria-checked')])"),
                         [[route_hits.KIND_NAMES[k], "true" if k == strip["kind"] else "false"]
                          for k in ("between", "through")])
        r_sep, r_kinds, r_row = self.rect(f"{row} .hx-row-sep"), self.rect(f"{row} .hx-route-kinds"), self.rect(row)
        self.assertLess(r_sep[0], r_kinds[0])
        self.assertLessEqual(r_row[0] + r_row[2] - (r_kinds[0] + r_kinds[2]), 12)
        # The hint and the pointer.
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"), TOOL_HINTS["path"])
        self.assertEqual(p.eval("getComputedStyle(hexplore.map.el).cursor"), "crosshair")
        # Pointing at a chip names it in the status bar (style_text).
        self.point_at(f"{row} .hx-route-chip")
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"),
                         self.on_engine(lambda e: route_hits.style_text(e.doc, pal.styles[0])))
        # The switch and the strip pick.
        other = "through" if strip["kind"] == "between" else "between"
        p.click_element(f"{row} .hx-radio[data-kind={other}]")
        p.wait(f"hexplore.routeTool.strip.kind === '{other}'")
        self.assertEqual(p.eval(f"document.querySelector('{row} .hx-radio[data-kind={other}]').getAttribute('aria-checked')"), "true")
        second = pal.styles[1].id
        # In view in the strip: the mode switch at the toolbar's left (14.09) leaves it less
        # room at 1,366 px.
        p.eval(f"document.querySelector('{row} .hx-route-chip[data-style={second}]')"
               ".scrollIntoView({block: 'nearest', inline: 'nearest'})")
        p.settle()
        p.click_element(f"{row} .hx-route-chip[data-style={second}]")
        p.wait(f"!!document.querySelector('{row} .hx-route-chip.hx-chosen[data-style={second}]')")
        # The picker lists every route palette.
        names = self.on_engine(lambda e: [q.name for q in e.doc.all_route_palettes()])
        p.click_element(f"{row} .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-label')].map(e => e.textContent)"),
                         names + ["", "Edit route palettes..."])
        p.key("Escape")

    def test_a_drag_draws_a_route_as_one_undo_step(self):
        p = self.page
        p.click_element(f"{self.row_sel()} .hx-radio[data-kind=through]")
        p.wait("hexplore.routeTool.strip.kind === 'through'")
        hexes = self.mid_hexes(4)
        before = self.on_engine(lambda e: set(e.doc.paths))
        # While drawing: the draft on the marks canvas, the map never drawn again.
        p.move(*self.center(hexes[0]))
        p.press(*self.center(hexes[0]))
        p.wait("!!hexplore.routeTool.draft")
        tiles = self.stats()
        for h in hexes[1:]:
            p.move(*self.center(h), buttons=1)
        p.wait("hexplore.routeTool.draft && hexplore.routeTool.draft.n === 4")
        p.settle()
        self.assertEqual(self.stats(), tiles)
        x, y = self.beside(hexes[1], hexes[2], 0)
        river = self.on_engine(lambda e: e.doc.path_style("ps_river").color)
        self.assertTrue(close_colors(p.pixel(int(round(x)), int(round(y))), river, 40))
        p.release_mouse(*self.center(hexes[-1]))
        p.wait("!hexplore.routeTool.draft")
        p.settle()
        new = self.on_engine(lambda e: [(list(e.doc.paths[i].points), e.doc.paths[i].style)
                                        for i in set(e.doc.paths) - before])
        self.assertEqual(new, [([tuple(h) for h in hexes], "ps_river")])
        self.assertEqual(self.undo_label(), "Draw route")
        self.assertEqual(p.eval("hexplore.lastNote || document.querySelector('.hx-status-left').textContent"),
                         "Draw route: River")
        # Drawn on the map (its tiles), the draft gone.
        self.assertTrue(close_colors(p.pixel(int(round(x)), int(round(y))), river, 40))
        p.key("Ctrl+z")
        p.settle()
        self.assertEqual(self.on_engine(lambda e: set(e.doc.paths)), before)

    def test_shift_wheel_steps_the_style(self):
        from hexmap import route_hits
        p = self.page
        styles = p.eval("hexplore.routeTool.strip.styles.map(s => s.id)")
        i = styles.index(p.eval("hexplore.routeTool.strip.style"))
        x, y = self.center(self.mid_hexes(1)[0])
        p.wheel(x, y, 120, mods=8)
        nxt = styles[(i + 1) % len(styles)]
        p.wait(f"hexplore.routeTool.strip.style === {json.dumps(nxt)}")
        st = self.on_engine(lambda e: e.doc.path_style(nxt))
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"),
                         self.on_engine(lambda e: route_hits.style_text(e.doc, st)))
        p.wheel(x, y, -120, mods=8)
        p.wait(f"hexplore.routeTool.strip.style === {json.dumps(styles[i])}")

    def test_esc_cancels_the_route_being_drawn(self):
        p = self.page
        hexes = self.mid_hexes(3)
        before = self.on_engine(lambda e: set(e.doc.paths))
        p.move(*self.center(hexes[0]))
        p.press(*self.center(hexes[0]))
        p.move(*self.center(hexes[2]), buttons=1)
        p.wait("hexplore.routeTool.draft && hexplore.routeTool.draft.n >= 2")
        p.key("Escape")
        p.wait("!hexplore.routeTool.draft && !hexplore.routeTool.gesture")
        p.release_mouse(*self.center(hexes[2]))
        p.settle()
        self.assertEqual(self.on_engine(lambda e: set(e.doc.paths)), before)

    def test_the_lit_route(self):
        p = self.page
        hexes = self.a_route()
        pid = self.on_engine(lambda e: next(iter(e.doc.paths)))
        before = self.stats()
        from hexmap.path_draw import widths
        size, lw = p.eval("[hexplore.map.size, hexplore.map.lineWidth()]")
        half = max(self.on_engine(lambda e: widths(e.doc.path_style("ps_river"), size))) / 2
        ring = half + lw / 2   # in the outline: past the route's edge
        spot = [int(round(v)) for v in self.beside(hexes[1], hexes[2], ring)]
        was = p.pixel(*spot)
        self.assertFalse(close_colors(was, "#ffffff", 60), was)
        # The pointer within a quarter of a hex of the line: it lights up in white.
        p.move(*self.beside(hexes[1], hexes[2], half + size * 0.2))
        p.wait(f"hexplore.routeTool.lit && hexplore.routeTool.lit.id === {json.dumps(pid)}")
        p.settle()
        self.assertTrue(close_colors(p.pixel(*spot), "#ffffff", 40), p.pixel(*spot))
        # Under the route: its middle keeps the route's color.
        river = self.on_engine(lambda e: e.doc.path_style("ps_river").color)
        mid = [int(round(v)) for v in self.beside(hexes[1], hexes[2], 0)]
        self.assertTrue(close_colors(p.pixel(*mid), river, 40), (p.pixel(*mid), river, mid))
        # The hover outline white, as with Select.
        self.assertEqual(p.eval("hexplore.hover.outlineColor()"), "#ffffff")
        # Away from it: the light goes. A hover never drew the map.
        p.move(*self.beside(hexes[1], hexes[2], size * 2))
        p.wait("!hexplore.routeTool.lit")
        p.settle()
        self.assertTrue(close_colors(p.pixel(*spot), was, 12), (p.pixel(*spot), was))
        self.assertEqual(self.stats(), before)
        # Another tool: no light.
        p.move(*self.beside(hexes[1], hexes[2], 2))
        p.wait("!!hexplore.routeTool.lit")
        p.key("1")
        p.wait("!hexplore.routeTool.lit")

    def test_the_right_click_menu(self):
        p = self.page
        hexes = self.a_route(3)
        pid = self.on_engine(lambda e: next(iter(e.doc.paths)))
        x, y = self.center(hexes[1])
        p.move(x, y)
        p.press(x, y, button="right")
        p.release_mouse(x, y, button="right")
        p.wait("!!document.querySelector('.hx-menu')")
        rows = p.eval("[...document.querySelectorAll('.hx-menu .hx-menu-item')].map(e => [e.querySelector('.hx-menu-label').textContent, !e.classList.contains('hx-disabled')])")
        self.assertEqual(rows, [["River", False], ["Rename...", True], ["Change style", True],
                                ["Hidden from players", True]])
        # Change style: a submenu per route palette, the route's style ticked.
        pals = self.on_engine(lambda e: [(q.name, [s.name for s in q.styles]) for q in e.doc.all_route_palettes()])
        self.menu_item("Change style")
        p.wait("document.querySelectorAll('.hx-menu').length >= 2")
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-menu')[1].querySelectorAll('.hx-menu-label')].map(e => e.textContent)"),
                         [n for n, _ in pals])
        self.menu_item(pals[0][0])
        p.wait("document.querySelectorAll('.hx-menu').length >= 3")
        ticked = p.eval("[...document.querySelectorAll('.hx-menu')[2].querySelectorAll('.hx-menu-item')].filter(e => e.getAttribute('aria-checked') === 'true').map(e => e.querySelector('.hx-menu-label').textContent)")
        self.assertEqual(ticked, ["River"])
        road = next(n for n in pals[0][1] if n != "River")
        self.menu_item(road)
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.path_style(e.doc.paths[pid].style).name), road)
        # Rename...: a question box in the theme; Enter is OK.
        p.press(x, y, button="right")
        p.release_mouse(x, y, button="right")
        p.wait("!!document.querySelector('.hx-menu')")
        self.menu_item("Rename...")
        p.wait("!!document.querySelector('.hx-dialog .hx-dialog-entry')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), "Rename route")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-text').textContent"), "Route name (empty: none):")
        p.wait("document.activeElement && document.activeElement.classList.contains('hx-dialog-entry')")
        p.type_text("Silverrun")
        p.key("Return")
        p.wait("!document.querySelector('.hx-dialog')")
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.paths[pid].name), "Silverrun")
        # A right-drag still pans, with no menu.
        ox = p.eval("hexplore.map.ox")
        p.press(x, y, button="right")
        p.move(x + 40, y, buttons=2)
        p.release_mouse(x + 40, y, button="right")
        p.settle()
        self.assertFalse(p.eval("!!document.querySelector('.hx-menu')"))
        self.assertAlmostEqual(p.eval("hexplore.map.ox"), ox + 40, delta=1)


def css_color(c):
    """'rgb(255, 138, 128)' as '#ff8a80'."""
    return "#%02x%02x%02x" % tuple(int(v) for v in c[c.index("(") + 1:c.index(")")].split(",")[:3])


class Step1305EraseTest(ToolCase):
    """13.05: Erase: its row on one line with four chips lit by the keys held, the hover
    outline by the keys, a click and a drag as one undo step, Shift for icons, Alt for
    routes (the route lit in the erase salmon; a click deletes it, a drag its sections;
    Alt+click doesn't dive), Make inherited icons permanent?"""

    tool_key = "q"
    tool = "erase"
    BITS = {"Alt": 1, "Ctrl": 2, "Shift": 8}

    def hold(self, *keys):
        """Hold these keys down (in order); gives the CDP modifier bits."""
        bits = 0
        for k in keys:
            bits |= self.BITS[k]
            self.page._modifier(k, True, bits)
        return bits

    def let_go(self, *keys):
        bits = sum(self.BITS[k] for k in keys)
        for k in reversed(keys):
            bits &= ~self.BITS[k]
            self.page._modifier(k, False, bits)

    def lit(self):
        return self.page.eval("[...document.querySelectorAll('.hx-erase-chip.hx-lit')].map(c => [c.textContent, getComputedStyle(c).backgroundColor])")

    def test_the_row_on_one_line(self):
        from hexmap.tool_words import KEEP_TEXT, KEYS
        p = self.page
        row = ".hx-tool-row[data-tool=erase]"
        self.assertFalse(p.eval(f"document.querySelector('{row}').classList.contains('hx-hidden')"))
        self.assertEqual(p.eval(f"[...document.querySelectorAll('{row} .hx-erase-chip')].map(c => c.textContent)"),
                         ["Paint", "Icons", "Routes", "& everything else"])
        self.assertEqual(p.eval(f"document.querySelector('{row} .hx-erase-keys').textContent"), KEYS)
        box = f"{row} .hx-erase-keep"
        self.assertEqual(p.eval(f"document.querySelector('{box}').textContent"), KEEP_TEXT)
        self.assertEqual(p.eval(f"document.querySelector('{box}').getAttribute('aria-checked')"), "true")
        # One line: the box's words are one line high; the box comes after the keys line.
        r_text = p.eval(f"(() => {{ const r = document.querySelector('{box} span:last-child').getBoundingClientRect(); return [r.height]; }})()")
        self.assertLess(r_text[0], 20)
        self.assertLess(self.rect(f"{row} .hx-erase-keys")[0], self.rect(box)[0])
        # The keys line gives way first in a narrow window: here (1,366 px, three Levels)
        # it has no room, and the box is whole.
        self.assertGreater(self.rect(box)[2], 150)

    def test_the_chips_and_the_outline_follow_the_keys(self):
        p = self.page
        hexes = self.mid_hexes(1)
        p.move(*self.center(hexes[0]))
        p.wait("!!hexplore.map.hovered")
        table = [((), ["Paint"], "#ff8a80"), (("Ctrl",), ["Paint"], "#ff8a80"),
                 (("Shift",), ["Icons"], "#ffb74d"), (("Ctrl", "Shift"), ["Icons"], "#ffb74d"),
                 (("Alt",), ["Routes"], None), (("Shift", "Alt"), ["Routes"], None),
                 (("Ctrl", "Alt"), ["Paint", "Icons"], "#ff5252"),
                 (("Ctrl", "Shift", "Alt"), ["Paint", "Icons", "Routes", "& everything else"], "#ffffff")]
        for keys, chips, outline in table:
            self.hold(*keys)
            p.wait(f"[...document.querySelectorAll('.hx-erase-chip.hx-lit')].length === {len(chips)}")
            got = self.lit()
            self.assertEqual([n for n, _c in got], chips, keys)
            self.assertEqual(p.eval("hexplore.hover.outlineColor()"), outline, keys)
            if outline:
                self.assertTrue(all(close_colors(css_color(c), outline, 2) for _n, c in got), (keys, got))
            self.let_go(*keys)
        p.wait("[...document.querySelectorAll('.hx-erase-chip.hx-lit')].length === 1")
        # The pointer: a dotted box.
        self.assertIn("url(", p.eval("getComputedStyle(hexplore.map.el).cursor"))

    def test_a_drag_is_one_undo_step(self):
        p = self.page
        hexes = self.mid_hexes(3)
        fill = self.on_engine(lambda e: e.doc.palette(e.doc.active_palette).swatches[0].fill)

        def paint(e):
            for h in hexes:
                e.doc.set_paint(h, fill)
            e.doc.seal_history()
        self.on_engine(paint)
        p.settle()
        undo = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        p.drag([self.center(h) for h in hexes])
        p.settle()
        self.assertEqual(self.on_engine(lambda e: [e.doc.cells[h].paint if h in e.doc.cells else None for h in hexes]),
                         [None, None, None])
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), undo + 1)
        self.assertEqual(self.undo_label(), "Erase")

    def test_shift_takes_the_hexs_own_icons(self):
        p = self.page
        h = self.mid_hexes(1)[0]
        fill = self.on_engine(lambda e: e.doc.palette(e.doc.active_palette).swatches[0].fill)

        def stamp(e):
            e.doc.set_paint(h, fill)
            e.doc.place_icon([h], e.doc.palette_icon("p_star"))
            e.doc.seal_history()
        self.on_engine(stamp)
        p.settle()
        bits = self.hold("Shift")
        x, y = self.center(h)
        p.move(x, y, mods=bits)
        p.press(x, y, mods=bits)
        p.release_mouse(x, y, mods=bits)
        self.let_go("Shift")
        p.settle()
        self.assertEqual(self.on_engine(lambda e: (len(e.doc.cells[h].icons), e.doc.cells[h].paint)), (0, fill))
        self.assertEqual(self.undo_label(), "Erase icons")

    def test_alt_lights_a_route_and_a_click_deletes_it(self):
        p = self.page
        hexes = self.mid_hexes(4)
        pid = self.on_engine(lambda e: e.doc.draw_path("through", hexes, "ps_road"))
        sheet = self.on_engine(lambda e: e.doc.sheet.key)
        p.settle()
        bits = self.hold("Alt")
        (ax, ay), (bx, by) = self.center(hexes[1]), self.center(hexes[2])
        x, y = ax + (bx - ax) * 0.3, ay + (by - ay) * 0.3
        p.move(x, y, mods=bits)
        p.wait(f"hexplore.routeTool.lit && hexplore.routeTool.lit.id === {json.dumps(pid)}")
        self.assertEqual(p.eval("hexplore.routeTool.lit.color"), "#ff8a80")
        self.assertIsNone(p.eval("hexplore.hover.outlineColor()"))
        p.press(x, y, mods=bits)
        p.release_mouse(x, y, mods=bits)
        p.settle()
        self.assertNotIn(pid, self.on_engine(lambda e: set(e.doc.paths)))
        self.assertEqual(self.undo_label(), "Delete route")
        # Alt+click didn't show the next smaller Scale.
        self.assertEqual(self.on_engine(lambda e: e.doc.sheet.key), sheet)
        self.let_go("Alt")
        p.wait("!hexplore.routeTool.lit")

    def test_alt_drag_erases_the_sections_crossed(self):
        p = self.page
        hexes = self.mid_hexes(4)
        pid = self.on_engine(lambda e: e.doc.draw_path("through", hexes, "ps_road"))
        p.settle()
        (ax, ay), (bx, by) = self.center(hexes[1]), self.center(hexes[2])
        mx, my = (ax + bx) / 2, (ay + by) / 2
        size = p.eval("hexplore.map.size")
        bits = self.hold("Alt")
        tiles = p.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]")
        p.move(mx, my - size, mods=bits)
        p.press(mx, my - size, mods=bits)
        p.move(mx, my, buttons=1, mods=bits)
        p.move(mx, my + size, buttons=1, mods=bits)
        # The section crossed is marked in the erase salmon on the marks canvas.
        p.wait("!!hexplore.eraseTool.marked && hexplore.eraseTool.marked.strokes.length === 1")
        self.assertEqual(p.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]"), tiles)
        p.release_mouse(mx, my + size, mods=bits)
        self.let_go("Alt")
        p.settle()
        lens = self.on_engine(lambda e: sorted(len(q.points) for q in e.doc.paths.values()))
        self.assertEqual(lens, [2, 2])
        self.assertEqual(self.undo_label(), "Erase route sections")
        self.assertFalse(p.eval("!!hexplore.eraseTool.marked"))

    def test_make_inherited_icons_permanent(self):
        from hexmap.tool_words import LEGEND_TIPS
        p = self.page
        box = ".hx-erase-keep"
        p.click_element(box)
        p.wait(f"document.querySelector('{box}').getAttribute('aria-checked') === 'false'")
        self.assertFalse(self.on_engine(lambda e: e.settings.get("keep_inherited_icons")))
        # The lit Icons chip's tooltip says inherited icons go too.
        self.hold("Shift")
        p.wait("hexplore.eraseTool.mode().icons")
        self.assertEqual(p.eval("document.querySelector('.hx-erase-chip[data-chip=Icons]').hxTip()"),
                         LEGEND_TIPS["Icons+"])
        self.let_go("Shift")
        p.wait("!hexplore.eraseTool.mode().icons")
        self.assertEqual(p.eval("document.querySelector('.hx-erase-chip[data-chip=Icons]').hxTip()"),
                         LEGEND_TIPS["Icons"])
        p.click_element(box)
        p.wait(f"document.querySelector('{box}').getAttribute('aria-checked') === 'true'")
        self.assertTrue(self.on_engine(lambda e: e.settings.get("keep_inherited_icons")))


class Step1306PortalToolTest(ToolCase):
    """13.06: the Portal Tool: its row, two clicks (the first hex marked, the line to the
    pointer, one undo step), Esc, across Levels, the marker window."""

    tool_key = "e"
    tool = "link"

    def row_sel(self):
        return ".hx-tool-row[data-tool=link]"

    def test_the_row(self):
        from hexmap.tool_words import WAY_TIPS
        p = self.page
        row = self.row_sel()
        self.assertEqual(p.eval(f"[...document.querySelectorAll('{row} .hx-portal-way')].map(b => [b.textContent, b.getAttribute('aria-checked')])"),
                         [["Two-way", "true"], ["One-way", "false"]])
        self.assertEqual(p.eval(f"document.querySelector('{row} .hx-portal-way[data-one-way=\"1\"]').hxTip"), WAY_TIPS[True])
        self.assertEqual(p.eval(f"document.querySelector('{row} .hx-portal-marker-label').textContent"), "Marker")
        self.assertEqual(self.rect(f"{row} .hx-portal-chip")[2:], [40, 24])
        # Random hues: three markers in the chip, the first sky blue.
        x, y, w, h = self.rect(f"{row} .hx-portal-chip")
        shot = png_pixels(p.screenshot(whole=True))
        self.assertTrue(close_colors(pixel(shot, int(x + w / 6), int(y + h / 2)), "#4fc3f7", 30))
        self.assertTrue(close_colors(pixel(shot, int(x + w / 2), int(y + h / 2)), "#f48fb1", 30))
        p.click_element(f"{row} .hx-portal-way[data-one-way=\"1\"]")
        p.wait("hexplore.portalTool.data.oneWay === true")
        self.assertTrue(self.on_engine(lambda e: e.settings.get("link_one_way")))
        self.assertEqual(p.eval("hexplore.hover.outlineColor()"), "#ffffff")
        self.assertIn("url(", p.eval("getComputedStyle(hexplore.map.el).cursor"))

    def test_two_clicks_make_a_portal(self):
        p = self.page
        a, b = self.mid_hexes(4)[0], self.mid_hexes(4)[3]
        layer = self.on_engine(lambda e: e.doc.sheet.layer)
        p.click(*self.center(a))
        p.wait("!!(hexplore.portalTool.data.start)")
        p.settle()
        self.assertTrue(p.eval("document.querySelector('.hx-status-left').textContent").startswith("Portal from "))
        # The first hex's dot, in the accent color; the line follows the pointer, and the
        # map isn't drawn again.
        tiles = p.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]")
        accent = p.eval("getComputedStyle(document.documentElement).getPropertyValue('--hx-accent').trim()")
        p.move(*self.center(b))
        p.settle()
        self.assertTrue(close_colors(p.pixel(*[int(round(v)) for v in self.center(a)]), accent, 30))
        (ax, ay), (bx, by) = self.center(a), self.center(b)
        on_line = [p.pixel(int(round(ax + (bx - ax) * t)), int(round(ay + (by - ay) * t)))
                   for t in [i / 40 for i in range(8, 32)]]
        self.assertTrue(any(close_colors(c, accent, 30) for c in on_line))
        self.assertEqual(p.eval("[hexplore.map.stats.tiles, hexplore.map.stats.regions]"), tiles)
        p.click(*self.center(b))
        p.wait("!hexplore.portalTool.data.start")
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.link_between((layer, a), (layer, b)).way), "both")
        self.assertTrue(p.eval("document.querySelector('.hx-status-left').textContent").startswith("Portal between "))
        self.assertEqual(self.undo_label(), "Make portal")

    def test_esc_cancels(self):
        p = self.page
        a, b = self.mid_hexes(3)[0], self.mid_hexes(3)[2]
        p.click(*self.center(a))
        p.wait("!!(hexplore.portalTool.data.start)")
        p.key("Escape")
        p.wait("!hexplore.portalTool.data.start")
        p.click(*self.center(b))
        p.wait("!!(hexplore.portalTool.data.start)")
        self.assertEqual(p.eval("hexplore.portalTool.data.start.h"), list(b))
        self.assertEqual(self.on_engine(lambda e: sum(len(c.links) for _l, _h, c in e.doc.all_layer_cells())), 0)
        # Another tool forgets it too.
        p.key("1")
        p.wait("!hexplore.portalTool.data.start")

    def test_across_levels(self):
        p = self.page

        def two(e):
            e.doc.add_level("Caves", len(e.doc.levels))
            e.doc.seal_history()
            return [lv.id for lv in e.doc.levels]
        ids = self.on_engine(two)
        p.settle()
        p.eval(f"hexplore.link.request('level.show', {{level: {json.dumps(ids[0])}}})")
        p.settle()
        a = self.mid_hexes(1)[0]
        p.click(*self.center(a))
        p.wait("!!(hexplore.portalTool.data.start)")
        p.eval(f"hexplore.link.request('level.show', {{level: {json.dumps(ids[1])}}})")
        p.wait("hexplore.portalTool.data.start && hexplore.portalTool.data.start.other")
        self.assertEqual(p.eval("hexplore.portalTool.data.start.from"), "from " + self.on_engine(lambda e: e.doc.level(ids[0]).name))
        p.settle()
        p.click(*self.center(a))
        p.wait("!hexplore.portalTool.data.start")
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.link_between(((ids[0], 0), a), ((ids[1], 0), a)).way), "both")

    def test_the_marker_window(self):
        from hexmap.tool_words import MARKER_DEFAULT_NOTE, MARKER_DEFAULT_TITLE
        p = self.page
        p.click_element(f"{self.row_sel()} .hx-portal-chip")
        p.wait("!!document.querySelector('.hx-dialog .hx-marker-grid')")
        self.assertEqual(p.eval("document.querySelector('.hx-dialog-title').textContent"), MARKER_DEFAULT_TITLE)
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-marker-label')].map(e => e.textContent)"), ["Shape", "Color"])
        self.assertEqual(p.eval("document.querySelector('.hx-marker-shape').textContent"), "Circle")
        self.assertEqual(p.eval("document.querySelector('.hx-marker-code').textContent"), "a new hue each time")
        self.assertEqual(p.eval("document.querySelector('.hx-marker-random').getAttribute('aria-checked')"), "true")
        self.assertEqual(p.eval("document.querySelector('.hx-marker-note').textContent"), MARKER_DEFAULT_NOTE)
        self.assertEqual(p.eval("[...document.querySelectorAll('.hx-dialog-buttons .hx-button')].map(b => b.textContent)"), ["OK", "Cancel"])
        # The shape from its dropdown; random hues off; a color from the chooser.
        p.click_element(".hx-marker-shape")
        p.wait("!!document.querySelector('.hx-menu')")
        self.menu_item("Star")
        p.wait("document.querySelector('.hx-marker-shape').textContent === 'Star'")
        p.click_element(".hx-marker-random")
        p.wait("document.querySelector('.hx-marker-code').textContent === '#4fc3f7'")
        p.eval("(() => { const i = document.querySelector('.hx-marker-picker'); i.value = '#ff0000'; i.dispatchEvent(new Event('input')); })()")
        p.wait("document.querySelector('.hx-marker-code').textContent === '#ff0000'")
        p.settle()
        x, y, w, h = self.rect(".hx-marker-preview")
        shot = png_pixels(p.screenshot(whole=True))
        self.assertTrue(close_colors(pixel(shot, int(x + w / 2), int(y + h / 2)), "#ff0000", 30))
        p.click_element(".hx-dialog-buttons .hx-main")
        p.wait("!document.querySelector('.hx-dialog')")
        p.wait("hexplore.portalTool.data.marker.shape === 'star'")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("link_marker")),
                         {"shape": "star", "color": "#ff0000", "random": False})
        p.settle()
        x, y, w, h = self.rect(f"{self.row_sel()} .hx-portal-chip")
        shot = png_pixels(p.screenshot(whole=True))
        self.assertTrue(close_colors(pixel(shot, int(x + w / 2), int(y + h / 2)), "#ff0000", 30))
        # Cancel changes nothing.
        p.click_element(f"{self.row_sel()} .hx-portal-chip")
        p.wait("!!document.querySelector('.hx-dialog .hx-marker-grid')")
        p.key("Escape")
        p.wait("!document.querySelector('.hx-dialog')")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("link_marker"))["shape"], "star")


class Step1307PreviewCardTest(ToolCase):
    """13.07: the preview card on the Swatch Tool's strip: after the tooltip delay, beside
    the swatch, in place of its tooltip; open while the pointer is on the swatch or the
    card, closed when it leaves both; the folds clicked and remembered; its lines for a
    swatch, a photo swatch, Air and Void; its large hex drawn with the map's drawing."""

    tool_key = "2"
    tool = "paint"

    def chip(self, name):
        sid = self.on_engine(lambda e: next(s.id for s in e.doc.palette("pal_terrain").swatches
                                            if s.name == name))
        return f".hx-chip[data-swatch={sid}]"

    def rest_on(self, sel):
        # In view in the strip (the mode switch, 14.09, leaves it less room).
        self.page.eval(f"document.querySelector({json.dumps(sel)}).scrollIntoView("
                       "{block: 'nearest', inline: 'nearest'})")
        self.page.settle()
        x, y, w, h = self.rect(sel)
        self.page.move(x + w / 2, y + h / 2, origin=(0, 0))
        return x, y, w, h

    def test_the_card_opens_after_the_delay(self):
        from hexmap import describe
        p = self.page
        sel = self.chip("badlands")
        t0 = time.time()
        self.rest_on(sel)
        time.sleep(0.3)
        self.assertIsNone(p.eval("hexplore.card.shown()"), "not before the delay")
        p.wait("hexplore.card.shown() !== null", timeout=3)
        self.assertGreaterEqual(time.time() - t0, 0.55)
        got = p.eval("hexplore.card.shown()")
        want = self.on_engine(lambda e: describe.swatch_card(
            e.doc, "pal_terrain", next(s for s in e.doc.palette("pal_terrain").swatches if s.name == "badlands")))
        self.assertEqual(got["title"], "badlands (#b8643f)")
        self.assertEqual([(s["title"], s["lines"]) for s in got["sections"]],
                         [(s["title"].upper(), s["lines"]) for s in want["sections"]])
        self.assertEqual(got["sections"][0]["lines"][:1], ["biome > badlands  [color: badlands (Terrain & Biomes)]"])
        self.assertIn("Elevation: 1", got["sections"][0]["lines"])
        self.assertEqual(got["sections"][1]["lines"], ["badlands (from badlands)"])
        # Beside the swatch (under it), about 300 px wide; no tooltip; the status bar line.
        x, y, w, h = self.rect(sel)
        self.assertAlmostEqual(got["rect"]["top"], y + h + 4, delta=1)
        self.assertEqual(round(got["rect"]["width"]), 300)
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))
        self.assertIn("badlands", p.eval("document.querySelector('.hx-status-left').textContent"))
        # The large hex: the swatch's color, with its pattern, drawn with the map's code.
        r = self.rect(".hx-card .hx-card-hex")
        self.assertAlmostEqual(r[3], 232, delta=1)
        shot = png_pixels(p.screenshot(whole=True))
        cx, cy = int(r[0] + r[2] / 2), int(r[1] + r[3] / 2)
        colors = {pixel(shot, cx + dx, cy + dy) for dx in range(-60, 61, 6) for dy in range(-60, 61, 6)}
        self.assertTrue(any(close_colors(c, "#b8643f", 6) for c in colors))
        self.assertGreater(len(colors), 3, "the pattern shows on it")

    def test_open_while_on_the_card_closed_after_both(self):
        p = self.page
        self.rest_on(self.chip("forest"))
        p.wait("hexplore.card.shown() !== null", timeout=3)
        r = p.eval("hexplore.card.shown().rect")
        # Onto the card (across the gap): it stays.
        p.move(r["left"] + 40, r["top"] + 2, origin=(0, 0))
        p.move(r["left"] + 60, r["top"] + 80, origin=(0, 0))
        time.sleep(0.5)
        self.assertIsNotNone(p.eval("hexplore.card.shown()"))
        # Off both: it closes.
        p.move(r["left"] + 60, r["bottom"] + 120, origin=(0, 0))
        p.wait("hexplore.card.shown() === null", timeout=2)
        # Another swatch: its own card, after the delay again.
        self.rest_on(self.chip("desert"))
        p.wait("hexplore.card.shown() !== null && hexplore.card.shown().title.startsWith('desert')", timeout=3)
        # A press closes it, as a tooltip.
        p.eval("document.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true})); true")
        p.wait("hexplore.card.shown() === null", timeout=2)

    def test_the_folds_are_remembered(self):
        p = self.page
        self.rest_on(self.chip("forest"))
        p.wait("hexplore.card.shown() !== null", timeout=3)
        r = self.rect(".hx-card-section[data-section=tags] .hx-card-fold")
        p.move(r[0] + 20, r[1] + r[3] / 2, origin=(0, 0))
        p.eval("document.querySelector('.hx-card-section[data-section=tags] .hx-card-fold').click(); true")
        p.wait("hexplore.card.shown() && hexplore.card.shown().sections[0].folded")
        self.assertFalse(p.eval("hexplore.card.shown().sections[1].folded"))
        p.wait("(hexplore.frame.ctx.settings().screen_card_folds || []).includes('tags')")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("screen_card_folds")), ["tags"])
        # Still open (the pointer is on the card); another card opens folded the same.
        self.assertIsNotNone(p.eval("hexplore.card.shown()"))
        p.move(10, 700, origin=(0, 0))
        p.wait("hexplore.card.shown() === null", timeout=2)
        self.rest_on(self.chip("desert"))
        p.wait("hexplore.card.shown() !== null", timeout=3)
        self.assertEqual([s["folded"] for s in p.eval("hexplore.card.shown().sections")], [True, False])
        p.eval("document.querySelector('.hx-card-section[data-section=tags] .hx-card-fold').click(); true")
        p.wait("!(hexplore.frame.ctx.settings().screen_card_folds || []).includes('tags')")

    def test_air_void_and_a_photo(self):
        p = self.page
        self.rest_on(".hx-chip[data-kind=air]")
        p.wait("hexplore.card.shown() !== null", timeout=3)
        self.assertEqual(p.eval("hexplore.card.shown()")["title"], "Air")
        self.assertEqual(p.eval("hexplore.card.shown()")["sections"], [])
        self.assertTrue(p.eval("!!document.querySelector('.hx-card .hx-card-symbol[data-icon=air]')"))
        p.move(10, 700, origin=(0, 0))
        p.wait("hexplore.card.shown() === null", timeout=2)
        self.rest_on(".hx-chip[data-kind=void]")
        p.wait("hexplore.card.shown() !== null && hexplore.card.shown().title === 'Void'", timeout=3)
        p.move(10, 700, origin=(0, 0))
        p.wait("hexplore.card.shown() === null", timeout=2)

        def photo(e):
            from hexmap.photos import PhotoFill
            import helpers as h
            d = e.doc
            d.assets["assets/photos/p1.png"] = h.tiny_png(8, 8, (200, 120, 40))
            pid = d.create_palette("Mine")
            d.add_swatch(pid, PhotoFill("p1.png", avg="#808080"), "my photo", tags=["t_forest"])
            d.seal_history()
            return pid
        self.on_engine(photo)
        p.settle()
        p.wait("!!document.querySelector('.hx-chip[data-kind=photo]')")
        p.settle()
        self.rest_on(".hx-chip[data-kind=photo]")
        p.wait("hexplore.card.shown() !== null", timeout=3)
        got = p.eval("hexplore.card.shown()")
        self.assertEqual(got["title"], "my photo (photo)")
        self.assertTrue(got["sections"][0]["lines"][0].startswith("biome > forest  [color: my photo (Mine)]"))
        p.settle()
        r = self.rect(".hx-card .hx-card-hex")
        shot = png_pixels(p.screenshot(whole=True))
        cx, cy = int(r[0] + r[2] / 2), int(r[1] + r[3] / 2)
        colors = {pixel(shot, cx + dx, cy + dy) for dx in range(-40, 41, 8) for dy in range(-40, 41, 8)}
        self.assertTrue(any(close_colors(c, "#c87828", 4) for c in colors), colors)


class Step1308IconCardTest(ToolCase):
    """13.08: the preview card on the Icon Tool's strip: a landmark on its hex, its tags
    and icons; no tooltip."""

    tool_key = "3"
    tool = "stamp"

    def test_a_landmark_card(self):
        p = self.page
        p.eval("hexplore.link.request('icon_palette', {id: 'ipal_where_people_live'}); true")
        p.wait("hexplore.iconTool.strip && hexplore.iconTool.strip.active === 'ipal_where_people_live'")
        p.settle()
        sel = ".hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon=p_landmark_castle]"
        p.eval(f"hexplore.iconTool.stripRow.show(+document.querySelector('{sel}').dataset.index); true")
        p.settle()
        x, y, w, h = self.rect(sel)
        p.move(x + w / 2, y + h / 2, origin=(0, 0))
        p.wait("hexplore.card.shown() !== null", timeout=3)
        got = p.eval("hexplore.card.shown()")
        self.assertEqual(got["title"], "castle")
        self.assertEqual([(s["title"], s["lines"]) for s in got["sections"]],
                         [("INHERITED TAGS & FIELDS", ["landmark > castle  [icon: castle (Where People Live)]"]),
                          ("INHERITED ICONS", ["castle"])])
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))
        self.assertIn("castle", p.eval("document.querySelector('.hx-status-left').textContent"))
        # The landmark magnified on its light hex, in its own ink.
        p.settle()
        r = self.rect(".hx-card .hx-card-hex")
        shot = png_pixels(p.screenshot(whole=True))
        cx, cy = int(r[0] + r[2] / 2), int(r[1] + r[3] / 2)
        colors = {pixel(shot, cx + dx, cy + dy) for dx in range(-80, 81, 2) for dy in range(-80, 81, 4)}
        self.assertTrue(any(close_colors(c, "#dcd6c8", 4) for c in colors))
        self.assertTrue(any(close_colors(c, "#1a1a1a", 12) for c in colors))


class Step1308RouteCardTest(ToolCase):
    """13.08: the preview card on the Route Tool's strip: a stretch of the route in its
    style through three hexes; no tooltip."""

    tool_key = "w"
    tool = "path"

    def test_a_route_style_card(self):
        p = self.page
        sel = ".hx-tool-row[data-tool=path] .hx-route-chip[data-style=ps_road]"
        p.wait(f"!!document.querySelector('{sel}')")
        p.eval(f"hexplore.routeTool.stripRow.show(+document.querySelector('{sel}').dataset.index); true")
        p.settle()
        x, y, w, h = self.rect(sel)
        p.move(x + w / 2, y + h / 2, origin=(0, 0))
        p.wait("hexplore.card.shown() !== null", timeout=3)
        got = p.eval("hexplore.card.shown()")
        self.assertEqual((got["title"], got["sections"]), ("Road", []))
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))
        p.settle()
        r = self.rect(".hx-card .hx-card-route")
        self.assertEqual(r[2:], [280, 150])
        road = self.on_engine(lambda e: e.doc.path_style("ps_road").color)
        shot = png_pixels(p.screenshot(whole=True))
        seen = {pixel(shot, int(r[0]) + dx, int(r[1]) + dy) for dx in range(10, 270, 3) for dy in range(10, 140, 3)}
        self.assertTrue(any(close_colors(c, road, 10) for c in seen), (road, seen))


class Step1309HoldSpaceTest(ToolCase):
    """13.09: holding Space freezes every hover effect: the outline, the hover window and
    the status bar keep their hex; map clicks do nothing; the lit route, the Portal Tool's
    line and an open preview card stay; no new card or tooltip opens; controls and folds
    still click; panning works; repeats are ignored; letting go, or the window losing
    the focus, catches up; a space typed in a text box; a changed key works the same."""

    tool_key = "1"
    tool = "select"

    def space(self, down, repeat=False, key=" ", code="Space", vk=32):
        self.page.send("Input.dispatchKeyEvent", {
            "type": "keyDown" if down else "keyUp", "key": key, "code": code,
            "windowsVirtualKeyCode": vk, "autoRepeat": repeat,
            **({"text": key} if down and key == " " else {})})

    def frozen(self):
        return self.page.eval("hexplore.freeze.on")

    def test_the_map_and_the_hover_window_keep_their_hex(self):
        p = self.page
        a, b = self.mid_hexes(4)[0], self.mid_hexes(4)[3]
        p.move(*self.center(a))
        p.wait(f"hexplore.hover.content && hexplore.hover.content.h && hexplore.hover.content.h[0] === {a[0]} && hexplore.hover.content.h[1] === {a[1]}")
        status = p.eval("document.querySelector('.hx-status-left').textContent")
        sel = p.eval("hexplore.select.hexes ? [...hexplore.select.hexes] : null")
        self.space(True)
        p.wait("hexplore.freeze.on")
        p.move(*self.center(b))
        p.settle()
        self.assertEqual(p.eval("hexplore.map.hovered"), list(a))
        self.assertEqual(p.eval("hexplore.hover.content.h"), list(a))
        self.assertEqual(p.eval("document.querySelector('.hx-status-left').textContent"), status)
        # Off the map: still the hex.
        p.move(5, 300, origin=(0, 0))
        p.settle()
        self.assertEqual(p.eval("hexplore.map.hovered"), list(a))
        self.assertEqual(p.eval("hexplore.hover.content.h"), list(a))
        # A click on the map does nothing.
        p.click(*self.center(b))
        p.settle()
        self.assertEqual(p.eval("hexplore.select.hexes ? [...hexplore.select.hexes] : null"), sel)
        # The hover window's fold rows can be clicked, and it keeps its hex.
        fold = ".hx-hover-float .hx-hover-fold"
        p.wait(f"!!document.querySelector('{fold}')")
        before = p.eval("hexplore.frame.ctx.settings().hover_folds || []")
        fx, fy, fw, fh = self.rect(fold)
        p.move(fx + 20, fy + fh / 2, origin=(0, 0))
        p.press(fx + 20, fy + fh / 2, origin=(0, 0))
        p.release_mouse(fx + 20, fy + fh / 2, origin=(0, 0))
        p.wait(f"JSON.stringify(hexplore.frame.ctx.settings().hover_folds || []) !== {json.dumps(json.dumps(before))}")
        self.assertEqual(p.eval("hexplore.hover.content.h"), list(a))
        # Panning still works; the outline stays on its hex.
        ox = p.eval("hexplore.map.ox")
        x, y = self.center(b)
        p.press(x, y, button="right")
        p.move(x + 30, y, buttons=2)
        p.release_mouse(x + 30, y, button="right")
        p.settle()
        self.assertAlmostEqual(p.eval("hexplore.map.ox"), ox + 30, delta=1)
        self.assertEqual(p.eval("hexplore.map.hovered"), list(a))
        # Letting go: the hex under the pointer at once.
        p.move(*self.center(b))
        self.space(False)
        p.wait("!hexplore.freeze.on")
        p.wait(f"hexplore.map.hovered && hexplore.map.hovered[0] === {b[0]} && hexplore.map.hovered[1] === {b[1]}")
        p.wait(f"hexplore.hover.content.h && hexplore.hover.content.h[0] === {b[0]}")

    def test_repeats_blur_and_a_text_box(self):
        p = self.page
        self.space(True)
        for _ in range(5):
            self.space(True, repeat=True)
        p.wait("hexplore.freeze.on")
        self.assertTrue(p.eval("document.body.classList.contains('hx-frozen')"))
        p.eval("window.dispatchEvent(new Event('blur')); true")
        p.wait("!hexplore.freeze.on")
        self.space(False)
        # In a text box Space types a space and freezes nothing.
        p.eval("(hexplore.messageBox('Rename route', 'Route name (empty: none):', [{label: 'OK', value: true, main: true}, {label: 'Cancel', value: null, cancel: true}], {entry: 'ab'}), 1)")
        p.wait("document.activeElement && document.activeElement.classList.contains('hx-dialog-entry')")
        p.eval("document.activeElement.setSelectionRange(2, 2); true")
        self.space(True)
        self.space(False)
        p.wait("document.activeElement.value === 'ab '")
        self.assertFalse(self.frozen())
        p.key("Escape")
        p.wait("!document.querySelector('.hx-dialog')")

    def test_a_changed_key_works_the_same(self):
        p = self.page

        def change(e):
            e.settings.set("shortcuts", {"view.freeze_hover": ["f"]})
            for s in e.screens.values():
                s.needs_snapshot = True
        self.on_engine(change)
        p.eval("hexplore.link.request('ping'); true")
        p.wait("JSON.stringify(hexplore.keys.keys['view.freeze_hover']) === '[\"f\"]'")
        self.space(True)
        self.space(False)
        self.assertFalse(self.frozen())
        self.space(True, key="f", code="KeyF", vk=70)
        p.wait("hexplore.freeze.on")
        self.space(False, key="f", code="KeyF", vk=70)
        p.wait("!hexplore.freeze.on")


class Step1309HoldSpaceToolsTest(ToolCase):
    """13.09 with the tools: the lit route, the Portal Tool's line and a preview card stay
    while Space is held; no new card or tooltip opens; a card's folds still click."""

    tool_key = "w"
    tool = "path"

    def space(self, down):
        self.page.send("Input.dispatchKeyEvent", {
            "type": "keyDown" if down else "keyUp", "key": " ", "code": "Space",
            "windowsVirtualKeyCode": 32, **({"text": " "} if down else {})})

    def test_the_lit_route_stays(self):
        p = self.page
        hexes = self.mid_hexes(4)
        pid = self.on_engine(lambda e: e.doc.draw_path("through", hexes, "ps_road"))
        p.settle()
        (ax, ay), (bx, by) = self.center(hexes[1]), self.center(hexes[2])
        p.move(ax + (bx - ax) * 0.3, ay + (by - ay) * 0.3)
        p.wait(f"hexplore.routeTool.lit && hexplore.routeTool.lit.id === {json.dumps(pid)}")
        self.space(True)
        p.wait("hexplore.freeze.on")
        p.move(ax, ay + 200)
        p.settle()
        time.sleep(0.2)
        self.assertEqual(p.eval("hexplore.routeTool.lit && hexplore.routeTool.lit.id"), pid)
        self.space(False)
        p.wait("!hexplore.routeTool.lit")

    def test_the_portal_line_stays_on_its_spot(self):
        p = self.page
        p.key("e")
        p.wait("hexplore.frame.tool === 'link'")
        a, b, c = self.mid_hexes(5)[0], self.mid_hexes(5)[2], self.mid_hexes(5)[4]
        p.click(*self.center(a))
        p.wait("!!hexplore.portalTool.data.start")
        p.move(*self.center(b))
        p.settle()
        self.space(True)
        p.wait("hexplore.freeze.on")
        p.move(*self.center(c))
        p.settle()
        got = p.eval("hexplore.map.hoverPoint()")
        self.assertAlmostEqual(got[0], self.center(b)[0], delta=1.5)
        # Panned: the end stays on its spot of the map.
        x, y = self.center(c)
        p.press(x, y, button="right")
        p.move(x + 40, y + 20, buttons=2)
        p.release_mouse(x + 40, y + 20, button="right")
        p.settle()
        got = p.eval("hexplore.map.hoverPoint()")
        self.assertAlmostEqual(got[0], self.center(b)[0], delta=1.5)
        self.assertAlmostEqual(got[1], self.center(b)[1], delta=1.5)
        # A click on the map makes no portal.
        p.click(*self.center(c))
        p.settle()
        self.assertTrue(p.eval("!!hexplore.portalTool.data.start"))
        self.space(False)
        p.wait("!hexplore.freeze.on")
        got = p.eval("hexplore.map.hoverPoint()")
        self.assertEqual(got, p.eval("hexplore.map.pointer"))

    def test_a_card_stays_and_nothing_new_opens(self):
        p = self.page
        p.key("2")
        p.wait("hexplore.frame.tool === 'paint'")
        sel = ".hx-tool-row[data-tool=paint] .hx-chip[data-kind=color][data-index='2']"
        p.wait(f"!!document.querySelector(\"{sel}\")")
        p.settle()
        time.sleep(0.3)   # the row settles after the tool changes
        x, y, w, h = self.rect(sel)
        p.move(x + w / 2, y + h / 2, origin=(0, 0))
        p.wait("hexplore.card.shown() !== null", timeout=3)
        self.space(True)
        p.wait("hexplore.freeze.on")
        # Away from both: it stays; onto another chip: no new card; onto a button: no
        # tooltip.
        p.move(x + w / 2, y + 400, origin=(0, 0))
        title = p.eval("hexplore.card.shown().title")
        time.sleep(0.4)
        self.assertEqual(p.eval("hexplore.card.shown().title"), title)
        other = ".hx-tool-row[data-tool=paint] .hx-chip[data-kind=color][data-index='3']"
        ox, oy, ow, oh = self.rect(other)
        p.move(ox + ow / 2, oy + oh / 2, origin=(0, 0))
        time.sleep(0.9)
        self.assertEqual(p.eval("hexplore.card.shown().title"), title)
        # Its folds can still be clicked.
        fx, fy, fw, fh = self.rect(".hx-card .hx-card-fold")
        for _ in range(2):
            p.move(fx + 20, fy + fh / 2, origin=(0, 0))
            p.press(fx + 20, fy + fh / 2, origin=(0, 0))
            p.release_mouse(fx + 20, fy + fh / 2, origin=(0, 0))
            p.settle()
        self.assertFalse(p.eval("hexplore.card.shown().sections[0].folded"))
        self.assertEqual(p.eval("hexplore.frame.ctx.settings().screen_card_folds"), [])
        bx, by, bw, bh = self.rect(".hx-toolbar button[data-tool=select]")
        p.move(bx + bw / 2, by + bh / 2, origin=(0, 0))
        time.sleep(0.9)
        self.assertIsNone(p.eval("hexplore.frame.tips.shown()"))
        self.space(False)
        p.wait("!hexplore.freeze.on")
        p.wait("hexplore.card.shown() === null", timeout=2)


class Step1302LandmarksTest(ToolCase):
    """13.02: the landmark palettes in the Icon Tool, their chips on a light hex, a
    landmark stamped and drawn, on pointy-top and flat-top maps."""

    tool_key = "3"
    tool = "stamp"
    pointy = True

    def prepare(self, e):
        from hexmap.model import GridSpec
        if not self.pointy:
            e.doc.new_map(GridSpec("Rectangle", False, 12, 9))
        self.hexes = list(e.doc.view_order)
        pal = e.doc.palette("pal_terrain")
        sw = next(s for s in pal.swatches if s.name == "desert")
        for h in self.hexes:   # landmarks have no paint of their own: the desert shows
            e.doc.set_paint(h, sw.fill, link=(pal.id, sw.id))

    def pick_palette(self, name):
        p = self.page
        p.click_element(".hx-tool-row[data-tool=stamp] .hx-combo")
        p.wait("!!document.querySelector('.hx-menu')")
        self.menu_item(name)
        p.wait(f"document.querySelector('.hx-tool-row[data-tool=stamp] .hx-combo-text')"
               f".textContent === {json.dumps(name)}")

    def test_the_three_palettes(self):
        from hexmap import patterns
        p = self.page
        pals = p.eval("hexplore.iconTool.strip.palettes.map(([, n]) => n)")
        i = pals.index("Underground Patterns")
        self.assertEqual(pals[i + 1:i + 4], ["Where People Live", "Wonders & Monuments",
                                             "Danger & Mystery"])
        for name, n in (("Where People Live", 12), ("Wonders & Monuments", 13),
                        ("Danger & Mystery", 12)):
            self.pick_palette(name)
            self.assertEqual(p.eval("hexplore.iconTool.items().length"), n)
        # Each chip: the light hex with the dark ink over it.
        r = self.rect(".hx-tool-row[data-tool=stamp] .hx-strip .hx-icon-chip")
        px = png_pixels(p.screenshot(whole=True))
        x0, y0 = int(r[0]), int(r[1])
        colors = {pixel(px, x0 + dx, y0 + dy) for dx in range(4, 20) for dy in range(4, 20)}
        self.assertTrue(any(close_colors(c, patterns.LANDMARK_CHIP, 10) for c in colors))
        self.assertTrue(any(close_colors(c, "#1a1a1a", 40) for c in colors))

    def test_a_landmark_stamped_and_drawn(self):
        p = self.page
        self.pick_palette("Danger & Mystery")
        p.click_element(".hx-tool-row[data-tool=stamp] .hx-icon-chip[data-icon=p_landmark_dark_tower]")
        p.wait("hexplore.iconTool.strip.stamp === 'p_landmark_dark_tower'")
        p.eval("hexplore.map.zoomTo(90, hexplore.map.cssW / 2, hexplore.map.cssH / 2); "
               "hexplore.map.endGlide(); true")
        p.settle()
        h = self.mid_hexes(1)[0]
        p.click(*self.center(h))
        p.settle()
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[h].icons[-1].link), "p_landmark_dark_tower")
        self.assertIn("t_landmark_dark_tower", self.on_engine(lambda e: e.doc.icon_tags(h)))
        p.move(5, 5)
        p.settle()
        x, y = self.center(h)
        size = p.eval("hexplore.map.size")
        # The tower's body, dark; a point beside it, the hex's own color.
        ux, uy = (0.0, -0.2) if self.pointy else (0.2 * math.sin(math.radians(30)),
                                                  -0.2 * math.cos(math.radians(30)))
        body = p.pixel(int(round(x + ux * size)), int(round(y + uy * size)))
        self.assertTrue(close_colors(body, "#1a1a1a", 30), body)
        beside = p.pixel(int(round(x + 0.6 * size)), int(round(y - 0.05 * size)))
        self.assertFalse(close_colors(beside, "#1a1a1a", 60), beside)


class Step1302FlatLandmarksTest(Step1302LandmarksTest):
    """13.02 on a flat-top map: the landmark turned with the hex."""

    pointy = False

    def test_the_three_palettes(self):
        """(The row is the same on flat-top maps.)"""


class Step13RestartTest(ToolCase):
    """The restart: quit and start again (a new engine on the same user_data), and the
    new screen remembers what Stage 13 keeps: Erase's box, Two-way or One-way, the marker
    new portals get, the route style picked, and the preview cards' folds."""

    tool_key = "1"
    tool = "select"

    restart = s12.Step1217RestartTest.restart
    request = s12.Step1217RestartTest.request

    def test_what_the_new_screen_remembers(self):
        p = self.page
        self.request("erase_keep", {"on": False})
        self.request("link_way", {"one_way": True})
        self.request("link_marker", {"shape": "star", "color": "#ff0000", "random": False})
        self.request("route_style", {"id": "ps_road"})
        self.request("setting", {"key": "screen_card_folds", "value": ["icons"]})
        p.wait("hexplore.portalTool.data.oneWay === true && hexplore.eraseTool.data.keep === false")

        p = self.restart()
        p.wait("!!hexplore.eraseTool.data && !!hexplore.portalTool.data && !!hexplore.routeTool.strip")
        self.assertFalse(p.eval("hexplore.eraseTool.data.keep"))
        self.assertEqual(p.eval("document.querySelector('.hx-erase-keep').getAttribute('aria-checked')"), "false")
        self.assertTrue(p.eval("hexplore.portalTool.data.oneWay"))
        self.assertEqual(p.eval("hexplore.portalTool.data.marker"), {"shape": "star", "color": "#ff0000", "random": False})
        self.assertEqual(p.eval("hexplore.routeTool.strip.style"), "ps_road")
        self.assertEqual(p.eval("hexplore.frame.ctx.settings().screen_card_folds"), ["icons"])
        with open(os.path.join(os.environ["HEXMAP_USER_DATA"], "settings.json"), encoding="utf-8") as f:
            raw = json.load(f)
        for key, value in (("keep_inherited_icons", False), ("link_one_way", True),
                           ("link_marker", {"shape": "star", "color": "#ff0000", "random": False}),
                           ("path_style", "ps_road"), ("screen_card_folds", ["icons"])):
            self.assertEqual(raw[key], value, key)


if __name__ == "__main__":
    unittest.main()
