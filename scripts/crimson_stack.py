#!/usr/bin/env python3
"""Crimson Stack: turn a talking-head video into a reel in the saved "Crimson Stack" style
(styles/crimson-stack/STYLE.md): speaker cut out onto red and cream graphic backgrounds,
mixed with raw shots, and stacked word-by-word captions in heavy sans + bold script.

  Render:        python crimson_stack.py in.mp4 out.mp4 --handle @you
  Check frames:  python crimson_stack.py in.mp4 check.png --still 2,9,20
  Custom title:  python crimson_stack.py in.mp4 out.mp4 --title "Bali.|Upload"
  Re-render:     python crimson_stack.py in.mp4 out.mp4 --plan in_crimson.json

The first run transcribes the words (scripts/words.py) and writes <video>_crimson.json next to the
video. Fix a misheard word, change a word's look (k: title / sans / script / outline, a: teal accent)
or a stack's layout there, then render again with --plan.
"""
import argparse, json, math, os, re, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fx  # shared helpers: compositing, person segmentation, smoothing  # noqa: E402

ROOT = fx.ROOT
STYLE = json.load(open(os.path.join(ROOT, 'styles', 'crimson-stack', 'style.json')))
hx = lambda v: tuple(int(v.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
PAL = {k: hx(v) for k, v in STYLE['palette'].items()}
F01 = {k: np.array(v, np.float32) / 255.0 for k, v in PAL.items()}

LAYOUTS = [l['id'] for l in STYLE['layouts']]
SEQUENCE = [l for l in STYLE['default_sequence'] if l not in ('outro', 'duotone')]
CREAM_BG = {'cream-card', 'red-sun', 'plain-cream'}       # top of frame is cream -> crimson text
NO_SPEAKER = {'blur-stripes'}
WEB = {'web', 'web-full'}  # website walkthrough layouts, switched on by time from the plan's "web" block
CLEAN_LOOK = False  # --clean: no blur, no duotone flash, no blurred card (natural look)

_fp = lambda n: os.path.join(ROOT, 'fonts', n)
FONT_FILES = {'sans': _fp('ArchivoBlack-Regular.ttf'), 'cond': _fp('Anton-Regular.ttf'),
              'script': _fp('Lobster-Regular.ttf') if os.path.exists(_fp('Lobster-Regular.ttf')) else _fp('PlayfairDisplay-Italic.ttf')}
_fc = {}
def font(kind, size):
    k = (kind, int(size))
    if k not in _fc: _fc[k] = ImageFont.truetype(FONT_FILES[kind], max(6, int(size)))
    return _fc[k]

FILLER = set("""a an the is are am was were be been being to of in on at for and or but so if that this these those it its
 i you your we our they their them he she his her my me us with as by from into than then when what who whom how why just
 very really all any some there here do does did have has had can could will would should shall may might must not no
 gonna wanna it's that's i'm you're they're we're don't isn't can't also too about up out""".split())
CLEAN = re.compile(r'^[\s,;:"“”‘’…\-]+|[\s,;:"“”‘’…\-]+$')


# ---------------- plan: words -> stacks -> layouts ----------------
def transcribe(src):
    wj = os.path.splitext(src)[0] + '.words.json'
    if not os.path.exists(wj):
        print('Finding your words (one time per video)...', flush=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'words.py'), src], check=True, stdout=subprocess.DEVNULL)
    return [w for w in json.load(open(wj)) if CLEAN.sub('', w['w'])]


def style_words(items, si, layout, auto_title):
    """Decide each word's look: filler -> script, key words -> heavy sans, repeats -> outline."""
    out, prev = [], None
    for j, w in enumerate(items):
        raw = CLEAN.sub('', w['w']); t = raw.rstrip('.?!') or raw; low = t.lower()
        k = 'script' if low in FILLER else 'sans'
        if prev is not None and low == prev: k = 'outline'
        prev = low
        if k == 'script': t = t if t[:1].isupper() and low in ('i', "i'm") else low
        elif k == 'outline': t = t.upper()
        else: t = t[:1].upper() + t[1:]
        out.append({'t': t, 's': round(w['s'], 2), 'k': k})
    sans = [o for o in out if o['k'] == 'sans' and len(o['t']) >= 4]
    if sans:  # the longest key word of the stack shouts in caps; every 3rd stack on red gets a teal accent
        big = max(sans, key=lambda o: len(o['t'])); big['t'] = big['t'].upper()
        if si % 3 == 2 and layout not in CREAM_BG and layout != 'raw-room': big['a'] = True
    if auto_title and si == 0:  # opening title: the first two key words, skipping filler like "I" or "so"
        keys = [o for o in out if o['k'] != 'script'][:2]
        for o in keys: o['k'] = 'title'; o['t'] = o['t'][:1].upper() + o['t'][1:].lower(); o.pop('a', None)
        if keys: keys[0]['t'] += '.'
    return out


def build_plan(words, dur, a):
    stacks, cur = [], []
    for w in words:
        if cur and (re.search(r'[.?!…]["”]?$', cur[-1]['w']) or w['s'] - cur[-1]['e'] > 0.7
                    or len(cur) >= a.max_words or w['s'] - cur[0]['s'] > 4.5):
            stacks.append(cur); cur = []
        cur.append(w)
    if cur: stacks.append(cur)
    seq = [l.strip() for l in a.layouts.split(',')] if a.layouts else SEQUENCE
    plan, li, seg_start = [], 0, 0.0
    for si, st in enumerate(stacks):
        start = 0.0 if si == 0 else st[0]['s']
        end = stacks[si + 1][0]['s'] if si + 1 < len(stacks) else dur
        if si > 0 and start - seg_start >= a.hold:
            li += 1; seg_start = start
            while seq[li % len(seq)] in NO_SPEAKER and len(st) < 4: li += 1
        layout = seq[li % len(seq)]
        plan.append({'start': round(start, 2), 'end': round(end, 2), 'layout': layout,
                     'words': style_words(st, si, layout, auto_title=not a.title and not a.no_title)})
    if a.title and plan:  # custom opening title, shown on top of the first stack
        lines = [t for t in a.title.split('|') if t.strip()]
        plan[0]['words'] = [{'t': t.strip(), 's': round(0.25 * i, 2), 'k': 'title'} for i, t in enumerate(lines)] + plan[0]['words']
    return {'style': 'crimson-stack', 'handle': a.handle, 'stacks': plan}


# ---------------- drawing ----------------
def word_img(s, kind, size, color, shadow=False):
    size = float(size)
    fk = 'sans' if kind in ('title', 'outline') else kind
    f = font(fk, size); stroke = max(2, int(size * 0.05)) if kind == 'outline' else 0
    pad = int(size * 0.3) + stroke + 4
    asc, desc = f.getmetrics()
    w, h = int(f.getlength(s)) + 2 * pad, asc + desc + 2 * pad
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == 'outline':
        d.text((pad, pad), s, font=f, fill=(0, 0, 0, 0), stroke_width=stroke, stroke_fill=tuple(color) + (255,))
        # stroke draws outside and inside the glyph; punch the glyph body back out so only the outline is left
        hole = Image.new('L', (w, h), 0); ImageDraw.Draw(hole).text((pad, pad), s, font=f, fill=255)
        hole = hole.filter(ImageFilter.MinFilter(3)) if stroke > 3 else hole
        a = np.asarray(im.split()[3], np.float32) * (1 - np.asarray(hole, np.float32) / 255)
        im.putalpha(Image.fromarray(a.astype(np.uint8)))
    else:
        sw = max(2, int(size * 0.07)) if shadow == 'strong' else 0
        d.text((pad, pad), s, font=f, fill=tuple(color) + (255,), stroke_width=sw, stroke_fill=(28, 16, 20, 255))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.split()[3].point(lambda v: v * 110 // 255))
        sh = sh.filter(ImageFilter.GaussianBlur(max(2, size * 0.06)))
        out = Image.new('RGBA', im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, int(size * 0.03))); out.alpha_composite(im)
        im = out
    top = f.getbbox('H')[1]
    return im, pad, top


def size_of(kind, S):
    z = STYLE['captions']['sizes']
    return {'title': z['title'], 'sans': z['sans'], 'outline': z['sans'] * 1.05, 'script': z['script']}[kind] * S


def layout_lines(words, maxchars=10):
    """Group words into lines: titles and outlines alone, short runs of the same look share a line."""
    lines = []
    for i, w in enumerate(words):
        L = lines[-1] if lines else None
        if (L and w['k'] == L['k'] and w['k'] in ('sans', 'script') and len(L['w']) < 3
                and sum(len(words[x]['t']) for x in L['w']) + len(w['t']) <= maxchars):
            L['w'].append(i)
        else:
            lines.append({'k': w['k'], 'w': [i]})
    return lines


class StackArt:
    """Pre-rendered word images and their positions for one stack."""
    def __init__(self, st, W, H, face, base_color, box=None):
        S = W / 1080; self.items = []; face_x, face_y, face_w = face
        if box: S *= box.get('scale', 1.0)  # captions inside a box (website layouts): smaller, no head avoidance
        head_top, head_bot = face_y - 1.5 * face_w, face_y + 1.1 * face_w  # lines level with the head must fit beside it
        words = st['words']
        titles = [w for w in words if w['k'] == 'title']
        if titles and (not box or box.get('low')) and face_y < H * 0.42:  # a big face fills the top: the title goes on a cream label below the chin
            self.label = title_label(titles, W, S)
            words = [w for w in words if w['k'] != 'title']
        else: self.label = None
        lines = layout_lines(words, box.get('chars', 10) if box else 10)
        side = 'right' if face_x < W * 0.5 else 'left'
        centre = st['layout'] in NO_SPEAKER
        shadow = ('strong' if box and box.get('low') else True) if st['layout'] == 'raw-room' else False
        y = box['y0'] if box else H * 0.045; placed = []
        for L in lines:
            kind = L['k']; size = size_of(kind, S)
            if kind in ('sans', 'outline'):  # short key words get bigger, like the reference ("META", "PAGE")
                n = sum(len(words[i]['t']) for i in L['w']) + len(L['w']) - 1
                size *= max(1.0, min(1.45, 6.5 / max(1, n)))
            f = font('sans' if kind in ('title', 'outline') else kind, size); sp = f.getlength(' ')
            widths = [f.getlength(words[i]['t']) for i in L['w']]; lw = sum(widths) + sp * (len(widths) - 1)
            maxw = (box['x1'] - box['x0']) if box else W * 0.88
            if not box and not centre and kind != 'title' and head_top < y + size and y < head_bot:
                free = (W * 0.95 - (face_x + 1.1 * face_w)) if side == 'right' else ((face_x - 1.1 * face_w) - W * 0.06)
                maxw = min(maxw, max(free, W * 0.22))
            if lw > maxw:  # shrink a line that would run off the frame
                size *= maxw / lw; f = font('sans' if kind in ('title', 'outline') else kind, size); sp = f.getlength(' ')
                widths = [f.getlength(words[i]['t']) for i in L['w']]; lw = sum(widths) + sp * (len(widths) - 1)
            if box: x = box['x0'] if box['align'] == 'left' else (box['x0'] + box['x1'] - lw) / 2 if box['align'] == 'center' else box['x1'] - lw
            elif centre: x = (W - lw) / 2
            elif kind == 'title' or side == 'left': x = W * 0.06
            else: x = W * 0.95 - lw
            cap = f.getbbox('H'); capH = cap[3] - cap[1]
            for i, wd in zip(L['w'], widths):
                w = words[i]
                col = PAL['teal'] if w.get('a') else base_color
                im, pad, top = word_img(w['t'], kind, size, col, shadow)
                placed.append({'s': float(w['s']), 'im': im, 'x': x - pad, 'y': y - pad - top, 'size': size, 'guard': not (box and box.get('low'))})
                x += wd + sp
            y += capH + size * (0.42 if kind == 'script' else 0.30)
        if centre:  # vertically centre the statement card
            dy = H * 0.42 - y / 2 - H * 0.02
            for p in placed: p['y'] += dy
        if box and box.get('mixed'):  # one wrapped paragraph: bold and script words share lines (website layout)
            placed = self.mixed(words, W, H, S, box, base_color, shadow)
        if self.label:
            lab = self.label
            ly = H * 0.80 if box and box.get('low') else H * 0.70
            placed.append({'s': float(titles[0]['s']), 'im': lab, 'x': (W - lab.width) / 2 if box else W * 0.05, 'y': ly, 'size': 60 * S})
        self.items = placed


def title_label(titles, W, S):
    """Opening title on a cream rounded label, crimson heavy type (used when the face fills the top of the frame)."""
    size = 150 * S; f = font('sans', size); maxw = W * 0.84
    while max(f.getlength(t['t']) for t in titles) > maxw: size *= 0.93; f = font('sans', size)
    cap = f.getbbox('H'); capH = cap[3] - cap[1]; top = cap[1]; gap = size * 0.22; padx, pady = 44 * S, 36 * S
    tw = max(f.getlength(t['t']) for t in titles); th = capH * len(titles) + gap * (len(titles) - 1)
    im = Image.new('RGBA', (int(tw + 2 * padx), int(th + 2 * pady + size * 0.12)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], int(40 * S), fill=PAL['cream'] + (255,))
    y = pady
    for t in titles:
        d.text((padx, y - top), t['t'], font=f, fill=PAL['crimson'] + (255,)); y += capH + gap
    return shadowed_label(im, S)


def shadowed_label(im, S):
    pad = int(30 * S); out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(im.split()[3].point(lambda v: v * 90 // 255))
    out.paste(sh, (pad, pad + int(10 * S)), sh); out = out.filter(ImageFilter.GaussianBlur(14 * S)); out.alpha_composite(im, (pad, pad))
    return out


def _mixed(self, words, W, H, S, box, base_color, shadow):
    """Wrap words into centred lines across the box width, each word in its own look, baselines aligned."""
    maxw = box['x1'] - box['x0']; items = []
    for w in words:
        kind = w['k'] if w['k'] != 'title' else 'sans'
        size = size_of(kind, S); f = font('sans' if kind in ('title', 'outline') else kind, size)
        col = PAL['teal'] if w.get('a') else base_color
        im, pad, top = word_img(w['t'], kind, size, col, shadow)
        cap = f.getbbox('H'); items.append((w, im, pad, top, f.getlength(w['t']), cap[3] - cap[1], f.getlength(' '), size))
    lines, cur, cw = [], [], 0
    for it in items:
        add = it[4] + (it[6] if cur else 0)
        if cur and cw + add > maxw: lines.append(cur); cur, cw = [], 0; add = it[4]
        cur.append(it); cw += add
    if cur: lines.append(cur)
    placed, y = [], box['y0']
    for L in lines:
        capH = max(it[5] for it in L); lw = sum(it[4] for it in L) + sum(it[6] for it in L[1:])
        x = (box['x0'] + box['x1'] - lw) / 2; base = y + capH
        for k, (w, im, pad, top, wd, ch, sp, size) in enumerate(L):
            if k: x += sp
            placed.append({'s': float(w['s']), 'im': im, 'x': x - pad, 'y': base - ch - pad - top, 'size': size, 'guard': False})
            x += wd
        y = base + capH * 0.42
    return placed


StackArt.mixed = _mixed


def ghost_in(c, p, t, alpha=1.0):
    q = (t - p['s']) / STYLE['captions']['animate']['duration_s']
    if q < 0: return
    q = fx.clamp(q); e = fx.ease_out(q); S = c.W / 1080
    an = STYLE['captions']['animate']
    f0 = 0.55 if CLEAN_LOOK else an['from_opacity']
    a = (f0 + (1 - f0) * e) * alpha
    im = p['im']
    r = 0 if CLEAN_LOOK else an['blur_px'] * S * (1 - e)
    if r > 0.6: im = im.filter(ImageFilter.GaussianBlur(r))
    fw = c.fw; c.fw = fw * 0.8  # guard the face itself, not the hair beside it
    fx.comp(c, im, p['x'], p['y'] + an['rise_px'] * S * (1 - e), a, guard=p.get('guard', True))
    c.fw = fw


def make_bg(layout, W, H, face):
    S = W / 1080; cr, cm = PAL['crimson'], PAL['cream']; fx_, fy_, fw_ = face
    im = Image.new('RGB', (W, H), cm if layout in CREAM_BG else cr); d = ImageDraw.Draw(im)
    if layout == 'red-card':
        d.rounded_rectangle([-200, H * 0.78, W - 8 * S, H * 0.92], int(70 * S), fill=cm)
    elif layout == 'cream-card':
        d.rounded_rectangle([-200, H * 0.33, W - 10 * S, H * 0.92], int(70 * S), fill=cr)
    elif layout == 'red-sun':
        r = W * 0.40; cx, cy = fx_ - W * 0.08, fy_ - fw_ * 0.1
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cr)
        d.polygon([(W, H * 0.50), (W, H * 0.92), (0, H * 0.92), (0, H * 0.87)], fill=cr)
    elif layout == 'white-sun':
        r = W * 0.37; d.ellipse([fx_ - r, fy_ - r, fx_ + r, fy_ + r], fill=(250, 248, 244))
    elif layout in ('stripes', 'blur-stripes'):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        band = ((xx - 0.7 * yy) / (250 * S)) % 2.0 < 0.8
        arr = np.where(band[..., None], np.array(cm, np.uint8), np.array(cr, np.uint8)).astype(np.uint8)
        im = Image.fromarray(arr)
        if layout == 'blur-stripes': im = im.filter(ImageFilter.GaussianBlur(40 * S))
    return np.asarray(im, np.float32) / 255.0


def cutout(bg, frame, m, S):
    """Speaker over the background, with a thin soft cream halo around the silhouette."""
    k = int(3 * S) * 2 + 1
    dil = cv2.dilate((m > 0.5).astype(np.uint8), np.ones((k, k), np.uint8)).astype(np.float32)
    dil = cv2.GaussianBlur(dil, (0, 0), 1.5 * S)
    ha = (np.clip(dil - m, 0, 1) * 0.9)[..., None]; m3 = m[..., None]
    img = bg * (1 - ha) + F01['cream'] * ha
    return img * (1 - m3) + frame * m3


def duotone(img):
    g = (img @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
    return np.array([0.06, 0.22, 0.27], np.float32) * (1 - g) + np.array([0.55, 0.97, 0.96], np.float32) * g


def ig_glyph(size, grad=False):
    Sx = size * 4; im = Image.new('RGBA', (Sx, Sx), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = int(Sx * 0.09); c = (255, 255, 255, 255)
    d.rounded_rectangle([w / 2, w / 2, Sx - w / 2, Sx - w / 2], int(Sx * 0.28), outline=c, width=w)
    r = Sx * 0.22; d.ellipse([Sx / 2 - r, Sx / 2 - r, Sx / 2 + r, Sx / 2 + r], outline=c, width=w)
    rr = Sx * 0.06; d.ellipse([Sx * 0.75 - rr, Sx * 0.25 - rr, Sx * 0.75 + rr, Sx * 0.25 + rr], fill=c)
    im = im.resize((size, size), Image.LANCZOS)
    if grad:
        yy, xx = np.mgrid[0:size, 0:size].astype(np.float32); u = ((xx - yy) / size + 1) / 2  # bottom-left -> top-right
        stops = np.array([[254, 218, 117], [250, 126, 30], [214, 41, 118], [150, 47, 191], [79, 91, 213]], np.float32)
        p = u * (len(stops) - 1); i0 = np.clip(p.astype(int), 0, len(stops) - 2); fr = (p - i0)[..., None]
        rgb = stops[i0] * (1 - fr) + stops[i0 + 1] * fr
        g = Image.fromarray(rgb.astype(np.uint8)).convert('RGBA'); g.putalpha(im.split()[3]); im = g
    return im


def handle_img(handle, size):
    f = font('cond', size); w = int(f.getlength(handle)) + 8; asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w, asc + desc + 8), (0, 0, 0, 0)); ImageDraw.Draw(im).text((4, 4), handle, font=f, fill=(255, 255, 255, 255))
    return im



# ---------------- website walkthrough ----------------
class WebClip:
    """Frames of the website screen recording, fetched by time (reads forward, re-opens only to jump back)."""
    def __init__(self, path, w, h):
        self.path, self.w, self.h = path, w, h
        _, self.fps, self.dur, _, _ = fx.probe(path)
        self.gen, self.idx, self.cur = None, -1, None

    def _open(self, k):
        vf = f'fps={self.fps},scale={self.w}:{self.h}:flags=lanczos,format=rgb24'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{k / self.fps:.3f}', '-i', self.path, '-vf', vf, '-f', 'rawvideo', '-'],
                             stdout=subprocess.PIPE, bufsize=10 ** 8)
        n = self.w * self.h * 3
        def g():
            try:
                while True:
                    b = p.stdout.read(n)
                    if len(b) < n: break
                    yield np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3)
            finally:
                if p.poll() is None: p.kill()
                p.stdout.close(); p.wait()
        self.gen, self.idx = g(), k - 1

    def get(self, wt):
        k = int(fx.clamp(wt, 0, self.dur - 1.0 / self.fps) * self.fps)
        if self.gen is None or k < self.idx or k - self.idx > self.fps * 3: self._open(k)
        while self.idx < k:
            nxt = next(self.gen, None)
            if nxt is None: break
            self.cur = nxt; self.idx += 1
        return self.cur


def web_time(web, t):
    """Where the website recording should be at video time t: piecewise-linear through the sync anchors."""
    pts = web.get('sync') or [[web['start'], 0.0], [web['end'], web['dur']]]
    pts = sorted(pts)
    if t <= pts[0][0]: return pts[0][1]
    for (t0, w0), (t1, w1) in zip(pts, pts[1:]):
        if t <= t1: return w0 + (w1 - w0) * (t - t0) / max(1e-6, t1 - t0)
    return pts[-1][1]


def split_amount(web, t, ramp=0.45):
    """0 = website full screen, 1 = split (website card + you); eased ramps after each full-screen span."""
    a = 1.0
    for f0, f1 in web.get('full', []):
        if f0 <= t < f1: a = 0.0
        elif f1 <= t < f1 + ramp: a = min(a, (t - f1) / ramp)
        elif f0 - ramp <= t < f0 and f0 > web['start'] + 0.01: a = min(a, (f0 - t) / ramp)
    return fx.ease_inout(a)


def web_rects(W, H, S):
    """(x, y, w, h) of the website card: full screen and split. The website keeps its own proportions."""
    ar = 1080 / 1920
    fh = 1500 * S; full = ((W - fh * ar) / 2, 70 * S, fh * ar, fh)
    sh_ = 1150 * S; split = (40 * S, 90 * S, sh_ * ar, sh_)
    return full, split


def web_caption_box(mode, W, H, S):
    full, split = web_rects(W, H, S)
    if mode == 'web-full':
        return {'x0': 60 * S, 'x1': W - 60 * S, 'y0': full[1] + full[3] + 50 * S, 'align': 'center', 'scale': 0.6, 'chars': 24, 'mixed': True}
    return {'x0': 44 * S, 'x1': 560 * S, 'y0': split[1] + split[3] + 70 * S, 'align': 'left', 'scale': 0.8}


_rm = {}
def round_mask(w, h, r, blur=0):
    k = (w, h, r, blur)
    if k not in _rm:
        pad = int(blur * 2.5); m = Image.new('L', (w + 2 * pad, h + 2 * pad), 0)
        ImageDraw.Draw(m).rounded_rectangle([pad, pad, pad + w - 1, pad + h - 1], r, fill=255)
        if blur: m = m.filter(ImageFilter.GaussianBlur(blur))
        _rm[k] = (np.asarray(m, np.float32)[..., None] / 255.0, pad)
    return _rm[k]


def paste(img, src, x, y, mask, alpha=1.0):
    H, W = img.shape[:2]; h, w = mask.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0: return
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
    s_ = src if np.ndim(src) == 1 else src[y0 - y:y1 - y, x0 - x:x1 - x]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + s_ * m


def draw_card(img, web_rgb, rect, S):
    """The website inside a rounded cream-framed card with a soft shadow."""
    x, y, w, h = (int(round(v)) for v in rect); b = max(3, int(7 * S)); r = int(34 * S)
    sm, pad = round_mask(w + 2 * b, h + 2 * b, r + b, blur=int(18 * S))
    paste(img, np.zeros(3, np.float32), x - b - pad, y - b - pad + int(12 * S), sm, 0.45)
    fm, _ = round_mask(w + 2 * b, h + 2 * b, r + b)
    paste(img, F01['cream'], x - b, y - b, fm)
    im = cv2.resize(web_rgb, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    wm_, _ = round_mask(w, h, r)
    paste(img, im, x, y, wm_)


def pip_speaker(bg, frame, m, face, W, H, S, alpha):
    """You, cut out and scaled down into the lower right, with the cream halo, over the background."""
    k = 0.56; fx_, fy_, _ = face
    ox, oy = W * 0.80 - k * fx_, H * 0.745 - k * fy_
    M = np.float32([[k, 0, ox], [0, k, oy]])
    fr = cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    mm = cv2.warpAffine(m, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    # keep the body running off the bottom edge: below the original frame's bottom the mask stays as it was there
    return cutout(bg, fr, mm * alpha, S), mm * alpha


# ---------------- video ----------------
def read(path, W, H, crop, fr):
    vf = (f'{crop},' if crop else '') + f'fps={fr},scale={W}:{H}:flags=bicubic,format=rgb24'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf, '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=10 ** 8)
    n = W * H * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally:
        if p.poll() is None: p.kill()
        p.stdout.close(); p.wait()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('src'); ap.add_argument('dst')
    ap.add_argument('--plan', help='edited <video>_crimson.json to render from')
    ap.add_argument('--handle', help='your handle for the watermark and outro, e.g. @yourname')
    ap.add_argument('--title', help='opening title lines joined with |, e.g. "Bali.|Upload"')
    ap.add_argument('--no-title', action='store_true', help='no big opening title')
    ap.add_argument('--layouts', help='comma-separated layout order to cycle through')
    ap.add_argument('--hold', type=float, default=2.0, help='minimum seconds before the background changes')
    ap.add_argument('--max-words', type=int, default=7, help='most words in one caption stack')
    ap.add_argument('--no-outro', action='store_true')
    ap.add_argument('--still', help='comma-separated seconds: save PNG check frames instead of a video')
    ap.add_argument('--width', type=int, default=1080)
    ap.add_argument('--words', help='use this words.json instead of transcribing (e.g. from crimson_prep.py)')
    ap.add_argument('--prep', help='<out>.prep.json from crimson_prep.py (spans where the speaker must be hidden)')
    ap.add_argument('--web', help='website screen recording to show as a walkthrough card')
    ap.add_argument('--web-start', type=float, help='video second the walkthrough starts')
    ap.add_argument('--web-end', type=float, help='video second the walkthrough ends (the whole recording plays in between)')
    ap.add_argument('--clean', action='store_true', help='natural look: no blur, no duotone flash, no blurred card')
    a = ap.parse_args()
    global CLEAN_LOOK

    fr, fps, dur, sw, sh = fx.probe(a.src)
    crop = None
    if sw > sh * 0.6:  # wider than 9:16 -> centre-crop to vertical
        crop = 'crop=ih*9/16:ih'; print('Note: cropping to a vertical 9:16 frame.', flush=True); sw = int(sh * 9 / 16)
    W = a.width; H = int(round(W * 16 / 9 / 2)) * 2
    aw, ah = 540, 960; S = W / 1080; sc = W / aw

    if a.plan:
        plan = json.load(open(a.plan))
        if a.handle: plan['handle'] = a.handle
    else:
        words = [w for w in json.load(open(a.words)) if CLEAN.sub('', w['w'])] if a.words else transcribe(a.src)
        plan = build_plan(words, dur, a)
        plan['clean'] = a.clean
        if a.prep: plan['hide'] = json.load(open(a.prep)).get('hide', [])
        if a.web:
            ws, we = a.web_start or 0.0, a.web_end or dur
            plan['web'] = {'path': os.path.abspath(a.web), 'start': ws, 'end': we, 'full': [], 'sync': []}
            for st in plan['stacks']:
                if ws <= st['start'] < we: st['layout'] = 'web'
        pj = os.path.splitext(a.src)[0] + '_crimson.json'
        try:
            json.dump(plan, open(pj, 'w'), indent=1, ensure_ascii=False); print('Plan saved:', pj, flush=True)
        except OSError: pass
    stacks = plan['stacks']; handle = plan.get('handle')
    CLEAN_LOOK = bool(plan.get('clean') or a.clean)
    low = plan.get('captions') == 'low'  # big captions under the chin on raw shots (for a face that fills the frame)
    for l in (st['layout'] for st in stacks):
        if l not in LAYOUTS and l not in WEB: sys.exit(f"Unknown layout '{l}'. Use one of: {', '.join(LAYOUTS + sorted(WEB))}")
    hide = plan.get('hide', [])
    web = plan.get('web'); webclip = None
    if web:
        full_r, split_r = web_rects(W, H, S)
        webclip = WebClip(web['path'], int(round(full_r[2])), int(round(full_r[3])))
        web['dur'] = webclip.dur
        print(f"Website walkthrough: {web['start']:.1f}s to {web['end']:.1f}s, whole {webclip.dur:.1f}s recording", flush=True)

    # layout changes, stripe wipes (every 10 s or so) and the outro
    changes = [st['start'] for i, st in enumerate(stacks) if i and st['layout'] != stacks[i - 1]['layout']]
    wipes, last = [], -99.0
    for t in changes:
        if t - last >= 10 and t > 6 and not (web and web['start'] - 3 < t < web['end']): wipes.append(t); last = t
    if web: wipes = sorted(wipes + [web['start']] + ([web['end']] if web['end'] < dur - 1 else []))
    o_cfg = plan.get('outro', {}); o_len = float(o_cfg.get('duration', STYLE['outro']['duration_s']))
    o_cap = float(o_cfg.get('caption_opacity', STYLE['outro']['caption_opacity']))
    outro = dur - o_len if handle and not a.no_outro and dur > 8 else None

    stills = sorted({int(round(float(s) * fps)) for s in a.still.split(',')}) if a.still else None

    print('Pass 1: finding your face...', flush=True)
    det = cv2.FaceDetectorYN.create(os.path.join(ROOT, 'models', 'yunet.onnx'), '', (aw, ah), 0.6, 0.3, 20)
    faces = []
    for f_ in read(a.src, aw, ah, crop, fr):
        _, f = det.detect(cv2.cvtColor(f_, cv2.COLOR_RGB2BGR))
        if f is not None and len(f): r = max(f, key=lambda r: r[2] * r[3] * r[-1]); faces.append((r[0] + r[2] / 2, r[1] + r[3] / 2, r[2]))
        else: faces.append(None)
    sm = fx.smooth(faces, fps)
    if sm is None: sm = np.tile([aw * 0.45, ah * 0.38, aw * 0.18], (len(faces), 1))
    sm = sm * sc
    nfr = len(sm)
    seg_face = lambda st: tuple(np.median(sm[min(int(st['start'] * fps), nfr - 1):max(min(int(st['end'] * fps), nfr), min(int(st['start'] * fps), nfr - 1) + 1)], 0))

    trk = fx.Tracker(aw, ah)
    enc = None
    if not stills:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fr), '-i', '-',
                                '-i', a.src, '-map', '0:v', '-map', '1:a:0?', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium',
                                '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', a.dst], stdin=subprocess.PIPE)
    print('Pass 2: building the Crimson Stack look...', flush=True)
    bg_cache, art_cache, si = {}, {}, 0
    wm = handle_img(handle, int(24 * S)) if handle else None
    glyph_s = ig_glyph(int(42 * S)) if handle else None
    glyph_w, glyph_c = (ig_glyph(int(120 * S)), ig_glyph(int(120 * S), True)) if outro else (None, None)
    hbig = handle_img(handle, int(32 * S)) if outro else None
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    wipe_s = (xx - 0.7 * yy + 0.7 * H) / (W + 0.7 * H); wipe_band = ((xx - 0.7 * yy) / (250 * S)) % 2.0 < 0.8; del yy, xx

    for i, frame in enumerate(read(a.src, W, H, crop, fr)):
        t = i / fps
        if stills is not None and i not in stills:
            if i > stills[-1]: break
            if i + 1 not in stills: trk.prev = None; continue
        warm = stills is not None and i not in stills  # the frame before a check frame only warms up the cutout
        while si + 1 < len(stacks) and t >= stacks[si + 1]['start']: si += 1
        st = stacks[si]; L = st['layout']
        small = cv2.resize(frame, (aw, ah), interpolation=cv2.INTER_AREA)
        m8, _ = trk(small, int(t * 1000))
        m = cv2.resize(m8, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        img = frame.astype(np.float32) / 255.0
        c = fx.Ctx(); c.W, c.H, c.t = W, H, t
        c.fx, c.fy, c.fw = sm[min(i, nfr - 1)]
        in_outro = outro is not None and t >= outro
        hidden = any(h0 <= t < h1 for h0, h1 in hide)
        mode = None
        if web and web['start'] <= t < web['end'] and not in_outro:
            amt = split_amount(web, t); mode = 'web' if amt >= 0.5 else 'web-full'
            rect = tuple(f + (s_ - f) * amt for f, s_ in zip(full_r, split_r))
            bg = np.empty((H, W, 3), np.float32); bg[:] = F01['crimson']
            spk = 0.0 if hidden else amt
            if spk > 0.01: img, c.m = pip_speaker(bg, img, m, seg_face(st), W, H, S, spk)
            else: img = bg; c.m = np.zeros((H, W), np.float32)
            draw_card(img, webclip.get(web_time(web, t)), rect, S)
            c.fx, c.fy, c.fw = W * 0.80, H * 0.745, c.fw * 0.56
        elif in_outro or L == 'raw-room':
            c.m = m
        else:
            if si not in bg_cache: bg_cache.clear(); bg_cache[si] = make_bg(L, W, H, seg_face(st))
            if L in NO_SPEAKER: img = bg_cache[si].copy(); c.m = np.zeros((H, W), np.float32)
            else: img = cutout(bg_cache[si], img, m, S); c.m = m
            if L == 'stripes' and not CLEAN_LOOK and t - st['start'] < 0.2 and (si == 0 or stacks[si - 1]['layout'] != 'stripes'): img = duotone(img)
        if in_outro: img = img * (1 - (1 - STYLE['outro']['darken_to']) * fx.clamp((t - outro) / 0.4))  # ease into the dark
        c.img = img

        # captions
        key = (si, mode)
        if key not in art_cache:
            art_cache.clear()
            base = PAL['crimson'] if (L in CREAM_BG and not in_outro and not mode) else PAL['white']
            if mode: cbox = web_caption_box(mode, W, H, S)
            elif low and (L == 'raw-room' or in_outro):
                cbox = {'x0': W * 0.05, 'x1': W * 0.95, 'y0': H * 0.60, 'align': 'center', 'scale': 1.0, 'chars': 18, 'low': True}
            else: cbox = None
            art_cache[key] = StackArt(st, W, H, seg_face(st), base, cbox)
        for p in art_cache[key].items: ghost_in(c, p, t, o_cap if in_outro else 1.0)

        # handle watermark (opposite side to the captions), or the outro logo
        if handle and mode == 'web-full':  # full-screen website: small handle at the very bottom, off the site
            fx.comp(c, glyph_s, W / 2 - glyph_s.width - 8 * S - wm.width / 2, H - 62 * S, 0.85)
            fx.comp(c, wm, W / 2 - wm.width / 2 + glyph_s.width / 2, H - 62 * S + (glyph_s.height - wm.height) / 2, 0.85)
        elif handle and (mode or (low and not in_outro)):  # top right, clear of the card / low captions
            fx.comp(c, glyph_s, W - 66 * S - glyph_s.width / 2, 40 * S, 0.85)
            fx.comp(c, wm, W - 66 * S - wm.width / 2 if wm.width < 120 * S else W - 20 * S - wm.width, 40 * S + glyph_s.height + 6 * S, 0.85)
        elif handle and not in_outro:
            right = seg_face(st)[0] >= W * 0.5
            gx = W * 0.88 if right else W * 0.07; gy = H * 0.60
            fx.comp(c, glyph_s, gx - glyph_s.width / 2 + (0 if right else glyph_s.width / 2), gy, 0.85)
            fx.comp(c, wm, gx - (wm.width / 2 if right else 0), gy + glyph_s.height + 6 * S, 0.85)
        if in_outro:
            q = t - outro; pop = fx.ease_back(q / 0.3)
            g = glyph_c if (0.3 < q < 1.6 and int(q / 0.22) % 2 == 0) or q >= 1.6 else glyph_w
            gy = H * 0.885 if low else H * 0.62
            fx.place(c, g, W / 2, gy, max(0.01, pop) * (0.75 if low else 1), 0, 1.0)
            fx.comp(c, hbig, W / 2 - hbig.width / 2, gy + g.height * (0.45 if low else 0.6) + 8 * S, fx.clamp(q / 0.3))

        # stripe wipe on some background changes
        for tw in wipes:
            u = (t - (tw - 0.18)) / 0.36
            if 0 <= u <= 1:
                cov = (wipe_s > 1 - 2 * u) & (wipe_s < 2 - 2 * u)
                col = np.where(wipe_band[..., None], F01['cream'], F01['crimson'])
                c.img = np.where(cov[..., None], col, c.img)

        out = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if warm: continue
        if stills is not None:
            p = a.dst if len(stills) == 1 else a.dst.replace('.png', f'_{t:.2f}.png')
            cv2.imwrite(p, cv2.cvtColor(out, cv2.COLOR_RGB2BGR)); print('saved', p, flush=True)
        else:
            enc.stdin.write(out.tobytes())
            if i % int(fps * 5) == 0: print(f'  {t:5.1f}s / {dur:.1f}s', flush=True)
    if enc: enc.stdin.close(); enc.wait(); print('Done:', a.dst)


if __name__ == '__main__':
    main()
