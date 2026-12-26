"""The modes' rules, checked on the model alone (no tkinter): which edits each mode
allows, how the document refuses the rest, and undo across modes."""

import unittest

from helpers import doc_state as state, make_doc

from hexmap import modes
from hexmap.icons import Icon
from hexmap.model import (EDIT_CLEAR, EDIT_DETAILS, EDIT_GRID, EDIT_ICONS, EDIT_KINDS,
                          EDIT_LEVELS, EDIT_LIBRARY, EDIT_MOVE, EDIT_PAINT, EDIT_PALETTES,
                          EDIT_PATH_STYLES, EDIT_PATHS, EDIT_ICON_PALETTES, EDIT_PLAYER_VIEW,
                          EDIT_TAGS, EDIT_TOKENS, SCOPE_MAP, SWAP, EditBlocked, FieldDef,
                          GridSpec)
from hexmap.paths import BETWEEN, THROUGH, hex_corners, segments
from hexmap.sheets import SURFACE
from hexmap.photos import PhotoFill

# move: 8.13; paths: 9.12; tokens: 16.04
ANNOTATE_KINDS = {EDIT_PAINT, EDIT_TAGS, EDIT_DETAILS, EDIT_ICONS, EDIT_MOVE, EDIT_PATHS,
                  EDIT_TOKENS}


def photo():
    return PhotoFill("aaaa.png", "crop", avg="#336699")


# Every way the model can be edited, with the kind of edit it is. Each takes a
# prepared document (see Routes.prepare) and changes it.
ROUTES = [
    ("paint", EDIT_PAINT, lambda d: d.set_paint((5, 5), "#123456")),
    ("erase", EDIT_PAINT, lambda d: d.set_paint((0, 0), None, "Erase")),
    ("fill", EDIT_PAINT, lambda d: d.flood_fill((8, 8), "#abcdef")),
    ("adjust photo", EDIT_PAINT, lambda d: d.update_photo_paint([(1, 1)], {"scale": 2.0})),
    ("clear paint", EDIT_CLEAR, lambda d: d.clear_paint()),
    ("add tag", EDIT_TAGS, lambda d: d.assign_tag([(6, 6)], "t_desert")),
    ("remove tag", EDIT_TAGS, lambda d: d.unassign_tag([(2, 2)], "t_forest")),
    ("name", EDIT_DETAILS, lambda d: d.set_name([(2, 2)], "Elsewhere")),
    ("notes", EDIT_DETAILS, lambda d: d.set_notes([(2, 2)], "New notes")),
    ("attachment", EDIT_DETAILS, lambda d: d.set_attachment([(2, 2)], "https://example.com")),
    ("field", EDIT_DETAILS, lambda d: d.set_field([(3, 3)], "f_population", 9)),
    ("hex field", EDIT_DETAILS, lambda d: d.add_local_field([(2, 2)], FieldDef("f_x", "x"))),
    ("remove hex field", EDIT_DETAILS, lambda d: d.remove_local_field([(4, 4)], "f_loot")),
    ("place icon", EDIT_ICONS, lambda d: d.place_icon([(7, 7)], d.palette_icon("p_star"))),
    ("edit icon", EDIT_ICONS, lambda d: d.update_icons(d.icon_targets(*d._icon), {"rotation": 45})),
    ("reorder icons", EDIT_ICONS, lambda d: d.move_icon(d._icon[0], d._icon[1], 1)),
    ("remove icon", EDIT_ICONS, lambda d: d.remove_icons([d._icon])),
    ("move hexes", EDIT_MOVE, lambda d: d.move_hexes([(2, 2)], (1, 0))),
    ("swap hexes", EDIT_MOVE, lambda d: d.move_hexes([(2, 2)], (1, 1), SWAP)),
    ("draw path", EDIT_PATHS, lambda d: d.draw_path(THROUGH, [(1, 1), (2, 1)], "ps_road")),
    ("cut path", EDIT_PATHS,
     lambda d: d.cut_paths(segments(BETWEEN, d.paths[d._path].points)[:1])),
    ("rename path", EDIT_PATHS, lambda d: d.rename_path(d._path, "Silverrun")),
    ("restyle path", EDIT_PATHS, lambda d: d.restyle_path(d._path, "ps_stream")),
    ("delete path", EDIT_PATHS, lambda d: d.delete_path(d._path)),
    ("new path style", EDIT_PATH_STYLES, lambda d: d.create_path_style("Lava")),
    ("edit path style", EDIT_PATH_STYLES, lambda d: d.update_path_style(d._style, width=0.3)),
    ("rename path style", EDIT_PATH_STYLES, lambda d: d.rename_path_style(d._style, "Ash")),
    ("duplicate path style", EDIT_PATH_STYLES, lambda d: d.duplicate_path_style("ps_road")),
    ("delete path style", EDIT_PATH_STYLES, lambda d: d.delete_path_style(d._style)),
    ("save icon", EDIT_ICON_PALETTES, lambda d: d.save_icon_to_palette(Icon(shape="ring"), "R")),
    ("new icon palette", EDIT_ICON_PALETTES, lambda d: d.create_icon_palette("More")),
    ("rename icon palette", EDIT_ICON_PALETTES,
     lambda d: d.rename_icon_palette(d._icons, "Renamed")),
    ("edit palette icon", EDIT_ICON_PALETTES,
     lambda d: d.update_palette_icon(d._icons, d._palette_icon, {"rotation": 30})),
    ("delete icon palette", EDIT_ICON_PALETTES, lambda d: d.delete_icon_palette(d._icons)),
    ("new palette", EDIT_PALETTES, lambda d: d.create_palette("Another")),
    ("duplicate palette", EDIT_PALETTES, lambda d: d.duplicate_palette("pal_terrain")),
    ("rename palette", EDIT_PALETTES, lambda d: d.rename_palette(d._palette, "Renamed")),
    ("add swatch", EDIT_PALETTES, lambda d: d.add_swatch(d._palette, "#000000")),
    ("delete palette", EDIT_PALETTES, lambda d: d.delete_palette(d._palette)),
    ("new tag", EDIT_LIBRARY, lambda d: d.create_tag("ruins", None, SCOPE_MAP)),
    ("rename tag", EDIT_LIBRARY, lambda d: d.update_tag("t_forest", name="woods")),
    ("reorder tags", EDIT_LIBRARY, lambda d: d.move_tag("t_town", -1)),
    ("delete tag", EDIT_LIBRARY, lambda d: d.delete_tag("t_dungeon")),
    ("add tag to map", EDIT_LIBRARY, lambda d: d.include_in_map("t_tundra")),
    ("tag priority", EDIT_LIBRARY, lambda d: d.move_priority(d.priority[1], -1)),
    ("grid", EDIT_GRID, lambda d: d.set_grid(GridSpec("Hexagon", True, 16, 11, 4))),
    ("add level", EDIT_LEVELS, lambda d: d.add_level("Caves", 2)),
    ("rename level", EDIT_LEVELS, lambda d: d.rename_level(d._level, "Clouds")),
    ("move level", EDIT_LEVELS, lambda d: d.move_level(d._level, 1)),
    ("delete level", EDIT_LEVELS, lambda d: d.delete_level(d._level)),
    ("player view", EDIT_PLAYER_VIEW, lambda d: d.set_player_hide("routes", True)),
    ("place token", EDIT_TOKENS,
     lambda d: d.place_token("Guard", d.palette_icon("p_star"), (2, 2))),
]


def prepare():
    """A document with something of every kind on it, so every route has work to do."""
    d = make_doc()
    d.set_paint((0, 0), "#e57373")
    d.set_paint((1, 1), photo())
    d.assign_tag([(2, 2)], "t_forest")
    d.assign_tag([(3, 3)], "t_city")
    d.assign_tag([(9, 9)], "t_dungeon")
    d.add_local_field([(4, 4)], FieldDef("f_loot", "loot"))
    [(h, iid)] = d.place_icon([(5, 5)], d.palette_icon("p_star"))
    d.place_icon([(5, 5)], d.palette_icon("p_circle"))
    d._icon = (h, iid)
    d._icons, d._palette_icon = d.save_icon_to_palette(Icon(shape="square"), "Mine")
    d._palette = d.create_palette("Mine")
    d._level = d.add_level("Sky", 0)
    d.show_level(SURFACE)
    d._path = d.draw_path(BETWEEN, hex_corners((3, 3))[:4], "ps_river")
    d._style = d.create_path_style("Mine")
    d.mark_saved()
    return d


class PolicyTest(unittest.TestCase):
    def test_what_each_mode_allows(self):
        for kind in EDIT_KINDS:
            self.assertTrue(modes.allows(modes.PAINT, kind), kind)
            self.assertEqual(modes.allows(modes.ANNOTATE, kind), kind in ANNOTATE_KINDS, kind)
            self.assertFalse(modes.allows(modes.SHOWCASE, kind), kind)
        self.assertTrue(modes.allows(modes.PAINT, None), "unlabelled edits stay in Paint")
        self.assertFalse(modes.allows(modes.ANNOTATE, None))

    def test_tab_order_and_startup(self):
        self.assertEqual(modes.next_mode(modes.PAINT), modes.ANNOTATE)
        self.assertEqual(modes.next_mode(modes.ANNOTATE), modes.SHOWCASE)
        self.assertEqual(modes.next_mode(modes.SHOWCASE), modes.PAINT)
        self.assertEqual(modes.next_mode(modes.PAINT, -1), modes.SHOWCASE)
        self.assertEqual(modes.startup_mode("annotate"), modes.ANNOTATE)
        self.assertEqual(modes.startup_mode("showcase"), modes.PAINT, "never start full screen")
        self.assertEqual(modes.startup_mode(None), modes.PAINT)
        self.assertEqual(modes.startup_mode(42), modes.PAINT)

    def test_commands(self):
        for command in ("new", "open", "save", "save_as", "export", "undo", "redo"):
            self.assertFalse(modes.command_allowed(modes.SHOWCASE, command), command)
            self.assertTrue(modes.command_allowed(modes.ANNOTATE, command), command)
        self.assertTrue(modes.command_allowed(modes.SHOWCASE, "find"))

    def test_messages(self):
        self.assertIn("Esc", modes.blocked_message(modes.SHOWCASE, EDIT_PAINT))
        self.assertIn("Paint mode", modes.blocked_message(modes.ANNOTATE, EDIT_LIBRARY))
        self.assertIn("tag library", modes.blocked_message(modes.ANNOTATE, EDIT_LIBRARY))


class GuardTest(unittest.TestCase):
    def check_mode(self, mode):
        """Run every route in `mode`: allowed ones change the map and record a step of
        their kind; refused ones raise EditBlocked and change nothing at all."""
        for name, kind, route in ROUTES:
            d = prepare()
            d.permits = lambda k, m=mode: modes.allows(m, k)
            before = state(d)
            if modes.allows(mode, kind):
                route(d)
                self.assertNotEqual(state(d), before, f"{name} should work in {mode}")
                if kind != EDIT_GRID:   # grid changes aren't undo steps (S1-20)
                    self.assertEqual(d.next_undo().kind, kind, name)
            else:
                with self.assertRaises(EditBlocked, msg=f"{name} in {mode}") as caught:
                    route(d)
                self.assertEqual(caught.exception.kind, kind)
                self.assertEqual(state(d), before, f"refused {name} changed the map")
                self.assertFalse(d.dirty, f"refused {name} marked the map as changed")

    def test_showcase_refuses_every_edit(self):
        self.check_mode(modes.SHOWCASE)

    def test_annotate_allows_exactly_its_list(self):
        self.check_mode(modes.ANNOTATE)

    def test_paint_allows_everything(self):
        self.check_mode(modes.PAINT)

    def test_every_route_is_covered(self):
        self.assertEqual({kind for _, kind, _ in ROUTES}, set(EDIT_KINDS))

    def test_a_stroke_cannot_carry_a_refused_edit(self):
        d = prepare()
        d.permits = lambda k: modes.allows(modes.ANNOTATE, k)
        d.begin("Paint", kind=EDIT_PAINT)
        d.set_paint((6, 6), "#00ff00")
        with self.assertRaises(EditBlocked):
            d.create_tag("smuggled", None, SCOPE_MAP)
        d.commit()
        self.assertEqual(d.next_undo().label, "Paint")
        self.assertNotIn("smuggled", [t.name for t in d.tags.values()])

    def test_undo_follows_the_mode(self):
        d = prepare()
        d.update_tag("t_forest", name="woods")      # a library edit, made in Paint
        d.set_name([(2, 2)], "Greenwood")           # a details edit
        d.seal_history()
        d.permits = lambda k: modes.allows(modes.ANNOTATE, k)
        d.undo()                                    # the name: Annotate may undo it
        self.assertEqual(d.cells[(2, 2)].name, "")
        self.assertEqual(d.next_undo().kind, EDIT_LIBRARY)
        with self.assertRaises(EditBlocked):
            d.undo()                                # the rename: only in Paint
        self.assertEqual(d.tags["t_forest"].name, "woods")
        d.redo()
        self.assertEqual(d.cells[(2, 2)].name, "Greenwood")
        d.undo()                                    # the name again, so there is a redo
        d.permits = lambda k: modes.allows(modes.SHOWCASE, k)
        with self.assertRaises(EditBlocked):
            d.undo()
        with self.assertRaises(EditBlocked):
            d.redo()
        self.assertEqual(d.cells[(2, 2)].name, "")
        d.permits = None
        d.undo()
        self.assertEqual(d.tags["t_forest"].name, "forest")

    def test_switching_modes_keeps_dirty_state_and_history(self):
        d = prepare()
        d.set_paint((6, 6), "#00ff00")
        steps = len(d.history.undo_stack)
        for mode in (modes.ANNOTATE, modes.SHOWCASE, modes.PAINT):
            d.permits = lambda k, m=mode: modes.allows(m, k)
            self.assertTrue(d.dirty)
            self.assertEqual(len(d.history.undo_stack), steps)
        d.undo()
        self.assertFalse(d.dirty, "back at the saved state")


if __name__ == "__main__":
    unittest.main()
