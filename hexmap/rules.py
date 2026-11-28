"""Auto-tag rules: WHEN a hex matches some conditions THEN it gets a tag. No tkinter.

A rule's conditions are a group (all or any of its items must hold, optionally
negated: NOT). Items are conditions or groups. The rule builder offers one level of
groups inside the top group; the evaluator itself takes any depth.

Conditions:
  tag        this hex has (or doesn't have) a tag; a child tag counts as its parent
  neighbors  any / all / at least N of the neighbors in the grid have (or don't have)
             a tag
  field      a field on this hex: equals, not equals, less than, more than, contains,
             is set; the standard fields (9.10) Elevation and Obstructed View? too,
             with the values the hex has from its tags or of its own
  elevation  this hex's elevation (7.23): is, is not, at least, at most, is set

Auto-tags are worked out, never stored. The engine keeps doc.auto (hex -> tag ids a
rule adds) up to date: after an edit it re-checks the changed hexes and their
neighbors, and keeps going while results change (rules can chain). A hex that keeps
changing is stopped after a few visits and reported, and the rule editor shows
rules that depend on each other in a loop.
"""

import time
from collections import deque

from .hexmath import hex_neighbors

QUANTS = ("any", "all", "atleast")
FIELD_OPS = ("eq", "ne", "lt", "gt", "contains", "set")
OP_LABELS = {"eq": "equals", "ne": "doesn't equal", "lt": "is less than", "gt": "is more than",
             "contains": "contains", "set": "is set"}
OPS_FOR_TYPE = {"number": ("eq", "ne", "lt", "gt", "set"), "text": ("eq", "ne", "contains", "set"),
                "choice": ("eq", "ne", "set"), "bool": ("eq", "set")}
ELEV_OPS = ("eq", "ne", "ge", "le", "set")
ELEV_LABELS = {"eq": "is", "ne": "is not", "ge": "is at least", "le": "is at most",
               "set": "is set"}
MAX_VISITS = 12   # times one hex may be re-checked in one update before it counts as unstable
# The standard fields' ids (9.10; model.STANDARD_FIELDS defines them). A hex's value is
# its tags' unless it has its own, kept in its fields under these ids.
F_ELEVATION, F_OBSTRUCTED = "f_elevation", "f_obstructed"


def new_rule_id():
    import uuid
    return f"r_{uuid.uuid4().hex[:12]}"


class Condition:
    """One test. Which attributes matter depends on `type`."""

    KNOWN = ("type", "negate", "tag", "quant", "count", "field", "op", "value")

    def __init__(self, type="tag", tag=None, negate=False, quant="any", count=2, field=None,
                 op="eq", value=None, extra=None):
        self.type = type if type in ("tag", "neighbors", "field", "elevation") else "tag"
        self.tag = tag
        self.negate = bool(negate)
        self.quant = quant if quant in QUANTS else "any"
        self.count = max(1, min(6, int(count or 1)))
        self.field = field
        if self.type == "elevation":
            self.op = op if op in ELEV_OPS else "ge"
            value = elevation_value(value)
        else:
            self.op = op if op in FIELD_OPS else "eq"
        self.value = value
        self.extra = extra or {}

    def to_dict(self):
        d = {"type": self.type}
        if self.type in ("tag", "neighbors"):
            d["tag"] = self.tag
            d["negate"] = self.negate
        if self.type == "neighbors":
            d["quant"] = self.quant
            if self.quant == "atleast":
                d["count"] = self.count
        if self.type == "field":
            d.update(field=self.field, op=self.op, value=self.value)
        if self.type == "elevation":
            d.update(op=self.op, value=self.value)
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        value = d.get("value")
        if not isinstance(value, (str, int, float, bool)) and value is not None:
            value = None
        try:
            count = int(d.get("count", 2))
        except (TypeError, ValueError):
            count = 2
        return cls(d.get("type", "tag"), d.get("tag"), bool(d.get("negate")), d.get("quant", "any"),
                   count, d.get("field"), d.get("op", "eq"), value, extra)

    def tags(self):
        return [self.tag] if self.type in ("tag", "neighbors") and self.tag else []


class Group:
    """All ("and") or any ("or") of the items; negate makes it NOT (...)."""

    def __init__(self, op="and", items=(), negate=False):
        self.op = op if op in ("and", "or") else "and"
        self.items = list(items)
        self.negate = bool(negate)

    def to_dict(self):
        return {"type": "group", "op": self.op, "negate": self.negate,
                "items": [i.to_dict() for i in self.items]}

    @classmethod
    def from_dict(cls, d):
        items = []
        for i in d.get("items") or ():
            if isinstance(i, dict):
                items.append(Group.from_dict(i) if i.get("type") == "group"
                             else Condition.from_dict(i))
        return cls(d.get("op", "and"), items, bool(d.get("negate")))

    def walk(self):
        """(condition, positive) for every condition: positive is False when an odd number
        of NOTs (group or "doesn't have") sits over it."""
        for item in self.items:
            if isinstance(item, Group):
                for c, pos in item.walk():
                    yield c, pos != item.negate
            else:
                yield item, not item.negate


class Rule:
    KNOWN = ("id", "name", "enabled", "when", "add", "source", "tag_names")

    def __init__(self, id=None, name="New rule", enabled=True, when=None, add=None, source=None,
                 tag_names=None, extra=None):
        self.id = id or new_rule_id()
        self.name = name
        self.enabled = bool(enabled)
        self.when = when or Group()
        self.add = add            # the tag id the rule adds
        self.source = source      # the library rule this is a copy of, or None
        # Names of the tags it uses, so a copy opened where a tag is missing can still
        # say what it was (and the library's example rules can create their tags).
        self.tag_names = dict(tag_names or {})
        self.extra = extra or {}

    def copy(self):
        return Rule.from_dict(self.to_dict())

    def __eq__(self, other):
        return isinstance(other, Rule) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"Rule({self.name!r})"

    def tags(self):
        """Every tag id the rule mentions, its own tag first."""
        out = [self.add] if self.add else []
        for c, _ in self.when.walk():
            out += [t for t in c.tags() if t not in out]
        return out

    def to_dict(self):
        d = {"id": self.id, "name": self.name, "enabled": self.enabled,
             "when": self.when.to_dict(), "add": self.add}
        if self.source:
            d["source"] = self.source
        if self.tag_names:
            d["tag_names"] = dict(self.tag_names)
        for k, v in self.extra.items():
            d.setdefault(k, v)
        return d

    @classmethod
    def from_dict(cls, d):
        extra = {k: v for k, v in d.items() if k not in cls.KNOWN}
        when = d.get("when")
        when = Group.from_dict(when) if isinstance(when, dict) else None
        names = d.get("tag_names") if isinstance(d.get("tag_names"), dict) else {}
        return cls(str(d.get("id") or new_rule_id()), str(d.get("name") or "Rule"),
                   d.get("enabled", True), when,
                   d.get("add"), d.get("source"), {str(k): str(v) for k, v in names.items()},
                   extra)


def example_rules():
    """The examples in the global rule library, switched off. They use the starter
    library's tag ids, and name the tags they add so those can be created."""
    coast = Rule("r_coast", "Coast", False, Group("and", [
        Condition("tag", "t_biome"),
        Condition("tag", "t_ocean", negate=True),
        Condition("neighbors", "t_ocean", quant="any"),
    ]), "t_coast", tag_names={"t_biome": "biome", "t_ocean": "water", "t_coast": "coast"})
    open_sea = Rule("r_open_sea", "Open sea", False, Group("and", [
        Condition("tag", "t_ocean"),
        Condition("neighbors", "t_ocean", quant="all"),
    ]), "t_open_sea", tag_names={"t_ocean": "water", "t_open_sea": "open sea"})
    return [coast, open_sea]


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def _number(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).strip())
    except (TypeError, ValueError):
        return None


def elevation_value(v):
    """An elevation a rule compares with: a whole number, or None (not chosen yet)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)) and v == int(v):
        return int(v)
    try:
        return int(str(v).strip())
    except (TypeError, ValueError):
        return None


def elevation_test(op, wanted, value):
    """Compare a hex's elevation (None: it has none) with the rule's number. A hex with
    no elevation "is not" any number, and is never at least or at most one."""
    if op == "set":
        return value is not None
    if wanted is None:
        return False
    if value is None:
        return op == "ne"
    return {"eq": value == wanted, "ne": value != wanted, "ge": value >= wanted,
            "le": value <= wanted}[op]


def field_test(op, wanted, value):
    """Compare a hex's field value with the rule's value. Numbers compare as numbers,
    text without regard to case."""
    if op == "set":
        return value is not None and value != ""
    if value is None or value == "":
        return op == "ne" and wanted not in (None, "")
    if isinstance(value, bool) or isinstance(wanted, bool):
        same = bool(value) == (wanted in (True, "true", "yes", "Yes", 1))
        return same if op == "eq" else (not same if op == "ne" else False)
    a, b = _number(value), _number(wanted)
    if op in ("lt", "gt"):
        if a is None or b is None:
            return False
        return a < b if op == "lt" else a > b
    if a is not None and b is not None and op in ("eq", "ne"):
        return (a == b) == (op == "eq")
    sv, sw = str(value).casefold(), str(wanted if wanted is not None else "").casefold()
    if op == "contains":
        return sw in sv
    return (sv == sw) == (op == "eq")


class RuleEngine:
    """Works out doc.auto. The document calls `changed_cells` after hex edits and
    `refresh` when rules or the tag tree change, before it tells the UI."""

    def __init__(self, doc):
        self.doc = doc
        self._compiled = []      # (rule id, tag id, predicate(h) -> bool)
        self._signature = None   # what the compiled rules depend on
        self._tagsets = {}       # hex -> frozenset of its tags with their ancestors
        self._fields = {}        # hex -> {field id: value} for fields that apply to it
        self._nbrs = {}          # hex -> neighbors in the grid
        self._elevations = {}    # hex -> its elevation (None: none), from its tags now
        self.uses_neighbors = False
        self.unstable = set()    # hexes that never settled in the last update
        self.last_seconds = 0.0  # how long the last full check took
        self.last_visits = 0

    # ------------------------------------------------------------ caches
    def forget(self, hexes):
        for h in hexes:
            self._tagsets.pop(h, None)
            self._fields.pop(h, None)
            self._elevations.pop(h, None)

    def grid_changed(self):
        self._nbrs = {}

    def tagset(self, h):
        ts = self._tagsets.get(h)
        if ts is None:
            doc = self.doc
            out = set()
            for t in doc.all_tags(h):
                if t in doc.tags:
                    out.update(doc.lineage(t))
            ts = self._tagsets[h] = frozenset(out)
        return ts

    def elevation(self, h):
        if h not in self._elevations:
            self._elevations[h] = self.doc.elevation(h)
        return self._elevations[h]

    def fields(self, h):
        got = self._fields.get(h)
        if got is None:
            doc = self.doc
            cell = doc.cells.get(h)
            got = {}
            if cell is not None and cell.fields:
                ids = {f.id for f, _ in doc.hex_fields(h)}
                got = {k: v for k, v in cell.fields.items() if k in ids}
            for f, value, _own in doc.standard_fields(h):
                if value is not None:
                    got[f.id] = value
            self._fields[h] = got
        return got

    def neighbors(self, h):
        got = self._nbrs.get(h)
        if got is None:
            grid = self.doc.grid_set
            got = self._nbrs[h] = tuple(n for n in hex_neighbors(h) if n in grid)
        return got

    # ------------------------------------------------------------ compiling
    def _compile_item(self, item):
        if isinstance(item, Group):
            parts = [self._compile_item(i) for i in item.items]
            if item.op == "and":
                def test(h, parts=parts):
                    return all(p(h) for p in parts)
            else:
                def test(h, parts=parts):
                    return any(p(h) for p in parts)
            if item.negate:
                return lambda h, t=test: not t(h)
            return test
        c = item
        tagset = self.tagset
        if c.type == "tag":
            tid, neg = c.tag, c.negate
            return lambda h: (tid in tagset(h)) != neg
        if c.type == "neighbors":
            tid, neg, quant, need = c.tag, c.negate, c.quant, c.count
            nbrs = self.neighbors

            def test(h):
                ns = nbrs(h)
                hits = sum(1 for n in ns if (tid in tagset(n)) != neg)
                if quant == "any":
                    return hits >= 1
                if quant == "all":
                    return bool(ns) and hits == len(ns)
                return hits >= need
            return test
        if c.type == "elevation":
            op, wanted, elevation = c.op, c.value, self.elevation
            return lambda h: elevation_test(op, wanted, elevation(h))
        fid, op, wanted = c.field, c.op, c.value
        fields = self.fields
        return lambda h: field_test(op, wanted, fields(h).get(fid))

    def _rules(self):
        doc = self.doc
        return [r for r in doc.rules if r.enabled and r.add in doc.tags]

    def _make_signature(self):
        doc = self.doc
        rules = tuple(repr(r.to_dict()) for r in self._rules())
        tree = tuple(sorted((t, tag.parent) for t, tag in doc.tags.items())) if rules else ()
        # The map's field rules (11.08) decide which fields hexes have, which rules read.
        fields = tuple(repr(r.to_dict()) for r in doc.field_rules) if rules else ()
        return rules, tree, fields

    def _compile(self):
        self._compiled = []
        self.uses_neighbors = False
        for r in self._rules():
            self._compiled.append((r.id, r.add, self._compile_item(r.when)))
            if any(c.type == "neighbors" for c, _ in r.when.walk()):
                self.uses_neighbors = True

    # ------------------------------------------------------------ evaluating
    def _evaluate(self, h, cell):
        """The tags rules add to h now, without the ones it has by hand or kept, and
        without the ones blocked on it."""
        out = []
        skip = ()
        if cell is not None:
            skip = set(cell.tags) | set(cell.keep) | set(cell.block)
        for _rid, tid, test in self._compiled:
            if tid not in skip and tid not in out and test(h):
                out.append(tid)
        return tuple(out)

    def _run(self, start):
        """Re-check hexes until nothing changes. Returns the hexes whose auto-tags
        changed."""
        doc = self.doc
        auto, cells, grid = doc.auto, doc.cells, doc.grid_set
        queue = deque(h for h in start if h in grid)
        waiting = set(queue)
        visits = {}
        changed = set()
        self.unstable = set()
        total = 0
        while queue:
            h = queue.popleft()
            waiting.discard(h)
            n = visits.get(h, 0) + 1
            visits[h] = n
            if n > MAX_VISITS:
                self.unstable.add(h)
                continue
            total += 1
            new = self._evaluate(h, cells.get(h))
            if new == auto.get(h, ()):
                continue
            if new:
                auto[h] = new
            else:
                auto.pop(h, None)
            self.forget((h,))
            changed.add(h)
            # The hex itself again (another rule may read the new tag) and its neighbors.
            again = (h,) + (self.neighbors(h) if self.uses_neighbors else ())
            for x in again:
                if x not in waiting:
                    waiting.add(x)
                    queue.append(x)
        self.last_visits = total
        return changed

    def refresh(self, force=False):
        """Re-check every hex if the rules or the tag tree changed (or with force).
        Returns the hexes whose auto-tags changed."""
        sig = self._make_signature()
        if sig == self._signature and not force:
            return set()
        self._signature = sig
        t = time.perf_counter()
        doc = self.doc
        old = dict(doc.auto)
        doc.auto.clear()
        self._tagsets, self._fields, self._elevations = {}, {}, {}
        self._compile()
        if not self._compiled:
            self.last_seconds = time.perf_counter() - t
            self.unstable = set()
            return set(old)
        self._run(doc.grid_order)
        self.last_seconds = time.perf_counter() - t
        return {h for h in set(old) | set(doc.auto) if old.get(h) != doc.auto.get(h)}

    def changed_cells(self, hexes):
        """Hexes were edited (tags, fields, Keep or Block): re-check them and whatever
        depends on them. Returns the other hexes whose auto-tags changed as a result."""
        if not self._compiled:
            return set()
        self.forget(hexes)
        start = set(hexes)
        if self.uses_neighbors:
            for h in hexes:
                start.update(self.neighbors(h) if h in self.doc.grid_set else
                             (n for n in hex_neighbors(h) if n in self.doc.grid_set))
        # Keep the grid's order, so results never depend on set ordering.
        order = [h for h in start if h in self.doc.grid_set]
        order.sort(key=lambda h: (h[1], h[0]))
        return self._run(order)

    def rule_for(self, h, tid):
        """The first enabled rule that adds tid and matches h now, or None."""
        for rid, t, test in self._compiled:
            if t == tid and test(h):
                return next((r for r in self.doc.rules if r.id == rid), None)
        return None


def rule_cycles(rules, lineage, raises=None):
    """Groups of enabled rules that depend on each other in a loop: [(rule ids, flips)].
    A rule depends on another when one of its conditions mentions the other's tag or
    one of that tag's ancestors, or tests elevation or a standard field while the
    other's tag gives a value for it (`raises(tag id)` names the standard fields it
    gives one for, 7.23 and 9.10). `flips` is True when the loop goes through a
    "doesn't have" or NOT, so the rules can keep undoing each other."""
    rules = [r for r in rules if r.enabled and r.add]
    edges = {r.id: {} for r in rules}
    for a in rules:
        covers = set(lineage(a.add))
        gives = raises(a.add) if raises is not None else ()
        for b in rules:
            for c, positive in b.when.walk():
                lifted = (c.field if c.type == "field" else
                          F_ELEVATION if c.type == "elevation" else None) in gives
                if any(t in covers for t in c.tags()) or lifted:
                    neg = edges[a.id].get(b.id, False) or not positive
                    edges[a.id][b.id] = neg
    # Tarjan's strongly connected components.
    index, low, stack, on, out = {}, {}, [], set(), []
    counter = [0]

    def visit(v):
        index[v] = low[v] = counter[0]
        counter[0] += 1
        stack.append(v)
        on.add(v)
        for w in edges[v]:
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1 or v in edges[v]:
                ids = set(comp)
                flips = any(neg for a in comp for b, neg in edges[a].items() if b in ids)
                order = [r.id for r in rules if r.id in ids]
                out.append((order, flips))

    for r in rules:
        if r.id not in index:
            visit(r.id)
    return out
