#!/usr/bin/env python3
"""Om Sai Ram: a 30 second vertical devotional video, built entirely from code.

No footage, photos or recordings are used. Everything is drawn and synthesized:
golden rays, a turning mandala, a flickering diya with rising embers, falling
marigold and rose petals, Sai Baba's teachings in Devanagari and English, and
a tanpura-style drone with temple bells.

    python3 devotional/sai_devotional.py                      # renders devotional/om_sai_ram.mp4
    python3 devotional/sai_devotional.py --still 3,9,15,21,27 # check frames as PNGs

Needs numpy, pillow, opencv-python (headless is fine) and ffmpeg.
"""
import argparse
import math
import os
import subprocess
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")
W, H, FPS, DUR = 1080, 1920, 30, 30.0
SR = 44100

CX, CY = 540, 720            # centre of rays / mandala / text
DIYA_X, DIYA_Y = 540, 1600   # diya rim centre
GOLD = np.array([255, 196, 92], np.float32) / 255

# Scenes: (start, end, [(text, font, size, colour, y), ...])
DEV = "NotoSerifDevanagari-Bold.ttf"
SERIF = "PlayfairDisplay-Italic.ttf"
SERIF_UP = "PlayfairDisplay.ttf"
SANS = "Montserrat.ttf"
CREAM = (255, 238, 200)
SAFFRON = (255, 176, 70)
SCENES = [
    (0.6, 6.2, [("ॐ", DEV, 300, SAFFRON, 600),
                ("साई राम", DEV, 130, CREAM, 860),
                ("Om Sai Ram", SERIF, 76, SAFFRON, 1010)]),
    (6.2, 12.2, [("सबका मालिक एक", DEV, 112, CREAM, 640),
                 ("Sabka Malik Ek", SERIF, 84, SAFFRON, 800),
                 ("O N E   G O D   G O V E R N S   A L L", SANS, 40, CREAM, 920)]),
    (12.2, 18.2, [("श्रद्धा और सबुरी", DEV, 116, CREAM, 640),
                  ("Shraddha & Saburi", SERIF, 84, SAFFRON, 805),
                  ("F A I T H   ·   P A T I E N C E", SANS, 42, CREAM, 925)]),
    (18.2, 24.2, [("Why fear", SERIF, 130, CREAM, 610),
                  ("when I am here?", SERIF, 104, SAFFRON, 760),
                  ("—  S H I R D I   S A I   B A B A", SANS, 38, CREAM, 900)]),
    (24.2, 30.0, [("ॐ साई राम", DEV, 150, CREAM, 650),
                  ("Om Sai Ram", SERIF, 92, SAFFRON, 820),
                  ("J A I   S A I   N A T H", SANS, 42, CREAM, 940)]),
]
BELLS = [0.5, 6.2, 12.2, 18.2, 24.2]
FADE = 0.9


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size,
                              layout_engine=ImageFont.Layout.RAQM)


# ---------------------------------------------------------------- static layers
def make_static():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    s = {}
    # background: deep maroon to near black
    g = (yy / H)[..., None]
    top = np.array([46, 8, 10], np.float32) / 255
    bot = np.array([14, 2, 4], np.float32) / 255
    s["bg"] = top * (1 - g) + bot * g
    # warm radial glow behind the text
    r = np.hypot(xx - CX, yy - CY)
    s["halo"] = (np.exp(-(r / 520) ** 2))[..., None] * np.array([1.0, 0.45, 0.08], np.float32)
    # ray field
    s["theta"] = np.arctan2(yy - CY, xx - CX)
    s["rayfall"] = np.exp(-r / 650) * smoothstep(60, 260, r)
    # diya light
    rd = np.hypot(xx - DIYA_X, (yy - (DIYA_Y - 70)) * 1.15)
    s["diyaglow"] = (0.9 * np.exp(-(rd / 190) ** 2) + 0.35 * np.exp(-(rd / 520) ** 2))[..., None] \
        * np.array([1.0, 0.55, 0.15], np.float32)
    # vignette
    v = np.hypot((xx - W / 2) / (W * 0.62), (yy - H * 0.48) / (H * 0.62))
    s["vig"] = (1 - 0.75 * smoothstep(0.55, 1.25, v))[..., None]
    s["mandala"] = make_mandala()
    s["diya"] = make_diya()
    s["petals"] = make_petal_sprites()
    s["cards"] = [make_card(items) for _, _, items in SCENES]
    ember = np.zeros((21, 21), np.float32)
    ey, ex = np.mgrid[-10:11, -10:11]
    s["ember"] = np.exp(-(ex ** 2 + ey ** 2) / (2 * 2.6 ** 2)).astype(np.float32)
    return s


def make_mandala():
    S = 1100
    im = Image.new("L", (S * 2, S * 2), 0)
    d = ImageDraw.Draw(im)
    c = S
    for rad, w in [(300, 3), (420, 5), (500, 2), (860, 3), (940, 6), (1020, 2)]:
        d.ellipse([c - rad, c - rad, c + rad, c + rad], outline=255, width=w)
    # lotus petals, two rings
    for n, r0, r1, wid in [(16, 430, 860, 150), (32, 950, 1060, 46)]:
        for k in range(n):
            a = 2 * math.pi * k / n
            pts = []
            for i in range(41):
                t = i / 40
                rr = r0 + (r1 - r0) * t
                off = wid * math.sin(math.pi * t) ** 0.9
                pts.append((rr, off))
            poly = [(c + rr * math.cos(a) - o * math.sin(a), c + rr * math.sin(a) + o * math.cos(a))
                    for rr, o in pts]
            poly += [(c + rr * math.cos(a) + o * math.sin(a), c + rr * math.sin(a) - o * math.cos(a))
                     for rr, o in reversed(pts)]
            d.line(poly + [poly[0]], fill=255, width=4)
    for k in range(48):
        a = 2 * math.pi * k / 48
        x, y = c + 380 * math.cos(a), c + 380 * math.sin(a)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=255)
    im = im.resize((S, S), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def make_diya():
    """Brass diya, drawn at 2x and downsampled. Returns RGBA float, anchor = rim centre."""
    SW, SH = 1000, 560
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    cx, y0 = SW / 2, 140
    a, b = 400, 290
    nx = (xx - cx) / a
    bowl = ((nx ** 2 + ((yy - y0) / b) ** 2) <= 1) & (yy >= y0)
    foot = (((xx - cx) / 170) ** 2 + ((yy - (y0 + b - 6)) / 44) ** 2) <= 1
    rim = (nx ** 2 + ((yy - y0) / 56) ** 2) <= 1
    oil = (((xx - cx) / 360) ** 2 + ((yy - y0 + 4) / 40) ** 2) <= 1
    alpha = (bowl | foot | rim).astype(np.float32)
    # brass shading: cylindrical highlight + lit from above
    shade = 0.35 + 0.65 * np.clip(1 - np.abs(nx + 0.25) ** 1.6, 0, 1)
    lit = 1.0 - 0.55 * np.clip((yy - y0) / b, 0, 1)
    brass = np.stack([0.86, 0.52, 0.18])
    col = brass * (shade * lit)[..., None]
    col[foot & ~bowl] = brass * 0.32
    col[rim] = np.array([1.0, 0.78, 0.42]) * (0.55 + 0.45 * shade[rim])[..., None]
    col[oil] = np.array([0.30, 0.13, 0.03])
    # engraved bands
    for yb in (y0 + 70, y0 + 92):
        band = bowl & (np.abs(yy - yb) < 4)
        col[band] *= 0.55
    rgba = np.dstack([col, alpha]).astype(np.float32)
    rgba = cv2.resize(rgba, (SW // 2, SH // 2), interpolation=cv2.INTER_AREA)
    return rgba, (SW // 4, y0 // 2)


def make_petal_sprites():
    sprites = []
    for colr in [(255, 168, 26), (255, 122, 0), (210, 22, 52), (255, 140, 20), (250, 240, 225)]:
        im = Image.new("RGBA", (64, 96), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([8, 6, 56, 90], fill=colr + (255,))
        dark = tuple(int(c * 0.7) for c in colr)
        d.line([32, 14, 32, 82], fill=dark + (255,), width=2)
        im = im.filter(ImageFilter.GaussianBlur(0.8))
        arr = np.asarray(im, np.float32) / 255
        # soft highlight on one side
        hx = np.linspace(1.15, 0.8, 64)[None, :, None]
        arr[..., :3] = np.clip(arr[..., :3] * hx, 0, 1)
        sprites.append(cv2.resize(arr, (32, 48), interpolation=cv2.INTER_AREA))
    return sprites


def make_card(items):
    """Text block as RGBA (cropped) with a gold glow layer. Returns (rgb, alpha, glow, x0, y0)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for text, fname, size, colr, y in items:
        f = font(fname, size)
        d.text((W // 2 + 3, y + 5), text, font=f, fill=(20, 4, 0, 200), anchor="mm",
               stroke_width=3 if fname == SANS else 0, stroke_fill=(20, 4, 0, 200))  # soft shadow
        sw = 1 if fname == SANS else 0
        d.text((W // 2, y), text, font=f, fill=colr + (255,), anchor="mm", stroke_width=sw, stroke_fill=colr + (255,))
    arr = np.asarray(im, np.float32) / 255
    a = arr[..., 3]
    ys, xs = np.where(a > 0.003)
    y0, y1 = max(ys.min() - 80, 0), min(ys.max() + 80, H)
    x0, x1 = max(xs.min() - 80, 0), min(xs.max() + 80, W)
    arr = arr[y0:y1, x0:x1]
    glow = cv2.GaussianBlur(arr[..., 3], (0, 0), 18)[..., None] * GOLD * 0.9
    return arr[..., :3], arr[..., 3:4], glow, x0, y0


# ---------------------------------------------------------------- per-frame
def flicker(t, seed=0.0):
    return (math.sin(t * 13.1 + seed) * 0.5 + math.sin(t * 7.3 + 1.7 + seed) * 0.3
            + math.sin(t * 23.9 + 0.4 + seed) * 0.2)


def draw_flame(frame, t):
    PW, PH = 220, 340
    bx, by = PW // 2, PH - 30
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
    h = 175 * (1 + 0.07 * flicker(t))
    sway = 9 * flicker(t * 0.7, 2.0)
    u = (by - yy) / h
    uc = np.clip(u, 0, 1)
    wid = 34 * (1 + 0.05 * flicker(t, 5.0)) * np.sin(np.pi * uc ** 0.55) * (1 - uc) ** 0.15 + 1e-3
    dx = np.abs(xx - bx - sway * uc ** 2) / wid
    m = smoothstep(1.05, 0.55, dx) * smoothstep(-0.05, 0.05, u) * (u < 1)
    core = smoothstep(0.6, 0.1, dx) * smoothstep(0.8, 0.15, u) * smoothstep(-0.02, 0.1, u)
    outer = np.stack([np.ones_like(u), 0.62 - 0.35 * uc, 0.12 - 0.1 * uc], -1)
    col = outer * m[..., None]
    col = col * (1 - core[..., None]) + np.array([1.0, 0.97, 0.82]) * core[..., None]
    blue = smoothstep(0.18, 0.0, u) * smoothstep(0.35, 0.8, dx) * m
    col += np.array([0.15, 0.25, 0.9]) * blue[..., None] * 0.6
    glow = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 16)[..., None] * np.array([1.0, 0.5, 0.1])
    x0, y0 = DIYA_X - bx, DIYA_Y - 12 - by
    reg = frame[y0:y0 + PH, x0:x0 + PW]
    a = (m * 0.95)[..., None]
    reg[:] = reg * (1 - a) + col * a + glow * 0.9
    # wick
    frame[DIYA_Y - 16:DIYA_Y - 4, DIYA_X - 3:DIYA_X + 3] = frame[DIYA_Y - 16:DIYA_Y - 4, DIYA_X - 3:DIYA_X + 3] * 0.4 + 0.1


class Embers:
    def __init__(self, n=70, seed=7):
        rng = np.random.default_rng(seed)
        self.x0 = DIYA_X + rng.normal(0, 70, n)
        self.speed = rng.uniform(45, 110, n)
        self.phase = rng.uniform(0, 1, n)
        self.life = rng.uniform(6, 12, n)
        self.wob = rng.uniform(10, 40, n)
        self.wf = rng.uniform(0.3, 1.1, n)
        self.br = rng.uniform(0.4, 1.0, n)

    def draw(self, frame, t, sprite):
        k = ((t / self.life) + self.phase) % 1.0
        age = k * self.life
        ys = DIYA_Y - 150 - age * self.speed
        xs = self.x0 + self.wob * np.sin(age * self.wf * 2 + self.phase * 9) + (self.x0 - DIYA_X) * k * 1.5
        b = self.br * smoothstep(0, 0.08, k) * (1 - k) ** 1.3
        b *= 0.6 + 0.4 * np.sin(t * 9 + self.phase * 30)
        col = np.array([1.0, 0.66, 0.24], np.float32)
        for x, y, bb in zip(xs, ys, b):
            xi, yi = int(x) - 10, int(y) - 10
            if bb <= 0.01 or xi < 0 or yi < 0 or xi + 21 > W or yi + 21 > H:
                continue
            frame[yi:yi + 21, xi:xi + 21] += sprite[..., None] * col * bb


class Petals:
    def __init__(self, n=26, seed=11):
        rng = np.random.default_rng(seed)
        self.n = n
        self.x = rng.uniform(40, W - 40, n)
        self.speed = rng.uniform(70, 150, n)
        self.start = rng.uniform(-14, 0, n)
        self.rot0 = rng.uniform(0, 360, n)
        self.spin = rng.uniform(-90, 90, n)
        self.sway = rng.uniform(20, 70, n)
        self.sf = rng.uniform(0.4, 1.0, n)
        self.kind = rng.integers(0, 5, n)
        self.scale = rng.uniform(0.7, 1.35, n)
        self.flip = rng.uniform(0.6, 2.0, n)

    def draw(self, frame, t, sprites, master):
        if master <= 0:
            return
        span = H + 200
        for i in range(self.n):
            tt = t - 1.5 - self.start[i]
            if tt < 0:
                continue
            y = (tt * self.speed[i]) % span - 100
            x = self.x[i] + self.sway[i] * math.sin(tt * self.sf[i] + i)
            sp = sprites[self.kind[i]]
            sx = self.scale[i] * (0.35 + 0.65 * abs(math.cos(tt * self.flip[i])))  # 3D tumble
            sy = self.scale[i]
            ang = self.rot0[i] + self.spin[i] * tt
            M = cv2.getRotationMatrix2D((16, 24), ang, 1.0)
            M[0] *= sx
            M[1] *= sy
            M[:, 2] += [32 - 16 * sx, 32 - 24 * sy]
            r = cv2.warpAffine(sp, M, (64, 64), flags=cv2.INTER_LINEAR)
            xi, yi = int(x) - 32, int(y) - 32
            if xi < 0 or yi < 0 or xi + 64 > W or yi + 64 > H:
                continue
            a = r[..., 3:4] * 0.92 * master
            reg = frame[yi:yi + 64, xi:xi + 64]
            reg[:] = reg * (1 - a) + r[..., :3] * a


def render_frame(t, s, embers, petals):
    breath = 0.85 + 0.15 * math.sin(2 * math.pi * t / 6.0)
    f = s["bg"] + s["halo"] * (0.42 * breath)
    # rotating rays (two counter-rotating sets)
    rays = (0.5 + 0.5 * np.cos(18 * (s["theta"] - t * 0.05))) ** 8 * 0.55 \
        + (0.5 + 0.5 * np.cos(11 * (s["theta"] + t * 0.03))) ** 4 * 0.3
    f = f + (rays * s["rayfall"] * (0.55 * breath))[..., None] * GOLD
    # mandala
    m = s["mandala"]
    M = cv2.getRotationMatrix2D((m.shape[1] / 2, m.shape[0] / 2), t * 3.0, 1.0 + 0.02 * math.sin(t * 0.4))
    mr = cv2.warpAffine(m, M, m.shape[::-1])
    my0, mx0 = CY - m.shape[0] // 2, CX - m.shape[1] // 2
    sy0, sx0 = max(0, -my0), max(0, -mx0)
    sy1 = min(m.shape[0], H - my0)
    sx1 = min(m.shape[1], W - mx0)
    f[my0 + sy0:my0 + sy1, mx0 + sx0:mx0 + sx1] += mr[sy0:sy1, sx0:sx1, None] * GOLD * 0.16
    # diya light, body, flame, embers
    fl = 1 + 0.08 * flicker(t)
    f += s["diyaglow"] * 0.55 * fl
    rgba, (ax, ay) = s["diya"]
    x0, y0 = DIYA_X - ax, DIYA_Y - ay
    reg = f[y0:y0 + rgba.shape[0], x0:x0 + rgba.shape[1]]
    a = rgba[..., 3:4]
    reg[:] = reg * (1 - a) + rgba[..., :3] * a * (0.9 + 0.1 * fl)
    draw_flame(f, t)
    embers.draw(f, t, s["ember"])
    # petals behind the text
    petals.draw(f, t, s["petals"], smoothstep(1.0, 3.0, t))
    # text cards
    for (st, en, _), (rgb, al, glow, cx0, cy0) in zip(SCENES, s["cards"]):
        if t < st - 0.01 or t > en + 0.01:
            continue
        fin = ease((t - st) / FADE)
        fout = 1.0 if en >= DUR else ease((en - t) / FADE)
        alpha = fin * fout
        dy = int((1 - fin) * 36 - (1 - fout) * 20)
        yy0 = cy0 + dy
        ys0, ys1 = max(0, -yy0), min(rgb.shape[0], H - yy0)
        reg = f[yy0 + ys0:yy0 + ys1, cx0:cx0 + rgb.shape[1]]
        aa = al[ys0:ys1] * alpha
        reg[:] = reg * (1 - aa) + rgb[ys0:ys1] * aa + glow[ys0:ys1] * alpha * (0.55 + 0.1 * breath)
    f *= s["vig"]
    # fade from / to black
    f *= ease(t / 1.5) * min(1.0, (DUR - t) / 2.0)
    return np.clip(f, 0, 1)


# ---------------------------------------------------------------- audio
def make_audio(path):
    n = int(SR * DUR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2), np.float32)
    sa = 138.59  # C#3
    # tanpura: Pa, Sa', Sa', Sa (low), one pluck per second, overlapping
    notes = [sa * 0.75, sa * 2, sa * 2, sa]
    pans = [0.35, 0.6, 0.55, 0.45]
    pl = int(SR * 4.5)
    tp = np.arange(pl) / SR
    rng = np.random.default_rng(3)
    k = 0
    for start in np.arange(0.2, DUR, 1.0):
        f0 = notes[k % 4]
        sig = np.zeros(pl, np.float32)
        for h in range(1, 16):
            # jawari: upper harmonics bloom then fade, slight detune shimmer
            env = np.exp(-tp / (2.6 / (1 + 0.08 * h))) * (1 - np.exp(-tp * (20 if h < 3 else 4 + h)))
            amp = 1 / h ** 0.9 * (1 + 0.6 * np.sin(2 * np.pi * (0.3 + 0.05 * h) * tp + rng.uniform(0, 6)))
            sig += (np.sin(2 * np.pi * f0 * h * (1 + 0.0004 * rng.normal()) * tp) * env * amp).astype(np.float32)
        i0 = int(start * SR)
        seg = min(pl, n - i0)
        p = pans[k % 4]
        out[i0:i0 + seg, 0] += sig[:seg] * (1 - p) * 0.11
        out[i0:i0 + seg, 1] += sig[:seg] * p * 0.11
        k += 1
    # soft pad underneath
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * t / 7)
    pad = (np.sin(2 * np.pi * sa * t) + 0.5 * np.sin(2 * np.pi * sa * 1.5 * t + 1)
           + 0.3 * np.sin(2 * np.pi * sa * 0.5 * t)) * lfo * 0.035
    out[:, 0] += pad
    out[:, 1] += np.roll(pad, 300)
    # temple bells
    bl = int(SR * 7)
    tb = np.arange(bl) / SR
    for i, bt in enumerate(BELLS):
        f0 = 554.37 if i % 2 == 0 else 466.16
        bell = np.zeros(bl, np.float32)
        for ratio, amp, tau in [(0.5, 0.5, 5.0), (1.0, 1.0, 4.0), (1.19, 0.55, 2.5), (1.56, 0.45, 2.0),
                                (2.0, 0.35, 1.6), (2.74, 0.25, 1.0), (3.76, 0.15, 0.6), (5.4, 0.1, 0.35)]:
            beat = 1 + 0.15 * np.sin(2 * np.pi * 2.3 * tb)  # slow beating like a real bell
            bell += (amp * np.sin(2 * np.pi * f0 * ratio * tb) * np.exp(-tb / tau) * beat).astype(np.float32)
        bell *= 1 - np.exp(-tb * 900)
        i0 = int(bt * SR)
        seg = min(bl, n - i0)
        out[i0:i0 + seg, 0] += bell[:seg] * 0.12
        out[i0:i0 + seg, 1] += bell[:seg] * 0.10
    # simple reverb: a few decaying delays, cross-fed
    wet = np.zeros_like(out)
    for d, g in [(0.031, 0.5), (0.047, 0.42), (0.073, 0.35), (0.11, 0.28), (0.17, 0.2), (0.26, 0.14)]:
        s_ = int(d * SR)
        wet[s_:, 0] += out[:-s_, 1] * g
        wet[s_:, 1] += out[:-s_, 0] * g
    out = out + wet * 0.5
    fade = np.minimum(1, np.minimum(t / 2.0, (DUR - t) / 2.5))[:, None]
    out *= fade
    out /= np.abs(out).max() / 0.85
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "om_sai_ram.mp4"))
    ap.add_argument("--still", help="comma separated seconds; writes PNGs instead of the video")
    args = ap.parse_args()
    s = make_static()
    embers, petals = Embers(), Petals()
    if args.still:
        for sec in args.still.split(","):
            fr = render_frame(float(sec), s, embers, petals)
            p = os.path.join(HERE, f"still_{float(sec):05.1f}.png")
            Image.fromarray((fr * 255).astype(np.uint8)).save(p)
            print(p)
        return
    wav = os.path.splitext(args.out)[0] + ".wav"
    make_audio(wav)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", args.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    for i in range(total):
        fr = render_frame(i / FPS, s, embers, petals)
        proc.stdin.write((fr * 255).astype(np.uint8).tobytes())
        if i % 90 == 0:
            print(f"frame {i}/{total}", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print(args.out)


if __name__ == "__main__":
    main()
