// Edit > Icon Palettes... (15.12): IconPaletteManager (legacy_ui/icon_palette_dialog.py), Paint only.
import { askText, askYesNo, tellBox } from "./dialogs.js";
import { ToolWindow, el } from "./windows.js";

export async function openIconPalettes(ctx) {
  const frame = ctx.frame;
  const tips = frame.tips;
  const existing = ctx.windows.get("icon-palettes");
  if (existing) {
    existing.bringToFront();
    return existing;
  }

  const init = await ctx.ask("icon_palettes.open");
  if (!init || !init.ok || !init.value) return null;

  let state = init.value;
  let stateSeq = 0;
  let appliedSeq = 0;
  let inFlight = 0;

  return ctx.windows.open("icon-palettes", () => {
    const win = new ToolWindow(ctx.windows, {
      key: "icon-palettes",
      title: "Icon Palettes",
      width: 720,
      minWidth: 640,
      allowModes: ["paint"],
      cls: "hx-icon-palettes-window",
      onMap: (_m, kind) => {
        if ((kind === "snapshot" || kind === "change") && !inFlight) {
          run("icon_palettes.state", {
            paletteId: state.selectedPaletteId,
            iconId: state.selectedIconId,
          });
        }
      },
      onTheme: () => applyState(state),
      onClose: () => { if (unsubPic) unsubPic(); },
    });
    const unsubPic = ctx.onPicture ? ctx.onPicture(() => {
      if (!win.closed && state) applyState(state);
    }) : null;

    const cols = el("div", "hx-pal-cols");
    const left = el("div", "hx-pal-left");
    const right = el("div", "hx-pal-right");
    cols.append(left, right);
    win.content.appendChild(cols);

    // Left column: icon palettes listbox + buttons
    left.appendChild(el("div", "hx-pal-sub", "Icon palettes"));
    const palList = el("div", "hx-pal-list");
    palList.dataset.words = "list";
    palList.tabIndex = 0;
    tips.add(palList, "Icon palettes: click one to pick it");
    left.appendChild(palList);

    const palBtnGrid = el("div", "hx-pal-btns");
    const palButtons = {};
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
          iconId: state.selectedIconId,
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

    palButtons.Use = makeBtn("Use", "Use the one picked", palBtnGrid, () => run("icon_palettes.use"));
    palButtons.New = makeBtn("New", "Make a new one", palBtnGrid, async () => {
      const name = await askText("New icon palette", "Palette name:", "My icons");
      if (name !== null) await run("icon_palettes.new", { name });
    });
    palButtons.Duplicate = makeBtn("Duplicate", "Make a copy of the one picked", palBtnGrid,
      () => run("icon_palettes.duplicate"));
    palButtons.Rename = makeBtn("Rename", "Give the one picked a new name", palBtnGrid, async () => {
      const cur = state.palettes.find((p) => p.id === state.selectedPaletteId);
      if (!cur || cur.builtin) return;
      const name = await askText("Rename icon palette", "Palette name:", cur.name);
      if (name !== null) await run("icon_palettes.rename", { name });
    });
    palButtons.Delete = makeBtn("Delete", "Delete the one picked", palBtnGrid, async () => {
      const cur = state.palettes.find((p) => p.id === state.selectedPaletteId);
      if (!cur || cur.builtin) return;
      if (await askYesNo("Delete icon palette",
        `Delete the icon palette '${cur.name}'?\n\nIcons already stamped on maps stay. You can undo this.`)) {
        await run("icon_palettes.delete");
      }
    });
    palButtons.Up = makeBtn("Up", "Move it up the list", palBtnGrid,
      () => run("icon_palettes.move_palette", { delta: -1 }));
    palButtons.Down = makeBtn("Down", "Move it down the list", palBtnGrid,
      () => run("icon_palettes.move_palette", { delta: 1 }));
    left.appendChild(palBtnGrid);

    const keepBtn = makeBtn("Keep in my icon palettes",
      "Keep this map's icon palette among your own, for every map",
      left, () => run("icon_palettes.keep"));
    keepBtn.classList.add("hx-pal-keep");

    // Right column: title, note, thumbnail grid, selected label, icon action buttons
    const titleEl = el("div", "hx-pal-title");
    const noteEl = el("div", "hx-muted hx-small-text hx-pal-note");
    const gridWrap = el("div", "hx-ipal-wrap");
    const gridEl = el("div", "hx-ipal-grid");
    gridEl.tabIndex = 0;
    gridWrap.appendChild(gridEl);
    const iconLabel = el("div", "hx-muted hx-small-text hx-ipal-label");

    const openSelected = () => {
      if (!state.selectedPaletteId || !state.selectedIconId) return;
      ctx.openPaletteIcon(state.selectedPaletteId, state.selectedIconId);
    };

    const swBtns = el("div", "hx-pal-sw-btns");
    const newIconBtn = makeBtn("New icon...", "Make a new icon", swBtns, async () => {
      if (state.builtin || !state.selectedPaletteId) return;
      const r = await ctx.ask("icon_palettes.new_icon", { paletteId: state.selectedPaletteId });
      const got = r && r.ok ? r.value : null;
      if (!got || !ctx.openPaletteIconDraft) return;
      ctx.openPaletteIconDraft(got.paletteId, got.draft, async (res) => {
        if (res && res.icon) {
          await ctx.ask("stamp_icon", { id: res.icon });
          await run("icon_palettes.state", { paletteId: res.palette, iconId: res.icon });
        }
      });
    });
    const editBtn = makeBtn("Edit...", "Change the one picked", swBtns, openSelected);
    const removeBtn = makeBtn("Remove", "Take the one picked away", swBtns,
      () => run("icon_palettes.remove_icon"));
    const earlierBtn = makeBtn("Earlier", "Move it earlier in the list", swBtns,
      () => run("icon_palettes.move_icon", { delta: -1 }));
    const laterBtn = makeBtn("Later", "Move it later in the list", swBtns,
      () => run("icon_palettes.move_icon", { delta: 1 }));

    right.append(titleEl, noteEl, gridWrap, iconLabel, swBtns);
    win.addButton("Close", () => win.close(), { tip: "Close this window" });

    const applyState = (next) => {
      state = next;
      if (next.iconDefs && ctx.addIcons) ctx.addIcons(next.iconDefs);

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
          run("icon_palettes.state", { paletteId: p.id, iconId: null });
        });
        row.addEventListener("dblclick", () => run("icon_palettes.use", { paletteId: p.id }));
        pFrag.appendChild(row);
      }
      palList.replaceChildren(pFrag);

      titleEl.textContent = next.title || "";
      noteEl.textContent = next.note || "";

      const own = !next.builtin;
      palButtons.Rename.disabled = !own;
      palButtons.Delete.disabled = !own;
      palButtons.Up.disabled = !own;
      palButtons.Down.disabled = !own;
      keepBtn.disabled = !next.canKeep;

      newIconBtn.disabled = !own;
      removeBtn.disabled = !own || !next.selectedIconId;
      earlierBtn.disabled = !own || !next.selectedIconId;
      laterBtn.disabled = !own || !next.selectedIconId;
      editBtn.textContent = own ? "Edit..." : "View...";
      tips.add(editBtn, own ? "Change the one picked" : "Look at the one picked");
      editBtn.disabled = !next.selectedIconId;

      const gFrag = document.createDocumentFragment();
      for (const it of next.icons || []) {
        const selected = it.id === next.selectedIconId;
        const tile = el("div", "hx-ipal-tile" + (selected ? " hx-selected" : ""));
        tile.dataset.id = it.id;
        tile.append(...ctx.iconThumb(it, 40, selected));
        tile.addEventListener("click", () => {
          run("icon_palettes.state", { paletteId: next.selectedPaletteId, iconId: it.id });
        });
        tile.addEventListener("dblclick", () => {
          state.selectedIconId = it.id;
          openSelected();
        });
        gFrag.appendChild(tile);
      }
      gridEl.replaceChildren(gFrag);
      iconLabel.textContent = next.iconLabel || "";
    };

    applyState(state);
    return win;
  });
}
