// The interface icons (12.10): each drawn from its SVG (assets/ui-icons/svg/<id>.svg,
// served as icons/<id>.svg) at its size on screen, so it is sharp at any display
// scale. The ids are the old screen's. The icons follow the theme as the old screen's
// PNGs do (legacy_ui/recolor.py): every Claude Classic role color in an SVG is that role's
// color in the theme (a CSS variable, so a theme change recolors them at once), the two
// mixed colors are the same mixes of the theme's roles, and Air and Void keep theirs.
//
// uiIcon(id) gives an element at once; the picture comes in when its SVG has loaded.
// With `second`, the icon's second look (<id>--state2.svg) shows while the pointer is
// on the button it is in, or while the element has the class "hx-chosen".

const ROLE_OF = {
  "#111318": "background", "#0d0f13": "map", "#1a1d24": "panels", "#252a33": "fields",
  "#2a303b": "buttons", "#363d4b": "button-hover", "#2e3440": "borders", "#e6e9ef": "text",
  "#8b93a3": "muted", "#555c69": "disabled", "#5b8cff": "accent", "#7aa2ff": "accent-hover",
  "#ffffff": "on-accent", "#ffb454": "warning", "#8fb3ff": "map-tag",
};
const MIXES = {   // recolor.EXTRA: (role, role, how far from the first to the second)
  "#3a5aa8": "color-mix(in srgb, var(--hx-accent) 55%, var(--hx-panels))",
  "#2a3140": "color-mix(in srgb, var(--hx-buttons) 96%, var(--hx-accent))",
};
const FIXED = new Set(["air", "void"]);   // recolor.FIXED
const PAINTS = ["fill", "stroke", "stop-color"];

const loaded = new Map();   // file name -> Promise of an <svg> to copy, or null
let pending = 0;

// Whether icons are still loading (the test bench waits for them).
export function iconsLoading() {
  return pending > 0;
}

function themed(svg, id) {
  // The file's line breaks are no part of the picture (nor of a control's text).
  const walker = document.createTreeWalker(svg, NodeFilter.SHOW_TEXT);
  const blank = [];
  while (walker.nextNode()) if (!walker.currentNode.nodeValue.trim()) blank.push(walker.currentNode);
  for (const n of blank) n.remove();
  if (FIXED.has(id.replace(/--state2$/, ""))) return svg;
  for (const el of svg.querySelectorAll("*")) {
    for (const attr of PAINTS) {
      const v = (el.getAttribute(attr) || "").trim().toLowerCase();
      const value = ROLE_OF[v] ? `var(--hx-${ROLE_OF[v]})` : MIXES[v];
      if (value) {
        el.removeAttribute(attr);
        el.style.setProperty(attr, value);
      }
    }
  }
  return svg;
}

function load(file) {
  let got = loaded.get(file);
  if (!got) {
    pending += 1;
    got = fetch(`icons/${file}.svg`).then((r) => (r.ok ? r.text() : null)).then((text) => {
      if (!text) return null;
      const doc = new DOMParser().parseFromString(text, "image/svg+xml");
      const svg = doc.documentElement;
      if (!svg || svg.nodeName !== "svg") return null;
      return themed(document.importNode(svg, true), file);
    }).catch(() => null).finally(() => { pending -= 1; });
    loaded.set(file, got);
  }
  return got;
}

function put(holder, file, cls) {
  const id = holder.dataset.icon;
  load(file).then((svg) => {
    if (!svg || holder.dataset.icon !== id) return;   // changed meanwhile
    const copy = svg.cloneNode(true);
    copy.classList.add(cls);
    copy.setAttribute("aria-hidden", "true");
    holder.appendChild(copy);
  });
}

export function uiIcon(id, { second = false } = {}) {
  const el = document.createElement("span");
  el.className = "hx-icon" + (second ? " hx-two" : "");
  el.dataset.icon = id;
  put(el, id, "hx-s1");
  if (second) put(el, `${id}--state2`, "hx-s2");
  return el;
}

// Change the icon an element shows (a chevron that turns, a check that ticks).
export function setIcon(el, id) {
  if (el.dataset.icon === id) return;
  el.dataset.icon = id;
  const second = el.classList.contains("hx-two");
  el.replaceChildren();
  put(el, id, "hx-s1");
  if (second) put(el, `${id}--state2`, "hx-s2");
}
