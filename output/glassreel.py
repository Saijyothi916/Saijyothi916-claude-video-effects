#!/usr/bin/env python3
"""Glassmorphism reel renderer: glass cards, captions, zooms and glass-wipe transitions over the enhanced video.
usage: glassreel.py enh.mp4 voice.wav out.mp4 [--stills t1,t2,...] [--range a,b]"""
import sys, math, subprocess, functools
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SKILL = '/home/user/Saijyothi916-claude-video-effects'
W, H, FPS = 1080, 1920, 30
TE = '/usr/share/fonts/truetype/noto/NotoSansTelugu-Bold.ttf'
EMO = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
GOLD = (255, 205, 92)
PINK = (255, 120, 190)
MINT = (110, 240, 170)

# ---------------------------------------------------------------- fonts / text
@functools.lru_cache(None)
def font(kind, size, weight='Bold'):
    if kind == 'te':
        return ImageFont.truetype(TE, size)
    f = ImageFont.truetype(f'{SKILL}/fonts/Montserrat.ttf', size)
    f.set_variation_by_name(weight)
    return f

def is_te(s):
    return any('ఀ' <= ch <= '౿' for ch in s)

@functools.lru_cache(None)
def emoji(ch, size):
    f = ImageFont.truetype(EMO, 109)
    im = Image.new('RGBA', (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor='mm')
    im = im.crop(im.getbbox())
    s = size / max(im.size)
    return im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)

def text_img(s, size, color=(255, 255, 255), weight='Bold', shadow=True, glow=None):
    f = font('te' if is_te(s) else 'lat', size if not is_te(s) else int(size * 0.98), weight)
    l, t, r, b = f.getbbox(s)
    pad = 18
    asc, desc = f.getmetrics()
    w, h = r - l + 2 * pad, asc + desc + 2 * pad
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad - l, pad + 3), s, font=f, fill=(0, 0, 0, 150))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(4)))
    if glow:
        gl = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(gl).text((pad - l, pad), s, font=f, fill=glow + (170,))
        im = Image.alpha_composite(im, gl.filter(ImageFilter.GaussianBlur(9)))
    ImageDraw.Draw(im).text((pad - l, pad), s, font=f, fill=color + (255,))
    return im, pad, asc + desc

# ---------------------------------------------------------------- compositing
def over(frame, rgba, x, y, alpha=1.0):
    """Alpha-composite an RGBA numpy/PIL image onto a BGR float frame at x,y."""
    if isinstance(rgba, Image.Image):
        rgba = np.asarray(rgba)
    h, w = rgba.shape[:2]
    x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - a) + src[..., 2::-1] * a

@functools.lru_cache(64)
def rr_mask(w, h, r):
    m = Image.new('L', (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=255)
    return np.asarray(m.resize((w, h), Image.LANCZOS)).astype(np.float32)[..., None] / 255.0

@functools.lru_cache(64)
def rim(w, h, r):
    """Specular rim + top sheen for a glass panel, as RGBA."""
    s = 2
    im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, w * s - 2, h * s - 2), r * s, outline=(255, 255, 255, 255), width=3 * s)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    yy = np.linspace(0, 1, h)[:, None]
    xx = np.linspace(0, 1, w)[None, :]
    light = np.clip(0.95 - 0.75 * yy - 0.25 * xx, 0.18, 0.95)  # lit from the top-left
    a[..., 3] *= light
    sheen = (np.clip(1 - yy / 0.45, 0, 1) ** 2 * 0.10)[..., None] * np.ones((1, w, 1))
    m = rr_mask(w, h, r)
    out = np.zeros((h, w, 4), np.float32)
    out[..., :3] = 255
    out[..., 3] = np.maximum(a[..., 3], sheen[..., 0] * 255 * m[..., 0])
    return out.astype(np.uint8)

def glass(frame, x, y, w, h, r=36, alpha=1.0, tint=(18, 16, 28), tint_a=0.38, blur=30):
    x, y, w, h = int(x), int(y), int(w), int(h)
    if w < 8 or h < 8 or alpha <= 0:
        return
    # soft drop shadow
    pad = 40
    sx0, sy0 = max(0, x - pad), max(0, y - pad + 18)
    sx1, sy1 = min(W, x + w + pad), min(H, y + h + pad + 18)
    if sx1 > sx0 and sy1 > sy0:
        sm = np.zeros((sy1 - sy0, sx1 - sx0), np.float32)
        cv2.rectangle(sm, (x - sx0 + 10, y + 18 - sy0 + 10), (x + w - sx0 - 10, y + h + 18 - sy0 - 10), 1.0, -1)
        sm = cv2.GaussianBlur(sm, (0, 0), 18)[..., None] * 0.35 * alpha
        frame[sy0:sy1, sx0:sx1] *= (1 - sm)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    # blur a margin around the panel so the edge has real content behind it
    m = blur * 2
    bx0, by0, bx1, by1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    roi = frame[by0:by1, bx0:bx1]
    small = cv2.resize(roi, (max(1, roi.shape[1] // 4), max(1, roi.shape[0] // 4)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), blur / 4)
    b = cv2.resize(small, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_LINEAR)
    b = b[y0 - by0:y1 - by0, x0 - bx0:x1 - bx0]
    tint_bgr = np.array(tint[::-1], np.float32)
    b = b * (1 - tint_a) + tint_bgr * tint_a
    b = b * 1.04 + 6  # a touch of frosted lift
    mask = rr_mask(w, h, r)[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - mask) + b * mask
    over(frame, rim(w, h, r), x, y, alpha * 0.85)

# ---------------------------------------------------------------- easing
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))

def ease_out(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3

def ease_back(p):
    p = clamp(p)
    c1, c3 = 1.4, 2.4
    return 1 + c3 * (p - 1) ** 3 + c1 * (p - 1) ** 2

def ease_io(p):
    p = clamp(p)
    return p * p * (3 - 2 * p)

def env(t, a, b, fin=0.35, fout=0.3):
    """0..1 visibility envelope, entrance progress."""
    if t < a or t > b:
        return 0.0, 0.0
    pin = (t - a) / fin
    pout = (b - t) / fout
    return clamp(min(pin, pout)), clamp(pin)

# ---------------------------------------------------------------- card content (RGBA, drawn once)
class Card:
    """A glass card: fixed size, list of timed rows. Each row = (appear_time, PIL RGBA, x, y)."""
    def __init__(self, a, b, w, h, cx, cy, r=40, tint=(18, 16, 28), tint_a=0.50):
        self.a, self.b, self.w, self.h, self.cx, self.cy, self.r = a, b, w, h, cx, cy, r
        self.tint, self.tint_a = tint, tint_a
        self.items = []  # (t, img, x, y, kind)
        self.draw_fns = []  # dynamic content: fn(frame, t, x0, y0, s, alpha)

    def add(self, t, img, x, y, pop=True):
        self.items.append((t, np.asarray(img), x, y, pop))
        return self

    def render(self, frame, t, face=None):
        vis, pin = env(t, self.a, self.b)
        if vis <= 0:
            return
        s = 0.86 + 0.14 * ease_back(pin)
        dy = (1 - ease_out(pin)) * 50 - (1 - clamp((self.b - t) / 0.3)) * 30
        w, h = int(self.w * s), int(self.h * s)
        x0, y0 = self.cx - w / 2, self.cy - h / 2 + dy
        glass(frame, x0, y0, w, h, int(self.r * s), vis, self.tint, self.tint_a)
        for (ti, img, ix, iy, pop) in self.items:
            if t < ti:
                continue
            p = clamp((t - ti) / 0.28)
            ss = s * ((0.7 + 0.3 * ease_back(p)) if pop else 1.0)
            al = vis * ease_out(p)
            ih, iw = img.shape[:2]
            if abs(ss - 1) > 0.01:
                im2 = cv2.resize(img, (max(1, int(iw * ss)), max(1, int(ih * ss))), interpolation=cv2.INTER_AREA if ss < 1 else cv2.INTER_LINEAR)
            else:
                im2 = img
            # item anchored by its centre, positions relative to card centre (unscaled)
            px = self.cx + ix * s - im2.shape[1] / 2
            py = self.cy + dy + iy * s - im2.shape[0] / 2
            over(frame, im2, px, py, al)
        for fn in self.draw_fns:
            fn(frame, t, x0, y0, s, vis)

def row(icon, label, size=46, color=(255, 255, 255), isize=None, gap=18, sub=None):
    """Emoji + text on one line, returned as RGBA PIL."""
    em = emoji(icon, isize or int(size * 1.25)) if icon else None
    tx, pad, _ = text_img(label, size, color)
    parts_w = (em.width + gap if em else 0) + tx.width - 2 * pad
    hgt = max(em.height if em else 0, tx.height)
    im = Image.new('RGBA', (parts_w + 2 * pad, hgt), (0, 0, 0, 0))
    x = pad
    if em:
        im.alpha_composite(em, (x, (hgt - em.height) // 2))
        x += em.width + gap
    im.alpha_composite(tx, (x - pad, (hgt - tx.height) // 2))
    return im

def pill(label, size=34, fill=(255, 255, 255, 46), color=(255, 255, 255), icon=None, padx=28, pady=14):
    inner = row(icon, label, size, color, gap=12)
    w, h = inner.width - 18 + padx * 2 - 18, inner.height - 0
    im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((2, 2, w + 1, h + 1), h // 2, fill=fill, outline=(255, 255, 255, 120), width=2)
    im.alpha_composite(inner, ((im.width - inner.width) // 2, (im.height - inner.height) // 2))
    return im

def check_icon(size=54, color=MINT):
    s = 4
    im = Image.new('RGBA', (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size * s - 1, size * s - 1), fill=color + (255,))
    d.line([(size * s * .27, size * s * .52), (size * s * .44, size * s * .69), (size * s * .74, size * s * .34)], fill=(20, 40, 30, 255), width=int(size * s * .11), joint='curve')
    return im.resize((size, size), Image.LANCZOS)

# ---------------------------------------------------------------- captions
# (start, end, [phrases]); *word* marks a keyword
CAPS = [
    (0.55, 5.37, ['మీకు ఒక *Boutique* ఉందనుకోండి.', 'మీరు *Instagram* లో', 'beautiful *sarees,* *dresses*', 'post చేస్తున్నారు.']),
    (5.83, 8.33, ['కానీ మీ *followers* మాత్రమే', 'వాటిని చూస్తున్నారు.']),
    (8.74, 13.16, ['మీ products ఇంకా ఎక్కువమంది', '*potential* *customers* కి', 'చేరాలంటే ఏం చేయాలి?']),
    (13.56, 15.29, ['అప్పుడే *Meta* *Ads* use చేస్తాం!']),
    (15.75, 19.63, ['*Meta* *Ads* అంటే', '*Facebook,* *Instagram*', 'లాంటి platforms లో']),
    (20.0, 25.42, ['money use చేసి', 'మన *business* *advertisements* ని', 'మనకు కావాల్సిన', '*audience* కి చూపించడం.']),
    (25.88, 26.54, ['ఉదాహరణకి,']),
    (26.9, 29.32, ['మీ *Boutique* *Hyderabad* లో', 'ఉందనుకోండి.']),
    (29.71, 33.82, ['మీరు *Hyderabad* లోని', 'specific *locations,*', '*interests,* *age* *groups*']),
    (34.52, 36.81, ['use చేసి *audience* ని', '*target* చేయవచ్చు.']),
    (37.2, 38.53, ['దీంతో మీ *products* ని']),
    (38.89, 41.05, ['చూడగలిగే', '*potential* *customers* వరకు']),
    (41.42, 43.03, ['మీ *advertisement* చేరుతుంది.']),
    (43.42, 46.61, ['కానీ గుర్తుంచుకోండి…', '*Ads* *run* చేయడం మాత్రమే', 'ముఖ్యం కాదు.']),
    (46.95, 47.85, ['*Right* *Audience,*']),
    (48.2, 51.3, ['*Right* *Creative* &', '*Right* *Strategy*', 'కూడా చాలా అవసరం!']),
    (51.68, 54.21, ['మీరు కూడా *Meta* *Ads* గురించి', 'నేర్చుకోవాలనుకుంటున్నారా?']),
    (54.43, 55.6, ['Then *comment* *META.*']),
    (55.7, 57.68, ['I will send you the *PDF.*']),
]
# hand-placed phrase starts where word timings are known
FIXED = {('*Right* *Strategy*'): 49.45, 'కూడా చాలా అవసరం!': 50.15, '*Facebook,* *Instagram*': 16.4, 'లాంటి platforms లో': 17.95,
         'specific *locations,*': 31.15, '*interests,* *age* *groups*': 32.35}

def build_phrases():
    out = []
    for ci, (a, b, phr) in enumerate(CAPS):
        lens = [len(p.replace('*', '')) for p in phr]
        tot = sum(lens)
        t = a
        starts = []
        for p, l in zip(phr, lens):
            starts.append(FIXED.get(p, t))
            t = starts[-1] + (b - a) * l / tot
        nxt = CAPS[ci + 1][0] if ci + 1 < len(CAPS) else 99
        for i, p in enumerate(phr):
            s = starts[i]
            e = starts[i + 1] if i + 1 < len(phr) else min(b + 0.45, nxt - 0.02) if nxt - b > 0.1 else b
            if i + 1 == len(phr) and nxt - b < 0.75:
                e = nxt - 0.02
            out.append((s, e, p))
    return out

PHRASES = build_phrases()

@functools.lru_cache(None)
def caption_layout(p):
    """Lay out the words of a phrase; returns list of (img, x, y, is_key, rel_time_frac) and size."""
    words = p.split(' ')
    imgs = []
    total_chars = sum(len(w.replace('*', '')) for w in words)
    acc = 0
    for w in words:
        key = w.startswith('*')
        clean = w.replace('*', '')
        im, pad, lh = text_img(clean, 62, GOLD if key else (255, 255, 255), glow=(255, 170, 60) if key else None)
        imgs.append((np.asarray(im), pad, key, acc / total_chars))
        acc += len(clean)
    space = 18
    maxw = 860
    lines, cur, cw = [], [], 0
    for it in imgs:
        iw = it[0].shape[1] - 2 * it[1]
        if cur and cw + space + iw > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw += (space if cur else 0) + iw
        cur.append(it)
    lines.append((cur, cw))
    lh = 92
    placed = []
    for li, (ws, lw) in enumerate(lines):
        x = -lw / 2
        for (im, pad, key, frac) in ws:
            iw = im.shape[1] - 2 * pad
            placed.append((im, x - pad, li * lh - pad, key, frac))
            x += iw + space
    bw = max(lw for _, lw in lines)
    return placed, bw, len(lines) * lh

CAP_Y = 1560

def draw_caption(frame, t):
    for (a, b, p) in PHRASES:
        if not (a <= t <= b):
            continue
        dur = b - a
        vis = clamp(min((t - a) / 0.16, (b - t) / 0.12))
        placed, bw, bh = caption_layout(p)
        pw, ph = int(bw + 84), int(bh + 40)
        pin = ease_out((t - a) / 0.25)
        dy = (1 - pin) * 24
        glass(frame, W / 2 - pw / 2, CAP_Y - 20 + dy, pw, ph, 34, vis, tint=(12, 10, 20), tint_a=0.45, blur=18)
        speak = (t - a) / max(0.3, dur * 0.85)
        for (im, x, y, key, frac) in placed:
            on = clamp((speak - frac) / 0.12)
            al = vis * (0.62 + 0.38 * on)
            if key and on > 0:
                p2 = clamp((speak - frac) / 0.25)
                sc = 1 + 0.16 * math.sin(math.pi * p2)
                if abs(sc - 1) > 0.01:
                    ih, iw = im.shape[:2]
                    im2 = cv2.resize(im, (int(iw * sc), int(ih * sc)), interpolation=cv2.INTER_LINEAR)
                    over(frame, im2, W / 2 + x - (im2.shape[1] - iw) / 2, CAP_Y + y + dy - (im2.shape[0] - ih) / 2, al)
                    continue
            over(frame, im, W / 2 + x, CAP_Y + y + dy, al)
        return

# ---------------------------------------------------------------- scene cards
CARD_CY = 1265  # chest zone, above the captions

def make_cards():
    C = []
    # 1. Boutique hook
    c = Card(0.6, 5.35, 640, 230, W / 2, CARD_CY)
    c.add(0.75, row('🛍️', 'Your Boutique', 58), 0, -42)
    c.add(2.5, pill('Sarees', 34, icon='🥻'), -120, 58).add(3.1, pill('Dresses', 34, icon='👗'), 120, 58)
    C.append(c)
    # 2. followers only: reach meter
    c = Card(5.75, 8.4, 660, 240, W / 2, CARD_CY)
    c.add(5.85, row('👀', 'Only your followers', 46), 0, -50)
    def meter(frame, t, x0, y0, s, vis, a=6.2):
        p = ease_out((t - a) / 1.0) * 0.18
        bx, by, bw, bh = x0 + 60 * s, y0 + 150 * s, 540 * s, 26 * s
        glass(frame, bx, by, bw, bh, int(13 * s), vis * 0.9, tint=(255, 255, 255), tint_a=0.10, blur=6)
        if p > 0.005:
            cv2.rectangle(frame, (int(bx + 4), int(by + 5)), (int(bx + 4 + (bw - 8) * p), int(by + bh - 5)), (90, 110, 255), -1)
        lab, _, _ = text_img('Low reach', int(28 * s), (255, 200, 200))
        over(frame, lab, bx + bw - lab.width + 14, by + bh + 2, vis * clamp((t - a) / 0.5))
    c.draw_fns.append(meter)
    C.append(c)
    # 3. question
    c = Card(8.7, 13.25, 700, 250, W / 2, CARD_CY)
    c.add(8.85, row('🎯', 'Reach more customers?', 46), 0, -48)
    c.add(10.3, pill('Potential customers', 34, icon='👥', fill=(255, 205, 92, 70)), 0, 58)
    C.append(c)
    # 4. Meta Ads reveal (big)
    c = Card(13.5, 15.45, 720, 250, W / 2, CARD_CY, r=48, tint=(40, 30, 90), tint_a=0.40)
    c.add(13.6, row('✨', 'Meta Ads', 92, color=(255, 255, 255)), 0, -22)
    c.add(14.1, text_img('Facebook  •  Instagram  •  Ads', 30, (220, 215, 255))[0], 0, 78)
    C.append(c)
    # 5a. platforms
    c = Card(15.7, 19.85, 700, 240, W / 2, CARD_CY)
    c.add(15.8, text_img('Meta Ads = Paid ads on', 40, (235, 235, 255))[0], 0, -60)
    c.add(16.45, pill('Facebook', 40, icon='📘', fill=(60, 110, 255, 90)), -150, 40)
    c.add(17.35, pill('Instagram', 40, icon='📸', fill=(255, 90, 160, 90)), 160, 40)
    C.append(c)
    # 5b. money -> ad -> audience flow
    c = Card(20.0, 25.5, 860, 250, W / 2, CARD_CY)
    c.add(20.05, text_img('How it works', 32, (220, 220, 235), 'SemiBold')[0], 0, -82)
    steps = [(20.2, '💰', 'Budget', -270), (21.6, '📢', 'Your Ad', 0), (24.0, '👥', 'Audience', 270)]
    for (ts, ic, lb, x) in steps:
        c.add(ts, emoji(ic, 74), x, -2).add(ts + 0.1, text_img(lb, 34)[0], x, 72)
    c.add(21.4, text_img('→', 64, GOLD)[0], -135, -6).add(23.8, text_img('→', 64, GOLD)[0], 135, -6)
    C.append(c)
    # 6. Hyderabad location
    c = Card(25.85, 29.5, 660, 240, W / 2, CARD_CY)
    c.add(25.95, emoji('📍', 96), -230, -2)
    c.add(26.2, text_img('Hyderabad', 64)[0], 60, -36)
    c.add(26.9, text_img('Your Boutique • Local customers', 30, (225, 225, 240), 'SemiBold')[0], 60, 44)
    C.append(c)
    # 7. targeting panel
    c = Card(29.65, 36.95, 720, 440, W / 2, CARD_CY - 50)
    c.add(29.75, row('🎯', 'Audience Targeting', 40), 0, -165)
    tg = [(31.15, '📍', 'Locations', 'Hyderabad'), (32.35, '💡', 'Interests', 'Fashion, Sarees'), (33.3, '🎂', 'Age groups', '22 – 45')]
    for i, (ts, ic, lb, val) in enumerate(tg):
        y = -80 + i * 82
        c.add(ts, row(ic, lb, 38), -150, y).add(ts + 0.15, pill(val, 28, fill=(255, 255, 255, 40)), 185, y)
    c.add(34.6, pill('Target ready', 34, icon='✅', fill=(110, 240, 170, 80)), 0, 160)
    C.append(c)
    # 8. reach graph
    c = Card(37.15, 43.15, 700, 340, W / 2, CARD_CY - 20)
    c.add(37.25, row('📈', 'Reach potential customers', 38), 0, -125)
    def graph(frame, t, x0, y0, s, vis, a=37.6, b=42.6):
        p = ease_io((t - a) / (b - a))
        gx, gy, gw, gh = x0 + 70 * s, y0 + 120 * s, 560 * s, 170 * s
        for k in range(4):
            yy = int(gy + gh * k / 3)
            cv2.line(frame, (int(gx), yy), (int(gx + gw), yy), (255, 255, 255), 1, cv2.LINE_AA)
        n = 60
        xs = np.linspace(0, 1, n)
        ys = 0.08 + 0.85 * (xs ** 1.8) + 0.04 * np.sin(xs * 9)
        m = max(2, int(n * p))
        pts = np.stack([gx + xs[:m] * gw, gy + gh - ys[:m] * gh], 1).astype(np.int32)
        if p > 0.02:
            poly = np.vstack([pts, [[pts[-1][0], int(gy + gh)], [pts[0][0], int(gy + gh)]]])
            ov = frame.copy()
            cv2.fillPoly(ov, [poly], (150, 230, 120))
            cv2.addWeighted(ov, 0.22 * vis, frame, 1 - 0.22 * vis, 0, frame)
            cv2.polylines(frame, [pts], False, (140, 245, 120), max(2, int(6 * s)), cv2.LINE_AA)
            cv2.circle(frame, tuple(pts[-1]), int(11 * s), (255, 255, 255), -1, cv2.LINE_AA)
        lab, _, _ = text_img('More reach ↑', int(30 * s), MINT)
        over(frame, lab, gx - 14, gy - 4 * s, vis * clamp((t - a) / 0.4))
    c.draw_fns.append(graph)
    C.append(c)
    # 9. warning
    c = Card(43.35, 46.75, 700, 230, W / 2, CARD_CY, tint=(70, 30, 20), tint_a=0.40)
    c.add(43.45, row('⚠️', 'Running ads alone', 48), 0, -40)
    c.add(44.6, text_img('is NOT enough', 46, (255, 170, 140))[0], 0, 45)
    C.append(c)
    # 10. right audience / creative / strategy checklist
    c = Card(46.85, 51.45, 680, 360, W / 2, CARD_CY - 30)
    c.add(46.9, text_img('The Winning Formula', 36, (230, 230, 245), 'SemiBold')[0], 0, -128)
    for i, (ts, lb, ic) in enumerate([(47.3, 'Right Audience', '👥'), (48.45, 'Right Creative', '🎨'), (49.7, 'Right Strategy', '🧠')]):
        y = -40 + i * 86
        c.add(ts, check_icon(56), -250, y).add(ts + 0.05, row(ic, lb, 42), 30, y)
    C.append(c)
    # 11. learn?
    c = Card(51.6, 54.35, 680, 230, W / 2, CARD_CY)
    c.add(51.7, row('📚', 'Learn Meta Ads?', 54), 0, -32)
    c.add(52.6, text_img('Step-by-step • Practical', 32, (225, 225, 240), 'SemiBold')[0], 0, 52)
    C.append(c)
    return C

CARDS = make_cards()

# comment box CTA (54.4 -> end)
def draw_cta(frame, t):
    a, b = 54.35, 57.8
    vis, pin = env(t, a, b, 0.35, 0.05)
    if vis <= 0:
        return
    s = 0.86 + 0.14 * ease_back(pin)
    w, h = int(860 * s), int(130 * s)
    x0, y0 = W / 2 - w / 2, CARD_CY + 40 - h / 2 + (1 - ease_out(pin)) * 50
    glass(frame, x0, y0, w, h, h // 2, vis, tint=(255, 255, 255), tint_a=0.16)
    over(frame, emoji('💬', int(62 * s)), x0 + 34 * s, y0 + h / 2 - 31 * s, vis)
    typed = 'META'[:int(clamp((t - 54.75) / 0.45) * 4 + 0.001)]
    if typed:
        im, pad, _ = text_img(typed, int(58 * s), GOLD, glow=(255, 160, 60))
        over(frame, im, x0 + 120 * s - pad, y0 + h / 2 - im.height / 2, vis)
    else:
        im, pad, _ = text_img('Add a comment…', int(40 * s), (235, 235, 245), 'Medium', shadow=False)
        over(frame, im, x0 + 120 * s - pad, y0 + h / 2 - im.height / 2, vis * 0.7)
    if typed and int(t * 2.2) % 2 == 0 and len(typed) < 4:
        cv2.line(frame, (int(x0 + 125 * s + 40 * s * len(typed)), int(y0 + 35 * s)), (int(x0 + 125 * s + 40 * s * len(typed)), int(y0 + h - 35 * s)), (255, 255, 255), 3)
    # post button
    posted = t > 55.35
    btn = pill('Posted' if posted else 'Post', int(32 * s), fill=(110, 240, 170, 140) if posted else (80, 140, 255, 170), icon='✅' if posted else None)
    over(frame, btn, x0 + w - btn.width - 22 * s, y0 + h / 2 - btn.height / 2, vis)
    # free PDF + follow chips
    for (ts, img, cx, cy) in [(55.75, pill('Free PDF in your DM', 34, icon='📄', fill=(255, 205, 92, 80)), W / 2, CARD_CY - 110),
                              (56.3, pill('Follow @Jyo.analytics', 34, icon='➕', fill=(255, 120, 190, 90)), W / 2, CARD_CY + 175)]:
        if t >= ts:
            p = ease_back((t - ts) / 0.3)
            im = np.asarray(img)
            sc = 0.7 + 0.3 * p
            im2 = cv2.resize(im, (int(im.shape[1] * sc), int(im.shape[0] * sc)))
            glass(frame, cx - im2.shape[1] / 2 - 6, cy - im2.shape[0] / 2 - 6, im2.shape[1] + 12, im2.shape[0] + 12, (im2.shape[0] + 12) // 2, clamp((t - ts) / 0.2), blur=14)
            over(frame, im2, cx - im2.shape[1] / 2, cy - im2.shape[0] / 2, clamp((t - ts) / 0.2))

# top section chip
SECTIONS = [(0.4, 13.4, '01', 'The Problem'), (13.45, 25.6, '02', 'What are Meta Ads?'), (25.7, 43.2, '03', 'Smart Targeting'),
            (43.25, 54.3, '04', 'The Strategy'), (54.35, 58, '05', 'Your Turn')]

@functools.lru_cache(None)
def section_img(num, label):
    a, pa, _ = text_img(num, 30, GOLD, 'ExtraBold', shadow=False)
    b, pb, _ = text_img(label, 30, (255, 255, 255), 'SemiBold', shadow=False)
    w = a.width - 2 * pa + 14 + b.width - 2 * pb
    im = Image.new('RGBA', (w + 2 * pa, max(a.height, b.height)), (0, 0, 0, 0))
    im.alpha_composite(a, (0, 0))
    im.alpha_composite(b, (a.width - 2 * pa + 14 + pa - pb, 0))
    return np.asarray(im), pa

def draw_section(frame, t):
    for (a, b, n, lab) in SECTIONS:
        vis, pin = env(t, a, b, 0.4, 0.25)
        if vis <= 0:
            continue
        im, pa = section_img(n, lab)
        w = im.shape[1] - 2 * pa + 56
        h = 70
        x = W / 2 - w / 2
        y = 120 - (1 - ease_out(pin)) * 40
        glass(frame, x, y, w, h, 35, vis, tint=(12, 10, 20), tint_a=0.35, blur=14)
        over(frame, im, x + 28 - pa, y + h / 2 - im.shape[0] / 2, vis)

# floating side widgets (beside the head, dodge the face)
BUBBLES = [(0.9, 5.3, '🥻', 0), (1.4, 5.3, '👗', 1), (5.9, 8.3, '❤️', 1), (8.9, 13.2, '❓', 0),
           (16.4, 19.7, '📘', 0), (17.3, 19.7, '📸', 1), (20.3, 25.4, '💰', 1),
           (26.0, 29.3, '🏙️', 1), (29.8, 36.8, '🎯', 0), (34.6, 36.8, '✅', 1), (37.3, 43.0, '🚀', 1),
           (43.5, 46.6, '🛑', 0), (47.0, 51.3, '🏆', 1), (51.7, 54.2, '🎓', 0), (54.5, 57.7, '📩', 1)]

def draw_bubbles(frame, t, face):
    fx0, fy0, fx1, fy1 = face
    for i, (a, b, ic, side) in enumerate(BUBBLES):
        vis, pin = env(t, a, b, 0.35, 0.25)
        if vis <= 0:
            continue
        sz = 132
        bob = math.sin((t - a) * 2.2 + i) * 10
        if side == 1:
            x = max(fx1 + 40, W - sz - 30)
            x = min(x, W - sz - 18)
        else:
            x = min(fx0 - sz - 40, 30)
            x = max(x, 18)
        y = 560 + (i % 2) * 120 + bob + (1 - ease_out(pin)) * 40
        # if it would hit the face box, slide it up above the head band
        if x < fx1 + 10 and x + sz > fx0 - 10 and y < fy1 and y + sz > fy0:
            continue
        s = 0.6 + 0.4 * ease_back(pin)
        ss = int(sz * s)
        cx, cy = x + sz / 2, y + sz / 2
        glass(frame, cx - ss / 2, cy - ss / 2, ss, ss, int(ss * 0.3), vis, tint=(255, 255, 255), tint_a=0.12, blur=16)
        e = np.asarray(emoji(ic, int(ss * 0.56)))
        over(frame, e, cx - e.shape[1] / 2, cy - e.shape[0] / 2, vis)

# ---------------------------------------------------------------- camera: zoom + glass-wipe transitions
ZOOMS = [(13.45, 15.5, 1.10), (25.85, 29.5, 1.06), (46.9, 51.5, 1.08), (54.3, 57.8, 1.07)]

def zoom_at(t):
    z = 1.0
    for (a, b, m) in ZOOMS:
        if a <= t <= b:
            p = min(ease_io((t - a) / 0.6), ease_io((b - t) / 0.5))
            if (a, b) == (46.9, 51.5) or (a, b) == (54.3, 57.8):  # slow push
                p = ease_io((t - a) / (b - a)) * ease_io((b - t) / 0.4) if b < 57 else ease_io((t - a) / (b - a))
            z = max(z, 1 + (m - 1) * p)
    return z

WIPES = [13.42, 25.62, 43.22, 54.3]

def glass_wipe(frame, t):
    for t0 in WIPES:
        p = (t - t0) / 0.5
        if not (0 <= p <= 1):
            continue
        p = ease_io(p)
        bw = 320
        cx = -bw - 400 + p * (W + 2 * bw + 800)
        small = cv2.resize(frame, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 4)
        bl = cv2.resize(small, (W, H)) * 0.92 + 26
        yy, xx = np.mgrid[0:H:4, 0:W:4]
        d = (xx + (yy - H / 2) * 0.35) - cx
        m = np.clip(1 - np.abs(d) / bw, 0, 1) ** 0.6
        edge = np.exp(-((np.abs(d) - bw * 0.85) / 10) ** 2) * 0.5
        m = cv2.resize(m.astype(np.float32), (W, H))[..., None]
        edge = cv2.resize(edge.astype(np.float32), (W, H))[..., None]
        frame[:] = frame * (1 - m) + bl * m
        frame[:] = frame * (1 - edge) + 255 * edge

# ---------------------------------------------------------------- face tracking
class Face:
    def __init__(self):
        self.det = cv2.FaceDetectorYN.create(f'{SKILL}/models/yunet.onnx', '', (W // 2, H // 2), 0.6)
        self.box = np.array([300, 420, 780, 1000], np.float32)

    def update(self, frame_u8):
        small = cv2.resize(frame_u8, (W // 2, H // 2))
        _, f = self.det.detect(small)
        if f is not None and len(f):
            x, y, w, h = f[0][:4] * 2
            b = np.array([x - w * 0.2, y - h * 0.35, x + w * 1.2, y + h * 1.15], np.float32)
            self.box = self.box * 0.7 + b * 0.3
        return self.box

# ---------------------------------------------------------------- main
def process(frame_u8, t, face):
    box = face.update(frame_u8)
    z = zoom_at(t)
    if z > 1.001:
        cx = (box[0] + box[2]) / 2
        cy = (box[1] + box[3]) / 2
        M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy]])
        frame_u8 = cv2.warpAffine(frame_u8, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        box = (box - np.array([cx, cy, cx, cy])) * z + np.array([cx, cy, cx, cy])
    f = frame_u8.astype(np.float32)
    glass_wipe(f, t)
    draw_section(f, t)
    draw_bubbles(f, t, box)
    for c in CARDS:
        c.render(f, t)
    draw_cta(f, t)
    draw_caption(f, t)
    return np.clip(f, 0, 255).astype(np.uint8)

def main():
    src, wav, out = sys.argv[1:4]
    stills = None
    rng = None
    if '--stills' in sys.argv:
        stills = [float(v) for v in sys.argv[sys.argv.index('--stills') + 1].split(',')]
    if '--range' in sys.argv:
        rng = [float(v) for v in sys.argv[sys.argv.index('--range') + 1].split(',')]
    cap = cv2.VideoCapture(src)
    face = Face()
    if stills:
        for st in stills:
            # warm the face tracker on a few frames before the still
            for k in range(8, -1, -1):
                cap.set(cv2.CAP_PROP_POS_MSEC, max(0, st - k / FPS) * 1000)
                ok, fr = cap.read()
                face.update(fr)
            img = process(fr, st, face)
            cv2.imwrite(out.replace('.png', f'_{st:05.2f}.png'), cv2.resize(img, (540, 960), interpolation=cv2.INTER_AREA))
        return
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    a_s = rng[0] if rng else 0
    if rng:
        cap.set(cv2.CAP_PROP_POS_MSEC, a_s * 1000)
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if rng:
        cmd += ['-ss', str(a_s), '-t', str(rng[1] - a_s)]
    cmd += ['-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
            '-profile:v', 'high', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-movflags', '+faststart', '-shortest', out]
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        t = a_s + i / FPS
        if rng and t > rng[1]:
            break
        pipe.stdin.write(process(fr, t, face).tobytes())
        i += 1
        if i % 150 == 0:
            print(f'{t:5.1f}s', flush=True)
    pipe.stdin.close()
    pipe.wait()
    print('done', i, 'frames')

if __name__ == '__main__':
    main()
