"""Hexplore Online Play add-on package (loaded only from addons/hexplore_online/)."""

VERSION = "1.0"


def register(api):
    """Register Online Play features through `hexmap/addons.py` hooks."""
    api.add_op("online.info", lambda _e, _s, _a: {"version": VERSION})
    return True
