# SQL Reel: "SQL అంటే ఏంటి?" (Instagram Reel edit)

**Deliverables (in `output/`)**
| File | What it is |
|---|---|
| `SQL_Reel_final.mp4` | Final reel: 1080×1920, 30 fps, H.264 High ~16 Mbps, AAC 320 kbps / 48 kHz, 41.0 s |
| `SQL_Reel_audio.wav` | Final mix, 24-bit / 48 kHz WAV (−14.5 LUFS integrated, −3.7 dBFS peak) |
| `SQL_Reel_cover.jpg` | Reel cover / thumbnail 1080×1920; text sits inside the 3:4 profile-grid crop (`python thumbnail.py [frame]`) |
| `SQL_Reel_captions.srt` | Telugu + English captions on the edited timeline (to upload or edit) |

## What was spoken (from the footage, adapted from the brief)
The recording is 43.7 s long. Removing pauses brings it to **41.0 s**, so it lands below the 45–60 s guide without padding.
The actual script differs from the brief in places (for example "But trust me, it's very simple" and the "Structured Query Language" line), and the graphics follow what is actually said.

| Edited time | Speech | Visual |
|---|---|---|
| 0.0–4.4 | చాలామందికి SQL అనగానే ఏదో complicated coding అనిపిస్తుంది | slow push-in · **SQL** title (whoosh) · "Complicated Coding?" with wobbling ? |
| 4.4–6.6 | But trust me, it's very simple! | punch-in · red strike-through · **VERY SIMPLE!** pop (pop sfx) |
| 6.6–10.4 | ఒక చిన్న example చూద్దాం. మీ school లో 100 students ఉన్నారనుకోండి | clean talking head → 100-student classroom grid |
| 10.4–13.7 | వాళ్ళ names, marks, attendance అన్నీ ఒక DATABASE లో | Students table builds column by column as each word is said |
| 13.7–19.6 | store చేశారనుకోండి. ఇప్పుడు 90 marks కంటే ఎక్కువ వచ్చిన students… | **90+** badge, Marks column highlighted, 3 rows turn green (soft ding) |
| 19.6–21.8 | ఒక్కొక్కరి records check చేయనక్కర్లేదు | manual "one by one" magnifier search |
| 21.8–24.4 | Just ఒక్క SQL query రాస్తే చాలు! | punch-in · code card types `SELECT * FROM Students` / `WHERE Marks > 90;` · WHERE clause highlighted |
| 24.4–30.5 | మనకు కావాల్సిన information వచ్చేస్తుంది… database → data retrieve | query "runs", result table (Ravi 95, Kiran 92, Suresh 98) reveals · Database → SQL → Data diagram |
| 30.5–33.2 | ఉపయోగించేదే SQL — Structured Query Language | **SQL** = **S**tructured **Q**uery **L**anguage |
| 33.2–38.5 | ఈ series లో SQL ని zero నుంచి advanced level వరకు, చాలా simple గా నేర్చుకుందాం | **SQL FROM ZERO TO ADVANCED** + progress bar · "Learn SQL Step by Step" |
| 38.5–41.0 | Let's start learning SQL together! | **LET'S LEARN SQL TOGETHER!** (closing chime) |

**Please proofread these caption words.** The speech recogniser was unsure of them, so I reconstructed them from context:
`ఉన్నారనుకోండి` (9.8 s), `చేయనక్కర్లేదు` (21.1 s), `ఉపయోగించేదే` (31.0 s), `నేర్చుకుందాం` (37.6 s).
To correct a caption, edit `CAPTIONS` in `edit.py` and re-run `python build.py render`.

## Edit choices
- **Cuts:** 13 kept speech segments. Pauses are trimmed to about 0.2 s, and the jump cuts are hidden by alternating 100% and 103–108% framing.
- **Zoom:** anchored on the face. There are three punch-ins (VERY SIMPLE, "ఒక్క SQL query", "Structured Query Language") and slow pushes on the hook and outro. No zoom goes above 108%.
- **Grade:** light denoise, +exposure/gamma, +6% contrast and a slightly reduced red cast. No beauty filter or skin smoothing.
- **Consistent look:** the phone's auto-exposure changed during the take: the first ~7 s were brighter, flatter and paler, then the image settled darker and warmer.
  Each frame now gets its own tone curve per colour channel. The curve is anchored on the static background (wall, wood panel, shelf) and on your skin tone, and maps both onto one reference look.
  This keeps brightness, contrast, saturation and skin colour the same throughout. Skin varies by at most 4/255 between frames, so there's no flicker.
- **HD enhance:** the footage is resampled once from 720p to 1080p (Lanczos), then gets a luma-only detail sharpen with a noise threshold and a touch of clarity.
  The export is H.264 High at about 16 Mbps (CRF 15, tune film), comfortably above what Instagram keeps after re-compression.
- **Layout:** the face is never covered. Graphics sit on the chest (y 1000–1355). Captions are centred at y 1432, inside Instagram's safe area and clear of the right-hand buttons and the bottom UI.
- **Captions:** Noto Sans Telugu Bold plus Montserrat ExtraBold, white with a dark stroke. SQL, DATABASE, 90, 100 students, ADVANCED and VERY SIMPLE are in yellow. Captions are never more than two lines.
- **Audio:** high-pass 80 Hz, FFT noise reduction, −2 dB at 250 Hz (mud), +2.5 dB at 3.5 kHz (presence), de-esser, 3:1 compression, two-pass loudness normalisation.
  The music bed is synthesised (royalty-free). It sits about 20 dB under the voice and ducks a further 5 dB while you speak.
  There are 6 sound effects, each placed at a visual moment.

## Rebuild
```bash
python build.py all                  # prep (cut + grade + voice) -> audio mix -> render
python build.py stills 5.9,16.1      # check frames at edited-timeline seconds -> checks/
python make_audio_assets.py 41.5     # regenerate sfx + music bed
```
Put the original recording at `source/VID_20261127_031017_618_bsl.mp4`. The `source/` and `work/` folders are git-ignored.
Requires ffmpeg, numpy, pillow (with libraqm for Telugu shaping) and opencv-python.
`edit.py` holds all creative decisions (cuts, zooms, captions, sfx cues, table data). `build.py` contains the engine.
