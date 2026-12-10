"""The picked image layer's frame and handles on the map (8.16).

Picking an image in Layers shows them, like the icon editor's (S2-10): drag inside the
picture to move it, a corner to resize it (the opposite corner stays put; Shift keeps
its proportions), the round knob to turn it (Shift snaps to 15 degrees). Each drag is
one undo step. While dragging, a move slides the drawn picture along; a resize or a
turn shows a quick preview of it (ImageTiles.preview) until the drop draws it properly.

A locked image shows its frame without handles, and the tools work over it as usual.
Handles show in Paint only, where image layers are edited (S6-4).

Crop mode (11.11), started by Layers' Crop button or a double-click on the picture:
the whole picture shows, the part cut away dimmed (ImageTiles.crop_preview), with short
black bars with a light rim on the crop frame's corners (L-shaped) and sides. Dragging
a bar moves that side or corner, dragging inside the frame slides it over the picture
(always inside it). Enter, Crop again or a click outside the picture keeps the crop (one
undo step); Esc puts back the crop it started with.
"""

import math

from ..images import MIN_LEFT, drag_place
from ..model import EDIT_LEVELS
from ..modes import PAINT
from .icon_images import icon_image, scale_of
from . import theme

GRAB = 9        # how near a handle a press takes it (design pixels)
HANDLE = 5      # a corner handle's half side
KNOB_OUT = 26   # how far past the top edge the knob sits
SHIFT = 0x1
LABELS = {"move": "Move image", "resize": "Resize image", "rotate": "Rotate image"}
CURSORS = {"move": "fleur", "rotate": "exchange", "resize": "sizing",
           "corner": "sizing", "side": "sizing", "slide": "fleur"}
BAR = 12        # crop mode: a bar's length (a corner's, each arm), design pixels
BAR_WIDTH = 4   # and its width; the light rim is 2 wider
BAR_COLOR = "#000000"


def _segment_distance(p, a, b):
    """How far point p is from the segment a-b."""
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length = dx * dx + dy * dy
    t = 0.0 if not length else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy)
                                            / length))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def crop_drag(kind, index, start, p0, p):
    """The crop a crop-mode drag gives: `kind` "corner" (index: top left, top right,
    bottom right, bottom left), "side" (top, right, bottom, left) or "slide"; `start`
    the crop when the drag began; p0 and p the pointer then and now as (u, v) in the
    whole picture, 0 to 1 across and down. The frame stays inside the picture and
    leaves at least images.MIN_LEFT of it each way."""
    left, top, right, bottom = start
    u, v = p
    if kind == "slide":
        du, dv = u - p0[0], v - p0[1]
        new_left = max(0.0, min(left + right, left + du))
        new_top = max(0.0, min(top + bottom, top + dv))
        return (new_left, new_top, left + right - new_left, top + bottom - new_top)
    sides = {"corner": (("left", "top"), ("right", "top"), ("right", "bottom"),
                        ("left", "bottom")),
             "side": (("top",), ("right",), ("bottom",), ("left",))}[kind][index]
    for side in sides:
        if side == "left":
            left = max(0.0, min(1.0 - right - MIN_LEFT, u))
        elif side == "right":
            right = max(0.0, min(1.0 - left - MIN_LEFT, 1.0 - u))
        elif side == "top":
            top = max(0.0, min(1.0 - bottom - MIN_LEFT, v))
        else:
            bottom = max(0.0, min(1.0 - top - MIN_LEFT, 1.0 - v))
    return (left, top, right, bottom)


class ImageHandles:
    def __init__(self, view):
        self.view = view          # the MapView
        self.app = view.app
        self.drag = None          # the drag in progress (see press)
        # Crop mode (11.11): {"id", "start": the crop it began with, "crop": as dragged}.
        self.crop = None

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
        if self.crop is not None:
            if im is None or im.id != self.crop["id"] or im.locked:
                self.finish_crop(keep=False)   # it went, or was locked, meanwhile
                return
            self._draw_crop(im)
            return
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

    def _crop_points(self, im):
        """The crop frame's corners on the canvas, as being dragged."""
        shown = im.copy()
        shown.set_crop(self.crop["crop"])
        return [self.to_canvas(x, y) for x, y in shown.corners()]

    def _draw_crop(self, im):
        c = self.view.canvas
        tags = ("world", "imghandle")
        whole = [self.to_canvas(x, y) for x, y in im.full_corners()]
        c.create_polygon([v for p in whole for v in p], fill="", outline=theme.MUTED,
                         width=1, tags=tags)
        pts = self._crop_points(im)
        c.create_polygon([v for p in pts for v in p], fill="", outline=theme.FG, width=1,
                         tags=tags)
        arm, width = self.app.px(BAR), self.app.px(BAR_WIDTH)
        lines = []
        for i, p in enumerate(pts):   # the corners: an L along both sides
            a, b = pts[i - 1], pts[(i + 1) % 4]
            lines.append([self._toward(p, a, arm), p, self._toward(p, b, arm)])
        for i, p in enumerate(pts):   # the sides: a bar at the middle of each
            q = pts[(i + 1) % 4]
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            lines.append([self._toward(mid, p, arm / 2), self._toward(mid, q, arm / 2)])
        for color, w in ((theme.FG, width + 2), (BAR_COLOR, width)):   # rim, then bar
            for line in lines:
                c.create_line([v for p in line for v in p], fill=color, width=w,
                              capstyle="projecting", joinstyle="miter", tags=tags)
        c.tag_raise("imghandle")
        c.tag_raise("hud")

    @staticmethod
    def _toward(p, q, length):
        """The point `length` from p toward q (p itself if they meet)."""
        d = math.hypot(q[0] - p[0], q[1] - p[1])
        if not d:
            return p
        k = min(1.0, length / d)
        return (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)

    # ------------------------------------------------------------ crop mode (11.11)
    def start_crop(self):
        """Crop mode for the picked image; False if it can't be cropped (none picked,
        locked, or the mode doesn't allow it)."""
        im = self.layer()
        if im is None or im.locked or self.crop is not None:
            return False
        if not self.app.doc.allows(EDIT_LEVELS):
            self.app.explain_blocked(EDIT_LEVELS)
            return False
        self.crop = {"id": im.id, "start": im.crop, "crop": im.crop}
        tiles = self.app.image_tiles
        tiles.start_crop(im.id)
        tiles.crop_preview(im, im.crop)
        self.draw()
        self.app.layers_panel.show_place()
        return True

    def finish_crop(self, keep=True):
        """Leave crop mode, keeping the crop (one undo step) or putting back the one it
        began with (Esc). True if it was on."""
        cr, self.crop = self.crop, None
        if cr is None:
            return False
        self.drag = None
        self.view.restore_cursor()
        self.app.image_tiles.end_crop()
        if not (keep and cr["crop"] != cr["start"]
                and self.app.doc.set_image_crop(cr["id"], cr["crop"])):
            self.draw()
        self.app.layers_panel.show_place()
        return True

    def to_picture(self, x, y, im):
        """A canvas point as (u, v) in the whole picture: 0 to 1 across and down."""
        fx, fy, fw, fh, rot = im.full_place()
        hx, hy = self.to_hex(x, y)
        a = math.radians(rot)
        dx, dy = hx - fx, hy - fy
        du = dx * math.cos(a) + dy * math.sin(a)
        dv = -dx * math.sin(a) + dy * math.cos(a)
        return du / fw + 0.5, dv / fh + 0.5

    def crop_hit(self, x, y):
        """In crop mode, what a press at canvas (x, y) takes: ("corner", i),
        ("side", i), ("slide", None) inside the frame, ("picture", None) on the part
        cut away, or ("out", None) outside the picture."""
        im = self.app.doc.image_layer(self.crop["id"])
        pts = self._crop_points(im)
        grab = self.app.px(GRAB)
        for i, p in enumerate(pts):
            if math.hypot(x - p[0], y - p[1]) <= grab:
                return ("corner", i)
        for i, p in enumerate(pts):
            if _segment_distance((x, y), p, pts[(i + 1) % 4]) <= grab / 2:
                return ("side", i)
        u, v = self.to_picture(x, y, im)
        left, top, right, bottom = self.crop["crop"]
        if left <= u <= 1 - right and top <= v <= 1 - bottom:
            return ("slide", None)
        if 0 <= u <= 1 and 0 <= v <= 1:
            return ("picture", None)
        return ("out", None)

    def double(self, e):
        """A double-click on the map. On the picked image's picture it starts crop mode
        (and never opens the hex's window); a locked image's does nothing. True if it
        was the image's."""
        if self.crop is not None:
            return self.press(e)
        im = self.layer()
        if im is None:
            return False
        a = math.radians(im.rotation)
        hx, hy = self.to_hex(e.x, e.y)
        dx, dy = hx - im.x, hy - im.y
        du = dx * math.cos(a) + dy * math.sin(a)
        dv = -dx * math.sin(a) + dy * math.cos(a)
        if abs(du) > im.width / 2 or abs(dv) > im.height / 2:
            return False
        if im.locked:
            self.app.flash_status("This image is locked: untick Lock in Layers to crop it.")
        else:
            self.start_crop()
        return True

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
        if self.crop is not None:
            return CURSORS.get(self.crop_hit(x, y)[0], "arrow")
        hit = self.hit(x, y)
        return CURSORS[hit[0]] if hit else None

    def press(self, e):
        """A press on the map: start dragging the picked image if it hit it. True if
        the press is the image's (in crop mode every press is: outside the picture it
        keeps the crop and leaves crop mode)."""
        if self.crop is not None:
            kind, index = self.crop_hit(e.x, e.y)
            if kind == "out":
                self.finish_crop(keep=True)
            elif kind != "picture":
                im = self.app.doc.image_layer(self.crop["id"])
                self.drag = {"kind": kind, "corner": index, "id": im.id,
                             "start": self.crop["crop"],
                             "p0": self.to_picture(e.x, e.y, im)}
                self.view._set_cursor(CURSORS[kind])
            return True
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
        if self.crop is not None:
            im = self.app.doc.image_layer(d["id"])
            self.crop["crop"] = crop_drag(d["kind"], d["corner"], d["start"], d["p0"],
                                          self.to_picture(e.x, e.y, im))
            self.app.image_tiles.crop_preview(im, self.crop["crop"])
            self.draw()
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
        if self.crop is not None:   # crop mode goes on: the crop is kept when it ends
            return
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
        if self.crop is not None:   # a crop drag: the frame goes back to where it began
            self.crop["crop"] = d["start"]
            im = self.app.doc.image_layer(d["id"])
            self.app.image_tiles.crop_preview(im, d["start"])
            self.draw()
            return True
        self.app.image_tiles.end_preview()
        self.app.renderer.redraw_images()
        self.draw()
        self.app.layers_panel.show_place(None)
        return True
