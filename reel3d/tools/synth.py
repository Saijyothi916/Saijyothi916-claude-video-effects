import numpy as np, wave, sys
SR=48000
def save(name,x):
    x=np.clip(x,-1,1); st=np.stack([x,x],1) if x.ndim==1 else x
    w=wave.open(name,'wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((st*32767).astype(np.int16).tobytes());w.close()
def env(n,a,r):
    e=np.ones(n);ai=int(a*SR);ri=int(r*SR)
    if ai: e[:ai]=np.linspace(0,1,ai)
    if ri: e[-ri:]*=np.linspace(1,0,ri)
    return e
def lp(x,c):  # one-pole lowpass, c in Hz (array or scalar)
    c=np.broadcast_to(c,x.shape); a=np.exp(-2*np.pi*c/SR); y=np.zeros_like(x); s=0.0
    for i in range(len(x)): s=(1-a[i])*x[i]+a[i]*s; y[i]=s
    return y
rng=np.random.default_rng(7)
# ---- music: 64 s ambient tech bed, 96 bpm, Am-F-C-G pads + soft pluck arp + sub pulse
dur=64; n=dur*SR; t=np.arange(n)/SR
music=np.zeros((n,2))
chords=[[57,60,64],[53,57,60],[48,55,60,64],[55,59,62]]  # midi
f=lambda m:440*2**((m-69)/12)
bar=60/96*4
for i in range(int(dur/bar)+1):
    ch=chords[i%4]; s=int(i*bar*SR); e=min(n,int((i+1)*bar*SR)+int(0.6*SR)); L=e-s
    if L<=0: continue
    tt=np.arange(L)/SR; pad=np.zeros(L)
    for m in ch:
        for det in (-0.08,0.08):
            pad+=np.sin(2*np.pi*f(m+det/1)*tt*(1+det*0.003))*0.5+0.18*np.sin(2*np.pi*2*f(m)*tt)
    pad*=env(L,0.9,0.9)*0.05
    music[s:e,0]+=pad*(1+0.2*np.sin(tt*0.7)); music[s:e,1]+=pad*(1-0.2*np.sin(tt*0.7))
    # sub on beats
    for b in range(4):
        bs=s+int(b*bar/4*SR); bl=int(0.35*SR)
        if bs+bl>n: break
        bt=np.arange(bl)/SR; sub=np.sin(2*np.pi*f(ch[0]-24)*bt)*np.exp(-bt*9)*0.18
        music[bs:bs+bl]+=sub[:,None]
    # arp eighth notes
    arp=ch+[ch[1]+12,ch[2]+12]
    for k in range(8):
        a0=s+int(k*bar/8*SR); al=int(0.4*SR)
        if a0+al>n: break
        at=np.arange(al)/SR; m=arp[k%len(arp)]+12
        pl=(np.sin(2*np.pi*f(m)*at)+0.3*np.sin(2*np.pi*2*f(m)*at))*np.exp(-at*10)*0.05
        pan=0.5+0.4*np.sin(k)
        music[a0:a0+al,0]+=pl*(1-pan); music[a0:a0+al,1]+=pl*pan
# simple stereo echo for space
d=int(0.375*SR)
for _ in range(3):
    music[d:]+=music[:-d][:, ::-1]*0.28
music=np.tanh(music*1.6)*0.6
music[:int(1.5*SR)]*=np.linspace(0,1,int(1.5*SR))[:,None]
save('music.wav',music)
# ---- sfx
def whoosh(L=0.6,up=True):
    nn=int(L*SR); x=rng.standard_normal(nn); tt=np.linspace(0,1,nn)
    c=(300+5000*tt**2) if up else (5000-4600*tt)
    y=lp(x,c)-lp(x,c*0.25); e=np.sin(np.pi*np.clip(tt,0,1))**2
    return y*e*0.9
def pop():
    nn=int(0.12*SR); tt=np.arange(nn)/SR; fr=900*np.exp(-tt*25)+300
    return np.sin(2*np.pi*np.cumsum(fr)/SR)*np.exp(-tt*35)*0.8
def impact():
    nn=int(1.4*SR); tt=np.arange(nn)/SR
    boom=np.sin(2*np.pi*(45+60*np.exp(-tt*8))*tt)*np.exp(-tt*3.2)
    noise=lp(rng.standard_normal(nn),1200)*np.exp(-tt*6)*0.6
    return (boom+noise)*0.8
def click():
    nn=int(0.04*SR); tt=np.arange(nn)/SR
    return (rng.standard_normal(nn)*np.exp(-tt*220)*0.6+np.sin(2*np.pi*2400*tt)*np.exp(-tt*150)*0.4)
def shimmer():
    nn=int(0.9*SR); tt=np.arange(nn)/SR; y=np.zeros(nn)
    for k,m in enumerate([84,88,91,96]):
        st=int(k*0.07*SR); a=tt[:nn-st]
        y[st:]+=np.sin(2*np.pi*f(m)*a)*np.exp(-a*5)*0.25
    return y
def coins():
    nn=int(1.2*SR); y=np.zeros(nn)
    for k in range(9):
        st=int(rng.uniform(0,0.9)*SR); L=int(0.18*SR); a=np.arange(L)/SR
        if st+L>nn: continue
        fr=rng.uniform(2800,4200); y[st:st+L]+=np.sin(2*np.pi*fr*a)*np.exp(-a*30)*0.3+np.sin(2*np.pi*fr*1.5*a)*np.exp(-a*40)*0.2
    return y
save('whoosh.wav',whoosh());save('whoosh_down.wav',whoosh(0.5,False));save('pop.wav',pop());save('impact.wav',impact())
save('click.wav',click());save('shimmer.wav',shimmer());save('coins.wav',coins())
print('ok')
