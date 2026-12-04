# jyo.analytics — Reel editing & thumbnail style guide

Reference video: `edit/reel1` (Meta Ads reel, 11.7K views in 20 minutes). Reference thumbnail: `assets/thumbnail-reference.jpg`.
Start every new digital-marketing reel from `edit/_template/` (copy it to `edit/<id>/`). Steps are in `/CLAUDE.md`.

## Output
- 1080×1920, 9:16, 30 fps, H.264, AAC 256k, `+faststart`; 30–45 s typical.
- Cover JPG embedded in the MP4 as cover art and delivered separately for Instagram “Edit cover”.

## Thumbnail (cover) format
- **Frame:** a sharp frame from the video, eyes open, looking at camera, with an expressive gesture (pointing up works best). Taken from the graded cut.
- **Recompose:** shift the frame down ~300 px to open space above the head; fill the top with a soft blurred reflection of the wall. Never stretch or reshape the face/body.
- **Depth:** background blurred (σ≈7) behind the person via the selfie mask; top 40 % darkened for title contrast; gentle vignette.
- **Text block (top, centered):**
  1. Small white question line, Anek Telugu 800, 76 px, Tenglish (e.g. “New Customers కావాలా?”). `?` is drawn in the Latin font (Telugu font has no `?`).
  2. Big **3D gold** title, Anton, ~250 px, `#FFC837` with dark-gold extrusion `#965C0A`, slight perspective tilt (-8°, 6°), max 1000 px wide, 1–2 words (e.g. “META ADS”).
- **Safe areas:** title and face inside the 3:4 profile-grid crop (y 240–1680). Nothing over the face, raised hand or the product/mic.
- No extra chips/stickers on the cover — one question + one big title only.

## Editing style
**Audio (always, natural voice — never replaced):**
highpass 75 Hz → afftdn (nr 8) → −2.5 dB @ 280 Hz (boxiness) → +1.5 dB low-shelf 160 Hz (warmth) → +2.8 dB @ 3.3 kHz (presence) → +1.8 dB high-shelf 9.5 kHz (air) → de-esser → compressor 3:1 @ −22 dB + peak catcher → mix → two-pass loudnorm **−14 LUFS**, true peak ≤ −1.5 dB.
- Music: synthesized soft pad + pluck (Am–F–C–G, 92 bpm), ~18 LU under the voice, side-chain ducked.
- SFX (synthesized): soft impact on 3D text / title drops, whoosh on cards, tick on toggles, pop on message bubbles; ≥ 12 dB under voice peaks.

**Cut:**
- Shorten pauses ≥ 0.38 s to ~0.15 s; pad each segment −0.06 s / +0.10 s.
- **Check every cut edge on the waveform**: if there is quiet sound (> −45 dB) just after a segment end or before a start, widen the edge or don't cut that pause — soft Telugu word endings get clipped otherwise.

**Picture:**
- Grade: light denoise (hqdn3d 1.2), contrast 1.07, gentle S-curve, vibrance 0.05, slight cool shadows; skin must stay natural (check a still side by side).
- Subtle background depth blur (σ≈4.5) behind the person every frame.
- **Camera: NO zoom/punch-ins after the opening (~2–3 s).** Only an opening pull-out (1.20 → 1.14), then steady 1.0 framing. Effects' built-in zooms set to 1.0.
- Light vignette (0.22).

**Graphics (on the spoken word, one at a time):**
- 3D floating gold text (Anton, extruded, gentle tilt/bob) above the head, in front of the hair, never over the face: key numbers and terms (“1000s”, “YOUR AUDIENCE”, closing line like “GOOD POST = GOOD AD”).
- Small 3D glass chips on the left wall for targeting facts (📍 5 KM, 🎂 CAKES, 👥 22–40).
- Repo effects that worked: `backdrop-word` (key term behind the head, gold), `apple-toggles` (settings list, drawn small and in front, above the forehead), `headline-box` (example/location title), `messages` (2 enquiry bubbles max, kept below the chin), `huge-strike` (myth word crossed out).
- Instagram-style cards: “Organic reach → Followers only” bar card; blue “Sponsored ✓” pill.
- Accent colour gold `#FFC837` only; white otherwise. No outlines/glow.

**Subtitles:**
- Tenglish exactly as spoken, Telugu in Anek Telugu 800, English in Anek Latin 800, 64 px.
- Chunks ≤ 4 words / ≤ 800 px, current word in gold, dark rounded plate (alpha ~0.6), centered at y≈1335 (below the chin). Trailing punctuation removed.
- Word timing: Whisper is weak on Telugu; align the user's script to the audio's phrase boundaries and distribute words by length, anchoring key words.
