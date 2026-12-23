#!/usr/bin/env python3
"""Reel cover (1080x1920) with a series day badge.

  make_cover.py VIDEO OUT.jpg --at 5.1 --day 1/50 --lines "META ADS|*8 METRICS|తప్పకుండా తెలుసుకోండి"

Lines are split with |, a leading * makes a line yellow. Each line is sized to fit.
All text stays inside the middle 1080x1440 that the profile grid shows.
"""
import argparse, io, re, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, features

F = Path(__file__).resolve().parent / "fonts"
W, H, X = 1080, 1920, 60
YEL, WHT, BLK = "#ffd700", "#ffffff", "#101010"
assert features.check("raqm"), "Pillow needs raqm to shape Telugu"


def runs(text, size):
    for r in re.findall(r"[\u0C00-\u0C7F\u200c\u200d ]+|[^\u0C00-\u0C7F\u200c\u200d]+", text):
        tel = re.search(r"[\u0C00-\u0C7F]", r)
        yield r, ImageFont.truetype(str(F / ("NotoSansTelugu-Black.ttf" if tel else "ArchivoBlack-Regular.ttf")), size)


def width(text, size):
    return sum(f.getlength(r) for r, f in runs(text, size))


def put(d, x, base, text, size, fill, stroke=0):
    for r, f in runs(text, size):
        d.text((x, base), r, font=f, fill=fill, anchor="ls", stroke_width=stroke, stroke_fill=BLK)
        x += f.getlength(r)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("video"); p.add_argument("out"); p.add_argument("--at", required=True)
p.add_argument("--day", required=True); p.add_argument("--lines", required=True)
o = p.parse_args()

png = subprocess.run(["ffmpeg", "-v", "error", "-ss", o.at, "-i", o.video, "-frames:v", "1", "-vf",
                      f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},unsharp=5:5:0.5",
                      "-c:v", "png", "-f", "image2pipe", "-"], check=True, capture_output=True).stdout
im = Image.open(io.BytesIO(png)).convert("RGB")
# darken behind the headline only, below the face
mask = Image.new("L", (1, H))
mask.putdata([int(225 * min(1, max(0, (y - 960) / 260))) for y in range(H)])
im.paste(Image.new("RGB", im.size, "#0a0d1c"), (0, 0), mask.resize((W, H)))
d = ImageDraw.Draw(im)

# day badge, top left, clear of the head
d.rounded_rectangle((X, 270, X + 270, 500), 26, fill=YEL)
for text, size, base in (("DAY", 72, 350), (o.day, 88, 455)):
    size = min(size, int(size * 230 / width(text, size)))
    put(d, X + 135 - width(text, size) / 2, base, text, size, BLK)

y = 1100
for line in o.lines.split("|"):
    fill, line = (YEL, line[1:]) if line.startswith("*") else (WHT, line)
    size = min(190, int(100 * (W - 2 * X) / width(line, 100)))
    y += int(size * 0.80)
    put(d, X, y, line, size, fill, 4)
    y += int(size * 0.22) + 14
if y > 1690:
    print("warning: text runs below the grid crop; use fewer lines")
im.save(o.out, quality=95)
