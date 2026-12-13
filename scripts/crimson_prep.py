#!/usr/bin/env python3
"""Prepare raw talking-head clips for the Crimson Stack renderer: join them, tighten long pauses,
clean up the voice and gently improve the picture. Original files are never modified.

  python crimson_prep.py out.mp4 part1.mp4 part2.mp4 [--words part1.words.json part2.words.json]

  --max-gap 0.45   pauses longer than this (seconds) are shortened ...
  --keep-gap 0.25  ... to this, cut in the middle of the pause with tiny audio fades (no clicks)
  --bad part1.mp4=28.33   the picture of that clip is broken from this second on (the audio is kept);
                          the time is passed to the renderer as a "hide" span so the speaker is not shown

Writes out.mp4, out.words.json (word times moved to the new timeline) and out.prep.json
(the kept segments and any hide spans).

Audio chain (voice stays yours: no regeneration, no pitch or timing change):
  high-pass 75 Hz -> FFT noise reduction (gentle, noise-tracking) -> small de-mud and presence EQ
  -> light compression -> loudness normalised to -14 LUFS (two-pass), true peak -1.5 dB
Video chain (subtle): light temporal denoise -> mild sharpen -> tiny contrast/saturation lift.
"""
import argparse, json, os, re, subprocess, sys

AUDIO_PRE = ('highpass=f=75,afftdn=nr=10:nf=-50:tn=1,'
             'equalizer=f=250:t=q:w=1.0:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2,'
             'acompressor=threshold=-22dB:ratio=2.5:attack=8:release=150:makeup=2')
VIDEO = 'hqdn3d=1.2:1.2:3:3,unsharp=5:5:0.45:5:5:0,eq=contrast=1.03:saturation=1.04:gamma=1.02'


def dur(p):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                                capture_output=True, text=True, check=True).stdout)


def keep_segments(words, length, max_gap, keep_gap, lead=0.15):
    """Intervals of the clip to keep: every word, with long pauses between words shortened."""
    if not words: return [(0.0, length)]
    segs = [[max(0.0, words[0]['s'] - lead), None]]
    for a, b in zip(words, words[1:]):
        gap = b['s'] - a['e']
        if gap > max_gap:
            cut0 = a['e'] + keep_gap / 2; cut1 = b['s'] - keep_gap / 2
            segs[-1][1] = cut0; segs.append([cut1, None])
    segs[-1][1] = min(length, words[-1]['e'] + 0.35)
    return [(round(s, 3), round(e, 3)) for s, e in segs if e - s > 0.05]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('out'); ap.add_argument('clips', nargs='+')
    ap.add_argument('--words', nargs='*', help='one words.json per clip (default: <clip>.words.json)')
    ap.add_argument('--max-gap', type=float, default=0.45); ap.add_argument('--keep-gap', type=float, default=0.25)
    ap.add_argument('--bad', action='append', default=[], help='clip=second: picture broken from here on')
    ap.add_argument('--size', default='1080x1920')
    a = ap.parse_args()
    W, H = map(int, a.size.split('x'))
    wfiles = a.words or [os.path.splitext(c)[0] + '.words.json' for c in a.clips]
    bad = {os.path.basename(k): float(v) for k, v in (b.split('=') for b in a.bad)}

    parts, words_out, hides, t_out = [], [], [], 0.0
    for ci, (clip, wf) in enumerate(zip(a.clips, wfiles)):
        words = json.load(open(wf)); L = dur(clip)
        segs = keep_segments(words, L, a.max_gap, a.keep_gap)
        bad_from = bad.get(os.path.basename(clip))
        for s, e in segs:
            parts.append((ci, s, e))
            for w in words:
                if s <= w['s'] < e: words_out.append({**w, 's': round(t_out + w['s'] - s, 2), 'e': round(t_out + min(w['e'], e) - s, 2)})
            if bad_from is not None and e > bad_from:
                hides.append([round(t_out + max(0.0, bad_from - s), 2), round(t_out + e - s, 2)])
            t_out += e - s
    print(f'Kept {len(parts)} pieces, {t_out:.1f}s total', flush=True)

    fc, n = [], len(parts)
    for i, (ci, s, e) in enumerate(parts):
        fd = min(0.012, (e - s) / 4)
        fc.append(f'[{ci}:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,fps=30,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1[v{i}]')
        fc.append(f'[{ci}:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d={fd},afade=t=out:st={e - s - fd:.4f}:d={fd}[a{i}]')
    fc.append(''.join(f'[v{i}][a{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=1[vc][ac]')
    fc.append(f'[vc]{VIDEO}[vo]'); fc.append(f'[ac]{AUDIO_PRE}[ap]')
    inputs = sum((['-i', c] for c in a.clips), [])

    # loudness pass 1: measure after the cleanup chain
    meas = subprocess.run(['ffmpeg', '-hide_banner', *inputs, '-filter_complex', ';'.join(fc[:-2] + ['[vc]nullsink', f'[ac]{AUDIO_PRE},loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[ap]']),
                           '-map', '[ap]', '-f', 'null', '-'], capture_output=True, text=True)
    m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', meas.stderr).group(0))
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    fc[-1] = f'[ac]{AUDIO_PRE},{ln},aresample=48000[ap]'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(fc), '-map', '[vo]', '-map', '[ap]',
                    '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k',
                    '-movflags', '+faststart', a.out], check=True)
    base = os.path.splitext(a.out)[0]
    json.dump(words_out, open(base + '.words.json', 'w'), ensure_ascii=False, indent=0)
    json.dump({'pieces': [{'clip': a.clips[ci], 'start': s, 'end': e} for ci, s, e in parts], 'hide': hides, 'duration': round(t_out, 2)},
              open(base + '.prep.json', 'w'), indent=1)
    print('Done:', a.out, '| loudness was', m['input_i'], 'LUFS -> -14', flush=True)


if __name__ == '__main__':
    main()
