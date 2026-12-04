import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import caps from '../captions.json';

const YEL = '#FFD21F';
// medium-shot framing: whole source frame scaled to 0.84 (no crop, no stretch), bottom-aligned on an extended background plate
const BOX = {x: 86, y: 307, w: 907, h: 1613};
const FEATHER = 'linear-gradient(90deg, transparent 0px, #000 34px, #000 calc(100% - 34px), transparent 100%), linear-gradient(180deg, transparent 0px, #000 40px, #000 100%)';
const fontCss = `
@font-face{font-family:'Mont';src:url(${staticFile('Montserrat.ttf')});font-weight:100 900;}
@font-face{font-family:'Anek';src:url(${staticFile('AnekTelugu.ttf')});font-weight:100 900;}
`;
const FONT = "'Mont','Anek',sans-serif";
const ease = Easing.bezier(0.33, 0, 0.2, 1);

// camera: [t, zStart, zEnd, cy]
const CAM: [number, number, number, number][] = [
  [0, 1.0, 1.04, 960], [39.3, 1.04, 1.04, 960], [99, 1.04, 1.04, 960],
];
const camAt = (t: number) => {
  let i = 0; while (i < CAM.length - 2 && t >= CAM[i + 1][0]) i++;
  const seg = (k: number) => { const [a, z0, z1, cy] = CAM[k]; const b = CAM[k + 1][0];
    const p = Math.min(1, Math.max(0, (t - a) / (b - a))); return {z: z0 + (z1 - z0) * p, cy}; };
  const cur = seg(i); if (i === 0) return cur;
  const prev = seg(i - 1); const dur = i === CAM.length - 2 ? 1.0 : 0.4;
  const p = ease(Math.min(1, (t - CAM[i][0]) / dur));
  return {z: prev.z + (cur.z - prev.z) * p, cy: prev.cy + (cur.cy - prev.cy) * p};
};

const Light: React.FC<{t: number}> = ({t}) => {
  const sweeps = [0.1, 5.45, 11.65, 20.62, 34.08, 39.3];
  const s = sweeps.find((a) => t >= a && t < a + 1.4);
  const p = s === undefined ? -1 : (t - s) / 1.4;
  return (<>
    <AbsoluteFill style={{background: `radial-gradient(circle at ${30 + 40 * Math.sin(t * 0.25)}% ${15 + 6 * Math.cos(t * 0.3)}%, rgba(255,220,180,0.10), rgba(0,0,0,0) 45%)`, mixBlendMode: 'screen'}} />
    {p >= 0 && <AbsoluteFill style={{background: `linear-gradient(115deg, rgba(255,255,255,0) ${p * 160 - 40}%, rgba(255,236,200,0.16) ${p * 160 - 20}%, rgba(255,255,255,0) ${p * 160}%)`, mixBlendMode: 'screen'}} />}
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 55%, rgba(0,0,0,0.42) 78%, rgba(0,0,0,0.5) 100%)'}} />
  </>);
};

const Word: React.FC<{w: any; t: number; fps: number; size: number}> = ({w, t, fps, size}) => {
  const f = Math.round((t - w.start + 0.06) * fps);
  const sp = spring({frame: f, fps, config: {damping: 15, stiffness: 160, mass: 0.7}});
  const spoken = t >= w.start - 0.03;
  const active = spoken && t < w.end + 0.05;
  const color = spoken ? (w.kw || active ? YEL : '#FFFFFF') : '#FFFFFF';
  const op = spoken ? 1 : 0.38;
  const sc = spoken ? (0.82 + 0.18 * sp) * (active ? 1.08 : 1) : 1;
  const rx = spoken ? (1 - sp) * 55 : 0;
  return (<span style={{display: 'inline-block', margin: '0 0.16em', color, opacity: op, fontWeight: w.kw ? 900 : 800,
    fontSize: w.kw ? size * 1.12 : size, transform: `perspective(700px) rotateX(${rx}deg) scale(${sc})`, transformOrigin: '50% 80%'}}>{w.text}</span>);
};

const Captions: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  const idx = caps.findIndex((c: any, i: number) => { const nx = caps[i + 1] as any; const end = nx ? Math.min(nx.start - 0.02, c.end + 0.6) : c.end + 0.4; return t >= c.start - 0.12 && t < end; });
  if (idx < 0 || t > 39.3) return null;
  const c: any = caps[idx]; const nx: any = caps[idx + 1];
  const end = nx ? Math.min(nx.start - 0.02, c.end + 0.6) : c.end + 0.4;
  const inP = interpolate(t, [c.start - 0.12, c.start + 0.1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const outP = interpolate(t, [end - 0.12, end], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const emph = idx === 3 || idx === 18;
  const size = emph ? 92 : 66;
  return (<div style={{position: 'absolute', left: 70, width: 900, top: 1290, textAlign: 'center', fontFamily: FONT, lineHeight: 1.32,
    opacity: inP * outP, transform: `perspective(900px) translateY(${(1 - inP) * 24}px) rotateX(${(1 - inP) * 18}deg)`}}>
    {c.words.map((w: any, i: number) => <Word key={i} w={w} t={t} fps={fps} size={size} />)}
  </div>);
};

const Hook: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  if (t > 2.9) return null;
  const sp = spring({frame: Math.round(t * fps) - 3, fps, config: {damping: 16, stiffness: 140}});
  const out = interpolate(t, [2.6, 2.9], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const bar = interpolate(t, [0.9, 1.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (<div style={{position: 'absolute', top: 300, left: 60, width: 900, textAlign: 'center', fontFamily: FONT, opacity: out * Math.min(1, sp * 1.4),
    transform: `perspective(900px) translateZ(${(1 - sp) * -260}px) rotateX(${(1 - sp) * 40}deg)`}}>
    <div style={{fontSize: 34, fontWeight: 800, letterSpacing: '0.22em', color: '#fff', opacity: 0.9}}>SMALL BUSINESS · META ADS</div>
    <div style={{fontSize: 92, fontWeight: 900, color: '#fff', lineHeight: 1.15, marginTop: 6}}>
      <span style={{position: 'relative', display: 'inline-block', color: '#1a1a1a', padding: '0 14px'}}>
        <span style={{position: 'absolute', left: 0, top: 6, bottom: 4, width: `${bar * 100}%`, background: YEL, borderRadius: 8, zIndex: -1}} />
        <span style={{position: 'relative', color: bar > 0.5 ? '#1a1a1a' : '#fff'}}>₹100/day</span>
      </span> తో Ads?
    </div>
  </div>);
};

const CTA: React.FC<{t: number; fps: number}> = ({t, fps}) => {
  if (t < 39.3) return null;
  const f = Math.round((t - 39.3) * fps);
  const sp = spring({frame: f, fps, config: {damping: 15, stiffness: 120}});
  const sp2 = spring({frame: f - 8, fps, config: {damping: 13, stiffness: 150}});
  return (<div style={{position: 'absolute', top: 1235, left: 90, width: 880, textAlign: 'center', fontFamily: FONT, opacity: Math.min(1, sp * 1.5),
    transform: `perspective(1000px) rotateX(${(1 - sp) * 70}deg) translateY(${(1 - sp) * 40}px)`, transformOrigin: '50% 100%'}}>
    <div style={{fontSize: 48, fontWeight: 800, color: '#fff'}}>ఇలాంటి simple tips కోసం</div>
    <div style={{display: 'inline-flex', alignItems: 'center', gap: 22, marginTop: 22, padding: '18px 38px', borderRadius: 999,
      background: YEL, color: '#151515', transform: `scale(${0.7 + 0.3 * sp2})`}}>
      <span style={{fontSize: 44, fontWeight: 900}}>FOLLOW</span>
      <span style={{fontSize: 56, fontWeight: 900}}>Jyo.analytics</span>
    </div>
  </div>);
};

export const Reel: React.FC = () => {
  const frame = useCurrentFrame(); const {fps} = useVideoConfig(); const t = frame / fps;
  return (<AbsoluteFill style={{backgroundColor: '#000'}}>
    <style>{fontCss}</style>
    <Img src={staticFile('plate.png')} style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920}} />
    <div style={{position: 'absolute', left: BOX.x, top: BOX.y, width: BOX.w, height: BOX.h,
      WebkitMaskImage: FEATHER, maskImage: FEATHER, WebkitMaskComposite: 'source-in', maskComposite: 'intersect'}}>
      <OffthreadVideo src={staticFile('base.mp4')} style={{width: BOX.w, height: BOX.h}} />
    </div>
    <Light t={t} />
    <Hook t={t} fps={fps} />
    <Captions t={t} fps={fps} />
    <CTA t={t} fps={fps} />
  </AbsoluteFill>);
};
