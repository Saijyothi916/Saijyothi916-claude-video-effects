#!/usr/bin/env python3
"""Build the SQL Instagram reel from the raw recording.

usage:
  python build.py prep                 # cut + colour grade video, clean + cut voice
  python build.py audio                # mix voice, music bed and sound effects -> output/*.wav
  python build.py stills 1.5,9.4,...   # render check frames (edited-timeline seconds) to checks/
  python build.py render               # full render -> output/SQL_Reel_final.mp4
  python build.py all                  # prep + audio + render
Needs: ffmpeg, numpy, pillow (with raqm for Telugu shaping), opencv-python.
"""
import json, math, os, subprocess, sys, wave
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from edit import SOURCE, FPS, SEGMENTS, CAPTIONS, SFX, STUDENTS, CUES  # noqa: E402

W, H = 1080, 1920
SW, SH = 720, 1280                      # graded intermediate (source resolution, resampled once at render)
SR = 48000
WORK = os.path.join(HERE, 'work'); OUT = os.path.join(HERE, 'output'); CHECKS = os.path.join(HERE, 'checks')
for d in (WORK, OUT, CHECKS):
    os.makedirs(d, exist_ok=True)
SRC = os.path.join(HERE, SOURCE)
ANCHOR = (540.0, 640.0)                 # punch-ins scale about the face, not the frame centre

# ---------------------------------------------------------------- timeline maths
SEGF = [(round(a * FPS), round(b * FPS), z0, z1) for a, b, z0, z1, _ in SEGMENTS]
OUTSTART = []
_acc = 0
for fa, fb, *_ in SEGF:
    OUTSTART.append(_acc); _acc += fb - fa
TOTAL_FRAMES = _acc
DUR = TOTAL_FRAMES / FPS


def O(src):
    """Source time -> edited-timeline time. Times inside a removed pause snap to the next cut."""
    f = src * FPS
    for (fa, fb, *_), o in zip(SEGF, OUTSTART):
        if f < fa:
            return o / FPS
        if f <= fb:
            return (o + f - fa) / FPS
    return DUR


def C(name):
    return O(CUES[name])


def zoom_at(frame):
    for (fa, fb, z0, z1), o in zip(SEGF, OUTSTART):
        n = fb - fa
        if frame < o + n:
            p = (frame - o) / max(1, n - 1)
            p = p * p * (3 - 2 * p)
            return z0 + (z1 - z0) * p
    return SEGF[-1][3]


# ---------------------------------------------------------------- 1. prep
GRADE = ('hqdn3d=2:1.5:4:3,eq=contrast=1.06:brightness=0.02:saturation=1.04:gamma=1.07,'
         'colorbalance=rm=-0.02:bm=0.015:rh=-0.01')   # sharpening happens once, at 1080p (see enhance)
VOICE_CHAIN = ('pan=mono|c0=c0,highpass=f=80,afftdn=nr=12:nf=-50:tn=1,'
               'equalizer=f=250:t=q:w=1.0:g=-2,equalizer=f=3500:t=q:w=0.9:g=2.5,treble=g=1.5:f=9000,'
               'deesser=i=0.25,acompressor=threshold=-24dB:ratio=3:attack=6:release=150:makeup=4')


def run(cmd):
    print('$', ' '.join(cmd)[:200], flush=True)
    subprocess.run(cmd, check=True)


def prep():
    parts = []; fc = [f'[0:v]{GRADE},split={len(SEGF)}' + ''.join(f'[s{i}]' for i in range(len(SEGF)))]
    for i, (fa, fb, *_) in enumerate(SEGF):
        fc.append(f'[s{i}]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS[v{i}]'); parts.append(f'[v{i}]')
    fc.append(''.join(parts) + f'concat=n={len(parts)}:v=1:a=0[out]')
    run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', ';'.join(fc), '-map', '[out]',
         '-c:v', 'libx264', '-crf', '6', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-r', str(FPS),
         os.path.join(WORK, 'cut.mkv')])
    # voice: clean the full take first (noise profile from the whole file), then cut with tiny fades
    full = os.path.join(WORK, 'voice_full.wav')
    run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-af', VOICE_CHAIN, '-ar', str(SR), '-c:a', 'pcm_f32le', full])
    x = read_wav(full)[:, 0]
    fade = int(0.010 * SR); out = []
    for fa, fb, *_ in SEGF:
        seg = x[int(fa / FPS * SR):int(fb / FPS * SR)].copy()
        seg = np.pad(seg, (0, max(0, int((fb - fa) / FPS * SR) - len(seg))))
        seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
        out.append(seg)
    write_wav(os.path.join(WORK, 'voice_cut.wav'), np.concatenate(out)[:, None])
    print('prep done:', TOTAL_FRAMES, 'frames =', round(DUR, 2), 's')


def read_wav(p):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                       check=True, capture_output=True).stdout
    return np.frombuffer(r, np.float32).reshape(-1, 2).astype(np.float64)


def write_wav(p, x):
    x = np.asarray(x, np.float32)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', str(x.shape[1]), '-ar', str(SR), '-i', '-',
                    '-c:a', 'pcm_f32le', p], input=x.tobytes(), check=True)


# ---------------------------------------------------------------- 2. audio mix
def loudness(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    return json.loads(r[r.rfind('{'):r.rfind('}') + 1])


def audio():
    n = int(DUR * SR)
    voice_p = os.path.join(WORK, 'voice_cut.wav')
    m = loudness(voice_p)
    # two-pass loudness normalisation of the voice to -14 LUFS (leaves room for music + sfx)
    vn = os.path.join(WORK, 'voice_norm.wav')
    run(['ffmpeg', '-v', 'error', '-y', '-i', voice_p, '-af',
         f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
         f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true",
         '-ar', str(SR), '-c:a', 'pcm_f32le', vn])
    voice = read_wav(vn)[:n]
    voice = np.pad(voice, ((0, n - len(voice)), (0, 0)))
    # music bed: very soft, ducked further under speech (envelope follower on the voice)
    music = read_wav(os.path.join(HERE, 'assets', 'audio', 'music_bed.wav'))[:n]
    music = np.pad(music, ((0, n - len(music)), (0, 0)))
    ml = float(loudness(os.path.join(HERE, 'assets', 'audio', 'music_bed.wav'))['input_i'])
    music *= 10 ** ((-30.0 - ml) / 20)               # bed at about -30 LUFS before ducking
    env = np.abs(voice[:, 0]); hop = SR // 100
    frames = env[:len(env) // hop * hop].reshape(-1, hop).max(1)
    speaking = (frames > 10 ** (-38 / 20)).astype(float)
    # smooth: 60 ms attack, 450 ms release
    g = np.zeros_like(speaking); s = 0.0
    for i, v in enumerate(speaking):
        s = s + (v - s) * (0.35 if v > s else 0.025); g[i] = s
    duck = 10 ** (-5.0 * g / 20)                     # up to -5 dB extra while speaking
    duck = np.repeat(duck, hop); duck = np.pad(duck, (0, n - len(duck)), constant_values=duck[-1])
    music *= duck[:, None]
    sfx = np.zeros((n, 2))
    for t, f, gdb in SFX:
        x = read_wav(os.path.join(HERE, 'assets', 'audio', f)) * 10 ** (gdb / 20)
        i = int(O(t) * SR); k = min(len(x), n - i)
        if k > 0:
            sfx[i:i + k] += x[:k]
    mix = voice + music + sfx
    raw = os.path.join(WORK, 'mix_raw.wav'); write_wav(raw, mix)
    final = os.path.join(OUT, 'SQL_Reel_audio.wav')
    run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', 'alimiter=limit=0.84:attack=3:release=60:level=false',
         '-ar', str(SR), '-c:a', 'pcm_s24le', final])
    write_wav(os.path.join(WORK, 'music_ducked.wav'), music)
    print('mix loudness:', {k: loudness(final)[k] for k in ('input_i', 'input_tp', 'input_lra')})


# ---------------------------------------------------------------- 3. graphics toolkit
FONT_FILES = {
    'te': os.path.join(HERE, 'assets', 'fonts', 'NotoSansTelugu-Bold.ttf'),
    'mont': os.path.join(REPO, 'fonts', 'Montserrat.ttf'),
    'anton': os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'),
    'mono': os.path.join(REPO, 'fonts', 'SpaceMono-Bold.ttf'),
}
_fc = {}


def font(name, size, var='ExtraBold'):
    k = (name, size, var)
    if k not in _fc:
        f = ImageFont.truetype(FONT_FILES[name], size, layout_engine=ImageFont.Layout.RAQM)
        if name == 'mont':
            f.set_variation_by_name(var)
        _fc[k] = f
    return _fc[k]


YEL = (255, 210, 63); GRN = (34, 197, 94); RED = (239, 68, 68); INK = (15, 23, 42); WHITE = (255, 255, 255)
SLATE = (71, 85, 105); GLASS = (11, 18, 32)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(p):
    p = clamp(p); return 1 - (1 - p) ** 3


def ease_back(p, s=1.6):
    p = clamp(p); p -= 1; return 1 + (s + 1) * p ** 3 + s * p ** 2


def window(t, t0, t1, din=0.2, dout=0.2):
    """0..1 visibility: fades in from t0, out before t1."""
    if t < t0 or t > t1:
        return 0.0
    return clamp((t - t0) / din if din else 1) * clamp((t1 - t) / dout if dout else 1)


def is_te(word):
    return any('ఀ' <= ch <= '౿' for ch in word)


def word_font(word, size):
    return font('te', size) if is_te(word) else font('mont', size)


_card_cache = {}


def card(w, h, r=26, fill=(255, 255, 255, 245), shadow=110, border=None):
    k = (w, h, r, fill, shadow, border)
    if k in _card_cache:
        return _card_cache[k]
    p = 40
    im = Image.new('RGBA', (w + 2 * p, h + 2 * p), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((p, p + 10, p + w, p + h + 10), r, fill=(0, 0, 0, shadow))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((p, p, p + w, p + h), r, fill=fill, outline=border[0] if border else None,
                        width=border[1] if border else 0)
    _card_cache[k] = (im, p)
    return _card_cache[k]


def put(canvas, im, cx, cy, scale=1.0, alpha=1.0, angle=0.0):
    """Composite RGBA image centred on (cx, cy)."""
    if alpha <= 0.003 or scale <= 0.01:
        return
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if alpha < 0.997:
        a = np.asarray(im.getchannel('A'), np.float32) * alpha
        im = im.copy(); im.putalpha(Image.fromarray(a.astype(np.uint8)))
    x, y = int(round(cx - im.width / 2)), int(round(cy - im.height / 2))
    sx, sy = max(0, -x), max(0, -y)
    ex, ey = min(im.width, W - x), min(im.height, H - y)
    if ex <= sx or ey <= sy:
        return
    canvas.alpha_composite(im.crop((sx, sy, ex, ey)), (x + sx, y + sy))


def text_im(text, f, fill, stroke=0, stroke_fill=(10, 10, 14), shadow=0):
    l, t, r, b = f.getbbox(text, stroke_width=stroke, anchor='ls')
    pad = 30
    im = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    org = (pad - l, pad - t)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((org[0], org[1] + 5), text, font=f, fill=(0, 0, 0, shadow), anchor='ls',
                                stroke_width=stroke + 2, stroke_fill=(0, 0, 0, shadow))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).text(org, text, font=f, fill=fill, anchor='ls', stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def rich_line(tokens, size, stroke=0, shadow=0, gap=None):
    """tokens: [(word, rgb)] -> one image, words in the right script font, shared baseline."""
    gap = gap if gap is not None else int(size * 0.2)
    parts = []
    for w, col in tokens:
        f = word_font(w, size)
        l, t, r, b = f.getbbox(w, stroke_width=stroke, anchor='ls')
        parts.append((w, col, f, l, t, r, b))
    asc = -min(p[4] for p in parts); desc = max(p[6] for p in parts)
    width = sum(p[5] - p[3] for p in parts) + gap * (len(parts) - 1)
    pad = 24
    im = Image.new('RGBA', (width + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    x = pad
    for w, col, f, l, t, r, b in parts:
        d.text((x - l, pad + asc), w, font=f, fill=col, anchor='ls', stroke_width=stroke, stroke_fill=(12, 12, 16))
        x += r - l + gap
    if shadow:
        a = lay.getchannel('A').filter(ImageFilter.GaussianBlur(8))
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * shadow / 255)))
        im = Image.alpha_composite(im, sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -5)))
    return Image.alpha_composite(im, lay)


def stack(images, spacing=0):
    w = max(i.width for i in images); h = sum(i.height for i in images) + spacing * (len(images) - 1)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); y = 0
    for i in images:
        out.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height + spacing
    return out


# ---------------------------------------------------------------- captions
CAP_SIZE = 58
CAP_Y = 1432           # centre of the caption block (inside Instagram's safe zone)
CAP_MAXW = 860
_capc = {}


def parse_caption(text):
    lines = []
    for raw in text.split(' / '):
        toks = []; hl = False
        for w in raw.split():
            start = w.startswith('*'); end = w.endswith('*')
            w2 = w.strip('*')
            if start:
                hl = True
            toks.append((w2, YEL if hl else WHITE))
            if end:
                hl = False
        lines.append(toks)
    return lines


def caption_im(text):
    if text in _capc:
        return _capc[text]
    lines = parse_caption(text)
    ims = []
    for toks in lines:
        im = rich_line(toks, CAP_SIZE, stroke=6, shadow=170)
        if im.width > CAP_MAXW + 48:  # auto-wrap (never more than two lines in practice)
            half = len(toks) // 2
            ims += [rich_line(toks[:half], CAP_SIZE, 6, 170), rich_line(toks[half:], CAP_SIZE, 6, 170)]
        else:
            ims.append(im)
    assert len(ims) <= 2, text
    _capc[text] = stack(ims, spacing=-30)
    return _capc[text]


def draw_captions(cv, t):
    for s, e, text in CAPTIONS:
        a, b = O(s), O(e)
        if a <= t < b:
            p = (t - a) / 0.14
            put(cv, caption_im(text), 520, CAP_Y, scale=0.88 + 0.12 * ease_back(p, 2.0), alpha=clamp((t - a) / 0.07))


# ---------------------------------------------------------------- scene graphics
CX = 510                # graphics column centre (keeps clear of the right-hand Instagram buttons)
X0, X1 = 80, 940


def scene_hook(cv, t):
    t_sql, t_cc, t_tm, t_vs = C('sql_word'), C('complicated'), C('trust_me'), C('very_simple')
    end = O(SEGMENTS[1][1]) + 0.22
    if not (t_sql - 0.01 <= t <= end):
        return
    out = clamp((end - t) / 0.22)
    # SQL title: slides in from the left with a soft overshoot
    p = (t - t_sql) / 0.36
    if p > 0:
        badge = _hook_badge()
        put(cv, badge, CX - 160 * (1 - ease_out(p)), 1112, scale=0.75 + 0.25 * ease_back(p), alpha=clamp(p * 3) * out)
    # "Complicated Coding?" with a wobbling question mark, struck through on "But trust me"
    if t_cc <= t < t_vs + 0.12:
        p2 = (t - t_cc) / 0.3
        a2 = clamp(p2 * 2.5) * clamp((t_vs + 0.12 - t) / 0.12) * out
        im, q, qx = _cc_card()
        strike = clamp((t - t_tm - 0.12) / 0.28)
        im = im.copy()
        if strike > 0:
            d = ImageDraw.Draw(im); y = im.height // 2
            d.line((70, y, 70 + (im.width - 140) * ease_out(strike), y), fill=RED + (255,), width=8)
        cy = 1250 + 30 * (1 - ease_out(p2))
        put(cv, im, CX, cy, alpha=a2)
        wob = 14 * math.sin((t - t_cc) * 9) * math.exp(-(t - t_cc) * 1.2) if strike == 0 else 0
        put(cv, q, CX + qx, cy - 4, alpha=a2 * (1 - 0.5 * strike), angle=wob)
        for k, (dx, ph) in enumerate(((-370, 0.0), (390, 0.5))):     # two faint question marks drifting up
            tt = (t - t_cc - ph) % 1.6
            if t - t_cc > ph and strike == 0:
                put(cv, _qmark(44), CX + dx, 1250 - 70 * tt / 1.6, alpha=a2 * 0.55 * math.sin(math.pi * tt / 1.6))
    # VERY SIMPLE!
    if t >= t_vs:
        p3 = (t - t_vs) / 0.3
        put(cv, _very_simple(), CX, 1250, scale=0.45 + 0.55 * ease_back(p3, 2.2), alpha=clamp(p3 * 4) * out)
        if p3 < 1.6:    # one quick burst of rays
            d = ImageDraw.Draw(cv); r0 = 250 + 120 * ease_out(p3 / 1.6); a = int(220 * (1 - clamp(p3 / 1.6)))
            for ang in (-160, -130, -50, -20, 20, 160):
                ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
                sx, sy = CX + ca * r0 * 1.25, 1250 + sa * r0 * 0.45
                d.line((sx, sy, sx + ca * 34, sy + sa * 20), fill=YEL + (a,), width=6)


_memo = {}


def memo(fn):
    def w(*a):
        k = (fn.__name__,) + a
        if k not in _memo:
            _memo[k] = fn(*a)
        return _memo[k]
    return w


@memo
def _hook_badge():
    txt = text_im('SQL', font('anton', 120), INK)
    im, p = card(txt.width + 40, 150, 34, fill=YEL + (255,), shadow=120)
    im = im.copy(); im.alpha_composite(txt, ((im.width - txt.width) // 2, (im.height - txt.height) // 2 + 4))
    return im


@memo
def _cc_card():
    txt = text_im('Complicated Coding', font('mont', 50), WHITE)
    q = text_im('?', font('mont', 64), YEL)
    w = txt.width + q.width - 20
    im, p = card(w, 104, 52, fill=GLASS + (225,), shadow=90)
    im = im.copy(); im.alpha_composite(txt, ((im.width - w) // 2 - 10, (im.height - txt.height) // 2))
    qx = (im.width - w) // 2 - 10 + txt.width - 30 + q.width / 2 - im.width / 2
    return im, q, qx


@memo
def _qmark(size):
    return text_im('?', font('anton', size), WHITE, shadow=120)


@memo
def _very_simple():
    return text_im('VERY SIMPLE!', font('anton', 118), YEL, stroke=7, shadow=180)


def person_icon(d, x, y, s, col):
    d.ellipse((x - 0.28 * s, y - 0.62 * s, x + 0.28 * s, y - 0.06 * s), fill=col)
    d.rounded_rectangle((x - 0.46 * s, y + 0.02 * s, x + 0.46 * s, y + 0.62 * s), int(0.3 * s), fill=col)


def scene_students(cv, t):
    t0, t1 = C('students100') - 0.05, C('names') + 0.1
    vis = window(t, t0, t1, 0.18, 0.18)
    if vis <= 0:
        return
    im, p = card(860, 300, 28, fill=GLASS + (228,), shadow=90)
    im = im.copy(); d = ImageDraw.Draw(im)
    head = rich_line([('100', YEL), ('STUDENTS', WHITE)], 50)
    im.alpha_composite(head, ((im.width - head.width) // 2, p - 6))
    # a little classroom: 5 rows x 20 students, filling in like a wave
    for r in range(5):
        for c in range(20):
            k = (t - t0 - 0.05 - c * 0.025 - r * 0.04) / 0.18
            if k <= 0:
                continue
            s = 30 * ease_back(k)
            col = (148, 197, 253, 255) if (r * 20 + c) % 7 else (YEL + (255,))
            person_icon(d, p + 52 + c * 39.7, p + 120 + r * 37, s, col)
    put(cv, im, CX, 1190, alpha=vis, scale=0.96 + 0.04 * ease_out((t - t0) / 0.3))


TAB_Y = 1020
COLS = [(X0, 470, 'Student Name', 'names'), (470, 680, 'Marks', 'marks'), (680, X1, 'Attendance', 'attendance')]
HEAD_Y, HEAD_H, ROW_H = 1046, 48, 50


def table_rows_y(i):
    return HEAD_Y + HEAD_H + i * ROW_H


def check_icon(d, cx, cy, r, col=GRN):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col + (255,))
    d.line((cx - r * 0.45, cy + r * 0.02, cx - r * 0.1, cy + r * 0.38, cx + r * 0.5, cy - r * 0.35), fill=WHITE + (255,),
           width=max(3, int(r * 0.28)), joint='curve')


def magnifier(d, cx, cy, s, col=INK):
    d.ellipse((cx - s, cy - s, cx + s, cy + s), outline=col + (255,), width=6)
    d.line((cx + s * 0.7, cy + s * 0.7, cx + s * 1.6, cy + s * 1.6), fill=col + (255,), width=9)


def db_icon(d, cx, cy, w, h, col=(96, 165, 250), line=WHITE):
    e = h * 0.22
    d.rectangle((cx - w / 2, cy - h / 2 + e / 2, cx + w / 2, cy + h / 2 - e / 2), fill=col + (255,))
    d.ellipse((cx - w / 2, cy + h / 2 - e, cx + w / 2, cy + h / 2), fill=col + (255,))
    for k in (0.33, 0.66):
        y = cy - h / 2 + e / 2 + (h - e) * k
        d.arc((cx - w / 2, y - e / 2, cx + w / 2, y + e / 2), 0, 180, fill=line + (200,), width=3)
    d.ellipse((cx - w / 2, cy - h / 2, cx + w / 2, cy - h / 2 + e), fill=tuple(min(255, c + 45) for c in col) + (255,))


def scene_table(cv, t):
    t0, t_out = C('names'), C('table_out')
    vis = window(t, t0, t_out + 0.25, 0.25, 0.25)
    if vis <= 0:
        return
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    body_h = HEAD_H + len(STUDENTS) * ROW_H
    cim, p = card(X1 - X0, body_h, 20, fill=(255, 255, 255, 246), shadow=110)
    lay.alpha_composite(cim, (X0 - p, HEAD_Y - p))
    d.rounded_rectangle((X0, HEAD_Y, X1, HEAD_Y + HEAD_H), 20, fill=(241, 245, 249, 255))
    d.rectangle((X0, HEAD_Y + 20, X1, HEAD_Y + HEAD_H), fill=(241, 245, 249, 255))
    # tab: database icon + table name, then the DATABASE chip
    tab = rich_line([('Students', WHITE)], 28)
    tim, tp = card(tab.width + 56, 44, 14, fill=GLASS + (235,), shadow=60)
    tim = tim.copy(); ImageDraw.Draw(tim); db_icon(ImageDraw.Draw(tim), tp + 22, tp + 22, 20, 24)
    tim.alpha_composite(tab, (tp + 34 - 22, tp + (44 - tab.height) // 2))
    lay.alpha_composite(tim, (X0 + 4 - tp, TAB_Y - 30 - tp))
    pdb = (t - C('database') - 0.15) / 0.3
    if pdb > 0:
        chip = rich_line([('DATABASE', INK)], 24)
        chim, cp = card(chip.width + 4, 40, 12, fill=YEL + (255,), shadow=50)
        chim = chim.copy(); chim.alpha_composite(chip, ((chim.width - chip.width) // 2, (chim.height - chip.height) // 2))
        put(lay, chim, X0 + tim.width - 2 * tp + 24 + chim.width / 2 - cp, TAB_Y - 8, scale=0.6 + 0.4 * ease_back(pdb),
            alpha=clamp(pdb * 3))
    t90, tg, tm = C('ninety'), C('green'), C('manual')
    # header cells, revealed as each word is spoken
    for (a, b, label, cue) in COLS:
        ph = (t - C(cue)) / 0.25
        if ph <= 0:
            continue
        if label == 'Marks' and t >= t90:
            k = ease_out((t - t90) / 0.25)
            d.rectangle((a + 4, HEAD_Y + 5, b - 4, HEAD_Y + HEAD_H - 5), fill=YEL + (int(255 * k),))
        im = rich_line([(label, SLATE if not (label == 'Marks' and t >= t90) else INK)], 27)
        put(lay, im, (a + b) / 2, HEAD_Y + HEAD_H / 2 + 8 * (1 - ease_out(ph)), alpha=clamp(ph * 2))
    # rows
    match = [i for i, s in enumerate(STUDENTS) if s[1] > 90]
    green_out = clamp((t - tm) / 0.25)
    for i, (name, marks, att) in enumerate(STUDENTS):
        pr = (t - C('database') - 0.1 - i * 0.12) / 0.3
        if pr <= 0:
            continue
        y = table_rows_y(i)
        if i:
            d.line((X0 + 18, y, X1 - 18, y), fill=(226, 232, 240, 255), width=2)
        hi = 0.0
        if i in match:
            hi = clamp((t - tg - match.index(i) * 0.22) / 0.2) * (1 - green_out)
            if hi > 0:
                d.rectangle((X0 + 3, y + 3, X1 - 3, y + ROW_H - 3), fill=(220, 252, 231, int(255 * hi)))
                d.rectangle((X0 + 3, y + 3, X0 + 10, y + ROW_H - 3), fill=GRN + (int(255 * hi),))
                check_icon(d, X1 - 30, y + ROW_H / 2, 15 * ease_back(hi))
        # manual search: magnifier walks the rows one by one
        if t >= tm:
            k = (t - tm - 0.15) / 0.36
            if int(k) == i and 0 <= k < len(STUDENTS):
                d.rectangle((X0 + 3, y + 3, X1 - 3, y + ROW_H - 3), fill=(224, 242, 254, 255))
        dim = 1.0
        if i not in match and t >= tg:
            dim = 1 - 0.55 * clamp((t - tg) / 0.3) * (1 - green_out)
        col = tuple(int(c * dim + 255 * (1 - dim)) for c in INK)
        dx = 40 * (1 - ease_out(pr)); al = clamp(pr * 2)
        for (a, b, _, _), txt in zip(COLS, (name, str(marks), att)):
            f = 'mont'
            im = text_im(txt, font(f, 30, 'Bold' if txt == name else 'ExtraBold'), col + (255,))
            if txt == str(marks) and i in match and t >= tg and hi > 0:
                im = text_im(txt, font(f, 30, 'ExtraBold'), (21, 128, 61, 255))
            cx = a + 34 + im.width / 2 - 30 if txt == name else (a + b) / 2
            put(lay, im, cx + dx, y + ROW_H / 2 + 2, alpha=al)
    # 90+ badge
    if t >= t90:
        pb = (t - t90) / 0.3
        put(lay, _badge90(), 602, TAB_Y - 8, scale=0.4 + 0.6 * ease_back(pb, 2.2), alpha=clamp(pb * 4))
    # magnifier + caption chip during manual search
    if t >= tm:
        k = clamp((t - tm - 0.15) / 0.36, 0, len(STUDENTS) - 0.001)
        i = int(k); fr = k - i
        y = table_rows_y(i) + ROW_H / 2 + (ease_out(fr / 0.35) - 1) * ROW_H * (1 if i else 0)
        ma = clamp((t - tm) / 0.2)
        mg = Image.new('RGBA', (120, 120), (0, 0, 0, 0)); md = ImageDraw.Draw(mg)
        md.ellipse((14, 14, 70, 70), fill=(255, 255, 255, 120)); magnifier(md, 42, 42, 28)
        put(lay, mg, X1 - 70, y + 8, alpha=ma)
        lab = rich_line([('one', WHITE), ('by', WHITE), ('one...', WHITE)], 26, shadow=200)
        put(lay, lab, X1 - lab.width / 2 + 10, TAB_Y - 8, alpha=ma)
    put(cv, lay, W / 2, H / 2, alpha=vis)


@memo
def _badge90():
    txt = text_im('90+', font('anton', 58), INK)
    im, p = card(txt.width + 10, 64, 18, fill=YEL + (255,), shadow=110)
    im = im.copy(); im.alpha_composite(txt, ((im.width - txt.width) // 2, (im.height - txt.height) // 2 + 2))
    return im


CODE = [[('SELECT', (96, 165, 250)), (' * ', WHITE), ('FROM', (96, 165, 250)), (' Students', (226, 232, 240))],
        [('WHERE', (192, 132, 252)), (' Marks', (253, 230, 138)), (' > ', WHITE), ('90', (251, 146, 60)), (';', WHITE)]]


def code_card(t, t_in):
    w, h = X1 - X0, 236
    im, p = card(w, h, 22, fill=(11, 18, 32, 242), shadow=120)
    im = im.copy(); d = ImageDraw.Draw(im)
    for k, col in enumerate(((239, 68, 68), (250, 204, 21), (34, 197, 94))):
        d.ellipse((p + 26 + k * 30, p + 18, p + 42 + k * 30, p + 34), fill=col + (255,))
    fl = font('mont', 22, 'SemiBold')
    d.text((p + 130, p + 34), 'query.sql', font=fl, fill=(148, 163, 184, 255), anchor='ls')
    d.line((p, p + 50, p + w, p + 50), fill=(30, 41, 59, 255), width=2)
    fm = font('mono', 46); cw = fm.getlength('M')
    typed = int(max(0, (t - t_in - 0.3) / 0.024))
    total = sum(len(s) for line in CODE for s, _ in line)
    x0, ys = p + 40, (p + 116, p + 190)
    hl = clamp((t - t_in - 0.3 - total * 0.024 - 0.15) / 0.28)
    if hl > 0:  # highlight WHERE Marks > 90
        x_end = x0 + cw * len('WHERE Marks > 90')
        d.rounded_rectangle((x0 - 14, ys[1] - 46, x0 - 14 + (x_end - x0 + 28) * ease_out(hl), ys[1] + 16), 12,
                            fill=YEL + (60,), outline=YEL + (255,), width=3)
    n = 0
    for li, line in enumerate(CODE):
        x = x0
        for s, col in line:
            for ch in s:
                if n < typed:
                    d.text((x, ys[li]), ch, font=fm, fill=col + (255,), anchor='ls')
                x += cw; n += 1
    if typed < total or int(t * 2.5) % 2 == 0:  # caret
        li = 0 if typed < len(''.join(s for s, _ in CODE[0])) else 1
        before = typed if li == 0 else typed - len(''.join(s for s, _ in CODE[0]))
        cx = x0 + cw * min(before, len(''.join(s for s, _ in CODE[li])))
        d.rectangle((cx + 2, ys[li] - 40, cx + 6, ys[li] + 8), fill=(226, 232, 240, 255))
    return im


def scene_query(cv, t):
    t_in, t_res, t_out = C('query_in'), C('results'), C('results_out')
    vis = window(t, t_in, t_out + 0.25, 0.3, 0.25)
    if vis <= 0:
        return
    im = code_card(t, t_in)
    pin = ease_out((t - t_in) / 0.35)
    pr = ease_out((t - t_res) / 0.4)
    scale = 1 - 0.4 * pr
    cy = 1206 + 50 * (1 - pin) - (1206 - 1052) * pr
    if 0 <= t - t_res < 0.45:   # "run" flash
        f = math.sin(math.pi * (t - t_res) / 0.45)
        im = im.copy(); _, p = card(X1 - X0, 236, 22, fill=(11, 18, 32, 242), shadow=120)
        ImageDraw.Draw(im).rounded_rectangle((p, p, im.width - p, im.height - p), 22, outline=GRN + (int(255 * f),), width=5)
    put(cv, im, CX, cy, scale=scale, alpha=vis)
    if t >= t_res:
        put(cv, results_card(t, t_res), CX, 1226, alpha=vis * clamp((t - t_res - 0.15) / 0.25))
        if _chip[0]:
            cim, sc, al = _chip[0]
            put(cv, cim, 862, 1084, scale=sc, alpha=al * vis)


def results_card(t, t0):
    rows = [s for s in STUDENTS if s[1] > 90]
    w, hh, rh = X1 - X0, 44, 46
    h = hh + rh * len(rows)
    im, p = card(w, h, 18, fill=(255, 255, 255, 248), shadow=110)
    im = im.copy(); d = ImageDraw.Draw(im)
    d.rounded_rectangle((p, p, p + w, p + hh), 18, fill=(220, 252, 231, 255)); d.rectangle((p, p + 18, p + w, p + hh), fill=(220, 252, 231, 255))
    cols = [(c[0] - X0 + p, c[1] - X0 + p, c[2]) for c in COLS]
    for a, b, lab in cols:
        tim = text_im(lab, font('mont', 24, 'ExtraBold'), (21, 128, 61, 255))
        im.alpha_composite(tim, (int((a + b) / 2 - tim.width / 2), int(p + hh / 2 - tim.height / 2 + 4)))
    for i, (name, marks, att) in enumerate(rows):
        pr = (t - t0 - 0.3 - i * 0.16) / 0.3
        if pr <= 0:
            continue
        y = p + hh + i * rh
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        if i:
            ld.line((p + 18, y, p + w - 18, y), fill=(226, 232, 240, 255), width=2)
        for (a, b, _), txt in zip(cols, (name, str(marks), att)):
            tim = text_im(txt, font('mont', 29, 'Bold' if txt == name else 'ExtraBold'),
                          ((21, 128, 61) if txt == str(marks) else INK) + (255,))
            cx = a + 34 + tim.width / 2 - 30 if txt == name else (a + b) / 2
            lay.alpha_composite(tim, (int(cx - tim.width / 2), int(y + rh / 2 - tim.height / 2 + 4)))
        a = np.asarray(lay.getchannel('A'), np.float32) * clamp(pr * 2)
        lay.putalpha(Image.fromarray(a.astype(np.uint8)))
        im.alpha_composite(lay.transform(lay.size, Image.AFFINE, (1, 0, 0, 0, 1, 16 * (1 - ease_out(pr)))))
    pb = (t - t0 - 0.9) / 0.3
    if pb > 0:
        chip = rich_line([('3', WHITE), ('rows', WHITE)], 22)
        cim, cp = card(chip.width + 40, 34, 17, fill=GRN + (255,), shadow=0)
        cim = cim.copy(); check_icon(ImageDraw.Draw(cim), cp + 18, cp + 17, 10, (21, 128, 61))
        cim.alpha_composite(chip, (cp + 26, (cim.height - chip.height) // 2))
        _chip[0] = (cim, 0.6 + 0.4 * ease_back(pb), clamp(pb * 3))
    else:
        _chip[0] = None
    return im


_chip = [None]


def scene_diagram(cv, t):
    t0, t_data, t_ret, t_out = C('db_diagram'), C('data_icon'), C('retrieve'), C('diagram_out')
    vis = window(t, t0, t_out, 0.25, 0.2)
    if vis <= 0:
        return
    im, p = card(X1 - X0, 250, 28, fill=GLASS + (228,), shadow=90)
    put(cv, im, CX, 1205, alpha=vis * ease_out((t - t0) / 0.3))
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    lx, rx, y = 225, 795, 1185
    pa = (t - t0) / 0.35
    if pa > 0:
        s = ease_back(pa)
        db_icon(d, lx, y, 120 * s, 130 * s)
        put(lay, rich_line([('DATABASE', WHITE)], 28), lx, y + 102, alpha=clamp(pa * 2))
    pd = (t - t_data) / 0.35
    if pd > 0:
        s = ease_back(pd)
        bw, bh = 150 * s, 120 * s
        d.rounded_rectangle((rx - bw / 2, y - bh / 2, rx + bw / 2, y + bh / 2), int(14 * s), fill=(255, 255, 255, 250))
        for k in range(3):
            yy = y - bh / 2 + bh * (0.2 + k * 0.27)
            d.rounded_rectangle((rx - bw * 0.38, yy, rx + bw * 0.38, yy + bh * 0.17), int(5 * s), fill=GRN + (255,) if k else (21, 128, 61, 255))
        put(lay, rich_line([('DATA', WHITE)], 28), rx, y + 102, alpha=clamp(pd * 2))
    pr = (t - t_ret) / 0.55
    if pr > 0:
        a0, a1 = lx + 85, rx - 100
        xe = a0 + (a1 - a0) * ease_out(pr)
        d.line((a0, y, xe, y), fill=YEL + (255,), width=8)
        if pr >= 1:
            d.polygon([(a1 + 18, y), (a1 - 8, y - 16), (a1 - 8, y + 16)], fill=YEL + (255,))
        pill = rich_line([('SQL', INK)], 26)
        pim, pp = card(pill.width + 6, 40, 20, fill=YEL + (255,), shadow=60)
        pim = pim.copy(); pim.alpha_composite(pill, ((pim.width - pill.width) // 2, (pim.height - pill.height) // 2))
        put(lay, pim, xe - 10 if pr < 1 else (a0 + a1) / 2, y - 44, alpha=clamp(pr * 3))
        put(lay, rich_line([('retrieve', (203, 213, 225))], 24), (a0 + a1) / 2, y + 40, alpha=clamp(pr * 2))
    put(cv, lay, W / 2, H / 2, alpha=vis)


def scene_acronym(cv, t):
    t0, ts, t_out = C('sql_acronym') - 0.05, C('structured'), C('acronym_out')
    vis = window(t, t0, t_out, 0.15, 0.2)
    if vis <= 0:
        return
    p = (t - t0) / 0.32
    put(cv, _sql_big(), CX, 1110, scale=0.5 + 0.5 * ease_back(p, 2.0), alpha=vis * clamp(p * 3))
    if t >= ts:
        words = [('Structured', 0.0), ('Query', 0.32), ('Language', 0.62)]
        ims = [(_acr_word(w_), dt) for w_, dt in words]
        total = sum(i.width for i, _ in ims) - 48 * 3 + 18 * 2
        x = CX - total / 2
        bg, bp = card(int(total + 60), 92, 46, fill=GLASS + (225,), shadow=80)
        put(cv, bg, CX, 1252, alpha=vis * clamp((t - ts) / 0.2))
        for im, dt in ims:
            pw = (t - ts - dt) / 0.25
            put(cv, im, x + im.width / 2, 1252 + 14 * (1 - ease_out(pw)), alpha=vis * clamp(pw * 2))
            x += im.width - 48 + 18


@memo
def _sql_big():
    return text_im('SQL', font('anton', 132), YEL, stroke=7, shadow=180)


@memo
def _acr_word(w_):
    return rich_line([(w_[0], YEL)], 50, gap=0) if False else _initial_word(w_)


def _initial_word(w_):
    f = font('mont', 50)
    l, t, r, b = f.getbbox(w_, anchor='ls'); pad = 24
    im = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((pad - l, pad - t), w_[0], font=f, fill=YEL, anchor='ls')
    d.text((pad - l + f.getlength(w_[0]), pad - t), w_[1:], font=f, fill=WHITE, anchor='ls')
    return im


def scene_series(cv, t):
    t0, tz, ta, tst, t_out = C('series'), C('zero'), C('advanced'), C('step_by_step'), C('series_out')
    vis = window(t, t0, t_out, 0.25, 0.22)
    if vis <= 0:
        return
    im, p = card(X1 - X0, 300, 30, fill=GLASS + (230,), shadow=100)
    put(cv, im, CX, 1190, alpha=vis, scale=0.97 + 0.03 * ease_out((t - t0) / 0.3))
    l1 = _title_line(0); l2 = _title_line(1)
    for k, (li, dt, y) in enumerate(((l1, 0.0, 1088), (l2, 0.22, 1170))):
        pl = (t - t0 - dt) / 0.35
        put(cv, li, CX, y + 24 * (1 - ease_out(pl)), alpha=vis * clamp(pl * 2))
    # progress bar ZERO -> ADVANCED
    pb = clamp((t - tz) / max(0.5, (ta + 0.9) - tz))
    bx0, bx1, by = 200, 820, 1230
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle((bx0, by - 7, bx1, by + 7), 7, fill=(51, 65, 85, 255))
    if pb > 0:
        xe = bx0 + (bx1 - bx0) * ease_out(pb)
        d.rounded_rectangle((bx0, by - 7, max(bx0 + 14, xe), by + 7), 7, fill=YEL + (255,))
        d.ellipse((xe - 13, by - 13, xe + 13, by + 13), fill=WHITE + (255,))
    zl = rich_line([('ZERO', (203, 213, 225))], 22); al_ = rich_line([('ADVANCED', YEL if pb >= 1 else (203, 213, 225))], 22)
    put(lay, zl, bx0 + zl.width / 2 - 24, by + 27)
    put(lay, al_, bx1 - al_.width / 2 + 24, by + 27)
    ps = (t - tst) / 0.35
    if ps > 0:
        put(lay, rich_line([('Learn', WHITE), ('SQL', YEL), ('Step', WHITE), ('by', WHITE), ('Step', WHITE)], 38),
            CX, 1306 + 16 * (1 - ease_out(ps)), alpha=clamp(ps * 2))
    put(cv, lay, W / 2, H / 2, alpha=vis * clamp((t - t0 - 0.3) / 0.3))


@memo
def _title_line(k):
    toks = [[('SQL', YEL), ('FROM', WHITE), ('ZERO', WHITE)], [('TO', WHITE), ('ADVANCED', YEL)]][k]
    parts = [(w_, c) for w_, c in toks]
    f = font('anton', 78); gap = 20
    widths = [f.getlength(w_) for w_, _ in parts]
    im = Image.new('RGBA', (int(sum(widths) + gap * (len(parts) - 1) + 40), 120), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = 20
    for (w_, c), wd in zip(parts, widths):
        d.text((x, 98), w_, font=f, fill=c, anchor='ls'); x += wd + gap
    return im


def scene_end(cv, t):
    t0 = C('together')
    if t < t0:
        return
    p = (t - t0) / 0.4
    im, pad = card(X1 - X0, 250, 30, fill=GLASS + (230,), shadow=100)
    put(cv, im, CX, 1185, alpha=clamp(p * 2.5))
    breathe = 1 + 0.012 * math.sin((t - t0) * 2.4)
    put(cv, _end_title(), CX, 1185, scale=(0.6 + 0.4 * ease_back(p, 1.8)) * breathe, alpha=clamp(p * 3))


@memo
def _end_title():
    f = font('anton', 96)
    l1 = [("LET'S", WHITE), ('LEARN', WHITE)]; l2 = [('SQL', YEL), ('TOGETHER!', WHITE)]
    ims = []
    for line in (l1, l2):
        widths = [f.getlength(w_) for w_, _ in line]; gap = 24
        im = Image.new('RGBA', (int(sum(widths) + gap + 40), 116), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 20
        for (w_, c), wd in zip(line, widths):
            d.text((x, 104), w_, font=f, fill=c, anchor='ls'); x += wd + gap
        ims.append(im)
    return stack(ims, spacing=-8)


SCENES = [scene_hook, scene_students, scene_table, scene_query, scene_diagram, scene_acronym, scene_series, scene_end]


def overlay(t):
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for s in SCENES:
        s(cv, t)
    draw_captions(cv, t)
    return cv


# ---------------------------------------------------------------- consistent look + HD enhance
# The phone's auto-exposure changed during the take (first ~7 s brighter, flatter, paler skin).
# Every frame gets its own per-channel tone curve that maps its (time-smoothed) percentiles onto
# one target look, so contrast, saturation and skin tone stay the same for the whole reel.
PCTS = [1, 5, 15, 30, 50, 70, 85, 95, 99]
MATCH_FROM = 9.0        # source seconds after which exposure has settled: the reference look
MATCH_LIFT = 1.10       # gentle exposure lift on the reference (gamma) so the reel is not too dark
_luts = None


def src_time_of(i):
    for (fa, fb, *_), o in zip(SEGF, OUTSTART):
        if i < o + (fb - fa):
            return (fa + i - o) / FPS
    return SEGF[-1][1] / FPS


def seg_of(i):
    for k, ((fa, fb, *_), o) in enumerate(zip(SEGF, OUTSTART)):
        if i < o + (fb - fa):
            return k
    return len(SEGF) - 1


def build_luts():
    """One tone curve per frame and channel, anchored on the raw footage:
    background shadows + background midtones (static wall/wood/shelf: exposure & white balance)
    and the face's skin tone (the camera's highlight curve changed during the take).
    Each anchor is mapped onto its value in the settled reference look."""
    global _luts
    cache = os.path.join(WORK, 'match_luts.npy')
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(os.path.join(WORK, 'cut.mkv')):
        _luts = np.load(cache); return
    mask = np.zeros((SH, SW), bool)
    mask[:130, :] = True; mask[:820, :130] = True; mask[:900, 600:] = True
    det = cv2.FaceDetectorYN.create(os.path.join(REPO, 'models', 'yunet.onnx'), '', (SW, SH), 0.6)
    n = TOTAL_FRAMES
    anchors = np.full((n, 3, 4), np.nan)          # per channel: bg p10, bg p40, bg p75, skin mean
    for i, f in frames(raw=True):
        bg = f[mask][::3]
        anchors[i, :, :3] = np.percentile(bg, [10, 40, 75], axis=0).T
        _, fa = det.detect(cv2.cvtColor(f, cv2.COLOR_RGB2BGR))
        if fa is not None:
            fx, fy, fw, fh = fa[0][:4].astype(int); cx, cy = fx + fw // 2, fy + fh // 2
            anchors[i, :, 3] = f[cy - fh // 6:cy + fh // 6, cx - fw // 4:cx + fw // 4].reshape(-1, 3).mean(0)
    st = np.array([src_time_of(i) for i in range(n)]); seg = np.array([seg_of(i) for i in range(n)])
    sm = np.empty_like(anchors)
    for i in range(n):
        near = (np.abs(st - st[i]) <= 0.1) & (seg == seg[i])
        sm[i] = np.nanmean(anchors[near], 0) if not np.isnan(anchors[near][:, 0, 3]).all() else np.nanmean(anchors[near], 0)
        if np.isnan(sm[i, 0, 3]):                  # no face found nearby: fall back to the clip's mean skin
            sm[i, :, 3] = np.nanmean(anchors[seg == seg[i]][:, :, 3], 0)
    ref = st >= MATCH_FROM
    target = np.nanmedian(anchors[ref], 0)        # (3, 4)
    target = 255 * (target / 255) ** (1 / MATCH_LIFT)
    x = np.arange(256, dtype=np.float64); luts = np.zeros((n, 256, 3), np.uint8)
    for i in range(n):
        for c in range(3):
            xp = np.concatenate([[0], sm[i, c], [255]]); fp = np.concatenate([[0], target[c], [255]])
            order = np.argsort(xp); xp, fp = xp[order], fp[order]
            xp = np.maximum.accumulate(xp + np.arange(len(xp)) * 1e-3); fp = np.maximum.accumulate(fp)
            luts[i, :, c] = np.clip(np.interp(x, xp, fp) + 0.5, 0, 255).astype(np.uint8)
    np.save(cache, luts); _luts = luts


def match(frame, i):
    if _luts is None:
        build_luts()
    return cv2.LUT(frame, _luts[min(i, len(_luts) - 1)].reshape(256, 1, 3))


def enhance(img):
    """HD detail pass at output resolution: luma-only unsharp mask with a noise threshold (no skin smoothing)."""
    ycc = cv2.cvtColor(img, cv2.COLOR_RGB2YCrCb)
    y = ycc[..., 0].astype(np.float32)
    detail = y - cv2.GaussianBlur(y, (0, 0), 1.1)
    detail = np.sign(detail) * np.maximum(np.abs(detail) - 1.2, 0)            # ignore fine noise
    fine = y - cv2.GaussianBlur(y, (0, 0), 3.0)                               # a touch of clarity
    ycc[..., 0] = np.clip(y + 0.75 * detail + 0.18 * fine, 0, 255).astype(np.uint8)
    return cv2.cvtColor(ycc, cv2.COLOR_YCrCb2RGB)


def warp(frame, i):
    frame = match(frame, i)
    z = zoom_at(i) * (W / SW)
    ax, ay = ANCHOR
    zr = z / (W / SW)
    M = np.float32([[z, 0, ax * (1 - zr)], [0, z, ay * (1 - zr)]])
    return enhance(cv2.warpAffine(frame, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT))


def composite(frame, cv):
    bb = cv.getbbox()
    if not bb:
        return frame
    x0, y0, x1, y1 = bb
    o = np.asarray(cv.crop(bb), np.float32)
    a = o[..., 3:4] / 255.0
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = (o[..., :3] * a + reg * (1 - a) + 0.5).astype(np.uint8)
    return frame


def frames(raw=False):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', os.path.join(WORK, 'cut.mkv'), '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    n = SW * SH * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield i, np.frombuffer(b, np.uint8).reshape(SH, SW, 3)
        i += 1


def stills(times):
    want = {int(round(float(x) * FPS)): float(x) for x in times}
    for i, f in frames():
        if i in want:
            img = composite(warp(f, i), overlay(i / FPS))
            out = os.path.join(CHECKS, f'check_{want[i]:06.2f}.png')
            Image.fromarray(img).save(out); print(out)
        if i > max(want):
            break


def render():
    out = os.path.join(OUT, 'SQL_Reel_final.mp4')
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-i', os.path.join(OUT, 'SQL_Reel_audio.wav'),
                            '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-maxrate', '16M', '-bufsize', '32M', '-tune', 'film', '-x264-params', 'aq-mode=3',
                            '-profile:v', 'high', '-level', '4.2', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '320k',
                            '-ar', str(SR), '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    for i, f in frames():
        enc.stdin.write(composite(warp(f, i), overlay(i / FPS)).tobytes())
        if i % 150 == 0:
            print(f'  frame {i}/{TOTAL_FRAMES}', flush=True)
    enc.stdin.close(); enc.wait()
    write_srt()
    print('wrote', out)


def write_srt():
    def ts(x):
        ms = int(round(x * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
    with open(os.path.join(OUT, 'SQL_Reel_captions.srt'), 'w', encoding='utf-8') as f:
        for k, (s, e, text) in enumerate(CAPTIONS, 1):
            f.write(f"{k}\n{ts(O(s))} --> {ts(O(e))}\n{text.replace('*', '').replace(' / ', chr(10))}\n\n")


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd in ('prep', 'all'):
        prep()
    if cmd in ('audio', 'all'):
        audio()
    if cmd == 'stills':
        stills(sys.argv[2].split(','))
    if cmd in ('render', 'all'):
        render()
    if cmd == 'srt':
        write_srt()
