// Move (13.03), as the old screen's (legacy_ui/move_tool.py, 8.14): press on a hex and drag it,
// or the selection it is part of, to a new place. A ghost of the hexes follows the
// pointer, snapped to the grid, outlined in the mode's color. The keys held on letting
// go choose what the drop does: none moves, Shift swaps, Ctrl (Cmd on macOS)
// duplicates; the options row says it as the keys go down and up (MoveBar). Esc
// cancels; letting go over their own place does nothing. One undo step, done by the
// engine (Document.move_hexes), which also says every word the row and the status bar
// show (tool_words).
//
// The ghost is drawn on the marks canvas (as Select's overlays), never the map.

import { follow } from "./floating.js";
import { cornerOffsets } from "./hexmath.js";

export class MoveTool {
  // ctx: {frame, link, map, ask(op, args), note(text), mods, accent(), onSelection()}
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.drag = null;    // {hexes, fills, start, delta, mode, color, outside, seq}
    this.idle = "";      // the row's line while no drag is under way (from the engine)
    this.buildRow();
    this.map.marks.push((g) => this.drawGhost(g));
    ctx.mods.on(() => this.keys());
  }

  buildRow() {
    const row = this.row = document.createElement("div");
    row.classList.add("hx-move-row");
    this.nameEl = document.createElement("span");
    this.nameEl.className = "hx-strong hx-move-name";
    this.nameEl.textContent = "Move";
    this.textEl = document.createElement("span");
    this.textEl.className = "hx-fit-text hx-move-text";
    row.append(this.nameEl, this.textEl);
    this.frame.addToolRow("move", row);
  }

  // The row's words (MoveBar.show).
  show(name, text) {
    this.nameEl.textContent = name;
    this.textEl.textContent = text;
    this.frame.tips.add(this.textEl, text);
  }

  setIdle(text) {
    if (!text) return;
    this.idle = text;
    if (!this.drag) this.show("Move", text);
  }

  // The drop mode for the keys held (move_tool.mode_of): Ctrl (Cmd) duplicates, Shift
  // swaps, else move. Alt is left out (Alt+click dives).
  modeNow() {
    const m = this.ctx.mods;
    return m.ctrl ? "duplicate" : (m.shift ? "swap" : "move");
  }

  // ------------------------------------------------------------ the drag
  down(e, x, y) {
    const map = this.map;
    const h = map.hexAt(x, y);
    if (!map.has(h[0], h[1])) return;
    const link = this.ctx.link;
    const drag = { hexes: [], fills: [], start: h, delta: [0, 0], mode: this.modeNow(),
                   color: null, outside: false, seq: 0, ready: false };
    this.drag = drag;
    link.request("move.begin", { h }).then((r) => {
      if (this.drag !== drag) return;
      if (!r || !r.ok) {
        this.drag = null;
        if (r && r.error) this.ctx.note(r.error);
        return;
      }
      drag.hexes = r.value.hexes;
      drag.fills = r.value.fills;
      drag.ready = true;
      this.plan();
    }).catch(() => {});
    const rect = map.el.getBoundingClientRect();
    follow(e, (ev) => {
      if (this.drag !== drag) return;
      const at = map.hexAt(ev.clientX - rect.left, ev.clientY - rect.top);
      const delta = [at[0] - drag.start[0], at[1] - drag.start[1]];
      if (delta[0] === drag.delta[0] && delta[1] === drag.delta[1]) return;
      drag.delta = delta;
      map.marksChanged();
      this.plan();
    }, (ev) => {
      if (this.drag !== drag) return;   // cancelled with Esc
      this.ctx.mods.take(ev);
      this.drop();
    });
  }

  // Ask the engine what the drop would do now; the latest answer wins.
  plan() {
    const drag = this.drag;
    if (!drag || !drag.ready) return;
    const seq = ++drag.seq;
    this.ctx.link.request("move.plan", { delta: drag.delta, mode: drag.mode }).then((r) => {
      if (this.drag !== drag || seq !== drag.seq || !r || !r.ok) return;
      drag.color = r.value.color;
      drag.outside = r.value.outside;
      this.show(r.value.name, r.value.text);
      this.map.el.classList.toggle("hx-move-refused", !!r.value.outside);
      this.map.el.classList.toggle("hx-move-duplicate", drag.mode === "duplicate" && !r.value.outside);
      this.map.marksChanged();
    }).catch(() => {});
  }

  // Shift or Ctrl went down or up: the mode the drop would use now.
  keys() {
    const drag = this.drag;
    if (!drag) return;
    const mode = this.modeNow();
    if (mode === drag.mode) return;
    drag.mode = mode;
    this.plan();
  }

  drop() {
    const drag = this.drag;
    this.end();
    if (!drag.ready) {
      this.ctx.link.request("move.cancel").catch(() => {});
      return;
    }
    drag.mode = this.modeNow();
    this.ctx.link.request("move.drop", { delta: drag.delta, mode: drag.mode }).then((r) => {
      if (!r) return;
      if (!r.ok && r.error) this.ctx.note(r.error);
      else if (r.value && r.value.note) this.frame.flash(r.value.note);
    }).catch(() => {});
  }

  // Esc: the drag is dropped where it started (nothing happens).
  cancel() {
    if (!this.drag) return false;
    this.end();
    this.ctx.link.request("move.cancel").catch(() => {});
    return true;
  }

  end() {
    this.drag = null;
    this.map.el.classList.remove("hx-move-refused", "hx-move-duplicate");
    this.show("Move", this.idle);
    this.map.marksChanged();
  }

  // ------------------------------------------------------------ the ghost
  // The moving hexes' colors, half see-through, outlined in the mode's color, moved by
  // the drag (MoveGesture._ghost: Tk's 50% stipple).
  drawGhost(g) {
    const drag = this.drag;
    if (!drag || !drag.ready) return;
    const map = this.map;
    const color = drag.outside ? "#ff8a80" : (drag.color || this.ctx.accent());
    const pts = cornerOffsets(map.size * 0.97, map.pointy);
    const empty = this.ctx.emptyColor();
    g.save();
    g.lineWidth = 2;
    g.lineJoin = "miter";
    drag.hexes.forEach((h, i) => {
      const [cx, cy] = map.centerOf(h[0] + drag.delta[0], h[1] + drag.delta[1]);
      g.beginPath();
      pts.forEach(([dx, dy], k) => (k ? g.lineTo(cx + dx, cy + dy) : g.moveTo(cx + dx, cy + dy)));
      g.closePath();
      g.globalAlpha = 0.5;
      g.fillStyle = drag.fills[i] || empty;
      g.fill();
      g.globalAlpha = 1;
      g.strokeStyle = color;
      g.stroke();
    });
    g.restore();
  }
}
