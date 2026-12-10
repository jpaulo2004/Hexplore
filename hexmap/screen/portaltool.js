// The Portal Tool (13.06), as the old screen's (legacy_ui/link_tool.py, 9.15): click a hex, then
// the hex it leads to, on this Level or another (Level down and up between the clicks,
// Z and X: the first hex stays marked); a dashed line follows the pointer from the
// first hex; Esc cancels. The engine makes the portal (one undo step) and says what
// happened in the status bar's words.
//
// The options row (LinkBar): Two-way / One-way (remembered), a divider, and Marker, the
// marker new portals get: a click opens the marker window (markerwindow.js).
//
// The first hex's mark (LinkPicker.draw) is on the marks canvas: its outline at 0.86 of
// the hex in the accent color, dashed when it is on another Level (with "from <Level>"
// over it), a dot at its centre, and the line to the pointer, with an arrowhead for a
// one-way portal. Nothing of the map is drawn again.

import { cornerOffsets } from "./hexmath.js";
import { chipIcons } from "./swatches.js";
import { markerWindow } from "./markerwindow.js";

export const CHIP_W = 40, CHIP_H = 24;   // the Marker chip (LinkBar)

export class PortalTool {
  // ctx: {frame, link, map, iconLayer, ask(op, args), note(text), accent(), emptyColor()}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.data = null;    // the engine's portalRow
    this.buildRow();
    this.map.marks.push((g) => this.drawStart(g));
  }

  buildRow() {
    const frame = this.frame, tips = frame.tips;
    const row = this.row = document.createElement("div");
    row.className = "hx-portal-row";
    this.ways = document.createElement("span");
    this.ways.className = "hx-portal-ways";
    this.ways.setAttribute("role", "radiogroup");
    this.wayButtons = [];
    const sep = document.createElement("span");
    sep.className = "hx-row-sep hx-portal-sep";
    this.label = document.createElement("span");
    this.label.className = "hx-portal-marker-label";
    const dpr = window.devicePixelRatio || 1;
    const chip = this.chip = document.createElement("canvas");
    chip.className = "hx-portal-chip";
    chip.width = Math.round(CHIP_W * dpr);
    chip.height = Math.round(CHIP_H * dpr);
    chip.style.width = `${CHIP_W}px`;
    chip.style.height = `${CHIP_H}px`;
    chip.addEventListener("click", () => this.chooseMarker());
    this.label.addEventListener("click", () => this.chooseMarker());
    tips.add(chip, () => (this.data ? this.data.markerTip : ""));
    tips.add(this.label, () => (this.data ? this.data.markerTip : ""));
    row.append(this.ways, sep, this.label, chip);
    frame.addToolRow("link", row);
  }

  load(data) {
    if (!data) return;
    const first = !this.data;
    this.data = data;
    if (first) {
      for (const [text, oneWay, tip] of data.ways) {
        const r = this.frame.radio(text, () => this.ctx.ask("link_way", { one_way: oneWay }));
        r.el.dataset.oneWay = oneWay ? "1" : "0";
        r.el.classList.add("hx-portal-way");
        this.frame.tips.add(r.el, tip);
        this.wayButtons.push([oneWay, r]);
        this.ways.appendChild(r.el);
      }
      this.label.textContent = data.markerLabel;
    }
    for (const [oneWay, r] of this.wayButtons) r.set(oneWay === data.oneWay);
    this.drawChip();
    this.map.marksChanged();
  }

  // The marker new portals get: one marker, or three in random hues (LinkBar.refresh).
  drawChip() {
    const d = this.data, c = this.chip;
    if (!d) return;
    const dpr = window.devicePixelRatio || 1;
    const g = c.getContext("2d");
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, CHIP_W, CHIP_H);
    d.chip.forEach((id, i) => {
      const x = CHIP_W * (i + 0.5) / d.chip.length;
      chipIcons(this.ctx.iconLayer, g, [[id, null]], x, CHIP_H / 2, CHIP_H * 0.42, dpr);
    });
  }

  // The marker window for the marker new portals get (app.choose_default_marker).
  async chooseMarker() {
    const d = this.data;
    if (!d) return;
    const got = await markerWindow({
      link: this.ctx.link, iconLayer: this.ctx.iconLayer, menus: this.frame.menubar,
      emptyColor: this.ctx.emptyColor,
    }, Object.assign({}, d.window, {
      shape: d.marker.shape, color: d.marker.color, way: "both", random: d.marker.random,
    }));
    if (got) this.ctx.ask("link_marker", got);
  }

  // ------------------------------------------------------------ the clicks
  down(e, x, y) {
    const h = this.map.hexAt(x, y);
    this.ctx.link.request("portal.click", { h }).then((r) => {
      if (!r) return;
      if (r.ok && r.value && r.value.note) this.frame.flash(r.value.note, r.value.ms);
      else if (!r.ok && r.error) this.ctx.note(r.error);
    }).catch(() => {});
  }

  // The pointer moved: the line follows it.
  pointer() {
    if (this.start()) this.map.marksChanged();
  }

  start() {
    return this.data && this.frame.tool === "link" ? this.data.start : null;
  }

  // Esc, or another tool: the first hex is forgotten. False when there is none.
  cancel() {
    if (!this.data || !this.data.start) return false;
    this.data.start = null;
    this.map.marksChanged();
    this.ctx.link.request("portal.cancel").catch(() => {});
    return true;
  }

  drawStart(g) {
    const s = this.start();
    if (!s || !s.show) return;
    const map = this.map;
    const accent = this.ctx.accent();
    const [x, y] = map.centerOf(s.h[0], s.h[1]);
    const lw = 2.5;   // max(2, px(2.5)) at 100% display scale
    g.save();
    g.strokeStyle = g.fillStyle = accent;
    g.lineWidth = lw;
    g.lineJoin = "miter";
    g.setLineDash(s.other ? [6, 4] : []);
    g.beginPath();
    cornerOffsets(map.size * 0.86, map.pointy).forEach(([dx, dy], i) =>
      (i ? g.lineTo(x + dx, y + dy) : g.moveTo(x + dx, y + dy)));
    g.closePath();
    g.stroke();
    g.setLineDash([]);
    const r = Math.max(2.5, map.size * 0.1);
    g.beginPath();
    g.arc(x, y, r, 0, 2 * Math.PI);
    g.fill();
    if (s.other) {   // the first hex is on another Level: say which
      g.font = "12px " + getComputedStyle(document.body).fontFamily;
      g.textAlign = "center";
      g.textBaseline = "bottom";
      g.fillText(s.from, x, y - map.size * 0.95);
    }
    const p = map.hoverPoint();   // where it was while hover is frozen (13.09)
    if (p) {
      let [px, py] = p;
      const len = Math.hypot(px - x, py - y);
      const oneWay = this.data.oneWay;
      // Tk's arrowshape (lw*5, lw*6, lw*2): the line stops at the arrow's neck.
      const a = lw * 5, b = lw * 6, c = lw * 2;
      let ux = 0, uy = 0;
      if (len > 0) {
        ux = (px - x) / len;
        uy = (py - y) / len;
      }
      const tipX = px, tipY = py;
      if (oneWay && len > a) {
        px -= ux * a;
        py -= uy * a;
      }
      g.setLineDash([6, 4]);
      g.lineCap = "round";
      g.beginPath();
      g.moveTo(x, y);
      g.lineTo(px, py);
      g.stroke();
      g.setLineDash([]);
      if (oneWay && len > 0) {
        const w = c + lw / 2;
        g.beginPath();
        g.moveTo(tipX, tipY);
        g.lineTo(tipX - ux * b - uy * w, tipY - uy * b + ux * w);
        g.lineTo(tipX - ux * a, tipY - uy * a);
        g.lineTo(tipX - ux * b + uy * w, tipY - uy * b - ux * w);
        g.closePath();
        g.fill();
      }
    }
    g.restore();
  }
}
