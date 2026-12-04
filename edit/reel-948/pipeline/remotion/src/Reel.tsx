import React from 'react';
import {AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame, useVideoConfig, interpolate, spring, Easing} from 'remotion';
import caps from '../captions.json';

/* ---------- design system ---------- */
const GOLD = '#FFC83D';
const WHITE = '#FFFFFF';
const FONT = "'Mont','Anek',sans-serif";
const fontCss = `
@font-face{font-family:'Mont';src:url(${staticFile('Montserrat.ttf')});font-weight:100 900;}
@font-face{font-family:'Anek';src:url(${staticFile('AnekTelugu.ttf')});font-weight:100 900;}`;
const SHADOW = '0 2px 0 rgba(0,0,0,0.35), 0 10px 26px rgba(0,0,0,0.55)';
const inOut = Easing.bezier(0.65, 0, 0.35, 1);
const out = Easing.bezier(0.16, 1, 0.3, 1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/* ---------- layout: face-first -> face-drop -> back up for CTA ---------- */
const DROP_A = 2.0, DROP_B = 2.75, RISE_A = 39.2, RISE_B = 39.95;
const S1 = {s: 0.86, top: 632};          // dropped: face centre ~y1270, head top ~y950
const layout = (t: number) => {
  const d = interpolate(t, [DROP_A, DROP_B], [0, 1], {...clamp, easing: inOut}) *
            interpolate(t, [RISE_A, RISE_B], [1, 0], {...clamp, easing: inOut});
  const push = 1 + 0.035 * interpolate(t, [0, DROP_A], [0, 1], {...clamp, easing: Easing.out(Easing.quad)}) * (1 - d);
  const s = push + (S1.s - push) * d;
  const w = 1080 * s, h = 1920 * s;
  // full frame (with push-in around the face, y≈742) -> dropped panel
  const fullTop = 742 - 742 * s, top = fullTop + (S1.top - fullTop) * d;
  return {d, s, w, h, left: (1080 - w) / 2, top};
};
const feather = (d: number) => {
  const tp = Math.round(280 * d), sd = Math.round(90 * d);
  return `linear-gradient(180deg, transparent 0px, #000 ${tp}px, #000 100%), linear-gradient(90deg, transparent 0px, #000 ${sd}px, #000 calc(100% - ${sd}px), transparent 100%)`;
};

/* ---------- primitives ---------- */
const useT = () => { const f = useCurrentFrame(); const {fps} = useVideoConfig(); return {t: f / fps, fps}; };
const sp = (t: number, at: number, fps: number, damping = 14, stiffness = 170) =>
  spring({frame: Math.round((t - at) * fps), fps, config: {damping, stiffness, mass: 0.8}});

type Kind = 'pop' | 'up' | 'left' | 'zoom';
const W: React.FC<{at: number; kind?: Kind; size: number; color?: string; weight?: number; children: React.ReactNode; style?: React.CSSProperties}> =
({at, kind = 'pop', size, color = WHITE, weight = 900, children, style}) => {
  const {t, fps} = useT();
  if (t < at - 0.05) return <span style={{display: 'inline-block', opacity: 0, fontSize: size, ...style}}>{children}</span>;
  const p = sp(t, at, fps);
  const tr = kind === 'pop' ? `scale(${0.4 + 0.6 * p}) rotateX(${(1 - p) * 70}deg)` :
             kind === 'up' ? `translateY(${(1 - p) * 70}px) rotateX(${(1 - p) * 45}deg)` :
             kind === 'left' ? `translateX(${(1 - p) * -90}px)` :
             `scale(${1.8 - 0.8 * p}) translateZ(${(1 - p) * 200}px)`;
  return <span style={{display: 'inline-block', fontSize: size, color, fontWeight: weight, textShadow: SHADOW,
    opacity: Math.min(1, p * 1.6), filter: `blur(${(1 - Math.min(1, p * 1.3)) * 8}px)`, transform: tr, transformOrigin: '50% 75%', ...style}}>{children}</span>;
};

// a beat = one idea on screen; depth transition in (blur, forward) and out (blur, backward)
const Beat: React.FC<{from: number; to: number; top?: number; children: React.ReactNode}> = ({from, to, top = 250, children}) => {
  const {t} = useT();
  if (t < from - 0.05 || t > to + 0.35) return null;
  const o = interpolate(t, [to, to + 0.3], [1, 0], {...clamp, easing: Easing.in(Easing.quad)});
  return <div style={{position: 'absolute', left: 70, width: 890, top, textAlign: 'center', fontFamily: FONT, lineHeight: 1.12, fontSize: 56, color: WHITE,
    perspective: 900, opacity: o, filter: `blur(${(1 - o) * 14}px)`, transform: `translateZ(${(1 - o) * -220}px) scale(${1 - (1 - o) * 0.08})`}}>{children}</div>;
};

const Chip: React.FC<{at: number; children: React.ReactNode; solid?: boolean}> = ({at, children, solid}) => {
  const {t, fps} = useT(); const p = sp(t, at, fps, 18, 200);
  if (t < at - 0.05) return <div style={{height: 64}} />;
  return <div style={{display: 'inline-block', marginBottom: 18, padding: '8px 22px', borderRadius: 999, fontSize: 30, fontWeight: 900,
    letterSpacing: '0.22em', color: solid ? '#141414' : GOLD, background: solid ? GOLD : 'rgba(0,0,0,0.35)', border: `2px solid ${GOLD}`,
    transform: `scale(${0.6 + 0.4 * p})`, opacity: Math.min(1, p * 1.5)}}>{children}</div>;
};

const Line: React.FC<{at: number; width?: number}> = ({at, width = 260}) => {
  const {t} = useT(); const p = interpolate(t, [at, at + 0.45], [0, 1], {...clamp, easing: out});
  return <div style={{height: 6, width: width * p, background: `linear-gradient(90deg, ${GOLD}, rgba(255,200,61,0.2))`, borderRadius: 3, margin: '16px auto 0'}} />;
};

/* ---------- background: blurred live plate + floating depth elements ---------- */
const Background: React.FC<{d: number}> = ({d}) => {
  const {t} = useT();
  const dots = Array.from({length: 22}, (_, i) => {
    const r = (k: number) => (Math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1;
    const x = Math.abs(r(1)) * 1080, y0 = Math.abs(r(2)) * 1100 + 80, z = 0.4 + Math.abs(r(3)) * 0.9;
    const y = y0 - ((t * 14 * z) % 1200);
    return <div key={i} style={{position: 'absolute', left: x + Math.sin(t * 0.6 + i) * 14, top: ((y % 1200) + 1200) % 1200 + 60,
      width: 6 * z, height: 6 * z, borderRadius: 99, background: GOLD, opacity: (0.12 + 0.22 * z) * d, filter: `blur(${(1.3 - z) * 2}px)`}} />;
  });
  return (<AbsoluteFill style={{opacity: d}}>
    <AbsoluteFill style={{transform: 'scale(1.18)', filter: 'blur(34px) brightness(0.36) saturate(0.85)'}}>
      <OffthreadVideo src={staticFile('base.mp4')} muted />
    </AbsoluteFill>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 32%, rgba(255,200,61,0.10), rgba(0,0,0,0) 55%), linear-gradient(180deg, rgba(5,5,8,0.75) 0%, rgba(5,5,8,0.35) 45%, rgba(5,5,8,0.0) 70%)'}} />
    {/* floating 3D ring */}
    <svg width={1080} height={900} style={{position: 'absolute', top: 120, left: 0, opacity: 0.35}}>
      <ellipse cx={540 + Math.sin(t * 0.4) * 30} cy={420} rx={420} ry={120} fill="none" stroke={GOLD} strokeWidth={1.5}
        transform={`rotate(${-8 + Math.sin(t * 0.3) * 4} 540 420)`} strokeDasharray="6 14" strokeDashoffset={-t * 30} />
      <ellipse cx={540} cy={430} rx={330} ry={90} fill="none" stroke="rgba(255,255,255,0.5)" strokeWidth={1}
        transform={`rotate(${6 + Math.cos(t * 0.35) * 3} 540 430)`} />
    </svg>
    {dots}
  </AbsoluteFill>);
};

// gold viewfinder corners around the text zone
const Frame: React.FC<{d: number}> = ({d}) => {
  const {t} = useT(); const p = interpolate(t, [DROP_B - 0.1, DROP_B + 0.5], [0, 1], {...clamp, easing: out}) * d;
  const L = 70 * p, c = {position: 'absolute' as const, width: L, height: L, borderColor: GOLD, borderStyle: 'solid', opacity: 0.85 * p};
  return (<>
    <div style={{...c, left: 50, top: 220, borderWidth: '4px 0 0 4px'}} />
    <div style={{...c, right: 130, top: 220, borderWidth: '4px 4px 0 0'}} />
    <div style={{...c, left: 50, top: 800 - L, borderWidth: '0 0 4px 4px'}} />
    <div style={{...c, right: 130, top: 800 - L, borderWidth: '0 4px 4px 0'}} />
  </>);
};

/* ---------- synced subtitles (word by word, above the head) ---------- */
const Subtitles: React.FC = () => {
  const {t, fps} = useT();
  if (t < 2.75 || t > 39.15) return null;
  if ((t > 5.4 && t < 6.65) || (t > 37.75)) return null;      // giant headline carries the words there
  const idx = caps.findIndex((c: any, i: number) => { const nx: any = caps[i + 1]; return t >= c.start - 0.1 && (!nx || t < nx.start - 0.1); });
  if (idx < 2) return null;
  const c: any = caps[idx];
  const o = interpolate(t, [c.start - 0.1, c.start + 0.08], [0, 1], clamp);
  return (<div style={{position: 'absolute', left: 80, width: 870, top: 836, textAlign: 'center', fontFamily: FONT, lineHeight: 1.25, opacity: o}}>
    {c.words.map((w: any, i: number) => {
      const on = t >= w.start - 0.04; const active = on && t < w.end + 0.04; const p = sp(t, w.start, fps, 16, 220);
      return <span key={i} style={{display: 'inline-block', margin: '0 0.14em', fontSize: 46, fontWeight: 800, textShadow: SHADOW,
        color: w.kw ? GOLD : WHITE, opacity: on ? 1 : 0, transform: on ? `translateY(${(1 - p) * 18}px) scale(${active ? 1.08 : 1})` : 'none',
        borderBottom: active ? `4px solid ${GOLD}` : '4px solid transparent'}}>{w.text}</span>;
    })}
  </div>);
};

/* ---------- icons ---------- */
const Heart = ({s = 56}) => <svg width={s} height={s} viewBox="0 0 24 24"><path fill={GOLD} d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 3 4.5 6.8 4.5c2.1 0 3.6 1.2 5.2 3 1.6-1.8 3.1-3 5.2-3 3.8 0 5.9 3.9 4.4 7.3C19.5 16.4 12 21 12 21z"/></svg>;
const Bubble = ({s = 56}) => <svg width={s} height={s} viewBox="0 0 24 24"><path fill="#fff" d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/></svg>;
const Float: React.FC<{at: number; x: number; y: number; children: React.ReactNode}> = ({at, x, y, children}) => {
  const {t, fps} = useT(); if (t < at - 0.05) return null; const p = sp(t, at, fps, 12, 150);
  return <div style={{position: 'absolute', left: x, top: y + Math.sin(t * 2.2 + x) * 8, transform: `perspective(600px) rotateY(${Math.sin(t * 1.5 + x) * 18}deg) scale(${p})`,
    display: 'flex', alignItems: 'center', gap: 12, padding: '14px 24px', borderRadius: 22, background: 'rgba(20,20,24,0.72)', border: '1.5px solid rgba(255,200,61,0.5)',
    boxShadow: '0 18px 40px rgba(0,0,0,0.5)', fontFamily: FONT, fontSize: 40, fontWeight: 900, color: WHITE}}>{children}</div>;
};
const Card: React.FC<{at: number; big: string; small: string; gold?: boolean}> = ({at, big, small, gold}) => {
  const {t, fps} = useT(); const p = t < at - 0.05 ? 0 : sp(t, at, fps, 13, 160);
  return <div style={{width: 250, padding: '26px 0 22px', borderRadius: 26, background: gold ? GOLD : 'rgba(20,20,24,0.75)', border: `2px solid ${gold ? GOLD : 'rgba(255,255,255,0.25)'}`,
    boxShadow: '0 20px 44px rgba(0,0,0,0.5)', transform: `perspective(800px) rotateY(${(1 - p) * -70}deg) translateY(${(1 - p) * 40}px)`, opacity: p, textAlign: 'center'}}>
    <div style={{fontSize: 62, fontWeight: 900, color: gold ? '#141414' : WHITE}}>{big}</div>
    <div style={{fontSize: 32, fontWeight: 800, color: gold ? '#141414' : GOLD, marginTop: 4}}>{small}</div></div>;
};
const Op: React.FC<{at: number; c: string}> = ({at, c}) => { const {t} = useT(); return <div style={{fontSize: 60, fontWeight: 900, color: GOLD, opacity: t > at ? 1 : 0, alignSelf: 'center'}}>{c}</div>; };

/* ---------- story ---------- */
const Story: React.FC = () => {
  const {t, fps} = useT();
  const count = (a: number, b: number, from: number, to: number) => Math.round(interpolate(t, [a, b], [from, to], {...clamp, easing: out}));
  const dots = Array.from({length: 7}, (_, i) => { const on = t > 18.3 + i * 0.12;
    return <div key={i} style={{width: 46, height: 46, borderRadius: 12, margin: '0 7px', background: on ? GOLD : 'rgba(255,255,255,0.15)',
      transform: `scale(${on ? 1 : 0.7})`, transition: 'none', display: 'inline-block', boxShadow: on ? '0 6px 16px rgba(255,200,61,0.35)' : 'none'}} />; });
  const bars = [0.25, 0.4, 0.62, 1].map((h, i) => { const p = interpolate(t, [35.6 + i * 0.25, 36.1 + i * 0.25], [0, 1], {...clamp, easing: out}) * (t > 37.6 ? 1 + 0.35 * i * interpolate(t, [37.8, 38.4], [0, 1], clamp) : 1);
    return <div key={i} style={{width: 46, height: 150 * h * p, background: i === 3 ? GOLD : 'rgba(255,255,255,0.7)', borderRadius: 8, margin: '0 8px', alignSelf: 'flex-end'}} />; });
  return (<>
    {/* 1 myth */}
    <Beat from={2.7} to={5.35}>
      <Chip at={2.75}>MYTH?</Chip><br />
      <W at={2.75} kind="up" size={100}>Meta Ads</W><br />
      <W at={3.1} kind="zoom" size={128} color={GOLD}>Big Brands</W><br />
      <W at={3.9} kind="up" size={76} weight={800}>కి మాత్రమేనా?</W>
    </Beat>
    {/* 2 busted (behind the head) */}
    <Beat from={5.45} to={6.55} top={690}>
      <Chip at={5.5} solid>MYTH BUSTED</Chip><br />
      <span style={{whiteSpace: 'nowrap'}}><W at={5.55} kind="zoom" size={150} weight={800}>నిజం</W>{' '}<W at={5.85} kind="zoom" size={150} color={GOLD} weight={800}>కాదు!</W></span>
    </Beat>
    {/* 3 budget */}
    <Beat from={6.65} to={10.3}>
      <W at={6.67} kind="up" size={64} weight={800}>రోజుకి</W><br />
      <span style={{whiteSpace: 'nowrap'}}><span style={{fontSize: 118, fontWeight: 900, color: GOLD, textShadow: SHADOW, opacity: t > 7.0 ? 1 : 0}}>₹{count(7.0, 7.7, 0, 100)}</span>
      <W at={7.97} kind="left" size={118} color={GOLD}>&nbsp;– ₹{count(7.97, 8.6, 100, 200)}</W></span><br />
      <W at={8.6} kind="up" size={68} weight={800}>తో కూడా Meta Ads</W><br />
      <div style={{marginTop: 14}}><Chip at={9.6} solid>START చేయొచ్చు ✓</Chip></div>
    </Beat>
    {/* 4 how */}
    <Beat from={10.45} to={11.6} top={380}>
      <W at={10.52} kind="pop" size={96} weight={800}>ఎలాగో చెప్తాను</W><br />
      <W at={10.9} kind="up" size={44} color={GOLD}>3 SIMPLE STEPS ●●●</W>
    </Beat>
    {/* 5 step 1 */}
    <Beat from={11.68} to={17.25}>
      <Chip at={11.73}>STEP 01</Chip><br />
      <W at={12.2} kind="up" size={84}>Best</W>{' '}<W at={12.55} kind="up" size={84} color={GOLD}>Performing</W><br />
      <W at={13.1} kind="zoom" size={124} color={GOLD}>POST</W><br />
      <W at={13.9} kind="up" size={58} weight={800}>choose చేయండి</W><Line at={13.95} />
    </Beat>
    {t > 15.1 && t < 17.3 && <><Float at={15.26} x={110} y={665}><Heart />Likes</Float><Float at={15.7} x={560} y={700}><Bubble />Comments</Float></>}
    {/* 6 step 2 */}
    <Beat from={17.32} to={20.6}>
      <Chip at={17.38}>STEP 02</Chip><br />
      <W at={17.9} kind="zoom" size={150} color={GOLD}>5–7 DAYS</W><br />
      <div style={{margin: '14px 0 20px'}}>{dots}</div>
      <W at={19.0} kind="up" size={74} color={GOLD}>Small budget</W>{' '}<W at={19.6} kind="up" size={66} weight={800}>తో run</W>
    </Beat>
    {/* 7 example: split cards */}
    <Beat from={20.65} to={26.2}>
      <Chip at={20.7}>EXAMPLE</Chip><br />
      <W at={21.2} kind="up" size={92}>Saree Shop</W>
      <div style={{display: 'flex', justifyContent: 'center', gap: 16, marginTop: 34}}>
        <Card at={22.9} big="₹150" small="రోజుకి" /><Op at={24.3} c="×" /><Card at={24.4} big="7" small="days" /><Op at={24.9} c="=" /><Card at={24.98} big="₹1,050" small="week కి" gold />
      </div>
    </Beat>
    <Beat from={26.22} to={28.95} top={300}>
      <W at={26.27} kind="up" size={70} weight={800}>ఆ week లో ఎన్ని</W><br />
      <W at={27.2} kind="zoom" size={136} color={GOLD}>Enquiries?</W><br />
      <W at={28.1} kind="up" size={58} weight={800}>చూడండి 👀</W><Line at={28.15} width={300} />
    </Beat>
    {/* 8 step 3: split decision */}
    <Beat from={29.0} to={34.05}>
      <Chip at={29.07}>STEP 03</Chip>
      <div style={{display: 'flex', gap: 26, justifyContent: 'center', marginTop: 10}}>
        {[{at: 29.07, at2: 30.2, ico: '✓', h: 'Results బాగుంటే', b: 'Budget ↑', g: true}, {at: 31.3, at2: 32.4, ico: '✕', h: 'లేకపోతే', b: 'Post / Audience మార్చండి', g: false}].map((c, i) => {
          const p = t < c.at - 0.05 ? 0 : sp(t, c.at, fps, 14, 150); const p2 = t < c.at2 ? 0 : sp(t, c.at2, fps, 14, 180);
          return <div key={i} style={{width: 420, minHeight: 370, borderRadius: 30, padding: '30px 22px', background: 'rgba(18,18,22,0.78)', border: `2px solid ${c.g ? GOLD : 'rgba(255,255,255,0.3)'}`,
            boxShadow: '0 24px 50px rgba(0,0,0,0.55)', opacity: p, transform: `perspective(900px) rotateY(${(1 - p) * (i ? 60 : -60)}deg) translateY(${(1 - p) * 40}px)`}}>
            <div style={{width: 84, height: 84, margin: '0 auto', borderRadius: 99, background: c.g ? GOLD : 'rgba(255,255,255,0.15)', color: c.g ? '#141414' : WHITE, fontSize: 52, fontWeight: 900, lineHeight: '84px'}}>{c.ico}</div>
            <div style={{fontSize: 46, fontWeight: 800, color: WHITE, marginTop: 20}}>{c.h}</div>
            <div style={{fontSize: c.g ? 76 : 50, fontWeight: 900, color: GOLD, marginTop: 14, opacity: p2, transform: `scale(${0.6 + 0.4 * p2})`, lineHeight: 1.15}}>{c.b}</div>
          </div>; })}
      </div>
    </Beat>
    {/* 9 remember */}
    <Beat from={34.1} to={37.7}>
      <div style={{fontSize: 40, fontWeight: 900, letterSpacing: '0.35em', color: GOLD, opacity: t > 34.15 ? 1 : 0}}>REMEMBER</div><Line at={34.2} width={360} />
      <div style={{marginTop: 26}}><W at={35.5} kind="up" size={120}>TEST</W>{' '}<W at={35.9} kind="zoom" size={120} color={GOLD}>SMALL</W></div>
      <div style={{display: 'flex', justifyContent: 'center', height: 170, marginTop: 26}}>{bars}</div>
    </Beat>
    <Beat from={37.75} to={39.1} top={700}>
      <W at={37.81} kind="up" size={64} weight={800}>తర్వాత</W><br />
      <W at={38.3} kind="zoom" size={215} color={GOLD}>SCALE</W>
    </Beat>
  </>);
};

/* ---------- hook (face-first) and CTA (back to face) ---------- */
const Hook: React.FC = () => {
  const {t} = useT(); if (t > 2.4) return null;
  const o = interpolate(t, [1.95, 2.35], [1, 0], clamp);
  return (<div style={{position: 'absolute', left: 60, width: 900, top: 1150, textAlign: 'center', fontFamily: FONT, lineHeight: 1.08, perspective: 900,
    opacity: o, filter: `blur(${(1 - o) * 12}px)`, transform: `translateY(${(1 - o) * -120}px)`}}>
    <W at={0.09} kind="left" size={72} weight={800}>అమ్మో!</W><br />
    <W at={0.84} kind="zoom" size={124} color={GOLD}>META ADS</W><br />
    <W at={1.68} kind="up" size={78} weight={800}>అంటే ఎక్కువ money?</W>
  </div>);
};
const CTA: React.FC = () => {
  const {t, fps} = useT(); if (t < 39.6) return null;
  const p = sp(t, 39.6, fps, 15, 120), p2 = sp(t, 39.9, fps, 12, 150);
  return (<div style={{position: 'absolute', left: 70, width: 890, top: 1170, textAlign: 'center', fontFamily: FONT, opacity: Math.min(1, p * 1.5),
    transform: `perspective(1000px) rotateX(${(1 - p) * 60}deg)`, transformOrigin: '50% 100%'}}>
    <div style={{fontSize: 52, fontWeight: 800, color: WHITE, textShadow: SHADOW}}>ఇలాంటి simple tips కోసం</div>
    <div style={{display: 'inline-flex', alignItems: 'center', gap: 20, marginTop: 22, padding: '20px 42px', borderRadius: 999, background: GOLD, color: '#141414',
      boxShadow: '0 18px 40px rgba(0,0,0,0.5)', transform: `scale(${0.6 + 0.4 * p2})`}}>
      <span style={{fontSize: 44, fontWeight: 900}}>FOLLOW</span><span style={{fontSize: 60, fontWeight: 900}}>Jyo.analytics</span></div>
  </div>);
};

/* ---------- composition ---------- */
export const Reel: React.FC = () => {
  const {t} = useT();
  const L = layout(t);
  const box: React.CSSProperties = {position: 'absolute', left: L.left, top: L.top, width: L.w, height: L.h,
    WebkitMaskImage: feather(L.d), maskImage: feather(L.d), WebkitMaskComposite: 'source-in', maskComposite: 'intersect'};
  const behind = (t > 5.4 && t < 6.95) || (t > 37.7 && t < 39.5);
  return (<AbsoluteFill style={{backgroundColor: '#050508'}}>
    <style>{fontCss}</style>
    <Background d={L.d} />
    <div style={box}><OffthreadVideo src={staticFile('base.mp4')} style={{width: L.w, height: L.h}} /></div>
    <Frame d={L.d} />
    <Story />
    {behind && <div style={box}><OffthreadVideo src={staticFile('person.webm')} transparent muted style={{width: L.w, height: L.h}} /></div>}
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0) 60%, rgba(0,0,0,0.35) 100%)', pointerEvents: 'none'}} />
    <Subtitles />
    <Hook />
    <CTA />
  </AbsoluteFill>);
};
