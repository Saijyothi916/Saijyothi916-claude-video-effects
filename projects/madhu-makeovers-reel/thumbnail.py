import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
sys.argv = ["reel.py"]
from reel import *
import cv2

def face_crop(path, cw, ch, scale):
    im = load_photo(path)
    arr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
    s = 1000 / max(im.size)
    small = cv2.resize(arr, (int(im.width * s), int(im.height * s)))
    det = cv2.FaceDetectorYN.create("/home/user/Saijyothi916-claude-video-effects/models/yunet.onnx", "", (small.shape[1], small.shape[0]), 0.6)
    _, faces = det.detect(small)
    x, y, w, h = max(faces, key=lambda r: r[2] * r[3])[:4] / s
    fx, fy = x + w / 2, y + h / 2
    bw = min(im.width, h * scale * cw / ch)
    bh = bw * ch / cw
    if bh > im.height:
        bh = im.height; bw = bh * cw / ch
    x0 = min(max(0, fx - bw / 2), im.width - bw)
    y0 = min(max(0, fy - bh * 0.33), im.height - bh)
    return im.resize((cw, ch), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))

cv = gradient_bg()
d = ImageDraw.Draw(cv)
CW, CH = 440, 470
photos = [(U + "47fc492d-image.jpg", 4.2), (U + "e11df74a-image.png", 4.2),
          (U + "a7864fd8-image.jpg", 5.0), (U + "32da885b-image.jpg", 5.0)]
pos = [(85, 470), (W - 85 - CW, 470), (85, 470 + CH + 34), (W - 85 - CW, 470 + CH + 34)]
angs = [-2.2, 2.2, 2.2, -2.2]
for (p, sc), (x, y), a in zip(photos, pos, angs):
    c = framed(face_crop(p, CW, CH, sc), r=30, border=6).rotate(a, resample=Image.BICUBIC, expand=True)
    cv.alpha_composite(c, (x - (c.width - CW) // 2, y - (c.height - CH) // 2))
# centre sparkle medallion
sparkle(d, W / 2, 470 + CH + 17, 30, GOLD + (255,))

fs = font("Montserrat.ttf", 34, "SemiBold")
t1 = "MY SISTER'S WEDDING DIARIES"
d.text(((W - fs.getlength(t1)) / 2, 255), t1, font=fs, fill=(150, 110, 60))
sparkle(d, (W - fs.getlength(t1)) / 2 - 34, 275, 14, GOLD + (255,))
sparkle(d, (W + fs.getlength(t1)) / 2 + 34, 275, 14, GOLD + (255,))
fb = font("PlayfairDisplay.ttf", 90, "Bold")
line = "Bridal sister glow-up ✨"
text_line(cv, (W - line_width(line, fb)) / 2, 305, line, fb, MAROON)

c = caption_card("Makeover by Madhu Makeovers", 56, 860, sub="found her on Google!")
cv.alpha_composite(c, ((W - c.width) // 2, 1420))
cv.convert("RGB").save("/home/user/Saijyothi916-claude-video-effects/madhu-makeovers-thumbnail.jpg", quality=95)
