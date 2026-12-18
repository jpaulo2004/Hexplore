// Edit > Route Palettes..., New/Edit route style, and Route Tool + / right-click (15.13).
import { askText, askYesNo, messageBox, takeTyping, tellBox } from "./dialogs.js";
import { Description } from "./panels.js";
import { drawStrokes } from "./routes.js";
import { hexPath } from "./swatches.js";
import { TagPicker } from "./tags.js";
import { ToolWindow, el } from "./windows.js";

function cssVar(name, fallback) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

async function confirmStep(c) {
  const got = await messageBox(c.title, c.text, [
    { label: c.okLabel || "OK", value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], { check: "Don't ask again" });
  if (!Array.isArray(got) || !got[0]) return null;
  return { confirmed: true, dontAsk: !!got[1] };
}

function drawPreview(canvas, pv, emptyColor) {
  if (!pv) return;
  const dpr = window.devicePixelRatio || 1;
  const w = pv.w || 230;
  const h = pv.h || 150;
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  canvas.style.width = `${w}px`;
  canvas.style.height = `${h}px`;
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.fillStyle = cssVar("--hx-map", "#0d0f13");
  g.fillRect(0, 0, w, h);
  const r = pv.r || 26;
  const pointy = !!pv.pointy;
  for (const [cx, cy] of pv.hexes || []) {
    g.beginPath();
    for (let i = 0; i < 6; i++) {
      const a = ((60 * i - (pointy ? 30 : 0)) * Math.PI) / 180;
      const x = cx + r * Math.cos(a);
      const y = cy + r * Math.sin(a);
      if (i) g.lineTo(x, y);
      else g.moveTo(x, y);
    }
    g.closePath();
    g.fillStyle = emptyColor;
    g.fill();
    g.strokeStyle = cssVar("--hx-map", "#0d0f13");
    g.lineWidth = 2;
    g.stroke();
  }
  drawStrokes(g, pv.strokes || [], 1 / dpr);
}

async function openStyleDialog(ctx, init) {
  const tips = ctx.frame.tips;
  const frame = ctx.frame;
  const v = Object.assign({}, init.values);
  let pv = init.preview;
  let picker = null;
  let inFlight = false;
  let queued = false;
  let closed = false;
  let canvas = null;

  const currentValues = (nameEl, borderBox) => ({
    name: nameEl ? nameEl.value : v.name,
    color: v.color,
    width: v.width,
    line: v.line,
    shape: v.shape,
    border: borderBox ? !!(v.border) : v.border,
    border_color: v.border_color,
    placement: v.placement,
    tags: picker ? picker.value() : v.tags,
  });

  const syncPreview = async (nameEl, borderBox) => {
    if (inFlight) {
      queued = true;
      return;
    }
    inFlight = true;
    try {
      do {
        queued = false;
        const r = await ctx.ask("route_palettes.preview_style",
          { values: currentValues(nameEl, borderBox) });
        if (r && r.ok && r.value && !closed) {
          pv = r.value;
          if (canvas) drawPreview(canvas, pv, ctx.emptyColor());
        }
      } while (queued && !closed);
    } finally {
      inFlight = false;
    }
  };

  let nameEl = null;
  let borderBox = null;
  const got = await messageBox(init.title, "", [
    { label: "OK", value: true, main: true },
    { label: "Cancel", value: null, cancel: true },
  ], {
    cls: "hx-rstyle-dialog",
    body: () => {
      const root = el("div", "hx-rstyle-cols");
      const form = el("div", "hx-rstyle-form");
      const side = el("div", "hx-rstyle-side");
      root.append(form, side);

      const addRow = (lblText, content) => {
        form.appendChild(el("div", "hx-rstyle-lbl", lblText));
        const wrap = el("div", "hx-rstyle-val");
        if (Array.isArray(content)) wrap.append(...content);
        else wrap.appendChild(content);
        form.appendChild(wrap);
      };

      // Name
      nameEl = el("input", "hx-entry hx-rstyle-name");
      nameEl.type = "text";
      nameEl.spellcheck = false;
      nameEl.value = v.name || "";
      takeTyping(nameEl);
      addRow("Name", nameEl);

      // Color
      const colChip = el("button", "hx-rstyle-chip");
      colChip.type = "button";
      colChip.style.background = v.color;
      const colPicker = el("input", "hx-marker-picker");
      colPicker.type = "color";
      colPicker.value = v.color;
      const colBtn = el("button", "hx-button hx-small", "Choose...");
      colBtn.type = "button";
      tips.add(colBtn, "Pick the line's color");
      colBtn.addEventListener("click", () => {
        colPicker.value = v.color;
        colPicker.click();
      });
      colChip.addEventListener("click", () => colBtn.click());
      const onColor = () => {
        v.color = colPicker.value.toLowerCase();
        colChip.style.background = v.color;
        syncPreview(nameEl, borderBox);
      };
      colPicker.addEventListener("input", onColor);
      colPicker.addEventListener("change", onColor);
      addRow("Color", [colChip, colBtn, colPicker]);

      // Width
      const wRange = el("input", "hx-ed-range hx-rstyle-width");
      wRange.type = "range";
      wRange.min = String((init.meta && init.meta.minWidth) || 0.03);
      wRange.max = String((init.meta && init.meta.maxWidth) || 0.35);
      wRange.step = "0.01";
      wRange.value = String(v.width);
      const wLabel = el("span", "hx-rstyle-wlbl", `${Number(v.width).toFixed(2)} of a hex`);
      tips.add(wRange, "How wide the line is, as a share of a hex: it grows and shrinks with the zoom");
      wRange.addEventListener("input", () => {
        v.width = Number(wRange.value);
        wLabel.textContent = `${v.width.toFixed(2)} of a hex`;
        syncPreview(nameEl, borderBox);
      });
      addRow("Width", [wRange, wLabel]);

      // Radios: Line, Shape, Placement
      const addRadios = (lbl, key, items) => {
        const group = el("div", "hx-radios hx-rstyle-radios");
        const map = {};
        for (const [val, name, tip] of items || []) {
          const r = frame.radio(name, () => {
            v[key] = val;
            for (const [k2, r2] of Object.entries(map)) r2.set(k2 === val);
            syncPreview(nameEl, borderBox);
          });
          r.set(v[key] === val);
          tips.add(r.el, tip);
          map[val] = r;
          group.appendChild(r.el);
        }
        addRow(lbl, group);
      };
      addRadios("Line", "line", init.meta && init.meta.lines);
      addRadios("Shape", "shape", init.meta && init.meta.shapes);
      addRadios("Placement", "placement", init.meta && init.meta.placements);

      // Border
      const bChip = el("button", "hx-rstyle-chip");
      bChip.type = "button";
      bChip.style.background = v.border_color;
      borderBox = frame.checkbox("On", () => {
        v.border = !v.border;
        borderBox.set(v.border);
        syncPreview(nameEl, borderBox);
      });
      borderBox.set(!!v.border);
      const bPicker = el("input", "hx-marker-picker");
      bPicker.type = "color";
      bPicker.value = v.border_color;
      const bBtn = el("button", "hx-button hx-small", "Choose...");
      bBtn.type = "button";
      tips.add(bBtn, "Pick the border's color (it turns the border on)");
      bBtn.addEventListener("click", () => {
        bPicker.value = v.border_color;
        bPicker.click();
      });
      bChip.addEventListener("click", () => bBtn.click());
      const onBorderColor = () => {
        v.border_color = bPicker.value.toLowerCase();
        bChip.style.background = v.border_color;
        v.border = true;
        borderBox.set(true);
        syncPreview(nameEl, borderBox);
      };
      bPicker.addEventListener("input", onBorderColor);
      bPicker.addEventListener("change", onBorderColor);
      addRow("Border", [borderBox.el, bChip, bBtn, bPicker]);

      // Tags
      picker = new TagPicker(ctx.tagPiece, { rows: 6, tags: v.tags || [] });
      addRow("Tags", picker.el);

      const desc = new Description(frame, "path_style_tags");
      desc.set([
        "Tags its routes give the hexes they touch.",
        "A route through hexes gives them to the hexes it crosses; one between hexes to the hexes on both sides of its edges. Like any tag they count for rules, Find, names, fields, movement and elevation, and can be blocked on a hex.",
      ]);
      form.append(el("div"), desc.el);

      // Right: Live preview
      side.appendChild(el("div", "hx-pal-sub", "Preview"));
      canvas = el("canvas", "hx-rstyle-preview");
      tips.add(canvas, "The style over a few hexes, at about the size they show on the map");
      drawPreview(canvas, pv, ctx.emptyColor());
      side.appendChild(canvas);

      return { el: root, value: () => currentValues(nameEl, borderBox) };
    },
  });

  closed = true;
  if (picker) picker.close();
  if (!got || typeof got !== "object") return null;
  if (!String(got.name || "").trim()) got.name = "Route";
  return got;
}

export async function newRouteStyle(ctx, paletteId = null) {
  const r = await ctx.ask("route_palettes.start_new_style", { paletteId });
  let init = r && r.ok ? r.value : null;
  if (!init) return null;
  if (init.askBuiltin) {
    if (!(await askYesNo(init.askBuiltin.title, init.askBuiltin.text))) return null;
    const r2 = await ctx.ask("route_palettes.start_new_style",
      { paletteId, copyBuiltin: true });
    init = r2 && r2.ok ? r2.value : null;
  }
  if (!init || !init.values) return null;
  const vals = await openStyleDialog(ctx, init);
  if (!vals) return null;
  const r3 = await ctx.ask("route_palettes.save_new_style",
    { paletteId: init.paletteId, values: vals });
  return r3 && r3.ok ? r3.value : null;
}

export async function editRouteStyle(ctx, styleId) {
  const r = await ctx.ask("route_palettes.start_edit_style", { styleId });
  let init = r && r.ok ? r.value : null;
  if (!init) return null;
  if (init.askConfirm) {
    const conf = await confirmStep(init.askConfirm);
    if (!conf) return null;
    const r2 = await ctx.ask("route_palettes.start_edit_style",
      { styleId, copyBuiltin: true, dontAsk: conf.dontAsk });
    init = r2 && r2.ok ? r2.value : null;
  }
  if (!init || !init.values) return null;
  const vals = await openStyleDialog(ctx, init);
  if (!vals) return null;
  const r3 = await ctx.ask("route_palettes.save_edit_style",
    { styleId: init.styleId, values: vals });
  return r3 && r3.ok ? r3.value : null;
}

export async function renameRouteStyle(ctx, styleId, curName = "") {
  const name = await askText("Rename route style", "Style name:", curName);
  if (name === null || !name.trim()) return null;
  const r = await ctx.ask("route_palettes.rename_style", { styleId, name: name.trim() });
  const val = r && r.ok ? r.value : null;
  if (val && val.tell) await tellBox(val.tell.title, val.tell.text);
  return val;
}

export async function deleteRouteStyle(ctx, styleId) {
  const r = await ctx.ask("route_palettes.delete_style", { styleId });
  let val = r && r.ok ? r.value : null;
  if (!val) return null;
  if (val.askConfirm) {
    const conf = await confirmStep(val.askConfirm);
    if (!conf) return null;
    const r2 = await ctx.ask("route_palettes.delete_style",
      { styleId, confirmed: true, dontAsk: conf.dontAsk });
    val = r2 && r2.ok ? r2.value : null;
  }
  if (val && val.tell) await tellBox(val.tell.title, val.tell.text);
  return val;
}

export async function openRoutePalettes(ctx) {
  const frame = ctx.frame;
  const tips = frame.tips;
  const existing = ctx.windows.get("route-palettes");
  if (existing) {
    existing.bringToFront();
    return existing;
  }

  const init = await ctx.ask("route_palettes.open");
  if (!init || !init.ok || !init.value) return null;

  let state = init.value;
  let stateSeq = 0;
  let appliedSeq = 0;
  let inFlight = 0;

  return ctx.windows.open("route-palettes", () => {
    const win = new ToolWindow(ctx.windows, {
      key: "route-palettes",
      title: "Route Palettes",
      width: 870,
      minWidth: 780,
      allowModes: ["paint"],
      cls: "hx-route-palettes-window",
      onMap: (_m, kind) => {
        if ((kind === "snapshot" || kind === "change") && !inFlight) {
          run("route_palettes.state", {
            paletteId: state.selectedPaletteId,
            styleId: state.selectedStyleId,
          });
        }
      },
      onTheme: () => applyState(state),
    });

    const topDesc = new Description(frame, "route_palettes_window");
    topDesc.set([
      "The Route Tool's palettes: four built in, then yours.",
      "Yours are kept for every map; a map carries copies of the route palettes its routes use. Editing a style changes every route drawn with it. Built-in palettes can't change: Duplicate makes a copy, and editing one of their styles offers one.",
    ]);
    win.content.appendChild(topDesc.el);

    const cols = el("div", "hx-pal-cols hx-rpal-cols");
    const left = el("div", "hx-pal-left hx-rpal-left");
    const right = el("div", "hx-pal-right");
    cols.append(left, right);
    win.content.appendChild(cols);

    // Left: palettes listbox + buttons + Keep
    left.appendChild(el("div", "hx-pal-sub", "Route palettes"));
    const palList = el("div", "hx-pal-list");
    palList.dataset.words = "list";
    palList.tabIndex = 0;
    tips.add(palList, "Double-click a route palette to show it in the Route Tool's strip");
    left.appendChild(palList);

    const makeBtn = (label, tipText, parent, onClick) => {
      const b = el("button", "hx-button hx-small", label);
      b.type = "button";
      b.addEventListener("click", onClick);
      tips.add(b, tipText);
      parent.appendChild(b);
      return b;
    };

    const run = async (op, args = {}) => {
      const mySeq = ++stateSeq;
      inFlight += 1;
      try {
        const r = await ctx.ask(op, Object.assign({
          paletteId: state.selectedPaletteId,
          styleId: state.selectedStyleId,
        }, args));
        const val = r && r.ok ? r.value : null;
        if (!val) return null;
        if (val.tell) {
          await tellBox(val.tell.title, val.tell.text);
          return val;
        }
        if (val.palettes && mySeq >= appliedSeq) {
          appliedSeq = mySeq;
          applyState(val);
        }
        return val;
      } finally {
        inFlight -= 1;
      }
    };

    const palBtnGrid = el("div", "hx-pal-btns");
    const pButtons = {};
    pButtons.Use = makeBtn("Use", "Show the chosen route palette in the Route Tool's strip",
      palBtnGrid, () => run("route_palettes.use"));
    pButtons["New..."] = makeBtn("New...", "Make an empty route palette of your own",
      palBtnGrid, async () => {
        const name = await askText("New route palette", "Palette name:", "My routes");
        if (name !== null && name.trim()) await run("route_palettes.new", { name: name.trim() });
      });
    pButtons.Duplicate = makeBtn("Duplicate", "Make an editable copy of the chosen palette",
      palBtnGrid, () => run("route_palettes.duplicate"));
    pButtons["Rename..."] = makeBtn("Rename...", "Rename the chosen palette",
      palBtnGrid, async () => {
        const cur = state.palettes.find((p) => p.id === state.selectedPaletteId);
        if (!cur || cur.builtin) return;
        const name = await askText("Rename route palette", "Palette name:", cur.name);
        if (name !== null && name.trim()) await run("route_palettes.rename", { name: name.trim() });
      });
    pButtons.Up = makeBtn("Up", "Move the chosen palette up the list", palBtnGrid,
      () => run("route_palettes.move_palette", { delta: -1 }));
    pButtons.Down = makeBtn("Down", "Move the chosen palette down the list", palBtnGrid,
      () => run("route_palettes.move_palette", { delta: 1 }));
    pButtons.Delete = makeBtn("Delete", "Delete the chosen palette", palBtnGrid, async () => {
      const r = await ctx.ask("route_palettes.delete", { paletteId: state.selectedPaletteId });
      let val = r && r.ok ? r.value : null;
      if (!val) return;
      if (val.askConfirm) {
        const conf = await confirmStep(val.askConfirm);
        if (!conf) return;
        await run("route_palettes.delete", { confirmed: true, dontAsk: conf.dontAsk });
      } else if (val.palettes) {
        applyState(val);
      }
    });
    left.appendChild(palBtnGrid);

    const keepBtn = makeBtn("Keep in my route palettes",
      "This palette came with the map: keep it among yours, for every map",
      left, () => run("route_palettes.keep"));
    keepBtn.classList.add("hx-pal-keep");

    // Right: title, note, 5-column styles table, style buttons
    const titleEl = el("div", "hx-pal-title");
    const noteEl = el("div", "hx-muted hx-small-text hx-pal-note");
    const tableWrap = el("div", "hx-pal-table hx-rpal-table");
    const thead = el("div", "hx-pal-thead");
    thead.append(
      el("span", "hx-rpal-col-st", "Style"),
      el("span", "hx-rpal-col-look", "Look"),
      el("span", "hx-rpal-col-runs", "Runs"),
      el("span", "hx-rpal-col-tags", "Tags"),
      el("span", "hx-rpal-col-num", "Routes"),
    );
    const tbody = el("div", "hx-pal-tbody");
    tbody.dataset.words = "list";
    tbody.tabIndex = 0;
    tips.add(tbody, "Double-click a style to edit it");
    tableWrap.append(thead, tbody);

    const stBtns = el("div", "hx-pal-sw-btns");
    const sButtons = {};
    sButtons["New style..."] = makeBtn("New style...",
      "Make a new route style at the end of this palette", stBtns, async () => {
        const got = await newRouteStyle(ctx, state.selectedPaletteId);
        if (got && got.palettes) applyState(got);
      });
    sButtons["Edit..."] = makeBtn("Edit...",
      "Edit the chosen style (a built-in one offers a copy)", stBtns, async () => {
        if (!state.selectedStyleId) return;
        const got = await editRouteStyle(ctx, state.selectedStyleId);
        if (got && got.palettes) applyState(got);
      });
    sButtons["Rename..."] = makeBtn("Rename...", "Rename the chosen style", stBtns, async () => {
      if (!state.selectedStyleId) return;
      const cur = (state.styles || []).find((s) => s.id === state.selectedStyleId);
      const got = await renameRouteStyle(ctx, state.selectedStyleId, cur ? cur.name : "");
      if (got && got.palettes) applyState(got);
    });
    sButtons.Remove = makeBtn("Remove", "Delete the chosen style", stBtns, async () => {
      if (!state.selectedStyleId) return;
      const got = await deleteRouteStyle(ctx, state.selectedStyleId);
      if (got && got.palettes) applyState(got);
    });
    sButtons.Up = makeBtn("Up", "Move the chosen style left in the strip", stBtns,
      () => run("route_palettes.move_style", { delta: -1 }));
    sButtons.Down = makeBtn("Down", "Move the chosen style right in the strip", stBtns,
      () => run("route_palettes.move_style", { delta: 1 }));

    right.append(titleEl, noteEl, tableWrap, stBtns);
    win.addButton("Close", () => win.close(), { tip: "Close this window (Esc)" });

    const applyState = (next) => {
      state = next;
      const pFrag = document.createDocumentFragment();
      for (const p of next.palettes || []) {
        const suffix = p.builtin ? "  (built-in)"
          : p.scope !== "global" ? "  (this map only)" : "";
        const mark = p.active ? "\u25b8 " : "   ";
        const row = el("div", "hx-pal-item"
          + (p.builtin ? " hx-muted" : "")
          + (p.id === next.selectedPaletteId ? " hx-selected" : ""),
          `${mark}${p.name}${suffix}`);
        row.dataset.id = p.id;
        row.addEventListener("click", () => {
          run("route_palettes.state", { paletteId: p.id, styleId: null });
        });
        row.addEventListener("dblclick", () => run("route_palettes.use", { paletteId: p.id }));
        pFrag.appendChild(row);
      }
      palList.replaceChildren(pFrag);

      titleEl.textContent = next.title || "";
      noteEl.textContent = next.note || "";

      const own = !next.builtin;
      for (const k of ["Rename...", "Up", "Down", "Delete"]) pButtons[k].disabled = !own;
      pButtons.Use.disabled = !next.selectedPaletteId;
      pButtons.Duplicate.disabled = !next.selectedPaletteId;
      keepBtn.disabled = !next.canKeep;

      const sFrag = document.createDocumentFragment();
      for (const st of next.styles || []) {
        const row = el("div", "hx-pal-row"
          + (st.id === next.selectedStyleId ? " hx-selected" : ""));
        row.dataset.id = st.id;
        const c1 = el("span", "hx-rpal-col-st hx-pal-swcell");
        if (ctx.swatchChip) c1.appendChild(ctx.swatchChip(st.color, 18));
        c1.appendChild(el("span", "hx-pal-swname", st.name));
        row.append(
          c1,
          el("span", "hx-rpal-col-look", st.look),
          el("span", "hx-rpal-col-runs", st.runs),
          el("span", "hx-rpal-col-tags", st.tags),
          el("span", "hx-rpal-col-num", st.count),
        );
        row.addEventListener("click", () => {
          run("route_palettes.state", { paletteId: next.selectedPaletteId, styleId: st.id });
        });
        row.addEventListener("dblclick", async () => {
          state.selectedStyleId = st.id;
          const got = await editRouteStyle(ctx, st.id);
          if (got && got.palettes) applyState(got);
        });
        sFrag.appendChild(row);
      }
      tbody.replaceChildren(sFrag);

      const hasSt = !!next.selectedStyleId;
      sButtons["New style..."].disabled = !own;
      sButtons["Edit..."].disabled = !hasSt;
      for (const k of ["Rename...", "Remove", "Up", "Down"]) {
        sButtons[k].disabled = !own || !hasSt;
      }
    };

    applyState(state);
    return win;
  });
}
