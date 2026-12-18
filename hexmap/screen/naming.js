// Edit > Placeholder Names... (15.06): template, scope, capitalization, two live examples,
// debounced preview with stale-reply discard, and TagPicker checklist.
import { takeTyping, tellBox } from "./dialogs.js";
import { Description } from "./panels.js";
import { chipIcons } from "./swatches.js";
import { TagPicker } from "./tags.js";
import { ToolWindow, el } from "./windows.js";

const SYNTAX =
  "{category:N} is the hex's tag at depth N in that category (the category itself is 1). "
  + "Alternatives are separated by |; the first one whose placeholders all have a tag is used. "
  + "{swatch} is the name of the swatch the hex is painted with (Air and Void too); a custom color "
  + "or no paint has none. Write \\{ \\} \\| \\: or \\\\ for those characters as plain text, also "
  + "inside a category name. One category per template.";

const HEX_CANVAS_SIZE = 96;
const DEBOUNCE_MS = 120;

function cssVar(name, fallback) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

function drawSelectedHex(canvas, sel, pointy, ctx) {
  const dpr = window.devicePixelRatio || 1;
  const s = HEX_CANVAS_SIZE;
  canvas.style.width = `${s}px`;
  canvas.style.height = `${s}px`;
  const px = Math.round(s * dpr);
  if (canvas.width !== px || canvas.height !== px) {
    canvas.width = px;
    canvas.height = px;
  }
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, s, s);
  if (!sel) return;

  const cx = s / 2;
  const cy = s / 2;
  const r = s * 0.46;
  const mapBg = cssVar("--hx-map", "#0d0f13");
  const border = cssVar("--hx-fields", "#252a33");
  g.beginPath();
  for (let i = 0; i < 6; i++) {
    const a = ((60 * i - (pointy ? 30 : 0)) * Math.PI) / 180;
    const vx = cx + r * Math.cos(a);
    const vy = cy + r * Math.sin(a);
    if (i) g.lineTo(vx, vy);
    else g.moveTo(vx, vy);
  }
  g.closePath();
  g.fillStyle = sel.hole ? mapBg : (sel.fill || ctx.emptyColor());
  g.fill();
  g.lineWidth = 2;
  g.strokeStyle = border;
  g.stroke();

  if (sel.icons && sel.icons.length && ctx.iconLayer) {
    chipIcons(ctx.iconLayer, g, sel.icons, cx, cy, r, dpr, pointy);
  }
}

export function openNaming(ctx) {
  return ctx.windows.open("placeholder-names", () => {
    const frame = ctx.frame;
    let state = null;
    let lastPreview = null;
    let scope = "all";
    let titleCase = true;
    let hasProblem = false;
    let timer = null;
    let reqSeq = 0;
    let closed = false;
    let tagPicker = null;
    let saveBtn = null;
    let unsubPic = null;

    const win = new ToolWindow(ctx.windows, {
      key: "placeholder-names",
      title: "Placeholder names",
      width: 820,
      minWidth: 520,
      allowModes: ["paint"],
      cls: "hx-naming-window",
      onMap: (_m, kind) => {
        if (closed) return;
        if (kind === "snapshot") loadState();
        else schedulePreview(0);
      },
      onTheme: () => drawSelectedHex(hexCanvas, lastPreview && lastPreview.selected,
        lastPreview ? lastPreview.pointy : true, ctx),
      onClose: () => {
        closed = true;
        if (unsubPic) unsubPic();
        if (timer !== null) clearTimeout(timer);
        if (tagPicker) tagPicker.close();
      },
    });

    const helpDesc = new Description(frame, "names.help");
    helpDesc.set([
      "Unnamed hexes are called by this template.",
      "A name you type always wins, and placeholders are never stored as names.",
    ]);

    // Use for scope
    const scopeRow = el("div", "hx-nm-row");
    scopeRow.appendChild(el("span", "hx-nm-row-label", "Use for"));
    const scopeRadios = {};
    for (const [val, label] of [["all", "All maps (the default)"], ["map", "This map only"]]) {
      const r = frame.radio(label, () => setScope(val));
      r.el.dataset.scope = val;
      frame.tips.add(r.el, `Choose \u201c${label}\u201d`);
      scopeRow.appendChild(r.el);
      scopeRadios[val] = r;
    }

    const tplSub = el("div", "hx-nm-sub", "Template");
    const entry = el("input", "hx-entry hx-nm-entry");
    entry.type = "text";
    entry.spellcheck = false;
    entry.autocomplete = "off";
    frame.tips.add(entry, "Template: type here");

    const synDesc = new Description(frame, "names.syntax");
    synDesc.set([SYNTAX, ""]);

    // Capitalization
    const capRow = el("div", "hx-nm-row");
    capRow.appendChild(el("span", "hx-nm-row-label", "Capitalization"));
    const capRadios = {};
    for (const [val, label] of [[true, "Title Case"], [false, "As typed"]]) {
      const r = frame.radio(label, () => {
        titleCase = val;
        capRadios[true].set(titleCase);
        capRadios[false].set(!titleCase);
        schedulePreview(0);
      });
      r.el.dataset.cap = val ? "title" : "raw";
      frame.tips.add(r.el, `Choose \u201c${label}\u201d`);
      capRow.appendChild(r.el);
      capRadios[val] = r;
    }

    const errEl = el("div", "hx-nm-error hx-hidden");

    // Live examples (Selected hex + Test hex with TagPicker)
    const exSub = el("div", "hx-nm-sub", "Live example");
    const exCols = el("div", "hx-nm-examples");

    const selCol = el("div", "hx-nm-col");
    selCol.appendChild(el("div", "hx-muted", "The selected hex"));
    const selRow = el("div", "hx-nm-sel-row");
    const hexCanvas = el("canvas", "hx-nm-hex");
    const selWords = el("div", "hx-nm-sel-words");
    const selTitle = el("div", "hx-nm-big hx-muted", "No hex selected");
    const selTags = el("div", "hx-muted", "Select a hex on the map to see it here.");
    selWords.append(selTitle, selTags);
    selRow.append(hexCanvas, selWords);
    selCol.appendChild(selRow);

    const testCol = el("div", "hx-nm-col");
    testCol.appendChild(el("div", "hx-muted", "A test hex: tick its tags"));
    tagPicker = new TagPicker(ctx.tagPiece, {
      rows: 5,
      onChange: () => schedulePreview(0),
    });
    const testTitle = el("div", "hx-nm-big hx-nm-test-title");
    testCol.append(tagPicker.el, testTitle);
    exCols.append(selCol, testCol);

    // Preview table
    const pvSub = el("div", "hx-nm-sub", "Preview");
    const pvTable = el("div", "hx-nm-table");
    pvTable.dataset.words = "list";
    const pvHead = el("div", "hx-nm-table-head");
    pvHead.append(
      el("span", "hx-nm-col-hex", "Hex"),
      el("span", "hx-nm-col-tags", "Tags"),
      el("span", "hx-nm-col-name", "Placeholder"),
    );
    const pvBody = el("div", "hx-nm-table-body");
    pvTable.append(pvHead, pvBody);

    win.content.append(
      helpDesc.el, scopeRow, tplSub, entry, synDesc.el, capRow, errEl,
      exSub, exCols, pvSub, pvTable,
    );

    const doSave = async () => {
      if (hasProblem) return;
      const r = await ctx.ask("naming.save", {
        scope,
        template: entry.value,
        title: titleCase,
      });
      if (!r || !r.ok) {
        await tellBox("Placeholder names", (r && r.error) || "Could not save placeholder names.");
        return;
      }
      win.close();
    };

    saveBtn = win.addButton("Save", doSave, { main: true, tip: "Save it" });
    win.addButton("Cancel", () => win.close(), { tip: "Close without changing anything" });

    win.floater.el.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !e.ctrlKey && !e.altKey) {
        if (e.target && e.target.closest && e.target.closest(".hx-tag-picker")) return;
        e.preventDefault();
        doSave();
      }
    });

    entry.addEventListener("input", () => schedulePreview(DEBOUNCE_MS));

    unsubPic = ctx.iconLayer && ctx.iconLayer.onPicture
      ? ctx.iconLayer.onPicture(() => lastPreview && drawSelectedHex(hexCanvas, lastPreview.selected, lastPreview.pointy, ctx))
      : null;

    const applyPreview = (pv) => {
      lastPreview = pv;
      if (pv.icons && ctx.iconLayer) ctx.iconLayer.add(pv.icons);
      hasProblem = !!pv.problem;
      errEl.textContent = pv.problem || "";
      errEl.classList.toggle("hx-hidden", !pv.problem);
      if (saveBtn) saveBtn.disabled = hasProblem;

      drawSelectedHex(hexCanvas, pv.selected, pv.pointy, ctx);
      if (!pv.selected) {
        selTitle.textContent = "No hex selected";
        selTitle.classList.add("hx-muted");
        selTags.textContent = "Select a hex on the map to see it here.";
      } else {
        selTitle.textContent = pv.selected.titleText;
        selTitle.classList.toggle("hx-muted", !!pv.selected.titleMuted);
        selTags.textContent = pv.selected.tagsText;
      }

      testTitle.textContent = pv.testName || "";
      testTitle.classList.toggle("hx-muted", !!pv.testMuted);

      if (!pv.problem) {
        const frag = document.createDocumentFragment();
        for (const row of pv.samples || []) {
          const line = el("div", "hx-nm-table-row");
          line.append(
            el("span", "hx-nm-col-hex", row.hex),
            el("span", "hx-nm-col-tags", row.tags),
            el("span", "hx-nm-col-name", row.placeholder),
          );
          frag.appendChild(line);
        }
        pvBody.replaceChildren(frag);
      }
      win.layout();
    };

    const fetchPreview = async () => {
      if (closed) return;
      timer = null;
      const mySeq = ++reqSeq;
      const anchor = ctx.anchor ? ctx.anchor() : null;
      const r = await ctx.ask("naming.preview", {
        template: entry.value,
        title: titleCase,
        testTags: tagPicker ? tagPicker.value() : [],
        anchor,
      });
      if (closed || mySeq !== reqSeq || !r || !r.ok || !r.value) return;
      applyPreview(r.value);
    };

    const schedulePreview = (delay = DEBOUNCE_MS) => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
      if (delay <= 0) {
        fetchPreview();
        return;
      }
      timer = setTimeout(fetchPreview, delay);
    };

    const setScope = (val) => {
      scope = val;
      scopeRadios.all.set(scope === "all");
      scopeRadios.map.set(scope === "map");
      if (state) {
        const src = scope === "all" ? state.globalNaming : (state.mapNaming || state.globalNaming);
        entry.value = src.template || "";
        titleCase = !!src.title;
        capRadios[true].set(titleCase);
        capRadios[false].set(!titleCase);
        schedulePreview(0);
      }
    };

    const loadState = async () => {
      const r = await ctx.ask("naming.state");
      if (closed || !r || !r.ok || !r.value) return;
      state = r.value;
      scope = state.scope || "all";
      const src = scope === "map" && state.mapNaming ? state.mapNaming : state.globalNaming;
      entry.value = (src && src.template) || "";
      titleCase = src ? !!src.title : true;
      scopeRadios.all.set(scope === "all");
      scopeRadios.map.set(scope === "map");
      capRadios[true].set(titleCase);
      capRadios[false].set(!titleCase);
      await fetchPreview();
      takeTyping(entry);
    };

    loadState();
    return win;
  });
}
