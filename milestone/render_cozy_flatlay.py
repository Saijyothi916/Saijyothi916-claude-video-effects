#!/usr/bin/env python3
"""Cozy candle-lit flat-lay version of the 100 followers reel.

A phone showing the profile screenshot lies on pink satin next to a candle;
a gold satin ribbon tied around it unties, the camera pushes in, golden
"100 FOLLOWERS!" and confetti, then a dim, warm thank-you end card.

Usage: python3 render_cozy_flatlay.py <profile_screenshot.png> <out.mp4> [frame,frame,...]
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

W, H, FPS, DUR = 1080, 1920, 30, 10.5
N = int(FPS * DUR)
TW, TH = 2200, 3700             # tabletop canvas
PCX, PCY = 1100, 1750           # phone centre on the table
T_UNTIE = (2.4, 4.3)
T_CHIME = 3.3
T_MOVE = (4.15, 5.05)
T_BURST = 5.25
T_FINAL = 7.6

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
    L = np.array([-0.35, -0.75, 0.56]); L /= np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    Hv = L + np.array([0, 0, 1.0]); Hv /= np.linalg.norm(Hv)
    spec = np.clip(nx * Hv[0] + ny * Hv[1] + nz * Hv[2], 0, 1) ** 30
    sheen = np.clip(1 - nz, 0, 1) ** 0.6 * 0.25
    k = np.clip((diff - 0.2) / 0.8, 0, 1)[..., None]
    shadow = np.array([0.50, 0.17, 0.17], np.float32)
    mid = np.array([0.92, 0.57, 0.54], np.float32)
    hi = np.array([1.00, 0.86, 0.78], np.float32)
    col = np.where(k < 0.6, shadow + (mid - shadow) * (k / 0.6), mid + (hi - mid) * ((k - 0.6) / 0.4))
    col = col + spec[..., None] * np.array([1.0, 0.88, 0.80]) * 0.75 + sheen[..., None] * np.array([0.9, 0.5, 0.45])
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
    shd = cv2.GaussianBlur(np.roll(np.roll(full_body, 26, 0), 14, 1), (0, 0), 30) * 0.65 + \
        cv2.GaussianBlur(np.roll(full_body, 6, 0), (0, 0), 6) * 0.45
    table *= (1 - np.clip(shd, 0, 0.85)[..., None])
    # body: dark with a rim highlight
    yy, xx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    bcol = np.ones((bh, bw, 3), np.float32) * np.array([0.05, 0.045, 0.05])
    er = cv2.erode(body, np.ones((9, 9), np.uint8))
    rim = np.clip(body - er, 0, 1)
    bcol += rim[..., None] * (0.35 + 0.35 * (1 - yy / bh))[..., None] * np.array([1.0, 0.8, 0.7])
    over(table, bcol, body, bx0, by0)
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

    s = sw / 900.0
    A["statbox"] = (sx0 + int(420 * s), sy0 + int(290 * s), sx0 + int(596 * s), sy0 + int(398 * s))

    # text
    A["cap1"] = text_mask("100 followers", font("Montserrat.ttf", 66, 600), tracking=1)
    A["cap2"] = text_mask("of my little journey", font("GreatVibes-Regular.ttf", 92), tracking=0)
    A["t100"] = gold3d(text_mask("100", font("PlayfairDisplay.ttf", 380, 900), tracking=6), depth=17)
    A["tfol"] = gold3d(text_mask("FOLLOWERS!", font("PlayfairDisplay.ttf", 122, 900), tracking=8), depth=9)
    A["m1"] = gold3d(text_mask("100 FOLLOWERS", font("PlayfairDisplay.ttf", 84, 800), tracking=3), depth=6)
    A["m2"] = text_mask("100 Beginnings.", font("GreatVibes-Regular.ttf", 150), tracking=0)
    A["m3a"] = text_mask("THANK YOU FOR BEING PART", font("Montserrat.ttf", 44, 600), tracking=5)
    A["m3b"] = text_mask("OF MY JOURNEY!", font("Montserrat.ttf", 44, 600), tracking=5)
    A["handle"] = text_mask("@jyo.analyst0.1", font("Montserrat.ttf", 38, 500), tracking=2)
    A["heart"] = R.heart_sprite(76)
    A["bowicon"] = bow_icon(70)
    A["ig"] = ig_glyph(150)
    A["cake"] = cake_sprite(rng)
    A["grain"] = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(6)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - H * 0.5) / H) ** 2 * 0.8)
    A["vig"] = np.clip(1.15 - r * 1.15, 0.25, 1)[..., None].astype(np.float32)
    return A

def bow_icon(size):
    """Small pink bow, standing in for the 🎀 emoji."""
    ss = 4
    S = size * ss
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = S / 2
    pink, dark, light = (242, 120, 160, 255), (190, 60, 105, 255), (255, 190, 210, 255)
    d.polygon([(c, c), (c - S * 0.45, c - S * 0.30), (c - S * 0.47, c + S * 0.22)], fill=pink)
    d.polygon([(c, c), (c + S * 0.45, c - S * 0.30), (c + S * 0.47, c + S * 0.22)], fill=pink)
    d.polygon([(c - S * 0.05, c), (c - S * 0.22, c + S * 0.46), (c - S * 0.10, c + S * 0.40)], fill=dark)
    d.polygon([(c + S * 0.05, c), (c + S * 0.22, c + S * 0.46), (c + S * 0.10, c + S * 0.40)], fill=dark)
    d.ellipse([c - S * 0.40, c - S * 0.22, c - S * 0.25, c - S * 0.10], fill=light)
    d.ellipse([c - S * 0.10, c - S * 0.11, c + S * 0.10, c + S * 0.11], fill=dark)
    im = im.resize((size, size), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    return a[..., :3].copy(), a[..., 3].copy()

def ig_glyph(size):
    ss = 4
    S = size * ss
    im = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(im)
    lw = int(S * 0.085)
    d.rounded_rectangle([lw, lw, S - lw, S - lw], int(S * 0.27), outline=255, width=lw)
    d.ellipse([S * 0.28, S * 0.28, S * 0.72, S * 0.72], outline=255, width=lw)
    d.ellipse([S * 0.70, S * 0.18, S * 0.80, S * 0.28], fill=255)
    m = np.asarray(im.resize((size, size), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    g = np.clip((xx * 0.4 + (1 - yy) * 0.6), 0, 1)[..., None]
    col = np.array([0.99, 0.80, 0.35]) * (1 - g) + np.array([0.86, 0.18, 0.55]) * g
    col = col * 0.5 + 0.5 * g * np.array([0.56, 0.24, 0.85]) + (1 - g) * 0.0
    return col.astype(np.float32), m

def cake_sprite(rng):
    """Side view of a small chocolate cake with a candle (flame drawn per frame)."""
    w, h = 300, 260
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    ss = 3
    mk = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(mk)
    top_y, bot_y = 150, 235
    d.rectangle([20 * ss, top_y * ss, 280 * ss, bot_y * ss], fill=255)
    d.ellipse([20 * ss, (bot_y - 30) * ss, 280 * ss, (bot_y + 30) * ss], fill=255)
    d.ellipse([20 * ss, (top_y - 34) * ss, 280 * ss, (top_y + 34) * ss], fill=255)
    m = np.asarray(mk.resize((w, h), Image.LANCZOS), np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    tex = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 1.5)
    side = np.clip(1 - np.abs(xx - 150) / 140, 0, 1) ** 0.7
    col = np.stack([0.20 + 0.10 * side, 0.09 + 0.04 * side, 0.05 + 0.02 * side], -1)
    top = ((yy - top_y) ** 2 / 34 ** 2 + (xx - 150) ** 2 / 130 ** 2) < 1
    col[top] = col[top] * 1.0 + np.array([0.16, 0.07, 0.03])
    col *= (1 + 0.25 * tex)[..., None]
    nuts = rng.uniform([40, top_y - 25], [260, top_y + 22], (14, 2))
    for nx, ny in nuts:
        cv2.circle(col, (int(nx), int(ny)), int(rng.uniform(4, 8)), (0.55, 0.35, 0.18), -1, cv2.LINE_AA)
    rgb = col * m[..., None]
    a = m
    # candle stick
    cx = 150
    stick = (np.abs(xx - cx) < 8) & (yy > 40) & (yy < top_y)
    stripe = 0.5 + 0.5 * np.sin((yy + xx * 1.5) * 0.35)
    scol = np.stack([0.95 - 0.1 * stripe, 0.82 - 0.25 * stripe, 0.62 - 0.3 * stripe], -1)
    shade = (1 - np.abs(xx - cx) / 9)[..., None]
    rgb = np.where(stick[..., None], scol * (0.6 + 0.4 * shade), rgb)
    a = np.where(stick, 1.0, a)
    return rgb.astype(np.float32), a.astype(np.float32), (cx, 40)

# ---------------------------------------------------------------- camera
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

def render(i):
    t = i / FPS
    tab = A["table"].copy()
    sx0, sy0 = A["sxy"]
    sw, sh = A["swh"]
    pu = ease_io(seg(t, *T_UNTIE))

    # phone screen (emissive), slightly dimmer while wrapped
    scr = A["scr"] * (0.86 + 0.14 * ease_io(seg(t, 2.8, 4.0))) + A["glare"][..., None]
    over(tab, scr, A["smask"], sx0, sy0)

    # golden ring around "100 followers" on the screen
    hk = seg(t, 5.4, 5.8) * (1 - seg(t, 7.3, 7.7))
    if hk > 0:
        x0, y0, x1, y1 = A["statbox"]
        grow = ease_back(seg(t, 5.4, 5.8))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hh = (x1 - x0) / 2 * (0.6 + 0.4 * grow), (y1 - y0) / 2 * (0.6 + 0.4 * grow)
        pad = 60
        bx0, by0 = int(cx - hw) - pad, int(cy - hh) - pad
        bw, bh = int(2 * hw) + 2 * pad, int(2 * hh) + 2 * pad
        box = np.zeros((bh, bw), np.uint8)
        cv2.rectangle(box, (pad, pad), (bw - pad, bh - pad), 255, 4, cv2.LINE_AA)
        ring = cv2.GaussianBlur(box.astype(np.float32) / 255, (0, 0), 0.8)
        glow = cv2.GaussianBlur(ring, (0, 0), 9) * 2.4
        pulse = 0.75 + 0.25 * math.sin(t * 6)
        a_all = np.clip(ring * hk + glow * 0.45 * hk * pulse, 0, 1)
        over(tab, np.broadcast_to(np.array([0.93, 0.70, 0.24], np.float32), (bh, bw, 3)), a_all, bx0, by0)

    # gold satin ribbon tied around the phone
    if True:
        lr = np.zeros((TH, TW, 3), np.float32)
        la = np.zeros((TH, TW), np.float32)
        body = A["body"]
        bt = int(np.nonzero(body.max(1) > 0.5)[0].min())
        bb = int(np.nonzero(body.max(1) > 0.5)[0].max())
        bl = int(np.nonzero(body.max(0) > 0.5)[0].min())
        br = int(np.nonzero(body.max(0) > 0.5)[0].max())
        cxm, cym = PCX, PCY + 70
        if pu < 1:
            R.ribbon_piece(lr, la, "v", bt, cym - pu * (cym - bt) * 1.08, cxm, t, pu, -1, 0.0)
            R.ribbon_piece(lr, la, "v", bb, cym + pu * (bb - cym) * 1.08, cxm, t, pu, +1, 1.7)
            lr *= body[..., None]
            la *= body
        # horizontal band: ends stay lying on the satin after it is untied
        R.ribbon_piece(lr, la, "h", 0, cxm - pu * (cxm - (bl - 70)), cym, t, pu, -1, 3.1)
        R.ribbon_piece(lr, la, "h", TW, cxm + pu * ((br + 70) - cxm), cym, t, pu, +1, 4.4)
        R.draw_bow(lr, la, cxm, cym, pu, t)
        y0, y1 = cym - 420, cym + 420
        sub = la[y0:y1]
        shd = cv2.GaussianBlur(np.roll(np.roll(sub, 12, 0), 7, 1), (0, 0), 10) * 0.55
        tab[y0:y1] *= (1 - shd[..., None])
        tab *= (1 - la[..., None])
        tab += lr

    # camera
    p = cam_params(t)
    Hm = homography(p)
    fr = cv2.warpPerspective(tab, Hm, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    sm = cv2.warpPerspective(A["scrmask"], Hm, (W, H), flags=cv2.INTER_LINEAR)

    # depth of field: sharp around the phone, soft further away
    pcx, pcy = proj(Hm, PCX, PCY)
    yy, xx = np.ogrid[0:H, 0:W]
    focus = p["sc"] * 820
    d = np.sqrt(((xx - pcx) / 0.5) ** 2 + (yy - pcy) ** 2)
    bm = np.clip((d - focus) / (focus * 0.7), 0, 1).astype(np.float32)
    small = cv2.resize(fr, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    blur = cv2.resize(cv2.GaussianBlur(small, (0, 0), 4.5), (W, H), interpolation=cv2.INTER_LINEAR)
    fr = fr * (1 - bm[..., None]) + blur * bm[..., None]

    # candle (background, upper left of phone) – placed via the table projection
    ccx, ccy = proj(Hm, PCX + 600, PCY - 1020)
    csc = p["sc"] * 1.9
    flick = 0.85 + 0.08 * math.sin(t * 13.1) + 0.05 * math.sin(t * 23.7 + 1) + 0.04 * math.sin(t * 7.3)
    crgb, ca, (wx, wy) = A["cake"]
    cw_, ch_ = int(ca.shape[1] * csc), int(ca.shape[0] * csc)
    if cw_ > 4:
        cr = cv2.resize(crgb, (cw_, ch_), interpolation=cv2.INTER_AREA)
        cam = cv2.resize(ca, (cw_, ch_), interpolation=cv2.INTER_AREA)
        cr = cv2.GaussianBlur(cr, (0, 0), 2.2 + 2.0 * (1 - clamp((p["sc"] - 0.6) / 0.4)))
        cx0, cy0 = int(ccx - cw_ / 2), int(ccy - ch_ * 0.85)
        over(fr, cr * 1.1, cam, cx0, cy0)
        fx, fy = cx0 + wx * csc, cy0 + wy * csc
    else:
        fx, fy = ccx, ccy

    # candle light: warm pool from the flame, flickering
    dl = np.sqrt((xx - fx) ** 2 + (yy - fy) ** 2).astype(np.float32)
    light = 0.72 + 0.45 * flick * np.exp(-(dl / 1000.0) ** 2) + 0.25 * flick * np.exp(-(dl / 260.0) ** 2)
    light = light * (1 - sm) + (0.98 + 0.02 * flick) * sm
    fr *= light[..., None]
    # flame
    draw_flame(fr, fx, fy, csc, t, flick)

    # warm grade (lighter on the phone screen so the profile stays crisp)
    pre = fr.copy()
    fr = fr * np.array([1.06, 0.95, 0.84], np.float32) + np.array([0.015, 0.006, 0.0], np.float32)
    fr = np.clip(fr, 0, 1.4)
    fr = fr / (1 + 0.18 * fr)  # soft highlight roll-off
    fr *= 1.18
    fr = fr * (1 - 0.55 * sm[..., None]) + pre * 1.02 * 0.55 * sm[..., None]

    # opening glow + light leak during the push-in
    fl = math.exp(-((t - T_CHIME) / 0.35) ** 2)
    bx, by = proj(Hm, PCX, PCY + 70)
    if fl > 0.01:
        g = np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2 * 230.0 ** 2))).astype(np.float32)
        fr += g[..., None] * np.array([1.0, 0.82, 0.55], np.float32) * 0.35 * fl
    lk = math.sin(math.pi * seg(t, T_MOVE[0] + 0.1, T_MOVE[1] + 0.15))
    if lk > 0.01:
        lx = W * (1.1 - 1.2 * seg(t, T_MOVE[0], T_MOVE[1] + 0.2))
        g = np.exp(-(((xx - lx) / 420.0) ** 2 + ((yy - H * 0.35) / 900.0) ** 2)).astype(np.float32)
        fr += g[..., None] * np.array([1.0, 0.55, 0.25], np.float32) * 0.55 * lk

    # opening captions (like a story caption)
    kc = seg(t, 0.5, 1.2) * (1 - seg(t, 4.0, 4.5))
    if kc > 0:
        e = ease_out(kc)
        shadow_text(fr, A["cap1"], 400, 170 + 14 * (1 - e), (1, 1, 1), e)
        place_sprite(fr, A["bowicon"], 400 + A["cap1"].shape[1] / 2 + 10, 166 + 14 * (1 - e), 1, e)
        e2 = ease_out(seg(t, 0.9, 1.7)) * (1 - seg(t, 4.0, 4.5))
        shadow_text(fr, A["cap2"], 520, 258 + 14 * (1 - e2), (1.0, 0.93, 0.85), e2)

    # golden title
    tin, tout = seg(t, 5.15, 5.85), seg(t, 7.25, 7.75)
    if tin > 0 and tout < 1:
        ys = np.arange(H, dtype=np.float32)
        scy = np.exp(-((ys - 1240) / 330) ** 2)[:, None, None]
        fr *= 1 - 0.6 * scy * ease_io(tin) * (1 - ease_io(tout))
        place_sprite(fr, A["t100"], W / 2, 1160 - 30 * (1 - ease_out(tin)), 0.55 + 0.45 * ease_back(tin) + 0.1 * ease_io(tout),
                     ease_out(seg(t, 5.15, 5.5)) * (1 - ease_io(tout)), shine=seg(t, 5.8, 6.7))
        t2 = seg(t, 5.4, 6.05)
        place_sprite(fr, A["tfol"], W / 2, 1400 + 40 * (1 - ease_out(t2)), 0.9 + 0.1 * ease_back(t2) + 0.1 * ease_io(tout),
                     ease_out(t2) * (1 - ease_io(tout)), shine=seg(t, 6.0, 6.9))

    # confetti (behind the end card)
    if t >= T_BURST:
        R.draw_confetti_fast(fr, t - (T_BURST - R.T_BURST))

    # end card: dim, warm, Instagram glyph + thank-you message
    fk = seg(t, T_FINAL, T_FINAL + 0.7)
    if fk > 0:
        fr *= 1 - 0.80 * ease_io(fk)
        ys = np.arange(H, dtype=np.float32)
        fr += np.exp(-((ys - 960) / 520) ** 4)[:, None, None] * np.array([0.09, 0.03, 0.02], np.float32) * ease_io(fk)

        def st(a, b):
            return ease_out(seg(t, a, b))
        kg = st(7.75, 8.3)
        pulse = 1 + 0.04 * math.sin((t - 8.3) * 4) * (t > 8.3)
        place_sprite(fr, A["ig"], W / 2, 560 + 20 * (1 - kg), pulse * (0.85 + 0.15 * kg), kg)
        k1 = st(8.0, 8.55)
        m1w, hw = A["m1"][1].shape[1], A["heart"][1].shape[1]
        xt = W / 2 - (m1w + hw - 20) / 2 + m1w / 2
        y1 = 790 + 26 * (1 - k1)
        place_sprite(fr, A["m1"], xt, y1, 1, k1, shine=seg(t, 8.6, 9.4))
        hb = 1 + 0.08 * max(0, math.sin((t - 8.6) * 5.5)) * (t > 8.6)
        place_sprite(fr, A["heart"], xt + m1w / 2 + hw / 2 - 24, y1 - 4, hb * ease_back(seg(t, 8.4, 8.8)), k1)
        k2 = st(8.35, 8.95)
        place_sprite(fr, mask_sprite(A["m2"], (1.0, 0.90, 0.80)), W / 2, 935 + 26 * (1 - k2), 1, k2)
        k3 = st(8.7, 9.25)
        place_sprite(fr, mask_sprite(A["m3a"], (0.97, 0.82, 0.55)), W / 2, 1085 + 22 * (1 - k3), 1, k3)
        k4 = st(8.85, 9.4)
        place_sprite(fr, mask_sprite(A["m3b"], (0.97, 0.82, 0.55)), W / 2, 1145 + 22 * (1 - k4), 1, k4)
        k5 = st(9.2, 9.7)
        place_sprite(fr, mask_sprite(A["handle"], (1, 1, 1)), W / 2, 1290, 1, 0.8 * k5)

    # sparkles
    gain = 0.25 + 0.75 * seg(t, 4.8, 5.6)
    S = R.SPARK
    for j in range(R.NS):
        k = max(0.0, math.sin(t * S["f"][j] + S["ph"][j])) ** 3 * gain
        draw_sparkle(fr, S["x"][j], S["y"][j], S["s"][j], k * 0.6)

    # vignette, grain, fades
    fr *= A["vig"]
    g = cv2.resize(A["grain"][i % len(A["grain"])], (W, H), interpolation=cv2.INTER_NEAREST)
    fr += g[..., None] * 0.018
    fr *= ease_io(seg(t, 0, 0.6)) * (1 - ease_io(seg(t, DUR - 0.45, DUR)))
    fr = np.clip(fr, 0, 1)
    return (fr * 255 + 0.5).astype(np.uint8).tobytes()

def shadow_text(fr, m, cx, cy, col, alpha):
    sh = cv2.GaussianBlur(m, (0, 0), 6)
    place_sprite(fr, mask_sprite(sh, (0.05, 0.02, 0.02)), cx + 2, cy + 4, 1, alpha * 0.75)
    place_sprite(fr, mask_sprite(m, col), cx, cy, 1, alpha)

def draw_flame(fr, fx, fy, sc, t, flick):
    # glow
    rr = int(260 * sc * 1.6)
    ys, xs = np.mgrid[-rr:rr, -rr:rr].astype(np.float32)
    dd = np.sqrt(xs ** 2 + ys ** 2)
    glow = (np.exp(-(dd / (rr * 0.35)) ** 2) * 0.5 + np.exp(-(dd / (rr * 0.08)) ** 2) * 0.9) * flick
    add(fr, glow[..., None] * np.array([1.0, 0.55, 0.18], np.float32), int(fx) - rr, int(fy) - rr - int(25 * sc))
    # teardrop flame
    fh, fw = 70 * sc * (0.95 + 0.1 * flick), 22 * sc
    sway = 4 * sc * math.sin(t * 5.3) + 2 * sc * math.sin(t * 11.7)
    hb = int(fh * 1.3) + 4
    wb = int(fw * 2) + 8
    yy, xx = np.mgrid[0:hb, 0:wb].astype(np.float32)
    v = 1 - yy / fh                      # 1 at bottom... flame grows upward from base
    v = (hb - yy) / fh
    ox = xx - wb / 2 - sway * np.clip(v, 0, 1) ** 2
    prof = fw * np.clip(np.maximum(np.sin(np.clip(v, 0, 1) * math.pi), 0) ** 0.8 * (1 - 0.35 * np.clip(v, 0, 1)), 0, 1)
    inside = np.clip((prof - np.abs(ox)) / 2.0, 0, 1) * (v > 0) * (v < 1)
    core = np.clip((prof * 0.45 - np.abs(ox)) / 2.0, 0, 1) * (v < 0.55)
    col = np.array([1.0, 0.62, 0.20], np.float32) * inside[..., None] + np.array([0.0, 0.33, 0.55], np.float32) * core[..., None]
    add(fr, col * 1.3, int(fx - wb / 2), int(fy - hb + 6 * sc))

# ---------------------------------------------------------------- main
def main():
    shot, out = sys.argv[1], sys.argv[2]
    frames = [int(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else None
    if frames:
        with Pool(os.cpu_count(), initializer=init, initargs=(shot,)) as pool:
            for f, buf in zip(frames, pool.imap(render, frames)):
                Image.frombytes("RGB", (W, H), buf).save(f"{out}_{f:03d}.png")
        return
    from audio_cozy import make_audio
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
