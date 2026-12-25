"""Starting the new screen (12.02): `py main.py --new-screen [map]`.

The engine (door.Engine) and its server (server.Door) start, the screen opens in an
app window (app_window.AppWindow), and the main thread serves the system's own dialogs
(native.Native) until the engine stops: when the window is closed (after the Save /
Don't Save / Cancel question if there are unsaved changes) or when it fails.
"""

import sys

from .app_window import AppWindow, second_monitor_bounds
from .door import Engine
from .native import Native
from .server import Door


def run(path=None, browser=None):
    native = Native()
    engine = Engine(path=path, native=native).start()
    door = Door(engine).start()
    settings = engine.call(lambda e: {k: e.settings.get(k) for k in (
        "screen_window_size", "screen_window_zoomed")})
    window = AppWindow(door.url, settings, browser=browser)
    engine.on_reopen = window.open
    engine.on_open_player_view = lambda: AppWindow(
        door.player_url, settings, browser=browser,
        bounds=second_monitor_bounds(), profile_name="Player").open()
    window.open()
    print(f"Hexplore's new screen: {door.url}", file=sys.stderr)
    try:
        native.loop(lambda: not engine.running)
    except KeyboardInterrupt:
        engine.stop()
    door.stop()
    return 0
