#!/usr/bin/env python3
"""Reel 0749 (Jyo.analytics, Meta Ads targeting) — picture pass.

python3 reel.py                 -> build/picture.mp4 (no audio)
python3 reel.py --still 1.8,6.6 -> build/still_<t>.png check frames

Per frame: dress recolour (magenta -> soft light green), grade + sharpen, face-aware virtual camera with a
"full" and a "lower" layout (face moves down to free the top for graphics), word-timed Telugu captions,
motion graphics and stickers. Times below are seconds of the source (the video is not re-timed)."""
import argparse, math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(HERE, 'source.mp4')
B = os.path.join(HERE, 'build'); os.makedirs(B, exist_ok=True)
W, H, FPS = 1080, 1920, 30
T_END = 45.1
FREEZE_AT = 43.85
LANG = os.environ.get('REEL_LANG', 'te')   # 'en' = English subtitles and on-screen text (audio unchanged)


def tr(te, en): return en if LANG == 'en' else te                      # freeze-frame on the smile under the CTA

# ---------------------------------------------------------------- palette / fonts
INK = (18, 26, 22); WHITE = (255, 255, 255); YEL = (255, 212, 40); MINT = (150, 232, 160)
GREEN = (40, 190, 100); RED = (240, 70, 70); BLUE = (8, 102, 255); DIM = (150, 160, 155)
FT = {w: os.path.join(HERE, 'fonts', f'baloo-tammudu-2-telugu-{w}-normal.ttf') for w in (700, 800)}
FL = {w: os.path.join(HERE, 'fonts', f'baloo-tammudu-2-latin-{w}-normal.ttf') for w in (700, 800)}
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
_fc = {}


def fnt(path, size):
    k = (path, size)
    if k not in _fc: _fc[k] = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
    return _fc[k]


def is_te(ch): return 'ఀ' <= ch <= '౿' or ch in '‌‍'


def runs(s):
    out = []
    for ch in s:
        te = is_te(ch) or (ch == ' ' and out and out[-1][0])
        if out and out[-1][0] == te: out[-1][1] += ch
        else: out.append([te, ch])
    return out


def text_w(s, size, w=800):
    return sum(fnt(FT[w] if te else FL[w], size).getlength(r) for te, r in runs(s))


def text_img(s, size, fill=WHITE, w=800):
    """Mixed Telugu/Latin line as a tight RGBA image (baseline-aligned runs)."""
    asc = int(size * 1.25); hgt = int(size * 1.75)
    tw = int(math.ceil(text_w(s, size, w))) + 4
    im = Image.new('RGBA', (tw, hgt), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 2
    for te, r in runs(s):
        f = fnt(FT[w] if te else FL[w], size)
        d.text((x, asc), r, font=f, fill=tuple(fill) + (255,), anchor='ls'); x += f.getlength(r)
    return im


def emoji(e, size):
    f = fnt(EMOJI, 109)
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), e, font=f, embedded_color=True, anchor='mm')
    bb = im.getbbox(); im = im.crop(bb) if bb else im
    s = size / max(im.size)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)


def rrect(w, h, r, fill, outline=None, width=0):
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, int(w) - 1, int(h) - 1], int(r), fill=fill, outline=outline, width=width)
    return im


def shadowed(im, blur=16, dy=8, alpha=90):
    pad = blur * 2 + abs(dy)
    out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(a)
    out.paste(sh, (pad, pad + dy), sh); out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad)); return out


def hstack(items, gap=14, valign='center'):
    """items: list of RGBA images -> one row."""
    w = sum(i.width for i in items) + gap * (len(items) - 1); h = max(i.height for i in items)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); x = 0
    for i in items:
        out.alpha_composite(i, (x, (h - i.height) // 2)); x += i.width + gap
    return out


def tight(im):
    bb = im.getbbox(); return im.crop(bb) if bb else im


def card(content, pad=(34, 22), r=30, fill=(255, 255, 255, 245), bar=None, shadow=True):
    w, h = content.width + 2 * pad[0] + (12 if bar else 0), content.height + 2 * pad[1]
    c = rrect(w, h, r, fill)
    if bar: ImageDraw.Draw(c).rounded_rectangle([14, 16, 21, h - 17], 4, fill=bar)
    c.alpha_composite(content, (pad[0] + (12 if bar else 0), pad[1]))
    return shadowed(c) if shadow else c


def label(s, size, fill=INK, w=800): return tight(text_img(s, size, fill, w))


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def e_inout(x): x = clamp(x); return 3 * x * x - 2 * x ** 3
def e_back(x): x = clamp(x); s = 1.9; x -= 1; return x * x * ((s + 1) * x + s) + 1


# ---------------------------------------------------------------- compositing on a float frame
def comp(img, layer, x, y, alpha=1.0):
    L = np.asarray(layer, dtype=np.float32) / 255.0 if isinstance(layer, Image.Image) else layer
    h, w = L.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0.002: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; a = L[..., 3:4] * alpha
    dst = img[y0:y1, x0:x1]; dst[:] = dst * (1 - a) + L[..., :3] * a


def place(img, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.002: return
    if abs(scale - 1) > 0.004:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if abs(rot) > 0.05: im = im.rotate(rot, Image.BICUBIC, expand=True)
    comp(img, im, cx - im.width / 2, cy - im.height / 2, alpha)


def show(img, im, t, t0, t1, cx, cy, kind='pop', rot=0.0, din=0.28, dout=0.18):
    """Element with an entrance on t0 and a quicker exit ending at t1."""
    if t < t0 or t >= t1: return
    pin = clamp((t - t0) / din); pout = clamp((t1 - t) / dout)
    a = min(e_out(pin) if kind != 'cut' else 1, pout)
    sc, dx, dy = 1.0, 0, 0
    if kind == 'pop': sc = 0.55 + 0.45 * e_back(pin)
    elif kind == 'up': dy = 50 * (1 - e_out(pin))
    elif kind == 'down': dy = -50 * (1 - e_out(pin))
    elif kind == 'left': dx = 140 * (1 - e_out(pin))
    elif kind == 'right': dx = -140 * (1 - e_out(pin))
    elif kind == 'stamp': sc = 1 + 0.9 * (1 - e_out(pin * 1.6))
    dy += 28 * (1 - pout)
    place(img, im, cx + dx, cy + dy, sc, rot, a)


# ---------------------------------------------------------------- captions (actual speech, corrected spelling)
# word, start; style: k = keyword (yellow), g = good (mint), r = bad (red)
CAP = [
    [('So,', 3.67), ('మీ', 3.99), ('ad', 4.53, 'k'), ('ని', 4.77), ('అందరికీ', 5.03, 'k'), ('చూపిస్తే,', 5.49), 7.62 - 1.6],
    [('మీ', 6.09), ('money', 6.43, 'k'), ('waste', 6.65, 'r'), ('అవుతుంది!', 6.87), 7.75],
    [('ఎందుకంటే', 7.91), ('అందరూ', 8.41, 'k'), ('మీ', 8.83), ('దగ్గర', 8.93), ('కొనరు!', 9.13, 'r'), 9.75],
    [('Meta', 9.83, 'k'), ('Ads', 10.15, 'k'), ('లో', 10.27), ('మీ', 10.57), ('ad', 10.85), ('ఎవరికి', 11.05), ('చూపించాలో', 11.61), 12.18],
    [('మీరే', 12.21, 'k'), ('choose', 12.73, 'g'), ('చేయొచ్చు!', 12.93), 13.85],
    [('దానికి', 13.95), ('3', 14.57, 'k'), ('questions', 14.73, 'k'), ('అడగండి', 15.11), 15.85],
    [('First,', 15.90, 'k'), ('మీ', 16.38), ('customers', 16.70, 'k'), ('ఎక్కడ', 16.96), ('ఉంటారు?', 17.68), 18.12],
    [('మీకు', 18.16), ('shop', 18.66, 'k'), ('ఉంటే,', 18.82), 19.26],
    [('shop', 19.28), ('చుట్టూ', 19.50), ('3', 20.00, 'k'), ('నుంచి', 20.24), ('5', 20.70, 'k'), ('km', 20.82, 'k'), ('చాలు!', 21.12), 21.9],
    [('రెండు,', 22.00, 'k'), ('వాళ్ళ', 22.38), ('age', 22.72, 'k'), ('ఎంత?', 22.92), 23.28],
    [('మూడు,', 23.30, 'k'), ('వాళ్ళకి', 23.82), ('ఏం', 24.16), ('ఇష్టం?', 24.28, 'k'), 24.68],
    [('For', 24.71), ('example,', 25.03, 'k'), 25.6],
    [('మీకు', 25.65), ('ఒక', 26.02), ('gym', 26.14, 'k'), ('ఉంది', 26.51), ('అనుకోండి.', 26.75), 27.35],
    [('చుట్టూ', 27.43), ('3', 27.99, 'k'), ('km', 28.19, 'k'), ('లో', 28.65), ('ఉండే,', 29.13), 29.35],
    [('20', 29.37, 'k'), ('నుంచి', 29.85), ('40', 30.47, 'k'), ('age', 30.63, 'k'), ('ఉన్న,', 31.05), 31.74],
    [('fitness', 31.77, 'k'), ('అంటే', 32.29), ('ఇష్టం', 32.47), ('ఉన్న', 32.85), ('వాళ్ళకి', 33.13), 33.39],
    [('మాత్రమే', 33.41, 'k'), ('మీ', 33.81), ('ad', 34.07), ('చూపించాలి!', 34.29), 34.95],
    [('అప్పుడు', 34.99), ('మీ', 35.69), ('money', 35.99, 'k'), 36.13],
    [('సరైన', 36.15, 'g'), ('వాళ్ళకే', 36.73, 'g'), ('వెళ్తుంది!', 37.15), 37.95],
    [('గుర్తుపెట్టుకోండి,', 38.08, 'k'), 38.98],
]
CAP[0][-1] = 6.05
CAP_Y = 1395
COL = {None: WHITE, 'k': YEL, 'g': MINT, 'r': (255, 110, 110)}
_capc = {}


def caption_img(pi, active):
    k = (pi, active)
    if k in _capc: return _capc[k]
    words = CAP[pi][:-1]; size = 66; maxw = 900
    lines, cur = [], []
    for j, wd in enumerate(words):
        test = ' '.join(x[0] for _, x in cur + [(j, wd)])
        if cur and text_w(test, size) > maxw: lines.append(cur); cur = []
        cur.append((j, wd))
    lines.append(cur)
    rows = []
    for ln in lines:
        parts = []
        for j, wd in ln:
            st = wd[2] if len(wd) > 2 else None
            if j > active: col, a = WHITE, 0.45
            elif j == active: col, a = (COL[st] if st else YEL), 1.0
            else: col, a = COL[st], 1.0
            im = text_img(wd[0], size, col)
            if a < 1: im.putalpha(im.split()[3].point(lambda v: int(v * a)))
            parts.append(im)
        rows.append(hstack(parts, gap=int(size * 0.26)))
    lh = int(size * 1.18)
    body = Image.new('RGBA', (max(r.width for r in rows), lh * len(rows)), (0, 0, 0, 0))
    for i, r in enumerate(rows): body.alpha_composite(r, ((body.width - r.width) // 2, i * lh + (lh - r.height) // 2))
    plate = rrect(body.width + 56, body.height + 26, 28, (12, 20, 16, 170))
    plate.alpha_composite(body, (28, 13 - int(size * 0.02)))
    _capc[k] = plate
    return plate


def draw_captions(img, t):
    for pi, ph in enumerate(CAP):
        words, end = ph[:-1], ph[-1]
        if words[0][1] <= t < end:
            active = max(j for j, w in enumerate(words) if w[1] <= t)
            im = caption_img(pi, active)
            p = clamp((t - words[0][1]) / 0.15)
            place(img, im, W / 2, CAP_Y + 14 * (1 - e_out(p)), 1.0, 0, e_out(p) * clamp((end - t) / 0.08))
            # little pop on the active word: handled by colour; keep the plate steady (readability)
            return


# English subtitles: (start, end, text). Times are the Telugu phrase's own start/end, so each line is on screen
# exactly while that phrase is spoken. {word|t|style} = the word lights up (k yellow, g mint, r red) at second t,
# when the matching Telugu word is said.
CAP_EN = [
    (3.67, 6.05, "So if you show your {ad|4.53|k} to {everyone,|5.03|k}"),
    (6.09, 7.75, "you're just {wasting|6.65|r} your {money!|6.43|k}"),
    (7.91, 9.75, "Because not {everyone|8.41|k} is going to {buy|9.13|r} from you!"),
    (9.83, 12.18, "With {Meta|9.83|k} {Ads,|10.15|k} who sees your ad..."),
    (12.21, 13.85, "{you|12.21|k} get to {choose!|12.73|g}"),
    (13.95, 15.85, "For that, ask {3|14.57|k} {questions.|14.73|k}"),
    (15.90, 18.12, "{First,|15.90|k} where do your {customers|16.70|k} live?"),
    (18.16, 19.26, "If you have a {shop,|18.66|k}"),
    (19.28, 21.90, "just {3|20.00|k} to {5|20.70|k} {km|20.82|k} around it is enough!"),
    (22.00, 23.28, "{Second,|22.00|k} how {old|22.72|k} are they?"),
    (23.30, 24.68, "{Third,|23.30|k} what do they {love?|24.28|k}"),
    (24.71, 25.60, "For {example,|25.03|k}"),
    (25.65, 27.35, "say you own a {gym.|26.14|k}"),
    (27.43, 29.35, "People within {3|27.99|k} {km|28.19|k} of it,"),
    (29.37, 31.74, "aged {20|29.37|k} to {40,|30.47|k}"),
    (31.77, 33.39, "who are into {fitness...|31.77|k}"),
    (33.41, 34.95, "show your ad {only|33.41|k} to them!"),
    (34.99, 36.13, "That way, your {money|35.99|k}"),
    (36.15, 37.95, "goes to the {right|36.15|g} {people!|36.73|g}"),
]
_cape = {}


def parse_en(text):
    out = []
    for tok in text.split(' '):
        if tok.startswith('{'):
            w, t, st = tok[1:-1].split('|'); out.append((w, float(t), st))
        else: out.append((tok, None, None))
    return out


def caption_img_en(pi, t):
    words = parse_en(CAP_EN[pi][2]); lit = tuple(w[1] is not None and t >= w[1] for w in words)
    k = (pi, lit)
    if k in _cape: return _cape[k]
    size = 70; maxw = 900; lines, cur = [], []
    for j, wd in enumerate(words):
        test = ' '.join(x[0] for _, x in cur + [(j, wd)])
        if cur and text_w(test, size) > maxw: lines.append(cur); cur = []
        cur.append((j, wd))
    if len(lines) == 1 and len(cur) == 1 and len(lines[0]) > 2: cur.insert(0, lines[0].pop())  # no lone last word
    lines.append(cur)
    rows = [hstack([text_img(wd[0], size, COL[wd[2]] if lit[j] else WHITE) for j, wd in ln], gap=int(size * 0.27)) for ln in lines]
    lh = int(size * 1.12)
    body = Image.new('RGBA', (max(r.width for r in rows), lh * len(rows)), (0, 0, 0, 0))
    for i, r in enumerate(rows): body.alpha_composite(r, ((body.width - r.width) // 2, i * lh + (lh - r.height) // 2))
    plate = rrect(body.width + 56, body.height + 26, 28, (12, 20, 16, 170))
    plate.alpha_composite(body, (28, 13)); _cape[k] = plate
    return plate


def draw_captions_en(img, t):
    for pi, (t0, t1, _) in enumerate(CAP_EN):
        if t0 <= t < t1:
            p = clamp((t - t0) / 0.15)
            place(img, caption_img_en(pi, t), W / 2, CAP_Y + 14 * (1 - e_out(p)), 1.0, 0, e_out(p) * clamp((t1 - t) / 0.08))
            return


# ---------------------------------------------------------------- virtual camera / layout
# (t, z0, z1, layout, transition seconds) — z eases z0->z1 across the segment; layout 0 = full, 1 = lower
SEG = [
    (0.00, 1.00, 1.04, 0, 0), (1.56, 1.16, 1.19, 0, 0.12), (3.67, 1.00, 1.05, 0, 0),
    (6.40, 1.20, 1.22, 0, 0.15), (7.88, 1.08, 1.10, 0, 0),
    (9.75, 1.00, 1.03, 1, 0.42), (15.85, 1.03, 1.06, 1, 0.3), (22.0, 1.06, 1.08, 1, 0.3),
    (24.68, 1.12, 1.15, 0, 0.38), (27.22, 1.00, 1.04, 1, 0.42),
    (33.38, 1.00, 1.05, 0, 0.38), (34.97, 1.12, 1.14, 0, 0),
    (38.02, 1.00, 1.20, 0, 0), (39.00, 1.08, 1.09, 0, 0), (40.62, 1.18, 1.21, 0, 0.12),
    (42.95, 1.00, 1.00, 0, 0.45),
]
LOWER_S, LOWER_FACE_Y, FULL_FACE_Y = 0.74, 1010, 700


def seg_state(t):
    i = max(k for k, s in enumerate(SEG) if s[0] <= t)
    t0, z0, z1, L, tr = SEG[i]
    t1 = SEG[i + 1][0] if i + 1 < len(SEG) else T_END
    z = z0 + (z1 - z0) * clamp((t - t0) / max(0.01, t1 - t0))
    if tr > 0 and i > 0 and t - t0 < tr:
        pz, pl = seg_state(t0 - 1e-3); p = e_inout((t - t0) / tr)
        return pz + (z - pz) * p, pl + (L - pl) * p
    return z, float(L)


def transform(t, fx, fy):
    z, L = seg_state(t)
    s_f = z; bx_f = 540 - z * fx; by_f = FULL_FACE_Y - z * fy
    bx_f = clamp(bx_f, W - z * W, 0); by_f = clamp(by_f, H - z * H, 0)
    s_l = LOWER_S * z; bx_l = 540 - s_l * fx; by_l = LOWER_FACE_Y - s_l * fy
    s = s_f + (s_l - s_f) * L; bx = bx_f + (bx_l - bx_f) * L; by = by_f + (by_l - by_f) * L
    return s, bx, by, L


_bgcache = {}


def background(frame_small):
    b = cv2.GaussianBlur(frame_small, (0, 0), 3)
    b = cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    tint = np.float32([0.05, 0.16, 0.13])
    b = b * 0.35 + tint * 0.65
    if 'vig' not in _bgcache:
        yy, xx = np.mgrid[0:H, 0:W]; d = ((xx - W / 2) / W) ** 2 + ((yy - H * 0.4) / H) ** 2
        _bgcache['vig'] = (1 - np.clip(d * 1.4, 0, 0.6))[..., None].astype(np.float32)
    return b * _bgcache['vig']


def rounded_mask(x0, y0, x1, y1, r):
    m = np.zeros((H, W), np.float32)
    X0, Y0, X1, Y1 = int(x0), int(y0), int(x1), int(y1); r = int(r)
    cv2.rectangle(m, (X0 + r, Y0), (X1 - r, Y1), 1, -1); cv2.rectangle(m, (X0, Y0 + r), (X1, Y1 - r), 1, -1)
    for cx, cy in ((X0 + r, Y0 + r), (X1 - r, Y0 + r), (X0 + r, Y1 - r), (X1 - r, Y1 - r)):
        cv2.circle(m, (cx, cy), r, 1, -1, lineType=cv2.LINE_AA)
    return cv2.GaussianBlur(m, (3, 3), 0)


def apply_camera(src, t, fx, fy):
    s, bx, by, L = transform(t, fx, fy)
    M = np.float32([[s, 0, bx], [0, s, by]])
    if L < 0.01:
        return cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255.0
    vid = cv2.warpAffine(src, M, (W, H), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32) / 255.0
    bg = background(cv2.resize(src, (54, 96), interpolation=cv2.INTER_AREA))
    x0, y0, x1, y1 = bx, by, bx + s * src.shape[1], by + s * src.shape[0]
    m = rounded_mask(max(-60, x0), max(-60, y0), min(W + 60, x1), min(H + 60, y1), 46 * L)
    # soft shadow under the video card
    sh = np.zeros((H // 4, W // 4), np.float32)
    cv2.rectangle(sh, (int(x0 / 4), int(y0 / 4 + 4)), (int(x1 / 4), int(y1 / 4 + 4)), 1, -1)
    sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 7), (W, H))[..., None] * 0.55
    bg = bg * (1 - sh)
    out = bg * (1 - m[..., None]) + vid * m[..., None]
    if L < 0.999:  # during the transition the full frame and the card blend through the layout factor
        pass
    return out


# ---------------------------------------------------------------- image treatment
def make_grade_lut():
    x = np.arange(256) / 255.0
    y = x + 0.06 * np.sin(2 * np.pi * x) * (x > 0) * -0.5  # gentle S-curve
    y = np.clip((y - 0.5) * 1.06 + 0.5 + 0.015, 0, 1)
    return (y * 255 + 0.5).astype(np.uint8)


GLUT = make_grade_lut()
LOOK = os.environ.get('REEL_LOOK', 'v1')   # 'dslr' = reference lime-green outfit + portrait depth of field
if LOOK == 'dslr':   # measured on the reference kurta: Lab median (75.8, -26.3, 54.4)
    DRESS_L_A, DRESS_L_B = 0.60, 51.0
    DRESS_AB = (-26.0, 54.0)
else:
    DRESS_L_A, DRESS_L_B = 0.55, 55.0      # new L = A*L + B  (lighter)
    DRESS_AB = (-19.0, 15.0)               # soft light green in Lab


def recolor_dress(rgb, face):
    """magenta dress -> soft elegant light green; skin, lips, nails, background untouched."""
    if os.environ.get('REEL_DRESS') == 'original': return rgb   # keep the real dress colour
    y0 = 860  # the dress lives below the chin; skip the top of the frame entirely
    roi = rgb[y0:]
    hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0].astype(np.float32), hsv[..., 1].astype(np.float32), hsv[..., 2].astype(np.float32)
    mh = np.clip((h - 138) / 8, 0, 1) * np.clip((176 - h) / 4, 0, 1)
    ms = np.clip((s - 55) / 40, 0, 1); mv = np.clip((v - 25) / 25, 0, 1)
    m = mh * ms * mv
    if face is not None:
        fx, fy, fw = face; yy, xx = np.ogrid[y0:rgb.shape[0], 0:rgb.shape[1]]
        e = ((xx - fx) / (fw * 0.75)) ** 2 + ((yy - fy) / (fw * 1.05)) ** 2
        m = m * np.clip(e - 0.8, 0, 1)
    m = cv2.GaussianBlur(m, (0, 0), 1.6)
    if m.max() < 0.01: return rgb
    lab = cv2.cvtColor(roi.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)
    L = lab[..., 0]
    chroma = np.sqrt(lab[..., 1] ** 2 + lab[..., 2] ** 2)
    k = np.clip(chroma / 75.0, 0.55, 1.15)
    new = np.empty_like(lab)
    new[..., 0] = np.clip(DRESS_L_A * L + DRESS_L_B, 0, 100)
    new[..., 1] = DRESS_AB[0] * k; new[..., 2] = DRESS_AB[1] * k
    rec = cv2.cvtColor(new, cv2.COLOR_LAB2RGB) * 255.0
    out = rgb.copy().astype(np.float32)
    out[y0:] = roi * (1 - m[..., None]) + rec * m[..., None]
    return np.clip(out, 0, 255).astype(np.uint8)


_disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)).astype(np.float32); _disk /= _disk.sum()


def portrait(rgb, m, face):
    """Lens-style background blur (no halo: the person is left out of the blur) + soft key light on the face."""
    m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    m = np.clip((m - 0.15) / 0.7, 0, 1)
    small = cv2.resize(rgb, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32)
    bw = 1 - cv2.resize(m, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    bw = cv2.erode(bw, np.ones((9, 9), np.uint8))          # keep the person's edge colours out of the blur
    num = cv2.filter2D(small * bw[..., None], -1, _disk); den = cv2.filter2D(bw, -1, _disk)[..., None]
    num = cv2.filter2D(num, -1, _disk); den = cv2.filter2D(den[..., 0], -1, _disk)[..., None]
    bg = num / np.maximum(den, 1e-3)
    bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_LINEAR) * 0.94   # background a touch darker: subject separation
    f = rgb.astype(np.float32)
    if face is not None:
        fx, fy, fw = face; yy, xx = np.ogrid[0:H, 0:W]
        d = ((xx - fx) / (fw * 1.25)) ** 2 + ((yy - fy) / (fw * 1.6)) ** 2
        key = 1 + 0.07 * np.exp(-d)[..., None] * m[..., None]
        f = np.clip(f * key, 0, 255)
    mm = m[..., None]
    return (f * mm + bg * (1 - mm)).astype(np.uint8), m


def treat(rgb, face, mask=None):
    if LOOK == 'dslr' and mask is not None:
        rgb = recolor_dress(rgb, face)
        rgb, m = portrait(rgb, mask, face)
        rgb = cv2.LUT(rgb, GLUT)
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[..., 1] = np.clip(hsv[..., 1] * 1.03, 0, 255)
        rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
        bl = cv2.GaussianBlur(rgb, (0, 0), 1.1)
        sharp = cv2.addWeighted(rgb, 1.35, bl, -0.35, 0)        # detail only on the person, not the bokeh
        mm = m[..., None]
        return (sharp * mm + rgb * (1 - mm)).astype(np.uint8)
    rgb = recolor_dress(rgb, face)
    rgb = cv2.LUT(rgb, GLUT)
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.05, 0, 255)
    rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
    bl = cv2.GaussianBlur(rgb, (0, 0), 1.3)
    return cv2.addWeighted(rgb, 1.45, bl, -0.45, 0)


# ---------------------------------------------------------------- graphics assets (built once)
A = {}


def assets():
    if A: return A
    A['uncle'] = emoji('👨‍🦲', 118)
    l1 = hstack([emoji('👨‍🦲', 84), label(tr('గుండు uncle ఏమన్నారో తెలుసా?', 'You know what Gundu Uncle says?'), 60, WHITE)], 16)
    A['hook1'] = card(l1, (30, 18), 28, (12, 20, 16, 215), shadow=False)
    t2 = label(tr('డబ్బులు ఎవరికీ ఊరికే రావు!', 'Nobody gets money for free!'), tr(72, 70), INK)
    A['hook2_text'] = t2
    A['money'] = emoji('💸', 120); A['cash'] = emoji('💰', 120); A['fire'] = emoji('🔥', 100)
    A['crowd'] = [emoji(e, 108) for e in ['🧑', '👩', '👨‍🦳', '👧', '🧔', '👵']]
    st = label('WASTE!', 96, RED); stc = rrect(st.width + 60, st.height + 40, 18, (255, 255, 255, 0), outline=RED + (255,), width=10)
    stc.alpha_composite(st, (30, 20)); A['stamp'] = stc
    A['nobuy'] = hstack([emoji('🛒', 96), emoji('❌', 70)], 0)
    A['nope'] = emoji('🙅‍♀️', 120)
    # Meta Ads card
    meta = hstack([emoji('📣', 84), label('Meta Ads', 92, BLUE)], 16)
    sub = hstack([emoji('🎯', 60), label('Audience Targeting', 58, (70, 80, 75), 700)], 12)
    col = Image.new('RGBA', (max(meta.width, sub.width), meta.height + sub.height + 14), (0, 0, 0, 0))
    col.alpha_composite(meta, (0, 0)); col.alpha_composite(sub, (0, meta.height + 14))
    A['meta'] = card(col, (48, 32), 38)
    A['choose_off'] = card(hstack([label(tr('మీరే choose చేయొచ్చు', 'You get to choose'), 60, INK)]), (38, 20), 40, (255, 255, 255, 235))
    A['choose_on'] = card(hstack([label(tr('మీరే choose చేయొచ్చు', 'You get to choose'), 60, INK), emoji('✅', 58)], 12), (38, 20), 40, MINT + (255,))
    A['cursor'] = emoji('👆', 86)
    # 3 questions
    three = rrect(150, 150, 75, YEL + (255,)); tl = label('3', 110, INK); three.alpha_composite(tl, ((150 - tl.width) // 2, (150 - tl.height) // 2 + 4))
    A['three'] = shadowed(three); A['questions'] = label('QUESTIONS', 74, WHITE)
    # question chips
    A['q'] = []
    for n, e in [('1', '📍'), ('2', '🎂'), ('3', '❤️')]:
        on = card(hstack([label(n, 54, INK), emoji(e, 62)], 10), (28, 14), 34, MINT + (255,), shadow=False)
        off = card(hstack([label(n, 54, (90, 100, 95)), emoji(e, 62)], 10), (28, 14), 34, (255, 255, 255, 120), shadow=False)
        A['q'].append((on, off))
    A['q1'] = card(hstack([emoji('📍', 58), label(tr('Customers ఎక్కడ ఉంటారు?', 'Where do your customers live?'), tr(62, 60), INK)], 12), (34, 20), 30, bar=GREEN)
    A['q2'] = card(hstack([emoji('🎂', 58), label(tr('వాళ్ళ age ఎంత?', 'How old are they?'), 66, INK)], 12), (34, 20), 30, bar=GREEN)
    A['q3'] = card(hstack([emoji('❤️', 54), label(tr('వాళ్ళకి ఏం ఇష్టం?', 'What do they love?'), 66, INK)], 12), (34, 20), 30, bar=GREEN)
    A['shop'] = emoji('🏪', 92); A['pin'] = emoji('📍', 70)
    A['km'] = card(label('3 – 5 km', 52, INK), (26, 10), 26, YEL + (255,), shadow=False)
    A['ages'] = [card(label(s, 50, INK), (24, 10), 26, (255, 255, 255, 240), shadow=False) for s in ['18–24', '25–34', '35–44', '45+']]
    A['likes'] = [card(hstack([emoji(e, 50), label(s, 48, INK)], 8), (24, 10), 26, (255, 255, 255, 240), shadow=False)
                  for e, s in [('💪', 'Fitness'), ('🍕', 'Food'), ('✈️', 'Travel')]]
    A['example'] = card(hstack([emoji('💡', 60), label('Example', 54, INK), label('·', 54, DIM), emoji('🏋️', 62), label('Gym', 58, INK)], 12), (34, 18), 34, bar=YEL)
    # targeting panel rows
    A['aud_title'] = hstack([emoji('🎯', 72), label(tr('మీ Audience', 'Your Audience'), 74, WHITE)], 14)
    rows = [('📍', 'Location', 'Gym + 3 km'), ('🎂', 'Age', '20 – 40'), ('💪', 'Interest', 'Fitness')]
    A['rows'] = []
    for e, k, v in rows:
        base = hstack([emoji(e, 60), label(k, 46, (95, 105, 100), 700), label(v, 62, INK)], 16)
        on = card(hstack([base, emoji('✅', 48)], 22), (30, 16), 26, (255, 255, 255, 248), bar=GREEN, shadow=False)
        A['rows'].append(on)
    A['target'] = emoji('🎯', 150); A['coin'] = emoji('💰', 92)
    A['right'] = card(hstack([emoji('✅', 50), label('Right people', 50, INK)], 10), (28, 14), 30, MINT + (255,))
    # final comparison
    mm = label(tr('ఎక్కువ మందికి', 'More people'), tr(78, 80), WHITE); A['many'] = rrect(mm.width + 60, mm.height + 32, 24, (12, 20, 16, 200)); A['many'].alpha_composite(mm, (30, 16)); A['x'] = emoji('❌', 70)
    A['right2'] = label(tr('సరైన వాళ్ళకి', 'Only the RIGHT people'), tr(86, 74), INK); A['tick'] = emoji('✅', 76)
    A['remember'] = card(hstack([emoji('📌', 48), label(tr('గుర్తుపెట్టుకోండి', 'Remember this'), tr(50, 52), INK)], 10), (26, 12), 26, YEL + (255,))
    # CTA
    av = rrect(120, 120, 60, MINT + (255,)); j = label('J', 80, INK); av.alpha_composite(j, ((120 - j.width) // 2, (120 - j.height) // 2 + 4))
    A['avatar'] = av
    A['handle'] = label('@jyo.analytics', 54, INK); A['tips'] = label(tr('ఇలాంటి simple tips కోసం', 'for more simple tips like this'), tr(50, 46), (80, 90, 85), 700)
    A['follow'] = card(label('Follow', 46, WHITE), (36, 12), 26, BLUE + (255,), shadow=False)
    A['following'] = card(hstack([label('Following', 46, INK), emoji('✅', 40)], 8), (30, 12), 26, (225, 232, 228, 255), shadow=False)
    return A


def hook2(p):
    """yellow marker bar fills left->right behind the money line."""
    t2 = A['hook2_text']; w, h = t2.width + 60, t2.height + 34
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    fill = int(w * e_out(p))
    if fill > 2: im.alpha_composite(rrect(max(fill, 40), h, 22, YEL + (255,)).crop((0, 0, fill, h)), (0, 0))
    ta = clamp((p - 0.25) / 0.4)
    if ta > 0:
        tt_ = t2.copy(); tt_.putalpha(tt_.split()[3].point(lambda v: int(v * ta))); im.alpha_composite(tt_, (30, 17))
    return im


# ---------------------------------------------------------------- the graphics timeline
def graphics(img, t, s, bx, by, L, fsx, fsy):
    """fsx, fsy: where the face centre is on screen right now."""
    a = assets()
    # --- hook (0 - 3.6): under the chin, the face stays clear
    show(img, a['hook1'], t, 0.10, 3.60, W / 2, 1120, 'up')
    if 1.56 <= t < 3.60:
        p = clamp((t - 1.56) / 0.32); im = hook2(p)
        place(img, im, W / 2, 1265, 1.0, -2.0, clamp((3.6 - t) / 0.18))
    for k, (x0, d) in enumerate([(120, 0.0), (965, 0.18), (175, 0.42), (915, 0.6)]):
        tt_ = t - 1.6 - d
        if 0 <= tt_ < 1.6:
            place(img, a['money'] if k % 2 == 0 else a['cash'], x0 + 25 * math.sin(tt_ * 5 + k), 1150 - 520 * e_out(tt_ / 1.6),
                  0.7 + 0.3 * e_back(tt_ / 0.3), 12 * math.sin(tt_ * 4 + k), clamp((1.6 - tt_) / 0.4))
    # --- "అందరికీ": a crowd pops in across the chest
    for k, im in enumerate(a['crowd']):
        x = 150 + k * 156; t0 = 5.03 + k * 0.06
        show(img, im, t, t0, 6.35, x, 1175 + (18 if k % 2 else 0), 'pop')
    # --- "money waste": flying money + stamp
    show(img, a['money'], t, 6.43, 7.80, 905, 830, 'pop', 10)
    show(img, a['fire'], t, 6.55, 7.80, 990, 900, 'pop', -8)
    show(img, a['stamp'], t, 6.65, 7.80, W / 2, 1185, 'stamp', 7, din=0.22)
    # --- "అందరూ కొనరు!": reaction sticker beside the face
    show(img, a['nope'], t, 8.41, 9.72, 935, 820, 'pop', -6)
    show(img, a['nobuy'], t, 9.13, 9.72, 150, 860, 'pop', 6)
    # --- lower layout: Meta Ads + "మీరే choose"
    show(img, a['meta'], t, 9.95, 13.85, W / 2, 330, 'down', din=0.35)
    if 12.21 <= t < 13.85:
        on = t >= 12.78
        im = a['choose_on'] if on else a['choose_off']
        show(img, im, t, 12.21, 13.85, W / 2, 545, 'up')
        cx = W / 2 + 190 + 120 * (1 - e_out((t - 12.21) / 0.5)); cy = 600 + 90 * (1 - e_out((t - 12.21) / 0.5))
        if 12.73 <= t < 12.9: cy += 10
        show(img, a['cursor'], t, 12.30, 13.6, cx, cy, 'cut', din=0.15)
    # --- 3 questions
    if 13.95 <= t < 15.85:
        show(img, a['three'], t, 14.50, 15.85, 300, 380, 'pop')
        show(img, a['questions'], t, 14.70, 15.85, 600, 384, 'right')
        for k in range(3):
            show(img, a['q'][k][1], t, 14.9 + 0.12 * k, 15.85, 350 + k * 190, 560, 'pop')
    # --- question chips row + detail cards (15.9 - 24.65)
    if 15.88 <= t < 24.66:
        act = 0 if t < 22.0 else (1 if t < 23.3 else 2)
        for k in range(3):
            on, off = a['q'][k]
            show(img, on if k == act else off, t, 15.88, 24.66, 350 + k * 190, 280, 'cut', din=0.2)
    show(img, a['q1'], t, 15.95, 21.95, W / 2, 425, 'up')
    # map: shop with a radius growing on "3 నుంచి 5 km"
    if 18.62 <= t < 21.95:
        p_in = e_out((t - 18.62) / 0.3); al = p_in * clamp((21.95 - t) / 0.18)
        cx, cy = W / 2, 590
        r = 40 + 80 * e_out((t - 20.0) / 0.85) if t >= 20.0 else 40
        ov = np.zeros((H, W, 4), np.float32)
        ring = Image.new('RGBA', (420, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(ring)
        d.ellipse([210 - r * 1.6, 120 - r, 210 + r * 1.6, 120 + r], fill=MINT + (90,), outline=GREEN + (255,), width=5)
        place(img, ring, cx, cy, 1.0, 0, al)
        place(img, a['shop'], cx, cy - 10, 0.6 + 0.4 * e_back((t - 18.62) / 0.3), 0, al)
        if t >= 20.0: show(img, a['km'], t, 20.05, 21.95, cx + 300, cy - 10, 'pop')
    show(img, a['q2'], t, 22.02, 23.28, W / 2, 420, 'up', din=0.22)
    for k, im in enumerate(a['ages']):
        show(img, im, t, 22.4 + 0.07 * k, 23.28, 210 + k * 220, 580, 'pop')
    show(img, a['q3'], t, 23.32, 24.66, W / 2, 420, 'up', din=0.22)
    for k, im in enumerate(a['likes']):
        show(img, im, t, 23.7 + 0.08 * k, 24.66, 230 + k * 310, 580, 'pop')
    # --- example (full layout, chest)
    show(img, a['example'], t, 24.75, 27.25, W / 2, 1170, 'left', din=0.32)
    # --- audience panel builds on the words
    if 27.3 <= t < 33.39:
        show(img, a['aud_title'], t, 27.35, 33.39, W / 2, 275, 'down')
        for k, t0 in enumerate([27.99, 29.37, 31.77]):
            show(img, a['rows'][k], t, t0, 33.39, W / 2, 395 + k * 128, 'left', din=0.3)
    # --- target + money to the right people
    show(img, a['target'], t, 34.07, 37.9, 930, 760, 'pop')
    if 35.99 <= t < 37.9:
        p = e_inout((t - 35.99) / 0.45)
        if t < 36.5: place(img, a['coin'], 150 + (900 - 150) * p, 860 - 160 * math.sin(math.pi * p), 1.0, -20 * p, 1.0)
        show(img, a['right'], t, 36.2, 37.9, W / 2, 1170, 'pop')
    # --- remember: darkening + label, then the comparison card
    show(img, a['remember'], t, 38.10, 39.0, W / 2, 1180, 'pop')
    if 39.0 <= t < 42.95:
        al = clamp((42.95 - t) / 0.2)
        # row 1: ఎక్కువ మందికి  (struck through on "కాదు")
        p1 = e_out((t - 39.02) / 0.3)
        r1 = a['many']; bx1 = W / 2; by1 = 1165
        place(img, r1, bx1, by1 + 30 * (1 - p1), 1.0, 0, p1 * al)
        if t >= 40.26:
            ps = e_out((t - 40.26) / 0.2); x0 = bx1 - r1.width / 2 - 14; x1 = x0 + (r1.width + 28) * ps
            ln = Image.new('RGBA', (int(max(2, x1 - x0)), 16), RED + (255,)); place(img, ln, (x0 + x1) / 2, by1 + 4, 1.0, -3, al)
            show(img, a['x'], t, 40.28, 42.95, bx1 + r1.width / 2 + 60, by1, 'pop')
        if t >= 40.62:
            p2 = clamp((t - 40.62) / 0.3)
            bar = rrect(a['right2'].width + 70, a['right2'].height + 36, 24, MINT + (255,)); bar.alpha_composite(a['right2'], (35, 18))
            show(img, bar, t, 40.62, 42.95, W / 2, 1320, 'pop')
            show(img, a['tick'], t, 40.75, 42.95, W / 2 + bar.width / 2 + 52, 1320, 'pop')
    # --- CTA on the frozen smile
    if t >= 42.98:
        p = e_out((t - 42.98) / 0.4)
        w, h = 900, 300
        c = rrect(w, h, 40, (255, 255, 255, 248))
        c.alpha_composite(A['avatar'], (40, 40))
        c.alpha_composite(A['handle'], (185, 52)); c.alpha_composite(A['tips'], (185, 52 + A['handle'].height + 14))
        btn = A['following'] if t >= 43.72 else A['follow']
        bs = 1 - 0.08 * math.sin(clamp((t - 43.62) / 0.2) * math.pi) if 43.62 <= t < 43.82 else 1
        bimg = btn.resize((int(btn.width * bs), int(btn.height * bs)))
        c.alpha_composite(bimg, (40 + (w - 80 - bimg.width) // 2, h - 40 - bimg.height))
        c = shadowed(c, 22, 10, 110)
        place(img, c, W / 2, 1260 + 80 * (1 - p), 1.0, 0, p)
        if 43.2 <= t: show(img, a['cursor'], t, 43.2, 44.4, W / 2 + 60 + 40 * (1 - e_out((t - 43.2) / 0.4)), 1415 + 40 * (1 - e_out((t - 43.2) / 0.4)), 'cut', din=0.2)


def vignette_amt(t):
    if 38.02 <= t < 39.0: return 0.55 * e_out((t - 38.02) / 0.25)
    if 39.0 <= t < 39.3: return 0.55 * (1 - (t - 39.0) / 0.3)
    return 0.0


_vig = {}


def vignette(img, amt):
    if amt <= 0: return
    if 'v' not in _vig:
        yy, xx = np.mgrid[0:H, 0:W]; d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.38) / (H * 0.55)) ** 2)
        _vig['v'] = np.clip(d - 0.35, 0, 1)[..., None].astype(np.float32)
    img *= (1 - amt * _vig['v'])


def flash(t):  # tiny white flash on the freeze-frame
    return 0.35 * (1 - clamp((t - FREEZE_AT) / 0.18)) if FREEZE_AT <= t < FREEZE_AT + 0.18 else 0.0


# ---------------------------------------------------------------- frames
def read_frames(path):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-t', str(T_END), '-vf', f'fps={FPS},crop=1080:1920:0:1,' + ('hqdn3d=1.5:1.2:3:3,' if LOOK == 'dslr' else '') + 'format=rgb24',
                          '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=10 ** 8)
    n = W * H * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    p.wait()


def track_faces():
    cache = os.path.join(B, 'faces.npy')
    if os.path.exists(cache): return np.load(cache)
    fd = cv2.FaceDetectorYN.create(os.path.join(ROOT, 'models', 'yunet.onnx'), '', (540, 960), 0.6, 0.3, 20)
    out = []
    for fr in read_frames(SRC):
        _, f = fd.detect(cv2.cvtColor(cv2.resize(fr, (540, 960)), cv2.COLOR_RGB2BGR))
        if f is not None and len(f):
            r = max(f, key=lambda r: r[2] * r[3]); out.append((2 * (r[0] + r[2] / 2), 2 * (r[1] + r[3] / 2), 2 * r[2]))
        else: out.append((np.nan, np.nan, np.nan))
    a = np.array(out, np.float64)
    for k in range(3):
        col = a[:, k]; g = ~np.isnan(col); col[~g] = np.interp(np.where(~g)[0], np.where(g)[0], col[g])
    np.save(cache, a); return a


def smooth(a, tau):
    a = a.copy(); al = 1 - math.exp(-1 / (FPS * tau))
    for i in range(1, len(a)): a[i] = a[i - 1] + al * (a[i] - a[i - 1])
    for i in range(len(a) - 2, -1, -1): a[i] = a[i + 1] + al * (a[i] - a[i + 1])
    return a


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--still'); ap.add_argument('--out', default=os.path.join(B, 'picture.mp4'))
    a_ = ap.parse_args()
    faces = track_faces()
    seg = None
    if LOOK == 'dslr':
        sys.path.insert(0, os.path.join(ROOT, 'scripts')); from fx import Tracker
        seg = Tracker(540, 960)
    fbase = None
    cam = smooth(faces, 0.7)     # camera follows slowly (no jitter)
    fast = smooth(faces, 0.12)   # dress-recolour face guard follows closely
    stills = sorted({int(round(float(s) * FPS)) for s in a_.still.split(',')}) if a_.still else None
    enc = None
    if not stills:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', a_.out],
                               stdin=subprocess.PIPE)
    frozen = None; nfr = int(T_END * FPS)
    for i, fr in enumerate(read_frames(SRC)):
        if i >= nfr: break
        t = i / FPS
        if stills is not None and i not in stills:
            if i > stills[-1]: break
            if not (t >= FREEZE_AT and frozen is None and stills[-1] / FPS >= FREEZE_AT): continue
        if t >= FREEZE_AT:
            if frozen is None: frozen = (fr.copy(), i)
            fr, k = frozen
        else: k = i
        fx, fy, fw = cam[min(k, len(cam) - 1)]
        if t >= FREEZE_AT and fbase is not None: base = fbase
        else:
            mask = seg(np.ascontiguousarray(cv2.resize(fr, (540, 960), interpolation=cv2.INTER_AREA)), int(t * 1000))[0] if seg else None
            base = treat(fr, tuple(fast[min(k, len(fast) - 1)]), mask)
            if t >= FREEZE_AT: fbase = base
        img = apply_camera(base, t, fx, fy)
        s, bx, by, L = transform(t, fx, fy)
        vignette(img, vignette_amt(t))
        fl = flash(t)
        if fl: img += (1 - img) * fl
        graphics(img, t, s, bx, by, L, bx + s * fx, by + s * fy)
        hide = t < 3.6 or t >= 38.99
        if not hide: (draw_captions_en if LANG == 'en' else draw_captions)(img, t)
        out = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if stills is not None:
            if i in stills:
                p = os.path.join(B, f'still_{t:05.2f}.png'); cv2.imwrite(p, cv2.cvtColor(out, cv2.COLOR_RGB2BGR)); print('saved', p, flush=True)
        else:
            enc.stdin.write(out.tobytes())
            if i % (FPS * 5) == 0: print(f'  {t:5.1f}s / {T_END}s', flush=True)
    if enc: enc.stdin.close(); enc.wait(); print('done', a_.out)


if __name__ == '__main__':
    main()
