#!/usr/bin/env python3
"""Premium creator-style Instagram Reel edit for Jyo.analytics.

The original footage is the base layer from the first frame to the last. Everything else
(paper-cutout captions, WhatsApp bubble, icons, search bar, Meta Ads card, enquiry -> customer,
strategy map, equation, comment box, end card) is drawn ON TOP of the playing video and kept off the face.

usage: python reel.py timeline.json input.mp4 output.mp4 [--still 3.0,12.5]   (needs ../../scripts/fx.py)
"""
import argparse, json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts'))
import fx  # the effects skill: tracking, compositing, camera, helpers
from fx import clamp, ease_out, ease_back, ease_inout, place, shadowed, rrect, font, INK

W, H = 1080, 1920


def _comp(c, layer, x, y, alpha=1.0, behind=False, guard=False):
    """fx.comp with a tighter guard: overlays may cross hair/shoulders, but never the face itself."""
    L = fx.to_np(layer) if isinstance(layer, Image.Image) else layer
    h, w = L.shape[:2]; x, y = int(round(x)), int(round(y))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(c.W, x + w), min(c.H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    L = L[y0 - y:y1 - y, x0 - x:x1 - x]; a = L[..., 3:4] * alpha
    if behind: a = a * (1 - c.m[y0:y1, x0:x1, None])
    elif guard:
        yy, xx = np.ogrid[y0:y1, x0:x1]
        e = ((xx - c.fx) / (c.fw * 0.62)) ** 2 + ((yy - c.fy - c.fw * 0.05) / (c.fw * 0.86)) ** 2
        a = a * np.clip((e - 0.85) / 0.3, 0, 1)[..., None]
    dst = c.img[y0:y1, x0:x1]; dst[:] = dst * (1 - a) + L[..., :3] * a


fx.comp = _comp
TEL = {w: os.path.join(HERE, 'fonts', f'NotoSansTelugu-{w}.ttf') for w in (400, 700, 800)}
CREAM, PAPER, YEL, PINK, MINT, SKY = (250, 244, 230), (255, 253, 247), (255, 214, 10), (255, 140, 170), (140, 230, 190), (130, 200, 255)
WA_GREEN, WA_BUBBLE = (37, 211, 102), (220, 248, 198)
RNG = random.Random(7)


# ---------------------------------------------------------------- text (Telugu + English mixed)
_tf = {}
def tfont(kind, size):
    k = (kind, int(size))
    if k not in _tf:
        if kind.startswith('tel'):
            _tf[k] = ImageFont.truetype(TEL[int(kind[3:] or 800)], int(size), layout_engine=ImageFont.Layout.RAQM)
        else:
            _tf[k] = font(kind, size)
    return _tf[k]


def is_tel(ch): return 'ఀ' <= ch <= '౿' or ch in '‌‍'


def runs(s):
    out, cur, tel = [], '', None
    for ch in s:
        t = is_tel(ch)
        if t != tel and cur: out.append((cur, tel)); cur = ''
        tel = t if t is not None else tel; cur += ch
    if cur: out.append((cur, bool(tel)))
    return out


def text_line(s, size, fill=INK, weight=800, latin='montb', stroke=0, stroke_fill=(255, 255, 255)):
    """One line of mixed Telugu/English text on a transparent image, sharing one baseline."""
    parts = []
    for r, tel in runs(s):
        f = tfont(f'tel{weight}', size) if tel else tfont(latin, size * 0.9)
        parts.append((r, f))
    asc = max(f.getmetrics()[0] for _, f in parts); desc = max(f.getmetrics()[1] for _, f in parts)
    widths = [f.getlength(r) for r, f in parts]
    pad = int(stroke + 4)
    im = Image.new('RGBA', (int(sum(widths)) + 2 * pad + 2, asc + desc + 2 * pad), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = pad
    for (r, f), w in zip(parts, widths):
        d.text((x, pad + asc), r, font=f, fill=tuple(fill) + (255,), anchor='ls', stroke_width=stroke, stroke_fill=tuple(stroke_fill) + (255,))
        x += w
    bb = im.getbbox()
    return im.crop((0, max(0, bb[1] - 6), im.width, min(im.height, bb[3] + 6))) if bb else im


def text_lines(s, size, max_w, **kw):
    words, lines, cur = s.split(' '), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if cur and text_line(t, size, **kw).width > max_w: lines.append(cur); cur = w
        else: cur = t
    if cur: lines.append(cur)
    ims = [text_line(l, size, **kw) for l in lines]
    gap = int(size * 0.18); h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new('RGBA', (max(i.width for i in ims), h), (0, 0, 0, 0)); y = 0
    for i in ims: out.alpha_composite(i, ((out.width - i.width) // 2, y)); y += i.height + gap
    return out


_emo = {}
def emoji(ch, size):
    k = (ch, int(size))
    if k not in _emo:
        f = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
        im = Image.new('RGBA', (160, 160), (0, 0, 0, 0)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
        im = im.crop(im.getbbox()); _emo[k] = im.resize((int(size), int(size * im.height / im.width)), Image.LANCZOS)
    return _emo[k]


# ---------------------------------------------------------------- paper-cutout look
_grain = None
def grain(w, h):
    global _grain
    if _grain is None: _grain = np.random.default_rng(3).normal(0, 1, (1200, 1200)).astype(np.float32)
    return _grain[:h, :w]


def torn_poly(w, h, jag, seed):
    r = random.Random(seed); pts = []
    def edge(x0, y0, x1, y1):
        n = max(3, int(math.hypot(x1 - x0, y1 - y0) / 16))
        for i in range(n):
            t = i / n; pts.append((x0 + (x1 - x0) * t + r.uniform(-jag, jag) * 0.5, y0 + (y1 - y0) * t + r.uniform(-jag, jag)))
    m = jag * 1.5
    edge(m, m, w - m, m); edge(w - m, m, w - m, h - m); edge(w - m, h - m, m, h - m); edge(m, h - m, m, m)
    return pts


def paper_sheet(w, h, color, seed=0, jag=5):
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).polygon(torn_poly(w, h, jag, seed), fill=tuple(color) + (255,))
    a = np.asarray(im, np.float32)
    g = grain(im.width, im.height)
    a[..., :3] = np.clip(a[..., :3] * (1 + 0.025 * g[..., None]) - 4 * (np.linspace(0, 1, im.height)[:, None, None]), 0, 255)
    return Image.fromarray(a.astype(np.uint8))


def paper(content, color=PAPER, back=None, seed=0, pad=(34, 20), jag=5, shadow=True, back_off=(10, 10)):
    """content (RGBA) on a torn paper sheet, optionally layered on a second coloured sheet."""
    w, h = content.width + 2 * pad[0], content.height + 2 * pad[1]
    ox, oy = (abs(back_off[0]) + 6, abs(back_off[1]) + 6) if back else (6, 6)
    out = Image.new('RGBA', (w + 2 * ox, h + 2 * oy), (0, 0, 0, 0))
    if back:
        b = paper_sheet(w, h, back, seed + 11, jag).rotate(RNG.uniform(-2.5, 2.5) if seed else 2, Image.BICUBIC)
        out.alpha_composite(b, (ox + back_off[0], oy + back_off[1]))
    s = paper_sheet(w, h, color, seed, jag)
    s.alpha_composite(content, (pad[0], pad[1]))
    out.alpha_composite(s, (ox, oy))
    return shadowed(out, 10, 8, 110) if shadow else out


def paper_text(s, size, color=PAPER, ink=INK, back=None, seed=0, max_w=None, pad=None, weight=800):
    t = text_lines(s, size, max_w, fill=ink, weight=weight) if max_w else text_line(s, size, fill=ink, weight=weight)
    return paper(t, color, back, seed, pad or (int(size * 0.45), int(size * 0.28)))


# ---------------------------------------------------------------- icons (drawn, no stock art)
def ig_icon(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    g = np.zeros((s, s, 4), np.uint8); yy, xx = np.mgrid[0:s, 0:s] / s
    t = np.clip((xx * 0.4 + (1 - yy) * 0.6), 0, 1)[..., None]
    c0, c1, c2 = np.array([254, 218, 117]), np.array([214, 41, 118]), np.array([79, 91, 213])
    col = np.where(t < 0.5, c0 + (c1 - c0) * (t / 0.5), c1 + (c2 - c1) * ((t - 0.5) / 0.5))
    g[..., :3] = col; g[..., 3] = 255
    m = Image.new('L', (s, s), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, s - 1, s - 1], s * 0.26, fill=255)
    im = Image.fromarray(g); im.putalpha(m); d = ImageDraw.Draw(im); lw = max(3, s // 14)
    d.rounded_rectangle([s * .2, s * .2, s * .8, s * .8], s * .17, outline='white', width=lw)
    d.ellipse([s * .36, s * .36, s * .64, s * .64], outline='white', width=lw)
    d.ellipse([s * .66, s * .26, s * .72, s * .32], fill='white')
    return im


def reels_icon(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = max(3, s // 14)
    d.rounded_rectangle([0, 0, s - 1, s - 1], s * 0.26, fill=(20, 20, 24, 255))
    d.rounded_rectangle([s * .18, s * .18, s * .82, s * .82], s * .16, outline='white', width=lw)
    d.line([s * .18, s * .36, s * .82, s * .36], fill='white', width=lw)
    d.line([s * .34, s * .19, s * .44, s * .36], fill='white', width=lw); d.line([s * .54, s * .19, s * .64, s * .36], fill='white', width=lw)
    d.polygon([(s * .43, s * .47), (s * .43, s * .71), (s * .63, s * .59)], fill='white')
    return im


def post_icon(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], s * 0.2, fill=(255, 255, 255, 255))
    d.rounded_rectangle([s * .1, s * .1, s * .9, s * .62], s * .08, fill=(255, 183, 165, 255))
    d.polygon([(s * .1, s * .62), (s * .38, s * .32), (s * .6, s * .55), (s * .72, s * .44), (s * .9, s * .62)], fill=(214, 41, 118, 255))
    d.ellipse([s * .66, s * .16, s * .8, s * .3], fill=(255, 214, 10, 255))
    fx_h = fx.heart(s * .2); im.alpha_composite(fx_h, (int(s * .1), int(s * .7)))
    d.ellipse([s * .4, s * .72, s * .56, s * .88], outline=INK + (255,), width=max(2, s // 30))
    return im


def person_icon(s, col):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([s * .32, s * .08, s * .68, s * .44], fill=col + (255,))
    d.pieslice([s * .14, s * .5, s * .86, s * 1.22], 180, 360, fill=col + (255,))
    return im


def target_icon(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, col in enumerate([(230, 57, 70), (255, 255, 255), (230, 57, 70), (255, 255, 255), (230, 57, 70)]):
        r = s * (0.5 - i * 0.1); d.ellipse([s / 2 - r, s / 2 - r, s / 2 + r, s / 2 + r], fill=col + (255,))
    return im


def mag_icon(s, col=(80, 80, 90)):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); lw = max(3, s // 9)
    d.ellipse([s * .1, s * .1, s * .66, s * .66], outline=col + (255,), width=lw)
    d.line([s * .58, s * .58, s * .9, s * .9], fill=col + (255,), width=lw)
    return im


def google_word(size):
    cols = [(66, 133, 244), (234, 67, 53), (251, 188, 5), (66, 133, 244), (52, 168, 83), (234, 67, 53)]
    f = tfont('montb', size); parts = list('Google')
    w = int(sum(f.getlength(ch) for ch in parts)) + 8; im = Image.new('RGBA', (w, int(size * 1.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 4
    for ch, col in zip(parts, cols): d.text((x, size * 0.1), ch, font=f, fill=col + (255,)); x += f.getlength(ch)
    return im.crop(im.getbbox())


def meta_logo(s):
    """An infinity-loop mark in Meta blue (drawn, generic)."""
    im = Image.new('RGBA', (s * 2, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    pts = [(s + s * 0.92 * math.sin(t), s / 2 + s * 0.42 * math.sin(t) * math.cos(t) * 2) for t in np.linspace(0, 2 * math.pi, 200)]
    for i in range(len(pts) - 1):
        k = i / len(pts); col = (int(0 + 30 * k), int(100 + 60 * k), int(225 + 20 * k), 255)
        d.line([pts[i], pts[i + 1]], fill=col, width=max(4, s // 6))
    return im


def wa_logo(s):
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=WA_GREEN + (255,))
    d.ellipse([s * .2, s * .2, s * .8, s * .8], outline='white', width=max(2, s // 12))
    d.polygon([(s * .22, s * .82), (s * .28, s * .62), (s * .4, s * .74)], fill='white')
    d.text((s / 2, s / 2), '✆', font=tfont('ui', s * .34), fill='white', anchor='mm') if False else None
    return im


def notif_card(title, body, icon, w=560, accent=(37, 211, 102)):
    h = 150; im = rrect(w, h, 34, (255, 255, 255, 250)); d = ImageDraw.Draw(im)
    im.alpha_composite(icon.resize((96, 96), Image.LANCZOS), (26, 27))
    tl = text_line(title, 34, fill=accent); im.alpha_composite(tl, (140, 22))
    bl = text_line(body, 30, fill=(60, 60, 66), weight=700); im.alpha_composite(bl.crop((0, 0, min(bl.width, w - 160), bl.height)), (140, 76))
    return shadowed(im, 16, 8, 110)


# ---------------------------------------------------------------- tiny animation helpers
def pop(lt, t0, dur=0.32): return ease_back((lt - t0) / dur) if lt > t0 else 0.0
def life(lt, t0, t1, fin=0.18, fout=0.22): return clamp((lt - t0) / fin) * clamp((t1 - lt) / fout)
def bob(lt, k=0, amp=8, sp=2.2): return amp * math.sin(lt * sp + k * 1.7)


class Sprites(dict):
    def get_or(self, k, fn):
        if k not in self: self[k] = fn()
        return self[k]
SP = Sprites()


# ---------------------------------------------------------------- the overlays
def whatsapp(c, ev):
    """A WhatsApp chat beside the speaker: 'typing…', then the question appears word by word in sync with speech."""
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1 + 0.35, 0.25, 0.35)
    if a <= 0: return
    words = ev['words']  # [(text, time)]
    shown = [w for w, ts in words if lt >= ts - 0.05]
    pw = 720
    # header
    head = SP.get_or('wa_head', lambda: _wa_head(pw))
    k = ease_out((lt - t0) / 0.35)
    x = W - 30 - pw / 2 + (1 - k) * 420
    y0 = 85
    place(c, head, x, y0, alpha=a, guard=True)
    if not shown:
        dots = Image.new('RGBA', (170, 84), (0, 0, 0, 0)); dd = ImageDraw.Draw(dots)
        dd.rounded_rectangle([0, 0, 169, 83], 30, fill=(255, 255, 255, 255))
        for i in range(3):
            yy = 42 - 8 * max(0, math.sin(lt * 9 - i * 0.9))
            dd.ellipse([38 + i * 34 - 10, yy - 10, 38 + i * 34 + 10, yy + 10], fill=(150, 150, 160, 255))
        place(c, shadowed(dots, 8, 4, 80), x - pw / 2 + 100, y0 + 120, alpha=a * k, guard=True)
        return
    key = ('wa', len(shown))
    def mk():
        t = text_lines(' '.join(shown), 40, pw - 80, fill=(17, 27, 33), weight=700)
        bw, bh = max(t.width + 70, 280), t.height + 86
        b = rrect(bw, bh, 26, WA_BUBBLE + (255,)); b.alpha_composite(t, (34, 24)); d = ImageDraw.Draw(b)
        d.text((bw - 92, bh - 22), '11:58', font=tfont('ui', 22), fill=(110, 130, 120, 255), anchor='rm')
        tick = (83, 189, 235, 255) if len(shown) == len(words) else (150, 160, 160, 255)
        for o in (0, 12): d.line([(bw - 76 + o, bh - 24), (bw - 68 + o, bh - 16), (bw - 52 + o, bh - 32)], fill=tick, width=4)
        return shadowed(b, 10, 5, 90)
    b = SP.get_or(key, mk)
    s = 0.92 + 0.08 * ease_back((lt - [ts for w, ts in words][len(shown) - 1]) / 0.2)
    place(c, b, W - 24 - b.width / 2, y0 + 66 + b.height / 2, scale=s, alpha=a, guard=True)


def _wa_head(pw):
    h = 100; im = rrect(pw, h, 28, (7, 94, 84, 255)); d = ImageDraw.Draw(im)
    av = person_icon(64, (255, 255, 255)); circ = Image.new('RGBA', (72, 72), (0, 0, 0, 0)); ImageDraw.Draw(circ).ellipse([0, 0, 71, 71], fill=(180, 200, 196, 255))
    circ.alpha_composite(av, (4, 6)); im.alpha_composite(circ, (22, 14))
    im.alpha_composite(text_line('Business Owner', 34, fill=(255, 255, 255), latin='montb'), (112, 12))
    d.text((114, 72), 'online', font=tfont('ui', 24), fill=(200, 235, 225, 255), anchor='lm')
    return shadowed(im, 10, 5, 90)


def question_marks(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']
    if not (t0 <= lt < t1 + 0.3): return
    fx_, fy_, fw_ = c.fx, c.fy, c.fw
    spots = [(-1.25, -0.9, YEL, 120, -14), (1.3, -1.05, PINK, 150, 12), (-1.55, 0.25, MINT, 96, 8), (1.55, 0.35, SKY, 110, -10),
             (-0.6, -1.7, (255, 170, 90), 90, 6), (0.75, -1.75, PAPER, 100, -6)]
    for i, (dx, dy, col, sz, rot) in enumerate(spots):
        s = pop(lt, t0 + i * 0.12) * life(lt, t0, t1 + 0.3, 0.01, 0.3)
        if s <= 0: continue
        im = SP.get_or(('qm', i), lambda: paper(text_line('?', sz, fill=INK, latin='bold'), col, None, i * 5, (22, 8), 4))
        place(c, im, fx_ + dx * fw_, fy_ + dy * fw_ + bob(lt, i), scale=s, rot=rot + 6 * math.sin(lt * 2 + i), guard=True)
    # little paper doodads: thinking face + "DOUBT?" tag
    s = pop(lt, t0 + 0.5) * life(lt, t0, t1 + 0.3, 0.01, 0.3)
    if s > 0:
        tag = SP.get_or('doubt', lambda: paper_text('DOUBT?', 54, YEL, INK, back=INK, seed=4))
        place(c, tag, fx_ - 1.05 * fw_, fy_ + 1.2 * fw_ + bob(lt, 3, 5), scale=s, rot=8, guard=True)
        th = SP.get_or('think', lambda: paper(emoji('🤔', 90), PAPER, None, 9, (14, 12), 4))
        place(c, th, fx_ + 1.15 * fw_, fy_ + 1.25 * fw_ + bob(lt, 5, 6), scale=s, rot=-8, guard=True)


def social(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    ICON = {'ig': ig_icon, 'post': post_icon, 'reels': reels_icon}
    items = [(k, ICON[k], lab) for k, lab in ev.get('items', [['ig', 'Instagram'], ['post', 'Posts'], ['reels', 'Reels']])]
    for i, (k, fn, lab) in enumerate(items):
        if lt < t0 + ev.get('at', [0, 0, 0])[i]: continue
        s = pop(lt, t0 + ev.get('at', [0, 0, 0])[i] + i * 0.12)
        if s <= 0: continue
        im = SP.get_or(('soc', k, lab), lambda: _icon_tile(fn(130), lab, i))
        x = W - 150 if i != 1 else W - 175; y = 620 + i * 250
        place(c, im, x, y + bob(lt, i, 7), scale=s, rot=(-6, 5, -4)[i], alpha=a, guard=True)
    # hearts/likes drifting up on the left
    for j in range(5):
        tt = (lt - t0 - j * 0.35)
        if tt <= 0: continue
        q = (tt % 1.8) / 1.8
        hh = SP.get_or(('hrt',), lambda: fx.heart(70))
        place(c, hh, 120 + 40 * math.sin(j * 2 + q * 5), 1250 - q * 520, scale=0.6 + 0.5 * q, alpha=a * (1 - q) * 0.95, guard=True)


def _icon_tile(icon, label, seed):
    lab = text_line(label, 34, fill=INK)
    box = Image.new('RGBA', (max(icon.width, lab.width) + 10, icon.height + lab.height + 14), (0, 0, 0, 0))
    box.alpha_composite(icon, ((box.width - icon.width) // 2, 0)); box.alpha_composite(lab, ((box.width - lab.width) // 2, icon.height + 12))
    return paper(box, PAPER, (YEL, MINT, PINK)[seed % 3], seed + 2, (20, 18), 4, back_off=(9, 11))


def audience(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    cx, cy = 170, 760
    tgt = SP.get_or('tgt', lambda: paper(target_icon(170), PAPER, PINK, 21, (16, 16), 4))
    place(c, tgt, cx, cy + bob(lt, 1, 5), scale=pop(lt, t0), rot=-5, alpha=a, guard=True)
    cols = [(66, 133, 244), (234, 67, 53), (52, 168, 83), (251, 140, 0), (142, 68, 173)]
    for i in range(5):
        ang = -math.pi / 2 + i * 2 * math.pi / 5 + lt * 0.6; r = 175
        s = pop(lt, t0 + 0.25 + i * 0.1)
        pi_ = SP.get_or(('per', i), lambda: paper(person_icon(64, cols[i]), PAPER, None, 30 + i, (8, 8), 3))
        place(c, pi_, cx + r * math.cos(ang) * 0.9, cy + r * math.sin(ang), scale=s * 0.95, alpha=a, guard=True)
    lab = SP.get_or('tgt_lab', lambda: paper_text('Target Customers', 40, YEL, INK, seed=23))
    place(c, lab, 235, cy + 250, scale=pop(lt, t0 + 0.4), rot=4, alpha=a, guard=True)


def google(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    q = ev.get('query', 'digital marketing near me'); bw = 900
    gw = SP.get_or('gword', lambda: google_word(74))
    k = pop(lt, t0)
    y = 95
    place(c, shadowed(gw, 6, 3, 70), W / 2, y, scale=k, alpha=a, guard=True)
    n = int(clamp((lt - t0 - 0.35) / 1.0) * len(q))
    bar = SP.get_or(('gbar', n, int(lt * 3) % 2), lambda: _gbar(bw, q[:n], int(lt * 3) % 2))
    place(c, bar, W / 2, y + 110, scale=0.8 + 0.2 * k, alpha=a, guard=True)
    if lt > t0 + 1.45:
        r = SP.get_or('gres', lambda: _gresult(bw - 120))
        kk = ease_out((lt - t0 - 1.45) / 0.35)
        place(c, r, W / 2, y + 262 - 30 * (1 - kk), alpha=a * kk, guard=True)


def _gbar(bw, s, blink):
    h = 104; im = rrect(bw, h, h / 2, (255, 255, 255, 255), (220, 220, 225, 255), 2)
    im.alpha_composite(mag_icon(48), (34, 28)); d = ImageDraw.Draw(im)
    d.text((104, h / 2), s + ('|' if blink else ''), font=tfont('ui', 40), fill=(32, 33, 36, 255), anchor='lm')
    return shadowed(im, 14, 6, 100)


def _gresult(w):
    h = 150; im = rrect(w, h, 26, (255, 255, 255, 252)); d = ImageDraw.Draw(im)
    d.text((30, 34), 'Your Business  ·  #1 Result', font=tfont('ui', 26), fill=(32, 33, 36, 255), anchor='lm')
    d.text((30, 80), 'Best Digital Marketing in Your City', font=tfont('uib', 36), fill=(26, 13, 171, 255), anchor='lm')
    d.text((30, 122), '★★★★★  4.9  ·  Open now', font=tfont('ui', 26), fill=(232, 113, 10, 255), anchor='lm')
    return shadowed(im, 12, 6, 90)


def meta_ads(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    k = pop(lt, t0)
    cardim = SP.get_or('meta', _meta_card)
    x, y = 28 + cardim.width / 2 * 0.78, 760
    place(c, cardim, x, y + bob(lt, 2, 6), scale=0.78 * k, rot=3, alpha=a, guard=True)
    # reach counter + bar
    p = ease_out((lt - t0 - 0.3) / 1.4)
    st = SP.get_or(('reach', int(p * 50)), lambda: _reach(p))
    place(c, st, x, y + cardim.height * 0.39 + 60, scale=0.9 * k, rot=3, alpha=a, guard=True)


def _meta_card():
    w, h = 440, 470; im = rrect(w, h, 30, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    lg = meta_logo(46); im.alpha_composite(lg, (24, 26))
    im.alpha_composite(text_line('Meta Ads', 40, fill=(28, 43, 51)), (130, 22))
    d.text((26, 108), 'Sponsored', font=tfont('ui', 26), fill=(101, 103, 107, 255), anchor='lm')
    d.rounded_rectangle([24, 136, w - 24, 360], 18, fill=(24, 119, 242, 255))
    im.alpha_composite(text_line('50% OFF', 64, fill=(255, 255, 255), latin='bold'), (60, 190))
    im.alpha_composite(text_line('Today only', 32, fill=(220, 235, 255)), (64, 280))
    d.rounded_rectangle([24, 380, w - 24, 446], 16, fill=(228, 230, 235, 255))
    d.text((w / 2, 413), 'Shop Now', font=tfont('uib', 32), fill=(28, 43, 51, 255), anchor='mm')
    return paper(im, PAPER, SKY, 41, (14, 14), 4)


def _reach(p):
    w = 400; im = rrect(w, 96, 30, (28, 43, 51, 240)); d = ImageDraw.Draw(im)
    d.text((24, 30), f'Reach  {int(p * 48.5):,}K', font=tfont('uib', 30), fill=(255, 255, 255, 255), anchor='lm')
    d.rounded_rectangle([24, 58, w - 24, 76], 9, fill=(70, 85, 95, 255))
    d.rounded_rectangle([24, 58, 24 + max(18, (w - 48) * p), 76], 9, fill=(66, 183, 42, 255))
    return shadowed(im, 10, 5, 90)


def enquiry(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    flip = ev.get('flip', t0 + (t1 - t0) * 0.5)
    x, y = W / 2, 250
    if lt < flip:
        im = SP.get_or('enq', lambda: notif_card('New Enquiry', '"Price ఎంత అక్కా?"', emoji('📩', 96), 640, (37, 150, 90)))
        k = ease_out((lt - t0) / 0.35); sq = 1.0
        if flip - lt < 0.18: sq = max(0.02, (flip - lt) / 0.18)
        place(c, im.resize((im.width, max(2, int(im.height * sq)))), x, y - 160 * (1 - k), alpha=a, guard=True)
    else:
        q = (lt - flip) / 0.18; sq = clamp(q)
        im = SP.get_or('cust', lambda: notif_card('New Customer!', 'Order confirmed  ·  ₹ Sale', person_icon(96, (37, 150, 90)), 640, (214, 41, 118)))
        place(c, im.resize((im.width, max(2, int(im.height * max(0.02, sq))))), x, y, scale=1 + 0.06 * math.sin(math.pi * clamp((lt - flip) / 0.4)), alpha=a, guard=True)
        if lt - flip < 0.9:  # burst of paper confetti
            for j in range(14):
                r = random.Random(j); ang = r.uniform(0, 2 * math.pi); sp = r.uniform(260, 520); qq = (lt - flip) / 0.9
                col = (YEL, PINK, MINT, SKY)[j % 4]
                sq_ = SP.get_or(('conf', j), lambda: paper_sheet(26, 16, col, j, 2))
                place(c, sq_, x + math.cos(ang) * sp * qq, y + math.sin(ang) * sp * qq + 300 * qq * qq, rot=j * 40 + qq * 300, alpha=a * (1 - qq), guard=True)
    # arrow label
    if lt > flip + 0.2:
        lab = SP.get_or('conv', lambda: paper_text('Enquiry → Customer', 40, YEL, INK, seed=51))
        place(c, lab, x, y + 128, scale=pop(lt, flip + 0.2), rot=-3, alpha=a, guard=True)


def strategy(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    fx_, fy_, fw_ = c.fx, c.fy, c.fw
    hub = (W / 2, 175)
    nodes = [('Content', (175, 600), MINT), ('SEO', (W - 165, 600), SKY), ('Ads', (165, 1000), PINK), ('Leads', (W - 170, 1000), YEL)]
    # dashed connector lines (drawn behind the speaker)
    ln = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ln)
    for i, (_, (nx, ny), _c) in enumerate(nodes):
        p = clamp((lt - t0 - 0.25 - i * 0.15) / 0.4)
        if p <= 0: continue
        ex, ey = hub[0] + (nx - hub[0]) * p, hub[1] + 40 + (ny - hub[1] - 40) * p
        L = math.hypot(ex - hub[0], ey - hub[1] - 40); n = int(L / 26)
        for j in range(n):
            if j % 2: continue
            u0, u1 = j / max(1, n), (j + 1) / max(1, n)
            d.line([hub[0] + (ex - hub[0]) * u0, hub[1] + 40 + (ey - hub[1] - 40) * u0, hub[0] + (ex - hub[0]) * u1, hub[1] + 40 + (ey - hub[1] - 40) * u1], fill=(255, 255, 255, 235), width=7)
    _comp(c, ln, 0, 0, alpha=a, behind=True)
    hb = SP.get_or('hub', lambda: paper_text('PROPER STRATEGY', 62, YEL, INK, back=INK, seed=60))
    place(c, hb, hub[0], hub[1], scale=pop(lt, t0), rot=-2, alpha=a, guard=True)
    for i, (lab, (nx, ny), col) in enumerate(nodes):
        s = pop(lt, t0 + 0.55 + i * 0.15)
        im = SP.get_or(('node', i), lambda: paper_text(lab, 46, PAPER, INK, back=col, seed=70 + i))
        place(c, im, nx, ny + bob(lt, i, 5), scale=s, rot=(-6, 5, 4, -5)[i], alpha=a, guard=True)


def reality(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    eq_at = ev['eq_at']
    if lt < eq_at + 0.25:
        aa = a * clamp((eq_at + 0.25 - lt) / 0.25)
        im = SP.get_or('lns', _learning_ne_sales)
        k = ease_back((lt - t0) / 0.35)
        shake = 6 * math.sin(lt * 60) * clamp(1 - (lt - t0) / 0.3)
        place(c, im, W / 2 + shake, 215, scale=0.6 + 0.4 * k, rot=-3, alpha=aa, guard=True)
        st = SP.get_or('stamp', lambda: _stamp('NO GUARANTEE'))
        ks = clamp((lt - t0 - 0.6) / 0.15)
        if ks > 0: place(c, st, W / 2 - 250, 375, scale=1.8 - 0.8 * ease_out(ks), rot=12, alpha=aa * ks, guard=True)
    if lt >= eq_at:
        lines = [('RIGHT STRATEGY', MINT, 0), ('+ RIGHT EXECUTION', SKY, 0.45), ('= BUSINESS GROWTH', YEL, 0.9)]
        for i, (s, col, d0) in enumerate(lines):
            k = pop(lt, eq_at + d0, 0.35)
            if k <= 0: continue
            im = SP.get_or(('eq', i), lambda: paper_text(s, 60 if i < 2 else 66, col if i < 2 else YEL, INK, back=INK if i == 2 else None, seed=80 + i))
            place(c, im, W / 2 + (1 - ease_out((lt - eq_at - d0) / 0.35)) * (500 if i % 2 else -500), 1290 + i * 135, scale=0.85 + 0.15 * k, rot=(-2, 2, -1.5)[i], alpha=a, guard=True)
        if lt > eq_at + 1.3:  # little arrow-up growth chart
            gr = SP.get_or('grow', _growth_icon)
            place(c, gr, W - 150, 1100 + bob(lt, 2, 5), scale=pop(lt, eq_at + 1.3), rot=-6, alpha=a, guard=True)


def _learning_ne_sales():
    a = text_line('LEARNING', 92, fill=INK, latin='bold'); b = text_line('≠', 120, fill=(230, 57, 70), latin='montb'); s = text_line('SALES', 92, fill=INK, latin='bold')
    im = Image.new('RGBA', (a.width + b.width + s.width + 50, max(a.height, b.height, s.height)), (0, 0, 0, 0))
    im.alpha_composite(a, (0, (im.height - a.height) // 2)); im.alpha_composite(b, (a.width + 25, (im.height - b.height) // 2))
    im.alpha_composite(s, (a.width + b.width + 50, (im.height - s.height) // 2))
    return paper(im, PAPER, (230, 57, 70), 90, (40, 26), 5, back_off=(12, 12))


def _stamp(s):
    t = text_line(s, 44, fill=(230, 57, 70), latin='bold')
    im = Image.new('RGBA', (t.width + 50, t.height + 34), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([3, 3, im.width - 4, im.height - 4], 12, outline=(230, 57, 70, 255), width=6)
    im.alpha_composite(t, (25, 17)); return im


def _growth_icon():
    s = 170; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, hgt in enumerate((0.3, 0.5, 0.75)): d.rectangle([s * (.1 + i * .28), s * (.95 - hgt), s * (.3 + i * .28), s * .95], fill=(52, 168, 83, 255))
    d.line([s * .08, s * .62, s * .45, s * .35, s * .62, s * .45, s * .9, s * .12], fill=(230, 57, 70, 255), width=10)
    d.polygon([(s * .93, s * .05), (s * .78, s * .1), (s * .9, s * .22)], fill=(230, 57, 70, 255))
    return paper(im, PAPER, YEL, 95, (14, 14), 4)


def comment_cta(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']
    if not (t0 <= lt < t1): return
    e = fx.Fx({'fx': 'comment-box', 'start': t0, 'end': t1, 'text': 'GROWTH'}, 30); c.lt = lt - t0
    fx.comment_bar(c, e)
    # pointing label


def endcard(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']
    if lt < t0: return
    a = clamp((lt - t0) / 0.3)
    card_ = SP.get_or('brand', lambda: _brand(c))
    k = ease_back((lt - t0) / 0.45)
    place(c, card_, W / 2, 1420 + 120 * (1 - k), scale=0.9 + 0.1 * k, rot=-1.5, alpha=a, guard=True)
    e = fx.Fx({'fx': 'tap', 'start': t0 + 0.35, 'end': 99, 'at': t0 + 1.25, 'x': 0.5, 'y': 1655 / H, 'color': '#7C5CFF'}, 30)
    if lt >= t0 + 0.35:
        c.lt = lt - e.start; fx.fx_tap(c, e)
        # cursor tapping
        if lt < t0 + 1.6:
            cur = SP.get_or('cursor', lambda: emoji('👆', 96))
            q = clamp((lt - t0 - 0.6) / 0.55); press = 0.9 if t0 + 1.15 < lt < t0 + 1.35 else 1
            place(c, cur, W / 2 + 60 + 260 * (1 - ease_out(q)), 1700 + 240 * (1 - ease_out(q)), scale=press, alpha=clamp((lt - t0 - 0.5) / 0.15), guard=True)


def _brand(c):
    w = 760; im = Image.new('RGBA', (w, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    # avatar ring from the speaker's own frame
    av = c.avatar.resize((150, 150), Image.LANCZOS); m = Image.new('L', (150, 150), 0); ImageDraw.Draw(m).ellipse([0, 0, 149, 149], fill=255)
    ring = Image.new('RGBA', (170, 170), (0, 0, 0, 0)); g = np.zeros((170, 170, 4), np.uint8); yy, xx = np.mgrid[0:170, 0:170] / 170
    t = np.clip(xx * 0.5 + (1 - yy) * 0.5, 0, 1)[..., None]; g[..., :3] = (np.array([254, 218, 117]) * (1 - t) + np.array([214, 41, 118]) * t); g[..., 3] = 255
    ring = Image.fromarray(g); rm = Image.new('L', (170, 170), 0); ImageDraw.Draw(rm).ellipse([0, 0, 169, 169], fill=255); ImageDraw.Draw(rm).ellipse([7, 7, 162, 162], fill=0)
    ring.putalpha(rm); av.putalpha(m); im.alpha_composite(ring, (10, 30)); im.alpha_composite(av, (20, 40))
    im.alpha_composite(text_line('Jyo.analytics', 64, fill=INK, latin='bold'), (205, 40))
    im.alpha_composite(text_line('Digital Marketing • Business Growth', 30, fill=(90, 90, 96), latin='montb'), (210, 140))
    return paper(im, PAPER, (214, 41, 118), 120, (28, 16), 5, back_off=(12, 12))


def captions(c, caps):
    """Paper-cutout captions, one short phrase at a time, kept on the chest area (never on the face)."""
    for cp in caps:
        t0, t1 = cp['s'], cp['e']
        if not (t0 <= c.t < t1): continue
        y = cp.get('y', 1560)
        hl = cp.get('hl', False)
        key = ('cap', cp['text'], hl)
        im = SP.get_or(key, lambda: paper_text(cp['text'], 64, YEL if hl else PAPER, INK, back=(INK if hl else (214, 41, 118)), seed=hash(cp['text']) % 997, max_w=900))
        k = ease_back((c.t - t0) / 0.22)
        rot = cp.get('rot', ((hash(cp['text']) % 5) - 2) * 0.8)
        place(c, im, W / 2, y + 20 * (1 - k), scale=0.85 + 0.15 * k, rot=rot, alpha=clamp((c.t - t0) / 0.08) * clamp((t1 - c.t) / 0.08), guard=True)


def section_title(c, ev):
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    im = SP.get_or(('sec', ev['text']), lambda: paper_text(ev['text'], ev.get('size', 50), ev.get('color', YEL), INK, back=INK, seed=hash(ev['text']) % 50))
    place(c, im, ev.get('x', W / 2), ev.get('y', 170), scale=pop(lt, t0), rot=ev.get('rot', -3), alpha=a, guard=True)


def confetti_bg(c, ev):
    """Subtle paper bits drifting behind the speaker."""
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1, 0.6, 0.6) * ev.get('alpha', 0.75)
    if a <= 0: return
    for j in range(16):
        r = random.Random(100 + j); x = r.uniform(40, W - 40); sp = r.uniform(25, 60); ph = r.uniform(0, 1)
        y = (r.uniform(0, H) - (lt * sp)) % (H * 0.75)
        col = (YEL, PINK, MINT, SKY, PAPER)[j % 5]
        im = SP.get_or(('bg', j), lambda: paper_sheet(r.randint(22, 40), r.randint(14, 26), col, j, 2))
        place(c, im, x + 20 * math.sin(lt + j), y + 40, rot=lt * 40 * (1 if j % 2 else -1) + j * 20, alpha=a, behind=True)


def emojis(c, ev):
    """Paper-cut emoji stickers popping around the speaker (positions in frame pixels)."""
    lt, t0, t1 = c.t, ev['start'], ev['end']; a = life(lt, t0, t1)
    if a <= 0: return
    for i, (ch, x, y, sz) in enumerate(ev['items']):
        s = pop(lt, t0 + i * 0.15)
        if s <= 0: continue
        im = SP.get_or(('emo', ch, sz), lambda: paper(emoji(ch, sz), PAPER, (YEL, PINK, MINT, SKY)[i % 4], 140 + i, (12, 12), 4, back_off=(7, 8)))
        place(c, im, x, y + bob(lt, i, 6), scale=s, rot=(-8, 7, -5, 6)[i % 4], alpha=a, guard=True)


DRAW = {'emojis': emojis, 'whatsapp': whatsapp, 'question_marks': question_marks, 'social': social, 'audience': audience, 'google': google,
        'meta_ads': meta_ads, 'enquiry': enquiry, 'strategy': strategy, 'reality': reality, 'comment': comment_cta,
        'endcard': endcard, 'title': section_title, 'confetti': confetti_bg}


# ---------------------------------------------------------------- camera + look
def zoom_at(t, cams):
    """Smooth zoom: slow pushes per section, plus quick punch-ins (transitions / key words)."""
    z = 1.0
    for cm in cams:
        if cm['type'] == 'push' and cm['start'] <= t < cm['end']:
            p = (t - cm['start']) / (cm['end'] - cm['start']); z *= 1 + (cm['to'] - 1) * ease_inout(p)
        elif cm['type'] == 'punch':
            d = t - cm['at']
            if -0.001 <= d < cm.get('hold', 0.9):
                k = ease_out(d / 0.12) * clamp((cm.get('hold', 0.9) - d) / 0.3); z *= 1 + (cm.get('to', 1.12) - 1) * k
    return min(z, 1.35)


def flash_at(t, cams):
    f = 0.0
    for cm in cams:
        if cm['type'] == 'punch' and cm.get('flash'):
            d = t - cm['at']
            if 0 <= d < 0.22: f = max(f, 0.45 * (1 - d / 0.22))
    return f


def enhance(img, m):
    """Gentle grade: brighter, warmer skin, richer colour; background slightly deeper so the speaker pops."""
    x = img
    x = np.clip((x - 0.5) * 1.06 + 0.5 + 0.025, 0, 1)                      # contrast + lift
    x = x ** 0.92                                                          # open shadows on the face
    l = x.mean(axis=2, keepdims=True); x = np.clip(l + (x - l) * 1.12, 0, 1)  # saturation
    x[..., 0] *= 1.02; x[..., 2] *= 0.985                                 # warm
    bg = (1 - m)[..., None]
    x = x * (1 - 0.10 * bg)                                                # background a touch darker
    return np.clip(x, 0, 1)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('timeline'); ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('--still')
    a = ap.parse_args()
    tl = json.load(open(a.timeline))
    fr, fps, dur, sw, sh = fx.probe(a.src)
    vf = f'scale={W}:-2:flags=lanczos,crop={W}:{H},hqdn3d=1.2:1.2:4:4,unsharp=5:5:0.55:5:5:0'
    def frames(path, w, h):
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'fps={fr},' + vf + (f',scale={w}:{h}' if w != W else '') + ',format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=10 ** 8)
        n = w * h * 3
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
        p.kill()
    aw, ah = 540, 960
    cache = os.path.join(os.path.dirname(os.path.abspath(a.dst)), '.track_' + os.path.basename(a.src) + '.npz')
    if os.path.exists(cache):
        z = np.load(cache); masks, sm = z['m'], z['f']
    else:
        print('Pass 1: tracking...', flush=True)
        trk = fx.Tracker(aw, ah); ms, faces = [], []
        for i, f in enumerate(frames(a.src, aw, ah)):
            m, fc = trk(f, int(i / fps * 1000)); ms.append(m); faces.append(fc)
        masks = np.stack(ms); sm = fx.smooth(faces, fps); np.savez_compressed(cache, m=masks, f=sm)
    sc = W / aw
    stills = sorted({int(round(float(s) * fps)) for s in a.still.split(',')}) if a.still else None
    enc = None
    if not stills:
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fr), '-i', '-',
                                '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-an', a.dst], stdin=subprocess.PIPE)
    caps, evs, cams = tl['captions'], tl['events'], tl['camera']
    avatar = None
    print('Pass 2: rendering...', flush=True)
    for i, frame in enumerate(frames(a.src, W, H)):
        t = i / fps
        if stills is not None and i not in stills:
            if i > stills[-1]: break
            continue
        c = fx.Ctx(); c.W, c.H, c.t, c.fps = W, H, t, fps
        mi = min(i, len(masks) - 1)
        c.m = cv2.resize(masks[mi], (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        fx_, fy_, fw_ = sm[min(i, len(sm) - 1)]; c.fx, c.fy, c.fw = fx_ * sc, fy_ * sc, max(fw_ * sc, W * 0.05)
        c.img = enhance(frame.astype(np.float32) / 255.0, c.m)
        if avatar is None or (stills and t > 1):
            x0, y0, s_ = int(c.fx - c.fw * 0.9), int(c.fy - c.fw * 0.95), int(c.fw * 1.8)
            avatar = Image.fromarray((c.img[max(0, y0):y0 + s_, max(0, x0):x0 + s_] * 255).astype(np.uint8))
        c.avatar = avatar
        # camera: zoom toward the face, keeping the face in the upper-middle
        z = zoom_at(t, cams)
        if z > 1.002: fx.camera(c, z, c.fx, c.fy + (H / z) * 0.08)
        fx.vignette(c, 0.22)
        for ev in evs:
            if ev['start'] - 0.1 <= t < ev.get('end', 99) + 0.6: DRAW[ev['type']](c, ev)
        captions(c, caps)
        f = flash_at(t, cams)
        if f > 0: c.img = c.img * (1 - f) + f
        out = (np.clip(c.img, 0, 1) * 255 + 0.5).astype(np.uint8)
        if stills is not None:
            p = a.dst.replace('.png', f'_{t:05.2f}.png'); cv2.imwrite(p, cv2.cvtColor(out, cv2.COLOR_RGB2BGR)); print('saved', p)
        else:
            enc.stdin.write(out.tobytes())
            if i % 150 == 0: print(f'  {t:5.1f}s / {dur:.1f}s', flush=True)
    if enc: enc.stdin.close(); enc.wait(); print('video done', a.dst)


if __name__ == '__main__':
    main()
