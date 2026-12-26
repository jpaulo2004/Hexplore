// The Token Tool (16.04, R): click a hex to place a token (name, owners, look), drag
// a token to move it, right-click a token for Edit..., Hidden from players and Delete.
import { follow } from "./floating.js";
import { takeTyping } from "./dialogs.js";
import { hexToPixel } from "./hexmath.js";
import { el } from "./windows.js";

const SLOP = 4;
const PREVIEW_SIZE = 56;
const CHIP_SIZE = 32;

function drawLookCanvas(canvas, icons, ref, c, pxSize) {
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = `${pxSize}px`;
  canvas.style.height = `${pxSize}px`;
  const w = Math.round(pxSize * dpr);
  if (canvas.width !== w || canvas.height !== w) {
    canvas.width = w;
    canvas.height = w;
  }
  const g = canvas.getContext("2d");
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, pxSize, pxSize);
  const cx = pxSize / 2, cy = pxSize / 2, rad = pxSize * 0.42;
  const styles = getComputedStyle(document.documentElement);
  g.beginPath();
  g.arc(cx, cy, rad, 0, 2 * Math.PI);
  g.fillStyle = styles.getPropertyValue("--hx-panels").trim() || "#25222e";
  g.fill();
  g.lineWidth = Math.max(1.5, rad * 0.14);
  g.strokeStyle = styles.getPropertyValue("--hx-accent").trim() || "#b59cff";
  g.stroke();

  const d = icons.table.get(ref);
  if (d) {
    g.save();
    g.beginPath();
    g.arc(cx, cy, rad * 0.88, 0, 2 * Math.PI);
    g.clip();
    const fakeMap = {
      wt: { dpr, rect: [0, 0] },
      worldTransform(ctx) { ctx.setTransform(dpr, 0, 0, dpr, 0, 0); },
    };
    const savedMap = icons.map;
    icons.map = fakeMap;
    try {
      icons.drawIcon(g, d, ref, cx, cy, rad * 1.85, c || null, 1, 1);
    } finally {
      icons.map = savedMap;
    }
    g.restore();
  }
}

export class TokenTool {
  constructor(ctx) {
    this.ctx = ctx;
    this.frame = ctx.frame;
    this.map = ctx.map;
    this.tokens = ctx.tokens;
    this.icons = ctx.icons;
    this.drag = null;

    const row = el("div", "hx-fit-text",
      "Click a hex to place a token, drag a token to move it, right-click for more.");
    this.frame.tips.add(row, "Token Tool");
    this.frame.addToolRow("token", row);

    this.map.marks.push((g) => this.drawDrag(g));
  }

  cancel() {
    if (!this.drag) return false;
    this.drag = null;
    this.map.marksChanged();
    return true;
  }

  drawDrag(g) {
    const d = this.drag;
    if (!d || !d.moved || !d.target) return;
    const map = this.map;
    const [tx, ty] = d.target;
    map.outline(g, [tx, ty], getComputedStyle(document.documentElement).getPropertyValue("--hx-accent").trim() || "#b59cff", true);
    const [wx, wy] = hexToPixel(tx, ty, map.size, map.pointy);
    const sx = map.ox + wx, sy = map.oy + wy;
    const rad = this.tokens.tokenRadius(map.size);
    g.save();
    g.globalAlpha = 0.65;
    g.beginPath();
    g.arc(sx, sy, rad, 0, 2 * Math.PI);
    g.lineWidth = 2;
    g.strokeStyle = getComputedStyle(document.documentElement).getPropertyValue("--hx-accent").trim() || "#b59cff";
    g.stroke();
    g.restore();
  }

  down(e, x, y) {
    const map = this.map;
    const tok = this.tokens.atScreen(x, y);
    const rect = map.el.getBoundingClientRect();
    if (tok) {
      const drag = { tok, startX: x, startY: y, target: [tok.q, tok.r], moved: false };
      this.drag = drag;
      follow(e, (ev) => {
        if (this.drag !== drag) return;
        const px = ev.clientX - rect.left, py = ev.clientY - rect.top;
        if (!drag.moved && Math.hypot(px - drag.startX, py - drag.startY) >= SLOP) {
          drag.moved = true;
        }
        if (!drag.moved) return;
        const at = map.hexAt(px, py);
        if (map.has(at[0], at[1])) {
          drag.target = at;
          map.marksChanged();
        }
      }, () => {
        if (this.drag !== drag) return;
        this.drag = null;
        map.marksChanged();
        if (drag.moved && (drag.target[0] !== tok.q || drag.target[1] !== tok.r)) {
          this.ctx.ask("token.move", { id: tok.id, h: drag.target });
        }
      });
      return;
    }
    const h = map.hexAt(x, y);
    if (!map.has(h[0], h[1])) return;
    let moved = false;
    follow(e, (ev) => {
      const px = ev.clientX - rect.left, py = ev.clientY - rect.top;
      if (Math.hypot(px - x, py - y) >= SLOP) moved = true;
    }, () => {
      if (!moved) this.openDialog({ h });
    });
  }

  menu(e, x, y) {
    const tok = this.tokens.atScreen(x, y);
    if (!tok) return;
    const menus = this.frame.menubar;
    menus.close();
    menus.popup([
      { label: tok.name, enabled: () => false },
      { sep: true },
      { label: "Edit...", run: () => this.openDialog({ tok }) },
      { label: "Hidden from players", check: () => !!tok.hidden,
        run: () => this.ctx.ask("token.hidden", { id: tok.id, hidden: !tok.hidden }) },
      { sep: true },
      { label: "Delete", run: () => this.ctx.ask("token.delete", { id: tok.id }) },
    ], e.clientX, e.clientY, null);
  }

  async openDialog({ h, tok = null }) {
    const res = await this.ctx.ask("token.window", { id: tok ? tok.id : null });
    if (!res || !res.ok || !res.value) return;
    const data = res.value;
    if (data.icons) this.icons.add(data.icons);

    const palettes = data.palettes || [];
    const players = data.players || [];
    const cur = data.token;
    let chosenLook = cur ? cur.look : (palettes[0] && palettes[0][2][0] ? palettes[0][2][0].look : { shape: "star" });
    let chosenRef = cur ? cur.ref : (palettes[0] && palettes[0][2][0] ? palettes[0][2][0].ref : null);
    let chosenColor = null;
    let everyone = cur ? !!cur.everyone : true;
    const owners = new Set(cur ? (cur.owners || []) : []);

    return new Promise((resolve) => {
      const shade = el("div", "hx-shade");
      const box = el("div", "hx-dialog hx-tok-dialog");
      box.tabIndex = -1;
      const titleBar = el("div", "hx-dialog-title", cur ? "Edit token" : "Place token");
      const form = el("div", "hx-tok-form");

      // Name
      const nameRow = el("div", "hx-tok-row");
      nameRow.append(el("label", "hx-tok-lbl", "Name"));
      const nameIn = el("input", "hx-entry hx-tok-name");
      nameIn.type = "text";
      nameIn.spellcheck = false;
      nameIn.value = cur ? cur.name : "Token";
      nameRow.append(nameIn);
      form.append(nameRow);

      // Owners
      const ownersRow = el("div", "hx-tok-row hx-tok-row-top");
      ownersRow.append(el("label", "hx-tok-lbl", "Owners"));
      const ownersBox = el("div", "hx-tok-owners");
      const everyCb = this.frame.checkbox("Everyone", () => {
        everyone = !everyone;
        if (everyone) owners.clear();
        syncOwners();
      });
      everyCb.el.dataset.owner = "everyone";
      ownersBox.append(everyCb.el);
      const playerCbs = [];
      for (const pname of players) {
        const cb = this.frame.checkbox(pname, () => {
          if (owners.has(pname)) {
            owners.delete(pname);
            if (!owners.size) everyone = true;
          } else {
            owners.add(pname);
            everyone = false;
          }
          syncOwners();
        });
        cb.el.dataset.owner = pname;
        playerCbs.push([pname, cb]);
        ownersBox.append(cb.el);
      }
      function syncOwners() {
        everyCb.set(everyone);
        for (const [pname, cb] of playerCbs) cb.set(!everyone && owners.has(pname));
      }
      syncOwners();
      ownersRow.append(ownersBox);
      form.append(ownersRow);

      // Look
      const lookRow = el("div", "hx-tok-row hx-tok-row-top");
      lookRow.append(el("label", "hx-tok-lbl", "Look"));
      const lookBox = el("div", "hx-tok-look");
      const topLook = el("div", "hx-tok-look-top");
      const preview = el("canvas", "hx-tok-preview");
      const lookCtrl = el("div", "hx-tok-look-ctrl");
      const palSel = el("select", "hx-select hx-tok-pal");
      for (const [pid, pname] of palettes) palSel.append(new Option(pname, pid));
      const choosePicBtn = el("button", "hx-button hx-small", "Choose picture...");
      choosePicBtn.type = "button";
      lookCtrl.append(palSel, choosePicBtn);
      topLook.append(preview, lookCtrl);

      const grid = el("div", "hx-tok-grid");
      grid.dataset.words = "list";
      const drawPreview = () => drawLookCanvas(preview, this.icons, chosenRef, chosenColor, PREVIEW_SIZE);
      const renderGrid = () => {
        const pal = palettes.find(([pid]) => pid === palSel.value) || palettes[0];
        const items = pal ? pal[2] : [];
        grid.replaceChildren(...items.map((it) => {
          const btn = el("button", "hx-tok-chip" + (chosenRef === it.ref ? " hx-chosen" : ""));
          btn.type = "button";
          btn.title = it.label;
          btn.dataset.iconId = it.id;
          const c = el("canvas");
          drawLookCanvas(c, this.icons, it.ref, it.c || null, CHIP_SIZE);
          btn.append(c);
          btn.addEventListener("click", () => {
            chosenLook = it.look;
            chosenRef = it.ref;
            chosenColor = it.c || null;
            renderGrid();
            drawPreview();
          });
          return btn;
        }));
      };
      palSel.addEventListener("change", renderGrid);
      renderGrid();
      drawPreview();

      choosePicBtn.addEventListener("click", async () => {
        const r = await this.ctx.ask("token.choose_picture", {});
        const v = r && r.ok ? r.value : null;
        if (!v) return;
        if (v.needPillow) {
          if (this.ctx.needPillow) {
            this.ctx.needPillow("Choosing a picture needs Pillow. Install it now?", () => {});
          }
          return;
        }
        if (v.icons) this.icons.add(v.icons);
        if (v.look) {
          chosenLook = v.look;
          chosenRef = v.ref;
          chosenColor = null;
          renderGrid();
          drawPreview();
        }
      });

      lookBox.append(topLook, grid);
      lookRow.append(lookBox);
      form.append(lookRow);

      const errEl = el("div", "hx-tok-error");
      const btns = el("div", "hx-dialog-buttons");
      const ok = el("button", "hx-button hx-main", "OK");
      ok.type = "button";
      const cancel = el("button", "hx-button", "Cancel");
      cancel.type = "button";
      btns.append(ok, cancel);

      box.append(titleBar, form, errEl, btns);
      shade.append(box);
      document.body.appendChild(shade);

      const close = (result) => {
        shade.remove();
        window.removeEventListener("keydown", onKey, true);
        resolve(result);
      };
      const submit = async () => {
        const nm = nameIn.value.trim();
        if (!nm) {
          errEl.textContent = "A token needs a name.";
          nameIn.focus();
          return;
        }
        const payload = {
          name: nm,
          everyone,
          owners: everyone ? [] : [...owners],
          look: chosenLook,
        };
        if (cur) {
          await this.ctx.ask("token.edit", { id: cur.id, ...payload });
        } else {
          await this.ctx.ask("token.place", { h, ...payload });
        }
        close(true);
      };
      const onKey = (ev) => {
        if (ev.key === "Escape") {
          ev.preventDefault();
          ev.stopPropagation();
          close(false);
        } else if (ev.key === "Enter" && ev.target === nameIn) {
          ev.preventDefault();
          submit();
        }
      };
      window.addEventListener("keydown", onKey, true);
      ok.addEventListener("click", submit);
      cancel.addEventListener("click", () => close(false));
      takeTyping(nameIn);
    });
  }
}
