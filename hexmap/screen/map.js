// The map (12.04 on): hexes drawn smooth on a canvas, panned and zoomed as the old
// screen does (right- or middle-drag pans, the wheel zooms about the pointer, F fits).
//
// Drawing: the map is drawn in tiles (pictures of TILE pixels at the zoom and the
// display's scale), and the canvas on screen shows the tiles under the view. A pan step
// only shows other tiles: those around the view are drawn ahead while the screen is
// idle, and one still missing is drawn whole before it shows, so no hex on screen is
// ever half drawn. A change to some hexes draws again just the area around them, every
// layer in order, clipped to that area. Zooming glides: the tiles are shown scaled while
// it glides, then drawn again, sharp, at the new zoom.
//
// The marks (Find's highlight, the selection, the hover outline, the tools' lines) have
// a canvas of their own over the map, so moving the pointer never draws the map again;
// the coordinate labels are over everything, in tiles of their own.

import { SQRT3, hexToPixel, pixelToHex, cornerOffsets, axialToOffset, hexKey, gridBounds } from "./hexmath.js";
import { CELL, labelColorFor } from "./colors.js";
import { Pictures } from "./pictures.js";

export const MIN_SIZE = 5;
export const MAX_SIZE = 160;
const WHEEL_STEP = 1.12;
const GLIDE_MS = 110;
const PHOTO_MIN_SIZE = 6;     // below this hex radius a photo shows as its average color
const AROUND_AMOUNT = 0.45;   // the big hexes around a dive, dimmer (marks.AROUND_AMOUNT)
const DIM_AMOUNT = 0.72;      // Find's "Dim others": how far toward the background (marks.DIM_AMOUNT)
const FIND = "#ff7ad9";       // Find's highlight (colors.FIND)
const TILE_BASE = 2.5;        // a tiled photo's tile height at scale 1, in hex radii
const FIT_MARGIN = 36, FIT_MARGIN_AROUND = 90;
const DARKNESS = 0.45;        // a shadow band: black at this much (shadows.DARKNESS)
const LABEL_MAX_PX = 15;
const REPORT_MS = 120;        // the view is told to the engine this long after it stops
const TILE = 256;             // a tile's side, in pixels (CSS) of the map at its zoom
const AHEAD = 0.5;            // tiles are drawn ahead this share of a view past each side
const AHEAD_BUDGET_MS = 8;    // and at most this long at a time

// The order the map is drawn in, bottom to top (12.09). Written here only: every
// drawing of the map goes through `drawRegion`, which draws these in this order:
//   paint        hexes: paint, photos, tag looks (the Level stack, see-through)
//   shadows      drop shadows (12.06)
//   images       image layers (12.07)
//   markers      portal markers, other Levels' faded ones first (12.07, 12.08)
//   borders      hex borders, when on: over everything above, under what follows
//   otherRoutes  other Levels' faded routes (12.08)
//   litRoute     the lit route's outline (Stage 13)
//   routes       routes (12.07): over the borders
//   icons        icons, patterns first as shown_icons orders them (12.05): over routes
//   findDim      Find's "Dim others" (14.01): every hex but the ones found, faded
// Over these, on canvases of their own: the picked image's frame and handles (14.01,
// `handles`), the marks (Find's highlight, the selection, the hover outline, the tools'
// lines; `marks`), then the coordinate labels.
export const LAYERS = ["paint", "shadows", "images", "markers", "borders", "otherRoutes",
  "litRoute", "routes", "icons", "findDim", "tokens"];
// A tile keeps what lies under the lit route on its canvas and what lies over it (routes
// and icons) on a second one (13.04): a frame shows the first, then the lit route's
// outline (`light`), then the second, so lighting a route up never draws the map again.
const LIT = LAYERS.indexOf("litRoute");

export class MapView {
  constructor(host, screen) {
    this.host = host;
    this.screen = screen;   // the link, settings, theme
    this.el = document.createElement("div");
    this.el.className = "hx-map";
    this.base = canvas("hx-map-base");
    this.handlesCanvas = canvas("hx-map-handles");
    this.marksCanvas = canvas("hx-map-marks");
    this.labelsCanvas = canvas("hx-map-labels");
    this.el.append(this.base, this.handlesCanvas, this.marksCanvas, this.labelsCanvas);
    host.appendChild(this.el);
    this.pictures = new Pictures(() => this.invalidateAll());
    this.layers = {};        // layer name -> fn(ctx, region) (the steps add theirs)
    this.size = 24;
    this.ox = 0;
    this.oy = 0;
    this.pointy = true;
    this.hexes = [];
    this.index = new Map();  // "q,r" -> [q, r]
    this.focus = null;
    this.looks = new Map();
    this.fills = {};
    this.sheet = null;
    this.mode = "paint";
    this.gaps = true;
    this.showLabels = false;
    this.coordMode = "Axial";
    this.transparentHoles = false;
    this.colors = { bg: "#0d0f13", empty: CELL };
    this.autoFit = true;
    this.tiles = null;       // {size, dpr, pointy, map: "i,j" -> tile, labelPx}
    this.oldTiles = null;    // the last zoom's, shown scaled while a glide ends
    this.pool = [];          // tile canvases to use again
    this.dirtyAll = true;
    this.dirtyRects = [];
    this.glide = null;
    this.frameAsked = false;
    this.cssW = 0;
    this.cssH = 0;
    this.dpr = window.devicePixelRatio || 1;
    this.marks = [];         // fn(ctx) drawers for the marks canvas (12.14, 12.15)
    // The picked image's frame and handles (14.01: Gemini's imagehandles.js adds its
    // drawer): fn(ctx) drawers for their canvas, over the tiles and under the marks,
    // drawn with the marks (so on hover and with the view, never with the map).
    this.handles = [];
    // Find (14.01: Gemini's find.js sets it with setFind): the hexes found, by key,
    // whether the others are dimmed, and whether the found ones are outlined.
    this.find = { keys: new Set(), hexes: [], dim: false, outline: false };
    this.marksAsked = false;
    this.light = null;       // the lit route (13.04), see setLight
    this.pointer = null;     // where the pointer is on the map (CSS px), or null
    this.hovered = null;     // the hex under it, [q, r], or null (12.14)
    this.onHover = null;     // fn(h) when it changes
    this.onLeftDown = null;  // fn(event, x, y): a left press, for the tool in use
    this.onShiftWheel = null;   // fn(+1 or -1): Shift+wheel, for the tool's strip
    this.hoverHeld = () => false;   // true while something else holds the pointer
    this.frozen = false;            // Space held (13.09)
    this.frozenAt = null;
    this.waits = [];         // fn() -> true while a layer waits for something to draw
    this.reportTimer = null;
    this.pan = null;         // a right- or middle-drag in progress
    this.listeners = { view: [] };
    this.stats = { worlds: 0, regions: 0, tiles: 0 };
    this.setupInput();
    new ResizeObserver(() => this.resized()).observe(host);
    this.watchScale();
    this.resized();
  }

  on(type, fn) {
    this.listeners[type].push(fn);
  }

  // How far, in hex radii, anything drawn for a hex reaches from its centre (icons
  // can stick out; the icon layer says how far).
  reach() {
    return this.reachOf ? this.reachOf() : 1.2;
  }

  // ------------------------------------------------------------ the engine's data
  load(snap) {
    const oldPlace = this.sheet ? `${this.sheet[1]}|${this.sheet[2]}` : null;
    this.sheet = snap.view.sheet;
    const place = `${this.sheet[1]}|${this.sheet[2]}`;
    this.mode = snap.view.mode || "paint";
    this.pointy = snap.pointy;
    this.hexes = snap.hexes;
    this.index = new Map(this.hexes.map((h) => [hexKey(h[0], h[1]), h]));
    this.focus = snap.focus;
    this.fills = snap.fills || {};
    this.looks = new Map(Object.entries(snap.looks || {}));
    this.extents = null;
    this.applySettings(snap.settings);
    this.setTheme(snap.theme);
    const v = snap.view;
    if (oldPlace === null && v.zoom && v.pan) {
      // A reload: the view kept for this screen.
      this.size = clamp(v.zoom);
      this.ox = v.pan[0];
      this.oy = v.pan[1];
      this.autoFit = false;
    } else if (oldPlace === null || place !== oldPlace) {
      // Another Scale or place (app._sheet_changed): fit to the big hex dived into, the
      // small hexes of the hex dived on (`fit`), or the whole Scale; then land on a hex.
      this.fitTo = snap.fit || null;
      this.autoFit = true;
      this.glide = null;
    }
    if (this.autoFit) this.fit(false);
    if (snap.land) this.centerOn(snap.land[0], snap.land[1]);
    this.invalidateAll();
  }

  centerOn(q, r) {
    const [x, y] = this.centerOf(q, r);
    this.ox += this.cssW / 2 - x;
    this.oy += this.cssH / 2 - y;
    this.autoFit = false;
    this.viewChanged();
  }

  change(msg) {
    if (msg.fills) Object.assign(this.fills, msg.fills);
    if (msg.settings) {
      const before = this.gaps;
      this.applySettings(msg.settings);
      if (before !== this.gaps) this.invalidateAll();
    }
    if (msg.looks) {
      const keys = Object.keys(msg.looks);
      for (const k of keys) this.looks.set(k, msg.looks[k]);
      this.invalidateHexes(keys);
    }
  }

  applySettings(s) {
    if (!s) return;
    this.settings = s;
    const g = s.gaps;
    this.gaps = g && typeof g[this.mode] === "boolean" ? g[this.mode] : this.mode === "paint";
  }

  setTheme(theme) {
    if (!theme) return;
    const c = theme.colors;
    this.colors = { bg: c.map, empty: theme.empty || CELL };
    this.invalidateAll();
  }

  look(key) {
    return this.looks.get(key) || DEFAULT_LOOK;
  }

  applyFollow(follow) {
    if (!follow || !follow.zoom) return;
    this.size = clamp(follow.zoom);
    if (follow.center && this.cssW > 0 && this.cssH > 0) {
      this.ox = this.cssW / 2 - follow.center[0] * this.size;
      this.oy = this.cssH / 2 - follow.center[1] * this.size;
    } else if (follow.pan) {
      this.ox = follow.pan[0];
      this.oy = follow.pan[1];
    }
    this.autoFit = false;
    this.glide = null;
    this.viewChanged();
  }

  // ------------------------------------------------------------ the view
  centerOf(q, r) {
    const [x, y] = hexToPixel(q, r, this.size, this.pointy);
    return [x + this.ox, y + this.oy];
  }

  hexAt(x, y) {
    return pixelToHex(x - this.ox, y - this.oy, this.size, this.pointy);
  }

  has(q, r) {
    return this.index.has(hexKey(q, r));
  }

  gapWidth() {
    return this.size < 14 ? 1 : 2;
  }

  lineWidth() {
    return Math.max(1.5, Math.min(3.5, this.size / 11));
  }

  fitHexes() {
    return this.fitTo || this.focus || this.hexes;
  }

  // Fit Grid to Window (F): the Scale on show (below the base, the big hex dived into).
  fitAll() {
    this.fitTo = null;
    this.fit();
  }

  fit(draw = true) {
    const w = this.cssW, h = this.cssH, cells = this.fitHexes();
    if (w < 20 || h < 20 || !cells.length) return;
    const [x0, y0, x1, y1] = gridBounds(cells, 1, this.pointy);
    const around = this.sheet && this.sheet[1] > 0 && this.focus && this.focus.length !== this.hexes.length;
    const m = around ? FIT_MARGIN_AROUND : FIT_MARGIN;
    this.size = clamp(Math.min((w - 2 * m) / Math.max(1e-6, x1 - x0),
      (h - 2 * m) / Math.max(1e-6, y1 - y0)));
    const [a0, b0, a1, b1] = gridBounds(cells, this.size, this.pointy);
    this.ox = w / 2 - (a0 + a1) / 2;
    this.oy = h / 2 - (b0 + b1) / 2;
    this.autoFit = !this.fitTo;   // fitted to some hexes: a resize keeps the place
    this.glide = null;
    if (draw) this.viewChanged();
  }

  zoomBy(factor) {
    this.zoomTo(this.size * factor, this.cssW / 2, this.cssH / 2);
  }

  // Zoom about (ax, ay), gliding there.
  zoomTo(newSize, ax, ay) {
    newSize = clamp(newSize);
    const from = this.glide ? this.glide.to : { size: this.size, ox: this.ox, oy: this.oy };
    if (Math.abs(newSize - from.size) < 1e-6) return;
    const f = newSize / from.size;
    const to = { size: newSize, ox: ax + (from.ox - ax) * f, oy: ay + (from.oy - ay) * f };
    const now = { size: this.size, ox: this.ox, oy: this.oy };
    this.glide = { from: now, to, start: performance.now() };
    this.autoFit = false;
    this.askFrame();
    this.report();
  }

  panBy(dx, dy) {
    if (!dx && !dy) return;
    if (this.glide) {   // a pan during a glide moves where it ends too
      this.glide.to.ox += dx;
      this.glide.to.oy += dy;
    }
    this.ox += dx;
    this.oy += dy;
    this.autoFit = false;
    this.viewChanged();
  }

  viewChanged() {
    this.askFrame();
    this.report();
    for (const fn of this.listeners.view) fn();
    this.updateHover();   // the map moved under a still pointer
  }

  // ------------------------------------------------------------ the hex hovered (12.14)
  // The hex under the pointer, worked out again when the pointer or the map moves. A
  // change calls onHover; only the marks are drawn again (never the map).
  updateHover() {
    if (this.frozen || this.hoverHeld()) return;
    let h = null;
    if (this.pointer) {
      const got = this.hexAt(this.pointer[0], this.pointer[1]);
      if (got && this.index.has(hexKey(got[0], got[1]))) h = got;
    }
    const same = h === this.hovered || (h && this.hovered && h[0] === this.hovered[0] && h[1] === this.hovered[1]);
    if (same) return;
    this.hovered = h;
    this.marksChanged();
    if (this.onHover) this.onHover(h);
  }

  // Hold Space (13.09): the hex hovered and the pointer's spot stay as they are (the
  // spot kept on its place of the map as it pans and zooms); letting go catches up.
  freeze(on) {
    if (on) {
      const p = this.pointer;
      this.frozenAt = p ? [(p[0] - this.ox) / this.size, (p[1] - this.oy) / this.size] : null;
      this.frozen = true;
      return;
    }
    this.frozen = false;
    this.frozenAt = null;
    this.updateHover();
    this.marksChanged();
  }

  // Where the pointer is for the marks that follow it (the Portal Tool's line): while
  // hover is frozen, where it was.
  hoverPoint() {
    if (!this.frozen) return this.pointer;
    const f = this.frozenAt;
    return f ? [this.ox + f[0] * this.size, this.oy + f[1] * this.size] : null;
  }

  // Draw the marks again (the hover outline, the selection...), not the map.
  marksChanged() {
    if (this.marksAsked) return;
    this.marksAsked = true;
    requestAnimationFrame(() => {
      this.marksAsked = false;
      if (!this.frameAsked) this.drawMarks();
    });
  }

  // A hex's outline on the marks canvas, at `scale` of its size (legacy_ui/render._poly).
  outline(ctx, h, color, scale = 0.97, width = null) {
    const [cx, cy] = this.centerOf(h[0], h[1]);
    const pts = cornerOffsets(this.size * scale, this.pointy);
    ctx.beginPath();
    pts.forEach(([dx, dy], i) => (i ? ctx.lineTo(cx + dx, cy + dy) : ctx.moveTo(cx + dx, cy + dy)));
    ctx.closePath();
    ctx.strokeStyle = color;
    ctx.lineWidth = width || this.lineWidth();
    ctx.lineJoin = "miter";
    ctx.stroke();
  }

  // The marks' line width (legacy_ui/render.line_width).
  lineWidth() {
    return Math.max(1.5, Math.min(3.5, this.size / 11));
  }

  report() {
    if (this.ignoreReport) return;
    clearTimeout(this.reportTimer);
    this.reportTimer = setTimeout(() => {
      const target = this.glide ? this.glide.to : this;
      const center = this.cssW > 0 && this.cssH > 0
        ? [(this.cssW / 2 - target.ox) / target.size, (this.cssH / 2 - target.oy) / target.size]
        : null;
      this.screen.link.request("view", { pan: [target.ox, target.oy], zoom: target.size, center })
        .catch(() => {});
    }, REPORT_MS);
  }

  resized() {
    const r = this.host.getBoundingClientRect();
    const w = Math.max(1, Math.round(r.width)), h = Math.max(1, Math.round(r.height));
    if (w === this.cssW && h === this.cssH && this.dpr === (window.devicePixelRatio || 1)) return;
    const dw = w - this.cssW, dh = h - this.cssH;
    const first = this.cssW === 0;
    this.cssW = w;
    this.cssH = h;
    this.dpr = window.devicePixelRatio || 1;
    for (const c of [this.base, this.handlesCanvas, this.marksCanvas, this.labelsCanvas]) {
      c.width = Math.round(w * this.dpr);
      c.height = Math.round(h * this.dpr);
      c.style.width = `${w}px`;
      c.style.height = `${h}px`;
    }
    if (this.autoFit) {
      this.fit(false);
    } else if (!first) {
      this.ox += dw / 2;
      this.oy += dh / 2;
    }
    // The view changed with the map's size: what follows it (the status bar's hex size,
    // the View section) hears it too (14.04).
    this.viewChanged();
  }

  // A new display scale (the window moved to another monitor, or the system's
  // scaling changed): everything is drawn again for it, so it stays sharp.
  watchScale() {
    const mq = matchMedia(`(resolution: ${window.devicePixelRatio || 1}dppx)`);
    mq.addEventListener("change", () => this.scaleChanged(), { once: true });
  }

  scaleChanged() {
    this.resized();
    this.invalidateAll();
    this.watchScale();
  }

  // ------------------------------------------------------------ input
  setupInput() {
    const el = this.el;
    el.addEventListener("pointerdown", (e) => {
      if (e.button === 0 && this.frozen) {   // hover frozen (13.09): clicks do nothing
        e.preventDefault();
        return;
      }
      if (e.button === 0 && e.altKey && !(this.altPicks && this.altPicks())) {
        // Alt+click (Option+click on macOS): the next smaller Scale at that hex; not with
        // Erase, where Alt picks what to erase (map_view, 10.09).
        const r = this.el.getBoundingClientRect();
        const h = this.hexAt(e.clientX - r.left, e.clientY - r.top);
        if (this.onDive) this.onDive(h);
        e.preventDefault();
        return;
      }
      if (e.button === 0 && this.onLeftDown) {   // the tool in use (12.15, 12.16)
        const r = this.el.getBoundingClientRect();
        e.preventDefault();
        this.onLeftDown(e, e.clientX - r.left, e.clientY - r.top);
        return;
      }
      if (e.button === 1 || e.button === 2) {
        el.setPointerCapture(e.pointerId);
        this.pan = { x: e.clientX, y: e.clientY, id: e.pointerId, button: e.button,
          x0: e.clientX, y0: e.clientY };
        el.classList.add("hx-panning");
        e.preventDefault();
      }
    });
    el.addEventListener("pointermove", (e) => {
      if (this.pan && e.pointerId === this.pan.id) {
        this.panBy(e.clientX - this.pan.x, e.clientY - this.pan.y);
        this.pan.x = e.clientX;
        this.pan.y = e.clientY;
      }
      const r = this.el.getBoundingClientRect();
      this.pointer = [e.clientX - r.left, e.clientY - r.top];
      this.updateHover();
      if (this.onPointer) this.onPointer(this.pointer);   // the lit route (13.04)
    });
    // Off the map: no hex is hovered, but for a move onto the floating hover window's
    // rows, which keep its hex so they can be clicked (12.14).
    el.addEventListener("pointerleave", (e) => {
      if (e.relatedTarget && e.relatedTarget.closest && e.relatedTarget.closest(".hx-keeps-hover")) return;
      this.pointer = null;
      this.updateHover();
      if (this.onPointer) this.onPointer(null);
    });
    const end = (e) => {
      if (this.pan && e.pointerId === this.pan.id) {
        const pan = this.pan;
        this.pan = null;
        el.classList.remove("hx-panning");
        // A right-click (no drag): a tool's menu there (the Route Tool's, 13.04).
        if (e.type === "pointerup" && pan.button === 2 && this.onRightClick
            && Math.abs(e.clientX - pan.x0) + Math.abs(e.clientY - pan.y0) <= 4) {
          const r = this.el.getBoundingClientRect();
          this.onRightClick(e, e.clientX - r.left, e.clientY - r.top);
        }
      }
    };
    el.addEventListener("pointerup", end);
    el.addEventListener("pointercancel", end);
    el.addEventListener("wheel", (e) => {
      e.preventDefault();
      if (e.shiftKey) {   // Shift+wheel steps through the tool's strip (12.16): up goes back
        const d = e.deltaY || e.deltaX;
        if (d && this.onShiftWheel) this.onShiftWheel(d < 0 ? -1 : 1);
        return;
      }
      if (e.ctrlKey) return;
      const d = -e.deltaY;
      if (!d) return;
      const unit = e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? 800 : 1;
      const px = d * unit;
      const steps = Math.abs(px) >= 120 ? px / 120 : Math.sign(px);
      const r = this.el.getBoundingClientRect();
      this.zoomTo(this.size * WHEEL_STEP ** Math.max(-3, Math.min(3, steps)),
        e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
  }

  // ------------------------------------------------------------ what needs drawing
  invalidateAll() {
    this.dirtyAll = true;
    this.askFrame();
  }

  // Hexes whose looks changed: the area around them is drawn again (their neighbors'
  // shadow bands and icons reach into it).
  invalidateHexes(keys) {
    if (keys.length > 300) {
      this.invalidateAll();
      return;
    }
    // A hex's neighbors' bands reach into it, and icons can reach further.
    const reach = this.size * Math.max(2.2, this.reach() + 1.2);
    for (const k of keys) {
      const h = this.index.get(k);
      if (!h) continue;
      const [x, y] = hexToPixel(h[0], h[1], this.size, this.pointy);
      this.dirtyRects.push([x - reach, y - reach, x + reach, y + reach]);
    }
    this.askFrame();
  }

  askFrame() {
    if (this.frameAsked) return;
    this.frameAsked = true;
    requestAnimationFrame((t) => {
      this.frameAsked = false;
      this.frame(t);
    });
  }

  busy() {
    return !!this.glide || this.frameAsked || this.marksAsked || this.dirtyAll || this.dirtyRects.length > 0
      || !this.pictures.idle() || !!this._ahead || this.waits.some((fn) => fn());
  }

  // ------------------------------------------------------------ frames
  // Draw now what the next frame would (for the perf rows and the tests).
  frameNow() {
    this.frame();
  }

  // Finish a glide at once.
  endGlide() {
    if (this.glide) this.glide.start = -Infinity;
  }

  frame() {
    if (this.glide) {
      const g = this.glide;
      const t = Math.min(1, (performance.now() - g.start) / GLIDE_MS);
      if (t >= 1) {
        this.size = g.to.size;
        this.ox = g.to.ox;
        this.oy = g.to.oy;
        this.glide = null;
        for (const fn of this.listeners.view) fn();
      } else {
        // The size glides geometrically, and the place with it, so the point under
        // the pointer stays put; the tiles are shown scaled meanwhile.
        const k = 1 - (1 - t) ** 3;
        this.size = g.from.size * (g.to.size / g.from.size) ** k;
        const f = (this.size - g.from.size) / (g.to.size - g.from.size);
        this.ox = g.from.ox + (g.to.ox - g.from.ox) * f;
        this.oy = g.from.oy + (g.to.oy - g.from.oy) * f;
        this.show();
        this.askFrame();
        return;
      }
    }
    this.checkTiles();
    this.show();
    this.fillAhead();
  }

  // The view's rectangle in map pixels (relative to hex (0, 0)).
  viewRect() {
    return [-this.ox, -this.oy, this.cssW - this.ox, this.cssH - this.oy];
  }

  // ------------------------------------------------------------ tiles
  // The map is drawn in square tiles of TILE pixels, at the zoom and the display's
  // scale. A frame shows the tiles under the view (drawing any it lacks); while the
  // screen is idle, the tiles around the view are drawn ahead (`fillAhead`), so a pan
  // step finds them ready. Changed hexes draw again just the part of each tile they
  // touch. Tiles far from the view are let go.
  tileKey(i, j) {
    return `${i},${j}`;
  }

  tileRect(i, j) {
    return [i * TILE, j * TILE, (i + 1) * TILE, (j + 1) * TILE];
  }

  // The tiles (i, j) a rect of map pixels touches, within the map's reach.
  tilesIn(rect) {
    const r = intersect(rect, this.mapRect());
    if (!r) return [];
    const out = [];
    for (let j = Math.floor(r[1] / TILE); j * TILE < r[3]; j++) {
      for (let i = Math.floor(r[0] / TILE); i * TILE < r[2]; i++) out.push([i, j]);
    }
    return out;
  }

  checkTiles() {
    const t = this.tiles;
    if (!t || t.size !== this.size || t.dpr !== this.dpr || t.pointy !== this.pointy || this.dirtyAll) {
      // A new zoom: the old tiles are kept to show scaled until the new ones are drawn.
      this.oldTiles = t && !this.dirtyAll ? t : null;
      this.tiles = { size: this.size, dpr: this.dpr, pointy: this.pointy, map: new Map(),
        labelPx: this.showLabels && this.mode === "paint" ? this.labelPx() : 0 };   // Paint's (14.09)
      this.dirtyAll = false;
      this.dirtyRects = [];
      this.stats.worlds += 1;
    }
    if (this.dirtyRects.length) {
      const rects = this.dirtyRects;
      this.dirtyRects = [];
      for (const r of rects) {
        for (const [i, j] of this.tilesIn(r)) {
          const tile = this.tiles.map.get(this.tileKey(i, j));
          const part = tile && intersect(r, tile.rect);
          if (part) this.drawTilePart(tile, part);
        }
      }
    }
  }

  // A tile, drawn now if it isn't yet.
  tile(i, j) {
    const key = this.tileKey(i, j);
    let tile = this.tiles.map.get(key);
    if (!tile) {
      const dpr = this.dpr, side = Math.ceil(TILE * dpr);
      const canvas = this.pool.pop() || new OffscreenCanvas(side, side);
      const top = this.pool.pop() || new OffscreenCanvas(side, side);
      for (const c of [canvas, top]) {
        if (c.width !== side) {
          c.width = side;
          c.height = side;
        }
      }
      tile = { i, j, canvas, ctx: canvas.getContext("2d"), top, topCtx: top.getContext("2d"),
        rect: this.tileRect(i, j), dpr, labels: null };
      this.tiles.map.set(key, tile);
      this.drawTilePart(tile, tile.rect);
      this.stats.tiles = (this.stats.tiles || 0) + 1;
    }
    return tile;
  }

  drawTilePart(tile, part) {
    this.drawRegion(tile.ctx, tile, part);
    if (this.tiles.labelPx >= 8) this.drawLabelRegion(tile, part);
  }

  // While the screen is idle: the tiles near the view, nearest first, a few at a time.
  fillAhead() {
    if (this._ahead) return;
    this._ahead = setTimeout(() => {
      this._ahead = null;
      if (this.glide || !this.tiles) return;
      const v = this.viewRect();
      const mx = this.cssW * AHEAD, my = this.cssH * AHEAD;
      const want = this.tilesIn([v[0] - mx, v[1] - my, v[2] + mx, v[3] + my]);
      const cx = (v[0] + v[2]) / 2, cy = (v[1] + v[3]) / 2;
      want.sort((a, b) => Math.hypot((a[0] + 0.5) * TILE - cx, (a[1] + 0.5) * TILE - cy)
        - Math.hypot((b[0] + 0.5) * TILE - cx, (b[1] + 0.5) * TILE - cy));
      const t0 = performance.now();
      let left = false;
      for (const [i, j] of want) {
        if (this.tiles.map.has(this.tileKey(i, j))) continue;
        if (performance.now() - t0 > AHEAD_BUDGET_MS) {
          left = true;
          break;
        }
        this.tile(i, j);
      }
      this.letGo(want);
      if (left) this.fillAhead();
    }, 0);
  }

  // Tiles far from the view go back to the pool (the map can be big).
  letGo(want) {
    const keep = new Set(want.map(([i, j]) => this.tileKey(i, j)));
    if (this.tiles.map.size <= keep.size + 24) return;
    const v = this.viewRect();
    const far = Math.max(this.cssW, this.cssH) * 1.5;
    for (const [key, tile] of this.tiles.map) {
      if (keep.has(key)) continue;
      const r = tile.rect;
      if (r[2] < v[0] - far || r[0] > v[2] + far || r[3] < v[1] - far || r[1] > v[3] + far) {
        this.tiles.map.delete(key);
        for (const c of [tile.canvas, tile.top, tile.labels]) {
          if (c && this.pool.length < 128) this.pool.push(c);
        }
      }
    }
  }

  // Where the map's drawing can reach, in map pixels (its hexes and what sticks out of
  // them); no tile is needed past it.
  mapRect() {
    if (!this._bounds || this._bounds.size !== this.size || this._bounds.n !== this.hexes.length
        || this._bounds.pointy !== this.pointy) {
      const r = gridBounds(this.hexes, this.size, this.pointy);
      const m = this.size * Math.max(2.5, this.reach() + 0.5);
      this._bounds = { size: this.size, n: this.hexes.length, pointy: this.pointy,
        rect: [r[0] - m, r[1] - m, r[2] + m, r[3] + m] };
    }
    return this._bounds.rect;
  }

  // Draw every layer, in order, inside `region` (map pixels) of a tile (or any
  // picture of the map: {ctx, rect, dpr}).
  drawRegion(ctx, world, region) {
    this.stats.regions += 1;
    const dpr = world.dpr;
    this.wt = world;
    ctx.setTransform(dpr, 0, 0, dpr, -world.rect[0] * dpr, -world.rect[1] * dpr);
    ctx.save();
    ctx.beginPath();
    ctx.rect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
    ctx.clip();
    ctx.fillStyle = this.colors.bg;
    ctx.fillRect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
    const r = { rect: region, hexes: this.hexesIn(region, this.size * 1.2), world };
    const top = world.topCtx;
    LAYERS.forEach((name, k) => {
      if (top && k === LIT) {   // a tile: the rest goes on its second canvas
        ctx.restore();
        top.setTransform(dpr, 0, 0, dpr, -world.rect[0] * dpr, -world.rect[1] * dpr);
        top.clearRect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
        top.save();
        top.beginPath();
        top.rect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
        top.clip();
        ctx = top;
        return;
      }
      const fn = name === "paint" ? this.drawPaint : name === "borders" ? this.drawBorders
        : name === "shadows" ? this.drawShadows : name === "findDim" ? this.drawFindDim
        : this.layers[name];
      if (fn) fn.call(this, ctx, r);
    });
    ctx.restore();
  }

  // The lit route (13.04): its outline's line in map pixels at `size`, its width there
  // and its color, or null. Shown between the tiles' two canvases.
  setLight(light) {
    this.light = light;
    this.askFrame();
  }

  drawLight(ctx) {
    const L = this.light;
    if (!L || !L.line || L.line.length < 4) return;
    const k = this.size / L.size, dpr = this.dpr;
    ctx.save();
    ctx.setTransform(dpr * k, 0, 0, dpr * k, this.ox * dpr, this.oy * dpr);
    ctx.beginPath();
    ctx.moveTo(L.line[0], L.line[1]);
    for (let i = 2; i < L.line.length; i += 2) ctx.lineTo(L.line[i], L.line[i + 1]);
    ctx.strokeStyle = L.color;
    ctx.lineWidth = (L.w * k + 2 * this.lineWidth()) / k;
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.stroke();
    ctx.restore();
  }

  // The hexes whose centres are in a rectangle grown by `margin`, row by row (as
  // legacy_ui/render.hexes_in): the cost depends on the rectangle, not the map.
  hexesIn(rect, margin = 0) {
    const ext = this.rowExtents();
    const size = this.size, step = 1.5 * size, across = SQRT3 * size;
    const [x0, y0, x1, y1] = [rect[0] - margin, rect[1] - margin, rect[2] + margin, rect[3] + margin];
    const [a, b, lo, hi] = this.pointy ? [y0, y1, x0, x1] : [x0, x1, y0, y1];
    const out = [];
    const kFrom = Math.max(ext.min, Math.ceil(a / step)), kTo = Math.min(ext.max, Math.floor(b / step));
    for (let k = kFrom; k <= kTo; k++) {
      const e = ext.rows.get(k);
      if (!e) continue;
      const first = Math.max(e[0], Math.ceil(lo / across - k / 2));
      const last = Math.min(e[1], Math.floor(hi / across - k / 2));
      for (let v = first; v <= last; v++) {
        const h = this.pointy ? [v, k] : [k, v];
        if (this.index.has(hexKey(h[0], h[1]))) out.push(h);
      }
    }
    return out;
  }

  rowExtents() {
    if (this.extents && this.extents.hexes === this.hexes && this.extents.pointy === this.pointy) {
      return this.extents;
    }
    const rows = new Map();
    let min = Infinity, max = -Infinity;
    for (const [q, r] of this.hexes) {
      const [k, v] = this.pointy ? [r, q] : [q, r];
      const e = rows.get(k);
      if (!e) rows.set(k, [v, v]);
      else {
        if (v < e[0]) e[0] = v;
        if (v > e[1]) e[1] = v;
      }
      if (k < min) min = k;
      if (k > max) max = k;
    }
    this.extents = { hexes: this.hexes, pointy: this.pointy, rows, min, max };
    return this.extents;
  }

  // ------------------------------------------------------------ the paint layer
  // A hex of `radius` at (x, y) of the world being drawn: its shape (one Path2D per
  // radius, moved there). One small shape at a time draws many times faster than one
  // big path of every hex.
  placeHex(ctx, x, y, radius) {
    const w = this.wt, d = w.dpr;
    ctx.setTransform(d, 0, 0, d, (x - w.rect[0]) * d, (y - w.rect[1]) * d);
    return this.hexShape(radius);
  }

  hexShape(radius) {
    const key = `${radius}|${this.pointy}`;
    this._shapes = this._shapes || new Map();
    let p = this._shapes.get(key);
    if (!p) {
      if (this._shapes.size > 32) this._shapes.clear();
      p = new Path2D();
      cornerOffsets(radius, this.pointy).forEach(([cx, cy], i) => (i ? p.lineTo(cx, cy) : p.moveTo(cx, cy)));
      p.closePath();
      this._shapes.set(key, p);
    }
    return p;
  }

  // Back to the world's own transform (map pixels).
  worldTransform(ctx) {
    const w = this.wt, d = w.dpr;
    ctx.setTransform(d, 0, 0, d, -w.rect[0] * d, -w.rect[1] * d);
  }

  hexPath(ctx, x, y, radius) {
    const c = this.corners(radius);
    ctx.moveTo(x + c[0][0], y + c[0][1]);
    for (let i = 1; i < 6; i++) ctx.lineTo(x + c[i][0], y + c[i][1]);
    ctx.closePath();
  }

  corners(radius) {
    const key = `${radius}|${this.pointy}`;
    if (this._cornerKey !== key) {
      this._cornerKey = key;
      this._corners = cornerOffsets(radius, this.pointy);
    }
    return this._corners;
  }

  // The radius hexes are filled at: a hair over their own with hex borders off, so
  // the smoothing between two hexes never lets the background through.
  fillRadius() {
    return this.gaps ? this.size : this.size + 0.6 / this.dpr;
  }

  resolve(f) {
    if (f === "E") return this.colors.empty;
    if (f === "H") return this.colors.bg;
    return f;
  }

  photo(f) {
    return f && f[0] === "@" ? this.fills[f.slice(1)] : null;
  }

  // Hexes, bottom to top: each hex's paint layers (the Level stack, see looks.py),
  // drawn with real transparency; photos in their hexes; a shared hex's pieces; the
  // big hexes around a dive dimmed.
  drawPaint(ctx, r) {
    const size = this.size, pointy = this.pointy, rad = this.fillRadius();
    const solid = new Map();   // color -> [[x, y]]: one opaque fill drawn in one go
    const holes = [];
    const rest = [];
    for (const h of r.hexes) {
      const look = this.look(hexKey(h[0], h[1]));
      const [x, y] = hexToPixel(h[0], h[1], size, pointy);
      const s = look.s;
      if (typeof s === "string" && s[0] !== "@") {
        if (this.transparentHoles && s === "H") {
          holes.push([x, y]);
        } else {
          const c = this.resolve(s);
          let list = solid.get(c);
          if (!list) solid.set(c, list = []);
          list.push([x, y]);
        }
      } else {
        rest.push([h, x, y, look]);
      }
    }
    for (const [color, pts] of solid) {
      ctx.fillStyle = color;
      for (const [x, y] of pts) ctx.fill(this.placeHex(ctx, x, y, rad));
    }
    if (rad !== size) {
      // With hex borders off, filled a hair wider so no hairline shows between them,
      // then again at their own size, so no hex's paint lies over its neighbor's (a
      // line of it would show between a shadow band and the higher hex, 12.06).
      for (const [color, pts] of solid) {
        ctx.fillStyle = color;
        for (const [x, y] of pts) ctx.fill(this.placeHex(ctx, x, y, size));
      }
    }
    if (holes.length) {
      ctx.save();
      ctx.globalCompositeOperation = "destination-out";
      ctx.fillStyle = "#000000";
      for (const [x, y] of holes) ctx.fill(this.placeHex(ctx, x, y, size));
      ctx.restore();
    }
    this.worldTransform(ctx);
    for (const [, x, y, look] of rest) {
      const layers = typeof look.s === "string" ? [[look.s, 1]] : look.s;
      for (const [f, a] of layers) this.fillHex(ctx, x, y, rad, f, a);
    }
    for (const h of r.hexes) {
      const look = this.look(hexKey(h[0], h[1]));
      if (!look.w && !look.d) continue;
      const [x, y] = hexToPixel(h[0], h[1], size, pointy);
      if (look.w) this.drawPieces(ctx, x, y, look.w);
      if (look.d && !(this.transparentHoles && look.s === "H")) {
        ctx.beginPath();
        this.hexPath(ctx, x, y, rad);
        ctx.globalAlpha = AROUND_AMOUNT;
        ctx.fillStyle = this.colors.bg;
        ctx.fill();
        ctx.globalAlpha = 1;
      }
    }
  }

  fillHex(ctx, x, y, rad, f, alpha) {
    ctx.globalAlpha = alpha;
    const p = this.photo(f);
    if (!p) {
      ctx.fillStyle = this.resolve(f);
      ctx.fill(this.placeHex(ctx, x, y, rad));
      this.worldTransform(ctx);
    } else {
      this.drawPhoto(ctx, x, y, rad, p);
    }
    ctx.globalAlpha = 1;
  }

  // A photo in its hex: cropped into it, or tiled across the map (photo_render's
  // transforms). Where the photo doesn't reach, or until it has come, its average color.
  drawPhoto(ctx, x, y, rad, p) {
    ctx.beginPath();
    this.hexPath(ctx, x, y, rad);
    ctx.fillStyle = p.a;
    ctx.fill();
    if (this.size < PHOTO_MIN_SIZE) return;
    const img = this.pictures.get(p.p);
    if (!img) return;
    const size = this.size;
    const sw = img.naturalWidth, sh = img.naturalHeight;
    const t = p.r * Math.PI / 180;
    const fx = p.fh ? -1 : 1, fy = p.fv ? -1 : 1;
    ctx.save();
    ctx.clip();
    if (p.m === "tile") {
      // Anchored to the map, so neighbouring hexes join up.
      const th = Math.max(2, TILE_BASE * p.k * size), tw = Math.max(2, th * sw / sh);
      ctx.translate(p.x * size, p.y * size);
      ctx.rotate(t);
      const pat = ctx.createPattern(this.flipped(img, p.fh, p.fv), "repeat");
      pat.setTransform(new DOMMatrix([tw / sw, 0, 0, th / sh, 0, 0]));
      ctx.fillStyle = pat;
      const big = 4 * size + Math.hypot(x, y);
      ctx.fillRect(-big, -big, 2 * big, 2 * big);
    } else {
      const [bw, bh] = this.pointy ? [SQRT3 * size, 2 * size] : [2 * size, SQRT3 * size];
      const k = Math.max(bw / sw, bh / sh) * p.k;
      ctx.translate(x + p.x * size, y + p.y * size);
      ctx.rotate(t);
      ctx.scale(fx * k, fy * k);
      ctx.drawImage(img, -sw / 2, -sh / 2);
    }
    ctx.restore();
  }

  // A picture mirrored as a tiled photo's tile is (kept once per picture and flips).
  flipped(img, fh, fv) {
    if (!fh && !fv) return img;
    this._flips = this._flips || new Map();
    const key = `${img.src}|${fh}|${fv}`;
    let c = this._flips.get(key);
    if (!c) {
      c = new OffscreenCanvas(img.naturalWidth, img.naturalHeight);
      const g = c.getContext("2d");
      g.translate(fh ? c.width : 0, fv ? c.height : 0);
      g.scale(fh ? -1 : 1, fv ? -1 : 1);
      g.drawImage(img, 0, 0);
      this._flips.set(key, c);
    }
    return c;
  }

  // A shared hex split into pieces, one per big hex (7.21).
  drawPieces(ctx, x, y, pieces) {
    const size = this.size;
    for (const [shape, s] of pieces) {
      const layers = typeof s === "string" ? [[s, 1]] : s;
      for (const [f, a] of layers) {
        ctx.beginPath();
        ctx.moveTo(x + shape[0] * size, y + shape[1] * size);
        for (let i = 2; i < shape.length; i += 2) ctx.lineTo(x + shape[i] * size, y + shape[i + 1] * size);
        ctx.closePath();
        ctx.globalAlpha = a;
        const p = this.photo(f);
        ctx.fillStyle = p ? p.a : this.resolve(f);
        ctx.fill();
        ctx.globalAlpha = 1;
      }
    }
  }

  // Drop shadows (12.06): each hex's bands, black at DARKNESS over whatever shows there
  // (a photo too), one shape per hex so nothing darkens twice.
  drawShadows(ctx, r) {
    const size = this.size, pointy = this.pointy;
    ctx.fillStyle = "#000000";
    ctx.globalAlpha = DARKNESS;
    const w = this.wt, d = w.dpr;
    for (const h of r.hexes) {
      const look = this.look(hexKey(h[0], h[1]));
      if (!look.b) continue;
      const [x, y] = hexToPixel(h[0], h[1], size, pointy);
      ctx.setTransform(size * d, 0, 0, size * d, (x - w.rect[0]) * d, (y - w.rect[1]) * d);
      ctx.beginPath();
      for (const poly of look.b) {
        ctx.moveTo(poly[0], poly[1]);
        for (let i = 2; i < poly.length; i += 2) ctx.lineTo(poly[i], poly[i + 1]);
        ctx.closePath();
      }
      ctx.fill();
    }
    ctx.globalAlpha = 1;
    this.worldTransform(ctx);
  }

  // Hex borders: the lines between hexes, in the map's background (View > Hex
  // Borders, V, kept per mode).
  drawBorders(ctx, r) {
    if (!this.gaps) return;
    const size = this.size, pointy = this.pointy;
    ctx.lineWidth = this.gapWidth();
    ctx.lineJoin = "round";
    ctx.strokeStyle = this.colors.bg;
    const holes = [];
    for (const h of r.hexes) {
      const [x, y] = hexToPixel(h[0], h[1], size, pointy);
      if (this.transparentHoles && this.look(hexKey(h[0], h[1])).s === "H") {
        holes.push([x, y]);
        continue;
      }
      ctx.stroke(this.placeHex(ctx, x, y, size));
    }
    if (holes.length) {
      ctx.save();
      ctx.globalCompositeOperation = "destination-out";
      ctx.fillStyle = "#000000";
      for (const [x, y] of holes) ctx.fill(this.placeHex(ctx, x, y, size));
      ctx.restore();
    }
    this.worldTransform(ctx);
  }

  // ------------------------------------------------------------ Find (14.01)
  // What Find shows on the map (the old screen's find_hexes, dim_others and
  // find_outline): `hexes` ([q, r] on this sheet), `dim` fades every other hex toward
  // the background (drawn into the tiles, so the map is drawn again once, here, and
  // never on hover), `outline` rings each found hex on the marks canvas.
  setFind({ hexes = [], dim = false, outline = false } = {}) {
    const keys = new Set(hexes.map(([q, r]) => hexKey(q, r)));
    const old = this.find;
    const same = keys.size === old.keys.size && [...keys].every((k) => old.keys.has(k));
    this.find = { keys, hexes: hexes.map(([q, r]) => [q, r]), dim: !!dim, outline: !!outline };
    if ((old.dim && old.keys.size) || (this.find.dim && keys.size)) {
      if (!same || old.dim !== this.find.dim) this.invalidateAll();
    }
    this.marksChanged();
  }

  drawFindDim(ctx, r) {
    const f = this.find;
    if (!f.dim || !f.keys.size) return;
    const size = this.size, pointy = this.pointy;
    ctx.save();
    ctx.globalAlpha = DIM_AMOUNT;
    ctx.fillStyle = this.colors.bg;
    // Everything but the hexes found, in one piece: a route along the map's edge fades
    // whole, and no seam shows between two faded hexes (past the hexes it is the
    // background over the background).
    const [x0, y0, x1, y1] = r.rect;
    ctx.beginPath();
    ctx.rect(x0, y0, x1 - x0, y1 - y0);
    for (const h of r.hexes) {
      if (!f.keys.has(hexKey(h[0], h[1]))) continue;
      const [x, y] = hexToPixel(h[0], h[1], size, pointy);
      this.hexPath(ctx, x, y, size);
    }
    ctx.fill("evenodd");
    ctx.restore();
  }

  drawFindOutline(ctx) {
    const f = this.find;
    if (!f.outline || !f.hexes.length) return;
    const lw = this.lineWidth(), pad = this.size * 2;
    for (const h of f.hexes) {
      const [x, y] = this.centerOf(h[0], h[1]);
      if (x < -pad || y < -pad || x > this.cssW + pad || y > this.cssH + pad) continue;
      this.outline(ctx, h, FIND, 0.80, lw);
    }
  }

  // ------------------------------------------------------------ labels
  labelText(q, r) {
    if (this.coordMode === "Cube") return `${q},${r},${-q - r}`;
    if (this.coordMode === "Offset") {
      const [c, row] = axialToOffset(q, r, this.pointy);
      return `${c},${row}`;
    }
    return `${q},${r}`;
  }

  labelPx() {
    const v = this.viewRect();
    let chars = 3;
    for (const [q, r] of this.hexesIn(v)) chars = Math.max(chars, this.labelText(q, r).length);
    return Math.min(LABEL_MAX_PX, 2.4 * this.size / Math.max(3, chars));
  }

  // A tile's labels: a canvas of its own, shown over the marks.
  drawLabelRegion(tile, region) {
    const dpr = tile.dpr;
    if (!tile.labels) {
      tile.labels = this.pool.pop() || new OffscreenCanvas(tile.canvas.width, tile.canvas.height);
      tile.labelsCtx = tile.labels.getContext("2d");
    }
    const ctx = tile.labelsCtx;
    ctx.setTransform(dpr, 0, 0, dpr, -tile.rect[0] * dpr, -tile.rect[1] * dpr);
    ctx.clearRect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
    ctx.save();
    ctx.beginPath();
    ctx.rect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
    ctx.clip();
    ctx.font = `${Math.floor(this.tiles.labelPx)}px ${LABEL_FONT}`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const [q, r] of this.hexesIn(region, this.size)) {
      const look = this.look(hexKey(q, r));
      const [x, y] = hexToPixel(q, r, this.size, this.pointy);
      let color = labelColorFor(look.c || this.colors.empty);
      if (look.d) color = mix(color, this.colors.bg, AROUND_AMOUNT);
      ctx.fillStyle = color;
      ctx.fillText(this.labelText(q, r), x, y);
    }
    ctx.restore();
  }

  // The mode (14.09): its own hex borders (9.16); the labels show in Paint only, as today.
  setMode(mode) {
    if (mode === this.mode) return;
    this.mode = mode;
    this.applySettings(this.settings);
    this.invalidateAll();
  }

  setLabels(on) {
    this.showLabels = on;
    this.invalidateAll();
    for (const fn of this.listeners.view) fn();   // the View section's box (14.04)
  }

  // View > Axial, Cube or Offset Coordinates: how the labels write them.
  setCoordMode(mode) {
    if (mode === this.coordMode) return;
    this.coordMode = mode;
    if (this.showLabels) this.invalidateAll();
    for (const fn of this.listeners.view) fn();
  }

  // ------------------------------------------------------------ showing
  show() {
    const ctx = this.base.getContext("2d");
    const lc = this.labelsCanvas.getContext("2d");
    for (const c of [ctx, lc]) c.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = this.colors.bg;
    ctx.fillRect(0, 0, this.base.width, this.base.height);
    lc.clearRect(0, 0, this.labelsCanvas.width, this.labelsCanvas.height);
    const t = this.tiles;
    if (t && t.size === this.size) {
      this.showTiles(ctx, lc, t, (tile) => tile, true);
    } else {
      // Gliding: the tiles drawn at the zoom the glide left, scaled to the zoom now.
      const old = t && t.size !== this.size ? t : this.oldTiles;
      if (old) this.showTiles(ctx, lc, old, (tile) => tile, false);
    }
    this.drawMarks();
  }

  showTiles(ctx, lc, t, pick, draw) {
    const dpr = this.dpr, k = this.size / t.size;
    // The view in the tiles' map pixels.
    const v = [-this.ox / k, -this.oy / k, (this.cssW - this.ox) / k, (this.cssH - this.oy) / k];
    const smooth = Math.abs(k - 1) > 1e-6;
    ctx.imageSmoothingEnabled = smooth;
    lc.imageSmoothingEnabled = smooth;
    const shown = [];
    for (const [i, j] of this.tilesIn(v)) {
      const tile = draw ? this.tile(i, j) : t.map.get(this.tileKey(i, j));
      if (!tile) continue;
      // Whole device pixels at the zoom drawn, so tiles meet without a seam.
      const x0 = Math.round((tile.rect[0] * k + this.ox) * dpr);
      const y0 = Math.round((tile.rect[1] * k + this.oy) * dpr);
      const x1 = Math.round((tile.rect[2] * k + this.ox) * dpr);
      const y1 = Math.round((tile.rect[3] * k + this.oy) * dpr);
      ctx.drawImage(pick(tile).canvas, x0, y0, x1 - x0, y1 - y0);
      if (tile.labels && t.labelPx >= 8) lc.drawImage(tile.labels, x0, y0, x1 - x0, y1 - y0);
      shown.push([tile, x0, y0, x1 - x0, y1 - y0]);
    }
    // The lit route, then what lies over it: routes and icons (LIT).
    this.drawLight(ctx);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    for (const [tile, x0, y0, w, h] of shown) if (tile.top) ctx.drawImage(tile.top, x0, y0, w, h);
  }

  drawMarks() {
    // The handles' canvas is cleared only while something is (or was) drawn on it: an
    // empty layer the size of the map made again every frame costs the browser as much
    // to put on screen as the marks (14.12).
    const handles = this.handles.length > 0;
    const layers = handles || this.handlesDrawn ? [[this.handlesCanvas, this.handles], [this.marksCanvas, null]]
      : [[this.marksCanvas, null]];
    this.handlesDrawn = handles;
    for (const [c, fns] of layers) {
      const ctx = c.getContext("2d");
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, c.width, c.height);
      ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
      if (fns) for (const fn of fns) fn(ctx);
      else {
        this.drawFindOutline(ctx);   // Find's highlight, under the selection (as today)
        for (const fn of this.marks) fn(ctx);
      }
    }
  }
}

export const DEFAULT_LOOK = { s: "E" };
// The labels' font: near the old screen's (Tk's default family at the label size).
export const LABEL_FONT = `"Segoe UI", system-ui, -apple-system, "Helvetica Neue", "DejaVu Sans", Arial, sans-serif`;

function canvas(cls) {
  const c = document.createElement("canvas");
  c.className = cls;
  return c;
}

function clamp(size) {
  return Math.max(MIN_SIZE, Math.min(MAX_SIZE, size));
}



function intersect(a, b) {
  const r = [Math.max(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.min(a[3], b[3])];
  return r[2] > r[0] && r[3] > r[1] ? r : null;
}



function mix(a, b, t) {
  const pa = [1, 3, 5].map((i) => parseInt(a.slice(i, i + 2), 16));
  const pb = [1, 3, 5].map((i) => parseInt(b.slice(i, i + 2), 16));
  return "#" + pa.map((v, i) => Math.round(v + (pb[i] - v) * t).toString(16).padStart(2, "0")).join("");
}
