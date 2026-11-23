"""Movement costs and the range a move can reach. No tkinter here.

Tags can set a movement cost and an impassable flag (in the tag editor's Advanced
section); they count only while the tag's advanced switch is on. A child tag that
sets neither (or has its switch off) uses its parent's. A hex costs the highest cost among its
tags (rule tags included); a hex whose tags set no cost costs the map's default
(1 unless changed). Any impassable tag makes the hex impassable.

Costs are stored per travel type, {"walk": {"cost": 3}}, so a later version can give
a boat or a cart its own costs without changing the file format. This version has
one travel type, TRAVEL.
"""

import heapq

from .hexmath import hex_neighbors

TRAVEL = "walk"
DEFAULT_COST = 1.0


def tag_movement(doc, tid, travel=TRAVEL):
    """(cost or None, impassable) for a tag, each inherited from the nearest ancestor
    that sets it with its advanced switch on."""
    cost, impassable = None, None
    for t in doc.lineage(tid):
        tag = doc.tags[t]
        m = (tag.movement.get(travel) or {}) if tag.advanced else {}
        if cost is None and "cost" in m:
            cost = m["cost"]
        if impassable is None and "impassable" in m:
            impassable = m["impassable"]
        if cost is not None and impassable is not None:
            break
    return cost, bool(impassable)


class MovementCache:
    """Each hex's cost, worked out once and dropped when its tags change."""

    def __init__(self, doc):
        self.doc = doc
        self._costs = {}

    def clear(self):
        self._costs = {}

    def forget(self, hexes):
        for h in hexes:
            self._costs.pop(h, None)

    def cost(self, h, travel=TRAVEL):
        """The cost of entering h, or None if it is impassable."""
        key = (h, travel)
        if key in self._costs:
            return self._costs[key]
        doc = self.doc
        best, blocked = None, False
        for t in doc.all_tags(h):
            if t not in doc.tags:
                continue
            c, imp = tag_movement(doc, t, travel)
            if imp:
                blocked = True
                break
            if c is not None and (best is None or c > best):
                best = c
        out = None if blocked else (best if best is not None else doc.default_cost())
        self._costs[key] = out
        return out


def reachable(doc, start, points, travel=TRAVEL):
    """{hex: movement spent} for every hex reachable from `start` with `points` of
    movement. Entering a hex costs that hex's cost; impassable hexes are never
    entered. The start hex is always included, at 0."""
    grid = doc.grid_set
    if start not in grid:
        return {}
    spent = {start: 0.0}
    heap = [(0.0, start)]
    eps = 1e-9   # so 0.1 + 0.2 counts as reaching 0.3
    while heap:
        d, h = heapq.heappop(heap)
        if d > spent.get(h, float("inf")):
            continue
        for n in hex_neighbors(h):
            if n not in grid:
                continue
            c = doc.movement_cache.cost(n, travel)
            if c is None:
                continue
            nd = d + c
            if nd <= points + eps and nd < spent.get(n, float("inf")) - eps:
                spent[n] = nd
                heapq.heappush(heap, (nd, n))
    return spent
