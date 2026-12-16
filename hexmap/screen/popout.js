// Pop-outs (14.11), as the old screen's (legacy_ui/popout.py, 7.28): a left-panel section,
// or Hex details, leaves its panel by the button in its header, and its own header's
// button switches it between two kinds:
// - floating over the map (a Floater: dragged by its header, kept inside the map, sized
//   by its corner);
// - a separate window, which can go anywhere, another monitor included: a window the
//   screen opens (window.open) with the page's styles, the panel's own element moved into
//   it, so the same code keeps it up to date; keys, tooltips, drags and menus work there
//   as in the main window (ctx.watch).
// Closing it (its x, or the separate window's own close button) puts it back in its panel
// where it was. It stashes like the panel it came from. Its kind, place and size are
// remembered: "popouts" has the kind and the separate window's geometry ("WxH+X+Y", as
// Tk's), "floating" the place and size over the map (shared with the old screen).
// Pop-outs belong to Paint, like the panels they come from: Annotate and Showcase hide
// them (a separate window closes, and opens again back in Paint).

import { Floater, Spot, MARGIN } from "./floating.js";
import { setIcon } from "./uiicons.js";

export const FLOAT = "float";
export const WINDOW = "window";
export const POPOUT_TIP = "Pop out: its own window, floating over the map or anywhere else; "
  + "closing it puts it back here";
const TIPS = { [FLOAT]: "Make it a separate window (it can go anywhere, another monitor too)",
  [WINDOW]: "Float it over the map instead" };
const CASCADE = 28;   // px between pop-outs at their first places

function geometryOf(text) {
  const m = /^(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)$/.exec(String(text || ""));
  return m ? [Number(m[1]), Number(m[2]), Number(m[3]), Number(m[4])] : null;
}

export class PopOut {
  // ctx: {frame, settings(), setSetting(k, v), watch(win), note(text), all() -> every PopOut,
  //       mode()}
  // opts: {content (the element that leaves), undock(), dock(), width() (it starts as wide
  //        as its panel), tall, stashKey}
  constructor(ctx, key, title, opts) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.key = key;
    this.title = title;
    this.opts = opts;
    this.kind = null;       // null while it is in its panel
    this.hidden = false;    // stashed, or not in Paint
    this.win = null;        // the separate window, while it is one and shown
    const saved = (ctx.settings().popouts || {})[key];
    this.geometry = saved && typeof saved.geometry === "string" ? saved.geometry : null;
    const f = this.floater = new Floater(this.frame, `popout:${key}`, title, {
      resizable: true, tall: !!opts.tall,
      onClose: () => this.close(),
      onStash: () => this.frame.stash.stash(opts.stashKey || key),
    });
    f.el.classList.add("hx-popout");
    f.el.dataset.popout = key;
    this.kindButton = f.addTool("popout-window", () => this.toggleKind(), () => TIPS[this.kind || FLOAT]);
    // A holder for the content while it is out but not shown (stashed, or not in Paint).
    this.away = document.createElement("div");
  }

  savedKind() {
    const saved = (this.ctx.settings().popouts || {})[this.key];
    const kind = saved && saved.kind;
    return kind === FLOAT || kind === WINDOW ? kind : null;
  }

  // ------------------------------------------------------------ out and back
  pop(kind = FLOAT) {
    if (this.kind !== null) {
      this.setKind(kind);
      return;
    }
    const f = this.floater;
    f.minWidth = this.opts.width();
    if (!f.size) f.width = f.minWidth;
    this.opts.undock();
    if (f.spot === null) {
      // A first place: cascading from the top left, so pop-outs don't hide each other.
      const n = this.ctx.all().filter((p) => p !== this && p.kind === FLOAT).length;
      f.place = new Spot(MARGIN + CASCADE * n, MARGIN + CASCADE * n, "left", "top");
    }
    this.enter(kind);
    this.save();
  }

  close() {
    if (this.kind === null) return;
    this.leave();
    this.kind = null;
    this.hidden = false;
    this.opts.dock();
    this.save();
  }

  toggleKind() {
    this.setKind(this.kind === FLOAT ? WINDOW : FLOAT);
  }

  setKind(kind) {
    if (kind === this.kind || this.kind === null) return;
    this.leave();
    this.enter(kind);
    this.save();
  }

  enter(kind) {
    this.kind = kind;
    setIcon(this.kindButton.firstChild, kind === FLOAT ? "popout-window" : "popout-float");
    this.hidden = null;   // shown or hidden by refresh, from scratch
    this.refresh();
  }

  leave() {
    if (this.win) this.closeWindow();
    this.floater.hide();
  }

  // ------------------------------------------------------------ shown or not
  shouldShow() {
    return this.ctx.mode() === "paint" && !this.frame.stash.isStashed(this.opts.stashKey || this.key);
  }

  // Shown in Paint unless stashed; hidden (where it is) otherwise.
  refresh() {
    if (this.kind === null) return;
    const shown = this.shouldShow();
    if (this.hidden === !shown) return;
    this.hidden = !shown;
    const content = this.opts.content;
    if (!shown) {
      if (this.win) this.closeWindow();
      this.floater.hide();
      this.away.appendChild(content);
      return;
    }
    if (this.kind === WINDOW && this.openWindow()) return;
    if (this.kind === WINDOW) {   // the browser wouldn't open a window: it floats instead
      this.kind = FLOAT;
      setIcon(this.kindButton.firstChild, "popout-window");
      this.ctx.note(`${this.title} can't have a window of its own here; it floats over the map instead.`);
      this.save();
    }
    this.floater.body.appendChild(content);
    this.floater.readSpot();
    if (!this.floater.size) this.floater.width = this.floater.minWidth;
    this.floater.show();
    this.floater.raise();
  }

  // ------------------------------------------------------------ the separate window
  openWindow() {
    const main = window;
    let g = geometryOf(this.geometry);
    if (!g) {   // the first time: as wide as its panel, centered on the main window
      const w = Math.max(240, this.floater.minWidth || 0, this.opts.content.offsetWidth || 0);
      const h = Math.max(200, Math.min(main.innerHeight, 640));
      g = [w, h, Math.round(main.screenX + (main.outerWidth - w) / 2),
        Math.round(main.screenY + (main.outerHeight - h) / 2)];
    }
    const [w, h, x, y] = g;
    let win = null;
    try {
      win = main.open("", `hexplore-${this.key.replace(/[^a-z0-9]+/gi, "-")}`,
        `popup=yes,width=${w},height=${h},left=${x},top=${y}`);
    } catch (e) {
      win = null;
    }
    if (!win) return false;
    const doc = win.document;
    doc.open();
    doc.write("<!DOCTYPE html><html><head><meta charset=\"utf-8\"></head><body></body></html>");
    doc.close();
    doc.title = this.title;
    // The page's styles and theme, kept in step while it is open.
    for (const s of document.querySelectorAll("link[rel=stylesheet], style")) {
      if (s.tagName === "LINK") {
        const l = doc.createElement("link");
        l.rel = "stylesheet";
        l.href = s.href;
        doc.head.appendChild(l);
      } else doc.head.appendChild(doc.importNode(s, true));
    }
    const copyTheme = () => {
      doc.documentElement.setAttribute("style", document.documentElement.getAttribute("style") || "");
      if (document.documentElement.dataset.theme) doc.documentElement.dataset.theme = document.documentElement.dataset.theme;
    };
    copyTheme();
    this.themeWatch = new MutationObserver(copyTheme);
    this.themeWatch.observe(document.documentElement, { attributes: true, attributeFilter: ["style", "data-theme"] });
    doc.body.className = `${document.body.className} hx-popout-window`;
    const holder = doc.createElement("div");
    holder.className = "hx-popout-body";
    holder.dataset.popout = this.key;
    doc.body.appendChild(holder);
    holder.appendChild(this.opts.content);
    this.win = win;
    this.ctx.watch(win);
    // Its own close button: back into its panel, as the x does.
    win.addEventListener("pagehide", () => {
      if (this.win !== win) return;
      this.geometry = this.windowGeometry() || this.geometry;
      this.win = null;
      this.stopWatching();
      this.close();
    });
    const keep = () => {
      this.geometry = this.windowGeometry() || this.geometry;
      clearTimeout(this.keepTimer);
      this.keepTimer = setTimeout(() => this.save(), 400);
    };
    win.addEventListener("resize", keep);
    this.moveTimer = setInterval(() => {   // the browser says nothing when it only moves
      if (this.win && this.windowGeometry() !== this.geometry) keep();
    }, 1000);
    return true;
  }

  windowGeometry() {
    const win = this.win;
    if (!win || win.closed) return null;
    return `${win.outerWidth}x${win.outerHeight}+${win.screenX}+${win.screenY}`;
  }

  closeWindow() {
    const win = this.win;
    this.geometry = this.windowGeometry() || this.geometry;
    this.win = null;
    this.stopWatching();
    // Its element comes home before the window goes.
    this.away.appendChild(this.opts.content);
    try {
      win.close();
    } catch (e) { /* gone already */ }
  }

  stopWatching() {
    if (this.themeWatch) this.themeWatch.disconnect();
    this.themeWatch = null;
    clearInterval(this.moveTimer);
  }

  // ------------------------------------------------------------ remembering
  forget() {
    const pops = Object.assign({}, this.ctx.settings().popouts || {});
    if (this.key in pops) {
      delete pops[this.key];
      this.ctx.setSetting("popouts", pops);
    }
  }

  save() {
    const pops = Object.assign({}, this.ctx.settings().popouts || {});
    if (this.kind === null) delete pops[this.key];
    else pops[this.key] = { kind: this.kind, geometry: this.windowGeometry() || this.geometry };
    this.ctx.setSetting("popouts", pops);
    this.floater.save();
  }

  // View > Reset Panel Layout: back in its panel, its window's place forgotten.
  reset() {
    this.close();
    this.geometry = null;
    this.floater.reset();
  }
}
