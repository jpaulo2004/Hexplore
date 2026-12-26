// The Route Tool (13.04), as the old screen's (legacy_ui/path_tool.py, 10.06 to 10.08): its
// options row has the route palette picker, the strip of the palette's route styles (a
// short line in each style, the picked one framed), a divider and the placement switch
// (Between hexes: along the edges, corner to corner; Through hexes: centre to centre).
// Drag to draw a route in the style picked; start near a route's end to extend it, end
// on another route's end to join them; Esc cancels the route being drawn. One undo step
// a route. Right-click a route for its name, Rename... and Change style.
//
// The engine works out every point (route_hits: snapping, the walk to the pointer, ends
// and joints) and sends the draft's line in its style, which the screen strokes on the
// marks canvas: drawing never draws the map again.
//
// The lit route (10.08): the route under the pointer (within a quarter of a hex of it)
// lights up, in white with the Route Tool. The engine finds it and sends its line as
// drawn, joints and all; the map shows it between its tiles' two canvases (map.js,
// setLight), over the borders and under the routes. A hover changes only the light.

import { uiIcon } from "./uiicons.js";
import { StripRow, SLOT, hexPath } from "./swatches.js";
import { drawStrokes } from "./routes.js";
import { follow } from "./floating.js";
import { askText } from "./dialogs.js";

export const CHIP_W = Math.round(SLOT * 1.5);   // a style chip: 1.5 times the slot (PathStrip)
export const LIT = "#ffffff";                    // the lit route with the Route Tool (render)
const RING = 4;                                   // the ring at the draft's last point, px

export class RouteTool {
  // ctx: {frame, link, map, ask(op, args), note(text), accent(), themeId()}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.strip = null;      // the engine's: {palettes, active, styles, style, kind, kinds}
    this.chips = new Map(); // key -> canvas, drawn once per style, theme and display scale
    this.drawn = 0;
    this.gesture = null;    // the route being drawn: {size, seq}
    this.draft = null;      // its line as the engine last sent it: {strokes, last, n, size}
    this.lit = null;        // the lit route: {id, size, color}
    this.stale = false;     // the routes changed since it was lit: show the next answer
    this.asking = false;    // a route.at request on its way
    this.again = false;     // the pointer moved meanwhile: ask again when it comes
    this.lightColor = () => (this.frame.tool === "path" ? LIT : null);   // main.js widens it
    this.buildRow();
    this.map.marks.push((g) => this.drawDraft(g));
    this.map.on("view", () => this.hover());
  }

  // ------------------------------------------------------------ the options row
  buildRow() {
    const tips = this.frame.tips;
    this.stripRow = new StripRow(this.frame, "The route palette the strip shows",
      () => this.openPicker(),
      { onAdd: () => this.newStyle(), addTip: "Make a new route style" });
    this.row = this.stripRow.row;
    this.row.classList.add("hx-route-row");
    // A divider, then the placement switch (PathBar: packed from the right).
    const sep = document.createElement("span");
    sep.className = "hx-row-sep";
    this.kindButtons = {};
    this.kindBox = document.createElement("span");
    this.kindBox.className = "hx-route-kinds";
    this.kindBox.setAttribute("role", "radiogroup");
    this.row.append(sep, this.kindBox);
    this.frame.addToolRow("path", this.row);
    this.tips = tips;
  }

  openPicker() {
    if (!this.strip) return;
    const extra = this.ctx.editRoutePalettes
      ? ["-", { label: "Edit route palettes...", run: () => this.ctx.editRoutePalettes() }]
      : null;
    this.stripRow.popup(this.strip.palettes, this.strip.active,
      (id) => this.ctx.ask("route_palette", { id }), extra);
  }

  async newStyle() {
    if (!this.ctx.newStyle) return;
    const got = await this.ctx.newStyle(this.strip ? this.strip.active : null);
    if (got && got.createdStyleId) this.stripRow.showLast();
  }

  load(strip) {
    if (strip) this.strip = strip;
    this.render();
  }

  render() {
    const s = this.strip;
    if (!s) return;
    const pal = s.palettes.find(([id]) => id === s.active);
    this.stripRow.setName(pal ? pal[1] : "");
    const els = s.styles.map((st, i) => {
      const el = document.createElement("div");
      el.className = "hx-chip hx-route-chip";
      el.dataset.index = String(i);
      el.dataset.style = st.id;
      const picked = st.id === s.style;
      if (picked) {
        el.classList.add("hx-chosen");
        el.appendChild(uiIcon("path-picked"));   // the picked one, framed (9.17)
      }
      el.appendChild(this.chip(st));
      el.addEventListener("click", () => this.pick(st));
      el.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (!this.strip) return;
        const inPaint = !this.ctx.inPaint || this.ctx.inPaint();
        const own = inPaint && !st.builtin;
        this.frame.menubar.close();
        this.frame.menubar.popup([
          { label: "Edit style...", enabled: () => inPaint,
            run: () => this.ctx.editStyle && this.ctx.editStyle(st.id) },
          { label: "Rename...", enabled: () => own,
            run: () => this.ctx.renameStyle && this.ctx.renameStyle(st.id, st.name) },
          { label: "Delete", enabled: () => own,
            run: () => this.ctx.deleteStyle && this.ctx.deleteStyle(st.id) },
        ], e.clientX, e.clientY, null);
      });
      el.addEventListener("pointerenter", () => this.frame.setHover(st.text));
      el.addEventListener("pointerleave", () => this.frame.setHover(null));
      this.itemTip(el, st);
      return el;
    });
    this.stripRow.inner.replaceChildren(...els);
    this.stripRow.arrows();
    this.renderKinds();
  }

  // The preview card takes the place of the strip item's tooltip (10.07; 13.08).
  itemTip(el, st) {
    this.ctx.card.attach(el, {
      content: () => this.ctx.link.request("card.route", { id: st.id }).then((r) => (r && r.ok ? r.value : null)),
      picture: (content) => this.cardPicture(content.picture),
    });
  }

  // The card's picture (13.08): a stretch of the route in its style through three
  // empty hexes in a row; the engine works out its line.
  cardPicture(pic) {
    const dpr = window.devicePixelRatio || 1;
    const c = document.createElement("canvas");
    c.className = "hx-card-route";
    c.width = Math.round(pic.w * dpr);
    c.height = Math.round(pic.h * dpr);
    c.style.width = `${pic.w}px`;
    c.style.height = `${pic.h}px`;
    const g = c.getContext("2d");
    g.scale(dpr, dpr);
    for (const [x, y] of pic.hexes) {
      hexPath(g, x, y, pic.r - 1);
      g.fillStyle = this.ctx.emptyColor();
      g.fill();
    }
    drawStrokes(g, pic.strokes, 1 / dpr);
    return c;
  }

  // Between hexes, then Through hexes, the next route's placement ticked.
  renderKinds() {
    const s = this.strip;
    if (!this.kindButtons[s.kinds[0][0]]) {
      for (const [kind, name, tip] of s.kinds) {
        const r = this.frame.radio(name, () => this.ctx.ask("route_kind", { kind }));
        r.el.dataset.kind = kind;
        this.tips.add(r.el, tip);
        this.kindButtons[kind] = r;
        this.kindBox.appendChild(r.el);
      }
    }
    for (const [kind, r] of Object.entries(this.kindButtons)) r.set(kind === s.kind);
  }

  // A style's chip: a short line in the style (PathStrip.draw_item), the engine's strokes
  // in chip pixels; drawn once per style, theme and display scale.
  chip(st) {
    const dpr = window.devicePixelRatio || 1;
    const key = JSON.stringify([st.chip, dpr, this.ctx.themeId()]);
    let c = this.chips.get(key);
    if (!c) {
      c = document.createElement("canvas");
      c.width = Math.round(CHIP_W * dpr);
      c.height = Math.round(SLOT * dpr);
      const g = c.getContext("2d");
      g.scale(dpr, dpr);
      drawStrokes(g, st.chip, 1 / dpr);
      this.drawn += 1;
      this.chips.set(key, c);
    }
    const copy = document.createElement("canvas");
    copy.width = c.width;
    copy.height = c.height;
    copy.style.width = `${CHIP_W}px`;
    copy.style.height = `${SLOT}px`;
    copy.getContext("2d").drawImage(c, 0, 0);
    return copy;
  }

  pick(st) {
    this.ctx.ask("route_style", { id: st.id });
    if (this.frame.tool !== "path") this.frame.setTool("path");
  }

  // Shift+wheel: the next (+1) or previous (-1) style, wrapping round, named in the
  // status bar (as the other strips).
  step(delta) {
    const s = this.strip;
    if (!s || !s.styles.length) return;
    const i = s.styles.findIndex((st) => st.id === s.style);
    const n = i < 0 ? (delta > 0 ? 0 : s.styles.length - 1) : (i + delta + s.styles.length) % s.styles.length;
    this.pick(s.styles[n]);
    this.stripRow.show(n);
    this.frame.flash(s.styles[n].text, 2500);
  }

  // ------------------------------------------------------------ drawing
  // Map pixels at the size the route began at, from the map element's pixels.
  at(x, y, size) {
    const map = this.map, k = size / map.size;
    return { x: (x - map.ox) * k, y: (y - map.oy) * k };
  }

  down(e, x, y) {
    const map = this.map, link = this.ctx.link;
    const g = { size: map.size, seq: 0 };
    this.gesture = g;
    this.setLit(null);
    link.request("route.begin", Object.assign(this.at(x, y, g.size), { size: g.size })).then((r) => {
      if (this.gesture !== g) return;
      if (!r || !r.ok) {
        this.gesture = null;
        if (r && r.error) this.ctx.note(r.error);
        this.hover();
        return;
      }
      this.setDraft(r.value, g);
    }).catch(() => {});
    const rect = map.el.getBoundingClientRect();
    const reach = (ev) => {
      if (this.gesture !== g) return;
      const seq = ++g.seq;
      link.request("route.drag", this.at(ev.clientX - rect.left, ev.clientY - rect.top, g.size)).then((r) => {
        if (this.gesture !== g || seq !== g.seq || !r || !r.ok) return;
        this.setDraft(r.value, g);
      }).catch(() => {});
    };
    // The browser may fold the last moves into the release: it counts as one too.
    follow(e, reach, (ev) => {
      if (this.gesture !== g) return;   // cancelled with Esc
      reach(ev);
      this.gesture = null;
      link.request("route.end").then((r) => {
        this.setDraft(null);
        if (r && r.ok && r.value && r.value.note) this.frame.flash(r.value.note, r.value.ms);
        else if (r && !r.ok && r.error) this.ctx.note(r.error);
        this.hover();
      }).catch(() => {});
    });
  }

  setDraft(d, g) {
    this.draft = d ? Object.assign({ size: g.size }, d) : null;
    this.map.marksChanged();
  }

  // Esc while drawing: the route is let go. False when nothing is being drawn.
  cancel() {
    if (!this.gesture) return false;
    this.gesture = null;
    this.setDraft(null);
    this.ctx.link.request("route.cancel").catch(() => {});
    this.hover();
    return true;
  }

  // The draft (PathGesture._draw): its line in its style, and a ring in the accent color
  // at its last point, where the next step starts.
  drawDraft(g) {
    const d = this.draft;
    if (!d) return;
    const map = this.map, k = map.size / d.size, dpr = map.dpr;
    g.save();
    g.translate(map.ox, map.oy);
    g.scale(k, k);
    drawStrokes(g, d.strokes, 1 / (k * dpr));
    g.restore();
    if (d.last) {
      g.beginPath();
      g.arc(d.last[0] * k + map.ox, d.last[1] * k + map.oy, RING, 0, 2 * Math.PI);
      g.strokeStyle = this.ctx.accent();
      g.lineWidth = 2;
      g.stroke();
    }
  }

  // ------------------------------------------------------------ the lit route
  // The pointer moved, or the map under it, or the routes changed: the route under it
  // lights up. One request at a time; a move meanwhile asks again when it comes.
  hover() {
    if (this.map.frozen) return;   // Space held (13.09): the light stays
    const color = this.gesture ? null : this.lightColor();
    const p = this.map.pointer;
    if (!color || !p || this.map.pan) {
      if (!this.map.pan) this.setLit(null);
      return;
    }
    if (this.asking) {
      this.again = true;
      return;
    }
    this.asking = true;
    const size = this.map.size;
    this.ctx.link.request("route.at", Object.assign(this.at(p[0], p[1], size), { size })).then((r) => {
      this.asking = false;
      const still = this.gesture ? null : this.lightColor();
      if (r && r.ok && still) this.setLit(r.value ? Object.assign({ size, color: still }, r.value) : null);
      if (this.again) {
        this.again = false;
        this.hover();
      }
    }).catch(() => {
      this.asking = false;
    });
  }

  // The light on the map: only a change draws (the frame composes the tiles again).
  setLit(v) {
    const old = this.lit;
    if (!v && !old) return;
    if (!this.stale && v && old && v.id === old.id && v.size === old.size && v.color === old.color) return;
    this.stale = false;
    this.lit = v ? { id: v.id, size: v.size, color: v.color } : null;
    this.map.setLight(v ? { line: v.line, w: v.w, size: v.size, color: v.color } : null);
  }

  // The routes changed (drawn, restyled, undone): the light shows the line as it is now.
  routesChanged() {
    this.stale = true;
    this.hover();
  }

  // ------------------------------------------------------------ right-click a route
  // Its name, Rename... and Change style with a submenu per route palette, the route's
  // style ticked (path_tool.path_menu); greyed where the mode doesn't allow it.
  async menu(e, x, y) {
    const size = this.map.size;
    const r = await this.ctx.link.request("route.menu", Object.assign(this.at(x, y, size), { size }));
    if (!r || !r.ok || !r.value) return;
    const m = r.value;
    const on = () => m.allowed;
    const items = [
      { label: m.label, enabled: () => false },
      { sep: true },
      { label: "Rename...", enabled: on, run: () => this.rename(m) },
      { label: "Change style", enabled: on, items: m.palettes.map(([, pname, styles]) => ({
        label: pname, enabled: () => styles.length > 0,
        items: styles.map(([sid, sname]) => ({
          label: sname, radio: () => m.style === sid,
          run: () => this.ctx.ask("route.restyle", { id: m.id, style: sid }),
        })),
      })) },
      { label: "Hidden from players", check: () => !!m.hidden, enabled: on,
        run: () => this.ctx.ask("route.hidden", { id: m.id, hidden: !m.hidden }) },
    ];
    const menus = this.frame.menubar;
    menus.close();
    menus.popup(items, e.clientX, e.clientY, null);
  }

  // Rename... (app.rename_path): a question box in the theme; an empty name takes it off.
  async rename(m) {
    const name = await askText("Rename route", "Route name (empty: none):", m.name);
    if (name !== null) this.ctx.ask("route.rename", { id: m.id, name });
  }
}
