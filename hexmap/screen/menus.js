// The menu bar (12.10), drawn by the screen in the theme's colors: each command with its
// key in the layout in use (its first key, as the old screen's menus show it), ticks
// and dots for what is on, submenus, headings and lines. A menu opens with a click on
// its name (or F10, as Tk opens the first menu today: main.js); while one is open, the pointer
// moves between the menus; the arrows, Enter and Esc work in it, and keys go to the menu
// while it is open, not to the map.
//
// An item is {label, cid, run, check, radio, enabled, items, picture} or {sep: true} or
// {heading: "Dark"}. `check` and `radio` are functions saying whether it is on;
// `items` (an array or a function giving one) makes a submenu.

const TICK = "M2.5 7.5 L5.5 10.5 L11.5 3.5";
const SUB_DELAY = 150;

function svgMark(kind) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("width", "14");
  svg.setAttribute("height", "14");
  svg.setAttribute("viewBox", "0 0 14 14");
  if (kind === "check") {
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", TICK);
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", "currentColor");
    p.setAttribute("stroke-width", "1.8");
    p.setAttribute("stroke-linecap", "round");
    p.setAttribute("stroke-linejoin", "round");
    svg.appendChild(p);
  } else if (kind === "radio") {
    const c = document.createElementNS(ns, "circle");
    c.setAttribute("cx", "7");
    c.setAttribute("cy", "7");
    c.setAttribute("r", "3");
    c.setAttribute("fill", "currentColor");
    svg.appendChild(c);
  } else {   // a submenu's arrow
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", "M5 3 L9 7 L5 11 Z");
    p.setAttribute("fill", "currentColor");
    svg.appendChild(p);
  }
  return svg;
}

function itemsOf(item) {
  return typeof item.items === "function" ? item.items() : item.items;
}

export class MenuBar {
  constructor(host, keyLabel) {
    this.keyLabel = keyLabel;   // fn(cid) -> the command's first key as shown, or ""
    this.el = document.createElement("div");
    this.el.className = "hx-menubar";
    this.el.setAttribute("role", "menubar");
    host.appendChild(this.el);
    this.menus = [];            // [{label, items, title}]
    this.open = [];             // the popups open, the top menu's first: {el, rows, items, active}
    this.top = -1;              // the menu bar's open menu
    this.subTimer = null;
    this.ran = [];              // what the menus ran, for the tests
    this.doc = document;        // where a menu opened by a button shows (watch)
    this.watch(window);
  }

  // Every window with buttons that open menus: the main one, and a pop-out's (14.11). A
  // menu opened by a button shows in the window the button was pressed in.
  watch(win) {
    const doc = win.document;
    doc.addEventListener("pointerdown", (e) => {
      this.doc = doc;
      if (this.isOpen() && !e.target.closest(".hx-menu, .hx-menubar")) this.close();
    }, true);
    win.addEventListener("blur", () => {
      if (win === window || this.doc === doc) this.close();
    });
    win.addEventListener("resize", () => this.close());
  }

  add(label, items) {
    const title = document.createElement("div");
    title.className = "hx-menubar-item";
    title.textContent = label;
    title.setAttribute("role", "menuitem");
    const i = this.menus.length;
    title.addEventListener("pointerdown", (e) => {
      if (e.button !== 0) return;
      e.preventDefault();
      if (this.top === i) this.close();
      else this.openTop(i);
    });
    title.addEventListener("pointerenter", () => {
      if (this.isOpen() && this.top !== i) this.openTop(i);
    });
    this.el.appendChild(title);
    this.menus.push({ label, items, title });
    return title;
  }

  insertItem(menuLabel, item, afterLabel = null) {
    const m = this.menus.find((x) => x.label === menuLabel);
    if (!m || !Array.isArray(m.items)) return false;
    const itemLabel = typeof item.label === "function" ? item.label() : item.label;
    if (m.items.some((it) => it && !it.sep && !it.heading
      && (typeof it.label === "function" ? it.label() : it.label) === itemLabel)) {
      return false;
    }
    if (afterLabel) {
      const idx = m.items.findIndex((it) => it && !it.sep && !it.heading
        && (typeof it.label === "function" ? it.label() : it.label) === afterLabel);
      if (idx >= 0) {
        m.items.splice(idx + 1, 0, item);
        return true;
      }
    }
    m.items.push(item);
    return true;
  }

  isOpen() {
    return this.open.length > 0;
  }

  openTop(i, keyboard = false) {
    this.close();
    const m = this.menus[i];
    this.top = i;
    m.title.classList.add("hx-open");
    const r = m.title.getBoundingClientRect();
    this.popup(itemsOf(m), r.left, r.bottom, null);
    if (keyboard) this.move(1);
  }

  close(depth = 0) {
    clearTimeout(this.subTimer);
    while (this.open.length > depth) this.open.pop().el.remove();
    if (depth === 0) {
      if (this.top >= 0) this.menus[this.top].title.classList.remove("hx-open");
      this.top = -1;
    }
  }

  popup(items, x, y, fromRow) {
    // The menu bar's menus are the main window's; a button's opens where it was pressed,
    // a submenu beside its menu.
    const doc = fromRow ? fromRow.ownerDocument
      : this.top >= 0 || !this.doc || !this.doc.defaultView || this.doc.defaultView.closed ? document : this.doc;
    const el = document.createElement("div");
    el.className = "hx-menu";
    el.setAttribute("role", "menu");
    const level = { el, rows: [], items: [], active: -1 };
    const depth = this.open.length;
    for (const item of items) {
      if (item.shown && !item.shown()) continue;
      if (item.sep) {
        const s = document.createElement("div");
        s.className = "hx-menu-sep";
        el.appendChild(s);
        continue;
      }
      if (item.heading) {
        const h = document.createElement("div");
        h.className = "hx-menu-heading";
        h.textContent = item.heading;
        el.appendChild(h);
        continue;
      }
      const row = document.createElement("div");
      row.className = "hx-menu-item";
      row.setAttribute("role", item.check ? "menuitemcheckbox" : item.radio ? "menuitemradio" : "menuitem");
      const enabled = item.enabled ? item.enabled() : true;
      if (!enabled) row.classList.add("hx-disabled");
      const mark = document.createElement("span");
      mark.className = "hx-menu-mark";
      const on = item.check ? item.check() : item.radio ? item.radio() : false;
      if (on) mark.appendChild(svgMark(item.check ? "check" : "radio"));
      if (item.check || item.radio) row.setAttribute("aria-checked", on ? "true" : "false");
      const label = document.createElement("span");
      label.className = "hx-menu-label";
      label.textContent = typeof item.label === "function" ? item.label() : item.label;
      const key = document.createElement("span");
      key.className = "hx-menu-key";
      key.textContent = item.cid ? this.keyLabel(item.cid) : "";
      const arrow = document.createElement("span");
      arrow.className = "hx-menu-arrow";
      if (item.items) arrow.appendChild(svgMark("sub"));
      // A picture to the left of its name (an icon in Link icon to tag's menu, 14.06).
      if (item.picture) {
        label.classList.add("hx-with-picture");
        label.prepend(item.picture());
      }
      row.append(mark, label, key, arrow);
      const index = level.rows.length;
      row.addEventListener("pointerenter", () => {
        this.activate(depth, index);
        clearTimeout(this.subTimer);
        if (item.items && enabled) {
          this.subTimer = setTimeout(() => this.openSub(depth, index), SUB_DELAY);
        } else {
          this.subTimer = setTimeout(() => this.close(depth + 1), SUB_DELAY);
        }
      });
      row.addEventListener("pointerup", (e) => {
        if (e.button !== 0) return;
        if (item.items) this.openSub(depth, index);
        else this.choose(item, enabled);
      });
      el.appendChild(row);
      level.rows.push(row);
      level.items.push(item);
    }
    doc.body.appendChild(el);
    // Kept inside the window: a submenu opens to the left when there is no room right.
    const w = el.offsetWidth, h = el.offsetHeight;
    const W = doc.defaultView.innerWidth, H = doc.defaultView.innerHeight;
    if (fromRow && x + w > W) x = fromRow.getBoundingClientRect().left - w + 2;
    x = Math.max(0, Math.min(x, W - w));
    y = Math.max(0, Math.min(y, H - h));
    el.style.left = `${Math.round(x)}px`;
    el.style.top = `${Math.round(y)}px`;
    this.open.push(level);
    return level;
  }

  activate(depth, index) {
    const level = this.open[depth];
    if (!level) return;
    if (level.active >= 0 && level.rows[level.active]) level.rows[level.active].classList.remove("hx-active");
    level.active = index;
    if (index >= 0) level.rows[index].classList.add("hx-active");
  }

  openSub(depth, index) {
    clearTimeout(this.subTimer);
    const level = this.open[depth];
    const item = level && level.items[index];
    if (!item || !item.items) return null;
    if (this.open[depth + 1] && this.open[depth + 1].from === index) return this.open[depth + 1];
    this.close(depth + 1);
    const row = level.rows[index];
    const r = row.getBoundingClientRect();
    const sub = this.popup(itemsOf(item), r.right - 2, r.top - 4, row);
    sub.from = index;
    return sub;
  }

  choose(item, enabled = true) {
    if (!enabled || !item.run) return;
    this.close();
    this.ran.push(typeof item.label === "function" ? item.label() : item.label);
    item.run();
  }

  move(step) {
    const depth = this.open.length - 1;
    const level = this.open[depth];
    if (!level || !level.rows.length) return;
    let i = level.active;
    for (let n = 0; n < level.rows.length; n++) {
      i = (i + step + level.rows.length) % level.rows.length;
      if (!level.rows[i].classList.contains("hx-disabled")) break;
    }
    this.activate(depth, i);
  }

  // A key while a menu is open: true when the menus took it.
  key(e) {
    if (!this.isOpen()) return false;
    const depth = this.open.length - 1;
    const level = this.open[depth];
    const item = level.items[level.active];
    switch (e.key) {
      case "Escape":
        if (depth > 0) this.close(depth);
        else this.close();
        break;
      case "ArrowDown": this.move(1); break;
      case "ArrowUp": this.move(-1); break;
      case "ArrowRight":
        if (item && item.items) {
          if (this.openSub(depth, level.active)) this.move(1);
        } else {
          this.openTop((this.top + 1) % this.menus.length, true);
        }
        break;
      case "ArrowLeft":
        if (depth > 0) this.close(depth);
        else this.openTop((this.top - 1 + this.menus.length) % this.menus.length, true);
        break;
      case "Enter":
      case " ":
        if (item && item.items) {
          if (this.openSub(depth, level.active)) this.move(1);
        } else if (item) {
          this.choose(item, !level.rows[level.active].classList.contains("hx-disabled"));
        }
        break;
      case "F10":
      case "Alt":
        this.close();
        break;
      default:
        break;
    }
    return true;
  }

  // Run an item as a click on it does, for the tests: false when it isn't there or is off.
  invoke(path) {
    let list = this.menus.map((m) => ({ label: m.label, items: m.items }));
    let found = null;
    for (const name of path) {
      found = list.find((it) => !it.sep && !it.heading && (!it.shown || it.shown())
        && (typeof it.label === "function" ? it.label() : it.label) === name);
      if (!found) return false;
      if (found.items) list = itemsOf(found);
    }
    if (!found.run || (found.enabled && !found.enabled())) return false;
    found.run();
    return true;
  }

  // The items of a menu as a person reads them, for the tests: [label, key, on, enabled].
  read(path) {
    let items = null;
    for (const name of path) {
      const list = items === null ? this.menus.map((m) => ({ label: m.label, items: m.items })) : items;
      const found = list.find((it) => !it.sep && !it.heading && (typeof it.label === "function" ? it.label() : it.label) === name);
      if (!found) return null;
      items = itemsOf(found);
    }
    return items.filter((it) => !it.shown || it.shown()).map((it) => (it.sep ? "-" : it.heading ? `# ${it.heading}` : [
      typeof it.label === "function" ? it.label() : it.label, it.cid ? this.keyLabel(it.cid) : "",
      it.check ? it.check() : it.radio ? it.radio() : null, it.enabled ? it.enabled() : true]));
  }
}
