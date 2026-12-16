import React from "react";
import {
  AbsoluteFill,
  Easing,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont } from "@remotion/fonts";
import FACES from "./sqlFaces.json";

const TELUGU = "ReelTelugu";
const INTER = "ReelInter";
const MONO = "ReelMono";
loadFont({ family: TELUGU, url: staticFile("fonts/telugu.woff2"), weight: "100 900", unicodeRange: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" });
loadFont({ family: INTER, url: staticFile("fonts/inter.woff2"), weight: "100 900" });
loadFont({ family: MONO, url: staticFile("fonts/mono.woff2"), weight: "100 900" });

// All times below are SOURCE seconds; the rough cut starts at source 0.30.
const OFF = 0.3;
const ACCENT = "#FFB547"; // one accent: warm amber
const TEXT_FONT = `${INTER}, ${TELUGU}, sans-serif`;

const ease = Easing.out(Easing.cubic);
const smooth = Easing.inOut(Easing.cubic);
const ramp = (t: number, a: number, dur = 0.45) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const sramp = (t: number, a: number, dur = 0.6) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: smooth });
const win = (t: number, a: number, b: number, inD = 0.45, outD = 0.3) =>
  Math.min(ramp(t, a, inD), 1 - ramp(t, b - outD, outD));
const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

// ---------------- layout ----------------
// TOP: talking head (40% = 768 px). BOTTOM: Workbench (60% = 1152 px), edge to edge.
// While SQL keywords are explained, the Workbench grows to ~65% (seam 680).
// After "Comment your answer" the face zooms to full screen.
const SEAM = 768;
const SEAM_BIG = 680;
const ENLARGE = { from: 33.75, to: 48.45 };
const OUTRO_ZOOM = 56.55;
const CAP_TOP = 1428, CAP_BOTTOM = 1562; // caption band inside the Workbench section
const OUT_TOP = 1570; // "Action Output" pane to the bottom edge

// ---------------- captions (user's script, timed to the speech) ----------------
type Cap = { a: number; b: number; text: string; code?: boolean };
const CAPS: Cap[] = [
  { a: 0.37, b: 4.05, text: "How do you find the total salary paid to each department?" },
  { a: 4.17, b: 6.9, text: "మరి ఒక్కో department salary ఎలా calculate చేయాలి?" },
  { a: 7.2, b: 9.5, text: "Let's understand!" },
  { a: 9.77, b: 11.9, text: "మన దగ్గర ఒక Employees table ఉంది." },
  { a: 12.0, b: 15.4, text: "అందులో HR, Sales, IT departments employees ఉన్నారు." },
  { a: 15.57, b: 17.3, text: "ఇప్పుడు ప్రతి department కి" },
  { a: 17.3, b: 19.55, text: "ఎంత salary ఇస్తున్నారో తెలుసుకోవాలి." },
  { a: 19.7, b: 21.9, text: "అందుకోసం మనం GROUP BY use చేస్తాం." },
  { a: 22.0, b: 24.2, text: "అంటే same department కి చెందిన" },
  { a: 24.2, b: 26.75, text: "employees అందరినీ ఒక group గా చేస్తుంది." },
  { a: 26.85, b: 27.95, text: "Let's see the query!" },
  { a: 27.95, b: 31.0, text: "SELECT Department, SUM(Salary)", code: true },
  { a: 31.0, b: 32.35, text: "FROM Employees", code: true },
  { a: 32.35, b: 33.9, text: "GROUP BY Department;", code: true },
  { a: 33.97, b: 37.1, text: "ఇక్కడ SUM అంటే total salary calculate చేస్తుంది." },
  { a: 37.2, b: 38.5, text: "GROUP BY Department అంటే" },
  { a: 38.5, b: 41.85, text: "department ఆధారంగా employees ని group చేస్తుంది." },
  { a: 41.97, b: 43.5, text: "అంటే HR కి ఎంత," },
  { a: 43.5, b: 45.9, text: "Sales కి ఎంత, IT కి ఎంత" },
  { a: 45.9, b: 47.65, text: "salary వెళ్తుందో separate గా వస్తుంది." },
  { a: 47.7, b: 48.6, text: "Simple కదా!" },
  { a: 48.7, b: 49.9, text: "Now tell me," },
  { a: 49.9, b: 52.8, text: "department-wise average salary కావాలంటే" },
  { a: 52.9, b: 55.1, text: "SUM బదులు ఏ function use చేస్తాం?" },
  { a: 55.2, b: 56.55, text: "Comment your answer!" },
];
// highlighted terms (case-insensitive for words); longest match wins
const KEYWORDS = ["GROUP BY", "SUM(Salary)", "SUM", "SELECT", "FROM", "AVG", "Department", "Salary"];
const MONO_KW = new Set(["GROUP BY", "SUM(Salary)", "SUM", "SELECT", "FROM", "AVG"]);

const renderKeywords = (text: string, code?: boolean) => {
  const parts: React.ReactNode[] = [];
  let rest = text;
  let k = 0;
  while (rest.length) {
    let best = -1;
    let kw = "";
    const low = rest.toLowerCase();
    for (const w of KEYWORDS) {
      const i = MONO_KW.has(w) ? rest.indexOf(w) : low.indexOf(w.toLowerCase());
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
    const word = rest.slice(best, best + kw.length);
    parts.push(
      <span key={k++} style={{ color: ACCENT, fontFamily: code || MONO_KW.has(kw) ? MONO : TEXT_FONT, fontWeight: 700 }}>
        {word}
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
    <div style={{ position: "absolute", left: 50, width: 900, top: CAP_TOP, height: CAP_BOTTOM - CAP_TOP, display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div
        style={{
          textAlign: "center",
          color: "white",
          fontFamily: cap.code ? MONO : TEXT_FONT,
          fontWeight: 700,
          fontSize: cap.code ? 46 : 46,
          lineHeight: 1.36,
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

// ---------------- face light ----------------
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

const FaceLight: React.FC<{ fx: number; fy: number }> = ({ fx: x, fy: y }) => (
  <>
    <AbsoluteFill
      style={{
        mixBlendMode: "soft-light",
        background: `radial-gradient(ellipse 470px 580px at ${x}px ${y + 20}px, rgba(255,243,226,0.7) 0%, rgba(255,243,226,0.3) 45%, rgba(255,243,226,0) 78%)`,
      }}
    />
    <AbsoluteFill
      style={{
        mixBlendMode: "screen",
        background: `radial-gradient(ellipse 560px 680px at ${x}px ${y}px, rgba(255,236,214,0.11) 0%, rgba(255,236,214,0) 72%)`,
      }}
    />
  </>
);

// ---------------- SQL Workbench ----------------
const TITLE_H = 42, TOOL_H = 52;
const BODY = TITLE_H + TOOL_H; // content starts here (section-local)
const C = {
  win: "#1e1f22",
  title: "#2b2d31",
  tool: "#26282c",
  gutter: "#6b7078",
  text: "#e8eaed",
  fn: "#7fd1ff",
  punct: "#a8adb5",
  grid: "#36393f",
  head: "#2d3035",
  muted: "#8f949c",
};

type Tok = { s: string; c: string };
const LINES: Tok[][] = [
  [{ s: "SELECT", c: ACCENT }, { s: " ", c: C.text }, { s: "Department", c: C.text }, { s: ",", c: C.punct }, { s: " ", c: C.text }, { s: "SUM", c: C.fn }, { s: "(", c: C.punct }, { s: "Salary", c: C.text }, { s: ")", c: C.punct }],
  [{ s: "FROM", c: ACCENT }, { s: " ", c: C.text }, { s: "Employees", c: C.text }],
  [{ s: "GROUP BY", c: ACCENT }, { s: " ", c: C.text }, { s: "Department", c: C.text }, { s: ";", c: C.punct }],
];
const TYPE: [number, number][][] = [
  [[0, 27.95], [7, 28.35], [7, 28.6], [19, 29.35], [19, 29.95], [30, 30.95]],
  [[0, 31.0], [5, 31.3], [5, 31.35], [14, 32.1]],
  [[0, 32.45], [9, 32.95], [9, 33.0], [20, 33.65]],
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

const CodeLine: React.FC<{ toks: Tok[]; n: number; size: number; caret?: boolean; t: number }> = ({ toks, n, size, caret, t }) => {
  let left = n;
  const out: React.ReactNode[] = [];
  toks.forEach((tk, i) => {
    if (left <= 0) return;
    const s = tk.s.slice(0, left);
    left -= s.length;
    out.push(
      <span key={i} style={{ color: tk.c, fontWeight: tk.c === ACCENT ? 700 : 400 }}>
        {s}
      </span>,
    );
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
  <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0 }}>
    {click > 0 && click < 1 ? (
      <div style={{ position: "absolute", left: -30 * (0.4 + click), top: -30 * (0.4 + click), width: 60 * (0.4 + click), height: 60 * (0.4 + click), borderRadius: "50%", border: `3px solid ${ACCENT}`, opacity: 1 - click }} />
    ) : null}
    <svg width="34" height="44" viewBox="0 0 30 40" style={{ position: "absolute", left: -3, top: -2 }}>
      <path d="M2 2 L2 32 L10 25 L15 37 L20 35 L15 23 L26 23 Z" fill="white" stroke="#111" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  </div>
);

// pointer keyframes (source time -> section-local x,y)
const PTR: [number, number, number][] = [
  [0, 960, 600], [15.9, 960, 600], [16.6, 500, 245], [17.5, 880, 245], [20.2, 880, 245], [20.9, 880, 172], [26.6, 960, 560],
  [29.6, 760, 190], [33.7, 620, 380], [34.8, 760, 200], [37.0, 760, 200], [37.6, 330, 370], [41.0, 330, 370], [41.55, 126, 68],
  [42.2, 126, 68], [43.2, 960, 600], [99, 960, 600],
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
        {kind === "boltCur" && (
          <>
            <path d="M11 2 3 13h6l-1 7 8-11h-6z" fill="#f2c94c" stroke="#b8901f" strokeWidth="1" />
            <path d="M17 13v8M14 17h6" stroke={col} strokeWidth="1.8" />
          </>
        )}
        {kind === "stop" && <circle cx="12" cy="12" r="7" fill="none" stroke={col} strokeWidth="1.8" />}
      </svg>
    </div>
  );
};

const hexRgb = (h: string) => {
  const n = parseInt(h.slice(1), 16);
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
};

// ---- view 0: interview question ----
const QuestionView: React.FC<{ t: number }> = ({ t }) => {
  const q = ramp(t, 0.35, 0.5);
  const l2 = ramp(t, 4.2, 0.5);
  return (
    <div style={{ position: "absolute", inset: 0, padding: "40px 54px" }}>
      <div style={{ opacity: q, fontFamily: INTER, fontWeight: 800, fontSize: 26, letterSpacing: "0.2em", color: ACCENT }}>SQL INTERVIEW QUESTION</div>
      <div style={{ marginTop: 22, opacity: q, transform: `translateY(${(1 - q) * 16}px)`, fontFamily: INTER, fontWeight: 800, fontSize: 64, lineHeight: 1.16, color: "white", borderLeft: `8px solid ${ACCENT}`, paddingLeft: 30 }}>
        How do you find the total <span style={{ color: ACCENT }}>salary</span> paid to each <span style={{ color: ACCENT }}>department</span>?
      </div>
      <div style={{ marginTop: 40, opacity: l2, display: "flex", gap: 14, flexWrap: "wrap" }}>
        {["Employees", "Department", "Salary", "SUM()", "GROUP BY"].map((s, i) => (
          <div key={s} style={{ opacity: ramp(t, 4.3 + i * 0.12, 0.35), fontFamily: MONO, fontWeight: 700, fontSize: 30, color: C.text, background: "#2a2d33", border: "1px solid #3d4048", padding: "8px 18px", borderRadius: 10 }}>{s}</div>
        ))}
      </div>
      <div style={{ marginTop: 34, opacity: ramp(t, 7.2, 0.5), fontFamily: MONO, fontSize: 30, color: C.muted, lineHeight: 1.55 }}>
        <div><span style={{ color: ACCENT, fontWeight: 700 }}>DESCRIBE</span> <span style={{ color: C.text }}>Employees;</span></div>
        <div>Employee · Department · Salary</div>
      </div>
    </div>
  );
};

// ---- view 1: Employees table (+ grouping) ----
const EMP: [string, string, string][] = [
  ["A", "HR", "30000"],
  ["B", "HR", "40000"],
  ["C", "Sales", "35000"],
  ["D", "Sales", "45000"],
  ["E", "IT", "50000"],
];
const GROUP_COL: Record<string, string> = { HR: "#4FD1C5", Sales: "#B39DFF", IT: "#7BE495" };

const EmployeesView: React.FC<{ t: number }> = ({ t }) => {
  const colX = [40, 290, 650];
  const colW = [250, 360, 380];
  const top = 118;
  const headH = 64, rowH = 66;
  const deptHi = ramp(t, 16.5, 0.4);
  const salHi = ramp(t, 17.35, 0.4);
  const grp = ramp(t, 22.9, 0.7);
  const lbl = ramp(t, 24.6, 0.5);
  const chip = ramp(t, 20.45, 0.4);
  const gap = 14 * grp;
  const rowY = (i: number) => top + headH + i * rowH + (i >= 2 ? gap : 0) + (i >= 4 ? gap : 0);
  const dimEmp = 1 - 0.45 * Math.max(deptHi, grp);
  const flash = (at: number) => win(t, at, at + 1.3, 0.2, 0.4) * (1 - grp);
  const deptFlash: Record<string, number> = { HR: flash(12.6), Sales: flash(13.2), IT: flash(13.7) };
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <div style={{ position: "absolute", left: 0, top: 8, height: 54, display: "flex", alignItems: "center" }}>
        <span style={{ width: 60, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 26, marginRight: 22 }}>1</span>
        <CodeLine toks={[{ s: "SELECT", c: ACCENT }, { s: " * ", c: C.text }, { s: "FROM", c: ACCENT }, { s: " Employees;", c: C.text }]} n={99} size={36} t={t} />
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 68, height: 44, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 24, fontFamily: INTER, fontSize: 22, color: C.muted, borderTop: `1px solid ${C.grid}`, borderBottom: `1px solid ${C.grid}` }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <span>Employees</span>
        <div style={{ flex: 1 }} />
        <div style={{ opacity: chip, transform: `translateY(${(1 - chip) * 8}px)`, background: "rgba(255,181,71,0.16)", border: `1.5px solid ${ACCENT}`, color: ACCENT, fontFamily: MONO, fontWeight: 700, fontSize: 23, padding: "1px 12px", borderRadius: 8 }}>
          GROUP BY Department
        </div>
      </div>
      {["Employee", "Department", "Salary"].map((h, c) => {
        const hi = c === 1 ? deptHi : c === 2 ? salHi : 0;
        return (
          <div key={h} style={{ position: "absolute", left: colX[c], top, width: colW[c], height: headH, background: hi ? `rgba(255,181,71,${0.2 * hi})` : C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 22, fontFamily: INTER, fontWeight: 700, fontSize: 32, color: hi > 0.5 ? ACCENT : C.text, opacity: c === 0 ? dimEmp : 1 }}>
            {h}
          </div>
        );
      })}
      {EMP.map((r, i) => {
        const appear = ramp(t, 10.0 + i * 0.16, 0.35);
        const g = GROUP_COL[r[1]];
        return (
          <div key={i} style={{ opacity: appear }}>
            <div style={{ position: "absolute", left: colX[0] - 18, top: rowY(i), width: 7, height: rowH, background: g, opacity: grp }} />
            {r.map((v, c) => (
              <div key={c} style={{ position: "absolute", left: colX[c], top: rowY(i), width: colW[c], height: rowH, borderBottom: `1px solid ${C.grid}`, background: i % 2 ? "rgba(255,255,255,0.03)" : "transparent", display: "flex", alignItems: "center", paddingLeft: 22, fontFamily: c === 2 ? MONO : INTER, fontSize: 34, color: C.text, opacity: c === 0 ? dimEmp : 1 }}>
                {c === 1 ? (
                  <span style={{ padding: "2px 12px", borderRadius: 7, fontWeight: 600, background: `rgba(${hexRgb(g)},${0.22 * Math.max(grp, deptFlash[v] || 0)})`, color: grp > 0.5 || (deptFlash[v] || 0) > 0.5 ? g : C.text }}>{v}</span>
                ) : (
                  v
                )}
              </div>
            ))}
          </div>
        );
      })}
      {[1, 2].map((c) => {
        const hi = (c === 1 ? deptHi : salHi) * (1 - grp);
        return <div key={c} style={{ position: "absolute", left: colX[c] + 2, top: top + 2, width: colW[c] - 4, height: headH + 5 * rowH - 4, border: `3px solid ${ACCENT}`, borderRadius: 10, opacity: hi }} />;
      })}
      {[
        { name: "HR", from: 0, to: 1 },
        { name: "Sales", from: 2, to: 3 },
        { name: "IT", from: 4, to: 4 },
      ].map((gp) => {
        const y0 = rowY(gp.from) + 4;
        const y1 = rowY(gp.to) + rowH - 4;
        const col = GROUP_COL[gp.name];
        return (
          <div key={gp.name} style={{ position: "absolute", left: colX[0] - 6, top: y0, width: colX[2] + colW[2] - colX[0] + 12, height: y1 - y0, border: `2.5px solid ${col}`, borderRadius: 10, opacity: grp * 0.9 }}>
            <div style={{ position: "absolute", right: 12, top: "50%", transform: `translateY(-50%) translateX(${(1 - lbl) * 10}px)`, opacity: lbl, background: col, color: "#111", fontFamily: INTER, fontWeight: 800, fontSize: 20, letterSpacing: "0.1em", padding: "4px 12px", borderRadius: 6 }}>
              {gp.name.toUpperCase()} GROUP
            </div>
          </div>
        );
      })}
    </div>
  );
};

// ---- view 2: query editor (typing) ----
const CODE_SIZE = 44;
const CODE_X = 96;
const LINE_Y = (i: number) => 40 + i * 80;

const HiBox: React.FC<{ line: number; from: number; len: number; o: number; strong?: boolean; label?: string }> = ({ line, from, len, o, strong, label }) => {
  if (o <= 0) return null;
  const ch = CODE_SIZE * 0.6;
  const x = CODE_X + from * ch - 10;
  const y = LINE_Y(line) - 8;
  return (
    <>
      <div style={{ position: "absolute", left: x, top: y, width: len * ch + 20, height: CODE_SIZE * 1.45, borderRadius: 9, background: `rgba(255,181,71,${(strong ? 0.2 : 0.16) * o})`, border: strong ? `3px solid rgba(255,181,71,${o})` : "none" }} />
      {label ? (
        <div style={{ position: "absolute", left: x, top: y + CODE_SIZE * 1.45 + 12, opacity: o, transform: `translateY(${(1 - o) * 8}px)`, background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 800, fontSize: 28, padding: "7px 16px", borderRadius: 9, whiteSpace: "nowrap", zIndex: 2 }}>
          {label}
        </div>
      ) : null}
    </>
  );
};

const EditorView: React.FC<{ t: number }> = ({ t }) => {
  const n = TYPE.map((s) => typedChars(t, s));
  const current = n[2] > 0 ? 2 : n[1] > 0 ? 1 : 0;
  // zoom into the query while each keyword is explained
  const z = 1 + 0.1 * Math.min(sramp(t, 33.85, 0.6), 1 - sramp(t, 41.5, 0.3));
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: "0px 0px" }}>
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <div key={i} style={{ position: "absolute", left: 0, width: 64, top: LINE_Y(i) + 6, textAlign: "right", color: i === current ? "#c9ccd1" : C.gutter, fontFamily: MONO, fontSize: 28 }}>
            {i + 1}
          </div>
        ))}
        <div style={{ position: "absolute", left: 76, top: LINE_Y(current) - 12, width: 1080, height: 80, background: "rgba(255,255,255,0.035)" }} />
        <HiBox line={0} from={0} len={6} o={win(t, 27.95, 29.3)} />
        <HiBox line={1} from={0} len={4} o={win(t, 31.0, 32.2)} />
        <HiBox line={2} from={0} len={8} o={win(t, 32.45, 33.9)} />
        <HiBox line={0} from={19} len={11} o={win(t, 34.8, 37.15, 0.35, 0.3)} strong label="SUM() = total salary" />
        <HiBox line={2} from={0} len={19} o={win(t, 37.3, 41.75, 0.35, 0.3)} strong label="one group per department" />
        {LINES.map((toks, i) => (
          <div key={i} style={{ position: "absolute", left: CODE_X, top: LINE_Y(i) }}>
            <CodeLine toks={toks} n={n[i]} size={CODE_SIZE} caret={i === current} t={t} />
          </div>
        ))}
      </div>
    </div>
  );
};

// ---- view 3: executed query + result grid ----
const RESULT: { d: string; calc: string; total: number; at: number }[] = [
  { d: "HR", calc: "30000 + 40000", total: 70000, at: 42.3 },
  { d: "Sales", calc: "35000 + 45000", total: 80000, at: 43.6 },
  { d: "IT", calc: "50000", total: 50000, at: 44.85 },
];
const ResultView: React.FC<{ t: number }> = ({ t }) => {
  const small = 30;
  const ly = (i: number) => 16 + i * 46;
  const run = ramp(t, 41.8, 0.3);
  const gridTop = 168;
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {LINES.map((toks, i) => (
        <div key={i} style={{ position: "absolute", left: 0, top: ly(i), display: "flex" }}>
          <span style={{ width: 60, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 22, marginRight: 30, marginTop: 4 }}>{i + 1}</span>
          <CodeLine toks={toks} n={99} size={small} t={t} />
        </div>
      ))}
      <div style={{ position: "absolute", left: 0, right: 0, top: gridTop - 2, height: 46, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 24, fontFamily: INTER, fontSize: 22, color: C.muted, borderTop: `1px solid ${C.grid}`, borderBottom: `1px solid ${C.grid}`, opacity: run }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <span>Filter Rows:</span>
        <div style={{ flex: 1 }} />
        <span style={{ color: "#7BE495", opacity: ramp(t, 45.3, 0.4) }}>✓ 3 rows</span>
      </div>
      {["Department", "Total Salary"].map((h, c) => (
        <div key={h} style={{ position: "absolute", left: c === 0 ? 40 : 420, top: gridTop + 50, width: c === 0 ? 380 : 620, height: 72, background: C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 24, fontFamily: INTER, fontWeight: 700, fontSize: 34, color: ACCENT, opacity: run }}>
          {h}
        </div>
      ))}
      {RESULT.map((r, i) => {
        const a = ramp(t, r.at, 0.35);
        const sumP = ramp(t, r.at + 0.55, 0.5);
        const plus = r.calc.includes("+");
        const shown = plus ? Math.round(lerp(r.total * 0.6, r.total, sumP)) : r.total;
        const y = gridTop + 122 + i * 104;
        const g = GROUP_COL[r.d];
        return (
          <div key={r.d} style={{ opacity: a, transform: `translateY(${(1 - a) * 10}px)` }}>
            <div style={{ position: "absolute", left: 22, top: y, width: 7, height: 104, background: g }} />
            <div style={{ position: "absolute", left: 40, top: y, width: 380, height: 104, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 24, fontFamily: INTER, fontWeight: 700, fontSize: 42, color: g }}>{r.d}</div>
            <div style={{ position: "absolute", left: 420, top: y, width: 620, height: 104, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 24, fontFamily: MONO }}>
              <span style={{ width: 330, fontSize: 28, color: C.muted, opacity: plus ? 1 - 0.5 * sumP : 0 }}>{plus ? r.calc + " =" : ""}</span>
              <span style={{ fontSize: 48, fontWeight: 700, color: "white", opacity: plus ? sumP : 1 }}>{shown}</span>
            </div>
          </div>
        );
      })}
    </div>
  );
};

// ---- view 4: interview challenge ----
const ChallengeView: React.FC<{ t: number }> = ({ t }) => {
  const q = ramp(t, 48.75, 0.45);
  const avgWord = ramp(t, 50.95, 0.35);
  const sum = ramp(t, 52.95, 0.35);
  const strike = ramp(t, 53.4, 0.3);
  const arrow = ramp(t, 53.55, 0.3);
  const avg = ramp(t, 53.85, 0.4);
  return (
    <div style={{ position: "absolute", inset: 0, padding: "0 54px" }}>
      <div style={{ marginTop: 40, opacity: q, fontFamily: INTER, fontWeight: 800, fontSize: 26, letterSpacing: "0.2em", color: ACCENT }}>INTERVIEW CHALLENGE</div>
      <div style={{ marginTop: 18, opacity: q, transform: `translateY(${(1 - q) * 12}px)`, fontFamily: INTER, fontWeight: 800, fontSize: 58, lineHeight: 1.18, color: "white" }}>
        What if we need <span style={{ color: avgWord > 0.5 ? ACCENT : "white" }}>department</span>{"\u2011"}wise{" "}
        <span style={{ color: avgWord > 0.5 ? ACCENT : "white" }}>AVERAGE</span> <span style={{ color: avgWord > 0.5 ? ACCENT : "white" }}>salary</span>?
      </div>
      <div style={{ position: "absolute", left: 54, right: 54, top: 300, height: 150, display: "flex", alignItems: "center", justifyContent: "center", gap: 40, fontFamily: MONO, fontWeight: 700, fontSize: 88 }}>
        <span style={{ opacity: sum * (1 - 0.45 * strike), color: C.fn, position: "relative" }}>
          SUM()
          <span style={{ position: "absolute", left: -4, top: "52%", height: 7, width: `${strike * 104}%`, background: "#ff6b6b", borderRadius: 3 }} />
        </span>
        <span style={{ opacity: arrow, color: C.muted, transform: `translateX(${(1 - arrow) * -14}px)` }}>→</span>
        <span style={{ opacity: avg, transform: `scale(${0.9 + 0.1 * avg})`, background: ACCENT, color: "#141414", padding: "6px 26px", borderRadius: 16 }}>AVG()</span>
      </div>
      <div style={{ position: "absolute", left: 54, top: 480, opacity: avg }}>
        <CodeLine toks={[{ s: "SELECT", c: ACCENT }, { s: " Department, ", c: C.text }, { s: "AVG", c: ACCENT }, { s: "(", c: C.punct }, { s: "Salary", c: C.text }, { s: ")", c: C.punct }, { s: " ...", c: C.muted }]} n={99} size={38} t={t} />
      </div>
    </div>
  );
};

// ---- Action Output pane (bottom, realistic) ----
const OutputPane: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const rows = [
    { at: -1, n: 1, time: "10:14:52", sql: "USE company_db", msg: "0 row(s) affected" },
    { at: -1, n: 2, time: "10:14:57", sql: "SHOW TABLES", msg: "1 row(s) returned" },
    { at: 10.0, n: 3, time: "10:15:08", sql: "SELECT * FROM Employees", msg: "5 row(s) returned" },
    { at: 41.85, n: 4, time: "10:15:41", sql: "SELECT Department, SUM(Salary) FROM Employees GROUP BY Department", msg: "3 row(s) returned" },
  ];
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: "#1a1b1e", borderTop: `1px solid ${C.grid}` }}>
      <div style={{ height: 44, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 18, fontFamily: INTER, fontSize: 21, color: C.muted, borderBottom: `1px solid ${C.grid}` }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Output</span>
        <span>Action Output ▾</span>
      </div>
      <div style={{ display: "flex", padding: "8px 24px", fontFamily: INTER, fontSize: 18, color: C.muted, gap: 0 }}>
        <span style={{ width: 70 }}>#</span>
        <span style={{ width: 130 }}>Time</span>
        <span style={{ flex: 1 }}>Action</span>
        <span style={{ width: 230 }}>Message</span>
      </div>
      {rows.map((r) => {
        const o = ramp(t, r.at, 0.3);
        return (
          <div key={r.n} style={{ display: "flex", alignItems: "center", padding: "12px 24px", fontFamily: MONO, fontSize: 21, color: C.text, opacity: o, borderTop: `1px solid ${C.grid}` }}>
            <span style={{ width: 70, color: "#7BE495" }}>✓ {r.n}</span>
            <span style={{ width: 130, color: C.muted }}>{r.time}</span>
            <span style={{ flex: 1, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", paddingRight: 16 }}>{r.sql}</span>
            <span style={{ width: 230, color: C.muted }}>{r.msg}</span>
          </div>
        );
      })}
    </div>
  );
};

const Workbench: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const views: { from: number; to: number; el: React.ReactNode }[] = [
    { from: -1, to: 9.55, el: <QuestionView t={t} /> },
    { from: 9.55, to: 26.8, el: <EmployeesView t={t} /> },
    { from: 26.8, to: 41.8, el: <EditorView t={t} /> },
    { from: 41.8, to: 48.6, el: <ResultView t={t} /> },
    { from: 48.6, to: 99, el: <ChallengeView t={t} /> },
  ];
  const tab = t < 9.55 ? "Interview Q" : t < 26.8 ? "Employees" : t < 48.6 ? "SQL File 1*" : "Interview Q";
  const ptr = ptrAt(t);
  const click = t > 41.6 && t < 42.2 ? (t - 41.6) / 0.6 : 0;
  const boltHot = win(t, 41.3, 42.4, 0.2, 0.3);
  const contentH = CAP_TOP - 8 - (top + BODY);
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: C.win, overflow: "hidden" }}>
      <div style={{ height: TITLE_H, background: C.title, display: "flex", alignItems: "center", padding: "0 22px", gap: 10 }}>
        {["#ff5f57", "#febc2e", "#28c840"].map((c) => (
          <div key={c} style={{ width: 15, height: 15, borderRadius: 8, background: c }} />
        ))}
        <div style={{ marginLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 21, color: "#c9ccd1" }}>MySQL Workbench</div>
        <div style={{ marginLeft: 10, fontFamily: INTER, fontSize: 20, color: C.muted }}>— Local instance 3306 · company_db</div>
      </div>
      <div style={{ height: TOOL_H, background: C.tool, display: "flex", alignItems: "center", padding: "0 14px", gap: 4, borderBottom: `1px solid ${C.grid}` }}>
        <Icon kind="folder" />
        <Icon kind="save" />
        <Icon kind="bolt" hot={boltHot} />
        <Icon kind="boltCur" />
        <Icon kind="stop" />
        <div style={{ marginLeft: 18, background: C.win, color: C.text, fontFamily: INTER, fontSize: 21, padding: "9px 18px", borderRadius: "8px 8px 0 0", marginTop: 12 }}>{tab}</div>
      </div>
      <div style={{ position: "absolute", left: 0, top: BODY, width: 1080, height: contentH, overflow: "hidden" }}>
        {views.map((v, i) => {
          const o = Math.min(ramp(t, v.from, 0.3), 1 - ramp(t, v.to - 0.2, 0.2));
          if (o <= 0) return null;
          return (
            <div key={i} style={{ position: "absolute", inset: 0, opacity: o }}>
              {v.el}
            </div>
          );
        })}
      </div>
      {/* subtle divider above the caption band */}
      <div style={{ position: "absolute", left: 0, right: 0, top: CAP_TOP - 8 - top, height: 1, background: C.grid }} />
      {t > 15.5 && t < 43.5 ? <Pointer x={ptr.x} y={ptr.y} click={click} /> : null}
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const o = ramp(t, 56.9, 0.5);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1150, opacity: o, transform: `translateY(${(1 - o) * 24}px)`, background: "rgba(17,19,23,0.86)", borderRadius: 26, padding: "30px 40px 34px", borderLeft: `7px solid ${ACCENT}` }}>
      <div style={{ fontFamily: TEXT_FONT, fontWeight: 700, fontSize: 40, lineHeight: 1.4, color: "white" }}>
        ఇలాంటి <span style={{ fontFamily: MONO, color: ACCENT }}>SQL</span> interview questions కోసం
      </div>
      <div style={{ marginTop: 6, fontFamily: TEXT_FONT, fontWeight: 700, fontSize: 58, color: "white" }}>
        <span style={{ color: ACCENT }}>Follow</span> అవ్వండి!
      </div>
    </div>
  );
};

// ---------------- main ----------------
export const SqlReel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rt = frame / fps; // rough-cut time
  const t = rt + OFF; // source time

  const big = Math.min(sramp(t, ENLARGE.from, 0.6), 1 - sramp(t, ENLARGE.to - 0.6, 0.6));
  const outro = sramp(t, OUTRO_ZOOM, 0.7); // face to full screen after "Comment your answer"
  const seam = lerp(lerp(SEAM, SEAM_BIG, big), 1920, outro);

  // video placement in the top panel: shift up so the face fills the panel (no stretching: scale is uniform)
  const shiftSplit = lerp(225, 275, big);
  const shift = lerp(shiftSplit, 0, outro);
  const { x: fx, y: fy } = smoothFace(rt);
  // gentle push-in after "Comment your answer" (zoom it), centred on the face
  const push = 1 + 0.1 * sramp(t, OUTRO_ZOOM + 0.2, 2.0);

  return (
    <AbsoluteFill style={{ background: C.win }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: seam, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 0, top: -shift, width: 1080, height: 1920, transform: `scale(${push})`, transformOrigin: `${fx}px ${fy}px` }}>
          <OffthreadVideo src={staticFile("sqlgroupby/video.mp4")} style={{ width: 1080, height: 1920, filter: "brightness(1.05) contrast(1.03) saturate(1.02)" }} />
          <FaceLight fx={fx} fy={fy} />
        </div>
      </div>
      {seam < 1919 ? <Workbench t={t} top={seam} /> : null}
      {seam < 1919 ? <OutputPane t={t} top={Math.max(OUT_TOP, seam)} /> : null}
      <Captions t={t} hide={outro} />
      <EndCard t={t} />
    </AbsoluteFill>
  );
};
