# SQL LEFT JOIN / RIGHT JOIN reel (Video 2, parts 1+2)

- Sources: Video_2_Part_1.mp4 + Video_2_Part_2.mp4 (one continuous recording split at 30 s), 1080x1922, 30 fps.
- Cut: 31 audio-detected segments, pauses tightened to ~50 ms, speed x1.05 (pitch kept) -> 47.2 s speech + 2.6 s end card = 49.8 s.
- Edge check (speech_mask --edl): 2 notes, both reviewed (short word "Ika" kept; part-1 end is the recording split).
- Look: contrast/gamma/curves + light vibrance + unsharp (DSLR-style crispness). Auto white balance refused (neon-lit room); skin checked by eye.
- Composition: reels/src/ReelSqlJoins.tsx (talk shots with orbit + zoom, headlines above head, MySQL-Workbench-style panels:
  two tables, LEFT JOIN query + result, RIGHT JOIN query + result, cheat sheet, NULL explanation, end card).
- Captions: Roman Telugu from the creator's script, SQL keywords in yellow; word timings are spread across each phrase's
  speech (the recognizer cannot write Roman Telugu), so the highlight can be a beat early/late inside a phrase.
- Audio: highpass, denoise, warmth/presence EQ, de-esser, gentle compression, then two-pass loudnorm -14 LUFS / TP -1.5.
- Face audit on the render: 0 overlaps.

## Open items
- "Follow for more SQL concepts" is not in the recording (speech ends at "Comment your answer"), so it appears only on the end card.
- Sample data (Ravi/Priya/Kiran/Anu; HR/IT/Sales/Marketing) is illustrative.
