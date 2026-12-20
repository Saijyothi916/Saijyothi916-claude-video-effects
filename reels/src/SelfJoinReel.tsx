import React from "react";
import { AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/fonts";
import FACES from "./selfJoinFaces.json";
import SEGS from "./selfJoinSegs.json";

const TELUGU = "ReelTelugu";
const INTER = "ReelInter";
const MONO = "ReelMono";
loadFont({ family: TELUGU, url: staticFile("fonts/telugu.woff2"), weight: "100 900", unicodeRange: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" });
loadFont({ family: INTER, url: staticFile("fonts/inter.woff2"), weight: "100 900" });
loadFont({ family: MONO, url: staticFile("fonts/mono.woff2"), weight: "100 900" });

// Times are SOURCE seconds. The rough cut removes silences, so output time maps to source time segment by segment.
const outToSrc = (rt: number) => {
  const segs = SEGS as number[][];
  let seg = segs[0];
  for (const sg of segs) if (rt >= sg[1]) seg = sg;
  return seg[0] + (rt - seg[1]);
};
const ACCENT = "#FFB547";
const TEXT_FONT = `${INTER}, ${TELUGU}, sans-serif`;

const ease = Easing.out(Easing.cubic);
const smooth = Easing.inOut(Easing.cubic);
const ramp = (t: number, a: number, dur = 0.45) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const sramp = (t: number, a: number, dur = 0.6) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: smooth });
const win = (t: number, a: number, b: number, inD = 0.45, outD = 0.3) => Math.min(ramp(t, a, inD), 1 - ramp(t, b - outD, outD));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

// ---------------- layout (same as the GROUP BY reel) ----------------
const SEAM = 768;
const SEAM_BIG = 680;
const ENLARGE = { from: 38.9, to: 50.45 };
const OUTRO_ZOOM = 54.15;
const CAP_TOP = 1400, CAP_BOTTOM = 1567;
const OUT_TOP = 1570;

// ---------------- captions ----------------
type Cap = { a: number; b: number; text: string; code?: boolean };
const CAPS: Cap[] = [
  { a: 0.2, b: 3.7, text: "ఒక్కసారి traffic signal దగ్గర wait చేస్తున్నామనుకోండి." },
  { a: 3.95, b: 5.25, text: "మనకు ఒక doubt వచ్చింది." },
  { a: 5.35, b: 7.0, text: "ఈ vehicle owner ఎవరు?" },
  { a: 7.1, b: 9.9, text: "ఈ vehicle కి సంబంధించిన details ఎలా తెలుసుకోవాలి?" },
  { a: 10.05, b: 12.65, text: "మన దగ్గర Vehicles అనే ఒక table ఉందనుకోండి." },
  { a: 12.75, b: 16.65, text: "అందులో Vehicle_ID, Owner_ID, Vehicle_Name ఉన్నాయి." },
  { a: 16.8, b: 19.55, text: "ఇప్పుడు ఒక vehicle కి సంబంధించిన" },
  { a: 19.65, b: 21.15, text: "ఇంకొక vehicle details ని" },
  { a: 21.15, b: 22.3, text: "అదే table నుంచి compare చేయాలంటే?" },
  { a: 22.3, b: 24.45, text: "మళ్లీ ఇంకో table create చేయాలా?" },
  { a: 24.45, b: 25.5, text: "అవసరం లేదు!" },
  { a: 25.6, b: 28.7, text: "అదే table ని రెండు పేర్లతో use చేస్తాం." },
  { a: 28.7, b: 31.4, text: "దీన్నే SELF JOIN అంటాం!" },
  { a: 31.5, b: 32.6, text: "Let's see the query." },
  { a: 32.75, b: 34.75, text: "SELECT A.Vehicle_Name,", code: true },
  { a: 34.75, b: 36.15, text: "B.Vehicle_Name", code: true },
  { a: 36.2, b: 37.55, text: "FROM Vehicles A", code: true },
  { a: 37.55, b: 38.95, text: "JOIN Vehicles B", code: true },
  { a: 39.05, b: 41.95, text: "ON A.Owner_ID = B.Owner_ID;", code: true },
  { a: 42.6, b: 44.6, text: "ఇక్కడ A, B అనేవి same table కి" },
  { a: 44.6, b: 46.25, text: "ఇచ్చిన two different names." },
  { a: 46.35, b: 49.35, text: "అంటే ఒకే table ని మనం రెండుసార్లు use చేస్తున్నాం." },
  { a: 49.5, b: 50.35, text: "Simple కదా!" },
  { a: 50.4, b: 51.25, text: "ఇప్పుడు చెప్పండి," },
  { a: 51.25, b: 54.1, text: "ఒకే table ని దానితోనే join చేయడాన్ని ఏమంటాం?" },
];
const KEYWORDS = ["SELF JOIN", "JOIN", "SELECT", "FROM", "ON", "Vehicles", "Vehicle_ID", "Owner_ID", "Vehicle_Name", "same table", "two different names", "అదే table", "ఒకే table"];
const MONO_KW = new Set(["SELF JOIN", "JOIN", "SELECT", "FROM", "ON", "Vehicle_ID", "Owner_ID", "Vehicle_Name"]);

const renderKeywords = (text: string, code?: boolean) => {
  const parts: React.ReactNode[] = [];
  let rest = text;
  let k = 0;
  while (rest.length) {
    let best = -1;
    let kw = "";
    for (const w of KEYWORDS) {
      const i = rest.indexOf(w);
      if (i >= 0 && (best < 0 || i < best || (i === best && w.length > kw.length))) {
        best = i;
        kw = w;
      }
    }
    if (best < 0) {
      parts.push(<span key={k++}>{rest}</span>);
      break;
    }
    if (best > 0) parts.push(<span key={k++}>{rest.slice(0, best)}</span>);
    parts.push(
      <span key={k++} style={{ color: ACCENT, fontFamily: code || MONO_KW.has(kw) ? MONO : TEXT_FONT, fontWeight: 900 }}>
        {kw}
      </span>,
    );
    rest = rest.slice(best + kw.length);
  }
  return parts;
};

const Captions: React.FC<{ t: number; hide: number }> = ({ t, hide }) => {
  const cap = CAPS.find((c) => t >= c.a && t < c.b);
  if (!cap || hide >= 1) return null;
  const p = ramp(t, cap.a, 0.22);
  const out = 1 - ramp(t, cap.b - 0.12, 0.12);
  const o = Math.min(p, out) * (1 - hide);
  return (
    <div style={{ position: "absolute", left: 40, width: 920, top: CAP_TOP, height: CAP_BOTTOM - CAP_TOP, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div
        style={{
          textAlign: "center",
          color: "white",
          fontFamily: cap.code ? MONO : TEXT_FONT,
          fontWeight: 900,
          fontSize: cap.code ? 50 : 58,
          lineHeight: 1.26,
          textShadow: "0 2px 10px rgba(0,0,0,0.6), 0 1px 2px rgba(0,0,0,0.5)",
          opacity: o,
          transform: `translateY(${(1 - p) * 12}px) scale(${0.96 + 0.04 * p})`,
        }}
      >
        {renderKeywords(cap.text, cap.code)}
      </div>
    </div>
  );
};

// ---------------- face track (for the outro push-in) ----------------
const faceAt = (rt: number) => {
  const f = FACES as number[][];
  let i = 0;
  while (i < f.length - 1 && f[i + 1][0] <= rt) i++;
  const a = f[i];
  const b = f[Math.min(i + 1, f.length - 1)];
  const k = b[0] === a[0] ? 0 : Math.min(1, Math.max(0, (rt - a[0]) / (b[0] - a[0])));
  return { x: a[1] + (b[1] - a[1]) * k, y: a[2] + (b[2] - a[2]) * k };
};
const smoothFace = (rt: number) => {
  let x = 0, y = 0, n = 0;
  for (let d = -0.75; d <= 0.75; d += 0.25) {
    const p = faceAt(Math.max(0, rt + d));
    x += p.x; y += p.y; n++;
  }
  return { x: x / n, y: y / n };
};

// ---------------- Workbench pieces ----------------
const TITLE_H = 42, TOOL_H = 52;
const BODY = TITLE_H + TOOL_H;
const C = {
  win: "#1e1f22", title: "#2b2d31", tool: "#26282c", gutter: "#6b7078", text: "#e8eaed",
  col: "#7fd1ff", punct: "#a8adb5", grid: "#36393f", head: "#2d3035", muted: "#8f949c",
  red: "#ff6b6b", green: "#7BE495",
};
const OWNER_COL: Record<string, string> = { "101": "#4FD1C5", "102": "#B39DFF", "103": "#7BE495" };

type Tok = { s: string; c: string };
const CodeLine: React.FC<{ toks: Tok[]; n: number; size: number; caret?: boolean; t: number }> = ({ toks, n, size, caret, t }) => {
  let left = n;
  const out: React.ReactNode[] = [];
  toks.forEach((tk, i) => {
    if (left <= 0) return;
    const s = tk.s.slice(0, left);
    left -= s.length;
    out.push(<span key={i} style={{ color: tk.c, fontWeight: tk.c === ACCENT ? 700 : 400 }}>{s}</span>);
  });
  const blink = Math.floor(t * 2.2) % 2 === 0;
  return (
    <span style={{ fontFamily: MONO, fontSize: size, whiteSpace: "pre" }}>
      {out}
      {caret ? <span style={{ display: "inline-block", width: 3, height: size * 1.1, marginLeft: 1, background: blink ? "#e8eaed" : "transparent", verticalAlign: "middle" }} /> : null}
    </span>
  );
};

const Pointer: React.FC<{ x: number; y: number; click?: number }> = ({ x, y, click = 0 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0, zIndex: 5 }}>
    {click > 0 && click < 1 ? (
      <div style={{ position: "absolute", left: -30 * (0.4 + click), top: -30 * (0.4 + click), width: 60 * (0.4 + click), height: 60 * (0.4 + click), borderRadius: "50%", border: `3px solid ${ACCENT}`, opacity: 1 - click }} />
    ) : null}
    <svg width="34" height="44" viewBox="0 0 30 40" style={{ position: "absolute", left: -3, top: -2 }}>
      <path d="M2 2 L2 32 L10 25 L15 37 L20 35 L15 23 L26 23 Z" fill="white" stroke="#111" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  </div>
);
const PTR: [number, number, number][] = [
  [0, 980, 560], [12.9, 980, 560], [13.5, 160, 185], [14.2, 160, 185], [14.6, 420, 185], [15.4, 420, 185], [15.8, 760, 185],
  [16.9, 760, 185], [17.6, 760, 245], [19.8, 760, 245], [20.5, 760, 369], [25.4, 760, 369], [26.0, 980, 560], [33.2, 980, 560],
  [34.0, 640, 150], [37.3, 430, 220], [38.7, 430, 290], [41.6, 760, 360], [43.3, 400, 220], [44.3, 400, 290], [45.8, 126, 68],
  [46.4, 126, 68], [47.4, 980, 600], [99, 980, 600],
];
const ptrAt = (t: number) => {
  let i = 0;
  while (i < PTR.length - 1 && PTR[i + 1][0] <= t) i++;
  const a = PTR[i];
  const b = PTR[Math.min(i + 1, PTR.length - 1)];
  if (a === b || t <= a[0]) return { x: a[1], y: a[2] };
  const k = smooth(Math.min(1, (t - a[0]) / (b[0] - a[0])));
  return { x: lerp(a[1], b[1], k), y: lerp(a[2], b[2], k) };
};

const Icon: React.FC<{ kind: "folder" | "save" | "bolt" | "boltCur" | "stop"; hot?: number }> = ({ kind, hot = 0 }) => {
  const col = "#c9ccd1";
  return (
    <div style={{ width: 44, height: 38, borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center", background: hot > 0 ? `rgba(255,181,71,${0.3 * hot})` : "transparent" }}>
      <svg width="28" height="28" viewBox="0 0 24 24">
        {kind === "folder" && <path d="M3 6h7l2 2h9v11H3z" fill="none" stroke={col} strokeWidth="1.8" />}
        {kind === "save" && <path d="M4 4h13l3 3v13H4zM8 4v5h8V4M8 20v-6h8v6" fill="none" stroke={col} strokeWidth="1.8" />}
        {kind === "bolt" && <path d="M13 2 4 14h7l-1 8 9-12h-7z" fill="#f2c94c" stroke="#b8901f" strokeWidth="1" />}
        {kind === "boltCur" && (<><path d="M11 2 3 13h6l-1 7 8-11h-6z" fill="#f2c94c" stroke="#b8901f" strokeWidth="1" /><path d="M17 13v8M14 17h6" stroke={col} strokeWidth="1.8" /></>)}
        {kind === "stop" && <circle cx="12" cy="12" r="7" fill="none" stroke={col} strokeWidth="1.8" />}
      </svg>
    </div>
  );
};
const hexRgb = (h: string) => {
  const n = parseInt(h.slice(1), 16);
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
};


// ---- view 0: question (thumbnail) + traffic-signal intro ----
const TrafficLight: React.FC<{ o: number; t: number }> = ({ o, t }) => {
  const green = t > 3.3;
  return (
    <svg width="90" height="210" viewBox="0 0 90 210" style={{ opacity: o }}>
      <rect x="10" y="5" width="70" height="200" rx="18" fill="#2a2d33" stroke="#4a4d55" strokeWidth="3" />
      <circle cx="45" cy="45" r="22" fill={green ? "#4a2222" : "#ff5f57"} />
      <circle cx="45" cy="105" r="22" fill="#4a4222" />
      <circle cx="45" cy="165" r="22" fill={green ? "#28c840" : "#1f3a24"} />
    </svg>
  );
};
const Car: React.FC<{ o: number }> = ({ o }) => (
  <svg width="300" height="150" viewBox="0 0 300 150" style={{ opacity: o, transform: `translateX(${(1 - o) * 40}px)` }}>
    <path d="M30 95 L55 50 Q62 38 78 38 L200 38 Q216 38 226 50 L258 95 Z" fill="#4FD1C5" />
    <rect x="15" y="88" width="270" height="34" rx="12" fill="#4FD1C5" />
    <path d="M70 52 L92 52 L92 88 L52 88 Z M104 52 L190 52 L190 88 L104 88 Z M202 52 L216 52 L238 88 L202 88 Z" fill="#1e1f22" opacity="0.75" />
    <circle cx="75" cy="124" r="20" fill="#141414" /><circle cx="225" cy="124" r="20" fill="#141414" />
    <rect x="115" y="98" width="70" height="20" rx="3" fill="#fff" />
    <text x="150" y="113" textAnchor="middle" fontFamily={MONO} fontWeight={700} fontSize="13" fill="#141414">TS09 AB 1234</text>
  </svg>
);
const QuestionView: React.FC<{ t: number }> = ({ t }) => {
  const tl = ramp(t, 1.0, 0.4);
  const car = ramp(t, 4.0, 0.45);
  const owner = ramp(t, 5.4, 0.4);
  const det = ramp(t, 7.2, 0.4);
  return (
    <div style={{ position: "absolute", inset: 0, padding: "30px 48px" }}>
      <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 36, letterSpacing: "0.16em", color: ACCENT }}>SQL INTERVIEW QUESTION</div>
      <div style={{ marginTop: 18, fontFamily: INTER, fontWeight: 900, fontSize: 104, lineHeight: 1.04, letterSpacing: "-0.01em", color: "white", borderLeft: `10px solid ${ACCENT}`, paddingLeft: 30 }}>
        What is a <span style={{ color: ACCENT }}>SELF JOIN</span>?
      </div>
      <div style={{ position: "absolute", left: 48, top: 300, display: "flex", alignItems: "flex-end", gap: 34 }}>
        <TrafficLight o={tl} t={t} />
        <Car o={car} />
        <div style={{ display: "flex", flexDirection: "column", gap: 12, marginBottom: 14 }}>
          <span style={{ opacity: owner, fontFamily: INTER, fontWeight: 900, fontSize: 34, color: "#141414", background: ACCENT, padding: "6px 16px", borderRadius: 10 }}>Owner = ?</span>
          <span style={{ opacity: det, fontFamily: INTER, fontWeight: 800, fontSize: 30, color: C.text, background: "#2a2d33", border: "1.5px solid #4a4d55", padding: "6px 16px", borderRadius: 10 }}>Details = ?</span>
        </div>
      </div>
    </div>
  );
};

// ---- view 1: the Vehicles table -> two aliases ----
const VEH: [string, string, string][] = [["1", "101", "Swift"], ["2", "102", "Activa"], ["3", "101", "Splendor"], ["4", "103", "Innova"], ["5", "102", "Creta"]];
const TB = { top: 14, labelH: 44, headH: 56, rowH: 62 };
const RY = (i: number) => TB.top + TB.labelH + TB.headH + i * TB.rowH;

const VehTable: React.FC<{ x: number; cols: number[]; label: React.ReactNode; t: number; appear: number; rowsAt: number; colHi: number[]; ownerTint: number; rowHi?: (i: number) => number; font?: number }> = ({ x, cols, label, t, appear, rowsAt, colHi, ownerTint, rowHi, font = 31 }) => {
  const cx = cols.map((_, i) => x + cols.slice(0, i).reduce((a, b) => a + b, 0));
  const w = cols.reduce((a, b) => a + b, 0);
  return (
    <div style={{ opacity: appear, transform: `translateY(${(1 - appear) * 14}px)` }}>
      <div style={{ position: "absolute", left: x, top: TB.top, width: w, height: TB.labelH, display: "flex", alignItems: "center", gap: 10, fontFamily: INTER, fontWeight: 800, fontSize: 27, color: C.text }}>
        <svg width="24" height="24" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke={C.col} strokeWidth="1.8" /><path d="M3 9h18M9 9v11" stroke={C.col} strokeWidth="1.8" /></svg>
        {label}
      </div>
      {["Vehicle_ID", "Owner_ID", "Vehicle_Name"].map((h, c) => (
        <div key={h} style={{ position: "absolute", left: cx[c], top: TB.top + TB.labelH, width: cols[c], height: TB.headH, background: colHi[c] ? `rgba(255,181,71,${0.22 * colHi[c]})` : C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 14, fontFamily: INTER, fontWeight: 700, fontSize: font * 0.74, color: colHi[c] > 0.5 ? ACCENT : C.text }}>{h}</div>
      ))}
      {VEH.map((r, i) => {
        const hi = rowHi ? rowHi(i) : 0;
        return (
          <div key={i} style={{ opacity: ramp(t, rowsAt + i * 0.12, 0.3) }}>
            <div style={{ position: "absolute", left: x, top: RY(i), width: w, height: TB.rowH, background: hi ? `rgba(255,181,71,${0.16 * hi})` : i % 2 ? "rgba(255,255,255,0.03)" : "transparent" }} />
            {r.map((v, c) => {
              const col = OWNER_COL[r[1]];
              return (
                <div key={c} style={{ position: "absolute", left: cx[c], top: RY(i), width: cols[c], height: TB.rowH, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 14, fontFamily: c < 2 ? MONO : INTER, fontSize: font, color: C.text, fontWeight: hi > 0.5 ? 700 : 400 }}>
                  {c === 1 ? <span style={{ padding: "0 8px", borderRadius: 6, fontWeight: 700, background: `rgba(${hexRgb(col)},${0.22 * ownerTint})`, color: ownerTint > 0.5 ? col : C.text }}>{v}</span> : v}
                </div>
              );
            })}
          </div>
        );
      })}
      {colHi.map((o, c) => <div key={c} style={{ position: "absolute", left: cx[c] + 2, top: TB.top + TB.labelH + 2, width: cols[c] - 4, height: TB.headH + 5 * TB.rowH - 4, border: `3px solid ${ACCENT}`, borderRadius: 10, opacity: o }} />)}
    </div>
  );
};

const TableView: React.FC<{ t: number }> = ({ t }) => {
  const single = 1 - ramp(t, 25.6, 0.45);
  const dual = ramp(t, 25.8, 0.5);
  const idHi = win(t, 13.55, 16.6, 0.3, 0.3);
  const owHi = win(t, 14.25, 16.6, 0.3, 0.3);
  const nmHi = win(t, 15.55, 16.6, 0.3, 0.3);
  const ownerTint = ramp(t, 17.5, 0.4);
  const r0 = win(t, 17.4, 25.5, 0.3, 0.3);
  const r2 = win(t, 19.7, 25.5, 0.3, 0.3);
  const arrow = ramp(t, 20.4, 0.6);
  const ghost = win(t, 22.3, 25.55, 0.4, 0.3);
  const cross = ramp(t, 24.45, 0.3);
  const sj = ramp(t, 28.75, 0.4);
  // single table: x 24..1056
  const cols = [240, 240, 552];
  const arrowX = 24 + 240 + 240 + 300;
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {single > 0 ? (
        <div style={{ position: "absolute", inset: 0, opacity: single }}>
          <VehTable x={24} cols={cols} label="Vehicles" t={t} appear={ramp(t, 10.2, 0.45)} rowsAt={10.35} colHi={[idHi, owHi, nmHi]} ownerTint={ownerTint} rowHi={(i) => (i === 0 ? r0 : i === 2 ? r2 : 0)} />
          <svg width={1080} height={520} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
            <path d={`M${arrowX} ${RY(0) + 31} C ${arrowX + 140} ${RY(0) + 40}, ${arrowX + 140} ${RY(2) + 22}, ${arrowX + 6} ${RY(2) + 31}`} stroke={ACCENT} strokeWidth={4} fill="none" strokeDasharray={300} strokeDashoffset={300 * (1 - arrow)} opacity={r2} />
            {arrow > 0.95 ? <text x={arrowX - 12} y={RY(1) + 40} textAnchor="end" fill={ACCENT} fontFamily={INTER} fontWeight={800} fontSize={26} opacity={r2}>same owner (101)</text> : null}
          </svg>
          <div style={{ position: "absolute", left: 0, right: 0, top: RY(5) + 14, textAlign: "center", opacity: ghost }}>
            <span style={{ position: "relative", display: "inline-block", fontFamily: MONO, fontWeight: 700, fontSize: 30, color: C.muted, border: `2px dashed ${C.muted}`, padding: "6px 18px", borderRadius: 10 }}>
              + CREATE TABLE Vehicles_copy ?
              <span style={{ position: "absolute", left: -6, right: -6, top: "50%", height: 5, background: C.red, transform: `scaleX(${cross})`, transformOrigin: "left" }} />
            </span>
            <span style={{ marginLeft: 16, opacity: cross, fontFamily: INTER, fontWeight: 900, fontSize: 30, color: C.red }}>Not needed!</span>
          </div>
        </div>
      ) : null}
      {dual > 0 ? (
        <div style={{ position: "absolute", inset: 0, opacity: dual }}>
          <VehTable x={20} cols={[130, 150, 230]} label={<span>Vehicles <span style={{ color: "#141414", background: ACCENT, padding: "0 10px", borderRadius: 6, fontFamily: MONO }}>A</span></span>} t={t} appear={1} rowsAt={-1} colHi={[0, 0, 0]} ownerTint={1} font={27} />
          <VehTable x={548} cols={[130, 150, 230]} label={<span>Vehicles <span style={{ color: "#141414", background: C.col, padding: "0 10px", borderRadius: 6, fontFamily: MONO }}>B</span></span>} t={t} appear={ramp(t, 26.3, 0.4)} rowsAt={26.3} colHi={[0, 0, 0]} ownerTint={1} font={27} />
          <div style={{ position: "absolute", left: 0, right: 0, top: RY(5) + 12, textAlign: "center", opacity: ramp(t, 26.8, 0.4) }}>
            <span style={{ fontFamily: INTER, fontWeight: 800, fontSize: 28, color: C.text }}>same table, <span style={{ color: ACCENT }}>two names</span></span>
            <span style={{ marginLeft: 22, opacity: sj, display: "inline-block", transform: `scale(${0.85 + 0.15 * sj})`, background: ACCENT, color: "#141414", fontFamily: MONO, fontWeight: 900, fontSize: 36, padding: "4px 18px", borderRadius: 12 }}>SELF JOIN</span>
          </div>
        </div>
      ) : null}
    </div>
  );
};

// ---- view 2: query ----
const K = ACCENT;
const LINES: Tok[][] = [
  [{ s: "SELECT", c: K }, { s: " A", c: C.text }, { s: ".Vehicle_Name", c: C.col }, { s: ", ", c: C.punct }, { s: "B", c: C.text }, { s: ".Vehicle_Name", c: C.col }],
  [{ s: "FROM", c: K }, { s: " Vehicles A", c: C.text }],
  [{ s: "JOIN", c: K }, { s: " Vehicles B", c: C.text }],
  [{ s: "ON", c: K }, { s: " A", c: C.text }, { s: ".Owner_ID", c: C.col }, { s: " = ", c: C.punct }, { s: "B", c: C.text }, { s: ".Owner_ID", c: C.col }, { s: ";", c: C.punct }],
];
const TYPE: [number, number][][] = [
  [[0, 32.95], [7, 33.3], [7, 33.32], [23, 34.6], [23, 34.9], [37, 36.0]],
  [[0, 36.25], [5, 36.55], [5, 36.75], [15, 37.4]],
  [[0, 37.62], [5, 37.95], [5, 38.0], [15, 38.75]],
  [[0, 39.1], [3, 39.45], [3, 39.6], [13, 40.6], [13, 40.85], [16, 41.1], [16, 41.4], [27, 41.9]],
];
const typedChars = (t: number, sched: [number, number][]) => {
  if (t <= sched[0][1]) return 0;
  for (let i = 0; i < sched.length - 1; i++) {
    const [c0, t0] = sched[i];
    const [c1, t1] = sched[i + 1];
    if (t < t1) return Math.floor(c0 + (c1 - c0) * ((t - t0) / Math.max(0.001, t1 - t0)));
  }
  return sched[sched.length - 1][0];
};
const CODE_SIZE = 38;
const CH = CODE_SIZE * 0.6;
const CODE_X = 90;
const LINE_Y = (i: number) => 30 + i * 70;
const Box: React.FC<{ line: number; from: number; len: number; o: number; strong?: boolean; color?: string }> = ({ line, from, len, o, strong, color = ACCENT }) =>
  o <= 0 ? null : (
    <div style={{ position: "absolute", left: CODE_X + from * CH - 8, top: LINE_Y(line) - 8, width: len * CH + 16, height: CODE_SIZE * 1.45, borderRadius: 9, background: `rgba(${hexRgb(color)},${0.18 * o})`, border: strong ? `3px solid rgba(${hexRgb(color)},${o})` : "none" }} />
  );

const EditorView: React.FC<{ t: number }> = ({ t }) => {
  const n = TYPE.map((s) => typedChars(t, s));
  let current = 0;
  n.forEach((v, i) => { if (v > 0) current = i; });
  const z = 1 + 0.08 * Math.min(sramp(t, 42.65, 0.6), 1 - sramp(t, 45.8, 0.3));
  const alias = win(t, 42.7, 46.3, 0.35, 0.3);
  const lab = ramp(t, 44.6, 0.35);
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: "0px 0px" }}>
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div key={i} style={{ position: "absolute", left: 0, width: 60, top: LINE_Y(i) + 6, textAlign: "right", color: i === current ? "#c9ccd1" : C.gutter, fontFamily: MONO, fontSize: 26 }}>{i + 1}</div>
        ))}
        <div style={{ position: "absolute", left: 72, top: LINE_Y(current) - 12, width: 1080, height: 70, background: "rgba(255,255,255,0.035)" }} />
        <Box line={0} from={0} len={6} o={win(t, 32.95, 34.2)} />
        <Box line={1} from={0} len={4} o={win(t, 36.25, 37.2)} />
        <Box line={2} from={0} len={4} o={win(t, 37.62, 38.6)} />
        <Box line={3} from={0} len={2} o={win(t, 39.1, 40.0)} />
        <Box line={1} from={5} len={10} o={alias} strong />
        <Box line={2} from={5} len={10} o={alias} strong color={C.col} />
        <Box line={1} from={14} len={1} o={alias} />
        {alias > 0 ? (
          <div style={{ position: "absolute", left: CODE_X + 17 * CH, top: LINE_Y(1) + 10, opacity: lab * alias, transform: `translateY(${(1 - lab) * 8}px)`, background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 900, fontSize: 28, padding: "8px 16px", borderRadius: 10, lineHeight: 1.2 }}>
            same table,<br />two names: A &amp; B
          </div>
        ) : null}
        {LINES.map((toks, i) => (
          <div key={i} style={{ position: "absolute", left: CODE_X, top: LINE_Y(i) }}>
            <CodeLine toks={toks} n={n[i]} size={CODE_SIZE} caret={i === current && t < 45.8} t={t} />
          </div>
        ))}
      </div>
    </div>
  );
};

// ---- view 3: result (all pairs with the same Owner_ID) ----
const PAIRS: [string, string, string][] = [];
VEH.forEach((a) => VEH.forEach((b) => { if (a[1] === b[1]) PAIRS.push([a[2], b[2], a[1]]); }));
const ResultView: React.FC<{ t: number }> = ({ t }) => {
  const run = ramp(t, 46.4, 0.3);
  const twice = ramp(t, 47.5, 0.4);
  const gridTop = 134;
  const rh = 42;
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {LINES.map((toks, i) => (
        <div key={i} style={{ position: "absolute", left: 0, top: 8 + i * 29, display: "flex" }}>
          <span style={{ width: 60, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 18, marginRight: 30, marginTop: 3 }}>{i + 1}</span>
          <CodeLine toks={toks} n={99} size={21} t={t} />
        </div>
      ))}
      <div style={{ position: "absolute", left: 0, right: 0, top: gridTop - 10, height: 44, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 24, fontFamily: INTER, fontSize: 22, color: C.muted, borderTop: `1px solid ${C.grid}`, borderBottom: `1px solid ${C.grid}`, opacity: run }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <div style={{ flex: 1 }} />
        <span style={{ color: C.green, fontWeight: 800, opacity: twice }}>✓ {PAIRS.length} rows · same Owner_ID</span>
      </div>
      {["A.Vehicle_Name", "B.Vehicle_Name", "Owner_ID"].map((h, c) => (
        <div key={h} style={{ position: "absolute", left: [40, 420, 800][c], top: gridTop + 40, width: [380, 380, 240][c], height: 50, background: C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 20, fontFamily: MONO, fontWeight: 700, fontSize: 25, color: c === 0 ? ACCENT : c === 1 ? C.col : C.muted, opacity: run }}>{h}</div>
      ))}
      {PAIRS.map((p, i) => {
        const a = ramp(t, 46.6 + i * 0.1, 0.25);
        const diff = p[0] !== p[1];
        const col = OWNER_COL[p[2]];
        const y = gridTop + 90 + i * rh;
        return (
          <div key={i} style={{ opacity: a * (diff ? 1 : 1 - 0.45 * twice) }}>
            <div style={{ position: "absolute", left: 40, top: y, width: 1000, height: rh, background: diff ? `rgba(${hexRgb(col)},${0.16 * twice})` : "transparent" }} />
            <div style={{ position: "absolute", left: 22, top: y, width: 7, height: rh, background: col }} />
            {[p[0], p[1], p[2]].map((v, c) => (
              <div key={c} style={{ position: "absolute", left: [40, 420, 800][c], top: y, width: [380, 380, 240][c], height: rh, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 20, fontFamily: c === 2 ? MONO : INTER, fontSize: 29, fontWeight: diff && twice > 0.5 && c < 2 ? 800 : 500, color: c === 2 ? col : C.text }}>{v}</div>
            ))}
          </div>
        );
      })}
    </div>
  );
};

// ---- view 4: challenge ----
const ChallengeView: React.FC<{ t: number }> = ({ t }) => {
  const q = ramp(t, 50.45, 0.45);
  const hi = ramp(t, 51.3, 0.35);
  const qm = ramp(t, 52.9, 0.4);
  const pulse = 1 + 0.05 * Math.sin(Math.max(0, t - 52.9) * 6);
  return (
    <div style={{ position: "absolute", inset: 0, padding: "0 50px" }}>
      <div style={{ marginTop: 34, opacity: q, fontFamily: INTER, fontWeight: 900, fontSize: 28, letterSpacing: "0.18em", color: ACCENT }}>INTERVIEW CHALLENGE</div>
      <div style={{ marginTop: 16, opacity: q, transform: `translateY(${(1 - q) * 12}px)`, fontFamily: INTER, fontWeight: 900, fontSize: 62, lineHeight: 1.14, color: "white" }}>
        Joining a table with <span style={{ color: hi > 0.5 ? ACCENT : "white" }}>ITSELF</span> is called?
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 310, textAlign: "center", opacity: qm }}>
        <span style={{ display: "inline-block", transform: `scale(${pulse})`, background: ACCENT, color: "#141414", fontFamily: MONO, fontWeight: 900, fontSize: 80, padding: "4px 30px", borderRadius: 16 }}>? JOIN</span>
      </div>
    </div>
  );
};

// ---- Action Output pane ----
const OutputPane: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const rows = [
    { at: -1, n: 1, time: "01:15:52", sql: "USE traffic_db", msg: "0 row(s) affected" },
    { at: 10.2, n: 2, time: "01:16:10", sql: "SELECT * FROM Vehicles", msg: "5 row(s) returned" },
    { at: 46.4, n: 3, time: "01:16:46", sql: "SELECT A.Vehicle_Name, B.Vehicle_Name FROM Vehicles A JOIN Vehicles B ON A.Owner_ID = B.Owner_ID", msg: `${PAIRS.length} row(s) returned` },
  ];
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: "#1a1b1e", borderTop: `1px solid ${C.grid}` }}>
      <div style={{ height: 44, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 18, fontFamily: INTER, fontSize: 21, color: C.muted, borderBottom: `1px solid ${C.grid}` }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Output</span>
        <span>Action Output ▾</span>
      </div>
      <div style={{ display: "flex", padding: "8px 24px", fontFamily: INTER, fontSize: 18, color: C.muted }}>
        <span style={{ width: 70 }}>#</span><span style={{ width: 130 }}>Time</span><span style={{ flex: 1 }}>Action</span><span style={{ width: 230 }}>Message</span>
      </div>
      {rows.map((r) => (
        <div key={r.n} style={{ display: "flex", alignItems: "center", padding: "12px 24px", fontFamily: MONO, fontSize: 21, color: C.text, opacity: ramp(t, r.at, 0.3), borderTop: `1px solid ${C.grid}` }}>
          <span style={{ width: 70, color: C.green }}>✓ {r.n}</span>
          <span style={{ width: 130, color: C.muted }}>{r.time}</span>
          <span style={{ flex: 1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", paddingRight: 16 }}>{r.sql}</span>
          <span style={{ width: 230, color: C.muted }}>{r.msg}</span>
        </div>
      ))}
    </div>
  );
};

const Workbench: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const views: { from: number; to: number; el: React.ReactNode }[] = [
    { from: -1, to: 10.1, el: <QuestionView t={t} /> },
    { from: 10.1, to: 31.5, el: <TableView t={t} /> },
    { from: 31.5, to: 46.35, el: <EditorView t={t} /> },
    { from: 46.35, to: 50.45, el: <ResultView t={t} /> },
    { from: 50.45, to: 99, el: <ChallengeView t={t} /> },
  ];
  const tab = t < 10.1 ? "Interview Q" : t < 31.5 ? "traffic_db · Vehicles" : t < 50.45 ? "SQL File 1*" : "Interview Q";
  const ptr = ptrAt(t);
  const click = t > 45.85 && t < 46.45 ? (t - 45.85) / 0.6 : 0;
  const boltHot = win(t, 45.6, 46.7, 0.2, 0.3);
  const contentH = CAP_TOP - 8 - (top + BODY);
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: C.win, overflow: "hidden" }}>
      <div style={{ height: TITLE_H, background: C.title, display: "flex", alignItems: "center", padding: "0 22px", gap: 10 }}>
        {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 15, height: 15, borderRadius: 8, background: c }} />)}
        <div style={{ marginLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 21, color: "#c9ccd1" }}>MySQL Workbench</div>
        <div style={{ marginLeft: 10, fontFamily: INTER, fontSize: 20, color: C.muted }}>— Local instance 3306 · traffic_db</div>
      </div>
      <div style={{ height: TOOL_H, background: C.tool, display: "flex", alignItems: "center", padding: "0 14px", gap: 4, borderBottom: `1px solid ${C.grid}` }}>
        <Icon kind="folder" /><Icon kind="save" /><Icon kind="bolt" hot={boltHot} /><Icon kind="boltCur" /><Icon kind="stop" />
        <div style={{ marginLeft: 18, background: C.win, color: C.text, fontFamily: INTER, fontSize: 21, padding: "9px 18px", borderRadius: "8px 8px 0 0", marginTop: 12 }}>{tab}</div>
      </div>
      <div style={{ position: "absolute", left: 0, top: BODY, width: 1080, height: contentH, overflow: "hidden" }}>
        {views.map((v, i) => {
          const o = Math.min(v.from < 0 ? 1 : ramp(t, v.from, 0.3), 1 - ramp(t, v.to - 0.2, 0.2));
          if (o <= 0) return null;
          return <div key={i} style={{ position: "absolute", inset: 0, opacity: o }}>{v.el}</div>;
        })}
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: CAP_TOP - 8 - top, height: 1, background: C.grid }} />
      {t > 12.8 && t < 47.5 && !(t > 25.5 && t < 33.0) ? <Pointer x={ptr.x} y={ptr.y} click={click} /> : null}
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const o = ramp(t, 54.35, 0.45);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1150, opacity: o, transform: `translateY(${(1 - o) * 24}px)`, background: "rgba(17,19,23,0.86)", borderRadius: 26, padding: "30px 40px 34px", borderLeft: `7px solid ${ACCENT}` }}>
      <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 64, lineHeight: 1.12, color: "white" }}>
        <span style={{ color: ACCENT }}>Comment</span> your answer!
      </div>
      <div style={{ marginTop: 8, fontFamily: INTER, fontWeight: 800, fontSize: 38, color: "white" }}>
        Follow for more <span style={{ fontFamily: MONO, color: ACCENT }}>SQL</span> interview questions
      </div>
    </div>
  );
};

// ---------------- main ----------------
export const SelfJoinReel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rt = frame / fps;
  const t = outToSrc(rt);
  const big = Math.min(sramp(t, ENLARGE.from, 0.6), 1 - sramp(t, ENLARGE.to - 0.6, 0.6));
  const outro = sramp(t, OUTRO_ZOOM, 0.6);
  const seam = lerp(lerp(SEAM, SEAM_BIG, big), 1920, outro);
  const shift = lerp(lerp(180, 230, big), 0, outro);
  const { x: fx, y: fy } = smoothFace(rt);
  const push = 1 + 0.08 * sramp(t, OUTRO_ZOOM + 0.1, 1.6);
  const segIdx = (SEGS as number[][]).reduce((k, sg, i) => (rt >= sg[1] ? i : k), 0);
  const cutZoom = segIdx % 2 === 1 ? 1.06 : 1.0;
  return (
    <AbsoluteFill style={{ background: C.win }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: seam, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 0, top: -shift, width: 1080, height: 1920, transform: `scale(${push * cutZoom})`, transformOrigin: `${fx}px ${fy}px` }}>
          <OffthreadVideo src={staticFile("sqlselfjoin/video.mp4")} style={{ width: 1080, height: 1920 }} />
        </div>
      </div>
      {seam < 1919 ? <Workbench t={t} top={seam} /> : null}
      {seam < 1919 ? <OutputPane t={t} top={Math.max(OUT_TOP, seam)} /> : null}
      <Captions t={t} hide={outro} />
      <EndCard t={t} />
    </AbsoluteFill>
  );
};
