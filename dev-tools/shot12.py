"""shot12.py OUT.png [--map FILE] [--size WxH] [--js FILE] [--py FILE] [--theme ID]:
shot.py's twin for the new screen (12.03): start the engine (on a fresh user_data, with
the map if given), open the screen in headless Chrome at the size (1366x768 unless
given), run the Python script (code with `engine`, `doc` and `page`, run on the
engine's thread when it touches `doc`: wrap such code in `engine.call(lambda e: ...)`)
and the JavaScript file in the page, wait for the screen to settle, and save a
screenshot."""

import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

from chrome import CHROME, Browser  # noqa: E402


def option(args, name, default=None):
    if name in args:
        i = args.index(name)
        value = args[i + 1]
        del args[i:i + 2]
        return value
    return default


def main():
    args = sys.argv[1:]
    map_path = option(args, "--map")
    size = tuple(int(v) for v in option(args, "--size", "1366x768").split("x"))
    js = option(args, "--js")
    py = option(args, "--py")
    theme = option(args, "--theme")
    out = args[0]
    if CHROME is None:
        sys.exit("shot12 needs Google Chrome")
    tmp = tempfile.mkdtemp(prefix="shot12-")
    os.environ.setdefault("HEXMAP_USER_DATA", os.path.join(tmp, "user_data"))
    if theme:
        from hexmap.settings import Settings
        s = Settings()
        s.set("theme", theme)
        s.save()
    from hexmap.door import Engine
    from hexmap.server import Door
    engine = Engine(path=map_path).start()
    door = Door(engine).start()
    browser = Browser(size=size)
    try:
        page = browser.new_page(door.url, size)
        page.wait("hexplore.ready && hexplore.ready()", timeout=120)
        page.settle(60)
        if py:
            with open(py, encoding="utf-8") as f:
                exec(f.read(), {"engine": engine, "doc": engine.doc, "page": page})
            page.settle(60)
        if js:
            with open(js, encoding="utf-8") as f:
                page.eval(f.read(), timeout=120)
            page.settle(60)
        page.screenshot(out)
        print("saved", out, size)
        if page.errors:
            print("console errors:", page.errors, file=sys.stderr)
    finally:
        browser.close()
        door.stop()
        engine.stop()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
