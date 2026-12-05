# Synthesized SFX bed + soft music bed (all generated here: no third-party audio, no licence issues)
import json, numpy as np, wave, sys
SR=48000; D=59.8; N=int(SR*D)
rng=np.random.default_rng(7)
data=json.load(open(sys.argv[1])); out=sys.argv[2]
def env(n,a,r):
    e=np.ones(n); a=int(a*SR); r=int(r*SR); 
    if a: e[:a]=np.linspace(0,1,a)
    e[-r:]*=np.exp(-np.linspace(0,6,r)); return e
def lp(x,c):  # one-pole lowpass, c in 0..1
    y=np.zeros_like(x); s=0.
    for i in range(len(x)): s+=c*(x[i]-s); y[i]=s
    return y
def whoosh(d=0.45):
    n=int(d*SR); x=rng.standard_normal(n); t=np.linspace(0,1,n)
    # sweep: moving band via two lowpasses
    y=np.zeros(n); s1=s2=0.
    for i in range(n):
        c=0.02+0.25*np.sin(np.pi*t[i])**2; s1+=c*(x[i]-s1); s2+=c*0.5*(x[i]-s2); y[i]=s1-s2
    return y*np.sin(np.pi*t)**1.5*2.2
def pop(d=0.12):
    n=int(d*SR); t=np.arange(n)/SR; f=900*np.exp(-t*28)+380
    return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*38)*0.9
def click(d=0.03):
    n=int(d*SR); t=np.arange(n)/SR
    return (rng.standard_normal(n)*0.5+np.sin(2*np.pi*2500*t))*np.exp(-t*260)*0.6
def tick(): return click()*0.8
def ding(d=0.9):
    n=int(d*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*1318.5*t)+0.5*np.sin(2*np.pi*1975.5*t)+0.25*np.sin(2*np.pi*2637*t))*np.exp(-t*6)*0.35
def glitch(d=0.16):
    n=int(d*SR); x=np.sign(np.sin(2*np.pi*np.repeat(rng.uniform(150,900,8),n//8+1)[:n]*np.arange(n)/SR))
    return x*0.18*env(n,0.002,0.05)
def typing(d=0.55):
    y=np.zeros(int(d*SR))
    for k in range(int(d/0.065)):
        c=click()*rng.uniform(0.5,0.9); i=int((k*0.065+rng.uniform(0,0.02))*SR)
        y[i:i+len(c)]+=c[:len(y)-i]
    return y
def swoosh(): return whoosh(0.3)*0.8
G={"whoosh":(whoosh,0.55),"swoosh":(swoosh,0.5),"pop":(pop,0.45),"click":(click,0.5),"tick":(tick,0.4),
   "ding":(ding,0.6),"glitch":(glitch,0.5),"type":(typing,0.35)}
sfx=np.zeros(N)
for ev in data["sfx"]:
    fn,g=G[ev["k"]]; x=fn()*g
    i=int(ev["t"]*SR)-(int(0.18*SR) if ev["k"] in("whoosh","swoosh") else 0)
    i=max(i,0); m=min(len(x),N-i); sfx[i:i+m]+=x[:m]
# music: soft pad Am–F–C–G, 84 bpm, warm lowpassed + gentle kick/hat
bpm=84; beat=60/bpm; bar=4*beat
chords=[[57,60,64],[53,57,60],[48,55,60,64],[55,59,62]]
mus=np.zeros(N); t=np.arange(N)/SR
hz=lambda m:440*2**((m-69)/12)
for b in range(int(D/bar)+1):
    s=int(b*bar*SR); e=min(N,int((b+1)*bar*SR)+int(0.3*SR))
    if s>=N: break
    tt=np.arange(e-s)/SR; ch=chords[b%4]; seg=np.zeros(e-s)
    for m in ch:
        f=hz(m); seg+=np.sin(2*np.pi*f*tt)+0.3*np.sin(2*np.pi*2*f*tt+0.3)+0.12*np.sin(2*np.pi*3*f*tt)
    seg+=0.8*np.sin(2*np.pi*hz(ch[0]-12)*tt)
    a=np.minimum(1,tt/0.35)*np.minimum(1,(len(tt)/SR-tt)/0.4)
    mus[s:e]+=seg*a*0.12
    # arp pluck on 8ths
    for k in range(8):
        ps=s+int(k*beat/2*SR); pn=int(0.4*SR)
        if ps+pn>N: break
        m=ch[[0,1,2,1,0,2,1,2][k]%len(ch)]+12; pt=np.arange(pn)/SR
        mus[ps:ps+pn]+=np.sin(2*np.pi*hz(m)*pt)*np.exp(-pt*9)*0.06
    for k in range(4):
        ks=s+int(k*beat*SR); kn=int(0.25*SR)
        if ks+kn>N: break
        kt=np.arange(kn)/SR
        if k in(0,2): mus[ks:ks+kn]+=np.sin(2*np.pi*(50+90*np.exp(-kt*30))*kt)*np.exp(-kt*14)*0.35
        hs=ks+int(beat/2*SR); hn=int(0.05*SR)
        if hs+hn<N: mus[hs:hs+hn]+=rng.standard_normal(hn)*np.exp(-np.arange(hn)/SR*90)*0.03
mus=lp(mus,0.25)
fade=np.ones(N); fade[:int(1.0*SR)]=np.linspace(0,1,int(1.0*SR)); fade[-int(1.5*SR):]=np.linspace(1,0,int(1.5*SR))
mus*=fade
def wr(p,x):
    x=np.clip(x/ (np.abs(x).max()+1e-9)*0.9,-1,1)
    w=wave.open(p,'w'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x*32767).astype(np.int16).tobytes()); w.close()
wr(out+"/sfx.wav",sfx); wr(out+"/music.wav",mus)
print("ok")
