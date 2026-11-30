"""Telugu narration with the SYSPIN Telugu Female VITS model (CC-BY-4.0).

usage: python syspin_tts.py <model_dir> <narration.txt> <out_dir>
narration.txt: one line per sentence, "<scene>|<telugu text>".
Writes one wav per sentence (22.05 kHz) so captions can be timed exactly.
"""
import os
import re
import sys

import numpy as np
import soundfile as sf
import torch

model_dir, narration, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
sys.path.insert(0, model_dir)
from extra import CharactersConfig, TTSTokenizer, VitsCharacters, VitsConfig  # noqa: E402

PUNCT = "!¡'(),-.:;¿? "
letters = open(os.path.join(model_dir, "chars.txt"), encoding="utf8").read().strip("\n")
cfg = VitsConfig(
    text_cleaner="multilingual_cleaners",
    characters=CharactersConfig(
        characters_class=VitsCharacters, pad="<PAD>", eos="<EOS>", bos="<BOS>",
        blank="<BLNK>", characters=letters, punctuations=PUNCT, phonemes=None),
)
tok, cfg = TTSTokenizer.init_from_config(cfg)
model_file = sys.argv[4] if len(sys.argv) > 4 else "te_female_vits_30hrs.pt"  # te_male_vits_30hrs.pt for the male voice
net = torch.jit.load(os.path.join(model_dir, model_file))

SR = 22050
lines = [l.split("|", 1)[1] for l in open(narration, encoding="utf8").read().strip().split("\n")]
missing = set()
for i, text in enumerate(lines):
    text = re.sub(r"[🙏'‘’]", "", text)
    parts = [p.strip() for p in text.split("…") if p.strip()]  # "…" = a dramatic pause
    audio = []
    for j, p in enumerate(parts):
        missing |= {c for c in p if c not in letters and c not in PUNCT}
        x = torch.from_numpy(np.array(tok.text_to_ids(p))).unsqueeze(0)
        with torch.no_grad():
            audio.append(net(x).squeeze().cpu().numpy())
        if j < len(parts) - 1:
            audio.append(np.zeros(int(SR * 0.45), dtype=np.float32))
    wav = np.concatenate(audio)
    sf.write(os.path.join(out, f"{i:02d}.wav"), wav, SR)
    print(i, round(len(wav) / SR, 2), flush=True)
print("chars not in model vocab:", missing or "none")
