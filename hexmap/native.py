"""The system's own windows for the new screen (12.02, 12.11): the Save / Don't Save /
Cancel question when the app window was closed with unsaved changes, the system's Open
and Save windows, and a message box. They run on the main thread, the only one that
touches tkinter, which is there wherever the old screen runs; the engine's thread asks
for them through `Native.ask` and waits for the answer.

These are the only parts of the new screen that aren't drawn by the browser: an app
window can't hold its closing for a question of its own (12.02), and a browser can't
give the engine the path of a file it opens or saves (12.11).
"""

import queue
import threading

POLL_MS = 40


class Native:
    """Runs dialogs on the main thread. `loop(done)` serves them until `done()` says
    to stop; `ask(fn)` (from any other thread) runs fn(root) there and returns its
    result."""

    def __init__(self):
        self.jobs = queue.Queue()
        self.root = None
        self._main = threading.current_thread()

    def ask(self, fn, timeout=None):
        if threading.current_thread() is self._main:
            return fn(self._root())
        box, done = {}, threading.Event()
        self.jobs.put((fn, box, done))
        done.wait(timeout)
        if "error" in box:
            raise box["error"]
        return box.get("value")

    def _root(self):
        if self.root is None:
            import tkinter as tk
            self.root = tk.Tk()
            self.root.withdraw()
            self.root.title("Hexplore")
        return self.root

    def loop(self, done):
        """Serve dialogs until done() is true (checked every POLL_MS)."""
        while not done():
            try:
                fn, box, ev = self.jobs.get(timeout=POLL_MS / 1000.0)
            except queue.Empty:
                if self.root is not None:
                    self.root.update()
                continue
            try:
                box["value"] = fn(self._root())
            except BaseException as exc:
                box["error"] = exc
            ev.set()
        if self.root is not None:
            try:
                self.root.destroy()
            except Exception:
                pass
            self.root = None

    # ------------------------------------------------------------ the dialogs
    def ask_save_changes(self, name, colors):
        """The old screen's question (legacy_ui/dialogs.SaveChangesDialog), in the theme's
        `colors`: "save", "discard" or None (cancel)."""
        return self.ask(lambda root: _save_changes(root, name, colors))

    def ask_open_path(self, start=None):
        """File > Open Map... (12.11): the old screen's Open window; a path or None."""
        def run(root):
            from tkinter import filedialog
            with _in_front(root) as parent:
                return filedialog.askopenfilename(
                    parent=parent, title="Open map", initialdir=start or None,
                    filetypes=[("Hex maps", "*.hexmap *.json"), ("All files", "*.*")]) or None
        return self.ask(run)

    def ask_photo_path(self):
        """A photo's Choose... (14.05, app.import_photo_file): the old screen's window; a
        path or None."""
        def run(root):
            from tkinter import filedialog
            from .photos import PHOTO_TYPES
            with _in_front(root) as parent:
                return filedialog.askopenfilename(parent=parent, title="Choose a photo",
                                                  filetypes=PHOTO_TYPES) or None
        return self.ask(run)

    def ask_image_path(self, start=None):
        """File > Import Image... (14b, app.import_image): the old screen's window; a path
        or None."""
        def run(root):
            from tkinter import filedialog
            from .photos import PHOTO_TYPES
            with _in_front(root) as parent:
                return filedialog.askopenfilename(
                    parent=parent, title="Import Image", initialdir=start or None,
                    filetypes=PHOTO_TYPES) or None
        return self.ask(run)

    def ask_attachment_path(self):
        """Hex details' Browse... (14.07, DetailsForm._browse): the old screen's window; a
        path or None."""
        def run(root):
            from tkinter import filedialog
            with _in_front(root) as parent:
                return filedialog.askopenfilename(parent=parent, title="Attach a file") or None
        return self.ask(run)

    def ask_save_path(self, initial, start=None):
        """File > Save As... (12.11): the old screen's Save window; a path or None."""
        def run(root):
            from tkinter import filedialog
            with _in_front(root) as parent:
                return filedialog.asksaveasfilename(
                    parent=parent, title="Save map", defaultextension=".hexmap",
                    initialfile=initial, initialdir=start or None,
                    filetypes=[("Hex map", "*.hexmap"), ("All files", "*.*")]) or None
        return self.ask(run)

    def ask_palette_open_path(self, start=None):
        """Edit > Palettes... Import... (15.10): a .hexpalette file path or None."""
        def run(root):
            import os
            from tkinter import filedialog
            from .settings import ASSETS_DIR
            with _in_front(root) as parent:
                return filedialog.askopenfilename(
                    parent=parent, title="Import palette",
                    initialdir=start or os.path.join(ASSETS_DIR, "palettes"),
                    filetypes=[("Hex palette", "*.hexpalette"), ("All files", "*.*")]) or None
        return self.ask(run)

    def ask_palette_save_path(self, initial, start=None):
        """Edit > Palettes... Export... (15.10): save path for a .hexpalette or None."""
        def run(root):
            from tkinter import filedialog
            with _in_front(root) as parent:
                return filedialog.asksaveasfilename(
                    parent=parent, title="Export palette", defaultextension=".hexpalette",
                    initialfile=initial, initialdir=start or None,
                    filetypes=[("Hex palette", "*.hexpalette"), ("All files", "*.*")]) or None
        return self.ask(run)

    def ask_export_path(self, initial, fmt="png", start=None):
        """File > Export Image... (15.15): the system's Save window; a path or None."""
        jpeg = fmt == "jpeg"
        ext = ".jpg" if jpeg else ".png"
        types = [("JPEG image", "*.jpg *.jpeg")] if jpeg else [("PNG image", "*.png")]

        def run(root):
            from tkinter import filedialog
            with _in_front(root) as parent:
                return filedialog.asksaveasfilename(
                    parent=parent, title="Export image", defaultextension=ext,
                    initialfile=initial, initialdir=start or None, filetypes=types) or None
        return self.ask(run)


class _in_front:
    """The parent for the system's Open and Save windows. On Windows, a program that
    isn't in front can't bring its windows forward, so they would open behind the app
    window: they get an invisible parent that stays on top. Elsewhere, the hidden root."""

    def __init__(self, root):
        self.root = root
        self.top = None

    def __enter__(self):
        import sys
        if sys.platform != "win32":
            return self.root
        import tkinter as tk
        try:
            top = self.top = tk.Toplevel(self.root)
            top.overrideredirect(True)
            top.attributes("-alpha", 0.0)
            top.attributes("-topmost", True)
            sw, sh = top.winfo_screenwidth(), top.winfo_screenheight()
            top.geometry(f"1x1+{sw // 2}+{sh // 3}")
            top.lift()
            top.update()
            top.focus_force()
            return top
        except tk.TclError:
            return self.root

    def __exit__(self, *exc):
        if self.top is not None:
            try:
                self.top.destroy()
            except Exception:
                pass
        return False


def _save_changes(root, name, c):
    """Save / Don't Save / Cancel, in the theme's colors, over everything."""
    import tkinter as tk
    bg, fg = c.get("panels", "#1a1d24"), c.get("text", "#e6e9ef")
    muted, btn = c.get("muted", "#8b93a3"), c.get("buttons", "#2a303b")
    accent, on_accent = c.get("accent", "#5b8cff"), c.get("on_accent", "#ffffff")
    win = tk.Toplevel(root)
    win.title("Unsaved changes")
    win.configure(bg=bg, padx=18, pady=14)
    win.resizable(False, False)
    win.attributes("-topmost", True)
    result = {"v": None}

    def done(v):
        result["v"] = v
        win.destroy()

    tk.Label(win, text=f"Save changes to {name}?", bg=bg, fg=fg,
             font=("TkDefaultFont", 11, "bold"), anchor="w").pack(fill="x")
    tk.Label(win, text="Your changes will be lost if you don't save them.", bg=bg, fg=muted,
             anchor="w").pack(fill="x", pady=(6, 12))
    row = tk.Frame(win, bg=bg)
    row.pack(fill="x")
    for text, value, main in (("Save", "save", True), ("Don't Save", "discard", False),
                              ("Cancel", None, False)):
        b = tk.Button(row, text=text, command=lambda v=value: done(v), relief="flat",
                      bg=accent if main else btn, fg=on_accent if main else fg,
                      activebackground=accent if main else btn, padx=12, pady=4)
        b.pack(side="right", padx=(8, 0))
        if main:
            b.focus_set()
    win.bind("<Return>", lambda e: done("save"))
    win.bind("<Escape>", lambda e: done(None))
    win.protocol("WM_DELETE_WINDOW", lambda: done(None))
    win.update_idletasks()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    win.geometry(f"+{(sw - w) // 2}+{(sh - h) // 3}")
    win.deiconify()
    win.lift()
    win.focus_force()
    win.grab_set()
    root.wait_window(win)
    return result["v"]
