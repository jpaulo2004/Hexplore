// Remote player screen (16.09): join gate (pick a name, wait for DM Allow) and
// authenticated player map view with sessionStorage reconnect key.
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

const KEY_STORAGE = "hexplore-player-key";

const link = new Link();
const initialKey = sessionStorage.getItem(KEY_STORAGE);
link.hello = initialKey ? { role: "player", playerKey: initialKey } : { role: "player" };

const app = document.getElementById("app");
const mapHost = document.createElement("div");
mapHost.className = "hx-map-host";
mapHost.style.cssText = "position:absolute;inset:0;overflow:hidden;";
app.appendChild(mapHost);

const tips = new Tips(() => "");
const map = new MapView(mapHost, { link });
map.ignoreReport = true;
if (initialKey) map.pictures.setKey(initialKey);
mapHost.appendChild(map.el);

const icons = new IconLayer(map);
const routes = new RouteLayer(map, link);
const images = new ImageLayer(map);
const tokens = new TokenLayer(map, icons);
map.reachOf = () => Math.max(icons.reach, tokens.reach());

const hover = new PlayerHover({ link, map, mapHost, tips });

// Join overlay UI.
const joinScreen = document.createElement("div");
joinScreen.className = "hx-join-screen";
const joinCard = document.createElement("div");
joinCard.className = "hx-join-card";
const joinTitle = document.createElement("div");
joinTitle.className = "hx-join-title";
joinTitle.textContent = "Join Game";
const joinSubtitle = document.createElement("div");
joinSubtitle.className = "hx-join-subtitle";
joinSubtitle.textContent = "Choose your name";
const joinStatus = document.createElement("div");
joinStatus.className = "hx-join-status hx-hidden";
const joinNames = document.createElement("div");
joinNames.className = "hx-join-names";
const joinActions = document.createElement("div");
joinActions.className = "hx-join-actions";
const refreshBtn = document.createElement("button");
refreshBtn.type = "button";
refreshBtn.className = "hx-button hx-small";
refreshBtn.textContent = "Refresh";
refreshBtn.addEventListener("click", () => {
  stickyNotice = null;
  link.send({ t: "join_list" });
});
joinActions.appendChild(refreshBtn);
joinCard.append(joinTitle, joinSubtitle, joinStatus, joinNames, joinActions);
joinScreen.appendChild(joinCard);
app.appendChild(joinScreen);

let snapshots = 0;
let lastFollow = null;
let stoppedShown = false;
let joinPhase = "connecting";
let stickyNotice = null;
let waitingName = null;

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
    const empty = document.createElement("div");
    empty.className = "hx-join-empty";
    empty.textContent = "No characters available right now.";
    joinNames.appendChild(empty);
    return;
  }
  for (const name of list) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "hx-button hx-join-name";
    btn.dataset.joinName = name;
    btn.textContent = name;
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

new ResizeObserver(() => {
  map.resized();
  if (lastFollow) map.applyFollow(lastFollow);
}).observe(mapHost);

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
  sessionStorage.setItem(KEY_STORAGE, m.key);
  link.hello = { role: "player", playerKey: m.key };
  map.pictures.setKey(m.key);
  link.send({ t: "join_enter", playerKey: m.key, screen: link.screen, after: link.n });
});

link.on("join_removed", (m) => {
  clearSavedSession();
  joinPhase = "removed";
  waitingName = null;
  stickyNotice = m.reason || "You were removed by the DM.";
  setStatus(stickyNotice, true);
  joinScreen.classList.remove("hx-hidden");
});

link.on("snapshot", (m) => {
  snapshots += 1;
  stickyNotice = null;
  joinPhase = "playing";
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
  if (m.follow) {
    lastFollow = m.follow;
    map.applyFollow(m.follow);
  } else {
    lastFollow = null;
  }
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
  if (typeof m.workAlpha === "number" && m.workAlpha !== icons.workAlpha) {
    icons.workAlpha = m.workAlpha;
    map.invalidateAll();
  }
  map.change(m);
  if (m.follow) {
    lastFollow = m.follow;
    map.applyFollow(m.follow);
  }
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
