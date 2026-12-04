import json,sys
from faster_whisper import WhisperModel
m=WhisperModel("medium",compute_type="int8",cpu_threads=4)
import wave,numpy as np
wf=wave.open(sys.argv[1]);a=np.frombuffer(wf.readframes(wf.getnframes()),np.int16).astype(np.float32)/32768
segs,info=m.transcribe(a,language="en",word_timestamps=True,vad_filter=False,
  initial_prompt="Meta Ads antey ekkuva money ayipothayamo adi big brands ki matrame anukuntunnara? Adi nijam kaadu! Rojuki 100 nunchi 200 tho kooda meeru Meta Ads start cheyochu.")
out=[]
for s in segs:
  out.append({"start":s.start,"end":s.end,"text":s.text,"words":[{"w":w.word,"s":w.start,"e":w.end} for w in s.words]})
  print(round(s.start,2),round(s.end,2),s.text,flush=True)
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=1)
