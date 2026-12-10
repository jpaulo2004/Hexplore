"""Where the app keeps its files, and the small settings file. No tkinter here.

Global user data lives in the project's own `user_data/` folder so the app
stays portable. The HEXMAP_USER_DATA environment variable points it somewhere
else (the tests use this to stay away from the real library).
"""

import json
import os

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PROJECT_ROOT, "assets")


def user_data_dir():
    return os.environ.get("HEXMAP_USER_DATA") or os.path.join(PROJECT_ROOT, "user_data")


def library_path():
    return os.path.join(user_data_dir(), "tag_library.json")


def icon_library_path():
    """Your icon presets before Stage 8, read once to make "My icons" (8.09)."""
    return os.path.join(user_data_dir(), "icon_library.json")


def icon_palettes_path():
    return os.path.join(user_data_dir(), "icon_palettes.json")


def palette_library_path():
    return os.path.join(user_data_dir(), "palettes.json")


def path_styles_path():
    """Stage 9's own route styles (9.14): read once, into your route palettes (10.06)."""
    return os.path.join(user_data_dir(), "path_styles.json")


def themes_path():
    """Your own themes (10.15), kept for every map; maps don't carry themes."""
    return os.path.join(user_data_dir(), "themes.json")


def route_palettes_path():
    """Your own route palettes (10.06), kept for every map as your palettes are."""
    return os.path.join(user_data_dir(), "route_palettes.json")


def photos_dir():
    return os.path.join(user_data_dir(), "photos")


def rule_library_path():
    return os.path.join(user_data_dir(), "rules.json")


def settings_path():
    return os.path.join(user_data_dir(), "settings.json")


DEFAULTS = {
    "window_size": None,        # [width, height] in pixels
    "window_zoomed": False,
    "left_collapsed": False,
    "right_collapsed": False,
    "collapsed_sections": [],   # titles of folded sidebar sections
    "hover_visible": True,
    "hover_folds": [],          # the hover window's folded sections (10.10): coords, routes,
                                # portals (11.06), tags, icons
    "hover_crossing": True,     # the hover window's Routes fold lists crossing routes (11.07),
    "hover_bordering": True,    # bordering routes
    "hover_endpoints": True,    # and endpoint routes
    # View > Elevation Shading: drop shadows (11.12), on from Stage 11 and remembered;
    # their light (a clock position, 0 the top, or "above") and width ("grows" with the
    # drop, or the "same"), and the tree shadows Obstructed View? Yes gives (11.13):
    # on or off, the same as the others or "unique" with their own light and width.
    "elevation_shading": True,
    "shadow_light": 0,
    "shadow_width": "grows",
    "tree_shadows": True,
    "tree_shading": "same",
    "tree_light": 0,
    "tree_width": "grows",
    "view_updates": [],         # one-time view updates already run (11.12)
    # Erase's "Make inherited icons permanent?" (11.16): ticked, its icon keys leave the
    # icons a hex gets from its tags and swatch; unticked, they take them off that hex.
    "keep_inherited_icons": True,
    "hover_position": None,     # {"x": .., "y": .., "anchor": "top" | "bottom"}
    "mode": "paint",            # the mode the app opens in: "paint" or "annotate"
    "annotate_toolbar": None,   # {"x": .., "y": .., "collapsed": bool}
    "annotate_details": True,   # whether Annotate shows the hex details panel
    "shortcuts": {},            # command id -> keys, only for shortcuts you changed
    "placeholder": None,        # the default placeholder template {"template", "title"}
    "auto_expand": True,        # grow the map when a stroke reaches its edge
    "expand_maximum": 100,      # the largest map (columns and rows) the app makes
    "details_more": False,      # Hex details shows its full readout under the one line
    "library_updates": [],      # one-time tag library updates that have run (library_update.py)
    "editor_plain": False,      # the hex editor leaves out the hexes around
    "link_marker": None,        # new links' marker: {"shape", "color", "random"} (7.18)
    "link_dialog_advanced": False,   # the Link dialog opens in its advanced view (7.19)
    "export": {},               # the Export dialog's last choices (legacy_ui/export_dialog.py, 7.24)
    "floating": {},             # where the panels over the map were dragged to (7.25)
    "section_order": [],        # the left panel's sections, top first (7.26)
    "stashed": [],              # the panels put away, oldest first (legacy_ui/stash.py, 7.27)
    "popouts": {},              # panels out of their panel: kind and window (legacy_ui/popout.py)
    "show_around": False,       # diving also shows the six big hexes around, dimmed (7.22)
    "images_other_scales": True,   # image layers show on every Scale (8.16)
    "other_routes": True,       # other Levels' routes show on the working one (11.05)
    "other_portals": True,      # other Levels' portal markers too (11.05)
    "scale_fit": "one",         # the fit a new Scale's dialog starts with: the last chosen (7.21)
    "layout_updates": [],       # one-time panel layout updates that have run (panel_layout.py)
    "left_width": None,         # the left panel's width, set by its divider (design pixels)
    "right_width": None,        # Hex details' width at the right, the same way (8.02)
    "hover_docked": False,      # the hover window sits in the left panel, in Paint (8.03)
    "dont_ask": [],             # questions answered with "Don't ask again" (8.04)
    "details_sections": {},     # Hex details' section order and folds (legacy_ui/details.py, 8.05)
    "details_split": 0.5,       # the sections' share of Hex details' width when split (8.06)
    "shortcut_layout": "orthodox",   # the default keys: "orthodox" or "southpaw" (9.02)
    "shortcut_updates": [],     # one-time shortcut updates that have run (9.02)
    "path_style": "ps_river",   # the Path tool's style: the next path is drawn in it (9.13)
    "route_palette": "rp_overworld",   # the route palette the Route Tool's strip shows (10.07)
    "theme": "color-no-216-190-216",   # the theme's id (10.13); this default from 10.14
    "theme_updates": [],   # one-time theme updates already run (10.14)
    "link_one_way": False,      # the Link tool's next link goes one way (9.15)
    # Hex borders (the lines between hexes) per mode (9.16): Paint shows them, Annotate
    # and Showcase hide them, as before, until you change it.
    "gaps": {"paint": True, "annotate": False, "showcase": False},
}


SHADING_UPDATE = "stage11-shading-on"   # its name in "view_updates"


def run_view_updates(settings):
    """Once (11.12): Elevation Shading on, as it is for new users (before Stage 11 it
    was off at every start and not saved). Recorded in "view_updates", so turning it off
    later is kept. Returns True when it ran."""
    done = settings.get("view_updates")
    done = [u for u in done if isinstance(u, str)] if isinstance(done, list) else []
    if SHADING_UPDATE in done:
        return False
    settings.set("elevation_shading", True)
    settings.set("view_updates", done + [SHADING_UPDATE])
    return True


class Settings:
    def __init__(self, path=None):
        self.path = path or settings_path()
        self.values = dict(DEFAULTS)
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                stored = json.load(f)
            if isinstance(stored, dict):
                self.values.update(stored)
        except (OSError, ValueError):
            pass  # first run, or an unreadable file: start from the defaults

    def get(self, key):
        return self.values.get(key, DEFAULTS.get(key))

    def set(self, key, value):
        self.values[key] = value

    def save(self):
        """Write the settings. Failure is not worth bothering the user about."""
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self.values, f, indent=1)
        except OSError:
            pass
