#!/usr/bin/env python3
"""Turn a talking-head clip into a captioned 1080x1920, 30 fps Reel.

  make_reel.py transcribe VIDEO words.json [--lang te]     word timings (needs faster-whisper)
  make_reel.py stills VIDEO plan.json OUT_DIR --at 1.5,12  check frames (reel seconds)
  make_reel.py render VIDEO plan.json OUT.mp4              final video

All times in the plan are seconds in the ORIGINAL video, except "duration" and
hook/cta "seconds". "keep" lists the parts to keep; *stars* mark yellow words.
Needs ffmpeg (with libass) and pillow.
"""
import argparse, json, re, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE / "fonts"
W, H, FPS = 1080, 1920, 30
LEFT, RIGHT = 60, 918            # right 15% stays empty
CAP_BOTTOM = 1500                # bottom 20% starts at 1536
PANEL_Y = 1010
BOX_Y = (118, 234)              # hook / CTA bar
WHITE, YELLOW, BLACK = "&HFFFFFF&", "&H00D7FF&", "&H101010&"


def run(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], check=True, **kw)


def load(path):
    """Read a plan and put the cuts on exact frame edges, so picture and sound stay in step."""
    plan = json.loads(Path(path).read_text("utf-8"))
    plan["keep"] = [[round(a * FPS) / FPS, round(b * FPS) / FPS] for a, b in plan["keep"]]
    return plan


def to_reel(plan, t):
    """Original-video time -> reel time (a time inside a cut snaps to the cut)."""
    out = 0.0
    for a, b in plan["keep"]:
        if t < a:
            return out
        if t <= b:
            return out + t - a
        out += b - a
    return out


# ---------- text ----------
def stamp(t):
    cs = round(t * 100)
    return f"{cs//360000}:{cs//6000%60:02d}:{cs//100%60:02d}.{cs%100:02d}"


def ass_text(text, base=WHITE, key=YELLOW):
    """Pick the font per script so Telugu is shaped with a Telugu font."""
    out = []
    for i, part in enumerate(text.split("*")):
        out.append(r"{\1c%s}" % (key if i % 2 else base))
        for run_ in re.findall(r"[\u0C00-\u0C7F\u200c\u200d]+|[^\u0C00-\u0C7F\u200c\u200d]+", part):
            tel = "\u0C00" <= run_[0] <= "\u0C7F"
            out.append((r"{\fnNoto Sans Telugu Black}" if tel else r"{\fnArchivo Black}") + run_)
    return "".join(out)


def write_ass(plan, path):
    end = plan["duration"]
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Archivo Black,72,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,6,2,2,{LEFT},{W-RIGHT},{H-CAP_BOTTOM},1
Style: Box,Archivo Black,68,&H00101010,&H00FFFFFF,&H0000D7FF,&H0000D7FF,0,0,0,0,100,100,0,0,1,0,0,8,{LEFT},{W-RIGHT},150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    caps = [(to_reel(plan, a), to_reel(plan, b), t) for a, b, t in plan["captions"]]
    for i, (a, b, t) in enumerate(caps):
        nxt = caps[i + 1][0] if i + 1 < len(caps) else end
        if nxt - b < 0.6:
            b = nxt                       # no flicker between phrases
        ev.append((a, min(b, end), "Cap", ass_text(t)))
    for name, start in (("hook", 0), ("cta", end - plan["cta"]["seconds"])):
        c = plan[name]
        cx, (y0, y1) = (LEFT + RIGHT) // 2, BOX_Y
        stop = start + c["seconds"]
        ev.append((start, stop, "Box", r"{\an7\pos(0,0)\1c%s\p1}m %d %d l %d %d l %d %d l %d %d" %
                   (YELLOW, LEFT, y0, RIGHT, y0, RIGHT, y1, LEFT, y1)))
        ev.append((start, stop, "Box", r"{\an5\pos(%d,%d)\fs%d}" % (cx, (y0 + y1) // 2, c.get("size", 68)) + ass_text(c["text"], BLACK, BLACK)))
    path.write_text(head + "".join(
        f"Dialogue: 1,{stamp(a)},{stamp(b)},{s},,0,0,0,,{t}\n" for a, b, s, t in ev), "utf-8")


# ---------- Ads Manager style panel ----------
def inter(size, weight=500):
    f = ImageFont.truetype(str(HERE.parent / "fonts/Inter.ttf"), size)
    axes = f.get_variation_axes()
    f.set_variation_by_axes([weight if b"eight" in a["name"] else a["default"] for a in axes])
    return f


def panel(plan, kind, path):
    w, h = RIGHT - LEFT, 290
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink, grey, blue, line = "#1c2b33", "#5b6770", "#0a6fe8", "#d5dadf"
    d.rounded_rectangle((0, 0, w - 1, h - 1), 22, fill="#ffffff", outline=line, width=2)
    loc = kind == "@locations"
    d.text((26, 36), "Ads Manager", font=inter(32, 750), fill=ink, anchor="lm")
    d.text((250, 37), "Ad set  ›  Locations" if loc else "Campaigns", font=inter(26), fill=grey, anchor="lm")
    d.rounded_rectangle((w - 188, 16, w - 20, 56), 20, fill="#eceff2")
    d.text((w - 104, 36), "Sample data", font=inter(24, 600), fill=grey, anchor="mm")
    d.line((0, 72, w, 72), fill=line, width=2)
    if loc:
        d.text((26, 104), "People living in or recently in", font=inter(25), fill=grey, anchor="lm")
        for i, name in enumerate(plan["locations"]):
            y = 132 + i * 72
            d.rounded_rectangle((26, y, 480, y + 60), 12, fill="#e7f1fe", outline=blue, width=3)
            d.ellipse((44, y + 18, 68, y + 42), fill=blue)
            d.text((84, y + 30), name, font=inter(33, 700), fill=ink, anchor="lm")
        x0, y0, x1, y1 = 510, 90, w - 22, h - 20
        d.rounded_rectangle((x0, y0, x1, y1), 14, fill="#e4efe0")
        for a in ((x0, 150, x1, 120), (x0, 215, x1, 240), (590, y0, 640, y1), (750, y0, 715, y1)):
            d.line(a, fill="#ffffff", width=9)
        cx, cy = 675, 172
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse((cx - 74, cy - 74, cx + 74, cy + 74), fill=(10, 111, 232, 60), outline=(10, 111, 232, 255), width=3)
        im.alpha_composite(ov)
        d.polygon([(cx - 21, cy - 14), (cx + 21, cy - 14), (cx, cy + 26)], fill="#e02c3c")
        d.ellipse((cx - 24, cy - 42, cx + 24, cy + 6), fill="#e02c3c")
        d.ellipse((cx - 9, cy - 27, cx + 9, cy - 9), fill="#ffffff")
    else:
        cols, rows = plan["table"]["columns"], plan["table"]["rows"]
        k = cols.index(kind)
        first = min(max(k - 1, 0), len(cols) - 3)
        name_w, cw = 210, (w - 210 - 12) // 3
        d.text((26, 108), "Campaign", font=inter(25, 600), fill=grey, anchor="lm")
        for r, row in enumerate(rows):
            y = 172 + r * 74
            d.line((0, y - 37, w, y - 37), fill=line, width=2)
            d.text((26, y), row[0], font=inter(27, 600), fill=ink, anchor="lm")
        for c in range(first, first + 3):
            x = name_w + (c - first) * cw
            on = c == k
            if on:
                d.rounded_rectangle((x, 78, x + cw, h - 8), 12, fill="#e7f1fe", outline=blue, width=5)
            d.text((x + cw / 2, 108), cols[c], font=inter(29 if on else 25, 750 if on else 600), fill=blue if on else grey, anchor="mm")
            for r, row in enumerate(rows):
                d.text((x + cw / 2, 172 + r * 74), row[c + 1], font=inter(38 if on else 28, 750 if on else 500), fill=ink if on else grey, anchor="mm")
    im.save(path)


def tabs_panel(o, path):
    """Campaign / Ad set / Ad panel. o: tab (0-2 or null), title, cells [[label, value]...],
    on [lit cell numbers], style "cells" | "ad" | "summary", show (how many summary cards)."""
    w, h = RIGHT - LEFT, 290
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink, grey, blue, line, pale = "#1c2b33", "#5b6770", "#0a6fe8", "#d5dadf", "#e7f1fe"
    d.rounded_rectangle((0, 0, w - 1, h - 1), 22, fill="#ffffff", outline=line, width=2)
    d.text((26, 34), "Ads Manager", font=inter(30, 750), fill=ink, anchor="lm")
    d.text((232, 35), o.get("title", ""), font=inter(25), fill=grey, anchor="lm")
    d.rounded_rectangle((w - 188, 14, w - 20, 54), 20, fill="#eceff2")
    d.text((w - 104, 34), "Sample data", font=inter(24, 600), fill=grey, anchor="mm")
    tw = (w - 40) // 3
    if o.get("heading"):                 # plain heading instead of the three tabs
        d.text((26, 91), o["heading"], font=inter(31, 700), fill=ink, anchor="lm")
    for i, name in enumerate(() if o.get("heading") else ("Campaign", "Ad set", "Ad")):
        x, on = 20 + i * tw, o.get("tab") == i
        if on:
            d.rounded_rectangle((x + 4, 66, x + tw - 4, 116), 12, fill=blue)
        d.text((x + tw / 2, 91), name, font=inter(30 if on else 27, 750 if on else 600), fill="#ffffff" if on else grey, anchor="mm")
    d.line((0, 124, w, 124), fill=line, width=2)
    on, cells, style = o.get("on", []), o["cells"], o.get("style", "cells")

    def box(x0, y0, x1, y1, lit):
        d.rounded_rectangle((x0, y0, x1, y1), 12, fill=pale if lit else "#f7f8fa", outline=blue if lit else line, width=5 if lit else 2)

    if style == "ad":                    # image, video, headline, button
        for i, x in ((0, 20), (1, 206)):
            box(x, 136, x + 174, 276, i in on)
            d.rounded_rectangle((x + 9, 145, x + 165, 267), 8, fill="#f6d9e4" if i == 0 else "#33284f")
            cx = x + 87
            if i == 0:                   # dress
                d.polygon([(cx - 16, 160), (cx + 16, 160), (cx + 13, 196), (cx + 42, 256), (cx - 42, 256), (cx - 13, 196)], fill="#b3134f")
                d.line((cx - 14, 197, cx + 14, 197), fill="#ffd700", width=6)
                d.line((cx - 39, 250, cx + 39, 250), fill="#ffd700", width=5)
            else:
                d.ellipse((cx - 32, 174, cx + 32, 238), fill="#ffffff")
                d.polygon([(cx - 10, 189), (cx - 10, 223), (cx + 19, 206)], fill="#33284f")
        box(394, 136, w - 20, 204, 2 in on)
        d.text((414, 170), cells[0], font=inter(31, 700), fill=ink, anchor="lm")
        box(394, 212, w - 20, 276, 3 in on)
        d.rounded_rectangle((404, 221, w - 30, 267), 8, fill=blue)
        d.text(((394 + w - 20) / 2, 244), cells[1], font=inter(29, 700), fill="#ffffff", anchor="mm")
    else:
        big = style == "summary"
        cols = 3 if len(cells) in (3, 5, 6) else 2
        rows = -(-len(cells) // cols)
        cw, ch = (w - 40 - 12 * (cols - 1)) / cols, (140 - 8 * (rows - 1)) / rows
        for i, (label, value) in enumerate(cells):
            if big and i >= o.get("show", 3):
                continue
            x, y = 20 + (i % cols) * (cw + 12), 136 + (i // cols) * (ch + 8)
            lit = i in on
            box(x, y, x + cw, y + ch, lit)
            if rows == 1:
                if label:
                    d.text((x + cw / 2, y + 40), label, font=inter(28, 600), fill=grey, anchor="mm")
                d.text((x + cw / 2, y + (92 if label else ch / 2)), value, font=inter(33 if big else 38, 750), fill=blue if lit else ink, anchor="mm")
            elif not label:              # radio button choice
                cy = y + ch / 2
                d.ellipse((x + 16, cy - 15, x + 46, cy + 15), fill="#ffffff", outline=blue if lit else "#9aa4ab", width=4)
                if lit:
                    d.ellipse((x + 23, cy - 8, x + 39, cy + 8), fill=blue)
                d.text((x + 60, cy), value, font=inter(31, 750), fill=blue if lit else ink, anchor="lm")
            else:
                d.text((x + 18, y + ch / 2), label, font=inter(25, 500), fill=grey, anchor="lm")
                d.text((x + cw - 18, y + ch / 2), value, font=inter(29, 750), fill=blue if lit else ink, anchor="rm")
    im.save(path)


def page_panel(o, path):
    """Full-screen Ads Manager page for voice-over parts. cells [[label, value, note]...], on [lit]."""
    im = Image.new("RGB", (W, H), "#0a0d1c")
    d = ImageDraw.Draw(im)
    ink, grey, blue, line = "#1c2b33", "#5b6770", "#0a6fe8", "#d5dadf"
    x0, y0, x1, y1 = LEFT, 280, RIGHT, 1290
    d.rounded_rectangle((x0, y0, x1, y1), 30, fill="#ffffff")
    d.text((x0 + 36, y0 + 58), "Ads Manager", font=inter(46, 750), fill=ink, anchor="lm")
    d.text((x0 + 348, y0 + 61), o.get("title", ""), font=inter(34), fill=grey, anchor="lm")
    d.rounded_rectangle((x1 - 232, y0 + 32, x1 - 32, y0 + 84), 26, fill="#eceff2")
    d.text((x1 - 132, y0 + 58), "Sample data", font=inter(28, 600), fill=grey, anchor="mm")
    d.line((x0, y0 + 112, x1, y0 + 112), fill=line, width=3)
    n = len(o["cells"])
    ch = (y1 - y0 - 112 - 32 - 24 * n) / n
    for i, (label, value, note) in enumerate(o["cells"]):
        y, lit = y0 + 140 + i * (ch + 24), i in o.get("on", [])
        d.rounded_rectangle((x0 + 32, y, x1 - 32, y + ch), 22, fill="#e7f1fe" if lit else "#f7f8fa",
                            outline=blue if lit else line, width=8 if lit else 3)
        d.ellipse((x0 + 64, y + ch / 2 - 44, x0 + 152, y + ch / 2 + 44), fill=blue if lit else "#b8c0c7")
        d.text((x0 + 108, y + ch / 2), str(i + 1), font=inter(48, 800), fill="#ffffff", anchor="mm")
        d.text((x0 + 188, y + ch * 0.24), label, font=inter(36, 600), fill=grey, anchor="lm")
        d.text((x0 + 188, y + ch * 0.50), value, font=inter(62, 800), fill=blue if lit else ink, anchor="lm")
        d.text((x0 + 188, y + ch * 0.77), note, font=inter(32), fill=grey, anchor="lm")
    im.save(path)


# ---------- filters ----------
def zoom_expr(plan):
    z = [(round(to_reel(plan, t) * FPS), a, b) for t, a, b in plan["zooms"]]
    total = round(plan["duration"] * FPS)
    expr = str(z[-1][2])
    for i in reversed(range(len(z))):
        s, a, b = z[i]
        e = z[i + 1][0] if i + 1 < len(z) else total
        expr = f"if(lt(on,{e}),{a}+{b-a:.4f}*(on-{s})/{e-s},{expr})"
    return expr


def build(plan, tmp):
    write_ass(plan, tmp / "text.ass")
    inputs, f = [], []
    n = len(plan["keep"])
    f.append(f"[0:v]fps={FPS},split={n}" + "".join(f"[s{i}]" for i in range(n)))
    f.append(f"[0:a]aresample=48000,asplit={n}" + "".join(f"[t{i}]" for i in range(n)))
    for i, (a, b) in enumerate(plan["keep"]):
        f.append(f"[s{i}]trim=start_frame={round(a*FPS)}:end_frame={round(b*FPS)},setpts=PTS-STARTPTS[v{i}]")
        f.append(f"[t{i}]atrim={a:.5f}:{b:.5f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,afade=t=out:st={b-a-0.01:.3f}:d=0.01[a{i}]")
    f.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[cv][ca]")
    # work at 2x so slow zooms do not jitter
    f.append(f"[cv]fps={FPS},scale={2*W}:{2*H}:force_original_aspect_ratio=increase:flags=lanczos,crop={2*W}:{2*H},setsar=1,"
             f"zoompan=z='{zoom_expr(plan)}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)*0.35':d=1:s={W}x{H}:fps={FPS},"
             f"unsharp=5:5:0.4:5:5:0[p0]")
    for i, (a, b, kind) in enumerate(plan["panels"]):
        png = tmp / f"panel{i}.png"
        full = isinstance(kind, dict) and kind.get("style") == "page"
        if full:
            page_panel(kind, png)
        elif isinstance(kind, dict):
            tabs_panel(kind, png)
        else:
            panel(plan, kind, png)
        inputs += ["-i", png]
        a, b = to_reel(plan, a), to_reel(plan, b)
        f.append(f"[p{i}][{i+1}:v]overlay={0 if full else LEFT}:{0 if full else PANEL_Y}:enable='gte(t,{a:.3f})*lt(t,{b:.3f})'[p{i+1}]")
    f.append(f"[p{len(plan['panels'])}]ass={tmp/'text.ass'}:fontsdir={FONTS},format=yuv420p[v]")
    f.append("[ca]highpass=f=80,afftdn=nr=10:nf=-45,acompressor=threshold=-26dB:ratio=2.5:attack=8:release=120,"
             "loudnorm=I=-14:TP=-1.5:LRA=7,aresample=48000[a]")
    return inputs, ";".join(f)


def cmd_stills(o):
    plan = load(o.plan)
    out = Path(o.out); out.mkdir(parents=True, exist_ok=True)
    frames = [round(float(t) * FPS) for t in o.at.split(",")]
    with tempfile.TemporaryDirectory() as t:
        inputs, g = build(plan, Path(t))
        g = g.rsplit(";", 1)[0] + ";[ca]anullsink;[v]select='" + "+".join(f"eq(n,{n})" for n in frames) + "'[o]"
        run(["ffmpeg", "-v", "error", "-y", "-i", o.video, *inputs, "-filter_complex", g, "-map", "[o]",
             "-fps_mode", "passthrough", "-frames:v", len(frames), out / "still_%d.png"])


def cmd_render(o):
    plan = load(o.plan)
    with tempfile.TemporaryDirectory() as t:
        inputs, g = build(plan, Path(t))
        run(["ffmpeg", "-v", "error", "-y", "-i", o.video, *inputs, "-filter_complex", g, "-map", "[v]", "-map", "[a]",
             "-t", plan["duration"], "-r", FPS, "-c:v", "libx264", "-preset", "medium", "-crf", 18, "-profile:v", "high",
             "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", o.out])


def cmd_transcribe(o):
    """Short chunks: long Telugu windows overflow Whisper's token limit."""
    import numpy as np
    from faster_whisper import WhisperModel
    raw = run(["ffmpeg", "-v", "error", "-i", o.video, "-ac", 1, "-ar", 16000, "-f", "s16le", "-"], capture_output=True).stdout
    au = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(au) // 320
    e = np.convolve(np.sqrt((au[:n * 320].reshape(n, 320) ** 2).mean(1)), np.ones(9) / 9, "same")
    cuts = [0.0]
    while n / 50 - cuts[-1] > 6:
        a, b = int((cuts[-1] + 3) * 50), int((cuts[-1] + 5.5) * 50)
        cuts.append((a + int(e[a:b].argmin())) / 50)
    cuts.append(n / 50)
    model, words = WhisperModel(o.model, device="cpu", compute_type="int8"), []
    for a, b in zip(cuts, cuts[1:]):
        if e[int(a * 50):int(b * 50)].max() < 0.01:
            continue
        segs, _ = model.transcribe(au[int(a * 16000):int(b * 16000)], language=o.lang, word_timestamps=True, beam_size=2,
                                   temperature=0, condition_on_previous_text=False, no_repeat_ngram_size=6, max_new_tokens=160)
        for s in segs:
            for x in s.words:
                words.append([round(a + x.start, 2), round(a + x.end, 2), x.word.strip()])
        Path(o.out).write_text(json.dumps(words, ensure_ascii=False, indent=0), "utf-8")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
s = p.add_subparsers(required=True)
q = s.add_parser("transcribe"); q.add_argument("video"); q.add_argument("out"); q.add_argument("--lang"); q.add_argument("--model", default="large-v3"); q.set_defaults(fn=cmd_transcribe)
q = s.add_parser("stills"); q.add_argument("video"); q.add_argument("plan"); q.add_argument("out"); q.add_argument("--at", required=True); q.set_defaults(fn=cmd_stills)
q = s.add_parser("render"); q.add_argument("video"); q.add_argument("plan"); q.add_argument("out"); q.set_defaults(fn=cmd_render)
if __name__ == "__main__":
    o = p.parse_args(); o.fn(o)
