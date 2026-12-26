"""Keyboard shortcuts for the main window: the commands, their default keys, and the
user's changes to them. No tkinter here.

A key is stored as a "spec" string: modifiers in a fixed order (Ctrl, Alt, Shift),
then the Tk keysym, with letters in lower case. "q", "Shift+Tab", "Ctrl+Shift+z",
"F1", "plus", "Prior" (Page Up). "Ctrl" means Command on macOS.

Only the commands you change are stored (settings.json, "shortcuts"), so a later
version can add commands and defaults without overwriting your choices.

The defaults come in two layouts (9.02): Orthodox, the user's own keys under the left
hand, and Southpaw, its mirror on the right of the keyboard for the mouse in the left
hand. Edit > Shortcuts... switches between them ("shortcut_layout"); keys you set
yourself stay as you set them.

Some commands may belong to one tool (TOOL_OF) and only work while it is the tool
(S7-45; a standing rule since Stage 10). Their keys are kept apart from the other
commands' keys: while that tool is active they are looked up first. Stage 9's only ones
(the Tag Stamp's walk through the tag tree) went with that tool in Stage 10, so every
command today is universal: picking tools, view toggles, panning and zooming, Levels and
Scales, modes, Find, file and edit commands.
"""

# Commands in the order the Shortcuts window and the Help list show them.
# (id, label, group, default keys)
GROUPS = ("Tools", "View", "Levels and Scales", "Modes", "Find", "File", "Edit")
COMMANDS = (
    # The Orthodox layout (9.02), the user's own: one key each, no second keys. Stage 10
    # (10.01): the Tag Stamp went, Move is 4, Erase Q, the Route Tool W, the Portal Tool
    # E; R is free.
    ("tool.select", "Select tool", "Tools", ("1",)),
    ("tool.paint", "Swatch Tool", "Tools", ("2",)),
    ("tool.stamp", "Icon Tool", "Tools", ("3",)),
    ("tool.move", "Move tool", "Tools", ("4",)),
    ("tool.erase", "Erase tool", "Tools", ("q",)),
    ("tool.path", "Route Tool", "Tools", ("w",)),   # Southpaw: O
    ("tool.link", "Portal Tool", "Tools", ("e",)),   # Southpaw: I
    ("tool.token", "Token Tool", "Tools", ("r",)),   # Southpaw: U
    ("view.fit", "Fit grid to window", "View", ("f",)),
    ("view.zoom_in", "Zoom in", "View", ()),        # the wheel zooms
    ("view.zoom_out", "Zoom out", "View", ()),
    ("view.labels", "Coordinate labels", "View", ("c",)),
    ("view.gaps", "Hex borders", "View", ("v",)),   # 9.16; Southpaw: M
    ("view.pan_left", "Pan left", "View", ("Alt+a",)),
    ("view.pan_right", "Pan right", "View", ("Alt+d",)),
    ("view.pan_up", "Pan up", "View", ("Alt+w",)),
    ("view.pan_down", "Pan down", "View", ("Alt+s",)),
    ("view.hover", "Hover window", "View", ()),
    # View > Routes in the Hover Window (11.07), no keys.
    ("view.hover_crossing", "Crossing routes in the hover window", "View", ()),
    ("view.hover_bordering", "Bordering routes in the hover window", "View", ()),
    ("view.hover_endpoints", "Endpoint routes in the hover window", "View", ()),
    # 13.09: held, every hover effect stays as it is (the new screen); Space in both
    # layouts (Space has no mirror place).
    ("view.freeze_hover", "Hold to freeze hover", "View", ("space",)),
    ("view.auto_expand", "Auto-expand canvas", "View", ()),
    ("view.other_routes", "Routes from other Levels", "View", ()),     # 11.05, no key
    ("view.other_portals", "Portals from other Levels", "View", ()),
    ("level.down", "Level down", "Levels and Scales", ("z",)),
    ("level.up", "Level up", "Levels and Scales", ("x",)),
    # The id is Stage 6's ("ghost"), so keys you chose for it still work.
    ("level.ghost", "Show other Levels", "Levels and Scales", ("g",)),
    ("scale.up", "Back up one Scale", "Levels and Scales", ("b",)),
    ("scale.dive", "Next smaller Scale at the selected hex", "Levels and Scales", ()),
    ("mode.paint", "Paint mode", "Modes", ("F1",)),
    ("mode.annotate", "Annotate mode", "Modes", ("F2",)),
    ("mode.showcase", "Showcase mode", "Modes", ("F3",)),
    ("mode.next", "Next mode", "Modes", ("Tab",)),
    ("mode.previous", "Previous mode", "Modes", ("Shift+Tab",)),
    ("find.focus", "Find hexes", "Find", ("Ctrl+f",)),
    ("file.new", "New map", "File", ()),
    ("file.open", "Open map", "File", ()),
    ("file.save", "Save", "File", ("Ctrl+s",)),
    ("file.save_as", "Save as", "File", ("Ctrl+Shift+s",)),
    ("file.export", "Export image", "File", ("Ctrl+e",)),
    ("edit.undo", "Undo", "Edit", ("Ctrl+z",)),
    ("edit.redo", "Redo", "Edit", ("Ctrl+y",)),
    ("edit.clear_selection", "Clear selection (leave Showcase)", "Edit", ("Escape",)),
    ("edit.placeholder", "Placeholder names...", "Edit", ()),
    ("edit.rules", "Auto-tag rules...", "Edit", ()),
    ("edit.palettes", "Palettes...", "Edit", ()),
    ("edit.icon_palettes", "Icon palettes...", "Edit", ()),
    ("edit.path_styles", "Route palettes...", "Edit", ()),   # 9.14; 10.07 its manager
    ("edit.shortcuts", "Shortcuts...", "Edit", ()),
)
COMMAND_IDS = tuple(c[0] for c in COMMANDS)
LABELS = {c[0]: c[1] for c in COMMANDS}
GROUP_OF = {c[0]: c[2] for c in COMMANDS}
DEFAULTS = {c[0]: tuple(c[3]) for c in COMMANDS}   # the Orthodox layout
# Commands that are gone: a key the user gave one is dropped, not kept (the Fill tool
# became Shift+click with the Paintbrush in 8.07; the Tag Stamp and its walk through the
# tag tree went in 10.01).
REMOVED = frozenset({"tool.fill", "tool.tags", "brush.up", "brush.down", "brush.collapse",
                     "brush.expand"})
# Commands that only work while one tool is active: command id -> tool (none today).
TOOL_OF = {}
# Stage 9's Orthodox defaults, for the one-time updates: 9.02's (S9-4) and 10.01's.
STAGE9_DEFAULTS = dict(DEFAULTS, **{
    "tool.tags": ("4",), "tool.move": ("q",), "tool.erase": ("w",), "tool.path": ("e",),
    "tool.link": ("r",), "brush.up": ("Shift+w",), "brush.down": ("Shift+s",),
    "brush.collapse": ("Shift+a",), "brush.expand": ("Shift+d",)})

# ------------------------------------------------------------ layouts (9.02)
ORTHODOX, SOUTHPAW = "orthodox", "southpaw"
LAYOUTS = (ORTHODOX, SOUTHPAW)
LAYOUT_NAMES = {ORTHODOX: "Orthodox", SOUTHPAW: "Southpaw"}
# Southpaw puts every key at its mirror place on the right of the keyboard: rows of five
# keys swap end for end, F1 to F6 swap with F12 to F7, and Tab with Backslash.
_MIRROR = {}
for _left, _right in (("1 2 3 4 5", "0 9 8 7 6"), ("q w e r t", "p o i u y"),
                      ("a s d f g", "semicolon l k j h"),
                      ("z x c v b", "slash period comma m n"), ("Tab", "backslash")):
    for _a, _b in zip(_left.split(), _right.split()):
        _MIRROR[_a], _MIRROR[_b] = _b, _a
for _i in range(1, 7):
    _MIRROR[f"F{_i}"], _MIRROR[f"F{13 - _i}"] = f"F{13 - _i}", f"F{_i}"
# Directions keep their meaning: W, A, S, D (up, left, down, right) become O, K, L and
# ; (up, left, down, right under the right hand), not the positional ;, L, K.
_DIRECTIONAL_MIRROR = dict(_MIRROR, a="k", d="semicolon", k="a", semicolon="d")
DIRECTIONAL = frozenset({"view.pan_left", "view.pan_right", "view.pan_up", "view.pan_down",
                         # Stage 9's Tag Stamp walk, for its mirror in STAGE9_SOUTHPAW
                         "brush.up", "brush.down", "brush.collapse", "brush.expand"})


def mirror_spec(spec, directional=False):
    """A key's Southpaw mirror (or the reverse). Ctrl shortcuts, Esc and keys with no
    mirror place stay as they are."""
    mods, key = split(spec)
    if "Ctrl" in mods:
        return spec
    table = _DIRECTIONAL_MIRROR if directional else _MIRROR
    if key not in table:
        return spec
    return "".join(("Alt+" if "Alt" in mods else "", "Shift+" if "Shift" in mods else "",
                    table[key]))


def drop_new_defaults(stored):
    """The one-time update to the Orthodox defaults (9.02): the user's own keys were
    made the defaults, so a saved entry equal to its command's new default (Stage 9's)
    is dropped (it would otherwise count as the user's own and not follow the Southpaw
    switch). Every entry that differs is kept, and so are unknown commands'."""
    if not isinstance(stored, dict):
        return {}
    out = {}
    for cid, keys in stored.items():
        if (cid in STAGE9_DEFAULTS and isinstance(keys, list)
                and keys == list(STAGE9_DEFAULTS[cid])):
            continue
        out[cid] = keys
    return out


def drop_stage9_defaults(stored):
    """The one-time update to Stage 10's tool keys (10.01): a saved entry equal to
    Stage 9's default for its command, in either layout, is dropped, so it follows
    Stage 10's defaults; so are the keys of commands that went (the Tag Stamp's).
    Every other entry is kept as the user set it, unknown commands' too."""
    if not isinstance(stored, dict):
        return {}
    out = {}
    for cid, keys in stored.items():
        if cid in REMOVED:
            continue
        if cid in STAGE9_DEFAULTS and isinstance(keys, list) and keys in (
                list(STAGE9_DEFAULTS[cid]), list(STAGE9_SOUTHPAW[cid])):
            continue
        out[cid] = keys
    return out


# The one-time updates, by their names in the settings' "shortcut_updates".
STAGE9_KEYS = "stage9-orthodox-keys"    # 9.02: the user's own keys became the defaults
STAGE10_KEYS = "stage10-tool-keys"      # 10.01: Stage 10's tool keys


def run_shortcut_updates(settings):
    """Run the one-time key updates the settings haven't had, in order, and record
    them: 9.02's (drop_new_defaults), then 10.01's (drop_stage9_defaults), which also
    drops the Tag Stamp's settings ("brush_pins", "brush_recent"). A new setup runs
    them too (on nothing)."""
    done = settings.get("shortcut_updates")
    done = [u for u in done if isinstance(u, str)] if isinstance(done, list) else []
    if STAGE9_KEYS not in done:
        settings.set("shortcuts", drop_new_defaults(settings.get("shortcuts")))
        done = done + [STAGE9_KEYS]
    if STAGE10_KEYS not in done:
        settings.set("shortcuts", drop_stage9_defaults(settings.get("shortcuts")))
        for gone in ("brush_pins", "brush_recent"):
            settings.values.pop(gone, None)
        done = done + [STAGE10_KEYS]
    settings.set("shortcut_updates", done)


# Keys kept free for commands still to come. Not bound now; the Shortcuts window warns
# before you give one of them to another command. (Stage 6 used the last of them.)
RESERVED = {}

MODIFIER_KEYSYMS = frozenset({
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R", "Meta_L", "Meta_R",
    "Super_L", "Super_R", "Caps_Lock", "Num_Lock", "ISO_Level3_Shift", "Mode_switch",
    "Hyper_L", "Hyper_R", "Win_L", "Win_R", "Option_L", "Option_R", "Command_L", "Command_R",
})
# Keys that keep Shift as part of the shortcut. For any other key (punctuation), Shift
# is already part of the key itself: "+" is Shift+= on many keyboards.
_SHIFTABLE = frozenset({
    "Tab", "Return", "BackSpace", "space", "Escape", "Home", "End", "Prior", "Next", "Insert",
    "Delete", "Left", "Right", "Up", "Down",
} | {f"F{i}" for i in range(1, 25)} | set("0123456789"))

# Shift with a punctuation key arrives as its shifted character ("colon" for Shift+;).
# Southpaw needs Shift+; and Shift+backslash (9.02): with Shift held these are stored as
# the unshifted key with Shift, so they show and match as typed whatever Tk calls them.
_SHIFTED = {"colon": "semicolon", "bar": "backslash", "less": "comma", "greater": "period",
            "question": "slash"}
_SHIFTABLE = _SHIFTABLE | frozenset(_SHIFTED.values())

_NAMES = {
    "plus": "+", "minus": "-", "equal": "=", "underscore": "_", "KP_Add": "Keypad +",
    "KP_Subtract": "Keypad -", "KP_Multiply": "Keypad *", "KP_Divide": "Keypad /",
    "KP_Enter": "Keypad Enter", "Prior": "Page Up", "Next": "Page Down", "Escape": "Esc",
    "space": "Space", "Return": "Enter", "BackSpace": "Backspace", "bracketleft": "[",
    "bracketright": "]", "braceleft": "{", "braceright": "}", "period": ".", "comma": ",",
    "semicolon": ";", "colon": ":", "apostrophe": "'", "quotedbl": '"', "slash": "/",
    "backslash": "\\", "grave": "`", "asciitilde": "~", "exclam": "!", "at": "@",
    "numbersign": "#", "dollar": "$", "percent": "%", "asciicircum": "^", "ampersand": "&",
    "asterisk": "*", "parenleft": "(", "parenright": ")", "less": "<", "greater": ">",
    "question": "?", "bar": "|",
}

# Tk 9 can report a punctuation key by its character ("\\", ";"), Tk 8.6 by its name
# ("backslash"): specs always use the name.
_CHAR_KEYSYMS = {v: k for k, v in _NAMES.items() if len(v) == 1}

SHIFT, CTRL_BIT = 0x1, 0x4


def modifiers(state, platform):
    """(ctrl, alt, shift) from a Tk event state. `platform` is "win", "mac" or "x11".
    Caps Lock (0x2) and Num Lock are ignored."""
    shift = bool(state & SHIFT)
    if platform == "mac":
        return bool(state & 0x8 or state & CTRL_BIT), bool(state & 0x10), shift
    if platform == "win":
        return bool(state & CTRL_BIT), bool(state & 0x20000), shift
    return bool(state & CTRL_BIT), bool(state & 0x8), shift


def _is_letter(keysym, char=""):
    if len(keysym) == 1:
        return keysym.isalpha()
    return bool(char) and len(char) == 1 and char.isalpha()


def make_spec(keysym, ctrl=False, alt=False, shift=False, char=""):
    """The spec for a key press, or None for a modifier key on its own."""
    if not keysym or keysym in MODIFIER_KEYSYMS or keysym == "??":
        return None
    if len(keysym) == 1 and not keysym.isalnum():
        keysym = _CHAR_KEYSYMS.get(keysym, keysym)
    if keysym == "ISO_Left_Tab":   # Shift+Tab on Linux
        keysym, shift = "Tab", True
    if shift and keysym in _SHIFTED:
        keysym = _SHIFTED[keysym]
    letter = _is_letter(keysym, char)
    if letter:
        keysym = keysym.lower()
    elif keysym not in _SHIFTABLE and not keysym.startswith("KP_"):
        shift = False
    return "".join(("Ctrl+" if ctrl else "", "Alt+" if alt else "",
                    "Shift+" if shift else "", keysym))


def event_spec(keysym, state, platform, char=""):
    ctrl, alt, shift = modifiers(state, platform)
    return make_spec(keysym, ctrl, alt, shift, char)


def split(spec):
    """(set of modifier names, keysym)."""
    parts = spec.split("+")
    # "plus" is a keysym name, so a literal "+" never appears in a spec.
    return set(parts[:-1]), parts[-1]


def has_modifier(spec, name):
    return name in split(spec)[0]


def display(spec, mac=False):
    """How a spec is shown: "Ctrl+Shift+Z", "Page Up", "Cmd+O" on macOS."""
    mods, key = split(spec)
    if len(key) == 1:
        key = key.upper()
    else:
        key = _NAMES.get(key, key)
    out = []
    if "Ctrl" in mods:
        out.append("Cmd" if mac else "Ctrl")
    if "Alt" in mods:
        out.append("Option" if mac else "Alt")
    if "Shift" in mods:
        out.append("Shift")
    out.append(key)
    return "+".join(out)


def is_valid_spec(spec):
    if not isinstance(spec, str) or not spec:
        return False
    mods, key = split(spec)
    return bool(key) and mods <= {"Ctrl", "Alt", "Shift"} and key not in MODIFIER_KEYSYMS


class Shortcuts:
    """The current key for every command: the defaults with your changes on top."""

    def __init__(self, stored=None, layout=ORTHODOX):
        self.layout = layout if layout in LAYOUTS else ORTHODOX
        self.overrides = {}   # command id -> list of specs, only for changed commands
        self.unknown = {}     # entries for commands this version doesn't have, kept on save
        self.listeners = []
        if isinstance(stored, dict):
            for cid, keys in stored.items():
                if not isinstance(keys, list):
                    continue
                keys = [k for k in keys if is_valid_spec(k)]
                if cid in DEFAULTS:
                    self.overrides[cid] = _dedupe(keys)
                elif isinstance(cid, str) and cid not in REMOVED:
                    self.unknown[cid] = keys
        self._build()

    @property
    def defaults(self):
        """Every command's default keys in the layout in use."""
        return LAYOUT_DEFAULTS[self.layout]

    def set_layout(self, layout):
        """Orthodox or Southpaw: every default changes at once; your own keys stay."""
        if layout in LAYOUTS and layout != self.layout:
            self.layout = layout
            self._changed()

    # ------------------------------------------------------------ reading
    def _build(self):
        """Work out every command's keys. A key you gave a command wins over the same
        key in another command's defaults (of the same scope: see TOOL_OF)."""
        claimed = {}
        for cid in COMMAND_IDS:
            for spec in self.overrides.get(cid, ()):
                claimed.setdefault((TOOL_OF.get(cid), spec), cid)
        self._keys = {}
        for cid in COMMAND_IDS:
            scope = TOOL_OF.get(cid)
            if cid in self.overrides:
                keys = [k for k in self.overrides[cid] if claimed.get((scope, k)) == cid]
            else:
                keys = [k for k in self.defaults[cid] if claimed.get((scope, k), cid) == cid]
            self._keys[cid] = keys
        self._owner = {}   # (scope, spec) -> command id
        for cid in COMMAND_IDS:
            for spec in self._keys[cid]:
                self._owner.setdefault((TOOL_OF.get(cid), spec), cid)

    def keys(self, cid):
        return list(self._keys.get(cid, ()))

    def owner(self, spec, scope=None):
        """The command a key runs: among the commands of every tool (scope None), or
        among one tool's own commands (scope: the tool's id)."""
        return self._owner.get((scope, spec))

    def lookup(self, spec, tool=None):
        """The command for a key press. While `tool` is active its own commands come
        first. A Shift+letter with no command of its own runs the plain letter's
        command, so Shift doesn't get in the way. Not with Ctrl: Ctrl+Shift+Z isn't
        Undo (it was Redo's second key before 9.02)."""
        if spec is None:
            return None
        if tool is not None and (tool, spec) in self._owner:
            return self._owner[(tool, spec)]
        cid = self._owner.get((None, spec))
        if cid is None:
            mods, key = split(spec)
            if "Shift" in mods and "Ctrl" not in mods and len(key) == 1 and key.isalpha():
                mods.discard("Shift")
                cid = self._owner.get((None, make_spec(key, "Ctrl" in mods, "Alt" in mods)))
        return cid

    def label(self, cid, mac=False, joiner=" or ", limit=None):
        """The keys of a command as text: "W or 2"."""
        keys = self.keys(cid)
        if limit is not None:
            keys = keys[:limit]
        return joiner.join(display(k, mac) for k in keys)

    def accelerator(self, cid, mac=False):
        """What a menu shows next to a command: its first key."""
        return self.label(cid, mac, limit=1)

    def is_default(self, cid=None):
        if cid is None:
            return not self.overrides
        return cid not in self.overrides

    # ------------------------------------------------------------ changing
    def _set(self, cid, keys):
        keys = _dedupe(keys)
        if keys == list(self.defaults[cid]) and all(self._claimed_by(k, TOOL_OF.get(cid)) in (None, cid)
                                               for k in keys):
            self.overrides.pop(cid, None)
        else:
            self.overrides[cid] = keys

    def _claimed_by(self, spec, scope=None):
        for cid, keys in self.overrides.items():
            if spec in keys and TOOL_OF.get(cid) == scope:
                return cid
        return None

    def assign(self, cid, spec, replace=True, swap=False):
        """Give `spec` to `cid`. With replace, it takes the place of the command's first
        key; otherwise it is added. If another command has the key, swap gives that
        command the replaced key (when there is one); otherwise the other command just
        loses it. Returns the other command's id, or None."""
        mine = self.keys(cid)
        other = self.owner(spec, TOOL_OF.get(cid))
        if other == cid:
            # A key it already has: Set makes it the first key, Add changes nothing.
            if replace:
                mine.remove(spec)
                mine.insert(0, spec)
            self._set(cid, mine)
            self._changed()
            return None
        old = mine[0] if replace and mine else None
        if replace and mine:
            mine[0] = spec
        elif replace:
            mine = [spec]
        else:
            mine.append(spec)
        if other is not None:
            theirs = self.keys(other)
            i = theirs.index(spec)
            if swap and old is not None and old not in theirs:
                theirs[i] = old
            else:
                del theirs[i]
            # Pin the other command first so its defaults can't take the key back.
            self.overrides[other] = _dedupe(theirs)
        self._set(cid, mine)
        self._build()
        if other is not None:
            self._set(other, self.keys(other))
        self._changed()
        return other

    def clear(self, cid):
        self.overrides[cid] = []
        self._changed()

    def reset(self, cid):
        """Back to the command's default keys, taking them back from any command you
        gave them to. Returns the ids of the commands that lost a key."""
        losers = []
        for spec in self.defaults[cid]:
            other = self._claimed_by(spec, TOOL_OF.get(cid))
            if other is not None and other != cid:
                self.overrides[other] = [k for k in self.overrides[other] if k != spec]
                losers.append(other)
        self.overrides.pop(cid, None)
        self._changed()
        return losers

    def reset_all(self):
        self.overrides = {}
        self._changed()

    def to_settings(self):
        out = dict(self.unknown)
        out.update({cid: list(keys) for cid, keys in self.overrides.items()})
        return out

    def _changed(self):
        self._build()
        for fn in list(self.listeners):
            fn()


def _dedupe(keys):
    out = []
    for k in keys:
        if k not in out:
            out.append(k)
    return out


SOUTHPAW_DEFAULTS = {cid: tuple(mirror_spec(k, cid in DIRECTIONAL) for k in keys)
                     for cid, keys in DEFAULTS.items()}
STAGE9_SOUTHPAW = {cid: tuple(mirror_spec(k, cid in DIRECTIONAL) for k in keys)
                   for cid, keys in STAGE9_DEFAULTS.items()}
LAYOUT_DEFAULTS = {ORTHODOX: DEFAULTS, SOUTHPAW: SOUTHPAW_DEFAULTS}


def light_keys(layout):
    """(counterclockwise, clockwise) key specs in the elevation light picker."""
    keys = ("a", "d")
    if layout == SOUTHPAW:
        keys = tuple(mirror_spec(k, directional=True) for k in keys)
    return keys


def controls_text(sc, mac=False):
    """Help > Controls text built from `sc` (Shortcuts), matching today's Help window."""
    acc = "Cmd" if mac else "Ctrl"
    alt = "Option" if mac else "Alt"
    picker_keys = " and ".join(display(k, mac) for k in light_keys(sc.layout))
    lines = [
        "Mouse",
        "  Left click: use the current tool",
        "  Left drag: paint / stamp icons / erase (pans with Select)",
        f"  {acc}+click: add or remove a hex from the selection",
        f"  {acc}+drag with Select: add every hex the drag passes over",
        f"  Shift+drag: box-select ({acc}+Shift+drag adds)",
        "  Double-click: open the hex in a details window",
        f"  {alt}+click: see the hex at the next smaller Scale (not with Erase)",
        "  Right or middle drag: pan",
        "  Mouse wheel: zoom around the cursor",
        "  Shift+click with the Swatch Tool: fill the connected area of the same color",
        "  Shift+wheel with the Swatch Tool: the previous (up) or next (down) swatch",
        "  Shift+wheel with the Icon Tool: the previous or next icon in its strip",
        "  Drag the hover window by its header",
        "  Shift+click with the Icon Tool: remove an icon",
        "  Drag an icon from the Icon Tool's strip onto the map: place it there",
        "  Move tool: drag a hex, or the selection, to a new place; when you let go,",
        f"    nothing held moves it, Shift swaps it with the hexes there, {acc} duplicates",
        "    it; Esc cancels",
        "  Route Tool: drag to draw a route in the style picked in its strip (the",
        "    route palette picked beside it), Between hexes (corner to corner along the",
        "    edges) or Through hexes (center to center); going back takes the last point",
        "    off; start on a route's end to extend it, end on another route's end to",
        "    join them; Shift+wheel: the previous or next style; Esc cancels; the route",
        "    under the pointer lights up (a quarter of a hex either side counts);",
        "    right-click a route: Rename..., Change style. Erase deletes routes",
        "  Portal Tool: click a hex, then another, for a portal between them, Two-way",
        "    or One-way (from the first to the second), with the marker in its options;",
        "    a line follows the pointer after the first click; change Level between",
        "    the clicks for a portal across Levels; Esc cancels",
        "  An image picked in Layers: drag it to move it, a corner to resize it (Shift",
        "    keeps its shape), the round knob to turn it (Shift: 15 degree steps); Esc",
        "    goes back to the Level",
        "  Crop mode (Crop in Layers, or double-click the picture): drag a black bar",
        "    to move that side or corner, inside the frame to slide it; Enter, Crop",
        "    or a click outside the picture keeps the crop, Esc goes back",
        "  View > Elevation Shading...: click a side, a corner or the middle of a",
        "    light picker, or drag its sun there; with the picker focused, "
        f"{picker_keys} step",
        "    the light counterclockwise and clockwise",
        "  Erase: click erases paint (with the tags and icons its color brings);",
        f"    {acc} changes nothing",
        "    Shift+click: the hex's own icons (with the tags they bring)",
        f"    {alt}+click on a route: deletes the whole route; {alt}+drag: erases the",
        "      sections of routes it crosses; hexes stay (the route lights up first)",
        f"    {acc}+{alt}+click: paint and icons (name, notes and hand tags stay)",
        f"    {acc}+Shift+{alt}+click: everything, leaving a blank hex (hand tags, name,",
        "      notes, fields, attachment, Keep and Block, portals), and every route",
        "      touching it, whole",
        "",
        f"Keyboard: the {LAYOUT_NAMES[sc.layout]} layout "
        "(change keys and layout in Edit > Shortcuts...)",
    ]
    for group in GROUPS:
        rows = [(sc.label(cid, mac, ", "), label)
                for cid, label, g, _ in COMMANDS if g == group]
        rows = [r for r in rows if r[0]]
        if not rows:
            continue
        lines.append(f"  {group}")
        lines += [f"    {keys}: {label}" for keys, label in rows]
    if RESERVED:
        free = ", ".join(sorted({display(k, mac) for k in RESERVED}))
        lines += ["", f"Kept free for commands still to come: {free}."]
    return "\n".join(lines)
