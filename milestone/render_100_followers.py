#!/usr/bin/env python3
"""100 Followers milestone reel: a red satin ribbon unties to reveal an Instagram
profile screenshot, golden 3D "100 FOLLOWERS!", confetti, and a thank-you card.

Usage: python3 render_100_followers.py <profile_screenshot.png> <out.mp4>
Output: 1080x1920, 30 fps, 8 s, H.264.
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 8.0
N = int(FPS * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def seg(t, a, b):
    return clamp((t - a) / (b - a))

def ease_io(x):
    return 0.5 - 0.5 * math.cos(math.pi * clamp(x))

def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3

def ease_back(x, s=1.4):
    x = clamp(x) - 1
    return x * x * ((s + 1) * x + s) + 1

def font(name, size, wght=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if wght is not None:
        try:
            f.set_variation_by_axes([wght] if "Montserrat" in name or "Playfair" in name else [14, wght])
        except Exception:
            pass
    return f

def over(dst, rgb, a, x0=0, y0=0):
    """Alpha-composite rgb (h,w,3) with alpha a (h,w) onto dst at x0,y0 (clipped)."""
    h, w = a.shape
    X0, Y0 = max(x0, 0), max(y0, 0)
    X1, Y1 = min(x0 + w, dst.shape[1]), min(y0 + h, dst.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return
    sa = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0, None]
    sr = rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    d = dst[Y0:Y1, X0:X1]
    d *= (1 - sa)
    d += sr * sa

def add(dst, rgb, x0=0, y0=0):
    h, w = rgb.shape[:2]
    X0, Y0 = max(x0, 0), max(y0, 0)
    X1, Y1 = min(x0 + w, dst.shape[1]), min(y0 + h, dst.shape[0])
    if X1 <= X0 or Y1 <= Y0:
        return
    dst[Y0:Y1, X0:X1] += rgb[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]

def text_mask(text, fnt, tracking=0, pad=40):
    chars = list(text)
    widths = [fnt.getlength(c) for c in chars]
    tw = int(sum(widths) + tracking * (len(chars) - 1)) + 2 * pad
    asc, desc = fnt.getmetrics()
    th = asc + desc + 2 * pad
    im = Image.new("L", (tw, th), 0)
    d = ImageDraw.Draw(im)
    x = pad
    for c, wdt in zip(chars, widths):
        d.text((x, pad), c, font=fnt, fill=255)
        x += wdt + tracking
    m = np.asarray(im, np.float32) / 255.0
    ys, xs = np.nonzero(m > 0.01)
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, th)
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, tw)
    return m[y0:y1, x0:x1]

GOLD_STOPS = [(0.0, (255, 247, 205)), (0.30, (247, 211, 120)), (0.52, (196, 138, 44)),
              (0.70, (236, 192, 96)), (0.86, (255, 232, 160)), (1.0, (205, 150, 58))]

def gradient(n, stops):
    xs = np.linspace(0, 1, n)
    out = np.zeros((n, 3), np.float32)
    for c in range(3):
        out[:, c] = np.interp(xs, [s[0] for s in stops], [s[1][c] for s in stops])
    return out / 255.0

def gold3d(mask, depth=14):
    """Return (rgb, alpha, face_mask) for an extruded, bevelled gold glyph mask."""
    pad = depth + 30
    m = np.pad(mask, pad)
    h, w = m.shape
    rows = np.nonzero(m.max(1) > 0.5)[0]
    ty0, ty1 = rows.min(), rows.max()
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    # soft drop shadow
    sh = cv2.GaussianBlur(np.roll(m, depth + 10, 0), (0, 0), 14) * 0.65
    rgb *= 0
    a = sh.copy()
    # extrusion, back to front
    for i in range(depth, 0, -1):
        s = np.roll(np.roll(m, i, 0), i // 3, 1)
        k = i / depth
        col = np.array([0.45 - 0.25 * k, 0.27 - 0.17 * k, 0.05], np.float32)
        rgb = rgb * (1 - s[..., None]) + col * s[..., None]
        a = np.maximum(a, s)
    # face gradient
    g = gradient(max(ty1 - ty0 + 1, 2), GOLD_STOPS)
    face = np.zeros((h, w, 3), np.float32)
    face[ty0:ty1 + 1] = g[:, None, :]
    face[:ty0] = g[0]
    face[ty1 + 1:] = g[-1]
    # bevel lighting from top-left
    b = cv2.GaussianBlur(m, (0, 0), 2.2)
    gx = cv2.Sobel(b, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(b, cv2.CV_32F, 0, 1, ksize=3)
    light = (gx * 0.6 + gy * 0.8)
    light = np.clip(light * 2.2, -1, 1)
    face = face * (1 + 0.45 * light[..., None]) + 0.25 * np.clip(light, 0, 1)[..., None]
    # thin dark rim
    er = cv2.erode(m, np.ones((3, 3), np.uint8))
    rim = np.clip(m - er, 0, 1)
    face = face * (1 - 0.5 * rim[..., None]) + np.array([0.42, 0.26, 0.05]) * 0.5 * rim[..., None]
    face = np.clip(face, 0, 1.2)
    rgb = rgb * (1 - m[..., None]) + face * m[..., None]
    a = np.maximum(a, m)
    return rgb.astype(np.float32), a.astype(np.float32), m.astype(np.float32)

def rounded_mask(w, h, r):
    im = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], r * 2, fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255.0

# ---------------------------------------------------------------- static assets
def build_assets(shot_path):
    A = {}
    # background: deep burgundy radial gradient
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.45) / H) ** 2)
    t = np.clip(r / 0.75, 0, 1)[..., None]
    inner = np.array([0.36, 0.05, 0.09], np.float32)
    outer = np.array([0.05, 0.01, 0.02], np.float32)
    A["bg"] = inner * (1 - t) + outer * t
    vig = np.clip(1 - (r - 0.35) * 0.9, 0.55, 1.0)
    A["vig"] = vig[..., None].astype(np.float32)

    # card (profile screenshot) – kept 100% intact, only scaled
    shot = Image.open(shot_path).convert("RGB")
    ch = 1640
    cw = int(round(shot.width * ch / shot.height))
    shot = shot.resize((cw, ch), Image.LANCZOS)
    A["card"] = np.asarray(shot, np.float32) / 255.0
    A["cardmask"] = rounded_mask(cw, ch, 44)
    A["cw"], A["ch"] = cw, ch
    A["cx0"], A["cy0"] = (W - cw) // 2, (H - ch) // 2
    # card shadow + gold hairline
    sm = np.zeros((H, W), np.float32)
    sm[A["cy0"] + 30:A["cy0"] + ch + 30, A["cx0"]:A["cx0"] + cw] = A["cardmask"]
    A["cardshadow"] = cv2.GaussianBlur(sm, (0, 0), 34) * 0.75
    full = np.zeros((H, W), np.float32)
    full[A["cy0"]:A["cy0"] + ch, A["cx0"]:A["cx0"] + cw] = A["cardmask"]
    A["cardfull"] = full
    dil = cv2.dilate(full, np.ones((7, 7), np.uint8))
    A["cardrim"] = cv2.GaussianBlur(np.clip(dil - full, 0, 1), (0, 0), 2.0)
    A["cardglow"] = cv2.GaussianBlur(dil, (0, 0), 40)

    # "100 followers" stat box on the card (screenshot is 900x2000-equivalent)
    s = cw / 900.0
    A["statbox"] = (A["cx0"] + int(420 * s), A["cy0"] + int(290 * s),
                    A["cx0"] + int(596 * s), A["cy0"] + int(398 * s))

    # title: "100" + "FOLLOWERS!"
    m100 = text_mask("100", font("PlayfairDisplay.ttf", 400, 900), tracking=6)
    mfol = text_mask("FOLLOWERS!", font("PlayfairDisplay.ttf", 128, 900), tracking=8)
    A["t100"] = gold3d(m100, depth=18)
    A["tfol"] = gold3d(mfol, depth=9)

    # final message
    A["m1"] = gold3d(text_mask("100 FOLLOWERS", font("PlayfairDisplay.ttf", 86, 800), tracking=3), depth=6)
    A["m2"] = text_mask("100 BEGINNINGS.", font("PlayfairDisplay-Italic.ttf", 96, 600), tracking=2)
    A["m3a"] = text_mask("THANK YOU FOR BEING PART", font("Montserrat.ttf", 46, 600), tracking=5)
    A["m3b"] = text_mask("OF MY JOURNEY!", font("Montserrat.ttf", 46, 600), tracking=5)
    A["handle"] = text_mask("@jyo.analyst0.1", font("Montserrat.ttf", 34, 500), tracking=3)
    A["kicker"] = text_mask("A LITTLE MILESTONE", font("Montserrat.ttf", 30, 600), tracking=10)
    A["heart"] = heart_sprite(78)
    return A

def heart_sprite(size):
    ss = 4
    S = size * ss
    im = Image.new("L", (S, S), 0)
    pts = []
    for k in range(400):
        tt = 2 * math.pi * k / 400
        x = 16 * math.sin(tt) ** 3
        y = 13 * math.cos(tt) - 5 * math.cos(2 * tt) - 2 * math.cos(3 * tt) - math.cos(4 * tt)
        pts.append((S / 2 + x * S / 36, S * 0.45 - y * S / 36))
    ImageDraw.Draw(im).polygon(pts, fill=255)
    m = np.asarray(im.resize((size, size), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    col = np.stack([0.93 - 0.25 * yy, 0.10 + 0.02 * yy, 0.18 - 0.05 * yy], -1)
    hl = np.exp(-(((xx - 0.32) / 0.12) ** 2 + ((yy - 0.28) / 0.08) ** 2))
    col = col + 0.55 * hl[..., None]
    return np.clip(col, 0, 1).astype(np.float32), m

# ---------------------------------------------------------------- ribbon
RW = 118  # ribbon width
BOW_INNER = [0.30, 0.18, 0.04]  # colour inside the bow loops

def satin(u, v, phase):
    """Satin shading. u in [-1,1] across, v along (px). Returns rgb."""
    fold = 0.38 * np.sin(v * 0.010 + phase) + 0.12 * np.sin(v * 0.027 - phase * 1.7)
    shade = 0.50 + 0.50 * np.cos((u - fold) * math.pi * 0.85)
    crease = 0.86 + 0.14 * np.sin(v * 0.021 + phase * 1.3)
    spec = np.exp(-(((u - fold - 0.22) / 0.13) ** 2)) * (0.55 + 0.25 * np.sin(v * 0.013 + phase))
    edge = np.clip((np.abs(u) - 0.84) / 0.16, 0, 1)
    base = np.stack([0.42 + 0.55 * shade, 0.26 + 0.48 * shade, 0.05 + 0.20 * shade], -1)
    base *= (crease * (1 - 0.55 * edge))[..., None]
    sel = np.exp(-(((np.abs(u) - 0.90) / 0.03) ** 2))[..., None]  # selvedge sheen
    rgb = base + spec[..., None] * np.array([1.0, 0.93, 0.75]) * 0.60 + sel * np.array([0.30, 0.22, 0.08])
    return np.clip(rgb, 0, 1)

def ribbon_piece(layer_rgb, layer_a, axis, fixed, free, center, t, p, sign, phase):
    """Draw one half-ribbon from the card edge `fixed` to its free end `free`.
    axis 'v': runs along y at x=center; axis 'h': runs along x at y=center."""
    lo, hi = sorted((fixed, free))
    lo, hi = int(lo) - 30, int(hi) + 30
    if hi - lo < 4:
        return
    span = abs(free - fixed) + 1e-3
    amp = 34 * math.sin(math.pi * clamp(p)) + 3
    half = RW / 2
    box = int(half + amp + 8)
    s = np.arange(lo, hi, dtype=np.float32)                   # along
    q = np.arange(int(center) - box, int(center) + box, dtype=np.float32)  # across
    S, Q = np.meshgrid(s, q, indexing="ij")
    wgt = np.clip(np.abs(S - fixed) / span, 0, 1) ** 1.6
    disp = amp * wgt * np.sin((S - fixed) * 0.022 - t * 7.5 + phase)
    twist = 1 - 0.28 * wgt * (0.5 + 0.5 * np.sin((S - fixed) * 0.017 - t * 6 + phase)) * clamp(p * 3)
    u = (Q - center - disp) / (half * twist)
    v = S + sign * p * 520  # texture slides as it's pulled
    a = np.clip((1 - np.abs(u)) * half * 0.9, 0, 1)
    # angled cut at the free end, ribbon only between fixed and free
    cut = (free - S) * (-sign) + 16 * u * (1 if sign > 0 else -1)
    a *= np.clip(cut + 1.0, 0, 1) if p > 0 else 1
    rgb = satin(u, v, phase + t * 0.6)
    rgb *= (0.75 + 0.25 * twist)[..., None]
    if axis == "v":
        y0, x0 = lo, int(center) - box
        over(layer_rgb, rgb, a, x0, y0)
        sub = layer_a[max(y0, 0):y0 + a.shape[0], max(x0, 0):x0 + a.shape[1]]
        aa = a[max(-y0, 0):max(-y0, 0) + sub.shape[0], max(-x0, 0):max(-x0, 0) + sub.shape[1]]
        np.maximum(sub, aa, out=sub)
    else:
        rgbT, aT = rgb.transpose(1, 0, 2), a.T
        y0, x0 = int(center) - box, lo
        over(layer_rgb, rgbT, aT, x0, y0)
        sub = layer_a[max(y0, 0):y0 + aT.shape[0], max(x0, 0):x0 + aT.shape[1]]
        aa = aT[max(-y0, 0):max(-y0, 0) + sub.shape[0], max(-x0, 0):max(-x0, 0) + sub.shape[1]]
        np.maximum(sub, aa, out=sub)

def draw_shape(layer_rgb, layer_a, pts_local, M, shade_fn, alpha=1.0):
    """Fill polygon (local coords) transformed by 2x3 M, shaded by shade_fn(lx, ly)."""
    pts = (np.c_[pts_local, np.ones(len(pts_local))] @ M.T)
    x0, y0 = np.floor(pts.min(0)).astype(int) - 2
    x1, y1 = np.ceil(pts.max(0)).astype(int) + 2
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    ss = 3
    mk = np.zeros((h * ss, w * ss), np.uint8)
    cv2.fillPoly(mk, [np.round((pts - [x0, y0]) * ss).astype(np.int32)], 255, cv2.LINE_AA)
    m = cv2.resize(mk, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * alpha
    Minv = cv2.invertAffineTransform(M)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    lx = Minv[0, 0] * xx + Minv[0, 1] * yy + Minv[0, 2]
    ly = Minv[1, 0] * xx + Minv[1, 1] * yy + Minv[1, 2]
    over(layer_rgb, shade_fn(lx, ly), m, x0, y0)
    sub = layer_a[max(y0, 0):y1, max(x0, 0):x1]
    np.maximum(sub, m[max(-y0, 0):max(-y0, 0) + sub.shape[0], max(-x0, 0):max(-x0, 0) + sub.shape[1]], out=sub)

def affine(cx, cy, ang, sc):
    c, s = math.cos(ang) * sc, math.sin(ang) * sc
    return np.array([[c, -s, cx], [s, c, cy]], np.float32)

def loop_pts(L, Hh):
    ss = np.linspace(0, 2 * math.pi, 120)
    x = L * 0.5 * (1 - np.cos(ss))
    y = Hh * 0.5 * np.sin(ss) * (0.45 + 0.55 * (1 - np.cos(ss)) / 2)
    return np.c_[x, y]

def draw_bow(lr, la, cx, cy, p, t):
    """Bow at (cx,cy). p=0 tied, p=1 fully untied (gone)."""
    if p >= 1:
        return
    fade = 1 - ease_io(seg(p, 0.35, 0.75))
    shrink = 1 - 0.75 * ease_io(seg(p, 0.0, 0.7))
    breathe = 1 + 0.015 * math.sin(t * 3)
    L, Hh = 190 * shrink * breathe, 150 * shrink
    outer = loop_pts(L, Hh)
    inner = loop_pts(L * 0.55, Hh * 0.5) + [L * 0.36, 0]

    def loop_shade(lx, ly):
        u = np.clip(ly / (Hh * 0.55 + 1e-3), -1.2, 1.2)
        return satin(u, lx * 1.3, 1.1)

    def inner_shade(lx, ly):
        g = np.clip(lx / (L + 1e-3), 0, 1)[..., None]
        return np.array(BOW_INNER) * (0.6 + 0.6 * g)

    # tails
    for side in (-1, 1):
        ang = math.radians(90 + side * 32) + side * 0.6 * ease_io(seg(p, 0, 0.6))
        tl = 150 * (1 - 0.5 * ease_io(seg(p, 0, 0.6)))
        tw = RW * 0.42
        tail = np.array([[0, -tw], [tl, -tw * 1.08], [tl - 24, 0], [tl, tw * 1.08], [0, tw]])
        M = affine(cx, cy, ang + 0.05 * math.sin(t * 2.2 + side), 1)
        draw_shape(lr, la, tail, M, lambda lx, ly: satin(ly / (tw + 1e-3), lx * 1.5, 2.3), fade)
    # loops
    for side in (-1, 1):
        ang = (0 if side > 0 else math.pi) + side * (-0.22 + 0.9 * ease_io(seg(p, 0, 0.7)))
        M = affine(cx, cy, ang, 1)
        draw_shape(lr, la, outer, M, loop_shade, fade)
        draw_shape(lr, la, inner, M, inner_shade, fade * 0.95)
    # knot
    kw, kh = 70 * (0.6 + 0.4 * shrink), 78 * (0.6 + 0.4 * shrink)
    knot = np.array([[math.cos(a) * kw / 2 * (1 + 0.1 * math.cos(2 * a)), math.sin(a) * kh / 2]
                     for a in np.linspace(0, 2 * math.pi, 60)])
    draw_shape(lr, la, knot, affine(cx, cy, 0.0, 1),
               lambda lx, ly: satin(lx / (kw / 2 + 1e-3), ly * 2.0, 0.4) * 1.05, fade)

# ---------------------------------------------------------------- particles
rng = np.random.default_rng(100)
NB = 26
BOKEH = dict(x=rng.uniform(0, W, NB), y=rng.uniform(0, H, NB), r=rng.uniform(10, 46, NB),
             vy=rng.uniform(-18, -6, NB), a=rng.uniform(0.04, 0.14, NB), ph=rng.uniform(0, 6.28, NB))

NC = 165
T_BURST = 3.05
CONF = dict(
    x0=np.r_[rng.normal(540, 60, 120), rng.uniform(0, W, 45)],
    y0=np.r_[rng.normal(1150, 40, 120), rng.uniform(-300, -20, 45)],
    vx=np.r_[rng.normal(0, 520, 120), rng.normal(0, 30, 45)],
    vy=np.r_[rng.uniform(-1500, -700, 120), rng.uniform(60, 180, 45)],
    t0=np.r_[T_BURST + rng.uniform(0, 0.12, 120), T_BURST + 0.2 + rng.uniform(0, 3.5, 45)],
    w=rng.uniform(9, 17, NC), h=rng.uniform(16, 30, NC),
    spin=rng.uniform(4, 11, NC), rot=rng.uniform(0, 6.28, NC), sway=rng.uniform(20, 60, NC),
    col=rng.integers(0, 6, NC),
)
CONF_COLS = np.array([(0.96, 0.80, 0.42), (1.0, 0.92, 0.70), (0.80, 0.12, 0.20),
                      (1.0, 0.97, 0.92), (0.95, 0.66, 0.70), (0.85, 0.62, 0.25)], np.float32)

NS = 46
SPARK = dict(x=rng.uniform(80, W - 80, NS), y=rng.uniform(120, H - 120, NS),
             s=rng.uniform(10, 30, NS), f=rng.uniform(1.5, 3.5, NS), ph=rng.uniform(0, 6.28, NS))

def star(size):
    s = int(size * 2.4) | 1
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) - s // 2
    r = np.sqrt(xx ** 2 + yy ** 2) + 1e-3
    arms = np.exp(-np.abs(xx) / (size * 0.06)) * np.exp(-np.abs(yy) / (size * 0.45)) + \
           np.exp(-np.abs(yy) / (size * 0.06)) * np.exp(-np.abs(xx) / (size * 0.45))
    core = np.exp(-(r / (size * 0.12)) ** 2) + 0.35 * np.exp(-(r / (size * 0.4)) ** 2)
    return np.clip(arms + core, 0, 1.5)

STAR_CACHE = {}

def draw_sparkle(fr, x, y, size, k, col=(1.0, 0.86, 0.52)):
    key = int(size)
    if key < 3 or k <= 0.01:
        return
    if key not in STAR_CACHE:
        STAR_CACHE[key] = star(key)
    st = STAR_CACHE[key]
    add(fr, st[..., None] * np.array(col, np.float32) * k, int(x) - st.shape[1] // 2, int(y) - st.shape[0] // 2)

# ---------------------------------------------------------------- frame
A = None

def init(path):
    global A
    A = build_assets(path)

def place_sprite(fr, spr, cx, cy, scale, alpha, tint=None, shine=None):
    rgb, a = spr[0], spr[1]
    if scale <= 0.01 or alpha <= 0.005:
        return
    if abs(scale - 1) > 1e-3:
        nw, nh = max(int(a.shape[1] * scale), 1), max(int(a.shape[0] * scale), 1)
        rgb = cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        a = cv2.resize(a, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
        face = cv2.resize(spr[2], (nw, nh)) if len(spr) > 2 else None
    else:
        face = spr[2] if len(spr) > 2 else None
    rgb = rgb.copy()
    if shine is not None and face is not None:
        h, w = a.shape
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        band = np.exp(-(((xx + yy * 0.5) - shine * (w + h)) / (w * 0.06)) ** 2)
        rgb += (band * face)[..., None] * np.array([1.0, 0.95, 0.8]) * 0.9
    over(fr, np.clip(rgb, 0, 1.3), np.clip(a * alpha, 0, 1), int(cx - a.shape[1] / 2), int(cy - a.shape[0] / 2))

def mask_sprite(m, col):
    return (np.ones(m.shape + (3,), np.float32) * np.array(col, np.float32), m)

def render(i):
    t = i / FPS
    fr = A["bg"].copy()
    # bokeh
    bk = np.zeros((H // 4, W // 4, 3), np.float32)
    B = BOKEH
    for j in range(NB):
        y = (B["y"][j] + B["vy"][j] * t) % (H + 100) - 50
        x = B["x"][j] + 14 * math.sin(t * 0.7 + B["ph"][j])
        a = B["a"][j] * (0.7 + 0.3 * math.sin(t * 1.3 + B["ph"][j]))
        cv2.circle(bk, (int(x / 4), int(y / 4)), int(B["r"][j] / 4), (a, a * 0.75, a * 0.35), -1, cv2.LINE_AA)
    bk = cv2.GaussianBlur(bk, (0, 0), 2.5)
    fr += cv2.resize(bk, (W, H), interpolation=cv2.INTER_LINEAR)

    cw, ch, cx0, cy0 = A["cw"], A["ch"], A["cx0"], A["cy0"]
    cxm, cym = W / 2, cy0 + ch * 0.47           # ribbon cross point
    pu = ease_io(seg(t, 1.25, 3.25))              # untie progress
    # card shadow + glow
    fr *= (1 - A["cardshadow"][..., None])
    glow = 0.10 + 0.35 * math.exp(-((t - 2.6) / 0.7) ** 2)
    fr += A["cardglow"][..., None] * np.array([0.9, 0.62, 0.25], np.float32) * glow
    card = A["card"] * (0.80 + 0.20 * ease_io(seg(t, 1.6, 3.0)))
    over(fr, card, A["cardmask"], cx0, cy0)
    # gold hairline rim
    fr += A["cardrim"][..., None] * np.array([1.0, 0.80, 0.42], np.float32) * 0.9

    # ribbon layer
    if pu < 1:
        lr = np.zeros((H, W, 3), np.float32)
        la = np.zeros((H, W), np.float32)
        top, bot, lft, rgt = cy0, cy0 + ch, cx0, cx0 + cw
        # vertical halves
        ribbon_piece(lr, la, "v", top, cym - pu * (cym - top) * 1.08, cxm, t, pu, -1, 0.0)
        ribbon_piece(lr, la, "v", bot, cym + pu * (bot - cym) * 1.08, cxm, t, pu, +1, 1.7)
        # horizontal halves
        ribbon_piece(lr, la, "h", lft, cxm - pu * (cxm - lft) * 1.08, cym, t, pu, -1, 3.1)
        ribbon_piece(lr, la, "h", rgt, cxm + pu * (rgt - cxm) * 1.08, cym, t, pu, +1, 4.4)
        # clip to card (ribbon wraps behind the card edges)
        clip = A["cardfull"]
        la *= clip
        lr *= clip[..., None]
        draw_bow(lr, la, cxm, cym, pu, t)
        # shadow of the ribbon on the card
        sh = cv2.GaussianBlur(np.roll(np.roll(la, 10, 0), 6, 1), (0, 0), 9) * 0.5
        fr *= (1 - sh[..., None])
        fr *= (1 - la[..., None])
        fr += lr

    # golden highlight around "100 followers" stat
    hk = seg(t, 3.2, 3.6) * (1 - seg(t, 5.1, 5.5))
    if hk > 0:
        x0, y0, x1, y1 = A["statbox"]
        pulse = 0.75 + 0.25 * math.sin(t * 6)
        grow = ease_back(seg(t, 3.2, 3.6))
        ring = np.zeros((H, W), np.float32)
        cxr, cyr = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hh = (x1 - x0) / 2 * (0.6 + 0.4 * grow), (y1 - y0) / 2 * (0.6 + 0.4 * grow)
        pts = cv2.ellipse2Poly((0, 0), (1, 1), 0, 0, 360, 10)
        r = 22
        cv2.rectangle(ring, (int(cxr - hw + r), int(cyr - hh)), (int(cxr + hw - r), int(cyr + hh)), 1.0, 4, cv2.LINE_AA)
        ring[:] = 0
        box = np.zeros((H, W), np.uint8)
        x_a, y_a, x_b, y_b = int(cxr - hw), int(cyr - hh), int(cxr + hw), int(cyr + hh)
        for (ax, ay, bx, by) in [(x_a + r, y_a, x_b - r, y_a), (x_a + r, y_b, x_b - r, y_b), (x_a, y_a + r, x_a, y_b - r), (x_b, y_a + r, x_b, y_b - r)]:
            cv2.line(box, (ax, ay), (bx, by), 255, 4, cv2.LINE_AA)
        for (ccx, ccy, a0) in [(x_a + r, y_a + r, 180), (x_b - r, y_a + r, 270), (x_b - r, y_b - r, 0), (x_a + r, y_b - r, 90)]:
            cv2.ellipse(box, (ccx, ccy), (r, r), 0, a0, a0 + 90, 255, 4, cv2.LINE_AA)
        ring = box.astype(np.float32) / 255
        glow = cv2.GaussianBlur(ring, (0, 0), 10) * 2.5
        tint = np.zeros((H, W), np.float32)
        cv2.rectangle(tint, (x_a, y_a), (x_b, y_b), 1.0, -1)
        gold = np.array([0.93, 0.70, 0.24], np.float32)
        a_all = np.clip(ring * hk + glow * 0.45 * hk * pulse + tint * 0.10 * hk, 0, 1)
        over(fr, np.broadcast_to(gold, (H, W, 3)), a_all)
        draw_sparkle(fr, x1 + 4, y0 - 4, 34, hk * (0.6 + 0.4 * math.sin(t * 7)))
        draw_sparkle(fr, x0 - 6, y1 + 2, 24, hk * (0.6 + 0.4 * math.sin(t * 5 + 1)))

    # camera: slow push-in with a gentle drift
    sc = 1.0 + 0.045 * ease_io(t / DUR) + 0.012 * math.exp(-((t - 3.0) / 0.5) ** 2)
    ang = 0.35 * math.sin(t * 0.8)
    M = cv2.getRotationMatrix2D((W / 2, H / 2), ang, sc)
    M[1, 2] += -10 * math.sin(t * 0.6)
    fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    # opening flash of light at the bow
    fl = math.exp(-((t - 2.2) / 0.35) ** 2)
    if fl > 0.01:
        yy, xx = np.ogrid[0:H, 0:W]
        g = np.exp(-(((xx - W / 2) ** 2 + (yy - cym) ** 2) / (2 * 260.0 ** 2))).astype(np.float32)
        fr += g[..., None] * np.array([1.0, 0.85, 0.6], np.float32) * 0.35 * fl

    # kicker text before the reveal
    kk = seg(t, 0.25, 0.9) * (1 - seg(t, 1.6, 2.1))
    if kk > 0:
        place_sprite(fr, mask_sprite(A["kicker"], (1.0, 0.86, 0.6)), W / 2, 78 + 12 * (1 - ease_out(kk)), 1, kk)

    # title
    tin = seg(t, 2.85, 3.55)
    tout = seg(t, 5.05, 5.55)
    if tin > 0 and tout < 1:
        # scrim behind title over the post grid (keeps header fully clear)
        yy = np.arange(H, dtype=np.float32)
        sc_y = np.exp(-((yy - 1200) / 330) ** 2)[:, None, None]
        fr *= 1 - 0.62 * sc_y * ease_io(tin) * (1 - ease_io(tout))
        s1 = 0.55 + 0.45 * ease_back(tin) + 0.12 * ease_io(tout)
        al = ease_out(seg(t, 2.85, 3.2)) * (1 - ease_io(tout))
        shine = seg(t, 3.5, 4.4)
        place_sprite(fr, A["t100"], W / 2, 1110 - 30 * (1 - ease_out(tin)), s1, al, shine=shine)
        tin2 = seg(t, 3.1, 3.75)
        place_sprite(fr, A["tfol"], W / 2, 1355 + 40 * (1 - ease_out(tin2)), 0.9 + 0.1 * ease_back(tin2) + 0.12 * ease_io(tout),
                     ease_out(tin2) * (1 - ease_io(tout)), shine=seg(t, 3.7, 4.6))

    # confetti (behind the final message)
    if t >= T_BURST:
        draw_confetti_fast(fr, t)

    # final message
    fk = seg(t, 5.3, 6.0)
    if fk > 0:
        fr *= 1 - 0.80 * ease_io(fk)
        yy = np.arange(H, dtype=np.float32)
        panel = np.exp(-((yy - 960) / 420) ** 4)[:, None, None]
        fr += panel * np.array([0.10, 0.015, 0.03], np.float32) * ease_io(fk)

        def stag(a, b):
            return ease_out(seg(t, a, b))
        # line 1 + heart
        k1 = stag(5.45, 6.05)
        m1w = A["m1"][1].shape[1]
        hw = A["heart"][1].shape[1]
        total = m1w + hw - 20
        x_txt = W / 2 - total / 2 + m1w / 2
        y1 = 790 + 30 * (1 - k1)
        place_sprite(fr, A["m1"], x_txt, y1, 0.96 + 0.04 * k1, k1, shine=seg(t, 6.2, 7.0))
        hb = 1 + 0.08 * max(0, math.sin((t - 6.0) * 5.5)) * (t > 6.0)
        place_sprite(fr, A["heart"], x_txt + m1w / 2 + hw / 2 - 26, y1 - 4, hb * ease_back(seg(t, 5.9, 6.3)), k1)
        # divider
        kd = stag(5.8, 6.4)
        if kd > 0:
            hl = int(300 * kd)
            line = np.zeros((6, 2 * hl + 1), np.float32)
            line[2:4] = np.linspace(-1, 1, 2 * hl + 1) ** 2 * -1 + 1
            place_sprite(fr, mask_sprite(line, (0.95, 0.78, 0.42)), W / 2, 885, 1, kd)
            draw_sparkle(fr, W / 2, 887, 22, kd * (0.7 + 0.3 * math.sin(t * 6)))
        # line 2
        k2 = stag(5.95, 6.55)
        place_sprite(fr, mask_sprite(A["m2"], (1.0, 0.93, 0.84)), W / 2, 975 + 30 * (1 - k2), 1, k2)
        # line 3
        k3 = stag(6.35, 6.95)
        place_sprite(fr, mask_sprite(A["m3a"], (0.97, 0.82, 0.55)), W / 2, 1090 + 24 * (1 - k3), 1, k3)
        k4 = stag(6.5, 7.1)
        place_sprite(fr, mask_sprite(A["m3b"], (0.97, 0.82, 0.55)), W / 2, 1152 + 24 * (1 - k4), 1, k4)
        k5 = stag(6.9, 7.4)
        place_sprite(fr, mask_sprite(A["handle"], (1.0, 1.0, 1.0)), W / 2, 1290, 1, 0.75 * k5)

    S = SPARK
    gain = 0.35 + 0.65 * seg(t, 2.6, 3.4)
    for j in range(NS):
        k = max(0.0, math.sin(t * S["f"][j] + S["ph"][j])) ** 3 * gain
        draw_sparkle(fr, S["x"][j], S["y"][j], S["s"][j], k * 0.8)

    # fade in / out + vignette + subtle grain
    fr *= A["vig"]
    fr *= ease_io(seg(t, 0, 0.45))
    fr *= 1 - 0.0 * seg(t, 7.7, 8.0)
    fr = np.clip(fr, 0, 1)
    return (fr * 255 + 0.5).astype(np.uint8).tobytes()

def draw_confetti_fast(fr, t):
    lay = np.zeros((H, W, 3), np.float32)
    la = np.zeros((H, W), np.float32)
    C = CONF
    for i in range(NC):
        dt = t - C["t0"][i]
        if dt < 0:
            continue
        drag, term = 2.2, 260
        e = math.exp(-drag * dt)
        x = C["x0"][i] + C["vx"][i] / drag * (1 - e) + C["sway"][i] * math.sin(dt * 3 + i) * (1 - e * 0.9)
        y = C["y0"][i] + term * dt + (C["vy"][i] - term) / drag * (1 - e)
        if y > H + 40 or y < -60 or x < -40 or x > W + 40:
            continue
        ang = C["rot"][i] + C["spin"][i] * dt * 0.5
        flip = abs(math.cos(C["spin"][i] * dt + i))
        w2, h2 = C["w"][i] / 2 * (0.2 + 0.8 * flip), C["h"][i] / 2
        ca, sa = math.cos(ang), math.sin(ang)
        pts = np.array([[-w2, -h2], [w2, -h2], [w2, h2], [-w2, h2]]) @ np.array([[ca, sa], [-sa, ca]]) + [x, y]
        col = (CONF_COLS[C["col"][i]] * (0.6 + 0.4 * flip)).tolist()
        p = np.round(pts * 4).astype(np.int32)
        cv2.fillPoly(lay, [p], col, cv2.LINE_AA, shift=2)
        cv2.fillPoly(la, [p], 1.0, cv2.LINE_AA, shift=2)
    fr *= (1 - la[..., None])
    fr += lay

def main():
    shot, out = sys.argv[1], sys.argv[2]
    frames = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    if frames:
        with Pool(os.cpu_count(), initializer=init, initargs=(shot,)) as pool:
            for f, buf in zip(frames, pool.imap(render, frames)):
                Image.frombytes("RGB", (W, H), buf).save(f"{out}_{f:03d}.png")
        return
    from audio_100_followers import make_audio
    wav = out + ".wav"
    make_audio(wav, DUR)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", wav, "-shortest",
         "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    with Pool(os.cpu_count(), initializer=init, initargs=(shot,)) as pool:
        for n, buf in enumerate(pool.imap(render, range(N), chunksize=2)):
            ff.stdin.write(buf)
            if n % 30 == 0:
                print(f"frame {n}/{N}", flush=True)
    ff.stdin.close()
    ff.wait()
    os.remove(wav)

if __name__ == "__main__":
    main()
