#!/usr/bin/env python3
"""Reel cover in the jyo.analytics "winning" style: a Telugu question on top, one huge yellow keyword,
the speaker's best expression from the video below it. 1080x1920; all text inside the centre 1080x1440,
so the profile-grid crop keeps it.

  python3 scripts/make_cover.py VIDEO --top "New Customers కావాలా?" --big "META ADS" [--sub "..."] [--t 40.8] [-o cover.jpg]

Without --t the frame is picked automatically: face large and centred, sharp, eyes open, mouth open/smiling
(YuNet landmarks), sampled every 0.25 s. Also writes <out>_candidates.jpg (the top 6) so you can choose another --t.
"""
import argparse, os, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
YEL, INK, WHITE = (255, 210, 30), (16, 18, 20), (255, 255, 255)
F_BIG = os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf')
F_TE = os.path.join(ROOT, 'edit', '0749', 'fonts', 'baloo-tammudu-2-telugu-800-normal.ttf')
F_LA = os.path.join(ROOT, 'edit', '0749', 'fonts', 'baloo-tammudu-2-latin-800-normal.ttf')
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'


def font(p, s): return ImageFont.truetype(p, s, layout_engine=ImageFont.Layout.RAQM)


def kind(ch):
    o = ord(ch)
    if 0x1F000 <= o <= 0x1FAFF or 0x2600 <= o <= 0x27BF or ch in '\ufe0f\u200d': return 'em'
    return 'te' if '\u0c00' <= ch <= '\u0c7f' or ch == '\u200c' else 'la'


def runs(s):
    out = []
    for ch in s:
        k = kind(ch)
        if ch == ' ' and out: k = out[-1][0]
        if out and out[-1][0] == k: out[-1][1] += ch
        else: out.append([k, ch])
    return out


def emoji_img(e, size):
    im = Image.new('RGBA', (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((100, 100), e.strip(), font=ImageFont.truetype(EMOJI, 109), embedded_color=True, anchor='mm')
    bb = im.getbbox(); im = im.crop(bb) if bb else im
    return im.resize((max(1, int(im.width * size / im.height)), size), Image.LANCZOS)


def mixed(s, size, fill):
    """Telugu + Latin (+ ₹, digits, emoji) on one baseline."""
    pieces = []
    for k, r in runs(s):
        if k == 'em':
            pieces.append(emoji_img(r, int(size * 0.95)))
        else:
            f = font(F_TE if k == 'te' else F_LA, size); w = int(f.getlength(r)) + 4
            im = Image.new('RGBA', (w, int(size * 1.8)), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((2, int(size * 1.3)), r, font=f, fill=fill + (255,), anchor='ls'); pieces.append(im)
    hgt = int(size * 1.8); out = Image.new('RGBA', (sum(p.width for p in pieces) + 8 * len(pieces), hgt), (0, 0, 0, 0)); x = 0
    for p_ in pieces:
        y = (hgt - p_.height) // 2 if p_.height < size * 1.5 else 0
        if p_.height < size * 1.5: y = int(size * 1.3) - int(size * 0.82) - 4
        out.alpha_composite(p_, (x, max(0, y))); x += p_.width + (8 if p_.height < size * 1.5 else -2)
    bb = out.getbbox(); return out.crop(bb) if bb else out


def fit_big(s, max_w, start=330):
    size = start
    while size > 60 and font(F_BIG, size).getlength(s) > max_w: size -= 6
    f = font(F_BIG, size); bb = f.getbbox(s)
    im = Image.new('RGBA', (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), (0, 0, 0, 0))
    # soft drop shadow (depth, not an outline)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((20 - bb[0], 30 - bb[1]), s, font=f, fill=(0, 0, 0, 170))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(im).text((20 - bb[0], 20 - bb[1]), s, font=f, fill=YEL + (255,))
    return im


def grab(video, t):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', '-vf',
                          f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=rgb24', '-f', 'rawvideo', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()


def detector():
    return cv2.FaceDetectorYN.create(os.path.join(ROOT, 'models', 'yunet.onnx'), '', (540, 960), 0.6, 0.3, 20)


def face_of(fd, rgb):
    _, f = fd.detect(cv2.cvtColor(cv2.resize(rgb, (540, 960)), cv2.COLOR_RGB2BGR))
    if f is None or not len(f): return None
    return max(f, key=lambda r: r[2] * r[3]) * 2


def score(rgb, r):
    x, y, w, h = r[:4]; conf = r[-1] / 2
    eye_l, eye_r, nose, m_l, m_r = r[4:14].reshape(5, 2)
    eyed = np.linalg.norm(eye_r - eye_l) + 1e-6
    smile = np.linalg.norm(m_r - m_l) / eyed                       # wider mouth = smile / speaking energetically
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    x0, y0 = int(max(0, x)), int(max(0, y)); crop = gray[y0:y0 + int(h), x0:x0 + int(w)]
    sharp = cv2.Laplacian(crop, cv2.CV_64F).var() if crop.size else 0
    eye_band = gray[int(eye_l[1] - eyed * 0.15):int(eye_l[1] + eyed * 0.15), int(eye_l[0] - eyed * 0.3):int(eye_r[0] + eyed * 0.3)]
    eyes_open = float(eye_band.std()) if eye_band.size else 0      # closed eyes = flat skin band
    centred = 1 - abs((x + w / 2) - W / 2) / (W / 2)
    return conf * 2 + smile * 3 + min(sharp, 400) / 200 + min(eyes_open, 50) / 25 + centred, smile


def pick(video, fd):
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                               capture_output=True, text=True).stdout)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'fps=4,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},format=rgb24',
                          '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    cands, i, n = [], 0, W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        t = i / 4; i += 1
        if t < 0.5 or t > dur - 0.5: continue
        rgb = np.frombuffer(b, np.uint8).reshape(H, W, 3); r = face_of(fd, rgb)
        if r is not None: cands.append((score(rgb, r)[0], t))
    p.wait()
    cands.sort(reverse=True); best = []
    for s, t in cands:   # spread out the picks
        if all(abs(t - u) > 1.0 for _, u in best): best.append((s, t))
        if len(best) == 6: break
    return best


def compose(rgb, r, top, big, sub, handle):
    # move the speaker down so the text owns the top; fill the gap from the wall above, blurred
    fy = r[1] + r[3] / 2; target = 1060; shift = int(max(0, min(560, target - fy)))
    img = np.zeros_like(rgb); img[shift:] = rgb[:H - shift]
    if shift:
        band = rgb[:max(8, int(r[1] * 0.5))]
        fill = cv2.resize(band, (W, shift + 40), interpolation=cv2.INTER_LINEAR)
        fill = cv2.GaussianBlur(fill, (0, 0), 25)
        img[:shift] = fill[:shift]
        seam = slice(max(0, shift - 40), min(H, shift + 40))      # blend the seam
        a = np.linspace(0, 1, seam.stop - seam.start)[:, None, None]
        img[seam] = (fill[seam.start:seam.stop] * (1 - a) + rgb[seam.start - shift:seam.stop - shift] * a).astype(np.uint8) if seam.start - shift >= 0 else img[seam]
    im = Image.fromarray(img).convert('RGBA')
    g = np.zeros((H, W), np.float32); g[:900] = np.linspace(1, 0, 900)[:, None] ** 1.4
    g[1500:] = np.maximum(g[1500:], np.linspace(0, 0.85, H - 1500)[:, None])
    dark = Image.new('RGBA', (W, H), (8, 10, 12, 255)); dark.putalpha(Image.fromarray((g * 200).astype(np.uint8)))
    im = Image.alpha_composite(im, dark)
    y = 255
    q = mixed(top, 70, WHITE)
    pill = Image.new('RGBA', (q.width + 64, q.height + 40), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([0, 0, pill.width - 1, pill.height - 1], 30, fill=(12, 14, 16, 200))
    pill.alpha_composite(q, (32, 20)); im.alpha_composite(pill, ((W - pill.width) // 2, y)); y += pill.height + 10
    b = fit_big(big, 1000); im.alpha_composite(b, ((W - b.width) // 2, y - 10)); y += b.height
    if sub:
        s = mixed(sub, 54, INK)
        chip = Image.new('RGBA', (s.width + 56, s.height + 30), (0, 0, 0, 0))
        ImageDraw.Draw(chip).rounded_rectangle([0, 0, chip.width - 1, chip.height - 1], 26, fill=WHITE + (245,))
        chip.alpha_composite(s, (28, 15)); im.alpha_composite(chip, ((W - chip.width) // 2, min(y + 10, 1540)))
    if handle:
        h = mixed(handle, 42, (235, 238, 240)); im.alpha_composite(h, ((W - h.width) // 2, 1615))
    return im.convert('RGB')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('video'); ap.add_argument('--top', required=True); ap.add_argument('--big', required=True)
    ap.add_argument('--sub'); ap.add_argument('--handle', default='@jyo.analytics'); ap.add_argument('--t', type=float)
    ap.add_argument('-o', '--out', default='cover.jpg')
    a = ap.parse_args(); fd = detector()
    if a.t is None:
        best = pick(a.video, fd); a.t = best[0][1]
        tiles = [Image.fromarray(grab(a.video, t)).resize((270, 480)) for _, t in best]
        sheet = Image.new('RGB', (270 * len(tiles), 510), 'white'); d = ImageDraw.Draw(sheet)
        for k, (tile, (_, t)) in enumerate(zip(tiles, best)):
            sheet.paste(tile, (270 * k, 0)); d.text((270 * k + 10, 486), f'--t {t:.2f}', fill='black')
        sheet.save(os.path.splitext(a.out)[0] + '_candidates.jpg', quality=85)
        print('picked', a.t, 'candidates:', [round(t, 2) for _, t in best])
    rgb = grab(a.video, a.t); r = face_of(fd, rgb)
    compose(rgb, r, a.top, a.big, a.sub, a.handle).save(a.out, quality=94)
    Image.open(a.out).crop((0, 240, W, 1680)).save(os.path.splitext(a.out)[0] + '_grid.jpg', quality=88)
    print(a.out)


if __name__ == '__main__':
    main()
