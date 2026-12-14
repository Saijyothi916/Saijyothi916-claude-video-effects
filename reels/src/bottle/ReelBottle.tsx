import React from "react";
import {
  AbsoluteFill,
  Easing,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  continueRender,
  delayRender,
} from "remotion";
import { WORDS, SEGS } from "./data";

// fonts bundled in public/fonts (variable TTFs): Montserrat for Latin, Noto Sans Telugu for Telugu script
const fontHandle = delayRender("fonts");
Promise.all([
  new FontFace("JyoLatin", `url(${staticFile("fonts/Montserrat.ttf")})`, { weight: "100 900" }).load(),
  new FontFace("JyoTelugu", `url(${staticFile("fonts/NotoSansTelugu.ttf")})`, { weight: "100 900" }).load(),
]).then((fs) => {
  fs.forEach((f) => (document.fonts as unknown as { add: (x: FontFace) => void }).add(f));
  continueRender(fontHandle);
});
const FONT = `JyoLatin, JyoTelugu, sans-serif`;

// ---------- palette (one accent: yellow) ----------
const C = {
  ink: "#0A1630",
  panel: "rgba(9, 20, 44, 0.84)",
  line: "rgba(255,255,255,0.14)",
  white: "#FFFFFF",
  mute: "rgba(255,255,255,0.68)",
  accent: "#FFD23F",
  water: "#3EC6FF",
  ok: "#2BD67B",
  bad: "#FF5A5F",
  ig: "linear-gradient(45deg,#F58529,#DD2A7B,#8134AF,#515BD4)",
};

// ---------- layout (measured: face box y 300–900, x 285–775) ----------
const PANEL = { x: 60, y: 1118, w: 900, h: 372 };
const CAP_Y = 968; // top of the caption line (chin max 902 + 60 margin)

// ---------- helpers ----------
const ease = Easing.out(Easing.cubic);
const ramp = (t: number, at: number, dur = 0.4) =>
  interpolate(t, [at, at + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const pop = (t: number, at: number, dur = 0.35) => {
  // gentle overshoot-free scale-in 0.85 -> 1
  const p = ramp(t, at, dur);
  return { opacity: p, transform: `scale(${0.85 + 0.15 * p})` };
};
const slideUp = (t: number, at: number, dist = 40, dur = 0.4) => {
  const p = ramp(t, at, dur);
  return { opacity: p, transform: `translateY(${(1 - p) * dist}px)` };
};
const wAt = (text: string, n = 1) => {
  // start time of the n-th spoken occurrence of a word (edge punctuation and case ignored)
  const norm = (s: string) => s.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "").toLowerCase();
  let k = 0;
  for (const w of WORDS) if (norm(w.t) === norm(text) && ++k === n) return w.s;
  throw new Error(`word not found: ${text} #${n}`);
};

// ---------- scenes on the timeline (seconds of the finished video) ----------
const SCENES = {
  hook: [0.0, 2.93],
  post: [2.93, 9.1],
  framework: [9.1, 11.77],
  problem: [11.77, 15.5],
  solution: [15.5, 21.53],
  benefits: [21.53, 24.63],
  trust: [24.63, 28.33],
  cta: [28.33, 31.4],
  compare: [31.4, 36.43],
  remarket: [36.43, 40.23],
  ideas: [40.23, 43.7],
  sell: [43.7, 99],
} as const;
type SceneKey = keyof typeof SCENES;

// ---------- small building blocks ----------
const Bottle: React.FC<{ h?: number; cold?: number; warm?: number; layers?: number }> = ({ h = 220, cold = 0, warm = 0, layers = 0 }) => {
  const w = h * 0.36;
  const body = cold > 0 ? "#3EC6FF" : warm > 0 ? "#FF8A3D" : "#3E8BFF";
  return (
    <svg width={w + 40} height={h} viewBox={`-20 0 ${w + 40} ${h}`}>
      <defs>
        <linearGradient id="bg" x1="0" x2="1">
          <stop offset="0" stopColor="#1F4FBF" />
          <stop offset="0.45" stopColor="#4F8DFF" />
          <stop offset="1" stopColor="#163C96" />
        </linearGradient>
      </defs>
      {/* cap */}
      <rect x={w * 0.22} y={0} width={w * 0.56} height={h * 0.1} rx={6} fill="#1B2440" />
      <rect x={w * 0.16} y={h * 0.09} width={w * 0.68} height={h * 0.05} rx={4} fill="#2C3A63" />
      {/* body */}
      <rect x={0} y={h * 0.13} width={w} height={h * 0.87} rx={w * 0.28} fill="url(#bg)" />
      {/* water level glow */}
      <rect x={w * 0.12} y={h * 0.3} width={w * 0.76} height={h * 0.62} rx={w * 0.2} fill={body} opacity={0.35 + 0.35 * Math.max(cold, warm)} />
      {/* insulation layers */}
      {layers > 0 && (
        <rect x={-10 * layers} y={h * 0.13 - 10 * layers} width={w + 20 * layers} height={h * 0.87 + 10 * layers} rx={w * 0.32}
          fill="none" stroke="#9FE3FF" strokeWidth={4} strokeDasharray="10 8" opacity={layers} />
      )}
      {/* label */}
      <rect x={w * 0.1} y={h * 0.48} width={w * 0.8} height={h * 0.16} rx={6} fill="rgba(255,255,255,0.9)" />
      <text x={w / 2} y={h * 0.585} textAnchor="middle" fontFamily={FONT} fontWeight={900} fontSize={h * 0.07} fill={C.ink}>COOL</text>
      {/* shine */}
      <rect x={w * 0.14} y={h * 0.2} width={w * 0.08} height={h * 0.62} rx={4} fill="rgba(255,255,255,0.35)" />
    </svg>
  );
};

const Chip: React.FC<{ n?: string; label: string; t: number; at: number; color?: string }> = ({ n, label, t, at, color = C.accent }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 12, ...slideUp(t, at, 20, 0.3) }}>
    {n && (
      <div style={{ width: 46, height: 46, borderRadius: 23, background: color, color: C.ink, fontWeight: 900, fontSize: 26,
        display: "flex", alignItems: "center", justifyContent: "center" }}>{n}</div>
    )}
    <div style={{ color, fontWeight: 800, fontSize: 26, letterSpacing: "0.2em" }}>{label}</div>
  </div>
);

const Panel: React.FC<{ t: number; scene: SceneKey; children: React.ReactNode; bare?: boolean }> = ({ t, scene, children, bare }) => {
  const [a, b] = SCENES[scene];
  if (t < a - 0.01 || t >= b) return null;
  const pin = ramp(t, a, 0.35);
  const pout = interpolate(t, [b - 0.22, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: PANEL.x, top: PANEL.y, width: PANEL.w, height: PANEL.h,
      opacity: pin * (1 - pout), transform: `translateY(${(1 - pin) * 36 - pout * 24}px)` }}>
      {!bare && (
        <div style={{ position: "absolute", inset: 0, borderRadius: 36, background: C.panel, border: `2px solid ${C.line}`,
          backdropFilter: "blur(14px)", boxShadow: "0 20px 60px rgba(0,0,0,0.35)" }} />
      )}
      <div style={{ position: "absolute", inset: 0, padding: "26px 34px", fontFamily: FONT, color: C.white }}>{children}</div>
    </div>
  );
};

const Check: React.FC<{ p: number; size?: number; color?: string }> = ({ p, size = 40, color = C.ok }) => (
  <svg width={size} height={size} viewBox="0 0 40 40">
    <circle cx={20} cy={20} r={18} fill={color} opacity={Math.min(1, p * 2)} />
    <path d="M11 21 L17.5 27 L29 14" fill="none" stroke="#fff" strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round"
      strokeDasharray={30} strokeDashoffset={30 * (1 - p)} />
  </svg>
);

const Person: React.FC<{ color: string; size?: number }> = ({ color, size = 64 }) => (
  <svg width={size} height={size * 1.25} viewBox="0 0 40 50">
    <circle cx={20} cy={13} r={10} fill={color} />
    <path d="M3 48 C3 32 37 32 37 48 Z" fill={color} />
  </svg>
);

// ---------- scenes ----------
const HookScene: React.FC<{ t: number }> = ({ t }) => {
  const at = wAt("water");
  const bob = Math.sin(t * 3) * 4;
  return (
    <Panel t={t} scene="hook">
      <div style={{ display: "flex", alignItems: "center", gap: 36, height: "100%" }}>
        <div style={{ ...pop(t, at - 0.3, 0.45), transform: `${pop(t, at - 0.3, 0.45).transform} translateY(${bob}px)` }}>
          <Bottle h={300} />
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <Chip label="YOUR PRODUCT" t={t} at={at} />
          <div style={{ fontSize: 62, fontWeight: 900, lineHeight: 1.05, ...slideUp(t, at + 0.15) }}>Water<br />Bottle</div>
          <div style={{ fontSize: 30, color: C.mute, fontWeight: 700, ...slideUp(t, wAt("అమ్ముతున్నారు")) }}>How will you sell it?</div>
        </div>
      </div>
    </Panel>
  );
};

const PostScene: React.FC<{ t: number }> = ({ t }) => {
  const atIg = wAt("Instagram");
  const typed = "Water Bottle Available… Order Now";
  const a = wAt("Water", 2), b = wAt("Now") + 0.35;
  const n = Math.round(interpolate(t, [a, b], [0, typed.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const atCust = wAt("customers");
  const atWhy = wAt("ఎందుకు");
  return (
    <Panel t={t} scene="post">
      <div style={{ display: "flex", gap: 28, height: "100%" }}>
        {/* the boring Instagram post */}
        <div style={{ width: 420, borderRadius: 24, background: "#fff", color: "#111", overflow: "hidden", ...pop(t, atIg, 0.4) }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "12px 16px" }}>
            <div style={{ width: 34, height: 34, borderRadius: 17, background: C.ig }} />
            <div style={{ fontWeight: 800, fontSize: 20 }}>your_shop</div>
            <div style={{ marginLeft: "auto", fontSize: 24 }}>···</div>
          </div>
          <div style={{ height: 170, background: "#EEF2F8", display: "flex", alignItems: "center", justifyContent: "center", gap: 14 }}>
            <Bottle h={140} />
            <div style={{ fontSize: 26, fontWeight: 900, lineHeight: 1.1, width: 200, color: "#1B2440" }}>{typed.slice(0, n)}</div>
          </div>
          <div style={{ padding: "10px 16px", fontSize: 20, fontWeight: 700, display: "flex", gap: 16 }}>
            <span>♡</span><span>💬</span><span style={{ marginLeft: "auto", color: "#888" }}>0 likes</span>
          </div>
        </div>
        {/* customers scroll past */}
        <div style={{ flex: 1, position: "relative" }}>
          {[0, 1, 2].map((i) => {
            const p = ramp(t, atCust + i * 0.18, 0.4);
            const colors = ["#FFB36B", "#7FD1FF", "#C59CFF"];
            return (
              <div key={i} style={{ position: "absolute", left: i * 120, top: 120 + (i % 2) * 30, opacity: p, transform: `translateY(${(1 - p) * 40}px)` }}>
                <Person color={colors[i]} size={90} />
                <div style={{ position: "absolute", top: -54, left: 26, fontSize: 48, fontWeight: 900, color: C.accent,
                  opacity: ramp(t, atWhy + i * 0.12, 0.25), transform: `rotate(${(i - 1) * 12}deg)` }}>?</div>
              </div>
            );
          })}
          <div style={{ position: "absolute", left: 0, top: 18, fontSize: 34, fontWeight: 900, color: C.white, lineHeight: 1.1, ...slideUp(t, atWhy, 24) }}>
            Why should<br />they <span style={{ color: C.accent }}>buy?</span>
          </div>
          <div style={{ position: "absolute", left: 0, bottom: 4, fontSize: 24, fontWeight: 800, color: C.bad, letterSpacing: "0.12em", ...slideUp(t, wAt("కొనాలి"), 16) }}>
            ✕ SCROLLED PAST
          </div>
        </div>
      </div>
    </Panel>
  );
};

const STEPS = ["PROBLEM", "SOLUTION", "BENEFITS", "TRUST", "CTA"];
const FrameworkScene: React.FC<{ t: number }> = ({ t }) => {
  const at = wAt("దానికి");
  return (
    <Panel t={t} scene="framework">
      <div style={{ fontSize: 26, fontWeight: 800, letterSpacing: "0.2em", color: C.accent, ...slideUp(t, at, 16) }}>INSTEAD, CREATE CONTENT LIKE THIS</div>
      <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 20 }}>
        {STEPS.map((s, i) => {
          const p = ramp(t, at + 0.35 + i * 0.32, 0.35);
          return (
            <div key={s} style={{ display: "flex", alignItems: "center", gap: 16, opacity: p, transform: `translateX(${(1 - p) * -40}px)` }}>
              <div style={{ width: 40, height: 40, borderRadius: 20, background: C.accent, color: C.ink, fontWeight: 900, fontSize: 22,
                display: "flex", alignItems: "center", justifyContent: "center" }}>{i + 1}</div>
              <div style={{ fontSize: 30, fontWeight: 900, letterSpacing: "0.06em" }}>{s}</div>
              <div style={{ flex: 1, height: 3, background: C.line, marginLeft: 8 }} />
            </div>
          );
        })}
      </div>
    </Panel>
  );
};

const Thermo: React.FC<{ level: number; color: string; label: string }> = ({ level, color, label }) => (
  <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 8 }}>
    <div style={{ width: 34, height: 180, borderRadius: 17, background: "rgba(255,255,255,0.15)", position: "relative", overflow: "hidden" }}>
      <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: `${level * 100}%`, background: color, borderRadius: 17 }} />
    </div>
    <div style={{ fontSize: 24, fontWeight: 800, color }}>{label}</div>
  </div>
);

const ProblemScene: React.FC<{ t: number }> = ({ t }) => {
  const atOut = wAt("బయటికి");
  const atHot = wAt("చల్లగా");
  const heat = ramp(t, atHot, 1.2);
  return (
    <Panel t={t} scene="problem">
      <Chip n="1" label="PROBLEM" t={t} at={SCENES.problem[0] + 0.05} />
      <div style={{ display: "flex", gap: 26, marginTop: 18, alignItems: "flex-start" }}>
        {/* target audience */}
        <div style={{ width: 380, borderRadius: 22, background: "rgba(255,255,255,0.08)", padding: "16px 20px", ...pop(t, atOut, 0.4) }}>
          <div style={{ fontSize: 22, fontWeight: 800, color: C.mute, letterSpacing: "0.14em" }}>🎯 TARGET AUDIENCE</div>
          {["Office commuters", "Students", "Gym-goers"].map((x, i) => (
            <div key={x} style={{ display: "flex", alignItems: "center", gap: 12, marginTop: 12, ...slideUp(t, atOut + 0.3 + i * 0.22, 14, 0.3) }}>
              <Person color={["#FFB36B", "#7FD1FF", "#C59CFF"][i]} size={30} />
              <div style={{ fontSize: 28, fontWeight: 800 }}>{x}</div>
            </div>
          ))}
        </div>
        {/* pain */}
        <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "space-around", ...pop(t, atOut + 0.6, 0.4) }}>
          <div style={{ position: "relative" }}>
            <div style={{ position: "absolute", top: -30, left: -40, fontSize: 56, transform: `rotate(${t * 40}deg)` }}>☀️</div>
            <Bottle h={190} warm={heat} />
          </div>
          <Thermo level={0.25 + 0.65 * heat} color={heat > 0.5 ? C.bad : C.water} label={heat > 0.5 ? "WARM 🥵" : "COLD"} />
        </div>
      </div>
    </Panel>
  );
};

const SolutionScene: React.FC<{ t: number }> = ({ t }) => {
  const atIns = wAt("insulated");
  const atLong = wAt("ఎక్కువసేపు");
  const atDemo = wAt("demonstrate");
  const layers = ramp(t, atIns, 0.5);
  const sweep = interpolate(t, [atLong, atLong + 2.4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const hours = Math.round(sweep * 12);
  return (
    <Panel t={t} scene="solution">
      <Chip n="2" label="SOLUTION" t={t} at={SCENES.solution[0] + 0.05} />
      <div style={{ display: "flex", alignItems: "center", gap: 30, marginTop: 6 }}>
        <div style={{ position: "relative", ...pop(t, atIns - 0.1, 0.4) }}>
          <Bottle h={240} cold={layers} layers={layers} />
          {[0, 1, 2].map((i) => (
            <div key={i} style={{ position: "absolute", left: [-20, 90, 30][i], top: ((t * 40 + i * 70) % 220), fontSize: 30, opacity: layers * 0.9 }}>❄️</div>
          ))}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 16, flex: 1 }}>
          <div style={{ fontSize: 26, fontWeight: 800, color: C.water, letterSpacing: "0.12em", ...slideUp(t, atIns, 16) }}>INSULATED BOTTLE</div>
          {/* clock */}
          <div style={{ display: "flex", alignItems: "center", gap: 18, ...slideUp(t, atLong, 16) }}>
            <svg width={90} height={90} viewBox="0 0 90 90">
              <circle cx={45} cy={45} r={40} fill="none" stroke="rgba(255,255,255,0.25)" strokeWidth={6} />
              <circle cx={45} cy={45} r={40} fill="none" stroke={C.water} strokeWidth={6} strokeDasharray={251} strokeDashoffset={251 * (1 - sweep)} transform="rotate(-90 45 45)" />
              <line x1={45} y1={45} x2={45 + 28 * Math.sin(sweep * 2 * Math.PI)} y2={45 - 28 * Math.cos(sweep * 2 * Math.PI)} stroke="#fff" strokeWidth={5} strokeLinecap="round" />
            </svg>
            <div>
              <div style={{ fontSize: 40, fontWeight: 900 }}>+{hours} hrs</div>
              <div style={{ fontSize: 26, fontWeight: 800, color: C.water }}>Still cold ❄️</div>
            </div>
          </div>
          {/* positioning */}
          <div style={{ borderRadius: 18, border: `2px solid ${C.accent}`, padding: "10px 16px", ...pop(t, atDemo, 0.4) }}>
            <div style={{ fontSize: 20, fontWeight: 800, color: C.accent, letterSpacing: "0.16em" }}>POSITIONING ▶ DEMO</div>
            <div style={{ fontSize: 28, fontWeight: 900, marginTop: 4 }}>“Cold water, wherever you go”</div>
          </div>
        </div>
      </div>
    </Panel>
  );
};

const BenefitsScene: React.FC<{ t: number }> = ({ t }) => {
  const rows: [string, string, string][] = [
    ["❄️", "Features", "features"],
    ["💧", "Capacity", "capacity"],
    ["🛡️", "Material", "material"],
  ];
  const at0 = SCENES.benefits[0];
  return (
    <Panel t={t} scene="benefits">
      <Chip n="3" label="BENEFITS" t={t} at={at0 + 0.05} />
      <div style={{ display: "flex", gap: 24, marginTop: 14 }}>
        {/* Instagram-style sponsored ad */}
        <div style={{ width: 300, borderRadius: 22, background: "#fff", color: "#111", overflow: "hidden", ...pop(t, at0 + 0.1, 0.4) }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "10px 12px" }}>
            <div style={{ width: 28, height: 28, borderRadius: 14, background: C.ig }} />
            <div style={{ fontSize: 17, fontWeight: 800 }}>your_shop<div style={{ fontSize: 13, color: "#888", fontWeight: 600 }}>Sponsored</div></div>
          </div>
          <div style={{ height: 150, background: "linear-gradient(160deg,#BFE9FF,#E8F7FF)", display: "flex", justifyContent: "center", alignItems: "center" }}>
            <Bottle h={135} cold={1} />
          </div>
          <div style={{ background: "#3E8BFF", color: "#fff", fontWeight: 800, fontSize: 18, padding: "8px 12px", display: "flex" }}>
            Shop now <span style={{ marginLeft: "auto" }}>›</span>
          </div>
        </div>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 14, justifyContent: "center" }}>
          {rows.map(([ic, label, word]) => {
            const at = wAt(word);
            return (
              <div key={label} style={{ display: "flex", alignItems: "center", gap: 14, borderRadius: 18, background: "rgba(255,255,255,0.08)", padding: "12px 16px", ...slideUp(t, at - 0.1, 24, 0.3) }}>
                <div style={{ fontSize: 34 }}>{ic}</div>
                <div style={{ fontSize: 32, fontWeight: 900, flex: 1 }}>{label}</div>
                <Check p={ramp(t, at + 0.15, 0.35)} />
              </div>
            );
          })}
        </div>
      </div>
    </Panel>
  );
};

const Stars: React.FC = () => <span style={{ color: C.accent, letterSpacing: 2 }}>★★★★★</span>;

const TrustScene: React.FC<{ t: number }> = ({ t }) => {
  const atRev = wAt("Customer");
  const atVid = wAt("videos");
  const reviews = [
    ["Priya", "Stays cold all day!"],
    ["Rahul", "Perfect for my office trips"],
  ];
  return (
    <Panel t={t} scene="trust">
      <Chip n="4" label="TRUST" t={t} at={SCENES.trust[0] + 0.05} />
      <div style={{ display: "flex", gap: 22, marginTop: 16 }}>
        <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 14 }}>
          {reviews.map(([n, txt], i) => (
            <div key={n} style={{ borderRadius: 18, background: "#fff", color: "#111", padding: "12px 16px", ...slideUp(t, atRev + 0.1 + i * 0.4, 30, 0.35) }}>
              <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 22, fontWeight: 800 }}>
                <Person color={["#FFB36B", "#7FD1FF"][i]} size={26} /> {n} <span style={{ marginLeft: "auto", fontSize: 22 }}><Stars /></span>
              </div>
              <div style={{ fontSize: 24, fontWeight: 700, marginTop: 4 }}>“{txt}”</div>
            </div>
          ))}
        </div>
        <div style={{ width: 230, height: 250, borderRadius: 20, overflow: "hidden", position: "relative", background: "linear-gradient(160deg,#1E3A78,#0E1E44)", ...pop(t, atVid - 0.3, 0.4) }}>
          <div style={{ position: "absolute", left: 60, top: 20 }}><Bottle h={190} cold={1} /></div>
          <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center" }}>
            <div style={{ width: 72, height: 72, borderRadius: 36, background: "rgba(255,255,255,0.9)", display: "flex", alignItems: "center", justifyContent: "center",
              transform: `scale(${1 + 0.06 * Math.sin(t * 6)})` }}>
              <div style={{ width: 0, height: 0, borderLeft: "26px solid #111", borderTop: "16px solid transparent", borderBottom: "16px solid transparent", marginLeft: 6 }} />
            </div>
          </div>
          <div style={{ position: "absolute", left: 10, bottom: 10, fontSize: 18, fontWeight: 800, background: C.bad, borderRadius: 8, padding: "3px 8px" }}>REAL VIDEO</div>
        </div>
      </div>
    </Panel>
  );
};

const CtaScene: React.FC<{ t: number }> = ({ t }) => {
  const atPrice = wAt("Price");
  const atDm = wAt("DM");
  const atOrder = wAt("చెప్పండి");
  return (
    <Panel t={t} scene="cta">
      <Chip n="5" label="CALL TO ACTION" t={t} at={SCENES.cta[0] + 0.05} />
      <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 16 }}>
        <div style={{ alignSelf: "flex-end", maxWidth: 560, borderRadius: "24px 24px 6px 24px", background: C.ig, padding: "12px 20px", fontSize: 30, fontWeight: 800, ...slideUp(t, atPrice, 24, 0.3) }}>
          💬 “DM us for price &amp; details”
        </div>
        <div style={{ alignSelf: "flex-start", maxWidth: 560, borderRadius: "24px 24px 24px 6px", background: "rgba(255,255,255,0.14)", padding: "12px 20px", fontSize: 28, fontWeight: 700, ...slideUp(t, atDm + 0.2, 24, 0.3) }}>
          Hi! Price please? 🙋‍♀️
        </div>
        {/* purchase notification */}
        <div style={{ display: "flex", alignItems: "center", gap: 14, borderRadius: 20, background: "#fff", color: "#111", padding: "12px 18px", ...slideUp(t, atOrder, 30, 0.35) }}>
          <div style={{ width: 48, height: 48, borderRadius: 12, background: C.ok, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 28 }}>🛒</div>
          <div>
            <div style={{ fontSize: 24, fontWeight: 900 }}>New order received!</div>
            <div style={{ fontSize: 19, color: "#666", fontWeight: 700 }}>1 × Insulated Bottle · just now</div>
          </div>
          <div style={{ marginLeft: "auto" }}><Check p={ramp(t, atOrder + 0.3, 0.35)} size={44} /></div>
        </div>
      </div>
    </Panel>
  );
};

const CompareScene: React.FC<{ t: number }> = ({ t }) => {
  const atL = wAt("కేవలం");
  const atX = wAt("కాదు");
  const atR = wAt("Customer", 2);
  const atS = wAt("solution");
  const strike = ramp(t, atX, 0.3);
  return (
    <Panel t={t} scene="compare">
      <div style={{ display: "flex", gap: 22, height: "100%", alignItems: "stretch" }}>
        <div style={{ flex: 1, borderRadius: 24, background: "rgba(255,90,95,0.14)", border: `2px solid rgba(255,90,95,0.5)`, padding: 20, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, ...pop(t, atL, 0.4) }}>
          <div style={{ opacity: 1 - 0.5 * strike }}><Bottle h={150} /></div>
          <div style={{ fontSize: 32, fontWeight: 900, position: "relative" }}>
            Selling a bottle
            <div style={{ position: "absolute", left: -6, right: -6, top: "52%", height: 6, background: C.bad, transformOrigin: "left", transform: `scaleX(${strike})` }} />
          </div>
          <div style={{ fontSize: 50, color: C.bad, opacity: strike }}>✕</div>
        </div>
        <div style={{ flex: 1, borderRadius: 24, background: "rgba(43,214,123,0.14)", border: `2px solid rgba(43,214,123,0.55)`, padding: 20, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, ...pop(t, atR, 0.4) }}>
          <div style={{ fontSize: 26, fontWeight: 800, color: C.mute }}>🥵 Warm water</div>
          <div style={{ fontSize: 34 }}>⬇</div>
          <div style={{ fontSize: 32, fontWeight: 900, ...slideUp(t, atS, 16) }}>Solving a <span style={{ color: C.accent }}>problem</span></div>
          <Check p={ramp(t, atS + 0.2, 0.4)} size={56} />
        </div>
      </div>
    </Panel>
  );
};

const RemarketScene: React.FC<{ t: number }> = ({ t }) => {
  const a0 = SCENES.remarket[0];
  const steps = [
    { ic: "👀", label: "Viewed", at: a0 + 0.15 },
    { ic: "🛒", label: "Left cart", at: wAt("sell") },
    { ic: "📱", label: "Sees ad again", at: wAt("Show") },
    { ic: "✅", label: "Buys!", at: wAt("need") },
  ];
  const cur = steps.filter((s) => t >= s.at).length - 1;
  return (
    <Panel t={t} scene="remarket">
      <div style={{ fontSize: 26, fontWeight: 800, letterSpacing: "0.2em", color: C.accent, ...slideUp(t, a0, 16) }}>REMARKETING · BRING THEM BACK</div>
      <div style={{ display: "flex", alignItems: "center", marginTop: 26, gap: 6 }}>
        {steps.map((s, i) => {
          const p = ramp(t, s.at, 0.35);
          const active = i === cur;
          return (
            <React.Fragment key={s.label}>
              <div style={{ width: 186, display: "flex", flexDirection: "column", alignItems: "center", gap: 10, opacity: 0.25 + 0.75 * p }}>
                <div style={{ width: 120, height: 120, borderRadius: 30, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 58,
                  background: i === 3 ? "rgba(43,214,123,0.25)" : "rgba(255,255,255,0.1)",
                  border: `3px solid ${active ? C.accent : "transparent"}`, transform: `scale(${0.9 + 0.1 * p})` }}>{s.ic}</div>
                <div style={{ fontSize: 24, fontWeight: 800, textAlign: "center" }}>{s.label}</div>
              </div>
              {i < 3 && <div style={{ fontSize: 34, color: C.accent, opacity: ramp(t, steps[i + 1].at - 0.15, 0.2), marginTop: -36 }}>➜</div>}
            </React.Fragment>
          );
        })}
      </div>
      {/* the retargeted ad popping above step 3 */}
      <div style={{ position: "absolute", right: 34, bottom: 22, borderRadius: 14, background: "#fff", color: "#111", padding: "8px 14px", fontSize: 20, fontWeight: 800,
        ...pop(t, wAt("why"), 0.3) }}>
        Sponsored · “Still thinking? Stay cool ❄️”
      </div>
    </Panel>
  );
};

const IdeasScene: React.FC<{ t: number }> = ({ t }) => {
  const atB = wAt("business");
  const atI = wAt("selling");
  const ideas = ["Problem reel", "Demo video", "Review post"];
  return (
    <Panel t={t} scene="ideas">
      <div style={{ display: "flex", alignItems: "center", gap: 14, ...slideUp(t, atB, 16) }}>
        <div style={{ fontSize: 44 }}>💡</div>
        <div style={{ fontSize: 30, fontWeight: 900, letterSpacing: "0.08em" }}>SELLING CONTENT IDEAS</div>
      </div>
      <div style={{ display: "flex", justifyContent: "center", marginTop: 30, height: 200, position: "relative" }}>
        {ideas.map((x, i) => {
          const p = ramp(t, atI + i * 0.22, 0.4);
          const rot = (i - 1) * 8 * p;
          const dx = (i - 1) * 250 * p;
          return (
            <div key={x} style={{ position: "absolute", width: 240, height: 180, borderRadius: 22, background: i === 1 ? C.accent : "#fff", color: C.ink,
              display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 8, opacity: p,
              transform: `translateX(${dx}px) rotate(${rot}deg) translateY(${(1 - p) * 40 + Math.abs(i - 1) * 14}px)`, boxShadow: "0 10px 30px rgba(0,0,0,0.3)" }}>
              <div style={{ fontSize: 46 }}>{["🎬", "📦", "⭐"][i]}</div>
              <div style={{ fontSize: 26, fontWeight: 900 }}>{x}</div>
            </div>
          );
        })}
      </div>
    </Panel>
  );
};

const SellScene: React.FC<{ t: number }> = ({ t }) => {
  const at = SCENES.sell[0];
  const atSell = wAt("SELL", 2);
  const pIn = ramp(t, at, 0.3);
  const pSell = ramp(t, atSell - 0.05, 0.22);
  const bounce = Math.sin(Math.max(0, t - at) * 9) * 8;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1010, height: 460, fontFamily: FONT, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
      <div style={{ borderRadius: 40, background: "rgba(9,20,44,0.86)", border: `3px solid ${C.accent}`, padding: "26px 40px 20px", display: "flex", flexDirection: "column", alignItems: "center",
        opacity: pIn, transform: `scale(${0.8 + 0.2 * pIn})` }}>
        <div style={{ fontSize: 96, fontWeight: 900, color: C.white, letterSpacing: "0.02em", lineHeight: 1 }}>COMMENT</div>
        <div style={{ display: "flex", alignItems: "center", gap: 20, marginTop: 10 }}>
          <div style={{ fontSize: 150, fontWeight: 900, color: C.ink, background: C.accent, borderRadius: 26, padding: "0 30px", lineHeight: 1.12,
            opacity: Math.max(0.15, pSell), transform: `scale(${0.6 + 0.4 * pSell}) rotate(${(1 - pSell) * -8}deg)` }}>“SELL”</div>
          <div style={{ fontSize: 110, transform: `translateY(${bounce}px)` }}>👇</div>
        </div>
      </div>
    </div>
  );
};

// ---------- captions: word by word, falling in, keywords in the accent ----------
const KEY = new Set(["bottle", "instagram", "customers", "content", "create", "చల్లగా", "insulated", "demonstrate", "features", "capacity", "material",
  "reviews", "videos", "dm", "problem", "solution", "why", "need", "business", "selling", "ideas", "comment", "sell", "price", "post", "show"]);
const norm = (s: string) => s.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "").toLowerCase();

type Chunk = { words: typeof WORDS; s: number; e: number };
const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = [];
  let cur: typeof WORDS = [];
  let chars = 0;
  WORDS.forEach((w, i) => {
    cur.push(w);
    chars += w.t.length + 1;
    const next = WORDS[i + 1];
    const endPunct = /[.?!…,]['"]?$/.test(w.t);
    const gap = next ? next.s - w.e : 9;
    if (!next || cur.length >= 4 || chars >= 20 || (endPunct && cur.length >= 1) || gap > 0.3) {
      out.push({ words: cur, s: cur[0].s, e: cur[cur.length - 1].e });
      cur = [];
      chars = 0;
    }
  });
  // a chunk stays until the next one starts
  for (let i = 0; i < out.length; i++) out[i].e = i + 1 < out.length ? out[i + 1].s : out[i].e + 0.4;
  return out;
})();

const Captions: React.FC<{ t: number }> = ({ t }) => {
  if (t >= SCENES.sell[0]) return null; // the big COMMENT "SELL" card replaces subtitles
  const ch = CHUNKS.find((c) => t >= c.s - 0.02 && t < c.e);
  if (!ch) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: CAP_Y, display: "flex", justifyContent: "center" }}>
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "0 16px", padding: "8px 22px 12px", borderRadius: 22,
        background: "rgba(5,12,30,0.62)", fontFamily: FONT, fontWeight: 900, fontSize: 62, lineHeight: 1.25 }}>
        {ch.words.map((w, i) => {
          const p = ramp(t, w.s - 0.04, 0.2);
          const k = KEY.has(norm(w.t));
          const speaking = t >= w.s && t < w.e;
          return (
            <span key={i} style={{ display: "inline-block", color: k ? C.accent : C.white, opacity: p,
              transform: `translateY(${(1 - p) * -46}px) scale(${speaking ? 1.06 : 1})` }}>{w.t}</span>
          );
        })}
      </div>
    </div>
  );
};

const Watermark: React.FC = () => (
  <div style={{ position: "absolute", left: 52, top: 236, display: "flex", alignItems: "center", gap: 10, fontFamily: FONT, opacity: 0.88 }}>
    <div style={{ width: 6, height: 26, borderRadius: 3, background: C.accent }} />
    <div style={{ fontSize: 24, fontWeight: 800, letterSpacing: "0.2em", color: "#fff", textShadow: "none" }}>JYO ANALYTICS</div>
  </div>
);

// ---------- camera: alternate a subtle punch-in at each cut to hide jump cuts ----------
const zoomAt = (t: number) => {
  let i = 0;
  for (let k = 0; k < SEGS.length; k++) if (t >= SEGS[k]) i = k;
  if (t >= SCENES.sell[0]) return 1.08; // CTA: close
  return i % 2 === 0 ? 1.0 : 1.06;
};

export const ReelBottle: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const z = zoomAt(t);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={{ transform: `scale(${z})`, transformOrigin: "540px 600px" }}>
        <OffthreadVideo src={staticFile("bottle/final.mp4")} />
      </AbsoluteFill>
      {/* a soft lower-third shade so white text reads over the blue top and hands */}
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0) 46%, rgba(0,0,0,0.28) 62%, rgba(0,0,0,0.38) 100%)" }} />
      <HookScene t={t} />
      <PostScene t={t} />
      <FrameworkScene t={t} />
      <ProblemScene t={t} />
      <SolutionScene t={t} />
      <BenefitsScene t={t} />
      <TrustScene t={t} />
      <CtaScene t={t} />
      <CompareScene t={t} />
      <RemarketScene t={t} />
      <IdeasScene t={t} />
      <SellScene t={t} />
      <Captions t={t} />
      <Watermark />
    </AbsoluteFill>
  );
};

// ---------- cover / thumbnail (a still). Text stays inside the 3:4 grid crop (y 240–1680) ----------
export const ReelBottleCover: React.FC = () => (
  <AbsoluteFill style={{ background: "#000", fontFamily: FONT }}>
    <AbsoluteFill style={{ transform: "scale(1.04)", transformOrigin: "540px 560px" }}>
      <OffthreadVideo src={staticFile("bottle/final.mp4")} startFrom={1356} />
    </AbsoluteFill>
    <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0) 40%, rgba(5,12,30,0.78) 60%, rgba(5,12,30,0.92) 100%)" }} />
    <div style={{ position: "absolute", left: 60, top: 300, display: "flex", alignItems: "center", gap: 12 }}>
      <div style={{ width: 8, height: 34, borderRadius: 4, background: C.accent }} />
      <div style={{ fontSize: 32, fontWeight: 800, letterSpacing: "0.2em", color: "#fff" }}>JYO ANALYTICS</div>
    </div>
    <div style={{ position: "absolute", left: 60, right: 60, top: 1040, display: "flex", flexDirection: "column", gap: 14 }}>
      <div style={{ alignSelf: "flex-start", fontSize: 30, fontWeight: 800, letterSpacing: "0.16em", color: C.ink, background: "#fff", borderRadius: 12, padding: "6px 16px" }}>
        MARKETING TIP 💡
      </div>
      <div style={{ fontSize: 92, fontWeight: 900, color: "#fff", lineHeight: 1.02 }}>
        Don't sell <span style={{ position: "relative" }}>products
          <span style={{ position: "absolute", left: -6, right: -6, top: "54%", height: 10, background: C.bad, borderRadius: 5, transform: "rotate(-3deg)" }} />
        </span>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 24 }}>
        <div style={{ fontSize: 112, fontWeight: 900, color: C.ink, background: C.accent, borderRadius: 22, padding: "0 26px", lineHeight: 1.12 }}>SELL SOLUTIONS</div>
      </div>
      <div style={{ fontSize: 40, fontWeight: 800, color: "rgba(255,255,255,0.85)", marginTop: 6 }}>
        వాటర్ bottle example తో 💧
      </div>
    </div>
    <div style={{ position: "absolute", right: 70, top: 640, transform: "rotate(10deg)" }}>
      <Bottle h={330} cold={1} />
      <div style={{ position: "absolute", left: -40, top: -10, fontSize: 56 }}>❄️</div>
    </div>
  </AbsoluteFill>
);
