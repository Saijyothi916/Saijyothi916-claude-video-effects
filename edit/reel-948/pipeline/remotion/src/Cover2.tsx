import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
const GOLD = '#FFC83D';
const FONT = "'Mont','Anek',sans-serif";
const SHADOW = '0 3px 0 rgba(0,0,0,0.35), 0 14px 34px rgba(0,0,0,0.6)';
const css = `@font-face{font-family:'Mont';src:url(${staticFile('Montserrat.ttf')});font-weight:100 900;}
@font-face{font-family:'Anek';src:url(${staticFile('AnekTelugu.ttf')});font-weight:100 900;}`;
const FADE = 'linear-gradient(90deg, transparent 0%, #000 14%, #000 86%, transparent 100%), linear-gradient(180deg, #000 72%, transparent 94%)';
const Bg: React.FC<{src: string}> = ({src}) => <>
  <Img src={staticFile(src)} style={{position: 'absolute', inset: 0, width: 1080, height: 1920, transform: 'scale(1.2)', filter: 'blur(30px) brightness(0.3) saturate(0.85)'}} />
  <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,5,8,0.85) 0%, rgba(5,5,8,0.25) 50%, rgba(5,5,8,0) 75%)'}} /></>;
const Person: React.FC<{src: string; s: number; faceY: number; dx?: number}> = ({src, s, faceY, dx = 0}) =>
  <Img src={staticFile(src)} style={{position: 'absolute', left: (1080 - 1080 * s) / 2 + dx, top: faceY - 700 * s, width: 1080 * s, height: 1920 * s,
    WebkitMaskImage: FADE, maskImage: FADE, WebkitMaskComposite: 'source-in', maskComposite: 'intersect', filter: 'drop-shadow(0 0 18px rgba(255,200,61,0.16))'}} />;

// B: "3 steps" promise — highlighter frame, numbered list
export const CoverB: React.FC = () => (
  <AbsoluteFill style={{background: '#050508', fontFamily: FONT}}>
    <style>{css}</style><Bg src="c_27.2.png" />
    <Person src="person_27.2.png" s={0.74} faceY={1190} />
    <div style={{position: 'absolute', top: 320, left: 70, width: 940, textAlign: 'center', lineHeight: 1.05}}>
      <div style={{fontSize: 70, fontWeight: 900, color: '#fff', textShadow: SHADOW}}>Meta Ads</div>
      <div style={{fontSize: 150, fontWeight: 900, color: GOLD, textShadow: SHADOW}}>₹100/day</div>
      <div style={{fontSize: 70, fontWeight: 800, color: '#fff', textShadow: SHADOW, marginTop: 8}}>తో start చేయండి</div>
      <div style={{display: 'flex', justifyContent: 'center', gap: 14, marginTop: 30}}>
        {['Best post', '5–7 days', 'Scale'].map((x, i) => <div key={i} style={{display: 'flex', alignItems: 'center', gap: 10, padding: '12px 20px', borderRadius: 18,
          background: 'rgba(18,18,22,0.8)', border: `2px solid ${i === 2 ? GOLD : 'rgba(255,255,255,0.3)'}`, color: '#fff', fontSize: 36, fontWeight: 900}}>
          <span style={{width: 44, height: 44, borderRadius: 99, background: GOLD, color: '#141414', fontSize: 28, lineHeight: '44px', textAlign: 'center'}}>{i + 1}</span>{x}</div>)}
      </div>
    </div>
  </AbsoluteFill>);

// C: myth-buster — bold question + stamp
export const CoverC: React.FC = () => (
  <AbsoluteFill style={{background: '#050508', fontFamily: FONT}}>
    <style>{css}</style><Bg src="c_6.8.png" />
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 64%, rgba(255,200,61,0.22), rgba(0,0,0,0) 40%)'}} />
    <Person src="person_6.8.png" s={0.74} faceY={1200} />
    <div style={{position: 'absolute', top: 330, left: 60, width: 960, textAlign: 'center', lineHeight: 1.08}}>
      <div style={{fontSize: 74, fontWeight: 800, color: '#fff', textShadow: SHADOW}}>Meta Ads అంటే</div>
      <div style={{fontSize: 116, fontWeight: 900, color: GOLD, textShadow: SHADOW}}>Big Brands</div>
      <div style={{fontSize: 74, fontWeight: 800, color: '#fff', textShadow: SHADOW}}>కి మాత్రమేనా?</div>
      <div style={{display: 'inline-block', marginTop: 30, padding: '14px 34px', border: `5px solid ${GOLD}`, borderRadius: 14, color: GOLD, fontSize: 58, fontWeight: 900,
        letterSpacing: '0.08em', transform: 'rotate(-5deg)', background: 'rgba(0,0,0,0.45)'}}>MYTH ✕ BUSTED</div>
    </div>
    <div style={{position: 'absolute', top: 1500, width: 1080, textAlign: 'center'}}>
      <span style={{display: 'inline-block', padding: '16px 38px', borderRadius: 999, background: GOLD, color: '#141414', fontSize: 50, fontWeight: 900}}>రోజుకి ₹100 చాలు</span></div>
  </AbsoluteFill>);
