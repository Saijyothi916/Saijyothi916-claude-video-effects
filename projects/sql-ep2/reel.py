#!/usr/bin/env python3
"""SQL Series Episode 2 (Tables, Columns, Rows): DSLR-look finish + paper-cutout teaching graphics.

usage: reel.py <stabilised_graded.mp4> <voice_and_music.wav> <out.mp4> [--still t1,t2,... --stilldir DIR]

The input is the speaker's ORIGINAL footage (already stabilised + colour graded with ffmpeg).
This script only adds: subject-aware background softening (DSLR shallow depth of field),
a gentle vignette, the educational graphics and the Telugu/English captions. The face is
never replaced or generated; every graphic lives below the chin or beside the head.
"""
import math, os, subprocess, sys, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
FONTS = os.environ.get('REEL_FONTS', '/tmp/claude-0/fonts')
W, H, FPS = 1080, 1920, 30

# ---------------------------------------------------------------- fonts
_fc = {}
def font(name, size, wght=None):
    key = (name, size, wght)
    if key not in _fc:
        path = {'te': f'{FONTS}/BalooTammudu2.ttf', 'hand': f'{FONTS}/PatrickHand-Regular.ttf',
                'black': f'{ROOT}/fonts/ArchivoBlack-Regular.ttf', 'mono': f'{ROOT}/fonts/SpaceMono-Bold.ttf',
                'inter': f'{ROOT}/fonts/Inter.ttf', 'anton': f'{ROOT}/fonts/Anton-Regular.ttf'}[name]
        f = ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM)
        if wght:
            try: f.set_variation_by_axes([wght])
            except Exception: pass
        _fc[key] = f
    return _fc[key]

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp(x); return 3 * x * x - 2 * x * x * x
def back(x, s=1.7):
    x = clamp(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def prog(t, t0, dur): return clamp((t - t0) / dur)
def life(t, t0, t1, fin=0.28, fout=0.22):
    """0..1 visibility of an element living from t0 to t1."""
    if t < t0 or t > t1 + fout: return 0.0
    return min(ease_out((t - t0) / fin), 1 - ease_in_out((t - t1) / fout) if t > t1 else 1.0)

# ---------------------------------------------------------------- paper helpers
RNG = np.random.default_rng(7)

def paper_tex(w, h, base=(250, 246, 236), amt=7, seed=1):
    r = np.random.default_rng(seed)
    n = r.normal(0, 1, (h // 4 + 1, w // 4 + 1)).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    fine = r.normal(0, 0.6, (h, w)).astype(np.float32)
    v = (n * 0.6 + fine) * amt
    arr = np.clip(np.array(base, np.float32)[None, None, :] + v[..., None], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, 'RGB').convert('RGBA')

def torn_mask(w, h, jag=3.0, seed=3, radius=10):
    """Paper-cut edge: a rounded rect whose border wobbles like hand-cut paper."""
    r = np.random.default_rng(seed)
    pts = []
    def edge(x0, y0, x1, y1, n):
        for i in range(n):
            k = i / n; x = x0 + (x1 - x0) * k; y = y0 + (y1 - y0) * k
            pts.append((x + r.normal(0, jag), y + r.normal(0, jag)))
    m = jag * 2 + 2
    edge(m, m, w - m, m, max(8, w // 22)); edge(w - m, m, w - m, h - m, max(8, h // 22))
    edge(w - m, h - m, m, h - m, max(8, w // 22)); edge(m, h - m, m, m, max(8, h // 22))
    im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).polygon(pts, fill=255)
    return im.filter(ImageFilter.GaussianBlur(0.8))

def cutout(img, border=9, shadow=(10, 14), blur=12, sh_alpha=110, outline=(255, 255, 255)):
    """Sticker / paper-cutout look: white cut border + soft drop shadow. Returns bigger RGBA."""
    pad = border + blur * 2 + max(shadow)
    w, h = img.size; W2, H2 = w + pad * 2, h + pad * 2
    a = Image.new('L', (W2, H2), 0); a.paste(img.split()[3], (pad, pad))
    if border:
        k = border * 2 + 1
        big = Image.fromarray(cv2.dilate(np.array(a), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))))
    else:
        big = a
    sh = Image.new('L', (W2, H2), 0); sh.paste(big, shadow)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: v * sh_alpha // 255)
    out = Image.new('RGBA', (W2, H2), (0, 0, 0, 0))
    out.paste(Image.new('RGBA', (W2, H2), (20, 16, 30, 255)), (0, 0), sh)
    if border: out.paste(Image.new('RGBA', (W2, H2), outline + (255,)), (0, 0), big)
    out.alpha_composite(img, (pad, pad))
    out.info['pad'] = pad
    return out

def place(layer, img, cx, cy, scale=1.0, angle=0.0, alpha=1.0):
    """Composite img centred at (cx, cy) with scale / rotation / opacity."""
    if alpha <= 0.003 or scale <= 0.01: return
    im = img
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if abs(angle) > 0.05:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    x, y = int(round(cx - im.width / 2)), int(round(cy - im.height / 2))
    # clip to layer
    sx, sy = max(0, -x), max(0, -y); ex, ey = min(im.width, W - x), min(im.height, H - y)
    if ex <= sx or ey <= sy: return
    layer.alpha_composite(im.crop((sx, sy, ex, ey)), (x + sx, y + sy))

def text_w(f, s): return f.getlength(s)

# ---------------------------------------------------------------- the shared table geometry
TX, TY, TW = 50, 1192, 980          # table card on screen
TITLE_H, HEAD_H, ROW_H = 58, 76, 70
COLS = [420, 280, 280]
COLX = [0, 420, 700, 980]
NROWS = 4
TH = TITLE_H + HEAD_H + ROW_H * NROWS   # 396
STUDENTS = [('Ravi', '01', '85'), ('Sita', '02', '92'), ('Kiran', '03', '78'), ('Anu', '04', '88')]

def register_page():
    """Hand-written school attendance register page (same geometry as the SQL table)."""
    im = paper_tex(TW, TH, (251, 248, 238), 6, seed=11)
    d = ImageDraw.Draw(im)
    for y in range(TITLE_H + 6, TH, 33):                      # ruled notebook lines
        d.line([(0, y), (TW, y)], fill=(160, 190, 225, 150), width=2)
    d.line([(52, 0), (52, TH)], fill=(220, 80, 80, 170), width=3)  # red margin
    # title band
    d.text((72, 8), 'ATTENDANCE REGISTER', font=font('hand', 40), fill=(30, 40, 90, 255))
    d.text((TW - 220, 12), 'Class VIII-A', font=font('hand', 34), fill=(150, 40, 40, 255))
    ink = (18, 30, 100, 255)
    y0 = TITLE_H
    d.rectangle([4, y0, TW - 4, TH - 4], outline=ink, width=3)
    d.line([(4, y0 + HEAD_H), (TW - 4, y0 + HEAD_H)], fill=ink, width=3)
    for cx in COLX[1:-1]: d.line([(cx, y0), (cx, TH - 4)], fill=ink, width=3)
    heads = ['Student Name', 'Roll Number', 'Marks']
    for i, hd in enumerate(heads):
        f = font('hand', 42); tw = text_w(f, hd)
        d.text((COLX[i] + (COLS[i] - tw) / 2, y0 + 12), hd, font=f, fill=(20, 20, 30, 255))
    for r, row in enumerate(STUDENTS):
        yy = y0 + HEAD_H + r * ROW_H
        if r: d.line([(4, yy), (TW - 4, yy)], fill=(28, 44, 120, 110), width=2)
        for i, cell in enumerate(row):
            f = font('hand', 48); tw = text_w(f, cell)
            x = COLX[i] + (30 if i == 0 else (COLS[i] - tw) / 2)
            d.text((x + 50 * (i == 0), yy + 8), cell, font=f, fill=ink)
    im.putalpha(Image.fromarray(np.minimum(np.array(im.split()[3]), np.array(torn_mask(TW, TH, 2.2, 5)))))
    return im

def sql_table():
    """Clean digital SQL table, same geometry as the paper register."""
    im = Image.new('RGBA', (TW, TH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, TW - 1, TH - 1], 22, fill=(16, 27, 48, 255))
    d.rounded_rectangle([0, 0, TW - 1, TITLE_H + 10], 22, fill=(27, 42, 70, 255))
    d.rectangle([0, TITLE_H - 4, TW - 1, TITLE_H], fill=(27, 42, 70, 255))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([22 + i * 30, 20, 40 + i * 30, 38], fill=c + (255,))
    d.text((128, 12), 'TABLE: students', font=font('mono', 30), fill=(150, 230, 220, 255))
    y0 = TITLE_H
    d.rectangle([0, y0, TW - 1, y0 + HEAD_H], fill=(20, 184, 166, 255))
    heads = ['student_name', 'roll_no', 'marks']
    for i, hd in enumerate(heads):
        f = font('mono', 34); tw = text_w(f, hd)
        d.text((COLX[i] + (COLS[i] - tw) / 2, y0 + 15), hd, font=f, fill=(255, 255, 255, 255))
    for r, row in enumerate(STUDENTS):
        yy = y0 + HEAD_H + r * ROW_H
        d.rectangle([0, yy, TW - 1, yy + ROW_H - (r == NROWS - 1) * 0], fill=((22, 36, 62, 255) if r % 2 else (16, 27, 48, 255)))
        for i, cell in enumerate(row):
            f = font('inter', 40, 600); tw = text_w(f, cell)
            d.text((COLX[i] + (COLS[i] - tw) / 2, yy + 12), cell, font=f, fill=(232, 240, 255, 255))
    for cx in COLX[1:-1]: d.line([(cx, y0), (cx, TH - 2)], fill=(60, 86, 130, 255), width=2)
    for r in range(1, NROWS):
        yy = y0 + HEAD_H + r * ROW_H; d.line([(0, yy), (TW, yy)], fill=(44, 64, 100, 255), width=1)
    # round off bottom corners again
    m = Image.new('L', (TW, TH), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, TW - 1, TH - 1], 22, fill=255)
    im.putalpha(Image.fromarray(np.minimum(np.array(im.split()[3]), np.array(m))))
    return im

def register_cover():
    w, h = TW, TH
    im = paper_tex(w, h, (128, 30, 42), 9, seed=21); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 46, h], fill=(90, 18, 28, 255))                 # spine
    for y in range(30, h, 46): d.ellipse([16, y, 30, y + 14], fill=(210, 200, 190, 255))
    lw, lh = 560, 170; lx, ly = (w - lw) // 2 + 20, (h - lh) // 2
    lab = paper_tex(lw, lh, (246, 238, 214), 6, seed=4); ld = ImageDraw.Draw(lab)
    ld.rectangle([8, 8, lw - 9, lh - 9], outline=(128, 30, 42, 255), width=3)
    for i, s in enumerate(['ATTENDANCE', 'REGISTER']):
        f = font('black', 50); tw = text_w(f, s); ld.text(((lw - tw) / 2, 18 + i * 66), s, font=f, fill=(60, 20, 26, 255))
    im.alpha_composite(lab, (lx, ly))
    im.putalpha(torn_mask(w, h, 1.5, 9))
    return im

def db_icon(size=190):
    w, h = size, int(size * 1.25)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    ry = int(w * 0.17); top = ry + 4; seg = (h - 2 * ry - 8) // 3
    body = (40, 120, 230, 255); dark = (26, 84, 176, 255); lid = (120, 185, 255, 255)
    for i in range(3):
        y = top + seg * (2 - i)
        d.rectangle([4, y, w - 5, y + seg], fill=body if i % 2 == 0 else (52, 136, 240, 255))
        d.ellipse([4, y + seg - ry, w - 5, y + seg + ry], fill=body if i % 2 == 0 else (52, 136, 240, 255))
        d.arc([4, y - ry, w - 5, y + ry], 0, 180, fill=dark, width=5)
    d.ellipse([4, top - ry, w - 5, top + ry], fill=lid)
    d.ellipse([w * 0.3, top - ry * 0.45, w * 0.7, top + ry * 0.45], fill=(170, 212, 255, 255))
    for i in range(3):
        y = top + seg * i + seg // 2 + 8
        d.ellipse([w - 44, y - 7, w - 30, y + 7], fill=(140, 255, 170, 255))
    return im

def chip(txt, col):
    f = font('mono', 26); tw = int(text_w(f, txt)) + 26
    im = Image.new('RGBA', (tw, 46), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, tw - 1, 45], 10, fill=col + (255,))
    d.text((13, 5), txt, font=f, fill=(255, 255, 255, 255))
    return im

def tag(text, bg, fg=(20, 20, 30), size=54, fname='black', pad=(30, 16), seed=2):
    f = font(fname, size); tw = int(text_w(f, text)); bb = f.getbbox(text)
    w, h = tw + pad[0] * 2, (bb[3] - bb[1]) + pad[1] * 2 + 6
    im = paper_tex(w, h, bg, 6, seed=seed); d = ImageDraw.Draw(im)
    d.text((pad[0], pad[1] - bb[1] + 3), text, font=f, fill=fg + (255,))
    im.putalpha(torn_mask(w, h, 1.6, seed))
    return cutout(im, border=7, shadow=(6, 9), blur=8, sh_alpha=120)

def recap_strip(key, rest, bg, icon, seed):
    w, h = 900, 128
    im = paper_tex(w, h, bg, 6, seed=seed); d = ImageDraw.Draw(im)
    # mini icon
    ix, iy, s = 26, 22, 84
    d.rounded_rectangle([ix, iy, ix + s, iy + s], 12, fill=(255, 255, 255, 230), outline=(40, 40, 60, 255), width=3)
    g = s / 3
    for k in range(1, 3):
        d.line([(ix + k * g, iy), (ix + k * g, iy + s)], fill=(40, 40, 60, 255), width=2)
        d.line([(ix, iy + k * g), (ix + s, iy + k * g)], fill=(40, 40, 60, 255), width=2)
    hl = (255, 120, 60, 200)
    if icon == 'table': d.rounded_rectangle([ix + 3, iy + 3, ix + s - 3, iy + s - 3], 10, outline=hl, width=6)
    if icon == 'col': d.rectangle([ix + 3, iy + 3, ix + g, iy + s - 3], fill=hl)
    if icon == 'row': d.rectangle([ix + 3, iy + g, ix + s - 3, iy + 2 * g], fill=hl)
    fk = font('black', 54); fr = font('hand', 50)
    x = 136; d.text((x, 26), key, font=fk, fill=(25, 25, 40, 255)); x += text_w(fk, key) + 16
    d.text((x, 28), '= ' + rest, font=fr, fill=(30, 40, 110, 255))
    im.putalpha(torn_mask(w, h, 1.8, seed))
    return cutout(im, border=8, shadow=(8, 12), blur=10, sh_alpha=120)

def notebook():
    w, h = 400, 300
    im = paper_tex(w, h, (34, 110, 190), 8, seed=31); d = ImageDraw.Draw(im)
    for y in range(18, h - 10, 30): d.ellipse([10, y, 30, y + 16], fill=(230, 230, 235, 255)); d.line([(20, y + 8), (46, y + 8)], fill=(200, 200, 210, 255), width=4)
    lab = paper_tex(260, 130, (250, 246, 232), 5, seed=6); ld = ImageDraw.Draw(lab)
    f = font('black', 74); tw = text_w(f, 'SQL'); ld.text(((260 - tw) / 2, 8), 'SQL', font=f, fill=(34, 80, 150, 255))
    f2 = font('hand', 30); s = 'Notebook'; ld.text(((260 - text_w(f2, s)) / 2, 88), s, font=f2, fill=(90, 90, 110, 255))
    im.alpha_composite(lab, (95, 80))
    im.putalpha(torn_mask(w, h, 1.4, 12))
    return cutout(im, border=8)

def key_icon():
    w, h = 420, 170
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    gold, dark, hi = (236, 176, 40, 255), (176, 120, 20, 255), (255, 222, 120, 255)
    d.ellipse([6, 10, 156, 160], fill=gold, outline=dark, width=6)
    d.ellipse([52, 56, 110, 114], fill=(0, 0, 0, 0), outline=dark, width=6)
    d.rectangle([150, 70, 400, 102], fill=gold, outline=dark, width=5)
    for x0, dh in [(300, 40), (346, 56)]:
        d.rectangle([x0, 100, x0 + 32, 100 + dh], fill=gold, outline=dark, width=5)
    d.arc([22, 24, 140, 146], 200, 260, fill=hi, width=8)
    # punch the hole
    a = np.array(im.split()[3]); mm = np.zeros_like(a); cv2.circle(mm, (81, 85), 26, 255, -1); a[mm > 0] = 0; im.putalpha(Image.fromarray(a))
    return cutout(im, border=9)

# ---------------------------------------------------------------- captions
KEYWORDS = {'Database', 'data', 'store', 'Table', 'Tables', 'SQL', 'Column', 'column', 'Row', 'Record',
            'register', 'category', 'Primary', 'Key', 'vertically', 'Horizontally', 'school', 'attendance',
            'student', "student's", 'names', 'roll', 'numbers', 'marks', 'organise', 'simple', 'information',
            'details', 'complete', 'place', 'Next', 'episode', 'See!'}
STRONG = {'Database', 'Table', 'Tables', 'SQL', 'Column', 'column', 'Row', 'Record', 'Primary', 'Key'}

def caption_img(text, size=60, maxw=1010):
    while size > 46 and text_w(font('te', size, 800), text) > maxw: size -= 2
    f = font('te', size, 800)
    words = text.split(' '); lines, cur = [], []
    sp = text_w(f, ' ')
    for wd in words:
        trial = ' '.join(cur + [wd])
        if cur and text_w(f, trial) > maxw: lines.append(cur); cur = [wd]
        else: cur.append(wd)
    lines.append(cur)
    lh = int(size * 1.32)
    img = Image.new('RGBA', (W, lh * len(lines) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
    for li, ln in enumerate(lines):
        total = sum(text_w(f, w_) for w_ in ln) + sp * (len(ln) - 1)
        x = (W - total) / 2; y = 14 + li * lh
        for wd in ln:
            core = wd.strip(',.!?')
            col = (255, 214, 64) if core in STRONG else ((150, 236, 255) if core in KEYWORDS or wd in KEYWORDS else (255, 255, 255))
            sd.text((x + 3, y + 5), wd, font=f, fill=(0, 0, 0, 190), stroke_width=7, stroke_fill=(0, 0, 0, 190))
            d.text((x, y), wd, font=f, fill=col + (255,), stroke_width=6, stroke_fill=(18, 18, 28, 255))
            x += text_w(f, wd) + sp
    sh = sh.filter(ImageFilter.GaussianBlur(6)); sh.alpha_composite(img)
    return sh

# Exact dialogue, in spoken order, timed to the real audio (Whisper word timestamps + silence map).
CAPTIONS = [
    (0.00, 1.90, 'Database అంటే data store'),
    (1.90, 3.75, 'చేసే place అని తెలుసుకున్నాం కదా!'),
    (3.88, 5.02, 'మరి ఆ Database లో'),
    (5.02, 6.38, 'Table అంటే ఏంటి?'),
    (6.42, 7.50, 'మన school attendance'),
    (7.50, 8.60, 'register గుర్తుందా?'),
    (8.60, 11.12, 'అందులో student names ఒక column లో,'),
    (11.12, 12.85, 'roll numbers ఇంకో column లో,'),
    (12.85, 14.45, 'marks మరొక column లో ఉంటాయి.'),
    (14.60, 16.50, 'అదే విధంగా SQL లో కూడా'),
    (16.50, 19.00, 'data ని Tables రూపంలో organise చేస్తాం.'),
    (19.06, 20.80, 'ఇక్కడ vertically ఉండే'),
    (20.80, 22.30, 'information ని Column అంటాం.'),
    (22.40, 23.70, 'Horizontally ఉండే ప్రతి'),
    (23.70, 25.46, "student's details ని Row లేదా Record అంటాం."),
    (25.50, 26.58, 'ఇప్పుడు గుర్తుపెట్టుకోండి!'),
    (26.58, 28.40, 'Table అంటే మొత్తం register,'),
    (28.40, 30.45, 'Column అంటే ఒక category,'),
    (30.45, 32.84, "Row అంటే ఒక student's complete information."),
    (32.84, 35.10, 'See! SQL ఎంత simple గా ఉందో!'),
    (35.12, 36.88, 'Next episode లో Primary Key'),
    (36.88, 39.60, 'అంటే ఏంటో తెలుసుకుందాం!'),
]
CAP_Y = 1004   # top of the caption block (just under the chin, above the teaching card)

# ---------------------------------------------------------------- key times (seconds, from the audio)
T = dict(s1=0.0, s2=3.88, cover_open=5.0, s3=6.42, s4=8.6, names=9.32, roll=11.14, marks=12.85,
         s5=14.6, sql_word=15.55, s6=19.06, vert=19.7, colw=21.18, s7=22.0, horiz=22.44, roww=24.5,
         s8=25.5, s9=26.58, recap_col=28.4, recap_row=30.45, s10=32.84, s11=35.12, pk=36.5, end=39.63)

class Assets:
    def __init__(self):
        self.page = register_page(); self.table = sql_table(); self.cover = register_cover()
        self.page_c = cutout(self.page, border=10); self.table_c = cutout(self.table, border=0, sh_alpha=140)
        self.db = cutout(db_icon(), border=9)
        self.chips = [cutout(chip(s, c), border=5, shadow=(4, 6), blur=5) for s, c in
                      [('101', (232, 93, 117)), ('abc', (244, 162, 54)), ('A+', (64, 176, 120))]]
        self.ep = tag('SQL  •  EPISODE 2', (255, 222, 90), size=34, seed=8)
        self.col_tag = tag('COLUMN', (255, 214, 64), size=52, seed=13)
        self.row_tag = tag('ROW / RECORD', (130, 232, 190), size=52, seed=14)
        self.recap = [recap_strip('TABLE', 'Complete Register', (255, 236, 140), 'table', 41),
                      recap_strip('COLUMN', 'Category', (190, 236, 210), 'col', 42),
                      recap_strip('ROW', 'Complete Student Details', (255, 200, 210), 'row', 43)]
        self.nb = notebook(); self.key = key_icon()
        self.next1 = tag('NEXT EPISODE:', (255, 255, 255), size=40, fname='black', seed=15)
        self.next2 = tag('PRIMARY KEY', (255, 214, 64), size=72, fname='black', seed=16)
        self.hl = [tag(s, (255, 236, 120), size=42, fname='hand', seed=50 + i) for i, s in enumerate(['Student Name', 'Roll Number', 'Marks'])]
        self.caps = [(a, b, caption_img(s)) for a, b, s in CAPTIONS]
        self.vign = self._vignette()

    def _vignette(self):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.42) / (H * 0.7)) ** 2)
        return (1 - 0.22 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)

# ---------------------------------------------------------------- per-frame graphics
def draw_highlight_col(layer, i, p, color=(255, 230, 0), alpha=0.42, glow=False, y_top=None):
    """Marker sweeps down one vertical column (p = 0..1)."""
    if p <= 0: return
    x0 = TX + COLX[i] + 6; x1 = TX + COLX[i + 1] - 6
    ya = TY + TITLE_H + 4 if y_top is None else y_top; yb = TY + TH - 6
    ye = ya + (yb - ya) * ease_out(p)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    if glow:
        d.rounded_rectangle([x0 - 6, ya - 6, x1 + 6, ye + 6], 14, outline=color + (255,), width=8)
        g = ov.filter(ImageFilter.GaussianBlur(10)); layer.alpha_composite(g)
        d.rounded_rectangle([x0, ya, x1, ye], 10, fill=color + (int(255 * alpha * 0.5),))
    else:
        d.rectangle([x0, ya, x1, ye], fill=color + (int(255 * alpha),))
    layer.alpha_composite(ov)

def draw_highlight_row(layer, r, p, color=(80, 240, 170), alpha=0.3):
    if p <= 0: return
    y0 = TY + TITLE_H + HEAD_H + r * ROW_H + 3; y1 = y0 + ROW_H - 6
    xa, xb = TX + 4, TX + TW - 4; xe = xa + (xb - xa) * ease_out(p)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle([xa - 6, y0 - 6, xe + 6, y1 + 6], 14, outline=color + (255,), width=8)
    g = ov.filter(ImageFilter.GaussianBlur(10)); layer.alpha_composite(g)
    d.rounded_rectangle([xa, y0, xe, y1], 10, fill=color + (int(255 * alpha),))
    layer.alpha_composite(ov)

def arrow(layer, x0, y0, x1, y1, col=(255, 255, 255), wdt=7, p=1.0):
    if p <= 0: return
    d = ImageDraw.Draw(layer)
    xe, ye = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
    d.line([(x0, y0), (xe, ye)], fill=(20, 20, 30, 200), width=wdt + 5)
    d.line([(x0, y0), (xe, ye)], fill=col + (255,), width=wdt)
    if p > 0.85:
        ang = math.atan2(ye - y0, xe - x0); L = 26
        pts = [(xe, ye), (xe - L * math.cos(ang - 0.5), ye - L * math.sin(ang - 0.5)),
               (xe - L * math.cos(ang + 0.5), ye - L * math.sin(ang + 0.5))]
        d.polygon(pts, fill=col + (255,), outline=(20, 20, 30, 200))

def draw_check(layer, cx, cy, s, p):
    if p <= 0: return
    pts = [(cx - s * 0.45, cy), (cx - s * 0.12, cy + s * 0.33), (cx + s * 0.5, cy - s * 0.38)]
    L1 = math.dist(pts[0], pts[1]); L2 = math.dist(pts[1], pts[2]); want = (L1 + L2) * ease_out(p)
    path = [pts[0]]
    if want <= L1: path.append((pts[0][0] + (pts[1][0] - pts[0][0]) * want / L1, pts[0][1] + (pts[1][1] - pts[0][1]) * want / L1))
    else:
        k = (want - L1) / L2; path += [pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * k, pts[1][1] + (pts[2][1] - pts[1][1]) * k)]
    d = ImageDraw.Draw(layer)
    d.line(path, fill=(255, 255, 255, 255), width=int(s * 0.2), joint='curve')
    d.line(path, fill=(46, 196, 110, 255), width=int(s * 0.13), joint='curve')

def graphics(t, A):
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    tcx, tcy = TX + TW / 2, TY + TH / 2

    # Scene 1: database recap (beside the head, upper left) + episode tag
    v = life(t, 0.15, T['s2'] - 0.1)
    if v > 0:
        pop = back(prog(t, 0.15, 0.55)); bob = math.sin(t * 2.4) * 6
        place(L, A.db, 150, 520 + bob, 0.95 * pop, -4, v)
        for k, c in enumerate(A.chips):                       # data chips drop into the database
            p = prog(t, 0.9 + k * 0.55, 0.9)
            if 0 < p < 1:
                x = 150 + (k - 1) * 60 * (1 - p); y = 260 + 230 * ease_in_out(p)
                place(L, c, x, y, 1.0 - 0.45 * p, (k - 1) * 10, v * (1 - clamp((p - 0.8) / 0.2)))
    v = life(t, 0.3, T['s2'] + 1.0)
    if v > 0: place(L, A.ep, 850, 200, 0.85 + 0.15 * ease_out(prog(t, 0.3, 0.4)), 3, v)

    # Scene 2: register appears closed, then the cover opens (hinge on the left)
    if T['s2'] <= t < T['s3'] + 0.4:
        rise = ease_out(prog(t, T['s2'], 0.45)); v = rise
        yoff = (1 - rise) * 120
        op = ease_in_out(prog(t, T['cover_open'], 0.9))
        if op > 0.02: place(L, A.page_c, tcx, tcy + yoff, 1.0, 0, v * clamp(op * 2))
        if op < 0.999:
            cw = max(1, int(TW * (1 - op)))
            sk = 1 - 0.25 * math.sin(op * math.pi)
            cov = A.cover.resize((cw, max(1, int(TH * sk))), Image.BICUBIC)
            if op > 0.5:  # back of the cover (inside) once it passes vertical
                cov = Image.composite(paper_tex(cw, cov.height, (222, 210, 190), 5, 2), cov, Image.new('L', cov.size, 0)); cov.putalpha(A.cover.resize(cov.size).split()[3])
            c2 = cutout(cov, border=6, shadow=(10, 12), blur=10)
            place(L, c2, TX + cw / 2, tcy + yoff, 1.0, 0, v)
    # Scene 3 + 4: register page, columns highlighted as they are named
    if T['s3'] + 0.4 <= t < T['sql_word'] + 0.6:
        place(L, A.page_c, tcx, tcy, 1.0, 0, 1.0)
        for i, key in enumerate(['names', 'roll', 'marks']):
            p = prog(t, T[key], 0.45)
            nxt = [T['roll'], T['marks'], T['s5']][i]
            fade = 1 - ease_in_out(prog(t, nxt, 0.35)) * 0.75   # earlier column fades to a soft tint
            if p > 0: draw_highlight_col(L, i, p, alpha=0.42 * fade)
            # the column's header pops up as a paper label while it is spoken
            if T[key] <= t < nxt + 0.3:
                hp = back(prog(t, T[key], 0.45)); fo = 1 - ease_in_out(prog(t, nxt, 0.3))
                place(L, A.hl[i], TX + COLX[i] + COLS[i] / 2, TY + TITLE_H + HEAD_H / 2 - 4, 1.05 * hp, -3 + 2 * i, fo)
    # Scene 5: register transforms into a digital SQL table (scan-line wipe)
    if T['sql_word'] - 0.05 <= t:
        p = ease_in_out(prog(t, T['sql_word'], 0.9))
        if p < 1:
            # paper above the scan line, digital below... wipe from top to bottom
            ycut = int(TH * p)
            pc = A.page_c; pad = pc.info.get('pad', 0)
            top_paper = pc.copy(); a = np.array(top_paper.split()[3]); a[:pad + ycut, :] = 0; top_paper.putalpha(Image.fromarray(a))
            place(L, top_paper, tcx, tcy, 1, 0, 1)
            tb = A.table_c; tpad = tb.info.get('pad', 0)
            dig = tb.copy(); a = np.array(dig.split()[3]); a[tpad + ycut:, :] = 0; dig.putalpha(Image.fromarray(a))
            place(L, dig, tcx, tcy, 1, 0, 1)
            d = ImageDraw.Draw(L); yy = TY + ycut
            gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
            gd.rectangle([TX - 10, yy - 5, TX + TW + 10, yy + 5], fill=(90, 255, 230, 255))
            L.alpha_composite(gl.filter(ImageFilter.GaussianBlur(9))); d.line([(TX - 6, yy), (TX + TW + 6, yy)], fill=(230, 255, 250, 255), width=3)
        elif t < T['s9'] + 0.3:
            out = 1 - ease_in_out(prog(t, T['s9'], 0.3))
            pulse = 0
            if T['s8'] <= t < T['s9']:                         # Scene 8: whole table, all rows + columns
                pulse = 0.5 + 0.5 * math.sin((t - T['s8']) * 7)
                gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
                gd.rounded_rectangle([TX - 8, TY - 8, TX + TW + 8, TY + TH + 8], 28, outline=(90, 255, 230, int(170 + 85 * pulse)), width=10)
                L.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)))
            place(L, A.table_c, tcx, tcy, 1 + 0.012 * pulse, 0, out)
            if T['s8'] <= t < T['s9']:
                d = ImageDraw.Draw(L)
                for cx in COLX[1:-1]: d.line([(TX + cx, TY + TITLE_H), (TX + cx, TY + TH - 2)], fill=(255, 214, 64, int(255 * out)), width=4)
                for r in range(0, NROWS):
                    yy = TY + TITLE_H + HEAD_H + r * ROW_H; d.line([(TX, yy), (TX + TW, yy)], fill=(90, 255, 230, int(255 * out)), width=3)
            # Scene 6: one complete vertical column
            if T['vert'] <= t < T['s7'] + 0.25:
                fo = 1 - ease_in_out(prog(t, T['s7'], 0.25))
                draw_highlight_col(L, 0, prog(t, T['vert'], 0.6) * fo + 0.0, color=(255, 214, 64), alpha=0.55, glow=True, y_top=TY + TITLE_H + 4)
                if t >= T['colw'] - 0.15:
                    cp = back(prog(t, T['colw'] - 0.15, 0.5))
                    cx = TX + COLX[0] + COLS[0] / 2
                    arrow(L, cx, TY + TH + 40, cx, TY + TH + 6, (255, 214, 64), p=ease_out(prog(t, T['colw'] - 0.15, 0.3)))
                    place(L, A.col_tag, cx, TY + TH + 74, cp, -3, fo)
            # Scene 7: one complete horizontal record
            if T['horiz'] <= t < T['s8']:
                fo = 1 - ease_in_out(prog(t, T['s8'] - 0.05, 0.2))
                draw_highlight_row(L, 1, prog(t, T['horiz'], 0.7) * fo)
                if t >= T['roww'] - 0.2:
                    rp = back(prog(t, T['roww'] - 0.2, 0.5))
                    ry = TY + TITLE_H + HEAD_H + 1 * ROW_H + ROW_H / 2
                    place(L, A.row_tag, 790, TY + TH + 74, rp, 2, fo)
                    arrow(L, 930, TY + TH + 36, 990, ry + 28, (130, 232, 190), p=ease_out(prog(t, T['roww'] - 0.2, 0.35)) * fo)

    # Scene 9: three paper-cutout definitions
    if T['s9'] <= t < T['s10'] + 0.3:
        out = 1 - ease_in_out(prog(t, T['s10'], 0.3))
        for k, key in enumerate(['s9', 'recap_col', 'recap_row']):
            p = prog(t, T[key], 0.5)
            if p > 0:
                y = 1238 + k * 150; x = W / 2 + (1 - ease_out(p)) * (-700 if k % 2 == 0 else 700)
                place(L, A.recap[k], x, y, 1.0, [-1.5, 1.2, -0.8][k], out * clamp(p * 3))
    # Scene 10: SQL notebook + check mark
    if T['s10'] <= t < T['s11'] + 0.3:
        out = 1 - ease_in_out(prog(t, T['s11'], 0.3)); p = back(prog(t, T['s10'], 0.55))
        place(L, A.nb, W / 2 - 70, 1395 + math.sin(t * 2.2) * 5, p, -4 + 2 * math.sin(t * 1.5), out)
        if out > 0.5:
            cl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); draw_check(cl, W / 2 + 200, 1340, 190, prog(t, T['s10'] + 0.35, 0.6))
            if out < 1: a = cl.split()[3].point(lambda v: int(v * out)); cl.putalpha(a)
            L.alpha_composite(cl)
    # Scene 11: key + NEXT EPISODE: PRIMARY KEY
    if t >= T['s11']:
        p = back(prog(t, T['s11'], 0.6)); sw = math.sin((t - T['s11']) * 2.6) * 7 * (1 - 0.5 * prog(t, T['s11'], 3))
        place(L, A.key, W / 2, 1270, p, 12 + sw, 1)
        place(L, A.next1, W / 2, 1420, back(prog(t, T['s11'] + 0.2, 0.5)), -2, clamp(prog(t, T['s11'] + 0.2, 0.2)))
        p2 = back(prog(t, T['pk'], 0.55))
        place(L, A.next2, W / 2, 1530, p2, 2, clamp(prog(t, T['pk'], 0.2)))

    # captions (always on top)
    for a, b, im in A.caps:
        if a - 0.02 <= t < b:
            p = ease_out(prog(t, a, 0.16))
            place(L, im, W / 2, CAP_Y + im.height / 2 + (1 - p) * 18, 0.94 + 0.06 * p, 0, min(1, p * 1.5))
    return L

# ---------------------------------------------------------------- DSLR finish
class Seg:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions
        self.mp = mp
        self.seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(ROOT, 'models', 'selfie_segmenter.tflite')),
            running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
        self.prev = None

    def __call__(self, rgb, ms):
        sm = cv2.resize(rgb, (540, 960), interpolation=cv2.INTER_AREA)
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(sm))
        m = self.seg.segment_for_video(img, ms).confidence_masks[-1].numpy_view().astype(np.float32)
        m = m.reshape(m.shape[0], m.shape[1])
        if m.shape != (960, 540): m = cv2.resize(m, (540, 960))
        I = cv2.cvtColor(sm, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
        r, eps = 8, 2e-3; box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
        mI, mp_ = box(I), box(m); a = (box(I * m) - mI * mp_) / (box(I * I) - mI * mI + eps); b = mp_ - a * mI
        m = np.clip(box(a) * I + box(b), 0, 1)
        m = np.clip((m - 0.5) * 1.5 + 0.5, 0, 1)
        m = cv2.dilate(m, np.ones((5, 5), np.uint8))           # keep hair edges sharp
        if self.prev is not None: m = 0.6 * m + 0.4 * self.prev
        self.prev = m
        return cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR)

def finish(rgb, mask, A):
    f = rgb.astype(np.float32)
    bg = cv2.GaussianBlur(f, (0, 0), 4.2)                      # gentle lens blur: location stays recognisable
    m = mask[..., None]
    out = f * m + bg * (1 - m)
    out *= A.vign
    return out

# ---------------------------------------------------------------- main
def main():
    args = sys.argv[1:]
    stills = None
    if '--still' in args:
        i = args.index('--still'); stills = [float(x) for x in args[i + 1].split(',')]; del args[i:i + 2]
    stilldir = None
    if '--stilldir' in args:
        i = args.index('--stilldir'); stilldir = args[i + 1]; del args[i:i + 2]
    src, audio, out = args
    A = Assets(); seg = Seg()
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = None
    if stills is None:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
                                '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                                '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    n = 0; want = sorted(int(round(s * FPS)) for s in stills) if stills else None
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        t = n / FPS
        if want is not None and n not in want:
            if n > want[-1]: break
            if n % 3: n += 1; continue        # keep the segmenter's temporal smoothing roughly warm
        rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        mask = seg(rgb, int(t * 1000))
        if want is not None and n not in want: n += 1; continue
        base = finish(rgb, mask, A)
        L = graphics(t, A)
        la = np.asarray(L, np.float32); a = la[..., 3:4] / 255
        frame = np.clip(base * (1 - a) + la[..., :3] * a, 0, 255).astype(np.uint8)
        if enc: enc.stdin.write(frame.tobytes())
        else: Image.fromarray(frame).save(os.path.join(stilldir, f'still_{t:05.2f}.jpg'), quality=90)
        n += 1
        if n % 60 == 0: print(f'{n} frames', flush=True)
    dec.stdout.close(); dec.wait()
    if enc: enc.stdin.close(); enc.wait()
    print('done', n)

if __name__ == '__main__':
    main()
