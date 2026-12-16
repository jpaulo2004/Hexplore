// Annotate's floating toolbar (14.10), as the old screen's (legacy_ui/annotate_toolbar.py).
// Its top row has the grip, the tools (Annotate allows every one), Undo and Redo, Details
// (Annotate's Hex details shown or not) and Find (once Find is built), and the "–" that
// folds it to one line ("ANNOTATE · <TOOL>" and "+"). Under it, the tool's options: the
// toolbar's own rows (Stages 12 and 13), moved here while Annotate is on, so its strips are
// the toolbar's strips: the swatch chips with their inherited icons, every strip item's
// preview card, Erase's one-line row. The Icon Tool's row gets the old toolbar's "At the
// hex center" here. Dragged by its grip, made wider or narrower by its corner (its strips
// then show more, or scroll), kept inside the map, and remembered in "annotate_toolbar"
// (the old screen's key: x and y from the map's top left, collapsed, width).

import { Floater, Spot, MARGIN, follow } from "./floating.js";
import { TOOLS, TOOL_NAMES } from "./frame.js";
import { uiIcon } from "./uiicons.js";

const GRIP_TIP = "Drag to move it";
const CORNER_TIP = "Drag to make the toolbar wider (its strip shows more) or narrower";
const CENTER_TIP = "Stamp icons at the hex's center, not where you click";

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function button(text, cls) {
  const b = el("button", cls, text);
  b.type = "button";
  return b;
}

export class AnnotateToolbar {
  // ctx: {frame, commands, settings(), setSetting(k, v), findBuilt(), detailsShown(),
  //       showDetails(on), iconTool, onCenter(on)}
  constructor(ctx) {
    this.ctx = ctx;
    const frame = this.frame = ctx.frame;
    const tips = frame.tips;
    const saved = this.saved();
    this.collapsed = !!saved.collapsed;
    this.width = Number(saved.width) > 0 ? Number(saved.width) : null;
    this.shown = false;
    const f = this.floater = new Floater(frame, "annotate-toolbar", "Annotate", {
      onStash: false, place: new Spot(MARGIN, MARGIN, "left", "top"),
      spot: () => {
        const s = this.saved();
        return Number.isFinite(Number(s.x)) && Number.isFinite(Number(s.y)) && s.x !== undefined
          ? { x: Number(s.x), y: Number(s.y), side: "left", anchor: "top" } : null;
      },
      save: () => this.save(),
    });
    f.el.classList.add("hx-annotate-toolbar");
    // The header is only its grip, at the top row's left.
    const grip = f.header.querySelector(".hx-float-grip");
    grip.replaceChildren(uiIcon("grip-column"));
    tips.add(f.header, GRIP_TIP);
    const top = this.top = el("div", "hx-annotate-top");
    top.appendChild(f.header);
    this.title = el("span", "hx-annotate-title hx-muted");
    // The tools, Undo and Redo, Details and Find.
    const tools = this.tools = el("div", "hx-annotate-tools");
    this.toolButtons = {};
    for (const [key, label] of TOOLS) {
      const b = button(label, "hx-button hx-small hx-annotate-tool");
      b.dataset.tool = key;
      b.setAttribute("role", "radio");
      b.addEventListener("click", () => frame.setTool(key));
      tips.add(b, tips.tip(`tool.${key}`, TOOL_NAMES[key]));
      tools.appendChild(b);
      this.toolButtons[key] = b;
    }
    tools.appendChild(el("span", "hx-bar-sep"));
    this.undo = button("Undo", "hx-button hx-small");
    this.undo.addEventListener("click", () => ctx.commands.run("edit.undo"));
    tips.add(this.undo, tips.tip("edit.undo", "Undo"));
    this.redo = button("Redo", "hx-button hx-small");
    this.redo.addEventListener("click", () => ctx.commands.run("edit.redo"));
    tips.add(this.redo, tips.tip("edit.redo", "Redo"));
    tools.append(this.undo, this.redo, el("span", "hx-bar-sep"));
    this.details = button("Details", "hx-button hx-small hx-annotate-tool");
    this.details.setAttribute("role", "checkbox");
    this.details.addEventListener("click", () => ctx.showDetails(!ctx.detailsShown()));
    tips.add(this.details, "Show or hide Hex details");
    this.find = button("Find", "hx-button hx-small");
    this.find.addEventListener("click", () => ctx.commands.run("find.focus"));
    tips.add(this.find, tips.tip("find.focus", "Search the hexes"));
    tools.append(this.details, this.find);
    this.fold = button("–", "hx-button hx-small hx-annotate-fold");
    this.fold.addEventListener("click", () => this.toggle());
    tips.add(this.fold, () => (this.collapsed ? "Unfold the toolbar" : "Fold the toolbar to one line"));
    top.append(this.title, tools, this.fold);
    // The tool's options: the toolbar's rows come here while Annotate is on.
    this.options = el("div", "hx-annotate-options");
    // The corner to size it by (9.04).
    const corner = this.corner = el("span", "hx-annotate-corner");
    corner.appendChild(uiIcon("resize-corner"));
    corner.addEventListener("pointerdown", (e) => this.sizePress(e));
    tips.add(corner, CORNER_TIP);
    f.body.append(top, this.options, corner);
    // "At the hex center", in the Icon Tool's row (shown only in this toolbar).
    this.center = frame.checkbox("At the hex center", () => {
      ctx.iconTool.center = !ctx.iconTool.center;
      this.syncCenter();
      if (ctx.onCenter) ctx.onCenter(ctx.iconTool.center);
    });
    this.center.el.classList.add("hx-annotate-only");
    tips.add(this.center.el, CENTER_TIP);
    ctx.iconTool.row.appendChild(this.center.el);
    frame.on("tool", () => this.sync());
    this.applyFold();
    this.sync();
  }

  // What was kept, once the settings have come (the toolbar is made before they do).
  load() {
    const saved = this.saved();
    this.collapsed = !!saved.collapsed;
    this.width = Number(saved.width) > 0 ? Number(saved.width) : null;
    this.applyFold();
    this.floater.readSpot();
    if (this.shown) this.floater.layout();
  }

  saved() {
    const s = this.ctx.settings().annotate_toolbar;
    return s && typeof s === "object" ? s : {};
  }

  save() {
    const [left, top] = this.floater.rect;
    const d = { x: Math.round(left), y: Math.round(top), collapsed: this.collapsed };
    if (this.width) d.width = Math.round(this.width);
    this.ctx.setSetting("annotate_toolbar", d);
  }

  // ------------------------------------------------------------ shown in Annotate only
  setMode(mode) {
    const on = mode === "annotate";
    const opts = this.frame.options;
    if (on && !this.shown) {
      this.home = [opts.parentNode, opts.nextSibling];
      this.options.appendChild(opts);
      this.shown = true;
      this.sync();
      this.floater.show();
    } else if (!on && this.shown) {
      this.shown = false;
      this.floater.hide();
      const [parent, next] = this.home;
      parent.insertBefore(opts, next);
    }
  }

  // Follow the tool, the undo steps, Hex details and Find.
  sync() {
    const tool = this.frame.tool;
    for (const [key, b] of Object.entries(this.toolButtons)) {
      const on = key === tool;
      b.classList.toggle("hx-selected", on);
      b.setAttribute("aria-checked", on ? "true" : "false");
    }
    this.title.textContent = `ANNOTATE · ${(TOOL_NAMES[tool] || "").toUpperCase()}`;
    const info = this.frame.info || {};
    this.undo.disabled = !info.undo;
    this.redo.disabled = !info.redo;
    const details = !!this.ctx.detailsShown();
    this.details.classList.toggle("hx-selected", details);
    this.details.setAttribute("aria-checked", details ? "true" : "false");
    this.find.classList.toggle("hx-hidden", !this.ctx.findBuilt());
    this.syncCenter();
  }

  syncCenter() {
    this.center.set(!!this.ctx.iconTool.center);
  }

  // ------------------------------------------------------------ folding and sizing
  toggle() {
    this.collapsed = !this.collapsed;
    this.applyFold();
    this.floater.layout();
    this.save();
  }

  applyFold() {
    const f = this.floater;
    f.el.classList.toggle("hx-annotate-folded", this.collapsed);
    this.fold.textContent = this.collapsed ? "+" : "–";
    // Folded, it is one line, as narrow as that line; else the width set, at least what
    // its top row needs.
    f.width = this.collapsed ? null : this.width ? Math.max(this.width, this.minWidth()) : null;
  }

  // The narrowest it gets: what its top row needs (every tool shows).
  minWidth() {
    const was = this.floater.el.style.width;
    this.floater.el.style.width = "";
    const w = this.top.scrollWidth + 2;   // its border
    this.floater.el.style.width = was;
    return w;
  }

  sizePress(e) {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    const x0 = e.clientX, w0 = this.floater.el.offsetWidth;
    const least = this.minWidth();
    follow(e, (ev) => {
      this.width = Math.max(least, w0 + ev.clientX - x0);
      this.floater.width = this.width;
      this.floater.layout();
    }, () => this.save());
  }

  // Back to its default place, the map's top left, at its narrowest (Reset Panel Layout).
  reset() {
    this.width = null;
    this.applyFold();
    this.floater.reset();
    this.ctx.setSetting("annotate_toolbar", { collapsed: this.collapsed });
  }
}
