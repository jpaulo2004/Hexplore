// The icon editor (15.09; reused in 15.10, 15.12, 15.14).
// Knows nothing of hexes, tags, swatches, or palettes: talks only to an engine session (`sid`).
import { askText, askYesNo, messageBox, takeTyping, tellBox } from "./dialogs.js";
import { Spot } from "./floating.js";
import { Description } from "./panels.js";
import { TagPicker } from "./tags.js";
import { uiIcon } from "./uiicons.js";
import { ToolWindow, el } from "./windows.js";

// How faint the six hexes around are drawn (legacy_ui/icon_editor.py, NEIGHBOR_FADE).
const NEIGHBOR_FADE = 0.6;

function cssVar(name, fallback) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

function unitHex(clip, pointy = true) {
  const p = new Path2D();
  for (let i = 0; i < 6; i++) {
    const a = ((60 * i - (pointy ? 30 : 0)) * Math.PI) / 180;
    const x = clip * Math.cos(a);
    const y = clip * Math.sin(a);
    if (i) p.lineTo(x, y);
    else p.moveTo(x, y);
  }
  p.closePath();
  return p;
}

function hexPath(g, cx, cy, r, pointy) {
  g.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = ((60 * i - (pointy ? 30 : 0)) * Math.PI) / 180;
    const x = cx + r * Math.cos(a);
    const y = cy + r * Math.sin(a);
    if (i) g.lineTo(x, y);
    else g.moveTo(x, y);
  }
  g.closePath();
}

function makeSelect(options, tipText, frame, cls, onChange) {
  const s = el("select", "hx-select" + (cls ? ` ${cls}` : ""));
  for (const [v, l] of options) {
    const o = document.createElement("option");
    o.value = v;
    o.textContent = l;
    s.appendChild(o);
  }
  if (tipText) frame.tips.add(s, tipText);
  s.addEventListener("change", () => onChange(s.value));
  return s;
}

function makeSmallButton(label, tipText, frame, cls, onClick) {
  const b = el("button", "hx-button hx-small" + (cls ? ` ${cls}` : ""), label);
  b.type = "button";
  if (tipText) frame.tips.add(b, tipText);
  b.addEventListener("click", onClick);
  return b;
}

function chooseTagsDialog(choices, chosen) {
  const picked = new Set(chosen || []);
  return messageBox("Choose tags", "Edits reach linked copies on hexes with any of:", [
    { label: "Cancel", value: null, cancel: true },
    { label: "OK", value: true, main: true },
  ], {
    plain: true,
    body: () => {
      const box = el("div", "hx-ed-tag-choices");
      for (const [tid, path] of choices) {
        const row = el("div", "hx-ed-tag-opt" + (picked.has(tid) ? " hx-selected" : ""), path);
        row.dataset.tid = tid;
        row.addEventListener("click", () => {
          if (picked.has(tid)) picked.delete(tid);
          else picked.add(tid);
          row.classList.toggle("hx-selected", picked.has(tid));
        });
        box.appendChild(row);
      }
      return { el: box, value: () => choices.map(([tid]) => tid).filter((t) => picked.has(t)) };
    },
  });
}

function createEditorCore(ctx, initialData, opts = {}) {
  const frame = ctx.frame;
  let state = initialData;
  const sid = initialData.sid;
  let seq = 0;
  let stateSeq = 0;
  let appliedStateSeq = 0;
  let closed = false;
  let loading = false;
  let drag = null;   // the drag under way: the press reply's, with `base` and `props`
  let photoImg = null;
  let photoAsset = null;

  const root = el("div", "hx-ed-cols");
  const left = el("div", "hx-ed-left");
  const right = el("div", "hx-ed-right");
  root.append(left, right);

  // Canvas & background controls (left)
  const canvas = el("canvas", "hx-ed-canvas");
  const cSize = state.canvasSize || 430;
  canvas.style.width = `${cSize}px`;
  canvas.style.height = `${cSize}px`;
  if (cSize < 430) left.style.width = `${Math.max(cSize, 360)}px`;

  const plainBox = frame.checkbox("Plain background", () => {
    const next = !state.plain;
    state.plain = next;
    frame.setSetting("editor_plain", next);
    drawCanvas();
  });
  plainBox.el.classList.add("hx-ed-plain");
  frame.tips.add(plainBox.el, "\u201cPlain background\u201d: tick to turn it on, untick to turn it off");

  const helpDesc = new Description(frame, "icon_editor.help");
  helpDesc.set([
    "Drag an icon to move it, a corner to scale it, the knob to turn it.",
    "Hold Shift while turning to snap to 15\u00b0.",
  ]);
  const extraLeft = el("div", "hx-ed-extra-left");
  left.append(canvas, plainBox.el, helpDesc.el, extraLeft);

  // Layers (right top)
  const layersWrap = el("div", "hx-ed-layers-wrap");
  const layersHead = el("div", "hx-ed-sub", "Layers (top first)");
  const layersList = el("div", "hx-ed-layers");
  layersList.dataset.words = "list";
  layersList.tabIndex = 0;
  frame.tips.add(layersList, "Layers (top first): click one to pick it");

  const lbtnRow = el("div", "hx-ed-lbtns");
  const addBtn = el("button", "hx-button hx-small hx-ed-add", "Add");
  addBtn.type = "button";
  addBtn.appendChild(uiIcon("chevron-down-10", { muted: true }));
  frame.tips.add(addBtn, "Add: opens a menu");
  const dupBtn = makeSmallButton("Duplicate", "Make a copy of the one picked", frame, "", () => runOp("editor.duplicate"));
  const delBtn = makeSmallButton("Delete", null, frame, "", () => runOp("editor.delete"));
  frame.tips.add(delBtn, () => {
    if (!state) return "Delete the selected icon";
    const lyr = state.layers.find((l) => l.id === state.selectedId);
    if (lyr && (lyr.kind === "color" || lyr.kind === "tag")) {
      return lyr.hidden ? "Show this icon on this hex again"
        : "Take this icon off this hex only: its tag, swatch and color stay";
    }
    return "Delete the selected icon";
  });
  const upBtn = makeSmallButton("Up", "Move it up the list", frame, "", () => runOp("editor.move", { delta: 1 }));
  const downBtn = makeSmallButton("Down", "Move it down the list", frame, "", () => runOp("editor.move", { delta: -1 }));
  lbtnRow.append(addBtn, dupBtn, delBtn, upBtn, downBtn);
  layersWrap.append(layersHead, layersList, lbtnRow);

  // Properties grid
  const propsGrid = el("div", "hx-ed-props");
  const allRows = [];
  const addPropRow = (lblText, content, { cls = "", group = "all" } = {}) => {
    const lbl = el("div", "hx-ed-prop-lbl" + (cls ? ` ${cls}` : ""), lblText);
    const val = el("div", "hx-ed-prop-val" + (cls ? ` ${cls}` : ""));
    if (Array.isArray(content)) val.append(...content);
    else val.appendChild(content);
    propsGrid.append(lbl, val);
    const rec = { lbl, val, group };
    allRows.push(rec);
    return rec;
  };

  const shapeSel = makeSelect(state.shapes, "Shape: pick one from the list", frame, "hx-ed-shape", (val) => {
    if (!loading) setProp({ shape: val }, false);
  });
  addPropRow("Shape", shapeSel, { group: "iconOnly" });

  // Image row and guidance lines (15.14), shown when Shape is "Image".
  const imgNameEl = el("span", "hx-ed-img-name hx-muted", "(none chosen)");
  const imgChooseBtn = makeSmallButton("Choose...", "Choose a picture file for this icon", frame, "hx-ed-img-choose", async () => {
    if (loading || closed) return;
    const v = await runOp("editor.choose_picture");
    const val = v && v.ok ? v.value : null;
    if (val && val.pillow && ctx.needPillow) {
      ctx.needPillow(val.pillow, () => !closed && imgChooseBtn.click());
    } else if (val && val.tell) {
      await tellBox(val.tell.title, val.tell.text);
    }
  });
  const imgRowEl = el("div", "hx-ed-img-row");
  imgRowEl.append(imgNameEl, imgChooseBtn);
  addPropRow("Image", imgRowEl, { group: "imageOnly" });

  const imgNotesWrap = el("div", "hx-ed-img-notes");
  const imgNote1 = el("div", "hx-ed-img-note hx-muted hx-small-text", "Make sure to download a transparent image!");
  const imgNote2 = el("div", "hx-ed-img-note hx-muted hx-small-text",
    "Pictures draw a little slower than shapes, so many on one map can slow panning.");
  imgNotesWrap.append(imgNote1, imgNote2);
  propsGrid.appendChild(imgNotesWrap);
  allRows.push({ lbl: imgNotesWrap, val: null, group: "imageOnly" });

  const textIn = el("input", "hx-entry hx-ed-text");
  textIn.type = "text";
  textIn.spellcheck = false;
  frame.tips.add(textIn, "Text: type here");
  textIn.addEventListener("input", () => {
    if (!loading) setProp({ text: textIn.value }, true, "text");
  });
  const textRow = addPropRow("Text", textIn, { group: "textOnly" });

  const modeSel = makeSelect(state.photoModes, "Photo: pick one from the list", frame, "hx-ed-mode", (val) => {
    if (!loading) setProp({ mode: val }, false);
  });
  const modeRow = addPropRow("Photo", modeSel, { group: "photoOnly" });

  const spinInputs = {};
  const makeSpin = (labelText, prop, { min, max, step, fmt, group = "all" }) => {
    const inp = el("input", "hx-entry hx-ed-spin");
    inp.type = "number";
    inp.min = String(min);
    inp.max = String(max);
    inp.step = String(step);
    frame.tips.add(inp, `${labelText}: type a number, or click the arrows`);
    const sendVal = (merge) => {
      if (loading) return;
      const n = parseFloat(inp.value);
      if (Number.isNaN(n)) return;
      setProp({ [prop]: n }, merge, prop);
    };
    inp.addEventListener("input", () => sendVal(true));
    inp.addEventListener("change", () => sendVal(false));
    spinInputs[prop] = { inp, fmt };
    return addPropRow(labelText, inp, { group });
  };

  makeSpin("Move X", "x", { min: -2, max: 2, step: 0.05, fmt: (v) => v.toFixed(2) });
  makeSpin("Move Y", "y", { min: -2, max: 2, step: 0.05, fmt: (v) => v.toFixed(2) });
  makeSpin("Scale %", "scale", { min: 5, max: 600, step: 5, fmt: (v) => String(Math.round(v)) });
  makeSpin("Rotate \u00b0", "rotation", { min: -360, max: 360, step: 15, fmt: (v) => v.toFixed(1) });

  const flipH = frame.checkbox("Left-right", () => !loading && setProp({ flip_h: !curVal("flip_h") }, false));
  const flipV = frame.checkbox("Up-down", () => !loading && setProp({ flip_v: !curVal("flip_v") }, false));
  frame.tips.add(flipH.el, "\u201cLeft-right\u201d: tick to turn it on, untick to turn it off");
  frame.tips.add(flipV.el, "\u201cUp-down\u201d: tick to turn it on, untick to turn it off");
  addPropRow("Reflect", [flipH.el, flipV.el]);

  // Pattern Color row
  const patSel = makeSelect(state.workedChoices,
    "The pattern's color: worked out from the hex's paint, darker or lighter, or a color of your own",
    frame, "hx-ed-pat-sel", (val) => {
      if (loading) return;
      if (val === "own") {
        patPicker.value = curVal("patternColor") || "#ffffff";
        patPicker.click();
        loadProps();
      } else {
        setProp({ fill: null, side: val }, false);
      }
    });
  const patChip = el("button", "hx-ed-swatch");
  patChip.type = "button";
  frame.tips.add(patChip, "The color it has here; click to choose one of your own");
  const patPicker = el("input", "hx-marker-picker");
  patPicker.type = "color";
  patChip.addEventListener("click", () => {
    patPicker.value = curVal("patternColor") || "#ffffff";
    patPicker.click();
  });
  patPicker.addEventListener("input", () => setProp({ fill: patPicker.value }, true, "fill"));
  patPicker.addEventListener("change", () => setProp({ fill: patPicker.value }, false, "fill"));
  addPropRow("Color", [patSel, patChip, patPicker], { group: "patternOnly" });

  // Plain Fill & Outline rows
  const swatches = {};
  for (const [prop, lblText] of [["fill", "Fill"], ["outline", "Outline"]]) {
    const chip = el("button", "hx-ed-swatch");
    chip.type = "button";
    const picker = el("input", "hx-marker-picker");
    picker.type = "color";
    const choose = makeSmallButton("Choose...", "Pick a color", frame, "", () => {
      picker.value = curVal(prop) || "#ffffff";
      picker.click();
    });
    const none = makeSmallButton("None", "No color", frame, "", () => setProp({ [prop]: null }, false));
    chip.addEventListener("click", () => choose.click());
    picker.addEventListener("input", () => setProp({ [prop]: picker.value }, true, prop));
    picker.addEventListener("change", () => setProp({ [prop]: picker.value }, false, prop));
    addPropRow(lblText, [chip, choose, none, picker], { group: "plainOnly" });
    swatches[prop] = { chip, picker };
  }

  makeSpin("Outline width", "outline_width", { min: 0, max: 5, step: 0.5, fmt: (v) => v.toFixed(1),
    group: "plainOnly" });

  const opRange = el("input", "hx-ed-range");
  opRange.type = "range";
  opRange.min = "0";
  opRange.max = "100";
  const opLabel = el("span", "hx-muted hx-ed-op-lbl", "100%");
  frame.tips.add(opRange, () => (opLabel.textContent ? `${opLabel.textContent}: drag to change it` : "drag to change it"));
  opRange.addEventListener("input", () => {
    if (loading) return;
    opLabel.textContent = `${opRange.value}%`;
    setProp({ opacity: Number(opRange.value) }, true, "opacity");
  });
  opRange.addEventListener("change", () => {
    if (!loading) setProp({ opacity: Number(opRange.value) }, false, "opacity");
  });
  addPropRow("Opacity", [opRange, opLabel], { group: "iconOnly" });

  const shadowBox = frame.checkbox("Drop shadow", () => !loading && setProp({ shadow: !curVal("shadow") }, false));
  const clipBox = frame.checkbox("Clip to hex", () => !loading && setProp({ clip: !curVal("clip") }, false));
  frame.tips.add(shadowBox.el, "\u201cDrop shadow\u201d: tick to turn it on, untick to turn it off");
  frame.tips.add(clipBox.el, "\u201cClip to hex\u201d: tick to turn it on, untick to turn it off");
  const fxRow = el("div", "hx-ed-fx-row");
  fxRow.append(shadowBox.el, clipBox.el);
  propsGrid.appendChild(fxRow);
  allRows.push({ lbl: fxRow, val: null, group: "fxOnly" });

  // Scopes ("Apply edits to")
  const scopesWrap = el("div", "hx-ed-scopes");
  scopesWrap.appendChild(el("div", "hx-ed-sub", "Apply edits to"));
  const scopeRadios = {};
  for (const [val, labelText] of [
    ["hex", "This hex only"],
    ["copies", "All copies (0 on this map)"],
    ["tags", "All hexes with these tags:"],
  ]) {
    const r = frame.radio(labelText, () => setScope(val));
    r.label = r.el.querySelector(":scope > span:last-child");
    r.el.dataset.scope = val;
    frame.tips.add(r.el, () => `Choose \u201c${r.label.textContent}\u201d`);
    scopesWrap.appendChild(r.el);
    scopeRadios[val] = r;
  }
  const tagsRow = el("div", "hx-ed-scope-tags");
  const chooseTagsBtn = makeSmallButton("Choose tags...", "Pick the tags", frame, "", async () => {
    const got = await chooseTagsDialog(state.mapTags || [], state.scopeTags || []);
    if (got !== null && !closed) {
      await runOp("editor.scope", { tagIds: got, autoTagsScope: got.length > 0 });
    }
  });
  const tagsLabel = el("span", "hx-muted hx-ed-tags-lbl", "(none chosen)");
  tagsRow.append(chooseTagsBtn, tagsLabel);
  scopesWrap.appendChild(tagsRow);

  const noteEl = el("div", "hx-ed-note hx-hidden");

  const palBtnsWrap = el("div", "hx-ed-pbtns");
  const palRowTop = el("div", "hx-ed-pbtn-row");
  const savePalBtn = makeSmallButton("Save to icon palette...",
    "Save to icon palette (opens a window)", frame, "", () => saveToPalette(false));
  const unlinkBtn = makeSmallButton("Unlink from copies",
    "Make this icon its own, apart from its copies", frame, "", () => runOp("editor.unlink"));
  palRowTop.append(savePalBtn, unlinkBtn);
  const savePalPosBtn = makeSmallButton("Save to icon palette (including position)...",
    "Save to icon palette (including position) (opens a window)", frame, "", () => saveToPalette(true));
  palBtnsWrap.append(palRowTop, savePalPosBtn);

  right.append(layersWrap, propsGrid, scopesWrap, noteEl, palBtnsWrap);

  const curVal = (k) => (state && state.selected ? state.selected[k] : undefined);

  const runOp = async (op, args = {}) => {
    if (closed) return null;
    const mySeq = ++stateSeq;
    const r = await ctx.ask(op, Object.assign({ sid }, args));
    // The session's replies carry its sid; the Pillow question and a message to show
    // (Choose..., Photo...) don't, and are the caller's.
    if (r && r.ok && r.value && r.value.sid && !closed && mySeq >= appliedStateSeq) {
      appliedStateSeq = mySeq;
      applyState(r.value);
    }
    return r;
  };

  const setProp = (props, merge, propKey = null) => {
    runOp("editor.set", { id: state.selectedId, props, merge, propKey, percent: true });
  };

  const setScope = (scope) => {
    runOp("editor.scope", { scope });
  };

  const saveToPalette = async (keepPosition) => {
    const lyr = state.layers.find((l) => l.id === state.selectedId);
    if (!lyr || lyr.kind !== "own") return;
    const where = state.savePaletteWhere || "My icons";
    const title = keepPosition ? "Save icon with its position" : "Save icon to palette";
    const defName = (lyr.icon && (lyr.icon.name || lyr.label)) || "Icon";
    const name = await askText(title, `Icon name (it goes in \u201c${where}\u201d):`, defName);
    if (name !== null && !closed) {
      await runOp("editor.save_palette", { id: lyr.id, name, keepPosition });
    }
  };

  addBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    const r = addBtn.getBoundingClientRect();
    const items = (state.addPalettes || []).map((pal) => ({
      label: pal.name,
      items: pal.icons.map((ic) => ({
        label: ic.label,
        run: () => runOp("editor.add", { paletteId: pal.id, iconId: ic.id }),
      })),
    }));
    frame.menubar.popup(items, r.left, r.bottom + 2, addBtn);
  });

  // Canvas drawing via IconLayer + Image photo
  const drawCanvas = () => {
    if (!state) return;
    const dpr = window.devicePixelRatio || 1;
    const s = state.canvasSize || 430;
    const cx = s / 2;
    const cy = s / 2;
    const r = state.radius || 165;
    const px = Math.round(s * dpr);
    if (canvas.width !== px || canvas.height !== px) {
      canvas.width = px;
      canvas.height = px;
    }
    const g = canvas.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.fillStyle = cssVar("--hx-fields", "#252a33");
    g.fillRect(0, 0, s, s);

    const iconLayer = ctx.iconLayer;
    const tmpLayer = iconLayer ? Object.create(iconLayer) : null;
    let seqId = 0;
    let savedWt = null;
    let savedHexShape = null;
    if (tmpLayer && iconLayer.map) {
      tmpLayer.paths = new Map();
      savedWt = iconLayer.map.wt;
      savedHexShape = iconLayer.map.hexShape;
      iconLayer.map.wt = { dpr, rect: [0, 0, 0, 0] };
      iconLayer.map.hexShape = (clip) => unitHex(clip, state.pointy);
    }

    try {
      // Neighbor fills, faint as today: each blended NEIGHBOR_FADE of the way to the
      // canvas's own color, so they stay pale in a light theme and dark in a dark one.
      if (!state.plain) {
        const field = cssVar("--hx-fields", "#252a33");
        for (const n of state.neighbors || []) {
          hexPath(g, cx + n.dx, cy + n.dy, r * 0.985, state.pointy);
          g.fillStyle = n.fill;
          g.fill();
          g.globalAlpha = NEIGHBOR_FADE;
          g.fillStyle = field;
          g.fill();
          g.globalAlpha = 1;
        }
      }

      // Main hex base + optional photo
      hexPath(g, cx, cy, r, state.pointy);
      g.fillStyle = state.base || "#262b35";
      g.fill();

      if (state.photo) {
        if (photoAsset !== state.photo.asset) {
          photoAsset = state.photo.asset;
          photoImg = new Image();
          photoImg.onload = () => drawCanvas();
          photoImg.src = `pic/${encodeURIComponent(photoAsset)}`;
        }
        if (photoImg && photoImg.complete && photoImg.naturalWidth > 0) {
          g.save();
          hexPath(g, cx, cy, r, state.pointy);
          g.clip();
          const ph = state.photo;
          const iw = photoImg.naturalWidth;
          const ih = photoImg.naturalHeight;
          const sc = ph.mode === "fit"
            ? Math.min((2 * r) / iw, (2 * r) / ih) * ph.scale
            : Math.max((2 * r) / iw, (2 * r) / ih) * ph.scale;
          g.translate(cx + ph.x * r, cy + ph.y * r);
          g.rotate((ph.rotation * Math.PI) / 180);
          g.scale((ph.flip_h ? -1 : 1) * sc, (ph.flip_v ? -1 : 1) * sc);
          g.drawImage(photoImg, -iw / 2, -ih / 2);
          g.restore();
        }
      } else {
        photoAsset = null;
        photoImg = null;
      }

      const drawDef = (d, x, y, clip, alpha) => {
        if (!tmpLayer || !d) return;
        tmpLayer.drawIcon(g, d, `__ed_${++seqId}`, x, y, r, d.f || null, clip, alpha);
      };

      // Neighbor icons
      if (!state.plain) {
        for (const n of state.neighbors || []) {
          for (const d of n.icons || []) {
            drawDef(d, cx + n.dx, cy + n.dy, 1, 0.4);
          }
        }
      }

      const ownBottomFirst = [...state.layers].filter((l) => l.kind === "own").reverse();
      const inhBottomFirst = [...state.layers].filter((l) => (l.kind === "color" || l.kind === "tag") && !l.hidden).reverse();

      // Faint unclipped preview for clipped / pattern icons
      for (const l of ownBottomFirst) {
        if (l.unclippedR) drawDef(l.def, cx, cy, l.unclippedR, 0.25);
        else if (l.rawDef) drawDef(l.rawDef, cx, cy, 1, 0.25);
      }

      // Inherited underneath
      for (const l of inhBottomFirst) drawDef(l.def, cx, cy, 1, 1);

      // Own icons
      for (const l of ownBottomFirst) {
        if (l.icon && l.icon.clip && l.def.k !== "p") {
          g.save();
          g.setTransform(r * dpr, 0, 0, r * dpr, cx * dpr, cy * dpr);
          g.clip(unitHex(1, state.pointy));
          g.setTransform(dpr, 0, 0, dpr, 0, 0);
          drawDef(l.def, cx, cy, 1, 1);
          g.restore();
        } else {
          drawDef(l.def, cx, cy, 1, 1);
        }
      }
    } finally {
      if (tmpLayer && iconLayer.map) {
        iconLayer.map.wt = savedWt;
        iconLayer.map.hexShape = savedHexShape;
        g.setTransform(dpr, 0, 0, dpr, 0, 0);
      }
    }

    // Main hex outline
    hexPath(g, cx, cy, r, state.pointy);
    g.lineWidth = 2;
    g.strokeStyle = cssVar("--hx-borders", "#2e3440");
    g.stroke();

    // Underneath note
    if (state.underneath) {
      g.font = "11px 'Segoe UI', system-ui, sans-serif";
      g.fillStyle = cssVar("--hx-muted", "#8b93a3");
      g.textBaseline = "bottom";
      g.textAlign = "left";
      g.fillText(state.underneath, 8, s - 8);
    }

    // Handles on selected layer
    if (state.handles) {
      const { box, knob } = state.handles;
      const accent = cssVar("--hx-accent", "#b59cff");
      const onAccent = cssVar("--hx-on-accent", "#1c1a23");
      g.strokeStyle = accent;
      g.lineWidth = 1.5;
      g.beginPath();
      box.forEach(([bx, by], i) => (i ? g.lineTo(bx, by) : g.moveTo(bx, by)));
      g.closePath();
      g.stroke();

      const tx = (box[0][0] + box[1][0]) / 2;
      const ty = (box[0][1] + box[1][1]) / 2;
      g.beginPath();
      g.moveTo(tx, ty);
      g.lineTo(knob[0], knob[1]);
      g.stroke();

      const hs = 4.5;
      for (const [bx, by] of box) {
        g.fillStyle = accent;
        g.fillRect(bx - hs, by - hs, hs * 2, hs * 2);
        g.strokeStyle = onAccent;
        g.lineWidth = 1;
        g.strokeRect(bx - hs, by - hs, hs * 2, hs * 2);
      }

      g.beginPath();
      g.arc(knob[0], knob[1], 5, 0, Math.PI * 2);
      g.fillStyle = onAccent;
      g.fill();
      g.lineWidth = 2;
      g.strokeStyle = accent;
      g.stroke();
    }
  };

  const setSwatchLook = (chip, color) => {
    chip.replaceChildren();
    if (color) {
      chip.style.background = color;
    } else {
      chip.style.background = "transparent";
      chip.appendChild(uiIcon("no-color-chip"));
    }
  };

  const loadProps = () => {
    loading = true;
    try {
      const sel = state.selected;
      const locked = state.extra && state.extra.editable === false;
      const disabled = !sel || locked;
      propsGrid.classList.toggle("hx-disabled", disabled);
      for (const elChild of propsGrid.querySelectorAll("input, select, button")) {
        elChild.disabled = disabled;
      }

      const isPhoto = !!sel && sel.kind === "photo";
      const isPattern = !!sel && sel.kind === "own" && sel.shape === "pattern";
      const isImage = !!sel && sel.kind === "own" && sel.shape === "image";
      const isText = !!sel && sel.kind === "own" && sel.shape === "text";

      for (const rec of allRows) {
        let show = true;
        if (isPhoto) {
          show = rec.group === "all" || rec.group === "photoOnly";
        } else if (sel) {
          if (rec.group === "photoOnly") show = false;
          else if (rec.group === "textOnly") show = isText;
          else if (rec.group === "imageOnly") show = isImage;
          else if (rec.group === "patternOnly") show = isPattern;
          else if (rec.group === "plainOnly") show = !isPattern && !isImage;
          else if (rec.group === "fxOnly") show = !isPattern;
        } else {
          show = rec.group === "all" || rec.group === "iconOnly" || rec.group === "plainOnly" || rec.group === "fxOnly";
        }
        rec.lbl.classList.toggle("hx-hidden", !show);
        if (rec.val) rec.val.classList.toggle("hx-hidden", !show);
      }

      if (!sel) {
        shapeSel.selectedIndex = -1;
        modeSel.selectedIndex = -1;
        patSel.selectedIndex = -1;
        opRange.value = "0";
        opLabel.textContent = "";
        return;
      }

      if (isPhoto) {
        modeSel.value = sel.mode;
      } else {
        if (isPattern) {
          shapeSel.innerHTML = "";
          const o = document.createElement("option");
          o.value = "pattern";
          o.textContent = sel.shapeLabel;
          shapeSel.appendChild(o);
          shapeSel.value = "pattern";
          shapeSel.disabled = true;
          patSel.value = sel.workedChoice || "own";
          setSwatchLook(patChip, sel.patternColor);
        } else {
          shapeSel.innerHTML = "";
          for (const [k, l] of state.shapes) {
            const o = document.createElement("option");
            o.value = k;
            o.textContent = l;
            shapeSel.appendChild(o);
          }
          shapeSel.value = sel.shape;
          shapeSel.disabled = false;
          textIn.value = sel.text || "";
          imgNameEl.textContent = sel.pictureName || "(none chosen)";
          imgNameEl.classList.toggle("hx-muted", !sel.pictureName);
          const opaque = !!(sel.picture && sel.pictureTransparent === false);
          imgNote1.textContent = opaque
            ? "This picture has no transparent background, so it shows as a box. Make sure to download a transparent image!"
            : "Make sure to download a transparent image!";
          imgNote1.className = "hx-ed-img-note hx-small-text " + (opaque ? "hx-warn" : "hx-muted");
          setSwatchLook(swatches.fill.chip, sel.fill);
          setSwatchLook(swatches.outline.chip, sel.outline);
        }
        opRange.value = String(sel.opacity ?? 100);
        opLabel.textContent = `${opRange.value}%`;
        shadowBox.set(!!sel.shadow);
        clipBox.set(!!sel.clip);
      }

      for (const [prop, rec] of Object.entries(spinInputs)) {
        if (sel[prop] === undefined) continue;
        if (document.activeElement !== rec.inp) {
          rec.inp.value = rec.fmt(sel[prop]);
        }
      }
      flipH.set(!!sel.flip_h);
      flipV.set(!!sel.flip_v);
    } finally {
      loading = false;
    }
  };

  let swatchPanel = null;
  if (initialData.extra && initialData.extra.mode === "swatch") {
    const g = el("div", "hx-ed-sw-grid");
    const nameIn = el("input", "hx-entry hx-ed-sw-name");
    nameIn.type = "text";
    nameIn.spellcheck = false;
    if (initialData.extra.draft) takeTyping(nameIn);
    frame.tips.add(nameIn, "Name: type here");
    const sendName = () => {
      if (!closed && state.extra && state.extra.editable && nameIn.value.trim() !== (state.extra.name || "")) {
        runOp("editor.swatch_rename", { name: nameIn.value });
      }
    };
    nameIn.addEventListener("keydown", (e) => { if (e.key === "Enter") sendName(); });
    nameIn.addEventListener("blur", () => sendName());
    nameIn.addEventListener("input", () => {
      if (state.extra && state.extra.draft) runOp("editor.swatch_rename", { name: nameIn.value });
    });

    const chip = el("div", "hx-ed-sw-chip");
    const colPicker = el("input", "hx-marker-picker");
    colPicker.type = "color";
    const chooseCol = makeSmallButton("Choose...", "Pick a color", frame, "", () => {
      if (state.extra && state.extra.editable && !state.extra.isPhoto) {
        colPicker.value = state.extra.base || "#888888";
        colPicker.click();
      }
    });
    colPicker.addEventListener("change", () => runOp("editor.swatch_color", { color: colPicker.value }));

    let photoBtn = null;
    if (initialData.extra.draft) {
      photoBtn = makeSmallButton("Photo...", "Use a picture from a file", frame, "", async () => {
        const v = await runOp("editor.swatch_photo");
        const val = v && v.ok ? v.value : null;
        if (val && val.pillow && ctx.needPillow) {
          ctx.needPillow(val.pillow, () => !closed && photoBtn.click());
        } else if (val && val.tell) {
          await tellBox(val.tell.title, val.tell.text);
        }
      });
    }
    const hintEl = el("span", "hx-muted hx-small-text hx-ed-sw-hint");
    const colRow = el("div", "hx-ed-sw-colrow");
    colRow.append(chip, chooseCol, colPicker);
    if (photoBtn) colRow.appendChild(photoBtn);
    colRow.appendChild(hintEl);

    const tagPicker = new TagPicker(ctx.tagPiece, {
      rows: 5,
      onChange: async (tags) => {
        if (closed) return;
        const r = await ctx.ask("editor.swatch_tags", { sid, tags });
        let val = r && r.ok ? r.value : null;
        if (val && val.ask) {
          const link = await askYesNo(val.ask.title, val.ask.text);
          const r2 = await ctx.ask("editor.swatch_tags", { sid, tags, link });
          val = r2 && r2.ok ? r2.value : null;
        }
        if (val && val.tell) await tellBox(val.tell.title, val.tell.text);
        else if (val && val.sid) applyState(val);
        else await runOp("editor.state");
      },
    });
    const swNote = initialData.finishable ? null : el("div", "hx-muted hx-small-text hx-ed-sw-note");
    g.append(
      el("div", "hx-ed-prop-lbl", "Name"), nameIn,
      el("div", "hx-ed-prop-lbl", "Color"), colRow,
      el("div", "hx-ed-prop-lbl hx-ed-sw-tlabel", "Tags"), tagPicker.el,
    );
    extraLeft.appendChild(g);
    if (swNote) extraLeft.appendChild(swNote);
    swatchPanel = {
      picker: tagPicker,
      load(ex) {
        if (!ex) return;
        if (document.activeElement !== nameIn) nameIn.value = ex.name || "";
        nameIn.disabled = !ex.editable;
        chip.style.background = ex.base || "#888888";
        chooseCol.disabled = !ex.editable || !!ex.isPhoto;
        if (photoBtn) photoBtn.disabled = !ex.editable;
        hintEl.textContent = ex.colorHint || "";
        tagPicker.setTags(ex.tags || []);
        tagPicker.setEnabled(!!ex.editable);
        if (swNote) swNote.textContent = ex.note || "";
      },
    };
  }

  let iconPanel = null;
  if (initialData.extra && initialData.extra.mode === "icon") {
    const g = el("div", "hx-ed-sw-grid");
    const nameIn = el("input", "hx-entry hx-ed-sw-name");
    nameIn.type = "text";
    nameIn.spellcheck = false;
    if (initialData.extra.draft) takeTyping(nameIn);
    frame.tips.add(nameIn, "Name: type here");
    const sendName = () => {
      if (!closed && state.extra && state.extra.editable && nameIn.value.trim() !== (state.extra.name || "")) {
        runOp("editor.icon_rename", { name: nameIn.value });
      }
    };
    nameIn.addEventListener("keydown", (e) => { if (e.key === "Enter") sendName(); });
    nameIn.addEventListener("blur", () => sendName());
    nameIn.addEventListener("input", () => {
      if (state.extra && state.extra.draft) runOp("editor.icon_rename", { name: nameIn.value });
    });

    const keepBox = frame.checkbox("Keep its position", () => {
      if (!closed && state.extra && state.extra.editable) {
        runOp("editor.icon_keep", { keep: !(state.extra && state.extra.keep) });
      }
    });
    keepBox.el.classList.add("hx-ed-ic-keep");
    frame.tips.add(keepBox.el, "\u201cKeep its position\u201d: tick to turn it on, untick to turn it off");

    const tagPicker = new TagPicker(ctx.tagPiece, {
      rows: 5,
      onChange: async (tags) => {
        if (closed) return;
        const r = await ctx.ask("editor.icon_tags", { sid, tags });
        let val = r && r.ok ? r.value : null;
        if (val && val.ask) {
          const link = await askYesNo(val.ask.title, val.ask.text);
          const r2 = await ctx.ask("editor.icon_tags", { sid, tags, link });
          val = r2 && r2.ok ? r2.value : null;
        }
        if (val && val.tell) await tellBox(val.tell.title, val.tell.text);
        else if (val && val.sid) applyState(val);
        else await runOp("editor.state");
      },
    });
    const icNote = initialData.finishable ? null : el("div", "hx-muted hx-small-text hx-ed-sw-note");
    g.append(
      el("div", "hx-ed-prop-lbl", "Name"), nameIn,
      keepBox.el,
      el("div", "hx-ed-prop-lbl hx-ed-sw-tlabel", "Tags"), tagPicker.el,
    );
    extraLeft.appendChild(g);
    if (icNote) extraLeft.appendChild(icNote);
    iconPanel = {
      picker: tagPicker,
      load(ex) {
        if (!ex) return;
        if (document.activeElement !== nameIn) nameIn.value = ex.name || "";
        nameIn.disabled = !ex.editable;
        keepBox.set(!!ex.keep);
        keepBox.el.disabled = !ex.editable;
        tagPicker.setTags(ex.tags || []);
        tagPicker.setEnabled(!!ex.editable);
        if (icNote) icNote.textContent = ex.note || "";
      },
    };
  }

  const applyState = (next) => {
    if (!next || next.exists === false) {
      if (!closed) {
        closed = true;
        if (opts.onMissing) opts.onMissing();
      }
      return;
    }
    state = next;
    if (drag && drag.props) {
      // A reply that lands mid-drag (a window refresh) keeps the drag where it is.
      drag.base = next;
      state = dragView(next);
    }
    plainBox.set(!!state.plain);

    const editable = !(state.extra && state.extra.editable === false);
    layersWrap.classList.toggle("hx-hidden", !state.editableLayers);
    scopesWrap.classList.toggle("hx-hidden", !(state.editableLayers && state.scopes));
    palBtnsWrap.classList.toggle("hx-hidden", !state.editableLayers);
    unlinkBtn.classList.toggle("hx-hidden", !state.scopes);

    if (state.editableLayers) {
      const frag = document.createDocumentFragment();
      for (const lyr of state.layers) {
        const row = el("div", "hx-ed-layer"
          + (lyr.kind !== "own" ? " hx-muted" : "")
          + (lyr.id === state.selectedId ? " hx-selected" : ""),
          lyr.label);
        row.dataset.id = lyr.id;
        row.addEventListener("click", () => runOp("editor.select", { id: lyr.id }));
        frag.appendChild(row);
      }
      layersList.replaceChildren(frag);
      const picked = state.layers.find((l) => l.id === state.selectedId);
      const ownPicked = picked && picked.kind === "own";
      const inhPicked = picked && (picked.kind === "color" || picked.kind === "tag");
      addBtn.disabled = !editable;
      delBtn.textContent = inhPicked && picked.hidden ? "Bring back" : "Delete";
      delBtn.disabled = !editable || (!ownPicked && !inhPicked);
      dupBtn.disabled = !editable || !ownPicked;
      upBtn.disabled = !editable || !ownPicked;
      downBtn.disabled = !editable || !ownPicked;
      savePalBtn.disabled = !ownPicked;
      unlinkBtn.disabled = !editable || !ownPicked;
      savePalPosBtn.disabled = !ownPicked;
    }

    if (swatchPanel) swatchPanel.load(state.extra);
    if (iconPanel) iconPanel.load(state.extra);

    if (state.scopes) {
      scopeRadios.copies.label.textContent = `All copies (${state.copyCount} on this map)`;
      for (const [k, r] of Object.entries(scopeRadios)) {
        r.set(state.scope === k);
      }
      tagsLabel.textContent = state.chosenTagNames || "(none chosen)";
    }

    noteEl.textContent = state.photoNote || "";
    noteEl.classList.toggle("hx-hidden", !state.photoNote);

    if (opts.onTitle) opts.onTitle(state.title);
    loadProps();
    drawCanvas();
    if (opts.onLayout) opts.onLayout();
  };

  // Dragging on the canvas is drawn here alone, as the image handles are
  // (imagehandles.js): the engine starts the drag (editor.press, one undo step begun)
  // and hears of it again at the drop (editor.drag_end with the last place). Each step
  // moves, scales and turns what the press reply sent, the held layer's drawing and its
  // handles, from where it started to where the pointer has it now.
  const dragView = (base) => {
    const st = drag.start;
    const cur = Object.assign({}, st, drag.props);
    const k = cur.scale / st.scale;
    const turn = ((cur.rotation - st.rotation) * Math.PI) / 180;
    const cos = Math.cos(turn) * k, sin = Math.sin(turn) * k;
    // The same move, scale and turn in hex radii (the drawings) and in canvas pixels.
    const inHex = (px, py) => [cur.x + cos * (px - st.x) - sin * (py - st.y),
      cur.y + sin * (px - st.x) + cos * (py - st.y)];
    const c = (base.canvasSize || 430) / 2, r = drag.r;
    const inPx = ([px, py]) => {
      const [hx, hy] = inHex((px - c) / r, (py - c) / r);
      return [c + hx * r, c + hy * r];
    };
    const flat = (pts) => {
      const out = new Array(pts.length);
      for (let i = 0; i < pts.length; i += 2) [out[i], out[i + 1]] = inHex(pts[i], pts[i + 1]);
      return out;
    };
    // How far the drawing reaches from the hex's centre, kept generous.
    const reach = (d) => Math.abs(cur.x) + Math.abs(cur.y)
      + k * ((d.r || 1) + Math.abs(st.x) + Math.abs(st.y));
    const moved = (d) => {
      if (!d) return d;
      if (d.k === "g") {
        const out = Object.assign({}, d, { c: d.c.map(flat), ow: (d.ow || 0) * k });
        out.r = reach(d);
        if (d.sc) {
          // A drop shadow is the shape put off by a fixed step, never turned or scaled.
          const ox = d.sc[0][0] - d.c[0][0], oy = d.sc[0][1] - d.c[0][1];
          out.sc = out.c.map((pts) => pts.map((v, i) => v + (i % 2 ? oy : ox)));
        }
        return out;
      }
      if (d.k === "p") {
        return Object.assign({}, d, { m: d.m.map(([pts, closed, filled]) => [flat(pts), closed, filled]),
          w: d.w * k });
      }
      // Text and pictures: their centre, size and turn.
      const [x, y] = inHex(d.x, d.y);
      return Object.assign({}, d, { x, y, s: d.s * k, rot: (d.rot || 0) + (cur.rotation - st.rotation),
        r: reach(d) });
    };
    const view = Object.assign({}, base);
    view.layers = base.layers.map((l) => {
      if (l.id !== drag.id || l.kind !== "own") return l;
      return Object.assign({}, l, {
        def: moved(drag.def || l.def),
        rawDef: moved(l.rawDef),
        unclippedR: l.unclippedR == null ? l.unclippedR
          : Math.hypot(cur.x, cur.y) + (l.unclippedR - Math.hypot(st.x, st.y)) * k,
      });
    });
    const held = base.layers.find((l) => l.id === drag.id);
    if (held && held.kind === "photo" && base.photo) {
      view.photo = Object.assign({}, base.photo, { x: cur.x, y: cur.y, scale: base.photo.scale * k,
        rotation: cur.rotation });
    }
    if (base.handles) {
      // The knob keeps its distance past the top edge: turned with the box, never scaled.
      const box = base.handles.box, knob = base.handles.knob;
      const top = [(box[0][0] + box[1][0]) / 2, (box[0][1] + box[1][1]) / 2];
      const [tx, ty] = inPx(top);
      const dx = knob[0] - top[0], dy = knob[1] - top[1];
      const tc = Math.cos(turn), ts = Math.sin(turn);
      view.handles = Object.assign({}, base.handles, {
        box: box.map(inPx),
        knob: [tx + tc * dx - ts * dy, ty + ts * dx + tc * dy],
      });
    }
    if (base.selected && base.selected.id === drag.id) {
      view.selected = Object.assign({}, base.selected, { x: cur.x, y: cur.y, scale: cur.scale * 100,
        rotation: cur.rotation });
    }
    return view;
  };

  // One step of a drag: the canvas and the number boxes, nothing asked of the engine.
  const dragTo = (x, y, shiftKey) => {
    drag.props = dragPropsFor(drag, x, y, shiftKey);
    state = dragView(drag.base);
    const sel = state.selected;
    if (sel) {
      for (const prop of ["x", "y", "scale", "rotation"]) {
        const rec = spinInputs[prop];
        if (rec && sel[prop] !== undefined) rec.inp.value = rec.fmt(sel[prop]);
      }
    }
    drawCanvas();
  };

  let pendingDrag = null;
  const dragPropsFor = (d, x, y, shiftKey) => {
    const r = d.r || 165;
    if (d.kind === "move") {
      return { x: d.ix + (x - d.x0) / r, y: d.iy + (y - d.y0) / r };
    }
    if (d.kind === "scale") {
      const f = Math.hypot(x - d.ox, y - d.oy) / d.d0;
      return { scale: Math.max(0.05, Math.min(6.0, d.scale0 * f)) };
    }
    let angle = (Math.atan2(y - d.oy, x - d.ox) * 180) / Math.PI + 90;
    if (d.flip_v) angle += 180;
    if (shiftKey) angle = Math.round(angle / 15) * 15;
    return { rotation: ((angle % 360) + 360) % 360 };
  };

  canvas.addEventListener("pointerdown", async (e) => {
    if (e.button !== 0 || closed) return;
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const mySeq = ++seq;
    const pd = { seq: mySeq, moved: null, released: false };
    pendingDrag = pd;
    try { canvas.setPointerCapture(e.pointerId); } catch (_e) {}
    const r = await ctx.ask("editor.press", { sid, x, y });
    if (closed || !r || !r.ok || !r.value || mySeq !== seq) {
      if (pendingDrag === pd) pendingDrag = null;
      return;
    }
    applyState(r.value);
    if (r.value.drag) {
      drag = Object.assign({}, r.value.drag, { base: state, props: null });
      if (pd.moved) dragTo(pd.moved.x, pd.moved.y, pd.moved.shiftKey);
      if (pd.released) {
        pendingDrag = null;
        await endDrag();
      }
    } else if (pendingDrag === pd) {
      pendingDrag = null;
    }
  });

  canvas.addEventListener("pointermove", (e) => {
    if (closed) return;
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    if (drag) {
      dragTo(x, y, e.shiftKey);
    } else if (pendingDrag && !pendingDrag.released) {
      pendingDrag.moved = { x, y, shiftKey: e.shiftKey };
    }
  });

  const endDrag = async () => {
    if (closed) return;
    if (pendingDrag && !drag) {
      pendingDrag.released = true;
      return;
    }
    pendingDrag = null;
    if (!drag) return;
    const props = drag.props;
    drag = null;
    await runOp("editor.drag_end", props ? { props } : {});
  };

  canvas.addEventListener("pointerup", endDrag);
  canvas.addEventListener("pointercancel", endDrag);

  applyState(state);

  const unsubPic = ctx.iconLayer && ctx.iconLayer.onPicture
    ? ctx.iconLayer.onPicture(() => !closed && drawCanvas())
    : null;

  return {
    el: root,
    extraLeft,
    refresh: () => runOp("editor.state"),
    redraw: () => drawCanvas(),
    cleanup: () => {
      if (unsubPic) unsubPic();
      if (swatchPanel && swatchPanel.picker) swatchPanel.picker.close();
      if (iconPanel && iconPanel.picker) iconPanel.picker.close();
    },
    finish: async (ok) => {
      closed = true;
      if (drag) {
        // Closed in the middle of a drag: the icon stays where it was shown.
        const props = drag.props;
        drag = null;
        await ctx.ask("editor.drag_end", props ? { sid, props } : { sid });
      }
      const r = await ctx.ask("editor.close", { sid, ok: !!ok });
      if (swatchPanel && swatchPanel.picker) swatchPanel.picker.close();
      if (iconPanel && iconPanel.picker) iconPanel.picker.close();
      return r && r.ok && r.value ? r.value.result : null;
    },
    getState: () => state,
  };
}

export async function openIconEditor(ctx, openOp, openArgs = {}, opts = {}) {
  const existing = ctx.windows.get("icon-editor");
  if (existing) existing.close();

  const r = await ctx.ask(openOp, openArgs);
  if (!r || !r.ok || !r.value) return null;
  const initData = r.value;

  return ctx.windows.open("icon-editor", () => {
    let core = null;
    let settled = false;
    const isSwatch = initData.extra && initData.extra.mode === "swatch";
    const isIcon = initData.extra && initData.extra.mode === "icon";
    const isCompact = isSwatch || isIcon;
    const win = new ToolWindow(ctx.windows, {
      key: "icon-editor",
      title: initData.title,
      width: 780,
      minWidth: 680,
      place: opts.place || (isCompact ? new Spot(0, 10, "center", "top") : undefined),
      allowModes: initData.allowModes || ["paint", "annotate"],
      cls: "hx-icon-editor-window"
        + (isCompact ? " hx-swatch-editor-window" : "")
        + (initData.finishable ? " hx-draft-editor" : ""),
      onMap: (_m, kind) => {
        if (core && (kind === "snapshot" || kind === "change")) core.refresh();
      },
      onTheme: () => core && core.redraw(),
      onClose: () => {
        if (core) {
          if (!settled) core.finish(false);
          else core.cleanup();
        }
      },
    });

    core = createEditorCore(ctx, initData, {
      onTitle: (t) => win.setTitle(t),
      onLayout: () => win.layout(),
      onMissing: () => { settled = true; win.close(); },
    });
    win.content.appendChild(core.el);
    if (initData.finishable) {
      if (initData.extra && initData.extra.note) {
        const footNote = el("span", "hx-muted hx-small-text hx-ed-foot-note", initData.extra.note);
        win.buttons.appendChild(footNote);
      }
      win.addButton("OK", async () => {
        settled = true;
        const res = await core.finish(true);
        win.close();
        if (opts.onDone) opts.onDone(res);
      }, { main: true, tip: "Keep the changes and close" });
      win.addButton("Cancel", () => win.close(), { tip: "Close without changing anything" });
    } else {
      win.addButton("Close", () => win.close(), { tip: "Close this window" });
    }
    return win;
  });
}

export async function openModalIconEditor(ctx, openOp, openArgs = {}) {
  const r = await ctx.ask(openOp, openArgs);
  if (!r || !r.ok || !r.value) return null;
  const initData = r.value;
  let core = null;
  let result = null;
  const buttons = initData.finishable
    ? [
      { label: "OK", value: true, main: true },
      { label: "Cancel", value: null, cancel: true },
    ]
    : [{ label: "Done", value: true, main: true, cancel: true }];
  const ok = await messageBox(initData.title, "", buttons, {
    cls: "hx-icon-editor-dialog",
    body: () => {
      core = createEditorCore(ctx, initData);
      return { el: core.el, value: () => result };
    },
    before: async () => {
      if (core) result = await core.finish(true);
      return true;
    },
  });
  if (!ok && core) await core.finish(false);
  return ok ? result : null;
}
