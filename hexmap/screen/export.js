// File > Export Image... (15.15, Ctrl+E): ExportDialog (legacy_ui/export_dialog.py),
// rendering off-screen in chunks using MapView's own drawing layers and posting the
// finished PNG or JPEG bytes back to /export with its single-use token.
import { labelColorFor } from "./colors.js";
import { messageBox, tellBox } from "./dialogs.js";
import { hexKey, hexToPixel } from "./hexmath.js";
import { IconLayer } from "./icons.js";
import { ImageLayer } from "./images.js";
import { LABEL_FONT, MapView } from "./map.js";
import { RouteLayer } from "./routes.js";
import { TokenLayer } from "./tokens.js";
import { Description } from "./panels.js";
import { el } from "./windows.js";

const CHUNK = 1024;
const AROUND_AMOUNT = 0.45;
const LABEL_MAX_PX = 15;

function mixRgb(a, b, t) {
  const pa = [parseInt(a.slice(1, 3), 16), parseInt(a.slice(3, 5), 16), parseInt(a.slice(5, 7), 16)];
  const pb = [parseInt(b.slice(1, 3), 16), parseInt(b.slice(3, 5), 16), parseInt(b.slice(5, 7), 16)];
  const hex = (v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0");
  return "#" + [0, 1, 2].map((i) => hex(pa[i] + (pb[i] - pa[i]) * t)).join("");
}

function parseWholeInt(inp, lo, hi) {
  const raw = inp.value.trim();
  if (!/^\d+$/.test(raw)) return null;
  const n = Number(raw);
  if (!Number.isInteger(n) || n < lo || n > hi) return null;
  return n;
}

function waitPictures(pictures, names) {
  if (!names.size) return Promise.resolve();
  for (const name of names) pictures.get(name);
  const done = () => {
    for (const name of names) {
      const it = pictures.items.get(name);
      if (!it || (!it.ready && !it.failed)) return false;
    }
    return true;
  };
  if (done()) return Promise.resolve();
  return new Promise((resolve) => {
    const off = pictures.listen ? pictures.listen(() => {
      if (done()) {
        off();
        resolve();
      }
    }) : () => {};
    // Guard against cached images finishing or failing cleanly on next tick.
    const poll = () => {
      if (done()) {
        off();
        resolve();
      } else {
        setTimeout(poll, 16);
      }
    };
    setTimeout(poll, 16);
  });
}

function collectPictures(scene) {
  const names = new Set();
  for (const f of Object.values(scene.fills || {})) {
    if (f && f.p) names.add(f.p);
  }
  for (const d of Object.values(scene.icons || {})) {
    if (d && d.k === "i" && d.p) names.add(d.p);
  }
  for (const im of scene.images || []) {
    if (im && im.pic) names.add(im.pic);
  }
  return names;
}

function buildExportView(scene, pictures) {
  const ex = Object.create(MapView.prototype);
  ex.pictures = pictures;
  ex.layers = {};
  ex.size = scene.hexSize;
  ex.dpr = 1;
  ex.ox = 0;
  ex.oy = 0;
  ex.pointy = scene.pointy;
  ex.hexes = scene.hexes;
  ex.index = new Map(ex.hexes.map((h) => [hexKey(h[0], h[1]), h]));
  ex.looks = new Map(Object.entries(scene.looks || {}));
  ex.fills = scene.fills || {};
  ex.sheet = scene.sheet;
  ex.mode = "paint";
  ex.gaps = !!scene.gaps;
  ex.showLabels = !!scene.labels;
  ex.coordMode = scene.coordMode || "Axial";
  ex.colors = scene.colors;
  ex.transparentHoles = !!scene.transparent;
  ex.find = { keys: new Set(), hexes: [], dim: false, outline: false };
  ex.stats = { worlds: 0, regions: 0, tiles: 0 };
  ex.invalidateAll = () => {};
  ex.on = () => {};
  ex.waits = [];

  const exIcons = new IconLayer(ex);
  exIcons.workAlpha = typeof scene.workAlpha === "number" ? scene.workAlpha : 1.0;
  exIcons.add(scene.icons || {});
  exIcons.others = scene.others || [];
  ex.reachOf = () => exIcons.reach;

  const exImages = new ImageLayer(ex);
  exImages.load(scene.images || []);

  const exRoutes = new RouteLayer(ex, null);
  exRoutes.ask = () => {};
  exRoutes.data = scene.routes || null;
  exRoutes.others = scene.others || [];

  const exTokens = new TokenLayer(ex, exIcons);
  exTokens.load(scene.tokens || []);
  ex.reachOf = () => Math.max(exIcons.reach, exTokens.reach());

  return ex;
}

function exportLabelPx(ex) {
  let chars = 3;
  for (const [q, r] of ex.hexes) {
    chars = Math.max(chars, ex.labelText(q, r).length);
  }
  return Math.min(LABEL_MAX_PX, (2.4 * ex.size) / Math.max(3, chars));
}

function drawChunkLabels(ctx, ex, region, labelPx) {
  ctx.setTransform(1, 0, 0, 1, -region[0], -region[1]);
  ctx.save();
  ctx.beginPath();
  ctx.rect(region[0], region[1], region[2] - region[0], region[3] - region[1]);
  ctx.clip();
  ctx.font = `${Math.floor(labelPx)}px ${LABEL_FONT}`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (const [q, r] of ex.hexesIn(region, ex.size)) {
    const look = ex.look(hexKey(q, r));
    const [x, y] = hexToPixel(q, r, ex.size, ex.pointy);
    let color = labelColorFor(look.c || ex.colors.empty);
    if (look.d) color = mixRgb(color, ex.colors.bg, AROUND_AMOUNT);
    ctx.fillStyle = color;
    ctx.fillText(ex.labelText(q, r), x, y);
  }
  ctx.restore();
}

export async function renderExportBlob(scene, pictures) {
  const needed = collectPictures(scene);
  await waitPictures(pictures, needed);

  const ex = buildExportView(scene, pictures);
  const w = scene.width, h = scene.height;
  const [[bx0, by0]] = scene.bounds;
  const originX = bx0 * scene.hexSize - scene.pad;
  const originY = by0 * scene.hexSize - scene.pad;

  const out = document.createElement("canvas");
  out.width = w;
  out.height = h;
  const outCtx = out.getContext("2d");
  if (!outCtx) throw new Error("Canvas context could not be created for this image size.");

  const labelPx = scene.labels ? exportLabelPx(ex) : 0;
  const chunk = new OffscreenCanvas(Math.min(CHUNK, w), Math.min(CHUNK, h));
  const chunkCtx = chunk.getContext("2d");

  let step = 0;
  for (let y0 = 0; y0 < h; y0 += CHUNK) {
    const ch = Math.min(CHUNK, h - y0);
    for (let x0 = 0; x0 < w; x0 += CHUNK) {
      const cw = Math.min(CHUNK, w - x0);
      if (chunk.width !== cw || chunk.height !== ch) {
        chunk.width = cw;
        chunk.height = ch;
      }
      chunkCtx.setTransform(1, 0, 0, 1, 0, 0);
      chunkCtx.clearRect(0, 0, cw, ch);
      const region = [originX + x0, originY + y0, originX + x0 + cw, originY + y0 + ch];
      ex.drawRegion(chunkCtx, { ctx: chunkCtx, rect: region, dpr: 1 }, region);
      if (scene.labels && labelPx >= 8) {
        drawChunkLabels(chunkCtx, ex, region, labelPx);
      }
      outCtx.drawImage(chunk, 0, 0, cw, ch, x0, y0, cw, ch);
      step += 1;
      if (step % 4 === 0 && (w > CHUNK || h > CHUNK)) {
        await new Promise((r) => setTimeout(r, 0));
      }
    }
  }

  const mime = scene.format === "jpeg" ? "image/jpeg" : "image/png";
  const quality = scene.format === "jpeg" ? Math.max(0.01, Math.min(0.95, scene.quality / 100)) : undefined;
  const blob = await new Promise((resolve) => out.toBlob(resolve, mime, quality));
  if (!blob) throw new Error("Could not encode exported image.");
  return blob;
}

function radioButton(frame, text, value, current, onChange) {
  const b = frame.radio(text, () => onChange(value));
  b.set(current === value);
  frame.tips.add(b.el, `Choose \u201c${text}\u201d`);
  return b;
}

export async function openExportDialog(ctx) {
  const frame = ctx.frame, map = ctx.map;
  const size = Math.max(1e-6, map.size || 24);
  const vr = map.viewRect();
  const clip = [vr[0] / size, vr[1] / size, vr[2] / size, vr[3] / size];

  const r = await ctx.ask("export.open", { clip });
  if (!r || !r.ok) {
    if (r && r.error) ctx.note(r.error);
    return null;
  }
  const init = r.value;
  const state = Object.assign({}, init.choices);
  let shading = !!init.shading;
  let otherRoutes = !!(init.others && init.others[0]);
  let otherPortals = !!(init.others && init.others[1]);
  const result = await messageBox(init.title || "Export image", "", [
    { label: "Cancel", value: null, cancel: true, tip: "Close without changing anything" },
    { label: "Export...", value: true, main: true, tip: "Write it to a file" },
  ], {
    cls: "hx-export-window",
    body: () => {
      const wrap = el("div", "hx-export-body");
      const desc = new Description(frame, "export.what");
      desc.set([init.what, ""]);
      wrap.appendChild(desc.el);

      const g = el("div", "hx-export-grid");
      wrap.appendChild(g);

      const addRow = (labelText) => {
        g.appendChild(el("div", "hx-export-lbl", labelText));
        const val = el("div", "hx-export-val");
        g.appendChild(val);
        return val;
      };

      // Format + Quality
      const fmtVal = addRow("Format");
      const fmtRadios = {};
      for (const [val, text] of [["png", "PNG"], ["jpeg", "JPEG"]]) {
        const rb = radioButton(frame, text, val, state.format, (v) => {
          state.format = v;
          sync();
        });
        fmtRadios[val] = rb;
        fmtVal.appendChild(rb.el);
      }
      const qualLbl = el("span", "hx-export-qual-lbl", "Quality");
      const qualSpin = el("input", "hx-entry hx-ed-spin hx-export-qual");
      qualSpin.type = "number";
      qualSpin.min = "1";
      qualSpin.max = "95";
      qualSpin.value = String(state.quality);
      frame.tips.add(qualSpin, "Quality: type a number, or click the arrows");
      fmtVal.append(qualLbl, qualSpin);

      // Area
      const areaVal = addRow("Area");
      const areaRadios = {};
      for (const [val, text] of [["whole", "The whole map"], ["visible", "The visible area"]]) {
        const rb = radioButton(frame, text, val, state.area, (v) => {
          state.area = v;
          sync();
        });
        areaRadios[val] = rb;
        areaVal.appendChild(rb.el);
      }

      // Levels
      const lvlVal = addRow("Levels");
      const lvlRadios = {};
      for (const [val, text] of [["shown", "As shown"], ["this", "This Level only"]]) {
        const rb = radioButton(frame, text, val, state.levels, (v) => {
          state.levels = v;
          sync();
        });
        lvlRadios[val] = rb;
        lvlVal.appendChild(rb.el);
      }

      // Show checkboxes
      const showVal = addRow("Show");
      showVal.classList.add("hx-export-checks");
      const addCheck = (text, initial, onToggle) => {
        let on = !!initial;
        const cb = frame.checkbox(text, () => {
          if (cb.el.disabled) return;
          on = !on;
          cb.set(on);
          onToggle(on);
        });
        cb.set(on);
        frame.tips.add(cb.el, `\u201c${text}\u201d: tick to turn it on, untick to turn it off`);
        showVal.appendChild(cb.el);
        return cb;
      };
      addCheck("Hex borders", state.gaps, (on) => { state.gaps = on; });
      addCheck("Coordinate labels", state.labels, (on) => { state.labels = on; });
      addCheck("Icons", state.icons, (on) => { state.icons = on; });
      addCheck("Portal markers", state.markers, (on) => { state.markers = on; });
      addCheck("Tokens", state.tokens, (on) => { state.tokens = on; });
      addCheck("Elevation shading", shading, (on) => { shading = on; });
      const otherBoxes = [
        addCheck("Routes from other Levels", otherRoutes, (on) => { otherRoutes = on; }),
        addCheck("Portals from other Levels", otherPortals, (on) => { otherPortals = on; }),
      ];

      // Image size
      const sizeVal = addRow("Image size");
      sizeVal.classList.add("hx-export-sizes");
      const sizeRadios = {};
      const makeSizeLine = (key, text, val, lo, hi, step, setVal) => {
        const line = el("div", "hx-export-size-line");
        const rb = radioButton(frame, text, key, state.size_by, (v) => {
          state.size_by = v;
          sync();
        });
        sizeRadios[key] = rb;
        const inp = el("input", "hx-entry hx-ed-spin hx-export-spin");
        inp.type = "number";
        inp.min = String(lo);
        inp.max = String(hi);
        inp.step = String(step);
        inp.value = String(val);
        inp.dataset.sizeKey = key;
        frame.tips.add(inp, "px: type a number, or click the arrows");
        inp.addEventListener("input", () => {
          const parsed = parseWholeInt(inp, lo, hi);
          if (parsed !== null) setVal(parsed);
          sync();
        });
        inp.addEventListener("change", () => sync());
        line.append(rb.el, inp, el("span", "", "px"));
        sizeVal.appendChild(line);
        return inp;
      };
      const hexSpin = makeSizeLine("hex", "Hex size", state.hex_px, 4, 400, 1, (v) => { state.hex_px = v; });
      const widthSpin = makeSizeLine("width", "Image width", state.width_px, 64, 20000, 100, (v) => { state.width_px = v; });

      const sizeLine = el("div", "hx-export-status");
      wrap.appendChild(sizeLine);

      const exportButton = () => {
        const dlg = wrap.closest(".hx-dialog");
        return dlg ? dlg.querySelector(".hx-dialog-buttons .hx-main") : null;
      };

      const computeDims = (hx, wp) => {
        const area = init.areas[state.area];
        const [bx0, by0, bx1, by1] = area.bounds;
        const pad = area.pad;
        const minHex = init.minHex || 4;
        const hexPx = state.size_by === "width"
          ? Math.max(minHex, (wp - 2 * pad) / Math.max(1e-6, bx1 - bx0))
          : Math.max(minHex, hx);
        const w = Math.floor((bx1 - bx0) * hexPx + 2 * pad);
        const height = Math.floor((by1 - by0) * hexPx + 2 * pad);
        return [w, height];
      };

      const sync = () => {
        for (const [k, rb] of Object.entries(fmtRadios)) rb.set(state.format === k);
        for (const [k, rb] of Object.entries(areaRadios)) rb.set(state.area === k);
        for (const [k, rb] of Object.entries(lvlRadios)) rb.set(state.levels === k);
        for (const [k, rb] of Object.entries(sizeRadios)) rb.set(state.size_by === k);
        qualSpin.disabled = state.format !== "jpeg";
        for (const b of otherBoxes) b.el.disabled = state.levels !== "shown";

        const q = parseWholeInt(qualSpin, 1, 95);
        const hx = parseWholeInt(hexSpin, 4, 400);
        const wp = parseWholeInt(widthSpin, 64, 20000);
        const btn = exportButton();

        if (q === null || hx === null || wp === null) {
          sizeLine.textContent = "Type whole numbers: quality 1 to 95, hex size 4 to 400, width 64 to 20,000.";
          sizeLine.className = "hx-export-status hx-warn";
          if (btn) btn.disabled = true;
          return false;
        }
        state.quality = q;
        state.hex_px = hx;
        state.width_px = wp;

        const [w, height] = computeDims(hx, wp);
        const limit = init.maxImage || 10000000;
        if (w * height > limit) {
          sizeLine.textContent = `That is ${w.toLocaleString("en-US")} \u00d7 ${height.toLocaleString("en-US")} pixels, more than the ${Math.floor(limit / 1000000)} million pixels an image can have. Make the hexes or the width smaller.`;
          sizeLine.className = "hx-export-status hx-warn";
          if (btn) btn.disabled = true;
          return false;
        }
        sizeLine.textContent = `The image will be ${w.toLocaleString("en-US")} \u00d7 ${height.toLocaleString("en-US")} pixels.`;
        sizeLine.className = "hx-export-status";
        if (btn) btn.disabled = false;
        return true;
      };

      wrap._sync = sync;
      wrap._button = exportButton;
      qualSpin.addEventListener("input", sync);
      qualSpin.addEventListener("change", sync);
      requestAnimationFrame(sync);
      return { el: wrap, value: () => true };
    },
    before: async () => {
      const wrap = document.querySelector(".hx-export-window .hx-export-body");
      if (!wrap || !wrap._sync()) return false;
      const btn = wrap._button();
      if (btn) btn.disabled = true;
      let token = null;
      try {
        const res = await ctx.ask("export.start", {
          choices: state,
          clip,
          shading,
          other_routes: otherRoutes,
          other_portals: otherPortals,
        });
        if (!res || !res.ok) {
          await tellBox("Export failed", (res && res.error) || "Could not export image.");
          return false;
        }
        const val = res.value;
        if (!val) return false;   // User cancelled the system Save window.
        token = val.token;
        const blob = await renderExportBlob(val.scene, map.pictures);
        const resp = await fetch(`export?token=${encodeURIComponent(token)}`, {
          method: "POST",
          body: blob,
          headers: { "Content-Type": blob.type || "application/octet-stream" },
        });
        if (!resp.ok) {
          throw new Error(`Could not write image (${resp.status}).`);
        }
        token = null;
        return true;
      } catch (err) {
        if (token) ctx.ask("export.cancel", { token }).catch(() => {});
        await tellBox("Export failed", err.message || String(err));
        return false;
      } finally {
        if (wrap.isConnected) wrap._sync();
      }
    },
  });
  return result;
}
