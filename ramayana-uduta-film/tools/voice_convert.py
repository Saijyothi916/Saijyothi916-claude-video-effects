"""Convert the narration's voice to the user's own voice (voice conversion, not transcription).

usage: python voice_convert.py <openvoice_repo> <converter_ckpt_dir> <reference_vocals.wav> <in_dir> <out_dir> [tau]

The reference clip is used ONLY for its vocal identity: it is cut into speech chunks by loudness alone
(no speech recognition, nothing is transcribed), and OpenVoice V2's tone-colour converter (MIT) turns each
narration sentence in_dir/NN.wav into the reference speaker's voice -> out_dir/NN.wav.
The words, pacing and pronunciation come from the input narration; the voice timbre comes from the reference.
"""
import glob
import os
import sys
import tempfile

import librosa
import numpy as np
import soundfile as sf

repo, ckpt, ref, src, out = sys.argv[1:6]
tau = float(sys.argv[6]) if len(sys.argv) > 6 else 0.3
sys.path.insert(0, repo)
from openvoice.api import OpenVoiceBaseClass, ToneColorConverter  # noqa: E402

os.makedirs(out, exist_ok=True)
# Upstream ToneColorConverter forwards enable_watermark to a base class that rejects it, so build it without
# the (optional) watermark model directly.
conv = ToneColorConverter.__new__(ToneColorConverter)
OpenVoiceBaseClass.__init__(conv, os.path.join(ckpt, "config.json"), device="cpu")
conv.watermark_model = None
conv.version = getattr(conv.hps, "_version_", "v1")
conv.load_ckpt(os.path.join(ckpt, "checkpoint.pth"))
SR = conv.hps.data.sampling_rate


def speech_chunks(path, tmp, tag, min_len=1.5, max_len=8.0):
    """Split into voiced chunks by loudness only (no transcription)."""
    y, _ = librosa.load(path, sr=SR, mono=True)
    iv = librosa.effects.split(y, top_db=32, frame_length=1024, hop_length=256)
    files, cur = [], []
    for a, b in iv:
        seg = y[a:b]
        if cur and (sum(map(len, cur)) + len(seg)) / SR > max_len:
            files.append(np.concatenate(cur))
            cur = []
        cur.append(seg)
    if cur:
        files.append(np.concatenate(cur))
    paths = []
    for i, c in enumerate(files):
        if len(c) / SR >= min_len:
            p = os.path.join(tmp, f"{tag}_{i:02d}.wav")
            sf.write(p, c, SR)
            paths.append(p)
    return paths


with tempfile.TemporaryDirectory() as tmp:
    ref_chunks = speech_chunks(ref, tmp, "ref")
    print(f"reference: {len(ref_chunks)} speech chunks, "
          f"{sum(sf.info(p).duration for p in ref_chunks):.1f}s used for the voice print")
    tgt_se = conv.extract_se(ref_chunks)
    srcs = sorted(glob.glob(os.path.join(src, "*.wav")))
    src_se = conv.extract_se(srcs)  # the narration voice's own print
    for p in srcs:
        conv.convert(audio_src_path=p, src_se=src_se, tgt_se=tgt_se,
                     output_path=os.path.join(out, os.path.basename(p)), tau=tau)
        print("converted", os.path.basename(p), flush=True)
