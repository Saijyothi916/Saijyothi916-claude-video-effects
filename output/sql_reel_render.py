#!/usr/bin/env python3
"""Composite SQL editor visuals + captions onto the graded base video.
All timings below are in ORIGINAL video seconds; mapped through the cut list."""
import subprocess, sys, math, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
SCR = '/tmp/claude-0/s/047167438722/scratchpad'
RF = '/home/user/Saijyothi916-claude-video-effects/fonts'
SEGS = [(0.35, 7.78), (7.98, 10.08), (10.40, 36.76), (37.00, 55.75)]

def new2orig(t):
    acc = 0
    for a, b in SEGS:
        if t < acc + (b - a): return a + (t - acc)
        acc += b - a
    return SEGS[-1][1]

def font(path, size, weight=None):
    f = ImageFont.truetype(path, size)
    if weight:
        try: f.set_variation_by_name(weight)
        except Exception: pass
    return f

MONT = f'{RF}/Montserrat.ttf'; INTER = f'{RF}/Inter.ttf'
TEL = f'{SCR}/fonts/NotoSansTelugu.ttf'; MONO = f'{SCR}/fonts/JetBrainsMono.ttf'

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def eob(x):  # ease out back
    x = max(0.0, min(1.0, x)); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def win(t, a, b, f=0.2):  # fade in/out window
    if t < a or t > b: return 0.0
    return min(ease((t - a) / f), ease((b - t) / f))

# ---------------------------------------------------------------- layout
SPLIT_IN, SPLIT_OUT = (10.75, 11.25), (42.15, 42.6)
SHIFT = 300          # how far the presenter moves up in split mode
PANEL_Y = 800        # top of the dark workbench panel in split mode
CARD = (36, PANEL_Y + 22, W - 36, PANEL_Y + 22 + 850)

def split_amount(t):
    if t < SPLIT_IN[0] or t > SPLIT_OUT[1]: return 0.0
    if t < SPLIT_IN[1]: return ease((t - SPLIT_IN[0]) / (SPLIT_IN[1] - SPLIT_IN[0]))
    if t > SPLIT_OUT[0]: return 1 - ease((t - SPLIT_OUT[0]) / (SPLIT_OUT[1] - SPLIT_OUT[0]))
    return 1.0

# ---------------------------------------------------------------- data
EMP = [(101, 'Ravi', 'IT', 85000), (102, 'Priya', 'HR', 62000), (103, 'Kiran', 'Finance', 120000),
       (104, 'Anjali', 'IT', 98000), (105, 'Suresh', 'Sales', 54000), (106, 'Divya', 'IT', 135000),
       (107, 'Arjun', 'Finance', 76000), (108, 'Meena', 'HR', 110000)]
SORTED = sorted(range(len(EMP)), key=lambda i: -EMP[i][3])
RANK = {e: r for r, e in enumerate(SORTED)}

# editor tokens: (text, kind, t0, t1)  kind: kw / id / num / op
QA = [[('SELECT', 'kw', 10.9, 11.15), (' * ', 'op', 11.15, 11.25), ('FROM', 'kw', 11.25, 11.45), (' Employees', 'id', 11.45, 11.8)],
      [('ORDER BY', 'kw', 17.3, 17.85), (' Salary', 'id', 19.55, 19.95), (' DESC', 'kw', 20.3, 20.6)],
      [('LIMIT', 'kw', 28.35, 28.6), (' 5', 'num', 28.62, 28.72)]]
QB = [[('SELECT', 'kw', 30.74, 31.0), (' *', 'op', 31.06, 31.14), (' FROM', 'kw', 31.5, 31.75), (' Employees', 'id', 31.8, 32.3)],
      [('ORDER BY', 'kw', 32.76, 33.3), (' Salary', 'id', 33.6, 34.0), (' DESC', 'kw', 34.2, 34.6)],
      [('LIMIT', 'kw', 35.06, 35.3), (' 5', 'num', 35.5, 35.6), (';', 'op', 36.02, 36.08)]]
KW_GLOW = {'ORDER BY': [(17.3, 21.5), (32.76, 34.7), (37.7, 39.6)], 'LIMIT': [(28.35, 29.6), (35.06, 35.9), (39.7, 41.95)],
           'SELECT': [(30.74, 31.5)], 'FROM': [(31.5, 32.4)], 'DESC': [(20.3, 24.9), (34.2, 34.7)]}
EXEC_T = 36.3
LINE_HL = [(1, 37.7, 39.6), (2, 39.7, 41.95)]

COLORS = {'kw': (12, 92, 214), 'id': (30, 30, 34), 'num': (190, 84, 10), 'op': (90, 90, 96)}
fmono = font(MONO, 34, 'Bold'); fmono_r = font(MONO, 34, 'Regular'); fgut = font(MONO, 24, 'Regular')
fui = font(INTER, 22, 'Medium'); fuib = font(INTER, 23, 'Bold'); fgrid = font(INTER, 27, 'Medium'); fgridb = font(INTER, 26, 'Bold')
fbadge = font(INTER, 24, 'Bold')

def draw_bolt(d, x, y, s, col):
    d.polygon([(x + 0.55 * s, y), (x + 0.1 * s, y + 0.55 * s), (x + 0.45 * s, y + 0.55 * s), (x + 0.3 * s, y + s),
               (x + 0.85 * s, y + 0.38 * s), (x + 0.5 * s, y + 0.38 * s), (x + 0.7 * s, y)], fill=col)

def editor(t):
    """Return RGBA image of the SQL editor card for original time t."""
    x0, y0, x1, y1 = CARD; cw, ch = x1 - x0, y1 - y0
    img = Image.new('RGB', (cw, ch), (250, 250, 251)); d = ImageDraw.Draw(img, 'RGBA')
    d.rounded_rectangle([0, 0, cw - 1, ch - 1], 22, fill=(250, 250, 251, 255))
    # title bar
    d.rounded_rectangle([0, 0, cw - 1, 60], 22, fill=(226, 228, 232, 255)); d.rectangle([0, 30, cw - 1, 60], fill=(226, 228, 232, 255))
    for i, c in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        d.ellipse([22 + i * 30, 21, 40 + i * 30, 39], fill=c)
    d.rounded_rectangle([130, 12, 380, 60], 10, fill=(250, 250, 251, 255)); d.rectangle([130, 40, 380, 60], fill=(250, 250, 251, 255))
    d.text((150, 22), 'SQL File 1  ×', font=fui, fill=(40, 40, 46))
    d.text((cw - 250, 22), 'Schema: company_db', font=fui, fill=(90, 92, 100))
    # toolbar
    d.rectangle([0, 61, cw - 1, 112], fill=(242, 243, 245, 255)); d.line([0, 112, cw, 112], fill=(214, 216, 220), width=2)
    ex = (t >= EXEC_T and t < EXEC_T + 0.5) or (11.8 <= t < 12.1)
    bx = 24
    for k in range(6):
        if k in (2, 3):
            if ex and k == 2:
                d.rounded_rectangle([bx - 6, 66, bx + 40, 108], 8, fill=(255, 226, 150))
            draw_bolt(d, bx + 2, 70, 34, (236, 170, 20) if k == 2 else (200, 150, 40))
        else:
            d.rounded_rectangle([bx + 4, 74, bx + 30, 100], 4, outline=(140, 142, 150), width=3)
        bx += 54
    d.text((cw - 300, 76), 'Limit to 1000 rows ▾', font=fui, fill=(90, 92, 100))
    # code area
    cy0 = 124; lh = 56; gut = 64
    d.rectangle([0, 113, gut, cy0 + 3 * lh + 14], fill=(238, 239, 242))
    lines = QB if t >= 29.6 else QA
    clear = 1.0 if t < 29.3 or t >= 29.6 else 1 - ease((t - 29.3) / 0.3)
    for li in range(3):
        y = cy0 + li * lh
        for (ln, a, b) in LINE_HL:
            if t >= 29.6 and ln == li:
                al = win(t, a, b, 0.25)
                if al > 0: d.rectangle([gut + 1, y - 4, cw - 1, y + lh - 8], fill=(255, 238, 196, int(255 * al)))
        d.text((22, y + 8), str(li + 1), font=fgut, fill=(150, 152, 160))
    caret = None
    for li, toks in enumerate(lines):
        x = gut + 22; y = cy0 + li * lh
        for (txt, kind, a, b) in toks:
            if t < a: continue
            n = len(txt) if t >= b else max(1, int(len(txt) * (t - a) / (b - a)))
            s = txt[:n]
            f = fmono if kind == 'kw' else fmono_r
            w = d.textlength(s, font=f)
            key = txt.strip()
            for (ga, gb) in KW_GLOW.get(key, []):
                al = win(t, ga, gb, 0.2)
                if al > 0:
                    lead = d.textlength(txt[:len(txt) - len(txt.lstrip())], font=f)
                    pulse = 0.75 + 0.25 * math.sin((t - ga) * 6)
                    d.rounded_rectangle([x + lead - 8, y - 2, x + w + 8, y + 48], 9,
                                        fill=(255, 214, 120, int(150 * al * pulse)), outline=(240, 170, 40, int(255 * al)), width=2)
            col = COLORS[kind]
            d.text((x, y + 4), s, font=f, fill=col + (int(255 * clear),))
            x += w; caret = (x, y)
    if caret and int(t * 2.2) % 2 == 0 and t < 42.2 and clear > 0.5:
        d.rectangle([caret[0] + 3, caret[1] + 6, caret[0] + 6, caret[1] + 46], fill=(30, 30, 34))
    # result grid header
    gy = cy0 + 3 * lh + 16
    d.rectangle([0, gy, cw - 1, gy + 46], fill=(236, 238, 241)); d.line([0, gy, cw, gy], fill=(210, 212, 218), width=2)
    d.text((22, gy + 11), 'Result Grid', font=fuib, fill=(40, 40, 46))
    d.text((190, gy + 11), '|   Filter Rows:', font=fui, fill=(110, 112, 120))
    d.rounded_rectangle([390, gy + 8, 560, gy + 38], 6, fill=(255, 255, 255), outline=(200, 202, 208))
    hy = gy + 50; cols = [(22, 'EmpID'), (180, 'Name'), (400, 'Dept'), (640, 'Salary')]
    d.rectangle([0, hy, cw - 1, hy + 46], fill=(226, 232, 240))
    sal_glow = max(win(t, 14.1, 16.35, 0.25), win(t, 19.55, 24.9, 0.25))
    if sal_glow > 0:
        d.rectangle([620, hy, cw - 1, hy + 46 + 8 * 46], fill=(255, 220, 140, int(90 * sal_glow)))
    for cx, name in cols:
        d.text((cx, hy + 11), name, font=fgridb, fill=(30, 40, 60))
    if (19.55 <= t < 24.9) or (32.76 <= t < 42.2 and t >= 34.2):
        d.text((640 + d.textlength('Salary ', font=fgridb), hy + 9), '▼', font=fgridb, fill=(12, 92, 214))
    # rows
    ry0 = hy + 48; rh = 46
    if t < 29.6:
        sort_p = ease((t - 21.7) / 1.1)
        for i, e in enumerate(EMP):
            app = ease((t - (11.85 + i * 0.06)) / 0.2)
            if app <= 0: continue
            r = RANK[i]
            pos = i + (r - i) * sort_p
            alpha = app
            top5 = r < 5
            if t >= 28.7 and not top5: alpha *= 1 - 0.85 * ease((t - 28.7) / 0.4)
            if 29.3 <= t: alpha *= 1 - ease((t - 29.3) / 0.3)
            y = ry0 + pos * rh
            bg = (255, 255, 255) if int(round(pos)) % 2 == 0 else (246, 248, 251)
            if t >= 26.0 and top5:
                hl = ease((t - 26.0) / 0.3)
                bg = tuple(int(bg[k] + ((219, 233, 255)[k] - bg[k]) * hl) for k in range(3))
            a = int(255 * alpha)
            d.rectangle([0, y, cw - 1, y + rh - 1], fill=bg + (a,))
            if t >= 26.0 and top5: d.rectangle([0, y, 6, y + rh - 1], fill=(12, 92, 214, a))
            vals = [str(e[0]), e[1], e[2], f'{e[3]:,}']
            for (cx, _), v in zip(cols, vals):
                d.text((cx, y + 9), v, font=fgrid, fill=(30, 30, 34, a))
    else:
        for r in range(5):
            app = ease((t - (EXEC_T + 0.1 + r * 0.09)) / 0.18)
            if app <= 0: continue
            e = EMP[SORTED[r]]; y = ry0 + r * rh + (1 - app) * 14; a = int(255 * app)
            bg = (255, 255, 255) if r % 2 == 0 else (246, 248, 251)
            if 39.7 <= t < 42.0:
                bg = (219, 233, 255)
            d.rectangle([0, y, cw - 1, y + rh - 1], fill=bg + (a,))
            for (cx, _), v in zip(cols, [str(e[0]), e[1], e[2], f'{e[3]:,}']):
                d.text((cx, y + 9), v, font=fgrid, fill=(30, 30, 34, a))
    # status bar
    sy = ch - 50
    d.rectangle([0, sy, cw - 1, ch - 1], fill=(242, 243, 245)); d.line([0, sy, cw, sy], fill=(214, 216, 220), width=2)
    d.rounded_rectangle([0, sy, cw - 1, ch - 1], 22, fill=(242, 243, 245)); d.rectangle([0, sy, cw - 1, sy + 25], fill=(242, 243, 245))
    if t < 29.6 and t >= 11.85:
        n = 5 if t >= 28.7 else 8
        msg = f'{n} row(s) returned'
    elif t >= EXEC_T:
        msg = '5 row(s) returned    0.0012 sec'
    else:
        msg = None
    if msg:
        d.ellipse([22, sy + 13, 46, sy + 37], fill=(46, 170, 90)); d.text((28, sy + 12), '✓', font=fuib, fill=(255, 255, 255))
        d.text((58, sy + 13), msg, font=fui, fill=(60, 62, 70))
    # badges
    def badge(txt, al, bx, by):
        if al <= 0: return
        bw = d.textlength(txt, font=fbadge) + 36
        d.rounded_rectangle([bx - bw, by, bx, by + 44], 22, fill=(12, 92, 214, int(235 * al)))
        d.text((bx - bw + 18, by + 9), txt, font=fbadge, fill=(255, 255, 255, int(255 * al)))
    badge('Highest  →  Lowest', win(t, 21.7, 24.95, 0.25), cw - 22, gy + 1 - 50 + 50 - 46)
    badge('Only Top 5 rows', win(t, 26.0, 29.4, 0.25), cw - 22, gy + 1 - 46)
    badge('ORDER BY → arranges data', win(t, 37.7, 39.6, 0.25), cw - 22, gy + 1 - 46)
    badge('LIMIT → how many records', win(t, 39.7, 42.0, 0.25), cw - 22, gy + 1 - 46)
    m = Image.new('L', (cw, ch), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, cw - 1, ch - 1], 22, fill=255)
    img = img.convert('RGBA'); img.putalpha(m)
    return img

# ---------------------------------------------------------------- captions
KEYW = {'SELECT', 'FROM', 'ORDER', 'BY', 'DESC', 'LIMIT', '*', 'SQL', 'Salary'}
NUMW = {'5', '3', 'Top', '5;'}
CAPS = [  # (start, end, text, question?)
    (0.35, 1.9, 'SQL interview prepare అవుతున్నారా?', True),
    (2.2, 3.8, 'అయితే ఈ question చాలా important!', False),
    (3.92, 5.12, 'How do you find the Top 5', True),
    (5.12, 6.38, 'highest-paid employees', True),
    (6.38, 7.78, 'from an Employee table?', True),
    (8.1, 10.08, "Let's understand!", False),
    (10.9, 11.95, 'ముందుగా మన దగ్గర', False),
    (11.95, 13.45, 'చాలా మంది employees data ఉంది.', False),
    (13.55, 14.9, 'అందులో highest salary', False),
    (14.9, 16.3, 'తీసుకున్న వాళ్లు ఎవరో చూడాలి.', False),
    (16.4, 18.1, 'అప్పుడు first ORDER BY use చేస్తాం.', False),
    (18.7, 20.6, 'ORDER BY Salary DESC అంటే', False),
    (21.6, 22.9, 'salaries ని highest నుంచి', False),
    (22.9, 24.88, 'lowest వరకు arrange చేస్తుంది.', False),
    (25.1, 26.0, 'మరి మనకు', False),
    (26.0, 27.5, 'Top 5 మాత్రమే కావాలి కదా!', False),
    (27.5, 28.3, 'అందుకే', False),
    (28.3, 29.5, 'LIMIT 5 use చేస్తాం.', False),
    (29.55, 30.7, "Let's see the query!", False),
    (30.7, 31.48, 'SELECT *', False),
    (31.48, 32.6, 'FROM Employees', False),
    (32.7, 35.0, 'ORDER BY Salary DESC', False),
    (35.0, 36.76, 'LIMIT 5;', False),
    (37.2, 38.6, 'ఇక్కడ ORDER BY', False),
    (38.6, 39.65, 'data ని arrange చేస్తుంది.', False),
    (39.65, 40.7, 'LIMIT మనకు', False),
    (40.7, 41.95, 'ఎన్ని records కావాలో చెప్తుంది.', False),
    (42.2, 43.15, 'Simple కదా!', False),
    (43.2, 44.95, 'Now, interviewer అడిగితే', True),
    (45.1, 46.9, 'Top 3 employees కావాలంటే', True),
    (46.9, 48.65, 'ఏం change చేస్తారు?', True),
    (48.75, 50.0, 'Comment your answer!', False),
    (50.4, 51.4, 'ఇలాంటి important', False),
    (51.4, 52.95, 'SQL interview questions నేర్చుకోవాలంటే', False),
    (52.95, 53.95, 'follow అవ్వండి.', False),
    (54.05, 55.75, 'See you in the next episode!', False),
]
fcap_l = font(MONT, 62, 'ExtraBold'); fcap_t = font(TEL, 58, 'Black')
ACCENT = (255, 196, 64); WARM = (255, 246, 228); WHITE = (255, 255, 255)
is_tel = lambda w: any('ఀ' <= ch <= '౿' for ch in w)

def word_sprite(w, col, glow):
    f = fcap_t if is_tel(w) else fcap_l
    tmp = ImageDraw.Draw(Image.new('L', (1, 1)))
    bb = tmp.textbbox((0, 0), w, font=f, stroke_width=6)
    pad = 30; sw, sh = bb[2] - bb[0] + 2 * pad, 110 + 2 * pad
    im = Image.new('RGBA', (sw, sh), (0, 0, 0, 0))
    ox, oy = pad - bb[0], pad + 52   # baseline-ish anchor 'ls'
    # soft drop shadow
    sh_im = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh_im).text((ox + 3, oy + 5), w, font=f, fill=(0, 0, 0, 170), anchor='ls', stroke_width=7, stroke_fill=(0, 0, 0, 170))
    im = Image.alpha_composite(im, sh_im.filter(ImageFilter.GaussianBlur(6)))
    if glow:
        g = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(g).text((ox, oy), w, font=f, fill=(255, 236, 200, 255), anchor='ls', stroke_width=10, stroke_fill=(255, 225, 170, 255))
        im = Image.alpha_composite(im, g.filter(ImageFilter.GaussianBlur(14)))
    ImageDraw.Draw(im).text((ox, oy), w, font=f, fill=col, anchor='ls', stroke_width=6, stroke_fill=(20, 16, 12))
    adv = tmp.textlength(w, font=f)
    return im, ox, oy, adv

def paste_rgba(frame, im, px, py):
    cx, cy = max(0, -px), max(0, -py)
    if cx or cy: im = im.crop((cx, cy, im.width, im.height))
    frame.alpha_composite(im, (max(0, px), max(0, py)))

_cache = {}
def caption_layout(idx):
    if idx in _cache: return _cache[idx]
    s, e, txt, q = CAPS[idx]
    words = txt.split(' ')
    sprites = []
    for w in words:
        core = re.sub(r'[!?,.:;]+$', '', w)
        key = core in KEYW or w in KEYW or (core in NUMW)
        col = ACCENT if key else (WARM if q else WHITE)
        sprites.append((word_sprite(w, col, q), key))
    space = 20; maxw = 980
    lines, cur, cw = [], [], 0
    for sp in sprites:
        adv = sp[0][3]
        if cur and cw + space + adv > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (space if cur else 0) + adv; cur.append(sp)
    lines.append((cur, cw))
    _cache[idx] = lines
    return lines

def draw_caption(frame, t, cy):
    for i, (s, e, txt, q) in enumerate(CAPS):
        if not (s <= t < e): continue
        lines = caption_layout(i)
        age = t - s
        ph = eob(age / 0.22); alpha = ease(age / 0.12) * (1 - ease((t - (e - 0.06)) / 0.06))
        lh = 84; y0 = cy - (len(lines) - 1) * lh / 2
        k = 0
        for li, (sps, lw) in enumerate(lines):
            x = W / 2 - lw / 2; by = y0 + li * lh + 22
            for (im, ox, oy, adv), key in sps:
                sc = 0.88 + 0.12 * ph
                if key:
                    kp = (age - 0.05 - 0.04 * k) / 0.3
                    sc *= 1 + 0.22 * math.sin(math.pi * max(0, min(1, kp)))
                if alpha < 1:
                    im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
                if abs(sc - 1) > 0.01:
                    im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BILINEAR)
                cx = x + adv / 2
                px = int(cx - (ox + adv / 2) * sc); py = int(by - oy * sc)
                paste_rgba(frame, im, px, py)
                x += adv + 20; k += 1
        return

# ---------------------------------------------------------------- extra overlays (full mode)
fpill = font(INTER, 30, 'ExtraBold'); fchip = font(MONO, 40, 'Bold')
def glow_pill(frame, txt, cx, y, al, fill=(255, 244, 222), fg=(60, 40, 10)):
    if al <= 0: return
    d0 = ImageDraw.Draw(frame); tw = d0.textlength(txt, font=fpill); pw = tw + 60
    lay = Image.new('RGBA', (int(pw + 80), 140), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 40, 40 + pw, 100], 30, fill=(255, 230, 180, 200))
    lay = lay.filter(ImageFilter.GaussianBlur(16)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 40, 40 + pw, 100], 30, fill=fill + (255,))
    d.text((70, 52), txt, font=fpill, fill=fg)
    sc = 0.8 + 0.2 * eob(min(1, al * 1.0))
    lay.putalpha(lay.getchannel('A').point(lambda v: int(v * al)))
    if abs(sc - 1) > 0.01: lay = lay.resize((int(lay.width * sc), int(lay.height * sc)))
    paste_rgba(frame, lay, int(cx - lay.width / 2), int(y - lay.height / 2))

def limit_chip(frame, t):
    al = win(t, 45.6, 48.7, 0.25)
    if al <= 0: return
    lay = Image.new('RGBA', (700, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 30, 660, 140], 24, fill=(250, 250, 251, 245), outline=(255, 214, 140), width=4)
    d.text((80, 62), 'LIMIT', font=fchip, fill=(12, 92, 214))
    d.text((210, 62), '5', font=fchip, fill=(150, 150, 150))
    d.line([200, 86, 245, 86], fill=(220, 60, 60), width=5)
    d.text((280, 62), '→', font=fchip, fill=(80, 80, 80))
    d.text((360, 62), 'LIMIT', font=fchip, fill=(12, 92, 214))
    q = '?' if int(t * 2) % 2 == 0 else ' '
    d.rounded_rectangle([490, 56, 545, 116], 10, fill=(255, 226, 150))
    d.text((502, 62), q, font=fchip, fill=(190, 84, 10))
    lay.putalpha(lay.getchannel('A').point(lambda v: int(v * al)))
    frame.alpha_composite(lay, (W // 2 - 350, 1130 + int((1 - al) * 30)))

# ---------------------------------------------------------------- main loop
def render(base, out, only=None):
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', base]))
    n = int(dur * FPS)
    rd = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{SCR}/sr.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    if only is None:
        wr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                               '-i', base, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-profile:v', 'high',
                               '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for fi in range(n):
        raw = rd.stdout.read(W * H * 3)
        if len(raw) < W * H * 3: break
        tn = fi / FPS
        if only is not None and not any(abs(tn - o) < 0.5 / FPS for o in only): continue
        t = new2orig(tn)
        base_im = Image.frombuffer('RGB', (W, H), raw).convert('RGBA')
        sp = split_amount(t)
        if sp > 0:
            sh = int(SHIFT * sp)
            fr = Image.new('RGBA', (W, H), (18, 20, 24, 255)); fr.paste(base_im.crop((0, sh, W, H)), (0, 0))
            # dark workbench panel slides up
            py = int(H - (H - PANEL_Y) * sp)
            panel = Image.new('RGBA', (W, H - py), (22, 24, 29, 255))
            sd = Image.new('RGBA', (W, 60), (0, 0, 0, 0)); ImageDraw.Draw(sd).rectangle([0, 30, W, 60], fill=(0, 0, 0, 160))
            fr.alpha_composite(sd.filter(ImageFilter.GaussianBlur(12)), (0, py - 45))
            fr.alpha_composite(panel, (0, py))
            ed = editor(t)
            fr.alpha_composite(ed, (CARD[0], py + 22))
            cap_y = int(1480 - (1480 - 738) * sp)
        else:
            fr = base_im; cap_y = 1480
        # question pill + extras in full mode
        glow_pill(fr, 'INTERVIEW QUESTION', W // 2, 1345, win(t, 3.92, 7.78, 0.2))
        glow_pill(fr, 'INTERVIEW QUESTION', W // 2, 1345, win(t, 43.2, 48.65, 0.2))
        limit_chip(fr, t)
        glow_pill(fr, '+  Follow for more SQL', W // 2, 1345, win(t, 52.3, 53.95, 0.2), fill=(12, 92, 214), fg=(255, 255, 255))
        draw_caption(fr, t, cap_y)
        if only is not None:
            fr.convert('RGB').save(f'{SCR}/chk_{tn:05.2f}.jpg', quality=85)
        else:
            wr.stdin.write(fr.convert('RGB').tobytes())
        if fi % 150 == 0: print(f'{fi}/{n}', flush=True)
    rd.stdout.close(); rd.wait()
    if only is None:
        wr.stdin.close(); wr.wait()

if __name__ == '__main__':
    if sys.argv[1] == 'check':
        render(f'{SCR}/base.mov', None, only=[float(x) for x in sys.argv[2].split(',')])
    else:
        render(f'{SCR}/base.mov', sys.argv[2])
