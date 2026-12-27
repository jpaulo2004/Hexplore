"""Hosting, tunnel, join requests, and player session manager (16.07–16.09)."""

import json
import os
import secrets
import threading
import time

from hexmap.icons import Icon
from hexmap.looks import key_parts, parse_hex
from hexmap.model import TagError
from hexmap.sheets import sheet_key
from hexmap.visibility import PLAYER, Person

from .characters import MAX_PENDING_CHARS, plain_text
from .players_door import PlayersDoor
from .tunnel import QuickTunnel, TunnelError

MAX_PENDING = 24
MAX_PENDING_EACH = 3        # join requests waiting from one address
MAX_DENIALS = 3             # after these, an address can't ask again for BLOCK_SECONDS
BLOCK_SECONDS = 600.0
MAX_CHAT_LEN = 500
MAX_CHAT_KEPT = 2000        # chat lines kept in the map, and whispers kept while hosting


class HostManager:
    """Owns PlayersDoor, QuickTunnel, pending join requests, and joined player sessions."""

    def __init__(self, api):
        self.api = api
        self.engine = api.engine
        self.door = None
        self.tunnel = None
        self.same_house = False
        self.internet = False
        self.tunnel_error = None
        self._lock = threading.RLock()
        self._sent_state = None
        self._state_seq = 0
        # 16.09: join requests & authenticated per-tab sessions
        self.pending = {}       # req_id -> {"id", "name", "conn", "created"}
        self.sessions = {}      # key -> {"key", "name", "person", "removed", "conns"}
        self.dm_notices = []    # queued short status-bar notices for DM
        self._req_seq = 0
        self.max_pending_each = MAX_PENDING_EACH
        self.denials = {}       # address -> [when the DM said no, ...]
        # 16.11: player-made character requests & per-player notices
        self.pending_chars = {}  # req_id -> {"id", "player", "name", "look", "picName", "created"}
        self.player_notices = {}  # player_name -> [text, ...]
        self._char_seq = 0
        # 16.12: per-screen chat, pings, look-here queues
        self.pending_chat = {}       # screen_id -> [entry, ...]
        self.pending_pings = {}      # screen_id -> [ping, ...]
        self.pending_look_here = {}  # screen_id -> follow dict
        self._chat_seq = 0
        # The map keeps chat from earlier runs: this run's ids must never repeat one.
        self._chat_run = secrets.token_hex(4)
        # Whispers between two players, for their pages when they load again: never saved,
        # never shown to the DM. "after" is the saved line each came after.
        self.whispers = []
        self._chat_n = None     # lines in the map's chat when it was last looked at
        self._ping_seq = 0
        # 16.13: debounced autosave while hosting
        env_delay = os.environ.get("HEXPLORE_TEST_AUTOSAVE_SEC")
        self.autosave_delay = float(env_delay) if env_delay else 3.0
        self._autosave_timer = None
        self._save_failed = False
        self.theme = None       # the DM's colors, for the page a player waits on

    @property
    def hosting(self):
        return self.door is not None

    def _names(self):
        """The names players may have, as the DM's list is now (Hold doesn't keep it back:
        someone taken off it is out at once)."""
        return list(self.engine.doc.player_view.get("players") or ())

    def _check_chat(self):
        """Chat that changed other than by a new line (File > Clear Player Layer..., and its
        undo) is shown afresh on every page."""
        n = len(self.engine.doc.player_layer.chat or ())
        before, self._chat_n = self._chat_n, n
        if before is None or n == before:
            return
        if n == 0:
            self.whispers.clear()
        for s in self.engine.screens.values():
            if s.sight.everything or not s.is_player_view:
                s.needs_snapshot = True

    def available_names(self):
        with self._lock:
            return self._avail_locked()

    def check_names(self):
        """Drop players whose name has left the list: removed or renamed in Players' View,
        or another map was opened. (Before each round of messages to the screens.)"""
        self._check_chat()
        self.theme = self.engine.theme_messages()[0]
        with self._lock:
            if not self.sessions:
                return
            names = set(self._names())
            gone = [s["name"] for s in self.sessions.values() if s["name"] not in names]
        for name in gone:
            self.remove_player(name, "Your name is no longer on this game's players list.")

    def state(self):
        d = self.door
        with self._lock:
            pending_list = [
                {"id": p["id"], "name": p["name"]}
                for p in self.pending.values()
            ]
            players_list = [
                {
                    "name": s["name"],
                    "role": "player",
                    "connected": len(s["conns"]) > 0,
                }
                for s in self.sessions.values() if not s["removed"]
            ]
            chars_list = [
                {
                    "id": c["id"],
                    "player": c["player"],
                    "name": c["name"],
                    "look": c["look"],
                    "picName": c["picName"],
                }
                for c in self.pending_chars.values()
            ]
        return {
            "hosting": d is not None,
            "sameHouse": bool(self.same_house),
            "internet": bool(self.internet),
            "localUrl": d.local_url if d else None,
            "sameHouseUrl": d.same_house_url if (d and self.same_house) else None,
            "internetUrl": d.tunnel_url if (d and self.internet) else None,
            "port": d.port if d else None,
            "lanIp": d.lan_ip if d else None,
            "tunnelError": self.tunnel_error,
            "pending": pending_list,
            "players": players_list,
            "characters": chars_list,
            "seq": self._state_seq,
        }

    def pop_notices(self):
        with self._lock:
            out, self.dm_notices = self.dm_notices, []
        return out

    def pop_player_notices(self, player_name):
        with self._lock:
            return self.player_notices.pop(player_name, [])

    def has_player_notice(self, player_name):
        with self._lock:
            return bool(self.player_notices.get(player_name))

    # ------------------------------------------------------------ player-made characters (16.11)
    def submit_character(self, player_name, char_name, icon, pic_name, keep_picture=None):
        with self._lock:
            if len(self.pending_chars) >= MAX_PENDING_CHARS:
                return False, "Too many characters are waiting for approval."
            mine = sum(1 for c in self.pending_chars.values() if c["player"] == player_name)
            if mine >= 5:
                return False, "You already have several characters waiting for approval."
            if keep_picture is not None:   # nothing is written for one that isn't taken
                keep_picture()
            self._char_seq += 1
            cid = f"char-{self._char_seq}"
            self.pending_chars[cid] = {
                "id": cid,
                "player": player_name,
                "name": char_name,
                "look": icon.to_dict(),
                "picName": pic_name,
                "created": time.monotonic(),
            }
            self.dm_notices.append(f"{player_name} made a character")
            self._state_seq += 1
        return True, {"id": cid, "name": char_name}

    def approve_character(self, req_id, hex_coords=None, dm_screen=None):
        with self._lock:
            req = self.pending_chars.get(req_id)
            if req is None:
                return False, "That character request is no longer waiting."
        doc = self.engine.doc
        if hex_coords is not None:
            try:
                h = (int(hex_coords[0]), int(hex_coords[1]))
            except (TypeError, ValueError, IndexError):
                return False, "Invalid hex coordinate."
            if h not in doc.view_set:
                return False, "Drop the character on a hex of the map."
        else:
            anchor = dm_screen.selection.anchor if dm_screen is not None else None
            if anchor is not None and anchor in doc.view_set:
                h = anchor
            elif doc.view_order:
                h = doc.view_order[len(doc.view_order) // 2]
            else:
                h = (0, 0)
        icon = Icon.from_dict(req["look"])
        try:
            tid = doc.place_token(
                name=req["name"],
                icon=icon,
                h=h,
                owners=[req["player"]],
                everyone=False,
            )
        except TagError as exc:
            return False, str(exc)
        self.engine.hold_shows.add(tid)   # their player sees it at once, during Hold too
        with self._lock:
            self.pending_chars.pop(req_id, None)
            self.player_notices.setdefault(req["player"], []).append(
                f"Your character '{req['name']}' was approved."
            )
            self._state_seq += 1
        return True, {"tokenId": tid, "state": self.state()}

    def deny_character(self, req_id):
        with self._lock:
            req = self.pending_chars.pop(req_id, None)
            if req is None:
                return False, "That character request is no longer waiting."
            self.player_notices.setdefault(req["player"], []).append(
                f"Your character '{req['name']}' was declined."
            )
            self._state_seq += 1
        return True, self.state()

    # ------------------------------------------------------------ chat, whispers, pings, look here (16.12)
    def chat_snapshot_for(self, screen):
        doc = self.engine.doc_for(screen)
        saved = [m for m in doc.player_layer.chat or () if isinstance(m, dict)]
        if screen.sight.everything:
            return [dict(m) for m in saved]
        pname = screen.person.name
        with self._lock:
            mine = [w for w in self.whispers if pname in (w["sender"], w["to"])]
        ids = {m.get("id") for m in saved}
        after = {}
        for w in mine:
            after.setdefault(w["after"] if w["after"] in ids else None, []).append(
                {k: v for k, v in w.items() if k != "after"})
        out = after.get(None, [])
        for m in saved:
            if m.get("to") is None or pname in (m.get("sender"), m.get("to")):
                out.append(dict(m))
            out.extend(after.get(m.get("id"), ()))
        return out

    def send_chat(self, screen, text, to=None):
        if not isinstance(text, str):
            return False, "Message text is required."
        clean = plain_text(text)
        if not clean:
            return False, "Enter a message to send."
        if len(clean) > MAX_CHAT_LEN:
            return False, f"Messages can be at most {MAX_CHAT_LEN} characters."
        sender = "DM" if screen.sight.everything else screen.person.name
        if to is not None and not isinstance(to, str):
            return False, "Choose someone in the game to whisper to."
        target = None if to in (None, "", "all", "Everyone") else to.strip()
        if target is not None and len(target) > 120:
            return False, "Choose someone in the game to whisper to."
        doc = self.engine.doc
        if target is not None:
            valid_players = set(doc.player_view.get("players") or ())
            if target != "DM" and target not in valid_players:
                return False, "Choose someone in the game to whisper to."
            if target == sender:
                return False, "Choose someone else to whisper to."
        is_saved = (sender == "DM" or target in (None, "DM"))
        with self._lock:
            self._chat_seq += 1
            entry = {
                "id": f"chat-{self._chat_run}-{self._chat_seq}",
                "sender": sender,
                "to": target,
                "text": clean,
                "ephemeral": not is_saved,
            }
            if is_saved:
                saved_entry = {
                    "id": entry["id"],
                    "sender": sender,
                    "to": target,
                    "text": clean,
                }
                doc.player_layer.chat.append(saved_entry)
                del doc.player_layer.chat[:-MAX_CHAT_KEPT]
                self._chat_n = len(doc.player_layer.chat)
                doc._untracked_dirty = True
                if self.engine.hold and self.engine.released_doc is not None:
                    self.engine.released_doc.player_layer.chat.append(dict(saved_entry))
                self._schedule_autosave()
            else:
                last = doc.player_layer.chat[-1] if doc.player_layer.chat else None
                self.whispers.append(dict(entry, after=last.get("id")
                                          if isinstance(last, dict) else None))
                del self.whispers[:-MAX_CHAT_KEPT]
            for s in self.engine.screens.values():
                if not s.sight.everything and s.is_player_view:
                    continue
                if s.conn is None and s.from_players_door:
                    continue   # they get it all when they are back
                if target is None:
                    self.pending_chat.setdefault(s.id, []).append(dict(entry))
                elif s.sight.everything:
                    # Player-to-player whispers are NEVER shown or sent to the DM.
                    if is_saved and ("DM" in (sender, target)):
                        self.pending_chat.setdefault(s.id, []).append(dict(entry))
                else:
                    pname = s.person.name
                    if pname in (sender, target):
                        self.pending_chat.setdefault(s.id, []).append(dict(entry))
        return True, {"id": entry["id"], "ephemeral": not is_saved}

    def send_ping(self, screen, h_arg):
        try:
            h = parse_hex(h_arg)
        except Exception:
            return False, "Click a hex on the map to ping it."
        doc = self.engine.doc_for(screen)
        sheet = screen.sheet
        with doc.on_sheet(sheet):
            in_view = h in doc.view_set
        if not in_view or not screen.sight.hex(sheet, h, doc):
            return False, "That hex isn't visible here."
        who = "DM" if screen.sight.everything else screen.person.name
        with self._lock:
            self._ping_seq += 1
            ping = {"id": f"ping-{self._ping_seq}", "h": [h[0], h[1]], "who": who}
            for s in self.engine.screens.values():
                if not s.sight.everything and s.is_player_view:
                    continue
                if s.sheet != sheet or (s.conn is None and s.from_players_door):
                    continue
                sdoc = self.engine.doc_for(s)
                with sdoc.on_sheet(sheet):
                    s_in = h in sdoc.view_set
                if not s_in:
                    continue
                if s.sight.everything or s.sight.hex(sheet, h, sdoc):
                    self.pending_pings.setdefault(s.id, []).append(dict(ping))
        return True, ping

    def look_here(self, dm_screen, args=None):
        args = args or {}
        if "sheet" in args and args["sheet"] is not None:
            s_arg = list(args["sheet"]) + [None]
            target_sheet = sheet_key(
                s_arg[0], int(s_arg[1]), parse_hex(s_arg[2]) if s_arg[2] is not None else None,
            )
        else:
            target_sheet = dm_screen.sheet
        if not self.engine._valid_sheet(target_sheet, self.engine.doc):
            return False, "Invalid sheet."
        pan = ([float(v) for v in args["pan"]][:2]
               if args.get("pan") is not None else dm_screen.pan)
        zoom = float(args["zoom"]) if args.get("zoom") is not None else dm_screen.zoom
        center = ([float(v) for v in args["center"]][:2]
                  if args.get("center") is not None else dm_screen.center)
        if center is None and self.engine.dm_view is not None and self.engine.dm_view["sheet"] == target_sheet:
            center = self.engine.dm_view["center"]
            zoom = zoom if zoom is not None else self.engine.dm_view["zoom"]
            pan = pan if pan is not None else self.engine.dm_view["pan"]
        follow = {"sheet": list(target_sheet), "pan": pan, "zoom": zoom, "center": center}
        moved = 0
        with self._lock:
            for s in self.engine.screens.values():
                if s.sight.everything or s.is_player_view:
                    continue
                sdoc = self.engine.doc_for(s)
                if not (self.engine._valid_sheet(target_sheet, sdoc)
                        and s.sight.sheet_allowed(target_sheet, sdoc)):
                    continue
                if s.sheet != target_sheet:
                    s.sheet = target_sheet
                    s.selection.clear()
                    s.needs_snapshot = True
                s.pan = list(pan) if pan is not None else None
                s.zoom = zoom
                s.center = list(center) if center is not None else None
                self.pending_look_here[s.id] = dict(follow)
                if s.conn is not None and not s.closing:
                    moved += 1
        return True, {"moved": moved}

    def pop_screen_events(self, screen_id, clear_chat=False):
        with self._lock:
            chat = [] if clear_chat else self.pending_chat.pop(screen_id, [])
            if clear_chat:
                self.pending_chat.pop(screen_id, None)
            pings = self.pending_pings.pop(screen_id, [])
            look = self.pending_look_here.pop(screen_id, None)
        return chat, pings, look

    def has_screen_events(self, screen_id):
        with self._lock:
            return bool(
                self.pending_chat.get(screen_id)
                or self.pending_pings.get(screen_id)
                or self.pending_look_here.get(screen_id)
            )

    def here_list(self):
        with self._lock:
            players = [
                {
                    "name": s["name"],
                    "role": "player",
                    "connected": len(s["conns"]) > 0,
                }
                for s in self.sessions.values() if not s["removed"]
            ]
        return [{"name": "DM", "role": "dm", "connected": True}] + players

    def _wake_engine(self):
        try:
            self.engine.post("call_soon", lambda _e: None)
        except Exception:
            pass

    # ------------------------------------------------------------ join & sessions (16.09)
    def lookup_session(self, key):
        if not key or not isinstance(key, str):
            return None
        allowed_names = set(self._names())
        with self._lock:
            sess = self.sessions.get(key)
            if sess is None or sess["removed"] or sess["name"] not in allowed_names:
                return None
            return sess

    def authenticate(self, key, conn):
        if not key or not isinstance(key, str):
            return None
        allowed_names = set(self._names())
        with self._lock:
            if self.door is None:
                return None
            sess = self.sessions.get(key)
            if sess is None or sess["removed"] or sess["name"] not in allowed_names:
                return None
            sess["conns"].add(conn)
            person = sess["person"]
            self._state_seq += 1
        self._wake_engine()
        return {"key": key, "name": sess["name"], "person": person}

    def request_join(self, conn, name):
        if not isinstance(name, str):
            return False, "Pick your name from the list."
        name = name.strip()
        if not name or len(name) > 120:
            return False, "Pick your name from the list."
        if name not in self._names():
            return False, "That name is not on this game's players list."
        with self._lock:
            if self.door is None:
                return False, "Hosting has stopped."
            if any(p["conn"] is conn and p["name"] == name for p in self.pending.values()):
                return True, name   # already asked: the DM isn't told again
            address = getattr(conn, "address", None)
            if self._blocked_locked(address):
                return False, "The DM said no several times. Try again later."
            # Cancel any prior pending request from this same connection.
            for rid in [k for k, v in self.pending.items() if v["conn"] is conn]:
                del self.pending[rid]
            if any(s["name"] == name and not s["removed"] for s in self.sessions.values()):
                return False, f"{name} is already joined."
            if any(p["name"] == name for p in self.pending.values()):
                return False, f"Someone is already waiting to join as {name}."
            if (len(self.pending) >= MAX_PENDING
                    or sum(1 for p in self.pending.values() if p["address"] == address)
                    >= self.max_pending_each):
                return False, "Too many join requests are waiting right now."
            self._req_seq += 1
            rid = f"req-{self._req_seq}"
            self.pending[rid] = {
                "id": rid,
                "name": name,
                "conn": conn,
                "address": address,
                "created": time.monotonic(),
            }
            self.dm_notices.append(f"{name} wants to join")
            self._state_seq += 1
        self._wake_engine()
        return True, name

    def _blocked_locked(self, address):
        cutoff = time.monotonic() - BLOCK_SECONDS
        self.denials = {a: kept for a, times in self.denials.items()
                        if (kept := [t for t in times if t > cutoff])}
        return len(self.denials.get(address, ())) >= MAX_DENIALS

    def allow_join(self, req_id):
        all_names = set(self._names())
        with self._lock:
            req = self.pending.pop(req_id, None)
            if req is None:
                return False, "That join request is no longer waiting."
            name = req["name"]
            conn = req["conn"]
            if name not in all_names:
                self._send_safe(conn, {"t": "join_denied", "reason": "That name is no longer available.",
                                       "names": self._avail_locked()})
                return False, f"{name} is no longer on the players list."
            if any(s["name"] == name and not s["removed"] for s in self.sessions.values()):
                self._send_safe(conn, {"t": "join_denied", "reason": f"{name} is already joined.",
                                       "names": self._avail_locked()})
                return False, f"{name} is already joined."
            key = secrets.token_urlsafe(24)
            person = Person(f"player:{name}", name, PLAYER)
            self.sessions[key] = {
                "key": key,
                "name": name,
                "person": person,
                "removed": False,
                "conns": set(),
            }
            self._state_seq += 1
        self._send_safe(conn, {"t": "join_allowed", "key": key, "name": name})
        return True, self.state()

    def deny_join(self, req_id):
        with self._lock:
            req = self.pending.pop(req_id, None)
            if req is None:
                return False, "That join request is no longer waiting."
            conn = req["conn"]
            self.denials.setdefault(req["address"], []).append(time.monotonic())
            avail = self._avail_locked()
            self._state_seq += 1
        self._send_safe(conn, {
            "t": "join_denied",
            "reason": "The DM declined your request to join.",
            "names": avail,
        })
        return True, self.state()

    def remove_player(self, name, reason="You were removed by the DM."):
        with self._lock:
            target = next((s for s in self.sessions.values()
                           if s["name"] == name and not s["removed"]), None)
            if target is None:
                return False, f"{name} is not joined."
            target["removed"] = True
            self.sessions.pop(target["key"], None)
            conns = list(target["conns"])
            target["conns"].clear()
            pid = target["person"].id
            self.whispers = [w for w in self.whispers if name not in (w["sender"], w["to"])]
            self._state_seq += 1
        for c in conns:
            self._send_safe(c, {"t": "join_removed", "reason": reason})
            try:
                c.close()
            except Exception:
                pass
        for sid in [s.id for s in self.engine.screens.values()
                    if getattr(s, "from_players_door", False) and s.person.id == pid]:
            self.engine.screens.pop(sid, None)
        return True, self.state()

    def disconnected(self, conn):
        changed = False
        with self._lock:
            for rid in [k for k, v in self.pending.items() if v["conn"] is conn]:
                del self.pending[rid]
                changed = True
            key = getattr(conn, "player_key", None)
            if key and key in self.sessions:
                self.sessions[key]["conns"].discard(conn)
                changed = True
        if changed:
            with self._lock:
                self._state_seq += 1
            self._wake_engine()

    def _avail_locked(self):
        taken = {s["name"] for s in self.sessions.values() if not s["removed"]}
        return [n for n in self._names() if n not in taken]

    @staticmethod
    def _send_safe(conn, obj):
        try:
            conn.send(json.dumps(obj))
        except Exception:
            pass

    # ------------------------------------------------------------ autosave while hosting (16.13)
    def _cancel_autosave_locked(self):
        t, self._autosave_timer = self._autosave_timer, None
        if t is not None:
            t.cancel()

    def _schedule_autosave(self):
        with self._lock:
            self._cancel_autosave_locked()
            if self.door is None or self.engine.current_path is None:
                return
            delay = max(0.02, float(self.autosave_delay))
            t = threading.Timer(delay, self._fire_autosave)
            t.daemon = True
            self._autosave_timer = t
            t.start()

    def note_change(self, change):
        if getattr(change, "reset", False):
            with self._lock:
                self._cancel_autosave_locked()
                self.whispers.clear()   # another map: its chat is another one too
            return
        if self.hosting and self.engine.current_path is not None:
            self._schedule_autosave()

    def _fire_autosave(self):
        try:
            self.engine.post("call_soon", self._autosave_on_engine)
        except Exception:
            pass

    def _autosave_on_engine(self, _engine=None):
        with self._lock:
            if self.door is None or self.engine.current_path is None:
                return
            self._autosave_timer = None
        doc = self.engine.doc
        if doc._tx is not None:
            self._schedule_autosave()
            return
        if doc.dirty:
            try:
                self.engine.save()
                self._save_failed = False
            except Exception as exc:
                if not self._save_failed:   # said once, not every few seconds
                    self._save_failed = True
                    with self._lock:
                        self.dm_notices.append(f"Couldn't save the map while hosting: {exc}")

    # ------------------------------------------------------------ tunnel & hosting lifecycle
    def _start_tunnel_locked(self):
        if self.tunnel is not None or self.door is None:
            return
        self.tunnel_error = None
        port = self.door.port

        def on_ready(host):
            with self._lock:
                if self.door is not None and self.internet:
                    self.door.set_tunnel_host(host)
                self._state_seq += 1
            self._wake_engine()

        def on_error(msg):
            with self._lock:
                if self.internet:
                    self.internet = False
                    self.tunnel_error = msg
                    if self.door is not None:
                        self.door.set_tunnel_host(None)
                    if self.tunnel is not None:
                        self.tunnel.stop()
                        self.tunnel = None
                self._state_seq += 1
            self._wake_engine()

        try:
            t = QuickTunnel(port, on_ready=on_ready, on_error=on_error).start()
            self.tunnel = t
        except TunnelError as exc:
            self.internet = False
            self.tunnel_error = str(exc)

    def _stop_tunnel_locked(self):
        t, self.tunnel = self.tunnel, None
        if self.door is not None:
            self.door.set_tunnel_host(None)
        if t is not None:
            t.stop()

    def start(self, same_house=None, internet=None):
        with self._lock:
            if self.door is None and self.engine.current_path is None and self.engine.native is not None:
                saved = self.engine.save()
                if not saved:
                    out = self.state()
                    out["cancelled"] = True
                    return out
            if same_house is not None:
                self.same_house = bool(same_house)
            if internet is not None:
                self.internet = bool(internet)
                if not self.internet:
                    self.tunnel_error = None
            if self.door is not None:
                want_bind = ("0.0.0.0" if self.same_house else "127.0.0.1")
                if self.door.requested_bind_host != want_bind:
                    port = self.door.port
                    tunnel_host = self.door.tunnel_host
                    self.door.stop()
                    self.door = None
                    try:
                        self.door = PlayersDoor(
                            self.engine, self.api.screen_dir, self.api.icon_dir, self,
                            same_house=self.same_house, port=port,
                            tunnel_host=tunnel_host,
                        ).start()
                    except OSError:
                        self._stop_tunnel_locked()
                        self.door = PlayersDoor(
                            self.engine, self.api.screen_dir, self.api.icon_dir, self,
                            same_house=self.same_house, port=0,
                        ).start()
            else:
                self.door = PlayersDoor(
                    self.engine, self.api.screen_dir, self.api.icon_dir, self,
                    same_house=self.same_house,
                ).start()
            if self.internet:
                self._start_tunnel_locked()
            else:
                self._stop_tunnel_locked()
            self._state_seq += 1
        if self.engine.doc.dirty and self.engine.current_path is not None:
            self._schedule_autosave()
        return self.state()

    def set_options(self, same_house=None, internet=None):
        """Turn Same house or Internet on or off. The first one on starts the hosting."""
        if self.door is None and not same_house and not internet:
            return self.state()
        return self.start(same_house=same_house, internet=internet)

    def stop(self):
        with self._lock:
            self._cancel_autosave_locked()
            self.internet = False
            self.same_house = False
            self.tunnel_error = None
            self._stop_tunnel_locked()
            door, self.door = self.door, None
            for req in self.pending.values():
                self._send_safe(req["conn"], {"t": "stopping"})
            self.pending.clear()
            for sess in self.sessions.values():
                sess["removed"] = True
                for conn in sess["conns"]:   # before the door closes on them
                    self._send_safe(conn, {"t": "stopping"})
            self.sessions.clear()
            self.pending_chars.clear()
            self.player_notices.clear()
            self.pending_chat.clear()
            self.pending_pings.clear()
            self.pending_look_here.clear()
            self.dm_notices.clear()
            self.whispers.clear()
            self.denials.clear()
            self._state_seq += 1
        if door is not None:
            door.stop()
        # Disconnect any remote players still attached to the engine.
        for sid in [s.id for s in self.engine.screens.values()
                    if getattr(s, "from_players_door", False)]:
            s = self.engine.screens.pop(sid, None)
            if s is not None:
                if s.conn is not None:
                    try:
                        s.conn.close()
                    except Exception:
                        pass
                    s.conn = None
        return self.state()
