// Hex details (14.07), as the old screen's form (legacy_ui/details.py's DetailsForm): the
// right panel's follows the selection (one hex or several). Its sections are in one order
// and folded the same in every Hex details on screen ("details_sections", shared with the
// old screen), dragged up and down by their headers (8.05); the sections and the notes are
// two sides, each scrolling on its own, the notes below when it is narrow (8.06). Edits
// take effect as you type, each box's typing one undo step, sealed when the box is left.
// What it shows and does is the engine's (door_details.py); the tags' checklist is the
// tag piece's (14.05), the only place tags go on hexes by hand.
//
// This step's sections: Coordinates, Name (with the attachment), Tags and Notes. Portals,
// Fields, Icons and Open in window come in 14.08.

import { Description } from "./panels.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { tellBox } from "./dialogs.js";
import { follow } from "./floating.js";
import { TagChecklist } from "./tags.js";

export const DETAILS_SECTIONS = ["Coordinates", "Name", "Portals", "Fields", "Icons", "Tags"];
const BUILT = new Set(["Coordinates", "Name", "Tags"]);   // the rest come in 14.08
const RENAMED = { Links: "Portals" };
const NOTES = "Notes";
const SPLIT_WIDTH = 560;   // wide enough for the notes at the side (8.06)
const MIN_SIDE = 200;      // what dragging the divider leaves each side, at least
const DRAG_SLOP = 4;
const MIXED = "(mixed)";
const HEAD_TIP = "Click to fold or unfold it; drag it up or down to move it";
const TIPS = {
  more: "Show more about the hex, or less",
  name: "The hex's name",
  attachment: "A file or a web link that goes with this hex",
  "Browse...": "Pick a file to attach", Open: "Open the attachment", Clear: "Take the attachment off",
  inherit: "Copy the big hex's paint and tags onto this one",
  notes: "type here",
};

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function smallButton(text) {
  const b = el("button", "hx-button hx-small", text);
  b.type = "button";
  return b;
}

// The order and folds of Hex details' sections, the notes' share of the width and More
// (details.details_layout, details_split), from the settings.
export function detailsLayout(settings) {
  const saved = settings.details_sections && typeof settings.details_sections === "object"
    ? settings.details_sections : {};
  let order = Array.isArray(saved.order) ? saved.order.map((t) => RENAMED[t] || t) : [];
  order = [...new Set(order)].filter((t) => DETAILS_SECTIONS.includes(t));
  order = order.concat(DETAILS_SECTIONS.filter((t) => !order.includes(t)));
  const folded = new Set(Array.isArray(saved.folded)
    ? saved.folded.map((t) => RENAMED[t] || t).filter((t) => DETAILS_SECTIONS.includes(t) || t === NOTES) : []);
  const split = Number(settings.details_split);
  return { order, folded, split: Number.isFinite(split) ? Math.max(0.1, Math.min(0.9, split)) : 0.5,
    more: !!settings.details_more };
}

// A box tied to the hexes' value (details.BoundEntry, BoundText): "(mixed)" when they
// differ, a grey hint (the hexes' placeholder name) while it is empty and not being typed
// in; neither is ever stored. While it is being typed in, a new value for the same text
// leaves it alone.
class BoundBox {
  constructor(box, { onChange, onDone, parse = (t) => t }) {
    this.box = box;
    this.parse = parse;
    this.mixed = false;
    this.hinting = false;
    this.hint = "";
    box.addEventListener("focus", () => {
      if (this.mixed || this.hinting) this.plain();
    });
    box.addEventListener("blur", () => {
      onDone();
      if (!box.value && this.hint && !this.mixed) this.load("", false, this.hint);
    });
    box.addEventListener("input", () => {
      if (this.mixed || this.hinting) {
        this.mixed = this.hinting = false;
        this.look();
      }
      onChange(box.value);
    });
    if (box.tagName === "INPUT") {
      box.addEventListener("keydown", (e) => { if (e.key === "Enter") onDone(); });
    }
  }

  focused() {
    return document.activeElement === this.box;
  }

  load(value, mixed, hint = "") {
    this.hint = hint;
    const focus = this.focused();
    if (focus && !mixed && !this.mixed && !this.hinting && this.parse(this.box.value) === this.parse(value)) return;
    this.mixed = mixed && !focus;
    this.hinting = !this.mixed && !focus && !value && !!hint;
    this.box.value = this.mixed ? MIXED : this.hinting ? hint : value;
    this.look();
  }

  plain() {
    this.mixed = this.hinting = false;
    this.box.value = "";
    this.look();
  }

  look() {
    this.box.classList.toggle("hx-mixed", this.mixed);
    this.box.classList.toggle("hx-hinting", this.hinting);
  }

  value() {
    return this.mixed || this.hinting ? "" : this.box.value;
  }
}

export class DetailsForm {
  // ctx: {frame, ask(op, args), tagPiece, settings(), view() -> {style, radius},
  //       selection() -> {hexes, anchor}, note(text), forms (every form on screen)}
  // `fixed`: the hexes a window was opened for (14.08); otherwise the selection's.
  constructor(ctx, { fixed = null, big = false } = {}) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.fixed = fixed;
    this.data = null;
    this.asked = 0;
    this.again = false;
    this.waiting = false;
    const root = this.el = el("div", "hx-details");
    this.left = el("div", "hx-details-sections");
    this.box = el("div", "hx-details-box");
    this.left.appendChild(this.box);
    this.divider = el("div", "hx-details-divider");
    this.notesSide = el("div", "hx-details-notes");
    root.append(this.left, this.divider, this.notesSide);
    this.placeholder = el("div", "hx-muted hx-details-placeholder");
    this.left.appendChild(this.placeholder);
    this.sections = new Map();
    for (const title of DETAILS_SECTIONS) if (BUILT.has(title)) this.sections.set(title, this.section(title));
    this.notesSection = this.section(NOTES, false);
    this.notesSide.appendChild(this.notesSection.el);
    this.buildCoordinates();
    this.buildName();
    this.buildTags(big);
    this.buildNotes();
    this.dropLine = el("div", "hx-drop-line hx-hidden");
    this.box.appendChild(this.dropLine);
    this.splitDrag();
    this.wide = null;
    new ResizeObserver(() => this.placeSides()).observe(root);
    if (ctx.forms) ctx.forms.add(this);
    this.applyLayout();
  }

  close() {
    this.checklist.close();
    if (this.ctx.forms) this.ctx.forms.delete(this);
  }

  // ------------------------------------------------------------ sections (8.05)
  section(title, movable = true) {
    const sec = el("div", "hx-details-section");
    sec.dataset.section = title;
    const head = el("div", "hx-section-head hx-details-head");
    const chevron = uiIcon("chevron-down-10");
    const label = el("span", "hx-section-title", title.toUpperCase());
    head.append(chevron, label);
    this.frame.tips.add(head, HEAD_TIP);
    this.frame.tips.add(label, HEAD_TIP);
    const body = el("div", "hx-section-body hx-details-body");
    sec.append(head, body);
    head.addEventListener("pointerdown", (e) => this.pressHead(e, title, movable));
    return { el: sec, head, body, chevron, title };
  }

  pressHead(e, title, movable) {
    if (e.button !== 0 || e.target.closest("button")) return;
    e.preventDefault();
    const y0 = e.clientY;
    let moving = false, index = null;
    follow(e, (ev) => {
      if (!movable) return;
      if (!moving && Math.abs(ev.clientY - y0) > DRAG_SLOP) moving = true;
      if (!moving) return;
      const shown = this.shownSections();
      index = shown.length;
      for (let i = 0; i < shown.length; i++) {
        const r = shown[i].el.getBoundingClientRect();
        if (ev.clientY < r.top + r.height / 2) { index = i; break; }
      }
      const br = this.box.getBoundingClientRect();
      const y = index < shown.length ? shown[index].el.getBoundingClientRect().top
        : shown[shown.length - 1].el.getBoundingClientRect().bottom;
      this.dropLine.style.top = `${y - br.top - 1}px`;
      this.dropLine.classList.remove("hx-hidden");
    }, () => {
      this.dropLine.classList.add("hx-hidden");
      if (!moving) {
        this.toggle(title);
        return;
      }
      if (index !== null) this.move(title, index);
    });
  }

  shownSections() {
    return [...this.sections.values()].filter((s) => !s.el.classList.contains("hx-hidden"))
      .sort((a, b) => a.el.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  }

  // A section dragged to `index` among those shown: the order every Hex details follows.
  move(title, index) {
    const lay = detailsLayout(this.ctx.settings());
    const shown = this.shownSections().map((s) => s.title);
    const from = shown.indexOf(title);
    const to = index > from ? index - 1 : index;
    if (to === from) return;
    const without = shown.filter((t) => t !== title);
    const before = without[to];   // the shown section it goes before (none: the end)
    const order = lay.order.filter((t) => t !== title);
    const at = before === undefined ? order.length : order.indexOf(before);
    order.splice(at, 0, title);
    this.save(order, lay.folded);
  }

  toggle(title) {
    const lay = detailsLayout(this.ctx.settings());
    const folded = new Set(lay.folded);
    if (folded.has(title)) folded.delete(title);
    else folded.add(title);
    this.save(lay.order, folded);
  }

  save(order, folded) {
    this.frame.setSetting("details_sections", { order: [...order], folded: [...folded].sort() });
    for (const f of this.ctx.forms || [this]) f.applyLayout();
  }

  // The sections in the shared order, folded as left; with no hex, only Coordinates.
  applyLayout() {
    const lay = detailsLayout(this.ctx.settings());
    const editing = !!(this.data && this.data.targets.length);
    for (const title of lay.order) {
      const sec = this.sections.get(title);
      if (!sec) continue;
      this.box.insertBefore(sec.el, this.dropLine);
      sec.el.classList.toggle("hx-hidden", !(editing || title === "Coordinates"));
    }
    for (const sec of [...this.sections.values(), this.notesSection]) {
      const f = lay.folded.has(sec.title);
      sec.body.classList.toggle("hx-hidden", f);
      sec.el.classList.toggle("hx-folded", f);
      setIcon(sec.chevron, f ? "chevron-right-10" : "chevron-down-10");
    }
    this.placeSides(true);
  }

  // ------------------------------------------------------------ two sides (8.06)
  placeSides(force = false) {
    const editing = !!(this.data && this.data.targets.length);
    const width = this.el.clientWidth;
    const wide = editing && width >= SPLIT_WIDTH;
    if (force || wide !== this.wide || editing !== this.editing) {
      this.wide = wide;
      this.editing = editing;
      this.el.classList.toggle("hx-split", wide);
      this.notesSide.classList.toggle("hx-hidden", !editing);
      this.divider.classList.toggle("hx-hidden", !wide);
    }
    if (wide) {
      const room = Math.max(1, width - this.divider.offsetWidth - 6);
      const share = detailsLayout(this.ctx.settings()).split;
      this.left.style.width = `${Math.max(MIN_SIDE, Math.min(room - MIN_SIDE, Math.round(room * share)))}px`;
    } else {
      this.left.style.width = "";
    }
  }

  splitDrag() {
    this.divider.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      const from = [e.clientX, this.left.offsetWidth];
      let share = null;
      follow(e, (ev) => {
        const room = Math.max(1, this.el.clientWidth - this.divider.offsetWidth - 6);
        const w = Math.max(MIN_SIDE, Math.min(room - MIN_SIDE, from[1] + ev.clientX - from[0]));
        this.left.style.width = `${w}px`;
        share = Math.round((w / room) * 10000) / 10000;
      }, () => {
        if (share !== null) this.frame.setSetting("details_split", share);
        for (const f of this.ctx.forms || []) if (f !== this) f.placeSides(true);
      });
    });
  }

  // ------------------------------------------------------------ the sections' parts
  buildCoordinates() {
    const b = this.sections.get("Coordinates").body;
    const head = el("div", "hx-details-readout-row");
    this.readout = el("div", "hx-details-readout");
    this.moreButton = smallButton("More");
    this.moreButton.addEventListener("click", () => {
      this.frame.setSetting("details_more", !this.ctx.settings().details_more);
      for (const f of this.ctx.forms || [this]) f.render();
    });
    this.frame.tips.add(this.moreButton, TIPS.more);
    head.append(this.readout, this.moreButton);
    this.summary = el("div", "hx-details-summary");
    b.append(head, this.summary);
  }

  buildName() {
    const b = this.sections.get("Name").body;
    const name = el("input", "hx-entry hx-details-name");
    name.type = "text";
    name.spellcheck = false;
    this.frame.tips.add(name, TIPS.name);
    this.name = new BoundBox(name, { onChange: (v) => this.set("name", v), onDone: () => this.seal() });
    const label = el("div", "hx-details-sub", "Attachment (file or link)");
    const att = el("input", "hx-entry hx-details-attachment");
    att.type = "text";
    att.spellcheck = false;
    this.frame.tips.add(att, TIPS.attachment);
    this.attachment = new BoundBox(att, { onChange: (v) => this.set("attachment", v),
      onDone: () => this.seal(), parse: (t) => t.trim() });
    const row = el("div", "hx-button-row");
    for (const [text, run] of [["Browse...", () => this.ask("details.browse", { hexes: this.targets() })],
      ["Open", () => this.open()],
      ["Clear", () => this.ask("details.set", { hexes: this.targets(), what: "attachment", value: "", merge: false })]]) {
      const btn = smallButton(text);
      btn.addEventListener("click", run);
      this.frame.tips.add(btn, TIPS[text]);
      row.appendChild(btn);
    }
    this.attWarning = el("div", "hx-warn hx-details-warning");
    b.append(name, label, att, row, this.attWarning);
  }

  buildTags(big) {
    const b = this.sections.get("Tags").body;
    this.tagRows = {};
    this.checklist = new TagChecklist(this.ctx.tagPiece, {
      rows: big ? 8 : 7,
      check: (tid) => this.tagRows[tid] || "off",
      tip: (tid) => (this.tagRows[tid] ? this.tagRows[tid].tip : ""),
      onToggle: (tid) => this.ask("details.tag", { hexes: this.targets(), tag: tid }),
      onMenu: (tid, x, y) => this.tagMenu(tid, x, y),
      hexes: () => this.targets(),
    });
    this.ruleNote = new Description(this.frame, "details.rules");
    this.libraryNote = new Description(this.frame, "details.library");
    this.inherit = smallButton("Use the big hex's paint and tags");
    this.inherit.classList.add("hx-details-inherit");
    this.inherit.addEventListener("click", () => this.ask("details.inherit", { hexes: this.targets() }));
    this.frame.tips.add(this.inherit, TIPS.inherit);
    b.append(this.checklist.el, this.ruleNote.el, this.libraryNote.el, this.inherit);
  }

  buildNotes() {
    const box = el("textarea", "hx-entry hx-details-notes-box");
    box.rows = 6;
    box.spellcheck = false;
    this.frame.tips.add(box, TIPS.notes);
    this.notes = new BoundBox(box, { onChange: (v) => this.set("notes", v), onDone: () => this.seal() });
    this.notesSection.body.appendChild(box);
  }

  // The right-click menu of a tag's row (_on_tag_menu): Keep or Block for a rule tag,
  // then the tag's own items.
  async tagMenu(tid, x, y) {
    if (!tid || !this.targets().length) return;
    const r = await this.ctx.ask("details.tag_menu", { hexes: this.targets(), tag: tid });
    const m = r && r.ok ? r.value : null;
    if (!m) return;
    const items = m.items.map((it) => (it.sep ? { sep: true } : {
      label: it.label, enabled: () => it.enabled,
      run: () => (it.run ? this.checklist.run(it.run)
        : this.ask("details.override", { hexes: this.targets(), tag: tid, mode: it.override })),
    }));
    this.frame.menubar.popup(items, x, y, null);
  }

  // ------------------------------------------------------------ the hexes and requests
  targets() {
    if (this.data) return this.data.targets;
    return [];
  }

  wanted() {
    if (this.fixed) return { hexes: this.fixed, anchor: null };
    return this.ctx.selection();
  }

  ask(op, args) {
    return this.ctx.ask(op, args);
  }

  set(what, value) {
    const hexes = this.targets();
    if (hexes.length) this.ctx.ask("details.set", { hexes, what, value });
  }

  seal() {
    this.ctx.ask("details.seal", {});
  }

  async open() {
    const r = await this.ctx.ask("details.open", { target: this.attachment.value().trim() });
    const v = r && r.ok ? r.value : null;
    if (v && v.tell) await tellBox(v.tell.title, v.tell.text);
  }

  // What it shows, asked again (once at a time: asked meanwhile, it asks once more).
  refresh() {
    if (this.waiting) {
      this.again = true;
      return;
    }
    this.waiting = true;
    const want = this.wanted(), view = this.ctx.view();
    this.ctx.ask("details.of", { hexes: want.hexes, anchor: want.anchor, fixed: !!this.fixed,
      style: view.style, radius: view.radius }).then((r) => {
      this.waiting = false;
      if (r && r.ok && r.value) {
        this.data = r.value;
        this.render();
      }
      if (this.again) {
        this.again = false;
        this.refresh();
      }
    });
  }

  render() {
    const d = this.data;
    if (!d) return;
    const lay = detailsLayout(this.ctx.settings());
    const editing = d.targets.length > 0;
    this.readout.textContent = d.lines.join("\n");
    this.moreButton.classList.toggle("hx-hidden", !d.more.length);
    this.moreButton.textContent = lay.more ? "Less" : "More";
    this.summary.textContent = d.more.join("\n");
    this.summary.classList.toggle("hx-hidden", !(d.more.length && lay.more));
    this.placeholder.textContent = d.placeholder || "";
    this.placeholder.classList.toggle("hx-hidden", !d.placeholder);
    if (editing) {
      this.name.load(d.name[0], d.name[1], d.nameHint);
      this.attachment.load(d.attachment[0], d.attachment[1]);
      this.attWarning.textContent = d.attWarning;
      this.notes.load(d.notes[0], d.notes[1]);
      this.tagRows = d.tags.rows;
      for (const tid of d.tags.open) this.checklist.tree.openTo(tid);
      this.checklist.tree.render();
      this.checklist.refreshButtons();
      this.ruleNote.set([d.tags.note, ""]);
      this.libraryNote.set([d.library, ""]);
      this.inherit.classList.toggle("hx-hidden", !d.tags.inherit);
    }
    if (editing !== this.editingShown) {
      this.editingShown = editing;
      this.applyLayout();
    }
  }
}
