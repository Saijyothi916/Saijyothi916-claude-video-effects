#!/usr/bin/env python3
"""Reel cover (1080x1920) in the same paper-cutout style. Key content stays in the centre 1080x1440 so the
profile-grid crop keeps it.  usage: python thumb.py input.mp4 seconds out.jpg"""
import sys, subprocess
import numpy as np, cv2
from PIL import Image, ImageFilter, ImageDraw
import reel
from reel import W, H, paper, paper_text, text_line, emoji, fx, YEL, PINK, MINT, SKY, PAPER, INK

src, at, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(at), '-i', src, '-frames:v', '1', '-vf',
                      f'scale={W}:-2:flags=lanczos,crop={W}:{H},hqdn3d=1.2:1.2:4:4,unsharp=5:5:0.6:5:5:0,format=rgb24', '-f', 'rawvideo', '-'],
                     capture_output=True, check=True).stdout
rgb = np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()

trk = fx.Tracker(W, H); m, face = trk(rgb, 0); m = m.astype(np.float32) / 255
img = reel.enhance(rgb.astype(np.float32) / 255, m)

# background: the same room, pushed back (blurred, darker, slightly zoomed)
bg = cv2.resize(img, None, fx=1.15, fy=1.15)[int(H * .075):int(H * .075) + H, int(W * .075):int(W * .075) + W]
bg = cv2.GaussianBlur(bg, (0, 0), 14) * 0.55
bg[..., 1] *= 1.05
canvas = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)).convert('RGBA')

# paper confetti behind the cut-out
import random
r = random.Random(5)
for j in range(26):
    col = (YEL, PINK, MINT, SKY, PAPER)[j % 5]
    piece = reel.paper_sheet(r.randint(26, 46), r.randint(16, 28), col, j, 2).rotate(r.uniform(0, 180), expand=True)
    canvas.alpha_composite(piece, (r.randint(20, W - 60), r.randint(200, H - 300)))

# the speaker as a paper sticker: white outline + soft shadow, moved down to make room for the title
DY = 360
mk = (np.clip((m - 0.35) / 0.3, 0, 1) * 255).astype(np.uint8)
person = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert('RGBA'); person.putalpha(Image.fromarray(mk))
outline = Image.fromarray(cv2.dilate(mk, np.ones((23, 23), np.uint8)))
white = Image.new('RGBA', (W, H), (255, 253, 247, 255)); white.putalpha(outline)
shadow = Image.new('RGBA', (W, H), (0, 0, 0, 255)); shadow.putalpha(outline.filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.6))
for layer, off in ((shadow, (10, DY + 18)), (white, (0, DY)), (person, (0, DY))):
    canvas.alpha_composite(layer, off)

def put(im, cx, cy, rot=0.0, scale=1.0):
    if scale != 1: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    canvas.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

# title
# the hook line, exactly as in the reel
put(paper_text('అక్కా… Digital Marketing నేర్చుకుంటే', 60, PAPER, INK, back=PINK, seed=3), W / 2, 318, rot=2)
put(paper_text('నిజంగానే నా Business కి', 62, MINT, INK, seed=5), W / 2 - 20, 436, rot=-1.5)
put(paper_text('SALES వస్తాయా?', 118, YEL, INK, back=INK, seed=8), W / 2 + 10, 588, rot=-3)

# question marks + little props around the head
fx_, fy_, fw_ = face[0], face[1] + DY, face[2]
edge = lambda x: min(max(x, 115), W - 115)
for i, (dx, dy, col, sz, rot) in enumerate([(-1.45, -0.35, MINT, 130, 12), (1.45, -0.2, SKY, 150, -12), (1.5, 0.6, PINK, 100, 8)]):
    put(paper(text_line('?', sz, fill=INK, latin='bold'), col, None, 20 + i, (24, 8), 4), edge(fx_ + dx * fw_), fy_ + dy * fw_, rot=rot)
put(paper(emoji('🤔', 110), PAPER, YEL, 31, (14, 12), 4), edge(fx_ - 1.5 * fw_), fy_ + 0.45 * fw_, rot=-9)

# hook on the chest + handle
put(reel._learning_ne_sales(), W / 2, 1480, rot=-2, scale=0.82)
tag = paper_text('@jyo.analytics', 46, PAPER, INK, seed=44)
put(tag, W / 2, 1620, rot=1.5)

canvas.convert('RGB').save(out, quality=95)
print('saved', out)
