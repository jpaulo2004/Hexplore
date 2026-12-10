// Image layers (12.07): each picture placed, sized, turned and cropped as the old
// screen places it (image_render.placement, images.crop_box), drawn by the browser from
// the map's own picture (with or without Pillow), at its opacity, see-through. The
// Levels drawn over an image cover it hex by hex (Renderer.image_cover, worked out by
// the engine as each hex's `v`); on the base Scale and above it the picture also shows
// past the map's edge, below the base only under the hexes on screen.

import { hexToPixel, hexKey } from "./hexmath.js";

export class ImageLayer {
  constructor(map) {
    this.map = map;
    this.entries = [];
    this.hiddenId = null;   // hidden from baked tiles during drag preview or crop mode
    map.layers.images = (ctx, r) => this.draw(ctx, r);
  }

  load(entries) {
    this.entries = entries || [];
  }

  // An image's centre, size and turn in map pixels at the zoom.
  placement(e) {
    const f = e.f * this.map.size;
    return { cx: e.x * f, cy: e.y * f, w: e.w * f, h: e.h * f, a: e.rot * Math.PI / 180 };
  }

  box(e) {
    const p = this.placement(e);
    const c = Math.cos(p.a), s = Math.sin(p.a);
    const xs = [], ys = [];
    for (const [dx, dy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      const x = dx * p.w / 2, y = dy * p.h / 2;
      xs.push(p.cx + x * c - y * s);
      ys.push(p.cy + x * s + y * c);
    }
    return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
  }

  // The pixels the crop leaves (images.crop_box).
  source(e, img) {
    const W = img.naturalWidth, H = img.naturalHeight;
    const [l, t, r, b] = e.crop;
    let x0 = Math.round(l * W), y0 = Math.round(t * H);
    const x1 = Math.round(W - r * W), y1 = Math.round(H - b * H);
    x0 = Math.min(x0, W - 1);
    y0 = Math.min(y0, H - 1);
    return [x0, y0, Math.max(x0 + 1, x1) - x0, Math.max(y0 + 1, y1) - y0];
  }

  draw(ctx, r) {
    if (!this.entries.length) return;
    const map = this.map, region = r.rect;
    const tile = r.world, dpr = tile.dpr;
    const wpx = Math.ceil((region[2] - region[0]) * dpr), hpx = Math.ceil((region[3] - region[1]) * dpr);
    if (wpx < 1 || hpx < 1) return;
    const belowBase = map.sheet && map.sheet[1] > 0;
    for (const e of this.entries) {
      if (e.id === this.hiddenId) continue;
      const b = this.box(e);
      if (b[2] < region[0] || b[0] > region[2] || b[3] < region[1] || b[1] > region[3]) continue;
      const img = map.pictures.get(e.pic);
      if (!img) continue;
      const sc = this.scratch(wpx, hpx);
      const g = sc.getContext("2d");
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.globalCompositeOperation = "source-over";
      g.clearRect(0, 0, wpx, hpx);
      const p = this.placement(e);
      g.setTransform(dpr, 0, 0, dpr, -region[0] * dpr, -region[1] * dpr);
      g.translate(p.cx, p.cy);
      g.rotate(p.a);
      g.imageSmoothingQuality = "high";
      const [sx, sy, sw, sh] = this.source(e, img);
      g.drawImage(img, sx, sy, sw, sh, -p.w / 2, -p.h / 2, p.w, p.h);
      this.mask(g, e, region, dpr, wpx, hpx, belowBase);
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalAlpha = e.op;
      ctx.drawImage(sc, 0, 0, wpx, hpx, (region[0] - tile.rect[0]) * dpr,
        (region[1] - tile.rect[1]) * dpr, wpx, hpx);
      ctx.globalAlpha = 1;
      map.worldTransform(ctx);
    }
  }

  // Keep the picture where the Levels over it let it show (each hex's share), and,
  // below the base Scale, only under the hexes on screen.
  mask(g, e, region, dpr, wpx, hpx, belowBase) {
    const map = this.map, key = String(e.below);
    const back = belowBase ? 0 : 1;
    const hexes = map.hexesIn(region, map.size);
    const special = [];
    for (const [q, r] of hexes) {
      const look = map.look(hexKey(q, r));
      const v = look.v && key in look.v ? look.v[key] : 1;
      if (v !== back) special.push([q, r, v]);
    }
    if (!special.length) {
      if (back === 1) return;
      g.setTransform(1, 0, 0, 1, 0, 0);
      g.clearRect(0, 0, wpx, hpx);
      return;
    }
    const m = this.maskCanvas(wpx, hpx);
    const mg = m.getContext("2d");
    mg.setTransform(1, 0, 0, 1, 0, 0);
    mg.globalCompositeOperation = "copy";
    mg.fillStyle = `rgba(0,0,0,${back})`;
    mg.fillRect(0, 0, wpx, hpx);
    mg.globalCompositeOperation = "source-over";
    const size = map.size, pointy = map.pointy, shape = map.hexShape(size + 0.5 / dpr);
    for (const [q, r, v] of special) {
      const [x, y] = hexToPixel(q, r, size, pointy);
      mg.setTransform(dpr, 0, 0, dpr, (x - region[0]) * dpr, (y - region[1]) * dpr);
      mg.globalCompositeOperation = "destination-out";
      mg.fillStyle = "#000";
      mg.fill(shape);
      if (v > 0) {
        mg.globalCompositeOperation = "source-over";
        mg.fillStyle = `rgba(0,0,0,${v})`;
        mg.fill(shape);
      }
    }
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.globalCompositeOperation = "destination-in";
    g.drawImage(m, 0, 0);
    g.globalCompositeOperation = "source-over";
  }

  scratch(w, h) {
    if (!this._scratch || this._scratch.width < w || this._scratch.height < h) {
      this._scratch = new OffscreenCanvas(Math.max(w, 256), Math.max(h, 256));
    }
    return this._scratch;
  }

  maskCanvas(w, h) {
    if (!this._mask || this._mask.width < w || this._mask.height < h) {
      this._mask = new OffscreenCanvas(Math.max(w, 256), Math.max(h, 256));
    }
    return this._mask;
  }

  // Live preview of a moved, resized or turned image on the handles canvas (CSS px).
  drawPreview(ctx, e, place) {
    const img = this.map.pictures.get(e.pic);
    if (!img) return;
    const f = e.f * this.map.size;
    const [x, y, w, h, rot] = place;
    const cx = x * f + this.map.ox, cy = y * f + this.map.oy;
    const pw = w * f, ph = h * f;
    const [sx, sy, sw, sh] = this.source(e, img);
    ctx.save();
    ctx.globalAlpha = e.op;
    ctx.translate(cx, cy);
    ctx.rotate(rot * Math.PI / 180);
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, sx, sy, sw, sh, -pw / 2, -ph / 2, pw, ph);
    ctx.restore();
  }

  // Crop mode preview on the handles canvas: whole picture, cut-away dimmed.
  drawCropPreview(ctx, e, wholePlace, crop, cutAway = 0.35) {
    const img = this.map.pictures.get(e.pic);
    if (!img) return;
    const f = e.f * this.map.size;
    const [fx, fy, fw, fh, rot] = wholePlace;
    const cx = fx * f + this.map.ox, cy = fy * f + this.map.oy;
    const pw = fw * f, ph = fh * f;
    const [left, top, right, bottom] = crop;
    const cl = -pw / 2 + left * pw, ct = -ph / 2 + top * ph;
    const cw = (1 - left - right) * pw, ch = (1 - top - bottom) * ph;
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(rot * Math.PI / 180);
    ctx.imageSmoothingQuality = "high";
    ctx.save();
    ctx.beginPath();
    ctx.rect(-pw / 2, -ph / 2, pw, ph);
    ctx.rect(cl, ct, cw, ch);
    ctx.clip("evenodd");
    ctx.globalAlpha = e.op * cutAway;
    ctx.drawImage(img, -pw / 2, -ph / 2, pw, ph);
    ctx.restore();
    ctx.save();
    ctx.beginPath();
    ctx.rect(cl, ct, cw, ch);
    ctx.clip();
    ctx.globalAlpha = e.op;
    ctx.drawImage(img, -pw / 2, -ph / 2, pw, ph);
    ctx.restore();
    ctx.restore();
  }
}
