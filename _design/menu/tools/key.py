"""Cut the blank menu card out of its blue background. Usage: key.py <in.png> <out-stem>"""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, stem = sys.argv[1:3]
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255.0
h, w, _ = im.shape

# key colour: median of the four corner patches
c = 24
patches = np.concatenate([im[:c, :c].reshape(-1, 3), im[:c, -c:].reshape(-1, 3), im[-c:, :c].reshape(-1, 3), im[-c:, -c:].reshape(-1, 3)])
key = np.median(patches, axis=0)
print("key colour", np.round(key * 255).astype(int))

# blue-screen matte: how much bluer than anything on the card a pixel is
spill = im[..., 2] - np.maximum(im[..., 0], im[..., 1])
spill_key = key[2] - max(key[0], key[1])
alpha = 1.0 - np.clip((spill - 0.04) / (spill_key * 0.86 - 0.04), 0, 1)

# un-mix the background out of the half-transparent pixels, then clamp the blue that is left
a3 = np.clip(alpha, 0.02, 1)[..., None]
rgb = np.clip((im - (1 - a3) * key) / a3, 0, 1)
rgb[..., 2] = np.minimum(rgb[..., 2], np.maximum(rgb[..., 0], rgb[..., 1]) * 1.02)

# the clear plastic rim: un-mixing leaves it dark and murky, so make it what it is,
# a faint pale film with a bright edge where the plastic catches the flash
rim = (alpha > 0.02) & (alpha < 0.97)
src_lum = im.mean(axis=2)
hl = np.clip((src_lum - 0.42) / 0.25, 0, 1)
pale = np.array([0.95, 0.95, 0.92], dtype=np.float32)
rgb[rim] = rgb[rim] * 0.25 + pale * 0.75
alpha = np.where(rim, np.clip(alpha * 0.5 + hl * 0.4, 0, 1), alpha)

a_img = Image.fromarray(np.uint8(alpha * 255), "L").filter(ImageFilter.GaussianBlur(0.6))
alpha = np.asarray(a_img).astype(np.float32) / 255.0

ys, xs = np.where(alpha > 0.5)
x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
pad = 6
x0, y0, x1, y1 = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, w), min(y1 + pad, h)
print("image", (w, h), "card box", (x0, y0, x1, y1), "size", (x1 - x0, y1 - y0))

out = np.dstack([rgb, alpha])[y0:y1, x0:x1]
res = Image.fromarray(np.uint8(out * 255), "RGBA")
res.save(stem + ".png")
res.save(stem + ".webp", quality=90, method=6)

# how straight is it: where the opaque card starts on each row and column, at a few stations
op = out[..., 3] > 0.9
H, W = op.shape
left = [int(np.argmax(op[int(H * f)])) for f in (0.15, 0.35, 0.5, 0.65, 0.85)]
right = [int(W - np.argmax(op[int(H * f)][::-1])) for f in (0.15, 0.35, 0.5, 0.65, 0.85)]
top = [int(np.argmax(op[:, int(W * f)])) for f in (0.2, 0.5, 0.8)]
bot = [int(H - np.argmax(op[:, int(W * f)][::-1])) for f in (0.2, 0.5, 0.8)]
print("opaque edge  left", left, "right", right, "top", top, "bottom", bot)

# where the printed red line sits, measured in from each side along the middle
red = (out[..., 0] > out[..., 1] * 1.6) & (out[..., 0] > 0.35) & (out[..., 3] > 0.9)
row, col = red[H // 2], red[:, W // 2]
rx, ry = np.where(row)[0], np.where(col)[0]
if len(rx) and len(ry):
    print("red line  x", rx.min(), rx[rx < W // 2].max() if (rx < W // 2).any() else None, rx[rx > W // 2].min() if (rx > W // 2).any() else None, rx.max(),
          " y", ry.min(), ry[ry < H // 2].max() if (ry < H // 2).any() else None, ry[ry > H // 2].min() if (ry > H // 2).any() else None, ry.max())
