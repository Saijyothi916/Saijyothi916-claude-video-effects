# SQL interview reel: FULL OUTER JOIN

- Source: VID_20261218_001424_962.mp4, 624x1112 portrait, 59.7 s video, one take, no retakes. Cut 0.10–59.70 s, no speed-up.
- Same style as the JOIN reel: face top 40% / Workbench bottom 60%, original face, bold question in frame 0,
  captions 58 px weight 900, gentle audio chain (no gate, no denoiser: 0% of the voice attenuated), −14 LUFS.
- Window titled "SQL Workbench — PostgreSQL 16": MySQL has no FULL OUTER JOIN.
- Scenes: question card · Customers + Orders tables (matched / customers with no orders / order with no customer)
  · query with FULL OUTER JOIN · result grid with NULLs, rows highlighted as each case is spoken · challenge "? JOIN"
  · face full screen on "Comment your answer!" with comment/follow card.
- Composition: reels/src/FullJoinReel.tsx. Deliverable: output/sql-full-outer-join-reel.mp4 (+ cover jpg).

## Revision 2 (silences cut)
- Pauses longer than 0.25 s shortened to about 0.15 s; shorter breaths inside sentences kept. 23 segments, 59.6 s → 55.2 s, 0 edge warnings.
- Composition maps output time to source time per segment (reels/src/fullJoinSegs.json), so every animation stays on its word.
- Deliverable: output/sql-full-outer-join-reel-v2.mp4.

## Revision 3 (lip sync)
- cut.py repeated a frame at 17 of 22 cuts (per-segment encodes); rebuilt with tools/framecut.py: one decode, trims on exact frame numbers, matching audio, single encode. Frozen frames: 1 (a drop in the phone recording itself).
- Alternating 1.0x / 1.06x framing on each segment so jump cuts read as shot changes.
- Deliverable: output/sql-full-outer-join-reel-v3.mp4.
