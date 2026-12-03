import React from 'react';
import {interpolate, Easing, random} from 'remotion';
import {C, FONT_UI, FONT_DISPLAY, FONT_MONO, Glass, Icon, Text3D, Chip, useT, sp, ramp, rampOut, vis} from './ui';
import {B, HOOK} from './data';

// Stage = the zone above the head (y ~200-580). Sides: x 24-250 / 800-960 from y 600.
const Stage: React.FC<{o: number; children: React.ReactNode; rx?: number; ry?: number; z?: number}> = ({o, children, rx = 0, ry = 0, z = 0}) =>
  o <= 0.001 ? null : (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, perspective: 1200, perspectiveOrigin: '50% 20%', opacity: Math.min(1, o * 1.4)}}>
      <div style={{position: 'absolute', left: -200, top: 40, width: 1480, height: 760, background: 'radial-gradient(closest-side, rgba(4,6,20,0.92), rgba(4,6,20,0.7) 60%, rgba(4,6,20,0))'}} />
      <div style={{position: 'absolute', inset: 0, transformStyle: 'preserve-3d', transform: `translateZ(${z}px) rotateX(${rx}deg) rotateY(${ry}deg)`}}>{children}</div>
    </div>
  );

const center = (y: number, w = 1080): React.CSSProperties => ({position: 'absolute', left: 0, width: w, top: y, display: 'flex', justifyContent: 'center'});

// 1. Hook. 0-1 s impact (flash, shockwave, line 1 slams in from depth); 1-3 s 3D hook text held with
// the face clear below; 3-5 s it flies back into depth and hands over to the ad-spend explanation.
export const HookFlash: React.FC = () => {
  const {t} = useT();
  if (t > 1.2) return null;
  const flash = interpolate(t, [0, 0.06, 0.35], [0, 0.85, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const ring = interpolate(t, [0.05, 0.9], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
  const streak = interpolate(t, [0, 0.6], [-1200, 1400], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  return (
    <>
      <div style={{position: 'absolute', left: 540 - 1400 * ring, top: 700 - 1400 * ring, width: 2800 * ring, height: 2800 * ring, borderRadius: '50%', border: `${10 * (1 - ring) + 2}px solid ${C.cyan}`, boxShadow: `0 0 60px ${C.cyan}, inset 0 0 60px ${C.violet}`, opacity: 1 - ring}} />
      <div style={{position: 'absolute', left: streak, top: 0, width: 260, height: 1920, transform: 'skewX(-20deg)', background: 'linear-gradient(90deg, transparent, rgba(255,255,255,0.35), transparent)'}} />
      <div style={{position: 'absolute', inset: 0, background: `radial-gradient(circle at 50% 35%, rgba(255,255,255,${flash}), rgba(140,200,255,${flash * 0.6}) 60%)`}} />
    </>
  );
};

// Hook words in Telugu, each revealed when the matching word is spoken (times from data.ts HOOK).
const HookWord: React.FC<{w: string; at: number; color: string; side: string; size: number}> = ({w, at, color, side, size}) => {
  const {t, f, fps} = useT();
  if (t < at - 0.02) return null; // never before it is spoken
  const s = sp(f, fps, at, 12);
  return (
    <div style={{transform: `translateZ(${(1 - s) * -900}px) rotateX(${(1 - s) * 55}deg)`, opacity: Math.min(1, s * 1.6)}}>
      <Text3D size={size} side={side} depth={14} color={color} font={`NotoTe, ${FONT_DISPLAY}`} ls={0}>
        {w}
      </Text3D>
    </div>
  );
};

const Hook: React.FC = () => {
  const {t} = useT();
  const end = HOOK.end;
  const o = vis(t, 0.0, end, 0.05, 0.3);
  const away = interpolate(t, [end - 0.3, end], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic)});
  const float = Math.sin(t * 2.2) * 6;
  return (
    <Stage o={o} rx={Math.sin(t * 1.4) * 4 - away * 30} ry={Math.sin(t * 0.9) * 5} z={-away * 1400}>
      <div style={{...center(190), gap: 20, transform: `translateY(${float}px)`}}>
        <HookWord w="Ads కి" at={HOOK.w[0]} color={C.cyan} side="#0a3a66" size={104} />
        <HookWord w="డబ్బులు" at={HOOK.w[1]} color={C.gold} side="#6a4a00" size={104} />
      </div>
      <div style={{...center(330), gap: 20, transform: `translateY(${float * 0.8}px)`}}>
        <HookWord w="పోతున్నాయా?" at={HOOK.w[2]} color={C.white} side="#26208a" size={96} />
      </div>
      <div style={{...center(462), gap: 18, transform: `translateY(${float * 0.6}px)`}}>
        <HookWord w="కానీ" at={HOOK.w[3]} color={C.white} side="#26208a" size={72} />
        <HookWord w="Customers" at={HOOK.w[4]} color={C.pink} side="#6a1556" size={72} />
        <HookWord w="రావట్లేదా?" at={HOOK.w[5]} color={C.white} side="#26208a" size={72} />
      </div>
    </Stage>
  );
};

// 3-5 s: hand-over into the explanation: ad spend going up, right customers not coming
const Spend: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, 3.3, 4.95, 0.35, 0.2);
  const s1 = sp(f, fps, 3.3, 13);
  const x = sp(f, fps, 4.2, 12);
  const coins = new Array(10).fill(0).map((_, i) => {
    const st = 3.45 + i * 0.1;
    const p = interpolate(t, [st, st + 1.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
    if (p <= 0) return null;
    const side = i % 2 ? 1 : -1;
    const cx = 330 + side * (60 + random(`cx${i}`) * 200) * p;
    const cy = 300 - Math.sin(p * Math.PI) * (120 + random(`cy${i}`) * 80);
    return (
      <div key={i} style={{position: 'absolute', left: cx - 30, top: cy, width: 60, height: 60, borderRadius: '50%', transform: `rotateY(${p * 720 + i * 40}deg)`, background: `radial-gradient(circle at 35% 30%, #fff6c8, ${C.gold} 45%, #b07800)`, border: '3px solid #ffe28a', boxShadow: '0 12px 20px rgba(0,0,0,0.5)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: FONT_UI, fontWeight: 900, fontSize: 34, color: '#7a4a00', opacity: 1 - p * 0.4}}>
        ₹
      </div>
    );
  });
  return (
    <Stage o={o}>
      <div style={{position: 'absolute', left: 120, top: 330, transform: `translateZ(${(1 - s1) * -600}px) rotateY(${12 - (1 - s1) * 60}deg)`, opacity: s1}}>
        <Glass style={{position: 'relative', padding: '20px 30px', display: 'flex', alignItems: 'center', gap: 16}} glow={C.gold}>
          <Icon name="ad" size={70} color={C.gold} />
          <Text3D size={70} side="#6a4a00" color={C.gold} depth={10}>
            ₹ SPEND ↑
          </Text3D>
        </Glass>
      </div>
      {coins}
      <div style={{position: 'absolute', left: 600, top: 330, transform: `translateZ(${(1 - x) * -600}px) rotateY(${-12 + (1 - x) * 60}deg)`, opacity: x}}>
        <Glass style={{position: 'relative', padding: '20px 30px', display: 'flex', alignItems: 'center', gap: 16}} glow="#FF4F6A">
          <Icon name="x" size={64} color="#FF6B8A" stroke={3} />
          <Text3D size={58} side="#5a1020" color="#FF6B8A" depth={9}>
            CUSTOMERS
          </Text3D>
        </Glass>
      </div>
    </Stage>
  );
};

// 2. Reveal at 5.0s: WHO IS THIS FOR? cards one by one
const AUD = [
  {i: 'store', l: 'Small Business', l2: 'Owners', c: C.cyan},
  {i: 'hanger', l: 'Boutique &', l2: 'Local Shops', c: C.pink},
  {i: 'target', l: 'Meta Ads', l2: 'Beginners', c: C.violet},
  {i: 'megaphone', l: 'Freelance', l2: 'Marketers', c: C.gold},
  {i: 'rupee', l: 'Anyone', l2: 'Running Ads', c: C.lime},
];
const Reveal: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.reveal[0] + 0.15, B.reveal[1], 0.5, 0.35);
  const ts = sp(f, fps, 5.25, 16);
  // final dock grid: 5 cards in 2 rows (3+2) in the stage
  const cardW = 322,
    cardH = 140;
  const dock = (k: number) => {
    const row = k < 3 ? 0 : 1;
    const col = k < 3 ? k : k - 3;
    const n = row === 0 ? 3 : 2;
    const x = 540 + (col - (n - 1) / 2) * (cardW + 16) - cardW / 2;
    const y = 330 + row * (cardH + 16);
    return {x, y};
  };
  return (
    <Stage o={o}>
      <div style={{...center(205), transform: `translateZ(${interpolate(ts, [0, 1], [-600, 0])}px) rotateX(${interpolate(ts, [0, 1], [-70, 0])}deg)`, opacity: ts}}>
        <Text3D size={104} side="#26208a" color={C.white} depth={14}>
          WHO IS THIS <span style={{color: C.cyan}}>FOR?</span>
        </Text3D>
      </div>
      {AUD.map((a, k) => {
        const at = B.cards[k];
        const s = sp(f, fps, at, 15);
        if (t < at - 0.05) return null;
        const d = dock(k);
        // fly in from deep behind the wall into its slot
        const settle = 1;
        const x = d.x;
        const y = d.y;
        const sc = (0.4 + 0.6 * s) * (1 + 0.12 * Math.max(0, 1 - Math.abs(t - at - 0.45) / 0.45));
        const ry = interpolate(s, [0, 1], [k % 2 ? 80 : -80, 0]) + Math.sin(t * 1.3 + k) * 4;
        const bob = Math.sin(t * 1.6 + k) * 5 * settle;
        return (
          <div key={k} style={{position: 'absolute', left: x, top: y + bob, width: cardW, height: cardH, transform: `translateZ(${(1 - s) * -400}px) rotateY(${ry}deg) scale(${sc})`, opacity: s}}>
            <Glass style={{inset: 0, display: 'flex', alignItems: 'center', gap: 16, padding: '0 20px'}} glow={a.c} radius={24}>
              <div style={{width: 84, height: 84, flex: '0 0 84px', borderRadius: 20, background: `${a.c}26`, border: `2px solid ${a.c}`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                <Icon name={a.i} size={54} color={a.c} />
              </div>
              <div style={{fontFamily: FONT_UI, fontWeight: 900, fontSize: 27, lineHeight: 1.12, color: C.white, textShadow: '0 3px 0 rgba(0,0,0,0.45)'}}>
                {a.l}
                <br />
                <span style={{color: a.c}}>{a.l2}</span>
              </div>
            </Glass>
          </div>
        );
      })}
    </Stage>
  );
};

// crowd of people icons (used in "everyone" and "right people")
const Crowd: React.FC<{lit: number; strike: number}> = ({lit, strike}) => {
  const {t} = useT();
  const cols = 8,
    rows = 3;
  const sel = [3, 9, 12, 18, 21];
  const items = [];
  for (let r = 0; r < rows; r++)
    for (let c = 0; c < cols; c++) {
      const k = r * cols + c;
      const isSel = sel.includes(k);
      const on = isSel ? lit : 0;
      const dim = 1 - lit * 0.6 * (isSel ? 0 : 1);
      items.push(
        <div key={k} style={{position: 'absolute', left: 90 + c * 115, top: 318 + r * 88 + Math.sin(t * 2 + k) * 3, transform: `translateZ(${on * 80}px) scale(${1 + on * 0.25})`, opacity: dim}}>
          <Icon name="user" size={70} color={on > 0.5 ? C.lime : '#9fb0ff'} stroke={on > 0.5 ? 3 : 2.2} />
          {on > 0.5 ? <div style={{position: 'absolute', left: -12, top: -12, width: 94, height: 94, borderRadius: '50%', border: `3px solid ${C.lime}`, boxShadow: `0 0 20px ${C.lime}`, opacity: on}} /> : null}
        </div>
      );
    }
  return (
    <>
      {items}
      {strike > 0 ? <div style={{position: 'absolute', left: 80, top: 420, height: 10, width: 920 * strike, background: '#FF4F6A', borderRadius: 8, boxShadow: '0 0 20px #FF4F6A', transform: 'rotate(-6deg)'}} /> : null}
    </>
  );
};

const Everyone: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.everyone[0], B.right[1], 0.4, 0.3);
  const lit = ramp(t, B.lit, 0.5);
  const strike = interpolate(t, [B.strike, B.strike + 0.45], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) * (1 - lit);
  const s = sp(f, fps, B.everyone[0]);
  const s2 = sp(f, fps, B.lit);
  return (
    <Stage o={o} rx={interpolate(s, [0, 1], [50, 10])}>
      <div style={{...center(210), opacity: 1 - lit}}>
        <Text3D size={84} side="#2a2a7a">
          <span style={{opacity: 0.9}}>AD ➜ </span>
          <span style={{color: '#FF6B8A'}}>EVERYONE?</span>
        </Text3D>
      </div>
      <div style={{...center(210), opacity: lit, transform: `translateY(${(1 - s2) * -30}px)`}}>
        <Text3D size={84} side="#2a5a10" color={C.lime}>
          RIGHT PEOPLE ✓
        </Text3D>
      </div>
      <Crowd lit={lit} strike={strike} />
    </Stage>
  );
};

// Target audience title + rotating 3D bullseye
const Target: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.target[0], B.target[1], 0.35, 0.3);
  const s = sp(f, fps, B.target[0] + 0.1, 12);
  const words = ['TARGET', 'AUDIENCE'];
  return (
    <Stage o={o}>
      <div style={{position: 'absolute', left: 60, top: 230, width: 260, height: 260, transform: `rotateY(${t * 60}deg) rotateX(15deg) scale(${s})`, transformStyle: 'preserve-3d'}}>
        {[0, 1, 2, 3].map((k) => (
          <div key={k} style={{position: 'absolute', left: k * 32, top: k * 32, width: 260 - k * 64, height: 260 - k * 64, borderRadius: '50%', background: k % 2 ? '#ffffff' : '#FF3B5C', transform: `translateZ(${k * 14}px)`, boxShadow: '0 0 30px rgba(255,60,90,0.6)'}} />
        ))}
      </div>
      <div style={{position: 'absolute', left: 350, top: 236}}>
        {words.map((w, i) => {
          const si = sp(f, fps, B.target[0] + 0.15 + i * 0.35, 13);
          return (
            <div key={w} style={{transform: `translateX(${(1 - si) * 300}px) rotateY(${(1 - si) * -60}deg)`, opacity: si, marginBottom: 14}}>
              <Text3D size={112} side={i ? '#0a4a70' : '#5a0a30'} color={i ? C.cyan : C.white} depth={14}>
                {w}
              </Text3D>
            </div>
          );
        })}
      </div>
      {/* arrow hitting the target */}
      {t > B.target[0] + 0.5 ? (
        <div style={{position: 'absolute', top: 350, left: interpolate(t, [B.target[0] + 0.5, B.target[0] + 0.85], [1100, 170], {extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)}), width: 340, height: 8, background: `linear-gradient(90deg, ${C.gold}, #fff)`, borderRadius: 4, boxShadow: `0 0 16px ${C.gold}`}} />
      ) : null}
    </Stage>
  );
};

// Hyderabad map + boutique
const City: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.city[0], B.city[1], 0.45, 0.3);
  const pin = sp(f, fps, B.pinAt, 10);
  const store = sp(f, fps, B.storeAt, 13);
  const ripple = ((t - B.pinAt) % 1.4) / 1.4;
  return (
    <Stage o={o}>
      {/* tilted map plane */}
      <div style={{position: 'absolute', left: 90, top: 250, width: 900, height: 420, transform: 'rotateX(58deg)', transformOrigin: '50% 100%', borderRadius: 30, background: 'linear-gradient(160deg, #13206a, #0a1036)', border: `2px solid ${C.cyan}66`, boxShadow: `0 0 40px ${C.cyan}33`, overflow: 'hidden'}}>
        <div style={{position: 'absolute', inset: 0, backgroundImage: `linear-gradient(${C.cyan}33 2px, transparent 2px), linear-gradient(90deg, ${C.cyan}33 2px, transparent 2px)`, backgroundSize: '70px 70px'}} />
        <svg width="900" height="420" style={{position: 'absolute'}}>
          <path d="M0 300 C200 250 300 350 500 260 S800 120 900 160" stroke={C.violet} strokeWidth="10" fill="none" opacity="0.7" />
          <path d="M120 0 L260 420 M640 0 L560 420" stroke="#6b7bd0" strokeWidth="6" opacity="0.6" />
        </svg>
        {t > B.pinAt ? <div style={{position: 'absolute', left: 450 - 160 * ripple, top: 210 - 160 * ripple, width: 320 * ripple, height: 320 * ripple, borderRadius: '50%', border: `4px solid ${C.pink}`, opacity: 1 - ripple}} /> : null}
      </div>
      {/* pin */}
      <div style={{position: 'absolute', left: 470, top: interpolate(pin, [0, 1], [-200, 330]), opacity: Math.min(1, pin * 2), transform: 'translateX(-50%)'}}>
        <Icon name="pin" size={130} color={C.pink} stroke={2.6} />
      </div>
      <div style={{...center(212), opacity: pin, transform: `translateY(${(1 - pin) * 30}px)`}}>
        <Chip color={C.pink} size={46} style={{fontFamily: FONT_DISPLAY, fontWeight: 400, letterSpacing: '0.1em'}}>
          HYDERABAD
        </Chip>
      </div>
      {/* boutique card pops from the map */}
      <div style={{position: 'absolute', left: 640, top: 330, transform: `translateZ(${(1 - store) * -300}px) rotateY(${(1 - store) * 70 - 10}deg) scale(${store})`, opacity: store}}>
        <Glass style={{position: 'relative', padding: '18px 26px', display: 'flex', alignItems: 'center', gap: 14}} glow={C.gold}>
          <Icon name="hanger" size={64} color={C.gold} />
          <div style={{fontFamily: FONT_DISPLAY, fontSize: 52, color: C.white, letterSpacing: '0.06em'}}>BOUTIQUE</div>
        </Glass>
      </div>
    </Stage>
  );
};

const Who: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.who[0], B.who[1], 0.35, 0.25);
  const s = sp(f, fps, B.who[0] + 0.05, 11);
  return (
    <Stage o={o}>
      <div style={{...center(235), transform: `rotateX(${(1 - s) * 80}deg) scale(${0.5 + 0.5 * s})`}}>
        <Text3D size={96} side="#2a1a8a" depth={14} reflect>
          YOUR <span style={{color: C.cyan}}>AUDIENCE</span> = <span style={{color: C.gold}}>?</span>
        </Text3D>
      </div>
    </Stage>
  );
};

// Three traits of the right audience, linked to a persona node
const TRAITS = [
  {i: 'bag', a: 'INTERESTED', b: 'in your products', c: C.cyan},
  {i: 'pin', a: 'NEARBY', b: 'your location', c: C.pink},
  {i: 'hanger', a: 'MATCHES', b: 'your collection', c: C.gold},
];
const Traits: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.traits[0], B.traits[1], 0.35, 0.3);
  return (
    <Stage o={o}>
      <div style={{...center(206)}}>
        <div style={{fontFamily: FONT_MONO, fontSize: 30, color: C.cyan, letterSpacing: '0.25em'}}>RIGHT AUDIENCE =</div>
      </div>
      {TRAITS.map((x, k) => {
        const s = sp(f, fps, B.traitsAt[k], 14);
        if (t < B.traitsAt[k] - 0.05) return null;
        const left = 40 + k * 340;
        const active = t >= B.traitsAt[k] && (k === 2 || t < B.traitsAt[k + 1]);
        return (
          <div key={k} style={{position: 'absolute', left, top: 262, width: 320, height: 290, transform: `translateY(${(1 - s) * 120}px) rotateX(${(1 - s) * 70}deg) translateZ(${active ? 40 : 0}px)`, opacity: s}}>
            <Glass style={{inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 12, borderColor: active ? x.c : undefined}} glow={x.c}>
              <div style={{width: 96, height: 96, borderRadius: '50%', background: `${x.c}25`, border: `3px solid ${x.c}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: active ? `0 0 30px ${x.c}` : 'none'}}>
                <Icon name={x.i} size={56} color={x.c} />
              </div>
              <div style={{fontFamily: FONT_DISPLAY, fontSize: 50, color: C.white, letterSpacing: '0.05em', textShadow: `0 4px 0 rgba(0,0,0,0.5)`}}>{x.a}</div>
              <div style={{fontFamily: FONT_UI, fontWeight: 700, fontSize: 26, color: '#cfd8ff'}}>{x.b}</div>
            </Glass>
          </div>
        );
      })}
    </Stage>
  );
};

// Holographic ad targeting panel
const Panel: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.panel[0], B.panel[1], 0.45, 0.3);
  const s = sp(f, fps, B.panel[0], 15);
  const rows = [
    {k: 'Location', v: <Chip color={C.pink} size={26}>Hyderabad</Chip>},
    {
      k: 'Age',
      v: (
        <div style={{position: 'relative', width: 380, height: 12, borderRadius: 6, background: '#2a3270'}}>
          <div style={{position: 'absolute', left: 70, width: interpolate(t, [B.panelRows[1], B.panelRows[1] + 0.8], [0, 200], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}), height: 12, borderRadius: 6, background: `linear-gradient(90deg, ${C.cyan}, ${C.violet})`, boxShadow: `0 0 12px ${C.cyan}`}} />
          <div style={{position: 'absolute', left: 58, top: -10, width: 32, height: 32, borderRadius: 99, background: '#fff'}} />
          <div style={{position: 'absolute', left: 58 + interpolate(t, [B.panelRows[1], B.panelRows[1] + 0.8], [0, 200], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}), top: -10, width: 32, height: 32, borderRadius: 99, background: '#fff'}} />
        </div>
      ),
    },
    {
      k: 'Interests',
      v: (
        <div style={{display: 'flex', gap: 10}}>
          <Chip color={C.gold} size={24}>Fashion</Chip>
          <Chip color={C.violet} size={24}>Shopping</Chip>
        </div>
      ),
    },
  ];
  const sel = sp(f, fps, B.panelSelect[0], 12);
  const scan = ((t * 0.6) % 1) * 360;
  return (
    <Stage o={o}>
      <div style={{position: 'absolute', left: 70, top: 200, width: 940, height: 400, transform: `rotateX(${interpolate(s, [0, 1], [70, 8])}deg) rotateY(${Math.sin(t * 0.8) * 4}deg)`, transformOrigin: '50% 100%'}}>
        <div style={{position: 'absolute', inset: 0, borderRadius: 26, border: `2px solid ${C.cyan}`, background: 'linear-gradient(180deg, rgba(20,60,110,0.92), rgba(10,16,60,0.92))', boxShadow: `0 0 40px ${C.cyan}66, inset 0 0 40px ${C.cyan}33`, overflow: 'hidden'}}>
          <div style={{position: 'absolute', left: 0, right: 0, top: scan, height: 3, background: `${C.cyan}`, opacity: 0.4, boxShadow: `0 0 20px ${C.cyan}`}} />
          <div style={{position: 'absolute', inset: 0, backgroundImage: 'repeating-linear-gradient(0deg, rgba(255,255,255,0.04) 0 2px, transparent 2px 6px)'}} />
          <div style={{position: 'absolute', left: 36, top: 22, display: 'flex', alignItems: 'center', gap: 14}}>
            <Icon name="megaphone" size={44} color={C.cyan} />
            <div style={{fontFamily: FONT_MONO, fontSize: 34, color: C.cyan, letterSpacing: '0.12em'}}>META ADS · TARGETING</div>
          </div>
          {rows.map((r, i) => {
            const ri = sp(f, fps, B.panelRows[i], 15);
            return (
              <div key={i} style={{position: 'absolute', left: 36, top: 100 + i * 82, display: 'flex', alignItems: 'center', gap: 26, opacity: ri, transform: `translateX(${(1 - ri) * -80}px)`}}>
                <div style={{width: 220, fontFamily: FONT_UI, fontWeight: 800, fontSize: 36, color: C.white}}>{r.k}</div>
                <div style={{color: C.cyan, fontSize: 34, fontFamily: FONT_MONO}}>▸</div>
                {r.v}
              </div>
            );
          })}
        </div>
      </div>
      <div style={{position: 'absolute', left: 720, top: 470, transform: `scale(${sel}) rotate(${(1 - sel) * -30}deg)`, opacity: sel}}>
        <Chip color={C.lime} size={40} style={{background: `linear-gradient(180deg, ${C.lime}, #6fbf20)`, color: '#0b1a00'}}>
          <Icon name="check" size={40} color="#0b1a00" /> SELECT
        </Chip>
      </div>
    </Stage>
  );
};

// More filters != better, then the actual customer persona
const Filters: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.filters[0], B.filters[1], 0.4, 0.3);
  const names = ['Age', 'Gender', 'Income', 'Hobbies', 'Device', 'Job', 'Language', 'Behaviour'];
  const cross = sp(f, fps, B.filterCross, 12);
  return (
    <Stage o={o}>
      <div style={{position: 'absolute', left: 60, top: 220}}>
        <Icon name="filter" size={120} color={C.violet} />
      </div>
      <div style={{position: 'absolute', left: 200, top: 210, width: 840, display: 'flex', flexWrap: 'wrap', gap: 12}}>
        {names.map((n, i) => {
          const si = sp(f, fps, B.filterChips + i * 0.1, 16);
          return (
            <div key={n} style={{opacity: si, transform: `translateY(${(1 - si) * -80}px) rotate(${(random(`r${i}`) - 0.5) * 10}deg)`}}>
              <Chip color={C.violet} size={28}>
                + {n}
              </Chip>
            </div>
          );
        })}
      </div>
      <div style={{...center(420), opacity: cross, transform: `scale(${0.6 + 0.4 * cross})`}}>
        <Text3D size={84} side="#5a1020" color="#FF6B8A">
          MORE FILTERS ≠ BETTER
        </Text3D>
      </div>
    </Stage>
  );
};

const Actual: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.actual[0], B.actual[1], 0.4, 0.3);
  const s = sp(f, fps, B.actual[0] + 0.05, 14);
  const k2 = sp(f, fps, B.actualCheck, 14);
  return (
    <Stage o={o}>
      <div style={{position: 'absolute', left: 80, top: 215, transform: `rotateY(${interpolate(s, [0, 1], [-90, -12])}deg)`, opacity: s}}>
        <Glass style={{position: 'relative', width: 330, height: 330, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 10}} glow={C.lime}>
          <div style={{width: 150, height: 150, borderRadius: '50%', border: `4px solid ${C.lime}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 30px ${C.lime}88`, background: `${C.lime}18`}}>
            <Icon name="user" size={100} color={C.lime} />
          </div>
          <div style={{fontFamily: FONT_MONO, fontSize: 26, color: C.lime, letterSpacing: '0.12em'}}>REAL BUYER</div>
          <div style={{display: 'flex', gap: 8}}>
            {['bag', 'pin', 'heart'].map((i) => (
              <Icon key={i} name={i} size={36} color="#dfe6ff" />
            ))}
          </div>
        </Glass>
      </div>
      <div style={{position: 'absolute', left: 450, top: 240}}>
        {['KNOW YOUR', 'ACTUAL', 'CUSTOMERS'].map((w, i) => {
          const si = sp(f, fps, B.actualWords[i], 14);
          return (
            <div key={w} style={{opacity: si, transform: `translateX(${(1 - si) * 200}px)`, marginBottom: 8}}>
              <Text3D size={i === 0 ? 62 : 86} side={i === 1 ? '#2a5a10' : '#1b2a7a'} color={i === 1 ? C.lime : C.white} depth={12}>
                {w}
              </Text3D>
            </div>
          );
        })}
      </div>
      <div style={{position: 'absolute', left: 230, top: 150, opacity: k2, transform: `scale(${k2})`}}>
        <Icon name="check" size={90} color={C.lime} stroke={3.4} />
      </div>
    </Stage>
  );
};

// Equation blocks
const Equation: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.equation[0], B.equation[1], 0.35, 0.3);
  const blocks = [
    {l1: 'RIGHT', l2: 'AUDIENCE', c: C.cyan, i: 'target'},
    {l1: 'RIGHT', l2: 'AD', c: C.pink, i: 'ad'},
    {l1: 'QUALITY', l2: 'LEADS', c: C.lime, i: 'leads'},
  ];
  return (
    <Stage o={o} rx={8}>
      {blocks.map((b, k) => {
        const s = sp(f, fps, B.eqAt[k], 12);
        if (t < B.eqAt[k] - 0.05) return null;
        const x = 40 + k * 350;
        const big = k === 2;
        return (
          <div key={k} style={{position: 'absolute', left: x, top: 260, width: 300, height: 260, transform: `translateZ(${(1 - s) * -500 + (big ? 50 : 0)}px) rotateX(${(1 - s) * -90}deg) rotateY(${Math.sin(t + k) * 6}deg)`, opacity: s}}>
            <Glass style={{inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6, border: `3px solid ${b.c}`}} glow={b.c}>
              <Icon name={b.i} size={64} color={b.c} />
              <div style={{fontFamily: FONT_DISPLAY, fontSize: 44, color: '#dfe6ff', letterSpacing: '0.06em'}}>{b.l1}</div>
              <div style={{fontFamily: FONT_DISPLAY, fontSize: 56, color: b.c, letterSpacing: '0.04em', textShadow: '0 4px 0 rgba(0,0,0,0.5)'}}>{b.l2}</div>
            </Glass>
          </div>
        );
      })}
      {[0, 1].map((k) => {
        const s = sp(f, fps, B.eqOps[k], 12);
        return t > B.eqOps[k] - 0.05 ? (
          <div key={'op' + k} style={{position: 'absolute', left: 340 + k * 350 - 4, top: 350, opacity: s, transform: `scale(${s})`}}>
            <Text3D size={80} color={C.gold} side="#6a4a00" depth={8}>
              {k ? '=' : '+'}
            </Text3D>
          </div>
        ) : null;
      })}
      <div style={{...center(196), opacity: ramp(t, B.eqBest, 0.4)}}>
        <div style={{fontFamily: FONT_MONO, fontSize: 30, color: C.lime, letterSpacing: '0.2em'}}>BEST RESULTS ↑</div>
      </div>
    </Stage>
  );
};

const How: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.how[0] + 0.3, B.how[1], 0.45, 0.3);
  const s = sp(f, fps, B.how[0] + 0.5, 13);
  return (
    <Stage o={o}>
      <div style={{...center(200), transform: `scale(${s}) rotateX(${(1 - s) * 60}deg)`}}>
        <Glass style={{position: 'relative', padding: '16px 34px', display: 'flex', alignItems: 'center', gap: 18}} glow={C.violet}>
          <Icon name="target" size={70} color={C.cyan} />
          <Text3D size={70} side="#26208a" depth={10}>
            HOW TO <span style={{color: C.cyan}}>SELECT?</span>
          </Text3D>
        </Glass>
      </div>
    </Stage>
  );
};

// CTA: comment AUDIENCE + follow
const CTA: React.FC = () => {
  const {t, f, fps} = useT();
  const o = vis(t, B.cta[0], B.cta[1] + 1, 0.4, 0.3);
  const s = sp(f, fps, B.cta[0], 14);
  const word = 'AUDIENCE';
  const n = Math.floor(interpolate(t, [B.typeAt, B.typeEnd], [0, word.length], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const caret = Math.floor(t * 3) % 2 === 0;
  const fol = sp(f, fps, B.followAt, 12);
  const click = interpolate(t, [B.followAt + 0.9, B.followAt + 1.05, B.followAt + 1.25], [1, 0.9, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const followed = t > B.followAt + 1.0;
  return (
    <Stage o={o}>
      <div style={{position: 'absolute', left: 90, top: 220, width: 900, transform: `translateY(${(1 - s) * -120}px) rotateX(${(1 - s) * 60}deg)`, opacity: s}}>
        <Glass style={{position: 'relative', height: 150, display: 'flex', alignItems: 'center', gap: 22, padding: '0 30px'}} glow={C.cyan} radius={30}>
          <Icon name="chat" size={64} color={C.cyan} />
          <div style={{flex: 1, height: 92, borderRadius: 46, background: 'rgba(5,8,30,0.55)', border: '2px solid rgba(255,255,255,0.2)', display: 'flex', alignItems: 'center', padding: '0 30px', fontFamily: FONT_DISPLAY, fontSize: 64, color: C.white, letterSpacing: '0.08em'}}>
            {word.slice(0, n)}
            <span style={{opacity: caret ? 1 : 0, color: C.cyan}}>|</span>
          </div>
          <div style={{width: 92, height: 92, borderRadius: 46, background: n >= word.length ? `linear-gradient(135deg, ${C.cyan}, ${C.violet})` : '#2a3270', display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
            <Icon name="play" size={44} color="#fff" />
          </div>
        </Glass>
      </div>
      <div style={{position: 'absolute', left: 0, width: 1080, top: 410, display: 'flex', justifyContent: 'center', opacity: fol, transform: `translateY(${(1 - fol) * 60}px) scale(${click})`}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 20, padding: '16px 34px', borderRadius: 26, background: followed ? 'rgba(255,255,255,0.16)' : `linear-gradient(90deg, ${C.violet}, ${C.pink})`, border: '2px solid rgba(255,255,255,0.35)', boxShadow: `0 20px 40px rgba(0,0,0,0.5), 0 0 30px ${C.pink}66`}}>
          <Icon name={followed ? 'check' : 'plus'} size={50} color="#fff" stroke={3} />
          <div style={{fontFamily: FONT_UI, fontWeight: 900, fontSize: 52, color: '#fff'}}>{followed ? 'Following' : 'Follow'} @jyo.analytics</div>
        </div>
      </div>
      <div style={{...center(530), opacity: fol}}>
        <div style={{fontFamily: FONT_UI, fontWeight: 800, fontSize: 34, color: '#dfe6ff', letterSpacing: '0.02em'}}>
          for practical <span style={{color: C.cyan}}>Digital Marketing</span> tips!
        </div>
      </div>
    </Stage>
  );
};

export const Scenes: React.FC = () => (
  <>
    <Hook />
    <Reveal />
    <Everyone />
    <Target />
    <City />
    <Who />
    <Traits />
    <Panel />
    <Filters />
    <Actual />
    <Equation />
    <How />
    <CTA />
  </>
);
