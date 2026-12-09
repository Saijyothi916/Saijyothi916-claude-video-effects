import React from "react";
import { AbsoluteFill, OffthreadVideo, continueRender, delayRender, staticFile } from "remotion";

const INTER = "InterThumb";
const MONO = "JBMonoThumb";
if (typeof document !== "undefined") {
  const h = delayRender("thumb-fonts");
  const faces = [
    new FontFace(INTER, `url(${staticFile("fonts/Inter.ttf")})`, { weight: "100 900" }),
    new FontFace(MONO, `url(${staticFile("fonts/JetBrainsMono.woff2")})`, { weight: "100 800" }),
  ];
  Promise.all(faces.map((f) => f.load().then((ff) => (document.fonts as unknown as { add: (f: FontFace) => void }).add(ff))))
    .then(() => continueRender(h))
    .catch(() => continueRender(h));
}

const C = { ink: "#0B1020", panel: "#161A26", grid: "#2A3042", text: "#E8ECF4", accent: "#FFD43B", left: "#38BDF8", right: "#C084FC", nul: "#F87171" };
const COVER_T = 27.0; // eyes open, mouth at rest
const Z = 1.15, CX = 540, CY = 960 / 1.15;

const Venn: React.FC<{ kind: "left" | "right"; size: number }> = ({ kind, size }) => {
  const r = size * 0.42, w = size * 1.7, id = `t${kind}`;
  return (
    <svg width={w} height={size} viewBox={`0 0 ${w} ${size}`}>
      <defs><clipPath id={id}><circle cx={r + 2} cy={size / 2} r={r} /></clipPath></defs>
      <circle cx={r + 2} cy={size / 2} r={r} fill={kind === "left" ? C.left : "none"} stroke={C.left} strokeWidth={4} />
      <circle cx={w - r - 2} cy={size / 2} r={r} fill={kind === "right" ? C.right : "none"} stroke={C.right} strokeWidth={4} />
      <circle cx={w - r - 2} cy={size / 2} r={r} fill={C.accent} clipPath={`url(#${id})`} />
    </svg>
  );
};

const Card: React.FC<{ kind: "left" | "right" }> = ({ kind }) => {
  const col = kind === "left" ? C.left : C.right;
  return (
    <div style={{ width: 430, background: "rgba(22,26,38,0.92)", border: `3px solid ${col}`, borderRadius: 22, padding: "22px 20px", display: "flex", flexDirection: "column", alignItems: "center", gap: 12 }}>
      <Venn kind={kind} size={92} />
      <div style={{ fontFamily: MONO, fontWeight: 800, fontSize: 50, color: col }}>{kind.toUpperCase()} JOIN</div>
      <div style={{ fontFamily: INTER, fontWeight: 800, fontSize: 30, color: C.text }}>
        ALL <span style={{ color: col }}>{kind}</span> rows
      </div>
    </div>
  );
};

export const ReelSqlThumb: React.FC = () => (
  <AbsoluteFill style={{ background: C.ink }}>
    <AbsoluteFill style={{ transformOrigin: "0 0", transform: `translate(${540 - CX * Z}px, ${960 - CY * Z}px) scale(${Z})` }}>
      <OffthreadVideo src={staticFile("sql-joins/final.mp4")} startFrom={Math.round(COVER_T * 30)} style={{ width: 1080, height: 1920 }} muted />
    </AbsoluteFill>
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(5,8,18,0.85) 0%, rgba(5,8,18,0.35) 26%, rgba(5,8,18,0) 34%, rgba(5,8,18,0) 58%, rgba(5,8,18,0.75) 82%, rgba(5,8,18,0.9) 100%)" }} />

    {/* title above the head */}
    <div style={{ position: "absolute", top: 254, left: 50, right: 50, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ fontFamily: INTER, fontWeight: 800, fontSize: 34, letterSpacing: "0.2em", color: C.ink, background: C.accent, padding: "8px 20px", borderRadius: 8 }}>
        SQL JOINS · TELUGU LO
      </div>
      <div style={{ marginTop: 14, fontFamily: INTER, fontWeight: 900, fontSize: 98, lineHeight: 1.0, color: "#fff", textAlign: "center", letterSpacing: "-0.02em" }}>
        <span style={{ color: C.left }}>LEFT</span> vs <span style={{ color: C.right }}>RIGHT</span>
        <br />
        <span style={{ color: C.accent }}>JOIN</span>
      </div>
    </div>

    {/* cards on the chest */}
    <div style={{ position: "absolute", top: 1190, left: 0, right: 0, display: "flex", justifyContent: "center", gap: 36 }}>
      <Card kind="left" />
      <Card kind="right" />
    </div>
    <div style={{ position: "absolute", top: 1470, left: 0, right: 0, display: "flex", justifyContent: "center" }}>
      <div style={{ fontFamily: INTER, fontWeight: 800, fontSize: 40, color: C.text, background: "rgba(11,16,32,0.8)", padding: "10px 24px", borderRadius: 14 }}>
        No match? → <span style={{ fontFamily: MONO, color: C.nul, fontStyle: "italic" }}>NULL</span>
      </div>
    </div>
  </AbsoluteFill>
);
