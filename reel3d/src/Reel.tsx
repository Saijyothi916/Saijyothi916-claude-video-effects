import React, {useEffect, useState} from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, interpolate, Easing, continueRender, delayRender, getInputProps} from 'remotion';
import {World, FrontFloaters} from './world';
import {Scenes} from './scenes';
import {C, FONT_TE, useT} from './ui';
import {LINES, KEYWORDS} from './data';

const fontCss = `
@font-face{font-family:'NotoTe';src:url('${staticFile('noto-sans-telugu-telugu-800-normal.woff2')}') format('woff2');font-weight:800;}
@font-face{font-family:'NotoTe';src:url('${staticFile('noto-sans-telugu-telugu-700-normal.woff2')}') format('woff2');font-weight:700;}
@font-face{font-family:'Anton';src:url('${staticFile('Anton-Regular.ttf')}');}
@font-face{font-family:'Montserrat';src:url('${staticFile('Montserrat.ttf')}');font-weight:100 900;}
@font-face{font-family:'Inter';src:url('${staticFile('Inter.ttf')}');font-weight:100 900;}
@font-face{font-family:'SpaceMono';src:url('${staticFile('SpaceMono-Bold.ttf')}');}
`;

const useFonts = () => {
  const [h] = useState(() => delayRender('fonts'));
  useEffect(() => {
    Promise.all(
      ['800 40px NotoTe', '700 40px NotoTe', '40px Anton', '900 40px Montserrat', '700 40px Montserrat', '40px SpaceMono', '40px Inter'].map((f) =>
        (document as any).fonts.load(f, 'అక్కా Aa')
      )
    ).then(() => continueRender(h));
  }, [h]);
};

// Virtual camera on the subject: shot changes land on pauses, slow push-ins in between.
// [start, scale, translateY]; the face stays below the stage and above the subtitle band.
const SHOTS: [number, number, number][] = [
  [0, 1.06, 300],
  [4.1, 1.0, 330],
  [5.0, 1.0, 370],
  [10.85, 1.04, 330],
  [12.8, 1.0, 340],
  [16.2, 1.07, 320],
  [18.45, 1.0, 340],
  [24.0, 1.06, 320],
  [25.9, 1.0, 340],
  [34.2, 1.03, 335],
  [40.9, 1.07, 320],
  [44.5, 1.0, 340],
  [48.6, 1.04, 330],
  [53.0, 1.0, 360],
  [56.9, 1.05, 330],
];

const shotAt = (t: number) => {
  let i = 0;
  for (let k = 0; k < SHOTS.length; k++) if (t >= SHOTS[k][0]) i = k;
  const [st, sc, ty] = SHOTS[i];
  const next = i + 1 < SHOTS.length ? SHOTS[i + 1][0] : 60;
  const p = Math.min(1, (t - st) / Math.max(0.5, next - st));
  // the reveal crane is a smooth move, other changes are hard cuts on pauses
  if (i === 2) {
    const c = interpolate(t, [4.95, 6.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
    return {scale: 1.0 + 0.012 * p, ty: 330 + 40 * c};
  }
  if (i === 3) {
    const c = interpolate(t, [10.85, 11.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
    return {scale: 1.0 + 0.04 * c, ty: 370 - 40 * c};
  }
  return {scale: sc * (1 + 0.02 * p), ty};
};

const Person: React.FC = () => {
  const {t} = useT();
  const {scale, ty} = shotAt(t);
  // scale anchored at the face centre (x 500, y 720 in the source)
  return (
    <AbsoluteFill style={{transform: `translateY(${ty}px) scale(${scale})`, transformOrigin: '500px 720px'}}>
      <OffthreadVideo
        src={staticFile('person.webm')}
        transparent
        muted
        style={{position: 'absolute', width: 1080, height: 1920, filter: 'drop-shadow(0 0 18px rgba(120,170,255,0.55)) drop-shadow(0 30px 40px rgba(0,0,0,0.6))'}}
      />
      {/* lower body touches the source frame edges: keep it fully opaque so arms never thin out */}
      <OffthreadVideo
        src={staticFile('source.mp4')}
        muted
        style={{position: 'absolute', width: 1080, height: 1920, WebkitMaskImage: 'linear-gradient(to bottom, transparent 1120px, black 1260px)', maskImage: 'linear-gradient(to bottom, transparent 1120px, black 1260px)', filter: 'contrast(1.06) saturate(1.06) brightness(1.02)'}}
      />
    </AbsoluteFill>
  );
};

// Subtitles: Telugu as spoken, words revealed as they are said, English keywords in cyan.
const Subs: React.FC = () => {
  const {t} = useT();
  const line = LINES.find((l) => t >= l.s - 0.05 && t < l.e + 0.25);
  if (!line) return null;
  const words = line.t.split(' ');
  const total = words.reduce((a, w) => a + w.length, 0);
  let acc = 0;
  const dur = line.e - line.s;
  const inP = interpolate(t, [line.s - 0.05, line.s + 0.15], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const long = line.t.length > 34;
  return (
    <div style={{position: 'absolute', left: 50, right: 130, top: 1370, display: 'flex', justifyContent: 'center', opacity: inP, transform: `translateY(${(1 - inP) * 14}px)`}}>
      <div
        style={{
          padding: '14px 26px',
          borderRadius: 22,
          background: 'linear-gradient(180deg, rgba(8,12,40,0.78), rgba(8,12,40,0.62))',
          border: '1.5px solid rgba(160,190,255,0.35)',
          boxShadow: '0 16px 30px rgba(0,0,0,0.45)',
          textAlign: 'center',
          fontFamily: FONT_TE,
          fontWeight: 800,
          fontSize: long ? 42 : 52,
          lineHeight: 1.45,
          color: C.white,
          maxWidth: 900,
        }}
      >
        {words.map((w, i) => {
          const ws = line.s + (acc / total) * dur;
          acc += w.length;
          const on = t >= ws - 0.04;
          const kw = KEYWORDS.includes(w);
          return (
            <span key={i} style={{opacity: on ? 1 : 0.28, color: kw ? C.cyan : C.white}}>
              {w}
              {i < words.length - 1 ? ' ' : ''}
            </span>
          );
        })}
      </div>
    </div>
  );
};

// cinematic grade: vignette + gentle top/bottom fades
const Grade: React.FC = () => (
  <AbsoluteFill style={{pointerEvents: 'none', background: 'radial-gradient(120% 80% at 50% 45%, transparent 55%, rgba(0,0,10,0.55) 100%)'}} />
);

export const Reel: React.FC = () => {
  useFonts();
  const {debug} = getInputProps() as any;
  return (
    <AbsoluteFill style={{background: C.bg0}}>
      <style>{fontCss}</style>
      <World />
      <Person />
      <FrontFloaters />
      <Scenes />
      <Grade />
      <Subs />
      {debug ? <div style={{position: 'absolute', left: 0, top: 0, right: 0, bottom: 0, border: '0 solid red'}} /> : null}
    </AbsoluteFill>
  );
};
