"""Transcribe a video: ElevenLabs Scribe when a key is set, otherwise free and local.

Extracts mono 16kHz audio via ffmpeg. With ELEVENLABS_API_KEY, uploads to
Scribe with verbatim + diarize + audio events + word-level timestamps.
Without a key, runs Whisper on this computer (mlx-whisper on Apple Silicon
if installed, else faster-whisper, installed on first use) and writes the
same JSON shape ({"words": [{"text", "start", "end", "type", "speaker_id"}]}),
so every other helper works unchanged. Local mode has no speaker labels or
audio events, and Whisper tends to drop filler words. Force it with
--local, or VIDEO_USE_TRANSCRIBER=local. WHISPER_MODEL picks the size
(default "small"; "base" is faster, "large-v3" more accurate).
Output: <edit_dir>/transcripts/<video_stem>.json.

Cached: if the output file already exists, the upload is skipped.

Usage:
    python helpers/transcribe.py <video_path>
    python helpers/transcribe.py <video_path> --edit-dir /custom/edit
    python helpers/transcribe.py <video_path> --language en
    python helpers/transcribe.py <video_path> --num-speakers 2
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests


SCRIBE_URL = "https://api.elevenlabs.io/v1/speech-to-text"


def load_api_key() -> str:
    """Return the ElevenLabs key, or "" to use free local transcription."""
    if os.environ.get("VIDEO_USE_TRANSCRIBER", "").lower() == "local":
        return ""
    for candidate in [Path(__file__).resolve().parent.parent / ".env", Path(".env")]:
        if candidate.exists():
            for line in candidate.read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                if k.strip() == "ELEVENLABS_API_KEY":
                    return v.strip().strip('"').strip("'")
    return os.environ.get("ELEVENLABS_API_KEY", "").strip()


def extract_audio(video_path: Path, dest: Path) -> None:
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
        str(dest),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def call_scribe(
    audio_path: Path,
    api_key: str,
    language: str | None = None,
    num_speakers: int | None = None,
) -> dict:
    data: dict[str, str] = {
        "model_id": "scribe_v1",
        "diarize": "true",
        "tag_audio_events": "true",
        "timestamps_granularity": "word",
    }
    if language:
        data["language_code"] = language
    if num_speakers:
        data["num_speakers"] = str(num_speakers)

    with open(audio_path, "rb") as f:
        resp = requests.post(
            SCRIBE_URL,
            headers={"xi-api-key": api_key},
            files={"file": (audio_path.name, f, "audio/wav")},
            data=data,
            timeout=1800,
        )

    if resp.status_code != 200:
        raise RuntimeError(f"Scribe returned {resp.status_code}: {resp.text[:500]}")

    return resp.json()


def call_local(audio_path: Path, language: str | None = None) -> dict:
    """Free on-device transcription, returned in Scribe's JSON shape."""
    model_name = os.environ.get("WHISPER_MODEL", "small")
    words: list[dict] = []
    try:
        import mlx_whisper  # Apple Silicon, fastest when available
        repo = {"small": "mlx-community/whisper-small-mlx", "base": "mlx-community/whisper-base-mlx"}.get(
            model_name, "mlx-community/whisper-large-v3-turbo")
        r = mlx_whisper.transcribe(str(audio_path), path_or_hf_repo=repo, word_timestamps=True,
                                   language=language)
        raw = [(w["word"], w["start"], w["end"]) for seg in r["segments"] for w in seg.get("words", [])]
        lang = r.get("language")
    except ImportError:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            print("  installing the free local transcriber (one time, about 1 minute)...", flush=True)
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=True)
            from faster_whisper import WhisperModel
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        segs, info = model.transcribe(str(audio_path), word_timestamps=True, vad_filter=True,
                                      language=language)
        raw = [(w.word, w.start, w.end) for seg in segs for w in (seg.words or [])]
        lang = info.language
    prev_end = None
    for text, start, end in raw:
        text = text.strip()
        if not text:
            continue
        if prev_end is not None and start > prev_end:
            words.append({"text": " ", "start": round(prev_end, 3), "end": round(start, 3),
                          "type": "spacing", "speaker_id": "speaker_0"})
        words.append({"text": text, "start": round(start, 3), "end": round(end, 3),
                      "type": "word", "speaker_id": "speaker_0"})
        prev_end = end
    return {"language_code": lang, "text": " ".join(w["text"] for w in words if w["type"] == "word"),
            "words": words, "transcriber": f"local-whisper-{model_name}"}


def transcribe_one(
    video: Path,
    edit_dir: Path,
    api_key: str,
    language: str | None = None,
    num_speakers: int | None = None,
    verbose: bool = True,
) -> Path:
    """Transcribe a single video. Returns path to transcript JSON.

    Cached: returns existing path immediately if the transcript already exists.
    """
    transcripts_dir = edit_dir / "transcripts"
    transcripts_dir.mkdir(parents=True, exist_ok=True)
    out_path = transcripts_dir / f"{video.stem}.json"

    if out_path.exists():
        if verbose:
            print(f"cached: {out_path.name}")
        return out_path

    if verbose:
        print(f"  extracting audio from {video.name}", flush=True)

    t0 = time.time()
    with tempfile.TemporaryDirectory() as tmp:
        audio = Path(tmp) / f"{video.stem}.wav"
        extract_audio(video, audio)
        size_mb = audio.stat().st_size / (1024 * 1024)
        if api_key:
            if verbose:
                print(f"  uploading {video.stem}.wav ({size_mb:.1f} MB)", flush=True)
            payload = call_scribe(audio, api_key, language, num_speakers)
        else:
            if verbose:
                print(f"  transcribing {video.stem} locally (no ElevenLabs key, free)", flush=True)
            payload = call_local(audio, language)

    out_path.write_text(json.dumps(payload, indent=2))
    dt = time.time() - t0

    if verbose:
        kb = out_path.stat().st_size / 1024
        print(f"  saved: {out_path.name} ({kb:.1f} KB) in {dt:.1f}s")
        if isinstance(payload, dict) and "words" in payload:
            print(f"    words: {len(payload['words'])}")

    return out_path


def main() -> None:
    ap = argparse.ArgumentParser(description="Transcribe a video (ElevenLabs Scribe, or free local Whisper)")
    ap.add_argument("video", type=Path, help="Path to video file")
    ap.add_argument(
        "--edit-dir",
        type=Path,
        default=None,
        help="Edit output directory (default: <video_parent>/edit)",
    )
    ap.add_argument(
        "--language",
        type=str,
        default=None,
        help="Optional ISO language code (e.g., 'en'). Omit to auto-detect.",
    )
    ap.add_argument(
        "--num-speakers",
        type=int,
        default=None,
        help="Optional number of speakers when known. Improves diarization accuracy.",
    )
    ap.add_argument("--local", action="store_true", help="Use free local Whisper even if a key is set")
    args = ap.parse_args()
    if args.local:
        os.environ["VIDEO_USE_TRANSCRIBER"] = "local"

    video = args.video.resolve()
    if not video.exists():
        sys.exit(f"video not found: {video}")

    edit_dir = (args.edit_dir or (video.parent / "edit")).resolve()
    api_key = load_api_key()

    transcribe_one(
        video=video,
        edit_dir=edit_dir,
        api_key=api_key,
        language=args.language,
        num_speakers=args.num_speakers,
    )


if __name__ == "__main__":
    main()
