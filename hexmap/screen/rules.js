// Edit > Auto-tag Rules... (15.07 builder; 15.08 adds library, Advanced mode, commit question).
import { tellBox } from "./dialogs.js";
import { ToolWindow, el } from "./windows.js";

const LIVE_DELAY = 250;

function makeSelect(options, value, tipText, frame, cls, onChange) {
  const sel = el("select", "hx-select" + (cls ? ` ${cls}` : ""));
  for (const [val, label] of options) {
    const opt = document.createElement("option");
    opt.value = val;
    opt.textContent = label;
    sel.appendChild(opt);
  }
  if (value !== undefined && value !== null) sel.value = String(value);
  if (tipText) frame.tips.add(sel, tipText);
  sel.addEventListener("change", () => onChange(sel.value));
  return sel;
}

function makeButton(label, tipText, frame, cls, onClick) {
  const b = el("button", "hx-button" + (cls ? ` ${cls}` : ""), label);
  b.type = "button";
  if (tipText) frame.tips.add(b, tipText);
  b.addEventListener("click", onClick);
  return b;
}

function cloneObj(o) {
  return JSON.parse(JSON.stringify(o));
}

function groupModeOf(group, modes) {
  const hit = modes.find((m) => m.op === group.op && !!m.negate === !!group.negate);
  return hit ? hit.label : modes[0].label;
}

export function openRules(ctx) {
  return ctx.windows.open("rules", () => {
    const frame = ctx.frame;
    let state = null;
    let selectedId = null;
    let draft = null;
    let timer = null;
    let building = false;
    let closing = false;
    let closed = false;

    const win = new ToolWindow(ctx.windows, {
      key: "rules",
      title: "Auto-tag rules",
      width: 960,
      minWidth: 740,
      allowModes: ["paint"],
      cls: "hx-rules-window",
      onMap: (_m, kind) => {
        if (closed || timer !== null) return;
        if (kind === "snapshot" || kind === "change") refreshFromEngine();
      },
      onBeforeClose: () => requestClose(true),
      onClose: () => {
        closed = true;
        if (timer !== null) clearTimeout(timer);
      },
    });

    const cols = el("div", "hx-rules-cols");
    const left = el("div", "hx-rules-left");
    const right = el("div", "hx-rules-right");
    cols.append(left, right);
    win.content.appendChild(cols);

    // Left: THIS MAP'S RULES table + 5 buttons
    left.appendChild(el("div", "hx-rules-head", "THIS MAP'S RULES"));
    const table = el("div", "hx-rules-table");
    table.dataset.words = "list";
    const tHead = el("div", "hx-rules-thead");
    tHead.append(
      el("span", "hx-rules-col-name", "Rule"),
      el("span", "hx-rules-col-on", "On"),
      el("span", "hx-rules-col-adds", "Adds"),
    );
    const tBody = el("div", "hx-rules-tbody");
    table.append(tHead, tBody);

    const listBtnsRow = el("div", "hx-rules-lbtns");
    const listButtons = {};
    for (const [label, tip, fn] of [
      ["New", "Make a new one", () => doListOp("rules.new", {})],
      ["Duplicate", "Make a copy of the one picked", () => draft && doListOp("rules.duplicate", { id: draft.id })],
      ["Delete", "Delete the one picked", () => draft && doListOp("rules.delete", { id: draft.id })],
      ["Up", "Move it up the list", () => draft && doListOp("rules.move", { id: draft.id, delta: -1 })],
      ["Down", "Move it down the list", () => draft && doListOp("rules.move", { id: draft.id, delta: 1 })],
    ]) {
      const b = makeButton(label, tip, frame, "hx-small", fn);
      listBtnsRow.appendChild(b);
      listButtons[label] = b;
    }
    left.append(table, listBtnsRow);

    // Right: Empty note or rule builder editor
    const emptyMsg = el("div", "hx-muted hx-rules-empty", "Choose a rule on the left, or make a New one.");
    const editorEl = el("div", "hx-rules-editor");

    const topRow = el("div", "hx-rules-top");
    const nameLabel = el("span", "hx-rules-lbl", "Rule");
    const nameInput = el("input", "hx-entry hx-rules-name-box");
    nameInput.type = "text";
    nameInput.spellcheck = false;
    frame.tips.add(nameInput, "Rule: type here");
    const onCheck = frame.checkbox("On", () => {
      if (building || !draft) return;
      draft.enabled = !draft.enabled;
      applyDraft(true);
    });
    frame.tips.add(onCheck.el, "\u201cOn\u201d: tick to turn it on, untick to turn it off");
    topRow.append(nameLabel, nameInput, onCheck.el);

    const whenLabel = el("div", "hx-rules-head hx-rules-when-head", "WHEN");
    const condScroll = el("div", "hx-rules-when");

    const thenRow = el("div", "hx-rules-then-row");
    thenRow.appendChild(el("span", "hx-rules-then-label", "THEN add tag"));
    const thenHolder = el("span", "hx-rules-then-holder");
    thenRow.appendChild(thenHolder);

    const statusEl = el("div", "hx-muted hx-rules-status");
    const warnEl = el("div", "hx-rules-warn hx-hidden");

    const footRow = el("div", "hx-rules-foot");
    const pendingEl = el("span", "hx-muted hx-rules-pending");
    const footBtns = el("div", "hx-rules-foot-btns");
    footBtns.appendChild(makeButton("Close", "Close this window", frame, "", () => win.requestClose()));
    footRow.append(pendingEl, footBtns);

    editorEl.append(topRow, whenLabel, condScroll, thenRow, statusEl);
    right.append(emptyMsg, editorEl, warnEl, footRow);

    nameInput.addEventListener("input", () => {
      if (building || !draft) return;
      draft.name = nameInput.value.trim() || "Rule";
      scheduleApply();
    });

    const tagChoices = () => (state ? state.tags : []);

    const tagLabel = (tid, rule) => {
      const hit = tagChoices().find(([id]) => id === tid);
      if (hit) return hit[1];
      if (!tid) return "";
      const n = (rule && rule.tag_names && rule.tag_names[tid]) || tid;
      return `(missing tag: ${n})`;
    };

    const scheduleApply = () => {
      if (timer !== null) clearTimeout(timer);
      timer = setTimeout(() => {
        timer = null;
        applyDraft(true);
      }, LIVE_DELAY);
    };

    const flushDraft = async () => {
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
        await applyDraft(false);
      }
    };

    const applyDraft = async (redrawListAndStatus = true) => {
      if (!draft || closed) return;
      const r = await ctx.ask("rules.update", {
        id: draft.id,
        name: draft.name,
        enabled: draft.enabled,
        add: draft.add,
        when: draft.when,
      });
      if (!r || !r.ok || !r.value || closed) return;
      state = r.value;
      const updated = state.rules.find((x) => x.id === draft.id);
      if (updated) {
        selectedId = updated.id;
        // Keep local draft references while typing unless list toggled it.
        if (redrawListAndStatus) renderChrome();
      }
    };

    const doListOp = async (op, args) => {
      await flushDraft();
      const r = await ctx.ask(op, args);
      if (!r || !r.ok || !r.value || closed) return;
      loadState(r.value, true);
    };

    const refreshFromEngine = async () => {
      const r = await ctx.ask("rules.state", { selectedId });
      if (!r || !r.ok || !r.value || closed) return;
      const cur = r.value.rules.find((x) => x.id === selectedId);
      const changedRemotely = !cur || JSON.stringify(cur) !== JSON.stringify(
        state && state.rules.find((x) => x.id === selectedId));
      loadState(r.value, changedRemotely);
    };

    const renderChrome = () => {
      if (!state) return;
      const frag = document.createDocumentFragment();
      for (const r of state.rules) {
        const row = el("div", "hx-rules-row" + (r.id === selectedId ? " hx-selected" : ""));
        row.dataset.ruleId = r.id;
        const text = r.name + (r.loop ? "  (loop)" : "");
        const nameCell = el("span", "hx-rules-col-name", text);
        const onCell = el("button", "hx-rules-col-on hx-rules-on-cell", r.enabled ? "on" : "off");
        onCell.type = "button";
        onCell.addEventListener("click", (e) => {
          e.stopPropagation();
          doListOp("rules.toggle", { id: r.id, selectedId });
        });
        const addsCell = el("span", "hx-rules-col-adds", r.addLabel || "");
        row.append(nameCell, onCell, addsCell);
        row.addEventListener("click", () => pickRule(r.id));
        frag.appendChild(row);
      }
      tBody.replaceChildren(frag);

      const hasPick = !!draft;
      listButtons.Duplicate.disabled = !hasPick;
      listButtons.Delete.disabled = !hasPick;
      listButtons.Up.disabled = !hasPick;
      listButtons.Down.disabled = !hasPick;

      statusEl.textContent = state.status || "";
      warnEl.textContent = state.warning || "";
      warnEl.classList.toggle("hx-hidden", !state.warning);
      pendingEl.textContent = state.pending ? "Changes not committed yet: Close keeps them for now." : "";
    };

    const buildThen = () => {
      const opts = tagChoices().map(([id, path]) => [id, path]);
      if (draft.add && !opts.some(([id]) => id === draft.add)) {
        opts.unshift([draft.add, tagLabel(draft.add, draft)]);
      }
      if (!draft.add) opts.unshift(["", ""]);
      const sel = makeSelect(opts, draft.add || "", "The tag this rule adds.", frame, "hx-rules-then", (val) => {
        draft.add = val || null;
        applyDraft(true);
      });
      thenHolder.replaceChildren(sel);
    };

    const buildGroup = (parentGroup, group, top) => {
      const box = el("div", "hx-rules-group" + (top ? " hx-top" : " hx-nested"));
      const head = el("div", "hx-rules-ghead");
      head.appendChild(el("span", "", top ? "Match" : "Group:"));
      const modeOpts = state.groupModes.map((m) => [m.label, m.label]);
      const modeSel = makeSelect(
        modeOpts,
        groupModeOf(group, state.groupModes),
        top ? "Match: pick one from the list" : "pick one from the list",
        frame,
        "hx-rules-mode",
        (val) => {
          const hit = state.groupModes.find((m) => m.label === val);
          if (hit) {
            group.op = hit.op;
            group.negate = hit.negate;
            applyDraft(true);
          }
        },
      );
      head.appendChild(modeSel);
      if (top) head.appendChild(el("span", "", "these conditions"));
      if (!top && parentGroup) {
        head.appendChild(makeButton("\u00d7 Remove group", "Remove group", frame, "hx-small hx-rules-rm", () => {
          const idx = parentGroup.items.indexOf(group);
          if (idx >= 0) parentGroup.items.splice(idx, 1);
          buildConditions();
          applyDraft(true);
        }));
      }
      box.appendChild(head);

      for (const item of group.items) {
        if (item.type === "group") {
          box.appendChild(buildGroup(group, item, false));
        } else {
          box.appendChild(buildCondition(group, item));
        }
      }

      const addRow = el("div", "hx-rules-gadd");
      addRow.appendChild(makeButton("+ Condition", "+ Condition", frame, "hx-small", () => {
        group.items.push({ type: "tag", tag: null, negate: false });
        buildConditions();
        applyDraft(true);
      }));
      if (top) {
        addRow.appendChild(makeButton("+ Group", "+ Group", frame, "hx-small", () => {
          group.items.push({ type: "group", op: "or", negate: false,
            items: [{ type: "tag", tag: null, negate: false }] });
          buildConditions();
          applyDraft(true);
        }));
      }
      box.appendChild(addRow);
      return box;
    };

    const buildCondition = (group, c) => {
      const row = el("div", "hx-rules-cond");
      const typeOpts = state.types.map((t) => [t.type, t.label]);
      row.appendChild(makeSelect(typeOpts, c.type, "pick one from the list", frame, "hx-rules-ctype", (val) => {
        c.type = val;
        if (c.type === "elevation" && !state.elevOps.some(([o]) => o === c.op)) {
          c.op = "ge";
          const n = parseInt(String(c.value ?? ""), 10);
          c.value = Number.isNaN(n) ? null : n;
        } else if (c.type === "field") {
          const fs = state.fields;
          if (!c.field && fs.length) c.field = fs[0].id;
          const fd = fs.find((f) => f.id === c.field);
          if (fd && !fd.ops.some(([o]) => o === c.op)) c.op = fd.ops[0][0];
        }
        buildConditions();
        applyDraft(true);
      }));

      const makeTagBox = () => {
        const opts = tagChoices().map(([id, p]) => [id, p]);
        if (c.tag && !opts.some(([id]) => id === c.tag)) opts.unshift([c.tag, tagLabel(c.tag, draft)]);
        if (!c.tag) opts.unshift(["", ""]);
        return makeSelect(opts, c.tag || "", "pick one from the list", frame, "hx-rules-ctag", (val) => {
          c.tag = val || null;
          applyDraft(true);
        });
      };

      const makeHasBox = (yesWord, noWord) => makeSelect(
        [["0", yesWord], ["1", noWord]],
        c.negate ? "1" : "0",
        "pick one from the list",
        frame,
        "hx-rules-has",
        (val) => {
          c.negate = val === "1";
          applyDraft(true);
        },
      );

      if (c.type === "tag") {
        row.append(makeHasBox("has", "doesn't have"), makeTagBox());
      } else if (c.type === "neighbors") {
        const qOpts = state.quants.map((q) => [q.quant, q.label]);
        row.appendChild(makeSelect(qOpts, c.quant || "any", "pick one from the list", frame, "hx-rules-quant", (val) => {
          c.quant = val;
          if (!c.count) c.count = 2;
          buildConditions();
          applyDraft(true);
        }));
        if (c.quant === "atleast") {
          const spin = el("input", "hx-entry hx-rules-count");
          spin.type = "number";
          spin.min = "1";
          spin.max = "6";
          spin.value = String(c.count ?? 2);
          const onSpin = () => {
            const n = parseInt(spin.value, 10);
            if (!Number.isNaN(n)) {
              c.count = Math.max(1, Math.min(6, n));
              scheduleApply();
            }
          };
          spin.addEventListener("input", onSpin);
          spin.addEventListener("change", onSpin);
          row.appendChild(spin);
        }
        row.append(makeHasBox("have", "don't have"), makeTagBox());
      } else if (c.type === "elevation") {
        row.appendChild(makeSelect(state.elevOps, c.op || "ge", "pick one from the list", frame, "hx-rules-op", (val) => {
          c.op = val;
          buildConditions();
          applyDraft(true);
        }));
        if (c.op !== "set") {
          const valIn = el("input", "hx-entry hx-rules-val");
          valIn.type = "text";
          valIn.spellcheck = false;
          valIn.value = c.value === null || c.value === undefined ? "" : String(c.value);
          const noteEl = el("span", "hx-muted hx-rules-val-note");
          const checkInt = () => {
            const raw = valIn.value.trim();
            const ok = /^-?\d+$/.test(raw);
            c.value = ok ? parseInt(raw, 10) : null;
            noteEl.textContent = raw && !ok ? "a whole number" : "";
            scheduleApply();
          };
          valIn.addEventListener("input", checkInt);
          row.append(valIn, noteEl);
        }
      } else {
        const fields = state.fields || [];
        const fOpts = fields.map((f) => [f.id, f.label]);
        if (!c.field && fields.length) c.field = fields[0].id;
        row.appendChild(makeSelect(fOpts, c.field || "", "pick one from the list", frame, "hx-rules-field", (val) => {
          c.field = val;
          const fd = fields.find((f) => f.id === val);
          if (fd && !fd.ops.some(([o]) => o === c.op)) c.op = fd.ops[0][0];
          buildConditions();
          applyDraft(true);
        }));
        const fdef = fields.find((f) => f.id === c.field);
        if (fdef) {
          if (!fdef.ops.some(([o]) => o === c.op)) c.op = fdef.ops[0][0];
          row.appendChild(makeSelect(fdef.ops, c.op, "pick one from the list", frame, "hx-rules-op", (val) => {
            c.op = val;
            buildConditions();
            applyDraft(true);
          }));
          if (c.op !== "set") {
            if (fdef.type === "bool" || fdef.type === "choice") {
              const vals = fdef.type === "bool" ? ["Yes", "No"] : fdef.options;
              const cur = fdef.type === "bool"
                ? (c.value === true || c.value === "Yes" ? "Yes" : c.value === false || c.value === "No" ? "No" : "")
                : (c.value ?? "");
              const vOpts = [["", ""], ...vals.map((v) => [v, v])];
              row.appendChild(makeSelect(vOpts, cur, "pick one from the list", frame, "hx-rules-fval", (val) => {
                c.value = fdef.type === "bool" ? (val === "Yes") : val;
                applyDraft(true);
              }));
            } else {
              const valIn = el("input", "hx-entry hx-rules-fval");
              valIn.type = "text";
              valIn.spellcheck = false;
              valIn.value = c.value === null || c.value === undefined ? "" : String(c.value);
              valIn.addEventListener("input", () => {
                c.value = valIn.value;
                scheduleApply();
              });
              row.appendChild(valIn);
            }
          }
        }
      }

      row.appendChild(makeButton("\u00d7", "\u00d7", frame, "hx-small hx-rules-delcond", () => {
        const idx = group.items.indexOf(c);
        if (idx >= 0) group.items.splice(idx, 1);
        buildConditions();
        applyDraft(true);
      }));
      return row;
    };

    const buildConditions = () => {
      if (!draft || !state) return;
      condScroll.replaceChildren(buildGroup(null, draft.when, true));
    };

    const loadEditor = () => {
      const has = !!draft;
      emptyMsg.classList.toggle("hx-hidden", has);
      editorEl.classList.toggle("hx-hidden", !has);
      if (!has) return;
      building = true;
      nameInput.value = draft.name;
      onCheck.set(draft.enabled);
      buildThen();
      buildConditions();
      building = false;
    };

    const loadState = (newState, reloadEditor = true) => {
      state = newState;
      selectedId = state.selectedId;
      const cur = state.rules.find((r) => r.id === selectedId);
      if (reloadEditor) {
        draft = cur ? cloneObj(cur) : null;
        loadEditor();
      } else if (cur && draft && cur.id === draft.id) {
        draft.tag_names = cur.tag_names;
      }
      renderChrome();
      win.layout();
    };

    const pickRule = async (rid) => {
      if (rid === selectedId) return;
      await flushDraft();
      const r = await ctx.ask("rules.state", { selectedId: rid });
      if (r && r.ok && r.value && !closed) loadState(r.value, true);
    };

    const requestClose = async (keep) => {
      if (closing) return false;
      closing = true;
      try {
        await flushDraft();
        await ctx.ask("rules.end", { keep: !!keep });
        win.close();
        return true;
      } catch (_e) {
        await tellBox("Auto-tag rules", "Could not finish rule session.");
        return false;
      } finally {
        closing = false;
      }
    };

    ctx.ask("rules.open").then((r) => {
      if (closed) return;
      if (!r || !r.ok || !r.value) {
        win.close();
        return;
      }
      loadState(r.value, true);
    });

    return win;
  });
}
