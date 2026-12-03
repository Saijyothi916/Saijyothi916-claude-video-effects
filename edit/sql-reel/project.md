# Jyo.analytics — Target Audience reel (Meta Ads, Telugu)

## Session
- Source: SQL_reel_compressed.mp4, 1080×1920, 30 fps, 59.8 s, talking head, clean audio (noise floor ≈ −75 dBFS).
- Output: 1080×1920, 30 fps, full dialogue kept (no cuts), 3D environment composited behind the speaker.

## Decisions
- Audience cards at 5.0 s match this video (Meta Ads topic), not the SQL list from the prompt:
  Small Business Owners · Boutique & Local Shops · Meta Ads Beginners · Freelance Marketers · Anyone Running Ads.
- Subtitles: Telugu + English as spoken (from the provided script), English keywords highlighted.
- Face never covered: graphics live above the head (stage zone y≈200–600) and at the sides; subtitles below the chin.
- Person cut-out: MediaPipe selfie segmenter + guided filter (scripts/fx.py Tracker); lower body kept opaque from the
  original frame so arms never thin out at the frame edges.
- Music and SFX are synthesized in code (no third-party licence needed).
- Voice: HPF 80 Hz, −2.5 dB @250 Hz, +2.5 dB @3.5 kHz, +1.5 dB air shelf, de-esser, 3:1 compression; master −14 LUFS.

## Open items (to verify)
- Line timings were aligned from pauses in the audio (Whisper can't transcribe this Telugu reliably); word highlights
  inside a line are proportional, not exact.
- Profile wall shows "Jyo.analytics", "Digital Marketing · Data · AI" and categories Meta Ads / Audience / Analytics /
  AI Tools — chosen by the editor, confirm they match the real profile.
- Targeting panel example values (Hyderabad, Fashion, Shopping, age slider) are illustrative.
