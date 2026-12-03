import React, {useEffect, useState} from 'react';
import {AbsoluteFill, Freeze, OffthreadVideo, staticFile, interpolate, Easing, continueRender, delayRender, getInputProps} from 'remotion';
import {World, FrontFloaters} from './world';
import {Scenes, HookFlash} from './scenes';
import {C, FONT_TE, useT} from './ui';
import {LINES, KEYWORDS, B, DURATION} from './data';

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
// Virtual camera on the subject. Scale never exceeds 1.04 and the subject is only moved DOWN in the frame,
// so the whole head and hair always stay inside the frame (checked by the hair-top audit).
// [start, scale, translateY]; changes land on pauses.
const SHOTS: [number, number, number][] = [
  [0, 1.0, 330],
  [5.0, 1.0, 340],
  [B.everyone[0], 1.02, 330],
  [B.right[0], 1.0, 340],
  [B.target[0], 1.03, 330],
  [B.city[0], 1.0, 340],
  [B.who[0], 1.03, 330],
  [B.traits[0], 1.0, 340],
  [B.panel[0], 1.02, 335],
  [B.filters[0], 1.03, 330],
  [B.actual[0], 1.0, 340],
  [B.equation[0], 1.02, 335],
  [B.how[0], 1.0, 345],
  [B.cta[0], 1.03, 335],
];
export const MAX_SCALE = 1.04;

const shotAt = (t: number) => {
  // opening: subtle push-in 1.00 -> 1.04 over the hook (0-3 s), eases back before the reveal
  if (t < 5.0) {
    const push = interpolate(t, [0, 3.0, 4.2, 5.0], [1.0, 1.04, 1.04, 1.0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
    return {scale: push, ty: 330};
  }
  let i = 0;
  for (let k = 0; k < SHOTS.length; k++) if (t >= SHOTS[k][0]) i = k;
  const [st, sc, ty] = SHOTS[i];
  const next = i + 1 < SHOTS.length ? SHOTS[i + 1][0] : DURATION;
  const p = Math.min(1, (t - st) / Math.max(0.5, next - st));
  if (i === 1) {
    // the reveal crane (5.0-6.2 s) moves the subject a little lower as the wall comes down
    const c = interpolate(t, [4.95, 6.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
    return {scale: 1.0, ty: 330 + 10 * c};
  }
  return {scale: Math.min(MAX_SCALE, sc * (1 + 0.01 * p)), ty};
};

const Person: React.FC = () => {
  const {t, f} = useT();
  const last = Math.floor(DURATION * 30) - 2;
  const {scale, ty} = shotAt(t);
  // scale anchored at the face centre (x 500, y 720 in the source)
  return (
    <Freeze frame={last} active={f > last}>
    <AbsoluteFill style={{transform: `translateY(${ty}px) scale(${scale})`, transformOrigin: '500px 720px'}}>
      <OffthreadVideo
        src={staticFile('person_cut.webm')}
        transparent
        muted
        style={{position: 'absolute', width: 1080, height: 1920, filter: 'drop-shadow(0 0 16px rgba(120,170,255,0.55))'}}
      />
      {/* lower body touches the source frame edges: keep it fully opaque so arms never thin out */}
      <OffthreadVideo
        src={staticFile('person_cut.webm')}
        muted
        style={{position: 'absolute', width: 1080, height: 1920, WebkitMaskImage: 'linear-gradient(to bottom, transparent 1120px, black 1260px)', maskImage: 'linear-gradient(to bottom, transparent 1120px, black 1260px)'}}
      />
    </AbsoluteFill>
    </Freeze>
  );
};

// Subtitles: exact word times from forced alignment; a word appears only when it is spoken.
// The line stays up until the next line starts (max +0.9 s) so it can be read comfortably.
const Subs: React.FC = () => {
  const {t} = useT();
  let idx = -1;
  for (let k = 0; k < LINES.length; k++) {
    const next = k + 1 < LINES.length ? LINES[k + 1].s : 1e9;
    if (t >= LINES[k].w[0][1] && t < Math.min(next, LINES[k].e + 0.9)) idx = k;
  }
  if (idx < 0) return null;
  const line = LINES[idx];
  const shown = line.w.filter(([, ws]) => t >= ws);
  if (!shown.length) return null;
  const inP = interpolate(t, [line.w[0][1], line.w[0][1] + 0.12], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const long = line.w.map((x) => x[0]).join(' ').length > 34;
  return (
    <div style={{position: 'absolute', left: 50, right: 130, top: 1370, display: 'flex', justifyContent: 'center', opacity: inP}}>
      <div
        style={{
          padding: '14px 26px',
          borderRadius: 22,
          background: 'linear-gradient(180deg, rgba(8,12,40,0.80), rgba(8,12,40,0.66))',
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
        {shown.map(([w, ws], i) => {
          const p = interpolate(t, [ws, ws + 0.1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          const kw = KEYWORDS.includes(w);
          return (
            <span key={i} style={{display: 'inline-block', opacity: p, transform: `translateY(${(1 - p) * 8}px)`, color: kw ? C.cyan : C.white, marginRight: 12}}>
              {w}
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
      <HookFlash />
      <Person />
      <FrontFloaters />
      <Scenes />
      <Grade />
      <Subs />
      {debug ? <div style={{position: 'absolute', left: 0, top: 0, right: 0, bottom: 0, border: '0 solid red'}} /> : null}
    </AbsoluteFill>
  );
};
