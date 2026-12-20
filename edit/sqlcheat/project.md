# SQL Tips and Tricks Sheet: two promo reels

Sources: VID_20261220_013014_817.mp4 (talking head, 1080x1922 HEVC, 46.7 s) and sql-tips-and-tricks-reel-9x16.mp4
(animated 6-trick walkthrough, 1080x1920, 53.7 s, pages: cover, tricks 1–6, "Save this" end page).

- Silence cut: pauses > 0.2 s shortened to ~0.12 s, frame-exact (tools/framecut_crop.py), 0 edge warnings,
  0 frozen frames, longest remaining pause 170–180 ms. No retakes; "Learn SQL, Practice daily, Crack your interviews!"
  is not spoken → end text.
- Reel 1 (curiosity, 41.5 s): hook "SQL queries గుర్తుపెట్టుకోవడానికి ఇబ్బంది పడుతున్నారా?" full-screen face 0–3 s,
  walkthrough from ~3.1 s, one page per sentence.
- Reel 2 (value, 33.9 s): hook "మీ కోసం ఒక SQL Tips and Tricks Sheet create చేశాను" + "FREE SQL Tips & Tricks Sheet",
  "Inside the sheet" checklist ticking on the spoken topics, then pages; skips the opening question.
- Walkthrough: PDF video at 1:1 (no zoom, no crop), each page shown in its fully visible window, played 1.0–1.6x to fit
  its sentence, 9-frame crossfades; end page lifted 260 px with a soft bottom fade so the video card never covers it.
  Talking video in a 340x452 card bottom-left, captions to its right; card slides down out of frame at the end.
- Audio: gentle EQ/compression, +2 dB on the first 3 s, light spectral noise reduction (floor −45 dBFS), original
  music bed composed in code (edit/sqlcheat/music/bed.wav) at −26 LUFS, sidechain-ducked, master −14 LUFS / −1.5 dBTP.
- Composition: reels/src/CheatReel.tsx. Deliverables: output/sql-tips-tricks-reel-1-curiosity.mp4, -2-value.mp4.
