// The left panel's Icons section (14.06), as the old screen's (legacy_ui/icon_panel.py):
// which icon the Icon Tool holds, "Stamp at the hex center" (the Icon Tool follows it),
// and Link icon to tag, a menu of the Icon Tool's icon and every icon palette's icons,
// each with its picture, where picking one opens its window to tick the tags it carries
// (icon_palette_dialog.IconTagsDialog, 8.10) with the tag piece's checklist and buttons
// (14.05: a tag made there starts ticked; a deleted one is unticked). What it shows and
// does is the engine's (door_tools.icon_strip_of, door_icons.py).

import { Section, Description } from "./panels.js";
import { uiIcon } from "./uiicons.js";
import { messageBox, tellBox } from "./dialogs.js";
import { TagPicker } from "./tags.js";

const MENU_PICTURE = 20;   // an icon's picture in the menu, px (menu_icons.SIZE)
const THUMB = 40;          // the icon in the window, px (IconTagsDialog's px(40))
const CENTER_TIP = "Stamp icons at the hex's center, not where you click";
const LINK_TIP = "Give an icon tags: every hex with that icon gets them";

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

export class IconsSection {
  // ctx: {frame, settings(), ask(op, args), iconTool, iconLayer, tagPiece, keyLabel(cid)}
  constructor(ctx) {
    this.ctx = ctx;
    const frame = this.frame = ctx.frame;
    const sec = this.section = new Section(frame, "Icons", "icons", {
      settings: ctx.settings, setSetting: (k, v) => frame.setSetting(k, v) });
    const row = el("div", "hx-icons-row");
    this.title = el("span", "hx-strong", "");
    this.name = el("span", "", "");
    row.append(this.title, this.name);
    this.center = frame.checkbox("Stamp at the hex center", () => {
      ctx.iconTool.center = !ctx.iconTool.center;
      this.center.set(ctx.iconTool.center);
      if (this.onCenter) this.onCenter();   // Annotate's toolbar's box (14.10)
    });
    this.center.set(ctx.iconTool.center);
    frame.tips.add(this.center.el, CENTER_TIP);
    const link = this.link = el("button", "hx-button hx-small hx-more hx-link-icon", "Link icon to tag");
    link.type = "button";
    link.appendChild(uiIcon("ttk-combo-arrow"));
    link.addEventListener("click", () => this.openMenu());
    frame.tips.add(link, LINK_TIP);
    const linkRow = el("div", "hx-button-row");
    linkRow.appendChild(link);
    this.about = new Description(frame, "icons.about");
    sec.body.append(row, this.center.el, linkRow, this.about.el);
  }

  syncCenter() {
    this.center.set(this.ctx.iconTool.center);
  }

  // The Icon Tool's icon and its keys (IconPanel.mark_selected), from the Icon Tool's strip.
  load(strip) {
    if (!strip) return;
    const keys = this.ctx.keyLabel("tool.stamp");
    this.title.textContent = keys ? `Icon Tool (${keys}):` : "Icon Tool:";
    this.name.textContent = strip.stampText || "";
    this.about.set(strip.about || ["", ""]);
  }

  picture(it, size) {
    const box = el("span", "hx-menu-picture");
    box.appendChild(this.ctx.iconTool.chip(it, size));
    if (this.ctx.iconLayer && this.ctx.iconLayer.onPicture) {
      const off = this.ctx.iconLayer.onPicture(() => {
        if (!box.isConnected) { off(); return; }
        box.replaceChildren(this.ctx.iconTool.chip(it, size));
      });
    }
    return box;
  }

  // The menu (IconPanel._fill_menu), made when it opens, so it lists the icon palettes
  // as they are now.
  async openMenu() {
    const r = await this.ctx.ask("icons.link_menu", {});
    const m = r && r.ok ? r.value : null;
    if (!m) return;
    if (m.defs) this.ctx.iconLayer.add(m.defs);
    const pick = (it) => this.linkIcon(it.id);
    const items = [];
    if (m.stamp) {
      items.push({ label: m.stamp.label, picture: () => this.picture(m.stamp, MENU_PICTURE),
        run: () => pick(m.stamp) }, { sep: true });
    }
    for (const pal of m.palettes) {
      items.push({ label: pal.name, items: pal.items.map((it) => ({
        label: it.label, picture: () => this.picture(it, MENU_PICTURE), run: () => pick(it) })) });
    }
    const b = this.link.getBoundingClientRect();
    this.frame.menubar.popup(items, b.left, b.bottom, null);
  }

  // The window (IconTagsDialog): the icon, "Tags ... carries:", the checklist with the
  // tag buttons, the note, OK and Cancel. The ticks apply on OK, after today's question
  // when the map has hexes with an icon like it that isn't linked to it.
  async linkIcon(iid) {
    const ctx = this.ctx, frame = this.frame;
    const r = await ctx.ask("icons.link_window", { icon: iid });
    const w = r && r.ok ? r.value : null;
    if (!w) return null;
    if (w.defs) ctx.iconLayer.add(w.defs);
    let picker = null, done = null;
    await messageBox(w.title, "", [
      { label: "Cancel", value: null, cancel: true, tip: "Close without changing anything" },
      { label: "OK", value: true, main: true, tip: "Keep the changes and close" },
    ], {
      cls: "hx-link-dialog",
      body: () => {
        const part = el("div", "hx-link-window");
        const head = el("div", "hx-link-head");
        const thumb = el("span", "hx-chip hx-icon-chip hx-link-thumb");
        thumb.append(...ctx.iconTool.thumb(w.item, THUMB, false));
        head.append(thumb, el("span", "hx-strong", w.head));
        picker = new TagPicker(ctx.tagPiece, { tags: w.tags, rows: 14 });
        const note = new Description(frame, "icon_tags.note");
        note.set([w.note, ""]);
        part.append(head, picker.el, note.el);
        return { el: part, value: () => true };
      },
      before: async () => {
        const tags = picker.value();
        let v = await this.request("icons.link", { icon: iid, tags });
        if (v === undefined) return false;
        if (v && v.question) {
          const yes = await messageBox(v.question.title, v.question.text, [
            { label: "No", value: null, cancel: true },
            { label: "Yes", value: true, main: true }], { plain: true });
          v = await this.request("icons.link", { icon: iid, tags, link: !!yes });
          if (v === undefined) return false;
        }
        done = v;
        return true;
      },
    });
    if (picker) picker.close();
    if (done && done.tell) await tellBox(done.tell.title, done.tell.text);
    return done;
  }

  async request(op, args) {
    const r = await this.ctx.ask(op, args);
    return r && r.ok ? (r.value === undefined ? null : r.value) : undefined;
  }
}
