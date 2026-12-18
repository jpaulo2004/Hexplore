// Message boxes and questions drawn by the screen, in the theme (12.02 on): a button
// is {label, value, main, cancel, run}; Enter is the main button, Esc the cancel one.
// `check`, a box's text ("Don't ask again"), adds a tick box under the text; the
// answer is then [value, ticked]. `entry`, a text, adds a text box with it under the
// text, which takes the typing; the main button's answer is then what it holds.
// `body`, a function, adds the part it gives ({el, value()}) under the text (a window
// with choices, as the marker window, 13.06); the main button's answer is its value().
// `before`, an async function, runs when the main button is pressed: the window closes
// only when it gives true (a window that checks what was typed and says why, as the old
// screen's windows do, 14.05). A button's `tip` is its tooltip; `cls` adds a class to
// the window.

import { uiIcon, setIcon } from "./uiicons.js";

let tips = null;   // the frame's tooltips, for the buttons' (main.js gives them)

export function dialogTips(t) {
  tips = t;
}

export function messageBox(title, text, buttons, { check = null, plain = false, entry = null, body = null,
  before = null, cls = "" } = {}) {
  const shade = document.createElement("div");
  shade.className = "hx-shade";
  const box = document.createElement("div");
  box.className = "hx-dialog" + (cls ? ` ${cls}` : "");
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-modal", "true");
  const h = document.createElement("div");
  h.className = "hx-dialog-title";
  h.textContent = title;
  box.appendChild(h);
  if (text) {
    const p = document.createElement("div");
    p.className = "hx-dialog-text" + (plain ? " hx-plain" : "");
    p.textContent = text;
    box.appendChild(p);
  }
  let ticked = false;
  if (check) {
    const c = document.createElement("button");
    c.type = "button";
    c.className = "hx-check hx-dialog-check";
    c.setAttribute("role", "checkbox");
    c.setAttribute("aria-checked", "false");
    const icon = uiIcon("ttk-check");
    const label = document.createElement("span");
    label.textContent = check;
    c.append(icon, label);
    c.addEventListener("click", () => {
      ticked = !ticked;
      c.setAttribute("aria-checked", ticked ? "true" : "false");
      setIcon(icon, ticked ? "ttk-check-on" : "ttk-check");
    });
    box.appendChild(c);
  }
  let input = null;
  if (entry !== null) {
    input = document.createElement("input");
    input.type = "text";
    input.className = "hx-entry hx-dialog-entry";
    input.value = entry;
    input.spellcheck = false;
    box.appendChild(input);
  }
  const part = body ? body(box) : null;
  if (part) box.appendChild(part.el);
  const row = document.createElement("div");
  row.className = "hx-dialog-buttons";
  let main = null;
  let checking = false;
  return new Promise((resolve) => {
    const finish = async (b) => {
      if (checking) return;
      if (b && b.main && before) {
        checking = true;
        let ok = false;
        try { ok = await before(); } finally { checking = false; }
        if (!ok) return;
      }
      shade.remove();
      let value = b ? b.value : null;
      if (b && b.main && input) value = input.value;
      if (b && b.main && part) value = part.value();
      resolve(check ? [value, ticked] : value);
      if (b && b.run) b.run();
    };
    for (const b of buttons) {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "hx-button" + (b.main ? " hx-main" : "");
      el.textContent = b.label;
      el.addEventListener("click", () => finish(b));
      if (b.tip && tips) tips.add(el, b.tip);
      row.appendChild(el);
      if (b.main) main = el;
    }
    box.appendChild(row);
    shade.appendChild(box);
    document.body.appendChild(shade);
    box.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        const cancel = buttons.find((b) => b.cancel);
        if (cancel) finish(cancel);
      } else if (e.key === "Enter" || e.key === " ") {
        // The keys' own work is kept from the browser (guard.js): a focused button or
        // tick box is pressed here; otherwise Enter is the main button.
        const a = document.activeElement;
        if (a && a.closest && a.closest(".hx-dialog-buttons, .hx-dialog-check, .hx-dialog-control")) a.click();
        else if (e.key === "Enter" && main) finish(buttons.find((b) => b.main));
      }
    });
    if (input) takeTyping(input);
    else (main || row.firstChild).focus();
  });
}

// The one helper for every text box that appears (widgets.take_typing, 9.08): the
// keyboard goes to it with its text selected, so what you type replaces it at once,
// without clicking it. Done once it shows.
export function takeTyping(box) {
  requestAnimationFrame(() => {
    if (!box.isConnected) return;
    box.focus({ preventScroll: true });
    if (typeof box.select === "function") box.select();
  });
}

// The old screen's questions and warnings, word for word.

// "Save changes to <name>?" (legacy_ui/dialogs.SaveChangesDialog): "save", "discard" or null.
export function askSaveChanges(name) {
  return messageBox(`Save changes to ${name}?`, "Your changes will be lost if you don't save them.", [
    { label: "Save", value: "save", main: true },
    { label: "Don't Save", value: "discard" },
    { label: "Cancel", value: null, cancel: true },
  ]);
}

// A question before something big, with "Don't ask again" (legacy_ui/dialogs.ConfirmDialog):
// null for Cancel, else {skip: ticked}.
export async function confirmBox(title, text, yes) {
  const [value, ticked] = await messageBox(title, text, [
    { label: yes, value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], { check: "Don't ask again", plain: true });
  return value ? { skip: ticked } : null;
}

// A question with a text box (legacy_ui/dialogs.StringDialog): its text, or null for Cancel.
export function askText(title, prompt, initial = "") {
  return messageBox(title, prompt, [
    { label: "OK", value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], { plain: true, entry: initial });
}

// A message with OK (messagebox.showerror / showwarning).
export function tellBox(title, text) {
  return messageBox(title, text, [{ label: "OK", value: true, main: true, cancel: true }]);
}

// A Yes / No question (messagebox.askyesno).
export function askYesNo(title, text) {
  return messageBox(title, text, [
    { label: "Yes", value: true, main: true },
    { label: "No", value: false, cancel: true },
  ], { plain: true });
}
