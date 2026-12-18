// Non-blocking windows (15.02): one piece built over Floater for every Stage 15 window
// that lets you keep using the map. Kept inside the app window, scrolls when shorter than
// its content, closes on Esc, keeps its place while the app is open, and tracks mode,
// map, settings, theme and key changes.

import { Floater, Spot } from "./floating.js";

export function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

export class WindowManager {
  constructor(frame) {
    this.frame = frame;
    this.openWindows = new Map();   // key -> ToolWindow
    this.places = new Map();        // key -> last Spot dict while the app is open
    window.addEventListener("resize", () => this.relayout());
  }

  get(key) {
    return this.openWindows.get(key) || null;
  }

  // Open one window per key; opening it again brings it to the front.
  open(key, factory) {
    const existing = this.openWindows.get(key);
    if (existing) {
      existing.bringToFront();
      if (existing.onReopen) existing.onReopen();
      return existing;
    }
    const win = factory(this);
    if (!win) return null;
    this.openWindows.set(key, win);
    win.show();
    win.bringToFront();
    return win;
  }

  close(key) {
    const win = this.openWindows.get(key);
    if (win) win.close();
  }

  // Esc closes the topmost open window (returns true if one handled Esc).
  closeTop() {
    let top = null;
    let best = -1;
    for (const win of this.openWindows.values()) {
      const z = Number(win.floater.el.style.zIndex || 200);
      if (z >= best) {
        best = z;
        top = win;
      }
    }
    if (!top) return false;
    top.escape();
    return true;
  }

  setMode(mode) {
    for (const win of [...this.openWindows.values()]) {
      if (win.allowModes && !win.allowModes.includes(mode)) win.requestClose();
      else if (win.onMode) win.onMode(mode);
    }
  }

  notifyMap(m, kind) {
    for (const win of [...this.openWindows.values()]) {
      if (win.onMap) win.onMap(m, kind);
    }
  }

  notifySettings(settings, old) {
    for (const win of [...this.openWindows.values()]) {
      if (win.onSettings) win.onSettings(settings, old);
    }
  }

  notifyTheme(theme) {
    for (const win of [...this.openWindows.values()]) {
      if (win.onTheme) win.onTheme(theme);
    }
  }

  notifyKeys(keys) {
    for (const win of [...this.openWindows.values()]) {
      if (win.onKeys) win.onKeys(keys);
    }
  }

  relayout() {
    for (const win of this.openWindows.values()) win.floater.layout();
  }
}

export class ToolWindow {
  constructor(manager, opts) {
    this.manager = manager;
    this.frame = manager.frame;
    this.key = opts.key;
    this.allowModes = opts.allowModes || null;
    this.onClose = opts.onClose || null;
    this.onBeforeClose = opts.onBeforeClose || null;
    this.onEscape = opts.onEscape || null;
    this.onReopen = opts.onReopen || null;
    this.onMap = opts.onMap || null;
    this.onSettings = opts.onSettings || null;
    this.onTheme = opts.onTheme || null;
    this.onKeys = opts.onKeys || null;
    this.onMode = opts.onMode || null;

    this.floater = new Floater(this.frame, opts.key, opts.title, {
      inApp: true,
      rawTitle: true,
      width: opts.width || null,
      place: opts.place || new Spot(0, 36, "center", "top"),
      resizable: !!opts.resizable,
      onClose: () => this.requestClose(),
      onStash: false,
      spot: () => manager.places.get(opts.key) || null,
      save: (d) => manager.places.set(opts.key, d),
    });
    if (opts.minWidth) this.floater.minWidth = opts.minWidth;
    this.floater.el.classList.add("hx-window");
    if (opts.cls) {
      for (const c of opts.cls.split(/\s+/).filter(Boolean)) this.floater.el.classList.add(c);
    }
    this.floater.el.addEventListener("pointerdown", () => this.bringToFront(), true);

    this.content = el("div", "hx-window-content");
    this.buttons = el("div", "hx-window-buttons");
    this.floater.body.append(this.content, this.buttons);
  }

  addButton(label, onClick, { main = false, tip = null, cls = "" } = {}) {
    const b = el("button", "hx-button" + (main ? " hx-main" : "") + (cls ? ` ${cls}` : ""), label);
    b.type = "button";
    b.addEventListener("click", () => onClick());
    if (tip) this.frame.tips.add(b, tip);
    this.buttons.appendChild(b);
    return b;
  }

  setTitle(text) {
    this.floater.header.querySelector(".hx-float-title").textContent = text;
  }

  show() {
    this.floater.show();
  }

  bringToFront() {
    this.floater.raise();
  }

  layout() {
    this.floater.layout();
  }

  escape() {
    if (this.onEscape) return this.onEscape();
    return this.requestClose();
  }

  requestClose() {
    if (this.onBeforeClose) return this.onBeforeClose();
    this.close();
    return true;
  }

  close() {
    if (this.floater.spot) this.floater.save();
    this.floater.hide();
    this.floater.el.remove();
    const i = this.frame.floaters.indexOf(this.floater);
    if (i >= 0) this.frame.floaters.splice(i, 1);
    if (this.manager.openWindows.get(this.key) === this) {
      this.manager.openWindows.delete(this.key);
    }
    if (this.onClose) this.onClose();
  }
}
