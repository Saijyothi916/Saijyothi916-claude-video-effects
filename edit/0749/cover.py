#!/usr/bin/env python3
"""Reel cover / thumbnail for 0749 (1080x1920). Text stays inside the centre 1080x1440 so it survives the
profile-grid crop. Uses the same grade as the reel and the real dress colour."""
import os, subprocess, sys
os.environ.setdefault('REEL_DRESS', 'original')
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reel as R

T = float(sys.argv[1]) if len(sys.argv) > 1 else 40.8
OUT = os.path.join(R.HERE, 'cover.jpg')

raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(T), '-i', R.SRC, '-frames:v', '1', '-vf', 'crop=1080:1920:0:1,format=rgb24',
                      '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(R.H, R.W, 3)
fd = cv2.FaceDetectorYN.create(os.path.join(R.ROOT, 'models', 'yunet.onnx'), '', (540, 960), 0.6, 0.3, 20)
_, f = fd.detect(cv2.cvtColor(cv2.resize(fr, (540, 960)), cv2.COLOR_RGB2BGR))
r = max(f, key=lambda r: r[2] * r[3]); face = (2 * (r[0] + r[2] / 2), 2 * (r[1] + r[3] / 2), 2 * r[2])
img = R.treat(fr, face)

# gentle zoom so the face sits in the upper half of the grid-safe area
z = 1.10; fx, fy = face[0], face[1]
M = np.float32([[z, 0, min(0, max(R.W - z * R.W, 540 - z * fx))], [0, z, min(0, max(R.H - z * R.H, 640 - z * fy))]])
img = cv2.warpAffine(img, M, (R.W, R.H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
im = Image.fromarray(img).convert('RGBA')

# readable lower half: soft dark gradient, no outlines
g = np.zeros((R.H, R.W), np.float32); y0 = 980
g[y0:] = np.linspace(0, 1, R.H - y0)[:, None] ** 0.8
shade = Image.fromarray((g * 215).astype(np.uint8)); dark = Image.new('RGBA', im.size, (10, 18, 14, 255)); dark.putalpha(shade)
im = Image.alpha_composite(im, dark)

L = R.label
# headline
l1 = L('STOP wasting', 112, R.WHITE)
l2 = R.hstack([L('money on', 112, R.WHITE)], 0)
meta = L('META ADS', 150, R.INK); bar = R.rrect(meta.width + 70, meta.height + 40, 26, R.YEL + (255,)); bar.alpha_composite(meta, (35, 22))
bar = bar.rotate(-2.5, Image.BICUBIC, expand=True)
money = R.emoji('💸', 150)
sub = R.card(R.hstack([R.emoji('🎯', 62), L('Show it to the RIGHT people', 56, R.INK)], 14), (34, 18), 34, R.MINT + (255,))

y = 1060
for part in (l1, l2):
    im.alpha_composite(part, ((R.W - part.width) // 2, y)); y += part.height + 18
y += 10
im.alpha_composite(bar, ((R.W - bar.width) // 2 - 40, y))
im.alpha_composite(money, ((R.W + bar.width) // 2 - 10, y - 30))
y += bar.height + 26
im.alpha_composite(sub, ((R.W - sub.width) // 2, y - 20))
# small badge above the head line, at the side, away from the face
badge = R.card(R.hstack([L('3', 64, R.INK), L('QUESTIONS', 46, R.INK)], 10), (28, 12), 30, R.WHITE + (245,))
im.alpha_composite(badge, (40, 330))
handle = L('@jyo.analytics', 44, (235, 240, 236))
im.alpha_composite(handle, ((R.W - handle.width) // 2, 1610))

im.convert('RGB').save(OUT, quality=94)
grid = im.convert('RGB').crop((0, 240, 1080, 1680)); grid.save(os.path.join(R.B, 'cover_grid_preview.jpg'), quality=90)
print(OUT)
