// The left panel's View and Grid sections (14.04), as the old screen's (legacy_ui/app.py
// _build_ui): View in step with the View menu and keys; Grid's changes are requests the
// engine runs (door_layers.py, "grid.set"), its values from the snapshot's "panels".
import { Section } from "./panels.js";
import { MIN_SIZE, MAX_SIZE } from "./map.js";

const COORD_MODES = ["Axial", "Cube", "Offset"];

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

// A dropdown in the theme (as the old screen's read-only Combobox).
function choice(values, onChange) {
  const s = el("select", "hx-select");
  for (const v of values) s.appendChild(new Option(v, v));
  s.addEventListener("change", () => onChange(s.value));
  return s;
}

// A number box (a Spinbox): Enter or leaving it sends what was typed.
function numberBox(lo, hi, step, onChange) {
  const n = el("input", "hx-entry hx-number");
  n.type = "number";
  n.min = String(lo);
  n.max = String(hi);
  n.step = String(step);
  const send = () => onChange(n.value);
  n.addEventListener("change", send);
  n.addEventListener("keydown", (e) => {
    if (e.key === "Enter") n.blur();
  });
  return n;
}

export class ViewSection {
  // ctx: {frame, map, commands, settings(), setSetting(k, v)}
  constructor(ctx) {
    this.ctx = ctx;
    const { frame, map } = ctx;
    const tips = frame.tips;
    this.section = new Section(frame, "View", "view", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    const g = el("div", "hx-form");
    const size = el("label", "", "Hex size");
    this.slider = el("input", "hx-slider");
    this.slider.type = "range";
    this.slider.min = String(Math.log(MIN_SIZE));
    this.slider.max = String(Math.log(MAX_SIZE));
    this.slider.step = "0.01";
    this.slider.addEventListener("input", () => map.zoomBy(Math.exp(Number(this.slider.value)) / map.size));
    tips.add(this.slider, "Zoom: how big the hexes are on screen (the wheel zooms too)");
    this.sizeLabel = el("span", "hx-muted hx-size-label");
    g.append(size, this.slider, this.sizeLabel);
    this.labels = frame.checkbox("Labels", () => ctx.commands.run("view.labels"));
    tips.add(this.labels.el, tips.tip("view.labels", "Show coordinate labels on the hexes"));
    this.mode = choice(COORD_MODES, (v) => map.setCoordMode(v));
    tips.add(this.mode, "How the labels write coordinates");
    this.mode.classList.add("hx-span2");
    g.append(this.labels.el, this.mode);
    this.gaps = frame.checkbox("Hex borders", () => ctx.commands.run("view.gaps"));
    tips.add(this.gaps.el, tips.tip("view.gaps",
      "Thin lines between the hexes; Paint, Annotate and Showcase each keep their own"));
    this.images = frame.checkbox("Show images on other Scales",
      () => frame.setSetting("images_other_scales", !ctx.settings().images_other_scales));
    tips.add(this.images.el, "Show image layers on every Scale, or only on the one they were added on");
    for (const b of [this.gaps.el, this.images.el]) {
      b.classList.add("hx-span3");
      g.appendChild(b);
    }
    const fit = el("button", "hx-button hx-span3 hx-wide", "Fit grid to window");
    fit.type = "button";
    fit.addEventListener("click", () => ctx.commands.run("view.fit"));
    tips.add(fit, tips.tip("view.fit", "Fit the whole grid in the window"));
    g.appendChild(fit);
    this.section.body.appendChild(g);
    map.on("view", () => this.refresh());
  }

  refresh() {
    const { map } = this.ctx;
    this.slider.value = String(Math.log(map.size));
    this.sizeLabel.textContent = `${Math.round(map.size)} px`;
    this.labels.set(!!map.showLabels);
    this.mode.value = map.coordMode;
    this.gaps.set(!!map.gaps);
    this.images.set(!!this.ctx.settings().images_other_scales);
  }
}

export class GridSection {
  // ctx: {frame, map, ask(op, args), commands, settings()}
  constructor(ctx) {
    this.ctx = ctx;
    this.data = null;
    const { frame } = ctx;
    const tips = frame.tips;
    this.section = new Section(frame, "Grid", "grid", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    const g = el("div", "hx-form hx-form2");
    this.shape = choice(["Rectangle"], (v) => this.send({ shape: v }, true));
    tips.add(this.shape, "The grid's outline: a rectangle, a hexagon, a triangle...");
    g.append(el("label", "", "Shape"), this.shape);
    const orient = el("div", "hx-radios");
    this.pointy = frame.radio("Pointy top", () => this.send({ pointy: true }, true));
    tips.add(this.pointy.el, "Hexes with a point at the top: rows run straight across");
    this.flat = frame.radio("Flat top", () => this.send({ pointy: false }, true));
    tips.add(this.flat.el, "Hexes with a flat top: columns run straight down");
    orient.append(this.pointy.el, this.flat.el);
    g.append(el("label", "", "Orientation"), orient);
    this.spins = {};
    for (const [key, label] of [["columns", "Columns"], ["rows", "Rows"], ["radius", "Radius"]]) {
      const lab = el("label", "", label);
      const box = numberBox(key === "radius" ? 0 : 1, 100, 1, (v) => this.send({ [key]: v }, false));
      tips.add(box, `The grid's ${label.toLowerCase()}: type a number, or click the arrows`);
      g.append(lab, box);
      this.spins[key] = { lab, box };
    }
    this.auto = frame.checkbox("Auto-expand when painting near the edge",
      () => ctx.commands.run("view.auto_expand"));
    tips.add(this.auto.el, tips.tip("view.auto_expand", "Grow the map when a stroke reaches its edge"));
    this.auto.el.classList.add("hx-span2");
    g.appendChild(this.auto.el);
    this.expand = numberBox(100, 250, 10, (v) => ctx.ask("grid.expand_max", { value: v }));
    tips.add(this.expand, "The most columns and rows auto-expand grows the map to");
    g.append(el("label", "", "Expand maximum"), this.expand);
    this.note = el("div", "hx-warn hx-span2 hx-hidden");
    g.appendChild(this.note);
    this.section.body.appendChild(g);
  }

  // A change to the grid; Shape and Orientation fit the grid to the window after it.
  async send(args, fit) {
    const r = await this.ctx.ask("grid.set", args);
    if (fit && r && r.ok) this.ctx.map.fitAll();
  }

  load(d) {
    this.data = d;
    if (this.shape.options.length !== d.shapes.length) {
      this.shape.replaceChildren(...d.shapes.map((v) => new Option(v, v)));
    }
    this.shape.value = d.shape;
    this.pointy.set(d.pointy);
    this.flat.set(!d.pointy);
    const rectLike = d.shape === "Rectangle" || d.shape === "Parallelogram";
    const free = d.shape === "Free-form";   // an explicit set of hexes: no sizes apply
    for (const key of ["columns", "rows", "radius"]) {
      const { lab, box } = this.spins[key];
      const on = key === "radius" ? !(rectLike || free) : rectLike;
      box.disabled = !on;
      box.max = String(key === "radius" ? d.maxRadius : d.top);
      if (document.activeElement !== box) box.value = String(d[key]);
      lab.classList.toggle("hx-muted", !on);
    }
    this.spins.radius.lab.textContent = d.shape === "Triangle" ? "Side" : "Radius";
    this.auto.set(!!this.ctx.settings().auto_expand);
    this.expand.min = String(d.minExpand);
    this.expand.max = String(d.hardMax);
    if (document.activeElement !== this.expand) this.expand.value = String(d.expandMax);
    this.note.textContent = d.note;
    this.note.classList.toggle("hx-hidden", !d.note);
  }
}
