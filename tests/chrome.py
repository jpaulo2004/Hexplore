"""The new screen's test bench (12.03): Google Chrome driven from Python over its
DevTools protocol, with 12.01's WebSocket code. No third-party code, and nothing here
is needed to run Hexplore.

- `Browser` starts Chrome without a window (headless) or, for the real key tests, as an
  app window on the X display the suite runs under (Xvfb).
- `Page` drives one page: evaluate JavaScript, wait for the screen to settle, press and
  hold keys, move, click, drag and wheel the mouse, take screenshots, read pixels; every
  error in the page's console is kept, and `ScreenCase` fails a test on any.
- `XKeys` presses real keys through the X server (XTest, by ctypes), so a windowed
  browser handles them as it would a person's: the only way to see that a key does not
  set off the browser itself.

Set HEXPLORE_CHROME to a browser's path to use that one.
"""

import base64
import ctypes
import json
import os
import queue
import re
import shutil
import struct
import subprocess
import tempfile
import threading
import time
import unittest
import zlib

import helpers  # noqa: F401  (the app on the path)

from hexmap import app_window, websocket


def find_chrome():
    """A Chrome (or Chromium, or Edge) to test with, or None."""
    env = os.environ.get("HEXPLORE_CHROME")
    if env and os.path.isfile(env):
        return env
    return app_window.find_browser()


CHROME = find_chrome()
NO_CHROME = "Google Chrome isn't installed: the new screen's tests need it"


# ---------------------------------------------------------------------------
# Keys: Tk/X key names (as hexmap/shortcuts.py writes them) to the DOM's
# ---------------------------------------------------------------------------
_NAMED = {
    "Tab": ("Tab", "Tab", 9), "Escape": ("Escape", "Escape", 27),
    "Return": ("Enter", "Enter", 13), "space": (" ", "Space", 32),
    "BackSpace": ("Backspace", "Backspace", 8), "Delete": ("Delete", "Delete", 46),
    "Home": ("Home", "Home", 36), "End": ("End", "End", 35),
    "Prior": ("PageUp", "PageUp", 33), "Next": ("PageDown", "PageDown", 34),
    "Left": ("ArrowLeft", "ArrowLeft", 37), "Up": ("ArrowUp", "ArrowUp", 38),
    "Right": ("ArrowRight", "ArrowRight", 39), "Down": ("ArrowDown", "ArrowDown", 40),
    "backslash": ("\\", "Backslash", 220), "semicolon": (";", "Semicolon", 186),
    "slash": ("/", "Slash", 191), "period": (".", "Period", 190),
    "comma": (",", "Comma", 188), "minus": ("-", "Minus", 189),
    "equal": ("=", "Equal", 187), "plus": ("=", "Equal", 187),
    "bracketleft": ("[", "BracketLeft", 219), "bracketright": ("]", "BracketRight", 221),
    "apostrophe": ("'", "Quote", 222), "grave": ("`", "Backquote", 192),
}
_SHIFTED = {"\\": "|", ";": ":", "/": "?", ".": ">", ",": "<", "-": "_", "=": "+", "[": "{",
            "]": "}", "'": '"', "`": "~", "1": "!", "2": "@", "3": "#", "4": "$", "5": "%",
            "6": "^", "7": "&", "8": "*", "9": "(", "0": ")"}
MOD_BITS = {"Alt": 1, "Ctrl": 2, "Meta": 4, "Shift": 8}


def parse_spec(spec):
    """("Ctrl+Shift+s") -> (["Ctrl", "Shift"], "s")."""
    parts = spec.split("+")
    if spec.endswith("+") and len(parts) > 1:   # "Ctrl++"
        parts = parts[:-2] + ["plus"]
    return parts[:-1], parts[-1]


def dom_key(name, shift=False):
    """(key, code, keyCode, text) of a key name."""
    if re.fullmatch(r"F\d{1,2}", name):
        n = int(name[1:])
        return name, name, 111 + n, ""
    if name in _NAMED:
        key, code, vk = _NAMED[name]
        if name == "plus":
            shift = True
        text = key if len(key) == 1 else ("\r" if key == "Enter" else "")
        if shift and key in _SHIFTED:
            key = text = _SHIFTED[key]
        return key, code, vk, text
    if len(name) == 1 and name.isalpha():
        up = name.upper()
        key = up if shift else name.lower()
        return key, f"Key{up}", ord(up), key
    if len(name) == 1 and name.isdigit():
        key = _SHIFTED[name] if shift else name
        return key, f"Digit{name}", ord(name), key
    raise ValueError(f"unknown key {name!r}")


# ---------------------------------------------------------------------------
# PNG reading, for pixels from screenshots without Pillow
# ---------------------------------------------------------------------------
def png_pixels(data):
    """(width, height, rows) of an 8-bit RGB or RGBA PNG; rows[y] is bytes of RGB(A)."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w = 8, [], 0
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
            assert depth == 8 and ctype in (2, 6), "only 8-bit RGB(A)"
            bpp = 3 if ctype == 2 else 4
        elif kind == b"IDAT":
            idat.append(body)
        pos += 12 + n
    raw = zlib.decompress(b"".join(idat))
    stride = w * bpp
    rows, prev = [], bytearray(stride)
    for y in range(h):
        f = raw[y * (stride + 1)]
        line = bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(bytes(line))
        prev = line
    return w, h, rows, bpp


def pixel(png, x, y):
    w, h, rows, bpp = png_pixels(png) if not isinstance(png, tuple) else png
    r = rows[y][x * bpp:x * bpp + 3]
    return "#%02x%02x%02x" % tuple(r)


def close_colors(a, b, slack=6):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return all(abs(x - y) <= slack for x, y in zip(pa, pb))


# ---------------------------------------------------------------------------
# The browser
# ---------------------------------------------------------------------------
class Browser:
    """Chrome with its DevTools protocol open on a free port. `app_url` starts it as
    an app window on the X display instead of headless."""

    def __init__(self, headless=True, app_url=None, size=(1366, 768), extra=()):
        self.profile = tempfile.mkdtemp(prefix="hexplore-chrome-")
        flags = [
            f + (",BackForwardCache" if headless and f.startswith("--disable-features=") else "")
            for f in app_window.QUIET_FLAGS
        ]
        args = [CHROME, f"--user-data-dir={self.profile}", "--remote-debugging-port=0",
                "--no-sandbox", f"--window-size={size[0]},{size[1]}", "--hide-scrollbars",
                "--force-device-scale-factor=1", "--disable-gpu-shader-disk-cache",
                *flags, *extra]
        if headless:
            args += ["--headless=new", "--app=data:text/html,"]
        else:
            args += [f"--app={app_url}", "--window-position=0,0"]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        url = self._devtools_url()
        if url is None:
            self.close()
            raise RuntimeError("Chrome didn't start")
        self.conn = websocket.connect(url)
        self._ids = iter(range(1, 1 << 30))
        self._waiting = {}
        self._sessions = {}
        self._lock = threading.Lock()
        threading.Thread(target=self._read, daemon=True).start()
        # Headless Edge keeps browser-tab shortcuts (Ctrl+Shift+S for Web Capture)
        # unless the page runs in the initial --app window, matching app_window.py.
        # BackForwardCache is turned off so navigating back to data:text/html, on
        # Page.close() closes the WebSocket at once instead of parking the page.
        self._app_target = None
        self._app_busy = False
        if headless:
            t = next((t for t in self.targets() if t["type"] == "page"), None)
            if t:
                self._app_target = t["targetId"]

    def _devtools_url(self, wait=60):
        """The address of the browser's DevTools, from the line it prints on its error
        output or, where it prints nothing there (Chrome and Edge on Windows, 14.01), the
        file `DevToolsActivePort` it writes in its profile (the port, then the path)."""
        lines = queue.Queue()
        threading.Thread(target=self._drain, args=(lines,), daemon=True).start()
        port_file = os.path.join(self.profile, "DevToolsActivePort")
        end = time.monotonic() + wait
        while time.monotonic() < end:
            try:
                line = lines.get(timeout=0.1)
            except queue.Empty:
                line = ""
            m = re.search(r"DevTools listening on (ws://\S+)", line)
            if m:
                return m.group(1)
            try:
                with open(port_file, encoding="utf-8") as f:
                    port, path = (f.read().split("\n") + [""])[:2]
                if port.strip().isdigit() and path.strip():
                    return f"ws://127.0.0.1:{port.strip()}{path.strip()}"
            except OSError:
                pass
            if self.proc.poll() is not None and lines.empty():
                return None
        return None

    def _drain(self, lines=None):
        """Reads the browser's error output to its end (so it never blocks on a full
        pipe), handing each line to `lines` while someone waits for the address."""
        try:
            for raw in self.proc.stderr:
                if lines is not None:
                    lines.put(raw.decode("utf-8", "replace"))
        except (OSError, ValueError):
            pass

    def _read(self):
        try:
            while True:
                msg = json.loads(self.conn.receive())
                if "id" in msg:
                    box = self._waiting.pop(msg["id"], None)
                    if box is not None:
                        box.put(msg)
                else:
                    page = self._sessions.get(msg.get("sessionId"))
                    if page is not None:
                        page._event(msg)
        except websocket.Closed:
            for box in list(self._waiting.values()):
                box.put({"error": {"message": "browser closed"}})

    def send(self, method, params=None, session=None, timeout=30.0):
        with self._lock:
            mid = next(self._ids)
        box = queue.Queue()
        self._waiting[mid] = box
        msg = {"id": mid, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.conn.send(json.dumps(msg))
        try:
            got = box.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError(f"{method} didn't answer") from None
        if "error" in got:
            raise RuntimeError(f"{method}: {got['error'].get('message')}")
        return got.get("result", {})

    def targets(self):
        return self.send("Target.getTargets")["targetInfos"]

    def new_page(self, url, size=(1366, 768)):
        if self._app_target and not self._app_busy:
            self._app_busy = True
            return self.attach(self._app_target, url, size)
        tid = self.send("Target.createTarget", {"url": "about:blank",
                                                "newWindow": True, "width": size[0],
                                                "height": size[1]})["targetId"]
        return self.attach(tid, url, size)

    def attach(self, target_id, url=None, size=None):
        sid = self.send("Target.attachToTarget", {"targetId": target_id,
                                                  "flatten": True})["sessionId"]
        page = Page(self, sid, target_id)
        self._sessions[sid] = page
        page.start(size)
        if url:
            page.goto(url)
        return page

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        try:
            self.proc.stderr.close()
        except (OSError, ValueError):
            pass
        shutil.rmtree(self.profile, ignore_errors=True)


class Page:
    def __init__(self, browser, session, target):
        self.b, self.session, self.target = browser, session, target
        self.errors = []
        self.events = queue.Queue()
        self.mods = 0
        # With the frame (12.10) the map is not at the page's corner: a ScreenCase's
        # page gives its mouse events and pictures in the map's own coordinates, as
        # MapView.centerOf gives them (and a picture without a clip is of the map).
        self.map_relative = False

    def send(self, method, params=None, timeout=30.0):
        return self.b.send(method, params, self.session, timeout)

    def start(self, size=None):
        for domain in ("Page", "Runtime", "Log"):
            self.send(f"{domain}.enable")
        if size:
            self.send("Emulation.setDeviceMetricsOverride", {
                "width": size[0], "height": size[1], "deviceScaleFactor": 1, "mobile": False})

    def _event(self, msg):
        method, p = msg.get("method"), msg.get("params", {})
        if method == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            self.errors.append(d.get("exception", {}).get("description") or d.get("text"))
        elif method == "Runtime.consoleAPICalled" and p.get("type") in ("error", "assert"):
            self.errors.append(" ".join(str(a.get("value", a.get("description", "")))
                                        for a in p.get("args", [])))
        elif method == "Log.entryAdded" and p.get("entry", {}).get("level") == "error":
            e = p["entry"]
            text = e.get("text", "")
            # The favicon of about:blank and the like are not the screen's errors.
            if "favicon" not in text and "about:blank" not in e.get("url", ""):
                self.errors.append(text)
        self.events.put(msg)

    def goto(self, url):
        self.send("Page.navigate", {"url": url})
        self.wait("document.readyState === 'complete' && !!window.hexplore", timeout=40.0)

    def eval(self, expr, timeout=30.0):
        got = self.send("Runtime.evaluate", {"expression": expr, "returnByValue": True,
                                             "awaitPromise": True}, timeout)
        if "exceptionDetails" in got:
            d = got["exceptionDetails"]
            raise RuntimeError(d.get("exception", {}).get("description") or d.get("text"))
        return got.get("result", {}).get("value")

    def wait(self, expr, timeout=20.0, step=0.03):
        end = time.monotonic() + timeout
        while True:
            try:
                got = self.eval(expr)
            except RuntimeError:
                got = None
            if got:
                return got
            if time.monotonic() > end:
                raise AssertionError(f"waited in vain for: {expr}")
            time.sleep(step)

    def settle(self, timeout=20.0):
        """Wait until the screen has nothing on its way and has drawn what it has."""
        return self.eval("hexplore.settle()", timeout)

    # ------------------------------------------------------------ keys
    def key(self, spec, up=True):
        """Press (and release) a key written as hexmap/shortcuts.py writes keys."""
        mods, name = parse_spec(spec)
        bits = sum(MOD_BITS[m] for m in mods)
        for m in mods:
            self._modifier(m, True, bits)
        key, code, vk, text = dom_key(name, "Shift" in mods)
        params = {"modifiers": bits, "key": key, "code": code, "windowsVirtualKeyCode": vk,
                  "nativeVirtualKeyCode": vk}
        if text and not (bits & (MOD_BITS["Ctrl"] | MOD_BITS["Alt"] | MOD_BITS["Meta"])):
            self.send("Input.dispatchKeyEvent", dict(params, type="keyDown", text=text,
                                                     unmodifiedText=text))
        else:
            self.send("Input.dispatchKeyEvent", dict(params, type="rawKeyDown"))
        if up:
            self.send("Input.dispatchKeyEvent", dict(params, type="keyUp"))
            for m in reversed(mods):
                self._modifier(m, False, 0)

    def hold(self, spec):
        self.key(spec, up=False)

    def release(self, spec):
        mods, name = parse_spec(spec)
        key, code, vk, _t = dom_key(name, "Shift" in mods)
        self.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": key, "code": code,
                                             "windowsVirtualKeyCode": vk, "modifiers": 0})
        for m in reversed(mods):
            self._modifier(m, False, 0)

    def _modifier(self, m, down, bits):
        key = {"Ctrl": "Control", "Alt": "Alt", "Shift": "Shift", "Meta": "Meta"}[m]
        vk = {"Ctrl": 17, "Alt": 18, "Shift": 16, "Meta": 91}[m]
        self.send("Input.dispatchKeyEvent", {"type": "rawKeyDown" if down else "keyUp",
                                             "key": key, "code": key + "Left",
                                             "windowsVirtualKeyCode": vk, "modifiers": bits})

    def type_text(self, text):
        self.send("Input.insertText", {"text": text})

    def map_box(self):
        """(left, top, width, height) of the map in the page, or the whole page."""
        if not self.map_relative:
            return None
        return self.eval("""(() => { const m = window.hexplore && hexplore.map;
            if (!m) return [0, 0, innerWidth, innerHeight];
            const r = m.el.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; })()""")

    def _origin(self):
        box = self.map_box()
        return (box[0], box[1]) if box else (0, 0)

    # ------------------------------------------------------------ the mouse
    def _mouse(self, kind, x, y, button="none", buttons=0, clicks=0, mods=0, origin=None):
        ox, oy = origin if origin is not None else self._origin()
        x, y = x + ox, y + oy
        self.send("Input.dispatchMouseEvent", {"type": kind, "x": x, "y": y, "button": button,
                                               "buttons": buttons, "clickCount": clicks,
                                               "modifiers": mods})

    def move(self, x, y, buttons=0, mods=0, origin=None):
        self._mouse("mouseMoved", x, y, buttons=buttons, mods=mods, origin=origin)

    def press(self, x, y, button="left", mods=0, origin=None):
        bit = {"left": 1, "right": 2, "middle": 4}[button]
        self._mouse("mousePressed", x, y, button, bit, 1, mods, origin)

    def release_mouse(self, x, y, button="left", mods=0, origin=None):
        self._mouse("mouseReleased", x, y, button, 0, 1, mods, origin)

    def click(self, x, y, button="left", mods=0):
        o = self._origin()
        self.move(x, y, mods=mods, origin=o)
        self.press(x, y, button, mods, o)
        self.release_mouse(x, y, button, mods, o)

    def drag(self, points, button="left", mods=0, step_wait=0.0):
        """Press at the first point, move through the others, release at the last."""
        bit = {"left": 1, "right": 2, "middle": 4}[button]
        o = self._origin()
        x, y = points[0]
        self.move(x, y, mods=mods, origin=o)
        self.press(x, y, button, mods, o)
        for x, y in points[1:]:
            self.move(x, y, buttons=bit, mods=mods, origin=o)
            if step_wait:
                time.sleep(step_wait)
        self.release_mouse(x, y, button, mods, o)

    def wheel(self, x, y, dy, dx=0, mods=0):
        ox, oy = self._origin()
        self.send("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": x + ox, "y": y + oy,
                                               "deltaX": dx, "deltaY": dy, "modifiers": mods})

    # The same in the page's own coordinates (the frame's controls).
    def page_click(self, x, y, button="left", mods=0):
        o = (0, 0)
        self.move(x, y, mods=mods, origin=o)
        self.press(x, y, button, mods, o)
        self.release_mouse(x, y, button, mods, o)

    def click_element(self, selector, dx=0.5, dy=0.5):
        """Click an element of the page (by a CSS selector), at its middle."""
        r = self.eval(f"""(() => {{ const e = document.querySelector({json.dumps(selector)});
            if (!e) return null; const r = e.getBoundingClientRect();
            return [r.left, r.top, r.width, r.height]; }})()""")
        if r is None:
            raise AssertionError(f"nothing on the page is {selector}")
        self.page_click(r[0] + r[2] * dx, r[1] + r[3] * dy)
        return r

    # ------------------------------------------------------------ pictures
    def screenshot(self, path=None, clip=None, whole=False):
        """A picture: of `clip` (x, y, w, h, on the map for a ScreenCase's page), of
        the map, or with `whole`, of the whole page."""
        params = {"format": "png", "captureBeyondViewport": False}
        box = None if whole else self.map_box()
        if clip:
            x, y, w, h = clip
            if box:
                x, y = x + box[0], y + box[1]
            params["clip"] = {"x": x, "y": y, "width": w, "height": h, "scale": 1}
        elif box:
            params["clip"] = {"x": box[0], "y": box[1], "width": box[2], "height": box[3],
                              "scale": 1}
        data = base64.b64decode(self.send("Page.captureScreenshot", params)["data"])
        if path:
            with open(path, "wb") as f:
                f.write(data)
        return data

    def pixel(self, x, y):
        """The color shown at (x, y) of the page, read from a screenshot."""
        return pixel(self.screenshot(clip=(x, y, 1, 1)), 0, 0)

    def close(self):
        if self.target == self.b._app_target:
            try:
                self.send("Page.navigate", {"url": "data:text/html,"}, timeout=10)
                self.wait("location.protocol === 'data:' && document.readyState === 'complete'",
                          timeout=5)
            except Exception:
                pass
            try:
                self.b.send("Target.detachFromTarget", {"sessionId": self.session}, timeout=10)
            except Exception:
                pass
            self.b._sessions.pop(self.session, None)
            self.b._app_busy = False
            return
        try:
            self.b.send("Target.closeTarget", {"targetId": self.target}, timeout=10)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Real keys through the X server (Linux, under Xvfb)
# ---------------------------------------------------------------------------
class XKeys:
    """Presses keys through XTest, as a keyboard would."""

    def __init__(self):
        self.x11 = ctypes.cdll.LoadLibrary("libX11.so.6")
        self.xt = ctypes.cdll.LoadLibrary("libXtst.so.6")
        x11, xt = self.x11, self.xt
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x11.XStringToKeysym.restype = ctypes.c_ulong
        x11.XStringToKeysym.argtypes = [ctypes.c_char_p]
        x11.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x11.XFlush.argtypes = [ctypes.c_void_p]
        x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
        xt.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int,
                                         ctypes.c_ulong]
        xt.XTestFakeMotionEvent.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                            ctypes.c_int, ctypes.c_ulong]
        self.dpy = x11.XOpenDisplay(None)
        if not self.dpy:
            raise OSError("no X display")

    @staticmethod
    def available():
        if not os.environ.get("DISPLAY"):
            return False
        try:
            XKeys().close()
            return True
        except OSError:
            return False

    def _code(self, name):
        sym = self.x11.XStringToKeysym(name.encode())
        return self.x11.XKeysymToKeycode(self.dpy, sym)

    def pointer(self, x, y):
        self.xt.XTestFakeMotionEvent(self.dpy, -1, x, y, 0)
        self.x11.XFlush(self.dpy)

    def press(self, spec):
        mods, name = parse_spec(spec)
        names = [{"Ctrl": "Control_L", "Alt": "Alt_L", "Shift": "Shift_L",
                  "Meta": "Super_L"}[m] for m in mods] + [name]
        for n in names:
            self.xt.XTestFakeKeyEvent(self.dpy, self._code(n), 1, 0)
        for n in reversed(names):
            self.xt.XTestFakeKeyEvent(self.dpy, self._code(n), 0, 0)
        self.x11.XFlush(self.dpy)

    def close(self):
        self.x11.XCloseDisplay(self.dpy)


# ---------------------------------------------------------------------------
# The test case
# ---------------------------------------------------------------------------
@unittest.skipIf(CHROME is None, NO_CHROME)
class ScreenCase(unittest.TestCase):
    """Starts headless Chrome once per class; each test gets an engine (on a fresh
    user_data, with `map_path` opened if the class sets it), its door, and the screen
    open in a page of `size`. A test fails on any error in the screen's console."""

    size = (1366, 768)
    map_path = None
    # The right panel (14.07) is open at first, as today; the tests written before it
    # (Stages 12 and 13, and 14.00 to 14.06) measure the map without it, so they start
    # with it folded. Hex details' tests open it.
    right_panel = False

    @classmethod
    def setUpClass(cls):
        cls.browser = Browser()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()

    def setUp(self):
        from hexmap.door import Engine
        from hexmap.server import Door
        self.tmp = tempfile.mkdtemp(prefix="hexplore12s-")
        self._env = os.environ.get("HEXMAP_USER_DATA")
        os.environ["HEXMAP_USER_DATA"] = os.path.join(self.tmp, "user_data")
        self.prepare_user_data(os.environ["HEXMAP_USER_DATA"])
        self.engine = Engine(path=self.map_path).start()
        if not self.right_panel:
            self.engine.call(lambda e: e.settings.set("right_collapsed", True))
        self.engine.call(self.prepare)
        self.door = Door(self.engine).start()
        self.page = None
        self.open_screen()

    def prepare_user_data(self, folder):
        """Put settings or files in place before the engine starts (subclasses)."""

    def prepare(self, engine):
        """Change the map (on the engine's thread) before the screen opens (subclasses)."""

    def open_screen(self):
        if self.page is not None:
            self.page.close()
        self.page = self.browser.new_page(self.door.url, self.size)
        self.page.map_relative = True
        self.page.wait("hexplore.ready && hexplore.ready()")
        self.page.settle()
        return self.page

    def tearDown(self):
        errors = list(self.page.errors) if self.page else []
        if self.page is not None:
            self.page.close()
        self.door.stop()
        self.engine.stop()
        if self._env is None:
            os.environ.pop("HEXMAP_USER_DATA", None)
        else:
            os.environ["HEXMAP_USER_DATA"] = self._env
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.assertEqual(errors, [], "errors in the screen's console")

    def on_engine(self, fn):
        return self.engine.call(fn)

    def js(self, module, expr):
        """Evaluate `expr` with the screen's module (hexmath.js, colors.js...) as `m`."""
        return self.page.eval(f"import('./{module}').then(m => ({expr}))")

    def hex_pixels(self, hexes=None, shot=None):
        """{hex: color shown at its centre} for the hexes on screen (or `hexes`)."""
        p = self.page
        # Hexes under a floating panel (the hover window, 12.14) are left out.
        centers = p.eval("""(() => { const m = hexplore.map; const out = [];
            const mb = m.el.getBoundingClientRect();
            const floats = [...document.querySelectorAll('.hx-float.hx-shown')].map(f => {
              const r = f.getBoundingClientRect();
              return [r.left - mb.left - 3, r.top - mb.top - 3, r.right - mb.left + 3, r.bottom - mb.top + 3]; });
            for (const [q, r] of m.hexes) { const [x, y] = m.centerOf(q, r);
              if (floats.some(b => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3])) continue;
              if (x > 2 && y > 2 && x < m.cssW - 3 && y < m.cssH - 3) out.push([q, r, x, y]); }
            return out; })()""")
        shot = png_pixels(shot or p.screenshot())
        out = {}
        want = set(map(tuple, hexes)) if hexes is not None else None
        for q, r, x, y in centers:
            if want is None or (q, r) in want:
                out[(q, r)] = pixel(shot, int(round(x)), int(round(y)))
        return out

    def looks(self):
        """{hex: look} as the screen holds them."""
        got = self.page.eval("Object.fromEntries(hexplore.map.looks)")
        return {tuple(int(v) for v in k.split(",")): look for k, look in got.items()}
