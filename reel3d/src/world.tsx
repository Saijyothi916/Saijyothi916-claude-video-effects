import React from 'react';
import {AbsoluteFill, Img, interpolate, Easing, staticFile, random} from 'remotion';
import {C, FONT_UI, FONT_DISPLAY, Glass, Icon, Cube, useT, sp, ramp, rampOut} from './ui';
import {B} from './data';

// Camera: world offset (px) and tilt. At 5.0 s a crane-down move reveals the profile wall.
export const useCam = () => {
  const {t, f, fps} = useT();
  const crane = interpolate(t, [4.95, 6.2], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  const sway = Math.sin(t * 0.35) * 1;
  // world rises as the camera cranes down (wall starts above frame, ends behind the subject)
  const worldY = interpolate(crane, [0, 1], [-520, 0]);
  const tilt = interpolate(crane, [0, 1], [18, 0]);
  return {t, f, fps, crane, worldY, tilt, sway};
};

const Particles: React.FC<{t: number}> = ({t}) => {
  const items = new Array(46).fill(0).map((_, i) => {
    const x = random(`px${i}`) * 1080;
    const speed = 10 + random(`ps${i}`) * 30;
    const y = (random(`py${i}`) * 2200 - t * speed) % 2200;
    const yy = y < 0 ? y + 2200 : y;
    const s = 2 + random(`pz${i}`) * 6;
    const col = [C.cyan, C.violet, C.pink, '#ffffff'][i % 4];
    return <div key={i} style={{position: 'absolute', left: x, top: yy - 150, width: s, height: s, borderRadius: 99, background: col, opacity: 0.25 + random(`po${i}`) * 0.5, boxShadow: `0 0 ${s * 3}px ${col}`}} />;
  });
  return <>{items}</>;
};

// Floating geometry around the subject
const Floaters: React.FC<{t: number}> = ({t}) => {
  const bob = (k: number) => Math.sin(t * 0.9 + k) * 14;
  return (
    <>
      <div style={{position: 'absolute', left: 58, top: 760 + bob(0), perspective: 800}}>
        <Cube size={70} rx={t * 22} ry={t * 31} color={C.cyan} />
      </div>
      <div style={{position: 'absolute', left: 900, top: 690 + bob(2), perspective: 800}}>
        <Cube size={52} rx={-t * 26} ry={t * 18} color={C.violet} />
      </div>
      <div style={{position: 'absolute', left: 860, top: 1080 + bob(4), perspective: 800}}>
        <Cube size={38} rx={t * 35} ry={-t * 20} color={C.pink} />
      </div>
      {/* glowing orbit rings */}
      <div
        style={{
          position: 'absolute',
          left: 70,
          top: 1040 + bob(1),
          width: 120,
          height: 120,
          borderRadius: '50%',
          border: `4px solid ${C.violet}`,
          boxShadow: `0 0 24px ${C.violet}`,
          transform: `perspective(600px) rotateX(${65}deg) rotateZ(${t * 50}deg)`,
          opacity: 0.8,
        }}
      />
      {/* sphere */}
      <div
        style={{
          position: 'absolute',
          left: 930,
          top: 470 + bob(3),
          width: 70,
          height: 70,
          borderRadius: '50%',
          background: `radial-gradient(circle at 30% 30%, #ffffff, ${C.cyan} 30%, #0b2a6a 75%)`,
          boxShadow: `0 20px 30px rgba(0,0,0,0.5), 0 0 30px ${C.cyan}66`,
        }}
      />
    </>
  );
};

const Floor: React.FC<{t: number; y: number}> = ({t, y}) => (
  <div style={{position: 'absolute', left: -1000, top: 1180 + y, width: 3080, height: 1800, perspective: 700, perspectiveOrigin: '50% 0%'}}>
    <div
      style={{
        position: 'absolute',
        inset: 0,
        transform: 'rotateX(72deg)',
        transformOrigin: '50% 0%',
        backgroundImage: `linear-gradient(${C.cyan}55 2px, transparent 2px), linear-gradient(90deg, ${C.cyan}55 2px, transparent 2px)`,
        backgroundSize: '110px 110px',
        backgroundPosition: `0px ${(t * 60) % 110}px`,
        WebkitMaskImage: 'linear-gradient(to bottom, rgba(0,0,0,0.0), rgba(0,0,0,1) 25%, rgba(0,0,0,0.0) 90%)',
        maskImage: 'linear-gradient(to bottom, rgba(0,0,0,0.0), rgba(0,0,0,1) 25%, rgba(0,0,0,0.0) 90%)',
      }}
    />
  </div>
);

// The large 3D social profile wall behind the subject
export const ProfileWall: React.FC = () => {
  const {t, worldY, tilt, crane, f, fps} = useCam();
  const end = interpolate(t, [B.how[0], B.how[0] + 0.9], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  const ry = Math.sin(t * 0.25) * 6 * (1 - end);
  const z = interpolate(end, [0, 1], [-260, -60]);
  const glow = 0.5 + 0.5 * Math.sin(t * 2);
  const full = Math.max(interpolate(t, [4.9, 5.6, B.reveal[1] - 0.2, B.reveal[1] + 0.4], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}), interpolate(t, [B.how[0] - 0.3, B.how[0] + 0.3], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}));
  const op = t < 4.9 ? 1 : 0.42 + 0.58 * full;
  const tiles = [
    {i: 'target', c: C.cyan, l: 'TARGETING'},
    {i: 'megaphone', c: C.violet, l: 'AD TIPS'},
    {i: 'ad', c: C.pink, l: 'META ADS'},
    {i: 'store', c: C.lime, l: 'BUSINESS'},
    {i: 'bulb', c: C.gold, l: 'TIPS'},
    {i: 'leads', c: C.cyan, l: 'LEADS'},
  ];
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: 1080, height: 1920, perspective: 1500, perspectiveOrigin: '50% 30%'}}>
      <div
        style={{
          position: 'absolute',
          left: 70,
          top: 150 + worldY * 1.15,
          width: 940,
          height: 1020,
          transformStyle: 'preserve-3d',
          transform: `translateZ(${z}px) rotateX(${tilt * 1.6}deg) rotateY(${ry}deg)`,
          opacity: op,
        }}
      >
        <Glass style={{inset: 0}} radius={44} glow={C.violet}>
          {/* header */}
          <div style={{position: 'absolute', left: 50, top: 46, display: 'flex', alignItems: 'center', gap: 34}}>
            <div style={{width: 170, height: 170, borderRadius: '50%', padding: 7, background: `conic-gradient(from ${t * 60}deg, ${C.pink}, ${C.gold}, ${C.violet}, ${C.cyan}, ${C.pink})`, boxShadow: `0 0 ${30 + glow * 20}px ${C.pink}88`}}>
              <Img src={staticFile('avatar.jpg')} style={{width: 156, height: 156, borderRadius: '50%', objectFit: 'cover', border: '5px solid #0b1240'}} />
            </div>
            <div>
              <div style={{fontFamily: FONT_UI, fontWeight: 900, fontSize: 54, color: C.white, letterSpacing: '0.01em'}}>Jyo.analytics</div>
              <div style={{fontFamily: FONT_UI, fontWeight: 600, fontSize: 28, color: '#b9c6ff', marginTop: 6}}>Practical Digital Marketing Tips</div>
              <div style={{display: 'flex', gap: 12, marginTop: 16}}>
                <div style={{padding: '10px 26px', borderRadius: 14, background: `linear-gradient(90deg, ${C.violet}, ${C.pink})`, fontFamily: FONT_UI, fontWeight: 800, fontSize: 24, color: '#fff'}}>Follow</div>
                <div style={{padding: '10px 26px', borderRadius: 14, background: 'rgba(255,255,255,0.14)', fontFamily: FONT_UI, fontWeight: 800, fontSize: 24, color: '#fff'}}>Message</div>
              </div>
            </div>
          </div>
          {/* category highlights */}
          <div style={{position: 'absolute', left: 50, top: 270, display: 'flex', gap: 26}}>
            {[
              ['megaphone', 'Meta Ads', C.pink],
              ['target', 'Audience', C.cyan],
              ['leads', 'Leads', C.violet],
              ['store', 'Business', C.gold],
            ].map(([ic, lb, col], k) => (
              <div key={k} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8, transform: `translateY(${Math.sin(t * 1.4 + k) * 5}px)`}}>
                <div style={{width: 112, height: 112, borderRadius: '50%', border: `3px solid ${col}`, display: 'flex', alignItems: 'center', justifyContent: 'center', background: `${col}22`, boxShadow: `0 0 20px ${col}55`}}>
                  <Icon name={ic} size={56} color={col} />
                </div>
                <div style={{fontFamily: FONT_UI, fontWeight: 700, fontSize: 22, color: '#dfe6ff'}}>{lb}</div>
              </div>
            ))}
          </div>
          {/* post grid */}
          <div style={{position: 'absolute', left: 40, top: 460, width: 860, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14}}>
            {tiles.map((x, k) => {
              const p = Math.sin(t * 1.2 + k * 0.9) * 0.5 + 0.5;
              return (
                <div
                  key={k}
                  style={{
                    height: 250,
                    borderRadius: 18,
                    background: `linear-gradient(${140 + k * 20}deg, ${x.c}55, #10164a 70%)`,
                    border: `1.5px solid ${x.c}77`,
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    justifyContent: 'center',
                    gap: 12,
                    boxShadow: `inset 0 0 ${20 + p * 20}px ${x.c}44`,
                  }}
                >
                  <Icon name={x.i} size={74} color={x.c} />
                  <div style={{fontFamily: FONT_DISPLAY, fontSize: 30, color: '#e8ecff', letterSpacing: '0.08em'}}>{x.l}</div>
                  <div style={{position: 'absolute'}} />
                </div>
              );
            })}
          </div>
        </Glass>
      </div>
    </div>
  );
};

export const World: React.FC = () => {
  const {t, worldY} = useCam();
  const pulse = 0.5 + 0.5 * Math.sin(t * 1.3);
  return (
    <AbsoluteFill style={{background: `radial-gradient(120% 70% at 50% 25%, ${C.bg1} 0%, ${C.bg0} 70%)`, overflow: 'hidden'}}>
      {/* coloured light blooms */}
      <div style={{position: 'absolute', left: -300, top: 100 + worldY * 0.5, width: 900, height: 900, borderRadius: '50%', background: `radial-gradient(circle, ${C.violet}55, transparent 65%)`}} />
      <div style={{position: 'absolute', left: 500, top: 600 + worldY * 0.5, width: 900, height: 900, borderRadius: '50%', background: `radial-gradient(circle, ${C.cyan}33, transparent 65%)`}} />
      <div style={{position: 'absolute', left: 0, top: worldY * 0.3}}>
        <Particles t={t} />
      </div>
      <Floor t={t} y={worldY * 0.4} />
      <ProfileWall />
      {/* rim light behind the subject */}
      <div style={{position: 'absolute', left: 140, top: 560, width: 800, height: 1100, borderRadius: '50%', background: `radial-gradient(closest-side, rgba(120,170,255,${0.35 + pulse * 0.1}), transparent)`}} />
    </AbsoluteFill>
  );
};

export const FrontFloaters: React.FC = () => {
  const {t, worldY} = useCam();
  return (
    <AbsoluteFill style={{transform: `translateY(${worldY * 0.2}px)`}}>
      <Floaters t={t} />
    </AbsoluteFill>
  );
};
