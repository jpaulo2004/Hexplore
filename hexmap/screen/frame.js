// The main window's frame (12.10), as the old screen lays it out (legacy_ui/app.py _build_ui):
// the menu bar; the toolbar row (the tools' buttons, the tool's options, Undo and Redo);
// the breadcrumb strip below the top Scale; the left panel with its divider; the map,
// with the Levels and Scales bar floating over it (14.02); and the status bar (the hint, the hover or a message at the
// left, the grid at the right). Everything is drawn in the theme's colors, with a
// tooltip on every control. Only what works is here: the tools of Stage 12 (Select and
// the Swatch Tool) and the menu items of 12.04 to 12.16. The menus are filled by
// main.js; the frame calls `onClearPaint` for its button.

import { MenuBar } from "./menus.js";
import { Tips } from "./tips.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { SidePanel, Stash, PANEL_WIDTHS, MIN_PANEL_WIDTHS, MAX_PANEL_WIDTH, MIN_MAP_WIDTH, STASH_TIP } from "./panels.js";
import { POPOUT_TIP } from "./popout.js";
import { Floater, Spot } from "./floating.js";

export const IS_MAC = /Mac/.test(navigator.platform);
const MULTI = IS_MAC ? "Cmd" : "Ctrl";

// The tools built so far, in the old screen's order (map_view.TOOLS, TOOL_NAMES): Stage
// 12's Select and the Swatch Tool, then Stage 13's.
// The modes, in the order Tab goes through them (modes.ORDER, LABELS).
export const MODES = [["paint", "Paint"], ["annotate", "Annotate"], ["showcase", "Showcase"]];
export const TOOLS = [["select", "Select"], ["paint", "Swatches"], ["stamp", "Icons"],
  ["move", "Move"], ["erase", "Erase"], ["path", "Routes"], ["link", "Portals"],
  ["token", "Tokens"]];
export const TOOL_NAMES = { select: "Select", paint: "Swatch Tool", stamp: "Icon Tool",
  move: "Move", erase: "Erase", path: "Route Tool", link: "Portal Tool", token: "Token Tool" };
// The status bar's hint for each tool comes from the engine (tool_words.TOOL_HINTS, 13.01);
// these stand in until the first snapshot.
export const TOOL_HINTS = {
  select: `Click a hex to select it, ${MULTI}+click to add more, ${MULTI}+drag to add every ` +
    "hex you pass over, Shift+drag to box-select. Drag to pan, scroll to zoom.",
  paint: "Click or drag to paint. Shift+click fills the connected area of the same color. " +
    "Shift+scroll picks the next or previous swatch. Right-drag to pan.",
};
// annotate_toolbar.SELECT_HINT: Select's options row.
export const SELECT_HINT = "Click a hex to select it. Double-click opens it in a window.";
const FLASH_MS = 4500;   // app.flash_status

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function button(text, cls = "hx-button hx-bar") {
  const b = el("button", cls, text);
  b.type = "button";
  return b;
}

export class Frame {
  constructor(host, ctx) {
    // {link, commands, ask, keyLabel(cid) (every key), menuKey(cid) (the first),
    //  settings(), setSetting(k, v)}
    this.ctx = ctx;
    this.tips = new Tips(ctx.keyLabel);
    this.floaters = [];
    // The pop-outs (14.11), by their panel's key ("section:View", "details"), and what
    // they are given (main.js sets it before the sections are made).
    this.popouts = new Map();
    this.popCtx = null;
    this.detailsOut = false;   // Hex details popped out of the right panel
    this.tool = "select";
    this.flashText = null;
    this.flashTimer = null;
    this.hoverText = null;   // the hover's line (12.14)
    this.hints = {};         // the tools' hints, from the engine (13.01)
    this.info = null;        // the engine's map info
    this.snap = null;        // the last snapshot's Levels and Scales
    this.toolRows = {};
    this.listeners = { tool: [] };

    host.classList.add("hx-frame");
    this.menubar = new MenuBar(host, ctx.menuKey);
    this.buildToolbar(host);
    this.crumbs = el("div", "hx-crumbs hx-hidden");
    this.buildBody(host);
    host.appendChild(el("div", "hx-rule"));
    this.buildStatus(host);
    this.syncTool();
    this.stash = new Stash(this);
    this.levelFloat = new Floater(this, "levels", "Levels and Scales", {
      sideGrip: true, place: new Spot(0, 74, "center", "bottom"),
      onStash: () => this.stash.stash("levels") });
    this.levelFloat.body.appendChild(this.levelsRow);
    this.stash.add("levels", "Levels and Scales", "levels", () => this.refreshLevels(),
      () => this.refreshLevels());
    new ResizeObserver(() => this.mapResized()).observe(this.mapHost);
  }

  on(type, fn) {
    this.listeners[type].push(fn);
  }

  settings() {
    return this.ctx.settings();
  }

  setSetting(key, value) {
    this.ctx.setSetting(key, value);
  }

  // ------------------------------------------------------------ the toolbar row
  buildToolbar(host) {
    const bar = this.toolbar = el("div", "hx-toolbar");
    host.appendChild(bar);
    host.appendChild(el("div", "hx-rule"));
    const tips = this.tips;
    // The modes (14.09): Paint | Annotate | Showcase (mode_widgets.ModeSwitch), then a line.
    const modes = el("div", "hx-modes");
    this.modeButtons = {};
    for (const [key, label] of MODES) {
      const b = button(label, "hx-button hx-mode-button");
      b.dataset.mode = key;
      b.setAttribute("role", "radio");
      b.addEventListener("click", () => this.onMode && this.onMode(key));
      tips.add(b, tips.tip(`mode.${key}`, `${label} mode`));
      modes.appendChild(b);
      this.modeButtons[key] = b;
    }
    bar.appendChild(modes);
    bar.appendChild(el("div", "hx-bar-sep"));
    // The tools.
    const tools = el("div", "hx-tools");
    this.toolButtons = {};
    for (const [key, label] of TOOLS) {
      const b = button(label, "hx-button hx-toolbutton");
      b.dataset.tool = key;
      b.setAttribute("role", "radio");
      b.addEventListener("click", () => this.setTool(key));
      tips.add(b, tips.tip(`tool.${key}`, TOOL_NAMES[key]));
      tools.appendChild(b);
      this.toolButtons[key] = b;
    }
    bar.appendChild(tools);
    bar.appendChild(el("div", "hx-bar-sep"));
    // The tool's options: each tool has its own row (the Swatch Tool's comes in 12.16).
    this.options = el("div", "hx-options");
    const hint = el("div", "hx-fit-text", SELECT_HINT);
    tips.add(hint, SELECT_HINT);
    this.addToolRow("select", hint);
    bar.appendChild(this.options);
    // The Levels and Scales bar (14.02): floating over the map, as the old screen's
    // (legacy_ui/level_control.py), so the tools' rows get the toolbar's room. Up, the
    // Level's name and place in the stack, Down, Show other Levels; then, in Annotate and
    // Showcase, the Scale's name with a hint and Back up. Dragged by its grip at the
    // left, stashed ("levels"), its place kept ("floating"), centered at the bottom.
    const lv = this.levelBar = el("div", "hx-levels");
    this.levelUp = button("Up", "hx-button hx-small");
    this.levelUp.addEventListener("click", () => this.ctx.commands.run("level.up"));
    tips.add(this.levelUp, tips.tip("level.up", "Level up"));
    const box = el("div", "hx-levels-name");
    this.levelName = el("div", "hx-strong");
    this.levelWhere = el("div", "hx-muted hx-small-text");
    box.append(this.levelName, this.levelWhere);
    this.levelDown = button("Down", "hx-button hx-small");
    this.levelDown.addEventListener("click", () => this.ctx.commands.run("level.down"));
    tips.add(this.levelDown, tips.tip("level.down", "Level down"));
    this.others = this.checkbox("Show other Levels", () => this.ctx.commands.run("level.ghost"));
    tips.add(this.others.el, tips.tip("level.ghost", "Show other Levels"));
    lv.append(this.levelUp, box, this.levelDown, this.others.el);
    const sc = this.scaleBar = el("div", "hx-levels hx-scales");
    const sbox = el("div", "hx-levels-name");
    this.scaleName = el("div", "hx-strong");
    this.scaleHint = el("div", "hx-muted hx-small-text");
    sbox.append(this.scaleName, this.scaleHint);
    this.scaleBack = button("Back up", "hx-button hx-small");
    this.scaleBack.addEventListener("click", () => this.ctx.commands.run("scale.up"));
    tips.add(this.scaleBack, tips.tip("scale.up", "Back up one Scale"));
    sc.append(sbox, this.scaleBack);
    this.levelsRow = el("div", "hx-levels-bar");
    this.levelsRow.append(lv, sc);
    // Undo and Redo, at the far right.
    const right = el("div", "hx-bar-right");
    this.undoButton = button("Undo");
    this.undoButton.dataset.cmd = "edit.undo";
    this.undoButton.addEventListener("click", () => this.ctx.commands.run("edit.undo"));
    tips.add(this.undoButton, tips.tip("edit.undo", "Undo"));
    this.redoButton = button("Redo");
    this.redoButton.dataset.cmd = "edit.redo";
    this.redoButton.addEventListener("click", () => this.ctx.commands.run("edit.redo"));
    tips.add(this.redoButton, tips.tip("edit.redo", "Redo"));
    const clear = button("Clear paint");
    clear.dataset.cmd = "clear_paint";
    clear.addEventListener("click", () => this.onClearPaint && this.onClearPaint());
    tips.add(clear, "Take the paint off every hex of the Level you work on (asks first)");
    // Hold and Release (16.05) at the toolbar's right end.
    const holdSep = el("div", "hx-bar-sep");
    this.holdOn = false;
    this.holdHeld = false;
    this.holdButton = button("Hold", "hx-button hx-hold-button");
    this.holdButton.setAttribute("role", "switch");
    this.holdButton.setAttribute("aria-checked", "false");
    this.holdButton.addEventListener("click", () => this.onHold && this.onHold());
    tips.add(this.holdButton, "Hold map changes back from players until you click Release");
    this.releaseButton = button("Release", "hx-button hx-hold-release hx-main hx-hidden");
    this.releaseButton.addEventListener("click", () => this.onRelease && this.onRelease());
    tips.add(this.releaseButton, "Send all held map changes to players now");
    right.append(this.undoButton, this.redoButton, clear, holdSep, this.holdButton, this.releaseButton);
    this.barRight = right;
    bar.appendChild(right);
  }

  addToolRow(tool, row) {
    row.classList.add("hx-tool-row");
    row.dataset.tool = tool;
    this.toolRows[tool] = row;
    // Shown only while its tool is picked, from the start too.
    row.classList.toggle("hx-hidden", tool !== this.tool);
    this.options.appendChild(row);
  }

  // A checkbox drawn with the interface icons (ttk-check, ttk-check-on), as Tk's.
  checkbox(text, onClick) {
    const b = button("", "hx-check");
    b.setAttribute("role", "checkbox");
    const icon = uiIcon("ttk-check");
    b.append(icon, el("span", "", text));
    b.addEventListener("click", () => onClick());
    return {
      el: b,
      set(on) {
        b.setAttribute("aria-checked", on ? "true" : "false");
        setIcon(icon, on ? "ttk-check-on" : "ttk-check");
      },
    };
  }

  // A radio button drawn with the interface icons (ttk-radio, ttk-radio-on), as Tk's.
  radio(text, onClick) {
    const b = button("", "hx-check hx-radio");
    b.setAttribute("role", "radio");
    const icon = uiIcon("ttk-radio");
    b.append(icon, el("span", "", text));
    b.addEventListener("click", () => onClick());
    return {
      el: b,
      set(on) {
        b.setAttribute("aria-checked", on ? "true" : "false");
        setIcon(icon, on ? "ttk-radio-on" : "ttk-radio");
      },
    };
  }

  setTool(tool) {
    if (!TOOL_NAMES[tool] || tool === this.tool) return;
    this.tool = tool;
    this.syncTool();
    for (const fn of this.listeners.tool) fn(tool);
  }

  syncTool() {
    for (const [key, b] of Object.entries(this.toolButtons)) {
      const on = key === this.tool;
      b.classList.toggle("hx-selected", on);
      b.setAttribute("aria-checked", on ? "true" : "false");
    }
    for (const [key, row] of Object.entries(this.toolRows)) row.classList.toggle("hx-hidden", key !== this.tool);
    // The pointer's shape over the map follows the tool (map_view.TOOL_CURSORS).
    if (this.mapHost) this.mapHost.dataset.tool = this.tool;
    this.statusLeft();
  }

  // ------------------------------------------------------------ the body
  buildBody(host) {
    const body = this.body = el("div", "hx-body");
    host.appendChild(body);
    this.left = new SidePanel(this, "left", (collapsed) => {
      this.setSetting("screen_left_collapsed", collapsed);
      this.panelsChanged();
    });
    const center = el("div", "hx-center");
    center.appendChild(this.crumbs);
    this.mapHost = el("div", "hx-map-host");
    center.appendChild(this.mapHost);
    // The right panel (14.07): Hex details, under its header; it folds to its strip, its
    // width is dragged and kept, and Hex details stashes ("details").
    this.right = new SidePanel(this, "right", (collapsed) => {
      this.setSetting("right_collapsed", collapsed);
      this.panelsChanged();
    });
    const head = el("div", "hx-panel-head");
    const title = el("span", "hx-panel-title", "HEX DETAILS");
    const tools = el("span", "hx-section-tools");
    const pop = button("", "hx-symbol");
    pop.dataset.tool = "popout";
    pop.appendChild(uiIcon("popout", { second: true }));
    pop.addEventListener("click", () => this.popouts.get("details").pop());
    this.tips.add(pop, POPOUT_TIP);
    const stash = button("", "hx-symbol");
    stash.dataset.tool = "stash";
    stash.appendChild(uiIcon("stash", { second: true }));
    stash.addEventListener("click", () => this.stash.stash("details"));
    this.tips.add(stash, STASH_TIP);
    tools.append(pop, stash);
    head.append(title, tools);
    this.right.top.appendChild(head);
    body.append(this.left.el, this.left.divider.el, center, this.right.divider.el, this.right.el);
    this.buildCrumbs();
  }

  // The Stashed tray over the map (stash.Stash's tray), made when first needed.
  stashTray() {
    if (!this.tray) {
      this.tray = new Floater(this, "stash", "Stashed", { sideGrip: true, onStash: false,
        place: new Spot(12, 96, "left", "top") });
      this.tray.el.classList.add("hx-stash-tray");
    }
    return this.tray;
  }

  // ------------------------------------------------------------ the modes (14.09)
  // Paint shows the toolbar, the side panels and the status bar; Annotate and Showcase
  // give the window to the map (app._apply_layout), Showcase without the menu bar.
  // Hiding them leaves their own state alone, so Paint gets them back as they were.
  setMode(mode) {
    this.mode = mode;
    const host = this.toolbar.parentElement;
    for (const [key] of MODES) host.classList.toggle(`hx-mode-${key}`, key === mode);
    for (const [key, b] of Object.entries(this.modeButtons)) {
      b.classList.toggle("hx-selected", key === mode);
      b.setAttribute("aria-checked", key === mode ? "true" : "false");
    }
    if (this.levelFloat) this.refreshLevels();
    this.refreshCrumbs();
    this.stash.refresh();
    if (mode === "paint") this.hideToast();
    else if (this.flashText) this.showToast(this.flashText);
  }

  // A message where the status bar would show it (mode_widgets.Toast): Annotate and
  // Showcase hide the status bar, so it shows over the map's bottom.
  showToast(text) {
    if (!this.toast) {
      this.toast = el("div", "hx-toast hx-hidden");
      this.mapHost.appendChild(this.toast);
    }
    this.toast.textContent = text;
    this.toast.classList.remove("hx-hidden");
  }

  hideToast() {
    if (this.toast) this.toast.classList.add("hx-hidden");
  }

  // The right panel shows unless Hex details is stashed or popped out
  // (app._place_right_panel).
  placeRight() {
    const away = this.stash.isStashed("details") || this.detailsOut;
    this.right.el.classList.toggle("hx-hidden", away);
    this.right.divider.el.classList.toggle("hx-hidden", away || this.right.collapsed);
  }

  // View > Right Panel (app._show_panel): showing it brings Hex details back too, into
  // the panel if it was popped out (the menu means the panel at the right).
  rightShown() {
    return !this.right.collapsed && !this.stash.isStashed("details") && !this.detailsOut;
  }

  showRight(show) {
    if (show) this.stash.unstash("details");
    if (show && this.detailsOut) this.popouts.get("details").close();
    if (show === !this.right.collapsed) {
      this.placeRight();
      return;
    }
    this.right.setCollapsed(!show);
    this.setSetting("right_collapsed", !show);
    this.placeRight();
    this.panelsChanged();
  }

  // The panel's width and fold from the settings.
  // The left panel's sections in the order kept ("section_order", shared with the old
  // screen: panel_layout.DEFAULT_SECTION_ORDER at first); one it doesn't name goes last,
  // in the order made (14.01; 14.11 drags them).
  orderSections() {
    const order = Array.isArray(this.settings().section_order) ? this.settings().section_order : [];
    const els = [...this.left.body.querySelectorAll(":scope > [data-section]")];
    const rank = (el) => {
      const i = order.indexOf(el.dataset.section);
      return i < 0 ? order.length + els.indexOf(el) : i;
    };
    for (const el of [...els].sort((a, b) => rank(a) - rank(b))) this.left.body.appendChild(el);
  }

  applyPanels() {
    const s = this.settings();
    this.left.setWidth(this.savedWidth("left"));
    const folded = s.screen_left_collapsed === undefined || s.screen_left_collapsed === null
      ? true : !!s.screen_left_collapsed;
    if (folded !== this.left.collapsed) this.left.setCollapsed(folded);
    this.right.setWidth(this.savedWidth("right"));
    const rightFolded = !!s.right_collapsed;   // open at first, as today
    if (rightFolded !== this.right.collapsed) this.right.setCollapsed(rightFolded);
    this.placeRight();
    this.stash.refresh();
  }

  savedWidth(side) {
    const w = Number(this.settings()[`${side}_width`]);
    const got = Number.isFinite(w) && w > 0 ? w : PANEL_WIDTHS[side];
    return Math.max(MIN_PANEL_WIDTHS[side], Math.min(MAX_PANEL_WIDTH, got));
  }

  // The divider dragged: the panel widens or narrows, the map takes the rest and
  // keeps at least MIN_MAP_WIDTH.
  dragPanel(panel, want) {
    // The room left by everything else in the body (the other panel and its divider too).
    let others = 0;
    for (const c of this.body.children) {
      if (c !== panel.el && !c.classList.contains("hx-center")) others += c.offsetWidth;
    }
    const room = this.body.clientWidth - MIN_MAP_WIDTH - others
      - (panel.el.offsetWidth - panel.width());
    panel.setWidth(Math.max(MIN_PANEL_WIDTHS[panel.side], Math.min(room, want)));
  }

  dropPanel(panel) {
    this.setSetting(`${panel.side}_width`, Math.round(panel.width()));
  }

  panelsChanged() {
    this.stash.refresh();
  }

  // View > Left Panel.
  showLeft(show) {
    if (show === !this.left.collapsed) return;
    this.left.setCollapsed(!show);
    this.setSetting("screen_left_collapsed", !show);
    this.panelsChanged();
  }

  // View > Reset Panel Layout (app.reset_panel_layout, 8.01), for what this screen has:
  // pop-outs back in their panels; the stashed panels back, then the left panel's
  // default stashes; its sections in the default order, open; every floating panel at
  // its default place; the side panels at their default widths. Keys of panels this
  // screen hasn't are left as they are.
  resetLayout() {
    for (const p of this.popouts.values()) p.reset();
    this.setSetting("popouts", {});
    for (const key of this.stash.stashed()) {
      if (this.stash.items.has(key)) this.stash.unstash(key);
    }
    const defaults = this.layoutDefaults || { sectionOrder: [], stashedSections: [] };
    for (const title of defaults.stashedSections) this.stash.stash(`section:${title}`, true);
    this.setSetting("section_order", [...defaults.sectionOrder]);
    this.orderSections();
    const titles = new Set([...this.left.body.querySelectorAll("[data-section]")].map((e) => e.dataset.section));
    titles.add("Hover");
    const folds = Array.isArray(this.settings().collapsed_sections) ? this.settings().collapsed_sections : [];
    this.setSetting("collapsed_sections", folds.filter((t) => !titles.has(t)));
    const places = Object.assign({}, this.settings().floating || {});
    for (const f of this.floaters) {
      if (f.opts && f.opts.inApp) continue;
      f.reset();
      delete places[f.key];
    }
    this.setSetting("floating", places);
    this.setSetting("left_width", null);
    this.left.setWidth(this.savedWidth("left"));
    this.setSetting("right_width", null);
    this.right.setWidth(this.savedWidth("right"));
    this.placeRight();
    this.left.body.scrollTop = 0;
    if (this.onReset) this.onReset();
    this.flash("The panels are back in their default places.");
  }

  // ------------------------------------------------------------ the map's area
  mapSize() {
    return [Math.max(1, this.mapHost.clientWidth), Math.max(1, this.mapHost.clientHeight)];
  }

  mapResized() {
    for (const f of this.floaters) f.layout();
  }

  // The floating panel or window pressed comes over the others in its layer.
  raise(floater) {
    if (floater.el.classList.contains("hx-app-window")) {
      this.appTopZ = (this.appTopZ || 200) + 1;
      floater.el.style.zIndex = String(this.appTopZ);
      return;
    }
    this.topZ = (this.topZ || 20) + 1;
    floater.el.style.zIndex = String(this.topZ);
  }

  // ------------------------------------------------------------ the breadcrumb strip
  buildCrumbs() {
    const c = this.crumbs;
    this.trail = el("div", "hx-crumbs-trail");
    this.backUp = button("Back up", "hx-button hx-small");
    this.backUp.addEventListener("click", () => this.ctx.commands.run("scale.up"));
    this.tips.add(this.backUp, this.tips.tip("scale.up", "Back up one Scale"));
    this.crumbHint = el("div", "hx-muted hx-small-text");
    const right = el("div", "hx-crumbs-right");
    right.append(this.crumbHint, this.backUp);
    c.append(this.trail, right);
  }

  // Shown below the top Scale: "Surface:  World  >  Region (3, 4)  >  Local (17, 21)".
  refreshCrumbs() {
    const s = this.snap;
    const top = s && s.scales && s.scales.length ? s.scales[0].scale : 0;
    const scale = s ? s.view.sheet[1] : 0;
    // In Annotate and Showcase the Levels and Scales bar names the Scale (14.02).
    const shown = s && scale !== top && (this.mode || "paint") === "paint";
    this.crumbs.classList.toggle("hx-hidden", !shown);
    if (!shown) return;
    this.trail.replaceChildren();
    if (s.levels.length > 1) {
      const lv = s.levels.find((l) => l.id === s.view.sheet[0]);
      this.trail.appendChild(el("span", "hx-muted hx-crumb-level", `${lv ? lv.name : ""}:`));
    }
    s.crumbs.forEach((c, i) => {
      if (i) this.trail.appendChild(el("span", "hx-muted hx-crumb-sep", ">"));
      const last = i === s.crumbs.length - 1;
      const text = c.name + (c.focus ? ` (${c.focus[0]}, ${c.focus[1]})` : "");
      const crumb = el("span", last ? "hx-crumb hx-strong" : "hx-crumb hx-link", text);
      if (!last) {
        crumb.addEventListener("click", () => this.ctx.ask("scale.show", { scale: c.scale }));
        this.tips.add(crumb, `Back up to ${c.name}`);
      }
      this.trail.appendChild(crumb);
    });
    const bottom = s.scales.length ? s.scales[s.scales.length - 1].scale : 0;
    this.crumbHint.textContent = scale < bottom ? "Alt+click a hex for the next Scale." : "The smallest Scale.";
  }

  // ------------------------------------------------------------ the status bar
  buildStatus(host) {
    const sb = this.status = el("div", "hx-status");
    this.statusLeftEl = el("div", "hx-status-left");
    this.statusRightEl = el("div", "hx-status-right");
    sb.append(this.statusLeftEl, this.statusRightEl);
    host.appendChild(sb);
  }

  // The tools' hints as the engine says them (13.01).
  setHints(hints) {
    if (!hints) return;
    this.hints = hints;
    this.statusLeft();
  }

  // A message in the status bar for a while (app.flash_status).
  flash(text, ms = FLASH_MS) {
    this.flashText = text;
    clearTimeout(this.flashTimer);
    this.flashTimer = setTimeout(() => {
      this.flashText = null;
      this.flashTimer = null;
      this.hideToast();
      this.statusLeft();
    }, ms);
    this.statusLeft();
    if ((this.mode || "paint") !== "paint") this.showToast(text);   // no status bar there
  }

  setHover(text) {
    if (this.hoverFrozen) {   // Space held (13.09): kept until it is let go
      this.frozenHover = text;
      return;
    }
    this.hoverText = text;
    this.statusLeft();
  }

  // Space held or let go (13.09): the status bar's hover text stays, then catches up.
  freezeHover(on) {
    if (on) {
      this.hoverFrozen = true;
      this.frozenHover = this.hoverText;
      return;
    }
    this.hoverFrozen = false;
    this.setHover(this.frozenHover === undefined ? this.hoverText : this.frozenHover);
  }

  // app.update_status_left: a message, the hover, or the tool's hint.
  statusLeft() {
    const text = this.flashText || this.hoverText || this.hints[this.tool] || TOOL_HINTS[this.tool] || "";
    if (this.statusLeftEl.textContent !== text) this.statusLeftEl.textContent = text;
  }

  // app.update_status: "Level: Caves    Rectangle, pointy top    1200 cells    ...".
  statusRight(hexSize, selected) {
    const st = this.info && this.info.status;
    if (!st) return;
    const parts = [`${st.shape}, ${st.orient}`, `${st.cells} cells`, `${st.painted} painted`,
      `${st.tagged} tagged`];
    if (selected) parts.push(`${selected} selected`);
    parts.push(`hex size ${Math.round(hexSize)} px`);
    if (st.scale) parts.unshift(`Scale: ${st.scale}`);
    if (st.level) parts.unshift(`Level: ${st.level}`);
    const text = parts.join("    ");
    if (this.statusRightEl.textContent !== text) this.statusRightEl.textContent = text;
  }

  // ------------------------------------------------------------ the engine's data
  mapInfo(info) {
    if (!info) return;
    this.info = info;
    const undo = info.undo, redo = info.redo;
    this.undoButton.disabled = !undo;
    this.redoButton.disabled = !redo;
    this.others.set(!!info.others_shown);
  }

  applyHold(hold) {
    const on = !!(hold && hold.on);
    const held = !!(hold && hold.held && on);
    this.holdOn = on;
    this.holdHeld = held;
    if (this.holdButton) {
      this.holdButton.setAttribute("aria-checked", on ? "true" : "false");
      this.holdButton.classList.toggle("hx-selected", on);
    }
    if (this.releaseButton) {
      this.releaseButton.classList.toggle("hx-hidden", !held);
    }
  }

  snapshot(m) {
    this.snap = { levels: m.levels, crumbs: m.crumbs, scales: m.scales, view: m.view };
    this.refreshLevels();
    this.refreshCrumbs();
  }

  // The Levels and Scales bar (LevelControl.refresh): in every mode while the map has
  // more than one Level (the user, 2026-12-09: "Every mode, Paint too"); in Annotate and
  // Showcase also while it has more than one Scale, with the Scale part. In Paint the
  // breadcrumb names the Scale.
  refreshLevels() {
    const s = this.snap;
    const f = this.levelFloat;
    if (!s || !f) return;
    const paint = (this.mode || "paint") === "paint";
    const many = s.levels.length > 1, scales = !paint && s.scales.length > 1;
    if (!(many || scales) || this.stash.isStashed("levels")) {
      f.hide();
      return;
    }
    this.levelBar.classList.toggle("hx-hidden", !many);
    this.scaleBar.classList.toggle("hx-hidden", !scales);
    const i = s.levels.findIndex((l) => l.id === s.view.sheet[0]);
    this.levelName.textContent = i >= 0 ? s.levels[i].name : "";
    this.levelWhere.textContent = `Level ${i + 1} of ${s.levels.length}, top first`;
    this.levelUp.disabled = i <= 0;
    this.levelDown.disabled = i === s.levels.length - 1;
    // The Scale: its name, where it is (the hex of the larger Scale it is inside), and
    // what Alt+click does (level_control.refresh's words).
    const k = s.view.sheet[1];
    const name = (n) => (s.scales.find((x) => x.scale === n) || {}).name || "";
    const crumb = s.crumbs.length ? s.crumbs[s.crumbs.length - 1] : null;
    const inside = k > 0 && crumb && crumb.focus ? `In ${name(k - 1)} hex (${crumb.focus[0]}, ${crumb.focus[1]}). ` : "";
    const bottom = s.scales.length ? s.scales[s.scales.length - 1].scale : 0;
    this.scaleName.textContent = name(k);
    this.scaleHint.textContent = inside + (k < bottom ? "Alt+click a hex to look closer" : "The smallest Scale");
    this.scaleBack.disabled = k === (s.scales.length ? s.scales[0].scale : 0);
    f.show();
  }

}
