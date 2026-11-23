"""Placeholder names worked out from a hex's tags. No tkinter here.

A template is plain text with placeholders, in alternatives separated by "|":

    {biome:3} {biome:2} | {biome:2} | Hex

{category:N} is the hex's tag at depth N of that category's branch (the top-level
tag is depth 1). The first alternative whose placeholders all resolve is used.
A backslash makes the next character plain text, so a tag called "a:b" is written
{a\\:b:1}, and \\| \\{ \\} \\\\ give | { } \\.

Only one category per template for now. The parser itself handles any number, so
allowing several later only needs Template(..., multi=True).
"""

HEX = "Hex"   # what an unnamed hex is called when no placeholder applies


class TemplateError(ValueError):
    pass


class Slot:
    """{category:N}"""

    def __init__(self, category, depth):
        self.category = category   # as typed (matched ignoring case)
        self.depth = depth

    def __repr__(self):
        return f"Slot({self.category!r}, {self.depth})"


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
        raise TemplateError(f"\u201c{{{name}}}\u201d needs a depth, for example "
                            f"{{{name or 'biome'}:2}}.")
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

    def resolve(self, pick):
        """(text, from_tags) for one hex. `pick(category, depth)` returns the tag name at
        that depth for the hex, or None. from_tags is False when the text came from a
        plain-text alternative (or the "Hex" fallback), which search leaves out."""
        for alt in self.alternatives:
            out, used = [], False
            for p in alt:
                if isinstance(p, Slot):
                    name = pick(p.category, p.depth)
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
