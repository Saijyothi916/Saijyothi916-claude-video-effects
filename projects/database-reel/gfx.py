#!/usr/bin/env python3
"""Draw the reel's static graphic layers as transparent PNGs (Pillow).

FFmpeg animates and composites every layer (slide, fade, timing); this script only draws artwork.
writes work/gfx/*.png and work/gfx/manifest.json  ({name: {file, x, y, w, h}} in 1080x1920 space)
"""
import json, math, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(HERE, 'work', 'gfx')
os.makedirs(OUT, exist_ok=True)

W, H = 1080, 1920
NAVY = (13, 21, 38)
CARD = (15, 23, 42, 228)
WHITE = (255, 255, 255, 255)
SOFT = (226, 232, 240, 255)
MUTED = (148, 163, 184, 255)
YEL = (255, 210, 63, 255)
CYAN = (56, 189, 248, 255)
GRN = (52, 211, 153, 255)
PINK = (244, 114, 182, 255)
ORANGE = (251, 146, 60, 255)

F = {
    'te': os.path.join(HERE, 'assets', 'fonts', 'NotoSansTelugu-Bold.ttf'),
    'mont': os.path.join(REPO, 'fonts', 'Montserrat.ttf'),
    'anton': os.path.join(REPO, 'fonts', 'Anton-Regular.ttf'),
}
_cache = {}


def font(kind, size, var='ExtraBold'):
    k = (kind, size, var)
    if k not in _cache:
        f = ImageFont.truetype(F[kind], size, layout_engine=ImageFont.Layout.RAQM)
        if kind == 'mont':
            f.set_variation_by_name(var)
        _cache[k] = f
    return _cache[k]


def is_te(s):
    return any('ఀ' <= ch <= '౿' for ch in s)


manifest = {}


def save(name, im, x, y):
    bb = im.getbbox() or (0, 0, 1, 1)
    im = im.crop(bb)
    im.save(os.path.join(OUT, name + '.png'))
    manifest[name] = {'file': name + '.png', 'x': int(x + bb[0]), 'y': int(y + bb[1]), 'w': im.width, 'h': im.height}


def canvas(w, h):
    return Image.new('RGBA', (w, h), (0, 0, 0, 0))


def card(w, h, r=30, fill=CARD, border=(255, 255, 255, 46), shadow=True, pad=40):
    im = canvas(w + 2 * pad, h + 2 * pad)
    if shadow:
        sh = canvas(w + 2 * pad, h + 2 * pad)
        ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 10, pad + w, pad + h + 10), r, fill=(0, 0, 0, 120))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(16)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((pad, pad, pad + w, pad + h), r, fill=fill, outline=border, width=2)
    return im, pad


def text(d, xy, s, f, fill, anchor='la', stroke=0, stroke_fill=(0, 0, 0, 255)):
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def tlen(s, f):
    return f.getlength(s)


def check(d, cx, cy, r, col=GRN, mark=(10, 20, 15, 255)):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    d.line([(cx - r * .45, cy + r * .02), (cx - r * .1, cy + r * .38), (cx + r * .5, cy - r * .35)], fill=mark,
           width=max(3, int(r * .26)), joint='curve')


def pill(label, col, icon=None, h=78, size=34, txt=NAVY + (255,)):
    f = font('mont', size)
    w = int(tlen(label, f)) + 56 + (h - 16 if icon else 0)
    im = canvas(w + 40, h + 40)
    sh = canvas(w + 40, h + 40)
    ImageDraw.Draw(sh).rounded_rectangle((20, 28, 20 + w, 28 + h), h // 2, fill=(0, 0, 0, 110))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), h // 2, fill=col)
    x = 20 + 28
    if icon == 'check':
        check(d, x + (h - 30) // 2, 20 + h // 2, (h - 30) // 2, col=(255, 255, 255, 255), mark=col)
        x += h - 16
    text(d, (x, 20 + h // 2), label, f, txt, 'lm')
    return im


# ------------------------------------------------------------ icons
def shirt(d, cx, cy, s, col):
    p = [(-.5, -.42), (-.18, -.5), (-.08, -.4), (.08, -.4), (.18, -.5), (.5, -.42), (.62, -.12), (.38, -.02),
         (.36, .5), (-.36, .5), (-.38, -.02), (-.62, -.12)]
    d.polygon([(cx + x * s, cy + y * s) for x, y in p], fill=col)
    d.line([(cx - .08 * s, cy - .4 * s), (cx, cy - .26 * s), (cx + .08 * s, cy - .4 * s)], fill=NAVY + (255,), width=4)


def books(d, cx, cy, s):
    cols = [CYAN, YEL, PINK, GRN]
    x = cx - .48 * s
    for i, c in enumerate(cols):
        bw = .2 * s; bh = (.85 + .1 * (i % 2)) * s
        d.rounded_rectangle((x, cy + .48 * s - bh, x + bw, cy + .48 * s), 5, fill=c)
        d.line([(x + 6, cy + .48 * s - bh * .75), (x + bw - 6, cy + .48 * s - bh * .75)], fill=NAVY + (200,), width=3)
        x += bw + .06 * s
    # one leaning book
    d.polygon([(x - .02 * s, cy + .48 * s), (x + .18 * s, cy + .48 * s), (x + .42 * s, cy - .25 * s),
               (x + .22 * s, cy - .3 * s)], fill=ORANGE)


def doc(d, cx, cy, s, ox=0, oy=0, col=WHITE):
    x0, y0, x1, y1 = cx - .36 * s + ox, cy - .48 * s + oy, cx + .36 * s + ox, cy + .48 * s + oy
    fold = .2 * s
    d.polygon([(x0, y0), (x1 - fold, y0), (x1, y0 + fold), (x1, y1), (x0, y1)], fill=col)
    d.polygon([(x1 - fold, y0), (x1 - fold, y0 + fold), (x1, y0 + fold)], fill=(203, 213, 225, 255))
    for k in range(4):
        yy = y0 + fold + 16 + k * .15 * s
        d.line([(x0 + 14, yy), (x1 - 14 - (30 if k == 3 else 0), yy)], fill=(100, 116, 139, 255), width=5)


def cylinder(d, cx, cy, w, h, col, top):
    rh = w * .17
    for k in range(3):
        y = cy - h / 2 + k * h / 3
        d.rectangle((cx - w / 2, y + rh / 2, cx + w / 2, y + h / 3), fill=col)
        d.ellipse((cx - w / 2, y + h / 3 - rh / 2, cx + w / 2, y + h / 3 + rh / 2), fill=col)
        d.ellipse((cx - w / 2, y, cx + w / 2, y + rh), fill=top)
        d.arc((cx - w / 2, y + h / 3 - rh / 2, cx + w / 2, y + h / 3 + rh / 2), 0, 180, fill=(8, 47, 73, 255), width=4)


def person(d, cx, cy, s, col):
    d.ellipse((cx - .2 * s, cy - .5 * s, cx + .2 * s, cy - .1 * s), fill=col)
    d.rounded_rectangle((cx - .34 * s, cy - .02 * s, cx + .34 * s, cy + .5 * s), int(.18 * s), fill=col)


def school_icon(d, cx, cy, s):
    d.polygon([(cx - .55 * s, cy - .1 * s), (cx, cy - .5 * s), (cx + .55 * s, cy - .1 * s)], fill=(239, 68, 68, 255))
    d.rectangle((cx - .48 * s, cy - .1 * s, cx + .48 * s, cy + .5 * s), fill=(254, 243, 199, 255))
    d.rectangle((cx - .1 * s, cy + .18 * s, cx + .1 * s, cy + .5 * s), fill=(120, 53, 15, 255))
    for wx in (-.33, .2):
        d.rectangle((cx + wx * s, cy - .02 * s, cx + (wx + .13) * s, cy + .12 * s), fill=(56, 189, 248, 255))
        d.rectangle((cx + wx * s, cy + .24 * s, cx + (wx + .13) * s, cy + .38 * s), fill=(56, 189, 248, 255))
    d.ellipse((cx - .1 * s, cy - .33 * s, cx + .1 * s, cy - .13 * s), fill=WHITE)
    d.line([(cx, cy - .5 * s), (cx, cy - .72 * s)], fill=(254, 243, 199, 255), width=4)
    d.polygon([(cx, cy - .72 * s), (cx + .2 * s, cy - .66 * s), (cx, cy - .6 * s)], fill=YEL)


def magnifier(d, cx, cy, s, col):
    r = .32 * s
    d.ellipse((cx - r - .1 * s, cy - r - .1 * s, cx + r - .1 * s, cy + r - .1 * s), outline=col, width=max(4, int(s * .1)))
    d.line([(cx + .14 * s, cy + .14 * s), (cx + .45 * s, cy + .45 * s)], fill=col, width=max(6, int(s * .14)))


# ------------------------------------------------------------ layers
CX, ZONE_Y = 540, 960          # cards live in the chest zone; the face stays clear


def cupboard():
    w, h = 680, 330
    im, p = card(w, h)
    d = ImageDraw.Draw(im)
    text(d, (p + 30, p + 26), 'CUPBOARD', font('mont', 30), YEL)
    # wardrobe body with three compartments
    x0, y0, x1, y1 = p + 26, p + 76, p + w - 26, p + h - 24
    d.rounded_rectangle((x0, y0, x1, y1), 18, fill=(120, 72, 40, 255))
    cw = (x1 - x0 - 4 * 12) / 3
    for k in range(3):
        cx0 = x0 + 12 + k * (cw + 12)
        d.rounded_rectangle((cx0, y0 + 12, cx0 + cw, y1 - 12), 12, fill=(43, 28, 20, 255))
    save('cupboard', im, CX - w // 2 - p, ZONE_Y - p)
    # items: icon + label inside each compartment
    labels = [('item_clothes', 'Clothes'), ('item_books', 'Books'), ('item_docs', 'Documents')]
    for k, (name, lab) in enumerate(labels):
        it = canvas(int(cw), 240); di = ImageDraw.Draw(it)
        c = int(cw) // 2
        if k == 0:
            shirt(di, c, 92, 120, CYAN)
        elif k == 1:
            books(di, c - 8, 92, 118)
        else:
            doc(di, c + 14, 86, 104, col=(203, 213, 225, 255)); doc(di, c - 8, 98, 104)
        text(di, (c, 205), lab, font('mont', 28), WHITE, 'mm')
        cx0 = x0 + 12 + k * (cw + 12)
        save(name, it, CX - w // 2 - p + cx0, ZONE_Y - p + y0 + 4)
    t = pill('Organised', GRN, 'check', h=62, size=28)
    save('tick_arranged', t, CX + w // 2 - t.width + 24, ZONE_Y - 40)


def data_scene():
    w, h = 700, 320
    im, p = card(w, h)
    d = ImageDraw.Draw(im)
    text(d, (p + 30, p + 26), 'DATA', font('mont', 30), YEL)
    save('data_bg_dummy', canvas(2, 2), 0, 0)
    chips = [('Name', CYAN, -14, 60, 120), ('Phone', PINK, 10, 210, 100), ('Marks', YEL, -8, 70, 230),
             ('Email', GRN, 14, 200, 210), ('Date', ORANGE, -4, 120, 170)]
    layer = im.copy()
    for lab, col, ang, x, y in chips:
        f = font('mont', 26); cw = int(tlen(lab, f)) + 36
        c = canvas(cw + 8, 56); dc = ImageDraw.Draw(c)
        dc.rounded_rectangle((4, 4, cw + 4, 52), 14, fill=col)
        text(dc, (cw // 2 + 4, 28), lab, f, NAVY + (255,), 'mm')
        c = c.rotate(ang, expand=True, resample=Image.BICUBIC)
        layer.alpha_composite(c, (p + x - c.width // 2 + 60, p + y - c.height // 2 + 10))
    save('data_messy', layer, CX - w // 2 - p, ZONE_Y - p)
    # arrow + organised box
    a = canvas(w, h); da = ImageDraw.Draw(a)
    ax0, ay = 330, h // 2 + 20
    da.line([(ax0, ay), (ax0 + 70, ay)], fill=WHITE, width=10)
    da.polygon([(ax0 + 70, ay - 22), (ax0 + 104, ay), (ax0 + 70, ay + 22)], fill=WHITE)
    bx0, by0 = 460, 80
    da.rounded_rectangle((bx0, by0, bx0 + 210, by0 + 220), 18, fill=(30, 41, 59, 255), outline=CYAN, width=4)
    cols = [CYAN, PINK, YEL, GRN, ORANGE]
    for k, c in enumerate(cols):
        da.rounded_rectangle((bx0 + 20, by0 + 18 + k * 30, bx0 + 190, by0 + 40 + k * 30), 8, fill=c)
    text(da, (bx0 + 105, by0 + 196), 'organised place', font('mont', 19), WHITE, 'mm')
    save('data_arrow_box', a, CX - w // 2, ZONE_Y)


def db_icon():
    s = canvas(360, 380); d = ImageDraw.Draw(s)
    glow = canvas(360, 380); ImageDraw.Draw(glow).ellipse((40, 40, 320, 340), fill=(56, 189, 248, 120))
    s = Image.alpha_composite(s, glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(s)
    cylinder(d, 180, 190, 220, 250, (14, 165, 233, 255), (125, 211, 252, 255))
    save('db_icon', s, CX - 180, ZONE_Y - 10)


def school_scene():
    w, h = 720, 320
    im, p = card(w, h)
    d = ImageDraw.Draw(im)
    text(d, (p + 30, p + 26), 'SCHOOL', font('mont', 30), YEL)
    school_icon(d, p + 150, p + 205, 190)
    save('school', im, CX - w // 2 - p, ZONE_Y - p)
    cols = [CYAN, PINK, GRN, YEL, ORANGE]
    for r in range(3):
        L = canvas(w, h); dl = ImageDraw.Draw(L)
        for c in range(6):
            person(dl, 330 + c * 60, 110 + r * 72, 56, cols[(r * 6 + c) % 5])
        if r == 2:
            text(dl, (480, 300), '100s of students', font('mont', 24), WHITE, 'mm')
        save(f'students_{r + 1}', L, CX - w // 2, ZONE_Y)


TBL_W, TBL_H = 800, 350
COLS = [('Name', 230), ('Roll No', 170), ('Marks', 160), ('Attendance', 240)]
ROWS = [('Ravi', '01', '92', '96%'), ('Anu', '02', '88', '98%'), ('Kiran', '03', '95', '91%')]


def table_scene():
    im, p = card(TBL_W, TBL_H)
    d = ImageDraw.Draw(im)
    text(d, (p + 30, p + 24), 'STUDENTS', font('mont', 28), YEL)
    tx0, ty0 = CX - TBL_W // 2 - p, ZONE_Y - 20 - p
    save('table_frame', im, tx0, ty0)
    x = 30
    hcols = [CYAN, PINK, GRN, ORANGE]
    names = ['col_name', 'col_roll', 'col_marks', 'col_att']
    for k, (lab, cw) in enumerate(COLS):
        c = canvas(cw, 64); dc = ImageDraw.Draw(c)
        dc.rounded_rectangle((4, 4, cw - 8, 60), 12, fill=hcols[k])
        text(dc, ((cw - 4) // 2, 32), lab, font('mont', 26), NAVY + (255,), 'mm')
        save(names[k], c, tx0 + p + x, ty0 + p + 74)
        x += cw
    for r, row in enumerate(ROWS):
        rr = canvas(TBL_W - 60, 62); dr = ImageDraw.Draw(rr)
        dr.rounded_rectangle((0, 2, TBL_W - 64, 58), 10, fill=(30, 41, 59, 255))
        xx = 0
        for k, (lab, cw) in enumerate(COLS):
            text(dr, (xx + (cw - 4) // 2, 30), row[k], font('mont', 26, 'Bold'), WHITE, 'mm')
            xx += cw
        save(f'row_{r + 1}', rr, tx0 + p + 30, ty0 + p + 148 + r * 66)
    t = pill('Stored in one place', GRN, 'check', h=62, size=27)
    save('tick_stored', t, CX + TBL_W // 2 - t.width + 24, ty0 + p - 46)


def search_scene():
    w, h = 760, 112
    im, p = card(w, h, r=56, fill=(255, 255, 255, 245), border=(255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    magnifier(d, p + 64, p + h // 2, 62, (71, 85, 105, 255))
    text(d, (p + 120, p + h // 2), 'Roll No: 02', font('mont', 38), NAVY + (255,), 'lm')
    d.line([(p + 120 + tlen('Roll No: 02', font('mont', 38)) + 8, p + 30), (p + 120 + tlen('Roll No: 02', font('mont', 38)) + 8, p + h - 30)],
           fill=(56, 189, 248, 255), width=4)
    save('search_bar', im, CX - w // 2 - p, ZONE_Y - p)
    rw, rh = 760, 150
    r, p2 = card(rw, rh, fill=(15, 23, 42, 236), border=YEL)
    dr = ImageDraw.Draw(r)
    x = p2 + 30
    for k, (lab, cw) in enumerate(COLS):
        text(dr, (x + cw // 2 - 10, p2 + 44), lab, font('mont', 22, 'SemiBold'), MUTED, 'mm')
        text(dr, (x + cw // 2 - 10, p2 + 100), ROWS[1][k], font('mont', 34), WHITE, 'mm')
        x += cw * 0.9
    save('search_result', r, CX - rw // 2 - p2, ZONE_Y + 150 - p2)
    t = pill('Found', GRN, 'check', h=62, size=28)
    save('tick_found', t, CX + rw // 2 - t.width + 24, ZONE_Y + 150 - 40)


def simple_badge():
    t = pill('In simple words', YEL, None, h=76, size=34)
    save('simple_badge', t, CX - t.width // 2, ZONE_Y + 40)


def step_pills():
    specs = [('pill_store', 'STORE', CYAN, 'down'), ('pill_organise', 'ORGANISE', YEL, 'grid'),
             ('pill_retrieve', 'RETRIEVE', GRN, 'up')]
    bw, bh, gap = 300, 210, 22
    x0 = CX - (3 * bw + 2 * gap) // 2
    for k, (name, lab, col, ic) in enumerate(specs):
        im, p = card(bw, bh, r=28)
        d = ImageDraw.Draw(im)
        cx, cy = p + bw // 2, p + 82
        d.ellipse((cx - 52, cy - 52, cx + 52, cy + 52), fill=col)
        ink = NAVY + (255,)
        if ic == 'down':
            d.line([(cx, cy - 28), (cx, cy + 14)], fill=ink, width=9)
            d.polygon([(cx - 20, cy + 6), (cx + 20, cy + 6), (cx, cy + 30)], fill=ink)
            d.line([(cx - 30, cy + 34), (cx + 30, cy + 34)], fill=ink, width=7)
        elif ic == 'up':
            d.line([(cx, cy + 28), (cx, cy - 14)], fill=ink, width=9)
            d.polygon([(cx - 20, cy - 6), (cx + 20, cy - 6), (cx, cy - 30)], fill=ink)
            d.line([(cx - 30, cy + 34), (cx + 30, cy + 34)], fill=ink, width=7)
        else:
            for gx in range(3):
                for gy in range(3):
                    d.rounded_rectangle((cx - 30 + gx * 21, cy - 30 + gy * 21, cx - 14 + gx * 21, cy - 14 + gy * 21), 3, fill=ink)
        text(d, (cx, p + bh - 46), lab, font('mont', 34), WHITE, 'mm')
        d.rounded_rectangle((p + 14, p + 14, p + 56, p + 50), 10, fill=(255, 255, 255, 30))
        text(d, (p + 35, p + 32), str(k + 1), font('mont', 24), col, 'mm')
        save(name, im, x0 + k * (bw + gap) - p, ZONE_Y + 10 - p)


def mixed_line(tokens, size):
    """tokens: [(text, colour)] -> one shaped line; Telugu in Noto Sans Telugu, Latin in Montserrat."""
    parts = []
    for s, col in tokens:
        f = font('te', size) if is_te(s) else font('mont', int(size * 0.92))
        parts.append((s, col, f))
    sp = size * 0.28
    wsum = sum(tlen(s, f) for s, _, f in parts) + sp * (len(parts) - 1)
    hh = int(size * 1.9)
    im = canvas(int(wsum) + 20, hh); d = ImageDraw.Draw(im)
    x = 10
    for s, col, f in parts:
        d.text((x, hh // 2), s, font=f, fill=col, anchor='lm')
        x += tlen(s, f) + sp
    return im


def teaser():
    from edit import TEASER
    words = TEASER.split(' ')
    assert ' '.join(words) == TEASER
    l1, l2 = words[:6], words[6:]                 # "Next episode లో Database లో ఉండే" / "Table అంటే ఏంటో చూద్దాం!"
    hl = {'Database', 'Table'}
    a = mixed_line([(wd, YEL if wd in hl else WHITE) for wd in l1], 50)
    b = mixed_line([(wd, YEL if wd in hl else WHITE) for wd in l2], 50)
    w = max(a.width, b.width) + 70; h = a.height + b.height + 96
    im, p = card(w, h, fill=(15, 23, 42, 236))
    d = ImageDraw.Draw(im)
    tag = pill('NEXT EPISODE', YEL, None, h=50, size=24)
    im.alpha_composite(a, (p + (w - a.width) // 2, p + 70))
    im.alpha_composite(b, (p + (w - b.width) // 2, p + 70 + a.height - 14))
    full = canvas(im.width, im.height + 40)
    full.alpha_composite(im, (0, 40))
    full.alpha_composite(tag, (p + (w - tag.width) // 2, 40 + p - tag.height // 2 - 4))
    save('teaser', full, CX - im.width // 2, ZONE_Y - 40 - 40)


def behind_words():
    from edit import BEHIND
    for k, (_, _, word, col) in enumerate(BEHIND):
        f = font('anton', 250)
        fill = YEL if col == 'yellow' else (255, 255, 255, 255)
        w = int(tlen(word, f)) + 80
        if w > 960:
            f = font('anton', int(250 * 880 / (w - 80))); w = int(tlen(word, f)) + 80
        im = canvas(w, 400); d = ImageDraw.Draw(im)
        sh = canvas(w, 400); ImageDraw.Draw(sh).text((w // 2, 214), word, font=f, fill=(0, 0, 0, 150), anchor='mm')
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(im)
        d.text((w // 2, 200), word, font=f, fill=fill, anchor='mm')
        bb = im.getbbox(); im = im.crop(bb)
        im.save(os.path.join(OUT, f'behind_{k}.png'))
        manifest[f'behind_{k}'] = {'file': f'behind_{k}.png', 'w': im.width, 'h': im.height,
                                   'text_h': int(f.getbbox(word, anchor='mm')[3] - f.getbbox(word, anchor='mm')[1])}


def watermark():
    f = font('mont', 30)
    a, b = 'jyo', '.analyst0.1'
    w = int(tlen(a + b, f)) + 40
    im = canvas(w, 60); d = ImageDraw.Draw(im)
    for dx, dy in ((2, 2),):
        d.text((20 + dx, 30 + dy), a + b, font=f, fill=(0, 0, 0, 120), anchor='lm')
    d.text((20, 30), a, font=f, fill=WHITE, anchor='lm')
    d.text((20 + tlen(a, f), 30), b, font=f, fill=YEL, anchor='lm')
    save('watermark', im, 24, 440)          # plain green wall, left of the head, below the keyword zone


# ------------------------------------------------------------ end card
def endcard():
    bg = Image.new('RGBA', (W, H), NAVY + (255,))
    d = ImageDraw.Draw(bg)
    for y in range(H):                                   # vertical gradient
        t = y / H
        c = tuple(int(a + (b - a) * t) for a, b in zip((11, 18, 32), (19, 35, 63)))
        d.line([(0, y), (W, y)], fill=c + (255,))
    glow = canvas(W, H); dg = ImageDraw.Draw(glow)
    dg.ellipse((-260, 260, 520, 1040), fill=(56, 189, 248, 60))
    dg.ellipse((560, 1080, 1360, 1880), fill=(255, 210, 63, 42))
    bg = Image.alpha_composite(bg, glow.filter(ImageFilter.GaussianBlur(140)))
    d = ImageDraw.Draw(bg)
    for gx in range(30, W, 60):                          # faint dot grid
        for gy in range(30, H, 60):
            d.ellipse((gx - 2, gy - 2, gx + 2, gy + 2), fill=(255, 255, 255, 22))
    bg.convert('RGB').save(os.path.join(OUT, 'end_bg.png'))
    # logo: badge + wordmark
    f = font('mont', 112)
    a, b = 'jyo', '.analyst0.1'
    tw = tlen(a + b, f)
    bs = 190
    logo = canvas(int(max(tw, bs)) + 40, bs + 200); dl = ImageDraw.Draw(logo)
    bx = (logo.width - bs) // 2
    dl.rounded_rectangle((bx, 0, bx + bs, bs), 46, fill=YEL)
    ink = NAVY + (255,)
    for k, hh in enumerate((56, 92, 128)):
        x0 = bx + 40 + k * 42
        dl.rounded_rectangle((x0, bs - 34 - hh, x0 + 28, bs - 34), 7, fill=ink)
    dl.line([(bx + 36, bs - 78), (bx + 86, bs - 116), (bx + 116, bs - 96), (bx + 158, bs - 150)], fill=WHITE, width=9, joint='curve')
    dl.polygon([(bx + 168, bs - 162), (bx + 140, bs - 156), (bx + 160, bs - 134)], fill=WHITE)
    tx = (logo.width - tw) / 2
    dl.text((tx, bs + 100), a, font=f, fill=WHITE, anchor='lm')
    dl.text((tx + tlen(a, f), bs + 100), b, font=f, fill=YEL, anchor='lm')
    save('end_logo', logo, (W - logo.width) // 2, 700)
    f2 = font('mont', 50, 'SemiBold')
    tag = 'Learn Marketing. Grow Your Business.'
    tl = canvas(int(tlen(tag, f2)) + 20, 90); dt = ImageDraw.Draw(tl)
    dt.text((10, 45), tag, font=f2, fill=(226, 232, 240, 255), anchor='lm')
    save('end_tagline', tl, (W - tl.width) // 2, 1150)
    ln = canvas(220, 8); ImageDraw.Draw(ln).rounded_rectangle((0, 0, 219, 7), 4, fill=YEL)
    save('end_line', ln, (W - 220) // 2, 1270)


if __name__ == '__main__':
    import sys
    sys.path.insert(0, HERE)
    cupboard(); data_scene(); db_icon(); school_scene(); table_scene(); search_scene(); simple_badge()
    step_pills(); teaser(); behind_words(); watermark(); endcard()
    manifest.pop('data_bg_dummy', None)
    with open(os.path.join(OUT, 'manifest.json'), 'w') as fh:
        json.dump(manifest, fh, indent=1)
    print(len(manifest), 'layers ->', OUT)
