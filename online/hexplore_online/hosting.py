"""Hosting, tunnel, join requests, and player session manager (16.07–16.09)."""

import json
import secrets
import threading
import time

from hexmap.visibility import PLAYER, Person

from .players_door import PlayersDoor
from .tunnel import QuickTunnel, TunnelError

MAX_PENDING = 24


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

    @property
    def hosting(self):
        return self.door is not None

    def _active_doc(self):
        if self.engine.hold and self.engine.released_doc is not None:
            return self.engine.released_doc
        return self.engine.doc

    def available_names(self):
        doc = self._active_doc()
        all_names = list(doc.player_view.get("players") or ())
        with self._lock:
            taken = {s["name"] for s in self.sessions.values() if not s["removed"]}
        return [n for n in all_names if n not in taken]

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
                    "connected": len(s["conns"]) > 0,
                }
                for s in self.sessions.values() if not s["removed"]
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
            "seq": self._state_seq,
        }

    def pop_notices(self):
        with self._lock:
            out, self.dm_notices = self.dm_notices, []
        return out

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
        doc = self._active_doc()
        allowed_names = set(doc.player_view.get("players") or ())
        with self._lock:
            sess = self.sessions.get(key)
            if sess is None or sess["removed"] or sess["name"] not in allowed_names:
                return None
            return sess

    def authenticate(self, key, conn):
        if not key or not isinstance(key, str):
            return None
        doc = self._active_doc()
        allowed_names = set(doc.player_view.get("players") or ())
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
        doc = self._active_doc()
        all_names = list(doc.player_view.get("players") or ())
        if name not in all_names:
            return False, "That name is not on this game's players list."
        with self._lock:
            if self.door is None:
                return False, "Hosting has stopped."
            # Cancel any prior pending request from this same connection.
            for rid in [k for k, v in self.pending.items() if v["conn"] is conn]:
                del self.pending[rid]
            if any(s["name"] == name and not s["removed"] for s in self.sessions.values()):
                return False, f"{name} is already joined."
            if any(p["name"] == name for p in self.pending.values()):
                return False, f"Someone is already waiting to join as {name}."
            if len(self.pending) >= MAX_PENDING:
                return False, "Too many join requests are waiting right now."
            self._req_seq += 1
            rid = f"req-{self._req_seq}"
            self.pending[rid] = {
                "id": rid,
                "name": name,
                "conn": conn,
                "created": time.monotonic(),
            }
            self.dm_notices.append(f"{name} wants to join")
            self._state_seq += 1
        self._wake_engine()
        return True, name

    def allow_join(self, req_id):
        doc = self._active_doc()
        all_names = set(doc.player_view.get("players") or ())
        with self._lock:
            req = self.pending.pop(req_id, None)
            if req is None:
                return False, "That join request is no longer waiting."
            name = req["name"]
            conn = req["conn"]
            if name not in all_names:
                self._send_safe(conn, {"t": "join_denied", "reason": "That name is no longer available.",
                                       "names": self._avail_locked(doc)})
                return False, f"{name} is no longer on the players list."
            if any(s["name"] == name and not s["removed"] for s in self.sessions.values()):
                self._send_safe(conn, {"t": "join_denied", "reason": f"{name} is already joined.",
                                       "names": self._avail_locked(doc)})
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
        doc = self._active_doc()
        with self._lock:
            req = self.pending.pop(req_id, None)
            if req is None:
                return False, "That join request is no longer waiting."
            conn = req["conn"]
            avail = self._avail_locked(doc)
            self._state_seq += 1
        self._send_safe(conn, {
            "t": "join_denied",
            "reason": "The DM declined your request to join.",
            "names": avail,
        })
        return True, self.state()

    def remove_player(self, name):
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
            self._state_seq += 1
        for c in conns:
            self._send_safe(c, {"t": "join_removed", "reason": "You were removed by the DM."})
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

    def _avail_locked(self, doc):
        all_names = list(doc.player_view.get("players") or ())
        taken = {s["name"] for s in self.sessions.values() if not s["removed"]}
        return [n for n in all_names if n not in taken]

    @staticmethod
    def _send_safe(conn, obj):
        try:
            conn.send(json.dumps(obj))
        except Exception:
            pass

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
            if same_house is not None:
                self.same_house = bool(same_house)
            if internet is not None:
                self.internet = bool(internet)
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
        return self.state()

    def set_options(self, same_house=None, internet=None):
        with self._lock:
            if same_house is not None:
                self.same_house = bool(same_house)
            if internet is not None:
                self.internet = bool(internet)
                if not self.internet:
                    self.tunnel_error = None
            if not self.same_house and not self.internet and self.door is None:
                self._stop_tunnel_locked()
                return self.state()
        return self.start(same_house=self.same_house, internet=self.internet)

    def stop(self):
        with self._lock:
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
            self.sessions.clear()
            self.dm_notices.clear()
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
                        self.engine._send(s, {"t": "stopping"})
                    except Exception:
                        pass
                    try:
                        s.conn.close()
                    except Exception:
                        pass
                    s.conn = None
        return self.state()
