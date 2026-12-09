// The preview card (13.07, 13.08; the user's design, Stage 12 future list sections 5
// and 6): when the pointer rests on an item in a tool's strip for the tooltip delay
// (0.6 s), a card opens beside it, kept on screen as tooltips are (tips.js's placement:
// under the item, flipped above near the window's bottom, moved in from the sides). It
// stays open while the pointer is on the item or the card, and closes when the pointer
// leaves both. It takes the place of the strip items' tooltips (each item's status bar
// line stays).
//
// The card, about 300 px wide in the theme's colors: the title; a large picture (the
// item on a hex, drawn with the map's own drawing by the strip that owns it); and the
// folds "Inherited Tags & Fields" and "Inherited Icons", in the left panel sections'
// title style (muted, bold, capitals, a fold arrow). The words come from the engine. The
// folds can be clicked (the card stays open while the pointer is on it) and are
// remembered between sessions ("screen_card_folds", a setting of the new screen's own).
//
// One piece for every strip: `attach(item, source)`, where source is
// {content: () => Promise<{title, sections: [{key, title, lines}]}>,
//  picture: (content) => Node}.

import { DELAY } from "./tips.js";
import { uiIcon, setIcon } from "./uiicons.js";

export const CARD_W = 300;   // px (the user's design)
const GRACE = 150;           // ms to cross from the item to the card

export class PreviewCard {
  // ctx: {settings(), setSetting(key, value)}
  constructor(ctx) {
    this.ctx = ctx;
    const el = this.el = document.createElement("div");
    el.className = "hx-card";
    el.setAttribute("role", "tooltip");
    document.body.appendChild(el);
    this.pending = null;   // the item the pointer rests on, before the card opens
    this.timer = null;
    this.openFor = null;   // the item whose card is open
    this.onItem = false;
    this.onCard = false;
    this.closeTimer = null;
    this.opened = 0;       // cards opened, for the tests
    this.frozen = false;   // Space held (13.09): nothing opens or closes
    el.addEventListener("pointerenter", () => {
      this.onCard = true;
      clearTimeout(this.closeTimer);
    });
    el.addEventListener("pointerleave", () => {
      this.onCard = false;
      this.maybeClose();
    });
    // A press anywhere but on the card, a wheel or the window going: it closes, as a
    // tooltip does.
    document.addEventListener("pointerdown", (e) => {
      if (!el.contains(e.target)) this.close();
    }, true);
    document.addEventListener("wheel", (e) => {
      if (!el.contains(e.target)) this.close();
    }, { capture: true, passive: true });
    window.addEventListener("blur", () => this.close());
  }

  attach(item, source) {
    item.hxCard = source;   // for the perf rows
    item.addEventListener("pointerenter", () => this.enter(item, source));
    item.addEventListener("pointerleave", () => this.leave(item));
  }

  enter(item, source) {
    this.onItem = true;
    this.overItem = item;
    if (this.frozen) return;   // Space held (13.09): no new card opens
    if (this.openFor === item) {
      clearTimeout(this.closeTimer);
      return;
    }
    this.close();
    this.pending = item;
    this.timer = setTimeout(() => this.open(item, source), DELAY);
  }

  leave(item) {
    this.onItem = false;
    if (this.overItem === item) this.overItem = null;
    if (this.frozen) return;
    if (this.pending === item) {
      clearTimeout(this.timer);
      this.pending = null;
    }
    if (this.openFor === item) this.maybeClose();
  }

  maybeClose() {
    if (this.frozen) return;
    clearTimeout(this.closeTimer);
    this.closeTimer = setTimeout(() => {
      if (!this.onItem && !this.onCard) this.close();
    }, GRACE);
  }

  close() {
    if (this.frozen) return;   // Space held (13.09): an open card stays
    clearTimeout(this.timer);
    clearTimeout(this.closeTimer);
    this.timer = null;
    this.pending = null;
    this.openFor = null;
    this.onCard = false;
    this.el.classList.remove("hx-shown");
  }

  // Space let go: the card closes unless the pointer is on it or its item.
  unfreeze() {
    this.frozen = false;
    if (this.openFor && !this.onCard && this.overItem !== this.openFor) this.close();
  }

  folds() {
    const f = this.ctx.settings().screen_card_folds;
    return new Set(Array.isArray(f) ? f : []);
  }

  async open(item, source) {
    this.timer = null;
    if (!item.isConnected || item.offsetParent === null) return;
    let content;
    try {
      content = await source.content();
    } catch (e) {
      return;
    }
    if (this.pending !== item || !content) return;   // the pointer left meanwhile
    this.pending = null;
    this.show(item, content, source.picture(content));
  }

  // Build the card and put it beside the item (as a tooltip is placed).
  show(item, content, picture) {
    const el = this.el;
    el.replaceChildren();
    const title = document.createElement("div");
    title.className = "hx-card-title";
    title.textContent = content.title;
    el.appendChild(title);
    if (picture) {
      const pic = document.createElement("div");
      pic.className = "hx-card-picture";
      pic.appendChild(picture);
      el.appendChild(pic);
    }
    const folded = this.folds();
    for (const s of content.sections) {
      const sec = document.createElement("div");
      sec.className = "hx-card-section";
      sec.dataset.section = s.key;
      const head = document.createElement("div");
      head.className = "hx-section-head hx-card-fold";
      const chevron = uiIcon(folded.has(s.key) ? "chevron-right-10" : "chevron-down-10");
      const name = document.createElement("span");
      name.className = "hx-section-title";
      name.textContent = s.title.toUpperCase();
      head.append(chevron, name);
      const lines = document.createElement("div");
      lines.className = "hx-card-lines";
      lines.textContent = s.lines.join("\n");
      lines.hidden = folded.has(s.key);
      head.addEventListener("click", () => {
        const f = this.folds();
        if (f.has(s.key)) f.delete(s.key);
        else f.add(s.key);
        lines.hidden = f.has(s.key);
        setIcon(chevron, f.has(s.key) ? "chevron-right-10" : "chevron-down-10");
        this.ctx.setSetting("screen_card_folds", ["tags", "icons"].filter((k) => f.has(k)));
        this.place(item);
      });
      sec.append(head, lines);
      el.appendChild(sec);
    }
    el.classList.add("hx-shown");
    this.openFor = item;
    this.opened += 1;
    this.place(item);
  }

  place(item) {
    const el = this.el;
    const W = window.innerWidth, H = window.innerHeight;
    el.style.left = "0px";
    el.style.top = "0px";
    const r = item.getBoundingClientRect();
    const w = el.offsetWidth, h = el.offsetHeight;
    let x = r.left + 6, y = r.bottom + 4;
    if (y + h > H - 2) y = Math.max(2, r.top - 4 - h);   // flipped above, near the bottom
    x = Math.max(2, Math.min(x, W - w - 2));
    el.style.left = `${Math.round(x)}px`;
    el.style.top = `${Math.round(y)}px`;
  }

  // The card on screen, for the tests and the perf rows.
  shown() {
    if (!this.openFor) return null;
    return {
      title: this.el.querySelector(".hx-card-title").textContent,
      sections: [...this.el.querySelectorAll(".hx-card-section")].map((s) => ({
        key: s.dataset.section,
        title: s.querySelector(".hx-section-title").textContent,
        lines: s.querySelector(".hx-card-lines").textContent.split("\n"),
        folded: s.querySelector(".hx-card-lines").hidden,
      })),
      rect: this.el.getBoundingClientRect().toJSON(),
    };
  }
}
