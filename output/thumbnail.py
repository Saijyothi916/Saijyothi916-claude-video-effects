import sys, math
sys.path.insert(0, __import__('os').path.dirname(__file__))  # glassreel.py sits next to this file
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from glassreel import glass, over, emoji, text_img, pill, row, W, H, GOLD, PINK, SKILL, TE

src, t, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
cap = cv2.VideoCapture(src)
cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
ok, fr = cap.read()
# gentle push-in on the face, framed a little higher so the title has room below
z, cx, cy = 1.08, 540, 640
M = np.float32([[z, 0, cx - z * cx], [0, z, cy - z * cy + 10]])
fr = cv2.warpAffine(fr, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
f = fr.astype(np.float32)

# cinematic gradient: darken bottom for the title, a touch at the top
yy = np.linspace(0, 1, H)[:, None, None]
f *= 1 - 0.55 * np.clip((yy - 0.5) / 0.5, 0, 1) ** 1.3
f *= 1 - 0.30 * np.clip((0.12 - yy) / 0.12, 0, 1)
# soft colour glow behind the card
glow = np.zeros_like(f)
cv2.ellipse(glow, (540, 1330), (520, 260), 0, 0, 360, (190, 90, 255), -1)
glow = cv2.GaussianBlur(glow, (0, 0), 120)
f = f + glow * 0.22

def big(s, size, fontfile, fill_top, fill_bot, var=None, glowc=None):
    fnt = ImageFont.truetype(fontfile, size)
    if var:
        fnt.set_variation_by_name(var)
    l, tp, r, b = fnt.getbbox(s)
    pad = 30
    w, h = r - l + 2 * pad, b - tp + 2 * pad
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).text((pad - l, pad - tp), s, font=fnt, fill=255)
    grad = np.zeros((h, w, 4), np.uint8)
    g = np.linspace(0, 1, h)[:, None]
    for k in range(3):
        grad[..., k] = (fill_top[k] * (1 - g) + fill_bot[k] * g).astype(np.uint8)
    grad[..., 3] = np.asarray(m)
    im = Image.fromarray(grad, 'RGBA')
    base = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 0.6))
    base = Image.alpha_composite(base, sh.transform((w, h), Image.AFFINE, (1, 0, 0, 0, 1, -6)))
    if glowc:
        gl = Image.new('RGBA', (w, h), glowc + (0,))
        gl.putalpha(m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: v * 0.7))
        base = Image.alpha_composite(base, gl)
    return Image.alpha_composite(base, im)

# top: series pill
p = pill('EPISODE 01  •  NEW SERIES', 34, fill=(255, 255, 255, 40), icon='🎬')
pw, ph = p.width + 24, p.height + 20
glass(f, 540 - pw / 2, 200, pw, ph, ph // 2, tint=(12, 10, 20), tint_a=0.40, blur=16)
over(f, p, 540 - p.width / 2, 200 + 10)

# floating glass icon bubbles beside the head
for (ic, x, y, s) in [('📈', 840, 520, 150), ('🎯', 90, 700, 130), ('💰', 870, 860, 120)]:
    glass(f, x, y, s, s, int(s * 0.3), tint=(255, 255, 255), tint_a=0.12, blur=16)
    e = np.asarray(emoji(ic, int(s * 0.56)))
    over(f, e, x + s / 2 - e.shape[1] / 2, y + s / 2 - e.shape[0] / 2)

# main glass title card
cw, chh, cy0 = 940, 520, 1090
glass(f, 540 - cw / 2, cy0, cw, chh, 56, tint=(20, 14, 40), tint_a=0.45, blur=34)
t1 = big('Welcome to', 66, f'{SKILL}/fonts/Montserrat.ttf', (255, 255, 255), (225, 220, 245), 'SemiBold')
over(f, t1, 540 - t1.width / 2, cy0 + 20)
t2 = big('META ADS', 196, f'{SKILL}/fonts/Anton-Regular.ttf', (255, 226, 140), (255, 160, 70), glowc=(255, 150, 60))
over(f, t2, 540 - t2.width / 2, cy0 + 88)
t3 = big('Series', 104, f'{SKILL}/fonts/PlayfairDisplay-Italic.ttf', (255, 160, 215), (230, 120, 255), glowc=(255, 100, 200))
over(f, t3, 540 - t3.width / 2, cy0 + 300)
te, _, _ = text_img('మెటా యాడ్స్ సిరీస్ కి స్వాగతం!', 44, (240, 238, 255))
over(f, te, 540 - te.width / 2, cy0 + 425)

# chips row
chips = [pill('Facebook', 32, icon='📘', fill=(60, 110, 255, 110)), pill('Instagram', 32, icon='📸', fill=(255, 90, 160, 110)),
         pill('Targeting', 32, icon='🎯', fill=(110, 240, 170, 90))]
gap = 18
tot = sum(c.width for c in chips) + gap * 2
x = 540 - tot / 2
for c in chips:
    over(f, c, x, 1650)
    x += c.width + gap

# handle
hd = pill('@Jyo.analytics', 34, fill=(255, 255, 255, 30), icon='✨')
over(f, hd, 540 - hd.width / 2, 1760)

img = np.clip(f, 0, 255).astype(np.uint8)
cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 95])
