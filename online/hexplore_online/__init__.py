"""Hexplore Online Play add-on package (loaded only from addons/hexplore_online/)."""

from .hosting import HostManager
from . import tunnel

VERSION = "1.0"


def _cloudflared_install():
    try:
        tunnel.install_cloudflared()
    except tunnel.TunnelError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "installed": tunnel.is_installed()}


def register(api):
    """Register Online Play features through `hexmap/addons.py` hooks."""
    host = HostManager(api)
    api.engine.online_host = host

    api.add_static_dir("screen")
    api.add_dm_script("host_ui.js")
    api.add_menu("File", "Host Game...", after="Clear Player Layer...")

    api.add_op("online.info", lambda _e, _s, _a: {"version": VERSION})
    api.add_op("online.host.state", lambda _e, _s, _a: host.state())
    api.add_op(
        "online.host.start",
        lambda _e, _s, a: host.start(a.get("sameHouse"), a.get("internet")),
    )
    api.add_op(
        "online.host.set",
        lambda _e, _s, a: host.set_options(a.get("sameHouse"), a.get("internet")),
    )
    api.add_op("online.host.stop", lambda _e, _s, _a: host.stop())
    api.add_op("online.cloudflared.info", lambda _e, _s, _a: tunnel.download_info())
    api.add_op("online.cloudflared.install", lambda _e, _s, _a: _cloudflared_install())

    def on_dm_snapshot(_eng, screen, msg):
        st = host.state()
        host._sent_state = st
        msg["onlineHost"] = st

    def on_dm_update(_eng, screen, _changes, msg):
        st = host.state()
        if st != host._sent_state:
            host._sent_state = st
            msg["onlineHost"] = st

    def needs_update(_eng, screen):
        return screen.sight.everything and host.state() != host._sent_state

    api.on("dm_snapshot", on_dm_snapshot)
    api.on("dm_update", on_dm_update)
    api.on("needs_update", needs_update)
    api.on("stop", lambda _e: host.stop())
    return True
