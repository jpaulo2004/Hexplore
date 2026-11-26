"""Pop-outs (7.28): a left-panel section, or the Hex details panel, can leave its panel
for a window of its own (the user's "more hover windows").

A button in its header switches a pop-out between two kinds:
- floating over the map, as the hover window does (7.25): dragged by its header, kept
  inside the map, with a corner to size it by;
- a separate window, which can go anywhere, another monitor included.
Closing it (its x, or the separate window's own close button) puts it back in its
panel where it was. It can be stashed (7.27) like the panel it came from. Its kind,
place and size are remembered: "popouts" in settings.json has the kind and the
separate window's geometry, "floating" the place and size over the map.

Tk can't move a widget to another parent, so the panel's frame is made in the main
window's body (see widgets.Section): floating, that frame is placed over the map; as a
separate window, Tk's `wm manage` makes the same frame a window and `wm forget` turns
it back into a frame.

Pop-outs belong to Paint, like the panels they come from: Annotate and Showcase hide
them, and going back to Paint shows them again.
"""

import tkinter as tk

from ..modes import PAINT
from .floating import MARGIN, Floater, Spot
from .place import centered, on_screen, parse_geometry

FLOAT, WINDOW = "float", "window"
KINDS = (FLOAT, WINDOW)
TIPS = {FLOAT: "Make it a separate window (it can go anywhere, another monitor too)",
        WINDOW: "Float it over the map instead"}
CASCADE = 28   # design pixels between pop-outs at their first places


class PopOut:
    """`frame` is the panel's frame, made in the window's body. `undock()` takes it out
    of its panel (and readies its content); `dock()` puts it back. `width()` is the
    panel's width, which a pop-out starts with. A `tall` pop-out reaches down the map
    until it is sized by hand (Hex details)."""

    def __init__(self, app, key, title, frame, undock, dock, width, tall=False):
        self.app, self.key, self.title, self.frame = app, key, title, frame
        self.undock, self.dock, self.width = undock, dock, width
        self.kind = None          # None while it is in its panel
        self.hidden = False       # stashed, or not in Paint
        saved = (app.settings.get("popouts") or {}).get(key)
        geometry = saved.get("geometry") if isinstance(saved, dict) else None
        self.geometry = geometry if isinstance(geometry, str) else None
        self.floater = Floater(app, "popout:" + key, title, frame=frame, fill=tall,
                               resizable=True, on_close=self.close,
                               on_stash=lambda: app.stash.stash(key))
        self.kind_button = self.floater.add_tool("window", self.toggle_kind, TIPS[FLOAT])
        app.bind_shortcuts(frame)   # Ctrl shortcuts work in the separate window too

    def saved_kind(self):
        saved = (self.app.settings.get("popouts") or {}).get(self.key)
        kind = saved.get("kind") if isinstance(saved, dict) else None
        return kind if kind in KINDS else None

    # ------------------------------------------------------------ out and back
    def pop(self, kind=FLOAT):
        """Take the panel out of its panel, as `kind`."""
        if self.kind is not None:
            self.set_kind(kind)
            return
        self.floater.min_width = self.width()
        self.undock()
        self.floater.show_header(True)
        if self.floater.spot is None:
            # A first place: cascading from the top left, so pop-outs don't hide each other.
            n = sum(1 for p in self.app.popouts.values() if p.kind == FLOAT)
            px = self.app.px
            self.floater.spot = Spot(px(MARGIN + CASCADE * n), px(MARGIN + CASCADE * n))
        self._enter(kind)
        self._save()

    def close(self):
        """Back into its panel, where it was."""
        if self.kind is None:
            return
        self._leave()
        self.kind = None
        self.floater.show_header(False)
        self.dock()
        self._save()

    def toggle_kind(self):
        self.set_kind(WINDOW if self.kind == FLOAT else FLOAT)

    def set_kind(self, kind):
        if kind == self.kind or self.kind is None:
            return
        self._leave()
        self._enter(kind)
        self._save()

    def _enter(self, kind):
        self.kind = kind
        if kind == WINDOW and not self._manage():
            self.kind = kind = FLOAT
        f = self.floater
        f.fixed = kind == WINDOW   # a separate window moves by its own title bar
        if kind == WINDOW:
            f.grip.pack_forget()
            self.frame.configure(highlightthickness=0)
        else:
            f.grip.pack(side="right", padx=(0, self.app.px(6)), after=f.tools)
            self.frame.configure(highlightthickness=1)
        self.kind_button.set_symbol("window" if kind == FLOAT else "float")
        self.kind_button.tooltip.text = TIPS[kind]
        self.refresh(force=True)

    def _leave(self):
        if self.kind == FLOAT:
            self.floater.hide()
        elif self.kind == WINDOW:
            self.geometry = self.window_geometry()
            self.frame.tk.call("wm", "forget", self.frame)

    def _manage(self):
        """Make the frame a window of its own; False where Tk can't (it floats then)."""
        f, app = self.frame, self.app
        try:
            f.tk.call("wm", "manage", f)
        except tk.TclError:
            app.flash_status(f"{self.title} can't have a window of its own here; it floats "
                             "over the map instead.")
            return False
        f.tk.call("wm", "title", f, self.title)
        f.tk.call("wm", "protocol", f, "WM_DELETE_WINDOW", app.root.register(self.close))
        # Where it was, unless no screen shows that place any more (a monitor was
        # unplugged); the first time, or then, centered on the main window's screen (8.04).
        geo = parse_geometry(self.geometry)
        if geo is None or not on_screen(app.root, geo[2], geo[3], geo[0], geo[1]):
            f.update_idletasks()
            w = max(app.px(240), self.floater.min_width, f.winfo_reqwidth())
            h = max(app.px(200), min(f.winfo_reqheight(), app.root.winfo_height()))
            self.geometry = "{}x{}+{}+{}".format(*centered(app.root, w, h))
        f.tk.call("wm", "geometry", f, self.geometry)
        return True

    def window_geometry(self):
        if self.kind != WINDOW or not self.frame.winfo_ismapped():
            return self.geometry
        try:
            return str(self.frame.tk.call("wm", "geometry", self.frame))
        except tk.TclError:
            return self.geometry

    # ------------------------------------------------------------ shown or not
    def refresh(self, force=False):
        """Shown in Paint unless stashed; hidden (where it is) otherwise."""
        if self.kind is None:
            return
        shown = self.app.mode == PAINT and not self.app.stash.is_stashed(self.key)
        if shown == (not self.hidden) and not force:
            return
        self.hidden = not shown
        f = self.frame
        if self.kind == FLOAT:
            if shown:
                self.floater.show()
            else:
                self.floater.hide()
        elif shown:
            if self.geometry:
                f.tk.call("wm", "geometry", f, self.geometry)
            f.tk.call("wm", "deiconify", f)
        else:
            if f.winfo_ismapped():   # a window never shown has no place of its own yet
                self.geometry = self.window_geometry()
            f.tk.call("wm", "withdraw", f)

    # ------------------------------------------------------------ remembering
    def forget(self):
        """Forget that it was popped out last time (it starts in its panel)."""
        pops = dict(self.app.settings.get("popouts") or {})
        if pops.pop(self.key, None) is not None:
            self.app.settings.set("popouts", pops)

    def _save(self):
        pops = dict(self.app.settings.get("popouts") or {})
        if self.kind is None:
            pops.pop(self.key, None)
        else:
            pops[self.key] = {"kind": self.kind, "geometry": self.window_geometry()}
        self.app.settings.set("popouts", pops)
        self.floater.save()
