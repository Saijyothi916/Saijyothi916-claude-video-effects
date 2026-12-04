import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
const GOLD = '#FFC83D';
const FONT = "'Mont','Anek',sans-serif";
const SHADOW = '0 3px 0 rgba(0,0,0,0.35), 0 14px 34px rgba(0,0,0,0.6)';
const css = `@font-face{font-family:'Mont';src:url(${staticFile('Montserrat.ttf')});font-weight:100 900;}
@font-face{font-family:'Anek';src:url(${staticFile('AnekTelugu.ttf')});font-weight:100 900;}`;
// person scaled 0.9, face centre (~x540,y700 in source) placed at y≈1160 — inside the 4:5 grid crop (y 285–1635)
const FADE = 'linear-gradient(90deg, transparent 0%, #000 16%, #000 84%, transparent 100%), linear-gradient(180deg, #000 70%, transparent 92%)';
const S = 0.72, TOP = 1185 - 700 * S, LEFT = (1080 - 1080 * S) / 2;
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: '#050508', fontFamily: FONT}}>
    <style>{css}</style>
    <Img src={staticFile('c_8.5.png')} style={{position: 'absolute', inset: 0, width: 1080, height: 1920, transform: 'scale(1.2)', filter: 'blur(30px) brightness(0.33) saturate(0.85)'}} />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 60%, rgba(255,200,61,0.28), rgba(0,0,0,0) 42%), linear-gradient(180deg, rgba(5,5,8,0.8) 0%, rgba(5,5,8,0.2) 45%, rgba(5,5,8,0) 70%)'}} />
    <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
      <ellipse cx={540} cy={1040} rx={400} ry={125} fill="none" stroke={GOLD} strokeWidth={2} strokeDasharray="6 14" opacity={0.55} transform="rotate(-8 540 1040)" />
      <ellipse cx={540} cy={1045} rx={310} ry={92} fill="none" stroke="rgba(255,255,255,0.45)" strokeWidth={1.4} transform="rotate(6 540 1045)" />
    </svg>
    <Img src={staticFile('cover_person.png')} style={{position: 'absolute', left: LEFT, top: TOP, width: 1080 * S, height: 1920 * S, filter: 'drop-shadow(0 0 18px rgba(255,200,61,0.18))', WebkitMaskImage: FADE, maskImage: FADE, WebkitMaskComposite: 'source-in', maskComposite: 'intersect'}} />
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 72%, rgba(0,0,0,0.55) 100%)'}} />
    {/* corner frame */}
    {[[60, 300, '4px 0 0 4px'], [940, 300, '4px 4px 0 0'], [60, 820, '0 0 4px 4px'], [940, 820, '0 4px 4px 0']].map(([l, t, b], i) =>
      <div key={i} style={{position: 'absolute', left: l as number, top: t as number, width: 80, height: 80, borderStyle: 'solid', borderColor: GOLD, borderWidth: b as string}} />)}
    <div style={{position: 'absolute', top: 330, left: 70, width: 940, textAlign: 'center', lineHeight: 1.05}}>
      <div style={{display: 'inline-block', padding: '10px 26px', borderRadius: 999, border: `2.5px solid ${GOLD}`, color: GOLD, fontSize: 34, fontWeight: 900, letterSpacing: '0.2em', background: 'rgba(0,0,0,0.35)'}}>SMALL BUSINESS</div>
      <div style={{fontSize: 92, fontWeight: 900, color: '#fff', textShadow: SHADOW, marginTop: 26}}>రోజుకి</div>
      <div style={{fontSize: 196, fontWeight: 900, color: GOLD, textShadow: SHADOW, letterSpacing: '-0.02em'}}>₹100</div>
      <div style={{fontSize: 92, fontWeight: 900, color: '#fff', textShadow: SHADOW, marginTop: 4}}>తో <span style={{color: GOLD}}>Meta Ads</span>?</div>
    </div>
    <div style={{position: 'absolute', top: 1500, left: 0, width: 1080, textAlign: 'center'}}>
      <span style={{display: 'inline-block', padding: '16px 38px', borderRadius: 999, background: GOLD, color: '#141414', fontSize: 50, fontWeight: 900, boxShadow: '0 16px 36px rgba(0,0,0,0.5)'}}>3 SIMPLE STEPS ✓</span>
    </div>
  </AbsoluteFill>
);
