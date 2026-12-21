"""SQL journey cover 1080x1920: collage wall background, face tile in the centre, Jyo.analyst branding."""
import sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
FONTS = "/home/user/Saijyothi916-claude-video-effects/fonts/"
W, H = 1080, 1920
GOLD, NAVY = (255, 209, 102), (10, 14, 28)
wall_path, face_path, out = sys.argv[1:4]
def font(n, s): return ImageFont.truetype(FONTS + n, s)
def center(d, y, t, f, fill):
    d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=fill)

bg = Image.open(wall_path).convert("RGB").resize((W, H))
bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(2))).enhance(0.42)
canvas = bg.convert("RGBA")
# vignette band behind headline and caption
shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shade)
sd.rectangle((0, 250, W, 610), fill=(*NAVY, 170))
sd.rectangle((0, 1330, W, 1640), fill=(*NAVY, 170))
canvas = Image.alpha_composite(canvas, shade.filter(ImageFilter.GaussianBlur(30)))

# face tile like a printed photo on the wall
face = Image.open(face_path).convert("RGB").crop((140, 230, 940, 1030))
face = ImageEnhance.Sharpness(ImageEnhance.Brightness(face).enhance(1.08)).enhance(1.5).resize((640, 640))
TX, TY = (W - 640) // 2, 650
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(glow).rectangle((TX - 40, TY - 40, TX + 680, TY + 680), fill=(*GOLD, 140))
canvas = Image.alpha_composite(canvas, glow.filter(ImageFilter.GaussianBlur(45)))
d = ImageDraw.Draw(canvas)
d.rectangle((TX - 14, TY - 14, TX + 654, TY + 654), fill=(244, 240, 232))
canvas.paste(face, (TX, TY))
d = ImageDraw.Draw(canvas)
# play button on the tile
d.ellipse((TX + 540, TY + 540, TX + 620, TY + 620), fill=(*GOLD, 255))
d.polygon([(TX + 570, TY + 560), (TX + 570, TY + 600), (TX + 604, TY + 580)], fill=NAVY)

center(d, 285, "MY SQL", font("Anton-Regular.ttf", 160), "white")
center(d, 440, "JOURNEY", font("Anton-Regular.ttf", 120), GOLD)
center(d, 1365, "Nobody was watching.", font("PlayfairDisplay.ttf", 72), "white")
center(d, 1450, "I kept posting anyway.", font("PlayfairDisplay-Italic.ttf", 72), GOLD)
f = font("SpaceMono-Bold.ttf", 34)
label = "@jyo.analyst"
w = d.textlength(label, font=f) + 60
d.rounded_rectangle(((W - w) / 2, 1560, (W + w) / 2, 1624), radius=32, fill=GOLD)
center(d, 1569, label, f, NAVY)
canvas.convert("RGB").save(out, quality=93)
print("saved", out)
