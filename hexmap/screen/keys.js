// Keys (12.04 on; 12.12 completes them): a key press becomes a "spec" exactly as the
// old screen makes one (hexmap/shortcuts.py, make_spec and Shortcuts.lookup), and the
// spec is looked up in the user's keys (their layout, Orthodox or Southpaw, with the
// keys they changed), which the engine sends. Commands that belong to a tool work only
// in that tool (S7-45).

const MODIFIERS = new Set(["Shift", "Control", "Alt", "Meta", "AltGraph", "CapsLock", "NumLock",
  "OS", "Super", "Hyper", "Fn"]);
const NAMED = { Enter: "Return", " ": "space", Backspace: "BackSpace", PageUp: "Prior",
  PageDown: "Next", ArrowLeft: "Left", ArrowRight: "Right", ArrowUp: "Up", ArrowDown: "Down",
  Esc: "Escape" };
// Characters to their key names (shortcuts._NAMES the other way round).
const CHAR_NAMES = { "+": "plus", "-": "minus", "=": "equal", _: "underscore", "[": "bracketleft",
  "]": "bracketright", "{": "braceleft", "}": "braceright", ".": "period", ",": "comma",
  ";": "semicolon", ":": "colon", "'": "apostrophe", '"': "quotedbl", "/": "slash",
  "\\": "backslash", "`": "grave", "~": "asciitilde", "!": "exclam", "@": "at",
  "#": "numbersign", $: "dollar", "%": "percent", "^": "asciicircum", "&": "ampersand",
  "*": "asterisk", "(": "parenleft", ")": "parenright", "<": "less", ">": "greater",
  "?": "question", "|": "bar" };
const SHIFTED = { colon: "semicolon", bar: "backslash", less: "comma", greater: "period",
  question: "slash" };
const SHIFTABLE = new Set(["Tab", "Return", "BackSpace", "space", "Escape", "Home", "End",
  "Prior", "Next", "Insert", "Delete", "Left", "Right", "Up", "Down",
  ..."0123456789", ...Array.from({ length: 24 }, (_, i) => `F${i + 1}`),
  ...Object.values(SHIFTED)]);

export const IS_MAC = /Mac/.test(navigator.platform);

// The key's name as Tk calls it.
function keysym(e) {
  let k = e.key;
  if (!k || MODIFIERS.has(k) || k === "Dead" || k === "Unidentified") return null;
  if (NAMED[k]) return NAMED[k];
  if (k.length === 1) {
    // Alt on macOS (Option) makes another character: go by the key instead.
    if ((e.altKey || e.ctrlKey || e.metaKey) && /^Key[A-Z]$/.test(e.code)) return e.code[3].toLowerCase();
    if ((e.altKey || e.ctrlKey || e.metaKey) && /^Digit\d$/.test(e.code)) return e.code[5];
    if (/[A-Za-z0-9]/.test(k)) return k;
    return CHAR_NAMES[k] || k;
  }
  return k;   // F1, Tab, Escape, Home, End, Delete, Insert...
}

// The spec of a key press (shortcuts.make_spec), or null for a modifier on its own.
export function specOf(e) {
  let sym = keysym(e);
  if (!sym) return null;
  const ctrl = IS_MAC ? e.metaKey || e.ctrlKey : e.ctrlKey;
  const alt = e.altKey;
  let shift = e.shiftKey;
  if (shift && SHIFTED[sym]) sym = SHIFTED[sym];
  const letter = sym.length === 1 && /[A-Za-z]/.test(sym);
  if (letter) sym = sym.toLowerCase();
  else if (!SHIFTABLE.has(sym) && !sym.startsWith("KP_")) shift = false;
  return (ctrl ? "Ctrl+" : "") + (alt ? "Alt+" : "") + (shift ? "Shift+" : "") + sym;
}

// app.works_in_text: whether a key reaches the commands while you type in a text box.
export function worksInText(spec) {
  const parts = spec.split("+");
  const key = parts.pop();
  return (parts.includes("Ctrl") && !parts.includes("Alt")) || /^F\d+$/.test(key);
}

export class Keys {
  constructor(commands) {
    this.commands = commands;   // Commands: run(id) and the tool in use
    this.owner = {};            // "scope|spec" -> command id (Shortcuts._owner)
    this.keys = {};             // command id -> its keys
    this.labels = {};           // command id -> its keys as shown ("Ctrl+Z", "Cmd+Z")
    this.last = null;           // the last key and what it did, for the tests
  }

  load(table) {
    if (!table) return;
    this.owner = table.owner;
    this.keys = table.keys;
    this.labels = table.labels || {};
  }

  // A command's keys as the menus and tooltips show them (Shortcuts.label): "W or 2";
  // with `first`, the first only (Shortcuts.accelerator).
  label(cid, first = false) {
    const keys = this.labels[cid] || [];
    return (first ? keys.slice(0, 1) : keys).join(" or ");
  }

  // Shortcuts.lookup: the tool's own commands first; a Shift+letter with no command
  // of its own runs the plain letter's.
  lookup(spec, tool) {
    if (!spec) return null;
    if (tool && this.owner[`${tool}|${spec}`]) return this.owner[`${tool}|${spec}`];
    let cid = this.owner[`|${spec}`];
    if (!cid) {
      const parts = spec.split("+");
      const key = parts.pop();
      if (parts.includes("Shift") && !parts.includes("Ctrl") && key.length === 1 && /[a-z]/.test(key)) {
        const alt = parts.includes("Alt");
        cid = this.owner[`|${alt ? "Alt+" : ""}${key}`];
      }
    }
    return cid || null;
  }

  // A key Hexplore got. While you type in a text box only Ctrl/Cmd combinations (not
  // Ctrl+Alt, which is AltGr on Windows) and the function keys reach the commands, as
  // today (app.works_in_text); the keys the text box uses itself never do.
  handle(e, typing) {
    const spec = specOf(e);
    if (typing === "box" || !spec || (typing && !worksInText(spec))) {
      this.last = { spec, command: null, typing: !!typing };
      return;
    }
    const cid = this.lookup(spec, this.commands.tool());
    this.last = { spec, command: cid, ran: cid ? this.commands.run(cid) : false };
  }
}
