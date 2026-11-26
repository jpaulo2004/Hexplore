"""Auto-tag rules as text: the rule builder's Advanced mode (7.14). No tkinter.

A rule reads like the builder:

    RULE Coast
    WHEN this hex has biome
    AND any neighbor has ocean
    AND NOT this hex has ocean
    THEN add tag coast

The WHEN lines are joined by AND (all must hold) or OR (any may), not both. A group
is a header line, ALL OF:, ANY OF:, NONE OF: or NOT ALL OF:, with its items on the
lines below, indented further, one per line; groups can hold groups. A rule whose
whole WHEN is one group starts "WHEN ANY OF:" (or the other headers) instead.

`rule_to_text` and `parse_rule` turn a rule into text and back without losing
anything, so the window can switch either way. The text names tags and fields; a
name used by two tags is written as its path ("biome > ocean"), a missing one by its
id after @, and a choice not made yet as ?.
"""

from .model import STANDARD, STANDARD_FIELDS
from .rules import ELEV_LABELS, Condition, Group, Rule

INDENT = "    "
HEADERS = {("and", False): "ALL OF:", ("or", False): "ANY OF:", ("or", True): "NONE OF:",
           ("and", True): "NOT ALL OF:"}
_HEADER_WORDS = {("all", "of"): ("and", False), ("any", "of"): ("or", False),
                 ("none", "of"): ("or", True), ("not", "all", "of"): ("and", True)}
OP_WORDS = {"eq": "equals", "ne": "doesn't equal", "lt": "is less than", "gt": "is more than",
            "contains": "contains", "set": "is set"}
_OP_PHRASES = (  # longest first
    (("does", "not", "equal"), "ne"), (("doesn't", "equal"), "ne"), (("is", "less", "than"), "lt"),
    (("is", "more", "than"), "gt"), (("is", "greater", "than"), "gt"), (("is", "set"), "set"),
    (("equals",), "eq"), (("=",), "eq"), (("!=",), "ne"), (("<",), "lt"), ((">",), "gt"),
    (("contains",), "contains"))
# Elevation tests (7.23), longest first: elevation is at least 1, is at most 3, is not 0,
# is set, is 2.
_ELEV_PHRASES = ((("is", "at", "least"), "ge"), (("is", "at", "most"), "le"),
                 (("is", "not"), "ne"), (("is", "set"), "set"), (("is",), "eq"))
_PLAIN = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-'.,!?&()[]/+*")

SYNTAX_HELP = """Auto-tag rules in text (Edit > Auto-tag Rules..., "Advanced mode?")

A rule reads like the builder:

    RULE Coast
    WHEN this hex has biome
    AND any neighbor has ocean
    AND NOT this hex has ocean
    THEN add tag coast

RULE gives the rule's name. WHEN and the lines after it are the conditions, joined by
AND (all of them must hold) or by OR (any of them), not both. THEN add tag names the
tag the rule adds. Keywords can be written in any capitals.

Conditions
    this hex has forest            this hex doesn't have forest
    any neighbor has ocean         any neighbor doesn't have ocean
    all neighbors have ocean       all neighbors don't have ocean
    at least 3 neighbors have hills
    field population is more than 500
    field ruler equals "Queen Mab"
    field population is set
    field "Obstructed View?" equals yes
    elevation is at least 1        elevation is at most 0
    elevation is 2                 elevation is not 2
    elevation is set
Field tests: equals, doesn't equal, is less than, is more than, contains, is set.
Values: numbers as they are, text in quotes, yes or no for a yes / no field.
Elevation and Obstructed View? are standard fields: a hex has them from its terrain
tags, or its own when set in Hex details.
Elevation is a whole number (negatives too); a hex has the highest elevation among
its tags, and none when none of them has one.
NOT in front of a tag or neighbor test turns "has" into "doesn't have"; in front of
"elevation is" it makes "elevation is not".

Groups
A header line, then its items on the lines below, indented further, one per line:
    WHEN this hex has biome
    AND ANY OF:
        this hex has forest
        this hex has jungle
    AND NONE OF:
        any neighbor has ocean
The headers are ALL OF:, ANY OF:, NONE OF: and NOT ALL OF:. Groups can hold groups;
the builder shows only one level of groups, so a rule with deeper ones stays in text.
When the whole WHEN is one group, write it on the WHEN line: WHEN ANY OF:

Names
Tag and field names with spaces go in quotes: this hex has "cold ocean". A name that
two tags share is written with its parents: this hex has "biome > ocean". A tag that is
missing from this map shows as its id after @ (@t_coast), and a choice not made yet
as ?. Lines starting with # are notes and are skipped.

The text is checked as you type; errors are listed by line, and the map keeps the
last version that worked. The builder comes back once the text has no errors.
"""


class RuleTextError(Exception):
    pass


# ------------------------------------------------------------------ writing
def quote(text):
    """A name or text as it is written: bare when it is one plain word, else in quotes."""
    if text and all(ch in _PLAIN for ch in text) and text not in ("?", "=", "<", ">"):
        return text
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _quoted(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


class _Names:
    """How tags and fields are written, and read back, in this document."""

    def __init__(self, doc):
        self.doc = doc
        # field id -> (FieldDef, owning tag id or None for a standard field), each once
        self.fields = {f.id: (f, None) for f in STANDARD_FIELDS}
        for t in doc.walk():
            for f in doc.tags[t].fields:
                self.fields.setdefault(f.id, (f, t))

    # tags
    def tag(self, tid):
        doc = self.doc
        if tid is None:
            return "?"
        if tid not in doc.tags:
            return "@" + tid
        name = doc.tags[tid].name
        same = [t for t in doc.tags if doc.tags[t].name.casefold() == name.casefold()]
        return quote(name if len(same) == 1 else doc.path(tid))

    def find_tag(self, token):
        doc = self.doc
        kind, value = token
        if kind == "id":
            return value
        if kind == "word" and value == "?":
            return None
        for test in (lambda t: doc.path(t) == value, lambda t: doc.tags[t].name == value,
                     lambda t: doc.tags[t].name.casefold() == value.casefold(),
                     lambda t: doc.path(t).casefold() == value.casefold()):
            hits = [t for t in doc.walk() if test(t)]
            if len(hits) == 1:
                return hits[0]
            if len(hits) > 1:
                raise RuleTextError(f"“{value}” is the name of more than one tag: "
                                    f"write it with its parents, like {_quoted(doc.path(hits[0]))}.")
        raise RuleTextError(f"No tag is called “{value}”.")

    # fields
    def _label(self, fid):
        f, t = self.fields[fid]
        return f"{f.name} ({self.doc.tags[t].name if t else STANDARD})"

    def field(self, fid):
        if fid is None:
            return "?"
        if fid not in self.fields:
            return "@" + fid
        name = self.fields[fid][0].name
        same = [x for x, (f, _t) in self.fields.items() if f.name.casefold() == name.casefold()]
        return quote(name if len(same) == 1 else self._label(fid))

    def find_field(self, token):
        kind, value = token
        if kind == "id":
            return value
        if kind == "word" and value == "?":
            return None
        for test in (lambda x: self._label(x) == value, lambda x: self.fields[x][0].name == value,
                     lambda x: self.fields[x][0].name.casefold() == value.casefold()):
            hits = [x for x in self.fields if test(x)]
            if len(hits) == 1:
                return hits[0]
            if len(hits) > 1:
                raise RuleTextError(f"Two tags have a field “{value}”: write it as "
                                    f"{_quoted(self._label(hits[0]))}.")
        raise RuleTextError(f"No tag has a field called “{value}”.")


def _value_text(v):
    if v is None:
        return "?"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (int, float)):
        return repr(v)
    return _quoted(str(v))


def _condition_text(c, names):
    has = "doesn't have" if c.negate else "has"
    if c.type == "tag":
        return f"this hex {has} {names.tag(c.tag)}"
    if c.type == "neighbors":
        if c.quant == "any":
            return f"any neighbor {has} {names.tag(c.tag)}"
        have = "don't have" if c.negate else "have"
        who = "all neighbors" if c.quant == "all" else f"at least {c.count} neighbors"
        return f"{who} {have} {names.tag(c.tag)}"
    if c.type == "elevation":
        text = f"elevation {ELEV_LABELS[c.op]}"
        return text if c.op == "set" else f"{text} {_value_text(c.value)}"
    text = f"field {names.field(c.field)} {OP_WORDS[c.op]}"
    return text if c.op == "set" else f"{text} {_value_text(c.value)}"


def _item_lines(item, names, prefix, depth):
    pad = INDENT * depth
    if isinstance(item, Group):
        lines = [pad + prefix + HEADERS[(item.op, item.negate)]]
        for sub in item.items:
            lines += _item_lines(sub, names, "", depth + 1)
        return lines
    return [pad + prefix + _condition_text(item, names)]


def _joined(top):
    """Whether the top group is written as WHEN / AND / AND lines (else as one group on
    the WHEN line). Both read back as the same group."""
    if top.negate or not top.items:
        return False
    if len(top.items) == 1:
        return top.op == "and" and not isinstance(top.items[0], Group)
    return True


def rule_to_text(rule, doc):
    names = _Names(doc)
    lines = [f"RULE {rule.name}"]
    top = rule.when
    if _joined(top):
        joiner = "AND " if top.op == "and" else "OR "
        for i, item in enumerate(top.items):
            lines += _item_lines(item, names, "WHEN " if i == 0 else joiner, 0)
    else:
        lines.append("WHEN " + HEADERS[(top.op, top.negate)])
        for item in top.items:
            lines += _item_lines(item, names, "", 1)
    lines.append(f"THEN add tag {names.tag(rule.add)}")
    return "\n".join(lines) + "\n"


def fits_builder(rule):
    """The builder shows the top group and one level of groups that hold conditions."""
    return all(not isinstance(i, Group) or not any(isinstance(j, Group) for j in i.items)
               for i in rule.when.items)


# ------------------------------------------------------------------ reading
def _tokens(line):
    """Split a line into ("word", text), ("str", text) for quoted text and ("id", text)
    for @id. A # outside quotes starts a note: the rest of the line is skipped."""
    out, i, n = [], 0, len(line)
    while i < n:
        ch = line[i]
        if ch.isspace():
            i += 1
        elif ch == "#":
            break
        elif ch in "\"“”":
            j, buf = i + 1, []
            while j < n and line[j] not in "\"“”":
                if line[j] == "\\" and j + 1 < n:
                    j += 1
                buf.append(line[j])
                j += 1
            if j >= n:
                raise RuleTextError("A quote is not closed.")
            out.append(("str", "".join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and not line[j].isspace() and line[j] not in "\"“”#":
                j += 1
            word = line[i:j].replace("’", "'")
            if word.startswith("@") and len(word) > 1:
                out.append(("id", word[1:]))
            else:
                out.append(("word", word))
            i = j
    return out


def _kw(tokens, i):
    """The keyword at i (lower case), or None for quoted text, an @id or the end."""
    if i < len(tokens) and tokens[i][0] == "word":
        return tokens[i][1].lower()
    return None


def _header(tokens):
    """(op, negate) for a group header line ("ANY OF:"), or None."""
    words = []
    for kind, value in tokens:
        if kind != "word":
            return None
        words += [w for w in value.lower().replace(":", " : ").split() if w != ":"]
    return _HEADER_WORDS.get(tuple(words))


def _one(tokens, what):
    """The single name or value left on a line."""
    if not tokens:
        raise RuleTextError(f"Say which {what}.")
    if len(tokens) > 1:
        if all(k == "word" for k, _v in tokens):
            joined = " ".join(v for _k, v in tokens)
            raise RuleTextError(f"Put names with spaces in quotes: {_quoted(joined)}.")
        raise RuleTextError(f"Only one {what} can go here.")
    return tokens[0]


def _has(tokens, i):
    """Read has / have / doesn't have / don't have / does not have at i: (negate, next i)."""
    w = _kw(tokens, i)
    if w in ("has", "have"):
        return False, i + 1
    if w in ("doesn't", "don't") and _kw(tokens, i + 1) in ("have", "has"):
        return True, i + 2
    if w in ("does", "do") and _kw(tokens, i + 1) == "not" and _kw(tokens, i + 2) in ("have",
                                                                                  "has"):
        return True, i + 3
    raise RuleTextError("Expected “has” or “doesn't have” here.")


def _value(token):
    kind, value = token
    if kind == "str":
        return value
    if kind == "id":
        return "@" + value
    low = value.lower()
    if low == "?":
        return None
    if low in ("yes", "true"):
        return True
    if low in ("no", "false"):
        return False
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def _condition(tokens, names):
    negate = False
    if _kw(tokens, 0) == "not":
        negate, tokens = True, tokens[1:]
    w0, w1 = _kw(tokens, 0), _kw(tokens, 1)
    if w0 == "this" and w1 == "hex":
        neg, i = _has(tokens, 2)
        c = Condition("tag", names.find_tag(_one(tokens[i:], "tag")), negate=neg)
    elif w0 in ("any", "all") and w1 in ("neighbor", "neighbors", "neighbour", "neighbours"):
        neg, i = _has(tokens, 2)
        c = Condition("neighbors", names.find_tag(_one(tokens[i:], "tag")), negate=neg,
                      quant=w0)
    elif w0 == "at" and w1 == "least":
        try:
            count = int(tokens[2][1]) if tokens[2][0] == "word" else None
        except (IndexError, ValueError):
            count = None
        if count is None or not 1 <= count <= 6 or _kw(tokens, 3) not in (
                "neighbor", "neighbors", "neighbour", "neighbours"):
            raise RuleTextError("Write it as “at least N neighbors have ...”, "
                                "N from 1 to 6.")
        neg, i = _has(tokens, 4)
        c = Condition("neighbors", names.find_tag(_one(tokens[i:], "tag")), negate=neg,
                      quant="atleast", count=count)
    elif w0 == "field":
        if len(tokens) < 3:
            raise RuleTextError("Write a field test as “field NAME equals VALUE”.")
        fid = names.find_field(tokens[1])
        rest = [_kw(tokens, j) for j in range(2, len(tokens))]
        for words, op in _OP_PHRASES:
            if tuple(rest[:len(words)]) == words:
                break
        else:
            raise RuleTextError("Expected equals, doesn't equal, is less than, is more than, "
                                "contains or is set.")
        after = tokens[2 + len(words):]
        if op == "set":
            if after:
                raise RuleTextError("Nothing goes after “is set”.")
            value = None
        else:
            value = _value(_one(after, "value"))
        if negate:
            if op not in ("eq", "ne"):
                raise RuleTextError("NOT works on a field test only with equals; put other "
                                    "field tests in a NONE OF: group.")
            op, negate = ("ne" if op == "eq" else "eq"), False
        return Condition("field", field=fid, op=op, value=value)
    elif w0 == "elevation":
        return _elevation(tokens, negate)
    else:
        raise RuleTextError("A condition starts with “this hex”, “any "
                            "neighbor”, “all neighbors”, “at least N "
                            "neighbors”, “field” or “elevation”.")
    if negate:
        c.negate = not c.negate
    return c


def _elevation(tokens, negate):
    """elevation is / is not / is at least / is at most N, or elevation is set."""
    rest = [_kw(tokens, j) for j in range(1, len(tokens))]
    for words, op in _ELEV_PHRASES:
        if tuple(rest[:len(words)]) == words:
            break
    else:
        raise RuleTextError("Write it as “elevation is 2”, “is not”, “is at least”, "
                            "“is at most” or “is set”.")
    after = tokens[1 + len(words):]
    value = None
    if op == "set":
        if after:
            raise RuleTextError("Nothing goes after “is set”.")
    else:
        token = _one(after, "number")
        if token[0] != "word" or token[1] != "?":
            value = _value(token)
            if isinstance(value, bool) or not isinstance(value, int):
                raise RuleTextError("An elevation is a whole number, like 2 or -1.")
    if negate:
        if op not in ("eq", "ne"):
            raise RuleTextError("NOT works on an elevation test only with “is”; write "
                                "“is at most” for “not at least” and so on.")
        op = "ne" if op == "eq" else "eq"
    return Condition("elevation", op=op, value=value)


def _item(tokens, names):
    """A group header (a new, empty Group) or a condition."""
    head = _header(tokens)
    if head is not None:
        return Group(head[0], [], negate=head[1])
    return _condition(tokens, names)


def _carry_extras(old, new):
    """Keys from newer versions on conditions stay with the condition in the same place."""
    if isinstance(old, Group) and isinstance(new, Group):
        for a, b in zip(old.items, new.items):
            _carry_extras(a, b)
    elif isinstance(old, Condition) and isinstance(new, Condition) and old.type == new.type:
        new.extra = dict(old.extra)


def parse_rule(text, doc, base=None):
    """Read a rule from text. Returns (rule, errors): errors is a list of (line number,
    message), and rule is None when there are any. The rule keeps `base`'s id, on/off
    switch, library link and other keys."""
    names = _Names(doc)
    errors = []
    lines = []
    for number, raw in enumerate(text.split("\n"), start=1):
        expanded = raw.expandtabs(4)
        try:
            tokens = _tokens(expanded)
        except RuleTextError as exc:
            errors.append((number, str(exc)))
            continue
        if tokens:
            lines.append((number, len(expanded) - len(expanded.lstrip()), tokens, raw))
    if errors:
        return None, errors
    if not lines or _kw(lines[0][2], 0) != "rule":
        return None, [(lines[0][0] if lines else 1, "Start with RULE and the rule's name.")]
    number, _ind, tokens, raw = lines[0]
    name = raw.strip()[4:].strip()
    if len(name) > 1 and name[0] == name[-1] == '"':
        name = name[1:-1]
    if not name:
        errors.append((number, "Give the rule a name after RULE."))
    when_at = next((k for k, ln in enumerate(lines) if _kw(ln[2], 0) == "when"), None)
    then_at = next((k for k, ln in enumerate(lines) if _kw(ln[2], 0) == "then"), None)
    if when_at is None:
        errors.append((lines[0][0], "WHEN is missing: say which hexes get the tag."))
        return None, errors
    if when_at != 1:
        errors.append((lines[1][0], "WHEN comes right after the RULE line."))
    if then_at is None:
        errors.append((lines[-1][0], "THEN add tag ... is missing at the end."))
        return None, errors
    if then_at < when_at:
        errors.append((lines[then_at][0], "THEN comes last, after the WHEN lines."))
        return None, errors
    for extra in lines[then_at + 1:]:
        errors.append((extra[0], "Nothing can follow the THEN line."))

    # WHEN: top-level lines (WHEN, AND, OR) and the indented items of open groups.
    top_items, joiners = [], []
    stack = []   # (indent, Group) of the group headers still taking items
    when_indent = lines[when_at][1]
    for k in range(when_at, then_at):
        number, indent, tokens, _raw = lines[k]
        first = _kw(tokens, 0)
        while stack and indent <= stack[-1][0]:
            stack.pop()
        try:
            if k == when_at:
                rest = tokens[1:]
                if not rest:
                    raise RuleTextError("WHEN needs a condition or a group (ANY OF: ...).")
                target = None
            elif first in ("and", "or"):
                if stack:
                    raise RuleTextError("Inside a group, put one item per line, without "
                                        "AND or OR.")
                if indent > when_indent:
                    raise RuleTextError("AND and OR lines line up with WHEN.")
                joiners.append((number, first))
                rest, target = tokens[1:], None
            elif stack:
                rest, target = tokens, stack[-1][1]
            else:
                raise RuleTextError("Start this line with AND or OR, or indent it under a "
                                    "group (ANY OF:, ALL OF:...).")
            item = _item(rest, names)
            (target.items if target is not None else top_items).append(item)
            if isinstance(item, Group):
                stack.append((indent, item))
        except RuleTextError as exc:
            errors.append((number, str(exc)))
    ops = {op for _n, op in joiners}
    if len(ops) > 1:
        first_op = joiners[0][1]
        bad = next(n for n, op in joiners if op != first_op)
        errors.append((bad, "Join the WHEN lines with AND or with OR, not both; put the "
                            "others in an ANY OF: or ALL OF: group."))
    if not joiners and len(top_items) == 1 and isinstance(top_items[0], Group):
        when = top_items[0]
    else:
        when = Group("or" if ops == {"or"} else "and", top_items)

    number, _ind, tokens, _raw = lines[then_at]
    add = None
    if _kw(tokens, 1) != "add" or _kw(tokens, 2) != "tag":
        errors.append((number, "Write the last line as “THEN add tag NAME”."))
    else:
        try:
            add = names.find_tag(_one(tokens[3:], "tag"))
        except RuleTextError as exc:
            errors.append((number, str(exc)))
    if errors:
        return None, sorted(errors)
    rule = base.copy() if base is not None else Rule()
    rule.name, rule.when, rule.add = name, when, add
    if base is not None:
        _carry_extras(base.when, rule.when)
    return rule, []
