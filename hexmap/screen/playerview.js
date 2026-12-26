// Edit > Players' View... (16.03): what players can see (Hide from players, Players' hover
// window, Levels and Scales, and the Players names list).
import { askText, askYesNo } from "./dialogs.js";
import { ToolWindow, el } from "./windows.js";

export const HIDE_ITEMS = [
  ["routes", "Routes"],
  ["icons", "Icons"],
  ["portals", "Portals"],
  ["image_layers", "Image layers"],
];

export const HOVER_ITEMS = [
  ["name", "Name"],
  ["terrain", "Terrain"],
  ["tags", "Tags"],
  ["fields", "Fields"],
  ["notes", "Notes"],
  ["routes", "Routes"],
  ["portals", "Portals"],
];

function setCheck(box, on, disabled = false) {
  box.set(on);
  box.el.disabled = disabled;
  box.el.classList.toggle("hx-disabled", disabled);
}

export function openPlayerView(ctx) {
  return ctx.windows.open("player-view", () => {
    const frame = ctx.frame;
    let state = { hide: [], hover: [], levels: [], scales: [], players: [] };
    let pickedPlayer = null;
    let closed = false;

    const win = new ToolWindow(ctx.windows, {
      key: "player-view",
      title: "Players' View",
      width: 560,
      minWidth: 420,
      allowModes: ["paint"],
      cls: "hx-pv-window",
      onMap: (m, kind) => {
        if (closed) return;
        if (m && m.playerViewSettings) loadState(m.playerViewSettings);
        else if (kind === "snapshot") refresh();
      },
      onClose: () => { closed = true; },
    });

    const grid = el("div", "hx-pv-grid");
    const body = win.content;

    // 1. Hide from players
    const hideSec = el("div", "hx-pv-section");
    hideSec.dataset.part = "hide";
    hideSec.append(el("div", "hx-pv-head", "Hide from players"));
    const hideBox = el("div", "hx-pv-checks");
    const hideChecks = new Map();
    for (const [kind, label] of HIDE_ITEMS) {
      const cb = frame.checkbox(label, () => {
        const cur = state.hide.includes(kind);
        ask("player_view.hide", { kind, hidden: !cur });
      });
      cb.el.dataset.kind = kind;
      hideChecks.set(kind, cb);
      hideBox.append(cb.el);
    }
    hideSec.append(hideBox);

    // 2. Players' hover window
    const hoverSec = el("div", "hx-pv-section");
    hoverSec.dataset.part = "hover";
    hoverSec.append(el("div", "hx-pv-head", "Players' hover window"));
    const hoverBox = el("div", "hx-pv-checks");
    const hoverChecks = new Map();
    for (const [section, label] of HOVER_ITEMS) {
      const cb = frame.checkbox(label, () => {
        const cur = state.hover.includes(section);
        ask("player_view.hover", { section, shown: !cur });
      });
      cb.el.dataset.section = section;
      hoverChecks.set(section, cb);
      hoverBox.append(cb.el);
    }
    hoverSec.append(hoverBox);

    // 3. Levels and Scales
    const sheetsSec = el("div", "hx-pv-section");
    sheetsSec.dataset.part = "sheets";
    sheetsSec.append(el("div", "hx-pv-head", "Levels and Scales"));
    const sheetsList = el("div", "hx-pv-scroll");
    sheetsSec.append(sheetsList);

    // 4. Players
    const playersSec = el("div", "hx-pv-section");
    playersSec.dataset.part = "players";
    playersSec.append(el("div", "hx-pv-head", "Players"));
    const playersList = el("div", "hx-pv-list");
    playersList.dataset.words = "list";
    const btnRow = el("div", "hx-button-row");
    const addBtn = el("button", "hx-button hx-small", "Add...");
    addBtn.type = "button";
    const renBtn = el("button", "hx-button hx-small", "Rename...");
    renBtn.type = "button";
    const remBtn = el("button", "hx-button hx-small", "Remove...");
    remBtn.type = "button";
    frame.tips.add(addBtn, "Add a player name");
    frame.tips.add(renBtn, "Rename the chosen player");
    frame.tips.add(remBtn, "Remove the chosen player");
    btnRow.append(addBtn, renBtn, remBtn);
    playersSec.append(playersList, btnRow);

    grid.append(hideSec, hoverSec, sheetsSec, playersSec);
    body.append(grid);

    function ask(op, args) {
      return ctx.ask(op, args).then((r) => {
        if (!closed && r && r.ok && r.value) loadState(r.value);
        return r;
      });
    }

    function refresh() {
      return ask("player_view.state", {});
    }

    function renderPlayers() {
      const names = state.players || [];
      if (pickedPlayer && !names.includes(pickedPlayer)) pickedPlayer = null;
      playersList.replaceChildren(...names.map((name) => {
        const row = el("div", "hx-pv-row" + (name === pickedPlayer ? " hx-selected" : ""), name);
        row.dataset.name = name;
        row.addEventListener("click", () => {
          pickedPlayer = name;
          renderPlayers();
        });
        row.addEventListener("dblclick", () => {
          pickedPlayer = name;
          renderPlayers();
          doRename();
        });
        return row;
      }));
      const has = !!pickedPlayer;
      renBtn.disabled = !has;
      remBtn.disabled = !has;
    }

    function renderSheets() {
      const levels = state.levels || [];
      const scales = state.scales || [];
      const openLevels = levels.filter(([, , on]) => on).length;
      const openScales = scales.filter(([, , on]) => on).length;
      const frag = document.createDocumentFragment();
      frag.append(el("div", "hx-pv-sub", "Levels"));
      for (const [lid, name, on] of levels) {
        const cb = frame.checkbox(name, () => {
          ask("player_view.level", { level: lid, open: !on });
        });
        cb.el.dataset.level = lid;
        setCheck(cb, on, on && openLevels <= 1);
        frag.append(cb.el);
      }
      frag.append(el("div", "hx-pv-sub", "Scales"));
      for (const [sc, name, on] of scales) {
        const cb = frame.checkbox(name, () => {
          ask("player_view.scale", { scale: sc, open: !on });
        });
        cb.el.dataset.scale = String(sc);
        setCheck(cb, on, on && openScales <= 1);
        frag.append(cb.el);
      }
      sheetsList.replaceChildren(frag);
    }

    function loadState(next) {
      state = next;
      const hideSet = new Set(state.hide || []);
      for (const [kind, cb] of hideChecks) setCheck(cb, hideSet.has(kind));
      const hoverSet = new Set(state.hover || []);
      for (const [section, cb] of hoverChecks) setCheck(cb, hoverSet.has(section));
      renderSheets();
      renderPlayers();
    }

    async function doAdd() {
      const name = await askText("Add player", "Player name:", "");
      if (name === null) return;
      const r = await ask("player_view.player_add", { name });
      if (r && r.ok && r.value) pickedPlayer = name.trim();
      renderPlayers();
    }

    async function doRename() {
      if (!pickedPlayer) return;
      const old = pickedPlayer;
      const name = await askText("Rename player", "Player name:", old);
      if (name === null) return;
      const r = await ask("player_view.player_rename", { old, name });
      if (r && r.ok && r.value) pickedPlayer = name.trim();
      renderPlayers();
    }

    async function doRemove() {
      if (!pickedPlayer) return;
      const name = pickedPlayer;
      const yes = await askYesNo("Remove player", `Remove ${name} from the players list?`);
      if (!yes) return;
      await ask("player_view.player_remove", { name });
    }

    addBtn.addEventListener("click", doAdd);
    renBtn.addEventListener("click", doRename);
    remBtn.addEventListener("click", doRemove);

    refresh();
    return win;
  });
}
