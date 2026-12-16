// The left panel's Layers and Scales sections (14.03), as the old screen's
// (legacy_ui/layers_panel.py, scales_panel.py): what they show comes from the engine
// (door_layers.py, the snapshot's and changes' "panels"), and each button is one request.
import { Section, Description, dragReorder } from "./panels.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { follow } from "./floating.js";
import { messageBox, askText, tellBox } from "./dialogs.js";

const BUTTON_TIPS = {
  "Add above": "A new Level over the one you work on",
  "Add below": "A new Level under the one you work on",
  "Rename...": "Rename the Level or image picked",
  "Move up": "Move the Level or image picked up the stack",
  "Move down": "Move the Level or image picked down the stack",
  Delete: "Delete the Level or image picked",
  "Add image...": "Import a picture as an image layer, to trace over",
};
const SCALE_TIPS = {
  "Rename...": "Rename the Scale picked",
  "Size...": "How many small hexes each big hex holds",
  "Add larger": "A bigger Scale: each of its hexes holds several of these",
  "Add smaller": "A smaller Scale: each hex here holds several of its hexes",
  "Remove largest": "Remove the biggest Scale",
  "Remove smallest": "Remove the smallest Scale",
};
const LEVEL_ROW_TIP = "A Level. Eye: show or hide it (the one you work on always shows). %: drag "
  + "sideways or click to set how strongly it shows. Click the name to work on it; double-click "
  + "to rename it; drag the row to move it.";
const IMAGE_ROW_TIP = "An image layer. Eye: show or hide it. %: drag sideways or click to set "
  + "how strongly it shows. Click the name to place it on the map; drag the row to move it "
  + "among the Levels.";
const SCRUB_PX = 2;   // a % dragged sideways: one percent for this many pixels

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

// A yes / no question (messagebox.askyesno): true for Yes.
function askYesNo(title, text) {
  return messageBox(title, text, [{ label: "Yes", value: true, main: true },
    { label: "No", value: null, cancel: true }]).then((v) => !!v);
}

// Runs a request and, when the engine asks first or has something to say, the window.
async function asking(ctx, op, args) {
  let r = await ctx.ask(op, args);
  let v = r && r.ok ? r.value : null;
  if (v && v.ask) {
    if (!(await askYesNo(v.ask.title, v.ask.text))) return null;
    r = await ctx.ask(op, Object.assign({}, args, { sure: true }));
    v = r && r.ok ? r.value : null;
  }
  if (v && v.tell) await tellBox(v.tell.title, v.tell.text);
  return v;
}

export class LayersSection {
  // ctx: {frame, ask, commands, settings(), pickImage(id), picked(), imageBox,
  //       importBuilt()}
  constructor(ctx) {
    this.ctx = ctx;
    const frame = this.frame = ctx.frame;
    this.data = null;
    const sec = this.section = new Section(frame, "Layers", "layers", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    const body = sec.body;
    this.hint = new Description(frame, "layers.levels");
    this.list = el("div", "hx-layer-list");
    body.append(this.hint.el, this.list);
    this.drag = dragReorder(this.list, {
      rows: () => [...this.list.querySelectorAll(".hx-layer-row")],
      onDrop: (id, index) => ctx.ask("layers.drop", { id, index }),
    });
    this.boxes = {};
    for (const [text, cid, key] of [["Routes from other Levels", "view.other_routes", "other_routes"],
      ["Portals from other Levels", "view.other_portals", "other_portals"]]) {
      const box = frame.checkbox(text, () => ctx.commands.run(cid));
      box.el.classList.add("hx-layer-box");
      frame.tips.add(box.el, () => (this.data ? this.data.others[cid] : ""));
      this.boxes[key] = box;
      body.appendChild(box.el);
    }
    this.buttons = {};
    const rows = [[["Add above", () => this.add(false)], ["Add below", () => this.add(true)],
      ["Rename...", () => this.rename()]],
    [["Move up", () => this.move(-1)], ["Move down", () => this.move(1)], ["Delete", () => this.remove()]],
    [["Add image...", () => ctx.commands.run("file.import_image")]]];
    for (const row of rows) {
      const r = el("div", "hx-button-row");
      for (const [text, run] of row) {
        const b = smallButton(text);
        b.addEventListener("click", run);
        frame.tips.add(b, BUTTON_TIPS[text]);
        this.buttons[text] = b;
        r.appendChild(b);
      }
      body.appendChild(r);
      this.lastRow = r;
    }
    // Add image... shows once image layers' piece is built (only what works).
    this.lastRow.classList.toggle("hx-hidden", !ctx.importBuilt());
    body.appendChild(ctx.imageBox);   // the picked image's controls (Gemini's piece)
    this.stack = new Description(frame, "layers.stack");
    this.images = new Description(frame, "layers.images");
    body.append(this.stack.el, this.images.el);
  }

  load(data) {
    this.data = data;
    const picked = this.ctx.picked();
    if (picked && !data.rows.some((r) => r.image && r.id === picked)) this.ctx.pickImage(null);
    this.render();
  }

  // The image picked, else the Level you work on: what Rename, Move and Delete act on.
  target() {
    return this.ctx.picked() || (this.data && this.data.work);
  }

  render() {
    const d = this.data;
    if (!d) return;
    const tips = this.frame.tips;
    const picked = this.ctx.picked();
    this.hint.set(d.hint);
    this.stack.set(d.stack);
    this.images.set(d.images);
    this.list.querySelectorAll(".hx-layer-row").forEach((r) => r.remove());
    for (const row of d.rows) {
      const r = el("div", "hx-layer-row");
      r.dataset.id = row.id;
      r.classList.toggle("hx-working", !!row.working);
      r.classList.toggle("hx-empty", !!row.empty);
      r.classList.toggle("hx-image", row.image);
      r.classList.toggle("hx-picked", row.image ? row.id === picked : (!picked && row.working));
      const eye = el("button", "hx-layer-eye");
      eye.type = "button";
      eye.dataset.part = "eye";
      eye.appendChild(uiIcon(`eye-${row.eye}`));
      eye.addEventListener("click", () => this.ctx.ask("layers.eye", { id: row.id }));
      const name = el("span", "hx-layer-name", `${row.name}    ${row.note}`);
      name.addEventListener("click", () => this.pick(row));
      name.addEventListener("dblclick", () => !row.image && this.rename());
      const pct = el("span", "hx-layer-pct", `${row.pct}%`);
      pct.dataset.part = "pct";
      pct.addEventListener("pointerdown", (e) => this.scrub(e, row, pct));
      tips.add(r, row.image ? IMAGE_ROW_TIP : LEVEL_ROW_TIP);
      r.append(eye, name, pct);
      this.list.insertBefore(r, this.list.lastChild);   // before the drop line
    }
    const s = this.ctx.settings();
    this.boxes.other_routes.set(!!s.other_routes);
    this.boxes.other_portals.set(!!s.other_portals);
    this.buttons.Delete.disabled = !picked && d.work === d.surface;
    this.lastRow.classList.toggle("hx-hidden", !this.ctx.importBuilt());
  }

  pick(row) {
    if (this.drag.dragging()) return;
    if (row.image) {
      this.ctx.pickImage(row.id);
      this.render();
      return;
    }
    const had = this.ctx.picked();
    this.ctx.pickImage(null);
    if (row.id !== this.data.work) this.ctx.ask("level.show", { level: row.id });
    else if (had) this.render();
  }

  // A % pressed: dragged sideways it follows the pointer; a plain click asks for a number.
  scrub(e, row, label) {
    if (e.button !== 0) return;
    e.preventDefault();
    const x0 = e.clientX;
    let moved = false, value = row.pct, sent = row.pct;
    follow(e, (ev) => {
      const dx = ev.clientX - x0;
      if (!moved && Math.abs(dx) < 3) return;
      moved = true;
      value = Math.max(0, Math.min(100, Math.round(row.pct + dx / SCRUB_PX)));
      label.textContent = `${value}%`;
      if (value !== sent) {
        sent = value;
        this.ctx.ask("layers.opacity", { id: row.id, value });
      }
    }, async () => {
      if (moved) return;
      const got = await askText("Opacity", row.ask, String(row.pct));
      if (got !== null) this.ctx.ask("layers.opacity", { id: row.id, value: got });
    });
  }

  async add(below) {
    const r = await this.ctx.ask("layers.suggest", { below });
    if (!r || !r.ok) return;
    const name = await askText("New level", "Name of the new Level:", r.value.name);
    if (name !== null && name.trim()) this.ctx.ask("layers.add", { below, name });
  }

  async rename() {
    const id = this.target();
    const row = this.data.rows.find((r) => r.id === id);
    if (!row) return;
    const name = await askText(row.image ? "Rename image" : "Rename level", "New name:", row.name);
    if (name !== null) this.ctx.ask("layers.rename", { id, name });
  }

  move(delta) {
    this.ctx.ask("layers.move", { id: this.target(), delta });
  }

  remove() {
    asking(this.ctx, "layers.delete", { id: this.target() });
  }
}

export class ScalesSection {
  constructor(ctx) {
    this.ctx = ctx;
    const frame = this.frame = ctx.frame;
    this.data = null;
    const sec = this.section = new Section(frame, "Scales", "scales", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    const body = sec.body;
    this.list = el("div", "hx-layer-list hx-scale-list");
    frame.tips.add(this.list, "The Scales, biggest first: click one to see it");
    body.appendChild(this.list);
    this.buttons = {};
    for (const row of [[["Rename...", () => this.rename()], ["Size...", () => this.size()]],
      [["Add larger", () => this.add(true)], ["Add smaller", () => this.add(false)]],
      [["Remove largest", () => asking(ctx, "scales.remove", { end: "top" })],
        ["Remove smallest", () => asking(ctx, "scales.remove", { end: "bottom" })]]]) {
      const r = el("div", "hx-button-row");
      for (const [text, run] of row) {
        const b = smallButton(text);
        b.addEventListener("click", run);
        frame.tips.add(b, SCALE_TIPS[text]);
        this.buttons[text] = b;
        r.appendChild(b);
      }
      body.appendChild(r);
    }
    this.note = new Description(frame, "layers.scales");
    body.appendChild(this.note.el);
    // Advanced (7.22): options few will need, folded at first.
    const bar = el("div", "hx-advanced-bar");
    this.chevron = uiIcon("chevron-right-10");
    const head = el("span", "hx-advanced-head", "Advanced");
    frame.tips.add(head, "Options few will need: click to fold or unfold them");
    bar.append(this.chevron, head);
    bar.addEventListener("click", () => this.toggleAdvanced());
    this.advanced = el("div", "hx-advanced hx-hidden");
    this.around = frame.checkbox("Show the big hexes around",
      () => ctx.ask("scales.around", { on: !(this.data && this.data.around) }));
    this.advanced.appendChild(this.around.el);
    body.append(bar, this.advanced);
  }

  toggleAdvanced() {
    const open = this.advanced.classList.contains("hx-hidden");
    this.advanced.classList.toggle("hx-hidden", !open);
    setIcon(this.chevron, open ? "chevron-down-10" : "chevron-right-10");
  }

  load(data) {
    this.data = data;
    this.list.replaceChildren();
    for (const row of data.rows) {
      const r = el("div", "hx-layer-row hx-scale-row", row.text);
      r.dataset.scale = String(row.scale);
      r.classList.toggle("hx-working", row.shown);
      r.classList.toggle("hx-picked", row.shown);
      r.addEventListener("click", () => !row.shown && this.ctx.ask("scale.show", { scale: row.scale }));
      this.list.appendChild(r);
    }
    this.note.set(data.note);
    this.buttons["Remove largest"].disabled = data.top === 0;
    this.buttons["Remove smallest"].disabled = data.bottom === 0;
    this.around.set(data.around);
  }

  async rename() {
    const k = this.data.shown;
    const row = this.data.rows.find((r) => r.scale === k);
    const name = await askText("Rename scale", "New name:", row ? row.text.split("    ")[0] : "");
    if (name !== null) this.ctx.ask("scales.rename", { scale: k, name });
  }

  async size() {
    const k = this.data.shown;
    const v = await asking(this.ctx, "scales.size", { scale: k });
    if (!v || !v.window) return;
    const got = await scaleWindow(v.window);
    if (got) asking(this.ctx, "scales.size", { scale: k, across: got.across, fit: got.fit });
  }

  async add(larger) {
    const v = await asking(this.ctx, "scales.add", { larger });
    if (!v || !v.window) return;
    const got = await scaleWindow(v.window);
    if (got) asking(this.ctx, "scales.add", { larger, name: got.name, across: got.across, fit: got.fit });
  }
}

// The Scale window (dialogs.ScaleDialog): the name (when it asks for one), the size, its
// description, and the fit; OK checks them as today and asks again with the reason.
export async function scaleWindow(w, error = "") {
  let fields = null;
  const got = await messageBox(w.title, w.prompt, [
    { label: "OK", value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], {
    plain: true,
    body: () => {
      const part = el("div", "hx-scale-window");
      const name = el("input", "hx-entry hx-dialog-control");
      name.value = w.name || "";
      const across = el("input", "hx-entry hx-dialog-control");
      across.type = "number";
      across.value = String(w.across);
      if (w.name !== null) part.append(el("label", "hx-field-label", "Name"), name);
      part.append(el("label", "hx-field-label", "Size"), across);
      part.appendChild(el("div", "hx-muted hx-small-text hx-scale-size", w.size));
      part.appendChild(el("label", "hx-field-label", "Fit"));
      const fits = el("div", "hx-scale-fits");
      let fit = w.fit;
      const radios = w.fits.map(([key, text]) => {
        const b = el("button", "hx-check hx-radio hx-dialog-control");
        b.type = "button";
        const icon = uiIcon(key === fit ? "ttk-radio-on" : "ttk-radio");
        b.append(icon, el("span", "", text));
        b.addEventListener("click", () => {
          fit = key;
          radios.forEach(([k2, ic]) => setIcon(ic, k2 === fit ? "ttk-radio-on" : "ttk-radio"));
        });
        fits.appendChild(b);
        return [key, icon];
      });
      part.appendChild(fits);
      if (error) part.appendChild(el("div", "hx-warn", error));
      fields = { name, across, fit: () => fit };
      return { el: part, value: () => true };
    },
  });
  if (!got || !fields) return null;
  const name = fields.name.value.trim(), fit = fields.fit();
  const across = Number.parseInt(fields.across.value.trim(), 10);
  const again = (why) => scaleWindow(Object.assign({}, w, {
    name: w.name === null ? null : name, across: Number.isFinite(across) ? across : w.across, fit }), why);
  if (w.name !== null && !name) return again("Give the Scale a name.");
  if (!Number.isFinite(across) || across < 2 || across > w.max) {
    return again(`The size is a whole number from 2 to ${w.max}.`);
  }
  if (fit === "shared" && across % 2 === 0) {
    return again("With shared rows a big hex has one small hex in the middle, so its size is odd: 3, 5, 7...");
  }
  return { name, across, fit };
}
