// View > Elevation Shading... (15.04), as the old screen's (legacy_ui/shading_panel.py):
// Show elevation shading, the light picker (click, drag, A/D or Southpaw K/;), shadow
// width, Obstructed View shading? (Same as elevation / Unique with its own picker and
// width), and the 19-hex preview drawn with the engine's shadows.band_shapes.

import { ToolWindow } from "./windows.js";
import { follow } from "./floating.js";
import { specOf } from "./keys.js";

const PICKER_SIZE = 140;
const HEX_RADIUS = 34;
const SUN_RING = 54;
const SUN_R = 7;
const RAYS_R = 12;
const MIDDLE_RATIO = 0.5;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function cssVar(name, fallback) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

// 13-spot hexagonal light picker.
class LightPicker {
  constructor(frame, onChange) {
    this.frame = frame;
    this.onChange = onChange;
    this.light = 0;
    this.enabled = true;
    this.spots = [];
    this.hexCorners = [];
    this.stepKeys = ["a", "d"];

    const c = this.el = document.createElement("canvas");
    c.className = "hx-light-picker";
    c.tabIndex = 0;
    c.setAttribute("role", "slider");
    c.style.width = `${PICKER_SIZE}px`;
    c.style.height = `${PICKER_SIZE}px`;
    c.addEventListener("pointerdown", (e) => this.press(e));
    c.addEventListener("focus", () => this.draw());
    c.addEventListener("blur", () => this.draw());
    // Step counterclockwise / clockwise when focused, before global shortcuts run.
    c.hxKey = (e) => {
      if (!this.enabled) return false;
      const spec = specOf(e);
      if (spec !== this.stepKeys[0] && spec !== this.stepKeys[1]) return false;
      const delta = spec === this.stepKeys[1] ? 1 : -1;
      const next = this.light === "above" ? 0 : (this.light + delta + 12) % 12;
      this.pick(next);
      return true;
    };
  }

  setData({ spots, hexCorners, stepKeys }) {
    this.spots = spots;
    this.hexCorners = hexCorners;
    this.stepKeys = stepKeys;
    this.draw();
  }

  setLight(light) {
    this.light = this.spots.some((s) => s.light === light) ? light : 0;
    this.draw();
  }

  setEnabled(on) {
    this.enabled = !!on;
    this.el.tabIndex = this.enabled ? 0 : -1;
    this.el.classList.toggle("hx-disabled", !this.enabled);
    this.draw();
  }

  spotAt(clientX, clientY) {
    const r = this.el.getBoundingClientRect();
    const m = PICKER_SIZE / 2;
    const dx = clientX - r.left - m;
    const dy = clientY - r.top - m;
    if (Math.hypot(dx, dy) < HEX_RADIUS * MIDDLE_RATIO) return "above";
    return ((Math.round((Math.atan2(dx, -dy) * 180 / Math.PI) / 30) % 12) + 12) % 12;
  }

  press(e) {
    if (e.button !== 0 || !this.enabled) return;
    e.preventDefault();
    this.el.focus();
    this.pick(this.spotAt(e.clientX, e.clientY));
    follow(e, (ev) => this.pick(this.spotAt(ev.clientX, ev.clientY)), () => {});
  }

  pick(light) {
    if (!this.enabled || light === this.light) return;
    this.light = light;
    this.draw();
    this.onChange(light);
  }

  draw() {
    const c = this.el;
    const dpr = window.devicePixelRatio || 1;
    const pw = Math.round(PICKER_SIZE * dpr);
    if (c.width !== pw || c.height !== pw) {
      c.width = pw;
      c.height = pw;
    }
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, PICKER_SIZE, PICKER_SIZE);
    if (!this.hexCorners.length) return;

    const m = PICKER_SIZE / 2;
    const field = cssVar("--hx-fields", "#252a33");
    const line = this.enabled ? cssVar("--hx-muted", "#8b93a3") : cssVar("--hx-disabled", "#555c69");
    const lit = this.enabled ? cssVar("--hx-accent", "#5b8cff") : cssVar("--hx-disabled", "#555c69");

    // Outer hexagon
    g.beginPath();
    this.hexCorners.forEach(([dx, dy], i) => {
      const x = m + dx * HEX_RADIUS, y = m + dy * HEX_RADIUS;
      if (i) g.lineTo(x, y);
      else g.moveTo(x, y);
    });
    g.closePath();
    g.fillStyle = field;
    g.fill();
    g.lineWidth = 2;
    g.strokeStyle = line;
    g.stroke();

    // 13 dots
    g.fillStyle = line;
    for (const s of this.spots) {
      g.beginPath();
      g.arc(m + s.x * HEX_RADIUS, m + s.y * HEX_RADIUS, 2, 0, 2 * Math.PI);
      g.fill();
    }

    const cur = this.spots.find((s) => s.light === this.light);
    if (!cur) return;
    if (cur.light === "above") {
      this.drawSun(g, m, m, lit);
      return;
    }
    if (cur.corner) {
      g.fillStyle = lit;
      g.beginPath();
      g.arc(m + cur.x * HEX_RADIUS, m + cur.y * HEX_RADIUS, 5, 0, 2 * Math.PI);
      g.fill();
    } else {
      const prev = this.spots.find((s) => s.light === (cur.light + 11) % 12);
      const next = this.spots.find((s) => s.light === (cur.light + 1) % 12);
      if (prev && next) {
        g.strokeStyle = lit;
        g.lineWidth = 4;
        g.lineCap = "round";
        g.beginPath();
        g.moveTo(m + prev.x * HEX_RADIUS, m + prev.y * HEX_RADIUS);
        g.lineTo(m + next.x * HEX_RADIUS, m + next.y * HEX_RADIUS);
        g.stroke();
      }
    }
    this.drawSun(g, m + cur.vx * SUN_RING, m + cur.vy * SUN_RING, lit);
  }

  drawSun(g, x, y, color) {
    const inner = SUN_R + 3;
    g.strokeStyle = color;
    g.fillStyle = color;
    g.lineWidth = 2;
    g.lineCap = "round";
    for (let k = 0; k < 8; k++) {
      const a = (45 * k * Math.PI) / 180;
      const ca = Math.cos(a), sa = Math.sin(a);
      g.beginPath();
      g.moveTo(x + ca * inner, y + sa * inner);
      g.lineTo(x + ca * RAYS_R, y + sa * RAYS_R);
      g.stroke();
    }
    g.beginPath();
    g.arc(x, y, SUN_R, 0, 2 * Math.PI);
    g.fill();
  }
}

export function openShading(ctx) {
  return ctx.windows.open("elevation-shading", () => {
    const frame = ctx.frame;
    let state = null;
    let local = {};
    let inFlight = false;
    let queued = null;

    const win = new ToolWindow(ctx.windows, {
      key: "elevation-shading", title: "Elevation Shading", cls: "hx-shading-window",
      onMap: (_m, kind) => { if (kind === "snapshot") loadState(); },
      onSettings: () => syncFromSettings(),
      onTheme: () => redrawAll(),
      onKeys: () => loadState(),
    });

    const cols = el("div", "hx-shading-cols");
    const left = el("div", "hx-shading-left");
    const right = el("div", "hx-shading-right");
    cols.append(left, right);
    win.content.appendChild(cols);

    const setDisabled = (btn, off) => {
      btn.disabled = !!off;
      btn.classList.toggle("hx-disabled", !!off);
    };

    // Show elevation shading
    const showBox = frame.checkbox("Show elevation shading", () => {
      sendSetting("elevation_shading", !local.elevation_shading);
    });
    frame.tips.add(showBox.el,
      "Drop shadows where the ground drops, on the map, in Showcase and in exports (View > Elevation Shading too)");

    const lightLabel = el("div", "hx-shading-light-label");
    frame.tips.add(lightLabel, "Where the light comes from");

    const picker = new LightPicker(frame, (v) => sendSetting("shadow_light", v));
    frame.tips.add(picker.el, () => {
      const keys = state ? state.pickerKeys.text : "A and D";
      return `Where the light comes from: click a side, a corner or the middle, or drag the sun there; ${keys} step it round`;
    });

    const widthLabel = el("div", "hx-shading-sub", "Shadow width");
    frame.tips.add(widthLabel, "How wide the shadows are");
    const mkWidthRadios = (settingKey, whose) => {
      const items = [];
      for (const [text, val, tip] of [
        ["Grows with the drop", "grows", `Shadows${whose} widen where the ground drops further`],
        ["Same everywhere", "same", `Every shadow${whose} as wide`],
      ]) {
        const r = frame.radio(text, () => sendSetting(settingKey, val));
        r.el.dataset.width = val;
        frame.tips.add(r.el, tip);
        items.push([val, r]);
      }
      return items;
    };
    const widthRadios = mkWidthRadios("shadow_width", "");

    const divider = el("div", "hx-rule hx-shading-sep");

    const treesBox = frame.checkbox("Obstructed View shading?", () => {
      sendSetting("tree_shadows", !local.tree_shadows);
    });
    frame.tips.add(treesBox.el,
      "Hexes whose Obstructed View? is Yes (forests and the like) stand half a level higher, so they cast shadows");

    const kindRow = el("div", "hx-shading-kinds");
    const sameKind = frame.radio("Same as elevation", () => sendSetting("tree_shading", "same"));
    const uniqueKind = frame.radio("Unique", () => sendSetting("tree_shading", "unique"));
    frame.tips.add(sameKind.el, "Shadows of Obstructed View? hexes take the light and width above");
    frame.tips.add(uniqueKind.el, "Shadows of Obstructed View? hexes take a light and width of their own");
    kindRow.append(sameKind.el, uniqueKind.el);

    const uniqueBox = el("div", "hx-shading-unique");
    const treeLabel = el("div", "hx-shading-light-label");
    frame.tips.add(treeLabel, "Where the light for the shadows of Obstructed View? hexes comes from");
    const treePicker = new LightPicker(frame, (v) => sendSetting("tree_light", v));
    frame.tips.add(treePicker.el, () => {
      const keys = state ? state.pickerKeys.text : "A and D";
      return `Where the light for the shadows of Obstructed View? hexes comes from: click a side, a corner or the middle, or drag the sun there; ${keys} step it round`;
    });
    const treeWidthLabel = el("div", "hx-shading-sub", "Shadow width");
    frame.tips.add(treeWidthLabel, "How wide the shadows of Obstructed View? hexes are");
    const treeWidthRadios = mkWidthRadios("tree_width", " of Obstructed View? hexes");
    uniqueBox.append(treeLabel, treePicker.el, treeWidthLabel,
      treeWidthRadios[0][1].el, treeWidthRadios[1][1].el);

    left.append(showBox.el, lightLabel, picker.el, widthLabel,
      widthRadios[0][1].el, widthRadios[1][1].el, divider,
      treesBox.el, kindRow, uniqueBox);

    const preview = el("canvas", "hx-shading-preview");
    frame.tips.add(preview,
      "Meadow, forest, hills, mountain and high peaks, shaded as these settings shade the map");
    right.appendChild(preview);

    win.addButton("Close", () => win.close(), { tip: "Close this window: what you chose is kept" });

    const lightName = (v) => {
      if (!state) return "";
      const found = state.spots.find((s) => s.light === v);
      return found ? found.name : "";
    };

    const drawPreview = () => {
      if (!state || !state.preview) return;
      const pv = state.preview;
      const dpr = window.devicePixelRatio || 1;
      preview.style.width = `${pv.width}px`;
      preview.style.height = `${pv.height}px`;
      const pw = Math.round(pv.width * dpr), ph = Math.round(pv.height * dpr);
      if (preview.width !== pw || preview.height !== ph) {
        preview.width = pw;
        preview.height = ph;
      }
      const g = preview.getContext("2d");
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      const mapBg = cssVar("--hx-map", "#0d0f13");
      g.fillStyle = mapBg;
      g.fillRect(0, 0, pv.width, pv.height);
      for (const h of pv.hexes) {
        g.beginPath();
        h.pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
        g.closePath();
        g.fillStyle = h.color;
        g.fill();
        g.lineWidth = 2;
        g.strokeStyle = mapBg;
        g.stroke();
      }
      for (const s of pv.shadows) {
        g.beginPath();
        s.pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
        g.closePath();
        g.fillStyle = s.color;
        g.fill();
      }
    };

    const render = () => {
      if (!state) return;
      const on = !!local.elevation_shading;
      const trees = !!local.tree_shadows;
      const unique = trees && local.tree_shading === "unique";

      showBox.set(on);
      const sl = local.shadow_light ?? 0;
      lightLabel.textContent = lightName(sl);
      picker.setLight(sl);
      picker.setEnabled(on);
      const sw = local.shadow_width === "same" ? "same" : "grows";
      for (const [val, r] of widthRadios) {
        r.set(val === sw);
        setDisabled(r.el, !on);
      }

      treesBox.set(trees);
      setDisabled(treesBox.el, !on);
      kindRow.classList.toggle("hx-hidden", !trees);
      sameKind.set(!unique);
      uniqueKind.set(unique);
      setDisabled(sameKind.el, !on);
      setDisabled(uniqueKind.el, !on);

      uniqueBox.classList.toggle("hx-hidden", !unique);
      const tl = local.tree_light ?? sl;
      treeLabel.textContent = lightName(tl);
      treePicker.setLight(tl);
      treePicker.setEnabled(on);
      const tw = local.tree_width === "same" ? "same" : "grows";
      for (const [val, r] of treeWidthRadios) {
        r.set(val === tw);
        setDisabled(r.el, !on);
      }

      drawPreview();
      win.layout();
    };

    const redrawAll = () => {
      picker.draw();
      treePicker.draw();
      drawPreview();
    };

    // Coalesce rapid updates (e.g. dragging the sun) so only the latest place is sent.
    const sendSetting = (key, value) => {
      local[key] = value;
      render();
      queued = { key, value };
      if (!inFlight) flush();
    };

    const flush = async () => {
      if (inFlight || !queued) return;
      inFlight = true;
      while (queued) {
        const next = queued;
        queued = null;
        const r = await ctx.ask("shading.set", next);
        if (r && r.ok && r.value && state) {
          state.preview = r.value.preview;
          drawPreview();
        }
      }
      inFlight = false;
    };

    const syncFromSettings = () => {
      if (!state || inFlight || queued) return;
      const s = ctx.settings();
      let changed = false;
      for (const k of Object.keys(local)) {
        if (s[k] !== undefined && s[k] !== local[k]) {
          local[k] = s[k];
          changed = true;
        }
      }
      if (changed) loadState();
    };

    const loadState = async () => {
      const r = await ctx.ask("shading.state");
      if (!r || !r.ok || !r.value) return;
      state = r.value;
      if (!inFlight && !queued) local = Object.assign({}, state.settings);
      const pdata = { spots: state.spots, hexCorners: state.hexCorners, stepKeys: state.pickerKeys.specs };
      picker.setData(pdata);
      treePicker.setData(pdata);
      render();
    };

    loadState();
    return win;
  });
}
