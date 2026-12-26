// File > Host Game... (16.07–16.08): Same house, Internet, Copy link, players list, Stop Hosting.
import { ToolWindow } from "../../windows.js";
import { messageBox, tellBox } from "../../dialogs.js";

let hostWin = null;
let lastState = null;
let ctxRef = null;
let cssLoaded = false;

function ensureCss() {
  if (cssLoaded) return;
  cssLoaded = true;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = "./addon/hexplore_online/host.css";
  document.head.appendChild(link);
}

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

function copyText(text, btn, noteFn) {
  if (!text) return;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => {
      if (noteFn) noteFn("Link copied.");
    }).catch(() => fallbackCopy(text, noteFn));
  } else {
    fallbackCopy(text, noteFn);
  }
}

function fallbackCopy(text, noteFn) {
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.cssText = "position:fixed;opacity:0;";
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand("copy"); } catch (_) {}
  ta.remove();
  if (noteFn) noteFn("Link copied.");
}

export async function openHostWindow() {
  if (!ctxRef) return null;
  ensureCss();
  if (!lastState || !lastState.hosting) {
    const r = await ctxRef.ask("online.host.start", { sameHouse: true, internet: false });
    if (r && r.ok && r.value) lastState = r.value;
  }
  const win = ctxRef.windows.open("host", () => buildWindow());
  if (win && win.sync) win.sync(lastState);
  return win;
}

function buildWindow() {
  const { windows, frame, ask, note } = ctxRef;
  const win = new ToolWindow(windows, {
    key: "host", title: "Host Game", width: 460, cls: "hx-host-window",
  });
  win.onClose = () => { hostWin = null; };
  hostWin = win;

  const content = win.content;

  // Same house row.
  const sameRow = el("div", "hx-host-row");
  const sameBox = frame.checkbox("Same house", () => {
    const next = !(lastState && lastState.sameHouse);
    ask("online.host.set", { sameHouse: next }).then((r) => {
      if (r && r.ok && r.value) syncState(r.value);
    });
  });
  sameBox.el.dataset.hostToggle = "sameHouse";
  const sameLinkRow = el("div", "hx-host-link-row");
  const sameUrl = el("input", "hx-entry hx-host-url");
  sameUrl.readOnly = true;
  sameUrl.dataset.hostUrl = "sameHouse";
  const sameCopy = el("button", "hx-button hx-small hx-host-copy", "Copy");
  sameCopy.type = "button";
  sameCopy.dataset.hostCopy = "sameHouse";
  sameCopy.addEventListener("click", () => copyText(sameUrl.value, sameCopy, note));
  sameLinkRow.append(sameUrl, sameCopy);
  const sameNote = el("div", "hx-host-note");
  sameRow.append(sameBox.el, sameLinkRow, sameNote);

  // Internet row.
  const netRow = el("div", "hx-host-row");
  const netBox = frame.checkbox("Internet", async () => {
    const next = !(lastState && lastState.internet);
    if (next) {
      const infoRes = await ask("online.cloudflared.info", {});
      const info = infoRes && infoRes.ok ? infoRes.value : null;
      if (info && !info.installed) {
        const ok = await messageBox(
          "Download Cloudflare tunnel",
          `Hosting over the internet uses Cloudflare's free tunnel program (cloudflared ${info.version}, ${info.sizeText}).\n\nDownload it from Cloudflare's GitHub releases now?`,
          [{ label: "OK", value: true, main: true }, { label: "Cancel", value: false, cancel: true }],
          { plain: true },
        );
        if (!ok) return;
        const inst = await ask("online.cloudflared.install", {});
        const iv = inst && inst.ok ? inst.value : null;
        if (!iv || !iv.ok) {
          await tellBox(
            "Download failed",
            (iv && iv.error) || (inst && inst.error) || "Could not download Cloudflare tunnel.",
          );
          return;
        }
      }
    }
    const r = await ask("online.host.set", { internet: next });
    if (r && r.ok && r.value) syncState(r.value);
  });
  netBox.el.dataset.hostToggle = "internet";
  const netLinkRow = el("div", "hx-host-link-row");
  const netUrl = el("input", "hx-entry hx-host-url");
  netUrl.readOnly = true;
  netUrl.dataset.hostUrl = "internet";
  const netCopy = el("button", "hx-button hx-small hx-host-copy", "Copy");
  netCopy.type = "button";
  netCopy.dataset.hostCopy = "internet";
  netCopy.addEventListener("click", () => copyText(netUrl.value, netCopy, note));
  netLinkRow.append(netUrl, netCopy);
  const netNote = el("div", "hx-host-note");
  netRow.append(netBox.el, netLinkRow, netNote);

  // Players list (populated in 16.09).
  const playersHead = el("div", "hx-host-players-head", "Players");
  const playersBox = el("div", "hx-host-players");
  const playersEmpty = el("div", "hx-host-empty", "No players joined yet.");
  playersBox.appendChild(playersEmpty);

  content.append(sameRow, netRow, playersHead, playersBox);

  const stopBtn = win.addButton("Stop Hosting", () => {
    if (lastState && lastState.hosting) {
      ask("online.host.stop", {}).then((r) => { if (r && r.ok && r.value) syncState(r.value); });
    } else {
      ask("online.host.start", { sameHouse: true, internet: false }).then((r) => {
        if (r && r.ok && r.value) syncState(r.value);
      });
    }
  });
  stopBtn.classList.add("hx-host-stop");
  win.addButton("Close", () => win.close(), { main: true });

  win.sync = (st) => {
    if (!st) return;
    lastState = st;
    sameBox.set(!!st.sameHouse);
    sameUrl.value = st.sameHouseUrl || "";
    sameCopy.disabled = !st.sameHouseUrl;
    sameNote.textContent = "";
    sameNote.classList.toggle("hx-hidden", !sameNote.textContent);

    netBox.set(!!st.internet);
    netUrl.value = st.internetUrl || "";
    netCopy.disabled = !st.internetUrl;
    netNote.textContent = st.tunnelError || (st.internet && !st.internetUrl ? "Starting tunnel..." : "");
    netNote.classList.toggle("hx-hidden", !netNote.textContent);

    const pending = Array.isArray(st.pending) ? st.pending : [];
    const players = Array.isArray(st.players) ? st.players : [];
    playersBox.replaceChildren();
    if (!pending.length && !players.length) {
      playersBox.appendChild(playersEmpty);
    } else {
      for (const p of pending) {
        const row = el("div", "hx-host-pending-row");
        row.dataset.pendingId = p.id;
        row.appendChild(el("span", "hx-host-pname", `${p.name} wants to join`));
        const allowBtn = el("button", "hx-button hx-small hx-main hx-host-allow", "Allow");
        allowBtn.type = "button";
        allowBtn.addEventListener("click", () => {
          ask("online.host.allow", { id: p.id }).then((r) => {
            if (r && r.ok && r.value) syncState(r.value.state || r.value);
          });
        });
        const denyBtn = el("button", "hx-button hx-small hx-host-deny", "Deny");
        denyBtn.type = "button";
        denyBtn.addEventListener("click", () => {
          ask("online.host.deny", { id: p.id }).then((r) => {
            if (r && r.ok && r.value) syncState(r.value.state || r.value);
          });
        });
        row.append(allowBtn, denyBtn);
        playersBox.appendChild(row);
      }
      for (const pl of players) {
        const row = el("div", "hx-host-player-row");
        row.dataset.playerName = pl.name;
        row.appendChild(el("span", "hx-host-pname", pl.name));
        row.appendChild(el("span", "hx-host-pstatus", pl.connected ? "Connected" : "Disconnected"));
        const remBtn = el("button", "hx-button hx-small hx-host-remove", "Remove");
        remBtn.type = "button";
        remBtn.addEventListener("click", () => {
          ask("online.host.remove", { name: pl.name }).then((r) => {
            if (r && r.ok && r.value) syncState(r.value.state || r.value);
          });
        });
        row.appendChild(remBtn);
        playersBox.appendChild(row);
      }
    }

    stopBtn.textContent = st.hosting ? "Stop Hosting" : "Start Hosting";
    win.layout();
  };

  ask("online.host.state", {}).then((r) => {
    if (r && r.ok && r.value) syncState(r.value);
  });
  return win;
}

function syncState(st) {
  if (!st) return;
  if (lastState && typeof lastState.seq === "number" && typeof st.seq === "number"
      && st.seq < lastState.seq) return;
  lastState = st;
  if (hostWin && hostWin.sync) hostWin.sync(st);
}

export function onMenu(entry) {
  if (entry && entry.label === "Host Game...") openHostWindow();
}

export function setup(ctx) {
  ctxRef = ctx;
  const onMsg = (m) => {
    if (m.onlineHost) syncState(m.onlineHost);
    if (m.onlineNotice) ctx.note(m.onlineNotice);
  };
  ctx.on("snapshot", onMsg);
  ctx.on("change", onMsg);
}
