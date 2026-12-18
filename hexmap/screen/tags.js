// Tags (14.05): the tag tree, its buttons and their windows, as one piece that every
// window with tags uses, as the old screen's Tags and Tag priority sections, Hex details'
// tag buttons and their windows (legacy_ui/tag_panel.py, tag_checklist.py and
// dialogs.TagDialog, FieldDialog, StringDialog, ChoiceDialog).
//
// `TagPiece` holds the engine's "tags" part (door_tags.py: the tree, Tag priority) and
// does what the buttons do, the same from every tree: New..., Child..., Rename...,
// Edit..., Move... and Delete..., with today's windows and questions, each change one
// request and one undo step. Every tree on screen draws from it, so a change shows at
// once in each (notes-after-stage-11 section 9).
// `TagTree` is the tree: as the Tags section's manager (Saved in and Hexes columns, the
// tags' colors) or as a checklist (a tick box per row, as Hex details' Tags).
// `TagChecklist` is a checklist with Hex details' six buttons beside it; `TagPicker` the
// ticks-only kind every other window uses (Link icon to tag, New hex field's Some list,
// Stage 15's windows), where a tag made with New... or Child... starts ticked and a
// deleted one is unticked.
// `TagsSection` and `PrioritySection` are the left panel's two sections.

import { Section, Description, dragReorder } from "./panels.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { messageBox, tellBox, takeTyping } from "./dialogs.js";
import { chipIcons } from "./swatches.js";

const INDENT = 18;          // a level of the tree, px (the Treeview's indent)
const ROW_H = 20;           // a row, px
const SWATCH = 14;          // the tag's color beside its name (widgets.swatch_image)
const TOP_LEVEL = "(top level)";
// The tag colors' quick picks in the tag window (theme.PALETTE).
const PALETTE = ["#e57373", "#f06292", "#ba68c8", "#7986cb", "#4fc3f7", "#4db6ac",
  "#81c784", "#dce775", "#ffd54f", "#ffb74d", "#a1887f", "#90a4ae"];

// The Tags section's buttons and their tooltips, as today.
const SECTION_BUTTONS = [["+ Tag", "A new tag at the top of the tree"],
  ["+ Child", "A new tag inside the one picked"], ["Edit", "Change the tag picked"],
  ["Delete", "Delete the tag picked"]];
// Hex details' tag buttons (details.DetailsForm), beside every checklist.
const CHECKLIST_BUTTONS = [["New...", "New top-level tag", "new"],
  ["Child...", "New child tag under the chosen tag", "child"],
  ["Rename...", "Rename the chosen tag", "rename"],
  ["Edit...", "Edit the chosen tag (name, fields, Advanced)", "edit"],
  ["Move...", "Change the chosen tag's parent", "move"],
  ["Delete...", "Delete the chosen tag", "delete"]];
// The tooltips the old screen gives a control that has none (tips.COMMON, fallback_text).
const COMMON = { OK: "Keep the changes and close", Cancel: "Close without changing anything",
  Add: "Add one", Edit: "Change the one picked", Remove: "Take the one picked away",
  Up: "Move it up the list", Down: "Move it down the list", "Choose...": "Pick a color",
  None: "No color" };
const typeHere = (label) => `${label}: type here`;
const pickOne = (label) => `${label}: pick one from the list`;
const tickIt = (text) => `“${text}”: tick to turn it on, untick to turn it off`;
const chooseIt = (text) => `Choose “${text}”`;
const ROW_TIP = (path) => `${path}: double-click to edit it; right-click for more`;
const PRIORITY_ROW_TIP = "Drag it, or use Move up and Move down: where a hex has several tags, "
  + "the higher one's color and icon win";
const PRIORITY_TIPS = { "Move up": "Its color and icon win over the tags below it",
  "Move down": "The tags above it win" };
const OBSTRUCTED_TIP = "Yes: a party in a hex with this tag sees only the six hexes around it, "
  + "and the hex blocks sight past it (forest, jungle). Same as parent: its parent's";

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function smallButton(text, cls = "") {
  const b = el("button", `hx-button hx-small${cls ? ` ${cls}` : ""}`, text);
  b.type = "button";
  return b;
}

// A small hexagon in `color` (widgets.swatch_image): filled, or a ring for a color a tag
// inherits; nothing for none.
export function tagSwatch(color, hollow = false, size = SWATCH) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("width", String(size));
  svg.setAttribute("height", String(size));
  svg.classList.add("hx-tag-swatch");
  if (!color) return svg;
  const ring = hollow ? Math.max(2, Math.floor(size / 6)) : 0;
  const r = size * 0.48 - ring / 2, c = size / 2;
  const pts = [];
  for (let i = 0; i < 6; i++) {
    const a = (60 * i - 30) * Math.PI / 180;
    pts.push(`${(c + r * Math.cos(a)).toFixed(2)},${(c + r * Math.sin(a)).toFixed(2)}`);
  }
  const poly = document.createElementNS(ns, "polygon");
  poly.setAttribute("points", pts.join(" "));
  poly.setAttribute("fill", hollow ? "none" : color);
  if (hollow) {
    poly.setAttribute("stroke", color);
    poly.setAttribute("stroke-width", String(ring));
  }
  svg.appendChild(poly);
  return svg;
}

// A hexagon path on a canvas (pointy, as the tag window's previews).
function hexPath(g, cx, cy, r) {
  g.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = (60 * i - 30) * Math.PI / 180;
    if (i) g.lineTo(cx + r * Math.cos(a), cy + r * Math.sin(a));
    else g.moveTo(cx + r * Math.cos(a), cy + r * Math.sin(a));
  }
  g.closePath();
}

function previewCanvas(size) {
  const dpr = window.devicePixelRatio || 1;
  const c = el("canvas", "hx-tag-preview");
  c.width = c.height = Math.round(size * dpr);
  c.style.width = c.style.height = `${size}px`;
  return c;
}

function cssColor(name, fallback) {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
}

// A check box and a radio button drawn with the interface icons, as Tk's (frame.checkbox).
function checkbox(text, on, cls = "") {
  const b = el("button", `hx-check hx-dialog-control${cls ? ` ${cls}` : ""}`);
  b.type = "button";
  b.setAttribute("role", "checkbox");
  const icon = uiIcon(on ? "ttk-check-on" : "ttk-check");
  b.append(icon, el("span", "", text));
  const box = { el: b, on: !!on,
    set(v) {
      box.on = !!v;
      b.setAttribute("aria-checked", box.on ? "true" : "false");
      setIcon(icon, box.on ? "ttk-check-on" : "ttk-check");
    } };
  box.set(on);
  return box;
}

function radio(text, on) {
  const b = el("button", "hx-check hx-radio hx-dialog-control");
  b.type = "button";
  b.setAttribute("role", "radio");
  const icon = uiIcon(on ? "ttk-radio-on" : "ttk-radio");
  b.append(icon, el("span", "", text));
  return { el: b,
    set(v) {
      b.setAttribute("aria-checked", v ? "true" : "false");
      setIcon(icon, v ? "ttk-radio-on" : "ttk-radio");
    } };
}

function selectOf(choices, value, cls = "") {
  const s = el("select", `hx-select${cls ? ` ${cls}` : ""}`);
  choices.forEach(([v, text], i) => {
    const o = new Option(text, String(i));
    o.hxValue = v;
    s.appendChild(o);
  });
  const i = choices.findIndex(([v]) => v === value);
  s.value = String(i < 0 ? 0 : i);
  s.choice = () => (s.selectedOptions[0] ? s.selectedOptions[0].hxValue : null);
  return s;
}

// ======================================================================= the piece
export class TagPiece {
  // ctx: {frame, ask(op, args), note(text), iconLayer(), emptyColor(),
  //       needPillow(question, then)}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.data = null;
    this.byId = new Map();
    this.trees = new Set();
    this.listeners = [];
  }

  load(data) {
    if (!data) return;
    this.data = data;
    this.byId = new Map(data.rows.map((r) => [r.id, r]));
    for (const t of this.trees) t.render();
    for (const fn of this.listeners) fn(data);
  }

  rows() {
    return this.data ? this.data.rows : [];
  }

  row(tid) {
    return this.byId.get(tid) || null;
  }

  has(tid) {
    return this.byId.has(tid);
  }

  library() {
    return !this.data || this.data.library;
  }

  async request(op, args) {
    const r = await this.ctx.ask(op, args);
    return r && r.ok ? (r.value === undefined ? null : r.value) : undefined;
  }

  // What the engine answers, after its question when it asks first, and its message.
  async asking(op, args) {
    let v = await this.request(op, args);
    if (v && v.ask) {
      if (!(await askYesNo(v.ask.title, v.ask.text))) return null;
      v = await this.request(op, Object.assign({}, args, { sure: true }));
    }
    if (v && v.tell) await tellBox(v.tell.title, v.tell.text);
    return v;
  }

  // New... (no parent) and Child... (TagPanel.new_tag): the New tag window; with `hexes`
  // it offers to put the tag on them, in the same undo step. The new tag's id, or null.
  async newTag(parent = null, { hexes = [] } = {}) {
    const w = await this.request("tags.window", { parent, hexes: hexes.length });
    if (!w) return null;
    const got = await tagWindow(this, w, { hexes });
    if (!got || !got.tag) return null;
    if (got.quiet) await this.quiet(got.tag, got.quiet);
    return got.tag;
  }

  // A new tag nothing on the map shows (TagPanel.warn_if_quiet): today's warning, with
  // Give it a look... and Don't ask again.
  async quiet(tid, q) {
    const [what, skip] = await messageBox(q.title, q.text, [
      { label: q.alt, value: "alt", tip: q.alt },
      { label: "OK", value: "ok", main: true, cancel: true, tip: COMMON.OK },
    ], { check: "Don't ask again", plain: true });
    if (skip) await this.request("tags.skip_quiet", {});
    if (what === "alt" && this.has(tid)) await this.edit(tid, { look: true });
  }

  // Edit... (TagPanel.edit); `look` opens Advanced with its switch on.
  async edit(tid, { look = false } = {}) {
    if (!this.has(tid)) return;
    const w = await this.request("tags.window", { tag: tid, look });
    if (w) await tagWindow(this, w, {});
  }

  // Rename... (TagPanel.rename): StringDialog's window.
  async rename(tid) {
    if (!this.has(tid)) return;
    const w = await this.request("tags.rename", { tag: tid });
    if (!w) return;
    const name = await textWindow(this.frame, w.title, w.prompt, w.name);
    if (name !== null) await this.asking("tags.rename", { tag: tid, name });
  }

  // Move... and Change parent... (TagPanel.change_parent): ChoiceDialog's window.
  async move(tid) {
    if (!this.has(tid)) return;
    const w = await this.request("tags.parent", { tag: tid });
    if (!w) return;
    const got = await choiceWindow(this.frame, w.title, w.prompt, w.choices, w.current);
    if (got !== undefined) await this.asking("tags.parent", { tag: tid, parent: got });
  }

  // Delete... (TagPanel.delete): asks first, with today's words. True once deleted.
  async remove(tid) {
    if (!this.has(tid)) return false;
    const v = await this.asking("tags.delete", { tag: tid });
    return !!(v && v.deleted);
  }

  order(tid, delta) {
    if (this.has(tid)) return this.request("tags.order", { tag: tid, delta });
    return null;
  }

  inMap(tid, what) {
    if (this.has(tid)) return this.asking("tags.map", { tag: tid, what });
    return null;
  }
}

// A yes / no question (messagebox.askyesno), its buttons as today's: Yes, then No.
function askYesNo(title, text) {
  return messageBox(title, text, [{ label: "No", value: null, cancel: true },
    { label: "Yes", value: true, main: true }], { plain: true }).then((v) => !!v);
}

// StringDialog: the prompt, a text box with the text, OK and Cancel. The text, or null.
function textWindow(frame, title, prompt, initial) {
  let box = null;
  return messageBox(title, prompt, [
    { label: "Cancel", value: null, cancel: true, tip: COMMON.Cancel },
    { label: "OK", value: true, main: true, tip: COMMON.OK },
  ], {
    plain: true,
    body: () => {
      box = el("input", "hx-entry hx-dialog-entry hx-tag-entry");
      box.type = "text";
      box.spellcheck = false;
      box.value = initial || "";
      frame.tips.add(box, typeHere(prompt.replace(/:$/, "")));
      takeTyping(box);
      return { el: box, value: () => box.value };
    },
  });
}

// ChoiceDialog: the prompt, a list to pick one from, OK and Cancel. The value picked, or
// undefined for Cancel.
async function choiceWindow(frame, title, prompt, choices, current) {
  const got = await messageBox(title, prompt, [
    { label: "Cancel", value: null, cancel: true, tip: COMMON.Cancel },
    { label: "OK", value: true, main: true, tip: COMMON.OK },
  ], {
    plain: true,
    body: () => {
      const s = selectOf(choices, current, "hx-dialog-entry hx-tag-choice");
      frame.tips.add(s, pickOne(prompt.replace(/:$/, "")));
      requestAnimationFrame(() => s.focus());
      return { el: s, value: () => ({ value: s.choice() }) };
    },
  });
  return got ? got.value : undefined;
}

// ======================================================================= the tag window
// dialogs.TagDialog: Name, Saved in, Parent, the tick for the hexes, Fields, and the
// Advanced fold (color, photo, icon, movement, elevation and Obstructed View?) behind
// its switch. OK checks what was typed as today and says why under it; the window closes
// once the engine has made the change. The engine's answer ({tag, quiet} for a new tag).
async function tagWindow(piece, w, { hexes = [] }) {
  const frame = piece.frame, tips = frame.tips;
  const state = {
    scope: w.scope, parent: w.parent, color: w.color, photo: w.photo,
    hasIcon: w.hasIcon, icon: w.icon || null,
    fields: w.fields.map((f) => Object.assign({}, f)), advanced: w.advanced,
  };
  let result = null;
  let ui = null;
  const build = () => {
    const g = el("div", "hx-tag-window");
    const label = (text) => el("div", "hx-field-label hx-tag-label", text);
    // Name.
    const name = el("input", "hx-entry hx-tag-name-box");
    name.type = "text";
    name.spellcheck = false;
    name.value = w.name;
    tips.add(name, typeHere("Name"));
    g.append(label("Name"), name);
    takeTyping(name);
    // Saved in: fixed for a tag that exists.
    const scopes = el("div", "hx-radios");
    const radios = [];
    if (w.scopeText) scopes.appendChild(el("span", "hx-muted", w.scopeText));
    else {
      for (const [key, text] of w.scopes) {
        const r = radio(text, key === state.scope);
        r.key = key;
        r.set(key === state.scope);
        tips.add(r.el, chooseIt(text));
        r.el.addEventListener("click", () => {
          state.scope = key;
          radios.forEach((x) => x.set(x.key === key));
          fillParents();
          refresh();
        });
        radios.push(r);
        scopes.appendChild(r.el);
      }
    }
    g.append(label("Saved in"), scopes);
    // Parent.
    const parentHolder = el("div", "hx-tag-parent");
    let parentSel = null;
    const fillParents = () => {
      const choices = w.parents[state.scope] || [[null, TOP_LEVEL]];
      if (!choices.some(([v]) => v === state.parent)) state.parent = null;
      parentSel = selectOf(choices, state.parent, "hx-tag-parent-box");
      tips.add(parentSel, pickOne("Parent"));
      parentSel.addEventListener("change", () => {
        state.parent = parentSel.choice();
        refresh();
      });
      parentHolder.replaceChildren(parentSel);
    };
    fillParents();
    g.append(label("Parent"), parentHolder);
    // "Put it on this hex": a new tag made with hexes picked.
    let tick = null;
    if (w.tick && !w.tag) {
      tick = checkbox(w.tick, true, "hx-tag-tick");
      tick.el.addEventListener("click", () => tick.set(!tick.on));
      tips.add(tick.el, tickIt(w.tick));
      g.append(el("div"), tick.el);
    }
    // Fields, with the map's own for hexes with the tag under them.
    const table = el("div", "hx-fields-table");
    const head = el("div", "hx-fields-row hx-fields-head");
    for (const t of ["Name", "Type", "Options"]) head.appendChild(el("span", "", t));
    const body = el("div", "hx-fields-body");
    table.append(head, body);
    let picked = null;
    const typeLabel = (t) => (w.fieldTypes.find(([k]) => k === t) || [t, t])[1];
    const fillFields = () => {
      body.replaceChildren();
      state.fields.forEach((f, i) => {
        const r = el("div", "hx-fields-row" + (i === picked ? " hx-picked" : ""));
        r.dataset.i = String(i);
        r.append(el("span", "", f.name), el("span", "", typeLabel(f.type)),
          el("span", "", f.type === "choice" ? (f.options || []).join(", ") : ""));
        r.addEventListener("click", () => { picked = i; fillFields(); });
        r.addEventListener("dblclick", () => { picked = i; editField(); });
        body.appendChild(r);
      });
      for (const f of w.mapFields) {
        const r = el("div", "hx-fields-row hx-muted");
        r.append(el("span", "", f.name), el("span", "", typeLabel(f.type)),
          el("span", "", f.type === "choice" ? (f.options || []).join(", ") : ""));
        tips.add(r, w.mapFieldTip);
        body.appendChild(r);
      }
    };
    const addField = async () => {
      const f = await fieldWindow(piece, "New field", null, w.fieldTypes);
      if (f) { state.fields.push(f); picked = state.fields.length - 1; fillFields(); }
    };
    const editField = async () => {
      if (picked === null || !state.fields[picked]) return;
      const f = await fieldWindow(piece, "Edit field", state.fields[picked], w.fieldTypes);
      if (f) { state.fields[picked] = f; fillFields(); }
    };
    const fieldButtons = el("div", "hx-button-row hx-fields-buttons");
    for (const [text, run] of [["Add", addField], ["Edit", editField],
      ["Remove", () => {
        if (picked === null || !state.fields[picked]) return;
        state.fields.splice(picked, 1);
        picked = null;
        fillFields();
      }],
      ["Up", () => moveField(-1)], ["Down", () => moveField(1)]]) {
      const b = smallButton(text, "hx-dialog-control");
      b.addEventListener("click", run);
      tips.add(b, COMMON[text]);
      fieldButtons.appendChild(b);
    }
    const moveField = (delta) => {
      if (picked === null || !state.fields[picked]) return;
      const j = picked + delta;
      if (j < 0 || j >= state.fields.length) return;
      [state.fields[picked], state.fields[j]] = [state.fields[j], state.fields[picked]];
      picked = j;
      fillFields();
    };
    fillFields();
    const fieldsBox = el("div", "hx-tag-fields");
    fieldsBox.append(table, fieldButtons);
    g.append(label("Fields"), fieldsBox);
    const inherited = el("div", "hx-muted hx-small-text hx-tag-note");
    g.append(el("div"), inherited);
    // Advanced.
    const adv = el("div", "hx-tag-advanced");
    const bar = el("div", "hx-advanced-bar hx-tag-advanced-bar");
    const chevron = uiIcon("chevron-down-10");
    const barText = el("span", "", "");
    tips.add(bar, "Click to fold or unfold it");
    tips.add(barText, "Click to fold or unfold it");
    bar.append(chevron, barText);
    const a = el("div", "hx-tag-advanced-body");
    let open = !!w.look;
    const placeFold = () => {
      a.classList.toggle("hx-hidden", !open);
      setIcon(chevron, open ? "chevron-down-10" : "chevron-right-10");
    };
    bar.addEventListener("click", () => { open = !open; placeFold(); });
    placeFold();
    adv.append(bar, a);
    g.appendChild(adv);
    const advCheck = checkbox("Use advanced features for this tag", state.advanced, "hx-tag-switch");
    tips.add(advCheck.el, tickIt("Use advanced features for this tag"));
    advCheck.el.addEventListener("click", () => {
      state.advanced = !state.advanced;
      advCheck.set(state.advanced);
      sync();
      refresh();
    });
    const advNote = el("div", "hx-muted hx-small-text hx-tag-wide-note");
    const ag = el("div", "hx-tag-advanced-grid");
    a.append(advCheck.el, advNote, ag);
    const controls = [];   // greyed while the switch is off
    const small = (text, tip) => {
      const b = smallButton(text, "hx-dialog-control");
      tips.add(b, tip);
      controls.push(b);
      return b;
    };
    // Color: its hexagon, Choose... (the browser's chooser), None, the quick picks.
    const colorPrev = el("span", "hx-tag-color-prev");
    const picker = el("input", "hx-marker-picker");
    picker.type = "color";
    const chooseColor = small("Choose...", COMMON["Choose..."]);
    chooseColor.addEventListener("click", () => { picker.value = state.color || "#5b8cff"; picker.click(); });
    picker.addEventListener("change", () => { state.color = picker.value; refresh(); });
    const noColor = small("None", COMMON.None);
    noColor.addEventListener("click", () => { state.color = null; refresh(); });
    const colorRow = el("div", "hx-tag-row-controls");
    colorRow.append(colorPrev, chooseColor, noColor, picker);
    const quick = el("div", "hx-tag-quick");
    for (const c of PALETTE) {
      const q = el("span", "hx-tag-quick-pick");
      q.appendChild(tagSwatch(c, false, 18));
      q.addEventListener("click", () => {
        if (!state.advanced) return;
        state.color = c;
        refresh();
      });
      quick.appendChild(q);
    }
    const colorNote = el("div", "hx-muted hx-small-text");
    ag.append(label("Color"), colorRow, el("div"), quick, el("div"), colorNote);
    // Photo: its picture, Choose... (a file, with Pillow), None, how it covers the hex.
    const photoPrev = previewCanvas(34);
    const choosePhoto = small("Choose...", "Use a picture from a file");
    const noPhoto = small("None", "No photo");
    const photoMode = selectOf(w.photoModes, state.photo ? state.photo.mode : "crop", "hx-tag-photo-mode");
    tips.add(photoMode, pickOne("Photo"));
    controls.push(photoMode);
    choosePhoto.addEventListener("click", async () => {
      const v = await piece.request("tags.photo", { mode: photoMode.choice() });
      if (v && v.pillow) {   // once it is in, Choose... goes on, if its window is still open
        piece.ctx.needPillow(v.pillow, () => choosePhoto.isConnected && choosePhoto.click());
      } else if (v && v.tell) await tellBox(v.tell.title, v.tell.text);
      else if (v && v.photo) { state.photo = v.photo; refresh(); }
    });
    noPhoto.addEventListener("click", () => { state.photo = null; refresh(); });
    photoMode.addEventListener("change", () => {
      if (state.photo) state.photo = Object.assign({}, state.photo, { mode: photoMode.choice() });
    });
    const photoRow = el("div", "hx-tag-row-controls");
    photoRow.append(photoPrev, choosePhoto, noPhoto, photoMode);
    const photoNote = el("div", "hx-muted hx-small-text");
    ag.append(label("Photo"), photoRow, el("div"), photoNote);
    // Icon: its picture, Set... (the icon editor) and None.
    const iconPrev = previewCanvas(34);
    const setIconBtn = small("Set...", "Draw or pick the tag's icon");
    setIconBtn.addEventListener("click", async () => {
      if (!piece.ctx.editTagIcon) return;
      const base = (state.photo && state.photo.avg) || state.color
        || (piece.ctx.emptyColor ? piece.ctx.emptyColor() : "#262b35");
      const got = await piece.ctx.editTagIcon({
        icon: state.icon, base,
        title: `Icon for tag${name.value.trim() ? `: ${name.value.trim()}` : ""}`,
      });
      if (got) {
        state.icon = got;
        state.hasIcon = true;
        refresh();
      }
    });
    const noIcon = small("None", "No icon");
    noIcon.addEventListener("click", () => { state.icon = null; state.hasIcon = false; refresh(); });
    const iconNote = el("span", "hx-muted hx-small-text");
    const iconRow = el("div", "hx-tag-row-controls");
    iconRow.append(iconPrev, setIconBtn, noIcon, iconNote);
    ag.append(label("Icon"), iconRow);
    // Movement: Cost and passable.
    const cost = el("input", "hx-entry hx-number hx-tag-cost");
    cost.type = "text";
    cost.value = w.cost;
    tips.add(cost, typeHere("Cost"));
    const pass = selectOf(w.passChoices.map((t, i) => [i, t]), w.passable, "hx-tag-pass");
    tips.add(pass, pickOne("Movement"));
    controls.push(cost, pass);
    const moveRow = el("div", "hx-tag-row-controls");
    moveRow.append(el("span", "", "Cost"), cost, pass);
    const moveNote = el("div", "hx-muted hx-small-text hx-tag-note");
    ag.append(label("Movement"), moveRow, el("div"), moveNote);
    // Elevation: a whole number; blank takes the parent's.
    const elevation = el("input", "hx-entry hx-number hx-tag-elevation");
    elevation.type = "text";
    elevation.value = w.elevation;
    tips.add(elevation, typeHere("Elevation"));
    controls.push(elevation);
    const elevNote = el("div", "hx-muted hx-small-text hx-tag-note");
    ag.append(label("Elevation"), elevation, el("div"), elevNote);
    // Obstructed View?
    const sight = selectOf(w.sightChoices.map((t, i) => [i, t]), w.obstructed, "hx-tag-sight");
    tips.add(sight, OBSTRUCTED_TIP);
    controls.push(sight);
    const sightNote = el("div", "hx-muted hx-small-text hx-tag-note");
    ag.append(label("Obstructed View?"), sight, el("div"), sightNote);
    for (const box of [cost, elevation]) box.addEventListener("input", () => refresh());
    for (const s of [pass, sight]) s.addEventListener("change", () => refresh());
    const error = el("div", "hx-warn hx-tag-error");
    g.appendChild(error);

    // The switch greys the Advanced controls out (their values stay).
    const sync = () => {
      for (const c of controls) c.disabled = !state.advanced;
      photoMode.disabled = !(state.photo && state.advanced);
      barText.textContent = state.advanced ? "ADVANCED: ON" : "ADVANCED: OFF";
    };
    // What the lines say comes from the engine (TagDialog._sync_*), as values change.
    let asked = 0;
    const values = () => ({
      tag: w.tag, parent: state.parent, advanced: state.advanced, color: state.color,
      photo: state.photo, hasIcon: state.hasIcon, icon: state.hasIcon ? state.icon : null,
      cost: cost.value, passable: pass.choice(),
      elevation: elevation.value, obstructed: sight.choice(),
    });
    const show = (n) => {
      inherited.textContent = n.inherited;
      inherited.classList.toggle("hx-hidden", !n.inherited);
      advNote.textContent = n.advanced;
      colorNote.textContent = n.color;
      colorPrev.replaceChildren(state.color ? tagSwatch(state.color, false, 22)
        : n.inheritedColor ? tagSwatch(n.inheritedColor, true, 22) : emptyHex(22));
      photoNote.textContent = n.photo;
      iconNote.textContent = n.icon;
      moveNote.textContent = n.movement;
      elevNote.textContent = n.elevation;
      sightNote.textContent = n.obstructed;
      drawPhoto(photoPrev, state.photo);
      drawIcon(piece, iconPrev, n, state);
      sync();
    };
    const refresh = async () => {
      const mine = ++asked;
      const n = await piece.request("tags.notes", values());
      if (n && mine === asked) show(n);
    };
    show(w.notes);
    ui = { name, tick, values, error, open: () => open };
    return g;
  };
  const verb = w.tag ? "tags.update" : "tags.create";
  await messageBox(w.title, "", [
    { label: "Cancel", value: null, cancel: true, tip: COMMON.Cancel },
    { label: w.ok, value: true, main: true, tip: w.ok === "OK" ? COMMON.OK : w.ok },
  ], {
    cls: "hx-tag-dialog",
    body: () => ({ el: build(), value: () => true }),
    before: async () => {
      const args = Object.assign(ui.values(), {
        name: ui.name.value, scope: state.scope, fields: state.fields,
        tick: !!(ui.tick && ui.tick.on), hexes,
      });
      const v = await piece.request(verb, args);
      if (v === undefined) return false;   // refused (the status bar says why)
      if (v && v.error) {
        ui.error.textContent = v.error;
        return false;
      }
      result = v || {};
      return true;
    },
  });
  if (result && result.tell) {
    await tellBox(result.tell.title, result.tell.text);
    return null;
  }
  return result;
}

function emptyHex(size) {
  const svg = tagSwatch(cssColor("--hx-borders", "#2e3440"), true, size);
  svg.classList.add("hx-tag-empty-hex");
  return svg;
}

// The photo's preview: the picture in a hexagon, or an empty hexagon.
function drawPhoto(canvas, photo) {
  const g = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const s = canvas.width / dpr;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, s, s);
  hexPath(g, s / 2, s / 2, s * 0.46);
  if (!photo) {
    g.strokeStyle = cssColor("--hx-borders", "#2e3440");
    g.lineWidth = 2;
    g.stroke();
    return;
  }
  g.fillStyle = photo.avg || "#888888";
  g.fill();
  const img = new Image();
  img.onload = () => {
    g.save();
    hexPath(g, s / 2, s / 2, s * 0.46);
    g.clip();
    const k = Math.max(s / img.width, s / img.height);
    g.drawImage(img, (s - img.width * k) / 2, (s - img.height * k) / 2, img.width * k, img.height * k);
    g.restore();
  };
  img.src = `pic/${encodeURIComponent(photo.asset)}`;
}

// The icon's preview: the tag's hex (its photo's average or color) with the icon it shows.
function drawIcon(piece, canvas, n, state) {
  const g = canvas.getContext("2d");
  const dpr = window.devicePixelRatio || 1;
  const s = canvas.width / dpr;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, s, s);
  const base = (state.photo && state.photo.avg) || state.color
    || (piece.ctx.emptyColor ? piece.ctx.emptyColor() : "#262b35");
  hexPath(g, s / 2, s / 2, s * 0.47);
  g.fillStyle = base;
  g.fill();
  g.strokeStyle = cssColor("--hx-borders", "#2e3440");
  g.lineWidth = 1;
  g.stroke();
  const layer = piece.ctx.iconLayer ? piece.ctx.iconLayer() : null;
  if (!layer || !n.iconShown) return;
  if (n.iconDefs && Object.keys(n.iconDefs).length) layer.add(n.iconDefs);
  chipIcons(layer, g, [[n.iconShown]], s / 2, s / 2, s * 0.47, dpr);
  if (layer.onPicture && !canvas._hxPicWatch) {
    canvas._hxPicWatch = true;
    const off = layer.onPicture(() => {
      if (!canvas.isConnected) { off(); return; }
      if (canvas._hxRedraw) canvas._hxRedraw();
    });
  }
  canvas._hxRedraw = () => drawIcon(piece, canvas, n, state);
}

// dialogs.FieldDialog: a field's Name, Type and (to pick from a list) Options, checked
// by the engine as today. The field, or null.
async function fieldWindow(piece, title, field, types) {
  const tips = piece.frame.tips;
  let ui = null, got = null;
  await messageBox(title, "", [
    { label: "Cancel", value: null, cancel: true, tip: COMMON.Cancel },
    { label: "OK", value: true, main: true, tip: COMMON.OK },
  ], {
    body: () => {
      const g = el("div", "hx-tag-window hx-field-window");
      const name = el("input", "hx-entry");
      name.type = "text";
      name.spellcheck = false;
      name.value = field ? field.name : "";
      tips.add(name, typeHere("Name"));
      takeTyping(name);
      const type = selectOf(types, field ? field.type : "text", "hx-field-type");
      tips.add(type, pickOne("Type"));
      const optLabel = el("div", "hx-field-label hx-tag-label hx-field-options-label", "Options\n(one per line)");
      const options = el("textarea", "hx-entry hx-field-options");
      options.rows = 5;
      options.value = field && field.options ? field.options.join("\n") : "";
      tips.add(options, typeHere("Options (one per line)"));
      options.addEventListener("keydown", (e) => { if (e.key === "Enter") e.stopPropagation(); });
      const error = el("div", "hx-warn hx-tag-error");
      const sync = () => {
        const on = type.choice() === "choice";
        optLabel.classList.toggle("hx-hidden", !on);
        options.classList.toggle("hx-hidden", !on);
      };
      type.addEventListener("change", sync);
      sync();
      g.append(el("div", "hx-field-label hx-tag-label", "Name"), name,
        el("div", "hx-field-label hx-tag-label", "Type"), type, optLabel, options, error);
      ui = { name, type, options, error };
      return { el: g, value: () => true };
    },
    before: async () => {
      const v = await piece.request("tags.field", { name: ui.name.value, type: ui.type.choice(),
        options: ui.options.value, field });
      if (!v) return false;
      if (v.error) {
        ui.error.textContent = v.error;
        return false;
      }
      got = v.field;
      return true;
    },
  });
  return got;
}

// ======================================================================= the tree
export class TagTree {
  // opts: {manager: the Tags section's columns and colors; rows: how many show;
  //        check(tid) -> a tick state ("on", "off", "implied", "mixed", "auto", "kept",
  //        "blocked") or {state, note, look} (a checklist); onToggle(tid); onChoose(tid);
  //        onEdit(tid) (double-click); onMenu(tid, x, y) (right-click); onDelete(tid)}
  constructor(piece, opts = {}) {
    this.piece = piece;
    this.opts = opts;
    this.manager = !!opts.manager;
    // The tag ids whose branch is open: at first the top level's in the manager (TagPanel),
    // none in a checklist (TagChecklist.rebuild).
    this.opened = this.manager ? null : new Set();
    this.chosen = null;
    const tree = this.el = el("div", "hx-tag-tree" + (this.manager ? " hx-tag-manager" : " hx-tag-checks"));
    if (this.manager) {
      const head = el("div", "hx-tag-head");
      head.append(el("span", "hx-tag-name", "Tag"), el("span", "hx-tag-scope", "Saved in"),
        el("span", "hx-tag-count", "Hexes"));
      tree.appendChild(head);
    }
    const list = this.list = el("div", "hx-tag-list");
    list.dataset.words = "list";   // the word tests read it as one list, as Tk's Treeview
    list.tabIndex = 0;
    list.style.maxHeight = `${(opts.rows || 10) * ROW_H + 2}px`;
    tree.appendChild(list);
    list.addEventListener("click", (e) => this.clicked(e));
    list.addEventListener("dblclick", (e) => {
      const row = e.target.closest(".hx-tag-row");
      if (row && !e.target.closest("[data-part='fold']") && this.opts.onEdit) this.opts.onEdit(row.dataset.id);
    });
    list.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      const row = e.target.closest(".hx-tag-row");
      if (row) this.choose(row.dataset.id);
      if (this.opts.onMenu) this.opts.onMenu(this.chosen, e.clientX, e.clientY);
    });
    list.addEventListener("keydown", (e) => this.key(e));
    piece.trees.add(this);
    this.render();
  }

  // A tree no longer on screen (a window closed) stops following the tags.
  close() {
    this.piece.trees.delete(this);
  }

  clicked(e) {
    const row = e.target.closest(".hx-tag-row");
    if (!row) return;
    const tid = row.dataset.id;
    if (e.target.closest("[data-part='fold']")) {
      this.fold(tid, !this.opened.has(tid));
      return;
    }
    this.choose(tid, false);
    if (this.opts.onToggle) this.opts.onToggle(tid);
  }

  key(e) {
    const shown = this.shownRows();
    const i = shown.findIndex((r) => r.id === this.chosen);
    let handled = true;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      const j = Math.max(0, Math.min(shown.length - 1, i < 0 ? 0 : i + (e.key === "ArrowDown" ? 1 : -1)));
      if (shown[j]) this.choose(shown[j].id);
    } else if (e.key === "ArrowRight" && this.chosen) this.fold(this.chosen, true);
    else if (e.key === "ArrowLeft" && this.chosen) this.fold(this.chosen, false);
    else if (e.key === " " && this.chosen && this.opts.onToggle) this.opts.onToggle(this.chosen);
    else if (e.key === "Delete" && this.chosen && this.opts.onDelete) this.opts.onDelete(this.chosen);
    else handled = false;
    if (handled) {
      e.preventDefault();
      e.stopPropagation();
    }
  }

  fold(tid, open) {
    if (open) this.opened.add(tid);
    else this.opened.delete(tid);
    this.render();
  }

  // Open the branches above `tid`, so its row shows (TagChecklist.open_to).
  openTo(tid) {
    this.shownRows();   // the first opened branches, if not yet
    const rows = this.piece.byId;
    let r = rows.get(tid);
    while (r && r.parent) {
      this.opened.add(r.parent);
      r = rows.get(r.parent);
    }
  }

  // Make `tid` the chosen row: its branch opened, picked and in view.
  choose(tid, scroll = true) {
    if (!this.piece.has(tid)) return;
    this.chosen = tid;
    this.openTo(tid);
    this.render();
    if (scroll) {
      const row = this.list.querySelector(`.hx-tag-row[data-id="${CSS.escape(tid)}"]`);
      if (row) row.scrollIntoView({ block: "nearest" });
    }
    if (this.opts.onChoose) this.opts.onChoose(tid);
  }

  shownRows() {
    const rows = this.piece.rows();
    if (this.opened === null) {
      if (!this.piece.data) return [];
      this.opened = new Set(rows.filter((r) => !r.parent).map((r) => r.id));
    }
    const out = [];
    const shown = new Set();
    for (const r of rows) {
      if (r.parent && !(shown.has(r.parent) && this.opened.has(r.parent))) continue;
      shown.add(r.id);
      out.push(r);
    }
    return out;
  }

  render() {
    const rows = this.piece.rows();
    if (this.chosen && !this.piece.has(this.chosen)) this.chosen = null;
    const parents = new Set(rows.map((r) => r.parent).filter((p) => p));
    const top = this.list.scrollTop;
    const frag = document.createDocumentFragment();
    for (const r of this.shownRows()) {
      const row = el("div", "hx-tag-row");
      row.dataset.id = r.id;
      row.style.paddingLeft = `${2 + r.depth * INDENT}px`;
      if (r.id === this.chosen) row.classList.add("hx-picked");
      const fold = el("span", "hx-tag-fold");
      fold.dataset.part = "fold";
      if (parents.has(r.id)) fold.appendChild(uiIcon(this.opened.has(r.id) ? "chevron-down-10" : "chevron-right-10"));
      row.appendChild(fold);
      let note = "", look = "";
      if (this.manager) {
        row.appendChild(tagSwatch(r.fill, r.hollow));
        if (r.state) row.classList.add(`hx-tag-${r.state}`);
      } else {
        let got = this.opts.check ? this.opts.check(r.id) : "off";
        if (typeof got === "string" || !got) got = { state: got || "off" };
        note = got.note || "";
        look = got.look || "";
        row.appendChild(uiIcon(`check-${got.state || "off"}`));
        if (look) row.classList.add(`hx-tag-${look}`);
      }
      row.appendChild(el("span", "hx-tag-name", r.name + note));
      if (this.manager) {
        row.append(el("span", "hx-tag-scope", r.scope), el("span", "hx-tag-count", r.count ? String(r.count) : ""));
        this.piece.frame.tips.add(row, ROW_TIP(r.path));
      } else if (this.opts.tip) {
        this.piece.frame.tips.add(row, () => this.opts.tip(r.id));
      }
      frag.appendChild(row);
    }
    this.list.replaceChildren(frag);
    this.list.scrollTop = top;
  }
}

// ======================================================================= checklists
// A checklist with Hex details' six buttons beside it (details.DetailsForm's Tags): they
// work on the chosen row, as in Hex details and the Tags section. opts: {rows, check,
// onToggle(tid), hexes() (the hexes a new tag can go on), onMade(tid), onDeleted(tid),
// tip(tid), onMenu(tid, x, y) (right-click)}.
export class TagChecklist {
  constructor(piece, opts = {}) {
    this.piece = piece;
    this.opts = opts;
    const box = this.el = el("div", "hx-tag-checklist");
    this.tree = new TagTree(piece, { rows: opts.rows || 7, check: opts.check, tip: opts.tip,
      onMenu: opts.onMenu,
      onToggle: (tid) => { this.refreshButtons(); if (opts.onToggle) opts.onToggle(tid); },
      onChoose: () => this.refreshButtons() });
    const side = el("div", "hx-tag-buttons");
    this.buttons = {};
    for (const [text, tip, what] of CHECKLIST_BUTTONS) {
      const b = smallButton(text);
      b.addEventListener("click", () => this.run(what));
      piece.frame.tips.add(b, tip);
      this.buttons[what] = b;
      side.appendChild(b);
    }
    box.append(this.tree.el, side);
    this.listen = () => this.refreshButtons();
    piece.listeners.push(this.listen);
    this.refreshButtons();
  }

  chosen() {
    return this.piece.has(this.tree.chosen) ? this.tree.chosen : null;
  }

  // The buttons work while tags may change (Paint), the last five on a chosen tag.
  refreshButtons() {
    const library = this.piece.library(), chosen = !!this.chosen();
    for (const [what, b] of Object.entries(this.buttons)) b.disabled = !library || (what !== "new" && !chosen);
  }

  async run(what) {
    const piece = this.piece, tid = this.chosen();
    if (what === "new" || what === "child") {
      if (what === "child" && !tid) return;
      const made = await piece.newTag(what === "child" ? tid : null,
        { hexes: this.opts.hexes ? this.opts.hexes() : [] });
      if (made && piece.has(made)) {
        this.tree.choose(made);
        if (this.opts.onMade) this.opts.onMade(made);
      }
      return;
    }
    if (!tid) return;
    if (what === "delete") {
      if (await piece.remove(tid) && this.opts.onDeleted) this.opts.onDeleted(tid);
      return;
    }
    await { rename: () => piece.rename(tid), edit: () => piece.edit(tid), move: () => piece.move(tid) }[what]();
    if (piece.has(tid)) this.tree.choose(tid);
  }

  close() {
    this.tree.close();
    const i = this.piece.listeners.indexOf(this.listen);
    if (i >= 0) this.piece.listeners.splice(i, 1);
  }
}

// The ticks-only checklist (tag_checklist.TagPicker): it holds the ticked tags and shows
// a ticked tag's parents as implied. A tag made here starts ticked; a deleted one is
// unticked (section 9). opts: {tags (ticked at first), onChange(tags), rows}.
export class TagPicker {
  constructor(piece, opts = {}) {
    this.piece = piece;
    this.opts = opts;
    this.enabled = true;
    this.ticked = new Set();
    this.checklist = new TagChecklist(piece, {
      rows: opts.rows || 8,
      check: (tid) => (this.ticked.has(tid) ? "on" : this.implied().has(tid) ? "implied" : "off"),
      onToggle: (tid) => this.toggle(tid),
      onMade: (tid) => { this.ticked.add(tid); this.changed(); },
      onDeleted: (tid) => { this.ticked.delete(tid); this.changed(); },
    });
    this.el = this.checklist.el;
    this.el.classList.add("hx-tag-picker");
    this.setTags(opts.tags || []);
  }

  implied() {
    const out = new Set();
    for (const t of this.ticked) {
      let r = this.piece.row(t);
      while (r && r.parent) {
        out.add(r.parent);
        r = this.piece.row(r.parent);
      }
    }
    return out;
  }

  // The ticked tags, in the tree's order.
  value() {
    return this.piece.rows().map((r) => r.id).filter((t) => this.ticked.has(t));
  }

  setTags(tags) {
    this.ticked = new Set(tags.filter((t) => this.piece.has(t)));
    for (const t of this.ticked) this.checklist.tree.openTo(t);
    this.checklist.tree.render();
  }

  setEnabled(on) {
    this.enabled = !!on;
    this.el.classList.toggle("hx-disabled", !this.enabled);
  }

  toggle(tid) {
    if (!this.enabled || !this.piece.has(tid)) return;
    if (this.ticked.has(tid)) this.ticked.delete(tid);
    else this.ticked.add(tid);
    this.changed();
  }

  changed() {
    for (const t of [...this.ticked]) if (!this.piece.has(t)) this.ticked.delete(t);
    this.checklist.tree.render();
    if (this.opts.onChange) this.opts.onChange(this.value());
  }

  close() {
    this.checklist.close();
  }
}

// ======================================================================= the sections
export class TagsSection {
  // ctx: {frame, settings(), note(text)}
  constructor(ctx, piece) {
    this.ctx = ctx;
    this.piece = piece;
    const frame = this.frame = ctx.frame;
    const sec = this.section = new Section(frame, "Tags", "tags", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    this.tree = new TagTree(piece, { manager: true, rows: 10,
      onEdit: (tid) => piece.edit(tid),
      onMenu: (_tid, x, y) => frame.menubar.popup(this.menuItems(), x, y, null),
      onDelete: (tid) => piece.remove(tid) });
    const row = el("div", "hx-button-row");
    this.buttons = {};
    const runs = { "+ Tag": () => this.add(null), "+ Child": () => this.addChild(),
      Edit: () => this.chosen() && piece.edit(this.chosen()),
      Delete: () => this.chosen() && piece.remove(this.chosen()) };
    for (const [text, tip] of SECTION_BUTTONS) {
      const b = smallButton(text);
      b.addEventListener("click", runs[text]);
      frame.tips.add(b, tip);
      this.buttons[text] = b;
      row.appendChild(b);
    }
    const more = this.more = smallButton("More", "hx-more");
    more.appendChild(uiIcon("ttk-combo-arrow"));
    more.addEventListener("click", () => {
      const r = more.getBoundingClientRect();
      frame.menubar.popup(this.menuItems(), r.left, r.bottom, null);
    });
    frame.tips.add(more, "More for the tag picked");
    row.appendChild(more);
    this.about = new Description(frame, "tags.colors");
    sec.body.append(this.tree.el, row, this.about.el);
    piece.listeners.push((data) => this.about.set(data.about));
  }

  chosen() {
    return this.piece.has(this.tree.chosen) ? this.tree.chosen : null;
  }

  async add(parent) {
    const tid = await this.piece.newTag(parent);
    if (tid && this.piece.has(tid)) this.tree.choose(tid);
  }

  addChild() {
    const tid = this.chosen();
    if (!tid) {
      this.ctx.note("Select a tag first, then add a child to it.");
      return null;
    }
    return this.add(tid);
  }

  // More and the right-click menu (TagPanel._fill_menu).
  menuItems() {
    const piece = this.piece;
    const tid = this.chosen();
    const row = tid ? piece.row(tid) : null;
    const on = () => !!this.chosen();
    const items = [
      { label: "New top-level tag...", run: () => this.add(null) },
      { label: "New child tag...", run: () => this.addChild(), enabled: on },
      { sep: true },
      { label: "Edit tag...", run: () => piece.edit(tid), enabled: on },
      { label: "Rename...", run: () => piece.rename(tid), enabled: on },
      { sep: true },
      { label: "Move up", run: () => piece.order(tid, -1), enabled: on },
      { label: "Move down", run: () => piece.order(tid, 1), enabled: on },
      { label: "Change parent...", run: () => piece.move(tid), enabled: on },
      { sep: true },
      { label: "Add to this map", run: () => piece.inMap(tid, "add"), enabled: () => !!(row && !row.inMap) },
      { label: "Remove from this map", run: () => piece.inMap(tid, "remove"),
        enabled: () => !!(row && row.removable) },
    ];
    if (row && row.state === "foreign") items.push({ label: "Add to my library", run: () => piece.inMap(tid, "promote") });
    else {
      items.push({ label: "Add to the global library", run: () => piece.inMap(tid, "promote"),
        enabled: () => !!(row && row.state === "map") });
    }
    items.push({ sep: true }, { label: "Delete...", run: () => piece.remove(tid), enabled: on });
    return items;
  }
}

export class PrioritySection {
  // ctx: {frame, settings(), note(text)}
  constructor(ctx, piece) {
    this.ctx = ctx;
    this.piece = piece;
    const frame = this.frame = ctx.frame;
    const sec = this.section = new Section(frame, "Tag priority", "priority", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    this.chosen = null;
    this.about = new Description(frame, "priority.about");
    this.list = el("div", "hx-tag-list hx-priority-list");
    this.list.dataset.words = "list";
    this.list.style.maxHeight = `${6 * ROW_H + 2}px`;
    this.list.addEventListener("click", (e) => {
      const row = e.target.closest(".hx-tag-row");
      if (row) { this.chosen = row.dataset.id; this.render(); }
    });
    this.drag = dragReorder(this.list, {
      rows: () => [...this.list.querySelectorAll(".hx-tag-row")],
      onDrop: (id, index) => { this.chosen = id; piece.request("tags.priority", { tag: id, index }); },
      canDrag: () => {
        if (piece.library()) return true;
        ctx.note(piece.data.blocked);
        return false;
      },
    });
    const row = el("div", "hx-button-row");
    this.buttons = {};
    for (const [text, delta] of [["Move up", -1], ["Move down", 1]]) {
      const b = smallButton(text);
      b.addEventListener("click", () => {
        if (this.chosen) piece.request("tags.priority", { tag: this.chosen, delta });
      });
      frame.tips.add(b, PRIORITY_TIPS[text]);
      this.buttons[text] = b;
      row.appendChild(b);
    }
    this.empty = el("div", "hx-muted hx-small-text hx-priority-empty");
    sec.body.append(this.about.el, this.list, row, this.empty);
    piece.listeners.push(() => this.render());
  }

  render() {
    const data = this.piece.data;
    if (!data) return;
    this.about.set(data.priorityAbout);
    if (this.chosen && !data.priority.some((p) => p.id === this.chosen)) this.chosen = null;
    const top = this.list.scrollTop;
    const line = this.list.querySelector(".hx-drop-line");
    const frag = document.createDocumentFragment();
    for (const p of data.priority) {
      const row = el("div", "hx-tag-row" + (p.color ? "" : " hx-tag-outside"));
      row.dataset.id = p.id;
      if (p.id === this.chosen) row.classList.add("hx-picked");
      row.append(tagSwatch(p.color), el("span", "hx-tag-name", p.path));
      this.frame.tips.add(row, PRIORITY_ROW_TIP);
      frag.appendChild(row);
    }
    this.list.replaceChildren(frag);
    if (line) this.list.appendChild(line);   // the drag's line stays
    this.list.scrollTop = top;
    this.empty.textContent = data.priorityEmpty;
    this.empty.classList.toggle("hx-hidden", !data.priorityEmpty);
  }
}
