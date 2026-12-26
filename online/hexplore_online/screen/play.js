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
import { messageBox } from "./dialogs.js";
import { hexToPixel } from "./hexmath.js";

const KEY_STORAGE = "hexplore-player-key";
const SLOP = 4;
const SLIDE_MS = 220;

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
chatLog.appendChild(el("div", "hx-play-chat-empty", "No messages yet."));
chatSec.appendChild(chatLog);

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

const hover = new PlayerHover({ link, map, mapHost, tips });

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

function renderHere(list) {
  herePeople = Array.isArray(list) ? list : [];
  hereList.replaceChildren();
  for (const person of herePeople) {
    const row = el("div", "hx-play-here-row");
    row.dataset.hereName = person.name;
    const dot = el("span", "hx-play-dot" + (person.connected ? " on" : ""));
    const nm = el("span", "hx-play-here-name", person.name);
    row.append(dot, nm);
    if (person.role === "player" && myName && person.name === myName) {
      row.appendChild(el("span", "hx-play-here-tag", "(you)"));
    }
    hereList.appendChild(row);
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

  if (levels.length > 1) {
    if (myName) sheetBar.appendChild(el("span", "hx-play-sep"));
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

// Drag preview marks for token moving.
map.marks.push((g) => {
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

function slideTokenBack(tokId, fromQ, fromR, toQ, toR) {
  const tok = tokens.list.find((t) => t.id === tokId);
  if (!tok) return;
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

// Pointer handling: Alt+click to dive, drag owned token, or left-drag empty map to pan.
map.onLeftDown = (e, x, y) => {
  if (e.altKey) {
    const h = map.hexAt(x, y);
    if (map.has(h[0], h[1])) ask("scale.dive", { h });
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
      const origQ = hit.q, origR = hit.r;
      // Optimistically move immediately on player's screen.
      hit.q = tq;
      hit.r = tr;
      tokens.load(tokens.list);
      link.request("token.move", { id: hit.id, h: [tq, tr] }).then((r) => {
        if (!r || !r.ok) {
          refusedCount += 1;
          showNote((r && r.error) || "You can't move that token there.");
          slideTokenBack(hit.id, tq, tr, origQ, origR);
        }
      }).catch(() => {
        refusedCount += 1;
        slideTokenBack(hit.id, tq, tr, origQ, origR);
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
  } else {
    joinTitle.textContent = "Join Game";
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
  tokens.load(m.tokens);
  if (m.onlineHere) renderHere(m.onlineHere);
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
  if (m.tokens) tokens.load(m.tokens);
  if (m.onlineHere) renderHere(m.onlineHere);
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
  refusedCount: () => refusedCount,
  settle: async () => {
    for (let i = 0; i < 1000; i++) {
      if (link.waiting.size === 0 && !map.busy() && !iconsLoading()) break;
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
