// Tokens on the map (16.04): drawn above icons and routes at a size that reads cleanly
// at every zoom. Multiple tokens on the same hex fan neatly around its center.
import { hexToPixel } from "./hexmath.js";

const MIN_RADIUS = 12;
const MAX_RADIUS = 28;
const HEX_SHARE = 0.42;
const GHOST_ALPHA = 0.35;

function cssVar(name, fallback) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

export class TokenLayer {
  constructor(map, icons) {
    this.map = map;
    this.icons = icons;
    this.list = [];
    this.offsets = new Map();
    map.layers.tokens = (ctx, r) => this.draw(ctx, r);
  }

  setOffset(id, offset) {
    if (offset) this.offsets.set(id, offset);
    else this.offsets.delete(id);
    this.map.invalidateAll();
  }

  load(tokens) {
    this.list = Array.isArray(tokens) ? tokens : [];
    this.map.invalidateAll();
  }

  tokenRadius(size = this.map.size) {
    return Math.max(MIN_RADIUS, Math.min(size * HEX_SHARE, MAX_RADIUS));
  }

  reach() {
    return Math.max(1.2, (this.tokenRadius(this.map.size) + 8) / Math.max(1, this.map.size));
  }

  // World positions [{tok, x, y, r}] for all tokens on the active sheet.
  positions(size = this.map.size, pointy = this.map.pointy) {
    if (!this.list.length) return [];
    const r = this.tokenRadius(size);
    const groups = new Map();
    for (const t of this.list) {
      const k = `${t.q},${t.r}`;
      let arr = groups.get(k);
      if (!arr) groups.set(k, arr = []);
      arr.push(t);
    }
    const out = [];
    for (const arr of groups.values()) {
      const [cx, cy] = hexToPixel(arr[0].q, arr[0].r, size, pointy);
      if (arr.length === 1) {
        const off = this.offsets.get(arr[0].id);
        out.push({
          tok: arr[0],
          x: cx + (off ? off[0] : 0),
          y: cy + (off ? off[1] : 0),
          r,
        });
        continue;
      }
      const spread = r * 0.68;
      for (let i = 0; i < arr.length; i++) {
        const a = (2 * Math.PI * i) / arr.length - Math.PI / 2;
        const off = this.offsets.get(arr[i].id);
        out.push({
          tok: arr[i],
          x: cx + Math.cos(a) * spread + (off ? off[0] : 0),
          y: cy + Math.sin(a) * spread + (off ? off[1] : 0),
          r,
        });
      }
    }
    return out;
  }

  atScreen(sx, sy) {
    const map = this.map;
    const wx = sx - map.ox, wy = sy - map.oy;
    const pos = this.positions(map.size, map.pointy);
    for (let i = pos.length - 1; i >= 0; i--) {
      const p = pos[i];
      if (Math.hypot(wx - p.x, wy - p.y) <= p.r + 3) return p.tok;
    }
    return null;
  }

  draw(ctx, r) {
    if (!this.list.length) return;
    const map = this.map;
    const [x0, y0, x1, y1] = r.rect;
    const placed = this.positions(map.size, map.pointy);
    const pad = this.tokenRadius(map.size) + 6;
    for (const p of placed) {
      if (p.x + pad < x0 || p.x - pad > x1 || p.y + pad < y0 || p.y - pad > y1) continue;
      this.drawTokenAt(ctx, p.tok, p.x, p.y, p.r);
    }
    map.worldTransform(ctx);
  }

  drawTokenAt(ctx, tok, x, y, r) {
    const map = this.map;
    const d = this.icons.table.get(tok.ref);
    const bg = cssVar("--hx-panels", "#25222e");
    const ring = cssVar("--hx-accent", "#b59cff");
    const outline = cssVar("--hx-borders", "#3f394f");

    map.worldTransform(ctx);
    ctx.save();
    if (tok.hidden) ctx.globalAlpha = GHOST_ALPHA;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = bg;
    ctx.fill();
    ctx.lineWidth = Math.max(1.5, r * 0.14);
    ctx.strokeStyle = ring;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(x, y, r * 0.88, 0, 2 * Math.PI);
    ctx.strokeStyle = outline;
    ctx.lineWidth = Math.max(1, r * 0.06);
    ctx.stroke();

    // Clip icon inside the circular medallion so wide/tall pictures fit neatly.
    ctx.beginPath();
    ctx.arc(x, y, r * 0.88, 0, 2 * Math.PI);
    ctx.clip();
    ctx.globalAlpha = 1;
    if (d) this.icons.drawIcon(ctx, d, tok.ref, x, y, r * 1.85, tok.c || null, 1, 1);
    ctx.restore();
    map.worldTransform(ctx);
  }
}
