// The offer to install Pillow (14b), as the old screen's (app.require_pillow,
// dialogs.PillowInstallDialog): one piece for every window that needs it (Import Image...,
// Add image..., the tag window's photo). The engine runs pip (hexmap/door_pillow.py); this
// asks the question, shows the window that follows the install, and goes on with what was
// asked for once Pillow is in. The window holds nothing else back: the map can be used
// meanwhile, and it stays over a window that is open. It is dragged by its title.

import { messageBox, tellBox } from "./dialogs.js";
import { follow } from "./floating.js";

const POLL_MS = 120;   // how often it looks at the install, as today

function el(tag, cls, text) {
  const e = document.createElement(tag);
  e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

export class PillowOffer {
  constructor(link) {
    this.link = link;
    this.window = null;   // {el, line, cancelled} while an install is followed
  }

  // What was asked for needs Pillow: `ask` is the engine's question, and `then` goes on
  // with it once Pillow is in. One install at a time: asked again, its window shows.
  async need(ask, then) {
    if (this.window) {
      this.place();
      return;
    }
    if (!ask.running) {
      const yes = await messageBox(ask.title, ask.text, [
        { label: "Yes", value: true, main: true },
        { label: "No", value: false, cancel: true },
      ]);
      if (!yes) return;
    }
    this.open();
    let state = await this.request("pillow.start");
    while (!state.done) {
      if (state.line && !this.window.cancelled) this.window.line.textContent = state.line;
      await new Promise((r) => setTimeout(r, POLL_MS));
      state = await this.request("pillow.follow");
    }
    this.window.el.remove();
    this.window = null;
    if (state.ok) then();
    else if (state.failed) await tellBox(state.failed.title, state.failed.text);
  }

  // A hiccup of the connection is asked over again; with the engine gone, so is the install.
  async request(op) {
    const r = await this.link.request(op).catch(() => null);
    if (r && r.ok) return r.value || {};
    return { done: !!r || this.link.stopped, cancelled: true };
  }

  open() {
    const box = el("div", "hx-dialog hx-install");
    box.setAttribute("role", "dialog");
    const title = el("div", "hx-dialog-title", "Installing Pillow");
    const bar = el("div", "hx-install-bar");
    bar.appendChild(el("div", "hx-install-moving"));
    const line = el("div", "hx-install-line hx-muted hx-small-text", "Starting...");
    const buttons = el("div", "hx-dialog-buttons");
    const cancel = el("button", "hx-button", "Cancel");
    cancel.type = "button";
    cancel.addEventListener("click", () => {
      this.window.cancelled = true;
      line.textContent = "Cancelling...";
      this.request("pillow.cancel");
    });
    buttons.appendChild(cancel);
    box.append(title, el("div", "hx-install-text", "Installing Pillow with pip..."),
      el("div", "hx-dialog-text", "You can keep working while this runs."), bar, line, buttons);
    title.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      const r = box.getBoundingClientRect();
      const dx = r.left - e.clientX, dy = r.top - e.clientY;
      follow(e, (ev) => this.place(ev.clientX + dx, ev.clientY + dy), () => {});
    });
    document.body.appendChild(box);
    this.window = { el: box, line, cancelled: false };
    this.place();
  }

  // Put the window at (left, top), kept on the screen; in the middle unless given.
  place(left = null, top = null) {
    const box = this.window.el;
    const w = window.innerWidth - box.offsetWidth, h = window.innerHeight - box.offsetHeight;
    box.style.left = `${Math.round(Math.max(0, Math.min(w, left === null ? w / 2 : left)))}px`;
    box.style.top = `${Math.round(Math.max(0, Math.min(h, top === null ? h / 2 : top)))}px`;
  }
}
