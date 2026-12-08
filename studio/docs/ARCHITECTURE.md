# Reel Studio: architecture

Reel Studio is a local-first AI video editor tuned for Instagram Reels. It runs as two
processes on your own machine: a Python backend that does all real media work with FFmpeg
and local models, and a React editor in the browser.

```
┌──────────────────────────── Browser (React + Vite + TypeScript) ───────────────────────────┐
│  Left: Media / Captions / Text / Audio / Effects / AI tools   Right: Inspector (properties) │
│  Centre: Preview (live <video> + caption/text overlay; exact server frame when paused)      │
│  Bottom: multitrack timeline (video, overlay, audio, captions, text, effects, stickers)     │
│  State: one Project JSON document + undo/redo history (patch-free snapshots)               │
└───────────────▲─────────────────────────────────────────────────────────▲──────────────────┘
                │ REST (JSON)                                              │ media (Range requests)
┌───────────────┴──────────────── FastAPI backend (Python) ───────────────┴──────────────────┐
│ api/        routes: projects, media, analysis, captions, assistant, render, jobs             │
│ jobs.py     background thread pool + progress for long work (ingest, Whisper, render)       │
│ media/      probe (ffprobe), proxy (720p H.264 for smooth preview), thumbnails, waveform    │
│ captions/   faster-whisper (word timestamps, EN/TE), keyword scoring, ASS writer (libass)  │
│ vision/     auto colour stats, face track (YuNet), tilt (eye line + Hough), LUT generator, │
│             person segmentation (MediaPipe) for background blur/replace, vid.stab          │
│ audio/      silence detection, voice chain (RNNoise/afftdn, expander, EQ, de-ess,          │
│             compressor), two-pass EBU R128 loudness, music ducking                         │
│ render/     timeline layout (time mapping), FFmpeg filter-graph compiler, export presets   │
│ assistant/  instruction → edit operations (local parser; Claude planner if a key is set)  │
└──────────────────────────────────────────┬──────────────────────────────────────────────────┘
                                           │ subprocess
                         FFmpeg 6 (libx264/NVENC, libass, vid.stab, lut3d, arnndn, loudnorm)
```

## Core idea: one project document, compiled to one FFmpeg graph

Everything the user does edits a single JSON document (`Project`). The preview and the
exporter both read it. Nothing is "baked" into the source footage except two optional,
expensive, cached steps (stabilisation and person segmentation), which produce derived
files keyed by their settings and are swapped in at render time.

Captions are stored as words in **source time** (asset + seconds in the original file).
At render time each word is mapped through the timeline (clip in/out, speed, transitions).
Cutting a pause or speeding a clip therefore never breaks caption sync, and words inside
removed parts disappear on their own.

The render compiler turns the project into:
1. one `-filter_complex` graph: per-clip trim → speed → stabilised/segmented source →
   rotate/tilt fix → crop/reframe → colour (LUT, eq, curves, skin, denoise, sharpen) →
   fit into the 9:16 / 16:9 / 1:1 canvas (fill, fit with blurred background, or custom
   transform) → `xfade` transitions → zoom punch-ins → overlay track → effects (vignette,
   glow, grain) → `ass` subtitles (captions, titles, lower thirds, callouts, arrows,
   stickers, keywords above the head) → output;
2. an audio graph: per-clip `atrim`/`atempo`/volume → `acrossfade` at transitions →
   voice chain → music with fades and side-chain ducking → two-pass `loudnorm` to the
   target loudness (−14 LUFS for Reels by default).

## Technology stack

| Layer | Choice | Why |
|---|---|---|
| Frontend | React 18, Vite, TypeScript, no UI kit | fast dev server, typed project model, full control of a pro dark UI |
| Backend | Python 3.10+, FastAPI, Uvicorn | the ML/CV ecosystem (Whisper, OpenCV, MediaPipe) is in Python |
| Video | FFmpeg 6 | proven, GPU encoders, libass for broadcast-quality text |
| Speech | faster-whisper (CTranslate2 Whisper) | local, word timestamps, English + Telugu, int8 on CPU, CUDA if present |
| Vision | OpenCV (YuNet face detector), MediaPipe Selfie Segmenter | local, small, real-time capable |
| Audio | FFmpeg `arnndn` (RNNoise), `afftdn`, `anlmdn`, `loudnorm`, `sidechaincompress` | local, deterministic |
| AI assistant | rule-based planner (offline) + optional Claude via the Anthropic API | works without keys; free-form understanding with a key |
| Tests | pytest (backend, real renders), Playwright (browser end-to-end) | every feature is exercised on real media |

## Folder structure

```
studio/
  README.md                 feature guide: how each feature works, library, local/API, limits
  docs/ARCHITECTURE.md      this file
  setup.sh                  installs Python + Node deps, builds the frontend, optional models
  run.sh                    starts the backend (serves the built frontend on :8000)
  backend/
    requirements.txt
    app/
      main.py config.py jobs.py storage.py schema.py
      api/ (routes_*.py)
      media/ captions/ vision/ audio/ render/ assistant/
      assets/fonts/         bundled OFL fonts incl. Noto Sans Telugu
    tests/
  frontend/
    src/
      api.ts types.ts
      state/ (store, undo/redo, timeline layout mirror)
      components/ (TopBar, LeftPanel tools, Preview, Inspector, Timeline, Export, Assistant)
      preview/ (caption + text animation renderer shared by the live preview)
    e2e/ (Playwright)
```

## Development plan (phases)

1. Dashboard and editor shell: project list, three-column editor, timeline frame, dark theme.
2. Import (upload, probe, proxy, thumbnails, waveform), playback, trim/split/merge/reorder,
   multitrack timeline with drag, zoom, undo/redo, layers.
3. Captions (Whisper, editable transcript, keyword highlight, animated ASS styles) and
   text/motion graphics (titles, lower thirds, callouts, arrows, stickers, zoom punch-ins).
4. Audio enhancement (denoise, room-tone reduction, clarity, EQ, loudness, music, ducking,
   fades, silence removal).
5. Video enhancement and colour (auto levels/white balance, low light, skin tone, denoise,
   sharpen, LUT looks, stabilise, tilt fix, auto-reframe, background blur/replace/chroma).
6. AI editing assistant (instruction → operations → jobs).
7. Export (720p/1080p/4K, 30/60 fps, presets for Reels, Shorts, YouTube; GPU encode if available).
