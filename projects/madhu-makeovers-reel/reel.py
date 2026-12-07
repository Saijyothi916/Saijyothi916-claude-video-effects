"""Madhu Makeovers collaboration reel renderer (1080x1920, 30fps).

Usage: python reel.py OUT.mp4 [--preview t1,t2,...]
"""
import sys, subprocess, math, functools
import numpy as np
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter

U = "/root/.claude/uploads/ffcfd97f-a2a4-53f7-a48a-63c7ed55dd69/"
FONTS = "/home/user/Saijyothi916-claude-video-effects/fonts/"
MAIN = U + "7e6586b5-VID_20261206_223805_354_30MB.mp4"
BROLL_HAIR = U + "2455356f-VID-20261206-WA0044.mp4"
BROLL_MEHNDI = U + "e477652d-VID-20261206-WA0035.mp4"
BROLL_PREP = U + "3db63af2-VID-20261206-WA0052.mp4"
# Her own photos: FINAL REVEAL ONLY (in reveal order)
REVEAL = [
    (U + "e11df74a-image.png", "The bridal sister's makeover ✨", "THE REVEAL"),
    (U + "a7864fd8-image.jpg", "Fresh, glowing & so me!", "LOOK 1"),
    (U + "47fc492d-image.jpg", "Your special day deserves a special look!", "LOOK 2"),
    (U + "32da885b-image.jpg", "Your special day deserves a special look!", "LOOK 2"),
    (U + "5137212a-image.jpg", None, None),
]
REVEAL_T = [38.9, 41.6, 44.3, 47.0, 49.4]
LAVENDER = U + "26c7ed5d-image.webp"  # Madhu Makeovers client -> portfolio gallery
# Madhu Makeovers portfolio (purple/orange checked saree set deliberately excluded)
PORTFOLIO = [
    (U + "c64425f5-image.webp", 1320),   # crop away burned-in "BRIDAL LOOK" text
    (U + "2c9b5c4b-image.webp", None),
    (U + "a6b66ea5-image.webp", None),
    (U + "f473f0d7-image.webp", 1395),   # crop away "FINAL LOOK ..." text
    (U + "23909b0d-image.webp", None),
    (LAVENDER, None),
]

W, H, FPS = 1080, 1920, 30
DUR = 53.0
IVORY = (255, 250, 244)
MAROON = (112, 24, 48)
GOLD = (201, 160, 88)
BLUSH_TOP, BLUSH_BOT = (252, 236, 236), (243, 214, 220)


def font(name, size, var=None):
    f = ImageFont.truetype(FONTS + name, size)
    if var:
        f.set_variation_by_name(var)
    return f


def ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def env(t, a, b, fin=0.45, fout=0.35):
    """0..1 visibility envelope for [a,b]."""
    if t < a or t > b:
        return 0.0
    return min(ease_out((t - a) / fin), ease((b - t) / fout))


# ---------------------------------------------------------------- drawing utils
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


@functools.lru_cache(None)
def emoji_img(ch, h):
    f = ImageFont.truetype(EMOJI_FONT, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


def sparkle(draw, cx, cy, r, col):
    pts = []
    for i in range(8):
        a = i * math.pi / 4 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    draw.polygon(pts, fill=col)


def is_emoji(ch):
    return ord(ch) > 0x2600


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.getlength(test) <= maxw or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def text_line(draw_im, x, y, line, f, fill):
    """Draw a line that may end with emoji; returns width."""
    d = ImageDraw.Draw(draw_im)
    cx = x
    for seg_is_emoji, seg in split_emoji(line):
        if seg_is_emoji:
            for ch in seg:
                e = emoji_img(ch, int(f.size * 0.9))
                draw_im.alpha_composite(e, (int(cx + 4), int(y + f.size * 0.18)))
                cx += e.width + 8
        else:
            d.text((cx, y), seg, font=f, fill=fill)
            cx += f.getlength(seg)
    return cx - x


def split_emoji(s):
    out = []
    for ch in s:
        e = is_emoji(ch) or ch == "️"
        if ch == "️":
            continue
        if out and out[-1][0] == e:
            out[-1][1] += ch
        else:
            out.append([e, ch])
    return out


def line_width(line, f):
    w = 0
    for e, seg in split_emoji(line):
        w += sum(emoji_img(c, int(f.size * 0.9)).width + 12 for c in seg) if e else f.getlength(seg)
    return w


@functools.lru_cache(None)
def caption_card(text, size=58, maxw=860, style="ivory", sub=None):
    """Elegant caption card: ivory glass, maroon serif, gold hairline + sparkles."""
    f = font("PlayfairDisplay.ttf", size, "SemiBold")
    fs = font("Montserrat.ttf", 30, "Medium")
    lines = wrap(text, f, maxw)
    lh = int(size * 1.28)
    tw = max(line_width(l, f) for l in lines)
    padx, pady = 58, 44
    sub_h = 54 if sub else 0
    cw = int(max(tw, fs.getlength(sub.upper()) * 1.1 if sub else 0) + padx * 2)
    ch = int(lh * len(lines) + pady * 2 + sub_h)
    pad = 40
    im = Image.new("RGBA", (cw + pad * 2, ch + pad * 2), (0, 0, 0, 0))
    # soft shadow
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 10, pad + cw, pad + ch + 10), 38, fill=(60, 10, 25, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im)
    if style == "ivory":
        bg, fg, subc = IVORY + (236,), MAROON, (150, 110, 60)
    else:
        bg, fg, subc = (70, 16, 36, 215), IVORY, GOLD
    d.rounded_rectangle((pad, pad, pad + cw, pad + ch), 38, fill=bg)
    d.rounded_rectangle((pad + 10, pad + 10, pad + cw - 10, pad + ch - 10), 30, outline=GOLD + (230,), width=2)
    y = pad + pady - 6
    for l in lines:
        lw = line_width(l, f)
        text_line(im, pad + (cw - lw) / 2, y, l, f, fg)
        y += lh
    if sub:
        st = sub.upper()
        sw = fs.getlength(st) + 6 * len(st) * 0.0
        d.text((pad + (cw - sw) / 2, y + 6), st, font=fs, fill=subc)
    # sparkles at corners
    sparkle(d, pad + cw - 14, pad + 14, 22, GOLD + (255,))
    sparkle(d, pad + cw - 44, pad + 2, 9, GOLD + (255,))
    sparkle(d, pad + 16, pad + ch - 14, 14, GOLD + (255,))
    return im


def wipe_alpha(im, p, feather=0.25):
    """Left-to-right feathered reveal, p in 0..1."""
    if p >= 1:
        return im
    a = np.asarray(im).copy()
    w = a.shape[1]
    xs = np.linspace(0, 1, w)
    edge = p * (1 + feather)
    m = np.clip((edge - xs) / feather, 0, 1)
    a[..., 3] = (a[..., 3] * m[None, :]).astype(np.uint8)
    return Image.fromarray(a)


def fade(im, a):
    if a >= 0.999:
        return im
    arr = np.asarray(im).copy()
    arr[..., 3] = (arr[..., 3] * a).astype(np.uint8)
    return Image.fromarray(arr)


def place_caption(canvas, card, t, a, b, cy, wipe=True):
    v = env(t, a, b)
    if v <= 0:
        return
    p = ease_out((t - a) / 0.9)
    im = card
    if wipe:
        im = wipe_alpha(im, p)
    im = fade(im, v)
    dy = int((1 - ease_out((t - a) / 0.5)) * 40)
    canvas.alpha_composite(im, ((W - im.width) // 2, int(cy - im.height / 2 + dy)))


def rounded_mask(size, r):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), r, fill=255)
    return m


def framed(im, r=34, border=5, shadow=True):
    """Rounded photo/video card with gold border and soft shadow."""
    w, h = im.size
    pad = 36
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 12, pad + w, pad + h + 12), r, fill=(50, 10, 20, 110))
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(out).rounded_rectangle((pad - border, pad - border, pad + w + border - 1, pad + h + border - 1), r + border, fill=GOLD + (255,))
    rim = im.convert("RGBA")
    out.paste(rim, (pad, pad), rounded_mask((w, h), r))
    return out


def gradient_bg():
    a = np.linspace(0, 1, H)[:, None, None]
    top, bot = np.array(BLUSH_TOP), np.array(BLUSH_BOT)
    g = (top * (1 - a) + bot * a) * np.ones((1, W, 1))
    im = Image.fromarray(g.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    # faint decorative sparkles
    rng = np.random.default_rng(7)
    for _ in range(26):
        x, y, r = rng.integers(0, W), rng.integers(0, H), rng.integers(5, 14)
        sparkle(d, x, y, r, GOLD + (110,))
    return im


# ---------------------------------------------------------------- media loading
def read_video(path, w, h, max_frames=None):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}:flags=lanczos,fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)


def load_photo(path, crop_bottom=None):
    im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    if crop_bottom:
        im = im.crop((0, 0, im.width, crop_bottom))
    return im


PIP_W, PIP_H = 400, 711
broll_hair = [Image.fromarray(f) for f in read_video(BROLL_HAIR, PIP_W, PIP_H)]
broll_mehndi = [Image.fromarray(f) for f in read_video(BROLL_MEHNDI, PIP_W, PIP_H)]
broll_prep = [Image.fromarray(f) for f in read_video(BROLL_PREP, PIP_W, PIP_H)]

BG = gradient_bg()

# portfolio gallery columns
COLW = 450


def build_column(items):
    cards = []
    for p, cb in items:
        im = load_photo(p, cb)
        h = int(im.height * COLW / im.width)
        cards.append(framed(im.resize((COLW, h), Image.LANCZOS), r=30, border=4))
    gap = -30
    total = sum(c.height + gap for c in cards)
    col = Image.new("RGBA", (cards[0].width, total * 2), (0, 0, 0, 0))
    y = 0
    for rep in range(2):
        for c in cards:
            col.alpha_composite(c, (0, y))
            y += c.height + gap
    return col, total


colA, loopA = build_column([PORTFOLIO[0], PORTFOLIO[2], PORTFOLIO[4]])
colB, loopB = build_column([PORTFOLIO[1], PORTFOLIO[5], PORTFOLIO[3], PORTFOLIO[4]])

# reveal photos: shown whole (no crop of the person), on a soft blurred backdrop
def reveal_assets(path):
    src = load_photo(path)
    maxw, maxh = W - 100, 1450
    sc = min(maxw / src.width, maxh / src.height)
    card = framed(src.resize((int(src.width * sc), int(src.height * sc)), Image.LANCZOS), r=36, border=5)
    bg = ImageOps.fit(src, (W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
    bg = Image.blend(bg, Image.new("RGB", (W, H), (60, 20, 40)), 0.35).convert("RGBA")
    return card, bg


REVEAL_ASSETS = [reveal_assets(p) for p, _, _ in REVEAL]


# ---------------------------------------------------------------- scenes
import json
FACE = json.load(open(sys.argv[0].rsplit("/", 1)[0] + "/face_track.json"))
CUR_T = [0.0]


def speaker_bubble(main_im, d=300):
    """Circular face bubble, centred on the tracked face every frame."""
    fx, fy, fs = FACE[min(len(FACE) - 1, int(round(CUR_T[0] * FPS)))]
    side = fs * 1.4
    cx, cy = fx, fy - fs * 0.04
    x0 = min(max(0, cx - side / 2), W - side)
    y0 = min(max(0, cy - side / 2), H - side)
    face = main_im.resize((d, d), Image.LANCZOS, box=(x0, y0, x0 + side, y0 + side)).convert("RGBA")
    m = Image.new("L", (d, d), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
    out = Image.new("RGBA", (d + 60, d + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse((24, 34, d + 36, d + 46), fill=(50, 10, 20, 120))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    ImageDraw.Draw(out).ellipse((22, 22, d + 38, d + 38), fill=GOLD + (255,))
    out.paste(face, (30, 30), m)
    return out


SEARCH_ITEMS = [
    ("Bridal makeup ideas for South Indian weddings", "Inspiration · saree draping, jewellery & hair", False),
    ("Top bridal makeup looks this wedding season", "Soft glam · HD finish · natural glow", False),
    ("Madhu Makeovers – Bridal & Party Makeup Artist", "Makeup matched to your skin tone · proper cleansing & skin prep", True),
    ("Pre-bridal skincare routine: what to start now", "Cleansing, hydration and prep tips", False),
    ("Wedding hairstyles with jasmine flowers", "Braids, buns and floral jadas", False),
]


@functools.lru_cache(None)
def search_list_img():
    ft = font("Inter.ttf", 38, "SemiBold")
    fsn = font("Inter.ttf", 29, "Regular")
    fu = font("Inter.ttf", 25, "Regular")
    w = 860
    item_h = 230
    im = Image.new("RGBA", (w, item_h * len(SEARCH_ITEMS) + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, (title, snip, hi) in enumerate(SEARCH_ITEMS):
        y = i * item_h + 20
        if hi:
            d.rounded_rectangle((0, y - 12, w, y + item_h - 28), 26, fill=(255, 246, 240, 255))
        d.ellipse((24, y + 8, 64, y + 48), fill=(MAROON if hi else (200, 200, 205)) + (255,))
        if hi:
            d.text((44, y + 28), "M", font=font("PlayfairDisplay.ttf", 26, "Bold"), fill=IVORY, anchor="mm")
        d.text((80, y + 12), "madhumakeovers" if hi else "beauty-inspiration", font=fu, fill=(95, 99, 104))
        lines = wrap(title, ft, w - 60)
        yy = y + 62
        for l in lines[:2]:
            d.text((24, yy), l, font=ft, fill=(26, 13, 171) if not hi else MAROON)
            yy += 46
        for l in wrap(snip, fsn, w - 60)[:2]:
            d.text((24, yy + 4), l, font=fsn, fill=(77, 81, 86))
            yy += 38
    return im, item_h


def scene_search(t, main_im):
    """12.0-15.8: Google search scroll -> Madhu Makeovers."""
    a, b = 12.0, 15.8
    lt = t - a
    canvas = BG.copy()
    canvas.alpha_composite(speaker_bubble(main_im, 260), (50, 70))
    ImageDraw.Draw(canvas).text((380, 175), "How we found her…", font=font("PlayfairDisplay-Italic.ttf", 50, "Medium Italic"), fill=MAROON)
    # card
    cx0, cy0, cw_, ch_ = 70, 420, 940, 1130
    slide = int((1 - ease_out(lt / 0.5)) * 160)
    card = Image.new("RGBA", (cw_ + 80, ch_ + 80), (0, 0, 0, 0))
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((40, 52, 40 + cw_, 52 + ch_), 44, fill=(60, 10, 25, 90))
    card.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20)))
    inner = Image.new("RGBA", (cw_, ch_), (255, 255, 255, 255))
    d = ImageDraw.Draw(inner)
    # wordmark
    gf = font("Inter.ttf", 72, "SemiBold")
    word, cols = "Google", [(66, 133, 244), (234, 67, 53), (251, 188, 5), (66, 133, 244), (52, 168, 83), (234, 67, 53)]
    gx = (cw_ - gf.getlength(word)) / 2
    for ch, c in zip(word, cols):
        d.text((gx, 36), ch, font=gf, fill=c)
        gx += gf.getlength(ch)
    # search bar with typing
    d.rounded_rectangle((40, 150, cw_ - 40, 250), 50, fill=(255, 255, 255), outline=(218, 220, 224), width=3)
    d.ellipse((78, 182, 112, 216), outline=(154, 160, 166), width=4)
    d.line((108, 212, 122, 226), fill=(154, 160, 166), width=5)
    q = "bridal makeup artist near me"
    n = int(len(q) * min(1, max(0, (lt - 0.25) / 1.0)))
    qf = font("Inter.ttf", 38, "Regular")
    d.text((145, 178), q[:n], font=qf, fill=(32, 33, 36))
    if (int(lt * 4) % 2 == 0) or n < len(q):
        cx_ = 145 + qf.getlength(q[:n]) + 4
        d.line((cx_, 182, cx_, 224), fill=(66, 133, 244), width=3)
    # results scroll
    lst, ih = search_list_img()
    p = ease((lt - 1.4) / 1.3)
    target = 2 * ih - 110
    off = int(p * target)
    vis_top = 290
    res_alpha = ease((lt - 1.2) / 0.3)
    region = Image.new("RGBA", (cw_, ch_ - vis_top), (0, 0, 0, 0))
    region.alpha_composite(lst, (40, -off + 10))
    # highlight glow on Madhu result after scroll lands
    hl = ease((lt - 2.75) / 0.35)
    if hl > 0:
        y = 2 * ih + 20 - off + 10 - 12
        gd = ImageDraw.Draw(region)
        gd.rounded_rectangle((34, y - 4, cw_ - 34, y + ih - 12), 28, outline=GOLD + (int(255 * hl),), width=5)
        # tap ripple
        rt = lt - 3.0
        if rt > 0:
            r = 20 + rt * 160
            al = int(max(0, 1 - rt / 0.7) * 160)
            cxp, cyp = cw_ - 170, y + 110
            gd.ellipse((cxp - r, cyp - r, cxp + r, cyp + r), outline=MAROON + (al,), width=6)
            gd.ellipse((cxp - 22, cyp - 22, cxp + 22, cyp + 22), fill=MAROON + (int(al * 0.8),))
    # fade at the bottom of the scroll region
    ra = np.asarray(region).copy()
    fadeh = 120
    ra[-fadeh:, :, 3] = (ra[-fadeh:, :, 3] * np.linspace(1, 0, fadeh)[:, None]).astype(np.uint8)
    ra[:50, :, 3] = (ra[:50, :, 3] * np.linspace(0, 1, 50)[:, None]).astype(np.uint8)
    region = fade(Image.fromarray(ra), res_alpha)
    inner.alpha_composite(region, (0, vis_top))
    card.paste(inner, (40, 40), rounded_mask((cw_, ch_), 44))
    canvas.alpha_composite(card, (cx0 - 40, cy0 - 40 + slide))
    place_caption(canvas, caption_card("Found through Google, loved for the experience!", 54, 820), t, a + 0.6, b + 0.4, 1715)
    return canvas


def scene_gallery(t, main_im, a, b, caption, sub=None, direction=1):
    lt = t - a
    canvas = BG.copy()
    speed = 210  # px/s
    offA = (lt * speed + 200) % loopA
    offB = (lt * speed * 0.8 + 600) % loopB
    if direction < 0:
        offA, offB = loopA - offA, loopB - offB
    xA, xB = 40 - 36, W - 40 - COLW - 36
    canvas.alpha_composite(colA.crop((0, int(offA), colA.width, int(offA) + H)), (xA, 0))
    canvas.alpha_composite(colB.crop((0, int(loopB - offB), colB.width, int(loopB - offB) + H)), (xB, 0))
    # top & bottom blush fade for readability
    ov = np.zeros((H, W, 4), np.uint8)
    ov[..., :3] = BLUSH_BOT
    alpha = np.zeros(H)
    alpha[:420] = np.linspace(235, 0, 420)
    alpha[-560:] = np.linspace(0, 235, 560)
    ov[..., 3] = alpha[:, None].astype(np.uint8)
    canvas.alpha_composite(Image.fromarray(ov))
    canvas.alpha_composite(speaker_bubble(main_im, 240), (46, 60))
    d = ImageDraw.Draw(canvas)
    d.text((350, 120), "Madhu Makeovers", font=font("PlayfairDisplay.ttf", 58, "Bold"), fill=MAROON)
    d.text((354, 200), "BRIDAL  PORTFOLIO", font=font("Montserrat.ttf", 30, "SemiBold"), fill=(150, 110, 60))
    sparkle(d, 1010, 150, 22, GOLD + (255,))
    place_caption(canvas, caption_card(caption, 56, 840, sub=sub), t, a + 0.35, b + 0.3, 1690)
    return canvas


def pip_frames(lt_clip, frames):
    i = min(len(frames) - 1, int(lt_clip * FPS))
    return frames[i]


BROLL_PLAN = [  # (start, end, frames, clip_offset_s, label)
    (19.0, 21.4, broll_prep, 0.0, "Makeup that complements your skin tone"),
    (21.4, 23.7, broll_prep, 4.0, "It's not just makeup, it's skin preparation!"),
    (23.7, 25.6, broll_mehndi, 0.0, "Beauty begins with the right skin preparation"),
    (25.6, 27.45, broll_hair, 2.0, "Every detail matters ✨"),
]


@functools.lru_cache(None)
def side_label(text, sub=None):
    f = font("PlayfairDisplay.ttf", 50, "SemiBold")
    lines = wrap(text, f, 400)
    w, lh = 520, 64
    h = lh * len(lines) + 90 + (50 if sub else 0)
    im = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((30, 40, 30 + w, 40 + h), 34, fill=(60, 10, 25, 90))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((30, 30, 30 + w, 30 + h), 34, fill=IVORY + (238,))
    d.line((70, 66, 150, 66), fill=GOLD, width=4)
    sparkle(d, 172, 66, 12, GOLD + (255,))
    y = 92
    for l in lines:
        text_line(im, 70, y, l, f, MAROON)
        y += lh
    if sub:
        text_line(im, 70, y + 4, sub, font("PlayfairDisplay-Italic.ttf", 40, "Italic"), (150, 110, 60))
    return im


def scene_broll(t, canvas):
    for i, (a, b, frames, off, label) in enumerate(BROLL_PLAN):
        if not (a <= t < b + 0.3):
            continue
        first = i == 0
        last = i == len(BROLL_PLAN) - 1
        fin = 0.4 if first else 0.25
        fout = 0.35 if last else 0.01
        v = env(t, a, b + (0.3 if not last else 0), fin, fout if last else 0.3)
        fr = pip_frames(t - a + off, frames)
        card = framed(fr, r=30, border=5)
        s = 0.92 + 0.08 * ease_out((t - a) / 0.45) if first or True else 1
        if s < 0.999:
            card = card.resize((int(card.width * s), int(card.height * s)), Image.BICUBIC)
        dx = int((1 - ease_out((t - a) / 0.45)) * 80)
        x = W - 40 - card.width + 36 + dx + int((1 - s) * card.width / 2)
        y = 1095 - 36 + int((1 - s) * card.height / 2)
        canvas.alpha_composite(fade(card, v), (x, y))
        lab = side_label(label)
        lv = env(t, a + 0.15, b, 0.5, 0.25)
        if lv > 0:
            lab2 = wipe_alpha(lab, ease_out((t - a - 0.15) / 0.8))
            ly = int((1 - ease_out((t - a - 0.15) / 0.5)) * 30)
            canvas.alpha_composite(fade(lab2, lv), (14, 1250 + ly))
    return canvas


def reveal_frame(i, t):
    card, bg = REVEAL_ASSETS[i]
    a = REVEAL_T[i]
    b = REVEAL_T[i + 1] if i + 1 < len(REVEAL_T) else 53.5
    frame = bg.copy()
    z = 1.0 + 0.035 * ease((t - a) / (b - a + 0.6))
    c = card.resize((int(card.width * z), int(card.height * z)), Image.BICUBIC)
    top = 100 + (1450 - card.height) // 2 + 36 - 36
    frame.alpha_composite(c, ((W - c.width) // 2, top + (card.height - c.height) // 2))
    g = np.zeros((H, W, 4), np.uint8)
    g[..., :3] = (40, 8, 22)
    al = np.zeros(H)
    al[-640:] = np.linspace(0, 215, 640)
    g[..., 3] = al[:, None].astype(np.uint8)
    frame.alpha_composite(Image.fromarray(g))
    _, title, sub = REVEAL[i]
    if title:
        # keep the caption steady across consecutive photos with the same title
        ca = a
        while ca > REVEAL_T[0] and REVEAL[REVEAL_T.index(ca) - 1][1] == title:
            ca = REVEAL_T[REVEAL_T.index(ca) - 1]
        cb = b
        place_caption(frame, reveal_title(title, sub), t, ca + 0.5, cb + 0.6, 1650)
    else:
        place_caption(frame, end_card(), t, a + 0.3, 53.6, 1640)
    return frame


def scene_reveal(t, _=None):
    """38.9-53: her own makeover photos (final section only)."""
    i = max(k for k, x in enumerate(REVEAL_T) if t >= x)
    frame = reveal_frame(i, t)
    if i > 0 and t - REVEAL_T[i] < 0.5:
        prev = reveal_frame(i - 1, t)
        frame = Image.blend(prev, frame, ease((t - REVEAL_T[i]) / 0.5))
    lt = t - REVEAL_T[0]
    if 0 <= lt < 0.7:
        fl = math.sin(math.pi * lt / 0.7) * 0.55
        frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 240, 215, 255)), fl)
    return frame


@functools.lru_cache(None)
def reveal_title(title, sub):
    f = font("PlayfairDisplay.ttf", 64, "SemiBold")
    fs = font("Montserrat.ttf", 30, "SemiBold")
    lines = wrap(title, f, 900)
    lh = 80
    h = lh * len(lines) + 120
    im = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    st = sub
    d.text(((W - fs.getlength(st)) / 2, 0), st, font=fs, fill=GOLD)
    d.line((W / 2 - 220, 56, W / 2 - 40, 56), fill=GOLD, width=2)
    d.line((W / 2 + 40, 56, W / 2 + 220, 56), fill=GOLD, width=2)
    sparkle(d, W / 2, 56, 14, GOLD + (255,))
    y = 84
    for l in lines:
        text_line(im, (W - line_width(l, f)) / 2, y, l, f, IVORY)
        y += lh
    return im


@functools.lru_cache(None)
def end_card():
    return caption_card("Madhu Makeovers", 76, 860, style="dark", sub="Bridal · Party · Makeovers  —  follow for more")


# ---------------------------------------------------------------- main loop
def speaker_caption(t, canvas):
    place_caption(canvas, caption_card("Every bride deserves her dream look ✨", 58, 820), t, 0.3, 6.2, 1600)
    place_caption(canvas, caption_card("One day. One look. A lifetime of memories.", 54, 820), t, 6.5, 11.9, 1600)
    place_caption(canvas, caption_card("And bridal sisters deserve pampering too!", 56, 820), t, 27.5, 30.6, 1600)
    place_caption(canvas, caption_card("A little extra pampering for the bridal sister too! 💄", 52, 860, sub="wait for my reveal at the end"), t, 30.7, 33.55, 1600)


def compose(t, main_arr):
    CUR_T[0] = t
    main_im = Image.fromarray(main_arr)
    if 12.0 <= t < 15.8:
        out = scene_search(t, main_im)
    elif 15.8 <= t < 18.95:
        out = scene_gallery(t, main_im, 15.8, 18.95, "Loved her approach from the very first look")
    elif 33.55 <= t < 38.9:
        out = scene_gallery(t, main_im, 33.55, 38.9, "Beautiful looks. Countless compliments. 💕", sub="real Madhu Makeovers brides", direction=-1)
    elif t >= 38.9:
        out = scene_reveal(t, None)
    else:
        out = main_im.convert("RGBA")
        out = scene_broll(t, out)
        speaker_caption(t, out)
    # transitions in/out of full-screen scenes: quick soft cross-dissolve
    for edge in (12.0, 15.8, 18.95, 33.55):
        if edge <= t < edge + 0.3:
            k = ease((t - edge) / 0.3)
            prev = compose_prev(edge - 1 / FPS, main_arr)
            out = Image.blend(prev, out, k)
    return out.convert("RGB")


def compose_prev(t, main_arr):
    main_im = Image.fromarray(main_arr)
    if 12.0 <= t < 15.8:
        return scene_search(t, main_im)
    if 15.8 <= t < 18.95:
        return scene_gallery(t, main_im, 15.8, 18.95, "Loved her approach from the very first look")
    out = main_im.convert("RGBA")
    out = scene_broll(t, out)
    speaker_caption(t, out)
    return out


def main():
    out = sys.argv[1]
    preview = None
    if "--preview" in sys.argv:
        preview = [float(x) for x in sys.argv[sys.argv.index("--preview") + 1].split(",")]
    frames = read_video(MAIN, W, H)
    if preview:
        want = {int(round(p * FPS)): p for p in preview}
        for i, fr in enumerate(frames):
            if i in want:
                compose(i / FPS, fr).save(f"{out}_{want[i]:.1f}.jpg", quality=88)
            if i > max(want):
                break
        return
    enc = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", MAIN, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
        "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-movflags", "+faststart",
        "-shortest", out], stdin=subprocess.PIPE)
    for i, fr in enumerate(frames):
        t = i / FPS
        if t >= DUR:
            break
        enc.stdin.write(compose(t, fr).tobytes())
        if i % 150 == 0:
            print("frame", i, flush=True)
    enc.stdin.close()
    enc.wait()


if __name__ == "__main__":
    main()
