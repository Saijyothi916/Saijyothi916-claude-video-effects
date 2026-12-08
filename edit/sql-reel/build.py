#!/usr/bin/env python3
"""SQL reel: WHERE vs HAVING.  Part 1 + Part 2 -> one edited reel.

usage:  python build.py cuts                 -> prints the cut list (pauses tightened)
        python build.py audio                -> builds voice + sfx mix (audio_mix.wav)
        python build.py video [--still t,t]  -> renders video.mp4 (or PNG stills at output seconds)
"""
import json, math, os, subprocess, sys, random
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import fx  # repo helpers: Tracker (person mask + face), comp(), text_img(), fonts
from fx import comp, clamp, ease_out, ease_back, ease_inout, rrect, shadowed

FPS = 30
W, H = 1080, 1920
SR = 48000
PARTS = {1: os.path.join(HERE, 'p1.mp4'), 2: os.path.join(HERE, 'p2.mp4')}
SPAN = {1: (0.10, 29.68), 2: (0.0, 29.76)}   # part 2 video track ends at 29.77 s   # usable source span per part
KEEP_PAUSE = 0.14                               # a pause longer than this is shortened to this
MIN_PAUSE = 0.24

# ---------------- cut list ----------------
def load_audio(part):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', PARTS[part], '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def speech_spans(x):
    hop = SR // 100
    n = len(x) // hop
    env = 20 * np.log10(np.sqrt(np.mean(x[:n * hop].reshape(n, hop) ** 2, 1)) + 1e-9)
    thr = min(-32.0, np.percentile(env, 95) - 22)
    sdb = np.array([env[max(0, i - 3):i + 4].max() for i in range(n)])
    sp = sdb >= thr
    spans, i = [], 0
    while i < n:
        if sp[i]:
            j = i
            while j < n and sp[j]: j += 1
            if j - i >= 8: spans.append([i / 100, j / 100])
            i = j
        else: i += 1
    merged = []
    for s in spans:
        if merged and s[0] - merged[-1][1] < MIN_PAUSE: merged[-1][1] = s[1]
        else: merged.append(s)
    return merged


def snap(t): return round(t * FPS) / FPS


def cut_list():
    segs = []
    for p in (1, 2):
        a, b = SPAN[p]
        spans = [s for s in speech_spans(load_audio(p)) if s[1] > a and s[0] < b]
        cur = [max(a, spans[0][0] - 0.06), None]
        for k in range(len(spans) - 1):
            gap0, gap1 = spans[k][1], spans[k + 1][0]
            if gap1 - gap0 > MIN_PAUSE:
                cur[1] = gap0 + KEEP_PAUSE / 2 + 0.03
                segs.append((p, snap(cur[0]), snap(cur[1])))
                cur = [gap1 - KEEP_PAUSE / 2 + 0.01, None]
        cur[1] = min(b, spans[-1][1] + (2.1 if p == 2 else 0.05))   # part 2: hold for the end card
        segs.append((p, snap(cur[0]), snap(cur[1])))
    out, t = [], 0.0
    for p, s, e in segs:
        if e - s < 2 / FPS: continue
        out.append({'part': p, 'src': s, 'end': e, 'out': round(t, 4)}); t += e - s
    return out


SEGS = None
def segs():
    global SEGS
    if SEGS is None:
        f = os.path.join(HERE, 'cuts.json')
        if os.path.exists(f): SEGS = json.load(open(f))
        else: SEGS = cut_list(); json.dump(SEGS, open(f, 'w'), indent=1)
    return SEGS


def T(part, src):
    """source time in a part -> output time"""
    best = None
    for s in segs():
        if s['part'] != part: continue
        if s['src'] <= src <= s['end']: return s['out'] + src - s['src']
        if src < s['src']: return s['out'] if best is None else best
        best = s['out'] + s['end'] - s['src']
    return best


def total(): s = segs()[-1]; return s['out'] + s['end'] - s['src']


# ---------------- timeline (source times from the transcript) ----------------
def timeline():
    E = {}
    # opening orbit: WHERE, then HAVING (same style)
    E['orbit_where'] = (T(1, 3.30), T(1, 5.10))
    E['orbit_having'] = (T(1, 5.12), T(1, 7.95))
    # comparison dialog
    E['dlg_in'] = T(1, 8.28)
    E['dlg_table'] = T(1, 9.82)
    E['dlg_left'] = T(1, 11.38)
    E['dlg_l1'] = T(1, 12.18)         # salary > 50,000
    E['dlg_wpulse'] = T(1, 16.32)     # "use WHERE"
    E['dlg_l2'] = T(1, 17.46)         # WHERE filters individual records
    E['dlg_right'] = T(1, 20.26)
    E['dlg_r1'] = T(1, 22.04)         # dept-wise total salary
    E['dlg_r2'] = T(1, 24.36)         # > 5 lakhs
    E['dlg_hpulse'] = T(1, 28.62)     # "use HAVING"
    E['dlg_out'] = T(1, 29.60)
    # MySQL Workbench
    E['wb_in'] = T(2, 0.05)
    E['wb_lines'] = [  # (text, start, end) typed while spoken
        ('SELECT Department, SUM(Salary)', T(2, 1.82), T(2, 3.95)),
        ('FROM Employees', T(2, 4.14), T(2, 5.30)),
        ('WHERE Salary > 50000', T(2, 5.68), T(2, 7.75)),
        ('GROUP BY Department', T(2, 8.04), T(2, 9.05)),
        ('HAVING SUM(Salary) > 500000;', T(2, 9.22), T(2, 11.35)),
    ]
    E['wb_exec'] = T(2, 11.45)
    E['wb_result'] = T(2, 11.98)
    E['wb_hl_where'] = (T(2, 12.55), T(2, 15.2))
    E['wb_hl_having'] = (T(2, 15.25), T(2, 17.6))
    E['wb_out'] = T(2, 17.75)
    # summary
    E['sum_in'] = T(2, 17.8)
    E['sum_w'] = T(2, 18.6)
    E['sum_h'] = T(2, 20.8)
    E['sum_out'] = T(2, 21.9)
    # quiz + CTA
    E['quiz_in'] = T(2, 21.96)
    E['quiz_q2'] = T(2, 24.4)
    E['quiz_opts'] = T(2, 26.3)
    E['cta_in'] = T(2, 27.95)
    E['end'] = total()
    # camera: push up during the Workbench/summary/quiz part so the face stays clear of the panels
    E['cam_up'] = (T(2, 0.0), T(2, 0.75))
    return E


# ---------------- fonts & colors ----------------
FD = os.path.join(ROOT, 'fonts')
MONO = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf'
MONOB = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
_f = {}
def F(path, size, wght=None):
    k = (path, size, wght)
    if k not in _f:
        f = ImageFont.truetype(path, size)
        if wght:
            try: f.set_variation_by_axes(list(wght))
            except Exception: pass
        _f[k] = f
    return _f[k]
ANTON = os.path.join(FD, 'Anton-Regular.ttf')
INTER = os.path.join(FD, 'Inter.ttf')
def UI(size, w=600): return F(INTER, size, (min(32, max(14, size)), w))

CYAN = (64, 196, 255)      # WHERE
AMBER = (255, 184, 28)     # HAVING
WHITE = (255, 255, 255)
GLASS = (14, 18, 28)


# ---------------- orbit ----------------
_orbit_cache = {}
def orbit_glyphs(word, color):
    key = (word, color)
    if key not in _orbit_cache:
        f = F(ANTON, 150)
        seq = []
        for ch in (word + '  •  ') * 3:
            if ch == ' ': seq.append((None, 36)); continue
            fnt = f if ch != '•' else F(INTER, 70, (32, 800))
            bb = fnt.getbbox(ch); w, h = bb[2] - bb[0], 190
            im = Image.new('RGBA', (w + 8, h), (0, 0, 0, 0))
            ImageDraw.Draw(im).text((4 - bb[0], 10 if ch != '•' else 70), ch, font=fnt, fill=color + (255,))
            seq.append((np.asarray(im, np.float32) / 255.0, w + 6))
        tot = sum(s[1] for s in seq)
        _orbit_cache[key] = (seq, tot)
    return _orbit_cache[key]


def draw_orbit(c, word, color, lt, d):
    seq, tot = orbit_glyphs(word, color)
    a_in = ease_out(lt / 0.35); a_out = clamp((d - lt) / 0.25)
    alpha = a_in * a_out
    if alpha <= 0: return
    cx = c.fx; cy = c.fy + c.fw * 1.05          # around the neck: never across the face
    rx = (0.62 + 0.38 * a_in) * min(500, c.fw * 1.55); ry = rx * 0.2
    spin = lt * 1.9 + 0.6                       # radians / s
    acc = 0.0
    items = []
    for g, w in seq:
        th = -spin + (acc + w / 2) / tot * 2 * math.pi   # reads left-to-right on the front
        acc += w
        if g is None: continue
        z = math.cos(th)                         # +1 = front, -1 = back
        x = cx + rx * math.sin(th); y = cy + ry * z
        items.append((z, g, x, y, th))
    items.sort(key=lambda it: it[0])
    for z, g, x, y, th in items:
        sc = 0.78 + 0.22 * (z + 1) / 2
        sq = max(0.08, abs(math.cos(th)) ** 0.8)  # 3D foreshortening at the sides
        gh, gw = g.shape[:2]
        nw, nh = max(2, int(gw * sc * sq)), max(2, int(gh * sc))
        gg = cv2.resize(g, (nw, nh), interpolation=cv2.INTER_AREA)
        shade = 0.55 + 0.45 * (z + 1) / 2
        gg = gg.copy(); gg[..., :3] *= shade
        front = z > 0
        comp(c, gg, x - nw / 2, y - nh / 2, alpha * (1.0 if front else 0.8), behind=not front)


# ---------------- generic UI bits ----------------
def glass_panel(c, x, y, w, h, r=36, alpha=1.0, border=None, glow=None, bg=(14, 18, 28, 214)):
    """frosted dark glass card: blur what's behind, darken, rounded."""
    x, y, w, h = int(x), int(y), int(w), int(h)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    region = c.img[y0:y1, x0:x1]
    bl = cv2.GaussianBlur(region, (0, 0), 22)
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for px, py in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)): cv2.circle(m, (px, py), r, 255, -1, cv2.LINE_AA)
    m = (m.astype(np.float32) / 255)[y0 - y:y1 - y, x0 - x:x1 - x, None] * alpha
    tint = np.array(bg[:3], np.float32) / 255; ta = bg[3] / 255
    mixed = bl * (1 - ta) + tint * ta
    region[:] = region * (1 - m) + mixed * m
    if border or glow:
        lay = Image.new('RGBA', (w + 80, h + 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        if glow:
            d.rounded_rectangle([40, 40, 40 + w - 1, 40 + h - 1], r, outline=glow[0] + (int(255 * glow[1]),), width=10)
            lay = lay.filter(ImageFilter.GaussianBlur(14)); d = ImageDraw.Draw(lay)
        if border:
            d.rounded_rectangle([40, 40, 40 + w - 1, 40 + h - 1], r, outline=border[0] + (int(255 * border[1]),), width=border[2] if len(border) > 2 else 2)
        comp(c, lay, x - 40, y - 40, alpha)


def txt(s, font, fill=WHITE, a=255):
    bb = font.getbbox(s)
    im = Image.new('RGBA', (bb[2] - bb[0] + 8, bb[3] - bb[1] + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - bb[0], 4 - bb[1]), s, font=font, fill=tuple(fill) + (a,))
    return im


def put(c, im, x, y, alpha=1.0, anchor='lt', scale=1.0):
    if alpha <= 0: return
    if abs(scale - 1) > 0.01:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if anchor[0] == 'm': x -= im.width / 2
    elif anchor[0] == 'r': x -= im.width
    if anchor[1] == 'm': y -= im.height / 2
    comp(c, im, x, y, alpha)


def pop(t, t0, dur=0.32):
    """(alpha, scale) of a subtle pop-up that starts at t0"""
    if t < t0: return 0.0, 0.9
    u = (t - t0) / dur
    return clamp(u * 1.6), 0.9 + 0.1 * ease_back(u)


def pill(s, color, size=44, fg=(10, 12, 18), padx=26, pady=12, w=800):
    f = UI(size, w); bb = f.getbbox(s)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    im = rrect(tw + 2 * padx, th + 2 * pady + 6, (th + 2 * pady) // 2, color + (255,))
    ImageDraw.Draw(im).text((padx - bb[0], pady - bb[1] + 3), s, font=f, fill=fg + (255,))
    return im


# ---------------- comparison dialog ----------------
_cache = {}
def cached(k, fn):
    if k not in _cache: _cache[k] = fn()
    return _cache[k]


def draw_dialog(c, E, t):
    t0, t1 = E['dlg_in'], E['dlg_out']
    if t < t0 or t > t1 + 0.3: return
    a_in = ease_out((t - t0) / 0.35); a_out = clamp((t1 + 0.3 - t) / 0.3)
    A = a_in * a_out
    sc = 0.94 + 0.06 * ease_back((t - t0) / 0.4)
    px, pw, ph = 50, 980, 520
    py = 1010 + (1 - a_in) * 40
    left_on = E['dlg_left'] <= t < E['dlg_right']
    right_on = t >= E['dlg_right']
    glass_panel(c, px, py, pw, ph, 40, A, border=((255, 255, 255), 0.16, 2))
    # header
    put(c, cached('h_vs', lambda: txt('WHERE  vs  HAVING', UI(34, 800), (235, 238, 245))), px + pw / 2, py + 34, A, 'mt')
    if t >= E['dlg_table']:
        a, s = pop(t, E['dlg_table'])
        put(c, cached('h_tbl', lambda: pill('TABLE: Employees', (60, 66, 82), 24, (220, 226, 236), 16, 7, 700)), px + pw / 2, py + 92, A * a, 'mt', s)
    colw = (pw - 3 * 30) / 2
    for side in (0, 1):
        on = left_on if side == 0 else right_on
        any_on = left_on or right_on
        col = CYAN if side == 0 else AMBER
        cx = px + 30 + side * (colw + 30)
        cy = py + 150
        dim = 1.0 if (on or not any_on) else 0.42
        k = 'col%d%d' % (side, on)
        glass_panel(c, cx, cy, colw, ph - 180, 28, A * (0.9 if on else 0.6),
                    border=(col, 0.95 if on else 0.25, 3), glow=(col, 0.7) if on else None,
                    bg=(col[0] // 6, col[1] // 6, col[2] // 6 + 10, 200))
        word = 'WHERE' if side == 0 else 'HAVING'
        pulse_t = E['dlg_wpulse'] if side == 0 else E['dlg_hpulse']
        ps = 1.0 + 0.12 * math.sin(math.pi * clamp((t - pulse_t) / 0.45)) if t >= pulse_t else 1.0
        put(c, cached('kw' + word, lambda: pill(word, col, 50, (10, 12, 18), 30, 12, 900)), cx + colw / 2, cy + 64, A * dim, 'mm', ps)
        lines = ([('Salary > 50,000', E['dlg_l1'], 'ex'), ('Filters individual ROWS', E['dlg_l2'], 'rule')] if side == 0 else
                 [('Dept-wise SUM(Salary)', E['dlg_r1'], 'ex'), ('> 5 lakhs', E['dlg_r2'], 'ex2'), ('Filters GROUPS', E['dlg_hpulse'], 'rule')])
        yy = cy + 128
        for s_, tt, kind in lines:
            if t < tt: break
            a, s = pop(t, tt)
            if kind == 'rule':
                im = cached('r' + s_, lambda: pill(s_, (255, 255, 255), 30, (12, 14, 20), 18, 10, 800))
                put(c, im, cx + colw / 2, yy + 10, A * a * dim, 'mt', s); yy += 70
            else:
                fnt = F(MONOB, 30) if kind != 'ex2' else F(MONOB, 30)
                im = cached('e' + s_, lambda: txt(s_, fnt, (240, 244, 250)))
                put(c, im, cx + colw / 2, yy, A * a * dim, 'mt', s); yy += 56


# ---------------- MySQL Workbench ----------------
KW = {'SELECT', 'FROM', 'WHERE', 'GROUP', 'BY', 'HAVING'}
def tokens(line):
    out, i = [], 0
    while i < len(line):
        ch = line[i]
        if ch.isalpha():
            j = i
            while j < len(line) and (line[j].isalnum() or line[j] == '_'): j += 1
            w = line[i:j]
            kind = 'kw' if w.upper() in KW else ('fn' if w.upper() == 'SUM' else 'id')
            out.append((w, kind)); i = j
        elif ch.isdigit():
            j = i
            while j < len(line) and line[j].isdigit(): j += 1
            out.append((line[i:j], 'num')); i = j
        else:
            out.append((ch, 'op')); i += 1
    return out

COL = {'kw': (36, 84, 222), 'fn': (156, 39, 176), 'id': (30, 32, 38), 'num': (214, 96, 0), 'op': (90, 94, 104)}
WBX, WBY, WBW, WBH = 30, 760, 1020, 920   # window rect (screen)


def wb_chrome():
    im = Image.new('RGBA', (WBW, WBH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, WBW - 1, WBH - 1], 22, fill=(246, 247, 249, 255), outline=(170, 176, 186, 255), width=2)
    # title bar
    d.rounded_rectangle([0, 0, WBW - 1, 54], 22, fill=(43, 48, 58, 255)); d.rectangle([0, 30, WBW - 1, 54], fill=(43, 48, 58, 255))
    for i, cc in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse([20 + i * 30, 18, 38 + i * 30, 36], fill=cc)
    d.text((WBW / 2, 27), 'MySQL Workbench  —  Local instance 3306', font=UI(24, 600), fill=(220, 224, 232), anchor='mm')
    # tab bar
    d.rectangle([0, 55, WBW - 1, 103], fill=(222, 225, 230))
    d.rounded_rectangle([14, 63, 230, 110], 8, fill=(246, 247, 249))
    d.text((32, 86), 'SQL File 1*', font=UI(23, 600), fill=(40, 44, 52), anchor='lm')
    d.text((210, 86), '×', font=UI(24, 500), fill=(120, 124, 132), anchor='mm')
    # toolbar
    d.rectangle([0, 104, WBW - 1, 160], fill=(240, 241, 244)); d.line([0, 160, WBW, 160], fill=(205, 208, 214), width=2)
    x = 24
    for k in range(9):
        if k in (2, 3):   # the lightning "execute" icons
            bolt = [(x + 20, 112), (x + 8, 136), (x + 18, 136), (x + 12, 154), (x + 30, 128), (x + 20, 128), (x + 26, 112)]
            d.polygon(bolt, fill=(244, 184, 0), outline=(170, 120, 0))
            if k == 3: d.text((x + 30, 150), 'I', font=UI(14, 800), fill=(90, 90, 90))
        else:
            d.rounded_rectangle([x + 4, 116, x + 30, 148], 5, outline=(120, 126, 136), width=3)
            d.line([x + 10, 126, x + 24, 126], fill=(120, 126, 136), width=3); d.line([x + 10, 136, x + 22, 136], fill=(120, 126, 136), width=3)
        x += 50
        if k in (1, 4): d.line([x - 6, 116, x - 6, 150], fill=(200, 202, 208), width=2)
    d.text((WBW - 26, 133), 'Limit to 1000 rows  ▾', font=UI(20, 500), fill=(70, 74, 84), anchor='rm')
    # gutter
    d.rectangle([0, 161, 64, 161 + 360], fill=(232, 234, 238))
    for n in range(1, 8): d.text((48, 161 + 22 + (n - 1) * 48), str(n), font=F(MONO, 24), fill=(150, 154, 162), anchor='rm')
    # split line + result header
    d.rectangle([0, 522, WBW - 1, 570], fill=(228, 230, 235)); d.line([0, 522, WBW, 522], fill=(190, 194, 200), width=2)
    d.text((24, 546), 'Result Grid', font=UI(23, 700), fill=(40, 44, 52), anchor='lm')
    d.text((190, 546), '|   Filter Rows:', font=UI(21, 500), fill=(110, 114, 124), anchor='lm')
    d.rounded_rectangle([390, 532, 560, 560], 5, fill=(255, 255, 255), outline=(190, 194, 200))
    d.text((WBW - 24, 546), 'Export:  ↓', font=UI(21, 500), fill=(110, 114, 124), anchor='rm')
    # output strip
    d.rectangle([0, WBH - 110, WBW - 1, WBH - 66], fill=(228, 230, 235)); d.line([0, WBH - 110, WBW, WBH - 110], fill=(190, 194, 200), width=2)
    d.text((24, WBH - 88), 'Output   ▾  Action Output', font=UI(21, 600), fill=(60, 64, 72), anchor='lm')
    return im


LINE_Y0, LINE_DY, CODE_X = 161 + 22, 48, 84


def draw_line_text(d, y, toks, upto):
    x = CODE_X; n = 0
    for s, kind in toks:
        for ch in s:
            if n >= upto: return x
            f = F(MONOB, 27) if kind == 'kw' else F(MONO, 27)
            d.text((x, y), ch, font=f, fill=COL[kind], anchor='lm')
            x += F(MONO, 27).getlength('M'); n += 1
    return x


def draw_workbench(c, E, t):
    t0, t1 = E['wb_in'], E['wb_out']
    if t < t0 or t > t1 + 0.35: return
    a_in = ease_out((t - t0) / 0.45); a_out = clamp((t1 + 0.35 - t) / 0.35)
    A = a_in * a_out
    oy = (1 - a_in) * 120 + (1 - a_out) * 60
    win = cached('wbchrome', wb_chrome).copy()
    d = ImageDraw.Draw(win)
    # highlights behind the code
    for key, li, col in (('wb_hl_where', 2, (255, 236, 140)), ('wb_hl_having', 4, (255, 214, 150))):
        h0, h1 = E[key]
        if h0 <= t <= h1 + 0.2:
            a = clamp((t - h0) / 0.2) * clamp((h1 + 0.2 - t) / 0.2)
            y = LINE_Y0 + li * LINE_DY
            d.rounded_rectangle([70, y - 22, WBW - 20, y + 22], 6, fill=col + (int(255 * a),))
            d.rectangle([66, y - 22, 72, y + 22], fill=(244, 160, 0, int(255 * a)))
    caret = None
    for i, (line, s, e) in enumerate(E['wb_lines']):
        if t < s: break
        n = len(line) if t >= e else int(len(line) * (t - s) / (e - s))
        x = draw_line_text(d, LINE_Y0 + i * LINE_DY, tokens(line), n)
        caret = (x, LINE_Y0 + i * LINE_DY)
    if caret is None: caret = (CODE_X, LINE_Y0)
    if (t * 2) % 1 < 0.6 or t < E['wb_exec']:
        d.rectangle([caret[0] + 1, caret[1] - 16, caret[0] + 4, caret[1] + 16], fill=(20, 20, 20))
    # execute
    te = E['wb_exec']
    if te <= t < te + 0.35:   # button press flash
        u = (t - te) / 0.35
        d.ellipse([124 - 26, 133 - 26, 124 + 26, 133 + 26], outline=(244, 184, 0, int(255 * (1 - u))), width=4)
    tr = E['wb_result']
    if te <= t < tr:
        u = (t - te) / max(0.05, tr - te)
        d.rectangle([0, 570, int(WBW * ease_inout(u)), 576], fill=(36, 120, 230))
        d.text((WBW / 2, 650), 'Executing query…', font=UI(26, 600), fill=(90, 96, 108), anchor='mm')
    if t >= tr:
        rows = [('Engineering', '1,260,000'), ('Sales', '845,000'), ('Finance', '610,000')]
        hdr_y = 580
        d.rectangle([0, hdr_y, WBW - 1, hdr_y + 46], fill=(236, 238, 242))
        d.line([0, hdr_y + 46, WBW, hdr_y + 46], fill=(200, 204, 210), width=2)
        d.text((40, hdr_y + 23), 'Department', font=UI(24, 700), fill=(40, 44, 52), anchor='lm')
        d.text((520, hdr_y + 23), 'SUM(Salary)', font=UI(24, 700), fill=(40, 44, 52), anchor='lm')
        d.line([500, hdr_y, 500, hdr_y + 46 + 48 * 3], fill=(210, 212, 218), width=2)
        h0, h1 = E['wb_hl_having']
        for k, (dep, sal) in enumerate(rows):
            tk = tr + 0.12 * k
            if t < tk: break
            a = clamp((t - tk) / 0.18)
            y = hdr_y + 48 + 48 * k
            fill = (255, 255, 255) if k % 2 == 0 else (247, 248, 250)
            hl = h0 <= t <= h1 + 0.2
            if hl:
                ha = clamp((t - h0 - 0.15 * k) / 0.2) * clamp((h1 + 0.2 - t) / 0.2)
                fill = tuple(int(f * (1 - ha) + g * ha) for f, g in zip(fill, (255, 226, 160)))
            d.rectangle([0, y, WBW - 1, y + 47], fill=fill + (int(255 * a),))
            d.text((40, y + 24), dep, font=F(MONO, 26), fill=(30, 32, 38, int(255 * a)), anchor='lm')
            d.text((520, y + 24), sal, font=F(MONOB if hl else MONO, 26), fill=(30, 32, 38, int(255 * a)), anchor='lm')
            d.line([0, y + 47, WBW, y + 47], fill=(226, 228, 232, int(255 * a)), width=1)
        a = clamp((t - tr) / 0.25)
        d.ellipse([24, WBH - 54, 48, WBH - 30], fill=(46, 170, 80, int(255 * a)))
        d.text((36, WBH - 42), '✓', font=UI(18, 900), fill=(255, 255, 255, int(255 * a)), anchor='mm')
        d.text((62, WBH - 42), '1    10:32:15    SELECT Department, SUM(Salary) FROM Employees …', font=UI(20, 500), fill=(60, 64, 72, int(255 * a)), anchor='lm')
        d.text((WBW - 24, WBH - 42), '3 row(s) returned   0.016 sec', font=UI(20, 600), fill=(60, 64, 72, int(255 * a)), anchor='rm')
    lay = shadowed(win, blur=26, dy=14, alpha=150)
    pad = 26 * 2 + 14
    comp(c, lay, WBX - pad, WBY - pad + oy, A)


# ---------------- summary / quiz / CTA ----------------
def draw_summary(c, E, t):
    t0, t1 = E['sum_in'], E['sum_out']
    if t < t0 or t > t1 + 0.3: return
    A = ease_out((t - t0) / 0.35) * clamp((t1 + 0.3 - t) / 0.3)
    px, py, pw, ph = 70, 900, 940, 520
    glass_panel(c, px, py + (1 - A) * 30, pw, ph, 40, A, border=((255, 255, 255), 0.16, 2))
    put(c, cached('remember', lambda: txt('REMEMBER', UI(34, 800), (235, 238, 245))), px + pw / 2, py + 40, A, 'mt')
    for k, (word, col, rule, tt) in enumerate((('WHERE', CYAN, 'filters ROWS', E['sum_w']), ('HAVING', AMBER, 'filters GROUPS', E['sum_h']))):
        if t < tt: continue
        a, s = pop(t, tt)
        y = py + 150 + k * 170
        on = (k == 0 and t < E['sum_h']) or (k == 1)
        glass_panel(c, px + 40, y, pw - 80, 136, 30, A * a, border=(col, 0.9 if on else 0.3, 3), glow=(col, 0.6) if on else None,
                    bg=(col[0] // 6, col[1] // 6, col[2] // 6 + 10, 200))
        put(c, cached('sp' + word, lambda: pill(word, col, 46, (10, 12, 18), 26, 10, 900)), px + 80, y + 68, A * a, 'lm', s)
        put(c, cached('sr' + word, lambda: txt('→  ' + rule, UI(46, 800), WHITE)), px + 340, y + 68, A * a, 'lm', s)


def draw_quiz(c, E, t):
    t0, t1 = E['quiz_in'], E['end']
    if t < t0: return
    A = ease_out((t - t0) / 0.35)
    px, py, pw, ph = 70, 860, 940, 640
    glass_panel(c, px, py + (1 - A) * 30, pw, ph, 40, A, border=((255, 255, 255), 0.18, 2))
    put(c, cached('q_t', lambda: pill('YOUR TURN', (255, 255, 255), 30, (12, 14, 20), 20, 9, 800)), px + pw / 2, py + 42, A, 'mt')
    put(c, cached('q_1', lambda: txt('Departments with', UI(48, 700), (225, 230, 240))), px + pw / 2, py + 130, A, 'mt')
    put(c, cached('q_2', lambda: txt('employee count > 10', UI(58, 900), WHITE)), px + pw / 2, py + 198, A, 'mt')
    if t >= E['quiz_q2']:
        a, s = pop(t, E['quiz_q2'])
        put(c, cached('q_3', lambda: txt('COUNT(*) per Department', F(MONOB, 32), (190, 200, 215))), px + pw / 2, py + 290, A * a, 'mt', s)
    if t >= E['quiz_opts']:
        for k, (word, col) in enumerate((('WHERE', CYAN), ('HAVING', AMBER))):
            a, s = pop(t, E['quiz_opts'] + 0.12 * k)
            put(c, cached('qo' + word, lambda: pill(word + ' ?', col, 50, (10, 12, 18), 34, 14, 900)), px + pw / 2 + (k * 2 - 1) * 210, py + 410, A * a, 'mm', s)
    if t >= E['cta_in']:
        a, s = pop(t, E['cta_in'])
        put(c, cached('cta1', lambda: txt('Comment your answer ↓', UI(46, 800), WHITE)), px + pw / 2, py + 495, A * a, 'mt', s)
        put(c, cached('cta2', lambda: txt('Follow for more SQL interview questions', UI(30, 600), (200, 206, 218))), px + pw / 2, py + 568, A * a, 'mt', s)


# ---------------- enhancement & lips ----------------
LIP_OUT = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291, 409, 270, 269, 267, 0, 37, 39, 40, 185]
LIP_IN = [78, 95, 88, 178, 87, 14, 317, 402, 318, 324, 308, 415, 310, 311, 312, 13, 82, 81, 80, 191]


class Lips:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import vision
        from mediapipe.tasks.python.core.base_options import BaseOptions
        self.mp = mp
        self.lm = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=os.path.join(HERE, 'face_landmarker.task')),
            running_mode=vision.RunningMode.VIDEO, num_faces=1))
        self.prev = None; self.ms = 0

    def points(self, rgb):
        """lip landmarks (outer, inner) in pixels of the 1080x1920 frame, from a crop around the face for precision"""
        self.ms += 34
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        r = self.lm.detect_for_video(img, self.ms)
        if not r.face_landmarks: return self.prev
        L = r.face_landmarks[0]; h, w = rgb.shape[:2]
        o = np.array([[L[i].x * w, L[i].y * h] for i in LIP_OUT], np.float32)
        n = np.array([[L[i].x * w, L[i].y * h] for i in LIP_IN], np.float32)
        if self.prev is not None:   # light temporal smoothing against jitter
            o = 0.55 * o + 0.45 * self.prev[0]; n = 0.55 * n + 0.45 * self.prev[1]
        self.prev = (o, n)
        return self.prev


def lip_tint(img, pts, strength=0.6):
    """img float32 RGB 0..1 (full frame). Soft pink tint on the lips only (outer lip polygon minus the open mouth)."""
    if pts is None: return
    o, n = pts
    x0, y0 = np.floor(o.min(0) - 20).astype(int); x1, y1 = np.ceil(o.max(0) + 20).astype(int)
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(img.shape[1], x1), min(img.shape[0], y1)
    if x1 - x0 < 10 or y1 - y0 < 6: return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillPoly(m, [np.round(o - [x0, y0]).astype(np.int32)], 255, cv2.LINE_AA)
    cv2.fillPoly(m, [np.round(n - [x0, y0]).astype(np.int32)], 0, cv2.LINE_AA)   # keep teeth / mouth interior untouched
    m = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 2.2)
    reg = img[y0:y1, x0:x1]
    lab = cv2.cvtColor(reg, cv2.COLOR_RGB2LAB)          # L 0..100, a/b ~ -127..127
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    tgt_a, tgt_b = 30.0, 4.0                            # soft pink
    a2 = a + (tgt_a - a) * 0.55; b2 = b + (tgt_b - b) * 0.55
    L2 = np.clip(L * 1.04 + 1.5, 0, 100)                # a touch of freshness, texture kept (multiplicative)
    pink = cv2.cvtColor(np.dstack([L2, a2, b2]).astype(np.float32), cv2.COLOR_LAB2RGB)
    k = (m * strength)[..., None]
    reg[:] = reg * (1 - k) + pink * k


def enhance(c, face):
    """DSLR-style: subtle depth-of-field on the background (mask), soft key light on the face, gentle local contrast."""
    img, m = c.img, c.m
    bg = cv2.GaussianBlur(img, (0, 0), 4.0)
    mm = cv2.GaussianBlur(m, (0, 0), 3)[..., None]
    # keep near-person background a little sharper so the falloff looks optical, not cut out
    k = (1 - mm) * 0.85
    img = img * (1 - k) + bg * k
    # soft key light on the face
    fx_, fy_, fw_ = face
    yy, xx = np.ogrid[0:c.H, 0:c.W]
    g = np.exp(-(((xx - fx_) / (fw_ * 1.1)) ** 2 + ((yy - fy_) / (fw_ * 1.45)) ** 2))
    img = img * (1 + 0.07 * g[..., None]) + 0.012 * g[..., None]
    # gentle vignette
    v = 1 - 0.12 * (((xx - c.W / 2) / (c.W * 0.75)) ** 2 + ((yy - c.H * 0.45) / (c.H * 0.75)) ** 2)
    img = img * np.clip(v, 0.8, 1)[..., None]
    c.img = np.clip(img, 0, 1).astype(np.float32)


# ---------------- render ----------------
GRADE = ('fps=30,hqdn3d=1.5:1.2:3:3,crop=1080:1920:0:1,'
         'colorbalance=rs=-0.02:bs=0.015:rm=-0.01:bm=0.01,'
         'eq=contrast=1.06:brightness=0.015:saturation=1.04:gamma=1.03')


def frames(part):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', PARTS[part], '-vf', GRADE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE, bufsize=10 ** 8)
    n = W * H * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally:
        p.kill(); p.wait()


def out_frames():
    """yield (output_index, rgb) in order, following the cut list"""
    by = {1: [], 2: []}
    for s in segs(): by[s['part']].append(s)
    oi = 0
    for part in (1, 2):
        need = []
        for s in by[part]:
            f0, f1 = int(round(s['src'] * FPS)), int(round(s['end'] * FPS))
            need += list(range(f0, f1))
        ni = 0
        for fi, fr in enumerate(frames(part)):
            while ni < len(need) and need[ni] == fi:
                yield oi, fr; oi += 1; ni += 1
            if ni >= len(need): break


def render(stills=None):
    E = timeline()
    trk = fx.Tracker(540, 960)
    lips = Lips()
    face_s = None
    enc = None
    if not stills:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                '-vf', 'unsharp=5:5:0.55:5:5:0.0', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium',
                                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', os.path.join(HERE, 'video.mp4')], stdin=subprocess.PIPE)
    want = {int(round(s * FPS)) for s in stills} if stills else None
    for i, fr in out_frames():
        t = i / FPS
        small = cv2.resize(fr, (540, 960), interpolation=cv2.INTER_AREA)
        m, f = trk(small, int(t * 1000))
        if f is not None:
            f = np.array([f[0] * 2, f[1] * 2, f[2] * 2])
            face_s = f if face_s is None else face_s + 0.25 * (f - face_s)
        if face_s is None: face_s = np.array([520, 640, 330.0])
        # lips need landmarks on a sharper image: run on a face crop at full res
        fx_, fy_, fw_ = face_s
        cx0, cy0 = int(max(0, fx_ - fw_ * 1.2)), int(max(0, fy_ - fw_ * 1.2))
        cx1, cy1 = int(min(W, fx_ + fw_ * 1.2)), int(min(H, fy_ + fw_ * 1.6))
        if want is not None and i not in want and i > (max(want) if want else 0): break
        crop = fr[cy0:cy1, cx0:cx1]
        pts = lips.points(crop)
        if want is not None and i not in want: continue
        c = fx.Ctx(); c.W, c.H, c.t = W, H, t
        c.img = fr.astype(np.float32) / 255
        c.m = cv2.resize(m, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
        c.fx, c.fy, c.fw = face_s
        if pts is not None: lip_tint(c.img, (pts[0] + [cx0, cy0], pts[1] + [cx0, cy0]))
        enhance(c, face_s)
        # camera push for the query section (face up, panels below)
        u0, u1 = E['cam_up']
        if t >= u0:
            u = ease_inout((t - u0) / (u1 - u0))
            z = 1 + 0.19 * u; y0 = 309 * u
            M = np.float32([[z, 0, -(W * (z - 1) / 2)], [0, z, -y0 * z]])
            c.img = cv2.warpAffine(c.img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            c.m = cv2.warpAffine(c.m, M, (W, H), flags=cv2.INTER_LINEAR)
            c.fx, c.fy, c.fw = (c.fx - W / 2) * z + W / 2, (c.fy - y0) * z, c.fw * z
        for key, word, col in (('orbit_where', 'WHERE', CYAN), ('orbit_having', 'HAVING', AMBER)):
            a, b = E[key]
            if a <= t < b + 0.0: draw_orbit(c, word, col, t - a, b - a)
        draw_dialog(c, E, t)
        draw_workbench(c, E, t)
        draw_summary(c, E, t)
        draw_quiz(c, E, t)
        out = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if want is not None:
            p = os.path.join(HERE, 'stills', f'still_{t:05.2f}.png'); os.makedirs(os.path.dirname(p), exist_ok=True)
            cv2.imwrite(p, cv2.cvtColor(out, cv2.COLOR_RGB2BGR)); print('saved', p, flush=True)
        else:
            enc.stdin.write(out.tobytes())
            if i % 150 == 0: print(f'  {t:5.1f}s / {E["end"]:.1f}s', flush=True)
    if enc: enc.stdin.close(); enc.wait(); print('video done')


# ---------------- audio ----------------
def sfx_click(rng, loud=1.0):
    n = int(SR * 0.045)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # band-limit noise: crude high-pass by differencing, then soften
    hp = np.diff(noise, prepend=0)
    click = hp * np.exp(-t / 0.004) * 0.5
    thock = np.sin(2 * np.pi * rng.uniform(160, 240) * t) * np.exp(-t / 0.012) * 0.6
    rel = np.zeros(n); k = int(SR * rng.uniform(0.018, 0.03))
    rel[k:] = np.diff(rng.standard_normal(n - k), prepend=0) * np.exp(-(t[k:] - t[k]) / 0.003) * 0.25
    return (click + thock + rel) * loud * rng.uniform(0.7, 1.0)


def sfx_pop(f0=520, f1=880, dur=0.09, amp=0.5):
    t = np.arange(int(SR * dur)) / SR
    f = f0 + (f1 - f0) * t / dur
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (dur / 3)) * amp


def sfx_whoosh(dur=0.6, amp=0.35, seed=3):
    rng = np.random.default_rng(seed)
    n = int(SR * dur); t = np.arange(n) / SR
    x = rng.standard_normal(n)
    # moving low-pass: one-pole with sweeping coefficient
    y = np.zeros(n); a = 0.0
    for i in range(n):
        k = 0.02 + 0.25 * math.sin(math.pi * t[i] / dur) ** 2
        a += k * (x[i] - a); y[i] = a
    env = np.sin(np.pi * t / dur) ** 2
    return y * env * amp / (np.abs(y).max() + 1e-9)


def build_audio():
    E = timeline()
    voice = []
    srcs = {p: load_audio(p) for p in (1, 2)}
    fade = int(SR * 0.012)
    for s in segs():
        x = srcs[s['part']][int(round(s['src'] * SR)):int(round(s['end'] * SR))].copy()
        ramp = np.linspace(0, 1, fade)
        x[:fade] *= ramp; x[-fade:] *= ramp[::-1]
        voice.append(x)
    v = np.concatenate(voice)
    n = int(round(total() * SR)); v = np.pad(v, (0, max(0, n - len(v))))[:n]
    sf = np.zeros(n)
    def add(sig, t, gain=1.0):
        i = int(t * SR)
        if i >= n: return
        j = min(n, i + len(sig)); sf[i:j] += sig[:j - i] * gain
    rng = np.random.default_rng(7)
    # typing clicks: one per character, synced to the on-screen typing
    for line, s, e in E['wb_lines']:
        for k, ch in enumerate(line):
            tt = s + (e - s) * (k + 1) / len(line) + rng.uniform(-0.008, 0.008)
            add(sfx_click(rng, 1.25 if ch == ' ' else 1.0), tt, 0.035)
    add(sfx_click(rng, 1.6), E['wb_exec'], 0.045)
    add(sfx_click(rng, 1.3), E['wb_exec'] + 0.06, 0.035)   # ctrl+enter
    add(sfx_pop(700, 1100, 0.12, 0.5), E['wb_result'], 0.1)
    # gentle whooshes + pops on the visual entrances
    add(sfx_whoosh(0.55), E['orbit_where'][0] - 0.1, 0.08)
    add(sfx_whoosh(0.55, seed=5), E['orbit_having'][0] - 0.1, 0.08)
    for k in ('dlg_in', 'wb_in', 'sum_in', 'quiz_in'): add(sfx_whoosh(0.45, seed=9), E[k] - 0.12, 0.07)
    for k in ('dlg_l1', 'dlg_l2', 'dlg_r1', 'dlg_r2', 'dlg_hpulse', 'sum_w', 'sum_h', 'quiz_opts', 'cta_in'): add(sfx_pop(), E[k], 0.06)
    # write stems; voice processing + mix + loudness in ffmpeg
    def wav(path, x):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', path],
                       input=x.astype(np.float32).tobytes(), check=True)
    wav(os.path.join(HERE, 'voice_raw.wav'), v)
    wav(os.path.join(HERE, 'sfx.wav'), sf)
    print('voice', len(v) / SR, 's  sfx peak', float(np.abs(sf).max()))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'cuts':
        if os.path.exists(os.path.join(HERE, 'cuts.json')): os.remove(os.path.join(HERE, 'cuts.json'))
        for s in segs(): print(s)
        print('total', round(total(), 2), 's'); print(json.dumps({k: v for k, v in timeline().items() if k != 'wb_lines'}, indent=0))
    elif cmd == 'audio': build_audio()
    elif cmd == 'video':
        st = None
        if '--still' in sys.argv: st = [float(x) for x in sys.argv[sys.argv.index('--still') + 1].split(',')]
        render(st)
