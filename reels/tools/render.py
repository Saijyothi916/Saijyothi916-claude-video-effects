# Reel renderer: matte composite on couch-wall plate, DSLR grade, virtual camera, word-by-word captions, chips, end card.
# usage: render.py <edit_dir> <out.mp4> [--frames a-b] [--stills 1,2,3]
import sys, os, json, subprocess, numpy as np, cv2, argparse
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('edit'); ap.add_argument('out')
ap.add_argument('--stills', default=''); ap.add_argument('--dur', type=float, default=41.0)
A = ap.parse_args()
E = A.edit
FPS, W, H = 30, 1080, 1920
SW, SH = 1080, 1922
FONTS = '/home/user/Saijyothi916-claude-video-effects/fonts'
TEFONT = '/tmp/claude-0/s/038806118155/scratchpad/fonts/NotoSansTelugu-ExtraBold.ttf'

def latin(size, wt=b'ExtraBold'):
    f = ImageFont.truetype(f'{FONTS}/Montserrat.ttf', size); f.set_variation_by_name(wt); return f
def telugu(size): return ImageFont.truetype(TEFONT, size, layout_engine=ImageFont.Layout.RAQM)
def is_te(s): return any('ఀ' <= ch <= '౿' for ch in s)

GOLD = (255, 212, 59); WHITE = (255, 255, 255); CORAL = (255, 92, 138); MUTED = (222, 214, 200)
KEY = {'instagram', 'followers', 'orders', '5', 'strategies', 'prices', 'details', 'product', 'products', 'videos',
       'reviews', 'feedback', 'doubts', 'respond', 'dm', 'cta', 'trust', 'build', 'customers', 'convert',
       'content', 'ideas', 'comment', 'order'}
def norm(s): return ''.join(ch for ch in s.lower() if ch.isalnum())

# ---------------- captions: group words ----------------
words = json.load(open(f'{E}/words.json'))
FS_L, FS_T = 68, 62
def wfont(t, big=False):
    k = 1.12 if big else 1.0
    return telugu(int(FS_T * k)) if is_te(t) else latin(int(FS_L * k))
_fc = {}
def font_for(t, big=False):
    key = (is_te(t), big)
    if key not in _fc: _fc[key] = wfont(t, big)
    return _fc[key]
def wwidth(t):
    f = font_for(t, norm(t) in KEY); b = f.getbbox(t); return b[2] - b[0]
SPACE = 20; MAXW = 860
groups = []
for ci in sorted(set(w['chunk'] for w in words)):
    ws = [w for w in words if w['chunk'] == ci]
    cur = []
    for w in ws:
        trial = cur + [w]
        width = sum(wwidth(x['text']) for x in trial) + SPACE * (len(trial) - 1)
        if cur and (len(trial) > 3 or width > MAXW): groups.append(cur); cur = [w]
        else: cur = trial
    if cur: groups.append(cur)
for gi, g in enumerate(groups):
    g_start = g[0]['start'] - 0.06
    nxt = groups[gi + 1][0]['start'] - 0.06 if gi + 1 < len(groups) else 99
    end = g[-1]['end'] + 0.25
    if nxt - end < 0.45: end = nxt
    groups[gi] = {'w': g, 's': g_start, 'e': min(end, nxt)}

def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def smooth(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)

def rrect(d, box, r, fill): d.rounded_rectangle(box, r, fill=fill)

def draw_caption(img, t):
    g = next((g for g in groups if g['s'] <= t < g['e']), None)
    if not g: return
    d = ImageDraw.Draw(img)
    ws = g['w']
    widths = [wwidth(w['text']) for w in ws]
    total = sum(widths) + SPACE * (len(ws) - 1)
    cy = 1335; x = 540 - total / 2
    a = min(1, (t - g['s']) / 0.08) * min(1, (g['e'] - t) / 0.12)
    # plate grows smoothly with the revealed words
    rev = 0.0; xx0 = 0.0
    for w, ww in zip(ws, widths):
        k = ease_out((t - (w['start'] - 0.04)) / 0.14)
        if k > 0: rev = xx0 + ww * k
        xx0 += ww + SPACE
    pad_x, pad_y = 30, 26
    rrect(d, (x - pad_x, cy - 52 - pad_y + 6, x + rev + pad_x, cy + 52 + pad_y - 2), 28, (12, 10, 14, int(178 * a)))
    for w, ww in zip(ws, widths):
        if t >= w['start'] - 0.04:
            kw = norm(w['text']) in KEY
            active = w['start'] - 0.04 <= t < w['end']
            col = CORAL if norm(w['text']) == 'convert' and '“' in w['text'] else (GOLD if kw else WHITE)
            p = ease_out((t - (w['start'] - 0.04)) / 0.16)
            sc = 1.0 + 0.14 * (1 - p) if active else 1.0
            f = font_for(w['text'], kw)
            if abs(sc - 1) > 0.01:
                f = (telugu(int(FS_T * (1.12 if kw else 1) * sc)) if is_te(w['text']) else latin(int(FS_L * (1.12 if kw else 1) * sc)))
            bb = f.getbbox(w['text'], anchor='ls') if not is_te(w['text']) else f.getbbox(w['text'], anchor='ls')
            tw = bb[2] - bb[0]
            base = cy + 24 if not is_te(w['text']) else cy + 18
            if active and kw:  # active keyword: soft underline bar grows under it
                ul = ease_out((t - w['start']) / 0.25)
                d.rounded_rectangle((x + ww / 2 - tw / 2, base + 14, x + ww / 2 - tw / 2 + tw * ul, base + 22), 4, fill=col + (int(255 * a),))
            d.text((x + ww / 2 - tw / 2 - bb[0], base), w['text'], font=f, fill=col + (int(255 * a),), anchor='ls')
        x += ww + SPACE

# ---------------- chips and end card ----------------
CHIPS = [(5.05, 7.25, '5 STRATEGIES', None), (7.40, 11.15, 'STRATEGY', '1'), (11.25, 14.55, 'STRATEGY', '2'),
         (14.65, 17.60, 'STRATEGY', '3'), (17.72, 20.55, 'STRATEGY', '4'), (20.68, 25.80, 'STRATEGY', '5'),
         (25.90, 28.80, 'REMEMBER', None)]
def draw_chip(img, t):
    for s, e, label, num in CHIPS:
        if s <= t < e:
            d = ImageDraw.Draw(img)
            pin = ease_out((t - s) / 0.42); pout = smooth((e - t) / 0.27)
            a = min(pin, pout)
            dx = -40 * (1 - pin)
            f = latin(40, b'ExtraBold'); fn = latin(40, b'Black')
            txt = label + ('  ' if num else '')
            tw = f.getbbox(txt)[2]
            nw = fn.getbbox(num + ' / 5')[2] if num else 0
            x0, y0 = 64 + dx, 262
            rrect(d, (x0, y0, x0 + 44 + tw + nw, y0 + 70), 35, (12, 10, 14, int(170 * a)))
            d.rounded_rectangle((x0 + 18, y0 + 17, x0 + 25, y0 + 53), 3, fill=GOLD + (int(255 * a),))
            d.text((x0 + 36, y0 + 35), txt, font=f, fill=WHITE + (int(255 * a),), anchor='lm')
            if num: d.text((x0 + 36 + tw, y0 + 35), num + ' / 5', font=fn, fill=GOLD + (int(255 * a),), anchor='lm')

END_S = 38.05
def draw_end(img, t):
    if t < END_S: return
    d = ImageDraw.Draw(img)
    p = ease_out((t - END_S) / 0.5)
    a = p; dy = 40 * (1 - p)
    x0, x1, y0, y1 = 90, 990, 1120 + dy, 1470 + dy
    rrect(d, (x0, y0, x1, y1), 40, (14, 12, 16, int(190 * a)))
    d.rounded_rectangle((x0 + 40, y0 + 52, x0 + 48, y0 + 128), 4, fill=GOLD + (int(255 * a),))
    f1 = latin(62, b'ExtraBold'); f1b = latin(62, b'Black')
    d.text((x0 + 72, y0 + 92), 'Comment', font=f1, fill=WHITE + (int(255 * a),), anchor='lm')
    cw = f1.getbbox('Comment ')[2]
    tw = f1b.getbbox('CONVERT')[2]
    rrect(d, (x0 + 72 + cw - 10, y0 + 52, x0 + 72 + cw + tw + 14, y0 + 132), 18, CORAL + (int(255 * a),))
    d.text((x0 + 72 + cw + 2, y0 + 92), 'CONVERT', font=f1b, fill=WHITE + (int(255 * a),), anchor='lm')
    f2 = latin(50, b'ExtraBold'); f3 = latin(36, b'SemiBold')
    d.text((x0 + 72, y0 + 200), 'Follow ', font=f2, fill=WHITE + (int(255 * a),), anchor='lm')
    fw = f2.getbbox('Follow ')[2]
    d.text((x0 + 72 + fw, y0 + 200), 'Jyo.analytics', font=f2, fill=GOLD + (int(255 * a),), anchor='lm')
    d.text((x0 + 72, y0 + 268), 'for practical Digital Marketing tips', font=f3, fill=MUTED + (int(255 * a),), anchor='lm')

# ---------------- camera ----------------
SHOTS = [(0.0, 4.95, 1.00, 1.05), (4.95, 7.30, 1.10, 1.12), (7.30, 11.20, 1.00, 1.03), (11.20, 14.55, 1.11, 1.13),
         (14.55, 17.62, 1.02, 1.04), (17.62, 20.58, 1.11, 1.13), (20.58, 25.85, 1.03, 1.07), (25.85, 28.85, 1.15, 1.17),
         (28.85, 32.58, 1.04, 1.08), (32.58, 38.0, 1.10, 1.15), (38.0, 99, 1.03, 1.00)]
TR = 0.30
def zoom_at(t):
    for i, (s, e, z0, z1) in enumerate(SHOTS):
        if s <= t < e:
            z = z0 + (z1 - z0) * smooth((t - s) / (e - s))
            if i > 0 and t - s < TR:  # ease from previous shot's end value
                ps, pe, pz0, pz1 = SHOTS[i - 1]
                k = smooth((t - s) / TR); z = pz1 + (z - pz1) * k
            return z
    return 1.0
AX, AY = 540, 700
def warp(img, z, interp=cv2.INTER_LINEAR):
    M = np.float32([[z, 0, AX - AX * z], [0, z, AY - AY * z]])
    return cv2.warpAffine(img, M, (W, H), flags=interp, borderMode=cv2.BORDER_REFLECT)

# ---------------- look ----------------
gate = cv2.imread(f'{E}/gate.png', 0).astype(np.float32) / 255
gate = cv2.GaussianBlur(gate, (41, 41), 0)[1:1921]
bg = cv2.cvtColor(cv2.imread(f'{E}/bg_blur.png'), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
bg = bg * 0.86  # sit the plate slightly under the subject's exposure
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
vign = 1 - 0.16 * np.clip(((xx - 540) / 760) ** 2 + ((yy - 860) / 1150) ** 2, 0, 1)
chair = ((xx > 740) & (yy > 470) & (yy < 1000)).astype(np.float32)
chair = cv2.GaussianBlur(chair, (51, 51), 0)
xlim = 775 + np.clip(yy - 700, 0, None) * 0.85   # hair flows outward going down
hairshape = np.clip((xlim - xx) / 26 + 0.5, 0, 1)
hairshape = np.where((yy > 640) & (yy < 1000), hairshape, 1.0).astype(np.float32)
hairshape = cv2.GaussianBlur(hairshape, (0, 0), 10)
edgez = cv2.GaussianBlur(((xx > 770) & (xx < 1000) & (yy > 640) & (yy < 820)).astype(np.float32), (0, 0), 25)

def guided(I, p, r, eps):
    mI = cv2.boxFilter(I, -1, (r, r)); mp = cv2.boxFilter(p, -1, (r, r))
    cIp = cv2.boxFilter(I * p, -1, (r, r)) - mI * mp
    vI = cv2.boxFilter(I * I, -1, (r, r)) - mI * mI
    a = cIp / (vI + eps); b = mp - a * mI
    return cv2.boxFilter(a, -1, (r, r)) * I + cv2.boxFilter(b, -1, (r, r))

def grade(rgb):
    x = rgb
    L = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
    # micro-contrast + sharpening on luminance only (no skin smoothing, features untouched)
    det = L - cv2.GaussianBlur(L, (0, 0), 1.1)
    clar = L - cv2.GaussianBlur(L, (0, 0), 14)
    Ln = L + 0.55 * det + 0.10 * clar
    x = x + (Ln - L)[..., None]
    # exposure / tone: gentle midtone lift + soft S-curve
    x = np.clip(x, 0, 1)
    x = x + 0.055 * np.sin(np.pi * x)
    x = 0.5 + (x - 0.5) * 1.06
    # white balance: tame the magenta/purple LED spill, keep skin warm and natural
    x = x * np.array([0.985, 1.012, 0.98], np.float32)
    # remove purple/magenta LED spill (red and blue both above green, not skin, not the blue dress)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    mx = np.maximum(np.maximum(r, g), b) + 1e-3
    pur = np.clip(((np.minimum(r, b) - g) / mx - 0.06) / 0.12, 0, 1) * np.clip((b / (r + 1e-3) - 0.75) / 0.2, 0, 1)
    Lp = (0.299 * r + 0.587 * g + 0.114 * b)[..., None]
    x = x * (1 - 0.9 * pur[..., None]) + (Lp * np.array([1.0, 0.96, 0.93], np.float32)) * 0.9 * pur[..., None]
    # gentle saturation
    Lx = (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2])[..., None]
    x = Lx + (x - Lx) * 1.04
    return np.clip(x, 0, 1)

import glob as _g
KEYS = sorted((int(os.path.basename(f)[1:6]), f) for f in _g.glob(f'{E}/keys/k*_m.png'))
_kc = {}
def keymask(n):
    if n not in _kc:
        f = dict(KEYS)[n]
        m = cv2.resize(cv2.imread(f, 0), (SW, SH)).astype(np.float32) / 255
        m = cv2.dilate((m > 0.4).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        _kc[n] = cv2.GaussianBlur(m, (0, 0), 6)[1:1921]
    return _kc[n]
def bire(i):
    ks = [k for k, _ in KEYS]
    lo = max([k for k in ks if k <= i], default=ks[0]); hi = min([k for k in ks if k >= i], default=ks[-1])
    if lo == hi: return keymask(lo)
    w = (i - lo) / (hi - lo)
    return np.maximum(keymask(lo), keymask(hi)) if 0 < w < 1 else keymask(lo)

def matte(i):
    ms = []
    for j in (i - 1, i, i + 1):
        j = min(max(j, 0), NFR - 1)
        m = cv2.imread(f'{E}/matte/{j:05d}.png', 0)
        if m is not None: ms.append(m.astype(np.float32) / 255)
    m = (ms[0] * 0.25 + ms[1] * 0.5 + ms[-1] * 0.25) if len(ms) == 3 else ms[0]
    return m[1:1921]

def frame_iter():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{E}/source.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    i = 0
    while True:
        b = p.stdout.read(SW * SH * 3)
        if len(b) < SW * SH * 3: break
        yield i, np.frombuffer(b, np.uint8).reshape(SH, SW, 3)[1:1921]; i += 1

NFR = len([f for f in os.listdir(f'{E}/matte') if f[0] == '0'])
rng = np.random.default_rng(1)

def compose(i, fr):
    t = i / FPS
    src = fr.astype(np.float32) / 255
    a = matte(i) * gate
    Ls = src.mean(2)
    dark = np.clip((0.36 - Ls) / 0.12, 0, 1)  # in the chair zone only dark hair stays foreground
    blue = np.clip((src[..., 2] - src[..., 0] - 0.08) / 0.1, 0, 1)
    a = a * (1 - chair * (1 - np.maximum(dark, blue)))
    a = a * (1 - chair * (1 - bire(i)))
    a = np.clip(guided(Ls, a, 9, 2e-3), 0, 1)
    a = np.clip((a - 0.08) / 0.84, 0, 1)
    soft = cv2.GaussianBlur(a, (0, 0), 16) * 0.9
    a = a * (1 - edgez) + np.minimum(a, soft) * edgez
    a = a * hairshape
    fg = grade(src)
    z = zoom_at(t)
    zb = 1 + (z - 1) * 0.45  # background moves less: depth
    fgw = warp(fg, z); aw = warp(a, z); bgw = warp(bg, zb)
    # contact shadow of the subject on the couch / wall
    sh = cv2.GaussianBlur(np.roll(aw, (26, 14), (0, 1)), (0, 0), 28)
    bgw = bgw * (1 - 0.30 * sh[..., None])
    out = fgw * aw[..., None] + bgw * (1 - aw[..., None])
    # light wrap
    inv = 1 - aw
    wrapc = cv2.GaussianBlur(bgw * inv[..., None], (0, 0), 14) / (cv2.GaussianBlur(inv, (0, 0), 14)[..., None] + 1e-4)
    wm = (cv2.GaussianBlur(inv, (0, 0), 6) * aw)[..., None] * 0.45
    out = out * (1 - wm) + wrapc * wm
    out = out * vign[..., None]
    out = np.clip(out * 255 + rng.normal(0, 1.3, (H, W, 1)), 0, 255).astype(np.uint8)
    img = Image.fromarray(out).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if t < END_S: draw_caption(ov, t)
    draw_chip(ov, t); draw_end(ov, t)
    img.alpha_composite(ov)
    return np.asarray(img.convert('RGB'))

if A.stills:
    want = sorted(int(round(float(s) * FPS)) for s in A.stills.split(','))
    for i, fr in frame_iter():
        if i in want:
            Image.fromarray(compose(i, fr)).save(f'{A.out}_{i:05d}.png')
        if i >= want[-1]: break
    sys.exit()

last = int(A.dur * FPS)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                        '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', A.out], stdin=subprocess.PIPE)
for i, fr in frame_iter():
    if i >= last: break
    enc.stdin.write(compose(i, fr).tobytes())
    if i % 150 == 0: print('frame', i, flush=True)
enc.stdin.close(); sys.exit(enc.wait())
