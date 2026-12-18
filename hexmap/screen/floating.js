// Floating panels (12.10): one piece for every panel that floats over the map (the hover
// window first, 12.14; later stages' panels too), as the old screen's (legacy_ui/floating.py).
//
// A Spot is where a panel sits: its distance from the nearer side (left or right) and
// the nearer edge (top or bottom) of the map, so it keeps to that corner when the window
// changes size and grows away from it when its content does. A panel is always kept
// inside the map. It is dragged by its header (its name, a grip, and buttons at the
// right: stash and close, and any the panel adds), and its place is remembered in the
// settings ("floating", by its key, shared with the old screen) once it has been
// dragged; until then it sits at its default place. Stashing puts it away with a button
// to bring it back (panels.js, Stash).

import { uiIcon } from "./uiicons.js";

// Follow a drag begun by a press: `move(e)` for each step, `done(e)` once let go. The
// window listens, so the drag goes on wherever the pointer goes; the press's own window,
// so a drag in a pop-out that is a separate window (14.11) is followed there.
export function follow(e, move, done) {
  const id = e.pointerId;
  const window = e.view || (e.target && e.target.ownerDocument && e.target.ownerDocument.defaultView)
    || globalThis.window;
  const onMove = (ev) => {
    if (ev.pointerId === id) move(ev);
  };
  const onUp = (ev) => {
    if (ev.pointerId !== id) return;
    window.removeEventListener("pointermove", onMove, true);
    window.removeEventListener("pointerup", onUp, true);
    window.removeEventListener("pointercancel", onUp, true);
    done(ev);
  };
  window.addEventListener("pointermove", onMove, true);
  window.addEventListener("pointerup", onUp, true);
  window.addEventListener("pointercancel", onUp, true);
}

export const MARGIN = 12;   // px between a floating panel and the map's edge
const STASH_TIP = "Stash: hide it, with a button at the top of the left panel to bring it back";

export class Spot {
  constructor(x = 0, y = 0, side = "left", anchor = "top") {
    this.x = Number(x);
    this.y = Number(y);
    this.side = ["left", "right", "center"].includes(side) ? side : "left";
    this.anchor = ["top", "bottom"].includes(anchor) ? anchor : "top";
  }

  static from(d, fallback) {
    if (!d || typeof d !== "object") return fallback.copy();
    const x = Number(d.x), y = Number(d.y);
    if (!Number.isFinite(x) || !Number.isFinite(y)) return fallback.copy();
    return new Spot(x, y, d.side || "left", ["top", "bottom"].includes(d.anchor) ? d.anchor : fallback.anchor);
  }

  // The spot of a w x h box dropped at (left, top) in a cw x ch map: kept inside, and
  // measured from the nearer side and edge.
  static at(left, top, w, h, cw, ch) {
    left = Math.min(Math.max(0, left), Math.max(0, cw - w));
    top = Math.min(Math.max(0, top), Math.max(0, ch - h));
    const [side, x] = left + w / 2 > cw / 2 ? ["right", cw - left - w] : ["left", left];
    const [anchor, y] = top + h / 2 > ch / 2 ? ["bottom", ch - top - h] : ["top", top];
    return new Spot(x, y, side, anchor);
  }

  copy() {
    return new Spot(this.x, this.y, this.side, this.anchor);
  }

  // (left, top) of a w x h box at this spot in a cw x ch map, kept inside.
  box(cw, ch, w, h) {
    let left = this.side === "left" ? this.x : this.side === "right" ? cw - this.x - w : (cw - w) / 2 + this.x;
    let top = this.anchor === "top" ? this.y : ch - this.y - h;
    left = Math.min(Math.max(0, left), Math.max(0, cw - w));
    top = Math.min(Math.max(0, top), Math.max(0, ch - h));
    return [left, top];
  }

  toDict() {
    return { x: Math.round(this.x), y: Math.round(this.y), anchor: this.anchor, side: this.side };
  }
}

// A panel floating over the map. `frame` is the screen's frame (its map area, settings,
// stash and tooltips); `key` names its place in the settings; `title` is in its header.
// Options: width (px; else its content's), place (a Spot until dragged), resizable (a
// corner to size it by; its size kept with its place as w and h), tall (it reaches down
// to the map's bottom until sized by hand: a popped-out Hex details), onClose,
// onStash (default: stash it under its key, with `symbol` on its button; false: no stash
// button), gripLast (the grip at the far right, as the hover window's), sideGrip (no
// header across the top: a slim grip at the left, with the header's buttons under it, as
// the Levels and Scales bar's, 14.02), and save(spot) /
// spot() for
// a panel that keeps its place under its own setting (the hover window's
// "hover_position").
export class Floater {
  constructor(frame, key, title, opts = {}) {
    this.frame = frame;
    this.key = key;
    this.title = title;
    this.opts = opts;
    this.width = opts.width || null;
    this.bounds = opts.bounds || (opts.inApp ? () => [window.innerWidth, window.innerHeight] : () => frame.mapSize());
    this.place = opts.place || new Spot(MARGIN, MARGIN, "right", "top");
    this.spot = null;        // null while at its default place
    this.visible = false;
    this.rect = [0, 0, 0, 0];
    this.drag = null;
    this.size = null;        // [w, h] once a resizable panel has been sized by hand
    const el = this.el = document.createElement("div");
    el.className = "hx-float" + (opts.inApp ? " hx-app-window" : "");
    el.dataset.panel = key;
    const head = this.header = document.createElement("div");
    head.className = "hx-float-head";
    const name = document.createElement("span");
    name.className = "hx-float-title";
    name.textContent = opts.rawTitle ? title : title.toUpperCase();
    const grip = document.createElement("span");
    grip.className = "hx-float-grip";
    grip.appendChild(uiIcon("grip-row"));
    this.tools = document.createElement("span");
    this.tools.className = "hx-float-tools";
    if (opts.sideGrip) {   // a column at the left: the grip's dots in a column, the buttons under
      el.classList.add("hx-float-side");
      grip.replaceChildren(uiIcon("grip-column"));
      head.append(grip, this.tools);
    } else if (opts.gripLast) head.append(name, this.tools, grip);   // the hover window's header
    else head.append(name, grip, this.tools);
    this.body = document.createElement("div");
    this.body.className = "hx-float-body";
    el.append(head, this.body);
    if (opts.onClose) this.addTool("close", opts.onClose, "Close");
    if (opts.onStash !== false) {
      if (!opts.onStash) {   // stashed under its key, with its symbol on the button
        frame.stash.add(key, title, opts.symbol || "square", () => this.hide(), () => this.show());
      }
      const stash = opts.onStash || (() => frame.stash.stash(key));
      this.stashButton = this.addTool("stash", stash, STASH_TIP);
    }
    head.addEventListener("pointerdown", (e) => this.press(e));
    if (opts.resizable) {   // the corner to drag the size by (S7-128)
      const c = this.corner = document.createElement("span");
      c.className = "hx-float-corner";
      c.appendChild(uiIcon("resize-corner"));
      c.addEventListener("pointerdown", (e) => this.sizePress(e));
      el.appendChild(c);
    }
    (opts.host || (opts.inApp ? document.body : frame.mapHost)).appendChild(el);
    frame.floaters.push(this);
    this.readSpot();
    // Placed again when its content changes size (a name gets longer, a font arrives), so
    // a panel at the center or a right or bottom edge stays there.
    new ResizeObserver(() => this.layout()).observe(el);
  }

  // Another header button, left of the others (an interface icon with a second look
  // under the pointer).
  addTool(icon, run, tip) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "hx-symbol";
    b.dataset.tool = icon;
    b.appendChild(uiIcon(icon, { second: true }));
    b.addEventListener("pointerdown", (e) => e.stopPropagation());
    b.addEventListener("click", () => run());
    this.frame.tips.add(b, tip);
    this.tools.prepend(b);
    return b;
  }

  readSpot() {
    const saved = this.opts.spot ? this.opts.spot() : (this.frame.settings().floating || {})[this.key];
    this.spot = saved && typeof saved === "object" ? Spot.from(saved, this.place) : null;
    const w = saved ? Number(saved.w) : NaN, h = saved ? Number(saved.h) : NaN;
    this.size = this.opts.resizable && w > 0 && h > 0 ? [w, h] : null;
  }

  show() {
    if (this.opts.onStash === undefined && this.frame.stash.isStashed(this.key)) return;
    this.visible = true;
    this.el.classList.add("hx-shown");
    this.layout();
  }

  hide() {
    this.visible = false;
    this.el.classList.remove("hx-shown");
  }

  current() {
    return this.spot || this.place;
  }

  // Place the panel at its spot, kept inside its container.
  layout() {
    if (!this.visible) return;
    const [cw, ch] = this.bounds();
    const el = this.el;
    const width = this.size ? this.size[0] : this.width;
    el.style.width = width ? `${Math.min(cw, width)}px` : "";
    el.style.maxHeight = `${Math.max(80, ch - 2 * MARGIN)}px`;
    if (this.size) el.style.height = `${Math.min(ch, this.size[1])}px`;
    else if (this.opts.tall) {   // from its place down to the map's bottom margin
      const spot = this.current();
      const top = spot.anchor === "top" ? spot.y : MARGIN;
      el.style.height = `${Math.max(80, ch - top - MARGIN)}px`;
    } else el.style.height = "";
    const w = Math.min(cw, el.offsetWidth), h = el.offsetHeight;
    const [left, top] = this.current().box(cw, ch, w, h);
    this.rect = [left, top, left + w, top + h];
    el.style.left = `${Math.round(left)}px`;
    el.style.top = `${Math.round(top)}px`;
  }

  raise() {
    this.frame.raise(this);
  }

  press(e) {
    if (e.button !== 0) return;
    e.preventDefault();
    this.raise();
    this.drag = [e.clientX, e.clientY, this.rect[0], this.rect[1]];
    this.el.classList.add("hx-dragging");
    follow(e, (ev) => this.motion(ev), () => this.release());
  }

  motion(e) {
    if (!this.drag) return;
    const [x0, y0, left, top] = this.drag;
    this.moveTo(left + e.clientX - x0, top + e.clientY - y0);
  }

  release() {
    if (!this.drag) return;
    this.drag = null;
    this.el.classList.remove("hx-dragging");
    this.save();
  }

  // Move the panel's top left corner to (left, top) in its container (kept inside).
  moveTo(left, top) {
    const [cw, ch] = this.bounds();
    const [x0, y0, x1, y1] = this.rect;
    this.spot = Spot.at(left, top, x1 - x0, y1 - y0, cw, ch);
    this.layout();
    if (this.onMoved) this.onMoved();
  }

  // Drag the corner: wider or narrower, taller or shorter (kept inside the map).
  sizePress(e) {
    if (e.button !== 0) return;
    e.preventDefault();
    e.stopPropagation();
    this.raise();
    const x0 = e.clientX, y0 = e.clientY;
    const [left, top, right, bottom] = this.rect;
    const least = this.minWidth || 120;
    follow(e, (ev) => {
      const [cw, ch] = this.bounds();
      const w = Math.max(least, Math.min(cw - left, right - left + ev.clientX - x0));
      const h = Math.max(80, Math.min(ch - top, bottom - top + ev.clientY - y0));
      this.size = [Math.round(w), Math.round(h)];
      // Its top left corner stays where it is while it is sized.
      this.spot = Spot.at(left, top, w, h, cw, ch);
      this.layout();
    }, () => this.save());
  }

  // Back to its default place and size (not remembered until dragged again).
  reset() {
    this.spot = null;
    this.size = null;
    this.layout();
  }

  save() {
    if (!this.spot) return;
    const entry = Object.assign(this.spot.toDict(),
      this.size ? { w: this.size[0], h: this.size[1] } : {});
    if (this.opts.save) {
      this.opts.save(entry);
      return;
    }
    const places = Object.assign({}, this.frame.settings().floating || {});
    places[this.key] = entry;
    this.frame.setSetting("floating", places);
  }
}
