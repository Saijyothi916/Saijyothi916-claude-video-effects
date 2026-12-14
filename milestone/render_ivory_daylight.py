#!/usr/bin/env python3
"""Jyo Analytics - "Our first 100 followers" grand-opening reel.

Minimal, Pinterest-style daylight flat lay: a phone with the profile lies on
ivory satin under soft window light; a champagne satin ribbon tied around it
is pulled apart from both sides (as if by hands just out of frame), the camera
pushes in on the profile and "100 followers", gold sparkle dust drifts down,
and it ends on a soft ivory thank-you card.

Usage: python3 render_ivory_daylight.py <profile_screenshot.png> <out.mp4> [frame,frame,...]
"""
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import cv2
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_100_followers as R  # noqa: E402
from render_100_followers import (clamp, seg, ease_io, ease_out, ease_back, font,  # noqa: E402
                                  over, add, text_mask, gold3d, rounded_mask, place_sprite,
                                  mask_sprite, draw_sparkle)

W, H, FPS, DUR = 1080, 1920, 30, 14.0
N = int(FPS * DUR)
TW, TH = 2200, 3700             # tabletop canvas
PCX, PCY = 1100, 1750           # phone centre on the table
T_UNTIE = (2.9, 5.0)
T_CHIME = 4.0
T_MOVE = (5.3, 6.4)
T_BURST = 6.6
T_FINAL = 10.7

# ---------------------------------------------------------------- tabletop
def satin_fabric(rng):
    s = 4
    h, w = TH // s, TW // s
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * s
    hf = np.zeros((h, w), np.float32)
    # long, stretched folds: anisotropic noise rotated to a few drape directions
    big = int(max(h, w) * 1.5)
    for ang, sl, ss_, amp in [(28, 1000, 190, 1.0), (-35, 750, 140, 0.45), (70, 1300, 260, 0.6)]:
        n = rng.standard_normal((big, big)).astype(np.float32)
        n = cv2.GaussianBlur(n, (0, 0), sigmaX=sl / s, sigmaY=ss_ / s)
        n /= n.std() + 1e-6
        M = cv2.getRotationMatrix2D((big / 2, big / 2), ang, 1.0)
        n = cv2.warpAffine(n, M, (big, big))
        oy, ox = (big - h) // 2, (big - w) // 2
        hf += amp * n[oy:oy + h, ox:ox + w]
    u = xx * math.cos(0.45) + yy * math.sin(0.45)
    hf += 0.6 * np.sin(u / 1100 * 2 * math.pi)
    hf = cv2.resize(hf, (TW, TH), interpolation=cv2.INTER_CUBIC) * 130
    gx = cv2.Sobel(hf, cv2.CV_32F, 1, 0, ksize=5) / 32
    gy = cv2.Sobel(hf, cv2.CV_32F, 0, 1, ksize=5) / 32
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    nx, ny = -gx * nz, -gy * nz
    L = np.array([-0.55, -0.55, 0.62]); L /= np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    Hv = L + np.array([0, 0, 1.0]); Hv /= np.linalg.norm(Hv)
    spec = np.clip(nx * Hv[0] + ny * Hv[1] + nz * Hv[2], 0, 1) ** 30
    sheen = np.clip(1 - nz, 0, 1) ** 0.6 * 0.25
    k = np.clip((diff - 0.2) / 0.8, 0, 1)[..., None]
    shadow = np.array([0.79, 0.74, 0.67], np.float32)
    mid = np.array([0.95, 0.92, 0.87], np.float32)
    hi = np.array([1.00, 0.98, 0.95], np.float32)
    col = np.where(k < 0.6, shadow + (mid - shadow) * (k / 0.6), mid + (hi - mid) * ((k - 0.6) / 0.4))
    col = col + spec[..., None] * np.array([1.0, 0.98, 0.94]) * 0.45 + sheen[..., None] * np.array([0.55, 0.50, 0.42])
    return np.clip(col, 0, 1.2).astype(np.float32)

def build(shot_path):
    A = {}
    rng = np.random.default_rng(3)
    table = satin_fabric(rng)

    shot = Image.open(shot_path).convert("RGB")
    sh = 1460
    sw = int(round(shot.width * sh / shot.height))
    scr = np.asarray(shot.resize((sw, sh), Image.LANCZOS), np.float32) / 255
    bz = 22
    bw, bh = sw + 2 * bz, sh + 2 * bz
    bx0, by0 = PCX - bw // 2, PCY - bh // 2
    sx0, sy0 = bx0 + bz, by0 + bz
    body = rounded_mask(bw, bh, 80)
    smask = rounded_mask(sw, sh, 60)
    # phone shadow on fabric (contact + soft)
    full_body = np.zeros((TH, TW), np.float32)
    full_body[by0:by0 + bh, bx0:bx0 + bw] = body
    shd = cv2.GaussianBlur(np.roll(np.roll(full_body, 26, 0), 14, 1), (0, 0), 38) * 0.42 + \
        cv2.GaussianBlur(np.roll(full_body, 6, 0), (0, 0), 6) * 0.35
    table *= (1 - np.clip(shd, 0, 0.85)[..., None])
    # body: dark with a rim highlight
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    frame_col = np.array([0.80, 0.70, 0.56]) * (0.85 + 0.3 * (1 - yy / bh))[..., None]
    over(table, frame_col.astype(np.float32), body, bx0, by0)
    inner = np.zeros((bh, bw), np.float32)
    inner[7:-7, 7:-7] = rounded_mask(bw - 14, bh - 14, 74)
    over(table, np.ones((bh, bw, 3), np.float32) * np.array([0.04, 0.035, 0.035], np.float32), inner, bx0, by0)
    A["scr"], A["smask"], A["sxy"], A["swh"] = scr, smask, (sx0, sy0), (sw, sh)
    A["body"] = full_body
    full_scr = np.zeros((TH, TW), np.float32)
    full_scr[sy0:sy0 + sh, sx0:sx0 + sw] = smask
    A["scrmask"] = full_scr
    # faint glass glare (static), kept light so the profile stays readable
    gy_, gx_ = np.mgrid[0:sh, 0:sw].astype(np.float32)
    glare = np.clip(1 - np.abs((gx_ * 0.9 + gy_ * 0.45) - sw * 0.55) / (sw * 0.18), 0, 1) ** 2 * 0.07
    A["glare"] = glare
    A["table"] = table
    ty, tx = np.mgrid[0:TH // 4, 0:TW // 4].astype(np.float32) * 4
    base = 0.93 + 0.14 * np.clip(1 - (tx / TW * 0.6 + ty / TH * 0.8), 0, 1)
    A["light_base"] = cv2.resize(base, (TW, TH))

    s = sw / 900.0
    A["statbox"] = (sx0 + int(420 * s), sy0 + int(290 * s), sx0 + int(596 * s), sy0 + int(398 * s))

    # text
    taupe = (0.33, 0.26, 0.20)
    A["taupe"] = taupe
    A["c1"] = text_mask("Not a business opening...", font("PlayfairDisplay-Italic.ttf", 74, 500), tracking=1)
    A["c2a"] = text_mask("It's the beginning of a", font("PlayfairDisplay-Italic.ttf", 66, 500), tracking=1)
    A["c2b"] = text_mask("beautiful community.", font("PlayfairDisplay-Italic.ttf", 66, 500), tracking=1)
    A["t100"] = gold3d(text_mask("100", font("PlayfairDisplay.ttf", 360, 800), tracking=6), depth=12)
    A["tfol"] = gold3d(text_mask("FOLLOWERS!", font("PlayfairDisplay.ttf", 112, 800), tracking=10), depth=7)
    A["thx1"] = text_mask("Thank you for growing with", font("PlayfairDisplay-Italic.ttf", 58, 500), tracking=1)
    A["thx2"] = text_mask("Jyo Analytics", font("GreatVibes-Regular.ttf", 120), tracking=0)
    A["e1"] = text_mask("100 of you.", font("PlayfairDisplay-Italic.ttf", 112, 500), tracking=1)
    A["e2"] = text_mask("One growing community.", font("PlayfairDisplay.ttf", 64, 500), tracking=2)
    A["e3"] = text_mask("MANY MORE STORIES TO SHARE", font("Montserrat.ttf", 36, 500), tracking=7)
    A["brand"] = text_mask("JYO  ANALYTICS", font("Montserrat.ttf", 30, 600), tracking=14)
    A["handle"] = text_mask("@jyo.analyst0.1", font("Montserrat.ttf", 32, 500), tracking=2)
    A["wheart"] = white_heart(84)
    A["wheart_s"] = white_heart(58)
    A["dust"] = dict(x=rng.uniform(0, W, 90), y0=rng.uniform(-200, H, 90), v=rng.uniform(35, 90, 90),
                     s=rng.uniform(2.0, 5.0, 90), f=rng.uniform(1.5, 4, 90), ph=rng.uniform(0, 6.3, 90),
                     sw=rng.uniform(10, 40, 90))
    A["grain"] = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.5) / H) ** 2 * 0.8)
    A["vig"] = np.clip(1.12 - r * 0.6, 0.78, 1)[..., None].astype(np.float32)
    return A

def white_heart(size):
    """White heart (the 🤍 emoji) with a soft taupe outline so it reads on ivory."""
    rgb, m = R.heart_sprite(size)
    er = cv2.erode(m, np.ones((5, 5), np.uint8))
    edge = np.clip(m - er, 0, 1)
    yy = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    fill = np.ones((size, size, 3), np.float32) * (0.99 - 0.06 * yy)[..., None]
    col = fill * (1 - edge[..., None]) + np.array([0.55, 0.43, 0.30], np.float32) * edge[..., None]
    return col.astype(np.float32), m


def cam_params(t):
    wide = dict(lx=PCX, ly=PCY - 70, sc=0.60 + 0.05 * ease_io(t / 4.2), rot=-7 + 2.0 * ease_io(t / 4.2),
                tilt=30, scx=540, scy=1080)
    k = ease_io(seg(t, *T_MOVE))
    tt = max(0.0, t - T_MOVE[1])
    close = dict(lx=PCX, ly=PCY + 10, sc=1.03 + 0.025 * ease_io(tt / 5.5), rot=-2.2 + 0.6 * math.sin(tt * 0.5),
                 tilt=11, scx=540, scy=975)
    p = {kk: wide[kk] * (1 - k) + close[kk] * k for kk in wide}
    # gentle handheld breathing
    p["scx"] += 4 * math.sin(t * 0.9)
    p["scy"] += 5 * math.sin(t * 0.7 + 1)
    return p

def homography(p):
    D = 2600.0
    th = math.radians(p["tilt"])
    r = math.radians(p["rot"])
    src, dst = [], []
    for (x, y) in [(0, 0), (TW, 0), (TW, TH), (0, TH)]:
        dx, dy = x - p["lx"], y - p["ly"]
        rx = dx * math.cos(r) - dy * math.sin(r)
        ry = dx * math.sin(r) + dy * math.cos(r)
        Y, Z = ry * math.cos(th), ry * math.sin(th)
        f = p["sc"] * D / (D + Z)
        src.append((x, y))
        dst.append((p["scx"] + rx * f, p["scy"] + Y * f))
    return cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))

def proj(Hm, x, y):
    v = Hm @ np.array([x, y, 1.0])
    return v[0] / v[2], v[1] / v[2]

# ---------------------------------------------------------------- frame
A = None

def init(path):
    global A
    A = build(path)

def champagne_satin(u, v, phase):
    """Champagne / pastel-gold satin shading for the ribbon."""
    fold = 0.38 * np.sin(v * 0.010 + phase) + 0.12 * np.sin(v * 0.027 - phase * 1.7)
    shade = 0.50 + 0.50 * np.cos((u - fold) * math.pi * 0.85)
    crease = 0.90 + 0.10 * np.sin(v * 0.021 + phase * 1.3)
    spec = np.exp(-(((u - fold - 0.22) / 0.14) ** 2)) * (0.50 + 0.20 * np.sin(v * 0.013 + phase))
    edge = np.clip((np.abs(u) - 0.86) / 0.14, 0, 1)
    base = np.stack([0.66 + 0.30 * shade, 0.55 + 0.31 * shade, 0.40 + 0.30 * shade], -1)
    base *= (crease * (1 - 0.30 * edge))[..., None]
    sel = np.exp(-(((np.abs(u) - 0.90) / 0.03) ** 2))[..., None]
    rgb = base + spec[..., None] * np.array([1.0, 0.97, 0.90]) * 0.45 + sel * np.array([0.10, 0.08, 0.05])
    return np.clip(rgb, 0, 1)


R.satin = champagne_satin
R.BOW_INNER = [0.52, 0.42, 0.30]


def cam_ivory(t):
    wide = dict(lx=PCX, ly=PCY - 60, sc=0.63, rot=-4.5, tilt=26, scx=540, scy=1090)  # static opening shot
    k = ease_io(seg(t, *T_MOVE))
    tt = max(0.0, t - T_MOVE[1])
    close = dict(lx=PCX, ly=PCY + 10, sc=1.03 + 0.03 * ease_io(tt / 7.5), rot=-2.0 + 0.5 * math.sin(tt * 0.45),
                 tilt=10, scx=540, scy=975)
    p = {kk: wide[kk] * (1 - k) + close[kk] * k for kk in wide}
    # gentle drift only once the camera is in close
    p["scx"] += 3 * math.sin(t * 0.8) * k
    p["scy"] += 4 * math.sin(t * 0.6 + 1) * k
    return p


def gobo(t):
    """Window-light multiplier on the table: two soft diagonal mullion shadows drifting slowly."""
    s = 8
    h, w = TH // s, TW // s
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * s
    u = xx * math.cos(0.62) + yy * math.sin(0.62) + 40 * t
    pane = 1100.0
    ph = (u % pane) / pane
    bar = np.exp(-((ph - 0.5) / 0.045) ** 2)
    v = -xx * math.sin(0.62) + yy * math.cos(0.62)
    bar2 = np.exp(-(((v + 300) % 1500) / 1500 - 0.5) ** 2 / 0.03 ** 2)
    m = 1 - 0.16 * np.clip(bar + 0.7 * bar2, 0, 1)
    m = cv2.GaussianBlur(m, (0, 0), 3)
    return cv2.resize(m, (TW, TH), interpolation=cv2.INTER_LINEAR)


def text(fr, m, cx, cy, col, alpha, shadow=0.0):
    if alpha <= 0.005:
        return
    if shadow > 0:
        sh = cv2.GaussianBlur(m, (0, 0), 7)
        place_sprite(fr, mask_sprite(sh, (0.0, 0.0, 0.0)), cx, cy + 3, 1, alpha * shadow)
    place_sprite(fr, mask_sprite(m, col), cx, cy, 1, alpha)


def render(i):
    t = i / FPS
    tab = A["table"].copy()
    sx0, sy0 = A["sxy"]
    sw, sh = A["swh"]
    pu = ease_io(seg(t, *T_UNTIE))

    # daylight on the satin (screen is emissive: it gets only a trace of it)
    light = A["light_base"] * gobo(t)
    tab *= light[..., None]
    scr = A["scr"] * (0.90 + 0.10 * ease_io(seg(t, 3.5, 5.0))) + A["glare"][..., None]
    over(tab, scr, A["smask"], sx0, sy0)

    # champagne ring around "100 followers"
    hk = seg(t, 6.9, 7.3) * (1 - seg(t, 10.3, 10.8))
    if hk > 0:
        x0, y0, x1, y1 = A["statbox"]
        grow = ease_back(seg(t, 6.9, 7.3))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hh = (x1 - x0) / 2 * (0.6 + 0.4 * grow), (y1 - y0) / 2 * (0.6 + 0.4 * grow)
        pad = 60
        bx0, by0 = int(cx - hw) - pad, int(cy - hh) - pad
        bw, bh = int(2 * hw) + 2 * pad, int(2 * hh) + 2 * pad
        box = np.zeros((bh, bw), np.uint8)
        cv2.rectangle(box, (pad, pad), (bw - pad, bh - pad), 255, 4, cv2.LINE_AA)
        ring = cv2.GaussianBlur(box.astype(np.float32) / 255, (0, 0), 0.8)
        glow = cv2.GaussianBlur(ring, (0, 0), 9) * 2.2
        pulse = 0.8 + 0.2 * math.sin(t * 5)
        a_all = np.clip(ring * hk + glow * 0.35 * hk * pulse, 0, 1)
        over(tab, np.broadcast_to(np.array([0.86, 0.68, 0.36], np.float32), (bh, bw, 3)), a_all, bx0, by0)

    # ribbon: pulled apart to both sides, off the edges of the frame
    if pu < 1:
        lr = np.zeros((TH, TW, 3), np.float32)
        la = np.zeros((TH, TW), np.float32)
        body = A["body"]
        rows = np.nonzero(body.max(1) > 0.5)[0]
        bt, bb = int(rows.min()), int(rows.max())
        cxm, cym = PCX, PCY + 70
        R.ribbon_piece(lr, la, "v", bt, cym - pu * (cym - bt) * 1.08, cxm, t, pu, -1, 0.0)
        R.ribbon_piece(lr, la, "v", bb, cym + pu * (bb - cym) * 1.08, cxm, t, pu, +1, 1.7)
        lr *= body[..., None]
        la *= body
        R.ribbon_piece(lr, la, "h", 0, cxm - pu * cxm * 1.02, cym, t, pu, -1, 3.1)
        R.ribbon_piece(lr, la, "h", TW, cxm + pu * (TW - cxm) * 1.02, cym, t, pu, +1, 4.4)
        R.draw_bow(lr, la, cxm, cym, pu, t)
        y0, y1 = cym - 420, cym + 420
        sub = la[y0:y1]
        shd = cv2.GaussianBlur(np.roll(np.roll(sub, 14, 0), 9, 1), (0, 0), 12) * 0.32
        tab[y0:y1] *= (1 - shd[..., None])
        lr *= light[..., None]
        tab *= (1 - la[..., None])
        tab += lr

    # camera
    p = cam_ivory(t)
    Hm = homography(p)
    fr = cv2.warpPerspective(tab, Hm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    sm = cv2.warpPerspective(A["scrmask"], Hm, (W, H), flags=cv2.INTER_LINEAR)

    # shallow depth of field
    pcx, pcy = proj(Hm, PCX, PCY)
    yy, xx = np.ogrid[0:H, 0:W]
    focus = p["sc"] * 820
    d = np.sqrt(((xx - pcx) / 0.5) ** 2 + (yy - pcy) ** 2)
    bm = np.clip((d - focus) / (focus * 0.7), 0, 1).astype(np.float32)
    small = cv2.resize(fr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    blur = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4.0), (W, H), interpolation=cv2.INTER_LINEAR)
    fr = fr * (1 - bm[..., None]) + blur * bm[..., None]

    # soft, airy grade: warm-neutral, lifted blacks, gentle contrast (lighter on the screen)
    pre = fr.copy()
    g = fr * np.array([1.03, 1.0, 0.95], np.float32)
    g = 0.035 + g * 0.97
    g = g / (1 + 0.10 * g) * 1.08
    fr = g * (1 - 0.6 * sm[..., None]) + pre * 0.6 * sm[..., None]

    # soft glow as the ribbon opens
    fl = math.exp(-((t - T_CHIME) / 0.4) ** 2)
    if fl > 0.01:
        bx, by = proj(Hm, PCX, PCY + 70)
        gl = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2 * 260.0 ** 2))).astype(np.float32)
        fr += gl[..., None] * np.array([1.0, 0.92, 0.75], np.float32) * 0.22 * fl

    taupe = A["taupe"]
    # caption 1
    k = ease_out(seg(t, 0.7, 1.5)) * (1 - ease_io(seg(t, 3.0, 3.5)))
    text(fr, A["c1"], W / 2, 210 + 16 * (1 - ease_out(seg(t, 0.7, 1.5))), taupe, k)
    # caption 2 (while the ribbon opens)
    k2 = ease_out(seg(t, 3.5, 4.3)) * (1 - ease_io(seg(t, 5.6, 6.1)))
    k3 = ease_out(seg(t, 3.8, 4.6)) * (1 - ease_io(seg(t, 5.6, 6.1)))
    text(fr, A["c2a"], W / 2, 190 + 14 * (1 - k2), taupe, k2)
    text(fr, A["c2b"], W / 2, 275 + 14 * (1 - k3), taupe, k3)

    # title: 100 FOLLOWERS! 🤍 over the post grid
    tin, tout = seg(t, 6.6, 7.3), seg(t, 10.3, 10.85)
    if tin > 0 and tout < 1:
        ys = np.arange(H, dtype=np.float32)
        scy = np.exp(-((ys - 1330) / 430) ** 2)[:, None, None]
        fr *= 1 - 0.62 * scy * ease_io(tin) * (1 - ease_io(tout))
        a1 = ease_out(seg(t, 6.6, 7.0)) * (1 - ease_io(tout))
        place_sprite(fr, A["t100"], W / 2, 1080 - 26 * (1 - ease_out(tin)), 0.6 + 0.4 * ease_back(tin), a1,
                     shine=seg(t, 7.3, 8.2))
        t2 = seg(t, 6.85, 7.5)
        a2 = ease_out(t2) * (1 - ease_io(tout))
        fw = A["tfol"][1].shape[1]
        hwid = A["wheart"][1].shape[1]
        cxf = W / 2 - hwid / 2 + 6
        place_sprite(fr, A["tfol"], cxf, 1300 + 30 * (1 - ease_out(t2)), 1, a2, shine=seg(t, 7.5, 8.4))
        hb = 1 + 0.07 * max(0, math.sin((t - 7.8) * 5)) * (t > 7.8)
        place_sprite(fr, A["wheart"], cxf + fw / 2 + hwid / 2 - 30, 1292, hb * ease_back(seg(t, 7.3, 7.7)),
                     a2)
        kt = ease_out(seg(t, 8.4, 9.1)) * (1 - ease_io(tout))
        text(fr, A["thx1"], W / 2, 1440 + 16 * (1 - kt), (1.0, 0.98, 0.94), kt, shadow=0.55)
        kt2 = ease_out(seg(t, 8.7, 9.4)) * (1 - ease_io(tout))
        text(fr, A["thx2"], W / 2, 1540 + 16 * (1 - kt2), (0.99, 0.90, 0.68), kt2, shadow=0.8)

    # gold sparkle dust drifting down (after the reveal)
    D = A["dust"]
    dg = seg(t, 3.9, 4.8) * (1 - 0.6 * seg(t, 10.7, 11.4))
    if dg > 0:
        for j in range(len(D["x"])):
            y = (D["y0"][j] + D["v"][j] * t) % (H + 200) - 100
            x = D["x"][j] + D["sw"][j] * math.sin(t * 0.8 + D["ph"][j])
            tw = 0.35 + 0.65 * max(0.0, math.sin(t * D["f"][j] + D["ph"][j])) ** 2
            r = D["s"][j]
            draw_sparkle(fr, x, y, int(8 + r * 3), dg * tw * 0.55, col=(1.0, 0.84, 0.55))
    # a burst of star glints when the title lands
    S = R.SPARK
    gain = 0.2 + 0.8 * seg(t, 6.6, 7.2) * (1 - seg(t, 10.5, 11.0))
    for j in range(R.NS):
        kk = max(0.0, math.sin(t * S["f"][j] + S["ph"][j])) ** 4 * gain
        draw_sparkle(fr, S["x"][j], S["y"][j], S["s"][j], kk * 0.5, col=(1.0, 0.86, 0.6))

    # end card: soft ivory veil over the scene + closing words
    fk = seg(t, T_FINAL, T_FINAL + 0.9)
    if fk > 0:
        e = ease_io(fk)
        ivory = np.array([0.965, 0.945, 0.91], np.float32)
        fr = fr * (1 - 0.9 * e) + ivory * 0.9 * e

        def st(a, b):
            return ease_out(seg(t, a, b))
        k1 = st(11.0, 11.7)
        text(fr, A["e1"], W / 2, 760 + 20 * (1 - k1), taupe, k1)
        k2 = st(11.5, 12.2)
        text(fr, A["e2"], W / 2, 890 + 18 * (1 - k2), taupe, k2)
        kd = st(11.9, 12.5)
        if kd > 0:
            hl = int(150 * kd)
            line = np.zeros((4, 2 * hl + 1), np.float32)
            line[1:3] = 1 - np.linspace(-1, 1, 2 * hl + 1) ** 2
            place_sprite(fr, mask_sprite(line, (0.78, 0.64, 0.40)), W / 2, 975, 1, kd)
        k3 = st(12.1, 12.8)
        e3w = A["e3"].shape[1]
        hs = A["wheart_s"][1].shape[1]
        cx3 = W / 2 - hs / 2
        text(fr, A["e3"], cx3, 1055 + 16 * (1 - k3), taupe, k3)
        place_sprite(fr, A["wheart_s"], cx3 + e3w / 2 + hs / 2 - 18, 1052 + 16 * (1 - k3),
                     ease_back(seg(t, 12.6, 13.0)), k3)
        k4 = st(12.6, 13.2)
        text(fr, A["brand"], W / 2, 1300, (0.58, 0.44, 0.24), k4)
        text(fr, A["handle"], W / 2, 1352, (0.50, 0.42, 0.34), 0.85 * k4)

    # vignette, fine grain, fade in from ivory, soft fade out
    fr *= A["vig"]
    gr = cv2.resize(A["grain"][i % len(A["grain"])], (W, H), interpolation=cv2.INTER_NEAREST)
    fr += gr[..., None] * 0.012
    fin = ease_io(seg(t, 0, 0.9))
    ivory = np.array([0.965, 0.945, 0.91], np.float32)
    fr = fr * fin + ivory * (1 - fin)
    fr = np.clip(fr, 0, 1)
    return (fr * 255 + 0.5).astype(np.uint8).tobytes()


def shadow_text(fr, m, cx, cy, col, alpha):
    sh = cv2.GaussianBlur(m, (0, 0), 6)
    place_sprite(fr, mask_sprite(sh, (0.05, 0.02, 0.02)), cx + 2, cy + 4, 1, alpha * 0.75)
    place_sprite(fr, mask_sprite(m, col), cx, cy, 1, alpha)

# ---------------------------------------------------------------- main
def main():
    shot, out = sys.argv[1], sys.argv[2]
    frames = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    if frames:
        with Pool(os.cpu_count(), initializer=init, initargs=(shot,)) as pool:
            for f, buf in zip(frames, pool.imap(render, frames)):
                Image.frombytes("RGB", (W, H), buf).save(f"{out}_{f:03d}.png")
        return
    from audio_ivory import make_audio
    wav = out + ".wav"
    make_audio(wav, DUR, chime=T_CHIME, untie=T_UNTIE, move=T_MOVE, burst=T_BURST, final=T_FINAL)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-i", wav, "-shortest", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
         "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE)
    with Pool(os.cpu_count(), initializer=init, initargs=(shot,)) as pool:
        for n, buf in enumerate(pool.imap(render, range(N), chunksize=2)):
            ff.stdin.write(buf)
            if n % 60 == 0:
                print(f"frame {n}/{N}", flush=True)
    ff.stdin.close()
    ff.wait()
    os.remove(wav)

if __name__ == "__main__":
    main()
