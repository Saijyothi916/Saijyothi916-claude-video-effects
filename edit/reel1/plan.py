"""Word timings (source time) for each sub-phrase, mapped to the cut timeline -> words.json, lines.json"""
import json, re
EDL = json.load(open('edl.json'))
def o(t):  # source -> output time
    for s in EDL:
        if s['src_start'] - 0.2 <= t <= s['src_end'] + 0.05:
            return round(s['out_start'] + min(max(t, s['src_start']), s['src_end']) - s['src_start'], 3)
    raise ValueError(t)
# (src_start, src_end, text, {word_index: src_time anchors})
SUB = [
 (0.12, 1.20, "మీ shop కి దగ్గర్లోనే", {}),
 (1.24, 2.31, "thousands of people ఉన్నారు,", {0: 1.24}),
 (2.40, 4.47, "but వాళ్ళు మీ page ని ఇంకా చూడలేదు.", {0: 2.40}),
 (4.75, 5.46, "Why తెలుసా?", {}),
 (5.87, 7.05, "Instagram lo post పెడితే,", {}),
 (7.18, 10.05, "మీ followers lo కొంతమందికి మాత్రమే reach అవుతుంది.", {}),
 (10.52, 11.87, "New people కి reach అవ్వాలంటే,", {}),
 (12.04, 12.90, "Meta Ads కావాలి.", {0: 12.06, 1: 12.36}),
 (13.31, 14.43, "కొంచెం money pay చేసి,", {}),
 (14.56, 16.40, "మీ post ని మీరు choose చేసిన people కి", {}),
 (16.97, 17.90, "show చేయడమే Meta Ads.", {}),
 (18.43, 18.95, "Area,", {}),
 (19.15, 19.57, "age,", {}),
 (19.78, 20.13, "interests,", {}),
 (20.53, 21.82, "అన్నీ మీరే decide చేస్తారు.", {}),
 (22.24, 22.89, "Example కి,", {}),
 (23.18, 24.96, "Hyderabad lo ఒక home baker.", {0: 23.18, 3: 23.98}),
 (25.48, 26.41, "Same cake post తో", {}),
 (26.53, 27.39, "ad run చేస్తే,", {}),
 (28.01, 29.28, "5 km లోపల,", {}),
 (29.52, 30.76, "cakes మీద interest ఉన్న", {}),
 (31.15, 33.10, "22 to 40 age people కి", {0: 31.15, 2: 31.98, 3: 32.33}),
 (33.10, 33.96, "show చేయొచ్చు.", {}),
 (34.56, 35.60, "చూసేవాళ్ళు పెరిగితే,", {}),
 (35.62, 37.55, "enquiries కూడా పెరిగే chance ఉంది.", {}),
 (37.96, 38.88, "కానీ remember,", {}),
 (39.05, 40.38, "Ad అంటే magic కాదు.", {0: 39.05, 3: 39.92}),
 (40.86, 41.75, "Post బాగుంటేనే", {}),
 (41.90, 43.09, "ad బాగా work అవుతుంది.", {}),
]
def weight(w):
    w = re.sub(r'[^\wఀ-౿]', '', w)
    tel = len(re.findall(r'[ఀ-౿]', w)); lat = len(re.findall(r'[A-Za-z0-9]', w))
    return 0.6 + tel * 0.32 + lat * 0.42
words, lines = [], []
for li, (s, e, text, anc) in enumerate(SUB):
    ws = text.split(); n = len(ws)
    pts = {0: s, n: e}; pts.update(anc)
    keys = sorted(pts); st = [None] * (n + 1)
    for a, b in zip(keys, keys[1:]):
        tot = sum(weight(ws[k]) for k in range(a, b)); t = pts[a]
        for k in range(a, b):
            st[k] = t; t += (pts[b] - pts[a]) * weight(ws[k]) / tot
    st[n] = e
    for k, w in enumerate(ws):
        words.append({'w': w, 's': o(st[k]), 'e': o(st[k + 1] - 0.02), 'line': li})
    lines.append({'text': text, 's': o(s), 'e': o(e)})
json.dump(words, open('words.json', 'w'), ensure_ascii=False, indent=0)
json.dump(lines, open('lines.json', 'w'), ensure_ascii=False, indent=1)
for w in words: print(f"{w['s']:6.2f} {w['w']}", end=' | ')
