"""Claude's check of Stage 16, on the screen: one whole evening as people play it, with the
DM's page and two players' pages in Chrome. HEXPLORE_SHOTS=folder also takes pictures of the
windows and screens in a dark and a light theme.
"""

import json
import os
import shutil
import sys
import tempfile
import unittest

from chrome import CHROME, NO_CHROME, ScreenCase

from hexmap import addons, storage
from hexmap.model import SURFACE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV = ("HEXPLORE_ADDONS_DIR", "HEXPLORE_ONLINE_FROM", "HEXPLORE_TEST_LOOPBACK",
       "HEXPLORE_TEST_LAN_IP", "HEXPLORE_TEST_AUTOSAVE_SEC")
DARK, LIGHT = "color-no-216-190-216", "a-manns-mint-light"


@unittest.skipIf(CHROME is None, NO_CHROME)
class WholeSessionTest(ScreenCase):
    size = (1366, 768)

    def setUp(self):
        self._addons = tempfile.mkdtemp(prefix="hexplore-session-")
        self._saved = {k: os.environ.pop(k, None) for k in ENV}
        os.environ["HEXPLORE_ADDONS_DIR"] = self._addons
        os.environ["HEXPLORE_ONLINE_FROM"] = os.path.join(ROOT, "dist", "hexplore-online.zip")
        os.environ["HEXPLORE_TEST_LOOPBACK"] = "1"
        os.environ["HEXPLORE_TEST_LAN_IP"] = "127.0.0.1"
        self.pages = []
        self.shots = os.environ.get("HEXPLORE_SHOTS")
        super().setUp()

    def tearDown(self):
        # A page whose connection was cut says so in its console while it tries again.
        errors = [e for t in self.pages for e in t.errors if "WebSocket connection" not in str(e)]
        for t in self.pages:
            t.close()
        super().tearDown()
        for k, v in self._saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
        self.forget_module()
        shutil.rmtree(self._addons, ignore_errors=True)
        self.assertEqual(errors, [])

    @staticmethod
    def forget_module():
        for k in [k for k in sys.modules if k.split(".")[0] == "hexplore_online"]:
            del sys.modules[k]

    def restart(self, path=None):
        """Quit Hexplore and start it again, as after installing, or on a saved map."""
        from hexmap.door import Engine
        from hexmap.server import Door
        self.page.close()
        self.page = None
        self.door.stop()
        self.engine.stop()
        self.forget_module()
        self.engine = Engine(path=path).start()
        self.door = Door(self.engine).start()
        self.open_screen()

    # ------------------------------------------------------------ doing things
    def menu(self, *path):
        self.page.eval(f"(hexplore.frame.menubar.invoke({json.dumps(list(path))}), true)")

    def dialog(self, button, page=None):
        p = page or self.page
        p.wait("!!document.querySelector('.hx-dialog')")
        text = p.eval("document.querySelector('.hx-dialog').textContent")
        p.eval("[...document.querySelectorAll('.hx-dialog button')].find(b => b.textContent === "
               f"{json.dumps(button)}).click()")
        return text

    def at(self, page, h):
        return page.eval("(() => { const r = hexplore.map.el.getBoundingClientRect();"
                         f" const [x, y] = hexplore.map.centerOf({h[0]}, {h[1]});"
                         " return [r.left + x, r.top + y]; })()")

    def mouse(self, page, kind, x, y, buttons=0, mods=0):
        page.send("Input.dispatchMouseEvent", {
            "type": kind, "x": x, "y": y, "modifiers": mods, "buttons": buttons,
            "button": "none" if kind == "mouseMoved" else "left", "clickCount": 1})

    def click_hex(self, page, h, mods=0):
        x, y = self.at(page, h)
        self.mouse(page, "mouseMoved", x, y, mods=mods)
        self.mouse(page, "mousePressed", x, y, 1, mods)
        self.mouse(page, "mouseReleased", x, y, 0, mods)

    def drag_hex(self, page, a, b):
        (x0, y0), (x1, y1) = self.at(page, a), self.at(page, b)
        self.mouse(page, "mouseMoved", x0, y0)
        self.mouse(page, "mousePressed", x0, y0, 1)
        for i in range(1, 9):
            self.mouse(page, "mouseMoved", x0 + (x1 - x0) * i / 8, y0 + (y1 - y0) * i / 8, 1)
        self.mouse(page, "mouseReleased", x1, y1)

    def place(self, page, name):
        return page.eval(f"(() => {{ const t = hexplore.tokens.list.find(x => x.name === {json.dumps(name)});"
                         " return t ? [t.q, t.r] : null; })()")

    def wait_at(self, page, name, h):
        page.wait(f"(() => {{ const t = hexplore.tokens.list.find(x => x.name === {json.dumps(name)});"
                  f" return t && t.q === {h[0]} && t.r === {h[1]}; }})()")

    def make_token(self, name, h, owner=None):
        p = self.page
        p.eval("hexplore.frame.setTool('token'); true")
        self.click_hex(p, h)
        p.wait("!!document.querySelector('.hx-tok-dialog')")
        p.eval(f"document.querySelector('.hx-tok-name').value = {json.dumps(name)}; true")
        if owner:
            p.click_element(f".hx-tok-dialog [data-owner='{owner}']")
        p.eval("[...document.querySelectorAll('.hx-tok-chip')][3].click(); true")
        self.shot("token-window-" + name.lower() if name == "Goblin" else None, p)
        p.click_element(".hx-tok-dialog .hx-main")
        p.wait("!document.querySelector('.hx-tok-dialog')")
        self.wait_at(p, name, h)

    def open_host(self):
        self.menu("File", "Host Game...")
        self.page.wait("!!document.querySelector('.hx-host-window')")

    def close_host(self):
        self.page.eval("[...document.querySelectorAll('.hx-host-window button')]"
                       ".find(b => b.textContent === 'Close').click(); true")
        self.page.wait("!document.querySelector('.hx-host-window')")

    def host_page(self):
        p = self.page
        self.open_host()
        p.click_element("[data-host-toggle='sameHouse']")
        p.wait("document.querySelector('[data-host-url=\"sameHouse\"]').value.startsWith('http://')")
        return p.eval("document.querySelector('[data-host-url=\"sameHouse\"]').value")

    def open_player(self, url):
        t = self.browser.new_page(url, (1100, 700))
        self.pages.append(t)
        t.wait("hexplore.joinReady && hexplore.joinReady()")
        return t

    def join(self, url, name, allow=True):
        t = self.open_player(url)
        t.click_element(f"[data-join-name='{name}']")
        if allow:
            self.allow(name)
            t.wait("hexplore.ready()")
            t.settle()
        return t

    def allow(self, name, button="allow"):
        row = (f"[...document.querySelectorAll('.hx-host-pending-row')]"
               f".find(r => r.textContent.includes({json.dumps(name)}))")
        self.page.wait(f"!!{row}")
        self.page.eval(f"{row}.querySelector('.hx-host-{button}').click(); true")

    def say(self, page, text, to="", who="play"):
        if to:
            page.wait(f"[...document.querySelector('.hx-{who}-chat-to').options].some(o => o.value === {json.dumps(to)})")
        page.eval(f"document.querySelector('.hx-{who}-chat-to').value = {json.dumps(to)};"
                  f"document.querySelector('.hx-{who}-chat-input').value = {json.dumps(text)};"
                  f"document.querySelector('.hx-{who}-chat-send').click(); true")

    def log(self, page, who="play"):
        return page.eval(f"document.querySelector('.hx-{who}-chat-log').textContent")

    def heard(self, page, text, who="play"):
        page.wait(f"document.querySelector('.hx-{who}-chat-log').textContent.includes({json.dumps(text)})")

    def theme(self, name):
        self.page.eval(f"hexplore.frame.setSetting('theme', {json.dumps(name)}); true")
        want = "light" if name == LIGHT else "dark"
        for t in [self.page] + self.pages:
            if t.eval("typeof hexplore !== 'undefined' && hexplore.ready()"):
                t.wait(f"document.documentElement.style.colorScheme === '{want}'")
                t.settle()

    def shot(self, name, page):
        """Pictures of a page in a dark and a light theme, when asked for."""
        if not self.shots or not name:
            return
        os.makedirs(self.shots, exist_ok=True)
        for theme, word in ((LIGHT, "light"), (DARK, "dark")):
            self.theme(theme)
            if name == "player-join":    # it takes the DM's colors when it asks again
                page.eval("[...document.querySelectorAll('.hx-join-card button')]"
                          ".find(b => b.textContent === 'Refresh').click(); true")
                page.wait(f"document.documentElement.style.colorScheme === '{word}'")
            page.settle()
            with open(os.path.join(self.shots, f"{name}-{word}.png"), "wb") as f:
                f.write(page.screenshot(whole=True))

    # ------------------------------------------------------------ the map
    def draw_map(self, e):
        from hexmap.paths import THROUGH
        d = e.doc
        greens = ("#7fb069", "#9cc35b", "#4f7fb8", "#c9b27d")
        for i, h in enumerate(sorted(d.view_order)):
            d.set_paint(h, greens[(h[0] * 3 + h[1] * 5 + i // 7) % 4])
        d.set_name([(4, 2)], "Haven")
        d.set_notes([(4, 2)], "DM's notes")
        d.place_icon([(4, 2)], d.palette_icon("p_star"))
        d.place_icon([(6, 3)], d.palette_icon("p_star"))
        d.set_icon_hidden((6, 3), d.cells[(6, 3)].icons[0].id, True)
        d.draw_path(THROUGH, [(3, 2), (4, 2), (5, 2), (6, 2)], "ps_road", name="Kings Road")
        self.caves = d.add_level("Caves", len(d.levels))
        d.show_level(SURFACE)
        d.set_player_level(self.caves, True)

    def test_an_evening(self):
        p = self.page
        # ---- Install from the file, say yes, and restart.
        self.assertFalse(addons.is_installed())
        self.menu("Help", "Install Online Play...")
        self.assertIn("KB", self.dialog("OK"))
        p.wait("(document.querySelector('.hx-dialog') || {textContent: ''}).textContent.includes('Restart')")
        self.dialog("OK")
        self.assertTrue(addons.is_installed())
        path = os.path.join(self.tmp, "Night.hexmap")
        self.on_engine(lambda e: (self.draw_map(e), storage.write_map(path, e.doc)))
        self.restart(path)
        p = self.page
        self.assertTrue(p.eval("hexplore.onlineInstalled"))
        host = self.engine.online_host
        host.autosave_delay = 0.2

        # ---- Players' View: two names on the list.
        self.menu("Edit", "Players' View...")
        p.wait("!!document.querySelector('.hx-pv-window')")
        for name in ("Ana", "Ben"):
            self.on_engine(lambda e, n=name: e.doc.add_player(n))
        p.wait("document.querySelectorAll('.hx-pv-row').length >= 2")
        self.shot("players-view", p)
        p.key("Escape")
        p.wait("!document.querySelector('.hx-pv-window')")

        # ---- Host: opening the window opens nothing; Same house does.
        self.open_host()
        p.settle()
        self.assertFalse(host.hosting)
        self.shot("host-game-closed", p)
        url = self.host_page()
        self.assertTrue(host.hosting)

        # ---- Two ask; one is let in, the other told no first and then let in.
        ana = self.join(url, "Ana")
        ben = self.join(url, "Ben", allow=False)
        ben.wait("document.querySelector('.hx-join-card').textContent.includes('Waiting')")
        self.allow("Ben", "deny")
        ben.wait("document.querySelector('.hx-join-status').textContent.includes('declined')")
        self.shot("player-join", ben)
        ben.click_element("[data-join-name='Ben']")
        self.allow("Ben")
        ben.wait("hexplore.ready()")
        ben.settle()
        self.assertEqual(ana.eval("[...document.querySelectorAll('.hx-play-here-name')].map(e => e.textContent)"),
                         ["DM", "Ana", "Ben"])

        # ---- The DM makes tokens; each player moves their own and not the other's.
        self.close_host()
        self.make_token("Rook", (2, 3), "Ana")
        self.make_token("Finch", (3, 4), "Ben")
        self.make_token("Goblin", (7, 2))
        self.on_engine(lambda e: e.doc.set_player_hover("name", True))
        for t in (ana, ben):
            self.wait_at(t, "Goblin", (7, 2))
            t.settle()
        self.drag_hex(ana, (2, 3), (3, 3))
        for t in (p, ana, ben):
            self.wait_at(t, "Rook", (3, 3))
        self.drag_hex(ben, (3, 4), (4, 4))
        for t in (p, ana, ben):
            self.wait_at(t, "Finch", (4, 4))
        self.drag_hex(ben, (3, 3), (5, 3))
        ben.wait("document.querySelector('.hx-play-toast').textContent.includes('only move tokens you own')")
        # Past the page too: the engine says no.
        tid = self.on_engine(lambda e: next(t.id for t in e.doc.player_layer.tokens if t.name == "Rook"))
        r = ben.eval(f"hexplore.link.request('token.move', {{id: {json.dumps(tid)}, h: [5, 3]}})")
        self.assertFalse(r["ok"])
        self.assertEqual(self.place(p, "Rook"), [3, 3])
        # Off the map: refused, and it slides back to where it was.
        far = self.on_engine(lambda e: max(e.doc.view_order))
        ana.eval(f"hexplore.map.has({far[0]}, {far[1]})")
        self.drag_hex(ana, (3, 3), (far[0] + 1, far[1]))
        ana.wait("hexplore.refusedCount() === 1")
        self.wait_at(ana, "Rook", (3, 3))

        # ---- What a player sees of the map: not the hidden icon, nor the notes.
        self.mouse(ana, "mouseMoved", *self.at(ana, (4, 2)))
        ana.wait("(document.querySelector('.hx-hover-float') || {textContent: ''}).textContent.includes('Haven')")
        self.assertNotIn("DM's notes", ana.eval("document.body.textContent"))
        self.assertFalse(ana.eval("'i' in (hexplore.map.looks.get('6,3') || {})"))
        self.assertTrue(p.eval("'i' in (hexplore.map.looks.get('6,3') || {})"))

        # ---- A character of Ana's own, from a photo with camera data in it.
        ana.click_element("[data-action='add-character']")
        ana.wait("!!document.querySelector('.hx-char-dialog')")
        ana.eval("""(async () => {
          const c = document.createElement('canvas'); c.width = 500; c.height = 400;
          const g = c.getContext('2d'); g.fillStyle = '#2d5a88'; g.fillRect(0, 0, 500, 400);
          g.fillStyle = '#ffd54f'; g.beginPath(); g.arc(250, 200, 130, 0, 7); g.fill();
          const blob = await new Promise(r => c.toBlob(r, 'image/jpeg'));
          const dt = new DataTransfer(); dt.items.add(new File([blob], 'moss.jpg', {type: 'image/jpeg'}));
          const inp = document.querySelector('.hx-char-file');
          inp.files = dt.files; inp.dispatchEvent(new Event('change'));
          document.querySelector('.hx-char-name').value = 'Moss';
        })()""")
        ana.settle()
        self.shot("player-character", ana)
        ana.click_element(".hx-char-dialog .hx-main")
        ana.wait("!document.querySelector('.hx-char-dialog')")
        p.wait("hexplore.frame.statusLeftEl.textContent.includes('Ana made a character')")
        self.open_host()
        p.wait("!!document.querySelector('.hx-host-char-row')")
        self.assertIsNone(self.place(ben, "Moss"))
        self.shot("host-game", p)
        p.click_element(".hx-host-char-approve")
        for t in (p, ana, ben):
            t.wait("hexplore.tokens.list.some(t => t.name === 'Moss')")
        ben.settle()

        # ---- Chat and whispers.
        self.say(ana, "<b>Hello</b> all")
        for t, who in ((ana, "play"), (ben, "play"), (p, "host")):
            self.heard(t, "<b>Hello</b> all", who)
        self.say(ana, "steal it", "Ben")
        self.heard(ben, "steal it")
        self.say(ben, "I check for traps", "DM")
        self.heard(p, "I check for traps", "host")
        self.say(p, "You find one", "Ben", "host")
        self.heard(ben, "You find one")
        self.assertNotIn("traps", self.log(ana))
        self.assertNotIn("You find one", self.log(ana))
        self.assertNotIn("steal it", self.log(p, "host"))

        # ---- Ping, and the DM brings everyone's view.
        self.click_hex(ana, (5, 3), mods=8)
        for t, n in ((ben, "hexplore.activePings()"), (p, "window._hxHostPings()")):
            t.wait(f"{n} > 0")
        ben.click_element(f"[data-level-id='{self.caves}']")
        ben.wait(f"hexplore.map.sheet[0] === {json.dumps(self.caves)}")
        p.click_element("[data-action='look-here']")
        ben.wait(f"hexplore.map.sheet[0] === {json.dumps(SURFACE)}")
        ben.settle()
        self.shot("player-screen", ana)

        # ---- Hold: what the DM does waits; moves don't; Release sends it.
        self.close_host()
        p.click_element(".hx-hold-button")
        p.wait("hexplore.frame.holdOn")
        self.on_engine(lambda e: (e.doc.set_paint((5, 4), "#aa2222"),
                                  e.doc.place_token("Ambush", e.doc.palette_icon("p_star"), (6, 4))))
        self.drag_hex(ana, (3, 3), (4, 3))
        for t in (p, ana, ben):
            self.wait_at(t, "Rook", (4, 3))
        p.wait("hexplore.frame.holdHeld")
        for t in (ana, ben):
            self.assertIsNone(self.place(t, "Ambush"))
            self.assertNotIn("#aa2222", t.eval("JSON.stringify(hexplore.map.looks.get('5,4') || {})"))
        self.shot("hold", p)
        p.click_element(".hx-hold-release")
        for t in (ana, ben):
            t.wait("JSON.stringify(hexplore.map.looks.get('5,4') || {}).includes('#aa2222')")
            self.wait_at(t, "Ambush", (6, 4))
        p.click_element(".hx-hold-button")
        p.wait("!hexplore.frame.holdOn")

        # ---- Undo: the DM's own steps only.
        p.eval("hexplore.commands.run('edit.undo'); true")
        for t in (p, ana, ben):
            t.wait("!hexplore.tokens.list.some(t => t.name === 'Ambush')")
        p.eval("hexplore.commands.run('edit.undo'); true")
        ana.wait("!JSON.stringify(hexplore.map.looks.get('5,4') || {}).includes('#aa2222')")
        self.assertEqual(self.place(p, "Rook"), [4, 3])

        # ---- Ben's connection drops: he is back by himself, whisper and all, no Allow.
        self.on_engine(lambda e: [c.close() for s in host.sessions.values()
                                  if s["name"] == "Ben" for c in list(s["conns"])])
        n = ben.eval("hexplore.snapshotsTaken()")
        ben.wait(f"hexplore.snapshotsTaken() > {n}")
        ben.wait("hexplore.joinPhase() === 'playing'")
        self.assertIn("steal it", self.log(ben))
        self.assertEqual(host.state()["pending"], [])
        ben.send("Page.reload")      # and by loading the page again
        ben.wait("window.hexplore && hexplore.ready && hexplore.ready()")
        self.assertIn("steal it", self.log(ben))
        self.assertEqual(ben.eval("hexplore.me()"), "Ben")

        # ---- The DM removes Ben: out at once, and his page can't come back by itself.
        self.open_host()
        p.wait("!!document.querySelector('[data-player-name=\"Ben\"]')")
        p.click_element("[data-player-name='Ben'] .hx-host-remove")
        ben.wait("document.querySelector('.hx-join-card').textContent.includes('removed')")
        self.drag_hex(ana, (4, 3), (5, 3))
        self.wait_at(p, "Rook", (5, 3))
        self.assertEqual(self.on_engine(lambda e: [s.person.name for s in e.screens.values()
                                                   if s.from_players_door]), ["Ana"])

        # ---- It saved itself all along; stop hosting.
        p.wait("!hexplore.frame.menubar || true")
        self.wait_saved(path, lambda d: any(t.name == "Rook" and t.h == (5, 3)
                                            for t in d.player_layer.tokens))
        p.click_element(".hx-host-stop")
        ana.wait("(document.querySelector('.hx-dialog') || {textContent: ''}).textContent.includes('stopped hosting')")
        p.wait("document.querySelector('.hx-host-stop').disabled")
        self.assertFalse(host.hosting)
        self.assertEqual(p.eval("document.querySelector('[data-host-toggle=\"sameHouse\"]').getAttribute('aria-checked')"),
                         "false")
        self.on_engine(lambda e: e.save())

        # ---- Next time: tokens, chat and character are back; the players' whisper isn't.
        with open(path, "rb") as f:
            raw = f.read()
        self.assertNotIn(b"steal it", raw)
        self.restart(path)
        p = self.page
        names = p.eval("hexplore.tokens.list.map(t => t.name).sort()")
        self.assertEqual(names, ["Finch", "Goblin", "Moss", "Rook"])
        self.assertEqual(self.place(p, "Rook"), [5, 3])
        url = self.host_page()
        for word in ("Hello", "I check for traps", "You find one"):
            self.heard(p, word, "host")
        ana2 = self.join(url, "Ana")
        ana2.wait("hexplore.tokens.list.some(t => t.name === 'Moss')")
        self.assertIn("Hello", self.log(ana2))
        for word in ("steal it", "traps", "You find one"):
            self.assertNotIn(word, self.log(ana2))
        self.say(ana2, "back again")
        self.heard(p, "back again", "host")

        # ---- Export with and without tokens.
        from hexmap import door_export

        class SaveWindow:
            """Stands in for the system's Save window."""
            def ask_export_path(_self, *_args):
                return os.path.join(self.tmp, "map.png")
        self.on_engine(lambda e: setattr(e, "native", SaveWindow()))
        for tokens in (False, True):
            r = p.eval("hexplore.link.request('export.start', {choices: "
                       f"{json.dumps(dict(door_export.DEFAULTS, tokens=tokens))}}})")
            self.assertTrue(r["ok"], r)
            self.assertEqual(len(r["value"]["scene"]["tokens"]), 4 if tokens else 0)

        # ---- Clear Player Layer: gone from every page and from the file.
        self.menu("File", "Clear Player Layer...")
        self.dialog("Yes")
        for t, who in ((p, "host"), (ana2, "play")):
            t.wait("hexplore.tokens.list.length === 0")
            t.wait(f"!document.querySelector('.hx-{who}-chat-log').textContent.includes('Hello')")
        self.on_engine(lambda e: e.save())
        data, _ = storage.read_map(path)
        self.assertTrue(data.player_layer.is_empty())
        self.assertEqual(self.on_engine(lambda e: e.doc.cells[(4, 2)].name), "Haven")

        # ---- Remove Online Play: nothing of it is left after a restart.
        p.click_element(".hx-host-stop")
        p.wait("document.querySelector('.hx-host-stop').disabled")
        self.menu("Help", "Remove Online Play...")
        self.dialog("Yes")
        p.wait("(document.querySelector('.hx-dialog') || {textContent: ''}).textContent.includes('was removed')")
        self.dialog("OK")
        self.assertFalse(addons.is_installed())
        self.assertFalse(os.path.exists(addons.online_dir()))
        self.restart(path)
        self.assertFalse(self.page.eval(
            "JSON.stringify(hexplore.frame.menubar.read(['File'])).includes('Host Game')"))
        self.assertNotIn("hexplore_online", sys.modules)

    def wait_saved(self, path, ok):
        import time
        end = time.monotonic() + 8
        while time.monotonic() < end:
            data, _ = storage.read_map(path)
            if ok(data):
                return data
            time.sleep(0.1)
        self.fail("it never saved itself")

    def test_the_player_view_window(self):
        """View > Player View, the second monitor: what players see, with no online module."""
        self.on_engine(self.draw_map)
        self.on_engine(lambda e: e.doc.place_token("Rook", e.doc.palette_icon("p_star"), (3, 3)))
        t = self.browser.new_page(self.door.url.split("?")[0].rstrip("/") + "/player.html",
                                  (1100, 700))
        self.pages.append(t)
        t.wait("window.hexplore && hexplore.ready && hexplore.ready()")
        t.settle()
        self.assertFalse(t.eval("'i' in (hexplore.map.looks.get('6,3') || {})"))
        self.assertTrue(t.eval("'i' in (hexplore.map.looks.get('4,2') || {})"))
        self.shot("player-view-window", t)


if __name__ == "__main__":
    unittest.main()
