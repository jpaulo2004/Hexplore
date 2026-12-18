// Every key reaches Hexplore (12.02): the browser's own uses of keys are turned off in
// the window. Help (F1), find (F3, Ctrl+F), reload (F5, Ctrl+R), full screen (F11),
// developer tools (F12, Ctrl+Shift+I/J/C), the address bar (Alt+D, Ctrl+E, Ctrl+L),
// saving the page (Ctrl+S), printing, moving focus with Tab, scrolling with Space or the
// arrows, and zooming the page (Ctrl with the wheel, Ctrl+plus/minus/0) all do nothing in
// the browser; Hexplore gets the key instead (keys.js decides what it does).
//
// In a text box the typing goes in, with the keys a text box uses (Ctrl+A/C/V/X/Z/Y,
// the arrows, Home, End, Backspace, Delete); the browser still gets none of its own.

const TEXT_KEYS = new Set(["a", "c", "v", "x", "z", "y", "arrowleft", "arrowright", "arrowup",
  "arrowdown", "home", "end", "backspace", "delete"]);

export function isTyping(target) {
  if (!target || !target.tagName) return false;
  if (target.isContentEditable) return true;
  if (target.tagName === "TEXTAREA") return true;
  if (target.tagName === "INPUT") {
    const t = (target.type || "text").toLowerCase();
    return !["button", "checkbox", "radio", "range", "color", "submit", "reset"].includes(t);
  }
  return false;
}

// Whether a key pressed in a text box belongs to the text box.
function textBoxKey(e) {
  if (/^F\d+$/.test(e.key)) return false;
  if (e.ctrlKey || e.metaKey) return TEXT_KEYS.has(e.key.toLowerCase()) && !e.altKey;
  if (e.altKey) return false;
  return true;
}

export class Guard {
  constructor(onKey) {
    // (event, typing) -> called for every key Hexplore gets; `typing` is true in a text
    // box, "box" for a key the text box keeps.
    this.onKey = onKey;
    this.seen = [];       // the last keys seen, for the tests (12.03)
  }

  // A pop-out's separate window (14.11) is guarded the same way: start(win).
  start(win = window) {
    const opts = { capture: true };
    win.addEventListener("keydown", (e) => this.key(e), opts);
    win.addEventListener("keyup", (e) => this.keyUp(e), opts);
    win.addEventListener("keypress", (e) => {
      if (!isTyping(e.target)) e.preventDefault();
    }, opts);
    // Zooming the page: Ctrl+wheel and pinching (which arrives as Ctrl+wheel).
    win.addEventListener("wheel", (e) => {
      if (e.ctrlKey) e.preventDefault();
    }, { capture: true, passive: false });
    for (const t of ["gesturestart", "gesturechange"]) {
      win.addEventListener(t, (e) => e.preventDefault(), opts);
    }
    // The browser's right-click menu, dropping a file onto the page (which would open
    // it in the window), and the mouse's back and forward buttons.
    win.addEventListener("contextmenu", (e) => e.preventDefault(), opts);
    win.addEventListener("dragover", (e) => e.preventDefault(), opts);
    win.addEventListener("drop", (e) => e.preventDefault(), opts);
    win.addEventListener("mouseup", (e) => {
      if (e.button === 3 || e.button === 4) e.preventDefault();
    }, opts);
    win.addEventListener("auxclick", (e) => {
      if (e.button !== 0) e.preventDefault();
    }, opts);
    // Text dragged out of the page or selected by accident.
    win.document.addEventListener("selectstart", (e) => {
      if (!isTyping(e.target)) e.preventDefault();
    }, opts);
  }

  key(e) {
    const typing = isTyping(e.target);
    const inDialog = !!(e.target && e.target.closest && e.target.closest("[role=dialog]"));
    if (typing && textBoxKey(e)) {   // the text box's own key: nothing else gets it
      this.note(e, true);
      this.onKey(e, "box");
      return;
    }
    if (e.key === "Tab" && inDialog && !e.target.closest(".hx-key-capture")) {   // Tab moves through a dialog's buttons
      this.note(e, typing);
      return;
    }
    e.preventDefault();
    this.note(e, typing);
    this.onKey(e, typing);
  }

  keyUp(e) {
    if (!isTyping(e.target)) e.preventDefault();
  }

  note(e, typing) {
    this.seen.push({ key: e.key, code: e.code, ctrl: e.ctrlKey, alt: e.altKey,
      shift: e.shiftKey, meta: e.metaKey, typing, prevented: e.defaultPrevented });
    if (this.seen.length > 200) this.seen.splice(0, this.seen.length - 200);
  }
}
