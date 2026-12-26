"""Unit tests for Stage 16 (the engine, no browser), one class per step."""

import json
import os
import tempfile
import unittest
import zipfile

from helpers import rgba_png
from stage12_helpers import EngineCase, ScreenClient

from hexmap import storage
from hexmap.icons import IMAGE, Icon
from hexmap.images import IMAGE_PREFIX
from hexmap.model import DUPLICATE, LINK_BOTH, LINK_OUT, MapData, Tag
from hexmap.paths import BETWEEN, THROUGH, Path
from hexmap.photos import MAP_PREFIX, PhotoFill, photo_name
from hexmap.rules import Condition, Group, Rule
from hexmap.sheets import SURFACE
from hexmap.visibility import (DEFAULT_HOVER, DM, HIDE_KINDS, HOVER_SECTIONS, PLAYER,
                               THE_DM, THE_PLAYERS, Person, sight_for)


def _player_screen(case):
    c = ScreenClient(case.door)
    case.clients.append(c)
    c.send({"t": "hello", "role": "player"})
    c.pump(lambda m: m.get("t") == "snapshot")
    return c


def _raw_contains(obj, needle):
    return needle in json.dumps(obj)


class Step1601PlayerSightTest(EngineCase, unittest.TestCase):
    """16.01: Person roles, Sight, players' view settings, item hiding, rebuilt views,
    request gating, and picture access."""

    def test_person_roles_and_defaults(self):
        self.assertEqual(THE_DM.role, DM)
        self.assertEqual(THE_PLAYERS.role, PLAYER)
        p = Person("p1", "Alice", PLAYER)
        self.assertEqual((p.id, p.name, p.role), ("p1", "Alice", PLAYER))
        self.assertTrue(sight_for(THE_DM, self.doc).everything)
        s = sight_for(p, self.doc)
        self.assertFalse(s.everything)
        self.assertEqual(self.doc.player_view, {
            "hide": [],
            "hover": ["name"],
            "levels": [SURFACE],
            "scales": [0],
            "players": [],
        })
        for kind in HIDE_KINDS:
            self.assertFalse(s.hides_kind(kind))
        self.assertEqual(s.hover_sections(), set(DEFAULT_HOVER))
        self.assertTrue(s.level(SURFACE))
        self.assertTrue(s.scale(0))

    def test_player_view_settings_save_load_undo_and_level_scale_cleanup(self):
        doc = self.doc
        # Older map without "player_view" opens with defaults and saves without writing it.
        path = os.path.join(self.tmp, "plain.hexmap")
        storage.write_map(path, doc)
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json").decode("utf-8"))
        self.assertNotIn("player_view", raw)
        loaded, _ = storage.read_map(path)
        doc.load(loaded)
        self.assertEqual(doc.player_view["hover"], ["name"])

        caves = doc.add_level("Caves", 1)
        local = doc.add_scale("Local", 3)

        # Edit each setting, verify undo/redo.
        self.assertTrue(doc.set_player_hide("routes", True))
        self.assertTrue(doc.set_player_hover("terrain", True))
        self.assertTrue(doc.set_player_hover("name", False))
        self.assertTrue(doc.set_player_level(caves, True))
        self.assertTrue(doc.set_player_scale(local, True))
        self.assertTrue(doc.add_player("Alice"))
        self.assertTrue(doc.add_player("Bob"))
        self.assertTrue(doc.rename_player("Alice", "Alicia"))
        self.assertTrue(doc.remove_player("Bob"))
        self.assertEqual(doc.player_view, {
            "hide": ["routes"],
            "hover": ["terrain"],
            "levels": [SURFACE, caves],
            "scales": [0, local],
            "players": ["Alicia"],
        })

        # Cannot close the last open Level or last open Scale.
        doc.set_player_level(SURFACE, False)
        with self.assertRaises(Exception):
            doc.set_player_level(caves, False)
        doc.set_player_scale(0, False)
        with self.assertRaises(Exception):
            doc.set_player_scale(local, False)

        # Deleting the only open Level/Scale falls back to first Level / top Scale.
        doc.delete_level(caves)
        self.assertEqual(doc.player_view["levels"], [SURFACE])
        doc.remove_scale("bottom")
        self.assertEqual(doc.player_view["scales"], [doc.top_scale])

        # Undo restores deleted scale, level, and player list edits.
        doc.undo()  # Remove scale
        self.assertEqual(doc.player_view["scales"], [local])
        doc.undo()  # Delete level
        self.assertEqual(doc.player_view["levels"], [caves])
        doc.undo()  # Close scale 0
        doc.undo()  # Close surface
        doc.undo()  # Remove Bob
        self.assertEqual(doc.player_view["players"], ["Alicia", "Bob"])
        doc.undo()  # Rename Alice
        self.assertEqual(doc.player_view["players"], ["Alice", "Bob"])

        # Save and reload preserves player_view and unknown extra keys inside it.
        doc.player_view["future_key"] = {"ok": 1}
        pv_path = os.path.join(self.tmp, "pv.hexmap")
        storage.write_map(pv_path, doc)
        reloaded, _ = storage.read_map(pv_path)
        doc2 = self.on_engine(lambda e: e.doc)
        doc2.load(reloaded)
        self.assertEqual(doc2.player_view["hide"], ["routes"])
        self.assertEqual(doc2.player_view["hover"], ["terrain"])
        self.assertEqual(doc2.player_view["players"], ["Alice", "Bob"])
        self.assertEqual(doc2.player_view["future_key"], {"ok": 1})

    def test_single_item_hidden_kept_by_copy_undo_and_save(self):
        doc = self.doc
        h1, h2, h3 = (1, 1), (2, 1), (3, 1)
        star = doc.palette_icon("p_star")
        doc.place_icon([h1], star)
        ic_id = doc.cells[h1].icons[0].id
        self.assertTrue(doc.set_icon_hidden(h1, ic_id, True))
        self.assertTrue(doc.cells[h1].icons[0].hidden)

        pid = doc.draw_path(THROUGH, [h1, h2, h3], "ps_river", name="Secret River")
        self.assertTrue(doc.set_path_hidden(pid, True))
        self.assertTrue(doc.paths[pid].hidden)

        # Cutting a hidden route keeps hidden on both halves.
        from hexmap.paths import segments
        cut = set(segments(THROUGH, [h1, h2]))
        doc.cut_paths(cut)
        self.assertEqual(len(doc.paths), 1)
        self.assertTrue(next(iter(doc.paths.values())).hidden)
        doc.undo()  # undo cut
        self.assertTrue(doc.paths[pid].hidden)

        # Portal hidden flag stored on both ends and preserved on undo/save.
        doc.add_link((doc.sheet.layer, h1), (doc.sheet.layer, h3), one_way=False)
        self.assertTrue(doc.set_link_hidden((doc.sheet.layer, h1), (doc.sheet.layer, h3), True))
        self.assertTrue(doc.link_between((doc.sheet.layer, h1), (doc.sheet.layer, h3)).hidden)
        self.assertTrue(doc.link_between((doc.sheet.layer, h3), (doc.sheet.layer, h1)).hidden)

        # Duplicate hex copies icon's hidden flag.
        doc.move_hexes([h1], (0, 2), DUPLICATE)
        self.assertTrue(doc.cells[(1, 3)].icons[0].hidden)

        # Save and reload preserves hidden on icon, route, portal.
        save_path = os.path.join(self.tmp, "hidden_items.hexmap")
        storage.write_map(save_path, doc)
        loaded, _ = storage.read_map(save_path)
        doc.load(loaded)
        self.assertTrue(doc.cells[h1].icons[0].hidden)
        self.assertTrue(doc.paths[pid].hidden)
        self.assertTrue(doc.link_between((doc.sheet.layer, h1), (doc.sheet.layer, h3)).hidden)
        self.assertTrue(doc.link_between((doc.sheet.layer, h3), (doc.sheet.layer, h1)).hidden)

    def test_snapshot_and_changes_never_leak_hidden_kinds_or_dm_fields(self):
        dm = self.screen()
        self.on_engine(lambda e: _setup_rich_map(e, self.tmp))
        dm.pump()
        player = _player_screen(self)

        snap = player.numbered[0]
        self.assertEqual(snap["t"], "snapshot")
        # DM-only snapshot keys must not exist for a player.
        for forbidden in ("strip", "paint", "iconStrip", "routeStrip", "eraseRow", "portalRow",
                          "hints", "panels", "tags", "modeRules", "layoutDefaults", "keys",
                          "notices", "themes"):
            self.assertNotIn(forbidden, snap, forbidden)
        self.assertNotIn("selection", snap["view"])
        self.assertNotIn("anchor", snap["view"])
        self.assertEqual(snap["view"]["mode"], "showcase")
        self.assertEqual(set(snap["settings"]), {"gaps"})
        for forbidden_map in ("dirty", "undo", "redo", "status", "path"):
            self.assertNotIn(forbidden_map, snap["map"], forbidden_map)

        # Unopened Level ("Caves") and Scale ("Local") never sent.
        self.assertEqual([lv["id"] for lv in snap["levels"]], [SURFACE])
        self.assertEqual([sc["scale"] for sc in snap["scales"]], [0])
        self.assertFalse(_raw_contains(snap, "Caves"))
        self.assertFalse(_raw_contains(snap, "Local"))
        self.assertFalse(_raw_contains(snap, "Secret Cave Hex"))

        # DM snapshot still has everything unchanged.
        dm_snap = next(m for m in reversed(dm.numbered) if m["t"] == "snapshot")
        self.assertIn("strip", dm_snap)
        self.assertIn("panels", dm_snap)
        self.assertEqual(len(dm_snap["levels"]), 2)
        self.assertEqual(len(dm_snap["scales"]), 2)

        # Enable routes on the player screen as the real screen does on load.
        player.request("routes", {"size": 24})
        # Toggle each hide kind: DM unchanged, player removes it completely.
        n_dm = dm.n
        n_pl = player.n
        self.on_engine(lambda e: e.doc.set_player_hide("routes", True))
        pl_msg = player.pump(lambda m: m.get("n", 0) > n_pl)
        self.assertEqual(pl_msg["routes"]["units"], [])
        self.assertEqual(pl_msg.get("others", []), [])
        # DM's change has no routes removal.
        dm_msg = dm.pump(lambda m: m.get("n", 0) > n_dm)
        self.assertNotIn("routes", dm_msg)

        n_pl = player.n
        self.on_engine(lambda e: e.doc.set_player_hide("icons", True))
        pl_msg = player.pump(lambda m: m.get("n", 0) > n_pl)
        for lk in pl_msg.get("looks", {}).values():
            self.assertNotIn("i", lk)

        n_pl = player.n
        self.on_engine(lambda e: e.doc.set_player_hide("portals", True))
        pl_msg = player.pump(lambda m: m.get("n", 0) > n_pl)
        for lk in pl_msg.get("looks", {}).values():
            self.assertNotIn("m", lk)

        n_pl = player.n
        self.on_engine(lambda e: e.doc.set_player_hide("image_layers", True))
        pl_msg = player.pump(lambda m: m.get("n", 0) > n_pl)
        self.assertEqual(pl_msg["images"], [])
        for lk in pl_msg.get("looks", {}).values():
            self.assertNotIn("v", lk)

        # DM selection, swatch, and DM UI settings send nothing to player.
        before_pl = player.n
        dm.request("select", {"how": "click", "h": [1, 1]})
        dm.request("setting", {"key": "left_width", "value": 280})
        dm.request("swatch", {"color": "#112233"})
        player.pump()
        self.assertEqual(player.n, before_pl)

    def test_rebuild_from_hidden_icon_and_route_tags(self):
        self.on_engine(lambda e: _setup_rebuilt_map(e))
        dm = self.screen()
        player = _player_screen(self)

        # DM hovers (1, 1): hidden castle icon gives "landmark > castle" -> placeholder "Castle",
        # tag color #aa3333, elevation 2, and auto-tag "danger".
        dm_hover = dm.request("hover", {"h": [1, 1]})["value"]
        self.assertEqual(dm_hover["title"], "Castle")
        self.assertIn("danger", dm_hover["sections"]["tags"])

        # Enable all hover sections for players so we can verify nothing hidden leaks.
        self.on_engine(lambda e: [e.doc.set_player_hover(sec, True) for sec in HOVER_SECTIONS])
        pl_hover = player.request("hover", {"h": [1, 1]})["value"]
        self.assertEqual(pl_hover["title"], "Hex")
        self.assertNotIn("castle", pl_hover["sections"].get("tags", "").lower())
        self.assertNotIn("danger", pl_hover["sections"].get("tags", "").lower())
        self.assertEqual(pl_hover["sections"].get("terrain", ""), "")
        self.assertEqual(pl_hover["sections"].get("fields", ""), "")

        # Player's look for (1, 1) has NO tag color (#aa3333), NO icon, NO shadow bands.
        pl_snap = player.numbered[0]
        self.assertNotIn("1,1", pl_snap["looks"])

        # Hidden route on (2, 1)-(3, 1) does not give its tag or bend visible route's joint.
        pl_hover2 = player.request("hover", {"h": [2, 1]})["value"]
        self.assertNotIn("Secret River", json.dumps(pl_hover2))
        self.assertNotIn("river", pl_hover2["sections"].get("tags", "").lower())
        self.assertEqual(len(pl_hover2["routes"]), 1)
        self.assertEqual(pl_hover2["routes"][0]["name"], "Open Road")

    def test_hover_sections_for_players(self):
        self.on_engine(lambda e: _setup_hover_map(e))
        player = _player_screen(self)

        # Default: name only.
        h = player.request("hover", {"h": [2, 2]})["value"]
        self.assertEqual(h["title"], "Haven")
        self.assertEqual(h["body"], "")
        self.assertEqual(h["sections"], {})
        self.assertEqual(h["routes"], [])
        self.assertEqual(h["portals"], [])
        self.assertIsNone(h["status"])

        # Untick name -> nothing shown at all.
        self.on_engine(lambda e: e.doc.set_player_hover("name", False))
        h = player.request("hover", {"h": [2, 2]})["value"]
        self.assertEqual(h, {"title": "", "muted": False, "body": "", "sections": {},
                             "routes": [], "portals": [], "status": None, "h": [2, 2]})

        # Enable each section one by one and confirm only that section appears.
        for sec, check in (
            ("terrain", lambda v: v["sections"].get("terrain") == "forest"),
            ("tags", lambda v: "biome > forest" in v["sections"].get("tags", "")),
            ("fields", lambda v: "Elevation:" in v["sections"].get("fields", "")),
            ("notes", lambda v: "Quiet camp." in v["body"]),
            ("routes", lambda v: len(v["routes"]) == 1 and v["routes"][0]["name"] == "King's Road"),
            ("portals", lambda v: len(v["portals"]) == 1 and "Surface (4, 2)" in v["portals"][0]["text"]),
        ):
            self.on_engine(lambda e, s=sec: e.doc.set_player_hover(s, True))
            v = player.request("hover", {"h": [2, 2]})["value"]
            self.assertTrue(check(v), f"section {sec} failed: {v}")
            self.assertNotIn("coords", v["sections"])
            self.assertNotIn("icons", v["sections"])
            self.assertIsNone(v["status"])
            self.on_engine(lambda e, s=sec: e.doc.set_player_hover(s, False))

    def test_levels_scales_requests_and_pictures_are_gated(self):
        pics = self.on_engine(lambda e: _setup_pictures_and_levels(e))
        dm = self.screen()
        player = _player_screen(self)

        # Unopened Level/Scale navigation is refused for player.
        r = player.request("level.show", {"level": pics["caves_id"]})
        self.assertFalse(r["ok"])
        r = player.request("scale.show", {"scale": 1})
        self.assertFalse(r["ok"])
        r = player.request("view", {"level": pics["caves_id"]})
        self.assertFalse(r["ok"])
        # Portal to unopened Caves is hidden from player and portal.go is refused.
        self.on_engine(lambda e: e.doc.set_player_hover("portals", True))
        pl_hover = player.request("hover", {"h": [1, 1]})["value"]
        self.assertEqual(pl_hover["portals"], [])
        r = player.request("portal.go", {"end": [[pics["caves_id"], 0], [1, 1]]})
        self.assertFalse(r["ok"])

        # DM editing ops are refused for player and do not break DM's open stroke.
        self.assertTrue(dm.request("stroke.begin", {"h": [3, 3]})["ok"])
        self.assertFalse(player.request("stroke.begin", {"h": [3, 3]})["ok"])
        self.assertFalse(player.request("save")["ok"])
        self.assertFalse(player.request("setting", {"key": "theme", "value": "claude-classic"})["ok"])
        self.assertTrue(player.request("hover", {"h": [0, 0]})["ok"])
        # DM's stroke is still open and continues seamlessly.
        self.assertTrue(dm.request("stroke.hex", {"h": [4, 3]})["ok"])
        self.assertTrue(dm.request("stroke.end")["ok"])

        # Pictures: player can fetch visible photo & visible icon picture, NOT hidden ones.
        pl_sight = self.on_engine(lambda e: sight_for(THE_PLAYERS, e.doc))
        self.assertIsNotNone(self.engine.picture(pics["visible_photo"], sight=pl_sight))
        self.assertIsNotNone(self.engine.picture(pics["visible_icon"], sight=pl_sight))
        self.assertIsNotNone(self.engine.picture(pics["visible_layer"], sight=pl_sight))
        for hidden_pic in (pics["hidden_icon"], pics["caves_photo"], pics["local_photo"],
                           pics["unused_photo"]):
            self.assertIsNone(self.engine.picture(hidden_pic, sight=pl_sight), hidden_pic)
            # DM can still fetch all of them.
            self.assertIsNotNone(self.engine.picture(hidden_pic))

        # Hiding image layers blocks fetching the image layer's picture.
        self.on_engine(lambda e: e.doc.set_player_hide("image_layers", True))
        self.assertIsNone(self.engine.picture(pics["visible_layer"], sight=pl_sight))


def _setup_rich_map(e, tmp):
    doc = e.doc
    caves = doc.add_level("Caves", 1)
    doc.show_level(caves)
    doc.set_name([(1, 1)], "Secret Cave Hex")
    doc.show_level(SURFACE)
    doc.add_scale("Local", 3)
    doc.place_icon([(2, 2)], doc.palette_icon("p_star"))
    doc.draw_path(THROUGH, [(1, 1), (2, 1)], "ps_river", name="River")
    doc.add_link(((SURFACE, 0), (1, 1)), ((SURFACE, 0), (3, 1)))
    img = rgba_png(16, 16, (20, 120, 200, 255))
    doc.add_image("Ref", f"{IMAGE_PREFIX}ref.png", img, (16, 16), (0.0, 0.0, 4.0, 4.0))


def _setup_rebuilt_map(e):
    doc = e.doc
    # Tag "castle" under "biome" with look #aa3333 and elevation 2 so {biome:2} resolves it.
    tid = doc.create_tag("castle", parent="t_biome", color="#aa3333",
                         elevation=2, advanced=True)
    # Icon palette icon carrying "castle".
    pid = doc.create_icon_palette("Custom")
    ic_tpl = Icon(shape="star", name="Secret Castle")
    ic_tpl.extra["tags"] = [tid]
    iid = doc.add_palette_icon(pid, ic_tpl)
    pal_ic = doc.palette_icon(iid)

    # Auto-tag rule: when tag castle -> add "danger".
    danger = doc.create_tag("danger")
    doc.set_rules([Rule(name="Danger", enabled=True,
                        when=Group("and", [Condition("tag", tid)]), add=danger)])

    # Place hidden icon on (1, 1).
    doc.place_icon([(1, 1)], pal_ic)
    doc.set_icon_hidden((1, 1), doc.cells[(1, 1)].icons[0].id, True)

    # Route style carrying "river", hidden route + visible route on (2, 1).
    rpid = doc.create_route_palette("Custom Routes")
    river_tid = doc.create_tag("secret_river")
    sid = doc.create_path_style("Secret River Style", pid=rpid, tags=[river_tid])
    p_hid = doc.draw_path(THROUGH, [(2, 1), (3, 1)], sid, name="Secret River")
    doc.set_path_hidden(p_hid, True)
    doc.draw_path(THROUGH, [(2, 1), (2, 2)], "ps_road", name="Open Road")


def _setup_hover_map(e):
    doc = e.doc
    pal = doc.palette("pal_terrain")
    sw = next(s for s in pal.swatches if "forest" in s.name.lower())
    doc.set_paint((2, 2), sw.fill, link=(pal.id, sw.id))
    doc.set_name([(2, 2)], "Haven")
    doc.set_notes([(2, 2)], "Quiet camp.")
    doc.draw_path(THROUGH, [(2, 2), (3, 2)], "ps_road", name="King's Road")
    doc.add_link(((SURFACE, 0), (2, 2)), ((SURFACE, 0), (4, 2)))


def _setup_pictures_and_levels(e):
    doc = e.doc
    p_vis = rgba_png(8, 8, (10, 200, 10, 255))
    p_hid_ic = rgba_png(8, 8, (200, 10, 10, 255))
    p_vis_ic = rgba_png(8, 8, (10, 10, 200, 255))
    p_caves = rgba_png(8, 8, (200, 200, 10, 255))
    p_local = rgba_png(8, 8, (200, 10, 200, 255))
    p_unused = rgba_png(8, 8, (50, 50, 50, 255))
    p_layer = rgba_png(8, 8, (10, 200, 200, 255))

    n_vis = photo_name(p_vis)
    n_hid_ic = photo_name(p_hid_ic)
    n_vis_ic = photo_name(p_vis_ic)
    n_caves = photo_name(p_caves)
    n_local = photo_name(p_local)
    n_unused = photo_name(p_unused)
    n_layer = photo_name(p_layer)

    for name, data in ((n_vis, p_vis), (n_hid_ic, p_hid_ic), (n_vis_ic, p_vis_ic),
                       (n_caves, p_caves), (n_local, p_local), (n_unused, p_unused)):
        e.files.photo_store.write(name, data)
        doc.assets[MAP_PREFIX + name] = data

    doc.set_paint((0, 0), PhotoFill(n_vis))
    doc.place_icon([(0, 1)], Icon(shape=IMAGE, picture=n_vis_ic))
    doc.place_icon([(0, 2)], Icon(shape=IMAGE, picture=n_hid_ic))
    doc.set_icon_hidden((0, 2), doc.cells[(0, 2)].icons[0].id, True)
    doc.add_image("Map Layer", f"{IMAGE_PREFIX}{n_layer}", p_layer, (8, 8), (0.0, 0.0, 4.0, 4.0))

    caves = doc.add_level("Caves", 1)
    doc.show_level(caves)
    doc.set_paint((1, 1), PhotoFill(n_caves))
    doc.show_level(SURFACE)
    doc.add_link(((SURFACE, 0), (1, 1)), ((caves, 0), (1, 1)))

    doc.add_scale("Local", 3)
    doc.dive((0, 0))
    doc.set_paint((0, 0), PhotoFill(n_local))
    doc.scale_up()

    return {
        "caves_id": caves,
        "visible_photo": n_vis,
        "visible_icon": n_vis_ic,
        "visible_layer": n_layer,
        "hidden_icon": n_hid_ic,
        "caves_photo": n_caves,
        "local_photo": n_local,
        "unused_photo": n_unused,
    }


class Step1602PlayerViewWindowTest(EngineCase, unittest.TestCase):
    """16.02: player view window launch/close, following DM Level/Scale/pan/zoom,
    Lock Player View, and closing Hexplore."""

    def test_app_window_second_monitor_command(self):
        from hexmap import app_window
        args = app_window.command("msedge.exe", "http://127.0.0.1:9999/s/abc/player.html",
                                  {}, profile="C:\\temp\\prof", bounds=(1920, 0, 1920, 1040))
        self.assertIn("--window-position=1920,0", args)
        self.assertIn("--window-size=1920,1040", args)
        self.assertNotIn("--start-maximized", args)

    def test_open_close_follow_and_lock(self):
        dm = self.screen()
        opened = []
        self.engine.on_open_player_view = lambda: opened.append(True)
        r = dm.request("player_view.window", {"open": True})
        self.assertTrue(r["ok"])
        self.assertEqual(r["value"], {"open": True, "launched": True})
        self.assertEqual(opened, [True])

        # Connect a Player View Window client (as player.js does).
        pv = ScreenClient(self.door)
        self.clients.append(pv)
        pv.send({"t": "hello", "role": "player", "player_view": True})
        pv.pump(lambda m: m.get("t") == "snapshot")
        dm.pump(lambda m: m.get("playerView", {}).get("open") is True)

        # Refused from player view screen.
        self.assertFalse(pv.request("player_view.window", {"open": False})["ok"])
        self.assertFalse(pv.request("player_view.lock", {"locked": True})["ok"])

        # DM pan/zoom pushes follow to unlocked player view.
        n_pv = pv.n
        dm.request("view", {"pan": [120, 80], "zoom": 36, "center": [3.5, 2.5]})
        msg = pv.pump(lambda m: m.get("n", 0) > n_pv and "follow" in m)
        self.assertEqual(msg["follow"]["zoom"], 36.0)
        self.assertEqual(msg["follow"]["center"], [3.5, 2.5])

        # DM switches to an opened Level -> player view follows with snapshot.
        caves = self.on_engine(lambda e: e.doc.add_level("Caves", 1))
        self.on_engine(lambda e: e.doc.show_level(SURFACE))
        self.on_engine(lambda e: e.doc.set_player_level(caves, True))
        # Also add an unopened Secret Level.
        secret = self.on_engine(lambda e: e.doc.add_level("Secret", 2))
        self.on_engine(lambda e: e.doc.show_level(SURFACE))
        pv.pump()

        n_pv = pv.n
        dm.request("level.show", {"level": caves})
        snap = pv.pump(lambda m: m.get("n", 0) > n_pv and m.get("t") == "snapshot")
        self.assertEqual(snap["view"]["sheet"][0], caves)

        # DM switches to unopened Secret Level -> player view does NOT follow there.
        n_pv = pv.n
        dm.request("level.show", {"level": secret})
        pv.pump()
        self.assertEqual(self.on_engine(lambda e: [s.sheet for s in e.screens.values()
                                                   if s.is_player_view][0][0]), caves)

        # Lock Player View keeps player view where it is; unlocking brings it to DM's view.
        dm.request("level.show", {"level": SURFACE})
        pv.pump(lambda m: m.get("t") == "snapshot" and m["view"]["sheet"][0] == SURFACE)
        self.assertTrue(dm.request("player_view.lock", {"locked": True})["ok"])
        n_pv = pv.n
        dm.request("level.show", {"level": caves})
        dm.request("view", {"pan": [10, 20], "zoom": 42, "center": [1.0, 1.0]})
        pv.pump()
        self.assertEqual(pv.n, n_pv)

        # Unlocking brings player view to Caves with center [1.0, 1.0] and zoom 42.
        dm.request("player_view.lock", {"locked": False})
        snap2 = pv.pump(lambda m: m.get("n", 0) > n_pv and m.get("t") == "snapshot")
        self.assertEqual(snap2["view"]["sheet"][0], caves)
        self.assertEqual(snap2["follow"]["zoom"], 42.0)
        self.assertEqual(snap2["follow"]["center"], [1.0, 1.0])

        # Closing via player_view.window sends {"t": "close"} to player view.
        dm.request("player_view.window", {"open": False})
        pv.pump(lambda m: m.get("t") == "close")

    def test_closing_dm_window_triggers_close_even_with_player_view_open(self):
        closed = []
        self.engine.on_window_closed = lambda e: closed.append(True)
        dm = self.screen()
        pv = ScreenClient(self.door)
        self.clients.append(pv)
        pv.send({"t": "hello", "role": "player", "player_view": True})
        pv.pump(lambda m: m.get("t") == "snapshot")
        dm.send({"t": "bye"})
        dm.close()
        import time
        deadline = time.monotonic() + 7.0
        while time.monotonic() < deadline and not closed:
            time.sleep(0.05)
        self.assertEqual(closed, [True])


class Step1603PlayersViewRequestsTest(EngineCase, unittest.TestCase):
    """16.03: Edit > Players' View... requests, one-at-a-time hiding (icons, routes,
    portals), and faded ghost rendering on the DM's map."""

    def test_players_view_requests_and_player_gating(self):
        dm = self.screen()
        self.on_engine(lambda e: _setup_rich_map(e, self.tmp))
        caves = self.on_engine(lambda e: next(lv.id for lv in e.doc.levels if lv.name == "Caves"))
        local = self.on_engine(lambda e: next(
            i for i in range(e.doc.top_scale, e.doc.bottom_scale + 1)
            if e.doc.scale_of(i).name == "Local"))
        dm.pump()
        pv = _player_screen(self)

        # Initial state returned to DM; refused for a player screen.
        st = dm.request("player_view.state", {})["value"]
        self.assertEqual(st["hide"], [])
        self.assertEqual(st["hover"], ["name"])
        self.assertEqual([[lv[1], lv[2]] for lv in st["levels"]],
                         [["Surface", True], ["Caves", False]])
        self.assertEqual([[sc[0], sc[2]] for sc in st["scales"]],
                         [[0, True], [local, False]])
        self.assertEqual(st["players"], [])
        bad = pv.request("player_view.state", {})
        self.assertFalse(bad["ok"])

        # Hide kinds -> DM receives playerViewSettings, player hides them, undo reverses.
        pv.request("routes", {"size": 24})
        for kind in HIDE_KINDS:
            n_pv = pv.n
            res = dm.request("player_view.hide", {"kind": kind, "hidden": True})
            self.assertTrue(res["ok"])
            self.assertIn(kind, res["value"]["hide"])
            msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
            self.assertIsNotNone(msg)
            dm.request("undo", {})
            pv.pump()
            res2 = dm.request("player_view.state", {})["value"]
            self.assertNotIn(kind, res2["hide"])

        # Hover sections -> hoverRefresh reaches player view.
        self.on_engine(lambda e: e.doc.set_paint((1, 1), "#338844"))
        dm.pump()
        pv.pump()
        n_pv = pv.n
        self.assertTrue(dm.request("player_view.hover", {"section": "terrain", "shown": True})["ok"])
        msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        self.assertTrue(msg.get("hoverRefresh"))
        dm.request("player_view.hover", {"section": "name", "shown": False})
        hov = pv.request("hover", {"h": [1, 1]})["value"]
        self.assertEqual(hov["title"], "")
        self.assertTrue(hov["sections"]["terrain"])

        # Levels & Scales -> opening Caves/Local sends new snapshot to player; cannot close last.
        n_pv = pv.n
        dm.request("player_view.level", {"level": caves, "open": True})
        snap = pv.pump(lambda m: m.get("n", 0) > n_pv and m.get("t") == "snapshot")
        self.assertEqual([lv["id"] for lv in snap["levels"]], [SURFACE, caves])
        dm.request("player_view.scale", {"scale": local, "open": True})
        snap2 = pv.pump(lambda m: m.get("t") == "snapshot" and len(m["scales"]) == 2)
        self.assertEqual([sc["scale"] for sc in snap2["scales"]], [0, local])

        dm.request("player_view.level", {"level": caves, "open": False})
        self.assertFalse(dm.request("player_view.level", {"level": SURFACE, "open": False})["ok"])
        dm.request("player_view.scale", {"scale": local, "open": False})
        self.assertFalse(dm.request("player_view.scale", {"scale": 0, "open": False})["ok"])

        # Players list: add, duplicate/empty error, rename, remove, undo.
        r1 = dm.request("player_view.player_add", {"name": "Alice"})
        self.assertEqual(r1["value"]["players"], ["Alice"])
        self.assertFalse(dm.request("player_view.player_add", {"name": "alice"})["ok"])
        self.assertFalse(dm.request("player_view.player_add", {"name": "   "})["ok"])
        r2 = dm.request("player_view.player_rename", {"old": "Alice", "name": "Alicia"})
        self.assertEqual(r2["value"]["players"], ["Alicia"])
        dm.request("undo", {})
        self.assertEqual(dm.request("player_view.state", {})["value"]["players"], ["Alice"])
        r3 = dm.request("player_view.player_remove", {"name": "Alice"})
        self.assertEqual(r3["value"]["players"], [])

    def test_one_at_a_time_hidden_items_and_ghost_rendering(self):
        from hexmap.looks import GHOST_ALPHA
        dm = self.screen()
        self.on_engine(lambda e: _setup_rich_map(e, self.tmp))
        dm.request("routes", {"size": 24})
        dm.pump()
        pv = _player_screen(self)
        pv.request("routes", {"size": 24})
        pv.pump()

        # Icon: find placed star on (2, 2) and hide via details.icon_hidden.
        det2 = dm.request("details.of", {"hexes": [[2, 2]]})["value"]
        star_row = next(r for r in det2["icons"]["rows"] if not r["inherited"])
        self.assertFalse(star_row["hidden"])
        n_dm, n_pv = dm.n, pv.n
        self.assertTrue(dm.request("details.icon_hidden",
                                   {"hexes": [[2, 2]], "icon": star_row["id"], "hidden": True})["ok"])
        dm_msg = next(m for m in dm.numbered if m.get("n", 0) > n_dm)
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        # DM receives faded icon def (a == GHOST_ALPHA); player loses the icon.
        dm_ids = [item[0] for item in dm_msg["looks"]["2,2"]["i"]]
        self.assertTrue(any(dm_msg["icons"][ref]["a"] == GHOST_ALPHA for ref in dm_ids))
        self.assertNotIn("i", pv_msg["looks"]["2,2"])
        self.assertTrue(dm.request("details.of", {"hexes": [[2, 2]]})["value"]["icons"]["rows"][0]["hidden"])

        # Portal: hide portal (1, 1) -> (3, 1) via details.portal_hidden.
        det = dm.request("details.of", {"hexes": [[1, 1]]})["value"]
        p_row = det["portals"]["rows"][0]
        n_dm, n_pv = dm.n, pv.n
        self.assertTrue(dm.request("details.portal_hidden",
                                   {"hexes": [[1, 1]], "end": p_row["end"], "hidden": True})["ok"])
        dm_msg = next(m for m in dm.numbered if m.get("n", 0) > n_dm)
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        mref = dm_msg["looks"]["1,1"]["m"][0]
        self.assertEqual(dm_msg["icons"][mref]["a"], GHOST_ALPHA)
        self.assertNotIn("m", pv_msg["looks"]["1,1"])

        # Route: add a second joined route so hiding only one splits DM ghost vs visible,
        # and player sees only the visible one.
        pid1 = self.on_engine(lambda e: next(iter(e.doc.paths)))
        pid2 = self.on_engine(lambda e: e.doc.draw_path(THROUGH, [(2, 1), (3, 1)], "ps_river", name="East River"))
        dm.pump()
        pv.pump()
        menu = dm.request("route.menu", {"id": pid1})["value"]
        self.assertFalse(menu["hidden"])
        n_dm, n_pv = dm.n, pv.n
        self.assertTrue(dm.request("route.hidden", {"id": pid1, "hidden": True})["ok"])
        dm_msg = next(m for m in dm.numbered if m.get("n", 0) > n_dm)
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        dm_units = dm_msg["routes"]["units"]
        self.assertEqual(len(dm_units), 2)
        self.assertEqual(sum(1 for u in dm_units if u.get("a") == GHOST_ALPHA), 1)
        self.assertEqual(sum(1 for u in dm_units if "a" not in u), 1)
        self.assertEqual(len(pv_msg["routes"]["units"]), 1)

        # Undo unhides route immediately for both.
        n_dm, n_pv = dm.n, pv.n
        dm.request("undo", {})
        dm_msg = next(m for m in dm.numbered if m.get("n", 0) > n_dm)
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        self.assertTrue(all("a" not in u for u in dm_msg["routes"]["units"]))
        self.assertTrue(dm.request("route.menu", {"id": pid1})["value"]["hidden"] is False)


class Step1604TokensAndPlayerLayerTest(EngineCase, unittest.TestCase):
    """16.04: tokens, player layer persistence (kept untouched by older Hexplore),
    hover Name section, picture gating, Clear Player Layer, and Export with/without Tokens."""

    def test_token_lifecycle_undo_hover_and_picture_gating(self):
        dm = self.screen()
        self.on_engine(lambda e: (
            e.doc.add_player("Alice"),
            e.doc.add_player("Bob"),
        ))
        caves = self.on_engine(lambda e: (
            e.doc.add_level("Caves", 1),
        ))
        self.on_engine(lambda e: e.doc.show_level(SURFACE))
        dm.pump()
        pv = _player_screen(self)

        # Place party token ("Everyone") on (2, 2).
        win = dm.request("token.window", {})["value"]
        self.assertEqual(win["players"], ["Alice", "Bob"])
        self.assertTrue(len(win["palettes"]) >= 1)
        star_look = win["palettes"][0][2][0]["look"]

        n_pv = pv.n
        placed = dm.request("token.place", {
            "name": "Party", "h": [2, 2], "everyone": True, "owners": [], "look": star_look,
        })
        self.assertTrue(placed["ok"])
        tid = placed["value"]["id"]
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        self.assertEqual([(t["name"], t["q"], t["r"], t["everyone"]) for t in pv_msg["tokens"]],
                         [("Party", 2, 2, True)])

        # Hover Name section shows token name on DM & player view.
        dm_hov = dm.request("hover", {"h": [2, 2]})["value"]
        self.assertIn("Party", dm_hov["title"])
        pv_hov = pv.request("hover", {"h": [2, 2]})["value"]
        self.assertEqual(pv_hov["title"], "Party")
        self.assertFalse(pv_hov["muted"])

        # Move token (2, 2) -> (4, 2) and undo/redo.
        n_pv = pv.n
        self.assertTrue(dm.request("token.move", {"id": tid, "h": [4, 2]})["ok"])
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        self.assertEqual([(t["q"], t["r"]) for t in pv_msg["tokens"]], [(4, 2)])
        dm.request("undo", {})
        pv_msg = pv.pump(lambda m: any(True for _ in m.get("tokens", ())) or "tokens" in m)
        self.assertEqual([(t["q"], t["r"]) for t in pv_msg["tokens"]], [(2, 2)])
        dm.request("redo", {})
        pv.pump()

        # Edit token: change name and owners -> Alice.
        self.assertTrue(dm.request("token.edit", {
            "id": tid, "name": "Aldric", "everyone": False, "owners": ["Alice"],
            "look": star_look,
        })["ok"])
        pv.pump()
        self.assertEqual(self.on_engine(lambda e: (e.doc.token(tid).name, e.doc.token(tid).owners,
                                                   e.doc.token(tid).everyone)),
                         ("Aldric", ["Alice"], False))
        # Renaming player updates token's owner in one undo step.
        dm.request("player_view.player_rename", {"old": "Alice", "name": "Alicia"})
        self.assertEqual(self.on_engine(lambda e: e.doc.token(tid).owners), ["Alicia"])
        dm.request("undo", {})
        pv.pump()
        self.assertEqual(self.on_engine(lambda e: e.doc.token(tid).owners), ["Alice"])

        # Hide token from players -> removed from player tokens and player hover, kept on DM with ghost.
        n_dm, n_pv = dm.n, pv.n
        self.assertTrue(dm.request("token.hidden", {"id": tid, "hidden": True})["ok"])
        dm_msg = next(m for m in dm.numbered if m.get("n", 0) > n_dm)
        pv_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        self.assertEqual(pv_msg["tokens"], [])
        self.assertTrue(dm_msg["tokens"][0]["hidden"])
        pv_hov2 = pv.request("hover", {"h": [4, 2]})["value"]
        self.assertEqual(pv_hov2["title"], "Hex")
        self.assertTrue(pv_hov2["muted"])
        dm.request("token.hidden", {"id": tid, "hidden": False})
        pv.pump()

        # Token picture access gated by sight (hidden or unopened Level blocked).
        pic_a = rgba_png(8, 8, (10, 220, 40, 255))
        pic_b = rgba_png(8, 8, (220, 10, 40, 255))
        na, nb = photo_name(pic_a), photo_name(pic_b)
        self.on_engine(lambda e: (
            e.files.photo_store.write(na, pic_a),
            e.files.photo_store.write(nb, pic_b),
            e.doc.place_token("Scout", Icon(shape=IMAGE, picture=na, picture_name="a.png"), (1, 1)),
            e.doc.show_level(caves),
            e.doc.place_token("Bat", Icon(shape=IMAGE, picture=nb, picture_name="b.png"), (1, 1)),
            e.doc.show_level(SURFACE),
        ))
        pl_sight = self.on_engine(lambda e: sight_for(THE_PLAYERS, e.doc))
        self.assertIsNotNone(self.engine.picture(na, sight=pl_sight))
        self.assertIsNone(self.engine.picture(nb, sight=pl_sight))
        self.assertIsNotNone(self.engine.picture(nb))

        # Delete token & undo.
        self.assertTrue(dm.request("token.delete", {"id": tid})["ok"])
        self.assertIsNone(self.on_engine(lambda e: e.doc.token(tid)))
        dm.request("undo", {})
        self.assertIsNotNone(self.on_engine(lambda e: e.doc.token(tid)))

    def test_player_layer_save_load_older_compat_clear_and_export(self):
        from hexmap.looks import GHOST_ALPHA
        pic = rgba_png(8, 8, (40, 90, 220, 255))
        pname = photo_name(pic)

        def setup(e):
            e.files.photo_store.write(pname, pic)
            e.doc.add_player("Ben")
            e.doc.place_token("Hero", Icon(shape=IMAGE, picture=pname, picture_name="hero.png"),
                              (2, 2), owners=["Ben"], everyone=False)
            e.doc.place_token("Trap", Icon(shape="star"), (3, 2), hidden=True)
            e.doc.player_layer.chat.append({"from": "Ben", "text": "Hello"})
            e.doc.player_layer.explored["surface,0"] = [[2, 2]]
            e.doc.player_layer.characters["Ben"] = {"hp": 12}
            e.doc.player_layer.extra["future_key"] = 42

        dm = self.screen()
        self.on_engine(setup)
        dm.pump()

        # Save and reopen in a clean document: everything on player_layer and photo survives.
        path = os.path.join(self.tmp, "with_tokens.hexmap")
        self.on_engine(lambda e: e.save(path))
        with zipfile.ZipFile(path) as zf:
            raw = json.loads(zf.read("map.json").decode("utf-8"))
            names = zf.namelist()
        self.assertIn("player_layer", raw)
        self.assertIn(MAP_PREFIX + pname, names)
        loaded, _ = storage.read_map(path)
        self.assertEqual(len(loaded.player_layer.tokens), 2)
        self.assertEqual(loaded.player_layer.chat, [{"from": "Ben", "text": "Hello"}])
        self.assertEqual(loaded.player_layer.explored, {"surface,0": [[2, 2]]})
        self.assertEqual(loaded.player_layer.characters, {"Ben": {"hp": 12}})
        self.assertEqual(loaded.player_layer.extra, {"future_key": 42})

        # Simulated older Hexplore (unknown "player_layer") keeps it untouched across save/open.
        old_keys = storage.KNOWN_MAP_KEYS
        old_path = os.path.join(self.tmp, "resaved_older.hexmap")
        try:
            storage.KNOWN_MAP_KEYS = tuple(k for k in old_keys if k != "player_layer")
            old_data, _ = storage.read_map(path)
            self.assertIn("player_layer", old_data.extra)
            from hexmap.model import Document
            old_doc = Document()
            old_doc.load(old_data)
            storage.write_map(old_path, old_doc, read_photo=lambda n: pic if n == pname else None)
        finally:
            storage.KNOWN_MAP_KEYS = old_keys
        reloaded, _ = storage.read_map(old_path)
        self.assertEqual([t.name for t in reloaded.player_layer.tokens], ["Hero", "Trap"])
        self.assertEqual(reloaded.player_layer.characters, {"Ben": {"hp": 12}})

        # Export options: Tokens off by default; export.scene includes non-hidden tokens only when ticked.
        from hexmap import door_export
        self.assertFalse(door_export.DEFAULTS["tokens"])

        class _Native:
            def ask_export_path(self, *_a):
                return os.path.join(self.tmp, "exp.png") if hasattr(self, "tmp") else "exp.png"
        _nat = _Native()
        _nat.tmp = self.tmp
        self.on_engine(lambda e: setattr(e, "native", _nat))
        sc_no = dm.request("export.start", {"choices": dict(door_export.DEFAULTS, tokens=False)})["value"]["scene"]
        self.assertEqual(sc_no["tokens"], [])
        sc_yes = dm.request("export.start", {"choices": dict(door_export.DEFAULTS, tokens=True)})["value"]["scene"]
        self.assertEqual([t["name"] for t in sc_yes["tokens"]], ["Hero"])

        # Clear Player Layer: clears everything on it and undoes cleanly.
        self.assertTrue(dm.request("player_layer.clear", {})["ok"])
        self.assertTrue(self.on_engine(lambda e: e.doc.player_layer.is_empty()))
        dm.request("undo", {})
        self.assertEqual(self.on_engine(lambda e: len(e.doc.player_layer.tokens)), 2)


class Step1605HoldTest(EngineCase, unittest.TestCase):
    """16.05: Hold switch on the toolbar's right end and Release; players keep the last
    released version of looks, icons, routes, portals, image layers, names, Players' View
    settings while Hold is on; token moves go live; undoing held changes never reaches players."""

    def test_hold_release_tokens_live_and_undo_while_held(self):
        dm = self.screen()
        self.on_engine(lambda e: e.doc.set_paint((2, 2), "#228833"))
        self.on_engine(lambda e: e.doc.set_name([(2, 2)], "OldTown"))
        tid = self.on_engine(lambda e: e.doc.place_token(
            "Hero", owners=[], everyone=True, icon=Icon("star", "#ffd166"), h=(2, 2)))
        dm.pump()
        pv = _player_screen(self)
        pv.request("routes", {"size": 24})
        pv.pump()

        # Player screens cannot toggle Hold or Release.
        self.assertFalse(pv.request("hold", {"on": True})["ok"])
        self.assertFalse(pv.request("hold.release", {})["ok"])

        # Turn Hold ON -> hold state {on: True, held: False}.
        res = dm.request("hold", {"on": True})
        self.assertTrue(res["ok"])
        self.assertEqual(res["value"], {"on": True, "held": False})

        # While Hold is on: change paint, icon, route, portal, name, Players' View hide.
        self.on_engine(lambda e: e.doc.set_paint((2, 2), "#aa2222"))
        self.on_engine(lambda e: e.doc.set_name([(2, 2)], "NewKeep"))
        self.on_engine(lambda e: e.doc.place_icon([(2, 2)], Icon("star", "#ffffff")))
        self.on_engine(lambda e: e.doc.draw_path("through", [(2, 2), (3, 2)], "ps_river"))
        self.on_engine(lambda e: e.doc.add_link((e.doc.sheet.layer, (2, 2)), (e.doc.sheet.layer, (3, 2))))
        self.on_engine(lambda e: e.doc.set_player_hide("icons", True))
        # Paint hex (4, 4) and immediately undo it -> undone change must NEVER reach players.
        n_pv_before = pv.n
        self.on_engine(lambda e: e.doc.set_paint((4, 4), "#4455aa"))
        self.assertTrue(dm.request("undo", {})["ok"])
        dm.pump()
        self.assertTrue(any(m.get("hold") == {"on": True, "held": True} for m in dm.numbered))

        # Player view screen still has the old look, old name, no icons/routes/portals.
        pv.pump()
        self.assertEqual(pv.n, n_pv_before)
        hov = pv.request("hover", {"h": [2, 2]})["value"]
        self.assertIn("OldTown", hov["title"])
        self.assertNotIn("NewKeep", hov["title"])
        self.assertEqual(self.on_engine(lambda e: e.doc_for(
            next(s for s in e.screens.values() if not s.sight.everything)
        ).effective_fill((2, 2))), "#228833")

        # Token move goes out LIVE during Hold!
        n_pv = pv.n
        self.assertTrue(dm.request("token.move", {"id": tid, "h": [3, 2]})["ok"])
        tok_msg = pv.pump(lambda m: m.get("n", 0) > n_pv)
        self.assertIsNotNone(tok_msg)
        self.assertEqual([[t["q"], t["r"]] for t in tok_msg["tokens"]], [[3, 2]])
        # Still no held map paint/name changes leaked with the token update!
        self.assertNotIn("looks", tok_msg)
        self.assertNotIn("routes", tok_msg)

        # Release sends everything held at once (NewKeep, red paint, route, portal; NOT undone (4, 4)).
        rel = dm.request("hold.release", {})
        self.assertTrue(rel["ok"])
        self.assertEqual(rel["value"], {"on": True, "held": False})
        snap = pv.pump(lambda m: m.get("t") == "snapshot")
        self.assertIsNotNone(snap)
        self.assertIn("2,2", snap["looks"])
        self.assertNotIn("4,4", snap["looks"])
        hov2 = pv.request("hover", {"h": [2, 2]})["value"]
        self.assertIn("NewKeep", hov2["title"])

        # Paint (5, 5) while Hold is still ON, then undo the ONLY held edit -> held returns False.
        self.on_engine(lambda e: e.doc.set_paint((5, 5), "#996633"))
        dm.pump()
        self.assertTrue(self.on_engine(lambda e: e.held_changes))
        n_pv_undo = pv.n
        dm.request("undo", {})
        dm.pump()
        self.assertFalse(self.on_engine(lambda e: e.held_changes))
        pv.pump()
        self.assertEqual(pv.n, n_pv_undo)

        # Turning Hold OFF with held changes releases them immediately too.
        self.on_engine(lambda e: e.doc.set_name([(3, 2)], "ReleasedAtOff"))
        dm.pump()
        off = dm.request("hold", {"on": False})
        self.assertEqual(off["value"], {"on": False, "held": False})
        snap_off = pv.pump(lambda m: m.get("t") == "snapshot")
        self.assertIsNotNone(snap_off)
        self.assertIn("ReleasedAtOff", pv.request("hover", {"h": [3, 2]})["value"]["title"])


if __name__ == "__main__":
    unittest.main()
