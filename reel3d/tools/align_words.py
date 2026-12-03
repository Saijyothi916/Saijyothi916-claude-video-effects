import torch,torchaudio,json,wave,numpy as np,re
from transformers import Wav2Vec2ForCTC, AutoTokenizer
from uroman import Uroman
ur=Uroman()
M='MahmoudAshraf/mms-300m-1130-forced-aligner'
model=Wav2Vec2ForCTC.from_pretrained(M).eval();tk=AutoTokenizer.from_pretrained(M)
vocab=tk.get_vocab()
words=json.load(open('script_words.json'))
def norm(x):
    r=ur.romanize_string(x).lower();r=re.sub(r"[^a-z']","",r);return r
roman=[norm(x) for x in words]
keep=[i for i,r in enumerate(roman) if r]
w=wave.open('/home/user/Saijyothi916-claude-video-effects/edit/sql-reel/audio16k-source.wav')
a=torch.from_numpy(np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768)
a=(a-a.mean())/(a.std()+1e-7)
with torch.inference_mode():
    em=torch.log_softmax(model(a[None]).logits,-1)
blank=vocab.get('<pad>',0)
star=None
toks=[];owner=[]
for j,i in enumerate(keep):
    for ch in roman[i]:
        if ch in vocab: toks.append(vocab[ch]);owner.append(j)
al,sc=torchaudio.functional.forced_align(em,torch.tensor([toks]),blank=blank)
al=al[0].tolist();sc=sc[0].exp().tolist()
fr=a.shape[0]/em.shape[1]/16000
# token spans
spans=[];ti=-1;prev=blank
for f,(t,s) in enumerate(zip(al,sc)):
    if t!=blank and (t!=prev or prev==blank):
        ti+=1;spans.append([f,f,s])
    elif t!=blank: spans[-1][1]=f
    prev=t
out=[]
for j,i in enumerate(keep):
    idx=[k for k,o in enumerate(owner) if o==j]
    st=spans[idx[0]][0]*fr;en=(spans[idx[-1]][1]+1)*fr
    out.append({'text':words[i],'start':round(st,3),'end':round(en,3)})
json.dump(out,open('aligned.json','w'),ensure_ascii=False)
for o in out: print(o['start'],o['end'],o['text'])
