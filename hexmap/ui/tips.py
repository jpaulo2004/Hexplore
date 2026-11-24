"""Tooltips on everything (9.06): one helper for every control's tooltip, the texts
for controls that are known by what the user sees (their own text, or the label
beside them), and a fallback that gives any control still without one a short tooltip
the first time the pointer rests on it, so later controls and dialog rows get one too.

A text may name a shortcut as "{key:view.labels}": it shows the command's keys in the
layout in use, " (C)", or nothing when the command has no key.
"""

import re
import tkinter as tk

from .widgets import TreeTooltip, Tooltip

# The controls the fallback looks after (Tk and ttk class names).
CONTROLS = frozenset({
    "TButton", "Button", "TCheckbutton", "Checkbutton", "TRadiobutton", "Radiobutton",
    "TCombobox", "TSpinbox", "Spinbox", "TMenubutton", "Menubutton", "TEntry", "Entry",
    "Listbox", "Scale", "TScale", "Treeview", "Text"})
WRAP = 360
_KEY = re.compile(r"\{key:([a-z_.]+)\}")

# Buttons found in many windows, by their text.
COMMON = {
    "OK": "Keep the changes and close", "Cancel": "Close without changing anything",
    "Close": "Close this window", "Apply": "Use the changes now",
    "Delete": "Delete the one picked", "Remove": "Take the one picked away",
    "Rename...": "Give the one picked a new name", "Duplicate": "Make a copy of the one picked",
    "New...": "Make a new one", "New": "Make a new one", "Edit...": "Change the one picked",
    "Edit": "Change the one picked", "Add...": "Add one", "Add": "Add one",
    "Up": "Move it up the list", "Down": "Move it down the list",
    "Move up": "Move it up the list", "Move down": "Move it down the list",
    "Earlier": "Move it earlier in the list", "Later": "Move it later in the list",
    "Clear": "Empty it", "Browse...": "Pick a file", "Open": "Open it",
    "Choose...": "Pick a color", "Reset": "Put back its default",
    "Set...": "Press a new key for it", "Help": "How this works",
    "Import...": "Read one from a file", "Export...": "Write it to a file",
    "Save": "Save it", "Use": "Use the one picked", "Yes": "Go ahead", "No": "Don't",
    "Swap": "Give the other one your old key", "Move": "Take the key from the other one",
    "Done": "Close this window", "Go": "Go to it", "Next": "The next one",
    "Prev": "The one before", "Photo...": "Use a picture from a file",
    "Copy": "Copy it", "View...": "Look at the one picked",
    "Rename": "Give the one picked a new name", "None": "No color",
    "Syntax help": "How rules are written in Advanced mode",
    "Add to map": "Copy the rule picked into this map",
    "Save rule to library": "Keep the rule in your library, for every map",
    "Unlink from copies": "Make this icon its own, apart from its copies",
    "Keep in my palettes": "Keep this map's palette among your own, for every map",
    "Keep in my icon palettes": "Keep this map's icon palette among your own, for every map",
    "Reset all to defaults": "Put every key back to its default in the layout in use",
    "Add color...": "Add a color swatch", "Add photo...": "Add a photo swatch",
    "Add tag...": "Give it a tag", "New icon...": "Make a new icon",
    "Choose tags...": "Pick the tags", "New tag...": "Make a new tag",
}

# Column headings of lists, by their text.
HEADINGS = {
    "Command": "What the key does", "Shortcut": "Its key in the layout in use",
    "Also": "More keys you gave it", "Swatch": "The swatch's name and color",
    "Kind": "A color or a photo", "Tags": "The tags it gives the hexes",
    "Rule": "The rule, as it reads", "On": "Whether the rule runs",
    "Adds": "The tag the rule adds", "Tag": "The tag's name",
    "Saved in": "Your library (every map) or this map only",
    "Hexes": "How many hexes have it on this Level and Scale",
    "Hex": "The hex", "Name": "Its name", "Type": "What it holds",
    "Options": "The choices of a pick-from-a-list field",
}

# The toolbar and Annotate's toolbar, by text (the tools have their own).
TOOLBAR_TIPS = {
    "Paint": "Paint mode: build the map{key:mode.paint}",
    "Annotate": "Annotate mode: names, notes, tags and icons on the map{key:mode.annotate}",
    "Showcase": "Showcase mode: the map full screen, to show it{key:mode.showcase}",
    "Clear paint": "Take the paint off every hex of the Level you work on (asks first)",
    "Custom...": "Paint with a color of your own",
    "Add tag": "The Tag Stamp adds the current tag",
    "Remove tag": "The Tag Stamp takes the current tag off (or hold Shift)",
    "Details": "Show or hide Hex details",
    "Find": "Search the hexes{key:find.focus}",
    "–": "Fold the toolbar to one line", "+": "Unfold the toolbar",
    "At the hex center": "Stamp icons at the hex's center, not where you click",
}

# The left panel's sections and Hex details, by the control's text or the label beside it.
SECTION_TIPS = {
    "Layers": {
        "Add above": "A new Level over the one you work on",
        "Add below": "A new Level under the one you work on",
        "Add image...": "Import a picture as an image layer, to trace over",
        "Rename...": "Rename the Level or image picked",
        "Move up": "Move the Level or image picked up the stack",
        "Move down": "Move the Level or image picked down the stack",
        "Delete": "Delete the Level or image picked",
        "Add larger": "A bigger Scale: each of its hexes holds several of these",
        "Add smaller": "A smaller Scale: each hex here holds several of its hexes",
        "Remove largest": "Remove the biggest Scale",
        "Remove smallest": "Remove the smallest Scale",
        "Size...": "How many small hexes each big hex holds",
        "Show the big hexes around": "When you look closer at a big hex, also show the six "
                                     "big hexes around it, dimmed. You can paint and tag "
                                     "them too.",
        "X": "The image's center, across (in hexes)",
        "Y": "The image's center, down (in hexes)",
        "Width": "The image's width (in hexes)", "Height": "The image's height (in hexes)",
        "Rotation": "The image's turn, in degrees clockwise",
        "Lock": "Lock the image so the tools work over it",
        "Scales": "The Scales, biggest first: click one to see it",
    },
    "Tags": {
        "+ Tag": "A new tag at the top of the tree",
        "+ Child": "A new tag inside the one picked",
        "Edit": "Change the tag picked", "Delete": "Delete the tag picked",
        "More": "More for the tag picked",
        "Add tag": "The Tag Stamp adds the current tag",
        "Remove tag": "The Tag Stamp takes the current tag off (or hold Shift)",
    },
    "Tag priority": {
        "Move up": "Its color and icon win over the tags below it",
        "Move down": "The tags above it win",
    },
    "Icons": {
        "Stamp at the hex center": "Stamp icons at the hex's center, not where you click",
        "Link icon to tag": "Give an icon tags: every hex with that icon gets them",
    },
    "Find": {
        "Search names, tags, notes and field values": "Type to search the hexes{key:find.focus}",
        "Clear": "Clear the search", "Highlight": "Outline the hexes found on the map",
        "Dim others": "Dim the hexes not found", "Next": "Go to the next hex found",
        "Prev": "Go to the hex found before", "Tags": "Search by tags",
        "Hexes with any of these tags": "Find hexes with any of the tags picked "
                                        "(click to pick several)",
    },
    "Coordinates": {"Open in window": "Open this hex in a window of its own"},
    "Name": {
        "Attachment (file or link)": "A file or a web link that goes with this hex",
        "Browse...": "Pick a file to attach", "Open": "Open the attachment",
        "Clear": "Take the attachment off",
    },
    "Tags ": {   # Hex details' Tags section (the trailing space keeps it apart)
        "Use the big hex's paint and tags": "Copy the big hex's paint and tags onto this one",
    },
    "Links": {
        "Link...": "Link this hex to another one", "Go": "Go to the hex linked",
        "Remove": "Take the link picked away", "Marker...": "The link's mark on the map",
        "Default marker...": "The mark new links get",
    },
    "Fields": {"+ Field for this hex": "A field on this hex only"},
    "Icons ": {   # Hex details' Icons section
        "Top first": "The hex's icons, the one drawn on top first",
        "Edit icons...": "Open the hex's icons in the icon editor",
        "Up": "Draw it higher (over the others)", "Down": "Draw it lower",
        "Delete": "Take the icon off this hex",
    },
}

# Hex details' section titles that share a name with a left-panel section.
DETAILS_KEYS = {"Tags": "Tags ", "Icons": "Icons "}


def resolve(text, app):
    """`text` with each "{key:id}" replaced by the command's keys: " (C)" or ""."""
    def keys(m):
        k = app.shortcut_text(m.group(1)) if app is not None else ""
        return f" ({k})" if k else ""
    return _KEY.sub(keys, text)


def tip(widget, text, app=None, wrap=0):
    """Give `widget` a tooltip: the one helper every control's tooltip goes through. A
    later tooltip replaces an earlier one; keys in the text follow the layout in use."""
    return Tooltip(widget, (lambda: resolve(text, app)) if app is not None else text, wrap=wrap)


def text_of(w):
    try:
        t = str(w.cget("text"))
    except (tk.TclError, AttributeError):
        return ""
    return "" if t.startswith("PY_VAR") else t


def beside(w):
    """The text of the label beside a control: in its grid row, else its nearest
    sibling label (before it, then after it)."""
    master = w.master
    if master is None:
        return ""
    try:
        if w.winfo_manager() == "grid":
            row, col = int(w.grid_info()["row"]), int(w.grid_info()["column"])
            best = None
            for s in master.grid_slaves(row=row):
                c = int(s.grid_info()["column"])
                if s.winfo_class() in ("TLabel", "Label") and c < col and text_of(s):
                    if best is None or c > best[0]:
                        best = (c, text_of(s))
            if best:
                return best[1]
    except (tk.TclError, KeyError, ValueError):
        pass
    sibs = master.winfo_children()
    i = sibs.index(w) if w in sibs else 0
    for j in list(range(i - 1, -1, -1)) + list(range(i + 1, len(sibs))):
        s = sibs[j]
        if s.winfo_class() in ("TLabel", "Label") and text_of(s):
            return text_of(s)
    return ""


def walk(w):
    yield w
    for c in w.winfo_children():
        yield from walk(c)


def apply_tips(container, table, app):
    """Every control in `container` without a tooltip gets the one `table` has for its
    text, or for the label beside it."""
    for w in walk(container):
        if w.winfo_class() not in CONTROLS or hasattr(w, "_tooltip"):
            continue
        for key in (text_of(w), beside(w)):
            if key and key in table:
                tip(w, table[key], app)
                break


def heading_text(tree, column):
    """A list column's tooltip, from its heading's text."""
    try:
        text = str(tree.heading(column, "text"))
    except tk.TclError:
        return ""
    if not text:
        return ""
    return HEADINGS.get(text, f"The {text.lower()} column")


def fallback_text(w):
    """A short tooltip for a control nobody gave one: from its text or its label."""
    cls, text, label = w.winfo_class(), text_of(w), beside(w)
    label = label if label and len(label) <= 40 else ""
    if cls in ("TButton", "Button"):
        if text in COMMON:
            return COMMON[text]
        if text.endswith("..."):
            return f"{text[:-3]} (opens a window)"
        return text
    if cls in ("TCheckbutton", "Checkbutton"):
        return f"“{text}”: tick to turn it on, untick to turn it off" if text else ""
    if cls in ("TRadiobutton", "Radiobutton"):
        return f"Choose “{text}”" if text else ""
    if cls in ("TMenubutton", "Menubutton"):
        return f"{text}: opens a menu" if text else "Opens a menu"
    lead = f"{label.rstrip(':')}: " if label else ""
    if cls == "TCombobox":
        return lead + "pick one from the list"
    if cls in ("TSpinbox", "Spinbox"):
        return lead + "type a number, or click the arrows"
    if cls in ("TEntry", "Entry", "Text"):
        return lead + "type here"
    if cls in ("Scale", "TScale"):
        return lead + "drag to change it"
    if cls == "Listbox":
        return lead + "click one to pick it"
    return ""


class _Headings(TreeTooltip):
    """A list with no tooltip of its own: its column headings get theirs."""

    def __init__(self, tree):
        super().__init__(tree, lambda iid: "")


def install_fallback(root):
    """The first time the pointer rests on a control without a tooltip, give it one
    (fallback_text), so every control has one, in every window."""
    def enter(e):
        w = e.widget
        if not isinstance(w, tk.Misc) or hasattr(w, "_tooltip"):
            return
        try:
            cls = w.winfo_class()
        except tk.TclError:
            return
        if cls not in CONTROLS:
            return
        if cls == "Treeview":
            t = _Headings(w)   # its rows say nothing; its headings do
            t._motion(e)
            return
        text = fallback_text(w)
        if text:
            tip(w, text, wrap=WRAP)._enter()
    root.bind_all("<Enter>", enter, add="+")
