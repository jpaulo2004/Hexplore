// Icons on the map (12.05): every icon a hex shows, bottom first as the engine lists
// them (Document.shown_icons: its tags' pattern, its swatch's icons, its tag icon, its
// own), drawn from their shapes at the size on screen, so they are sharp at every zoom.
// The shapes come ready from the engine in hex radii (looks.icon_def); the screen only
// scales and colors them, as legacy_ui/render.draw_icon does, with real transparency.

import { SQRT3, hexToPixel } from "./hexmath.js";
import { LABEL_FONT } from "./map.js";
import { Pictures } from "./pictures.js";

export const ICON_MIN_SIZE = 11;    // below this hex radius icons are too small to read
const SHADOW_ALPHA = 0.55;          // a drop shadow: black at this share of the icon's opacity
const SHADOW_OFFSET = [0.05, 0.07]; // in hex radii (icons.SHADOW_OFFSET)
const LINK_MARK = "#ffd54f";        // a portal from before 7.18: Stage 6's yellow ring
const MARKER_INSIDE = "#15171c";    // its dark inside (marks.MARKER_INSIDE)
const RING_SCALE = 0.4 * 0.45;      // its radius in hex radii (MARKER_SCALE x ICON_BASE)

export class IconLayer {
  constructor(map) {
    this.map = map;
    this.table = new Map();   // id -> the icon (looks.icon_def)
    this.paths = new Map();   // id -> {fill, shadow, lines, dots}: Path2Ds in hex radii
    this.picStamps = new Map(); // cached transformed picture canvases
    this.picListeners = new Set();
    this.pictures = (map && map.pictures) || new Pictures();
    if (this.pictures.listen) this.pictures.listen(() => this.notifyPictures());
    this.reach = 1.2;         // how far any icon reaches from its hex's centre (hex radii)
    this.workAlpha = 1;
    map.layers.icons = (ctx, r) => this.draw(ctx, r);
    map.layers.markers = (ctx, r) => this.drawMarkers(ctx, r);
  }

  onPicture(fn) {
    this.picListeners.add(fn);
    return () => this.picListeners.delete(fn);
  }

  notifyPictures() {
    for (const fn of [...this.picListeners]) {
      try { fn(); } catch (err) { console.error(err); }
    }
  }

  // Portal markers (12.07): each hex's, along its top (legacy_ui/render._draw_hex_icons), faded
  // with the working Level as its icons are; drawn as icons are, only as big as they.
  drawMarkers(ctx, r) {
    const map = this.map;
    if (!this.visible()) return;
    const size = map.size, pointy = map.pointy;
    const hexes = map.hexesIn(r.rect, size * 1.2);
    // The other Levels' first (11.04), faded as their colors are.
    for (const o of this.others || []) {
      if (!o.markers) continue;
      for (const [q, k] of hexes) {
        const marks = o.markers[`${q},${k}`];
        if (!marks) continue;
        const [x, y] = hexToPixel(q, k, size, pointy);
        this.drawMarkerList(ctx, marks, x, y, size, o.k);
      }
    }
    for (const [q, k] of hexes) {
      const look = map.look(`${q},${k}`);
      if (!look.m) continue;
      const [x, y] = hexToPixel(q, k, size, pointy);
      this.drawMarkerList(ctx, look.m, x, y, size, this.workAlpha);
    }
    map.worldTransform(ctx);
  }

  drawMarkerList(ctx, marks, x, y, size, alpha) {
    for (const m of marks) {
      if (Array.isArray(m)) {
        this.drawRing(ctx, x + m[1] * size, y + m[2] * size, size, alpha * (m[3] ?? 1));
        continue;
      }
      const d = this.table.get(m);
      if (d) this.drawIcon(ctx, d, m, x, y, size, null, 1, alpha);
    }
  }

  drawRing(ctx, x, y, size, alpha) {
    const rr = Math.max(3, RING_SCALE * size);
    this.map.worldTransform(ctx);
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.arc(x, y, rr, 0, 2 * Math.PI);
    ctx.fillStyle = MARKER_INSIDE;
    ctx.fill();
    ctx.lineWidth = Math.max(1.5, rr * 0.45);
    ctx.strokeStyle = LINK_MARK;
    ctx.stroke();
    ctx.globalAlpha = 1;
  }

  load(snap) {
    this.table.clear();
    this.paths.clear();
    this.reach = 1.2;
    this.add(snap.icons);
    if (typeof snap.workAlpha === "number") this.workAlpha = snap.workAlpha;
  }

  add(icons) {
    for (const [id, d] of Object.entries(icons || {})) {
      this.table.set(id, d);
      this.paths.delete(id);
      if (d && d.k === "i" && d.p && this.pictures) this.pictures.get(d.p);
      if (d.r > this.reach) this.reach = d.r;
    }
  }

  visible() {
    return this.map.size >= ICON_MIN_SIZE;
  }

  // The hex's icons, for the hexes whose icons can reach into the region.
  draw(ctx, r) {
    const map = this.map;
    if (!this.visible()) return;
    const size = map.size, pointy = map.pointy;
    const hexes = map.hexesIn(r.rect, size * (this.reach + 0.2));
    const clip = this.patternClip();
    for (const [q, k] of hexes) {
      const look = map.look(`${q},${k}`);
      if (!look.i) continue;
      const [x, y] = hexToPixel(q, k, size, pointy);
      for (const [id, color] of look.i) {
        const d = this.table.get(id);
        if (d) this.drawIcon(ctx, d, id, x, y, size, color, clip, this.workAlpha);
      }
    }
    map.worldTransform(ctx);
  }

  // Where pattern icons are cut, in hex radii (legacy_ui/render._pattern_clip): inside the hex
  // borders when they show, else at the hex's edge.
  patternClip() {
    const map = this.map;
    if (!map.gaps) return 1;
    return Math.max(0.5, 1 - map.gapWidth() / 2 / (map.size * SQRT3 / 2));
  }

  // The icon's shapes in hex radii, kept (Path2D) so each hex only moves and scales them.
  shapes(id, d) {
    let p = this.paths.get(id);
    if (p) return p;
    p = {};
    const poly = (flat) => {
      const path = new Path2D();
      path.moveTo(flat[0], flat[1]);
      for (let i = 2; i < flat.length; i += 2) path.lineTo(flat[i], flat[i + 1]);
      path.closePath();
      return path;
    };
    if (d.k === "g") {
      p.fill = new Path2D();
      p.contours = d.c.map(poly);
      for (const c of p.contours) p.fill.addPath(c);
      if (d.sc) {
        p.shadow = new Path2D();
        for (const c of d.sc) p.shadow.addPath(poly(c));
      }
    } else if (d.k === "p") {
      p.lines = new Path2D();
      p.dots = new Path2D();
      p.evenodd = [];   // a landmark's filled shapes, each filled even-odd (13.02)
      for (const [flat, closed, filled] of d.m) {
        if (filled === 2) {
          p.evenodd.push(poly(flat));
          continue;
        }
        if (filled) {
          p.dots.addPath(poly(flat));
          continue;
        }
        p.lines.moveTo(flat[0], flat[1]);
        for (let i = 2; i < flat.length; i += 2) p.lines.lineTo(flat[i], flat[i + 1]);
        if (closed) p.lines.closePath();
      }
    }
    this.paths.set(id, p);
    return p;
  }

  // Put the drawing at a hex's centre, `scale` pixels to the hex radius.
  place(ctx, x, y, scale) {
    const w = this.map.wt, dpr = w.dpr;
    ctx.setTransform(scale * dpr, 0, 0, scale * dpr, (x - w.rect[0]) * dpr, (y - w.rect[1]) * dpr);
  }

  drawIcon(ctx, d, id, x, y, size, color, clip, alpha) {
    const opacity = d.a * alpha;
    if (opacity <= 0) return;
    // An icon drawn see-through is drawn whole first, then laid on at its opacity,
    // so its outline or shadow doesn't show through (legacy_ui/render.draw_icon mixes
    // each color with what is under it once).
    if (opacity < 1 && d.k !== "p" && (d.k !== "i" || d.sh)) {
      this.drawGroup(ctx, d, id, x, y, size, opacity, clip);
      return;
    }
    ctx.globalAlpha = (d.k === "p" || d.k === "i") ? opacity : 1;
    if (d.k === "g") this.drawShape(ctx, d, id, x, y, size);
    else if (d.k === "t") this.drawText(ctx, d, x, y, size);
    else if (d.k === "i") this.drawImageIcon(ctx, d, x, y, size, clip);
    else this.drawPattern(ctx, d, id, x, y, size, color, clip);
    ctx.globalAlpha = 1;
  }

  drawGroup(ctx, d, id, x, y, size, opacity, clip = 1) {
    const reach = Math.ceil(size * (d.r + 0.2)) + 2;
    const dpr = this.map.wt.dpr;
    const side = Math.ceil(2 * reach * dpr);
    if (!this.scratch || this.scratch.width < side || this.scratch.height < side) {
      this.scratch = new OffscreenCanvas(Math.max(side, 64), Math.max(side, 64));
    }
    const sc = this.scratch, g = sc.getContext("2d");
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, side, side);
    // Draw into the scratch with a world of its own, centred on the hex.
    const saved = this.map.wt;
    this.map.wt = { dpr, rect: [x - reach, y - reach, x + reach, y + reach] };
    g.globalAlpha = 1;
    if (d.k === "g") this.drawShape(g, d, id, x, y, size);
    else if (d.k === "i") this.drawImageIcon(g, d, x, y, size, clip);
    else this.drawText(g, d, x, y, size);
    this.map.wt = saved;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = opacity;
    ctx.drawImage(sc, 0, 0, side, side, (x - reach - saved.rect[0]) * dpr,
      (y - reach - saved.rect[1]) * dpr, side, side);
    ctx.globalAlpha = 1;
  }

  // Offscreen stamp cache for picture icons: drawn once per asset, size, turn and
  // reflection, plus a tinted shadow stamp when needed, then reused across hexes.
  pictureStamp(asset, img, bw, bh, dpr, rot, fh, fv, wantShadow) {
    const pxW = Math.max(1, Math.round(bw * dpr));
    const pxH = Math.max(1, Math.round(bh * dpr));
    const deg = Math.round((((rot % 360) + 360) % 360) * 100) / 100;
    const key = `${asset}|${pxW}|${pxH}|${deg}|${fh ? 1 : 0}|${fv ? 1 : 0}`;
    let entry = this.picStamps.get(key);
    if (!entry) {
      if (this.picStamps.size >= 256) {
        this.picStamps.delete(this.picStamps.keys().next().value);
      }
      const rad = (deg * Math.PI) / 180;
      const c = Math.abs(Math.cos(rad)), sn = Math.abs(Math.sin(rad));
      const cw = Math.max(1, Math.ceil(pxW * c + pxH * sn));
      const ch = Math.max(1, Math.ceil(pxW * sn + pxH * c));
      const canvas = new OffscreenCanvas(cw, ch);
      const sg = canvas.getContext("2d");
      sg.translate(cw / 2, ch / 2);
      if (rad) sg.rotate(rad);
      if (fh || fv) sg.scale(fh ? -1 : 1, fv ? -1 : 1);
      sg.drawImage(img, -pxW / 2, -pxH / 2, pxW, pxH);
      entry = { canvas, shadow: null, w: cw / dpr, h: ch / dpr };
      this.picStamps.set(key, entry);
    }
    if (wantShadow && !entry.shadow) {
      const sh = new OffscreenCanvas(entry.canvas.width, entry.canvas.height);
      const shg = sh.getContext("2d");
      shg.drawImage(entry.canvas, 0, 0);
      shg.globalCompositeOperation = "source-in";
      shg.fillStyle = "#000000";
      shg.fillRect(0, 0, sh.width, sh.height);
      entry.shadow = sh;
    }
    return entry;
  }

  drawImageIcon(ctx, d, x, y, size, clip = 1) {
    if (!d.p || !this.pictures) return;
    const img = this.pictures.get(d.p);
    if (!img) return;
    const nw = img.naturalWidth || img.width, nh = img.naturalHeight || img.height;
    if (!nw || !nh) return;
    const pr = d.s * size;
    const fit = Math.min((2 * pr) / nw, (2 * pr) / nh);
    const bw = nw * fit, bh = nh * fit;
    const w = this.map.wt, dpr = w.dpr;
    const stamp = this.pictureStamp(d.p, img, bw, bh, dpr, d.rot || 0, !!d.fh, !!d.fv, !!d.sh);
    const cx = x + d.x * size, cy = y + d.y * size;
    const alpha = ctx.globalAlpha;
    const clipped = !!(d.cl && this.map && this.map.hexShape);
    if (clipped) {
      ctx.save();
      this.place(ctx, x, y, size);
      ctx.clip(this.map.hexShape(Math.min(clip || 1, 0.985)));
    }
    ctx.setTransform(dpr, 0, 0, dpr, -w.rect[0] * dpr, -w.rect[1] * dpr);
    if (d.sh && stamp.shadow) {
      ctx.globalAlpha = alpha * SHADOW_ALPHA;
      ctx.drawImage(stamp.shadow, cx + SHADOW_OFFSET[0] * size - stamp.w / 2,
        cy + SHADOW_OFFSET[1] * size - stamp.h / 2, stamp.w, stamp.h);
    }
    ctx.globalAlpha = alpha;
    ctx.drawImage(stamp.canvas, cx - stamp.w / 2, cy - stamp.h / 2, stamp.w, stamp.h);
    if (clipped) ctx.restore();
  }

  drawShape(ctx, d, id, x, y, size) {
    const p = this.shapes(id, d);
    this.place(ctx, x, y, size);
    if (p.shadow) {
      // Black at 0.55 of the icon's opacity: a see-through icon is drawn into a group
      // laid on at its opacity (drawGroup), so here the shadow carries 0.55 alone.
      ctx.globalAlpha = SHADOW_ALPHA;
      ctx.fillStyle = "#000000";
      ctx.fill(p.shadow, "evenodd");
      ctx.globalAlpha = 1;
    }
    if (d.f) {
      ctx.fillStyle = d.f;
      ctx.fill(p.fill, "evenodd");
    }
    if (d.o && d.ow) {
      ctx.strokeStyle = d.o;
      ctx.lineJoin = "round";
      ctx.lineWidth = Math.max(1, d.ow * size) / size;
      for (const c of p.contours) ctx.stroke(c);
    }
  }

  drawText(ctx, d, x, y, size) {
    if (!d.t) return;
    const px = Math.max(6, Math.round(d.s * size * 1.25));
    const w = this.map.wt, dpr = w.dpr;
    const tx = x + d.x * size, ty = y + d.y * size;
    const at = (ox, oy) => {
      ctx.setTransform(dpr, 0, 0, dpr, (tx + ox - w.rect[0]) * dpr, (ty + oy - w.rect[1]) * dpr);
      ctx.rotate(d.rot * Math.PI / 180);
    };
    ctx.font = `${px}px ${LABEL_FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    if (d.sh) {
      at(SHADOW_OFFSET[0] * size, SHADOW_OFFSET[1] * size);
      ctx.globalAlpha = SHADOW_ALPHA;
      ctx.fillStyle = "#000000";
      ctx.fillText(d.t, 0, 0);
      ctx.globalAlpha = 1;
    }
    at(0, 0);
    const width = d.o && d.ow ? Math.max(1, d.ow * size) : 0;
    if (width) {
      ctx.strokeStyle = d.o;
      ctx.lineJoin = "round";
      ctx.lineWidth = 2 * Math.max(1, width);
      ctx.strokeText(d.t, 0, 0);
    }
    if (d.f) {
      ctx.fillStyle = d.f;
      ctx.fillText(d.t, 0, 0);
    }
  }

  // A pattern's marks, in its color, cut to the hex inside the borders (11.14).
  drawPattern(ctx, d, id, x, y, size, color, clip) {
    const p = this.shapes(id, d);
    const c = d.f || color;
    if (!c) return;
    this.place(ctx, x, y, size);
    ctx.save();
    ctx.clip(this.map.hexShape(clip));
    ctx.strokeStyle = c;
    ctx.fillStyle = c;
    ctx.lineWidth = Math.max(1, d.w * size) / size;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.stroke(p.lines);
    ctx.fill(p.dots);
    for (const shape of p.evenodd) ctx.fill(shape, "evenodd");
    ctx.restore();
  }
}
