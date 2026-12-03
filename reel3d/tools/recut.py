"""Tighten pacing: remove dead air between phrases, speed picture+voice together (lip sync kept),
map aligned word timings onto the new timeline. Audio is the master clock."""
import json,wave,numpy as np,subprocess,sys
SP=sys.argv[1]           # scratch dir with aligned.json, lines.json, word_line.json
R='/home/user/Saijyothi916-claude-video-effects'
SPEED=1.12; FPS=30
KEEP_TAIL=0.10; KEEP_HEAD=0.07   # breath kept after a phrase / before the next
w=wave.open(f'{R}/edit/sql-reel/audio16k-source.wav');sr=w.getframerate()
a=np.frombuffer(w.readframes(w.getnframes()),np.int16)/32768
win=int(sr*0.01);n=len(a)//win
env=20*np.log10(np.sqrt((a[:n*win].reshape(n,win)**2).mean(1))+1e-9)
thr=np.percentile(env,95)-24
sp=env>thr
# speech spans (10 ms), bridge gaps < 120 ms (inside words), drop blips < 60 ms
spans=[];i=0
while i<n:
    if sp[i]:
        j=i
        while j<n and sp[j]: j+=1
        spans.append([i*0.01,j*0.01]);i=j
    else:i+=1
m=[]
for s in spans:
    if m and s[0]-m[-1][1]<0.12: m[-1][1]=s[1]
    else: m.append(s)
spans=[s for s in m if s[1]-s[0]>=0.06]
dur=len(a)/sr
# segments to keep
segs=[]
for k,(s,e) in enumerate(spans):
    st=max(0,s-KEEP_HEAD); en=min(dur,e+KEEP_TAIL)
    if segs and st<=segs[-1][1]: segs[-1][1]=max(segs[-1][1],en)
    else: segs.append([st,en])
snap=lambda x: round(x*FPS)/FPS
segs=[[snap(s),snap(e)] for s,e in segs]
segs=[s for s in segs if s[1]-s[0]>=2/FPS]
# mapping
outs=[];acc=0
for s,e in segs: outs.append(acc); acc+=e-s
def M(t):
    for (s,e),o in zip(segs,outs):
        if t<s: return o/SPEED
        if t<=e: return (o+t-s)/SPEED
    return acc/SPEED
total=acc/SPEED
# words: snap starts out of silence, ends to last speech
words=json.load(open(f'{SP}/aligned.json'));wl=json.load(open(f'{SP}/word_line.json'))
for k,wd in enumerate(words):
    s,e=wd['start'],wd['end']
    i0=int(s*100);i1=int(e*100)
    idx=np.where(sp[i0:i1])[0]
    if len(idx): s=max(s,(i0+idx[0])*0.01-0.02); e=min(e,(i0+idx[-1]+1)*0.01+0.03)
    wd['src_start'],wd['src_end']=round(s,3),round(e,3)
    wd['start'],wd['end']=round(M(s),3),round(M(e),3);wd['line']=wl[k]
lines=json.load(open(f'{SP}/lines.json'))
json.dump({'speed':SPEED,'segments':segs,'duration':total,'words':words,'lines':lines},open(f'{R}/edit/sql-reel/captions.json','w'),ensure_ascii=False,indent=0)
removed=dur-acc
print(f'segments {len(segs)}  source {dur:.2f}s -> kept {acc:.2f}s (removed {removed:.2f}s dead air) -> x{SPEED} = {total:.2f}s')
# build the ffmpeg graphs
vf=[];af=[]
for k,(s,e) in enumerate(segs):
    vf.append(f'[0:v]trim=start={s:.4f}:end={e:.4f},setpts=PTS-STARTPTS[v{k}]')
    d=e-s
    af.append(f'[1:a]atrim=start={s:.4f}:end={e:.4f},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,afade=t=out:st={max(0,d-0.02):.4f}:d=0.02[a{k}]')
K=len(segs)
g=';'.join(vf+af)+';'+''.join(f'[v{k}]' for k in range(K))+f'concat=n={K}:v=1:a=0,setpts=PTS/{SPEED},fps={FPS}[vo];'+''.join(f'[a{k}]' for k in range(K))+f'concat=n={K}:v=0:a=1,atempo={SPEED}[ao]'
open(f'{SP}/recut_graph.txt','w').write(g)
subprocess.run(['ffmpeg','-v','error','-y','-c:v','libvpx-vp9','-i',f'{R}/edit/sql-reel/person_v3.webm','-i',f'{R}/edit/sql-reel/source.mp4','-filter_complex_script',f'{SP}/recut_graph.txt','-map','[vo]','-c:v','libvpx-vp9','-pix_fmt','yuva420p','-b:v','10M','-deadline','realtime','-cpu-used','8','-row-mt','1','-auto-alt-ref','0','-an',f'{R}/edit/sql-reel/person_cut.webm','-map','[ao]','-ar','48000','-ac','2',f'{R}/edit/sql-reel/audio/voice_raw_cut.wav'],check=True)
print('ok')
