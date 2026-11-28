#!/usr/bin/env python3
"""Instagram cover for the Database reel: 1080x1920, key text inside the 3:4 profile-grid crop (y 240-1680).

usage: python thumbnail.py [edited_seconds]     (default 33.4 = calm, eyes to camera)
writes output/jyo_analyst0.1_Database_Reel_cover.jpg and checks/cover_grid_preview.jpg
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gfx  # noqa: E402  (fonts, colours, pill, cylinder)

W, H = 1080, 1920
WORK, OUT, CHECKS = (os.path.join(HERE, d) for d in ('work', 'output', 'checks'))
SHIFT = 190          # move the frame down so the head (and the word behind it) sits inside the grid crop


def grab(path, t, fmt):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t}', '-i', path, '-frames:v', '1', '-f', 'rawvideo',
                          '-pix_fmt', fmt, '-'], check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3 if fmt == 'rgb24' else 1)[..., :3 if fmt == 'rgb24' else 1]


def shifted(a):
    top = a[:SHIFT][::-1]                                   # mirror the plain wall/wood strip into the gap
    return np.concatenate([top, a[:H - SHIFT]], 0)


def main(t):
    frame = shifted(grab(os.path.join(WORK, 'cut.mkv'), t, 'rgb24'))
    matte = shifted(grab(os.path.join(WORK, 'matte.mkv'), t, 'gray'))[..., 0]
    bg = Image.fromarray(frame).convert('RGBA')
    # soften the mirrored strip so it reads as background
    strip = bg.crop((0, 0, W, SHIFT + 30)).filter(ImageFilter.GaussianBlur(14))
    bg.paste(strip, (0, 0))
    person = Image.fromarray(frame).convert('RGBA'); person.putalpha(Image.fromarray(matte))
    # bottom gradient for text legibility
    grad = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dg = ImageDraw.Draw(grad)
    for y in range(980, H):
        a = int(min(1, (y - 980) / 420) ** 1.4 * 215)
        dg.line([(0, y), (W, y)], fill=(8, 12, 24, a))
    # behind-the-head word
    rows = np.where((matte > 128).sum(1) > 24)[0]; top = int(rows[0])
    cx = float(np.where((matte[top:top + 80] > 128).any(0))[0].mean())
    word = 'DATABASE?'
    f = gfx.font('anton', 250)
    while f.getlength(word) > 980:
        f = gfx.font('anton', f.size - 6)
    bb = f.getbbox(word, anchor='ms'); th = bb[3] - bb[1]
    base_y = top + int(0.40 * th)                            # lower ~40% of the letters behind the hair
    base_y = max(base_y, 262 + th)                           # keep the word inside the grid crop
    x = int(min(max(50 + f.getlength(word) / 2, cx), W - 50 - f.getlength(word) / 2))
    txt = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((x, base_y + 10), word, font=f, fill=(0, 0, 0, 170), anchor='ms')
    txt = Image.alpha_composite(txt, sh.filter(ImageFilter.GaussianBlur(12)))
    ImageDraw.Draw(txt).text((x, base_y), word, font=f, fill=gfx.YEL, anchor='ms')
    img = Image.alpha_composite(bg, txt)
    img = Image.alpha_composite(img, person)
    img = Image.alpha_composite(img, grad)
    d = ImageDraw.Draw(img)
    # headline block on the chest
    f1 = gfx.font('anton', 170)
    d.text((W // 2 + 4, 1430 + 6), 'LEARN SQL', font=f1, fill=(0, 0, 0, 160), anchor='ms')
    d.text((W // 2, 1430), 'LEARN SQL', font=f1, fill=gfx.WHITE, anchor='ms')
    f2 = gfx.font('mont', 52)
    sub = 'from zero to advanced'
    sw = int(f2.getlength(sub)) + 70
    d.rounded_rectangle((W // 2 - sw // 2, 1462, W // 2 + sw // 2, 1550), 44, fill=gfx.YEL)
    d.text((W // 2, 1507), sub, font=f2, fill=gfx.NAVY + (255,), anchor='mm')
    # database icon beside the headline
    ic = Image.new('RGBA', (150, 170), (0, 0, 0, 0))
    gfx.cylinder(ImageDraw.Draw(ic), 75, 85, 110, 130, (14, 165, 233, 255), (125, 211, 252, 255))
    # brand
    fb = gfx.font('mont', 44)
    a, b = 'jyo', '.analyst0.1'
    bw = int(fb.getlength(a + b)) + 60
    bx, by = W // 2 - bw // 2, 1580
    d.rounded_rectangle((bx, by, bx + bw, by + 72), 36, fill=(15, 23, 42, 235), outline=(255, 255, 255, 60), width=2)
    d.text((bx + 30, by + 36), a, font=fb, fill=gfx.WHITE, anchor='lm')
    d.text((bx + 30 + fb.getlength(a), by + 36), b, font=fb, fill=gfx.YEL, anchor='lm')
    out = os.path.join(OUT, 'jyo_analyst0.1_Database_Reel_cover.jpg')
    img.convert('RGB').save(out, quality=95, subsampling=0)
    # preview: full cover + 3:4 grid crop side by side
    full = img.convert('RGB').resize((540, 960)); grid = img.convert('RGB').crop((0, 240, W, 1680)).resize((540, 720))
    pv = Image.new('RGB', (1100, 960), (30, 30, 30)); pv.paste(full, (0, 0)); pv.paste(grid, (560, 120))
    pv.save(os.path.join(CHECKS, 'cover_grid_preview.jpg'), quality=88)
    print('wrote', out)


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 33.4)
