#!/usr/bin/env python3
"""Compositor for reel1: camera shots, background depth, 3D floating text, repo effects, Telugu/English subtitles.
usage: reel.py out.mp4            (render, no audio)
       reel.py check.png --still 1.5,12.0
"""
import sys, os, json, math, re, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import fx  # the repo's effects engine
from fx import clamp, ease_out, ease_back, ease_inout, place, comp, camera
_em = {}
def emoji(ch, size):
    k = (ch, int(size))
    if k not in _em:
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
        im = im.crop(im.getbbox()); _em[k] = im.resize((int(size), int(size * im.height / im.width)), Image.LANCZOS)
    return _em[k]

W, H, FPS = 1080, 1920, 30
SRC = os.path.join(HERE, 'cut.mp4')
ACC = (255, 200, 55)          # one accent colour: warm gold
FT = os.path.join(ROOT, 'brands', 'jyo-analytics', 'assets')  # Anek Telugu 800 (Telugu + Latin)
TEL = os.path.join(FT, 'anek-telugu-telugu-800-normal.ttf')
LAT = os.path.join(FT, 'anek-telugu-latin-800-normal.ttf')
_f = {}
def F(path, size):
    k = (path, int(size))
    if k not in _f: _f[k] = ImageFont.truetype(path, int(size))
    return _f[k]
is_tel = lambda w: bool(re.search(r'[ఀ-౿]', w))

# ---------------- plan ----------------
WORDS = json.load(open(os.path.join(HERE, 'words.json')))
def at(word, n=1):
    k = 0
    for w in WORDS:
        if re.sub(r'[^\wఀ-౿]', '', w['w']) == word:
            k += 1
            if k == n: return w['s']
    raise KeyError(word)

T = dict(thousands=at('thousands'), why=at('Why'), insta=at('Instagram'), followers=at('followers'), new=at('New'),
         meta=at('Meta'), money=at('money'), choose=at('choose'), area=at('Area'), age=at('age'), interests=at('interests'),
         decide=at('decide'), example=at('Example'), hyd=at('Hyderabad'), same=at('Same'), ad1=at('ad'), five=at('5'),
         cakes=at('cakes'), t22=at('22'), choose2=at('చూసేవాళ్ళు'), enq=at('enquiries'), kani=at('కానీ'), ad2=at('Ad'),
         magic=at('magic'), kadu=at('కాదు'), post=at('Post'), end=WORDS[-1]['e'])

# camera shots: (start, zoom_from, zoom_to, punch)   — hard cuts between shots, slow drift within
SHOTS = [(0.0, 1.20, 1.14, 0), (T['thousands'] - 0.03, 1.0, 1.03, 0), (at('but') - 0.05, 1.0, 1.0, 0),
         (T['why'] - 0.03, 1.30, 1.33, 1), (T['insta'] - 0.06, 1.0, 1.04, 0), (T['new'] - 0.05, 1.16, 1.2, 0),
         (T['meta'] - 0.05, 1.0, 1.02, 0), (T['money'] - 0.35, 1.12, 1.15, 0), (T['choose'] - 0.05, 1.0, 1.02, 0), (at('Area') - 0.1, 1.0, 1.0, 0),
         (T['decide'] - 0.03, 1.28, 1.31, 1), (T['example'] - 0.06, 1.1, 1.13, 0), (T['hyd'] - 0.05, 1.0, 1.0, 0),
         (T['same'] - 0.05, 1.14, 1.18, 0), (T['five'] - 0.08, 1.0, 1.02, 0), (T['choose2'] - 0.06, 1.08, 1.12, 0),
         (T['kani'] - 0.05, 1.30, 1.33, 1), (T['ad2'] - 0.05, 1.0, 1.02, 0), (T['post'] - 0.05, 1.0, 1.06, 0)]

FX = [  # effects from the repo engine (times in output seconds)
    dict(fx='backdrop-word', start=T['meta'] - 0.05, end=at('కొంచెం') - 0.1, text='META ADS', color='#FFC837'),
    dict(fx='apple-toggles', start=T['area'] - 0.45, end=at('అన్నీ') + 0.5, text='Area|Age|Interests',
         ticks=f"{0.45}|{T['age'] - T['area'] + 0.45:.2f}|{T['interests'] - T['area'] + 0.45:.2f}", zoom='1.0', color='#34C759'),
    dict(fx='headline-box', start=T['hyd'] - 0.05, end=T['same'] - 0.12, text='Hyderabad|Home Baker', zoom='1.0'),
    dict(fx='messages', start=T['enq'] - 0.1, end=T['kani'] - 0.1, title='New enquiry',
         text='Hi! Cake order teeskuntara?|1 kg cake price entha?', y='0.655'),
    dict(fx='huge-strike', start=T['magic'] - 0.12, end=at('Post') - 0.08, text='MAGIC', at=f"{T['kadu'] - T['magic'] + 0.12:.2f}"),
]
# 3D floating texts: (start, end, lines, anchor, behind_head)
TXT3D = [
    dict(s=T['thousands'], e=at('but') - 0.08, lines=['1000s'], pos='top', size=150),
    dict(s=T['choose'], e=at('Area') - 0.15, lines=['YOUR AUDIENCE'], pos='top', size=118),
    dict(s=T['five'], e=T['choose2'] - 0.1, lines=['📍 5 KM'], pos='left', row=0, size=92),
    dict(s=T['cakes'], e=T['choose2'] - 0.1, lines=['🎂 CAKES'], pos='left', row=1, size=92),
    dict(s=T['t22'], e=T['choose2'] - 0.1, lines=['👥 22–40'], pos='left', row=2, size=92),
    dict(s=T['post'], e=T['end'] + 0.6, lines=['GOOD POST = GOOD AD'], pos='top', size=104),
]
CARDS = [dict(s=T['insta'], e=T['new'] - 0.1, hi=T['followers'])]   # 'organic reach' card
SPONSORED = dict(s=T['ad1'], e=T['five'] - 0.12)
HIDE_SUBS = []   # (s,e) spans where on-screen text replaces subtitles

# ---------------- text helpers ----------------
def mixed(words, size, colors, track=0):
    """Render words with Telugu/Latin fonts side by side. colors: list per word."""
    gap = size * 0.26
    ims = []
    for w, col in zip(words, colors):
        f = F(TEL if is_tel(w) else LAT, size)
        bb = f.getbbox(w); im = Image.new('RGBA', (bb[2] - bb[0] + 8, int(size * 1.55)), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4 - bb[0], int(size * 0.2)), w, font=f, fill=col)
        ims.append(im)
    tw = int(sum(i.width for i in ims) + gap * (len(ims) - 1)); th = max(i.height for i in ims)
    out = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); x = 0
    for i in ims: out.alpha_composite(i, (int(x), 0)); x += i.width + gap
    return out

def plain(s, size, fill=(255, 255, 255, 255), path=None):
    """Latin text with emoji support (emoji drawn via the repo helper)."""
    parts = re.split(r'([\U0001F300-\U0001FAFF☀-➿])', s)
    ims = []
    for p in parts:
        if not p: continue
        if re.match(r'[\U0001F300-\U0001FAFF☀-➿]', p):
            e = emoji(p, int(size * 0.95)); ims.append(('e', e))
        elif p.strip():
            f = F(path or LAT, size); bb = f.getbbox(p.strip())
            im = Image.new('RGBA', (bb[2] - bb[0] + 10, int(size * 1.3)), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((5 - bb[0], int(size * 0.12)), p.strip(), font=f, fill=fill); ims.append(('t', im))
    gap = size * 0.22; tw = int(sum(i.width for _, i in ims) + gap * (len(ims) - 1)); th = max(i.height for _, i in ims)
    out = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); x = 0
    for k, i in ims:
        out.alpha_composite(i if k == 't' else i.convert('RGBA'), (int(x), (th - i.height) // 2)); x += i.width + gap
    return out

def extrude(im, depth, side=(120, 70, 0)):
    """Fake 3D extrusion: stacked darker copies down-right, then the face on top."""
    a = im.split()[3]; pad = depth + 30
    out = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', out.size, (0, 0, 0, 0)); blk = Image.new('RGBA', im.size, (0, 0, 0, 150)); blk.putalpha(a.point(lambda v: v * 150 // 255))
    sh.paste(blk, (pad + depth + 10, pad + depth + 18), blk); out = Image.alpha_composite(out, sh.filter(ImageFilter.GaussianBlur(14)))
    for k in range(depth, 0, -1):
        f = 0.55 + 0.45 * (1 - k / depth)
        lay = Image.new('RGBA', im.size, tuple(int(v * f) for v in side) + (255,)); lay.putalpha(a)
        out.alpha_composite(lay, (pad + int(k * 0.55), pad + k))
    out.alpha_composite(im, (pad, pad))
    return out

def tilt(rgba, ry, rx):
    """Perspective tilt of an RGBA numpy image (degrees around y and x)."""
    h, w = rgba.shape[:2]; f = w * 1.6
    pts = np.float32([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]])
    a, b = math.radians(ry), math.radians(rx)
    Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    p = pts @ (Ry @ Rx).T; p[:, 2] += f
    dst = np.float32([[x * f / z + w / 2, y * f / z + h / 2] for x, y, z in p])
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), dst)
    return cv2.warpPerspective(rgba, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

_cache = {}
def text3d_img(key, d):
    if key in _cache: return _cache[key]
    ims = []
    for i, ln in enumerate(d['lines']):
        col = ACC + (255,) if d.get('accent_line') == i else (255, 255, 255, 255)
        if (len(d['lines']) == 1 and d.get('pos') == 'top') or d.get('gold'): col = ACC + (255,)
        ims.append(plain(ln, d['size'], col, path=os.path.join(ROOT, 'fonts', 'Anton-Regular.ttf') if d['pos'] == 'top' else None))
    if d.get('sub'): ims.append(plain(d['sub'], int(d['size'] * 0.2), (255, 255, 255, 235)))
    tw = max(i.width for i in ims); th = sum(i.height for i in ims) - int(d['size'] * 0.08) * (len(ims) - 1)
    im = Image.new('RGBA', (tw, th), (0, 0, 0, 0)); y = 0
    for i in ims: im.alpha_composite(i, ((tw - i.width) // 2 if d['pos'] == 'top' else 0, y)); y += i.height - int(d['size'] * 0.08)
    side = (150, 92, 10) if d['pos'] == 'top' else (70, 70, 80)
    if d['pos'] != 'top':   # glass plate behind left chips
        pl = Image.new('RGBA', (im.width + 56, im.height + 30), (0, 0, 0, 0))
        ImageDraw.Draw(pl).rounded_rectangle([0, 0, pl.width - 1, pl.height - 1], 26, fill=(18, 18, 24, 175), outline=(255, 255, 255, 70), width=2)
        ImageDraw.Draw(pl).rounded_rectangle([0, 10, 8, pl.height - 11], 4, fill=ACC + (255,))
        pl.alpha_composite(im, (32, 15)); im = pl; side = (10, 10, 14)
    out = to_np(extrude(im, 16 if d['pos'] == 'top' else 10, side))
    _cache[key] = out
    return out

def to_np(im): return np.asarray(im.convert('RGBA'), dtype=np.float32) / 255.0

def draw3d(c, k, d, t):
    lt = t - d['s']; dur = d['e'] - d['s']
    if lt < 0 or lt > dur: return
    base = text3d_img(k, d)
    kin = ease_back(lt / 0.38); al = clamp(lt / 0.12) * clamp((dur - lt) / 0.18)
    ry = (1 - ease_out(lt / 0.5)) * -38 + math.sin(t * 1.3 + k) * 7
    rx = (1 - ease_out(lt / 0.5)) * 18 + math.sin(t * 0.9 + k * 2) * 4
    img = tilt(base, ry, rx)
    s = 0.55 + 0.45 * kin
    bob = math.sin(t * 1.7 + k) * 7
    hh, ww = img.shape[:2]
    if d['pos'] == 'top':
        s *= min(1.0, W * 0.94 / ww)
        cy = 175 + hh * s / 2
        cx = W / 2
    else:
        s *= min(1.0, (c.fx - c.fw * 0.75 - 30) / (ww * 0.9))
        row = d.get('row', 0); cx = 36 + ww * s / 2
        cy = 470 + row * (hh * 0.98) * s + (0 if 'row' in d else 60)
    im = img
    if abs(s - 1) > 0.01: im = cv2.resize(img, (max(1, int(ww * s)), max(1, int(hh * s))), interpolation=cv2.INTER_AREA)
    comp(c, im, cx - im.shape[1] / 2, cy + bob - im.shape[0] / 2, al, behind=d.get('behind', False), guard=d['pos'] != 'top' and not d.get('behind', False))

def reach_card(c, d, t):
    lt = t - d['s']; dur = d['e'] - d['s']
    if lt < 0 or lt > dur: return
    if 'img' not in d:
        cw, ch = 330, 250
        im = Image.new('RGBA', (cw, ch), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
        g.rounded_rectangle([0, 0, cw - 1, ch - 1], 34, fill=(255, 255, 255, 236))
        # instagram-like gradient glyph
        ic = np.zeros((84, 84, 4), np.uint8); yy, xx = np.mgrid[0:84, 0:84]; u = (xx + (83 - yy)) / 166
        ic[..., 0] = (254 * (1 - u) + 131 * u); ic[..., 1] = (190 * (1 - u) + 58 * u); ic[..., 2] = (60 * (1 - u) + 180 * u); ic[..., 3] = 255
        ici = Image.fromarray(ic, 'RGBA'); mk = Image.new('L', (84, 84), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, 83, 83], 22, fill=255); ici.putalpha(mk)
        gi = ImageDraw.Draw(ici); gi.rounded_rectangle([16, 16, 67, 67], 15, outline='white', width=6); gi.ellipse([29, 29, 54, 54], outline='white', width=6); gi.ellipse([56, 22, 62, 28], fill='white')
        im.alpha_composite(ici, (28, 28))
        g.text((126, 30), 'Organic', font=F(LAT, 44), fill=(20, 20, 24, 255)); g.text((126, 76), 'reach', font=F(LAT, 38), fill=(120, 120, 128, 255))
        d['img'] = im; d['bar'] = (28, 150, cw - 56, 26)
    im = d['img'].copy(); g = ImageDraw.Draw(im); x, y, bw, bh = d['bar']
    g.rounded_rectangle([x, y, x + bw, y + bh], bh // 2, fill=(232, 232, 236, 255))
    k = ease_out((t - d['hi']) / 0.6); full = ease_out(lt / 0.5)
    frac = 0.92 * full * (1 - k) + 0.18 * k
    g.rounded_rectangle([x, y, x + max(bh, int(bw * frac)), y + bh], bh // 2, fill=(240, 70, 90, 255) if k > 0.5 else (60, 140, 255, 255))
    g.text((x, y + 34), 'Followers only' if k > 0.5 else 'Your post', font=F(LAT, 36), fill=(40, 40, 46, 255))
    q = ease_back(lt / 0.35); al = clamp(lt / 0.1) * clamp((dur - lt) / 0.18)
    sc = (0.6 + 0.4 * q) * 0.95
    arr = to_np(fx.shadowed(im, 16, 10, 110))
    arr = tilt(arr, math.sin(t * 1.2) * 6 - 10 * (1 - ease_out(lt / 0.5)), math.sin(t) * 3)
    arr = cv2.resize(arr, (int(arr.shape[1] * sc), int(arr.shape[0] * sc)))
    cx = 24 + arr.shape[1] / 2; cy = c.fy - c.fw * 1.05 + math.sin(t * 1.6) * 6
    comp(c, arr, cx - arr.shape[1] / 2, cy - arr.shape[0] / 2, al, guard=True)

def sponsored(c, d, t):
    lt = t - d['s']; dur = d['e'] - d['s']
    if lt < 0 or lt > dur: return
    if 'img' not in d:
        txt = plain('Sponsored', 46, (255, 255, 255, 255))
        im = Image.new('RGBA', (txt.width + 110, 92), (0, 0, 0, 0)); g = ImageDraw.Draw(im)
        g.rounded_rectangle([0, 0, im.width - 1, 91], 46, fill=(24, 119, 242, 240))
        g.ellipse([22, 24, 66, 68], fill=(255, 255, 255, 255)); g.line([(33, 47), (41, 56), (56, 36)], fill=(24, 119, 242, 255), width=6)
        im.alpha_composite(txt, (78, (92 - txt.height) // 2)); d['img'] = to_np(fx.shadowed(im, 14, 8, 100))
    q = ease_back(lt / 0.3); al = clamp(lt / 0.08) * clamp((dur - lt) / 0.15)
    a = d['img']; sc = 0.5 + 0.5 * q; a = cv2.resize(a, (int(a.shape[1] * sc), int(a.shape[0] * sc)))
    cx = W / 2; cy = 300
    comp(c, a, cx - a.shape[1] / 2, cy - a.shape[0] / 2 + math.sin(t * 2) * 5, al, guard=True)

# ---------------- subtitles ----------------
def build_chunks():
    lines = {}
    for w in WORDS: lines.setdefault(w['line'], []).append(w)
    chunks = []
    for li, ws in sorted(lines.items()):
        cur = []
        for w in ws:
            cand = cur + [w]
            width = mixed([x['w'] for x in cand], 64, [(255, 255, 255, 255)] * len(cand)).width
            if cur and (width > 800 or len(cand) > 4): chunks.append(cur); cur = [w]
            else: cur = cand
        if cur: chunks.append(cur)
    out = []
    for i, ch in enumerate(chunks):
        s = ch[0]['s']; e = ch[-1]['e'] + 0.12
        if i + 1 < len(chunks): e = min(max(e, chunks[i + 1][0]['s'] - 0.02 if chunks[i + 1][0]['s'] - ch[-1]['e'] < 0.35 else e), chunks[i + 1][0]['s'])
        out.append(dict(words=ch, s=s - 0.03, e=e))
    return out
CHUNKS = None
_sub_cache = {}
def subtitles(c, t):
    if any(a <= t < b for a, b in HIDE_SUBS): return
    ch = next((x for x in CHUNKS if x['s'] <= t < x['e']), None)
    if not ch: return
    cur = max([i for i, w in enumerate(ch['words']) if w['s'] <= t + 0.03] or [0])
    key = (id(ch), cur)
    if key not in _sub_cache:
        ws = [re.sub(r'[,.?!]+$', '', w['w']) for w in ch['words']]
        cols = [ACC + (255,) if i == cur else (255, 255, 255, 255) for i in range(len(ws))]
        txt = mixed(ws, 64, cols)
        pl = Image.new('RGBA', (txt.width + 64, txt.height + 6), (0, 0, 0, 0))
        ImageDraw.Draw(pl).rounded_rectangle([0, 0, pl.width - 1, pl.height - 1], 30, fill=(12, 12, 16, 150))
        pl.alpha_composite(txt, (32, 3))
        _sub_cache[key] = to_np(pl)
    a = _sub_cache[key]
    lt = t - ch['s']; k = ease_out(lt / 0.12)
    y = SUB_Y + (1 - k) * 18
    comp(c, a, W / 2 - a.shape[1] / 2 - 10, y - a.shape[0] / 2, clamp(lt / 0.08))
SUB_Y = 1335

# ---------------- camera ----------------
def shot_at(t):
    cur = SHOTS[0]; nxt_t = 1e9
    for i, s in enumerate(SHOTS):
        if s[0] <= t: cur = s; nxt_t = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else T['end'] + 1
    return cur, nxt_t

def apply_camera(c, t):
    if t >= at('but') - 0.05: return   # no camera zoom after the opening
    (s0, z0, z1, punch), s1 = shot_at(t)
    p = clamp((t - s0) / max(0.1, s1 - s0)); z = z0 + (z1 - z0) * ease_inout(p)
    if punch: z = 1 + (z - 1) * ease_out((t - s0) / 0.14)
    if z <= 1.002: return
    fx.face_cam(c, z, 0.40)

def toggles_front(c, e):
    """Repo toggles card, drawn smaller, in front of the hair and fully above the forehead."""
    orig = fx.place
    def pl(c_, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0, behind=False, guard=False):
        s_ = scale * 0.8
        orig(c_, im, cx, 140 + im.height * 0.8 / 2, s_, rot, alpha, False, False)
    fx.place = pl
    try: fx.EFFECTS['apple-toggles'][0](c, e)
    finally: fx.place = orig

# ---------------- main loop ----------------
def main():
    global CHUNKS
    out = sys.argv[1]; stills = None
    if '--still' in sys.argv: stills = [float(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')]
    CHUNKS = build_chunks()
    _, fps, dur, sw, sh = fx.probe(SRC)
    aw, ah = 540, 960
    cache = os.path.join(HERE, 'track.npz')
    if os.path.exists(cache):
        z = np.load(cache); masks = z['m']; sm = z['f']
    else:
        print('tracking...', flush=True)
        trk = fx.Tracker(aw, ah); ms, faces = [], []
        for i, fr_ in enumerate(fx.read_frames(SRC, aw, ah, '30')):
            m, f = trk(fr_, int(i / fps * 1000)); ms.append(m); faces.append(f)
        masks = np.stack(ms); sm = fx.smooth(faces, fps); np.savez_compressed(cache, m=masks, f=sm)
    fxs = [fx.Fx(dict(d), fps) for d in FX]
    for f_ in fxs: f_.name = fx.ALIASES.get(f_.name, f_.name)
    sidx = sorted({int(round(s * fps)) for s in stills}) if stills else None
    enc = None
    if not stills:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-',
                                '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-profile:v', 'high', out], stdin=subprocess.PIPE)
    sc = W / aw
    for i, frame in enumerate(fx.read_frames(SRC, W, H, '30')):
        t = i / fps
        if sidx is not None and i not in sidx:
            if i > sidx[-1]: break
            continue
        c = fx.Ctx(); c.W, c.H, c.t, c.fps = W, H, t, fps
        img = frame.astype(np.float32) / 255.0
        m = cv2.resize(masks[min(i, len(masks) - 1)], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        # cinematic depth: soft background blur, feathered mask, subject untouched
        mf = cv2.GaussianBlur(np.clip(m * 1.25, 0, 1), (0, 0), 6)[..., None]
        bg = cv2.GaussianBlur(img, (0, 0), 4.5)
        img = img * mf + bg * (1 - mf)
        c.img, c.m = img, m
        fx_, fy_, fw_ = sm[min(i, len(sm) - 1)]; c.fx, c.fy, c.fw = fx_ * sc, fy_ * sc, max(fw_ * sc, W * 0.05)
        apply_camera(c, t)
        for f_ in fxs:
            if f_.start <= t < f_.end:
                c.lt = t - f_.start; (toggles_front if f_.name == 'apple-toggles' else fx.EFFECTS[f_.name][0])(c, f_)
        for d in CARDS: reach_card(c, d, t)
        sponsored(c, SPONSORED, t)
        for k, d in enumerate(TXT3D): draw3d(c, k, d, t)
        fx.vignette(c, 0.22)
        subtitles(c, t)
        fr = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if stills is not None:
            p = out.replace('.png', f'_{t:05.2f}.png'); cv2.imwrite(p, cv2.cvtColor(fr, cv2.COLOR_RGB2BGR)); print('saved', p)
        else:
            enc.stdin.write(fr.tobytes())
            if i % 150 == 0: print(f'{t:5.1f}/{dur:.1f}s', flush=True)
    if enc: enc.stdin.close(); enc.wait(); print('done', out)
    json.dump({'T': T, 'shots': SHOTS, 'fx': FX, 'txt3d': [{k: v for k, v in d.items() if k != 'img'} for d in TXT3D],
               'chunks': [[w['w'] for w in ch['words']] + [ch['s'], ch['e']] for ch in CHUNKS]},
              open(os.path.join(HERE, 'plan_out.json'), 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
