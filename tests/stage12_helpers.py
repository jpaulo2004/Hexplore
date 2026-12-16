"""Helpers for the Stage 12 engine tests: an engine with its own user_data, and a small
screen that talks to it over a real WebSocket, without a browser (12.01)."""

import json
import os
import queue
import shutil
import tempfile
import threading
import time
import urllib.error
import urllib.request

import helpers  # noqa: F401  (puts the app on the path)

from hexmap import websocket
from hexmap.door import Engine
from hexmap.server import Door


class EngineCase:
    """Mix-in: setUp starts an engine and its door on a fresh user_data; tearDown stops
    them. `self.engine`, `self.door`, `self.doc`."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hexplore12-")
        self._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(self.tmp, "user_data")
        self.engine = Engine(path=getattr(self, "map_path", None)).start()
        self.door = Door(self.engine).start()
        self.doc = self.engine.doc
        self.clients = []

    def tearDown(self):
        for c in self.clients:
            c.close()
        self.door.stop()
        self.engine.stop()
        if self._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = self._env
        shutil.rmtree(self.tmp, ignore_errors=True)

    def screen(self, hello=True, **kw):
        c = ScreenClient(self.door, **kw)
        self.clients.append(c)
        if hello:
            c.hello()
        return c

    def on_engine(self, fn):
        return self.engine.call(fn)

    def get(self, path, headers=None):
        """(status, body) of a GET to the door (path after http://127.0.0.1:port)."""
        req = urllib.request.Request(f"http://127.0.0.1:{self.door.port}{path}",
                                     headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(), dict(e.headers)


class ScreenClient:
    """A screen without a browser: hello, requests, and the messages that come back."""

    def __init__(self, door, origin=None, path=None):
        self.door = door
        url = door.ws_url if path is None else f"ws://127.0.0.1:{door.port}{path}"
        self.conn = websocket.connect(url, origin=origin or next(iter(sorted(door.origins))))
        self.inbox = queue.Queue()
        self.screen = None
        self.n = None
        self.numbered = []    # every numbered message, in the order received
        self.replies = {}
        self.next_id = 1
        self.dropped = set()  # numbers to pretend were lost
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self):
        try:
            while True:
                self.inbox.put(json.loads(self.conn.receive()))
        except websocket.Closed:
            self.inbox.put(None)

    def close(self):
        self.conn.close()

    def send(self, msg):
        self.conn.send(json.dumps(msg))

    def pump(self, until=None, timeout=10.0):
        """Take messages in until `until(msg)` is true for one (returned), or the
        inbox stays empty for a moment when `until` is None."""
        end = time.monotonic() + timeout
        while True:
            left = end - time.monotonic()
            if left <= 0:
                if until is None:
                    return None
                raise AssertionError("no such message came")
            try:
                msg = self.inbox.get(timeout=min(left, 0.3 if until is None else left))
            except queue.Empty:
                if until is None:
                    return None
                continue
            if msg is None:
                raise AssertionError("the connection closed")
            self._take(msg)
            if until is not None and until(msg):
                return msg

    def _take(self, msg):
        t = msg.get("t")
        if t == "welcome":
            self.screen = msg["screen"]
        elif t == "reply":
            self.replies[msg["id"]] = msg
        elif "n" in msg:
            if msg["n"] in self.dropped:
                self.dropped.discard(msg["n"])
                return
            self.numbered.append(msg)
            self.n = msg["n"]

    def hello(self, screen=None, after=None):
        self.send({"t": "hello", "screen": screen, "after": after})
        return self.pump(lambda m: m.get("t") == "snapshot" or (
            screen is not None and m.get("t") == "welcome" and after is not None))

    def request(self, op, args=None, wait=True):
        rid = self.next_id
        self.next_id += 1
        self.send({"t": "req", "id": rid, "op": op, "args": args or {}})
        if not wait:
            return rid
        return self.pump(lambda m: m.get("t") == "reply" and m["id"] == rid)

    def since(self, n):
        return [m for m in self.numbered if m["n"] > n]

    def look(self, h):
        """The latest look this screen was sent for hex h (None: the default)."""
        key = f"{h[0]},{h[1]}"
        for m in reversed(self.numbered):
            got = m.get("looks", {})
            if key in got:
                return got[key]
            if m["t"] == "snapshot":
                return None
        return None


def build_everything(d):
    """Put on `d` (a new Document) a bit of everything Stage 11 can make, for the both-
    ways tests (12.11): paint, Air and Void, tags (library and the map's own), names,
    notes, fields and a local field, an attachment, icons, auto-tag rules, routes both
    ways, portals on a Level and across Levels, a second Level with its own opacity, a
    Scale below with paint in small hexes, a larger Scale, an image layer with a crop."""
    from helpers import tiny_png
    from hexmap.images import image_name
    from hexmap.model import SCOPE_MAP, FieldDef, GridSpec
    from hexmap.paths import BETWEEN, THROUGH, hex_corners
    from hexmap.photos import AIR, VOID
    from hexmap.rules import Condition, Group, Rule
    from hexmap.sheets import sheet_key
    d.new_map(GridSpec("Rectangle", True, 12, 9))
    hs = list(d.view_order)
    for i, h in enumerate(hs[:60]):
        d.set_paint(h, ("#9cc35b", "#4f7fb8", "#c9b27d")[i % 3])
    d.set_paint(hs[61], AIR)
    d.set_paint(hs[62], VOID)
    d.assign_tag(hs[:10], "t_deep_ocean")
    d.assign_tag([hs[20]], "t_city")
    d.set_name([hs[20]], "Ironhold (Château du Nord)")
    d.set_notes([hs[20]], "Line one\nLine two")
    d.set_field([hs[20]], "f_population", 1200)
    d.set_attachment([hs[20]], "https://example.com/ironhold")
    mine = d.create_tag("ruins", None, SCOPE_MAP, "#aa66cc", [FieldDef("f_age", "age", "number")])
    d.assign_tag([hs[30]], mine)
    d.add_local_field([hs[30]], FieldDef("f_loot", "loot", "choice", ["gold", "none"]))
    d.set_field([hs[30]], "f_loot", "gold")
    d.place_icon([hs[40], hs[41]], d.palette_icon("p_star"))
    d.set_rules([Rule(name="Wet", when=Group("and", [Condition("tag", "t_ocean")]), add=mine)])
    d.draw_path(THROUGH, hs[2:7], "ps_river")
    d.draw_path(BETWEEN, hex_corners(hs[24])[:4], "ps_road")
    surface = (d.sheet.level, 0)
    d.add_link((surface, hs[10]), (surface, hs[50]), marker=("star", "#ff00ff"))
    caves = d.add_level("Caves", len(d.levels))
    for h in hs[:20]:
        d.set_paint(h, "#553322")
    d.add_link(((caves, 0), hs[5]), (surface, hs[25]), one_way=True)
    d.show_level(surface[0])
    d.set_level_view(caves, shown=True, opacity=40)
    data = tiny_png(4, 4)
    iid = d.add_image("Reference", image_name(data, ".png"), data, (4, 4), (2.0, 2.0, 3.0, 3.0, 0.0))
    d.set_image_crop(iid, (0.0, 0.0, 0.5, 0.0))
    local = d.add_scale("Local")
    d.show_sheet(sheet_key(surface[0], local, hs[20]))
    for h in list(d.view_order)[:5]:
        d.set_paint(h, "#e57373")
    d.show_sheet(sheet_key(surface[0], 0, None))
    d.add_larger_scale("Region")
    return hs


def inventory_map(d):
    """The map of the old screen's words and pictures (14.00, `dev-tools/legacy_inventory.py`)
    and of the word tests (`as_today`): `build_everything`'s, with a third Level, so the
    Levels and Scales bar has a Level in the middle. Returns build_everything's hexes."""
    hs = build_everything(d)
    key = d.sheet.key
    d.add_level("Deep caves", len(d.levels))
    d.show_sheet(key)   # back to the sheet it was on (adding a Level shows it)
    return hs


INVENTORY = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "docs", "planning", "legacy-inventory")

# The texts an element of the new screen shows, in screen order (as the inventory tool
# orders the old screen's: rows, top to bottom, then left to right in each row), each
# control's tooltip (`frame.tips`) right after it. Hidden elements are left out.
_WORDS_JS = r"""((root) => {
  const tips = hexplore.frame.tips;
  const norm = (t) => String(t || "").replace(/\s+/g, " ").trim();
  const shown = (el) => {
    if (el.closest("[hidden]")) return false;
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden") return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  const items = [];
  // A control (a button, a check box with its label) with a tooltip and none inside it
  // reads as one text and then its tooltip, as a Tk widget does; elsewhere an element's
  // own text comes first and its tooltip after it, and its children are read on their own.
  const control = (el) => el.tagName === "BUTTON" || ["button", "checkbox", "radio"].includes(el.getAttribute("role"));
  const leaf = (el) => control(el) && el.hxTip !== undefined
    && ![...el.querySelectorAll("*")].some((c) => c.hxTip !== undefined);
  // A list (data-words="list": the tag tree, as Tk's Treeview) is one item, its rows'
  // words in their order, scrolled into view or not.
  const block = (el) => {
    const saved = items.length;
    for (const c of el.children) walk(c);
    const inner = items.splice(saved).sort((a, b) => a.y0 - b.y0 || a.x - b.x || a.i - b.i);
    const r = el.getBoundingClientRect();
    const out = inner.flatMap((it) => it.out);
    if (out.length) items.push({ y0: r.top, y1: r.top + 1, x: r.left, i: items.length, out });
  };
  const walk = (el) => {
    if (!shown(el)) return;
    if (el.dataset && el.dataset.words === "list") { block(el); return; }
    const out = [];
    let own = "";
    const whole = leaf(el) && !["INPUT", "SELECT", "TEXTAREA"].includes(el.tagName);
    if (whole) own = el.textContent;
    else for (const n of el.childNodes) if (n.nodeType === 3) own += n.textContent;
    if (el.tagName === "INPUT" && !["checkbox", "radio", "range"].includes(el.type))
      own = el.value;   // a slider shows no text
    else if (el.tagName === "TEXTAREA") own = el.value;
    else if (el.tagName === "SELECT") own = el.selectedOptions[0] ? el.selectedOptions[0].text : "";
    if (norm(own)) out.push(norm(own));
    if (el.hxTip !== undefined) { const t = norm(tips.textOf(el)); if (t) out.push(t); }
    const r = el.getBoundingClientRect();
    if (out.length) items.push({ y0: r.top, y1: r.bottom, x: r.left, i: items.length, out });
    if (el.tagName !== "SELECT" && !whole) for (const c of el.children) walk(c);
  };
  walk(root);
  items.sort((a, b) => a.y0 - b.y0 || a.x - b.x || a.i - b.i);
  const rows = [];
  for (const it of items) {
    const mid = (it.y0 + it.y1) / 2;
    const row = rows[rows.length - 1];
    if (row && row.y0 <= mid && mid <= row.y1) { row.items.push(it); row.y1 = Math.max(row.y1, it.y0 + 1); }
    else rows.push({ y0: it.y0, y1: it.y1, items: [it] });
  }
  const words = [];
  for (const row of rows) {
    row.items.sort((a, b) => a.x - b.x || a.i - b.i);
    for (const it of row.items) words.push(...it.out);
  }
  return words;
})"""


def old_words(piece):
    """The old screen's texts for `piece`, from the inventory (tooltips included)."""
    with open(os.path.join(INVENTORY, piece + ".json"), encoding="utf-8") as f:
        data = json.load(f)
    return [" ".join(w["text"].split()) for w in data["words"]]


def new_words(page, root):
    """The texts the new screen's element `root` (a CSS selector) shows, in screen order."""
    return page.eval(f"{_WORDS_JS}(document.querySelector({json.dumps(root)}))")


def as_today(page, piece, root, differs=None):
    """The word test (14.00): the new screen's element `root` (a CSS selector) shows every
    text of the old screen's `piece` (docs/planning/legacy-inventory/<piece>.json), in
    the same order, tooltips included, and no text of its own beyond them. Texts from
    the map must match the test map's (`inventory_map`), so the page shows that map.
    `differs` maps each text left out, changed, added or moved on purpose to its reason
    (a line of the brief): those are taken out of both lists before comparing. Returns
    (old, new) as compared; raises AssertionError with both lists when they differ."""
    differs = differs or {}
    skip = {" ".join(k.split()) for k in differs}
    old = [w for w in old_words(piece) if w not in skip]
    new = [w for w in new_words(page, root) if w not in skip]
    if old != new:
        import difflib
        diff = "\n".join(difflib.unified_diff(old, new, "old screen", "new screen",
                                              lineterm="", n=2))
        raise AssertionError(f"{piece}: the new screen's words differ from today's:\n{diff}")
    return old, new
