# script words -> times: energy chunks + syllable weighting + whisper(en) anchors + onset snapping
import json, re, numpy as np, wave
CH = [  # (start, end, text, {word_index: anchor_time})
 (0.17, 1.33, "మీ Instagram Page కి", {1: 0.34}),
 (1.48, 2.65, "followers బాగానే ఉన్నారు…", {}),
 (3.01, 4.80, "కానీ Orders మాత్రం రావట్లేదా?", {}),
 (5.10, 6.43, "అయితే ఈ 5 strategies", {2: 5.70, 3: 6.00}),
 (6.55, 7.13, "try చేయండి!", {}),
 (7.45, 8.38, "మీ products కి", {}),
 (8.66, 10.96, "clear prices and details mention చేయండి.", {1: 9.02, 2: 9.52, 3: 9.80}),
 (11.31, 14.38, "Product ఎలా ఉపయోగపడుతుందో videos లో చూపించండి.", {2: 12.18, 3: 13.10}),
 (14.70, 17.37, "Customer reviews and real feedback share చేయండి.", {1: 15.16, 2: 15.58, 3: 15.90, 4: 16.24}),
 (17.78, 20.40, "Followers doubts కి వెంటనే respond అవ్వండి.", {1: 18.52, 3: 19.06}),
 (20.73, 21.95, "ప్రతి post చివర్లో", {1: 21.18}),
 (22.23, 25.60, "‘Order చేయడానికి DM చేయండి’ లాంటి clear CTA ఇవ్వండి.", {5: 24.54, 6: 24.90}),
 (25.96, 26.71, "గుర్తుంచుకోండి…", {}),
 (27.07, 28.66, "Followers ఉండటం ముఖ్యం కాదు.", {}),
 (28.97, 32.38, "వాళ్లలో trust build చేసి customers గా convert చేయడం ముఖ్యం!", {1: 29.48}),
 (32.71, 36.26, "మీ Followers ని Customers గా మార్చే Content Ideas కావాలంటే", {1: 32.98, 3: 33.72, 6: 34.90, 7: 35.34}),
 (36.59, 37.86, "Comment చేయండి “CONVERT”.", {}),
]
def syl(w):
    w = re.sub(r"[^\wఀ-౿]", "", w)
    if re.search(r"[ఀ-౿]", w):
        # aksharas: consonants/independent vowels not followed by virama
        n = len(re.findall(r"[అ-హ](?!్)", w))
        return max(1, n)
    if w.isdigit(): return 2
    return max(1, len(re.findall(r"[aeiouy]+", w.lower())))
a = np.frombuffer(wave.open('audio16k.wav').readframes(10**9), np.int16).astype(np.float32)/32768
w = 160; n = len(a)//w
env = 20*np.log10(np.sqrt((a[:n*w].reshape(n, w)**2).mean(1))+1e-9)
def snap(t, lo, hi):
    i0, i1 = int(max(lo, t-0.08)*100), int(min(hi, t+0.08)*100)
    if i1 <= i0+1: return t
    seg = env[i0:i1]; d = np.diff(seg)  # strongest rise = onset
    return (i0 + int(np.argmax(d)) )/100
words = []
for ci, (s, e, txt, anc) in enumerate(CH):
    toks = txt.split()
    wt = np.array([syl(t) for t in toks], float)
    cum = np.concatenate([[0], np.cumsum(wt)]) / wt.sum()
    # piecewise-linear warp through anchors (fraction -> time)
    fx = [0.0] + [cum[k] for k in sorted(anc)] + [1.0]
    fy = [s] + [anc[k] for k in sorted(anc)] + [e]
    starts = [float(np.interp(cum[k], fx, fy)) for k in range(len(toks))]
    starts = [starts[0]] + [k in anc and anc[k] or snap(st, s, e) for k, st in enumerate(starts)][1:]
    for k, t in enumerate(toks):
        end = starts[k+1] if k+1 < len(toks) else e
        words.append({'text': t, 'start': round(starts[k], 3), 'end': round(max(end, starts[k]+0.08), 3), 'chunk': ci})
json.dump(words, open('words.json', 'w'), ensure_ascii=False, indent=0)
for x in words: print(x['chunk'], x['start'], x['end'], x['text'])
