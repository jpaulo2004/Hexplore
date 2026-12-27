"""The engine's door (12.01): what stands between the Document and the screens. No
tkinter here.

- **One at a time.** Every request (paint these hexes, undo, open a map, change a
  setting) is a job on one queue, run in the order it arrived by one thread, the only
  one that touches the Document. That order settles any clash. The server's threads
  only read and write sockets.
- **Screens and people.** Every screen belongs to a person (in Stage 12 only the DM)
  and has a view of its own: its Level and Scale (the sheet), pan, zoom and selection,
  kept here. The Document still has one sheet on screen (`doc.sheet`, which the old
  screen uses): before a screen's request runs, the engine puts that screen's sheet on
  it, so every edit happens where that screen looks.
- **Who.** Every Edit records the person who made it (`Edit.who`, `Document.actor`).
- **Joining.** A screen that says hello gets a snapshot of what its person may see for
  its view (`visibility.Sight`, the one place that decides), then numbered changes as
  they happen, built from the Document's change notices (`Document.listeners`) as "these
  hexes look like this now". A screen that finds a gap in the numbers asks to catch up
  and gets the missed messages, or a fresh snapshot when they are gone.
- **Reconnecting.** A screen that lost its connection says hello again with its id and
  its last number, and carries on from there.

Messages are JSON. From a screen: {"t": "hello", "screen", "after"}, {"t": "req", "id",
"op", "args"} and {"t": "catchup", "after"}. To a screen: {"t": "welcome"}, numbered
{"t": "snapshot", "n"} and {"t": "change", "n"}, and {"t": "reply", "id", "ok"} after the
changes a request caused.
"""

import collections
import itertools
import json
import math
import queue
import sys
import threading
import time
import traceback
import uuid

from .history import by_player
from .hexmath import hex_line, hex_neighbors
from .looks import (DEFAULT_LOOK, GHOST_ALPHA, Colors, Fills, IconTable, LookBuilder, hex_key,
                    key_parts, parse_hex, photo_dict)
from .model import EDIT_PAINT, EDIT_TOKENS, EditBlocked, Selection
from .modes import PAINT, allows, blocked_message
from .photos import AIR, VOID
from .shadows import LIGHTS as _SHADING_LIGHTS
from .sheets import sheet_key
from .visibility import THE_DM, THE_PLAYERS, allowed_pictures, sight_for
from . import (door_details, door_editor, door_export, door_find, door_help, door_icon_palettes,
               door_icons, door_images, door_layers, door_modes, door_naming, door_palettes,
               door_pillow, door_playerview, door_route_palettes, door_rules, door_shading,
               door_shortcuts, door_tags, door_themes, door_tokens, door_tools)

LOG_KEEP = 2000            # numbered messages kept per screen for catching up
CLOSE_WAIT = 0.8           # seconds after a page's goodbye before its window counts as closed
LOST_WAIT = 4.0            # the same for a connection lost without a goodbye
SCREEN_KEEP = 15 * 60.0    # seconds a disconnected screen is kept for reconnecting
QUIT_WAIT = 2.0            # File > Quit: the engine stops this long after, at the latest

# Requests a player screen may run (everything else is DM-only).
PLAYER_OPS = frozenset({
    "ping", "view", "routes", "hover",
    "level.step", "level.show", "scale.dive", "scale.up", "scale.show", "portal.go",
    "token.move",
})
# Those that change the map. The rest only read it (each on its own screen's sheet), so
# they never touch the DM's open stroke or the sheet the DM works on.
PLAYER_EDIT_OPS = frozenset({"token.move"})
# Screens kept for one remote player once their connections are gone (their open tabs
# don't count): a page that comes and goes can't pile them up.
KEPT_PLAYER_SCREENS = 2


# The settings the screens read (shared with the old screen through settings.json), and
# those a screen may change (a request "setting"). The steps add theirs.
SHADING_SETTINGS = ("elevation_shading", "shadow_light", "shadow_width", "tree_shadows",
                    "tree_shading", "tree_light", "tree_width")
# The frame's (12.10): the left panel's width (shared with the old screen) and whether
# it is folded (the new screen's own: its left panel holds other things), the floating
# panels' places, the stashed panels and the left panel's sections' order (shared).
FRAME_SETTINGS = ("left_width", "screen_left_collapsed", "floating", "stashed", "section_order",
                  "folded_descriptions", "right_width", "right_collapsed",
                  "details_sections", "details_split", "details_more",
                  # The modes (14.09, 14.10), shared with the old screen: Annotate's Hex
                  # details shown or not, and Annotate's toolbar's place, fold and width.
                  "annotate_details", "annotate_toolbar",
                  # The pop-outs' kinds and separate windows' places (14.11, the old
                  # screen's key: {panel key: {"kind", "geometry"}}).
                  "popouts")
# The hover window's (12.14), shared with the old screen: shown or not, where it floats,
# docked or not, its folded folds, the kinds of route its Routes fold lists, and the
# left panel's folded sections (the docked window folds as one).
HOVER_SETTINGS = ("hover_visible", "hover_position", "hover_docked", "hover_folds",
                  "hover_crossing", "hover_bordering", "hover_endpoints", "collapsed_sections")
# The preview cards' folded folds (13.07): the new screen's own.
CARD_SETTINGS = ("screen_card_folds",)
SCREEN_SETTINGS = ("gaps", "theme", "screen_window_size", "screen_window_zoomed",
                   "images_other_scales", "other_routes", "other_portals",
                   "show_around", "auto_expand", "dont_ask", "editor_plain") \
    + SHADING_SETTINGS + FRAME_SETTINGS + HOVER_SETTINGS + CARD_SETTINGS
SCREEN_SETTABLE = ("gaps", "images_other_scales", "other_routes",
                   "other_portals", "auto_expand", "theme", "editor_plain") \
    + SHADING_SETTINGS + FRAME_SETTINGS + HOVER_SETTINGS + CARD_SETTINGS
AIR_STRENGTH = 1.0 - 0.72   # a Level seen through air (marks.AIR_FADE)


class RequestError(Exception):
    """A request the engine turned down; its text is for the person."""


class Screen:
    """One open screen: its person, its view and what it has been sent."""

    def __init__(self, sid, person, doc=None):
        self.id = sid
        self.person = person
        self.sight = sight_for(person, doc)
        self.conn = None
        self.left_at = None          # when its connection went, for clean-up
        self.n = 0                   # the last number sent
        self.log = collections.deque(maxlen=LOG_KEEP)   # (n, message text)
        self.sheet = None            # (level, scale, focus) on screen
        self.pan = None              # [x, y]: where hex (0, 0)'s centre is, kept for it
        self.zoom = None             # hex radius in pixels, kept for it
        self.center = None           # [x, y]: map center in hex radii from (0, 0) (16.02)
        self.is_player_view = False  # local Player View Window (16.02)
        self.from_players_door = False  # remote player via Online Play module (16.07)
        self.sent_player_view = None
        self.sent_hold = None
        self.follow_dirty = False
        self.selection = Selection()
        self.sent_selection = None   # the selection as last sent (12.15)
        self.sent_strip = None       # the Swatch Tool's strip as last sent (12.16)
        self.sent_paint = None       # and what it paints
        self.mode = PAINT
        self.sent = {}               # hex -> the look last sent
        self.sent_map = None         # the map info last sent
        self.sent_settings = None    # the settings last sent
        self.sent_keys = None        # the shortcut table last sent (15.02)
        self.sent_theme = None       # the active theme message last sent (15.05)
        self.sent_themes = None      # the theme list last sent (15.05)
        self.icons = IconTable()     # the icons it has been sent (12.05)
        # Routes (12.07): drawn by the engine at the zoom the screen asked for, sent again
        # when they change; route_joints keeps the units it can give back.
        self.route_size = None
        self.routes_wanted = False
        self.route_cache = {}
        # Other Levels (12.08): where the working Level's air sees each one, kept hex by
        # hex; what was last sent of them; and one-shot hints for the next snapshot:
        # hexes to fit the view to, and a hex to land on (select and centre).
        self.air_reach = None
        self.sent_others = None
        self.fit_to = None
        self.land = None
        self.needs_snapshot = True
        # The Swatch Tool's paint (12.16 gives it a strip): a fill and the swatch
        # it came from, (palette id, swatch id), or None for a color of its own.
        self.fill, self.link = None, None
        self.stroke = None           # an open stroke: {"last": hex, "label", "key", "tool"}
        # The tools (Stage 13, door_tools): the icon stamped, the rows as last sent, and
        # whether a request changed what only this screen's rows show.
        self.stamp_icon = None
        self.sent_icon_strip = None
        self.sent_hints = None
        self.tools_dirty = False
        self.move = None             # a Move drag under way: {"hexes", "start"} (13.03)
        # The Route Tool (13.04): the style, its palette and the placement (None: the
        # settings' and the style's), the route being drawn, the lit route's units.
        self.path_style = self.route_palette = self.path_kind = None
        self.route_draft = None
        self.sent_route_strip = None
        self.hit_cache = None
        # Erase (13.05): its row as last sent, and an Alt gesture under way.
        self.sent_erase_row = None
        self.route_erase = None
        # The Portal Tool (13.06): its row as last sent, and the first hex clicked,
        # ((level id, scale), hex), kept while the Level changes.
        self.sent_portal_row = None
        self.link_start = None
        self.closing = False         # the page said goodbye (its window is closing)

    def permits(self, kind):
        if not self.sight.everything:
            return (not self.is_player_view) and (kind == EDIT_TOKENS)
        return allows(self.mode, kind)


class Engine:
    """Holds the open map and runs every request on its own thread (`start`).

    `files` makes the UserFiles (the Document among them) on the engine's thread;
    tests pass their own."""

    def __init__(self, files=None, path=None, native=None):
        self._make_files = files
        # The main thread's dialogs (native.Native), when a window is open; and what
        # to call to open the window again after Cancel (12.02).
        self.native = native
        self.on_reopen = None
        self.on_open_player_view = None
        self.on_window_closed = None   # instead of the dialogs, where there is no native
        self._first_path = path
        self.files = None
        self.doc = None
        self.screens = {}
        self._jobs = queue.Queue()
        self._thread = None
        self._changes = []
        self._counts = {}            # sheet key -> the status bar's counts (12.10)
        self._ready = threading.Event()
        self._stopped = threading.Event()
        self.current_path = None
        self.display_name = "Untitled"
        self.error = None
        self._edit_numbers = itertools.count(1)
        self.on_stop = []            # called (on the engine thread) when it stops
        self._window_seen = False    # a screen has connected since the start
        self.quitting = False        # File > Quit: the screen asked its questions (12.11)
        self.notices = []            # (title, text) for the first screen: the start's map
        self.notes = []              # (screen id, words) for a request's reply (12.16)
        self.last_missing = 0        # photos a save couldn't find (12.11)
        self._pending_exports = {}   # single-use token -> {path, fmt} for /export (15.15)
        self._keys = (None, None, None)  # (signature, Shortcuts, key_table)
        self._themes_sent = None     # (theme picked, the themes, its message, their list)
        self._online_installed = (None, 0.0)
        self.player_view_locked = False
        self.dm_view = None          # latest DM {sheet, pan, zoom, center} (16.02)
        self.hold = False
        self.released_doc = None
        self.held_changes = False
        self._map_held = False       # the two halves of held_changes: the map's, tokens'
        self._tokens_held = False
        self.hold_shows = set()      # tokens players see at once, Hold or not (a character
                                     # of theirs, just approved)
        self._hold_sig_base = None
        self._hold_step = None      # the DM's last step when the players last saw the map
        self._hold_dirty = False
        self.addon_ops = {}          # op -> fn registered by loaded addons (16.06)
        self.addon_player_ops = set()
        self.addon_menus = []
        self.addon_scripts = []
        self.addon_static = {}
        self.addon_hooks = {}

    # ------------------------------------------------------------ the thread
    def start(self):
        self._thread = threading.Thread(target=self._run, name="hexplore-engine", daemon=True)
        self._thread.start()
        self._ready.wait(60)
        if self.error is not None:
            raise RuntimeError(self.error)
        return self

    def stop(self, timeout=10.0):
        if self._thread is None or self._stopped.is_set():
            return
        self._jobs.put(("stop",))
        self._stopped.wait(timeout)

    @property
    def running(self):
        return self._thread is not None and not self._stopped.is_set()

    def on_thread(self):
        return threading.current_thread() is self._thread

    def _run(self):
        try:
            self._setup()
        except Exception:
            self.error = traceback.format_exc()
            self._ready.set()
            self._stopped.set()
            return
        self._ready.set()
        while True:
            job = self._jobs.get()
            if job[0] == "stop":
                break
            try:
                self._do(job)
            except Exception:   # one bad job never stops the engine
                traceback.print_exc()
            try:
                self._flush()
            except Exception:
                traceback.print_exc()
        for screen in self.screens.values():
            self._send(screen, {"t": "stopping"})
        for fn in self.on_stop:
            try:
                fn()
            except Exception:
                traceback.print_exc()
        for fn in self.addon_hooks.get("stop", ()):
            try:
                fn(self)
            except Exception:
                traceback.print_exc()
        self._stopped.set()

    def _setup(self):
        if self._make_files is None:
            from .session import UserFiles
            self.files = UserFiles()
        else:
            self.files = self._make_files()
        self.doc = self.files.doc
        self.doc.listeners.append(self._on_change)
        if self._first_path:
            # The map given at the start (`--new-screen map`, a map dropped on the
            # launcher): as the old screen, a map that can't be read leaves an empty
            # one, and the screen says why when it opens (12.11).
            from .storage import MapFileError
            try:
                notice = self.load_path(self._first_path)
                if notice:
                    self.notices.append(("Newer map", notice))
            except MapFileError as exc:
                self.notices.append(("Open failed", str(exc)))
        from . import addons
        addons.load_addons(self)
        self._online_installed = (addons.is_installed(), time.monotonic())

    def _do(self, job):
        kind = job[0]
        if kind == "call":
            _k, fn, box, done = job
            try:
                box["value"] = fn(self)
            except BaseException as exc:   # handed back to the caller
                box["error"] = exc
            done.set()
        elif kind == "open":
            pass   # a connection says hello first
        elif kind == "msg":
            self._message(job[1], job[2])
        elif kind == "gone":
            self._gone(job[1])
        elif kind == "check_window":
            self._check_window()
        elif kind == "call_soon":   # work a module put off (door_tags.later)
            job[1](self)


    def post(self, *job):
        self._jobs.put(job)

    def call(self, fn, timeout=30.0):
        """Run fn(engine) on the engine's thread and give back what it returns (or raise
        what it raised). For the server's pictures, the tests and the launcher."""
        if self.on_thread():
            return fn(self)
        box, done = {}, threading.Event()
        self._jobs.put(("call", fn, box, done))
        if not done.wait(timeout):
            raise TimeoutError("the engine didn't answer")
        if "error" in box:
            raise box["error"]
        return box.get("value")

    # ------------------------------------------------------------ connections
    def connected(self, conn):
        """A WebSocket opened (server thread). Its messages follow."""
        self.post("open", conn)

    def received(self, conn, text):
        self.post("msg", conn, text)

    def disconnected(self, conn):
        self.post("gone", conn)

    def _screen_of(self, conn):
        return next((s for s in self.screens.values() if s.conn is conn), None)

    def _message(self, conn, text):
        try:
            msg = json.loads(text)
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        t = msg.get("t")
        if t == "hello":
            self._hello(conn, msg)
            return
        screen = self._screen_of(conn)
        if screen is None:
            return
        if t == "req":
            self._request(screen, msg)
        elif t == "bye":   # the page is going away: its window is closing (12.02)
            screen.closing = True
        elif t == "catchup":
            self._catch_up(screen, msg.get("after"))

    def _hello(self, conn, msg):
        self._forget_old_screens()
        from_players = bool(getattr(conn, "players_door", False))
        sid = msg.get("screen")
        screen = self.screens.get(sid) if isinstance(sid, str) else None
        if from_players and self._screen_of(conn) is not None:
            screen = self._screen_of(conn)   # one connection is one screen, however often it says hello
        if from_players and screen is not None:
            p = getattr(conn, "player_person", None)
            if (screen.sight.everything or screen.is_player_view
                    or not screen.from_players_door
                    or (p is not None and screen.person.id != p.id)):
                screen = None
        if screen is None:
            if from_players:
                person = getattr(conn, "player_person", None) or THE_PLAYERS
                if person.role == "dm":
                    person = THE_PLAYERS
            else:
                person = THE_PLAYERS if msg.get("role") == "player" else THE_DM
            screen = Screen(uuid.uuid4().hex[:12], person, self.doc)
            screen.from_players_door = from_players
            screen.is_player_view = (False if from_players
                                     else bool(person.role == "player" and msg.get("player_view", True)))
            screen.sheet = (self.doc.sheet.key if person.role == "dm"
                            else self._default_sheet_for(screen.sight))
            if self.files is not None and person.role == "dm":   # the mode last worked in (14.09)
                screen.mode = door_modes.start_mode(self)
            if (screen.is_player_view and not self.player_view_locked
                    and self.dm_view is not None
                    and self._valid_sheet(self.dm_view["sheet"])
                    and screen.sight.sheet_allowed(self.dm_view["sheet"], self.doc)):
                screen.sheet = self.dm_view["sheet"]
                screen.pan = self.dm_view["pan"]
                screen.zoom = self.dm_view["zoom"]
                screen.center = self.dm_view["center"]
            if from_players:
                self._forget_player_screens(person)
            self.screens[screen.id] = screen
        else:
            screen.sight.doc = self.doc
            if screen.conn is not None and screen.conn is not conn:
                old = screen.conn
                screen.conn = None
                old.close()
        if not screen.sight.everything and not self._valid_sheet_for(screen):
            screen.sheet = self._default_sheet_for(screen.sight)
            screen.needs_snapshot = True
        screen.conn, screen.left_at, screen.closing = conn, None, False
        if screen.sight.everything:
            self._window_seen = True
            if self.dm_view is None:
                self.dm_view = {"sheet": screen.sheet, "pan": screen.pan,
                                "zoom": screen.zoom, "center": screen.center}
        p = screen.person
        self._send(screen, {"t": "welcome", "screen": screen.id,
                            "person": {"id": p.id, "name": p.name, "role": p.role}})
        after = msg.get("after")
        # A remote player who was away gets the map as they may see it now, never the
        # messages missed meanwhile: those may show what was hidden since.
        if screen.needs_snapshot or not isinstance(after, int) or from_players:
            self._snapshot(screen)
        else:
            self._catch_up(screen, after)

    def _gone(self, conn):
        screen = self._screen_of(conn)
        if screen is None:
            return
        screen.conn = None
        screen.left_at = time.monotonic()
        if screen.stroke is not None:   # a stroke cut off is kept as it got
            self._end_stroke(screen)
        # A page that said goodbye is closing; one that just went may be a moment's
        # hiccup and comes back. Either way, look again shortly (12.02).
        wait = CLOSE_WAIT if screen.closing else LOST_WAIT
        timer = threading.Timer(wait, lambda: self.post("check_window"))
        timer.daemon = True
        timer.start()

    def _check_window(self):
        """No DM screen came back: the window was closed (12.02). With unsaved changes
        the old screen's question is asked (in the system's own window, as the app
        window is gone): Save, Don't Save, or Cancel, which opens the window again."""
        if any(s.conn is not None and s.sight.everything for s in self.screens.values()) or not self._window_seen:
            return
        if self.quitting:   # File > Quit: the screen asked already (12.11)
            self.post("stop")
            return
        if self.native is None:
            if self.on_window_closed is not None:
                self.on_window_closed(self)
            return
        if not self.doc.dirty:
            self.post("stop")
            return
        answer = self.native.ask_save_changes(self.display_name, self.theme_colors())
        if answer == "save" and self.save():
            self.post("stop")
        elif answer == "discard":
            self.post("stop")
        elif self.on_reopen is not None:
            self.on_reopen()

    def _forget_old_screens(self):
        now = time.monotonic()
        for sid in [s.id for s in self.screens.values()
                    if s.conn is None and s.left_at is not None
                    and now - s.left_at > SCREEN_KEEP]:
            del self.screens[sid]

    def _forget_player_screens(self, person):
        """Drop all but the newest few screens a remote player left behind."""
        left = [s for s in self.screens.values()
                if s.from_players_door and s.person.id == person.id and s.conn is None]
        left.sort(key=lambda s: s.left_at or 0.0)
        for s in left[:max(0, len(left) - KEPT_PLAYER_SCREENS + 1)]:
            del self.screens[s.id]

    # ------------------------------------------------------------ sending
    def _send(self, screen, msg):
        if screen.conn is None:
            return
        try:
            screen.conn.send(json.dumps(msg, separators=(",", ":")))
        except Exception:
            screen.conn = None
            screen.left_at = time.monotonic()

    def send_change(self, screen, msg):
        """A change message of a module's own, numbered as the others."""
        self._numbered(screen, msg)

    def _numbered(self, screen, msg):
        screen.n += 1
        msg["n"] = screen.n
        text = json.dumps(msg, separators=(",", ":"))
        if msg["t"] == "snapshot":
            screen.log.clear()   # nothing before a snapshot is needed again
        screen.log.append((screen.n, text))
        if screen.conn is not None:
            try:
                screen.conn.send(text)
            except Exception:
                screen.conn = None
                screen.left_at = time.monotonic()

    def _catch_up(self, screen, after):
        """Send what came after number `after`, or a fresh snapshot when it is gone."""
        if not isinstance(after, int) or after > screen.n:
            self._snapshot(screen)
            return
        if after == screen.n:
            return
        kept = [(n, text) for n, text in screen.log if n > after]
        if not kept or kept[0][0] != after + 1:
            self._snapshot(screen)
            return
        for _n, text in kept:
            if screen.conn is None:
                return
            try:
                screen.conn.send(text)
            except Exception:
                screen.conn = None
                return

    # ------------------------------------------------------------ views
    def doc_for(self, screen):
        """Document visible to `screen`: the released snapshot during Hold for players,
        the live Document otherwise (16.05)."""
        if not screen.sight.everything and self.hold and self.released_doc is not None:
            return self.released_doc
        return self.doc

    @staticmethod
    def _hold_sig(doc):
        """Comparable snapshot signature excluding the live player_layer."""
        from . import storage
        d = storage.map_to_dict(doc)
        d.pop("player_layer", None)
        return (d, dict(doc.global_naming))

    def _dm_step(self):
        """The DM's last step on the undo list, or None."""
        return next((s for s in reversed(self.doc.history.undo_stack)
                     if not by_player(s)), None)

    def _may_be_back(self):
        """During Hold: whether the map may be as the players last saw it (steps were
        undone, or a stroke given up)."""
        h = self.doc.history
        return (any(not by_player(s) for s in h.redo_stack)
                or (self.doc._tx is None and self._dm_step() is self._hold_step))

    def hold_state(self):
        return {"on": bool(self.hold), "held": bool(self.held_changes)}

    def set_hold(self, on):
        """Turn Hold on or off (turning off releases any held changes to players)."""
        on = bool(on)
        if on == self.hold:
            return self.hold_state()
        if on:
            self.doc.commit()
            self.hold = True
            self.released_doc = self.doc.clone()
            self._hold_sig_base = self._hold_sig(self.released_doc)
            self._hold_step = self._dm_step()
            self._nothing_held()
        else:
            if self.held_changes:
                for s in self.screens.values():
                    if not s.sight.everything:
                        s.needs_snapshot = True
            self.hold = False
            self.released_doc = None
            self._hold_sig_base = None
            self._nothing_held()
        return self.hold_state()

    def _nothing_held(self):
        self.held_changes = self._map_held = self._tokens_held = False
        self._hold_dirty = False
        self.hold_shows.clear()

    def _release_token_moves(self):
        """During Hold, where the tokens players see are now; what else the DM did to them
        waits for Release: a new one, one shown again, a new name, look or owner. One taken
        off or hidden goes at once, so its moves tell nobody anything."""
        was = {t.id: t for t in self.released_doc.player_layer.tokens}
        layer = self.doc.player_layer.copy()
        shown = []
        self._tokens_held = False
        for tok in layer.tokens:
            old = was.pop(tok.id, None)
            if old is None:
                if tok.id in self.hold_shows:
                    shown.append(tok)
                elif not tok.hidden:
                    self._tokens_held = True
                continue
            seen = old.copy()
            seen.level, seen.scale, seen.h = tok.level, tok.scale, tok.h
            seen.hidden = old.hidden or tok.hidden
            shown.append(seen)
            self._tokens_held |= not tok.hidden and seen.to_dict() != tok.to_dict()
        # Tokens whose Level or Scale only vanished in held changes stay too.
        shown += [t.copy() for t in was.values()
                  if self.doc.level(t.level) is None or not self.doc.has_scale(t.scale)]
        layer.tokens = shown
        self.released_doc.player_layer = layer
        # What players may fetch depends on the tokens (allowed_pictures).
        self.released_doc._vis_cache.clear()

    def release_hold(self):
        """Send all held changes at once to every player screen while keeping Hold on."""
        if not self.hold:
            return self.hold_state()
        self.doc.commit()
        if self.held_changes:
            self.released_doc = self.doc.clone()
            self._hold_sig_base = self._hold_sig(self.released_doc)
            self._hold_step = self._dm_step()
            self._nothing_held()
            for s in self.screens.values():
                if not s.sight.everything:
                    s.needs_snapshot = True
        self._hold_dirty = False
        return self.hold_state()

    def _valid_sheet(self, key, doc=None):
        doc = doc if doc is not None else self.doc
        level, scale, focus = key_parts(key)
        if doc.level(level) is None or not doc.has_scale(scale):
            return False
        return scale <= 0 or (focus is not None and doc.hex_exists(scale - 1, focus))

    def _valid_sheet_for(self, screen):
        doc = self.doc_for(screen)
        return (self._valid_sheet(screen.sheet, doc)
                and screen.sight.sheet_allowed(screen.sheet, doc))

    def _default_sheet_for(self, sight, doc=None):
        if doc is None:
            doc = (self.released_doc if (not sight.everything and self.hold
                                         and self.released_doc is not None) else self.doc)
        if sight.everything:
            return doc.sheet.key
        pv = doc.player_view
        lid = next((x for x in pv["levels"] if doc.level(x) is not None),
                   doc.levels[0].id)
        sc = next((k for k in pv["scales"] if doc.has_scale(k)), doc.top_scale)
        if sc <= 0:
            return sheet_key(lid, sc, None)
        base_hex = doc._grid_order[0] if doc._grid_order else (0, 0)
        focus = doc.centre_hex(0, base_hex, sc - 1) if sc - 1 > 0 else base_hex
        return sheet_key(lid, sc, focus)

    def player_view_state(self):
        return {
            "open": any(s.is_player_view and s.conn is not None and not s.closing
                        for s in self.screens.values()),
            "locked": bool(self.player_view_locked),
        }

    def _follow_payload(self, screen):
        if not screen.is_player_view or self.player_view_locked or self.dm_view is None:
            return None
        dm = self.dm_view
        doc = self.doc_for(screen)
        if not self._valid_sheet(dm["sheet"], doc) or not screen.sight.sheet_allowed(dm["sheet"], doc):
            return None
        return {"sheet": list(dm["sheet"]), "pan": dm["pan"], "zoom": dm["zoom"],
                "center": dm["center"]}

    def _enter(self, screen, op=None):
        """Get the Document ready for a request from `screen`: its sheet on screen, its
        mode's permissions, its person as the actor. Another screen's open stroke ends
        here (kept as the step it made so far), so it can't take in this request."""
        doc = self.doc_for(screen)
        screen._entered_sheet = screen.sheet
        screen._prev_doc_sheet = doc.sheet.key
        edits = screen.sight.everything or op in PLAYER_EDIT_OPS
        if edits:
            for other in self.screens.values():
                if other is not screen and other.stroke is not None:
                    self.doc.commit()
                    other.stroke["open"] = False
        if not self._valid_sheet_for(screen):
            screen.sheet = self._default_sheet_for(screen.sight, doc)
            screen.needs_snapshot = True
        if edits and doc.sheet.key != screen.sheet:
            if doc is self.doc:
                doc.commit()
            doc._activate(screen.sheet)
        doc.permits = screen.permits
        # During Hold a player reads the released map, but what they do is done to this one:
        # it is theirs, not a step of the DM's to undo.
        doc.actor = self.doc.actor = screen.person.id

    def _leave(self, screen):
        doc = self.doc_for(screen)
        doc.permits = None
        doc.actor = THE_DM.id
        self.doc.permits = None
        self.doc.actor = THE_DM.id
        if screen.sight.everything:
            if doc.sheet.key != screen.sheet:   # undo went to its step's sheet (Edit.view)
                screen.sheet = doc.sheet.key
                screen.needs_snapshot = True
            if screen.sheet != getattr(screen, "_entered_sheet", screen.sheet):
                screen.pan = screen.zoom = screen.center = None
                self.dm_view = {"sheet": screen.sheet, "pan": None, "zoom": None, "center": None}
            elif self.dm_view is None:
                self.dm_view = {"sheet": screen.sheet, "pan": screen.pan,
                                "zoom": screen.zoom, "center": screen.center}
        else:
            prev = getattr(screen, "_prev_doc_sheet", None)
            if prev is not None and doc.sheet.key != prev and self._valid_sheet(prev, doc):
                doc._activate(prev)

    # ------------------------------------------------------------ requests
    def _request(self, screen, msg):
        rid, op = msg.get("id"), msg.get("op")
        raw_args = msg.get("args")
        handler = (OPS.get(op) or self.addon_ops.get(op)) if isinstance(op, str) else None
        reply = {"t": "reply", "id": rid, "ok": True}
        if handler is None:
            reply.update(ok=False, error=f"Unknown request: {op}")
        elif raw_args is not None and not isinstance(raw_args, dict):
            reply.update(ok=False, error="Invalid request arguments.")
        elif not screen.sight.everything and op not in PLAYER_OPS and op not in self.addon_player_ops:
            reply.update(ok=False, error="Only the DM can do that.")
        else:
            args = raw_args or {}
            self._enter(screen, op=op)
            try:
                value = handler(self, screen, args)
                if value is not None:
                    reply["value"] = value
            except EditBlocked as exc:
                reply.update(ok=False, error=blocked_message(screen.mode, exc.kind),
                             blocked=exc.kind)
            except (RequestError, door_tools.ToolError, door_export.ExportError) as exc:
                reply.update(ok=False, error=str(exc))
            except Exception as exc:
                if screen.sight.everything:
                    traceback.print_exc()
                    reply.update(ok=False, error=f"{type(exc).__name__}: {exc}")
                else:   # the engine's own words can name files and hidden things
                    reply.update(ok=False, error="Invalid request arguments.")
            self._leave(screen)
            said = [t for sid, t in self.notes if sid == screen.id]
            self.notes = []
            if said and reply.get("ok") and "value" not in reply:
                reply["value"] = {"note": said[-1]}
        self._flush()   # the changes first, then the answer
        self._send(screen, reply)

    def run(self, screen, op, args=None):
        """Run a request as if `screen` sent it (on the engine thread), for the engine's
        own use and the tests. Returns the handler's value; raises what it raises."""
        handler = OPS.get(op) or self.addon_ops.get(op)
        if handler is None:
            raise RequestError(f"Unknown request: {op}")
        if not screen.sight.everything and op not in PLAYER_OPS and op not in self.addon_player_ops:
            raise RequestError("Only the DM can do that.")
        self._enter(screen, op=op)
        try:
            return handler(self, screen, args or {})
        finally:
            self._leave(screen)

    # ------------------------------------------------------------ change notices
    def _on_change(self, change):
        self._changes.append((self.doc.sheet.key, change))
        if change.reset:
            self.hold = False
            self.released_doc = None
            self._hold_sig_base = None
            self._nothing_held()
        elif self.hold and not getattr(change, "strip_only", False):
            if (change.cells or change.paths or change.route_palettes or change.images
                    or change.stack or change.levels or change.rules or change.names
                    or change.palettes or change.icon_palettes or change.tags
                    or change.priority or change.grid or change.player_view):
                self._hold_dirty = True
        if change.tags or change.rules or change.grid or change.reset or change.levels:
            self._counts.clear()
        elif change.cells:   # only these hexes are counted again (status)
            got = self._counts.get(self.doc.sheet.key)
            if got is not None:
                got["dirty"].update(change.cells)
        if self.files is not None:
            self.files.save_after(change)
        for fn in self.addon_hooks.get("change", ()):
            try:
                fn(self, change)
            except Exception:
                traceback.print_exc()

    def screen_settings_for(self, screen):
        if self.files is None:
            return None
        if screen.sight.everything:
            return self.screen_settings()
        return {"gaps": self.settings.get("gaps")}

    def _render_sig(self):
        if self.files is None:
            return None
        s = self.settings
        return tuple(s.get(k) for k in SHADING_SETTINGS + ("images_other_scales",))

    def _flush(self):
        changes, self._changes = self._changes, []
        if self.hold:
            if self._hold_dirty:
                self._hold_dirty = False
                # Comparing takes the whole map, so it isn't done for every hex of a
                # stroke: what is held stays held until steps are taken back.
                if not self._map_held or self._may_be_back():
                    self._map_held = (self._hold_sig(self.doc) != self._hold_sig_base)
            if self.released_doc is not None and any(ch.tokens for _at, ch in changes):
                self._release_token_moves()
            self.held_changes = self._map_held or self._tokens_held
        keys = self.key_table() if self.files is not None else None
        render_sig = self._render_sig()
        theme_msg, _themes_list = self.theme_messages()
        pv_state = self.player_view_state()
        hold_state = self.hold_state()
        now = time.monotonic()
        if self._online_installed[0] is None or (now - self._online_installed[1]) >= 0.25:
            from . import addons
            self._online_installed = (addons.is_installed(), now)
        online_installed = self._online_installed[0]
        has_tokens = bool(
            self.doc.player_layer.tokens
            or (self.hold and self.released_doc is not None and self.released_doc.player_layer.tokens)
            or any(ch.tokens or ch.levels or ch.player_view or ch.reset for _at, ch in changes)
        )
        player_settings = ({"gaps": self.settings.get("gaps")} if self.files is not None else None)
        for fn in self.addon_hooks.get("flush", ()):
            try:
                fn(self)
            except Exception:
                traceback.print_exc()
        for screen in list(self.screens.values()):
            pdoc = self.doc_for(screen)
            if (screen.is_player_view and not self.player_view_locked
                    and self.dm_view is not None):
                dm_v = self.dm_view
                if (self._valid_sheet(dm_v["sheet"], pdoc)
                        and screen.sight.sheet_allowed(dm_v["sheet"], pdoc)):
                    if screen.sheet != dm_v["sheet"]:
                        screen.sheet = dm_v["sheet"]
                        screen.pan = dm_v["pan"]
                        screen.zoom = dm_v["zoom"]
                        screen.center = dm_v["center"]
                        screen.needs_snapshot = True
                    elif (dm_v["pan"], dm_v["zoom"], dm_v["center"]) != (
                            screen.pan, screen.zoom, screen.center):
                        screen.pan = dm_v["pan"]
                        screen.zoom = dm_v["zoom"]
                        screen.center = dm_v["center"]
                        screen.follow_dirty = True
            if screen.needs_snapshot:
                self._snapshot(screen)
            else:
                dm = screen.sight.everything
                settings = self.screen_settings() if (dm and self.files is not None) else player_settings
                screen_changes = changes if (dm or not self.hold) else []
                tok_changed = bool(has_tokens or getattr(screen, "sent_tokens_sig", None))
                if (screen_changes or settings != screen.sent_settings
                        or render_sig != getattr(screen, "sent_render_sig", None)
                        or theme_msg != screen.sent_theme
                        or (dm and keys != screen.sent_keys)
                        or (dm and pv_state != screen.sent_player_view)
                        or (dm and hold_state != getattr(screen, "sent_hold", None))
                        or (dm and online_installed != getattr(screen, "sent_online_installed", None))
                        or any(bool(fn(self, screen)) for fn in self.addon_hooks.get("needs_update", ()))
                        or screen.routes_wanted
                        or screen.follow_dirty
                        or (dm and screen.tools_dirty)
                        or (dm and self.selection_of(screen) != screen.sent_selection)
                        or (dm and self.paint_of(screen) != screen.sent_paint)
                        or (tok_changed and self._tokens_sig(screen) != getattr(screen, "sent_tokens_sig", None))):
                    self._update(screen, screen_changes)
            screen.tools_dirty = False
            screen.follow_dirty = False

    def _update(self, screen, changes):
        """Turn change notices into "these hexes look like this now" for one screen."""
        doc = self.doc_for(screen)
        if not self._valid_sheet_for(screen):
            screen.sheet = self._default_sheet_for(screen.sight, doc)
            self._snapshot(screen)
            return
        dm = screen.sight.everything
        key = screen.sheet
        everything, dirty, hover_changed = False, set(), False
        if not dm and any(ch.player_view for _at, ch in changes):
            pv = doc.player_view
            sheets_sig = (tuple(pv["levels"]), tuple(pv["scales"]))
            if sheets_sig != getattr(screen, "sent_pv_sheets", None):
                self._snapshot(screen)
                return
            hide_sig = tuple(pv["hide"])
            if hide_sig != getattr(screen, "sent_pv_hide", None):
                screen.sent_pv_hide = hide_sig
                everything = True
                screen.routes_wanted = True
            hover_sig = tuple(pv["hover"])
            if hover_sig != getattr(screen, "sent_pv_hover", None):
                screen.sent_pv_hover = hover_sig
                hover_changed = True
        for at, ch in changes:
            if ch.reset or ch.grid or ch.levels:
                self._snapshot(screen)
                return
            if getattr(ch, "strip_only", False):
                continue   # another palette in the strip: no hex looks different (12.16)
            if ch.stack or ch.tags or ch.priority or ch.rules or ch.palettes or ch.images:
                everything = True
            if ch.paths or ch.route_palettes or ch.tags:
                screen.routes_wanted = True
            if ch.cells:
                if at[0] == key[0] and at[1] == key[1]:
                    for h in ch.cells:
                        dirty.add(h)
                        dirty.update(hex_neighbors(h))
                elif at[1] == key[1]:
                    if dm or screen.sight.level(at[0], doc):
                        dirty.update(ch.cells)   # another Level here: the stack's mix
                elif at[1] < key[1] and (dm or screen.sight.level(at[0], doc)):
                    everything = True        # another Scale: what this one inherits
        msg = {"t": "change"}
        if hover_changed:
            msg["hoverRefresh"] = True
        settings = self.screen_settings_for(screen) or {}
        render_sig = self._render_sig()
        theme_msg, themes_list = self.theme_messages()
        if (getattr(screen, "sent_render_sig", None) is not None
                and render_sig != screen.sent_render_sig):
            everything = True   # shading or images_other_scales changed
        screen.sent_render_sig = render_sig
        if dm and screen.sent_settings is not None and (
                settings.get("theme") != screen.sent_settings.get("theme")):
            everything = True
        if screen.sent_theme is not None and theme_msg != screen.sent_theme:
            msg["theme"] = theme_msg   # every part recolors at once (12.13, 15.05)
            screen.sent_theme = theme_msg
            everything = True
        if dm and screen.sent_themes is not None and themes_list != screen.sent_themes:
            msg["themes"] = themes_list
            screen.sent_themes = themes_list
        if any(ch.stack for _at, ch in changes):
            with doc.on_sheet(key):
                visible_stack = [[lid, op] for lid, op in doc.stack()
                                 if screen.sight.level(lid, doc)]
                msg["workAlpha"] = next((op for lid, op in visible_stack if lid == key[0]), 1.0)
                msg["stack"] = visible_stack
        builder = None
        if everything or dirty:
            fills = Fills()
            with doc.on_sheet(key):
                images = self.image_entries(screen)
                if everything:
                    msg["images"] = images
                builder = self.builder(screen, key, fills, images)
                view = doc.view_set
                hexes = doc.view_order if everything else [h for h in dirty if h in view]
                looks = {}
                for h in hexes:
                    got = builder.look(h)
                    if got is None:
                        got = DEFAULT_LOOK
                    if screen.sent.get(h, DEFAULT_LOOK) != got:
                        screen.sent[h] = got
                        looks[hex_key(h)] = got
            if looks:
                msg["looks"] = looks
                if fills.table:
                    msg["fills"] = fills.table
        if screen.routes_wanted and screen.route_size:
            with doc.on_sheet(key):
                msg["routes"] = self.route_strokes(screen)
        has_map_change = any(
            not getattr(ch, "strip_only", False)
            and (ch.cells or ch.stack or ch.levels or ch.tags or ch.priority or ch.rules
                 or ch.palettes or ch.images or ch.player_view or ch.paths or ch.route_palettes)
            for _at, ch in changes
        )
        if has_map_change or screen.routes_wanted or (dm and settings != screen.sent_settings):
            if len(doc.levels) <= 1 and not screen.air_reach and not screen.sent_others:
                others = []
            else:
                with doc.on_sheet(key):
                    if builder is None:
                        builder = self.builder(screen, key, Fills())
                    own = [h for _at, ch in changes if _at[:2] == key[:2] for h in ch.cells]
                    self.update_air(screen, builder, None if everything else own)
                    others = self.others(screen, builder)
            if others != screen.sent_others:
                screen.sent_others = others
                msg["others"] = others
        screen.routes_wanted = False
        if dm:
            tokens_only = bool(changes) and all(
                ch.tokens and not (
                    ch.cells or ch.stack or ch.levels or ch.tags or ch.priority or ch.rules
                    or ch.palettes or ch.images or ch.player_view or ch.paths or ch.route_palettes
                    or ch.grid or ch.reset or ch.names
                )
                for _at, ch in changes
            )
            if not tokens_only:
                if any(ch.palettes or ch.tags or ch.priority or ch.library or ch.reset
                       for _at, ch in changes) or "theme" in msg:
                    strip = self.strip_of(screen)
                    if strip != screen.sent_strip:
                        screen.sent_strip = msg["strip"] = strip
                paint = self.paint_of(screen)
                if paint != screen.sent_paint:
                    screen.sent_paint = msg["paint"] = paint
                door_tools.update_parts(self, screen, changes, msg, "theme" in msg)
                door_layers.update_parts(self, screen, msg)
                door_tags.update_parts(self, screen, msg, changes)
                door_modes.update_parts(self, screen, msg)
                door_find.update_parts(screen, msg, changes)
        tok_sig = self._tokens_sig(screen)
        if tok_sig != getattr(screen, "sent_tokens_sig", None):
            screen.sent_tokens_sig = tok_sig
            msg["tokens"] = door_tokens.tokens_of(self, screen)
        new_icons = screen.icons.take_new()
        if new_icons:
            msg["icons"] = new_icons
        info = self.map_info(screen)
        if info != screen.sent_map:
            screen.sent_map = info
            msg["map"] = info
        if dm:
            sel = self.selection_of(screen)
            if sel != screen.sent_selection:   # changed by the engine (B, a portal...) (12.15)
                screen.sent_selection = sel
                msg["selection"] = sel
        if settings != screen.sent_settings:
            screen.sent_settings = settings
            msg["settings"] = settings
        if dm:
            keys = self.key_table()
            if keys != screen.sent_keys:
                screen.sent_keys = keys
                msg["keys"] = keys
            pv_state = self.player_view_state()
            if pv_state != screen.sent_player_view:
                screen.sent_player_view = pv_state
                msg["playerView"] = pv_state
            hold_state = self.hold_state()
            if hold_state != getattr(screen, "sent_hold", None):
                screen.sent_hold = hold_state
                msg["hold"] = hold_state
            online_installed = self._online_installed[0]
            if online_installed != getattr(screen, "sent_online_installed", None):
                screen.sent_online_installed = msg["onlineInstalled"] = online_installed
            for fn in self.addon_hooks.get("dm_update", ()):
                try:
                    fn(self, screen, changes, msg)
                except Exception:
                    traceback.print_exc()
            if any(ch.names for _at, ch in changes):
                msg["names"] = True
            if any(ch.player_view or ch.levels for _at, ch in changes):
                msg["playerViewSettings"] = door_playerview.state_of(doc)
        elif screen.follow_dirty:
            follow = self._follow_payload(screen)
            if follow is not None:
                msg["follow"] = follow
        if not dm and not screen.is_player_view:
            for fn in self.addon_hooks.get("player_update", ()):
                try:
                    fn(self, screen, changes, msg)
                except Exception:
                    traceback.print_exc()
        if len(msg) > 1:
            self._numbered(screen, msg)

    # ------------------------------------------------------------ settings and theme
    @property
    def settings(self):
        return self.files.settings

    def set_setting(self, key, value):
        self.settings.set(key, value)
        self.settings.save()

    def screen_settings(self):
        return {k: self.settings.get(k) for k in SCREEN_SETTINGS}

    def _shortcuts_obj(self):
        given = repr((self.settings.get("shortcuts"), self.settings.get("shortcut_layout")))
        if self._keys[0] != given:
            from .shortcuts import Shortcuts
            sc = Shortcuts(self.settings.get("shortcuts"), self.settings.get("shortcut_layout"))
            self._keys = (given, sc, self._make_key_table(sc))
        return self._keys[1]

    def key_name(self, cid):
        """A command's first key as the menus show it ("B"), or ""."""
        return self._shortcuts_obj().accelerator(cid)

    def key_table(self):
        """The user's keys as the old screen reads them (their layout and the keys
        they changed): {"owner": {"scope|spec": command}, "keys": {command: [spec]}}.
        Made again only when those settings change: every request's _flush asks."""
        self._shortcuts_obj()
        return self._keys[2]

    def _make_key_table(self, sc):
        from .shortcuts import COMMAND_IDS, TOOL_OF, display
        owner = {}
        for cid in COMMAND_IDS:
            for spec in sc.keys(cid):
                owner.setdefault(f"{TOOL_OF.get(cid) or ''}|{spec}", cid)
        mac = sys.platform == "darwin"
        # How the menus and tooltips show them ("Ctrl+Shift+Z", "Cmd+O" on macOS).
        labels = {cid: [display(k, mac) for k in sc.keys(cid)] for cid in COMMAND_IDS}
        return {"owner": owner, "keys": {cid: sc.keys(cid) for cid in COMMAND_IDS},
                "labels": labels, "layout": sc.layout}

    def all_themes(self):
        """Every theme the new screen offers: the built-in dark and light ones, then the
        user's own (12.13)."""
        from .themes import EVERY_BUILTIN
        return list(EVERY_BUILTIN) + list(self.files.user_themes)

    def theme(self):
        """The theme picked (View > Theme), shared with the old screen's setting."""
        from .themes import DEFAULT_THEME
        tid = self.settings.get("theme")
        every = self.all_themes()
        return (next((t for t in every if t.id == tid), None)
                or next(t for t in every if t.id == DEFAULT_THEME))

    def theme_message(self):
        """The theme as a screen gets it: its id, every role's color, whether it is light,
        and the empty hex's color in it (12.13)."""
        from .themes import empty_hex
        t = self.theme()
        return {"id": t.id, "colors": t.colors(), "light": t.is_light(), "empty": empty_hex(t)}

    def theme_list(self):
        """View > Theme's choices (12.13): [{id, name, light, builtin}], the built-ins in
        their order, then the user's own; each goes in the Dark or the Light section by
        Theme.is_light."""
        return [{"id": t.id, "name": t.name, "light": t.is_light(), "builtin": t.builtin}
                for t in self.all_themes()]

    def theme_messages(self):
        """(theme_message(), theme_list()), made again only when the theme picked or the
        themes change: every request's _update asks (15.05), and the list alone takes
        about a quarter of a millisecond. A theme is never changed in place (an edit puts
        a new Theme in its place), so the themes are told apart by identity; they are
        held here, so none of their places can be taken by another."""
        tid, every = self.settings.get("theme"), tuple(self.all_themes())
        kept = self._themes_sent
        if (kept is None or kept[0] != tid or len(kept[1]) != len(every)
                or any(a is not b for a, b in zip(kept[1], every))):
            kept = self._themes_sent = (tid, every, self.theme_message(), self.theme_list())
        return kept[2], kept[3]

    def theme_colors(self):
        return self.theme().colors()

    def shading(self):
        """The drop shadows' settings (as the old screen's app.shadow_settings), or None
        when View > Elevation Shading is off."""
        from .shadows import ShadowSettings
        s = self.settings
        if not s.get("elevation_shading"):
            return None
        unique = s.get("tree_shading") == "unique"
        return ShadowSettings(s.get("shadow_light"), s.get("shadow_width"),
                              s.get("tree_shadows"), s.get("tree_light") if unique else None,
                              s.get("tree_width") if unique else None)

    def builder(self, screen, key, fills, images=()):
        return LookBuilder(self.doc_for(screen), key, screen.sight, self.colors(screen), fills,
                           screen.icons, self.shading(), [e["below"] for e in images])

    # ------------------------------------------------------------ image layers (12.07)
    def image_entries(self, screen):
        """The image layers drawn on the screen's Scale, bottom first, as the screen
        draws them (Document.image_stack; on the sheet on screen, active): the picture
        by its content name, the part a crop leaves and where it lies in base hexes,
        its opacity, how many stack entries are under it, and `f`, map pixels per base
        hex at a hex size of 1."""
        from .images import UNIT
        doc = self.doc_for(screen)
        if not screen.sight.everything and screen.sight.hides_kind("image_layers", doc):
            return []
        out = []
        f = UNIT / doc.hex_size_of(doc.sheet.scale)
        for im, opacity, below in doc.image_stack():
            if not screen.sight.image(im, doc):
                continue
            name = im.asset.rsplit("/", 1)[-1]
            out.append({"id": im.id, "pic": name, "x": im.x, "y": im.y, "w": im.width,
                        "h": im.height, "rot": im.rotation, "crop": list(im.crop),
                        "px": list(im.pixels), "op": opacity, "below": below, "f": f})
        return out

    # ------------------------------------------------------------ other Levels (12.08)
    def update_air(self, screen, builder, hexes=None):
        """Where the working Level's air sees each other Level ({level: set of hexes}),
        for all of the sheet's hexes, or again for `hexes` that changed."""
        doc = self.doc_for(screen)
        if hexes is None or screen.air_reach is None:
            screen.air_reach = {}
            hexes = doc.view_order
        for reach in screen.air_reach.values():
            reach.difference_update(hexes)
        for h in hexes:
            if h in doc.view_set:
                lid = builder.air_sees(h, doc.effective_fill(h))
                if lid is not None:
                    screen.air_reach.setdefault(lid, set()).add(h)

    def others(self, screen, builder):
        """The other Levels whose routes or portal markers show on the working one,
        bottom first, each as strongly as its colors show (Renderer.other_strengths): its
        opacity when its eye is open; Air's fade where the working Level's air looks
        down onto it; the stronger. Routes at the screen's zoom; markers by hex."""
        doc = self.doc_for(screen)
        s = self.settings
        want_routes = (bool(s.get("other_routes"))
                       and not screen.sight.hides_kind("routes", doc))
        want_portals = (bool(s.get("other_portals"))
                        and not screen.sight.hides_kind("portals", doc))
        if not (want_routes or want_portals):
            return []
        vdoc = doc.for_sight(screen.sight)
        strengths = {}
        for lid, op, working in builder.stack():
            if not working and op:
                strengths[lid] = op
        for lid, hexes in (screen.air_reach or {}).items():
            if hexes:
                strengths[lid] = max(strengths.get(lid, 0.0), AIR_STRENGTH)
        out = []
        level, scale, focus = key_parts(screen.sheet)
        view = doc.view_set
        for lid, _op, working in builder.stack():
            k = strengths.get(lid)
            if working or not k:
                continue
            entry = {"id": lid, "k": round(k, 4)}
            if want_routes and screen.route_size:
                layer = (lid, scale)
                topo = vdoc.route_topology(doc.pointy, layer,
                                           split_hidden=screen.sight.everything)
                paths = {p.id: p for p in vdoc.sheet_paths(layer)}
                cache = screen.route_cache.setdefault(("others", lid), {})
                entry["routes"] = self._route_units(
                    topo, paths, screen.route_size, cache,
                    ghost_hidden=screen.sight.everything, doc=doc)
            if want_portals:
                marks = {}
                with doc.on_sheet(sheet_key(lid, scale, focus)):
                    linked = [h for h, cell in doc.cells.items() if cell.links]
                    for h in linked:
                        if h in view:
                            got = builder.markers(h)
                            if got:
                                marks[hex_key(h)] = got
                entry["markers"] = marks
            out.append(entry)
        return out

    # ------------------------------------------------------------ routes (12.07)
    def _route_units(self, topo, paths, size, cache, ghost_hidden=False, doc=None):
        from .route_joints import geometry, style_lookup
        doc = doc if doc is not None else self.doc
        units = []
        for ud in geometry(topo, paths, style_lookup(doc), size, doc.pointy, cache):
            if ud.box is None:
                continue
            entry = {
                "b": [round(v, 2) for v in ud.box],
                "s": [[[round(v, 2) for p in st.pts for v in p], round(st.width, 3),
                       st.color, list(st.dash) if st.dash else None,
                       (1 if st.round0 else 0) | (2 if st.round1 else 0),
                       1 if st.band else 0] for st in ud.strokes],
            }
            if ghost_hidden and any(getattr(paths[pid], "hidden", False) for pid in ud.shapes):
                entry["a"] = GHOST_ALPHA
            units.append(entry)
        return {"size": size, "units": units}

    def route_strokes(self, screen):
        """The sheet's routes at the screen's zoom, as route_joints draws them:
        [{"b": box, "s": [[flat points, width, color, dash, ends, band]]}] in map pixels
        (relative to hex (0, 0)) at `size`; ends: 1 for a round start, 2 a round end."""
        doc = self.doc_for(screen)
        size = screen.route_size
        if screen.sight.hides_kind("routes", doc):
            return {"size": size, "units": []}
        vdoc = doc.for_sight(screen.sight)
        topo = vdoc.route_topology(doc.pointy, split_hidden=screen.sight.everything)
        paths = {p.id: p for p in vdoc.sheet_paths()}
        return self._route_units(
            topo, paths, size, screen.route_cache,
            ghost_hidden=screen.sight.everything, doc=doc)

    def _tokens_sig(self, screen):
        return door_tokens.tokens_sig(self.doc_for(screen), screen.sight, screen.sheet)

    # ------------------------------------------------------------ snapshots
    def colors(self, screen):
        """The theme colors looks depend on: the map's background (Void, and air with
        nothing under it, show it) and the empty hex's color (12.13: light grey in the
        light themes)."""
        from .themes import empty_hex
        t = self.theme()
        return Colors(empty=empty_hex(t), bg=t.colors()["map"])

    def map_info(self, screen):
        """The map's name, unsaved mark, undo and redo, and the window's title as the
        old screen sets it (app.update_title), for the Level and Scale `screen` shows."""
        doc = self.doc_for(screen)
        level, scale, _focus = key_parts(screen.sheet)
        if not screen.sight.everything:
            open_levels = [lv for lv in doc.levels if screen.sight.level(lv.id, doc)]
            where = []
            if len(open_levels) > 1 and doc.level(level) is not None:
                where.append(doc.level(level).name)
            if scale != doc.top_scale and doc.has_scale(scale):
                where.append(doc.scale_of(scale).name)
            place = f" ({', '.join(where)})" if where else ""
            with doc.on_sheet(screen.sheet):
                others = any(lid != level and op for lid, op in doc.stack()
                             if screen.sight.level(lid, doc))
            return {"name": self.display_name,
                    "title": f"{self.display_name}{place} - Hexplore",
                    "others_shown": others}
        undo, redo = doc.next_undo(who=THE_DM.id), doc.next_redo(who=THE_DM.id)
        where = []
        if len(doc.levels) > 1 and doc.level(level) is not None:
            where.append(doc.level(level).name)
        if scale != doc.top_scale and doc.has_scale(scale):
            where.append(doc.scale_of(scale).name)
        place = f" ({', '.join(where)})" if where else ""
        dirty = bool(doc.dirty)
        with doc.on_sheet(screen.sheet):
            others = bool(doc.others_shown())
        out = {"name": self.display_name, "dirty": dirty,
               "title": f"{'*' if dirty else ''}{self.display_name}{place} - Hexplore",
               "undo": undo.label if undo else None, "redo": redo.label if redo else None,
               "status": self.status(screen), "others_shown": others,
               "path": self.current_path}
        return out

    def paint_of(self, screen):
        """What the screen's Swatch Tool paints (12.16): the fill (a color, "air", "void"
        or a photo), the swatch it links to, and the color the hover outline shows."""
        from . import describe
        from .photos import PhotoFill, is_special
        fill = screen.fill
        if fill is None:
            return None
        if isinstance(fill, PhotoFill):
            shown, color = photo_dict(fill), fill.avg
        else:
            shown, color = fill, describe.special_color(fill) if is_special(fill) else fill
        return {"fill": shown, "link": list(screen.link) if screen.link else None, "color": color}

    def strip_of(self, screen):
        """The Swatch Tool's options row (12.16): the palettes to pick from, the one in
        use, and its strip (Air and Void, then its swatches), each item with what its
        chip shows: its color or photo, and the icons a hex painted with it gets (their
        shapes in the screen's icon table, pointy-top as the chips are)."""
        from . import describe, patterns
        from .icons import PATTERN
        from .palettes import SPECIAL_SWATCHES
        from .photos import PhotoFill, is_special
        doc = self.doc
        pal = doc.palette(doc.active_palette)
        items = []
        for sw in list(SPECIAL_SWATCHES) + list(pal.swatches if pal else ()):
            item = {"id": sw.id, "name": sw.name, "text": describe.swatch_text(doc, sw)}
            if is_special(sw.fill):
                item["kind"] = sw.fill
                items.append(item)
                continue
            if isinstance(sw.fill, PhotoFill):
                item["kind"], item["fill"], color = "photo", photo_dict(sw.fill), sw.fill.avg
            else:
                item["kind"], item["fill"], color = "color", sw.fill, sw.fill
            icons = []
            for icon in describe.swatch_icons(doc, sw):
                ref = screen.icons.ref(icon, True)
                if icon.shape == PATTERN and not icon.fill:
                    icons.append([ref, patterns.mark_color(color, icon.side)])
                else:
                    icons.append([ref])
            item["icons"] = icons
            items.append(item)
        return {"palettes": [[p.id, p.name] for p in doc.all_palettes()],
                "active": pal.id if pal else None, "items": items}

    def selection_of(self, screen):
        """A screen's selection as it is sent: {"hexes": [[q, r]...], "anchor": [q, r]}."""
        sel = screen.selection
        return {"hexes": sorted([list(h) for h in sel.hexes]),
                "anchor": list(sel.anchor) if sel.anchor is not None else None}

    def status(self, screen):
        """The status bar's right side as the old screen writes it (app.update_status),
        but for the hex size and the selection, which the screen adds: the Level's name
        when the map has more than one, the Scale's below the top one, the grid's shape
        and the hexes on screen, painted and tagged."""
        key = screen.sheet
        got = self._counts.get(key)
        doc = self.doc
        if got is None:
            with doc.on_sheet(key):
                view = doc.view_set
                cells = doc.cells
                got = self._counts[key] = {
                    "info": {"shape": doc.grid.shape,
                             "orient": "pointy top" if doc.pointy else "flat top",
                             "cells": len(doc.view_order),
                             "level": doc.level(doc.sheet.level).name if len(doc.levels) > 1 else "",
                             "scale": doc.scale_name() if doc.sheet.scale != doc.top_scale else ""},
                    "painted": {h for h, c in cells.items() if c.paint and h in view},
                    "tagged": {h for h, c in cells.items() if c.tags and h in view},
                    "dirty": set()}
        elif got["dirty"]:
            with doc.on_sheet(key):
                view, cells = doc.view_set, doc.cells
                for h in got["dirty"]:
                    c = cells.get(h)
                    for part, has in (("painted", c is not None and c.paint),
                                      ("tagged", c is not None and c.tags)):
                        if has and h in view:
                            got[part].add(h)
                        else:
                            got[part].discard(h)
            got["dirty"] = set()
        return dict(got["info"], painted=len(got["painted"]), tagged=len(got["tagged"]))

    def _snapshot(self, screen):
        """Everything `screen` needs to draw its view from scratch."""
        doc = self.doc_for(screen)
        dm = screen.sight.everything
        screen.needs_snapshot = False
        if not self._valid_sheet_for(screen):
            screen.sheet = self._default_sheet_for(screen.sight, doc)
        key = screen.sheet
        fills = Fills()
        looks, sent = {}, {}
        screen.icons = IconTable()
        with doc.on_sheet(key):
            images = self.image_entries(screen)
            builder = self.builder(screen, key, fills, images)
            order = [h for h in doc.view_order if screen.sight.hex(key, h, doc)]
            for h in order:
                got = builder.look(h)
                sent[h] = got
                if got != DEFAULT_LOOK:
                    looks[hex_key(h)] = got
            focus = [list(h) for h in doc.focus_hexes() if screen.sight.hex(key, h, doc)]
            pointy = doc.pointy
            stack = [[lid, op] for lid, op in doc.stack() if screen.sight.level(lid, doc)]
            routes = self.route_strokes(screen) if screen.route_size else None
            screen.routes_wanted = False
            self.update_air(screen, builder)
            screen.sent_others = others = self.others(screen, builder)
            crumbs = [{"scale": k, "name": doc.scale_of(k).name,
                       "focus": list(f) if f is not None else None}
                      for k, f in doc.breadcrumb() if screen.sight.scale(k, doc)]
            scales = [{"scale": k, "name": doc.scale_of(k).name}
                      for k in range(doc.top_scale, doc.bottom_scale + 1)
                      if screen.sight.scale(k, doc)]
        screen.sent = sent
        screen.sent_map = info = self.map_info(screen)
        sel = screen.selection
        settings = self.screen_settings_for(screen)
        screen.sent_settings = settings
        screen.sent_render_sig = self._render_sig()
        theme_msg, themes_list = self.theme_messages()
        screen.sent_theme = theme_msg
        screen.sent_themes = themes_list if dm else None
        view = {"sheet": list(key), "pan": screen.pan, "zoom": screen.zoom,
                "mode": screen.mode if dm else "showcase"}
        if dm:
            view["selection"] = [list(h) for h in sel.hexes]
            view["anchor"] = list(sel.anchor) if sel.anchor else None
        levels = [{"id": lv.id, "name": lv.name} for lv in doc.levels
                  if screen.sight.level(lv.id, doc)]
        screen.sent_tokens_sig = self._tokens_sig(screen)
        tokens = door_tokens.tokens_of(self, screen)
        msg = {"t": "snapshot", "map": info, "theme": theme_msg,
               "settings": settings, "view": view, "pointy": pointy,
               "levels": levels, "stack": stack,
               "hexes": [list(h) for h in order],
               "focus": focus if len(focus) != len(order) else None,
               "images": images, "routes": routes, "others": others, "tokens": tokens,
               "crumbs": crumbs, "scales": scales,
               "fit": [list(h) for h in screen.fit_to] if screen.fit_to else None,
               "land": list(screen.land) if screen.land is not None else None,
               "looks": looks, "fills": fills.table, "icons": screen.icons.take_new(),
               "workAlpha": next((op for lid, op in stack if lid == key[0]), 1.0)}
        if dm:
            keys = self.key_table()
            screen.sent_keys = keys
            msg["themes"] = themes_list
            msg["keys"] = keys
            screen.sent_player_view = msg["playerView"] = self.player_view_state()
            screen.sent_hold = msg["hold"] = self.hold_state()
            from . import addons
            screen.sent_online_installed = msg["onlineInstalled"] = addons.is_installed()
            if self.addon_menus or self.addon_scripts:
                msg["addons"] = {"menus": list(self.addon_menus), "scripts": list(self.addon_scripts)}
            for fn in self.addon_hooks.get("dm_snapshot", ()):
                try:
                    fn(self, screen, msg)
                except Exception:
                    traceback.print_exc()
            screen.sent_selection = self.selection_of(screen)
            _default_paint(self, screen)
            msg["strip"] = screen.sent_strip = self.strip_of(screen)
            msg["paint"] = screen.sent_paint = self.paint_of(screen)
            door_tools.snapshot_parts(self, screen, msg)
            door_layers.snapshot_parts(self, screen, msg)
            door_tags.snapshot_parts(self, screen, msg)
            door_modes.snapshot_parts(self, screen, msg)
            screen.sent_hints = msg["hints"]
            msg["icons"].update(screen.icons.take_new())   # the chips' icons too
            if self.notices:
                msg["notices"] = [list(n) for n in self.notices]
                self.notices = []
        else:
            pv = doc.player_view
            msg["me"] = screen.person.name
            screen.sent_pv_sheets = (tuple(pv["levels"]), tuple(pv["scales"]))
            screen.sent_pv_hide = tuple(pv["hide"])
            screen.sent_pv_hover = tuple(pv["hover"])
            screen.sent_keys = None
            screen.sent_selection = None
            screen.sent_strip = None
            screen.sent_paint = None
            follow = self._follow_payload(screen)
            if follow is not None:
                msg["follow"] = follow
            if not screen.is_player_view:
                for fn in self.addon_hooks.get("player_snapshot", ()):
                    try:
                        fn(self, screen, msg)
                    except Exception:
                        traceback.print_exc()
        screen.follow_dirty = False
        screen.fit_to = screen.land = None   # one-shot: this snapshot carries them
        self._numbered(screen, msg)

    # ------------------------------------------------------------ files
    def load_path(self, path):
        from . import storage
        import os
        import zipfile
        data, notice = storage.read_map(path)
        name = os.path.basename(path)
        if zipfile.is_zipfile(path):
            self.current_path, self.display_name = path, name
        else:   # an older .json map is imported; saving writes a new .hexmap
            self.current_path, self.display_name = None, f"{name} (imported)"
        self.doc.load(data)
        self.dm_view = {"sheet": self.doc.sheet.key, "pan": None, "zoom": None, "center": None}
        for s in self.screens.values():
            s.selection.clear()
            s.pan = s.zoom = s.center = None
            s.sheet = self._default_sheet_for(s.sight)
            s.needs_snapshot = True
        return notice

    def save(self, path=None, ask=False):
        """Save the map (as the old screen's save, save_as and _write), asking where in
        the system's Save window when it has no file yet, or with `ask` (Save As), when
        there is one to ask in. True when saved; storage.MapFileError when it failed.
        `last_missing` says how many photos couldn't be found to go in it."""
        import os
        from . import storage
        self.doc.commit()
        if path is None and not ask:
            path = self.current_path
        if path is None:
            if self.native is None:
                return False
            base = self.display_name.replace(" (imported)", "")
            start = os.path.dirname(self.current_path) if self.current_path else None
            path = self.native.ask_save_path(os.path.splitext(base)[0] + ".hexmap", start)
            if not path:
                return False
        if not path.lower().endswith(".hexmap"):
            path += ".hexmap"
        missing = storage.write_map(path, self.doc, self.files.photo_store.read)
        self.last_missing = len(missing or ())
        self.current_path = path
        self.display_name = os.path.basename(path)
        self.doc.mark_saved()
        return True

    # ------------------------------------------------------------ strokes
    def _stroke_hex(self, screen, h):
        """One hex of the open stroke, by its tool (map_view._stroke_at)."""
        if screen.stroke.get("tool", "paint") == "paint":
            self._paint_hex(screen, h)
        else:
            door_tools.stroke_hex(self, screen, h)

    def _paint_hex(self, screen, h):
        """One hex of a Swatch Tool stroke (map_view._stroke_at): the map grows near its
        edge first when auto-expand is on (app.expand_at), then the hex is painted (its
        swatch's tags, the rules and the placeholder names follow in the Document)."""
        doc = self.doc
        if h not in doc.view_set:
            return
        self.expand_at(screen, h)
        doc.set_paint(h, screen.fill, link=screen.link)

    def expand_at(self, screen, h):
        """Auto-expand (app.expand_at): the map grows near hex h when it is on; at its
        limit, the stroke says so once."""
        doc = self.doc
        if self.settings.get("auto_expand"):
            got = doc.expand_near(h, self.expand_maximum())
            stroke = screen.stroke or {}
            if got == "limit" and not stroke.get("limit_noted"):
                stroke["limit_noted"] = True
                v = self.expand_maximum()
                self.notes.append((screen.id, f"The map is at its {v} \u00d7 {v} limit, so it "
                                   "didn't grow. Raise Expand maximum in the Grid section to go "
                                   "further."))

    def expand_maximum(self):
        """The largest grid auto-expand makes (app.expand_maximum): 100 unless raised."""
        from .hexmath import HARD_MAX_DIM, MAX_DIM
        try:
            v = int(self.settings.get("expand_maximum"))
        except (TypeError, ValueError):
            v = MAX_DIM
        return max(MAX_DIM, min(HARD_MAX_DIM, v))

    def _end_stroke(self, screen):
        stroke, screen.stroke = screen.stroke, None
        if stroke is not None and stroke.get("open", True):
            self.doc.commit()
        self.doc.seal_history()

    def picture(self, name, sight=None):
        """A picture the map uses (a photo, an image layer, an icon picture) by its
        content name, as (bytes, content type), or None. Runs on the engine thread.
        When `sight` is given and not the DM's, refuses pictures `sight` isn't sent."""
        def find(engine):
            doc = engine.doc
            pdoc = (engine.released_doc if (sight is not None and not sight.everything
                                            and engine.hold and engine.released_doc is not None)
                    else doc)
            if sight is not None and not sight.everything:
                if name not in allowed_pictures(pdoc, sight):
                    return None
            for source in ((doc, pdoc) if pdoc is not doc else (doc,)):
                for prefix in ("assets/photos/", "assets/images/"):
                    data = source.assets.get(prefix + name)
                    if data is not None:
                        return data
                data = source.image_data.get(name) or source.image_data.get("assets/images/" + name)
                if data is not None:
                    return data
            return engine.files.photo_store.read(name)
        data = self.call(find)
        if data is None:
            return None
        return data, _picture_type(data)

    def write_export(self, token, data):
        """Write a finished image export uploaded from a screen (15.15)."""
        return self.call(lambda engine: door_export.write_export(engine, token, data))


def _picture_type(data):
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[:2] == b"BM":
        return "image/bmp"
    if data.lstrip()[:5] in (b"<svg ", b"<?xml"):
        return "image/svg+xml"
    return "application/octet-stream"


# ---------------------------------------------------------------------------
# Requests, by name: handler(engine, screen, args) -> value or None
# ---------------------------------------------------------------------------
def _hex_arg(args, name="h"):
    try:
        return parse_hex(args[name])
    except (KeyError, TypeError, ValueError):
        raise RequestError(f"A hex is needed ({name}).")


def _finite_pair(val, name):
    try:
        vals = [float(v) for v in val[:2]]
        if len(vals) != 2 or not all(math.isfinite(v) for v in vals):
            raise ValueError
        return vals
    except (TypeError, ValueError):
        raise RequestError(f"Invalid {name}.")


def op_view(engine, screen, args):
    """The screen moved: its pan and zoom are kept for it; a Level or Scale change
    puts that sheet on its screen (a fresh snapshot follows)."""
    doc = engine.doc_for(screen)
    if "pan" in args and args["pan"] is not None:
        screen.pan = _finite_pair(args["pan"], "pan")
    if "zoom" in args and args["zoom"] is not None:
        try:
            z = float(args["zoom"])
            if not math.isfinite(z) or z <= 0:
                raise ValueError
        except (TypeError, ValueError):
            raise RequestError("Invalid zoom.")
        screen.zoom = z
    if "center" in args and args["center"] is not None:
        screen.center = _finite_pair(args["center"], "center")
    want = None
    if "level" in args:
        lv = args["level"]
        if not isinstance(lv, str):
            raise RequestError("That Level isn't on this map.")
        _lv, scale, focus = key_parts(screen.sheet)
        want = sheet_key(lv, scale, focus)
    if "sheet" in args:
        try:
            s = list(args["sheet"]) + [None]
            want = sheet_key(str(s[0]), int(s[1]), parse_hex(s[2]) if s[2] is not None else None)
        except (TypeError, ValueError, IndexError):
            raise RequestError("That Level or Scale isn't on this map.")
    if want is not None and want != screen.sheet:
        if not engine._valid_sheet(want, doc):
            raise RequestError("That Level or Scale isn't on this map.")
        if not screen.sight.sheet_allowed(want, doc):
            raise RequestError("That Level or Scale isn't open to players.")
        if screen.sight.everything:
            doc.show_sheet(want)
        else:
            screen.sheet = want
            screen.pan = screen.zoom = screen.center = None
            screen.selection.clear()
            screen.needs_snapshot = True
    elif screen.sight.everything:
        engine.dm_view = {"sheet": screen.sheet, "pan": screen.pan,
                          "zoom": screen.zoom, "center": screen.center}


def op_palette(engine, screen, args):
    """The Swatch Tool's palette picker (app.use_palette): the strip shows that palette.
    Only the strip changes: no hex looks different."""
    doc = engine.doc
    if doc.palette(args.get("id")) is None:
        raise RequestError("That palette isn't here.")
    before = len(engine._changes)
    doc.use_palette(args["id"])
    for _at, ch in engine._changes[before:]:
        ch.strip_only = True


def op_swatch(engine, screen, args):
    """What the Swatch Tool paints: a palette's swatch, Air, Void or a color."""
    doc = engine.doc
    if "special" in args:
        if args["special"] not in (AIR, VOID):
            raise RequestError("Unknown paint.")
        screen.fill, screen.link = args["special"], None
    elif "color" in args:
        screen.fill, screen.link = str(args["color"]), None
    else:
        pal = doc.palette(args.get("palette"))
        sw = next((s for s in pal.swatches if s.id == args.get("swatch")), None) if pal else None
        if sw is None:
            raise RequestError("That swatch isn't in its palette.")
        screen.fill, screen.link = sw.fill, (pal.id, sw.id)


def _default_paint(engine, screen):
    if screen.fill is None:
        doc = engine.doc
        first = doc.palette(doc.active_palette).swatches[0]
        screen.fill, screen.link = first.fill, (doc.active_palette, first.id)


def op_stroke_begin(engine, screen, args):
    """A press with the Swatch Tool (or, with `tool`, the Icon Tool or Erase, Stage 13):
    the start of one undo step, on hex `h`."""
    doc = engine.doc
    h = _hex_arg(args)
    tool = args.get("tool", "paint")
    if tool == "paint":
        _default_paint(engine, screen)
        label, kind, extra = "Paint", EDIT_PAINT, {}
    else:
        label, kind, extra = door_tools.stroke_setup(engine, screen, tool, args)
    if screen.stroke is not None:
        engine._end_stroke(screen)
    key = ("stroke", screen.id, next(engine._edit_numbers))
    doc.begin(label, merge_key=key, kind=kind)
    screen.stroke = dict(extra, last=h, key=key, label=label, kind=kind, open=True, tool=tool)
    engine._stroke_hex(screen, h)


def op_stroke_hex(engine, screen, args):
    """The stroke reached hex `h`: it and the hexes on the line from the last one."""
    doc = engine.doc
    stroke = screen.stroke
    if stroke is None:
        raise RequestError("No stroke is open.")
    h = _hex_arg(args)
    if not stroke.get("open", True):   # another screen's request ended its step
        doc.begin(stroke["label"], merge_key=stroke["key"], kind=stroke["kind"])
        stroke["open"] = True
    last = stroke["last"]
    for x in (hex_line(last, h) if h != last else [h]):
        engine._stroke_hex(screen, x)
    stroke["last"] = h


def op_stroke_end(engine, screen, args):
    if screen.stroke is not None:
        engine._end_stroke(screen)


def op_fill(engine, screen, args):
    """Shift+click with the Swatch Tool: fill from hex `h` (8.07), one undo step."""
    doc = engine.doc
    h = _hex_arg(args)
    _default_paint(engine, screen)
    if h in doc.view_set:
        doc.flood_fill(h, screen.fill, link=screen.link)


def op_undo(engine, screen, args):
    if engine.doc.rule_session_pending():
        raise RequestError("Undo and Redo wait until these rule changes are committed: "
                           "press Apply, or Close and choose.")
    if screen.stroke is not None:
        engine._end_stroke(screen)
    edit, note = engine.doc.undo_for(THE_DM.id)
    if note:
        out = {"note": note}
        if edit is not None:
            out["label"] = edit.label
        return out
    return edit.label if edit else None


def op_redo(engine, screen, args):
    if engine.doc.rule_session_pending():
        raise RequestError("Undo and Redo wait until these rule changes are committed: "
                           "press Apply, or Close and choose.")
    if screen.stroke is not None:
        engine._end_stroke(screen)
    edit = engine.doc.redo(actor=THE_DM.id)
    return edit.label if edit else None


def op_open(engine, screen, args):
    """File > Open Map... (12.11): the map at `path`, or the one picked in the system's
    Open window. The questions before losing changes are the screen's. Its answer:
    {"opened": True, "notice": the old screen's "Newer map" words, if any}, or None
    when no map was picked."""
    import os
    from .storage import MapFileError
    path = args.get("path")
    if path is None:
        if engine.native is None:
            raise RequestError("A file is needed.")
        start = os.path.dirname(engine.current_path) if engine.current_path else None
        path = engine.native.ask_open_path(start)
        if not path:
            return None
    try:
        notice = engine.load_path(str(path))
    except MapFileError as exc:
        raise RequestError(str(exc))
    out = {"opened": True}
    if notice:
        out["notice"] = notice
    return out


def op_new(engine, screen, args):
    """File > New Map (app.new_map): an empty map, Untitled."""
    engine.current_path = None
    engine.display_name = "Untitled"
    engine.doc.new_map()
    engine.dm_view = {"sheet": engine.doc.sheet.key, "pan": None, "zoom": None, "center": None}
    for s in engine.screens.values():
        s.selection.clear()
        s.pan = s.zoom = s.center = None
        s.sheet = engine._default_sheet_for(s.sight)
        s.needs_snapshot = True


def op_save(engine, screen, args):
    """File > Save, and Save As... with `as` (app.save, save_as, _write): {"saved": True,
    "note": "Saved <name>", "missing": photos it couldn't find} or {"saved": False} when
    the Save window was cancelled."""
    from .storage import MapFileError
    try:
        saved = engine.save(ask=bool(args.get("as")))
    except MapFileError as exc:
        raise RequestError(str(exc))
    if not saved:
        return {"saved": False}
    out = {"saved": True, "note": f"Saved {engine.display_name}"}
    if engine.last_missing:
        out["missing"] = engine.last_missing
    return out


def op_quit(engine, screen, args):
    """File > Quit (app.quit): the screen asked its questions; it closes its window, and
    the engine stops once the window has gone (or in a moment if it can't close)."""
    engine.quitting = True
    for s in list(engine.screens.values()):
        if s.is_player_view:
            s.closing = True
            engine._send(s, {"t": "close"})
    timer = threading.Timer(QUIT_WAIT, lambda: engine.post("stop"))
    timer.daemon = True
    timer.start()


def op_clear_paint(engine, screen, args):
    """Edit > Clear Paint, after the screen's question (app.clear_paint); with
    `dont_ask`, the question isn't asked again ("dont_ask", shared with the old
    screen; Help > Show Warnings Again turns it back on)."""
    if args.get("dont_ask"):
        skipped = engine.settings.get("dont_ask")
        skipped = list(skipped) if isinstance(skipped, list) else []
        if "clear_paint" not in skipped:
            engine.set_setting("dont_ask", skipped + ["clear_paint"])
    engine.doc.clear_paint()


def op_clear_selection(engine, screen, args):
    """Edit > Clear Selection (Esc): the screen's own selection."""
    screen.selection.clear()
    engine.doc.seal_history()


def op_select(engine, screen, args):
    """Select (12.15), as the old screen's map_view: `how` is "click" (a plain click:
    only this hex, or none if it was the only one; off the map, none), "toggle"
    (Ctrl+click), or "set" (Shift+drag's box and Ctrl+drag: `hexes`, added with `add`,
    `anchor` the hex clicked last). Each screen has its own selection. Its answer is the
    selection."""
    doc = engine.doc
    sel = screen.selection
    view = doc.view_set
    how = args.get("how")
    h = parse_hex(args["h"]) if args.get("h") is not None else None
    if how == "click":
        if h is not None and h in view:
            sel.click(h)
        else:
            sel.clear()
    elif how == "toggle":
        if h is not None and h in view:
            sel.toggle(h)
    elif how == "set":
        hexes = [parse_hex(x) for x in args.get("hexes") or ()]
        anchor = parse_hex(args["anchor"]) if args.get("anchor") is not None else None
        sel.set_many([x for x in hexes if x in view], add=bool(args.get("add")), anchor=anchor)
    else:
        raise RequestError("Not a way to select.")
    doc.seal_history()
    screen.sent_selection = engine.selection_of(screen)   # the answer carries it
    return screen.sent_selection


def op_setting(engine, screen, args):
    """Change one of the settings a screen may change (SCREEN_SETTABLE); every screen
    gets it, and the old screen reads it next time it starts."""
    key = args.get("key")
    if key not in SCREEN_SETTABLE:
        raise RequestError(f"Not a setting the screen changes: {key}")
    value = args.get("value")
    check = SETTING_CHECKS.get(key)
    if check is not None and not check(value):
        raise RequestError(f"Not a value for {key}.")
    if key == "theme" and value not in {t.id for t in engine.all_themes()}:
        raise RequestError("That theme isn't here.")
    engine.set_setting(key, value)
    if key == "images_other_scales":   # View > Show Images on Other Scales (8.16)
        engine.doc.images_other_scales = bool(value)


def _is_spot(d):
    """A floating panel's place as floating.Spot.to_dict writes it (and a size)."""
    return (isinstance(d, dict) and len(d) <= 6
            and all(isinstance(d.get(k), (int, float)) for k in ("x", "y"))
            and d.get("side", "left") in ("left", "right", "center")
            and d.get("anchor", "top") in ("top", "bottom")
            and all(isinstance(d[k], (int, float)) for k in ("w", "h") if k in d))


def _is_width(v):
    return v is None or (isinstance(v, (int, float)) and not isinstance(v, bool)
                         and 0 < v < 100000)


# What a screen may set each setting to (those not here: anything JSON); "theme" is
# checked against the themes there are (op_setting).
SETTING_CHECKS = {
    "theme": lambda v: isinstance(v, str) and 0 < len(v) < 200,
    "auto_expand": lambda v: isinstance(v, bool),
    "left_width": _is_width,
    "screen_left_collapsed": lambda v: isinstance(v, bool),
    "right_width": _is_width,
    "right_collapsed": lambda v: isinstance(v, bool),
    # Hex details' order and folds, its split and More (14.07), shared with the old screen.
    "details_sections": lambda v: isinstance(v, dict) and set(v) <= {"order", "folded"} and all(
        isinstance(x, list) and len(x) < 20 and all(isinstance(t, str) and len(t) < 40 for t in x)
        for x in v.values()),
    "details_split": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    and 0.0 <= v <= 1.0,
    "details_more": lambda v: isinstance(v, bool),
    "annotate_details": lambda v: isinstance(v, bool),
    "popouts": lambda v: isinstance(v, dict) and len(v) < 100 and all(
        isinstance(k, str) and isinstance(p, dict) and set(p) <= {"kind", "geometry"}
        and p.get("kind") in ("float", "window")
        and (p.get("geometry") is None or isinstance(p.get("geometry"), str))
        for k, p in v.items()),
    "annotate_toolbar": lambda v: v is None or (
        isinstance(v, dict) and set(v) <= {"x", "y", "collapsed", "width"}
        and all(isinstance(v.get(k, 0), (int, float)) and not isinstance(v.get(k, 0), bool)
                for k in ("x", "y"))
        and isinstance(v.get("collapsed", False), bool) and _is_width(v.get("width"))),
    "floating": lambda v: isinstance(v, dict) and len(v) < 200 and all(
        isinstance(k, str) and len(k) < 100 and _is_spot(d) for k, d in v.items()),
    "stashed": lambda v: isinstance(v, list) and len(v) < 200 and all(
        isinstance(k, str) and len(k) < 100 for k in v),
    "section_order": lambda v: isinstance(v, list) and len(v) < 100 and all(
        isinstance(k, str) and len(k) < 100 for k in v),
    "folded_descriptions": lambda v: isinstance(v, list) and len(v) < 200 and all(
        isinstance(k, str) and len(k) < 100 for k in v),
    "hover_visible": lambda v: isinstance(v, bool),
    "hover_position": lambda v: v is None or _is_spot(v),
    "hover_docked": lambda v: isinstance(v, bool),
    "hover_folds": lambda v: isinstance(v, list) and all(
        k in ("coords", "routes", "portals", "tags", "icons") for k in v),
    "screen_card_folds": lambda v: isinstance(v, list) and all(k in ("tags", "icons") for k in v),
    "hover_crossing": lambda v: isinstance(v, bool),
    "hover_bordering": lambda v: isinstance(v, bool),
    "hover_endpoints": lambda v: isinstance(v, bool),
    "editor_plain": lambda v: isinstance(v, bool),
    "collapsed_sections": lambda v: isinstance(v, list) and len(v) < 100 and all(
        isinstance(k, str) and len(k) < 100 for k in v),
    "elevation_shading": lambda v: isinstance(v, bool),
    "shadow_light": lambda v: not isinstance(v, bool) and v in _SHADING_LIGHTS,
    "shadow_width": lambda v: v in ("grows", "same"),
    "tree_shadows": lambda v: isinstance(v, bool),
    "tree_shading": lambda v: v in ("same", "unique"),
    "tree_light": lambda v: not isinstance(v, bool) and v in _SHADING_LIGHTS,
    "tree_width": lambda v: v in ("grows", "same"),
}


def op_routes(engine, screen, args):
    """The screen's zoom settled at `size`: its routes, drawn at that size, follow."""
    try:
        size = float(args["size"])
    except (KeyError, TypeError, ValueError):
        raise RequestError("Invalid route size.")
    if not math.isfinite(size) or size <= 0 or size > 500:
        raise RequestError("Invalid route size.")
    if size != screen.route_size:
        screen.route_size = round(size, 3)
        screen.routes_wanted = True


def op_window(engine, screen, args):
    """The app window's size and whether it is maximized, kept for next time in the
    new screen's own settings keys (12.02)."""
    size = args.get("size")
    if isinstance(size, list) and len(size) == 2:
        engine.settings.set("screen_window_size", [max(1, int(v)) for v in size])
    if "zoomed" in args:
        engine.settings.set("screen_window_zoomed", bool(args["zoomed"]))
    engine.settings.save()


def _note(text):
    return {"note": text}


def op_level_step(engine, screen, args):
    """Z / X: down or up one Level (app.step_level); it only changes the view."""
    doc = engine.doc_for(screen)
    try:
        delta = int(args.get("delta", 1))
    except (TypeError, ValueError):
        raise RequestError("Invalid Level step.")
    if screen.stroke is not None:
        engine._end_stroke(screen)
    if not screen.sight.everything:
        levels = [lv for lv in doc.levels if screen.sight.level(lv.id, doc)]
        ids = [lv.id for lv in levels]
        cur_lid, cur_sc, cur_focus = key_parts(screen.sheet)
        if cur_lid not in ids:
            return None
        i = ids.index(cur_lid) + delta
        if not 0 <= i < len(ids):
            if len(ids) == 1:
                return _note("This map has one open Level.")
            return _note("Already on the bottom Level." if delta > 0 else
                         "Already on the top Level.")
        want = sheet_key(ids[i], cur_sc, cur_focus)
        if not engine._valid_sheet(want, doc):
            want = engine._default_sheet_for(screen.sight, doc)
        screen.sheet = want
        screen.pan = screen.zoom = screen.center = None
        screen.selection.clear()
        screen.needs_snapshot = True
        return None
    if doc.step_level(delta) is None:
        if len(doc.levels) == 1:
            return _note("This map has one Level. Add more in the Layers section.")
        return _note("Already on the bottom Level." if delta > 0 else
                     "Already on the top Level.")
    return None


def op_level_show(engine, screen, args):
    """The Level control: put a Level on screen, at the Scale and place on screen."""
    doc = engine.doc_for(screen)
    lid = args.get("level")
    if not isinstance(lid, str) or doc.level(lid) is None:
        raise RequestError("That Level isn't on this map.")
    if not screen.sight.level(lid, doc):
        raise RequestError("That Level isn't open to players.")
    if not screen.sight.everything:
        _lid, cur_sc, cur_focus = key_parts(screen.sheet)
        want = sheet_key(args["level"], cur_sc, cur_focus)
        if not engine._valid_sheet(want, doc):
            want = sheet_key(args["level"], doc.top_scale, None)
        if want != screen.sheet:
            screen.sheet = want
            screen.pan = screen.zoom = screen.center = None
            screen.selection.clear()
            screen.needs_snapshot = True
        return None
    doc.show_level(args["level"])


def op_level_ghost(engine, screen, args):
    """G, Show Other Levels (app.toggle_others)."""
    doc = engine.doc
    what, lids = doc.toggle_other_levels()
    names = ", ".join(doc.level(lid).name for lid in lids)
    if what == "alone":
        return _note("This map has one Level. Add another in the Layers section to show it here.")
    if what == "hidden":
        return _note(f"Other Levels hidden ({names}). Press again to bring them back.")
    if what == "back":
        return _note(f"Showing {names} again.")
    return _note(f"Showing {names} at {doc.view_of(lids[0]).opacity}%. Set how strongly in "
                 "the Layers section.")


def op_scale_dive(engine, screen, args):
    """Alt+click, or Next smaller Scale at the selected hex (app.dive_at): below the
    base, the hex's small hexes and those around; the base and the Scales above shown
    whole, with the view on the hex's small hexes."""
    doc = engine.doc_for(screen)
    if not screen.sight.everything:
        cur_lid, cur_sc, _cur_focus = key_parts(screen.sheet)
        with doc.on_sheet(screen.sheet):
            h = screen.selection.anchor if args.get("h") is None else _hex_arg(args)
            if h is None or h not in doc.view_set or not screen.sight.hex(screen.sheet, h, doc):
                return None
            if cur_sc >= doc.bottom_scale:
                return _note(f"{doc.scale_name(cur_sc)} is the smallest Scale.")
            next_sc = cur_sc + 1
            if not screen.sight.scale(next_sc, doc):
                raise RequestError("That Scale isn't open to players.")
            big = doc.scale_name(cur_sc)
            focus = h if next_sc > 0 else None
            if next_sc <= 0:
                screen.fit_to = doc.small_hexes(cur_sc, h, next_sc)
            screen.sheet = sheet_key(cur_lid, next_sc, focus)
            screen.pan = screen.zoom = screen.center = None
            screen.selection.clear()
            screen.needs_snapshot = True
            return _note(f"{doc.scale_name(next_sc)}: the {big} hex ({h[0]}, {h[1]}).")
    if args.get("h") is None:
        h = screen.selection.anchor
    else:
        h = _hex_arg(args)
    if h is None or h not in doc.view_set:
        return None
    if doc.sheet.scale >= doc.bottom_scale:
        return _note(f"{doc.scale_name()} is the smallest Scale. Add a smaller one in the "
                     "Layers section.")
    if not screen.sight.scale(doc.sheet.scale + 1, doc):
        raise RequestError("That Scale isn't open to players.")
    if screen.stroke is not None:
        engine._end_stroke(screen)
    big = doc.scale_name()
    if doc.sheet.scale + 1 <= 0:
        screen.fit_to = doc.small_hexes(doc.sheet.scale, h, doc.sheet.scale + 1)
    doc.dive(h)
    screen.selection.clear()
    shown = doc.sheet.scale > 0 and not doc.hide_around
    around = ", with the hexes around it dimmed" if shown else ""
    key = engine.key_name("scale.up") or "Back up"
    return _note(f"{doc.scale_name()}: the {big} hex ({h[0]}, {h[1]}){around}. {key} goes back up.")


def op_scale_up(engine, screen, args):
    """B: back up one Scale, landing on the big hex the view was in (below the base) or
    the one holding the selected hex (from a Scale shown whole) (app.scale_up)."""
    doc = engine.doc_for(screen)
    if not screen.sight.everything:
        cur_lid, cur_sc, cur_focus = key_parts(screen.sheet)
        if cur_sc <= doc.top_scale:
            return _note("Already on the top Scale. Alt+click a hex to see it smaller.")
        prev_sc = cur_sc - 1
        if not screen.sight.scale(prev_sc, doc):
            raise RequestError("That Scale isn't open to players.")
        parent_focus = doc.owner(prev_sc, cur_focus) if prev_sc > 0 and cur_focus is not None else None
        h = cur_focus
        anchor = screen.selection.anchor
        if cur_sc <= 0 and anchor is not None:
            h = doc.owner(cur_sc, anchor)
        screen.sheet = sheet_key(cur_lid, prev_sc, parent_focus)
        screen.pan = screen.zoom = screen.center = None
        screen.selection.clear()
        with doc.on_sheet(screen.sheet):
            if h is not None and h in doc.view_set:
                screen.land = h
        screen.needs_snapshot = True
        return None
    if doc.sheet.scale <= doc.top_scale:
        return _note("Already on the top Scale. Alt+click a hex to see it smaller.")
    if not screen.sight.scale(doc.sheet.scale - 1, doc):
        raise RequestError("That Scale isn't open to players.")
    if screen.stroke is not None:
        engine._end_stroke(screen)
    h = doc.sheet.focus
    anchor = screen.selection.anchor
    if doc.sheet.scale <= 0 and anchor is not None:
        h = doc.owner(doc.sheet.scale, anchor)
    doc.scale_up()
    screen.selection.clear()
    if h is not None and h in doc.view_set:
        screen.selection.set_many({h}, anchor=h)
        screen.land = h
    return None


def op_scale_show(engine, screen, args):
    """A breadcrumb or the Scales list: Scale k (app.show_scale)."""
    doc = engine.doc_for(screen)
    try:
        k = int(args["scale"])
    except (KeyError, TypeError, ValueError):
        raise RequestError("That Scale isn't on this map.")
    if not screen.sight.everything:
        if not doc.has_scale(k):
            raise RequestError("That Scale isn't on this map.")
        if not screen.sight.scale(k, doc):
            raise RequestError("That Scale isn't open to players.")
        cur_lid, cur_sc, cur_focus = key_parts(screen.sheet)
        if k == cur_sc:
            return None
        if k <= 0:
            screen.sheet = sheet_key(cur_lid, k, None)
            screen.pan = screen.zoom = screen.center = None
            screen.selection.clear()
            screen.needs_snapshot = True
        elif k < cur_sc:
            focus = cur_focus
            cur = cur_sc
            while cur > k and focus is not None:
                focus = doc.owner(cur, focus)
                cur -= 1
            screen.sheet = sheet_key(cur_lid, k, focus)
            screen.pan = screen.zoom = screen.center = None
            screen.selection.clear()
            screen.needs_snapshot = True
        else:
            return _note("Alt+click a hex to see it at the next smaller Scale.")
        return None
    while k < doc.sheet.scale:
        before = doc.sheet.scale
        op_scale_up(engine, screen, {})
        if doc.sheet.scale == before:
            break
    if doc.sheet.scale < k <= 0:
        anchor = screen.selection.anchor
        if anchor is not None:
            screen.fit_to = doc.small_hexes(doc.sheet.scale, anchor, k)
        doc.show_sheet(sheet_key(doc.sheet.level, k))
        screen.selection.clear()
    elif k > doc.sheet.scale:
        return _note("Alt+click a hex to see it at the next smaller Scale.")
    return None


def op_hover(engine, screen, args):
    """The pointer is on hex `h` (or off the map): what the hover window and the status
    bar say about it (describe.for_screen, the old screen's words), on the screen's
    Level and Scale, for what its person may see."""
    from . import describe
    doc = engine.doc_for(screen)
    h = args.get("h")
    h = parse_hex(h) if h is not None else None
    with doc.on_sheet(screen.sheet):
        if h is not None and (h not in doc.view_set or not screen.sight.hex(screen.sheet, h, doc)):
            h = None
        s = engine.settings
        kinds = {k for k in ("crossing", "bordering", "endpoints") if s.get(f"hover_{k}")}
        got = describe.for_screen(doc, h, kinds, screen.selection.anchor, sight=screen.sight)
    got["h"] = list(h) if h is not None else None
    return got


def op_portal_go(engine, screen, args):
    """A portal line in the hover window clicked (app.follow_link): the far end's Level
    (and Scale) on screen, the hex there selected and in the middle."""
    from . import describe
    doc = engine.doc_for(screen)
    try:
        (lid, scale), h = args["end"]
        layer, h = (str(lid), int(scale)), parse_hex(h)
    except (KeyError, TypeError, ValueError):
        raise RequestError("Not a portal's end.")
    if doc.level(layer[0]) is None or not doc.has_scale(layer[1]):
        return _note("That portal leads to a Level or Scale that no longer exists.")
    if not screen.sight.everything:
        if screen.sight.hides_kind("portals", doc):
            raise RequestError("Portals are hidden from players.")
        if not (screen.sight.level(layer[0], doc) and screen.sight.scale(layer[1], doc)):
            raise RequestError("That Level or Scale isn't open to players.")
        vdoc = doc.for_sight(screen.sight)
        with doc.on_sheet(screen.sheet):
            cur_cells = list(doc.cells)
        if not any(
            screen.sight.hex(screen.sheet, hh, doc)
            and any(l.end == (layer, h) and l.can_go for l in vdoc.links(hh))
            for hh in cur_cells
        ):
            raise RequestError("That portal isn't open to players.")
    if screen.stroke is not None:
        engine._end_stroke(screen)
    key = doc.sheet_key_for(layer, h)
    if not screen.sight.sheet_allowed(key, doc):
        raise RequestError("That Level or Scale isn't open to players.")
    with doc.on_sheet(key):
        in_view = h in doc.view_set
        out = _note(f"Went through the portal to {describe.link_text(doc, (layer, h))}.")
    if screen.sight.everything:
        if key != doc.sheet.key:
            doc.show_sheet(key)
            screen.land = h
        screen.selection.clear()
        if in_view:
            screen.selection.set_many({h}, anchor=h)
            out["center"] = list(h)
    else:
        if key != screen.sheet:
            screen.sheet = key
            screen.pan = screen.zoom = screen.center = None
            screen.land = h
            screen.needs_snapshot = True
        screen.selection.clear()
        if in_view:
            out["center"] = list(h)
    return out


def op_player_view_window(engine, screen, args):
    """Open or close the local Player View Window (16.02)."""
    want_open = bool(args.get("open", True))
    if want_open:
        already = any(s.is_player_view and s.conn is not None and not s.closing
                      for s in engine.screens.values())
        if not already and engine.on_open_player_view is not None:
            engine.on_open_player_view()
            return {"open": True, "launched": True}
        return {"open": True, "launched": False, "url": "player.html"}
    for s in list(engine.screens.values()):
        if s.is_player_view:
            s.closing = True
            engine._send(s, {"t": "close"})
    return {"open": False}


def op_player_view_lock(engine, screen, args):
    """Lock or unlock the Player View Window's view following (16.02)."""
    locked = bool(args.get("locked"))
    engine.player_view_locked = locked
    if not locked and engine.dm_view is not None:
        dm_v = engine.dm_view
        for s in engine.screens.values():
            if not s.is_player_view or s.conn is None or s.closing:
                continue
            pdoc = engine.doc_for(s)
            if (engine._valid_sheet(dm_v["sheet"], pdoc)
                    and s.sight.sheet_allowed(dm_v["sheet"], pdoc)):
                if s.sheet != dm_v["sheet"]:
                    s.sheet = dm_v["sheet"]
                    s.pan = dm_v["pan"]
                    s.zoom = dm_v["zoom"]
                    s.center = dm_v["center"]
                    s.needs_snapshot = True
                else:
                    s.pan = dm_v["pan"]
                    s.zoom = dm_v["zoom"]
                    s.center = dm_v["center"]
                    s.follow_dirty = True
    return {"locked": engine.player_view_locked}


def op_hold(engine, screen, args):
    """Turn Hold on or off (16.05)."""
    return engine.set_hold(args.get("on"))


def op_hold_release(engine, screen, args):
    """Release held changes to players (16.05)."""
    return engine.release_hold()


def op_ping(engine, screen, args):
    """Nothing: an answer to show the engine is there (and for the tests)."""
    echo = args.get("echo")
    if echo is None or isinstance(echo, (bool, int, float)) or (isinstance(echo, str) and len(echo) <= 128):
        return echo
    return None


OPS = {
    "view": op_view,
    "swatch": op_swatch,
    "palette": op_palette,
    "stroke.begin": op_stroke_begin,
    "stroke.hex": op_stroke_hex,
    "stroke.end": op_stroke_end,
    "fill": op_fill,
    "undo": op_undo,
    "redo": op_redo,
    "open": op_open,
    "new": op_new,
    "save": op_save,
    "quit": op_quit,
    "clear_paint": op_clear_paint,
    "selection.clear": op_clear_selection,
    "select": op_select,
    "hover": op_hover,
    "portal.go": op_portal_go,
    "window": op_window,
    "setting": op_setting,
    "routes": op_routes,
    "level.step": op_level_step,
    "level.show": op_level_show,
    "level.ghost": op_level_ghost,
    "scale.dive": op_scale_dive,
    "scale.up": op_scale_up,
    "scale.show": op_scale_show,
    "player_view.window": op_player_view_window,
    "player_view.lock": op_player_view_lock,
    "hold": op_hold,
    "hold.release": op_hold_release,
    "ping": op_ping,
    **door_tools.OPS,
    **door_layers.OPS,   # the left panel's Layers and Scales (14.03)
    **door_tags.OPS,     # Tags, Tag priority and the tag windows (14.05)
    **door_icons.OPS,    # the Icons section's Link icon to tag (14.06)
    **door_details.OPS,  # Hex details (14.07)
    **door_modes.OPS,    # the modes and Showcase's card (14.09)
    # Gemini's pieces (Stage 14b): Find, and image layers' handles and crop mode.
    **door_find.OPS,
    **door_images.OPS,
    **door_pillow.OPS,   # the offer to install Pillow (14b)
    **door_help.OPS,     # Help menu windows and actions (15.02)
    **door_shortcuts.OPS,  # Edit > Shortcuts... (15.03)
    **door_shading.OPS,    # View > Elevation Shading... (15.04)
    **door_themes.OPS,     # View > Theme > Edit Themes... (15.05)
    **door_naming.OPS,     # Edit > Placeholder Names... (15.06)
    **door_rules.OPS,      # Edit > Auto-tag Rules... (15.07, 15.08)
    **door_editor.OPS,     # The icon editor (15.09, 15.10, 15.12, 15.14)
    **door_palettes.OPS,   # Edit > Palettes... (15.10)
    **door_icon_palettes.OPS,  # Edit > Icon Palettes... (15.12)
    **door_route_palettes.OPS,  # Edit > Route Palettes... (15.13)
    **door_export.OPS,          # File > Export Image... (15.15)
    **door_playerview.OPS,      # Edit > Players' View... (16.03)
    **door_tokens.OPS,          # Tokens & File > Clear Player Layer... (16.04)
}

