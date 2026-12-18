// The modes (14.09), as the old screen's (app.set_mode, overlay_column.OverlayPanels,
// ShowcaseCard): Paint is the whole app; Annotate and Showcase give the window to the map,
// with panels floating over it, each dragged, kept inside the map and remembered: the Find
// bar (Gemini's piece fills it), Hex details (Annotate's editable form, below the Find bar
// at its default place) or Showcase's read-only card, the Levels and Scales bar with its
// Scale part, the Stashed tray while something is stashed, and the message that stands in
// for the status bar. What each mode allows is the engine's (`modes.allows`); the mode is
// the screen's own, remembered ("mode").

import { Floater, Spot, MARGIN } from "./floating.js";
import { DetailsForm } from "./details.js";

export const ORDER = ["paint", "annotate", "showcase"];
const WIDTH = 370;   // the panels over the map (overlay_column.WIDTH)
const GAP = 8;       // between panels stacked at their default places

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

export class ModeScreen {
  // ctx: {frame, ask(op, args), link, map, note(text), settings(), setSetting(k, v),
  //       selection() -> {hexes, anchor}, detailsCtx, findBar, findShown(), onMode(mode),
  //       routeSample(canvas, route), leaving() (before another mode is asked for)}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.mode = "paint";
    this.cardDismissed = false;
    const frame = this.frame;
    // Showcase's card (stashed as "card").
    this.cardFloat = new Floater(frame, "card", "Hex details", { width: WIDTH,
      onClose: () => { this.cardDismissed = true; this.place(); },
      onStash: () => frame.stash.stash("card") });
    this.cardFloat.el.classList.add("hx-card-float");
    this.card = el("div", "hx-showcase-card");
    this.cardFloat.body.appendChild(this.card);
    frame.stash.add("card", "Hex details", "card", () => this.place(), () => this.place(), ["showcase"]);
    // Annotate's Hex details: the form of 14.07 and 14.08, editable, stretched to the
    // map's height (it scrolls inside itself).
    this.detailsFloat = new Floater(frame, "details", "Hex details", { width: WIDTH,
      onClose: () => this.showDetails(false), onStash: () => frame.stash.stash("details") });
    this.detailsFloat.el.classList.add("hx-annotate-details");
    this.details = null;   // made the first time it shows
    this.cardAsked = 0;
    // Full screen, Esc is the browser's: it leaves full screen without the page hearing
    // it. Leaving full screen in Showcase leaves Showcase, as Esc does there.
    this.full = false;
    document.addEventListener("fullscreenchange", () => {
      if (document.fullscreenElement) return;
      const was = this.full;
      this.full = false;
      if (was && this.mode === "showcase" && this.ctx.leaveShowcase) this.ctx.leaveShowcase();
    });
  }

  // ------------------------------------------------------------ the mode
  async set(mode) {
    if (!ORDER.includes(mode)) return null;
    if (mode !== this.mode && this.ctx.leaving) {
      if ((await this.ctx.leaving(mode)) === false) return null;
    }
    const r = await this.ctx.ask("mode.set", { mode });
    if (r && r.ok && r.value) this.apply(r.value.mode);
    return r;
  }

  step(delta) {
    const i = ORDER.indexOf(this.mode);
    return this.set(ORDER[(i + delta + ORDER.length) % ORDER.length]);
  }

  apply(mode) {
    if (!ORDER.includes(mode) || mode === this.mode && this.started) return;
    const old = this.mode;
    this.started = true;
    this.mode = mode;
    this.frame.setMode(mode);
    this.ctx.map.setMode(mode);
    this.cardDismissed = false;
    // Showcase fills the screen (fullscreen.enter), where the system allows it.
    if (mode === "showcase" && document.fullscreenEnabled && !document.fullscreenElement) {
      document.documentElement.requestFullscreen().then(() => { this.full = true; }).catch(() => {});
    } else if (old === "showcase" && document.fullscreenElement) {
      this.full = false;
      document.exitFullscreen().catch(() => {});
    }
    this.place();
    if (this.ctx.onMode) this.ctx.onMode(mode, old);
  }

  // ------------------------------------------------------------ the panels over the map
  annotateDetails() {
    const v = this.ctx.settings().annotate_details;
    return v === undefined || v === null ? true : !!v;
  }

  showDetails(on) {
    this.ctx.setSetting("annotate_details", !!on);
    if (on) this.frame.stash.unstash("details");
    this.place();
  }

  cardHex() {
    const sel = this.ctx.selection();
    if (sel.anchor && sel.hexes.some((h) => h[0] === sel.anchor[0] && h[1] === sel.anchor[1])) return sel.anchor;
    const hexes = [...sel.hexes].sort((a, b) => a[1] - b[1] || a[0] - b[0]);
    return hexes.length ? hexes[hexes.length - 1] : null;
  }

  // The selection changed: a new one brings the card back (show_selection).
  selectionChanged() {
    this.cardDismissed = false;
    this.place();
  }

  // Which panels show (OverlayPanels.relayout); the right panel's place in Paint.
  place() {
    const frame = this.frame, stashed = (k) => frame.stash.isStashed(k);
    frame.placeRight();
    // The Find bar goes first, so a panel at its default place can stand below it.
    if (this.ctx.findShown) this.ctx.findShown();
    const annotate = this.mode === "annotate", showcase = this.mode === "showcase";
    const details = annotate && this.annotateDetails() && !stashed("details");
    if (details) {
      if (!this.details) {
        this.details = new DetailsForm(this.ctx.detailsCtx);
        this.detailsFloat.body.appendChild(this.details.el);
      }
      this.stackBelowFind(this.detailsFloat);
      this.detailsFloat.show();
      this.fitHeight();
      this.details.refresh();
    } else this.detailsFloat.hide();
    const card = showcase && !this.cardDismissed && this.cardHex() && !stashed("card");
    if (card) {
      this.stackBelowFind(this.cardFloat);
      this.cardFloat.show();
      this.refreshCard();
    } else this.cardFloat.hide();
    if (this.ctx.placed) this.ctx.placed();
  }

  // At their default places, Hex details and the card stand below the Find bar.
  stackBelowFind(f) {
    const find = this.ctx.findBar;
    const below = find && find.visible && find.spot === null;
    f.place = new Spot(MARGIN, below ? MARGIN + find.el.offsetHeight + GAP : MARGIN, "right", "top");
  }

  // The Find bar came, went, moved or changed size: the panel below it follows.
  findBarChanged() {
    for (const f of [this.detailsFloat, this.cardFloat]) {
      if (!f.visible) continue;
      this.stackBelowFind(f);
      if (f === this.detailsFloat) this.fitHeight();
      f.layout();
    }
  }

  // Annotate's Hex details takes the map's height, less its place (fill=True).
  fitHeight() {
    const host = this.frame.mapHost;
    const top = this.detailsFloat.place.y;
    this.detailsFloat.body.style.height = `${Math.max(240, host.clientHeight - top - MARGIN - 34)}px`;
  }

  // ------------------------------------------------------------ Showcase's card
  async refreshCard() {
    const h = this.cardHex();
    if (!h) return;
    const mine = ++this.cardAsked;
    const r = await this.ctx.ask("card.hex", { h, count: this.ctx.selection().hexes.length });
    if (mine !== this.cardAsked || !r || !r.ok || !r.value) return;
    this.renderCard(r.value);
  }

  renderCard(d) {
    const tips = this.frame.tips;
    const c = this.card;
    c.replaceChildren();
    c.appendChild(el("div", "hx-sc-title" + (d.muted ? " hx-sc-muted" : ""), d.title));
    c.appendChild(el("div", "hx-muted hx-small-text", d.coords));
    if (d.note) c.appendChild(el("div", "hx-muted hx-small-text hx-sc-gap", d.note));
    if (d.routes.length) {
      const box = el("div", "hx-sc-gap");
      for (const r of d.routes) {
        const row = el("div", "hx-sc-route");
        if (this.ctx.routeSample && r.pts) row.appendChild(this.ctx.routeSample(r));
        row.appendChild(el("span", "", r.name));
        box.appendChild(row);
      }
      c.appendChild(box);
    }
    if (d.portals.length) {
      const box = el("div", "hx-sc-gap");
      for (const p of d.portals) {
        const line = el("div", "hx-sc-portal" + (p.end ? " hx-link" : ""), p.text);
        if (p.end) {
          line.style.color = p.color;
          line.addEventListener("click", () => this.ctx.goPortal(p.end));
          tips.add(line, "Go through this portal");
        }
        box.appendChild(line);
      }
      c.appendChild(box);
    }
    if (d.tags.length) {
      const box = el("div", "hx-sc-gap");
      for (const t of d.tags) {
        const row = el("div", "hx-sc-tag");
        row.appendChild(el("span", "", t.path));
        if (t.badge) {
          const badge = el("span", "hx-sc-badge", t.badge);
          tips.add(badge, t.tip);
          row.appendChild(badge);
        }
        box.appendChild(row);
      }
      c.appendChild(box);
    }
    if (d.lines.length) c.appendChild(el("div", "hx-sc-lines", d.lines.join("\n")));
    if (d.attachment) {
      const row = el("div", "hx-sc-attach");
      row.appendChild(el("span", "", d.attachment));
      const open = el("button", "hx-button hx-small", "Open");
      open.type = "button";
      open.addEventListener("click", () => this.ctx.openAttachment(d.target));
      tips.add(open, "Open it");
      row.appendChild(open);
      c.appendChild(row);
    }
    if (d.notes) {
      c.appendChild(el("div", "hx-details-sub", "Notes"));
      const notes = el("textarea", "hx-entry hx-sc-notes");
      notes.readOnly = true;
      notes.value = d.notes;
      notes.rows = Math.max(2, Math.min(16, d.notes.split("\n").reduce((n, l) => n + Math.max(1, Math.ceil(l.length / 40)), 0)));
      tips.add(notes, "type here");
      c.appendChild(notes);
    }
  }
}

