"""Hexplore Online Play add-on package (loaded only from addons/hexplore_online/)."""

from hexmap.door import RequestError
from hexmap.icons import Icon

from .characters import CharacterError, parse_submitted_character, visible_icon_palettes
from .hosting import HostManager
from . import tunnel

VERSION = "1.0"


def _cloudflared_install():
    try:
        tunnel.install_cloudflared()
    except tunnel.TunnelError as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "installed": tunnel.is_installed()}


def _allow(host, req_id):
    ok, val = host.allow_join(req_id)
    if not ok:
        return {"ok": False, "error": val, "state": host.state()}
    return {"ok": True, "state": val}


def _deny(host, req_id):
    ok, val = host.deny_join(req_id)
    if not ok:
        return {"ok": False, "error": val, "state": host.state()}
    return {"ok": True, "state": val}


def _remove(host, name):
    ok, val = host.remove_player(name)
    if not ok:
        return {"ok": False, "error": val, "state": host.state()}
    return {"ok": True, "state": val}


def _char_palettes(engine, screen, _args):
    if screen.is_player_view:
        raise RequestError("Not available in the Player View window.")
    doc = engine.doc_for(screen)
    palettes = visible_icon_palettes(doc, screen)
    return {"palettes": palettes, "icons": screen.icons.take_new()}


def _char_submit(host, engine, screen, args):
    if screen.is_player_view:
        raise RequestError("Only joined players can submit characters.")
    try:
        char_name, icon, pic_name, keep = parse_submitted_character(engine, screen, args)
    except CharacterError as exc:
        raise RequestError(str(exc))
    ok, res = host.submit_character(screen.person.name, char_name, icon, pic_name, keep)
    if not ok:
        raise RequestError(res)
    return res


def _char_approve(host, screen, args):
    ok, val = host.approve_character(args.get("id"), hex_coords=args.get("h"), dm_screen=screen)
    if not ok:
        return {"ok": False, "error": val, "state": host.state()}
    return {"ok": True, "tokenId": val["tokenId"], "state": val["state"]}


def _char_deny(host, args):
    ok, val = host.deny_character(args.get("id"))
    if not ok:
        return {"ok": False, "error": val, "state": host.state()}
    return {"ok": True, "state": val}


def _chat_send(host, screen, args):
    if screen.is_player_view:
        raise RequestError("Only joined players or the DM can send chat.")
    ok, val = host.send_chat(screen, args.get("text"), args.get("to"))
    if not ok:
        raise RequestError(val)
    return val


def _ping(host, screen, args):
    if screen.is_player_view:
        raise RequestError("Only joined players or the DM can ping hexes.")
    ok, val = host.send_ping(screen, args.get("h"))
    if not ok:
        raise RequestError(val)
    return val


def _look_here(host, screen, args):
    ok, val = host.look_here(screen, args)
    if not ok:
        raise RequestError(val)
    return val


def _with_char_refs(engine, screen, st, msg):
    chars = st.get("characters")
    if not chars:
        return st
    out = dict(st)
    enriched = []
    for c in chars:
        item = dict(c)
        item["ref"] = screen.icons.ref(Icon.from_dict(c["look"]), engine.doc.pointy)
        enriched.append(item)
    out["characters"] = enriched
    new_icons = screen.icons.take_new()
    if new_icons:
        msg.setdefault("icons", {}).update(new_icons)
    return out


def _host_state(host, engine, screen):
    st = host.state()
    msg = {}
    out = dict(_with_char_refs(engine, screen, st, msg), chat=host.chat_snapshot_for(screen))
    if msg.get("icons"):
        out["icons"] = msg["icons"]
    return out


def register(api):
    """Register Online Play features through `hexmap/addons.py` hooks."""
    host = HostManager(api)
    api.engine.online_host = host

    api.add_static_dir("screen")
    api.add_dm_script("host_ui.js")
    api.add_menu("File", "Host Game...", after="Clear Player Layer...")

    api.add_op("online.info", lambda _e, _s, _a: {"version": VERSION})
    api.add_op("online.host.state", lambda e, s, _a: _host_state(host, e, s))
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
    api.add_op("online.host.allow", lambda _e, _s, a: _allow(host, a.get("id")))
    api.add_op("online.host.deny", lambda _e, _s, a: _deny(host, a.get("id")))
    api.add_op("online.host.remove", lambda _e, _s, a: _remove(host, a.get("name")))
    api.add_op("online.char.palettes", _char_palettes, player=True)
    api.add_op("online.char.submit", lambda e, s, a: _char_submit(host, e, s, a), player=True)
    api.add_op("online.char.approve", lambda _e, s, a: _char_approve(host, s, a))
    api.add_op("online.char.deny", lambda _e, _s, a: _char_deny(host, a))
    api.add_op("online.chat.send", lambda _e, s, a: _chat_send(host, s, a), player=True)
    api.add_op("online.ping", lambda _e, s, a: _ping(host, s, a), player=True)
    api.add_op("online.host.look_here", lambda _e, s, a: _look_here(host, s, a))

    def on_dm_snapshot(eng, screen, msg):
        st = host.state()
        host._sent_state = st
        host._sent_state_seq = st["seq"]
        msg["onlineHost"] = _with_char_refs(eng, screen, st, msg)
        msg["onlineChatSnapshot"] = host.chat_snapshot_for(screen)
        _c, pings, _lh = host.pop_screen_events(screen.id, clear_chat=True)
        if pings:
            msg["onlinePings"] = pings

    def on_dm_update(eng, screen, _changes, msg):
        if host._state_seq != getattr(host, "_sent_state_seq", -1):
            st = host.state()
            host._sent_state_seq = st["seq"]
            if st != host._sent_state:
                host._sent_state = st
                msg["onlineHost"] = _with_char_refs(eng, screen, st, msg)
        notices = host.pop_notices()
        if notices:
            msg["onlineNotice"] = notices[-1]
        chat, pings, _lh = host.pop_screen_events(screen.id)
        if chat:
            msg["onlineChat"] = chat
        if pings:
            msg["onlinePings"] = pings

    def on_player_snapshot(_eng, screen, msg):
        here = host.here_list()
        screen._sent_here = here
        screen._sent_here_seq = host._state_seq
        msg["onlineHere"] = here
        msg["onlineChatSnapshot"] = host.chat_snapshot_for(screen)
        _c, pings, look = host.pop_screen_events(screen.id, clear_chat=True)
        if pings:
            msg["onlinePings"] = pings
        if look:
            msg["onlineLookHere"] = look

    def on_player_update(_eng, screen, _changes, msg):
        if host._state_seq != getattr(screen, "_sent_here_seq", -1):
            here = host.here_list()
            screen._sent_here_seq = host._state_seq
            if here != getattr(screen, "_sent_here", None):
                screen._sent_here = here
                msg["onlineHere"] = here
        pnotices = host.pop_player_notices(screen.person.name)
        if pnotices:
            msg["onlineNotice"] = pnotices[-1]
        chat, pings, look = host.pop_screen_events(screen.id)
        if chat:
            msg["onlineChat"] = chat
        if pings:
            msg["onlinePings"] = pings
        if look:
            msg["onlineLookHere"] = look

    def needs_update(_eng, screen):
        if screen.sight.everything:
            return (
                host._state_seq != getattr(host, "_sent_state_seq", -1)
                or len(host.dm_notices) > 0
                or host.has_screen_events(screen.id)
            )
        if not screen.is_player_view:
            return (
                host._state_seq != getattr(screen, "_sent_here_seq", -1)
                or host.has_player_notice(screen.person.name)
                or host.has_screen_events(screen.id)
            )
        return False

    api.on("dm_snapshot", on_dm_snapshot)
    api.on("dm_update", on_dm_update)
    api.on("player_snapshot", on_player_snapshot)
    api.on("player_update", on_player_update)
    api.on("needs_update", needs_update)
    api.on("change", lambda _e, ch: host.note_change(ch))
    api.on("flush", lambda _e: host.check_names())
    api.on("stop", lambda _e: host.stop())
    return True
