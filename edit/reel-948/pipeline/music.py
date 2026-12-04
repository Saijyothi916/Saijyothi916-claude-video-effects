# Original procedurally-synthesised underscore (royalty-free by construction): soft cinematic pad,
# gentle arpeggio, warm sub pulse from 2 s (after the hook), short riser into the face-drop, outro bloom.
import numpy as np, wave, sys
SR=48000; T=41.5; BPM=84; beat=60/BPM; t=np.arange(int(SR*T))/SR
def n2f(n): return 440*2**((n-69)/12)
def lp(x,a):  # one-pole lowpass
    y=np.empty_like(x); acc=0.0
    for i in range(0,len(x),256):
        seg=x[i:i+256]; out=np.empty_like(seg)
        for j,v in enumerate(seg): acc+=a*(v-acc); out[j]=acc
        y[i:i+256]=out
    return y
chords=[[57,60,64,67],[53,57,60,64],[48,52,55,59],[55,59,62,65]]   # Am7 Fmaj7 Cmaj7 G7(ish)
bar=4*beat; clen=2*bar
pad=np.zeros_like(t); arp=np.zeros_like(t); sub=np.zeros_like(t)
for k in range(int(T/clen)+1):
    ch=chords[k%4]; s0=k*clen; idx=(t>=s0)&(t<s0+clen+0.6); tt=t[idx]-s0
    env=np.clip(tt/1.2,0,1)*np.clip((clen+0.6-tt)/0.9,0,1)
    for nn in ch:
        f=n2f(nn)
        for d in (-0.12,0.0,0.13):
            pad[idx]+=env*(2*((tt*f*2**(d/12))%1)-1)*0.05
    sub[idx]+=env*np.sin(2*np.pi*n2f(ch[0]-12)*tt)*0.18
    # arpeggio 8ths
    for i in range(int(clen/(beat/2))):
        st=s0+i*beat/2; nn=ch[[0,2,1,3,2,1,3,2][i%8]]+12; j=(t>=st)&(t<st+1.2); x=t[j]-st
        arp[j]+=np.sin(2*np.pi*n2f(nn)*x)*np.exp(-x*5)*0.11*(1+0.3*np.sin(2*np.pi*n2f(nn)*2*x))
pad=lp(pad,0.045)
# soft kick-ish pulse on beats after 2 s, fading out at the end
pulse=np.zeros_like(t)
for b in np.arange(2.0,39.4,beat):
    j=(t>=b)&(t<b+0.35); x=t[j]-b; pulse[j]+=np.sin(2*np.pi*(55+70*np.exp(-x*30))*x)*np.exp(-x*9)*0.35
# riser 1.0-2.0 s and outro bloom
rise=np.random.default_rng(3).normal(0,1,len(t)); rise=lp(rise,0.08)*np.clip((t-1.0)/1.0,0,1)*(t<2.05)*0.25
mix=pad+arp*np.clip((t-2.0)/1.5,0,1)+sub+pulse+rise
mix*=np.clip(t/0.6,0,1)*np.clip((T-t)/1.6,0,1)
# simple stereo width: delayed copy
L=mix; R=np.roll(mix,int(0.012*SR))
st=np.stack([L,R],1); st/=np.abs(st).max()*1.12
w=wave.open(sys.argv[1],'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
