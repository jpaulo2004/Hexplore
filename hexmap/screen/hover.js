// The hover window (12.14), as the old screen's (legacy_ui/hover.py, app.hover_content): the
// hex under the pointer's name and notes, then its folds, Coordinates, Routes, Portals,
// Tags & Fields and Icons (a folded one shows its title only; one with nothing in it
// doesn't show), or "Hover over a hex". It floats over the map (12.10's floating panel:
// dragged by its header, kept inside the map, its place remembered as "hover_position")
// or sits docked at the top of the left panel ("hover_docked"); hidden, it is stashed
// (View > Hover Window). The folds are the same in both and remembered ("hover_folds").
// The engine says what to show (request "hover": hexmap/describe.py, the old screen's
// words). A hover changes only the outline, this window and the status bar.
//
// Floating, the window lets the pointer through to the map but on its fold rows and
// portal lines, which keep its hex so they can be clicked.

import { uiIcon, setIcon } from "./uiicons.js";
import { Floater, Spot, MARGIN } from "./floating.js";
import { HOVER_OUTLINE } from "./colors.js";

export const SECTIONS = [["coords", "Coordinates"], ["routes", "Routes"], ["portals", "Portals"],
  ["tags", "Tags & Fields"], ["icons", "Icons"]];
export const PLAYER_SECTIONS = [["terrain", "Terrain"], ["routes", "Routes"], ["portals", "Portals"],
  ["tags", "Tags"], ["fields", "Fields"]];
export const ROUTE_KINDS = [["crossing", "Crossing"], ["bordering", "Bordering"], ["endpoints", "Endpoints"]];
const WIDTH = 300;
const SAMPLE_W = 30;
const NOTHING = { title: "Hover over a hex", muted: true, body: "", sections: {}, routes: [], portals: [], status: null, h: null };
const STASH_TIP = "Stash: hide it, with a button at the top of the left panel to bring it back";

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

// A route's style sample: one short stroke, its border under it (legacy_ui/hover.draw_sample).
function sample(r, height) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("width", String(SAMPLE_W));
  svg.setAttribute("height", String(height));
  svg.classList.add("hx-route-sample");
  if (!r.pts) return svg;
  const pts = [];
  for (let i = 0; i < r.pts.length; i += 2) pts.push(`${r.pts[i]},${r.pts[i + 1] + height / 2}`);
  const line = (color, w) => {
    const p = document.createElementNS(ns, "polyline");
    p.setAttribute("points", pts.join(" "));
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", color);
    p.setAttribute("stroke-width", String(w));
    p.setAttribute("stroke-linecap", "round");
    p.setAttribute("stroke-linejoin", "round");
    if (r.dash) p.setAttribute("stroke-dasharray", r.dash.join(" "));
    svg.appendChild(p);
  };
  if (r.b) line(r.border, r.b);
  line(r.color, r.w);
  return svg;
}

// The content, the same in the floating and the docked window.
class HoverView {
  constructor(owner, sections = SECTIONS) {
    this.owner = owner;
    this.sections = sections;
    this.el = el("div", "hx-hover-content");
    this.key = null;
  }

  render(c, folded) {
    const key = JSON.stringify([c.title, c.muted, c.body, c.sections, c.routes, c.portals, [...folded].sort()]);
    if (key === this.key) return;
    this.key = key;
    const root = this.el;
    root.replaceChildren();
    if (c.title) root.appendChild(el("div", "hx-hover-title" + (c.muted ? " hx-placeholder" : ""), c.title));
    if (c.body) root.appendChild(el("div", "hx-hover-body", c.body));
    for (const [k, name] of this.sections) {
      const lines = this.lines(k, c);
      if (!lines) continue;
      const row = el("div", "hx-hover-fold hx-keeps-hover");
      row.dataset.fold = k;
      const tri = uiIcon(folded.has(k) ? "chevron-right-10" : "chevron-down-10");
      row.append(tri, el("span", "", name));
      row.addEventListener("click", () => this.owner.toggleFold(k));
      root.appendChild(row);
      if (!folded.has(k)) root.appendChild(lines);
    }
  }

  // A fold's lines, or null when it has nothing in it.
  lines(k, c) {
    const box = el("div", `hx-hover-lines hx-hover-${k}`);
    box.dataset.lines = k;
    if (k === "routes") {
      if (!c.routes.length) return null;
      for (const r of c.routes) {
        const row = el("div", "hx-hover-route");
        if (r.pts) row.appendChild(sample(r, 16));
        row.appendChild(el("span", r.pts ? "" : "hx-muted", r.name));
        box.appendChild(row);
      }
      return box;
    }
    if (k === "portals") {
      if (!c.portals.length) return null;
      for (const p of c.portals) {
        const line = el("div", "hx-hover-portal", p.text);
        if (p.end) {
          line.classList.add("hx-hover-link", "hx-keeps-hover");
          line.style.color = p.color;
          line.addEventListener("click", () => this.owner.goThrough(p.end));
          this.owner.tips.add(line, "Go through this portal");
        }
        box.appendChild(line);
      }
      return box;
    }
    const text = (c.sections || {})[k];
    if (!text) return null;
    box.textContent = text;
    return box;
  }
}

export class HoverWindow {
  // ctx: {frame, link, map, settings(), setSetting(k, v), flash(text), onGo(reply)}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.tips = ctx.frame.tips;
    this.content = NOTHING;
    this.asked = 0;          // requests sent
    this.inFlight = false;
    this.again = false;
    this.outlineColor = () => HOVER_OUTLINE;
    this.floatView = new HoverView(this);
    this.dockView = new HoverView(this);
    // Floating: the frame's floating panel, its place kept as hover_position.
    const f = this.floater = new Floater(this.frame, "hover", "Hover", {
      width: WIDTH, place: new Spot(MARGIN, MARGIN, "left", "bottom"), gripLast: true,
      spot: () => this.settings().hover_position,
      save: (d) => this.ctx.setSetting("hover_position", d),
      onStash: () => this.frame.stash.stash("hover"),
    });
    f.el.classList.add("hx-hover-float");
    this.dockButton = f.addTool("dock", () => this.dock(true), "Put it at the top of the left panel");
    f.tools.append(f.stashButton);   // dock, then stash, as today
    this.frame.tips.add(f.stashButton, STASH_TIP);
    f.body.appendChild(this.floatView.el);
    // Docked: a section at the top of the left panel, folding as one.
    const sec = this.section = el("div", "hx-section hx-hover-section");
    const head = this.sectionHead = el("div", "hx-section-head");
    this.sectionChevron = uiIcon("chevron-down-10");
    const title = el("span", "hx-section-title", "HOVER");
    const tools = el("span", "hx-section-tools");
    const stash = this.toolButton("stash", () => this.frame.stash.stash("hover"), STASH_TIP);
    const undock = this.toolButton("undock", () => this.dock(false), "Float it over the map again");
    tools.append(stash, undock);
    head.append(this.sectionChevron, title, tools);
    head.addEventListener("click", (e) => {
      if (!e.target.closest("button")) this.foldSection();
    });
    this.tips.add(head, "Click to fold or unfold it");
    this.sectionBody = el("div", "hx-section-body");
    this.sectionBody.appendChild(this.dockView.el);
    sec.append(head, this.sectionBody);
    this.frame.left.body.prepend(sec);
    // Stashed exactly while hidden (View > Hover Window).
    // (and "hover_visible" says so, for the old screen).
    const shownNow = (on) => () => {
      this.ctx.setSetting("hover_visible", on);
      this.place();
    };
    this.frame.stash.add("hover", "Hover window", "hover", shownNow(false), shownNow(true));
    // The map: the hex under the pointer, the outline.
    const map = ctx.map;
    map.onHover = () => this.ask();
    map.marks.push((g) => {
      const color = this.outlineColor();
      if (map.hovered && color) map.outline(g, map.hovered, color);
    });
  }

  settings() {
    return this.ctx.settings();
  }

  toolButton(icon, run, tip) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "hx-symbol";
    b.dataset.tool = icon;
    b.appendChild(uiIcon(icon, { second: true }));
    b.addEventListener("click", run);
    this.tips.add(b, tip);
    return b;
  }

  // ------------------------------------------------------------ where it is
  stashed() {
    return this.frame.stash.isStashed("hover");
  }

  // Docked in the left panel in Paint; Annotate and Showcase have no side panels, so it
  // floats there (app._apply_hover_place, 14.09).
  docked() {
    return !!this.settings().hover_docked && (this.frame.mode || "paint") === "paint";
  }

  folded() {
    const f = this.settings().hover_folds;
    return new Set(Array.isArray(f) ? f : []);
  }

  sectionFolded() {
    const c = this.settings().collapsed_sections;
    return Array.isArray(c) && c.includes("Hover");
  }

  // Show it where it lives: docked in the left panel or floating; nowhere if stashed.
  place() {
    const shown = !this.stashed();
    const docked = this.docked();
    this.section.classList.toggle("hx-hidden", !(shown && docked));
    const sf = this.sectionFolded();
    this.sectionBody.classList.toggle("hx-hidden", sf);
    setIcon(this.sectionChevron, sf ? "chevron-right-10" : "chevron-down-10");
    if (shown && !docked) {
      this.floater.readSpot();
      this.floater.show();
    } else {
      this.floater.hide();
    }
    this.render();
  }

  // The first time: a window hidden in the old screen is stashed (app._setup_hover_stash).
  start() {
    const s = this.settings();
    if (s.hover_visible === false && !this.stashed()) {
      const list = this.frame.stash.stashed();
      list.push("hover");
      this.ctx.setSetting("stashed", list);
    }
    this.place();
    this.frame.stash.refresh();
  }

  // View > Hover Window.
  setShown(show) {
    if (show) this.frame.stash.unstash("hover");
    else this.frame.stash.stash("hover");
  }

  dock(on) {
    if (on === this.docked()) return;
    this.ctx.setSetting("hover_docked", on);
    if (on) {
      this.frame.showLeft(true);
      this.ctx.flash("The hover window is at the top of the left panel; the arrow in its header "
        + "floats it over the map again.");
    }
    this.place();
  }

  toggleFold(k) {
    const folded = this.folded();
    if (folded.has(k)) folded.delete(k);
    else folded.add(k);
    this.ctx.setSetting("hover_folds", SECTIONS.map(([key]) => key).filter((key) => folded.has(key)));
    this.render();
  }

  foldSection() {
    const c = Array.isArray(this.settings().collapsed_sections) ? [...this.settings().collapsed_sections] : [];
    const i = c.indexOf("Hover");
    if (i >= 0) c.splice(i, 1);
    else c.push("Hover");
    this.ctx.setSetting("collapsed_sections", c);
    this.place();
  }

  // View > Reset Panel Layout: floating again, at its default place.
  reset() {
    this.ctx.setSetting("hover_docked", false);
    this.ctx.setSetting("hover_position", null);
    this.floater.reset();
    this.place();
  }

  // ------------------------------------------------------------ what it shows
  // Ask the engine about the hex hovered; one question at a time, the latest wins.
  ask() {
    if (this.inFlight) {
      this.again = true;
      return;
    }
    const h = this.ctx.map.hovered;
    if (!h) {   // off the map: nothing to ask
      this.show(NOTHING);
      return;
    }
    this.inFlight = true;
    this.asked += 1;
    this.ctx.link.request("hover", { h }).then((r) => {
      this.inFlight = false;
      const now = this.ctx.map.hovered;
      if (r && r.ok && r.value && now && r.value.h && r.value.h[0] === now[0] && r.value.h[1] === now[1]) {
        this.show(r.value);
      }
      if (this.again || !now || !r || !r.value || !r.value.h
          || r.value.h[0] !== now[0] || r.value.h[1] !== now[1]) {
        this.again = false;
        this.ask();
      }
    }).catch(() => {
      this.inFlight = false;
    });
  }

  // The hex hovered may say something else now (it was painted, renamed...).
  refresh() {
    if (this.ctx.map.hovered) this.ask();
  }

  show(c) {
    this.content = c;
    this.frame.setHover(c.status || null);
    this.render();
  }

  render() {
    const folded = this.folded();
    if (this.docked()) this.dockView.render(this.content, folded);
    else {
      this.floatView.render(this.content, folded);
      this.floater.layout();
    }
  }

  goThrough(end) {
    this.ctx.link.request("portal.go", { end }).then((r) => this.ctx.onGo(r)).catch(() => {});
  }
}

export class PlayerHover {
  constructor(ctx) {
    this.ctx = ctx;
    this.tips = ctx.tips;
    this.content = null;
    this.asked = 0;
    this.inFlight = false;
    this.again = false;
    this.foldedSet = new Set();
    this.view = new HoverView(this, PLAYER_SECTIONS);
    const host = {
      mapHost: ctx.mapHost,
      mapSize: () => [ctx.mapHost.clientWidth || window.innerWidth,
        ctx.mapHost.clientHeight || window.innerHeight],
      tips: ctx.tips,
      floaters: [],
      settings: () => ({}),
    };
    const f = this.floater = new Floater(host, "player-hover", "Hover", {
      width: WIDTH, place: new Spot(MARGIN, MARGIN, "left", "bottom"), gripLast: true,
      onStash: false, spot: () => this.savedSpot || null,
      save: (d) => { this.savedSpot = d; },
    });
    f.el.classList.add("hx-hover-float");
    f.body.appendChild(this.view.el);
    const map = ctx.map;
    map.onHover = () => this.ask();
    map.marks.push((g) => {
      if (map.hovered) map.outline(g, map.hovered, HOVER_OUTLINE);
    });
  }

  hasContent(c) {
    if (!c) return false;
    if (c.title || c.body) return true;
    if ((c.routes && c.routes.length) || (c.portals && c.portals.length)) return true;
    return Object.values(c.sections || {}).some(Boolean);
  }

  toggleFold(k) {
    if (this.foldedSet.has(k)) this.foldedSet.delete(k);
    else this.foldedSet.add(k);
    this.render();
  }

  // One question at a time, and online no sooner than `gap` ms after the last answer: a
  // player's page may only ask so much each second, and moving a token comes first.
  ask() {
    if (this.inFlight) {
      this.again = true;
      return;
    }
    const h = this.ctx.map.hovered;
    if (!h) {
      this.show(null);
      return;
    }
    const gap = this.ctx.gap || 0;
    this.inFlight = true;
    this.asked += 1;
    this.ctx.link.request("hover", { h }).then((r) => {
      const now = this.ctx.map.hovered;
      if (r && r.ok && r.value && now && r.value.h && r.value.h[0] === now[0] && r.value.h[1] === now[1]) {
        this.show(r.value);
      }
      const next = () => {
        this.inFlight = false;
        const at = this.ctx.map.hovered;
        if (this.again || !at || !r || !r.value || !r.value.h
            || r.value.h[0] !== at[0] || r.value.h[1] !== at[1]) {
          this.again = false;
          this.ask();
        }
      };
      if (gap) setTimeout(next, r && r.ok ? gap : 10 * gap);
      else next();
    }).catch(() => {
      this.inFlight = false;
    });
  }

  refresh() {
    if (this.ctx.map.hovered) this.ask();
  }

  show(c) {
    this.content = c;
    this.render();
  }

  render() {
    if (!this.hasContent(this.content)) {
      this.floater.hide();
      return;
    }
    this.view.render(this.content, this.foldedSet);
    this.floater.show();
    this.floater.layout();
  }

  goThrough(end) {
    this.ctx.link.request("portal.go", { end }).then((r) => {
      if (r && r.value && r.value.center) this.ctx.map.centerOn(r.value.center[0], r.value.center[1]);
    }).catch(() => {});
  }
}
export { sample as routeSample };   // Showcase's card draws them too (14.09)
