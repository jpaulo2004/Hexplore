// The new screen. 12.01: it connects to the engine. 12.02: the app window's part.
// 12.03: what the test bench asks of it (ready, settle). 12.04: the map. 12.10: the
// frame around it (menus, toolbar, left panel, status bar).
import { Link } from "./link.js";
import { Guard } from "./guard.js";
import { AppWindow } from "./window.js";
import { messageBox, askSaveChanges, confirmBox, tellBox, dialogTips } from "./dialogs.js";
import { applyTheme } from "./theme.js";
import { Perf } from "./perf.js";
import { MapView } from "./map.js";
import { Commands } from "./commands.js";
import { Keys, specOf } from "./keys.js";
import { IconLayer } from "./icons.js";
import { RouteLayer } from "./routes.js";
import { ImageLayer } from "./images.js";
import { Frame } from "./frame.js";
import { HoverWindow, ROUTE_KINDS, routeSample } from "./hover.js";
import { ModeScreen } from "./modes.js";
import { AnnotateToolbar } from "./annotate.js";
import { SelectTool } from "./select.js";
import { SwatchTool } from "./swatches.js";
import { IconTool } from "./icontool.js";
import { MoveTool } from "./movetool.js";
import { RouteTool, LIT } from "./routetool.js";
import { EraseTool } from "./erasetool.js";
import { TokenLayer } from "./tokens.js";
import { TokenTool } from "./tokentool.js";
import { PortalTool } from "./portaltool.js";
import { PreviewCard } from "./previewcard.js";
import { HoverFreeze, COMMAND as FREEZE } from "./freeze.js";
import { ModKeys } from "./modkeys.js";
import { Section, legendHex, dragReorder } from "./panels.js";
import { PopOut } from "./popout.js";
import { Floater, Spot, MARGIN } from "./floating.js";
import * as find from "./find.js";
import * as imageHandles from "./imagehandles.js";
import { LayersSection, ScalesSection } from "./layers.js";
import { ViewSection, GridSection } from "./viewgrid.js";
import { TagPiece, TagsSection, PrioritySection } from "./tags.js";
import { IconsSection } from "./iconsection.js";
import { DetailsForm, DetailsWindow } from "./details.js";
import { markerWindow } from "./markerwindow.js";
import { PillowOffer } from "./pillow.js";
import { WindowManager } from "./windows.js";
import * as helpMenu from "./help.js";
import { openShortcuts } from "./shortcuts.js";
import { openShading } from "./shading.js";
import { openThemes } from "./themes.js";
import { openNaming } from "./naming.js";
import { openRules } from "./rules.js";
import { openPlayerView } from "./playerview.js";
import { openIconEditor, openModalIconEditor } from "./iconeditor.js";
import { openPalettes } from "./palettes.js";
import { openIconPalettes } from "./iconpalettes.js";
import { openRoutePalettes, newRouteStyle, editRouteStyle, renameRouteStyle,
  deleteRouteStyle } from "./routepalettes.js";
import { openExportDialog } from "./export.js";
import { iconsLoading } from "./uiicons.js";
import { HOVER_OUTLINE } from "./colors.js";

export const link = new Link();
const commands = new Commands();
const keys = new Keys(commands);
let settings = {};
const pending = new Map();   // key -> {value}: set here, not yet back from the engine

// Settings from the engine, with the ones this screen set and the engine hasn't
// answered yet kept as set here.
function withPending(got) {
  const out = Object.assign({}, got);
  for (const [key, mine] of [...pending]) {
    if (JSON.stringify(got[key]) === mine.value) pending.delete(key);
    else out[key] = JSON.parse(mine.value);
  }
  return out;
}
const app = document.getElementById("app");
const frame = new Frame(app, {
  link, commands, ask: (op, args) => ask(op, args),
  keyLabel: (cid) => keys.label(cid), menuKey: (cid) => keys.label(cid, true),
  settings: () => settings,
  setSetting: (key, value) => {
    settings = Object.assign({}, settings, { [key]: value });
    // Kept as set here until the engine says so too: settings it sends meanwhile, from
    // before this one, don't take it back.
    const mine = { value: JSON.stringify(value) };
    pending.set(key, mine);
    link.request("setting", { key, value }).then((r) => {
      if (r && !r.ok && pending.get(key) === mine) pending.delete(key);
    }).catch(() => {});
  },
});
// What a pop-out is given (14.11). Its separate window gets the main window's keys,
// modifier keys, tooltips and menus.
frame.popCtx = {
  frame, settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v),
  note: (text) => frame.flash(text), all: () => [...frame.popouts.values()],
  mode: () => frame.mode || "paint",
  watch: (win) => {
    guard.start(win);
    mods.watch(win);
    frame.tips.watch(win);
    frame.menubar.watch(win);
  },
};
commands.currentTool = () => frame.tool;
dialogTips(frame.tips);   // the windows' buttons have tooltips, as today (14.05)
const dialogOpen = () => !!document.querySelector(".hx-shade");
let windows = null;
const guard = new Guard((e, typing) => {
  if (frame.menubar.isOpen()) {   // an open menu takes the keys
    frame.menubar.key(e);
    return;
  }
  if (dialogOpen()) return;       // so does a question
  if (e.target && e.target.hxKey && e.target.hxKey(e)) {
    e.preventDefault();
    return;
  }
  if (e.key === "Escape" && !e.ctrlKey && !e.altKey && !e.shiftKey && !e.metaKey
      && windows && windows.closeTop()) {
    e.preventDefault();
    return;
  }
  // F10 opens the first menu, as Tk does today, unless the person gave F10 a command
  // (Southpaw's Showcase mode is F10).
  if (!typing && e.key === "F10" && !e.ctrlKey && !e.altKey && !e.shiftKey && !e.metaKey
      && !keys.lookup(specOf(e), frame.tool)) {
    frame.menubar.openTop(0, true);
    return;
  }
  keys.handle(e, typing);
});
const appWindow = new AppWindow(link, { messageBox });
// What needs Pillow offers to install it, then goes on (14b): one offer for every window.
const pillow = new PillowOffer(link);
const needPillow = (question, then) => pillow.need(question, then);
const map = new MapView(frame.mapHost, { link });
const hover = new HoverWindow({
  frame, link, map, settings: () => settings,
  setSetting: (k, v) => frame.setSetting(k, v),
  flash: (text) => frame.flash(text),
  onGo: (r) => {
    if (!r) return;
    if (r.value && r.value.note) note(r.value.note);
    if (r.value && r.value.center) map.centerOn(r.value.center[0], r.value.center[1]);
  },
});
map.hoverHeld = () => !!document.querySelector(".hx-float.hx-dragging, .hx-divider.hx-dragging");
frame.onReset = () => {
  hover.reset();
  for (const sec of sections()) sec.place();
};
const select = new SelectTool({
  map, link,
  onChange: () => {
    selected = select.sel.hexes.size;
    statusRight();
    hover.refresh();   // the distance from the selected hex
    if (select.overlays.range) refreshRange();
    refreshDetails();   // Hex details follows the selection (14.07)
    if (modes.mode === "showcase") modes.selectionChanged();   // a new selection brings the card back
    if (windows) windows.notifyMap({ selection: true }, "selection");
  },
});
// The marks, bottom first: the selection, the line from it, the hover outline, the box.
map.marks.splice(1, 0, (g) => select.drawLine(g));
map.onLeftDown = (e, x, y) => {
  // The picked image's handles first (14.01, Gemini's piece): a press on one is theirs.
  if (imagePiece && imagePiece.press && imagePiece.press(e, x, y)) return;
  if (frame.tool === "select" || modes.mode === "showcase") select.down(e, x, y);   // Showcase only selects
  else if (frame.tool === "paint") swatches.down(e, x, y);
  else if (frame.tool === "stamp") iconTool.down(e, x, y);
  else if (frame.tool === "move") moveTool.down(e, x, y);
  else if (frame.tool === "path") routeTool.down(e, x, y);
  else if (frame.tool === "erase") eraseTool.down(e, x, y);
  else if (frame.tool === "link") portalTool.down(e, x, y);
  else if (frame.tool === "token") tokenTool.down(e, x, y);
};
// A plain Select double-click on a hex opens it in a window (map_view._on_double, 14.08).
// On the picked image's picture it is the image's, with any tool (its crop mode, 14b).
map.el.addEventListener("dblclick", (e) => {
  const r = map.el.getBoundingClientRect();
  const x = e.clientX - r.left, y = e.clientY - r.top;
  if (!map.frozen && imagePiece && imagePiece.double(x, y)) return;
  if (frame.tool !== "select" || e.shiftKey || e.ctrlKey || e.metaKey || e.altKey) return;
  const h = map.hexAt(x, y);
  if (!map.has(h[0], h[1])) return;
  if (!select.sel.has(h)) {   // the first click of the two may have taken it off
    link.request("select", { how: "set", hexes: [h], anchor: h }).then((res) => {
      if (res && res.ok && res.value) select.load(res.value);
    }).catch(() => {});
  }
  openDetailsWindow([h]);
});
// With Erase, Alt picks what to erase: Alt+click doesn't dive (10.09).
map.altPicks = () => frame.tool === "erase";
map.onShiftWheel = (dir) => {
  if (frame.tool === "paint") swatches.step(dir);
  else if (frame.tool === "stamp") iconTool.step(dir);
  else if (frame.tool === "path") routeTool.step(dir);
};
// The pointer over the map (13.04): the route under it lights up; the Portal Tool's line
// follows it (13.06).
map.onPointer = () => {
  routeTool.hover();
  portalTool.pointer();
};
// A right-click without a drag (a right-drag pans): the Route Tool's menu on a route.
map.onRightClick = (e, x, y) => {
  if (frame.tool === "path") routeTool.menu(e, x, y);
  else if (frame.tool === "token") tokenTool.menu(e, x, y);
};
// The modifier keys held (13.01): the hover outline changes at once as they go down and up.
const mods = new ModKeys();
mods.on(() => map.marksChanged());
const accent = () => getComputedStyle(document.documentElement).getPropertyValue("--hx-accent").trim();

// ------------------------------------------------------------ Gemini's pieces (14.01)
// Find, and image layers' handles and crop mode, are Gemini's (Stage 14b): find.js and
// imagehandles.js fill what is made here; what each gets is in
// ai-docs/planning/stage-14-gemini.md. Each piece shows once its module says BUILT (only
// what works shows). Their modules start at the end of this file (startPieces).
const FIND_WIDTH = 370;   // the old screen's column over the map (overlay_column.WIDTH)
// The Find bar: a floating panel over the map, at the top right as today, shown in
// Annotate and Showcase (14.09) while Find is open; `showFindBar` (tests too). Once open
// it stays open from mode to mode until it is closed.
const findBar = new Floater(frame, "find", "Find", {
  width: FIND_WIDTH, place: new Spot(MARGIN, MARGIN, "right", "top"),
  onClose: () => showFindBar(false), onStash: () => frame.stash.stash("find") });
findBar.onMoved = () => modes.findBarChanged();
new ResizeObserver(() => modes.findBarChanged()).observe(findBar.el);   // shown, hidden, or its results
let findBarWanted = false;
let findBarAnyMode = false;   // the test hook shows it in Paint too (14.01)
function showFindBar(on, anyMode = findBarAnyMode) {
  findBarWanted = !!on;
  findBarAnyMode = !!anyMode;
  // Over the map in Annotate and Showcase (14.09); Paint has the Find section.
  const over = (frame.mode || "paint") !== "paint" || findBarAnyMode;
  if (findBarWanted && over && find.BUILT && !frame.stash.isStashed("find")) findBar.show();
  else findBar.hide();
}
// The left panel's Find section: first in the default order and stashed at first
// (panel_layout.py), as today. Made only once Find is built (tests can make it).
let findSection = null;
function makeFindSection() {
  if (!findSection) {
    findSection = new Section(frame, "Find", "find", {
      settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v) });
    frame.stash.add("find", "Find", "find", () => findBar.hide(), () => showFindBar(findBarWanted),
      ["annotate", "showcase"]);
    findSection.place();
    frame.orderSections();
  }
  return findSection;
}
if (find.BUILT) makeFindSection();
// The box under the Layers section's list for the picked image's controls (14.03 puts
// it in place), and the picked image (the Layers rows pick one, or none).
const imageBox = document.createElement("div");
imageBox.className = "hx-image-box";
let pickedImage = null;
let findPiece = null, imagePiece = null;
function pickImage(id) {
  pickedImage = id || null;
  if (imagePiece && imagePiece.pick) imagePiece.pick(pickedImage);
  if (layersSection) layersSection.render();
}
// The left panel's Layers and Scales sections (14.03): their rows come from the engine.
const panelCtx = { frame, ask: (op, args) => ask(op, args), commands, settings: () => settings };
const layersSection = new LayersSection(Object.assign({}, panelCtx, {
  pickImage: (id) => pickImage(id), picked: () => pickedImage, imageBox,
  importBuilt: () => imageHandles.BUILT }));
const scalesSection = new ScalesSection(panelCtx);
// View and Grid (14.04).
const viewSection = new ViewSection(Object.assign({}, panelCtx, { map }));
const gridSection = new GridSection(Object.assign({}, panelCtx, { map }));
// The tag piece (14.05): the tag tree, its buttons and windows, for the Tags and Tag
// priority sections and every checklist (Hex details, Link icon to tag...).
const editorCtx = () => ({
  frame, windows, ask: (op, args) => ask(op, args), iconLayer: icons,
  tagPiece, needPillow,
});
const tagPiece = new TagPiece({ frame, ask: (op, args) => ask(op, args), note: (t) => note(t),
  iconLayer: () => icons, emptyColor: () => (theme && theme.empty) || "#262b35", needPillow,
  editTagIcon: (opts) => openModalIconEditor(editorCtx(), "editor.open_value", opts) });
const tagsSection = new TagsSection(Object.assign({}, panelCtx, { note: (t) => note(t) }), tagPiece);
const prioritySection = new PrioritySection(Object.assign({}, panelCtx, { note: (t) => note(t) }), tagPiece);
// What the pieces hear of the engine: each snapshot and change.
const pieceListeners = [];
const tellPieces = (m, kind) => {
  for (const fn of pieceListeners) {
    try { fn(m, kind); } catch (err) { console.error(err); }
  }
};
// Select a hex and center the map on it (the old screen's go_to_hex).
function goToHex(h) {
  return link.request("select", { how: "set", hexes: [h], anchor: h }).then((r) => {
    if (r && r.ok && r.value) select.load(r.value);
    map.centerOn(h[0], h[1]);
    return r;
  }).catch(() => {});
}

// The left panel's "Overlays on selected hex" (Neighbors and Line to cursor; Range comes
// later), as the old screen's section (stashed at first, as there).
const overlays = new Section(frame, "Overlays on selected hex", "overlays", {
  settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v) });
const OVERLAY_TIPS = { neighbors: "Outline the six hexes around the selected hex",
  line: "Draw the hexes in a line from the selected hex to the pointer" };
for (const [key, color, text] of [["neighbors", "#4fd1c5", "Neighbors"], ["line", "#ff7a7a", "Line to cursor"]]) {
  const row = document.createElement("div");
  row.className = "hx-overlay-row";
  const box = frame.checkbox(text, () => {
    select.overlays[key] = !select.overlays[key];
    box.set(select.overlays[key]);
    map.marksChanged();
  });
  box.el.dataset.overlay = key;
  frame.tips.add(box.el, OVERLAY_TIPS[key]);
  row.append(legendHex(color), box.el);
  overlays.body.appendChild(row);
}
// Range (14.04): shades the hexes within reach of the selected hex, by steps or by the
// movement points spent entering them; the engine finds them ("range.reach").
const range = { radius: 2, movement: false };
{
  const row = document.createElement("div");
  row.className = "hx-overlay-row";
  const box = frame.checkbox("Range", () => {
    select.overlays.range = !select.overlays.range;
    box.set(select.overlays.range);
    refreshRange();
  });
  box.el.dataset.overlay = "range";
  frame.tips.add(box.el, "Shade the hexes within reach of the selected hex");
  const reach = document.createElement("input");
  reach.type = "number";
  reach.className = "hx-entry hx-number hx-range-radius";
  reach.min = "1";
  reach.max = "30";
  reach.value = String(range.radius);
  reach.addEventListener("change", () => {
    const v = Math.round(Number(reach.value));
    range.radius = Number.isFinite(v) ? Math.max(1, Math.min(30, v)) : range.radius;
    reach.value = String(range.radius);
    refreshRange();
    refreshDetails();   // Hex details' "in range" line
  });
  frame.tips.add(reach, "How far Range reaches");
  row.append(legendHex("#a78bfa"), box.el, reach);
  const how = document.createElement("select");
  how.className = "hx-select hx-range-mode";
  for (const v of ["Steps", "By movement"]) how.appendChild(new Option(v, v));
  how.addEventListener("change", () => {
    range.movement = how.value === "By movement";
    refreshRange();
  });
  frame.tips.add(how, "Range counts steps, or the movement points spent entering hexes");
  const row2 = document.createElement("div");
  row2.className = "hx-overlay-row hx-range-row";
  row2.appendChild(how);
  overlays.body.append(row, row2);
}
// The hexes in Range again when the anchor, how far or how it counts change (and with the
// map: refreshRange(true)).
function refreshRange(force = false) {
  const anchor = select.anchorShown();
  if (!select.overlays.range || !anchor) {
    select.rangeKey = null;
    map.marksChanged();
    return;
  }
  const key = JSON.stringify([anchor, range.radius, range.movement]);
  if (!force && key === select.rangeKey) return;
  select.rangeKey = key;
  link.request("range.reach", { h: anchor, radius: range.radius, movement: range.movement }).then((r) => {
    if (r && r.ok && select.rangeKey === key) {
      select.rangeHexes = r.value.hexes;
      map.marksChanged();
    }
  }).catch(() => {});
}
// Hex details (14.07): the right panel's follows the selection; every Hex details on
// screen shares one order of sections and one set of folds.
const detailsForms = new Set();
const detailsCtx = { frame, ask: (op, args) => ask(op, args), tagPiece, settings: () => settings,
  view: () => ({ style: map.coordMode, radius: range.radius, stampKeys: keys.label("tool.stamp") }),
  selection: () => ({ hexes: [...select.sel.hexes.values()], anchor: select.sel.anchor }),
  note: (t) => note(t), forms: detailsForms };
// Open in window (14.08): one window at a time; opening it again shows the new hexes.
let detailsWindow = null;
function openDetailsWindow(hexes) {
  // Showcase is read-only: its card shows the hexes, not this window (app.open_details_window).
  if (modes.mode === "showcase") return null;
  if (detailsWindow) detailsWindow.retarget(hexes);
  else {
    detailsWindow = new DetailsWindow(detailsCtx, hexes);
    detailsWindow.onClose = () => { detailsWindow = null; };
  }
  return detailsWindow;
}
Object.assign(detailsCtx, {
  openWindow: (hexes) => openDetailsWindow(hexes),
  wentTo: (v) => map.centerOn(v.center[0], v.center[1]),
  emptyColor: () => (theme && theme.empty) || "#262b35",
  defaultMarker: () => portalTool.chooseMarker(),
  markerWindow: (w) => markerWindow({ link, iconLayer: icons, menus: frame.menubar,
    emptyColor: () => (theme && theme.empty) || "#262b35" }, w),
  openIconEditor: (h) => openIconEditor(editorCtx(), "editor.open_hex", { h }),
});
windows = new WindowManager(frame);
const details = new DetailsForm(detailsCtx);
// Annotate's floating toolbar (14.10), made once the tools' rows are.
let annotateBar = null;
// The modes (14.09): the layout, the panels over the map, Showcase's card.
const modes = new ModeScreen({ frame, link, map, ask: (op, args) => ask(op, args), note: (t) => note(t),
  settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v),
  selection: detailsCtx.selection, detailsCtx, findBar,
  findShown: () => showFindBar(findBarWanted),
  goPortal: (end) => link.request("portal.go", { end }).then((r) => {
    if (r && r.value && r.value.note) note(r.value.note);
    if (r && r.value && r.value.center) map.centerOn(r.value.center[0], r.value.center[1]);
  }).catch(() => {}),
  openAttachment: (target) => ask("details.open", { target }).then((r) => {
    if (r && r.ok && r.value && r.value.tell) tellBox(r.value.tell.title, r.value.tell.text);
  }),
  routeSample: (r) => routeSample(r, 16),
  leaveShowcase: () => clearSelection(),
  leaving: async (nextMode) => {
    if (nextMode !== "paint" && windows && windows.get("rules")) {
      if (!(await windows.get("rules").requestClose())) return false;
    }
    if (imagePiece) imagePiece.leaving();
    return true;
  },
  placed: () => { if (annotateBar) annotateBar.sync(); },
  onMode: (mode) => {
    // A search that is already highlighting hexes keeps its bar open (OverlayPanels.set_mode).
    if (mode !== "paint" && findPiece && findPiece.active()) showFindBar(true);
    if (imagePiece) imagePiece.modeChanged(mode);   // its handles show in Paint only
    if (annotateBar) annotateBar.setMode(mode);
    for (const p of frame.popouts.values()) p.refresh();   // pop-outs are Paint's (7.28)
    windows.setMode(mode);
    // Showcase allows no editing window, so hex details' window closes (app._close_windows).
    if (mode === "showcase" && detailsWindow) detailsWindow.close();
    hover.place();
    for (const sec of sections()) sec.place();
    frame.stash.refresh();
    if (mode !== "paint" && frame.tool !== "select" && mode === "showcase") frame.setTool("select");
  },
});
frame.onMode = (mode) => modes.set(mode);
frame.right.body.appendChild(details.el);
// Hex details pops out of the right panel (14.11): the panel goes while it is out. It
// starts wide enough to show the notes at the side (8.06) and reaches down the map.
const detailsPop = new PopOut(frame.popCtx, "details", "Hex details", {
  content: details.el, tall: true, stashKey: "details",
  undock: () => {
    frame.detailsOut = true;
    frame.placeRight();
  },
  dock: () => {
    frame.right.body.appendChild(details.el);
    frame.detailsOut = false;
    frame.placeRight();
    details.refresh();
  },
  width: () => Math.max(frame.right.width(), 600),
});
frame.popouts.set("details", detailsPop);
const detailsStashed = () => {
  modes.place();
  detailsPop.refresh();   // stashed where it is, out or in
};
frame.stash.add("details", "Hex details", "details", detailsStashed, detailsStashed,
  ["paint", "annotate"]);
function refreshDetails() {
  for (const f of detailsForms) f.refresh();
}
map.on("view", () => {   // the coordinate style names the hex
  if (detailsCtx.lastStyle !== map.coordMode) {
    detailsCtx.lastStyle = map.coordMode;
    refreshDetails();
  }
});

// The left panel's sections, for their folds and stashes.
const sections = () => [overlays, layersSection.section, scalesSection.section,
  viewSection.section, gridSection.section, iconsSection.section, tagsSection.section,
  prioritySection.section,
  ...(findSection ? [findSection] : [])];
// Dragging a section's header moves it up or down the left panel (7.26): the order kept
// ("section_order") names every section, stashed and popped-out ones too.
dragReorder(frame.left.body, {
  rows: () => [...frame.left.body.querySelectorAll(":scope > [data-section]:not(.hx-hidden)")],
  handle: ".hx-section-head",
  onClick: (title) => {
    const sec = sections().find((x) => x.title === title);
    if (sec) sec.toggle();
  },
  onDrop: (title, to) => moveSection(title, to),
});
function moveSection(title, to) {
  const shown = [...frame.left.body.querySelectorAll(":scope > [data-section]:not(.hx-hidden)")]
    .map((e) => e.dataset.section).filter((t) => t !== title);
  const saved = Array.isArray(settings.section_order) ? settings.section_order : [];
  const order = [...saved, ...sections().map((x) => x.title).filter((t) => !saved.includes(t))]
    .filter((t) => t !== title);
  let at = order.length;
  if (to < shown.length) at = order.indexOf(shown[to]);
  else if (shown.length) at = order.indexOf(shown[shown.length - 1]) + 1;
  order.splice(at, 0, title);
  frame.setSetting("section_order", order);
  frame.orderSections();
}
// The pop-outs kept, back at the start (app._restore_popouts): one whose panel is stashed
// is forgotten.
function restorePopouts() {
  const pops = [...sections().map((x) => [x.key, () => x.popOut()]), ["details", () => detailsPop]];
  for (const [key, get] of pops) {
    const saved = (settings.popouts || {})[key];
    const kind = saved && saved.kind;
    if (kind !== "float" && kind !== "window") continue;
    if (frame.stash.isStashed(key)) get().forget();
    else get().pop(kind);
  }
}
function loadPanels(p) {
  if (p) {
    layersSection.load(p.layers);
    scalesSection.load(p.scales);
    gridSection.load(p.grid);
  }
  viewSection.refresh();
}
const icons = new IconLayer(map);
// The preview card on the tools' strips (13.07): one piece, every strip.
const card = new PreviewCard({ settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v) });
const swatches = new SwatchTool({
  frame, link, map, iconLayer: icons, card, ask: (op, args) => ask(op, args),
  themeId: () => (theme ? theme.id : ""), note: (t) => note(t),
  editPalettes: () => commands.run("edit.palettes"),
  openSwatchDraft: (paletteId, fill, onDone) => openIconEditor(editorCtx(),
    "editor.open_swatch_draft", { paletteId, fill }, { onDone }),
  openPaletteIconDraft: (paletteId, draft, onDone) => openIconEditor(editorCtx(),
    "editor.open_palette_icon_draft", { paletteId, draft }, { onDone }),
  openPaletteIcon: (paletteId, iconId) => openIconEditor(editorCtx(),
    "editor.open_palette_icon", { paletteId, iconId }),
});
const iconTool = new IconTool({
  frame, link, map, iconLayer: icons, card, emptyColor: () => (theme && theme.empty) || "#262b35",
  ask: (op, args) => ask(op, args),
  themeId: () => (theme ? theme.id : ""), note: (t) => note(t), mods, accent,
  editIconPalettes: () => commands.run("edit.icon_palettes"),
  openPaletteIcon: (paletteId, iconId) => openIconEditor(editorCtx(),
    "editor.open_palette_icon", { paletteId, iconId }),
  openPaletteIconDraft: (paletteId, draft, onDone) => openIconEditor(editorCtx(),
    "editor.open_palette_icon_draft", { paletteId, draft }, { onDone }),
});
// The left panel's Icons section (14.06): the Icon Tool's icon, Stamp at the hex center,
// and Link icon to tag with the tag piece's checklist.
const iconsSection = new IconsSection({ frame, settings: () => settings, ask: (op, args) => ask(op, args),
  iconTool, iconLayer: icons, tagPiece, keyLabel: (cid) => keys.label(cid) });
const moveTool = new MoveTool({
  frame, link, map, ask: (op, args) => ask(op, args), note: (t) => note(t), mods, accent,
  emptyColor: () => (theme && theme.empty) || "#262b35",
});
const routeTool = new RouteTool({
  frame, link, map, card, emptyColor: () => (theme && theme.empty) || "#262b35",
  ask: (op, args) => ask(op, args), note: (t) => note(t), accent,
  themeId: () => (theme ? theme.id : ""),
  inPaint: () => modes.mode === "paint",
  editRoutePalettes: () => commands.run("edit.path_styles"),
  newStyle: (pid) => newRouteStyle(routePalCtx(), pid),
  editStyle: (sid) => editRouteStyle(routePalCtx(), sid),
  renameStyle: (sid, name) => renameRouteStyle(routePalCtx(), sid, name),
  deleteStyle: (sid) => deleteRouteStyle(routePalCtx(), sid),
});
const eraseTool = new EraseTool({
  frame, link, map, mods, routeTool, ask: (op, args) => ask(op, args), note: (t) => note(t),
});
const portalTool = new PortalTool({
  frame, link, map, iconLayer: icons, ask: (op, args) => ask(op, args), note: (t) => note(t),
  accent, emptyColor: () => (theme && theme.empty) || "#262b35",
});
annotateBar = new AnnotateToolbar({
  frame, commands, settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v),
  findBuilt: () => !!find.BUILT, iconTool,
  detailsShown: () => modes.annotateDetails() && !frame.stash.isStashed("details"),
  showDetails: (on) => modes.showDetails(on),
  onCenter: () => iconsSection.syncCenter(),
});
annotateBar.setMode(modes.mode);
iconsSection.onCenter = () => annotateBar.syncCenter();
// The lit route (13.04): white with the Route Tool; the erase salmon with Erase and Alt.
routeTool.lightColor = () => {
  if (frame.tool === "path") return LIT;
  if (frame.tool === "erase") return eraseTool.lightColor();
  return null;
};
// The hover outline (hover inventory item 1): white with Select; the paint's color with
// the Swatch Tool; the accent with the Icon Tool (the erase salmon with Shift held);
// Erase's by the keys held (none with Alt alone: the route lights instead).
hover.outlineColor = () => {
  if (frame.tool === "paint") return swatches.outlineColor() || HOVER_OUTLINE;
  if (frame.tool === "stamp") return iconTool.outlineColor();
  if (frame.tool === "erase") return eraseTool.outlineColor();
  return HOVER_OUTLINE;
};
frame.on("tool", () => {
  map.marksChanged();
  routeTool.hover();   // the light goes with the tool, or comes with it
  if (frame.tool !== "link") portalTool.cancel();   // the first hex goes with its tool
});
const routes = new RouteLayer(map, link);
const images = new ImageLayer(map);
const tokens = new TokenLayer(map, icons);
const tokenTool = new TokenTool({
  frame, link, map, tokens, icons, ask: (op, args) => ask(op, args), needPillow,
});
map.reachOf = () => Math.max(icons.reach, tokens.reach());
let snapshots = 0;
let mapInfo = null;
let selected = 0;
let themes = [];      // View > Theme's choices (12.13)
let theme = null;
let playerViewOpen = false;
let playerViewLocked = false;
let onlineInstalled = false;
let playerViewPopup = null;

function statusRight() {
  frame.statusRight(map.size, selected);
}
map.on("view", statusRight);

function settingsChanged(old) {
  const s = settings;
  const differ = (k) => JSON.stringify(old[k]) !== JSON.stringify(s[k]);
  if (["left_width", "screen_left_collapsed", "stashed", "right_width", "right_collapsed"].some(differ)) {
    frame.applyPanels();
  }
  if (["details_sections", "details_split", "details_more"].some(differ)) {
    for (const f of detailsForms) {
      f.applyLayout();
      f.render();
    }
  }
  if (differ("section_order")) frame.orderSections();
  if (["hover_docked", "hover_folds", "hover_position", "collapsed_sections", "stashed"].some(differ)) {
    hover.place();
    for (const sec of sections()) sec.place();
  }
  if (["other_routes", "other_portals", "folded_descriptions"].some(differ)) layersSection.render();
  if (differ("folded_descriptions")) scalesSection.load(scalesSection.data);
  if (["gaps", "images_other_scales"].some(differ)) viewSection.refresh();
  if (differ("auto_expand") && gridSection.data) gridSection.load(gridSection.data);
  if (["hover_crossing", "hover_bordering", "hover_endpoints"].some(differ)) hover.refresh();
  if (differ("floating")) {
    for (const f of frame.floaters) {
      if (!f.drag) {
        f.readSpot();
        f.layout();
      }
    }
  }
  windows.notifySettings(settings, old);
}

link.on("snapshot", (m) => {
  snapshots += 1;
  mapInfo = m.map;
  const old = settings;
  settings = withPending(m.settings || {});
  theme = m.theme;
  themes = m.themes || [];
  applyTheme(m.theme);
  keys.load(m.keys);
  frame.mapInfo(m.map);
  annotateBar.sync();
  frame.snapshot(m);
  if (m.layoutDefaults) frame.layoutDefaults = m.layoutDefaults;
  select.load({ hexes: m.view.selection || [], anchor: m.view.anchor || null });
  if (snapshots === 1) {
    frame.applyPanels();
    frame.orderSections();
    for (const f of frame.floaters) f.readSpot();   // the places kept (made before settings came)
    annotateBar.load();
    hover.start();
    for (const sec of sections()) sec.place();
    restorePopouts();
  } else {
    settingsChanged(old);
  }
  map.updateHover();   // another sheet: the pointer is over another hex (or none)
  hover.refresh();
  // The map given at the start couldn't be read, or is from a newer Hexplore (12.11).
  for (const [title, text] of m.notices || []) tellBox(title, text);
  icons.load(m);
  swatches.chips.clear();   // a new icon table: the chips are drawn again
  swatches.load(m.strip, m.paint || null);
  iconTool.chips.clear();
  iconTool.load(m.iconStrip);
  iconsSection.load(m.iconStrip);
  frame.setHints(m.hints);
  moveTool.setIdle(m.moveIdle);
  routeTool.chips.clear();
  routeTool.load(m.routeStrip);
  eraseTool.load(m.eraseRow);
  portalTool.load(m.portalRow);
  images.load(m.images);
  map.load(m);
  routes.load(m.routes);
  routes.loadOthers(m.others);
  icons.others = m.others || [];
  tokens.load(m.tokens);
  routeTool.routesChanged();
  statusRight();
  loadPanels(m.panels);
  tagPiece.load(m.tags);
  if (m.modeRules) modeRules = m.modeRules;
  if (m.mode) modes.apply(m.mode);
  frame.onHold = () => ask("hold", { on: !frame.holdOn });
  frame.onRelease = () => ask("hold.release", {});
  if (m.hold) frame.applyHold(m.hold);
  if (typeof m.onlineInstalled === "boolean") onlineInstalled = m.onlineInstalled;
  if (m.addons) loadAddons(m.addons);
  if (m.playerView) {
    playerViewOpen = !!m.playerView.open;
    playerViewLocked = !!m.playerView.locked;
  }
  refreshDetails();
  windows.notifyMap(m, "snapshot");
  tellPieces(m, "snapshot");
});
link.on("change", (m) => {
  if (m.map) {
    mapInfo = m.map;
    frame.mapInfo(m.map);
    annotateBar.sync();
  }
  if (m.settings) {
    const old = settings;
    settings = withPending(m.settings);
    settingsChanged(old);
  }
  if (m.selection) select.load(m.selection);   // the engine changed it (B, a portal...)
  if (m.themes) themes = m.themes;
  if (m.theme) {   // another theme: every part of the screen recolors at once (12.13)
    theme = m.theme;
    applyTheme(m.theme);
    map.setTheme(m.theme);
  }
  if (m.theme || m.themes) windows.notifyTheme(theme);
  if (m.keys) {
    keys.load(m.keys);
    iconsSection.load(iconTool.strip);
    windows.notifyKeys(m.keys);
  }
  if (m.icons) icons.add(m.icons);
  if (m.strip || m.paint !== undefined) {
    swatches.load(m.strip || null, m.paint !== undefined ? m.paint : undefined);
    map.marksChanged();   // the hover outline's color
  }
  if (m.iconStrip) iconTool.load(m.iconStrip);
  if (m.iconStrip || m.settings) iconsSection.load(iconTool.strip);   // its icon, its keys
  if (m.routeStrip) {
    if (m.theme) routeTool.chips.clear();
    routeTool.load(m.routeStrip);
  }
  if (m.eraseRow) eraseTool.load(m.eraseRow);
  if (m.portalRow) portalTool.load(m.portalRow);
  if (m.hints) frame.setHints(m.hints);
  if (m.images) {
    images.load(m.images);
    map.invalidateAll();
  }
  if (m.routes) {
    routes.load(m.routes);
    routeTool.routesChanged();
  }
  if (m.others) {
    routes.loadOthers(m.others);
    icons.others = m.others;
  }
  if (m.tokens) tokens.load(m.tokens);
  if (typeof m.workAlpha === "number" && m.workAlpha !== icons.workAlpha) {
    icons.workAlpha = m.workAlpha;   // the working Level's icons fade with it
    map.invalidateAll();
  }
  map.change(m);
  if (m.map) statusRight();
  if (m.looks || m.map || m.names) hover.refresh();   // the hex hovered may say something else now
  loadPanels(m.panels);
  if (m.tags) tagPiece.load(m.tags);
  if (m.mode) modes.apply(m.mode);
  if (m.hold) frame.applyHold(m.hold);
  if (typeof m.onlineInstalled === "boolean") onlineInstalled = m.onlineInstalled;
  if (m.playerView) {
    playerViewOpen = !!m.playerView.open;
    playerViewLocked = !!m.playerView.locked;
  }
  refreshDetails();   // what the hexes have may have changed
  if (modes.mode === "showcase") modes.refreshCard();
  if (select.overlays.range && (m.looks || m.map)) refreshRange(true);   // costs may have changed
  windows.notifyMap(m, "change");
  tellPieces(m, "change");
});

// ------------------------------------------------------------ commands (app.run_command)
const PAN_STEP = 60;
commands.add("view.fit", () => map.fitAll());
commands.add("view.zoom_in", () => map.zoomBy(1.2));
commands.add("view.zoom_out", () => map.zoomBy(1 / 1.2));
commands.add("view.labels", () => map.setLabels(!map.showLabels));
commands.add("view.gaps", () => {
  // V: hex borders on or off for the mode on screen, kept in the settings (9.16).
  const gaps = Object.assign({}, settings.gaps || {});
  gaps[map.mode] = !map.gaps;
  link.request("setting", { key: "gaps", value: gaps }).catch(() => {});
});
// View > Elevation Shading (12.06; the menu comes in 12.10, no key as today).
commands.add("view.elevation_shading", () => {
  link.request("setting", { key: "elevation_shading", value: !settings.elevation_shading })
    .catch(() => {});
});
// Levels and Scales (12.08): the engine changes the sheet on screen; a snapshot follows.
let lastNote = null;
function ask(op, args = {}) {
  return link.request(op, args).then((r) => {
    if (r && r.value && r.value.note) note(r.value.note);
    if (r && !r.ok && r.error) note(r.error);
    return r;
  }).catch(() => {});
}
function note(text) {
  lastNote = text;
  frame.flash(text);   // in the status bar, as the old screen's flash_status
}
commands.add("level.down", () => ask("level.step", { delta: 1 }));
commands.add("level.up", () => ask("level.step", { delta: -1 }));
commands.add("level.ghost", () => ask("level.ghost"));
commands.add("scale.up", () => ask("scale.up"));
commands.add("scale.dive", () => ask("scale.dive"));
map.onDive = (h) => ask("scale.dive", { h });
commands.add("view.other_routes", () => toggleSetting("other_routes"));
commands.add("view.other_portals", () => toggleSetting("other_portals"));
commands.add("view.hover", () => hover.setShown(hover.stashed()));
for (const [kind] of ROUTE_KINDS) {
  commands.add(`view.hover_${kind}`, () => toggleSetting(`hover_${kind}`));
}
commands.add("tool.select", () => frame.setTool("select"));
commands.add("tool.paint", () => frame.setTool("paint"));
commands.add("tool.stamp", () => frame.setTool("stamp"));
commands.add("tool.move", () => frame.setTool("move"));
commands.add("tool.path", () => frame.setTool("path"));
commands.add("tool.erase", () => frame.setTool("erase"));
commands.add("tool.link", () => frame.setTool("link"));
commands.add("tool.token", () => frame.setTool("token"));
// Hold Space to freeze every hover effect (13.09): the key's press starts it, letting go
// of it ends it.
const freeze = new HoverFreeze({ keys, map, frame, card, tips: frame.tips, routeTool, hover });
commands.add(FREEZE, () => freeze.start());
commands.add("edit.undo", () => ask("undo").then((r) => {
  if (r && r.ok && r.value && r.value.note) note(r.value.note);
  if (r && !r.ok && r.error && windows.get("rules") && windows.get("rules").sayPending) {
    windows.get("rules").sayPending(r.error);
  }
  return r;
}));
commands.add("edit.redo", () => ask("redo").then((r) => {
  if (r && !r.ok && r.error && windows.get("rules") && windows.get("rules").sayPending) {
    windows.get("rules").sayPending(r.error);
  }
  return r;
}));
commands.add("edit.clear_selection", () => clearSelection());
commands.add("edit.shortcuts", () => {
  if (modes.mode === "showcase") {
    note("Showcase is view-only. Press Esc to leave it.");
    return;
  }
  openShortcuts({ windows, frame, ask: (op, args) => ask(op, args) });
});
commands.add("view.themes", () => openThemes({
  windows, frame, ask: (op, args) => ask(op, args), settings: () => settings,
}));
commands.add("edit.placeholder", () => openNaming({
  windows, frame, ask: (op, args) => ask(op, args),
  tagPiece, iconLayer: icons,
  anchor: () => select.sel.anchor,
  emptyColor: () => (theme && theme.empty) || "#262b35",
}));
commands.add("edit.rules", () => openRules({
  windows, frame, ask: (op, args) => ask(op, args),
  openRuleSyntax: () => helpMenu.openRuleSyntax(helpCtx),
}));
commands.add("edit.player_view", () => openPlayerView({
  windows, frame, ask: (op, args) => ask(op, args),
}));
commands.add("edit.palettes", () => openPalettes({
  windows, frame, ask: (op, args) => ask(op, args),
  tagPiece, needPillow,
  swatchChip: (it, size) => swatches.chip(it, size, false),
  currentColor: () => swatches.outlineColor(),
  openSwatchEditor: (paletteId, swatchId) => openIconEditor(editorCtx(), "editor.open_swatch", { paletteId, swatchId }),
  openSwatchDraft: (paletteId, fill, onDone) => openIconEditor(editorCtx(), "editor.open_swatch_draft", { paletteId, fill }, { onDone }),
}));
commands.add("edit.icon_palettes", () => openIconPalettes({
  windows, frame, ask: (op, args) => ask(op, args),
  addIcons: (defs) => icons.add(defs),
  onPicture: (fn) => icons.onPicture(fn),
  iconThumb: (it, size, active) => iconTool.thumb(it, size, active),
  openPaletteIcon: (paletteId, iconId) => openIconEditor(editorCtx(), "editor.open_palette_icon", { paletteId, iconId }),
  openPaletteIconDraft: (paletteId, draft, onDone) => openIconEditor(editorCtx(), "editor.open_palette_icon_draft", { paletteId, draft }, { onDone }),
}));
const routePalCtx = () => ({
  windows, frame, ask: (op, args) => ask(op, args),
  tagPiece,
  swatchChip: (fill, size) => swatches.chip({ kind: "color", fill, icons: [] }, size, false),
  emptyColor: () => (theme && theme.empty) || "#262b35",
});
commands.add("edit.path_styles", () => openRoutePalettes(routePalCtx()));
commands.add("file.new", () => newMap());
commands.add("file.open", () => openMap());
commands.add("file.save", () => saveMap(false));
commands.add("file.save_as", () => saveMap(true));
commands.add("file.export", () => openExportDialog({
  frame, map, ask: (op, args) => ask(op, args), note: (t) => note(t),
}));
commands.add("file.clear_player_layer", async () => {
  const yes = await messageBox(
    "Clear player layer",
    "Remove everything on the player layer (tokens, chat, exploration, and characters)?",
    [{ label: "Yes", value: true, main: true }, { label: "Cancel", value: false, cancel: true }],
    { plain: true },
  );
  if (yes) ask("player_layer.clear", {});
});
commands.add("view.auto_expand", () => {
  const on = !settings.auto_expand;
  frame.setSetting("auto_expand", on);
  frame.flash(on ? "Auto-expand is on: painting near the edge grows the map." : "Auto-expand is off.");
});

// ------------------------------------------------------------ File and Edit (12.11)
// The old screen's questions before losing changes (app.confirm_discard): true to go on.
let asking = false;
async function confirmDiscard() {
  const rwin = windows && windows.get("rules");
  if (rwin && !(await rwin.requestClose())) return false;
  if (!mapInfo || !mapInfo.dirty) return true;
  const answer = await askSaveChanges(mapInfo.name);
  if (answer === "save") return saveMap(false);
  return answer === "discard";
}

// One question at a time: a key pressed while one is open does nothing.
async function once(fn) {
  if (asking) return false;
  asking = true;
  try {
    return await fn();
  } finally {
    asking = false;
  }
}

function newMap() {
  return once(async () => {
    if (!(await confirmDiscard())) return;
    await ask("new");
    otherMap();
  });
}

function openMap() {
  return once(async () => {
    if (!(await confirmDiscard())) return;
    const r = await link.request("open", {}).catch(() => null);
    if (!r) return;
    if (!r.ok) {
      await tellBox("Open failed", r.error);
      return;
    }
    if (r.value) otherMap();   // one was picked
    if (r.value && r.value.notice) await tellBox("Newer map", r.value.notice);
  });
}

// Another map is open: the search made on the one before goes, as today.
function otherMap() {
  if (findPiece) findPiece.clear();
}

// File > Save (or Save As...): true when saved.
async function saveMap(as) {
  const r = await link.request("save", as ? { as: true } : {}).catch(() => null);
  if (!r) return false;
  if (!r.ok) {
    await tellBox("Save failed", r.error);
    return false;
  }
  const v = r.value || {};
  if (v.note) note(v.note);
  if (v.missing) {
    await tellBox("Missing photos", `${v.missing} photo(s) used in this map couldn't be found, ` +
      "so they weren't saved in it. Hexes using them show their average color.");
  }
  return !!v.saved;
}

function quit() {
  return once(async () => {
    if (!(await confirmDiscard())) return;
    await link.request("quit").catch(() => null);
    window.close();   // the engine stops once the window has gone
  });
}

// Edit > Clear Paint and the toolbar's button: asks first (8.04), unless the person
// said not to ask again.
function clearPaint() {
  if (heldBack("edit.clear_paint")) return Promise.resolve();
  return once(async () => {
    const skipped = Array.isArray(settings.dont_ask) ? settings.dont_ask : [];
    if (skipped.includes("clear_paint")) {
      await ask("clear_paint");
      return;
    }
    const got = await confirmBox("Clear Paint", "Clear all paint on this Level and Scale? You can undo this.",
      "Clear");
    if (got) await ask("clear_paint", { dont_ask: got.skip });
  });
}

// `picked`: Esc goes back from a picked image to the Level first; the menu only clears.
function clearSelection(picked = true) {
  // In Showcase, Esc leaves it, for the mode it was entered from (14.09).
  if (modes.mode === "showcase") {
    return ask("mode.leave_showcase").then((r) => {
      if (r && r.ok && r.value) modes.apply(r.value.mode);
    });
  }
  // Esc cancels a tool's gesture first (app.escape: a Move drag).
  if (moveTool.cancel() || routeTool.cancel() || eraseTool.cancel()
      || portalTool.cancel() || tokenTool.cancel()) return null;
  if (picked && pickedImage && modes.mode === "paint") {   // back to the working Level (app.escape)
    pickImage(null);
    return null;
  }
  select.clear();
  return ask("selection.clear");
}
frame.onClearPaint = clearPaint;
commands.add("view.pan_left", () => map.panBy(PAN_STEP, 0));
commands.add("view.pan_right", () => map.panBy(-PAN_STEP, 0));
commands.add("view.pan_up", () => map.panBy(0, PAN_STEP));
commands.add("view.pan_down", () => map.panBy(0, -PAN_STEP));

function togglePlayerViewWindow() {
  const want = !playerViewOpen;
  ask("player_view.window", { open: want }).then((r) => {
    if (!r || !r.ok || !r.value) return;
    if (want && !r.value.launched && r.value.url) {
      if (!playerViewPopup || playerViewPopup.closed) {
        playerViewPopup = window.open(r.value.url, "hexplore-player-view",
          "popup=yes,width=1024,height=700");
      } else {
        playerViewPopup.focus();
      }
    } else if (!want && playerViewPopup && !playerViewPopup.closed) {
      playerViewPopup.close();
      playerViewPopup = null;
    }
  });
}

function toggleLockPlayerView() {
  ask("player_view.lock", { locked: !playerViewLocked }).then((r) => {
    if (r && r.ok && r.value) playerViewLocked = !!r.value.locked;
  });
}

function toggleSetting(key) {
  frame.setSetting(key, !settings[key]);
}

// ------------------------------------------------------------ what a mode holds back (14.09)
// The engine's lists (the old screen's run_command, toggle_labels and clear_paint): a
// command the mode turns off doesn't run, and the engine says why.
let modeRules = { paintOnly: [], showcaseOff: [] };
function heldBack(cid) {
  const mode = modes.mode;
  if (mode === "paint") return false;
  const off = modeRules.paintOnly.includes(cid) || (mode === "showcase" && (
    modeRules.showcaseOff.includes(cid) || (cid.startsWith("tool.") && cid !== "tool.select")));
  if (off) ask("mode.refused", { cid });
  return off;
}
commands.gate = heldBack;
// Annotate keeps the menu bar but turns off what it leaves to Paint (_update_menus).
const inPaint = () => modes.mode === "paint";

// ------------------------------------------------------------ the menus (12.10 on)
const COORD_MODES = ["Axial", "Cube", "Offset"];
const run = (cid) => () => commands.run(cid);
const stepLabel = (word, key) => () => (mapInfo && mapInfo[key] ? `${word} ${mapInfo[key]}` : word);
frame.menubar.add("File", [
  { label: "New Map", cid: "file.new", run: run("file.new") },
  { label: "Open Map...", cid: "file.open", run: run("file.open") },
  { label: "Save", cid: "file.save", run: run("file.save") },
  { label: "Save As...", cid: "file.save_as", run: run("file.save_as") },
  { sep: true },
  { label: "Import Image...", cid: "file.import_image", shown: () => imageHandles.BUILT, enabled: inPaint,
    run: run("file.import_image") },
  { label: "Export Image...", cid: "file.export", run: run("file.export") },
  { label: "Clear Player Layer...", cid: "file.clear_player_layer", enabled: inPaint,
    run: run("file.clear_player_layer") },
  { sep: true },
  { label: "Quit", run: () => quit() },
]);
frame.menubar.add("Edit", [
  { label: stepLabel("Undo", "undo"), cid: "edit.undo", enabled: () => !!(mapInfo && mapInfo.undo),
    run: run("edit.undo") },
  { label: stepLabel("Redo", "redo"), cid: "edit.redo", enabled: () => !!(mapInfo && mapInfo.redo),
    run: run("edit.redo") },
  { sep: true },
  { label: "Clear Paint", enabled: inPaint, run: () => clearPaint() },
  { label: "Clear Selection", cid: "edit.clear_selection", run: () => clearSelection(false) },
  { sep: true },
  { label: "Palettes...", cid: "edit.palettes", enabled: inPaint, run: run("edit.palettes") },
  { label: "Icon Palettes...", cid: "edit.icon_palettes", enabled: inPaint, run: run("edit.icon_palettes") },
  // As today, enabled in Annotate too: opening it there says why it can't (its door refuses).
  { label: "Route Palettes...", cid: "edit.path_styles", run: run("edit.path_styles") },
  { label: "Placeholder Names...", cid: "edit.placeholder", enabled: inPaint, run: run("edit.placeholder") },
  { label: "Auto-tag Rules...", cid: "edit.rules", enabled: inPaint, run: run("edit.rules") },
  { label: "Players' View...", cid: "edit.player_view", enabled: inPaint, run: run("edit.player_view") },
  { label: "Find...", cid: "find.focus", shown: () => find.BUILT, run: run("find.focus") },
  { sep: true },
  { label: "Shortcuts...", cid: "edit.shortcuts", run: run("edit.shortcuts") },
]);
frame.menubar.add("View", [
  { label: "Fit Grid to Window", cid: "view.fit", run: run("view.fit") },
  { label: "Zoom In", cid: "view.zoom_in", run: run("view.zoom_in") },
  { label: "Zoom Out", cid: "view.zoom_out", run: run("view.zoom_out") },
  { sep: true },
  { label: "Coordinate Labels", cid: "view.labels", check: () => map.showLabels, enabled: inPaint,
    run: run("view.labels") },
  ...COORD_MODES.map((mode) => ({ label: `${mode} Coordinates`, radio: () => map.coordMode === mode,
    enabled: inPaint, run: () => map.setCoordMode(mode) })),
  { label: "Hex Borders", cid: "view.gaps", check: () => map.gaps, run: run("view.gaps") },
  { label: "Elevation Shading", check: () => !!settings.elevation_shading, run: run("view.elevation_shading") },
  { label: "Elevation Shading...", run: () => openShading({ windows, frame, settings: () => settings,
    ask: (op, args) => ask(op, args) }) },
  { label: "Show Images on Other Scales", check: () => !!settings.images_other_scales,
    run: () => toggleSetting("images_other_scales") },
  { label: "Routes from Other Levels", cid: "view.other_routes", check: () => !!settings.other_routes,
    run: run("view.other_routes") },
  { label: "Portals from Other Levels", cid: "view.other_portals", check: () => !!settings.other_portals,
    run: run("view.other_portals") },
  { sep: true },
  { label: "Left Panel", check: () => !frame.left.collapsed, enabled: inPaint,
    run: () => frame.showLeft(frame.left.collapsed) },
  { label: "Right Panel", check: () => frame.rightShown(), enabled: inPaint,
    run: () => frame.showRight(!frame.rightShown()) },
  { label: "Hover Window", cid: "view.hover", check: () => !hover.stashed(), run: run("view.hover") },
  { label: "Routes in the Hover Window", items: ROUTE_KINDS.map(([kind, label]) => ({
    label, cid: `view.hover_${kind}`, check: () => !!settings[`hover_${kind}`], run: run(`view.hover_${kind}`) })) },
  { label: "Show Other Levels", cid: "level.ghost", check: () => !!(mapInfo && mapInfo.others_shown),
    run: run("level.ghost") },
  { label: "Reset Panel Layout", enabled: inPaint, run: () => {
    frame.resetLayout();
    annotateBar.reset();
  } },
  { sep: true },
  { label: "Player View Window", check: () => playerViewOpen, run: () => togglePlayerViewWindow() },
  { label: "Lock Player View", check: () => playerViewLocked, run: () => toggleLockPlayerView() },
  { sep: true },
  { label: "Auto-expand Canvas", cid: "view.auto_expand", check: () => !!settings.auto_expand,
    run: run("view.auto_expand") },
  { sep: true },
  { label: "Theme", items: () => themeItems() },
]);
// Mode (14.09): Paint, Annotate and Showcase, then Next Mode and Previous Mode.
for (const [key] of [["paint"], ["annotate"], ["showcase"]]) {
  commands.add(`mode.${key}`, () => modes.set(key));
}
commands.add("mode.next", () => modes.step(1));
commands.add("mode.previous", () => modes.step(-1));
frame.menubar.add("Mode", [
  { label: "Paint", cid: "mode.paint", radio: () => modes.mode === "paint", run: run("mode.paint") },
  { label: "Annotate", cid: "mode.annotate", radio: () => modes.mode === "annotate", run: run("mode.annotate") },
  { label: "Showcase", cid: "mode.showcase", radio: () => modes.mode === "showcase", run: run("mode.showcase") },
  { sep: true },
  { label: "Next Mode", cid: "mode.next", run: run("mode.next") },
  { label: "Previous Mode", cid: "mode.previous", run: run("mode.previous") },
]);
const helpCtx = { windows, ask: (op, args) => ask(op, args), needPillow };
frame.menubar.add("Help", [
  { label: "Controls", run: () => helpMenu.openControls(helpCtx) },
  { label: "Auto-tag Rule Syntax", run: () => helpMenu.openRuleSyntax(helpCtx) },
  { label: "Install Pillow...", run: () => helpMenu.installPillow(helpCtx) },
  { label: "Install Online Play...", shown: () => !onlineInstalled,
    run: () => helpMenu.installOnline(helpCtx) },
  { label: "Remove Online Play...", shown: () => onlineInstalled,
    run: () => helpMenu.removeOnline(helpCtx) },
  { label: "Show Warnings Again", run: () => helpMenu.showWarningsAgain(helpCtx) },
  { sep: true },
  { label: "About", run: () => helpMenu.showAbout(helpCtx) },
]);

// View > Theme (12.13): a "Dark" heading over the dark themes (the built-ins in their
// order, then the user's own dark ones after a line), a line, and a "Light" heading over
// the light ones the same way. The headings are labels, not choices.
function themeItems() {
  const out = [];
  const pick = (t) => ({ label: t.name, radio: () => !!theme && theme.id === t.id,
    run: () => frame.setSetting("theme", t.id) });
  for (const [light, heading] of [[false, "Dark"], [true, "Light"]]) {
    if (light) out.push({ sep: true });
    out.push({ heading });
    const group = themes.filter((t) => t.light === light);
    const own = group.filter((t) => !t.builtin);
    for (const t of group.filter((t) => t.builtin)) out.push(pick(t));
    if (own.length) out.push({ sep: true });
    for (const t of own) out.push(pick(t));
  }
  out.push({ sep: true }, { label: "Edit Themes...", run: () => commands.run("view.themes") });
  return out;
}

// Gemini's pieces start (14.01): each gets what ai-docs/planning/stage-14-gemini.md lists.
function startPieces() {
  const shared = {
    link, ask: (op, args) => ask(op, args), note: (t) => note(t), map, frame, tips: frame.tips,
    settings: () => settings, setSetting: (k, v) => frame.setSetting(k, v),
    theme: () => theme, mapInfo: () => mapInfo,
    onChange: (fn) => pieceListeners.push(fn),
  };
  if (find.BUILT) {
    findPiece = find.start(Object.assign({}, shared, {
      section: makeFindSection(), bar: findBar,
      setFind: (opts) => map.setFind(opts), goToHex: (h) => goToHex(h),
      coordMode: () => map.coordMode, frozen: () => !!map.frozen,
      showBar: () => showFindBar(true),
    }));
    commands.add("find.focus", () => findPiece && findPiece.focus && findPiece.focus());
  }
  if (imageHandles.BUILT) {
    imagePiece = imageHandles.start(Object.assign({}, shared, {
      images, picked: () => pickedImage, box: imageBox,
      mode: () => modes.mode,   // handles show in Paint only (S6-4); the modes are 14.09's
      pickImage: (id) => pickImage(id), needPillow,
    }));
    commands.add("file.import_image", () => imagePiece && imagePiece.importImage && imagePiece.importImage());
  }
}
startPieces();
const loadedAddonScripts = new Set();
const addonModules = [];
function addonCtx() {
  return {
    frame, link, map, icons, routes, images, tokens, hover, select, windows,
    commands, modes, settings: () => settings, ask: (op, args) => ask(op, args),
    note: (t) => note(t), on: (ev, fn) => link.on(ev, fn),
  };
}
async function loadAddons(addonsMsg) {
  if (!addonsMsg) return;
  for (const url of addonsMsg.scripts || []) {
    if (loadedAddonScripts.has(url)) continue;
    loadedAddonScripts.add(url);
    try {
      const mod = await import(`./${url}`);
      addonModules.push(mod);
      if (mod && mod.setup) await mod.setup(addonCtx());
    } catch (err) {
      console.error("Failed to load addon script", url, err);
    }
  }
  for (const entry of addonsMsg.menus || []) {
    frame.menubar.insertItem(entry.menu, {
      label: entry.label,
      run: () => {
        if (entry.op) ask(entry.op, entry.arg || {});
        else addonModules.forEach((mod) => mod.onMenu && mod.onMenu(entry));
      },
    }, entry.after || null);
  }
}
// For the tests (and 14.03, 14.09): the pieces' hook-ups.
const pieces = {
  find: { get built() { return find.BUILT; }, get piece() { return findPiece; },
    makeSection: makeFindSection, showBar: (on) => showFindBar(on, true), bar: findBar, goToHex },
  images: { get built() { return imageHandles.BUILT; }, get piece() { return imagePiece; },
    pick: pickImage, picked: () => pickedImage, box: imageBox },
};

guard.start();
appWindow.start();
link.start();

const nextFrame = () => new Promise((r) => requestAnimationFrame(() => r()));

window.hexplore = {
  link, guard, keys, commands, appWindow, messageBox, map, icons, routes, images, frame, hover,
  select, overlays, swatches, iconTool, moveTool, routeTool, eraseTool, portalTool, tokenTool,
  tokens, card, freeze,
  mods, pieces, layersSection, scalesSection, viewSection, gridSection, tagPiece, tagsSection,
  prioritySection, iconsSection, details, detailsForms, openDetailsWindow, modes, annotateBar,
  detailsPop, sections, windows,
  openSwatchDraft: (paletteId, fill, onDone) => openIconEditor(editorCtx(),
    "editor.open_swatch_draft", { paletteId, fill }, { onDone }),
  openPaletteIconDraft: (paletteId, draft, onDone) => openIconEditor(editorCtx(),
    "editor.open_palette_icon_draft", { paletteId, draft }, { onDone }),
  openPaletteIcon: (paletteId, iconId) => openIconEditor(editorCtx(),
    "editor.open_palette_icon", { paletteId, iconId }),
  get detailsWindow() { return detailsWindow; },
  newMap, openMap, saveMap, quit, clearPaint,
  get mapInfo() { return mapInfo; },
  get lastNote() { return lastNote; },
  ask, note,
  get settings() { return settings; },
  get theme() { return theme; },
  get themes() { return themes; },
  get playerViewOpen() { return playerViewOpen; },
  get playerViewLocked() { return playerViewLocked; },
  get onlineInstalled() { return onlineInstalled; },
  snapshotsTaken: () => snapshots,
  // Whether the first snapshot has come and been drawn (the bench waits for it).
  ready: () => snapshots > 0,
  // Resolves once nothing is on its way to or from the engine and the screen has
  // drawn what it has (two frames, so a frame started meanwhile is finished).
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
window.hexplore.perf = new Perf(window.hexplore);
