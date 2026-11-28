import json
import os
import shutil
import tempfile
import unittest
import zipfile

from helpers import make_doc

from hexmap import storage
from hexmap.model import SCOPE_MAP, Document, FieldDef, GridSpec, starter_library


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.dir, name)

    def build_map(self):
        d = make_doc()
        d.set_grid(GridSpec("Hexagon", False, 16, 11, 5))
        d.set_paint((0, 0), "#e57373")
        d.assign_tag([(0, 0), (1, 0)], "t_deep_ocean")
        d.assign_tag([(2, -1)], "t_city")
        d.set_name([(2, -1)], "Ironhold (Château du Nord)")
        d.set_notes([(2, -1)], "Line one\nLine two")
        d.set_field([(2, -1)], "f_population", 1200)
        d.set_attachment([(2, -1)], "https://example.com/ironhold")
        mine = d.create_tag("ruins", None, SCOPE_MAP, "#aa66cc",
                            [FieldDef("f_age", "age", "number")])
        d.assign_tag([(3, 0)], mine)
        d.add_local_field([(3, 0)], FieldDef("f_loot", "loot", "choice", ["gold", "none"]))
        d.set_field([(3, 0)], "f_loot", "gold")
        return d

    def test_v2_round_trip_without_changes(self):
        d = self.build_map()
        p = self.path("a.hexmap")
        storage.write_map(p, d)
        self.assertTrue(zipfile.is_zipfile(p))
        with zipfile.ZipFile(p) as zf:
            self.assertIn("map.json", zf.namelist())
            self.assertIn("assets/", zf.namelist())
            raw = json.loads(zf.read("map.json"))
        self.assertEqual(raw["version"], 2)

        data, notice = storage.read_map(p)
        self.assertIsNone(notice)
        d2 = Document(starter_library())
        d2.load(data)
        self.assertEqual(storage.map_json_bytes(d), storage.map_json_bytes(d2))
        self.assertFalse(d2.dirty)
        cell = d2.cells[(2, -1)]
        self.assertEqual(cell.name, "Ironhold (Château du Nord)")
        self.assertEqual(cell.fields["f_population"], 1200)
        self.assertEqual(d2.cells[(0, 0)].paint, "#e57373")
        self.assertEqual(d2.effective_fill((0, 0)), d.effective_fill((0, 0)))
        self.assertEqual(d2.priority, d.priority)

    def test_map_carries_every_tag_definition_it_uses(self):
        d = self.build_map()
        p = self.path("b.hexmap")
        storage.write_map(p, d)
        with zipfile.ZipFile(p) as zf:
            tags = {t["id"]: t for t in json.loads(zf.read("map.json"))["tags"]}
        for tid in ("t_deep_ocean", "t_ocean", "t_biome", "t_city", "t_settlement"):
            self.assertIn(tid, tags)
            self.assertEqual(tags[tid]["scope"], "library")
        self.assertEqual(tags["t_settlement"]["fields"][0]["name"], "population")
        self.assertNotIn("t_desert", tags, "unused library tags are not stored")
        # Another computer with an empty library still sees the map correctly.
        data, _ = storage.read_map(p)
        other = Document([])
        other.load(data)
        self.assertEqual(other.path("t_deep_ocean"), "biome > water > deep water")
        self.assertEqual(other.effective_fill((0, 0)), d.effective_fill((0, 0)))
        self.assertEqual([f.name for f, _ in other.cell_fields(other.cells[(2, -1)])],
                         ["population"])

    def test_unknown_keys_and_assets_survive(self):
        d = self.build_map()
        p = self.path("c.hexmap")
        storage.write_map(p, d)
        with zipfile.ZipFile(p) as zf:
            raw = json.loads(zf.read("map.json"))
        raw["version"] = 3
        raw["fog"] = {"revealed": [[0, 0]]}
        raw["grid"]["hex_size_km"] = 10
        raw["cells"][0]["icons"] = [{"shape": "star", "rotate": 15}]
        raw["cells"][0]["paint"] = {"type": "gradient", "from": "#000000", "to": "#ffffff"}
        raw["tags"][0]["sigil"] = {"shape": "circle"}
        with zipfile.ZipFile(p, "w") as zf:
            zf.writestr("map.json", json.dumps(raw))
            zf.writestr("assets/grass.png", b"\x89PNG fake")
        data, notice = storage.read_map(p)
        self.assertIsNotNone(notice, "newer versions get a warning")
        d2 = Document(starter_library())
        d2.load(data)
        p2 = self.path("c2.hexmap")
        storage.write_map(p2, d2)
        with zipfile.ZipFile(p2) as zf:
            again = json.loads(zf.read("map.json"))
            self.assertEqual(zf.read("assets/grass.png"), b"\x89PNG fake")
        self.assertEqual(again["fog"], {"revealed": [[0, 0]]})
        self.assertEqual(again["grid"]["hex_size_km"], 10)
        first = again["cells"][0]
        self.assertEqual(first["icons"][0]["shape"], "star")
        self.assertEqual(first["icons"][0]["rotate"], 15, "unknown icon keys survive")
        self.assertEqual(first["paint"], {"type": "gradient", "from": "#000000", "to": "#ffffff"},
                         "an unknown fill type from a newer version survives")
        self.assertEqual(again["tags"][0]["sigil"], {"shape": "circle"})

    def test_import_v1(self):
        p = self.path("old.json")
        with open(p, "w") as f:
            json.dump({"format": "hex-grid-viewer", "version": 1, "shape": "Rectangle",
                       "orientation": "flat", "columns": 20, "rows": 9, "radius": 6,
                       "coordinates": "axial",
                       "cells": [{"q": 0, "r": 0, "color": "#81C784"},
                                 {"q": 1, "r": 0, "color": "not a color"}]}, f)
        data, notice = storage.read_map(p)
        self.assertIsNone(notice)
        d = make_doc()
        d.load(data)
        self.assertEqual(d.grid.key(), ("Rectangle", False, 20, 9, 6))
        self.assertEqual(d.cells[(0, 0)].paint, "#81c784")
        self.assertNotIn((1, 0), d.cells)
        self.assertEqual(len(d.grid_order), 180)

    def test_bad_files(self):
        p = self.path("bad.hexmap")
        with open(p, "w") as f:
            f.write("not json")
        with self.assertRaises(storage.MapFileError):
            storage.read_map(p)
        with zipfile.ZipFile(p, "w") as zf:
            zf.writestr("other.txt", "x")
        with self.assertRaises(storage.MapFileError):
            storage.read_map(p)

    def test_library_file(self):
        p = self.path("user_data/tag_library.json")
        lib = storage.LibraryFile(p)
        tags, notice = lib.load()
        self.assertIsNone(notice)
        self.assertTrue(os.path.exists(p), "first run writes the starter library")
        self.assertIn("t_settlement", [t.id for t in tags])
        d = Document(tags)
        d.create_tag("volcano", "t_mountain", color="#cc3300")
        lib.save(d.library_tags_for_save())
        tags2, _ = storage.LibraryFile(p).load()
        self.assertIn("volcano", [t.name for t in tags2])
        # A damaged library is set aside, not overwritten.
        with open(p, "w") as f:
            f.write("{broken")
        tags3, notice = storage.LibraryFile(p).load()
        self.assertIsNotNone(notice)
        self.assertTrue(any(n.startswith("tag_library.damaged-") for n in os.listdir(
            os.path.dirname(p))))
        self.assertIn("t_biome", [t.id for t in tags3])


if __name__ == "__main__":
    unittest.main()
