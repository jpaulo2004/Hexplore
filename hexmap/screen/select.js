// Select (12.15), as the old screen's (legacy_ui/map_view.py, model.Selection): a click selects
// a hex (or none, if it was the only one; off the map, none), Ctrl+click (Cmd on macOS)
// adds or takes away one, Ctrl+drag adds every hex it passes over, Shift+drag a box, a
// plain drag pans, Esc clears. The selection is drawn in today's yellow, the hex
// clicked last (the anchor) thicker. Each screen has its own selection, kept by the
// engine; the screen shows a change at once and takes the engine's answer.
//
// The left panel's "Overlays on selected hex" (Neighbors, Line to cursor) draws around
// the anchor; its Range comes later.

import { hexKey, hexLine, neighbors } from "./hexmath.js";
import { SELECT, LINE } from "./colors.js";
import { follow } from "./floating.js";
import { IS_MAC } from "./keys.js";

const NEIGH = "#4fd1c5";   // colors.NEIGH
const RANGE = "#a78bfa";   // colors.RANGE
const CLICK_SLOP = 4;      // px a press may move and still be a click

export class Selection {
  constructor() {
    this.hexes = new Map();   // "q,r" -> [q, r]
    this.anchor = null;
  }

  has(h) {
    return this.hexes.has(hexKey(h[0], h[1]));
  }

  load(got) {
    this.hexes = new Map((got.hexes || []).map((h) => [hexKey(h[0], h[1]), h]));
    this.anchor = got.anchor || null;
  }

  clear() {
    this.hexes.clear();
    this.anchor = null;
  }

  // model.Selection.click: only this hex, or none if it is the only one.
  click(h) {
    if (this.hexes.size === 1 && this.has(h)) this.clear();
    else {
      this.hexes = new Map([[hexKey(h[0], h[1]), h]]);
      this.anchor = h;
    }
  }

  toggle(h) {
    const k = hexKey(h[0], h[1]);
    if (this.hexes.has(k)) {
      this.hexes.delete(k);
      if (this.anchor && hexKey(this.anchor[0], this.anchor[1]) === k) this.anchor = null;
    } else {
      this.hexes.set(k, h);
      this.anchor = h;
    }
  }

  setMany(list, add, anchor) {
    if (!add) this.hexes.clear();
    for (const h of list) this.hexes.set(hexKey(h[0], h[1]), h);
    if (anchor && this.has(anchor)) this.anchor = anchor;
    else if (this.anchor && !this.has(this.anchor)) this.anchor = null;
  }
}

export class SelectTool {
  // ctx: {map, link, onChange()}
  constructor(ctx) {
    this.ctx = ctx;
    this.map = ctx.map;
    this.sel = new Selection();
    this.overlays = { neighbors: false, line: false, range: false };
    // Range (14.04): the hexes the engine found around the anchor ("range.reach"), for
    // `rangeKey` (the anchor, how far, how it counts).
    this.rangeHexes = [];
    this.rangeKey = null;
    this.box = null;     // [x0, y0, x1, y1] of a Shift+drag, in map pixels
    const map = this.map;
    // Under the hover outline: the overlays and the selection, then the box.
    map.marks.unshift((g) => this.drawSelection(g));
    map.marks.push((g) => this.drawBox(g));
  }

  anchorShown() {
    const a = this.sel.anchor;
    return a && this.map.has(a[0], a[1]) ? a : null;
  }

  // legacy_ui/render.draw_selection: the neighbors around the anchor, the selected hexes, the
  // anchor thicker.
  drawSelection(g) {
    const map = this.map, lw = map.lineWidth();
    const anchor = this.anchorShown();
    if (anchor && this.overlays.range) {
      for (const h of this.rangeHexes) {
        if (map.has(h[0], h[1])) map.outline(g, h, RANGE, 0.84);
      }
    }
    if (anchor && this.overlays.neighbors) {
      for (const n of neighbors(anchor[0], anchor[1])) {
        if (map.has(n[0], n[1])) map.outline(g, n, NEIGH, 0.66);
      }
    }
    const ak = anchor ? hexKey(anchor[0], anchor[1]) : null;
    for (const [k, h] of this.sel.hexes) {
      if (k !== ak && map.has(h[0], h[1])) map.outline(g, h, SELECT, 0.93);
    }
    if (anchor) map.outline(g, anchor, SELECT, 0.93, lw + 1.5);
  }

  // legacy_ui/render.draw_hover's line: from the anchor to the hex hovered, a dot on each hex.
  drawLine(g) {
    const map = this.map, anchor = this.anchorShown(), hov = map.hovered;
    if (!this.overlays.line || !anchor || !hov || (hov[0] === anchor[0] && hov[1] === anchor[1])) return;
    const path = hexLine(anchor, hov);
    const pts = path.map((h) => map.centerOf(h[0], h[1]));
    g.beginPath();
    pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
    g.strokeStyle = LINE;
    g.lineWidth = map.lineWidth();
    g.lineCap = "round";
    g.lineJoin = "round";
    g.stroke();
    const rr = Math.max(2.5, map.size * 0.13);
    g.fillStyle = LINE;
    for (const [x, y] of pts) {
      g.beginPath();
      g.arc(x, y, rr, 0, Math.PI * 2);
      g.fill();
    }
  }

  drawBox(g) {
    if (!this.box) return;
    const [x0, y0, x1, y1] = this.box;
    g.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue("--hx-accent").trim() || "#5b8cff";
    g.lineWidth = 1;
    g.strokeRect(Math.min(x0, x1) + 0.5, Math.min(y0, y1) + 0.5, Math.abs(x1 - x0), Math.abs(y1 - y0));
  }

  // ------------------------------------------------------------ the engine's
  load(got) {
    this.sel.load(got);
    this.changed(false);
  }

  changed(send = true, args = null) {
    this.map.marksChanged();
    this.ctx.onChange();
    if (send && args) {
      this.ctx.link.request("select", args).then((r) => {
        if (r && r.ok && r.value) this.load(r.value);
      }).catch(() => {});
    }
  }

  clear() {
    this.sel.clear();
    this.changed(false);
  }

  // ------------------------------------------------------------ the mouse
  down(e, x, y) {
    const map = this.map;
    const multi = IS_MAC ? e.metaKey : e.ctrlKey;
    const start = map.hexAt(x, y);
    const startIn = map.has(start[0], start[1]) ? start : null;
    const r = map.el.getBoundingClientRect();
    const at = (ev) => [ev.clientX - r.left, ev.clientY - r.top];
    if (e.shiftKey) {   // a box, from the hex pressed on
      this.box = [x, y, x, y];
      map.marksChanged();
      follow(e, (ev) => {
        const [mx, my] = at(ev);
        this.box[2] = mx;
        this.box[3] = my;
        map.marksChanged();
      }, (ev) => {
        const [x0, y0, x1, y1] = this.box;
        this.box = null;
        const [lx, hx] = [Math.min(x0, x1), Math.max(x0, x1)];
        const [ly, hy] = [Math.min(y0, y1), Math.max(y0, y1)];
        const inside = map.hexes.filter(([q, rr]) => {
          const [cx, cy] = map.centerOf(q, rr);
          return cx >= lx && cx <= hx && cy >= ly && cy <= hy;
        });
        this.sel.setMany(inside, multi, startIn);
        this.changed(true, { how: "set", hexes: inside, add: multi, anchor: startIn });
      });
      return;
    }
    let moved = false, gathering = false, last = null;
    let px = e.clientX, py = e.clientY;
    const gather = (h) => {
      const line = last && (h[0] !== last[0] || h[1] !== last[1]) ? hexLine(last, h) : [h];
      last = h;
      const fresh = line.filter((x) => map.has(x[0], x[1]));
      if (!fresh.length) return;
      this.sel.setMany(fresh, true, fresh[fresh.length - 1]);
      this.changed(true, { how: "set", hexes: fresh, add: true, anchor: fresh[fresh.length - 1] });
    };
    follow(e, (ev) => {
      if (!moved && Math.abs(ev.clientX - e.clientX) + Math.abs(ev.clientY - e.clientY) > CLICK_SLOP) {
        moved = true;
        if (multi) {   // Ctrl+drag gathers, from the hex it started on
          gathering = true;
          gather(start);
        } else {
          map.el.classList.add("hx-panning");
        }
      }
      if (!moved) return;
      if (gathering) {
        const [mx, my] = at(ev);
        gather(map.hexAt(mx, my));
      } else {   // a plain drag pans
        map.panBy(ev.clientX - px, ev.clientY - py);
        px = ev.clientX;
        py = ev.clientY;
      }
    }, (ev) => {
      map.el.classList.remove("hx-panning");
      if (moved) return;
      const [mx, my] = at(ev);
      const h = map.hexAt(mx, my);
      const inMap = map.has(h[0], h[1]);
      if (multi) {
        if (inMap) {
          this.sel.toggle(h);
          this.changed(true, { how: "toggle", h });
        }
        return;
      }
      if (inMap) this.sel.click(h);
      else this.sel.clear();
      this.changed(true, { how: "click", h: inMap ? h : null });
    });
  }
}
