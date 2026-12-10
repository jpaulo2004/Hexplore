// The side panels and the stash (12.10), as the old screen's (legacy_ui/widgets.SidePanel and
// Divider, legacy_ui/stash.py).
//
// A side panel has its content, a border, and a slim strip on the map's side with a
// chevron that folds and unfolds it. Its width stays whatever it shows; the divider
// beside it sets it (dragged, the map takes the rest and keeps at least 240 px), and it
// is remembered ("left_width", in px at 100%, shared with the old screen). The left
// panel holds the docked hover window (12.14) and, at its top, the stash buttons; the
// right panel (Hex details) comes in Stage 14 and is built from the same piece.
//
// Stash: a panel put away leaves a small square button with its symbol (its name as a
// tooltip) at the top of the left panel, or down its strip while the panel is folded;
// clicking it brings the panel back as it was. Which are stashed is remembered
// ("stashed", oldest first, shared with the old screen: the keys of panels this screen
// doesn't have are kept as they are).

import { uiIcon, setIcon } from "./uiicons.js";
import { follow } from "./floating.js";

export const PANEL_WIDTHS = { left: 345, right: 305 };
export const MIN_PANEL_WIDTHS = { left: 200, right: 180 };
export const MAX_PANEL_WIDTH = 1200;
export const MIN_MAP_WIDTH = 240;
const PER_ROW = 8;
const STASH_ICONS = new Set(["hover", "layers", "levels", "find", "grid", "icons", "overlays",
  "priority", "scales", "tags", "view", "details"]);

export class SidePanel {
  constructor(frame, side, onToggle) {
    this.frame = frame;
    this.side = side;
    this.onToggle = onToggle;
    this.collapsed = false;
    const el = this.el = document.createElement("div");
    el.className = `hx-side hx-side-${side}`;
    this.column = document.createElement("div");
    this.column.className = "hx-side-column";
    this.top = document.createElement("div");
    this.top.className = "hx-side-top";
    this.body = document.createElement("div");
    this.body.className = "hx-side-body";
    this.column.append(this.top, this.body);
    this.border = document.createElement("div");
    this.border.className = "hx-side-border";
    this.strip = document.createElement("div");
    this.strip.className = "hx-side-strip";
    this.chevron = uiIcon(this.chevronId());
    this.chevron.classList.add("hx-side-chevron");
    this.stripItems = document.createElement("div");
    this.stripItems.className = "hx-side-strip-items";
    this.strip.append(this.chevron, this.stripItems);
    this.strip.addEventListener("click", (e) => {
      if (!e.target.closest("button")) this.toggle();
    });
    if (side === "left") el.append(this.column, this.border, this.strip);
    else el.append(this.strip, this.border, this.column);
    this.divider = new Divider(frame, this);
  }

  chevronId() {
    // Open, it points to its side (folds it away); folded, toward the map.
    const toSide = this.side === "left" ? "left" : "right";
    const away = this.side === "left" ? "right" : "left";
    return `chevron-${this.collapsed ? away : toSide}`;
  }

  setWidth(w) {
    this.column.style.width = `${Math.round(w)}px`;
  }

  width() {
    return parseFloat(this.column.style.width) || PANEL_WIDTHS[this.side];
  }

  toggle() {
    this.setCollapsed(!this.collapsed);
    this.onToggle(this.collapsed);
  }

  setCollapsed(collapsed) {
    this.collapsed = collapsed;
    this.el.classList.toggle("hx-collapsed", collapsed);
    this.divider.el.classList.toggle("hx-hidden", collapsed);
    setIcon(this.chevron, this.chevronId());
  }
}

// The slim upright bar between a side panel and the map: drag it sideways.
export class Divider {
  constructor(frame, panel) {
    this.frame = frame;
    this.panel = panel;
    const el = this.el = document.createElement("div");
    el.className = "hx-divider";
    const line = document.createElement("div");
    line.className = "hx-divider-line";
    el.appendChild(line);
    this.from = null;
    el.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      this.from = [e.clientX, panel.width()];
      el.classList.add("hx-dragging");
      follow(e, (ev) => {
        const dx = ev.clientX - this.from[0];
        this.frame.dragPanel(panel, this.from[1] + (panel.side === "left" ? dx : -dx));
      }, () => {
        this.from = null;
        el.classList.remove("hx-dragging");
        this.frame.dropPanel(panel);
      });
    });
  }
}

export class Stash {
  constructor(frame) {
    this.frame = frame;
    this.items = new Map();   // key -> {key, name, symbol, hide, show}
    this.row = document.createElement("div");
    this.row.className = "hx-stash-row";
    this.column = document.createElement("div");
    this.column.className = "hx-stash-column";
    frame.left.top.appendChild(this.row);
    frame.left.stripItems.appendChild(this.column);
  }

  stashed() {
    const saved = this.frame.settings().stashed;
    return Array.isArray(saved) ? saved.filter((k) => typeof k === "string") : [];
  }

  add(key, name, symbol, hide, show) {
    this.items.set(key, { key, name, symbol, hide, show });
  }

  isStashed(key) {
    return this.stashed().includes(key);
  }

  // Put a panel away; unless quiet, the status bar says where its button went.
  stash(key, quiet = false) {
    const item = this.items.get(key);
    const list = this.stashed();
    if (!item || list.includes(key)) return;
    list.push(key);
    this.save(list);
    item.hide();
    this.refresh(list);
    if (!quiet) {
      this.frame.flash(`${item.name} is stashed. Its button at the top of the left panel brings it back.`);
    }
  }

  unstash(key) {
    const list = this.stashed();
    if (!list.includes(key)) return;
    list.splice(list.indexOf(key), 1);
    this.save(list);
    const item = this.items.get(key);
    if (item) item.show();
    this.refresh(list);
  }

  save(list) {
    this.frame.setSetting("stashed", list);
  }

  // Put the buttons where the left panel shows them.
  refresh(list = this.stashed()) {
    const keys = list.filter((k) => this.items.has(k));
    const holder = this.frame.left.collapsed ? this.column : this.row;
    this.row.replaceChildren();
    this.column.replaceChildren();
    keys.forEach((key, i) => {
      const item = this.items.get(key);
      const b = document.createElement("button");
      b.type = "button";
      b.className = "hx-stash-button";
      b.dataset.stash = key;
      const sym = item.symbol === "card" ? "details" : item.symbol;
      b.appendChild(uiIcon(STASH_ICONS.has(sym) ? `stash-${sym}` : "stash-square", { second: true }));
      b.addEventListener("click", () => this.unstash(key));
      this.frame.tips.add(b, `${item.name} (stashed): click to bring it back`);
      if (holder === this.row) {
        b.style.gridRow = String(Math.floor(i / PER_ROW) + 1);
        b.style.gridColumn = String((i % PER_ROW) + 1);
      }
      holder.appendChild(b);
    });
    this.row.classList.toggle("hx-hidden", !(keys.length && holder === this.row));
    this.column.classList.toggle("hx-hidden", !(keys.length && holder === this.column));
  }
}

// A titled block in the left panel (legacy_ui/widgets.Section): a click on its header folds it
// ("collapsed_sections", by title, shared with the old screen); its stash button puts it
// away (stash key "section:<title>", as the old screen's).
export class Section {
  constructor(frame, title, symbol, ctx) {
    this.frame = frame;
    this.title = title;
    this.key = `section:${title}`;
    this.ctx = ctx;   // {settings(), setSetting(k, v)}
    const el = this.el = document.createElement("div");
    el.className = "hx-section";
    el.dataset.section = title;
    const head = document.createElement("div");
    head.className = "hx-section-head";
    this.chevron = uiIcon("chevron-down-10");
    const name = document.createElement("span");
    name.className = "hx-section-title";
    name.textContent = title.toUpperCase();
    const tools = document.createElement("span");
    tools.className = "hx-section-tools";
    const stash = document.createElement("button");
    stash.type = "button";
    stash.className = "hx-symbol";
    stash.dataset.tool = "stash";
    stash.appendChild(uiIcon("stash", { second: true }));
    stash.addEventListener("click", () => frame.stash.stash(this.key));
    frame.tips.add(stash, "Stash: hide it, with a button at the top of the left panel to bring it back");
    tools.appendChild(stash);
    head.append(this.chevron, name, tools);
    head.addEventListener("click", (e) => {
      if (!e.target.closest("button")) this.toggle();
    });
    frame.tips.add(head, "Click to fold or unfold it");
    this.body = document.createElement("div");
    this.body.className = "hx-section-body";
    el.append(head, this.body);
    frame.left.body.appendChild(el);
    frame.stash.add(this.key, title, symbol, () => this.place(), () => this.place());
  }

  folded() {
    const c = this.ctx.settings().collapsed_sections;
    return Array.isArray(c) && c.includes(this.title);
  }

  toggle() {
    const c = Array.isArray(this.ctx.settings().collapsed_sections)
      ? [...this.ctx.settings().collapsed_sections] : [];
    const i = c.indexOf(this.title);
    if (i >= 0) c.splice(i, 1);
    else c.push(this.title);
    this.ctx.setSetting("collapsed_sections", c);
    this.place();
  }

  place() {
    this.el.classList.toggle("hx-hidden", this.frame.stash.isStashed(this.key));
    const f = this.folded();
    this.body.classList.toggle("hx-hidden", f);
    setIcon(this.chevron, f ? "chevron-right-10" : "chevron-down-10");
  }
}

// A small hexagon outlined in a color: a legend beside a checkbox (widgets.legend_hex).
export function legendHex(color, size = 16) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("width", String(size));
  svg.setAttribute("height", String(size));
  svg.classList.add("hx-legend");
  const r = size * 0.42, c = size / 2;
  const pts = [];
  for (let i = 0; i < 6; i++) {
    const a = (60 * i - 30) * Math.PI / 180;
    pts.push(`${(c + r * Math.cos(a)).toFixed(2)},${(c + r * Math.sin(a)).toFixed(2)}`);
  }
  const poly = document.createElementNS(ns, "polygon");
  poly.setAttribute("points", pts.join(" "));
  poly.setAttribute("fill", "none");
  poly.setAttribute("stroke", color);
  poly.setAttribute("stroke-width", "2");
  svg.appendChild(poly);
  return svg;
}
