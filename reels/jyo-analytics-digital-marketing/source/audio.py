import numpy as np, subprocess, wave
SR=48000; DUR=44.5; N=int(SR*DUR)
rng=np.random.default_rng(3)
def load(p):
    raw=subprocess.run(["ffmpeg","-v","error","-i",p,"-f","s16le","-ac","2","-ar",str(SR),"-"],capture_output=True).stdout
    return np.frombuffer(raw,np.int16).astype(np.float32).reshape(-1,2)/32768
vo=load('src/vo48.wav'); VO=np.zeros((N,2),np.float32); VO[:min(N,len(vo))]=vo[:N]
# ---------- music bed ----------
mus=np.zeros(N,np.float32)
def ks(freq,dur,amp=1.0,damp=0.996):
    n=int(SR*dur); p=int(SR/freq); buf=rng.uniform(-1,1,p).astype(np.float32); out=np.zeros(n,np.float32)
    for i in range(n):
        out[i]=buf[i%p]; buf[i%p]=damp*0.5*(buf[i%p]+buf[(i+1)%p])
    return out*amp
cache={}
def pluck(f,dur=1.2):
    k=round(f,2)
    if k not in cache: cache[k]=ks(f,dur)
    return cache[k]
nf=lambda m:440*2**((m-69)/12)
chords=[[60,64,67,72],[57,60,64,69],[53,57,60,65],[55,59,62,67]]
bpm=96; beat=60/bpm; bar=4*beat
t=0.0; bi=0
pattern=[0,2,1,3,2,1,3,2]
while t<DUR:
    ch=chords[bi%4]
    for k in range(8):
        st=t+k*beat/2
        if st>=DUR: break
        m=ch[pattern[k]]; s=pluck(nf(m)); i0=int(st*SR); e=min(N,i0+len(s)); mus[i0:e]+=s[:e-i0]*(0.55 if k%2 else 0.75)
    # soft bass + pad
    i0=int(t*SR); n=int(bar*SR); e=min(N,i0+n); tt=np.arange(e-i0)/SR
    env=np.minimum(1,tt/0.08)*np.exp(-tt*1.2)
    mus[i0:e]+=0.35*np.sin(2*np.pi*nf(ch[0]-24)*tt)*env
    pad=sum(np.sin(2*np.pi*nf(m)*tt+0.3*np.sin(2*np.pi*0.3*tt)) for m in ch[:3])/3
    penv=np.minimum(1,tt/0.6)*np.minimum(1,(bar-tt)/0.4)
    mus[i0:e]+=0.12*pad*penv
    # shaker on offbeats
    for k in range(4):
        st=t+k*beat+beat/2; i0=int(st*SR); n=int(0.06*SR); e=min(N,i0+n)
        if i0<N:
            nz=rng.normal(0,1,e-i0); nz=np.diff(np.concatenate([[0],nz])); mus[i0:e]+=0.06*nz*np.exp(-np.arange(e-i0)/SR*60)
    t+=bar; bi+=1
mus/=np.abs(mus).max()
# fade in/out
tt=np.arange(N)/SR
mus*=np.minimum(1,tt/1.0)*np.minimum(1,(DUR-tt)/1.5)
# ---------- sfx ----------
sfx=np.zeros(N,np.float32)
def add(t0,sig,g=1.0):
    i0=int(t0*SR); e=min(N,i0+len(sig)); 
    if i0<N: sfx[i0:e]+=sig[:e-i0]*g
def s_pop(f0=700):
    n=int(0.09*SR); x=np.arange(n)/SR; f=f0*np.exp(-x*18)+f0*0.45
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x*45)
def bp_noise(n,lo,hi):
    X=np.fft.rfft(rng.normal(0,1,n)); fr=np.fft.rfftfreq(n,1/SR); X[(fr<lo)|(fr>hi)]=0; y=np.fft.irfft(X,n); return y/np.abs(y).max()
def s_whoosh(d=0.4):
    n=int(d*SR); x=np.linspace(0,1,n); y=np.zeros(n)
    seg=8
    for k in range(seg):
        a=k*n//seg; b=(k+1)*n//seg; c=300+2500*np.sin(np.pi*(k+.5)/seg); y[a:b]=bp_noise(b-a,c*0.6,c*1.4)
    return y*np.sin(np.pi*x)**2
def s_tear(d=0.42):
    n=int(d*SR); y=bp_noise(n,1500,7000); x=np.arange(n)/SR
    crack=(rng.random(n)<0.004).astype(float); crack=np.convolve(crack,np.exp(-np.arange(200)/30),'same')
    env=np.minimum(1,x/0.03)*np.exp(-x*3.5)*(0.5+0.8*crack)
    return y*env
def s_thud():
    n=int(0.35*SR); x=np.arange(n)/SR
    return (np.sin(2*np.pi*(60+80*np.exp(-x*25))*x)*np.exp(-x*12)*1.0 + bp_noise(n,200,3000)*np.exp(-x*40)*0.6)
def s_click():
    n=int(0.03*SR); x=np.arange(n)/SR; return bp_noise(n,2000,8000)*np.exp(-x*300)
def s_ding():
    n=int(0.5*SR); x=np.arange(n)/SR; return (np.sin(2*np.pi*1320*x)+0.5*np.sin(2*np.pi*1980*x))*np.exp(-x*9)
def s_chime():
    out=np.zeros(int(0.7*SR))
    for k,f in enumerate([1568,2093,2637]):
        i=int(k*0.07*SR); n=len(out)-i; x=np.arange(n)/SR; out[i:]+=np.sin(2*np.pi*f*x)*np.exp(-x*7)*0.5
    return out
scene_starts=[(3.18,'tear'),(5.25,'whoosh'),(9.45,'tear'),(12.22,'whoosh'),(14.58,'tear'),(16.93,'whoosh'),(19.88,'tear'),(22.66,'whoosh'),(25.55,'tear'),(30.05,'whoosh'),(33.55,'tear'),(38.2,'whoosh'),(40.95,'tear')]
for t0,k in scene_starts: add(t0-0.02, s_tear() if k=='tear' else s_whoosh(), 0.35 if k=='tear' else 0.3)
pops=[3.2,3.38,3.56,3.3]+[5.45+.22*i for i in range(6)]+[6.3,8.4,9.55,9.65,12.4,12.8,13.0,13.25,13.5,13.7,14.7,14.8,16.4,17.05,17.15]+[18.1+.28*i for i in range(5)]+[20.15,22.0,24.35,25.6,25.7,26.7,30.1,30.2,33.6,33.7]+[34.75+.35*i for i in range(5)]+[36.9,37.1,38.2,38.25]+[38.45+.09*i for i in range(6)]+[39.1]+[41.0+.1*i for i in range(7)]+[41.7,42.2,42.5]
for i,p in enumerate(sorted(set(round(x,2) for x in pops))): add(p, s_pop(600+120*(i%4)), 0.16)
for p in [8.62]: add(p,s_thud(),0.35)
add(10.42,s_whoosh(0.3),0.3); add(10.75,s_thud(),0.3)
for i in range(10): add(14.9+i*0.06,s_click(),0.12)
add(15.6,s_whoosh(0.8),0.22)
for p in [20.1,20.5,20.9]: add(p,s_ding(),0.10)
for i in range(3): add(21.35+i*.22,s_whoosh(0.25),0.15)
for i in range(4): add(23.45+i*.3,s_click(),0.35); add(23.45+i*.3,s_thud()[:4000],0.15)
add(28.9,s_thud(),0.6)
add(31.75,s_click(),0.3)
add(39.38,s_click(),0.35); add(39.7,s_whoosh(0.35),0.25)
add(43.3,s_click(),0.35); add(43.35,s_chime(),0.18); add(24.4,s_chime(),0.12); add(16.45,s_chime(),0.1)
def s_notif():
    out=np.zeros(int(0.6*SR))
    for k,f in enumerate([1175,1568]):
        i=int(k*0.11*SR); n=len(out)-i; x=np.arange(n)/SR; out[i:]+=(np.sin(2*np.pi*f*x)+0.3*np.sin(2*np.pi*2*f*x))*np.exp(-x*10)*0.6
    return out
def s_msg():
    n=int(0.12*SR); x=np.arange(n)/SR; f=900+600*np.exp(-x*40)
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-x*35)
add(0.05,s_notif(),0.35)
add(0.5,s_click(),0.3)
add(0.55,s_whoosh(0.35),0.15)
for t0 in [1.25,1.68,2.2]: add(t0,s_msg(),0.22)
add(2.5,s_chime(),0.1)
sfx=np.clip(sfx,-1,1)
# ---------- mix ----------
vorms=np.sqrt(np.mean(VO[(tt<40.8)]**2))
# music around 10% of voice level (~-20 dB), slightly up after VO ends
mlev=np.where(tt<40.85,0.10,0.10+0.12*np.minimum(1,(tt-40.85)/0.6)).astype(np.float32)
musr=np.sqrt(np.mean(mus**2))
M=mus/musr*vorms*mlev
S=sfx/ (np.sqrt(np.mean(sfx[sfx!=0]**2))+1e-9)*vorms*0.45
mix=VO+ (M+S)[:,None]*np.array([[1,1]],np.float32)
mix=mix.astype(np.float32)
pk=np.abs(mix).max(); print('peak',pk)
wf=wave.open('build/mix.wav','wb'); wf.setnchannels(2); wf.setsampwidth(4 if False else 2); wf.setframerate(SR)
if pk>0.99: mix=mix/pk*0.99
wf.writeframes((mix*32767).astype(np.int16).tobytes()); wf.close()
