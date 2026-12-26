// File > Host Game... (16.07–16.12): hosting links, join/character approvals, chat, pings & look here.
import { ToolWindow } from "../../windows.js";
import { messageBox, tellBox, takeTyping } from "../../dialogs.js";

const CHAT_MAX = 500;
const PING_MS = 1400;

let hostWin = null;
let lastState = null;
let ctxRef = null;
let draggingCharId = null;
let chatHistory = [];
let seenChatIds = new Set();
let pingArmed = false;
let activePings = [];
let pingFrame = 0;

function drawLookCanvas(canvas, icons, ref, c, pxSize) {
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = `${pxSize}px`;
  canvas.style.height = `${pxSize}px`;
  const w = Math.round(pxSize * dpr);
  if (canvas.width !== w || canvas.height !== w) {
    canvas.width = w;
    canvas.height = w;
  }
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, pxSize, pxSize);
  const cx = pxSize / 2, cy = pxSize / 2, rad = pxSize * 0.42;
  const styles = getComputedStyle(document.documentElement);
  g.beginPath();
  g.arc(cx, cy, rad, 0, 2 * Math.PI);
  g.fillStyle = styles.getPropertyValue("--hx-panels").trim() || "#25222e";
  g.fill();
  g.lineWidth = Math.max(1.5, rad * 0.14);
  g.strokeStyle = styles.getPropertyValue("--hx-accent").trim() || "#b59cff";
  g.stroke();

  const d = icons && icons.table ? icons.table.get(ref) : null;
  if (d) {
    g.save();
    g.beginPath();
    g.arc(cx, cy, rad * 0.88, 0, 2 * Math.PI);
    g.clip();
    const fakeMap = {
      wt: { dpr, rect: [0, 0] },
      worldTransform(ctx) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); },
    };
    const savedMap = icons.map;
    icons.map = fakeMap;
    try {
      icons.drawIcon(g, d, ref, cx, cy, rad * 1.85, c || null, 1, 1);
    } finally {
      icons.map = savedMap;
    }
    g.restore();
  }
}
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
    if (r && r.ok && r.value) {
      if (r.value.cancelled) return null;
      lastState = r.value;
    }
  }
  const win = ctxRef.windows.open("host", () => buildWindow());
  if (win && win.sync) win.sync(lastState);
  return win;
}

function buildWindow() {
  const { windows, frame, ask, note } = ctxRef;
  const win = new ToolWindow(windows, {
    key: "host", title: "Host Game", width: 480, cls: "hx-host-window",
  });
  win.onClose = () => {
    pingArmed = false;
    hostWin = null;
  };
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

  // Actions row: Look here & Ping hex.
  const toolsRow = el("div", "hx-host-tools");
  const lookHereBtn = el("button", "hx-button hx-small", "Look here");
  lookHereBtn.type = "button";
  lookHereBtn.dataset.action = "look-here";
  lookHereBtn.addEventListener("click", () => {
    const map = ctxRef.map;
    const center = map.cssW > 0 && map.cssH > 0
      ? [(map.cssW / 2 - map.ox) / map.size, (map.cssH / 2 - map.oy) / map.size]
      : null;
    ask("online.host.look_here", {
      sheet: map.sheet,
      pan: [map.ox, map.oy],
      zoom: map.size,
      center,
    }).then((r) => {
      if (r && r.ok) note("Brought players to your view.");
    });
  });
  const pingBtn = el("button", "hx-button hx-small", "Ping hex");
  pingBtn.type = "button";
  pingBtn.dataset.action = "dm-ping";
  pingBtn.addEventListener("click", () => {
    pingArmed = !pingArmed;
    pingBtn.classList.toggle("hx-active", pingArmed);
    if (pingArmed) note("Click a hex on the map to ping it.");
  });
  toolsRow.append(lookHereBtn, pingBtn);

  // Shared chat & DM whispers (plain text only, 500 chars max).
  const chatHead = el("div", "hx-host-players-head", "Chat");
  const chatLog = el("div", "hx-host-chat-log");
  const chatCompose = el("div", "hx-host-chat-compose");
  const whisperRow = el("div", "hx-host-chat-wrow");
  whisperRow.appendChild(el("span", "hx-host-chat-wlbl", "Whisper to"));
  const whisperSel = el("select", "hx-select hx-host-chat-to");
  whisperRow.appendChild(whisperSel);
  const inputRow = el("div", "hx-host-chat-irow");
  const chatInput = el("input", "hx-entry hx-host-chat-input");
  chatInput.type = "text";
  chatInput.maxLength = CHAT_MAX;
  chatInput.placeholder = "Say something...";
  const sendBtn = el("button", "hx-button hx-small hx-host-chat-send", "Send");
  sendBtn.type = "button";
  const sendChat = () => {
    const text = chatInput.value.trim();
    if (!text) return;
    const to = whisperSel.value || null;
    ask("online.chat.send", { text, to }).then((r) => {
      if (r && r.ok) chatInput.value = "";
    });
  };
  sendBtn.addEventListener("click", sendChat);
  chatInput.addEventListener("keydown", (ev) => {
    if (ev.key === "Enter") {
      ev.preventDefault();
      sendChat();
    }
  });
  takeTyping(chatInput);
  inputRow.append(chatInput, sendBtn);
  chatCompose.append(whisperRow, inputRow);

  content.append(sameRow, netRow, playersHead, playersBox, toolsRow, chatHead, chatLog, chatCompose);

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
    const chars = Array.isArray(st.characters) ? st.characters : [];
    playersBox.replaceChildren();
    if (!pending.length && !chars.length && !players.length) {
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
      for (const ch of chars) {
        const row = el("div", "hx-host-char-row");
        row.dataset.charId = ch.id;
        row.draggable = true;
        row.addEventListener("dragstart", (ev) => {
          draggingCharId = ch.id;
          if (ev.dataTransfer) {
            ev.dataTransfer.setData("text/x-hexplore-char", ch.id);
            ev.dataTransfer.effectAllowed = "copyMove";
          }
        });
        row.addEventListener("dragend", () => { draggingCharId = null; });
        if (ch.picName) {
          const img = document.createElement("img");
          img.className = "hx-host-char-img";
          img.alt = ch.name;
          img.src = `pic/${encodeURIComponent(ch.picName)}`;
          row.appendChild(img);
        } else {
          const c = document.createElement("canvas");
          c.className = "hx-host-char-img";
          drawLookCanvas(c, ctxRef && ctxRef.icons, ch.ref, null, 28);
          row.appendChild(c);
        }
        row.appendChild(el("span", "hx-host-pname", `${ch.player} made a character: ${ch.name}`));
        const appBtn = el("button", "hx-button hx-small hx-main hx-host-char-approve", "Approve");
        appBtn.type = "button";
        appBtn.addEventListener("click", () => {
          ask("online.char.approve", { id: ch.id }).then((r) => {
            if (r && r.ok && r.value) {
              if (r.value.error) note(r.value.error);
              if (r.value.state) syncState(r.value.state);
            }
          });
        });
        const denBtn = el("button", "hx-button hx-small hx-host-char-deny", "Deny");
        denBtn.type = "button";
        denBtn.addEventListener("click", () => {
          ask("online.char.deny", { id: ch.id }).then((r) => {
            if (r && r.ok && r.value) syncState(r.value.state || r.value);
          });
        });
        row.append(appBtn, denBtn);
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
    lookHereBtn.disabled = !st.hosting;
    pingBtn.disabled = !st.hosting;
    pingBtn.classList.toggle("hx-active", pingArmed && !!st.hosting);

    const prevTo = whisperSel.value;
    whisperSel.replaceChildren(new Option("Everyone", ""));
    for (const pl of players) whisperSel.appendChild(new Option(pl.name, pl.name));
    if (prevTo && [...whisperSel.options].some((o) => o.value === prevTo)) {
      whisperSel.value = prevTo;
    }
    win.syncChat();
    win.layout();
  };

  win.syncChat = () => {
    chatLog.replaceChildren();
    if (!chatHistory.length) {
      chatLog.appendChild(el("div", "hx-host-empty", "No messages yet."));
      return;
    }
    for (const m of chatHistory) {
      const line = el("div", "hx-chat-line" + (m.to ? " hx-chat-whisper" : ""));
      if (m.to) {
        const tag = m.sender === "DM" ? `[Whisper to ${m.to}] ` : `[Whisper] `;
        line.appendChild(el("span", "hx-chat-tag", tag));
      }
      line.appendChild(el("span", "hx-chat-sender", `${m.sender}: `));
      line.appendChild(el("span", "hx-chat-text", m.text));
      chatLog.appendChild(line);
    }
    chatLog.scrollTop = chatLog.scrollHeight;
  };
  win.syncPingBtn = () => pingBtn.classList.toggle("hx-active", pingArmed);

  ask("online.host.state", {}).then((r) => {
    if (r && r.ok && r.value) syncState(r.value);
  });
  return win;
}

function syncState(st) {
  if (!st) return;
  if (st.icons && ctxRef && ctxRef.icons) ctxRef.icons.add(st.icons);
  if (lastState && typeof lastState.seq === "number" && typeof st.seq === "number"
      && st.seq < lastState.seq) return;
  lastState = st;
  if (hostWin && hostWin.sync) hostWin.sync(st);
}

function addPings(list) {
  if (!Array.isArray(list) || !list.length || !ctxRef || !ctxRef.map) return;
  const now = performance.now();
  for (const p of list) {
    if (!p || !Array.isArray(p.h)) continue;
    activePings.push({ q: p.h[0], r: p.h[1], who: p.who || "", t0: now });
  }
  ctxRef.map.marksChanged();
  if (!pingFrame) {
    const tick = () => {
      const t = performance.now();
      activePings = activePings.filter((p) => t - p.t0 < PING_MS);
      if (ctxRef && ctxRef.map) ctxRef.map.marksChanged();
      pingFrame = activePings.length ? requestAnimationFrame(tick) : 0;
    };
    pingFrame = requestAnimationFrame(tick);
  }
}

function drawHostPings(g) {
  const map = ctxRef && ctxRef.map;
  if (!map || !activePings.length) return;
  const now = performance.now();
  const accent = getComputedStyle(document.documentElement).getPropertyValue("--hx-accent").trim() || "#5b8cff";
  for (const p of activePings) {
    const u = Math.max(0, Math.min(1, (now - p.t0) / PING_MS));
    if (u >= 1) continue;
    const [cx, cy] = map.centerOf(p.q, p.r);
    g.save();
    for (const shift of [0, 0.25]) {
      const v = (u - shift) / (1 - shift);
      if (v <= 0 || v >= 1) continue;
      g.globalAlpha = (1 - v) * 0.9;
      g.beginPath();
      g.arc(cx, cy, map.size * (0.35 + v * 1.35), 0, 2 * Math.PI);
      g.lineWidth = Math.max(2, 4 * (1 - v));
      g.strokeStyle = accent;
      g.stroke();
    }
    if (p.who) {
      g.globalAlpha = 1 - Math.pow(u, 2);
      g.font = "600 12px sans-serif";
      g.textAlign = "center";
      g.fillStyle = accent;
      g.fillText(p.who, cx, cy - map.size * 0.7);
    }
    g.restore();
  }
}

export function onMenu(entry) {
  if (entry && entry.label === "Host Game...") openHostWindow();
}

export function setup(ctx) {
  ctxRef = ctx;
  const onSnap = (m) => {
    if (m.onlineChatSnapshot) {
      chatHistory = [];
      seenChatIds = new Set();
      for (const c of m.onlineChatSnapshot) {
        if (c && !seenChatIds.has(c.id)) {
          seenChatIds.add(c.id);
          chatHistory.push(c);
        }
      }
      if (hostWin && hostWin.syncChat) hostWin.syncChat();
    }
    if (m.onlineHost) syncState(m.onlineHost);
    if (m.onlineNotice) ctx.note(m.onlineNotice);
    if (m.onlinePings) addPings(m.onlinePings);
  };
  const onChg = (m) => {
    if (m.onlineHost) syncState(m.onlineHost);
    if (m.onlineNotice) ctx.note(m.onlineNotice);
    if (m.onlineChat && Array.isArray(m.onlineChat)) {
      let added = false;
      for (const c of m.onlineChat) {
        if (c && !seenChatIds.has(c.id)) {
          seenChatIds.add(c.id);
          chatHistory.push(c);
          added = true;
        }
      }
      if (added && hostWin && hostWin.syncChat) hostWin.syncChat();
    }
    if (m.onlinePings) addPings(m.onlinePings);
  };
  ctx.on("snapshot", onSnap);
  ctx.on("change", onChg);
  window._hxHostPings = () => activePings.length;

  if (ctx.map && ctx.map.marks) {
    ctx.map.marks.push(drawHostPings);
  }
  if (ctx.map && ctx.map.el) {
    ctx.map.el.addEventListener("pointerdown", (ev) => {
      if (!pingArmed || ev.button !== 0) return;
      ev.preventDefault();
      ev.stopPropagation();
      pingArmed = false;
      if (hostWin && hostWin.syncPingBtn) hostWin.syncPingBtn();
      const rect = ctx.map.el.getBoundingClientRect();
      const h = ctx.map.hexAt(ev.clientX - rect.left, ev.clientY - rect.top);
      if (ctx.map.has(h[0], h[1])) ctx.ask("online.ping", { h });
    }, true);
  }

  // Allow dropping a player-made character request directly onto a hex of the DM's map.
  if (ctx.map && ctx.map.el) {
    ctx.map.el.addEventListener("dragover", (ev) => {
      if (!draggingCharId && !(ev.dataTransfer && ev.dataTransfer.types.includes("text/x-hexplore-char"))) return;
      ev.preventDefault();
      if (ev.dataTransfer) ev.dataTransfer.dropEffect = "copy";
    });
    ctx.map.el.addEventListener("drop", (ev) => {
      const id = (ev.dataTransfer && ev.dataTransfer.getData("text/x-hexplore-char")) || draggingCharId;
      draggingCharId = null;
      if (!id) return;
      ev.preventDefault();
      const rect = ctx.map.el.getBoundingClientRect();
      const h = ctx.map.hexAt(ev.clientX - rect.left, ev.clientY - rect.top);
      if (!ctx.map.has(h[0], h[1])) {
        ctx.note("Drop the character on a hex of the map.");
        return;
      }
      ctx.ask("online.char.approve", { id, h }).then((r) => {
        if (r && r.ok && r.value) {
          if (r.value.error) ctx.note(r.value.error);
          if (r.value.state) syncState(r.value.state);
        }
      });
    });
  }
}
