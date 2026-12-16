// Tooltips (12.10): on every control, as the old screen's (legacy_ui/widgets.Tooltip and
// legacy_ui/tips.py): shown when the pointer rests on the control for 0.6 s, under it, in the
// theme's field color with a border, kept inside the window (flipped above the control
// near the bottom, moved in from the sides, wrapped when wider than the window), and
// gone when the pointer leaves or presses. A text may be a function, worked out when it
// shows, and may name a command's keys as "{key:view.labels}": " (C)" in the layout in
// use, or nothing when the command has no key.

export const DELAY = 600;    // ms (Tooltip.DELAY)
const WRAP = 360;            // px: long tips wrap to this width (tips.WRAP)
const KEY = /\{key:([a-z_.]+)\}/g;

export class Tips {
  constructor(keyLabel) {
    this.keyLabel = keyLabel;   // fn(cid) -> "W or 2", or ""
    this.el = document.createElement("div");
    this.el.className = "hx-tip";
    this.el.setAttribute("role", "tooltip");
    document.body.appendChild(this.el);
    this.over = null;      // the control the pointer is on
    this.timer = null;
    this.shownFor = null;
    this.watch(window);
  }

  // Every window with controls: the main one, and a pop-out's (14.11), where its
  // tooltips show.
  watch(win) {
    const doc = win.document;
    doc.addEventListener("pointerover", (e) => this.enter(e.target), true);
    doc.addEventListener("pointerdown", () => this.hide(), true);
    doc.addEventListener("wheel", () => this.hide(), { capture: true, passive: true });
    win.addEventListener("blur", () => this.hide());
  }

  // Give `el` a tooltip (a later one replaces the earlier).
  add(el, text) {
    el.hxTip = text;
    el.dataset.tip = "";
    return el;
  }

  // "Swatch Tool (2)": a text with the command's keys, or just the text.
  tip(cid, text) {
    return () => {
      const keys = this.keyLabel(cid);
      return keys ? `${text} (${keys})` : text;
    };
  }

  format(text) {
    return text.replace(KEY, (_m, cid) => {
      const keys = this.keyLabel(cid);
      return keys ? ` (${keys})` : "";
    });
  }

  textOf(el) {
    const t = typeof el.hxTip === "function" ? el.hxTip() : el.hxTip;
    return t ? this.format(t) : "";
  }

  enter(target) {
    if (this.frozen) return;   // Space held (13.09): no new tooltip opens
    const el = target && target.closest ? target.closest("[data-tip]") : null;
    if (el === this.over) return;
    this.hide();
    this.over = el;
    if (el) this.timer = setTimeout(() => this.show(el), DELAY);
  }

  hide() {
    clearTimeout(this.timer);
    this.timer = null;
    this.over = null;
    this.shownFor = null;
    this.el.classList.remove("hx-shown");
  }

  show(el) {
    this.timer = null;
    if (!el.isConnected || el.offsetParent === null) return;
    const text = this.textOf(el);
    if (!text) return;
    const tip = this.el;
    // In the control's own window (a pop-out's may be another).
    const doc = el.ownerDocument;
    if (tip.ownerDocument !== doc || !tip.isConnected) doc.body.appendChild(tip);
    tip.textContent = text;
    const view = doc.defaultView || window;
    const W = view.innerWidth, H = view.innerHeight;
    tip.style.maxWidth = `${Math.min(WRAP, W - 24)}px`;
    tip.style.left = "0px";
    tip.style.top = "0px";
    tip.classList.add("hx-shown");
    const r = el.getBoundingClientRect();
    const w = tip.offsetWidth, h = tip.offsetHeight;
    let x = r.left + 6, y = r.bottom + 4;
    if (y + h > H - 2) y = Math.max(2, r.top - 4 - h);   // flipped above, near the bottom
    x = Math.max(2, Math.min(x, W - w - 2));
    tip.style.left = `${Math.round(x)}px`;
    tip.style.top = `${Math.round(y)}px`;
    this.shownFor = el;
  }

  // The tooltip on screen, for the tests.
  shown() {
    return this.shownFor ? { text: this.el.textContent, rect: this.el.getBoundingClientRect().toJSON() } : null;
  }
}
