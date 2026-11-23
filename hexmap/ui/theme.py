"""Dark theme colors, fonts and ttk styles (the original app's look)."""

import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from ..colors import FG, LINE

IS_MAC = sys.platform == "darwin"

BG = "#111318"
PANEL = "#1a1d24"
TOOLBAR = "#1a1d24"
FIELD = "#252a33"
BUTTON = "#2a303b"
BUTTON_HOVER = "#363d4b"
BORDER = "#2e3440"
MUTED = "#8b93a3"
DISABLED = "#555c69"
ACCENT = "#5b8cff"
ACCENT_HOVER = "#7aa2ff"
WARNING = "#ffb454"
MAP_TAG = "#8fb3ff"     # text color for map-only tags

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
        # Placeholder names ("Cold Ocean" for an unnamed hex) are muted and italic.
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
        focuscolor=PANEL, selectbackground=ACCENT, selectforeground="#ffffff",
        insertcolor=FG, arrowcolor=FG, font=fonts.ui,
    )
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
    st.configure("Bar.TButton", padding=(px(8), px(4)), width=0)
    st.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                 bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT)
    st.map("Accent.TButton", background=[("active", ACCENT_HOVER)],
           lightcolor=[("active", ACCENT_HOVER)], darkcolor=[("active", ACCENT_HOVER)])
    st.configure("TMenubutton", background=BUTTON, foreground=FG, padding=(px(6), px(2)),
                 arrowcolor=FG, font=fonts.small, width=0, **flat)
    st.map("TMenubutton", background=[("active", BUTTON_HOVER)])

    st.configure("Toolbutton", background=BUTTON, foreground=FG, relief="flat",
                 padding=(px(8), px(5)), anchor="center", **flat)
    st.map("Toolbutton",
           relief=[("selected", "flat"), ("pressed", "flat"), ("active", "flat")],
           background=[("selected", "active", ACCENT_HOVER), ("selected", ACCENT),
                       ("active", BUTTON_HOVER)],
           foreground=[("selected", "#ffffff")],
           lightcolor=[("selected", ACCENT)], darkcolor=[("selected", ACCENT)])
    st.configure("Mode.Toolbutton", padding=(px(8), px(5)))   # the Paint | Annotate | Showcase switch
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
                     indicatorforeground="#ffffff", upperbordercolor=BORDER,
                     lowerbordercolor=BORDER, padding=px(2))
        st.map(name, background=[("active", PANEL)],
               indicatorbackground=[("selected", ACCENT), ("alternate", BUTTON_HOVER),
                                    ("pressed", BUTTON_HOVER)])

    entry = dict(fieldbackground=FIELD, foreground=FG, bordercolor=BORDER, lightcolor=FIELD,
                 darkcolor=FIELD, padding=(px(6), px(3)))
    st.configure("TEntry", **entry)
    st.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
    st.configure("Mixed.TEntry", **dict(entry, foreground=MUTED))
    st.configure("Invalid.TEntry", **dict(entry, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE))

    st.configure("TSpinbox", fieldbackground=FIELD, foreground=FG, background=BUTTON,
                 arrowcolor=FG, bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD,
                 padding=(px(6), px(2)))
    st.map("TSpinbox",
           fieldbackground=[("disabled", PANEL)], foreground=[("disabled", DISABLED)],
           arrowcolor=[("disabled", DISABLED)], background=[("active", BUTTON_HOVER)])

    st.configure("TCombobox", fieldbackground=FIELD, foreground=FG, background=BUTTON,
                 arrowcolor=FG, bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD,
                 padding=(px(6), px(2)))
    st.map("TCombobox",
           fieldbackground=[("readonly", FIELD)], foreground=[("readonly", FG)],
           selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", FG)],
           background=[("active", BUTTON_HOVER)])
    root.option_add("*TCombobox*Listbox.background", FIELD)
    root.option_add("*TCombobox*Listbox.foreground", FG)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
    root.option_add("*TCombobox*Listbox.font", fonts.ui)

    st.configure("Treeview", background=FIELD, fieldbackground=FIELD, foreground=FG,
                 bordercolor=BORDER, lightcolor=FIELD, darkcolor=FIELD, rowheight=px(22),
                 font=fonts.ui)
    st.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", "#ffffff")])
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
    return fonts


def text_widget_options(fonts):
    """Options that make tk.Text and tk.Listbox match the theme."""
    return dict(bg=FIELD, fg=FG, insertbackground=FG, selectbackground=ACCENT,
                selectforeground="#ffffff", highlightthickness=1, highlightbackground=BORDER,
                highlightcolor=ACCENT, relief="flat", bd=0, font=fonts.ui)

