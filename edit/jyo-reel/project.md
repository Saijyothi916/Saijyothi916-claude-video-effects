# Jyo Analytics — "Career start" reel

## Session
Sources: career_part1.mp4 (29.7 s, 720x1280), career_part2.mp4 (30.2 s, 720x1280), jyo-analytics-home-tour.mp4 (28.6 s, 1080x1920, no audio), purple wallpaper (540x960).

## Strategy / brief (from the prompt)
- 9:16, wallpaper as permanent background, website = main layer (phone-style card), presenter = circular PiP bottom-right.
- Hook 0–2 s: "Career start చేయాలనుకుంటున్నారా?" (Plus Jakarta Sans 800 + Noto Sans Telugu 800), word-rise + wipe reveal.
- Captions: all speech, Tenglish exactly as spoken, keywords (career, learning, website, free, roadmaps, Jyo Analytics, 16, 100, dashboard) in peach #FFB48A.
- Music: original bed synthesized in scripts/music.py (no licence issue), ~18 dB under the voice, sidechain ducked.

## Decisions
- v2 cut (tight): 35 segments, every pause >= 0.15 s cut to ~0.1 s (pads 50/70 ms), 49.6 s of speech + 2.8 s end card = 52.4 s. v1 was: 16 segments, pauses > 0.35 s compressed to ~0.22 s, threshold = p95 − 20 dB (−41 dB) so quiet word endings are kept; 0 edge warnings. 59.9 s of source → 53.4 s of speech + 2.8 s end card = 56.2 s.
- No denoise: the phone already gated the silence (noise floor −inf), denoise would only add artifacts. Voice: HPF 80, −1.5 dB @250 Hz, +1.8 dB @3.2 kHz, de-esser, 2.5:1 compression; no pitch change.
- Website tour sections play at 1x (original scrolling kept) then hold on a readable frame with a slow 1.00→1.07 push-in; 0.2 s crossfades. Section map: scripts/sections.json.
- Speech/website mapping: hero → comebacks → dashboard ("Open today's plan" tap) → roadmaps ("16 career paths" badge) → phase plan → day-by-day plan (Day 4 check on "mark") → progress → AI hub/interview → YouTube → creator + CTA card → end card.
- Presenter: crop 560x560 around the face, contrast 1.06, brightness +0.015, saturation 1.04, light unsharp; no skin smoothing.

## Open items (to verify)
- Website hero says "18 career roadmaps"; the voice says "16 career paths". The badge shows the spoken 16. Decide which is right.
- "Let's learn, grow and build our careers together!" is in the script but not in the recording; it is shown as on-screen text on the end card only.
- Publishing only after the creator's "yes".

## v2 changes
- Intro: presenter full-screen (with alternating 7% punch-in on each jump cut) until "Anduke…" (10.15 s), then a 0.8 s zoom-out morph into a 240 px circle top-right; the website card zooms in behind it. Face square (x120–1020, y322–1222 of the 1080x1920 presenter frame) stays inside the window at every stage.
- Hook moved below the chin; captions full width, start after the hook (2.3 s).
- "Built for comebacks" section dropped (it was under the full-screen intro); website opens on the hero.
- End card uses the clean wallpaper (the original headline collided with the corner window).
