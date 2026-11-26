"""Placeholder names worked out from a hex's tags and swatch. No tkinter here.

A template is plain text with placeholders, in alternatives separated by "|":

    {biome:3} {biome:2} | {biome:2} | {swatch} | Hex

{category:N} is the hex's tag at depth N of that category's branch (the top-level
tag is depth 1). {swatch} (10.05) is the name of the swatch the hex is painted with,
in any palette, Air and Void included; a hex with a custom color or no paint has none.
The first alternative whose placeholders all resolve is used.
A backslash makes the next character plain text, so a tag called "a:b" is written
{a\\:b:1}, and \\| \\{ \\} \\\\ give | { } \\.

Only one category per template for now. The parser itself handles any number, so
allowing several later only needs Template(..., multi=True).
"""

HEX = "Hex"   # what an unnamed hex is called when no placeholder applies
SWATCH = "swatch"   # {swatch}: the hex's swatch name (10.05)
DEFAULT_TEMPLATE = "{biome:3} | {biome:2} | {swatch} | Hex"   # S5-19, 10.05


class TemplateError(ValueError):
    pass


class Slot:
    """{category:N}"""

    def __init__(self, category, depth):
        self.category = category   # as typed (matched ignoring case)
        self.depth = depth

    def __repr__(self):
        return f"Slot({self.category!r}, {self.depth})"


class SwatchSlot:
    """{swatch}: the name of the hex's swatch (10.05)."""

    def __repr__(self):
        return "SwatchSlot()"


def parse(text):
    """Split a template into alternatives, each a list of str and Slot parts.
    Raises TemplateError with a message for the user."""
    alternatives, parts, buf = [], [], []
    slot = None        # characters inside { } so far, or None outside a placeholder
    colon = None       # where the unescaped ":" is in `slot`
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            (buf if slot is None else slot).append(text[i + 1])
            i += 2
            continue
        if slot is None:
            if ch == "|":
                if buf:
                    parts.append("".join(buf))
                alternatives.append(parts)
                parts, buf = [], []
            elif ch == "{":
                if buf:
                    parts.append("".join(buf))
                    buf = []
                slot, colon = [], None
            elif ch == "}":
                raise TemplateError(f"A \u201c}}\u201d at position {i + 1} has no \u201c{{\u201d "
                                    "before it. Write \\} for a plain brace.")
            else:
                buf.append(ch)
        else:
            if ch == "}":
                parts.append(_slot(slot, colon))
                slot = None
            elif ch == ":":
                if colon is not None:
                    raise TemplateError("A placeholder has two \u201c:\u201d. Write \\: for a "
                                        "colon that is part of a tag name.")
                colon = len(slot)
                slot.append(ch)
            elif ch in "{|":
                raise TemplateError(f"\u201c{ch}\u201d inside a placeholder. Close it with "
                                    "\u201c}\u201d first, or write \\" + ch + ".")
            else:
                slot.append(ch)
        i += 1
    if slot is not None:
        raise TemplateError("A \u201c{\u201d is not closed with \u201c}\u201d.")
    if buf:
        parts.append("".join(buf))
    alternatives.append(parts)
    return alternatives


def _slot(chars, colon):
    if colon is None:
        name = "".join(chars).strip()
        if name.casefold() == SWATCH:
            return SwatchSlot()
        raise TemplateError(f"\u201c{{{name}}}\u201d needs a depth, for example "
                            f"{{{name or 'biome'}:2}} ({{swatch}} needs none).")
    name = "".join(chars[:colon]).strip()
    depth = "".join(chars[colon + 1:]).strip()
    if not name:
        raise TemplateError("A placeholder needs a category name before the \u201c:\u201d.")
    if not depth.isdigit() or int(depth) < 1:
        raise TemplateError(f"The depth in \u201c{{{name}:{depth}}}\u201d must be a whole "
                            "number from 1 (the category itself).")
    return Slot(name, int(depth))


def categories(alternatives):
    """The category names used, in order of first use, ignoring case."""
    out = []
    for alt in alternatives:
        for p in alt:
            if isinstance(p, Slot) and p.category.casefold() not in [c.casefold() for c in out]:
                out.append(p.category)
    return out


STAGE9_TEMPLATE = "{biome:3} | {biome:2} | Hex"   # the default until Stage 10
SWATCH_UPDATE = "stage10-swatch"   # the one-time update's name in "placeholder_updates"


def with_swatch(text):
    """The user's saved default template with {swatch} (10.05, once): Stage 9's default
    becomes Stage 10's; a template of their own that doesn't use {swatch} gets it as
    an alternative of its own before its last alternative, when that one is plain text
    (their "Hex"), so swatches name the hexes their tags don't; any other is left."""
    if text.strip() == STAGE9_TEMPLATE:
        return DEFAULT_TEMPLATE
    try:
        alts = parse(text)
    except TemplateError:
        return text
    if (len(alts) < 2 or any(isinstance(p, SwatchSlot) for a in alts for p in a)
            or any(not isinstance(p, str) for p in alts[-1])):
        return text
    # Cut before the last unescaped "|", so the user's own spelling stays as typed.
    cut, i = None, 0
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "|":
            cut = i
        i += 1
    return text[:cut].rstrip() + " | {swatch} | " + text[cut + 1:].lstrip()


def update_saved_template(settings):
    """Run with_swatch once on the default template saved in the settings (maps keep
    their own), and record that it ran."""
    done = settings.get("placeholder_updates")
    done = [u for u in done if isinstance(u, str)] if isinstance(done, list) else []
    if SWATCH_UPDATE in done:
        return
    saved = settings.get("placeholder")
    if isinstance(saved, dict) and isinstance(saved.get("template"), str):
        settings.set("placeholder", dict(saved, template=with_swatch(saved["template"])))
    settings.set("placeholder_updates", done + [SWATCH_UPDATE])


def title_case(text):
    """Capitalize the first letter of every word and leave the rest as typed, so
    "cold ocean" reads "Cold Ocean" and "USA" stays "USA"."""
    return " ".join(w[:1].upper() + w[1:] for w in text.split(" "))


class Template:
    """A parsed template, ready to name hexes. `error` is set (and nothing resolves)
    when the text doesn't parse or uses more than one category."""

    def __init__(self, text="", title=True, multi=False):
        self.text = text or ""
        self.title = bool(title)
        self.error = None
        self.alternatives = []
        try:
            self.alternatives = parse(self.text) if self.text.strip() else []
            cats = categories(self.alternatives)
            if len(cats) > 1 and not multi:
                raise TemplateError("Use one category per template for now. This one uses "
                                    + " and ".join(f"\u201c{c}\u201d" for c in cats) + ".")
        except TemplateError as exc:
            self.error = str(exc)
            self.alternatives = []

    @property
    def empty(self):
        return not self.alternatives

    def unknown(self, find_category):
        """Category names no top-level tag has. `find_category(name)` -> tag id or None."""
        return [c for c in categories(self.alternatives) if find_category(c) is None]

    def resolve(self, pick, swatch=None):
        """(text, from_tags) for one hex. `pick(category, depth)` returns the tag name at
        that depth for the hex, or None; `swatch()` its swatch's name, or None. from_tags
        is False when the text came from a plain-text alternative (or the "Hex"
        fallback), which search leaves out; a swatch's name counts like a tag's (S10)."""
        for alt in self.alternatives:
            out, used = [], False
            for p in alt:
                if isinstance(p, (Slot, SwatchSlot)):
                    name = (swatch() if swatch is not None else None) \
                        if isinstance(p, SwatchSlot) else pick(p.category, p.depth)
                    if not name:
                        break
                    out.append(title_case(name) if self.title else name)
                    used = True
                else:
                    out.append(p)
            else:
                text = " ".join("".join(out).split())
                if text:
                    return text, used
        return HEX, False
