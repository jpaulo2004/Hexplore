// Hold Space to freeze every hover effect (13.09; Stage 12 future list section 7, the
// hover inventory, items 1 to 14, 31 and 35). While the key is held, nothing changes on
// hover: the map's hover outline, the lit route, the line from the selected hex and the
// Portal Tool's line stay where they were (on their hexes as the map pans and zooms);
// the hover window, floating and docked, keeps its hex, also off the map; the status bar
// keeps its hover text; an open preview card stays, and no new card or tooltip opens.
// Clicks on the map do nothing (panning and zooming still work); the hover window's
// folds and portal lines, a card's folds and every control can be clicked. Letting go
// brings everything back to what is under the pointer at once. Losing the window's
// focus lets go too.
//
// The key is the command "Hold to freeze hover" (shortcuts.py: Space in both layouts,
// changed in Edit > Shortcuts): a key press runs it (keys.js; its repeats change
// nothing); letting go of that key, any modifiers held or not, ends it. In a text box
// Space types a space, and in a question box it presses the focused button, as the
// keys do there anyway (guard.js).

import { specOf } from "./keys.js";

export const COMMAND = "view.freeze_hover";

export class HoverFreeze {
  // ctx: {keys, map, frame, card, tips, routeTool, hover}
  constructor(ctx) {
    this.ctx = ctx;
    this.on = false;
    window.addEventListener("keyup", (e) => {
      if (this.on && this.isOurs(e)) this.stop();
    }, true);
    window.addEventListener("blur", () => this.stop());
  }

  // The key let go is one of the command's (by the key alone: a modifier pressed or let
  // go meanwhile doesn't keep it frozen).
  isOurs(e) {
    const spec = specOf(e);
    if (!spec) return false;
    const key = spec.split("+").pop();
    return (this.ctx.keys.keys[COMMAND] || []).some((k) => k.split("+").pop() === key);
  }

  start() {
    if (this.on) return;   // a held key repeats
    this.on = true;
    const c = this.ctx;
    c.map.freeze(true);
    c.frame.freezeHover(true);
    c.card.frozen = true;
    c.tips.frozen = true;
    document.body.classList.add("hx-frozen");
  }

  stop() {
    if (!this.on) return;
    this.on = false;
    const c = this.ctx;
    document.body.classList.remove("hx-frozen");
    c.tips.frozen = false;
    c.card.unfreeze();
    c.frame.freezeHover(false);
    c.map.freeze(false);   // the hex under the pointer now: the outline, the hover window
    c.routeTool.hover();   // the route under the pointer now
  }
}
