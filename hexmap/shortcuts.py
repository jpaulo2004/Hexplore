"""Keyboard shortcuts for the main window: the commands, their default keys, and the
user's changes to them. No tkinter here.

A key is stored as a "spec" string: modifiers in a fixed order (Ctrl, Alt, Shift),
then the Tk keysym, with letters in lower case. "q", "Shift+Tab", "Ctrl+Shift+z",
"F1", "plus", "Prior" (Page Up). "Ctrl" means Command on macOS.

Only the commands you change are stored (settings.json, "shortcuts"), so a later
version can add commands and defaults without overwriting your choices.

Some commands belong to one tool (TOOL_OF) and only work while it is the tool. Their
keys are kept apart from the other commands' keys: while that tool is active they are
looked up first, so Shift+W walks the tag tree with the Tag brush and picks the
Paintbrush otherwise.
"""

# Commands in the order the Shortcuts window and the Help list show them.
# (id, label, group, default keys)
GROUPS = ("Tools", "Tag brush tool", "View", "Levels and Scales", "Modes", "Find", "File",
          "Edit")
COMMANDS = (
    # The tools in the toolbar's order (8.07): the number keys follow it, the letters
    # stay on the tools they had. Place 5 is the Move tool's (8.14).
    ("tool.select", "Select tool", "Tools", ("q", "1")),
    ("tool.paint", "Paintbrush tool", "Tools", ("w", "2")),
    ("tool.stamp", "Icon Stamp tool", "Tools", ("s", "3")),
    ("tool.tags", "Tag brush tool", "Tools", ("t", "4")),
    ("tool.move", "Move tool", "Tools", ("v", "5")),
    ("tool.erase", "Erase tool", "Tools", ("e", "6")),
    ("brush.up", "Previous tag in the tree", "Tag brush tool", ("Shift+w",)),
    ("brush.down", "Next tag in the tree", "Tag brush tool", ("Shift+s",)),
    ("brush.collapse", "Collapse the tag, or go to its parent", "Tag brush tool",
     ("Shift+a",)),
    ("brush.expand", "Expand the tag, or go to its first child", "Tag brush tool",
     ("Shift+d",)),
    ("view.fit", "Fit grid to window", "View", ("f", "Home")),
    ("view.zoom_in", "Zoom in", "View", ("plus", "equal", "KP_Add")),
    ("view.zoom_out", "Zoom out", "View", ("minus", "underscore", "KP_Subtract")),
    ("view.labels", "Coordinate labels", "View", ("c",)),
    ("view.pan_left", "Pan left", "View", ("Left", "Alt+a")),
    ("view.pan_right", "Pan right", "View", ("Right", "Alt+d")),
    ("view.pan_up", "Pan up", "View", ("Up", "Alt+w")),
    ("view.pan_down", "Pan down", "View", ("Down", "Alt+s")),
    ("view.hover", "Hover window", "View", ()),
    ("view.auto_expand", "Auto-expand canvas", "View", ()),
    ("level.down", "Level down", "Levels and Scales", ("z", "Next")),
    ("level.up", "Level up", "Levels and Scales", ("x", "Prior")),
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
    ("file.new", "New map", "File", ("Ctrl+n", "Ctrl+t")),
    ("file.open", "Open map", "File", ("Ctrl+o", "Ctrl+r")),
    ("file.save", "Save", "File", ("Ctrl+s",)),
    ("file.save_as", "Save as", "File", ("Ctrl+Shift+s",)),
    ("file.export", "Export image", "File", ("Ctrl+e",)),
    ("edit.undo", "Undo", "Edit", ("Ctrl+z",)),
    ("edit.redo", "Redo", "Edit", ("Ctrl+y", "Ctrl+Shift+z")),
    ("edit.clear_selection", "Clear selection (leave Showcase)", "Edit", ("Escape",)),
    ("edit.placeholder", "Placeholder names...", "Edit", ()),
    ("edit.rules", "Auto-tag rules...", "Edit", ()),
    ("edit.palettes", "Palettes...", "Edit", ()),
    ("edit.icon_palettes", "Icon palettes...", "Edit", ()),
    ("edit.shortcuts", "Shortcuts...", "Edit", ()),
)
COMMAND_IDS = tuple(c[0] for c in COMMANDS)
LABELS = {c[0]: c[1] for c in COMMANDS}
GROUP_OF = {c[0]: c[2] for c in COMMANDS}
DEFAULTS = {c[0]: tuple(c[3]) for c in COMMANDS}
# Commands that are gone: a key the user gave one is dropped, not kept (the Fill tool
# became Shift+click with the Paintbrush in 8.07).
REMOVED = frozenset({"tool.fill"})
# Commands that only work while one tool is active: command id -> tool.
TOOL_OF = {cid: "tags" for cid in COMMAND_IDS if cid.startswith("brush.")}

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
    if keysym == "ISO_Left_Tab":   # Shift+Tab on Linux
        keysym, shift = "Tab", True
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

    def __init__(self, stored=None):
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
                keys = [k for k in DEFAULTS[cid] if claimed.get((scope, k), cid) == cid]
            self._keys[cid] = keys
        self._owner = {}   # (scope, spec) -> command id
        for cid in COMMAND_IDS:
            for spec in self._keys[cid]:
                self._owner.setdefault((TOOL_OF.get(cid), spec), cid)

    def keys(self, cid):
        return list(self._keys.get(cid, ()))

    def owner(self, spec, scope=None):
        """The command a key runs: among the commands of every tool (scope None), or
        among one tool's own commands (scope "tags")."""
        return self._owner.get((scope, spec))

    def lookup(self, spec, tool=None):
        """The command for a key press. While `tool` is active its own commands come
        first. A Shift+letter with no command of its own runs the plain letter's
        command, so Shift doesn't get in the way."""
        if spec is None:
            return None
        if tool is not None and (tool, spec) in self._owner:
            return self._owner[(tool, spec)]
        cid = self._owner.get((None, spec))
        if cid is None:
            mods, key = split(spec)
            if "Shift" in mods and len(key) == 1 and key.isalpha():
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
        if keys == list(DEFAULTS[cid]) and all(self._claimed_by(k, TOOL_OF.get(cid)) in (None, cid)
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
        for spec in DEFAULTS[cid]:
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
