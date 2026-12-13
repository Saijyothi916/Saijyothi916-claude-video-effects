#!/usr/bin/env python3
"""Put the exact words of your script onto the audio's timing.

  python align_script.py script.txt asr.words.json out.words.json [--add "after-word=Extra words"]

The speech recogniser's own words are often wrong for mixed-language speech (Telugu + English, Hindi +
English...), but its timings are good and it gets the English words right. This matches the script
against the recogniser's words; every matched word takes the recognised time, and the words between
two matches are spread over that gap by length. The caption text is always the script's text.
"""
import argparse, difflib, json, re, sys

SAME = {'careers': 'career', 'geo': 'jyo', 'roadmaps': 'roadmap', 'maps': 'roadmap', 'trackers': 'tracker',
        'videos': 'video', 'paths': 'path', 'resources': 'resource', 'organised': 'organized'}


def tokens(word):
    """Match tokens for one display word: 'step-by-step' -> step by step, 'UI/UX' -> ui ux."""
    out = []
    for t in re.split(r'[-/\s]+', word.lower()):
        t = re.sub(r"[^a-z0-9']", '', t)
        if t: out.append(SAME.get(t, t))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('asr'); ap.add_argument('out')
    a = ap.parse_args()
    words = open(a.script, encoding='utf-8').read().split()
    asr = json.load(open(a.asr))
    # 'road maps' is one word in the script
    st, sw = [], []  # script tokens and the display word each belongs to
    for i, w in enumerate(words):
        for t in tokens(w): st.append(t); sw.append(i)
    at, ai = [], []
    for j, w in enumerate(asr):
        for t in tokens(w['w']): at.append(t); ai.append(j)
    for k in range(len(at) - 1):  # 'road' 'roadmap' (from "road maps") -> roadmap
        if at[k] == 'road' and at[k + 1] == 'roadmap': at[k] = 'roadmap'
    sm = difflib.SequenceMatcher(None, st, at, autojunk=False)
    t_of = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            i, j = sw[blk.a + k], ai[blk.b + k]
            if i not in t_of: t_of[i] = (asr[j]['s'], asr[j]['e'])
    # keep anchors strictly increasing
    last, anchors = -1.0, {}
    for i in sorted(t_of):
        if t_of[i][0] > last: anchors[i] = t_of[i]; last = t_of[i][0]
    n = len(words); start = asr[0]['s']; end = asr[-1]['e']
    keys = sorted(anchors)
    pts = [(-1, start, start)] + [(i, *anchors[i]) for i in keys] + [(n, end, end)]
    times = {}
    for (i0, s0, e0), (i1, s1, e1) in zip(pts, pts[1:]):
        if i0 >= 0: times[i0] = (s0, e0)
        mid = list(range(i0 + 1, i1))
        if not mid: continue
        g0, g1 = (e0 if i0 >= 0 else s0), s1
        wts = [max(2, len(re.sub(r'\W', '', words[i]))) for i in mid]; tot = sum(wts); acc = 0
        for i, wt in zip(mid, wts):
            a0 = g0 + (g1 - g0) * acc / tot; acc += wt; a1 = g0 + (g1 - g0) * acc / tot
            times[i] = (round(a0, 2), round(a1, 2))
    out = [{'w': w, 's': round(times[i][0], 2), 'e': round(times[i][1], 2), 'anchored': i in anchors} for i, w in enumerate(words)]
    json.dump(out, open(a.out, 'w'), ensure_ascii=False, indent=0)
    print(f'{len(anchors)} of {n} words anchored to the audio; the rest placed between them.')
    for o in out: print(f"{o['s']:6.2f} {'*' if o['anchored'] else ' '} {o['w']}")


if __name__ == '__main__':
    main()
