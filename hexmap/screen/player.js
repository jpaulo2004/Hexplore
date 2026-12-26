// The player view window (16.02): map only, through the players' sight, following the
// DM's view unless locked, with the players' hover window.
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

const link = new Link();
link.hello = { role: "player", player_view: true };

const app = document.getElementById("app");
const mapHost = document.createElement("div");
mapHost.className = "hx-map-host";
mapHost.style.cssText = "position:absolute;inset:0;overflow:hidden;";
app.appendChild(mapHost);

const tips = new Tips(() => "");
const map = new MapView(mapHost, { link });
map.ignoreReport = true;
mapHost.appendChild(map.el);

const icons = new IconLayer(map);
const routes = new RouteLayer(map, link);
const images = new ImageLayer(map);
const tokens = new TokenLayer(map, icons);
map.reachOf = () => Math.max(icons.reach, tokens.reach());

const hover = new PlayerHover({ link, map, mapHost, tips });

let snapshots = 0;
let lastFollow = null;
let stoppedShown = false;

function showStopped() {
  if (stoppedShown) return;
  stoppedShown = true;
  link.stopped = true;
  messageBox("Hexplore has stopped", "The DM's window closed.",
    [{ label: "Close", main: true, run: () => window.close() }]);
}

new ResizeObserver(() => {
  map.resized();
  if (lastFollow) map.applyFollow(lastFollow);
}).observe(mapHost);

link.on("snapshot", (m) => {
  snapshots += 1;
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
  window.close();
  showStopped();
});
window.addEventListener("pagehide", () => link.send({ t: "bye" }));

link.start();

const nextFrame = () => new Promise((r) => requestAnimationFrame(() => r()));
window.hexplore = {
  link, map, hover, icons, routes, images, tokens,
  snapshotsTaken: () => snapshots,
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
};
