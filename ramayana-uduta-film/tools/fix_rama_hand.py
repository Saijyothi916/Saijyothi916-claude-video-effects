"""Turn Rama's skin-coloured hand blue in the close-up of clip 10 (frames 114-260).

usage: python fix_rama_hand.py <in.mp4> <out.mp4> [--preview <png_prefix>]
Writes a NEW file; the original clip is never modified. Only pixels that are pale/low-saturation skin
inside the hand's area (upper part of the frame, above the squirrel) are shifted to Rama's blue,
with a feathered mask so the edges stay natural. Gold bangles and the saturated squirrel fur are left alone.
"""
import subprocess
import sys

import numpy as np
from scipy import ndimage
from PIL import Image, ImageFilter

src, dst = sys.argv[1:3]
preview = sys.argv[sys.argv.index("--preview") + 1] if "--preview" in sys.argv else None
W, H = 1344, 768
FIRST, LAST = 114, 260  # close-up shot (scene cut at 4.75 s and 10.875 s, 24 fps)
TARGET_H, TARGET_S = 228 / 360, 0.36  # Rama's blue, measured from the wide shot of the same clip


def rgb_to_hsv(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(-1), a.min(-1)
    d = mx - mn + 1e-6
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    return h, d / (mx + 1e-6), mx


def hsv_to_rgb(h, s, v):
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    r =np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1)


def region_mask(frame_h):
    """Where the hand can be: a band across the upper-left that stays above the squirrel's back."""
    yy, xx = np.mgrid[0:H, 0:W]
    # top edge to a slanted line from (0, 560) to (1250, 330): the hand never goes below it
    limit = 560 - (230 / 1250) * xx
    m = (yy < limit) & (xx < 1250)
    return m.astype(np.float32)


REGION = region_mask(H)


PREV = None


def fix(frame):
    global PREV
    a = frame.astype(np.float32) / 255
    h, s, v = rgb_to_hsv(a)
    deg = h * 360
    pale = (s > 0.06) & (s < 0.5) & (v > 0.2) & (v < 0.93)
    # 1) the hand's own signature: washed-out lavender / mauve / pink (the sea and sun bokeh are 20-40 and 200-235)
    core = ((deg >= 238) | (deg < 18)) & pale & (REGION > 0)
    core = Image.fromarray(core.astype(np.uint8) * 255).filter(ImageFilter.MedianFilter(9))
    # 2) keep only the hand + arm: the single largest blob of that signature (drops background specks)
    sm = np.asarray(core.resize((W // 4, H // 4), Image.BILINEAR)) > 100
    sm = ndimage.binary_closing(sm, iterations=1)
    lab, nlab = ndimage.label(sm)
    if nlab:
        sizes = ndimage.sum(sm, lab, range(1, nlab + 1))
        sm = lab == (int(np.argmax(sizes)) + 1)
    sm = ndimage.binary_dilation(sm, iterations=2)  # ~8 px of room for the hand's edges and shadows
    area = np.asarray(Image.fromarray(sm.astype(np.uint8) * 255).resize((W, H), Image.BILINEAR),
                      dtype=np.float32) / 255
    area = (area > 0.5).astype(np.float32)
    # 3) inside the hand's area: its lavender/pink skin, plus its darker bluish-grey shadows (not the brighter sea)
    skin = (((deg >= 238) | (deg < 18)) & pale) | ((deg >= 195) & (deg < 238) & pale & (v < 0.6))
    m = skin.astype(np.float32) * area
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5))
                   .filter(ImageFilter.GaussianBlur(2.5)), dtype=np.float32) / 255
    if PREV is not None:  # temporal smoothing so the edge does not flicker
        m = 0.65 * m + 0.35 * PREV
    PREV = m
    new = hsv_to_rgb(np.full_like(h, TARGET_H), np.clip(np.maximum(s, TARGET_S) * 1.0, 0, 0.55), v * 0.97)
    out = a * (1 - m[..., None]) + new * m[..., None]
    return (np.clip(out, 0, 1) * 255).astype(np.uint8), m


reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
writer = None
if not preview:
    writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                               "-r", "24", "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
                               "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", dst],
                              stdin=subprocess.PIPE)
n = 0
while True:
    buf = reader.stdout.read(W * H * 3)
    if len(buf) < W * H * 3:
        break
    f = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    if FIRST <= n <= LAST:
        f2, m = fix(f)
        if preview and n in (120, 150, 180, 220, 255):
            Image.fromarray(np.concatenate([f, f2, np.repeat((m[..., None] * 255).astype(np.uint8), 3, -1)], 1)) \
                .resize((W * 3 // 3, H // 3)).save(f"{preview}_{n}.jpg")
        f = f2
    if writer:
        writer.stdin.write(f.tobytes())
    n += 1
    if preview and n > LAST:
        break
reader.stdout.close()
if writer:
    writer.stdin.close()
    writer.wait()
print("frames", n)
