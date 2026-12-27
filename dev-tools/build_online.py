"""Build `dist/hexplore-online.zip` deterministically from `online/hexplore_online/`."""

import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_DIR = os.path.join(ROOT, "online", "hexplore_online")
OUT_PATH = os.path.join(ROOT, "dist", "hexplore-online.zip")
FIXED_DATE = (2026, 1, 1, 0, 0, 0)


def _iter_source_files(source_dir):
    files = []
    for dirpath, dirnames, filenames in os.walk(source_dir):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not d.startswith("."))
        for name in sorted(filenames):
            if name.endswith((".pyc", ".pyo")) or name.startswith("."):
                continue
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, source_dir).replace(os.sep, "/")
            files.append((rel, full))
    files.sort(key=lambda item: item[0])
    return files


def build(source_dir=SOURCE_DIR, out_path=OUT_PATH):
    """Create a byte-deterministic zip at `out_path` and return `(out_path, sha256, size)`."""
    if not os.path.isdir(source_dir):
        raise FileNotFoundError(f"Missing source folder: {source_dir}")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".tmp"
    with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_STORED) as zf:
        for rel, full in _iter_source_files(source_dir):
            info = zipfile.ZipInfo(rel, date_time=FIXED_DATE)
            # Packed without compression: compressed bytes differ from one zlib to the next.
            info.compress_type = zipfile.ZIP_STORED
            info.create_system = 3   # Unix so file permissions stay identical everywhere
            info.external_attr = 0o644 << 16
            with open(full, "rb") as f:
                # The same bytes from a Windows checkout too (every file here is text).
                zf.writestr(info, f.read().replace(b"\r\n", b"\n"))
    os.replace(tmp, out_path)
    with open(out_path, "rb") as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()
    return out_path, sha, len(data)


def main():
    out_path, sha, size = build()
    print(f"{sha}  {size}  {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
