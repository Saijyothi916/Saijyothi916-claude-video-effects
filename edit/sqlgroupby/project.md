# SQL interview reel: total salary per department (GROUP BY)

## Session
- Source: VID_20261216_014605_884.mp4, 624x1112 portrait (rotated), 30 fps, 59.3 s, single speaker.
- Deliverable: output/sql-groupby-reel.mp4 (1080x1920, 30 fps, 58.5 s).

## Decisions
- Cut: one continuous take 0.30–58.80 s, no speed-up, natural pauses kept (all pauses < 0.4 s). No retakes found.
- Colour: small green-cast fix (colorchannelmixer rr 1.015 / gg 0.975 / bb 0.99), light hqdn3d denoise,
  gentle contrast/shadow curve, lanczos upscale + unsharp. Warm-white soft-light face light that follows the measured
  face position (YuNet). No beauty filter or face reshaping.
- Audio: highpass 80 Hz, light afftdn, warmth +1.5 dB @200 Hz, mud −1.5 dB @380 Hz, presence +2 dB @3.2 kHz,
  de-harsh −1.2 dB @7.2 kHz, gentle 2.5:1 compression; two-pass loudnorm −14 LUFS / −1 dBTP. No music.
- Layout: full frame for the hook, intro and outro; top/bottom split (face top, MySQL Workbench bottom) 9.55–55.75 s.
- Scenes: question card · Employees table (Department/Salary highlighted, HR/Sales/IT groups) · query typed on the
  spoken words with syntax highlight · result grid (HR 70000, Sales 80000, IT 50000 with sums) · challenge SUM() → AVG().
- Captions: user's script wording, phrase-level pop-ups, Noto Sans Telugu + Inter, SQL keywords in amber JetBrains Mono.
- Composition: reels/src/SqlReel.tsx (per-video), fonts bundled in reels/public/fonts.

## Open items
- Line 1 of the script ("SQL interview లో ఒక question అడిగారు అనుకోండి.") and the last line
  ("ఇలాంటి SQL interview questions కోసం follow అవ్వండి!") are not in the audio: the first is the card label,
  the last is shown as the end card text.
- Telugu caption timing is matched to speech spans; the wording is the user's script, not a re-transcription.

## Revision 2 (layout)
- Face top 40% (768 px) / MySQL Workbench bottom 60% edge to edge for the whole video; no margins or black padding.
- Workbench grows to ~65% and the query zooms ×1.1 while SUM() and GROUP BY are explained (33.75–48.45 s src).
- Larger table (34 px rows), result grid (42–48 px), captions in a band inside the Workbench, away from the face.
- Captions highlight GROUP BY, SUM(), Department and Salary.
- After "Comment your answer" the face expands to full screen with a slow ×1.1 push-in, then the follow card.
- Audio: same chain plus a light downward expander for room tail; −14 LUFS, −1.5 dBTP.
- Deliverable: output/sql-groupby-reel-v2.mp4.

## Revision 3 (natural face)
- Removed all picture processing: no colour change, denoise, sharpening, face light or brightness. Only the lanczos resize to 1080x1920.
- Deliverable: output/sql-groupby-reel-v3.mp4.
