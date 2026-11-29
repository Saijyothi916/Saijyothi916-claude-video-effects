"""Episode renderer: AI stills -> cinematic 1080x1920 / 30 fps / 60 s H.264 + AAC.

python render.py [--preview] [--stills 4,15,30] [--out Final/xxx.mp4]
Timeline, camera moves and FX are configured in ../timeline.json.
"""
import json, argparse, subprocess, math
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import captions as C

EP = Path(__file__).resolve().parents[1]
CFG = json.loads((EP / "episode.json").read_text())
TL = json.loads((EP / "timeline.json").read_text())
W, H, FPS, DUR = 1080, 1920, CFG["video"]["fps"], CFG["video"]["duration"]
NF = int(round(DUR * FPS))
rng = np.random.default_rng(7)

ease = lambda x: 0.5 - 0.5 * math.cos(math.pi * min(max(x, 0), 1))

# ------------------------------------------------------------------ grading (static, baked per shot)
def grade(img, warmth=1.0, strength=1.0):
    x = img.astype(np.float32) / 255
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    # gentle filmic S-curve (blend toward smoothstep), lifted blacks
    k = 0.28 * strength
    x = x * (1 - k) + k * (3 * x ** 2 - 2 * x ** 3)
    x = 0.025 + x * 0.975
    # split tone: warm brown shadows, golden highlights
    sh = np.array([0.055, 0.025, -0.02], np.float32) * warmth * strength
    hi = np.array([0.05, 0.02, -0.045], np.float32) * warmth * strength
    l3 = lum[..., None]
    x = x + sh * (1 - l3) ** 2 + hi * l3 ** 2
    # gentle saturation, protect skin from oversaturation
    g = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = g + (x - g) * (1 + 0.08 * strength)
    x = np.clip(x, 0, 1) ** (1.0 / (1 + 0.04 * strength))  # slight lift
    return (np.clip(x, 0, 1) * 255).astype(np.uint8)

def light_rays(img, cx, cy, strength=0.5, n=24):
    """Volumetric rays: radial zoom-blur of the brightest areas from a light source point."""
    small = cv2.resize(img, (img.shape[1] // 4, img.shape[0] // 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    lum = small.max(axis=2)
    m = np.clip((lum - 0.62) / 0.38, 0, 1) ** 1.5
    src = small * m[..., None]
    acc = np.zeros_like(src)
    h, w = lum.shape
    for i in range(n):
        s = 1 + i * 0.035
        M = np.array([[s, 0, (1 - s) * cx * w], [0, s, (1 - s) * cy * h]], np.float32)
        acc += cv2.warpAffine(src, M, (w, h), flags=cv2.INTER_LINEAR) * (1 - i / n)
    acc /= n / 2.5
    acc = cv2.GaussianBlur(acc, (0, 0), 3)
    acc *= np.array([1.0, 0.82, 0.55], np.float32)  # warm gold tint
    return cv2.resize(acc * strength, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)

def prep_shot(sh):
    img = np.array(Image.open(EP / "AI_Images" / sh["image"]).convert("RGB"))
    # upscale so the largest zoom still lands at >= 1:1 of output
    scale = max(W / img.shape[1], H / img.shape[0]) * sh.get("headroom", 1.18)
    img = cv2.resize(img, (int(img.shape[1] * scale), int(img.shape[0] * scale)), interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(img, (0, 0), 1.2)
    img = cv2.addWeighted(img, 1.35, blur, -0.35, 0)  # unsharp after upscale
    img = grade(img, sh.get("warmth", 1.0))
    rays = light_rays(img, *sh["rays"]) if sh.get("rays") else None
    return {"img": img, "rays": rays, **sh}

def camera(sh, t):
    """Return 2x3 affine from source to output for time t within the shot."""
    p = ease((t - sh["start"]) / (sh["end"] - sh["start"]))
    a, b = sh["cam"]["from"], sh["cam"]["to"]  # [zoom, cx, cy] — centre in normalised source coords
    z = a[0] + (b[0] - a[0]) * p; cx = a[1] + (b[1] - a[1]) * p; cy = a[2] + (b[2] - a[2]) * p
    ih, iw = sh["img"].shape[:2]
    base = max(W / iw, H / ih)
    s = base * z
    tx = W / 2 - s * cx * iw; ty = H / 2 - s * cy * ih
    # clamp so no edge is revealed
    tx = min(0, max(W - s * iw, tx)); ty = min(0, max(H - s * ih, ty))
    return np.array([[s, 0, tx], [0, s, ty]], np.float32)

def shot_frame(sh, t, idx):
    M = camera(sh, t)
    f = cv2.warpAffine(sh["img"], M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255
    if sh["rays"] is not None:
        r = cv2.warpAffine(sh["rays"], M, (W, H), flags=cv2.INTER_LINEAR)
        pulse = 0.85 + 0.15 * math.sin(t * 0.9 + idx)
        f = 1 - (1 - f) * (1 - r * pulse)  # screen blend
    if sh.get("flicker"):
        fl = 1 + sh["flicker"] * (0.6 * math.sin(t * 7.3) + 0.4 * math.sin(t * 11.9 + 1.3)) * (0.5 + 0.5 * math.sin(t * 1.7))
        f = f * fl
    return f

# ------------------------------------------------------------------ particles
class Particles:
    def __init__(self, n=70):
        self.p = [{"x": rng.uniform(0, W), "y": rng.uniform(0, H), "z": rng.uniform(0.3, 1.0),
                   "ph": rng.uniform(0, 6.28), "tw": rng.uniform(0.6, 1.6)} for _ in range(n)]
        self.sprites = {}
    def sprite(self, r):
        r = max(1, int(r))
        if r not in self.sprites:
            k = np.arange(-3 * r, 3 * r + 1, dtype=np.float32)
            g = np.exp(-(k[:, None] ** 2 + k[None, :] ** 2) / (2 * r * r))
            self.sprites[r] = g[..., None] * np.array([1.0, 0.85, 0.55], np.float32)
        return self.sprites[r]
    def draw(self, f, t, amount):
        if amount <= 0: return f
        for q in self.p:
            y = (q["y"] - t * 22 * q["z"]) % (H + 80) - 40
            x = q["x"] + 30 * q["z"] * math.sin(t * 0.35 + q["ph"])
            s = self.sprite(2 + 5 * q["z"] ** 2)
            a = amount * (0.25 + 0.35 * q["z"]) * (0.55 + 0.45 * math.sin(t * q["tw"] + q["ph"]))
            h, w = s.shape[:2]; x0, y0 = int(x) - w // 2, int(y) - h // 2
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
            if xa >= xb or ya >= yb: continue
            f[ya:yb, xa:xb] += s[ya - y0:yb - y0, xa - x0:xb - x0] * a
        return f

# ------------------------------------------------------------------ overlays
def make_vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H * 0.48) / (H * 0.62)) ** 2)
    return (1 - 0.42 * np.clip(d - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)

def make_grain(n=10):
    out = []
    for _ in range(n):
        g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
        g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
        out.append(g[..., None] * 0.018)
    return out

def alpha_over(f, layer, x, y, opacity):
    if opacity <= 0: return f
    a = layer[..., 3:4] * opacity; h, w = layer.shape[:2]
    xa, ya = max(0, x), max(0, y); xb, yb = min(W, x + w), min(H, y + h)
    sub = f[ya:yb, xa:xb]
    L = layer[ya - y:yb - y, xa - x:xb - x]; A = a[ya - y:yb - y, xa - x:xb - x]
    f[ya:yb, xa:xb] = sub * (1 - A) + L[..., :3] * A
    return f

def env(t, s, e, fi=0.5, fo=0.45):
    if t < s or t > e: return 0.0
    return ease((t - s) / fi) * ease((e - t) / fo) if e - s > fi + fo else 1.0

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", default=""); ap.add_argument("--out", default=str(EP / "Final/Sai_Satcharitra_Ep01_Reel.mp4"))
    ap.add_argument("--no-captions", action="store_true")
    a = ap.parse_args()
    shots = [prep_shot(s) for s in TL["shots"]]
    vign, grain, parts = make_vignette(), make_grain(), Particles()
    Wd = C.words()
    titles = C.title_cues(Wd); subs = C.subtitle_cues(Wd)
    C.write_srt(subs, EP / "Subtitles/episode01_en.srt")
    (EP / "Subtitles/title_captions.json").write_text(json.dumps([{k: v for k, v in c.items()} for c in titles], indent=1, ensure_ascii=False))
    for c in titles: c["img"] = np.array(C.render_title(c)).astype(np.float32) / 255
    for c in subs: c["img"] = np.array(C.render_sub(c)).astype(np.float32) / 255
    TY, SY = TL["layout"]["title_center_y"], TL["layout"]["sub_center_y"]
    XF = TL["crossfade"]

    def frame(i):
        t = i / FPS
        act = [s for s in shots if s["start"] - XF / 2 <= t < s["end"] + XF / 2]
        f = None
        for s in act:
            w = 1.0
            if t < s["start"] + XF / 2 and s is not shots[0]: w = ease((t - (s["start"] - XF / 2)) / XF)
            fr = shot_frame(s, t, shots.index(s))
            f = fr * w if f is None else f * (1 - w) + fr * w if w < 1 else fr
        parts.draw(f, t, TL["particles"])
        f *= vign
        f += grain[i % len(grain)]
        # fade from / to black
        f *= ease(t / TL["fade_in"]) * ease((DUR - t) / TL["fade_out"])
        if not a.no_captions:
            for c in titles:
                o = env(t, c["start"], c["end"], 0.6, 0.5)
                if o > 0:
                    rise = int(14 * (1 - ease((t - c["start"]) / 0.8)))
                    im = c["img"]; f = alpha_over(f, im, (W - im.shape[1]) // 2, TY + c.get("dy", 0) - im.shape[0] // 2 + rise, o * min(1, ease((DUR - t) / TL["fade_out"]) * 1.6))
            for c in subs:
                o = env(t, c["start"] - 0.08, c["end"], 0.18, 0.18)
                if o > 0:
                    im = c["img"]; f = alpha_over(f, im, (W - im.shape[1]) // 2, SY - im.shape[0] // 2, o)
        return (np.clip(f, 0, 1) * 255).astype(np.uint8)

    if a.stills:
        for t in [float(x) for x in a.stills.split(",")]:
            Image.fromarray(frame(int(t * FPS))).save(EP / "Preview" / f"still_{t:05.1f}.jpg", quality=90)
        return
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-i", str(EP / "Final/mix.wav"), "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{DUR:.3f}", "-movflags", "+faststart", a.out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NF):
        pr.stdin.write(frame(i).tobytes())
        if i % 150 == 0: print(f"frame {i}/{NF}", flush=True)
    pr.stdin.close(); pr.wait()
    print("wrote", a.out)

if __name__ == "__main__":
    main()
