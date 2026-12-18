"""Themes (10.13): a named set of colors for every role the interface uses. No tkinter
here: `legacy_ui/theme.py` applies a theme to the window.

A theme gives some roles (a built-in gives every one it lists; one of the user's, made
in the theme editor, gives at least the five main colors) and the rest are worked out
from them by `work_out`, the same way everywhere. `Theme.colors()` is every role.

Nothing the user paints follows a theme: swatch, tag, route and icon colors, and the
map's own marks (the selection outline, Find's highlight, the hover outline, the lit
route, the erase colors) keep their colors, so a map looks the same in every theme; only
the map's background behind the hexes (and so the hex borders) is the theme's, and, in
the new screen's light themes only (12.13), the empty hex's (`empty_hex`).

Stage 12 adds eleven light themes (`LIGHT_THEMES`), shown by the new screen only: the
old screen keeps the twelve dark ones (`BUILTIN_THEMES`), and opens in the default when
the theme picked is a light one, leaving the choice as it is.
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
CLASSIC_COLORS = {   # Stage 9's look, exactly (legacy_ui/theme.py and colors.py until 10.13)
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


# The light themes' own rules (12.13), where the dark themes' would read badly on a
# light window: the warning orange, darkened (4.8:1 or more on every light theme's panels
# and fields), and disabled text a little nearer the text than in the dark themes.
LIGHT_WARNING = "#a34a00"
LIGHT_DISABLED = 0.60


def work_out(given, light=False):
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
    With `light` (the built-in light themes, 12.13), what goes toward white on a dark
    window goes toward the text instead: the accent under the pointer moves away from the
    text on it (toward the text color when that is white, so darker; toward white when it
    is dark) and map-only tags are the accent 32% of the way to the text; disabled text is
    the text 60% of the way to the panels, and the warning is LIGHT_WARNING.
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
    dark = c["background"]
    put("on_accent", dark if contrast(dark, c["accent"]) > contrast(WHITE, c["accent"])
        else WHITE)
    if light:
        on = out["on_accent"]
        put("disabled", blend(c["text"], c["panels"], LIGHT_DISABLED))
        put("accent_hover", blend(c["accent"], c["text"] if luminance(on) > luminance(c["accent"])
                                  else WHITE, 0.2))
        put("warning", LIGHT_WARNING)
        put("map_tag", blend(c["accent"], c["text"], 0.32))
    else:
        put("disabled", blend(c["text"], c["panels"], 0.70))
        put("accent_hover", blend(c["accent"], WHITE, 0.2))
        put("warning", CLASSIC_COLORS["warning"])
        put("map_tag", blend(c["accent"], WHITE, 0.32))
    return {k: out[k] for k in ROLE_KEYS}


class Theme:
    """A theme: its id, its name, the colors it gives (`given`; the rest are worked
    out), whether it is built in (read-only)."""

    def __init__(self, id, name, given, builtin=False, light_rules=None):
        self.id, self.name, self.builtin = id, name, builtin
        # None = work_out by luminance(background) > luminance(text) (dark vs light).
        self.light_rules = light_rules
        self.given = {k: normalize_color(v) for k, v in given.items()
                      if k in ROLE_KEYS and normalize_color(v)}
        self._colors = None

    def colors(self):
        """Every role's color."""
        if self._colors is None:
            light = self.light_rules
            if light is None:
                bg = self.given.get("background", CLASSIC_COLORS["background"])
                fg = self.given.get("text", CLASSIC_COLORS["text"])
                light = luminance(bg) > luminance(fg)
            self._colors = work_out(self.given, light)
        return dict(self._colors)

    def is_light(self):
        """A light theme: its background lighter than its text (12.13). It goes in View >
        Theme's Light section, and its empty hexes are light grey. The same rule sorts
        the user's own themes."""
        c = self.colors()
        return luminance(c["background"]) > luminance(c["text"])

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
    # Five are named "(Dark)" from 12.13, beside their light twins; ids and colors kept.
    ("pink-as-hell", "Pink as Hell (Dark)", "Nebula",
     "#0f0d1a #171427 #211c37 #282241 #2f284e #ece8fb #9a92c4 #ff6ec7"),
    ("balaclavas-are-forever", "Balaclavas Are Forever", "Midnight navy",
     "#0d1020 #141a2e #1d2540 #232c4b #2a3457 #e6ebfa #8f9bc0 #5b9dff"),
    ("waterlogged-lab-coat", "Waterlogged Lab Coat (Dark)", "Glacier",
     "#121820 #1a222c #232e3a #2a3644 #314050 #e8f1f8 #98abbd #8fd3ff"),
    ("the-value-of-teamwork", "The Value of Teamwork", "Deep teal",
     "#0b1516 #112021 #192d2f #1e3638 #244043 #e2f2f2 #8bb0b1 #46d0d4"),
    ("mann-co-orange", "Mann Co. Orange", "Rust",
     "#16110e #201914 #2c221c #342821 #3d2f27 #f3ebe4 #b0a091 #d2693c"),
    ("team-spirit", "Team Spirit", "Crimson",
     "#170c0f #211216 #2e1a1f #361f25 #40252c #f6e8eb #b8939b #e5484d"),
    ("the-bitter-taste-of-defeat-and-lime", "The Bitter Taste of Defeat and Lime", "Charcoal and lime",
     "#121312 #1a1c1a #242724 #2b2e2b #333733 #eceeec #9ba09b #b6f23a"),
    ("a-distinctive-lack-of-hue", "A Distinctive Lack of Hue (Dark)", "High contrast",
     "#000000 #0a0a0a #141414 #1c1c1c #5a5a5a #ffffff #c8c8c8 #ffd400"),
    ("peculiarly-drab-tincture", "Peculiarly Drab Tincture (Dark)", "Parchment night",
     "#1a1712 #24201a #302b23 #38322a #423b31 #f3ead9 #b5a88e #c9a86a"),
    ("a-manns-mint", "A Mann's Mint (Dark)", "Aurora",
     "#0e1218 #151b23 #1d2530 #232d39 #2a3544 #e6edf3 #8fa0b3 #3ee0a9"),
)
BUILTIN_THEMES = (LAVENDER, CLASSIC) + tuple(
    Theme(tid, name, dict(zip(PITCHED_ROLES, colors.split())), builtin=True)
    for tid, name, _pitch, colors in PITCHED)
BUILTIN_IDS = tuple(t.id for t in BUILTIN_THEMES)
PITCH_NAMES = {tid: pitch for tid, _name, pitch, _c in PITCHED}
PITCH_NAMES[DEFAULT_THEME] = "Lavender fog"
# The map's own marks keep their colors in every theme (10.13), so each dark built-in's
# map background must leave them readable: the selection outline, Find's highlight, the
# hover outline (colors.SELECT, FIND, HOVER), at least 3:1. The light themes keep the
# same marks on their light maps (the user's choice, 12.13), so the check is the dark
# themes' only.
MIN_MARK_CONTRAST = 3.0

# The eleven light themes (12.13), in View > Theme's Light section's order: the user's
# picks from the light pitch (claude/stage-12-future-list.md section 2), named after
# their Team Fortress 2 paints, with every column of the pitch table ("Map (light)" is
# the map's background). `work_out` gives the rest by its light rules.
LIGHT_ROLES = ("background", "panels", "fields", "buttons", "borders", "text", "muted",
               "accent", "on_accent", "map")
LIGHT_PITCHED = (   # id, name, the ten colors
    ("a-color-similar-to-slate", "A Color Similar to Slate",
     "#e5e9e9 #f3f4f4 #fbfbfb #e1e5e5 #c5cccc #192a2a #507c7c #2f4f4f #ffffff #dce0e0"),
    ("a-deep-commitment-to-purple", "A Deep Commitment to Purple",
     "#e9e4e8 #f5f2f4 #fbfbfb #e6e0e5 #cdc4cb #2b1727 #7c5074 #7d4071 #ffffff #e1dbe0"),
    ("aged-moustache-grey", "Aged Moustache Grey",
     "#e7e7e7 #f4f4f4 #fbfbfb #e3e3e3 #c8c8c8 #212121 #666666 #7e7e7e #ffffff #dedede"),
    ("an-extraordinary-abundance-of-tinge", "An Extraordinary Abundance of Tinge",
     "#dfdfdf #ececec #fbfbfb #dbdbdb #c1c1c1 #212121 #666666 #6b6b6b #ffffff #dedede"),
    ("dark-salmon-injustice", "Dark Salmon Injustice",
     "#edd8d1 #f4e8e3 #fcfbfa #ebd3cb #d7b5aa #2b1c17 #7c5b50 #b8451e #ffffff #ead8d2"),
    ("the-color-of-a-gentlemanns-business-pants", "The Color of a Gentlemann's Business Pants",
     "#edebd1 #f4f3e3 #fcfcfa #ebe8cb #d7d3aa #2b2917 #7c7850 #958813 #2b2917 #eae7d2"),
    ("pink-as-hell-light", "Pink as Hell (Light)",
     "#edd1df #f4e3ec #fcfafb #ebcbdb #d7aac1 #2b1721 #7c5066 #d6006b #ffffff #ead2de"),
    ("waterlogged-lab-coat-light", "Waterlogged Lab Coat (Light)",   # the BLU paint
     "#e6e8e8 #f3f4f4 #fbfbfb #e2e4e4 #c6caca #1c2526 #577175 #6c8d91 #1c2526 #dddfdf"),
    ("a-distinctive-lack-of-hue-light", "A Distinctive Lack of Hue (Light)",
     "#e7e7e7 #f4f4f4 #fbfbfb #e3e3e3 #c8c8c8 #212121 #666666 #141414 #ffffff #dedede"),
    ("peculiarly-drab-tincture-light", "Peculiarly Drab Tincture (Light)",
     "#e7e0d8 #f0ede7 #fcfbfb #e4ddd3 #ccc2b5 #2b2317 #7c6950 #9b733b #ffffff #e4dfd8"),
    ("a-manns-mint-light", "A Mann's Mint (Light)",
     "#dae8d6 #e9f1e6 #fbfcfb #d5e6d1 #b8cfb2 #1b2b17 #597c50 #4c9438 #1b2b17 #dae5d6"),
)
LIGHT_THEMES = tuple(Theme(tid, name, dict(zip(LIGHT_ROLES, colors.split())), builtin=True,
                           light_rules=True) for tid, name, colors in LIGHT_PITCHED)
# Every built-in, dark then light: the new screen's (the old screen has BUILTIN_THEMES).
EVERY_BUILTIN = BUILTIN_THEMES + LIGHT_THEMES
EVERY_BUILTIN_IDS = tuple(t.id for t in EVERY_BUILTIN)
# The empty hex in a light theme (12.13): its map background 12% of the way to its text,
# a soft grey with the theme's tint, 1.25:1 against the map (the dark themes' empty hex
# stands 1.35:1 from Claude Classic's map).
LIGHT_EMPTY_SHARE = 0.12


def empty_hex(theme):
    """The empty hex's color in the new screen: today's dark grey (colors.CELL) in a dark
    theme, a soft grey worked out from a light one (12.13)."""
    from .colors import CELL
    if not theme.is_light():
        return CELL
    c = theme.colors()
    return blend(c["map"], c["text"], LIGHT_EMPTY_SHARE)
THEME_UPDATE = "stage10-default-theme"   # its name in the settings' "theme_updates"


def builtin(theme_id):
    """A built-in theme by its id, dark or light."""
    return next((t for t in EVERY_BUILTIN if t.id == theme_id), None)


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
