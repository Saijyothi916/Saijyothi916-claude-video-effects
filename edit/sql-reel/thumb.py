#!/usr/bin/env python3
"""Thumbnail / cover for the SQL reel: face + headline + MySQL Workbench window.
usage: python thumb.py [source_second_in_part2]  -> thumbnail.png + thumbnail.jpg
"""
import os, sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
import build as B
from build import W, H, F, UI, MONO, MONOB, ANTON, CYAN, AMBER, WHITE, comp, glass_panel, pill, txt, put, shadowed, tokens, COL

T = float(sys.argv[1]) if len(sys.argv) > 1 else 28.3
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(T), '-i', B.PARTS[2], '-frames:v', '1', '-vf', B.GRADE.replace('fps=30,', ''),
                      '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()

trk = B.fx.Tracker(540, 960)
m, f = trk(cv2.resize(fr, (540, 960), interpolation=cv2.INTER_AREA), 0)
face = np.array([f[0] * 2, f[1] * 2, f[2] * 2])
c = B.fx.Ctx(); c.W, c.H, c.t = W, H, 0
c.img = fr.astype(np.float32) / 255
c.m = cv2.resize(m, (W, H)).astype(np.float32) / 255
c.fx, c.fy, c.fw = face
fx_, fy_, fw_ = face
x0, y0 = int(max(0, fx_ - fw_ * 1.2)), int(max(0, fy_ - fw_ * 1.2))
x1, y1 = int(min(W, fx_ + fw_ * 1.2)), int(min(H, fy_ + fw_ * 1.6))
lips = B.Lips()
pts = None
for _ in range(3): pts = lips.points(fr[y0:y1, x0:x1])   # a few passes to settle the landmark smoothing
if pts is not None: B.lip_tint(c.img, (pts[0] + [x0, y0], pts[1] + [x0, y0]))
B.enhance(c, face)
chin = fy_ + fw_ * 0.85
print('face', face.round(), 'chin ~', round(chin))

# --- soft darkening of the lower part so the panel and title pop
yy = np.arange(H, dtype=np.float32)[:, None, None]
g = np.clip((yy - (chin - 40)) / 260, 0, 1) * 0.45
c.img = c.img * (1 - g)

# --- top pill (above the head)
put(c, pill('SQL INTERVIEW QUESTION', (255, 255, 255), 34, (12, 14, 20), 26, 12, 800), W / 2, 262, 1.0, 'mm')

# --- headline: WHERE vs HAVING
def headline():
    f1 = F(ANTON, 168); fv = F(ANTON, 104)
    parts = [('WHERE', f1, CYAN), (' vs ', fv, WHITE), ('HAVING', f1, AMBER)]
    widths = [fn.getlength(s) for s, fn, _ in parts]
    im = Image.new('RGBA', (int(sum(widths)) + 60, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 30
    for (s, fn, col), w in zip(parts, widths):
        d.text((x, 200), s, font=fn, fill=col + (255,), anchor='ls'); x += w
    return im
hl = headline()
if hl.width > W - 50: hl = hl.resize((W - 50, int(hl.height * (W - 50) / hl.width)), Image.LANCZOS)
hy = int(chin + 10)
comp(c, shadowed(hl, blur=22, dy=8, alpha=200), W / 2 - hl.width / 2 - 52, hy - 52 - 8, 1.0)

# --- compact MySQL Workbench window
WW = 1000
lines = ['SELECT Department, SUM(Salary)', 'FROM Employees', 'WHERE Salary > 50000', 'GROUP BY Department', 'HAVING SUM(Salary) > 500000;']
rows = [('Engineering', '1,260,000'), ('Sales', '845,000'), ('Finance', '610,000')]
LH, RH = 46, 44
top_tb, top_tool = 48, 50
ed_h = 16 + LH * len(lines) + 10
res_h = 44 + RH * len(rows)
WH = top_tb + top_tool + ed_h + 40 + res_h + 46
win = Image.new('RGBA', (WW, WH), (0, 0, 0, 0)); d = ImageDraw.Draw(win)
d.rounded_rectangle([0, 0, WW - 1, WH - 1], 22, fill=(246, 247, 249, 255), outline=(170, 176, 186, 255), width=2)
d.rounded_rectangle([0, 0, WW - 1, top_tb], 22, fill=(43, 48, 58, 255)); d.rectangle([0, 24, WW - 1, top_tb], fill=(43, 48, 58, 255))
for i, cc in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse([20 + i * 30, 15, 38 + i * 30, 33], fill=cc)
d.text((WW / 2, 24), 'MySQL Workbench  —  SQL File 1', font=UI(24, 600), fill=(220, 224, 232), anchor='mm')
ty = top_tb + 1
d.rectangle([0, ty, WW - 1, ty + top_tool], fill=(236, 238, 242)); d.line([0, ty + top_tool, WW, ty + top_tool], fill=(205, 208, 214), width=2)
x = 22
for k in range(7):
    if k in (2, 3):
        bolt = [(x + 20, ty + 7), (x + 8, ty + 29), (x + 18, ty + 29), (x + 12, ty + 45), (x + 30, ty + 21), (x + 20, ty + 21), (x + 26, ty + 7)]
        d.polygon(bolt, fill=(244, 184, 0), outline=(170, 120, 0))
    else:
        d.rounded_rectangle([x + 4, ty + 10, x + 30, ty + 40], 5, outline=(120, 126, 136), width=3)
    x += 48
d.rounded_rectangle([WW - 210, ty + 9, WW - 22, ty + 41], 8, fill=(46, 170, 80))
d.text((WW - 116, ty + 25), '▶  Execute', font=UI(22, 700), fill=(255, 255, 255), anchor='mm')
ey = ty + top_tool + 1
d.rectangle([0, ey, 58, ey + ed_h], fill=(232, 234, 238))
mono_w = F(MONO, 30).getlength('M')
for i, line in enumerate(lines):
    y = ey + 16 + LH * i + LH // 2
    if i in (2, 4):
        col = (255, 236, 140) if i == 2 else (255, 214, 150)
        d.rectangle([60, y - LH // 2 + 3, WW - 14, y + LH // 2 - 3], fill=col)
        d.rectangle([58, y - LH // 2 + 3, 65, y + LH // 2 - 3], fill=(244, 160, 0))
    d.text((44, y), str(i + 1), font=F(MONO, 24), fill=(150, 154, 162), anchor='rm')
    xx = 80
    for s, kind in tokens(line):
        for ch in s:
            d.text((xx, y), ch, font=F(MONOB, 30) if kind == 'kw' else F(MONO, 30), fill=COL[kind], anchor='lm'); xx += mono_w
ry = ey + ed_h
d.rectangle([0, ry, WW - 1, ry + 40], fill=(228, 230, 235)); d.line([0, ry, WW, ry], fill=(190, 194, 200), width=2)
d.text((22, ry + 20), 'Result Grid', font=UI(22, 700), fill=(40, 44, 52), anchor='lm')
d.text((WW - 22, ry + 20), '3 row(s) returned  ✓', font=UI(21, 600), fill=(46, 150, 72), anchor='rm')
gy = ry + 41
d.rectangle([0, gy, WW - 1, gy + 44], fill=(236, 238, 242)); d.line([0, gy + 44, WW, gy + 44], fill=(200, 204, 210), width=2)
d.text((36, gy + 22), 'Department', font=UI(24, 700), fill=(40, 44, 52), anchor='lm')
d.text((520, gy + 22), 'SUM(Salary)', font=UI(24, 700), fill=(40, 44, 52), anchor='lm')
for k, (dep, sal) in enumerate(rows):
    y = gy + 45 + RH * k
    d.rectangle([0, y, WW - 1, y + RH - 1], fill=(255, 255, 255) if k % 2 == 0 else (247, 248, 250))
    d.text((36, y + RH // 2), dep, font=F(MONO, 27), fill=(30, 32, 38), anchor='lm')
    d.text((520, y + RH // 2), sal, font=F(MONOB, 27), fill=(30, 32, 38), anchor='lm')
d.line([500, gy, 500, gy + 44 + RH * len(rows)], fill=(210, 212, 218), width=2)
# mask the rounded bottom corners
mask = Image.new('L', (WW, WH), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, WW - 1, WH - 1], 22, fill=255)
win.putalpha(Image.fromarray(np.minimum(np.asarray(win.split()[3]), np.asarray(mask))))
ImageDraw.Draw(win).rounded_rectangle([0, 0, WW - 1, WH - 1], 22, outline=(170, 176, 186, 255), width=2)

wy = hy + 200
lay = shadowed(win, blur=28, dy=16, alpha=170); pad = 28 * 2 + 16
comp(c, lay, (W - WW) / 2 - pad, wy - pad, 1.0)
print('window', wy, '->', wy + WH)

out = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
img = Image.fromarray(out)
img.save(os.path.join(B.HERE, 'thumbnail.png'))
img.save(os.path.join(B.HERE, 'thumbnail.jpg'), quality=95)
print('saved thumbnail.png / thumbnail.jpg')
