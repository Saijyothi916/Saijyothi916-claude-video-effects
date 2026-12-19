import os, subprocess, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = "/tmp/claude-0/s/929532674688/scratchpad"
SRC = f"{S}/src"; B = f"{S}/build"; SEG = f"{B}/seg"; TXT = f"{B}/txt"
FONTS = "/home/user/Saijyothi916-claude-video-effects/fonts"
os.makedirs(SEG, exist_ok=True); os.makedirs(TXT, exist_ok=True)
W, H, FPS, XF = 1080, 1920, 30, 0.3

# file, start, out_len, slow, kicker, headline, crop_x(0..1 for landscape), native_gain
CLIPS = [
 ("IMG_8870.MOV", 8.0, 4.0, 1.0, "UTTAR PRADESH · INDIA", "TITLE", .5, .15),
 ("IMG_8866.MOV", 6.0, 2.6, 1.5, "DAWN", "Sunrise on the holy Ganga", .5, 0),
 ("IMG_0597.MOV", 30.0, 2.6, 1.0, None, None, .5, .2),
 ("IMG_0853.mov", 1.0, 2.4, 1.0, "BOAT RIDE", "Row out at first light", .35, .2),
 ("IMG_8878.MOV", 2.0, 2.5, 1.5, "WINTER VISITORS", "Feed the migrating gulls", .5, 0),
 ("IMG_0601.MOV", 0.3, 2.0, 1.5, None, None, .5, 0),
 ("video-2024_singular_display.MOV", 0.0, 2.8, 1.0, "DEEP DAAN", "Float a diya on the river", .5, .2),
 ("IMG_8190.MOV", 2.5, 2.4, 1.5, "THE GHATS", "84 ghats, one sacred river", .5, 0),
 ("IMG_0795.MOV", 1.0, 2.6, 1.5, "GHAT ART", "Walls painted with gods", .5, 0),
 ("IMG_8190.MOV", 8.5, 2.4, 1.5, "SPIRITUAL CAPITAL", "A temple at every turn", .5, 0),
 ("IMG_1028.MOV", 1.0, 2.2, 1.5, None, None, .5, 0),
 ("IMG_1067.MOV", 2.0, 2.4, 1.5, "HERITAGE", "Palaces of old Kashi", .5, 0),
 ("IMG_0455.MOV", 7.5, 2.6, 1.0, "MUST BUY", "Handwoven Banarasi silk", .43, .25),
 ("IMG_0384.MOV", 13.0, 2.2, 1.0, "STREET LIFE", "Where life moves slowly", .5, 0),
 ("IMG_8712.MOV", 4.0, 2.5, 1.5, "DUSK", "As the river turns gold…", .21, 0),
 ("IMG_8369.MOV", 1.0, 2.2, 1.5, None, None, .5, 0),
 ("IMG_8348.MOV", 1.5, 2.5, 1.0, "EVERY EVENING", "Ganga Aarti at Dashashwamedh", .43, .7),
 ("IMG_0430.MOV", 3.0, 2.6, 1.0, None, None, .82, .8),
 ("IMG_0416.MOV", 8.0, 2.4, 1.0, "THE RITUAL", "Fire, smoke & chants", .57, .8),
 ("IMG_0241.MOV", 10.0, 2.6, 1.0, None, None, .5, .8),
 ("IMG_8765.MOV", 3.0, 2.6, 1.0, "FOR CENTURIES", "A prayer of light", .65, .8),
 ("IMG_8367.MOV", 1.0, 2.4, 1.0, None, None, .5, .6),
 ("IMG_8723.MOV", 4.0, 4.0, 1.0, None, "END", .2, .3),
]

def font(name, size, wt=None):
    f = ImageFont.truetype(f"{FONTS}/{name}", size)
    if wt:
        try: f.set_variation_by_axes([wt])
        except Exception: pass
    return f

def spaced(d, xy, text, f, fill, spacing, anchor_center=True):
    widths = [d.textlength(c, font=f) for c in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = xy[0] - total / 2 if anchor_center else xy[0]
    for c, w in zip(text, widths):
        d.text((x, xy[1]), c, font=f, fill=fill); x += w + spacing
    return total

def shadowed(draw_fn):
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(sh), (0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(fg), None)
    return Image.alpha_composite(sh, fg)

GOLD = (250, 206, 120, 255); WHITE = (255, 255, 255, 255)

def lower_third(kicker, head, path):
    def draw(d, sh):
        y = 1330
        if kicker:
            f = font("Montserrat.ttf", 34, 700)
            spaced(d, (W / 2, y), kicker, f, sh or GOLD, 10)
            if not sh:
                d.line([(W/2 - 40, y + 52), (W/2 + 40, y + 52)], fill=GOLD, width=2)
        f2 = font("PlayfairDisplay-Italic.ttf", 70)
        tw = d.textlength(head, font=f2)
        if tw > W - 120: f2 = font("PlayfairDisplay-Italic.ttf", int(70 * (W - 120) / tw))
        d.text((W / 2, y + 120), head, font=f2, fill=sh or WHITE, anchor="mm")
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = np.zeros((H, W), np.uint8)
    for yy in range(1150, H): a[yy] = int(110 * min(1, (yy - 1150) / 300))
    grad.putalpha(Image.fromarray(a))
    Image.alpha_composite(grad, shadowed(draw)).save(path)

def title_card(kicker, path):
    def draw(d, sh):
        f = font("Montserrat.ttf", 32, 700); spaced(d, (W/2, 760), kicker, f, sh or GOLD, 10)
        f2 = font("PlayfairDisplay.ttf", 170); spaced(d, (W/2, 810), "VARANASI", f2, sh or WHITE, 6)
        f3 = font("PlayfairDisplay-Italic.ttf", 50)
        d.text((W/2, 1080), "One of the world's oldest living cities", font=f3, fill=sh or WHITE, anchor="mm")
        if not sh: d.line([(W/2 - 60, 1010), (W/2 + 60, 1010)], fill=GOLD, width=2)
    shadowed(draw).save(path)

def end_card(path):
    def draw(d, sh):
        f = font("Montserrat.ttf", 30, 700); spaced(d, (W/2, 700), "KASHI · BANARAS · VARANASI", f, sh or GOLD, 8)
        f2 = font("PlayfairDisplay-Italic.ttf", 92)
        d.text((W/2, 860), "Not just a city.", font=f2, fill=sh or WHITE, anchor="mm")
        d.text((W/2, 975), "A feeling.", font=f2, fill=sh or GOLD, anchor="mm")
        f3 = font("Montserrat.ttf", 32, 600)
        spaced(d, (W/2, 1120), "SAVE THIS FOR YOUR NEXT TRIP", f3, sh or WHITE, 5)
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 90))
    Image.alpha_composite(dim, shadowed(draw)).save(path)

def probe(f):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,color_transfer:stream_side_data=rotation", "-of", "json", f])
    s = json.loads(out)["streams"][0]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        if "rotation" in sd: rot = int(sd["rotation"])
    w, h = s["width"], s["height"]
    if abs(rot) == 90: w, h = h, w
    return w, h, s.get("color_transfer", "")

# Pre-render: scale-to-cover 1296x2304, then zoompan slowly to 1080x1920
PW, PH = 1296, 2304
def render_segment(i, c):
    fn, st, L, slow, kick, head, cx, ng = c
    path = f"{SRC}/{fn}"; w, h, trc = probe(path)
    out = f"{SEG}/{i:02d}.mp4"
    srclen = (L + XF) / slow + 0.1
    vf = []
    if trc in ("arib-std-b67", "smpte2084"):
        vf.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    vf.append(f"setpts={slow}*(PTS-STARTPTS)")
    vf.append(f"fps={FPS}")
    if w / h > PW / PH:  # wider: fit height, crop x
        vf.append(f"scale=-2:{PH}:flags=lanczos")
        vf.append(f"crop={PW}:{PH}:(iw-{PW})*{cx}:0")
    else:
        vf.append(f"scale={PW}:-2:flags=lanczos")
        vf.append(f"crop={PW}:{PH}:0:(ih-{PH})/2")
    n = int(round((L + XF) * FPS))
    zin = i % 2 == 0
    z = f"1.2+0.07*on/{n}" if zin else f"1.27-0.07*on/{n}"
    vf.append(f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
    # cinematic grade: warm highlights, teal-ish shadows, contrast, vignette, grain
    vf.append("eq=contrast=1.07:saturation=1.12:gamma=0.98")
    vf.append("colorbalance=rs=-0.03:gs=0.0:bs=0.04:rh=0.05:gh=0.01:bh=-0.04")
    vf.append("curves=master='0/0.02 0.25/0.22 0.75/0.79 1/0.98'")
    vf.append("vignette=angle=PI/5")
    vf.append("noise=alls=5:allf=t")
    vf.append("format=yuv420p")
    fc = f"[0:v]{','.join(vf)}[v]"
    inputs = ["-ss", str(st), "-t", f"{srclen:.3f}", "-i", path]
    ov = None
    if head:
        png = f"{TXT}/{i:02d}.png"
        if head == "TITLE": title_card(kick, png)
        elif head == "END": end_card(png)
        else: lower_third(kick, head, png)
        dur = L + XF
        fin = 0.5 if head != "TITLE" else 0.8
        fc += (f";[1:v]format=rgba,fade=t=in:st={0.35 if head!='TITLE' else 0.2}:d={fin}:alpha=1,"
               f"fade=t=out:st={dur-0.75}:d=0.45:alpha=1[t];[v][t]overlay=0:0:shortest=1[v]")
        if head == "END":  # no fade out on end
            fc = fc.replace(f",fade=t=out:st={dur-0.75}:d=0.45:alpha=1", "")
        inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-framerate", str(FPS), "-i", png]
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]",
           "-frames:v", str(n), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16", out]
    subprocess.run(cmd, check=True)
    # native audio (only real-speed clips)
    wav = f"{SEG}/{i:02d}.wav"
    if slow == 1.0 and ng > 0:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(st), "-t", f"{L+XF:.3f}", "-i", path,
                        "-vn", "-ac", "2", "-ar", "48000", wav], check=True)
    elif os.path.exists(wav): os.remove(wav)
    print("seg", i, fn, flush=True)

if __name__ == "__main__":
    which = sys.argv[1:]
    idx = [int(x) for x in which] if which else range(len(CLIPS))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda i: render_segment(i, CLIPS[i]), idx))
    tot = sum(c[2] for c in CLIPS) + XF
    print("total", tot)
