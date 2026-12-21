"""Reel cover 1080x1920: few followers, almost no views, still posting quality digital marketing content.
Key content kept inside the centre 1080x1350 band (y 285-1635) so the profile grid crop keeps it."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

FONTS = "/home/user/Saijyothi916-claude-video-effects/fonts/"
W, H = 1080, 1920
BG = (10, 14, 28)
GOLD = (255, 209, 102)
GREY = (190, 196, 210)
face_path, out_path = sys.argv[1], sys.argv[2]

def font(name, size): return ImageFont.truetype(FONTS + name, size)
def center(d, y, text, f, fill, **kw):
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill, **kw)

canvas = Image.new("RGB", (W, H), BG)

# photo: pushed down so the top is free for the headline
photo = Image.open(face_path).convert("RGB")
photo = ImageEnhance.Contrast(photo).enhance(1.08); photo = ImageEnhance.Brightness(photo).enhance(1.08); photo = ImageEnhance.Sharpness(photo).enhance(1.6)
photo = ImageEnhance.Color(photo).enhance(1.1)
photo = photo.resize((960, int(960 * photo.height / photo.width)))
PY = 400
PX = (W - photo.width) // 2
edge = Image.new("L", photo.size, 255)
ed = ImageDraw.Draw(edge)
for x in range(110):
    v = int(255 * (x / 110) ** 1.5)
    ed.line([(x, 0), (x, photo.height)], fill=v); ed.line([(photo.width - 1 - x, 0), (photo.width - 1 - x, photo.height)], fill=v)
canvas.paste(photo, (PX, PY), edge)

# gradients: top fade into background, bottom darken for text
grad = Image.new("L", (1, H))
for y in range(H):
    if y < PY + 300: a = 255 if y < PY else int(255 * (1 - (y - PY) / 300) ** 1.6)
    elif y > 1330: a = int(240 * min(1, (y - 1330) / 220) ** 1.2)
    else: a = 0
    grad.putpixel((0, y), a)
canvas = Image.composite(Image.new("RGB", (W, H), BG), canvas, grad.resize((W, H)))

# soft gold glow behind the head
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(glow).ellipse((190, 520, 890, 1180), fill=(255, 190, 80, 60))
glow = glow.filter(ImageFilter.GaussianBlur(120))
canvas = Image.alpha_composite(canvas.convert("RGBA"), glow)
d = ImageDraw.Draw(canvas)

# ---------- headline ----------
center(d, 290, "FEW FOLLOWERS.", font("Anton-Regular.ttf", 92), GREY)
center(d, 390, "NO VIEWS.", font("Anton-Regular.ttf", 92), GREY)
f_big = font("PlayfairDisplay-Italic.ttf", 132)
center(d, 485, "Still showing up.", f_big, GOLD)
# underline swoosh
d.rounded_rectangle((250, 660, 830, 670), radius=5, fill=GOLD)

# ---------- floating "insights" cards ----------
def glass(box, radius=28):
    x0, y0, x1, y1 = box
    region = canvas.crop(box).filter(ImageFilter.GaussianBlur(18))
    canvas.paste(region, (x0, y0))
    over = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(over)
    od.rounded_rectangle(box, radius, fill=(255, 255, 255, 46), outline=(255, 255, 255, 120), width=2)
    return Image.alpha_composite(canvas, over)

canvas = glass((36, 860, 316, 1040))
canvas = glass((764, 1000, 1044, 1180))
d = ImageDraw.Draw(canvas)
f_lab, f_num = font("SpaceMono-Bold.ttf", 26), font("ArchivoBlack-Regular.ttf", 58)
d.text((62, 882), "REEL VIEWS", font=f_lab, fill=(235, 235, 245))
d.text((62, 920), "0", font=f_num, fill="white")
d.text((114, 945), "again", font=font("Inter.ttf", 30), fill=(255, 140, 140))
d.text((790, 1022), "TODAY", font=f_lab, fill=(235, 235, 245))
d.text((790, 1060), "Posted", font=font("ArchivoBlack-Regular.ttf", 46), fill="white")
# green tick
d.ellipse((976, 1118, 1020, 1162), fill=(52, 199, 89))
d.line([(986, 1141), (995, 1150), (1010, 1129)], fill="white", width=6, joint="curve")

# ---------- bottom ----------
center(d, 1415, "No viral luck. Just consistency.", font("Inter.ttf", 46), "white")
chips = ["CONSISTENT", "QUALITY", "DIGITAL MARKETING"]
f_chip = font("SpaceMono-Bold.ttf", 30)
widths = [d.textlength(c, font=f_chip) + 56 for c in chips]
x = (W - (sum(widths) + 24 * (len(chips) - 1))) / 2
for c, w in zip(chips, widths):
    fill = GOLD if c == "DIGITAL MARKETING" else (255, 255, 255)
    d.rounded_rectangle((x, 1495, x + w, 1561), radius=33, fill=fill)
    d.text((x + 28, 1507), c, font=f_chip, fill=BG)
    x += w + 24
center(d, 1590, "JYO ANALYTICS", font("SpaceMono-Bold.ttf", 30), (210, 214, 225))

canvas.convert("RGB").save(out_path, quality=93)
print("saved", out_path)
