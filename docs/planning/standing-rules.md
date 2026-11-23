# Standing rules for every developer brief

Rules the user set that apply to every stage from now on. Every brief links to this doc, and its "What to hand back" list repeats the launcher and the single file (section 4). Where a brief and this doc differ, the brief wins for that stage only.

## 1. The start-up launcher: `Click here to start.exe`

Asked for by the user on 2026-11-12, for every developer brief from Stage 8 on.

**What it is**
- A Windows program named exactly `Click here to start.exe`, at the top of the app folder next to `main.py`. Double-clicking it starts the app, with no console window.
- **Every zip includes it:** each checkpoint zip and the final zip hold a freshly built launcher that matches that zip's code.
- `py main.py` keeps working as before. On macOS and Linux the app still starts with `python3 main.py`.

**How it works.** The user's own checklist app already has a launcher that works this way (`Checklist.exe`, written in C and built with Zig), so follow the same design:
1. **Find a Python without a console window (pythonw)**, best first: `pythonw.exe` on PATH; the py launcher's `pyw.exe` (with `-3`); the Python install manager (`%LOCALAPPDATA%\Python\bin\pythonw.exe`); then Pythons registered under `Software\Python\PythonCore` (their `WindowedExecutablePath`).
2. **Start `main.py`** with it, from the exe's own folder, using `CREATE_NO_WINDOW`. Pass along anything given to the exe, so if `main.py` accepts a map file, a `.hexmap` dropped on the exe opens it.
3. **Watch the first 30 seconds.** If the app quits with an error, show Python's message in a message box. Python's output goes to `%TEMP%\Hex Map.log`, replaced on every launch. Skip a Python older than 3.9, or one without tkinter, and try the next.
4. **If no Python is found,** say so in a message box: install Python 3.9 or newer from python.org, or run `py main.py` in a terminal.

**Building it on Linux with Zig**

```
pip install ziglang
python -m ziglang cc -target x86_64-windows-gnu -Os -s -Wl,--subsystem,windows \
    launcher.c launcher.rc -o "Click here to start.exe" -luser32 -ladvapi32
```

- `--subsystem,windows` is what keeps the console away; Zig ignores `-mwindows`. Add `-municode` if the code uses `wWinMain`.
- The director ran this build on 2026-11-12: it gives a 64-bit Windows program with the GUI subsystem, about 60 KB.
- **Resources:** the app's icon (convert `assets/icon.png` to `.ico`), a manifest (`asInvoker`), and version information that names the stage.

**Where it lives**
- The source goes in a `launcher/` folder in the app: `launcher.c`, `launcher.rc`, the manifest, the `.ico`, and a short `build.md` with the command above. It is part of the app, not dead code.
- The project bundle carries the source as text. The `.ico` and the exe are binary: either bundle them as base64 (as Stage 3 did with `assets/icon.png`) or rebuild them from source, and say which in `how-to-unpack.md`.

**Checking it**
- After every build, check that the file is a 64-bit Windows program with the GUI subsystem (read its PE header, or use `pefile`).
- If Wine is available, run it against a stand-in pythonw, as the checklist launcher's tests do. If it isn't, write "the launcher is untested on Windows" under known issues.

**The README**
- The first step of getting started: double-click `Click here to start.exe`.
- Add a note: the program isn't signed, so Windows may say it "protected your PC". Choose **More info**, then **Run anyway**.

**Later stages** keep the launcher, rebuild it for every zip, and change it only when they need to.

## 2. Where a stage's starting code comes from

Learned in Stage 7: project reads return the packed code parts (Stages 4 to 6) as chat text, which can't be saved as files without retyping them. The Stage 7 developer instead copied the code from the user's unzipped Stage 6 folder (`C:\Users\jpaul\Downloads\hexmap-stage6`), through the device bridge, with read-only access to that one folder.

So, in this order:
1. If the previous stage's zip is attached, use it.
2. Otherwise ask the user for read access to that one unzipped folder on their computer (for example `Downloads\hexmap-stage7`), and copy it into your workspace. Don't change anything there.
3. Only as a last resort, rebuild from the project bundle.

Check the tests against the previous hand-off's counts before changing anything.

## 3. Rules every brief repeats

- **Steps:** small steps, each ending in a working, tested app, with a patch and a line in the progress note after each. Checkpoints where the user tests. README, hand-off and decisions only at the end. No questions; log choices as `S<stage>-n`.
- **Simple on start-up:** a new map looks as plain as it can, and new options start off unless the brief says otherwise.
- **Floating panels:** every panel, bar and section in the main window can behave like the hover window (dragged by its header, kept inside the main window, remembered between sessions, stashable). Build any new one the same way. Ordinary dialogs stay ordinary windows.
- **Keyboard:** default shortcuts sit under the left hand (Q W S Z X C E R T, 1 to 5, G D V B); right-side keys only when the left side runs out.
- **Platform:** Windows 11 with `py main.py` (and now the launcher), and it must also work on macOS and Linux. Python 3.9 or newer, tkinter, Pillow optional at startup. Dark theme. Only generic shapes, never imitating existing artwork. No autosave, backups or recent files. Fog of war is parked.
- **Engineering** (from the Stage 1 brief, which no longer exists): the model stays plain Python with no tkinter, so it can be tested on its own, and hex math lives in one module. Only the main thread touches tkinter. Tests use `unittest`; GUI tests run under Xvfb on Linux. Map files keep unknown keys, so files from newer versions survive. Comment logic that isn't obvious, and leave no dead code.
- **Speed:** panning, zooming and hovering stay smooth at 2,500 hexes and usable at 10,000. Pan steps and per-hex stroke updates stay under about 16 ms at 2,500 hexes and 33 ms at 10,000. Never redraw the whole canvas on hover. Report timings against the previous stage with the `dev-tools/perf*.py` script.

## 4. Handing back: one file

Asked for by the user on 2026-11-22: "for each handoff, only give me 1 document and include everything else in the project folder. reference the folder in that handoff. i dont want to attatch multiple files ever."

- **At the end of a stage, give the user exactly one file in the chat: `hexmap-stageN.zip`.** It holds the whole app, with the launcher, `README.md`, `HANDOFF_STAGEN.md` and `DECISIONS_TO_REVIEW.md` inside. Don't send the hand-off, the decisions log, the README or anything else as separate files.
- **Everything else goes in the project:** `claude/stage-N-handoff.md`, `claude/decisions-to-review.md`, `claude/stage-N-progress.md` and the bundle in `claude/hexmap-stageN/`. The hand-off names these paths, and the final reply in the chat says where they are in a line or two.
- **Then tidy the project:** once the bundle is saved and checked, delete that stage's step patches (`claude/hexmap-stageN/step-*.patch` and their parts). They only matter for resuming a stage half-way, and the project has a 2 MB limit.
- **Never ask the user to attach more than one file.** Prefer what needs no attaching at all: the project, and their own folders through the device bridge.
- **The same goes for directors:** a director chat's hand-off is one doc, `claude/director-handoff.md`, which points at everything else in the project.

