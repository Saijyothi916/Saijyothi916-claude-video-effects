import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
sys.argv = ["reel.py"]
from reel import *

cv = gradient_bg()
d = ImageDraw.Draw(cv)

# portfolio cards fanned behind
def tilted(path, crop, w, ang):
    im = load_photo(path, crop)
    im = im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)
    return framed(im, r=28, border=5).rotate(ang, resample=Image.BICUBIC, expand=True)

L = tilted(PORTFOLIO[1][0], None, 380, 8)
R = tilted(PORTFOLIO[2][0], None, 380, -8)
cv.alpha_composite(L, (-95, 540))
cv.alpha_composite(R, (W - R.width + 95, 540))

# her talking frame, centred
me = Image.open("frames/s_13.png").convert("RGB").crop((150, 110, 930, 1140))
me = me.resize((540, int(me.height * 540 / me.width)), Image.LANCZOS)
mc = framed(me, r=36, border=7)
cv.alpha_composite(mc, ((W - mc.width) // 2, 490))

# headline
fs = font("Montserrat.ttf", 34, "SemiBold")
t1 = "MY SISTER'S WEDDING DIARIES"
d.text(((W - fs.getlength(t1)) / 2, 262), t1, font=fs, fill=(150, 110, 60))
sparkle(d, (W - fs.getlength(t1)) / 2 - 34, 282, 14, GOLD + (255,))
sparkle(d, (W + fs.getlength(t1)) / 2 + 34, 282, 14, GOLD + (255,))
fb = font("PlayfairDisplay.ttf", 90, "Bold")
line = "Found her on Google ✨"
text_line(cv, (W - line_width(line, fb)) / 2, 320, line, fb, MAROON)

# bottom card
card = caption_card("Bridal makeup by Madhu Makeovers", 62, 620, sub="+ my own makeover reveal")
cv.alpha_composite(card, ((W - card.width) // 2, 1265))

cv.convert("RGB").save(sys.argv_out if False else "/home/user/Saijyothi916-claude-video-effects/madhu-makeovers-thumbnail.jpg", quality=95)
