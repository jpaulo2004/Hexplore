// The Icon Tool (13.01), as the old screen's (legacy_ui/icon_strip.py, app.py's icons row,
// map_view's stamping): its options row has the icon palette picker (every built-in
// and own icon palette), the strip of the palette's icons (scrolling; Shift+wheel picks
// the next or previous icon) and the icon in use at the row's end. A click or drag
// stamps the icon picked in the strip, one undo step a stroke; Shift+click takes an
// icon off the hex; an icon dragged from the strip and let go over the map is placed
// freely there. The tags an icon carries, placeholder names and auto-tags are the
// engine's.
//
// Each chip is drawn from the icon's shapes with the map's icon code
// (icon_strip.draw_icon_thumb): on the icon-thumb hexagon (its second look for the icon
// in use), the icon at the centre at most 1.2 times its size, a pattern icon on a hex of
// its swatch's color, and a dot for an icon that keeps its position. Each chip is drawn
// once per icon, size and theme, as the Swatch Tool's are.

import { askText, askYesNo } from "./dialogs.js";
import { uiIcon } from "./uiicons.js";
import { SLOT, BIG, StripRow, hexPath, chipIcons, CARD_HEX_R, CARD_PIC_W, CARD_PIC_H } from "./swatches.js";
import { follow } from "./floating.js";

const THUMB = 0.48;        // the thumb hexagon's radius, of the chip (s * 0.48)
const ICON_REACH = 1.45;   // an icon is drawn as on a hex this much bigger (r * 1.45)
const PATTERN_FIT = 0.86;  // a pattern icon's swatch-colored hex, inside the thumb's frame
const DRAG_SLOP = 5;       // px the pointer moves before a press on a chip is a drag
export const ERASE = "#ff8a80";   // colors.ERASE: the hover outline with Shift held

export class IconTool {
  // ctx: {frame, link, map, iconLayer, ask(op, args), themeId(), note(text), mods, accent()}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.strip = null;       // the engine's: {palettes, active, items, stamp}
    this.chips = new Map();  // key -> canvas, drawn once
    this.drawn = 0;
    this.dragging = null;    // an icon dragged from the strip toward the map
    this.center = true;      // "Stamp at the hex center" (the Icons section, 14.06)
    this.buildRow();
    if (ctx.iconLayer && ctx.iconLayer.onPicture) {
      ctx.iconLayer.onPicture(() => this.picturesCame());
    }
  }

  picturesCame() {
    this.chips.clear();
    if (this.strip) this.render();
  }

  buildRow() {
    const tips = this.frame.tips;
    this.stripRow = new StripRow(this.frame,
      "The icon palette the strip shows", () => this.openPicker(),
      { onAdd: () => this.newIcon(), addTip: "Add an icon to this palette" });
    this.row = this.stripRow.row;
    this.row.classList.add("hx-icon-row");
    this.current = document.createElement("span");
    this.current.className = "hx-current-swatch hx-current-icon";
    tips.add(this.current, "The icon the Icon Tool stamps");
    this.row.append(this.current);
    this.frame.addToolRow("stamp", this.row);
  }

  openPicker() {
    if (!this.strip) return;
    const extra = this.ctx.editIconPalettes
      ? ["-", { label: "Edit icon palettes...", run: () => this.ctx.editIconPalettes() }]
      : null;
    this.stripRow.popup(this.strip.palettes, this.strip.active,
      (id) => this.ctx.ask("icon_palette", { id }), extra);
  }

  async newIcon() {
    const r = await this.ctx.ask("icon_palettes.new_icon");
    let got = r && r.ok ? r.value : null;
    if (!got) return;
    if (got.askBuiltin) {
      if (!(await askYesNo(got.askBuiltin.title, got.askBuiltin.text))) return;
      const r2 = await this.ctx.ask("icon_palettes.new_icon", { copyBuiltin: true });
      got = r2 && r2.ok ? r2.value : null;
    }
    if (!got || !this.ctx.openPaletteIconDraft) return;
    this.ctx.openPaletteIconDraft(got.paletteId, got.draft, async (res) => {
      if (res && res.icon) {
        await this.ctx.ask("stamp_icon", { id: res.icon });
        this.stripRow.showLast();
      }
    });
  }

  editIcon(iid) {
    if (!this.strip || !this.ctx.openPaletteIcon) return;
    this.ctx.openPaletteIcon(this.strip.active, iid);
  }

  async renameIcon(it) {
    if (!this.strip) return;
    const name = await askText("Rename icon", "Icon name:", it.name || "");
    if (name !== null && name.trim()) {
      await this.ctx.ask("icon_palettes.rename_icon",
        { paletteId: this.strip.active, iconId: it.id, name: name.trim() });
    }
  }

  async removeIcon(it) {
    if (!this.strip) return;
    const pal = this.strip.palettes.find(([id]) => id === this.strip.active);
    const palName = pal ? pal[1] : "";
    if (await askYesNo("Remove icon",
      `Remove \u201c${it.name}\u201d from \u201c${palName}\u201d?\n\nIcons already stamped stay. You can undo this.`)) {
      await this.ctx.ask("icon_palettes.remove_icon",
        { paletteId: this.strip.active, iconId: it.id });
    }
  }

  load(strip) {
    if (strip) this.strip = strip;
    this.render();
  }

  items() {
    return this.strip ? this.strip.items : [];
  }

  isActive(it) {
    return !!this.strip && it.id === this.strip.stamp;
  }

  render() {
    const s = this.strip;
    if (!s) return;
    const pal = s.palettes.find(([id]) => id === s.active);
    this.stripRow.setName(pal ? pal[1] : "");
    const els = s.items.map((it, i) => {
      const el = document.createElement("div");
      el.className = "hx-chip hx-icon-chip";
      el.dataset.index = String(i);
      el.dataset.icon = it.id;
      const active = this.isActive(it);
      if (active) el.classList.add("hx-chosen");
      el.append(...this.thumb(it, SLOT, active));
      el.addEventListener("pointerdown", (e) => this.press(e, it));
      el.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (!this.strip || this.strip.builtin) return;
        this.frame.menubar.close();
        this.frame.menubar.popup([
          { label: "Edit icon...", run: () => this.editIcon(it.id) },
          { label: "Rename...", run: () => this.renameIcon(it) },
          { label: "Remove from palette", run: () => this.removeIcon(it) },
        ], e.clientX, e.clientY, null);
      });
      el.addEventListener("pointerenter", () => this.frame.setHover(it.text));
      el.addEventListener("pointerleave", () => this.frame.setHover(null));
      this.itemTip(el, it);
      return el;
    });
    this.stripRow.inner.replaceChildren(...els);
    this.drawCurrent();
    this.stripRow.arrows();
  }

  // The preview card takes the place of the strip item's tooltip (9.06; 13.08).
  itemTip(el, it) {
    this.ctx.card.attach(el, {
      content: () => this.ctx.link.request("card.icon", { id: it.id }).then((r) => (r && r.ok ? r.value : null)),
      picture: () => this.cardPicture(it),
    });
  }

  // The card's picture (13.08): the icon magnified on a hex, as on the map: a pattern
  // or landmark on its hex's color, any other icon on an empty hex.
  cardPicture(it) {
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
    hexPath(g, w / 2, h / 2, r);
    g.fillStyle = it.kind === "pattern" ? it.bg : this.ctx.emptyColor();
    g.fill();
    chipIcons(this.ctx.iconLayer, g, [it.kind === "pattern" ? [it.ref, it.color] : [it.ref]], w / 2, h / 2, r, dpr);
    hexPath(g, w / 2, h / 2, r);
    g.strokeStyle = "#15171c";
    g.lineWidth = 2;
    g.stroke();
    return c;
  }

  // The thumb: the icon-thumb hexagon, the chip, and the dot when it keeps its position.
  thumb(it, size, active) {
    const back = uiIcon("icon-thumb", { second: true });
    if (active) back.classList.add("hx-chosen");
    const out = [back, this.chip(it, size)];
    if (it.keeps) out.push(uiIcon("icon-thumb-dot"));
    return out;
  }

  chip(it, size) {
    const dpr = window.devicePixelRatio || 1;
    const key = JSON.stringify([it.ref, it.kind, it.bg, it.color, size, dpr, this.ctx.themeId()]);
    let c = this.chips.get(key);
    if (!c) {
      c = document.createElement("canvas");
      c.width = Math.round(size * dpr);
      c.height = Math.round(size * dpr);
      const g = c.getContext("2d");
      g.scale(dpr, dpr);
      const r = size * THUMB, cx = size / 2, cy = size / 2;
      if (it.kind === "pattern") {   // on its swatch's color, filling the hex (11.14)
        const rr = r * PATTERN_FIT;
        hexPath(g, cx, cy, rr);
        g.fillStyle = it.bg;
        g.fill();
        chipIcons(this.ctx.iconLayer, g, [[it.ref, it.color]], cx, cy, rr, dpr);
      } else {
        chipIcons(this.ctx.iconLayer, g, [[it.ref]], cx, cy, r * ICON_REACH, dpr);
      }
      this.drawn += 1;
      this.chips.set(key, c);
    }
    const copy = document.createElement("canvas");
    copy.width = c.width;
    copy.height = c.height;
    copy.style.width = `${size}px`;
    copy.style.height = `${size}px`;
    copy.getContext("2d").drawImage(c, 0, 0);
    return copy;
  }

  drawCurrent() {
    const it = this.items().find((x) => this.isActive(x));
    if (!it) {
      this.current.replaceChildren();
      return;
    }
    const box = document.createElement("span");
    box.className = "hx-chip hx-icon-chip hx-big";
    box.append(...this.thumb(it, BIG, false));
    this.current.replaceChildren(box);
  }

  // ------------------------------------------------------------ picking
  pick(it) {
    this.ctx.ask("stamp_icon", { id: it.id });
    if (this.frame.tool !== "stamp") this.frame.setTool("stamp");
  }

  // Shift+wheel: the next (+1) or previous (-1) icon, wrapping round (app.step_icon),
  // named in the status bar.
  step(delta) {
    const items = this.items();
    if (!items.length) return;
    const i = items.findIndex((it) => this.isActive(it));
    const n = i < 0 ? (delta > 0 ? 0 : items.length - 1) : (i + delta + items.length) % items.length;
    this.pick(items[n]);
    this.stripRow.show(n);
    this.frame.flash(items[n].text, 2500);
  }

  // A press on a chip: a click picks the icon; a drag takes it to the map, where letting
  // go places it freely (icon_strip._press, _drag_motion, _release).
  press(e, it) {
    if (e.button !== 0) return;
    e.preventDefault();
    const x0 = e.clientX, y0 = e.clientY;
    let moved = false;
    this.frame.tips.hide && this.frame.tips.hide();
    follow(e, (ev) => {
      if (!moved && Math.abs(ev.clientX - x0) + Math.abs(ev.clientY - y0) > DRAG_SLOP) {
        moved = true;
        this.dragging = it;
        document.body.classList.add("hx-dragging-icon");
      }
    }, (ev) => {
      document.body.classList.remove("hx-dragging-icon");
      this.dragging = null;
      if (!moved) {
        this.pick(it);
        return;
      }
      this.dropAt(it, ev.clientX, ev.clientY);
    });
  }

  // map_view.drop_icon_at: on the hex under the pointer, where it was let go.
  dropAt(it, clientX, clientY) {
    const map = this.map;
    const r = map.el.getBoundingClientRect();
    const x = clientX - r.left, y = clientY - r.top;
    if (x < 0 || y < 0 || x > r.width || y > r.height) return;
    const h = map.hexAt(x, y);
    if (!map.has(h[0], h[1])) return;
    const [cx, cy] = map.centerOf(h[0], h[1]);
    this.ctx.ask("drop_icon", { id: it.id, h, at: [(x - cx) / map.size, (y - cy) / map.size] });
  }

  // The hover outline: the accent color; with Shift held, the erase salmon.
  outlineColor() {
    return this.ctx.mods.shift ? ERASE : this.ctx.accent();
  }

  // ------------------------------------------------------------ stamping
  down(e, x, y) {
    const map = this.map;
    const h = map.hexAt(x, y);
    if (e.shiftKey) {   // Shift+click takes an icon off; the rest of the drag does nothing
      this.ctx.ask("unstamp", { h });
      return;
    }
    const link = this.ctx.link;
    let open = true;
    const args = { h, tool: "stamp" };
    if (!this.center) {   // where the press was, in hex radii from the hex's center
      const [cx, cy] = map.centerOf(h[0], h[1]);
      args.at = [(x - cx) / map.size, (y - cy) / map.size];
    }
    link.request("stroke.begin", args).then((r) => {
      this.said(r);
      if (r && !r.ok) open = false;
    }).catch(() => {});
    let last = h;
    const rect = map.el.getBoundingClientRect();
    const reach = (ev) => {
      if (!open) return;
      const at = map.hexAt(ev.clientX - rect.left, ev.clientY - rect.top);
      if (at[0] === last[0] && at[1] === last[1]) return;
      last = at;
      link.request("stroke.hex", { h: at }).then((res) => {
        if (res && res.value && res.value.note) this.ctx.note(res.value.note);
      }).catch(() => {});
    };
    // The browser may fold the last moves into the release: it counts as one too.
    follow(e, reach, (ev) => {
      reach(ev);
      link.request("stroke.end").catch(() => {});
    });
  }

  said(r) {
    if (!r) return;
    if (r.value && r.value.note) this.ctx.note(r.value.note);
    if (!r.ok && r.error) this.ctx.note(r.error);
  }
}
