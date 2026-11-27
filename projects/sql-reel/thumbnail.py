#!/usr/bin/env python3
"""Reel cover / thumbnail: python thumbnail.py [frame_index]

Writes output/SQL_Reel_cover.jpg (1080x1920) and checks/cover_grid_preview.jpg
(the 3:4 centre crop Instagram shows on the profile grid).
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter

import build as b

W, H = b.W, b.H
GRID_TOP, GRID_BOT = (H - 1440) // 2, (H + 1440) // 2       # profile-grid crop: y 240..1680


def pick_frame(lo=1155, hi=1185):
    """Sharpest face in the chosen moment (friendly smile, eyes on camera)."""
    det = cv2.FaceDetectorYN.create(os.path.join(b.REPO, 'models', 'yunet.onnx'), '', (b.SW, b.SH), 0.6)
    best = (-1, None, None)
    for i, f in b.frames():
        if i < lo:
            continue
        if i > hi:
            break
        _, fa = det.detect(cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
        if fa is None:
            continue
        x, y, w, h = fa[0][:4].astype(int)
        s = cv2.Laplacian(cv2.cvtColor(f[y:y + h, x:x + w], cv2.COLOR_RGB2GRAY), cv2.CV_64F).var()
        if s > best[0]:
            best = (s, i, f.copy())
    return best[1], best[2]


def photo(i, f, zoom=1.12):
    b.build_luts()
    f = b.match(f, i)
    z = zoom * W / b.SW; ax, ay = 540.0, 560.0; zr = zoom
    M = np.float32([[z, 0, ax * (1 - zr)], [0, z, ay * (1 - zr)]])
    img = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    return b.enhance(img)


def shade(img):
    """Soft dark gradient over the lower half so the title reads on any phone."""
    y = np.arange(H, dtype=np.float32)[:, None, None]
    a = np.clip((y - 930) / 520, 0, 1) ** 1.3 * 0.78
    out = img.astype(np.float32) * (1 - a) + np.array([8, 10, 22], np.float32) * a
    return out.clip(0, 255).astype(np.uint8)


def main():
    fi = int(sys.argv[1]) if len(sys.argv) > 1 else None
    if fi is None:
        fi, f = pick_frame()
    else:
        f = next(fr for i, fr in b.frames() if i == fi)
    print('cover frame', fi, f'({fi / b.FPS:.2f}s)')
    base = Image.fromarray(shade(photo(fi, f))).convert('RGBA')
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 0))

    # series pill (top, inside the grid crop)
    pill = b.rich_line([('SQL', b.YEL), ('SERIES', b.WHITE)], 34, gap=12)
    pim, pp = b.card(pill.width + 30, 64, 32, fill=b.GLASS + (215,), shadow=90)
    pim = pim.copy(); pim.alpha_composite(pill, ((pim.width - pill.width) // 2, (pim.height - pill.height) // 2))
    b.put(cv, pim, W / 2, GRID_TOP + 70)

    # headline
    sql = b.text_im('SQL', b.font('anton', 300), b.YEL, stroke=10, shadow=200)
    b.put(cv, sql, W / 2, 1190)
    te = b.rich_line([('అంటే', b.WHITE), ('ఏంటి?', b.WHITE)], 104, stroke=7, shadow=200)
    b.put(cv, te, W / 2, 1398)

    # promise line
    sub = b.rich_line([('ZERO', b.INK), ('→', b.INK), ('ADVANCED', b.INK)], 40, gap=14)
    sim, sp = b.card(sub.width + 40, 74, 37, fill=b.YEL + (255,), shadow=110)
    sim = sim.copy(); sim.alpha_composite(sub, ((sim.width - sub.width) // 2, (sim.height - sub.height) // 2 + 2))
    b.put(cv, sim, W / 2, 1545)

    # tiny code hint beside the headline (keeps the topic obvious at thumbnail size)
    code = b.text_im('SELECT * FROM ...', b.font('mono', 30), (226, 232, 240, 255))
    cim, cp = b.card(code.width + 10, 58, 14, fill=(11, 18, 32, 225), shadow=80)
    cim = cim.copy(); cim.alpha_composite(code, ((cim.width - code.width) // 2, (cim.height - code.height) // 2))
    b.put(cv, cim.rotate(-4, resample=Image.BICUBIC, expand=True), W / 2, 1010)

    out = Image.alpha_composite(base, cv).convert('RGB')
    p = os.path.join(b.OUT, 'SQL_Reel_cover.jpg')
    out.save(p, quality=95, subsampling=0)
    out.crop((0, GRID_TOP, W, GRID_BOT)).resize((540, 720), Image.LANCZOS).save(
        os.path.join(b.CHECKS, 'cover_grid_preview.jpg'), quality=90)
    print('wrote', p)


if __name__ == '__main__':
    main()
