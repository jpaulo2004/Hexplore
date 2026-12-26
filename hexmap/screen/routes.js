// Routes on the map (12.07): the engine draws each route's line, joints and all
// (route_joints.geometry), at the zoom the screen asks for, and the screen strokes what
// it is sent, as legacy_ui/render.draw_strokes does: only the units near what is being drawn.
// While a new zoom's lines are on their way, the last ones are scaled.

const ASK_MS = 120;

export function drawStrokes(ctx, strokes, unitPx) {
  for (const [flat, w, color, dash, ends, band] of strokes) {
    if (flat.length < 4) continue;
    ctx.beginPath();
    ctx.moveTo(flat[0], flat[1]);
    for (let i = 2; i < flat.length; i += 2) ctx.lineTo(flat[i], flat[i + 1]);
    if (band) {   // a piece of a blend: a polygon, outlined so its pieces meet
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.lineWidth = unitPx;
      ctx.strokeStyle = color;
      ctx.stroke();
      continue;
    }
    ctx.strokeStyle = color;
    ctx.lineWidth = w;
    ctx.lineJoin = "round";
    if (dash) {   // dashed strokes keep round dashes
      ctx.setLineDash(dash);
      ctx.lineCap = "round";
      ctx.stroke();
      ctx.setLineDash([]);
      continue;
    }
    // A line has one cap for both ends: a flat end (a joint) and a free one get flat
    // caps and a round dot at the free end.
    const both = ends === 3;
    ctx.lineCap = both ? "round" : "butt";
    ctx.stroke();
    if (!both) {
      ctx.fillStyle = color;
      const n = flat.length;
      for (const [on, x, y] of [[ends & 1, flat[0], flat[1]], [ends & 2, flat[n - 2], flat[n - 1]]]) {
        if (!on) continue;
        ctx.beginPath();
        ctx.arc(x, y, w / 2, 0, 2 * Math.PI);
        ctx.fill();
      }
    }
  }
}

export class RouteLayer {
  constructor(map, link) {
    this.map = map;
    this.link = link;
    this.data = null;     // {size, units: [{b: box, s: strokes}]}
    this.timer = null;     // a request for the zoom's routes, on its way
    this.others = [];      // the other Levels' (12.08): [{id, k, routes, markers}]
    map.layers.routes = (ctx, r) => this.draw(ctx, r);
    map.layers.otherRoutes = (ctx, r) => this.drawOthers(ctx, r);
    map.on("view", () => this.ask());
    map.waits.push(() => this.timer !== null);
  }

  load(routes) {
    if (routes) {
      this.data = routes;
      this.map.invalidateAll();
    }
    this.ask();
  }

  // Ask for the routes at the zoom on screen once it has settled.
  ask() {
    clearTimeout(this.timer);
    this.timer = setTimeout(() => {
      this.timer = null;
      const size = Math.round(this.map.size * 1000) / 1000;
      if (this.map.glide || (this.data && this.data.size === size)) return;
      this.link.request("routes", { size }).catch(() => {});
    }, ASK_MS);
  }

  loadOthers(others) {
    this.others = others || [];
    this.map.invalidateAll();
  }

  // The other Levels' routes (11.04), each Level drawn whole, then laid on at its
  // strength, so a route's border and line never darken twice: real transparency
  // where the old screen mixed each route toward the colors under it.
  drawOthers(ctx, r) {
    const map = this.map, tile = r.world, dpr = tile.dpr, region = r.rect;
    for (const o of this.others) {
      if (!o.routes || !o.routes.units.length) continue;
      const wpx = Math.ceil((region[2] - region[0]) * dpr), hpx = Math.ceil((region[3] - region[1]) * dpr);
      if (!this.scratch || this.scratch.width < wpx || this.scratch.height < hpx) {
        this.scratch = new OffscreenCanvas(Math.max(wpx, 256), Math.max(hpx, 256));
      }
      const g = this.scratch.getContext("2d");
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, wpx, hpx);
      const saved = map.wt;
      map.wt = { dpr, rect: [region[0], region[1], region[2], region[3]] };
      this.drawUnits(g, { rect: region }, o.routes.units, o.routes.size);
      map.wt = saved;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = o.k;
      ctx.drawImage(this.scratch, 0, 0, wpx, hpx, (region[0] - tile.rect[0]) * dpr,
        (region[1] - tile.rect[1]) * dpr, wpx, hpx);
      ctx.globalAlpha = 1;
      map.worldTransform(ctx);
    }
  }

  draw(ctx, r) {
    const d = this.data;
    if (!d || !d.units.length) return;
    this.drawUnits(ctx, r, d.units, d.size);
  }

  // Units (drawn at `at` px per hex radius) scaled to the zoom, within the region.
  drawUnits(ctx, r, units, at) {
    const map = this.map, k = map.size / at;
    const [x0, y0, x1, y1] = r.rect;
    const w = map.wt, dpr = w.dpr;
    ctx.setTransform(k * dpr, 0, 0, k * dpr, -w.rect[0] * dpr, -w.rect[1] * dpr);
    for (const u of units) {
      const b = u.b;
      if (b[2] * k < x0 || b[0] * k > x1 || b[3] * k < y0 || b[1] * k > y1) continue;
      if (typeof u.a === "number" && u.a < 1) {
        this.drawUnitFaded(ctx, r, u, k);
        ctx.setTransform(k * dpr, 0, 0, k * dpr, -w.rect[0] * dpr, -w.rect[1] * dpr);
        continue;
      }
      drawStrokes(ctx, u.s, 1 / (k * dpr));
    }
    map.worldTransform(ctx);
  }

  // Draw a hidden route whole on a scratch canvas first, then fade it once so its border
  // and line never double-darken on the DM's map (16.03).
  drawUnitFaded(ctx, r, u, k) {
    const tile = this.map.wt, dpr = tile.dpr, region = r.rect;
    const rx0 = region[0], ry0 = region[1];
    const wpx = Math.max(1, Math.ceil((region[2] - rx0) * dpr));
    const hpx = Math.max(1, Math.ceil((region[3] - ry0) * dpr));
    if (!this.ghostScratch || this.ghostScratch.width < wpx || this.ghostScratch.height < hpx) {
      this.ghostScratch = new OffscreenCanvas(Math.max(wpx, 256), Math.max(hpx, 256));
    }
    const g = this.ghostScratch.getContext("2d");
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, wpx, hpx);
    g.setTransform(k * dpr, 0, 0, k * dpr, -rx0 * dpr, -ry0 * dpr);
    drawStrokes(g, u.s, 1 / (k * dpr));
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = u.a;
    ctx.drawImage(this.ghostScratch, 0, 0, wpx, hpx,
      (rx0 - tile.rect[0]) * dpr, (ry0 - tile.rect[1]) * dpr, wpx, hpx);
    ctx.globalAlpha = 1;
  }
}
