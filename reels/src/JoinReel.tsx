import React from "react";
import { AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { loadFont } from "@remotion/fonts";
import FACES from "./joinFaces.json";

const TELUGU = "ReelTelugu";
const INTER = "ReelInter";
const MONO = "ReelMono";
loadFont({ family: TELUGU, url: staticFile("fonts/telugu.woff2"), weight: "100 900", unicodeRange: "U+0951-0952, U+0964-0965, U+0C00-0C7F, U+1CDA, U+1CF2, U+200C-200D, U+25CC" });
loadFont({ family: INTER, url: staticFile("fonts/inter.woff2"), weight: "100 900" });
loadFont({ family: MONO, url: staticFile("fonts/mono.woff2"), weight: "100 900" });

// Times are SOURCE seconds; the rough cut starts at source 0.0.
const OFF = 0;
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
const ENLARGE = { from: 36.2, to: 46.9 };
const OUTRO_ZOOM = 55.35;
const CAP_TOP = 1400, CAP_BOTTOM = 1567;
const OUT_TOP = 1570;

// ---------------- captions ----------------
type Cap = { a: number; b: number; text: string; code?: boolean };
const CAPS: Cap[] = [
  { a: 0.05, b: 2.0, text: "ఒక company లో Employees table," },
  { a: 2.0, b: 4.35, text: "ఇంకొకటి Departments table ఉన్నాయనుకుందాం." },
  { a: 4.7, b: 5.45, text: "Employees table లో" },
  { a: 5.45, b: 8.35, text: "employee names, department IDs ఉంటాయి." },
  { a: 8.45, b: 9.95, text: "Departments table లో" },
  { a: 9.95, b: 12.35, text: "department IDs, department names ఉంటాయి." },
  { a: 12.5, b: 14.15, text: "ఇప్పుడు ప్రతి employee" },
  { a: 14.15, b: 16.75, text: "ఏ department లో పని చేస్తున్నారో తెలుసుకోవాలంటే?" },
  { a: 16.9, b: 19.25, text: "ఈ రెండు tables ని connect చేయాలి కదా!" },
  { a: 19.35, b: 21.3, text: "That's where we use JOIN." },
  { a: 21.45, b: 22.8, text: "Let's see the query!" },
  { a: 23.1, b: 25.45, text: "SELECT Employees.Name,", code: true },
  { a: 25.45, b: 28.2, text: "Departments.Department_Name", code: true },
  { a: 28.2, b: 29.22, text: "FROM Employees", code: true },
  { a: 29.22, b: 30.9, text: "INNER JOIN Departments", code: true },
  { a: 30.9, b: 33.42, text: "ON Employees.Department_ID", code: true },
  { a: 33.42, b: 36.2, text: "= Departments.Department_ID;", code: true },
  { a: 36.3, b: 38.0, text: "ఇక్కడ INNER JOIN అంటే" },
  { a: 38.0, b: 39.95, text: "రెండు tables లో matching department IDs" },
  { a: 39.95, b: 41.95, text: "ఉన్న records మాత్రమే చూపిస్తుంది." },
  { a: 42.05, b: 43.95, text: "అంటే employee name తో పాటు" },
  { a: 43.95, b: 46.0, text: "వాళ్ల department name కూడా వస్తుంది." },
  { a: 46.05, b: 46.95, text: "Simple కదా!" },
  { a: 47.0, b: 47.82, text: "Now tell me," },
  { a: 47.82, b: 50.2, text: "matching records మాత్రమే కాకుండా" },
  { a: 50.25, b: 52.85, text: "left table లో ఉన్న అన్ని records కావాలంటే" },
  { a: 52.88, b: 54.2, text: "ఏ JOIN use చేస్తాం?" },
  { a: 54.3, b: 55.35, text: "Comment your answer!" },
];
const KEYWORDS = ["INNER JOIN", "JOIN", "SELECT", "FROM", "ON", "Employees", "Departments", "department IDs", "Department_ID", "Department_Name", "left table"];
const MONO_KW = new Set(["INNER JOIN", "JOIN", "SELECT", "FROM", "ON"]);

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
const DEPT_COL: Record<string, string> = { "101": "#4FD1C5", "102": "#B39DFF", "103": "#7BE495", "104": "#ff6b6b", "105": "#8f949c" };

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
  [0, 980, 560], [4.9, 980, 560], [5.5, 140, 190], [6.8, 140, 190], [7.3, 380, 190], [9.6, 380, 190], [10.2, 700, 190], [11.2, 700, 190],
  [11.7, 930, 190], [13.0, 980, 560], [22.6, 980, 560], [23.6, 560, 170], [28.4, 420, 290], [30.9, 520, 350], [33.6, 760, 420],
  [36.6, 330, 350], [38.6, 600, 440], [41.0, 600, 440], [41.55, 126, 68], [42.2, 126, 68], [43.2, 980, 600], [99, 980, 600],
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

// ---- view 0: interview question (thumbnail) ----
const QuestionView: React.FC = () => (
  <div style={{ position: "absolute", inset: 0, padding: "34px 48px" }}>
    <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 36, letterSpacing: "0.16em", color: ACCENT }}>SQL INTERVIEW QUESTION</div>
    <div style={{ marginTop: 22, fontFamily: INTER, fontWeight: 900, fontSize: 112, lineHeight: 1.02, letterSpacing: "-0.01em", color: "white", borderLeft: `10px solid ${ACCENT}`, paddingLeft: 30 }}>
      What is a <span style={{ color: ACCENT }}>JOIN</span>?
    </div>
    <div style={{ marginTop: 30, fontFamily: TEXT_FONT, fontWeight: 900, fontSize: 50, lineHeight: 1.3, color: "white" }}>
      SQL interview లో <span style={{ color: ACCENT, fontFamily: MONO }}>JOINS</span> గురించి అడగకుండా ఉండరు!
    </div>
  </div>
);

// ---- view 1: the two tables, then connected by Department_ID ----
const EMP: [string, string][] = [["Ravi", "101"], ["Sita", "102"], ["Kiran", "103"], ["Anu", "101"], ["Meena", "104"]];
const DEP: [string, string][] = [["101", "HR"], ["102", "Sales"], ["103", "IT"], ["105", "Finance"]];
const TBL = { top: 14, labelH: 44, headH: 56, rowH: 62 };
const ROW_Y = (i: number) => TBL.top + TBL.labelH + TBL.headH + i * TBL.rowH;
const EL = { x: 20, cols: [210, 260] }; // Employees: Name, Department_ID  -> 20..490
const DL = { x: 600, cols: [200, 260] }; // Departments: Department_ID, Department_Name -> 600..1060

const Grid: React.FC<{ x: number; cols: number[]; name: string; heads: string[]; rows: string[][]; appear: number; t: number; colHi: number[]; idCol: number; idTint: number; rowsAt: number }> = ({ x, cols, name, heads, rows, appear, colHi, idCol, idTint, t, rowsAt }) => {
  const w = cols[0] + cols[1];
  const cx = [x, x + cols[0]];
  return (
    <div style={{ opacity: appear, transform: `translateY(${(1 - appear) * 14}px)` }}>
      <div style={{ position: "absolute", left: x, top: TBL.top, width: w, height: TBL.labelH, display: "flex", alignItems: "center", gap: 10, fontFamily: INTER, fontWeight: 800, fontSize: 26, color: C.text }}>
        <svg width="24" height="24" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke={C.col} strokeWidth="1.8" /><path d="M3 9h18M9 9v11" stroke={C.col} strokeWidth="1.8" /></svg>
        {name}
      </div>
      {heads.map((h, c) => (
        <div key={h} style={{ position: "absolute", left: cx[c], top: TBL.top + TBL.labelH, width: cols[c], height: TBL.headH, background: colHi[c] ? `rgba(255,181,71,${0.22 * colHi[c]})` : C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 16, fontFamily: INTER, fontWeight: 700, fontSize: 24, color: colHi[c] > 0.5 ? ACCENT : C.text }}>
          {h}
        </div>
      ))}
      {rows.map((r, i) => {
        const ra = ramp(t, rowsAt + i * 0.12, 0.3);
        return r.map((v, c) => {
          const isId = c === idCol;
          const col = DEPT_COL[v];
          return (
            <div key={`${i}-${c}`} style={{ position: "absolute", left: cx[c], top: ROW_Y(i), width: cols[c], height: TBL.rowH, opacity: ra, borderBottom: `1px solid ${C.grid}`, background: i % 2 ? "rgba(255,255,255,0.03)" : "transparent", display: "flex", alignItems: "center", paddingLeft: 16, fontFamily: isId ? MONO : INTER, fontSize: 31, color: C.text }}>
              {isId ? <span style={{ padding: "1px 10px", borderRadius: 7, fontWeight: 700, background: `rgba(${hexRgb(col)},${0.22 * idTint})`, color: idTint > 0.5 ? col : C.text }}>{v}</span> : v}
            </div>
          );
        });
      })}
      {heads.map((h, c) => (
        <div key={`f${h}`} style={{ position: "absolute", left: cx[c] + 2, top: TBL.top + TBL.labelH + 2, width: cols[c] - 4, height: TBL.headH + rows.length * TBL.rowH - 4, border: `3px solid ${ACCENT}`, borderRadius: 10, opacity: colHi[c] }} />
      ))}
    </div>
  );
};

const TablesView: React.FC<{ t: number }> = ({ t }) => {
  const empA = ramp(t, 1.0, 0.45);
  const depA = ramp(t, 2.6, 0.45);
  const nameHi = win(t, 5.45, 8.35, 0.35, 0.3);
  const empIdHi = win(t, 7.0, 12.4, 0.35, 0.3);
  const depIdHi = win(t, 10.1, 12.4, 0.35, 0.3);
  const depNameHi = win(t, 11.5, 12.4, 0.3, 0.3);
  const idTint = ramp(t, 17.1, 0.5);
  const ask = win(t, 13.3, 17.0, 0.4, 0.3);
  const joinChip = ramp(t, 20.8, 0.35);
  // connector lines: Employees.Department_ID (right edge) -> matching Departments row (left edge)
  const x0 = EL.x + EL.cols[0] + EL.cols[1];
  const x1 = DL.x;
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <Grid x={EL.x} cols={EL.cols} name="Employees" heads={["Name", "Department_ID"]} rows={EMP} appear={empA} t={t} colHi={[nameHi, empIdHi]} idCol={1} idTint={idTint} rowsAt={1.15} />
      <Grid x={DL.x} cols={DL.cols} name="Departments" heads={["Department_ID", "Department_Name"]} rows={DEP} appear={depA} t={t} colHi={[depIdHi, depNameHi]} idCol={0} idTint={idTint} rowsAt={2.75} />
      <svg width={1080} height={520} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        {EMP.map(([, id], i) => {
          const j = DEP.findIndex((d) => d[0] === id);
          const p = ramp(t, 17.3 + i * 0.28, 0.5);
          if (p <= 0) return null;
          const y0 = ROW_Y(i) + TBL.rowH / 2;
          if (j < 0) {
            // no match: a short dashed stub with a cross
            return (
              <g key={i} opacity={p}>
                <path d={`M${x0} ${y0} h${40 * p}`} stroke={C.red} strokeWidth={4} strokeDasharray="7 6" fill="none" />
                {p > 0.9 ? <text x={x0 + 50} y={y0 + 10} fill={C.red} fontFamily={INTER} fontWeight={900} fontSize={30}>✕</text> : null}
              </g>
            );
          }
          const y1 = ROW_Y(j) + TBL.rowH / 2;
          const len = 260;
          return (
            <path key={i} d={`M${x0} ${y0} C ${x0 + 60} ${y0}, ${x1 - 60} ${y1}, ${x1} ${y1}`} stroke={DEPT_COL[id]} strokeWidth={4} fill="none" strokeDasharray={len} strokeDashoffset={len * (1 - p)} />
          );
        })}
      </svg>
      <div style={{ position: "absolute", left: (x0 + x1) / 2 - 75, top: 250, width: 150, textAlign: "center", opacity: joinChip, transform: `scale(${0.85 + 0.15 * joinChip})` }}>
        <span style={{ background: ACCENT, color: "#141414", fontFamily: MONO, fontWeight: 900, fontSize: 40, padding: "6px 16px", borderRadius: 12 }}>JOIN</span>
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: ROW_Y(5) + 20, textAlign: "center", opacity: ask, transform: `translateY(${(1 - ask) * 10}px)` }}>
        <span style={{ fontFamily: INTER, fontWeight: 800, fontSize: 30, color: C.text, background: "#2a2d33", border: `1.5px solid ${ACCENT}`, padding: "8px 20px", borderRadius: 12 }}>
          Name <span style={{ color: C.muted }}>→</span> <span style={{ color: ACCENT }}>which Department_Name?</span>
        </span>
      </div>
    </div>
  );
};

// ---- view 2: the query typed on the spoken words ----
const K = ACCENT;
const LINES: Tok[][] = [
  [{ s: "SELECT", c: K }, { s: " Employees", c: C.text }, { s: ".Name", c: C.col }, { s: ",", c: C.punct }],
  [{ s: "       Departments", c: C.text }, { s: ".Department_Name", c: C.col }],
  [{ s: "FROM", c: K }, { s: " Employees", c: C.text }],
  [{ s: "INNER JOIN", c: K }, { s: " Departments", c: C.text }],
  [{ s: "ON", c: K }, { s: " Employees", c: C.text }, { s: ".Department_ID", c: C.col }],
  [{ s: "   = ", c: C.punct }, { s: "Departments", c: C.text }, { s: ".Department_ID", c: C.col }, { s: ";", c: C.punct }],
];
const TYPE: [number, number][][] = [
  [[0, 23.15], [6, 23.6], [6, 23.85], [22, 25.0]],
  [[0, 25.35], [7, 25.4], [7, 25.45], [18, 26.5], [18, 26.8], [34, 27.9]],
  [[0, 28.22], [4, 28.45], [4, 28.55], [14, 29.1]],
  [[0, 29.25], [10, 29.95], [10, 30.2], [22, 30.85]],
  [[0, 30.9], [2, 31.15], [2, 31.3], [26, 33.2]],
  [[0, 33.42], [5, 33.9], [5, 34.15], [31, 36.0]],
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
const LINE_Y = (i: number) => 28 + i * 64;

const HiBox: React.FC<{ line: number; from: number; len: number; o: number; strong?: boolean; label?: string; labelRight?: boolean; lines?: number }> = ({ line, from, len, o, strong, label, labelRight, lines = 1 }) => {
  if (o <= 0) return null;
  const x = CODE_X + from * CH - 10;
  const y = LINE_Y(line) - 8;
  const h = CODE_SIZE * 1.45 + (lines - 1) * 64;
  return (
    <>
      <div style={{ position: "absolute", left: x, top: y, width: len * CH + 20, height: h, borderRadius: 9, background: `rgba(255,181,71,${(strong ? 0.18 : 0.16) * o})`, border: strong ? `3px solid rgba(255,181,71,${o})` : "none" }} />
      {label ? (
        <div style={{ position: "absolute", left: labelRight ? x + len * CH + 36 : x, top: labelRight ? y + 6 : y + h + 12, opacity: o, transform: `translateY(${(1 - o) * 8}px)`, background: ACCENT, color: "#141414", fontFamily: INTER, fontWeight: 800, fontSize: 27, padding: "6px 14px", borderRadius: 9, whiteSpace: "nowrap", zIndex: 2 }}>
          {label}
        </div>
      ) : null}
    </>
  );
};

const EditorView: React.FC<{ t: number }> = ({ t }) => {
  const n = TYPE.map((s) => typedChars(t, s));
  let current = 0;
  n.forEach((v, i) => { if (v > 0) current = i; });
  const z = 1 + 0.08 * Math.min(sramp(t, 36.25, 0.6), 1 - sramp(t, 41.5, 0.3));
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      <div style={{ position: "absolute", inset: 0, transform: `scale(${z})`, transformOrigin: "0px 0px" }}>
        {[0, 1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} style={{ position: "absolute", left: 0, width: 60, top: LINE_Y(i) + 6, textAlign: "right", color: i === current ? "#c9ccd1" : C.gutter, fontFamily: MONO, fontSize: 26 }}>{i + 1}</div>
        ))}
        <div style={{ position: "absolute", left: 72, top: LINE_Y(current) - 10, width: 1080, height: 64, background: "rgba(255,255,255,0.035)" }} />
        <HiBox line={0} from={0} len={6} o={win(t, 23.15, 24.4)} />
        <HiBox line={2} from={0} len={4} o={win(t, 28.22, 29.2)} />
        <HiBox line={3} from={0} len={10} o={win(t, 29.25, 31.0)} />
        <HiBox line={4} from={0} len={2} o={win(t, 30.9, 31.9)} />
        <HiBox line={3} from={0} len={10} o={win(t, 36.9, 41.8, 0.35, 0.3)} strong label="only matching rows" labelRight />
        <HiBox line={4} from={3} len={28} lines={2} o={win(t, 38.7, 41.8, 0.35, 0.3)} strong label="Department_ID must match in both tables" />
        {LINES.map((toks, i) => (
          <div key={i} style={{ position: "absolute", left: CODE_X, top: LINE_Y(i) }}>
            <CodeLine toks={toks} n={n[i]} size={CODE_SIZE} caret={i === current && t < 41.6} t={t} />
          </div>
        ))}
      </div>
    </div>
  );
};

// ---- view 3: result grid ----
const RES: [string, string, string][] = [["Ravi", "HR", "101"], ["Sita", "Sales", "102"], ["Kiran", "IT", "103"], ["Anu", "HR", "101"]];
const ResultView: React.FC<{ t: number }> = ({ t }) => {
  const small = 21;
  const ly = (i: number) => 10 + i * 30;
  const run = ramp(t, 41.8, 0.3);
  const gridTop = 196;
  const names = (i: number) => ramp(t, 42.75 + i * 0.18, 0.3);
  const depts = (i: number) => ramp(t, 44.4 + i * 0.18, 0.3);
  const note = ramp(t, 45.2, 0.4);
  return (
    <div style={{ position: "absolute", inset: 0 }}>
      {LINES.map((toks, i) => (
        <div key={i} style={{ position: "absolute", left: 0, top: ly(i), display: "flex" }}>
          <span style={{ width: 60, textAlign: "right", color: C.gutter, fontFamily: MONO, fontSize: 18, marginRight: 30, marginTop: 3 }}>{i + 1}</span>
          <CodeLine toks={toks} n={99} size={small} t={t} />
        </div>
      ))}
      <div style={{ position: "absolute", left: 0, right: 0, top: gridTop - 8, height: 46, background: C.tool, display: "flex", alignItems: "center", padding: "0 24px", gap: 24, fontFamily: INTER, fontSize: 22, color: C.muted, borderTop: `1px solid ${C.grid}`, borderBottom: `1px solid ${C.grid}`, opacity: run }}>
        <span style={{ color: C.text, fontWeight: 600 }}>Result Grid</span>
        <span>Filter Rows:</span>
        <div style={{ flex: 1 }} />
        <span style={{ color: C.green, opacity: ramp(t, 44.9, 0.4) }}>✓ 4 rows</span>
      </div>
      {["Name", "Department_Name"].map((h, c) => (
        <div key={h} style={{ position: "absolute", left: c === 0 ? 40 : 420, top: gridTop + 44, width: c === 0 ? 380 : 620, height: 64, background: C.head, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 24, fontFamily: INTER, fontWeight: 700, fontSize: 32, color: ACCENT, opacity: run }}>{h}</div>
      ))}
      {RES.map((r, i) => {
        const y = gridTop + 108 + i * 66;
        const col = DEPT_COL[r[2]];
        return (
          <div key={i}>
            <div style={{ position: "absolute", left: 22, top: y, width: 7, height: 66, background: col, opacity: depts(i) }} />
            <div style={{ position: "absolute", left: 40, top: y, width: 380, height: 66, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 24, fontFamily: INTER, fontWeight: 600, fontSize: 36, color: C.text, opacity: names(i) }}>{r[0]}</div>
            <div style={{ position: "absolute", left: 420, top: y, width: 620, height: 66, borderBottom: `1px solid ${C.grid}`, display: "flex", alignItems: "center", paddingLeft: 24, fontFamily: INTER, fontWeight: 700, fontSize: 36, color: col, opacity: depts(i), transform: `translateX(${(1 - depts(i)) * -16}px)` }}>{r[1]}</div>
          </div>
        );
      })}
      <div style={{ position: "absolute", left: 40, top: gridTop + 108 + 4 * 66 + 14, opacity: note, fontFamily: INTER, fontSize: 25, color: C.muted }}>
        <span style={{ color: C.red, fontWeight: 800 }}>✕ Meena (104)</span> — no matching Department_ID, so not shown
      </div>
    </div>
  );
};

// ---- view 4: interview challenge ----
const ChallengeView: React.FC<{ t: number }> = ({ t }) => {
  const q = ramp(t, 47.05, 0.45);
  const hi = ramp(t, 50.3, 0.35);
  const row = ramp(t, 52.9, 0.4);
  const qm = ramp(t, 53.3, 0.4);
  const pulse = 1 + 0.05 * Math.sin(Math.max(0, t - 53.3) * 6);
  const cta = ramp(t, 54.3, 0.4);
  return (
    <div style={{ position: "absolute", inset: 0, padding: "0 50px" }}>
      <div style={{ marginTop: 34, opacity: q, fontFamily: INTER, fontWeight: 900, fontSize: 28, letterSpacing: "0.18em", color: ACCENT }}>INTERVIEW CHALLENGE</div>
      <div style={{ marginTop: 16, opacity: q, transform: `translateY(${(1 - q) * 12}px)`, fontFamily: INTER, fontWeight: 900, fontSize: 60, lineHeight: 1.14, color: "white" }}>
        What if we need <span style={{ color: hi > 0.5 ? ACCENT : "white" }}>ALL</span> records from the{" "}
        <span style={{ color: hi > 0.5 ? ACCENT : "white" }}>LEFT</span> table?
      </div>
      <div style={{ position: "absolute", left: 50, right: 50, top: 300, display: "flex", alignItems: "center", justifyContent: "center", gap: 30, fontFamily: MONO, fontWeight: 900, fontSize: 64, opacity: row }}>
        <span style={{ color: C.muted }}>INNER JOIN</span>
        <span style={{ color: C.muted }}>→</span>
        <span style={{ opacity: qm, transform: `scale(${pulse})`, background: ACCENT, color: "#141414", padding: "4px 22px", borderRadius: 14 }}>? JOIN</span>
      </div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 440, textAlign: "center", opacity: cta, fontFamily: INTER, fontWeight: 800, fontSize: 34, color: C.text }}>
        Comment your answer <span style={{ color: ACCENT }}>below</span>
      </div>
    </div>
  );
};

// ---- Action Output pane ----
const OutputPane: React.FC<{ t: number; top: number }> = ({ t, top }) => {
  const rows = [
    { at: -1, n: 1, time: "18:45:52", sql: "USE company_db", msg: "0 row(s) affected" },
    { at: 1.0, n: 2, time: "18:46:04", sql: "SELECT * FROM Employees", msg: "5 row(s) returned" },
    { at: 2.6, n: 3, time: "18:46:06", sql: "SELECT * FROM Departments", msg: "4 row(s) returned" },
    { at: 41.85, n: 4, time: "18:46:41", sql: "SELECT Employees.Name, Departments.Department_Name FROM Employees INNER JOIN Departments ...", msg: "4 row(s) returned" },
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
    { from: -1, to: 1.0, el: <QuestionView /> },
    { from: 1.0, to: 21.45, el: <TablesView t={t} /> },
    { from: 21.45, to: 41.8, el: <EditorView t={t} /> },
    { from: 41.8, to: 47.0, el: <ResultView t={t} /> },
    { from: 47.0, to: 99, el: <ChallengeView t={t} /> },
  ];
  const tab = t < 1.0 ? "Interview Q" : t < 21.45 ? "company_db · Tables" : t < 47.0 ? "SQL File 1*" : "Interview Q";
  const ptr = ptrAt(t);
  const click = t > 41.6 && t < 42.2 ? (t - 41.6) / 0.6 : 0;
  const boltHot = win(t, 41.3, 42.4, 0.2, 0.3);
  const contentH = CAP_TOP - 8 - (top + BODY);
  return (
    <div style={{ position: "absolute", left: 0, top, width: 1080, height: 1920 - top, background: C.win, overflow: "hidden" }}>
      <div style={{ height: TITLE_H, background: C.title, display: "flex", alignItems: "center", padding: "0 22px", gap: 10 }}>
        {["#ff5f57", "#febc2e", "#28c840"].map((c) => <div key={c} style={{ width: 15, height: 15, borderRadius: 8, background: c }} />)}
        <div style={{ marginLeft: 18, fontFamily: INTER, fontWeight: 600, fontSize: 21, color: "#c9ccd1" }}>MySQL Workbench</div>
        <div style={{ marginLeft: 10, fontFamily: INTER, fontSize: 20, color: C.muted }}>— Local instance 3306 · company_db</div>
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
      {t > 4.8 && t < 43.5 ? <Pointer x={ptr.x} y={ptr.y + (ptr.y > 120 ? BODY - 94 : 0)} click={click} /> : null}
    </div>
  );
};

const EndCard: React.FC<{ t: number }> = ({ t }) => {
  const o = ramp(t, 55.75, 0.5);
  if (o <= 0) return null;
  return (
    <div style={{ position: "absolute", left: 60, width: 900, top: 1180, opacity: o, transform: `translateY(${(1 - o) * 24}px)`, background: "rgba(17,19,23,0.86)", borderRadius: 26, padding: "30px 40px 34px", borderLeft: `7px solid ${ACCENT}` }}>
      <div style={{ fontFamily: INTER, fontWeight: 900, fontSize: 60, lineHeight: 1.15, color: "white" }}>
        <span style={{ color: ACCENT }}>Follow</span> for more
      </div>
      <div style={{ marginTop: 6, fontFamily: INTER, fontWeight: 800, fontSize: 44, color: "white" }}>
        <span style={{ fontFamily: MONO, color: ACCENT }}>SQL</span> interview questions!
      </div>
    </div>
  );
};

// ---------------- main ----------------
export const JoinReel: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rt = frame / fps;
  const t = rt + OFF;
  const big = Math.min(sramp(t, ENLARGE.from, 0.6), 1 - sramp(t, ENLARGE.to - 0.6, 0.6));
  const outro = sramp(t, OUTRO_ZOOM, 0.7);
  const seam = lerp(lerp(SEAM, SEAM_BIG, big), 1920, outro);
  const shift = lerp(lerp(300, 360, big), 0, outro);
  const { x: fx, y: fy } = smoothFace(rt);
  const push = 1 + 0.1 * sramp(t, OUTRO_ZOOM + 0.2, 2.0);
  return (
    <AbsoluteFill style={{ background: C.win }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: 1080, height: seam, overflow: "hidden" }}>
        <div style={{ position: "absolute", left: 0, top: -shift, width: 1080, height: 1920, transform: `scale(${push})`, transformOrigin: `${fx}px ${fy}px` }}>
          <OffthreadVideo src={staticFile("sqljoin/video.mp4")} style={{ width: 1080, height: 1920 }} />
        </div>
      </div>
      {seam < 1919 ? <Workbench t={t} top={seam} /> : null}
      {seam < 1919 ? <OutputPane t={t} top={Math.max(OUT_TOP, seam)} /> : null}
      <Captions t={t} hide={outro} />
      <EndCard t={t} />
    </AbsoluteFill>
  );
};
