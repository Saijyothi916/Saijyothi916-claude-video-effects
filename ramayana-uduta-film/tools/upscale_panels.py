"""Upscale the storyboard panels x4 with Real-ESRGAN (free weights, CPU) so they hold up at 1080p.

usage: python upscale_panels.py <RealESRGAN_x4.pth> <in_dir> <out_dir>
Writes new files; the source panels are not modified. Tiled to keep memory low.
"""
import glob
import os
import sys

import numpy as np
import torch
from PIL import Image
from spandrel import ModelLoader

weights, src, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
torch.set_num_threads(4)
model = ModelLoader().load_from_file(weights).eval()
TILE, PAD = 160, 12


def up(img):
    a = torch.from_numpy(np.asarray(img, dtype=np.float32) / 255).permute(2, 0, 1)[None]
    _, _, h, w = a.shape
    res = torch.zeros(1, 3, h * 4, w * 4)
    for y in range(0, h, TILE):
        for x in range(0, w, TILE):
            y0, x0 = max(0, y - PAD), max(0, x - PAD)
            y1, x1 = min(h, y + TILE + PAD), min(w, x + TILE + PAD)
            with torch.no_grad():
                t = model(a[:, :, y0:y1, x0:x1]).clamp(0, 1)
            ty, tx = (y - y0) * 4, (x - x0) * 4
            hh, ww = min(TILE, h - y) * 4, min(TILE, w - x) * 4
            res[:, :, y * 4:y * 4 + hh, x * 4:x * 4 + ww] = t[:, :, ty:ty + hh, tx:tx + ww]
    return Image.fromarray((res[0].permute(1, 2, 0).numpy() * 255).round().astype(np.uint8))


for p in sorted(glob.glob(os.path.join(src, "*.png"))):
    dst = os.path.join(out, os.path.basename(p))
    if os.path.exists(dst):
        continue
    up(Image.open(p).convert("RGB")).save(dst)
    print(os.path.basename(p), flush=True)
