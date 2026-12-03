import React from 'react';
import {AbsoluteFill, Freeze, OffthreadVideo, staticFile} from 'remotion';
import {World, FrontFloaters} from './world';
import {C, Glass, Icon, Text3D, FONT_UI, FONT_DISPLAY} from './ui';

const fontCss = `
@font-face{font-family:'NotoTe';src:url('${staticFile('noto-sans-telugu-telugu-800-normal.woff2')}') format('woff2');font-weight:800;}
@font-face{font-family:'Anton';src:url('${staticFile('Anton-Regular.ttf')}');}
@font-face{font-family:'Montserrat';src:url('${staticFile('Montserrat.ttf')}');font-weight:100 900;}
`;
const FACE_FRAME = 1408; // 46.93 s: smiling, eyes open (real, unaltered footage)

// Cover / thumbnail. Key content sits inside the 4:5 profile-grid crop (y 285-1635).
export const Cover: React.FC = () => (
  <AbsoluteFill style={{background: C.bg0}}>
    <style>{fontCss}</style>
    <Freeze frame={150}>
      <World />
    </Freeze>
    <Freeze frame={FACE_FRAME}>
      <AbsoluteFill style={{transform: 'translateY(400px)'}}>
        <OffthreadVideo src={staticFile('person_cut.webm')} transparent muted style={{position: 'absolute', width: 1080, height: 1920, filter: 'drop-shadow(0 0 18px rgba(120,170,255,0.6))'}} />
        <OffthreadVideo src={staticFile('person_cut.webm')} muted style={{position: 'absolute', width: 1080, height: 1920, WebkitMaskImage: 'linear-gradient(to bottom, transparent 1120px, black 1260px)', maskImage: 'linear-gradient(to bottom, transparent 1120px, black 1260px)'}} />
      </AbsoluteFill>
    </Freeze>
    <Freeze frame={30}>
      <FrontFloaters />
    </Freeze>
    {/* dark scrim behind the title zone */}
    <div style={{position: 'absolute', left: -200, top: 160, width: 1480, height: 640, background: 'radial-gradient(closest-side, rgba(4,6,20,0.92), rgba(4,6,20,0.65) 60%, rgba(4,6,20,0))'}} />
    {/* hook in Telugu */}
    <div style={{position: 'absolute', left: 0, width: 1080, top: 300, display: 'flex', justifyContent: 'center', gap: 22, perspective: 1200}}>
      <div style={{transform: 'rotateX(10deg) rotateY(-6deg)', display: 'flex', gap: 22}}>
        <Text3D size={118} side="#0a3a66" depth={16} color={C.cyan} font="NotoTe, Anton" ls={0}>Ads కి</Text3D>
        <Text3D size={118} side="#6a4a00" depth={16} color={C.gold} font="NotoTe, Anton" ls={0}>డబ్బులు</Text3D>
      </div>
    </div>
    <div style={{position: 'absolute', left: 0, width: 1080, top: 460, display: 'flex', justifyContent: 'center', perspective: 1200}}>
      <div style={{transform: 'rotateX(10deg) rotateY(6deg)'}}>
        <Text3D size={112} side="#6a1556" depth={16} color={C.pink} font="NotoTe, Anton" ls={0}>పోతున్నాయా?</Text3D>
      </div>
    </div>
    {/* topic title over the chest, below the chin */}
    <div style={{position: 'absolute', left: 0, width: 1080, top: 1345, display: 'flex', justifyContent: 'center'}}>
      <Glass style={{position: 'relative', padding: '22px 40px', display: 'flex', alignItems: 'center', gap: 22}} glow={C.cyan} radius={30}>
        <Icon name="target" size={92} color={C.cyan} stroke={2.6} />
        <div>
          <Text3D size={96} side="#1b2a7a" depth={12}>TARGET <span style={{color: C.cyan}}>AUDIENCE</span></Text3D>
          <div style={{fontFamily: 'Montserrat, NotoTe', fontWeight: 800, fontSize: 34, color: '#dfe6ff', marginTop: 18, letterSpacing: '0.04em'}}>Meta Ads · సరైన Customers ఎలా?</div>
        </div>
      </Glass>
    </div>
    <div style={{position: 'absolute', left: 0, width: 1080, top: 1540, display: 'flex', justifyContent: 'center'}}>
      <div style={{fontFamily: FONT_DISPLAY, fontSize: 34, letterSpacing: '0.2em', color: '#b9c6ff'}}>@JYO.ANALYTICS</div>
    </div>
  </AbsoluteFill>
);
