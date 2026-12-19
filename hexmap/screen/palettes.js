// Edit > Palettes... (15.10): PaletteManager (legacy_ui/palette_dialog.py), Paint only.
import { askText, askYesNo, tellBox } from "./dialogs.js";
import { TagPicker } from "./tags.js";
import { ToolWindow, el } from "./windows.js";

export async function openPalettes(ctx) {
  const frame = ctx.frame;
  const tips = frame.tips;
  const existing = ctx.windows.get("palettes");
  if (existing) {
    existing.bringToFront();
    return existing;
  }

  const init = await ctx.ask("palettes.open");
  if (!init || !init.ok || !init.value) return null;

  return ctx.windows.open("palettes", () => {
    let state = init.value;
    let picker = null;

    const root = el("div", "hx-pal-cols");
    const left = el("div", "hx-pal-left");
    const right = el("div", "hx-pal-right");
    root.append(left, right);

    // Left: palette list + management buttons + Keep in my palettes
    left.appendChild(el("div", "hx-pal-sub", "Palettes"));
    const palList = el("div", "hx-pal-list");
    palList.dataset.words = "list";
    palList.tabIndex = 0;
    tips.add(palList, "Palettes: click one to pick it");
    palList.addEventListener("dblclick", () => runPal("palettes.use"));

    const palGrid = el("div", "hx-pal-btns");
    const palBtn = (label, tip, fn) => {
      const b = el("button", "hx-button hx-small", label);
      b.type = "button";
      tips.add(b, tip);
      b.addEventListener("click", fn);
      palGrid.appendChild(b);
      return b;
    };

    let stateSeq = 0;
    let appliedSeq = 0;
    let inFlight = 0;
    const runOp = async (op, args = {}) => {
      const mySeq = ++stateSeq;
      const isStatePoll = op === "palettes.state" && !("paletteId" in args) && !("swatchId" in args);
      if (!isStatePoll) inFlight += 1;
      try {
        const r = await ctx.ask(op, Object.assign({
          paletteId: state.selectedPaletteId,
          swatchId: state.selectedSwatchId,
        }, args));
        const v = r && r.ok ? r.value : null;
        if (v && v.pillow && ctx.needPillow) {
          ctx.needPillow(v.pillow, () => !winClosed && runOp(op, args));
        } else if (v && v.tell) {
          await tellBox(v.tell.title, v.tell.text);
        } else if (v && v.palettes) {
          if (mySeq > appliedSeq && !(isStatePoll && mySeq < stateSeq)) {
            appliedSeq = mySeq;
            applyState(v);
          }
        }
        return v;
      } finally {
        if (!isStatePoll) inFlight -= 1;
      }
    };

    const runPal = (op, extra = {}) => runOp(op, extra);

    palBtn("Use", "Use the one picked", () => runPal("palettes.use"));
    palBtn("New", "Make a new one", async () => {
      const name = await askText("New palette", "Palette name:", "My palette");
      if (name !== null && !winClosed) await runPal("palettes.new", { name });
    });
    palBtn("Duplicate", "Make a copy of the one picked", () => runPal("palettes.duplicate"));
    const renameBtn = palBtn("Rename", "Give the one picked a new name", async () => {
      const pal = state.palettes.find((p) => p.id === state.selectedPaletteId);
      if (!pal || pal.builtin) return;
      const name = await askText("Rename palette", "Palette name:", pal.name);
      if (name !== null && !winClosed) await runPal("palettes.rename", { name });
    });
    const deleteBtn = palBtn("Delete", "Delete the one picked", async () => {
      const pal = state.palettes.find((p) => p.id === state.selectedPaletteId);
      if (!pal || pal.builtin) return;
      const yes = await askYesNo("Delete palette",
        `Delete the palette '${pal.name}'?\n\nPaint already on maps stays. You can undo this.`);
      if (yes && !winClosed) await runPal("palettes.delete");
    });
    palBtn("Import...", "Read one from a file", () => runPal("palettes.import"));
    palBtn("Export...", "Write it to a file", () => runPal("palettes.export"));

    const keepBtn = el("button", "hx-button hx-small hx-pal-keep", "Keep in my palettes");
    keepBtn.type = "button";
    tips.add(keepBtn, "Keep this map's palette among your own, for every map");
    keepBtn.addEventListener("click", () => runPal("palettes.keep"));

    left.append(palList, palGrid, keepBtn);

    // Right: palette title, note, swatch table, swatch buttons, swatch tags
    const palTitle = el("div", "hx-pal-title");
    const palNote = el("div", "hx-muted hx-small-text hx-pal-note");

    const table = el("div", "hx-pal-table");
    const thead = el("div", "hx-pal-thead");
    thead.append(
      el("div", "hx-pal-col-sw", "Swatch"),
      el("div", "hx-pal-col-kind", "Kind"),
      el("div", "hx-pal-col-tags", "Tags"),
    );
    const tbody = el("div", "hx-pal-tbody");
    tbody.dataset.words = "list";
    table.append(thead, tbody);

    const colPicker = el("input", "hx-marker-picker");
    colPicker.type = "color";
    colPicker.addEventListener("change", () => runPal("palettes.add_color", { color: colPicker.value }));

    const swRow = el("div", "hx-pal-sw-btns");
    const swBtn = (label, tip, fn) => {
      const b = el("button", "hx-button hx-small", label);
      b.type = "button";
      tips.add(b, tip);
      b.addEventListener("click", fn);
      swRow.appendChild(b);
      return b;
    };
    const openSelectedSwatch = () => {
      if (!state.selectedPaletteId || !state.selectedSwatchId) return;
      ctx.openSwatchEditor(state.selectedPaletteId, state.selectedSwatchId);
    };
    tbody.addEventListener("dblclick", openSelectedSwatch);

    const addColorBtn = swBtn("Add color...", "Add a color swatch", () => {
      const color = ctx.currentColor();   // the Paintbrush's, as app.current_color
      if (color) colPicker.value = color;
      colPicker.click();
    });
    const addPhotoBtn = swBtn("Add photo...", "Add a photo swatch", () => runPal("palettes.add_photo"));
    const editBtn = el("button", "hx-button hx-small", "View...");
    editBtn.type = "button";
    tips.add(editBtn, () => (state.paletteBuiltin ? "Look at the one picked" : "Change the one picked"));
    editBtn.addEventListener("click", openSelectedSwatch);
    swRow.appendChild(editBtn);
    const removeBtn = swBtn("Remove", "Take the one picked away", () => runPal("palettes.remove"));
    const upBtn = swBtn("Up", "Move it up the list", () => runPal("palettes.move", { delta: -1 }));
    const downBtn = swBtn("Down", "Move it down the list", () => runPal("palettes.move", { delta: 1 }));

    const tagHead = el("div", "hx-pal-sub hx-pal-tag-head", "Tags of the selected swatch");
    picker = new TagPicker(ctx.tagPiece, {
      rows: 6,
      onChange: async (tags) => {
        if (winClosed || !state.canEditSwatchTags) return;
        const r = await ctx.ask("palettes.set_tags", {
          paletteId: state.selectedPaletteId,
          swatchId: state.selectedSwatchId,
          tags,
        });
        let val = r && r.ok ? r.value : null;
        if (val && val.ask) {
          const link = await askYesNo(val.ask.title, val.ask.text);
          const r2 = await ctx.ask("palettes.set_tags", {
            paletteId: state.selectedPaletteId,
            swatchId: state.selectedSwatchId,
            tags,
            link,
          });
          val = r2 && r2.ok ? r2.value : null;
        }
        if (val && val.tell) await tellBox(val.tell.title, val.tell.text);
        else if (val && val.palettes) applyState(val);
        else await runPal("palettes.state");
      },
    });
    const tagNote = el("div", "hx-muted hx-small-text hx-pal-tag-note");

    right.append(palTitle, palNote, table, colPicker, swRow, tagHead, picker.el, tagNote);

    let winClosed = false;
    const applyState = (next) => {
      state = next;

      // Palette list
      const pFrag = document.createDocumentFragment();
      for (const pal of state.palettes) {
        const row = el("div", "hx-pal-item"
          + (pal.builtin ? " hx-muted" : "")
          + (pal.id === state.selectedPaletteId ? " hx-selected" : ""),
          pal.label);
        row.dataset.id = pal.id;
        row.addEventListener("click", () => runOp("palettes.state", { paletteId: pal.id, swatchId: null }));
        pFrag.appendChild(row);
      }
      palList.replaceChildren(pFrag);

      // As today, Rename and Delete stay enabled and do nothing on a built-in palette.
      keepBtn.disabled = !state.canKeep;

      palTitle.textContent = state.paletteName || "";
      palNote.textContent = state.note || "";

      // Swatch rows with live canvas thumbnails from SwatchTool.chip
      const sFrag = document.createDocumentFragment();
      for (const sw of state.swatches) {
        const row = el("div", "hx-pal-row" + (sw.id === state.selectedSwatchId ? " hx-selected" : ""));
        row.dataset.id = sw.id;
        const swCell = el("div", "hx-pal-col-sw hx-pal-swcell");
        if (ctx.swatchChip) swCell.appendChild(ctx.swatchChip(sw.chip, 18));
        swCell.appendChild(el("span", "hx-pal-swname", sw.name));
        row.append(
          swCell,
          el("div", "hx-pal-col-kind", sw.kindText),
          el("div", "hx-pal-col-tags", sw.tagsText),
        );
        row.addEventListener("click", () => runOp("palettes.state", {
          paletteId: state.selectedPaletteId,
          swatchId: sw.id,
        }));
        sFrag.appendChild(row);
      }
      tbody.replaceChildren(sFrag);

      // As today: the swatch buttons are greyed out on a built-in palette only, and
      // View... / Edit... never is (each does nothing while no swatch is picked).
      const builtin = !!state.paletteBuiltin;
      addColorBtn.disabled = builtin;
      addPhotoBtn.disabled = builtin;
      editBtn.textContent = builtin ? "View..." : "Edit...";
      removeBtn.disabled = builtin;
      upBtn.disabled = builtin;
      downBtn.disabled = builtin;

      picker.setTags(state.selectedTags || []);
      picker.setEnabled(!!state.canEditSwatchTags);
      tagNote.textContent = state.tagNote || "";
      win.layout();
    };

    const win = new ToolWindow(ctx.windows, {
      key: "palettes",
      title: "Palettes",
      width: 780,
      minWidth: 660,
      allowModes: ["paint"],
      cls: "hx-palettes-window",
      onMap: (_m, kind) => {
        if (!winClosed && !inFlight && (kind === "snapshot" || kind === "change")) runPal("palettes.state");
      },
      onClose: () => {
        winClosed = true;
        if (picker) picker.close();
      },
    });
    win.content.appendChild(root);
    win.addButton("Close", () => win.close(), { tip: "Close this window" });

    applyState(state);
    return win;
  });
}
