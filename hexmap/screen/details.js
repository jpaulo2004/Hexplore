// Hex details (14.07), as the old screen's form (legacy_ui/details.py's DetailsForm): the
// right panel's follows the selection (one hex or several). Its sections are in one order
// and folded the same in every Hex details on screen ("details_sections", shared with the
// old screen), dragged up and down by their headers (8.05); the sections and the notes are
// two sides, each scrolling on its own, the notes below when it is narrow (8.06). Edits
// take effect as you type, each box's typing one undo step, sealed when the box is left.
// What it shows and does is the engine's (door_details.py); the tags' checklist is the
// tag piece's (14.05), the only place tags go on hexes by hand.
//
// Its sections: Coordinates, Name (with the attachment), Tags and Notes (14.07); Portals,
// Fields and Icons, the New hex field and Portal windows, and Open in window (14.08). The
// icon editor (Edit icons...) is in iconeditor.js (15.09).

import { Description, dragReorder } from "./panels.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { messageBox, tellBox, takeTyping } from "./dialogs.js";
import { follow, Floater, Spot } from "./floating.js";
import { TagChecklist, TagPicker } from "./tags.js";

export const DETAILS_SECTIONS = ["Coordinates", "Name", "Portals", "Fields", "Icons", "Tags"];
const BUILT = new Set(DETAILS_SECTIONS);
const RENAMED = { Links: "Portals" };
const NOTES = "Notes";
const SPLIT_WIDTH = 560;   // wide enough for the notes at the side (8.06)
const MIN_SIDE = 200;      // what dragging the divider leaves each side, at least
const MIXED = "(mixed)";
const HEAD_TIP = "Click to fold or unfold it; drag it up or down to move it";
const TIPS = {
  more: "Show more about the hex, or less",
  window: "Open this hex in a window of its own",
  "Portal...": "Make a portal from this hex to another one",
  Go: "Go to the hex at the portal's other end", Remove: "Take the portal picked away",
  "Marker...": "The portal's mark on the map", "Default marker...": "The mark new portals get",
  portals: "The hex's portals: pick one, then Go, Marker... or Remove",
  "+ Field for this hex": "A new field for this hex, which can go on other hexes too",
  editRule: "Change this field and the hexes it goes on",
  removeLocal: "Remove this field",
  removeRule: "Remove this field: from the hexes picked, or from every hex it was given to",
  icons: "The hex's icons, top first (the first is drawn on top); double-click to edit them",
  editIcons: "Open the hex's icons in the icon editor",
  Up: "Draw it higher (over the others)", Down: "Draw it lower",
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
    this.big = big;
    this.buildCoordinates();
    this.buildName();
    this.buildPortals();
    this.buildFields();
    this.buildIcons();
    this.buildTags(big);
    this.buildNotes();
    // Its sections dragged up or down by their headers, a click folding one: the one
    // piece for every list dragged to reorder (panels.dragReorder, 14.11). Notes stays
    // on its own side, folding only.
    dragReorder(this.box, {
      rows: () => this.shownSections().map((x) => x.el),
      handle: ".hx-details-head", onClick: (title) => this.toggle(title),
      onDrop: (title, to) => this.moveTo(title, to),
    });
    dragReorder(this.notesSide, {
      rows: () => [this.notesSection.el], handle: ".hx-details-head", canDrag: () => false,
      onClick: (title) => this.toggle(title), onDrop: () => {},
    });
    this.splitDrag();
    this.wide = null;
    new ResizeObserver(() => this.placeSides()).observe(root);
    if (ctx.forms) ctx.forms.add(this);
    this.applyLayout();
  }

  close() {
    this.checklist.close();
    this.closed = true;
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
    sec.dataset.id = title;
    return { el: sec, head, body, chevron, title, movable };
  }

  shownSections() {
    return [...this.sections.values()].filter((s) => !s.el.classList.contains("hx-hidden"))
      .sort((a, b) => a.el.compareDocumentPosition(b.el) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1);
  }

  // A section dragged to `to` among those shown (counted without it): the order every
  // Hex details follows.
  moveTo(title, to) {
    const lay = detailsLayout(this.ctx.settings());
    const shown = this.shownSections().map((s) => s.title);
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
      this.box.appendChild(sec.el);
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
    if (!this.big) {   // the window has the hexes already
      const row = el("div", "hx-details-window-row");
      const open = smallButton("Open in window");
      open.addEventListener("click", () => this.targets().length && this.ctx.openWindow(this.targets()));
      this.frame.tips.add(open, TIPS.window);
      row.appendChild(open);
      b.appendChild(row);
    }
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

  // Portals (DetailsForm's Portals): the hex's portals, each in its marker's color, with
  // Portal..., Go, Marker... and Remove, and Default marker....
  buildPortals() {
    const b = this.sections.get("Portals").body;
    this.portalList = el("div", "hx-details-list hx-portal-list");
    this.portalList.dataset.words = "list";
    this.frame.tips.add(this.portalList, TIPS.portals);
    this.portalPicked = null;
    this.portalList.addEventListener("click", (e) => {
      const row = e.target.closest("[data-i]");
      if (!row) return;
      this.portalPicked = Number(row.dataset.i);
      this.renderPortals();
    });
    this.portalList.addEventListener("dblclick", (e) => {
      if (e.target.closest("[data-i]")) this.portalGo();
    });
    this.portalList.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const row = e.target.closest("[data-i]");
      if (!row) return;
      this.portalPicked = Number(row.dataset.i);
      this.renderPortals();
      const link = this.pickedPortal();
      if (!link) return;
      const menus = this.frame.menubar;
      menus.close();
      menus.popup([
        { label: "Go", enabled: () => !!link.canGo, run: () => this.portalGo() },
        { label: "Marker...", run: () => this.portalMarker() },
        { label: "Hidden from players", check: () => !!link.hidden, run: () => this.portalHidden(link) },
        { sep: true },
        { label: "Remove", run: () => this.portalRemove() },
      ], e.clientX, e.clientY, null);
    });
    const row = el("div", "hx-button-row");
    this.portalButtons = {};
    for (const [text, run] of [["Portal...", () => this.portalWindow()], ["Go", () => this.portalGo()],
      ["Marker...", () => this.portalMarker()], ["Remove", () => this.portalRemove()]]) {
      const btn = smallButton(text);
      btn.addEventListener("click", run);
      this.frame.tips.add(btn, TIPS[text]);
      this.portalButtons[text] = btn;
      row.appendChild(btn);
    }
    const row2 = el("div", "hx-button-row");
    const def = smallButton("Default marker...");
    def.addEventListener("click", () => this.ctx.defaultMarker());
    this.frame.tips.add(def, TIPS["Default marker..."]);
    row2.appendChild(def);
    this.portalNote = new Description(this.frame, "details.links");
    b.append(this.portalList, row, row2, this.portalNote.el);
  }

  // Fields: the standard fields, then each owner's under its heading, typed in place.
  buildFields() {
    const sec = this.sections.get("Fields");
    const b = sec.body;
    this.fieldsHelp = "";
    const help = () => this.fieldsHelp;
    // What a field is (the user's E3423444): on the header, its name and the note.
    this.frame.tips.add(sec.head, help);
    this.frame.tips.add(sec.head.querySelector(".hx-section-title"), help);
    this.fieldsBox = el("div", "hx-fields-grid");
    this.fieldsSig = null;
    this.fieldWidgets = new Map();
    this.fieldsNote = new Description(this.frame, "details.fields");
    this.frame.tips.add(this.fieldsNote.el, help);
    this.frame.tips.add(this.fieldsNote.label, help);
    const add = smallButton("+ Field for this hex");
    add.addEventListener("click", () => this.newField());
    this.frame.tips.add(add, TIPS["+ Field for this hex"]);
    b.append(this.fieldsBox, this.fieldsNote.el, add);
  }

  // Icons: the hex's own icons, top first, then those its tags and color give it.
  buildIcons() {
    const b = this.sections.get("Icons").body;
    this.iconList = el("div", "hx-details-list hx-icon-list");
    this.iconList.dataset.words = "list";
    this.frame.tips.add(this.iconList, TIPS.icons);
    this.iconPicked = null;   // [id, inherited]
    this.iconList.addEventListener("click", (e) => {
      const row = e.target.closest("[data-i]");
      if (!row) return;
      const it = this.data.icons.rows[Number(row.dataset.i)];
      this.iconPicked = it ? [it.id, it.inherited] : null;
      this.renderIcons();
    });
    this.iconList.addEventListener("dblclick", () => this.openIconEditor());
    this.iconList.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      e.stopPropagation();
      const row = e.target.closest("[data-i]");
      if (!row) return;
      const it = this.data.icons.rows[Number(row.dataset.i)];
      if (!it) return;
      this.iconPicked = [it.id, it.inherited];
      this.renderIcons();
      const menus = this.frame.menubar;
      menus.close();
      const items = it.inherited
        ? [{ label: it.off ? "Bring back" : "Delete", run: () => this.iconDelete() }]
        : [
          { label: "Edit icons...", run: () => this.openIconEditor() },
          { label: "Hidden from players", check: () => !!it.hidden, run: () => this.iconHidden(it) },
          { sep: true },
          { label: "Delete", run: () => this.iconDelete() },
        ];
      menus.popup(items, e.clientX, e.clientY, null);
    });
    const row = el("div", "hx-button-row");
    this.iconButtons = {};
    for (const [text, run] of [["Edit icons...", () => this.openIconEditor()],
      ["Up", () => this.iconMove(1)], ["Down", () => this.iconMove(-1)],
      ["Delete", () => this.iconDelete()]]) {
      const btn = smallButton(text);
      btn.addEventListener("click", run);
      this.iconButtons[text] = btn;
      row.appendChild(btn);
    }
    this.frame.tips.add(this.iconButtons["Edit icons..."], TIPS.editIcons);
    this.frame.tips.add(this.iconButtons.Up, TIPS.Up);
    this.frame.tips.add(this.iconButtons.Down, TIPS.Down);
    this.frame.tips.add(this.iconButtons.Delete, () => {
      const it = this.pickedIcon();
      if (it && it.inherited) {
        return it.off ? "Show this icon on this hex again"
          : "Take this icon off this hex only: its tag, swatch and color stay";
      }
      return "Delete the chosen icon from this hex";
    });
    this.iconNote = new Description(this.frame, "details.icons");
    b.append(this.iconList, row, this.iconNote.el);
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
      style: view.style, radius: view.radius, stampKeys: view.stampKeys }).then((r) => {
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

  // ------------------------------------------------------------ Portals
  pickedPortal() {
    const rows = this.data && this.data.portals ? this.data.portals.rows : [];
    if (this.portalPicked !== null && rows[this.portalPicked]) return rows[this.portalPicked];
    return rows.length === 1 ? rows[0] : null;
  }

  renderPortals() {
    const p = this.data.portals;
    if (this.portalPicked !== null && !p.rows[this.portalPicked]) this.portalPicked = null;
    this.portalList.replaceChildren(...p.rows.map((r, i) => {
      const cls = "hx-details-row" + (r.hidden ? " hx-ghost-row" : "")
        + (i === this.portalPicked ? " hx-picked" : "");
      const row = el("div", cls);
      row.append(el("span", "", r.text));
      if (r.hidden) row.append(el("span", "hx-ghost-badge", "(hidden)"));
      row.dataset.i = String(i);
      row.style.color = r.color;
      return row;
    }));
    const link = this.pickedPortal();
    const on = { "Portal...": p.single, Go: !!(link && link.canGo), "Marker...": !!link, Remove: !!link };
    for (const [text, b] of Object.entries(this.portalButtons)) b.disabled = !on[text];
    this.portalNote.set([p.note, ""]);
  }

  async portalGo() {
    const link = this.pickedPortal();
    if (!link) return;
    const r = await this.ctx.ask("details.portal_go", { hexes: this.targets(), end: link.end });
    if (r && r.ok && r.value && r.value.center) this.ctx.wentTo(r.value);
  }

  portalRemove() {
    const link = this.pickedPortal();
    if (link) this.ctx.ask("details.portal_remove", { hexes: this.targets(), end: link.end });
  }

  portalHidden(link) {
    if (link) {
      this.ctx.ask("details.portal_hidden",
        { hexes: this.targets(), end: link.end, hidden: !link.hidden });
    }
  }

  async portalMarker() {
    const link = this.pickedPortal();
    if (!link) return;
    const hexes = this.targets();
    const r = await this.ctx.ask("details.marker_window", { hexes, end: link.end });
    const w = r && r.ok ? r.value : null;
    if (!w) return;
    const got = await this.ctx.markerWindow(w);
    if (got) this.ctx.ask("details.marker_set", { hexes, end: link.end, shape: got.shape, color: got.color });
  }

  portalWindow() {
    if (this.targets().length === 1) return portalWindow(this, this.targets());
    return null;
  }

  // ------------------------------------------------------------ Fields
  renderFields() {
    const f = this.data.fields;
    this.fieldsHelp = f.help;
    const sig = JSON.stringify([f.standard ? f.standard.rows.map((r) => r.id) : null,
      f.groups.map((g) => [g.title, g.rule, g.fields.map((x) => [x.id, x.name, x.type, x.options, x.remove])])]);
    if (sig !== this.fieldsSig) {
      this.fieldsSig = sig;
      this.buildFieldRows(f);
    }
    if (f.standard) {
      for (const r of f.standard.rows) {
        const w = this.fieldWidgets.get(r.id);
        if (!w) continue;
        w.load(r);
        w.clear.classList.toggle("hx-invisible", !r.own);
        w.tipText = r.tip;
        w.clearTip = r.clearTip;
      }
    }
    for (const g of f.groups) for (const x of g.fields) {
      const w = this.fieldWidgets.get(x.id);
      if (w) w.load(x);
    }
    this.fieldsNote.set([f.note, ""]);
  }

  buildFieldRows(f) {
    const box = this.fieldsBox;
    box.replaceChildren();
    this.fieldWidgets = new Map();
    if (f.standard) {
      const head = el("div", "hx-muted hx-small-text hx-fields-title", f.standard.title);
      this.frame.tips.add(head, f.standard.help);
      box.appendChild(head);
      for (const r of f.standard.rows) {
        const label = el("div", "hx-fields-name", r.name);
        const w = this.fieldWidget(r, true);
        this.frame.tips.add(label, () => w.tipText || "");
        this.frame.tips.add(w.el, () => w.tipText || "");
        const clear = smallButton("x");
        clear.classList.add("hx-fields-x");
        clear.addEventListener("click", () => this.ask("details.standard_clear", { hexes: this.targets(), field: r.id }));
        this.frame.tips.add(clear, () => w.clearTip || "");
        w.clear = clear;
        box.append(label, w.el, clear);
        this.fieldWidgets.set(r.id, w);
      }
    }
    for (const g of f.groups) {
      const head = el("div", "hx-fields-title-row");
      head.appendChild(el("div", "hx-muted hx-small-text hx-fields-title", g.title));
      if (g.rule) {
        const edit = smallButton("Edit...");
        edit.addEventListener("click", () => this.newField(g.rule));
        this.frame.tips.add(edit, TIPS.editRule);
        head.appendChild(edit);
      }
      box.appendChild(head);
      for (const x of g.fields) {
        const w = this.fieldWidget(x, false);
        box.append(el("div", "hx-fields-name", x.name), w.el);
        if (x.remove) {
          const rm = smallButton("x");
          rm.classList.add("hx-fields-x");
          rm.addEventListener("click", () => this.removeField(x.id));
          this.frame.tips.add(rm, x.remove === "rule" ? TIPS.removeRule : TIPS.removeLocal);
          box.appendChild(rm);
        } else box.appendChild(el("span"));
        this.fieldWidgets.set(x.id, w);
      }
    }
  }

  // A field's box (details.FieldWidget): a tick for Yes/No, a list to pick from, or a
  // text box (a number checked as it is typed).
  fieldWidget(x, standard) {
    const send = (value, merge) => this.ctx.ask("details.field", {
      hexes: this.targets(), field: x.id, value, merge, standard,
    });
    if (x.type === "bool") {
      const b = el("button", "hx-check hx-fields-check");
      b.type = "button";
      b.setAttribute("role", "checkbox");
      const icon = uiIcon("ttk-check");
      b.appendChild(icon);
      const w = { el: b, on: false,
        load(r) {
          w.on = !!r.value && !r.mixed;
          b.setAttribute("aria-checked", r.mixed ? "mixed" : w.on ? "true" : "false");
          setIcon(icon, r.mixed ? "ttk-check-mixed" : w.on ? "ttk-check-on" : "ttk-check");
        } };
      b.addEventListener("click", () => send(!w.on, false));
      return w;
    }
    if (x.type === "choice") {
      const sel = el("select", "hx-select hx-fields-choice");
      const fill = (mixed, value) => {
        sel.replaceChildren(...["", ...x.options, ...(mixed ? [MIXED] : [])].map((o) => new Option(o, o)));
        sel.value = mixed ? MIXED : value;
      };
      if (!standard) this.frame.tips.add(sel, `${x.name}: pick one from the list`);
      sel.addEventListener("change", () => {
        if (sel.value !== MIXED) send(sel.value || null, false);
      });
      return { el: sel, load: (r) => fill(r.mixed, r.value) };
    }
    const box = el("input", "hx-entry hx-fields-box");
    box.type = "text";
    box.spellcheck = false;
    if (!standard) this.frame.tips.add(box, `${x.name}: type here`);
    const bound = new BoundBox(box, {
      onChange: (v) => send(v, true).then((r) => {
        box.classList.toggle("hx-invalid", !!(r && r.ok && r.value && r.value.invalid));
      }),
      onDone: () => this.seal(),
    });
    return { el: box, load: (r) => bound.load(r.value, r.mixed, r.hint || "") };
  }

  async removeField(fid) {
    const hexes = this.targets();
    let r = await this.ctx.ask("details.field_remove", { hexes, field: fid });
    const v = r && r.ok ? r.value : null;
    if (v && v.choose) {
      const how = await messageBox(v.choose.title, v.choose.text, v.choose.buttons.map(([label, value, tip]) => ({
        label, value, tip, cancel: value === null, main: value === "every",
      })), { plain: true });
      if (how) r = await this.ctx.ask("details.field_remove", { hexes, field: fid, how });
    }
  }

  newField(rule = null) {
    if (this.targets().length) return hexFieldWindow(this, this.targets(), rule);
    return null;
  }

  // ------------------------------------------------------------ Icons
  pickedIcon() {
    const rows = this.data && this.data.icons ? this.data.icons.rows : [];
    if (!this.iconPicked) return null;
    return rows.find((r) => r.id === this.iconPicked[0] && r.inherited === this.iconPicked[1]) || null;
  }

  renderIcons() {
    const ic = this.data.icons;
    if (!this.pickedIcon()) this.iconPicked = null;
    const picked = this.pickedIcon();
    this.iconList.replaceChildren(...ic.rows.map((r, i) => {
      const cls = "hx-details-row" + (r.inherited ? " hx-muted" : "")
        + (r.hidden ? " hx-ghost-row" : "") + (r === picked ? " hx-picked" : "");
      const row = el("div", cls);
      row.append(el("span", "", r.label));
      if (r.hidden) row.append(el("span", "hx-ghost-badge", "(hidden)"));
      row.dataset.i = String(i);
      return row;
    }));
    const inherited = !!(picked && picked.inherited);
    this.iconButtons.Delete.textContent = inherited && picked.off ? "Bring back" : "Delete";
    this.iconButtons["Edit icons..."].disabled = !ic.single;
    this.iconButtons.Up.disabled = this.iconButtons.Down.disabled = !ic.single || inherited;
    this.iconButtons.Delete.disabled = !ic.single;
    this.iconNote.set([ic.note, ""]);
  }

  openIconEditor() {
    if (this.data && this.data.icons && this.data.icons.single && this.ctx.openIconEditor) {
      this.ctx.openIconEditor(this.targets()[0]);
    }
  }

  iconMove(delta) {
    const it = this.pickedIcon();
    if (it && !it.inherited) this.ask("details.icon_move", { hexes: this.targets(), icon: it.id, delta });
  }

  iconDelete() {
    const it = this.pickedIcon();
    if (it) this.ask("details.icon_delete", { hexes: this.targets(), icon: it.id, inherited: it.inherited, off: it.off });
  }

  iconHidden(it) {
    if (it && !it.inherited) {
      this.ask("details.icon_hidden", { hexes: this.targets(), icon: it.id, hidden: !it.hidden });
    }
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
      this.renderPortals();
      this.renderFields();
      this.renderIcons();
    }
    if (this.onTitle) this.onTitle(d.title || "");
    if (editing !== this.editingShown) {
      this.editingShown = editing;
      this.applyLayout();
    }
  }
}

// ======================================================================= the windows
// The New hex field window (dialogs.HexFieldDialog, 11.09), or a field rule's Edit hex
// field window (without No): Name and Type (and Options), then "Apply to other hexes?"
// with No, All and Some; with All or Some the line counts the other hexes it reaches now
// and This Level / Each Level shows; Some shows the tag piece's checklist with its
// buttons (a tag made there starts ticked). No explanatory lines.
async function hexFieldWindow(form, hexes, rule) {
  const frame = form.frame, tips = frame.tips;
  const r = await form.ctx.ask("details.field_window", { hexes, field: rule });
  const w = r && r.ok ? r.value : null;
  if (!w) return null;
  let ui = null, picker = null;
  const got = { done: false };
  await messageBox(w.title, "", [
    { label: "Cancel", value: null, cancel: true, tip: "Close without changing anything" },
    { label: "OK", value: true, main: true, tip: "Keep the changes and close" },
  ], {
    cls: "hx-field-dialog",
    body: () => {
      const g = el("div", "hx-tag-window hx-field-window");
      const name = el("input", "hx-entry");
      name.type = "text";
      name.spellcheck = false;
      name.value = w.field ? w.field.name : "";
      tips.add(name, "Name: type here");
      takeTyping(name);
      const type = el("select", "hx-select hx-field-type");
      for (const [k, text] of w.types) type.appendChild(new Option(text, k));
      type.value = w.field ? w.field.type : "text";
      tips.add(type, "Type: pick one from the list");
      const optLabel = el("div", "hx-field-label hx-tag-label", "Options\n(one per line)");
      const options = el("textarea", "hx-entry hx-field-options");
      options.rows = 5;
      options.value = w.field && w.field.options ? w.field.options.join("\n") : "";
      tips.add(options, "Options (one per line): type here");
      options.addEventListener("keydown", (e) => { if (e.key === "Enter") e.stopPropagation(); });
      const apply = el("div", "hx-field-apply", w.apply);
      let reach = w.reach, level = w.level;
      const reachRow = el("div", "hx-radios");
      const reachRadios = w.reaches.map(([k, text, tip]) => {
        const b = el("button", "hx-check hx-radio hx-dialog-control");
        b.type = "button";
        b.setAttribute("role", "radio");
        const icon = uiIcon("ttk-radio");
        b.append(icon, el("span", "", text));
        tips.add(b, tip);
        b.addEventListener("click", () => { reach = k; sync(); });
        reachRow.appendChild(b);
        return [k, b, icon];
      });
      const levelRow = el("div", "hx-radios hx-field-levels");
      const levelRadios = w.levels.map(([k, text, tip]) => {
        const b = el("button", "hx-check hx-radio hx-dialog-control");
        b.type = "button";
        b.setAttribute("role", "radio");
        const icon = uiIcon("ttk-radio");
        b.append(icon, el("span", "", text));
        tips.add(b, tip);
        b.addEventListener("click", () => { level = k; sync(); });
        levelRow.appendChild(b);
        return [k, b, icon];
      });
      picker = new TagPicker(form.ctx.tagPiece, { tags: w.tags, rows: 8, onChange: () => count() });
      picker.el.classList.add("hx-field-tags");
      const error = el("div", "hx-warn hx-tag-error");
      let asked = 0;
      const count = async () => {
        const mine = ++asked;
        const c = await form.ctx.ask("details.field_count", { hexes, field: rule, reach, level, tags: picker.value() });
        if (mine === asked && c && c.ok && c.value) apply.textContent = c.value.apply;
      };
      const sync = () => {
        const choice = type.value === "choice";
        optLabel.classList.toggle("hx-hidden", !choice);
        options.classList.toggle("hx-hidden", !choice);
        for (const [k, b, icon] of reachRadios) {
          b.setAttribute("aria-checked", k === reach ? "true" : "false");
          setIcon(icon, k === reach ? "ttk-radio-on" : "ttk-radio");
        }
        for (const [k, b, icon] of levelRadios) {
          b.setAttribute("aria-checked", k === level ? "true" : "false");
          setIcon(icon, k === level ? "ttk-radio-on" : "ttk-radio");
        }
        levelRow.classList.toggle("hx-hidden", reach === "no");
        picker.el.classList.toggle("hx-hidden", reach !== "some");
        count();
      };
      type.addEventListener("change", sync);
      g.append(el("div", "hx-field-label hx-tag-label", "Name"), name,
        el("div", "hx-field-label hx-tag-label", "Type"), type, optLabel, options,
        apply, reachRow, levelRow, picker.el, error);
      sync();
      ui = { name, type, options, error, reach: () => reach, level: () => level };
      return { el: g, value: () => true };
    },
    before: async () => {
      const v = await form.ctx.ask("details.field_add", {
        hexes, field: rule, name: ui.name.value, type: ui.type.value, options: ui.options.value,
        reach: ui.reach(), level: ui.level(), tags: picker.value(),
      });
      const value = v && v.ok ? v.value : null;
      if (!v || !v.ok) return false;
      if (value && value.error) {
        ui.error.textContent = value.error;
        return false;
      }
      got.done = true;
      return true;
    },
  });
  if (picker) picker.close();
  return got.done;
}

// The Portal window (link_dialog.LinkDialog, 7.19): the far end of a new portal, picked
// on a simple map of the chosen Level (fill colors only, portals as dots; drag to move,
// scroll to zoom, click to choose), or typed in the advanced view's box in the
// coordinate style on show; one way or both.
const MAP_W = 440, MAP_H = 300, ZOOM_STEP = 1.15, MIN_SIZE = 1.5, MAX_SIZE = 80;

async function portalWindow(form, hexes) {
  const frame = form.frame, tips = frame.tips, ctx = form.ctx;
  const view = ctx.view();
  const r = await ctx.ask("details.portal_window", { hexes, style: view.style });
  const w = r && r.ok ? r.value : null;
  if (!w) return null;
  const h = hexes[0];
  let ui = null;
  const out = { made: false };
  await messageBox(w.title, "", [
    { label: "Cancel", value: null, cancel: true, tip: "Close without changing anything" },
    { label: "Make portal", value: true, main: true, tip: "Make portal" },
  ], {
    cls: "hx-portal-dialog",
    body: () => {
      const g = el("div", "hx-portal-window");
      const head = el("div", "hx-portal-head");
      const adv = checkbox("Advanced view", w.advanced);
      tips.add(adv.el, "“Advanced view”: tick to turn it on, untick to turn it off");
      head.append(el("span", "", w.head), adv.el);
      const levelRow = el("div", "hx-portal-level");
      const level = el("select", "hx-select");
      for (const [id, name] of w.levels) level.appendChild(new Option(name, id));
      level.value = w.level;
      tips.add(level, "Level: pick one from the list");
      levelRow.append(el("span", "", "Level"), level);
      // The basic view.
      const basic = el("div", "hx-portal-basic");
      const map = new PortalMap(ctx, (hx) => choose(hx));
      const chosenLine = el("div", "hx-portal-chosen");
      const help = new Description(frame, "link.help");
      help.set(w.help);
      basic.append(map.canvas, chosenLine, help.el);
      // The advanced view.
      const advanced = el("div", "hx-portal-advanced");
      const coords = el("input", "hx-entry hx-portal-coords");
      coords.type = "text";
      coords.value = w.coords;
      tips.add(coords, "Hex: type here");
      const place = new Description(frame, "link.place");
      place.set(w.place);
      const coordRow = el("div", "hx-portal-coord-row");
      coordRow.append(el("span", "", "Hex"), coords, el("span", "hx-muted hx-small-text", w.coordHint));
      advanced.append(coordRow, place.el);
      // One way or both.
      const oneWay = checkbox("One-way portal?", false);
      tips.add(oneWay.el, "“One-way portal?”: tick to turn it on, untick to turn it off");
      let way = "out";
      const ways = [["out", "From this hex to the chosen one"], ["in", "From the chosen one to this hex"]].map(([k, text]) => {
        const b = el("button", "hx-check hx-radio hx-dialog-control hx-portal-way");
        b.type = "button";
        b.setAttribute("role", "radio");
        const icon = uiIcon("ttk-radio");
        b.append(icon, el("span", "", text));
        tips.add(b, `Choose “${text}”`);
        b.addEventListener("click", () => { if (oneWay.on) { way = k; syncWays(); } });
        return [k, b, icon];
      });
      const syncWays = () => {
        for (const [k, b, icon] of ways) {
          b.disabled = !oneWay.on;
          b.setAttribute("aria-checked", k === way ? "true" : "false");
          setIcon(icon, k === way ? "ttk-radio-on" : "ttk-radio");
        }
      };
      oneWay.el.addEventListener("click", () => { oneWay.set(!oneWay.on); syncWays(); });
      adv.el.addEventListener("click", () => { adv.set(!adv.on); syncView(); });
      const error = el("div", "hx-warn hx-tag-error");
      g.append(head, levelRow, basic, advanced, oneWay.el, ...ways.map(([, b]) => b), error);
      let chosen = null;
      const choose = async (hx) => {
        chosen = hx;
        map.mark("chosen", hx);
        error.textContent = "";
        const c = await ctx.ask("details.portal_chosen", { level: level.value, h: hx });
        chosenLine.textContent = c && c.ok ? c.value.text : "";
        chosenLine.classList.toggle("hx-muted", !hx);
      };
      const showLevel = async () => {
        if (adv.on) return;
        await map.show(level.value);
        map.mark("here", h);   // the hex it starts from, white, on every Level
        choose(level.value === w.here ? null : h);
      };
      const syncView = () => {
        basic.classList.toggle("hx-hidden", adv.on);
        advanced.classList.toggle("hx-hidden", !adv.on);
        error.textContent = "";
        if (adv.on) takeTyping(coords);
        else showLevel();
      };
      level.addEventListener("change", showLevel);
      syncWays();
      syncView();
      ui = { level, adv, coords, oneWay, way: () => way, chosen: () => chosen, error };
      return { el: g, value: () => true };
    },
    before: async () => {
      const args = { hexes, level: ui.level.value, way: ui.oneWay.on ? ui.way() : "both",
        style: view.style, advanced: ui.adv.on };
      if (ui.adv.on) args.coords = ui.coords.value;
      else if (ui.chosen()) args.chosen = ui.chosen();
      const v = await ctx.ask("details.portal_add", args);
      const value = v && v.ok ? v.value : null;
      if (!v || !v.ok) return false;
      if (value && value.error) {
        ui.error.textContent = value.error;
        return false;
      }
      if (value && value.note) ctx.note(value.note);
      out.made = !!(value && value.made);
      return true;
    },
  });
  return out.made;
}

function checkbox(text, on) {
  const b = el("button", "hx-check hx-dialog-control");
  b.type = "button";
  b.setAttribute("role", "checkbox");
  const icon = uiIcon("ttk-check");
  b.append(icon, el("span", "", text));
  const box = { el: b, on: false,
    set(v) {
      box.on = !!v;
      b.setAttribute("aria-checked", box.on ? "true" : "false");
      setIcon(icon, box.on ? "ttk-check-on" : "ttk-check");
    } };
  box.set(on);
  return box;
}

// The Portal window's map (link_dialog.LinkMap): a Level's hexes at the Scale on show,
// in their fill colors, with the portals already there as dots.
class PortalMap {
  constructor(ctx, onChoose) {
    this.ctx = ctx;
    this.onChoose = onChoose;
    const dpr = window.devicePixelRatio || 1;
    const c = this.canvas = el("canvas", "hx-portal-map");
    c.width = Math.round(MAP_W * dpr);
    c.height = Math.round(MAP_H * dpr);
    c.style.width = `${MAP_W}px`;
    c.style.height = `${MAP_H}px`;
    this.size = 10;
    this.origin = [0, 0];
    this.data = null;
    this.marks = { here: null, chosen: null };
    c.addEventListener("pointerdown", (e) => this.press(e));
    c.addEventListener("wheel", (e) => {
      e.preventDefault();
      const r = c.getBoundingClientRect();
      this.zoom(e.deltaY < 0 ? 1 : -1, e.clientX - r.left, e.clientY - r.top);
    }, { passive: false });
  }

  async show(level) {
    const r = await this.ctx.ask("details.portal_map", { level });
    if (!r || !r.ok) return;
    this.data = r.value;
    const pointy = this.data.pointy;
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const [q, k] of this.data.fit) {
      const [x, y] = center(q, k, 1, pointy);
      x0 = Math.min(x0, x - 1); y0 = Math.min(y0, y - 1); x1 = Math.max(x1, x + 1); y1 = Math.max(y1, y + 1);
    }
    if (!Number.isFinite(x0)) { x0 = y0 = -1; x1 = y1 = 1; }
    const m = 16;
    this.size = Math.max(MIN_SIZE, Math.min(MAX_SIZE, (MAP_W - 2 * m) / Math.max(1e-6, x1 - x0),
      (MAP_H - 2 * m) / Math.max(1e-6, y1 - y0)));
    this.origin = [MAP_W / 2 - ((x0 + x1) / 2) * this.size, MAP_H / 2 - ((y0 + y1) / 2) * this.size];
    this.draw();
  }

  mark(which, h) {
    this.marks[which] = h;
    this.draw();
  }

  at(x, y) {
    if (!this.data) return null;
    const h = pixelHex(x - this.origin[0], y - this.origin[1], this.size, this.data.pointy);
    return this.data.hexes.some(([q, k]) => q === h[0] && k === h[1]) ? h : null;
  }

  draw() {
    const g = this.canvas.getContext("2d");
    const dpr = window.devicePixelRatio || 1;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const bg = cssVar("--hx-map", "#0d0f13");
    g.fillStyle = bg;
    g.fillRect(0, 0, MAP_W, MAP_H);
    if (!this.data) return;
    const pointy = this.data.pointy, s = this.size;
    const empty = this.ctx.emptyColor ? this.ctx.emptyColor() : "#262b35";
    const gap = s >= 4;
    for (const [q, k, fill, around] of this.data.hexes) {
      const [cx, cy] = this.pos(q, k);
      hexAt(g, cx, cy, s, pointy);
      let color = fill === null ? bg : (fill || empty);
      if (around) color = mix(color, bg, 0.45);
      g.fillStyle = color;
      g.fill();
      if (gap) {
        g.strokeStyle = bg;
        g.lineWidth = 1;
        g.stroke();
      }
    }
    const r = Math.max(2, s * 0.16);
    for (const [q, k, i, color, hollow] of this.data.dots) {
      const [cx0, cy0] = this.pos(q, k);
      const cx = cx0 + (0.36 - 0.36 * i) * s, cy = cy0 - 0.56 * s;
      g.beginPath();
      g.arc(cx, cy, r, 0, Math.PI * 2);
      g.fillStyle = hollow ? bg : color;
      g.fill();
      g.strokeStyle = color;
      g.lineWidth = 1.5;
      g.stroke();
    }
    for (const [which, color] of [["here", "#ffffff"], ["chosen", "#ffc940"]]) {
      const h = this.marks[which];
      if (!h) continue;
      const [cx, cy] = this.pos(h[0], h[1]);
      hexAt(g, cx, cy, s * 0.92, pointy);
      g.strokeStyle = color;
      g.lineWidth = 2;
      g.stroke();
    }
  }

  pos(q, k) {
    const [x, y] = center(q, k, this.size, this.data.pointy);
    return [x + this.origin[0], y + this.origin[1]];
  }

  press(e) {
    if (e.button !== 0) return;
    e.preventDefault();
    const r = this.canvas.getBoundingClientRect();
    let last = [e.clientX, e.clientY], moving = false;
    follow(e, (ev) => {
      const dx = ev.clientX - last[0], dy = ev.clientY - last[1];
      if (!moving && Math.abs(ev.clientX - e.clientX) + Math.abs(ev.clientY - e.clientY) < 4) return;
      moving = true;
      this.origin[0] += dx;
      this.origin[1] += dy;
      last = [ev.clientX, ev.clientY];
      this.draw();
    }, (ev) => {
      if (moving) return;
      const h = this.at(ev.clientX - r.left, ev.clientY - r.top);
      if (h) this.onChoose(h);
    });
  }

  zoom(steps, x, y) {
    const want = Math.max(MIN_SIZE, Math.min(MAX_SIZE, this.size * ZOOM_STEP ** steps));
    const f = want / this.size;
    if (Math.abs(f - 1) < 1e-9) return;
    this.size = want;
    this.origin = [x + (this.origin[0] - x) * f, y + (this.origin[1] - y) * f];
    this.draw();
  }
}

function center(q, r, size, pointy) {
  const s3 = Math.sqrt(3);
  return pointy ? [size * s3 * (q + r / 2), size * 1.5 * r] : [size * 1.5 * q, size * s3 * (r + q / 2)];
}

function pixelHex(x, y, size, pointy) {
  const s3 = Math.sqrt(3);
  let q, r;
  if (pointy) {
    q = (s3 / 3 * x - y / 3) / size;
    r = (2 / 3 * y) / size;
  } else {
    q = (2 / 3 * x) / size;
    r = (-x / 3 + s3 / 3 * y) / size;
  }
  let rx = Math.round(q), rz = Math.round(r), ry = Math.round(-q - r);
  const dx = Math.abs(rx - q), dz = Math.abs(rz - r), dy = Math.abs(ry + q + r);
  if (dx > dy && dx > dz) rx = -ry - rz;
  else if (dz > dy) rz = -rx - ry;
  return [rx, rz];
}

function hexAt(g, cx, cy, s, pointy) {
  g.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = ((pointy ? 60 * i - 30 : 60 * i) * Math.PI) / 180;
    if (i) g.lineTo(cx + s * Math.cos(a), cy + s * Math.sin(a));
    else g.moveTo(cx + s * Math.cos(a), cy + s * Math.sin(a));
  }
  g.closePath();
}

function cssVar(name, fallback) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

function mix(a, b, t) {
  const pa = parse(a), pb = parse(b);
  if (!pa || !pb) return a;
  const c = pa.map((v, i) => Math.round(v + (pb[i] - v) * t));
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}

function parse(c) {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(c).trim());
  if (!m) return null;
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

// Open in window (details.DetailsWindow): Hex details for the hexes it was opened for,
// big, in a window of its own over the map, with Close; one at a time (opening it again
// shows the new hexes in it).
export class DetailsWindow {
  constructor(ctx, hexes) {
    this.ctx = ctx;
    this.floater = new Floater(ctx.frame, "details-window", "Hex details", {
      place: new Spot(0, 40, "center", "top"), onClose: () => this.close(), onStash: false,
      spot: () => null });
    this.floater.el.classList.add("hx-details-window");
    this.form = new DetailsForm(ctx, { fixed: hexes, big: true });
    this.form.onTitle = (t) => this.setTitle(t);
    const foot = el("div", "hx-details-foot");
    const close = smallButton("Close");
    close.classList.remove("hx-small");
    close.addEventListener("click", () => this.close());
    ctx.frame.tips.add(close, "Close this window");
    foot.appendChild(close);
    this.floater.body.append(this.form.el, foot);
    this.size();
    this.floater.show();
    this.form.refresh();
  }

  size() {
    const host = this.ctx.frame.mapHost;   // over the map, inside it
    const w = Math.min(860, host.clientWidth - 40), h = Math.min(760, host.clientHeight - 90);
    this.floater.body.style.width = `${Math.max(640, w)}px`;   // at least 640 x 480, as today
    this.floater.body.style.height = `${Math.max(480, h)}px`;
  }

  setTitle(text) {
    this.floater.header.querySelector(".hx-float-title").textContent = text;
  }

  retarget(hexes) {
    this.form.fixed = hexes;
    this.form.refresh();
    this.floater.show();
  }

  close() {
    this.ctx.ask("details.seal", {});
    this.form.close();
    this.floater.hide();
    this.floater.el.remove();
    const i = this.ctx.frame.floaters.indexOf(this.floater);
    if (i >= 0) this.ctx.frame.floaters.splice(i, 1);
    if (this.onClose) this.onClose();
  }
}
