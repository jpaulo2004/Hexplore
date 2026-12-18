// Edit > Shortcuts... (15.03), as the old screen's (legacy_ui/shortcuts_window.py):
// Orthodox / Southpaw layout, collapsible grouped command list (Command, Shortcut, Also),
// Set..., Add..., Clear, Reset, Reset all to defaults, and the key capture / conflict dialogs.

import { ToolWindow } from "./windows.js";
import { Description } from "./panels.js";
import { messageBox } from "./dialogs.js";
import { specOf } from "./keys.js";
import { uiIcon, setIcon } from "./uiicons.js";

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

// KeyCapture: modal window waiting for one key press (specOf from keys.js); Esc cancels.
export function captureKey(title, prompt) {
  return new Promise((resolve) => {
    const shade = el("div", "hx-shade");
    const box = el("div", "hx-dialog hx-key-capture");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-modal", "true");
    box.tabIndex = -1;
    const h = el("div", "hx-dialog-title", title);
    const p = el("div", "hx-dialog-text hx-plain hx-key-prompt", prompt);
    const hint = el("div", "hx-dialog-text hx-small-text",
      "Press the new key or key combination. Esc cancels.");
    const row = el("div", "hx-dialog-buttons");
    const cancel = el("button", "hx-button", "Cancel");
    cancel.type = "button";
    cancel.tabIndex = -1;
    row.appendChild(cancel);
    box.append(h, p, hint, row);
    shade.appendChild(box);
    document.body.appendChild(shade);

    const finish = (spec) => {
      window.removeEventListener("keydown", onKey, true);
      shade.remove();
      resolve(spec);
    };
    const onKey = (e) => {
      e.preventDefault();
      e.stopPropagation();
      if (e.key === "Escape" && !e.ctrlKey && !e.altKey && !e.shiftKey && !e.metaKey) {
        finish(null);
        return;
      }
      const spec = specOf(e);
      if (spec) finish(spec);
    };
    cancel.addEventListener("click", () => finish(null));
    window.addEventListener("keydown", onKey, true);
    requestAnimationFrame(() => { if (box.isConnected) box.focus({ preventScroll: true }); });
  });
}

async function askConflict(c) {
  const buttons = [];
  if (c.canSwap) buttons.push({ label: "Swap", value: "swap", main: true });
  buttons.push({ label: "Move", value: "move", main: !c.canSwap });
  buttons.push({ label: "Cancel", value: null, cancel: true });
  return messageBox(c.title, `${c.text}\n\n${c.detail}`, buttons, { cls: "hx-shortcut-conflict" });
}

export function openShortcuts(ctx) {
  return ctx.windows.open("shortcuts", () => {
    const win = new ToolWindow(ctx.windows, {
      key: "shortcuts", title: "Shortcuts", width: 620, cls: "hx-shortcuts-window",
      allowModes: ["paint", "annotate"],
      onKeys: () => refresh(),
    });
    const frame = ctx.frame;
    let state = null;
    let selected = null;
    const collapsed = new Set();

    // Layout: Orthodox / Southpaw
    const top = el("div", "hx-sc-win-top");
    top.appendChild(el("span", "hx-sc-win-label", "Layout:"));
    const layoutRadios = {};
    for (const [id, name] of [["orthodox", "Orthodox"], ["southpaw", "Southpaw"]]) {
      const r = frame.radio(name, () => setLayout(id));
      r.el.dataset.layout = id;
      top.appendChild(r.el);
      layoutRadios[id] = r;
    }

    const desc = new Description(frame, "shortcuts.help");
    desc.set(["Select a command, then Set a new key or Add another one.",
      "Set replaces the first key. A tool's own commands work only while that tool is active, "
      + "and come first then."]);

    // Grouped command list
    const treeWrap = el("div", "hx-sc-tree-wrap");
    treeWrap.dataset.words = "list";
    const head = el("div", "hx-sc-tree-head");
    head.append(el("span", "hx-sc-col-cmd", "Command"),
      el("span", "hx-sc-col-key", "Shortcut"),
      el("span", "hx-sc-col-also", "Also"));
    const list = el("div", "hx-sc-tree-body");
    treeWrap.append(head, list);

    // Action buttons
    const actions = el("div", "hx-sc-actions");
    const mkBtn = (label, tip, fn) => {
      const b = el("button", "hx-button", label);
      b.type = "button";
      b.addEventListener("click", fn);
      frame.tips.add(b, tip);
      actions.appendChild(b);
      return b;
    };
    const bSet = mkBtn("Set...", "Press a new key for it", () => assign(true));
    const bAdd = mkBtn("Add...", "Add one", () => assign(false));
    const bClear = mkBtn("Clear", "Empty it", () => clearKey());
    const bReset = mkBtn("Reset", "Put back its default", () => resetKey());

    const msgEl = el("div", "hx-muted hx-sc-message");
    const reservedEl = el("div", "hx-muted hx-sc-reserved");
    reservedEl.hidden = true;

    win.content.append(top, desc.el, treeWrap, actions, msgEl, reservedEl);
    win.addButton("Reset all to defaults", () => resetAll(),
      { tip: "Put every key back to its default in the layout in use", cls: "hx-sc-reset-all" });
    win.addButton("Close", () => win.close(), { tip: "Close this window" });

    const render = (s) => {
      state = s;
      for (const info of s.layouts) {
        const r = layoutRadios[info.id];
        if (!r) continue;
        r.set(info.id === s.layout);
        frame.tips.add(r.el, info.tip);
      }
      if (!selected && s.groups.length && s.groups[0].commands.length) {
        selected = s.groups[0].commands[0].id;
      }
      const rows = [];
      for (const g of s.groups) {
        const isClosed = collapsed.has(g.name);
        const grow = el("div", "hx-sc-row hx-sc-group");
        grow.dataset.group = g.name;
        const chev = uiIcon(isClosed ? "chevron-right" : "chevron-down");
        const cell = el("span", "hx-sc-col-cmd hx-sc-group-cell");
        cell.append(chev, el("span", "", g.name));
        grow.append(cell, el("span", "hx-sc-col-key"), el("span", "hx-sc-col-also"));
        grow.addEventListener("click", () => {
          if (collapsed.has(g.name)) collapsed.delete(g.name);
          else collapsed.add(g.name);
          setIcon(chev, collapsed.has(g.name) ? "chevron-right" : "chevron-down");
          render(state);
        });
        rows.push(grow);
        if (isClosed) continue;
        for (const c of g.commands) {
          const crow = el("div", "hx-sc-row hx-sc-cmd" + (c.id === selected ? " hx-picked" : ""));
          crow.dataset.cid = c.id;
          crow.append(el("span", "hx-sc-col-cmd", c.label),
            el("span", "hx-sc-col-key", c.shortcut),
            el("span", "hx-sc-col-also", c.also));
          crow.addEventListener("click", () => {
            selected = c.id;
            render(state);
          });
          crow.addEventListener("dblclick", () => {
            selected = c.id;
            render(state);
            assign(true);
          });
          rows.push(crow);
        }
      }
      const scroll = list.scrollTop;
      list.replaceChildren(...rows);
      list.scrollTop = scroll;
      if (s.reserved) {
        reservedEl.textContent = s.reserved;
        reservedEl.hidden = false;
      } else {
        reservedEl.hidden = true;
      }
      updateButtons();
      win.layout();
    };

    const currentCmd = () => {
      if (!state || !selected) return null;
      for (const g of state.groups) {
        for (const c of g.commands) if (c.id === selected) return c;
      }
      return null;
    };

    const updateButtons = () => {
      const cmd = currentCmd();
      bSet.disabled = !cmd;
      bAdd.disabled = !cmd;
      bReset.disabled = !cmd;
      bClear.disabled = !(cmd && cmd.hasKeys);
    };

    const refresh = async () => {
      const r = await ctx.ask("shortcuts.state");
      if (r && r.ok && r.value) render(r.value);
    };

    const takeResult = (r) => {
      if (!r || !r.ok || !r.value) return;
      if (r.value.message !== undefined) msgEl.textContent = r.value.message;
      if (r.value.state) render(r.value.state);
    };

    const setLayout = async (layout) => {
      if (state && state.layout === layout) return;
      takeResult(await ctx.ask("shortcuts.layout", { layout }));
    };

    const assign = async (replace) => {
      const cmd = currentCmd();
      if (!cmd) return;
      const spec = await captureKey(replace ? "Set shortcut" : "Add shortcut", cmd.label);
      if (!spec) return;
      const chk = await ctx.ask("shortcuts.check", { cid: cmd.id, spec, replace });
      if (!chk || !chk.ok || !chk.value) return;
      const v = chk.value;
      if (v.reserved) {
        const ok = await messageBox(v.reserved.title, v.reserved.text, [
          { label: "Yes", value: true, main: true },
          { label: "No", value: false, cancel: true },
        ]);
        if (!ok) return;
      }
      let swap = false;
      if (v.conflict) {
        const choice = await askConflict(v.conflict);
        if (!choice) return;
        swap = choice === "swap";
      }
      takeResult(await ctx.ask("shortcuts.assign", { cid: cmd.id, spec, replace, swap }));
    };

    const clearKey = async () => {
      const cmd = currentCmd();
      if (cmd) takeResult(await ctx.ask("shortcuts.clear", { cid: cmd.id }));
    };

    const resetKey = async () => {
      const cmd = currentCmd();
      if (cmd) takeResult(await ctx.ask("shortcuts.reset", { cid: cmd.id }));
    };

    const resetAll = async () => {
      if (state && state.isDefault) {
        takeResult(await ctx.ask("shortcuts.reset_all"));
        return;
      }
      const yes = await messageBox("Reset all shortcuts", "Put every shortcut back to its default?", [
        { label: "Yes", value: true, main: true },
        { label: "No", value: false, cancel: true },
      ]);
      if (yes) takeResult(await ctx.ask("shortcuts.reset_all"));
    };

    refresh();
    return win;
  });
}
