"""Cinematic image animation for the scenes that have no AI video footage.

usage: python animate_scenes.py [shot_id ...] [--preview]
Renders build/shots/<id>.mp4 (1920x1080, 30 fps, H.264) for every still-image shot in SHOTS.
This is 2.5D camera work on still art, NOT character animation: the characters do not move their bodies.
Each shot combines: eased camera move (zoom/pan), depth parallax (focus- or height-based depth),
animated water (wave displacement + glints), drifting sky, particles (dust / sand / spray / splash),
moving light rays, optional camera shake, and the film's warm grade, vignette and grain.
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
W, H, FPS = 1920, 1080, 30
OVERLAP = 0.8  # extra seconds at each shot end for the dissolve into the next shot
TL = json.load(open("audio/timeline.json", encoding="utf8"))
TOTAL = TL["total"]

# ------------------------------------------------------------------------------------------------
# Shot list (times are on the 2:33 narration timeline; scene 5 = real AI footage, handled elsewhere)
# crop = (x0, y0, x1, y1) fractions of the panel; zoom/center move from start to end of the shot.
# ------------------------------------------------------------------------------------------------
SHOTS = [
    # Scene 1 — Rama decides to go to Lanka; the ocean; the army is ready
    dict(id="s1a_rama", fit="pillar", img="p01_rama", t0=0.0, t1=8.6, crop=(0, 0, 1, 1), zoom=(1.0, 1.10),
         center=((0.50, 0.52), (0.56, 0.48)), depth="focus", par=(-26, 0), rays=(0.95, 0.0), sky_drift=30,
         particles=["dust"], grade="warm"),
    dict(id="s1b_ocean", img="p05_setu", t0=8.6, t1=15.3, crop=(0.0, 0.0, 1.0, 0.62), zoom=(1.12, 1.0),
         center=((0.40, 0.55), (0.62, 0.52)), depth="vertical", par=(30, 0), horizon=0.50, water=1.0,
         sky_drift=40, rays=(0.75, 0.05), particles=[], grade="warm"),
    dict(id="s1c_army", img="p04_army", t0=15.3, t1=21.9, crop=(0, 0, 1, 1), zoom=(1.0, 1.12),
         center=((0.40, 0.5), (0.58, 0.47)), depth="vertical", par=(-30, 0), particles=["dust_heavy"],
         rays=(0.85, 0.0), grade="warm"),
    # Scene 2 — Ram Setu construction (powerful)
    dict(id="s2a_hanuman", fit="pillar", img="p02_hanuman", t0=21.9, t1=28.2, crop=(0, 0, 1, 1), zoom=(1.2, 1.0),
         center=((0.48, 0.42), (0.5, 0.5)), depth="focus", par=(22, -6), rays=(0.9, 0.0), particles=["dust"],
         grade="warm"),
    dict(id="s2b_boulders", img="p10_vanaras", t0=28.2, t1=33.6, crop=(0, 0, 1, 1), zoom=(1.05, 1.18),
         center=((0.35, 0.55), (0.60, 0.50)), depth="vertical", par=(-34, 0), horizon=0.42, water=0.9,
         particles=["dust_heavy", "splash"], shake=[(0.55, 0.6)], grade="warm"),
    dict(id="s2c_setu", img="p05_setu", t0=33.6, t1=37.0, crop=(0, 0, 1, 1), zoom=(1.22, 1.0),
         center=((0.40, 0.70), (0.50, 0.50)), depth="vertical", par=(0, 20), horizon=0.33, water=1.0,
         sky_drift=30, particles=[], grade="warm"),
    dict(id="s2d_squirrel", fit="pillar", img="p03_squirrel", t0=37.0, t1=41.7, crop=(0, 0, 1, 1), zoom=(1.0, 1.12),
         center=((0.5, 0.5), (0.52, 0.45)), depth="focus", par=(18, 0), particles=["bokeh"], rays=(0.9, 0.0),
         grade="warm"),
    # Scene 3 — the squirrel's decision and its work (gentle)
    dict(id="s3a_squirrel_pray", fit="pillar", img="p03_squirrel", t0=41.7, t1=49.9, crop=(0, 0, 1, 1),
         zoom=(1.0, 1.3), center=((0.5, 0.5), (0.55, 0.36)), depth="focus", par=(-16, 0),
         particles=["bokeh", "dust"], rays=(1.0, 0.0), grade="warm"),
    dict(id="s3b_big_stones", img="p10_vanaras", t0=49.9, t1=54.6, crop=(0.35, 0.0, 1.0, 1.0), zoom=(1.0, 1.12),
         center=((0.5, 0.5), (0.55, 0.42)), depth="vertical", par=(20, 0), particles=["dust_heavy"],
         shake=[(0.5, 0.5)], grade="warm"),
    dict(id="s3c_splash", img="p07_splash", t0=54.6, t1=60.6, crop=(0, 0, 1, 1), zoom=(1.0, 1.14),
         center=((0.45, 0.55), (0.60, 0.50)), depth="focus", par=(-24, 0), horizon=0.0, water=0.7,
         particles=["splash", "sparkle"], grade="warm"),
    dict(id="s3d_sandroll", img="p08_sandroll", t0=60.6, t1=64.0, crop=(0, 0, 1, 1), zoom=(1.12, 1.0),
         center=((0.60, 0.55), (0.50, 0.55)), depth="focus", par=(20, 0), particles=["sand_burst"], grade="warm"),
    dict(id="s3e_sandrocks", img="p09_sandrocks", t0=64.0, t1=70.0, crop=(0, 0, 1, 1), zoom=(1.0, 1.15),
         center=((0.50, 0.45), (0.62, 0.55)), depth="focus", par=(-18, 0), particles=["sand_fall"],
         sand_src=(0.70, 0.62), grade="warm"),
    dict(id="s3f_again_water", img="p07_splash", t0=70.0, t1=72.8, crop=(0.2, 0.15, 1.0, 1.0), zoom=(1.0, 1.1),
         center=((0.55, 0.5), (0.62, 0.45)), depth="focus", par=(16, 0), horizon=0.0, water=0.7,
         particles=["splash", "sparkle"], grade="warm"),
    dict(id="s3g_again_sand", img="p08_sandroll", t0=72.8, t1=75.9, crop=(0.25, 0.1, 1.0, 1.0), zoom=(1.0, 1.1),
         center=((0.6, 0.55), (0.55, 0.6)), depth="focus", par=(-16, 0), particles=["sand_burst"], grade="warm"),
    dict(id="s3h_keeps_helping", img="p09_sandrocks", t0=75.9, t1=80.5, crop=(0.0, 0.0, 1.0, 1.0),
         zoom=(1.18, 1.0), center=((0.55, 0.55), (0.48, 0.48)), depth="focus", par=(14, -4),
         particles=["sand_fall", "dust"], sand_src=(0.70, 0.62), rays=(0.9, 0.0), grade="warm"),
    # Scene 4 — the vanaras wonder; the squirrel keeps going; Hanuman notices
    dict(id="s4a_vanaras", img="p10_vanaras", t0=80.5, t1=90.1, crop=(0.0, 0.05, 1.0, 1.0), zoom=(1.2, 1.05),
         center=((0.70, 0.45), (0.38, 0.52)), depth="vertical", par=(30, 0), horizon=0.40, water=0.9,
         particles=["dust", "splash"], grade="warm"),
    dict(id="s4b_squirrel_work", img="p09_sandrocks", t0=90.1, t1=94.0, crop=(0.2, 0.15, 1.0, 1.0),
         zoom=(1.0, 1.12), center=((0.55, 0.55), (0.62, 0.50)), depth="focus", par=(-14, 0),
         particles=["sand_fall"], sand_src=(0.62, 0.55), grade="warm"),
    dict(id="s4c_hanuman_notices", fit="pillar", img="p02_hanuman", t0=94.0, t1=100.44, crop=(0, 0, 1, 1),
         zoom=(1.0, 1.25), center=((0.5, 0.5), (0.52, 0.40)), depth="focus", par=(-18, 0), rays=(1.0, 0.0),
         particles=["bokeh"], grade="warm"),
    # Scene 5 (100.44–121.23) = AI footage clip10_blessing_bluehand.mp4
    # Scene 6 — the message; ending at sunset
    dict(id="s6a_blessing", img="p06_blessing", t0=121.23, t1=130.2, crop=(0, 0, 1, 1), zoom=(1.0, 1.15),
         center=((0.45, 0.5), (0.52, 0.45)), depth="focus", par=(-20, 0), particles=["bokeh", "dust"],
         rays=(0.95, 0.0), grade="warm"),
    dict(id="s6b_squirrel_glow", fit="pillar", img="p03_squirrel", t0=130.2, t1=137.6, crop=(0, 0, 1, 1),
         zoom=(1.25, 1.0), center=((0.55, 0.40), (0.5, 0.5)), depth="focus", par=(14, 0),
         particles=["bokeh", "glow"], rays=(0.9, 0.0), grade="golden"),
    dict(id="s6c_sunset", img="p12_sunset", t0=137.6, t1=TOTAL, crop=(0, 0, 1, 1), zoom=(1.22, 1.0),
         center=((0.45, 0.55), (0.50, 0.5)), depth="vertical", par=(0, 14), horizon=0.40, water=1.0,
         sky_drift=35, rays=(0.62, 0.30), particles=["sparkle", "dust"], grade="golden", last=True),
]

rng_global = np.random.default_rng(11)


def ease(u):
    return u * u * (3 - 2 * u)


def load_panel(name, crop, fit="cover"):
    p = f"panels_hd/{name}.png"
    if not os.path.exists(p):
        p = f"panels/{name}.png"
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    h, w = im.shape[:2]
    x0, y0, x1, y1 = crop
    im = im[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    if fit == "pillar":
        # whole panel at full height, sides filled with a soft, darkened, blurred extension of itself
        ch_, cw_ = int(H * 1.12), int(W * 1.12)
        s = ch_ / im.shape[0]
        fg = cv2.resize(im, (int(im.shape[1] * s), ch_), interpolation=cv2.INTER_LANCZOS4)
        bs = max(cw_ / im.shape[1], ch_ / im.shape[0])
        bg = cv2.resize(im, (int(im.shape[1] * bs) + 2, int(im.shape[0] * bs) + 2), interpolation=cv2.INTER_AREA)
        oy, ox = (bg.shape[0] - ch_) // 2, (bg.shape[1] - cw_) // 2
        bg = cv2.GaussianBlur(bg[oy:oy + ch_, ox:ox + cw_], (0, 0), 28).astype(np.float32) * 0.72
        canvas = bg.copy()
        x = (cw_ - fg.shape[1]) // 2
        ramp = np.ones(fg.shape[1], np.float32)
        e = max(1, int(fg.shape[1] * 0.06))
        ramp[:e] = np.linspace(0, 1, e)
        ramp[-e:] = np.linspace(1, 0, e)
        r3 = ramp[None, :, None]
        canvas[:, x:x + fg.shape[1]] = canvas[:, x:x + fg.shape[1]] * (1 - r3) + fg.astype(np.float32) * r3
        canvas = canvas.astype(np.uint8)
        blur = cv2.GaussianBlur(canvas, (0, 0), 1.2)
        return cv2.addWeighted(canvas, 1.35, blur, -0.35, 0)
    # canvas covering 1920x1080 at zoom 1, with 12% spare for camera moves and parallax
    s = max(W / im.shape[1], H / im.shape[0]) * 1.12
    im = cv2.resize(im, (int(im.shape[1] * s), int(im.shape[0] * s)), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(im, (0, 0), 1.2)
    im = cv2.addWeighted(im, 1.35, blur, -0.35, 0)  # gentle unsharp
    return im


def depth_map(img, kind):
    h, w = img.shape[:2]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None].repeat(w, 1)
    if kind == "vertical":
        return np.clip(yy, 0, 1) ** 1.4
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
    lap = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
    lap = cv2.GaussianBlur(lap, (0, 0), w / 60)
    lo, hi = np.percentile(lap, 20), np.percentile(lap, 92)
    d = np.clip((lap - lo) / (hi - lo + 1e-6), 0, 1)
    d = cv2.GaussianBlur(0.75 * d + 0.25 * yy, (0, 0), w / 50)
    return d.astype(np.float32)


def water_mask(img, horizon):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    hue, sat, val = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    h = img.shape[0]
    yy = np.arange(h)[:, None] / h
    m = ((hue > 165) & (hue < 250) & (sat > 0.12) & (val > 0.15)) | ((sat < 0.2) & (val > 0.8))  # blue water + foam
    m = m & (yy > horizon)
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 6)
    return m


def sky_mask(img, horizon):
    h = img.shape[0]
    yy = np.arange(h, dtype=np.float32)[:, None] / h
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    val = hsv[..., 2] / 255
    m = (yy < horizon - 0.02) & (val > 0.45)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 25)


def ray_texture(cx, cy):
    """Soft god-rays radiating from (cx, cy) in output coordinates."""
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
    ang = np.arctan2(yy - cy * H / 2, xx - cx * W / 2)
    r = np.hypot(yy - cy * H / 2, xx - cx * W / 2) / (W / 2)
    streak = np.zeros_like(ang)
    rs = np.random.default_rng(5)
    for k in range(9):
        f, ph, a = rs.uniform(4, 22), rs.uniform(0, 6.28), rs.uniform(0.3, 1)
        streak += a * (0.5 + 0.5 * np.sin(ang * f + ph))
    streak = (streak / streak.max()) ** 3
    fall = np.exp(-r * 1.6)
    return streak, fall, ang


class Particles:
    def __init__(self, kind, shot, n_frames):
        self.kind, self.n = kind, n_frames
        r = np.random.default_rng(hash((shot["id"], kind)) % 2 ** 32)
        self.r = r
        cfg = {
            "dust": (70, (1.5, 4), (0.10, 0.45)), "dust_heavy": (160, (2, 6), (0.08, 0.35)),
            "bokeh": (22, (10, 34), (0.05, 0.16)), "spray": (110, (1.5, 4), (0.15, 0.5)),
            "splash": (45, (1.5, 4.5), (0.2, 0.6)), "sparkle": (28, (2, 4), (0.35, 0.85)),
            "sand_burst": (90, (1.0, 2.6), (0.5, 1.0)), "sand_fall": (110, (1.0, 2.4), (0.6, 1.0)),
            "glow": (40, (3, 8), (0.15, 0.5)),
        }[kind]
        count, size, alpha = cfg
        self.p = r.uniform(0, 1, (count, 2)) * [W, H]
        self.size = r.uniform(*size, count)
        self.alpha = r.uniform(*alpha, count)
        self.phase = r.uniform(0, 6.28, count)
        self.v = r.normal(0, 1, (count, 2))
        if kind in ("dust", "dust_heavy", "bokeh", "glow"):
            self.v = self.v * [0.35, 0.25] + [0.25, -0.15]
        elif kind == "spray":
            self.p[:, 1] = r.uniform(0.55, 1.0, count) * H
            self.v = self.v * [0.6, 0.4] + [1.6, -0.6]
        elif kind == "sand_burst":
            self.reset_burst(np.arange(count), first=True)
        elif kind == "sand_fall":
            sx, sy = shot.get("sand_src", (0.6, 0.6))
            self.src = np.array([sx * W, sy * H])
            self.p = self.src + r.normal(0, [25, 8], (count, 2))
            self.v = np.c_[r.normal(0.3, 0.5, count), r.uniform(0, 3, count)]
            self.life = r.uniform(0, 1, count)
        elif kind == "splash":
            self.reset_splash(np.arange(count), first=True)
        self.color = {"dust": (150, 215, 255), "dust_heavy": (120, 180, 225), "bokeh": (140, 210, 255),
                      "spray": (255, 250, 240), "splash": (255, 250, 245), "sparkle": (230, 250, 255),
                      "sand_burst": (95, 165, 215), "sand_fall": (90, 160, 210), "glow": (80, 200, 255)}[kind]

    def reset_burst(self, idx, first=False):
        r = self.r
        self.p[idx] = np.c_[r.uniform(0.35, 0.85, len(idx)) * W, r.uniform(0.55, 0.85, len(idx)) * H]
        ang = r.uniform(-math.pi, 0, len(idx))
        sp = r.uniform(2, 9, len(idx))
        self.v[idx] = np.c_[np.cos(ang) * sp, np.sin(ang) * sp]
        if first:
            self.v[idx] *= r.uniform(0, 1, (len(idx), 1))

    def reset_splash(self, idx, first=False):
        r = self.r
        self.p[idx] = np.c_[r.uniform(0.2, 0.8, len(idx)) * W, r.uniform(0.6, 0.9, len(idx)) * H]
        ang = r.uniform(-math.pi * 0.85, -math.pi * 0.15, len(idx))
        sp = r.uniform(4, 13, len(idx))
        self.v[idx] = np.c_[np.cos(ang) * sp, np.sin(ang) * sp]

    def step(self, f, overlay, wmask_out=None):
        k = self.kind
        if k in ("sand_burst", "splash"):
            self.v[:, 1] += 0.35
            self.p += self.v
            gone = np.where((self.p[:, 1] > H * 0.95) | (self.p[:, 0] < 0) | (self.p[:, 0] > W))[0]
            (self.reset_burst if k == "sand_burst" else self.reset_splash)(gone)
        elif k == "sand_fall":
            self.v[:, 1] += 0.25
            self.p += self.v
            self.life += 0.02
            gone = np.where((self.p[:, 1] > self.src[1] + 260) | (self.life > 1))[0]
            self.p[gone] = self.src + self.r.normal(0, [25, 6], (len(gone), 2))
            self.v[gone] = np.c_[self.r.normal(0.3, 0.5, len(gone)), self.r.uniform(0, 1.5, len(gone))]
            self.life[gone] = 0
        elif k == "sparkle":
            if wmask_out is not None and f % 6 == 0:
                ys, xs = np.nonzero(wmask_out[::8, ::8] > 0.5)
                if len(xs):
                    pick = self.r.integers(0, len(xs), len(self.p))
                    self.p = np.c_[xs[pick] * 8, ys[pick] * 8].astype(float)
        else:
            self.p += self.v + np.c_[np.sin(f / 40 + self.phase) * 0.3, np.cos(f / 50 + self.phase) * 0.2]
            self.p[:, 0] %= W
            self.p[:, 1] %= H
        tw = 0.6 + 0.4 * np.sin(f / 7 + self.phase) if k in ("sparkle", "glow", "dust", "spray") else 1
        a = self.alpha * tw
        for (x, y), s, al in zip(self.p, self.size, np.broadcast_to(a, self.alpha.shape)):
            if 0 <= x < W and 0 <= y < H:
                c = tuple(float(ch) * al for ch in self.color)
                cv2.circle(overlay, (int(x), int(y)), max(1, int(s)), c, -1, lineType=cv2.LINE_AA)


def grade(frame, kind, vign):
    f = frame.astype(np.float32) / 255
    if kind == "golden":
        f = f * np.array([0.90, 1.0, 1.10], np.float32)  # BGR: warmer
    else:
        f = f * np.array([0.95, 1.0, 1.05], np.float32)
    f = np.clip((f - 0.5) * 1.05 + 0.5, 0, 1)
    f *= vign[..., None]
    return f


def render(shot, preview=False):
    t0, t1 = shot["t0"], shot["t1"]
    dur = (t1 - t0) + (0 if shot.get("last") else OVERLAP)
    n = int(round(dur * FPS))
    img = load_panel(shot["img"], shot["crop"], shot.get("fit", "cover"))
    ch, cw = img.shape[:2]
    depth = depth_map(img, shot.get("depth", "vertical"))
    horizon = shot.get("horizon")
    wm = water_mask(img, horizon) * shot.get("water", 0) if horizon is not None and shot.get("water") else None
    skm = sky_mask(img, horizon if horizon is not None else 0.45) if shot.get("sky_drift") else None
    rays = ray_texture(*shot["rays"]) if shot.get("rays") else None
    parts = [Particles(k, shot, n) for k in shot.get("particles", [])]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vy, vx = (yy - H / 2) / (H / 2), (xx - W / 2) / (W / 2)
    vign = (1 - 0.28 * np.clip(vx ** 2 * 0.6 + vy ** 2 * 0.9, 0, 1) ** 1.3).astype(np.float32)
    grain_rng = np.random.default_rng(3)
    s_cover = max(W / cw, H / ch) * 1.12  # canvas px per output px at zoom 1 is 1/s ... (canvas is pre-scaled)
    base_scale = 1.0 / 1.12  # output covers 1/1.12 of the canvas at zoom 1

    out = f"build/shots/{shot['id']}.mp4"
    os.makedirs("build/shots", exist_ok=True)
    frames_to_save = {int(n * 0.1), int(n * 0.5), int(n * 0.9)} if preview else set()
    enc = None
    if not preview:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                                "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    (z0, z1), ((cx0, cy0), (cx1, cy1)) = shot["zoom"], shot["center"]
    px, py = shot.get("par", (0, 0))
    shakes = shot.get("shake", [])
    for f in range(n):
        if preview and f not in frames_to_save:
            for p in parts:  # keep particle state moving
                p.step(f, np.zeros((1, 1, 3), np.float32))
            continue
        u = f / max(1, n - 1)
        e = ease(u)
        z = z0 + (z1 - z0) * e
        cx, cy = (cx0 + (cx1 - cx0) * e) * cw, (cy0 + (cy1 - cy0) * e) * ch
        k = (cw * base_scale / W) / z  # canvas px per output px
        # keep the view inside the canvas
        half_w, half_h = W * k / 2, H * k / 2
        cx = min(max(cx, half_w + 2), cw - half_w - 2)
        cy = min(max(cy, half_h + 2), ch - half_h - 2)
        mx = cx + (xx - W / 2) * k
        my = cy + (yy - H / 2) * k
        d = cv2.remap(depth, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        sh = (e - 0.5) * 2
        mx = mx - d * px * sh * k * 1.0
        my = my - d * py * sh * k * 1.0
        if shakes:
            amp = sum(max(0.0, 1 - abs(u - c) / w) for c, w in [(c, 0.08) for c, _ in shakes])
            mx += amp * 6 * math.sin(f * 2.3) * k
            my += amp * 6 * math.cos(f * 2.9) * k
        wm_out = None
        if wm is not None:
            wm_out = cv2.remap(wm, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            tsec = f / FPS
            amp = 2.2 + 3.0 * d  # nearer water moves more
            dy = amp * (np.sin(mx * 0.045 / max(k, 0.2) + my * 0.02 - tsec * 2.4) * 0.7
                        + np.sin(mx * 0.013 - my * 0.05 / max(k, 0.2) - tsec * 1.6) * 0.5)
            dx = amp * 0.6 * np.sin(my * 0.06 / max(k, 0.2) - tsec * 2.0)
            mx = mx + dx * wm_out * k
            my = my + dy * wm_out * k
        if skm is not None:
            s_out = cv2.remap(skm, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            mx = mx - s_out * shot["sky_drift"] * u * k * 1.5
        frame = cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        fr = grade(frame, shot.get("grade", "warm"), vign)
        if wm_out is not None:  # moving glints on the water surface
            g = (np.sin(xx * 0.09 + f * 0.31) * np.sin(yy * 0.23 - f * 0.17) * np.sin((xx + yy) * 0.031 + f * 0.11))
            glint = np.clip(g - 0.82, 0, 1) * 1.6 * wm_out
            fr += glint[..., None] * np.array([0.55, 0.62, 0.70], np.float32)
        if rays is not None:
            streak, fall, ang = rays
            breathe = 0.75 + 0.25 * math.sin(f / FPS * 0.9)
            shift = int(f * 0.4) % streak.shape[1]
            rr = np.roll(streak, shift // 6, axis=1) * fall * breathe
            rr = cv2.resize(rr, (W, H))
            fr = 1 - (1 - fr) * (1 - (0.16 * rr)[..., None] * np.array([0.55, 0.85, 1.0], np.float32))
        sand = [p for p in parts if p.kind.startswith("sand")]
        light = [p for p in parts if not p.kind.startswith("sand")]
        if sand:
            sa = np.zeros((H, W, 3), np.float32)
            for p in sand:
                p.step(f, sa, wm_out)
            sa = cv2.GaussianBlur(sa, (0, 0), 0.8) / 255
            a = np.clip(sa.max(-1, keepdims=True) * 1.4, 0, 0.9)
            fr = fr * (1 - a) + np.array([0.33, 0.60, 0.80], np.float32) * a
        parts_light = light
        if parts_light:
            ov = np.zeros((H, W, 3), np.float32)
            for p in parts_light:
                p.step(f, ov, wm_out)
            ov = cv2.GaussianBlur(ov, (0, 0), 1.6) / 255
            bok = [p for p in parts_light if p.kind in ("bokeh", "glow")]
            if bok:
                ov = ov + cv2.GaussianBlur(ov, (0, 0), 6) * 1.5
            fr = 1 - (1 - fr) * (1 - np.clip(ov, 0, 1))
        grain = grain_rng.normal(0, 0.012, (H // 2, W // 2)).astype(np.float32)
        fr += cv2.resize(grain, (W, H))[..., None]
        out8 = (np.clip(fr, 0, 1) * 255).astype(np.uint8)
        if preview:
            cv2.imwrite(f"build/preview_{shot['id']}_{f}.jpg", cv2.resize(out8, (960, 540)))
        else:
            enc.stdin.write(out8.tobytes())
    if enc:
        enc.stdin.close()
        enc.wait()
    return out, dur


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    prev = "--preview" in sys.argv
    os.makedirs("build", exist_ok=True)
    for s in SHOTS:
        if want and s["id"] not in want:
            continue
        o, d = render(s, preview=prev)
        print(f"{s['id']:24s} {s['t0']:7.2f}-{s['t1']:7.2f}  {d:5.2f}s  -> {o}", flush=True)
