// What dev-tools/perf12.py times (12.03), measured by the screen itself: each row runs
// its work several times and gives back the milliseconds from the start of the work to
// the frame that shows it, per view (fitted, and zoomed in to 42 px as perf11.py).
// Rows come with the steps that make them possible.

import { renderExportBlob } from "./export.js";

const frame = () => new Promise((r) => requestAnimationFrame(() => r()));
const ZOOMED = 42;

export class Perf {
  constructor(screen) {
    this.screen = screen;   // window.hexplore
    this.rows = {
      open: () => this.open(),
      pan: () => this.views((v) => this.pan(v)),
      zoom: () => this.views((v) => this.zoom(v)),
      hover: () => this.views(() => this.hover()),
      paint: () => this.views(() => this.paint(false)),
      stroke: () => this.views(() => this.paint(true)),
      palette: () => this.palette(),
      strip: () => this.strip(),
      // Stage 13 (13.01): the Icon Tool.
      stamp: () => this.views(() => this.stamp(false)),
      stampstroke: () => this.views(() => this.stamp(true)),
      iconpalette: () => this.iconPalette(),
      // 13.02: a pan step zoomed in with a landmark on every hex (perf12.py puts them
      // there before this row).
      landmarkpan: () => this.views((v) => (v === "zoomed" ? this.pan(v) : Promise.resolve([]))),
      // 13.04: the Route Tool (perf12.py puts 300 routes on the map before these rows).
      routehover: () => this.views(() => this.routeHover()),
      routepoint: () => this.views(() => this.routePoint()),
      // 13.07: a swatch's preview card, from the engine's answer asked to the card on
      // screen (its large hex drawn, laid out).
      card: () => this.views((v) => (v === "fitted" ? this.openCard() : Promise.resolve([]))),
      // 14.03: the working Level switched from the Layers list (perf12.py gives the map
      // 20 Levels before this row): from the click to the other Level's map drawn.
      levels: () => this.levelSwitch(),
      // 14.09: Paint, Annotate and Showcase in turn, from the request to the map drawn in
      // the mode (its hex borders, labels and panels).
      modes: () => this.modeSwitch(),
      // 14.12: Hex details for a selection of 100 hexes, from the selection's request to
      // the right panel's form drawn for them (its lines, tags, fields).
      details100: () => this.detailsFor(100),
      // 14b: a search typed into Find, from the key to its results listed and highlighted.
      find: () => this.findTyped(),
      // 14b: one step of dragging a picked image's corner (perf12.py puts an image on the
      // map before this row).
      imagedrag: () => this.imageDrag(),
      // 15.16: a pan step with 1,000 picture icons, a step of dragging an icon in the
      // icon editor, and exporting the map.
      picturepan: () => this.picturePan(),
      editordrag: () => this.editorDrag(),
      export: () => this.exportMap(),
      // 16.15: DM hover, pan and paint stroke with Player View open or 6 players connected.
      dmops: () => this.dmOps(),
    };
  }

  async dmOps() {
    const hover = await this.views(() => this.hover());
    const pan = await this.views((v) => this.pan(v));
    const stroke = await this.views(() => this.paint(true));
    return {
      hover_f: hover.fitted, hover_z: hover.zoomed,
      pan_f: pan.fitted, pan_z: pan.zoomed,
      stroke_f: stroke.fitted, stroke_z: stroke.zoomed,
    };
  }

  has(row) {
    return row in this.rows;
  }

  async run(row) {
    return this.rows[row]();
  }

  async levelSwitch() {
    const h = this.screen, sec = h.layersSection;
    const out = [];
    const levels = () => sec.data.rows.filter((r) => !r.image);
    for (let i = 0; i < 12; i++) {
      const all = levels();
      const row = all[(i * 7 + 3) % all.length];
      if (row.id === sec.data.work) continue;
      const t = performance.now();
      sec.pick(row);
      for (let k = 0; k < 4000 && sec.data.work !== row.id; k++) {
        await new Promise((r) => setTimeout(r, 0));
      }
      await h.settle();
      out.push(performance.now() - t);
    }
    return { list: out };
  }

  async detailsFor(n) {
    const h = this.screen, form = h.details;
    const out = [];
    const all = h.map.hexes.map((x) => [x[0], x[1]]);
    for (let i = 0; i < 8; i++) {
      // Another 100 each time (every other time, the same ones again).
      const start = ((i >> 1) * 131) % Math.max(1, all.length - n);
      const hexes = all.slice(start, start + n);
      await h.link.request("select", { how: "set", hexes: [], anchor: null }).then((r) => h.select.load(r.value));
      await h.settle();
      const t = performance.now();
      const r = await h.link.request("select", { how: "set", hexes, anchor: hexes[hexes.length - 1] });
      h.select.load(r.value);
      for (let k = 0; k < 4000 && !(form.data && form.data.targets.length === hexes.length); k++) {
        await new Promise((res) => setTimeout(res, 0));
      }
      await h.settle();
      out.push(performance.now() - t);
    }
    return { list: out };
  }

  // A search typed into the Find section (14b), with Dim others and Highlight on: from
  // Find asking the engine to the results listed and the map drawn with them. Find first
  // waits for the typing to pause: that wait is counted apart, as `pause`.
  async findTyped() {
    const h = this.screen, map = h.map, link = h.link;
    const folded = h.frame.left.collapsed;
    h.commands.run("find.focus");
    await h.settle();
    const section = document.querySelector(".hx-find-section");
    const input = section.querySelector(".hx-find-input"), list = section.querySelector(".hx-find-results-list");
    const highlight = section.querySelectorAll(".hx-find-row .hx-check")[1];
    highlight.click();
    const pause = [], request = link.request;
    let asked = 0;
    link.request = (op, args) => {
      if (op === "find.search") asked = performance.now();
      return request.call(link, op, args);
    };
    const type = async (text) => {
      const before = map.find, t = performance.now();
      input.value = text;
      input.dispatchEvent(new Event("input", { bubbles: true }));
      for (let k = 0; k < 4000 && map.find === before; k++) await new Promise((r) => setTimeout(r, 0));
      void list.offsetHeight;   // laid out
      map.frameNow();
      pause.push(asked - t);
      return performance.now() - asked;
    };
    const out = await this.views(async () => {
      const took = [];
      for (let i = 0; i < 8; i++) {
        took.push(await type(["ocean", "desert", "forest", "swamp"][i % 4]));
        await h.settle();
      }
      return took;
    });
    link.request = request;
    highlight.click();
    section.querySelector(".hx-find-clear").click();
    h.frame.showLeft(!folded);
    await h.settle();
    return Object.assign(out, { pause });
  }

  // A picked image's corner dragged (14b), the image over 60% of the view: each step from
  // the pointer's move to the picture, its handles and its number boxes drawn. `first` is
  // the step that starts the drag, which takes the image out of the map's drawing (the
  // part under it is drawn again, once). `drawn` counts what the steps after it draw of
  // the map itself (it should stay 0).
  async imageDrag() {
    const h = this.screen, map = h.map, link = h.link;
    const id = h.images.entries[0].id;
    const first = [];
    let drawn = 0;
    h.pieces.images.pick(id);
    const out = await this.views(async () => {
      const f = h.images.entries[0].f * map.size, w = map.cssW, hh = map.cssH;
      await link.request("image.place", { id,
        place: [(w / 2 - map.ox) / f, (hh / 2 - map.oy) / f, 0.6 * w / f, 0.6 * hh / f, 0] });
      await h.settle();
      const r = map.el.getBoundingClientRect();
      const at = (type, x, y) => new PointerEvent(type, { clientX: r.left + x, clientY: r.top + y,
        button: type === "pointermove" ? -1 : 0, buttons: 1, bubbles: true, cancelable: true });
      const x = 0.8 * w, y = 0.8 * hh;
      map.el.dispatchEvent(at("pointerdown", x, y));
      const took = [];
      let before = 0;
      for (let i = 0; i <= 60; i++) {
        const t = performance.now();
        map.el.dispatchEvent(at("pointermove", x - i * 4, y - i * 2));
        map.frameNow();
        (i ? took : first).push(performance.now() - t);
        if (!i) before = map.stats.regions + map.stats.tiles;
        await frame();
      }
      drawn += map.stats.regions + map.stats.tiles - before;
      map.el.dispatchEvent(at("pointerup", x, y));
      await h.settle();
      for (let i = 0; i < 2; i++) await link.request("undo");   // the drag, the place
      await h.settle();
      return took;
    });
    h.pieces.images.pick(null);
    await h.settle();
    return Object.assign(out, { first, drawn: [drawn] });
  }

  async modeSwitch() {
    const h = this.screen;
    const out = [];
    const order = ["annotate", "showcase", "paint"];
    for (let i = 0; i < 9; i++) {
      const mode = order[i % order.length];
      const t = performance.now();
      await h.modes.set(mode);
      await h.settle();
      out.push(performance.now() - t);
    }
    return { list: out };
  }

  async setup(opts = {}) {
    if (opts.labels) this.screen.map.setLabels(true);
    await this.screen.settle();
  }

  // The time until the screen has drawn what the work changed.
  async timed(work) {
    const t = performance.now();
    await work();
    await this.screen.settle();
    return performance.now() - t;
  }

  async views(fn) {
    const map = this.screen.map;
    const out = {};
    for (const view of ["fitted", "zoomed"]) {
      map.fit();
      await this.screen.settle();
      if (view === "zoomed") {
        // Zoomed in to 42 px about the middle of the map, as perf11.py.
        map.size = ZOOMED;
        map.autoFit = false;
        map.ox = map.cssW / 2 - this.centre(map)[0];
        map.oy = map.cssH / 2 - this.centre(map)[1];
        map.invalidateAll();
        await this.screen.settle();
      }
      out[view] = await fn(view);
    }
    return out;
  }

  centre(map) {
    const hs = map.hexes;
    const h = hs[Math.floor(hs.length / 2)];
    const s = map.size, p = map.pointy;
    return p ? [s * Math.sqrt(3) * (h[0] + h[1] / 2), s * 1.5 * h[1]]
      : [s * 1.5 * h[0], s * Math.sqrt(3) * (h[1] + h[0] / 2)];
  }

  // A pan step: 14 pixels, as perf11.py's, 120 of them one way then back (far enough
  // for new strips of the map to be drawn). The time is the screen's own work for the
  // step (as perf11.py times Tk's), the frame drawn now.
  async pan() {
    const map = this.screen.map;
    const out = [];
    for (let i = 0; i < 240; i++) {
      const dx = i < 120 ? -14 : 14;
      const t = performance.now();
      map.panBy(dx, 0);
      map.frameNow();
      out.push(performance.now() - t);
      await frame();
    }
    return out;
  }

  // A zoom step: the wheel one notch in or out about the middle: the map drawn sharp at
  // the new zoom (the glide before it is left out: it only shows what is drawn).
  async zoom() {
    const map = this.screen.map;
    const out = [];
    for (let i = 0; i < 8; i++) {
      const f = i % 2 ? 1 / 1.12 : 1.12;
      const t = performance.now();
      map.zoomTo(map.size * f, map.cssW / 2, map.cssH / 2);
      map.endGlide();
      map.frameNow();
      out.push(performance.now() - t);
      await frame();
    }
    return out;
  }

  // The pointer moved to another hex (12.14): the time until the outline, the hover
  // window and the status bar show it (the engine's answer included). Nothing else is
  // drawn: `drawn` counts the map's own drawing meanwhile (it should stay 0).
  async hover() {
    const h = this.screen, map = h.map;
    const r = map.el.getBoundingClientRect();
    const on = map.hexes.filter(([q, rr]) => {
      const [x, y] = map.centerOf(q, rr);
      return x > 20 && y > 20 && x < map.cssW - 20 && y < map.cssH - 20;
    });
    const out = [];
    const before = map.stats.regions + map.stats.tiles;
    for (let i = 0; i < 30; i++) {
      const [q, rr] = on[Math.floor((i * 7919) % on.length)];
      const [x, y] = map.centerOf(q, rr);
      const t = performance.now();
      map.el.dispatchEvent(new PointerEvent("pointermove", { clientX: r.left + x, clientY: r.top + y, bubbles: true }));
      // The engine's answer in, then the marks drawn now (what the next frame does),
      // as the other rows time the screen's own work rather than the display's frames.
      for (let k = 0; k < 2000; k++) {
        const c = h.hover.content;
        if (c && c.h && c.h[0] === q && c.h[1] === rr) break;
        await new Promise((res) => setTimeout(res, 0));
      }
      map.drawMarks();
      out.push(performance.now() - t);
      await frame();
    }
    out.drawn = map.stats.regions + map.stats.tiles - before;
    return out;
  }

  // Painting (12.16): one hex painted with a click (`stroke` false), or the next hex of
  // a stroke (a drag along a row of hexes): from the request to the hex drawn in its
  // new paint (the engine's answer, its look and the map's part around it drawn now, as
  // the pan row times its frame).
  async paint(stroke) {
    const h = this.screen, map = h.map, link = h.link;
    const inView = ([q, r]) => {
      const [x, y] = map.centerOf(q, r);
      return x > 20 && y > 20 && x < map.cssW - 20 && y < map.cssH - 20;
    };
    const on = map.hexes.filter(inView);
    const mid = on[Math.floor(on.length / 2)];
    const row = on.filter(([, r]) => r === mid[1]).sort((a, b) => a[0] - b[0]).slice(0, 21);
    const out = [];
    const color = stroke ? "#3a5f8a" : null;
    if (stroke) {
      await link.request("swatch", { color });
      await link.request("stroke.begin", { h: row[0] });
    }
    for (let i = 1; i < row.length; i++) {
      const hx = stroke ? row[i] : on[Math.floor((i * 7919) % on.length)];
      const c = color || `#${(0x203040 + i * 0x0b0907).toString(16).slice(-6)}`;
      if (!stroke) await link.request("swatch", { color: c });
      const key = `${hx[0]},${hx[1]}`;
      const t = performance.now();
      if (stroke) link.request("stroke.hex", { h: hx });
      else {
        link.request("stroke.begin", { h: hx });
        link.request("stroke.end");
      }
      for (let k = 0; k < 2000 && map.look(key).s !== c; k++) {
        await new Promise((r) => setTimeout(r, 0));
      }
      map.frameNow();
      out.push(performance.now() - t);
      await frame();
    }
    if (stroke) await link.request("stroke.end");
    // Back as it was: the stroke is one step; the clicks are one each.
    for (let i = stroke ? 1 : row.length - 1; i > 0; i--) await link.request("undo");
    await h.settle();
    return out;
  }

  // The Swatch Tool's palette switched (12.16): from the pick to the strip drawn with
  // the new palette's chips (the engine's answer included). The first time a palette
  // shows, its chips are drawn; later, the kept drawings are used.
  async palette() {
    const h = this.screen, sw = h.swatches;
    h.frame.setTool("paint");
    const out = [];
    for (let i = 0; i < 8; i++) {
      const id = i % 2 ? "pal_terrain" : "pal_underground";
      const t = performance.now();
      await h.link.request("palette", { id });
      for (let k = 0; k < 500 && (!sw.strip || sw.strip.active !== id); k++) {
        await new Promise((r) => setTimeout(r, 0));
      }
      out.push(performance.now() - t);
      await frame();
    }
    return out;
  }

  // The Swatch Tool's strip drawn again (12.16; perf11's ui strip row): its chips kept,
  // and `first`, the first draw (every chip drawn).
  async strip() {
    const h = this.screen, sw = h.swatches;
    h.frame.setTool("paint");
    await h.link.request("palette", { id: "pal_terrain" });
    await h.settle();
    const kept = [], first = [];
    for (let i = 0; i < 20; i++) {
      const t = performance.now();
      sw.render();
      kept.push(performance.now() - t);
      await frame();
    }
    for (let i = 0; i < 5; i++) {
      sw.chips.clear();
      const t = performance.now();
      sw.render();
      first.push(performance.now() - t);
      await frame();
    }
    return { kept, first };
  }

  // The Icon Tool (13.01): stamping one hex (a click), and one hex of a stroke: from the
  // request to the hex drawn with its new icon, as the paint rows.
  async stamp(stroke) {
    const h = this.screen, map = h.map, link = h.link;
    const inView = ([q, r]) => {
      const [x, y] = map.centerOf(q, r);
      return x > 20 && y > 20 && x < map.cssW - 20 && y < map.cssH - 20;
    };
    const on = map.hexes.filter(inView);
    const mid = on[Math.floor(on.length / 2)];
    const row = on.filter(([, r]) => r === mid[1]).sort((a, b) => a[0] - b[0]).slice(0, 21);
    h.frame.setTool("stamp");
    await link.request("stamp_icon", { id: "p_star" });
    const out = [];
    if (stroke) await link.request("stroke.begin", { h: row[0], tool: "stamp" });
    for (let i = 1; i < row.length; i++) {
      const hx = stroke ? row[i] : on[Math.floor((i * 7919) % on.length)];
      const key = `${hx[0]},${hx[1]}`;
      const before = (map.look(key).i || []).length;
      const t = performance.now();
      if (stroke) link.request("stroke.hex", { h: hx });
      else {
        link.request("stroke.begin", { h: hx, tool: "stamp" });
        link.request("stroke.end");
      }
      for (let k = 0; k < 2000 && (map.look(key).i || []).length <= before; k++) {
        await new Promise((r) => setTimeout(r, 0));
      }
      map.frameNow();
      out.push(performance.now() - t);
      await frame();
    }
    if (stroke) await link.request("stroke.end");
    for (let i = stroke ? 1 : row.length - 1; i > 0; i--) await link.request("undo");
    await h.settle();
    return out;
  }

  // The Icon Tool's palette switched (13.01): from the pick to the strip drawn with the
  // new palette's chips.
  async iconPalette() {
    const h = this.screen, it = h.iconTool;
    h.frame.setTool("stamp");
    const ids = it.strip.palettes.map(([id]) => id);
    const out = [];
    for (let i = 0; i < 8; i++) {
      const id = ids[i % Math.min(ids.length, 3)];
      const t = performance.now();
      await h.link.request("icon_palette", { id });
      for (let k = 0; k < 500 && (!it.strip || it.strip.active !== id); k++) {
        await new Promise((r) => setTimeout(r, 0));
      }
      out.push(performance.now() - t);
      await frame();
    }
    return out;
  }

  // The lit route (13.04): the pointer moved onto another route with the Route Tool,
  // to the route lit up (the engine's answer in, the frame composed now). Nothing of the
  // map is drawn again: `drawn` counts the map's own drawing meanwhile (it should be 0).
  async routeHover() {
    const h = this.screen, map = h.map, rt = h.routeTool;
    h.frame.setTool("path");
    const d = h.routes.data;
    if (!d) return [];
    const k = map.size / d.size;
    const r = map.el.getBoundingClientRect();
    // A point 30% along a step of each route line in view (its first stroke's).
    const spots = [];
    const seen = new Set();
    for (const u of d.units) {
      for (const [flat] of u.s) {
        if (flat.length < 4) continue;
        const key = `${flat[0]},${flat[1]}`;
        if (seen.has(key)) continue;
        seen.add(key);
        const x = (flat[0] + (flat[2] - flat[0]) * 0.3) * k + map.ox;
        const y = (flat[1] + (flat[3] - flat[1]) * 0.3) * k + map.oy;
        if (x > 20 && y > 20 && x < map.cssW - 20 && y < map.cssH - 20) spots.push([x, y]);
      }
    }
    if (spots.length < 2) return [];
    const out = [];
    const before = map.stats.regions + map.stats.tiles;
    for (let i = 0; i < 30; i++) {
      const [x, y] = spots[(i * 7919) % spots.length];
      const was = rt.lit;
      const t = performance.now();
      map.el.dispatchEvent(new PointerEvent("pointermove", { clientX: r.left + x, clientY: r.top + y, bubbles: true }));
      for (let n = 0; n < 2000 && (rt.lit === was || rt.asking); n++) {
        await new Promise((res) => setTimeout(res, 0));
      }
      map.frameNow();
      out.push(performance.now() - t);
      await frame();
    }
    out.drawn = map.stats.regions + map.stats.tiles - before;
    map.el.dispatchEvent(new PointerEvent("pointerleave", { bubbles: true }));
    return out;
  }

  // A drawn route's next point (13.04): from the pointer's step to the next hex to the
  // draft drawn there (the engine's answer in, the marks drawn now).
  async routePoint() {
    const h = this.screen, map = h.map, rt = h.routeTool, link = h.link;
    h.frame.setTool("path");
    const on = map.hexes.filter(([q, r]) => {
      const [x, y] = map.centerOf(q, r);
      return x > 20 && y > 20 && x < map.cssW - 20 && y < map.cssH - 20;
    });
    const mid = on[Math.floor(on.length / 2)];
    const row = on.filter(([, r]) => r === mid[1]).sort((a, b) => a[0] - b[0]).slice(0, 21);
    const g = { size: map.size, seq: 0 };
    rt.gesture = g;
    const [x0, y0] = map.centerOf(row[0][0], row[0][1]);
    let got = await link.request("route.begin", Object.assign(rt.at(x0, y0, g.size), { size: g.size }));
    rt.setDraft(got.value, g);
    const out = [];
    for (let i = 1; i < row.length; i++) {
      const [x, y] = map.centerOf(row[i][0], row[i][1]);
      const t = performance.now();
      got = await link.request("route.drag", rt.at(x, y, g.size));
      rt.setDraft(got.value, g);
      map.drawMarks();
      out.push(performance.now() - t);
      await frame();
    }
    await link.request("route.cancel");
    rt.gesture = null;
    rt.setDraft(null);
    await h.settle();
    return out;
  }

  async openCard() {
    const h = this.screen, card = h.card;
    h.frame.setTool("paint");
    const chips = [...document.querySelectorAll(".hx-tool-row[data-tool=paint] .hx-chip[data-kind=color]")];
    if (!chips.length) return [];
    const out = [];
    for (let i = 0; i < 20; i++) {
      const el = chips[i % chips.length];
      card.close();
      const t = performance.now();
      card.pending = el;
      await card.open(el, el.hxCard);
      void card.el.offsetHeight;   // laid out
      out.push(performance.now() - t);
      await frame();
    }
    card.close();
    return out;
  }

  // Stage 15 (15.16): pan step with 1,000 picture icons placed across the map.
  async picturePan() {
    const h = this.screen;
    h.map.invalidateAll();
    h.map.frameNow();
    for (let k = 0; k < 2000; k++) {
      let busy = false;
      for (const [, it] of h.map.pictures.items) {
        if (!it.ready && !it.failed) { busy = true; break; }
      }
      if (!busy && h.map.pictures.items.size > 0) break;
      await new Promise((r) => setTimeout(r, 10));
    }
    await h.settle();
    return this.views((v) => this.pan(v));
  }

  // One step of dragging an icon in the icon editor: pointermove -> engine reply ->
  // canvas redraw and next frame.
  async editorDrag() {
    const h = this.screen, link = h.link;
    const rightWas = h.frame.rightShown();
    if (!rightWas) h.frame.showRight(true);
    // Pick a hex that already has at least one icon on screen (hex 0 from make_map).
    const hx = h.map.hexes.find(([q, r]) => (h.map.look(`${q},${r}`).i || []).length > 0) || h.map.hexes[0];
    await link.request("select", { how: "set", hexes: [[hx[0], hx[1]]], anchor: [hx[0], hx[1]] })
      .then((r) => h.select.load(r.value));
    const findBtn = () => [...document.querySelectorAll('.hx-details-section[data-section="Icons"] button')]
      .find((b) => b.textContent === "Edit icons..." && !b.disabled);
    for (let k = 0; k < 1000 && !(h.details && h.details.data && h.details.data.targets.length === 1 && findBtn()); k++) {
      await new Promise((r) => setTimeout(r, 10));
    }
    const btn = findBtn();
    if (!btn) throw new Error("Edit icons button not found");
    btn.click();
    for (let k = 0; k < 1000 && !document.querySelector(".hx-icon-editor-window .hx-ed-canvas"); k++) {
      await new Promise((r) => setTimeout(r, 10));
    }
    await h.settle();
    const canvas = document.querySelector(".hx-icon-editor-window .hx-ed-canvas");
    if (!canvas) throw new Error("Icon editor canvas did not open");
    const r = canvas.getBoundingClientRect();
    const sp = document.querySelectorAll(".hx-icon-editor-window .hx-ed-spin");
    sp[0].value = "0";
    sp[0].dispatchEvent(new Event("change"));
    await h.settle();
    const at = (type, x, y) => new PointerEvent(type, {
      clientX: r.left + x, clientY: r.top + y,
      button: type === "pointermove" ? -1 : 0, buttons: 1, bubbles: true, cancelable: true,
    });
    const x0 = 215, y0 = 215;
    canvas.dispatchEvent(at("pointerdown", x0, y0));
    for (let k = 0; k < 2000 && link.waiting.size; k++) {
      await new Promise((res) => setTimeout(res, 0));   // the press's reply starts the drag
    }
    const out = [], drawn = [];
    for (let i = 1; i <= 24; i++) {
      const before = sp[0].value;
      const t = performance.now();
      canvas.dispatchEvent(at("pointermove", x0 + i * 2, y0 + i));
      for (let k = 0; k < 2000 && sp[0].value === before; k++) {
        await new Promise((res) => setTimeout(res, 0));
      }
      drawn.push(performance.now() - t);
      await frame();
      out.push(performance.now() - t);
    }
    canvas.dispatchEvent(at("pointerup", x0 + 48, y0 + 24));
    await h.settle();
    h.windows.close("icon-editor");
    for (let k = 0; k < 1000 && document.querySelector(".hx-icon-editor-window"); k++) {
      await new Promise((res) => setTimeout(res, 0));
    }
    await link.request("undo");
    if (!rightWas) h.frame.showRight(false);
    await h.settle();
    return { step: out, drawn };
  }

  // Exporting the whole map to PNG (at N=50, all 2,500 hexes at 24 px; N=100 at 16 px
  // to stay under the 10 million pixel limit).
  async exportMap() {
    const h = this.screen, link = h.link;
    const hexSize = h.map.hexes.length > 3000 ? 16 : 24;
    const choices = {
      format: "png", quality: 90, area: "whole", levels: "shown",
      gaps: true, labels: true, icons: true, markers: true,
      size_by: "hex", hex_px: hexSize, width_px: 2000,
    };
    const draw = [], total = [];
    for (let i = 0; i < 3; i++) {
      const t0 = performance.now();
      const started = await link.request("export.start", {
        choices, shading: true, other_routes: true, other_portals: true,
      });
      if (!started || !started.ok || !started.value) {
        throw new Error(`export.start failed: ${JSON.stringify(started)}`);
      }
      const { token, scene } = started.value;
      const td = performance.now();
      const blob = await renderExportBlob(scene, h.map.pictures);
      draw.push(performance.now() - td);
      const res = await fetch(`export?token=${encodeURIComponent(token)}`, { method: "POST", body: blob });
      if (!res.ok) throw new Error(`export upload failed: ${res.status}`);
      total.push(performance.now() - t0);
      await frame();
    }
    return { draw, total };
  }

  async open() {
    const h = this.screen;
    const path = h.mapInfo && h.mapInfo.path;
    if (!path) return null;
    const out = [];
    for (let i = 0; i < 3; i++) {
      const before = h.snapshotsTaken();
      out.push(await this.timed(async () => {
        await h.link.request("open", { path });
        while (h.snapshotsTaken() === before) await frame();
      }));
    }
    return out;
  }
}
