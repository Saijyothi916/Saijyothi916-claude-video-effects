#!/usr/bin/env python3
"""Build the 'What is a Database?' Instagram reel for jyo.analyst0.1.

FFmpeg does all cutting, grading, audio processing, synthesis of music/SFX, animation, compositing,
captions (libass, complex Telugu shaping) and encoding. Python only orchestrates FFmpeg, draws the static
PNG artwork (gfx.py) and computes the person matte (MediaPipe selfie-segmenter model from the repo's models/,
run through OpenCV DNN) that the
behind-the-head keywords need.

usage: python build.py [check|cut|matte|ass|audio|render|verify|stills t1,t2,..|all]
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from edit import SOURCE, FPS, SCRIPT, SPOKEN_LINES, SEGMENTS, CAPTIONS, BEHIND, CARDS, SFX  # noqa: E402

W, H, SR = 1080, 1920, 48000
WORK = os.path.join(HERE, 'work'); OUT = os.path.join(HERE, 'output'); CHECKS = os.path.join(HERE, 'checks')
GFX = os.path.join(WORK, 'gfx'); AUD = os.path.join(WORK, 'audio')
for d in (WORK, OUT, CHECKS, AUD):
    os.makedirs(d, exist_ok=True)
SRC = os.path.join(HERE, SOURCE)
FINAL = os.path.join(OUT, 'jyo_analyst0.1_Database_Reel.mp4')

# ---------------------------------------------------------------- timeline
SEGF = [(round(a * FPS), round(b * FPS)) for a, b in SEGMENTS]
OUTSTART = []
_acc = 0
for fa, fb in SEGF:
    OUTSTART.append(_acc); _acc += fb - fa
MAIN_FRAMES = _acc
DUR = MAIN_FRAMES / FPS          # footage part
XF = 0.5                          # crossfade into the end card
END = 4.2                         # end card: logo in, hold >= 2 s, fade out
TOTAL = DUR - XF + END


def O(src):
    """source seconds -> edited seconds (times inside a removed pause snap to the next cut)"""
    f = src * FPS
    for (fa, fb), o in zip(SEGF, OUTSTART):
        if f < fa:
            return o / FPS
        if f <= fb:
            return (o + f - fa) / FPS
    return DUR


def run(cmd, **kw):
    print('$', ' '.join(cmd)[:220], flush=True)
    return subprocess.run(cmd, check=True, **kw)


GRADE = open(os.path.join(HERE, 'assets', 'grade.txt')).read().strip().replace('contrast=1.03', 'contrast=1.05') \
    .replace('saturation=1.0:', 'saturation=1.05:')
VOICE = ("pan=mono|c0=0.5*c0+0.5*c1,highpass=f=80,"
         "asendcmd=c='0.12 afftdn sn start\\;0.80 afftdn sn stop',afftdn=nr=10:nf=-62:tn=1,"
         "agate=threshold=0.0045:ratio=1.8:range=0.4:attack=3:release=160,"
         "equalizer=f=300:t=q:w=1.0:g=-2.5,equalizer=f=3200:t=q:w=1.1:g=2.5,treble=g=1.5:f=9000,"
         "deesser=i=0.3,acompressor=threshold=-22dB:ratio=3:attack=5:release=140:makeup=2")


# ---------------------------------------------------------------- 0. caption/script check
def check_script():
    joined = ' '.join(t.replace('*', '') for _, _, t in CAPTIONS)
    spoken = ' '.join(SCRIPT[:SPOKEN_LINES])
    if joined != spoken:
        import difflib
        for l in difflib.ndiff(spoken.split(' '), joined.split(' ')):
            if l[0] != ' ':
                print('  DIFF', l)
        raise SystemExit('captions do NOT match the script')
    for (s0, e0, _), (s1, _, _) in zip(CAPTIONS, CAPTIONS[1:]):
        assert s0 < e0 <= s1 + 1e-6, (s0, e0, s1)
    print(f'captions: {len(CAPTIONS)} phrases, {len(joined.split())} words, identical to script lines 1-{SPOKEN_LINES}')


# ---------------------------------------------------------------- 1. cut + grade + voice clean
def cut():
    import shutil
    fd = os.path.join(WORK, 'fonts'); os.makedirs(fd, exist_ok=True)        # fonts libass may use
    for f in (os.path.join(HERE, 'assets', 'fonts', 'NotoSansTelugu-Bold.ttf'), os.path.join(REPO, 'fonts', 'Montserrat.ttf')):
        shutil.copy(f, fd)
    n = len(SEGMENTS)
    fc = [f'[0:v]crop=1080:1920:0:1,{GRADE},format=yuv420p,split={n}' + ''.join(f'[v{i}]' for i in range(n)),
          f'[0:a]aresample={SR},{VOICE},asplit={n}' + ''.join(f'[a{i}]' for i in range(n))]
    cat = ''
    for i, (fa, fb) in enumerate(SEGF):
        a, b = fa / FPS, fb / FPS
        fc.append(f'[v{i}]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS[V{i}]')
        fc.append(f'[a{i}]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,'
                  f'afade=t=out:st={b - a - 0.015:.4f}:d=0.015[A{i}]')
        cat += f'[V{i}][A{i}]'
    fc.append(f'{cat}concat=n={n}:v=1:a=1[v][a]')
    run(['ffmpeg', '-v', 'error', '-y', '-i', SRC, '-filter_complex', ';'.join(fc), '-map', '[v]', '-r', str(FPS),
         '-c:v', 'libx264', '-preset', 'medium', '-crf', '8', '-pix_fmt', 'yuv420p', '-an', os.path.join(WORK, 'cut.mkv'),
         '-map', '[a]', '-c:a', 'pcm_f32le', os.path.join(WORK, 'voice_cut.wav')])
    print(f'footage {DUR:.2f}s, total with end card {TOTAL:.2f}s')


# ---------------------------------------------------------------- 2. person matte (for behind-the-head text)
def frames(path, w=W, h=H, fmt='rgb24', ch=3):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', fmt, '-'],
                         stdout=subprocess.PIPE)
    n = w * h * ch; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield i, np.frombuffer(b, np.uint8).reshape(h, w, ch) if ch > 1 else np.frombuffer(b, np.uint8).reshape(h, w)
        i += 1


def matte():
    import cv2
    net = cv2.dnn.readNetFromTFLite(os.path.join(REPO, 'models', 'selfie_segmenter.tflite'))  # MediaPipe selfie model

    def guided(I, p, r=10, eps=1.5e-3):
        box = lambda x: cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))
        mI, mp_ = box(I), box(p); a = (box(I * p) - mI * mp_) / (box(I * I) - mI * mI + eps); b = mp_ - a * mI
        return np.clip(box(a) * I + box(b), 0, 1)

    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'ffv1', '-pix_fmt', 'gray', os.path.join(WORK, 'matte.mkv')],
                           stdin=subprocess.PIPE)
    prev = None; heads = []
    for i, f in frames(os.path.join(WORK, 'cut.mkv')):
        small = cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA)
        net.setInput(cv2.dnn.blobFromImage(cv2.resize(small, (256, 256), interpolation=cv2.INTER_AREA), 1 / 255.0))
        m = net.forward().reshape(256, 256).astype(np.float32)
        m = cv2.resize(m, (540, 960), interpolation=cv2.INTER_LINEAR)
        m = guided(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255, m)
        m = np.clip((m - 0.5) * 1.8 + 0.5, 0, 1)
        if prev is not None:
            m = 0.7 * m + 0.3 * prev
        prev = m
        big = cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)
        big = cv2.GaussianBlur(big, (0, 0), 1.2)
        rows = np.where((big > 0.5).sum(1) > 24)[0]
        if len(rows):
            top = int(rows[0]); xs = np.where((big[top:top + 80] > 0.5).any(0))[0]
            heads.append((top, float(xs.mean())))
        else:
            heads.append(None)
        enc.stdin.write((np.clip(big, 0, 1) * 255).astype(np.uint8).tobytes())
        if i % 150 == 0:
            print(f'  matte {i}/{MAIN_FRAMES}', flush=True)
    enc.stdin.close(); enc.wait()
    json.dump(heads, open(os.path.join(WORK, 'heads.json'), 'w'))


# ---------------------------------------------------------------- 3. captions (ASS, burned in by libass)
YEL_ASS = '&H3FD2FF&'


def ts(x):
    cs = int(round(x * 100)); return f'{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}'


def is_te(s):
    return any('ఀ' <= ch <= '౿' for ch in s)


def ass_text(t):
    out = []
    for tok in t.split(' '):
        hl = tok.startswith('*')
        word = tok.strip('*') if hl else tok
        if tok.endswith('*') and not hl:
            word = tok.rstrip('*')
        fn = 'Noto Sans Telugu' if is_te(word) else 'Montserrat'
        col = YEL_ASS if hl else '&HFFFFFF&'
        out.append(f'{{\\fn{fn}\\b1\\c{col}}}{word}')
    return ' '.join(out)


def write_ass():
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Noto Sans Telugu,64,&H00FFFFFF,&H00FFFFFF,&H00101010,&H8C000000,1,0,0,0,100,100,0,0,1,5.5,3,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    caps = [(O(s), O(e), t) for s, e, t in CAPTIONS]
    for k, (s, e, t) in enumerate(caps):
        if k + 1 < len(caps):
            e = min(e, caps[k + 1][0])
        anim = '{\\an5\\pos(540,1400)\\fad(80,70)\\fscx84\\fscy84\\t(0,110,\\fscx105\\fscy105)\\t(110,200,\\fscx100\\fscy100)}'
        lines.append(f'Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{anim}{ass_text(t)}')
    with open(os.path.join(WORK, 'captions.ass'), 'w', encoding='utf-8') as f:
        f.write(hdr + '\n'.join(lines) + '\n')
    # plain SRT too (for Instagram's own caption upload / accessibility)
    def srt(x):
        ms = int(round(x * 1000)); return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'
    with open(os.path.join(OUT, 'jyo_analyst0.1_Database_Reel_captions.srt'), 'w', encoding='utf-8') as f:
        for k, (s, e, t) in enumerate(caps, 1):
            f.write(f"{k}\n{srt(s)} --> {srt(e)}\n{t.replace('*', '')}\n\n")
    print('captions.ass written')


# ---------------------------------------------------------------- 4. audio: synth music + sfx (FFmpeg aevalsrc), mix
def note(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def music_expr():
    bpm = 84; beat = 60 / bpm; bar = 4 * beat; e8 = beat / 2
    prog = [[48, 55, 59, 64], [45, 52, 55, 60], [41, 48, 52, 57], [43, 50, 55, 59]]

    def by_bar(vals):
        return f'if(eq(ld(0),0),{vals[0]:.3f},if(eq(ld(0),1),{vals[1]:.3f},if(eq(ld(0),2),{vals[2]:.3f},{vals[3]:.3f})))'

    tone = [by_bar([note(prog[b][i] + 12) for b in range(4)]) for i in range(4)]
    root = by_bar([note(prog[b][0] - 12) for b in range(4)])
    pad = '+'.join(f'(sin(2*PI*{tone[i]}*t)+0.6*sin(2*PI*{tone[i]}*1.004*t))' for i in range(4))
    # arpeggio: pattern of chord-tone indices / octave multipliers over 8 eighth notes
    idx = [1, 2, 3, 2, 1, 3, 2, 3]; mul = [1, 1, 1, 1, 2, 1, 1, 1]

    def by_step(vals):
        e = str(vals[-1])
        for k in range(len(vals) - 2, -1, -1):
            e = f'if(eq(ld(4),{k}),{vals[k]},{e})'
        return e

    arp_f = by_step([f'{tone[idx[k]]}*{mul[k]}' for k in range(8)])
    expr = (f'st(0,mod(floor(t/{bar:.5f}),4));st(1,mod(t,{bar:.5f}));'
            f'st(2,min(1,ld(1)/0.8)*min(1,({bar:.5f}-ld(1))/0.8));'
            f'st(3,mod(t,{e8:.5f}));st(4,mod(floor(t/{e8:.5f}),8));st(5,{arp_f});'
            f'0.045*ld(2)*({pad})'
            f'+0.22*sin(2*PI*{root}*t)*exp(-ld(1)/1.4)*min(1,ld(1)/0.02)*min(1,({bar:.5f}-ld(1))/0.05)'
            f'+if(lt(ld(4)-2*floor(ld(4)/2),1),0.13,0.085)*(sin(2*PI*ld(5)*t)+0.3*sin(4*PI*ld(5)*t)*exp(-ld(3)/0.05))'
            f'*exp(-ld(3)/0.12)*min(1,ld(3)/0.003)*min(1,({e8:.5f}-ld(3))/0.01)')
    return expr


def bell(f, decay, at=0.0):
    tt = f'(t-{at})'
    return (f'if(gte(t,{at}),(sin(2*PI*{f:.2f}*{tt})+0.35*sin(2*PI*{f * 2.01:.2f}*{tt})*exp(-{tt}/{decay * 0.4:.3f})'
            f'+0.12*sin(2*PI*{f * 3.02:.2f}*{tt})*exp(-{tt}/{decay * 0.25:.3f}))*exp(-{tt}/{decay})*min(1,{tt}/0.004),0)')


SFX_DEF = {
    'whoosh': ('(random(0)*2-1)*pow(sin(PI*t/0.6),3)', 0.6, 'highpass=f=350,lowpass=f=4200,flanger=delay=2:depth=6:speed=1.2,'
               'equalizer=f=1400:t=q:w=1.2:g=6'),
    'pop': ('sin(2*PI*(260*t+9.36*(1-exp(-t/0.018))))*exp(-t/0.045)*min(1,t/0.002)', 0.22, 'lowpass=f=6000'),
    'ding': (bell(note(88), 0.28), 1.0, 'aecho=0.8:0.5:60:0.2'),
    'reveal': ('+'.join(bell(note(m), 0.24, k * 0.07) for k, m in enumerate([84, 88, 91])), 1.3,
               'aecho=0.8:0.5:70|140:0.25|0.15'),
    'closing': ('+'.join(bell(note(m), 0.75, k * 0.09) for k, m in enumerate([72, 76, 79, 84])), 2.8,
                'aecho=0.8:0.6:80|160:0.3|0.2'),
}


def loud(p):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', p, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    return json.loads(r[r.rfind('{'):r.rfind('}') + 1])


def audio():
    # synthesise assets
    for name, (expr, d, post) in SFX_DEF.items():
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f"aevalsrc='{expr}':s={SR}:d={d}",
             '-af', f'{post},alimiter=limit=0.9,aformat=channel_layouts=stereo', os.path.join(AUD, f'{name}.wav')])
    mus = os.path.join(AUD, 'music_raw.wav')
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f"aevalsrc='{music_expr()}':s={SR}:d={TOTAL + 0.5:.2f}",
         '-af', 'lowpass=f=3800,aecho=0.8:0.55:55|110:0.22|0.14,aformat=channel_layouts=stereo,'
                'alimiter=limit=0.9', mus])
    # voice: two-pass loudness normalisation to -14 LUFS
    vin = os.path.join(WORK, 'voice_cut.wav'); m = loud(vin)
    vn = os.path.join(AUD, 'voice_norm.wav')
    run(['ffmpeg', '-v', 'error', '-y', '-i', vin, '-af',
         f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
         f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
         f"aresample={SR}", '-c:a', 'pcm_f32le', vn])
    ml = float(loud(mus)['input_i'])
    mgain = -32.0 - ml                                   # music bed ~ -32 LUFS, ducked a further ~4 dB under speech
    # mix graph
    names = sorted({f for _, f, _ in SFX} | {'closing'})
    inputs = ['-i', vn, '-i', mus] + sum((['-i', os.path.join(AUD, f'{n}.wav')] for n in names), [])
    uses = {n: [(O(t), g) for t, f, g in SFX if f == n] for n in names}
    uses['closing'] = [(DUR - XF + 0.25, -13)]
    fc = [f'[0:a]aformat=channel_layouts=stereo,apad=whole_dur={TOTAL:.3f},asplit=2[voice][key]',
          f'[1:a]atrim=0:{TOTAL:.3f},volume={mgain:.2f}dB,afade=t=in:d=1.0,afade=t=out:st={TOTAL - 2.8:.3f}:d=2.8[mus0]',
          '[mus0][key]sidechaincompress=threshold=0.04:ratio=3:attack=30:release=450:makeup=1[mus]']
    mixins = ['[voice]', '[mus]']
    for k, n in enumerate(names):
        u = uses[n]
        if not u:
            continue
        fc.append(f'[{k + 2}:a]asplit={len(u)}' + ''.join(f'[{n}{j}]' for j in range(len(u))) if len(u) > 1
                  else f'[{k + 2}:a]anull[{n}0]')
        for j, (t, g) in enumerate(u):
            ms = int(t * 1000)
            fc.append(f'[{n}{j}]volume={g}dB,adelay={ms}|{ms}[{n}d{j}]')
            mixins.append(f'[{n}d{j}]')
    fc.append(f"{''.join(mixins)}amix=inputs={len(mixins)}:normalize=0:duration=first,"
              f"alimiter=limit=0.87:attack=3:release=60:level=false,atrim=0:{TOTAL:.3f}[out]")
    run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', ';'.join(fc), '-map', '[out]',
                                                     '-c:a', 'pcm_s24le', '-ar', str(SR), os.path.join(AUD, 'mix.wav')])
    # music-only stem, to report the music:voice ratio
    run(['ffmpeg', '-v', 'error', '-y', '-i', mus, '-i', vn, '-filter_complex',
         f'[1:a]aformat=channel_layouts=stereo,apad=whole_dur={TOTAL:.3f}[k];[0:a]atrim=0:{TOTAL:.3f},volume={mgain:.2f}dB[m];'
         '[m][k]sidechaincompress=threshold=0.04:ratio=3:attack=30:release=450:makeup=1[o]', '-map', '[o]',
         os.path.join(AUD, 'music_stem.wav')])
    print('mix:', {k: loud(os.path.join(AUD, 'mix.wav'))[k] for k in ('input_i', 'input_tp')})


# ---------------------------------------------------------------- 5. render (one FFmpeg graph)
def head_pos(t0, t1):
    heads = json.load(open(os.path.join(WORK, 'heads.json')))
    a, b = int(O(t0) * FPS), int(O(t1) * FPS)
    hs = [h for h in heads[a:b] if h]
    top = float(np.percentile([h[0] for h in hs], 30)); cx = float(np.median([h[1] for h in hs]))
    return top, cx


def render(preview_at=None):
    man = json.load(open(os.path.join(GFX, 'manifest.json')))
    inputs = ['-i', os.path.join(WORK, 'cut.mkv'), '-i', os.path.join(WORK, 'matte.mkv')]
    fc = ['[1:v]format=gray[mt]', '[0:v]format=yuv420p,split=2[base][fgsrc]', '[fgsrc][mt]alphamerge[person]']
    k = 2
    cur = 'base'

    def add_layer(png, x, y, t0, t1, slide=46, fin=0.3, fout=0.25, dirn=1, dur=None):
        nonlocal k, cur
        inputs.extend(['-loop', '1', '-framerate', str(FPS), '-t', f'{dur or DUR:.3f}', '-i', os.path.join(GFX, png)])
        lab = f'L{k}'
        fc.append(f'[{k}:v]format=rgba,fade=t=in:st={t0:.3f}:d={fin}:alpha=1,'
                  f'fade=t=out:st={max(t0 + fin, t1 - fout):.3f}:d={fout}:alpha=1[{lab}]')
        yexpr = f"{y}+{dirn * slide}*pow(max(0\\,1-(t-{t0:.3f})/0.38)\\,3)" if slide else str(y)
        nxt = f'c{k}'
        fc.append(f"[{cur}][{lab}]overlay=x={x}:y='{yexpr}':enable='between(t,{t0:.3f},{t1:.3f})':eof_action=pass[{nxt}]")
        cur = nxt; k += 1

    # watermark (whole footage)
    wm = man['watermark']
    add_layer('watermark.png', wm['x'], wm['y'], 0.4, DUR, slide=0, fin=0.6)
    # behind-the-head keywords
    windows = []
    for j, (s0, s1, word, _) in enumerate(BEHIND):
        t0, t1 = O(s0), O(s1)
        if t1 - t0 < 0.3:
            continue
        top, cx = head_pos(s0, s1)
        L = man[f'behind_{j}']
        th = L['text_h']
        bottom = top + 0.42 * th                        # lower ~40% of the letters sits behind the crown of the head
        y = int(max(118, bottom - th - (L['h'] - th) / 2))
        x = int(min(max(20, cx - L['w'] / 2), W - 20 - L['w']))
        add_layer(L['file'], x, y, t0, t1, slide=-40, fin=0.32, fout=0.22)
        windows.append((t0, t1))
    # person back on top of the keywords (only while a keyword is up)
    en = '+'.join(f'between(t,{a:.3f},{b:.3f})' for a, b in windows)
    fc.append(f"[{cur}][person]overlay=0:0:enable='{en}'[withp]"); cur = 'withp'
    # foreground cards
    for name, s0, s1 in CARDS:
        L = man[name]
        t0, t1 = O(s0), O(s1)
        if t1 - t0 < 0.15:
            continue
        add_layer(L['file'], L['x'], L['y'], t0, t1, slide=50 if not name.startswith(('row_', 'col_', 'item_', 'students')) else 26)
    fc.append(f"[{cur}]ass={os.path.join(WORK, 'captions.ass')}:fontsdir={os.path.join(WORK, 'fonts')}:shaping=complex,"
              f"trim=duration={DUR:.4f},setpts=PTS-STARTPTS,format=yuv420p[main]")
    # end card
    inputs.extend(['-loop', '1', '-framerate', str(FPS), '-t', f'{END:.3f}', '-i', os.path.join(GFX, 'end_bg.png')])
    fc.append(f'[{k}:v]format=yuv420p[e0]'); ecur = 'e0'; k += 1
    for name, t0, slide in (('end_logo', 0.35, 60), ('end_tagline', 1.0, 40), ('end_line', 1.35, 0)):
        L = man[name]
        inputs.extend(['-loop', '1', '-framerate', str(FPS), '-t', f'{END:.3f}', '-i', os.path.join(GFX, L['file'])])
        fc.append(f'[{k}:v]format=rgba,fade=t=in:st={t0}:d={0.7 if name == "end_logo" else 0.5}:alpha=1[E{k}]')
        yexpr = f"{L['y']}+{slide}*pow(max(0\\,1-(t-{t0})/0.8)\\,3)" if slide else str(L['y'])
        fc.append(f"[{ecur}][E{k}]overlay=x={L['x']}:y='{yexpr}'[e{k}]"); ecur = f'e{k}'; k += 1
    fc.append(f'[{ecur}]fade=t=out:st={END - 0.6:.3f}:d=0.6,format=yuv420p,settb=1/{FPS},setpts=N/{FPS}/TB[end]')
    fc.append(f'[main]settb=1/{FPS},setpts=N/{FPS}/TB[mainr]')
    fc.append(f'[mainr][end]xfade=transition=fade:duration={XF}:offset={DUR - XF:.4f},format=yuv420p[vout]')
    script = os.path.join(WORK, 'graph.txt')
    open(script, 'w').write(';\n'.join(fc))
    if preview_at:
        for t in preview_at:
            run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex_script', script, '-map', '[vout]',
                 '-ss', f'{t}', '-frames:v', '1', os.path.join(CHECKS, f'still_{float(t):05.2f}.jpg')])
        return
    run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-i', os.path.join(AUD, 'mix.wav'),
         '-filter_complex_script', script, '-map', '[vout]', '-map', f'{k}:a',
         '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-maxrate', '14M', '-bufsize', '28M', '-profile:v', 'high',
         '-level', '4.2', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-g', '60', '-colorspace', 'bt709',
         '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
         '-c:a', 'aac', '-b:a', '256k', '-ar', str(SR), '-ac', '2', '-movflags', '+faststart', '-t', f'{TOTAL:.3f}', FINAL])
    print('wrote', FINAL)


# ---------------------------------------------------------------- 6. verify
def verify():
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                        'stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,sample_rate,channels,bit_rate:format=duration,size',
                        '-of', 'json', FINAL], capture_output=True, text=True).stdout
    info = json.loads(r)
    v = next(s for s in info['streams'] if s['codec_name'] == 'h264')
    a = next(s for s in info['streams'] if s['codec_name'] == 'aac')
    assert (v['width'], v['height'], v['r_frame_rate'], v['pix_fmt']) == (1080, 1920, '30/1', 'yuv420p'), v
    lz = loud(FINAL)
    vs = loud(os.path.join(AUD, 'voice_norm.wav')); ms = loud(os.path.join(AUD, 'music_stem.wav'))
    ratio = 10 ** ((float(ms['input_i']) - float(vs['input_i'])) / 20)
    print(json.dumps({'video': f"{v['codec_name']} {v['profile']} {v['width']}x{v['height']} {v['r_frame_rate']} {v['pix_fmt']}",
                      'audio': f"{a['codec_name']} {a['sample_rate']} Hz {a['channels']} ch",
                      'duration_s': round(float(info['format']['duration']), 2),
                      'size_MB': round(int(info['format']['size']) / 1e6, 1),
                      'loudness_LUFS': lz['input_i'], 'true_peak_dBTP': lz['input_tp'],
                      'music_vs_voice_amplitude': f'{ratio * 100:.1f}%'}, indent=1))
    # dropped frames / decode errors
    e = subprocess.run(['ffmpeg', '-v', 'error', '-i', FINAL, '-f', 'null', '-'], capture_output=True, text=True).stderr
    print('decode errors:', e.strip() or 'none')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    check_script()
    if cmd in ('cut', 'all'):
        cut()
    if cmd in ('matte', 'all'):
        matte()
    if cmd in ('ass', 'all'):
        write_ass()
    if cmd in ('audio', 'all'):
        audio()
    if cmd == 'stills':
        render(preview_at=sys.argv[2].split(','))
    if cmd in ('render', 'all'):
        render()
    if cmd in ('verify', 'all'):
        verify()
