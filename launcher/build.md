# Building `Click here to start.exe`

The launcher is a small Windows program in C (`launcher.c`), with its resources in
`launcher.rc`: the app's icon (`hexmap.ico`, made from `assets/icon.png`), the manifest
(`launcher.manifest`: runs as the user, no administrator prompt) and version
information naming the stage. It is built on Linux (or anywhere) with Zig:

```
pip install ziglang
cd launcher
python -m ziglang cc -target x86_64-windows-gnu -Os -s -municode \
    -Wl,--subsystem,windows launcher.c launcher.rc -o "../Click here to start.exe" \
    -luser32 -ladvapi32
```

- `--subsystem,windows` keeps the console away (Zig ignores `-mwindows`);
  `-municode` because the code uses `wWinMain`.
- Check the result is a 64-bit Windows program with the GUI subsystem:

```
python -c "import pefile; pe = pefile.PE('Click here to start.exe'); \
print(hex(pe.FILE_HEADER.Machine), pe.OPTIONAL_HEADER.Subsystem)"
```

  It should print `0x8664 2` (x64, GUI).
- To remake the icon after `assets/icon.png` changes:

```
python -c "from PIL import Image; Image.open('assets/icon.png').convert('RGBA').save(\
'launcher/hexmap.ico', sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64)])"
```

## Testing it under Wine

`wine-test/run.sh` builds a stand-in pythonw (`wine-test/standin.c`) and checks, under
Wine and Xvfb: pythonw found on PATH, with a dropped map passed along and the app's
folder as the working folder; a Python found in the registry; the message box when the
app stops with an error; and the one when no usable Python is found (screenshots in
`/tmp/hexmap-wine-test/`). Wine needs its runtime folder (`/run/user/<uid>`), which the
script makes.

## What it does

See the comment at the top of `launcher.c`: it finds a pythonw (PATH, `pyw -3`, the
Python install manager, the registry), skips any older than 3.9 or without tkinter,
starts `main.py` from its own folder with whatever it was given, sends Python's output
to `%TEMP%\Hex Map.log`, and shows Python's message if the app stops in its first 30
seconds.
