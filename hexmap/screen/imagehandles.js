// Image layers' handles and crop mode, with File > Import Image... (Stage 14b).
// Mirrors hexmap/legacy_ui/image_handles.py, image_tiles.py (preview, crop_preview),
// layers_panel.py (_build_place_box, show_place), and app.py (import_image).

import { Description } from "./panels.js";
import { follow } from "./floating.js";
import { tellBox } from "./dialogs.js";
import { isTyping } from "./guard.js";

export const BUILT = true;

const GRAB = 9;        // CSS px around a handle or knob
const HANDLE = 5;      // corner square half-side in CSS px
const KNOB_OUT = 26;   // knob distance past top edge center in CSS px
const KNOB_R = 6;      // knob circle radius in CSS px
const BAR = 12;        // crop bar arm length in CSS px
const BAR_WIDTH = 4;   // crop bar stroke width (light rim is 2 px wider)
// The crop bars are black, as today's (legacy_ui/image_handles.py), with a rim from the
// theme, so they show on any picture: the one fixed color in this piece.
const BAR_COLOR = "#000000";
const CUT_AWAY = 0.35;
const MIN_SIZE = 0.05;
const MAX_SIZE = 100000.0;
const MIN_LEFT = 0.01;
const SNAP = 15.0;
const SIDES = [[-1, -1], [1, -1], [1, 1], [-1, 1]];

const PLACE_FIELDS = [
  ["X", "x", 0.5, "The image's center, across (in hexes)"],
  ["Y", "y", 0.5, "The image's center, down (in hexes)"],
  ["Width", "width", 0.5, "The image's width (in hexes)"],
  ["Height", "height", 0.5, "The image's height (in hexes)"],
  ["Rotation", "rotation", 1.0, "The image's turn, in degrees clockwise"],
];

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function segmentDistance(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const len = dx * dx + dy * dy;
  const t = len ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len)) : 0;
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}

function toward(p, q, length) {
  const d = Math.hypot(q[0] - p[0], q[1] - p[1]);
  if (!d) return p;
  const k = Math.min(1, length / d);
  return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k];
}

function placeCorners(place) {
  const [x, y, w, h, rot] = place;
  const a = rot * Math.PI / 180;
  const ca = Math.cos(a), sa = Math.sin(a);
  const hw = w / 2, hh = h / 2;
  return [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]].map(([dx, dy]) => [
    x + dx * ca - dy * sa,
    y + dx * sa + dy * ca,
  ]);
}

function fullPlaceOf(place, crop) {
  const [x, y, w, h, rot] = place;
  const [left, top, right, bottom] = crop;
  const fw = w / (1 - left - right);
  const fh = h / (1 - top - bottom);
  const du = ((left - right) / 2) * fw;
  const dv = ((top - bottom) / 2) * fh;
  const a = rot * Math.PI / 180;
  const ca = Math.cos(a), sa = Math.sin(a);
  return [x - (du * ca - dv * sa), y - (du * sa + dv * ca), fw, fh, rot];
}

function placeFromFull(full, crop) {
  const [fx, fy, fw, fh, rot] = full;
  const [left, top, right, bottom] = crop;
  const du = ((left - right) / 2) * fw;
  const dv = ((top - bottom) / 2) * fh;
  const a = rot * Math.PI / 180;
  const ca = Math.cos(a), sa = Math.sin(a);
  return [
    fx + (du * ca - dv * sa),
    fy + (du * sa + dv * ca),
    Math.min(MAX_SIZE, Math.max(MIN_SIZE, fw * (1 - left - right))),
    Math.min(MAX_SIZE, Math.max(MIN_SIZE, fh * (1 - top - bottom))),
    rot,
  ];
}

// Where a drag puts an image, as the engine works it out (images.drag_place), for each
// step of the pointer: the engine has the say once it is let go. The tests hold the two
// to the same answers.
export function dragPlace(kind, start, corner, p0, p, shift) {
  const [x, y, w, h, rot] = start;
  if (kind === "move") {
    return [x + p[0] - p0[0], y + p[1] - p0[1], w, h, rot];
  }
  if (kind === "rotate") {
    let ang = Math.atan2(p[1] - y, p[0] - x) * 180 / Math.PI + 90;
    if (shift) ang = Math.round(ang / SNAP) * SNAP;
    return [x, y, w, h, ((ang % 360) + 360) % 360];
  }
  const a = rot * Math.PI / 180;
  const u = [Math.cos(a), Math.sin(a)], v = [-Math.sin(a), Math.cos(a)];
  const [sx, sy] = SIDES[corner];
  const fx = x - sx * w / 2 * u[0] - sy * h / 2 * v[0];
  const fy = y - sx * w / 2 * u[1] - sy * h / 2 * v[1];
  const dx = p[0] - fx, dy = p[1] - fy;
  let nw = Math.max(MIN_SIZE, (dx * u[0] + dy * u[1]) * sx);
  let nh = Math.max(MIN_SIZE, (dx * v[0] + dy * v[1]) * sy);
  if (shift) {
    const s = Math.max(nw / w, nh / h);
    nw = Math.max(MIN_SIZE, w * s);
    nh = Math.max(MIN_SIZE, h * s);
  }
  const cx = fx + sx * nw / 2 * u[0] + sy * nh / 2 * v[0];
  const cy = fy + sx * nw / 2 * u[1] + sy * nh / 2 * v[1];
  return [cx, cy, nw, nh, rot];
}

// The crop a crop-mode drag gives (legacy_ui/image_handles.crop_drag), shares of the
// picture cut from each side; the engine keeps it once crop mode ends.
export function cropDrag(kind, index, start, p0, p) {
  let [left, top, right, bottom] = start;
  const [u, v] = p;
  if (kind === "slide") {
    const du = u - p0[0], dv = v - p0[1];
    const newLeft = Math.max(0, Math.min(left + right, left + du));
    const newTop = Math.max(0, Math.min(top + bottom, top + dv));
    return [newLeft, newTop, left + right - newLeft, top + bottom - newTop];
  }
  const table = kind === "corner"
    ? [["left", "top"], ["right", "top"], ["right", "bottom"], ["left", "bottom"]]
    : [["top"], ["right"], ["bottom"], ["left"]];
  for (const side of table[index]) {
    if (side === "left") left = Math.max(0, Math.min(1 - right - MIN_LEFT, u));
    else if (side === "right") right = Math.max(0, Math.min(1 - left - MIN_LEFT, 1 - u));
    else if (side === "top") top = Math.max(0, Math.min(1 - bottom - MIN_LEFT, v));
    else bottom = Math.max(0, Math.min(1 - top - MIN_LEFT, 1 - v));
  }
  return [left, top, right, bottom];
}

function formatPlace(key, val) {
  const s = key === "rotation"
    ? Number(val).toFixed(1).replace(/\.?0+$/, "")
    : Number(val).toFixed(2).replace(/\.?0+$/, "");
  return (s === "-0" || s === "") ? "0" : s;
}

function resizeCursorForAngle(deg) {
  const a = ((deg % 180) + 180) % 180;
  if (a < 22.5 || a >= 157.5) return "ew-resize";
  if (a < 67.5) return "nwse-resize";
  if (a < 112.5) return "ns-resize";
  return "nesw-resize";
}

export function start(ctx) {
  const map = ctx.map;
  const images = ctx.images;
  const imagesById = new Map();

  let currentMode = ctx.mode ? ctx.mode() : "paint";
  let drag = null;     // active place or crop drag
  let crop = null;     // { id, start, crop }
  let pendingCommit = null;   // { id, place, crop } while awaiting server reply
  let suppressPickNote = false;
  let lastPickedId = null;

  // ------------------------------------------------------------ controls UI (ctx.box)
  const box = ctx.box;
  box.classList.add("hx-hidden");
  const controls = el("div", "hx-image-controls");
  const inputs = {};
  const labels = {};
  const shownText = {};

  for (const [labelText, key, step, tip] of PLACE_FIELDS) {
    const pair = el("div", "hx-image-pair");
    const lab = el("label", "hx-image-label", labelText);
    const input = el("input", "hx-entry hx-number hx-image-num");
    input.type = "number";
    input.step = String(step);
    if (key === "rotation") {
      input.min = "-1";
      input.max = "360";
    } else {
      input.min = (key === "width" || key === "height") ? String(MIN_SIZE) : "-1000000";
      input.max = "1000000";
    }
    ctx.tips.add(input, tip);
    input.addEventListener("input", () => {
      if (key === "rotation") {
        if (shownText.rotation === "359" && input.value === "360") input.value = "0";
        else if (shownText.rotation === "0" && input.value === "-1") input.value = "359";
      }
    });
    input.addEventListener("change", () => commitField(key));
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        commitField(key);
      } else if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        showPlace();
        input.blur();
      } else if (key === "rotation" && e.key === "ArrowUp" && Number(input.value) >= 359) {
        e.preventDefault();
        input.value = "0";
        commitField("rotation");
      } else if (key === "rotation" && e.key === "ArrowDown" && Number(input.value) <= 0) {
        e.preventDefault();
        input.value = "359";
        commitField("rotation");
      }
    });
    pair.append(lab, input);
    controls.appendChild(pair);
    inputs[key] = input;
    labels[key] = lab;
  }

  const lock = ctx.frame.checkbox("Lock", () => lockChanged());
  ctx.tips.add(lock.el, "Lock the image so the tools work over it");
  controls.appendChild(lock.el);

  const cropBtn = el("button", "hx-button hx-small", "Crop");
  cropBtn.type = "button";
  cropBtn.addEventListener("click", () => {
    if (crop) finishCrop(true);
    else if (!startCrop()) showPlace();
  });
  ctx.tips.add(cropBtn, () => {
    const im = currentImage();
    if (im && im.locked) return "A locked image can't be cropped: untick Lock first.";
    return "Crop the picture on the map: drag the black bars, or the frame inside it. "
      + "Enter, Crop again or a click outside the picture keeps the crop; Esc goes back. "
      + "A double-click on the picture does it too.";
  });
  controls.appendChild(cropBtn);

  const resetBtn = el("button", "hx-button hx-small", "Reset crop");
  resetBtn.type = "button";
  resetBtn.addEventListener("click", () => resetCropClicked());
  ctx.tips.add(resetBtn, () => {
    const im = currentImage();
    if (im && im.locked) return "A locked image can't be cropped: untick Lock first.";
    return im && im.cropped ? "Show the whole picture again" : "It isn't cropped";
  });
  controls.appendChild(resetBtn);

  const desc = new Description(ctx.frame, "layers.place");
  desc.set([
    "Center and size in base Scale hexes, rotation in degrees.",
    "On the map: drag the picture to move it, a corner to resize it (Shift keeps its shape), "
      + "the round knob to turn it (Shift: 15\u00b0 steps); double-click it to crop it.",
  ]);

  box.replaceChildren(controls, desc.el);

  // ------------------------------------------------------------ image state helpers
  function seedFromEntries() {
    for (const e of images.entries) {
      const prev = imagesById.get(e.id);
      imagesById.set(e.id, Object.assign({
        name: "", locked: false, cropped: e.crop.some((v) => v > 0),
        onScale: true, homeScale: "", shown: true,
      }, prev || {}, e));
    }
  }

  function applyStateList(list) {
    imagesById.clear();
    for (const im of list) imagesById.set(im.id, im);
    if (!drag && !crop && !pendingCommit && images.hiddenId) images.hiddenId = null;
    if (crop && !imagesById.has(crop.id)) finishCrop(false);
    showPlace();
    redraw();
  }

  let stateSeq = 0;
  function refreshState() {
    const seq = ++stateSeq;
    return ctx.link.request("image.state", {}).then((r) => {
      if (seq !== stateSeq || !r || !r.ok || !r.value) return;
      applyStateList(r.value.images || []);
    }).catch(() => {});
  }

  function currentImage() {
    const id = ctx.picked();
    return id ? (imagesById.get(id) || null) : null;
  }

  function activeImage() {
    if (currentMode !== "paint") return null;
    const im = currentImage();
    if (!im || !im.onScale) return null;
    return im;
  }

  function imPlace(im) {
    return [im.x, im.y, im.w, im.h, im.rot];
  }

  function toCanvas(im, hx, hy) {
    const f = im.f * map.size;
    return [hx * f + map.ox, hy * f + map.oy];
  }

  function toHex(im, x, y) {
    const f = im.f * map.size;
    return f ? [(x - map.ox) / f, (y - map.oy) / f] : [0, 0];
  }

  function toPicture(im, x, y) {
    const [fx, fy, fw, fh, rot] = fullPlaceOf(imPlace(im), im.crop);
    const [hx, hy] = toHex(im, x, y);
    const a = rot * Math.PI / 180;
    const dx = hx - fx, dy = hy - fy;
    const du = dx * Math.cos(a) + dy * Math.sin(a);
    const dv = -dx * Math.sin(a) + dy * Math.cos(a);
    return [du / fw + 0.5, dv / fh + 0.5];
  }

  function knobPoints(pts) {
    const tx = (pts[0][0] + pts[1][0]) / 2, ty = (pts[0][1] + pts[1][1]) / 2;
    const cx = (pts[0][0] + pts[1][0] + pts[2][0] + pts[3][0]) / 4;
    const cy = (pts[0][1] + pts[1][1] + pts[2][1] + pts[3][1]) / 4;
    const d = Math.hypot(tx - cx, ty - cy) || 1;
    return [[tx, ty], [tx + (tx - cx) / d * KNOB_OUT, ty + (ty - cy) / d * KNOB_OUT]];
  }

  // Redraw only the tiles overlapping the image's bounding box so dragging never redraws
  // the whole map.
  function invalidateImageBox(im, whole = false) {
    if (!map.tiles) {
      map.invalidateAll();
      return;
    }
    const p = whole ? fullPlaceOf(imPlace(im), im.crop) : imPlace(im);
    const f = im.f * map.size;
    const corners = placeCorners(p).map(([hx, hy]) => [hx * f, hy * f]);
    const xs = corners.map((c) => c[0]), ys = corners.map((c) => c[1]);
    const pad = 4;
    map.dirtyRects.push([
      Math.min(...xs) - pad, Math.min(...ys) - pad,
      Math.max(...xs) + pad, Math.max(...ys) + pad,
    ]);
    map.askFrame();
  }

  // ------------------------------------------------------------ controls updates
  function showPlace(place = null) {
    const im = currentImage();
    if (!im) {
      box.classList.add("hx-hidden");
      return;
    }
    box.classList.remove("hx-hidden");
    const values = place || imPlace(im);
    const cropping = crop !== null;
    const disabled = im.locked || cropping;
    PLACE_FIELDS.forEach(([, key], i) => {
      const text = formatPlace(key, values[i]);
      shownText[key] = text;
      if (document.activeElement !== inputs[key] || place !== null) {
        inputs[key].value = text;
      }
      inputs[key].disabled = disabled;
      labels[key].classList.toggle("hx-muted", disabled);
    });
    lock.set(im.locked);
    cropBtn.disabled = im.locked;
    cropBtn.classList.toggle("hx-pressed", cropping);
    cropBtn.setAttribute("aria-pressed", cropping ? "true" : "false");
    resetBtn.disabled = im.locked || !(im.cropped || cropping);
  }

  async function commitField(key) {
    const im = currentImage();
    if (!im) return;
    const raw = inputs[key].value.trim();
    if (raw === shownText[key]) return;
    let value = Number(raw);
    if (!raw || !Number.isFinite(value)) {
      showPlace();
      return;
    }
    if (key === "rotation") value = ((value % 360) + 360) % 360;
    const r = await ctx.ask("image.place", { id: im.id, key, value });
    if (r && r.ok && r.value && r.value.image) imagesById.set(im.id, r.value.image);
    showPlace();
  }

  async function lockChanged() {
    const im = currentImage();
    if (!im) return;
    const next = !im.locked;
    const r = await ctx.ask("image.lock", { id: im.id, locked: next });
    if (r && r.ok && r.value && r.value.image) {
      imagesById.set(im.id, r.value.image);
      if (next && crop && crop.id === im.id) finishCrop(false);
    }
    showPlace();
    redraw();
  }

  async function resetCropClicked() {
    const im = currentImage();
    if (!im || im.locked) return;
    finishCrop(false);
    const r = await ctx.ask("image.crop", { id: im.id, reset: true });
    if (r && r.ok && r.value && r.value.image) imagesById.set(im.id, r.value.image);
    showPlace();
    redraw();
  }

  // ------------------------------------------------------------ crop mode
  function startCrop() {
    const im = activeImage();
    if (!im || im.locked || crop !== null) return false;
    crop = { id: im.id, start: [...im.crop], crop: [...im.crop] };
    images.hiddenId = im.id;
    invalidateImageBox(im, true);
    redraw();
    showPlace();
    return true;
  }

  function cropChanged(a, b) {
    return a.some((v, i) => Math.abs(v - b[i]) > 1e-7);
  }

  function finishCrop(keep = true) {
    const cr = crop;
    if (!cr) return false;
    crop = null;
    if (drag && drag.mode === "crop") drag = null;
    map.el.style.cursor = "";
    const im = imagesById.get(cr.id);
    if (keep && im && cropChanged(cr.crop, cr.start)) {
      pendingCommit = { id: cr.id, place: placeFromFull(fullPlaceOf(imPlace(im), im.crop), cr.crop) };
      ctx.ask("image.crop", { id: cr.id, crop: cr.crop }).then((r) => {
        if (r && r.ok && r.value && r.value.image) imagesById.set(cr.id, r.value.image);
        if (pendingCommit && pendingCommit.id === cr.id) pendingCommit = null;
        if (!drag && !crop) {
          images.hiddenId = null;
          if (!r || !r.ok) invalidateImageBox(im, true);
        }
        redraw();
        showPlace();
      }).catch(() => {});
    } else {
      images.hiddenId = null;
      if (im) invalidateImageBox(im, true);
    }
    redraw();
    showPlace();
    return true;
  }

  function cropHit(x, y) {
    const im = imagesById.get(crop.id);
    if (!im) return { kind: "out", index: null };
    const full = fullPlaceOf(imPlace(im), im.crop);
    const pts = placeCorners(placeFromFull(full, crop.crop)).map(([hx, hy]) => toCanvas(im, hx, hy));
    for (let i = 0; i < 4; i++) {
      if (Math.hypot(x - pts[i][0], y - pts[i][1]) <= GRAB) return { kind: "corner", index: i };
    }
    for (let i = 0; i < 4; i++) {
      if (segmentDistance([x, y], pts[i], pts[(i + 1) % 4]) <= GRAB / 2) {
        return { kind: "side", index: i };
      }
    }
    const [u, v] = toPicture(im, x, y);
    const [left, top, right, bottom] = crop.crop;
    if (left <= u && u <= 1 - right && top <= v && v <= 1 - bottom) {
      return { kind: "slide", index: null };
    }
    if (0 <= u && u <= 1 && 0 <= v && v <= 1) return { kind: "picture", index: null };
    return { kind: "out", index: null };
  }

  // ------------------------------------------------------------ handles hit & cursor
  function insidePlace(im, place, x, y) {
    const [hx, hy] = toHex(im, x, y);
    const [cx, cy, w, h, rot] = place;
    const a = rot * Math.PI / 180;
    const dx = hx - cx, dy = hy - cy;
    const du = dx * Math.cos(a) + dy * Math.sin(a);
    const dv = -dx * Math.sin(a) + dy * Math.cos(a);
    return Math.abs(du) <= w / 2 && Math.abs(dv) <= h / 2;
  }

  function hitHandles(x, y) {
    const im = activeImage();
    if (!im || im.locked) return null;
    const p = imPlace(im);
    const pts = placeCorners(p).map(([hx, hy]) => toCanvas(im, hx, hy));
    const [, knob] = knobPoints(pts);
    if (Math.hypot(x - knob[0], y - knob[1]) <= GRAB) return { kind: "rotate", corner: null };
    for (let i = 0; i < 4; i++) {
      if (Math.hypot(x - pts[i][0], y - pts[i][1]) <= GRAB) return { kind: "resize", corner: i };
    }
    if (insidePlace(im, p, x, y)) return { kind: "move", corner: null };
    return null;
  }

  function cursorFor(x, y) {
    if (crop) {
      const im = imagesById.get(crop.id);
      if (!im) return "";
      const h = cropHit(x, y);
      if (h.kind === "slide") return "move";
      if (h.kind === "corner") return resizeCursorForAngle(im.rot + [45, 135, 45, 135][h.index]);
      if (h.kind === "side") return resizeCursorForAngle(im.rot + [90, 0, 90, 0][h.index]);
      return "";
    }
    const h = hitHandles(x, y);
    if (!h) return "";
    if (h.kind === "move") return "move";
    if (h.kind === "rotate") return "grab";
    const im = activeImage();
    return resizeCursorForAngle((im ? im.rot : 0) + [45, 135, 45, 135][h.corner]);
  }

  map.el.addEventListener("pointermove", (e) => {
    if (map.frozen || drag) return;
    const r = map.el.getBoundingClientRect();
    const c = cursorFor(e.clientX - r.left, e.clientY - r.top);
    if (map.el.style.cursor !== c) map.el.style.cursor = c;
  });

  map.el.addEventListener("pointerleave", () => {
    if (!map.frozen && !drag && map.el.style.cursor) map.el.style.cursor = "";
  });

  // A double-click on the map, with any tool: on the picked image's picture it starts crop
  // mode, and never opens the hex's window. True if it was the image's.
  function double(x, y) {
    if (crop) return true;   // its two presses did what they do in crop mode
    const im = activeImage();
    if (!im || !insidePlace(im, imPlace(im), x, y)) return false;
    if (im.locked) ctx.note("This image is locked: untick Lock in Layers to crop it.");
    else startCrop();
    return true;
  }

  // ------------------------------------------------------------ drawing (handlesCanvas)
  function draw(ctx2d) {
    const im = activeImage();
    if (crop) {
      if (!im || im.id !== crop.id || im.locked) {
        finishCrop(false);
        return;
      }
      drawCrop(ctx2d, im);
      return;
    }
    if (!im) return;
    const activeDrag = drag && drag.mode === "place" && drag.id === im.id ? drag : null;
    const pending = !activeDrag && pendingCommit && pendingCommit.id === im.id ? pendingCommit : null;
    const place = activeDrag ? activeDrag.place : (pending ? pending.place : imPlace(im));
    if ((activeDrag && activeDrag.started) || pending) {
      if (im.shown && im.op > 0) images.drawPreview(ctx2d, im, place);
    }
    const pts = placeCorners(place).map(([hx, hy]) => toCanvas(im, hx, hy));
    const accent = cssVar("--hx-accent");
    const onAccent = cssVar("--hx-on-accent");
    const muted = cssVar("--hx-muted");
    ctx2d.save();
    ctx2d.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx2d.lineTo(x, y) : ctx2d.moveTo(x, y)));
    ctx2d.closePath();
    ctx2d.strokeStyle = im.locked ? muted : accent;
    ctx2d.lineWidth = 2;
    ctx2d.lineJoin = "miter";
    ctx2d.stroke();
    if (im.locked) {
      ctx2d.fillStyle = muted;
      ctx2d.font = `12px ${getComputedStyle(document.body).fontFamily}`;
      ctx2d.textAlign = "left";
      ctx2d.textBaseline = "bottom";
      ctx2d.fillText("Locked", pts[0][0], pts[0][1] - 4);
    } else {
      ctx2d.fillStyle = accent;
      ctx2d.strokeStyle = onAccent;
      ctx2d.lineWidth = 1;
      for (const [x, y] of pts) {
        ctx2d.fillRect(x - HANDLE, y - HANDLE, HANDLE * 2, HANDLE * 2);
        ctx2d.strokeRect(x - HANDLE, y - HANDLE, HANDLE * 2, HANDLE * 2);
      }
      const [[tx, ty], [kx, ky]] = knobPoints(pts);
      ctx2d.beginPath();
      ctx2d.moveTo(tx, ty);
      ctx2d.lineTo(kx, ky);
      ctx2d.strokeStyle = accent;
      ctx2d.lineWidth = 1.5;
      ctx2d.stroke();
      ctx2d.beginPath();
      ctx2d.arc(kx, ky, KNOB_R, 0, Math.PI * 2);
      ctx2d.fillStyle = onAccent;
      ctx2d.fill();
      ctx2d.strokeStyle = accent;
      ctx2d.lineWidth = 2;
      ctx2d.stroke();
    }
    ctx2d.restore();
  }

  function drawCrop(ctx2d, im) {
    const wholePlace = fullPlaceOf(imPlace(im), im.crop);
    if (im.op > 0) images.drawCropPreview(ctx2d, im, wholePlace, crop.crop, CUT_AWAY);
    const wholePts = placeCorners(wholePlace).map(([hx, hy]) => toCanvas(im, hx, hy));
    const pts = placeCorners(placeFromFull(wholePlace, crop.crop)).map(([hx, hy]) => toCanvas(im, hx, hy));
    const muted = cssVar("--hx-muted");
    const fg = cssVar("--hx-text");
    const theme = ctx.theme ? ctx.theme() : null;
    const rim = (theme && theme.light) ? cssVar("--hx-fields") : fg;

    ctx2d.save();
    ctx2d.beginPath();
    wholePts.forEach(([x, y], i) => (i ? ctx2d.lineTo(x, y) : ctx2d.moveTo(x, y)));
    ctx2d.closePath();
    ctx2d.strokeStyle = muted;
    ctx2d.lineWidth = 1;
    ctx2d.stroke();

    ctx2d.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx2d.lineTo(x, y) : ctx2d.moveTo(x, y)));
    ctx2d.closePath();
    ctx2d.strokeStyle = fg;
    ctx2d.lineWidth = 1;
    ctx2d.stroke();

    const lines = [];
    for (let i = 0; i < 4; i++) {
      const p = pts[i], a = pts[(i + 3) % 4], b = pts[(i + 1) % 4];
      lines.push([toward(p, a, BAR), p, toward(p, b, BAR)]);
    }
    for (let i = 0; i < 4; i++) {
      const p = pts[i], q = pts[(i + 1) % 4];
      const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
      lines.push([toward(mid, p, BAR / 2), toward(mid, q, BAR / 2)]);
    }
    ctx2d.lineCap = "square";
    ctx2d.lineJoin = "miter";
    for (const [color, w] of [[rim, BAR_WIDTH + 2], [BAR_COLOR, BAR_WIDTH]]) {
      ctx2d.strokeStyle = color;
      ctx2d.lineWidth = w;
      for (const line of lines) {
        ctx2d.beginPath();
        line.forEach(([x, y], k) => (k ? ctx2d.lineTo(x, y) : ctx2d.moveTo(x, y)));
        ctx2d.stroke();
      }
    }
    ctx2d.restore();
  }

  // The map leaves the handles' canvas alone while it has no drawer (map.drawMarks, 14.12),
  // so hovering and panning pay nothing for it: it has one only while an image is picked.
  function redraw() {
    const wanted = !!(crop || activeImage()), i = map.handles.indexOf(draw);
    if (wanted && i < 0) map.handles.push(draw);
    else if (!wanted && i >= 0) map.handles.splice(i, 1);
    map.marksChanged();
  }

  // ------------------------------------------------------------ dragging & keys
  function cancelDrag() {
    const d = drag;
    if (!d) return false;
    drag = null;
    map.el.style.cursor = "";
    if (d.mode === "crop") {
      if (crop) crop.crop = [...d.start];
      redraw();
      return true;
    }
    if (d.started) {
      images.hiddenId = null;
      const im = imagesById.get(d.id);
      if (im) invalidateImageBox(im);
    }
    redraw();
    showPlace();
    return true;
  }

  // Enter and Esc belong to crop mode while it is on, and Esc to a drag: they come here
  // before Guard gives them to the commands. (Esc with neither goes back to the Level:
  // main.js's clearSelection, after the tools' own gestures.)
  window.addEventListener("keydown", (e) => {
    if (document.querySelector(".hx-shade, .hx-menu")) return;
    if (e.key === "Escape" && (crop || drag)) {
      if (crop) finishCrop(false);
      else cancelDrag();
      e.preventDefault();
      e.stopImmediatePropagation();
    } else if (e.key === "Enter" && crop && !isTyping(e.target)) {
      finishCrop(true);
      e.preventDefault();
      e.stopImmediatePropagation();
    }
  }, { capture: true });

  function press(e, x, y) {
    if (map.frozen) return false;
    if (crop) {
      const h = cropHit(x, y);
      if (h.kind === "out") {
        finishCrop(true);
        return true;
      }
      if (h.kind === "picture") return true;
      const im = imagesById.get(crop.id);
      if (!im) return true;
      const thisDrag = {
        mode: "crop", kind: h.kind, index: h.index, id: im.id,
        start: [...crop.crop], p0: toPicture(im, x, y),
      };
      drag = thisDrag;
      map.el.style.cursor = cursorFor(x, y);
      const rect = map.el.getBoundingClientRect();
      follow(e, (ev) => {
        if (drag !== thisDrag || !crop) return;
        const cur = imagesById.get(thisDrag.id);
        if (!cur) return;
        crop.crop = cropDrag(thisDrag.kind, thisDrag.index, thisDrag.start, thisDrag.p0,
          toPicture(cur, ev.clientX - rect.left, ev.clientY - rect.top));
        redraw();
      }, () => {
        if (drag !== thisDrag) return;
        drag = null;
        map.el.style.cursor = "";
      });
      return true;
    }

    const h = hitHandles(x, y);
    if (!h) return false;
    const im = activeImage();
    if (!im) return false;
    const startPlace = imPlace(im);
    const p0 = toHex(im, x, y);
    const thisDrag = {
      mode: "place", kind: h.kind, corner: h.corner, id: im.id,
      start: startPlace, p0, place: startPlace, lastP: p0, lastShift: !!e.shiftKey,
      started: false,
    };
    drag = thisDrag;
    map.el.style.cursor = h.kind === "rotate" ? "grabbing" : cursorFor(x, y);
    const rect = map.el.getBoundingClientRect();
    follow(e, (ev) => {
      if (drag !== thisDrag) return;
      const cur = imagesById.get(thisDrag.id);
      if (!cur) return;
      if (!thisDrag.started) {
        images.hiddenId = cur.id;
        invalidateImageBox(cur);
        thisDrag.started = true;
      }
      const p = toHex(cur, ev.clientX - rect.left, ev.clientY - rect.top);
      thisDrag.lastP = p;
      thisDrag.lastShift = !!ev.shiftKey;
      thisDrag.place = dragPlace(thisDrag.kind, thisDrag.start, thisDrag.corner, thisDrag.p0, p,
        thisDrag.lastShift);
      redraw();
      showPlace(thisDrag.place);
    }, () => {
      if (drag !== thisDrag) return;
      drag = null;
      map.el.style.cursor = "";
      if (!thisDrag.started) return;
      pendingCommit = { id: thisDrag.id, place: thisDrag.place };
      ctx.ask("image.drag", {
        id: thisDrag.id, kind: thisDrag.kind, corner: thisDrag.corner,
        start: thisDrag.start, p0: thisDrag.p0, p: thisDrag.lastP,
        shift: thisDrag.lastShift,
      }).then((r) => {
        if (r && r.ok && r.value && r.value.image) imagesById.set(thisDrag.id, r.value.image);
        if (pendingCommit && pendingCommit.id === thisDrag.id) pendingCommit = null;
        if (!drag && !crop) {
          images.hiddenId = null;
          const cur = imagesById.get(thisDrag.id);
          if (cur && (!r || !r.ok)) invalidateImageBox(cur);
        }
        redraw();
        showPlace();
      }).catch(() => {});
    });
    return true;
  }

  // ------------------------------------------------------------ hook-ups
  function pick(id) {
    if (crop && id !== crop.id) finishCrop(true);
    if (drag && id !== drag.id) cancelDrag();
    const pid = id || null;
    if (pid && !imagesById.has(pid)) {
      seedFromEntries();
      refreshState();
    }
    showPlace();
    redraw();
    if (pid && pid !== lastPickedId && !suppressPickNote) {
      const im = imagesById.get(pid);
      if (im) {
        if (!im.onScale) {
          ctx.frame.flash(`Picked the image \u201c${im.name}\u201d. It shows only on the ${im.homeScale} `
            + "Scale (View > Show Images on Other Scales is off).", 8000);
        } else if (im.locked) {
          ctx.frame.flash(`Picked the image \u201c${im.name}\u201d. It is locked: untick Lock in `
            + "Layers to move it. Esc goes back to the Level.", 8000);
        } else {
          ctx.frame.flash(`Picked the image \u201c${im.name}\u201d: drag it on the map to move it, `
            + "a corner to resize it, the round knob to turn it. Esc goes back to the Level.", 8000);
        }
      }
    }
    lastPickedId = pid;
  }

  // Another mode, Level or Scale is coming: a drag stops where it began, and crop mode
  // keeps its crop (map_view.cancel_gesture).
  function leaving() {
    if (crop) finishCrop(true);
    else cancelDrag();
  }

  function modeChanged(mode) {
    currentMode = mode || "paint";
    if (currentMode !== "paint") {
      cancelDrag();
      finishCrop(false);
    }
    redraw();
  }

  async function importImage() {
    const r = await ctx.link.request("image.import", {
      view: map.viewRect(),
      size: map.size,
    }).catch(() => null);
    if (!r) return;
    if (!r.ok) {
      if (r.blocked) ctx.note(r.error);
      else await tellBox("Import Image", r.error || "Could not use this image.");
      return;
    }
    if (r.value && r.value.pillow) ctx.needPillow(r.value.pillow, () => importImage());
    else if (r.value && r.value.id) {
      if (r.value.image) imagesById.set(r.value.id, r.value.image);
      suppressPickNote = true;
      try {
        ctx.pickImage(r.value.id);
      } finally {
        suppressPickNote = false;
      }
      if (r.value.note) ctx.frame.flash(r.value.note, 9000);
      showPlace();
      redraw();
    }
  }

  let sheet = null;   // the Level and Scale on screen
  ctx.onChange((m, kind) => {
    if (m.settings) desc.apply();
    if (kind === "snapshot") {
      const now = JSON.stringify(m.view.sheet);
      if (sheet !== null && now !== sheet) leaving();
      sheet = now;
    }
    if (m.images && !drag && !crop) {
      pendingCommit = null;
      images.hiddenId = null;
    }
    if (m.images) seedFromEntries();
    const hasRows = m.panels && m.panels.layers && m.panels.layers.rows.some((r) => r.image);
    if (kind === "snapshot") {
      if ((m.images && m.images.length) || hasRows || imagesById.size) refreshState();
      else showPlace();
    } else if (m.images !== undefined || (imagesById.size && m.panels) || hasRows) {
      refreshState();
    }
  });

  return { importImage, pick, press, double, leaving, modeChanged };
}
