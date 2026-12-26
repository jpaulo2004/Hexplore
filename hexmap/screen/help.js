// Help menu windows and actions (15.02): Controls, Auto-tag Rule Syntax,
// Install Pillow..., Show Warnings Again, and About.

import { ToolWindow } from "./windows.js";
import { messageBox, tellBox } from "./dialogs.js";

function openTextWindow(ctx, { key, title, op, cls, followKeys = false }) {
  return ctx.windows.open(key, () => {
    const win = new ToolWindow(ctx.windows, {
      key, title, width: 520, cls: `hx-help-window ${cls || ""}`.trim(),
      onKeys: followKeys ? () => refresh() : null,
    });
    const box = document.createElement("textarea");
    box.className = "hx-entry hx-help-box";
    box.readOnly = true;
    box.spellcheck = false;
    win.content.appendChild(box);
    win.addButton("Close", () => win.close(), { tip: "Close this window" });

    const refresh = async () => {
      const r = await ctx.ask(op);
      if (!r || !r.ok || !r.value) return;
      if (r.value.title) win.setTitle(r.value.title);
      const scroll = box.scrollTop;
      box.value = r.value.text || "";
      box.scrollTop = scroll;
      win.layout();
    };
    refresh();
    return win;
  });
}

export function openControls(ctx) {
  return openTextWindow(ctx, {
    key: "help-controls", title: "Controls", op: "help.controls",
    cls: "hx-controls-window", followKeys: true,
  });
}

export function openRuleSyntax(ctx) {
  return openTextWindow(ctx, {
    key: "help-syntax", title: "Auto-tag rule syntax", op: "help.syntax",
    cls: "hx-syntax-window",
  });
}

export async function installPillow(ctx) {
  const r = await ctx.ask("help.pillow");
  const v = r && r.ok ? r.value : null;
  if (!v) return;
  if (v.installed) {
    await tellBox(v.title, v.text);
    return;
  }
  ctx.needPillow({ running: true }, async () => {
    const after = await ctx.ask("help.pillow");
    const av = after && after.ok ? after.value : null;
    if (av && av.installed) await tellBox("Pillow installed", `Pillow ${av.version} is installed.`);
  });
}

export function showWarningsAgain(ctx) {
  return ctx.ask("help.warnings");
}

export async function showAbout(ctx) {
  const r = await ctx.ask("help.about");
  const v = r && r.ok ? r.value : null;
  if (v) await tellBox(v.title, v.text);
}

export async function installOnline(ctx) {
  const info = await ctx.ask("help.online.info");
  const v = info && info.ok ? info.value : null;
  if (!v) return;
  if (v.installed) {
    await tellBox("Online Play", "Online Play is already installed.");
    return;
  }
  const ok = await messageBox(
    "Install Online Play",
    `Download and install Online Play (${v.sizeText})?\n\nOnce installed, restart Hexplore to use it.`,
    [{ label: "OK", value: true, main: true }, { label: "Cancel", value: false, cancel: true }],
    { plain: true },
  );
  if (!ok) return;
  const r = await ctx.ask("help.online.install");
  const res = r && r.ok ? r.value : null;
  if (res && res.ok) {
    await tellBox("Online Play installed", "Online Play is installed. Restart Hexplore to use it.");
  } else {
    await tellBox(
      "Install Online Play failed",
      (res && res.error) || (r && r.error) || "Could not install Online Play.",
    );
  }
}

export async function removeOnline(ctx) {
  const ok = await messageBox(
    "Remove Online Play",
    "Remove the Online Play add-on from Hexplore?\n\nYou will need to restart Hexplore.",
    [{ label: "Yes", value: true, main: true }, { label: "Cancel", value: false, cancel: true }],
    { plain: true },
  );
  if (!ok) return;
  const r = await ctx.ask("help.online.remove");
  const res = r && r.ok ? r.value : null;
  if (res && res.ok) {
    await tellBox("Online Play removed", "Online Play was removed. Restart Hexplore to finish.");
  } else {
    await tellBox("Remove Online Play failed", (res && res.error) || "Could not remove Online Play.");
  }
}
