# Project notes

## jyo.analytics reels (digital marketing, Telugu + English)
Default brand for every reel and thumbnail: `brands/jyo-analytics/` — read `rules.md` and `guide.md` before editing.
Reference edit: `edit/reel1` (Meta Ads reel). Do not ask about style/thumbnail format again: reuse this one unless the user asks for a change.

### New video
1. `cp -r edit/_template edit/<id>` and copy the source to `edit/<id>/src.mp4`.
2. Transcribe (faster-whisper in `.venv`, pass audio as a numpy array — the bundled `av` can't open files directly). Align the user's script to the speech spans (RMS envelope, −40 dBFS, 10 ms windows).
3. `cut_grade.py`: set `SEG` (speech spans, pauses ≥0.38 s shortened). Check every edge on the waveform for clipped word endings.
4. `plan.py`: set `SUB` (sub-phrases with source times + key-word anchors) → `words.json`.
5. `reel.py`: set `T` key words, `FX`, `TXT3D`, `CARDS`; keep `SHOTS` zoom only in the opening. Check stills (`reel.py chk/s.png --still a,b,c`) before the full render (~20 min).
6. `audio.py` (SFX/music timed from `reel.T`), then mux video_fx.mp4 + mix_master.wav.
7. `cover.py <seconds>` with `TOP_LINE` / `BIG` edited → `cover.jpg`; embed as `attached_pic`.
8. Deliverables (`*.mp4`, `cover.jpg`) stay in `edit/<id>/`; media are git-ignored.

### Environment
- Python: `.venv/bin/python` (repo `scripts/setup.sh`); mediapipe needs `libegl1 libgles2` (apt).
- Telugu fonts: `brands/jyo-analytics/assets/anek-telugu-*-800-normal.ttf` (PIL has raqm shaping).
