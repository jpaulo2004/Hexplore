# Building `Click here to start.exe` and `Click here to start (new screen).exe`

The launcher is a small Windows program in C (`launcher.c`), with its resources in
`launcher.rc`: the app's icon (`hexmap.ico`, the app icon at seven sizes, see below), the manifest
(`launcher.manifest`: runs as the user, no administrator prompt) and version
information naming the stage. It is built on Linux (or anywhere) with Zig:

```
pip install ziglang
cd launcher
python -m ziglang cc -target x86_64-windows-gnu -Os -s -municode \
    -Wl,--subsystem,windows launcher.c launcher.rc -o "../Click here to start.exe" \
    -luser32 -ladvapi32
```

During the rebuild (Stages 12 to 15) the same source also builds the launcher of the new
screen, with `NEW_SCREEN` defined: it starts `main.py --new-screen` (passing along a
dropped map) and logs to `%TEMP%\Hexplore (new screen).log`. Zig doesn't pass `-D` to the
resource compiler, so its resources come from `launcher-new-screen.rc`, which defines
`NEW_SCREEN` and includes `launcher.rc`:

```
python -m ziglang cc -target x86_64-windows-gnu -Os -s -municode -DNEW_SCREEN \
    -Wl,--subsystem,windows launcher.c launcher-new-screen.rc \
    -o "../Click here to start (new screen).exe" -luser32 -ladvapi32
```

- `--subsystem,windows` keeps the console away (Zig ignores `-mwindows`);
  `-municode` because the code uses `wWinMain`.
- Check the result is a 64-bit Windows program with the GUI subsystem:

```
python -c "import pefile; pe = pefile.PE('Click here to start.exe'); \
print(hex(pe.FILE_HEADER.Machine), pe.OPTIONAL_HEADER.Subsystem)"
```

  It should print `0x8664 2` (x64, GUI), for both programs.
- To remake the icon after `assets/ui-icons/svg/app-icon.svg` changes (run
  `dev-tools/build_ui_icons.py` first, which renders it at 16 to 256 pixels):

```
python -c "from PIL import Image; p = 'assets/ui-icons/png/app-icon-%d.png'; \
s = (16, 24, 32, 48, 64, 128, 256); im = [Image.open(p % n) for n in s]; \
im[-1].save('launcher/hexmap.ico', sizes=[(n, n) for n in s], append_images=im[:-1])"
```

## Testing it under Wine

`wine-test/run.sh` builds a stand-in pythonw (`wine-test/standin.c`) and checks, under
Wine and Xvfb: pythonw found on PATH, with a dropped map passed along and the app's
folder as the working folder; a Python found in the registry; the message box when the
app stops with an error; and the one when no usable Python is found (screenshots in
`/tmp/hexmap-wine-test/`). Then the new screen's launcher: `--new-screen` before the
dropped map, its log, and its message box. Wine needs its runtime folder
(`/run/user/<uid>`), which the script makes.

## What it does

See the comment at the top of `launcher.c`: it finds a pythonw (PATH, `pyw -3`, the
Python install manager, the registry), skips any older than 3.9 or without tkinter,
starts `main.py` from its own folder with whatever it was given, sends Python's output
to `%TEMP%\Hexplore.log` (the new screen's: `%TEMP%\Hexplore (new screen).log`), and
shows Python's message if the app stops in its first 30 seconds.
