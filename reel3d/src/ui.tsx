import React from 'react';
import {interpolate, Easing, useCurrentFrame, useVideoConfig, spring} from 'remotion';

export const C = {
  bg0: '#050816',
  bg1: '#0b1240',
  cyan: '#38E1FF',
  violet: '#8B5CFF',
  pink: '#FF4FD8',
  gold: '#FFC845',
  lime: '#B8FF5C',
  white: '#F4F7FF',
  glass: 'rgba(120,150,255,0.10)',
  glassEdge: 'rgba(170,200,255,0.35)',
};

export const FONT_TE = 'NotoTe, sans-serif';
export const FONT_DISPLAY = 'Anton, Impact, sans-serif';
export const FONT_UI = 'Montserrat, Inter, sans-serif';
export const FONT_MONO = 'SpaceMono, monospace';

export const useT = () => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return {f, fps, t: f / fps};
};

const ease = Easing.out(Easing.cubic);
export const ramp = (t: number, a: number, d = 0.45) =>
  interpolate(t, [a, a + d], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
export const rampOut = (t: number, b: number, d = 0.3) =>
  interpolate(t, [b - d, b], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.in(Easing.cubic)});
export const vis = (t: number, a: number, b: number, din = 0.45, dout = 0.3) => Math.min(ramp(t, a, din), rampOut(t, b, dout));
export const sp = (frame: number, fps: number, atSec: number, damping = 14) =>
  spring({frame: frame - atSec * fps, fps, config: {damping, mass: 0.8, stiffness: 120}});

// Extruded 3D text: stacked shadows give depth, a soft drop shadow grounds it, optional reflection.
export const Text3D: React.FC<{
  children: React.ReactNode;
  size: number;
  color?: string;
  side?: string;
  depth?: number;
  font?: string;
  reflect?: boolean;
  style?: React.CSSProperties;
  ls?: number;
}> = ({children, size, color = C.white, side = '#1b2a7a', depth = 12, font = FONT_DISPLAY, reflect = false, style, ls = 0.02}) => {
  const shadows: string[] = [];
  for (let i = 1; i <= depth; i++) shadows.push(`${i * 0.6}px ${i}px 0 ${side}`);
  shadows.push(`${depth * 0.8}px ${depth * 1.6}px ${depth * 1.6}px rgba(0,0,0,0.55)`);
  const base: React.CSSProperties = {
    fontFamily: font,
    fontSize: size,
    lineHeight: 1.0,
    color,
    letterSpacing: `${ls}em`,
    textTransform: 'uppercase',
    whiteSpace: 'nowrap',
  };
  return (
    <div style={{position: 'relative', display: 'inline-block', ...style}}>
      <div style={{...base, textShadow: shadows.join(',')}}>{children}</div>
      {reflect ? (
        <div
          style={{
            ...base,
            position: 'absolute',
            left: 0,
            top: '100%',
            transform: 'scaleY(-1)',
            opacity: 0.22,
            marginTop: depth * 1.2,
            WebkitMaskImage: 'linear-gradient(to top, rgba(0,0,0,0.9), transparent 65%)',
            maskImage: 'linear-gradient(to top, rgba(0,0,0,0.9), transparent 65%)',
          }}
        >
          {children}
        </div>
      ) : null}
    </div>
  );
};

// Glass panel with highlight edge, inner gradient and grounded shadow.
export const Glass: React.FC<{style?: React.CSSProperties; children?: React.ReactNode; glow?: string; radius?: number}> = ({
  style,
  children,
  glow = C.cyan,
  radius = 28,
}) => (
  <div
    style={{
      position: 'absolute',
      borderRadius: radius,
      background: 'linear-gradient(150deg, rgba(150,180,255,0.20) 0%, rgba(60,80,200,0.10) 45%, rgba(20,20,60,0.35) 100%)',
      border: `2px solid ${C.glassEdge}`,
      boxShadow: `0 30px 60px rgba(0,0,0,0.55), 0 0 40px ${glow}33, inset 0 2px 0 rgba(255,255,255,0.35), inset 0 -20px 40px rgba(0,0,0,0.25)`,
      backdropFilter: 'blur(14px)',
      WebkitBackdropFilter: 'blur(14px)',
      overflow: 'hidden',
      ...style,
    }}
  >
    <div
      style={{
        position: 'absolute',
        inset: 0,
        background: 'linear-gradient(115deg, rgba(255,255,255,0.18) 0%, rgba(255,255,255,0) 35%)',
        pointerEvents: 'none',
      }}
    />
    {children}
  </div>
);

// Simple stroke icons
export const Icon: React.FC<{name: string; size?: number; color?: string; stroke?: number}> = ({name, size = 64, color = C.white, stroke = 2.4}) => {
  const p = {fill: 'none', stroke: color, strokeWidth: stroke, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
  const paths: Record<string, React.ReactNode> = {
    user: (
      <>
        <circle cx="12" cy="8" r="4" {...p} />
        <path d="M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7" {...p} />
      </>
    ),
    store: (
      <>
        <path d="M3 9l2-5h14l2 5" {...p} />
        <path d="M3 9h18v2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0z" {...p} />
        <path d="M5 13v8h14v-8M10 21v-5h4v5" {...p} />
      </>
    ),
    hanger: (
      <>
        <path d="M12 7a2 2 0 1 1 2-2" {...p} />
        <path d="M12 7v2L3 16h18l-9-7" {...p} />
      </>
    ),
    target: (
      <>
        <circle cx="12" cy="12" r="9" {...p} />
        <circle cx="12" cy="12" r="5" {...p} />
        <circle cx="12" cy="12" r="1.5" {...p} fill={color} />
      </>
    ),
    megaphone: (
      <>
        <path d="M3 10v4h4l8 5V5L7 10z" {...p} />
        <path d="M18 9a4 4 0 0 1 0 6" {...p} />
      </>
    ),
    rupee: (
      <>
        <path d="M7 4h10M7 8h10M7 4c6 0 6 8 0 8h-1l8 8" {...p} />
      </>
    ),
    pin: (
      <>
        <path d="M12 22s7-7 7-12a7 7 0 0 0-14 0c0 5 7 12 7 12z" {...p} />
        <circle cx="12" cy="10" r="2.6" {...p} />
      </>
    ),
    bag: (
      <>
        <path d="M5 8h14l-1 13H6z" {...p} />
        <path d="M9 8V6a3 3 0 0 1 6 0v2" {...p} />
      </>
    ),
    filter: <path d="M3 4h18l-7 8v7l-4 2v-9z" {...p} />,
    check: <path d="M4 12l5 5L20 6" {...p} />,
    x: <path d="M5 5l14 14M19 5L5 19" {...p} />,
    chart: (
      <>
        <path d="M4 20V4M4 20h16" {...p} />
        <path d="M7 16l4-5 3 3 5-7" {...p} />
      </>
    ),
    db: (
      <>
        <ellipse cx="12" cy="5" rx="8" ry="3" {...p} />
        <path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3" {...p} />
      </>
    ),
    bulb: (
      <>
        <path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z" {...p} />
      </>
    ),
    chat: <path d="M4 5h16v11H9l-5 4z" {...p} />,
    heart: <path d="M12 20s-8-5-8-11a4.5 4.5 0 0 1 8-2.8A4.5 4.5 0 0 1 20 9c0 6-8 11-8 11z" {...p} />,
    play: <path d="M8 5l11 7-11 7z" {...p} />,
    plus: <path d="M12 5v14M5 12h14" {...p} />,
    ad: (
      <>
        <rect x="3" y="5" width="18" height="14" rx="2" {...p} />
        <path d="M7 15l2.5-6 2.5 6M7.8 13h3.4M14 9v6h1.5a3 3 0 0 0 0-6z" {...p} />
      </>
    ),
    leads: (
      <>
        <circle cx="9" cy="8" r="3.2" {...p} />
        <path d="M3 20c0-3.5 2.7-6 6-6s6 2.5 6 6" {...p} />
        <path d="M17 7v6M14 10h6" {...p} />
      </>
    ),
  };
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" style={{display: 'block', filter: `drop-shadow(0 0 8px ${color}88)`}}>
      {paths[name]}
    </svg>
  );
};

// 3D glass cube built from 6 faces
export const Cube: React.FC<{size: number; rx: number; ry: number; color?: string; style?: React.CSSProperties}> = ({size, rx, ry, color = C.cyan, style}) => {
  const h = size / 2;
  const face = (tr: string, k: number): React.CSSProperties => ({
    position: 'absolute',
    width: size,
    height: size,
    transform: tr,
    background: `linear-gradient(135deg, ${color}${k > 0.5 ? '55' : '22'}, rgba(20,20,80,0.25))`,
    border: `1.5px solid ${color}aa`,
    boxShadow: `inset 0 0 ${size / 4}px ${color}55`,
  });
  return (
    <div style={{position: 'absolute', width: size, height: size, transformStyle: 'preserve-3d', transform: `rotateX(${rx}deg) rotateY(${ry}deg)`, ...style}}>
      <div style={face(`translateZ(${h}px)`, 1)} />
      <div style={face(`rotateY(180deg) translateZ(${h}px)`, 0.3)} />
      <div style={face(`rotateY(90deg) translateZ(${h}px)`, 0.7)} />
      <div style={face(`rotateY(-90deg) translateZ(${h}px)`, 0.4)} />
      <div style={face(`rotateX(90deg) translateZ(${h}px)`, 0.9)} />
      <div style={face(`rotateX(-90deg) translateZ(${h}px)`, 0.2)} />
    </div>
  );
};

// Chip / pill label
export const Chip: React.FC<{children: React.ReactNode; color?: string; size?: number; style?: React.CSSProperties}> = ({children, color = C.cyan, size = 30, style}) => (
  <div
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      gap: 10,
      padding: `${size * 0.35}px ${size * 0.7}px`,
      borderRadius: 999,
      border: `2px solid ${color}`,
      background: `linear-gradient(180deg, ${color}33, ${color}12)`,
      color: C.white,
      fontFamily: FONT_UI,
      fontWeight: 800,
      fontSize: size,
      letterSpacing: '0.04em',
      boxShadow: `0 10px 24px rgba(0,0,0,0.45), 0 0 18px ${color}55`,
      whiteSpace: 'nowrap',
      ...style,
    }}
  >
    {children}
  </div>
);
