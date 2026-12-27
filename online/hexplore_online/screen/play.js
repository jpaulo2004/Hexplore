// Remote player screen (16.09–16.10): join gate, player sight map, Levels/Scales switching,
// own pan/zoom, Who's here, Chat slot, and owned token dragging with slide-back on refusal.
import { Link } from "./link.js";
import { applyTheme } from "./theme.js";
import { MapView } from "./map.js";
import { IconLayer } from "./icons.js";
import { RouteLayer } from "./routes.js";
import { ImageLayer } from "./images.js";
import { TokenLayer } from "./tokens.js";
import { PlayerHover } from "./hover.js";
import { Tips } from "./tips.js";
import { iconsLoading } from "./uiicons.js";
import { messageBox, takeTyping } from "./dialogs.js";
import { hexToPixel } from "./hexmath.js";

const KEY_STORAGE = "hexplore-player-key";
const SLOP = 4;
const SLIDE_MS = 220;
const CHAR_MAX_SIDE = 256;
const CHAR_MAX_BYTES = 250 * 1024;
const CHAT_MAX = 500;
const PING_MS = 1400;

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

const link = new Link();
const initialKey = sessionStorage.getItem(KEY_STORAGE);
link.hello = initialKey ? { role: "player", playerKey: initialKey } : { role: "player" };

const app = document.getElementById("app");
const root = el("div", "hx-play-root");
const stage = el("div", "hx-play-stage");
const mapHost = el("div", "hx-play-map hx-map-host");
stage.appendChild(mapHost);

// Top-left bar: player name + Levels + Scales + Back up.
const topBar = el("div", "hx-play-top");
const sheetBar = el("div", "hx-play-bar hx-hidden");
topBar.appendChild(sheetBar);
stage.appendChild(topBar);

// Toast notice for player notes and refused token moves.
const toastEl = el("div", "hx-play-toast hx-hidden");
stage.appendChild(toastEl);

// Right side panel: Who's here + Chat.
const side = el("aside", "hx-play-side");
const hereSec = el("div", "hx-play-sec");
hereSec.appendChild(el("div", "hx-play-sec-head", "Who's here"));
const hereList = el("div", "hx-play-here-list");
hereSec.appendChild(hereList);

const chatSec = el("div", "hx-play-sec hx-play-sec-chat");
chatSec.appendChild(el("div", "hx-play-sec-head", "Chat"));
const chatLog = el("div", "hx-play-chat-log");
const chatEmpty = el("div", "hx-play-chat-empty", "No messages yet.");
chatLog.appendChild(chatEmpty);
const chatCompose = el("div", "hx-play-chat-compose");
const chatWRow = el("div", "hx-play-chat-wrow");
chatWRow.appendChild(el("span", "hx-play-chat-wlbl", "Whisper to"));
const chatToSel = el("select", "hx-select hx-play-chat-to");
chatToSel.appendChild(new Option("Everyone", ""));
chatWRow.appendChild(chatToSel);
const chatIRow = el("div", "hx-play-chat-irow");
const chatIn = el("input", "hx-entry hx-play-chat-input");
chatIn.type = "text";
chatIn.maxLength = CHAT_MAX;
chatIn.placeholder = "Message...";
const chatSendBtn = el("button", "hx-button hx-small hx-main hx-play-chat-send", "Send");
chatSendBtn.type = "button";
chatIRow.append(chatIn, chatSendBtn);
chatCompose.append(chatWRow, chatIRow);
chatSec.append(chatLog, chatCompose);

side.append(hereSec, chatSec);
root.append(stage, side);
app.appendChild(root);

const tips = new Tips(() => "");
const map = new MapView(mapHost, { link });
if (initialKey) map.pictures.setKey(initialKey);
mapHost.appendChild(map.el);

const icons = new IconLayer(map);
const routes = new RouteLayer(map, link);
const images = new ImageLayer(map);
const tokens = new TokenLayer(map, icons);
map.reachOf = () => Math.max(icons.reach, tokens.reach());

const hover = new PlayerHover({ link, map, mapHost, tips, gap: 40 });

// Join overlay UI.
const joinScreen = el("div", "hx-join-screen");
const joinCard = el("div", "hx-join-card");
const joinTitle = el("div", "hx-join-title", "Join Game");
const joinSubtitle = el("div", "hx-join-subtitle", "Choose your name");
const joinStatus = el("div", "hx-join-status hx-hidden");
const joinNames = el("div", "hx-join-names");
const joinActions = el("div", "hx-join-actions");
const refreshBtn = el("button", "hx-button hx-small", "Refresh");
refreshBtn.type = "button";
refreshBtn.addEventListener("click", () => {
  stickyNotice = null;
  link.send({ t: "join_list" });
});
joinActions.appendChild(refreshBtn);
joinCard.append(joinTitle, joinSubtitle, joinStatus, joinNames, joinActions);
joinScreen.appendChild(joinCard);
app.appendChild(joinScreen);

let snapshots = 0;
let stoppedShown = false;
let joinPhase = "connecting";
let stickyNotice = null;
let waitingName = null;
let myName = null;
let lastSnap = null;
let herePeople = [];
let toastTimer = null;
let drag = null;
let slideAnim = 0;
let refusedCount = 0;
let tokenPlaces = new Map();   // where the engine last said each token is
let chatMsgs = [];
let seenChatIds = new Set();
let activePings = [];
let pingFrame = 0;

function showNote(text) {
  if (!text) return;
  toastEl.textContent = text;
  toastEl.classList.remove("hx-hidden");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toastEl.classList.add("hx-hidden"), 3500);
}

function ask(op, args = {}) {
  return link.request(op, args).then((r) => {
    if (r && r.value && r.value.note) showNote(r.value.note);
    if (r && !r.ok && r.error) showNote(r.error);
    return r;
  }).catch(() => null);
}

function canMoveToken(tok) {
  if (!tok) return false;
  if (tok.everyone) return true;
  return !!(myName && Array.isArray(tok.owners) && tok.owners.includes(myName));
}

function renderChat() {
  chatLog.replaceChildren();
  if (!chatMsgs.length) {
    chatLog.appendChild(chatEmpty);
    return;
  }
  for (const m of chatMsgs) {
    const line = el("div", "hx-chat-line" + (m.to ? " hx-chat-whisper" : ""));
    if (m.to) {
      const tag = m.sender === myName ? `[Whisper to ${m.to}] ` : `[Whisper] `;
      line.appendChild(el("span", "hx-chat-tag", tag));
    }
    line.appendChild(el("span", "hx-chat-sender", `${m.sender}: `));
    line.appendChild(el("span", "hx-chat-text", m.text));
    chatLog.appendChild(line);
  }
  chatLog.scrollTop = chatLog.scrollHeight;
}

function sendChatMessage() {
  const text = chatIn.value.trim();
  if (!text) return;
  const to = chatToSel.value || null;
  ask("online.chat.send", { text, to }).then((r) => {
    if (r && r.ok) chatIn.value = "";
  });
}

chatSendBtn.addEventListener("click", sendChatMessage);
chatIn.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter") {
    ev.preventDefault();
    sendChatMessage();
  }
});
takeTyping(chatIn);

function addPings(list) {
  if (!Array.isArray(list) || !list.length) return;
  const now = performance.now();
  for (const p of list) {
    if (!p || !Array.isArray(p.h)) continue;
    activePings.push({ q: p.h[0], r: p.h[1], who: p.who || "", t0: now });
  }
  map.marksChanged();
  if (!pingFrame) {
    const tick = () => {
      const t = performance.now();
      activePings = activePings.filter((p) => t - p.t0 < PING_MS);
      map.marksChanged();
      pingFrame = activePings.length ? requestAnimationFrame(tick) : 0;
    };
    pingFrame = requestAnimationFrame(tick);
  }
}

function renderHere(list) {
  herePeople = Array.isArray(list) ? list : [];
  hereList.replaceChildren();
  const prevTo = chatToSel.value;
  chatToSel.replaceChildren(new Option("Everyone", ""));
  for (const person of herePeople) {
    const row = el("div", "hx-play-here-row");
    row.dataset.hereName = person.name;
    const dot = el("span", "hx-play-dot" + (person.connected ? " on" : ""));
    const nm = el("span", "hx-play-here-name", person.name);
    row.append(dot, nm);
    if (person.role === "player" && myName && person.name === myName) {
      row.appendChild(el("span", "hx-play-here-tag", "(you)"));
    } else {
      chatToSel.appendChild(new Option(person.name, person.name));
    }
    hereList.appendChild(row);
  }
  if (prevTo && [...chatToSel.options].some((o) => o.value === prevTo)) {
    chatToSel.value = prevTo;
  }
}

function renderSheetBar() {
  sheetBar.replaceChildren();
  if (!lastSnap) {
    sheetBar.classList.add("hx-hidden");
    return;
  }
  const levels = lastSnap.levels || [];
  const scales = lastSnap.scales || [];
  const [curLevel, curScale] = lastSnap.view.sheet;
  const crumbs = lastSnap.crumbs || [];

  if (myName) {
    sheetBar.appendChild(el("span", "hx-play-bar-lbl hx-play-me", myName));
  }
  const addCharBtn = el("button", "hx-button hx-small hx-play-pill", "Add your character...");
  addCharBtn.type = "button";
  addCharBtn.dataset.action = "add-character";
  addCharBtn.addEventListener("click", () => openAddCharacter());
  sheetBar.appendChild(addCharBtn);

  if (levels.length > 1) {
    sheetBar.appendChild(el("span", "hx-play-sep"));
    sheetBar.appendChild(el("span", "hx-play-bar-lbl", "Level"));
    for (const lv of levels) {
      const btn = el("button", "hx-button hx-small hx-play-pill" + (lv.id === curLevel ? " hx-active" : ""), lv.name);
      btn.type = "button";
      btn.dataset.levelId = lv.id;
      btn.addEventListener("click", () => ask("level.show", { level: lv.id }));
      sheetBar.appendChild(btn);
    }
  }

  if (scales.length > 1) {
    sheetBar.appendChild(el("span", "hx-play-sep"));
    sheetBar.appendChild(el("span", "hx-play-bar-lbl", "Scale"));
    for (const sc of scales) {
      const btn = el("button", "hx-button hx-small hx-play-pill" + (sc.scale === curScale ? " hx-active" : ""), sc.name);
      btn.type = "button";
      btn.dataset.scaleNum = String(sc.scale);
      btn.addEventListener("click", () => ask("scale.show", { scale: sc.scale }));
      sheetBar.appendChild(btn);
    }
    if (crumbs.length > 1) {
      const back = el("button", "hx-button hx-small hx-play-pill", "Back up");
      back.type = "button";
      back.dataset.action = "scale-up";
      back.addEventListener("click", () => ask("scale.up", {}));
      sheetBar.appendChild(back);
    }
  }

  sheetBar.classList.toggle("hx-hidden", sheetBar.children.length === 0);
}

function drawCharCanvas(canvas, ref, c, uploadedImg, pxSize) {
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
  g.strokeStyle = styles.getPropertyValue("--hx-accent").trim() || "#5b8cff";
  g.stroke();

  if (uploadedImg) {
    g.save();
    g.beginPath();
    g.arc(cx, cy, rad * 0.88, 0, 2 * Math.PI);
    g.clip();
    const s = Math.min((rad * 1.85) / uploadedImg.width, (rad * 1.85) / uploadedImg.height);
    const dw = uploadedImg.width * s, dh = uploadedImg.height * s;
    g.drawImage(uploadedImg, cx - dw / 2, cy - dh / 2, dw, dh);
    g.restore();
    return;
  }
  const d = ref ? icons.table.get(ref) : null;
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

// Only the picture itself of a PNG, as base64: some browsers add camera data and the like,
// which the engine refuses.
function barePng(b64) {
  const bin = atob(b64);
  let out = bin.slice(0, 8);
  for (let pos = 8; pos + 12 <= bin.length;) {
    const len = ((bin.charCodeAt(pos) << 24) | (bin.charCodeAt(pos + 1) << 16)
      | (bin.charCodeAt(pos + 2) << 8) | bin.charCodeAt(pos + 3)) >>> 0;
    const end = pos + 12 + len;
    if (["IHDR", "PLTE", "tRNS", "IDAT", "IEND"].includes(bin.slice(pos + 4, pos + 8))) {
      out += bin.slice(pos, end);
    }
    pos = end;
  }
  return btoa(out);
}

async function shrinkPictureFileToPng(file) {
  const mime = (file.type || "").toLowerCase();
  const ext = (file.name || "").toLowerCase();
  const okMime = mime === "image/png" || mime === "image/jpeg";
  const okExt = ext.endsWith(".png") || ext.endsWith(".jpg") || ext.endsWith(".jpeg");
  if (!okMime && !(mime === "" && okExt)) {
    throw new Error("Choose a PNG or JPEG picture.");
  }
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    await new Promise((res, rej) => {
      img.onload = res;
      img.onerror = () => rej(new Error("Could not read that picture file."));
      img.src = url;
    });
    const w0 = img.naturalWidth || img.width;
    const h0 = img.naturalHeight || img.height;
    if (!w0 || !h0) throw new Error("Empty picture.");
    const scale = Math.min(1, CHAR_MAX_SIDE / Math.max(w0, h0));
    const w = Math.max(1, Math.round(w0 * scale));
    const h = Math.max(1, Math.round(h0 * scale));
    const c = document.createElement("canvas");
    c.width = w;
    c.height = h;
    const g = c.getContext("2d");
    g.drawImage(img, 0, 0, w, h);
    const dataUrl = c.toDataURL("image/png");
    const b64 = barePng(dataUrl.split(",", 2)[1] || "");
    const byteLen = Math.floor((b64.length * 3) / 4);
    if (byteLen > CHAR_MAX_BYTES) {
      throw new Error("The PNG picture is over 250 KB after resizing.");
    }
    return { b64, img: c, w, h };
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function openAddCharacter() {
  const res = await ask("online.char.palettes", {});
  if (!res || !res.ok || !res.value) return;
  const data = res.value;
  if (data.icons) icons.add(data.icons);
  const palettes = data.palettes || [];
  let chosenPalId = palettes[0] ? palettes[0][0] : null;
  let chosenIcon = palettes[0] && palettes[0][2][0] ? palettes[0][2][0] : null;
  let uploaded = null; // { b64, img, w, h }

  const shade = el("div", "hx-shade");
  const box = el("div", "hx-dialog hx-char-dialog");
  box.tabIndex = -1;
  box.appendChild(el("div", "hx-dialog-title", "Add your character"));

  const form = el("div", "hx-char-form");
  const nameRow = el("div", "hx-char-row");
  nameRow.appendChild(el("label", "hx-char-lbl", "Name"));
  const nameIn = el("input", "hx-entry hx-char-name");
  nameIn.type = "text";
  nameIn.maxLength = 60;
  nameIn.value = myName || "Character";
  nameRow.appendChild(nameIn);
  form.appendChild(nameRow);

  const topLook = el("div", "hx-char-look-top");
  const preview = el("canvas", "hx-char-preview");
  const ctrl = el("div", "hx-char-ctrl");
  const palSel = el("select", "hx-select hx-char-pal");
  for (const [pid, pname] of palettes) palSel.appendChild(new Option(pname, pid));
  const fileLabel = el("label", "hx-button hx-small hx-char-file-btn", "Choose picture...");
  const fileIn = el("input", "hx-char-file");
  fileIn.type = "file";
  fileIn.accept = ".png,.jpg,.jpeg,image/png,image/jpeg";
  fileLabel.appendChild(fileIn);
  ctrl.append(palSel, fileLabel);
  topLook.append(preview, ctrl);
  form.appendChild(topLook);

  const grid = el("div", "hx-char-grid");
  const errEl = el("div", "hx-char-error");

  const redrawPreview = () => {
    if (uploaded) drawCharCanvas(preview, null, null, uploaded.img, 56);
    else if (chosenIcon) drawCharCanvas(preview, chosenIcon.ref, chosenIcon.c || null, null, 56);
    else drawCharCanvas(preview, null, null, null, 56);
  };

  const renderGrid = () => {
    const pal = palettes.find(([pid]) => pid === palSel.value) || palettes[0];
    chosenPalId = pal ? pal[0] : null;
    const items = pal ? pal[2] : [];
    grid.replaceChildren(...items.map((it) => {
      const btn = el("button", "hx-char-chip" + (!uploaded && chosenIcon && chosenIcon.id === it.id ? " hx-chosen" : ""));
      btn.type = "button";
      btn.title = it.label;
      btn.dataset.iconId = it.id;
      const c = document.createElement("canvas");
      drawCharCanvas(c, it.ref, it.c || null, null, 32);
      btn.appendChild(c);
      btn.addEventListener("click", () => {
        uploaded = null;
        chosenIcon = it;
        errEl.textContent = "";
        renderGrid();
        redrawPreview();
      });
      return btn;
    }));
  };

  palSel.addEventListener("change", () => {
    const pal = palettes.find(([pid]) => pid === palSel.value);
    if (pal && pal[2][0] && !uploaded) chosenIcon = pal[2][0];
    renderGrid();
    redrawPreview();
  });
  fileIn.addEventListener("change", async () => {
    const f = fileIn.files && fileIn.files[0];
    if (!f) return;
    try {
      errEl.textContent = "";
      uploaded = await shrinkPictureFileToPng(f);
      renderGrid();
      redrawPreview();
    } catch (err) {
      errEl.textContent = (err && err.message) || "Could not use this picture.";
      fileIn.value = "";
    }
  });
  renderGrid();
  redrawPreview();

  const btns = el("div", "hx-dialog-buttons");
  const sendBtn = el("button", "hx-button hx-main", "Send");
  sendBtn.type = "button";
  const cancelBtn = el("button", "hx-button", "Cancel");
  cancelBtn.type = "button";
  btns.append(sendBtn, cancelBtn);
  box.append(form, grid, errEl, btns);
  shade.appendChild(box);
  document.body.appendChild(shade);

  const close = () => {
    shade.remove();
    window.removeEventListener("keydown", onKey, true);
  };
  const submit = async () => {
    const nm = nameIn.value.trim();
    if (!nm) {
      errEl.textContent = "A character needs a name.";
      nameIn.focus();
      return;
    }
    const payload = uploaded
      ? { name: nm, imageBase64: uploaded.b64 }
      : { name: nm, paletteId: chosenPalId, iconId: chosenIcon ? chosenIcon.id : null };
    sendBtn.disabled = true;
    const r = await link.request("online.char.submit", payload).catch(() => null);
    sendBtn.disabled = false;
    if (!r || !r.ok) {
      errEl.textContent = (r && r.error) || "Could not send character.";
      return;
    }
    close();
    showNote(`Sent "${nm}" to the DM for approval.`);
  };
  const onKey = (ev) => {
    if (ev.key === "Escape") {
      ev.preventDefault();
      ev.stopPropagation();
      close();
    } else if (ev.key === "Enter" && ev.target === nameIn) {
      ev.preventDefault();
      submit();
    }
  };
  window.addEventListener("keydown", onKey, true);
  sendBtn.addEventListener("click", submit);
  cancelBtn.addEventListener("click", close);
  takeTyping(nameIn);
}

// Drag preview marks for token moving, and ping pulses.
map.marks.push((g) => {
  if (activePings.length) {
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
  if (!drag || !drag.moved || !drag.target) return;
  const accent = getComputedStyle(document.documentElement).getPropertyValue("--hx-accent").trim() || "#5b8cff";
  map.outline(g, drag.target, accent, true);
  const [wx, wy] = hexToPixel(drag.target[0], drag.target[1], map.size, map.pointy);
  const sx = map.ox + wx, sy = map.oy + wy;
  const rad = tokens.tokenRadius(map.size);
  g.save();
  g.globalAlpha = 0.7;
  g.beginPath();
  g.arc(sx, sy, rad, 0, 2 * Math.PI);
  g.lineWidth = 2;
  g.strokeStyle = accent;
  g.stroke();
  g.restore();
});

function loadTokens(list) {
  if (Array.isArray(list)) tokenPlaces = new Map(list.map((t) => [t.id, [t.q, t.r]]));
  tokens.load(list);
}

// Back to where the engine has it (the DM may have moved it during the drag).
function slideTokenBack(tokId, fromQ, fromR) {
  const tok = tokens.list.find((t) => t.id === tokId);
  const place = tokenPlaces.get(tokId);
  if (!tok || !place) return;
  const [toQ, toR] = place;
  tok.q = toQ;
  tok.r = toR;
  tokens.load(tokens.list);

  const [fx, fy] = hexToPixel(fromQ, fromR, map.size, map.pointy);
  const [tx, ty] = hexToPixel(toQ, toR, map.size, map.pointy);
  const dx0 = fx - tx, dy0 = fy - ty;
  const animId = ++slideAnim;
  const t0 = performance.now();
  const step = (now) => {
    if (slideAnim !== animId) {
      tokens.setOffset(tokId, null);
      return;
    }
    const u = Math.min(1, (now - t0) / SLIDE_MS);
    const ease = 1 - Math.pow(1 - u, 3);
    if (u >= 1) {
      tokens.setOffset(tokId, null);
      return;
    }
    tokens.setOffset(tokId, [dx0 * (1 - ease), dy0 * (1 - ease)]);
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// Pointer handling: Alt+click to dive, Shift+click / right-click to ping, drag owned token, or left-drag map to pan.
map.onRightClick = (_e, x, y) => {
  const h = map.hexAt(x, y);
  if (map.has(h[0], h[1])) ask("online.ping", { h });
};
map.onLeftDown = (e, x, y) => {
  if (e.altKey) {
    const h = map.hexAt(x, y);
    if (map.has(h[0], h[1])) ask("scale.dive", { h });
    return;
  }
  if (e.shiftKey) {
    const h = map.hexAt(x, y);
    if (map.has(h[0], h[1])) ask("online.ping", { h });
    return;
  }
  const hit = tokens.atScreen(x, y);
  const downX = e.clientX, downY = e.clientY;

  if (hit && canMoveToken(hit)) {
    const d = { tok: hit, startX: x, startY: y, target: [hit.q, hit.r], moved: false };
    drag = d;
    const onMove = (ev) => {
      if (drag !== d) return;
      const rect = map.el.getBoundingClientRect();
      const px = ev.clientX - rect.left, py = ev.clientY - rect.top;
      if (!d.moved && Math.hypot(px - d.startX, py - d.startY) >= SLOP) {
        d.moved = true;
      }
      if (!d.moved) return;
      const at = map.hexAt(px, py);
      d.target = at;
      map.marksChanged();
    };
    const finish = () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", finish);
      window.removeEventListener("pointercancel", finish);
      if (drag !== d) return;
      drag = null;
      map.marksChanged();
      if (!d.moved) return;
      const [tq, tr] = d.target;
      if (tq === hit.q && tr === hit.r) return;
      // Optimistically move immediately on player's screen.
      hit.q = tq;
      hit.r = tr;
      tokens.load(tokens.list);
      link.request("token.move", { id: hit.id, h: [tq, tr] }).then((r) => {
        if (!r || !r.ok) {
          refusedCount += 1;
          showNote((r && r.error) || "You can't move that token there.");
          slideTokenBack(hit.id, tq, tr);
        }
      }).catch(() => {
        refusedCount += 1;
        slideTokenBack(hit.id, tq, tr);
      });
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", finish);
    window.addEventListener("pointercancel", finish);
    return;
  }

  let triedUnowned = false;
  let moved = false;
  const startOx = map.ox, startOy = map.oy;
  const onMove = (ev) => {
    const dx = ev.clientX - downX, dy = ev.clientY - downY;
    if (!moved && Math.hypot(dx, dy) >= SLOP) {
      moved = true;
      if (hit && !triedUnowned) {
        triedUnowned = true;
        showNote("You can only move tokens you own.");
      }
    }
    if (!moved || hit) return;
    map.ox = startOx + dx;
    map.oy = startOy + dy;
    map.autoFit = false;
    map.viewChanged();
  };
  const finish = () => {
    window.removeEventListener("pointermove", onMove);
    window.removeEventListener("pointerup", finish);
    window.removeEventListener("pointercancel", finish);
    if (!moved && hit) {
      showNote("You can only move tokens you own.");
    }
  };
  window.addEventListener("pointermove", onMove);
  window.addEventListener("pointerup", finish);
  window.addEventListener("pointercancel", finish);
};

window.addEventListener("keydown", (e) => {
  if (e.target && ["INPUT", "TEXTAREA", "SELECT"].includes(e.target.tagName)) return;
  if (joinPhase !== "playing") return;
  if (e.key === "f" || e.key === "F") {
    e.preventDefault();
    map.fit(true);
  } else if (e.key === "b" || e.key === "B") {
    e.preventDefault();
    ask("scale.up", {});
  } else if (e.key === "z" || e.key === "Z") {
    e.preventDefault();
    ask("level.step", { delta: 1 });
  } else if (e.key === "x" || e.key === "X") {
    e.preventDefault();
    ask("level.step", { delta: -1 });
  }
});

function setStatus(text, warn = false) {
  if (!text) {
    joinStatus.textContent = "";
    joinStatus.className = "hx-join-status hx-hidden";
    return;
  }
  joinStatus.textContent = text;
  joinStatus.className = warn ? "hx-join-status hx-join-warn" : "hx-join-status";
}

function renderNames(names) {
  joinNames.replaceChildren();
  const list = Array.isArray(names) ? names : [];
  if (!list.length) {
    joinNames.appendChild(el("div", "hx-join-empty", "No characters available right now."));
    return;
  }
  for (const name of list) {
    const btn = el("button", "hx-button hx-join-name", name);
    btn.type = "button";
    btn.dataset.joinName = name;
    btn.addEventListener("click", () => {
      stickyNotice = null;
      waitingName = name;
      joinPhase = "requesting";
      setStatus(`Asking to join as ${name}...`, false);
      btn.disabled = true;
      link.send({ t: "join_pick", name });
    });
    joinNames.appendChild(btn);
  }
}

function showJoinCard(mapName, names, notice = null, warn = false) {
  if (mapName) {
    joinTitle.textContent = mapName;
    document.title = mapName;
  }
  joinSubtitle.textContent = "Choose your name";
  joinSubtitle.classList.remove("hx-hidden");
  joinNames.classList.remove("hx-hidden");
  joinActions.classList.remove("hx-hidden");
  renderNames(names);
  setStatus(notice || stickyNotice, warn || Boolean(stickyNotice));
  joinScreen.classList.remove("hx-hidden");
}

function showWaiting(name) {
  waitingName = name;
  joinPhase = "waiting";
  joinSubtitle.textContent = `Joining as ${name}`;
  joinNames.classList.add("hx-hidden");
  joinActions.classList.add("hx-hidden");
  setStatus("Waiting for the DM to let you in...", false);
  joinScreen.classList.remove("hx-hidden");
}

function clearSavedSession() {
  sessionStorage.removeItem(KEY_STORAGE);
  sessionStorage.removeItem("hexplore-screen");
  link.screen = null;
  link.n = null;
  link.hello = { role: "player" };
  map.pictures.setKey(null);
}

function showStopped() {
  if (stoppedShown) return;
  stoppedShown = true;
  link.stopped = true;
  messageBox("Hosting stopped", "The DM stopped hosting.",
    [{ label: "Close", main: true, run: () => window.close() }]);
}

new ResizeObserver(() => map.resized()).observe(mapHost);

link.on("join_menu", (m) => {
  if (m.theme) applyTheme(m.theme);
  joinPhase = "menu";
  waitingName = null;
  showJoinCard(m.mapName, m.names);
});

link.on("join_rejected", (m) => {
  clearSavedSession();
  joinPhase = "rejected";
  waitingName = null;
  stickyNotice = m.reason || "Session expired. Pick a name to join.";
  showJoinCard(m.mapName, m.names, stickyNotice, true);
});

link.on("join_waiting", (m) => {
  stickyNotice = null;
  showWaiting(m.name || waitingName || "Player");
});

link.on("join_error", (m) => {
  joinPhase = "menu";
  waitingName = null;
  showJoinCard(null, m.names, m.error || "Could not join.", true);
});

link.on("join_denied", (m) => {
  joinPhase = "denied";
  waitingName = null;
  const reason = m.reason || "The DM did not let you in.";
  showJoinCard(null, m.names, reason, true);
});

link.on("join_allowed", (m) => {
  stickyNotice = null;
  waitingName = null;
  joinPhase = "entering";
  myName = m.name || myName;
  sessionStorage.setItem(KEY_STORAGE, m.key);
  link.hello = { role: "player", playerKey: m.key };
  map.pictures.setKey(m.key);
  link.send({ t: "join_enter", playerKey: m.key, screen: link.screen, after: link.n });
});

link.on("join_removed", (m) => {
  clearSavedSession();
  joinPhase = "removed";
  waitingName = null;
  myName = null;
  stickyNotice = m.reason || "You were removed by the DM.";
  setStatus(stickyNotice, true);
  joinScreen.classList.remove("hx-hidden");
});

link.on("snapshot", (m) => {
  snapshots += 1;
  stickyNotice = null;
  joinPhase = "playing";
  if (m.me) myName = m.me;
  lastSnap = m;
  joinScreen.classList.add("hx-hidden");
  if (m.map && m.map.title) document.title = m.map.title;
  if (m.theme) applyTheme(m.theme);
  icons.load(m);
  images.load(m.images);
  map.load(m);
  routes.load(m.routes);
  routes.loadOthers(m.others);
  icons.others = m.others || [];
  loadTokens(m.tokens);
  if (m.onlineHere) renderHere(m.onlineHere);
  if (m.onlineChatSnapshot) {
    chatMsgs = [];
    seenChatIds = new Set();
    for (const c of m.onlineChatSnapshot) {
      if (c && !seenChatIds.has(c.id)) {
        seenChatIds.add(c.id);
        chatMsgs.push(c);
      }
    }
    renderChat();
  }
  if (m.onlineLookHere) map.applyFollow(m.onlineLookHere);
  if (m.onlinePings) addPings(m.onlinePings);
  renderSheetBar();
  map.updateHover();
  hover.refresh();
});

link.on("change", (m) => {
  if (m.map && m.map.title) document.title = m.map.title;
  if (m.theme) {
    applyTheme(m.theme);
    map.setTheme(m.theme);
  }
  if (m.icons) icons.add(m.icons);
  if (m.images) {
    images.load(m.images);
    map.invalidateAll();
  }
  if (m.routes) routes.load(m.routes);
  if (m.others) {
    routes.loadOthers(m.others);
    icons.others = m.others;
  }
  if (m.tokens) loadTokens(m.tokens);
  if (m.onlineHere) renderHere(m.onlineHere);
  if (m.onlineNotice) showNote(m.onlineNotice);
  if (m.onlineChat && Array.isArray(m.onlineChat)) {
    let added = false;
    for (const c of m.onlineChat) {
      if (c && !seenChatIds.has(c.id)) {
        seenChatIds.add(c.id);
        chatMsgs.push(c);
        added = true;
      }
    }
    if (added) renderChat();
  }
  if (m.onlinePings) addPings(m.onlinePings);
  if (m.onlineLookHere) map.applyFollow(m.onlineLookHere);
  if (typeof m.workAlpha === "number" && m.workAlpha !== icons.workAlpha) {
    icons.workAlpha = m.workAlpha;
    map.invalidateAll();
  }
  map.change(m);
  if (m.looks || m.map || m.routes || m.hoverRefresh) hover.refresh();
});

link.on("close", () => {
  link.stopped = true;
  window.close();
});
link.on("stopping", () => {
  link.stopped = true;
  showStopped();
});
window.addEventListener("pagehide", () => link.send({ t: "bye" }));

link.start();

const nextFrame = () => new Promise((r) => requestAnimationFrame(() => r()));
window.hexplore = {
  link, map, hover, icons, routes, images, tokens,
  snapshotsTaken: () => snapshots,
  joinPhase: () => joinPhase,
  joinReady: () => joinPhase !== "connecting",
  ready: () => snapshots > 0,
  me: () => myName,
  here: () => herePeople,
  chatMessages: () => chatMsgs.slice(),
  activePings: () => activePings.length,
  refusedCount: () => refusedCount,
  settle: async () => {
    for (let i = 0; i < 1000; i++) {
      if (link.waiting.size === 0 && !map.busy() && !hover.inFlight && !iconsLoading()) break;
      await new Promise((r) => setTimeout(r, 10));
    }
    await nextFrame();
    await nextFrame();
    return true;
  },
  drawn: async () => {
    await nextFrame();
    await nextFrame();
  },
};
