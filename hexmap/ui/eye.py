"""The eye on each Level's row in the Layers section (7.16): open when the Level is
shown, closed when it is hidden. Drawn pixel by pixel into a PhotoImage, so it needs
neither Pillow nor an image file.
"""

import tkinter as tk

SAMPLES = 3   # samples per pixel each way; a pixel is drawn when half of them hit


def _hits(x, y, a, b, t, closed):
    """Whether the point (x, y), from the middle of the image, is on the eye. The lids
    are two parabolas meeting at the corners (half width a, half height b); `t` is
    the line's half thickness."""
    if abs(x) > a + t:
        return False
    k = max(0.0, 1.0 - (x / a) ** 2)
    if closed:
        # A closed lid, curving down, with three short lashes below it.
        lid = 0.3 * b * k
        if abs(y - lid) <= t:
            return True
        for lx in (-0.55 * a, 0.0, 0.55 * a):
            top = 0.3 * b * max(0.0, 1.0 - (lx / a) ** 2)
            if abs(x - lx) <= t * 0.9 and top <= y <= top + 0.75 * b:
                return True
        return False
    if abs(y + b * k) <= t or abs(y - b * k) <= t:
        return True
    return x * x + y * y <= (0.5 * b) ** 2   # the pupil


def eye_image(master, width, height, color, closed=False):
    """A PhotoImage of an eye in `color` on a see-through background."""
    img = tk.PhotoImage(master=master, width=width, height=height)
    t = max(0.6, height / 14.0)
    a, b = width / 2.0 - t - 0.5, height / 2.0 - t - 0.5
    rows, clear = [], []
    for y in range(height):
        row = []
        for x in range(width):
            n = 0
            for sy in range(SAMPLES):
                for sx in range(SAMPLES):
                    if _hits(x + (sx + 0.5) / SAMPLES - width / 2.0,
                             y + (sy + 0.5) / SAMPLES - height / 2.0, a, b, t, closed):
                        n += 1
            row.append(color)
            if 2 * n < SAMPLES * SAMPLES:
                clear.append((x, y))
        rows.append("{" + " ".join(row) + "}")
    img.put(" ".join(rows), to=(0, 0))
    for x, y in clear:
        img.transparency_set(x, y, True)
    return img
