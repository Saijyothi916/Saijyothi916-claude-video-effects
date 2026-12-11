import React from 'react';
import {AbsoluteFill, Img, staticFile, continueRender, delayRender} from 'remotion';

const PURPLE = '#5B34A8', DEEP = '#2A1650', PEACH = '#FFB48A';
const JAK = 'Jakarta', TEL = 'NotoTelugu';
if (typeof document !== 'undefined') {
  const h = delayRender('cover-fonts', {timeoutInMilliseconds: 120000, retries: 2});
  Promise.all([new FontFace(JAK, `url(${staticFile('PlusJakartaSans.ttf')})`, {weight: '200 800'}),
               new FontFace(TEL, `url(${staticFile('NotoSansTelugu.ttf')})`, {weight: '100 900'})].map((f) => f.load()))
    .then((fs) => { fs.forEach((f) => (document as any).fonts.add(f)); continueRender(h); });
}

export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: DEEP, overflow: 'hidden'}}>
    <Img src={staticFile('wallpaper_clean.png')} style={{position: 'absolute', width: 1080, height: 1920}} />
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(42,22,80,0) 28%, rgba(42,22,80,0.72) 42%, rgba(36,18,72,0.85) 100%)'}} />
    {/* soft glow behind the person */}
    <div style={{position: 'absolute', left: 380, top: 640, width: 760, height: 760, borderRadius: '50%',
      background: 'radial-gradient(circle, rgba(255,180,138,0.35) 0%, rgba(255,180,138,0) 65%)'}} />
    {/* person cut-out, anchored to the bottom and right edges of the frame */}
    <Img src={staticFile('cover_person.png')} style={{position: 'absolute', left: 1080 - 842, top: 1920 - 1498, width: 842, height: 1498}} />
    {/* website phone, bleeding off the bottom, covering the cut-out's left edge */}
    <div style={{position: 'absolute', left: 40, top: 1010, width: 470, height: 1000, borderRadius: 56, background: '#160B2E', padding: 12,
      transform: 'rotate(-6deg)', transformOrigin: '50% 0%', boxShadow: '0 40px 90px rgba(10,0,40,0.6)'}}>
      <div style={{width: '100%', height: '100%', borderRadius: 44, overflow: 'hidden', background: '#fff'}}>
        <Img src={staticFile('cover_site.png')} style={{width: 446, height: 793}} />
      </div>
    </div>
    {/* FREE sticker */}
    <div style={{position: 'absolute', left: 360, top: 960, width: 170, height: 170, borderRadius: '50%', background: PEACH, color: DEEP,
      display: 'flex', alignItems: 'center', justifyContent: 'center', flexDirection: 'column', transform: 'rotate(10deg)',
      fontFamily: JAK, fontWeight: 800, boxShadow: '0 16px 40px rgba(10,0,40,0.45)'}}>
      <div style={{fontSize: 52, lineHeight: 1}}>FREE</div>
      <div style={{fontSize: 22, letterSpacing: '0.08em', marginTop: 6}}>PLATFORM</div>
    </div>
    {/* headline */}
    <div style={{position: 'absolute', left: 64, right: 64, top: 330, fontFamily: JAK, color: '#fff'}}>
      <div style={{fontSize: 150, fontWeight: 800, lineHeight: 1.0, letterSpacing: '-0.02em'}}>
        <span style={{color: PEACH}}>Career</span> start
      </div>
      <div style={{fontFamily: TEL, fontSize: 84, fontWeight: 800, lineHeight: 1.5, whiteSpace: 'nowrap'}}>చేయాలనుకుంటున్నారా?</div>
    </div>
    {/* bottom pill, inside the 4:5 grid crop */}
    <div style={{position: 'absolute', right: 56, top: 1500, display: 'flex', alignItems: 'center', gap: 14, background: '#fff', color: PURPLE,
      borderRadius: 44, padding: '16px 30px', fontFamily: JAK, fontWeight: 800, fontSize: 38, boxShadow: '0 16px 40px rgba(10,0,40,0.4)'}}>
      <div style={{width: 16, height: 16, borderRadius: 8, background: PEACH}} />
      Step-by-step career roadmaps
    </div>
  </AbsoluteFill>
);
