"""Rough cut for the Jyo Analytics reel: speech segments from both parts, pauses compressed,
presenter graded + cropped for the PiP, audio cut with 15 ms fades, captions on the output timeline."""
import json, subprocess, wave, numpy as np, re, sys, os
U = "/root/.claude/uploads/af202dc0-2983-5f7a-a9d7-63e288ef7c2b"
SRC = {"p1": f"{U}/431523c1-career_part1.mp4", "p2": f"{U}/3f338e88-career_part2.mp4"}
SCR = sys.argv[1]           # scratch dir with p1.wav, p2.wav, words_te.json
OUT = sys.argv[2]           # remotion public dir
PRE, POST, MAXGAP = 0.09, 0.13, 0.35

def env(k):
    w = wave.open(f"{SCR}/{k}.wav"); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    n = 160; return 20 * np.log10(np.sqrt(np.mean(a[:len(a)//n*n].reshape(-1, n)**2, 1)) + 1e-9)

def chunks(k):
    e = env(k); sp = e > min(-30, np.percentile(e, 95) - 20); out = []; s = None
    for i, v in enumerate(list(sp) + [False]):
        if v and s is None: s = i
        if not v and s is not None: out.append([s/100, i/100]); s = None
    m = []
    for a, b in out:
        if m and a - m[-1][1] < 0.25: m[-1][1] = b
        else: m.append([a, b])
    return [x for x in m if x[1] - x[0] >= 0.11]

# lines: (part, src_start, src_end, caption text)
LINES = [
 ("p1", 0.0, 2.1,  "Career start cheyyali anukuntunnara?"),
 ("p1", 2.1, 5.6,  "Leda career break tarvatha malli job loki raavali anukuntunnara?"),
 ("p1", 5.6, 11.0, "Kaani ekkada start cheyyalo, em nerchukovalo, ela prepare avvalo confusion ga undha?"),
 ("p1", 11.0, 17.4, "Anduke nenu mee kosam Jyo Analytics lo oka free career learning platform ni create chesanu!"),
 ("p1", 17.4, 26.5, "Indhulo Data Analyst nunchi AI, Cloud, UI/UX varaku 16 career paths ki step-by-step roadmaps unnayi."),
 ("p1", 26.5, 29.7, "Daily oka lesson complete chesi mark cheyyandi."),
 ("p2", 0.0, 3.5,  "Mee progress dashboard lo automatic ga update avuthundi."),
 ("p2", 3.5, 9.7,  "Interview preparation, AI prompts, LinkedIn tips, daily tracker and free YouTube learning resources..."),
 ("p2", 9.7, 11.95, "anni oke place lo organise chesanu."),
 ("p2", 11.95, 15.2, "Idi just oka website kaadu... mee career journey ni"),
 ("p2", 15.2, 19.3, "organised ga start cheyyadaniki nenu create chesina free resource!"),
 ("p2", 19.3, 22.2, "First 100 members ki access share chesthanu."),
 ("p2", 22.2, 23.3, "Link kavala?"),
 ("p2", 23.3, 27.0, "Page ni follow chesi comments lo CAREER ani type cheyyandi."),
]

segs = []   # (part, s, e)
for k in ["p1", "p2"]:
    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",SRC[k]]))
    cs = chunks(k); cur = None
    for a, b in cs:
        if cur and a - cur[1] < MAXGAP: cur[1] = b
        else:
            if cur: segs.append(cur)
            cur = [k, a, b]
            cur = [a, b]; segs_k = k
        cur_k = k
    segs.append(cur)
    # tag part
    segs = [s if isinstance(s, tuple) else (k, s[0], s[1]) for s in segs]
# pad & frame-snap
fps = 30
padded = []
for k, a, b in segs:
    dur = 29.66 if k == "p1" else 30.2
    padded.append([k, max(0, a - PRE), min(dur, b + POST)])
merged = []
for s in padded:
    if merged and merged[-1][0] == s[0] and s[1] <= merged[-1][2]: merged[-1][2] = s[2]
    else: merged.append(s)
for s in merged:
    s[1] = round(s[1] * fps) / fps; s[2] = round(s[2] * fps) / fps

t = 0; edl = []
for k, a, b in merged:
    edl.append({"src": k, "src_start": a, "src_end": b, "out_start": round(t, 4)}); t += b - a
total = t
def map_t(k, x):
    for s in edl:
        if s["src"] == k and s["src_start"] - 1e-6 <= x <= s["src_end"] + 1e-6:
            return s["out_start"] + x - s["src_start"]
    # in a removed gap: snap to nearest edge
    best = min((s for s in edl if s["src"] == k), key=lambda s: min(abs(x - s["src_start"]), abs(x - s["src_end"])))
    return best["out_start"] + (0 if abs(x - best["src_start"]) < abs(x - best["src_end"]) else best["src_end"] - best["src_start"])

# ---- words: p1 from whisper timing (1:1 order map), p2 proportional over speech
wt = json.load(open(f"{SCR}/words_te.json"))["p1"]
e2 = env("p2")
def speech_bits(k, a, b):
    return [(max(a, x), min(b, y)) for x, y in chunks(k) if y > a and x < b]

captions = []
for li, (k, a, b, text) in enumerate(LINES):
    words = text.split()
    bits = speech_bits(k, a, b)
    if not bits: continue
    if k == "p1":
        src_w = [w for w in wt if a <= w[0] < b]
        times = []
        if len(src_w) == len(words):
            times = [(w[0], w[1]) for w in src_w]
        else:  # proportional fallback over whisper span
            s0, s1 = src_w[0][0], src_w[-1][1]
            bits = [(max(s0, x), min(s1, y)) for x, y in bits if y > s0 and x < s1] or [(s0, s1)]
    if k == "p2" or not times:
        L = sum(y - x for x, y in bits); wts = [len(re.sub(r"[^\w]", "", w)) + 1.5 for w in words]
        W = sum(wts); times = []; acc = 0
        def at(p):
            r = p * L
            for x, y in bits:
                if r <= y - x + 1e-9: return x + r
                r -= y - x
            return bits[-1][1]
        for w in wts:
            times.append((at(acc / W), at((acc + w) / W))); acc += w
    for w, (s, e) in zip(words, times):
        captions.append({"line": li, "text": w, "start": round(map_t(k, max(s, bits[0][0] - 0.05)), 3), "end": round(map_t(k, e), 3)})
    # fix whisper start of the first word (it often starts at 0)
json.dump({"duration": round(total, 3), "edl": edl, "lines": [{"i": i, "part": l[0], "start": round(map_t(l[0], max(l[1], speech_bits(l[0], l[1], l[2])[0][0])), 3), "end": round(map_t(l[0], speech_bits(l[0], l[1], l[2])[-1][1]), 3), "text": l[3]} for i, l in enumerate(LINES)], "words": captions}, open(f"{OUT}/timeline.json", "w"), indent=1, ensure_ascii=False)

# ---- ffmpeg: one graph, video and audio encoded separately
fc = []; vi = []; ai = []
for i, s in enumerate(edl):
    idx = 0 if s["src"] == "p1" else 1; d = s["src_end"] - s["src_start"]
    fc.append(f"[{idx}:v]trim={s['src_start']}:{s['src_end']},setpts=PTS-STARTPTS[v{i}]")
    fc.append(f"[{idx}:a]atrim={s['src_start']}:{s['src_end']},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={d-0.015:.4f}:d=0.015[a{i}]")
    vi.append(f"[v{i}]"); ai.append(f"[a{i}]")
n = len(edl)
fc.append("".join(vi) + f"concat=n={n}:v=1:a=0,crop=560:560:100:235,scale=720:720:flags=lanczos,eq=contrast=1.06:brightness=0.015:saturation=1.04,unsharp=5:5:0.45:5:5:0,format=yuv420p[vo]")
fc.append("".join(ai) + f"concat=n={n}:v=0:a=1[ao]")
subprocess.run(["ffmpeg","-v","error","-y","-i",SRC["p1"],"-i",SRC["p2"],"-filter_complex",";".join(fc),
  "-map","[vo]","-c:v","libx264","-crf","16","-preset","medium","-r","30",f"{OUT}/presenter.mp4",
  "-map","[ao]","-ar","48000","-ac","1",f"{SCR}/voice_cut.wav"], check=True)
# edge check: loud audio just outside a kept segment = clipped word
for s in edl:
    e = env(s["src"]); thr = min(-30, np.percentile(e, 95) - 20)
    for edge, rng in (("start", range(int(s["src_start"]*100) - 8, int(s["src_start"]*100))), ("end", range(int(s["src_end"]*100), int(s["src_end"]*100) + 8))):
        loud = [i for i in rng if 0 <= i < len(e) and e[i] > thr]
        if loud: print("WARN edge", edge, s["src"], s["src_start"] if edge == "start" else s["src_end"], len(loud), "loud windows")
print("segments", n, "duration", round(total, 3))
for s in edl: print(s)
