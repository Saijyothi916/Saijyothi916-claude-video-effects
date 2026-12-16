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
const ramp = (t: number, a: number, dur = 0.45) =>
  interpolate(t, [a, a + dur], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp", easing: ease });
const win = (t: number, a: number, b: number, inD = 0.45, outD = 0.3) =>
  Math.min(ramp(t, a, inD), 1 - ramp(t, b - outD, outD));

// ---------------- layout: full frame <-> split ----------------
const SPLIT_FROM = 9.55;
const SPLIT_TO = 55.75;
const PANEL_H = 860; // video panel height in split mode
const SHIFT = 200; // video moves up by this in split mode

// ---------------- captions (user's script, timed to the speech) ----------------
type Cap = { a: number; b: number; text: string; code?: boolean };
const CAPS: Cap[] = [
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
  { a: 55.2, b: 56.6, text: "Comment your answer!" },
];
const KEYWORDS = ["GROUP BY", "SUM(Salary)", "SUM", "SELECT", "FROM", "AVG"];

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
      <span key={k++} style={{ color: ACCENT, fontFamily: code ? MONO : `${MONO}, ${TEXT_FONT}`, fontWeight: 700 }}>
        {kw}
      </span>,
    );
    rest = rest.slice(best + kw.length);
  }
  return parts;
};

const Captions: React.FC<{ t: number; split: number }> = ({ t, split }) => {
  const cap = CAPS.find((c) => t >= c.a && t < c.b);
  if (!cap) return null;
  const p = ramp(t, cap.a, 0.22);
  const out = 1 - ramp(t, cap.b - 0.12, 0.12);
  const o = Math.min(p, out);
  // full: block top at 1250; split: block bottom at 845 (inside the video panel, below the chin)
  const fullTop = 1250;
  const style: React.CSSProperties = {
    position: "absolute",
    left: 70,
    width: 880,
    textAlign: "center",
    color: "white",
    fontFamily: cap.code ? MONO : TEXT_FONT,
    fontWeight: cap.code ? 700 : 700,
    fontSize: cap.code ? 46 : 50,
    lineHeight: 1.38,
    textShadow: "0 2px 10px rgba(0,0,0,0.55), 0 1px 2px rgba(0,0,0,0.5)",
    opacity: o,
    transform: `translateY(${(1 - p) * 14}px) scale(${0.96 + 0.04 * p})`,
  };
  if (split > 0.5) {
    style.bottom = 1920 - 845;
  } else {
    style.top = fullTop;
  }
  return <div style={style}>{renderKeywords(cap.text, cap.code)}</div>;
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
// smoothed face center (average over ±0.75 s) so the light never jitters
const smoothFace = (rt: number) => {
  let x = 0, y = 0, n = 0;
  for (let d = -0.75; d <= 0.75; d += 0.25) {
    const p = faceAt(Math.max(0, rt + d));
    x += p.x; y += p.y; n++;
  }
  return { x: x / n, y: y / n };
};

const FaceLight: React.FC<{ rt: number }> = ({ rt }) => {
  const { x, y } = smoothFace(rt);
  return (
    <>
      <AbsoluteFill
        style={{
          mixBlendMode: "soft-light",
          background: `radial-gradient(ellipse 430px 540px at ${x}px ${y + 20}px, rgba(255,243,226,0.62) 0%, rgba(255,243,226,0.25) 45%, rgba(255,243,226,0) 75%)`,
        }}
      />
      <AbsoluteFill
        style={{
          mixBlendMode: "screen",
          background: `radial-gradient(ellipse 520px 640px at ${x}px ${y}px, rgba(255,236,214,0.09) 0%, rgba(255,236,214,0) 70%)`,
        }}
      />
      {/* gentle edge falloff for a calm, premium look */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 900px 1250px at ${x}px ${y + 250}px, rgba(0,0,0,0) 55%, rgba(0,0,0,0.22) 100%)`,
        }}
      />
    </>
  );
};

// ---------------- SQL Workbench window ----------------
const WX = 40, WY = 885, WW = 1000, WH = 610;
const TITLE_H = 44, TOOL_H = 50;
const BODY_Y = TITLE_H + TOOL_H;
const C = {
  win: "#1e1f22",
  title: "#2b2d31",
  tool: "#26282c",
  gutter: "#6b7078",
  text: "#e6e8eb",
  fn: "#7fd1ff",
  punct: "#a8adb5",
  grid: "#33363b",
  head: "#2d3035",
  muted: "#8b9099",
};

type Tok = { s: string; c: string };
const LINES: Tok[][] = [
  [{ s: "SELECT", c: ACCENT }, { s: " ", c: C.text }, { s: "Department", c: C.text }, { s: ",", c: C.punct }, { s: " ", c: C.text }, { s: "SUM", c: C.fn }, { s: "(", c: C.punct }, { s: "Salary", c: C.text }, { s: ")", c: C.punct }],
  [{ s: "FROM", c: ACCENT }, { s: " ", c: C.text }, { s: "Employees", c: C.text }],
  [{ s: "GROUP BY", c: ACCENT }, { s: " ", c: C.text }, { s: "Department", c: C.text }, { s: ";", c: C.punct }],
];
// typing schedule per line: [chars typed by, at time] pairs, linear between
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
      {caret ? <span style={{ display: "inline-block", width: 3, height: size * 1.1, marginLeft: 1, background: blink ? "#e6e8eb" : "transparent", verticalAlign: "middle" }} /> : null}
    </span>
  );
};

const Pointer: React.FC<{ x: number; y: number; click?: number }> = ({ x, y, click = 0 }) => (
  <div style={{ position: "absolute", left: x, top: y, width: 0, height: 0 }}>
    {click > 0 && click < 1 ? (
      <div
        style={{
          position: "absolute",
          left: -28 * (0.4 + click),
          top: -28 * (0.4 + click),
          width: 56 * (0.4 + click),
          height: 56 * (0.4 + click),
          borderRadius: "50%",
          border: `3px solid ${ACCENT}`,
          opacity: 1 - click,
        }}
      />
    ) : null}
    <svg width="30" height="40" viewBox="0 0 30 40" style={{ position: "absolute", left: -3, top: -2 }}>
      <path d="M2 2 L2 32 L10 25 L15 37 L20 35 L15 23 L26 23 Z" fill="white" stroke="#111" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  </div>
);

// pointer keyframes (source time -> window-local x,y)
const PTR: [number, number, number][] = [
  [9.6, 860, 520], [16.2, 860, 520], [16.8, 470, 205], [17.6, 760, 205], [21.5, 820, 140], [26.8, 860, 540],
  [29.8, 430, 150], [33.9, 560, 262], [34.8, 410, 150], [37.3, 210, 262], [41.0, 230, 262], [41.6, 140, 72],
  [42.2, 140, 72], [43.0, 860, 540], [48.5, 860, 540],
];
const ptrAt = (t: number) => {
  let i = 0;
  while (i < PTR.length - 1 && PTR[i + 1][0] <= t) i++;
  const a = PTR[i];
  const b = PTR[Math.min(i + 1, PTR.length - 1)];
  if (a === b || t <= a[0]) return { x: a[1], y: a[2] };
  const k = Easing.inOut(Easing.cubic)(Math.min(1, (t - a[0]) / (b[0] - a[0])));
  return { x: a[1] + (b[1] - a[1]) * k, y: a[2] + (b[2] - a[2]) * k };
};

const Icon: React.FC<{ kind: "folder" | "save" | "bolt" | "boltCur" | "stop"; hot?: number }> = ({ kind, hot = 0 }) => {
  const col = "#c9ccd1";
  return (
    <div style={{ width: 40, height: 36, borderRadius: 6, display: "flex", alignItems: "center", justifyContent: "center", background: hot > 0 ? `rgba(255,181,71,${0.25 * hot})` : "transparent" }}>
      <svg width="26" height="26" viewBox="0 0 24 24">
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
  const colX = [24, 284, 624];
  const colW = [260, 340, 320];
  const top = 118; // table top (window body local)
  const headH = 58, rowH = 60;
  const deptHi = ramp(t, 16.5, 0.4);
  const salHi = ramp(t, 17.35, 0.4);
  const grp = ramp(t, 22.9, 0.7);
  const lbl = ramp(t, 24.6, 0.5);
  const chip = ramp(t, 20.45, 0.4);
  const gap = 16 * grp;
  const rowY = (i: number) => top + headH + i * rowH + (i >= 2 ? gap : 0) + (i >= 4 ? gap : 0);
  const dimEmp = 1 - 0.45 * Math.max(deptHi, grp);
  const flash = (name: string, at: number) => win(t, at, at + 1.3, 0.2, 0.4) * (1 - grp);
  const deptFlash: Record<string, number> = { HR: flash("HR", 12.6), Sales: flash("Sales", 13.2), IT: flash("IT", 13.7) };
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {/* editor line */}
      <div style={{ position: "absolute", left: 0, top: 10, height: 50, display: "flex", alignItems: "center" }}>
        <span style={{ width: 56, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 24, marginRight: 18 }}>1</span>
        <CodeLine toks={[{ s: "SELECT", c: ACCENT }, { s: " * ", c: C.text }, { s: "FROM", c: ACCENT }, { s: " Employees;", c: C.text }]} n={99} size={30} t={t} />
      </div>
      {/* result grid label */}
      <div style={{ position: "absolute", left: 0, right: 0, top: 70, height: 40, background: C.tool, display: "flex", alignItems: "center", padding: "0 20px", gap: 22, fontFamily: INTER, fontSize: 20, color: C.muted, borderTop: `1px solid ${C.grid}` }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <span>Employees</span>
        <div style={{ flex: 1 }} />
        <div style={{ opacity: chip, transform: `translateY(${(1 - chip) * 8}px)`, background: "rgba(255,181,71,0.16)", border: `1.5px solid ${ACCENT}`, color: ACCENT, fontFamily: MONO, fontWeight: 700, fontSize: 21, padding: "2px 12px", borderRadius: 8 }}>
          GROUP BY Department
        </div>
      </div>
      {/* header */}
      {["Employee", "Department", "Salary"].map((h, c) => {
        const hi = c === 1 ? deptHi : c === 2 ? salHi : 0;
        return (
          <div key={h} style={{ position: "absolute", left: colX[c], top, width: colW[c], height: headH, background: hi ? `rgba(255,181,71,${0.18 * hi})` : C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 26, color: hi > 0.5 ? ACCENT : C.text, opacity: c === 0 ? dimEmp : 1 }}>
            {h}
          </div>
        );
      })}
      {EMP.map((r, i) => {
        const appear = ramp(t, 10.0 + i * 0.16, 0.35);
        const g = GROUP_COL[r[1]];
        return (
          <div key={i} style={{ opacity: appear }}>
            {/* group band */}
            <div style={{ position: "absolute", left: colX[0] - 14, top: rowY(i), width: 6, height: rowH, background: g, opacity: grp }} />
            {r.map((v, c) => (
              <div key={c} style={{ position: "absolute", left: colX[c], top: rowY(i), width: colW[c], height: rowH, borderBottom: `1px solid ${C.grid}`, background: i % 2 ? "rgba(255,255,255,0.025)" : "transparent", display: "flex", alignItems: "center", paddingLeft: 18, fontFamily: c === 2 ? MONO : INTER, fontSize: 27, color: C.text, opacity: c === 0 ? dimEmp : 1 }}>
                {c === 1 ? (
                  <span style={{ padding: "2px 10px", borderRadius: 6, background: `rgba(${hexRgb(g)},${0.22 * Math.max(grp, deptFlash[v] || 0)})`, color: grp > 0.5 || (deptFlash[v] || 0) > 0.5 ? g : C.text, fontWeight: 600 }}>{v}</span>
                ) : (
                  v
                )}
              </div>
            ))}
          </div>
        );
      })}
      {/* column highlight frames */}
      {[1, 2].map((c) => {
        const hi = (c === 1 ? deptHi : salHi) * (1 - grp);
        return <div key={c} style={{ position: "absolute", left: colX[c] + 2, top: top + 2, width: colW[c] - 4, height: headH + 5 * rowH - 4, border: `3px solid ${ACCENT}`, borderRadius: 10, opacity: hi }} />;
      })}
      {/* group brackets & labels */}
      {[
        { name: "HR", from: 0, to: 1 },
        { name: "Sales", from: 2, to: 3 },
        { name: "IT", from: 4, to: 4 },
      ].map((gp) => {
        const y0 = rowY(gp.from) + 4;
        const y1 = rowY(gp.to) + rowH - 4;
        const col = GROUP_COL[gp.name];
        return (
          <div key={gp.name} style={{ position: "absolute", left: colX[0] - 4, top: y0, width: colX[2] + colW[2] - colX[0] + 8, height: y1 - y0, border: `2px solid ${col}`, borderRadius: 10, opacity: grp * 0.9 }}>
            <div style={{ position: "absolute", right: 10, top: "50%", transform: `translateY(-50%) translateX(${(1 - lbl) * 10}px)`, opacity: lbl, background: col, color: "#111", fontFamily: INTER, fontWeight: 800, fontSize: 18, letterSpacing: "0.12em", padding: "3px 10px", borderRadius: 6 }}>
              {gp.name.toUpperCase()} GROUP
            </div>
          </div>
        );
      })}
    </div>
  );
};

const hexRgb = (h: string) => {
  const n = parseInt(h.slice(1), 16);
  return `${(n >> 16) & 255},${(n >> 8) & 255},${n & 255}`;
};

// ---- view 2: query editor (typing) ----
const CODE_SIZE = 34;
const CODE_X = 80; // text start (window body local)
const LINE_Y = (i: number) => 34 + i * 62;

const HiBox: React.FC<{ line: number; from: number; len: number; o: number; strong?: boolean; label?: string; size?: number; lineY?: (i: number) => number; x0?: number }> = ({ line, from, len, o, strong, label, size = CODE_SIZE, lineY = LINE_Y, x0 = CODE_X }) => {
  if (o <= 0) return null;
  const ch = size * 0.6;
  const x = x0 + from * ch - 8;
  const y = lineY(line) - 6;
  return (
    <>
      <div style={{ position: "absolute", left: x, top: y, width: len * ch + 16, height: size * 1.45, borderRadius: 8, background: `rgba(255,181,71,${(strong ? 0.2 : 0.16) * o})`, border: strong ? `2.5px solid rgba(255,181,71,${o})` : "none" }} />
      {label ? (
        <div style={{ position: "absolute", left: x, top: y + size * 1.45 + 10, opacity: o, transform: `translateY(${(1 - o) * 8}px)`, background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 800, fontSize: 24, padding: "6px 14px", borderRadius: 8, whiteSpace: "nowrap" }}>
          {label}
        </div>
      ) : null}
    </>
  );
};

const EditorView: React.FC<{ t: number }> = ({ t }) => {
  const n = TYPE.map((s) => typedChars(t, s));
  const current = n[2] > 0 ? 2 : n[1] > 0 ? 1 : 0;
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <div key={i} style={{ position: "absolute", left: 0, width: 56, top: LINE_Y(i) + 4, textAlign: "right", color: i === current ? "#c9ccd1" : C.gutter, fontFamily: MONO, fontSize: 24 }}>
          {i + 1}
        </div>
      ))}
      <div style={{ position: "absolute", left: 66, top: LINE_Y(current) - 8, right: 0, height: 62, background: "rgba(255,255,255,0.035)" }} />
      {/* keyword flashes while typing */}
      <HiBox line={0} from={0} len={6} o={win(t, 27.95, 29.3)} />
      <HiBox line={1} from={0} len={4} o={win(t, 31.0, 32.2)} />
      <HiBox line={2} from={0} len={8} o={win(t, 32.45, 33.9)} />
      {/* explanations */}
      <HiBox line={0} from={19} len={11} o={win(t, 34.8, 37.15, 0.35, 0.3)} strong label="SUM() = total salary" />
      <HiBox line={2} from={0} len={19} o={win(t, 37.3, 41.75, 0.35, 0.3)} strong label="one group per department" />
      {LINES.map((toks, i) => (
        <div key={i} style={{ position: "absolute", left: CODE_X, top: LINE_Y(i) }}>
          <CodeLine toks={toks} n={n[i]} size={CODE_SIZE} caret={i === current} t={t} />
        </div>
      ))}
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
  const small = 25;
  const ly = (i: number) => 14 + i * 40;
  const run = ramp(t, 41.8, 0.3);
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {LINES.map((toks, i) => (
        <div key={i} style={{ position: "absolute", left: 0, top: ly(i), display: "flex" }}>
          <span style={{ width: 56, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 20, marginRight: 24, marginTop: 3 }}>{i + 1}</span>
          <CodeLine toks={toks} n={99} size={small} t={t} />
        </div>
      ))}
      <div style={{ position: "absolute", left: 0, right: 0, top: 136, height: 42, background: C.tool, display: "flex", alignItems: "center", padding: "0 20px", gap: 22, fontFamily: INTER, fontSize: 20, color: C.muted, borderTop: `1px solid ${C.grid}`, opacity: run }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <span>Filter Rows:</span>
        <div style={{ flex: 1 }} />
        <span style={{ color: "#7BE495", opacity: ramp(t, 45.3, 0.4) }}>✓ 3 row(s) returned · 0.0012 sec</span>
      </div>
      {["Department", "Total Salary"].map((h, c) => (
        <div key={h} style={{ position: "absolute", left: c === 0 ? 24 : 384, top: 186, width: c === 0 ? 360 : 560, height: 58, background: C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 26, color: c === 1 ? ACCENT : C.text, opacity: run }}>
          {h}
        </div>
      ))}
      {RESULT.map((r, i) => {
        const a = ramp(t, r.at, 0.35);
        const sumP = ramp(t, r.at + 0.55, 0.5);
        const shown = Math.round(r.total * (r.calc.includes("+") ? sumP : 1));
        const y = 244 + i * 70;
        const g = GROUP_COL[r.d];
        return (
          <div key={r.d} style={{ opacity: a, transform: `translateY(${(1 - a) * 10}px)` }}>
            <div style={{ position: "absolute", left: 10, top: y, width: 6, height: 70, background: g }} />
            <div style={{ position: "absolute", left: 24, top: y, width: 360, height: 70, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 30, color: g }}>{r.d}</div>
            <div style={{ position: "absolute", left: 384, top: y, width: 560, height: 70, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 18, gap: 20, fontFamily: MONO }}>
              <span style={{ width: 250, fontSize: 24, color: C.muted, opacity: r.calc.includes("+") ? 1 - 0.55 * sumP : 0 }}>{r.calc.includes("+") ? r.calc + " =" : ""}</span>
              <span style={{ fontSize: 32, fontWeight: 700, color: "white", opacity: r.calc.includes("+") ? sumP : 1 }}>{r.calc.includes("+") ? Math.max(shown, Math.round(r.total * 0.6)) : shown}</span>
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
    <div style={{ position: "absolute", inset: 0, padding: "0 44px" }}>
      <div style={{ marginTop: 34, opacity: q, fontFamily: INTER, fontWeight: 800, fontSize: 20, letterSpacing: "0.2em", color: ACCENT }}>INTERVIEW CHALLENGE</div>
      <div style={{ marginTop: 14, opacity: q, transform: `translateY(${(1 - q) * 12}px)`, fontFamily: INTER, fontWeight: 800, fontSize: 46, lineHeight: 1.22, color: "white" }}>
        What if we need department-wise{" "}
        <span style={{ color: avgWord > 0.5 ? ACCENT : "white" }}>AVERAGE</span> salary?
      </div>
      <div style={{ position: "absolute", left: 44, right: 44, top: 270, height: 150, display: "flex", alignItems: "center", justifyContent: "center", gap: 34, fontFamily: MONO, fontWeight: 700, fontSize: 70 }}>
        <span style={{ opacity: sum * (1 - 0.45 * strike), color: C.fn, position: "relative" }}>
          SUM()
          <span style={{ position: "absolute", left: -4, top: "52%", height: 6, width: `${strike * 104}%`, background: "#ff6b6b", borderRadius: 3 }} />
        </span>
        <span style={{ opacity: arrow, color: C.muted, transform: `translateX(${(1 - arrow) * -14}px)` }}>→</span>
        <span style={{ opacity: avg, transform: `scale(${0.9 + 0.1 * avg})`, background: ACCENT, color: "#141414", padding: "6px 22px", borderRadius: 14 }}>AVG()</span>
      </div>
      <div style={{ position: "absolute", left: 44, top: 450, opacity: avg }}>
        <CodeLine toks={[{ s: "SELECT", c: ACCENT }, { s: " Department, ", c: C.text }, { s: "AVG", c: ACCENT }, { s: "(", c: C.punct }, { s: "Salary", c: C.text }, { s: ")", c: C.punct }, { s: " ...", c: C.muted }]} n={99} size={30} t={t} />
      </div>
    </div>
  );
};

const Workbench: React.FC<{ t: number; show: number }> = ({ t, show }) => {
  if (show <= 0) return null;
  const views: { from: number; to: number; el: React.ReactNode }[] = [
    { from: 9.55, to: 26.8, el: <EmployeesView t={t} /> },
    { from: 26.8, to: 41.8, el: <EditorView t={t} /> },
    { from: 41.8, to: 48.6, el: <ResultView t={t} /> },
    { from: 48.6, to: 99, el: <ChallengeView t={t} /> },
  ];
  const tab = t < 26.8 ? "Employees" : t < 48.6 ? "SQL File 1*" : "Interview Q";
  const ptr = ptrAt(t);
  const click = t > 41.65 && t < 42.25 ? (t - 41.65) / 0.6 : 0;
  const boltHot = win(t, 41.3, 42.4, 0.2, 0.3);
  return (
    <div style={{ position: "absolute", left: WX, top: WY + (1 - show) * 60, width: WW, height: WH, opacity: show, borderRadius: 16, overflow: "hidden", background: C.win, boxShadow: "0 18px 50px rgba(0,0,0,0.45)", border: "1px solid #3a3d42" }}>
      <div style={{ height: TITLE_H, background: C.title, display: "flex", alignItems: "center", padding: "0 18px", gap: 10 }}>
        {["#ff5f57", "#febc2e", "#28c840"].map((c) => (
          <div key={c} style={{ width: 14, height: 14, borderRadius: 7, background: c }} />
        ))}
        <div style={{ marginLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 19, color: "#c9ccd1" }}>MySQL Workbench</div>
        <div style={{ marginLeft: 10, fontFamily: INTER, fontSize: 18, color: C.muted }}>— Local instance 3306 · company_db</div>
      </div>
      <div style={{ height: TOOL_H, background: C.tool, display: "flex", alignItems: "center", padding: "0 12px", gap: 6, borderBottom: `1px solid ${C.grid}` }}>
        <Icon kind="folder" />
        <Icon kind="save" />
        <Icon kind="bolt" hot={boltHot} />
        <Icon kind="boltCur" />
        <Icon kind="stop" />
        <div style={{ marginLeft: 18, background: C.win, color: C.text, fontFamily: INTER, fontSize: 19, padding: "8px 16px", borderRadius: "8px 8px 0 0", marginTop: 10 }}>{tab}</div>
      </div>
      <div style={{ position: "absolute", left: 0, top: BODY_Y, width: WW, height: WH - BODY_Y }}>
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
      {t < 48.6 ? <Pointer x={ptr.x} y={ptr.y} click={click} /> : null}
    </div>
  );
};

// ---------------- scene 1: question card / end card ----------------
const QuestionCard: React.FC<{ t: number }> = ({ t }) => {
  const o = win(t, 0.4, 4.15, 0.45, 0.3);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1010, opacity: o, transform: `translateY(${(1 - o) * 24}px)`, background: "rgba(17,19,23,0.86)", borderRadius: 26, padding: "34px 40px 38px", borderLeft: `7px solid ${ACCENT}` }}>
      <div style={{ fontFamily: INTER, fontWeight: 800, fontSize: 24, letterSpacing: "0.2em", color: ACCENT }}>SQL INTERVIEW QUESTION</div>
      <div style={{ marginTop: 16, fontFamily: INTER, fontWeight: 800, fontSize: 54, lineHeight: 1.18, color: "white" }}>
        How do you find the total salary paid to <span style={{ color: ACCENT }}>each department?</span>
      </div>
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const o = ramp(t, 56.65, 0.5);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1030, opacity: o, transform: `translateY(${(1 - o) * 24}px)`, background: "rgba(17,19,23,0.86)", borderRadius: 26, padding: "30px 40px 34px", borderLeft: `7px solid ${ACCENT}` }}>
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
  const split = Math.min(ramp(t, SPLIT_FROM, 0.5), 1 - ramp(t, SPLIT_TO - 0.4, 0.4));
  const panelH = 1920 - (1920 - PANEL_H) * split;
  const wbShow = Math.min(ramp(t, SPLIT_FROM + 0.15, 0.5), 1 - ramp(t, SPLIT_TO - 0.4, 0.3));
  return (
    <AbsoluteFill style={{ background: "linear-gradient(180deg,#121418 0%,#0c0d10 100%)" }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: panelH, overflow: "hidden", borderRadius: split > 0 ? `0 0 ${28 * split}px ${28 * split}px` : 0 }}>
        <div style={{ position: "absolute", left: 0, top: -SHIFT * split, width: 1080, height: 1920 }}>
          <OffthreadVideo src={staticFile("sqlgroupby/video.mp4")} style={{ width: 1080, height: 1920 }} />
          <FaceLight rt={rt} />
        </div>
        {/* soft darkening at the panel bottom for split-mode captions */}
        <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 300, opacity: split, background: "linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.45) 100%)" }} />
      </div>
      {/* soft darkening under full-frame captions */}
      <div style={{ position: "absolute", left: 0, right: 0, top: 1150, height: 420, opacity: (1 - split) * 0.9, background: "linear-gradient(180deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.32) 50%, rgba(0,0,0,0) 100%)" }} />
      <Workbench t={t} show={wbShow} />
      <QuestionCard t={t} />
      <EndCard t={t} />
      <Captions t={t} split={split} />
    </AbsoluteFill>
  );
};
