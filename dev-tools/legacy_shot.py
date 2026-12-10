"""shot.py APP_DIR OUT.png SCRIPT: start the app, run SCRIPT (python code with `app`,
`root`, `doc`, `pump`) and save a screenshot of the window."""
import os, sys, tempfile, time
app_dir, out, script = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, app_dir)
os.environ.setdefault("HEXMAP_USER_DATA", tempfile.mkdtemp())
import tkinter as tk
from PIL import ImageGrab
from hexmap.legacy_ui.app import HexMapApp
root = tk.Tk(); root.geometry(os.environ.get("SHOT_GEOMETRY", "1366x768+0+0"))
app = HexMapApp(root); doc = app.doc
def pump(t=0.5):
    end = time.time() + t
    while time.time() < end:
        root.update(); time.sleep(0.01)
pump(1)
exec(open(script).read())
pump(1)
x, y = root.winfo_rootx(), root.winfo_rooty()
img = ImageGrab.grab(bbox=(x, y, x + root.winfo_width(), y + root.winfo_height()), xdisplay=os.environ["DISPLAY"])
img.save(out); print("saved", out, img.size)
root.destroy()
