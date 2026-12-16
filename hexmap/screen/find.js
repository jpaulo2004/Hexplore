// Find (Stage 14b): the left panel's Find section and the Find bar over the map
// (`hexmap/legacy_ui/find_panel.py`, `overlay_column.FindBar`). Both share one
// search state backed by the engine (`door_find.py` / `Document.search`).

import { uiIcon } from "./uiicons.js";

export const BUILT = true;

const SEARCH_DELAY_MS = 150;
// Once the hexes stop changing (a stroke pauses), the search is made again, as today.
const CHANGED_DELAY_MS = 250;
const EMPTY_BAR_COUNT = "Type to search, or pick tags.";
const NO_TAGS_LABEL = "No tags are used in this map yet";

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function button(text, cls) {
  const b = el("button", cls, text);
  b.type = "button";
  return b;
}

export function start(ctx) {
  const state = {
    query: "",
    selectedTags: new Set(),
    tags: [],       // [[tid, path], ...]
    dim: true,      // matches legacy app.dim_var default
    outline: false, // matches legacy app.highlight_var default
    hexes: [],      // all matching [q, r] on this sheet
    items: [],      // up to maxResults {h: [q, r], name, named}
    total: 0,
    maxResults: 1000,
    index: -1,
    timer: null,         // the search waiting to be made, and whether it waits for the
    waitsForMap: false,  // map to stop changing (else for the typing to pause)
    searchSeq: 0,
    tagsSeq: 0,
  };

  function isActive() {
    return Boolean(state.query.trim() || state.selectedTags.size);
  }

  function countText() {
    if (!isActive()) return "";
    if (state.total > state.maxResults) {
      return `${state.total} matches (showing the first ${state.maxResults})`;
    }
    return `${state.total} match${state.total === 1 ? "" : "es"}`;
  }

  // How a match is listed: its name (or placeholder) and its coordinates, written as the
  // map's labels write them.
  function resultText(item) {
    return `${item.name}   (${ctx.map.labelText(item.h[0], item.h[1])})`;
  }

  function applyMapFind() {
    ctx.setFind({ hexes: state.hexes, dim: state.dim, outline: state.outline });
  }

  // ------------------------------------------------------------ Find section
  const secRoot = el("div", "hx-find-section");
  secRoot.appendChild(el("div", "hx-find-label", "Search names, tags, notes and field values"));
  const secInput = el("input", "hx-entry hx-find-input");
  secInput.type = "text";
  ctx.tips.add(secInput, "Type to search the hexes{key:find.focus}");
  secRoot.appendChild(secInput);

  secRoot.appendChild(el("div", "hx-find-label", "Hexes with any of these tags"));
  const secTagList = el("div", "hx-find-list hx-find-tags-list");
  secTagList.setAttribute("role", "listbox");
  secTagList.setAttribute("aria-multiselectable", "true");
  ctx.tips.add(secTagList, "Find hexes with any of the tags picked (click to pick several)");
  secRoot.appendChild(secTagList);

  const secRow = el("div", "hx-find-row");
  const secDim = ctx.frame.checkbox("Dim others", () => toggleDim());
  secDim.set(state.dim);
  ctx.tips.add(secDim.el, "Dim the hexes not found");
  const secHighlight = ctx.frame.checkbox("Highlight", () => toggleOutline());
  secHighlight.set(state.outline);
  ctx.tips.add(secHighlight.el, "Outline the hexes found on the map");
  const secClear = button("Clear", "hx-button hx-small hx-find-clear");
  ctx.tips.add(secClear, "Clear the search");
  secClear.addEventListener("click", () => clear());
  secRow.append(secDim.el, secHighlight.el, secClear);
  secRoot.appendChild(secRow);

  const secCount = el("div", "hx-muted hx-small-text hx-find-count");
  secRoot.appendChild(secCount);

  const secResults = el("div", "hx-find-list hx-find-results-list");
  secResults.setAttribute("role", "listbox");
  ctx.tips.add(secResults, "The hexes found: click one to go to it");
  secRoot.appendChild(secResults);
  ctx.section.body.replaceChildren(secRoot);

  // ------------------------------------------------------------ Find bar
  const barRoot = el("div", "hx-find-bar");
  const barInput = el("input", "hx-entry hx-find-input hx-find-bar-input");
  barInput.type = "text";
  ctx.tips.add(barInput, "type here");
  barRoot.appendChild(barInput);

  const barRow = el("div", "hx-find-bar-row");
  const barTagsBtn = button("", "hx-button hx-small hx-find-tags-btn");
  const barTagsLabel = el("span", "", "Tags");
  barTagsBtn.append(barTagsLabel, uiIcon("ttk-combo-arrow"));
  ctx.tips.add(barTagsBtn, "Search by tags");
  barTagsBtn.addEventListener("click", () => openTagsMenu());

  const barDim = ctx.frame.checkbox("Dim others", () => toggleDim());
  barDim.set(state.dim);
  ctx.tips.add(barDim.el, "Dim the hexes not found");
  const barHighlight = ctx.frame.checkbox("Highlight", () => toggleOutline());
  barHighlight.set(state.outline);
  ctx.tips.add(barHighlight.el, "Outline the hexes found on the map");
  const barClear = button("Clear", "hx-button hx-small hx-find-clear");
  ctx.tips.add(barClear, "Clear the search");
  barClear.addEventListener("click", () => clear());
  barRow.append(barTagsBtn, barDim.el, barHighlight.el, barClear);
  barRoot.appendChild(barRow);

  const barNav = el("div", "hx-find-bar-nav");
  const barCount = el("div", "hx-muted hx-small-text hx-find-bar-count", EMPTY_BAR_COUNT);
  const barPrev = button("Prev", "hx-button hx-small");
  barPrev.disabled = true;
  ctx.tips.add(barPrev, "Go to the hex found before");
  barPrev.addEventListener("click", () => step(-1));
  const barNext = button("Next", "hx-button hx-small");
  barNext.disabled = true;
  ctx.tips.add(barNext, "Go to the next hex found");
  barNext.addEventListener("click", () => step(1));
  barNav.append(barCount, barPrev, barNext);
  barRoot.appendChild(barNav);

  const barResults = el("div", "hx-find-list hx-find-bar-results hx-hidden");
  barResults.setAttribute("role", "listbox");
  barRoot.appendChild(barResults);
  ctx.bar.body.replaceChildren(barRoot);

  // ------------------------------------------------------------ rendering
  function renderTags() {
    const valid = new Set(state.tags.map(([tid]) => tid));
    for (const tid of [...state.selectedTags]) {
      if (!valid.has(tid)) state.selectedTags.delete(tid);
    }
    const frag = document.createDocumentFragment();
    for (const [tid, path] of state.tags) {
      const row = el("div", "hx-find-item", path);
      row.setAttribute("role", "option");
      row.dataset.tag = tid;
      const chosen = state.selectedTags.has(tid);
      row.classList.toggle("hx-selected", chosen);
      row.setAttribute("aria-selected", chosen ? "true" : "false");
      row.addEventListener("click", () => toggleTag(tid));
      frag.appendChild(row);
    }
    secTagList.replaceChildren(frag);
    const n = state.selectedTags.size;
    barTagsLabel.textContent = n ? `Tags (${n})` : "Tags";
  }

  function buildResultItems(container, forBar) {
    const frag = document.createDocumentFragment();
    state.items.forEach((item, i) => {
      const row = el("div", "hx-find-item" + (item.named ? "" : " hx-muted"), resultText(item));
      row.setAttribute("role", "option");
      row.dataset.index = String(i);
      const selected = i === state.index;
      row.classList.toggle("hx-selected", selected);
      row.setAttribute("aria-selected", selected ? "true" : "false");
      row.addEventListener("click", () => pickResult(i, forBar));
      frag.appendChild(row);
    });
    container.replaceChildren(frag);
  }

  function renderResults() {
    buildResultItems(secResults, false);
    buildResultItems(barResults, true);
    const count = countText();
    secCount.textContent = count;
    barCount.textContent = count || EMPTY_BAR_COUNT;
    const has = state.items.length > 0;
    barPrev.disabled = !has;
    barNext.disabled = !has;
    barResults.classList.toggle("hx-hidden", !has);
  }

  // The coordinate style changed: the rows shown say so, in place (nothing is searched).
  function rewriteResults() {
    for (const list of [secResults, barResults]) {
      state.items.forEach((item, i) => { list.children[i].textContent = resultText(item); });
    }
  }

  function syncSelection(scrollBar) {
    for (const list of [secResults, barResults]) {
      const children = list.children;
      for (let i = 0; i < children.length; i++) {
        const selected = i === state.index;
        children[i].classList.toggle("hx-selected", selected);
        children[i].setAttribute("aria-selected", selected ? "true" : "false");
      }
    }
    if (state.index >= 0) {
      const target = (scrollBar ? barResults : secResults).children[state.index];
      if (target) target.scrollIntoView({ block: "nearest" });
    }
  }

  function syncChecks() {
    secDim.set(state.dim);
    barDim.set(state.dim);
    secHighlight.set(state.outline);
    barHighlight.set(state.outline);
  }

  // ------------------------------------------------------------ actions
  function pickResult(i, fromBar) {
    if (i < 0 || i >= state.items.length) return;
    state.index = i;
    syncSelection(fromBar);
    ctx.goToHex(state.items[i].h);
  }

  function step(delta) {
    const shown = state.items.length;
    if (!shown) return;
    state.index = ((state.index + delta) % shown + shown) % shown;
    syncSelection(true);
    ctx.goToHex(state.items[state.index].h);
  }

  function toggleTag(tid) {
    if (state.selectedTags.has(tid)) state.selectedTags.delete(tid);
    else state.selectedTags.add(tid);
    renderTags();
    runSearch();
  }

  function openTagsMenu() {
    const menu = ctx.frame.menubar;
    const rect = barTagsBtn.getBoundingClientRect();
    menu.close();
    const items = state.tags.length
      ? state.tags.map(([tid, path]) => ({
        label: path,
        check: () => state.selectedTags.has(tid),
        run: () => toggleTag(tid),
      }))
      : [{ label: NO_TAGS_LABEL, enabled: () => false }];
    menu.popup(items, rect.left, rect.bottom, null);
  }

  function toggleDim() {
    state.dim = !state.dim;
    syncChecks();
    applyMapFind();
  }

  function toggleOutline() {
    state.outline = !state.outline;
    syncChecks();
    applyMapFind();
  }

  function clearTimer() {
    if (state.timer !== null) {
      clearTimeout(state.timer);
      state.timer = null;
    }
  }

  function clear() {
    clearTimer();
    state.searchSeq += 1;
    state.query = "";
    secInput.value = "";
    barInput.value = "";
    state.selectedTags.clear();
    state.hexes = [];
    state.items = [];
    state.total = 0;
    state.index = -1;
    renderTags();
    renderResults();
    applyMapFind();
  }

  function scheduleSearch(delay, again = false) {
    clearTimer();
    state.waitsForMap = again;
    state.timer = setTimeout(() => {
      state.timer = null;
      runSearch(again);
    }, delay);
  }

  // Search now. `again`: the map changed under the same search, so the match gone to
  // keeps its place when the same hexes are found.
  function runSearch(again = false) {
    clearTimer();
    const seq = ++state.searchSeq;
    if (!isActive()) {
      state.hexes = [];
      state.items = [];
      state.total = 0;
      state.index = -1;
      renderResults();
      applyMapFind();
      return null;
    }
    return ctx.link.request("find.search", {
      text: state.query,
      tags: [...state.selectedTags],
    }).then((r) => {
      if (seq !== state.searchSeq || !r || !r.ok || !r.value) return;
      const v = r.value;
      if (Array.isArray(v.tags)) {
        state.tags = v.tags;
        renderTags();
      }
      const before = JSON.stringify(state.hexes);
      state.hexes = Array.isArray(v.hexes) ? v.hexes : [];
      if (!again || JSON.stringify(state.hexes) !== before) state.index = -1;
      state.items = Array.isArray(v.items) ? v.items : [];
      state.total = typeof v.total === "number" ? v.total : state.items.length;
      state.maxResults = typeof v.max === "number" ? v.max : 1000;
      renderResults();
      applyMapFind();
    }).catch(() => {});
  }

  function refreshTags() {
    const seq = ++state.tagsSeq;
    return ctx.link.request("find.tags", {}).then((r) => {
      if (seq !== state.tagsSeq || !r || !r.ok || !r.value) return;
      if (Array.isArray(r.value.tags)) {
        state.tags = r.value.tags;
        renderTags();
      }
    }).catch(() => {});
  }

  function onInputChange(source, other) {
    state.query = source.value;
    other.value = state.query;
    scheduleSearch(SEARCH_DELAY_MS);
  }

  secInput.addEventListener("input", () => onInputChange(secInput, barInput));
  barInput.addEventListener("input", () => onInputChange(barInput, secInput));
  secInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      state.query = secInput.value;
      barInput.value = state.query;
      runSearch();
    }
  });
  barInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      step(1);
    } else if (e.key === "Escape") {
      e.preventDefault();
      barInput.blur();
    }
  });

  ctx.onChange((m, kind) => {
    if (kind === "snapshot") {
      if (isActive()) runSearch();
      else {
        applyMapFind();
        refreshTags();
      }
      return;
    }
    if (isActive()) {
      // A search typed meanwhile isn't put off by the map changing.
      if (m.find && (state.timer === null || state.waitsForMap)) {
        scheduleSearch(CHANGED_DELAY_MS, true);
      }
    } else if (m.tags) refreshTags();   // the tags in this map may have changed
  });
  // "view" is also told of pans and zooms: only another coordinate style matters here.
  let lastStyle = ctx.coordMode();
  ctx.map.on("view", () => {
    if (ctx.coordMode() === lastStyle) return;
    lastStyle = ctx.coordMode();
    rewriteResults();
  });

  function focus() {
    if (ctx.map.mode !== "paint") {
      ctx.frame.stash.unstash("find");
      ctx.showBar();
      barInput.focus();
      barInput.select();
      return;
    }
    ctx.frame.stash.unstash("section:Find");
    if (ctx.section.out()) {   // popped out: it is already in view (7.28)
      secInput.ownerDocument.defaultView.focus();   // a window of its own, perhaps
    } else {
      if (ctx.frame.left.collapsed) ctx.frame.showLeft(true);
      if (ctx.section.folded()) ctx.section.toggle();
      ctx.section.el.scrollIntoView({ block: "nearest" });
    }
    secInput.focus();
    secInput.select();
  }

  renderTags();
  renderResults();

  return { focus, clear, active: isActive };
}
