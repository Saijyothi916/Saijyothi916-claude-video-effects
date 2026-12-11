import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame, interpolate, Easing} from 'remotion';
import {continueRender, delayRender} from 'remotion';
import timeline from './timeline.json';
import cfg from './sections.json';

const JAK = 'Jakarta';
const TEL = 'NotoTelugu';
if (typeof document !== 'undefined') {
  const h = delayRender('fonts', {timeoutInMilliseconds: 120000, retries: 2});
  const fonts = [new FontFace(JAK, `url(${staticFile('PlusJakartaSans.ttf')})`, {weight: '200 800'}),
                 new FontFace(TEL, `url(${staticFile('NotoSansTelugu.ttf')})`, {weight: '100 900'})];
  Promise.all(fonts.map((f) => f.load())).then((fs) => { fs.forEach((f) => (document as any).fonts.add(f)); continueRender(h); });
}

const FPS = 30;
const PURPLE = '#5B34A8';
const DEEP = '#2A1650';
const PEACH = '#FFB48A';
const ease = Easing.out(Easing.cubic);

// layout
const CARD = {x: 160, y: 372, w: 760};
const K = CARD.w / 1080;
const CARD_H = Math.round(cfg.crop_h * K);
const PIP = {x: 800, y: 236, d: 240};
const CAP = {x: 60, y: 1432, w: 860};
const IT = (cfg as any).intro_t as number;
const ID = (cfg as any).intro_d as number;
const inOut = Easing.inOut(Easing.cubic);

type Sec = (typeof cfg.sections)[number] & {hl?: {box: number[]; from: number; to: number}[]; tap?: {x: number; y: number; t: number}[]; check?: {x: number; y: number; t: number}; badge?: {text: string; t: number}};
const SECS = cfg.sections as Sec[];
const SE = (cfg as any).speech_end as number;
const CTA = (cfg as any).cta as number;
const CW = (cfg as any).cta_word as number;

const secAt = (t: number) => {
  let i = 0;
  SECS.forEach((s, k) => { if (t >= s.start) i = k; });
  return i;
};
const holdStart = (s: Sec, next: number) => {
  // final hold begins after all pieces except the last (null) hold
  let t = s.start;
  for (const p of s.pieces as any[]) {
    if (p[0] === 'play') t += p[2] - p[1];
    else if (p[2] !== null) t += p[2];
    else return t;
  }
  return next;
};

const fade = (t: number, a: number, b: number, inD = 0.27, outD = 0.27) =>
  Math.min(interpolate(t, [a, a + inD], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease}),
           interpolate(t, [b - outD, b], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));

// ---------- website card ----------
const Card: React.FC<{t: number}> = ({t}) => {
  const i = secAt(t);
  const s = SECS[i];
  const next = SECS[i + 1]?.start ?? cfg.end;
  const hs = Math.min(holdStart(s, next), next - 0.05);
  const z = s.id === 'end' ? 1 : interpolate(t, [hs, next], [1, 1.07], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.sin)});
  const [fx, fy] = s.focus;
  const intro = interpolate(t, [IT, IT + ID + 0.2], [0.88, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: inOut});
  const cin = interpolate(t, [IT + 0.1, IT + ID], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (t < IT) return null;
  const outro = interpolate(t, [SE, SE + 0.5], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const scale = intro * interpolate(outro, [0, 1], [0.92, 1]);
  return (
    <div style={{position: 'absolute', left: CARD.x - 12, top: CARD.y - 12, width: CARD.w + 24, height: CARD_H + 24, borderRadius: 56,
      background: '#160B2E', boxShadow: '0 40px 90px rgba(12,0,40,0.55), 0 0 0 2px rgba(255,255,255,0.12)', opacity: outro * cin,
      transform: `scale(${scale})`, transformOrigin: '50% 40%'}}>
      <div style={{position: 'absolute', left: 12, top: 12, width: CARD.w, height: CARD_H, borderRadius: 44, overflow: 'hidden', background: '#fff'}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: cfg.crop_h, transform: `scale(${K})`, transformOrigin: '0 0'}}>
          <div style={{position: 'absolute', inset: 0, transform: `scale(${z})`, transformOrigin: `${fx}px ${fy}px`}}>
            <OffthreadVideo src={staticFile('site.mp4')} muted style={{width: 1080, height: cfg.crop_h}} />
            {SECS.map((sec) => (sec.hl ?? []).map((h, k) => {
              const o = fade(t, h.from, h.to);
              if (o <= 0) return null;
              const [x0, y0, x1, y1] = h.box;
              const sc = interpolate(o, [0, 1], [1.03, 1]);
              return <div key={sec.id + k} style={{position: 'absolute', left: x0, top: y0, width: x1 - x0, height: y1 - y0, borderRadius: 28,
                border: `7px solid ${PEACH}`, background: 'rgba(255,180,138,0.10)', opacity: o, transform: `scale(${sc})`}} />;
            }))}
            {SECS.map((sec) => (sec.tap ?? []).map((p, k) => <Tap key={sec.id + k} t={t} x={p.x} y={p.y} at={p.t} />))}
            {SECS.map((sec) => sec.check ? <Check key={sec.id} t={t} x={sec.check.x} y={sec.check.y} at={sec.check.t} /> : null)}
          </div>
        </div>
        {/* soft top/bottom inner shade for depth */}
        <div style={{position: 'absolute', inset: 0, boxShadow: 'inset 0 0 0 1px rgba(0,0,0,0.06)', borderRadius: 44}} />
      </div>
    </div>
  );
};

const Tap: React.FC<{t: number; x: number; y: number; at: number}> = ({t, x, y, at: tt}) => {
  const o = fade(t, tt - 0.6, tt + 0.8, 0.25, 0.3);
  if (o <= 0) return null;
  const mv = interpolate(t, [tt - 0.6, tt - 0.1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const press = interpolate(t, [tt - 0.1, tt, tt + 0.15], [1, 0.8, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const ring = interpolate(t, [tt, tt + 0.6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (
    <div style={{position: 'absolute', left: x + mv * 120 - 40, top: y + mv * 160 - 40, width: 80, height: 80, opacity: o}}>
      {t >= tt && <div style={{position: 'absolute', inset: -ring * 60, borderRadius: '50%', border: `6px solid ${PEACH}`, opacity: 1 - ring}} />}
      <div style={{position: 'absolute', inset: 0, borderRadius: '50%', background: 'rgba(255,255,255,0.92)', border: `6px solid ${PURPLE}`,
        transform: `scale(${press})`, boxShadow: '0 8px 20px rgba(40,10,90,0.35)'}} />
    </div>
  );
};

const Check: React.FC<{t: number; x: number; y: number; at: number}> = ({t, x, y, at: tt}) => {
  if (t < tt - 0.05 || t > tt + 0.5) return null;
  const p = interpolate(t, [tt, tt + 0.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const pop = interpolate(t, [tt, tt + 0.12, tt + 0.3], [0.6, 1.15, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <svg style={{position: 'absolute', left: x - 26, top: y - 26, width: 52, height: 52, transform: `scale(${pop})`}} viewBox="0 0 52 52">
      <circle cx="26" cy="26" r="24" fill={PURPLE} />
      <path d="M15 27 L23 35 L38 18" fill="none" stroke="#fff" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"
        strokeDasharray="40" strokeDashoffset={40 * (1 - p)} />
    </svg>
  );
};

// ---------- section label ----------
const Label: React.FC<{t: number}> = ({t}) => {
  const i = secAt(t);
  const s = SECS[i];
  if (!s.label || t < IT + 0.5) return null;
  const a = Math.max(s.start, IT + 0.5);
  const next = SECS[i + 1]?.start ?? cfg.end;
  const o = fade(t, a, next, 0.3, 0.2);
  const y = interpolate(t, [a, a + 0.35], [16, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (
    <div style={{position: 'absolute', left: CARD.x, top: 302, display: 'flex', opacity: o, transform: `translateY(${y}px)`}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 14, background: '#fff', borderRadius: 40, padding: '10px 26px 10px 20px',
        fontFamily: JAK, fontWeight: 800, fontSize: 30, color: PURPLE, boxShadow: '0 10px 30px rgba(20,0,60,0.3)'}}>
        <div style={{width: 14, height: 14, borderRadius: 7, background: PEACH}} />
        {s.label}
      </div>
    </div>
  );
};

// ---------- hook ----------
const Hook: React.FC<{t: number}> = ({t}) => {
  if (t > 2.4) return null;
  const f = t * FPS;
  const out = interpolate(t, [1.95, 2.3], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const w = (d: number) => interpolate(f, [d, d + 9], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const wipe = interpolate(f, [8, 22], [0, 100], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  const bar = interpolate(f, [14, 26], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (
    <AbsoluteFill style={{opacity: out}}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(30,12,66,0) 55%, rgba(30,12,66,0.82) 66%, rgba(30,12,66,0.92) 100%)'}} />
      <div style={{position: 'absolute', left: 64, right: 64, top: 1215, fontFamily: JAK}}>
        <div style={{fontSize: 28, fontWeight: 800, letterSpacing: '0.2em', color: PEACH, opacity: 1 - w(0), marginBottom: 10}}>JYO ANALYTICS</div>
        <div style={{display: 'flex', gap: 28, fontSize: 132, fontWeight: 800, color: '#fff', lineHeight: 1.05, letterSpacing: '-0.02em'}}>
          {['Career', 'start'].map((word, k) => (
            <div key={word} style={{overflow: 'hidden', paddingBottom: 10}}>
              <div style={{transform: `translateY(${w(k * 4) * 110}%)`, color: k === 0 ? PEACH : '#fff', position: 'relative'}}>
                {word}
                {k === 0 && <div style={{position: 'absolute', left: 0, bottom: -4, height: 12, borderRadius: 6, width: `${bar * 100}%`, background: PEACH}} />}
              </div>
            </div>
          ))}
        </div>
        <div style={{marginTop: 14, fontFamily: TEL, fontSize: 84, fontWeight: 800, color: '#fff', lineHeight: 1.35,
          clipPath: `inset(0 ${100 - wipe}% 0 0)`, whiteSpace: 'nowrap'}}>
          చేయాలనుకుంటున్నారా?
        </div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- captions ----------
const KEY = /^(career|careers|skills|learning|projects|website|jyo|analytics|free|roadmaps|16|100|dashboard)$/i;
type W = {line: number; text: string; start: number; end: number};
const WORDS = timeline.words as W[];
const CHUNKS: W[][] = (() => {
  const out: W[][] = [];
  const lines = [...new Set(WORDS.map((w) => w.line))];
  for (const l of lines) {
    const ws = WORDS.filter((w) => w.line === l);
    let cur: W[] = [];
    for (const w of ws) {
      const len = cur.reduce((a, b) => a + b.text.length + 1, 0) + w.text.length;
      if (cur.length && (cur.length >= 6 || len > 34)) { out.push(cur); cur = []; }
      cur.push(w);
      if (/[,?!.]$/.test(w.text) && cur.length >= 3) { out.push(cur); cur = []; }
    }
    if (cur.length) out.push(cur);
  }
  // avoid one-word tails
  for (let i = out.length - 1; i > 0; i--) {
    if (out[i].length === 1 && out[i - 1].length <= 5 && out[i][0].line === out[i - 1][0].line) { out[i - 1].push(...out[i]); out.splice(i, 1); }
  }
  return out;
})();

const Captions: React.FC<{t: number}> = ({t}) => {
  if (t < 2.3 || t > SE + 0.1) return null;
  const idx = CHUNKS.findIndex((c, i) => {
    const a = c[0].start - 0.08;
    const b = Math.min(CHUNKS[i + 1] ? CHUNKS[i + 1][0].start - 0.08 : 99, c[c.length - 1].end + 0.6);
    return t >= a && t < b;
  });
  if (idx < 0) return null;
  const c = CHUNKS[idx];
  const a = c[0].start - 0.08;
  const y = interpolate(t, [a, a + 0.2], [14, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const o = interpolate(t, [a, a + 0.15], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', left: CAP.x, top: CAP.y, width: CAP.w, fontFamily: JAK, fontWeight: 800, fontSize: 50, lineHeight: 1.22,
      color: '#fff', opacity: o, transform: `translateY(${y}px)`, display: 'flex', flexWrap: 'wrap', columnGap: 14}}>
      {c.map((w, k) => {
        const spoken = t >= w.start - 0.03;
        const key = KEY.test(w.text.replace(/[^\w/]/g, ''));
        return <span key={k} style={{color: key ? PEACH : '#fff', opacity: spoken ? 1 : 0.38}}>{w.text}</span>;
      })}
    </div>
  );
};

// ---------- presenter: full-screen intro, then zoom-out into the top-right circle ----------
const EDL = (timeline as any).edl as {out_start: number}[];
const FACE = {x: 120, y: 322, s: 900}; // face square in the 1080x1920 presenter frame
const Presenter: React.FC<{t: number}> = ({t}) => {
  const p = interpolate(t, [IT, IT + ID], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: inOut});
  const L = (a: number, b: number) => a + (b - a) * p;
  const bx = L(0, PIP.x), by = L(0, PIP.y), bw = L(1080, PIP.d), bh = L(1920, PIP.d);
  const sEnd = PIP.d / FACE.s;
  const sc = L(1, sEnd);
  const vx = L(0, PIP.x - FACE.x * sEnd), vy = L(0, PIP.y - FACE.y * sEnd);
  // alternate punch-in per jump cut during the full-screen intro, fading out with the zoom
  let seg = 0;
  EDL.forEach((e, i) => { if (t >= e.out_start) seg = i; });
  const punch = 1 + (seg % 2 ? 0.07 : 0) * (1 - p);
  const F = {x: 540, y: 760};
  const ox = vx + sc * F.x * (1 - punch), oy = vy + sc * F.y * (1 - punch);
  const ring = interpolate(p, [0.6, 1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div style={{position: 'absolute', left: bx, top: by, width: bw, height: bh}}>
      <div style={{position: 'absolute', inset: -12, borderRadius: '50%', border: `4px solid ${PEACH}`, opacity: ring}} />
      <div style={{position: 'absolute', inset: 0, borderRadius: L(0, PIP.d / 2), overflow: 'hidden',
        boxShadow: `0 24px 60px rgba(15,0,50,${0.55 * p})`, outline: `${7 * p}px solid rgba(255,255,255,${p})`, outlineOffset: -7 * p}}>
        <OffthreadVideo src={staticFile('presenter_full.mp4')} muted
          style={{position: 'absolute', left: ox - bx, top: oy - by, width: 1080, height: 1920, transform: `scale(${sc * punch})`, transformOrigin: '0 0'}} />
      </div>
    </div>
  );
};

// ---------- CTA + end ----------
const Cta: React.FC<{t: number}> = ({t}) => {
  const o = fade(t, CTA, SE + 0.15, 0.35, 0.3);
  if (o <= 0) return null;
  const y = interpolate(t, [CTA, CTA + 0.45], [30, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const c = interpolate(t, [CW, CW + 0.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (
    <div style={{position: 'absolute', left: 200, width: 680, top: 495, opacity: o, transform: `translateY(${y}px)`}}>
      <div style={{background: `linear-gradient(135deg, ${PURPLE}, ${DEEP})`, borderRadius: 36, padding: '34px 40px', boxShadow: '0 24px 60px rgba(20,0,60,0.45)', fontFamily: JAK}}>
        <div style={{fontSize: 26, fontWeight: 800, letterSpacing: '0.2em', color: PEACH}}>FIRST 100 MEMBERS</div>
        <div style={{fontSize: 62, fontWeight: 800, color: '#fff', marginTop: 10, lineHeight: 1.1}}>Free access</div>
        <div style={{marginTop: 24, height: 2, background: 'rgba(255,255,255,0.18)'}} />
        <div style={{marginTop: 22, display: 'flex', alignItems: 'center', gap: 16, fontSize: 40, fontWeight: 700, color: '#fff'}}>
          Comment
          <span style={{background: PEACH, color: DEEP, fontWeight: 800, borderRadius: 14, padding: '4px 18px', transform: `scale(${1 + 0.12 * Math.sin(Math.PI * c)})`, display: 'inline-block'}}>CAREER</span>
        </div>
      </div>
    </div>
  );
};

const EndCard: React.FC<{t: number}> = ({t}) => {
  if (t < SE - 0.1) return null;
  const o = interpolate(t, [SE, SE + 0.5], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const w = (d: number) => interpolate(t, [SE + 0.2 + d, SE + 0.6 + d], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (
    <AbsoluteFill style={{opacity: o}}>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(30,12,66,0) 25%, rgba(30,12,66,0.86) 38%, rgba(30,12,66,0.9) 100%)'}} />
      <div style={{position: 'absolute', left: 80, right: 80, top: 860, fontFamily: JAK, color: '#fff'}}>
        {["Let's learn, grow", 'and build our', 'careers together!'].map((l, k) => (
          <div key={k} style={{overflow: 'hidden'}}>
            <div style={{fontSize: 92, fontWeight: 800, lineHeight: 1.12, letterSpacing: '-0.01em', transform: `translateY(${w(k * 0.12) * 110}%)`}}>
              {k === 2 ? <><span style={{color: PEACH}}>careers</span> together!</> : l}
            </div>
          </div>
        ))}
        <div style={{marginTop: 46, display: 'inline-flex', alignItems: 'center', gap: 16, fontSize: 40, fontWeight: 700, opacity: 1 - w(0.4),
          background: 'rgba(255,255,255,0.1)', border: '2px solid rgba(255,255,255,0.25)', borderRadius: 40, padding: '12px 28px'}}>
          Comment <span style={{color: DEEP, background: PEACH, borderRadius: 12, padding: '2px 14px', fontWeight: 800}}>CAREER</span> for the link
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Badge: React.FC<{t: number}> = ({t}) => {
  const b = SECS.find((s) => s.badge)?.badge;
  if (!b) return null;
  const o = fade(t, b.t - 0.05, SECS[SECS.findIndex((s) => s.badge) + 1].start, 0.3, 0.25);
  if (o <= 0) return null;
  const s = interpolate(t, [b.t - 0.05, b.t + 0.3], [0.85, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  return (
    <div style={{position: 'absolute', left: 0, right: 0, top: 1180, display: 'flex', justifyContent: 'center', opacity: o, transform: `scale(${s})`}}>
      <div style={{display: 'flex', alignItems: 'baseline', gap: 18, background: DEEP, borderRadius: 30, padding: '18px 40px', fontFamily: JAK, boxShadow: '0 20px 50px rgba(20,0,60,0.5)'}}>
        <span style={{fontSize: 96, fontWeight: 800, color: PEACH, lineHeight: 1}}>16</span>
        <span style={{fontSize: 46, fontWeight: 800, color: '#fff'}}>career paths</span>
      </div>
    </div>
  );
};

export const Reel: React.FC = () => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const bg = interpolate(t, [0, cfg.end], [1.0, 1.05]);
  return (
    <AbsoluteFill style={{background: DEEP}}>
      <Img src={staticFile('wallpaper_clean.png')} style={{position: 'absolute', width: 1080, height: 1920, transform: `scale(${bg})`, transformOrigin: '50% 20%'}} />
      <Img src={staticFile('wallpaper.png')} style={{position: 'absolute', width: 1080, height: 1920, transform: `scale(${bg})`, transformOrigin: '50% 20%',
        opacity: 0}} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(20,6,50,0) 0%, rgba(20,6,50,0.12) 40%, rgba(20,6,50,0.45) 100%)'}} />
      <Card t={t} />
      <Badge t={t} />
      <Cta t={t} />
      <Label t={t} />
      <Presenter t={t} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(26,10,58,0) 0px, rgba(26,10,58,0) 1300px, rgba(26,10,58,0.85) 1420px, rgba(26,10,58,0.92) 1920px)',
        opacity: interpolate(t, [SE, SE + 0.5], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}} />
      <Hook t={t} />
      <EndCard t={t} />
      <Captions t={t} />
    </AbsoluteFill>
  );
};
