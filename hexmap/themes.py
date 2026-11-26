"""Themes (10.13): a named set of colors for every role the interface uses. No tkinter
here: `ui/theme.py` applies a theme to the window.

A theme gives some roles (a built-in gives every one it lists; one of the user's, made
in the theme editor, gives at least the five main colors) and the rest are worked out
from them by `work_out`, the same way everywhere. `Theme.colors()` is every role.

Nothing the user paints follows a theme: swatch, tag, route and icon colors, the empty
hex, and the map's own marks (the selection outline, Find's highlight, the hover
outline, the lit route, the erase colors) keep their colors, so a map looks the same in
every theme; only the map's background behind the hexes (and so the hex borders) is the
theme's.
"""

import colorsys

from .colors import normalize_color

# Every role: (key, name in the editor, what it colors). The keys are kept in
# user_data/themes.json; the names are what the editor shows.
ROLES = (
    ("background", "Background", "The window behind the panels and the map"),
    ("map", "Map background", "Behind the hexes, so the hex borders show it"),
    ("panels", "Panels", "The side panels, dialogs and the floating panels"),
    ("toolbar", "Toolbar", "The toolbar and the status bar"),
    ("fields", "Fields", "Text boxes, lists and the hover window"),
    ("buttons", "Buttons", "Buttons and dropdowns"),
    ("button_hover", "Button under the pointer", "A button the pointer is over"),
    ("borders", "Borders", "Lines between parts, and around boxes"),
    ("text", "Text", "Text"),
    ("muted", "Muted text", "Headers, hints and descriptions"),
    ("disabled", "Disabled", "Buttons and boxes that can't be used now"),
    ("accent", "Accent", "The picked tool, mode and row; ticks and focus"),
    ("accent_hover", "Accent under the pointer", "The picked tool under the pointer"),
    ("on_accent", "Text on the accent", "Text and ticks drawn on the accent"),
    ("warning", "Warning", "Warnings, and tags from another library"),
    ("map_tag", "Map-only tags", "Tags kept only in this map"),
)
ROLE_KEYS = tuple(k for k, _n, _w in ROLES)
ROLE_NAMES = {k: n for k, n, _w in ROLES}
# The theme editor's five main colors (10.15); the others are worked out from them.
MAIN_ROLES = ("background", "panels", "text", "accent", "borders")
# Readability (10.14): text on panels and fields, and muted text on them.
MIN_TEXT_CONTRAST, MIN_MUTED_CONTRAST = 4.5, 3.0

CLASSIC_ID = "claude-classic"
CLASSIC_COLORS = {   # Stage 9's look, exactly (ui/theme.py and colors.py until 10.13)
    "background": "#111318", "map": "#0d0f13", "panels": "#1a1d24", "toolbar": "#1a1d24",
    "fields": "#252a33", "buttons": "#2a303b", "button_hover": "#363d4b",
    "borders": "#2e3440", "text": "#e6e9ef", "muted": "#8b93a3", "disabled": "#555c69",
    "accent": "#5b8cff", "accent_hover": "#7aa2ff", "on_accent": "#ffffff",
    "warning": "#ffb454", "map_tag": "#8fb3ff",
}
WHITE, BLACK = "#ffffff", "#000000"


def _rgb(color):
    return tuple(int(color[i:i + 2], 16) for i in (1, 3, 5))


def blend(color, other, t):
    """Mix two #rrggbb colors; t=0 gives `color`, t=1 gives `other`."""
    a, b = _rgb(color), _rgb(other)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def luminance(color):
    """WCAG relative luminance of a #rrggbb color, 0 (black) to 1 (white)."""
    def lin(c):
        c /= 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in _rgb(color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    """WCAG contrast ratio between two colors, 1 to 21."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def lightness(color):
    """HLS lightness, 0 to 1."""
    r, g, b = (c / 255.0 for c in _rgb(color))
    return colorsys.rgb_to_hls(r, g, b)[1]


def work_out(given):
    """Every role from the ones `given` (a dict; the five main colors at least, else
    Claude Classic's stand in). The rules, in order:
    - toolbar: the panels';
    - map: the background a quarter of the way to black;
    - fields: the panels 6% of the way to the text; buttons: 9%; a button under the
      pointer: the buttons 8% of the way to the text;
    - muted text: the text 45% of the way to the panels; disabled: 70%;
    - accent under the pointer: the accent 20% of the way to white;
    - text on the accent: white, or the background where that reads better (a light
      accent);
    - warning: Claude Classic's orange; map-only tags: the accent 32% of the way to white.
    Values given always win."""
    c = {k: v for k, v in given.items() if k in ROLE_KEYS and v}
    for k in MAIN_ROLES:
        c.setdefault(k, CLASSIC_COLORS[k])
    out = dict(c)

    def put(key, value):
        out.setdefault(key, value)
    put("toolbar", c["panels"])
    put("map", blend(c["background"], BLACK, 0.25))
    put("fields", blend(c["panels"], c["text"], 0.06))
    put("buttons", blend(c["panels"], c["text"], 0.09))
    put("button_hover", blend(out["buttons"], c["text"], 0.08))
    put("muted", blend(c["text"], c["panels"], 0.45))
    put("disabled", blend(c["text"], c["panels"], 0.70))
    put("accent_hover", blend(c["accent"], WHITE, 0.2))
    dark = c["background"]
    put("on_accent", dark if contrast(dark, c["accent"]) > contrast(WHITE, c["accent"])
        else WHITE)
    put("warning", CLASSIC_COLORS["warning"])
    put("map_tag", blend(c["accent"], WHITE, 0.32))
    return {k: out[k] for k in ROLE_KEYS}


class Theme:
    """A theme: its id, its name, the colors it gives (`given`; the rest are worked
    out), whether it is built in (read-only)."""

    def __init__(self, id, name, given, builtin=False):
        self.id, self.name, self.builtin = id, name, builtin
        self.given = {k: normalize_color(v) for k, v in given.items()
                      if k in ROLE_KEYS and normalize_color(v)}
        self._colors = None

    def colors(self):
        """Every role's color."""
        if self._colors is None:
            self._colors = work_out(self.given)
        return dict(self._colors)

    def copy(self, id=None, name=None):
        return Theme(id or self.id, name or self.name, dict(self.given), False)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "colors": dict(self.given)}

    @classmethod
    def from_dict(cls, d):
        if not isinstance(d, dict) or not isinstance(d.get("id"), str):
            return None
        colors = d.get("colors") if isinstance(d.get("colors"), dict) else {}
        return cls(d["id"], str(d.get("name") or "Theme"), colors)

    def readability(self):
        """[(role, on, ratio, needed)] for every text that is harder to read than the
        limits: text and muted text on panels and fields (10.14)."""
        c = self.colors()
        out = []
        for fg, need in (("text", MIN_TEXT_CONTRAST), ("muted", MIN_MUTED_CONTRAST)):
            for bg in ("panels", "fields"):
                r = contrast(c[fg], c[bg])
                if r < need:
                    out.append((fg, bg, r, need))
        return out


CLASSIC = Theme(CLASSIC_ID, "Claude Classic", CLASSIC_COLORS, builtin=True)

# The twelve built-in themes (10.14), in View > Theme's order, named after Team Fortress
# 2's paints (the user's choice; claude/stage-10-future-list.md section 8 has why each).
# Color No. 216-190-216 (pitched as Lavender fog) is the default; it lists eleven roles.
DEFAULT_THEME = "color-no-216-190-216"
LAVENDER = Theme(DEFAULT_THEME, "Color No. 216-190-216", {
    "background": "#1c1a23", "panels": "#25222e", "fields": "#312d3c", "buttons": "#393446",
    "button_hover": "#463f57", "borders": "#3f394f", "text": "#efecf6", "muted": "#ada6c0",
    "accent": "#b59cff", "accent_hover": "#c9b7ff", "on_accent": "#1c1a23"}, builtin=True)
# The other ten list eight (the pitch table's columns); `work_out` gives the rest.
PITCHED_ROLES = ("background", "panels", "fields", "buttons", "borders", "text", "muted",
                 "accent")
PITCHED = (   # id, name, pitched as, the eight colors
    ("pink-as-hell", "Pink as Hell", "Nebula",
     "#0f0d1a #171427 #211c37 #282241 #2f284e #ece8fb #9a92c4 #ff6ec7"),
    ("balaclavas-are-forever", "Balaclavas Are Forever", "Midnight navy",
     "#0d1020 #141a2e #1d2540 #232c4b #2a3457 #e6ebfa #8f9bc0 #5b9dff"),
    ("waterlogged-lab-coat", "Waterlogged Lab Coat", "Glacier",
     "#121820 #1a222c #232e3a #2a3644 #314050 #e8f1f8 #98abbd #8fd3ff"),
    ("the-value-of-teamwork", "The Value of Teamwork", "Deep teal",
     "#0b1516 #112021 #192d2f #1e3638 #244043 #e2f2f2 #8bb0b1 #46d0d4"),
    ("mann-co-orange", "Mann Co. Orange", "Rust",
     "#16110e #201914 #2c221c #342821 #3d2f27 #f3ebe4 #b0a091 #d2693c"),
    ("team-spirit", "Team Spirit", "Crimson",
     "#170c0f #211216 #2e1a1f #361f25 #40252c #f6e8eb #b8939b #e5484d"),
    ("the-bitter-taste-of-defeat-and-lime", "The Bitter Taste of Defeat and Lime", "Charcoal and lime",
     "#121312 #1a1c1a #242724 #2b2e2b #333733 #eceeec #9ba09b #b6f23a"),
    ("a-distinctive-lack-of-hue", "A Distinctive Lack of Hue", "High contrast",
     "#000000 #0a0a0a #141414 #1c1c1c #5a5a5a #ffffff #c8c8c8 #ffd400"),
    ("peculiarly-drab-tincture", "Peculiarly Drab Tincture", "Parchment night",
     "#1a1712 #24201a #302b23 #38322a #423b31 #f3ead9 #b5a88e #c9a86a"),
    ("a-manns-mint", "A Mann's Mint", "Aurora",
     "#0e1218 #151b23 #1d2530 #232d39 #2a3544 #e6edf3 #8fa0b3 #3ee0a9"),
)
BUILTIN_THEMES = (LAVENDER, CLASSIC) + tuple(
    Theme(tid, name, dict(zip(PITCHED_ROLES, colors.split())), builtin=True)
    for tid, name, _pitch, colors in PITCHED)
BUILTIN_IDS = tuple(t.id for t in BUILTIN_THEMES)
PITCH_NAMES = {tid: pitch for tid, _name, pitch, _c in PITCHED}
PITCH_NAMES[DEFAULT_THEME] = "Lavender fog"
# The map's own marks keep their colors in every theme (10.13), so each built-in's map
# background must leave them readable: the selection outline, Find's highlight, the
# hover outline (colors.SELECT, FIND, HOVER), at least 3:1.
MIN_MARK_CONTRAST = 3.0
THEME_UPDATE = "stage10-default-theme"   # its name in the settings' "theme_updates"


def builtin(theme_id):
    return next((t for t in BUILTIN_THEMES if t.id == theme_id), None)


def run_theme_update(settings):
    """Once (10.14): settings whose look was Claude Classic (Stage 9's, and so the user's:
    no theme saved, or Claude Classic's) take the new default, Color No. 216-190-216.
    Recorded in "theme_updates", so a later pick of Claude Classic stays. Returns True
    when it ran."""
    done = settings.get("theme_updates")
    done = [u for u in done if isinstance(u, str)] if isinstance(done, list) else []
    if THEME_UPDATE in done:
        return False
    if settings.values.get("theme") in (None, CLASSIC_ID):
        settings.set("theme", DEFAULT_THEME)
    settings.set("theme_updates", done + [THEME_UPDATE])
    return True
