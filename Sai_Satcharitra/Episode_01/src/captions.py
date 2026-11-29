"""Caption timing + SRT export + caption image rendering.

- Narration subtitles (full script, exact wording) are chunked from word-level timings -> Subtitles/episode01.srt
- The 7 on-screen title captions (exact phrases from the brief) are anchored to narration words.
"""
import json, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

EP = Path(__file__).resolve().parents[1]
REPO = EP.parents[1]
FONT = str(REPO / "fonts/PlayfairDisplay.ttf")
FONT_I = str(REPO / "fonts/PlayfairDisplay-Italic.ttf")
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
IVORY = (255, 246, 228)
GOLD_TOP, GOLD_BOT = (255, 233, 170), (222, 170, 72)
KEY = {"shirdi", "sai", "baba", "baba's", "satcharitra", "shraddha", "saburi", "faith", "patience", "shri", "om", "ram"}

def words():
    """Word timings from Whisper, clamped inside the exact per-line TTS timings (which are ground truth)."""
    W = json.loads((EP / "Voiceover/words.json").read_text())
    L = json.loads((EP / "Voiceover/timings.json").read_text())
    k = 0
    for ln in L:
        n = len(ln["text"].split())
        seg = W[k:k + n]
        for w in seg:
            w["start"] = min(max(w["start"], ln["start"]), ln["end"])
            w["end"] = min(max(w["end"], w["start"] + 0.05), ln["end"])
        seg[0]["start"] = ln["start"]; seg[-1]["end"] = ln["end"]
        for a, b in zip(seg, seg[1:]):  # monotonic
            b["start"] = max(b["start"], a["start"] + 0.05)
        for w in seg: w["line"] = ln["i"]
        k += n
    return W

def find(W, token, after=0.0):
    t = token.lower()
    for w in W:
        if w["start"] >= after and re.sub(r"[^a-z']", "", w["word"].lower()) == t:
            return w
    raise KeyError(token)

def title_cues(W):
    L = json.loads((EP / "Voiceover/timings.json").read_text())
    end = lambda i: L[i]["end"]
    shri = find(W, "shri"); sat = find(W, "satcharitra"); shr = find(W, "shraddha"); sab = find(W, "saburi")
    may = find(W, "may"); om = find(W, "om")
    sai_sat = find(W, "sai", after=shri["end"] + 0.5)
    return [
        {"text": "Some journeys begin with faith...", "gold": ["faith..."], "start": L[0]["start"], "end": end(1) + 0.5},
        {"text": "Shri Sai Baba – The Saint of Shirdi", "gold": ["Shri", "Sai", "Baba"], "start": find(W, "saint")["start"] - 0.1, "end": sai_sat["start"] - 0.25},
        {"text": "The Sacred Journey of Sai Satcharitra", "gold": ["Sai", "Satcharitra"], "start": sai_sat["start"], "end": end(4) + 0.4, "split_at": 4},
        {"text": "Shraddha – Faith", "gold": ["Shraddha"], "start": shr["start"] - 0.1, "end": end(7) + 0.4, "dy": -120},
        {"text": "Saburi – Patience", "gold": ["Saburi"], "start": sab["start"] - 0.1, "end": end(7) + 0.4, "dy": 20},
        {"text": "May Baba bless every home.", "gold": ["Baba", "bless"], "start": may["start"] - 0.1, "end": om["start"] - 0.5},
        {"text": "OM SAI RAM 🙏", "gold": ["OM", "SAI", "RAM"], "start": om["start"] - 0.1, "end": 60.0},
    ]

def subtitle_cues(W, max_chars=38):
    """Split each narration line into balanced chunks (no orphan words), preferring punctuation breaks."""
    from itertools import groupby
    cues = []
    for _, grp in groupby(W, key=lambda w: w["line"]):
        ws = list(grp); text = " ".join(w["word"] for w in ws)
        n = max(1, -(-len(text) // max_chars))
        best = None
        # dynamic programming over break positions: minimise length variance + penalty for non-punctuation breaks
        import functools
        @functools.lru_cache(None)
        def solve(i, k):
            if k == 1:
                L = len(" ".join(w["word"] for w in ws[i:]))
                return ((L - len(text) / n) ** 2 + (1e6 if L > max_chars + 4 else 0), [len(ws)])
            res = (float("inf"), [])
            for j in range(i + 1, len(ws) - k + 2):
                L = len(" ".join(w["word"] for w in ws[i:j]))
                pen = (L - len(text) / n) ** 2 + (0 if re.search(r"[,:…;.]$", ws[j - 1]["word"]) else 150) + (1e6 if L > max_chars + 4 else 0)
                c, br = solve(j, k - 1)
                if pen + c < res[0]: res = (pen + c, [j] + br)
            return res
        _, brk = solve(0, n)
        i = 0
        for j in brk:
            seg = ws[i:j]
            cues.append({"text": " ".join(w["word"] for w in seg), "start": seg[0]["start"], "end": seg[-1]["end"], "words": seg}); i = j
    for a, b in zip(cues, cues[1:]):  # hold each cue until shortly before the next (no flicker)
        a["end"] = min(a["end"] + 0.35, b["start"] - 0.05)
    cues[-1]["end"] += 0.6
    return cues

def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def write_srt(cues, path):
    path.write_text("\n".join(f"{i}\n{srt_time(c['start'])} --> {srt_time(c['end'])}\n{c['text']}\n" for i, c in enumerate(cues, 1)), encoding="utf-8")

# ---------------------------------------------------------------- rendering
def _font(size, italic=False, weight=500):
    f = ImageFont.truetype(FONT_I if italic else FONT, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f

def _gold_fill(mask):
    h = mask.size[1]
    g = np.linspace(0, 1, h)[:, None]
    top, bot = np.array(GOLD_TOP), np.array(GOLD_BOT)
    col = (top * (1 - g) + bot * g)[:, None, :].repeat(mask.size[0], 1).reshape(h, mask.size[0], 3)
    rgba = np.dstack([col, np.array(mask)]).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")

def _emoji(size):
    f = ImageFont.truetype(EMOJI, 109)
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), "🙏", font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * size / im.height), size), Image.LANCZOS)

def render_line(segments, size, italic=False, weight=500, tracking=0):
    """segments: list of (text, is_gold). Returns RGBA image of one line with shadow."""
    f = _font(size, italic, weight)
    pieces, x = [], 0
    for txt, gold in segments:
        if txt == "🙏":
            em = _emoji(int(size * 0.95)); pieces.append((x, em, None)); x += em.width; continue
        w = int(f.getlength(txt)) + tracking * len(txt)
        pieces.append((x, txt, gold)); x += w
    pad = int(size * 0.9)
    W, H = x + 2 * pad, int(size * 1.6) + 2 * pad
    mask_iv = Image.new("L", (W, H), 0); mask_g = Image.new("L", (W, H), 0)
    emoji_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    base_y = int(size * 0.18) + pad
    for px, item, gold in pieces:
        if isinstance(item, Image.Image):
            emoji_layer.alpha_composite(item, (pad + px, base_y + int(size * 0.12))); continue
        d = ImageDraw.Draw(mask_g if gold else mask_iv)
        if tracking:
            cx = pad + px
            for ch in item:
                d.text((cx, base_y), ch, font=f, fill=255); cx += int(f.getlength(ch)) + tracking
        else:
            d.text((pad + px, base_y), item, font=f, fill=255)
    full = Image.fromarray(np.maximum(np.array(mask_iv), np.array(mask_g)))
    # soft shadow + faint warm glow for readability
    sh = full.filter(ImageFilter.GaussianBlur(size * 0.10))
    shadow = Image.new("RGBA", (W, H), (20, 10, 0, 0)); shadow.putalpha(sh.point(lambda v: int(v * 0.95)))
    glow = full.filter(ImageFilter.GaussianBlur(size * 0.35))
    glow_l = Image.new("RGBA", (W, H), (255, 190, 90, 0)); glow_l.putalpha(glow.point(lambda v: int(v * 0.12)))
    # soft localized dark backing for legibility over bright robes / skies
    back = full.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(size * 0.55))
    back_l = Image.new("RGBA", (W, H), (25, 12, 2, 0)); back_l.putalpha(back.point(lambda v: min(255, int(v * 1.25))))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(back_l)
    out.alpha_composite(glow_l); out.alpha_composite(shadow, (0, int(size * 0.04)))
    out.alpha_composite(shadow)
    iv = Image.new("RGBA", (W, H), IVORY + (0,)); iv.putalpha(mask_iv)
    out.alpha_composite(iv); out.alpha_composite(_gold_fill(mask_g)); out.alpha_composite(emoji_layer)
    return out

def segs_for(text, gold_words):
    out = []
    for i, w in enumerate(text.split(" ")):
        out.append((w + (" " if i < len(text.split(" ")) - 1 else ""), w.strip(".,") in [g.strip(".,") for g in gold_words] or w in gold_words))
    return out

def render_title(cue, width=1080):
    """Elegant two-line (when needed) title with a thin gold ornament rule."""
    text = cue["text"]
    if "split" in cue:
        a, b = [s.strip() for s in text.split(cue["split"], 1)]; lines = [(a, 78, False, 600), (b, 52, True, 400)]
    elif "split_at" in cue:
        ws = text.split(" "); lines = [(" ".join(ws[:cue["split_at"]]), 54, True, 400), (" ".join(ws[cue["split_at"]:]), 80, False, 600)]
    elif text.startswith("OM"):
        lines = [(text, 104, False, 700)]
    elif "–" in text and len(text) < 20:
        lines = [(text, 84, False, 650)]
    elif "–" in text:
        lines = [(text, 58, False, 600)]
    else:
        lines = [(text, 62, True, 400)]
    imgs = []
    for t, sz, it, wt in lines:
        im = render_line(segs_for(t, cue["gold"]), sz, it, wt, tracking=6 if t.isupper() else 0)
        pad = int(sz * 0.9); lim = width - 120 + 2 * pad
        if im.width > lim:
            k = lim / im.width; im = im.resize((lim, int(im.height * k)), Image.LANCZOS); pad = int(pad * k)
        imgs.append((im, pad))
    rule_h = 26
    H = sum(i.height - 2 * p for i, p in imgs) + 2 * imgs[0][1] + 2 * imgs[-1][1] + rule_h
    canvas = Image.new("RGBA", (max(width, max(i.width for i, _ in imgs)), H), (0, 0, 0, 0))
    width = canvas.width
    y = imgs[0][1]
    for k, (im, p) in enumerate(imgs):
        canvas.alpha_composite(im, ((width - im.width) // 2, y - p)); y += im.height - 2 * p - 8
        if k == 0 and len(imgs) > 1: y += 4
    # ornament: thin gold rule with a centre diamond
    d = ImageDraw.Draw(canvas); cy = y + 10; cx = width // 2
    for side in (-1, 1):
        for i in range(150):
            a = int(200 * (1 - i / 150))
            d.point((cx + side * (14 + i), cy), fill=(230, 190, 110, a))
    d.polygon([(cx, cy - 6), (cx + 6, cy), (cx, cy + 6), (cx - 6, cy)], fill=(240, 200, 120, 230))
    return canvas

def render_sub(cue, width=1080):
    segs = [(w["word"] + " ", re.sub(r"[^a-z']", "", w["word"].lower()) in KEY) for w in cue["words"]]
    segs[-1] = (segs[-1][0].rstrip(), segs[-1][1])
    im = render_line(segs, 48, italic=False, weight=500)
    lim = width - 140 + 2 * int(48 * 0.9)
    if im.width > lim:
        im = im.resize((lim, int(im.height * lim / im.width)), Image.LANCZOS)
    return im
