import React from "react";
import { AbsoluteFill, Easing, OffthreadVideo, continueRender, delayRender, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { WORDS } from "./data";

// fonts bundled in public/fonts: Montserrat for Latin, Noto Sans Telugu for Telugu script
const fontHandle = delayRender("fonts");
Promise.all([
  new FontFace("JyoLatin", `url(${staticFile("fonts/Montserrat.ttf")})`, { weight: "100 900" }).load(),
  new FontFace("JyoTelugu", `url(${staticFile("fonts/NotoSansTelugu.ttf")})`, { weight: "100 900" }).load(),
]).then((fs) => {
  fs.forEach((f) => (document.fonts as unknown as { add: (x: FontFace) => void }).add(f));
  continueRender(fontHandle);
});
const FONT = `JyoLatin, JyoTelugu, sans-serif`;

const C = {
  ink: "#0A1630",
  panel: "rgba(9, 20, 44, 0.84)",
  line: "rgba(255,255,255,0.14)",
  white: "#FFFFFF",
  mute: "rgba(255,255,255,0.68)",
  accent: "#FFD23F",
  lip: "#C8102E",
  ok: "#2BD67B",
  bad: "#FF5A5F",
  blue: "#0095F6",
  ig: "linear-gradient(45deg,#F58529,#DD2A7B,#8134AF,#515BD4)",
};

// measured on the rough cut: face box y 367–914, x 314–739
const PANEL = { x: 60, y: 1134, w: 900, h: 356 };
const CAP_Y = 975;

const ease = Easing.out(Easing.cubic);
const ramp = (t: number, at: number, dur = 0.4) =>
  interpolate(t, [at, at + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const pop = (t: number, at: number, dur = 0.35) => {
  const p = ramp(t, at, dur);
  return { opacity: p, transform: `scale(${0.85 + 0.15 * p})` };
};
const slideUp = (t: number, at: number, dist = 40, dur = 0.4) => {
  const p = ramp(t, at, dur);
  return { opacity: p, transform: `translateY(${(1 - p) * dist}px)` };
};
const norm = (s: string) => s.replace(/^[^\p{L}\p{N}₹]+|[^\p{L}\p{N}]+$/gu, "").toLowerCase();
const wAt = (text: string, n = 1) => {
  let k = 0;
  for (const w of WORDS) if (norm(w.t) === norm(text) && ++k === n) return w.s;
  throw new Error(`word not found: ${text} #${n}`);
};

const SCENES = {
  teaser: [0.0, 3.5],
  hook: [3.5, 5.6],
  post: [5.6, 10.6],
  story: [10.6, 13.1],
  morning: [13.1, 16.95],
  fade: [16.95, 19.15],
  intro: [19.15, 21.45],
  features: [21.45, 24.35],
  swatch: [24.35, 27.7],
  reviews: [27.7, 30.45],
  dm: [30.45, 34.88],
  compare: [34.88, 40.6],
  follow: [40.6, 99],
} as const;
type SceneKey = keyof typeof SCENES;

// ---------- drawings ----------
const Lipstick: React.FC<{ h?: number; shade?: string; open?: number }> = ({ h = 240, shade = C.lip, open = 1 }) => {
  const w = h * 0.34;
  const bullet = h * 0.3 * open;
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`}>
      <defs>
        <linearGradient id="gold" x1="0" x2="1">
          <stop offset="0" stopColor="#B8862F" />
          <stop offset="0.45" stopColor="#F4D58A" />
          <stop offset="1" stopColor="#9C6F22" />
        </linearGradient>
        <linearGradient id="case" x1="0" x2="1">
          <stop offset="0" stopColor="#1A1A1A" />
          <stop offset="0.45" stopColor="#4A4A4A" />
          <stop offset="1" stopColor="#111" />
        </linearGradient>
      </defs>
      {/* bullet */}
      <path d={`M${w * 0.28} ${h * 0.4} L${w * 0.28} ${h * 0.4 - bullet + w * 0.2} Q${w * 0.3} ${h * 0.4 - bullet} ${w * 0.72} ${h * 0.4 - bullet - w * 0.05} L${w * 0.72} ${h * 0.4} Z`} fill={shade} />
      {/* gold sleeve */}
      <rect x={w * 0.2} y={h * 0.38} width={w * 0.6} height={h * 0.16} rx={4} fill="url(#gold)" />
      {/* case */}
      <rect x={w * 0.08} y={h * 0.52} width={w * 0.84} height={h * 0.48} rx={8} fill="url(#case)" />
      <rect x={w * 0.08} y={h * 0.52} width={w * 0.84} height={h * 0.05} fill="url(#gold)" />
      <rect x={w * 0.18} y={h * 0.6} width={w * 0.08} height={h * 0.34} rx={3} fill="rgba(255,255,255,0.18)" />
    </svg>
  );
};

const Lips: React.FC<{ size?: number; color: string }> = ({ size = 160, color }) => (
  <svg width={size} height={size * 0.55} viewBox="0 0 200 110">
    <path d="M10 50 C40 15 70 10 100 32 C130 10 160 15 190 50 C160 60 130 58 100 52 C70 58 40 60 10 50 Z" fill={color} />
    <path d="M10 50 C40 62 70 64 100 60 C130 64 160 62 190 50 C160 100 40 100 10 50 Z" fill={color} />
    <path d="M10 50 C40 60 70 58 100 56 C130 58 160 60 190 50" fill="none" stroke="rgba(0,0,0,0.35)" strokeWidth={4} />
    <ellipse cx={70} cy={74} rx={22} ry={6} fill="rgba(255,255,255,0.28)" />
  </svg>
);

const Person: React.FC<{ color: string; size?: number; hair?: string }> = ({ color, size = 64, hair }) => (
  <svg width={size} height={size * 1.25} viewBox="0 0 40 50">
    {hair && <path d="M8 16 C6 2 34 2 32 16 L34 30 L6 30 Z" fill={hair} />}
    <circle cx={20} cy={13} r={9.5} fill={color} />
    <path d="M3 48 C3 32 37 32 37 48 Z" fill={color} />
  </svg>
);

const Check: React.FC<{ p: number; size?: number; color?: string }> = ({ p, size = 40, color = C.ok }) => (
  <svg width={size} height={size} viewBox="0 0 40 40">
    <circle cx={20} cy={20} r={18} fill={color} opacity={Math.min(1, p * 2)} />
    <path d="M11 21 L17.5 27 L29 14" fill="none" stroke="#fff" strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round"
      strokeDasharray={30} strokeDashoffset={30 * (1 - p)} />
  </svg>
);

const Chip: React.FC<{ n?: string; label: string; t: number; at: number; color?: string }> = ({ n, label, t, at, color = C.accent }) => (
  <div style={{ display: "flex", alignItems: "center", gap: 12, ...slideUp(t, at, 20, 0.3) }}>
    {n && (
      <div style={{ width: 46, height: 46, borderRadius: 23, background: color, color: C.ink, fontWeight: 900, fontSize: 24,
        display: "flex", alignItems: "center", justifyContent: "center" }}>{n}</div>
    )}
    <div style={{ color, fontWeight: 800, fontSize: 26, letterSpacing: "0.2em" }}>{label}</div>
  </div>
);

const Panel: React.FC<{ t: number; scene: SceneKey; children: React.ReactNode }> = ({ t, scene, children }) => {
  const [a, b] = SCENES[scene];
  if (t < a - 0.01 || t >= b) return null;
  const pin = ramp(t, a, 0.35);
  const pout = interpolate(t, [b - 0.22, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: PANEL.x, top: PANEL.y, width: PANEL.w, height: PANEL.h,
      opacity: pin * (1 - pout), transform: `translateY(${(1 - pin) * 36 - pout * 24}px)` }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 36, background: C.panel, border: `2px solid ${C.line}`,
        backdropFilter: "blur(14px)", boxShadow: "0 20px 60px rgba(0,0,0,0.35)" }} />
      <div style={{ position: "absolute", inset: 0, padding: "24px 34px", fontFamily: FONT, color: C.white }}>{children}</div>
    </div>
  );
};

const Stars: React.FC = () => <span style={{ color: "#FFB400", letterSpacing: 2 }}>★★★★★</span>;

// ---------- scenes ----------
const HookScene: React.FC<{ t: number }> = ({ t }) => {
  const at = wAt("lipstick");
  return (
    <Panel t={t} scene="hook">
      <div style={{ display: "flex", alignItems: "center", gap: 40, height: "100%", paddingLeft: 30 }}>
        <div style={{ ...pop(t, at - 0.2, 0.45), transform: `${pop(t, at - 0.2, 0.45).transform} rotate(-8deg)` }}>
          <Lipstick h={300} open={ramp(t, at + 0.1, 0.6)} />
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <Chip label="YOUR PRODUCT" t={t} at={at} />
          <div style={{ fontSize: 76, fontWeight: 900, lineHeight: 1, ...slideUp(t, at + 0.15) }}>Lipstick 💄</div>
          <div style={{ fontSize: 30, color: C.mute, fontWeight: 700, ...slideUp(t, wAt("అమ్ముతున్నారు")) }}>How will you sell it?</div>
        </div>
      </div>
    </Panel>
  );
};

const PostScene: React.FC<{ t: number }> = ({ t }) => {
  const atIg = wAt("Just", 2);
  const typed = "₹499 Lipstick Available";
  const a = wAt("₹499"), b = wAt("అని");
  const n = Math.round(interpolate(t, [a, b], [0, typed.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const atHow = wAt("ఎంతమంది");
  return (
    <Panel t={t} scene="post">
      <div style={{ display: "flex", gap: 28, height: "100%" }}>
        <div style={{ width: 420, borderRadius: 24, background: "#fff", color: "#111", overflow: "hidden", ...pop(t, atIg, 0.4) }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10, padding: "12px 16px" }}>
            <div style={{ width: 34, height: 34, borderRadius: 17, background: C.ig }} />
            <div style={{ fontWeight: 800, fontSize: 20 }}>your_shop</div>
            <div style={{ marginLeft: "auto", fontSize: 24 }}>···</div>
          </div>
          <div style={{ height: 170, background: "#F3EEF0", display: "flex", alignItems: "center", justifyContent: "center", gap: 16 }}>
            <Lipstick h={140} />
            <div style={{ fontSize: 30, fontWeight: 900, lineHeight: 1.1, width: 210, color: "#2A1A22" }}>{typed.slice(0, n)}</div>
          </div>
          <div style={{ padding: "10px 16px", fontSize: 20, fontWeight: 700, display: "flex", gap: 16 }}>
            <span>♡</span><span>💬</span><span style={{ marginLeft: "auto", color: "#888" }}>0 likes</span>
          </div>
        </div>
        <div style={{ flex: 1, position: "relative" }}>
          <div style={{ position: "absolute", left: 0, top: 10, fontSize: 36, fontWeight: 900, lineHeight: 1.1, ...slideUp(t, atHow, 24) }}>
            How many<br />will <span style={{ color: C.accent }}>buy?</span> 🤔
          </div>
          {[0, 1, 2].map((i) => {
            const p = ramp(t, atHow + 0.3 + i * 0.18, 0.4);
            return (
              <div key={i} style={{ position: "absolute", left: i * 120, top: 140 + (i % 2) * 24, opacity: p, transform: `translateY(${(1 - p) * 40}px)` }}>
                <Person color={["#FFB36B", "#7FD1FF", "#C59CFF"][i]} size={84} />
              </div>
            );
          })}
          <div style={{ position: "absolute", left: 0, bottom: 2, fontSize: 24, fontWeight: 800, color: C.bad, letterSpacing: "0.12em", ...slideUp(t, wAt("కొనాలనుకుంటారు") + 0.4, 16) }}>
            ✕ SCROLLED PAST
          </div>
        </div>
      </div>
    </Panel>
  );
};

const StoryScene: React.FC<{ t: number }> = ({ t }) => {
  const at = wAt("దానికి");
  const frames = [
    ["💄", "Ready for office"],
    ["☕", "Colour fades"],
    ["✨", "Your lipstick"],
  ];
  return (
    <Panel t={t} scene="story">
      <div style={{ fontSize: 26, fontWeight: 800, letterSpacing: "0.2em", color: C.accent, ...slideUp(t, at, 16) }}>INSTEAD, TELL A SHORT STORY 📖</div>
      <div style={{ display: "flex", gap: 20, marginTop: 26 }}>
        {frames.map(([ic, label], i) => {
          const p = ramp(t, at + 0.25 + i * 0.45, 0.35);
          return (
            <div key={label} style={{ flex: 1, height: 210, borderRadius: 22, background: "rgba(255,255,255,0.09)", border: `2px solid ${C.line}`,
              display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 12, opacity: p, transform: `translateY(${(1 - p) * 30}px)` }}>
              <div style={{ fontSize: 22, fontWeight: 800, color: C.mute }}>SCENE {i + 1}</div>
              <div style={{ fontSize: 64 }}>{ic}</div>
              <div style={{ fontSize: 26, fontWeight: 900 }}>{label}</div>
            </div>
          );
        })}
      </div>
    </Panel>
  );
};

const MorningScene: React.FC<{ t: number }> = ({ t }) => {
  const atGirl = wAt("అమ్మాయి");
  const atOffice = wAt("office");
  const atLip = wAt("lipstick", 3);
  const apply = ramp(t, atLip, 0.8);
  return (
    <Panel t={t} scene="morning">
      <Chip n="1" label="THE STORY" t={t} at={SCENES.morning[0] + 0.05} />
      <div style={{ display: "flex", alignItems: "center", gap: 30, marginTop: 14 }}>
        {/* mirror with the girl */}
        <div style={{ width: 230, height: 250, borderRadius: 115, background: "linear-gradient(160deg,#E8F1FF,#B9C9E6)", border: "6px solid #E9C77B",
          display: "flex", alignItems: "flex-end", justifyContent: "center", overflow: "hidden", ...pop(t, atGirl - 0.1, 0.4) }}>
          <div style={{ position: "relative" }}>
            <Person color="#C98B6B" size={160} hair="#2B1A14" />
            <div style={{ position: "absolute", left: 66, top: 54, width: 28, height: 10, borderRadius: 6,
              background: `rgba(200,16,46,${0.25 + 0.75 * apply})` }} />
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 16, flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14, ...slideUp(t, atOffice - 0.1, 20) }}>
            <div style={{ fontSize: 44 }}>🏢</div>
            <div style={{ fontSize: 34, fontWeight: 900 }}>Before office</div>
            <div style={{ marginLeft: "auto", fontSize: 26, fontWeight: 800, color: C.mute }}>8:30 AM</div>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 18, ...slideUp(t, atLip - 0.1, 20) }}>
            <div style={{ transform: `rotate(${-30 + 20 * Math.sin(t * 6) * (1 - apply)}deg)` }}><Lipstick h={130} /></div>
            <Lips size={190} color={`rgba(200,16,46,${0.25 + 0.75 * apply})`} />
          </div>
        </div>
      </div>
    </Panel>
  );
};

const FadeScene: React.FC<{ t: number }> = ({ t }) => {
  const atCof = wAt("coffee");
  const atFade = wAt("fade");
  const f = ramp(t, atFade, 0.9);
  const col = `rgb(${Math.round(200 - 10 * f)}, ${Math.round(16 + 120 * f)}, ${Math.round(46 + 100 * f)})`;
  return (
    <Panel t={t} scene="fade">
      <Chip n="2" label="THE PROBLEM" t={t} at={SCENES.fade[0] + 0.05} color={C.bad} />
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-around", marginTop: 20 }}>
        <div style={{ position: "relative", ...pop(t, atCof - 0.1, 0.4) }}>
          <div style={{ fontSize: 140 }}>☕</div>
          {[0, 1, 2].map((i) => (
            <div key={i} style={{ position: "absolute", left: 40 + i * 26, top: -10 - ((t * 50 + i * 20) % 50), fontSize: 30, opacity: 0.6 }}>〰</div>
          ))}
        </div>
        <div style={{ fontSize: 60, color: C.mute }}>➜</div>
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
          <Lips size={230} color={col} />
          <div style={{ fontSize: 32, fontWeight: 900, color: f > 0.5 ? C.bad : C.white }}>{f > 0.5 ? "Colour faded 😟" : "Fresh colour"}</div>
        </div>
      </div>
    </Panel>
  );
};

const IntroScene: React.FC<{ t: number }> = ({ t }) => {
  const at = wAt("lipstick", 4);
  const atI = wAt("introduce");
  return (
    <Panel t={t} scene="intro">
      <Chip n="3" label="INTRODUCE YOUR PRODUCT" t={t} at={SCENES.intro[0] + 0.05} color={C.ok} />
      <div style={{ display: "flex", alignItems: "center", gap: 40, marginTop: 10, paddingLeft: 40 }}>
        <div style={{ position: "relative", ...pop(t, at - 0.1, 0.5) }}>
          <div style={{ transform: "rotate(-10deg)" }}><Lipstick h={250} open={ramp(t, at + 0.2, 0.6)} /></div>
          {[0, 1, 2, 3].map((i) => (
            <div key={i} style={{ position: "absolute", left: [-30, 70, -10, 90][i], top: [20, 0, 170, 140][i], fontSize: 34,
              opacity: ramp(t, atI + i * 0.12, 0.3) * (0.6 + 0.4 * Math.sin(t * 8 + i)) }}>✨</div>
          ))}
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ fontSize: 30, fontWeight: 800, color: C.mute, ...slideUp(t, atI, 20) }}>Now show the fix:</div>
          <div style={{ fontSize: 58, fontWeight: 900, lineHeight: 1.05, ...slideUp(t, atI + 0.15, 20) }}>Your<br /><span style={{ color: C.accent }}>lipstick</span> 💄</div>
        </div>
      </div>
    </Panel>
  );
};

const FeaturesScene: React.FC<{ t: number }> = ({ t }) => {
  const rows: [string, string, string][] = [
    ["🧈", "Texture", "texture"],
    ["🎨", "Shade", "shade"],
    ["✨", "Finish", "finish"],
    ["💋", "Application", "application"],
  ];
  return (
    <Panel t={t} scene="features">
      <Chip n="4" label="SHOW THE DETAILS" t={t} at={SCENES.features[0] + 0.05} />
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginTop: 18 }}>
        {rows.map(([ic, label, word]) => {
          const at = wAt(word);
          return (
            <div key={label} style={{ display: "flex", alignItems: "center", gap: 14, borderRadius: 18, background: "rgba(255,255,255,0.09)", padding: "16px 18px", ...pop(t, at - 0.1, 0.3) }}>
              <div style={{ fontSize: 40 }}>{ic}</div>
              <div style={{ fontSize: 32, fontWeight: 900, flex: 1 }}>{label}</div>
              <Check p={ramp(t, at + 0.15, 0.35)} />
            </div>
          );
        })}
      </div>
    </Panel>
  );
};

const SHADES: [string, string][] = [["#E8A598", "Nude"], ["#D9566B", "Rose"], ["#C8102E", "Ruby"], ["#8E1F4A", "Berry"], ["#F06A4A", "Coral"]];
const SwatchScene: React.FC<{ t: number }> = ({ t }) => {
  const atCol = wAt("colours");
  const atSw = wAt("swatches");
  const atPick = wAt("demonstrate");
  const pick = ramp(t, atPick, 0.35);
  return (
    <Panel t={t} scene="swatch">
      <Chip n="5" label="SWATCHES" t={t} at={SCENES.swatch[0] + 0.05} />
      <div style={{ display: "flex", gap: 18, marginTop: 22, justifyContent: "center" }}>
        {SHADES.map(([c, name], i) => {
          const p = ramp(t, atSw - 0.25 + i * 0.16, 0.45);
          const picked = i === 2;
          return (
            <div key={name} style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10, opacity: Math.max(ramp(t, atCol, 0.3) * 0.4, p),
              transform: `translateY(${picked ? -14 * pick : 0}px) scale(${picked ? 1 + 0.08 * pick : 1})` }}>
              <div style={{ width: 140, height: 150, borderRadius: 20, background: "#E7C3A8", position: "relative", overflow: "hidden",
                border: `4px solid ${picked && pick > 0.5 ? C.accent : "transparent"}` }}>
                {/* a painted stroke on skin */}
                <div style={{ position: "absolute", left: 14, top: 40, height: 70, width: 112 * p, borderRadius: 35, background: c }} />
              </div>
              <div style={{ fontSize: 26, fontWeight: 900 }}>{name}</div>
            </div>
          );
        })}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 20, textAlign: "center", fontSize: 26, fontWeight: 800, color: C.accent, opacity: pick }}>
        ❤️ Customer's favourite: Ruby
      </div>
    </Panel>
  );
};

const ReviewScene: React.FC<{ t: number }> = ({ t }) => {
  const atRev = wAt("reviews");
  const reviews = [
    ["Sneha", "The shade looks so natural!", "#C98B6B"],
    ["Divya", "Love the finish 😍", "#B97A5B"],
  ];
  return (
    <Panel t={t} scene="reviews">
      <Chip n="6" label="REAL REVIEWS" t={t} at={SCENES.reviews[0] + 0.05} />
      <div style={{ display: "flex", flexDirection: "column", gap: 16, marginTop: 18 }}>
        {reviews.map(([n, txt, c], i) => (
          <div key={n} style={{ borderRadius: 20, background: "#fff", color: "#111", padding: "14px 20px", ...slideUp(t, i === 0 ? wAt("అలాగే") + 0.2 : atRev, 30, 0.35) }}>
            <div style={{ display: "flex", alignItems: "center", gap: 12, fontSize: 24, fontWeight: 800 }}>
              <Person color={c} size={30} /> {n} <span style={{ marginLeft: "auto", fontSize: 26 }}><Stars /></span>
            </div>
            <div style={{ fontSize: 28, fontWeight: 700, marginTop: 6 }}>“{txt}”</div>
          </div>
        ))}
      </div>
    </Panel>
  );
};

const DmScene: React.FC<{ t: number }> = ({ t }) => {
  const atMsg = wAt("మీకు");
  const atDm = wAt("DM");
  const atOrd = wAt("చెప్పండి");
  return (
    <Panel t={t} scene="dm">
      <Chip n="7" label="CALL TO ACTION" t={t} at={SCENES.dm[0] + 0.05} />
      <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 16 }}>
        <div style={{ alignSelf: "flex-end", maxWidth: 620, borderRadius: "24px 24px 6px 24px", background: C.ig, padding: "12px 20px", fontSize: 29, fontWeight: 800, ...slideUp(t, atMsg, 24, 0.3) }}>
          💬 “DM to order your favourite shade”
        </div>
        <div style={{ alignSelf: "flex-start", maxWidth: 560, borderRadius: "24px 24px 24px 6px", background: "rgba(255,255,255,0.14)", padding: "12px 20px", fontSize: 28, fontWeight: 700, ...slideUp(t, atDm + 0.3, 24, 0.3) }}>
          Ruby shade please! 💄
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 14, borderRadius: 20, background: "#fff", color: "#111", padding: "12px 18px", ...slideUp(t, atOrd, 30, 0.35) }}>
          <div style={{ width: 48, height: 48, borderRadius: 12, background: C.ok, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 28 }}>🛍️</div>
          <div>
            <div style={{ fontSize: 24, fontWeight: 900 }}>New order received!</div>
            <div style={{ fontSize: 19, color: "#666", fontWeight: 700 }}>1 × Lipstick · Ruby · just now</div>
          </div>
          <div style={{ marginLeft: "auto" }}><Check p={ramp(t, atOrd + 0.3, 0.35)} size={44} /></div>
        </div>
      </div>
    </Panel>
  );
};

const CompareScene: React.FC<{ t: number }> = ({ t }) => {
  const atP = wAt("Product", 2);
  const atE = wAt("experience");
  const atUp = wAt("పెరగొచ్చు");
  const meter = interpolate(t, [atUp - 0.6, atUp + 0.7], [0.2, 0.92], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
  return (
    <Panel t={t} scene="compare">
      <div style={{ display: "flex", gap: 20, height: 240 }}>
        <div style={{ flex: 1, borderRadius: 22, background: "rgba(255,255,255,0.07)", border: `2px solid ${C.line}`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, ...pop(t, atP, 0.4) }}>
          <div style={{ width: 150, height: 130, background: "#EEE", borderRadius: 10, display: "flex", alignItems: "center", justifyContent: "center" }}><Lipstick h={110} /></div>
          <div style={{ fontSize: 28, fontWeight: 900 }}>📷 Product photo</div>
        </div>
        <div style={{ flex: 1.2, borderRadius: 22, background: "rgba(255,210,63,0.12)", border: `2px solid ${C.accent}`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: 10, ...pop(t, atE - 0.1, 0.4) }}>
          <div style={{ display: "flex", gap: 10, fontSize: 52 }}><span>💄</span><span>☕</span><span>😍</span></div>
          <div style={{ fontSize: 28, fontWeight: 900 }}>🎬 The experience</div>
        </div>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 16, marginTop: 22, ...slideUp(t, wAt("customer", 3) - 0.2, 16) }}>
        <div style={{ fontSize: 26, fontWeight: 800, width: 260 }}>Customer interest</div>
        <div style={{ flex: 1, height: 26, borderRadius: 13, background: "rgba(255,255,255,0.15)", overflow: "hidden" }}>
          <div style={{ width: `${meter * 100}%`, height: "100%", borderRadius: 13, background: `linear-gradient(90deg, ${C.accent}, ${C.ok})` }} />
        </div>
        <div style={{ fontSize: 34 }}>📈</div>
      </div>
    </Panel>
  );
};

// hook: on screen from the very first frame, while the strongest line plays
const TeaserScene: React.FC<{ t: number }> = ({ t }) => {
  const [, b] = SCENES.teaser;
  if (t >= b) return null;
  const out = interpolate(t, [b - 0.2, b], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const atIm = wAt("imagine");
  const strike = ramp(t, wAt("product") + 0.1, 0.3);
  const pulse = 1 + 0.025 * Math.sin(t * 7);
  return (
    <div style={{ position: "absolute", left: PANEL.x, top: PANEL.y - 6, width: PANEL.w, height: PANEL.h + 12, fontFamily: FONT, color: C.white,
      opacity: 1 - out, transform: `translateY(${-out * 20}px)` }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 36, background: "rgba(9,20,44,0.88)", border: `3px solid ${C.accent}`, boxShadow: "0 20px 60px rgba(0,0,0,0.4)" }} />
      <div style={{ position: "absolute", left: 38, top: 30, display: "flex", flexDirection: "column", gap: 4 }}>
        <div style={{ fontSize: 40, fontWeight: 900, letterSpacing: "0.12em" }}>SELL THE</div>
        <div style={{ fontSize: 90, fontWeight: 900, color: C.ink, background: C.accent, borderRadius: 20, padding: "0 20px", lineHeight: 1.1, alignSelf: "flex-start",
          transform: `scale(${pulse})`, transformOrigin: "left center" }}>EXPERIENCE</div>
        <div style={{ fontSize: 40, fontWeight: 900, marginTop: 10 }}>
          not just the <span style={{ position: "relative", color: C.mute }}>product
            <span style={{ position: "absolute", left: -4, right: -4, top: "54%", height: 6, background: C.bad, borderRadius: 3, transformOrigin: "left", transform: `scaleX(${strike})` }} />
          </span> 💄
        </div>
      </div>
      {/* a customer imagining using it */}
      <div style={{ position: "absolute", right: 22, top: 96, width: 220, height: 250, ...pop(t, atIm - 0.25, 0.35) }}>
        <div style={{ position: "absolute", left: 0, bottom: 0 }}><Person color="#C59CFF" size={110} hair="#2B1A14" /></div>
        <div style={{ position: "absolute", left: 96, top: 78, width: 18, height: 18, borderRadius: 9, background: "#fff", opacity: ramp(t, atIm, 0.15) }} />
        <div style={{ position: "absolute", left: 112, top: 50, width: 26, height: 26, borderRadius: 13, background: "#fff", opacity: ramp(t, atIm + 0.08, 0.15) }} />
        <div style={{ position: "absolute", right: 0, top: 0, width: 130, height: 92, borderRadius: 46, background: "#fff", display: "flex", alignItems: "center", justifyContent: "center", gap: 4,
          opacity: ramp(t, atIm + 0.15, 0.25), transform: `scale(${0.7 + 0.3 * ramp(t, atIm + 0.15, 0.25)})` }}>
          <Lips size={64} color={C.lip} /><span style={{ fontSize: 28 }}>😍</span>
        </div>
      </div>
    </div>
  );
};

// Follow → Following ✓, synced to the spoken "Follow"
const FollowScene: React.FC<{ t: number }> = ({ t }) => {
  const a = SCENES.follow[0];
  const atClick = wAt("Follow") + 0.05;
  const pin = ramp(t, a, 0.4);
  // cursor glides in, then presses
  const cur = ramp(t, atClick - 0.9, 0.75);
  const press = interpolate(t, [atClick, atClick + 0.08, atClick + 0.2], [1, 0.9, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const done = t >= atClick + 0.1;
  const tick = ramp(t, atClick + 0.15, 0.35);
  const burst = ramp(t, atClick + 0.15, 0.45);
  const BTN = { x: 520, y: 210, w: 300, h: 84 };
  return (
    <div style={{ position: "absolute", left: PANEL.x, top: PANEL.y, width: PANEL.w, height: PANEL.h, fontFamily: FONT, opacity: pin,
      transform: `translateY(${(1 - pin) * 36}px)` }}>
      <div style={{ position: "absolute", inset: 0, borderRadius: 36, background: "#fff", boxShadow: "0 20px 60px rgba(0,0,0,0.35)" }} />
      <div style={{ position: "absolute", left: 40, top: 36, display: "flex", alignItems: "center", gap: 24 }}>
        <div style={{ width: 132, height: 132, borderRadius: 66, padding: 5, background: C.ig }}>
          <div style={{ width: "100%", height: "100%", borderRadius: "50%", background: C.ink, border: "4px solid #fff", display: "flex", alignItems: "center", justifyContent: "center",
            color: C.accent, fontWeight: 900, fontSize: 44 }}>JA</div>
        </div>
        <div style={{ color: "#111" }}>
          <div style={{ fontSize: 40, fontWeight: 900 }}>jyo.analytics</div>
          <div style={{ fontSize: 26, fontWeight: 700, color: "#555", marginTop: 4 }}>Practical marketing tips 📈</div>
        </div>
      </div>
      <div style={{ position: "absolute", left: 40, top: 222, fontSize: 30, fontWeight: 800, color: "#333" }}>JYO ANALYTICS</div>
      {/* button */}
      <div style={{ position: "absolute", left: BTN.x, top: BTN.y, width: BTN.w, height: BTN.h, borderRadius: 18, transform: `scale(${press})`,
        background: done ? "#EFEFEF" : C.blue, color: done ? "#111" : "#fff", display: "flex", alignItems: "center", justifyContent: "center", gap: 12,
        fontSize: 36, fontWeight: 900 }}>
        {done ? (<><span>Following</span><Check p={tick} size={42} color={C.ok} /></>) : "Follow"}
      </div>
      {/* burst ring */}
      {done && (
        <div style={{ position: "absolute", left: BTN.x + BTN.w / 2 - 60, top: BTN.y + BTN.h / 2 - 60, width: 120, height: 120, borderRadius: 60,
          border: `6px solid ${C.ok}`, opacity: 1 - burst, transform: `scale(${1 + 1.6 * burst})` }} />
      )}
      {/* cursor */}
      <svg width={56} height={56} viewBox="0 0 24 24" style={{ position: "absolute",
        left: interpolate(cur, [0, 1], [860, BTN.x + BTN.w * 0.6]), top: interpolate(cur, [0, 1], [380, BTN.y + BTN.h * 0.55]),
        opacity: ramp(t, atClick - 0.9, 0.2), transform: `scale(${press})` }}>
        <path d="M4 2 L4 20 L9 15 L12.5 22 L15.5 20.6 L12 13.8 L19 13.8 Z" fill="#111" stroke="#fff" strokeWidth={1.4} strokeLinejoin="round" />
      </svg>
    </div>
  );
};

// ---------- captions ----------
const KEY = new Set(["lipstick", "post", "story", "create", "office", "coffee", "colour", "fade", "introduce", "texture", "shade", "finish", "application",
  "colours", "swatches", "demonstrate", "reviews", "dm", "order", "product", "photo", "experience", "interest", "advertise", "imagine", "practical", "marketing", "ideas", "follow", "₹499"]);
type Chunk = { words: typeof WORDS; s: number; e: number };
const CHUNKS: Chunk[] = (() => {
  const out: Chunk[] = [];
  let cur: typeof WORDS = [];
  let chars = 0;
  WORDS.forEach((w, i) => {
    cur.push(w);
    chars += w.t.length + 1;
    const next = WORDS[i + 1];
    const endPunct = /[.?!…,:]['"]?$/.test(w.t);
    const gap = next ? next.s - w.e : 9;
    if (!next || cur.length >= 4 || chars >= 17 || endPunct || gap > 0.3) {
      out.push({ words: cur, s: cur[0].s, e: cur[cur.length - 1].e });
      cur = [];
      chars = 0;
    }
  });
  for (let i = 0; i < out.length; i++) out[i].e = i + 1 < out.length ? out[i + 1].s : 99;
  return out;
})();

const Captions: React.FC<{ t: number }> = ({ t }) => {
  const ch = CHUNKS.find((c) => t >= c.s - 0.02 && t < c.e);
  if (!ch) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: CAP_Y, display: "flex", justifyContent: "center" }}>
      <div style={{ display: "flex", flexWrap: "nowrap", justifyContent: "center", gap: "0 14px", padding: "8px 22px 12px", borderRadius: 22,
        background: "rgba(5,12,30,0.62)", fontFamily: FONT, fontWeight: 900, fontSize: 58, lineHeight: 1.22, whiteSpace: "nowrap" as const, maxWidth: 900 }}>
        {ch.words.map((w, i) => {
          const p = w.s < 0.1 ? 1 : ramp(t, w.s - 0.04, 0.2);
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
    <div style={{ fontSize: 24, fontWeight: 800, letterSpacing: "0.2em", color: "#fff" }}>JYO ANALYTICS</div>
  </div>
);

export const ReelLipstick: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {/* no zoom: the source is 624 px wide, so any punch-in would soften the face */}
      <OffthreadVideo src={staticFile("lipstick/final.mp4")} />
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0) 46%, rgba(0,0,0,0.26) 62%, rgba(0,0,0,0.36) 100%)" }} />
      <TeaserScene t={t} />
      <HookScene t={t} />
      <PostScene t={t} />
      <StoryScene t={t} />
      <MorningScene t={t} />
      <FadeScene t={t} />
      <IntroScene t={t} />
      <FeaturesScene t={t} />
      <SwatchScene t={t} />
      <ReviewScene t={t} />
      <DmScene t={t} />
      <CompareScene t={t} />
      <FollowScene t={t} />
      <Captions t={t} />
      <Watermark />
    </AbsoluteFill>
  );
};
