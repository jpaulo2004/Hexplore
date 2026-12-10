"""legacy_inventory.py [OUT_DIR]: the old screen's words and pictures (14.00).

Run once, under Xvfb, before the old screen was frozen (it isn't a test and doesn't run
after the freeze):

    xvfb-run -a -s "-screen 0 1600x1000x24" python dev-tools/legacy_inventory.py

It opens the old screen (`hexmap/legacy_ui/`) on the map the tests build
(`tests/stage12_helpers.inventory_map`), and for each piece the new screen copies "as
today" saves `<piece>.json` and `<piece>.png` in OUT_DIR (`docs/planning/legacy-inventory/`
by default):
- the words: every text the user can read in the piece, in screen order (top to bottom,
  then left to right), each with its kind (label, button, check box, radio button,
  heading, field, list, tooltip); a control's tooltip comes right after it, from the old
  screen's tooltip helper (`tips.py`: its own, or the fallback the helper gives a control
  with none); texts that come from the map (names, coordinates, counts) are marked
  `"map": true`; menus a button opens are listed under "menus";
- the picture: a screenshot of the piece in the default theme.
`tests/stage12_helpers.as_today` reads the words. Needs tkinter and Pillow.
"""

import json
import os
import re
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ["HEXMAP_USER_DATA"] = tempfile.mkdtemp(prefix="inventory-")

import tkinter as tk  # noqa: E402

from PIL import ImageGrab  # noqa: E402

from hexmap import storage  # noqa: E402
from hexmap.legacy_ui import app as app_module  # noqa: E402
from hexmap.legacy_ui import tips  # noqa: E402
from hexmap.model import Document, starter_library  # noqa: E402
from hexmap.modes import ANNOTATE, PAINT, SHOWCASE  # noqa: E402
from stage12_helpers import inventory_map  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "planning",
                                                         "legacy-inventory")
KINDS = {"Label": "label", "TLabel": "label", "Button": "button", "TButton": "button",
         "Checkbutton": "check box", "TCheckbutton": "check box",
         "Radiobutton": "radio button", "TRadiobutton": "radio button",
         "Labelframe": "heading", "TLabelframe": "heading",
         "Menubutton": "button", "TMenubutton": "button", "Entry": "field",
         "TEntry": "field", "Spinbox": "field", "TSpinbox": "field", "TCombobox": "field",
         "Text": "field", "Listbox": "list", "Treeview": "list", "Canvas": "label"}
COORDS = re.compile(r"-?\d+\s*,\s*-?\d+")
missing = []   # pieces the tool couldn't open, with why (written to _missing.json)


def pump(root, t=0.3):
    end = time.time() + t
    while time.time() < end:
        root.update()
        time.sleep(0.01)


class Words:
    """Collects a piece's texts from its widgets (Tcl paths, so Tk's own dialogs too)."""

    def __init__(self, root, map_texts):
        self.root = root
        self.tk = root.tk
        self.map_texts = map_texts
        self.items = []    # (y0, y1, x, order, [entries])
        self.menus = {}

    def is_map(self, text):
        return text in self.map_texts or bool(COORDS.search(text)) or bool(
            re.search(r"\d", text))

    def entry(self, text, kind, **kw):
        e = {"text": text, "kind": kind}
        if kind != "tooltip" and self.is_map(text):
            e["map"] = True
        e.update(kw)
        return e

    def call(self, *a):
        try:
            return self.tk.call(*a)
        except tk.TclError:
            return ""

    def widget(self, path):
        try:
            return self.root.nametowidget(path)
        except (KeyError, tk.TclError):
            return None

    def tooltip(self, path, cls):
        w = self.widget(path)
        if w is None:
            return ""
        t = getattr(w, "_tooltip", None)
        if t is not None and not getattr(t, "disabled", False):
            try:
                return str(t.current_text() or "")
            except Exception:
                return ""
        if cls in tips.CONTROLS and cls != "Treeview":
            return tips.fallback_text(w)
        return ""

    def walk(self, path):
        if not str(self.call("winfo", "viewable", path)) == "1":
            return
        cls = str(self.call("winfo", "class", path))
        self.add(path, cls)
        for child in self.call("winfo", "children", path) or ():
            if str(self.call("winfo", "toplevel", child)) == str(
                    self.call("winfo", "toplevel", path)):
                self.walk(str(child))

    def add(self, path, cls):
        x = int(self.call("winfo", "rootx", path) or 0)
        y = int(self.call("winfo", "rooty", path) or 0)
        h = int(self.call("winfo", "height", path) or 0)
        kind = KINDS.get(cls)
        out = []
        if cls in ("Text",):
            text = str(self.call(path, "get", "1.0", "end-1c")).strip()
            if text:
                out.append(self.entry(text, "field"))
        elif cls in ("Entry", "TEntry", "Spinbox", "TSpinbox", "TCombobox"):
            text = str(self.call(path, "get")).strip()
            if text:
                out.append(self.entry(text, "field"))
            if cls == "TCombobox":
                values = [str(v) for v in (self.call(path, "cget", "-values") or ())]
                if values:
                    self.menus[text or path] = values
        elif cls == "Listbox":
            for v in self.call(path, "get", 0, "end") or ():
                out.append(self.entry(str(v), "list"))
        elif cls == "Treeview":
            for col in ["#0"] + list(self.call(path, "cget", "-columns") or ()):
                head = str(self.call(path, "heading", col, "-text"))
                if head:
                    out.append(self.entry(head, "heading"))
            self.tree_items(path, "", out)
        elif cls == "Canvas":
            for item in self.call(path, "find", "all") or ():
                if str(self.call(path, "type", item)) == "text" and \
                        str(self.call(path, "itemcget", item, "-state")) != "hidden":
                    text = str(self.call(path, "itemcget", item, "-text")).strip()
                    if text:
                        out.append(self.entry(text, "label"))
        elif kind:
            text = str(self.call(path, "cget", "-text")).strip()
            if text and not text.startswith("PY_VAR"):
                out.append(self.entry(text, kind))
            if cls in ("Menubutton", "TMenubutton"):
                menu = str(self.call(path, "cget", "-menu"))
                if menu:
                    self.menu_items(menu, text or path)
        tip = self.tooltip(path, cls)
        if tip:
            out.append(self.entry(tip, "tooltip"))
        if out:
            self.items.append((y, y + max(h, 1), x, len(self.items), out))

    def tree_items(self, path, parent, out):
        for iid in self.call(path, "children", parent) or ():
            text = str(self.call(path, "item", iid, "-text")).strip()
            vals = [str(v) for v in (self.call(path, "item", iid, "-values") or ())]
            for t in [text] + vals:
                if t:
                    out.append(self.entry(t, "list"))
            if str(self.call(path, "item", iid, "-open")) in ("1", "true"):
                self.tree_items(path, iid, out)

    def menu_items(self, menu, key):
        post = str(self.call(menu, "cget", "-postcommand"))
        if post:
            self.call("eval", post)
        last = self.call(menu, "index", "end")
        items = []
        if str(last) not in ("", "none"):
            for i in range(int(last) + 1):
                if str(self.call(menu, "type", i)) in ("command", "checkbutton",
                                                         "radiobutton", "cascade"):
                    items.append(str(self.call(menu, "entrycget", i, "-label")))
        if items:
            self.menus[key] = items

    def ordered(self):
        """In screen order: rows (an item whose middle falls inside a row's height joins
        it), top to bottom, then left to right in each row."""
        rows = []
        for it in sorted(self.items, key=lambda i: (i[0], i[2], i[3])):
            mid = (it[0] + it[1]) / 2
            if rows and rows[-1]["y0"] <= mid <= rows[-1]["y1"]:
                rows[-1]["items"].append(it)
                rows[-1]["y1"] = max(rows[-1]["y1"], it[0] + 1)
            else:
                rows.append({"y0": it[0], "y1": it[1], "items": [it]})
        out = []
        for row in rows:
            for it in sorted(row["items"], key=lambda i: (i[2], i[3])):
                out.extend(it[4])
        return out


class Inventory:
    def __init__(self):
        doc = Document(starter_library())
        self.hs = inventory_map(doc)
        path = os.path.join(tempfile.mkdtemp(prefix="inventory-map-"), "Inventory.hexmap")
        storage.write_map(path, doc)
        root = self.root = tk.Tk()
        root.geometry("1366x768+0+0")
        app = self.app = app_module.HexMapApp(root)
        pump(root, 1)
        app.load_path(path)
        root.geometry("1366x768+0+0")
        pump(root, 1)
        self.doc = app.doc
        os.makedirs(OUT, exist_ok=True)

    def map_texts(self):
        d = self.doc
        texts = set()
        texts |= {lv.name for lv in d.levels}
        texts |= {s.name for s in d.scales}
        texts |= {t.name for t in d.tags.values()}
        texts |= {d.tag_path(t) for t in d.tags} if hasattr(d, "tag_path") else set()
        for h in d.view_order:
            name = d.cell_name(h) if hasattr(d, "cell_name") else None
            if name:
                texts.add(name)
        return texts

    def save(self, name, path, note=""):
        root = self.root
        pump(root, 0.4)
        words = Words(root, self.map_texts())
        words.walk(str(path))
        data = {"piece": name, "note": note, "words": words.ordered(), "menus": words.menus}
        with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)
            f.write("\n")
        x, y = int(root.tk.call("winfo", "rootx", path)), int(root.tk.call("winfo", "rooty", path))
        w, h = int(root.tk.call("winfo", "width", path)), int(root.tk.call("winfo", "height", path))
        if w > 2 and h > 2:
            ImageGrab.grab(bbox=(x, y, x + w, y + h),
                           xdisplay=os.environ["DISPLAY"]).save(os.path.join(OUT, name + ".png"))
        print(f"{name}: {len(data['words'])} texts, {w}x{h}")

    def window(self, name, opener, note="", prepare=None, answer=None):
        """A piece in a window of its own (often modal): `opener` opens it; the newest
        window is saved, then closed (Cancel, No or Close where it has one). A window
        that doesn't show within a few seconds is noted in _missing.json and closed.
        `prepare(top)` puts the window in a state first; `answer` is the button to press
        in a question that comes before it (the window is the one that follows)."""
        root = self.root
        before = set(self.toplevels())
        tries = [0]
        errors = []
        done = [False]

        def grab():
            if done[0]:
                return
            new = [w for w in self.toplevels() if w not in before]
            if not new:
                tries[0] += 1
                if tries[0] < 20:
                    root.after(300, grab)
                else:
                    errors.append("no window opened")
                return
            top = new[-1]
            if answer and top.startswith(".__tk__messagebox"):
                for path, text in self.buttons(top):
                    if text == answer:
                        root.tk.call(path, "invoke")   # its window comes next
                        before.add(top)
                        tries[0] = 0
                        root.after(600, grab)
                        return
            done[0] = True
            try:
                if prepare is not None:
                    prepare(top)
                    pump(root, 0.4)
                self.save(name, top, note)
            except Exception as e:
                errors.append(f"{type(e).__name__}: {e}")
            self.close(top)

        def sweep():   # a modal window the close didn't reach, or a second one it opened
            for w in self.toplevels():
                if w not in before:
                    self.close(w)
        root.after(900, grab)
        try:
            opener()
        except Exception as e:   # a modal opener returns once its window is closed
            errors.append(f"{type(e).__name__}: {e}")
        end = time.time() + 8   # a window that isn't modal: wait for it here
        while not done[0] and time.time() < end:
            pump(root, 0.1)
        done[0] = True
        sweep()
        pump(root, 0.3)
        if not os.path.isfile(os.path.join(OUT, name + ".json")):
            missing.append({"piece": name, "why": "; ".join(errors) or "not saved"})

    def toplevels(self):
        out = []

        def walk(p):
            for c in self.root.tk.call("winfo", "children", p) or ():
                c = str(c)
                if str(self.root.tk.call("winfo", "toplevel", c)) == c:
                    # Tooltips and dropdown lists are windows too, without a frame.
                    if str(self.root.tk.call("winfo", "ismapped", c)) == "1" and str(
                            self.root.tk.call("wm", "overrideredirect", c)) in ("0", ""):
                        out.append(c)
                walk(c)
        walk(".")
        return out

    def close(self, top):
        try:
            self._close(top)
        except tk.TclError:   # it closed by itself meanwhile
            pass

    def buttons(self, top, classes=("Button", "TButton")):
        tkc = self.root.tk.call
        for c in tkc("winfo", "children", top) or ():
            c = str(c)
            if str(tkc("winfo", "class", c)) in classes:
                yield c, str(tkc(c, "cget", "-text"))
            yield from self.buttons(c, classes)

    def _close(self, top):
        tkc = self.root.tk.call
        for want in ("Cancel", "No", "Close", "OK"):
            for path, text in self.buttons(top):
                if text == want:
                    try:
                        tkc(path, "invoke")
                        return
                    except tk.TclError:
                        pass
        try:
            tkc("destroy", top)
        except tk.TclError:
            pass

    def button(self, container, text):
        def walk(w):
            for c in w.winfo_children():
                try:
                    if c.winfo_class() in ("Button", "TButton") and str(c.cget("text")) == text:
                        return c
                except tk.TclError:
                    pass
                found = walk(c)
                if found is not None:
                    return found
            return None
        return walk(container)

    def select(self, hexes):
        app = self.app
        app.selection.set_many(hexes)
        app.selection_changed()
        pump(self.root, 0.5)

    # ------------------------------------------------------------------ pieces
    def run(self, steps=None):
        """Every step, or only those named (INVENTORY_STEPS=windows,stage15_windows):
        _missing.json keeps what the other steps noted."""
        app, root = self.app, self.root
        steps = steps or ["paint_pieces", "windows", "annotate_pieces", "showcase_pieces",
                          "stage15_windows"]
        for step in steps:
            try:
                getattr(self, step)()
            except Exception as e:
                missing.append({"piece": step, "why": repr(e)})
                app.set_mode(PAINT)
        tried = {m["piece"] for m in missing} | {
            os.path.splitext(f)[0] for f in os.listdir(OUT) if f.endswith(".json")}
        path = os.path.join(OUT, "_missing.json")
        before = []
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                before = [m for m in json.load(f) if m["piece"] not in tried]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(before + missing, f, indent=1)
            f.write("\n")
        root.destroy()

    def paint_pieces(self):
        app, root = self.app, self.root
        app.set_mode(PAINT)
        for title in list(app.sections):   # every section shown, unfolded
            app.stash.unstash("section:" + title)
            sec = app.sections[title]
            if getattr(sec, "collapsed", False):
                sec.toggle()
        app.stash.unstash("details")
        self.select([self.hs[20]])
        for title, sec in app.sections.items():
            self.scroll_to(sec.frame)   # each section on its own, in view
            self.save("section-" + slug(title), sec.frame)
        # The picked image's controls under the Layers list (the place boxes, Lock, Crop).
        app.layers_panel.pick_image(app.doc.images[0].id)
        pump(root, 0.5)
        self.scroll_to(app.sections["Layers"].frame)
        self.save("section-layers-image-picked", app.sections["Layers"].frame)
        app.layers_panel.pick_image(None)
        pump(root, 0.3)
        self.save("right-panel", app.right.frame if hasattr(app.right, "frame")
                  else app.right.inner)
        self.save("hex-details-one-hex", app.details)
        self.select([self.hs[20], self.hs[30], self.hs[40]])
        self.save("hex-details-several-hexes", app.details)
        app.stash.stash("section:Grid")
        pump(root, 0.3)
        self.save("stash-tray-paint", app.stash.row)
        app.stash.unstash("section:Grid")

    def scroll_to(self, frame):
        """Bring a left-panel section into view (the panel scrolls)."""
        canvas = self.app.left.body._canvas
        inner = self.app.left.inner
        inner.update_idletasks()
        y = frame.winfo_rooty() - inner.winfo_rooty()
        canvas.yview_moveto(max(0.0, y / max(1, inner.winfo_height())))
        pump(self.root, 0.4)

    def windows(self):
        app = self.app
        app.set_mode(PAINT)
        self.select([self.hs[20]])
        d = app.details
        self.window("details-window", lambda: app.open_details_window([self.hs[20]]))
        # The tag windows, from Hex details' buttons, with "city" chosen in the checklist.
        checklist = d.checklist
        chosen = next(t for t in app.doc.tags if checklist.tree.exists(t))
        # What each button runs (Button.invoke loses the chosen row after the first one).
        for text, opener in (("New...", lambda: d._new_tag(False)),
                             ("Child...", lambda: d._new_tag(True)),
                             ("Rename...", lambda: d._manage("rename")),
                             ("Edit...", lambda: d._manage("edit")),
                             ("Move...", lambda: d._manage("move")),
                             ("Delete...", lambda: d._manage("delete"))):
            checklist.choose(chosen)   # the buttons act on the chosen row
            pump(self.root, 0.3)
            self.window("tag-window-" + slug(text), opener)
        b = self.button(d, "+ Field for this hex")
        if b is not None:
            self.window("new-hex-field-window", b.invoke)

            def some(top):   # "Some": the tag checklist shows
                for path, text in self.buttons(top, ("Radiobutton", "TRadiobutton")):
                    if text == "Some":
                        self.root.tk.call(path, "invoke")
            self.window("new-hex-field-window-some", b.invoke, prepare=some)
        else:
            missing.append({"piece": "new-hex-field-window", "why": "no button"})
        icon = app.doc.palette_icon("p_star")
        self.window("link-icon-to-tag-window",
                    lambda: app.link_icon_to_tags(getattr(icon, "id", "p_star")))

    def annotate_pieces(self):
        app, root = self.app, self.root
        app.set_mode(ANNOTATE)
        pump(root, 0.6)
        self.select([self.hs[20]])
        for key, _name in app_module.TOOLS:
            app.tool_var.set(key)
            app._on_tool_change()
            pump(root, 0.4)
            self.save("annotate-toolbar-" + key, app.annotate_bar.frame)
        app.tool_var.set("select")
        app._on_tool_change()
        self.save("levels-and-scales-bar", app.level_control.float.frame)
        app.column.open_find()
        app.column.relayout()
        pump(root, 0.5)
        self.save("find-bar", app.column.find_float.frame)
        app.set_annotate_details(True)
        pump(root, 0.5)
        self.save("annotate-hex-details", app.column.details_float.frame)
        app.stash.stash("find")
        pump(root, 0.4)
        self.save("stash-tray", app.stash.tray.frame)
        app.stash.unstash("find")

    def showcase_pieces(self):
        app, root = self.app, self.root
        app.set_mode(SHOWCASE)
        pump(root, 0.6)
        self.select([self.hs[20]])
        app.column.refresh()
        app.column.relayout()
        pump(root, 0.5)
        self.save("showcase-card", app.column.card_float.frame)
        self.save("levels-and-scales-bar-showcase", app.level_control.float.frame)
        app.set_mode(PAINT)
        pump(root, 0.5)

    def stage15_windows(self):
        app = self.app
        app.set_mode(PAINT)
        self.select([self.hs[20]])
        for name, opener, *answer in (
                ("palettes-window", app.open_palette_manager),
                ("icon-palettes-window", app.open_icon_palette_manager),
                ("icon-editor-window", lambda: app.open_icon_editor(self.hs[40])),
                ("swatch-editor-window", app.new_swatch, "Yes"),
                ("route-palettes-window", app.open_route_palettes),
                ("auto-tag-rules-window", app.open_rules_editor),
                ("placeholder-names-window", app.open_placeholder_dialog),
                ("shortcuts-window", app.open_shortcuts),
                ("theme-editor-window", app.open_themes_window),
                ("elevation-shading-window", app.open_shading_window),
                ("export-window", app.export_image),
                ("portal-dialog-window", lambda: self.button(app.details, "Portal...").invoke()),
                ("help-window", app.show_help)):
            self.window(name, opener, answer=answer[0] if answer else None)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


if __name__ == "__main__":
    only = os.environ.get("INVENTORY_STEPS")
    Inventory().run(only.split(",") if only else None)
