"""The picked image layer's frame and handles on the map (8.16).

Picking an image in Layers shows them, like the icon editor's (S2-10): drag inside the
picture to move it, a corner to resize it (the opposite corner stays put; Shift keeps
its proportions), the round knob to turn it (Shift snaps to 15 degrees). Each drag is
one undo step. While dragging, a move slides the drawn picture along; a resize or a
turn shows a quick preview of it (ImageTiles.preview) until the drop draws it properly.

A locked image shows its frame without handles, and the tools work over it as usual.
Handles show in Paint only, where image layers are edited (S6-4).
"""

import math

from ..images import drag_place
from ..model import EDIT_LEVELS
from ..modes import PAINT
from .icon_images import icon_image, scale_of
from . import theme

GRAB = 9        # how near a handle a press takes it (design pixels)
HANDLE = 5      # a corner handle's half side
KNOB_OUT = 26   # how far past the top edge the knob sits
SHIFT = 0x1
LABELS = {"move": "Move image", "resize": "Resize image", "rotate": "Rotate image"}
CURSORS = {"move": "fleur", "rotate": "exchange", "resize": "sizing"}


class ImageHandles:
    def __init__(self, view):
        self.view = view          # the MapView
        self.app = view.app
        self.drag = None          # the drag in progress (see press)

    # ------------------------------------------------------------ where
    def layer(self):
        """The image whose frame shows: the one picked in Layers, in Paint, when it is
        drawn on this Scale (with its eye open or not)."""
        app = self.app
        iid = app.layers_panel.image
        if iid is None or app.mode != PAINT:
            return None
        im = app.doc.image_layer(iid)
        if im is None or not app.doc.image_on_scale(im):
            return None
        return im

    def _f(self):
        return self.app.image_tiles.px_per_hex()

    def to_canvas(self, x, y):
        ox, oy = self.view.view.origin
        f = self._f()
        return x * f + ox, y * f + oy

    def to_hex(self, x, y):
        """A canvas point in base hexes, where images are placed."""
        ox, oy = self.view.view.origin
        f = self._f()
        return (x - ox) / f, (y - oy) / f

    def _knob(self, pts):
        """The knob: past the middle of the top edge, away from the centre."""
        tx, ty = (pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2
        cx = sum(p[0] for p in pts) / 4
        cy = sum(p[1] for p in pts) / 4
        d = math.hypot(tx - cx, ty - cy) or 1.0
        out = self.app.px(KNOB_OUT)
        return (tx, ty), (tx + (tx - cx) / d * out, ty + (ty - cy) / d * out)

    # ------------------------------------------------------------ drawing
    def draw(self, place=None):
        """Draw the frame and handles of the picked image (at `place` while dragging)."""
        c = self.view.canvas
        c.delete("imghandle")
        im = self.layer()
        if im is None:
            return
        if place is not None:
            im = im.copy()
            im.set_place(*place)
        pts = [self.to_canvas(x, y) for x, y in im.corners()]
        tags = ("world", "imghandle")
        color = theme.MUTED if im.locked else theme.ACCENT
        c.create_polygon([v for p in pts for v in p], fill="", outline=color, width=2,
                         tags=tags)   # solid (9.19): dashes come out rough on Windows
        if im.locked:
            c.create_text(pts[0][0], pts[0][1] - self.app.px(4), anchor="sw", text="Locked",
                          fill=theme.MUTED, font=self.app.fonts.small, tags=tags)
        else:
            hs = self.app.px(HANDLE)
            for x, y in pts:
                c.create_rectangle(x - hs, y - hs, x + hs, y + hs, fill=theme.ACCENT,
                                   outline="#ffffff", tags=tags)
            (tx, ty), (kx, ky) = self._knob(pts)
            c.create_line(tx, ty, kx, ky, fill=theme.ACCENT, width=1.5, tags=tags)
            c.create_image(kx, ky, tags=tags, image=icon_image(   # icon knob (9.17)
                "knob", scale_of(self.app.px), master=c))
        c.tag_raise("imghandle")
        c.tag_raise("hud")

    # ------------------------------------------------------------ pressing
    def hit(self, x, y):
        """What a press at canvas (x, y) takes: ("rotate", None), ("resize", corner),
        ("move", None), or None (not the picked, unlocked image)."""
        im = self.layer()
        if im is None or im.locked:
            return None
        pts = [self.to_canvas(px, py) for px, py in im.corners()]
        grab = self.app.px(GRAB)
        _top, (kx, ky) = self._knob(pts)
        if math.hypot(x - kx, y - ky) <= grab:
            return ("rotate", None)
        for i, (px, py) in enumerate(pts):
            if math.hypot(x - px, y - py) <= grab:
                return ("resize", i)
        hx, hy = self.to_hex(x, y)
        a = math.radians(im.rotation)
        dx, dy = hx - im.x, hy - im.y
        du = dx * math.cos(a) + dy * math.sin(a)
        dv = -dx * math.sin(a) + dy * math.cos(a)
        if abs(du) <= im.width / 2 and abs(dv) <= im.height / 2:
            return ("move", None)
        return None

    def cursor_at(self, x, y):
        hit = self.hit(x, y)
        return CURSORS[hit[0]] if hit else None

    def press(self, e):
        """A press on the map: start dragging the picked image if it hit it. True if
        the press is the image's."""
        hit = self.hit(e.x, e.y)
        if hit is None:
            return False
        if not self.app.doc.allows(EDIT_LEVELS):
            self.app.explain_blocked(EDIT_LEVELS)
            return True
        im = self.layer()
        self.drag = {"kind": hit[0], "corner": hit[1], "id": im.id, "start": im.place,
                     "p0": self.to_hex(e.x, e.y), "place": im.place, "slid": (0.0, 0.0)}
        self.view._set_cursor(CURSORS[hit[0]])
        return True

    def motion(self, e):
        d = self.drag
        if d is None:
            return
        place = drag_place(d["kind"], d["start"], d["corner"], d["p0"],
                           self.to_hex(e.x, e.y), bool(e.state & SHIFT))
        d["place"] = place
        tiles = self.app.image_tiles
        if d["kind"] == "move":   # slide what is drawn; it is drawn again at the drop
            f = self._f()
            dx, dy = (place[0] - d["start"][0]) * f, (place[1] - d["start"][1]) * f
            tiles.slide(d["id"], dx - d["slid"][0], dy - d["slid"][1])
            d["slid"] = (dx, dy)
        else:
            im = self.app.doc.image_layer(d["id"]).copy()
            im.set_place(*place)
            tiles.preview(im)
        self.draw(place)
        self.app.layers_panel.show_place(place)

    def release(self, e):
        d, self.drag = self.drag, None
        if d is None:
            return
        self.view.restore_cursor()
        self.app.image_tiles.end_preview()
        if not self.app.doc.set_image_place(d["id"], d["place"], label=LABELS[d["kind"]]):
            self.app.renderer.redraw_images()   # back where it was
            self.draw()

    def cancel(self):
        """Esc or a mode change while dragging: the image stays where it was."""
        d, self.drag = self.drag, None
        if d is None:
            return False
        self.view.restore_cursor()
        self.app.image_tiles.end_preview()
        self.app.renderer.redraw_images()
        self.draw()
        self.app.layers_panel.show_place(None)
        return True
