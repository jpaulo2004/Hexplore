// Erase (13.05), as the old screen's (map_view's Erase, erase_legend.EraseLegend and
// path_tool.RouteEraseGesture): what a click or a drag takes follows the keys held at
// the press (the Stage 11 hand-off's Erase table):
//   nothing (Ctrl alone the same)  the paint, with the tags its color brings;
//   Shift (Shift+Ctrl the same)    the hex's own icons, with their tags;
//   Alt (Shift+Alt the same)       routes: click one to delete it whole, drag to erase
//                                  the sections crossed; hexes stay;
//   Ctrl+Alt                       paint and icons;
//   Ctrl+Shift+Alt                 everything on the hex, hand tags included, and every
//                                  whole route touching it.
// A click or a drag is one undo step, done by the engine. Alt+click doesn't show the
// next smaller Scale with Erase (map.js asks `onAltClick`).
//
// The options row (the user's picture, 13.05): the legend's four chips (Paint, Icons,
// Routes, & everything else: no Tags chip), lit in the mode's color as the keys go down
// and up, a divider, the keys line (it gives way first in a narrow window, as S11-74
// packs it), and "Make inherited icons permanent?" on one line. The engine sends every
// key combination's mode (eraseRow), so the row and the hover outline change at once.

import { follow } from "./floating.js";
import { drawStrokes } from "./routes.js";

export class EraseTool {
  // ctx: {frame, link, map, mods, routeTool, ask(op, args), note(text)}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.mods = ctx.mods;
    this.data = null;       // the engine's eraseRow
    this.shown = null;      // the mode the row shows
    this.gesture = null;    // an Alt gesture under way: {size}
    this.marked = null;     // its marked sections' lines: {strokes, size}
    this.buildRow();
    this.mods.on(() => this.keysChanged());
    this.map.marks.push((g) => this.drawMarked(g));
  }

  buildRow() {
    const row = this.row = document.createElement("div");
    row.className = "hx-erase-row";
    this.chipBox = document.createElement("div");
    this.chipBox.className = "hx-erase-chips";
    const sep = document.createElement("span");
    sep.className = "hx-row-sep hx-erase-sep";
    this.keysEl = document.createElement("div");
    this.keysEl.className = "hx-fit-text hx-erase-keys";
    this.keep = this.frame.checkbox("", () => {
      if (this.data) this.ctx.ask("erase_keep", { on: !this.data.keep });
    });
    this.keep.el.classList.add("hx-erase-keep");
    row.append(this.chipBox, sep, this.keysEl, this.keep.el);
    this.frame.addToolRow("erase", row);
    this.chips = {};
  }

  load(data) {
    if (!data) return;
    const first = !this.data;
    this.data = data;
    if (first) {
      const tips = this.frame.tips;
      for (const [name, tip] of data.chips) {
        const c = document.createElement("span");
        c.className = "hx-erase-chip";
        c.textContent = name;
        c.dataset.chip = name;
        // The Icons chip's tooltip says when inherited icons go too (11.16).
        tips.add(c, name === "Icons" ? () => this.iconsTip() : this.chipTip(name));
        this.chips[name] = c;
        this.chipBox.appendChild(c);
      }
      this.keysEl.textContent = data.keys;
      tips.add(this.keysEl, () => this.data.keys);
      this.keep.el.lastChild.textContent = data.keepText;   // after its box icon
      tips.add(this.keep.el, data.keepTip);
    }
    this.keep.set(data.keep);
    this.shown = null;
    this.show();
  }

  chipTip(name) {
    return () => (this.data.chips.find(([n]) => n === name) || [name, ""])[1];
  }

  iconsTip() {
    const m = this.mode();
    return m && m.icons && !this.data.keep ? this.data.iconsTip : this.chipTip("Icons")();
  }

  // The mode for the keys held now: {lit, label, color, ink, outline, routes, icons}.
  mode() {
    if (!this.data) return null;
    const k = this.mods;
    return this.data.modes[`${k.ctrl ? 1 : 0}${k.alt ? 1 : 0}${k.shift ? 1 : 0}`];
  }

  keysChanged() {
    this.show();
    if (this.frame.tool === "erase") this.ctx.routeTool.hover();   // Alt lights a route
  }

  // The lit chips (EraseLegend.show): the mode's color, text that reads on it; the
  // rest dim.
  show() {
    const m = this.mode();
    if (!m || m === this.shown) return;
    this.shown = m;
    for (const [name, c] of Object.entries(this.chips)) {
      const on = m.lit.includes(name);
      c.classList.toggle("hx-lit", on);
      c.style.background = on ? m.color : "";
      c.style.color = on ? m.ink : "";
      c.style.borderColor = on ? m.color : "";
    }
  }

  // The hover outline: the mode's color; none with Alt alone (the route lights instead).
  outlineColor() {
    const m = this.mode();
    return m ? m.outline : null;
  }

  // With Alt alone, the route under the pointer lights in the erase color (13.04).
  lightColor() {
    const m = this.mode();
    return m && m.routes && !this.gesture ? this.data.erase : null;
  }

  // ------------------------------------------------------------ a press
  down(e, x, y) {
    const m = this.mode();
    if (!m) return;
    if (m.routes) {
      this.routes(e, x, y);
      return;
    }
    const map = this.map, link = this.ctx.link;
    const h = map.hexAt(x, y);
    const k = this.mods;
    let open = true;
    // The keys held at the press decide what the whole stroke erases.
    link.request("stroke.begin", { h, tool: "erase", keys: { ctrl: k.ctrl, alt: k.alt, shift: k.shift } })
      .then((r) => {
        if (r && !r.ok) {
          open = false;
          if (r.error) this.ctx.note(r.error);
        }
      }).catch(() => {});
    let last = h;
    const rect = map.el.getBoundingClientRect();
    const reach = (ev) => {
      if (!open) return;
      const at = map.hexAt(ev.clientX - rect.left, ev.clientY - rect.top);
      if (at[0] === last[0] && at[1] === last[1]) return;
      last = at;
      link.request("stroke.hex", { h: at }).catch(() => {});
    };
    // The browser may fold the last moves into the release: it counts as one too.
    follow(e, reach, (ev) => {
      reach(ev);
      link.request("stroke.end").catch(() => {});
    });
  }

  // Alt alone (RouteEraseGesture): a click deletes the route under the pointer whole; a
  // drag marks, in the erase color, every section it passes within a quarter of a hex
  // of, and takes them off when let go. The engine finds them; the marks canvas shows
  // them, so the map isn't drawn again until they go.
  routes(e, x, y) {
    const map = this.map, link = this.ctx.link, rt = this.ctx.routeTool;
    const g = { size: map.size, open: true };
    this.gesture = g;
    rt.setLit(null);
    link.request("route.erase.begin", Object.assign(rt.at(x, y, g.size), { size: g.size })).then((r) => {
      if (r && !r.ok && this.gesture === g) {
        g.open = false;
        this.gesture = null;
        if (r.error) this.ctx.note(r.error);
        rt.hover();
      }
    }).catch(() => {});
    const rect = map.el.getBoundingClientRect();
    const reach = (ev) => {
      if (this.gesture !== g || !g.open) return;
      link.request("route.erase.drag", rt.at(ev.clientX - rect.left, ev.clientY - rect.top, g.size)).then((r) => {
        if (this.gesture !== g || !r || !r.ok || !r.value || !r.value.strokes) return;
        this.marked = { strokes: r.value.strokes, size: g.size };
        map.marksChanged();
      }).catch(() => {});
    };
    follow(e, reach, (ev) => {
      if (this.gesture !== g) return;   // cancelled with Esc
      reach(ev);
      link.request("route.erase.end").then((r) => {
        if (this.gesture === g) this.gesture = null;
        this.marked = null;
        map.marksChanged();
        if (r && r.ok && r.value && r.value.note) this.frame.flash(r.value.note, r.value.ms);
        rt.hover();
      }).catch(() => {});
    });
  }

  // Esc during an Alt gesture: nothing goes. False when none is under way.
  cancel() {
    if (!this.gesture) return false;
    this.gesture = null;
    this.marked = null;
    this.map.marksChanged();
    this.ctx.link.request("route.erase.cancel").catch(() => {});
    this.ctx.routeTool.hover();
    return true;
  }

  drawMarked(g) {
    const d = this.marked;
    if (!d) return;
    const map = this.map, k = map.size / d.size;
    g.save();
    g.translate(map.ox, map.oy);
    g.scale(k, k);
    drawStrokes(g, d.strokes, 1 / (k * map.dpr));
    g.restore();
  }
}
