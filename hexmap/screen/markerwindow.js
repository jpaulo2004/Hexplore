// The marker window (13.06), as the old screen's MarkerDialog (7.18): a portal marker's
// shape (the starter icon shapes) and color, with a preview on a hex; for the marker new
// portals get, also "Random hues". The Portal Tool's Marker chip opens it for the
// default marker ("Default portal marker"); Hex details' Marker... (Stage 14) opens it
// for one portal ("Portal marker", its way, no Random hues). Drawn by the screen in the
// theme, in a question box (dialogs.js); the words, the shapes and the marker's look
// come from the engine (the preview asks `marker.look`, one copy of the shapes).
//
// markerWindow(ctx, opts) gives {shape, color} (and `random` when opts.random isn't
// null), or null for Cancel. ctx: {link, iconLayer, menus, emptyColor()};
// opts: {title, note, words, shapes: [[key, label]], shape, color, way, random}.

import { messageBox } from "./dialogs.js";
import { chipIcons, hexPath } from "./swatches.js";
import { uiIcon, setIcon } from "./uiicons.js";

export const PREVIEW = 56;   // px, the preview's square (MarkerDialog's)

export function markerWindow(ctx, opts) {
  const words = opts.words;
  const shapes = opts.shapes;
  const labels = new Map(shapes);
  let shape = labels.has(opts.shape) ? opts.shape : shapes[0][0];
  let color = opts.color;
  let random = opts.random === null || opts.random === undefined ? null : !!opts.random;
  const way = opts.way || "both";
  let asked = 0;

  const body = () => {
    const g = document.createElement("div");
    g.className = "hx-marker-grid";
    const label = (text) => {
      const l = document.createElement("div");
      l.className = "hx-marker-label";
      l.textContent = text;
      return l;
    };
    // Shape: a dropdown of the shapes (the strips' palette picker's look).
    const combo = document.createElement("button");
    combo.type = "button";
    combo.className = "hx-combo hx-dialog-control hx-marker-shape";
    const comboText = document.createElement("span");
    comboText.className = "hx-combo-text";
    combo.append(comboText, uiIcon("ttk-combo-arrow"));
    combo.addEventListener("click", () => {
      const r = combo.getBoundingClientRect();
      ctx.menus.popup(shapes.map(([k, text]) => ({
        label: text, radio: () => k === shape,
        run: () => { shape = k; show(); },
      })), r.left, r.bottom, null);
    });
    // Color: Choose... (the browser's color chooser) and the color's code.
    const colorRow = document.createElement("div");
    colorRow.className = "hx-marker-color";
    const choose = document.createElement("button");
    choose.type = "button";
    choose.className = "hx-button hx-small hx-dialog-control";
    choose.textContent = words.choose;
    const picker = document.createElement("input");
    picker.type = "color";
    picker.className = "hx-marker-picker";
    picker.title = words.chooser;
    picker.addEventListener("input", () => { color = picker.value; show(); });
    picker.addEventListener("change", () => { color = picker.value; show(); });
    choose.addEventListener("click", () => {
      picker.value = color;
      picker.click();
    });
    const code = document.createElement("span");
    code.className = "hx-marker-code";
    colorRow.append(choose, code, picker);
    // The preview: the marker on a hex.
    const dpr = window.devicePixelRatio || 1;
    const preview = document.createElement("canvas");
    preview.className = "hx-marker-preview";
    preview.width = preview.height = Math.round(PREVIEW * dpr);
    preview.style.width = preview.style.height = `${PREVIEW}px`;
    g.append(label(words.shape), combo, preview, label(words.color), colorRow);
    // Random hues (the default marker only).
    let box = null;
    if (random !== null) {
      box = document.createElement("button");
      box.type = "button";
      box.className = "hx-check hx-dialog-check hx-marker-random";
      box.setAttribute("role", "checkbox");
      const icon = uiIcon("ttk-check");
      const text = document.createElement("span");
      text.textContent = words.random;
      box.append(icon, text);
      box.addEventListener("click", () => { random = !random; show(); });
      box.setIcon = () => {
        box.setAttribute("aria-checked", random ? "true" : "false");
        setIcon(icon, random ? "ttk-check-on" : "ttk-check");
      };
      g.appendChild(box);
    }
    if (opts.note) {
      const n = document.createElement("div");
      n.className = "hx-marker-note";
      n.textContent = opts.note;
      g.appendChild(n);
    }
    const draw = (id, def) => {
      ctx.iconLayer.table.set(id, def);
      const c = preview.getContext("2d");
      c.setTransform(dpr, 0, 0, dpr, 0, 0);
      c.clearRect(0, 0, PREVIEW, PREVIEW);
      hexPath(c, PREVIEW / 2, PREVIEW / 2, PREVIEW * 0.46);
      c.fillStyle = ctx.emptyColor();
      c.fill();
      chipIcons(ctx.iconLayer, c, [[id, null]], PREVIEW / 2, PREVIEW / 2, PREVIEW * 0.46, dpr);
    };
    const show = () => {
      comboText.textContent = labels.get(shape);
      code.textContent = random ? words.newHue : color;
      if (box) box.setIcon();
      const n = ++asked;
      ctx.link.request("marker.look", { shape, color, way }).then((r) => {
        if (n === asked && r && r.ok && r.value) draw(r.value.id, r.value.def);
      }).catch(() => {});
    };
    show();
    g.markerState = () => ({ shape, color, random });
    return {
      el: g,
      value: () => (random === null ? { shape, color } : { shape, color, random }),
    };
  };

  return messageBox(opts.title, "", [
    { label: "OK", value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], { body });
}
