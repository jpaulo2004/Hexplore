// The Swatch Tool (12.16), as the old screen's (legacy_ui/swatch_strip.py, app.py's colors
// row, map_view's strokes): its options row has the palette picker, the strip (Air and
// Void, then the palette's swatches; it scrolls sideways when they don't all fit) and
// the swatch in use. A click or drag paints, one undo step a stroke; Shift+click fills
// the connected area of the same color; Shift+wheel picks the next or previous swatch;
// right-drag pans. The rules, the placeholder names and auto-expand are the engine's.
//
// Every chip shows the icons a hex painted with it gets (its tags' pattern, the
// swatch's own icons, its tag icon; patterns in patterns.mark_color's color), drawn with
// the map's own icon code: 24 px chips, the hexagon 0.42 of the slot, 0.32 inside the
// ring of the swatch in use. Air and Void keep their symbols; a photo swatch shows its
// icons over its photo. Each chip is drawn once per swatch, size and theme.

import { askYesNo } from "./dialogs.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { SQRT3, hexLine } from "./hexmath.js";
import { Pictures } from "./pictures.js";
import { follow } from "./floating.js";

export const SLOT = 24;            // a chip's side, px (the old strip's px(24))
export const BIG = 26;                    // the swatch in use, at the row's end (px(26))
const RADIUS = 0.42, IN_RING = 0.32;
// The preview card's hex (13.07): about 225 px from corner to corner.
export const CARD_HEX_R = 112, CARD_PIC_W = 280, CARD_PIC_H = 232;
export const GAP = 2;

export function hexPath(g, cx, cy, r) {
  g.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = (60 * i - 30) * Math.PI / 180;
    const x = cx + r * Math.cos(a), y = cy + r * Math.sin(a);
    if (i) g.lineTo(x, y);
    else g.moveTo(x, y);
  }
  g.closePath();
}

// The hexagon of radius 1, for the patterns' clip (icons.js asks the map).
export function unitHex(clip, pointy = true) {
  const p = new Path2D();
  for (let i = 0; i < 6; i++) {
    const a = (60 * i - (pointy ? 30 : 0)) * Math.PI / 180;
    if (i) p.lineTo(clip * Math.cos(a), clip * Math.sin(a));
    else p.moveTo(clip * Math.cos(a), clip * Math.sin(a));
  }
  p.closePath();
  return p;
}

// A tool's options row (12.16; 13.01 shares it with the Icon Tool and the Route Tool):
// a palette picker, then the strip of the palette's items, scrolling sideways with
// arrows when they don't all fit. The tool adds what follows (the item in use).
// Icons drawn on a chip (a canvas `g` scaled by dpr) with the map's icon code: each
// [id, color] of the icon table at cx, cy, on a pointy hex of radius r (patterns cut
// to it).
export function chipIcons(layer, g, icons, cx, cy, r, dpr, pointy = true) {
  const map = layer.map;
  const saved = { wt: map.wt, hexShape: map.hexShape };
  map.wt = { dpr, rect: [0, 0, 0, 0] };
  map.hexShape = (clip) => unitHex(clip, pointy);
  try {
    for (const [id, color] of icons) {
      const d = layer.table.get(id);
      if (d) layer.drawIcon(g, d, id, cx, cy, r, color, 1, 1);
    }
  } finally {
    map.wt = saved.wt;
    map.hexShape = saved.hexShape;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
}

export class StripRow {
  constructor(frame, pickerTip, onPicker, { onAdd = null, addTip = "" } = {}) {
    this.frame = frame;
    const tips = frame.tips;
    const row = this.row = document.createElement("div");
    // The palette picker: a dropdown of the palettes.
    const pick = this.picker = document.createElement("button");
    pick.type = "button";
    pick.className = "hx-combo";
    this.pickerName = document.createElement("span");
    this.pickerName.className = "hx-combo-text";
    pick.append(this.pickerName, uiIcon("ttk-combo-arrow"));
    pick.addEventListener("click", () => onPicker());
    tips.add(pick, pickerTip);
    // The strip, with its arrows when it scrolls, and optional + at the end.
    const strip = this.stripEl = document.createElement("div");
    strip.className = "hx-strip";
    const box = document.createElement("div");
    box.className = "hx-strip-box";
    this.leftArrow = this.arrow("chevron-left", -1);
    this.rightArrow = this.arrow("chevron-right", 1);
    this.track = document.createElement("div");
    this.track.className = "hx-strip-track";
    this.inner = document.createElement("div");
    this.inner.className = "hx-strip-inner";
    this.track.appendChild(this.inner);
    box.append(this.leftArrow, this.track, this.rightArrow);
    strip.appendChild(box);
    this.plus = null;
    if (onAdd) {
      const plus = this.plus = document.createElement("button");
      plus.type = "button";
      plus.className = "hx-strip-plus";
      plus.appendChild(uiIcon("plus-hexagon", { second: true }));
      plus.addEventListener("click", () => onAdd());
      if (addTip) tips.add(plus, addTip);
      strip.appendChild(plus);
    }
    this.track.addEventListener("wheel", (e) => {
      e.preventDefault();
      this.scrollBy((e.deltaY || e.deltaX) > 0 ? 1 : -1);
    }, { passive: false });
    this.track.addEventListener("scroll", () => this.arrows());
    new ResizeObserver(() => this.arrows()).observe(this.track);
    row.append(pick, strip);
  }

  arrow(icon, dir) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "hx-strip-arrow hx-hidden";
    b.appendChild(uiIcon(icon));
    b.addEventListener("click", () => this.scrollBy(3 * dir));
    this.frame.tips.add(b, dir < 0 ? "Scroll the strip left" : "Scroll the strip right");
    return b;
  }

  scrollBy(steps) {
    this.track.scrollLeft += steps * (SLOT + GAP);
    this.arrows();
  }

  // The arrows show only while the strip doesn't fit.
  arrows() {
    const t = this.track;
    const need = t.scrollWidth > t.clientWidth + 2;
    this.leftArrow.classList.toggle("hx-hidden", !need);
    this.rightArrow.classList.toggle("hx-hidden", !need);
  }

  setName(name) {
    this.pickerName.textContent = name;
  }

  // The picker's menu: the palettes, the one on show ticked, and optional footer items.
  popup(palettes, active, onPick, extra = null) {
    const menu = this.frame.menubar;
    const r = this.picker.getBoundingClientRect();
    menu.close();
    const items = palettes.map(([id, name]) => ({
      label: name, radio: () => active === id, run: () => onPick(id),
    }));
    if (extra && extra.length) items.push(...extra);
    menu.popup(items, r.left, r.bottom, null);
  }

  // Bring item i into view (Shift+wheel), or the last item.
  show(i) {
    const el = this.inner.children[i];
    if (el) el.scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  showLast() {
    this.show(this.inner.children.length - 1);
  }
}

export class SwatchTool {
  // ctx: {frame, link, map, iconLayer, ask(op, args), themeId(), note(text)}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.strip = null;      // the engine's: {palettes, active, items}
    this.paint = null;      // the engine's: {fill, link, color}
    this.chips = new Map(); // key -> canvas, drawn once
    this.drawn = 0;         // chips drawn, for the perf rows and the tests
    this.pictures = new Pictures(() => this.photosCame());
    this.buildRow();
    if (ctx.iconLayer && ctx.iconLayer.onPicture) {
      ctx.iconLayer.onPicture(() => this.photosCame());
    }
  }

  // ------------------------------------------------------------ the options row
  buildRow() {
    const tips = this.frame.tips;
    this.stripRow = new StripRow(this.frame, "The palette the strip shows",
      () => this.openPicker(),
      { onAdd: () => this.newSwatch(), addTip: "Add a swatch to this palette" });
    this.row = this.stripRow.row;
    this.row.classList.add("hx-swatch-row");
    this.picker = this.stripRow.picker;
    this.pickerName = this.stripRow.pickerName;
    this.track = this.stripRow.track;
    this.inner = this.stripRow.inner;
    // Custom...: paint with a color of your own.
    const customBtn = this.customBtn = document.createElement("button");
    customBtn.type = "button";
    customBtn.className = "hx-button hx-small hx-swatch-custom";
    customBtn.textContent = "Custom...";
    tips.add(customBtn, "Paint with a color of your own");
    const colorInput = this.colorInput = document.createElement("input");
    colorInput.type = "color";
    colorInput.className = "hx-swatch-picker";
    customBtn.addEventListener("click", () => {
      colorInput.value = (this.paint && this.paint.color) || "#888888";
      colorInput.click();
    });
    colorInput.addEventListener("change", () => this.ctx.ask("swatch", { color: colorInput.value }));
    // The swatch in use.
    this.current = document.createElement("span");
    this.current.className = "hx-current-swatch";
    tips.add(this.current, "The color the Swatch Tool paints with");
    this.row.append(customBtn, colorInput, this.current);
    this.frame.addToolRow("paint", this.row);
  }

  arrows() {
    this.stripRow.arrows();
  }

  openPicker() {
    if (!this.strip) return;
    const extra = this.ctx.editPalettes
      ? ["-", { label: "Edit palettes...", run: () => this.ctx.editPalettes() }]
      : null;
    this.stripRow.popup(this.strip.palettes, this.strip.active,
      (id) => this.ctx.ask("palette", { id }), extra);
  }

  async newSwatch() {
    const r = await this.ctx.ask("palettes.new_swatch");
    let got = r && r.ok ? r.value : null;
    if (!got) return;
    if (got.askBuiltin) {
      if (!(await askYesNo(got.askBuiltin.title, got.askBuiltin.text))) return;
      const r2 = await this.ctx.ask("palettes.new_swatch", { copyBuiltin: true });
      got = r2 && r2.ok ? r2.value : null;
    }
    if (!got || !this.ctx.openSwatchDraft) return;
    this.ctx.openSwatchDraft(got.paletteId, got.fill, async (res) => {
      if (res && res.swatch) {
        await this.ctx.ask("swatch", { palette: res.palette, swatch: res.swatch });
        this.stripRow.showLast();
      }
    });
  }

  // ------------------------------------------------------------ the engine's
  load(strip, paint) {
    if (strip) this.strip = strip;
    if (paint !== undefined) this.paint = paint;
    this.render();
  }

  items() {
    return this.strip ? this.strip.items : [];
  }

  // The item the Swatch Tool paints with (the swatch it links to; Air or Void; a
  // custom color marks swatches of its color).
  isActive(it) {
    const p = this.paint;
    if (!p) return false;
    if (it.kind === "air" || it.kind === "void") return p.fill === it.kind;
    if (p.link) return p.link[0] === this.strip.active && p.link[1] === it.id;
    return it.kind === "color" && it.fill === p.fill;
  }

  render() {
    const s = this.strip;
    if (!s) return;
    const pal = s.palettes.find(([id]) => id === s.active);
    this.stripRow.setName(pal ? pal[1] : "");
    const els = [];
    s.items.forEach((it, i) => {
      const el = document.createElement("div");
      el.className = "hx-chip";
      el.dataset.index = String(i);
      el.dataset.kind = it.kind;
      if (it.id) el.dataset.swatch = it.id;
      const active = this.isActive(it);
      if (active) el.classList.add("hx-chosen");
      if (it.kind === "air" || it.kind === "void") {
        const icon = uiIcon(it.kind, { second: true });
        if (active) icon.classList.add("hx-chosen");
        el.appendChild(icon);
      } else {
        if (active) el.appendChild(uiIcon("swatch-ring"));
        el.appendChild(this.chip(it, SLOT, active));
      }
      el.addEventListener("click", () => this.pick(it));
      el.addEventListener("pointerenter", () => this.frame.setHover(it.text));
      el.addEventListener("pointerleave", () => this.frame.setHover(null));
      // The preview card takes the place of the item's tooltip (13.07).
      this.ctx.card.attach(el, {
        content: () => this.ctx.link.request("card.swatch", it.kind === "air" || it.kind === "void"
          ? { special: it.kind } : { palette: this.strip.active, swatch: it.id }).then((r) => (r && r.ok ? r.value : null)),
        picture: () => this.cardPicture(it),
      });
      els.push(el);
    });
    this.inner.replaceChildren(...els);
    this.drawCurrent();
    this.arrows();
  }

  // The chip of item `it`: a canvas, drawn once per swatch, size and theme.
  chip(it, size, active) {
    const dpr = window.devicePixelRatio || 1;
    const key = JSON.stringify([it.kind, it.fill, it.icons, size, active, dpr, this.ctx.themeId()]);
    let c = this.chips.get(key);
    if (c && !(it.kind === "photo" && !c.photoDrawn && this.pictures.get(it.fill.p))) {
      return c.cloneable ? this.copy(c) : c;
    }
    c = document.createElement("canvas");
    c.width = Math.round(size * dpr);
    c.height = Math.round(size * dpr);
    c.style.width = `${size}px`;
    c.style.height = `${size}px`;
    const g = c.getContext("2d");
    g.scale(dpr, dpr);
    const r = size * (active ? IN_RING : RADIUS);
    const cx = size / 2, cy = size / 2;
    if (this.drawHex(g, it, cx, cy, r, dpr)) c.photoDrawn = true;
    this.drawn += 1;
    c.cloneable = true;
    this.chips.set(key, c);
    return this.copy(c);
  }

  // A swatch on a pointy hex of radius r: its color or photo, then its icons with the
  // map's icon code. True when a photo's picture was drawn.
  drawHex(g, it, cx, cy, r, dpr) {
    let photo = false;
    hexPath(g, cx, cy, r);
    if (it.kind === "photo") {
      g.fillStyle = it.fill.a;
      g.fill();
      const img = this.pictures.get(it.fill.p);
      if (img) {
        g.save();
        g.clip();
        const k = Math.max((SQRT3 * r) / img.naturalWidth, (2 * r) / img.naturalHeight);
        g.translate(cx, cy);
        g.drawImage(img, -img.naturalWidth * k / 2, -img.naturalHeight * k / 2,
          img.naturalWidth * k, img.naturalHeight * k);
        g.restore();
        photo = true;
      }
    } else {
      g.fillStyle = it.fill;
      g.fill();
    }
    this.drawIcons(g, it.icons || [], cx, cy, r, dpr);
    return photo;
  }

  // The preview card's picture (13.07): the swatch on a large hex (about 225 px across)
  // with its inherited icons; Air and Void their symbol, large.
  cardPicture(it) {
    if (it.kind === "air" || it.kind === "void") {
      const icon = uiIcon(it.kind);
      icon.classList.add("hx-card-symbol");
      return icon;
    }
    const dpr = window.devicePixelRatio || 1;
    const w = CARD_PIC_W, h = CARD_PIC_H, r = CARD_HEX_R;
    const c = document.createElement("canvas");
    c.className = "hx-card-hex";
    c.width = Math.round(w * dpr);
    c.height = Math.round(h * dpr);
    c.style.width = `${w}px`;
    c.style.height = `${h}px`;
    const g = c.getContext("2d");
    g.scale(dpr, dpr);
    this.drawHex(g, it, w / 2, h / 2, r, dpr);
    hexPath(g, w / 2, h / 2, r);   // a dark outline round it (the user's design)
    g.strokeStyle = "#15171c";
    g.lineWidth = 2;
    g.stroke();
    return c;
  }

  // A chip canvas can be in one place only: each use gets a copy of the drawing.
  copy(src) {
    const c = document.createElement("canvas");
    c.width = src.width;
    c.height = src.height;
    c.style.width = src.style.width;
    c.style.height = src.style.height;
    c.getContext("2d").drawImage(src, 0, 0);
    return c;
  }

  // The swatch's icons, with the map's icon code, on a pointy hex of radius r.
  drawIcons(g, icons, cx, cy, r, dpr) {
    chipIcons(this.ctx.iconLayer, g, icons, cx, cy, r, dpr);
  }

  photosCame() {
    this.chips.clear();
    this.render();
    this.drawCurrent();
  }

  drawCurrent() {
    const p = this.paint;
    if (!p) {
      this.current.replaceChildren();
      return;
    }
    const it = this.currentItem();
    if (it && (it.kind === "air" || it.kind === "void")) {   // its symbol
      this.current.replaceChildren(uiIcon(it.kind));
      return;
    }
    this.current.replaceChildren(this.chip(it || { kind: "color", fill: p.color, icons: [] }, BIG, false));
  }

  currentItem() {
    return this.items().find((it) => this.isActive(it)) || null;
  }

  // ------------------------------------------------------------ picking
  pick(it) {
    if (it.kind === "air" || it.kind === "void") this.ctx.ask("swatch", { special: it.kind });
    else this.ctx.ask("swatch", { palette: this.strip.active, swatch: it.id });
    if (this.frame.tool !== "paint") this.frame.setTool("paint");
  }

  // Shift+wheel: the next (+1) or previous (-1) swatch, wrapping round (app.step_swatch).
  step(delta) {
    const items = this.items();
    if (!items.length) return;
    let i = items.findIndex((it) => this.isActive(it));
    if (i < 0) {
      const p = this.paint;
      i = p ? items.findIndex((it) => it.kind === "color" && it.fill === p.fill) : -1;
      if (i < 0) i = delta > 0 ? -1 : 0;
    }
    const n = (i + delta + items.length) % items.length;
    this.pick(items[n]);
    this.stripRow.show(n);
  }

  // The hover outline's color while painting.
  outlineColor() {
    return this.paint ? this.paint.color : null;
  }

  // ------------------------------------------------------------ painting
  down(e, x, y) {
    const map = this.map;
    const h = map.hexAt(x, y);
    if (e.shiftKey) {   // Shift+click fills (8.07); the rest of the drag does nothing
      if (map.has(h[0], h[1])) this.ctx.ask("fill", { h });
      return;
    }
    const link = this.ctx.link;
    link.request("stroke.begin", { h }).then((r) => this.said(r)).catch(() => {});
    let last = h;
    const r = map.el.getBoundingClientRect();
    follow(e, (ev) => {
      const at = map.hexAt(ev.clientX - r.left, ev.clientY - r.top);
      if (at[0] === last[0] && at[1] === last[1]) return;
      last = at;
      link.request("stroke.hex", { h: at }).then((res) => this.said(res)).catch(() => {});
    }, () => {
      link.request("stroke.end").catch(() => {});
    });
  }

  said(r) {
    if (r && r.value && r.value.note) this.ctx.note(r.value.note);
  }
}
