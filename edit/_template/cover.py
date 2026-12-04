#!/usr/bin/env python3
"""Reel cover 1080x1920: frame 22.33 s, shifted down for title room, background depth, 3D gold title.
Key content stays inside the 3:4 grid crop (y 240-1680)."""
import os, sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
COVER_T = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0   # usage: cover.py <seconds in cut.mp4>
TOP_LINE = ['New', 'Customers', 'కావాలా']   # small white question line (a Latin '?' is appended)
BIG = 'META ADS'                             # big 3D gold title, 1-2 words
sys.argv = ['x']; sys.path.insert(0, HERE)
import reel
from reel import plain, mixed, extrude, tilt, ACC, W, H

os.makedirs(os.path.join(HERE, 'cover'), exist_ok=True); fp = os.path.join(HERE, 'cover', f'f_{COVER_T}.png')
import subprocess; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(COVER_T), '-i', os.path.join(HERE, 'cut.mp4'), '-frames:v', '1', fp], check=True)
src = cv2.cvtColor(cv2.imread(fp), cv2.COLOR_BGR2RGB)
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
l1 = mixed(TOP_LINE, 76, [(255, 255, 255, 255)] * len(TOP_LINE))
q = plain('?', 76, (255, 255, 255, 255))
line1 = Image.new('RGBA', (l1.width + q.width - 6, max(l1.height, q.height)), (0, 0, 0, 0))
line1.alpha_composite(l1, (0, 0)); line1.alpha_composite(q, (l1.width - 6, int(76 * 0.2) - int(76 * 0.12)))
big = plain(BIG, 250, ACC + (255,), path=os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf'))
big3 = Image.fromarray((tilt(np.asarray(extrude(big, 20, (150, 92, 10))).astype(np.float32) / 255, -8, 6) * 255).astype(np.uint8))
sc = min(1.0, 1000 / big3.width); big3 = big3.resize((int(big3.width * sc), int(big3.height * sc)), Image.LANCZOS)
y1 = 250
out.alpha_composite(line1, ((W - line1.width) // 2, y1))
by = y1 + line1.height - 30
out.alpha_composite(big3, ((W - big3.width) // 2, by))
title_bottom = by + big3.height
out = out.convert('RGB')
out.save(os.path.join(HERE, 'cover.jpg'), quality=94)
print('face top', int(face_top), 'title bottom', title_bottom, 'face', int(fxc), int(fyc), int(fw))
