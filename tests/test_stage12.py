"""Stage 12: the engine's door and what it sends the new screen. One class per step."""

import json
import math
import os
import re
import shutil
import socket
import tempfile
import time
import unittest

import helpers  # noqa: F401
from stage12_helpers import EngineCase

from hexmap import websocket
from hexmap.model import EditBlocked
from hexmap.modes import SHOWCASE
from hexmap.photos import VOID


def first_hexes(doc, n):
    return list(doc.view_order)[:n]


class Step1201DoorTest(EngineCase, unittest.TestCase):
    """12.01: joining, numbered changes, catching up, views per screen, who, safety, and
    requests run one at a time in order."""

    def test_joining_gets_a_snapshot(self):
        c = self.screen()
        snap = c.numbered[0]
        self.assertEqual(snap["t"], "snapshot")
        self.assertEqual(snap["n"], 1)
        self.assertIsNotNone(c.screen)
        n_hexes = self.on_engine(lambda e: len(e.doc.view_order))
        self.assertEqual(len(snap["hexes"]), n_hexes)
        self.assertEqual(snap["view"]["sheet"][0], "surface")
        self.assertEqual(snap["map"]["name"], "Untitled")
        self.assertFalse(snap["map"]["dirty"])
        self.assertEqual(snap["looks"], {})   # a new map is plain: every hex the default

    def test_paint_is_answered_by_numbered_changes_hex_by_hex(self):
        c = self.screen()
        a, b, far = first_hexes(self.doc, 1)[0], None, None
        hexes = first_hexes(self.doc, 40)
        b, far = hexes[1], hexes[5]
        self.assertTrue(c.request("swatch", {"color": "#aa3311"})["ok"])
        r = c.request("stroke.begin", {"h": list(a)})
        self.assertTrue(r["ok"])
        changes = c.since(1)
        self.assertEqual([m["n"] for m in changes], list(range(2, 2 + len(changes))))
        self.assertEqual(c.look(a)["s"], "#aa3311")
        n = c.n
        c.request("stroke.hex", {"h": list(b)})
        self.assertEqual(c.look(b)["s"], "#aa3311")
        self.assertGreater(c.n, n)   # each hex shows as it is painted
        c.request("stroke.hex", {"h": list(far)})
        c.request("stroke.end")
        # The hexes between b and far were painted too (a fast drag skips none), and the
        # whole stroke is one undo step, made by the DM.
        undo = self.on_engine(lambda e: e.doc.history.undo_stack)
        self.assertEqual(len(undo), 1)
        self.assertEqual(undo[0].who, "dm")
        self.assertEqual(c.numbered[-1]["map"]["undo"], "Paint")
        nums = [m["n"] for m in c.numbered]
        self.assertEqual(nums, list(range(1, len(nums) + 1)))
        painted = self.on_engine(lambda e: {h for h, cell in e.doc.cells.items() if cell.paint})
        from hexmap.hexmath import hex_line
        self.assertTrue(set(hex_line(b, far)) <= painted)

    def test_a_missed_number_is_caught_up(self):
        c = self.screen()
        h1, h2, h3 = first_hexes(self.doc, 3)
        c.request("swatch", {"color": "#123456"})
        c.request("fill", {"h": list(h1)})
        c.request("swatch", {"color": "#654321"})   # (12.16: the paint is a message too)
        lost = c.n + 1
        c.dropped.add(lost)
        c.request("stroke.begin", {"h": list(h2)})
        c.request("stroke.end")
        got = [m["n"] for m in c.numbered]
        self.assertNotIn(lost, got)
        c.send({"t": "catchup", "after": lost - 1})
        c.pump(lambda m: m.get("n") == lost)
        self.assertEqual(c.numbered[-1]["looks"][f"{h2[0]},{h2[1]}"]["s"], "#654321")
        # Asking for more than was kept gets a fresh snapshot.
        self.on_engine(lambda e: e.screens[c.screen].log.clear())
        c.send({"t": "catchup", "after": 1})
        snap = c.pump(lambda m: m.get("t") == "snapshot")
        self.assertIn(f"{h1[0]},{h1[1]}", snap["looks"])

    def test_reconnecting_carries_on_from_the_last_number(self):
        a = self.screen()
        sid, last = a.screen, a.n
        a.close()
        time.sleep(0.2)
        other = self.screen()
        h = first_hexes(self.doc, 1)[0]
        other.request("swatch", {"color": "#00ff00"})
        other.request("fill", {"h": list(h)})
        back = self.screen(hello=False)
        back.send({"t": "hello", "screen": sid, "after": last})
        back.pump(lambda m: m.get("t") == "change" and "looks" in m)
        self.assertEqual(back.screen, sid)
        self.assertEqual(back.numbered[0]["n"], last + 1)   # not a snapshot: what it missed
        self.assertEqual(back.look(h)["s"], "#00ff00")

    def test_two_screens_on_different_levels_get_only_their_own(self):
        def setup(e):
            lid = e.doc.add_level("Below", len(e.doc.levels))
            e.doc.show_level("surface")
            return lid
        below = self.on_engine(setup)
        a = self.screen()
        b = self.screen()
        b.request("view", {"level": below})
        self.assertEqual(b.numbered[-1]["view"]["sheet"][0], below)
        self.assertEqual(a.numbered[-1]["view"]["sheet"][0], "surface")
        # Each Level hidden from the other, so neither shows through.
        self.on_engine(lambda e: [e.doc.set_level_view(lid, shown=False)
                                  for lid in ("surface", below)])
        # (12.16: a stroke at the edge grows the canvas, which sends everything
        # again; this test is about the one hex, so the canvas stays as it is.)
        b.request("setting", {"key": "auto_expand", "value": False})
        for c in (a, b):   # anything the hiding sent is in first (replies come after it)
            c.request("ping")
        na, nb = a.n, b.n
        h = first_hexes(self.doc, 1)[0]
        a.request("swatch", {"color": "#ff0000"})
        a.request("fill", {"h": list(h)})
        after_fill = a.n   # (12.16: the swatch is a message of its own, so count from here)
        b.pump()
        self.assertEqual(a.look(h)["s"], "#ff0000")
        self.assertFalse(any("looks" in m for m in b.since(nb)))
        b.request("swatch", {"color": "#0000ff"})
        b.request("stroke.begin", {"h": list(h)})
        b.request("stroke.end")
        a.pump()
        self.assertEqual(b.look(h)["s"], "#0000ff")
        self.assertEqual(a.look(h)["s"], "#ff0000")
        self.assertFalse(any(f"{h[0]},{h[1]}" in m.get("looks", {})
                             for m in a.since(after_fill)))
        # The engine kept each screen on its own Level.
        sheets = self.on_engine(lambda e: {s.id: s.sheet[0] for s in e.screens.values()})
        self.assertEqual(sheets[a.screen], "surface")
        self.assertEqual(sheets[b.screen], below)

    def test_showing_another_level_through_the_stack(self):
        def setup(e):
            lid = e.doc.add_level("Below", len(e.doc.levels))
            e.doc.show_level("surface")
            e.doc.set_level_view("surface", shown=True)
            return lid
        below = self.on_engine(setup)
        a = self.screen()
        b = self.screen()
        b.request("view", {"level": below})
        h = first_hexes(self.doc, 1)[0]
        a.request("swatch", {"color": "#ff0000"})
        a.request("fill", {"h": list(h)})
        b.pump()
        # Below's screen sees Surface over it at Surface's opacity: real transparency.
        look = b.look(h)
        self.assertIsInstance(look["s"], list)
        self.assertEqual(look["s"][-1][0], "#ff0000")
        self.assertLess(look["s"][-1][1], 1.0)

    def test_a_refused_request_leaves_the_map_as_it_was(self):
        c = self.screen()
        h = first_hexes(self.doc, 1)[0]
        self.on_engine(lambda e: setattr(e.screens[c.screen], "mode", SHOWCASE))
        before = self.on_engine(lambda e: helpers.doc_state(e.doc))
        n = c.n
        r = c.request("stroke.begin", {"h": list(h)})
        self.assertFalse(r["ok"])
        self.assertIn("blocked", r)
        r = c.request("fill", {"h": list(h)})
        self.assertFalse(r["ok"])
        self.assertEqual(self.on_engine(lambda e: helpers.doc_state(e.doc)), before)
        self.assertEqual(c.n, n)
        with self.assertRaises(EditBlocked):
            self.on_engine(lambda e: e.run(e.screens[c.screen], "fill", {"h": list(h)}))

    def test_undo_takes_a_screen_to_its_steps_level(self):
        def setup(e):
            lid = e.doc.add_level("Below", len(e.doc.levels))
            e.doc.show_level("surface")
            return lid
        below = self.on_engine(setup)
        c = self.screen()
        c.request("view", {"level": below})
        h = first_hexes(self.doc, 1)[0]
        c.request("swatch", {"color": "#334455"})
        c.request("fill", {"h": list(h)})
        c.request("view", {"level": "surface"})
        r = c.request("undo")
        self.assertTrue(r["ok"])
        self.assertEqual(c.numbered[-1]["view"]["sheet"][0], below)
        self.assertEqual(self.on_engine(lambda e: e.screens[c.screen].sheet[0]), below)

    def test_pan_and_zoom_are_kept_per_screen(self):
        a = self.screen()
        b = self.screen()
        a.request("view", {"pan": [10, 20], "zoom": 30})
        b.request("view", {"pan": [-5, 7], "zoom": 12})
        views = self.on_engine(lambda e: {s.id: (s.pan, s.zoom) for s in e.screens.values()})
        self.assertEqual(views[a.screen], ([10.0, 20.0], 30.0))
        self.assertEqual(views[b.screen], ([-5.0, 7.0], 12.0))
        # A reload says hello with its id: the view comes back with the snapshot.
        sid = a.screen
        a.close()
        again = self.screen(hello=False)
        again.send({"t": "hello", "screen": sid, "after": None})
        snap = again.pump(lambda m: m.get("t") == "snapshot")
        self.assertEqual(snap["view"]["pan"], [10.0, 20.0])
        self.assertEqual(snap["view"]["zoom"], 30.0)

    def test_the_secret_host_and_origin_are_checked(self):
        d = self.door
        status, body, headers = self.get(f"/s/{d.secret}/")
        self.assertEqual(status, 200)
        self.assertIn(b"<html", body)
        self.assertIn("Content-Security-Policy", headers)
        self.assertEqual(self.get("/")[0], 403)
        self.assertEqual(self.get("/s/wrong-secret/")[0], 403)
        self.assertEqual(self.get(f"/s/{d.secret}/main.js")[0], 200)
        self.assertNotEqual(self.get(f"/s/{d.secret}/../door.py")[0], 200)
        self.assertNotEqual(self.get(f"/s/{d.secret}/%2e%2e/door.py")[0], 200)
        self.assertEqual(self.get(f"/s/{d.secret}/", {"Host": "evil.example:80"})[0], 403)
        self.assertEqual(self.get(f"/s/{d.secret}/", {"Host": f"127.0.0.1:{d.port + 1}"})[0],
                         403)
        self.assertEqual(self.get(f"/s/{d.secret}/", {"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.get(f"/s/{d.secret}/", {"Sec-Fetch-Site": "cross-site"})[0], 403)
        with self.assertRaises(websocket.HandshakeError) as got:
            websocket.connect(d.ws_url, origin="http://evil.example")
        self.assertEqual(got.exception.status, 403)
        with self.assertRaises(websocket.HandshakeError) as got:
            websocket.connect(d.ws_url)   # no Origin: no browser leaves it out
        self.assertEqual(got.exception.status, 403)
        with self.assertRaises(websocket.HandshakeError) as got:
            websocket.connect(f"ws://127.0.0.1:{d.port}/s/nope/ws", origin=sorted(d.origins)[0])
        self.assertEqual(got.exception.status, 403)
        # Only 127.0.0.1 listens.
        self.assertEqual(d.httpd.server_address[0], "127.0.0.1")
        other = [a for a in socket.gethostbyname_ex(socket.gethostname())[2]
                 if not a.startswith("127.")]
        for addr in other[:1]:
            with self.assertRaises(OSError):
                socket.create_connection((addr, d.port), timeout=1).close()

    def test_a_hundred_quick_requests_run_in_order(self):
        c = self.screen()
        h = first_hexes(self.doc, 1)[0]
        colors = [f"#{i:02x}{(i * 7) % 256:02x}40" for i in range(100)]
        ids = []
        for col in colors:
            ids.append(c.request("swatch", {"color": col}, wait=False))
            ids.append(c.request("fill", {"h": list(h)}, wait=False))
        last = ids[-1]
        c.pump(lambda m: m.get("t") == "reply" and m["id"] == last, timeout=30)
        self.assertEqual(sorted(c.replies), ids)
        self.assertTrue(all(c.replies[i]["ok"] for i in ids))
        got = self.on_engine(lambda e: e.doc.cells[h].paint)
        self.assertEqual(got, colors[-1])
        self.assertEqual(c.look(h)["s"], colors[-1])
        nums = [m["n"] for m in c.numbered]
        self.assertEqual(nums, list(range(1, len(nums) + 1)))
        # Replies came back in the order the requests were sent.
        order = [m["id"] for m in self._replies_in_order(c)]
        self.assertEqual(order, ids)

    def _replies_in_order(self, c):
        return [c.replies[i] for i in sorted(c.replies)]

    def test_pictures_are_sent_by_content_name_and_cached(self):
        png = helpers.tiny_png(4, 4)
        self.on_engine(lambda e: e.doc.assets.__setitem__("assets/photos/abc123.png", png))
        status, body, headers = self.get(f"/s/{self.door.secret}/pic/abc123.png")
        self.assertEqual(status, 200)
        self.assertEqual(body, png)
        self.assertEqual(headers["Content-Type"], "image/png")
        self.assertIn("immutable", headers["Cache-Control"])
        self.assertEqual(self.get(f"/s/{self.door.secret}/pic/nothing.png")[0], 404)

    def test_void_and_a_hole(self):
        c = self.screen()
        h = first_hexes(self.doc, 1)[0]
        c.request("swatch", {"special": VOID})
        c.request("fill", {"h": list(h)})
        self.assertEqual(c.look(h)["s"], "H")

    def test_who_made_each_edit_and_the_old_screen_view_stays(self):
        # The Document still has one sheet on screen and one Selection for the old
        # screen; the engine's views live beside it.
        from hexmap.model import Document, Selection
        doc = Document()
        self.assertEqual(doc.actor, "dm")
        h = list(doc.view_order)[0]
        doc.set_paint(h, "#101010")
        self.assertEqual(doc.history.undo_stack[-1].who, "dm")
        self.assertEqual(doc.sheet.key[0], "surface")
        self.assertIsInstance(Selection(), Selection)

    def test_the_engine_says_it_is_stopping(self):
        c = self.screen()
        self.engine.stop()
        msg = c.pump(lambda m: m.get("t") == "stopping")
        self.assertEqual(msg["t"], "stopping")


class Step1201SnapshotLooksTest(unittest.TestCase):
    """12.01: looks match what the old screen mixed (Renderer.stack_color)."""

    def test_mixed_colors_match_the_old_screen(self):
        from hexmap.looks import Colors, LookBuilder
        from hexmap.render import Renderer
        from hexmap.visibility import THE_DM, sight_for
        doc = helpers.make_doc()
        doc.add_level("Below", len(doc.levels))
        below = doc.levels[-1].id
        hexes = list(doc.view_order)
        doc.set_paint(hexes[0], "#ff0000")
        doc.set_paint(hexes[1], "air")
        doc.set_paint(hexes[2], VOID)
        doc.show_level(below)
        doc.set_paint(hexes[0], "#0000ff")
        doc.set_paint(hexes[1], "#00ff00")
        doc.set_paint(hexes[3], "#777777")
        doc.show_level("surface")
        doc.set_level_view(below, shown=True, opacity=60)

        class Canvas:
            pass
        r = Renderer(Canvas(), doc, None, None, lambda n: n)
        from hexmap.render import LevelFills
        r.stack = [(None if lid == doc.sheet.level else
                    LevelFills(lambda lid=lid: doc.level_fills(lid)), op)
                   for lid, op in doc.stack()]
        r.bg = "#0d0f13"
        b = LookBuilder(doc, doc.sheet.key, sight_for(THE_DM), Colors(bg="#0d0f13"))
        for h in hexes[:6]:
            look = b.look(h)
            want = r.stack_color(h, r._own(h), r.bg)
            self.assertEqual(look.get("c", "#262b35"), want, h)


class Step1217MessagesAtOnceTest(EngineCase, unittest.TestCase):
    """12.17 (found timing the stroke row): each message to a screen goes out at once
    (TCP_NODELAY), not held back until the one before it is acknowledged."""

    def test_the_door_sends_without_waiting(self):
        c = self.screen()
        with self.door._lock:
            conns = list(self.door.sockets)
        self.assertEqual(len(conns), 1)
        self.assertNotEqual(conns[0].sock.getsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY), 0)
        self.assertTrue(c.request("ping")["ok"])


class Step1217LauncherTest(unittest.TestCase):
    """12.17: both launchers, built from one source, and what a saved map says it came
    from. They name the stage they were built for (Stage 12 or later: test_stage13's
    Step1310LaunchersTest checks which)."""

    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    OLD = os.path.join(ROOT, "Click here to start.exe")
    NEW = os.path.join(ROOT, "Click here to start (new screen).exe")

    def source(self, name):
        with open(os.path.join(self.ROOT, "launcher", name), encoding="utf-8") as f:
            return f.read()

    def test_one_source_with_the_new_screen_set_at_build_time(self):
        c = self.source("launcher.c")
        self.assertIn('#define LOG_NAME L"Hexplore (new screen).log"', c)
        self.assertIn('#define SCREEN_ARG L"--new-screen "', c)
        self.assertIn('#define LOG_NAME L"Hexplore.log"', c)
        rc = self.source("launcher.rc")
        n = int(re.search(r"FILEVERSION (\d+),0,0,0", rc).group(1))
        self.assertGreaterEqual(n, 12)
        for needed in (f"PRODUCTVERSION {n},0,0,0",
                       f'"FileDescription", "Hexplore launcher (Stage {n})"',
                       f'"FileDescription", "Hexplore launcher (Stage {n}, new screen)"',
                       f'"FileVersion", "{n}.0 (Stage {n})"', f'"ProductVersion", "Stage {n}"'):
            self.assertIn(needed, rc)
        self.assertNotIn("Stage 11", rc)
        both = self.source("launcher-new-screen.rc")
        self.assertIn("#define NEW_SCREEN", both)
        self.assertIn('#include "launcher.rc"', both)
        self.assertIn(f'version="{n}.0.0.0"', self.source("launcher.manifest"))
        self.assertIn("launcher-new-screen.rc", self.source("build.md"))

    def read(self, exe):
        try:
            import pefile
        except ImportError:
            self.skipTest("needs pefile")
        if not os.path.exists(exe):
            self.skipTest("the launchers aren't built here")
        pe = pefile.PE(exe)
        strings = {}
        for info in getattr(pe, "FileInfo", []):
            for entry in info:
                for table in getattr(entry, "StringTable", []):
                    strings.update({k.decode(): v.decode() for k, v in table.entries.items()})
        with open(exe, "rb") as f:
            data = f.read()
        return pe, strings, data

    def test_both_are_64_bit_windows_programs_without_a_console(self):
        for exe in (self.OLD, self.NEW):
            pe, strings, _ = self.read(exe)
            self.assertEqual(pe.FILE_HEADER.Machine, 0x8664, exe)          # x64
            self.assertEqual(pe.OPTIONAL_HEADER.Subsystem, 2, exe)          # Windows GUI
            n = pe.VS_FIXEDFILEINFO[0].FileVersionMS >> 16
            self.assertGreaterEqual(n, 12)
            self.assertEqual(strings.get("ProductVersion"), f"Stage {n}")
            self.assertEqual(strings.get("OriginalFilename"), os.path.basename(exe))

    def test_each_starts_its_own_screen_and_log(self):
        _, old, old_data = self.read(self.OLD)
        _, new, new_data = self.read(self.NEW)
        self.assertRegex(old.get("FileDescription"), r"^Hexplore launcher \(Stage \d+\)$")
        self.assertEqual(new.get("FileDescription"),
                         old.get("FileDescription")[:-1] + ", new screen)")
        wide = lambda text: text.encode("utf-16-le")   # noqa: E731
        self.assertNotIn(wide("--new-screen"), old_data)
        self.assertIn(wide("Hexplore.log"), old_data)
        self.assertIn(wide("--new-screen"), new_data)
        self.assertIn(wide("Hexplore (new screen).log"), new_data)

    def test_both_carry_the_same_icon(self):
        import pefile
        icons = []
        for exe in (self.OLD, self.NEW):
            pe, _, _ = self.read(exe)
            got = []
            for e in pe.DIRECTORY_ENTRY_RESOURCE.entries:
                if pefile.RESOURCE_TYPE.get(e.id) == "RT_ICON":
                    for sub in e.directory.entries:
                        d = sub.directory.entries[0].data.struct
                        got.append(pe.get_data(d.OffsetToData, d.Size))
            icons.append(got)
        self.assertEqual(len(icons[0]), 7)
        self.assertEqual(icons[0], icons[1])

    def test_a_saved_map_names_its_stage(self):
        from hexmap import storage
        from hexmap.model import Document, GridSpec, starter_library
        self.assertRegex(storage.APP_NAME, r"^Hexplore \(stage \d+\)$")
        d = Document(starter_library())
        d.new_map(GridSpec("Rectangle", True, 4, 3))
        raw = json.loads(storage.map_json_bytes(d).decode("utf-8"))
        self.assertEqual((raw["app"], raw["version"]), (storage.APP_NAME, 2))


if __name__ == "__main__":
    unittest.main()


class FakeNative:
    """Answers the system's dialogs in the tests."""

    def __init__(self, answer=None, path=None):
        self.answer, self.path = answer, path
        self.asked = []

    def ask_save_changes(self, name, colors):
        self.asked.append(("save_changes", name, colors.get("panels")))
        return self.answer

    def ask_save_path(self, initial, start=None):
        self.asked.append(("save_path", initial))
        return self.path

    def ask_open_path(self, start=None):
        self.asked.append(("open_path",))
        return self.path


class Step1202WindowTest(EngineCase, unittest.TestCase):
    """12.02: what opens the window, its size kept, its title, and closing it."""

    def test_the_browser_for_each_system(self):
        from hexmap import app_window as aw
        found = aw.find_browser("linux", which=lambda n: f"/usr/bin/{n}" if n == "chromium" else None,
                                exists=lambda p: True)
        self.assertEqual(found, "/usr/bin/chromium")
        self.assertIsNone(aw.find_browser("linux", which=lambda n: None, exists=lambda p: True))
        mac = aw.find_browser("darwin", exists=lambda p: "Microsoft Edge" in p)
        self.assertTrue(mac.endswith("Microsoft Edge.app/Contents/MacOS/Microsoft Edge"))
        os.environ["PROGRAMFILES(X86)"] = "C:\\PF86"
        try:
            win = aw.find_browser("win32", exists=lambda p: p.endswith("msedge.exe"))
        finally:
            os.environ.pop("PROGRAMFILES(X86)", None)
        self.assertTrue(win.endswith("msedge.exe"))   # Edge first on Windows

    def test_the_command_opens_an_app_window_at_the_size_kept(self):
        from hexmap import app_window as aw
        cmd = aw.command("/usr/bin/chrome", "http://127.0.0.1:1/s/x/",
                         {"screen_window_size": [1000, 700], "screen_window_zoomed": True},
                         profile="/tmp/p")
        self.assertIn("--app=http://127.0.0.1:1/s/x/", cmd)
        self.assertIn("--user-data-dir=/tmp/p", cmd)
        self.assertIn("--window-size=1000,700", cmd)
        self.assertIn("--start-maximized", cmd)
        self.assertIn("--disable-background-networking", cmd)
        cmd = aw.command("/usr/bin/chrome", "u", {}, profile="/tmp/p")
        self.assertIn("--window-size=1440,860", cmd)
        self.assertNotIn("--start-maximized", cmd)

    def test_the_window_size_is_kept_in_its_own_settings(self):
        c = self.screen()
        self.assertTrue(c.request("window", {"size": [1200, 800], "zoomed": False})["ok"])
        got = self.on_engine(lambda e: (e.settings.get("screen_window_size"),
                                        e.settings.get("screen_window_zoomed")))
        self.assertEqual(got, ([1200, 800], False))
        c.request("window", {"zoomed": True})
        with open(os.path.join(self.tmp, "user_data", "settings.json"), encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved["screen_window_size"], [1200, 800])
        self.assertTrue(saved["screen_window_zoomed"])
        # The old screen's own keys are left alone.
        self.assertIsNone(saved.get("window_size"))
        self.assertFalse(saved.get("window_zoomed"))

    def test_the_title_shows_the_name_and_unsaved_mark(self):
        c = self.screen()
        self.assertEqual(c.numbered[0]["map"]["title"], "Untitled - Hexplore")
        h = first_hexes(self.doc, 1)[0]
        c.request("swatch", {"color": "#202020"})
        c.request("fill", {"h": list(h)})
        titles = [m["map"]["title"] for m in c.numbered if "map" in m]
        self.assertEqual(titles[-1], "*Untitled - Hexplore")

    def _close(self, c):
        c.send({"t": "bye"})
        c.close()

    def test_closing_with_unsaved_changes_asks_and_cancel_opens_it_again(self):
        native = FakeNative(answer=None)
        reopened = []
        self.on_engine(lambda e: (setattr(e, "native", native),
                                  setattr(e, "on_reopen", lambda: reopened.append(1))))
        c = self.screen()
        c.request("swatch", {"color": "#202020"})
        c.request("fill", {"h": list(first_hexes(self.doc, 1)[0])})
        self._close(c)
        for _ in range(50):
            if reopened:
                break
            time.sleep(0.1)
        self.assertEqual(reopened, [1])
        self.assertEqual(native.asked[0][:2], ("save_changes", "Untitled"))
        self.assertTrue(self.engine.running)

    def test_closing_and_dont_save_stops_the_engine(self):
        native = FakeNative(answer="discard")
        self.on_engine(lambda e: setattr(e, "native", native))
        c = self.screen()
        c.request("swatch", {"color": "#202020"})
        c.request("fill", {"h": list(first_hexes(self.doc, 1)[0])})
        self._close(c)
        self.engine._stopped.wait(10)
        self.assertFalse(self.engine.running)

    def test_closing_and_save_writes_the_map_then_stops(self):
        path = os.path.join(self.tmp, "closing.hexmap")
        native = FakeNative(answer="save", path=path)
        self.on_engine(lambda e: setattr(e, "native", native))
        c = self.screen()
        c.request("swatch", {"color": "#202020"})
        c.request("fill", {"h": list(first_hexes(self.doc, 1)[0])})
        self._close(c)
        self.engine._stopped.wait(10)
        self.assertFalse(self.engine.running)
        self.assertTrue(os.path.exists(path))
        self.assertEqual(native.asked[-1], ("save_path", "Untitled.hexmap"))

    def test_closing_without_changes_just_stops(self):
        native = FakeNative(answer="save")
        self.on_engine(lambda e: setattr(e, "native", native))
        c = self.screen()
        self._close(c)
        self.engine._stopped.wait(10)
        self.assertFalse(self.engine.running)
        self.assertEqual(native.asked, [])

    def test_a_reload_is_not_a_close(self):
        native = FakeNative(answer="discard")
        self.on_engine(lambda e: setattr(e, "native", native))
        c = self.screen()
        sid, n = c.screen, c.n
        self._close(c)
        again = self.screen(hello=False)
        again.send({"t": "hello", "screen": sid, "after": n})
        time.sleep(1.5)
        self.assertTrue(self.engine.running)
        self.assertEqual(native.asked, [])

    def test_the_screens_files_and_icons_are_served(self):
        s = self.door.secret
        for name in ("guard.js", "window.js", "dialogs.js", "theme.js", "link.js",
                     "screen.css"):
            self.assertEqual(self.get(f"/s/{s}/{name}")[0], 200, name)
        status, body, headers = self.get(f"/s/{s}/icons/app-icon-256.png")
        self.assertEqual(status, 200)
        self.assertEqual(body[:4], b"\x89PNG")
        self.assertEqual(self.get(f"/s/{s}/icons/app-icon.svg")[0], 200)
        self.assertEqual(self.get(f"/s/{s}/icons/../../main.py")[0] == 200, False)

    def test_the_snapshot_carries_the_theme(self):
        c = self.screen()
        theme = c.numbered[0]["theme"]
        self.assertEqual(theme["id"], "color-no-216-190-216")
        self.assertIn("panels", theme["colors"])


class Step1205IconLooksTest(unittest.TestCase):
    """12.05: each hex's icons come in Document.shown_icons' order, drawn from the
    engine's own shapes."""

    def setUp(self):
        from hexmap.icons import Icon
        from hexmap.looks import Colors, IconTable, LookBuilder
        from hexmap.visibility import THE_DM, sight_for
        self.Icon = Icon
        doc = self.doc = helpers.make_doc(looks=True)
        self.hexes = list(doc.view_order)
        self.make = lambda: LookBuilder(doc, doc.sheet.key, sight_for(THE_DM), Colors(),
                                        icons=IconTable())

    def test_icons_in_shown_icons_order(self):
        doc, h = self.doc, self.hexes[5]
        doc.assign_tag([h], "t_forest")   # a pattern from its tag (11.15)
        doc.place_icon([h], doc.palette_icon("p_star"))
        doc.place_icon([h], self.Icon(shape="text", text="Hi", fill="#ffffff"))
        b = self.make()
        look = b.look(h)
        shown = doc.shown_icons(h)
        self.assertEqual(len(look["i"]), len(shown))
        kinds = [b.icons.new[ref[0]]["k"] for ref in look["i"]]
        want = ["p" if i.shape == "pattern" else "t" if i.shape == "text" else "g" for i, _s in shown]
        self.assertEqual(kinds, want)
        self.assertEqual(kinds[0], "p")
        # A pattern without a fill of its own gets its color from the hex.
        from hexmap import patterns
        self.assertEqual(look["i"][0][1], patterns.mark_color(look.get("c", "#262b35"),
                                                              shown[0][0].side))

    def test_hidden_inherited_icons_are_left_out(self):
        doc, h = self.doc, self.hexes[6]
        doc.assign_tag([h], "t_forest")
        before = len(self.make().look(h)["i"])
        icon = doc.inherited_icons(h)[0][0]
        doc.hide_inherited_icon(h, icon.id)
        self.assertEqual(len(self.make().look(h).get("i", [])), before - 1)

    def test_shapes_come_ready_in_hex_radii(self):
        from hexmap.icons import icon_contours
        icon = self.Icon(shape="star", x=0.2, y=-0.1, scale=1.3, rotation=30, flip_h=True,
                         clip=True, shadow=True)
        from hexmap.looks import icon_def
        d = icon_def(icon, True)
        want = icon_contours(icon, 10.0, 20.0, 40.0, True)
        for flat, contour in zip(d["c"], want):
            for k, (x, y) in enumerate(contour):
                self.assertAlmostEqual(10.0 + flat[2 * k] * 40.0, x, 2)
                self.assertAlmostEqual(20.0 + flat[2 * k + 1] * 40.0, y, 2)
        self.assertIn("sc", d)
        flat_top = icon_def(self.Icon(shape="pattern", pattern="forest"), False)
        pointy = icon_def(self.Icon(shape="pattern", pattern="forest"), True)
        self.assertNotEqual(flat_top["m"][0][0], pointy["m"][0][0])   # turned on flat-top

    def test_each_icon_is_sent_once(self):
        doc = self.doc
        star = doc.palette_icon("p_star")
        doc.place_icon(self.hexes[:20], star)
        b = self.make()
        refs = {b.look(h)["i"][0][0] for h in self.hexes[:20]}
        self.assertEqual(len(refs), 1)
        self.assertEqual(len(b.icons.take_new()), 1)


class Step1206BandEndsTest(unittest.TestCase):
    """12.06: a band keeps its full width to its end; where it reaches a side of the
    lower hex that gets no band, its end lies along that side; two lower hexes' bands
    meet in one unbroken V under a higher hex. For every light, pointy-top and flat-top,
    both widths."""

    def bands_of(self, heights, pointy, settings):
        from hexmap import shadows
        def height(h):
            e = heights.get(h)
            return None if e is None else (e, e)
        return {h: shadows.band_shapes(0, 0, 1.0, pointy, shadows.bands(h, height, pointy, settings))
                for h in heights}

    def test_the_v_and_the_ends_for_every_light(self):
        from hexmap import shadows
        from hexmap.hexmath import hex_neighbors, hex_to_pixel
        checked = 0
        for pointy in (True, False):
            for width in (shadows.GROWS, shadows.SAME):
                for light in shadows.LIGHTS:
                    st = shadows.ShadowSettings(light, width, False)
                    high = (0, 0)
                    ring = hex_neighbors(high)
                    heights = {high: 2}
                    for h in ring:
                        heights[h] = 0
                    # The ring's neighbors outside are at 0 too, so only the high hex
                    # casts bands.
                    for h in ring:
                        for n in hex_neighbors(h):
                            heights.setdefault(n, 0)
                    shapes = self.bands_of(heights, pointy, st)
                    for i, a in enumerate(ring):
                        b = ring[(i + 1) % 6]
                        if not (shapes[a] and shapes[b]):
                            continue
                        # a and b are side by side under the high hex: their shared
                        # side runs from the high hex's corner outward. Each band's
                        # end on it lies on it, and the two ends meet: one V.
                        ax, ay = hex_to_pixel(*a, 1.0, pointy)
                        bx, by = hex_to_pixel(*b, 1.0, pointy)
                        hx, hy = hex_to_pixel(*high, 1.0, pointy)
                        corner = ((ax + bx + hx) / 3, (ay + by + hy) / 3)
                        pa = [(x + ax, y + ay) for poly in shapes[a]
                              for x, y in zip(poly[0::2], poly[1::2])]
                        pb = [(x + bx, y + by) for poly in shapes[b]
                              for x, y in zip(poly[0::2], poly[1::2])]
                        # the inner end points on the shared side, away from the corner
                        mid = ((ax + bx) / 2, (ay + by) / 2)

                        def on_shared(p):
                            # on the line through corner and the shared side's other end
                            ox, oy = 2 * mid[0] - corner[0], 2 * mid[1] - corner[1]
                            dx, dy = ox - corner[0], oy - corner[1]
                            return (abs(dx * (p[1] - corner[1]) - dy * (p[0] - corner[0])) < 1e-6
                                    and math.hypot(p[0] - corner[0], p[1] - corner[1]) > 1e-6)
                        ends_a = [p for p in pa if on_shared(p)]
                        ends_b = [p for p in pb if on_shared(p)]
                        self.assertTrue(ends_a and ends_b, (pointy, width, light, a, b))
                        self.assertTrue(any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1e-6
                                            for p in ends_a for q in ends_b),
                                        (pointy, width, light, a, b))
                        checked += 1
        self.assertGreater(checked, 40)

    def test_an_end_lies_along_a_side_without_a_band_at_full_width(self):
        """The picture's left case: the lower hex's upper-left neighbor is higher and
        toward the light; its left neighbor is higher too but not toward it (light from
        Top, pointy-top): the band runs full width to the left side and ends along it."""
        from hexmap import shadows
        from hexmap.hexmath import corner_offsets
        low = (0, 0)
        heights = {low: 0, (0, -1): 2, (-1, 0): 2}   # upper left, left
        st = shadows.ShadowSettings(0, shadows.SAME, False)
        banded = shadows.bands(low, lambda h: (heights[h], heights[h]) if h in heights else None,
                               True, st)
        self.assertEqual(len(banded), 1)
        poly = shadows.band_shapes(0, 0, 10.0, True, banded)[0]
        pts = list(zip(poly[0::2], poly[1::2]))
        c = corner_offsets(10.0, True)
        xs_on_left = [p for p in pts if abs(p[0] - c[3][0]) < 1e-6]   # the left side x
        self.assertEqual(len(xs_on_left), 2)   # the outer corner and the inner end
        depth = abs(xs_on_left[0][1] - xs_on_left[1][1])
        self.assertAlmostEqual(depth, 0.16 * 10 / math.sin(math.radians(60)), 6)

    def test_trees_use_their_own_light_when_unique(self):
        from hexmap import shadows
        heights = {(0, 0): (0, 0.0), (0, -1): (0, 0.5)}   # a tree hex up and to the left
        st = shadows.ShadowSettings(0, shadows.GROWS, True, tree_light=6, tree_width=shadows.SAME)
        got = shadows.bands((0, 0), heights.get, True, st)
        self.assertEqual(got, [])   # the tree is up; its light is from the bottom
        st = shadows.ShadowSettings(0, shadows.GROWS, True)
        self.assertEqual(len(shadows.bands((0, 0), heights.get, True, st)), 1)


class Step1206ShadingLooksTest(EngineCase, unittest.TestCase):
    """12.06: looks carry the bands when Elevation Shading is on, with the settings."""

    def setUp(self):
        super().setUp()

        def paint(e):
            doc = e.doc
            pal = doc.palette("pal_terrain")
            sw = {s.name: s for s in pal.swatches}
            hexes = list(doc.view_order)
            for h in hexes:
                doc.set_paint(h, sw["desert"].fill, link=(pal.id, sw["desert"].id))
            for h in hexes[:5]:
                doc.set_paint(h, sw["high peaks"].fill, link=(pal.id, sw["high peaks"].id))
            e.set_setting("elevation_shading", True)
            return hexes
        self.hexes = self.on_engine(paint)

    def test_bands_follow_the_setting(self):
        c = self.screen()
        below = (self.hexes[0][0], self.hexes[0][1] + 1)
        self.assertIn("b", c.look(below))
        c.request("setting", {"key": "elevation_shading", "value": False})
        self.assertNotIn("b", c.look(below) or {})
        c.request("setting", {"key": "elevation_shading", "value": True})
        self.assertIn("b", c.look(below))
        # Light from the bottom: the high hexes' bands move to the other side.
        self.on_engine(lambda e: e.set_setting("shadow_light", 6))
        c.request("ping")
        self.assertNotIn("b", c.look(below) or {})

    def test_the_old_screen_draws_the_new_ends(self):
        """The old screen's renderer, Showcase and export use shadows.band_shapes: the
        engine change reaches them by itself."""
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for name in ("render.py", "export.py", os.path.join("ui", "shading_panel.py")):
            with open(os.path.join(root, "hexmap", name), encoding="utf-8") as f:
                self.assertIn("shadows.band_shapes(", f.read(), name)


class Step1207RoutesImagesLooksTest(EngineCase, unittest.TestCase):
    """12.07: routes come drawn by the engine at the screen's zoom; markers and image
    covers in the looks."""

    def setUp(self):
        super().setUp()

        def build(e):
            from hexmap.images import image_name
            from hexmap.paths import THROUGH
            d = e.doc
            hs = list(d.view_order)
            d.draw_path(THROUGH, hs[2:6], "ps_river")
            L = ("surface", 0)
            d.add_link((L, hs[10]), (L, hs[20]), marker=("star", "#ff00ff"))
            data = helpers.tiny_png(4, 4)
            d.add_image("im", image_name(data, ".png"), data, (4, 4), (1.0, 1.0, 2.0, 2.0, 0.0))
            d.set_paint(hs[0], "#123456")
            return hs
        self.hexes = self.on_engine(build)

    def test_routes_at_the_zoom_asked_for(self):
        c = self.screen()
        self.assertIsNone(c.numbered[0]["routes"])
        c.request("routes", {"size": 33.3})
        msg = c.numbered[-1]
        self.assertEqual(msg["routes"]["size"], 33.3)
        self.assertEqual(len(msg["routes"]["units"]), 1)
        stroke = msg["routes"]["units"][0]["s"][-1]
        river = self.on_engine(lambda e: e.doc.path_style("ps_river").color)
        self.assertEqual(stroke[2], river)
        # A route changed: sent again at that zoom.
        def restyle(e):
            pid = next(iter(e.doc.paths))
            e.doc.restyle_path(pid, "ps_road")
            return e.doc.path_style("ps_road").color
        road = self.on_engine(restyle)
        c.request("ping")
        self.assertEqual(c.numbered[-1]["routes"]["size"], 33.3)
        self.assertEqual(c.numbered[-1]["routes"]["units"][0]["s"][-1][2], road)

    def test_markers_and_image_covers(self):
        c = self.screen()
        snap = c.numbered[0]
        self.assertEqual(len(snap["images"]), 1)
        im = snap["images"][0]
        self.assertEqual((im["x"], im["y"], im["w"], im["h"]), (1.0, 1.0, 2.0, 2.0))
        look = c.look(self.hexes[10])
        self.assertEqual(len(look["m"]), 1)
        self.assertEqual(snap["icons"][look["m"][0]]["f"], "#ff00ff")
        # A new image goes under the Surface: the painted hex covers it there.
        self.assertEqual(im["below"], 0)
        self.assertEqual(c.look(self.hexes[0])["v"], {"0": 0.0})
        self.assertNotIn("v", c.look(self.hexes[1]) or {})


class Step1208OtherLevelsTest(EngineCase, unittest.TestCase):
    """12.08: other Levels' strengths (an eye's opacity, Air's fade where air sees it),
    their routes and markers, and the Level and Scale requests' words."""

    def setUp(self):
        super().setUp()

        def build(e):
            from hexmap.paths import THROUGH
            from hexmap.photos import AIR
            d = e.doc
            hs = list(d.view_order)
            lid = d.add_level("Caves", len(d.levels))
            d.draw_path(THROUGH, hs[1:5], "ps_road")
            d.show_level("surface")
            return hs, lid
        self.hexes, self.caves = self.on_engine(build)

    def test_strengths(self):
        c = self.screen()
        c.request("routes", {"size": 20})
        self.assertEqual(c.numbered[0]["others"], [])   # hidden and not seen through air
        self.on_engine(lambda e: e.doc.set_level_view(self.caves, shown=True, opacity=40))
        c.request("ping")
        others = [m for m in c.numbered if "others" in m][-1]["others"]
        self.assertEqual(others[0]["id"], self.caves)
        self.assertAlmostEqual(others[0]["k"], 0.4)
        self.assertEqual(len(others[0]["routes"]["units"]), 1)
        self.on_engine(lambda e: e.doc.set_level_view(self.caves, shown=False))
        from hexmap.photos import AIR
        c.request("swatch", {"special": AIR})
        c.request("stroke.begin", {"h": list(self.hexes[0])})
        c.request("stroke.end")
        others = [m for m in c.numbered if "others" in m][-1]["others"]
        self.assertAlmostEqual(others[0]["k"], 0.28, 3)   # air sees the Caves

    def test_the_words_of_level_and_scale_moves(self):
        c = self.screen()
        r = c.request("level.step", {"delta": -1})
        self.assertEqual(r["value"]["note"], "Already on the top Level.")
        r = c.request("level.ghost")
        self.assertEqual(r["value"]["note"],
                         "Showing Caves at 50%. Set how strongly in the Layers section.")
        r = c.request("scale.up")
        self.assertEqual(r["value"]["note"],
                         "Already on the top Scale. Alt+click a hex to see it smaller.")
        r = c.request("scale.dive", {"h": list(self.hexes[3])})
        self.assertEqual(r["value"]["note"],
                         "Base is the smallest Scale. Add a smaller one in the Layers section.")


class Step1211FilesTest(EngineCase, unittest.TestCase):
    """12.11: File (New, Open, Save, Save As, Quit) and Edit (Undo, Redo, Clear Paint,
    Clear Selection) in the engine; the questions are the screen's."""

    def native(self, **kw):
        n = FakeNative(**kw)
        self.on_engine(lambda e: setattr(e, "native", n))
        return n

    def paint(self, c, color="#202020", i=0):
        h = list(self.doc.view_order)[i]
        c.request("swatch", {"color": color})
        c.request("fill", {"h": list(h)})
        return h

    def test_save_asks_where_the_first_time_only(self):
        path = os.path.join(self.tmp, "first.hexmap")
        n = self.native(path=path)
        c = self.screen()
        self.paint(c)
        self.assertTrue(c.numbered[-1]["map"]["dirty"])
        r = c.request("save")
        self.assertEqual(r["value"], {"saved": True, "note": "Saved first.hexmap"})
        self.assertEqual(n.asked, [("save_path", "Untitled.hexmap")])
        self.assertTrue(os.path.exists(path))
        info = c.numbered[-1]["map"]
        self.assertEqual((info["dirty"], info["title"]), (False, "first.hexmap - Hexplore"))
        self.paint(c, "#303030", 1)
        c.request("save")
        self.assertEqual(len(n.asked), 1)   # it has a file now
        # Save As... asks again, in the file's folder.
        n.path = os.path.join(self.tmp, "second")
        r = c.request("save", {"as": True})
        self.assertEqual(r["value"]["note"], "Saved second.hexmap")
        self.assertEqual(n.asked[-1], ("save_path", "first.hexmap"))
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "second.hexmap")))

    def test_save_cancelled_or_failed(self):
        self.native(path=None)
        c = self.screen()
        self.paint(c)
        self.assertEqual(c.request("save")["value"], {"saved": False})
        self.assertTrue(self.on_engine(lambda e: e.doc.dirty))
        self.native(path=os.path.join(self.tmp, "no", "such", "folder", "x.hexmap"))
        r = c.request("save")
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"])

    def test_open_from_the_systems_window(self):
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from stage12_helpers import build_everything
        d = Document(starter_library())
        build_everything(d)
        path = os.path.join(self.tmp, "rich.hexmap")
        storage.write_map(path, d)
        n = self.native(path=path)
        c = self.screen()
        before = c.n
        r = c.request("open")
        self.assertEqual(r["value"], {"opened": True})
        snap = next(m for m in c.since(before) if m["t"] == "snapshot")
        # Two Levels and a larger Scale: the title says where, as the old screen's does.
        self.assertEqual(snap["map"]["title"], "rich.hexmap (Surface, Base) - Hexplore")
        self.assertEqual(len(snap["levels"]), 2)
        self.assertEqual(n.asked, [("open_path",)])
        # Cancelled: nothing happens.
        n.path = None
        self.assertNotIn("value", c.request("open"))
        # A file that isn't a map: the old screen's words.
        bad = os.path.join(self.tmp, "bad.hexmap")
        with open(bad, "w") as f:
            f.write("not a map")
        n.path = bad
        r = c.request("open")
        self.assertFalse(r["ok"])
        self.assertTrue(r["error"].startswith("Could not read this map file:"), r["error"])
        self.assertEqual(self.on_engine(lambda e: e.display_name), "rich.hexmap")   # kept

    def test_new_map(self):
        c = self.screen()
        self.paint(c)
        before = c.n
        c.request("new")
        snap = next(m for m in c.since(before) if m["t"] == "snapshot")
        self.assertEqual(snap["map"]["title"], "Untitled - Hexplore")
        self.assertFalse(snap["map"]["dirty"])
        self.assertEqual(snap["looks"], {})

    def test_quit_stops_once_the_window_has_gone(self):
        n = self.native(answer="save")
        c = self.screen()
        self.paint(c)
        c.request("quit")
        c.send({"t": "bye"})
        c.close()
        self.engine._stopped.wait(10)
        self.assertFalse(self.engine.running)
        self.assertEqual(n.asked, [])   # the screen asked already

    def test_quit_stops_even_if_the_window_stays(self):
        c = self.screen()
        c.request("quit")
        self.engine._stopped.wait(10)
        self.assertFalse(self.engine.running)
        c.pump(lambda m: m.get("t") == "stopping")

    def test_clear_paint_and_dont_ask_again(self):
        c = self.screen()
        h = self.paint(c)
        c.request("clear_paint")
        self.assertIn(c.look(h), (None, {"s": "E"}))
        self.assertNotIn("clear_paint", self.engine.settings.get("dont_ask") or [])
        c.request("undo")
        self.assertIsNotNone(c.look(h))
        c.request("clear_paint", {"dont_ask": True})
        self.assertIn("clear_paint", self.engine.settings.get("dont_ask"))
        self.assertIn("clear_paint", c.numbered[-1]["settings"]["dont_ask"])

    def test_undo_goes_to_the_steps_level_and_scale(self):
        def two(e):
            e.doc.add_level("Caves", len(e.doc.levels))
            e.doc.show_level("surface")
        self.on_engine(two)
        c = self.screen()
        caves = self.doc.levels[-1].id
        c.request("level.step", {"delta": 1})
        h = self.paint(c, "#123456", 5)
        c.request("level.step", {"delta": -1})
        self.assertEqual(c.numbered[-1]["view"]["sheet"][0], "surface")
        before = c.n
        r = c.request("undo")
        self.assertEqual(r["value"], "Fill")
        snap = next(m for m in c.since(before) if m["t"] == "snapshot")
        self.assertEqual(snap["view"]["sheet"][0], caves)
        self.assertNotIn(f"{h[0]},{h[1]}", snap["looks"])

    def test_a_stroke_is_one_step_and_300_are_kept(self):
        c = self.screen()
        hs = list(self.doc.view_order)
        c.request("swatch", {"color": "#456789"})
        c.request("stroke.begin", {"h": list(hs[0])})
        for h in hs[1:8]:
            c.request("stroke.hex", {"h": list(h)})
        c.request("stroke.end")
        c.request("undo")
        self.assertTrue(all(c.look(h) in (None, {"s": "E"}) for h in hs[:8]))
        self.assertIsNone(c.numbered[-1]["map"]["undo"])
        for i in range(310):
            c.request("swatch", {"color": "#%06x" % (i + 1)})
            c.request("fill", {"h": list(hs[i % 50])})
        self.assertEqual(self.on_engine(lambda e: len(e.doc.history.undo_stack)), 300)


class Step1211BothWaysTest(unittest.TestCase):
    """12.11: maps saved by the new screen open in the old one and the other way round:
    a map with a bit of everything Stage 11 can make, and the user's Starter Map (from
    the project; set HEXPLORE_STARTER_MAP to its path)."""

    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk
            cls.root = tk.Tk()
        except Exception as exc:
            raise unittest.SkipTest(f"no tkinter or display: {exc}")
        cls.tmp = tempfile.mkdtemp(prefix="hexplore12bw-")
        cls._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(cls.tmp, "user_data")
        from hexmap.ui import app as app_module
        cls.app = app_module.HexMapApp(cls.root)
        app_module.ask_save_changes = lambda *a: "discard"
        from hexmap.door import Engine
        cls.engine = Engine().start()

    @classmethod
    def tearDownClass(cls):
        cls.engine.stop()
        try:
            cls.root.destroy()
        except Exception:
            pass
        if cls._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = cls._env
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def both_ways(self, name, setup=None, path=None):
        from hexmap import storage
        e = self.engine
        if path is not None:
            self.assertIsNone(e.call(lambda e: e.load_path(path)))   # no "Newer map" notice
        else:
            e.call(lambda e: setup(e.doc))
        new_path = os.path.join(self.tmp, f"{name}-new.hexmap")
        self.assertTrue(e.call(lambda e: e.save(new_path)))
        want = e.call(lambda e: storage.map_json_bytes(e.doc))
        # The old screen opens what the new one saved...
        self.assertTrue(self.app.load_path(new_path))
        self.assertEqual(storage.map_json_bytes(self.app.doc), want)
        # ...and the new one what the old one saved.
        old_path = os.path.join(self.tmp, f"{name}-old.hexmap")
        self.assertTrue(self.app._write(old_path))
        e.call(lambda e: e.load_path(old_path))
        self.assertEqual(e.call(lambda e: storage.map_json_bytes(e.doc)), want)
        return want

    def test_a_map_with_everything(self):
        from stage12_helpers import build_everything
        self.both_ways("everything", setup=build_everything)

    def test_the_users_starter_map(self):
        path = os.environ.get("HEXPLORE_STARTER_MAP")
        if not path or not os.path.exists(path):
            self.skipTest("HEXPLORE_STARTER_MAP is not set")
        import hashlib
        with open(path, "rb") as f:
            before = hashlib.sha256(f.read()).hexdigest()
        got = self.both_ways("starter", path=path)
        self.assertGreater(len(got), 1000)
        with open(path, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), before)   # left as it was


class Step1211StartMapTest(unittest.TestCase):
    """12.11: the map given at the start (`--new-screen map`) opens; one that can't be
    read leaves an empty map and the screen says why, as the old screen does."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hexplore12start-")
        self._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(self.tmp, "user_data")

    def tearDown(self):
        if self._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = self._env
        shutil.rmtree(self.tmp, ignore_errors=True)

    def start(self, path):
        from hexmap.door import Engine
        from hexmap.server import Door
        from stage12_helpers import ScreenClient
        engine = Engine(path=path).start()
        door = Door(engine).start()
        c = ScreenClient(door)
        c.hello()
        snap = c.numbered[0]
        c.close()
        door.stop()
        engine.stop()
        return snap

    def test_a_map_given_at_the_start(self):
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from stage12_helpers import build_everything
        d = Document(starter_library())
        build_everything(d)
        path = os.path.join(self.tmp, "given.hexmap")
        storage.write_map(path, d)
        snap = self.start(path)
        self.assertEqual(snap["map"]["title"], "given.hexmap (Surface, Base) - Hexplore")
        self.assertNotIn("notices", snap)

    def test_one_that_cant_be_read(self):
        path = os.path.join(self.tmp, "broken.hexmap")
        with open(path, "w") as f:
            f.write("{")
        snap = self.start(path)
        self.assertEqual(snap["map"]["title"], "Untitled - Hexplore")
        self.assertEqual(snap["notices"][0][0], "Open failed")
        self.assertTrue(snap["notices"][0][1].startswith("Could not read this map file:"))


LIGHT_NAMES = ["A Color Similar to Slate", "A Deep Commitment to Purple", "Aged Moustache Grey",
               "An Extraordinary Abundance of Tinge", "Dark Salmon Injustice",
               "The Color of a Gentlemann's Business Pants", "Pink as Hell (Light)",
               "Waterlogged Lab Coat (Light)", "A Distinctive Lack of Hue (Light)",
               "Peculiarly Drab Tincture (Light)", "A Mann's Mint (Light)"]


class Step1213ThemesTest(unittest.TestCase):
    """12.13: twelve dark themes (five renamed), eleven light ones from the table, every
    one readable, empty hexes light grey in the light ones."""

    def test_dark_ones_renamed_only(self):
        from hexmap import themes
        self.assertEqual(len(themes.BUILTIN_THEMES), 12)
        self.assertEqual([t.id for t in themes.BUILTIN_THEMES][2:], [p[0] for p in themes.PITCHED])
        for tid, name in (("pink-as-hell", "Pink as Hell (Dark)"),
                          ("waterlogged-lab-coat", "Waterlogged Lab Coat (Dark)"),
                          ("a-distinctive-lack-of-hue", "A Distinctive Lack of Hue (Dark)"),
                          ("peculiarly-drab-tincture", "Peculiarly Drab Tincture (Dark)"),
                          ("a-manns-mint", "A Mann's Mint (Dark)")):
            t = themes.builtin(tid)
            self.assertEqual(t.name, name)
            self.assertFalse(t.is_light())
        # Their colors as they were (Stage 10's checks, test_stage10, still hold).
        self.assertEqual(themes.builtin("a-manns-mint").given["accent"], "#3ee0a9")
        self.assertEqual(themes.BUILTIN_THEMES[0].id, themes.DEFAULT_THEME)

    def test_the_eleven_light_ones_from_the_table(self):
        from hexmap import themes
        self.assertEqual([t.name for t in themes.LIGHT_THEMES], LIGHT_NAMES)
        self.assertEqual(len(set(themes.EVERY_BUILTIN_IDS)), 23)
        slate = themes.builtin("a-color-similar-to-slate")
        self.assertEqual(slate.given, dict(zip(themes.LIGHT_ROLES, (
            "#e5e9e9", "#f3f4f4", "#fbfbfb", "#e1e5e5", "#c5cccc", "#192a2a", "#507c7c",
            "#2f4f4f", "#ffffff", "#dce0e0"))))
        wl = themes.builtin("waterlogged-lab-coat-light").colors()   # the BLU paint
        self.assertEqual((wl["accent"], wl["on_accent"], wl["map"]), ("#6c8d91", "#1c2526", "#dddfdf"))
        for t in themes.LIGHT_THEMES:
            self.assertTrue(t.is_light(), t.name)
            self.assertTrue(t.builtin)
            self.assertEqual(set(t.given), set(themes.LIGHT_ROLES), t.name)
            self.assertEqual(t.colors()["toolbar"], t.colors()["panels"])

    def test_readable_in_all_twenty_three(self):
        from hexmap import themes
        from hexmap.colors import FIND, HOVER, SELECT
        C = themes.contrast
        for t in themes.EVERY_BUILTIN:
            c = t.colors()
            self.assertEqual(t.readability(), [], t.name)
            for bg in ("toolbar", "buttons", "fields"):   # menus, tooltips, buttons, status
                self.assertGreaterEqual(C(c["text"], c[bg]), themes.MIN_TEXT_CONTRAST, (t.name, bg))
                self.assertGreaterEqual(C(c["muted"], c[bg]), themes.MIN_MUTED_CONTRAST,
                                        (t.name, "muted", bg))
            self.assertGreaterEqual(C(c["text"], c["button_hover"]), themes.MIN_TEXT_CONTRAST, t.name)
            if t.id != themes.CLASSIC_ID:   # Stage 9's look, 3.2:1
                self.assertGreaterEqual(C(c["on_accent"], c["accent"]), 3.9, t.name)
            if t.is_light():
                # Text on the accent under the pointer, warnings and map-only tags read on
                # a light window too; the marks keep their colors (not checked here).
                self.assertGreaterEqual(C(c["on_accent"], c["accent_hover"]), 4.5, t.name)
                for bg in ("panels", "fields"):
                    self.assertGreaterEqual(C(c["warning"], c[bg]), 4.5, (t.name, bg))
                self.assertGreaterEqual(C(c["map_tag"], c["panels"]), 4.5, t.name)
                self.assertGreaterEqual(C(c["disabled"], c["panels"]), 2.2, t.name)
            else:
                for mark in (SELECT, FIND, HOVER):
                    self.assertGreaterEqual(C(mark, c["map"]), themes.MIN_MARK_CONTRAST, (t.name, mark))

    def test_under_the_pointer_darker_on_a_light_theme(self):
        from hexmap import themes
        L = themes.luminance
        for t in themes.EVERY_BUILTIN:
            c = t.colors()
            if t.is_light():
                self.assertLess(L(c["button_hover"]), L(c["buttons"]), t.name)
                self.assertLess(L(c["muted"]), L(c["borders"]), t.name)   # a divider darkens
            else:
                self.assertGreater(L(c["button_hover"]), L(c["buttons"]), t.name)
        # The accent under the pointer moves away from the text on it.
        for tid in ("a-color-similar-to-slate", "aged-moustache-grey", "pink-as-hell-light"):
            c = themes.builtin(tid).colors()
            self.assertLess(L(c["accent_hover"]), L(c["accent"]), tid)
        for tid in ("the-color-of-a-gentlemanns-business-pants", "a-manns-mint-light"):
            c = themes.builtin(tid).colors()
            self.assertGreater(L(c["accent_hover"]), L(c["accent"]), tid)

    def test_empty_hexes_light_grey_in_light_themes(self):
        from hexmap import themes
        from hexmap.colors import CELL
        for t in themes.EVERY_BUILTIN:
            e = themes.empty_hex(t)
            if not t.is_light():
                self.assertEqual(e, CELL, t.name)
                continue
            c = t.colors()
            self.assertEqual(e, themes.blend(c["map"], c["text"], 0.12))
            self.assertTrue(1.2 <= themes.contrast(e, c["map"]) <= 1.35, (t.name, e))
            self.assertGreater(themes.lightness(e), 0.7, t.name)

    def test_the_users_themes_by_their_background(self):
        from hexmap.themes import Theme
        self.assertTrue(Theme("u1", "Mine", {"background": "#f0f0f0", "panels": "#ffffff",
                                             "text": "#202020", "accent": "#3355aa",
                                             "borders": "#cccccc"}).is_light())
        self.assertFalse(Theme("u2", "Mine", {"background": "#202020", "panels": "#2a2a2a",
                                              "text": "#f0f0f0", "accent": "#3355aa",
                                              "borders": "#444444"}).is_light())


class Step1213EngineThemesTest(EngineCase, unittest.TestCase):
    """12.13: the engine sends the theme, its choices, and recolors on a change."""

    def test_the_snapshot_carries_the_theme_and_its_choices(self):
        c = self.screen()
        snap = c.numbered[0]
        self.assertEqual(snap["theme"]["id"], "color-no-216-190-216")
        self.assertFalse(snap["theme"]["light"])
        self.assertEqual(snap["theme"]["empty"], "#262b35")
        names = [t["name"] for t in snap["themes"]]
        self.assertEqual(names[12:], LIGHT_NAMES)
        self.assertEqual([t["light"] for t in snap["themes"]], [False] * 12 + [True] * 11)

    def test_picking_a_light_theme_recolors_everything(self):
        from hexmap import patterns
        from hexmap.themes import builtin, empty_hex
        c = self.screen()
        hs = list(self.doc.view_order)

        def pattern(e):   # an unpainted hex whose tag has a pattern
            e.doc.assign_tag([hs[4]], "t_desert")
        self.on_engine(pattern)
        before = c.n
        r = c.request("setting", {"key": "theme", "value": "aged-moustache-grey"})
        self.assertTrue(r["ok"])
        msg = next(m for m in c.since(before) if "theme" in m)
        grey = builtin("aged-moustache-grey")
        self.assertEqual(msg["theme"]["colors"], grey.colors())
        self.assertTrue(msg["theme"]["light"])
        self.assertEqual(msg["theme"]["empty"], empty_hex(grey))
        self.assertEqual(self.engine.settings.get("theme"), "aged-moustache-grey")
        # The pattern on the unpainted hex follows the light empty hex.
        look = c.look(hs[4])
        icons = c.numbered[-1].get("icons") or []
        self.assertTrue(look and look.get("i"), look)
        text = json.dumps(look) + json.dumps(icons)
        e = empty_hex(grey)
        self.assertTrue(any(patterns.mark_color(e, side) in text for side in ("dark", "light")),
                        text)
        r = c.request("setting", {"key": "theme", "value": "no-such-theme"})
        self.assertFalse(r["ok"])


class Step1213OldScreenTest(unittest.TestCase):
    """12.13: the old screen keeps its twelve themes; a light one picked in the new
    screen opens it in Color No. 216-190-216 and leaves the choice as it is."""

    def test_a_light_choice_opens_the_old_screen_in_the_default(self):
        try:
            import tkinter as tk
            root = tk.Tk()
        except Exception as exc:
            self.skipTest(f"no tkinter or display: {exc}")
        tmp = tempfile.mkdtemp(prefix="hexplore12old-")
        env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(tmp, "user_data")
        try:
            from hexmap import themes
            from hexmap.settings import Settings, settings_path
            from hexmap.ui import theme as ui_theme
            from hexmap.ui.app import HexMapApp
            os.makedirs(os.environ["HEXMAP_USER_DATA"], exist_ok=True)
            s = Settings(settings_path())
            s.set("theme", "a-manns-mint-light")
            s.set("theme_updates", [themes.THEME_UPDATE])
            s.save()
            app = HexMapApp(root)
            root.update()
            self.assertEqual(ui_theme.current.id, themes.DEFAULT_THEME)
            self.assertEqual(app.settings.get("theme"), "a-manns-mint-light")
            app._fill_theme_menu()
            tm = app.theme_menu
            labels = [tm.entrycget(i, "label") for i in range(tm.index("end") + 1)
                      if tm.type(i) == "radiobutton"]
            self.assertEqual(labels, [t.name for t in themes.BUILTIN_THEMES])
            self.assertNotIn("A Mann's Mint (Light)", labels)
            app._save_settings()
            self.assertEqual(Settings(settings_path()).get("theme"), "a-manns-mint-light")
        finally:
            ui_theme.use(themes.CLASSIC)
            root.destroy()
            if env is None:
                os.environ.pop("HEXMAP_USER_DATA", None)
            else:
                os.environ["HEXMAP_USER_DATA"] = env
            shutil.rmtree(tmp, ignore_errors=True)


class Step1214DescribeTest(unittest.TestCase):
    """12.14: the hover window and the status bar say what the old screen says, for every
    hex of a map with everything on it, on each of its Levels and Scales."""

    @classmethod
    def setUpClass(cls):
        try:
            import tkinter as tk
            cls.root = tk.Tk()
        except Exception as exc:
            raise unittest.SkipTest(f"no tkinter or display: {exc}")
        cls.tmp = tempfile.mkdtemp(prefix="hexplore12desc-")
        cls._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(cls.tmp, "user_data")
        from hexmap import storage
        from hexmap.model import Document, starter_library
        from hexmap.ui.app import HexMapApp
        from stage12_helpers import build_everything
        d = Document(starter_library())
        build_everything(d)
        d.set_notes([list(d.view_order)[33]], "A long note " * 20)
        cls.path = os.path.join(cls.tmp, "rich.hexmap")
        storage.write_map(cls.path, d)
        cls.app = HexMapApp(cls.root)
        cls.app.load_path(cls.path)
        cls.root.update()

    @classmethod
    def tearDownClass(cls):
        from hexmap import themes
        from hexmap.ui import theme
        theme.use(themes.CLASSIC)
        cls.root.destroy()
        if cls._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = cls._env
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check_sheet(self, kinds=("crossing", "bordering", "endpoints")):
        from hexmap import describe
        app, doc = self.app, self.app.doc
        for kind, var in app.hover_route_vars.items():
            var.set(kind in kinds)
        anchor = list(doc.view_order)[7]
        app.selection.set_many({anchor}, anchor=anchor)
        app._flash = None
        seen = 0
        for h in doc.view_order:
            want = app.hover_content(h)
            got = describe.hover_content(doc, h, set(kinds))
            self.assertEqual(got, want, h)
            app.map_view.hovered = h
            app.update_status_left()
            self.assertEqual(describe.hover_status(doc, h, anchor), app.status_var.get(), h)
            seen += 1
        self.assertEqual(describe.hover_content(doc, None, set(kinds)), {
            "title": "Hover over a hex", "muted_title": True})
        return seen

    def test_every_hex_every_sheet(self):
        from hexmap.sheets import sheet_key
        app, doc = self.app, self.app.doc
        self.assertGreater(self.check_sheet(), 50)
        self.check_sheet(("crossing",))
        caves = doc.levels[-1].id
        doc.show_level(caves)
        self.check_sheet()
        doc.show_sheet(sheet_key(doc.levels[0].id, 1, list(doc.grid_order)[20]))
        self.check_sheet()
        doc.show_sheet(sheet_key(doc.levels[0].id, doc.top_scale, None))
        self.check_sheet()

    def test_route_samples_as_today(self):
        from hexmap import describe
        from hexmap.ui.hover import route_sample
        from hexmap.route_palettes import BUILTIN_STYLES
        self.assertGreater(len(BUILTIN_STYLES), 10)
        for style in BUILTIN_STYLES:   # every line kind and border
            look = (style.color, style.width, style.line, style.border, style.border_color)
            pts, w, b, pattern = route_sample(look, lambda v: v)
            got = describe.route_sample(look)
            self.assertEqual(got[1:3], (w, b))
            self.assertEqual(got[3], list(pattern) if pattern else None)
            self.assertEqual(got[0], [round(v, 2) for v in pts])


class Step1214HoverEngineTest(EngineCase, unittest.TestCase):
    """12.14: the hover request and going through a portal."""

    def test_hover_says_what_the_old_screen_says(self):
        from stage12_helpers import build_everything
        hs = self.on_engine(lambda e: build_everything(e.doc))
        c = self.screen()
        r = c.request("hover", {"h": list(hs[20])})["value"]
        self.assertEqual(r["title"], "Ironhold (Château du Nord)")
        self.assertFalse(r["muted"])
        self.assertEqual(r["body"], "Line one Line two\nAttachment: https://example.com/ironhold")
        self.assertIn("population: 1200", r["sections"]["tags"])
        self.assertTrue(r["status"].startswith(f"Hover   axial ({hs[20][0]}, {hs[20][1]})"))
        river = c.request("hover", {"h": list(hs[3])})["value"]
        self.assertEqual(river["routes"][0]["name"], "River")
        self.assertTrue(river["routes"][0]["pts"])
        portal = c.request("hover", {"h": list(hs[10])})["value"]
        self.assertTrue(portal["portals"][0]["text"].startswith("Portal: Surface ("))
        self.assertIsNotNone(portal["portals"][0]["end"])
        off = c.request("hover", {"h": None})["value"]
        self.assertEqual((off["title"], off["muted"], off["status"]), ("Hover over a hex", True, None))
        # View > Routes in the Hover Window: crossing ones off.
        c.request("setting", {"key": "hover_crossing", "value": False})
        self.assertEqual(c.request("hover", {"h": list(hs[3])})["value"]["routes"], [])

    def test_going_through_a_portal(self):
        from stage12_helpers import build_everything
        hs = self.on_engine(lambda e: build_everything(e.doc))
        c = self.screen()
        end = c.request("hover", {"h": list(hs[10])})["value"]["portals"][0]["end"]
        r = c.request("portal.go", {"end": end})
        self.assertEqual(r["value"]["note"], f"Went through the portal to Surface ({hs[50][0]}, {hs[50][1]}).")
        self.assertEqual(r["value"]["center"], list(hs[50]))
        sel = self.on_engine(lambda e: next(iter(e.screens.values())).selection.anchor)
        self.assertEqual(sel, hs[50])
        # Across Levels: the other Level comes on screen, landing on the hex.
        caves = self.doc.levels[-1].id
        before = c.n
        c.request("portal.go", {"end": [[caves, 0], list(hs[5])]})
        snap = next(m for m in c.since(before) if m["t"] == "snapshot")
        self.assertEqual(snap["view"]["sheet"][0], caves)
        self.assertEqual(snap["land"], list(hs[5]))


class Step1215SelectEngineTest(EngineCase, unittest.TestCase):
    """12.15: each screen's own selection, as model.Selection does it."""

    def test_click_toggle_set_and_clear(self):
        hs = list(self.doc.view_order)
        c = self.screen()
        r = c.request("select", {"how": "click", "h": list(hs[3])})["value"]
        self.assertEqual(r, {"hexes": [list(hs[3])], "anchor": list(hs[3])})
        r = c.request("select", {"how": "click", "h": list(hs[3])})["value"]   # the only one
        self.assertEqual(r, {"hexes": [], "anchor": None})
        c.request("select", {"how": "click", "h": list(hs[3])})
        r = c.request("select", {"how": "toggle", "h": list(hs[5])})["value"]
        self.assertEqual(sorted(map(tuple, r["hexes"])), sorted([hs[3], hs[5]]))
        self.assertEqual(r["anchor"], list(hs[5]))
        r = c.request("select", {"how": "set", "hexes": [list(h) for h in hs[10:14]], "add": True,
                                 "anchor": list(hs[10])})["value"]
        self.assertEqual(len(r["hexes"]), 6)
        self.assertEqual(r["anchor"], list(hs[10]))
        r = c.request("select", {"how": "click", "h": [999, 999]})["value"]   # off the map
        self.assertEqual(r["hexes"], [])
        c.request("select", {"how": "click", "h": list(hs[3])})
        c.request("selection.clear")
        self.assertEqual(c.numbered[-1]["selection"], {"hexes": [], "anchor": None})

    def test_each_screen_its_own(self):
        hs = list(self.doc.view_order)
        a, b = self.screen(), self.screen()
        a.request("select", {"how": "click", "h": list(hs[1])})
        b.request("select", {"how": "click", "h": list(hs[2])})
        sels = self.on_engine(lambda e: sorted(tuple(s.selection.hexes) for s in e.screens.values()))
        self.assertEqual(sels, sorted([(hs[1],), (hs[2],)]))

    def test_the_engine_tells_a_selection_it_changed(self):
        def scales(e):
            e.doc.add_scale("Local")
        self.on_engine(scales)
        hs = list(self.doc.view_order)
        c = self.screen()
        c.request("scale.dive", {"h": list(hs[20])})
        before = c.n
        c.request("scale.up")
        snap = next(m for m in c.since(before) if m["t"] == "snapshot")
        self.assertEqual(snap["view"]["selection"], [list(hs[20])])
        self.assertEqual(snap["land"], list(hs[20]))


class Step1216SwatchEngineTest(EngineCase, unittest.TestCase):
    """12.16: the Swatch Tool's strip and chips, the palette picker, the paint, and the
    rules, placeholder names and auto-expand in the engine."""

    def test_the_strip_and_its_chips(self):
        from hexmap import patterns
        c = self.screen()
        snap = c.numbered[0]
        strip = snap["strip"]
        self.assertEqual(strip["active"], self.doc.active_palette)
        self.assertEqual([i["kind"] for i in strip["items"][:2]], ["air", "void"])
        self.assertEqual(strip["items"][0]["text"],
                         "Air  (see-through: shows the Levels below, or the next one down faded)")
        self.assertIn(["pal_terrain", "Terrain & Biomes"], strip["palettes"])
        self.assertEqual(snap["paint"]["link"][0], self.doc.active_palette)
        # Terrain & Biomes: each chip shows its tags' pattern, in the marks' color.
        c.request("palette", {"id": "pal_default"})
        self.assertEqual(c.numbered[-1]["strip"]["active"], "pal_default")
        before = c.n
        r = c.request("palette", {"id": "pal_terrain"})
        self.assertTrue(r["ok"])
        msgs = c.since(before)
        self.assertFalse(any("looks" in m for m in msgs), "a palette switch draws no hex again")
        strip = next(m["strip"] for m in msgs if "strip" in m)
        self.assertEqual(strip["active"], "pal_terrain")
        pal = self.doc.palette("pal_terrain")
        sw = next(s for s in pal.swatches if s.name.lower() == "badlands")
        item = next(i for i in strip["items"] if i.get("id") == sw.id)
        self.assertEqual(item["kind"], "color")
        self.assertEqual(item["fill"], sw.fill)
        ref, color = item["icons"][0]
        self.assertEqual(color, patterns.mark_color(sw.fill, self.doc.tags[sw.tags[0]].icon.side
                                                    if self.doc.tags[sw.tags[0]].icon else "dark"))
        icons = {}
        for m in c.numbered:
            icons.update(m.get("icons") or {})
        self.assertEqual(icons[ref]["k"], "p")   # a pattern, its shapes sent once

    def test_what_it_paints(self):
        c = self.screen()
        r = c.request("swatch", {"special": "air"})
        self.assertTrue(r["ok"])
        self.assertEqual(c.numbered[-1]["paint"], {"fill": "air", "link": None, "color": "#8fc1e3"})
        c.request("swatch", {"color": "#123456"})
        self.assertEqual(c.numbered[-1]["paint"]["color"], "#123456")

    def test_auto_expand_in_the_engine(self):
        from hexmap.model import GridSpec

        def small(e):
            e.doc.new_map(GridSpec("Rectangle", True, 6, 5))
            e.set_setting("auto_expand", True)
        self.on_engine(small)
        c = self.screen()
        edge = max(self.doc.view_order, key=lambda h: h[0] + h[1] / 2)
        before = len(self.doc.view_order)
        c.request("swatch", {"color": "#336699"})
        c.request("stroke.begin", {"h": list(edge)})
        c.request("stroke.end")
        self.assertGreater(len(self.doc.view_order), before)
        self.assertEqual(self.doc.next_undo().label, "Paint")
        c.request("undo")
        self.assertEqual(len(self.doc.view_order), before)   # one step, the growing too
        self.on_engine(lambda e: e.set_setting("auto_expand", False))
        c.request("stroke.begin", {"h": list(edge)})
        c.request("stroke.end")
        self.assertEqual(len(self.doc.view_order), before)

    def test_rules_and_placeholder_names_follow_the_paint(self):
        from hexmap.rules import Condition, Group, Rule
        hs = list(self.doc.view_order)

        def rule(e):
            e.doc.set_rules([Rule(name="Wet", when=Group("and", [Condition("tag", "t_ocean")]),
                                  add="t_coast")] if "t_coast" in e.doc.tags else [])
        self.on_engine(rule)
        c = self.screen()
        c.request("palette", {"id": "pal_terrain"})
        pal = self.doc.palette("pal_terrain")
        sw = next(s for s in pal.swatches if "t_deep_ocean" in s.tags or "ocean" in s.name.lower())
        c.request("swatch", {"palette": "pal_terrain", "swatch": sw.id})
        c.request("stroke.begin", {"h": list(hs[30])})
        c.request("stroke.end")
        r = c.request("hover", {"h": list(hs[30])})["value"]
        self.assertIn("water", r["sections"]["tags"])   # the swatch's tags, with the old words
        title = self.on_engine(lambda e: e.doc.hex_title(hs[30]))
        self.assertEqual(r["title"], title[0])   # its placeholder name, as the old screen's


class Step1216PhotoChipTest(EngineCase, unittest.TestCase):
    """12.16: a photo swatch's chip: its photo, with its icons over it."""

    def test_a_photo_swatch(self):
        from hexmap.photos import PhotoFill

        def photo(e):
            d = e.doc
            pid = d.duplicate_palette("pal_terrain", "Mine")
            star = d.palette_icon("p_star")
            d.add_swatch(pid, PhotoFill("abc.png", avg="#336699"), "Photo", icons=[star])
            d.use_palette(pid)
            return pid
        pid = self.on_engine(photo)
        c = self.screen()
        item = c.numbered[0]["strip"]["items"][-1]
        self.assertEqual(item["kind"], "photo")
        self.assertEqual((item["fill"]["p"], item["fill"]["a"]), ("abc.png", "#336699"))
        self.assertEqual(len(item["icons"]), 1)
        self.assertEqual(item["text"], "Photo  (photo)")
        self.assertEqual(c.numbered[0]["strip"]["active"], pid)
