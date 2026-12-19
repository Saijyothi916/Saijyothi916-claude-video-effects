import os, subprocess, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = "/tmp/claude-0/s/929532674688/scratchpad"
SRC = f"{S}/src2"; B = f"{S}/build2"; SEG = f"{B}/seg"; TXT = f"{B}/txt"; PH_DIR = f"{B}/ph"
os.makedirs(PH_DIR, exist_ok=True)
FONTS = "/home/user/Saijyothi916-claude-video-effects/fonts"
os.makedirs(SEG, exist_ok=True); os.makedirs(TXT, exist_ok=True)
W, H, FPS, XF = 1080, 1920, 30, 0.2

# file, start, out_len, slow, kicker, headline, crop_x(0..1 for landscape), native_gain
CLIPS = [
 # file, start, len, speed-factor(setpts), kicker, headline, crop_x, native_gain
 ("IMG_0011.HEIC", 0, 3.6, 1, "SOUTH KOREA", "TITLE", .5, 0),
 ("IMG_0019.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_0045.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_0052.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_0088.MOV", 4.0, 2.4, 1.0, None, None, .5, 0),
 ("IMG_0082.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_0092.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_0099.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_0100.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_9995.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_9982.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_0104.MOV", 20.0, 2.4, 1.0, None, None, .5, .35),
 ("video-839_singular_display.mov", 8.0, 2.4, 0.5, None, None, .5, 0),
 ("IMG_9861.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_9864.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("video-1824_singular_display.mov", 14.0, 1.8, 2.0, None, None, .5, 0),
 ("IMG_9870.HEIC", 0, 1.2, 1, None, None, .6, 0),
 ("video-1353_singular_display.mov", 88.0, 1.8, 1.0, None, None, .5, 0),
 ("1ADD47A3-26E2-4975-B3F6-6D481442A9EE.jpg", 0, 1.2, 1, None, None, .5, 0),
 ("video-869_singular_display.mov", 60.0, 1.8, 1.0, None, None, .5, 0),
 ("IMG_9653.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_9656.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("video-1209_singular_display.mov", 3.5, 1.8, 2.0, None, None, .5, 0),
 ("IMG_9707.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_9692.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_9716.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_9713.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_9813.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_9817.HEIC", 0, 1.8, 1, None, None, .5, 0),
 ("IMG_9834.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_9928.MOV", 0.0, 1.2, 1.0, None, None, .5, .3),
 ("IMG_9927.HEIC", 0, 1.2, 1, None, None, .5, 0),
 ("IMG_9721.HEIC", 0, 3.6, 1, None, None, .5, 0),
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
        y = 1340
        if kicker:
            f = font("Montserrat.ttf", 38, 700)
            spaced(d, (W / 2, y - 10), kicker, f, sh or GOLD, 12)
        f2 = font("Montserrat.ttf", 62, 800)
        txt = head.upper()
        tw = sum(d.textlength(ch, font=f2) for ch in txt) + 4 * (len(txt) - 1)
        if tw > W - 120: f2 = font("Montserrat.ttf", int(62 * (W - 120) / tw), 800)
        spaced(d, (W / 2, y + 62), txt, f2, sh or WHITE, 4)
        if not sh: d.rectangle([W/2 - 30, y + 160, W/2 + 30, y + 164], fill=GOLD)
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    a = np.zeros((H, W), np.uint8)
    for yy in range(1150, H): a[yy] = int(120 * min(1, (yy - 1150) / 300))
    grad.putalpha(Image.fromarray(a))
    Image.alpha_composite(grad, shadowed(draw)).save(path)

def title_card(kicker, path):
    def draw(d, sh):
        f = font("Montserrat.ttf", 34, 700); spaced(d, (W/2, 700), kicker, f, sh or GOLD, 14)
        f2 = font("Anton-Regular.ttf", 300); spaced(d, (W/2, 740), "SEOUL", f2, sh or WHITE, 24)
    shadowed(draw).save(path)

def end_card(path):
    def draw(d, sh):
        f = font("Montserrat.ttf", 30, 700); spaced(d, (W/2, 690), "SEOUL · SOUTH KOREA", f, sh or GOLD, 12)
        f2 = font("Anton-Regular.ttf", 150); spaced(d, (W/2, 740), "UNTIL", f2, sh or WHITE, 14)
        spaced(d, (W/2, 920), "NEXT TIME", f2, sh or WHITE, 14)
        f3 = font("Montserrat.ttf", 32, 600)
        spaced(d, (W/2, 1150), "SAVE THIS FOR YOUR NEXT TRIP", f3, sh or GOLD, 5)
    dim = Image.new("RGBA", (W, H), (0, 0, 0, 100))
    Image.alpha_composite(dim, shadowed(draw)).save(path)

def photo_prep(src, cx, out):
    import pillow_heif; pillow_heif.register_heif_opener()
    from PIL import ImageOps
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
    sc = max(PW / im.width, PH / im.height); im = im.resize((int(im.width * sc + .5), int(im.height * sc + .5)), Image.LANCZOS)
    x = int((im.width - PW) * cx); y = int((im.height - PH) / 2)
    im.crop((x, y, x + PW, y + PH)).save(out, quality=95)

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
    path = f"{SRC}/{fn}"
    is_photo = fn.lower().endswith((".heic", ".jpg", ".jpeg", ".png"))
    out = f"{SEG}/{i:02d}.mp4"
    if is_photo:
        jp = f"{PH_DIR}/{i:02d}.jpg"; photo_prep(path, cx, jp); w, h, trc = PW, PH, "bt709"
    else:
        w, h, trc = probe(path)
    srclen = (L + XF) / slow + 0.1
    vf = []
    if trc in ("arib-std-b67", "smpte2084"):
        vf.append("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
    if not is_photo:
        vf.append(f"setpts={slow}*(PTS-STARTPTS)")
    vf.append(f"fps={FPS}")
    if is_photo: pass
    elif w / h > PW / PH:  # wider: fit height, crop x
        vf.append(f"scale=-2:{PH}:flags=lanczos")
        vf.append(f"crop={PW}:{PH}:(iw-{PW})*{cx}:0")
    else:
        vf.append(f"scale={PW}:-2:flags=lanczos")
        vf.append(f"crop={PW}:{PH}:0:(ih-{PH})/2")
    n = int(round((L + XF) * FPS))
    zin = i % 2 == 0
    if is_photo:
        z = f"1.2+0.14*on/{n}" if zin else f"1.34-0.14*on/{n}"
        px = f"iw/2-(iw/zoom/2)+{'1' if i%4<2 else '-1'}*40*on/{n}"
    else:
        z = f"1.2+0.08*on/{n}" if zin else f"1.28-0.08*on/{n}"
        px = "iw/2-(iw/zoom/2)"
    vf.append(f"zoompan=z='{z}':x='{px}':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
    # cinematic grade: warm highlights, teal-ish shadows, contrast, vignette, grain
    vf.append("eq=contrast=1.07:saturation=1.12:gamma=0.98")
    vf.append("colorbalance=rs=-0.03:gs=0.0:bs=0.04:rh=0.05:gh=0.01:bh=-0.04")
    vf.append("curves=master='0/0.02 0.25/0.22 0.75/0.79 1/0.98'")
    vf.append("vignette=angle=PI/5")
    vf.append("noise=alls=5:allf=t")
    vf.append("format=yuv420p")
    fc = f"[0:v]{','.join(vf)}[v]"
    inputs = (["-loop", "1", "-framerate", str(FPS), "-t", f"{L+XF:.3f}", "-i", jp] if is_photo
              else ["-ss", str(st), "-t", f"{srclen:.3f}", "-i", path])
    ov = None
    if head:
        png = f"{TXT}/{i:02d}.png"
        if head == "TITLE": title_card(kick, png)
        elif head == "END": end_card(png)
        else: lower_third(kick, head, png)
        dur = L + XF
        fo = "" if head == "END" else f",fade=t=out:st={dur-0.5:.2f}:d=0.3:alpha=1"
        fc += (f";[1:v]format=rgba,fade=t=in:st=0.15:d=0.3:alpha=1{fo}[t];[v][t]overlay=0:0:shortest=1[v]")
        inputs += ["-loop", "1", "-t", f"{dur:.3f}", "-framerate", str(FPS), "-i", png]
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]",
           "-frames:v", str(n), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16", out]
    subprocess.run(cmd, check=True)
    # native audio (only real-speed clips)
    wav = f"{SEG}/{i:02d}.wav"
    if not is_photo and slow == 1.0 and ng > 0:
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
