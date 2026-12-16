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
import { PopOut, POPOUT_TIP } from "./popout.js";

export const STASH_TIP = "Stash: hide it, with a button at the top of the left panel to bring it back";
export const SECTION_HEAD_TIP = "Click to fold or unfold it; drag it up or down to move it";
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
    this.items = new Map();   // key -> {key, name, symbol, hide, show, modes}
    this.tray = null;         // the Stashed tray over the map (Annotate, Showcase: 14.09)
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

  // `modes`: the modes the panel belongs to (null: every one); its button shows in those.
  add(key, name, symbol, hide, show, modes = null) {
    this.items.set(key, { key, name, symbol, hide, show, modes });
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
      const where = (this.frame.mode || "paint") === "paint" ? "at the top of the left panel"
        : "in the Stashed tray over the map";
      this.frame.flash(`${item.name} is stashed. Its button ${where} brings it back.`);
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

  // Put the buttons where the mode and the left panel show them: in Paint at the top of
  // the left panel (down its strip while it is folded), elsewhere in the Stashed tray
  // floating over the map, shown while one of that mode's panels is stashed.
  refresh(list = this.stashed()) {
    const mode = this.frame.mode || "paint";
    const keys = list.filter((k) => this.items.has(k)
      && (!this.items.get(k).modes || this.items.get(k).modes.includes(mode)));
    const tray = mode !== "paint" && this.frame.stashTray ? this.frame.stashTray() : null;
    const holder = tray ? tray.body : this.frame.left.collapsed ? this.column : this.row;
    // The same buttons in the same place are kept: a button made again between the press
    // and the release of a click (the engine's echo of "stashed" arriving) loses the click.
    const sig = keys.join("\n");
    if (this.shownIn === holder && this.shownKeys === sig && holder.childElementCount === keys.length) {
      this.showHolders(keys, holder, tray);
      return;
    }
    this.shownIn = holder;
    this.shownKeys = sig;
    this.row.replaceChildren();
    this.column.replaceChildren();
    if (this.trayBody && this.trayBody !== holder) this.trayBody.replaceChildren();
    if (tray) {
      this.trayBody = tray.body;
      tray.body.replaceChildren();
    }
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
    this.showHolders(keys, holder, tray);
  }

  showHolders(keys, holder, tray) {
    this.row.classList.toggle("hx-hidden", !(keys.length && holder === this.row));
    this.column.classList.toggle("hx-hidden", !(keys.length && holder === this.column));
    if (this.frame.stashTray) {
      const t = this.frame.stashTray();
      if (tray && keys.length) t.show();
      else t.hide();
    }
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
    // The pop-out and stash buttons, as today's (_panel_tools, 14.11).
    const button = (icon, run, tip) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "hx-symbol";
      b.dataset.tool = icon;
      b.appendChild(uiIcon(icon, { second: true }));
      b.addEventListener("click", run);
      frame.tips.add(b, tip);
      return b;
    };
    tools.append(button("popout", () => this.popOut().pop(), POPOUT_TIP),
      button("stash", () => frame.stash.stash(this.key), STASH_TIP));
    head.append(this.chevron, name, tools);
    // A click folds it; a drag moves it up or down the panel (main.js: one dragReorder
    // for the panel, 7.26). The header and its title each say so, as today's.
    frame.tips.add(head, SECTION_HEAD_TIP);
    frame.tips.add(name, SECTION_HEAD_TIP);
    el.dataset.id = title;
    this.head = head;
    this.body = document.createElement("div");
    this.body.className = "hx-section-body";
    el.append(head, this.body);
    frame.left.body.appendChild(el);
    this.pop = null;   // its PopOut, made when first needed
    // Stashed or brought back, a popped-out section first goes back into the panel.
    const back = () => {
      if (this.pop && this.pop.kind) this.pop.close();
      this.place();
    };
    frame.stash.add(this.key, title, symbol, back, back, ["paint"]);
  }

  // Its pop-out (14.11): it leaves the panel whole, without its own header.
  popOut() {
    if (!this.pop) {
      const frame = this.frame;
      this.pop = new PopOut(frame.popCtx, this.key, this.title, {
        content: this.el,
        undock: () => this.el.classList.add("hx-out"),
        dock: () => {
          this.el.classList.remove("hx-out");
          frame.left.body.appendChild(this.el);
          if (frame.orderSections) frame.orderSections();
          this.place();
        },
        width: () => frame.left.width(),
      });
      frame.popouts.set(this.key, this.pop);
    }
    return this.pop;
  }

  out() {
    return !!(this.pop && this.pop.kind);
  }

  folded() {
    const c = this.ctx.settings().collapsed_sections;
    return Array.isArray(c) && c.includes(this.title);
  }

  toggle() {
    if (this.out()) return;   // out of the panel it shows whole
    const c = Array.isArray(this.ctx.settings().collapsed_sections)
      ? [...this.ctx.settings().collapsed_sections] : [];
    const i = c.indexOf(this.title);
    if (i >= 0) c.splice(i, 1);
    else c.push(this.title);
    this.ctx.setSetting("collapsed_sections", c);
    this.place();
  }

  place() {
    this.el.classList.toggle("hx-hidden", !this.out() && this.frame.stash.isStashed(this.key));
    const f = this.folded() && !this.out();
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

// A section's description (legacy_ui/widgets.Description, 9.07): a small "i" folds it to
// one line and back, kept by `key` in "folded_descriptions" (shared with the old
// screen); the longer part is in the text's tooltip (with the whole text while folded).
// `set([text, more])` fills it; with no text it shows nothing.
export class Description {
  constructor(frame, key) {
    this.frame = frame;
    this.key = key;
    this.text = "";
    this.more = "";
    const el = this.el = document.createElement("div");
    el.className = "hx-description";
    this.icon = document.createElement("button");
    this.icon.type = "button";
    this.icon.className = "hx-symbol hx-description-i";
    this.icon.appendChild(uiIcon("info", { second: true }));
    this.icon.addEventListener("click", () => this.toggle());
    frame.tips.add(this.icon, () => (this.folded() ? "Show the whole description"
      : "Fold the description to one line"));
    this.label = document.createElement("div");
    this.label.className = "hx-description-text";
    this.label.addEventListener("click", () => this.folded() && this.toggle());
    frame.tips.add(this.label, () => (this.folded()
      ? [this.text, this.more].filter((t) => t).join("\n\n") : this.more));
    el.append(this.icon, this.label);
  }

  folded() {
    const keys = this.frame.settings().folded_descriptions;
    return Array.isArray(keys) && keys.includes(this.key);
  }

  toggle() {
    const keys = Array.isArray(this.frame.settings().folded_descriptions)
      ? this.frame.settings().folded_descriptions.filter((k) => typeof k === "string") : [];
    const i = keys.indexOf(this.key);
    if (i >= 0) keys.splice(i, 1);
    else keys.push(this.key);
    this.frame.setSetting("folded_descriptions", keys);
    this.apply();
  }

  set([text, more]) {
    this.text = text || "";
    this.more = more || "";
    this.apply();
  }

  apply() {
    this.el.classList.toggle("hx-hidden", !this.text);
    this.el.classList.toggle("hx-folded", this.folded());
    this.label.textContent = this.text;
  }
}

// Dragging rows to a new place in a list (7.12, 7.26): one piece for the left panel's
// sections, Hex details' sections, the Levels and Tag priority. A press on a row that
// moves more than a few pixels picks it up; a line shows where it would go; letting go
// calls onDrop(id, index) with the index among the rows. `rows()` gives the row elements,
// in order, each with `dataset.id`; `canDrag(id)` says whether one may move. With
// `handle` (a CSS selector) only a press on that part of a row (a section's header)
// picks it up, and a press that doesn't move is `onClick(id)` (it folds the section).
export function dragReorder(list, { rows, onDrop, canDrag = () => true, handle = null, onClick = null }) {
  let drag = null;
  const line = document.createElement("div");
  line.className = "hx-drop-line hx-hidden";
  list.appendChild(line);
  const indexAt = (y) => {
    const all = rows();
    for (let i = 0; i < all.length; i++) {
      const r = all[i].getBoundingClientRect();
      if (y < r.top + r.height / 2) return i;
    }
    return all.length;
  };
  list.addEventListener("pointerdown", (e) => {
    if (e.button !== 0) return;
    let row;
    if (handle) {
      const h = e.target.closest(handle);
      if (!h || e.target.closest("button")) return;
      row = h.closest("[data-id]");
      if (!row || !rows().includes(row)) return;
      e.preventDefault();   // no text selected by the drag
    } else {
      row = e.target.closest("[data-id]");
      if (!row || e.target.closest("[data-part]")) return;
    }
    drag = { id: row.dataset.id, y: e.clientY, moving: false };
    follow(e, (ev) => {
      if (!drag) return;
      if (!drag.moving && Math.abs(ev.clientY - drag.y) > 4 && canDrag(drag.id)) drag.moving = true;
      if (!drag.moving) return;
      const i = indexAt(ev.clientY), all = rows(), lr = list.getBoundingClientRect();
      const y = i < all.length ? all[i].getBoundingClientRect().top : all[all.length - 1].getBoundingClientRect().bottom;
      line.style.top = `${y - lr.top + list.scrollTop - 1}px`;
      line.classList.remove("hx-hidden");
      drag.index = i;
    }, () => {
      const d = drag;
      drag = null;
      line.classList.add("hx-hidden");
      if (d && !d.moving && onClick) onClick(d.id);
      if (!d || !d.moving) return;
      const from = rows().findIndex((r) => r.dataset.id === d.id);
      const to = d.index > from ? d.index - 1 : d.index;   // its place once it is out
      if (to !== from) onDrop(d.id, to);
    });
  });
  return { dragging: () => !!(drag && drag.moving) };
}
