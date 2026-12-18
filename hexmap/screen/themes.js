// View > Theme > Edit Themes... (15.05): themes manager window and live theme editor.
import { messageBox, confirmBox, askText, tellBox, takeTyping } from "./dialogs.js";
import { uiIcon, setIcon } from "./uiicons.js";
import { Description } from "./panels.js";
import { ToolWindow, el } from "./windows.js";

const PREVIEW_W = 340;
const PREVIEW_H = 230;
const POINTY_UNIT = Array.from({ length: 6 }, (_, i) => {
  const a = ((-90 + i * 60) * Math.PI) / 180;
  return [Math.cos(a), Math.sin(a)];
});

function drawThemePreview(canvas, pv) {
  if (!pv || !pv.colors) return;
  const c = pv.colors;
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = `${PREVIEW_W}px`;
  canvas.style.height = `${PREVIEW_H}px`;
  const pw = Math.round(PREVIEW_W * dpr);
  const ph = Math.round(PREVIEW_H * dpr);
  if (canvas.width !== pw || canvas.height !== ph) {
    canvas.width = pw;
    canvas.height = ph;
  }
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);

  const fontBase = "11px 'Segoe UI', system-ui, sans-serif";
  const fontBold = "600 11px 'Segoe UI', system-ui, sans-serif";
  const fontHead = "700 10px 'Segoe UI', system-ui, sans-serif";

  // Background
  g.fillStyle = c.background;
  g.fillRect(0, 0, PREVIEW_W, PREVIEW_H);

  // Toolbar with active pill and two others
  const tb = 28;
  g.fillStyle = c.toolbar;
  g.fillRect(0, 0, PREVIEW_W, tb);
  g.strokeStyle = c.borders;
  g.lineWidth = 1;
  g.beginPath();
  g.moveTo(0, tb + 0.5);
  g.lineTo(PREVIEW_W, tb + 0.5);
  g.stroke();

  let x = 6;
  const tw = 58;
  g.font = fontBase;
  g.textBaseline = "middle";
  g.textAlign = "center";
  ["Select", "Swatches", "Routes"].forEach((name, i) => {
    g.fillStyle = i === 0 ? c.accent : c.buttons;
    g.fillRect(x, 5, tw, tb - 10);
    g.fillStyle = i === 0 ? c.on_accent : c.text;
    g.fillText(name, x + tw / 2, tb / 2);
    x += tw + 4;
  });

  // Left panel
  const pwSide = 118;
  g.fillStyle = c.panels;
  g.fillRect(0, tb + 1, pwSide, PREVIEW_H - tb - 1);
  g.strokeStyle = c.borders;
  g.beginPath();
  g.moveTo(pwSide + 0.5, tb + 1);
  g.lineTo(pwSide + 0.5, PREVIEW_H);
  g.stroke();

  g.textAlign = "left";
  let y = tb + 14;
  g.font = fontHead;
  g.fillStyle = c.muted;
  g.fillText("\u25be LAYERS", 8, y);

  y += 20;
  const box = 12;
  g.fillStyle = c.accent;
  g.fillRect(8, y - box / 2, box, box);
  g.strokeStyle = c.borders;
  g.strokeRect(8.5, y - box / 2 + 0.5, box - 1, box - 1);
  g.strokeStyle = c.on_accent;
  g.lineWidth = 1.6;
  g.beginPath();
  g.moveTo(10, y);
  g.lineTo(13, y + 3);
  g.lineTo(18, y - 3);
  g.stroke();
  g.lineWidth = 1;
  g.font = fontBase;
  g.fillStyle = c.text;
  g.fillText("Hex borders", 26, y);

  y += 20;
  g.fillStyle = c.fields;
  g.fillRect(8, y - 9, pwSide - 16, 18);
  g.strokeStyle = c.borders;
  g.strokeRect(8.5, y - 8.5, pwSide - 17, 17);
  g.fillStyle = c.text;
  g.fillText("Marsh", 13, y);

  y += 26;
  g.fillStyle = c.buttons;
  g.fillRect(8, y - 10, 62, 20);
  g.strokeStyle = c.borders;
  g.strokeRect(8.5, y - 9.5, 61, 19);
  g.fillStyle = c.text;
  g.textAlign = "center";
  g.fillText("Rename...", 39, y);

  g.textAlign = "left";
  y += 22;
  g.fillStyle = c.muted;
  g.fillText("A muted hint.", 8, y);

  y += 16;
  g.fillStyle = c.disabled;
  g.fillText("Disabled", 8, y);

  // Map grid (paint keeps its colors; empty hexes adapt to dark/light)
  g.fillStyle = c.map;
  g.fillRect(pwSide + 1, tb + 1, PREVIEW_W - pwSide - 1, PREVIEW_H - tb - 1);
  g.save();
  g.beginPath();
  g.rect(pwSide + 1, tb + 1, PREVIEW_W - pwSide - 1, PREVIEW_H - tb - 1);
  g.clip();

  const size = 15;
  const paint = pv.paint || ["#4caf50", "#7cb342", "#2e7d32", "#8d6e63", "#4fc3f7"];
  const empty = pv.empty || "#262b35";
  const sx = pwSide + 28;
  const sy = tb + 26;
  const hexPath = (cx, cy) => {
    g.beginPath();
    POINTY_UNIT.forEach(([ux, uy], i) => {
      const px = cx + ux * size;
      const py = cy + uy * size;
      if (i === 0) g.moveTo(px, py);
      else g.lineTo(px, py);
    });
    g.closePath();
  };

  let k = 0;
  for (let row = 0; row < 5; row++) {
    for (let col = 0; col < 7; col++) {
      const cx = sx + col * size * 1.732 + (row % 2 ? size * 0.866 : 0);
      const cy = sy + row * size * 1.5;
      hexPath(cx, cy);
      g.fillStyle = (row + col) % 3 === 0 ? paint[k % paint.length] : empty;
      g.fill();
      g.lineWidth = 2;
      g.strokeStyle = c.map;
      g.stroke();
      k++;
      if (row === 2 && col === 3) {
        hexPath(cx, cy);
        g.lineWidth = 2;
        g.strokeStyle = pv.select || "#ffffff";
        g.stroke();
      }
      if (row === 1 && col === 5) {
        hexPath(cx, cy);
        g.lineWidth = 1.5;
        g.strokeStyle = pv.hover || "#66b2ff";
        g.stroke();
      }
    }
  }

  // Hover window floating over the map
  const hx = PREVIEW_W - 124;
  const hy = PREVIEW_H - 64;
  const hw = 116;
  const hh = 56;
  g.fillStyle = c.panels;
  g.fillRect(hx, hy, hw, hh);
  g.fillStyle = c.buttons;
  g.fillRect(hx + 1, hy + 1, hw - 2, 14);
  g.lineWidth = 1;
  g.strokeStyle = c.borders;
  g.strokeRect(hx + 0.5, hy + 0.5, hw - 1, hh - 1);

  g.textAlign = "left";
  g.font = fontHead;
  g.fillStyle = c.muted;
  g.fillText("HOVER", hx + 6, hy + 8);
  g.font = fontBold;
  g.fillStyle = c.text;
  g.fillText("The Marsh", hx + 6, hy + 26);
  g.font = fontBase;
  g.fillStyle = c.accent;
  g.fillText("Portal: Caves", hx + 6, hy + 43);
  g.restore();
}

export async function openThemeEditor(ctx, draft, title, roles, mainRoles, { dontAsk = false } = {}) {
  const frame = ctx.frame;
  const roleMap = new Map(roles.map((r) => [r.key, r]));
  let given = Object.assign({}, draft.given);
  let pv = {
    colors: draft.colors,
    light: draft.light,
    empty: draft.empty,
    warningText: draft.warningText,
    select: draft.select,
    hover: draft.hover,
    paint: draft.paint,
  };
  let advOpen = false;
  let inFlight = false;
  let queued = null;

  const rowRefs = [];
  let nameInput = null;
  let mainHead = null;
  let mainGrid = null;
  let advChev = null;
  let advGrid = null;
  let canvas = null;
  let warnEl = null;

  const renderRows = () => {
    const colors = pv.colors || {};
    for (const ref of rowRefs) {
      const col = colors[ref.role] || "#000000";
      ref.chip.style.background = col;
      ref.hex.textContent = col;
      ref.picker.value = col;
      if (ref.workedBox) ref.workedBox.set(!(ref.role in given));
    }
    if (warnEl) {
      warnEl.textContent = pv.warningText || "";
      warnEl.classList.toggle("hx-hidden", !pv.warningText);
    }
    if (canvas) drawThemePreview(canvas, pv);
  };

  // Coalesce rapid color-picker drags so only the newest palette is computed.
  const requestPreview = (name) => {
    queued = { id: draft.id, name, given: Object.assign({}, given) };
    if (!inFlight) flushPreview();
  };

  const flushPreview = async () => {
    if (inFlight || !queued) return;
    inFlight = true;
    while (queued) {
      const next = queued;
      queued = null;
      const r = await ctx.ask("themes.preview", next);
      if (r && r.ok && r.value) {
        pv = r.value;
        renderRows();
      }
    }
    inFlight = false;
  };

  const setColor = (role, color) => {
    given[role] = color;
    requestPreview(nameInput ? nameInput.value : draft.name);
  };

  const setWorkedOut = (role, on) => {
    if (mainRoles.includes(role)) return;
    if (on) delete given[role];
    else given[role] = (pv.colors && pv.colors[role]) || "#000000";
    requestPreview(nameInput ? nameInput.value : draft.name);
  };

  const makeRow = (parent, role, withWorked) => {
    const info = roleMap.get(role) || { key: role, name: role, what: "" };
    const row = el("div", "hx-te-row");
    row.dataset.role = role;

    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "hx-te-chip";
    chip.dataset.role = role;
    frame.tips.add(chip, `${info.name}: ${info.what}. Click to choose it`);

    const label = el("span", "hx-te-role", info.name);
    const hex = el("span", "hx-te-hex hx-muted");

    const choose = document.createElement("button");
    choose.type = "button";
    choose.className = "hx-button hx-small";
    choose.textContent = "Choose...";
    frame.tips.add(choose, `Choose the color for: ${info.what}`);

    const picker = el("input", "hx-marker-picker");
    picker.type = "color";
    picker.dataset.role = role;

    const openPicker = () => {
      picker.value = (pv.colors && pv.colors[role]) || "#000000";
      picker.click();
    };
    chip.addEventListener("click", openPicker);
    choose.addEventListener("click", openPicker);
    picker.addEventListener("input", () => setColor(role, picker.value));
    picker.addEventListener("change", () => setColor(role, picker.value));

    row.append(chip, label, hex, choose, picker);
    let workedBox = null;
    if (withWorked) {
      workedBox = frame.checkbox("Worked out", () => setWorkedOut(role, role in given));
      frame.tips.add(workedBox.el, "Ticked: worked out from the main colors. Untick to keep your own");
      row.appendChild(workedBox.el);
    }
    parent.appendChild(row);
    rowRefs.push({ role, chip, hex, picker, workedBox });
  };

  let savedResult = null;
  const answer = await messageBox(title, "", [
    { label: "OK", value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], {
    cls: "hx-theme-editor-dialog",
    body: () => {
      const wrap = el("div", "hx-te-wrap");
      const desc = new Description(frame, "theme_editor");
      desc.set([
        "Pick the five main colors; every other color is worked out from them.",
        "Advanced lists every color the window uses, to set any of them yourself; untick Worked out "
        + "to keep your own. Your paint, tags, routes and icons keep their colors in every theme.",
      ]);

      const cols = el("div", "hx-te-cols");
      const left = el("div", "hx-te-left");
      const right = el("div", "hx-te-right");
      cols.append(left, right);

      left.appendChild(el("div", "hx-te-label", "Name"));
      nameInput = el("input", "hx-entry hx-te-name");
      nameInput.type = "text";
      nameInput.value = draft.name;
      nameInput.spellcheck = false;
      frame.tips.add(nameInput, "The theme's name in View > Theme");
      left.appendChild(nameInput);

      mainHead = el("div", "hx-te-sub", "Main colors");
      mainGrid = el("div", "hx-te-grid");
      for (const r of mainRoles) makeRow(mainGrid, r, false);
      left.append(mainHead, mainGrid);

      const advBar = document.createElement("button");
      advBar.type = "button";
      advBar.className = "hx-te-adv-bar hx-dialog-control";
      advChev = uiIcon("chevron-right-10", { muted: true });
      const advLabel = el("span", "hx-te-sub", "Advanced");
      frame.tips.add(advLabel, "Every color the window uses, to set any of them yourself");
      advBar.append(advChev, advLabel);

      advGrid = el("div", "hx-te-grid hx-te-adv hx-hidden");
      for (const r of roles) makeRow(advGrid, r.key, !mainRoles.includes(r.key));

      advBar.addEventListener("click", () => {
        advOpen = !advOpen;
        setIcon(advChev, advOpen ? "chevron-down-10" : "chevron-right-10");
        mainHead.classList.toggle("hx-hidden", advOpen);
        mainGrid.classList.toggle("hx-hidden", advOpen);
        advGrid.classList.toggle("hx-hidden", !advOpen);
      });
      left.append(advBar, advGrid);

      right.appendChild(el("div", "hx-te-sub", "Preview"));
      canvas = el("canvas", "hx-te-preview");
      frame.tips.add(canvas, "The app in this theme: a toolbar, a panel, the map and the hover window");
      warnEl = el("div", "hx-te-warning");
      right.append(canvas, warnEl);

      wrap.append(desc.el, cols);
      renderRows();
      takeTyping(nameInput);
      return { el: wrap, value: () => savedResult };
    },
    before: async () => {
      const r = await ctx.ask("themes.save", {
        id: draft.id,
        name: (nameInput.value || "").trim() || "My theme",
        given,
        dont_ask: dontAsk,
      });
      if (!r || !r.ok) {
        await tellBox("Theme", (r && r.error) || "Could not save theme.");
        return false;
      }
      savedResult = r.value;
      return true;
    },
  });
  return answer ? savedResult : null;
}

export function openThemes(ctx) {
  return ctx.windows.open("themes", () => {
    const frame = ctx.frame;
    let state = null;
    let selectedId = null;

    const win = new ToolWindow(ctx.windows, {
      key: "themes",
      title: "Themes",
      width: 450,
      cls: "hx-themes-window",
      onTheme: () => loadState(),
      onSettings: () => syncButtons(),
    });

    const desc = new Description(frame, "themes_window");
    desc.set([
      "The window's colors: the built-in themes, then yours.",
      "Yours are kept for every map. Built-in themes can't change: Duplicate makes a copy, and "
      + "Edit... on one offers a copy. A theme colors everything but your paint.",
    ]);

    const listEl = el("div", "hx-themes-list");
    listEl.dataset.words = "list";
    listEl.tabIndex = 0;
    listEl.setAttribute("role", "listbox");
    listEl.setAttribute("aria-label", "Themes");
    frame.tips.add(listEl, "Double-click a theme to use it");

    const actions = el("div", "hx-themes-actions");
    const buttons = {};
    const addAction = (label, tipText, fn) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "hx-button";
      b.textContent = label;
      b.addEventListener("click", fn);
      frame.tips.add(b, tipText);
      actions.appendChild(b);
      buttons[label] = b;
    };

    const selected = () => (state && state.themes.find((t) => t.id === selectedId)) || null;

    const syncButtons = () => {
      const t = selected();
      const own = !!t && !t.builtin;
      buttons["Rename..."].disabled = !own;
      buttons.Delete.disabled = !own;
      buttons.Use.disabled = !t;
      buttons.Duplicate.disabled = !t;
      buttons["Edit..."].disabled = !t;
    };

    const renderList = () => {
      if (!state) return;
      if (!selected()) selectedId = state.currentId;
      listEl.replaceChildren();
      const optionIds = [];

      const appendGroup = (heading, light) => {
        listEl.appendChild(el("div", "hx-themes-heading", heading));
        const inGroup = state.themes.filter((t) => t.light === light);
        const ordered = [
          ...inGroup.filter((t) => t.builtin),
          ...inGroup.filter((t) => !t.builtin),
        ];
        for (const t of ordered) {
          const row = el("div", "hx-themes-item" + (t.builtin ? " hx-builtin" : ""));
          row.setAttribute("role", "option");
          row.dataset.themeId = t.id;
          const active = t.id === state.currentId;
          const picked = t.id === selectedId;
          row.classList.toggle("hx-selected", picked);
          row.setAttribute("aria-selected", picked ? "true" : "false");
          row.textContent = `${active ? "\u25b8 " : "   "}${t.name}${t.builtin ? "  (built-in)" : ""}`;

          row.addEventListener("click", () => {
            selectedId = t.id;
            renderList();
          });
          row.addEventListener("dblclick", () => {
            selectedId = t.id;
            doUse();
          });
          listEl.appendChild(row);
          optionIds.push(t.id);
        }
      };

      appendGroup("Dark", false);
      appendGroup("Light", true);
      syncButtons();

      const selEl = listEl.querySelector(".hx-selected");
      if (selEl && selEl.scrollIntoView) selEl.scrollIntoView({ block: "nearest" });
      listEl.dataset.order = optionIds.join(",");
    };

    const doUse = async () => {
      const t = selected();
      if (!t) return;
      await ctx.ask("themes.use", { id: t.id });
      await loadState(t.id);
    };

    const doNew = async () => {
      const r = await ctx.ask("themes.new_draft");
      if (!r || !r.ok) return;
      const saved = await openThemeEditor(ctx, r.value, "New theme", state.roles, state.mainRoles);
      if (saved) await loadState(saved.id);
    };

    const doDuplicate = async () => {
      const t = selected();
      if (!t) return;
      const r = await ctx.ask("themes.duplicate", { id: t.id });
      if (r && r.ok) await loadState(r.value.id);
    };

    const doRename = async () => {
      const t = selected();
      if (!t || t.builtin) return;
      const got = await askText("Rename theme", "Theme name:", t.name);
      if (got === null || !got.trim()) return;
      const r = await ctx.ask("themes.rename", { id: t.id, name: got.trim() });
      if (r && r.ok) await loadState(t.id);
    };

    const doEdit = async () => {
      const t = selected();
      if (!t) return;
      let dontAsk = false;
      if (t.builtin) {
        const skipped = ctx.settings().dont_ask;
        if (!Array.isArray(skipped) || !skipped.includes("theme_copy")) {
          const ans = await confirmBox(
            "Built-in theme",
            `\u201c${t.name}\u201d is built in, so it can't change. Make an editable copy, `
            + `\u201c${t.copyName}\u201d, and edit it?`,
            "Make a copy",
          );
          if (!ans) return;
          dontAsk = !!ans.skip;
        }
      }
      const r = await ctx.ask("themes.editor_draft", { id: t.id });
      if (!r || !r.ok) return;
      const saved = await openThemeEditor(ctx, r.value, "Edit theme", state.roles, state.mainRoles,
        { dontAsk });
      if (saved) await loadState(saved.id);
    };

    const doDelete = async () => {
      const t = selected();
      if (!t || t.builtin) return;
      let dontAsk = false;
      const skipped = ctx.settings().dont_ask;
      if (!Array.isArray(skipped) || !skipped.includes("delete_theme")) {
        const ans = await confirmBox(
          "Delete theme",
          `Delete \u201c${t.name}\u201d? It can't be undone.`,
          "Delete",
        );
        if (!ans) return;
        dontAsk = !!ans.skip;
      }
      const r = await ctx.ask("themes.delete", { id: t.id, dont_ask: dontAsk });
      if (r && r.ok) {
        selectedId = null;
        await loadState();
      }
    };

    listEl.addEventListener("keydown", (e) => {
      if (!state) return;
      const ids = (listEl.dataset.order || "").split(",").filter(Boolean);
      const cur = ids.indexOf(selectedId);
      if (e.key === "ArrowDown") {
        e.preventDefault();
        selectedId = ids[Math.min(ids.length - 1, cur + 1)] || ids[0];
        renderList();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        selectedId = ids[Math.max(0, cur - 1)] || ids[0];
        renderList();
      } else if (e.key === "Enter") {
        e.preventDefault();
        doUse();
      }
    });

    addAction("Use", "Use the chosen theme", doUse);
    addAction("New...", "Make a theme of your own, from the one in use", doNew);
    addAction("Duplicate", "Make an editable copy of the chosen theme", doDuplicate);
    addAction("Rename...", "Rename the chosen theme", doRename);
    addAction("Edit...", "Edit the chosen theme's colors (a built-in one offers a copy)", doEdit);
    addAction("Delete", "Delete the chosen theme", doDelete);

    win.content.append(desc.el, listEl, actions);
    win.addButton("Close", () => win.close(), { tip: "Close this window" });

    const loadState = async (preferId = null) => {
      const r = await ctx.ask("themes.state");
      if (!r || !r.ok || !r.value) return;
      state = r.value;
      if (preferId) selectedId = preferId;
      renderList();
    };

    loadState();
    return win;
  });
}
