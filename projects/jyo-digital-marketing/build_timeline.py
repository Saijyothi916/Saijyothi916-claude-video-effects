#!/usr/bin/env python3
"""Writes timeline.json: captions (accurate Telugu Unicode, synced to the speech phrases), overlays, camera and sound cues."""
import json

# (start, end, spoken line) - phrase boundaries measured from the audio's own pauses
PHRASES = [
    (0.00, 3.25, 'Digital Marketing నేర్చుకుంటే నిజంగానే నా Business కి Sales వస్తాయా?'),
    (3.30, 5.04, 'చాలామందికి ఇదే doubt ఉంటుంది!'),
    (5.45, 8.10, 'Digital Marketing అంటే కేవలం Instagram Posts పెట్టడం,'),
    (8.47, 9.30, 'Reels చేయడం కాదు.'),
    (9.57, 11.98, 'మీ Business కి సరైన Customers ని గుర్తించడం,'),
    (12.39, 14.30, 'వాళ్ళకు నచ్చే Content create చేయడం,'),
    (14.74, 16.73, 'SEO ద్వారా Visibility పెంచడం,'),
    (17.09, 19.66, 'Ads ద్వారా Potential Customers ని Reach అవ్వడం,'),
    (20.08, 22.44, 'వచ్చిన Enquiries ని Customers గా Convert చేయడం.'),
    (22.86, 25.30, 'ఇవన్నీ ఒక proper strategy తో చేయాలి.'),
    (25.72, 29.75, 'కానీ గుర్తుంచుకోండి, Digital Marketing నేర్చుకున్నంత మాత్రాన Sales guarantee కాదు.'),
    (30.20, 33.30, 'దాన్ని మీ Business కి ఎలా apply చేస్తున్నారన్నదే ముఖ్యం.'),
    (33.72, 38.05, 'మీ Business కి Digital Marketing ఎలా ఉపయోగపడుతుందో తెలుసుకోవాలనుకుంటున్నారా?'),
    (38.38, 39.37, 'అయితే Comment చేయండి GROWTH'),
    (39.72, 40.90, 'I will send you the template.'),
]
HL = {'doubt', 'Sales', 'SEO', 'Ads', 'strategy', 'guarantee', 'GROWTH', 'Customers', 'Content', 'Convert', 'ముఖ్యం.', 'template.'}
NO_CAP = [(0.0, 3.25)]           # the WhatsApp bubble carries the hook line
CAP_Y = [((30.2, 33.4), 1770), ((38.3, 44), 1250)]


def chunks(text, max_chars=22):
    out, cur = [], []
    for w in text.split():
        if cur and len(' '.join(cur + [w])) > max_chars: out.append(cur); cur = [w]
        else: cur.append(w)
    if cur: out.append(cur)
    return out


caps = []
for s, e, line in PHRASES:
    if any(a <= s < b for a, b in NO_CAP): continue
    cs = chunks(line); total = sum(len(' '.join(c)) + 4 for c in cs); t = s
    for c in cs:
        d = (e - s) * (len(' '.join(c)) + 4) / total; txt = ' '.join(c)
        y = next((yy for (a, b), yy in CAP_Y if a <= t < b), 1560)
        caps.append({'s': round(t, 2), 'e': round(min(t + d + 0.25, e + 0.3), 2), 'text': txt, 'hl': any(w in HL for w in c), 'y': y})
        t += d
for a, b in zip(caps, caps[1:]): a['e'] = min(a['e'], b['s'])

W = 1080
events = [
    {'type': 'confetti', 'start': 0, 'end': 43.2, 'alpha': 0.5},
    {'type': 'whatsapp', 'start': 0.0, 'end': 4.9, 'words': [['అక్కా…', 0.03], ['Digital', 0.15], ['Marketing', 0.4], ['నేర్చుకుంటే', 0.62], ['నిజంగానే', 1.2], ['నా', 1.84], ['Business', 1.96], ['కి', 2.22], ['Sales', 2.58], ['వస్తాయా?', 2.84]]},
    {'type': 'question_marks', 'start': 3.3, 'end': 5.3},
    {'type': 'social', 'start': 6.6, 'end': 9.4, 'items': [['ig', 'Instagram'], ['post', 'Posts'], ['reels', 'Reels']], 'at': [0, 0.35, 1.7]},
    {'type': 'audience', 'start': 10.3, 'end': 12.1},
    {'type': 'social', 'start': 12.5, 'end': 14.4, 'items': [['post', 'Content'], ['reels', 'Videos'], ['ig', 'Stories']], 'at': [0, 0.2, 0.4]},
    {'type': 'emojis', 'start': 12.7, 'end': 14.4, 'items': [['😍', 175, 760, 110], ['✍️', 175, 1010, 96]]},
    {'type': 'google', 'start': 14.74, 'end': 16.9, 'query': 'digital marketing near me'},
    {'type': 'meta_ads', 'start': 17.09, 'end': 19.8},
    {'type': 'enquiry', 'start': 20.08, 'end': 22.6, 'flip': 21.35},
    {'type': 'strategy', 'start': 22.86, 'end': 25.5},
    {'type': 'reality', 'start': 26.9, 'end': 33.4, 'eq_at': 30.2},
    {'type': 'title', 'start': 25.72, 'end': 26.9, 'text': 'గుర్తుంచుకోండి!', 'size': 58, 'y': 190, 'color': [255, 140, 170]},
    {'type': 'emojis', 'start': 25.8, 'end': 26.9, 'items': [['☝️', 170, 760, 110]]},
    {'type': 'title', 'start': 33.72, 'end': 38.1, 'text': 'మీ Business కి ఎలా?', 'size': 60, 'y': 200},
    {'type': 'emojis', 'start': 34.0, 'end': 38.1, 'items': [['🏪', 170, 700, 110], ['📈', 920, 700, 105], ['💡', 175, 960, 100], ['🚀', 915, 960, 100]]},
    {'type': 'comment', 'start': 38.3, 'end': 41.0},
    {'type': 'title', 'start': 39.72, 'end': 41.0, 'text': 'FREE TEMPLATE', 'size': 58, 'y': 200, 'color': [140, 230, 190]},
    {'type': 'emojis', 'start': 39.8, 'end': 41.0, 'items': [['📩', 915, 720, 110]]},
    {'type': 'endcard', 'start': 40.95, 'end': 43.2},
]
camera = [
    {'type': 'push', 'start': 0, 'end': 3.3, 'to': 1.07},
    {'type': 'punch', 'at': 3.3, 'to': 1.10, 'hold': 1.8, 'flash': True},
    {'type': 'punch', 'at': 5.45, 'to': 1.05, 'hold': 0.6, 'flash': True},
    {'type': 'punch', 'at': 9.57, 'to': 1.06, 'hold': 0.7},
    {'type': 'push', 'start': 12.39, 'end': 16.7, 'to': 1.06},
    {'type': 'punch', 'at': 14.74, 'to': 1.05, 'hold': 0.5, 'flash': True},
    {'type': 'punch', 'at': 17.09, 'to': 1.05, 'hold': 0.5},
    {'type': 'punch', 'at': 22.86, 'to': 1.08, 'hold': 1.2, 'flash': True},
    {'type': 'punch', 'at': 25.72, 'to': 1.12, 'hold': 1.4, 'flash': True},
    {'type': 'punch', 'at': 28.2, 'to': 1.08, 'hold': 1.6},
    {'type': 'punch', 'at': 30.2, 'to': 1.05, 'hold': 0.6, 'flash': True},
    {'type': 'push', 'start': 33.72, 'end': 38.0, 'to': 1.07},
    {'type': 'punch', 'at': 38.38, 'to': 1.08, 'hold': 1.2, 'flash': True},
]
sfx = []
for cm in camera:
    if cm['type'] == 'punch' and cm.get('flash'): sfx.append({'type': 'whoosh', 'at': cm['at'] - 0.2, 'gain': 0.22, 'd': 0.35})
for w, t in events[1]['words']: sfx.append({'type': 'tick', 'at': t, 'gain': 0.25})
pops = [3.3, 3.42, 3.54, 3.66, 6.6, 6.95, 8.3, 10.3, 10.55, 12.5, 12.7, 14.74, 17.09, 20.08, 22.86, 23.4, 23.55, 23.7, 23.85, 25.72, 30.2, 30.65, 31.1, 34.0, 34.15, 34.3, 34.45, 39.72, 41.3]
sfx += [{'type': 'pop', 'at': t, 'gain': 0.16, 'f': 700 + (i % 4) * 120} for i, t in enumerate(pops)]
sfx += [{'type': 'ding', 'at': 20.1, 'gain': 0.2}, {'type': 'ding', 'at': 21.35, 'gain': 0.24}, {'type': 'stamp', 'at': 27.5, 'gain': 0.3},
        {'type': 'stamp', 'at': 26.9, 'gain': 0.22}, {'type': 'ding', 'at': 39.5, 'gain': 0.15}, {'type': 'pop', 'at': 42.2, 'gain': 0.25, 'f': 1100}]
for i in range(6): sfx.append({'type': 'tick', 'at': 38.65 + 0.08 * i, 'gain': 0.22})
for cp in caps:
    if cp['hl']: sfx.append({'type': 'paper', 'at': cp['s'], 'gain': 0.18})
json.dump({'captions': caps, 'events': events, 'camera': camera, 'sfx': sfx}, open('timeline.json', 'w'), ensure_ascii=False, indent=1)
for c in caps: print(c['s'], c['e'], c['y'], c['hl'], c['text'])
