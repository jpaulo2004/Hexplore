"""The current theme's colors (10.13), the fonts and the ttk styles.

The colors below are the current theme's (`hexmap/themes.py` holds the themes): every
part of the window reads them from here when it is drawn (`theme.PANEL`, never a copy
taken at import time), so switching themes, which draws the main window again
(app.set_theme), shows the new colors everywhere. `use(theme)` sets them; Claude
Classic (Stage 9's look) is the one in use until the app picks the user's.
"""

import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from .. import themes
from ..colors import LINE
from . import icon_images
from .icon_images import NORMAL, STATE2, icon_image, scale_of

IS_MAC = sys.platform == "darwin"

# The roles' module names (`theme.PANEL` is the theme's "panels").
ROLE_NAMES = {"background": "BG", "map": "MAP_BG", "panels": "PANEL", "toolbar": "TOOLBAR",
              "fields": "FIELD", "buttons": "BUTTON", "button_hover": "BUTTON_HOVER",
              "borders": "BORDER", "text": "FG", "muted": "MUTED", "disabled": "DISABLED",
              "accent": "ACCENT", "accent_hover": "ACCENT_HOVER", "on_accent": "ON_ACCENT",
              "warning": "WARNING", "map_tag": "MAP_TAG"}
BG = MAP_BG = PANEL = TOOLBAR = FIELD = BUTTON = BUTTON_HOVER = BORDER = ""
FG = MUTED = DISABLED = ACCENT = ACCENT_HOVER = ON_ACCENT = WARNING = MAP_TAG = ""
current = None   # the Theme in use


def use(t):
    """Make `t` (a themes.Theme) the current theme: its colors become this module's. The
    window shows them once it is drawn again (app.set_theme)."""
    global current
    current = t
    g = globals()
    colors = t.colors()
    for role, color in colors.items():
        g[ROLE_NAMES[role]] = color
    icon_images.use_colors(colors)


def is_classic():
    """Whether the current theme looks exactly like Claude Classic (Stage 9's look),
    where Tk's own menus and clam's own state colors stay."""
    return current.colors() == themes.CLASSIC.colors()


use(themes.CLASSIC)

PALETTE = [
    "#e57373", "#f06292", "#ba68c8", "#7986cb", "#4fc3f7", "#4db6ac",
    "#81c784", "#dce775", "#ffd54f", "#ffb74d", "#a1887f", "#90a4ae",
]


class Fonts:
    def __init__(self):
        family = tkfont.nametofont("TkDefaultFont").actual("family")
        mono = tkfont.nametofont("TkFixedFont").actual("family")
        base = 13 if IS_MAC else 10
        self.ui = tkfont.Font(family=family, size=base)
        self.bold = tkfont.Font(family=family, size=base, weight="bold")
        self.big = tkfont.Font(family=family, size=base + 3, weight="bold")
        self.header = tkfont.Font(family=family, size=base - 1, weight="bold")
        self.mono = tkfont.Font(family=mono, size=base)
        self.small = tkfont.Font(family=family, size=base - 1)
        self.small_mono = tkfont.Font(family=mono, size=base - 1)
        # Placeholder names ("Deep Water" for an unnamed hex) are muted and italic.
        self.italic = tkfont.Font(family=family, size=base, slant="italic")
        self.bold_italic = tkfont.Font(family=family, size=base, weight="bold", slant="italic")
        self.big_italic = tkfont.Font(family=family, size=base + 3, weight="bold", slant="italic")
        self.label = tkfont.Font(family=family, size=-12)   # hex labels, resized with zoom


def setup_style(root, px):
    """Configure ttk styles. `px` converts design pixels to screen pixels."""
    fonts = Fonts()
    st = ttk.Style(root)
    try:
        st.theme_use("clam")
    except tk.TclError:
        pass

    st.configure(
        ".", background=PANEL, foreground=FG, fieldbackground=FIELD,
        bordercolor=BORDER, lightcolor=PANEL, darkcolor=PANEL, troughcolor=FIELD,
        focuscolor=PANEL, selectbackground=ACCENT, selectforeground=ON_ACCENT,
        insertcolor=FG, arrowcolor=FG, font=fonts.ui,
    )
    # clam's own colors for some states (greyed text, an unfocused selection, a focused
    # box's border) stay in Claude Classic, which is Stage 9's look; other themes get
    # their own in their place (10.13). Set every time: a switch back must undo them.
    classic = is_classic()

    def pick(clam, ours):
        return clam if classic else ours
    st.map(".", selectforeground=[("!focus", pick("white", FG))],
           selectbackground=[("!focus", pick("#9e9a91", BUTTON_HOVER))],
           foreground=[("disabled", pick("#999999", DISABLED))],
           background=[("disabled", pick("#dcdad5", PANEL)),
                       ("active", pick("#eeebe7", BUTTON_HOVER))])
    focus_border = pick("#4a6984", ACCENT)
    st.configure("TFrame", background=PANEL)
    st.configure("Toolbar.TFrame", background=TOOLBAR)
    st.configure("Field.TFrame", background=FIELD)
    st.configure("TLabel", background=PANEL, foreground=FG)
    st.configure("Muted.TLabel", background=PANEL, foreground=MUTED)
    st.configure("Warn.TLabel", background=PANEL, foreground=WARNING, font=fonts.small)
    st.configure("Hint.TLabel", background=PANEL, foreground=MUTED, font=fonts.small)
    st.configure("Header.TLabel", background=PANEL, foreground=MUTED, font=fonts.header)
    st.configure("Sub.TLabel", background=PANEL, foreground=MUTED, font=fonts.small)
    st.configure("Title.TLabel", background=PANEL, foreground=FG, font=fonts.bold)
    st.configure("Big.TLabel", background=PANEL, foreground=FG, font=fonts.big)
    st.configure("Toolbar.TLabel", background=TOOLBAR, foreground=MUTED)
    st.configure("Status.TLabel", background=TOOLBAR, foreground=MUTED, font=fonts.small)
    st.configure("Info.TLabel", background=FIELD, foreground=FG, font=fonts.mono,
                 padding=(px(10), px(8)))
    st.configure("InfoMore.TLabel", background=FIELD, foreground=MUTED, font=fonts.mono,
                 padding=(px(10), 0, px(10), px(8)))

    flat = dict(bordercolor=BORDER, lightcolor=BUTTON, darkcolor=BUTTON)
    st.configure("TButton", background=BUTTON, foreground=FG, padding=(px(10), px(4)), **flat)
    st.map("TButton",
           background=[("disabled", PANEL), ("pressed", ACCENT), ("active", BUTTON_HOVER)],
           foreground=[("disabled", DISABLED)],
           lightcolor=[("pressed", ACCENT), ("active", BUTTON_HOVER)],
           darkcolor=[("pressed", ACCENT), ("active", BUTTON_HOVER)])
    st.configure("Small.TButton", padding=(px(6), px(2)), font=fonts.small, width=0)
    # The toolbar is one row (9.03), so its buttons are a little tighter to fit 1280 px.
    st.configure("Bar.TButton", padding=(px(5), px(4)), width=0)
    st.configure("Accent.TButton", background=ACCENT, foreground=ON_ACCENT,
                 bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    st.map("Accent.TButton", background=[("active", ACCENT_HOVER)],
           lightcolor=[("active", ACCENT_HOVER)], darkcolor=[("active", ACCENT_HOVER)])
    st.configure("TMenubutton", background=BUTTON, foreground=FG, padding=(px(6), px(2)),
                 arrowcolor=FG, font=fonts.small, width=0, **flat)
    st.map("TMenubutton", background=[("active", BUTTON_HOVER)])

    st.configure("Toolbutton", background=BUTTON, foreground=FG, relief="flat",
                 padding=(px(5), px(5)), anchor="center", **flat)
    st.map("Toolbutton",
           relief=[("selected", "flat"), ("pressed", "flat"), ("active", "flat")],
           background=[("selected", "active", ACCENT_HOVER), ("selected", ACCENT),
                       ("active", BUTTON_HOVER)],
           foreground=[("selected", ON_ACCENT)],
           lightcolor=[("selected", ACCENT)], darkcolor=[("selected", ACCENT)])
    st.configure("Mode.Toolbutton", padding=(px(5), px(5)))   # the Paint | Annotate | Showcase switch
    st.configure("Small.Toolbutton", padding=(px(7), px(3)), font=fonts.small)
    st.configure("Strip.TButton", background=PANEL, foreground=MUTED, padding=(px(1), px(8)),
                 bordercolor=PANEL, lightcolor=PANEL, darkcolor=PANEL, font=fonts.bold)
    st.map("Strip.TButton", background=[("active", BUTTON_HOVER)], foreground=[("active", FG)])
    st.configure("Section.TButton", background=PANEL, foreground=MUTED, font=fonts.header,
                 anchor="w", padding=(0, px(2)), bordercolor=PANEL, lightcolor=PANEL,
                 darkcolor=PANEL)
    st.map("Section.TButton", background=[("active", PANEL)], foreground=[("active", FG)])

    for name in ("TCheckbutton", "TRadiobutton"):
        st.configure(name, background=PANEL, foreground=FG, indicatorbackground=FIELD,
                     indicatorforeground=ON_ACCENT, upperbordercolor=BORDER,
                     lowerbordercolor=BORDER, padding=px(2))
        st.map(name, background=[("active", PANEL)],
               indicatorbackground=[("selected", ACCENT), ("alternate", BUTTON_HOVER),
                                    ("pressed", BUTTON_HOVER)],
               indicatorforeground=[("disabled", pick("#999999", DISABLED))])
    # On the tools' options row (11.16, Erase's "Make inherited icons permanent?").
    st.configure("Toolbar.TCheckbutton", background=TOOLBAR, font=fonts.small)
    st.map("Toolbar.TCheckbutton", background=[("active", TOOLBAR)])

    entry = dict(fieldbackground=FIELD, foreground=FG, bordercolor=BORDER, lightcolor=FIELD,
                 darkcolor=FIELD, padding=(px(6), px(3)))
    st.configure("TEntry", **entry)
    st.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)],
           background=[("readonly", pick("#dcdad5", FIELD))])
    st.configure("Mixed.TEntry", **dict(entry, foreground=MUTED))
    st.configure("Invalid.TEntry", **dict(entry, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE))

    st.configure("TSpinbox", fieldbackground=FIELD, foreground=FG, background=BUTTON,
                 arrowcolor=FG, bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD,
                 padding=(px(6), px(2)))
    st.map("TSpinbox",
           fieldbackground=[("disabled", PANEL)], foreground=[("disabled", DISABLED)],
           arrowcolor=[("disabled", DISABLED)], background=[("active", BUTTON_HOVER)],
           bordercolor=[("focus", focus_border)])

    st.configure("TCombobox", fieldbackground=FIELD, foreground=FG, background=BUTTON,
                 arrowcolor=FG, bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD,
                 padding=(px(6), px(2)))
    st.map("TCombobox",
           fieldbackground=[("readonly", FIELD)], foreground=[("readonly", FG)],
           selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", FG)],
           background=[("active", BUTTON_HOVER)], bordercolor=[("focus", focus_border)],
           arrowcolor=[("disabled", pick("#999999", DISABLED))])
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", ON_ACCENT)
    root.option_add("*TCombobox*Listbox.font", fonts.ui)
    _menu_colors(root)

    st.configure("Treeview", background=FIELD, fieldbackground=FIELD, foreground=FG,
                 bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD, rowheight=px(22),
                 font=fonts.ui)
    st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", ON_ACCENT)],
           bordercolor=[("focus", focus_border)])
    st.configure("Treeview.Heading", background=BUTTON, foreground=MUTED, font=fonts.small,
                 bordercolor=BORDER, lightcolor=BUTTON, darkcolor=BUTTON, relief="flat")
    st.map("Treeview.Heading", background=[("active", BUTTON_HOVER)])
    st.configure("Check.Treeview", rowheight=px(21))
    # The Levels list (7.16): each row starts with its eye, with no room kept for the
    # branch arrow a flat list never has.
    st.configure("Levels.Treeview", rowheight=px(21))
    st.layout("Levels.Treeview.Item", [("Treeitem.padding", {"sticky": "nswe", "children": [
        ("Treeitem.image", {"side": "left", "sticky": ""}),
        ("Treeitem.text", {"sticky": "nswe"})]})])
    # The row chosen in a checklist (for the tag buttons beside it) shows quietly.
    st.map("Check.Treeview", background=[("selected", BUTTON_HOVER)],
           foreground=[("selected", FG)])

    st.configure("Horizontal.TScale", background=ACCENT, troughcolor=FIELD, gripcount=0,
                 bordercolor=PANEL, lightcolor=ACCENT, darkcolor=ACCENT)
    st.map("Horizontal.TScale", background=[("active", ACCENT_HOVER)])
    st.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=FIELD,
                 bordercolor=BORDER, lightcolor=ACCENT, darkcolor=ACCENT)
    st.configure("TSeparator", background=BORDER)
    for orient in ("Vertical", "Horizontal"):
        st.configure(f"{orient}.TScrollbar", background=BUTTON, troughcolor=PANEL,
                     bordercolor=PANEL, arrowcolor=MUTED, lightcolor=BUTTON, darkcolor=BUTTON,
                     gripcount=0)
        st.map(f"{orient}.TScrollbar", background=[("active", BUTTON_HOVER)])
    _image_elements(root, st, px)
    return fonts


# Tk's own widgets' small parts as images from the icon set (9.18): the element each
# replaces in clam's layouts, and its images: (the states that show another image and
# its id, the first image's id, a color to lay them over). "--state2" names an icon's
# second state.
IMAGE_ELEMENTS = (
    ("Checkbutton.indicator",
     [(("disabled", "selected"), "ttk-check-on-disabled"), (("disabled",), "ttk-check-disabled"),
      (("alternate",), "ttk-check-mixed"), (("selected",), "ttk-check-on")], "ttk-check",
     "PANEL"),
    ("Radiobutton.indicator",
     [(("disabled", "selected"), "ttk-radio-on-disabled"), (("disabled",), "ttk-radio-disabled"),
      (("selected",), "ttk-radio-on")], "ttk-radio", "PANEL"),
    ("Combobox.downarrow",
     [(("disabled",), "ttk-combo-arrow--state2")], "ttk-combo-arrow", None),
    ("Vertical.Scrollbar.uparrow",
     [(("pressed",), "ttk-scroll-up--state2"), (("active",), "ttk-scroll-up--state2")],
     "ttk-scroll-up", None),
    ("Vertical.Scrollbar.downarrow",
     [(("pressed",), "ttk-scroll-down--state2"), (("active",), "ttk-scroll-down--state2")],
     "ttk-scroll-down", None),
    ("Horizontal.Scrollbar.leftarrow",
     [(("pressed",), "ttk-scroll-left--state2"), (("active",), "ttk-scroll-left--state2")],
     "ttk-scroll-left", None),
    ("Horizontal.Scrollbar.rightarrow",
     [(("pressed",), "ttk-scroll-right--state2"), (("active",), "ttk-scroll-right--state2")],
     "ttk-scroll-right", None),
    ("Spinbox.uparrow",
     [(("pressed",), "ttk-spin-up--state2"), (("active",), "ttk-spin-up--state2")],
     "ttk-spin-up", None),
    ("Spinbox.downarrow",
     [(("pressed",), "ttk-spin-down--state2"), (("active",), "ttk-spin-down--state2")],
     "ttk-spin-down", None),
)
LAYOUTS = ("TCheckbutton", "TRadiobutton", "TCombobox", "Vertical.TScrollbar",
           "Horizontal.TScrollbar", "TSpinbox")


def _image(root, px, name, bg):
    """An icon's image; "<id>--state2" names its second state."""
    icon, _, second = name.partition("--")
    return icon_image(icon, scale_of(px), STATE2 if second else NORMAL, root, bg)


def _image_elements(root, st, px):
    """Smooth checkboxes, radio buttons and arrows (9.18): image elements made from the
    icon set, swapped into clam's layouts in place of its drawn ones. Each UI scale has
    its own ("hx150.Checkbutton.indicator"), so a window drawn again at another scale
    (9.19) gets its own size. ttk can't change or remove an element once made, so each
    shows images of its own, kept with the window, whose pixels are copied from the
    current theme's icons every time the styles are set (a theme switch, 10.13)."""
    prefix = f"hx{round(scale_of(px) * 100)}."
    store = root.__dict__.setdefault("_hexplore_element_images", {})

    def image(name, bg):
        src = _image(root, px, name, globals()[bg] if bg else None)   # "PANEL": the theme's
        img = store.get((prefix, name))
        if img is None:
            img = store[(prefix, name)] = tk.PhotoImage(master=root, width=src.width(),
                                                        height=src.height())
        img.blank()
        img.tk.call(str(img), "copy", str(src))
        return img
    swap = {}
    for old, states, base, bg in IMAGE_ELEMENTS:
        new = prefix + old
        spec = [state + (image(name, bg),) for state, name in states]
        first = image(base, bg)
        if new not in st.element_names():
            pad = (0, 0, px(6), 0) if old.endswith("indicator") else 0
            st.element_create(new, "image", first, *spec, sticky="", padding=pad)
        swap[old] = new

    def walk(layout):
        return [(swap.get(_original(name), name),
                 dict(opts, children=walk(opts["children"])) if "children" in opts else opts)
                for name, opts in layout]
    for style in LAYOUTS:
        st.layout(style, walk(st.layout(style)))


def _original(element):
    """clam's element an image element stands for: "hx100.Spinbox.uparrow" for
    "Spinbox.uparrow"."""
    return element.split(".", 1)[1] if element.startswith("hx") else element


MENU_OPTIONS = ("background", "foreground", "activeBackground", "activeForeground",
                "disabledForeground", "selectColor")


def _menu_colors(root):
    """Menus take the theme's colors where Tk lets them (Linux; Windows and macOS draw
    their own menus): the panels and the text, the accent under the pointer. Claude
    Classic keeps Tk's own menus, as Stage 9 did. Menus made from now on follow."""
    defaults = root.__dict__.get("_hexplore_menu_defaults")
    if defaults is None:
        m = tk.Menu(root)
        defaults = {k: str(m.cget(k.lower())) for k in MENU_OPTIONS}
        m.destroy()
        root._hexplore_menu_defaults = defaults
    colors = defaults if is_classic() else dict(zip(
        MENU_OPTIONS, (PANEL, FG, ACCENT, ON_ACCENT, DISABLED, FG)))
    for key, color in colors.items():
        root.option_add("*Menu." + key, color)


def text_widget_options(fonts):
    """Options that make tk.Text and tk.Listbox match the theme."""
    return dict(bg=FIELD, fg=FG, insertbackground=FG, selectbackground=ACCENT,
                selectforeground=ON_ACCENT, highlightthickness=1, highlightbackground=BORDER,
                highlightcolor=ACCENT, relief="flat", bd=0, font=fonts.ui)
