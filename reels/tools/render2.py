# Reel renderer v2: original background, DSLR grade, posture straightening warp, keywords above head, captions at the bottom.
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
    cy = CAP_Y; x = 540 - total / 2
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


CAP_Y = 1440          # captions sit low in the frame, clear of the keyword band above the head

# ---------------- keywords above the head ----------------
# each phrase: (show_from, hide_at, [(text, appear_at, colour), ...]); tokens pop in on their spoken word
MINT = (94, 240, 176)
KW = [
    (0.30, 2.90, [('INSTAGRAM', 0.34, WHITE), ('FOLLOWERS', 1.48, GOLD)]),
    (3.00, 4.95, [('BUT', 3.01, WHITE), ('NO ORDERS?', 3.41, CORAL)]),
    (5.05, 7.35, [('5', 5.70, GOLD), ('STRATEGIES', 6.00, WHITE)]),
    (7.42, 11.20, [('1 ·', 7.45, GOLD), ('CLEAR PRICES', 8.66, WHITE), ('& DETAILS', 9.80, GOLD)]),
    (11.25, 14.55, [('2 ·', 11.31, GOLD), ('SHOW IT', 11.40, WHITE), ('IN VIDEOS', 13.10, GOLD)]),
    (14.62, 17.62, [('3 ·', 14.70, GOLD), ('CUSTOMER', 14.70, WHITE), ('REVIEWS', 15.16, GOLD)]),
    (17.70, 20.58, [('4 ·', 17.78, GOLD), ('ANSWER DOUBTS', 18.52, WHITE), ('FAST', 19.06, MINT)]),
    (20.66, 22.16, [('5 ·', 20.73, GOLD), ('EVERY POST', 20.85, WHITE)]),
    (22.18, 24.45, [('“DM TO ORDER”', 22.23, CORAL)]),
    (24.50, 25.85, [('CLEAR', 24.54, WHITE), ('CTA', 24.90, GOLD)]),
    (25.92, 27.02, [('REMEMBER', 25.96, GOLD)]),
    (27.04, 28.88, [('FOLLOWERS', 27.07, WHITE), ("AREN'T ENOUGH", 28.00, CORAL)]),
    (28.92, 32.60, [('BUILD TRUST', 29.48, GOLD), ('& CONVERT', 30.96, MINT)]),
    (32.66, 34.86, [('FOLLOWERS', 32.98, WHITE), ('TO CUSTOMERS', 33.72, GOLD)]),
    (34.88, 36.50, [('CONTENT IDEAS', 34.90, GOLD)]),
    (36.55, 38.00, [('COMMENT', 36.59, WHITE), ('“CONVERT”', 37.43, CORAL)]),
    (38.05, 99.0, [('FOLLOW', 38.10, WHITE), ('JYO.ANALYTICS', 38.40, GOLD)]),
]
KW_Y = 268; KW_MAXW = 900; KW_GAP = 22
_kwl = {}
def kw_layout(k):
    if k not in _kwl:
        toks = KW[k][2]
        size = 92
        while True:
            f = latin(size, b'Black')
            ws = [f.getbbox(t)[2] - f.getbbox(t)[0] for t, _, _ in toks]
            tot = sum(ws) + KW_GAP * (len(ws) - 1)
            if tot <= KW_MAXW or size <= 52: break
            size -= 2
        _kwl[k] = (size, ws, tot)
    return _kwl[k]
def draw_keywords(img, t):
    for k, (s, e, toks) in enumerate(KW):
        if not (s <= t < e): continue
        size, ws, tot = kw_layout(k)
        out = smooth((e - t) / 0.22) if e < 98 else 1.0
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        sh = Image.new('L', img.size, 0); ds = ImageDraw.Draw(sh)
        x = 530 - tot / 2
        for (txt, at, col), w in zip(toks, ws):
            p = ease_out((t - at) / 0.30)
            if t >= at:
                sc = 0.78 + 0.22 * p + 0.06 * np.sin(np.pi * min(1, (t - at) / 0.30))   # rise and settle
                f = latin(max(10, int(size * sc)), b'Black')
                bb = f.getbbox(txt, anchor='mm')
                cx, cy = x + w / 2, KW_Y + 26 * (1 - p)
                al = int(255 * min(1, p * 1.6) * out)
                ds.text((cx + 3, cy + 6), txt, font=f, fill=int(150 * min(1, p * 1.6) * out), anchor='mm')
                d.text((cx, cy), txt, font=f, fill=col + (al,), anchor='mm')
            x += w + KW_GAP
        from PIL import ImageFilter
        shadow = Image.new('RGBA', img.size, (0, 0, 0, 0)); shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(9)))
        img.alpha_composite(shadow); img.alpha_composite(layer)

TAG_S = 38.05
def draw_tagline(img, t):   # bottom line for the closing seconds (unspoken script line)
    if t < TAG_S: return
    d = ImageDraw.Draw(img); p = ease_out((t - TAG_S - 0.3) / 0.4)
    f = latin(50, b'ExtraBold'); txt = 'Practical Digital Marketing tips'
    tw = f.getbbox(txt)[2]
    rrect(d, (540 - tw / 2 - 30, CAP_Y - 50, 540 + tw / 2 + 30, CAP_Y + 50), 28, (12, 10, 14, int(178 * p)))
    d.text((540, CAP_Y), txt, font=f, fill=WHITE + (int(255 * p),), anchor='mm')

# ---------------- posture straightening + headroom: vertical-only remap ----------------
# output row -> source row. Rows above the head are stretched (vertical wall slats, so invisible),
# the head and face only translate (no reshaping), the torso band is lengthened ~3.5% (sits taller),
# the bottom 120 source rows are cropped.
def build_map():
    oy = np.arange(H, dtype=np.float64)
    scale = np.ones(H)              # d(src)/d(out)
    scale[:360] = 262 / 360         # top strip: src 0..262 -> out 0..360
    scale[978:1516] = 1 / 1.035     # torso: src 880..1400 -> out 978..1516
    scale = cv2.GaussianBlur(scale.reshape(-1, 1), (1, 0), sigmaX=0.1, sigmaY=40).ravel()
    src = np.concatenate([[0], np.cumsum(scale[:-1])])
    return src.astype(np.float32)
SRC_Y = build_map()
MAP_X = np.tile(np.arange(W, dtype=np.float32), (H, 1))
MAP_Y = np.tile(SRC_Y.reshape(-1, 1), (1, W))
def remap(img): return cv2.remap(img, MAP_X, MAP_Y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

# ---------------- camera ----------------
SHOTS = [(0.0, 4.95, 1.00, 1.03), (4.95, 7.30, 1.05, 1.06), (7.30, 11.20, 1.00, 1.02), (11.20, 14.55, 1.05, 1.06),
         (14.55, 17.62, 1.01, 1.02), (17.62, 20.58, 1.05, 1.06), (20.58, 25.85, 1.01, 1.04), (25.85, 28.85, 1.06, 1.07),
         (28.85, 32.58, 1.02, 1.04), (32.58, 38.0, 1.04, 1.07), (38.0, 99, 1.02, 1.00)]
TR = 0.35
def zoom_at(t):
    for i, (s, e, z0, z1) in enumerate(SHOTS):
        if s <= t < e:
            z = z0 + (z1 - z0) * smooth((t - s) / (e - s))
            if i > 0 and t - s < TR:
                pz1 = SHOTS[i - 1][3]; z = pz1 + (z - pz1) * smooth((t - s) / TR)
            return z
    return 1.0
AX, AY = 540, 362      # zoom anchored at the top of the head: the keyword band never collides with the hair
def warp(img, z):
    M = np.float32([[z, 0, AX - AX * z], [0, z, AY - AY * z]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)

# ---------------- DSLR finish (whole frame, mild) ----------------
def grade(x, person):
    L = 0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2]
    det = L - cv2.GaussianBlur(L, (0, 0), 1.1)
    clar = L - cv2.GaussianBlur(L, (0, 0), 14)
    x = x + (0.50 * det + 0.10 * clar)[..., None]
    x = np.clip(x, 0, 1)
    x = x + 0.05 * np.sin(np.pi * x)               # exposure: lift the mids
    x = 0.5 + (x - 0.5) * 1.05                      # gentle contrast
    x = x * np.array([0.988, 1.01, 0.985], np.float32)
    # purple LED spill removed from the person only (hair); the room keeps its lights
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    mx = np.maximum(np.maximum(r, g), b) + 1e-3
    pur = np.clip(((np.minimum(r, b) - g) / mx - 0.06) / 0.12, 0, 1) * np.clip((b / (r + 1e-3) - 0.75) / 0.2, 0, 1) * person
    Lp = (0.299 * r + 0.587 * g + 0.114 * b)[..., None]
    x = x * (1 - 0.9 * pur[..., None]) + Lp * np.array([1.0, 0.96, 0.93], np.float32) * 0.9 * pur[..., None]
    Lx = (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2])[..., None]
    return np.clip(Lx + (x - Lx) * 1.04, 0, 1)

def frame_iter():
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{E}/source.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    i = 0
    while True:
        b = p.stdout.read(SW * SH * 3)
        if len(b) < SW * SH * 3: break
        yield i, np.frombuffer(b, np.uint8).reshape(SH, SW, 3); i += 1
rng = np.random.default_rng(1)

def compose(i, fr):
    t = i / FPS
    m = cv2.imread(f'{E}/matte/{min(i, 1283):05d}.png', 0).astype(np.float32) / 255
    m = cv2.GaussianBlur(m, (0, 0), 4)
    x = grade(fr.astype(np.float32) / 255, m)
    x = warp(remap(x), zoom_at(t))
    out = np.clip(x * 255 + rng.normal(0, 1.0, (H, W, 1)), 0, 255).astype(np.uint8)
    img = Image.fromarray(out).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if t < TAG_S: draw_caption(ov, t)
    draw_tagline(ov, t)
    img.alpha_composite(ov)
    draw_keywords(img, t)
    return np.asarray(img.convert('RGB'))

if A.stills:
    want = sorted(int(round(float(s) * FPS)) for s in A.stills.split(','))
    for i, fr in frame_iter():
        if i in want: Image.fromarray(compose(i, fr)).save(f'{A.out}_{i:05d}.png')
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
