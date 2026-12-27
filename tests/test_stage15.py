"""Unit tests for Stage 15 (the engine, no browser), one class per step."""

import os
import unittest
from unittest import mock

from helpers import rgba_png
from stage12_helpers import EngineCase

from hexmap import deps
from hexmap.photos import import_picture, photo_name
from hexmap.rule_text import SYNTAX_HELP
from hexmap.shortcuts import Shortcuts, controls_text


class Step1502HelpEngineTest(EngineCase, unittest.TestCase):
    """15.02: Help menu requests (Controls, Auto-tag Rule Syntax, Install Pillow,
    Show Warnings Again, About) and key-table broadcasts on shortcut changes."""

    def test_controls_and_syntax(self):
        c = self.screen()
        r = c.request("help.controls")
        self.assertTrue(r["ok"])
        v = r["value"]
        self.assertEqual(v["title"], "Controls")
        self.assertEqual(v["text"], controls_text(Shortcuts()))
        self.assertIn("Orthodox layout", v["text"])
        self.assertIn("1: Select tool", v["text"])
        self.assertIn("A and D step", v["text"])

        r2 = c.request("help.syntax")
        self.assertTrue(r2["ok"])
        self.assertEqual(r2["value"], {"title": "Auto-tag rule syntax", "text": SYNTAX_HELP})

    def test_controls_follows_layout_and_key_changes_and_pushes_keys(self):
        c = self.screen()
        n = c.n
        self.on_engine(lambda e: (e.set_setting("shortcut_layout", "southpaw"),
                                  e.set_setting("shortcuts", {"view.fit": ["r"]})))
        c.pump(lambda m: m.get("n", 0) > n and "keys" in m)
        keys_msg = next(m["keys"] for m in reversed(c.since(n)) if "keys" in m)
        self.assertEqual(keys_msg["layout"], "southpaw")
        self.assertEqual(keys_msg["keys"]["view.fit"], ["r"])
        r = c.request("help.controls")
        self.assertIn("Southpaw layout", r["value"]["text"])
        self.assertIn("K and ; step", r["value"]["text"])
        self.assertIn("R: Fit grid to window", r["value"]["text"])
        self.assertIn("0: Select tool", r["value"]["text"])

    def test_pillow_warnings_and_about(self):
        c = self.screen()
        with mock.patch.object(deps, "pillow_available", return_value=True), \
                mock.patch.object(deps, "pillow_version", return_value="13.0.0"):
            r = c.request("help.pillow")
            self.assertEqual(r["value"], {
                "installed": True,
                "version": "13.0.0",
                "title": "Pillow",
                "text": "Pillow is already installed (13.0.0).",
            })
        with mock.patch.object(deps, "pillow_available", return_value=False):
            self.assertEqual(c.request("help.pillow")["value"], {"installed": False})

        self.on_engine(lambda e: e.set_setting("dont_ask", ["clear_paint"]))
        rw = c.request("help.warnings")
        self.assertEqual(rw["value"]["note"], "Questions you chose not to see will be asked again.")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("dont_ask")), [])

        ra = c.request("help.about")
        self.assertEqual(ra["value"]["title"], "About")
        folder = self.on_engine(lambda e: os.path.dirname(e.files.library.path))
        self.assertTrue(ra["value"]["text"].startswith("Hexplore\n\n"))
        self.assertIn("odd-r for pointy-top and odd-q for flat-top", ra["value"]["text"])
        self.assertIn(folder, ra["value"]["text"])


class Step1503ShortcutsEngineTest(EngineCase, unittest.TestCase):
    """15.03: Edit > Shortcuts... engine requests and persistence."""

    def test_state_layout_assign_conflict_clear_reset(self):
        c = self.screen()
        st = c.request("shortcuts.state")["value"]
        self.assertEqual(st["layout"], "orthodox")
        self.assertTrue(st["isDefault"])
        self.assertEqual(st["groups"][0]["commands"][0]["shortcut"], "1")

        # Layout switch
        r = c.request("shortcuts.layout", {"layout": "southpaw"})["value"]
        self.assertEqual(r["state"]["layout"], "southpaw")
        self.assertEqual(r["state"]["groups"][0]["commands"][0]["shortcut"], "0")
        self.assertIn("Southpaw layout", r["message"])
        self.assertEqual(self.on_engine(lambda e: e.settings.get("shortcut_layout")), "southpaw")

        # Check conflict when assigning "9" (used by Swatch Tool in Southpaw) to Select tool
        chk = c.request("shortcuts.check", {"cid": "tool.select", "spec": "9", "replace": True})["value"]
        self.assertIsNotNone(chk["conflict"])
        self.assertTrue(chk["conflict"]["canSwap"])
        self.assertIn("Swatch Tool", chk["conflict"]["text"])

        # Swap
        ra = c.request("shortcuts.assign", {"cid": "tool.select", "spec": "9", "replace": True, "swap": True})["value"]
        self.assertIn("Select tool", ra["message"])
        cmds = {cmd["id"]: cmd for g in ra["state"]["groups"] for cmd in g["commands"]}
        self.assertEqual(cmds["tool.select"]["shortcut"], "9")
        self.assertEqual(cmds["tool.paint"]["shortcut"], "0")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("shortcuts")),
                         {"tool.select": ["9"], "tool.paint": ["0"]})

        # Add a second key, Clear, Reset, Reset all
        radd = c.request("shortcuts.assign", {"cid": "tool.select", "spec": "r", "replace": False})["value"]
        cmds = {cmd["id"]: cmd for g in radd["state"]["groups"] for cmd in g["commands"]}
        self.assertEqual((cmds["tool.select"]["shortcut"], cmds["tool.select"]["also"]), ("9", "R"))

        rclr = c.request("shortcuts.clear", {"cid": "tool.select"})["value"]
        self.assertIn("has no key now", rclr["message"])
        cmds = {cmd["id"]: cmd for g in rclr["state"]["groups"] for cmd in g["commands"]}
        self.assertEqual(cmds["tool.select"]["shortcut"], "")

        rrst = c.request("shortcuts.reset", {"cid": "tool.select"})["value"]
        cmds = {cmd["id"]: cmd for g in rrst["state"]["groups"] for cmd in g["commands"]}
        self.assertEqual(cmds["tool.select"]["shortcut"], "0")
        self.assertEqual(cmds["tool.paint"]["shortcut"], "")  # 0 was taken back from Swatch Tool

        rall = c.request("shortcuts.reset_all")["value"]
        self.assertEqual(rall["message"], "All shortcuts are back to their defaults.")
        self.assertTrue(rall["state"]["isDefault"])
        self.assertEqual(c.request("shortcuts.reset_all")["value"]["message"],
                         "All shortcuts are already the defaults.")


class Step1504ShadingEngineTest(EngineCase, unittest.TestCase):
    """15.04: View > Elevation Shading... engine requests and settings."""

    def test_state_preview_and_settings(self):
        from hexmap import shadows
        from hexmap.model import GridSpec
        c = self.screen()
        st = c.request("shading.state")["value"]
        self.assertTrue(st["pointy"])
        self.assertEqual(len(st["spots"]), 13)
        self.assertEqual(len(st["preview"]["hexes"]), 19)
        self.assertEqual(st["pickerKeys"], {"specs": ["a", "d"], "text": "A and D"})

        # Enable elevation shading and turn light to 3 ("Right"): preview and map get shadows.
        r1 = c.request("shading.set", {"key": "elevation_shading", "value": True})["value"]
        self.assertTrue(r1["settings"]["elevation_shading"])
        self.assertGreater(len(r1["preview"]["shadows"]), 0)

        r2 = c.request("shading.set", {"key": "shadow_light", "value": 3})["value"]
        self.assertEqual(self.on_engine(lambda e: e.settings.get("shadow_light")), 3)
        self.assertGreater(len(r2["preview"]["shadows"]), 0)

        # Invalid value refused.
        bad = c.request("shading.set", {"key": "shadow_light", "value": 99})
        self.assertFalse(bad["ok"])

        # Tree shading and Southpaw picker keys.
        c.request("shading.set", {"key": "tree_shading", "value": "unique"})
        c.request("shading.set", {"key": "tree_light", "value": "above"})
        c.request("shading.set", {"key": "tree_width", "value": "same"})
        self.on_engine(lambda e: e.set_setting("shortcut_layout", "southpaw"))
        st2 = c.request("shading.state")["value"]
        self.assertEqual(st2["pickerKeys"], {"specs": ["k", "semicolon"], "text": "K and ;"})
        self.assertEqual(st2["settings"]["tree_light"], shadows.ABOVE)

        # Flat-top orientation updates spot names and preview.
        self.on_engine(lambda e: e.doc.new_map(GridSpec("Rectangle", False, 8, 6)))
        st3 = c.request("shading.state")["value"]
        self.assertFalse(st3["pointy"])
        names = {s["light"]: s["name"] for s in st3["spots"]}
        self.assertEqual(names[2], "Upper right side")


class Step1505ThemesEngineTest(EngineCase, unittest.TestCase):
    """15.05: View > Theme > Edit Themes... engine ops and light-theme worked-out rules."""

    def test_themes_lifecycle_and_light_rules(self):
        from hexmap import themes
        c = self.screen()
        st = c.request("themes.state")["value"]
        self.assertEqual(len(st["themes"]), 23)
        self.assertEqual(st["currentId"], themes.DEFAULT_THEME)
        self.assertEqual(len(st["roles"]), len(themes.ROLES))

        # Light theme preview computes worked-out roles by the light rules (12.13 / 15.05).
        light_given = {
            "background": "#f0ece4",
            "panels": "#faf8f4",
            "text": "#221d18",
            "accent": "#2d5f9a",
            "borders": "#cfc8bc",
        }
        pv = c.request("themes.preview", {"id": "t_light", "name": "Parchment Light",
                                          "given": light_given})["value"]
        self.assertTrue(pv["light"])
        self.assertEqual(pv["colors"]["warning"], themes.LIGHT_WARNING)
        self.assertEqual(pv["colors"]["disabled"],
                         themes.blend(light_given["text"], light_given["panels"], themes.LIGHT_DISABLED))
        self.assertEqual(pv["colors"]["map_tag"],
                         themes.blend(light_given["accent"], light_given["text"], 0.32))
        self.assertEqual(pv["empty"],
                         themes.blend(pv["colors"]["map"], light_given["text"], themes.LIGHT_EMPTY_SHARE))
        self.assertEqual(pv["warningText"], "")

        # Low contrast warns without blocking save.
        low = dict(light_given, text="#d5d0c8")
        low_pv = c.request("themes.preview", {"id": "t_low", "name": "Low", "given": low})["value"]
        self.assertIn("hard to read", low_pv["warningText"])

        # Saving adds user theme, activates it, and persists themes.json.
        saved = c.request("themes.save", {"id": "t_light", "name": "Parchment Light",
                                          "given": light_given, "dont_ask": True})["value"]
        self.assertEqual(saved["id"], "t_light")
        self.assertTrue(saved["light"])
        self.assertIn("theme_copy", self.on_engine(lambda e: e.settings.get("dont_ask")))
        st2 = c.request("themes.state")["value"]
        self.assertEqual(st2["currentId"], "t_light")
        saved_entry = next(t for t in st2["themes"] if t["id"] == "t_light")
        self.assertTrue(saved_entry["light"])
        self.assertFalse(saved_entry["builtin"])
        last = c.numbered[-1]
        self.assertEqual(last["theme"]["id"], "t_light")
        self.assertTrue(any(t["id"] == "t_light" for t in last["themes"]))

        # Built-in themes cannot be edited directly, renamed, or deleted.
        self.assertFalse(c.request("themes.save", {"id": themes.DEFAULT_THEME,
                                                   "name": "Hack", "given": light_given})["ok"])
        self.assertFalse(c.request("themes.rename", {"id": themes.DEFAULT_THEME, "name": "X"})["ok"])
        self.assertFalse(c.request("themes.delete", {"id": themes.DEFAULT_THEME})["ok"])

        # Duplicate, rename, and delete work cleanly; deleting active falls back to default.
        dup = c.request("themes.duplicate", {"id": "t_light"})["value"]
        self.assertEqual(dup["name"], "Parchment Light (copy)")
        ren = c.request("themes.rename", {"id": dup["id"], "name": "Renamed Parchment"})["value"]
        self.assertEqual(ren["name"], "Renamed Parchment")
        c.request("themes.delete", {"id": "t_light", "dont_ask": True})
        self.assertEqual(self.on_engine(lambda e: e.theme().id), themes.DEFAULT_THEME)


class Step1506NamingEngineTest(EngineCase, unittest.TestCase):
    """15.06: Edit > Placeholder Names... engine ops, live preview, scopes, and undo."""

    def test_preview_problems_scopes_and_undo(self):
        from stage12_helpers import inventory_map
        hs = self.on_engine(lambda e: inventory_map(e.doc))
        c = self.screen()

        st = c.request("naming.state")["value"]
        self.assertEqual(st["scope"], "all")
        self.assertIsNone(st["mapNaming"])

        # Preview with selected hex, testTags, and sample rows.
        pv = c.request("naming.preview", {
            "template": "{biome:3} | {biome:2} | {swatch} | Hex",
            "title": False,
            "testTags": ["t_forest"],
            "anchor": list(hs[0]),
        })["value"]
        self.assertEqual(pv["problem"], "")
        self.assertEqual(pv["selected"]["q"], hs[0][0])
        self.assertEqual(pv["testName"], "forest")
        self.assertGreaterEqual(len(pv["samples"]), 2)

        # Problematic template reports error and blocks save.
        bad = c.request("naming.preview", {"template": "{nowhere:1}", "title": True})["value"]
        self.assertIn("No top-level tag", bad["problem"])
        self.assertEqual(bad["testName"], "Fix the template first.")
        self.assertFalse(c.request("naming.save", {"scope": "map", "template": "{unclosed",
                                                    "title": True})["ok"])

        # Saving "This map only" creates one undo step on doc.naming.
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        c.request("naming.save", {"scope": "map", "template": "Custom | Hex", "title": True})
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)
        self.assertEqual(self.on_engine(lambda e: e.doc.naming["template"]), "Custom | Hex")

        # Saving "All maps" writes setting `placeholder` and resets doc.naming to default.
        c.request("naming.save", {"scope": "all", "template": "{swatch} | Tile", "title": False})
        self.assertEqual(self.on_engine(lambda e: e.settings.get("placeholder")),
                         {"template": "{swatch} | Tile", "title": False})
        self.assertIsNone(self.on_engine(lambda e: e.doc.naming))
        self.assertTrue(c.numbered[-1].get("names"))

        # Paint-only enforcement in Annotate.
        c.request("mode.set", {"mode": "annotate"})
        self.assertFalse(c.request("naming.state")["ok"])
        self.assertIn("Paint mode", c.request("mode.refused", {"cid": "edit.placeholder"})["value"]["note"])


class Step1507RulesEngineTest(EngineCase, unittest.TestCase):
    """15.07: Edit > Auto-tag Rules... builder ops inside a rule session."""

    def test_builder_ops_and_rule_session(self):
        from stage12_helpers import inventory_map
        hs = self.on_engine(lambda e: inventory_map(e.doc))
        c = self.screen()

        before_steps = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        st = c.request("rules.open")["value"]
        self.assertEqual(len(st["rules"]), 1)
        self.assertEqual(st["rules"][0]["name"], "Wet")
        self.assertIn("Adds \u201cruins\u201d to 10 hexes now.", st["status"])

        # Add a new rule using Field + Elevation + Neighbors + Group, all inside rule session.
        st2 = c.request("rules.new")["value"]
        nid = st2["selectedId"]
        self.assertEqual(len(st2["rules"]), 2)
        self.assertTrue(st2["pending"])
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_steps)

        # Undo waits while rule changes are pending.
        self.assertFalse(c.request("undo")["ok"])

        when = {
            "type": "group", "op": "or", "negate": False,
            "items": [
                {"type": "neighbors", "quant": "atleast", "count": 2, "tag": "t_deep_ocean", "negate": False},
                {"type": "field", "field": "f_population", "op": "gt", "value": "500"},
                {"type": "elevation", "op": "ge", "value": 0},
                {"type": "group", "op": "and", "negate": True, "items": [{"type": "tag", "tag": "t_city", "negate": False}]},
            ],
        }
        st3 = c.request("rules.update", {
            "id": nid, "name": "City Watch", "enabled": True, "add": "t_forest", "when": when,
        })["value"]
        self.assertIn("Adds \u201cforest\u201d", st3["status"])
        # No undo step yet; live map updated (`doc.auto`).
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_steps)
        self.assertTrue(self.on_engine(lambda e: any("t_forest" in tags for tags in e.doc.auto.values())))

        # Toggle, duplicate, move, delete.
        c.request("rules.toggle", {"id": nid})
        self.assertFalse(c.request("rules.state", {"selectedId": nid})["value"]["rules"][1]["enabled"])
        c.request("rules.toggle", {"id": nid})
        st4 = c.request("rules.duplicate", {"id": nid})["value"]
        did = st4["selectedId"]
        self.assertEqual(len(st4["rules"]), 3)
        st5 = c.request("rules.move", {"id": did, "delta": -1})["value"]
        self.assertEqual(st5["rules"][1]["id"], did)
        c.request("rules.delete", {"id": did})
        self.assertEqual(len(c.request("rules.state")["value"]["rules"]), 2)

        # Ending with keep=False restores everything with zero undo steps.
        c.request("rules.end", {"keep": False})
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_steps)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.rules)), 1)

        # Re-open, add, end with keep=True -> 1 undo step.
        c.request("rules.open")
        c.request("rules.new")
        c.request("rules.end", {"keep": True})
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_steps + 1)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.rules)), 2)

        # Annotate mode blocks rules.open.
        c.request("mode.set", {"mode": "annotate"})
        self.assertFalse(c.request("rules.open")["ok"])


class Step1508RulesFullEngineTest(EngineCase, unittest.TestCase):
    """15.08: rule library persistence, Advanced mode parsing, Apply and commit."""

    def test_library_advanced_and_apply_rollback(self):
        from stage12_helpers import inventory_map
        self.on_engine(lambda e: inventory_map(e.doc))
        c = self.screen()

        before_steps = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        st = c.request("rules.open")["value"]
        lib_ids = [r["id"] for r in st["library"]]
        self.assertIn("r_coast", lib_ids)

        # Add library rule to map and save a custom rule to working library (not saved to disk yet).
        st2 = c.request("rules.lib_add", {"libId": "r_coast"})["value"]
        self.assertEqual(len(st2["rules"]), 2)
        st3 = c.request("rules.new")["value"]
        nid = st3["selectedId"]
        c.request("rules.update", {"id": nid, "name": "Deep Woods", "add": "t_forest",
                                   "when": {"type": "group", "op": "and", "negate": False,
                                            "items": [{"type": "tag", "tag": "t_biome", "negate": False}]}})
        c.request("rules.lib_save", {"id": nid})
        # Discard restores library and map to opening state.
        c.request("rules.end", {"keep": False})
        self.assertEqual(len(self.on_engine(lambda e: e.files.rule_library)), 2)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.rules)), 1)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_steps)

        # Re-open, add library rule + Advanced nested group rule + save to library + Apply.
        c.request("rules.open")
        st_new = c.request("rules.new")["value"]
        nid2 = st_new["selectedId"]
        txt = c.request("rules.text_of", {"id": nid2})["value"]["text"]
        self.assertIn("THEN add", txt)

        bad = c.request("rules.parse_text", {"id": nid2, "text": "WHEN broken line\nTHEN add forest"})["value"]
        self.assertFalse(bad["ok"])
        self.assertIn("Line 1:", bad["errorText"])

        nested_text = (
            "RULE NestedRule\n"
            "WHEN ALL OF:\n"
            "    ANY OF:\n"
            "        ALL OF:\n"
            "            this hex has forest\n"
            "THEN add tag ruins"
        )
        ok = c.request("rules.parse_text", {"id": nid2, "text": nested_text})["value"]
        self.assertTrue(ok["ok"])
        self.assertFalse(ok["fitsBuilder"])

        c.request("rules.lib_save", {"id": nid2})
        ap = c.request("rules.apply")["value"]
        self.assertTrue(ap["applied"])
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_steps + 1)
        self.assertEqual(len(self.on_engine(lambda e: e.files.rule_library)), 3)

        # Remove from library and keep on close.
        c.request("rules.lib_remove", {"libId": nid2, "confirmed": True})
        c.request("rules.end", {"keep": True})
        self.assertEqual(len(self.on_engine(lambda e: e.files.rule_library)), 2)


class Step1509EditorEngineTest(EngineCase, unittest.TestCase):
    """15.09: Icon editor engine session: hex icons, copies/tag scopes, inherited toggle,
    drag move/scale/rotate, Save to palette, Unlink, and ValueSession for tags."""

    def test_hex_session_layers_scopes_drag_and_tag_value(self):
        from stage12_helpers import inventory_map
        hs = self.on_engine(lambda e: inventory_map(e.doc))
        c = self.screen()

        # hs[40] has p_star (copied on hs[41]); hs[20] has inherited t_city icon.
        st = c.request("editor.open_hex", {"h": list(hs[40])})["value"]
        sid = st["sid"]
        self.assertEqual(st["layers"][0]["label"], "Star")
        self.assertEqual(st["copyCount"], 2)
        iid = st["selectedId"]

        # Duplicate + Move + Delete own icon -> 1 undo step each.
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        st_dup = c.request("editor.duplicate", {"sid": sid, "id": iid})["value"]
        self.assertEqual(len(st_dup["layers"]), 2)
        dup_id = st_dup["selectedId"]
        c.request("editor.move", {"sid": sid, "id": dup_id, "delta": -1})
        st_del = c.request("editor.delete", {"sid": sid, "id": dup_id})["value"]
        self.assertEqual(len(st_del["layers"]), 1)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 3)

        # Scope "copies" edits both hs[40] and hs[41].
        c.request("editor.select", {"sid": sid, "id": iid})
        c.request("editor.scope", {"sid": sid, "scope": "copies"})
        c.request("editor.set", {"sid": sid, "id": iid, "props": {"rotation": 45.0, "scale": 150},
                                 "merge": False, "percent": True})
        rot41 = self.on_engine(lambda e: e.doc.cells[hs[41]].icons[0].rotation)
        self.assertAlmostEqual(rot41, 45.0)

        # Unlink separates hs[40]'s icon from hs[41].
        st_un = c.request("editor.unlink", {"sid": sid, "id": iid})["value"]
        self.assertEqual(st_un["copyCount"], 1)

        # Save to icon palette adds a copy to "My icons" (with position or without).
        from hexmap.icon_palettes import MY_ICONS
        c.request("editor.save_palette", {"sid": sid, "id": iid, "name": "Gold Star", "keepPosition": True})
        pal_mine = self.on_engine(lambda e: next(p for p in e.doc.all_icon_palettes() if p.name == MY_ICONS).icons)
        self.assertTrue(any(ic.name == "Gold Star" for ic in pal_mine))

        # A drag: the press starts it, the screen draws it alone, the drop sends the last
        # place (editor.drag_end): one undo step.
        before_drag = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        pr = c.request("editor.press", {"sid": sid, "x": 215.0, "y": 215.0})["value"]
        self.assertIsNotNone(pr["drag"])
        self.assertEqual(pr["drag"]["kind"], "move")
        self.assertEqual(set(pr["drag"]["start"]), {"x", "y", "scale", "rotation"})
        c.request("editor.drag_end", {"sid": sid, "props": {"x": 0.25, "y": -0.1}})
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_drag + 1)
        self.assertAlmostEqual(self.on_engine(lambda e: e.doc.cells[hs[40]].icons[0].x), 0.25)

        # Pattern icon works with workedChoice (own/darker/lighter/fill).
        pat_icon_id = self.on_engine(lambda e: e.doc.icon_palette("ipal_terrain_patterns").icons[0].id)
        st_pat = c.request("editor.add", {"sid": sid, "paletteId": "ipal_terrain_patterns", "iconId": pat_icon_id})["value"]
        pat_id = st_pat["selectedId"]
        c.request("editor.set", {"sid": sid, "id": pat_id, "props": {"side": "lighter", "fill": None}, "merge": False})
        st_pat2 = c.request("editor.state", {"sid": sid})["value"]
        self.assertEqual(st_pat2["selected"]["workedChoice"], "lighter")
        c.request("editor.close", {"sid": sid, "ok": True})

        # Inherited icon on hs[20] (t_city): Delete hides it, Delete again brings it back.
        from hexmap.icon_palettes import default_tag_icon
        self.on_engine(lambda e: e.doc.update_tag("t_city", icon=default_tag_icon(), advanced=True))
        st20 = c.request("editor.open_hex", {"h": list(hs[20])})["value"]
        sid20 = st20["sid"]
        inh_id = next(l["id"] for l in st20["layers"] if l["kind"] == "tag")
        st20_off = c.request("editor.delete", {"sid": sid20, "id": inh_id})["value"]
        self.assertTrue(next(l for l in st20_off["layers"] if l["id"] == inh_id)["hidden"])
        st20_back = c.request("editor.delete", {"sid": sid20, "id": inh_id})["value"]
        self.assertFalse(next(l for l in st20_back["layers"] if l["id"] == inh_id)["hidden"])
        c.request("editor.close", {"sid": sid20, "ok": True})

        # Showcase mode refuses hex icon edits.
        c.request("mode.set", {"mode": "showcase"})
        st_show = c.request("editor.open_hex", {"h": list(hs[40])})["value"]
        self.assertFalse(c.request("editor.set", {"sid": st_show["sid"], "id": st_show["selectedId"],
                                                  "props": {"scale": 120}})["ok"])
        c.request("editor.close", {"sid": st_show["sid"], "ok": True})
        c.request("mode.set", {"mode": "paint"})

        # ValueSession edits a tag icon draft without touching map hexes until returned on close.
        before_val = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        vst = c.request("editor.open_value", {"icon": None, "base": "#4f7fb8", "title": "Icon for tag: Hero"})["value"]
        vsid = vst["sid"]
        viid = vst["selectedId"]
        c.request("editor.set", {"sid": vsid, "id": viid, "props": {"shape": "diamond", "fill": "#ffcc00"}, "merge": False})
        res = c.request("editor.close", {"sid": vsid, "ok": True})["value"]["result"]
        self.assertEqual(res["shape"], "diamond")
        self.assertEqual(res["fill"], "#ffcc00")
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before_val)


class Step1510PalettesEngineTest(EngineCase, unittest.TestCase):
    """15.10: Edit > Palettes... ops, .hexpalette import/export, swatch-tag link prompt,
    SwatchSession and DraftSwatchSession."""

    def test_palettes_crud_import_export_and_swatch_sessions(self):
        import tempfile
        from stage12_helpers import inventory_map
        hs = self.on_engine(lambda e: inventory_map(e.doc))
        c = self.screen()

        # Paint-only gate on palettes.open.
        c.request("mode.set", {"mode": "annotate"})
        self.assertFalse(c.request("palettes.open")["ok"])
        c.request("mode.set", {"mode": "paint"})

        st = c.request("palettes.open")["value"]
        builtin_id = st["palettes"][0]["id"]
        self.assertTrue(st["paletteBuiltin"])

        # Duplicate built-in, rename, add color swatch, move & remove.
        dup = c.request("palettes.duplicate", {"paletteId": builtin_id})["value"]
        pid = dup["selectedPaletteId"]
        self.assertFalse(dup["paletteBuiltin"])
        c.request("palettes.rename", {"paletteId": pid, "name": "Campaign Colors"})
        add = c.request("palettes.add_color", {"paletteId": pid, "color": "#112233"})["value"]
        sw_id = add["selectedSwatchId"]
        self.assertEqual(add["swatches"][-1]["kindText"], "#112233")

        # Paint a hex with raw #112233, then tag swatch -> asks to link unlinked hex!
        self.on_engine(lambda e: e.doc.set_paint(hs[15], "#112233"))
        ask = c.request("palettes.set_tags", {"paletteId": pid, "swatchId": sw_id, "tags": ["t_forest"]})["value"]
        self.assertIn("ask", ask)
        self.assertEqual(ask["ask"]["title"], "Add tag")
        c.request("palettes.set_tags", {"paletteId": pid, "swatchId": sw_id, "tags": ["t_forest"], "link": True})
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[hs[15]].swatch), (pid, sw_id))

        # SwatchSession: edit live layers, rename, change color -> propagates to linked hex.
        sst = c.request("editor.open_swatch", {"paletteId": pid, "swatchId": sw_id})["value"]
        ssid = sst["sid"]
        c.request("editor.swatch_rename", {"sid": ssid, "name": "Deep Jade"})
        c.request("editor.swatch_color", {"sid": ssid, "color": "#1a4d3e"})
        c.request("editor.add", {"sid": ssid, "paletteId": "ipal_shapes", "iconId": "p_star"})
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[hs[15]].paint), "#1a4d3e")
        c.request("editor.close", {"sid": ssid, "ok": True})

        # Built-in swatch opens read-only.
        bsw_id = st["swatches"][0]["id"]
        bst = c.request("editor.open_swatch", {"paletteId": builtin_id, "swatchId": bsw_id})["value"]
        self.assertFalse(c.request("editor.swatch_rename", {"sid": bst["sid"], "name": "No"})["ok"])
        c.request("editor.close", {"sid": bst["sid"], "ok": True})

        # Export & Import round-trip via .hexpalette file.
        with tempfile.TemporaryDirectory() as td:
            pfile = os.path.join(td, "campaign.hexpalette")
            exp = c.request("palettes.export", {"paletteId": pid, "path": pfile})["value"]
            self.assertTrue(exp["exported"])
            self.assertTrue(os.path.exists(pfile))
            imp = c.request("palettes.import", {"path": pfile})["value"]
            imp_pid = imp["selectedPaletteId"]
            self.assertNotEqual(imp_pid, pid)
            self.assertEqual(imp["swatches"][-1]["name"], "Deep Jade")
            c.request("palettes.delete", {"paletteId": imp_pid})

        # DraftSwatchSession: cancel leaves palette unchanged, OK creates swatch in 1 undo step.
        before = self.on_engine(lambda e: len(e.doc.history.undo_stack))
        count_before = len(self.on_engine(lambda e: e.doc.palette(pid).swatches))
        dst1 = c.request("editor.open_swatch_draft", {"paletteId": pid, "fill": "#abcdef"})["value"]
        c.request("editor.swatch_rename", {"sid": dst1["sid"], "name": "Aborted"})
        c.request("editor.close", {"sid": dst1["sid"], "ok": False})
        self.assertEqual(len(self.on_engine(lambda e: e.doc.palette(pid).swatches)), count_before)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before)

        dst2 = c.request("editor.open_swatch_draft", {"paletteId": pid, "fill": "#abcdef"})["value"]
        c.request("editor.swatch_rename", {"sid": dst2["sid"], "name": "Sky Swatch"})
        c.request("editor.swatch_tags", {"sid": dst2["sid"], "tags": ["t_forest"]})
        c.request("editor.add", {"sid": dst2["sid"], "paletteId": "ipal_shapes", "iconId": "p_star"})
        res2 = c.request("editor.close", {"sid": dst2["sid"], "ok": True})["value"]["result"]
        self.assertEqual(res2["palette"], pid)
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), before + 1)
        last_sw = self.on_engine(lambda e: e.doc.palette(pid).swatches[-1])
        self.assertEqual((last_sw.name, last_sw.tags, len(last_sw.icons)), ("Sky Swatch", ["t_forest"], 1))


class Step1511SwatchRowEngineTest(EngineCase, unittest.TestCase):
    """15.11: palettes.new_swatch (Paint vs Annotate, built-in copy offer, custom color)."""

    def test_new_swatch_builtin_offer_and_mode_guard(self):
        c = self.screen()
        # Annotate mode blocks new_swatch with Paint-only message.
        c.request("mode.set", {"mode": "annotate"})
        err = c.request("palettes.new_swatch")
        self.assertFalse(err["ok"])
        self.assertIn("Paint", err["error"])
        c.request("mode.set", {"mode": "paint"})

        # Built-in active palette offers copy first without modifying palettes yet.
        before = len(self.on_engine(lambda e: e.doc.all_palettes()))
        c.request("swatch", {"special": "air"})
        ask = c.request("palettes.new_swatch")["value"]
        self.assertIn("askBuiltin", ask)
        self.assertIn("Make an editable copy", ask["askBuiltin"]["text"])
        self.assertEqual(len(self.on_engine(lambda e: e.doc.all_palettes())), before)

        # Confirmed copy duplicates built-in, uses it, and defaults Air/Void start fill to #9e9e9e.
        got = c.request("palettes.new_swatch", {"copyBuiltin": True})["value"]
        self.assertEqual(got["fill"], "#9e9e9e")
        pid = got["paletteId"]
        self.assertEqual(self.on_engine(lambda e: e.doc.active_palette), pid)
        self.assertIn("(copy)", self.on_engine(lambda e: e.doc.palette(pid).name))

        # Custom fill carries directly into draft start fill.
        c.request("swatch", {"color": "#114477"})
        got2 = c.request("palettes.new_swatch")["value"]
        self.assertEqual((got2["paletteId"], got2["fill"]), (pid, "#114477"))


class Step1512IconPalettesEngineTest(EngineCase, unittest.TestCase):
    """15.12: icon_palettes.* ops, PaletteIconSession, DraftPaletteIconSession, ask_to_link."""

    def test_icon_palettes_crud_and_sessions(self):
        c = self.screen()
        # Mode guard in Annotate.
        c.request("mode.set", {"mode": "annotate"})
        err = c.request("icon_palettes.open")
        self.assertFalse(err["ok"])
        self.assertIn("Paint", err["error"])
        c.request("mode.set", {"mode": "paint"})

        # Open shows built-in Shapes first and its icons as drawn items.
        opened = c.request("icon_palettes.open")["value"]
        self.assertTrue(opened["builtin"])
        self.assertGreater(len(opened["icons"]), 0)
        arrows = c.request("icon_palettes.state", {"paletteId": "ipal_arrows"})["value"]
        self.assertGreater(len(arrows["iconDefs"]), 0)

        # + offer on built-in does not duplicate until confirmed.
        ask = c.request("icon_palettes.new_icon")["value"]
        self.assertIn("askBuiltin", ask)
        self.assertIn("Make an editable copy", ask["askBuiltin"]["text"])
        got = c.request("icon_palettes.new_icon", {"copyBuiltin": True})["value"]
        pid = got["paletteId"]
        self.assertEqual(self.on_engine(lambda e: e.doc.active_icon_palette), pid)

        # Draft session: Cancel adds nothing; OK adds 1 icon at end in 1 undo step.
        n0 = len(self.on_engine(lambda e: e.doc.icon_palette(pid).icons))
        u0 = len(self.on_engine(lambda e: e.doc.history.undo_stack))
        d1 = c.request("editor.open_palette_icon_draft", {"paletteId": pid, "draft": got["draft"]})["value"]
        c.request("editor.icon_rename", {"sid": d1["sid"], "name": "Dropped"})
        c.request("editor.close", {"sid": d1["sid"], "ok": False})
        self.assertEqual(len(self.on_engine(lambda e: e.doc.icon_palette(pid).icons)), n0)

        d2 = c.request("editor.open_palette_icon_draft", {"paletteId": pid, "draft": got["draft"]})["value"]
        c.request("editor.icon_rename", {"sid": d2["sid"], "name": "Camp"})
        c.request("editor.icon_keep", {"sid": d2["sid"], "keep": True})
        c.request("editor.icon_tags", {"sid": d2["sid"], "tags": ["t_forest"]})
        res = c.request("editor.close", {"sid": d2["sid"], "ok": True})["value"]["result"]
        self.assertEqual(res["palette"], pid)
        new_iid = res["icon"]
        self.assertEqual(len(self.on_engine(lambda e: e.doc.history.undo_stack)), u0 + 1)
        ic = self.on_engine(lambda e: e.doc.palette_icon(new_iid))
        self.assertEqual((ic.name, ic.keeps_position, ic.carried_tags), ("Camp", True, ["t_forest"]))

        # Live session + ask_to_link on an unlinked hex copy of the palette icon.
        from hexmap.icons import Icon
        h = self.on_engine(lambda e: e.doc.view_order[0])
        self.on_engine(lambda e: e.doc.place_icon([h], Icon(shape=ic.shape, fill=ic.fill,
                                                        outline=ic.outline)))
        live = c.request("editor.open_palette_icon", {"paletteId": pid, "iconId": new_iid})["value"]
        ask_link = c.request("editor.icon_tags", {"sid": live["sid"], "tags": ["t_forest", "t_town"]})["value"]
        self.assertIn("ask", ask_link)
        c.request("editor.icon_tags", {"sid": live["sid"], "tags": ["t_forest", "t_town"], "link": True})
        self.assertIn("t_town", self.on_engine(lambda e: e.doc.effective_tags(e.doc.cells[h], h=h)))
        c.request("editor.close", {"sid": live["sid"], "ok": False})

        # Palette rename, rename icon, move icon, remove icon, delete palette.
        c.request("icon_palettes.rename", {"paletteId": pid, "name": "Campaign Icons"})
        self.assertEqual(self.on_engine(lambda e: e.doc.icon_palette(pid).name), "Campaign Icons")
        c.request("icon_palettes.rename_icon", {"paletteId": pid, "iconId": new_iid, "name": "Tent"})
        self.assertEqual(self.on_engine(lambda e: e.doc.palette_icon(new_iid).name), "Tent")
        c.request("icon_palettes.remove_icon", {"paletteId": pid, "iconId": new_iid})
        self.assertIsNone(self.on_engine(lambda e: e.doc.palette_icon(new_iid)))
        c.request("icon_palettes.delete", {"paletteId": pid})
        self.assertIsNone(self.on_engine(lambda e: e.doc.icon_palette(pid)))


class Step1513RoutePalettesEngineTest(EngineCase, unittest.TestCase):
    """15.13: route_palettes.* ops, route_joints live preview, style CRUD & usage confirms."""

    def test_route_palettes_styles_preview_and_guards(self):
        c = self.screen()
        c.request("mode.set", {"mode": "annotate"})
        err = c.request("route_palettes.open")
        self.assertFalse(err["ok"])
        self.assertIn("Paint", err["error"])
        c.request("mode.set", {"mode": "paint"})

        opened = c.request("route_palettes.open")["value"]
        self.assertTrue(opened["builtin"])
        self.assertGreater(len(opened["styles"]), 0)

        # + on built-in offers editable copy first.
        ask = c.request("route_palettes.start_new_style")["value"]
        self.assertIn("askBuiltin", ask)
        started = c.request("route_palettes.start_new_style", {"copyBuiltin": True})["value"]
        pid = started["paletteId"]
        self.assertIn("(copy)", self.on_engine(lambda e: e.doc.route_palette(pid).name))

        # Live preview runs through route_joints for Wavy/Dashed/Through/Between.
        pv_wavy = c.request("route_palettes.preview_style", {"values": {
            "line": "wavy", "shape": "curved", "width": 0.2, "color": "#2288cc",
            "border": True, "border_color": "#111111", "placement": "through",
        }})["value"]
        self.assertEqual((pv_wavy["w"], pv_wavy["h"]), (230, 150))
        self.assertEqual(len(pv_wavy["hexes"]), 10)
        self.assertGreaterEqual(len(pv_wavy["strokes"]), 2)

        # Save new style -> picks it cleanly; undoable.
        vals = dict(started["values"], name="Lava Flow", line="wavy", placement="through", tags=["t_forest"])
        created = c.request("route_palettes.save_new_style", {"paletteId": pid, "values": vals})["value"]
        sid = created["createdStyleId"]
        self.assertEqual(self.on_engine(lambda e: e.doc.path_style(sid).name), "Lava Flow")

        # Draw a route using this style, then delete style -> asks with usage count -> deletes cleanly.
        from hexmap.paths import THROUGH
        self.on_engine(lambda e: e.doc.draw_path(THROUGH, [(0, 0), (1, 0)], sid))
        ask_del = c.request("route_palettes.delete_style", {"styleId": sid})["value"]
        self.assertIn("askConfirm", ask_del)
        self.assertIn("1 route uses", ask_del["askConfirm"]["text"])
        c.request("route_palettes.delete_style", {"styleId": sid, "confirmed": True})
        self.assertIsNone(self.on_engine(lambda e: e.doc.path_style(sid)))

        # Built-in edit reuses twin on existing "(copy)", and offers copy when none exists yet.
        reuse = c.request("route_palettes.start_edit_style", {"styleId": "ps_road"})["value"]
        self.assertEqual(reuse["values"]["name"], "Road")
        ug_id = self.on_engine(lambda e: next(s.id for p in e.doc.all_route_palettes()
                                              if p.builtin and "Underground" in p.name
                                              for s in p.styles))
        ask_twin = c.request("route_palettes.start_edit_style", {"styleId": ug_id})["value"]
        self.assertIn("askConfirm", ask_twin)
        ed = c.request("route_palettes.start_edit_style", {"styleId": ug_id, "copyBuiltin": True})["value"]
        c.request("route_palettes.save_edit_style", {"styleId": ed["styleId"],
                  "values": dict(ed["values"], name="Wide Tunnel", width=0.22)})
        self.assertEqual(self.on_engine(lambda e: e.doc.path_style(ed["styleId"]).name), "Wide Tunnel")

        # New, rename, delete empty palette.
        np = c.request("route_palettes.new", {"name": "Extra Routes"})["value"]
        npid = np["selectedPaletteId"]
        c.request("route_palettes.rename", {"paletteId": npid, "name": "Renamed Routes"})
        self.assertEqual(self.on_engine(lambda e: e.doc.route_palette(npid).name), "Renamed Routes")
        c.request("route_palettes.delete", {"paletteId": npid, "confirmed": True})
        self.assertIsNone(self.on_engine(lambda e: e.doc.route_palette(npid)))


class Step1514PictureIconsEngineTest(EngineCase, unittest.TestCase):
    """15.14: Picture icons (Image shape), alpha preservation, save compatibility,
    needPillow check, and full map + user-data round trip."""

    def _make_png(self, path, fill=(0, 0, 0, 0), size=(64, 64), box=None, box_color=None):
        with open(path, "wb") as f:
            f.write(rgba_png(size[0], size[1], fill, box, box_color))
        return path

    def _picture(self, path):
        """(name, bytes) of a picture as Choose... keeps it: imported with Pillow where it is
        installed, else the file as it is (it is already a PNG)."""
        if deps.pillow_available():
            return import_picture(path)[:2]
        with open(path, "rb") as f:
            data = f.read()
        return photo_name(data), data

    def test_icon_shape_dict_compat_and_import(self):
        from hexmap.icons import IMAGE, SHAPES, Icon
        from hexmap.looks import icon_def
        from hexmap.model import MARKER_SHAPES
        from hexmap.photos import MAX_SIDE

        self.assertEqual(SHAPES[-1], ("image", "Image"))
        self.assertNotIn("image", MARKER_SHAPES)

        trans_path = self._make_png(os.path.join(self.tmp, "hero.png"),
                                    box=(10, 10, 40, 40), box_color=(220, 40, 180, 255))
        opaque_path = self._make_png(os.path.join(self.tmp, "box.png"), (20, 120, 220, 255))
        big_path = self._make_png(os.path.join(self.tmp, "big.png"), (10, 200, 100, 0), size=(1400, 700))

        if deps.pillow_available():
            t_name, _t_bytes, t_alpha = import_picture(trans_path)
            o_name, _o_bytes, o_alpha = import_picture(opaque_path)
            _b_name, b_bytes, b_alpha = import_picture(big_path)
            self.assertTrue(t_alpha)
            self.assertFalse(o_alpha)
            self.assertTrue(b_alpha)
            self.assertTrue(t_name.endswith(".png"))
            self.assertNotEqual(t_name, o_name)

            import io
            from PIL import Image
            with Image.open(io.BytesIO(b_bytes)) as shrunk:
                self.assertLessEqual(max(shrunk.size), MAX_SIDE)
                self.assertEqual(shrunk.mode, "RGBA")
        else:
            # Without Pillow nothing is imported (Choose... offers to install it, the next
            # test); a picture icon made where it is installed still saves and draws.
            t_name = self._picture(trans_path)[0]

        ic = Icon(shape=IMAGE, picture=t_name, picture_name="hero.png",
                  picture_transparent=True, rotation=45, flip_h=True, shadow=True, clip=True)
        d = ic.to_dict()
        # Written as empty text icon with picture key so older builds keep it without drawing it.
        self.assertEqual(d["shape"], "text")
        self.assertEqual(d["text"], "")
        self.assertEqual(d["picture"], t_name)
        again = Icon.from_dict(d)
        self.assertEqual(again.shape, IMAGE)
        self.assertEqual(again.picture, t_name)
        self.assertEqual(again.picture_name, "hero.png")
        self.assertTrue(again.picture_transparent)

        look = icon_def(ic, True)
        self.assertEqual(look["k"], "i")
        self.assertEqual(look["p"], t_name)
        self.assertEqual(look["rot"], 45.0)
        self.assertEqual(look.get("fh"), 1)
        self.assertEqual(look.get("sh"), 1)
        self.assertEqual(look.get("cl"), 1)

    def test_choose_picture_pillow_gate_and_empty_user_data_round_trip(self):
        import tempfile
        from hexmap.door import Engine
        from hexmap.icons import IMAGE, Icon
        from hexmap.storage import read_map

        c = self.screen()
        self.on_engine(lambda e: e.doc.set_paint((0, 0), "#335577"))
        ed = c.request("editor.open_hex", {"h": [0, 0]})["value"]
        sid = ed["sid"]
        self.assertEqual(ed["shapes"][-1], ["image", "Image"])

        # Add an icon, switch shape to "image".
        c.request("editor.add", {"sid": sid, "paletteId": "ipal_shapes", "iconId": "p_star"})
        st = c.request("editor.set", {"sid": sid, "props": {"shape": "image"}})["value"]
        self.assertEqual(st["selected"]["shape"], "image")

        # Without Pillow, editor.choose_picture offers to install Pillow.
        with mock.patch.object(deps, "pillow_available", return_value=False):
            need = c.request("editor.choose_picture", {"sid": sid})["value"]
            self.assertIn("pillow", need)

        # Choose opaque picture, then transparent picture.
        opaque_path = self._make_png(os.path.join(self.tmp, "opaque.png"), (230, 120, 30, 255))
        trans_path = self._make_png(os.path.join(self.tmp, "tree.png"),
                                    box=(16, 12, 48, 52), box_color=(40, 210, 90, 255))
        if deps.pillow_available():
            st_op = c.request("editor.choose_picture", {"sid": sid, "path": opaque_path})["value"]
            self.assertFalse(st_op["selected"]["pictureTransparent"])
            self.assertEqual(st_op["selected"]["pictureName"], "opaque.png")

            st_tr = c.request("editor.choose_picture", {"sid": sid, "path": trans_path})["value"]
            pic_asset = st_tr["selected"]["picture"]
            self.assertTrue(st_tr["selected"]["pictureTransparent"])
            self.assertEqual(st_tr["selected"]["pictureName"], "tree.png")
        else:
            # Without Pillow a file chosen gets the same offer; the rest of this test opens a
            # map with a picture icon made where Pillow is installed, put as Choose... puts it.
            self.assertIn("pillow", c.request("editor.choose_picture",
                                              {"sid": sid, "path": trans_path})["value"])
            pic_asset, pic_bytes = self._picture(trans_path)
            self.on_engine(lambda e: e.files.photo_store.write(pic_asset, pic_bytes))
            c.request("editor.set", {"sid": sid, "props": {
                "picture": pic_asset, "picture_name": "tree.png", "picture_transparent": True}})
        self.assertIsNotNone(self.on_engine(lambda e: e.files.photo_store.read(pic_asset)))

        # Adjust transforms + save to icon palette (becomes global "My icons").
        c.request("editor.set", {"sid": sid, "props": {
            "x": 0.15, "y": -0.1, "scale": 140, "rotation": 30,
            "flip_h": True, "opacity": 80, "shadow": True, "clip": True,
        }})
        c.request("editor.save_palette", {"sid": sid, "name": "Pine Tree"})
        c.request("editor.close", {"sid": sid, "ok": True})

        # Also put a picture icon on a map tag so photo_refs includes tag icons.
        tag_pic_path = self._make_png(os.path.join(self.tmp, "crest.png"),
                                      box=(20, 20, 44, 44), box_color=(200, 50, 50, 255))
        tag_asset, tag_bytes = self._picture(tag_pic_path)
        self.on_engine(lambda e: e.files.photo_store.write(tag_asset, tag_bytes))
        self.on_engine(lambda e: e.doc.update_tag(
            "t_forest", icon=Icon(shape=IMAGE, picture=tag_asset, picture_name="crest.png"),
        ))
        self.on_engine(lambda e: (
            e.doc.set_paint((1, 0), "#336633"),
            e.doc.assign_tag([(1, 0)], "t_forest"),
        ))

        self.assertTrue(self.on_engine(lambda e: e.doc.cells[(0, 0)].icons[0].picture))

        map_path = os.path.join(self.tmp, "pictures_roundtrip.hexmap")
        self.on_engine(lambda e: e.save(map_path))

        # Open saved map in a brand-new Engine + Door with EMPTY user_data!
        from hexmap.server import Door
        from stage12_helpers import ScreenClient
        empty_ud = tempfile.mkdtemp(dir=self.tmp)
        old_env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = empty_ud
        e2 = Engine(path=map_path).start()
        d2 = Door(e2).start()
        c2 = ScreenClient(d2)
        try:
            data, _notice = read_map(map_path)
            self.assertIn("assets/photos/" + pic_asset, data.assets)
            self.assertIn("assets/photos/" + tag_asset, data.assets)
            got_pic = e2.picture(pic_asset)
            got_tag = e2.picture(tag_asset)
            self.assertIsNotNone(got_pic)
            self.assertIsNotNone(got_tag)
            self.assertEqual(got_pic[1], "image/png")
            ic2 = e2.doc.cells[(0, 0)].icons[0]
            self.assertEqual(ic2.shape, IMAGE)
            self.assertEqual(ic2.picture, pic_asset)
            self.assertEqual(ic2.picture_name, "tree.png")
            self.assertTrue(ic2.shadow)
            self.assertTrue(ic2.clip)
            self.assertTrue(ic2.flip_h)
            self.assertAlmostEqual(ic2.opacity, 0.8)
            snap = c2.hello()
            self.assertTrue(any(d.get("k") == "i" and d.get("p") == pic_asset
                                for d in snap["icons"].values()))
        finally:
            c2.close()
            d2.stop()
            e2.stop()
            if old_env is None:
                os.environ.pop("HEXMAP_USER_DATA", None)
            else:
                os.environ["HEXMAP_USER_DATA"] = old_env


class Step1515ExportEngineTest(EngineCase, unittest.TestCase):
    """15.15: File > Export Image... (door_export, settings persistence, Showcase guard,
    SingleLevelBuilder, and /export upload security checks)."""

    def _post(self, path, data, headers=None):
        import urllib.error
        import urllib.request
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.door.port}{path}",
            data=data,
            headers=headers or {},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_export_open_start_modes_and_upload_security(self):
        from hexmap.door_export import DEFAULTS, MAX_UPLOAD_BYTES
        from hexmap.photos import AIR, VOID

        c = self.screen()
        self.on_engine(lambda e: (
            e.doc.set_paint((0, 0), "#33aa55"),
            e.doc.set_paint((1, 0), VOID),
        ))

        opened = c.request("export.open", {})["value"]
        self.assertEqual(opened["what"], "Exports the Base Scale, whole.")
        self.assertEqual(opened["choices"], DEFAULTS)

        # Showcase refuses export.
        c.request("mode.set", {"mode": "showcase"})
        denied = c.request("export.open", {})
        self.assertFalse(denied["ok"])
        c.request("mode.set", {"mode": "paint"})

        # Over 10 million pixels is refused by export.start.
        from hexmap.model import GridSpec
        self.on_engine(lambda e: e.doc.set_grid(GridSpec(columns=20, rows=20)))
        over2 = c.request("export.start", {"choices": dict(DEFAULTS, size_by="hex", hex_px=400)})
        self.assertFalse(over2["ok"])

        # Cancel in native Save window -> returns None, no pending export token.
        class CancelNative:
            def ask_export_path(self, *_a):
                return None

        self.on_engine(lambda e: setattr(e, "native", CancelNative()))
        cancelled = c.request("export.start", {"choices": dict(DEFAULTS, hex_px=30)})
        self.assertTrue(cancelled["ok"])
        self.assertIsNone(cancelled.get("value"))

        # Picked path in Save window: client-supplied path in args is ignored!
        picked = os.path.join(self.tmp, "picked_export.png")
        rogue = os.path.join(self.tmp, "rogue_export.png")

        class PickNative:
            def __init__(self, p):
                self.path = p
            def ask_export_path(self, *_a):
                return self.path

        self.on_engine(lambda e: setattr(e, "native", PickNative(picked)))
        started = c.request("export.start", {
            "choices": dict(DEFAULTS, format="png", hex_px=32, labels=True),
            "path": rogue,
        })["value"]
        token = started["token"]
        scene = started["scene"]
        self.assertEqual(scene["format"], "png")
        self.assertEqual(self.on_engine(lambda e: e.settings.get("export")["hex_px"]), 32)

        # Security checks on POST /s/<secret>/export:
        png_bytes = b"\x89PNG\r\n\x1a\n" + b"0" * 32
        secret = self.door.secret
        st, _ = self._post(f"/s/wrongsecret/export?token={token}", png_bytes)
        self.assertEqual(st, 403)
        st, _ = self._post(f"/s/{secret}/export?token={token}", png_bytes,
                           headers={"Host": "evil.example:80"})
        self.assertEqual(st, 403)
        st, _ = self._post(f"/s/{secret}/export?token={token}", png_bytes,
                           headers={"Origin": "http://evil.example"})
        self.assertEqual(st, 403)
        st, _ = self._post(f"/s/{secret}/export?token={token}", png_bytes,
                           headers={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(st, 403)
        # Oversized upload (> MAX_UPLOAD_BYTES) is rejected (413) cleanly without writing.
        import socket as _sock
        with _sock.create_connection(("127.0.0.1", self.door.port), timeout=5) as s:
            s.sendall((
                f"POST /s/{secret}/export?token={token} HTTP/1.1\r\n"
                f"Host: 127.0.0.1:{self.door.port}\r\n"
                f"Content-Length: {MAX_UPLOAD_BYTES + 1}\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii"))
            head = s.recv(512).decode("latin-1")
        self.assertIn("413", head)
        st, _ = self._post(f"/s/{secret}/export?token=badtoken", png_bytes)
        self.assertEqual(st, 404)

        # Invalid PNG magic consumes token cleanly with 400 and does not write file.
        st, _ = self._post(f"/s/{secret}/export?token={token}", b"notapng")
        self.assertEqual(st, 400)
        self.assertFalse(os.path.exists(picked))
        self.assertFalse(os.path.exists(rogue))

        # Re-start and POST valid PNG -> writes ONLY to `picked`.
        started2 = c.request("export.start", {"choices": dict(DEFAULTS, format="png", hex_px=32)})["value"]
        tok2 = started2["token"]
        st, _ = self._post(f"/s/{secret}/export?token={tok2}", png_bytes)
        self.assertEqual(st, 200)
        self.assertTrue(os.path.isfile(picked))
        self.assertFalse(os.path.exists(rogue))
        with open(picked, "rb") as f:
            self.assertEqual(f.read(), png_bytes)
        # Reusing consumed token fails with 404.
        st, _ = self._post(f"/s/{secret}/export?token={tok2}", png_bytes)
        self.assertEqual(st, 404)

        # This Level only turns AIR into HOLE ("H").
        lid2 = self.on_engine(lambda e: e.doc.add_level("Upper", 0))
        self.on_engine(lambda e: (e.doc.show_level(lid2), e.doc.set_paint((0, 0), AIR)))
        c.request("level.show", {"level": lid2})
        st_this = c.request("export.start", {"choices": dict(DEFAULTS, levels="this", hex_px=32)})["value"]
        self.assertEqual(st_this["scene"]["looks"]["0,0"]["s"], "H")


class Step1516LauncherAndReleaseTest(unittest.TestCase):
    """15.16: Stage 15 launcher, saved map APP_NAME, perf12 row order, and README updates."""

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def test_stage_15_launcher_and_app_name(self):
        import re
        with open(os.path.join(self.ROOT, "launcher", "launcher.rc"), encoding="utf-8") as f:
            rc = f.read()
        n = int(re.search(r"FILEVERSION (\d+),0,0,0", rc).group(1))
        self.assertGreaterEqual(n, 15)
        for needed in (f"FILEVERSION {n},0,0,0", f"PRODUCTVERSION {n},0,0,0",
                       f'"FileDescription", "Hexplore launcher (Stage {n})"',
                       f'"FileVersion", "{n}.0 (Stage {n})"',
                       f'"ProductVersion", "Stage {n}"'):
            self.assertIn(needed, rc)
        with open(os.path.join(self.ROOT, "launcher", "launcher.manifest"), encoding="utf-8") as f:
            self.assertIn(f'version="{n}.0.0.0"', f.read())
        from hexmap import storage
        m = re.match(r"^Hexplore \(stage (\d+)\)$", storage.APP_NAME)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(int(m.group(1)), 15)
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        exe = os.path.join(self.ROOT, "Click here to start.exe")
        if not os.path.exists(exe):
            self.skipTest("the launcher isn't built here")
        pe = pefile.PE(exe)
        self.assertEqual((pe.FILE_HEADER.Machine, pe.OPTIONAL_HEADER.Subsystem), (0x8664, 2))
        self.assertGreaterEqual(pe.VS_FIXEDFILEINFO[0].FileVersionMS >> 16, 15)

    def test_perf12_keeps_stage14_rows_and_adds_stage15_rows(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "perf12_mod", os.path.join(self.ROOT, "dev-tools", "perf12.py"),
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        expected_prefix = (
            "start", "open", "pan", "zoom", "hover", "paint", "stroke", "palette", "strip",
            "stamp", "stampstroke", "iconpalette", "routehover", "routepoint", "card", "landmarkpan",
            "levels", "modes", "details100", "find", "imagedrag",
        )
        self.assertEqual(mod.ROWS[:len(expected_prefix)], expected_prefix)
        for added in ("picturepan", "editordrag", "export"):
            self.assertIn(added, mod.ROWS)


if __name__ == "__main__":
    unittest.main()
