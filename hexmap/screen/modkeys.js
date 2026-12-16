// The modifier keys held (13.01): the tools' hover outlines, Erase's legend and Move's
// row change at once as Shift, Ctrl (Cmd on macOS) and Alt (Option) go down and up, as
// the old screen's do (map_view._keys, modifiers). Read from every key and pointer
// event; all let go when the window loses the focus.

import { IS_MAC } from "./keys.js";

export class ModKeys {
  constructor() {
    this.shift = false;
    this.ctrl = false;   // Ctrl, or Cmd on macOS (the "multi" key)
    this.alt = false;
    this.listeners = [];
    this.watch(window);
  }

  // Every window the keys can come from: the main one, and a pop-out's (14.11).
  watch(win) {
    const take = (e) => this.take(e);
    for (const t of ["keydown", "keyup"]) win.addEventListener(t, take, true);
    for (const t of ["pointerdown", "pointermove", "pointerup"]) win.addEventListener(t, take, true);
    win.addEventListener("blur", () => this.set(false, false, false));
  }

  on(fn) {
    this.listeners.push(fn);
  }

  take(e) {
    const ctrl = IS_MAC ? e.metaKey || e.ctrlKey : e.ctrlKey;
    this.set(!!e.shiftKey, !!ctrl, !!e.altKey);
  }

  set(shift, ctrl, alt) {
    if (shift === this.shift && ctrl === this.ctrl && alt === this.alt) return;
    this.shift = shift;
    this.ctrl = ctrl;
    this.alt = alt;
    for (const fn of this.listeners) fn(this);
  }
}
