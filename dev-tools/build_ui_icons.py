"""Render the system icons (9.17): every SVG in assets/ui-icons/svg becomes PNGs at
100, 125, 150, 175, 200 and 250% in assets/ui-icons/png, named <id>@<percent>.png
(and <id>--state2@<percent>.png for an icon's pointer-over, chosen or locked state).
The app reads only the PNGs (legacy_ui/icon_images.py), so it needs no SVG library.

To redesign an icon, replace its SVG with one of the same size and run this script:

    py -m pip install resvg_py          (once; Windows, no other setup)
    py dev-tools\\build_ui_icons.py

It uses the first renderer it finds: resvg_py, cairosvg, rsvg-convert or PyMuPDF.
It reports any SVG whose size isn't its id's size (assets/ui-icons/icons.json, the
sizes in claude/system-icons.md and Stage 9's new ids), any SVG without a size there,
and any id there without an SVG. The app icon (app-icon.svg, 9.18) is rendered at 16,
24, 32, 48, 64, 128 and 256 px as app-icon-<size>.png instead.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "assets", "ui-icons")
SVG_DIR = os.path.join(ICONS, "svg")
PNG_DIR = os.path.join(ICONS, "png")
SCALES = (100, 125, 150, 175, 200, 250)
APP_ICON = "app-icon"
APP_SIZES = (16, 24, 32, 48, 64, 128, 256)


def _renderer():
    """A function (svg path, width, height) -> PNG bytes, and its name."""
    try:
        import resvg_py

        def render(path, w, h):
            return bytes(resvg_py.svg_to_bytes(svg_path=path, width=w, height=h))
        return render, "resvg_py"
    except ImportError:
        pass
    try:
        import cairosvg

        def render(path, w, h):
            return cairosvg.svg2png(url=path, output_width=w, output_height=h)
        return render, "cairosvg"
    except (ImportError, OSError):
        pass
    exe = shutil.which("rsvg-convert")
    if exe:
        def render(path, w, h):
            return subprocess.run([exe, "-w", str(w), "-h", str(h), path], check=True,
                                  capture_output=True).stdout
        return render, "rsvg-convert"
    try:
        import pymupdf

        def render(path, w, h):
            doc = pymupdf.open(path)
            page = doc[0]
            m = pymupdf.Matrix(w / page.rect.width, h / page.rect.height)
            return page.get_pixmap(matrix=m, alpha=True).tobytes("png")
        return render, "PyMuPDF"
    except ImportError:
        pass
    return None, None


def svg_size(path):
    """(width, height) from the SVG's width and height (or its viewBox)."""
    with open(path, "r", encoding="utf-8") as f:
        head = f.read(2000)
    tag = re.search(r"<svg\b[^>]*>", head, re.S)
    if not tag:
        return None
    attrs = dict(re.findall(r'([\w:-]+)\s*=\s*"([^"]*)"', tag.group(0)))

    def num(v):
        m = re.match(r"\s*([\d.]+)\s*(px)?\s*$", v or "")
        return float(m.group(1)) if m else None
    w, h = num(attrs.get("width")), num(attrs.get("height"))
    if (w is None or h is None) and attrs.get("viewBox"):
        parts = attrs["viewBox"].replace(",", " ").split()
        if len(parts) == 4:
            w, h = float(parts[2]), float(parts[3])
    return (w, h) if w and h else None


def scaled(n, percent):
    return max(1, int(n * percent / 100.0 + 0.5))


def main():
    render, name = _renderer()
    if render is None:
        print("No SVG renderer found. Install one:  py -m pip install resvg_py")
        return 2
    with open(os.path.join(ICONS, "icons.json"), "r", encoding="utf-8") as f:
        sizes = json.load(f)
    os.makedirs(PNG_DIR, exist_ok=True)
    problems, made, seen = [], 0, set()
    for fn in sorted(os.listdir(SVG_DIR)):
        if not fn.endswith(".svg"):
            continue
        base = fn[:-4]
        icon_id = base.split("--")[0]
        seen.add(icon_id)
        path = os.path.join(SVG_DIR, fn)
        got = svg_size(path)
        if got is None:
            problems.append(f"{fn}: no width and height")
            continue
        if icon_id == APP_ICON:
            for px in APP_SIZES:
                _write(os.path.join(PNG_DIR, f"{APP_ICON}-{px}.png"), render(path, px, px))
                made += 1
            continue
        want = sizes.get(icon_id)
        if want is None:
            problems.append(f"{fn}: {icon_id} has no size in icons.json")
        elif (round(got[0]), round(got[1])) != tuple(want):
            problems.append(f"{fn}: {got[0]:g} x {got[1]:g}, but {icon_id} is "
                            f"{want[0]} x {want[1]}")
        for p in SCALES:
            _write(os.path.join(PNG_DIR, f"{base}@{p}.png"),
                   render(path, scaled(got[0], p), scaled(got[1], p)))
            made += 1
    for icon_id in sorted(set(sizes) - seen):
        problems.append(f"{icon_id}: in icons.json but no {icon_id}.svg")
    print(f"{made} PNGs made with {name} in {os.path.relpath(PNG_DIR, ROOT)}")
    for p in problems:
        print("  " + p)
    return 1 if problems else 0


def _write(path, data):
    """Write through a temporary file, so a failed run leaves the old PNG."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


if __name__ == "__main__":
    sys.exit(main())
