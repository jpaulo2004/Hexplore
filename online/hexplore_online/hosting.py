"""Hosting manager for `hexplore_online` (16.07+)."""

import threading

from .players_door import PlayersDoor
from .tunnel import QuickTunnel, TunnelError


class HostManager:
    """Owns the active PlayersDoor, QuickTunnel, and joined players."""

    def __init__(self, api):
        self.api = api
        self.engine = api.engine
        self.door = None
        self.tunnel = None
        self.same_house = False
        self.internet = False
        self.tunnel_error = None
        self._lock = threading.Lock()
        self._sent_state = None

    @property
    def hosting(self):
        return self.door is not None

    def state(self):
        d = self.door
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
            "players": [],
        }

    def _wake_engine(self):
        try:
            self.engine.post("call_soon", lambda _e: None)
        except Exception:
            pass

    def _start_tunnel_locked(self):
        if self.tunnel is not None or self.door is None:
            return
        self.tunnel_error = None
        port = self.door.port

        def on_ready(host):
            with self._lock:
                if self.door is not None and self.internet:
                    self.door.set_tunnel_host(host)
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
                            self.engine, self.api.screen_dir, self.api.icon_dir,
                            same_house=self.same_house, port=port,
                            tunnel_host=tunnel_host,
                        ).start()
                    except OSError:
                        self._stop_tunnel_locked()
                        self.door = PlayersDoor(
                            self.engine, self.api.screen_dir, self.api.icon_dir,
                            same_house=self.same_house, port=0,
                        ).start()
            else:
                self.door = PlayersDoor(
                    self.engine, self.api.screen_dir, self.api.icon_dir,
                    same_house=self.same_house,
                ).start()
            if self.internet:
                self._start_tunnel_locked()
            else:
                self._stop_tunnel_locked()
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
