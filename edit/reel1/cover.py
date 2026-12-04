#!/usr/bin/env python3
"""Reel cover 1080x1920: frame 22.33 s, shifted down for title room, background depth, 3D gold title.
Key content stays inside the 3:4 grid crop (y 240-1680)."""
import os, sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.argv = ['x']; sys.path.insert(0, HERE)
import reel
from reel import plain, mixed, extrude, tilt, ACC, W, H

src = cv2.cvtColor(cv2.imread(os.path.join(HERE, 'cover', 'f_22.33.png')), cv2.COLOR_BGR2RGB)
# person mask + face
import fx
trk = fx.Tracker(540, 960); small = cv2.resize(src, (540, 960))
m, face = trk(small, 0)
m = cv2.resize(m, (W, H)).astype(np.float32) / 255
fxc, fyc, fw = face[0] * 2, face[1] * 2, face[2] * 2
SHIFT = 300
img = src.astype(np.float32) / 255
# background depth
mf = cv2.GaussianBlur(np.clip(m * 1.25, 0, 1), (0, 0), 6)[..., None]
img = img * mf + cv2.GaussianBlur(img, (0, 0), 7) * (1 - mf)
# shift down, fill the top with a soft blurred reflection of the wall
top = cv2.GaussianBlur(np.flipud(img[:SHIFT * 2]), (0, 0), 22)[-SHIFT:] if False else cv2.GaussianBlur(np.flipud(img[:SHIFT]), (0, 0), 25)
canvas = np.vstack([top, img[:H - SHIFT]])
seam = np.linspace(0, 1, 120, dtype=np.float32)[:, None, None]
canvas[SHIFT - 60:SHIFT + 60] = canvas[SHIFT - 60:SHIFT + 60]  # placeholder (blend below)
blend = cv2.GaussianBlur(canvas, (0, 0), 18)
w = np.zeros((H, 1, 1), np.float32); w[SHIFT - 70:SHIFT + 70, 0, 0] = np.sin(np.linspace(0, np.pi, 140)) * 0.9
canvas = canvas * (1 - w) + blend * w
fyc += SHIFT
# top darkening for title contrast + gentle vignette
yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
canvas *= 1 - 0.55 * np.clip((0.42 - yy) / 0.42, 0, 1) ** 1.3
xx = np.linspace(-1, 1, W, dtype=np.float32)[None, :, None]
canvas *= 1 - 0.28 * np.clip(xx ** 2 + ((yy - 0.5) * 2) ** 2 - 0.5, 0, 1)
out = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

# ---- title ----
face_top = fyc - fw * 0.95          # hair line region
l1 = mixed(['New', 'Customers', 'కావాలా'], 76, [(255, 255, 255, 255)] * 3)
q = plain('?', 76, (255, 255, 255, 255))
line1 = Image.new('RGBA', (l1.width + q.width - 6, max(l1.height, q.height)), (0, 0, 0, 0))
line1.alpha_composite(l1, (0, 0)); line1.alpha_composite(q, (l1.width - 6, int(76 * 0.2) - int(76 * 0.12)))
big = plain('META ADS', 250, ACC + (255,), path=os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf'))
big3 = Image.fromarray((tilt(np.asarray(extrude(big, 20, (150, 92, 10))).astype(np.float32) / 255, -8, 6) * 255).astype(np.uint8))
sc = min(1.0, 1000 / big3.width); big3 = big3.resize((int(big3.width * sc), int(big3.height * sc)), Image.LANCZOS)
y1 = 250
out.alpha_composite(line1, ((W - line1.width) // 2, y1))
by = y1 + line1.height - 30
out.alpha_composite(big3, ((W - big3.width) // 2, by))
title_bottom = by + big3.height
# small chip under the subject's hand area, kept inside the 3:4 crop
chip_txt = mixed(['5', 'km', '·', '22–40', '·', 'Interests'], 46, [(255, 255, 255, 255)] * 6)
chip = Image.new('RGBA', (chip_txt.width + 60, chip_txt.height + 10), (0, 0, 0, 0))
ImageDraw.Draw(chip).rounded_rectangle([0, 0, chip.width - 1, chip.height - 1], chip.height // 2, fill=(14, 14, 18, 190), outline=ACC + (255,), width=3)
chip.alpha_composite(chip_txt, (30, 5))
out = out.convert('RGB')
out.save(os.path.join(HERE, 'cover.jpg'), quality=94)
print('face top', int(face_top), 'title bottom', title_bottom, 'face', int(fxc), int(fyc), int(fw))
