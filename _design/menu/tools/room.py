"""The dining room, twice, with one thing different. Usage: room.py <photos> <assets>

The room is one photograph: room0.jpg, as gen.py first made it. Everything else is an edit of a
close-up of it, asked for with gen6.py and kept in <photos>:

  room-slice.jpg   the slice on the plate, as a lasagna pizza
  room-gone.jpg    the chair at the front table taken away, to see what is behind it
  room-chair.jpg   that chair put back, pulled out for a guest

An edit comes back with everything redrawn a little: tables drift, chairs change size. So no edit
is used as it is. From each one only the pixels that were meant to change are taken, with a soft
edge, and laid on the photo before it. What comes out, in <photos>:

  room.jpg    room0 with the new slice
  room2.jpg   room, and the chair has been pulled out

Between the two nothing else differs, to the pixel. The page keeps it that way. Packed one by
one, they would not: two thirds of the pixels that are the same come out different, and the grain
of the whole room would flicker when the photos swap. So in <assets> room.webp is the whole first
photo, and room2.webp is clear except for what changed, to be laid over it.

icon.png, the icon in the browser tab and on a phone's home screen, is the plate cut out of the
first photo, so it is written here too.

Needs numpy, opencv (cv2) and cwebp.
"""
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np

EDGE = (525, 659, 1065, 665)      # the far edge of the front table: a line from x, y to x, y
CLOSE = (406, 512, 1174, 1024)    # the close-up around the plate, sent at twice the size
WIDE = (214, 200, 1366, 968)      # the close-up around the chair, sent at one and a third
PLATE = (590, 600, 990, 900)      # where the slice may change the photo
ICON = (627, 624, 332)            # the square around the plate that is the site's icon: x, y, size
CHAIR = (560, 380, 1060, 672)     # where the chair stands, pushed in
AISLE = (330, 340, 1120, 672)     # where it may stand, pulled out


def place(photo, edit, crop):
    """The photo with an edit of one part of it shrunk back into that part."""
    x0, y0, x1, y1 = crop
    out = photo.copy()
    out[y0:y1, x0:x1] = cv2.resize(edit, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return out


def zone(shape, box, side=None):
    """A box, or the part of it behind or in front of the far edge of the front table."""
    h, w = shape[:2]
    z = np.zeros((h, w), np.uint8)
    z[box[1]:box[3], box[0]:box[2]] = 1
    if side:
        x0, y0, x1, y1 = EDGE
        edge = y0 + (np.arange(w, dtype=np.float32) - x0) * (y1 - y0) / (x1 - x0)
        behind = (np.arange(h, dtype=np.float32)[:, None] < edge[None, :]).astype(np.uint8)
        z &= behind if side == "behind" else 1 - behind
    return z


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def changed(a, b, allowed, thresh=26, grow=9, feather=5):
    """How much of b to lay over a, 0 to 1: the places inside `allowed` where they really differ."""
    # Blurred first, so that grain does not count as a difference.
    d = np.abs(cv2.GaussianBlur(a, (0, 0), 2.5) - cv2.GaussianBlur(b, (0, 0), 2.5)).max(axis=2)
    m = cv2.morphologyEx((d > thresh).astype(np.uint8) & allowed, cv2.MORPH_CLOSE, disc(12))
    n, label, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for j in range(1, n):       # the one thing that changed, not the specks around it
        if stats[j, cv2.CC_STAT_AREA] >= 400:
            keep[label == j] = 1
    holes = keep.copy()
    cv2.floodFill(holes, np.zeros((holes.shape[0] + 2, holes.shape[1] + 2), np.uint8), (0, 0), 2)
    keep[holes == 0] = 1
    alpha = cv2.GaussianBlur(cv2.dilate(keep, disc(grow)).astype(np.float32), (0, 0), feather)
    alpha[alpha < 0.02] = 0
    return alpha * allowed


def over(a, b, alpha):
    return a * (1 - alpha[..., None]) + b * alpha[..., None]


def build(photos):
    """Every photo that can be made from the edits that are there, by name."""
    def read(name):
        img = cv2.imread(os.path.join(photos, name))
        return None if img is None else img.astype(np.float32)

    out = {"room0": read("room0.jpg")}
    first = out["room0"]

    # The slice. On the table it comes with its shadow on the plate. Its crust also rises a few
    # pixels above the far edge of the table, where the chair is or is not: there only the crust
    # is taken, told apart by its colour (far more green than blue; nothing behind the table is).
    edit = read("room-slice.jpg")
    if edit is None:
        return out
    sliced = place(first, edit, CLOSE)
    behind = zone(first.shape, PLATE, "behind")
    crust = np.clip((sliced[..., 1] - sliced[..., 0] - 22) / 18, 0, 1) * (sliced[..., 2] > 120)
    a_slice = np.where(behind == 1, cv2.GaussianBlur(crust, (0, 0), 0.6),
                       changed(first, sliced, zone(first.shape, PLATE)))
    out["room"] = over(first, sliced, a_slice)

    # The chair, in two steps, because an edit that moves it also moves the table behind it to
    # make room. Taken away first: that shows what is behind it. Only behind the table edge.
    edit = read("room-gone.jpg")
    if edit is None:
        return out
    gone = place(first, edit, WIDE)
    empty = over(first, gone, changed(first, gone, zone(first.shape, CHAIR, "behind"), thresh=14, grow=13))
    out["empty"] = over(empty, sliced, a_slice)

    # Then put back, pulled out, into a room that has no reason to move.
    edit = read("room-chair.jpg")
    if edit is None:
        return out
    chair = place(empty, edit, WIDE)
    pulled = over(empty, chair, changed(empty, chair, zone(first.shape, AISLE, "behind"), grow=6, feather=3))
    out["room2"] = over(pulled, sliced, a_slice)
    return out


def bytes_of(img):
    return np.clip(img + 0.5, 0, 255).astype(np.uint8)


def differs(a, b):
    return (a != b).any(axis=2)


def box_of(mask):
    ys, xs = np.nonzero(mask)
    return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def layer(before, after):
    """`after` with everything that is the same as `before` made clear."""
    d = differs(before, after).astype(np.uint8)
    soft = cv2.GaussianBlur(cv2.dilate(d, disc(8)).astype(np.float32), (0, 0), 3)
    alpha = np.where(cv2.dilate(d, disc(2)) == 1, 1.0, soft)
    alpha[alpha < 0.02] = 0
    return np.dstack([after, bytes_of(alpha * 255)])


def webp(img, path):
    with tempfile.TemporaryDirectory() as tmp:
        png = os.path.join(tmp, "in.png")
        cv2.imwrite(png, img)
        subprocess.run(["cwebp", "-quiet", "-q", "80", "-m", "6", "-sharp_yuv", "-alpha_q", "100", png, "-o", path], check=True)
    return os.path.getsize(path)


if __name__ == "__main__":
    photos, assets = sys.argv[1:3]
    made = build(photos)
    names = [n for n in ("room", "room2") if n in made]
    frames = [bytes_of(made[n]) for n in names]
    for n, f in zip(names, frames):
        cv2.imwrite(os.path.join(photos, n + ".jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(names[0] + ".webp", webp(frames[0], os.path.join(assets, names[0] + ".webp")), "bytes, the whole photo")
    x, y, size = ICON
    cv2.imwrite(os.path.join(assets, "icon.png"), cv2.resize(frames[0][y:y + size, x:x + size], (192, 192), interpolation=cv2.INTER_AREA))
    for n, before, after in zip(names[1:], frames, frames[1:]):
        d = differs(before, after)
        size = webp(layer(before, after), os.path.join(assets, n + ".webp"))
        print(n + ".webp", size, "bytes, only", box_of(d), "=", int(d.sum()), "of", d.size, "pixels")
